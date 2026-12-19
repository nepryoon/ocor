"""Pure historical REM-0062 projections on already acquired data.

The caller supplies the changed and untracked paths, the allowlist text, the
decoded unit record, the collected test exit status and the decoded preventive
review outcome. This module neither runs Git nor reads files, and it writes
nothing.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

Row = dict[str, Any]

ALLOWLIST_EVIDENCE_PREFIXES = ("reports/evidence/", "reports/assurance/")

CHECK_KEYS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)
REREAD_CHECK_KEYS = ("strict_decoding", "types_before_conversions", "finite_numbers")
REQUIRED_ROW_FIELDS = (
    "file",
    "function",
    "paths",
    "tests",
    "checks",
    "rereads_stored_data",
)
ALLOWED_IMPLEMENTERS = (
    ("Grok Build", "grok-4.7", "xAI"),
    ("Codex", "NOT_EXPOSED_BY_RUNTIME", "OpenAI"),
)
REVIEW_IDENTITY_KEYS = ("agent", "model", "provider", "reserve")
REVIEW_SUMMARY_KEYS = ("request_id", "result")
REVIEW_OUTCOME_KEYS = (
    ("request_id", "request_id"),
    ("result", "verdict"),
    ("reviewed_head", "head_sha"),
)


def _allowlist_paths(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    paths: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError(f"{field}[] is not a non-empty string")
        paths.append(item)
    return paths


def _allowlist_text(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} is not a string")
    return value


def allowlist_precheck(
    diff_paths: object, untracked_paths: object, allowlist_text: object
) -> Row:
    """Evidence paths of a change set must be literals of the plan allowlist.

    Ported from row 281 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0062/allowlist_precheck.py``, SHA-256
    ``9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117``.
    The source runs ``git diff`` and ``git ls-files`` against a fixed base,
    reads ``scripts/validate_ocor_development_plan.py`` from the working tree
    and prints a JSON summary. Only the transformation is transferred: the
    caller supplies the two path lists and the allowlist text, and receives
    the checked evidence paths, those missing from the allowlist and the
    status. It does not print and does not reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    diff = _allowlist_paths(diff_paths, "diff_paths")
    untracked = _allowlist_paths(untracked_paths, "untracked_paths")
    text = _allowlist_text(allowlist_text, "allowlist_text")
    paths = sorted(set(diff + untracked))
    evidence = [
        path
        for path in paths
        if any(path.startswith(prefix) for prefix in ALLOWLIST_EVIDENCE_PREFIXES)
    ]
    missing = [path for path in evidence if f'"{path}"' not in text]
    return {
        "checked": len(evidence),
        "evidence_paths": evidence,
        "missing_from_allowlist": missing,
        "status": "PASS" if not missing else "FAIL",
    }


