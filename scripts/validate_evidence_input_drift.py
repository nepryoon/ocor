#!/usr/bin/env python3
"""Fail-closed validator: evidence input hashes must match the current HEAD.

For each task in ``completed_evidence_tasks`` (``reports/development/EXECUTION_STATE.json``)
the per-file ``inputs`` hashes of its most recent evidence record must equal the
SHA-256 of the referenced files at the checked-out HEAD. Any drift — a recorded
hash that no longer matches the file, or a referenced file that no longer exists —
is a blocking finding: a sealed evidence record whose inputs no longer describe the
code it was produced from is no longer a faithful witness.

The current record is the pinned head in ``SELECTION_BASE_HEADS``, or the single
strictly newer record that names that head. JSON under ``reports/assurance/`` whose
bytes differ from ``origin/main`` must not contain ``/home/`` or ``/tmp/`` in a
string, key or value, and must be strict JSON. A content-addressed artefact is
exempt only when its 64-hex name is the SHA-256 of its bytes.

Every record is read strictly: UTF-8, finite numbers, no repeated key, no lone
surrogate and a JSON object at the root. No field is converted: a field of
another type than the one the selection reads is an error, never a value. A
field that is there with ``null`` is of another type: only a field that is not
there is absent. Every Git command has a limit of time.

This validator never modifies a record and never converts a mismatch into PASS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

# Directories under reports/evidence that hold non-qualifying or historical records;
# they are not the canonical evidence for a completed task.
_EXCLUDED_PARTS = {"blockers", "local-gates"}

SELECTION_BASE_COMMIT = "05dea9786fecce11d984c613c8f736562bc03c69"

SELECTION_BASE_HEADS: dict[str, str] = {
    "OCOR-DEV-0001": "8599c2426819d5b614e193fe9a8f97431a97dee8",
    "OCOR-DEV-0002": "OCOR-DEV-0002-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0003": "OCOR-DEV-0003-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0004": "OCOR-DEV-0004-requalified-rem0051-r1-ce38113dd77c",
    "OCOR-DEV-0005": "OCOR-DEV-0005-requalified-evidence-inputs-a1-c3d0bd1f7deb",
    "OCOR-DEV-0006": "OCOR-DEV-0006-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0007": "OCOR-DEV-0007-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0008": "OCOR-DEV-0008-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0009": "OCOR-DEV-0009-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0010": "OCOR-DEV-0010-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0011": "OCOR-DEV-0011-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0012": "OCOR-DEV-0012-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0013": "OCOR-DEV-0013-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0014": "OCOR-DEV-0014-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0015": "OCOR-DEV-0015-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0016": "cbf53da9be6d13e77d545679dacebc2398f5af97",
    "OCOR-DEV-0017": "OCOR-DEV-0017-requalified-rem0049-511091f41409",
    "OCOR-DEV-0018": "d573b7e119b195837cc9a7f122369c06ace1523d",
    "OCOR-DEV-0019": "OCOR-DEV-0019-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0020": "OCOR-DEV-0020-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0021": "59521ae00218ea84e8b74a9cee483b172cdfd8ec",
    "OCOR-DEV-0022": "OCOR-DEV-0022-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0023": "OCOR-DEV-0023-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0024": "9e97e1c19c7ac82bdfe074e28991493ac798b1c1",
    "OCOR-DEV-0025": "e003fdc453420f8d5942dd9c39261d1ccf0a73ea",
    "OCOR-DEV-0026": "ffe28fd9504a65b45645bf08f3df2c1d73a0a1bf",
    "OCOR-DEV-0027": "4630340f135fa0cab64c7926c8ae38bd0588cb0f",
    "OCOR-DEV-0028": "OCOR-DEV-0028-requalified-rem0047-1ab725f3ce4c",
    "OCOR-DEV-0029": "OCOR-DEV-0029-requalified-rem0050-4b0e1db958bd",
    "OCOR-DEV-0030": "OCOR-DEV-0030-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0031": "OCOR-DEV-0031-requalified-rem0053-90028ba369a5",
    "OCOR-DEV-0032": "OCOR-DEV-0032-requalified-rem0047-1ab725f3ce4c",
    "OCOR-DEV-0033": "OCOR-DEV-0033-requalified-rem0047-1ab725f3ce4c",
    "OCOR-DEV-0034": "OCOR-DEV-0034-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0035": "OCOR-DEV-0035-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0036": "OCOR-DEV-0036-requalified-rem0050-4b0e1db958bd",
    "OCOR-DEV-0037": "OCOR-DEV-0037-requalified-rem0052-4ecec3344165",
    "OCOR-DEV-0038": "OCOR-DEV-0038-requalified-rem0052-4ecec3344165",
    "OCOR-DEV-0039": "OCOR-DEV-0039-requalified-rem0052-4ecec3344165",
    "OCOR-DEV-0040": "OCOR-DEV-0040-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0041": "OCOR-DEV-0041-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0042": "OCOR-DEV-0042-requalified-rem0053-90028ba369a5",
    "OCOR-DEV-0043": "OCOR-DEV-0043-requalified-rem0053-90028ba369a5",
    "OCOR-DEV-0044": "OCOR-DEV-0044-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0045": "OCOR-DEV-0045-requalified-rem0057-10e9473a9426",
    "OCOR-DEV-0046": "OCOR-DEV-0046-requalified-rem0058-666433e5ae43",
    "OCOR-DEV-0047": "OCOR-DEV-0047-requalified-rem0058-666433e5ae43",
    "OCOR-DEV-0048": "OCOR-DEV-0048-requalified-rem0054-ff0508c04e5c",
    "OCOR-DEV-0049": "OCOR-DEV-0049-requalified-rem0032-04b9dcb8cc77",
    "OCOR-DEV-0050": "OCOR-DEV-0050-requalified-evidence-inputs-a1-c3d0bd1f7deb",
    "OCOR-DEV-0051": "OCOR-DEV-0051-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0052": "OCOR-DEV-0052-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0053": "f6aaec95baaebe0f15fb0ef9a2911a7c2ceb9086",
    "OCOR-DEV-0054": "OCOR-DEV-0054-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0055": "OCOR-DEV-0055-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0056": "2455a861d7a35a9fa897880681061c8463695c5a",
    "OCOR-DEV-0057": "24a8ec2ac5f90774a8bca5c2e08a32cebc92be95",
    "OCOR-DEV-0058": "OCOR-DEV-0058-requalified-rem0053-90028ba369a5",
    "OCOR-DEV-0059": "OCOR-DEV-0059-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0061": "OCOR-DEV-0061-requalified-rem0059-636975eaacd7",
    "OCOR-DEV-0070": "OCOR-DEV-0070-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0071": "OCOR-DEV-0071-requalified-rem0051-f2f40d030a3a",
    "OCOR-DEV-0072": "OCOR-DEV-0072-requalified-rem0069-80a2c854cfad",
    "OCOR-DEV-0073": "OCOR-DEV-0073-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0074": "OCOR-DEV-0074-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0075": "OCOR-DEV-0075-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0076": "OCOR-DEV-0076-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0077": "OCOR-DEV-0077-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0078": "OCOR-DEV-0078-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0079": "OCOR-DEV-0079-requalified-fuseki-20261121-dd0467f18816",
    "OCOR-DEV-0080": "751836ef2cb836ee77e7908bbdeba0dd1846678e",
    "OCOR-DEV-0081": "OCOR-DEV-0081-requalified-b920411a8aa5",
    "OCOR-DEV-0082": "OCOR-DEV-0082-requalified-evidence-inputs-a1-c3d0bd1f7deb",
    "OCOR-DEV-0083": "6a7d51ef7534f0cbd2f3519d9e92f2441c5f8aa2",
    "OCOR-DEV-0084": "e1b4fe1657d7222bc17b41b04feff8658a1cc6d1",
}

_WORKSTATION_PREFIXES = ("/home/", "/tmp/")
# Seconds one Git command may take. A Git that does not answer is a Git that fails.
GIT_TIMEOUT_SECONDS = 120
_OBJECT_ID_LINE = re.compile(rb"[0-9a-f]{40}\n")
_EXEMPT_ARTEFACT = re.compile(
    r"^reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/([0-9a-f]{64})\.json$"
)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _refuse_constant(token: str) -> Any:
    raise ValueError(f"constant {token}")


def _finite_float(token: str) -> float:
    value = float(token)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"number {token}")
    return value


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"repeated key {key!r}")
        result[key] = value
    return result


def strict_json(raw: bytes) -> Any:
    """Decode one JSON text strictly, or raise ValueError.

    UTF-8 only, finite numbers only, no repeated key and no lone surrogate, in
    a key or in a value. A text the decoder cannot nest is refused too.
    """
    try:
        value = json.loads(
            raw.decode("utf-8"),
            parse_constant=_refuse_constant,
            parse_float=_finite_float,
            object_pairs_hook=_unique_pairs,
        )
    except RecursionError as error:
        raise ValueError("nesting") from error
    pending: list[Any] = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError as error:
                raise ValueError("lone surrogate") from error
        elif isinstance(item, dict):
            pending.extend(item)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return value


def read_record(path: Path) -> dict[str, Any] | None:
    """The strict JSON object a file holds, or None when it holds none."""
    try:
        value = strict_json(path.read_bytes())
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _json_names(directory: Path) -> tuple[list[Path], list[Path]]:
    """Names below a directory that end with ``.json``, and the places that cannot be listed.

    A directory that is not there has no names. A directory that cannot be
    listed or inspected, and a directory that is a link, is a place of the
    second list: it is never read as an empty directory. The walk does not
    follow links.
    """
    names: list[Path] = []
    unlisted: list[Path] = []

    def refused(error: OSError) -> None:
        filename = error.filename
        unlisted.append(Path(filename) if isinstance(filename, str) and filename else directory)

    try:
        mode = os.lstat(directory).st_mode
    except FileNotFoundError:
        return [], []
    except (OSError, ValueError):
        return [], [directory]
    if not stat.S_ISDIR(mode):
        return [], [directory] if stat.S_ISLNK(mode) else []
    for current, directories, files in os.walk(directory, onerror=refused):
        here = Path(current)
        for name in directories:
            try:
                linked = stat.S_ISLNK(os.lstat(here / name).st_mode)
            except (OSError, ValueError):
                linked = True
            if linked:
                unlisted.append(here / name)
        names.extend(here / name for name in [*files, *directories] if name.endswith(".json"))
    return sorted(names), sorted(set(unlisted))


def _candidate_files(evidence_dir: Path) -> list[Path]:
    """Every JSON file of the evidence directory that is read as a record."""
    return [
        path
        for path in _json_names(evidence_dir)[0]
        if path.name != "MANIFEST.json" and not _EXCLUDED_PARTS & set(path.parts)
    ]


def unlisted_directories(evidence_dir: Path) -> list[Path]:
    """The places of the evidence directory that cannot be listed: each is a finding."""
    return _json_names(evidence_dir)[1]


def _task_name(data: dict[str, Any]) -> str | None:
    """The task a record names, or None when it has no ``task_id``.

    A ``task_id`` that is there is a non-empty text. Any other value is an
    error: it is never read as a record that names no task.
    """
    if "task_id" not in data:
        return None
    task_id = data["task_id"]
    if not isinstance(task_id, str) or not task_id:
        raise ValueError("record field is not text")
    return task_id


def _names_no_task(path: Path) -> bool:
    """True when the file is not a strict JSON object or its task name is not a text."""
    data = read_record(path)
    if data is None:
        return True
    try:
        _task_name(data)
    except ValueError:
        return True
    return False


def discover_records(evidence_dir: Path) -> dict[str, list[Path]]:
    """Index every canonical evidence record by ``task_id``.

    A file that is not a strict JSON object, or whose ``task_id`` is there
    and is not a non-empty text, names no task. It is listed by
    ``unreadable_records`` and is a finding of the validator. A file without
    ``task_id`` is not a record.
    """
    records: dict[str, list[Path]] = {}
    for path in _candidate_files(evidence_dir):
        data = read_record(path)
        if data is None:
            continue
        try:
            task_id = _task_name(data)
        except ValueError:
            continue
        if task_id is not None:
            records.setdefault(task_id, []).append(path)
    return records


def unreadable_records(evidence_dir: Path) -> list[Path]:
    """The JSON files of the evidence directory that cannot be read as a record.

    Not a strict JSON object, or a ``task_id`` that is not a non-empty text.
    """
    return [path for path in _candidate_files(evidence_dir) if _names_no_task(path)]


def _text_field(data: dict[str, Any], key: str) -> str | None:
    """A field that is a text, or None when the record does not have it.

    Any other type is an error, ``null`` included: a field that is there with
    ``null`` is not an absent field.
    """
    if key not in data:
        return None
    value = data[key]
    if not isinstance(value, str):
        raise ValueError("record field is not text")
    return value


def _created_at(data: dict[str, Any]) -> str:
    """The date the selection compares. It is a text and it is never converted."""
    value = _text_field(data, "created_at")
    if not value:
        raise ValueError("record field is not text")
    return value


def _identifier(data: dict[str, Any], path: Path) -> str:
    """``record_id``, else ``commit``, else the path. An empty text names nothing."""
    record_id = _text_field(data, "record_id")
    commit = _text_field(data, "commit")
    if record_id == "" or commit == "":
        raise ValueError("record field is not text")
    return record_id or commit or str(path)


def _load_entries(paths: Sequence[Path]) -> list[tuple[str, dict[str, Any], Path]]:
    """Identifier, object and path of every record. One unreadable record stops the selection."""
    entries: list[tuple[str, dict[str, Any], Path]] = []
    for path in paths:
        data = read_record(path)
        if data is None:
            raise ValueError("record unreadable")
        entries.append((_identifier(data, path), data, path))
    return entries


def select_most_recent_unfiltered(paths: Sequence[Path]) -> Path:
    """Return the most recent non-superseded record, ignoring the selection pin.

    Pin generation and the recorded pin check use this function. It is not the
    production branch when more than one record is present.
    """
    if len(paths) == 1:
        return paths[0]
    entries = _load_entries(paths)
    superseded = {_text_field(data, "supersedes") for _, data, _ in entries}
    current = [entry for entry in entries if entry[0] not in superseded]
    if not current:
        raise ValueError("no non-superseded evidence record remains")
    current.sort(key=lambda entry: _text_field(entry[1], "created_at") or "")
    return current[-1][2]


def select_most_recent(paths: Sequence[Path]) -> Path:
    """Return the pinned head, or its single strictly newer naming successor.

    A single record is returned before any pin lookup. With two or more records
    the head starts at ``SELECTION_BASE_HEADS``. Another record is a successor
    only when ``supersedes`` is that head's identifier and ``created_at``, a
    text, is strictly greater. Two successors is an error, and so are two files
    with one identifier: the choice never depends on the order of the paths.
    """
    if len(paths) == 1:
        return paths[0]
    entries = _load_entries(paths)
    task_ids: set[str] = set()
    for _, data, _ in entries:
        named = _task_name(data)
        if named is not None:
            task_ids.add(named)
    if len(task_ids) != 1:
        raise ValueError("selection base missing")
    task_id = next(iter(task_ids))
    if task_id not in SELECTION_BASE_HEADS:
        raise ValueError("selection base missing")
    by_ident: dict[str, tuple[str, dict[str, Any], Path]] = {}
    naming: dict[str, list[str]] = {}
    for entry in entries:
        if entry[0] in by_ident:
            raise ValueError("repeated record identifier")
        by_ident[entry[0]] = entry
        named = _text_field(entry[1], "supersedes")
        if named is not None:
            naming.setdefault(named, []).append(entry[0])
    current_ident = SELECTION_BASE_HEADS[task_id]
    if current_ident not in by_ident:
        raise ValueError("selection base record absent")
    while True:
        current = by_ident[current_ident]
        current_created = _created_at(current[1])
        successors = [
            ident
            for ident in naming.get(current_ident, [])
            if ident != current_ident and _created_at(by_ident[ident][1]) > current_created
        ]
        if not successors:
            return current[2]
        if len(successors) > 1:
            raise ValueError("more than one valid successor")
        current_ident = successors[0]


def _finding(task_id: str, path: str | None, reason: str, **extra: Any) -> dict[str, Any]:
    return {"task_id": task_id, "path": path, "reason": reason, **extra}


def drift_for_record(root: Path, record_path: Path) -> list[dict[str, Any]]:
    """Return drift findings for the ``inputs`` hashes of one evidence record."""
    record = read_record(record_path)
    if record is None:
        return [_finding("", str(record_path), "evidence record unreadable")]
    try:
        task_id = _task_name(record) or ""
    except ValueError:
        return [_finding("", str(record_path), "evidence record unreadable")]
    inputs = record.get("inputs", {})
    if not isinstance(inputs, dict):
        return [_finding(task_id, None, "inputs is not an object")]
    findings: list[dict[str, Any]] = []
    for path_str, recorded in inputs.items():
        if path_str == "inputs_tree":
            # Tree-level digest, not a per-file hash; per-file hashes are checked below.
            continue
        if not isinstance(recorded, str):
            findings.append(_finding(task_id, path_str, "recorded input hash is not a string"))
            continue
        file_path = root / path_str
        try:
            present = file_path.is_file()
        except (OSError, ValueError):
            findings.append(
                _finding(task_id, path_str, "file unreadable at HEAD", recorded_sha256=recorded, head_sha256=None)
            )
            continue
        if not present:
            findings.append(
                _finding(task_id, path_str, "file missing at HEAD", recorded_sha256=recorded, head_sha256=None)
            )
            continue
        try:
            head_hash = sha256_of(file_path)
        except OSError:
            findings.append(
                _finding(task_id, path_str, "file unreadable at HEAD", recorded_sha256=recorded, head_sha256=None)
            )
            continue
        if head_hash != recorded:
            findings.append(
                _finding(
                    task_id, path_str, "input hash mismatch", recorded_sha256=recorded, head_sha256=head_hash
                )
            )
    return findings


def _git(root: Path, *args: str) -> bytes | None:
    """Stdout of one Git command in root, or None.

    None when Git fails, does not start or does not answer within the limit.
    """
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _origin_main_resolves(root: Path) -> bool:
    """True when Git names the commit of ``origin/main``: one id of 40 characters and a line feed."""
    named = _git(root, "rev-parse", "--verify", "--quiet", "origin/main")
    return named is not None and _OBJECT_ID_LINE.fullmatch(named) is not None


def _origin_blob(root: Path, rel: str) -> bytes | None:
    return _git(root, "cat-file", "blob", f"origin/main:{rel}")


def _exempt_artefact(rel: str, raw: bytes) -> bool:
    match = _EXEMPT_ARTEFACT.fullmatch(rel)
    if match is None:
        return False
    return match.group(1) == hashlib.sha256(raw).hexdigest()


def _strings_have_workstation_prefix(value: Any) -> bool:
    """True when a string of the document, a key or a value, holds a workstation prefix."""
    pending: list[Any] = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            if any(prefix in item for prefix in _WORKSTATION_PREFIXES):
                return True
        elif isinstance(item, dict):
            pending.extend(item)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return False


def assurance_prefix_gate(root: Path) -> tuple[str | None, list[dict[str, Any]]]:
    """Reject workstation prefixes in assurance JSON that differs from origin/main.

    Returns ``("assurance base unavailable", [])`` when ``origin/main`` does not
    resolve and at least one assurance JSON exists. No assurance JSON adds nothing.
    A directory that cannot be listed is a finding: it is never read as an
    empty directory. A name that ends with ``.json`` and is not a regular
    file is a finding too.
    """
    assurance = root / "reports" / "assurance"
    files, unlisted = _json_names(assurance)
    findings: list[dict[str, Any]] = [
        _finding("", _below(path, root), "assurance directory unreadable") for path in unlisted
    ]
    if not files:
        return None, findings
    if not _origin_main_resolves(root):
        return "assurance base unavailable", []
    for path in files:
        rel = _below(path, root)
        try:
            if not stat.S_ISREG(os.lstat(path).st_mode):
                raise OSError("not a regular file")
            raw = path.read_bytes()
        except (OSError, ValueError):
            findings.append(_finding("", rel, "unreadable assurance json"))
            continue
        published = _origin_blob(root, rel)
        if published is not None and published == raw:
            continue
        if _exempt_artefact(rel, raw):
            continue
        # A file that cannot be decoded cannot be shown free of the prefixes.
        try:
            data = strict_json(raw)
        except ValueError:
            findings.append(_finding("", rel, "unreadable assurance json"))
            continue
        if _strings_have_workstation_prefix(data):
            findings.append(_finding("", rel, "absolute workstation path in assurance json"))
    return None, findings


def _below(path: Path, root: Path) -> str:
    """The path as the repository names it. The file system is not consulted."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def completed_tasks(state_path: Path) -> list[str] | None:
    """The completed tasks the state names, or None when the state cannot be read.

    The state is a strict JSON object. The list is a list of task names: a
    list that holds another type, or an empty name, is not read. A state
    without the list has no list: it is not the empty list.
    """
    state = read_record(state_path)
    if state is None or "completed_evidence_tasks" not in state:
        return None
    completed = state["completed_evidence_tasks"]
    if not isinstance(completed, list) or any(not isinstance(item, str) or not item for item in completed):
        return None
    return completed


