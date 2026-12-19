"""Oracles for the AST rename comparison of the REM-0054 iteration 3 script.

Row 115 of the OCOR-DEV-REM-0075 inventory,
``rem-0054/iter3/ast_rename_compare.py``. The source reads the base revision
from Git and the adapted files from disk; the port receives both texts and the
path and keeps only the comparison. The loop of the source is transcribed in
the oracles; nothing outside the standard library is imported.
"""

from __future__ import annotations

import ast
import difflib
import importlib.util
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0054.py"

RENAMES = {
    "R0_INFORMATIONAL": "R0_READ",
    "R1_LOW": "R1_ANALYZE",
    "R1_DERIVE": "R1_ANALYZE",
    "R2_MUTATE": "R2_CONTROLLED",
}

OLD = """\
from risco import Risk
a = Risk.R0_INFORMATIONAL
b = "R1_LOW"
c = Risk.R2_MUTATE
"""
NEW = """\
from risco import Risk
a = Risk.R0_READ
b = "R1_ANALYZE"
c = Risk.R2_CONTROLLED
"""


def _source_rename(source: str, path: str, keep: set[tuple[str, int]]) -> tuple[ast.AST, int]:
    """The ``Sub`` transformer of the source, transcribed."""

    class Sub(ast.NodeTransformer):
        def __init__(self) -> None:
            self.n = 0

        def visit_Attribute(self, node: ast.Attribute) -> ast.Attribute:
            self.generic_visit(node)
            if node.attr in RENAMES:
                node.attr = RENAMES[node.attr]
                self.n += 1
            return node

        def visit_Constant(self, node: ast.Constant) -> ast.Constant:
            if (
                isinstance(node.value, str)
                and node.value in RENAMES
                and (path, node.lineno) not in keep
            ):
                node.value = RENAMES[node.value]
                self.n += 1
            return node

    sub = Sub()
    return sub.visit(ast.parse(source)), sub.n


