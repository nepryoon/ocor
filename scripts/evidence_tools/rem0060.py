"""Registry checks of the blockers entries, from already acquired data.

Ported from row 278 of the OCOR-DEV-REM-0075 inventory,
``rem-0060/iter2/registry_check.py``, SHA-256
``66d9a300c91241acdf38dd0352ba232156b135fed15903c56ef91061476831af``. The
source applies STATE-REGISTRY-FULL-COMMIT and point 3 of
DR-STATUS-CLOSURE-SYNC to the ``blockers`` registry of the worktree state: for
every blocker whose evidence points to a decision request file it requires a
full commit and sha256, checks that the commit exists and is an ancestor of
the declared origin branch, compares the digest of the recorded file and, for
entries with a ``po_decision_ref`` and an open status history installed after
the cutoff, compares the status header of the referenced request with the
registry status and its digest. It prints a JSON report and exits 1 on any
error.

Only the validation is transferred: the caller supplies the decoded state and
three Git accessors (commit existence, ancestry, blob content) and receives
the report. This module runs no process, reads no file, takes no Git and
prints nothing. Where the source would crash on a malformed state, the port
refuses it with ``ValueError``, its typed error; a field of the wrong type is
refused instead of being converted with ``str``.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence

INSTALLED = "2026-11-10T00:06"
COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
REPORT_FIELDS = ("checked_entries", "errors", "open_decision_requests")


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


def _bytes(value: object, field: str) -> bytes:
    if not isinstance(value, bytes):
        raise ValueError(f"{field}: not bytes")
    return value


def _boolean(value: object, field: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{field}: not a boolean")
    return value


def _integer(value: object, field: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{field}: not an integer")
    return value


def _field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field}: missing {key}")
    return value[key]


def _status_history_until(
    entry: Mapping[str, object], index: int
) -> list[str]:
    """The ``until`` values of the history entries whose status is open."""
    history = _sequence(entry.get("status_history", []), f"blockers[{index}].status_history")
    until: list[str] = []
    for position, item in enumerate(history):
        row = _mapping(item, f"blockers[{index}].status_history[{position}]")
        status = _string(row.get("status", ""), f"blockers[{index}].status_history[{position}].status")
        if "OPEN" in status:
            until.append(_string(row.get("until", ""), f"blockers[{index}].status_history[{position}].until"))
    return until


def _reference_errors(
    entry: Mapping[str, object],
    index: int,
    identifier: str,
    status: str,
    show: Callable[[str, str], bytes],
) -> list[tuple[str, str]]:
    """The checks on the referenced decision request, as in the source."""
    reference = entry.get("po_decision_ref")
    if not isinstance(reference, Mapping):
        return []
    if min(_status_history_until(entry, index), default="") < INSTALLED:
        return []
    ref = _mapping(reference, f"blockers[{index}].po_decision_ref")
    commit = _string(ref.get("commit"), f"blockers[{index}].po_decision_ref.commit")
    path = _string(ref.get("path"), f"blockers[{index}].po_decision_ref.path")
    digest = _string(ref.get("sha256", ""), f"blockers[{index}].po_decision_ref.sha256")
    head = _bytes(show(commit, path), "show result")
    try:
        text = head.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("the referenced decision request is not UTF-8") from error
    errors: list[tuple[str, str]] = []
    status_line = next((line for line in text.splitlines() if line.startswith("Status:")), "")
    if f"`{status}`" not in status_line.split("(")[0]:
        errors.append((identifier, f"header {status_line[:60]!r} != {status}"))
    if hashlib.sha256(head).hexdigest() != digest:
        errors.append((identifier, "disposition sha256 mismatch"))
    return errors


def check_registry(
    state: object,
    commit_exists: Callable[[str], bool],
    is_ancestor: Callable[[str, str], bool],
    show: Callable[[str, str], bytes],
) -> dict[str, object]:
    """Check the blockers registry of a decoded state and return the report.

    The caller supplies the decoded state and three Git accessors:
    ``commit_exists(commit)``, ``is_ancestor(commit, ref)`` and
    ``show(commit, path)`` returning the blob bytes. The returned report has
    the keys of the source, in its order: ``checked_entries``, ``errors`` as
    pairs of blocker identifier and message, and ``open_decision_requests``.
    """
    if not callable(commit_exists) or not callable(is_ancestor) or not callable(show):
        raise ValueError("a Git accessor is not callable")
    root = _mapping(state, "state")
    blockers = _sequence(root.get("blockers"), "blockers")
    errors: list[tuple[str, str]] = []
    open_requests: list[str] = []
    checked = 0
    for index, raw in enumerate(blockers):
        entry = _mapping(raw, f"blockers[{index}]")
        identifier = _string(entry.get("id"), f"blockers[{index}].id")
        status = _string(entry.get("status"), f"blockers[{index}].status")
        if "OPEN" in status and "DECISION" in status and "REQUIRED" in status:
            open_requests.append(identifier)
        evidence = entry.get("evidence")
        if not isinstance(evidence, Mapping) or "path" not in evidence:
            continue
        path = _string(evidence.get("path"), f"blockers[{index}].evidence.path")
        if "decision_requests/" not in path:
            continue
        checked += 1
        commit = _string(evidence.get("commit", ""), f"blockers[{index}].evidence.commit")
        branch = _string(evidence.get("branch", ""), f"blockers[{index}].evidence.branch")
        digest = _string(evidence.get("sha256", ""), f"blockers[{index}].evidence.sha256")
        if COMMIT.fullmatch(commit) is None or DIGEST.fullmatch(digest) is None:
            errors.append((identifier, "abbreviated commit or sha256"))
            continue
        if not _boolean(commit_exists(commit), "commit_exists result"):
            errors.append((identifier, "commit missing"))
            continue
        if not _boolean(is_ancestor(commit, f"origin/{branch}"), "is_ancestor result"):
            errors.append((identifier, f"commit not on origin/{branch}"))
            continue
        blob = _bytes(show(commit, path), "show result")
        if hashlib.sha256(blob).hexdigest() != digest:
            errors.append((identifier, "sha256 mismatch"))
        errors.extend(_reference_errors(entry, index, identifier, status, show))
    return {
        "checked_entries": checked,
        "errors": errors,
        "open_decision_requests": open_requests,
    }


def _report(value: object) -> Mapping[str, object]:
    report = _mapping(value, "report")
    checked = _integer(_field(report, "checked_entries", "report"), "report.checked_entries")
    if checked < 0:
        raise ValueError("report.checked_entries: negative")
    for error in _sequence(_field(report, "errors", "report"), "report.errors"):
        pair = _sequence(error, "report.errors[]")
        if len(pair) != 2:
            raise ValueError("report.errors[]: not a pair")
        for part in pair:
            _string(part, "report.errors[]")
    for item in _sequence(
        _field(report, "open_decision_requests", "report"),
        "report.open_decision_requests",
    ):
        _string(item, "report.open_decision_requests[]")
    return report


def render(report: object) -> str:
    """The printed text of the source: JSON indented by one and a final newline."""
    return json.dumps(dict(_report(report)), indent=1) + "\n"


def exit_code(report: object) -> int:
    """The exit status of the source: 1 if the report has an error, else 0."""
    errors = _sequence(_field(_report(report), "errors", "report"), "report.errors")
    return 1 if len(errors) else 0


# The cell scan of the self-check table, from row 279 of the inventory.
CELL_REREAD_COLUMNS = ("strict_decoding", "types_before_conversions", "finite_numbers")
CELL_ROW_FIELDS = ("file", "function", "paths", "tests")
CELL_COUNT_KEYS = ("PASS", "FIXED", "N/A", "OTHER")
CELL_FIXED = re.compile(r"FIXED \([^)]{10,}")
CELL_PASS = re.compile(r"PASS \(.{10,}")
CELL_MIN_REASON_WORDS = 6


def _cell_row_field(row: Mapping[str, object], key: str) -> str:
    """A row field: absent reads as empty, as ``row.get`` does in the source."""
    return _string(row.get(key, ""), key)


def _cell_row_tests(row: Mapping[str, object]) -> list[str]:
    raw = row.get("tests", [])
    return [_string(item, "tests[]") for item in _sequence(raw, "tests")]


def _cell_row_checks(row: Mapping[str, object]) -> dict[str, str]:
    raw = _mapping(row.get("checks", {}), "checks")
    checks: dict[str, str] = {}
    for column, cell in raw.items():
        checks[column] = _string(cell, f"checks[{column}]")
    return checks


def normalise_collected(stdout: object) -> set[str]:
    """The collected identifiers as the cell scan reads them.

    Every line that contains ``::`` keeps its part before the first ``[``; an
    identifier without the ``ocor-runtime/`` or ``reports/`` prefix is taken
    as relative to ``ocor-runtime``, where pytest may print it.
    """
    text = _string(stdout, "stdout")
    collected: set[str] = set()
    for raw in text.splitlines():
        if "::" not in raw:
            continue
        node = raw.split("[")[0]
        if not node.startswith(("ocor-runtime/", "reports/")):
            node = "ocor-runtime/" + node
        collected.add(node)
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
        if len(reason.split()) < CELL_MIN_REASON_WORDS or not reason.rstrip(")").strip():
            errors.append(f"row {number} {column}: N/A without a one-sentence reason")
        if column in CELL_REREAD_COLUMNS and rereads:
            errors.append(f"row {number} {column}: N/A on a path that re-reads stored data")
    elif text.startswith("FIXED"):
        counts["FIXED"] += 1
        if CELL_FIXED.match(text) is None:
            errors.append(f"row {number} {column}: FIXED without the class of the defect")
    elif text.startswith("PASS"):
        counts["PASS"] += 1
        if column in CELL_REREAD_COLUMNS and rereads and CELL_PASS.match(text) is None:
            errors.append(
                f"row {number} {column}: PASS on a re-reading path without the reason "
                "or the line that checks the data"
            )
    else:
        counts["OTHER"] += 1
        errors.append(f"row {number} {column}: cell does not start with PASS, FIXED or N/A")
    return errors


def scan_cells(record: object, collect_stdout: object, collect_exit: object) -> dict[str, object]:
    """The report of the cell scan over a decoded record and a collection output.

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
        for column in _sequence(
            _field(self_check, "columns", "input_robustness_self_check"), "columns"
        )
    ]
    table = _sequence(_field(self_check, "table", "input_robustness_self_check"), "table")
    stdout = _string(collect_stdout, "collect_stdout")
    collect_status = _integer(collect_exit, "collect_exit")

    errors: list[str] = []
    counts = dict.fromkeys(CELL_COUNT_KEYS, 0)
    cited: set[str] = set()
    for number, raw_row in enumerate(table, 1):
        row = _mapping(raw_row, f"table[{number}]")
        values = {key: _cell_row_field(row, key) for key in CELL_ROW_FIELDS[:3]}
        tests = _cell_row_tests(row)
        for key in CELL_ROW_FIELDS:
            if not (tests if key == "tests" else values[key]):
                errors.append(f"row {number}: missing {key}")
        reads_stored = row.get("reads_stored_data")
        if type(reads_stored) is not bool:
            errors.append(f"row {number}: reads_stored_data classification missing")
            reads_stored = False
        checks = _cell_row_checks(row)
        if set(checks) != set(columns):
            errors.append(
                f"row {number}: columns {sorted(checks)} differ from {sorted(columns)}"
            )
        for column, cell in checks.items():
            errors.extend(_cell_errors(number, column, cell, reads_stored, counts))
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
        "collect_exit": collect_status,
        "errors": errors,
    }