def _relative(path: Path, root: Path) -> str:
    """The path as the repository names it, when it is inside the repository."""
    try:
        return path.resolve().relative_to(root).as_posix()
    except (OSError, ValueError):
        return path.as_posix()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root used to resolve input paths (default: repo root)",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=None,
        help="EXECUTION_STATE.json path (default: <root>/reports/development/EXECUTION_STATE.json)",
    )
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        default=None,
        help="evidence directory (default: <root>/reports/evidence)",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    state_path = args.state or root / "reports/development/EXECUTION_STATE.json"
    evidence_dir = args.evidence_dir or root / "reports/evidence"

    completed = completed_tasks(state_path)
    if completed is None:
        print(json.dumps({"status": "FAIL", "error": "cannot read state"}, indent=2, sort_keys=True))
        return 1
    records = discover_records(evidence_dir)

    findings: list[dict[str, Any]] = []
    checked_tasks = 0
    checked_inputs = 0
    missing_record_tasks: list[str] = []
    for task_id in sorted(set(completed)):
        if task_id not in records:
            missing_record_tasks.append(task_id)
            continue
        try:
            record_path = select_most_recent(records[task_id])
        except ValueError as error:
            findings.append(_finding(task_id, None, f"selection error: {error}"))
            continue
        record = read_record(record_path)
        inputs = record.get("inputs", {}) if record is not None else {}
        if isinstance(inputs, dict):
            checked_inputs += sum(1 for k, v in inputs.items() if k != "inputs_tree" and isinstance(v, str))
        findings.extend(drift_for_record(root, record_path))
        checked_tasks += 1

    for task_id in missing_record_tasks:
        findings.append({"task_id": task_id, "path": None, "reason": "no evidence record found"})
    for path in unreadable_records(evidence_dir):
        findings.append(_finding("", _relative(path, root), "evidence record unreadable"))
    for path in unlisted_directories(evidence_dir):
        findings.append(_finding("", _below(path, root), "evidence directory unreadable"))

    gate_error, gate_findings = assurance_prefix_gate(root)
    if gate_error is not None:
        print(json.dumps({"error": gate_error, "status": "FAIL"}, indent=2, sort_keys=True))
        return 1
    findings.extend(gate_findings)

    drifted_tasks = sorted({str(f["task_id"]) for f in findings})
    payload = {
        "status": "PASS" if not findings else "FAIL",
        "checked_tasks": checked_tasks,
        "checked_inputs": checked_inputs,
        "drifted_inputs": len(findings),
        "drifted_tasks": drifted_tasks,
        "findings": findings,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
