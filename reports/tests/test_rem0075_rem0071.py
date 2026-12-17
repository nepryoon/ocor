"""Oracles for the RED log line map of the cycle-0 disposition seal of REM-0071.

Row 198 of the OCOR-DEV-REM-0075 inventory, ``rem-0071/cycle0-disposition/seal.py``.
The comprehensions of the source are transcribed in the oracles; nothing outside
the standard library is imported.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0071.py"

MARKER = "[REDACTED_DISPOSABLE_TOKEN]"

# Transcribed from the two RED logs of the source, reduced to their shapes: the
# source counts module references, function references and lines that carry
# both.
LOG = [
    "collected 3 items",
    "reports/tests/x.py::t",
    "E   reports/tests/[REDACTED_DISPOSABLE_TOKEN].py:41: in test_a",
    "FAILED reports/tests/[REDACTED_DISPOSABLE_TOKEN].py::test_a",
    "... in [REDACTED_DISPOSABLE_TOKEN] ...",
    "reports/tests/[REDACTED_DISPOSABLE_TOKEN].py",
    "in [REDACTED_DISPOSABLE_TOKEN]",
    "nothing",
]


def _source_map(lines: list[str], marker: str) -> tuple[list[int], list[int]]:
    """The two comprehensions of the source, transcribed."""
    nodes = [
        i for i, line in enumerate(lines, 1) if "reports/tests/" + marker + ".py" in line
    ]
    funcs = [
        i
        for i, line in enumerate(lines, 1)
        if "::" + marker in line or "in " + marker in line
    ]
    return nodes, funcs


def _full_log() -> list[str]:
    """A log with exactly the 32 module lines and 4 function lines of the source."""
    lines = [
        f"FAILED reports/tests/{MARKER}.py::{MARKER}-{index}" for index in range(4)
    ]
    lines.extend(
        f"reports/tests/{MARKER}.py line {index}" for index in range(28)
    )
    return lines


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0071", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_source_constants_are_the_ones_the_seal_asserts(tools: Any) -> None:
    assert tools.MARKER == MARKER
    assert tools.MODULE_PREFIX == "reports/tests/"
    assert tools.EXPECTED_MODULE_LINES == 32
    assert tools.EXPECTED_FUNCTION_LINES == 4


def test_marker_lines_matches_the_two_source_comprehensions(tools: Any) -> None:
    nodes, funcs = _source_map(LOG, MARKER)
    mapped = tools.marker_lines(LOG)
    assert mapped == {"module_lines": nodes, "function_lines": funcs}
    assert mapped["module_lines"] == [3, 4, 6]
    assert mapped["function_lines"] == [5, 7]
    assert tools.marker_lines([]) == {"module_lines": [], "function_lines": []}


def test_a_line_that_carries_both_shapes_belongs_to_both_maps(tools: Any) -> None:
    line = f"FAILED reports/tests/{MARKER}.py::{MARKER}"
    mapped = tools.marker_lines([line])
    assert mapped == {"module_lines": [1], "function_lines": [1]}


def test_the_marker_is_literal_and_not_a_regular_expression(tools: Any) -> None:
    lines = ["reports/tests/a.b.py", "reports/tests/axb.py", "::a.b", "::axb"]
    mapped = tools.marker_lines(lines, "a.b")
    assert mapped["module_lines"] == [1]
    assert mapped["function_lines"] == [3]


def test_redaction_entry_is_the_source_dictionary_with_the_full_log(tools: Any) -> None:
    digest = "0" * 64
    entry = tools.redaction_entry(_full_log(), digest)
    assert entry == {
        "sha256": digest,
        "module_lines": list(range(1, 33)),
        "function_lines": [1, 2, 3, 4],
    }


@pytest.mark.parametrize(
    "shorten",
    [
        pytest.param(lambda lines: lines[:-1], id="31-module-lines"),
        pytest.param(lambda lines: lines[1:], id="3-function-lines"),
        pytest.param(lambda lines: [], id="empty"),
    ],
)
def test_redaction_entry_refuses_counts_other_than_32_and_4(
    tools: Any, shorten: Any
) -> None:
    with pytest.raises(ValueError):
        tools.redaction_entry(shorten(_full_log()), "0" * 64)


def test_redaction_entry_accepts_other_expected_counts(tools: Any) -> None:
    nodes, funcs = _source_map(LOG, MARKER)
    entry = tools.redaction_entry(
        LOG,
        "f" * 64,
        expected_module_lines=len(nodes),
        expected_function_lines=len(funcs),
    )
    assert entry["module_lines"] == nodes
    assert entry["function_lines"] == funcs


def test_redaction_entry_is_deterministic_and_returns_new_objects(tools: Any) -> None:
    first = tools.redaction_entry(_full_log(), "0" * 64)
    second = tools.redaction_entry(_full_log(), "0" * 64)
    assert first == second
    first["module_lines"].append(99)
    assert tools.redaction_entry(_full_log(), "0" * 64)["module_lines"] != first["module_lines"]


@pytest.mark.parametrize(
    "digest",
    [
        None,
        3,
        True,
        "",
        "0" * 63,
        "0" * 65,
        "0" * 63 + "!",
        "A" * 64,
        "z" * 64,
        "à" * 64,
        b"0" * 64,
        ["0" * 64],
    ],
)
def test_redaction_entry_refuses_a_malformed_digest(tools: Any, digest: Any) -> None:
    with pytest.raises(ValueError):
        tools.redaction_entry(_full_log(), digest)


@pytest.mark.parametrize(
    "lines",
    [
        None,
        3,
        "text",
        b"text",
        {"0": "line"},
        [1],
        [None],
        [True],
        [b"line"],
        ["line", 2],
    ],
)
def test_marker_lines_refuses_malformed_lines(tools: Any, lines: Any) -> None:
    with pytest.raises(ValueError):
        tools.marker_lines(lines)


@pytest.mark.parametrize("marker", [None, 3, True, "", b"marker"])
def test_marker_lines_refuses_a_malformed_marker(tools: Any, marker: Any) -> None:
    with pytest.raises(ValueError):
        tools.marker_lines(LOG, marker)


@pytest.mark.parametrize("expected", [-1, True, 1.0, "32", None])
def test_redaction_entry_refuses_malformed_expected_counts(
    tools: Any, expected: Any
) -> None:
    with pytest.raises(ValueError):
        tools.redaction_entry(
            _full_log(), "0" * 64, expected_module_lines=expected
        )
    with pytest.raises(ValueError):
        tools.redaction_entry(
            _full_log(), "0" * 64, expected_function_lines=expected
        )


def test_checked_returns_the_name_of_equal_values(tools: Any) -> None:
    assert tools.checked("request", ["a", "a"]) == "request"
    assert tools.checked("review", ("x", "x", "x")) == "review"
    assert tools.checked("none", [None, None]) == "none"


@pytest.mark.parametrize(
    "values",
    [
        [],
        ["a"],
        ["a", "b"],
        [None, "SKIPPED"],
        [True, 1],
        [1, 1.0],
        "aa",
        b"aa",
        None,
        {"a": "a"},
    ],
)
def test_checked_refuses_fewer_than_two_values_different_values_or_malformed_values(
    tools: Any, values: Any
) -> None:
    with pytest.raises(ValueError):
        tools.checked("check", values)


@pytest.mark.parametrize("name", [None, 3, True, "", b"name"])
def test_checked_refuses_a_malformed_name(tools: Any, name: Any) -> None:
    with pytest.raises(ValueError):
        tools.checked(name, ["a", "a"])
