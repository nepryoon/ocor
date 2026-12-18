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


def test_artefacts_rejects_malformed_entries() -> None:
    module = _tool()
    base: dict[str, Any] = {
        "path": "reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/x.json",
        "original_commit": "a" * 40,
        "original_sha256": "b" * 64,
        "deposited_sha256": "c" * 64,
        "scan": {"command": "grep", "outcome": "0", "tool": "grep", "tool_version": "3.11"},
        "redacted": True,
    }
    assert module._artefacts({"provenance_index": {"artefacts": [base]}}) == [base]
    changes: list[dict[str, Any]] = [
        {"path": "/abs.json"},
        {"path": "reports/evidence/x.json"},
        {"original_commit": "a"},
        {"original_sha256": "zz"},
        {"scan": {}},
        {"redacted": "yes"},
        {"redacted": False},
    ]
    for change in changes:
        document = {"provenance_index": {"artefacts": [dict(base, **change)]}}
        with pytest.raises(ValueError):
            module._artefacts(document)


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


def test_role_scan_normalises_identity_keys_and_zero_counts(tmp_path: Path) -> None:
    module = _tool()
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
    record = tmp_path / "record.json"
    record.write_text(
        json.dumps(
            {
                "implementers": [{"agent": "A", "model": "m", "provider": "V"}],
                "roles": {
                    "implementers": [{"process": "A", "model": "m", "vendor": "V"}],
                    "preventive_reviewer": {"process": "A", "model": "m", "vendor": "V"},
                    "excluded_providers": ["V"],
                    "verifier": {"process": "B", "model": "n", "vendor": "W"},
                },
                "preventive_review": {"reviewer": {"process": "A", "model": "m", "vendor": "V"}},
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
                        {"path": path, "execution_commit": "a" * 40, "sha256": "b" * 64}
                        for path in expected
                    ]
                },
                "qualification": {},
            }
        ),
        encoding="utf-8",
    )
    report = module.scan_roles(str(record))
    assert report["errors"] == []
    assert report["status"] == "PASS"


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
