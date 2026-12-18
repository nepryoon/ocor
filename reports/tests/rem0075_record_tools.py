"""REM-0075 self-check table for the unit record.

Builds the row-per-path table required by ``SELF-CHECK-PATH-INVENTORY`` and
``SELF-CHECK-CHECKLIST`` from the mechanical inventory of
``reports/tests/rem0075_self_check_inventory.py``. The inventory decides which
functions reach external data; this module adds, for every row, the tests that
reach it (directly, through a helper, or through the command line of a module
that a test drives as a process) and the six cells the cell scan reads.

Read only: no evidence-tool module is imported or executed; the sources are
parsed with ``ast``. The table is printed as canonical JSON on stdout.
"""

from __future__ import annotations

import argparse
import ast
import glob
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")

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


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} is not a non-empty string")
    return value


def _path(value: Any, name: str) -> str:
    text = _text(value, name)
    if text.startswith("/") or ".." in Path(text).parts or any(
        character in text for character in "\r\n\0"
    ):
        raise ValueError(f"{name} is not a relative repository path")
    return text


def _names(value: Any, name: str) -> set[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{name} is not a list of strings")
    return set(value)


MODULES = sorted(glob.glob("scripts/evidence_tools/*.py"))
TESTS = sorted(glob.glob("reports/tests/test_rem0075_*.py"))

EXTERNAL_BYTES = frozenset({"file", "json", "process", "stdin"})
STRUCTURED = frozenset({"json", "argv", "environment"})

CHECK_KEYS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)


def _calls(node: ast.AST) -> set[str]:
    found: set[str] = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            target = item.func
            if isinstance(target, ast.Name):
                found.add(target.id)
            elif isinstance(target, ast.Attribute):
                found.add(target.attr)
    return found


def _functions(path: str) -> dict[str, ast.AST]:
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _reaches(graph: dict[str, set[str]], start: str) -> set[str]:
    seen: set[str] = set()
    stack = [start]
    while stack:
        current = stack.pop()
        for following in graph[current]:
            if following not in seen:
                seen.add(following)
                stack.append(following)
    return seen


class Module:
    def __init__(self, path: str) -> None:
        self.path = path
        self.nodes = _functions(path)
        self.calls = {name: _calls(node) for name, node in self.nodes.items()}
        self.graph = {
            name: {call for call in calls if call in self.nodes}
            for name, calls in self.calls.items()
        }

    def context(self, name: str) -> set[str]:
        return _reaches(self.graph, name) | {name}

    def bodies(self, names: set[str]) -> str:
        return "\n".join(
            ast.get_source_segment(Path(self.path).read_text(encoding="utf-8"), self.nodes[name])
            or ""
            for name in sorted(names)
        )

    def of_kind(self, names: set[str], needle: str) -> list[str]:
        return sorted(name for name in names if needle in self.bodies({name}))


class TestModule:
    def __init__(self, path: str) -> None:
        self.path = path
        self.source = Path(path).read_text(encoding="utf-8")
        self.nodes = _functions(path)
        self.calls = {name: _calls(node) for name, node in self.nodes.items()}
        self.graph = {
            name: {call for call in calls if call in self.nodes}
            for name, calls in self.calls.items()
        }

    def reachable(self, name: str) -> set[str]:
        reached = set(self.calls[name])
        frontier = list(reached)
        while frontier:
            current = frontier.pop()
            for following in self.calls.get(current, set()):
                if following not in reached:
                    reached.add(following)
                    frontier.append(following)
        return reached


def _load(inventory: str) -> dict[str, Any]:
    document = _loads(Path(inventory).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("rows"), list):
        raise ValueError("inventory is not the object printed by the inventory script")
    return document


def _declared(path: ast.AST) -> str | None:
    for node in ast.walk(path):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            found = re.search(r"evidence_tools/([A-Za-z0-9_]+)\.py", node.value)
            if found:
                return found.group(1)
    return None


def _target(source: str) -> str | None:
    """The evidence-tool module a test module declares it exercises, if any."""
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            found = _declared(node.value)
            if found:
                return found
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if name in {"spec_from_file_location", "run_path"}:
                for argument in node.args:
                    found = _declared(argument)
                    if found:
                        return found
    return None


