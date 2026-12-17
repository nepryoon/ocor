"""Pure projection of the analysis points of the assigned cycle 2 of OCOR-DEV-REM-0068.

Ported from row 197 of the OCOR-DEV-REM-0075 inventory,
``rem-0068-ciclo2/record_cycle2.py``, SHA-256
``b0a71d3e95b2d5bef0d3513b6e97df8f35679a00c8874ddda7c4b2bf2bd85657``. The source
writes the cycle section of the unit record; only the projection of the
analysis points onto the record is transferred: the three fields ``point``,
``disposition`` and ``note``, in the order of the source table. The caller
supplies already acquired data. This module reads no file, runs no process and
takes no Git.
"""

from __future__ import annotations

import ast
from collections.abc import Mapping, Sequence

Row = dict[str, str]
ScanRow = dict[str, object]

FIELDS = ("point", "disposition", "note")

SCANS_SCRIPT = "scripts/validate_current_evidence_head.py"
SCANS_REREAD_CELLS = ("strict_decoding", "types_before_conversion", "finite_numbers")
SCANS_IMPLEMENTER_KEYS = frozenset({"effort", "model", "process", "vendor"})
SCANS_ANCESTRY_COMMITS = (
    "readme_rows",
    "red_class",
    "red_parity",
    "red_decided_expectations",
    "green",
    "readme_sentence",
    "tests_after_green",
)


def _triples(values: object, name: str) -> list[tuple[str, str, str]]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise ValueError(f"{name}: not a sequence of triples")
    out: list[tuple[str, str, str]] = []
    for item in values:
        if (
            isinstance(item, (str, bytes))
            or not isinstance(item, Sequence)
            or len(item) != 3
        ):
            raise ValueError(f"{name}: item is not a triple")
        point, disposition, note = item
        for value in (point, disposition, note):
            if type(value) is not str or not value:
                raise ValueError(f"{name}: field is not a non-empty string")
        out.append((point, disposition, note))
    return out


def analysis_points(points: object) -> list[Row]:
    """Project the POINTS triples onto the record entries.

    The source comprehension is
    ``[{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]``: the
    order is kept and the record entry carries exactly those three fields. Later
    keys of the record entry, such as ``after_the_preventive_review``, are not
    part of the projection.
    """
    return [
        {"disposition": disposition, "note": note, "point": point}
        for point, disposition, note in _triples(points, "points")
    ]


def record_points(entries: object) -> list[tuple[str, str, str]]:
    """The three fields of each record entry, in order; other keys are ignored."""
    if isinstance(entries, (str, bytes)) or not isinstance(entries, Sequence):
        raise ValueError("entries: not a sequence of mappings")
    out: list[tuple[str, str, str]] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("entry is not a mapping")
        values: list[str] = []
        for field in FIELDS:
            value = entry.get(field)
            if type(value) is not str or not value:
                raise ValueError(f"entry field {field}")
            values.append(value)
        out.append((values[0], values[1], values[2]))
    return out


def points_coincide(points: object, entries: object) -> bool:
    """Whether the record entries coincide with the analysis triples in order."""
    return _triples(points, "points") == record_points(entries)


def _scans_mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    for key in value:
        if type(key) is not str:
            raise ValueError(f"{field} has a non-string key")
    return value


def _scans_sequence(value: object, field: str) -> list[object]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{field} is not a list")
    return list(value)


def _scans_string(value: object, field: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{field} is not a non-empty string")
    return value


def _scans_text(value: object, field: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field} is not a string")
    return value


def _scans_strings(value: object, field: str) -> list[str]:
    return [_scans_string(item, f"{field}[]") for item in _scans_sequence(value, field)]


def _scans_integer(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} is not an integer")
    return value


def _scans_field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field}.{key} is missing")
    return value[key]


def _scans_cycle(document: Mapping[str, object]) -> Mapping[str, object]:
    return _scans_mapping(
        _scans_field(document, "assigned_cycle_1", "record"), "assigned_cycle_1"
    )


def _scans_commit(document: Mapping[str, object]) -> str:
    return _scans_string(_scans_field(document, "commit", "record"), "record.commit")


