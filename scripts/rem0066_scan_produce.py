#!/usr/bin/env python3
"""Producer of the cell and path scans of the OCOR-DEV-REM-0066 current cycle.

The producer runs on a clean checkout of the commit it scans. It reads the
self-check source of that commit, compares it with Git and with the syntax
trees, and prints one deterministic JSON report. The report holds no time and
no workstation path: an error never copies a value of the source. It names a
row, a cited test and a sentence by their position, a path only when Git
lists it and a function only when the syntax tree of such a file gives it.
A report other than PASS exits 1.

    python scripts/rem0066_scan_produce.py --kind cell|path --root ROOT --expected-head SHA
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARCHIVE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
SOURCE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/scan_source.json"
DECISIONS = {
    "cell": "SELF-CHECK-CELL-SCAN (2026-11-09)",
    "path": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
}
CHECK_KEYS = frozenset(
    {
        "boundary_digests",
        "complete_normative_records",
        "finite_numbers",
        "processes_and_resources",
        "strict_decoding",
        "types_before_conversions",
    }
)
REREAD_KEYS = ("strict_decoding", "types_before_conversions", "finite_numbers")
ROW_KEYS = ("file", "function", "paths", "tests", "checks", "rereads_stored_data")
ROW_OPTIONAL = frozenset({"text_form", "oracle"})
SOURCE_KEYS = frozenset({"base", "table", "files_without_rows", "searches"})
# The candidate carries no state: none of these may be in the change set.
STATE_FILES = (
    "reports/development/EXECUTION_STATE.json",
    "reports/development/ITERATION_LOG.md",
    "reports/development/MODEL_HANDOFF.json",
    "reports/development/TERMINAL_BLOCKED_REPORT.json",
)
GIT_TIMEOUT_SECONDS = 120
COLLECT_TIMEOUT_SECONDS = 900
# Modes of the entries Git lists in a tree. A regular file has one of the first two.
REGULAR_MODES = ("100644", "100755")
TREE_MODES = (*REGULAR_MODES, "120000", "160000")


def _helper() -> ModuleType:
    """The module the scanners use. It decodes JSON strictly and checks forms."""
    scripts = Path(__file__).resolve().parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import rem0066_current_cycle

    return rem0066_current_cycle


def _git(root: Path, *args: str) -> bytes | None:
    """Stdout of one Git command in root, or None when it does not succeed."""
    try:
        done = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def _is_sentence(value: Any) -> bool:
    return isinstance(value, str) and len(value) >= 40 and "." in value


def _is_name(value: str) -> bool:
    """A name of ASCII letters, digits and underscores that does not begin with a digit."""
    return value.isascii() and value.isidentifier()


def _is_test_id(value: Any) -> bool:
    """``path.py::function`` or ``path.py::Class::function``.

    The path has no outer blank. The class and the function are names.
    """
    if not isinstance(value, str):
        return False
    path, *names = value.split("::")
    if len(names) not in (1, 2) or not path.endswith(".py") or path.strip() != path:
        return False
    return all(_is_name(name) for name in names)


def _regular_files(root: Path, head: str) -> set[str] | None:
    """The regular files of the tree of head under the names Git lists, or None.

    None when Git gives no list, or a list that is not its records: a mode,
    a type, an object id, a tab and a name, each record ended by NUL. A link
    and a submodule are entries of the tree and are not regular files.
    """
    helper = _helper()
    records: list[str] | None = helper.nul_names(_git(root, "ls-tree", "-r", "-z", "--full-tree", head))
    if records is None:
        return None
    files: set[str] = set()
    for record in records:
        # A record without a tab has no name: the name is all that follows the first tab.
        described, _, name = record.partition("\t")
        fields = described.split(" ")
        if (
            not name
            or len(fields) != 3
            or fields[0] not in TREE_MODES
            or fields[1] not in ("blob", "commit")
            or not helper.is_commit(fields[2])
        ):
            return None
        if fields[0] in REGULAR_MODES and fields[1] == "blob":
            files.add(name)
    return files


def _names_a_class(value: str) -> bool:
    """``FIXED: <class> (<members>)``: the class and its members hold a letter or a digit."""
    named, opened, rest = value[len("FIXED:") :].partition("(")
    members, closed, _ = rest.partition(")")
    if not opened or not closed:
        return False
    return any(map(str.isalnum, named)) and any(map(str.isalnum, members))


def _source_error(document: dict[str, Any] | None) -> str | None:
    """The reason the self-check source cannot be used, or None."""
    helper = _helper()
    if document is None:
        return "source unreadable"
    if set(document) != SOURCE_KEYS:
        return "source keys"
    if not helper.is_commit(document["base"]):
        return "source base"
    table = document["table"]
    if not isinstance(table, list) or not table:
        return "source table"
    sentences = document["files_without_rows"]
    if not isinstance(sentences, dict) or any(
        not isinstance(item, str) for item in sentences.values()
    ):
        return "source files_without_rows"
    searches = document["searches"]
    if (
        not isinstance(searches, list)
        or not searches
        or any(not helper.is_text(item) for item in searches)
    ):
        return "source searches"
    return None


def _preconditions(root: Path, expected_head: str) -> tuple[str | None, dict[str, Any] | None, set[str]]:
    """Head, clean tree, readable source and base. Returns head, source and errors."""
    helper = _helper()
    errors: set[str] = set()
    head: str | None = helper.git_object_id(_git(root, "rev-parse", "HEAD"))
    if head is None or head != expected_head:
        errors.add("head is not the expected head")
    # A clean tree is the empty answer. An answer of blanks is not that answer.
    status = _git(root, "status", "--porcelain", "--untracked-files=normal")
    if status != b"":
        errors.add("tree has changes or untracked files")
    raw = helper.regular_bytes(root, SOURCE_REL)
    document = helper.strict_object(raw) if raw is not None else None
    problem = _source_error(document)
    if problem is not None:
        errors.add(problem)
        return head, None, errors
    assert document is not None
    if head is None or _git(root, "merge-base", "--is-ancestor", document["base"], head) is None:
        errors.add("base is not an ancestor of the scanned head")
    return head, document, errors


def _cell_table(table: list[Any], files: set[str]) -> tuple[set[str], dict[str, int], int, list[str]]:
    """The six checks of every row. Returns errors, counts, cells and the cited tests.

    ``files`` are the regular files of the scanned head: a cited test names
    one of them. No error holds a text of the table: a key that is not known
    and a cell that is not of a kind are named by their row.
    """
    helper = _helper()
    errors: set[str] = set()
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: set[str] = set()
    for index, row in enumerate(table):
        if not isinstance(row, dict):
            errors.add(f"row {index} is not an object")
            continue
        for key in ROW_KEYS:
            if key not in row or row[key] in ("", None, [], {}):
                errors.add(f"row {index} missing {key}")
        if set(row) - set(ROW_KEYS) - ROW_OPTIONAL:
            errors.add(f"row {index} has an unknown key")
        for key in ("file", "function"):
            if key in row and not isinstance(row[key], str):
                errors.add(f"row {index} {key} is not a string")
        if "rereads_stored_data" in row and not isinstance(row["rereads_stored_data"], bool):
            errors.add(f"row {index} rereads_stored_data is not a boolean")
        paths = row.get("paths")
        if paths is not None and (
            not isinstance(paths, list) or any(not helper.is_text(item) for item in paths)
        ):
            errors.add(f"row {index} paths is not a list of strings")
        tests = row.get("tests")
        if not isinstance(tests, list) or not tests:
            errors.add(f"row {index} has no tests")
            tests = []
        for position, test in enumerate(tests):
            if not _is_test_id(test):
                errors.add(f"row {index} test {position} is not path::function")
            elif test.split("::")[0] not in files:
                errors.add(f"row {index} test {position} is not a file of the scanned head")
            else:
                cited.add(test)
        checks = row.get("checks")
        if not isinstance(checks, dict):
            errors.add(f"row {index} checks is not an object")
            continue
        if set(checks) != CHECK_KEYS:
            errors.add(f"row {index} check keys are not the six")
        for name, value in checks.items():
            cells += 1
            # A key that is not one of the six is the error above: its cell adds no other.
            found: set[str] = set()
            if not isinstance(value, str) or not value:
                found.add(f"row {index} {name} empty")
            else:
                kind = value.split(":", 1)[0]
                if kind not in counts:
                    found.add(f"row {index} {name} is not PASS, FIXED or N/A")
                else:
                    counts[kind] += 1
                    if kind == "N/A" and not _is_sentence(value):
                        found.add(f"row {index} {name} N/A without a sentence")
                    if kind == "FIXED" and not _names_a_class(value):
                        found.add(f"row {index} {name} FIXED does not name a class")
                    if row.get("rereads_stored_data") is True and name in REREAD_KEYS and kind == "N/A":
                        found.add(f"row {index} {name} is N/A on a reread path")
            if name in CHECK_KEYS:
                errors |= found
    return errors, counts, cells, sorted(cited)


def _collect(root: Path, cited: list[str]) -> tuple[int, bytes] | None:
    """Exit code and stdout of pytest --collect-only on the cited tests.

    The cited tests follow ``--``: none of them is read as an option of
    pytest. None when the collection did not finish.
    """
    environment = dict(os.environ)
    # The checkout stays clean: no bytecode and no cache directory is written.
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "--", *cited],
            check=False,
            cwd=root,
            env=environment,
            capture_output=True,
            timeout=COLLECT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return done.returncode, done.stdout


def _cell(root: Path, head: str, document: dict[str, Any], report: dict[str, Any]) -> set[str]:
    files = _regular_files(root, head)
    if files is None:
        return {"tree of the scanned head unreadable"}
    errors, counts, cells, cited = _cell_table(document["table"], files)
    report.update(cells=cells, cited_tests=len(cited), counts=counts, rows=len(document["table"]))
    if errors:
        return errors
    collected = _collect(root, cited)
    if collected is None:
        errors.add("pytest collect did not complete")
        return errors
    code, listed = collected
    report["collect_exit"] = code
    if code != 0:
        errors.add(f"pytest collect failed with exit {code}")
        return errors
    # A class and a module are collected, and they are not one test: every
    # cited id must be a line of the list pytest prints.
    try:
        lines = set(listed.decode("utf-8").split("\n"))
    except UnicodeDecodeError:
        errors.add("pytest collect output unreadable")
        return errors
    errors |= {f"cited test is not one collected test: {test}" for test in cited if test not in lines}
    return errors


def _functions(raw: bytes) -> list[str] | None:
    """Top-level functions and the methods of top-level classes, or None when unparseable."""
    try:
        tree = ast.parse(raw.decode("utf-8"))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append(node.name)
        elif isinstance(node, ast.ClassDef):
            found.extend(
                f"{node.name}.{item.name}"
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
    return found


def _change_set(root: Path, base: str, head: str, *selection: str) -> list[str] | None:
    """Paths that differ between base and head. A rename is a deletion and an addition.

    With ``--diff-filter=D`` as the selection, only the paths head does not hold.
    None when Git gives no list, or a list that does not end with NUL, holds
    an empty name or is not UTF-8.
    """
    listed = _git(root, "diff", "--name-only", "--no-renames", "-z", *selection, base, head)
    if listed is None:
        return None
    names: list[str] | None = _helper().nul_names(listed)
    return names


def _path(root: Path, document: dict[str, Any], head: str, report: dict[str, Any]) -> set[str]:
    helper = _helper()
    errors: set[str] = set()
    change_set = _change_set(root, document["base"], head)
    removed = _change_set(root, document["base"], head, "--diff-filter=D")
    if change_set is None or removed is None or not set(removed) <= set(change_set):
        return {"change set unreadable"}
    files = _regular_files(root, head)
    if files is None:
        return {"tree of the scanned head unreadable"}
    table = document["table"]
    sentences = document["files_without_rows"]
    # For each file its functions, each with the first row that names it. A file
    # and a function of the table are texts of the source: an error names them
    # by that row unless Git gives the file.
    rows: dict[str, dict[str, int]] = {}
    for index, row in enumerate(table):
        if (
            not isinstance(row, dict)
            or not helper.is_text(row.get("file"))
            or not helper.is_text(row.get("function"))
        ):
            errors.add(f"row {index} has no file or function")
            continue
        rows.setdefault(row["file"], {}).setdefault(row["function"], index)
    examined = 0
    for file, named in sorted(rows.items()):
        if file not in files:
            errors.add(f"row {min(named.values())} file is absent at the scanned head")
            continue
        raw = _git(root, "cat-file", "blob", f"{head}:{file}")
        if raw is None:
            errors.add(f"row file unreadable at the scanned head: {file}")
            continue
        found = _functions(raw)
        if found is None:
            errors.add(f"row file does not parse: {file}")
            continue
        examined += len(found)
        errors |= {f"function without a row: {file}::{name}" for name in set(found) - set(named)}
        errors |= {f"row {index} function is not in its file" for name, index in named.items() if name not in found}
        if file in sentences:
            errors.add(f"file has rows and a sentence: {file}")
    for path in change_set:
        if path in STATE_FILES:
            errors.add(f"change set holds a state file: {path}")
        if path not in rows and path not in sentences:
            errors.add(f"file without a row or a sentence: {path}")
    for position, (path, sentence) in enumerate(sentences.items()):
        if path not in change_set:
            errors.add(f"sentence {position} is for a path outside the change set")
        if not _is_sentence(sentence):
            errors.add(f"sentence {position} is not a sentence")
    # The input record of the scanned commit: every file of the change set
    # present at that commit, except the manifest and the archive, and the
    # tree of the normative inputs. Every path is counted once: an input, an
    # absent path or cycle data. A file the commit holds is never left out.
    inputs: dict[str, str] = {}
    cycle_data = 0
    for path in change_set:
        if path in removed:
            continue
        if path in (MANIFEST_REL, ARCHIVE_REL):
            cycle_data += 1
            continue
        raw = _git(root, "cat-file", "blob", f"{head}:{path}")
        if raw is None:
            errors.add(f"input unreadable at the scanned head: {path}")
        else:
            inputs[path] = hashlib.sha256(raw).hexdigest()
    tree_id = helper.git_object_id(_git(root, "rev-parse", "--verify", f"{head}:inputs"))
    if tree_id is not None:
        inputs["inputs_tree"] = tree_id
    else:
        errors.add("inputs tree unresolved")
    report.update(
        absent_paths=sorted(removed),
        change_set_files=len(change_set),
        cycle_data_files=cycle_data,
        files_with_rows=len(rows),
        files_without_rows=len(sentences),
        functions_examined=examined,
        inputs=inputs,
        rows=len(table),
    )
    return errors


def produce(kind: str, root: Path, expected_head: str) -> dict[str, Any]:
    """The report of one scan. PASS only when every check of the kind passes."""
    head, document, errors = _preconditions(root, expected_head)
    if kind == "cell":
        report: dict[str, Any] = {
            "cells": 0,
            "cited_tests": 0,
            "collect_exit": None,
            "counts": {"FIXED": 0, "N/A": 0, "PASS": 0},
            "kind": "cell_scan",
            "rows": 0,
        }
    else:
        report = {
            "absent_paths": [],
            "change_set_files": 0,
            "commit": head,
            "cycle_data_files": 0,
            "files_with_rows": 0,
            "files_without_rows": 0,
            "functions_examined": 0,
            "inputs": {},
            "kind": "path_scan",
            "rows": 0,
        }
    report["decision"] = DECISIONS[kind]
    report["scanned_head"] = head
    if not errors and document is not None and head is not None:
        errors |= _cell(root, head, document, report) if kind == "cell" else _path(root, document, head, report)
    report["errors"] = sorted(errors)
    report["status"] = "PASS" if not errors else "FAIL"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=("cell", "path"))
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args(argv)
    report = produce(args.kind, args.root, args.expected_head)
    sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