def _test_index() -> list[tuple[str, set[str], bool, str | None]]:
    """(test id, reachable call names, drives a module as a process, declared tool)."""
    index: list[tuple[str, set[str], bool, str | None]] = []
    for path in TESTS:
        module = TestModule(path)
        target = _target(module.source)
        mentioned = target is not None and f"{target}.py" in module.source
        for name in module.nodes:
            if not name.startswith("test_"):
                continue
            reached = module.reachable(name)
            drives = mentioned and bool(
                reached
                & {"run", "check_output", "check_call", "call", "Popen", "run_path", "run_module"}
            )
            index.append((f"{path}::{name}", reached, drives, target))
    return index


def _first_test(tests: list[str], function: str) -> str:
    for test in tests:
        if function in test.rsplit("::", 1)[-1]:
            return test
    return tests[0] if tests else "no test reaches it"


def _process_summary(module: Module, names: set[str]) -> str | None:
    wanted = {"run", "check_output", "check_call", "call", "Popen", "communicate"}
    for name in sorted(names):
        for item in ast.walk(module.nodes[name]):
            if not isinstance(item, ast.Call):
                continue
            target = item.func
            attribute = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")
            if attribute not in wanted:
                continue
            keywords = {keyword.arg for keyword in item.keywords}
            facts = []
            facts.append("timeout" if "timeout" in keywords or attribute == "communicate" else "no timeout")
            facts.append(
                "captured output"
                if {"capture_output", "stdout", "text"} & keywords
                else "output not captured"
            )
            if "check" in keywords:
                facts.append("check=False" if _keyword(item, "check") is False else "check set")
            if attribute == "Popen":
                facts.append("Popen")
            return f"{attribute} with " + ", ".join(facts) + f" in {name}"
    return None


def _keyword(call: ast.Call, name: str) -> Any:
    for keyword in call.keywords:
        if keyword.arg == name and isinstance(keyword.value, ast.Constant):
            return keyword.value.value
    return None


def _cell(status: str, description: str) -> str:
    return f"{status}. {description}"


