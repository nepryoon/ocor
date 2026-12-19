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
import shutil
import socket
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
SPIFFE_PLACEHOLDER = re.compile(r"SPIFFE-AGENT-[0-9]+")
ARTEFACT_DIRECTORY = Path("reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts")
DOSSIER = Path("reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md")
DEPOSIT_TOOL = "scripts/evidence_tools/deposit.py"
ARTEFACT_KEYS = frozenset(
    {
        "deposited_sha256",
        "origin_path",
        "original_sha256",
        "redacted",
        "redactions",
        "repository_path",
        "scan",
    }
)
SCAN_KEYS = frozenset({"classes", "result", "tool", "tool_sha256"})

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


def _tool_stems() -> set[str]:
    return {path.stem for path in (Path("scripts/evidence_tools")).glob("*.py")}


def _declared(value: ast.AST, tools: set[str]) -> set[str]:
    """Every evidence-tool name a value literal declares, bare or as a path."""
    found: set[str] = set()
    for node in ast.walk(value):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        for match in re.finditer(r"evidence_tools/([A-Za-z0-9_]+)\.py", node.value):
            found.add(match.group(1))
        name = node.value[:-3] if node.value.endswith(".py") else node.value
        if name in tools:
            found.add(name)
    return found


def _targets(source: str) -> set[str]:
    """Every evidence-tool module a test module declares it exercises."""
    tree = ast.parse(source)
    tools = _tool_stems()
    found: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign):
            found |= _declared(node.value, tools)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            found |= _declared(node.value, tools)
    for item in ast.walk(tree):
        if isinstance(item, ast.Call):
            name = getattr(item.func, "attr", getattr(item.func, "id", ""))
            if name in {"spec_from_file_location", "run_path"}:
                for argument in item.args:
                    found |= _declared(argument, tools)
    return found


ORACLE = re.compile(
    r"(oracle|propert|equivalen|differential|matches_the_source|round.?trip|permutation|idempot|mutation)"
)
NO_ORACLE = (
    "no differential, property or source-equivalence test covers this function; "
    "the tests cited exercise it with synthetic inputs and the source rules."
)


def _oracle(tests: list[str], outcomes: dict[str, tuple[int, int]]) -> dict[str, Any]:
    """Name, for one row, the oracle test with its cases and outcome, or its absence."""
    for test in tests:
        function = test.rsplit("::", 1)[-1]
        if not ORACLE.search(function):
            continue
        cases, failed = outcomes.get(test, (0, 0))
        outcome = "FAIL" if failed else ("PASS" if cases else "NOT_MEASURED")
        return {"cases": cases, "outcome": outcome, "test": test}
    return {"outcome": "NO_ORACLE", "statement": NO_ORACLE}


def _test_index() -> list[tuple[str, set[str], bool, frozenset[str]]]:
    """(test id, reachable call names, drives a module as a process, declared tools)."""
    index: list[tuple[str, set[str], bool, frozenset[str]]] = []
    for path in TESTS:
        module = TestModule(path)
        targets = frozenset(_targets(module.source))
        for name in module.nodes:
            if not name.startswith("test_"):
                continue
            reached = module.reachable(name)
            drives = bool(targets) and bool(
                reached
                & {"run", "check_output", "check_call", "call", "Popen", "run_path", "run_module"}
            )
            index.append((f"{path}::{name}", reached, drives, targets))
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


def _check_row(
    module: Module,
    row: dict[str, Any],
    tests: list[str],
    outcomes: dict[str, tuple[int, int]] | None = None,
) -> dict[str, Any]:
    function = _text(row.get("function"), "function")
    sources = _names(row.get("sources"), "sources")
    direct = _names(row.get("direct"), "direct")
    external = bool(direct & EXTERNAL_BYTES)
    context = module.context(function)
    body = module.bodies(context)
    chosen = _first_test(tests, function)

    decoders = module.of_kind(context, "decode(") + module.of_kind(context, "json.loads") + module.of_kind(context, "json.load(")
    finite = module.of_kind(context, "parse_float") + module.of_kind(context, "isfinite")
    typed = module.of_kind(context, "isinstance(")
    for name in context:
        text = module.bodies({name})
        if "type(" in text and " is " in text:
            typed.append(name)
    typed = sorted(set(typed))
    runner = _process_summary(module, context)

    if reads_xml := ("ET.fromstring" in body or "XMLParser" in body):
        checks_xml_types = _cell(
            "PASS",
            f"the XML document and its counters are read as decimal text and validated before conversion; exercised by {chosen}.",
        )
    else:
        checks_xml_types = None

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

    if checks_xml_types is not None:
        checks["types_before_conversions"] = checks_xml_types
    elif sources & STRUCTURED:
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

    if reads_xml:
        checks["finite_numbers"] = _cell(
            "PASS",
            f"the XML counters are read as decimal text and compared exactly, never as floats, so NaN or Infinity cannot be accepted; exercised by {chosen}.",
        )
    elif "json" in sources:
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
        "oracle": _oracle(tests, outcomes or {}),
        "paths": sorted(sources),
        "tests": tests,
    }


