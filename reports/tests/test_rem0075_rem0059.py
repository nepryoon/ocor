"""Oracles for the mechanical scan of the REM-0059 self-check table.

Row 277 of the OCOR-DEV-REM-0075 inventory, ``rem-0059/iter9/cell_scan.py``.
The loop of the source is transcribed below, including its regular expression
and its set of hand-reviewed rows; nothing outside the standard library is
imported and no production module is used by the oracles.
"""

from __future__ import annotations

import importlib.util
import json
import random
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0059.py"

REREAD = ("strict_decoding", "types_before_conversions", "finite_numbers")
REREAD_MARKERS = re.compile(
    r"re-read|reread|rilegg|re-reads|stored|journal|database|\brows?\b|file"
    r"|registry|read-back|scan|git show|output",
    re.I,
)
REVIEWED_NA = {4, 18, 19, 30, 31, 40}


def _source_normalise(stdout: str) -> set[str]:
    """The normalisation of the source, transcribed."""
    collected = {
        (line if line.startswith(("ocor-runtime/", "reports/")) else "ocor-runtime/" + line)
        for line in (raw.split("[")[0] for raw in stdout.splitlines() if "::" in raw)
    }
    collected |= {
        c.rsplit("::", 2)[0] + "::" + c.rsplit("::", 1)[1]
        for c in collected
        if c.count("::") == 2
    }
    return collected


def _source_scan(record: dict[str, Any], stdout: str, returncode: int) -> dict[str, Any]:
    """The loop of the source, transcribed; the subprocess is replaced."""
    sc = record["input_robustness_self_check"]
    cols = list(sc["columns"])
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0, "OTHER": 0}
    cited: set[str] = set()
    for i, row in enumerate(sc["table"], 1):
        for key in ("file", "function", "paths", "tests"):
            if not row.get(key):
                errors.append(f"row {i}: missing {key}")
        checks = row.get("checks", {})
        if set(checks) != set(cols):
            errors.append(f"row {i}: columns {sorted(checks)} differ from {sorted(cols)}")
        rereads = (
            bool(REREAD_MARKERS.search(row.get("paths", "") + " " + row.get("function", "")))
            and i not in REVIEWED_NA
        )
        for col, cell in checks.items():
            text = cell.strip()
            if text.startswith("N/A"):
                counts["N/A"] += 1
                reason = text[3:].lstrip(":- ").strip()
                if len(reason.split()) < 4:
                    errors.append(f"row {i} {col}: N/A without a one-sentence reason")
                if (
                    col in REREAD
                    and rereads
                    and "re-read" not in reason
                    and "no data" not in reason.lower()
                    and "nothing" not in reason.lower()
                    and "in-process" not in reason
                    and "row" not in reason
                ):
                    errors.append(
                        f"row {i} {col}: N/A on a path that reads port/stored data "
                        "without a reason that excludes external data"
                    )
            elif text.startswith("FIXED"):
                counts["FIXED"] += 1
                if not re.search(r"\(", text):
                    errors.append(f"row {i} {col}: FIXED without the class of the defect")
            elif text.startswith("PASS"):
                counts["PASS"] += 1
            else:
                counts["OTHER"] += 1
                errors.append(f"row {i} {col}: cell does not start with PASS, FIXED or N/A")
        for t in row.get("tests", []):
            if "::" not in t:
                errors.append(f"row {i}: test cited without its function: {t}")
            else:
                cited.add(t)
    collected = _source_normalise(stdout)
    for t in sorted(cited):
        if t not in collected:
            errors.append(f"cited test not collected: {t}")
    return {
        "rows": len(sc["table"]),
        "cells": sum(counts.values()),
        "counts": counts,
        "cited_tests": len(cited),
        "collected_cited": len(cited & collected),
        "collect_exit": returncode,
        "errors": errors,
    }


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0059", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(
    number: int,
    columns: tuple[str, ...],
    cells: dict[str, str] | None = None,
    paths: str = "reports/contracts/example.json",
    function: str = "read_contract",
    tests: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "file": f"module_{number}.py",
        "function": function,
        "paths": paths,
        "tests": ["reports/tests/test_x.py::test_a"] if tests is None else tests,
        "checks": dict.fromkeys(columns, "PASS") if cells is None else cells,
    }


def _record(*rows: dict[str, Any], columns: tuple[str, ...] | None = None) -> dict[str, Any]:
    if columns is None:
        columns = tuple(rows[0]["checks"]) if rows else ()
    return {"input_robustness_self_check": {"columns": list(columns), "table": list(rows)}}


