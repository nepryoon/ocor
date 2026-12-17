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


# Row 298: rem-0068-ciclo1/record/scans.py.
SCANS_SHA256 = "4f7c9ff7e24c99fc0b2099a6b9ce148a7919f27728102d306591fb6d612f32fd"
SCANS_SCRIPT = "scripts/validate_current_evidence_head.py"
SCANS_CHECK_KEYS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)


def scans_cell_row(**changes: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "checks": {key: "PASS. Checked." for key in SCANS_CHECK_KEYS},
        "class_name": "C",
        "file": SCANS_SCRIPT,
        "function": "f",
        "line": 1,
        "negative_tests": ["tests/test_x.py::C::t"],
        "outcome_now": "PASS",
        "rereads_stored_data": False,
    }
    row.update(changes)
    return row


def scans_oracle_row(**changes: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "cases": 2,
        "class_name": "C",
        "function": "f",
        "line": 1,
        "oracle": "the source expression",
        "outcome": "PASS",
        "section": "S",
        "test": "tests/test_x.py::C::t2",
    }
    row.update(changes)
    return row


def scans_cells_record() -> dict[str, Any]:
    return {
        "assigned_cycle_1": {
            "self_check": {
                "cell_scan": [scans_cell_row()],
                "oracle_rows": [scans_oracle_row()],
            }
        },
        "commit": "a" * 40,
    }


def scans_collected() -> list[str]:
    return ["tests/test_x.py::C::t", "tests/test_x.py::C::t2"]


def test_scans_cells_accepts_a_coherent_record(tools: Any) -> None:
    report = tools.scans_cells(scans_cells_record(), {"f": 1}, 0, scans_collected())
    assert report["errors"] == []
    assert report["counts"] == {"FIXED": 0, "N/A": 0, "PASS": 6}
    assert report["cells"] == 6
    assert report["rows"] == 1
    assert report["oracle_rows"] == 1
    assert report["tests_cited"] == 2
    assert report["collected"] == 2
    assert report["collect_exit_code"] == 0
    assert report["execution_commit"] == "a" * 40
    assert report["section"] == "SELF-CHECK-CELL-SCAN (2026-11-09)"


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(file="other.py"), id="file"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].pop("function"), id="function-missing"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(line=9), id="line"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(negative_tests=[]), id="no-negative"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(negative_tests=["bad"]), id="bad-negative"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(checks={}), id="no-checks"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0]["checks"].update(strict_decoding=None), id="cell-not-text"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0]["checks"].update(strict_decoding="DONE. Fine."), id="unknown-kind"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0]["checks"].update(strict_decoding="N/A. Short."), id="short-reason"),
        pytest.param(lambda r: (r["assigned_cycle_1"]["self_check"]["cell_scan"][0].update(rereads_stored_data=True), r["assigned_cycle_1"]["self_check"]["cell_scan"][0]["checks"].update(strict_decoding="N/A. This path rereads stored data.")), id="n-a-on-reread"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["cell_scan"][0]["checks"].update(strict_decoding="FIXED. Done."), id="fixed-without-class"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["oracle_rows"][0].update(test="bad"), id="oracle-test"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["oracle_rows"][0].update(cases=0), id="oracle-cases"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["oracle_rows"][0].update(cases=True), id="oracle-bool-cases"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["oracle_rows"][0].update(line=7), id="oracle-line"),
        pytest.param(lambda r: r["assigned_cycle_1"]["self_check"]["oracle_rows"][0].pop("section"), id="oracle-key"),
    ],
)
def test_scans_cells_reports_failures(tools: Any, mutate: Any) -> None:
    record = scans_cells_record()
    mutate(record)
    report = tools.scans_cells(record, {"f": 1}, 0, scans_collected())
    assert report["errors"]