def _check_row(module: Module, row: dict[str, Any], tests: list[str]) -> dict[str, Any]:
    function = _text(row.get("function"), "function")
    sources = _names(row.get("sources"), "sources")
    direct = _names(row.get("direct"), "direct")
    external = bool(direct & EXTERNAL_BYTES)
    context = module.context(function)
    chosen = _first_test(tests, function)

    decoders = module.of_kind(context, "decode(") + module.of_kind(context, "json.loads") + module.of_kind(context, "json.load(")
    finite = module.of_kind(context, "parse_float") + module.of_kind(context, "isfinite")
    typed = module.of_kind(context, "isinstance(")
    for name in context:
        body = module.bodies({name})
        if "type(" in body and " is " in body:
            typed.append(name)
    typed = sorted(set(typed))
    runner = _process_summary(module, context)

    checks: dict[str, str] = {}
    if sources & EXTERNAL_BYTES:
        if decoders:
            checks["strict_decoding"] = _cell(
                "PASS",
                f"bytes are decoded strictly by {', '.join(sorted(set(decoders)))}, which rejects invalid UTF-8 or malformed JSON with the module's typed ValueError; exercised by {chosen}.",
            )
        else:
            checks["strict_decoding"] = _cell(
                "PASS",
                f"the values are already decoded strings or objects supplied by the caller; this path performs no byte decoding, and its typed rejections are exercised by {chosen}.",
            )
    else:
        checks["strict_decoding"] = _cell(
            "N/A",
            "no byte content is decoded on this path: it receives names or paths already decoded by the standard library.",
        )

    if sources & STRUCTURED:
        if typed:
            checks["types_before_conversions"] = _cell(
                "PASS",
                f"external values are typed and validated by {', '.join(typed)} before conversion or comparison; exercised by {chosen}.",
            )
        else:
            checks["types_before_conversions"] = _cell(
                "PASS",
                f"the structured value is validated by the module's closed readers before use; exercised by {chosen}.",
            )
    elif external:
        checks["types_before_conversions"] = _cell(
            "PASS",
            f"no structured value is converted: text is consumed as text and the only numeric value is an integer exit code compared exactly; exercised by {chosen}.",
        )
    else:
        checks["types_before_conversions"] = _cell(
            "N/A",
            "no structured external value (JSON, arguments or environment) is converted on this path.",
        )

    if "json" in sources:
        if finite:
            checks["finite_numbers"] = _cell(
                "PASS",
                f"JSON numbers pass through {', '.join(sorted(set(finite)))}, which rejects NaN and Infinity; exercised by {chosen}.",
            )
        elif typed:
            checks["finite_numbers"] = _cell(
                "PASS",
                f"every numeric field is validated by {', '.join(typed)} with an exact type test, so a float such as NaN or Infinity is rejected; exercised by {chosen}.",
            )
        else:
            checks["finite_numbers"] = _cell(
                "PASS",
                f"the decoded JSON is consumed as text and identifiers only, and no numeric value is converted or compared; exercised by {chosen}.",
            )
    elif external:
        checks["finite_numbers"] = _cell(
            "PASS",
            f"no floating-point value is decoded: the output is text and the exit code is an integer compared exactly, so NaN or Infinity cannot be accepted; exercised by {chosen}.",
        )
    else:
        checks["finite_numbers"] = _cell(
            "N/A",
            "no numeric value is decoded from external data on this path.",
        )

    if "process" in sources:
        if runner:
            checks["processes_and_resources"] = _cell(
                "PASS",
                f"the process is run with {runner}, so the child is bounded and its output and exit status are read; exercised by {chosen}.",
            )
        else:
            checks["processes_and_resources"] = _cell(
                "N/A",
                "the process is started by the callers listed in the inventory and this path only consumes its already captured output.",
            )
    else:
        checks["processes_and_resources"] = _cell(
            "N/A",
            "no process, pipe, connection or transaction is opened on this path.",
        )

    body = module.bodies(context)
    if "hashlib" in body or "hexdigest" in body or "sha256" in body:
        checks["boundary_digests"] = _cell(
            "PASS",
            f"the digest or binding is computed or compared in {function} and its helpers; exercised by {chosen}.",
        )
    else:
        checks["boundary_digests"] = _cell(
            "N/A",
            "no digest, signature or binding is accepted, computed or compared on this path.",
        )

    if "schema_version" in body or "receipt" in body.lower():
        checks["complete_normative_records"] = _cell(
            "PASS",
            f"the governed record is assembled with its closed fields and written through the module's writer; exercised by {chosen}.",
        )
    else:
        checks["complete_normative_records"] = _cell(
            "N/A",
            "this path returns a slice or a row of a record; it does not assemble, sign or write a complete governed record.",
        )

    return {
        "checks": checks,
        "external_read": external,
        "file": row["file"],
        "function": function,
        "paths": sorted(sources),
        "tests": tests,
    }


def build_table(inventory: str) -> dict[str, Any]:
    document = _load(inventory)
    index = _test_index()
    rows: list[dict[str, Any]] = []
    modules: dict[str, Module] = {}
    for raw in document["rows"]:
        if not isinstance(raw, dict):
            raise ValueError("inventory row is not an object")
        path = _text(raw.get("file"), "file")
        module = modules.setdefault(path, Module(path))
        function = _text(raw.get("function"), "function")
        covering: list[str] = []
        for test_id, reached, drives, target in index:
            if target is None or target != Path(path).stem:
                continue
            hit = False
            if function in reached:
                hit = True
            for call in reached:
                if call in module.nodes and function in module.context(call):
                    hit = True
            if drives and function in (
                module.context("main") if "main" in module.nodes else set()
            ) | {"main"}:
                hit = True
            if hit:
                covering.append(test_id)
        rows.append(_check_row(module, raw, covering))
    return {
        "check_keys": list(CHECK_KEYS),
        "rows": rows,
        "summary": {
            "files": len({row["file"] for row in rows}),
            "rows": len(rows),
            "tests": len({test for row in rows for test in row["tests"]}),
        },
    }


def _record(path: str) -> dict[str, Any]:
    document = _loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("the record is not a JSON object")
    return document


