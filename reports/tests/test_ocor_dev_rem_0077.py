"""G7-REVIEW-AND-CANDIDATE-CRITERIA §§1–4, 6. Planning checks only."""

from __future__ import annotations

import csv
import hashlib
import json
import runpy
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