def test_scans_cells_reports_missing_collections_and_exit(tools: Any) -> None:
    report = tools.scans_cells(scans_cells_record(), {"f": 1}, 1, ["tests/test_x.py::C::t"])
    assert "test not collected: tests/test_x.py::C::t2" in report["errors"]
    assert "pytest --collect-only exit 1" in report["errors"]


def _oracle_cell_errors(cell: str, rereads: bool, name: str) -> list[str]:
    """Transcribed from the source loop over ``checks.items()``."""
    errors: list[str] = []
    kind = next((item for item in ("FIXED", "N/A", "PASS") if cell.startswith(item + ". ")), None)
    if kind is None:
        return [f"row 0 f/{name}: cell does not start with PASS, FIXED or N/A"]
    rest = cell[len(kind) + 2 :].strip()
    if kind == "N/A" and (len(rest) < 25 or not rest.endswith(".")):
        errors.append(f"row 0 f/{name}: N/A without a reason of one sentence")
    if kind == "N/A" and rereads and name in ("strict_decoding", "types_before_conversion", "finite_numbers"):
        errors.append(f"row 0 f/{name}: N/A on a path that rereads stored data")
    if kind == "FIXED" and "Class: " not in cell:
        errors.append(f"row 0 f/{name}: FIXED does not name the class")
    return errors


@pytest.mark.parametrize(
    "cell",
    [
        "PASS. Checked.",
        "FIXED. Class: encoding. Checked.",
        "FIXED. Checked.",
        "N/A. " + "a" * 25 + ".",
        "N/A. Short.",
        "N/A. " + "a" * 25,
        "DONE. Fine.",
        "",
    ],
)
@pytest.mark.parametrize("rereads", [False, True])
def test_scans_cells_cell_errors_match_the_source_loop(
    tools: Any, cell: str, rereads: bool
) -> None:
    record = scans_cells_record()
    row = record["assigned_cycle_1"]["self_check"]["cell_scan"][0]
    row["checks"] = {"strict_decoding": cell}
    row["rereads_stored_data"] = rereads
    report = tools.scans_cells(record, {"f": 1}, 0, scans_collected())
    assert report["errors"] == _oracle_cell_errors(cell, rereads, "strict_decoding")


@pytest.mark.parametrize(
    "arguments",
    [
        (None, {"f": 1}, 0, []),
        ({"commit": "a" * 40}, {"f": 1}, 0, []),
        (scans_cells_record(), None, 0, []),
        (scans_cells_record(), {"f": "1"}, 0, []),
        (scans_cells_record(), {}, True, []),
        (scans_cells_record(), {}, 0, [1]),
    ],
)
def test_scans_cells_rejects_malformed_input(tools: Any, arguments: tuple[Any, ...]) -> None:
    with pytest.raises(ValueError):
        tools.scans_cells(*arguments)


def scans_roles_record() -> dict[str, Any]:
    commit = "a" * 40
    identity = {"effort": "high", "model": "m", "process": "p", "vendor": "v"}
    commits = {name: {"commit": "1" * 40} for name in (
        "readme_rows", "red_class", "red_parity", "red_decided_expectations",
        "green", "readme_sentence", "tests_after_green",
    )}
    commits["tests_after_green"] = {"commit": commit}
    commits["green"] = {"commit": "1" * 40, "script_sha256": "d" * 64}
    return {
        "assigned_cycle_1": {
            "analysis": {"analyst": dict(identity)},
            "claims_unchanged": {"E1": 0, "E2": 0},
            "commits": commits,
            "decisions": {"e1_manifest_role": {"file_sha256": "f" * 64}, "roles": "roles-source"},
            "execution_commit": commit,
            "green_expectations": {"rewritten": ["one"]},
            "implementer": dict(identity),
            "implementers_of_the_unit": [dict(identity)],
            "preventive_review": {"assignment": "roles-source", "reviewer": dict(identity)},
            "roles_source": "roles-source",
            "verdict_under_repair": {"id": "verdict-id"},
            "verifier": {"excluded_vendors": ["v"], "vendor": "w"},
            "vf004_schema_conformance": "NOT_CORRECTED",
        },
        "claims": {"E1": 0, "E2": 0},
        "commit": commit,
        "commit_role": ["verdict-id"],
        "inputs": {SCANS_SCRIPT: "d" * 64},
    }


