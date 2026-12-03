#!/usr/bin/env python3
"""SELF-CHECK-PATH-INVENTORY check for OCOR-DEV-REM-0066. Ignores digest fields."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
from pathlib import Path

ROOT = Path()
RECORD = Path()


def functions(rel: str) -> list[str]:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            found.append(node.name)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    found.append(f"{node.name}.{item.name}")
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    global ROOT, RECORD
    ROOT = Path(args.root)
    RECORD = ROOT / "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    inventory = record["path_inventory"]
    errors: list[str] = []
    examined = {
        "scripts/classify_pull_request_ci_route.py": functions("scripts/classify_pull_request_ci_route.py"),
        "scripts/run_state_only_ci_path.py": functions("scripts/run_state_only_ci_path.py"),
        "scripts/validate_decision_request_format.py": functions(
            "scripts/validate_decision_request_format.py"
        ),
        "scripts/validate_evidence_input_drift.py": functions(
            "scripts/validate_evidence_input_drift.py"
        ),
        "reports/tests/conftest.py": functions("reports/tests/conftest.py"),
    }
    if inventory["functions_by_file"] != examined:
        errors.append("functions_by_file differs from the syntax trees")
    total = sum(len(names) for names in examined.values())
    if inventory["functions_examined"] != total:
        errors.append(f"functions_examined {inventory['functions_examined']} != {total}")
    change_set = subprocess.check_output(
        ["git", "-C", str(ROOT), "diff", "--name-only", inventory["base"], inventory["execution_commit"]],
        text=True,
    ).splitlines()
    if inventory["change_set"] != change_set:
        errors.append("change_set differs from git diff")
    rows: dict[str, int] = {}
    for row in record["self_check"]["table"]:
        rows[row["file"]] = rows.get(row["file"], 0) + 1
    if inventory["rows_by_file"] != rows:
        errors.append("rows_by_file differs from the table")
    covered = set(rows) | set(inventory["files_without_rows"])
    missing = [path for path in change_set if path not in covered]
    if missing:
        errors.append(f"change set files without a row or a reason: {missing}")
    report = {
        "change_set_files": len(change_set),
        "decision": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
        "errors": errors,
        "functions_examined": total,
        "status": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
