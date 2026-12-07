#!/usr/bin/env python3
"""Fail-closed gate: one current evidence head per completed task.

The reference selector in ``reports/tests/test_validate_current_evidence_head.py``
is the oracle. This script is the subject. It does not import that module.
``scripts/validate_evidence_input_drift.py`` stays byte-identical; CI runs both.

Stdout is one strict UTF-8 JSON object. Exit 0 only when status is PASS and
findings are empty. A presented input is never skipped.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import importlib.util
import json
import math
import os
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

EXCLUDED_PARTS = {"blockers", "local-gates"}
# The one authorized long historical key. A long-form alias counts only when the
# whole key equals this string. The seal commit and the GO id are part of it.
_AUTHORIZED_LONG_FORM = (
    "reports/evidence/G4/OCOR-DEV-0049.json@sha256:"
    "c2355d6d25714fb21b03f473c330d997e3ba4749bfc123ae490c4938c6c2683f "
    "(sigillato in df444af855e884d7783612b302e008b90105fe13, "
    "GO OCOR-DEV-0049-b14e4bf; nessun record_id)"
)
RECON_DIR = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation"
JSON_DEPTH_LIMIT = 11
# Seconds one Git command may take. A Git that does not answer gives no bytes.
GIT_TIMEOUT_SECONDS = 120
CODES = (
    "AMBIGUOUS_IDENTITY",
    "CYCLE",
    "MANIFEST_FIELD",
    "MANIFEST_MISSING",
    "MANIFEST_UNLISTED",
    "MULTIPLE_HEADS",
    "NOT_CURRENT_HEAD",
    "OUTSIDE_EVIDENCE",
    "RECONCILIATION_ABSENT",
    "RECONCILIATION_UNLISTED",
    "SELF_SUPERSEDES",
    "SUPERSEDES_UNRESOLVED",
    "TWO_SUCCESSORS",
    "UNREADABLE_JSON",
)


@dataclass(frozen=True)
class Rec:
    """One evidence JSON file, readable or not."""

    path: str
    task_id: str
    record_id: str | None
    supersedes: str | None
    commit: str | None
    raw: bytes
    unreadable: bool


@dataclass(frozen=True)
class Recon:
    """One reconciliation file. A non-empty task_id makes it unusable."""

    task_id: str
    remaining_head: str
    supersedes: tuple[str, ...]
    reconciles: tuple[tuple[str, str], ...]
    selected_path: str
    embedded_task_id: str | None
    unreadable: bool
    under_evidence: bool
    missing: bool
    # A pair of ``reconciles`` with an empty key or an empty value. Such a
    # pair maps nothing and stays out of ``reconciles``. It is not dropped.
    empty_pair: bool = False


@dataclass(frozen=True)
class ManifestEntry:
    path: object
    task_id: object


@dataclass(frozen=True)
class Manifest:
    relative_path: str
    entries: tuple[ManifestEntry, ...]
    unreadable: bool


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lone(value: str) -> bool:
    return any(0xD800 <= ord(char) <= 0xDFFF for char in value)


def _public_task(value: str | None, fallback: str) -> str:
    """A task id strict UTF-8 JSON can carry. A lone surrogate is not a task id."""
    if isinstance(value, str) and value and not _lone(value):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            value = ""
        else:
            return value
    if fallback and not _lone(fallback):
        try:
            fallback.encode("utf-8")
        except UnicodeEncodeError:
            return "UNSCOPED"
        return fallback
    return "UNSCOPED"


def _finding_task(record_task: str, fallback: str) -> str:
    """Use the directory task when the record itself only says ``UNSCOPED``."""
    if (not record_task or record_task == "UNSCOPED") and fallback and fallback != "UNSCOPED":
        return fallback
    return record_task or fallback or "UNSCOPED"


def _json_ready(value: object) -> object:
    """Drop lone surrogates so stdout stays one strict UTF-8 JSON object."""
    if isinstance(value, str):
        if not _lone(value):
            return value
        cleaned = "".join(char for char in value if not _lone(char))
        return cleaned or "UNSCOPED"
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    if isinstance(value, dict):
        ready: dict[object, object] = {}
        for key, item in value.items():
            ready[_json_ready(key) if isinstance(key, str) else key] = _json_ready(item)
        return ready
    return value


def _refuse_constant(value: str) -> Any:
    raise ValueError(value)


def _finite_float(text: str) -> float:
    """One JSON number with a fraction or an exponent. The decoded value is finite.

    ``parse_constant`` only sees the literals ``NaN`` and ``Infinity``. A number
    such as ``1e9999`` is valid JSON text and decodes to an infinite float.
    """
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value


def _lone_tree(value: object) -> bool:
    """Walk a decoded JSON value on an explicit stack. Depth 11 never recurses."""
    stack: list[object] = [value]
    while stack:
        current = stack.pop()
        if isinstance(current, str):
            if _lone(current):
                return True
            continue
        if isinstance(current, dict):
            stack.extend(current.keys())
            stack.extend(current.values())
            continue
        if isinstance(current, list):
            stack.extend(current)
    return False


def _json_container_depth(raw: bytes) -> int:
    """Container nesting of one JSON text. Strings do not count. No call recursion."""
    text = raw.decode("utf-8")
    maximum = 0
    depth = 0
    in_string = False
    escape = False
    for char in text:
        if in_string:
            if escape:
                escape = False
                continue
            if char == "\\":
                escape = True
                continue
            if char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if char in "{[":
            depth += 1
            if depth > maximum:
                maximum = depth
            if maximum > JSON_DEPTH_LIMIT:
                return maximum
            continue
        if char in "}]" and depth:
            depth -= 1
    return maximum


def _loads(raw: bytes) -> object:
    """RFC 8259 document. NaN, Infinity, a number that decodes to a non-finite float,
    a lone surrogate, or depth above 11 raise ValueError.

    The depth walk uses an explicit index. ``json.loads`` runs only at or below the limit,
    so a document of several hundred containers cannot raise ``RecursionError``.
    """
    if _json_container_depth(raw) > JSON_DEPTH_LIMIT:
        raise ValueError("json depth")
    try:
        data = json.loads(
            raw.decode("utf-8"),
            parse_constant=_refuse_constant,
            parse_float=_finite_float,
        )
    except RecursionError as exc:
        raise ValueError("json depth") from exc
    if _lone_tree(data):
        raise ValueError("lone surrogate")
    return data


def _json_hex4(text: str, index: int) -> int | None:
    """Exactly four JSON hex digits, or None. ``+041`` and ``1_ab`` are not hex."""
    if index < 0 or index + 4 > len(text):
        return None
    digits = text[index : index + 4]
    for char in digits:
        if char not in "0123456789abcdefABCDEF":
            return None
    return int(digits, 16)


def _json_string_at(text: str, index: int) -> tuple[str | None, int]:
    """Decode one JSON string. ``index`` points at the opening quote.

    A high surrogate immediately followed by a low surrogate is one code point.
    A lone surrogate stays a lone surrogate. ``int(..., 16)`` is not used on the
    raw four characters, so a sign or an underscore is not a hex digit.
    """
    if index >= len(text) or text[index] != '"':
        return None, index
    index += 1
    chars: list[str] = []
    escapes = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
    while index < len(text):
        char = text[index]
        if char == '"':
            return "".join(chars), index + 1
        if char == "\\":
            if index + 1 >= len(text):
                return None, index
            escaped = text[index + 1]
            if escaped in escapes:
                chars.append(escapes[escaped])
                index += 2
                continue
            if escaped == "u":
                unit = _json_hex4(text, index + 2)
                if unit is None:
                    return None, index
                index += 6
                if (
                    0xD800 <= unit <= 0xDBFF
                    and index + 1 < len(text)
                    and text[index] == "\\"
                    and text[index + 1] == "u"
                ):
                    low = _json_hex4(text, index + 2)
                    if low is not None and 0xDC00 <= low <= 0xDFFF:
                        unit = 0x10000 + ((unit - 0xD800) << 10) + (low - 0xDC00)
                        index += 6
                chars.append(chr(unit))
                continue
            return None, index
        if ord(char) < 0x20:
            return None, index
        chars.append(char)
        index += 1
    return None, index


def _skip_json_value(text: str, index: int) -> int:
    """Advance past one JSON value. Nested containers use an explicit depth, not the call stack."""
    length = len(text)
    while index < length and text[index] in " \t\r\n":
        index += 1
    if index >= length:
        return index
    if text[index] == '"':
        _value, index = _json_string_at(text, index)
        return index
    if text[index] not in "{[":
        while index < length and text[index] not in ",}] \t\r\n":
            index += 1
        return index
    depth = 1
    index += 1
    in_string = False
    escape = False
    while index < length and depth:
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
        elif char in "}]":
            depth -= 1
        index += 1
    return index


def _top_level_task_id(raw: bytes) -> str | None:
    """Top-level ``task_id`` string, or None. Does not accept the document.

    A document past the depth limit is still unreadable, but the rejection keeps
    the task named at the root. Nested ``task_id`` strings are not read.
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        return None
    length = len(text)
    index = 0
    while index < length and text[index] in " \t\r\n":
        index += 1
    if index >= length or text[index] != "{":
        return None
    index += 1
    found: str | None = None
    while index < length:
        while index < length and text[index] in " \t\r\n":
            index += 1
        if index >= length or text[index] == "}":
            break
        if text[index] == ",":
            index += 1
            continue
        if text[index] != '"':
            break
        key, index = _json_string_at(text, index)
        if key is None:
            break
        while index < length and text[index] in " \t\r\n":
            index += 1
        if index >= length or text[index] != ":":
            break
        index += 1
        while index < length and text[index] in " \t\r\n":
            index += 1
        if key == "task_id" and index < length and text[index] == '"':
            value, index = _json_string_at(text, index)
            # A lone surrogate cannot be emitted as UTF-8. Drop it and keep the fallback task.
            if value and _lone(value):
                return None
            if value:
                found = value
            continue
        index = _skip_json_value(text, index)
    return found


def _unreadable_record(relative: str, raw: bytes, fallback_task: str) -> Rec:
    return Rec(relative, fallback_task, None, None, None, raw, True)


def _presented_unreadable(body: bytes | None) -> bool:
    """True when a presented body is not a JSON document this gate can load."""
    if not isinstance(body, bytes):
        return True
    try:
        _loads(body)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return True
    return False


def _presented_record_id(body: bytes | None) -> str | None:
    """The record_id of one readable record body. Anything else names no identity."""
    if _presented_unreadable(body) or not isinstance(body, bytes):
        return None
    try:
        parsed = _loads(body)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(parsed, dict):
        return None
    identity = parsed.get("record_id")
    if isinstance(identity, str) and identity:
        return identity
    return None


def _presented_mapping(body: bytes | None) -> dict[str, Any] | None:
    """One readable JSON object, or none. A manifest is not read here."""
    if not isinstance(body, bytes) or _presented_unreadable(body):
        return None
    try:
        parsed = _loads(body)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if isinstance(parsed, dict):
        return parsed
    return None


def _presented_task_id(body: bytes | None) -> str | None:
    """``task_id`` of one readable record body. Anything else names no task."""
    parsed = _presented_mapping(body)
    if parsed is None:
        return None
    task_id = parsed.get("task_id")
    if isinstance(task_id, str) and task_id:
        return task_id
    return None


def _recon_task(task_id: str) -> bool:
    """``OCOR-DEV-NNNN``: the only task ids that name a reconciliation file.

    Four ASCII digits. Any other task id has no reconciliation file, whatever
    file ``<task_id>.json`` would spell in the reconciliation directory.
    """
    return (
        len(task_id) == len("OCOR-DEV-0000")
        and task_id.startswith("OCOR-DEV-")
        and all(char in "0123456789" for char in task_id[len("OCOR-DEV-") :])
    )


def _recon_path_task(path: str) -> str | None:
    """The task whose reconciliation file ``path`` is, or None."""
    normalised = _posix_norm(path)
    if _path_parent(normalised) != RECON_DIR:
        return None
    name = PurePosixPath(normalised).name
    if not name.endswith(".json"):
        return None
    stem = name[: -len(".json")]
    return stem if _recon_task(stem) else None


def _tasks_of_body(kind: str, path: str, body: bytes | None) -> set[str]:
    """Tasks named by one presented node. A reconciliation also contributes its file stem."""
    found: set[str] = set()
    if kind == "reconciliation":
        owner = _recon_path_task(path)
        if owner is not None:
            found.add(owner)
    if not isinstance(body, bytes):
        return found
    try:
        parsed = _loads(body)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        if kind != "manifest":
            named = _top_level_task_id(body)
            if named:
                found.add(named)
        return found
    if not isinstance(parsed, dict):
        return found
    if kind == "manifest":
        artifacts = parsed.get("artifacts")
        if isinstance(artifacts, list):
            for item in artifacts:
                if not isinstance(item, dict):
                    continue
                task_id = item.get("task_id")
                if isinstance(task_id, str) and task_id:
                    found.add(task_id)
        return found
    task_id = parsed.get("task_id")
    if isinstance(task_id, str) and task_id:
        found.add(task_id)
    return found


def _bad_recon(task_id: str, under_evidence: bool) -> Recon:
    return Recon(task_id, "", (), (), "", None, True, under_evidence, False)


def _finding(task_id: str, code: str, entry: str) -> dict[str, str]:
    if code not in CODES:
        raise ValueError(code)
    return {"code": code, "entry": entry, "task_id": task_id}


def _historical(value: str, records: Sequence[Rec]) -> bool:
    if any(value == record.path for record in records):
        return True
    if "@sha256:" in value:
        return True
    return len(value) == 40 and all(char in "0123456789abcdef" for char in value)


def _referenced(value: str, record: Rec) -> bool:
    """True when a historical supersedes string names this listed record."""
    if value == record.path:
        return True
    if value == f"{record.path}@sha256:{_sha256(record.raw)}":
        return True
    return record.commit is not None and value == record.commit