def _cell_report(value: object) -> Mapping[str, object]:
    report = _mapping(value, "report")
    for key in ("rows", "cells", "cited_tests", "collected_cited", "collect_exit"):
        count = _integer(_field(report, key, "report"), f"report.{key}")
        if count < 0:
            raise ValueError(f"report.{key}: negative")
    counts = _mapping(_field(report, "counts", "report"), "report.counts")
    for key in CELL_COUNT_KEYS:
        count = _integer(_field(counts, key, "report.counts"), f"report.counts.{key}")
        if count < 0:
            raise ValueError(f"report.counts.{key}: negative")
    for error in _sequence(_field(report, "errors", "report"), "report.errors"):
        _string(error, "report.errors[]")
    return report


def render_cell_report(report: object) -> str:
    """The printed text of the cell scan: indented JSON and a final newline."""
    return json.dumps(dict(_cell_report(report)), indent=2) + "\n"


def cell_exit_code(report: object) -> int:
    """The exit status of the cell scan: 1 if the report has an error, else 0."""
    errors = _sequence(_field(_cell_report(report), "errors", "report"), "report.errors")
    return 1 if len(errors) else 0


# Coherence scan of a unit record, ported from row 280 of the inventory,
# ``rem-0060/iter6/coherence_scan.py`` (RECORD-ROLES-COHERENCE-SCAN).
# Only the pure comparisons are transferred: the caller supplies the record
# already decoded, a ``show(commit, path)`` accessor for the content at a
# commit, a ``read_file(path)`` accessor for the file on the head, an
# ``is_ancestor(commit)`` predicate and a ``path_exists(path)`` predicate.

