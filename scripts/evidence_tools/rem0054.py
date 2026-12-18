"""AST rename comparison of the REM-0054 iteration 3 adapter tests.

Ported from row 115 of the OCOR-DEV-REM-0075 inventory,
``rem-0054/iter3/ast_rename_compare.py``, SHA-256
``d6febcf2680d6cf0f59f819e3cda2515c1519a95f8feb5fed04c3e70f99823fd``. The
source reads the base revision from Git and the adapted files from disk, then
proves that the only syntax-tree differences between them are the bijective
substitutions of the risk-class names (attribute names and exact string
constants), lists every changed line and prints a RESULT line. The caller
supplies both texts and the path. This module runs no process, reads no file,
takes no Git and writes nothing.

Where the source would crash on a constant it cannot hash, the port ignores
non-string constants; the kept negative-case constants are the same.
"""

from __future__ import annotations

import ast
import difflib
from typing import TypedDict

RISK_CLASS_RENAMES: dict[str, str] = {
    "R0_INFORMATIONAL": "R0_READ",
    "R1_LOW": "R1_ANALYZE",
    "R1_DERIVE": "R1_ANALYZE",
    "R2_MUTATE": "R2_CONTROLLED",
}

# Negative-case inputs of the DR context (a string is never an enum): unchanged
# by the decision.
NEGATIVE_CASE_CONSTANTS: frozenset[tuple[str, int]] = frozenset(
    {
        ("ocor-runtime/tests/tasks/test_ocor_dev_0048.py", 2394),
        ("ocor-runtime/tests/tasks/test_ocor_dev_0048.py", 2484),
    }
)


class ChangedLine(TypedDict):
    old_line: int
    new_line: int
    old: str
    new: str


class Comparison(TypedDict):
    substitutions: int
    tree_equal_before_mapping: bool
    tree_equal_after_mapping: bool
    legacy_constants_kept: list[tuple[int, str]]
    changed_lines: list[ChangedLine]
    non_one_to_one_hunks: list[tuple[str, int, int, int, int]]
    result: str


def _source(value: object, field: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field}: not a string")
    return value


def _path(value: object) -> str:
    text = _source(value, "path")
    if not text:
        raise ValueError("path: empty")
    return text


def _mapping(value: object) -> dict[str, str]:
    if type(value) is not dict:
        raise ValueError("mapping: not a mapping")
    renames: dict[str, str] = {}
    for key, target in value.items():
        if type(key) is not str or not key:
            raise ValueError("mapping: not a non-empty string key")
        if type(target) is not str or not target:
            raise ValueError("mapping: not a non-empty string value")
        renames[key] = target
    return renames


def _keep(value: object) -> frozenset[tuple[str, int]]:
    if not isinstance(value, (set, frozenset, tuple, list)):
        raise ValueError("keep: not a collection of (path, line)")
    kept: set[tuple[str, int]] = set()
    for item in value:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError("keep: not a (path, line) pair")
        path, line = item
        if type(path) is not str or not path:
            raise ValueError("keep: path is not a non-empty string")
        if type(line) is not int or line < 1:
            raise ValueError("keep: line is not a positive integer")
        kept.add((path, line))
    return frozenset(kept)


def _parse(value: object) -> ast.AST:
    text = _source(value, "source")
    try:
        return ast.parse(text)
    except SyntaxError as error:
        raise ValueError(f"source: malformed Python: {error.msg}") from None


class _Renamer(ast.NodeTransformer):
    """The ``Sub`` transformer of the source: attributes and string constants."""

    def __init__(
        self,
        path: str,
        renames: dict[str, str],
        keep: frozenset[tuple[str, int]],
    ) -> None:
        self.count = 0
        self.path = path
        self.renames = renames
        self.keep = keep

    def visit_Attribute(self, node: ast.Attribute) -> ast.Attribute:
        self.generic_visit(node)
        if node.attr in self.renames:
            node.attr = self.renames[node.attr]
            self.count += 1
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        if (
            isinstance(node.value, str)
            and node.value in self.renames
            and (self.path, node.lineno) not in self.keep
        ):
            node.value = self.renames[node.value]
            self.count += 1
        return node


