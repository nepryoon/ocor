"""Pure historical REM-0064 projections on already acquired data.

The caller supplies the decoded unit record and the decoded preventive-review
outcome. This module neither attests their origin nor reads, executes or
publishes artifacts.
"""

from __future__ import annotations

import ast
import json
from collections import Counter
from collections.abc import Mapping
from typing import Any

Row = dict[str, Any]

SCAN_ROLES_ALLOWED_IMPLEMENTER = ("Grok Build", "grok-4.7", "xAI")
SCAN_ROLES_BANNED_TEXTS = ("Il record dell'unità esiste", "come letterale")
SCAN_ROLES_RESERVE_PREFIX = "Revisore di riserva"
SCAN_ROLES_CITATION_PREFIX = "Quoted from "


def _scan_string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} is not a non-empty string")
    return value


def _scan_text(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} is not a string")
    return value


def _scan_mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    return value


def _scan_list(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    return value


def _scan_field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field}.{key} is missing")
    return value[key]


def _scan_mappings(value: object, field: str) -> list[Mapping[str, object]]:
    return [_scan_mapping(item, f"{field}[]") for item in _scan_list(value, field)]


def _scan_strings(value: object, field: str) -> list[str]:
    return [_scan_string(item, f"{field}[]") for item in _scan_list(value, field)]


def _scan_identity(value: Mapping[str, object], field: str) -> None:
    for key in ("agent", "model", "provider"):
        _scan_string(_scan_field(value, key, field), f"{field}.{key}")


def _scan_implementers(value: object, field: str) -> list[Mapping[str, object]]:
    items = _scan_mappings(value, field)
    for item in items:
        _scan_identity(item, f"{field}[]")
    return items


def _scan_reviewer(value: object, field: str) -> Mapping[str, object]:
    reviewer = _scan_mapping(value, field)
    _scan_identity(reviewer, field)
    reserve = _scan_field(reviewer, "reserve", field)
    if not isinstance(reserve, bool):
        raise ValueError(f"{field}.reserve is not a boolean")
    _scan_text(
        _scan_field(reviewer, "independence_limits", field),
        f"{field}.independence_limits",
    )
    _scan_text(
        _scan_field(reviewer, "independence_limits_citation", field),
        f"{field}.independence_limits_citation",
    )
    return reviewer


def _scan_outcome_reviewer(value: object, field: str) -> Mapping[str, object]:
    reviewer = _scan_mapping(value, field)
    for key in ("process", "model", "vendor"):
        _scan_string(_scan_field(reviewer, key, field), f"{field}.{key}")
    if "independence_limits" in reviewer:
        _scan_text(reviewer["independence_limits"], f"{field}.independence_limits")
    return reviewer


def _scan_same(
    label: str, left: object, right: object, errors: list[str], compared: list[int]
) -> None:
    compared[0] += 1
    if left != right:
        errors.append(f"{label} disagrees: {left!r} != {right!r}")