def scans_ancestors() -> list[str]:
    return ["a" * 40, "1" * 40]


def test_scans_roles_accepts_a_coherent_record(tools: Any) -> None:
    report = tools.scans_roles(scans_roles_record(), scans_ancestors())
    assert report["errors"] == []
    assert report["compared"] == 24
    assert report["section"] == "RECORD-ROLES-COHERENCE-SCAN (2026-11-09)"
    assert report["execution_commit"] == "a" * 40


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda r: r["assigned_cycle_1"].update(execution_commit="b" * 40), id="execution-commit"),
        pytest.param(lambda r: r["assigned_cycle_1"]["commits"]["tests_after_green"].update(commit="b" * 40), id="tests-commit"),
        pytest.param(lambda r: r["assigned_cycle_1"]["commits"]["green"].update(script_sha256="e" * 64), id="green-digest"),
        pytest.param(lambda r: r["assigned_cycle_1"]["implementers_of_the_unit"].append({"effort": "e", "model": "m", "process": "p", "vendor": "v"}), id="last-implementer"),
        pytest.param(lambda r: r["assigned_cycle_1"]["analysis"]["analyst"].update(model="other"), id="analyst-model"),
        pytest.param(lambda r: r["assigned_cycle_1"].update(roles_source="other"), id="roles-source"),
        pytest.param(lambda r: r["assigned_cycle_1"]["preventive_review"].update(assignment="other"), id="assignment"),
        pytest.param(lambda r: r["assigned_cycle_1"]["verdict_under_repair"].update(id="other"), id="verdict"),
        pytest.param(lambda r: r["assigned_cycle_1"].update(claims_unchanged={"E1": 1}), id="claims"),
        pytest.param(lambda r: r["assigned_cycle_1"].update(vf004_schema_conformance="PASS"), id="vf004"),
        pytest.param(lambda r: r["assigned_cycle_1"]["green_expectations"].update(rewritten=[]), id="rewritten"),
        pytest.param(lambda r: r["assigned_cycle_1"]["decisions"]["e1_manifest_role"].update(file_sha256="short"), id="manifest-digest"),
        pytest.param(lambda r: r["assigned_cycle_1"]["verifier"].update(excluded_vendors=[]), id="excluded-vendors"),
        pytest.param(lambda r: r["assigned_cycle_1"]["verifier"].update(vendor="v"), id="verifier-vendor"),
        pytest.param(lambda r: r["assigned_cycle_1"]["implementer"].update(extra="x"), id="implementer-keys"),
    ],
)
def test_scans_roles_reports_each_divergence(tools: Any, mutate: Any) -> None:
    record = scans_roles_record()
    mutate(record)
    report = tools.scans_roles(record, scans_ancestors())
    assert report["errors"]


def test_scans_roles_requires_every_ancestor(tools: Any) -> None:
    report = tools.scans_roles(scans_roles_record(), [])
    assert len([error for error in report["errors"] if "is not an ancestor" in error]) == 7


@pytest.mark.parametrize(
    "record, ancestors",
    [
        (None, []),
        ({"commit": "a" * 40}, []),
        (scans_roles_record(), None),
        (scans_roles_record(), [1]),
    ],
)
def test_scans_roles_rejects_malformed_input(tools: Any, record: Any, ancestors: Any) -> None:
    with pytest.raises(ValueError):
        tools.scans_roles(record, ancestors)


