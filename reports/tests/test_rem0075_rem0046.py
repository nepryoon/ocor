"""Oracles for the reverse traceability index of the tests, from REM-0046.

Row 276 of the OCOR-DEV-REM-0075 inventory, ``rem-0046/build_reverse_index.py``.
The comprehensions and the assertions of the source are transcribed in the
oracles; nothing outside the standard library is imported.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0046.py"

RID = re.compile(r"\b(?:BR|FR|NFR)-\d{3}\b")
ROW = re.compile(r"^\| `?((?:BR|FR|NFR)-\d{3})`? \|", re.M)
TASK_SOURCE = "docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json"

REGISTER_IDS = (
    [f"BR-{index:03d}" for index in range(1, 101)]
    + [f"FR-{index:03d}" for index in range(1, 151)]
    + [f"NFR-{index:03d}" for index in range(1, 36)]
)


def _register_text(ids: list[str], *, ticks: bool = True) -> str:
    if ticks:
        return "".join(f"| `{requirement}` | x |\n" for requirement in ids)
    return "".join(f"| {requirement} | x |\n" for requirement in ids)


def _oracle_index(
    files: list[dict[str, str]],
    register_text: str,
    tasks: list[dict[str, Any]],
    records: list[dict[str, Any]],
    curated: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    """The loop of the source, transcribed."""
    reg = set(ROW.findall(register_text))
    assert len(reg) == 285
    by_id = {task["id"]: task for task in tasks}
    out: list[dict[str, Any]] = []
    gaps: list[str] = []
    for entry in sorted(files, key=lambda row: row["path"]):
        f, source = entry["path"], entry["source"]
        basis: dict[str, list[dict[str, str]]] = {}
        named = sorted(set(RID.findall(source)) & reg)
        for r in named:
            basis.setdefault(r, []).append({"kind": "named_in_test"})
        owners = [task["id"] for task in tasks if f in task["expected_file_areas"]]
        match = re.search(r"/test_ocor_dev_(\d{4})\.py$", f)
        if (
            match
            and f"OCOR-DEV-{match.group(1)}" in by_id
            and f"OCOR-DEV-{match.group(1)}" not in owners
        ):
            owners.append(f"OCOR-DEV-{match.group(1)}")
        for tid in owners:
            for r in by_id[tid]["requirement_ids"]:
                basis.setdefault(r, []).append(
                    {"kind": "task_binding", "task_id": tid, "source": TASK_SOURCE}
                )
        match = re.search(r"test_(?:ocor_dev_)?rem_?(\d{4})", f)
        if match:
            for record in sorted(
                [
                    row
                    for row in records
                    if row["task_id"] == f"OCOR-DEV-REM-{match.group(1)}"
                ],
                key=lambda row: row["source"],
            ):
                data = record["requirement_results"]
                ids = (
                    {
                        str(case.get("requirement_id"))
                        for case in data
                        if isinstance(case, dict)
                    }
                    if isinstance(data, list)
                    else set()
                )
                for r in sorted(ids & reg):
                    basis.setdefault(r, []).append(
                        {
                            "kind": "remediation_record",
                            "task_id": f"OCOR-DEV-REM-{match.group(1)}",
                            "source": record["source"],
                        }
                    )
        if not basis and f in curated:
            subject_tasks, rationale = curated[f]
            for tid in subject_tasks:
                for r in by_id[tid]["requirement_ids"]:
                    basis.setdefault(r, []).append(
                        {
                            "kind": "subject_task",
                            "task_id": tid,
                            "rationale": rationale,
                            "source": TASK_SOURCE,
                        }
                    )
        if not basis:
            gaps.append(f)
            continue
        out.append(
            {
                "path": f,
                "requirement_ids": sorted(basis),
                "basis": {r: basis[r] for r in sorted(basis)},
            }
        )
    return out, gaps


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0046", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _world() -> dict[str, Any]:
    return {
        "files": [
            {
                "path": "ocor-runtime/tests/test_alpha.py",
                "source": "covers BR-001 and BR-001 again, not FR-999",
            },
            {"path": "reports/tests/test_ocor_dev_0001.py", "source": ""},
            {"path": "reports/tests/test_ocor_dev_0002.py", "source": ""},
            {"path": "reports/tests/test_rem_0046_widget.py", "source": ""},
            {"path": "reports/tests/test_curated.py", "source": ""},
        ],
        "tasks": [
            {
                "id": "OCOR-DEV-0001",
                "expected_file_areas": ["reports/tests/test_ocor_dev_0001.py"],
                "requirement_ids": ["FR-002", "NFR-003"],
            },
            {
                "id": "OCOR-DEV-0002",
                "expected_file_areas": [],
                "requirement_ids": ["BR-001"],
            },
        ],
        "records": [
            {
                "task_id": "OCOR-DEV-REM-0046",
                "source": "reports/assurance/OCOR-DEV-REM-0046-RCCAD/z.json",
                "requirement_results": [{"requirement_id": "BR-001"}],
            },
            {
                "task_id": "OCOR-DEV-REM-0046",
                "source": "reports/assurance/OCOR-DEV-REM-0046-RCCAD/a.json",
                "requirement_results": {"not": "a list"},
            },
            {
                "task_id": "OCOR-DEV-REM-0099",
                "source": "reports/assurance/OCOR-DEV-REM-0099-RCCAD/a.json",
                "requirement_results": [{"requirement_id": "FR-002"}],
            },
        ],
        "curated": {
            "reports/tests/test_curated.py": [
                ["OCOR-DEV-0002"],
                "exercises the deliverable",
            ]
        },
    }


def test_register_requirements_reads_every_row(tools: Any) -> None:
    text = _register_text(REGISTER_IDS) + "| `BR-001` | duplicate |\n"
    assert tools.register_requirements(text) == sorted(REGISTER_IDS)
    assert tools.register_requirements(_register_text(REGISTER_IDS, ticks=False)) == sorted(
        REGISTER_IDS
    )


@pytest.mark.parametrize("ids", [[], REGISTER_IDS[:284], REGISTER_IDS + ["FR-151"]])
def test_register_requirements_refuses_a_different_count(
    tools: Any, ids: list[str]
) -> None:
    with pytest.raises(ValueError):
        tools.register_requirements(_register_text(ids))


@pytest.mark.parametrize("text", [None, 3, True, b"| BR-001 |"])
def test_register_requirements_refuses_malformed_text(tools: Any, text: Any) -> None:
    with pytest.raises(ValueError):
        tools.register_requirements(text)


def test_named_requirements_intersects_the_register(tools: Any) -> None:
    source = "BR-001 BR-001 FR-999 NFR-003 xFR-002"
    assert tools.named_requirements(source, ["BR-001", "FR-002", "NFR-003"]) == [
        "BR-001",
        "NFR-003",
    ]
    assert tools.named_requirements("", ["BR-001"]) == []
    assert tools.named_requirements("BR-001", []) == []


@pytest.mark.parametrize(
    ("source", "known"),
    [
        (None, ["BR-001"]),
        ("BR-001", "BR-001"),
        ("BR-001", [None]),
        ("BR-001", ["BR-1"]),
        ("BR-001", [True]),
    ],
)
def test_named_requirements_refuses_malformed_input(
    tools: Any, source: Any, known: Any
) -> None:
    with pytest.raises(ValueError):
        tools.named_requirements(source, known)


def test_owning_tasks_follows_the_backlog_order_and_the_dev_name(tools: Any) -> None:
    tasks = [
        {
            "id": "OCOR-DEV-0001",
            "expected_file_areas": ["reports/tests/test_ocor_dev_0002.py"],
            "requirement_ids": ["BR-001"],
        },
        {
            "id": "OCOR-DEV-0002",
            "expected_file_areas": ["reports/tests/test_ocor_dev_0002.py"],
            "requirement_ids": ["FR-002"],
        },
    ]
    assert tools.owning_tasks("reports/tests/test_ocor_dev_0002.py", tasks) == [
        "OCOR-DEV-0001",
        "OCOR-DEV-0002",
    ]
    # The dev-name fallback needs the task in the backlog and is not repeated.
    assert tools.owning_tasks("reports/tests/test_ocor_dev_0003.py", tasks) == []
    assert tools.owning_tasks("reports/tests/xtest_ocor_dev_0002.py", tasks) == []
    assert tools.owning_tasks("reports/tests/other.py", tasks) == []


def test_owning_tasks_refuses_malformed_tasks(tools: Any) -> None:
    good = {
        "id": "OCOR-DEV-0001",
        "expected_file_areas": [],
        "requirement_ids": [],
    }
    for bad in (
        [dict(good, id=None)],
        [dict(good, expected_file_areas="a")],
        [dict(good, requirement_ids=["x"])],
        [good, dict(good)],
        "tasks",
        [None],
    ):
        with pytest.raises(ValueError):
            tools.owning_tasks("a.py", bad)


def test_remediation_bindings_are_sorted_by_record_path(tools: Any) -> None:
    records = _world()["records"]
    bindings = tools.remediation_bindings(
        "reports/tests/test_rem_0046_widget.py", ["BR-001", "FR-002"], records
    )
    assert bindings == [
        {
            "requirement_id": "BR-001",
            "kind": "remediation_record",
            "task_id": "OCOR-DEV-REM-0046",
            "source": "reports/assurance/OCOR-DEV-REM-0046-RCCAD/z.json",
        }
    ]
    assert tools.remediation_bindings("reports/tests/test_plain.py", ["BR-001"], records) == []


@pytest.mark.parametrize(
    "records",
    [
        "records",
        [None],
        [{"task_id": None, "source": "a", "requirement_results": []}],
        [{"task_id": "OCOR-DEV-REM-0046", "source": "", "requirement_results": []}],
        [
            {
                "task_id": "OCOR-DEV-REM-0046",
                "source": "a",
                "requirement_results": [{"requirement_id": 1}],
            }
        ],
        [
            {
                "task_id": "OCOR-DEV-REM-0046",
                "source": "a",
                "requirement_results": ["BR-001"],
            }
        ],
    ],
)
def test_remediation_bindings_refuses_malformed_records(
    tools: Any, records: Any
) -> None:
    with pytest.raises(ValueError):
        tools.remediation_bindings("test_rem_0046.py", ["BR-001"], records)


def test_remediation_bindings_refuse_a_text_that_is_not_a_requirement(
    tools: Any,
) -> None:
    # The source stringifies the value and intersects it with the register, so
    # an arbitrary text binds nothing. The port refuses it as a wrong shape:
    # the divergence is declared in the contract table.
    records = [
        {
            "task_id": "OCOR-DEV-REM-0046",
            "source": "a",
            "requirement_results": [{"requirement_id": "not-a-requirement"}],
        }
    ]
    with pytest.raises(ValueError):
        tools.remediation_bindings("test_rem_0046.py", ["BR-001"], records)


@pytest.mark.parametrize("case", [{"requirement_id": None}, {"other": "BR-001"}])
def test_remediation_bindings_ignore_a_null_or_absent_requirement_id(
    tools: Any, case: dict[str, Any]
) -> None:
    # The sealed records of REM-0044 and REM-0045 carry cases bound to a
    # normative element with requirement_id null: the source stringifies None
    # and binds nothing. Null or absent must not raise and must not hide the
    # bindings of the other entries.
    records = [
        {
            "task_id": "OCOR-DEV-REM-0046",
            "source": "a",
            "requirement_results": [case, {"requirement_id": "BR-001"}],
        }
    ]
    assert tools.remediation_bindings("test_rem_0046.py", ["BR-001"], records) == [
        {
            "requirement_id": "BR-001",
            "kind": "remediation_record",
            "task_id": "OCOR-DEV-REM-0046",
            "source": "a",
        }
    ]


def test_subject_bindings_only_for_the_curated_path(tools: Any) -> None:
    world = _world()
    bindings = tools.subject_bindings(
        "reports/tests/test_curated.py", world["tasks"], world["curated"]
    )
    assert bindings == [
        {
            "requirement_id": "BR-001",
            "kind": "subject_task",
            "task_id": "OCOR-DEV-0002",
            "rationale": "exercises the deliverable",
            "source": TASK_SOURCE,
        }
    ]
    assert tools.subject_bindings("other.py", world["tasks"], world["curated"]) == []


def test_subject_bindings_refuse_an_unknown_subject_task(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.subject_bindings(
            "reports/tests/test_curated.py",
            _world()["tasks"],
            {"reports/tests/test_curated.py": [["OCOR-DEV-0999"], "why"]},
        )


def test_build_index_matches_the_source_oracle(tools: Any) -> None:
    world = _world()
    register_text = _register_text(REGISTER_IDS)
    result = tools.build_index(
        world["files"],
        register_text,
        world["tasks"],
        world["records"],
        world["curated"],
    )
    expected, gaps = _oracle_index(
        world["files"],
        register_text,
        world["tasks"],
        world["records"],
        world["curated"],
    )
    assert gaps == []
    assert result["status"] == "WRITTEN"
    assert result["gaps"] == []
    assert result["tests"] == expected
    index = result["index"]
    assert set(index) == {
        "index_id",
        "nature",
        "produced_by",
        "basis_kinds",
        "requirement_register",
        "schema_version",
        "tests",
    }
    assert index["index_id"] == "OCOR-TEST-REVERSE-TRACEABILITY-INDEX"
    assert index["schema_version"] == "1.0"
    assert index["tests"] == expected
    alpha = next(row for row in expected if row["path"].endswith("test_alpha.py"))
    assert alpha == {
        "path": "ocor-runtime/tests/test_alpha.py",
        "requirement_ids": ["BR-001"],
        "basis": {"BR-001": [{"kind": "named_in_test"}]},
    }


def test_build_index_returns_the_gaps_without_an_index(tools: Any) -> None:
    world = _world()
    world["files"].append({"path": "reports/tests/test_gap.py", "source": ""})
    result = tools.build_index(
        world["files"],
        _register_text(REGISTER_IDS),
        world["tasks"],
        world["records"],
        world["curated"],
    )
    assert result["status"] == "GAPS"
    assert result["gaps"] == ["reports/tests/test_gap.py"]
    assert result["index"] is None
    assert tools.GAP_EXIT == 2


@pytest.mark.parametrize(
    "files",
    [
        "files",
        [None],
        [{"path": "", "source": ""}],
        [{"path": "a.py", "source": None}],
        [{"path": "a.py", "source": ""}, {"path": "a.py", "source": ""}],
    ],
)
def test_build_index_refuses_malformed_files(tools: Any, files: Any) -> None:
    world = _world()
    with pytest.raises(ValueError):
        tools.build_index(
            files,
            _register_text(REGISTER_IDS),
            world["tasks"],
            world["records"],
            world["curated"],
        )


def test_render_index_is_the_canonical_json(tools: Any) -> None:
    index = {"b": 1, "a": ["x"]}
    assert tools.render_index(index) == json.dumps(index, indent=2, sort_keys=True) + "\n"
    assert json.loads(tools.render_index(index)) == index


@pytest.mark.parametrize("index", [None, [], "{}", {"a": {1, 2}}])
def test_render_index_refuses_malformed_or_unserialisable_input(
    tools: Any, index: Any
) -> None:
    with pytest.raises(ValueError):
        tools.render_index(index)