def scan_roles(record: object, outcome: object) -> Row:
    """Coherence scan of the roles and the preventive review of REM-0064.

    Ported from row 296 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0064/scan_roles.py``, SHA-256
    ``d2ea470d0ad4dc791e65604314abc0f81df0cd5cc76a5934f9164ae145a9d885``.
    The source reads the unit record and the preventive-review outcome file
    from fixed paths, compares facts the record states in more than one place
    and prints a summary. Only the comparison is transferred: the caller
    supplies the decoded record and the decoded outcome, and receives the
    errors, the number of compared fields and the status. It does not print
    digest fields.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scan_mapping(record, "record")
    outcome_document = _scan_mapping(outcome, "outcome")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    implementers = _scan_implementers(
        _scan_field(document, "implementers", "record"), "implementers"
    )
    role_implementers = _scan_implementers(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    same("roles.implementers", role_implementers, implementers)
    providers = {
        _scan_string(item["provider"], "roles.implementers[].provider")
        for item in role_implementers
    }
    excluded = set(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    compared[0] += len(providers) + len(excluded)
    missing = sorted(providers - excluded)
    if missing:
        errors.append(f"excluded providers miss implementers: {missing}")
    for item in role_implementers:
        compared[0] += 3
        identity = (
            _scan_string(item["agent"], "roles.implementers[].agent"),
            _scan_string(item["model"], "roles.implementers[].model"),
            _scan_string(item["provider"], "roles.implementers[].provider"),
        )
        if identity != SCAN_ROLES_ALLOWED_IMPLEMENTER:
            errors.append(f"implementer identity {item}")
    review = _scan_mapping(
        _scan_field(document, "preventive_review", "record"), "preventive_review"
    )
    role_reviewer = _scan_reviewer(
        _scan_field(roles, "preventive_reviewer", "roles"),
        "roles.preventive_reviewer",
    )
    review_reviewer = _scan_reviewer(
        _scan_field(review, "reviewer", "preventive_review"),
        "preventive_review.reviewer",
    )
    for key in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(
            f"preventive reviewer {key}",
            review_reviewer.get(key),
            role_reviewer.get(key),
        )
    review_request = _scan_string(
        _scan_field(review, "request_id", "preventive_review"),
        "preventive_review.request_id",
    )
    review_result = _scan_string(
        _scan_field(review, "result", "preventive_review"),
        "preventive_review.result",
    )
    review_head = _scan_string(
        _scan_field(review, "reviewed_head", "preventive_review"),
        "preventive_review.reviewed_head",
    )
    same(
        "preventive review request_id",
        review_request,
        _scan_string(
            _scan_field(role_reviewer, "request_id", "roles.preventive_reviewer"),
            "roles.preventive_reviewer.request_id",
        ),
    )
    same(
        "preventive review result",
        review_result,
        _scan_string(
            _scan_field(role_reviewer, "result", "roles.preventive_reviewer"),
            "roles.preventive_reviewer.result",
        ),
    )
    reviewer_provider = _scan_string(
        review_reviewer.get("provider"), "preventive_review.reviewer.provider"
    )
    compared[0] += 1
    if reviewer_provider not in excluded:
        errors.append(f"excluded providers miss preventive reviewer: {reviewer_provider}")
    limits = str(review_reviewer.get("independence_limits") or "")
    compared[0] += 1
    if not limits.startswith(SCAN_ROLES_RESERVE_PREFIX):
        errors.append("independence_limits is not the outcome citation")
    citation = review_reviewer.get("independence_limits_citation")
    compared[0] += 1
    if citation != role_reviewer.get("independence_limits_citation"):
        errors.append("independence_limits_citation differs between review and roles")
    compared[0] += 1
    if not str(citation).startswith(SCAN_ROLES_CITATION_PREFIX):
        errors.append("independence_limits_citation does not name its source")
    outcome_reviewer = _scan_outcome_reviewer(
        _scan_field(outcome_document, "reviewer", "outcome"), "outcome.reviewer"
    )
    mapped = {
        "agent": _scan_string(outcome_reviewer["process"], "outcome.reviewer.process"),
        "model": _scan_string(outcome_reviewer["model"], "outcome.reviewer.model"),
        "provider": _scan_string(outcome_reviewer["vendor"], "outcome.reviewer.vendor"),
    }
    for key, value in mapped.items():
        same(
            f"preventive reviewer {key} vs outcome",
            review_reviewer.get(key),
            value,
        )
    same(
        "independence_limits vs outcome",
        review_reviewer.get("independence_limits"),
        outcome_reviewer.get("independence_limits"),
    )
    outcome_reserve = str(outcome_reviewer.get("independence_limits", "")).startswith(
        SCAN_ROLES_RESERVE_PREFIX
    )
    compared[0] += 1
    if review_reviewer.get("reserve") is not outcome_reserve:
        errors.append("preventive reviewer reserve differs from the outcome file")
    for key, outcome_key in (
        ("request_id", "request_id"),
        ("result", "verdict"),
        ("reviewed_head", "head_sha"),
    ):
        same(
            f"preventive review {key} vs outcome",
            review.get(key),
            outcome_document.get(outcome_key),
        )
    compared[0] += 1
    head_prefix = review_request.split("-pre")[0][-12:]
    if not review_head.startswith(head_prefix):
        errors.append("request id does not cite the reviewed head")
    gate = _scan_mapping(document.get("pre_campaign_gate") or {}, "pre_campaign_gate")
    if "same_fact_as_review" in gate and not isinstance(
        gate["same_fact_as_review"], bool
    ):
        raise ValueError("pre_campaign_gate.same_fact_as_review is not a boolean")
    if "head" in gate:
        _scan_string(gate["head"], "pre_campaign_gate.head")
    compared[0] += 2
    if gate.get("same_fact_as_review") is True and gate.get("head") != review_head:
        errors.append("gate head and reviewed head are marked as one fact but differ")
    compared[0] += 1
    if review_result == "NO_BLOCKING_FINDINGS" and (
        outcome_document.get("verdict") != "NO_BLOCKING_FINDINGS"
    ):
        errors.append("NO_BLOCKING_FINDINGS disagrees with the outcome verdict")
    try:
        blob = json.dumps(document, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"record is not JSON-serialisable: {exc}") from exc
    for banned in SCAN_ROLES_BANNED_TEXTS:
        compared[0] += 1
        if banned in blob:
            errors.append("preventive finding text was copied into the record")
    return {
        "errors": errors,
        "fields_compared": compared[0],
        "status": "PASS" if not errors else "FAIL",
    }


SELF_CHECK_CHECK_KEYS = frozenset(
    {
        "boundary_digests",
        "complete_normative_records",
        "finite_numbers",
        "processes_and_resources",
        "strict_decoding",
        "types_before_conversions",
    }
)
SELF_CHECK_REREAD_KEYS = (
    "strict_decoding",
    "types_before_conversions",
    "finite_numbers",
)
SELF_CHECK_ROW_KEYS = (
    "file",
    "function",
    "paths",
    "tests",
    "checks",
    "rereads_stored_data",
)


PATH_INVENTORY_BASE = "41abc9cc28f1cba91b51401bcbb1bee9acdcd93b"
PATH_INVENTORY_HELPERS = frozenset(
    {
        "accept_head",
        "read_repository_text",
        "line_text",
        "observed_head",
        "_py_text",
        "_has",
    }
)
PATH_INVENTORY_TEST_PREFIX = "ProbeNcrClaimIdentityMissionTest."
PATH_INVENTORY_TEST_LOADER = "_load_probe"


def _inventory_paths(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    paths: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError(f"{field}[] is not a non-empty string")
        paths.append(item)
    return paths


def change_set(diff_paths: object, untracked_paths: object) -> list[str]:
    """Sorted union of the changed and untracked paths.

    Ported from ``rem-0064/path_inventory.py``. The source runs
    ``git diff --name-only`` against a fixed base and ``git ls-files --others
    --exclude-standard``; the caller supplies the two decoded lists here.
    """
    diff = _inventory_paths(diff_paths, "diff_paths")
    untracked = _inventory_paths(untracked_paths, "untracked_paths")
    return sorted(set(diff + untracked))


def _functions(source: object, field: str) -> list[str]:
    text = _scan_text(source, field)
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        raise ValueError(f"{field} is not Python source: {exc}") from exc
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            found.append(node.name)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    found.append(f"{node.name}.{item.name}")
    return found


def _consumption_points(source: object, field: str) -> dict[str, int]:
    text = _scan_text(source, field)
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        raise ValueError(f"{field} is not Python source: {exc}") from exc
    calls: Counter[str] = Counter()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in PATH_INVENTORY_HELPERS
        ):
            calls[node.func.id] += 1
    return dict(sorted(calls.items()))


def path_inventory(
    record: object,
    diff_paths: object,
    untracked_paths: object,
    probe_source: object,
    tests_source: object,
) -> Row:
    """Check the path inventory declared by the REM-0064 unit record.

    Ported from row 295 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0064/path_inventory.py``, SHA-256
    ``ad6c0bc4fca5366fe01ca93755e1eb5dc43c200af4133b4459a18b2533dcfac7``.
    The source runs Git against a fixed base, parses a fixed probe and a
    fixed test file, reads the unit record and prints a sorted report. Only
    the transformation is transferred: the caller supplies the two path
    lists, both sources already decoded and the decoded record, and
    receives the report the source prints, with its errors and status. It
    does not run Git, does not read files, does not print and does not
    reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scan_mapping(record, "record")
    paths = change_set(diff_paths, untracked_paths)
    calls = _consumption_points(probe_source, "probe_source")
    probe_functions = _functions(probe_source, "probe_source")
    test_functions = [
        name
        for name in _functions(tests_source, "tests_source")
        if name.startswith(PATH_INVENTORY_TEST_PREFIX)
        or name == PATH_INVENTORY_TEST_LOADER
    ]
    functions_examined = len(probe_functions) + len(test_functions)
    consumption_points_examined = sum(calls.values())

    self_check = _scan_mapping(
        _scan_field(document, "self_check", "record"), "self_check"
    )
    table = _scan_mappings(
        _scan_field(self_check, "table", "self_check"), "self_check.table"
    )
    rows: Counter[str] = Counter()
    for row in table:
        rows[
            _scan_string(
                _scan_field(row, "file", "self_check.table[]"),
                "self_check.table[].file",
            )
        ] += 1

    inventory = _scan_mapping(
        _scan_field(document, "path_inventory", "record"), "path_inventory"
    )
    errors: list[str] = []
    if inventory.get("base") != PATH_INVENTORY_BASE:
        errors.append("base differs")
    if inventory.get("functions_examined") != functions_examined:
        errors.append(
            "functions_examined "
            f"record {inventory.get('functions_examined')} "
            f"computed {functions_examined}"
        )
    if inventory.get("consumption_points_examined") != consumption_points_examined:
        errors.append(
            "consumption_points_examined "
            f"record {inventory.get('consumption_points_examined')} "
            f"computed {consumption_points_examined}"
        )
    if inventory.get("calls") != calls:
        errors.append(f"calls differ: {calls}")
    if inventory.get("probe_functions") != probe_functions:
        errors.append("probe_functions differ")
    if inventory.get("test_functions") != test_functions:
        errors.append("test_functions differ")
    declared_rows = inventory.get("rows_by_file")
    if declared_rows != dict(sorted(rows.items())):
        errors.append(f"rows_by_file computed {dict(sorted(rows.items()))}")

    notes = inventory.get("file_notes") or {}
    if not isinstance(notes, Mapping):
        raise ValueError("path_inventory.file_notes is not an object")
    for path in paths:
        if not path.endswith(".py"):
            continue
        if rows[path] > 0:
            continue
        note = notes.get(path)
        if not isinstance(note, str) or len(note) < 40 or "." not in note:
            errors.append(f"source file without a row or a sentence: {path}")

    return {
        "calls": calls,
        "change_set_files": len(paths),
        "consumption_points_examined": consumption_points_examined,
        "errors": errors,
        "functions_examined": functions_examined,
        "rows_by_file": dict(sorted(rows.items())),
        "status": "PASS" if not errors else "FAIL",
    }