IMPLEMENTER_KEYS = frozenset({"agent", "iterations", "model", "provider", "role"})
ITALIAN = re.compile(
    r"\b(della|delle|degli|che|una|sono|nella|questo|questa|iterazione|decisione)\b"
)


def _identity(entry: Mapping[str, object]) -> tuple[object, object, object]:
    return (entry.get("agent"), entry.get("model"), entry.get("provider"))


def implementer_errors(
    record: object,
) -> tuple[list[str], set[tuple[object, object, object]]]:
    """Key and identity checks on ``implementers``; the identities feed the roles check."""
    rec = _mapping(record, "record")
    entries = _sequence(rec.get("implementers", []), "record.implementers")
    errors: list[str] = []
    identities: set[tuple[object, object, object]] = set()
    for item in entries:
        entry = _mapping(item, "record.implementers[]")
        if set(entry) != IMPLEMENTER_KEYS:
            errors.append(
                f"implementer keys {sorted(entry)} differ from {sorted(IMPLEMENTER_KEYS)}"
            )
        identities.add(_identity(entry))
    return errors, identities


def roles_implementer_errors(
    record: object, identities: set[tuple[object, object, object]]
) -> list[str]:
    """Every ``roles.implementers`` identity must be declared in ``implementers``."""
    rec = _mapping(record, "record")
    roles = _mapping(rec.get("roles") or {}, "record.roles")
    entries = _sequence(roles.get("implementers", []), "record.roles.implementers")
    errors: list[str] = []
    for item in entries:
        entry = _mapping(item, "record.roles.implementers[]")
        if _identity(entry) not in identities:
            errors.append(f"roles.implementers {dict(entry)} not in implementers")
    return errors


