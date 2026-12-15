"""Diagnostic comparison of test modules, without executing their contents.

From the repository root, pass BASE HEAD PATH... for the ordered REM-0051
report or --worktree BASE PATH... for the REM-0053 summary. Both commands
exit successfully for differences. Inspect the report to assess equivalence.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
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


RISK_NAMES = {
    "R0_INFORMATIONAL": "R0_READ",
    "R1_LOW": "R1_ANALYZE",
    "R1_DERIVE": "R1_ANALYZE",
    "R2_MUTATE": "R2_CONTROLLED",
}


class RenameRisk(ast.NodeTransformer):
    """REM-0054 preserves two deliberately invalid string inputs in 0048."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.count = 0

    def replacement(self, name: str) -> str:
        if name in RISK_NAMES:
            self.count += 1
            return RISK_NAMES[name]
        return name

    def visit_Attribute(self, node: ast.Attribute) -> ast.Attribute:
        self.generic_visit(node)
        node.attr = self.replacement(node.attr)
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        keep = (
            self.path == "ocor-runtime/tests/tasks/test_ocor_dev_0048.py"
            and node.lineno in {2394, 2484}
        )
        if isinstance(node.value, str) and not keep:
            node.value = self.replacement(node.value)
        return node


def report_rename(path: str, old: str, new: str) -> bool:
    before, after = ast.parse(old), ast.parse(new)
    plain = ast.dump(before) == ast.dump(after)
    mapper = RenameRisk(path)
    equal = ast.dump(mapper.visit(before)) == ast.dump(after)
    legacy = sorted(
        {
            (node.lineno, node.value)
            for node in ast.walk(after)
            if isinstance(node, ast.Constant) and node.value in RISK_NAMES
        }
    )
    print(
        f"{path}: substitutions in tree {mapper.count}; tree equal before mapping {plain}; "
        f"tree equal after bijective mapping {equal}; legacy string constants kept {legacy}"
    )
    a, b = old.splitlines(), new.splitlines()
    for change in difflib.SequenceMatcher(None, a, b).get_opcodes():
        tag, start, stop, left, right = change
        if tag == "equal":
            continue
        for i, j in zip(range(start, stop), range(left, right)):
            print(f"  line {i + 1} -> {j + 1}: {a[i].strip()}  =>  {b[j].strip()}")
        if stop - start != right - left:
            print(f"  NON-1:1 HUNK {change}")
            equal = False
    return equal


@dataclass
class FunctionFacts:
    assertions: list[tuple[int, str]]
    raises: list[str]
    decorators: list[str]


