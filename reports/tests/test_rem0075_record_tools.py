"""REM-0075: the record tooling rejects malformed input with a typed error.

The record tooling reads the self-check inventory, the unit record and Git
objects. ``SELF-CHECK-CHECKLIST`` and ``SELF-CHECK-CLASS-COVERAGE`` require a
negative test for every parsing path: non-canonical JSON numbers, isolated
surrogates, wrong types and malformed record shapes reach a ``ValueError`` (or
the ``error:`` line of ``main``), never an untyped traceback.
"""

from __future__ import annotations

import glob
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "reports/tests/rem0075_record_tools.py"


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rem0075_record_tools", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity", "1e999", "-1e999"])
def test_loads_rejects_non_finite_numbers(token: str) -> None:
    with pytest.raises(ValueError):
        _tool()._loads('{"value": ' + token + "}")


@pytest.mark.parametrize(
    "document",
    ['{"value": "\\ud800"}', '{"\\ud800": "value"}', '{"nested": [{"value": "\\udfff"}]}'],
)
def test_loads_rejects_isolated_surrogates(document: str) -> None:
    with pytest.raises(ValueError):
        _tool()._loads(document)


def test_loads_accepts_a_valid_surrogate_pair() -> None:
    assert _tool()._loads('{"value": "\\ud800\\udc00"}') == {"value": "\U00010000"}


def test_load_rejects_a_malformed_inventory(tmp_path: Path) -> None:
    module = _tool()
    for payload in ([], {"rows": {}}):
        path = tmp_path / "inventory.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError):
            module._load(str(path))


