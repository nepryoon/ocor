#!/usr/bin/env python3
"""Fail-closed validator: evidence input hashes must match the current HEAD.

For each task in ``completed_evidence_tasks`` (``reports/development/EXECUTION_STATE.json``)
the per-file ``inputs`` hashes of its admitted current evidence record must equal the
SHA-256 of the referenced files at the checked-out HEAD. Any drift — a recorded
hash that no longer matches the file, or a referenced file that no longer exists —
is a blocking finding: a sealed evidence record whose inputs no longer describe the
code it was produced from is no longer a faithful witness.

This validator never modifies a record and never converts a mismatch into PASS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import validate_current_evidence_head as current_evidence
elif __package__:
    from scripts import validate_current_evidence_head as current_evidence
else:
    import validate_current_evidence_head as current_evidence

# Directories under reports/evidence that hold non-qualifying or historical records;
# they are not the canonical evidence for a completed task.
_EXCLUDED_PARTS = {"blockers", "local-gates"}


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def discover_records(evidence_dir: Path) -> dict[str, list[Path]]:
    """Index evidence records by ``task_id`` for historical inventories."""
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


def select_most_recent(paths: Sequence[Path]) -> Path:
    """Return the historical inventory selection for a task.

    With a single record it is returned as-is. When R3(b) introduces
    re-qualification records, a record whose ``supersedes`` field references the
    identifier of another record supersedes it; the most recent record is the one
    that is not referenced by any ``supersedes`` value. Records lacking an explicit
    identifier fall back to their path so the selection stays deterministic.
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


def _input_findings(root: Path, head: current_evidence.CurrentHead) -> tuple[int, list[dict[str, Any]]]:
    record = head.record
    payload = json.loads(record.raw.decode("utf-8"))
    inputs = payload.get("inputs", {})
    if not isinstance(inputs, dict):
        return 0, [{"task_id": record.task_id, "path": record.path, "reason": "invalid inputs mapping"}]

    checked = 0
    findings: list[dict[str, Any]] = []
    for path, digest in inputs.items():
        if path == "inputs_tree":
            continue
        # ``checked_inputs`` has historically counted string-valued file pins.
        checked += isinstance(digest, str)
        head_hash = None
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            reason: str | None = "invalid input SHA-256"
        else:
            head_hash, reason = _compare_input(root, path, digest)
        if reason is not None:
            findings.append({
                "task_id": record.task_id,
                "path": path,
                "recorded_sha256": digest if isinstance(digest, str) else None,
                "head_sha256": head_hash,
                "reason": reason,
            })
    return checked, findings


def _compare_input(root: Path, path: str, expected: str) -> tuple[str | None, str | None]:
    relative = PurePosixPath(path)
    if not relative.parts or relative.is_absolute() or ".." in relative.parts or relative.as_posix() != path:
        return None, "invalid input path"
    file = root / path
    try:
        if not stat.S_ISREG(file.stat().st_mode):
            return None, "file missing at HEAD"
        observed = sha256_of(file)
    except (FileNotFoundError, NotADirectoryError):
        return None, "file missing at HEAD"
    except (OSError, ValueError):
        return None, "cannot read input at HEAD"
    return observed, None if observed == expected else "input hash mismatch"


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
    store = current_evidence.Store(root, None, state_path=args.state, evidence_dir=args.evidence_dir)
    selected, rejected = current_evidence.select_current_heads(store)
    findings: list[dict[str, Any]] = [
        {"task_id": finding["task_id"], "path": None, "reason": finding["code"]}
        for finding in rejected
    ]
    checked_inputs = 0
    for head in selected.values():
        checked, input_findings = _input_findings(root, head)
        checked_inputs += checked
        findings.extend(input_findings)

    drifted_tasks = sorted({str(f["task_id"]) for f in findings})
    payload = {
        "status": "PASS" if not findings else "FAIL",
        "checked_tasks": len(selected),
        "checked_inputs": checked_inputs,
        "drifted_inputs": len(findings),
        "drifted_tasks": drifted_tasks,
        "findings": findings,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