COLLECTED = "reports/tests/test_x.py::test_a\n"


def test_clean_record_counts_the_pass_cells(tools: Any) -> None:
    record = _record(_row(1, ("file", "extra")), _row(2, ("file", "extra")))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["counts"] == {"PASS": 4, "FIXED": 0, "N/A": 0, "OTHER": 0}
    assert report["rows"] == 2
    assert report["cells"] == 4
    assert report["errors"] == []
    assert report["cited_tests"] == 1
    assert report["collected_cited"] == 1


def test_missing_row_fields_are_reported(tools: Any) -> None:
    row = _row(1, ("file",), tests=[])
    row["file"] = ""
    del row["function"]
    del row["paths"]
    record = _record(row, columns=("file",))
    report = tools.scan(record, "", 0)
    assert report == _source_scan(record, "", 0)
    assert report["errors"] == [
        "row 1: missing file",
        "row 1: missing function",
        "row 1: missing paths",
        "row 1: missing tests",
    ]


def test_columns_must_match_the_checks(tools: Any) -> None:
    record = _record(_row(1, ("file",)), columns=("file", "extra"))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["errors"] == ["row 1: columns ['file'] differ from ['extra', 'file']"]


def test_na_requires_a_one_sentence_reason(tools: Any) -> None:
    for reason in ("N/A", "N/A: short", "N/A: three words only", "N/A :- four words here"):
        record = _record(_row(1, ("extra",), {"extra": reason}))
        report = tools.scan(record, COLLECTED, 0)
        assert report == _source_scan(record, COLLECTED, 0), reason
        assert report["counts"]["N/A"] == 1
        if len(reason[3:].lstrip(":- ").strip().split()) < 4:
            assert any("one-sentence reason" in error for error in report["errors"]), reason
        else:
            assert not any("one-sentence reason" in error for error in report["errors"]), reason


def test_na_on_a_reread_path_is_refused(tools: Any) -> None:
    columns = ("strict_decoding", "extra")
    record = _record(
        _row(
            1,
            columns,
            {"strict_decoding": "N/A: reviewed by hand in the meeting", "extra": "PASS"},
            paths="journal of the database",
        )
    )
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert any("without a reason that excludes external data" in error for error in report["errors"])


def test_na_on_a_reread_path_with_an_excluding_reason_is_accepted(tools: Any) -> None:
    for reason in (
        "N/A: re-read of an in-memory row",
        "N/A: no data is read here",
        "N/A: nothing external is opened",
        "N/A: in-process object only",
        "N/A: row comes from the caller",
    ):
        record = _record(_row(1, ("strict_decoding",), {"strict_decoding": reason}, paths="file"))
        report = tools.scan(record, COLLECTED, 0)
        assert report == _source_scan(record, COLLECTED, 0), reason
        assert not any("excludes external data" in error for error in report["errors"]), reason


def test_na_on_a_non_reread_column_is_not_checked(tools: Any) -> None:
    record = _record(_row(1, ("extra",), {"extra": "N/A: reviewed by hand in the meeting"}, paths="file"))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert not any("excludes external data" in error for error in report["errors"])


def test_reviewed_rows_are_exempt(tools: Any) -> None:
    for number in sorted(REVIEWED_NA):
        rows = [_row(index, ("strict_decoding",)) for index in range(1, number + 1)]
        rows[number - 1] = _row(
            number,
            ("strict_decoding",),
            {"strict_decoding": "N/A: reviewed by hand in the record"},
            paths="database file",
        )
        record = _record(*rows, columns=("strict_decoding",))
        report = tools.scan(record, COLLECTED, 0)
        assert report == _source_scan(record, COLLECTED, 0), number
        assert not any("excludes external data" in error for error in report["errors"]), number


def test_reread_markers_are_case_insensitive(tools: Any) -> None:
    for paths, function in (("FILE", "read"), ("x", "Output"), ("Scan", "run"), ("rows", "x")):
        record = _record(
            _row(1, ("strict_decoding",), {"strict_decoding": "N/A: reviewed by hand in the meeting"}, paths=paths, function=function)
        )
        report = tools.scan(record, COLLECTED, 0)
        assert report == _source_scan(record, COLLECTED, 0), (paths, function)
        assert any("excludes external data" in error for error in report["errors"]), (paths, function)