def scans_paths_record() -> dict[str, Any]:
    return {
        "assigned_cycle_1": {
            "path_inventory": {
                "changeset_files": ["src/a.py"],
                "changed_functions": ["f"],
                "function_and_class_count": 2,
                "helpers_without_a_row": [],
                "lines": {"C": 5, "f": 1},
                "new_functions": ["C"],
                "removed_functions": [],
            },
            "self_check": {"cell_scan": [{"function": "C"}, {"function": "f"}]},
        },
        "commit": "a" * 40,
    }


SCANS_SCRIPT_SOURCE = "def f():\n    pass\n\n\nclass C:\n    def g(self):\n        pass\n"
SCANS_OLD_SCRIPT_SOURCE = "def f():\n    pass\n"


def test_scans_paths_accepts_a_coherent_record(tools: Any) -> None:
    report = tools.scans_paths(
        scans_paths_record(), SCANS_SCRIPT_SOURCE, SCANS_OLD_SCRIPT_SOURCE, ["src/a.py"]
    )
    assert report["errors"] == []
    assert report["function_and_class_count"] == 2
    assert report["new_functions_measured"] == ["C"]
    assert report["rows"] == 2
    assert report["changed_files_measured"] == ["src/a.py"]
    assert report["section"] == "SELF-CHECK-PATH-INVENTORY (2026-11-09)"


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"].update(function_and_class_count=3), id="count"),
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"]["lines"].update(f=9), id="line"),
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"].update(new_functions=["missing"]), id="new-missing"),
        pytest.param(lambda r: (r["assigned_cycle_1"]["path_inventory"].update(changed_functions=["C"]), r["assigned_cycle_1"]["self_check"]["cell_scan"].pop(0)), id="no-row"),
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"].update(removed_functions=["f"]), id="removed"),
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"].update(new_functions=[]), id="added"),
        pytest.param(lambda r: r["assigned_cycle_1"]["path_inventory"].update(changeset_files=[]), id="unlisted"),
    ],
)
def test_scans_paths_reports_each_divergence(tools: Any, mutate: Any) -> None:
    record = scans_paths_record()
    mutate(record)
    report = tools.scans_paths(record, SCANS_SCRIPT_SOURCE, SCANS_OLD_SCRIPT_SOURCE, ["src/a.py"])
    assert report["errors"]


def test_scans_paths_accepts_a_written_reason_instead_of_a_row(tools: Any) -> None:
    record = scans_paths_record()
    record["assigned_cycle_1"]["path_inventory"]["changed_functions"] = ["helper"]
    record["assigned_cycle_1"]["path_inventory"]["helpers_without_a_row"] = ["helper"]
    source = SCANS_SCRIPT_SOURCE + "\n\ndef helper():\n    pass\n"
    record["assigned_cycle_1"]["path_inventory"]["function_and_class_count"] = 3
    record["assigned_cycle_1"]["path_inventory"]["lines"]["helper"] = 10
    record["assigned_cycle_1"]["path_inventory"]["new_functions"] = ["C", "helper"]
    report = tools.scans_paths(record, source, SCANS_OLD_SCRIPT_SOURCE, ["src/a.py"])
    assert report["errors"] == []


@pytest.mark.parametrize(
    "arguments",
    [
        (None, SCANS_SCRIPT_SOURCE, SCANS_OLD_SCRIPT_SOURCE, []),
        (scans_paths_record(), None, SCANS_OLD_SCRIPT_SOURCE, []),
        (scans_paths_record(), "def broken(", SCANS_OLD_SCRIPT_SOURCE, []),
        (scans_paths_record(), SCANS_SCRIPT_SOURCE, None, []),
        (scans_paths_record(), SCANS_SCRIPT_SOURCE, SCANS_OLD_SCRIPT_SOURCE, [1]),
        ({"commit": "a" * 40}, SCANS_SCRIPT_SOURCE, SCANS_OLD_SCRIPT_SOURCE, []),
    ],
)
def test_scans_paths_rejects_malformed_input(tools: Any, arguments: tuple[Any, ...]) -> None:
    with pytest.raises(ValueError):
        tools.scans_paths(*arguments)
