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
