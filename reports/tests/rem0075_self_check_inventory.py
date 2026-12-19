"""Inventory of external-data paths for the REM-0075 self-check table.

Mechanical, read-only: parses the changed evidence-tool modules and their
tests with the standard library and reports, per function, which external
data sources it reaches directly or through local calls, and which test
functions mention it. No module is imported or executed.
"""

from __future__ import annotations

import argparse
import ast
import glob
import json
from pathlib import Path
from typing import Any, cast

MODULES = sorted(glob.glob("scripts/evidence_tools/*.py"))

SOURCE_CALLS: dict[str, str] = {
    "open": "file",
    "read_text": "file",
    "read_bytes": "file",
    "readlines": "file",
    "load": "json",
    "loads": "json",
    "loads_env": "json",
    "run": "process",
    "check_output": "process",
    "check_call": "process",
    "call": "process",
    "Popen": "process",
    "urlopen": "network",
    "getenv": "environment",
    "listdir": "filesystem-listing",
    "walk": "filesystem-listing",
    "scandir": "filesystem-listing",
    "glob": "filesystem-listing",
    "rglob": "filesystem-listing",
    "iterdir": "filesystem-listing",
    "input": "stdin",
}

ATTR_OWNERS = {
    "json": "json",
    "subprocess": "process",
    "urllib": "network",
    "os": "environment",
}


def dotted(node: ast.AST) -> str:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def direct_sources(fn: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            name = dotted(node.func)
            short = name.rsplit(".", 1)[-1]
            owner = name.split(".", 1)[0] if "." in name else ""
            if short in SOURCE_CALLS and (
                owner in ATTR_OWNERS
                and ATTR_OWNERS[owner] == SOURCE_CALLS[short]
                or not owner
            ):
                found.add(SOURCE_CALLS[short])
        elif isinstance(node, ast.Attribute):
            name = dotted(node)
            if name in {"sys.stdin"}:
                found.add("stdin")
            elif name == "sys.argv":
                found.add("argv")
    return found


def called_names(fn: ast.AST) -> set[str]:
    out: set[str] = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            name = dotted(node.func)
            out.add(name)
            out.add(name.rsplit(".", 1)[-1])
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    functions: dict[str, dict[str, Any]] = {}
    for path in MODULES:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                key = f"{path}::{node.name}"
                functions[key] = {
                    "file": path,
                    "function": node.name,
                    "lineno": node.lineno,
                    "direct": sorted(direct_sources(node)),
                    "inherited": [],
                    "calls": sorted(called_names(node)),
                }

    by_short: dict[str, list[str]] = {}
    for key, entry in functions.items():
        by_short.setdefault(str(entry["function"]), []).append(key)

    changed = True
    while changed:
        changed = False
        for entry in functions.values():
            reached: set[str] = set(cast(list[str], entry["inherited"]))
            for name in cast(list[str], entry["calls"]):
                for key in by_short.get(name, []):
                    reached.update(cast(list[str], functions[key]["direct"]))
                    reached.update(cast(list[str], functions[key]["inherited"]))
            if not reached <= set(cast(list[str], entry["inherited"])):
                entry["inherited"] = sorted(reached)
                changed = True

    tests: dict[str, list[str]] = {}
    for path in sorted(glob.glob("reports/tests/test_rem0075_*.py")):
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                text = (
                    ast.get_source_segment(Path(path).read_text(encoding="utf-8"), node)
                    or ""
                )
                for key, entry in functions.items():
                    name = str(entry["function"])
                    if len(name) > 3 and name in text:
                        tests.setdefault(key, []).append(f"{path}::{node.name}")

    rows: list[dict[str, Any]] = []
    for key in sorted(functions):
        entry = functions[key]
        sources = sorted(
            set(cast(list[str], entry["direct"]))
            | set(cast(list[str], entry["inherited"]))
        )
        if not sources:
            continue
        rows.append(
            {
                "file": entry["file"],
                "function": entry["function"],
                "lineno": entry["lineno"],
                "sources": sources,
                "direct": entry["direct"],
                "tests": sorted(set(tests.get(key, []))),
            }
        )

    summary = {
        "modules": MODULES,
        "functions": len(functions),
        "paths": len(rows),
        "by_source": {
            source: sum(1 for row in rows if source in cast(list[str], row["sources"]))
            for source in sorted({s for row in rows for s in row["sources"]})
        },
        "paths_without_test": [
            f"{row['file']}::{row['function']}" for row in rows if not row["tests"]
        ],
    }
    payload = {"summary": summary, "rows": rows}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