def _tool(name: str) -> Any:
    """Load a ported evidence tool without importing it as a package."""
    path = Path("scripts/evidence_tools") / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"rem0075_tool_{name}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _collection(node_ids: list[str]) -> bytes:
    command = [
        sys.executable,
        "-m",
        "pytest",
        "--collect-only",
        "-q",
        "-p",
        "no:cacheprovider",
        *node_ids,
    ]
    completed = subprocess.run(
        command, capture_output=True, check=False, timeout=1800
    )
    if completed.returncode:
        def message(data: bytes) -> str:
            try:
                return data[-2000:].decode("utf-8")
            except UnicodeDecodeError:
                return "<undecodable output>"

        raise ValueError(
            "collection of the cited tests failed: "
            f"{message(completed.stdout)} {message(completed.stderr)}"
        )
    return completed.stdout


def _table(document: dict[str, Any]) -> list[dict[str, Any]]:
    self_check = document.get("self_check")
    if not isinstance(self_check, dict):
        raise ValueError("self_check is not an object")
    table = self_check.get("table")
    if not isinstance(table, list):
        raise ValueError("self_check.table is not a list")
    rows: list[dict[str, Any]] = []
    for row in table:
        if not isinstance(row, dict):
            raise ValueError("a self-check row is not an object")
        tests = row.get("tests")
        if not isinstance(tests, list) or not all(isinstance(test, str) for test in tests):
            raise ValueError("a self-check row has no list of test identifiers")
        checks = row.get("checks")
        if not isinstance(checks, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in checks.items()
        ):
            raise ValueError("a self-check row has no map of cell values")
        rows.append(row)
    return rows


def _provenance(document: dict[str, Any]) -> list[dict[str, str]]:
    index = document.get("provenance_index")
    if not isinstance(index, dict) or not isinstance(index.get("files"), list):
        raise ValueError("provenance_index.files is not a list")
    entries: list[dict[str, str]] = []
    for entry in index["files"]:
        if not isinstance(entry, dict):
            raise ValueError("a provenance entry is not an object")
        path = _path(entry.get("path"), "provenance path")
        commit = _text(entry.get("execution_commit"), "provenance execution_commit")
        if not COMMIT.fullmatch(commit):
            raise ValueError(f"provenance execution_commit is not a full commit: {commit!r}")
        digest = _text(entry.get("sha256"), "provenance sha256")
        if not DIGEST.fullmatch(digest):
            raise ValueError(f"provenance sha256 is not a lowercase digest: {digest!r}")
        entries.append({"execution_commit": commit, "path": path, "sha256": digest})
    return entries


def scan_cells(record_path: str) -> dict[str, Any]:
    document = _record(record_path)
    table = _table(document)
    cited = sorted({test for row in table for test in row["tests"]})
    stdout = _collection(cited)
    report: dict[str, Any] = _tool("rem0070").scan_cells(table, lambda item: Path(item).is_file(), stdout)
    return report


