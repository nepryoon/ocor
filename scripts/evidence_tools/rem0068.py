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

from typing import Any

import ast
import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence

def _reject_non_finite(token: str) -> Any:
    """Reject NaN and Infinity in JSON input: they are not JSON numbers."""
    raise ValueError(f"non-finite JSON number: {token}")


def _finite_float(token: str) -> float:
    """Reject a JSON number that overflows to infinity, such as 1e999."""
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite JSON number: {token}")
    return value


def _reject_surrogates(value: Any) -> None:
    """Reject isolated UTF-16 surrogates produced by JSON escape sequences."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
                    raise ValueError("isolated surrogate in JSON string")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise ValueError("isolated surrogate in JSON string")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def _loads(text: str | bytes, **options: Any) -> Any:
    value = json.loads(
        text, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


def _load(stream: Any, **options: Any) -> Any:
    value = json.load(
        stream, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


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

CYCLE2_RECORD = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json"
CYCLE2_ROLE_KEYS = frozenset({"effort", "model", "process", "vendor"})
CYCLE2_ITALIAN = re.compile(
    r"\b(della|delle|degli|che|non è|perché|questo|questa|sono|anche|oppure|verifica|campagna)\b"
)
CYCLE2_ATTEMPT_FIELDS = (
    "status",
    "admission_level",
    "mode",
    "lanes_admitted",
    "lanes_run",
    "total_duration_seconds",
    "qualifying_scope",
    "selection_scope",
)


def _cycle2_bytes(value: object, field: str) -> bytes:
    if not isinstance(value, bytes):
        raise ValueError(f"{field} is not bytes")
    return value


def _cycle2_optional_bytes(value: object, field: str) -> bytes | None:
    if value is None:
        return None
    return _cycle2_bytes(value, field)


def _cycle2_texts(value: object, trail: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, str):
        found.append((trail, value))
    elif isinstance(value, Mapping):
        for key, item in value.items():
            found.extend(_cycle2_texts(item, f"{trail}/{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_cycle2_texts(item, f"{trail}/{index}"))
    return found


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


def scans_roles_cycle2(
    record: object,
    verdict_file: object,
    campaign_result: object,
    analysis_file: object,
    prereview_outcome: object,
    measure_file: object,
    decision_blob: object,
    git_facts: object,
) -> ScanRow:
    """Compare the cycle-2 facts of the REM-0068 record.

    Ported from row 299 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0068-ciclo2/scans3.py``, SHA-256
    ``aac05fac8ac283c42791491d7d82c31973d194f9d4c014bb0884bfb070437e40``,
    the ``roles`` mode. The source runs the cycle-1 comparisons of
    ``scans2.roles`` and then the cycle-2 comparisons: cycle 2 against cycle 1,
    the verdict under repair against its file, the analysis against its file,
    the candidate against Git commits and the tree, the preventive-review
    outcome against its file, the environment measure, the decisions and the
    language of the free text. Only the cycle-2 part is transferred here: the
    cycle-1 part belongs to ``scans2.py``, which is not an inventory row.
    ``scans_roles`` ports the different cycle-1 script ``record/scans.py``.

    The caller supplies already acquired data: the decoded record, the raw
    bytes of the files (``None`` when the file is absent), and ``git_facts``,
    a mapping with ``head``, ``ancestors`` (the commits established as
    ancestors of ``head``), the two ``diff --name-only`` outputs, the
    ``status --porcelain`` lines, ``blobs`` (``<commit>:<path>`` to bytes),
    ``working_tree`` (path to bytes of the checkout) and ``blob_ids``
    (``<commit>:<path>`` to git object id). ``decision_blob`` is ``git show``
    of the decision commit and file. This function runs no process, reads no
    file, takes no Git, prints nothing and does not reproduce the exit code.
    The ``compared`` count covers only the cycle-2 comparisons; the source
    adds it to the cycle-1 count and reports that sum in
    ``compared_of_cycle_1``.

    When the verdict or analysis file is absent the source appends the error
    and then stops with ``FileNotFoundError``; here the dependent comparisons
    are skipped and the report is returned. Malformed structures raise
    ``ValueError``, the typed error of the module.
    """
    document = _scans_mapping(record, "record")
    commit = _scans_commit(document)
    first = _scans_mapping(
        _scans_field(document, "assigned_cycle_1", "record"), "assigned_cycle_1"
    )
    cycle = _scans_mapping(
        _scans_field(document, "assigned_cycle_2", "record"), "assigned_cycle_2"
    )
    facts = _scans_mapping(git_facts, "git_facts")
    head = _scans_string(_scans_field(facts, "head", "git_facts"), "git_facts.head")
    ancestors = set(
        _scans_strings(_scans_field(facts, "ancestors", "git_facts"), "git_facts.ancestors")
    )
    diff_campaign = _scans_strings(
        _scans_field(facts, "diff_campaign_head_to_verified_head", "git_facts"),
        "git_facts.diff_campaign_head_to_verified_head",
    )
    diff_verified = _scans_strings(
        _scans_field(facts, "diff_verified_head_to_head", "git_facts"),
        "git_facts.diff_verified_head_to_head",
    )
    porcelain = _scans_strings(
        _scans_field(facts, "status_porcelain", "git_facts"), "git_facts.status_porcelain"
    )
    blobs_source = _scans_mapping(_scans_field(facts, "blobs", "git_facts"), "git_facts.blobs")
    blobs = {
        key: _cycle2_bytes(value, f"git_facts.blobs[{key}]")
        for key, value in blobs_source.items()
    }
    tree_source = _scans_mapping(
        _scans_field(facts, "working_tree", "git_facts"), "git_facts.working_tree"
    )
    working_tree = {
        key: _cycle2_bytes(value, f"git_facts.working_tree[{key}]")
        for key, value in tree_source.items()
    }
    ids_source = _scans_mapping(
        _scans_field(facts, "blob_ids", "git_facts"), "git_facts.blob_ids"
    )
    blob_ids = {
        key: _scans_string(value, f"git_facts.blob_ids[{key}]")
        for key, value in ids_source.items()
    }
    decision_bytes = _cycle2_bytes(decision_blob, "decision_blob")
    verdict_bytes = _cycle2_optional_bytes(verdict_file, "verdict_file")
    campaign_bytes = _cycle2_optional_bytes(campaign_result, "campaign_result")
    analysis_bytes = _cycle2_optional_bytes(analysis_file, "analysis_file")
    outcome_bytes = _cycle2_optional_bytes(prereview_outcome, "prereview_outcome")
    measure_bytes = _cycle2_optional_bytes(measure_file, "measure_file")

    errors: list[str] = []
    compared = 0

    def same(name: str, left: object, right: object) -> None:
        nonlocal compared
        compared += 1
        if left != right:
            errors.append(f"cycle 2: {name}: {left!r} != {right!r}")

    def true(name: str, value: object) -> None:
        same(name, bool(value), True)

    def blob_id(reference: str) -> str:
        if reference not in blob_ids:
            raise ValueError(f"git_facts.blob_ids has no {reference}")
        return blob_ids[reference]

    implementer = _scans_mapping(
        _scans_field(cycle, "implementer", "assigned_cycle_2"), "implementer"
    )
    implementers = [
        _scans_mapping(item, "implementers_of_the_unit[]")
        for item in _scans_sequence(
            _scans_field(cycle, "implementers_of_the_unit", "assigned_cycle_2"),
            "implementers_of_the_unit",
        )
    ]
    if not implementers:
        raise ValueError("implementers_of_the_unit is empty")
    analysis = _scans_mapping(_scans_field(cycle, "analysis", "assigned_cycle_2"), "analysis")
    analyst = _scans_mapping(_scans_field(analysis, "analyst", "analysis"), "analysis.analyst")
    review = _scans_mapping(
        _scans_field(cycle, "preventive_review", "assigned_cycle_2"), "preventive_review"
    )
    reviewer = _scans_mapping(
        _scans_field(review, "reviewer", "preventive_review"), "preventive_review.reviewer"
    )
    verifier = _scans_mapping(
        _scans_field(cycle, "verifier", "assigned_cycle_2"), "verifier"
    )
    excluded = set(
        _scans_strings(
            _scans_field(verifier, "excluded_vendors", "verifier"), "verifier.excluded_vendors"
        )
    )
    first_implementer = _scans_mapping(
        _scans_field(first, "implementer", "assigned_cycle_1"), "assigned_cycle_1.implementer"
    )
    first_analysis = _scans_mapping(
        _scans_field(first, "analysis", "assigned_cycle_1"), "assigned_cycle_1.analysis"
    )
    first_review = _scans_mapping(
        _scans_field(first, "preventive_review", "assigned_cycle_1"),
        "assigned_cycle_1.preventive_review",
    )
    first_verifier = _scans_mapping(
        _scans_field(first, "verifier", "assigned_cycle_1"), "assigned_cycle_1.verifier"
    )

    same(
        "assigned cycle number",
        _scans_integer(_scans_field(cycle, "assigned_cycle", "assigned_cycle_2"), "assigned_cycle_2.assigned_cycle"),
        _scans_integer(_scans_field(first, "assigned_cycle", "assigned_cycle_1"), "assigned_cycle_1.assigned_cycle") + 1,
    )
    roles_source = _scans_field(cycle, "roles_source", "assigned_cycle_2")
    same("source of the roles", roles_source, _scans_field(_scans_mapping(_scans_field(cycle, "decisions", "assigned_cycle_2"), "decisions"), "roles", "decisions"))
    same("source of the roles in both cycles", roles_source, _scans_field(first, "roles_source", "assigned_cycle_1"))
    same("implementer in both cycles", implementer, first_implementer)
    same("implementer and last implementer of the unit", implementer, implementers[-1])
    same("implementers of the unit in both cycles", implementers, _scans_sequence(_scans_field(first, "implementers_of_the_unit", "assigned_cycle_1"), "assigned_cycle_1.implementers_of_the_unit"))
    same("analyst in both cycles", analyst, _scans_mapping(_scans_field(first_analysis, "analyst", "analysis"), "analysis.analyst"))
    same(
        "analyst and preventive reviewer are the same model",
        {key: _scans_field(analyst, key, "analysis.analyst") for key in sorted(CYCLE2_ROLE_KEYS)},
        reviewer,
    )
    same("preventive reviewer in both cycles", reviewer, _scans_mapping(_scans_field(first_review, "reviewer", "preventive_review"), "preventive_review.reviewer"))
    same("reserve flag of the reviewer in both cycles", _scans_field(review, "reviewer_is_reserve", "preventive_review"), _scans_field(first_review, "reviewer_is_reserve", "preventive_review"))
    same("assignment of the reviewer", _scans_field(review, "assignment", "preventive_review"), roles_source)
    for name in ("implementer",):
        same(f"keys of {name}", set(implementer), CYCLE2_ROLE_KEYS)
    same("keys of the analyst", set(analyst), CYCLE2_ROLE_KEYS)
    same("keys of the reviewer", set(reviewer), CYCLE2_ROLE_KEYS)
    for key in sorted(CYCLE2_ROLE_KEYS):
        same(f"assigned verifier {key} in both cycles", _scans_field(verifier, key, "verifier"), _scans_field(first_verifier, key, "verifier"))
    same("reserve verifier in both cycles", _scans_field(verifier, "reserve", "verifier"), _scans_field(first_verifier, "reserve", "verifier"))
    same("excluded vendors in both cycles", _scans_field(verifier, "excluded_vendors", "verifier"), _scans_field(first_verifier, "excluded_vendors", "verifier"))
    vendors = {
        _scans_string(_scans_field(item, "vendor", "implementers_of_the_unit[]"), "implementers_of_the_unit[].vendor")
        for item in implementers
    } | {
        _scans_string(_scans_field(reviewer, "vendor", "preventive_review.reviewer"), "preventive_review.reviewer.vendor"),
        _scans_string(_scans_field(analyst, "vendor", "analysis.analyst"), "analysis.analyst.vendor"),
    }
    true("excluded vendors contain every implementer, the analyst and the reviewer", vendors <= excluded)
    true("the assigned verifier vendor is not excluded", _scans_field(verifier, "vendor", "verifier") not in excluded)

    under = _scans_mapping(
        _scans_field(cycle, "verdict_under_repair", "assigned_cycle_2"),
        "verdict_under_repair",
    )
    under_id = _scans_string(_scans_field(under, "id", "verdict_under_repair"), "verdict_under_repair.id")
    if "-" not in under_id:
        raise ValueError("verdict_under_repair.id has no repair cycle suffix")
    under_head = _scans_string(_scans_field(under, "head_sha", "verdict_under_repair"), "verdict_under_repair.head_sha")
    under_verifier = _scans_mapping(_scans_field(under, "verifier", "verdict_under_repair"), "verdict_under_repair.verifier")
    true("verdict file present", verdict_bytes is not None)
    if verdict_bytes is not None:
        verdict = _scans_mapping(_loads(verdict_bytes.decode("utf-8")), "verdict_file")
        same("digest of the verdict file", _scans_field(under, "file_sha256", "verdict_under_repair"), hashlib.sha256(verdict_bytes).hexdigest())
        same("verdict", _scans_field(under, "verdict", "verdict_under_repair"), _scans_field(verdict, "verdict", "verdict_file"))
        same("request id of the verdict", under_id, _scans_field(verdict, "request_id", "verdict_file"))
        same("head of the verdict", under_head, _scans_field(verdict, "head_sha", "verdict_file"))
        same("creation time of the verdict", _scans_field(under, "created_at", "verdict_under_repair"), _scans_field(verdict, "created_at", "verdict_file"))
        verdict_findings = _scans_sequence(_scans_field(verdict, "findings", "verdict_file"), "verdict_file.findings")
        same("findings of the verdict", _scans_field(under, "findings", "verdict_under_repair"), len(verdict_findings))
        same("blocking findings of the verdict", _scans_field(under, "blocking_findings", "verdict_under_repair"), sum(1 for item in verdict_findings if _scans_mapping(item, "verdict_file.findings[]").get("blocking")))
        verdict_verifier = _scans_mapping(_scans_field(verdict, "verifier", "verdict_file"), "verdict_file.verifier")
        same("verifier model of the verdict", _scans_field(under_verifier, "model", "verdict_under_repair.verifier"), _scans_field(verdict_verifier, "model", "verdict_file.verifier"))
        true("verifier process of the verdict", _scans_string(_scans_field(verdict_verifier, "process", "verdict_file.verifier"), "verdict_file.verifier.process").startswith(_scans_string(_scans_field(under_verifier, "process", "verdict_under_repair.verifier"), "verdict_under_repair.verifier.process")))
        reserve = _scans_mapping(_scans_field(verifier, "reserve", "verifier"), "verifier.reserve")
        same("effective verifier is the declared reserve vendor", _scans_field(under_verifier, "vendor", "verdict_under_repair.verifier"), _scans_field(reserve, "vendor", "verifier.reserve"))
        same("effective verifier process is the declared reserve process", _scans_field(under_verifier, "process", "verdict_under_repair.verifier"), _scans_field(reserve, "process", "verifier.reserve"))
        same("reserve flag of the effective verifier", _scans_field(under, "verifier_is_reserve", "verdict_under_repair"), _scans_field(under_verifier, "vendor", "verdict_under_repair.verifier") != _scans_field(verifier, "vendor", "verifier"))
        true("request id carries the verified head", under_head[:12] in under_id)
        same("repair cycle of the verdict id", under_id.rsplit("-", 1)[1], str(_scans_integer(_scans_field(first_verifier, "repair_cycle", "assigned_cycle_1.verifier"), "assigned_cycle_1.verifier.repair_cycle")))
        under_cycle = _scans_integer(_scans_field(under, "repair_cycle", "verdict_under_repair"), "verdict_under_repair.repair_cycle")
        same("repair cycle that follows the verdict", under_cycle, _scans_integer(_scans_field(first_verifier, "repair_cycle", "assigned_cycle_1.verifier"), "assigned_cycle_1.verifier.repair_cycle") + 1)
        same("repair cycle of the verifier entry", _scans_integer(_scans_field(verifier, "repair_cycle", "verifier"), "verifier.repair_cycle"), under_cycle)
        commit_role = _scans_field(document, "commit_role", "record")
        if not isinstance(commit_role, (str, list)):
            raise ValueError("record.commit_role is neither text nor a list")
        true("verdict id in commit_role", under_id in commit_role)
        same("not executed items of the verdict", len(_scans_sequence(_scans_field(under, "not_executed_in_the_verdict", "verdict_under_repair"), "not_executed_in_the_verdict")), len(_scans_sequence(_scans_field(verdict, "not_executed", "verdict_file"), "verdict_file.not_executed")))
        attempt = _scans_mapping(_scans_field(under, "campaign_attempt", "verdict_under_repair"), "campaign_attempt")
        same("diagnostic attempt head", _scans_field(attempt, "executed_on", "campaign_attempt"), under_head)
        true("diagnostic attempt has no executed lane", _scans_field(attempt, "lanes_run", "campaign_attempt") == 0 and _scans_field(attempt, "tests_executed", "campaign_attempt") == 0)
        if campaign_bytes is not None:
            attempt_result = _scans_mapping(_scans_field(attempt, "campaign_result", "campaign_attempt"), "campaign_attempt.campaign_result")
            same("digest of the diagnostic campaign result", _scans_field(attempt_result, "sha256", "campaign_attempt.campaign_result"), hashlib.sha256(campaign_bytes).hexdigest())
            data = _scans_mapping(_loads(campaign_bytes.decode("utf-8")), "campaign_result")
            for key in CYCLE2_ATTEMPT_FIELDS:
                same(f"diagnostic attempt {key}", _scans_field(attempt, key, "campaign_attempt"), _scans_field(data, key, "campaign_result"))
            same("diagnostic attempt id", _scans_field(attempt, "campaign_id", "campaign_attempt"), _scans_field(data, "campaign", "campaign_result"))

        true("analysis file present", analysis_bytes is not None)
        if analysis_bytes is not None:
            same("digest of the analysis", _scans_field(analysis, "sha256", "analysis"), hashlib.sha256(analysis_bytes).hexdigest())
            analysed_head = _scans_string(_scans_field(analysis, "analysed_head", "analysis"), "analysis.analysed_head")
            true("the analysis names the analysed head", f"HEAD analizzato: {analysed_head}".encode() in analysis_bytes)
            same("analysed head and verified head", analysed_head, under_head)
            points = _scans_sequence(_scans_field(analysis, "points", "analysis"), "analysis.points")
            entries = [_scans_mapping(item, "analysis.points[]") for item in points]
            true("every analysis point has a disposition", all(item.get("point") and item.get("disposition") and isinstance(item.get("note"), str) for item in entries))
            sections = set(re.findall(r"^## ([A-I])\. ", analysis_bytes.decode("utf-8"), re.M))
            covered = {_scans_string(_scans_field(item, "point", "analysis.points[]"), "analysis.points[].point")[0] for item in entries}
            same("sections of the analysis with a disposition", sorted(covered), sorted(sections))

    candidate = _scans_mapping(_scans_field(cycle, "candidate", "assigned_cycle_2"), "candidate")
    same("execution commit of the cycle and commit of the record", _scans_field(candidate, "execution_commit", "candidate"), commit)
    same("execution commit in both cycles", _scans_field(candidate, "execution_commit", "candidate"), _scans_field(first, "execution_commit", "assigned_cycle_1"))
    same("verified head", _scans_field(candidate, "verified_head", "candidate"), under_head)
    first_campaign = _scans_mapping(_scans_field(first, "qualifying_campaign", "assigned_cycle_1"), "assigned_cycle_1.qualifying_campaign")
    same("campaign head of cycle 1", _scans_field(candidate, "campaign_head_of_cycle_1", "candidate"), _scans_field(first_campaign, "executed_on", "qualifying_campaign"))
    same("gate head of cycle 1", _scans_field(candidate, "campaign_head_of_cycle_1", "candidate"), _scans_field(_scans_mapping(_scans_field(first, "pre_campaign_gate", "assigned_cycle_1"), "assigned_cycle_1.pre_campaign_gate"), "head", "pre_campaign_gate"))
    checks = _scans_mapping(_scans_field(cycle, "checks_on_the_candidate", "assigned_cycle_2"), "checks_on_the_candidate")
    verified_head = _scans_string(_scans_field(candidate, "verified_head", "candidate"), "candidate.verified_head")
    same("head of the checks on the candidate", _scans_field(checks, "head", "checks_on_the_candidate"), verified_head)
    same("measured head of the input check", _scans_field(_scans_mapping(_scans_field(checks, "execution_input_check", "checks_on_the_candidate"), "execution_input_check"), "measured_head", "execution_input_check"), verified_head)
    same("delta from the campaign head to the verified head", diff_campaign, _scans_field(candidate, "delta_campaign_head_to_verified_head", "candidate"))
    working = [line[3:] for line in porcelain]
    true("only the record differs from the verified head", set(diff_verified) | set(working) <= {CYCLE2_RECORD})
    same("recorded delta from the verified head", _scans_field(candidate, "delta_verified_head_to_this_commit", "candidate"), [CYCLE2_RECORD])
    digests = _scans_mapping(_scans_field(candidate, "digests_at_the_verified_head", "candidate"), "candidate.digests_at_the_verified_head")
    for path, digest in digests.items():
        reference = f"{verified_head}:{path}"
        if reference not in blobs:
            raise ValueError(f"git_facts.blobs has no {reference}")
        if path not in working_tree:
            raise ValueError(f"git_facts.working_tree has no {path}")
        same(f"digest at the verified head of {path}", digest, hashlib.sha256(blobs[reference]).hexdigest())
        same(f"digest in the working tree of {path}", digest, hashlib.sha256(working_tree[path]).hexdigest())
    if SCANS_SCRIPT not in digests:
        raise ValueError("candidate digests have no script digest")
    same("script digest and input digest of the record", digests[SCANS_SCRIPT], _scans_field(_scans_mapping(_scans_field(document, "inputs", "record"), "record.inputs"), SCANS_SCRIPT, "record.inputs"))
    for name in ("execution_commit", "campaign_head_of_cycle_1", "verified_head"):
        value = _scans_string(_scans_field(candidate, name, "candidate"), f"candidate.{name}")
        compared += 1
        if value not in ancestors:
            errors.append(f"cycle 2: {name} is not an ancestor of HEAD")
    same("flags of an unchanged candidate", [_scans_field(candidate, name, "candidate") for name in ("production_changed_in_this_cycle", "tests_changed_in_this_cycle", "contract_changed_in_this_cycle")], [False, False, False])
    campaign = _scans_mapping(_scans_field(cycle, "qualifying_campaign", "assigned_cycle_2"), "qualifying_campaign")
    historical = _scans_strings(_scans_field(campaign, "historical_campaigns_not_transferred", "qualifying_campaign"), "qualifying_campaign.historical_campaigns_not_transferred")
    same("the campaign of cycle 1 is listed as not transferred", _scans_field(first_campaign, "campaign_id", "qualifying_campaign") in historical, True)
    same("the earlier campaigns stay listed as not transferred", set(_scans_strings(_scans_field(first_campaign, "historical_campaigns_not_transferred", "qualifying_campaign"), "qualifying_campaign.historical_campaigns_not_transferred")) <= set(historical), True)
    gate = cycle.get("pre_campaign_gate")
    executed_on = campaign.get("executed_on")
    if executed_on:
        executed_on = _scans_string(executed_on, "qualifying_campaign.executed_on")
        true("the campaign of the cycle has a gate", isinstance(gate, dict))
        same("campaign head and gate head", executed_on, gate["head"] if isinstance(gate, dict) else None)
        true("the campaign ran on the code of the execution commit", blob_id(f"{executed_on}:{SCANS_SCRIPT}") == blob_id(f"{commit}:{SCANS_SCRIPT}"))
    if isinstance(gate, dict):
        gate_head = _scans_string(_scans_field(gate, "head", "pre_campaign_gate"), "pre_campaign_gate.head")
        true("the gate ran on the code of the execution commit", blob_id(f"{gate_head}:{SCANS_SCRIPT}") == blob_id(f"{commit}:{SCANS_SCRIPT}"))
        compared += 1
        if gate_head not in ancestors:
            errors.append("cycle 2: the gate head is not an ancestor of HEAD")

    outcome_id = review.get("request_id")
    if outcome_id:
        outcome_id = _scans_string(outcome_id, "preventive_review.request_id")
        reviewed_head = _scans_string(_scans_field(review, "reviewed_head", "preventive_review"), "preventive_review.reviewed_head")
        true("review id carries the reviewed head", reviewed_head[:12] in outcome_id)
        outcome_digest = review.get("outcome_sha256")
        if outcome_bytes is not None and outcome_digest:
            outcome = _scans_mapping(_loads(outcome_bytes.decode("utf-8")), "prereview_outcome")
            same("digest of the review outcome", outcome_digest, hashlib.sha256(outcome_bytes).hexdigest())
            same("verdict of the review outcome", _scans_field(review, "verdict", "preventive_review"), _scans_field(outcome, "verdict", "prereview_outcome"))
            same("head of the review outcome", reviewed_head, _scans_field(outcome, "head_sha", "prereview_outcome"))
            outcome_findings = _scans_sequence(_scans_field(outcome, "findings", "prereview_outcome"), "prereview_outcome.findings")
            counts = _scans_mapping(_scans_field(review, "counts", "preventive_review"), "preventive_review.counts")
            same("blocking findings of the review outcome", _scans_field(counts, "blocking", "preventive_review.counts"), sum(1 for item in outcome_findings if _scans_field(_scans_mapping(item, "prereview_outcome.findings[]"), "severity", "prereview_outcome.findings[]") == "blocking"))
            same("blocking count and dispositions", _scans_field(counts, "blocking", "preventive_review.counts"), len(_scans_mapping(review.get("blocking_dispositions", {}), "preventive_review.blocking_dispositions")))
            review_reviewer = _scans_mapping(_scans_field(review, "reviewer", "preventive_review"), "preventive_review.reviewer")
            outcome_reviewer = _scans_mapping(_scans_field(outcome, "reviewer", "prereview_outcome"), "prereview_outcome.reviewer")
            same("reviewer model of the review outcome", _scans_field(review_reviewer, "model", "preventive_review.reviewer"), _scans_field(outcome_reviewer, "model", "prereview_outcome.reviewer"))
            same("reviewer vendor of the review outcome", _scans_field(review_reviewer, "vendor", "preventive_review.reviewer"), _scans_field(outcome_reviewer, "vendor", "prereview_outcome.reviewer"))

    environment = _scans_mapping(_scans_field(cycle, "environment", "assigned_cycle_2"), "environment")
    if measure_bytes is not None:
        same("digest of the space measure", _scans_field(_scans_mapping(_scans_field(environment, "measure", "environment"), "environment.measure"), "sha256", "environment.measure"), hashlib.sha256(measure_bytes).hexdigest())
        space = _scans_mapping(_loads(measure_bytes.decode("utf-8")), "measure")
        filesystems = [_scans_mapping(item, "measure.filesystems[]") for item in _scans_sequence(_scans_field(space, "filesystems", "measure"), "measure.filesystems")]
        tmp = next((item for item in filesystems if item.get("path") == "/tmp"), None)
        if tmp is None:
            raise ValueError("measure has no /tmp filesystem")
        same("quota left in /tmp", _scans_field(_scans_mapping(_scans_field(environment, "tmp", "environment"), "environment.tmp"), "user_quota_left_bytes", "environment.tmp"), _scans_field(_scans_mapping(_scans_field(tmp, "user_quota", "measure.filesystems[]"), "user_quota"), "left_bytes", "user_quota"))
        same("bytes of the work directories in /tmp", _scans_field(_scans_mapping(_scans_field(environment, "tmp_use", "environment"), "environment.tmp_use"), "bytes", "environment.tmp_use"), _scans_field(_scans_mapping(_scans_field(space, "verifier_work_directories_in_tmp", "measure"), "verifier_work_directories_in_tmp"), "bytes", "verifier_work_directories_in_tmp"))
    need = _scans_mapping(_scans_field(environment, "need_estimate", "environment"), "environment.need_estimate")
    four_lanes = _scans_integer(_scans_field(need, "four_lanes_bytes", "need_estimate"), "need_estimate.four_lanes_bytes")
    quota_left = _scans_integer(_scans_field(_scans_mapping(_scans_field(environment, "tmp", "environment"), "environment.tmp"), "user_quota_left_bytes", "environment.tmp"), "environment.tmp.user_quota_left_bytes")
    available = _scans_integer(_scans_field(_scans_mapping(_scans_field(environment, "var_tmp", "environment"), "environment.var_tmp"), "available_bytes", "environment.var_tmp"), "environment.var_tmp.available_bytes")
    same("the estimate exceeds the quota left", _scans_field(need, "exceeds_the_quota_left_in_tmp", "need_estimate"), four_lanes > quota_left)
    same("the estimate fits /var/tmp", _scans_field(need, "fits_var_tmp", "need_estimate"), four_lanes < available)

    same("claims", _scans_field(cycle, "claims_unchanged", "assigned_cycle_2"), _scans_field(document, "claims", "record"))
    same("claims in both cycles", _scans_field(cycle, "claims_unchanged", "assigned_cycle_2"), _scans_field(first, "claims_unchanged", "assigned_cycle_1"))
    same("vf004", _scans_field(cycle, "vf004_schema_conformance", "assigned_cycle_2"), "NOT_CORRECTED")
    decisions = _scans_mapping(_scans_field(cycle, "decisions", "assigned_cycle_2"), "decisions")
    first_decisions = _scans_mapping(_scans_field(first, "decisions", "assigned_cycle_1"), "assigned_cycle_1.decisions")
    kept = ("class_closure", "e1_manifest_role", "e1_unlisted_unreadable")
    same("decisions kept from cycle 1", [_scans_field(decisions, key, "decisions") for key in kept], [_scans_field(first_decisions, key, "assigned_cycle_1.decisions") for key in kept])
    decision = _scans_mapping(_scans_field(decisions, "campaign_directory", "decisions"), "decisions.campaign_directory")
    same("digest of the campaign directory decision file", _scans_field(decision, "file_sha256", "decisions.campaign_directory"), hashlib.sha256(decision_bytes).hexdigest())
    italian = [trail for trail, text in _cycle2_texts(cycle) if CYCLE2_ITALIAN.search(text)]
    same("free text of the cycle in the language of the record", italian, [])

    return {
        "compared": compared,
        "errors": errors,
        "execution_commit": commit,
        "head": head,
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