def test_fixed_requires_the_class_of_the_defect(tools: Any) -> None:
    record = _record(
        _row(1, ("extra",), {"extra": "FIXED (unicode decode)"}),
        _row(2, ("extra",), {"extra": "FIXED"}),
    )
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["counts"]["FIXED"] == 2
    assert report["errors"] == ["row 2 extra: FIXED without the class of the defect"]


def test_unknown_cell_prefix_is_other(tools: Any) -> None:
    record = _record(_row(1, ("extra",), {"extra": " DONE "}))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["counts"]["OTHER"] == 1
    assert report["errors"] == ["row 1 extra: cell does not start with PASS, FIXED or N/A"]


def test_a_cell_prefix_is_matched_before_the_rest(tools: Any) -> None:
    record = _record(
        _row(1, ("a", "b", "c"), {"a": "PASS with note", "b": "FIXED (x) and more", "c": "N/A: a full sentence of reason"}),
    )
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["counts"] == {"PASS": 1, "FIXED": 1, "N/A": 1, "OTHER": 0}


def test_cited_test_without_its_function_is_an_error_and_not_counted(tools: Any) -> None:
    record = _record(_row(1, ("extra",), tests=["reports/tests/test_x.py", "reports/tests/test_x.py::test_a"]))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["errors"] == ["row 1: test cited without its function: reports/tests/test_x.py"]
    assert report["cited_tests"] == 1


def test_every_cited_test_must_be_collected(tools: Any) -> None:
    record = _record(_row(1, ("extra",), tests=["reports/tests/test_x.py::test_a", "reports/tests/test_x.py::test_b"]))
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["errors"] == ["cited test not collected: reports/tests/test_x.py::test_b"]
    assert report["collected_cited"] == 1


def test_collected_normalisation(tools: Any) -> None:
    stdout = "\n".join(
        [
            "ocor-runtime/tests/tasks/test_a.py::test_one",
            "reports/tests/test_b.py::test_two",
            "tests/tasks/test_c.py::test_three",
            "ocor-runtime/tests/tasks/test_d.py::Class::test_four[param]",
            "ocor-runtime/tests/tasks/test_e.py::test_five[a::b]",
            "no test id here",
            "",
        ]
    )
    assert tools.normalise_collected(stdout) == _source_normalise(stdout)
    assert tools.normalise_collected("") == set()


def test_collect_exit_is_carried_into_the_report(tools: Any) -> None:
    record = _record(_row(1, ("extra",)))
    report = tools.scan(record, COLLECTED, 3)
    assert report == _source_scan(record, COLLECTED, 3)
    assert report["collect_exit"] == 3


def test_cells_count_only_the_checks_cells(tools: Any) -> None:
    record = _record(
        _row(1, ("a", "b"), {"a": "PASS", "b": "N/A: a full sentence of reason"}),
        _row(2, ("a", "b"), {"a": "FIXED (x)", "b": "OTHER"}),
    )
    report = tools.scan(record, COLLECTED, 0)
    assert report == _source_scan(record, COLLECTED, 0)
    assert report["cells"] == 4
    assert report["cells"] == sum(report["counts"].values())


def test_report_key_order_is_the_source_order(tools: Any) -> None:
    report = tools.scan(_record(_row(1, ("extra",))), COLLECTED, 0)
    assert list(report) == [
        "rows",
        "cells",
        "counts",
        "cited_tests",
        "collected_cited",
        "collect_exit",
        "errors",
    ]
    assert list(report["counts"]) == ["PASS", "FIXED", "N/A", "OTHER"]


def test_render_is_the_indented_json_with_a_newline(tools: Any) -> None:
    report = tools.scan(_record(_row(1, ("extra",))), COLLECTED, 0)
    rendered = tools.render(report)
    assert rendered == json.dumps(report, indent=2) + "\n"
    assert json.loads(rendered) == report


def test_exit_code_is_one_only_with_errors(tools: Any) -> None:
    clean = tools.scan(_record(_row(1, ("extra",))), COLLECTED, 0)
    dirty = tools.scan(_record(_row(1, ("extra",), {"extra": "DONE"})), COLLECTED, 0)
    assert tools.exit_code(clean) == 0
    assert tools.exit_code(dirty) == 1


