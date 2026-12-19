"""G7-REVIEW-AND-CANDIDATE-CRITERIA §§1–4, 6 and FABLE52-PLAN-STATE-DOC-REFRESH A1/B1. Planning checks only."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import runpy
import tomllib
from graphlib import TopologicalSorter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "docs/development_plan"
REGISTER = "ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md"
APPROVED = ROOT / "reports/assurance/OCOR-DEV-REM-0046-RCCAD/OCOR-DEV-REM-0046.json"
ANCHORS = {
    "OCOR-DEV-0068": {"BR-003": 18, "NFR-003": 25, "NFR-090": 429, "NFR-092": 431, "NFR-093": 433},
    "OCOR-DEV-0069": {
        "BR-016": 434, "NFR-003": 25, "NFR-009": 68, "NFR-050": 318, "NFR-093": 433, "BR-012": 69, "NFR-011": 85,
    },
}


@pytest.mark.parametrize("task_id", ANCHORS)
def test_g7_cases_from_register_and_trace_plan(task_id: str) -> None:
    tasks = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
    task = next(item for item in tasks if item["id"] == task_id)
    assert task["requirement_ids"] == list(ANCHORS[task_id])
    raw = APPROVED.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "d097c0dd86b85ef7e06d760bfc2fde9f44cd7d374b8a86c53b9e188e60be026c"
    criteria = json.loads(raw)["proposed_criteria_not_in_backlog"][task_id]
    lines = (ROOT / REGISTER).read_text(encoding="utf-8").splitlines()
    with (PLAN / "OCOR_TRACEABILITY_PLAN.csv").open(encoding="utf-8", newline="") as stream:
        trace = {r["requirement_id"]: r for r in csv.DictReader(stream)}
    for case, proposal, rid in zip(task["requirement_cases"], criteria, ANCHORS[task_id], strict=True):
        line = ANCHORS[task_id][rid]
        assert proposal["requirement_id"] == rid and proposal["register_line"] == line
        cells = [cell.strip() for cell in lines[line - 1].strip("|").split("|")]
        assert cells[0].strip("`") == rid
        header = next(row for row in reversed(lines[:line - 1]) if "| Priorità |" in row)
        row = dict(zip([key.strip() for key in header.strip("|").split("|")], cells, strict=True))
        assert row["Priorità"] == "P0" and "PoC" in trace[rid]["register_release"]
        assert trace[rid]["register_release"] == row.get("Release", row.get("Release target"))
        assert trace[rid]["register_method"] == row.get("Metodo", row.get("Metodo di verifica"))
        assert case == {
            "requirement_id": rid,
            "acceptance_criterion": {"path": REGISTER, "lines": str(line)},
            "register_method": trace[rid]["register_method"],
            "method_kind": trace[rid]["method_kind"],
            "priority": "P0",
            "release": trace[rid]["register_release"],
            "expected_evidence": f"reports/evidence/G7/{rid}.json + raw-log hash",
            "implementation_task": trace[rid]["implementation_task"],
        }
        assert any(rid in text and proposal["criterion"] in text for text in task["acceptance_criteria"])

    area = "review_package" if task_id.endswith("68") else "poc_go_candidate"
    assert f"reports/evidence/G7/{area}/" in task["expected_file_areas"]
    rules = " ".join(task["acceptance_criteria"])
    assert "method_evidence" in rules and "NFR-004" in rules and "§7.3" in rules
    if task_id.endswith("68"):
        assert "preregistered before the blind run" in rules
        assert "at least 10%" in rules and "seed" in rules
        assert "independent_review.md" in rules and "three" in rules
    else:
        assert "preregistered workload manifest" in rules
        assert "PROPOSED - AWAITING PRODUCT OWNER DECISION" in rules


@pytest.mark.parametrize("task_id", ANCHORS)
@pytest.mark.parametrize("fault", ["generic", "missing", "duplicate", "reordered"])
def test_aff010_checks_g7_bindings(task_id: str, fault: str) -> None:
    check = runpy.run_path(str(ROOT / "scripts/validate_rccad.py"))["aff010_binding_findings"]
    ids = list(ANCHORS[task_id])
    cases = [{"requirement_id": rid} for rid in ids]
    task = {"id": task_id, "requirement_ids": ids, "requirement_cases": cases}
    assert check({"tasks": [task]}, []) == []
    if fault == "generic":
        task["requirement_ids"] = ["BR-003"]
        task["requirement_cases"] = [{"requirement_id": "BR-003"}]
    elif fault == "missing":
        cases.pop()
    elif fault == "duplicate":
        cases.append(cases[0])
    else:
        cases.reverse()
    findings = check({"tasks": [task]}, [])
    assert [subject for subject, _ in findings] == [task_id]


@pytest.mark.parametrize("fault", ["record", "line", "priority", "release", "duplicate", "absent", "ledger", "unbound"])
def test_generation_rejects_bad_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    generator = runpy.run_path(str(ROOT / "scripts/build_ocor_development_plan.py"))
    apply = generator["apply_g7_criteria"]
    register = generator["requirement_register"]()
    tasks = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
    by_num = {int(task["id"][-4:]): task for task in tasks}
    if fault == "record":
        path = tmp_path / APPROVED.relative_to(ROOT)
        path.parent.mkdir(parents=True)
        path.write_bytes(APPROVED.read_bytes() + b" ")
        monkeypatch.setitem(apply.__globals__, "ROOT", tmp_path)
    elif fault in ("line", "priority", "release"):
        register["NFR-092"][fault] = {"line": 430, "priority": "P1", "release": "MVP"}[fault]
    else:
        name = "OCOR_TRACEABILITY_PLAN.csv"
        with (PLAN / name).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        row = next(item for item in rows if item["requirement_id"] == "NFR-092")
        if fault == "duplicate":
            rows.append(row)
        elif fault == "absent":
            rows.remove(row)
        else:
            row["implementation_task"] = "OCOR-DEV-0067" if fault == "ledger" else "OCOR-DEV-0001"
        with (tmp_path / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        monkeypatch.setitem(apply.__globals__, "PLAN_DIR", tmp_path)
    with pytest.raises(ValueError, match="approved REM-0046|Register anchor|Traceability plan|implementation binding"):
        apply(by_num, register)


CSV_BOUND = {
    "FR-046", "FR-047", "FR-048", "FR-138", "FR-140", "FR-142", "FR-148", "FR-150",
    "FR-156", "NFR-014", "NFR-039", "NFR-045", "NFR-056", "NFR-064", "NFR-070", "NFR-072",
}
EXPLICIT_RULES = {"FR-047", "FR-150", "NFR-014"}


def test_csv_assignments_bind_the_sixteen_generated_tasks() -> None:
    """OCOR-DEV-REM-0077-MATRIX-GENERATOR-PARITY A1: the CSV task is authoritative for the sixteen."""
    generator = runpy.run_path(str(ROOT / "scripts/build_ocor_development_plan.py"))
    matrix = json.loads((ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json").read_bytes())
    tasks = generator["build_tasks"](matrix["rows"])
    with (PLAN / "OCOR_TRACEABILITY_PLAN.csv").open(encoding="utf-8", newline="") as stream:
        owners = {row["requirement_id"]: row["implementation_task"] for row in csv.DictReader(stream)}
    assert len(CSV_BOUND) == 16
    for rid in sorted(CSV_BOUND - EXPLICIT_RULES):
        holders = [task["id"] for task in tasks if task["delivery_gate"] not in {"G6", "G7"} and rid in task["requirement_ids"]]
        assert holders == [owners[rid]], rid


@pytest.mark.parametrize("fault", ["absent", "duplicate", "unknown", "malformed"])
def test_generation_rejects_bad_csv_assignments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    generator = runpy.run_path(str(ROOT / "scripts/build_ocor_development_plan.py"))
    build = generator["build_tasks"]
    matrix = json.loads((ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json").read_bytes())
    with (PLAN / "OCOR_TRACEABILITY_PLAN.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    row = next(item for item in rows if item["requirement_id"] == "FR-046")
    if fault == "duplicate":
        rows.append(dict(row))
    elif fault == "absent":
        rows.remove(row)
    elif fault == "malformed":
        row["implementation_task"] = "OCOR-DEV-XX"
    else:
        row["implementation_task"] = "OCOR-DEV-9999"
    with (tmp_path / "OCOR_TRACEABILITY_PLAN.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setitem(build.__globals__, "PLAN_DIR", tmp_path)
    with pytest.raises(ValueError, match="traceability plan|implementation task"):
        build(matrix["rows"])


def test_plan_matches_generator_bytes_and_backlog(tmp_path: Path) -> None:
    generator = runpy.run_path(str(ROOT / "scripts/build_ocor_development_plan.py"))
    backlog = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())
    matrix = ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json"
    tasks = generator["build_tasks"](json.loads(matrix.read_bytes())["rows"])
    assert tasks == backlog["tasks"]
    target = tmp_path / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md"
    generator["write_text"](target, generator["plan_md"](backlog, tasks))
    assert target.read_bytes() == (PLAN / target.name).read_bytes()


def test_plan_task_count() -> None:
    tasks = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
    text = (PLAN / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md").read_text(encoding="utf-8")
    assert len(tasks) == 84 and f"{len(tasks)}-task backlog" in text


def test_plan_lists_all_gates_and_g2_infrastructure() -> None:
    tasks = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
    text = (PLAN / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md").read_text(encoding="utf-8")
    table = text.split("| Gate | Required tasks |", 1)[1].split("\n\n", 1)[0]
    rows = [line.split(" | ") for line in table.splitlines()[2:]]
    assert len(rows) == 8
    for i, row in enumerate(rows):
        gate = f"G{i}"
        expected = [t for t in tasks if t["delivery_gate"] == gate]
        assert row[0] == f"| {gate}"
        assert row[1].split(", ") == [t["id"] for t in expected]
        if gate == "G2":
            assert len(expected) == 28
            assert sum(t["title"].startswith("SPIKE ") for t in expected) == 13
            assert "G2 includes 13 spikes and 15 infrastructure tasks" in text


def test_plan_waves_follow_hard_dependencies() -> None:
    tasks = json.loads((PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json").read_bytes())["tasks"]
    graph = TopologicalSorter({t["id"]: t["hard_dependencies"] for t in tasks})
    graph.prepare()
    waves = []
    while graph.is_active():
        ready = graph.get_ready()
        waves.append(len(ready))
        graph.done(*ready)
    text = (PLAN / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md").read_text(encoding="utf-8")
    assert len(waves) == 29 and f"The machine DAG has {len(waves)} waves." in text
    table = text.split("| Wave | Ready tasks | Maximum safe concurrency |\n")[1].split("\n\n")[0]
    assert table.splitlines()[1:] == [
        f"| {wave} | {size} | {min(size, 3 if wave <= 2 else 6)} |"
        for wave, size in enumerate(waves, start=1)
    ]


@pytest.mark.parametrize("name", ["METHOD_COMPLIANCE", "TOOLING_STATE", "INFRASTRUCTURE_STATE"])
def test_satellite_points_to_governed_execution_state(name: str) -> None:
    development = ROOT / "reports/development"
    satellite = json.loads((development / f"{name}.json").read_bytes())
    assert satellite.get("execution_state") == "reports/development/EXECUTION_STATE.json"
    state = json.loads((ROOT / satellite["execution_state"]).read_bytes())
    assert satellite["evidence_fence"] == {"E1": 0, "E2": 0}
    assert all(state["claims"][key] == value for key, value in satellite["evidence_fence"].items())
    assert satellite["decision_id"] == ("DEC-210" if name == "METHOD_COMPLIANCE" else "DEC-211")
    fields = {"schema_version", "decision_id", "execution_state", "evidence_fence"}
    if name == "METHOD_COMPLIANCE":
        fields.update({"deviations", "test_exceptions", "methodology", "tdd_evidence"})
    if name == "INFRASTRUCTURE_STATE":
        fields.update({"services_ready", "observation"})
    assert set(satellite) == fields


def test_compliance_preserves_guards_and_tracks_the_0048_disposition() -> None:
    development = ROOT / "reports/development"
    state = json.loads((development / "EXECUTION_STATE.json").read_bytes())
    compliance = json.loads((development / "METHOD_COMPLIANCE.json").read_bytes())
    # First six guards at the contract base 018c0410. RCCAD still consumes their justifications.
    guards = json.dumps(compliance["test_exceptions"][:6], sort_keys=True).encode()
    assert hashlib.sha256(guards).hexdigest() == "81030b34190fd83d66859496286655adb9fdf09c29ed64b38a5d9b4d6041653d"
    deviation = next(item for item in compliance["deviations"] if item["id"] == "CI-0048-REAL-BACKEND")
    disposition = state["remediation_status"]["CI-0048_REAL_BACKEND"]
    assert deviation["pr"] == 164 and deviation["remediation"] == "OCOR-DEV-REM-0017"
    assert deviation["status"] == disposition["status"] == "RESOLVED_VERIFIED_SEALED_MERGED"
    assert (ROOT / compliance["tdd_evidence"]).is_file()


def test_infrastructure_snapshot_maps_every_locked_id_to_a_ready_probe() -> None:
    snapshot = json.loads((ROOT / "reports/development/INFRASTRUCTURE_STATE.json").read_bytes())
    locked = json.loads((ROOT / "infra/services.lock.json").read_bytes())
    assert snapshot["services_ready"] == sorted(entry["id"] for entry in locked["services"])
    results = snapshot["observation"]["typed_service_status"]
    groups = {
        "opa-keycloak": ["opa", "keycloak"],
        "spiffe-spire": ["spire-agent", "spire-server"],
        "temporal": ["temporal", "temporal-admin-tools"],
    }
    assert set(groups) <= results.keys()
    assert set(results.values()) == {"READY"}
    assert sorted(key for name in results for key in groups.get(name, [name])) == snapshot["services_ready"]


def test_root_guidance_uses_the_approved_b1_introduction() -> None:
    # Only these two fragments are fixed by B1. The rest can evolve independently.
    text = (ROOT / "AGENTS.md").read_bytes()
    introduction = text.split(b"\n\n", 1)[1].split(b"\n## Regole assolute", 1)[0]
    assert hashlib.sha256(introduction).hexdigest() == "83c0c03bdb4b72c53542eb2a0e8a1fb1614917f1c054bd1bf3f3579f4fee47c5"


def test_root_structure_uses_the_approved_b1_paths() -> None:
    text = (ROOT / "AGENTS.md").read_bytes()
    tree = text.split(b"## Struttura", 1)[1].split(b"\n```\n", 2)[1]
    tools = tree.split(b"  prior/ ", 1)[1].split(b"\n", 1)[1] + b"\n"
    assert hashlib.sha256(tools).hexdigest() == "fa3c7e5be2ff59297399998a754e51609633a7d17ece6d8454aa6123166c6304"


def test_runtime_guidance_matches_the_po_text() -> None:
    text = (ROOT / "ocor-runtime/AGENTS.md").read_bytes()
    assert hashlib.sha256(text).hexdigest() == "ae9c4a6e18a8cc67e69f94b609ce5060095cd8b454d019160d47c68a6dbf6a34"


def test_strict_mypy_discovers_the_plan_generator() -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mypy"]
    assert config["strict"] is True
    assert "scripts" in config["files"]
    generator = "scripts/build_ocor_development_plan.py"
    assert (ROOT / generator).is_file()
    for pattern in config.get("exclude", []):
        assert not re.search(pattern, generator)
