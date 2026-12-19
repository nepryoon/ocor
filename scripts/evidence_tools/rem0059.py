"""Pure historical REM-0059 projection of the self-check cell scan.

Ported from row 277 of the OCOR-DEV-REM-0075 inventory,
``rem-0059/iter9/cell_scan.py``, SHA-256
``b01b28f56d17bcbd2a1a302c88f27156495bc5cd0939b7817630dc680cc6ce8d``. The
source mechanically scans the ``input_robustness_self_check`` table of the
REM-0059 unit record: it requires the row fields, compares the columns of every
row with the declared ones, counts PASS, FIXED, N/A and OTHER cells, checks the
N/A reasons (in particular on paths that re-read stored data), requires FIXED
cells to name the class of the defect, and proves with
``pytest --collect-only`` that every cited test is collected. It prints a JSON
report and exits 1 on any error.

Only the transformation from the decoded record and the collection output to
the report is transferred: the caller runs the collection and supplies its
stdout and exit code. This module runs no process, reads no file, takes no Git
and writes nothing. Where the source would crash on a malformed record, the
port refuses it with ``ValueError``, its typed error.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence

type Row = dict[str, object]

REREAD_COLUMNS = ("strict_decoding", "types_before_conversions", "finite_numbers")
REREAD_MARKERS = re.compile(
    r"re-read|reread|rilegg|re-reads|stored|journal|database|\brows?\b|file"
    r"|registry|read-back|scan|git show|output",
    re.I,
)
REVIEWED_NA = frozenset({4, 18, 19, 30, 31, 40})
ROW_FIELDS = ("file", "function", "paths", "tests")
COUNT_KEYS = ("PASS", "FIXED", "N/A", "OTHER")


def _mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field}: not an object")
    for key in value:
        if type(key) is not str:
            raise ValueError(f"{field}: a key is not a string")
    return value


def _sequence(value: object, field: str) -> Sequence[object]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{field}: not a sequence")
    return value


def _string(value: object, field: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field}: not a string")
    return value


def _integer(value: object, field: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{field}: not an integer")
    return value


def _field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field}: missing {key}")
    return value[key]


def _row_field(row: Mapping[str, object], key: str) -> str:
    """A row field: absent reads as empty, as ``row.get`` does in the source."""
    return _string(row.get(key, ""), key)


def _row_tests(row: Mapping[str, object]) -> list[str]:
    raw = row.get("tests", [])
    return [_string(item, "tests[]") for item in _sequence(raw, "tests")]


def _row_checks(row: Mapping[str, object]) -> dict[str, str]:
    raw = _mapping(row.get("checks", {}), "checks")
    checks: dict[str, str] = {}
    for column, cell in raw.items():
        checks[column] = _string(cell, f"checks[{column}]")
    return checks


def normalise_collected(stdout: object) -> set[str]:
    """The collected identifiers as the source normalises them.

    Every line that contains ``::`` keeps its part before the first ``[``; an
    identifier without the ``ocor-runtime/`` or ``reports/`` prefix is taken
    as relative to ``ocor-runtime``, where pytest may print it; and for every
    identifier with exactly two ``::`` its flattened form (first and last
    segment) is added too.
    """
    text = _string(stdout, "stdout")
    collected = {
        line if line.startswith(("ocor-runtime/", "reports/")) else "ocor-runtime/" + line
        for line in (raw.split("[")[0] for raw in text.splitlines() if "::" in raw)
    }
    collected |= {
        identifier.rsplit("::", 2)[0] + "::" + identifier.rsplit("::", 1)[1]
        for identifier in collected
        if identifier.count("::") == 2
    }
    return collected


def _cell_errors(
    number: int,
    column: str,
    cell: str,
    rereads: bool,
    counts: dict[str, int],
) -> list[str]:
    errors: list[str] = []
    text = cell.strip()
    if text.startswith("N/A"):
        counts["N/A"] += 1
        reason = text[3:].lstrip(":- ").strip()
        if len(reason.split()) < 4:
            errors.append(f"row {number} {column}: N/A without a one-sentence reason")
        if (
            column in REREAD_COLUMNS
            and rereads
            and "re-read" not in reason
            and "no data" not in reason.lower()
            and "nothing" not in reason.lower()
            and "in-process" not in reason
            and "row" not in reason
        ):
            errors.append(
                f"row {number} {column}: N/A on a path that reads port/stored data "
                "without a reason that excludes external data"
            )
    elif text.startswith("FIXED"):
        counts["FIXED"] += 1
        if not re.search(r"\(", text):
            errors.append(f"row {number} {column}: FIXED without the class of the defect")
    elif text.startswith("PASS"):
        counts["PASS"] += 1
    else:
        counts["OTHER"] += 1
        errors.append(f"row {number} {column}: cell does not start with PASS, FIXED or N/A")
    return errors


def scan(record: object, collect_stdout: object, collect_exit: object) -> Row:
    """The report of the source over a decoded record and the collection output.

    ``collect_stdout`` is the text ``pytest --collect-only -q`` printed and
    ``collect_exit`` its exit code. The report has the same keys, in the same
    order, and the same values as the one the source prints.
    """
    document = _mapping(record, "record")
    self_check = _mapping(
        _field(document, "input_robustness_self_check", "record"),
        "input_robustness_self_check",
    )
    columns = [
        _string(column, "columns[]")
        for column in _sequence(_field(self_check, "columns", "input_robustness_self_check"), "columns")
    ]
    table = _sequence(_field(self_check, "table", "input_robustness_self_check"), "table")
    stdout = _string(collect_stdout, "collect_stdout")
    exit_code = _integer(collect_exit, "collect_exit")

    errors: list[str] = []
    counts = dict.fromkeys(COUNT_KEYS, 0)
    cited: set[str] = set()
    for number, raw_row in enumerate(table, 1):
        row = _mapping(raw_row, f"table[{number}]")
        values = {key: _row_field(row, key) for key in ROW_FIELDS[:3]}
        tests = _row_tests(row)
        for key in ROW_FIELDS:
            if not (tests if key == "tests" else values[key]):
                errors.append(f"row {number}: missing {key}")
        checks = _row_checks(row)
        if set(checks) != set(columns):
            errors.append(f"row {number}: columns {sorted(checks)} differ from {sorted(columns)}")
        rereads = bool(
            REREAD_MARKERS.search(values["paths"] + " " + values["function"])
        ) and number not in REVIEWED_NA
        for column, cell in checks.items():
            errors.extend(_cell_errors(number, column, cell, rereads, counts))
        for test in tests:
            if "::" not in test:
                errors.append(f"row {number}: test cited without its function: {test}")
            else:
                cited.add(test)

    collected = normalise_collected(stdout)
    for test in sorted(cited):
        if test not in collected:
            errors.append(f"cited test not collected: {test}")
    return {
        "rows": len(table),
        "cells": sum(counts.values()),
        "counts": counts,
        "cited_tests": len(cited),
        "collected_cited": len(cited & collected),
        "collect_exit": exit_code,
        "errors": errors,
    }


def _report(value: object) -> Mapping[str, object]:
    report = _mapping(value, "report")
    for key in ("rows", "cells", "cited_tests", "collected_cited", "collect_exit"):
        count = _integer(_field(report, key, "report"), f"report.{key}")
        if count < 0:
            raise ValueError(f"report.{key}: negative")
    counts = _mapping(_field(report, "counts", "report"), "report.counts")
    for key in COUNT_KEYS:
        count = _integer(_field(counts, key, "report.counts"), f"report.counts.{key}")
        if count < 0:
            raise ValueError(f"report.counts.{key}: negative")
    for error in _sequence(_field(report, "errors", "report"), "report.errors"):
        _string(error, "report.errors[]")
    return report


def render(report: object) -> str:
    """The printed text of the source: indented JSON and a final newline."""
    return json.dumps(dict(_report(report)), indent=2) + "\n"


def exit_code(report: object) -> int:
    """The exit status of the source: 1 if the report has an error, else 0."""
    errors = _sequence(_field(_report(report), "errors", "report"), "report.errors")
    return 1 if len(errors) else 0
