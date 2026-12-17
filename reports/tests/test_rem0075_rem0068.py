"""Oracles for the analysis-point projection of the assigned cycle 2 of REM-0068.

Row 197 of the OCOR-DEV-REM-0075 inventory, ``rem-0068-ciclo2/record_cycle2.py``.
The source table is transcribed in part; nothing outside the standard library is
imported by the oracles.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0068.py"

# Transcribed from the source table POINTS, in its order: one point per
# disposition family used by the oracle below.
POINTS = [
    (
        "A. Contract: coordinates, the three entries and select_graph, identity and migration, classes and oracle, resolved and open points",
        "USED_AS_DATA",
        "Read as the description of the contract in force.",
    ),
    (
        "C.4 A residual risk of divergence between the adapters",
        "AGREED_NOT_ADOPTED",
        "A maintenance risk without a finding of the verifier and without a RED.",
    ),
    (
        "C.6 The three HEADs are distinct",
        "FOLLOWED",
        "Execution commit, campaign HEAD of cycle 1 and verified HEAD are recorded apart in candidate.",
    ),
]


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0068", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_points_projection_matches_the_source_comprehension(tools: Any) -> None:
    expected = [{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]
    assert tools.analysis_points(POINTS) == expected
    assert [row["point"] for row in tools.analysis_points(POINTS)] == [
        triple[0] for triple in POINTS
    ]
    assert tools.analysis_points([]) == []


def test_record_points_ignores_the_extra_key_and_keeps_the_order(tools: Any) -> None:
    entries = [
        {
            "point": POINTS[0][0],
            "disposition": POINTS[0][1],
            "note": POINTS[0][2],
            "after_the_preventive_review": {"note": "added later"},
        },
        {"point": POINTS[2][0], "disposition": POINTS[2][1], "note": POINTS[2][2]},
    ]
    assert tools.record_points(entries) == [
        (POINTS[0][0], POINTS[0][1], POINTS[0][2]),
        (POINTS[2][0], POINTS[2][1], POINTS[2][2]),
    ]


def test_points_coincide_accepts_the_same_sequence(tools: Any) -> None:
    expected = [{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]
    assert tools.points_coincide(POINTS, expected) is True
    assert tools.points_coincide([], []) is True


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda rows: list(reversed(rows)), id="permutation"),
        pytest.param(
            lambda rows: rows[:1]
            + [{**rows[1], "note": rows[1]["note"] + " Changed."}]
            + rows[2:],
            id="substitution",
        ),
        pytest.param(lambda rows: rows[:2], id="omission"),
        pytest.param(
            lambda rows: rows + [{"point": "Extra", "disposition": "FOLLOWED", "note": "Extra."}],
            id="addition",
        ),
        pytest.param(lambda rows: rows + [dict(rows[0])], id="duplication"),
        pytest.param(
            lambda rows: rows[:1]
            + [{**rows[1], "point": "C.4 A different point"}]
            + rows[2:],
            id="renamed-point",
        ),
    ],
)
def test_points_coincide_rejects_every_divergence(tools: Any, mutate: Any) -> None:
    expected = [{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]
    assert tools.points_coincide(POINTS, mutate(expected)) is False


@pytest.mark.parametrize(
    "value",
    [
        None,
        "text",
        b"text",
        {"point": "a"},
        3,
        [None],
        [("only", "two")],
        [("a", "b", "c", "d")],
        [("a", "b", 3)],
        [(True, "b", "c")],
        [("", "b", "c")],
        [("a", "b", "")],
    ],
)
def test_analysis_points_rejects_malformed_input(tools: Any, value: object) -> None:
    with pytest.raises(ValueError):
        tools.analysis_points(value)


@pytest.mark.parametrize(
    "value",
    [
        None,
        "text",
        b"text",
        [None],
        [["not", "a", "mapping"]],
        [{"point": "a", "disposition": "b"}],
        [{"point": 1, "disposition": "b", "note": "c"}],
        [{"point": "a", "disposition": "b", "note": ""}],
        [{"point": "a", "disposition": None, "note": "c"}],
    ],
)
def test_record_points_rejects_malformed_input(tools: Any, value: object) -> None:
    with pytest.raises(ValueError):
        tools.record_points(value)


def test_points_coincide_rejects_malformed_input_on_either_side(tools: Any) -> None:
    expected = [{"disposition": d, "note": n, "point": p} for p, d, n in POINTS]
    with pytest.raises(ValueError):
        tools.points_coincide(None, expected)
    with pytest.raises(ValueError):
        tools.points_coincide(POINTS, [None])


def test_the_projection_is_deterministic_and_returns_new_objects(tools: Any) -> None:
    first = tools.analysis_points(POINTS)
    second = tools.analysis_points(POINTS)
    assert first == second
    first[0]["note"] = "mutated"
    assert tools.analysis_points(POINTS)[0]["note"] == POINTS[0][2]
