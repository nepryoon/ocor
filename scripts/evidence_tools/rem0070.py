"""Pure projection of the combined scans of OCOR-DEV-REM-0070.

Ported from row 300 of the OCOR-DEV-REM-0075 inventory,
``rem-0070/prereview-20261212/scan.py``, SHA-256
``a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f``. The source
has three modes, chosen by its first argument: ``cells`` checks the self-check
table of the unit record, ``roles`` compares facts the record repeats in more
than one place and asks Git whether the recorded commits are ancestors of the
scanned reference, and ``digests`` compares the declared path inventory with
two revisions of the validated script and checks a fixed interval of changed
paths. Only the transformations are transferred: the caller supplies already
acquired data, and each function returns the report the source prints, with its
errors and counts. This module reads no file, runs no process, takes no Git and
does not reproduce the exit code.
"""

from __future__ import annotations

from typing import Any

import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Callable, Mapping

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

SCAN_RECORD = "reports/assurance/OCOR-DEV-REM-0070-RCCAD/OCOR-DEV-REM-0070.json"
SCAN_EXTERNAL_CHECKS = frozenset(
    {"strict_decoding", "types_before_conversion", "finite_numbers"}
)
SCAN_CELL_STATUSES = frozenset({"PASS", "FIXED", "N/A"})
SCAN_TEST_ID = re.compile(r"[^:]+\.py::(?:[^:]+::)?test_\w+")
SCAN_ROLES_COMPARED = 9


def _scan_mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    for key in value:
        if type(key) is not str:
            raise ValueError(f"{field} has a non-string key")
    return value


