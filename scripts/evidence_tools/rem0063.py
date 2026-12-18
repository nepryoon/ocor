"""Registry integrity, self-check cells and status headers of the entries.

Ported from row 290 of the OCOR-DEV-REM-0075 inventory,
``rem-0063/cycle13-review-fix-20261120/registry-check.py``, SHA-256
``7d5a5aa333740523a5d55557012b247139fc512d7fa40536c4e0e6e473913762``. The
source applies STATE-REGISTRY-FULL-COMMIT and the closure rule of
DR-STATUS-CLOSURE-SYNC to the ``blockers`` registry of the worktree state. It
takes the integrated tasks from ``completed_evidence_tasks`` and from the
remediation rows whose status says ``MERGED`` or ``INTEGRATED`` (without
``NOT_MERGED``, ``NOT_INTEGRATED``, ``AWAITING`` or ``PENDING``), notes the
entries that still list one of them, and for every ``evidence`` or
``po_decision_ref`` that points into ``decision_requests/`` checks the
recorded commit, its presence, its ancestry on the declared branch, the
digest of the file and, for a disposition recorded after the installation
cutoff, the status header of the request against the registry status. It
prints a JSON report and exits 1 when an integrity error is found.

Only the validation is transferred: the caller supplies the decoded state and
five Git accessors (``rev_parse``, ``commit_exists``, ``is_ancestor``,
``show`` and ``commit_timestamp``) and receives the report. This module runs
no process, reads no file, takes no Git and prints nothing. Where the source
would crash on a malformed state, the port refuses it with ``ValueError``,
its typed error; a field of the wrong type is refused instead of being
converted with ``str``. A malformed registry reference, which the source
records as an integrity error through its ``KeyError`` and assertion capture,
is recorded the same way, with the typed message of the port. A Git accessor
returns ``None`` when Git cannot answer, as in the other ports of this unit:
the port records the failure as an integrity error.

The cell scan is ported from row 292, ``rem-0063/cycle9/cell_scan_cycle9.py``,
SHA-256 ``8117a7e1a599ed05bb5cc3e04bd2746afcde9644bf78130f59b408da282ea305``.
The source checks the ``input_robustness_self_check`` table of a record: the
required fields of each row, its cited tests, and the six mandatory checks,
with the PASS, FIXED and N/A counters and the rules that a FIXED value names a
class, that an N/A value carries a sentence and that the three NA fields are
not N/A on a path that rereads stored data; then it collects the cited tests
with pytest and reports the ones that pytest does not collect, plus the exit
code and the tail of its output. Only the pure part is transferred: the caller
supplies the decoded table and the pytest output, and receives the two
reports. The interpreter path and the subprocess of the source stay in the
caller.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence

INSTALLED = "2026-11-10T00:06:00+01:00"
COMMIT = re.compile(r"[0-9a-f]{40}")
STATUS_HEADER = re.compile(r"\s*(?:\*\*)?(?:Status|Stato)\b", re.IGNORECASE)
REMEDIATION = re.compile(r"REM_(\d{4})_")
INTEGRATED_MARKERS = ("MERGED", "INTEGRATED")
NON_INTEGRATED_MARKERS = ("NOT_MERGED", "NOT_INTEGRATED", "AWAITING", "PENDING")
REPORT_FIELDS = ("references", "headers", "historical_discrepancies", "integrity_errors")


class RegistryReferenceError(Exception):
    """A Git accessor could not resolve or read a registry reference."""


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


def installed_epoch(value: object = INSTALLED) -> int:
    """The installation cutoff as Unix seconds, as the source computes it.

    ``datetime.fromisoformat`` on an aware timestamp gives the same instant in
    every timezone, so the result does not depend on the local zone. Commit
    times are whole seconds, so the integer is compared like the source's
    float.
    """
    text = _string(value, "installed")
    try:
        moment = datetime.datetime.fromisoformat(text)
    except ValueError as error:
        raise ValueError("installed: not an ISO 8601 timestamp") from error
    if moment.tzinfo is None:
        raise ValueError("installed: no timezone")
    return int(moment.timestamp())


def integrated_tasks(state: object) -> tuple[str, ...]:
    """The completed tasks plus the integrated remediations, as the source."""
    root = _mapping(state, "state")
    completed = _sequence(_field(root, "completed_evidence_tasks", "state"), "completed_evidence_tasks")
    integrated = {_string(task, "completed_evidence_tasks[]") for task in completed}
    remediations = _mapping(root.get("remediation_status", {}), "remediation_status")
    for key, raw in remediations.items():
        name = _string(key, "remediation_status key")
        if not isinstance(raw, Mapping):
            continue
        row = _mapping(raw, f"remediation_status[{name}]")
        status = _string(row.get("status", ""), f"remediation_status[{name}].status")
        number = REMEDIATION.match(name)
        if number and any(marker in status for marker in INTEGRATED_MARKERS) and not any(
            marker in status for marker in NON_INTEGRATED_MARKERS
        ):
            integrated.add("OCOR-DEV-REM-" + number.group(1))
    return tuple(sorted(integrated))


def _blocked_tasks(entry: Mapping[str, object], index: int) -> Sequence[object]:
    tasks = entry.get("blocked_tasks_after_decision", entry.get("blocked_tasks", []))
    if tasks is None:
        return ()
    return _sequence(tasks, f"blockers[{index}].blocked_tasks")


def _scan_reference(
    entry: Mapping[str, object],
    index: int,
    key: str,
    cutoff: int,
    rev_parse: Callable[[str], str | None],
    commit_exists: Callable[[str], bool],
    is_ancestor: Callable[[str, str], bool],
    show: Callable[[str, str], bytes | None],
    commit_timestamp: Callable[[str], int | None],
    identifier: str,
    status: str,
    scanned: int,
    headers: int,
    historical: list[list[str]],
) -> tuple[int, int, str | None]:
    """One ``evidence`` or ``po_decision_ref`` entry of the source loop.

    Returns the updated counters and the message of an integrity error, or
    ``None``. The source records the error and continues with the next entry.
    """
    raw = entry.get(key)
    if not isinstance(raw, Mapping):
        return scanned, headers, None
    ref = _mapping(raw, f"blockers[{index}].{key}")
    path = _string(ref.get("path", ""), f"blockers[{index}].{key}.path")
    if "decision_requests/" not in path:
        return scanned, headers, None
    scanned += 1
    try:
        commit = _string(_field(ref, "commit", f"blockers[{index}].{key}"), f"blockers[{index}].{key}.commit")
        digest = _string(_field(ref, "sha256", f"blockers[{index}].{key}"), f"blockers[{index}].{key}.sha256")
        if key == "evidence":
            branch: str | None = _string(
                _field(ref, "branch", f"blockers[{index}].{key}"),
                f"blockers[{index}].{key}.branch",
            )
            if COMMIT.fullmatch(commit) is None:
                raise RegistryReferenceError("abbreviated evidence commit")
        else:
            raw_branch = ref.get("branch")
            branch = None if raw_branch is None else _string(raw_branch, f"blockers[{index}].{key}.branch")
            if len(commit) != 40:
                historical.append([identifier, "abbreviated disposition commit", commit])
                resolved = rev_parse(commit + "^{commit}")
                if resolved is None:
                    raise RegistryReferenceError("revision not found")
                commit = _string(resolved, "rev_parse result").strip()
        if not _boolean(commit_exists(commit), "commit_exists result"):
            raise RegistryReferenceError("commit missing")
        if branch and not _boolean(is_ancestor(commit, "origin/" + branch), "is_ancestor result"):
            raise RegistryReferenceError("commit not on origin/" + branch)
        raw_blob = show(commit, path)
        if raw_blob is None:
            raise RegistryReferenceError("file missing")
        blob = _bytes(raw_blob, "show result")
        if hashlib.sha256(blob).hexdigest() != digest:
            raise RegistryReferenceError("sha256 mismatch")
        if key == "po_decision_ref":
            raw_moment = commit_timestamp(commit)
            if raw_moment is None:
                raise RegistryReferenceError("commit time unavailable")
            moment = _integer(raw_moment, "commit_timestamp result")
            if moment >= cutoff:
                headers += 1
                try:
                    text = blob.decode("utf-8")
                except UnicodeDecodeError as error:
                    raise RegistryReferenceError("decision request is not UTF-8") from error
                header = next(
                    (line for line in text.splitlines()[:20] if STATUS_HEADER.match(line)),
                    "",
                )
                if re.search(r"\b" + re.escape(status) + r"\b", header) is None:
                    historical.append([identifier, "disposition header", header[:130], status])
    except (RegistryReferenceError, ValueError) as error:
        # The source records KeyError and AssertionError here and continues.
        return scanned, headers, str(error)
    return scanned, headers, None


def scan_registry(
    state: object,
    installed: object,
    rev_parse: Callable[[str], str | None],
    commit_exists: Callable[[str], bool],
    is_ancestor: Callable[[str, str], bool],
    show: Callable[[str, str], bytes | None],
    commit_timestamp: Callable[[str], int | None],
) -> dict[str, object]:
    """Check the blockers registry of a decoded state and return the report.

    The caller supplies the decoded state, the installation cutoff (an ISO
    timestamp, or its Unix seconds) and the five Git accessors of the module
    docstring. The report has the keys of the source, in its order:
    ``references``, ``headers``, ``historical_discrepancies`` and
    ``integrity_errors``.
    """
    for accessor in (rev_parse, commit_exists, is_ancestor, show, commit_timestamp):
        if not callable(accessor):
            raise ValueError("a Git accessor is not callable")
    cutoff = installed_epoch(installed) if isinstance(installed, str) else _integer(installed, "installed")
    root = _mapping(state, "state")
    integrated = set(integrated_tasks(root))
    errors: list[list[str]] = []
    historical: list[list[str]] = []
    scanned = 0
    headers = 0
    blockers = _sequence(_field(root, "blockers", "state"), "blockers")
    for index, raw in enumerate(blockers):
        entry = _mapping(raw, f"blockers[{index}]")
        identifier = _string(entry.get("id"), f"blockers[{index}].id")
        status = _string(entry.get("status"), f"blockers[{index}].status")
        if "OPEN" not in status:
            for position, task in enumerate(_blocked_tasks(entry, index)):
                name = _string(task, f"blockers[{index}].blocked_tasks[{position}]")
                if name in integrated:
                    historical.append([identifier, "lists integrated task", name])
        for key in ("evidence", "po_decision_ref"):
            scanned, headers, error = _scan_reference(
                entry,
                index,
                key,
                cutoff,
                rev_parse,
                commit_exists,
                is_ancestor,
                show,
                commit_timestamp,
                identifier,
                status,
                scanned,
                headers,
                historical,
            )
            if error is not None:
                errors.append([identifier, key, error])
    return {
        "references": scanned,
        "headers": headers,
        "historical_discrepancies": historical,
        "integrity_errors": errors,
    }


def _report(value: object) -> Mapping[str, object]:
    report = _mapping(value, "report")
    references = _integer(_field(report, "references", "report"), "report.references")
    headers = _integer(_field(report, "headers", "report"), "report.headers")
    if references < 0 or headers < 0:
        raise ValueError("report: negative count")
    discrepancies = _sequence(
        _field(report, "historical_discrepancies", "report"), "report.historical_discrepancies"
    )
    for entry in discrepancies:
        parts = _sequence(entry, "report.historical_discrepancies[]")
        if not 3 <= len(parts) <= 4:
            raise ValueError("report.historical_discrepancies[]: wrong length")
        for part in parts:
            _string(part, "report.historical_discrepancies[]")
    for entry in _sequence(_field(report, "integrity_errors", "report"), "report.integrity_errors"):
        parts = _sequence(entry, "report.integrity_errors[]")
        if len(parts) != 3:
            raise ValueError("report.integrity_errors[]: not a triple")
        for part in parts:
            _string(part, "report.integrity_errors[]")
    return report


def render(report: object) -> str:
    """The printed text of the source: sorted keys, two spaces, final newline."""
    return json.dumps(dict(_report(report)), sort_keys=True, indent=2) + "\n"


def exit_code(report: object) -> int:
    """The exit status of the source: 1 if an integrity error is present."""
    errors = _sequence(_field(_report(report), "integrity_errors", "report"), "report.integrity_errors")
    return 1 if len(errors) else 0


CELL_NA_FIELDS = ("strict_decoding", "types_before_conversions", "finite_numbers")
CELL_REQUIRED_CHECKS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)
CELL_ROW_KEYS = ("file", "function", "paths", "tests")
CELL_DETAIL = 20
CELL_SCAN_FIELDS = ("rows", "cells", "PASS", "FIXED", "N/A", "errors", "tests")
CELL_COLLECTION_FIELDS = ("collected", "errors")


def _non_negative(value: object, field: str) -> int:
    number = _integer(value, field)
    if number < 0:
        raise ValueError(f"{field}: negative count")
    return number


def _texts(value: object, field: str) -> list[str]:
    items = _sequence(value, field)
    return [_string(item, field + "[]") for item in items]


def scan_cells(table: object) -> dict[str, object]:
    """Check the self-check table of a record and return the scan report.

    The table is a sequence of row objects. As in the source, a row problem is
    recorded in ``errors`` and the scan continues: a missing or empty required
    field, a test identifier that is not ``path::function``, a check that is
    missing, is not a string or does not start with PASS, FIXED or N/A, a FIXED
    value that does not name a class, an N/A value without a sentence, and an
    N/A of the three NA fields on a path that rereads stored data. The report
    has the source's counters and the cited tests, deduplicated in order. A
    table that is not a sequence of objects, or a ``rereads_stored_data`` that
    is not a boolean, raises ``ValueError``.
    """
    rows = _sequence(table, "table")
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cited: list[str] = []
    for index, raw in enumerate(rows):
        row = _mapping(raw, f"table[{index}]")
        if "rereads_stored_data" in row:
            _boolean(row["rereads_stored_data"], f"table[{index}].rereads_stored_data")
        for key in CELL_ROW_KEYS:
            if key not in row or row[key] in ("", [], None):
                errors.append(f"row {index} missing {key}")
        tests = row.get("tests")
        if not isinstance(tests, list) or not tests:
            errors.append(f"row {index} has no tests")
        else:
            for test in tests:
                if not isinstance(test, str) or "::" not in test:
                    errors.append(f"row {index} test id is not path::function: {test!r}")
                else:
                    cited.append(test)
        checks = row.get("checks")
        if not isinstance(checks, Mapping):
            errors.append(f"row {index} checks are not an object")
            continue
        for name in CELL_REQUIRED_CHECKS:
            if name not in checks:
                errors.append(f"row {index} missing check {name}")
                continue
            value = checks[name]
            if not isinstance(value, str):
                errors.append(f"row {index} {name} is not a string")
                continue
            if value.startswith("PASS"):
                counts["PASS"] += 1
            elif value.startswith("FIXED"):
                counts["FIXED"] += 1
                if len(value.split(":", 1)[-1].strip()) < CELL_DETAIL:
                    errors.append(f"row {index} {name} FIXED does not name a class")
            elif value.startswith("N/A"):
                counts["N/A"] += 1
                if value.strip() in {"N/A", "N/A:"} or len(value.split(":", 1)[-1].strip()) < CELL_DETAIL:
                    errors.append(f"row {index} {name} N/A has no sentence")
                if row.get("rereads_stored_data") is True and name in CELL_NA_FIELDS:
                    errors.append(f"row {index} {name} is N/A on a path that rereads stored data")
            else:
                errors.append(f"row {index} {name} does not start with PASS, FIXED or N/A")
    return {
        "rows": len(rows),
        "cells": sum(counts.values()),
        "PASS": counts["PASS"],
        "FIXED": counts["FIXED"],
        "N/A": counts["N/A"],
        "errors": errors,
        "tests": list(dict.fromkeys(cited)),
    }


def collected_as(test: object, line: object) -> bool:
    """Whether a pytest collection line collects a cited test.

    A line collects the test when it is the test or starts with the test and a
    parametrisation bracket. A test starting with ``ocor-runtime/`` is also
    matched without that prefix, as in the source.
    """
    target = _string(test, "test")
    text = _string(line, "line")
    candidates = [target]
    prefix = "ocor-runtime/"
    if target.startswith(prefix):
        candidates.append(target[len(prefix) :])
    return any(text == candidate or text.startswith(candidate + "[") for candidate in candidates)


def collection_report(
    tests: object, stdout: object, stderr: object, returncode: object
) -> dict[str, object]:
    """Interpret the pytest collection output of the source.

    The caller supplies the cited tests (deduplicated here in order), the
    standard output and error of ``pytest --collect-only -q`` and its exit
    code. ``collected`` counts the stripped output lines that contain ``::``,
    as in the source. A cited test that no line collects is an error; a
    non-zero exit code adds its message and the last 500 characters of the
    combined output with the line breaks joined by `` | ``.
    """
    unique = _texts(tests, "tests")
    output = _string(stdout, "stdout")
    error_output = _string(stderr, "stderr")
    code = _integer(returncode, "returncode")
    lines = [line.strip() for line in output.splitlines() if "::" in line]
    errors: list[str] = []
    for test in dict.fromkeys(unique):
        if not any(collected_as(test, line) for line in lines):
            errors.append(f"cited test not collected: {test}")
    if code != 0:
        errors.append(f"pytest collect exit {code}")
        errors.append((output + error_output)[-500:].replace("\n", " | "))
    return {"collected": len(lines), "errors": errors}


def _cell_scan_record(value: object) -> Mapping[str, object]:
    report = _mapping(value, "scan")
    if set(report) != set(CELL_SCAN_FIELDS):
        raise ValueError("scan: wrong fields")
    for key in ("rows", "cells", "PASS", "FIXED", "N/A"):
        _non_negative(_field(report, key, "scan"), f"scan.{key}")
    _texts(_field(report, "errors", "scan"), "scan.errors")
    _texts(_field(report, "tests", "scan"), "scan.tests")
    return report


def _collection_record(value: object) -> Mapping[str, object]:
    report = _mapping(value, "collection")
    if set(report) != set(CELL_COLLECTION_FIELDS):
        raise ValueError("collection: wrong fields")
    _non_negative(_field(report, "collected", "collection"), "collection.collected")
    _texts(_field(report, "errors", "collection"), "collection.errors")
    return report


def render_cell_scan(head: object, scan: object, collection: object) -> str:
    """The text printed by the source, with a final newline.

    ``head`` is the scanned revision, ``scan`` the report of ``scan_cells``
    and ``collection`` the report of ``collection_report``; both are validated
    as closed records.
    """
    title = _string(head, "head")
    table = _cell_scan_record(scan)
    run = _collection_record(collection)
    errors = _texts(table["errors"], "scan.errors") + _texts(run["errors"], "collection.errors")
    lines = [
        f"head {title}",
        f"rows {table['rows']}",
        f"cells {table['cells']}",
        f"PASS {table['PASS']}",
        f"FIXED {table['FIXED']}",
        f"N/A {table['N/A']}",
        f"errors {len(errors)}",
        f"tests_cited {len(_texts(table['tests'], 'scan.tests'))}",
        f"collected {run['collected']}",
    ]
    lines.extend(f"ERROR {error}" for error in errors)
    return "\n".join(lines) + "\n"


def cell_scan_exit_code(scan: object, collection: object) -> int:
    """The exit status of the source: 1 if the scan or the collection errored."""
    table = _cell_scan_record(scan)
    run = _collection_record(collection)
    errors = len(_texts(table["errors"], "scan.errors")) + len(
        _texts(run["errors"], "collection.errors")
    )
    return 1 if errors else 0