def preventive_review_errors(preventive_review: object, roles: object) -> list[str]:
    """The preventive reviewer of the review block must match the declared roles."""
    review = _mapping(preventive_review or {}, "preventive_review")
    roles_map = _mapping(roles or {}, "roles")
    reviewer_entry = roles_map.get("preventive_reviewer")
    if not review or not reviewer_entry:
        return []
    reviewer = _mapping(review.get("reviewer", {}), "preventive_review.reviewer")
    role = _mapping(reviewer_entry, "roles.preventive_reviewer")
    errors: list[str] = []
    for key in ("agent", "model", "provider"):
        if reviewer.get(key) != role.get(key):
            errors.append(
                f"preventive reviewer {key}: {reviewer.get(key)!r} vs roles {role.get(key)!r}"
            )
    if review.get("reserve_reviewer") != role.get("reserve_reviewer"):
        errors.append(
            "reserve flag of the preventive reviewer differs between preventive_review and roles"
        )
    return errors


def decided_request_errors(
    request: object,
    show: Callable[[str, str], bytes | None],
    read_file: Callable[[str], bytes | None],
) -> list[str]:
    """A decided request must have full commit and digest, matching content and head file."""
    entry = _mapping(request, "decided_request")
    identifier = _string(_field(entry, "id", "decided_request"), "decided_request.id")
    path = _string(_field(entry, "path", "decided_request"), "decided_request.path")
    pairs = (
        (
            _field(entry, "commit", "decided_request"),
            _field(entry, "sha256", "decided_request"),
        ),
        (
            _field(entry, "disposition_commit", "decided_request"),
            _field(entry, "disposition_sha256", "decided_request"),
        ),
    )
    errors: list[str] = []
    for raw_commit, raw_digest in pairs:
        commit = _string(raw_commit, "decided_request.commit")
        digest = _string(raw_digest, "decided_request.sha256")
        shown = show(commit, path)
        if shown is None or hashlib.sha256(shown).hexdigest() != digest:
            errors.append(
                f"{identifier}: {path} at {commit[:12]} does not have sha256 {digest[:12]}"
            )
        if len(commit) != 40 or len(digest) != 64:
            errors.append(f"{identifier}: abbreviated commit or digest")
    head = read_file(path) or b""
    disposition = _string(
        _field(entry, "disposition_sha256", "decided_request"),
        "decided_request.disposition_sha256",
    )
    if hashlib.sha256(head).hexdigest() != disposition:
        errors.append(
            f"{identifier}: the file on the head is not byte-identical to the disposition commit"
        )
    return errors