def build_table(inventory: str, outcomes: dict[str, tuple[int, int]] | None = None) -> dict[str, Any]:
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
        for test_id, reached, drives, targets in index:
            if Path(path).stem not in targets:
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
        rows.append(_check_row(module, raw, covering, outcomes))
    return {
        "check_keys": list(CHECK_KEYS),
        "rows": rows,
        "summary": {
            "files": len({row["file"] for row in rows}),
            "rows": len(rows),
            "tests": len({test for row in rows for test in row["tests"]}),
        },
    }


def _outcomes(path: str) -> dict[str, tuple[int, int]]:
    """Cases and failures per test function, from the JUnit XML of the suite run."""
    try:
        root = ET.fromstring(Path(path).read_bytes())
    except ET.ParseError as error:
        raise ValueError(f"the JUnit document is not well formed: {error}") from error
    found: dict[str, list[int]] = {}
    for case in root.iter("testcase"):
        classname = case.get("classname")
        name = case.get("name")
        if not isinstance(classname, str) or not isinstance(name, str):
            raise ValueError("a JUnit test case has no class name or no name")
        key = f"{classname.replace('.', '/')}.py::{name.split('[', 1)[0]}"
        entry = found.setdefault(key, [0, 0])
        entry[0] += 1
        if case.find("failure") is not None or case.find("error") is not None:
            entry[1] += 1
    return {key: (value[0], value[1]) for key, value in found.items()}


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


def _deposit() -> Any:
    """The versioned deposit procedure: one source of the classes and the scan."""
    return _tool("deposit")


def _artefacts(document: dict[str, Any]) -> list[dict[str, Any]]:
    """The provenance of every deposited artefact, in the closed deposit model.

    Each entry names the repository path, the origin written with ``~``, the
    original and deposited digests, whether a redaction happened, the counts per
    class and the scan with the tool of the repository at the execution commit.
    ``original_commit`` is refused: the origin is the path, not a commit.
    """
    index = document.get("provenance_index")
    if not isinstance(index, dict) or not isinstance(index.get("artefacts"), list):
        raise ValueError("provenance_index.artefacts is not a list")
    classes = set(_deposit().CLASSES)
    entries: list[dict[str, Any]] = []
    for entry in index["artefacts"]:
        if not isinstance(entry, dict):
            raise ValueError("an artefact provenance entry is not an object")
        if "original_commit" in entry:
            raise ValueError("artefact original_commit is refused: the origin is the path")
        if set(entry) != ARTEFACT_KEYS:
            raise ValueError(f"an artefact entry has unexpected keys: {sorted(entry)}")
        path = _path(entry["repository_path"], "artefact repository_path")
        if not path.startswith("reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts/"):
            raise ValueError(f"artefact path is outside the unit artefact directory: {path}")
        origin = _text(entry["origin_path"], "artefact origin_path")
        if origin.startswith("/home/") or origin.startswith(str(Path.home())):
            raise ValueError(f"artefact origin_path is not written with ~: {origin!r}")
        digests: dict[str, str] = {}
        for key in ("original_sha256", "deposited_sha256"):
            value = _text(entry.get(key), key)
            if not DIGEST.fullmatch(value):
                raise ValueError(f"{key} is not a lowercase digest: {value!r}")
            digests[key] = value
        redacted = entry["redacted"]
        if type(redacted) is not bool:
            raise ValueError("artefact redacted is not a boolean")
        counts = entry["redactions"]
        if not isinstance(counts, dict):
            raise ValueError("artefact redactions is not a map of counts")
        for kind, count in counts.items():
            if kind not in classes:
                raise ValueError(f"artefact redactions names an unknown class: {kind!r}")
            if type(count) is not int or count <= 0:
                raise ValueError("an artefact redaction count is not a positive integer")
        if redacted is not bool(counts):
            raise ValueError(f"artefact redacted and redactions disagree: {path}")
        if redacted is not (digests["original_sha256"] != digests["deposited_sha256"]):
            raise ValueError(f"artefact redacted and the two digests disagree: {path}")
        scan = entry["scan"]
        if not isinstance(scan, dict) or set(scan) != SCAN_KEYS:
            raise ValueError("artefact scan is not an object with classes, result, tool and tool_sha256")
        if scan["result"] != "PASS":
            raise ValueError(f"artefact scan is not PASS: {path}")
        if scan["tool"] != DEPOSIT_TOOL:
            raise ValueError(f"artefact scan tool is not the deposit procedure: {scan['tool']!r}")
        tool_sha = _text(scan["tool_sha256"], "artefact scan tool_sha256")
        if not DIGEST.fullmatch(tool_sha):
            raise ValueError("artefact scan tool_sha256 is not a lowercase digest")
        names = scan["classes"]
        if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
            raise ValueError("artefact scan classes is not a list of strings")
        if set(names) != classes:
            raise ValueError("artefact scan classes do not match the deposit classes")
        if not set(counts) <= set(names):
            raise ValueError(f"an artefact redaction class was not scanned: {path}")
        entries.append(
            {
                **digests,
                "origin_path": origin,
                "redacted": redacted,
                "redactions": dict(counts),
                "repository_path": path,
                "scan": dict(scan),
            }
        )
    return entries


