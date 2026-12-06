#!/usr/bin/env python3
"""Checks for the OCOR-DEV-REM-0066 current-cycle manifest.

The three scanners call this module. It never opens the historical assurance
record. A path other than the manifest is rejected before any read.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypeGuard

MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARTEFACT_DIR = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
_HEX = "0123456789abcdef"
PASS = {"code": None, "status": "PASS"}
NOT_READY = {"code": None, "status": "NOT_READY"}


def fail(code: str) -> dict[str, Any]:
    return {"code": code, "status": "FAIL"}


def exit_code(result: dict[str, Any]) -> int:
    if result["status"] == "PASS":
        return 0
    if result["status"] == "NOT_READY":
        return 2
    return 1


def evaluate(kind: str, manifest_rel: str, root: Path) -> dict[str, Any]:
    """Return the scanner result for one manifest path. Do not read other paths."""
    if manifest_rel != MANIFEST_REL:
        return fail("HISTORICAL_CYCLE_REJECTED")
    try:
        document = json.loads((root / manifest_rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return fail("CYCLE_ID_ABSENT")
    if not isinstance(document, dict):
        return fail("CYCLE_ID_ABSENT")
    cycle_id = document.get("cycle_id")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        return fail("CYCLE_ID_ABSENT")
    commit = document.get("qualifying_commit")
    if not _is_commit(commit):
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    if kind in ("cell", "path"):
        return _scan(kind, document, commit, root)
    if kind == "roles":
        return _roles(document, commit, root)
    return fail("HISTORICAL_CYCLE_REJECTED")


def _is_commit(value: Any) -> TypeGuard[str]:
    return (
        isinstance(value, str)
        and len(value) == 40
        and all(character in _HEX for character in value)
    )


def _is_digest(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in _HEX for character in value)
    )


def _blob(digest: Any, commit: str, root: Path) -> dict[str, Any]:
    if isinstance(digest, str) and ("/home/" in digest or "/tmp/" in digest):
        return fail("ARTEFACT_ABSENT")
    if not _is_digest(digest):
        return fail("ARTEFACT_ABSENT")
    path = root / ARTEFACT_DIR / f"{digest}.json"
    try:
        blob = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return fail("ARTEFACT_ABSENT")
    if isinstance(blob, str) and ("/home/" in blob or "/tmp/" in blob):
        return fail("ARTEFACT_ABSENT")
    subject = blob.get("scanned_head") if isinstance(blob, dict) else None
    if subject != commit:
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    return dict(PASS)


def _scan(kind: str, document: dict[str, Any], commit: str, root: Path) -> dict[str, Any]:
    key = "cell_scan" if kind == "cell" else "path_scan"
    scan = document.get(key)
    if scan is None:
        return dict(NOT_READY)
    if not isinstance(scan, dict) or scan.get("scanned_head") != commit:
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    return _blob(scan.get("stdout_sha256"), commit, root)


def _roles(document: dict[str, Any], commit: str, root: Path) -> dict[str, Any]:
    review = document.get("review")
    if review is None:
        return dict(NOT_READY)
    if not isinstance(review, dict):
        return fail("REVIEWED_HEAD_MISMATCH")
    if review.get("reviewed_head") != commit:
        return fail("REVIEWED_HEAD_MISMATCH")
    for key in ("pre_campaign_gate", "full_campaign", "distinct_check"):
        step = document.get(key)
        if step is None:
            return dict(NOT_READY)
        if not isinstance(step, dict) or step.get("head") != commit:
            return fail("REVIEWED_HEAD_MISMATCH")
    return _blob(review.get("outcome_sha256"), commit, root)