def test_build_table_rejects_a_non_object_row(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_text('{"rows": [1]}', encoding="utf-8")
    with pytest.raises(ValueError):
        _tool().build_table(str(path))


def test_load_rejects_a_non_canonical_number(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_text('{"rows": [], "value": 1e999}', encoding="utf-8")
    with pytest.raises(ValueError):
        _tool()._load(str(path))


@pytest.mark.parametrize("value", [None, 5, "", [], {}])
def test_text_rejects_non_strings(value: Any) -> None:
    with pytest.raises(ValueError):
        _tool()._text(value, "field")


@pytest.mark.parametrize("value", [None, "x", [1], ["x", None], {"x": 1}])
def test_names_rejects_non_string_lists(value: Any) -> None:
    with pytest.raises(ValueError):
        _tool()._names(value, "field")


@pytest.mark.parametrize(
    "document",
    [
        {},
        {"self_check": []},
        {"self_check": {"table": {}}},
        {"self_check": {"table": [1]}},
        {"self_check": {"table": [{"tests": "x", "checks": {}}]}},
        {"self_check": {"table": [{"tests": [1], "checks": {}}]}},
        {"self_check": {"table": [{"tests": [], "checks": []}]}},
        {"self_check": {"table": [{"tests": [], "checks": {"a": 1}}]}},
    ],
)
def test_table_rejects_malformed_rows(document: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        _tool()._table(document)


@pytest.mark.parametrize(
    "document",
    [
        {},
        {"provenance_index": []},
        {"provenance_index": {"files": {}}},
        {"provenance_index": {"files": [1]}},
        {"provenance_index": {"files": [{"path": "x"}]}},
        {"provenance_index": {"files": [{"path": 5, "execution_commit": "a", "sha256": "b"}]}},
        {"provenance_index": {"files": [{"path": "x\n", "execution_commit": "a" * 40, "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "/abs/x", "execution_commit": "a" * 40, "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "a/../x", "execution_commit": "a" * 40, "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "x", "execution_commit": "non-ascii-\u00e8", "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "x", "execution_commit": "a" * 39, "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "x", "execution_commit": "A" * 40, "sha256": "b" * 64}]}},
        {"provenance_index": {"files": [{"path": "x", "execution_commit": "a" * 40, "sha256": "zz"}]}},
        {"provenance_index": {"files": [{"path": "x", "execution_commit": "a" * 40, "sha256": "B" * 64}]}},
    ],
)
def test_provenance_rejects_malformed_entries(document: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        _tool()._provenance(document)


def _valid_artefact(**change: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "deposited_sha256": "c" * 64,
        "origin_path": "~/.ocor-codex/rem-0075/x.json",
        "original_sha256": "b" * 64,
        "redacted": True,
        "redactions": {"home_path": 1},
        "repository_path": "reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/x.json",
        "scan": {
            "classes": sorted(_tool()._deposit().CLASSES),
            "result": "PASS",
            "tool": "scripts/evidence_tools/deposit.py",
            "tool_sha256": "d" * 64,
        },
    }
    entry.update(change)
    return entry


def test_artefacts_accepts_the_closed_deposit_model() -> None:
    module = _tool()
    entry = _valid_artefact()
    assert module._artefacts({"provenance_index": {"artefacts": [entry]}}) == [entry]


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"original_commit": "a" * 40}, id="original-commit-refused"),
        pytest.param({"path": "reports/assurance/x.json"}, id="unknown-key"),
        pytest.param({"repository_path": "/abs.json"}, id="absolute-path"),
        pytest.param({"repository_path": "reports/evidence/x.json"}, id="outside-directory"),
        pytest.param({"origin_path": "/home/someone/x.json"}, id="origin-not-tilde"),
        pytest.param({"origin_path": ""}, id="origin-empty"),
        pytest.param({"original_sha256": "zz"}, id="original-not-digest"),
        pytest.param({"deposited_sha256": "C" * 64}, id="deposited-not-lowercase"),
        pytest.param({"redacted": "yes"}, id="redacted-not-boolean"),
        pytest.param({"redacted": False}, id="redacted-false-with-counts"),
        pytest.param({"redactions": {}}, id="no-counts-with-redacted"),
        pytest.param({"redactions": {"unknown": 1}}, id="unknown-class"),
        pytest.param({"redactions": {"home_path": 0}}, id="zero-count"),
        pytest.param({"redactions": {"home_path": True}}, id="boolean-count"),
        pytest.param({"scan": {}}, id="scan-empty"),
        pytest.param({"scan": {**_valid_artefact()["scan"], "result": "FAIL"}}, id="scan-not-pass"),
        pytest.param({"scan": {**_valid_artefact()["scan"], "tool": "grep"}}, id="scan-other-tool"),
        pytest.param({"scan": {**_valid_artefact()["scan"], "tool_sha256": "x"}}, id="scan-bad-digest"),
        pytest.param({"scan": {**_valid_artefact()["scan"], "classes": []}}, id="scan-no-classes"),
    ],
)
def test_artefacts_rejects_malformed_entries(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        _tool()._artefacts({"provenance_index": {"artefacts": [_valid_artefact(**change)]}})



def test_main_translates_a_subprocess_timeout(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    module = _tool()
    record = tmp_path / "record.json"
    record.write_text(
        json.dumps(
            {
                "provenance_index": {
                    "files": [
                        {"path": "x.py", "execution_commit": "a" * 40, "sha256": "b" * 64}
                    ]
                }
            }
        ),
        encoding="utf-8",
    )

    def timeout(*args: Any, **kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd="git show", timeout=60)

    monkeypatch.setattr(module.subprocess, "run", timeout)
    monkeypatch.setattr(
        sys, "argv", ["rem0075_record_tools.py", "--mode", "digests", "--record", str(record)]
    )
    assert module.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: ")
    assert "Traceback" not in captured.err


def test_targets_come_only_from_the_declared_tools() -> None:
    module = _tool()
    assert module._targets('TOOL = ROOT / "reports/tests/rem0075_record_tools.py"') == set()
    assert module._targets('TOOL = ROOT / "scripts/evidence_tools/rem0046.py"') == {"rem0046"}
    assert module._targets('EQUIVALENCE = TOOL.with_name("guard_equivalence.py")') == {
        "guard_equivalence"
    }
    assert module._targets('MODULES = ("rem0019", "check_evidence")') == {
        "rem0019",
        "check_evidence",
    }


def test_oracle_names_a_differential_test_or_its_absence() -> None:
    module = _tool()
    absent = module._oracle([], {})
    assert absent["outcome"] == "NO_ORACLE"
    assert absent["statement"].startswith("no differential, property or source-equivalence test")
    test = "reports/tests/test_x.py::test_backup_oracle"
    assert module._oracle([test], {test: (3, 0)}) == {
        "cases": 3,
        "outcome": "PASS",
        "test": test,
    }
    assert module._oracle([test], {test: (3, 1)})["outcome"] == "FAIL"
    assert module._oracle([test], {})["outcome"] == "NOT_MEASURED"


def test_outcomes_counts_cases_and_failures(tmp_path: Path) -> None:
    junit = tmp_path / "junit.xml"
    junit.write_text(
        '<testsuite><testcase classname="reports.tests.test_x" name="test_a[1]"/>'
        '<testcase classname="reports.tests.test_x" name="test_a[2]"><failure/></testcase>'
        "</testsuite>",
        encoding="utf-8",
    )
    assert _tool()._outcomes(str(junit)) == {"reports/tests/test_x.py::test_a": (2, 1)}


def test_outcomes_rejects_malformed_xml(tmp_path: Path) -> None:
    junit = tmp_path / "junit.xml"
    junit.write_text("<testsuite>", encoding="utf-8")
    with pytest.raises(ValueError):
        _tool()._outcomes(str(junit))


def test_check_row_reads_junit_counters_as_decimal_text() -> None:
    module = _tool()
    source = module.Module("scripts/evidence_tools/check_evidence.py")
    row = {
        "file": "scripts/evidence_tools/check_evidence.py",
        "function": "check_junit",
        "sources": ["process"],
        "direct": [],
    }
    checks = module._check_row(source, row, [])["checks"]
    assert checks["finite_numbers"].startswith("PASS")
    assert checks["types_before_conversions"].startswith("PASS")


EXECUTION = "a" * 40
BASE = "b" * 40
CHANGED = ["reports/x.json"]


def _role_record_document() -> dict[str, Any]:
    expected = sorted(
        glob.glob("scripts/evidence_tools/*.py")
        + [
            path
            for path in sorted(glob.glob("reports/tests/test_rem0075_*.py"))
            if not path.endswith("test_rem0075_dossier_fingerprints.py")
        ]
        + [
            "reports/tests/rem0075_record_tools.py",
            "reports/tests/rem0075_self_check_inventory.py",
        ]
    )
    return {
        "allowlist_precheck": {"head": EXECUTION, "proven_paths": list(CHANGED)},
        "base_sha": BASE,
        "execution_commit": EXECUTION,
        "implementers": [{"agent": "A", "model": "m", "provider": "V"}],
        "roles": {
            "implementers": [{"process": "A", "model": "m", "vendor": "V"}],
            "preventive_reviewer": {"process": "A", "model": "m", "vendor": "V"},
            "excluded_providers": ["V"],
            "verifier": {"process": "B", "model": "n", "vendor": "W"},
        },
        "pre_campaign_gate": {"head": EXECUTION},
        "preventive_review": {
            "request": "R-pre",
            "reviewer": {"process": "A", "model": "m", "vendor": "V"},
            "reviews": [{"outcome_sha256": "c" * 64, "request": "R-pre"}],
        },
        "independent_verification": {
            "verifier": {"process": "B", "model": "n", "vendor": "W"}
        },
        "self_check": {
            "table": [
                {
                    "tests": [],
                    "checks": {
                        key: "PASS. exercised"
                        for key in (
                            "boundary_digests",
                            "complete_normative_records",
                            "finite_numbers",
                            "processes_and_resources",
                            "strict_decoding",
                            "types_before_conversions",
                        )
                    },
                }
            ],
            "counts": {"N/A": 0, "PASS": 6},
            "rows": 1,
        },
        "provenance_index": {
            "files": [
                {"path": path, "execution_commit": EXECUTION, "sha256": "b" * 64}
                for path in expected
            ]
        },
        "qualification": {},
    }


def test_role_scan_normalises_identity_keys_and_zero_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _tool()
    monkeypatch.setattr(module, "_changed_paths", lambda base, head: list(CHANGED))
    monkeypatch.setattr(module, "_changed_since", lambda commit: [])
    record = tmp_path / "record.json"
    record.write_text(json.dumps(_role_record_document()), encoding="utf-8")
    report = module.scan_roles(str(record))
    assert report["errors"] == []
    assert report["status"] == "PASS"


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("allowlist-head", "allowlist_precheck"),
        ("gate-head", "pre_campaign_gate"),
        ("missing-path", "allowlist_precheck"),
        ("malformed-outcome", "preventive_review"),
        ("request-not-listed", "preventive_review"),
        ("missing-trace", "allowlist_precheck"),
    ],
)
def test_role_scan_rejects_a_trace_that_does_not_describe_the_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str, expected: str
) -> None:
    module = _tool()
    monkeypatch.setattr(module, "_changed_paths", lambda base, head: list(CHANGED))
    monkeypatch.setattr(module, "_changed_since", lambda commit: [])
    document = _role_record_document()
    if mutation == "allowlist-head":
        document["allowlist_precheck"]["head"] = "d" * 40
    elif mutation == "gate-head":
        document["pre_campaign_gate"]["head"] = "d" * 40
    elif mutation == "missing-path":
        document["allowlist_precheck"]["proven_paths"] = []
    elif mutation == "malformed-outcome":
        document["preventive_review"]["reviews"][0]["outcome_sha256"] = "not-a-digest"
    elif mutation == "request-not-listed":
        document["preventive_review"]["request"] = "R-other-pre"
    else:
        del document["allowlist_precheck"]
    record = tmp_path / "record.json"
    record.write_text(json.dumps(document), encoding="utf-8")
    report = module.scan_roles(str(record))
    assert report["status"] == "FAIL"
    assert any(expected in error for error in report["errors"])


def test_role_scan_reports_a_git_failure_without_an_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _tool()

    def broken(base: str, head: str) -> list[str]:
        raise ValueError("git diff failed")

    monkeypatch.setattr(module, "_changed_paths", broken)
    monkeypatch.setattr(module, "_changed_since", lambda commit: [])
    record = tmp_path / "record.json"
    record.write_text(json.dumps(_role_record_document()), encoding="utf-8")
    report = module.scan_roles(str(record))
    assert report["status"] == "FAIL"
    assert any("git diff failed" in error for error in report["errors"])


def test_role_scan_rejects_an_evidence_path_missing_from_the_precheck(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _tool()
    after = ["reports/after.json"]

    def changed(base: str, head: str) -> list[str]:
        return list(CHANGED) if head == EXECUTION else after

    monkeypatch.setattr(module, "_changed_paths", changed)
    monkeypatch.setattr(module, "_changed_since", lambda commit: after)
    record = tmp_path / "record.json"
    record.write_text(json.dumps(_role_record_document()), encoding="utf-8")
    report = module.scan_roles(str(record))
    assert report["status"] == "FAIL"
    assert any("after the execution commit" in error and "reports/after.json" in error for error in report["errors"])


def test_role_scan_reports_an_unmeasurable_evidence_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _tool()
    monkeypatch.setattr(module, "_changed_paths", lambda base, head: list(CHANGED))

    def unmeasurable(commit: str) -> list[str]:
        raise ValueError("git diff failed for the working tree")

    monkeypatch.setattr(module, "_changed_since", unmeasurable)
    record = tmp_path / "record.json"
    record.write_text(json.dumps(_role_record_document()), encoding="utf-8")
    report = module.scan_roles(str(record))
    assert report["status"] == "FAIL"
    assert any("could not be measured" in error for error in report["errors"])


def test_main_accepts_originals_for_the_digest_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _tool()
    record = tmp_path / "record.json"
    record.write_text("{}", encoding="utf-8")
    seen: dict[str, Any] = {}

    def capture(path: str, **kwargs: Any) -> dict[str, Any]:
        seen.update(kwargs)
        return {"status": "PASS"}

    monkeypatch.setattr(module, "scan_digests", capture)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tool", "--mode", "digests", "--record", str(record), "--originals", str(tmp_path)],
    )
    assert module._main() == 0
    assert seen == {"originals": tmp_path}


@pytest.mark.parametrize(
    "row",
    [
        {"function": 5, "sources": [], "direct": []},
        {"function": "f", "sources": "x", "direct": []},
        {"function": "f", "sources": [], "direct": [1]},
    ],
)
def test_check_row_rejects_untyped_fields(row: dict[str, Any]) -> None:
    module = _tool()
    source = module.Module("scripts/evidence_tools/check_evidence.py")
    with pytest.raises(ValueError):
        module._check_row(source, row, [])


def test_main_reports_a_typed_error_without_a_traceback(tmp_path: Path) -> None:
    record = tmp_path / "record.json"
    record.write_text('{"self_check": {"table": [1]}}', encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(TOOL), "--mode", "roles", "--record", str(record)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.startswith("error: ")
    assert "Traceback" not in completed.stderr


def test_first_test_names_the_absence_of_a_covering_test() -> None:
    assert _tool()._first_test([], "f") == "no test reaches it"


# --- the deposited artefacts are complete, redacted and bound --------------

UNIT = "reports/assurance/OCOR-DEV-REM-0075-RCCAD"
HOST = "testhost"


def _sha(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A temporary repository with one deposited artefact and its record."""
    import shutil

    module = _tool()
    repo = tmp_path / "repo"
    unit = repo / UNIT
    artefacts = unit / "artefacts"
    artefacts.mkdir(parents=True)
    (repo / "scripts/evidence_tools").mkdir(parents=True)
    shutil.copy(Path("scripts/evidence_tools/deposit.py"), repo / "scripts/evidence_tools/deposit.py")
    (unit / "README.md").write_text("clean dossier\n", encoding="utf-8")
    monkeypatch.chdir(repo)
    monkeypatch.setattr(module, "_blob", lambda commit, path: b"tool\n")
    original = b"path /home/" + b"sample-user/x\n"
    name = "a.json"
    path = f"{UNIT}/artefacts/{name}"
    scan = module._deposit().scan(
        original.decode(), hostname=HOST, file=path, known_spiffe={}
    )
    deposited = scan.text.encode()
    (artefacts / name).write_bytes(deposited)
    entry = {
        "deposited_sha256": _sha(deposited),
        "origin_path": f"~/.ocor-codex/rem-0075/{name}",
        "original_sha256": _sha(original),
        "redacted": True,
        "redactions": scan.counts,
        "repository_path": path,
        "scan": {
            "classes": sorted(module._deposit().CLASSES),
            "result": "PASS",
            "tool": "scripts/evidence_tools/deposit.py",
            "tool_sha256": _sha(b"tool\n"),
        },
    }
    record = {
        "artifact_digests": {path: _sha(deposited)},
        "execution_commit": "a" * 40,
        "provenance_index": {
            "artefacts": [entry],
            "deposit_commit": "a" * 40,
            "redactions": scan.registry,
            "spiffe_placeholders": scan.spiffe,
        },
    }
    record_path = unit / "OCOR-DEV-REM-0075.json"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    originals = tmp_path / "originals"
    originals.mkdir()
    (originals / name).write_bytes(original)
    return {
        "artefacts": artefacts,
        "deposited": deposited,
        "entry": entry,
        "module": module,
        "original": original,
        "originals": originals,
        "path": path,
        "record": record,
        "record_path": record_path,
        "unit": unit,
    }


def _rewrite(workspace: dict[str, Any]) -> None:
    workspace["record_path"].write_text(json.dumps(workspace["record"]), encoding="utf-8")


def test_scan_digests_accepts_a_complete_deposit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report == {
        "checked": 1,
        "errors": [],
        "originals": "NOT_EXECUTED",
        "status": "PASS",
    }


def test_scan_digests_compares_originals_only_when_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    report = workspace["module"].scan_digests(
        str(workspace["record_path"]), hostname=HOST, originals=workspace["originals"]
    )
    assert report["originals"] == "PASS"
    assert report["status"] == "PASS"


def test_scan_digests_rejects_an_unindexed_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    (workspace["artefacts"] / "b.json").write_bytes(b"extra\n")
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("without an entry" in error for error in report["errors"])


def test_scan_digests_rejects_an_entry_without_a_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    (workspace["artefacts"] / "a.json").unlink()
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("entry without an artefact" in error for error in report["errors"])


def test_scan_digests_rejects_a_duplicate_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["record"]["provenance_index"]["artefacts"].append(dict(workspace["entry"]))
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("duplicate artefact entry" in error for error in report["errors"])


def test_scan_digests_rejects_a_missing_digest_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["record"]["artifact_digests"].clear()
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("without a digest key" in error for error in report["errors"])


def test_scan_digests_rejects_an_extra_digest_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["record"]["artifact_digests"]["reports/other.json"] = "a" * 64
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("digest key without an artefact" in error for error in report["errors"])


def test_scan_digests_rejects_a_changed_deposited_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    (workspace["artefacts"] / "a.json").write_bytes(workspace["deposited"] + b" ")
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("deposited digest differs" in error for error in report["errors"])


def test_scan_digests_rejects_a_forbidden_class_in_the_artefact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    leaked = b"path /home/" + b"sample-user/x\n"
    (workspace["artefacts"] / "a.json").write_bytes(leaked)
    workspace["record"]["artifact_digests"][workspace["path"]] = _sha(leaked)
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("forbidden class home_path" in error for error in report["errors"])


def test_scan_digests_rejects_a_forbidden_class_in_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["record"]["note"] = "/home/" + "sample-user/x"
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("forbidden class home_path" in error for error in report["errors"])


def test_scan_digests_rejects_a_forbidden_class_in_the_dossier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    (workspace["unit"] / "README.md").write_text("path /home/sample-user/x\n", encoding="utf-8")
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("README.md" in error for error in report["errors"])


def test_scan_digests_rejects_a_registry_that_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["record"]["provenance_index"]["redactions"][0]["count"] = 2
    workspace["record"]["provenance_index"]["redactions"][0]["positions"] = ["line:1", "line:2"]
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("registry differs" in error for error in report["errors"])


def test_scan_digests_rejects_a_tool_fingerprint_from_another_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    workspace["entry"]["scan"]["tool_sha256"] = "e" * 64
    _rewrite(workspace)
    report = workspace["module"].scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "FAIL"
    assert any("tool fingerprint differs" in error for error in report["errors"])


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(lambda w: (w["originals"] / "a.json").unlink(), id="missing"),
        pytest.param(lambda w: (w["originals"] / "a.json").write_bytes(b"other\n"), id="altered"),
        pytest.param(
            lambda w: (w["artefacts"] / "a.json").write_bytes(b"other\n"),
            id="different-redaction",
        ),
    ],
)
def test_scan_digests_rejects_originals_that_do_not_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: Any
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    change(workspace)
    report = workspace["module"].scan_digests(
        str(workspace["record_path"]), hostname=HOST, originals=workspace["originals"]
    )
    assert report["status"] == "FAIL"
    assert report["originals"] == "FAIL"


def test_the_real_record_passes_the_deposit_scan() -> None:
    record = ROOT / UNIT / "OCOR-DEV-REM-0075.json"
    report = _tool().scan_digests(str(record))
    assert report["status"] == "PASS", report["errors"]
    assert report["checked"] >= 12
    assert report["originals"] == "NOT_EXECUTED"


def test_the_spire_producer_never_writes_the_tracked_directory_by_default() -> None:
    spec = importlib.util.spec_from_file_location(
        "rem0075_spire_live_producer",
        ROOT / "reports/tests/test_rem0075_spire_live_denials.py",
    )
    assert spec and spec.loader
    producer = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = producer
    spec.loader.exec_module(producer)
    assert producer.deposit_destination({}) is None
    assert producer.deposit_destination({"OCOR_REM0075_ARTEFACTS": "/tmp/opencode/out"}) == Path(
        "/tmp/opencode/out"
    )
    assert producer.repository_relative(
        [str(ROOT / "scripts/evidence_tools/register_control_plane.py"), "python"]
    ) == ["scripts/evidence_tools/register_control_plane.py", "python"]


def test_scan_digests_fingerprints_the_tool_at_the_execution_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = _workspace(tmp_path, monkeypatch)
    module = workspace["module"]
    seen: list[str] = []

    def blob(commit: str, path: str) -> bytes:
        seen.append(commit)
        return b"tool\n"

    monkeypatch.setattr(module, "_blob", blob)
    workspace["record"]["provenance_index"]["deposit_commit"] = "b" * 40
    _rewrite(workspace)
    report = module.scan_digests(str(workspace["record_path"]), hostname=HOST)
    assert report["status"] == "PASS"
    assert seen == ["a" * 40]


def _git(repository: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments], cwd=repository, check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


def _precheck_repository(
    tmp_path: Path,
    *,
    expected: list[str] | None = None,
    status: str = "PASS",
    detail: str = "[]",
    report: bool = True,
) -> tuple[Path, str, str]:
    """A temporary repository whose validator records what it saw.

    The placeholders are not known to the validator in advance: it fails when
    an expected path is absent, when ``tracked.txt`` was overwritten, or when
    the report row says so.
    """
    repository = tmp_path / "repository"
    repository.mkdir()
    _git(repository, "init", "-q")
    _git(repository, "config", "user.email", "noreply@example.org")
    _git(repository, "config", "user.name", "test")
    (repository / "tracked.txt").write_text("tracked\n", encoding="utf-8")
    validator = repository / "tools/validate.py"
    validator.parent.mkdir()
    validator.write_text(
        "\n".join(
            [
                "import json, pathlib, sys",
                f"expected = {list(expected or [])!r}",
                "seen = sorted(p.as_posix() for p in pathlib.Path('.').rglob('*') if p.is_file() and '.git' not in p.parts)",
                "missing = [p for p in expected if p not in seen]",
                "kept = pathlib.Path('tracked.txt').read_text() == 'tracked\\n'",
                f"status = {status!r} if not missing and kept else 'FAIL'",
                f"detail = {detail!r} if not missing and kept else json.dumps(missing or ['tracked.txt changed'])",
                f"if {report!r}:",
                "    target = pathlib.Path('reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md')",
                "    target.parent.mkdir(parents=True, exist_ok=True)",
                "    target.write_text('| Check | Status | Detail |\\n|---|---|---|\\n| authorized planning-only diff | `%s` | %s |\\n' % (status, detail))",
                "print(json.dumps({'verdict': status, 'missing': missing}, sort_keys=True))",
                "sys.exit(0 if status == 'PASS' else 1)",
            ]
        ),
        encoding="utf-8",
    )
    _git(repository, "add", "-A")
    _git(repository, "commit", "-qm", "base with the validator")
    return repository, _git(repository, "rev-parse", "HEAD"), "tools/validate.py"


def _worktree_listing(repository: Path) -> str:
    return _git(repository, "worktree", "list", "--porcelain")


def test_allowlist_precheck_is_generated_in_a_temporary_worktree(tmp_path: Path) -> None:
    module = _tool()
    planned = ["reports/evidence/G0/new.json", "reports/assurance/unit/record.json"]
    repository, head, validator = _precheck_repository(
        tmp_path, expected=planned + ["tracked.txt"]
    )
    trace = module.generate_allowlist_precheck(
        head, head, planned, repository=repository, validator=validator
    )
    assert trace["head"] == head
    assert trace["base"] == head
    assert trace["plan"] == "PASS"
    assert trace["status"] == "PASS"
    assert trace["evidence_paths"] == planned
    assert trace["proven_paths"] == sorted(planned)
    assert trace["changed_paths_before_execution"] == []
    assert trace["unauthorized"] == []
    assert trace["validator_exit"] == 0
    assert len(trace["stdout_sha256"]) == 64
    assert "rem0075-allowlist-" not in _worktree_listing(repository)


def test_allowlist_precheck_keeps_an_existing_draft(tmp_path: Path) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(tmp_path, expected=["tracked.txt"])
    trace = module.generate_allowlist_precheck(
        head, head, ["tracked.txt"], repository=repository, validator=validator
    )
    assert trace["plan"] == "PASS"
    assert trace["paths"] == ["tracked.txt"]


def test_allowlist_precheck_reports_an_unauthorized_path(tmp_path: Path) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(
        tmp_path, status="FAIL", detail='["reports/other.md"]'
    )
    trace = module.generate_allowlist_precheck(
        head, head, ["reports/evidence/G0/new.json"], repository=repository, validator=validator
    )
    assert trace["plan"] == "FAIL"
    assert trace["status"] == "FAIL"
    assert trace["proven_paths"] == []
    assert trace["unauthorized"] == ["reports/other.md"]
    assert "rem0075-allowlist-" not in _worktree_listing(repository)


def test_allowlist_precheck_refuses_a_dirty_worktree(tmp_path: Path) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(tmp_path)
    (repository / "untracked.txt").write_text("dirty\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not clean"):
        module.generate_allowlist_precheck(
            head, head, ["reports/x.json"], repository=repository, validator=validator
        )
    assert "rem0075-allowlist-" not in _worktree_listing(repository)


def test_allowlist_precheck_removes_the_worktree_without_a_report(tmp_path: Path) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(tmp_path, report=False)
    with pytest.raises(ValueError, match="no planning report"):
        module.generate_allowlist_precheck(
            head, head, ["reports/x.json"], repository=repository, validator=validator
        )
    assert "rem0075-allowlist-" not in _worktree_listing(repository)


@pytest.mark.parametrize("path", ["/absolute.json", "../escape.json", ".git/config", ""])
def test_allowlist_precheck_rejects_a_non_relative_path(tmp_path: Path, path: str) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(tmp_path)
    with pytest.raises(ValueError):
        module.generate_allowlist_precheck(
            head, head, [path], repository=repository, validator=validator
        )


@pytest.mark.parametrize("value", ["", "abc", "Z" * 40, "a" * 39])
def test_allowlist_precheck_rejects_a_non_commit(tmp_path: Path, value: str) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(tmp_path)
    with pytest.raises(ValueError):
        module.generate_allowlist_precheck(
            value, head, ["reports/x.json"], repository=repository, validator=validator
        )
    with pytest.raises(ValueError):
        module.generate_allowlist_precheck(
            head, value, ["reports/x.json"], repository=repository, validator=validator
        )


def test_main_generates_the_allowlist_trace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _tool()
    repository, head, validator = _precheck_repository(
        tmp_path, expected=["reports/x.json"]
    )
    monkeypatch.chdir(repository)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "rem0075_record_tools.py",
            "--mode",
            "allowlist",
            "--base",
            head,
            "--head",
            head,
            "--paths",
            "reports/x.json",
            "--validator",
            validator,
        ],
    )
    assert module._main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["plan"] == "PASS"
    assert report["proven_paths"] == ["reports/x.json"]