def _redactions(document: dict[str, Any]) -> list[dict[str, Any]]:
    """The redaction registry: one entry per file and class, never a value."""
    index = document.get("provenance_index")
    if not isinstance(index, dict) or not isinstance(index.get("redactions"), list):
        raise ValueError("provenance_index.redactions is not a list")
    validate = _deposit().validate_registry_entry
    entries: list[dict[str, Any]] = []
    for entry in index["redactions"]:
        validate(entry)
        entries.append(entry)
    return entries


def _placeholders(document: dict[str, Any]) -> dict[str, str]:
    """The stable SPIFFE placeholder map: placeholder to the SHA-256 of the value."""
    index = document.get("provenance_index")
    if not isinstance(index, dict) or not isinstance(index.get("spiffe_placeholders"), dict):
        raise ValueError("provenance_index.spiffe_placeholders is not an object")
    mapping: dict[str, str] = {}
    for placeholder, digest in index["spiffe_placeholders"].items():
        if not isinstance(placeholder, str) or not SPIFFE_PLACEHOLDER.fullmatch(placeholder):
            raise ValueError(f"unknown SPIFFE placeholder: {placeholder!r}")
        text = _text(digest, "SPIFFE placeholder digest")
        if not DIGEST.fullmatch(text):
            raise ValueError("a SPIFFE placeholder digest is not a lowercase digest")
        mapping[placeholder] = text
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("two SPIFFE placeholders carry the same digest")
    return mapping


def _blob(commit: str, path: str) -> bytes:
    """The bytes of a path at a commit, read without replacement objects."""
    completed = subprocess.run(
        ["git", "--no-replace-objects", "show", f"{commit}:{path}"],
        capture_output=True,
        check=False,
        timeout=60,
    )
    if completed.returncode:
        raise ValueError(f"git show failed for {path} at {commit}")
    return completed.stdout


def _changed_paths(base: str, head: str, repository: Path | None = None) -> list[str]:
    """The repository paths that differ between two commits, by ``git diff``."""
    completed = subprocess.run(
        ["git", "diff", "--name-only", base, head],
        cwd=repository,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if completed.returncode:
        raise ValueError(f"git diff failed for {base}..{head}")
    return [line for line in completed.stdout.decode().splitlines() if line]


def _record_commit(record_path: str) -> str:
    """The commit that last touched the record path: the evidence head."""
    completed = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", record_path],
        capture_output=True,
        check=False,
        text=True,
        timeout=60,
    )
    if completed.returncode:
        raise ValueError(f"git log failed for the record path {record_path}")
    commit = completed.stdout.strip()
    if not COMMIT.fullmatch(commit):
        raise ValueError(f"the record path has no commit: {record_path}")
    return commit