def details(tree: ast.Module) -> dict[str, FunctionFacts]:
    # REM-0060 keys by simple name. The last definition in ast.walk wins.
    return {
        fn.name: FunctionFacts(
            [
                (n.lineno, ast.dump(n.test))
                for n in ast.walk(fn)
                if isinstance(n, ast.Assert)
            ],
            sorted(
                ast.dump(n)
                for n in ast.walk(fn)
                if isinstance(n, ast.Call) and ast.unparse(n.func) == "pytest.raises"
            ),
            sorted(ast.dump(d) for d in fn.decorator_list),
        )
        for fn in ast.walk(tree)
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def detail_row(path: str, before: ast.Module, after: ast.Module) -> dict[str, object]:
    old, new = details(before), details(after)
    changes: list[dict[str, object]] = []
    for name in sorted(old.keys() | new.keys()):
        if name not in old or name not in new:
            changes.append(
                {"function": name, "only_in": "base" if name in old else "head"}
            )
            continue
        a, b = old[name], new[name]
        previous = {expr for _, expr in a.assertions}
        lines = [line for line, expr in b.assertions if expr not in previous]
        counts = [len(a.assertions), len(b.assertions)]
        if (
            lines
            or counts[0] != counts[1]
            or a.raises != b.raises
            or a.decorators != b.decorators
        ):
            changes.append(
                {
                    "function": name,
                    "asserts": counts,
                    "changed_assert_lines_at_head": lines,
                    "raises_same": a.raises == b.raises,
                    "decorators_same": a.decorators == b.decorators,
                }
            )
    return {
        "path": path,
        "functions": [len(old), len(new)],
        "same_names": old.keys() == new.keys(),
        "differences": changes,
    }


class Definitions(ast.NodeVisitor):
    """REM-0063 counts nested classes but treats a function body as one unit."""

    def __init__(self) -> None:
        self.classes: list[str] = []
        self.nodes: dict[str, str] = {}

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.classes.append(node.name)
        self.generic_visit(node)
        self.classes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.nodes[".".join([*self.classes, node.name])] = ast.dump(node)

    visit_AsyncFunctionDef = visit_FunctionDef


def definitions(source: bytes) -> dict[str, str]:
    visitor = Definitions()
    visitor.visit(ast.parse(source))
    return visitor.nodes


def local_file(root: Path, path: str) -> Path:
    local = root / path
    if (
        Path(path).is_absolute()
        or ".." in Path(path).parts
        or not local.resolve().is_relative_to(root)
        or not local.is_file()
    ):
        raise ValueError("expected a regular file in this repository")
    return local


def execution(root: Path) -> None:
    module = "reports/tests/test_check_execution_commit_inputs.py"
    sealed = "7e9c16b4ebb36c79c26d39bd3dd05ab91ef940e5"
    old = subprocess.check_output(
        ["git", "cat-file", "blob", f"{sealed}:{module}"], cwd=root, timeout=30
    )
    new = local_file(root, module).read_bytes()
    base, head = definitions(old), definitions(new)
    common = sorted(base.keys() & head.keys())
    groups = [
        ("unchanged", "UNCHANGED", [k for k in common if base[k] == head[k]]),
        ("bodies_changed", "CHANGED", [k for k in common if base[k] != head[k]]),
        ("added", "ADDED", sorted(head.keys() - base.keys())),
        ("removed", "REMOVED", sorted(base.keys() - head.keys())),
    ]
    print(f"module {module}\nsealed_commit {sealed}")
    print(
        f"sealed_sha256 {hashlib.sha256(old).hexdigest()}\ncurrent_sha256 {hashlib.sha256(new).hexdigest()}"
    )
    print(f"functions_sealed {len(base)}\nfunctions_current {len(head)}")
    for title, _, names in groups:
        print(title, len(names))
    for _, label, names in groups:
        for name in names:
            print(label, name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--worktree", action="store_true", help="compare BASE to local files"
    )
    modes.add_argument(
        "--rename", action="store_true", help="REM-0054 risk name substitutions"
    )
    modes.add_argument(
        "--detail", action="store_true", help="REM-0060 function changes as JSON"
    )
    modes.add_argument(
        "--execution", action="store_true", help="REM-0063 fixed execution test in ROOT"
    )
    parser.add_argument("base", metavar="BASE_OR_ROOT")
    parser.add_argument("paths", nargs="*", metavar="PATH")
    args = parser.parse_args()
    path = args.base
    try:
        if args.execution:
            if args.paths:
                parser.error("--execution expects ROOT alone")
            execution(Path(args.base).resolve())
            return 0
        local = args.worktree or args.rename or args.detail
        if len(args.paths) < (1 if local else 2):
            parser.error("expected a module path after HEAD or BASE")
        head = None if local else args.paths.pop(0)
        rows = []
        matched = True
        for path in args.paths:
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("expected a repository-relative path")
            old = source_at(args.base, path)
            if args.rename:
                matched &= report_rename(
                    path, old, local_file(Path.cwd(), path).read_text()
                )
                continue
            before = ast.parse(old, filename=path)
            if head is not None:
                report_refs(
                    path, before, ast.parse(source_at(head, path), filename=path)
                )
                continue
            after = ast.parse(local_file(Path.cwd(), path).read_text(), filename=path)
            if args.detail:
                rows.append(detail_row(path, before, after))
            else:
                report_worktree(path, before, after)
        if args.rename:
            print(
                "RESULT",
                "ONLY_IDENTIFIER_SUBSTITUTIONS" if matched else "OTHER_DIFFERENCES",
            )
        if args.detail:
            print(json.dumps(rows, indent=1))
    except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
        print(f"{path}: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
