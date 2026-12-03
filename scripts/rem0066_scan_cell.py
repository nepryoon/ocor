#!/usr/bin/env python3
"""SELF-CHECK-CELL-SCAN for OCOR-DEV-REM-0066. Ignores digest fields."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

CHECK_KEYS = {
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
}
REREAD_KEYS = ("strict_decoding", "types_before_conversions", "finite_numbers")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    root = Path(args.root)
    record_path = root / "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    table = record["self_check"]["table"]
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    for index, row in enumerate(table):
        for key in ("file", "function", "paths", "tests", "checks", "rereads_stored_data"):
            if key not in row or row[key] in ("", None, [], {}):
                errors.append(f"row {index} missing {key}")
        tests = row.get("tests") or []
        if not isinstance(tests, list) or not tests:
            errors.append(f"row {index} has no tests")
        for test in tests:
            if not isinstance(test, str) or "::" not in test:
                errors.append(f"row {index} test is not path::function: {test!r}")
            else:
                cited.append(test)
        checks = row.get("checks") or {}
        if set(checks) != CHECK_KEYS:
            errors.append(f"row {index} check keys {sorted(checks)}")
        for name, value in checks.items():
            cells += 1
            if not isinstance(value, str) or not value:
                errors.append(f"row {index} {name} empty")
                continue
            kind = value.split(":", 1)[0]
            if kind not in counts:
                errors.append(f"row {index} {name} kind {kind!r}")
                continue
            counts[kind] += 1
            if kind == "N/A" and (len(value) < 40 or "." not in value):
                errors.append(f"row {index} {name} N/A without a sentence")
            if kind == "FIXED" and "(" not in value:
                errors.append(f"row {index} {name} FIXED does not name a class")
            if row.get("rereads_stored_data") and name in REREAD_KEYS and kind == "N/A":
                errors.append(f"row {index} {name} is N/A on a reread path")
    unique = sorted(set(cited))
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *unique],
        cwd=root,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        errors.append("pytest collect failed: " + (proc.stdout + proc.stderr)[-800:])
    report = {
        "cells": cells,
        "cited_tests": len(unique),
        "collect_exit": proc.returncode,
        "counts": counts,
        "decision": "SELF-CHECK-CELL-SCAN (2026-11-09)",
        "errors": errors,
        "rows": len(table),
        "status": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
