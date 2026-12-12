"""Diagnostic comparison of test modules, without executing their contents.

From the repository root, pass BASE HEAD PATH... for the ordered REM-0051
report or --worktree BASE PATH... for the REM-0053 summary. Both commands
exit successfully for differences. Inspect the report to assess equivalence.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


def source_at(ref: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "cat-file", "blob", "--end-of-options", f"{ref}:{path}"],
        text=True,
        timeout=30,
    )


class Statements(ast.NodeVisitor):
    """Preserve depth-first order, including calls inside assert expressions."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def visit_Assert(self, node: ast.Assert) -> None:
        self.lines.append(f"assert: {ast.unparse(node)}")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        match node.func:
            case ast.Attribute(value=ast.Name(id="pytest"), attr="raises"):
                self.lines.append(f"raises: {ast.unparse(node)}")
        self.generic_visit(node)


@dataclass
class OrderedTest:
    lines: list[str]
    params: list[str]


def ordered_tests(tree: ast.Module) -> dict[str, OrderedTest]:
    tests = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            visitor = Statements()
            for statement in node.body:
                visitor.visit(statement)
            decorators = map(ast.unparse, node.decorator_list)
            tests[node.name] = OrderedTest(
                visitor.lines, [d for d in decorators if "parametrize" in d]
            )
    return tests


def count(tests: dict[str, OrderedTest], kind: str) -> int:
    return sum(line.startswith(kind) for test in tests.values() for line in test.lines)


def report_refs(path: str, before: ast.Module, after: ast.Module) -> None:
    base, head = ordered_tests(before), ordered_tests(after)
    print(f"### {path}")
    print(
        f"functions base {len(base)} head {len(head)} same names {list(base) == list(head)}"
    )
    print(
        f"asserts base {count(base, 'assert:')} head {count(head, 'assert:')}; "
        f"pytest.raises base {count(base, 'raises:')} head {count(head, 'raises:')}"
    )
    for name, old in base.items():
        new = head.get(name)
        if new is None:
            print(f"== {name}: MISSING IN HEAD")
        elif old != new:
            print(f"== {name}")
            if old.params != new.params:
                print(f"  params - {old.params}\n  params + {new.params}")
            for line in difflib.unified_diff(old.lines, new.lines, n=0, lineterm=""):
                if not line.startswith(("---", "+++", "@@")):
                    print("  " + line)
    print()


def facts(tree: ast.Module) -> dict[str, tuple[list[str], list[str], list[str]]]:
    """The worktree profile compares multisets, including every decorator."""
    tests = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            tests[node.name] = (
                sorted(
                    ast.dump(n) for n in ast.walk(node) if isinstance(n, ast.Assert)
                ),
                sorted(
                    ast.dump(n)
                    for n in ast.walk(node)
                    if isinstance(n, ast.Call)
                    and ast.unparse(n.func) == "pytest.raises"
                ),
                sorted(ast.dump(d) for d in node.decorator_list),
            )
    return tests


def report_worktree(path: str, before: ast.Module, after: ast.Module) -> None:
    old, new = facts(before), facts(after)
    changed = sorted(
        name for name in old.keys() | new.keys() if old.get(name) != new.get(name)
    )
    print(
        f"{path}: test functions {len(old)} -> {len(new)}; same names: {old.keys() == new.keys()}; "
        f"functions with changed asserts/raises/parametrizations: {changed or 'none'}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, usage="%(prog)s [--worktree] BASE [HEAD] PATH ..."
    )
    parser.add_argument(
        "--worktree", action="store_true", help="compare BASE to local files"
    )
    parser.add_argument("base")
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    head = None if args.worktree else args.paths.pop(0)
    if not args.paths:
        parser.error("expected a module path after HEAD")
    for path in args.paths:
        try:
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("expected a repository-relative path")
            before = ast.parse(source_at(args.base, path), filename=path)
            if head is None:
                local = Path(path)
                if (
                    not local.resolve().is_relative_to(Path.cwd())
                    or not local.is_file()
                ):
                    raise ValueError("expected a regular file in this repository")
                report_worktree(
                    path, before, ast.parse(local.read_text(), filename=path)
                )
            else:
                report_refs(
                    path, before, ast.parse(source_at(head, path), filename=path)
                )
        except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
            print(f"{path}: {type(error).__name__}: {error}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
