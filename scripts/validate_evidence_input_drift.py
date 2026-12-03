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
string value. A content-addressed artefact is exempt only when its 64-hex name is
the SHA-256 of its bytes.

This validator never modifies a record and never converts a mismatch into PASS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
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
_EXEMPT_ARTEFACT = re.compile(
    r"^reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/([0-9a-f]{64})\.json$"
)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def discover_records(evidence_dir: Path) -> dict[str, list[Path]]:
    """Index every canonical evidence record by ``task_id``."""
    records: dict[str, list[Path]] = {}
    for path in sorted(evidence_dir.rglob("*.json")):
        if path.name == "MANIFEST.json":
            continue
        if _EXCLUDED_PARTS & set(path.parts):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        task_id = data.get("task_id")
        if isinstance(task_id, str) and task_id:
            records.setdefault(task_id, []).append(path)
    return records


def select_most_recent_unfiltered(paths: Sequence[Path]) -> Path:
    """Return the most recent non-superseded record, ignoring the selection pin.

    Pin generation and the recorded pin check use this function. It is not the
    production branch when more than one record is present.
    """
    if len(paths) == 1:
        return paths[0]
    entries: list[tuple[str, dict[str, Any], Path]] = []
    for path in paths:
        try:
            data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        ident = data.get("record_id") or data.get("commit") or str(path)
        entries.append((str(ident), data, path))
    superseded = {
        str(data.get("supersedes"))
        for _, data, _ in entries
        if isinstance(data.get("supersedes"), str)
    }
    current = [entry for entry in entries if entry[0] not in superseded]
    if not current:
        raise ValueError("no non-superseded evidence record remains")
    current.sort(key=lambda entry: str(entry[1].get("created_at", "")))
    return current[-1][2]


def _load_entries(paths: Sequence[Path]) -> list[tuple[str, dict[str, Any], Path]]:
    entries: list[tuple[str, dict[str, Any], Path]] = []
    for path in paths:
        try:
            data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        ident = data.get("record_id") or data.get("commit") or str(path)
        entries.append((str(ident), data, path))
    return entries


def select_most_recent(paths: Sequence[Path]) -> Path:
    """Return the pinned head, or its single strictly newer naming successor.

    A single record is returned before any pin lookup. With two or more records
    the head starts at ``SELECTION_BASE_HEADS``. Another record is a successor
    only when ``supersedes`` is that head's identifier and ``created_at``,
    compared as a string, is strictly greater. Two successors is an error.
    """
    if len(paths) == 1:
        return paths[0]
    entries = _load_entries(paths)
    task_ids: set[str] = set()
    for _, data, _ in entries:
        task_id = data.get("task_id")
        if isinstance(task_id, str) and task_id:
            task_ids.add(task_id)
    if len(task_ids) != 1:
        raise ValueError("selection base missing")
    task_id = next(iter(task_ids))
    if task_id not in SELECTION_BASE_HEADS:
        raise ValueError("selection base missing")
    by_ident: dict[str, tuple[str, dict[str, Any], Path]] = {}
    for entry in entries:
        if entry[0] not in by_ident:
            by_ident[entry[0]] = entry
    current_ident = SELECTION_BASE_HEADS[task_id]
    if current_ident not in by_ident:
        raise ValueError("selection base record absent")
    while True:
        current = by_ident[current_ident]
        current_created = str(current[1].get("created_at", ""))
        successors: list[tuple[str, dict[str, Any], Path]] = []
        seen: set[str] = set()
        for ident, data, path in entries:
            if ident == current_ident or ident in seen:
                continue
            seen.add(ident)
            supersedes = data.get("supersedes")
            if (
                isinstance(supersedes, str)
                and supersedes == current_ident
                and str(data.get("created_at", "")) > current_created
            ):
                successors.append((ident, data, path))
        if not successors:
            return current[2]
        if len(successors) > 1:
            raise ValueError("more than one valid successor")
        current_ident = successors[0][0]
        if current_ident not in by_ident:
            by_ident[current_ident] = successors[0]