def _collect_exit(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("collect_exit is not an integer")
    return value


def scan_self_check(record: object, collect_exit: object) -> Row:
    """Check the self-check table declared by the REM-0064 unit record.

    Ported from row 297 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0064/scan_self_check.py``, SHA-256
    ``750b816fe226e74c5cd4e7c624c6d12ab9d231226094dbe5ea6a2334e06baac3``.
    The source reads the unit record, runs ``pytest --collect-only`` on the
    cited tests and prints a sorted report. Only the transformation is
    transferred: the caller supplies the decoded record and the collection
    exit code, and receives the report the source prints, with its errors and
    status. It does not read files, does not run pytest, does not print and
    does not reproduce the exit code.

    A row whose ``tests`` or ``checks`` is not of the expected shape is
    reported as an error instead of stopping the scan. Malformed record
    structures raise ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    self_check = _scan_mapping(
        _scan_field(document, "self_check", "record"), "self_check"
    )
    table = _scan_mappings(
        _scan_field(self_check, "table", "self_check"), "self_check.table"
    )
    exit_code = _collect_exit(collect_exit)
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    for index, row in enumerate(table):
        for key in SELF_CHECK_ROW_KEYS:
            if key not in row or row[key] in ("", None, [], {}):
                errors.append(f"row {index} missing {key}")
        tests = row.get("tests") or []
        if not isinstance(tests, list) or not tests:
            errors.append(f"row {index} has no tests")
        if isinstance(tests, list):
            for test in tests:
                if not isinstance(test, str) or "::" not in test:
                    errors.append(
                        f"row {index} test is not path::function: {test!r}"
                    )
                else:
                    cited.append(test)
        checks = row.get("checks") or {}
        if not isinstance(checks, Mapping):
            errors.append(f"row {index} checks is not an object")
            continue
        for name in checks:
            if not isinstance(name, str):
                raise ValueError(f"row {index} check name is not a string")
        if set(checks) != SELF_CHECK_CHECK_KEYS:
            errors.append(f"row {index} check keys {sorted(checks)}")
        for name, value in checks.items():
            cells += 1
            if not isinstance(value, str) or not value:
                errors.append(f"row {index} {name} empty")
                continue
            kind = value.split(":", 1)[0].split(" ", 1)[0]
            if kind not in counts:
                errors.append(f"row {index} {name} kind {kind!r}")
                continue
            counts[kind] += 1
            if kind == "N/A" and (len(value) < 40 or "." not in value):
                errors.append(f"row {index} {name} N/A without a sentence")
            if kind == "FIXED" and "(" not in value:
                errors.append(f"row {index} {name} FIXED does not name a class")
            if (
                row.get("rereads_stored_data")
                and name in SELF_CHECK_REREAD_KEYS
                and kind == "N/A"
            ):
                errors.append(f"row {index} {name} is N/A on a reread path")
    unique = sorted(set(cited))
    return {
        "cells": cells,
        "cited_tests": len(unique),
        "collect_exit": exit_code,
        "counts": counts,
        "errors": errors,
        "rows": len(table),
        "status": "PASS" if not errors else "FAIL",
    }