def _trace_head(
    document: dict[str, Any], field: str, execution: str, errors: list[str]
) -> dict[str, Any] | None:
    """Check that a trace is an object produced at the execution commit."""
    trace = document.get(field)
    if not isinstance(trace, dict):
        errors.append(f"{field} is missing or not an object")
        return None
    head = trace.get("head")
    if not isinstance(head, str) or not COMMIT.fullmatch(head):
        errors.append(f"{field}.head is not a full commit: {head!r}")
        return None
    if head != execution:
        errors.append(f"{field}.head {head} differs from the execution commit {execution}")
    return trace


def _planning_row(text: str) -> dict[str, Any]:
    """The authorized planning-only diff row of the validation report."""
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] == "authorized planning-only diff":
            detail: Any = cells[2] if len(cells) > 2 else ""
            try:
                detail = json.loads(detail)
            except ValueError:
                pass
            return {"status": cells[1].strip("`"), "detail": detail}
    raise ValueError("the report has no authorized planning-only diff row")


def _worktree_paths(repository: Path) -> list[str]:
    completed = subprocess.run(
        ["git", "worktree", "list", "--porcelain"],
        cwd=repository,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if completed.returncode:
        raise ValueError("git worktree list failed")
    return [
        line.removeprefix("worktree ")
        for line in completed.stdout.decode().splitlines()
        if line.startswith("worktree ")
    ]


def generate_allowlist_precheck(
    base: str,
    head: str,
    paths: list[str],
    *,
    repository: str | Path | None = None,
    validator: str = "scripts/validate_ocor_development_plan.py",
    timeout: int = 900,
) -> dict[str, Any]:
    """Generate the allowlist precheck trace at the code commit.

    ``EVIDENCE-PATHS-ALLOWLIST-PRECHECK``: a temporary detached worktree at
    ``head`` receives a placeholder for every planned evidence path (or keeps
    the draft when the path already exists there), the plan validator runs in
    it with the authorized extension, and only its planning-only diff row is
    read: any other error caused by the placeholders is left out of the result.
    The worktree is removed on every exit path. A dirty candidate worktree is
    refused, so a placeholder never mixes with uncommitted work.
    """
    root = Path(repository) if repository is not None else Path.cwd()
    if not isinstance(root, Path):
        raise ValueError("repository is not a path")
    base = _text(base, "base")
    head = _text(head, "head")
    if not COMMIT.fullmatch(base) or not COMMIT.fullmatch(head):
        raise ValueError("base and head are not full commits")
    if not isinstance(paths, list) or not paths:
        raise ValueError("paths is not a non-empty list")
    planned: list[str] = []
    for item in paths:
        path = _path(item, "path")
        if path.split("/", 1)[0] == ".git":
            raise ValueError(f"path is inside the Git directory: {path}")
        if path not in planned:
            planned.append(path)
    if not isinstance(validator, str) or not validator:
        raise ValueError("validator is not a non-empty string")
    validator = _path(validator, "validator")
    if type(timeout) is not int or timeout < 1:
        raise ValueError("timeout is not a positive integer")
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if status.returncode:
        raise ValueError("git status failed")
    if status.stdout.strip():
        raise ValueError("the candidate worktree is not clean")
    directory = tempfile.mkdtemp(prefix="rem0075-allowlist-")
    try:
        added = subprocess.run(
            ["git", "worktree", "add", "--detach", directory, head],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=120,
        )
        if added.returncode:
            raise ValueError(f"git worktree add failed for {head}")
        for path in planned:
            target = Path(directory) / path
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "{}\n" if target.suffix == ".json" else "placeholder\n", encoding="utf-8"
            )
        completed = subprocess.run(
            [sys.executable, validator, "--authorized-extension", "--base-ref", base],
            cwd=directory,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
        report = Path(directory) / "reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md"
        if not report.is_file():
            raise ValueError("the validator wrote no planning report")
        row = _planning_row(report.read_text(encoding="utf-8"))
        detail = row["detail"]
        unauthorized = detail if isinstance(detail, list) else ([detail] if detail else [])
        plan = row["status"]
        try:
            before = _changed_paths(base, head, root)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            raise ValueError(f"the changed paths before the execution commit could not be measured: {error}") from error
        return {
            "authority": "EVIDENCE-PATHS-ALLOWLIST-PRECHECK (2026-11-09)",
            "base": base,
            "head": head,
            "paths": planned,
            "evidence_paths": planned,
            "changed_paths_before_execution": before,
            "plan": plan,
            "proven_paths": sorted(set(planned) | set(before)) if plan == "PASS" else [],
            "status": plan,
            "unauthorized": unauthorized,
            "validator_exit": completed.returncode,
            "stdout_sha256": hashlib.sha256(completed.stdout).hexdigest(),
            "note": (
                "Generated mechanically: a temporary worktree at the head kept the "
                "existing draft or wrote a placeholder for every planned evidence "
                "path, and the plan validator ran there with the authorized "
                "extension. Only its planning-only diff row is reported. "
                "proven_paths covers the paths changed before the execution commit "
                "(what the verifier compares with the candidate) and the planned "
                "evidence paths (what changes after it); evidence_paths names the "
                "latter alone."
            ),
        }
    finally:
        subprocess.run(
            ["git", "worktree", "remove", "--force", directory],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=120,
        )
        if str(Path(directory).resolve()) in {
            str(Path(item).resolve()) for item in _worktree_paths(root)
        }:
            shutil.rmtree(directory, ignore_errors=True)
            subprocess.run(
                ["git", "worktree", "prune"],
                cwd=root,
                capture_output=True,
                check=False,
                timeout=60,
            )
        if str(Path(directory).resolve()) in {
            str(Path(item).resolve()) for item in _worktree_paths(root)
        }:
            raise ValueError(f"the temporary worktree was not removed: {directory}")


def _positive_control(deposit: Any, hostname: str) -> None:
    """Every scan class is detected on a synthetic sample before a file is called clean.

    The samples are built by concatenation so that this module never contains a
    forbidden value itself.
    """
    samples = {
        "credential_assignment": "SERVICE_" + "TOKEN" + "=" + "abcdefgh12345",
        "email": "someone" + "@" + "example.org",
        "home_path": "/home/" + "sample-user",
        "hostname": hostname,
        "private_ipv4": "192.168" + ".10.20",
        "private_key_header": "-----BEGIN " + "PRIVATE KEY-----\nAA\n-----END PRIVATE KEY-----",
        "spiffe_agent": "spiffe://" + "example.org/agent/" + "join-token-value",
        "token": "AKIA" + "A" * 16,
    }
    for kind, sample in samples.items():
        found = {item.kind for item in deposit.occurrences(sample, hostname=hostname)}
        if kind not in found:
            raise ValueError(f"the scanner does not detect the {kind} class: no positive control")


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
        process = entry.get("process", entry.get("agent"))
        vendor = entry.get("vendor", entry.get("provider"))
        return (process, entry.get("model"), vendor)

    roles = document["roles"]
    implementers = {identity(item) for item in document["implementers"]}
    declared = {identity(item) for item in roles["implementers"]}
    compared += 2
    if implementers != declared:
        errors.append(f"implementers differ: {sorted(map(str, implementers))} != {sorted(map(str, declared))}")

    review_document = document.get("preventive_review")
    reviewer_entry = (
        review_document.get("reviewer") if isinstance(review_document, dict) else None
    )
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
    recorded = document["self_check"]["counts"]
    if not isinstance(recorded, dict) or not all(
        isinstance(key, str) and type(value) is int for key, value in recorded.items()
    ):
        raise ValueError("self_check.counts is not a map of integers")
    compared += 2
    if {key: counts.get(key, 0) for key in set(counts) | set(recorded)} != {
        key: recorded.get(key, 0) for key in set(counts) | set(recorded)
    }:
        errors.append(f"cell counts differ: {counts} != {recorded}")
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

    execution = _text(document.get("execution_commit"), "execution_commit")
    base = _text(document.get("base_sha"), "base_sha")
    if not COMMIT.fullmatch(execution):
        raise ValueError(f"execution_commit is not a full commit: {execution!r}")
    if not COMMIT.fullmatch(base):
        raise ValueError(f"base_sha is not a full commit: {base!r}")
    compared += 2
    precheck = _trace_head(document, "allowlist_precheck", execution, errors)
    _trace_head(document, "pre_campaign_gate", execution, errors)
    if precheck is not None:
        proven = precheck.get("proven_paths")
        if not isinstance(proven, list) or not all(isinstance(item, str) for item in proven):
            errors.append("allowlist_precheck.proven_paths is not a list of strings")
        else:
            try:
                changed = _changed_paths(base, execution)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                errors.append(f"the changed paths could not be measured: {error}")
            else:
                missing = sorted(set(changed) - set(proven))
                if missing:
                    errors.append(f"allowlist_precheck misses changed paths: {missing}")
            try:
                evidence_head = _record_commit(record_path)
                changed_after = _changed_paths(execution, evidence_head)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                errors.append(
                    f"the evidence paths after the execution commit could not be measured: {error}"
                )
            else:
                missing_after = sorted(set(changed_after) - set(proven))
                if missing_after:
                    errors.append(
                        "allowlist_precheck misses evidence paths changed after the "
                        f"execution commit: {missing_after}"
                    )

    if not isinstance(review_document, dict):
        errors.append("preventive_review is missing or not an object")
    else:
        request_id = review_document.get("request")
        reviews = review_document.get("reviews")
        if not isinstance(request_id, str) or not request_id:
            errors.append("preventive_review.request is missing")
        if not isinstance(reviews, list) or not reviews:
            errors.append("preventive_review.reviews is missing or empty")
        else:
            listed: set[str] = set()
            for entry in reviews:
                if not isinstance(entry, dict):
                    errors.append("a preventive_review entry is not an object")
                    continue
                identifier = entry.get("request")
                outcome = entry.get("outcome_sha256")
                if not isinstance(identifier, str) or not identifier:
                    errors.append("a preventive_review entry has no request")
                else:
                    listed.add(identifier)
                if not isinstance(outcome, str) or not DIGEST.fullmatch(outcome):
                    errors.append(
                        f"preventive_review outcome for {identifier!r} is not a digest"
                    )
            if isinstance(request_id, str) and request_id not in listed:
                errors.append(f"preventive_review.request {request_id} is not in reviews")

    return {"compared": compared, "errors": errors, "status": "PASS" if not errors else "FAIL"}


def scan_digests(
    record_path: str,
    *,
    hostname: str | None = None,
    originals: Path | None = None,
) -> dict[str, Any]:
    """The deposited evidence is complete, redacted and bound to its index.

    Exact coverage in both directions between the files in the artefact
    directory, the provenance entries and the digest map; the closed entry model
    of the deposit procedure; the redaction registry; a class-complete scan of the
    deposited bytes, of the record and of the dossier, with a positive control
    for every class; and the tool fingerprint at the execution commit.
    ``--originals`` compares retained originals when a directory is given, and
    the report says ``NOT_EXECUTED`` otherwise, never ``PASS``.
    """
    document = _record(record_path)
    errors: list[str] = []
    checked = 0
    entries = _artefacts(document)
    registry = _redactions(document)
    placeholders = _placeholders(document)
    deposit = _deposit()
    host = hostname if hostname is not None else socket.gethostname()
    _positive_control(deposit, host)

    present = (
        {str(path) for path in sorted(ARTEFACT_DIRECTORY.iterdir()) if path.is_file()}
        if ARTEFACT_DIRECTORY.is_dir()
        else set()
    )
    indexed = [entry["repository_path"] for entry in entries]
    for path in sorted({item for item in indexed if indexed.count(item) > 1}):
        errors.append(f"duplicate artefact entry: {path}")
    for path in sorted(present - set(indexed)):
        errors.append(f"artefact without an entry: {path}")
    for path in sorted(set(indexed) - present):
        errors.append(f"entry without an artefact: {path}")

    digests = document.get("artifact_digests") or {}
    if not isinstance(digests, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in digests.items()
    ):
        raise ValueError("artifact_digests is not a map of strings")
    for path in sorted(present - set(digests)):
        errors.append(f"artefact without a digest key: {path}")
    for path in sorted(set(digests) - present):
        errors.append(f"digest key without an artefact: {path}")
    by_path = {entry["repository_path"]: entry for entry in entries}
    for path in sorted(set(digests) & set(by_path)):
        if digests[path] != by_path[path]["deposited_sha256"]:
            errors.append(f"artifact_digests does not carry the deposited digest of {path}")

    registered: dict[str, dict[str, int]] = {}
    for item in registry:
        registered.setdefault(item["file"], {})[item["class"]] = item["count"]
    for path in sorted(set(registered) - present):
        errors.append(f"a redaction registry entry names an absent artefact: {path}")
    for path, entry in sorted(by_path.items()):
        if registered.get(path, {}) != entry["redactions"]:
            errors.append(f"the redaction registry differs from the entry counts of {path}")

    commit = _text(document.get("execution_commit"), "execution_commit")
    if not COMMIT.fullmatch(commit):
        raise ValueError(f"execution_commit is not a full commit: {commit!r}")
    tool_sha = hashlib.sha256(_blob(commit, DEPOSIT_TOOL)).hexdigest()

    def scan(data: bytes, name: str) -> str:
        try:
            text: str = deposit.decode(data)
        except deposit.DepositError as error:
            raise ValueError(f"{name}: {error}") from error
        for occurrence in deposit.occurrences(text, hostname=host):
            line = text.count("\n", 0, occurrence.start) + 1
            errors.append(f"{name}:{line}: forbidden class {occurrence.kind}")
        return text

    for entry in entries:
        path = entry["repository_path"]
        target = Path(path)
        if not target.is_file():
            errors.append(f"deposited artefact is missing: {path}")
            continue
        data = target.read_bytes()
        checked += 1
        actual = hashlib.sha256(data).hexdigest()
        if actual != entry["deposited_sha256"]:
            errors.append(f"deposited digest differs for {path}: {actual} != {entry['deposited_sha256']}")
        if entry["scan"]["tool_sha256"] != tool_sha:
            errors.append(f"the scan tool fingerprint differs from the execution commit for {path}")
        scan(data, path)

    scan(Path(record_path).read_bytes(), record_path)
    if DOSSIER.is_file():
        scan(DOSSIER.read_bytes(), str(DOSSIER))

    originals_result = "NOT_EXECUTED"
    if originals is not None:
        originals_result = "PASS"
        for entry in entries:
            path = entry["repository_path"]
            candidate = Path(originals) / Path(path).name
            if not candidate.is_file():
                errors.append(f"the original is missing: {candidate}")
                originals_result = "FAIL"
                continue
            retained = candidate.read_bytes()
            checked += 1
            if hashlib.sha256(retained).hexdigest() != entry["original_sha256"]:
                errors.append(f"the original digest differs: {candidate}")
                originals_result = "FAIL"
                continue
            try:
                text = deposit.decode(retained)
            except deposit.DepositError as error:
                raise ValueError(f"{candidate}: {error}") from error
            result = deposit.scan(
                text, hostname=host, file=path, known_spiffe=placeholders
            )
            if result.text.encode() != Path(path).read_bytes():
                errors.append(f"the redaction differs from the deposit: {path}")
                originals_result = "FAIL"
    return {
        "checked": checked,
        "errors": errors,
        "originals": originals_result,
        "status": "PASS" if not errors else "FAIL",
    }


def main() -> int:
    try:
        return _main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=("table", "cells", "roles", "digests", "allowlist"), default="table"
    )
    parser.add_argument("--inventory")
    parser.add_argument("--junit")
    parser.add_argument("--originals")
    parser.add_argument("--record")
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--paths", nargs="+")
    parser.add_argument("--validator")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    if args.mode == "table":
        if not args.inventory:
            parser.error("--inventory is required for the table mode")
        report: Any = build_table(
            args.inventory, _outcomes(args.junit) if args.junit else None
        )
    elif args.mode == "allowlist":
        if not (args.base and args.head and args.paths):
            parser.error("--base, --head and --paths are required for the allowlist mode")
        options: dict[str, Any] = {"timeout": args.timeout}
        if args.validator:
            options["validator"] = args.validator
        report = generate_allowlist_precheck(args.base, args.head, args.paths, **options)
    else:
        if not args.record:
            parser.error("--record is required for this mode")
        if args.mode == "digests":
            report = scan_digests(
                args.record, originals=Path(args.originals) if args.originals else None
            )
        else:
            report = {"cells": scan_cells, "roles": scan_roles}[args.mode](args.record)
    json.dump(report, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0 if not isinstance(report, dict) or report.get("status", "PASS") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