def _historical_keys(record: Rec) -> list[str]:
    keys = [record.path, f"{record.path}@sha256:{_sha256(record.raw)}"]
    if record.commit is not None:
        keys.append(record.commit)
    return keys


def _long_form(key: str) -> str | None:
    """Prefix ``path@sha256:digest`` plus the trailing space, or None.

    The long form identifies the reference record only when ``key`` equals
    ``_AUTHORIZED_LONG_FORM`` for its whole length. An altered seal commit or an
    altered GO id is not that key. The short digest key has no trailing space.
    """
    if key != _AUTHORIZED_LONG_FORM:
        return None
    head, space, _tail = key.partition(" ")
    if not space:
        return None
    return f"{head} "


def _long_owners(key: str, readable: Sequence[Rec]) -> list[Rec]:
    """Records without ``record_id`` whose own digest key is the long form's prefix."""
    prefix = _long_form(key)
    if prefix is None:
        return []
    owners: list[Rec] = []
    for record in readable:
        if isinstance(record.record_id, str) and record.record_id:
            continue
        if f"{record.path}@sha256:{_sha256(record.raw)} " == prefix:
            owners.append(record)
    return owners


def _ambiguous_keys(readable: Sequence[Rec], reconciles: Mapping[str, str]) -> set[str]:
    """Historical keys that more than one record without ``record_id`` receives.

    The execution commit is a key only when reconciliation names it. A shared commit is
    not an identity: the key is ambiguous and neither record takes it. A long historical
    key is ambiguous when it names more than one such record.
    """
    receivers: dict[str, set[str]] = {}
    for record in readable:
        if isinstance(record.record_id, str) and record.record_id:
            continue
        for key in _historical_keys(record):
            mapped = reconciles.get(key)
            if isinstance(mapped, str) and mapped:
                receivers.setdefault(key, set()).add(record.path)
    for key, mapped in reconciles.items():
        if not isinstance(mapped, str) or not mapped or _long_form(key) is None:
            continue
        for record in _long_owners(key, readable):
            receivers.setdefault(key, set()).add(record.path)
    return {key for key, paths in receivers.items() if len(paths) > 1}


def _canonical(
    record: Rec,
    reconciles: Mapping[str, str],
    ambiguous: set[str] | None = None,
    readable: Sequence[Rec] = (),
) -> str | None:
    if isinstance(record.record_id, str) and record.record_id:
        return record.record_id
    blocked = ambiguous or set()
    for key in _historical_keys(record):
        if key in blocked:
            continue
        mapped = reconciles.get(key)
        if isinstance(mapped, str) and mapped:
            return mapped
    for key, mapped in reconciles.items():
        if key in blocked or not isinstance(mapped, str) or not mapped:
            continue
        owners = _long_owners(key, readable)
        if len(owners) == 1 and owners[0].path == record.path:
            return mapped
    return None


def _skip_excluded(relative: str) -> bool:
    """Excluded parts stay out of the decision, except a ``*.reconciliation.json`` record.

    ``blockers`` and ``local-gates`` still drop every other name. The suffix is an
    evidence record wherever it sits under ``reports/evidence``.
    """
    if relative.endswith(".reconciliation.json"):
        return False
    return bool(EXCLUDED_PARTS & set(Path(relative).parts))


def _is_evidence_path(relative: str) -> bool:
    """True only for a descendant of the ``reports/evidence`` directory, by components."""
    parts = PurePosixPath(_posix_norm(relative)).parts
    return len(parts) >= 3 and parts[0] == "reports" and parts[1] == "evidence"


def _e2_collision_admitted(path: str) -> bool:
    """E2 receives a collision from an evidence record or the exact reconciliation directory.

    A path outside both is not an input, even when the file stem names a task.
    """
    normalised = _posix_norm(path)
    if _is_evidence_path(normalised):
        return True
    return _path_parent(normalised) == RECON_DIR


def _posix_norm(path: str) -> str:
    """Lexical repository path. ``.``, ``..`` and repeated separators collapse.

    The filesystem is not consulted. An absolute path stays absolute.
    A literal backslash is one POSIX name character and is not a separator.
    ``./`` and ``//`` stay the same path.
    """
    text = path
    absolute = text.startswith("/")
    parts: list[str] = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not absolute:
                parts.append("..")
            continue
        parts.append(part)
    joined = "/".join(parts)
    if absolute:
        return "/" + joined
    return joined


def _same_path(left: str, right: str) -> bool:
    return _posix_norm(left) == _posix_norm(right)


def _path_parent(path: str) -> str:
    parent = PurePosixPath(_posix_norm(path)).parent.as_posix()
    if parent == ".":
        return ""
    return parent


def _below(path: str, prefix: str) -> bool:
    """Path equality or a real child. ``reports/evidence-archive`` is not under ``reports/evidence``."""
    return path == prefix or path.startswith(prefix + "/")


def _cyclic(edges: Mapping[str, set[str]]) -> bool:
    """True when a supersedes arc returns to an identity already on the path.

    The search uses an explicit stack. A chain longer than the interpreter
    limit does not raise RecursionError. A neighbour on the stack is a cycle.
    Starts are the keys of ``edges``.
    """
    white = 0
    gray = 1
    black = 2
    color: dict[str, int] = {}
    for start in list(edges):
        if color.get(start, white) != white:
            continue
        pending: list[tuple[str, Iterator[str]]] = [(start, iter(edges.get(start, ())))]
        color[start] = gray
        while pending:
            node, children = pending[-1]
            try:
                target = next(children)
            except StopIteration:
                color[node] = black
                pending.pop()
                continue
            state = color.get(target, white)
            if state == gray:
                return True
            if state == white:
                color[target] = gray
                pending.append((target, iter(edges.get(target, ()))))
    return False


def check_outside_evidence(
    relative: str,
    raw: bytes | None,
    entry: str,
    fallback_task: str,
) -> list[dict[str, str]]:
# CHECK OUTSIDE_EVIDENCE
    if _is_evidence_path(relative):
        return []
    task_id = relative if relative and not _lone(relative) else ""
    try:
        if task_id:
            task_id.encode("utf-8")
    except UnicodeEncodeError:
        task_id = ""
    if raw:
        try:
            data = _loads(raw)
        except (UnicodeError, json.JSONDecodeError, ValueError, RecursionError):
            data = None
        if isinstance(data, dict):
            carried = data.get("task_id")
            if isinstance(carried, str) and carried and not _lone(carried):
                try:
                    carried.encode("utf-8")
                except UnicodeEncodeError:
                    carried = ""
                if carried:
                    task_id = carried
    if not task_id:
        task_id = _public_task(fallback_task, "UNSCOPED")
    return [_finding(task_id, "OUTSIDE_EVIDENCE", entry)]
# END CHECK OUTSIDE_EVIDENCE