def renamed_tree(
    source: object,
    path: object,
    mapping: object = RISK_CLASS_RENAMES,
    keep: object = NEGATIVE_CASE_CONSTANTS,
) -> tuple[ast.AST, int]:
    """The tree after the bijective substitutions, and how many were made."""
    renamer = _Renamer(_path(path), _mapping(mapping), _keep(keep))
    return renamer.visit(_parse(source)), renamer.count


def trees_equal_before_mapping(old_source: object, new_source: object) -> bool:
    """Whether the two trees are equal without any substitution."""
    return ast.dump(_parse(old_source)) == ast.dump(_parse(new_source))


def trees_equal_after_mapping(
    old_source: object,
    new_source: object,
    path: object,
    mapping: object = RISK_CLASS_RENAMES,
    keep: object = NEGATIVE_CASE_CONSTANTS,
) -> bool:
    """Whether the substituted old tree equals the new tree."""
    mapped, _ = renamed_tree(old_source, path, mapping, keep)
    return ast.dump(mapped) == ast.dump(_parse(new_source))


def legacy_constants_kept(
    new_source: object, mapping: object = RISK_CLASS_RENAMES
) -> list[tuple[int, str]]:
    """The legacy string constants the new tree still carries, sorted."""
    renames = _mapping(mapping)
    tree = _parse(new_source)
    left = {
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value in renames
    }
    return sorted(left)


def changed_lines(old_source: object, new_source: object) -> list[ChangedLine]:
    """Every changed line paired by the diff of the source, stripped."""
    old_lines = _source(old_source, "old source").splitlines()
    new_lines = _source(new_source, "new source").splitlines()
    rows: list[ChangedLine] = []
    for op in difflib.SequenceMatcher(None, old_lines, new_lines).get_opcodes():
        if op[0] != "equal":
            for i, j in zip(range(op[1], op[2]), range(op[3], op[4])):
                rows.append(
                    {
                        "old_line": i + 1,
                        "new_line": j + 1,
                        "old": old_lines[i].strip(),
                        "new": new_lines[j].strip(),
                    }
                )
    return rows


def non_one_to_one_hunks(
    old_source: object, new_source: object
) -> list[tuple[str, int, int, int, int]]:
    """The diff hunks whose old and new sides have different lengths."""
    old_lines = _source(old_source, "old source").splitlines()
    new_lines = _source(new_source, "new source").splitlines()
    return [
        (op[0], op[1], op[2], op[3], op[4])
        for op in difflib.SequenceMatcher(None, old_lines, new_lines).get_opcodes()
        if op[0] != "equal" and (op[2] - op[1]) != (op[4] - op[3])
    ]


def compare(
    old_source: object,
    new_source: object,
    path: object,
    mapping: object = RISK_CLASS_RENAMES,
    keep: object = NEGATIVE_CASE_CONSTANTS,
) -> Comparison:
    """The report of one file, as the source prints it."""
    mapped, substitutions = renamed_tree(old_source, path, mapping, keep)
    new_tree = _parse(new_source)
    equal_after = ast.dump(mapped) == ast.dump(new_tree)
    hunks = non_one_to_one_hunks(old_source, new_source)
    ok = equal_after and not hunks
    return {
        "substitutions": substitutions,
        "tree_equal_before_mapping": trees_equal_before_mapping(old_source, new_source),
        "tree_equal_after_mapping": equal_after,
        "legacy_constants_kept": legacy_constants_kept(new_source, mapping),
        "changed_lines": changed_lines(old_source, new_source),
        "non_one_to_one_hunks": hunks,
        "result": (
            "ONLY_IDENTIFIER_SUBSTITUTIONS" if ok else "OTHER_DIFFERENCES"
        ),
    }


def summary_line(path: object, report: Comparison) -> str:
    """The per-file line the source prints before the diff."""
    return (
        f"{_path(path)}: substitutions in tree {report['substitutions']}; "
        f"tree equal before mapping {report['tree_equal_before_mapping']}; "
        f"tree equal after bijective mapping {report['tree_equal_after_mapping']}; "
        f"legacy string constants kept {report['legacy_constants_kept']}"
    )


def result_line(report: Comparison) -> str:
    """The final line the source prints."""
    return f"RESULT {report['result']}"
