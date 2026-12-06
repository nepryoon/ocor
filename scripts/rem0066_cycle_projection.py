#!/usr/bin/env python3
"""Projection check for the OCOR-DEV-REM-0066 current cycle.

This is not a scanner. The scanners do not import it and do not open the
historical record. The check fails when the archive is not the manifest plus
the appended history.
"""

from __future__ import annotations

import json
from pathlib import Path

MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARCHIVE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"


def projection_failures(root: Path) -> list[str]:
    """Return reasons the archive is not the manifest plus appended history."""
    try:
        manifest = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))
        archive = json.loads((root / ARCHIVE_REL).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"unreadable:{exc.__class__.__name__}"]
    if not isinstance(manifest, dict) or not isinstance(archive, dict):
        return ["root type"]
    failures: list[str] = []
    if set(archive) != {"current", "history"}:
        failures.append("archive keys")
    if archive.get("current") != manifest:
        failures.append("current differs from the manifest")
    history = archive.get("history")
    if not isinstance(history, list) or not history:
        failures.append("history missing")
    elif any(not isinstance(item, dict) for item in history):
        failures.append("history item")
    return failures


def main() -> int:
    failures = projection_failures(Path("."))
    print(json.dumps({"failures": failures, "status": "PASS" if not failures else "FAIL"}, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