def _generated(rng: random.Random) -> tuple[dict[str, Any], str, int]:
    columns = rng.sample(
        ["strict_decoding", "types_before_conversions", "finite_numbers", "file", "extra", "audit"],
        rng.randint(1, 5),
    )
    rows = []
    ids = [f"reports/tests/test_g{i}.py::test_{j}" for i in range(3) for j in range(3)]
    for number in range(1, rng.randint(2, 9)):
        paths = rng.choice(
            ["reports/contracts/x.json", "database journal", "FILE", "row of output", "consent registry", "plain"]
        )
        function = rng.choice(["read", "Scan", "output_of", "write", "re-read"])
        tests = rng.sample(ids, rng.randint(0, 3))
        if rng.random() < 0.1:
            tests.append("reports/tests/test_g0.py")
        checks = {}
        for column in columns:
            kind = rng.random()
            if kind < 0.45:
                checks[column] = "PASS"
            elif kind < 0.65:
                checks[column] = rng.choice(
                    ["N/A", "N/A: short", "N/A: no data is read here", "N/A: reviewed by hand in the meeting",
                     "N/A: in-process object", "N/A: row from the caller", "N/A: nothing external"]
                )
            elif kind < 0.8:
                checks[column] = rng.choice(["FIXED", "FIXED (unicode decode)", "FIXED (types)"])
            else:
                checks[column] = rng.choice(["DONE", "TODO", " pass "])
        rows.append(
            {
                "file": "" if rng.random() < 0.05 else f"module_{number}.py",
                "function": function,
                "paths": paths,
                "tests": tests,
                "checks": checks,
            }
        )
        if rng.random() < 0.05:
            rows[-1]["checks"].pop(rng.choice(list(rows[-1]["checks"])))
    record = {"input_robustness_self_check": {"columns": columns, "table": rows}}
    cited = sorted({t for row in rows for t in row["tests"] if "::" in t})
    lines = []
    for test in cited:
        if rng.random() < 0.8:
            lines.append(test + ("[param]" if rng.random() < 0.3 else ""))
    if rng.random() < 0.3:
        lines.append("tests/tasks/test_other.py::test_z[1]")
    lines.append("not a test id")
    return record, "\n".join(lines) + "\n", rng.choice([0, 0, 0, 1, 2])


def test_generated_records_match_the_source(tools: Any) -> None:
    rng = random.Random(190_079)
    for _ in range(60):
        record, stdout, returncode = _generated(rng)
        assert tools.scan(record, stdout, returncode) == _source_scan(record, stdout, returncode)


MALFORMED_RECORDS = [
    None,
    [],
    "record",
    {},
    {"input_robustness_self_check": []},
    {"input_robustness_self_check": {"columns": "file", "table": []}},
    {"input_robustness_self_check": {"columns": [1], "table": []}},
    {"input_robustness_self_check": {"columns": [], "table": {}}},
    {"input_robustness_self_check": {"columns": [], "table": [[]]}},
    {"input_robustness_self_check": {"columns": [], "table": [{"checks": []}]}},
    {"input_robustness_self_check": {"columns": ["a"], "table": [{"checks": {"a": 1}}]}},
    {"input_robustness_self_check": {"columns": [], "table": [{"tests": "a::b"}]}},
    {"input_robustness_self_check": {"columns": [], "table": [{"tests": [1]}]}},
    {"input_robustness_self_check": {"columns": [], "table": [{"file": 1}]}},
]


@pytest.mark.parametrize("record", MALFORMED_RECORDS)
def test_scan_rejects_a_malformed_record(tools: Any, record: Any) -> None:
    with pytest.raises(ValueError):
        tools.scan(record, "", 0)


@pytest.mark.parametrize(
    ("stdout", "returncode"),
    [(None, 0), (b"", 0), ("", None), ("", True), ("", 1.0), ("", "0")],
)
def test_scan_rejects_malformed_collection_inputs(tools: Any, stdout: Any, returncode: Any) -> None:
    with pytest.raises(ValueError):
        tools.scan(_record(_row(1, ("extra",))), stdout, returncode)


@pytest.mark.parametrize("stdout", [None, b"", 1, ["a::b"]])
def test_normalise_collected_rejects_malformed_input(tools: Any, stdout: Any) -> None:
    with pytest.raises(ValueError):
        tools.normalise_collected(stdout)


@pytest.mark.parametrize("report", [None, [], "report", {"errors": "no"}])
def test_render_and_exit_reject_a_malformed_report(tools: Any, report: Any) -> None:
    with pytest.raises(ValueError):
        tools.render(report)
    with pytest.raises(ValueError):
        tools.exit_code(report)