def _history_commits(record: object) -> dict[str, str]:
    rec = _mapping(record, "record")
    tdd = _mapping(rec.get("tdd", {}), "record.tdd")
    commits: dict[str, str] = {}
    for key, value in tdd.items():
        if isinstance(value, Mapping) and "commit" in value:
            commits[_string(key, "record.tdd key")] = _string(
                value["commit"], f"record.tdd.{key}.commit"
            )
    self_check = _mapping(
        rec.get("input_robustness_self_check", {}),
        "record.input_robustness_self_check",
    )
    refactor = self_check.get("refactor")
    if refactor:
        commits["self_check.refactor"] = _string(
            refactor, "record.input_robustness_self_check.refactor"
        )
    for key in ("red", "green"):
        entries = _sequence(
            self_check.get(key, []), f"record.input_robustness_self_check.{key}"
        )
        for index, commit in enumerate(entries):
            commits[f"self_check.{key}[{index}]"] = _string(
                commit, f"record.input_robustness_self_check.{key}[{index}]"
            )
    return commits


def history_commit_errors(
    record: object, is_ancestor: Callable[[str], bool]
) -> list[str]:
    """Every TDD and self-check commit must be in the history of the head."""
    errors: list[str] = []
    for name, commit in _history_commits(record).items():
        if not is_ancestor(commit):
            errors.append(f"{name}: commit {commit} not in the history of the head")
    return errors