def _scans_top_level(source: object, field: str) -> list[tuple[str, int]]:
    text = _scans_text(source, field)
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        raise ValueError(f"{field} is not Python source: {exc}") from exc
    return [
        (node.name, node.lineno)
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.ClassDef))
    ]


def scans_cells(
    record: object,
    function_lines: object,
    collect_exit: object,
    collected: object,
) -> ScanRow:
    """Check the cell scan and the oracle rows of the assigned cycle 1 of REM-0068.

    Ported from row 298 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0068-ciclo1/record/scans.py``, SHA-256
    ``4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd``,
    the ``cells`` mode. The source reads the unit record, resolves the
    definition lines from Git and runs ``pytest --collect-only`` on the cited
    tests. Only the transformation is transferred: the caller supplies the
    decoded record, the definition lines, the collection exit code and the
    collected identifiers, and receives the report the source prints, with
    its errors and counts. It does not read files, does not run Git or pytest,
    does not print and does not reproduce the exit code. The ``head`` field of
    the source report comes from the worktree and is not reproduced.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module. A row whose fields have the wrong shape is reported as an error
    instead of stopping the scan, as in the source.
    """
    document = _scans_mapping(record, "record")
    cycle = _scans_cycle(document)
    raw_lines = _scans_mapping(function_lines, "function_lines")
    lines: dict[str, int] = {}
    for name, line in raw_lines.items():
        lines[_scans_string(name, "function_lines key")] = _scans_integer(
            line, f"function_lines[{name}]"
        )
    exit_code = _scans_integer(collect_exit, "collect_exit")
    collected_set = set(_scans_strings(collected, "collected"))
    self_check = _scans_mapping(
        _scans_field(cycle, "self_check", "assigned_cycle_1"), "self_check"
    )
    rows = [
        _scans_mapping(item, "self_check.cell_scan[]")
        for item in _scans_sequence(
            _scans_field(self_check, "cell_scan", "self_check"), "self_check.cell_scan"
        )
    ]
    oracle_rows = [
        _scans_mapping(item, "self_check.oracle_rows[]")
        for item in _scans_sequence(
            _scans_field(self_check, "oracle_rows", "self_check"),
            "self_check.oracle_rows",
        )
    ]
    errors: list[str] = []
    counts = {"FIXED": 0, "N/A": 0, "PASS": 0}
    cell_total = 0
    tests: set[str] = set()
    for index, row in enumerate(rows):
        label = f"row {index} {row.get('function')}"
        for key in ("file", "function", "class_name", "outcome_now"):
            if not isinstance(row.get(key), str) or not row.get(key):
                errors.append(f"{label}: missing {key}")
        if row.get("file") != SCANS_SCRIPT:
            errors.append(f"{label}: unexpected file")
        if lines.get(str(row.get("function", ""))) != row.get("line"):
            errors.append(
                f"{label}: line {row.get('line')} is not the definition line "
                f"{lines.get(str(row.get('function', '')))}"
            )
        negative = row.get("negative_tests")
        if not isinstance(negative, list) or not negative:
            errors.append(f"{label}: no negative test")
            negative = []
        for test in negative:
            if not isinstance(test, str) or test.count("::") != 2:
                errors.append(f"{label}: test id is not path::class::function: {test}")
            else:
                tests.add(test)
        checks = row.get("checks")
        if not isinstance(checks, Mapping) or not checks:
            errors.append(f"{label}: no checks")
            continue
        for name, cell in checks.items():
            if type(name) is not str:
                raise ValueError(f"{label}: check name is not a string")
            cell_total += 1
            if not isinstance(cell, str):
                errors.append(f"{label}/{name}: cell is not text")
                continue
            kind = next(
                (item for item in ("FIXED", "N/A", "PASS") if cell.startswith(item + ". ")),
                None,
            )
            if kind is None:
                errors.append(
                    f"{label}/{name}: cell does not start with PASS, FIXED or N/A"
                )
                continue
            counts[kind] += 1
            rest = cell[len(kind) + 2 :].strip()
            if kind == "N/A" and (len(rest) < 25 or not rest.endswith(".")):
                errors.append(f"{label}/{name}: N/A without a reason of one sentence")
            if (
                kind == "N/A"
                and row.get("rereads_stored_data")
                and name in SCANS_REREAD_CELLS
            ):
                errors.append(
                    f"{label}/{name}: N/A on a path that rereads stored data"
                )
            if kind == "FIXED" and "Class: " not in cell:
                errors.append(f"{label}/{name}: FIXED does not name the class")
    for index, row in enumerate(oracle_rows):
        label = f"oracle row {index} {row.get('function')}"
        test = row.get("test")
        if not isinstance(test, str) or test.count("::") != 2:
            errors.append(f"{label}: test id is not path::class::function")
        else:
            tests.add(test)
        cases = row.get("cases")
        if isinstance(cases, bool) or not isinstance(cases, int) or cases <= 0:
            errors.append(f"{label}: cases is not a positive integer")
        if lines.get(str(row.get("function", ""))) != row.get("line"):
            errors.append(f"{label}: line is not the definition line")
        for key in ("oracle", "class_name", "outcome", "section"):
            if not isinstance(row.get(key), str) or not row.get(key):
                errors.append(f"{label}: missing {key}")
    for test in sorted(tests):
        if test not in collected_set:
            errors.append(f"test not collected: {test}")
    if exit_code != 0:
        errors.append(f"pytest --collect-only exit {exit_code}")
    return {
        "cells": cell_total,
        "collect_exit_code": exit_code,
        "collected": len(collected_set),
        "counts": counts,
        "errors": errors,
        "execution_commit": _scans_commit(document),
        "oracle_rows": len(oracle_rows),
        "rows": len(rows),
        "section": "SELF-CHECK-CELL-SCAN (2026-11-09)",
        "tests_cited": len(tests),
    }


