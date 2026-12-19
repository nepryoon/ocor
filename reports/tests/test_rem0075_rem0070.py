"""Oracles for the combined scans of REM-0070.

Row 300 of the OCOR-DEV-REM-0075 inventory, ``rem-0070/prereview-20261212/scan.py``.
The three modes of the source are transcribed from its body; the oracles below
use only the standard library and do not import production code.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0070.py"

RECORD = "reports/assurance/OCOR-DEV-REM-0070-RCCAD/OCOR-DEV-REM-0070.json"
HEAD = "a" * 40
COMMIT = "c" * 40
GATE = "d" * 40


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0070", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


# --- cells -----------------------------------------------------------------


def cells_rows() -> list[dict[str, Any]]:
    return [
        {
            "file": "scripts/x.py",
            "function": "first",
            "paths": ["path-a"],
            "tests": ["reports/tests/test_a.py::test_one"],
            "external_read": False,
            "checks": {
                "decoding": "PASS. decodes strictly the input text",
                "numeric": "N/A. no numeric input is read here",
            },
        },
        {
            "file": "scripts/y.py",
            "function": "second",
            "paths": ["path-b", "path-c"],
            "tests": ["reports/tests/test_b.py::TestX::test_two"],
            "external_read": True,
            "checks": {
                "decoding": "FIXED. class of decode errors covered",
                "types": "PASS. types checked before every conversion",
            },
        },
    ]


def cells_stdout() -> bytes:
    return (
        b"reports/tests/test_a.py::test_one\n"
        b"reports/tests/test_b.py::TestX::test_two[1]\n"
    )


def cells_files() -> set[str]:
    return {"scripts/x.py", "scripts/y.py"}


def test_scan_cells_accepts_a_coherent_table(tools: Any) -> None:
    report = tools.scan_cells(
        cells_rows(), lambda path: path in cells_files(), cells_stdout()
    )
    assert report["status"] == "PASS"
    assert report["rows"] == 2
    assert report["cells"] == 4
    assert report["cell_counts"] == {"FIXED": 1, "N/A": 1, "PASS": 2}
    assert report["test_ids"] == 2
    assert report["collection_sha256"] == digest(cells_stdout())
    assert report["errors"] == []


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda r: r[0].pop("file"), id="missing-file"),
        pytest.param(lambda r: r[0].update(function=""), id="empty-function"),
        pytest.param(lambda r: r[0].update(paths=[]), id="empty-paths"),
        pytest.param(lambda r: r[0].update(tests=[]), id="empty-tests"),
        pytest.param(lambda r: r[0].update(file="scripts/missing.py"), id="absent-file"),
        pytest.param(lambda r: r[0].update(tests=["reports/tests/test_a.py::A::B::test_one"]), id="bad-test-id"),
        pytest.param(lambda r: r[0]["checks"].update(decoding="OK. decodes strictly the input text"), id="bad-status"),
        pytest.param(lambda r: r[0]["checks"].update(decoding="PASS decodes strictly the input text"), id="no-separator"),
        pytest.param(lambda r: r[0]["checks"].update(decoding="PASS. short"), id="short-sentence"),
        pytest.param(lambda r: r[0].update(external_read=True) or r[0]["checks"].update(strict_decoding="N/A. not applicable to this reader"), id="external-n-a"),
        pytest.param(lambda r: r[0]["checks"].update(decoding="FIXED. covered by tests"), id="fixed-without-class"),
    ],
)
def test_scan_cells_reports_each_invalid_row(tools: Any, change: Any) -> None:
    rows = cells_rows()
    change(rows)
    report = tools.scan_cells(rows, lambda path: path in cells_files(), cells_stdout())
    assert report["status"] == "FAIL"
    assert report["errors"]


@pytest.mark.parametrize(
    "stdout",
    [
        pytest.param(b"reports/tests/test_a.py::test_one\n", id="missing-case"),
        pytest.param(
            b"reports/tests/test_a.py::test_one\n"
            b"reports/tests/test_b.py::TestX::test_two\n"
            b"reports/tests/test_c.py::test_three\n",
            id="unexpected-case",
        ),
    ],
)
def test_scan_cells_requires_an_exact_collection(tools: Any, stdout: bytes) -> None:
    report = tools.scan_cells(cells_rows(), lambda path: path in cells_files(), stdout)
    assert report["status"] == "FAIL"
    assert any("collection differs" in error for error in report["errors"])


@pytest.mark.parametrize(
    ("rows", "file_exists", "stdout"),
    [
        pytest.param({}, lambda path: True, b"", id="rows-not-list"),
        pytest.param([{}], lambda path: True, b"", id="row-not-object"),
        pytest.param([], "not-callable", b"", id="predicate"),
        pytest.param([], lambda path: True, "text", id="stdout-not-bytes"),
        pytest.param([], lambda path: True, b"\xff", id="stdout-not-utf8"),
        pytest.param(
            [{"file": "a", "function": "f", "paths": [], "tests": [], "checks": {}, "external_read": "yes"}],
            lambda path: True,
            b"",
            id="external-not-boolean",
        ),
        pytest.param(
            [{"file": "a", "function": "f", "paths": [], "tests": [], "checks": [], "external_read": False}],
            lambda path: True,
            b"",
            id="checks-not-object",
        ),
        pytest.param(
            [{"file": "a", "function": "f", "paths": [], "tests": [], "checks": {"k": 1}, "external_read": False}],
            lambda path: True,
            b"",
            id="cell-not-text",
        ),
    ],
)
def test_scan_cells_rejects_malformed_input(
    tools: Any, rows: Any, file_exists: Any, stdout: Any
) -> None:
    with pytest.raises(ValueError):
        tools.scan_cells(rows, file_exists, stdout)


# --- roles -----------------------------------------------------------------


def roles_record() -> dict[str, Any]:
    return {
        "implementers": [
            {
                "provider": "OpenAI",
                "process": "Codex CLI",
                "model": "gpt-6.3-astra",
                "effort": "ultra",
            }
        ],
        "review_status": "NOT_EXECUTED",
        "independent_verification": {"status": "NOT_EXECUTED"},
        "full_campaign_status": "NOT_EXECUTED",
        "qualification_checkpoint": {
            "recorded_gate": {"execution_commit": HEAD},
            "recorded_task_suite": {"execution_commit": HEAD},
        },
    }


def roles_facts() -> dict[str, Any]:
    return {"is_ancestor": True, "diff": []}


def test_scan_roles_accepts_a_coherent_record(tools: Any) -> None:
    report = tools.scan_roles(roles_record(), roles_facts())
    assert report["status"] == "PASS"
    assert report["compared"] == 9
    assert report["implementer_providers"] == ["OpenAI"]
    assert report["recorded_gate_and_task_suite_commit"] == HEAD
    assert report["errors"] == []


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda r, f: r["implementers"].append(copy.deepcopy(r["implementers"][0])), id="two-implementers"),
        pytest.param(lambda r, f: r["implementers"][0].update(provider="Anthropic"), id="provider"),
        pytest.param(lambda r, f: r["implementers"][0].pop("model"), id="missing-model"),
        pytest.param(lambda r, f: r["implementers"][0].update(effort=""), id="empty-effort"),
        pytest.param(lambda r, f: r.update(review_status="EXECUTED"), id="review"),
        pytest.param(lambda r, f: r["independent_verification"].update(status="GO"), id="verification"),
        pytest.param(lambda r, f: r.update(full_campaign_status="PASS"), id="campaign"),
        pytest.param(lambda r, f: r["qualification_checkpoint"]["recorded_task_suite"].update(execution_commit="b" * 40), id="head"),
        pytest.param(lambda r, f: f.update(is_ancestor=False), id="ancestor"),
        pytest.param(lambda r, f: f.update(diff=["scripts/x.py"]), id="diff"),
    ],
)
def test_scan_roles_reports_each_divergence(tools: Any, change: Any) -> None:
    record = roles_record()
    facts = roles_facts()
    change(record, facts)
    report = tools.scan_roles(record, facts)
    assert report["status"] == "FAIL"
    assert report["errors"]


@pytest.mark.parametrize(
    ("record", "facts"),
    [
        pytest.param([], roles_facts(), id="record-not-object"),
        pytest.param(roles_record(), {"diff": []}, id="no-ancestor-fact"),
        pytest.param(roles_record(), {"is_ancestor": True, "diff": [1]}, id="diff-not-text"),
        pytest.param({"implementers": {}}, roles_facts(), id="implementers-not-list"),
    ],
)
def test_scan_roles_rejects_malformed_input(
    tools: Any, record: Any, facts: Any
) -> None:
    with pytest.raises(ValueError):
        tools.scan_roles(record, facts)


# --- digests ---------------------------------------------------------------


def digests_inputs() -> dict[str, Any]:
    source = b"print('a')\n"
    task = b"task log\n"
    one = b"one log\n"
    gates = json.dumps(
        {
            "steps": [
                {"status": "PASS", "log": "one.log", "log_sha256": digest(one)},
                {"status": "FAIL", "log": "two.log", "log_sha256": digest(b"two log\n")},
            ]
        }
    ).encode()
    return {
        "record": {
            "commit": COMMIT,
            "inputs": {"a.py": digest(source)},
            "qualification_checkpoint": {
                "recorded_task_suite": {"raw_sha256": digest(task)},
                "recorded_gate": {
                    "execution_commit": GATE,
                    "receipt_sha256": digest(gates),
                },
            },
        },
        "changed": [RECORD, "scripts/evidence_tools/rem0070.py"],
        "blobs": {f"{COMMIT}:a.py": source},
        "old_files": {
            "task-final.log": task,
            f"pre-gate-{GATE}/gates.json": gates,
            f"pre-gate-{GATE}/one.log": one,
        },
    }


def run_digests(tools: Any, inputs: dict[str, Any]) -> dict[str, Any]:
    return tools.scan_digests(
        inputs["record"], inputs["changed"], inputs["blobs"], inputs["old_files"]
    )


def test_scan_digests_accepts_the_archived_files(tools: Any) -> None:
    report = run_digests(tools, digests_inputs())
    assert report["status"] == "PASS"
    assert report["records"] == [RECORD]
    assert report["record_inputs"] == 1
    assert report["raw_files_checked"] == 3
    assert report["errors"] == []


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda i: i["changed"].append("inputs/normative/ADD.md"), id="changed-input"),
        pytest.param(lambda i: i["changed"].append("reports/evidence/G0/OCOR-DEV-0001.json"), id="changed-evidence"),
        pytest.param(lambda i: i["changed"].append("reports/assurance/OCOR-DEV-REM-0071-RCCAD/OCOR-DEV-REM-0071.json"), id="second-record"),
        pytest.param(lambda i: i["record"]["inputs"].update({"a.py": "0" * 64}), id="pin-digest"),
        pytest.param(lambda i: i["old_files"].update({"task-final.log": b"other\n"}), id="task-digest"),
        pytest.param(lambda i: i["old_files"].update({f"pre-gate-{GATE}/gates.json": b"{}"}), id="receipt-digest"),
        pytest.param(lambda i: i["old_files"].update({f"pre-gate-{GATE}/one.log": b"other\n"}), id="step-log-digest"),
    ],
)
def test_scan_digests_reports_each_divergence(tools: Any, change: Any) -> None:
    inputs = digests_inputs()
    change(inputs)
    report = run_digests(tools, inputs)
    assert report["status"] == "FAIL"
    assert report["errors"]


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda i: i["blobs"].clear(), id="missing-blob"),
        pytest.param(lambda i: i["old_files"].pop("task-final.log"), id="missing-archive"),
        pytest.param(lambda i: (i["old_files"].update({f"pre-gate-{GATE}/gates.json": b"not json"}), i["record"]["qualification_checkpoint"]["recorded_gate"].update(receipt_sha256=digest(b"not json"))), id="invalid-receipt"),
        pytest.param(lambda i: (i["old_files"].update({f"pre-gate-{GATE}/gates.json": b'{"steps": 1}'}), i["record"]["qualification_checkpoint"]["recorded_gate"].update(receipt_sha256=digest(b'{"steps": 1}'))), id="steps-not-list"),
        pytest.param(lambda i: i["record"]["inputs"].update({"a.py": 1}), id="pin-not-text"),
        pytest.param(lambda i: i["changed"].append(2), id="changed-not-text"),
    ],
)
def test_scan_digests_rejects_malformed_input(tools: Any, change: Any) -> None:
    inputs = digests_inputs()
    change(inputs)
    with pytest.raises(ValueError):
        run_digests(tools, inputs)