def _scan_sequence(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    return value


def _scan_string(value: object, field: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{field} is not a non-empty string")
    return value


def _scan_text(value: object, field: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field} is not text")
    return value


def _scan_integer(value: object, field: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{field} is not an integer")
    return value


def _scan_field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field} has no {key}")
    return value[key]


def _scan_strings(value: object, field: str) -> list[str]:
    return [
        _scan_string(item, f"{field}[]") for item in _scan_sequence(value, field)
    ]


def _scan_bytes(value: object, field: str) -> bytes:
    if not isinstance(value, bytes):
        raise ValueError(f"{field} is not bytes")
    return value


def _scan_decode(value: object, field: str) -> str:
    raw = _scan_bytes(value, field)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{field} is not valid UTF-8") from error


def scan_cells(
    rows: object,
    file_exists: Callable[[str], bool],
    collection_stdout: object,
) -> ScanRow:
    """Check the self-check table of the REM-0070 record and its cited tests.

    Ported from row 300 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0070/prereview-20261212/scan.py``, SHA-256
    ``a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f``,
    the ``cells`` mode. The source reads the unit record and runs
    ``pytest --collect-only`` on the cited tests. Only the transformation is
    transferred: the caller supplies the decoded rows, a predicate for the
    existence of a path and the raw collection output, and receives the report
    the source prints, with its counts and errors.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module. A row or a cell that the source asserts is reported as an error
    instead of stopping the scan.
    """
    if not callable(file_exists):
        raise ValueError("file_exists is not callable")
    table = [
        _scan_mapping(item, "rows[]") for item in _scan_sequence(rows, "rows")
    ]
    stdout = _scan_bytes(collection_stdout, "collection_stdout")
    collected = {
        line.split("[", 1)[0]
        for line in _scan_decode(stdout, "collection_stdout").splitlines()
        if "::test_" in line
    }
    errors: list[str] = []
    counts: Counter[str] = Counter()
    tests: set[str] = set()
    for index, row in enumerate(table):
        label = f"row {index} {row.get('function')}"
        for key in ("file", "function", "paths", "tests"):
            if not row.get(key):
                errors.append(f"{label}: missing {key}")
        file = row.get("file")
        if isinstance(file, str) and file:
            if not file_exists(file):
                errors.append(f"{label}: file does not exist: {file}")
        elif file:
            errors.append(f"{label}: file is not text")
        paths = row.get("paths")
        if isinstance(paths, list):
            if not all(type(item) is str and item for item in paths):
                errors.append(f"{label}: paths has an empty or non-text entry")
        elif paths:
            errors.append(f"{label}: paths is not a list")
        declared = row.get("tests")
        if isinstance(declared, list):
            for test in declared:
                if type(test) is not str or not SCAN_TEST_ID.fullmatch(test):
                    errors.append(f"{label}: test id is not path::class::test: {test}")
                else:
                    tests.add(test)
        elif declared:
            errors.append(f"{label}: tests is not a list")
        external = row.get("external_read")
        if type(external) is not bool:
            raise ValueError(f"{label}: external_read is not a boolean")
        checks = _scan_mapping(row.get("checks"), f"{label}: checks")
        for name, cell in checks.items():
            text = _scan_text(cell, f"{label}: checks[{name}]")
            status, dot, description = text.partition(". ")
            if status not in SCAN_CELL_STATUSES or not dot:
                errors.append(f"{label}: invalid cell {name}: {text!r}")
                continue
            if len(description.split()) < 5:
                errors.append(f"{label}: cell {name} has no sentence")
            if external and name in SCAN_EXTERNAL_CHECKS and status == "N/A":
                errors.append(f"{label}: external check {name} is N/A")
            if status == "FIXED" and "class" not in description:
                errors.append(f"{label}: FIXED cell {name} names no class")
            counts[status] += 1
    if tests != collected:
        errors.append(
            f"collection differs: missing {sorted(tests - collected)}, "
            f"unexpected {sorted(collected - tests)}"
        )
    return {
        "status": "PASS" if not errors else "FAIL",
        "rows": len(table),
        "cells": sum(counts.values()),
        "cell_counts": dict(sorted(counts.items())),
        "test_ids": len(tests),
        "collection_sha256": hashlib.sha256(stdout).hexdigest(),
        "errors": errors,
    }


def scan_roles(record: object, git_facts: object) -> ScanRow:
    """Compare the facts the REM-0070 record repeats in more than one place.

    Ported from row 300 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0070/prereview-20261212/scan.py``, SHA-256
    ``a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f``,
    the ``roles`` mode. The source reads the unit record and asks Git whether
    the recorded commit is an ancestor of the scanned reference and whether a
    fixed interval of paths is empty. Only the comparison is transferred: the
    caller supplies the decoded record and the Git facts it has already
    acquired, ``is_ancestor`` and ``diff``, and receives the errors, the number
    of compared fields and the status. It does not run Git, does not print and
    does not reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scan_mapping(record, "record")
    facts = _scan_mapping(git_facts, "git_facts")
    is_ancestor = _scan_field(facts, "is_ancestor", "git_facts")
    if type(is_ancestor) is not bool:
        raise ValueError("git_facts.is_ancestor is not a boolean")
    diff = _scan_strings(_scan_field(facts, "diff", "git_facts"), "git_facts.diff")
    checkpoint = _scan_mapping(
        _scan_field(document, "qualification_checkpoint", "record"),
        "qualification_checkpoint",
    )
    participants = [
        _scan_mapping(item, "implementers[]")
        for item in _scan_sequence(
            _scan_field(document, "implementers", "record"), "implementers"
        )
    ]
    errors: list[str] = []
    compared = 0

    def same(name: str, left: object, right: object) -> None:
        nonlocal compared
        compared += 1
        if left != right:
            errors.append(f"{name}: {left!r} != {right!r}")

    same("implementers", len(participants), 1)
    if len(participants) == 1:
        participant = participants[0]
        same("implementer provider", participant.get("provider"), "OpenAI")
        compared += 1
        for field in ("process", "model", "effort"):
            value = participant.get(field)
            if not (type(value) is str and value):
                errors.append(f"implementer {field}: missing or not text")
    same("review_status", document.get("review_status"), "NOT_EXECUTED")
    verification = _scan_mapping(
        _scan_field(document, "independent_verification", "record"),
        "independent_verification",
    )
    same(
        "independent_verification.status",
        verification.get("status"),
        "NOT_EXECUTED",
    )
    same("full_campaign_status", document.get("full_campaign_status"), "NOT_EXECUTED")
    gate = _scan_mapping(
        _scan_field(checkpoint, "recorded_gate", "qualification_checkpoint"),
        "recorded_gate",
    )
    task_suite = _scan_mapping(
        _scan_field(checkpoint, "recorded_task_suite", "qualification_checkpoint"),
        "recorded_task_suite",
    )
    recorded_head = _scan_string(
        gate.get("execution_commit"), "recorded_gate.execution_commit"
    )
    same(
        "recorded head",
        recorded_head,
        _scan_string(
            task_suite.get("execution_commit"), "recorded_task_suite.execution_commit"
        ),
    )
    same("ancestry", is_ancestor, True)
    same("diff", diff, [])
    providers = [
        _scan_string(item.get("provider"), "implementers[].provider")
        for item in participants
    ]
    return {
        "status": "PASS" if not errors else "FAIL",
        "compared": compared,
        "implementer_providers": providers,
        "recorded_gate_and_task_suite_commit": recorded_head,
        "errors": errors,
    }


def scan_digests(
    record: object,
    changed: object,
    blobs: object,
    old_files: object,
) -> ScanRow:
    """Check the declared inputs and the archived raw files of REM-0070.

    Ported from row 300 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0070/prereview-20261212/scan.py``, SHA-256
    ``a23565c8f38644127ba61c6685edb0fad2638ae96082b4fd7a42b8c70fbe1f2f``,
    the ``digests`` mode. The source lists the changed paths with Git, checks
    the pins of the record against ``git show``, and rechecks the archived raw
    files by SHA-256. Only the transformation is transferred: the caller
    supplies the decoded record, the changed paths, the blobs by
    ``<commit>:<path>`` and the archived files by their path relative to the
    archive directory, and receives the report the source prints, with its
    counts and errors.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    document = _scan_mapping(record, "record")
    commit = _scan_string(_scan_field(document, "commit", "record"), "record.commit")
    changed_paths = _scan_strings(changed, "changed")
    blob_map = _scan_mapping(blobs, "blobs")
    archive = _scan_mapping(old_files, "old_files")
    errors: list[str] = []
    forbidden = [
        path
        for path in changed_paths
        if path.startswith(("inputs/", "reports/evidence/"))
    ]
    if forbidden:
        errors.append(f"forbidden changed paths: {forbidden}")
    records = [
        path
        for path in changed_paths
        if path.startswith("reports/assurance/") and path.endswith(".json")
    ]
    if records != [SCAN_RECORD]:
        errors.append(f"assurance records: {records} != [{SCAN_RECORD}]")
    pins = _scan_mapping(document.get("inputs", {}), "record.inputs")
    checked = 0
    for path, digest in pins.items():
        expected = _scan_text(digest, f"record.inputs[{path}]")
        key = f"{commit}:{path}"
        if key not in blob_map:
            raise ValueError(f"blobs has no {key}")
        actual = hashlib.sha256(_scan_bytes(blob_map[key], f"blobs[{key}]")).hexdigest()
        if actual != expected:
            errors.append(f"input {path}: {actual} != {expected}")
    checkpoint = _scan_mapping(
        _scan_field(document, "qualification_checkpoint", "record"),
        "qualification_checkpoint",
    )
    task_suite = _scan_mapping(
        _scan_field(checkpoint, "recorded_task_suite", "qualification_checkpoint"),
        "recorded_task_suite",
    )
    gate = _scan_mapping(
        _scan_field(checkpoint, "recorded_gate", "qualification_checkpoint"),
        "recorded_gate",
    )
    gate_commit = _scan_string(gate.get("execution_commit"), "recorded_gate.execution_commit")
    gate_path = f"pre-gate-{gate_commit}/gates.json"
    receipt_ok = False
    for path, expected in (
        ("task-final.log", _scan_string(task_suite.get("raw_sha256"), "raw_sha256")),
        (gate_path, _scan_string(gate.get("receipt_sha256"), "receipt_sha256")),
    ):
        if path not in archive:
            raise ValueError(f"old_files has no {path}")
        actual = hashlib.sha256(_scan_bytes(archive[path], f"old_files[{path}]")).hexdigest()
        checked += 1
        if actual != expected:
            errors.append(f"archived {path}: {actual} != {expected}")
        elif path == gate_path:
            receipt_ok = True
    if receipt_ok:
        try:
            receipt = _loads(_scan_decode(archive[gate_path], gate_path))
        except json.JSONDecodeError as error:
            raise ValueError(f"{gate_path} is not valid JSON") from error
        receipt_document = _scan_mapping(receipt, gate_path)
        steps = [
            _scan_mapping(step, f"{gate_path}.steps[]")
            for step in _scan_sequence(
                _scan_field(receipt_document, "steps", gate_path), f"{gate_path}.steps"
            )
        ]
        for step in steps:
            status = _scan_string(step.get("status"), "step.status")
            if status != "PASS":
                continue
            log = _scan_string(step.get("log"), "step.log")
            expected = _scan_string(step.get("log_sha256"), "step.log_sha256")
            path = f"pre-gate-{gate_commit}/{log}"
            if path not in archive:
                raise ValueError(f"old_files has no {path}")
            actual = hashlib.sha256(
                _scan_bytes(archive[path], f"old_files[{path}]")
            ).hexdigest()
            checked += 1
            if actual != expected:
                errors.append(f"archived {path}: {actual} != {expected}")
    return {
        "status": "PASS" if not errors else "FAIL",
        "records": records,
        "record_inputs": len(pins),
        "raw_files_checked": checked,
        "errors": errors,
    }