def _source_legacy_left(new_source: str) -> list[tuple[int, str]]:
    """The set comprehension of the source over the new tree, sorted."""
    tree = ast.parse(new_source)
    return sorted(
        {
            (node.lineno, node.value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and node.value in RENAMES
        }
    )


def _source_hunks(
    old_source: str, new_source: str
) -> tuple[list[tuple[int, int, str, str]], list[tuple[Any, ...]]]:
    """The diff loop of the source: paired lines and non-1:1 hunks."""
    rows: list[tuple[int, int, str, str]] = []
    bad: list[tuple[Any, ...]] = []
    old_lines = old_source.splitlines()
    new_lines = new_source.splitlines()
    for op in difflib.SequenceMatcher(None, old_lines, new_lines).get_opcodes():
        if op[0] != "equal":
            for i, j in zip(range(op[1], op[2]), range(op[3], op[4])):
                rows.append((i + 1, j + 1, old_lines[i].strip(), new_lines[j].strip()))
            if (op[2] - op[1]) != (op[4] - op[3]):
                bad.append(op)
    return rows, bad


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0054", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_substitutions_match_the_source_transformer(tools: Any) -> None:
    tree, count = _source_rename(OLD, "pkg/mod.py", set())
    mapped, substitutions = tools.renamed_tree(OLD, "pkg/mod.py")
    assert substitutions == count == 3
    assert ast.dump(mapped) == ast.dump(tree)
    assert ast.dump(mapped) == ast.dump(ast.parse(NEW))


def test_kept_negative_case_constant_is_not_substituted(tools: Any) -> None:
    keep = {("pkg/mod.py", 3)}
    mapped_source, count = _source_rename(OLD, "pkg/mod.py", keep)
    mapped, substitutions = tools.renamed_tree(OLD, "pkg/mod.py", RENAMES, keep)
    assert substitutions == count == 2
    assert ast.dump(mapped) == ast.dump(mapped_source)
    assert ast.dump(mapped) != ast.dump(ast.parse(NEW))
    assert tools.legacy_constants_kept(OLD) == _source_legacy_left(OLD) == [(3, "R1_LOW")]


def test_plain_and_mapped_equality(tools: Any) -> None:
    assert tools.trees_equal_before_mapping(OLD, OLD)
    assert not tools.trees_equal_before_mapping(OLD, NEW)
    assert tools.trees_equal_after_mapping(OLD, NEW, "pkg/mod.py")
    assert not tools.trees_equal_after_mapping(OLD, NEW + "d = 1\n", "pkg/mod.py")


def test_changed_lines_are_paired_as_in_the_source(tools: Any) -> None:
    rows, bad = _source_hunks(OLD, NEW)
    assert tools.changed_lines(OLD, NEW) == [
        {"old_line": old_line, "new_line": new_line, "old": old, "new": new}
        for old_line, new_line, old, new in rows
    ]
    assert [row["old_line"] for row in tools.changed_lines(OLD, NEW)] == [2, 3, 4]
    assert bad == tools.non_one_to_one_hunks(OLD, NEW) == []


def test_a_non_one_to_one_hunk_is_flagged(tools: Any) -> None:
    old = "x = 1\ny = 2\n"
    new = "x = 1\ny = 2\nz = 3\n"
    _, bad = _source_hunks(old, new)
    assert len(bad) == 1
    assert tools.non_one_to_one_hunks(old, new) == bad


def test_the_report_matches_the_source_output(tools: Any) -> None:
    report = tools.compare(OLD, NEW, "pkg/mod.py")
    _, count = _source_rename(OLD, "pkg/mod.py", set())
    assert report["substitutions"] == count
    assert report["tree_equal_before_mapping"] is False
    assert report["tree_equal_after_mapping"] is True
    assert report["legacy_constants_kept"] == _source_legacy_left(NEW)
    assert report["result"] == "ONLY_IDENTIFIER_SUBSTITUTIONS"
    assert tools.summary_line("pkg/mod.py", report) == (
        "pkg/mod.py: substitutions in tree 3; tree equal before mapping False; "
        "tree equal after bijective mapping True; legacy string constants kept []"
    )
    broken = tools.compare(OLD, NEW + "d = 1\n", "pkg/mod.py")
    assert broken["result"] == "OTHER_DIFFERENCES"
    _, broken_hunks = _source_hunks(OLD, NEW + "d = 1\n")
    assert broken["non_one_to_one_hunks"] == broken_hunks
    assert len(broken_hunks) == 1


def test_nested_attributes_are_visited_inside_out(tools: Any) -> None:
    old = "d = Risk.R1_LOW.R2_MUTATE\n"
    new = "d = Risk.R1_ANALYZE.R2_CONTROLLED\n"
    tree, count = _source_rename(old, "pkg/mod.py", set())
    mapped, substitutions = tools.renamed_tree(old, "pkg/mod.py")
    assert substitutions == count == 2
    assert ast.dump(mapped) == ast.dump(tree) == ast.dump(ast.parse(new))


def test_an_unequal_hunk_alone_gives_other_differences(tools: Any) -> None:
    old = 'x = "R1_LOW"\n'
    new = 'x = (\n    "R1_ANALYZE"\n)\n'
    _, bad = _source_hunks(old, new)
    report = tools.compare(old, new, "pkg/mod.py")
    assert report["tree_equal_after_mapping"] is True
    assert report["non_one_to_one_hunks"] == bad
    assert bad
    assert report["result"] == "OTHER_DIFFERENCES"


def test_malformed_input_is_refused(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.renamed_tree(b"a = 1", "pkg/mod.py")
    with pytest.raises(ValueError):
        tools.renamed_tree("a = 1", "")
    with pytest.raises(ValueError):
        tools.renamed_tree("a = 1", "pkg/mod.py", {"R1_LOW": ""})
    with pytest.raises(ValueError):
        tools.renamed_tree("a = 1", "pkg/mod.py", {"R1_LOW": 1})
    with pytest.raises(ValueError):
        tools.renamed_tree("a = 1", "pkg/mod.py", RENAMES, {("pkg/mod.py",)})
    with pytest.raises(ValueError):
        tools.changed_lines(None, NEW)
    with pytest.raises(ValueError):
        tools.compare(OLD, NEW, 3)