def path_inventory(diff_paths: object, untracked_paths: object) -> Row:
    """Count changed paths by area, the first two path segments.

    Ported from row 282 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0062/path_inventory.py``, SHA-256
    ``ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c``.
    The source runs ``git diff`` and ``git ls-files`` against a fixed base,
    counts the union of the changed paths by area and prints a sorted JSON
    summary. Only the transformation is transferred: the caller supplies the
    two path lists and receives the sorted counts, the number of distinct
    paths and the constant status. It does not run Git, does not print and
    does not reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    diff = _allowlist_paths(diff_paths, "diff_paths")
    untracked = _allowlist_paths(untracked_paths, "untracked_paths")
    paths = sorted(set(diff + untracked))
    counts = Counter(
        "/".join(path.split("/")[:2]) if "/" in path else path for path in paths
    )
    return {
        "counts_by_area": dict(sorted(counts.items())),
        "paths": len(paths),
        "status": "PASS",
    }


def _object(value: object, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{field} is not an object")
    for key in value:
        if not isinstance(key, str):
            raise ValueError(f"{field} has a non-string key")
    return value


def _field(mapping: dict[str, Any], key: str, field: str) -> Any:
    if key not in mapping:
        raise ValueError(f"{field} is missing {key}")
    return mapping[key]


def _text(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} is not a string")
    return value


def _optional_text(mapping: dict[str, Any], key: str, field: str) -> str:
    value = mapping.get(key)
    if value is None:
        return ""
    return _text(value, field)


def _sequence(value: object, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    return value


def _integer(value: object, field: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{field} is not an integer")
    return value


def scan_self_check(
    record: object,
    collect_exit: object,
    collect_output: object,
    outcome: object,
) -> Row:
    """Cell and roles scans of a REM-0062 record, as the source computes them.

    Ported from row 283 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0062/scan_self_check.py``, SHA-256
    ``8b5aa4d11db493a549296409210be83ebe603f765a6cf70e3f7f3ce46ef11a1e``.
    The source reads the record and the preventive review outcome from disk,
    runs ``pytest --collect-only`` on the cited tests and prints a JSON report,
    exiting 1 when it lists errors. Only the transformation is transferred: the
    caller supplies the decoded record, the collected exit status and combined
    output, and the decoded outcome (``None`` when no review exists), and
    receives the same report. It does not read files, run pytest, print or
    reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _object(record, "record")
    exit_code = _integer(collect_exit, "collect_exit")
    collect_text = _text(collect_output, "collect_output")

    self_check = _object(
        _field(document, "input_robustness_self_check", "record"),
        "input_robustness_self_check",
    )
    table = _sequence(_field(self_check, "table", "input_robustness_self_check"), "table")
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    for index, raw_row in enumerate(table):
        row = _object(raw_row, f"table[{index}]")
        for key in REQUIRED_ROW_FIELDS:
            if key not in row or row[key] in ("", None, [], {}):
                errors.append(f"row {index} missing {key}")
        tests_value = row.get("tests") or []
        if not isinstance(tests_value, list):
            raise ValueError(f"row {index} tests is not a list")
        if not tests_value:
            errors.append(f"row {index} has no tests")
        for test in tests_value:
            if not isinstance(test, str) or "::" not in test:
                errors.append(f"row {index} test is not path::function: {test!r}")
            else:
                cited.append(test)
        checks = _object(row.get("checks") or {}, f"row {index} checks")
        if set(checks) != set(CHECK_KEYS):
            errors.append(f"row {index} check keys {sorted(checks)}")
        for name, value in checks.items():
            cells += 1
            if not isinstance(value, str) or not value:
                errors.append(f"row {index} {name} empty")
                continue
            kind = value.split(":", 1)[0].split(" ", 1)[0]
            if kind not in ("PASS", "FIXED", "N/A"):
                errors.append(f"row {index} {name} kind {kind!r}")
                continue
            counts[kind] += 1
            if kind == "N/A" and (len(value) < 40 or "." not in value):
                errors.append(f"row {index} {name} N/A without a sentence")
            if kind == "FIXED" and "(" not in value:
                errors.append(f"row {index} {name} FIXED does not name a class")
            if (
                row.get("rereads_stored_data")
                and name in REREAD_CHECK_KEYS
                and kind == "N/A"
            ):
                errors.append(f"row {index} {name} is N/A on a reread path")
    unique = sorted(set(cited))

    roles = _object(_field(document, "roles", "record"), "roles")
    compared = 0
    implementers = _sequence(
        _field(roles, "implementers", "roles"), "roles.implementers"
    )
    excluded_value = _sequence(
        _field(roles, "verifier_excluded_providers", "roles"),
        "roles.verifier_excluded_providers",
    )
    excluded: set[str] = set()
    for item in excluded_value:
        excluded.add(_text(item, "roles.verifier_excluded_providers[]"))
    providers: set[str] = set()
    for item in implementers:
        entry = _object(item, "roles.implementers[]")
        providers.add(
            _text(_field(entry, "provider", "roles.implementers[]"), "provider")
        )
    compared += len(providers) + len(excluded)
    missing = sorted(providers - excluded)
    if missing:
        errors.append(f"excluded providers miss implementers: {missing}")
    allowed_implementers = set(ALLOWED_IMPLEMENTERS)
    for item in implementers:
        entry = _object(item, "roles.implementers[]")
        compared += 3
        identity = (entry.get("agent"), entry.get("model"), entry.get("provider"))
        if identity not in allowed_implementers:
            errors.append(f"implementer identity {entry}")
    impl = _object(_field(document, "implementer", "record"), "implementer")
    compared += 3
    impl_identity = (
        _field(impl, "agent", "implementer"),
        _field(impl, "model", "implementer"),
        _field(impl, "provider", "implementer"),
    )
    if impl_identity != ("Grok Build", "grok-4.7", "xAI"):
        errors.append("top-level implementer differs from roles")
    role_reviewer = roles.get("preventive_reviewer")
    review = None
    if role_reviewer is not None:
        role_reviewer = _object(role_reviewer, "roles.preventive_reviewer")
        wanted = role_reviewer.get("request_id")
        for key, value in document.items():
            if (
                key.startswith("preventive_review")
                and isinstance(value, dict)
                and value.get("request_id") == wanted
            ):
                review = value
                break
    if review is None or role_reviewer is None:
        errors.append("preventive review identity is missing from the record")
    else:
        reviewer = _object(
            _field(review, "reviewer", "preventive review"),
            "preventive review reviewer",
        )
        for key in REVIEW_IDENTITY_KEYS:
            compared += 1
            if reviewer.get(key) != role_reviewer.get(key):
                errors.append(
                    f"preventive reviewer {key} differs between review and roles"
                )
        for key in REVIEW_SUMMARY_KEYS:
            compared += 1
            if review.get(key) != role_reviewer.get(key):
                errors.append(f"preventive review {key} differs between review and roles")
        reviewer_provider = _text(
            _field(reviewer, "provider", "preventive review reviewer"),
            "preventive review reviewer.provider",
        )
        compared += 1
        if reviewer_provider not in excluded:
            errors.append(f"excluded providers miss preventive reviewer: {reviewer_provider}")
        limits = _optional_text(
            reviewer,
            "independence_limits",
            "preventive review reviewer.independence_limits",
        )
        role_limits = _optional_text(
            role_reviewer,
            "independence_limits",
            "roles.preventive_reviewer.independence_limits",
        )
        compared += 2
        if "xAI" not in limits or "reserve" not in limits.lower():
            errors.append(
                "preventive reviewer independence_limits does not state the xAI reserve limit"
            )
        if limits != role_limits:
            errors.append("independence_limits differs between review and roles")
        outcome_document = _object(outcome, "outcome")
        outcome_reviewer = _object(
            _field(outcome_document, "reviewer", "outcome"), "outcome.reviewer"
        )
        mapped = {
            "agent": _field(outcome_reviewer, "process", "outcome.reviewer"),
            "model": _field(outcome_reviewer, "model", "outcome.reviewer"),
            "provider": _field(outcome_reviewer, "vendor", "outcome.reviewer"),
        }
        for key, value in mapped.items():
            compared += 1
            if reviewer.get(key) != value:
                errors.append(f"preventive reviewer {key} differs from the outcome file")
        compared += 1
        outcome_reserve = _optional_text(
            outcome_reviewer,
            "independence_limits",
            "outcome.reviewer.independence_limits",
        ).startswith("Revisore di riserva")
        if reviewer.get("reserve") is not outcome_reserve:
            errors.append("preventive reviewer reserve differs from the outcome file")
        for key, outcome_key in REVIEW_OUTCOME_KEYS:
            compared += 1
            if review.get(key) != _field(outcome_document, outcome_key, "outcome"):
                errors.append(f"preventive review {key} differs from the outcome file")
        compared += 1
        reviewed_head = _text(
            _field(review, "reviewed_head", "preventive review"),
            "preventive review.reviewed_head",
        )
        request_id = _text(
            _field(review, "request_id", "preventive review"),
            "preventive review.request_id",
        )
        if not reviewed_head.startswith(request_id.split("-pre")[0][-12:]):
            errors.append("request id does not cite the reviewed head")
        gate = _object(document.get("pre_campaign_gate") or {}, "pre_campaign_gate")
        compared += 2
        if gate.get("same_fact_as_review") is True and gate.get("head") != review.get(
            "reviewed_head"
        ):
            errors.append("gate head and reviewed head are marked as one fact but differ")
        severity = _object(
            review.get("findings_by_severity") or {}, "findings_by_severity"
        )
        blocking = severity.get("blocking")
        compared += 1
        if review.get("result") == "NO_BLOCKING_FINDINGS" and blocking != 0:
            errors.append("NO_BLOCKING_FINDINGS disagrees with the blocking count")
    if exit_code != 0:
        errors.append("pytest collect failed: " + collect_text[-500:])
    return {
        "cells": cells,
        "cited_tests": len(unique),
        "collect_exit": exit_code,
        "counts": counts,
        "errors": errors,
        "fields_compared": compared,
        "rows": len(table),
    }