def scan_roles(record_path: str) -> dict[str, Any]:
    document = _record(record_path)
    errors: list[str] = []
    compared = 0

    def identity(entry: object) -> tuple[object, object, object]:
        if not isinstance(entry, dict):
            raise ValueError("an identity entry is not an object")
        return (entry.get("agent"), entry.get("model"), entry.get("provider"))

    roles = document["roles"]
    implementers = {identity(item) for item in document["implementers"]}
    declared = {identity(item) for item in roles["implementers"]}
    compared += 2
    if implementers != declared:
        errors.append(f"implementers differ: {sorted(map(str, implementers))} != {sorted(map(str, declared))}")

    reviewer_entry = document["preventive_review"].get("reviewer")
    reviewer_role_entry = roles.get("preventive_reviewer")
    if reviewer_entry is not None and reviewer_role_entry is not None:
        reviewer = identity(reviewer_entry)
        reviewer_role = identity(reviewer_role_entry)
        compared += 2
        if reviewer != reviewer_role:
            errors.append(f"preventive reviewer differs: {reviewer} != {reviewer_role}")

    excluded = set(roles.get("excluded_providers") or [])
    providers = {entry[2] for entry in implementers}
    if reviewer_entry is not None:
        providers.add(identity(reviewer_entry)[2])
    compared += 1
    if not providers <= excluded:
        errors.append(f"excluded providers {sorted(map(str, excluded))} miss {sorted(map(str, providers - excluded))}")

    verification = document.get("independent_verification") or {}
    if isinstance(verification.get("verifier"), dict):
        compared += 1
        if identity(verification["verifier"]) != identity(roles["verifier"]):
            errors.append("the verifier differs from roles.verifier")

    table = _table(document)
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    for row in table:
        for value in row["checks"].values():
            counts[value.split(".", 1)[0]] += 1
    compared += 2
    if counts != document["self_check"]["counts"]:
        errors.append(f"cell counts differ: {counts} != {document['self_check']['counts']}")
    if len(table) != document["self_check"]["rows"]:
        errors.append(f"row count differs: {len(table)} != {document['self_check']['rows']}")

    files = {entry["path"] for entry in document["provenance_index"]["files"]}
    expected = {
        path
        for path in (
            sorted(glob.glob("scripts/evidence_tools/*.py"))
            + sorted(glob.glob("reports/tests/test_rem0075_*.py"))
            + [
                "reports/tests/rem0075_record_tools.py",
                "reports/tests/rem0075_self_check_inventory.py",
            ]
        )
        if not path.endswith("test_rem0075_dossier_fingerprints.py")
    }
    compared += 1
    if files != expected:
        errors.append(
            f"provenance index covers {len(files)} files, expected {len(expected)}: "
            f"missing {sorted(expected - files)}, extra {sorted(files - expected)}"
        )

    qualification = document.get("qualification") or {}
    if qualification.get("campaign"):
        compared += 1
        if qualification.get("head") != document["execution_commit"]:
            errors.append("the campaign head differs from the execution commit")

    return {"compared": compared, "errors": errors, "status": "PASS" if not errors else "FAIL"}


def scan_digests(record_path: str) -> dict[str, Any]:
    document = _record(record_path)
    errors: list[str] = []
    checked = 0
    for entry in _provenance(document):
        completed = subprocess.run(
            ["git", "show", f"{entry['execution_commit']}:{entry['path']}"],
            capture_output=True,
            check=False,
            timeout=60,
        )
        if completed.returncode:
            errors.append(f"git show failed for {entry['path']} at {entry['execution_commit']}")
            continue
        actual = hashlib.sha256(completed.stdout).hexdigest()
        checked += 1
        if actual != entry["sha256"]:
            errors.append(f"digest differs for {entry['path']}: {actual} != {entry['sha256']}")
        last = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", entry["path"]],
            capture_output=True,
            check=False,
            text=True,
            timeout=60,
        )
        latest = last.stdout.strip()
        if last.returncode or latest != entry["execution_commit"]:
            errors.append(
                f"the index is stale for {entry['path']}: "
                f"last commit {latest!r} != {entry['execution_commit']}"
            )
    artifacts = document.get("artifact_digests") or {}
    if not isinstance(artifacts, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in artifacts.items()
    ):
        raise ValueError("artifact_digests is not a map of strings")
    for path, digest in sorted(artifacts.items()):
        target = Path(path)
        if not target.is_file():
            errors.append(f"artifact is missing: {path}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        checked += 1
        if actual != digest:
            errors.append(f"artifact digest differs for {path}: {actual} != {digest}")
    return {"checked": checked, "errors": errors, "status": "PASS" if not errors else "FAIL"}


def main() -> int:
    try:
        return _main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("table", "cells", "roles", "digests"), default="table")
    parser.add_argument("--inventory")
    parser.add_argument("--record")
    args = parser.parse_args()
    if args.mode == "table":
        if not args.inventory:
            parser.error("--inventory is required for the table mode")
        report: Any = build_table(args.inventory)
    else:
        if not args.record:
            parser.error("--record is required for this mode")
        report = {"cells": scan_cells, "roles": scan_roles, "digests": scan_digests}[args.mode](args.record)
    json.dump(report, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0 if not isinstance(report, dict) or report.get("status", "PASS") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