def scans_roles(record: object, ancestors: object) -> ScanRow:
    """Compare the facts the REM-0068 record states in more than one place.

    Ported from row 298 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0068-ciclo1/record/scans.py``, SHA-256
    ``4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd``,
    the ``roles`` mode. The source reads the unit record and asks Git whether
    seven named commits are ancestors of the execution commit. Only the
    comparison is transferred: the caller supplies the decoded record and the
    set of commits it has already established as ancestors of the execution
    commit, and receives the errors, the number of compared fields and the
    status. It does not run Git, does not print and does not reproduce the
    exit code. The ``head`` field of the source report is not reproduced.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scans_mapping(record, "record")
    cycle = _scans_cycle(document)
    ancestor_set = set(_scans_strings(ancestors, "ancestors"))
    commit = _scans_commit(document)
    errors: list[str] = []
    compared = 0

    def same(name: str, left: object, right: object) -> None:
        nonlocal compared
        compared += 1
        if left != right:
            errors.append(f"{name}: {left!r} != {right!r}")

    commits = _scans_mapping(
        _scans_field(cycle, "commits", "assigned_cycle_1"), "commits"
    )
    tests_after_green = _scans_mapping(
        _scans_field(commits, "tests_after_green", "commits"), "commits.tests_after_green"
    )
    green = _scans_mapping(_scans_field(commits, "green", "commits"), "commits.green")
    inputs = _scans_mapping(_scans_field(document, "inputs", "record"), "record.inputs")
    implementer = _scans_mapping(
        _scans_field(cycle, "implementer", "assigned_cycle_1"), "implementer"
    )
    implementers = [
        _scans_mapping(item, "implementers_of_the_unit[]")
        for item in _scans_sequence(
            _scans_field(cycle, "implementers_of_the_unit", "assigned_cycle_1"),
            "implementers_of_the_unit",
        )
    ]
    if not implementers:
        raise ValueError("implementers_of_the_unit is empty")
    analysis = _scans_mapping(
        _scans_field(cycle, "analysis", "assigned_cycle_1"), "analysis"
    )
    analyst = _scans_mapping(_scans_field(analysis, "analyst", "analysis"), "analysis.analyst")
    review = _scans_mapping(
        _scans_field(cycle, "preventive_review", "assigned_cycle_1"), "preventive_review"
    )
    reviewer = _scans_mapping(
        _scans_field(review, "reviewer", "preventive_review"), "preventive_review.reviewer"
    )
    decisions = _scans_mapping(
        _scans_field(cycle, "decisions", "assigned_cycle_1"), "decisions"
    )
    verdict = _scans_mapping(
        _scans_field(cycle, "verdict_under_repair", "assigned_cycle_1"),
        "verdict_under_repair",
    )
    commit_role = _scans_field(document, "commit_role", "record")
    if not isinstance(commit_role, (str, list)):
        raise ValueError("record.commit_role is neither text nor a list")
    green_expectations = _scans_mapping(
        _scans_field(cycle, "green_expectations", "assigned_cycle_1"),
        "green_expectations",
    )
    decisions_roles = _scans_field(decisions, "roles", "decisions")
    roles_source = _scans_field(cycle, "roles_source", "assigned_cycle_1")
    verifier = _scans_mapping(
        _scans_field(cycle, "verifier", "assigned_cycle_1"), "verifier"
    )
    excluded = set(
        _scans_strings(
            _scans_field(verifier, "excluded_vendors", "verifier"),
            "verifier.excluded_vendors",
        )
    )

    same(
        "execution commit of the cycle and commit of the record",
        _scans_field(cycle, "execution_commit", "assigned_cycle_1"),
        commit,
    )
    same(
        "commit of the tests after GREEN and execution commit",
        _scans_field(tests_after_green, "commit", "commits.tests_after_green"),
        commit,
    )
    same(
        "script digest of the GREEN and input digest of the record",
        _scans_field(green, "script_sha256", "commits.green"),
        _scans_field(inputs, SCANS_SCRIPT, "record.inputs"),
    )
    same("implementer and last implementer of the unit", implementer, implementers[-1])
    same(
        "analyst and preventive reviewer are the same model",
        {key: _scans_field(analyst, key, "analysis.analyst") for key in ("model", "process", "vendor", "effort")},
        reviewer,
    )
    same("source of the roles", roles_source, decisions_roles)
    same(
        "assignment of the reviewer",
        _scans_field(review, "assignment", "preventive_review"),
        roles_source,
    )
    same(
        "verdict under repair in commit_role",
        _scans_field(verdict, "id", "verdict_under_repair") in commit_role,
        True,
    )
    same(
        "claims",
        _scans_field(cycle, "claims_unchanged", "assigned_cycle_1"),
        _scans_field(document, "claims", "record"),
    )
    same(
        "vf004",
        _scans_field(cycle, "vf004_schema_conformance", "assigned_cycle_1"),
        "NOT_CORRECTED",
    )
    same(
        "rewritten expectation listed once",
        len(
            _scans_sequence(
                _scans_field(green_expectations, "rewritten", "green_expectations"),
                "green_expectations.rewritten",
            )
        ),
        1,
    )
    manifest_role = _scans_mapping(
        _scans_field(decisions, "e1_manifest_role", "decisions"), "decisions.e1_manifest_role"
    )
    same(
        "decision file digest of the E1 request",
        len(_scans_text(_scans_field(manifest_role, "file_sha256", "decisions.e1_manifest_role"), "decisions.e1_manifest_role.file_sha256")),
        64,
    )
    vendors = {
        _scans_string(_scans_field(item, "vendor", "implementers_of_the_unit[]"), "implementers_of_the_unit[].vendor")
        for item in implementers
    } | {
        _scans_string(_scans_field(reviewer, "vendor", "preventive_review.reviewer"), "preventive_review.reviewer.vendor")
    }
    compared += 1
    if not vendors <= excluded:
        errors.append(f"excluded vendors do not contain {sorted(vendors)}")
    compared += 1
    if _scans_string(_scans_field(verifier, "vendor", "verifier"), "verifier.vendor") in excluded:
        errors.append("the verifier vendor is among the excluded vendors")
    for name in SCANS_ANCESTRY_COMMITS:
        entry = _scans_mapping(_scans_field(commits, name, "commits"), f"commits.{name}")
        entry_commit = _scans_string(
            _scans_field(entry, "commit", f"commits.{name}"), f"commits.{name}.commit"
        )
        compared += 1
        if entry_commit not in ancestor_set:
            errors.append(
                f"{name}: {entry_commit} is not an ancestor of the execution commit"
            )
    for _key in ("model", "process", "vendor"):
        compared += 1
        if set(implementer) != SCANS_IMPLEMENTER_KEYS:
            errors.append("implementer keys differ from effort, model, process, vendor")
            break
    return {
        "compared": compared,
        "errors": errors,
        "execution_commit": commit,
        "section": "RECORD-ROLES-COHERENCE-SCAN (2026-11-09)",
    }


def scans_paths(
    record: object,
    script_source: object,
    old_script_source: object,
    changed_files: object,
) -> ScanRow:
    """Check the path inventory declared by the REM-0068 record.

    Ported from row 298 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0068-ciclo1/record/scans.py``, SHA-256
    ``4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd``,
    the ``paths`` mode. The source reads the unit record, two revisions of the
    validated script from Git and the changed paths of a fixed range. Only the
    transformation is transferred: the caller supplies the decoded record, the
    two script sources already decoded and the changed paths, and receives the
    report the source prints, with its errors and measures. It does not read
    files, does not run Git, does not print and does not reproduce the exit
    code. The ``head`` field of the source report is not reproduced.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scans_mapping(record, "record")
    cycle = _scans_cycle(document)
    inventory = _scans_mapping(
        _scans_field(cycle, "path_inventory", "assigned_cycle_1"), "path_inventory"
    )
    nodes = _scans_top_level(script_source, "script_source")
    lines = dict(nodes)
    old = {name for name, _line in _scans_top_level(old_script_source, "old_script_source")}
    changed = _scans_strings(changed_files, "changed_files")
    errors: list[str] = []
    declared_count = _scans_integer(
        _scans_field(inventory, "function_and_class_count", "path_inventory"),
        "path_inventory.function_and_class_count",
    )
    if len(nodes) != declared_count:
        errors.append(f"function and class count {len(nodes)} != {declared_count}")
    declared_lines = _scans_mapping(
        _scans_field(inventory, "lines", "path_inventory"), "path_inventory.lines"
    )
    for name, line in declared_lines.items():
        name_text = _scans_string(name, "path_inventory.lines key")
        line_number = _scans_integer(line, f"path_inventory.lines[{name_text}]")
        if lines.get(name_text) != line_number:
            errors.append(f"{name_text}: line {line_number} != {lines.get(name_text)}")
    self_check = _scans_mapping(
        _scans_field(cycle, "self_check", "assigned_cycle_1"), "self_check"
    )
    rows = {
        _scans_string(
            _scans_field(
                _scans_mapping(item, "self_check.cell_scan[]"),
                "function",
                "self_check.cell_scan[]",
            ),
            "self_check.cell_scan[].function",
        )
        for item in _scans_sequence(
            _scans_field(self_check, "cell_scan", "self_check"), "self_check.cell_scan"
        )
    }
    new_functions = _scans_strings(
        _scans_field(inventory, "new_functions", "path_inventory"),
        "path_inventory.new_functions",
    )
    changed_functions = _scans_strings(
        _scans_field(inventory, "changed_functions", "path_inventory"),
        "path_inventory.changed_functions",
    )
    helpers = set(
        _scans_strings(
            _scans_field(inventory, "helpers_without_a_row", "path_inventory"),
            "path_inventory.helpers_without_a_row",
        )
    )
    for name in [*new_functions, *changed_functions]:
        if name not in lines:
            errors.append(f"{name}: not defined at the execution commit")
        if name not in rows and name not in helpers:
            errors.append(f"{name}: neither a row nor a written reason")
    for name in _scans_strings(
        _scans_field(inventory, "removed_functions", "path_inventory"),
        "path_inventory.removed_functions",
    ):
        if name in lines:
            errors.append(f"{name}: still defined")
    added = sorted(set(lines) - old)
    if added != sorted(new_functions):
        errors.append(f"new functions measured {added} != recorded {sorted(new_functions)}")
    changeset_files = set(
        _scans_strings(
            _scans_field(inventory, "changeset_files", "path_inventory"),
            "path_inventory.changeset_files",
        )
    )
    for name in changed:
        if name not in changeset_files:
            errors.append(f"changed file without an entry: {name}")
    return {
        "changed_files_measured": changed,
        "errors": errors,
        "execution_commit": _scans_commit(document),
        "function_and_class_count": len(nodes),
        "new_functions_measured": added,
        "rows": len(rows),
        "section": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
    }