def drift_for_record(root: Path, record_path: Path) -> list[dict[str, Any]]:
    """Return drift findings for the ``inputs`` hashes of one evidence record."""
    record: dict[str, Any] = json.loads(record_path.read_text(encoding="utf-8"))
    task_id = str(record.get("task_id", ""))
    findings: list[dict[str, Any]] = []
    for path_str, recorded in record.get("inputs", {}).items():
        if path_str == "inputs_tree":
            # Tree-level digest, not a per-file hash; per-file hashes are checked below.
            continue
        if not isinstance(recorded, str):
            continue
        file_path = root / path_str
        if not file_path.is_file():
            findings.append(
                {
                    "task_id": task_id,
                    "path": path_str,
                    "recorded_sha256": recorded,
                    "head_sha256": None,
                    "reason": "file missing at HEAD",
                }
            )
            continue
        head_hash = sha256_of(file_path)
        if head_hash != recorded:
            findings.append(
                {
                    "task_id": task_id,
                    "path": path_str,
                    "recorded_sha256": recorded,
                    "head_sha256": head_hash,
                    "reason": "input hash mismatch",
                }
            )
    return findings


def _origin_main_resolves(root: Path) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "origin/main"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def _origin_blob(root: Path, rel: str) -> bytes | None:
    result = subprocess.run(
        ["git", "cat-file", "blob", f"origin/main:{rel}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def _exempt_artefact(rel: str, raw: bytes) -> bool:
    match = _EXEMPT_ARTEFACT.fullmatch(rel)
    if match is None:
        return False
    return match.group(1) == hashlib.sha256(raw).hexdigest()


def _strings_have_workstation_prefix(value: Any) -> bool:
    if isinstance(value, str):
        return any(prefix in value for prefix in _WORKSTATION_PREFIXES)
    if isinstance(value, dict):
        return any(_strings_have_workstation_prefix(item) for item in value.values())
    if isinstance(value, list):
        return any(_strings_have_workstation_prefix(item) for item in value)
    return False


def assurance_prefix_gate(root: Path) -> tuple[str | None, list[dict[str, Any]]]:
    """Reject workstation prefixes in assurance JSON that differs from origin/main.

    Returns ``("assurance base unavailable", [])`` when ``origin/main`` does not
    resolve and at least one assurance JSON exists. No assurance JSON adds nothing.
    """
    assurance = root / "reports" / "assurance"
    if not assurance.is_dir():
        return None, []
    files = sorted(path for path in assurance.rglob("*.json") if path.is_file())
    if not files:
        return None, []
    if not _origin_main_resolves(root):
        return "assurance base unavailable", []
    findings: list[dict[str, Any]] = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        published = _origin_blob(root, rel)
        if published is not None and published == raw:
            continue
        if _exempt_artefact(rel, raw):
            continue
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = None
        if data is not None and _strings_have_workstation_prefix(data):
            findings.append(
                {
                    "task_id": "",
                    "path": rel,
                    "reason": "absolute workstation path in assurance json",
                }
            )
    return None, findings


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

    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "FAIL", "error": f"cannot read state: {exc}"}, indent=2, sort_keys=True))
        return 1

    completed = state.get("completed_evidence_tasks", [])
    records = discover_records(evidence_dir)

    findings: list[dict[str, Any]] = []
    checked_tasks = 0
    checked_inputs = 0
    missing_record_tasks: list[str] = []
    for task_id in sorted(set(completed)):
        if task_id not in records:
            missing_record_tasks.append(task_id)
            continue
        record_path = select_most_recent(records[task_id])
        record = json.loads(record_path.read_text(encoding="utf-8"))
        inputs = record.get("inputs", {})
        checked_inputs += sum(1 for k, v in inputs.items() if k != "inputs_tree" and isinstance(v, str))
        findings.extend(drift_for_record(root, record_path))
        checked_tasks += 1

    for task_id in missing_record_tasks:
        findings.append({"task_id": task_id, "path": None, "reason": "no evidence record found"})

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