def check_ambiguous_identity(
    readable: Sequence[Rec],
    reconciles: Mapping[str, str],
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
# CHECK AMBIGUOUS_IDENTITY
    # A repeated explicit record_id is ambiguous before any successor retires the pair.
    seen_record_ids: dict[str, str] = {}
    for record in readable:
        record_id = record.record_id
        if not isinstance(record_id, str) or not record_id:
            continue
        prior = seen_record_ids.get(record_id)
        if prior is not None and prior != record.path:
            return [_finding(task_id, "AMBIGUOUS_IDENTITY", entry)]
        seen_record_ids[record_id] = record.path
    # Two listed records that receive one canonical identity are ambiguous whether
    # the identity is an explicit record_id or a value the reconciles map assigned.
    # Several alias keys of the same record stay one identity.
    ambiguous = _ambiguous_keys(readable, reconciles)
    seen_canonical: dict[str, str] = {}
    for record in readable:
        identity = _canonical(record, reconciles, ambiguous, readable)
        if not isinstance(identity, str) or not identity:
            continue
        prior_path = seen_canonical.get(identity)
        if prior_path is not None and prior_path != record.path:
            return [_finding(task_id, "AMBIGUOUS_IDENTITY", entry)]
        seen_canonical[identity] = record.path
    if not ambiguous:
        return []
    return [_finding(task_id, "AMBIGUOUS_IDENTITY", entry)]
# END CHECK AMBIGUOUS_IDENTITY


def check_unreadable_json(
    records: Sequence[Rec],
    task_id: str,
    entry: str,
    focus: str | None,
    manifests: Sequence[Manifest] = (),
) -> list[dict[str, str]]:
# CHECK UNREADABLE_JSON
    findings: list[dict[str, str]] = []
    if focus is not None:
        named = [record for record in records if record.path == focus]
        if not named or named[0].unreadable or _text_broken(named[0]):
            findings.append(_finding(task_id, "UNREADABLE_JSON", entry))
            return findings
    for record in records:
        if record.unreadable or _text_broken(record):
            findings.append(_finding(_finding_task(record.task_id, task_id), "UNREADABLE_JSON", entry))
    for manifest in manifests:
        if manifest.unreadable:
            findings.append(_finding(task_id, "UNREADABLE_JSON", entry))
        directory = _path_parent(manifest.relative_path)
        for record in records:
            if _path_parent(record.path) != directory:
                continue
            if record.unreadable or _text_broken(record):
                findings.append(_finding(_finding_task(record.task_id, task_id), "UNREADABLE_JSON", entry))
    return findings
# END CHECK UNREADABLE_JSON


def _text_broken(record: Rec) -> bool:
    if record.unreadable:
        return False
    # The blob name is not document text. A non-UTF-8 path stays a readable record.
    values = [record.task_id]
    for value in (record.record_id, record.supersedes, record.commit):
        if isinstance(value, str):
            values.append(value)
    return any(_lone(value) for value in values)


def check_self_supersedes(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    entry: str,
) -> list[dict[str, str]]:
# CHECK SELF_SUPERSEDES
    findings: list[dict[str, str]] = []
    listed = {value for value in identities.values() if value}
    for record in readable:
        raw = record.supersedes
        identity = identities.get(record.path)
        if not isinstance(raw, str) or identity is None or _lone(raw):
            continue
        if raw == identity:
            findings.append(_finding(record.task_id, "SELF_SUPERSEDES", entry))
            continue
        if raw in listed:
            continue
        mapped = reconciles.get(raw)
        if isinstance(mapped, str) and mapped in listed and mapped == identity:
            findings.append(_finding(record.task_id, "SELF_SUPERSEDES", entry))
    return findings
# END CHECK SELF_SUPERSEDES


def check_supersedes_unresolved(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    entry: str,
) -> list[dict[str, str]]:
# CHECK SUPERSEDES_UNRESOLVED
    findings: list[dict[str, str]] = []
    listed = {value for value in identities.values() if value}
    for record in readable:
        raw = record.supersedes
        if not isinstance(raw, str) or _lone(raw):
            continue
        identity = identities.get(record.path)
        if identity is not None and raw == identity:
            continue
        if raw in listed:
            continue
        mapped = reconciles.get(raw)
        mapped_listed = isinstance(mapped, str) and bool(mapped) and mapped in listed
        if _historical(raw, readable):
            if mapped_listed or not (isinstance(mapped, str) and mapped):
                continue
            findings.append(_finding(record.task_id, "SUPERSEDES_UNRESOLVED", entry))
            continue
        if mapped_listed:
            continue
        findings.append(_finding(record.task_id, "SUPERSEDES_UNRESOLVED", entry))
    return findings
# END CHECK SUPERSEDES_UNRESOLVED


def check_reconciliation_absent(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    other_findings: Sequence[Mapping[str, str]],
    entry: str,
    task_id: str,
    proof_unusable: bool = False,
) -> list[dict[str, str]]:
# CHECK RECONCILIATION_ABSENT
    findings: list[dict[str, str]] = []
    needs = any(identities.get(record.path) is None for record in readable)
    for record in readable:
        raw = record.supersedes
        if not isinstance(raw, str) or _lone(raw):
            continue
        identity = identities.get(record.path)
        if identity is not None and raw == identity:
            continue
        listed = {value for value in identities.values() if value}
        if raw in listed:
            continue
        if _historical(raw, readable) and not reconciles.get(raw):
            needs = True
    if needs:
        findings.append(_finding(task_id, "RECONCILIATION_ABSENT", entry))
    if recon is not None and (recon.unreadable or recon.under_evidence or bool(recon.embedded_task_id)):
        findings.append(_finding(task_id, "RECONCILIATION_ABSENT", entry))
    # A reconciliation that is present and gives no usable proof of the selection
    # is not a reconciliation the gate can apply. It is not ignored.
    if proof_unusable:
        findings.append(_finding(task_id, "RECONCILIATION_ABSENT", entry))
    retired, unresolved = _retired(readable, identities, resolved, reconciles, recon, recon_unusable)
    current = [
        record
        for record in readable
        if identities.get(record.path) and identities.get(record.path) not in retired and record.path not in unresolved
    ]
    blocked = list(other_findings) + findings
    if len(current) == 0 and not blocked:
        findings.append(_finding(task_id, "RECONCILIATION_ABSENT", entry))
    return findings
# END CHECK RECONCILIATION_ABSENT


def check_reconciliation_unlisted(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    recon: Recon | None,
    recon_unusable: bool,
    entry: str,
) -> list[dict[str, str]]:
# CHECK RECONCILIATION_UNLISTED
    findings: list[dict[str, str]] = []
    if recon is None or recon_unusable:
        return findings
    listed = {value for value in identities.values() if value}
    selected_ok = (
        recon.remaining_head in listed
        and recon.selected_path in identities
        and identities.get(recon.selected_path) == recon.remaining_head
    )
    bad_list = recon.remaining_head in recon.supersedes or any(item not in listed for item in recon.supersedes)
    # Every pair of ``reconciles`` designates a listed record: its value is the
    # canonical identity of one. A pair no arc walks is judged as the others.
    bad_map = recon.empty_pair or any(value not in listed for _key, value in recon.reconciles)
    if bad_list or bad_map or not selected_ok:
        task_id = readable[0].task_id if readable else recon.task_id
        findings.append(_finding(task_id, "RECONCILIATION_UNLISTED", entry))
    return findings
# END CHECK RECONCILIATION_UNLISTED


def check_cycle(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
# CHECK CYCLE
    findings: list[dict[str, str]] = []
    edges: dict[str, set[str]] = {}
    listed = {value for value in identities.values() if value}
    for record in readable:
        source = identities.get(record.path)
        target = resolved.get(record.path)
        if source and target and target != source and target in listed:
            edges.setdefault(source, set()).add(target)
    if _cyclic(edges):
        findings.append(_finding(task_id, "CYCLE", entry))
    return findings
# END CHECK CYCLE


def check_two_successors(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
# CHECK TWO_SUCCESSORS
    findings: list[dict[str, str]] = []
    retired, unresolved = _retired(readable, identities, resolved, reconciles, recon, recon_unusable)
    current = [
        record
        for record in readable
        if identities.get(record.path) and identities.get(record.path) not in retired and record.path not in unresolved
    ]
    groups: dict[str, list[Rec]] = {}
    for record in current:
        target = resolved.get(record.path)
        if target:
            groups.setdefault(target, []).append(record)
    if any(len(group) >= 2 for group in groups.values()):
        findings.append(_finding(task_id, "TWO_SUCCESSORS", entry))
    return findings
# END CHECK TWO_SUCCESSORS


def check_multiple_heads(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
# CHECK MULTIPLE_HEADS
    findings: list[dict[str, str]] = []
    retired, unresolved = _retired(readable, identities, resolved, reconciles, recon, recon_unusable)
    current = [
        record
        for record in readable
        if identities.get(record.path) and identities.get(record.path) not in retired and record.path not in unresolved
    ]
    groups: dict[str, list[Rec]] = {}
    for record in current:
        target = resolved.get(record.path)
        if target:
            groups.setdefault(target, []).append(record)
    fork_groups = [group for group in groups.values() if len(group) >= 2]
    fork = bool(fork_groups)
    fork_members = sum(len(group) for group in fork_groups)
    # One fork whose members are every current head stays TWO_SUCCESSORS only.
    # Two independent forks are also MULTIPLE_HEADS. An extra head outside the
    # single fork stays MULTIPLE_HEADS, as before.
    if len(current) >= 2 and (len(fork_groups) >= 2 or not (fork and len(current) == fork_members)):
        findings.append(_finding(task_id, "MULTIPLE_HEADS", entry))
    return findings
# END CHECK MULTIPLE_HEADS


def check_not_current_head(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    other_findings: Sequence[Mapping[str, str]],
    focus: str | None,
    entry: str,
) -> list[dict[str, str]]:
# CHECK NOT_CURRENT_HEAD
    findings: list[dict[str, str]] = []
    if focus is None or any(item.get("code") == "UNREADABLE_JSON" for item in other_findings):
        return findings
    if other_findings:
        return findings
    retired, unresolved = _retired(readable, identities, resolved, reconciles, recon, recon_unusable)
    current = [
        record
        for record in readable
        if identities.get(record.path) and identities.get(record.path) not in retired and record.path not in unresolved
    ]
    heads = {identities.get(record.path) for record in current if identities.get(record.path)}
    named = identities.get(focus)
    if named not in heads:
        task_id = next((record.task_id for record in readable if record.path == focus), "")
        if not task_id and readable:
            task_id = readable[0].task_id
        findings.append(_finding(task_id or "UNSCOPED", "NOT_CURRENT_HEAD", entry))
    return findings
# END CHECK NOT_CURRENT_HEAD


def check_manifest_field(manifests: Sequence[Manifest], entry: str, fallback_task: str) -> list[dict[str, str]]:
# CHECK MANIFEST_FIELD
    findings: list[dict[str, str]] = []
    for manifest in manifests:
        if manifest.unreadable:
            continue
        for item in manifest.entries:
            path_ok = isinstance(item.path, str) and bool(item.path)
            task_ok = isinstance(item.task_id, str) and bool(item.task_id)
            if not path_ok or not task_ok:
                task_id = item.task_id if isinstance(item.task_id, str) and item.task_id else fallback_task
                findings.append(_finding(task_id, "MANIFEST_FIELD", entry))
    return findings
# END CHECK MANIFEST_FIELD


def check_manifest_missing(manifests: Sequence[Manifest], present: set[str], entry: str) -> list[dict[str, str]]:
# CHECK MANIFEST_MISSING
    findings: list[dict[str, str]] = []
    present_norm = {_posix_norm(path) for path in present}
    for manifest in manifests:
        if manifest.unreadable:
            continue
        directory = _path_parent(manifest.relative_path)
        for item in manifest.entries:
            if not isinstance(item.path, str) or not item.path:
                continue
            if not isinstance(item.task_id, str) or not item.task_id:
                continue
            # The same lexical join as acquisition. ``//`` and ``/./`` are not a
            # second, absolute path.
            joined = f"{directory}/{item.path}" if directory else item.path
            member = _posix_norm(joined)
            # A manifest admits the files of its own directory. A listed path
            # that names a file of another directory is not a member of it.
            if member not in present_norm or _path_parent(member) != directory:
                findings.append(_finding(item.task_id, "MANIFEST_MISSING", entry))
    return findings
# END CHECK MANIFEST_MISSING


def check_manifest_unlisted(
    manifests: Sequence[Manifest],
    records: Sequence[Rec],
    entry: str,
    fallback_task: str,
    scan_uncovered: bool = False,
    seen: set[str] | None = None,
) -> list[dict[str, str]]:
# CHECK MANIFEST_UNLISTED
    findings: list[dict[str, str]] = []
    recorded = {_posix_norm(record.path) for record in records}
    for manifest in manifests:
        if manifest.unreadable:
            continue
        directory = _path_parent(manifest.relative_path)
        # Class 16 uses the same normalised member paths as acquisition.
        # ``./``, ``//`` and ``/./`` name the file they spell, not a second member.
        listed = _listed_member_paths(manifest)
        for record in records:
            # The requested manifest is that normalised path, whatever its name is.
            if _same_path(record.path, manifest.relative_path):
                continue
            # Class 16 is a property of the name. The body of an unlisted file
            # does not decide it: an unreadable body adds class 17, it does not
            # replace class 16.
            if _path_parent(record.path) != directory:
                continue
            if _posix_norm(record.path) not in listed:
                findings.append(
                    _finding(_finding_task(record.task_id, fallback_task), "MANIFEST_UNLISTED", entry)
                )
        # A JSON name the listing saw and nobody read is still class 16. The body stays closed.
        # A different ``.json`` name in the same directory, including ``MANIFEST.json`` when
        # that file is not the requested path, stays unlisted when the manifest does not name it.
        if seen is None:
            continue
        for path in seen:
            normalised = _posix_norm(path)
            if not normalised.endswith(".json") or _same_path(normalised, manifest.relative_path):
                continue
            if _skip_excluded(normalised):
                continue
            if _path_parent(normalised) != directory or normalised in recorded:
                continue
            if normalised not in listed:
                findings.append(_finding(fallback_task, "MANIFEST_UNLISTED", entry))
    if scan_uncovered:
        covered = {_path_parent(manifest.relative_path) for manifest in manifests}
        for record in records:
            if not record.path.startswith("reports/evidence/"):
                continue
            if _path_parent(record.path) not in covered:
                findings.append(
                    _finding(_finding_task(record.task_id, fallback_task), "MANIFEST_UNLISTED", entry)
                )
    return findings
# END CHECK MANIFEST_UNLISTED


def _resolve(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    reconciles: Mapping[str, str],
) -> dict[str, str | None]:
    listed = {value for value in identities.values() if value}
    resolved: dict[str, str | None] = {}
    for record in readable:
        raw = record.supersedes
        if raw is None or _lone(raw):
            resolved[record.path] = None
            continue
        identity = identities.get(record.path)
        if identity is not None and raw == identity:
            resolved[record.path] = raw
            continue
        if raw in listed:
            resolved[record.path] = raw
            continue
        mapped = reconciles.get(raw)
        mapped_listed = isinstance(mapped, str) and bool(mapped) and mapped in listed
        resolved[record.path] = mapped if mapped_listed else None
    return resolved


def _retired(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
) -> tuple[set[str], set[str]]:
    del reconciles
    listed = {value for value in identities.values() if value}
    unresolved: set[str] = set()
    # Recomputed by the caller for historical targets. Kept here so each check
    # that receives reconciles can pass the same pair without a second policy.
    retired: set[str] = set()
    for record in readable:
        source = identities.get(record.path)
        target = resolved.get(record.path)
        if source and target and target != source and target in listed:
            retired.add(target)
    if recon is not None and not recon_unusable:
        for item in recon.supersedes:
            if item in listed and item != recon.remaining_head:
                retired.add(item)
    return retired, unresolved


def _unresolved_targets(
    readable: Sequence[Rec],
    reconciles: Mapping[str, str],
    identities: Mapping[str, str | None],
) -> set[str]:
    """Historical targets that a supersedes string names without a reconciliation entry.

    An arc already resolved on a listed canonical ``record_id`` is not historical, even
    when that identity is 40 hex digits and equals another record's execution commit.
    """
    listed = {value for value in identities.values() if value}
    targets: set[str] = set()
    for record in readable:
        raw = record.supersedes
        if not isinstance(raw, str) or not _historical(raw, readable) or reconciles.get(raw):
            continue
        if raw in listed:
            continue
        for other in readable:
            if other.path != record.path and _referenced(raw, other):
                targets.add(other.path)
    return targets


def _recon_unusable(recon: Recon | None) -> bool:
    """True when no reconciliation document can be applied: absent, unreadable, or misplaced."""
    return (
        recon is None
        or recon.missing
        or recon.unreadable
        or recon.under_evidence
        or bool(recon.embedded_task_id)
    )


def _proof_unusable(recon: Recon) -> bool:
    """True when a readable reconciliation names no selected path, or carries a lone surrogate."""
    values = [recon.remaining_head, recon.selected_path, *recon.supersedes]
    return not recon.selected_path or any(_lone(value) for value in values)


def _graph_findings(
    records: Sequence[Rec],
    recon: Recon | None,
    entry: str,
    focus: str | None,
    task_id: str,
    enumeration_error: bool = False,
) -> tuple[list[dict[str, str]], str | None]:
    readable = [record for record in records if not record.unreadable and not _text_broken(record)]
    unread = check_unreadable_json(records, task_id, entry, focus, ())
    # A failed listing this task owns counts as one unreadable file of the task.
    if enumeration_error:
        unread = [*unread, _finding(task_id, "UNREADABLE_JSON", entry)]
    if focus is not None and any(item["code"] == "UNREADABLE_JSON" for item in unread):
        return _dedupe(unread), None
    recon_unusable = _recon_unusable(recon)
    reconciles: dict[str, str] = {}
    proof_unusable = False
    if recon is not None and not recon_unusable:
        reconciles = dict(recon.reconciles)
        if _proof_unusable(recon):
            proof_unusable = True
            recon_unusable = True
            reconciles = {}
    ambiguous = _ambiguous_keys(readable, reconciles)
    identities = {record.path: _canonical(record, reconciles, ambiguous, readable) for record in readable}
    resolved = _resolve(readable, identities, reconciles)
    unresolved = _unresolved_targets(readable, reconciles, identities)
    findings: list[dict[str, str]] = list(unread)
    findings.extend(check_ambiguous_identity(readable, reconciles, entry, task_id))
    findings.extend(check_self_supersedes(readable, identities, reconciles, entry))
    findings.extend(check_supersedes_unresolved(readable, identities, reconciles, entry))
    findings.extend(check_reconciliation_unlisted(readable, identities, recon, recon_unusable, entry))
    findings.extend(check_cycle(readable, identities, resolved, entry, task_id))
    findings.extend(check_two_successors(readable, identities, resolved, reconciles, recon, recon_unusable, entry, task_id))
    findings.extend(check_multiple_heads(readable, identities, resolved, reconciles, recon, recon_unusable, entry, task_id))
    # The retired set used by the successor checks must include unresolved targets.
    # Those checks call _retired, which does not know unresolved targets, so the
    # current-set filter is repeated with the targets folded into retirement by
    # dropping those paths inside the checks via identities. See _current_with.
    findings = _apply_unresolved(findings, readable, identities, resolved, reconciles, recon, recon_unusable, unresolved, entry, task_id)
    absent = check_reconciliation_absent(
        readable, identities, resolved, reconciles, recon, recon_unusable, findings, entry, task_id,
        proof_unusable,
    )
    findings.extend(absent)
    blocked = _dedupe(findings)
    if not blocked:
        blocked.extend(
            _off_chain_multiple_heads(
                readable, identities, resolved, reconciles, recon, recon_unusable, unresolved, entry, task_id,
            )
        )
        blocked = _dedupe(blocked)
    head = _validated_head(readable, identities, resolved, reconciles, recon, recon_unusable, unresolved, blocked)
    focus_findings = check_not_current_head(
        readable, identities, resolved, reconciles, recon, recon_unusable, blocked, focus, entry,
    )
    blocked.extend(focus_findings)
    if focus_findings:
        head = None
    return _dedupe(blocked), head


def _current_paths(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    unresolved: set[str],
) -> list[Rec]:
    retired, _ignored = _retired(readable, identities, resolved, reconciles, recon, recon_unusable)
    return [
        record
        for record in readable
        if identities.get(record.path)
        and identities.get(record.path) not in retired
        and record.path not in unresolved
    ]


def _apply_unresolved(
    findings: list[dict[str, str]],
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    unresolved: set[str],
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
    """Replace successor findings with the same checks on the filtered current set.

    ``_retired`` does not see unresolved historical targets. The oracle removes
    those paths from the current set before the fork test. Re-running the two
    checks with those paths already dropped keeps each code inside its function.
    """
    kept = [item for item in findings if item["code"] not in {"TWO_SUCCESSORS", "MULTIPLE_HEADS"}]
    visible = [record for record in readable if record.path not in unresolved]
    kept.extend(check_two_successors(visible, identities, resolved, reconciles, recon, recon_unusable, entry, task_id))
    kept.extend(check_multiple_heads(visible, identities, resolved, reconciles, recon, recon_unusable, entry, task_id))
    return kept


def _off_chain_multiple_heads(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    unresolved: set[str],
    entry: str,
    task_id: str,
) -> list[dict[str, str]]:
    """A usable reconciliation admits only the chain that starts at ``remaining_head``.

    The chain grows by resolved supersedes edges whose target is already on it.
    A current identity outside that chain is another head (``MULTIPLE_HEADS``).
    """
    if recon is None or recon_unusable:
        return []
    current = _current_paths(readable, identities, resolved, reconciles, recon, recon_unusable, unresolved)
    chain = {recon.remaining_head}
    growing = True
    while growing:
        growing = False
        for record in readable:
            source = identities.get(record.path)
            target = resolved.get(record.path)
            if source and target in chain and source not in chain:
                chain.add(source)
                growing = True
    if any(identities.get(record.path) not in chain for record in current):
        return [_finding(task_id, "MULTIPLE_HEADS", entry)]
    return []


def _validated_head(
    readable: Sequence[Rec],
    identities: Mapping[str, str | None],
    resolved: Mapping[str, str | None],
    reconciles: Mapping[str, str],
    recon: Recon | None,
    recon_unusable: bool,
    unresolved: set[str],
    findings: Sequence[Mapping[str, str]],
) -> str | None:
    if findings:
        return None
    current = _current_paths(readable, identities, resolved, reconciles, recon, recon_unusable, unresolved)
    if len(current) != 1:
        return None
    return identities.get(current[0].path)


def _dedupe(findings: Iterable[Mapping[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str, str]] = set()
    chosen: list[dict[str, str]] = []
    for item in findings:
        key = (item["task_id"], item["code"], item["entry"])
        if key in seen:
            continue
        seen.add(key)
        chosen.append({"code": item["code"], "entry": item["entry"], "task_id": item["task_id"]})
    chosen.sort(key=lambda item: (item["task_id"], item["code"], item["entry"]))
    return chosen


# The two errors that say a name is not in the tree. Every other error of an
# inspection is a failure of the inspection, never an absence.
_ABSENT_ERRNOS = (errno.ENOENT, errno.ENOTDIR)


def _exists(path: Path) -> bool:
    """True when the name leads to something. ``ENOENT`` and ``ENOTDIR`` are absence.

    A name the system cannot express, for example one with an embedded NUL, is
    in no tree. Any other error is raised and the caller records it.
    ``pathlib`` predicates are not used here: which errors they swallow differs
    between interpreter versions, and an inspection that fails must not read
    as an empty tree.
    """
    try:
        os.stat(path)
    except ValueError:
        return False
    except OSError as error:
        if error.errno in _ABSENT_ERRNOS:
            return False
        raise
    return True


def _regular_file(path: Path) -> bool:
    """True when the name leads to a regular file. The rule of ``_exists`` for errors."""
    try:
        info = os.stat(path)
    except ValueError:
        return False
    except OSError as error:
        if error.errno in _ABSENT_ERRNOS:
            return False
        raise
    return stat.S_ISREG(info.st_mode)


class Store:
    """Bytes of one tree: the worktree, one git commit, or an explicit graph."""

    def __init__(self, root: Path, commit: str | None, files: Mapping[str, bytes] | None = None) -> None:
        self.root = root
        self.commit = commit
        self._memory = None if files is None else dict(files)
        # A directory under ``reports/evidence`` that cannot be listed or inspected.
        # Empty for a memory graph. A git listing failure is the same error.
        self.enumeration_errors: list[str] = []
        # First listing of each prefix. A later listing that differs is an error.
        self._listing_photograph: dict[str, tuple[str, ...]] = {}

    def read(self, relative: str) -> bytes | None:
        if self._memory is not None:
            if relative in self._memory:
                return self._memory[relative]
            wanted = _posix_norm(relative)
            for key, value in self._memory.items():
                if _posix_norm(key) == wanted:
                    return value
            return None
        if self.commit is None:
            path = self.root / relative
            try:
                if not _regular_file(path):
                    return None
                return path.read_bytes()
            except (OSError, ValueError):
                return None
        try:
            probe = subprocess.run(
                ["git", "cat-file", "blob", f"{self.commit}:{relative}"],
                cwd=self.root,
                capture_output=True,
                check=False,
                timeout=GIT_TIMEOUT_SECONDS,
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            return None
        if probe.returncode != 0:
            return None
        return probe.stdout

    def read_present(self, relative: str) -> tuple[bool, bytes | None]:
        """Whether the tree has the name ``relative``, and the bytes it gives.

        ``(False, None)`` is a name the tree does not have. ``(True, None)`` is
        a name that is there and gives no bytes: a failed read, a directory, a
        link that leads nowhere, a parent that cannot be searched. When the
        tree cannot tell the two apart the answer is the second: a read error
        is never absence.
        """
        if self._memory is not None:
            if relative in self._memory:
                return True, self._memory[relative]
            wanted = _posix_norm(relative)
            for key, value in self._memory.items():
                if _posix_norm(key) == wanted:
                    return True, value
            return False, None
        if self.commit is None:
            path = self.root / relative
            try:
                os.lstat(path)
            except ValueError:
                return False, None
            except OSError as error:
                return error.errno not in _ABSENT_ERRNOS, None
            return True, self.read(relative)
        try:
            listing = subprocess.run(
                ["git", "ls-tree", "-z", self.commit, "--", relative],
                cwd=self.root,
                capture_output=True,
                check=False,
                timeout=GIT_TIMEOUT_SECONDS,
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            return True, None
        if listing.returncode != 0:
            return True, None
        if not listing.stdout:
            return False, None
        return True, self.read(relative)

    def files(self, prefix: str) -> list[str]:
        if self._memory is not None:
            return sorted(path for path in self._memory if _below(path, prefix))
        if self.commit is None:
            base = self.root / prefix
            try:
                if not _exists(base):
                    return []
            except OSError:
                self.enumeration_errors.append(prefix)
                return []
            found: list[str] = []

            def on_error(error: OSError) -> None:
                filename = error.filename
                self.enumeration_errors.append(filename if isinstance(filename, str) and filename else prefix)

            # ``os.walk`` reports a directory it cannot list. A name that is listed
            # but cannot be inspected is the same failure: the scan must not PASS
            # on the files that remain visible.
            try:
                for dirpath, _dirnames, filenames in os.walk(base, onerror=on_error):
                    for name in filenames:
                        path = Path(dirpath) / name
                        try:
                            is_file = _regular_file(path)
                        except OSError:
                            self.enumeration_errors.append(path.as_posix())
                            continue
                        if is_file:
                            found.append(path.relative_to(self.root).as_posix())
            except OSError:
                self.enumeration_errors.append(prefix)
            return sorted(found)
        # Without -z, git quotes non-ASCII paths and the quoted line fails the prefix test.
        try:
            listing = subprocess.run(
                ["git", "ls-tree", "-r", "-z", "--name-only", self.commit],
                cwd=self.root,
                capture_output=True,
                check=False,
                timeout=GIT_TIMEOUT_SECONDS,
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            self.enumeration_errors.append("reports/evidence")
            return []
        if listing.returncode != 0:
            self.enumeration_errors.append("reports/evidence")
            return []
        # The listing is empty, or every name ends with NUL and none is empty. A
        # listing that is cut is a listing Git did not give.
        listed = listing.stdout
        raw_names = listed[:-1].split(b"\0") if listed.endswith(b"\0") else [b""] if listed else []
        if any(not raw_name for raw_name in raw_names):
            self.enumeration_errors.append("reports/evidence")
            return []
        names: list[str] = []
        for raw_name in raw_names:
            # Git blob names are raw bytes. surrogateescape keeps a non-UTF-8 name until read.
            line = raw_name.decode("utf-8", "surrogateescape")
            if _below(line, prefix):
                names.append(line)
        return sorted(names)

    def coherent_files(self, prefix: str) -> list[str]:
        """One photograph of ``prefix`` for records, manifests, and presences.

        ``files`` is still called on every acquisition. A later listing of the
        same prefix that does not match the first is an enumeration error, even
        when no task owns the extra path. Callers keep the first photograph, so
        a second current record that appears only afterwards is not a head.
        """
        found = list(self.files(prefix))
        key = tuple(sorted(found))
        previous = self._listing_photograph.get(prefix)
        if previous is None:
            self._listing_photograph[prefix] = key
            return found
        if previous != key and prefix not in self.enumeration_errors:
            self.enumeration_errors.append(prefix)
        return list(previous)

    def list_dir(self, prefix: str) -> list[str]:
        """Direct children of one directory. E3 does not walk a nested manifest directory."""
        parent = PurePosixPath(prefix).as_posix()
        if self._memory is not None:
            return sorted(path for path in self._memory if PurePosixPath(path).parent.as_posix() == parent)
        if self.commit is None:
            base = self.root / prefix
            try:
                if not _exists(base):
                    return []
            except OSError:
                self.enumeration_errors.append(prefix)
                return []
            found: list[str] = []
            try:
                with os.scandir(base) as scanned:
                    for entry in scanned:
                        try:
                            is_file = entry.is_file()
                        except OSError:
                            self.enumeration_errors.append(prefix)
                            continue
                        if is_file:
                            found.append(f"{prefix}/{entry.name}" if prefix else entry.name)
            except OSError:
                self.enumeration_errors.append(prefix)
                return []
            return sorted(found)
        # Git already listed the commit. Keep only the names whose parent is this directory.
        return sorted(line for line in self.files(prefix) if PurePosixPath(line).parent.as_posix() == parent)


def _load_record(relative: str, raw: bytes, fallback_task: str) -> Rec:
    try:
        data = _loads(raw)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        # A document past the depth limit is still unreadable. The rejection keeps
        # the task named at the root, including when another completed task exists.
        named = _top_level_task_id(raw)
        return _unreadable_record(relative, raw, named or fallback_task)
    if not isinstance(data, dict):
        return _unreadable_record(relative, raw, fallback_task)
    if "task_id" not in data:
        task_id = fallback_task
    else:
        raw_task = data["task_id"]
        if not isinstance(raw_task, str) or not raw_task:
            return _unreadable_record(relative, raw, fallback_task)
        task_id = raw_task
    if "record_id" not in data:
        record_id: str | None = None
    else:
        raw_id = data["record_id"]
        if not isinstance(raw_id, str):
            # The root task_id is already a non-empty string. A later type rejection keeps it.
            return _unreadable_record(relative, raw, task_id)
        record_id = raw_id or None
    if "supersedes" not in data:
        supersedes: str | None = None
    else:
        raw_sup = data["supersedes"]
        if not isinstance(raw_sup, str):
            return _unreadable_record(relative, raw, task_id)
        supersedes = raw_sup
    if "commit" not in data:
        commit: str | None = None
    else:
        raw_commit = data["commit"]
        if not isinstance(raw_commit, str):
            return _unreadable_record(relative, raw, task_id)
        commit = raw_commit or None
    record = Rec(relative, task_id, record_id, supersedes, commit, raw, False)
    if _text_broken(record):
        return Rec(relative, task_id, record_id, supersedes, commit, raw, True)
    return record


def _load_recon(task_id: str, store: Store) -> Recon:
    """Reconciliation is only the exact directory and the exact ``<task>.json`` name."""
    if not _recon_task(task_id):
        return _missing_recon(task_id)
    relative = f"{RECON_DIR}/{task_id}.json"
    present, raw = store.read_present(relative)
    if not present:
        return _missing_recon(task_id)
    # A file that is there and gives no bytes is an unreadable reconciliation,
    # as a node the explicit graph presents without a body. It is not absent.
    if not isinstance(raw, bytes):
        return _bad_recon(task_id, False)
    return _parse_recon(task_id, raw, under_evidence=False, unreadable=False)


def _parse_recon(task_id: str, raw: bytes, *, under_evidence: bool, unreadable: bool) -> Recon:
    if unreadable:
        return _bad_recon(task_id, under_evidence)
    try:
        data = _loads(raw)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return _bad_recon(task_id, under_evidence)
    if not isinstance(data, dict):
        return _bad_recon(task_id, under_evidence)
    if "task_id" not in data:
        embedded_task: str | None = None
    else:
        embedded = data["task_id"]
        if not isinstance(embedded, str):
            return _bad_recon(task_id, under_evidence)
        embedded_task = embedded or None
    if "remaining_head" not in data:
        remaining = ""
    else:
        remaining_raw = data["remaining_head"]
        if not isinstance(remaining_raw, str):
            return _bad_recon(task_id, under_evidence)
        remaining = remaining_raw
    selected = ""
    if "selection_proof" in data:
        proof = data["selection_proof"]
        if not isinstance(proof, dict):
            return _bad_recon(task_id, under_evidence)
        if "selected_path" in proof:
            selected_raw = proof["selected_path"]
            if not isinstance(selected_raw, str):
                return _bad_recon(task_id, under_evidence)
            selected = selected_raw
    supersedes_raw = data.get("supersedes")
    if not isinstance(supersedes_raw, list) or not all(isinstance(item, str) for item in supersedes_raw):
        return _bad_recon(task_id, under_evidence)
    supersedes: tuple[str, ...] = tuple(supersedes_raw)
    reconciles_raw = data.get("reconciles")
    if not isinstance(reconciles_raw, dict):
        return _bad_recon(task_id, under_evidence)
    pairs: list[tuple[str, str]] = []
    empty_pair = False
    for key, value in reconciles_raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            return _bad_recon(task_id, under_evidence)
        if key and value:
            pairs.append((key, value))
        else:
            empty_pair = True
    return Recon(
        task_id, remaining, supersedes, tuple(pairs), selected, embedded_task, False, under_evidence, False, empty_pair
    )


def _manifest_from_bytes(relative: str, raw: bytes) -> Manifest:
    try:
        data = _loads(raw)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return Manifest(relative, (), True)
    if not isinstance(data, dict) or not isinstance(data.get("artifacts"), list):
        return Manifest(relative, (), True)
    entries: list[ManifestEntry] = []
    for item in data["artifacts"]:
        if not isinstance(item, dict):
            entries.append(ManifestEntry(None, None))
            continue
        entries.append(ManifestEntry(item.get("path"), item.get("task_id")))
    return Manifest(relative, tuple(entries), False)


def _load_manifest(relative: str, store: Store) -> Manifest:
    raw = store.read(relative)
    if raw is None:
        return Manifest(relative, (), True)
    return _manifest_from_bytes(relative, raw)


def _completed(store: Store) -> list[str] | None:
    """Completed task ids, or None when the state document cannot name that set.

    A missing file, a missing ``completed_evidence_tasks`` key, a non-object
    document, a non-list value, or a non-string item is unreadable. An empty
    list is a usable set.
    """
    raw = store.read("reports/development/EXECUTION_STATE.json")
    if raw is None:
        return None
    try:
        data = _loads(raw)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if "completed_evidence_tasks" not in data:
        return None
    tasks = data["completed_evidence_tasks"]
    if not isinstance(tasks, list):
        return None
    chosen: list[str] = []
    for item in tasks:
        if not isinstance(item, str) or not item:
            return None
        chosen.append(item)
    return sorted(set(chosen))


def _evidence_records(store: Store, fallback_task: str) -> list[Rec]:
    records: list[Rec] = []
    for relative in store.coherent_files("reports/evidence"):
        if not relative.endswith(".json"):
            continue
        name = Path(relative).name
        # A name ending in ``.reconciliation.json`` under evidence is an evidence record,
        # including when it sits under ``blockers`` or ``local-gates``.
        if name == "MANIFEST.json":
            continue
        if _skip_excluded(relative):
            continue
        raw = store.read(relative)
        if raw is None:
            records.append(_unreadable_record(relative, b"", fallback_task))
            continue
        records.append(_load_record(relative, raw, fallback_task))
    return records


def _manifests(store: Store) -> list[Manifest]:
    """E1 has no requested manifest, so it discovers manifests by the conventional name.

    E3 identifies the requested manifest by its normalised path instead. A
    ``MANIFEST.json`` that is not that path is a member of the directory.
    """
    return [
        _load_manifest(relative, store)
        for relative in store.coherent_files("reports/evidence")
        if PurePosixPath(relative).name == "MANIFEST.json"
    ]


def _present_paths(records: Sequence[Rec]) -> set[str]:
    return {record.path for record in records if not record.unreadable and not _text_broken(record)}


def _manifest_findings(
    manifests: Sequence[Manifest],
    records: Sequence[Rec],
    entry: str,
    fallback_task: str,
    files: set[str],
    scan_uncovered: bool,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    # Class 15 is a listed file absent from the tree. Logs and other non-record
    # artifacts are files. Readable JSON records stay in the set for the oracle.
    present = set(files) | _present_paths(records)
    findings.extend(check_manifest_field(manifests, entry, fallback_task))
    findings.extend(check_manifest_missing(manifests, present, entry))
    findings.extend(check_manifest_unlisted(manifests, records, entry, fallback_task, scan_uncovered, files))
    findings.extend(check_unreadable_json(records, fallback_task, entry, None, manifests))
    return findings


def _task_records(records: Sequence[Rec], task_id: str) -> list[Rec]:
    return [record for record in records if record.task_id == task_id or (record.unreadable and record.task_id == task_id)]


@dataclass
class Snapshot:
    """One acquisition. Projections read this object and do not call ``Store.read``."""

    completed: list[str] | None
    records: list[Rec]
    manifests: list[Manifest]
    recons: dict[str, Recon]
    files: set[str]
    extras: dict[str, bytes | None]
    # A listing or an inspection of the acquisition failed. The error is a
    # field of the snapshot and never a record: no name of the tree carries it.
    enumeration_error: bool = False


def _missing_recon(task_id: str) -> Recon:
    return Recon(task_id, "", (), (), "", None, False, False, True)


def _e3_task(records: Sequence[Rec]) -> str:
    """The task E3 names when it does not read the execution state.

    A single real ``task_id`` among the records of the requested directory is that
    task. Several tasks, or none, stay ``UNSCOPED``.
    """
    named = sorted({record.task_id for record in records if record.task_id and record.task_id != "UNSCOPED"})
    if len(named) == 1:
        return named[0]
    return "UNSCOPED"


def _listed_member_paths(manifest: Manifest) -> set[str]:
    """Full paths named by one readable manifest. An unreadable manifest names none."""
    if manifest.unreadable:
        return set()
    directory = _path_parent(manifest.relative_path)
    listed: set[str] = set()
    for item in manifest.entries:
        if isinstance(item.path, str) and item.path:
            joined = f"{directory}/{item.path}" if directory else item.path
            listed.add(_posix_norm(joined))
    return listed


def _directory_records(
    store: Store,
    directory: str,
    fallback_task: str,
    allowed: set[str] | None = None,
    requested: str | None = None,
) -> tuple[list[Rec], set[str]]:
    """JSON records in one directory. The listing is that directory and nothing nested under it.

    ``store.read`` opens a JSON body only when ``allowed`` is None or contains the
    path. None loads every JSON body in the directory. An unreadable or absent
    manifest passes an empty set, so no directory body is opened. A readable
    manifest passes the paths it lists, so an unlisted JSON name stays visible
    and its body stays closed.

    ``requested`` is the one manifest path for this projection. Only that path is
    skipped. A ``MANIFEST.json`` that is not the requested path is a member.
    Without ``requested``, E1 still treats the conventional name as a manifest.
    """
    requested_path = _posix_norm(requested) if requested else None
    allowed_norm = None if allowed is None else {_posix_norm(path) for path in allowed}
    listing = store.list_dir(directory)
    records: list[Rec] = []
    for relative in listing:
        if not relative.endswith(".json"):
            continue
        normalised = _posix_norm(relative)
        if requested_path is not None:
            if normalised == requested_path:
                continue
        elif Path(relative).name == "MANIFEST.json":
            continue
        if _skip_excluded(relative):
            continue
        if allowed_norm is not None and normalised not in allowed_norm:
            continue
        raw = store.read(relative)
        if raw is None:
            records.append(_unreadable_record(relative, b"", fallback_task))
            continue
        records.append(_load_record(relative, raw, fallback_task))
    return records, set(listing)


def _acquire_e3(store: Store, manifest_path: str) -> Snapshot:
    """E3 opens the requested manifest and the members a readable manifest lists.

    It does not open ``EXECUTION_STATE.json`` and it does not list another gate.
    The directory listing may see an unlisted JSON name. That name is not read.
    An unreadable or absent manifest names no members and opens no directory JSON.
    The finding is ``UNREADABLE_JSON`` on ``UNSCOPED``. The requested path is
    normalised once here. Class 16 uses that same path.
    """
    manifest_path = _posix_norm(manifest_path) if manifest_path else ""
    directory = _path_parent(manifest_path) if manifest_path else "reports/evidence"
    raw = store.read(manifest_path) if manifest_path else None
    if raw is None:
        manifests = [Manifest(manifest_path, (), True)]
    else:
        manifests = [_manifest_from_bytes(manifest_path, raw)]
    allowed: set[str] | None = set()
    if manifests and all(not item.unreadable for item in manifests):
        listed: set[str] = set()
        for manifest in manifests:
            listed.update(_listed_member_paths(manifest))
        # A listed member whose parent is not this directory is a nested manifest
        # directory or another gate. E3 does not open it.
        allowed = {path for path in listed if _path_parent(path) == directory}
    records, files = _directory_records(store, directory, "UNSCOPED", allowed, manifest_path or None)
    # A direct child that cannot be inspected is not an empty directory.
    return Snapshot([], records, manifests, {}, files, {}, bool(store.enumeration_errors))


def _acquire_full(store: Store, extra_paths: Sequence[str] = ()) -> Snapshot:
    """Read the state, every evidence JSON, every manifest, and each reconciliation once."""
    completed = _completed(store)
    # Readable records without a task_id stay on the lone completed task. A rejected
    # document keeps a task_id extracted from its root, and that value wins inside
    # ``_load_record``.
    fallback = completed[0] if completed is not None and len(completed) == 1 else "UNSCOPED"
    records = _evidence_records(store, fallback)
    manifests = _manifests(store)
    files = set(store.coherent_files("reports/evidence"))
    task_ids = set(completed or [])
    for record in records:
        if record.task_id and record.task_id != "UNSCOPED":
            task_ids.add(record.task_id)
    recons = {task_id: _load_recon(task_id, store) for task_id in sorted(task_ids)}
    loaded = {record.path for record in records}
    extras: dict[str, bytes | None] = {}
    for path in extra_paths:
        if path in loaded or path in extras:
            continue
        extras[path] = store.read(path)
    # One snapshot of paths and errors. An unlistable directory is not an empty
    # scan, including when the error is recorded on the second or third listing
    # or while a reconciliation is looked up.
    return Snapshot(completed, records, manifests, recons, files, extras, bool(store.enumeration_errors))


def _decide(
    snapshot: Snapshot,
    entry: str,
    focus: str | None,
    manifest_path: str | None,
) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """Project one entry from a snapshot. This function does not call ``Store.read``."""
    completed = snapshot.completed
    # E3 admits one manifest. A missing state file is not a record and is not UNREADABLE_JSON.
    # E2 has no task to select without the state. E1 has no head to validate
    # either, and still runs its whole manifest admission, the scan of the
    # directories no manifest covers included: what E3 gives to a manifest of
    # the graph is on E1 whatever the state is.
    if completed is None and entry == "E2":
        return "FAIL", [_finding("UNSCOPED", "UNREADABLE_JSON", entry)], {}
    state_unreadable = completed is None and entry == "E1"
    if completed is None:
        completed = []
    fallback = completed[0] if len(completed) == 1 else "UNSCOPED"
    records = list(snapshot.records)
    # A lone completed task owns unreadable files that carry no task of their own.
    # A task already extracted from the rejected document is kept.
    if len(completed) == 1:
        records = [
            _retag(record, completed[0])
            if record.unreadable and (not record.task_id or record.task_id == "UNSCOPED")
            else record
            for record in records
        ]
    if entry == "E2" and focus is not None and not _is_evidence_path(focus):
        outside = check_outside_evidence(focus, snapshot.extras.get(focus), entry, fallback)
        if outside:
            return "FAIL", _dedupe(outside), {}
    findings: list[dict[str, str]] = []
    heads: dict[str, str] = {}
    if state_unreadable:
        findings.append(_finding("UNSCOPED", "UNREADABLE_JSON", entry))
    # Project an enumeration error before head validation, even when it is not
    # attributable to a task. A point read must not PASS while the error stands.
    # The lone completed task owns it, as it owns an unreadable file that names
    # no task: otherwise it is ``UNSCOPED``.
    if entry in {"E1", "E2"} and snapshot.enumeration_error:
        findings.append(_finding(fallback, "UNREADABLE_JSON", entry))
    if entry in {"E1", "E2"}:
        tasks = list(completed)
        if entry == "E2" and focus is not None:
            named = next((record for record in records if record.path == focus), None)
            if named is not None and named.task_id and named.task_id != "UNSCOPED":
                task_id = named.task_id
            elif named is not None and named.unreadable and len(completed) == 1:
                task_id = completed[0]
            else:
                task_id = named.task_id if named is not None and not named.unreadable else fallback
            tasks = [task_id]
        for task_id in tasks:
            group = _task_records(records, task_id)
            if entry == "E2" and focus is not None and not any(record.path == focus for record in group):
                named = next((record for record in records if record.path == focus), None)
                if named is not None and (named.unreadable or named.task_id != task_id):
                    group = [named, *group]
                elif named is None:
                    group = [Rec(focus, task_id, None, None, None, b"", True), *group]
            recon = snapshot.recons.get(task_id)
            if recon is None:
                recon = _missing_recon(task_id)
            task_findings, head = _graph_findings(
                group,
                recon,
                entry,
                focus if entry == "E2" else None,
                task_id,
                snapshot.enumeration_error and task_id == fallback,
            )
            findings.extend(task_findings)
            if head is not None:
                heads[task_id] = head
    manifest_findings: list[dict[str, str]] = []
    if entry in {"E1", "E3"}:
        manifests = list(snapshot.manifests)
        manifest_records = records
        manifest_fallback = fallback
        present = set(snapshot.files)
        if manifest_path is not None:
            manifests = [item for item in manifests if _same_path(item.relative_path, manifest_path)]
            if not manifests:
                manifests = [Manifest(_posix_norm(manifest_path), (), True)]
        if entry == "E3":
            directories = {_path_parent(item.relative_path) for item in manifests}
            manifest_records = [record for record in records if _path_parent(record.path) in directories]
            manifest_fallback = _e3_task(manifest_records)
            present = {
                path
                for path in snapshot.files
                if any(
                    _same_path(path, item.relative_path) or _path_parent(path) == _path_parent(item.relative_path)
                    for item in manifests
                )
            }
        # A named manifest that is absent is one UNREADABLE_JSON, carried by the
        # manifest object above. E3 does not scan another gate.
        scan_uncovered = manifest_path is None and entry != "E3"
        manifest_findings.extend(
            _manifest_findings(
                manifests,
                manifest_records,
                entry,
                manifest_fallback,
                present,
                scan_uncovered,
            )
        )
        # E3 names the task of its members, or ``UNSCOPED``.
        if entry == "E3" and snapshot.enumeration_error:
            manifest_findings.append(_finding(manifest_fallback, "UNREADABLE_JSON", entry))
    if entry == "E3":
        findings = manifest_findings
        heads = {}
    elif entry == "E1":
        findings.extend(manifest_findings)
    findings = _dedupe(findings)
    if findings:
        heads = {}
    status = "PASS" if not findings else "FAIL"
    return status, findings, heads


_DISPOSITION_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"


def _disposition_rows(data: object) -> list[object] | None:
    """Disposition rows at the top level and inside the projection history.

    The current-cycle projection keeps the archived record under ``history``.
    Reading both places keeps a ``NOT_CURRENT_HEAD`` row in force. ``None``
    when the document is not an object, when ``history`` is not a list of
    objects, or when a place of rows holds anything else than a list.
    """
    if not isinstance(data, dict):
        return None
    holders: list[object] = [data]
    if "history" in data:
        history = data["history"]
        if not isinstance(history, list):
            return None
        holders.extend(history)
    found: list[object] = []
    for holder in holders:
        if not isinstance(holder, dict):
            return None
        if "unsealed_candidate_disposition" not in holder:
            continue
        rows = holder["unsealed_candidate_disposition"]
        if not isinstance(rows, list):
            return None
        found.extend(rows)
    return found


def _disposed_paths(present: bool, raw: bytes | None) -> set[str] | None:
    """Paths the unit record disposes as ``NOT_CURRENT_HEAD``.

    ``present`` tells whether the tree has the record and ``raw`` the bytes
    it gives. A tree without the record disposes nothing. ``None`` is a
    record that is there and cannot be read as the record: no bytes, a
    document ``_loads`` refuses, a root or a place of rows of another type, a
    row that is not an object, an effect that is not a string, or a disposing
    row whose path is not a non-empty string. The record is a presented
    input: it is not skipped.
    """
    if not present:
        return set()
    if not isinstance(raw, bytes):
        return None
    try:
        data = _loads(raw)
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    rows = _disposition_rows(data)
    if rows is None:
        return None
    found: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            return None
        effect = row.get("effect")
        if not isinstance(effect, str):
            return None
        if effect != "NOT_CURRENT_HEAD":
            continue
        rel = row.get("path")
        if not isinstance(rel, str) or not rel:
            return None
        found.add(_posix_norm(rel))
    return found


_DRIFT_SCRIPT_REL = "scripts/validate_evidence_input_drift.py"


def _drift_choice(root: Path, task_id: str) -> str | None:
    """Path of the record the drift selector of ``root`` names for one task, or ``None``.

    The selector is the script of the same tree, run in this process. Whatever
    stops it while it loads or answers names no record, and so does an answer
    of another type or a path outside ``root``. The path is relative to
    ``root`` and normalised as every path of the gate.
    """
    script = root / _DRIFT_SCRIPT_REL
    try:
        spec = importlib.util.spec_from_file_location("_rem0066_drift_selector", script)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        records = module.discover_records(root / "reports" / "evidence")
        paths = records.get(task_id) if isinstance(records, dict) else None
        if not isinstance(paths, list) or not paths:
            return None
        chosen = module.select_most_recent(paths)
        if not isinstance(chosen, Path):
            return None
        relative = chosen.relative_to(root).as_posix()
    except (Exception, SystemExit):
        # The selector is another program. Any way it stops is the same answer.
        return None
    return _posix_norm(relative)


def _replacement_head(
    records: Sequence[Rec], task_id: str, chosen: str | None, disposed: set[str]
) -> str | None:
    """Identity of the record of the graph the drift selector chose, or ``None``.

    The chosen file replaces a disposed head only when it is a record of that
    task the gate read from the tree, it is not disposed itself and it has a
    ``record_id``. A file outside the graph names no head: an identity the
    graph does not hold is never published.
    """
    if chosen is None or chosen in disposed:
        return None
    for record in records:
        if record.path != chosen or record.task_id != task_id or record.unreadable:
            continue
        if isinstance(record.record_id, str) and record.record_id:
            return record.record_id
        return None
    return None


def _identity_paths(group: Sequence[Rec], recon: Recon | None, identity: str) -> set[str]:
    """Paths of the records of one task that carry a canonical identity.

    The identity is the one the graph of that task gives: the ``record_id``,
    or the identity its reconciliation assigns to a record without one. A
    record of another task with the same local identity is not in ``group``.
    """
    readable = [record for record in group if not record.unreadable and not _text_broken(record)]
    reconciles: dict[str, str] = {}
    if recon is not None and not _recon_unusable(recon) and not _proof_unusable(recon):
        reconciles = dict(recon.reconciles)
    ambiguous = _ambiguous_keys(readable, reconciles)
    return {
        record.path
        for record in readable
        if _canonical(record, reconciles, ambiguous, readable) == identity
    }


def _head_paths(snapshot: Snapshot, task_id: str, identity: str) -> set[str]:
    """Paths of the head of one task in the graph of the snapshot."""
    recon = snapshot.recons.get(task_id)
    if recon is None:
        recon = _missing_recon(task_id)
    return _identity_paths(_task_records(snapshot.records, task_id), recon, identity)


class Disposition:
    """The archive and the drift selector as one tree, or one graph, presents them.

    ``archive`` tells whether the archive is there and the bytes it gives.
    ``selector`` gives the bytes of the drift selector, or ``None``. Both are
    read only when the decision of the graph needs them, and the selector
    answers once for each task on one list of records.
    """

    def __init__(
        self,
        archive: Callable[[], tuple[bool, bytes | None]],
        selector: Callable[[], bytes | None],
    ) -> None:
        self._archive = archive
        self._selector = selector
        self._answers: list[tuple[Sequence[Rec], dict[str, str | None]]] = []

    def disposed(self) -> set[str] | None:
        """Paths the archive disposes, or ``None`` when it cannot be read as the archive."""
        present, raw = self._archive()
        return _disposed_paths(present, raw)

    def choice(self, records: Sequence[Rec], task_id: str) -> str | None:
        """Path the drift selector names for one task on these records, or ``None``."""
        for seen, known in self._answers:
            if seen is records:
                answers = known
                break
        else:
            answers = {}
            self._answers.append((records, answers))
        if task_id not in answers:
            answers[task_id] = _selector_choice(self._selector(), records, task_id)
        return answers[task_id]


def _store_disposition(store: Store) -> Disposition:
    """The archive and the selector of the tree a store reads: a working tree, a commit or bytes in memory."""
    return Disposition(
        lambda: store.read_present(_DISPOSITION_REL),
        lambda: store.read(_DRIFT_SCRIPT_REL),
    )


def _graph_disposition(graph: Mapping[str, Any]) -> Disposition:
    """The archive and the selector an explicit graph presents under ``archive`` and ``selector``.

    A graph without ``archive`` is a tree without the archive. A value that
    is presented and is not bytes is an archive that gives no bytes. A
    selector that is not presented as bytes names no record.
    """
    archive: tuple[bool, bytes | None] = (False, None)
    if "archive" in graph:
        presented = graph["archive"]
        archive = (True, presented if isinstance(presented, bytes) else None)
    script = graph.get("selector")
    selector = script if isinstance(script, bytes) else None
    return Disposition(lambda: archive, lambda: selector)


def _align_disposed_heads(
    snapshot: Snapshot, disposition: Disposition, heads: Mapping[str, str]
) -> tuple[dict[str, str], list[dict[str, str]]]:
    """Heads after the disposition of the unit record, and the findings of that reading.

    A head whose record the archive disposes as ``NOT_CURRENT_HEAD`` gives
    way to the record of the graph the drift selector names. The head is
    looked up among the records of its own task: an identity is local to a
    task. The selector is not consulted for any other head. A record that
    cannot be read is ``UNREADABLE_JSON`` on ``UNSCOPED``. A disposed head for
    which the selector names no record of that task in the graph, or names a
    disposed one, is ``NOT_CURRENT_HEAD`` on that task. With a finding there
    are no heads.
    """
    disposed = disposition.disposed()
    if disposed is None:
        return {}, [_finding("UNSCOPED", "UNREADABLE_JSON", "E1")]
    if not disposed:
        return dict(heads), []
    aligned = dict(heads)
    findings: list[dict[str, str]] = []
    for task_id in sorted(heads):
        if not _head_paths(snapshot, task_id, heads[task_id]) & disposed:
            continue
        chosen = disposition.choice(snapshot.records, task_id)
        replacement = _replacement_head(snapshot.records, task_id, chosen, disposed)
        if replacement is None:
            findings.append(_finding(task_id, "NOT_CURRENT_HEAD", "E1"))
            continue
        aligned[task_id] = replacement
    if findings:
        return {}, _dedupe(findings)
    return aligned, []


def _write_under(root: Path, relative: str, raw: bytes) -> bool:
    """Write the bytes at a relative path below ``root``. False for a path that would leave it."""
    parts = PurePosixPath(relative).parts
    if not parts or relative.startswith("/") or ".." in parts:
        return False
    target = root.joinpath(*parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return True


def _selector_choice(selector: bytes | None, records: Sequence[Rec], task_id: str) -> str | None:
    """Path of the record the drift selector of one tree names for one task, or ``None``.

    The selector is the script the tree presents. It runs on a temporary
    copy of the evidence records the gate already read from that tree, so
    nothing else is consulted: the working tree, a commit, bytes in memory
    and an explicit graph are read the same way. A script that is not
    presented as bytes, a path that would leave the copy and a copy that
    cannot be written name no record.
    """
    if not isinstance(selector, bytes):
        return None
    try:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            if not _write_under(root, _DRIFT_SCRIPT_REL, selector):
                return None
            for record in records:
                if not _write_under(root, record.path, record.raw):
                    return None
            return _drift_choice(root, task_id)
    except (OSError, ValueError):
        return None


def _align_named_record(
    snapshot: Snapshot,
    disposition: Disposition,
    focus: str,
    status: str,
    findings: list[dict[str, str]],
    heads: dict[str, str],
) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """The E2 decision after the disposition of the archive of the same tree.

    The archive is read only when the graph passed the named record or
    refused it as ``NOT_CURRENT_HEAD`` alone. An archive that cannot be read
    is ``UNREADABLE_JSON`` on ``UNSCOPED``. A named record the graph passed is
    refused when the archive disposes a path of the head of its task. A named
    record the graph refused is the head when the head of the graph is
    disposed and the drift selector of the tree names this record. Every
    other result of the graph stays.
    """
    unchanged = (status, findings, heads)
    named = next((record for record in snapshot.records if record.path == focus), None)
    if named is None or named.unreadable or not named.task_id or named.task_id == "UNSCOPED":
        return unchanged
    task_id = named.task_id
    refusal = _finding(task_id, "NOT_CURRENT_HEAD", "E2")
    passing = status == "PASS" and not findings
    refused = [dict(item) for item in findings] == [refusal]
    if not passing and not refused:
        return unchanged
    disposed = disposition.disposed()
    if disposed is None:
        return "FAIL", [_finding("UNSCOPED", "UNREADABLE_JSON", "E2")], {}
    if not disposed:
        return unchanged
    if passing:
        head = heads.get(task_id)
        if focus in disposed or (head is not None and _head_paths(snapshot, task_id, head) & disposed):
            return "FAIL", [refusal], {}
        return unchanged
    if focus in disposed:
        return unchanged
    group = _task_records(snapshot.records, task_id)
    recon = snapshot.recons.get(task_id)
    if recon is None:
        recon = _missing_recon(task_id)
    graph_findings, graph_head = _graph_findings(group, recon, "E1", None, task_id)
    if graph_findings or graph_head is None:
        return unchanged
    if not _identity_paths(group, recon, graph_head) & disposed:
        return unchanged
    chosen = disposition.choice(snapshot.records, task_id)
    replacement = _replacement_head(snapshot.records, task_id, chosen, disposed)
    if chosen != focus or replacement is None:
        return unchanged
    return "PASS", [], {task_id: replacement}


def _with_disposition(
    snapshot: Snapshot,
    disposition: Disposition,
    entry: str,
    focus: str | None,
    status: str,
    findings: list[dict[str, str]],
    heads: dict[str, str],
) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """The decision of the graph after the disposition of the archive.

    One rule for every store and for the explicit graph. E1 aligns the heads
    of a graph that passed. E2 reads the same archive for the named record.
    E3 selects no head and stays as it is.
    """
    if entry == "E1" and status == "PASS" and not findings:
        aligned, refusals = _align_disposed_heads(snapshot, disposition, heads)
        return ("FAIL" if refusals else status), refusals, aligned
    if entry == "E2" and focus is not None:
        return _align_named_record(snapshot, disposition, focus, status, findings, heads)
    return status, findings, heads


def evaluate(store: Store, entry: str, focus: str | None, manifest_path: str | None) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    # One lexical identity for every path this gate receives. ``./``, ``//`` and
    # ``/./`` are the plain path. A literal backslash stays a name character.
    # The filesystem is not consulted. E3 already normalises again in acquisition.
    if isinstance(focus, str) and focus:
        focus = _posix_norm(focus)
    if isinstance(manifest_path, str) and manifest_path:
        manifest_path = _posix_norm(manifest_path)
    if entry == "E3":
        requested = manifest_path or ""
        return _decide(_acquire_e3(store, requested), "E3", None, requested or None)
    if entry == "E2" and focus is not None and not _is_evidence_path(focus):
        completed = _completed(store)
        if completed is None:
            return "FAIL", [_finding("UNSCOPED", "UNREADABLE_JSON", entry)], {}
        fallback = completed[0] if len(completed) == 1 else "UNSCOPED"
        outside = check_outside_evidence(focus, store.read(focus), entry, fallback)
        if outside:
            return "FAIL", _dedupe(outside), {}
    snapshot = _acquire_full(store)
    if entry == "E2" and focus is not None and not any(record.path == focus for record in snapshot.records):
        raw = store.read(focus)
        fallback = snapshot.completed[0] if snapshot.completed is not None and len(snapshot.completed) == 1 else "UNSCOPED"
        if raw is None:
            snapshot.records.append(_unreadable_record(focus, b"", fallback))
        else:
            snapshot.records.append(_load_record(focus, raw, fallback))
    status, findings, heads = _decide(snapshot, entry, focus, manifest_path)
    # The disposition of the archive is part of the decision on every store:
    # a working tree, a commit and bytes in memory name one head on E1 and E2.
    return _with_disposition(snapshot, _store_disposition(store), entry, focus, status, findings, heads)


def _retag(record: Rec, task_id: str) -> Rec:
    return Rec(record.path, task_id, record.record_id, record.supersedes, record.commit, record.raw, record.unreadable)


def _emit(status: str, entry: str, findings: Sequence[Mapping[str, str]], heads: Mapping[str, str]) -> int:
    payload = {
        "entry": entry,
        "findings": [dict(item) for item in findings],
        "status": status,
        "validated_heads": dict(sorted(heads.items())),
    }
    safe = _json_ready(payload)
    encoded = json.dumps(safe, allow_nan=False, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"
    sys.stdout.buffer.write(encoded)
    return 0 if status == "PASS" and not findings else 1


def _invocation_refused(commit: str | None, record: str | None, manifest: str | None) -> bool:
    """E2 is only the pair. A presented commit or record is never dropped, including next to E3."""
    presented_pair = commit is not None or record is not None
    complete_pair = commit is not None and record is not None
    if manifest is not None and presented_pair:
        return True
    return presented_pair and not complete_pair


def _pack(status: str, findings: Sequence[Mapping[str, str]], heads: Mapping[str, str]) -> dict[str, object]:
    return {
        "findings": [dict(item) for item in findings],
        "status": status,
        "validated_heads": dict(sorted(heads.items())),
    }


def _container_depth(value: object) -> int:
    """Nesting of lists and objects. Strings do not count. An explicit stack, no call recursion."""
    maximum = 0
    stack: list[tuple[object, int]] = [(value, 0)]
    while stack:
        current, depth = stack.pop()
        if isinstance(current, dict):
            items = list(current.keys()) + list(current.values())
        elif isinstance(current, list):
            items = list(current)
        else:
            continue
        nxt = depth + 1
        if nxt > maximum:
            maximum = nxt
        if maximum > JSON_DEPTH_LIMIT:
            return maximum
        for item in items:
            stack.append((item, nxt))
    return maximum


def _state_bytes(tasks: list[object]) -> bytes:
    """Encode the completed set. Depth above 11, or a value JSON cannot encode, is unreadable.

    The state document wraps the list in one object. That depth is measured before
    ``json.dumps``. A document past the limit, and ``RecursionError`` from the
    encoder, use the same marker as a completed value that is not a list.
    """
    # The wrapper object adds one container. The walk itself does not recurse.
    if _container_depth(tasks) + 1 > JSON_DEPTH_LIMIT:
        return b"\xff"
    try:
        encoded = json.dumps(
            {"completed_evidence_tasks": tasks},
            allow_nan=False,
            indent=2,
            sort_keys=True,
        )
    except (TypeError, ValueError, RecursionError):
        return b"\xff"
    return (encoded + "\n").encode("utf-8")


def _graph_state_bytes(graph: Mapping[str, Any]) -> bytes:
    """Bytes of the completed set. A missing key or a non-list is not an empty list."""
    completed = graph.get("completed")
    if "completed" not in graph or not isinstance(completed, list):
        return b"\xff"
    return _state_bytes(list(completed))


def _graph_list(value: object) -> list[Any]:
    """A graph field is used only when it is a list. Anything else is absent."""
    if isinstance(value, list):
        return value
    return []


@dataclass(frozen=True)
class Presented:
    """One node of the explicit graph: who presented a path, in which role, with which body.

    ``role`` is the collection that presented the node. ``body`` is None when
    the raw is not bytes. The node stays presented either way: presence does
    not depend on the body.
    """

    role: str
    path: str
    body: bytes | None


def _presented_nodes(graph: Mapping[str, Any]) -> tuple[list[Presented], bool]:
    """Every node of the three collections, in order. The flag reports a malformed item.

    Nothing is merged here. Two nodes on one path stay two nodes, whatever
    their roles and bodies are.
    """
    nodes: list[Presented] = []
    malformed = False
    for role, key in (("record", "records"), ("manifest", "manifests"), ("reconciliation", "reconciliations")):
        for item in _graph_list(graph.get(key)):
            if not isinstance(item, Mapping) or not isinstance(item.get("path"), str):
                malformed = True
                continue
            raw_path = item["path"]
            path = _posix_norm(raw_path) if raw_path else raw_path
            raw = item.get("raw")
            nodes.append(Presented(role, path, raw if isinstance(raw, bytes) else None))
    return nodes, malformed


def _conventional_manifest(path: str) -> bool:
    """The whole conventional name under ``reports/evidence``. A longer name is not it."""
    return _is_evidence_path(path) and PurePosixPath(path).name == "MANIFEST.json"


def _record_name(path: str) -> bool:
    """A name the scan reads as an evidence record."""
    if not _is_evidence_path(path) or not path.endswith(".json"):
        return False
    if PurePosixPath(path).name == "MANIFEST.json":
        return False
    return not _skip_excluded(path)


def _by_path(nodes: Sequence[Presented]) -> dict[str, list[Presented]]:
    grouped: dict[str, list[Presented]] = {}
    for node in nodes:
        grouped.setdefault(node.path, []).append(node)
    return grouped


def _graph_records(
    nodes: Sequence[Presented],
    fallback: str,
    members: bool = False,
    named: str | None = None,
) -> list[Rec]:
    """Evidence records among the nodes a projection admits.

    The scan and the explicit graph read a path with one rule. A node is an
    evidence record when its name is one the scan reads as a record: a JSON
    name under ``reports/evidence`` that is not the conventional manifest name
    and not under an excluded part. A node presented as a manifest is never a
    record of the head graph. A reconciliation presented on a record name is a
    record: alone on its path it keeps its bytes, and any other presentation
    of that path leaves no readable survivor.

    With ``members``, the nodes are the listed members of one requested
    manifest, and each is read in the role its collection declares. A node
    presented as a manifest is read as a manifest, whatever its name is: it
    is a record of this list only when that document is unreadable, and the
    fields of a record are not applied to it. Any other node is read with the
    rule of the scan: every JSON name outside an excluded part is a record,
    and a name that is not JSON is a presence. ``named`` is the path E2 names:
    it is read as a record whatever its name is, as the scan reads the named
    blob.

    Each distinct body of a path is its own record, once for each role that
    reads it. A node whose raw is not bytes is one unreadable record of that
    path.
    """
    grouped = _by_path(nodes)
    records: list[Rec] = []
    seen: set[tuple[bool, str, bytes]] = set()
    placeholders: list[str] = []
    for node in nodes:
        declared_manifest = members and node.role == "manifest"
        if declared_manifest:
            pass
        elif members:
            if not node.path.endswith(".json") or _skip_excluded(node.path):
                continue
        elif node.role == "manifest":
            continue
        elif node.path != named and not _record_name(node.path):
            continue
        body = node.body
        if node.role == "reconciliation" and len(grouped[node.path]) > 1:
            body = None
        if body is None:
            if node.path not in placeholders:
                placeholders.append(node.path)
            continue
        # The same bytes are read once for each role that reads them: a
        # document a record admits is not thereby a manifest.
        key = (declared_manifest, node.path, body)
        if key in seen:
            continue
        seen.add(key)
        if declared_manifest:
            if _manifest_from_bytes(node.path, body).unreadable:
                records.append(_unreadable_record(node.path, body, fallback))
            continue
        records.append(_load_record(node.path, body, fallback))
    for path in placeholders:
        if any(record.path == path and record.unreadable for record in records):
            continue
        # The rejection keeps the task a readable body of the same path names.
        tasks = sorted(
            record.task_id
            for record in records
            if record.path == path and record.task_id and record.task_id != "UNSCOPED"
        )
        records.append(_unreadable_record(path, b"", tasks[0] if tasks else fallback))
    # The order of presentation is not an input: one order for every permutation.
    records.sort(key=lambda record: (record.path, record.unreadable, record.raw))
    return records


def _graph_manifests(nodes: Sequence[Presented]) -> list[Manifest]:
    """Manifests among the nodes: the declared ones, and the conventional name.

    Each distinct body is its own manifest object. A raw that is not bytes is
    one unreadable manifest of that path.
    """
    grouped = _by_path(nodes)
    manifests: list[Manifest] = []
    seen: set[tuple[str, bytes]] = set()
    placeholders: list[str] = []
    for node in nodes:
        if node.role != "manifest" and not _conventional_manifest(node.path):
            continue
        body = node.body
        if node.role == "reconciliation" and len(grouped[node.path]) > 1:
            body = None
        if body is None:
            if node.path not in placeholders:
                placeholders.append(node.path)
            continue
        key = (node.path, body)
        if key in seen:
            continue
        seen.add(key)
        manifests.append(_manifest_from_bytes(node.path, body))
    for path in placeholders:
        if any(item.relative_path == path and item.unreadable for item in manifests):
            continue
        manifests.append(Manifest(path, (), True))
    return manifests


def _graph_recon(task_id: str, nodes: Sequence[Presented]) -> Recon:
    """The reconciliation of one task: the exact directory and the exact name.

    A manifest on that path is not a reconciliation. More than one admitted
    presentation of the path, or a raw that is not bytes, leaves no readable
    survivor.
    """
    if not _recon_task(task_id):
        return _missing_recon(task_id)
    relative = f"{RECON_DIR}/{task_id}.json"
    found = [node for node in nodes if node.path == relative]
    if not any(node.role != "manifest" for node in found):
        return _missing_recon(task_id)
    if len(found) == 1 and found[0].body is not None:
        return _parse_recon(task_id, found[0].body, under_evidence=False, unreadable=False)
    return _bad_recon(task_id, False)


def _graph_snapshot(completed: list[str] | None, nodes: Sequence[Presented]) -> Snapshot:
    """One typed view of the nodes a projection admits. Nothing is read twice.

    Records, manifests, reconciliations and present names are taken from the
    nodes with their roles. A name is present when a node presents it,
    whatever the body is and wherever the path is: a manifest declared outside
    ``reports/evidence`` is admitted against the names of its own directory.
    """
    fallback = completed[0] if completed is not None and len(completed) == 1 else "UNSCOPED"
    records = _graph_records(nodes, fallback)
    manifests = _graph_manifests(nodes)
    names = {node.path for node in nodes}
    task_ids = set(completed or [])
    for record in records:
        if record.task_id and record.task_id != "UNSCOPED":
            task_ids.add(record.task_id)
    recons = {task_id: _graph_recon(task_id, nodes) for task_id in sorted(task_ids)}
    grouped = _by_path(nodes)
    extras: dict[str, bytes | None] = {}
    for node in nodes:
        if node.role != "record" or _is_evidence_path(node.path) or node.path in extras:
            continue
        group = grouped[node.path]
        bodies = sorted({other.body for other in group if other.role == "record" and other.body is not None})
        named = {_presented_task_id(body) for body in bodies}
        if any(other.role == "reconciliation" for other in group):
            # A reconciliation presented on the same path leaves no readable survivor.
            extras[node.path] = None
        elif len(bodies) == 1 or (bodies and len(named) == 1 and None not in named):
            # Several bodies name the task only when they all name the same one.
            extras[node.path] = bodies[0]
        else:
            extras[node.path] = None
    return Snapshot(completed, records, manifests, recons, names, extras)


def _dependency_collision(snapshot: Snapshot, focus: str, task_id: str) -> tuple[bool, bool]:
    """Whether a record the focus depends on is presented with more than one body.

    The walk starts at the records of the focus path and follows the arcs the
    head selection resolves inside that task: a canonical ``record_id``, a
    historical form the reconciliation maps, and, from the remaining head, each
    identity the reconciliation list retires. It uses the task and the
    identities the selection uses, not the strings written in the bytes, so an
    alias and a task inherited from the lone completed task reach the same
    dependency. It does not stop at a distance. A path is a collision when the
    admitted nodes present it with more than one body: identical copies are one
    body. The pair is ``(ambiguous, unreadable)``.
    """
    completed = snapshot.completed or []
    records = list(snapshot.records)
    if len(completed) == 1:
        records = [
            _retag(record, completed[0])
            if record.unreadable and (not record.task_id or record.task_id == "UNSCOPED")
            else record
            for record in records
        ]
    readable = [
        record
        for record in _task_records(records, task_id)
        if not record.unreadable and not _text_broken(record)
    ]
    recon = snapshot.recons.get(task_id)
    reconciles: dict[str, str] = {}
    retires: tuple[str, ...] = ()
    remaining = ""
    if recon is not None and not _recon_unusable(recon) and not _proof_unusable(recon):
        reconciles = dict(recon.reconciles)
        retires = recon.supersedes
        remaining = recon.remaining_head
    blocked = _ambiguous_keys(readable, reconciles)
    identified = [(record, _canonical(record, reconciles, blocked, readable)) for record in readable]
    listed = {identity for _record, identity in identified if identity}
    pending = [(record, identity) for record, identity in identified if record.path == focus]
    visited: set[str] = set()
    dependencies: set[str] = set()
    while pending:
        record, identity = pending.pop()
        targets: list[str] = []
        raw = record.supersedes
        if isinstance(raw, str) and raw and not _lone(raw) and raw != identity:
            if raw in listed:
                targets.append(raw)
            else:
                mapped = reconciles.get(raw)
                if isinstance(mapped, str) and mapped in listed and mapped != identity:
                    targets.append(mapped)
        if identity and identity == remaining:
            targets.extend(item for item in retires if item in listed and item != identity)
        for target in targets:
            if target in visited:
                continue
            visited.add(target)
            for other, other_identity in identified:
                if other_identity == target:
                    dependencies.add(other.path)
                    pending.append((other, other_identity))
    dependencies.discard(focus)
    presented: dict[str, list[Rec]] = {}
    for record in records:
        presented.setdefault(record.path, []).append(record)
    collided = [path for path in sorted(dependencies) if len(presented.get(path, [])) > 1]
    unreadable = any(record.unreadable or _text_broken(record) for path in collided for record in presented[path])
    return bool(collided), unreadable


def _snapshot_task(snapshot: Snapshot, path: str, fallback: str) -> str:
    named = next((record for record in snapshot.records if record.path == path), None)
    if named is not None and named.task_id and named.task_id != "UNSCOPED":
        return named.task_id
    return fallback


def _snapshot_tasks(snapshot: Snapshot, path: str, fallback: str) -> list[str]:
    """Every task the records of one path name, or the fallback when none does."""
    named = sorted(
        {
            record.task_id
            for record in snapshot.records
            if record.path == path and record.task_id and record.task_id != "UNSCOPED"
        }
    )
    return named or [fallback]


def _project_e1(
    completed: list[str] | None,
    nodes: Sequence[Presented],
    malformed: bool,
    disposition: Disposition,
) -> dict[str, object]:
    """E1 of the explicit graph: every node, each in its role.

    A path presented more than once, in one collection or across collections,
    is a collision of the whole graph. A malformed node or an unreadable body
    on a colliding path is ``UNREADABLE_JSON``.
    """
    snapshot = _graph_snapshot(completed, nodes)
    fallback = completed[0] if completed is not None and len(completed) == 1 else "UNSCOPED"
    status, findings, heads = _decide(snapshot, "E1", None, None)
    status, findings, heads = _with_disposition(snapshot, disposition, "E1", None, status, findings, heads)
    # E1 admits every manifest with the rule E3 applies to it. A listed member
    # the head graph does not read, for example a file of the directory of a
    # manifest declared outside ``reports/evidence``, is still read here.
    read = {record.path for record in snapshot.records}
    unread_members: list[dict[str, str]] = []
    for manifest in snapshot.manifests:
        if manifest.unreadable:
            continue
        directory = _path_parent(manifest.relative_path)
        listed_paths = _listed_member_paths(manifest)
        listed_nodes = [
            node
            for node in nodes
            if node.path != manifest.relative_path
            and node.path in listed_paths
            and node.path not in read
            and _path_parent(node.path) == directory
        ]
        for record in _graph_records(listed_nodes, fallback, members=True):
            if record.unreadable or _text_broken(record):
                unread_members.append(
                    _finding(_finding_task(record.task_id, fallback), "UNREADABLE_JSON", "E1")
                )
    if unread_members:
        status, findings, heads = "FAIL", _dedupe([*findings, *unread_members]), {}
    collisions = {path: group for path, group in _by_path(nodes).items() if len(group) > 1}
    if collisions or malformed:
        stamped = list(findings)
        for path in sorted(collisions):
            for task_id in _snapshot_tasks(snapshot, path, fallback):
                stamped.append(_finding(task_id, "AMBIGUOUS_IDENTITY", "E1"))
        unreadable = any(
            _presented_unreadable(node.body) for group in collisions.values() for node in group
        )
        if malformed or unreadable:
            stamped.append(_finding(fallback, "UNREADABLE_JSON", "E1"))
        status, findings, heads = "FAIL", _dedupe(stamped), {}
    return _pack(status, findings, heads)


def _project_e2(
    completed: list[str] | None, nodes: Sequence[Presented], disposition: Disposition
) -> dict[str, dict[str, object]]:
    """E2 of every presented record path. A manifest is not an input.

    The projection keeps the admitted presentations first. Collisions,
    unreadable bodies and the reconciliation are then counted on those nodes
    only. A manifest on the path of the head or of a predecessor adds no code.
    """
    admitted = [node for node in nodes if node.role != "manifest"]
    record_paths: list[str] = []
    for node in nodes:
        if node.role == "record" and node.path not in record_paths:
            record_paths.append(node.path)
    snapshot = _graph_snapshot(completed, admitted)
    fallback = completed[0] if completed is not None and len(completed) == 1 else "UNSCOPED"
    grouped = _by_path(admitted)
    collision_paths: set[str] = set()
    ambiguous_tasks: set[str] = set()
    unreadable_tasks: set[str] = set()
    for path, group in grouped.items():
        # Outside evidence and outside the exact reconciliation directory the
        # collision stays on that node. It does not travel onto the valid record.
        if len(group) < 2 or not _e2_collision_admitted(path):
            continue
        collision_paths.add(path)
        # The collision travels onto the other records of a task only from a
        # path E2 reads for that task: the reconciliation file of that task,
        # or a name the scan reads as an evidence record. A file under an
        # excluded part, a name that is not JSON, the conventional manifest
        # name, and any other file of the reconciliation directory stay on
        # their own node.
        owner = _recon_path_task(path)
        path_tasks: set[str] = set()
        if owner is not None:
            path_tasks.add(owner)
        elif _record_name(path):
            # The task is the one the selection gives each body of this path:
            # the one written in the bytes, or the lone completed task.
            for record in snapshot.records:
                if record.path == path and record.task_id and record.task_id != "UNSCOPED":
                    path_tasks.add(record.task_id)
            for node in group:
                path_tasks.update(_tasks_of_body(node.role, path, node.body))
        else:
            continue
        path_unreadable = any(_presented_unreadable(node.body) for node in group)
        # Byte-identical copies of a record are one body, with or without a
        # record_id. Two readable copies of one record_id are one identity.
        # In both cases the collision stays on this path: it does not travel
        # onto another record of the task. A disagreement, an unreadable body,
        # or a reconciliation still does.
        record_nodes = [node for node in group if node.role != "reconciliation"]
        readable_ids = [
            identity for node in record_nodes if (identity := _presented_record_id(node.body)) is not None
        ]
        identical = (
            len(record_nodes) == len(group)
            and all(node.body is not None for node in group)
            and len({node.body for node in group}) == 1
            and not path_unreadable
        )
        agreed = owner is None and (
            identical
            or (
                len(record_nodes) >= 2
                and len(readable_ids) == len(record_nodes)
                and len(set(readable_ids)) == 1
                and not path_unreadable
            )
        )
        if agreed:
            continue
        ambiguous_tasks.update(path_tasks)
        if path_unreadable:
            unreadable_tasks.update(path_tasks)
    by_record: dict[str, dict[str, object]] = {}
    for path in record_paths:
        own = grouped.get(path, [])
        view = snapshot
        if _is_evidence_path(path) and not any(record.path == path for record in snapshot.records):
            # The scan reads the named blob as a record whatever its name is.
            extra = _graph_records(own, fallback, named=path)
            merged = sorted([*snapshot.records, *extra], key=lambda record: (record.path, record.unreadable, record.raw))
            view = Snapshot(completed, merged, snapshot.manifests, snapshot.recons, snapshot.files, snapshot.extras)
        status, findings, heads = _decide(view, "E2", path, None)
        status, findings, heads = _with_disposition(view, disposition, "E2", path, status, findings, heads)
        record_tasks: set[str] = {
            record.task_id
            for record in view.records
            if record.path == path and record.task_id and record.task_id != "UNSCOPED"
        }
        for node in own:
            record_tasks |= _tasks_of_body(node.role, path, node.body)
        own_unreadable = any(_presented_unreadable(node.body) for node in own)
        task_id = _snapshot_task(view, path, fallback)
        stamped = list(findings)
        hit = False
        if path in collision_paths or bool(record_tasks & ambiguous_tasks) or task_id in ambiguous_tasks:
            hit = True
            stamped.append(_finding(task_id, "AMBIGUOUS_IDENTITY", "E2"))
            if own_unreadable or task_id in unreadable_tasks or bool(record_tasks & unreadable_tasks):
                stamped.append(_finding(task_id, "UNREADABLE_JSON", "E2"))
        # A dependency of the named record uses only the admitted
        # presentations of the path that holds it, at every distance.
        ambiguous, unreadable = _dependency_collision(view, path, task_id)
        if ambiguous:
            hit = True
            stamped.append(_finding(task_id, "AMBIGUOUS_IDENTITY", "E2"))
            if unreadable:
                stamped.append(_finding(task_id, "UNREADABLE_JSON", "E2"))
        if hit:
            status, findings, heads = "FAIL", _dedupe(stamped), {}
        by_record[path] = _pack(status, findings, heads)
    return by_record


def _project_e3(nodes: Sequence[Presented]) -> dict[str, dict[str, object]]:
    """E3 of every presented manifest path: that manifest and the members it lists.

    A name is present when a node of the same directory presents it. The body
    of a listed member is read, whatever collection presented it. The body of
    an unlisted name stays closed: it is ``MANIFEST_UNLISTED`` and nothing else.
    The completed set is not an input: E3 does not read the state.
    """
    grouped = _by_path(nodes)
    declared = _graph_manifests(nodes)
    manifest_paths: list[str] = []
    for node in nodes:
        if node.role == "manifest" and node.path not in manifest_paths:
            manifest_paths.append(node.path)
    by_manifest: dict[str, dict[str, object]] = {}
    for path in manifest_paths:
        directory = _path_parent(path)
        manifests = [item for item in declared if item.relative_path == path]
        names = {node.path for node in nodes if node.path == path or _path_parent(node.path) == directory}
        members: set[str] = set()
        records: list[Rec] = []
        if manifests and all(not item.unreadable for item in manifests):
            for manifest in manifests:
                members |= _listed_member_paths(manifest)
            listed = [
                node
                for node in nodes
                if node.path != path and node.path in members and _path_parent(node.path) == directory
            ]
            records = _graph_records(listed, "UNSCOPED", members=True)
        status, findings, heads = _decide(Snapshot([], records, manifests, {}, names, {}), "E3", None, path)
        manifest_tasks: set[str] = set()
        for node in grouped.get(path, []):
            if node.role == "manifest":
                manifest_tasks |= _tasks_of_body(node.role, path, node.body)
        # E3 admits this manifest and the members it lists in its directory.
        # A collision on one of those paths counts wherever the manifest is.
        # A body in another evidence directory does not change this projection.
        # A reconciliation-only collision is not an input. Any other path
        # outside evidence and outside the exact reconciliation directory is
        # not an input, even when its stem names a task of this manifest.
        # Exception, written in the test module: a collision on the exact
        # reconciliation file of a task this manifest names, that is not
        # reconciliation-only, still stamps E3. Those are the cells of
        # Repair1PrereviewTests.test_repeated_node_is_not_less_severe_than_its_own_path.
        relevant = {path} | {member for member in members if _path_parent(member) == directory}
        ambiguous = False
        unreadable = False
        for node_path, group in grouped.items():
            if len(group) < 2 or all(node.role == "reconciliation" for node in group):
                continue
            if node_path not in relevant:
                in_evidence = _is_evidence_path(node_path)
                if not in_evidence and _path_parent(node_path) != RECON_DIR:
                    continue
                if in_evidence:
                    # Another gate, or an unlisted name of this directory:
                    # class 16 counts presence, and the body is not an input.
                    continue
                # Only the reconciliation file of a task this manifest names.
                # Any other file of that directory is not an input.
                owner = _recon_path_task(node_path)
                if owner is None or owner not in manifest_tasks:
                    continue
                node_tasks: set[str] = set()
                for node in group:
                    node_tasks.update(_tasks_of_body(node.role, node_path, node.body))
                if not (node_tasks & manifest_tasks):
                    continue
            ambiguous = True
            if any(_presented_unreadable(node.body) for node in group):
                unreadable = True
        if ambiguous:
            task_id = _e3_task(records)
            stamped = list(findings)
            stamped.append(_finding(task_id, "AMBIGUOUS_IDENTITY", "E3"))
            if unreadable:
                stamped.append(_finding(task_id, "UNREADABLE_JSON", "E3"))
            status, findings, heads = "FAIL", _dedupe(stamped), {}
        by_manifest[path] = _pack(status, findings, heads)
    return by_manifest


def select_graph(graph: object) -> dict[str, Any]:
    """One pure decision on an explicit graph. E1, E2, and E3 are projections of it.

    The graph carries bytes. This function does not read the worktree or a git commit.
    The archive that disposes heads and the drift selector are inputs of the
    graph too, under ``archive`` and ``selector``: E1 and E2 apply the same
    disposition as on a tree, so no reader of the graph receives a disposed
    record as the current head. A graph without ``archive`` is a tree without it.
    Every node keeps the role of the collection that presented it until the
    projection that judges it. Each projection first keeps the nodes it admits
    and only then counts collisions, unreadable bodies and presences. A graph
    that is not an object, or a completed set JSON cannot encode, is unreadable.
    An absent completed set and a non-list value stay distinct from ``[]``.
    """
    if not isinstance(graph, Mapping):
        fail = _pack("FAIL", [_finding("UNSCOPED", "UNREADABLE_JSON", "E1")], {})
        return {"entries": {"E1": fail, "E2": {}, "E3": {}}}
    nodes, malformed = _presented_nodes(graph)
    state = Store(Path("."), None, {"reports/development/EXECUTION_STATE.json": _graph_state_bytes(graph)})
    completed = _completed(state)
    disposition = _graph_disposition(graph)
    return {
        "entries": {
            "E1": _project_e1(completed, nodes, malformed, disposition),
            "E2": _project_e2(completed, nodes, disposition),
            "E3": _project_e3(nodes),
        }
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--execution-commit", default=None)
    parser.add_argument("--record", default=None)
    parser.add_argument("--manifest", default=None)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if _invocation_refused(args.execution_commit, args.record, args.manifest):
        return _emit("FAIL", "E2", [_finding("UNSCOPED", "UNREADABLE_JSON", "E2")], {})
    if args.manifest is not None:
        entry = "E3"
        commit = None
    elif args.execution_commit is not None and args.record is not None:
        entry = "E2"
        commit = args.execution_commit
    else:
        entry = "E1"
        commit = None
    store = Store(root, commit)
    status, findings, heads = evaluate(store, entry, args.record, args.manifest)
    return _emit(status, entry, findings, heads)


if __name__ == "__main__":
    raise SystemExit(main())