def requalification_missing_errors(
    record: object, path_exists: Callable[[str], bool]
) -> list[str]:
    """Every planned requalification must name an existing latest record."""
    rec = _mapping(record, "record")
    planned = _mapping(
        rec.get("requalifications_planned", {}), "record.requalifications_planned"
    )
    classification = _sequence(
        planned.get("classification", []),
        "record.requalifications_planned.classification",
    )
    errors: list[str] = []
    for item in classification:
        entry = _mapping(item, "record.requalifications_planned.classification[]")
        task = _string(_field(entry, "task_id", "classification"), "classification.task_id")
        latest = _string(
            _field(entry, "latest_record", "classification"), "classification.latest_record"
        )
        if not path_exists(latest):
            errors.append(f"{task}: latest record {latest} missing")
    return errors


def language_errors(value: object, path: str = "record") -> tuple[list[str], int]:
    """Free texts with a space must be in the language of the record (English)."""
    errors: list[str] = []
    compared = 0
    if isinstance(value, Mapping):
        for key, item in value.items():
            item_errors, item_compared = language_errors(item, f"{path}.{key}")
            errors.extend(item_errors)
            compared += item_compared
    elif isinstance(value, list):
        for index, item in enumerate(value):
            item_errors, item_compared = language_errors(item, f"{path}[{index}]")
            errors.extend(item_errors)
            compared += item_compared
    elif isinstance(value, str) and " " in value:
        compared += 1
        if ITALIAN.search(value) and "NCP-" not in value[:0]:
            errors.append(
                f"{path}: free text not in the language of the record: {value[:80]!r}"
            )
    return errors, compared


def scan_coherence(
    record: object,
    show: Callable[[str, str], bytes | None],
    read_file: Callable[[str], bytes | None],
    is_ancestor: Callable[[str], bool],
    path_exists: Callable[[str], bool],
) -> dict[str, object]:
    """The coherence report of the source: fields compared and errors."""
    rec = _mapping(record, "record")
    compared = 0
    errors: list[str] = []

    implementers = _sequence(rec.get("implementers", []), "record.implementers")
    compared += len(implementers)
    implementer_problems, identities = implementer_errors(rec)
    errors.extend(implementer_problems)

    roles = _mapping(rec.get("roles") or {}, "record.roles")
    roles_implementers = _sequence(
        roles.get("implementers", []), "record.roles.implementers"
    )
    compared += len(roles_implementers)
    errors.extend(roles_implementer_errors(rec, identities))

    preventive_review = rec.get("preventive_review") or {}
    if preventive_review and roles.get("preventive_reviewer"):
        compared += 1
    errors.extend(preventive_review_errors(preventive_review, roles))

    decided = _sequence(rec.get("decided_requests", []), "record.decided_requests")
    for request in decided:
        compared += 3
        errors.extend(decided_request_errors(request, show, read_file))

    compared += len(_history_commits(rec))
    errors.extend(history_commit_errors(rec, is_ancestor))

    planned = _mapping(
        rec.get("requalifications_planned", {}), "record.requalifications_planned"
    )
    classification = _sequence(
        planned.get("classification", []),
        "record.requalifications_planned.classification",
    )
    compared += len(classification)
    errors.extend(requalification_missing_errors(rec, path_exists))

    language_problems, language_compared = language_errors(
        {k: v for k, v in rec.items() if k not in ("acceptance_criteria_results",)},
        "record",
    )
    compared += language_compared
    errors.extend(language_problems)

    return {"fields_compared": compared, "errors": errors}


def _coherence_report(value: object) -> Mapping[str, object]:
    report = _mapping(value, "report")
    if set(report) != {"fields_compared", "errors"}:
        raise ValueError(f"report: fields {sorted(report)} differ from the source report")
    count = _integer(_field(report, "fields_compared", "report"), "report.fields_compared")
    if count < 0:
        raise ValueError("report.fields_compared: negative")
    for error in _sequence(_field(report, "errors", "report"), "report.errors"):
        _string(error, "report.errors[]")
    return report


def coherence_exit_code(report: object) -> int:
    """The exit status of the coherence scan: 1 if the report has an error, else 0."""
    errors = _sequence(
        _field(_coherence_report(report), "errors", "report"), "report.errors"
    )
    return 1 if len(errors) else 0
