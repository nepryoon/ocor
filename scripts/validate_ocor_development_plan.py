#!/usr/bin/env python3
"""Deterministic planning-only validator for the OCOR delivery package."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/development_plan"
REPORT = ROOT / "reports/planning"
BACKLOG_PATH = PLAN / "OCOR_IMPLEMENTATION_BACKLOG.json"
SCHEMA_PATH = PLAN / "OCOR_IMPLEMENTATION_BACKLOG.schema.json"
TRACE_PATH = PLAN / "OCOR_TRACEABILITY_PLAN.csv"
CONTEXT_PATH = PLAN / "OCOR_AGENT_CONTEXT_MANIFEST.json"
STATE_PATH = REPORT / "OCOR_PLAN_RUN_STATE.json"
BASE_COMMIT = "67cda4b44a8d27b831eb461b1e28d71e1d3398ab"
REQUIRED = [
    PLAN / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md",
    PLAN / "OCOR_AUTONOMOUS_EXECUTION_HARNESS.md",
    BACKLOG_PATH,
    SCHEMA_PATH,
    PLAN / "OCOR_DEPENDENCY_DAG.mmd",
    PLAN / "OCOR_RISK_AND_SPIKE_REGISTER.md",
    TRACE_PATH,
    CONTEXT_PATH,
    REPORT / "OCOR_REPOSITORY_INVENTORY.md",
    REPORT / "OCOR_REPOSITORY_INVENTORY.json",
    REPORT / "OCOR_CURRENT_STATE_BASELINE.md",
    REPORT / "OCOR_CURRENT_STATE_BASELINE.json",
    REPORT / "OCOR_PLANNING_VALIDATION_REPORT.md",
    STATE_PATH,
    ROOT / "scripts/validate_ocor_development_plan.py",
]
EXPECTED_COMPONENTS = {f"C{i}" for i in range(1, 9)}
EXPECTED_BA = {f"BA-{i:02d}" for i in range(1, 9)}
EXPECTED_FGM = {f"FGM-{i:02d}" for i in range(1, 21)}
EXPECTED_KINDS = {"WORKING", "EPISODIC", "SEMANTIC", "PROCEDURAL", "PREFERENCE", "REFLECTION", "DISSENT", "TEAM_SHARED"}
EXPECTED_SCOPES = {"RUN", "TASK", "AGENT", "TEAM", "PROJECT", "DOMAIN", "FEDERATED"}
EXPECTED_LIFECYCLE = {
    "admission", "immutable_versioning", "provenance", "marking_taint", "cross_run_persistence",
    "structured_retrieval", "full_text_retrieval", "vector_retrieval", "hybrid_retrieval",
    "embedding_versioning", "consolidation", "reflection", "dissent", "correction", "supersession",
    "revocation", "expiry", "retention", "forgetting", "legal_hold", "deletion_saga_tombstones",
    "restore_without_resurrection", "non_interference", "context_assembly_receipts", "promotion_via_C6_C3",
}


class Validation:
    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def check(self, name: str, condition: bool, detail: Any) -> None:
        self.records.append({"check": name, "status": "PASS" if condition else "FAIL", "detail": detail})

    def optional(self, name: str, executed: bool, detail: str) -> None:
        self.records.append({"check": name, "status": "PASS" if executed else "NOT_EXECUTED", "detail": detail})


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def graph_analysis(tasks: list[dict[str, Any]]) -> tuple[list[str], dict[str, int], list[str], int]:
    by_id = {task["id"]: task for task in tasks}
    indegree = {tid: 0 for tid in by_id}
    successors: dict[str, list[str]] = defaultdict(list)
    for task in tasks:
        for dep in task["hard_dependencies"]:
            if dep in by_id:
                indegree[task["id"]] += 1
                successors[dep].append(task["id"])
    roots = sorted(tid for tid, degree in indegree.items() if degree == 0)
    queue = deque(roots)
    order: list[str] = []
    wave: dict[str, int] = {}
    distance: dict[str, int] = {}
    predecessor: dict[str, str | None] = {}
    while queue:
        current = queue.popleft()
        order.append(current)
        deps = by_id[current]["hard_dependencies"]
        wave[current] = 1 + max((wave[d] for d in deps if d in wave), default=0)
        best = max((d for d in deps if d in distance), key=lambda d: distance[d], default=None)
        distance[current] = by_id[current]["expected_duration_days"] + (distance[best] if best else 0)
        predecessor[current] = best
        for nxt in sorted(successors[current]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    if not order:
        return [], wave, [], 0
    end = max(order, key=lambda item: distance[item])
    critical: list[str] = []
    while end:
        critical.append(end)
        end = predecessor[end]  # type: ignore[assignment]
    critical.reverse()
    return order, wave, critical, distance[critical[-1]]


def markdown_fallback(paths: list[Path]) -> tuple[bool, str]:
    problems = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("# "):
            problems.append(f"{path.name}: missing H1")
        if any(line.endswith((" ", "\t")) for line in text.splitlines()):
            problems.append(f"{path.name}: trailing whitespace")
        if text.count("```") % 2:
            problems.append(f"{path.name}: unbalanced fences")
        if "\t" in text:
            problems.append(f"{path.name}: tab character")
    return not problems, "; ".join(problems) or "H1, whitespace, tab and fence checks"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", default=BASE_COMMIT)
    parser.add_argument(
        "--authorized-extension",
        action="store_true",
        help="allow the DEC-211 planning/infrastructure extension scope",
    )
    args = parser.parse_args()
    v = Validation()
    v.check("required artifacts", all(path.exists() for path in REQUIRED if path.name != "OCOR_PLANNING_VALIDATION_REPORT.md"), [str(p.relative_to(ROOT)) for p in REQUIRED])
    schema = load_json(SCHEMA_PATH)
    backlog = load_json(BACKLOG_PATH)
    schema_errors = sorted(Draft202012Validator(schema).iter_errors(backlog), key=lambda e: list(e.path))
    v.check("JSON Schema validity", not schema_errors, [error.message for error in schema_errors[:10]])
    tasks = backlog["tasks"]
    ids = [task["id"] for task in tasks]
    expected_ids = [f"OCOR-DEV-{i:04d}" for i in range(1, len(tasks) + 1)]
    v.check("unique stable task IDs", len(ids) == len(set(ids)) and ids == expected_ids, f"{len(ids)} sequential IDs")
    task_ids = set(ids)
    missing_deps = sorted({dep for task in tasks for dep in task["hard_dependencies"] if dep not in task_ids})
    v.check("dependency referential integrity", not missing_deps, missing_deps)
    order, waves, critical, duration = graph_analysis(tasks)
    v.check("DAG acyclicity", len(order) == len(tasks), f"{len(order)}/{len(tasks)} topologically sorted")
    roots = [task["id"] for task in tasks if not task["hard_dependencies"]]
    reachable = set()
    successors: dict[str, list[str]] = defaultdict(list)
    for task in tasks:
        for dep in task["hard_dependencies"]:
            successors[dep].append(task["id"])
    queue = deque(roots)
    while queue:
        current = queue.popleft()
        if current in reachable:
            continue
        reachable.add(current)
        queue.extend(successors[current])
    v.check("all tasks reachable", reachable == task_ids, sorted(task_ids - reachable))
    final_task = "OCOR-DEV-0069"
    ancestors = {final_task}
    queue = deque([final_task])
    by_id = {task["id"]: task for task in tasks}
    while queue:
        current = queue.popleft()
        for dep in by_id[current]["hard_dependencies"]:
            if dep not in ancestors:
                ancestors.add(dep)
                queue.append(dep)
    v.check("all tasks converge on completion", ancestors == task_ids, sorted(task_ids - ancestors))
    v.check("critical path calculation", critical == backlog["graph_analysis"]["critical_path"] and duration == backlog["graph_analysis"]["critical_path_duration_days"] and max(waves.values()) == backlog["graph_analysis"]["parallel_waves"], {"duration": duration, "waves": max(waves.values())})
    v.check("gate coverage", {task["delivery_gate"] for task in tasks} == {f"G{i}" for i in range(8)}, Counter(task["delivery_gate"] for task in tasks))
    gate_contract_errors = []
    for gate_id, gate in backlog["gates"].items():
        actual = {task["id"] for task in tasks if task["delivery_gate"] == gate_id}
        if set(gate.get("required_tasks", [])) != actual or not gate.get("required_tests"):
            gate_contract_errors.append(gate_id)
    v.check("gate entry/exit/task/test contracts", not gate_contract_errors, gate_contract_errors)
    v.check("workstream coverage", {task["workstream"] for task in tasks} == {f"WS-{i:02d}" for i in range(14)}, Counter(task["workstream"] for task in tasks))

    required_task_fields = set(schema["properties"]["tasks"]["items"]["required"])
    field_missing = {task["id"]: sorted(required_task_fields - set(task)) for task in tasks if required_task_fields - set(task)}
    v.check("required task fields", not field_missing, field_missing)
    v.check("acceptance criteria", all(task["acceptance_criteria"] and all(len(x) > 15 for x in task["acceptance_criteria"]) for task in tasks), "observable criteria on every task")
    v.check("negative acceptance criteria", all(task["negative_acceptance_criteria"] for task in tasks), "negative criteria on every task")
    v.check("evidence outputs", all(task["evidence_outputs"] for task in tasks), "evidence paths on every task")
    v.check("rollback procedures", all("revert" in task["rollback_procedure"].lower() and len(task["rollback_procedure"]) > 50 for task in tasks), "revert plus data recovery")
    v.check("bounded context packs", all(task["ai_token_estimate"]["input_context"][1] <= 60000 and len(task["bounded_agent_context_pack"]) <= 5 for task in tasks), "<=60k input tokens and <=5 path entries")
    v.check("prohibited input modification", all(not any(path.startswith("inputs/") for path in task["expected_file_areas"]) and "inputs/" in task["prohibited_file_areas"] for task in tasks), "inputs only prohibited")

    # Exact-file ownership must not collide inside the same wave unless serialized.
    collisions = []
    by_wave: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for task in tasks:
        by_wave[task["parallel_wave"]].append(task)
    for wave, wave_tasks in by_wave.items():
        owners: dict[str, str] = {}
        for task in wave_tasks:
            for area in task["expected_file_areas"]:
                if area in owners:
                    collisions.append((wave, area, owners[area], task["id"]))
                owners[area] = task["id"]
    v.check("parallel file ownership", not collisions, collisions)

    trace_rows = list(csv.DictReader(TRACE_PATH.open(encoding="utf-8", newline="")))
    matrix = load_json(ROOT / "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json")
    expected_requirements = {row["requirement_id"] for row in matrix["rows"]}
    trace_requirements = {row["requirement_id"] for row in trace_rows}
    v.check("285 requirement allocation", len(trace_rows) == 285 and trace_requirements == expected_requirements, {"rows": len(trace_rows), "missing": sorted(expected_requirements - trace_requirements)})
    bad_trace = [row["requirement_id"] for row in trace_rows if row["implementation_task"] not in task_ids or row["verification_task"] not in task_ids or "documentation" in row["qualifying_test"].lower() or "mock" in row["required_backend"].lower() or not row["expected_evidence"]]
    v.check("qualifying trace assignments", not bad_trace, bad_trace[:20])

    coverage_keys = ["components", "fsm_transitions", "ba_campaigns", "fgm_campaigns", "memory_kinds", "memory_scopes", "memory_lifecycle"]
    coverage = {key: {item for task in tasks for item in task["coverage"][key]} for key in coverage_keys}
    lld = (ROOT / "docs/OCOR_LLD_v1.1.md").read_text(encoding="utf-8")
    expected_transitions = {line.split("`")[1] for line in lld.splitlines() if line.startswith("| `ACT-T")}
    v.check("C1-C8 coverage", coverage["components"] == EXPECTED_COMPONENTS, sorted(coverage["components"]))
    v.check("44 FSM coverage", len(expected_transitions) == 44 and coverage["fsm_transitions"] == expected_transitions, {"expected": len(expected_transitions), "planned": len(coverage["fsm_transitions"])})
    v.check("BA-01–BA-08 coverage", coverage["ba_campaigns"] == EXPECTED_BA, sorted(coverage["ba_campaigns"]))
    v.check("FGM-01–FGM-20 coverage", coverage["fgm_campaigns"] == EXPECTED_FGM, sorted(coverage["fgm_campaigns"]))
    v.check("memory-kind coverage", coverage["memory_kinds"] == EXPECTED_KINDS, sorted(coverage["memory_kinds"]))
    v.check("memory-scope coverage", coverage["memory_scopes"] == EXPECTED_SCOPES, sorted(coverage["memory_scopes"]))
    v.check("memory-lifecycle coverage", coverage["memory_lifecycle"] == EXPECTED_LIFECYCLE, sorted(EXPECTED_LIFECYCLE - coverage["memory_lifecycle"]))

    context = load_json(CONTEXT_PATH)
    context_ids = {item["task_id"] for item in context["tasks"]}
    v.check("agent context consistency", context_ids == task_ids and len(context["roles"]) >= 9, {"tasks": len(context_ids), "roles": len(context["roles"])})
    bad_paths = [area for task in tasks for area in [*task["expected_file_areas"], *task["bounded_agent_context_pack"]] if area.startswith("/") or ".." in Path(area).parts]
    normative_hash_errors = [item["path"] for item in context["normative_core"] if not (ROOT / item["path"]).exists() or sha256(ROOT / item["path"]) != item["sha256"]]
    v.check("path and normative-link consistency", not bad_paths and not normative_hash_errors, {"bad_paths": bad_paths, "hash_errors": normative_hash_errors})
    dag = (PLAN / "OCOR_DEPENDENCY_DAG.mmd").read_text(encoding="utf-8")
    missing_nodes = [tid for tid in ids if tid.replace("-", "_") not in dag]
    v.check("Mermaid DAG fallback syntax", dag.startswith("flowchart ") and not missing_nodes and dag.count("-->") == sum(len(task["hard_dependencies"]) for task in tasks), {"missing_nodes": missing_nodes, "edges": dag.count("-->")})

    markdowns = [path for path in REQUIRED if path.suffix == ".md" and path.exists()]
    md_ok, md_detail = markdown_fallback(markdowns)
    v.check("Markdown deterministic fallback", md_ok, md_detail)
    ruff_path = shutil.which("ruff")
    if ruff_path:
        ruff = subprocess.run([ruff_path, "check", str(ROOT / "scripts/build_ocor_development_plan.py"), str(ROOT / "scripts/validate_ocor_development_plan.py")], cwd=ROOT, text=True, capture_output=True, check=False)
        v.check("planning Python static analysis", ruff.returncode == 0, ruff.stdout + ruff.stderr)
    else:
        v.optional("planning Python static analysis", False, "NOT_EXECUTED: ruff unavailable")
    v.optional("external markdownlint", False, "NOT_EXECUTED: markdownlint executable unavailable; deterministic fallback executed")
    v.optional("external Mermaid renderer", False, "NOT_EXECUTED: mmdc executable unavailable; node/edge fallback executed")

    generated_text = "\n".join(path.read_text(encoding="utf-8") for path in [PLAN / "OCOR_AI_FIRST_DEVELOPMENT_PLAN.md", PLAN / "OCOR_AUTONOMOUS_EXECUTION_HARNESS.md", PLAN / "OCOR_RISK_AND_SPIKE_REGISTER.md"])
    prohibited_patterns = [r"E1\s*=\s*1", r"E2\s*=\s*1", r"Production readiness\s*=\s*(GO|PASS)", r"runtime conformance\s*=\s*PASS", r"COMPLETE WITH EXCEPTIONS"]
    claims = [pattern for pattern in prohibited_patterns if re.search(pattern, generated_text, flags=re.IGNORECASE)]
    v.check("immutable evidence claims", not claims, claims)

    state = load_json(STATE_PATH)
    hash_mismatch = []
    for rel, expected in state.get("artifact_hashes", {}).items():
        path = ROOT / rel
        if not path.exists() or sha256(path) != expected:
            hash_mismatch.append(rel)
    v.check("artifact hashes", not hash_mismatch and len(state.get("artifact_hashes", {})) >= 13, hash_mismatch)
    actual_inputs = subprocess.run(["git", "rev-parse", "HEAD:inputs"], cwd=ROOT, check=True, text=True, capture_output=True).stdout.strip()
    base_inputs = subprocess.run(["git", "rev-parse", f"{BASE_COMMIT}:inputs"], cwd=ROOT, check=True, text=True, capture_output=True).stdout.strip()
    v.check("inputs immutability", actual_inputs == base_inputs == state["inputs_tree"], actual_inputs)
    changed = subprocess.run(["git", "diff", "--name-only", args.base_ref, "--"], cwd=ROOT, check=True, text=True, capture_output=True).stdout.splitlines()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, check=True, text=True, capture_output=True).stdout.splitlines()
    extension_paths = {
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/distinct/campaign_result.json",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/full/campaign_result.json",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/green.log",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/pre-campaign.log",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/red.log",
        "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts/self-check.log",
        "reports/tests/conftest.py",
        "reports/tests/test_classify_pull_request_ci_route.py",
        "scripts/classify_pull_request_ci_route.py",
        "scripts/run_state_only_ci_path.py",
        "scripts/validate_decision_request_format.py",
        # CC-OCOR-DELIVERY-COMPLETION: exact REM-0018 teardown and requalification outputs.
        "spikes/vector_partition/oracle.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0018.py",
        "reports/assurance/OCOR-DEV-REM-0018-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0018-RCCAD/red.log",
        "reports/assurance/OCOR-DEV-REM-0018-RCCAD/audit.json",
        "reports/evidence/G2/OCOR-DEV-REM-0018.json",
        "reports/evidence/G2/OCOR-DEV-REM-0018.log",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0018.json",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0018.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0018.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0018.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0018.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0018.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0018.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0018.log",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-rem0018.json",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-rem0018.log",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0018.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0018.log",
        "reports/evidence/G5/OCOR-DEV-REM-0036.requalified-rem0018.json",
        "reports/evidence/G5/OCOR-DEV-REM-0036.requalified-rem0018.log",
        # CC-OCOR-DELIVERY-COMPLETION section 7: exact REM-0036 (VF-002 of 0059) outputs.
        "ocor-runtime/src/ocor_runtime/memory/operations.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0036.py",
        "reports/assurance/OCOR-DEV-REM-0036-RCCAD/red.log",
        "reports/evidence/G5/OCOR-DEV-REM-0036.json",
        "reports/evidence/G5/OCOR-DEV-REM-0036.log",
        "reports/evidence/G5/OCOR-DEV-0059.requalified-rem0036.json",
        "reports/evidence/G5/OCOR-DEV-0059.requalified-rem0036.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0036.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0036.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0036.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0036.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0036.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0036.log",
        # PO REPOSITORY-RENAME-AND-README (2026-10-14): exact REM-0030 outputs.
        "README.md",
        "reports/assurance/OCOR-DEV-REM-0030-RCCAD/OCOR-DEV-REM-0030.json",
        "reports/assurance/OCOR-DEV-REM-0030-RCCAD/OCOR-DEV-REM-0030.log",
        "reports/assurance/OCOR-DEV-REM-0030-RCCAD/scope-and-links.json",
        "reports/assurance/OCOR-DEV-REM-0030-RCCAD/rename-evidence.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0030.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0030.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0030.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0030.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0030.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0030.log",
        # REM-0029: exact teardown acceptance and fresh requalification outputs.
        'reports/tests/test_reset_teardown_residue.py',
        'reports/tests/qualify_rem0029_teardown.py',
        'reports/assurance/OCOR-DEV-REM-0029-RCCAD/OCOR-DEV-REM-0029.json',
        'reports/assurance/OCOR-DEV-REM-0029-RCCAD/OCOR-DEV-REM-0029.log',
        'reports/assurance/OCOR-DEV-REM-0029-RCCAD/scope-and-invariants.json',
        'reports/assurance/OCOR-DEV-REM-0029-RCCAD/README.md',
        'reports/evidence/G2/OCOR-DEV-0082.requalified-rem0029.json',
        'reports/evidence/G2/OCOR-DEV-0082.requalified-rem0029.log',
        'reports/evidence/G5/OCOR-DEV-0050.requalified-rem0029.json',
        'reports/evidence/G5/OCOR-DEV-0050.requalified-rem0029.log',
        'reports/evidence/G0/OCOR-DEV-0005.requalified-rem0029.json',
        'reports/evidence/G0/OCOR-DEV-0005.requalified-rem0029.log',
        # CC-OCOR-DELIVERY-COMPLETION section 7: exact authorized REM-0022
        # source and governance disposition; no broader spike path admission.
        "spikes/kafka_delivery/oracle.py",
        "reports/development/decision_requests/REM-0022-KAFKA-ORACLE-PLAN-SCOPE.md",
        'infra/fuseki/local_identity.lock.json',
        'reports/tests/test_fuseki_local_identity.py',
        'reports/development/decision_requests/FUSEKI-LOCAL-IDENTITY-AFTER-CI-EXERCISE.md',
        'reports/evidence/G2/fuseki-identity-requalification.log',
        'reports/evidence/G2/OCOR-DEV-0070.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0073.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0074.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0075.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0076.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0077.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0078.fuseki-identity-requalified.json',
        'reports/evidence/G2/OCOR-DEV-0079.fuseki-identity-requalified.json',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/candidate.json',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/qualification.log',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/MANIFEST.json',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/build_recipe.txt',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/README.md',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/full_main.py.txt',
        'reports/assurance/FUSEKI-LOCAL-IDENTITY-20261008/register_control_plane.py.txt',

        ".github/workflows/ocor-auto-merge.yml",
        ".github/workflows/ocor-delivery-activation.yml",
        ".github/workflows/ocor-poc-ci.yml",
        ".github/workflows/ocor-rccad.yml",
        ".github/workflows/ocor-supply-chain.yml",
        ".github/workflows/ocor-tooling-bootstrap.yml",
        ".github/workflows/ocor-validation-closure.yml",
        "AGENTS.md",
        "deploy/bootstrap/compose.yaml",
        "deploy/bootstrap/fixtures/README.md",
        "deploy/bootstrap/init/README.md",
        "deploy/bootstrap/init/initialize_services.py",
        "deploy/bootstrap/init/opa/bootstrap.rego",
        "deploy/bootstrap/fixtures/load_fixtures.py",
        "deploy/bootstrap/fixtures/synthetic_fixtures.json",
        "deploy/bootstrap/kubernetes/kustomization.yaml",
        "deploy/bootstrap/kubernetes/namespace.yaml",
        "deploy/bootstrap/kubernetes/network-policy.yaml",
        "deploy/bootstrap/spire/agent.conf",
        "deploy/bootstrap/spire/server.conf",
        "docs/development_methodology/OCOR_AUTONOMOUS_TOOLING_POLICY.md",
        "docs/development_methodology/OCOR_EXTERNAL_DEPENDENCY_POLICY.md",
        "docs/development_methodology/OCOR_INFRASTRUCTURE_BOOTSTRAP_STRATEGY.md",
        "docs/development_methodology/OCOR_LANGUAGE_POLICY.md",
        "docs/development_methodology/README.md",
        "docs/development_plan/OCOR_TRACEABILITY_PLAN.csv",
        ".gitignore",
        "infra/fuseki/Dockerfile",
        "infra/qualification_tools.lock.json",
        "infra/services.lock.json",
        "infra/services.lock.schema.json",
        "infra/toolchain.lock.json",
        "infra/toolchain.lock.schema.json",
        "ocor-runtime/docs/governance_dossier/ARA_DECISION_RECORD_v1.5.md",
        "ocor-runtime/docs/governance_dossier/ARA_DECISION_RECORD_v1.6.md",
        "ocor-runtime/docs/governance_dossier/registers/OCOR_Decision_Register_v1.5_APPROVED.md",
        "ocor-runtime/docs/governance_dossier/registers/OCOR_Decision_Register_v1.6_APPROVED.md",
        "ocor-runtime/docs/governance_dossier/registers/OCOR_Decision_Traceability_Index_v1.5_APPROVED.md",
        "ocor-runtime/docs/governance_dossier/registers/OCOR_Decision_Traceability_Index_v1.6_APPROVED.md",
        "ocor-runtime/.python-version",
        "ocor-runtime/pyproject.toml",
        "ocor-runtime/sdk/typescript/package-lock.json",
        "ocor-runtime/sdk/typescript/package.json",
        "ocor-runtime/sdk/typescript/src/canonical.ts",
        "ocor-runtime/sdk/typescript/src/cli/benchmark_canonicalize.ts",
        "ocor-runtime/sdk/typescript/src/cli/canonicalize.ts",
        "ocor-runtime/sdk/typescript/src/errors.ts",
        "ocor-runtime/sdk/typescript/src/generated/MANIFEST.json",
        "ocor-runtime/sdk/typescript/src/generated/contract-descriptor.json",
        "ocor-runtime/sdk/typescript/src/generated/ocor_contracts.ts",
        "ocor-runtime/sdk/typescript/src/index.ts",
        "ocor-runtime/sdk/typescript/tsconfig.json",
        "ocor-runtime/src/ocor_runtime/c1/compiler.py",
        "ocor-runtime/src/ocor_runtime/c1/frontend.py",
        "ocor-runtime/src/ocor_runtime/c1/releases.py",
        "ocor-runtime/src/ocor_runtime/c2/gateway.py",
        "ocor-runtime/src/ocor_runtime/c2/planner.py",
        "ocor-runtime/src/ocor_runtime/c3/adapters/recovery_lock.py",
        "ocor-runtime/src/ocor_runtime/c3/recovery.py",
        "ocor-runtime/src/ocor_runtime/c4/jena_adapter.py",
        "ocor-runtime/src/ocor_runtime/c4/rebuild.py",
        "ocor-runtime/src/ocor_runtime/c4/typedb_adapter.py",
        "ocor-runtime/src/ocor_runtime/c5/backbone.py",
        "ocor-runtime/src/ocor_runtime/c5/operations.py",
        "ocor-runtime/src/ocor_runtime/c6/engine.py",
        "ocor-runtime/src/ocor_runtime/c6/fsm.py",
        "ocor-runtime/src/ocor_runtime/c6/human_gate.py",
        "ocor-runtime/src/ocor_runtime/c6/safety.py",
        "ocor-runtime/src/ocor_runtime/c7/runtime.py",
        "ocor-runtime/src/ocor_runtime/c8/orchestrator.py",
        "ocor-runtime/src/ocor_runtime/c8/tool_runtime.py",
        "ocor-runtime/src/ocor_runtime/memory/retrieval.py",
        "ocor-runtime/src/ocor_runtime/memory/stores.py",
        "ocor-runtime/src/ocor_runtime/c3/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c3/adapters/postgres.py",
        "ocor-runtime/src/ocor_runtime/c3/service.py",
        "ocor-runtime/src/ocor_runtime/c3_store.py",
        "ocor-runtime/src/ocor_runtime/c4_marking.py",
        # OCOR-DEV-REM-0031: register() closed on reserved Q1 attributes, provisioning boundary.
        "ocor-runtime/src/ocor_runtime/c2_identity.py",
        "ocor-runtime/src/ocor_runtime/c2/provisioning.py",
        # OCOR-DEV-REM-0027: lease bound to the emergency-stop epoch (LLD v1.1 section 1.4).
        "ocor-runtime/src/ocor_runtime/c6_capabilities.py",
        "ocor-runtime/src/ocor_runtime/c8_agent.py",
        "ocor-runtime/tests/backend_assumptions/test_ba01_atomic_outbox.py",
        "ocor-runtime/tests/schemas/test_schema_integrity.py",
        "ocor-runtime/tests/sdk/test_typescript_sdk_conformance.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0001.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0016.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0017.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0018.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0021.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0024.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0025.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0026.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0027.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0028.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0029.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0030.py",
        "ocor-runtime/tests/mission_thread/test_first_governed_slice.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0032.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0033.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0034.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0035.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0036.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0037.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0038.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0039.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0040.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0041.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0042.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0043.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0044.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0045.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0046.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0047.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0010.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0011.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0012.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0014.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0051.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0052.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0020.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0021.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0022.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0024.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0025.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0026.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0027.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0031.py",
        # PO 2026-10-25 REM-0031-REGISTRY-CONSUMER-SCOPE option 1: seeding-only consumer site.
        "ocor-runtime/tests/tasks/test_ocor_dev_0058.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0079.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0080.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0081.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0082.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0083.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0084.py",
        "ocor-runtime/tests/test_interpreter_pin.py",
        "ocor-runtime/tools/generate_contracts.py",
        "ocor-runtime/uv.lock",
        "pyproject.toml",
        "reports/development/EXECUTION_STATE.json",
        "reports/development/INFRASTRUCTURE_STATE.json",
        "reports/development/ITERATION_LOG.md",
        "reports/assurance/OCOR-DEV-REM-0010-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0010-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0010-RCCAD/OCOR-DEV-REM-0010.json",
        "reports/assurance/OCOR-DEV-REM-0010-RCCAD/OCOR-DEV-REM-0010.log",
        "reports/assurance/OCOR-DEV-REM-0010-RCCAD/MANIFEST.json",
        "reports/assurance/OCOR-DEV-REM-0011-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0011-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0011-RCCAD/OCOR-DEV-REM-0011.json",
        "reports/assurance/OCOR-DEV-REM-0011-RCCAD/OCOR-DEV-REM-0011.log",
        "reports/assurance/OCOR-DEV-REM-0011-RCCAD/MANIFEST.json",
        "reports/assurance/OCOR-DEV-REM-0012-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0012-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0012-RCCAD/OCOR-DEV-REM-0012.json",
        "reports/assurance/OCOR-DEV-REM-0012-RCCAD/OCOR-DEV-REM-0012.log",
        "reports/assurance/OCOR-DEV-REM-0012-RCCAD/MANIFEST.json",
        "reports/development/decision_requests/RVW-03.md",
        "reports/development/decision_requests/INFO-A.md",
        "reports/development/decision_requests/INFO-C.md",
        "reports/development/decision_requests/TOOLCHAIN-LOCK-UPDATE.md",
        "reports/development/decision_requests/TOOLCHAIN-LOCK-RESIDUAL.md",
        "reports/development/decision_requests/TOOLCHAIN-LOCK-TYPESCRIPT.md",
        "reports/development/decision_requests/GITHUB-HOSTED-RUNNER-AVAILABILITY.md",
        "reports/development/decision_requests/OCOR-DEV-0049-REPAIR-BUDGET.md",
        "reports/development/decision_requests/FUSEKI-LOCAL-IDENTITY-AFTER-CI-EXERCISE.md",
        "reports/development/decision_requests/REM-0017-CI-CAMPAIGN-BUDGET.md",
        "reports/development/decision_requests/REM-0017-CI-ARCHIVE-ACQUISITION.md",
        "reports/development/decision_requests/REM-0017-CI-CAMPAIGN-DURATION.md",
        "reports/development/decision_requests/REM-0017-KIND-CONTAINERD-CRASH.md",
        "reports/assurance/OCOR-DEV-REM-0014-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0014-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0014-RCCAD/OCOR-DEV-REM-0014.json",
        "reports/assurance/OCOR-DEV-REM-0014-RCCAD/OCOR-DEV-REM-0014.log",
        "reports/assurance/OCOR-DEV-REM-0014-RCCAD/MANIFEST.json",
        "reports/assurance/OCOR-DEV-REM-0015-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0015-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0015-RCCAD/OCOR-DEV-REM-0015.json",
        "reports/assurance/OCOR-DEV-REM-0015-RCCAD/OCOR-DEV-REM-0015.log",
        "reports/assurance/OCOR-DEV-REM-0015-RCCAD/MANIFEST.json",
        "reports/assurance/OCOR-DEV-REM-0016-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0016-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0016-RCCAD/OCOR-DEV-REM-0016.json",
        "reports/assurance/OCOR-DEV-REM-0016-RCCAD/OCOR-DEV-REM-0016.log",
        "reports/assurance/OCOR-DEV-REM-0016-RCCAD/MANIFEST.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/README.md",
        # REM-0019 integration: exact record paths; 0050 regression-only requalification.
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/integration-20261020.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/integration-20261020.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-integration-20261020.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-integration-20261020.log",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/integration-20261015.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/integration-20261015.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-integration-20261015.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-integration-20261015.log",
        # PO 2026-10-11 REM-0019-BACKUP-CIPHERTEXT-MARKER: exact evidence paths.
        "reports/development/decision_requests/REM-0019-BACKUP-CIPHERTEXT-MARKER.md",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.log",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/marker-repair-WIP.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/marker-repair.log",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/assertion-map.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.log",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.log",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019-r1-marker.json",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019-r1-marker.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-marker.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-marker.log",
        # PO 2026-10-14 REM-0017-CI-0049-RELAY-PROBE-REMEDIATION: exact REM-0032 paths.
        "deploy/helm/ocor-poc/compose.profiles.yaml",
        "reports/tests/rem0032_relay_scenario.py",
        "reports/tests/test_rem0032_relay_probe.py",
        "reports/assurance/OCOR-DEV-REM-0032-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0032-RCCAD/OCOR-DEV-REM-0032.json",
        "reports/assurance/OCOR-DEV-REM-0032-RCCAD/OCOR-DEV-REM-0032.log",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0032.json",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0032.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0032.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0032.log",
        # OCOR-DEV-0049 integration: 0050 regression after the merged REM-0032/REM-0017 allowlist.
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0032-integration-20261015.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0032-integration-20261015.log",
        # PO 2026-10-15 synthetic-secret scanner: exact REM-0034 outputs only.
        "reports/assurance/OCOR-DEV-REM-0034-RCCAD/synthetic-secret-occurrences.json",
        "reports/assurance/OCOR-DEV-REM-0034-RCCAD/OCOR-DEV-REM-0034.json",
        "reports/assurance/OCOR-DEV-REM-0034-RCCAD/OCOR-DEV-REM-0034.log",
        "reports/tests/test_rem0034_secret_registry.py",
        "reports/tests/test_kind_teardown_observation.py",
        "reports/development/decision_requests/REM-0019-SEALED-SYNTHETIC-SECRET-SCANNER.md",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0034.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0034.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0034.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0034.log",
        # CANDIDATE-INTEGRATION-STATE-FREEZE: retire the integrated 0049 checkout.
        # REM-0023: exact denial-audit implementation/evidence paths; no gate change.
        "reports/development/decision_requests/REM-0023-DENIAL-AUDIT-CONSUMER-FIXTURES.md",
        "reports/assurance/OCOR-DEV-REM-0023-RCCAD/checkpoint.json",
        "reports/assurance/OCOR-DEV-REM-0023-RCCAD/checkpoint.log",
        "ocor-runtime/src/ocor_runtime/memory/model.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0050.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0023.py",
        "reports/assurance/OCOR-DEV-REM-0023-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0023-RCCAD/audit.json",
        # PO 2026-10-22 option 1: exact consumer fixture and evidence paths.
        'ocor-runtime/tests/tasks/test_ocor_dev_0054.py',
        'ocor-runtime/tests/tasks/test_ocor_dev_0055.py',
        'reports/tests/test_rem0023_consumer_fixture_scope.py',
        'reports/assurance/OCOR-DEV-REM-0023-RCCAD/consumer-fixture-scope.json',
        'reports/assurance/OCOR-DEV-REM-0023-RCCAD/consumer-fixture-scope.log',
        'reports/evidence/G5/OCOR-DEV-0054.requalified-rem0023.json',
        'reports/evidence/G5/OCOR-DEV-0054.requalified-rem0023.log',
        'reports/evidence/G5/OCOR-DEV-0055.requalified-rem0023.json',
        'reports/evidence/G5/OCOR-DEV-0055.requalified-rem0023.log',
        'reports/evidence/G0/OCOR-DEV-0005.requalified-rem0023.json',
        'reports/evidence/G0/OCOR-DEV-0005.requalified-rem0023.log',
        'reports/evidence/G2/OCOR-DEV-0082.requalified-rem0023.json',
        'reports/evidence/G2/OCOR-DEV-0082.requalified-rem0023.log',
        'reports/evidence/G0/MANIFEST.json',
        "reports/assurance/OCOR-DEV-REM-0023-RCCAD/red.log",
        "reports/evidence/G5/OCOR-DEV-REM-0023.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0023.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0023.log",
        "reports/assurance/OCOR-DEV-REM-0035-RCCAD/OCOR-DEV-REM-0035.json",
        "reports/assurance/OCOR-DEV-REM-0035-RCCAD/OCOR-DEV-REM-0035.log",
        "reports/assurance/OCOR-DEV-REM-0035-RCCAD/pin-lifecycle.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0035.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0035.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0035.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0035.log",
        # PO 2026-10-15 CI-0049-KIND-BOOTSTRAP-EXEC-PROBE (option 1): exact OCOR-DEV-REM-0033 paths.
        "reports/development/decision_requests/CI-0049-KIND-BOOTSTRAP-EXEC-PROBE.md",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/ci-38d259a-kind-bootstrap-exec-diagnosis.json",
        "reports/assurance/OCOR-DEV-REM-0033-RCCAD/OCOR-DEV-REM-0033.json",
        "reports/assurance/OCOR-DEV-REM-0033-RCCAD/OCOR-DEV-REM-0033.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0033-20261015.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0033-20261015.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/evidence.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/raw.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-resume.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-resume.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-archive.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-archive.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-realign.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-realign.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-parallel.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-parallel.log",
        "reports/assurance/OCOR-DEV-REM-0018-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0020-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0020-RCCAD/OCOR-DEV-REM-0020.json",
        "reports/assurance/OCOR-DEV-REM-0020-RCCAD/OCOR-DEV-REM-0020.log",
        "reports/assurance/OCOR-DEV-REM-0021-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0021-RCCAD/OCOR-DEV-REM-0021.json",
        "reports/assurance/OCOR-DEV-REM-0021-RCCAD/OCOR-DEV-REM-0021.log",
        # OCOR-DEV-REM-0025 (INFO-A): remediation record, OCOR-DEV-0040 and 0050 requalifications.
        "reports/assurance/OCOR-DEV-REM-0025-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0025-RCCAD/OCOR-DEV-REM-0025.json",
        "reports/assurance/OCOR-DEV-REM-0025-RCCAD/OCOR-DEV-REM-0025.log",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0025.json",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0025.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0025.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0025.log",
        # OCOR-DEV-REM-0026 (INFO-C): remediation record, OCOR-DEV-0040, 0041 and 0050 requalifications.
        "reports/assurance/OCOR-DEV-REM-0026-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0026-RCCAD/OCOR-DEV-REM-0026.json",
        "reports/assurance/OCOR-DEV-REM-0026-RCCAD/OCOR-DEV-REM-0026.log",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0026.json",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0026.log",
        "reports/evidence/G4/OCOR-DEV-0041.requalified-rem0026.json",
        "reports/evidence/G4/OCOR-DEV-0041.requalified-rem0026.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0026.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0026.log",
        # REM-0028, PO Q3: exact test, evidence and regression-only0050 records.
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0028.py",
        "reports/assurance/OCOR-DEV-REM-0028-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0028-RCCAD/audit.json",
        "reports/evidence/G4/OCOR-DEV-REM-0028.json",
        "reports/evidence/G4/OCOR-DEV-REM-0028.log",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0028.json",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0028.log",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0028.json",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0028.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0028.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0028.log",
        # OCOR-DEV-REM-0024 (RVW-03): remediation record, OCOR-DEV-0044, 0047 and 0050 requalifications.
        "reports/assurance/OCOR-DEV-REM-0024-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0024-RCCAD/OCOR-DEV-REM-0024.json",
        "reports/assurance/OCOR-DEV-REM-0024-RCCAD/OCOR-DEV-REM-0024.log",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0024.json",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0024.log",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0024.json",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0024.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0024.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0024.log",
        # OCOR-DEV-REM-0027 (INFO-C): remediation record, OCOR-DEV-0047 and 0050 requalifications.
        "reports/assurance/OCOR-DEV-REM-0027-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0027-RCCAD/OCOR-DEV-REM-0027.json",
        "reports/assurance/OCOR-DEV-REM-0027-RCCAD/OCOR-DEV-REM-0027.log",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0027.json",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0027.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0027.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0027.log",
        # REM-0027 repair 2: regression-only requalifications forced by this allowlist.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0027.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0027.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0027.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0027.log",
        # OCOR-DEV-REM-0031: remediation record, consumer guard, 0043/0044/0058
        # requalifications and the 0005/0050/0082 regression-only ones forced by this allowlist.
        "reports/tests/test_rem0031_consumer_registry_scope.py",
        "reports/assurance/OCOR-DEV-REM-0031-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0031-RCCAD/OCOR-DEV-REM-0031.json",
        "reports/assurance/OCOR-DEV-REM-0031-RCCAD/OCOR-DEV-REM-0031.log",
        "reports/assurance/OCOR-DEV-REM-0031-RCCAD/consumer-registry-scope.json",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0031.json",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0031.log",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0031.json",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0031.log",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0031.json",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0031.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0031.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0031.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0031.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0031.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0031.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0031.log",
        # OCOR-DEV-REM-0038 (PO OCOR-DEV-0060-BA-SELECTED-COMPONENTS, change set a):
        # Temporal and SeaweedFS provisioning, remediation record, requalifications
        # of the provisioning tasks and the 0005/0050/0082 regression-only ones.
        "deploy/bootstrap/services/seaweedfs/README.md",
        "deploy/bootstrap/services/seaweedfs/qualify.py",
        "deploy/bootstrap/services/seaweedfs/test_qualify.py",
        "deploy/bootstrap/services/temporal/README.md",
        "deploy/bootstrap/services/temporal/qualify.py",
        "deploy/bootstrap/services/temporal/test_qualify.py",
        "deploy/bootstrap/temporal/dynamicconfig.yaml",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0038.py",
        "reports/assurance/OCOR-DEV-REM-0038-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0038-RCCAD/OCOR-DEV-REM-0038.json",
        "reports/assurance/OCOR-DEV-REM-0038-RCCAD/OCOR-DEV-REM-0038.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0038.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0038.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0038.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0038.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0038.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0038.log",
        # OCOR-DEV-REM-0038 repair 1 (PO REM-0038-CAMPAIGN-GUARD-ADMISSION): distinct
        # record paths superseding the sealed REM-0038, 0005, 0050 and 0082 records.
        "reports/assurance/OCOR-DEV-REM-0038-RCCAD/repair-1.json",
        "reports/assurance/OCOR-DEV-REM-0038-RCCAD/repair-1.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0038-repair1.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0038-repair1.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0038-repair1.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0038-repair1.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0038-repair1.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0038-repair1.log",
        # OCOR-DEV-REM-0042 (PO LOCAL-FULL-SUITE-CAP-90 as amended by
        # LOCAL-FULL-SUITE-CAP-90-AMENDMENT): remediation record and the regression-only
        # requalifications of 0005, 0050 and 0082.
        "reports/assurance/OCOR-DEV-REM-0042-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0042-RCCAD/OCOR-DEV-REM-0042.json",
        "reports/assurance/OCOR-DEV-REM-0042-RCCAD/OCOR-DEV-REM-0042.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0042.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0042.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0042.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0042.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0042.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0042.log",
        # OCOR-DEV-REM-0039 (PO OCOR-DEV-0060-BA-SELECTED-COMPONENTS, change set b):
        # Temporal adapter of C6, remediation record, requalifications of the tasks whose
        # sealed inputs include the Python lock and the 0005/0050/0082 regression-only ones.
        "ocor-runtime/src/ocor_runtime/c6/temporal_adapter.py",
        "ocor-runtime/src/ocor_runtime/c6/temporal_workflows.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0039.py",
        "reports/assurance/OCOR-DEV-REM-0039-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0039-RCCAD/OCOR-DEV-REM-0039.json",
        "reports/assurance/OCOR-DEV-REM-0039-RCCAD/OCOR-DEV-REM-0039.log",
        "reports/evidence/G0/OCOR-DEV-0002.requalified-rem0039.json",
        "reports/evidence/G0/OCOR-DEV-0002.requalified-rem0039.log",
        "reports/evidence/G0/OCOR-DEV-0003.requalified-rem0039.json",
        "reports/evidence/G0/OCOR-DEV-0003.requalified-rem0039.log",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0039.json",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0039.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0039.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0039.log",
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0039.json",
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0007.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0007.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0008.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0008.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0010.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0010.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0013.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0013.requalified-rem0039.log",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0039.json",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0015.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0015.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0020.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0020.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0022.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0022.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0071.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0071.requalified-rem0039.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0039.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0039.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0039.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0039.log",
        # OCOR-DEV-REM-0037 (PO LOCAL-SUITE-SPLIT as reactivated by
        # LOCAL-SUITE-SPLIT-REACTIVATION): additive two-lane orchestrator, its
        # guard, the measured lane weights and the pre-code measurement record.
        "scripts/run_local_lane_campaign.py",
        "reports/tests/test_local_lane_campaign.py",
        "reports/assurance/OCOR-DEV-REM-0037-RCCAD/lane_weights.json",
        "reports/assurance/OCOR-DEV-REM-0037-RCCAD/preimplementation_measurement.json",
        # OCOR-DEV-REM-0037 candidate: remediation record (inventory, memory and the
        # serial/two-lane equivalence proof) and the requalifications of 0005, 0050
        # (substantive, LOCAL-SUITE-SPLIT-REACTIVATION point 3) and 0082.
        "reports/assurance/OCOR-DEV-REM-0037-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0037-RCCAD/OCOR-DEV-REM-0037.json",
        "reports/assurance/OCOR-DEV-REM-0037-RCCAD/OCOR-DEV-REM-0037.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0037.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0037.log",
        # REM-0037-0006-NETWORK-RESIDUE-DISPOSITION (2026-10-28): teardown of its own
        # Compose project in the sealed 0006 test, its exact AST guard and the 0006
        # requalification.
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0037.json",
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0037.log",
        "ocor-runtime/tests/tasks/test_ocor_dev_0006.py",
        "reports/tests/test_rem0037_0006_teardown_scope.py",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0037.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0037.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0037.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0037.log",
        # OCOR-DEV-REM-0041 (PO OCOR-DEV-0060-BA-SELECTED-COMPONENTS, change set d):
        # TerminusDB adapter and service of C3, remediation record and the
        # regression-only requalifications of 0005, 0050 and 0082 (plan allowlist).
        "ocor-runtime/src/ocor_runtime/c3/adapters/terminusdb.py",
        "ocor-runtime/src/ocor_runtime/c3/terminusdb_service.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0041.py",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/OCOR-DEV-REM-0041.json",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/OCOR-DEV-REM-0041.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0041.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0041.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0041.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0041.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0041.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0041.log",
        # OCOR-DEV-REM-0040 (PO OCOR-DEV-0060-BA-SELECTED-COMPONENTS, change set c;
        # REM-0040-C7-SEALED-RESULT-PORT-DISPOSITION): sealResult subset port and
        # SeaweedFS adapter of C7, remediation record and the regression-only
        # requalifications of 0005, 0050 and 0082 (plan allowlist).
        "ocor-runtime/src/ocor_runtime/c7/sealed_results.py",
        "ocor-runtime/src/ocor_runtime/c7/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c7/adapters/seaweedfs.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0040.py",
        "reports/assurance/OCOR-DEV-REM-0040-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0040-RCCAD/OCOR-DEV-REM-0040.json",
        "reports/assurance/OCOR-DEV-REM-0040-RCCAD/OCOR-DEV-REM-0040.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0040.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0040.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0040.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0040.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0040.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0040.log",
        # OCOR-DEV-REM-0041 overlay unit (REM-0040-C7-SEALED-RESULT-PORT-DISPOSITION,
        # points 1, 3 and 9): the complete ScenarioOverlayStore port composing the
        # REM-0040 sealResult subset, its TerminusDB adapter of C7, the overlay
        # remediation record and the regression-only requalifications of 0005, 0050
        # and 0082 (plan allowlist).
        "ocor-runtime/src/ocor_runtime/c7/scenario_overlay.py",
        "ocor-runtime/src/ocor_runtime/c7/adapters/terminusdb_overlay.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0041_overlay.py",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/scenario-overlay/README.md",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/scenario-overlay/OCOR-DEV-REM-0041.scenario-overlay.json",
        "reports/assurance/OCOR-DEV-REM-0041-RCCAD/scenario-overlay/OCOR-DEV-REM-0041.scenario-overlay.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0041-overlay.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0041-overlay.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0041-overlay.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0041-overlay.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0041-overlay.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0041-overlay.log",
        # OCOR-DEV-REM-0044 (NORMATIVE-CONFORMANCE-PROGRAMME (2026-10-29) point 4 and its
        # SUPPLEMENT): the normative conformance register, its integrity test (point 4.c),
        # the register unit record and the regression-only requalifications of 0005, 0050
        # and 0082 forced by this allowlist (point 4.g).
        "reports/development/NORMATIVE_CONFORMANCE_REGISTER.json",
        "reports/development/decision_requests/MISSION-THREAD-VIEW.md",
        "reports/development/decision_requests/PERCORSO-G6.md",
        "reports/tests/test_normative_conformance_register.py",
        "reports/assurance/OCOR-DEV-REM-0044-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0044-RCCAD/OCOR-DEV-REM-0044.json",
        "reports/assurance/OCOR-DEV-REM-0044-RCCAD/OCOR-DEV-REM-0044.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0044.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0044.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0044.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0044.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0044.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0044.log",
        # OCOR-DEV-REM-0045 (NORMATIVE-CONFORMANCE-PLAN (2026-10-30) point 9,
        # REM-0038-GUARD-BASELINE-CONSOLIDATION option 1): the three decision request files
        # carrying the PO disposition, byte-identical from their branches, the unit record and
        # the regression-only requalifications of 0005, 0050 and 0082 forced by this allowlist
        # and by the guard module.
        "reports/development/decision_requests/NORMATIVE-CONFORMANCE-PLAN.md",
        "reports/development/decision_requests/OCOR-DEV-0060-BA-RUNTIME-GAPS.md",
        "reports/development/decision_requests/REM-0038-GUARD-BASELINE-CONSOLIDATION.md",
        "reports/assurance/OCOR-DEV-REM-0045-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0045-RCCAD/OCOR-DEV-REM-0045.json",
        "reports/assurance/OCOR-DEV-REM-0045-RCCAD/OCOR-DEV-REM-0045.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0045.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0045.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0045.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0045.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0045.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0045.log",
        # OCOR-DEV-REM-0046 (NCP-U13 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the RED test,
        # the sealed evidence registry, the non-normative reverse test traceability index and
        # its validator, the decision request REM-0046-REGRESSION-REQUALIFICATION-RECORDS, the
        # unit record and the regression-only requalifications of 0005, 0050 and 0082 forced
        # by this allowlist.
        "reports/tests/test_ocor_dev_rem_0046.py",
        "reports/traceability/OCOR_SEALED_EVIDENCE_REGISTRY.json",
        "reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json",
        "scripts/validate_test_reverse_traceability.py",
        "reports/development/decision_requests/REM-0046-REGRESSION-REQUALIFICATION-RECORDS.md",
        "reports/assurance/OCOR-DEV-REM-0046-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0046-RCCAD/OCOR-DEV-REM-0046.json",
        "reports/assurance/OCOR-DEV-REM-0046-RCCAD/OCOR-DEV-REM-0046.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0046.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0046.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0046.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0046.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0046.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0046.log",
        # OCOR-DEV-REM-0047 (NCP-U01 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the conforming
        # C1 pipeline modules and the changed port module, the RED test, the decision request
        # NCP-U01-RETAINED-C1-BUILDERS, the unit record and the requalifications that do not
        # depend on its disposition (0011 and 0032 with supersession; regression-only 0005,
        # 0050 and 0082 forced by this allowlist).
        "ocor-runtime/src/ocor_runtime/c1/codegen.py",
        "ocor-runtime/src/ocor_runtime/c1/conformance.py",
        "ocor-runtime/src/ocor_runtime/c1/ir.py",
        "ocor-runtime/src/ocor_runtime/c1/migration.py",
        "ocor-runtime/src/ocor_runtime/c1/oac.py",
        "ocor-runtime/src/ocor_runtime/c1/ports.py",
        "ocor-runtime/src/ocor_runtime/c1/publisher.py",
        "ocor-runtime/src/ocor_runtime/c1/service.py",
        "ocor-runtime/src/ocor_runtime/c1/signing.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0047.py",
        "reports/development/decision_requests/NCP-U01-RETAINED-C1-BUILDERS.md",
        "reports/assurance/OCOR-DEV-REM-0047-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0047-RCCAD/OCOR-DEV-REM-0047.json",
        "reports/assurance/OCOR-DEV-REM-0047-RCCAD/OCOR-DEV-REM-0047.log",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0047.json",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0047.log",
        "reports/evidence/G4/OCOR-DEV-0032.requalified-rem0047.json",
        "reports/evidence/G4/OCOR-DEV-0032.requalified-rem0047.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0047.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0047.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0047.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0047.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0047.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0047.log",
        # NCP-U01-RETAINED-C1-BUILDERS (2026-11-01) point 5: regression-only requalifications
        # of the tasks whose last record has a file NCP-U01 modifies (0028, 0033), and 0031.
        "reports/evidence/G3/OCOR-DEV-0028.requalified-rem0047.json",
        "reports/evidence/G3/OCOR-DEV-0028.requalified-rem0047.log",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0047.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0047.log",
        "reports/evidence/G4/OCOR-DEV-0033.requalified-rem0047.json",
        "reports/evidence/G4/OCOR-DEV-0033.requalified-rem0047.log",
        # NCP-U01-SUPERSESSION-REQUALIFICATIONS (2026-11-02): the decided request; with option A1
        # the requalifications of 0011 and 0032 above are regression-only too.
        "reports/development/decision_requests/NCP-U01-SUPERSESSION-REQUALIFICATIONS.md",
        # OCOR-DEV-REM-0048 (NCP-U02 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the Function &
        # Model Registry package (ocor.registry.v1), its test module, the unit record and the
        # regression-only requalifications of 0005, 0050 and 0082 forced by this allowlist (no
        # existing file changes, so no other sealed input is touched).
        "ocor-runtime/src/ocor_runtime/registry/__init__.py",
        "ocor-runtime/src/ocor_runtime/registry/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/registry/adapters/postgres.py",
        "ocor-runtime/src/ocor_runtime/registry/contract.py",
        "ocor-runtime/src/ocor_runtime/registry/sandbox.py",
        "ocor-runtime/src/ocor_runtime/registry/service.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0048.py",
        "reports/assurance/OCOR-DEV-REM-0048-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0048-RCCAD/OCOR-DEV-REM-0048.json",
        "reports/assurance/OCOR-DEV-REM-0048-RCCAD/OCOR-DEV-REM-0048.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0048.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0048.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0048.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0048.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0048.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0048.log",
        # OCOR-DEV-REM-0049 (NCP-U03 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the conforming
        # C2 Named Query Gateway modules (Problem model, transport adapter), the single audit
        # port (NORMATIVE-CONFORMANCE-PLAN point 2), the C4 object projection, the RED test, the
        # unit record, the qualifying requalifications of the closed tasks whose tests the unit
        # realigns or adapts (0012, 0017, 0031, 0034, 0035, 0037, 0039) and the regression-only
        # requalifications of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/audit/__init__.py",
        "ocor-runtime/src/ocor_runtime/audit/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/audit/adapters/postgres.py",
        "ocor-runtime/src/ocor_runtime/c2/ports.py",
        "ocor-runtime/src/ocor_runtime/c2/problem.py",
        "ocor-runtime/src/ocor_runtime/c2/transport.py",
        "ocor-runtime/src/ocor_runtime/c4/object_projection.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0012.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0017.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0035.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0037.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0039.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0049.py",
        "reports/assurance/OCOR-DEV-REM-0049-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0049-RCCAD/OCOR-DEV-REM-0049.json",
        "reports/assurance/OCOR-DEV-REM-0049-RCCAD/OCOR-DEV-REM-0049.log",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0049.json",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0049.log",
        "reports/evidence/G2/OCOR-DEV-0017.requalified-rem0049.json",
        "reports/evidence/G2/OCOR-DEV-0017.requalified-rem0049.log",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0049.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0049.log",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0049.json",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0049.log",
        "reports/evidence/G4/OCOR-DEV-0035.requalified-rem0049.json",
        "reports/evidence/G4/OCOR-DEV-0035.requalified-rem0049.log",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0049.json",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0049.log",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0049.json",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0049.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0049.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0049.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0049.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0049.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0049.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0049.log",
        # OCOR-DEV-REM-0049 repair 1 (CI of PR #457): distinct candidate paths, sealed records of
        # the unit preserved; regression-only requalifications of 0037 (TypeDB adapter input) and of
        # 0005, 0050 and 0082 forced by this allowlist.
        "reports/assurance/OCOR-DEV-REM-0049-RCCAD/repair-1.json",
        "reports/assurance/OCOR-DEV-REM-0049-RCCAD/repair-1.log",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0049-repair1.json",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0049-repair1.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0049-repair1.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0049-repair1.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0049-repair1.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0049-repair1.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0049-repair1.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0049-repair1.log",
        # OCOR-DEV-REM-0050 (NCP-U04 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): C3 commit admission,
        # the canonical-state-committed event and the C3 -> C5 relay worker, the C4 projector, the
        # PostgreSQL Run Ledger of C8, the C6 issuance port of the memory promotion consumer
        # (NCP-U04-MEMORY-PROMOTION-GATE-PACKAGE, option 1), the RED test, the unit record, the two
        # decided requests that enter main with this unit, and the regression-only requalifications
        # (NCP-UNBINDABLE-REQUALIFICATIONS: no bindable requirement) of the tasks whose tests or
        # inputs the unit changes, and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/c3/admission.py",
        "ocor-runtime/src/ocor_runtime/c3/events.py",
        "ocor-runtime/src/ocor_runtime/c3/relay.py",
        "ocor-runtime/src/ocor_runtime/c4/projector.py",
        "ocor-runtime/src/ocor_runtime/c8/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c8/adapters/postgres_ledger.py",
        "ocor-runtime/src/ocor_runtime/memory/promotion.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0050.py",
        "reports/development/decision_requests/NCP-U03-QUALIFYING-REQUALIFICATIONS.md",
        "reports/development/decision_requests/NCP-U04-MEMORY-PROMOTION-GATE-PACKAGE.md",
        "reports/assurance/OCOR-DEV-REM-0050-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0050-RCCAD/OCOR-DEV-REM-0050.json",
        "reports/assurance/OCOR-DEV-REM-0050-RCCAD/OCOR-DEV-REM-0050.log",
        "reports/evidence/G3/OCOR-DEV-0029.requalified-rem0050.json",
        "reports/evidence/G3/OCOR-DEV-0029.requalified-rem0050.log",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0050.json",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0050.log",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0050.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0050.log",
        "reports/evidence/G4/OCOR-DEV-0036.requalified-rem0050.json",
        "reports/evidence/G4/OCOR-DEV-0036.requalified-rem0050.log",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0050.json",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0050.log",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0050.json",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0050.log",
        "reports/evidence/G4/OCOR-DEV-0046.requalified-rem0050.json",
        "reports/evidence/G4/OCOR-DEV-0046.requalified-rem0050.log",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0050.json",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0050.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0050.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0050.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0050.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0050.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0050.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0050.log",
        # OCOR-DEV-REM-0051 (NCP-U06 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the C5 backbone on
        # canonical-ingestion-envelope:1.2 (envelope, content-addressed schema registry, policy port,
        # failure taxonomy and retry, replay, Event Subscription Contract, in-process Kafka journal and
        # PostgreSQL DLQ/quarantine adapters), the broker qualification tool and the shared C5 test
        # support module, the RED test, the unit record, and the regression-only requalifications of
        # the tasks whose latest record has uv.lock or pyproject.toml among its inputs (point 7), of
        # 0040 and 0041 (adapted and realigned tests, no bindable requirement:
        # NCP-UNBINDABLE-REQUALIFICATIONS) and of 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/c5/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c5/adapters/kafka.py",
        "ocor-runtime/src/ocor_runtime/c5/adapters/postgres.py",
        "ocor-runtime/src/ocor_runtime/c5/envelope.py",
        "ocor-runtime/src/ocor_runtime/c5/policy.py",
        "ocor-runtime/src/ocor_runtime/c5/replay.py",
        "ocor-runtime/src/ocor_runtime/c5/retry.py",
        "ocor-runtime/src/ocor_runtime/c5/schema.py",
        "ocor-runtime/src/ocor_runtime/c5/subscription.py",
        "ocor-runtime/tests/tasks/c5_backbone_fixture.py",
        "ocor-runtime/tests/tasks/c5_kafka_qualification.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0051.py",
        "reports/assurance/OCOR-DEV-REM-0051-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0051-RCCAD/OCOR-DEV-REM-0051.json",
        "reports/assurance/OCOR-DEV-REM-0051-RCCAD/OCOR-DEV-REM-0051.log",
        "reports/evidence/G0/OCOR-DEV-0002.requalified-rem0051.json",
        "reports/evidence/G0/OCOR-DEV-0002.requalified-rem0051.log",
        "reports/evidence/G0/OCOR-DEV-0003.requalified-rem0051.json",
        "reports/evidence/G0/OCOR-DEV-0003.requalified-rem0051.log",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0051.json",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0051.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0051.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0051.log",
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0051.json",
        "reports/evidence/G0/OCOR-DEV-0006.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0007.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0007.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0008.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0008.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0010.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0010.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0011.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0012.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0013.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0013.requalified-rem0051.log",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0051.json",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0015.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0015.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0020.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0020.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0022.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0022.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0023.requalified-rem0051.log",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0051.json",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0051.log",
        "reports/evidence/G4/OCOR-DEV-0041.requalified-rem0051.json",
        "reports/evidence/G4/OCOR-DEV-0041.requalified-rem0051.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0051.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0071.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0071.requalified-rem0051.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0051.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0051.log",
        # OCOR-DEV-REM-0051 repair 1 (CI of PR #480; NCP-U06-0004-REGRESSION-MANIFEST-VALIDATION,
        # option 1): the regression class of evidence_manifest.py validate and its test, the decided
        # request that enters main with this repair, the repair-1 unit record (sealed records of the
        # unit preserved), and the regression-only requalifications of 0004 (evidence_manifest.py
        # input) and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/tools/evidence_manifest.py",
        "reports/tests/test_evidence_manifest_regression_class.py",
        "reports/development/decision_requests/NCP-U06-0004-REGRESSION-MANIFEST-VALIDATION.md",
        "reports/assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.json",
        "reports/assurance/OCOR-DEV-REM-0051-RCCAD/repair-1.log",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0051-r1.json",
        "reports/evidence/G0/OCOR-DEV-0004.requalified-rem0051-r1.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0051-r1.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0051-r1.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0051-r1.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0051-r1.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0051-r1.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0051-r1.log",
        # OCOR-DEV-REM-0052 (NCP-U05 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the C4 projections
        # (durable watermark ledger, quarantine and signed checkpoints on PostgreSQL, drift detector and
        # bounded rebuild from the canonical TerminusDB store, canonical marking evaluator, SHACL shapes of
        # ADD v1.3 section 3.6), the Fuseki configuration with the SHACL service
        # (NCP-U05-FUSEKI-SHACL-SERVICE, option 1), the shared C4 test support module, the RED test, the
        # unit record, the decision requests of the unit that enter main with it, and the regression-only
        # requalifications of 0037, 0038 and 0039 (realigned and adapted tests, no bindable requirement:
        # NCP-UNBINDABLE-REQUALIFICATIONS), of 0073, 0074, 0075, 0077, 0078 and 0079 (compose.yaml
        # input) and of 0005, 0050 and 0082 forced by this allowlist; with NCP-U05-ITERATION-LIMIT
        # (2026-11-05) option B1, the regression-only requalification of 0034 (c2/gateway.py input).
        "deploy/bootstrap/fuseki/config.ttl",
        "ocor-runtime/src/ocor_runtime/c4/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c4/adapters/postgres.py",
        "ocor-runtime/src/ocor_runtime/c4/drift.py",
        "ocor-runtime/src/ocor_runtime/c4/marking.py",
        "ocor-runtime/src/ocor_runtime/c4/shacl.py",
        "ocor-runtime/src/ocor_runtime/c4/watermark.py",
        "ocor-runtime/tests/tasks/c4_projection_fixture.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0052.py",
        "reports/development/decision_requests/NCP-U05-FUSEKI-SHACL-SERVICE.md",
        "reports/development/decision_requests/NCP-U05-FUSEKI-CONFIG-LANGUAGE-POLICY.md",
        "reports/development/decision_requests/NCP-U05-ITERATION-LIMIT.md",
        "reports/assurance/OCOR-DEV-REM-0052-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.json",
        "reports/assurance/OCOR-DEV-REM-0052-RCCAD/OCOR-DEV-REM-0052.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0052.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0052.log",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0052.json",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0052.log",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0052.json",
        "reports/evidence/G4/OCOR-DEV-0037.requalified-rem0052.log",
        "reports/evidence/G4/OCOR-DEV-0038.requalified-rem0052.json",
        "reports/evidence/G4/OCOR-DEV-0038.requalified-rem0052.log",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0052.json",
        "reports/evidence/G4/OCOR-DEV-0039.requalified-rem0052.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0052.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0052.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0052.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0052.log",
        # OCOR-DEV-REM-0053 (NCP-U07 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the C6 action path
        # (the thirteen canonical C6 records with the frozen GatePackage, G-CONTRACT on the signed active
        # ActionType, the signed CapabilityLease with the LeaseValidator, the dispatch ledger and the
        # EMISSION-FENCE, the composition root), the shared C6 test support module, the RED test, the unit
        # record, the decision request of the unit that enters main with it
        # (NCP-U07-C8-TOOL-RUNTIME-LEASE, option 2), and the requalifications of 0030, 0031, 0042, 0043,
        # 0044 and 0058 (realigned and adapted tests, NCP-UNBINDABLE-REQUALIFICATIONS) and of 0005, 0050
        # and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/c6/composition.py",
        "ocor-runtime/src/ocor_runtime/c6/contract.py",
        "ocor-runtime/src/ocor_runtime/c6/dispatch.py",
        "ocor-runtime/src/ocor_runtime/c6/records.py",
        "ocor-runtime/tests/tasks/c6_action_fixture.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0053.py",
        "reports/development/decision_requests/NCP-U07-C8-TOOL-RUNTIME-LEASE.md",
        "reports/assurance/OCOR-DEV-REM-0053-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.json",
        "reports/assurance/OCOR-DEV-REM-0053-RCCAD/OCOR-DEV-REM-0053.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0053.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0053.log",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0053.json",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0053.log",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0053.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0053.log",
        "reports/evidence/G4/OCOR-DEV-0042.requalified-rem0053.json",
        "reports/evidence/G4/OCOR-DEV-0042.requalified-rem0053.log",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0053.json",
        "reports/evidence/G4/OCOR-DEV-0043.requalified-rem0053.log",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0053.json",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0053.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0053.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0053.log",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0053.json",
        "reports/evidence/G5/OCOR-DEV-0058.requalified-rem0053.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0053.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0053.log",
        # OCOR-DEV-REM-0054 (NCP-U08 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): C6 safety and policy
        # (the signed durable stop_epoch behind the StopEpochPort with its PostgreSQL adapter, the five
        # policy effects of the OPA decision point, the resolving marking engine of C2 and C8, the ADD v1.3
        # risk-class names), the shared C6 safety test support module, the RED test, the unit record, the
        # decision request of the unit that enters main with it (NCP-U08-RISK-CLASS-NAME-ADAPTATION,
        # option 1), and the requalifications of 0009, 0014, 0030, 0034, 0035, 0044, 0047 and 0048 (changed
        # inputs, realigned or adapted tests, NCP-UNBINDABLE-REQUALIFICATIONS) and of 0005, 0050 and 0082
        # forced by this allowlist; repair cycle 1: the requalification of REM-0053 required by
        # NCP-U08-RISK-CLASS-NAME-ADAPTATION option 1.
        "ocor-runtime/src/ocor_runtime/c4/marking_resolution.py",
        "ocor-runtime/src/ocor_runtime/c6/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/c6/adapters/postgres_stop.py",
        "ocor-runtime/src/ocor_runtime/kernel/governance.py",
        "ocor-runtime/src/ocor_runtime/security/control_plane.py",
        "ocor-runtime/src/ocor_runtime/security/ports.py",
        "ocor-runtime/tests/tasks/c6_safety_fixture.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_0048.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0054.py",
        "reports/development/decision_requests/NCP-U08-RISK-CLASS-NAME-ADAPTATION.md",
        "reports/assurance/OCOR-DEV-REM-0054-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.json",
        "reports/assurance/OCOR-DEV-REM-0054-RCCAD/OCOR-DEV-REM-0054.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0054.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0054.log",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0054.json",
        "reports/evidence/G1/OCOR-DEV-0009.requalified-rem0054.log",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0054.json",
        "reports/evidence/G1/OCOR-DEV-0014.requalified-rem0054.log",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0054.json",
        "reports/evidence/G3/OCOR-DEV-0030.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-0034.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-0035.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-0035.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-0044.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-0048.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-0048.requalified-rem0054.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0054.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0054.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0054.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0054.log",
        "reports/evidence/G4/OCOR-DEV-REM-0053.requalified-rem0054.json",
        "reports/evidence/G4/OCOR-DEV-REM-0053.requalified-rem0054.log",
        # OCOR-DEV-REM-0055 (remediation B1 of NCP-U08-LANE-TEMPORAL-READINESS, 2026-11-06): the executed
        # typed Temporal check waits for start-up within the bounded wait_ready of qualify.py; the RED test,
        # the unit record, the two NCP-U08 decision requests that enter main with it
        # (NCP-U08-LANE-TEMPORAL-READINESS and NCP-U08-ITERATION-LIMIT, byte-identical with their
        # dispositions), the regression-only requalifications of 0073, 0075, 0079 and REM-0038 (sealed
        # records with the touched files among their inputs) and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0055.py",
        "reports/development/decision_requests/NCP-U08-LANE-TEMPORAL-READINESS.md",
        "reports/development/decision_requests/NCP-U08-ITERATION-LIMIT.md",
        "reports/assurance/OCOR-DEV-REM-0055-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.json",
        "reports/assurance/OCOR-DEV-REM-0055-RCCAD/OCOR-DEV-REM-0055.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0055.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0055.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0055.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-rem0055.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0055.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-rem0055.log",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0055.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-rem0055.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0055.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0055.log",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0055.json",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0055.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0055.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0055.log",
        # OCOR-DEV-REM-0056 (LOCAL-SUITE-FOUR-LANES, 2026-11-07): the local full suite in four lanes with
        # three-level memory admission; the unit record, the decided NCR-GOVERNANCE-002 decision request that
        # enters main with it (byte-identical with its DECIDED_BY_PO disposition, MATRIX-ERRATUM-NCP-U14 point 4),
        # the regression-only requalification of REM-0037 (sealed record with the orchestrator, its guard and
        # lane_weights.json among its inputs) and those of 0005, 0050 and 0082 forced by this allowlist.
        "reports/development/decision_requests/NCR-GOVERNANCE-002-MATRIX-ERRATUM.md",
        "reports/assurance/OCOR-DEV-REM-0056-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.json",
        "reports/assurance/OCOR-DEV-REM-0056-RCCAD/OCOR-DEV-REM-0056.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0056.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0056.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0056.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0056.log",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0056.json",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0056.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0056.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0056.log",
        # OCOR-DEV-REM-0057 (NCP-U09 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the C7 causal runtime
        # (DoWhy identification behind the engine port, the immutable ScenarioRunSpec with the signed causal
        # model, the L2 job ledger of C7 on PostgreSQL and its worker-process runner), the two unit test
        # modules, the unit record, and the regression-only requalifications of 0045 (realigned and adapted
        # tests, NCP-UNBINDABLE-REQUALIFICATIONS) and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/c7/adapters/dowhy_engine.py",
        "ocor-runtime/src/ocor_runtime/c7/adapters/postgres_jobs.py",
        "ocor-runtime/src/ocor_runtime/c7/jobs.py",
        "ocor-runtime/src/ocor_runtime/c7/scenario_run.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0057.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0057_jobs.py",
        "reports/assurance/OCOR-DEV-REM-0057-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.json",
        "reports/assurance/OCOR-DEV-REM-0057-RCCAD/OCOR-DEV-REM-0057.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0057.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0057.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0057.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0057.log",
        "reports/evidence/G4/OCOR-DEV-0045.requalified-rem0057.json",
        "reports/evidence/G4/OCOR-DEV-0045.requalified-rem0057.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0057.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0057.log",
        # OCOR-DEV-REM-0058 (NCP-U10 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): the C8 Governed Agent
        # Kernel (mcp-tool-contract:1.2 registry, governed tool runtime, AgentRun orchestrator), the two
        # shared C8 test fixtures, the unit test module, the unit record, and the regression-only
        # requalifications of 0046 and 0047 (realigned and adapted tests, NCP-UNBINDABLE-REQUALIFICATIONS)
        # and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/c8/tool_contract.py",
        "ocor-runtime/tests/tasks/c8_orchestrator_fixture.py",
        "ocor-runtime/tests/tasks/c8_tool_runtime_fixture.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0058.py",
        "reports/assurance/OCOR-DEV-REM-0058-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.json",
        "reports/assurance/OCOR-DEV-REM-0058-RCCAD/OCOR-DEV-REM-0058.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0058.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0058.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0058.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0058.log",
        "reports/evidence/G4/OCOR-DEV-0046.requalified-rem0058.json",
        "reports/evidence/G4/OCOR-DEV-0046.requalified-rem0058.log",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0058.json",
        "reports/evidence/G4/OCOR-DEV-0047.requalified-rem0058.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0058.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0058.log",
        # OCOR-DEV-REM-0059 (NCP-U11 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): governed memory (the real
        # memory adapters moved out of test_ocor_dev_0051.py into memory/adapters/, point 2; the deletion scopes of lifecycle.py,
        # NCR-MEMORY-003), the unit test module, the unit record,
        # the decision request NCP-U11-REM0023-CONSUMER-GUARD (decided by the PO on 2026-11-09), and the
        # regression-only requalifications of the tasks whose latest record has a changed input (0051, 0052,
        # 0054, 0055, 0059, 0061) and of 0005, 0050 and 0082 forced by this allowlist.
        "ocor-runtime/src/ocor_runtime/memory/adapters/__init__.py",
        "ocor-runtime/src/ocor_runtime/memory/lifecycle.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0059.py",
        "reports/assurance/OCOR-DEV-REM-0059-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.json",
        "reports/assurance/OCOR-DEV-REM-0059-RCCAD/OCOR-DEV-REM-0059.log",
        "reports/development/decision_requests/NCP-U11-REM0023-CONSUMER-GUARD.md",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0059.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0059.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0059.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0051.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0051.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0052.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0052.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0054.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0054.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0055.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0055.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-0059.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-0059.requalified-rem0059.log",
        "reports/evidence/G6/OCOR-DEV-0061.requalified-rem0059.json",
        "reports/evidence/G6/OCOR-DEV-0061.requalified-rem0059.log",
        # OCOR-DEV-REM-0059 preventive review P11: the regression-only requalifications of the sealed remediation
        # units REM-0023 and REM-0036 (supersession of their rem0018 records), and the G6 manifest of the 0061 one.
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0059.log",
        "reports/evidence/G5/OCOR-DEV-REM-0036.requalified-rem0059.json",
        "reports/evidence/G5/OCOR-DEV-REM-0036.requalified-rem0059.log",
        "reports/evidence/G6/MANIFEST.json",
        # OCOR-DEV-REM-0059 repair cycle 1 (VF-001 of OCOR-DEV-REM-0059-3425a01a39c1-0): the decision requests
        # NCP-U11-ADMISSION-QUOTA-COMPOSITION and NCP-U11-ADMISSION-QUOTA-WORLDS (decided on 2026-11-09), byte-identical.
        "reports/development/decision_requests/NCP-U11-ADMISSION-QUOTA-COMPOSITION.md",
        "reports/development/decision_requests/NCP-U11-ADMISSION-QUOTA-WORLDS.md",
        # OCOR-DEV-REM-0060 (NCP-U12 of NORMATIVE-CONFORMANCE-PLAN (2026-10-30)): tests (the schema/meta corpus and the
        # materialised contract integrity over the LLD v1.1 par. 0.2 contracts, the technique routing modules with the
        # causal golden dataset), the unit test module and the unit record.
        "ocor-runtime/tests/schemas/test_contract_meta_corpus.py",
        "ocor-runtime/tests/schemas/test_materialised_contract_integrity.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0060.py",
        "ocor-runtime/tests/techniques/golden/causal_logistics_scm.json",
        "ocor-runtime/tests/techniques/test_c6_fsm_and_lease_state_models.py",
        "ocor-runtime/tests/techniques/test_c7_golden_and_metamorphic.py",
        "ocor-runtime/tests/techniques/test_canonical_kernel_properties.py",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/OCOR-DEV-REM-0060.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/68043efde5e98643060c2e1ea2f685ad987b7545a962b1b205e49f73075a7a27.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/899102c65bc2c412e1bd3919264339bae6d09d1b3756f6a8b645825bf62918bd.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/59bee53dd105fee793496490f88a30b09c53f42a92a3fd17a4acf8985e1cb249.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/30286e68842b5eda2b3164c85f1fd4200ff19804c09f559e8c643a8bf2116597.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/0043e5c71880b8696f14cc449b0e908f5418b4864e06a71d3fb4d4f212543c3f.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/01813e3659933a4d9859596013bfe25ad7e7af6a7c2d6d41299f9815138e9db8.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/0724bfe1aef365588c25f4240cb35f79980337439e79adccbbc108f4198f52b1.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/10857a88a0039a682fdb4a3844fb84182588ddcd8b821ffe420ea1cfbfbba4c7.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/13d46243799875406cdff9e13650ebaf194d3cfafa1b124f32c89f01fb0299ee.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/1b56cc6eaa2c1a7a67570eb36c7b4eeec579b593891924cf74a0e938c385a63b.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/1d5254de1f5cd2b65e2840c11867898bbc80efbab98f343299c70e0beddce4cc.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/204afc837ea66cc7b140037be5e01efb86dda60ec3ede47a703f6721e14efee1.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/209107f86283a9922170f15bae966def08a915ab77b3d3c55a29ded1953e68b6.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/23110211230403caf21c762986fafd4496472a044f98eede55ef073524c2a5ea.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/2353e49f207a3e0400e65e47f0e90107755d765d61627f6dd2f28d2053994cef.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/2824eb926142e9c1ee9fce31f26a5b607d2a3b7661f70fe448d295e526494e2b.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/29f261219f81ed0b68ddd297d1be3b5e1058edcbee8fa31e506c2c85c87e33df.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/2cde1c9e0de57103c4bf81e0b1c3a76a88b6a2773c994c4e9e4a4782fde0865a.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/31aea369e724e06e40899f30e41b4d08322eb801791b7267f074241d775f0735.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/3544e04d35f7f7edb034dd3ec4a2bd6fbd6ed3112c0af0a51a43c41d54569a60.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/3e0be73662e6e6fd830c107acfce112ad504b6b1ef865c6e74f6f08e70bcf70f.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/3ef2655cc3ac7c51a83e7c13ff0f8a1eff98c734348030024ac3ea9d02e2d81e.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/414acbbee490cb6a29abb15c5c352d66b9f05f16da20aa07775a9e275f5d9c77.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/420c13f2c7820cd41eb78cfca2fc76d70c96a0055029a9ec212fb43e2b31313d.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/48b6461f4f3204e5374922a79032eee59c529a5a33047648ebbb0be362eb79f9.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/49fd71140913049fb6a112472f0c8362f51562080d8ce78de76fade74085df2a.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/4e5e3fd55b78f2a6d1c5a7406b1c56e231365dc1d81f85db7df22d0f50b4c23d.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/5286127f64f42644c2de97ecb9644ea3abc1b998ef4281e75cda333fef76faa2.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/537d23a1805f2049de1fbade95135c9c4e3f2a5a365c5343362d7df61a9eafc8.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/54d7c4d66b831d71c8bf868385def82ce7a8e5f04d5a9442160cb8f4340adfe2.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/54e2a5130fbfab151f7c95e66a7e30d3f78a35a698f2ca1d5801a534a13f2115.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/5c1c9a18beaf6cae2dc7e57ce072e69f0fae9d4a487ff6773b137ffe575d8441.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/5ed79c88eb44f58ce4cf8928cc79c19169810514dac0d2afc77fc01a34896584.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/5f1e523cd635a556e0f695f9b35a1a5e7dfe451c50044d377686d23430d8930d.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/63b41f6d1c3911e856d3aa23d9fdfec0502c6bc07a648f5e3e647c36a9dfe156.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/710aceff3f66c7f944ddc63e309e4ff17593ed8291a89019f8b2bf7418c15297.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/71b77c27cb7292862710fafac1656219784ea359610c2babdd7c5ddf2348d02e.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/78959ff58f990212ac1e93fbdbbe473f2f78d817d4482f616c540e6eb2b24351.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/7ca4ad45be94c81b0070d03abb29e4aba24f89681a4e4575264b5e13da759833.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/81ae47229feb5025d59a2c313cd45a50773a26d106528e3a6b92edaa43211164.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/86def088a5671c0659cc0f5d767c02ef5acfc86528ea2ff7b037e658dc517bd6.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/8afafe9ad1b44247f833653a0d44ed1c6c99c905c5f43aa417a182803eb96c89.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/8de31aecc5be33dca62ae794d61cb575cf47a8120f3620974f46b389bc1434b3.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/91e7809b3e27d7be1de9408076076bc6e6dd5b4dae4cd48d190cef0d8ffa906b.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/a1b84e2ee4af165f99a632f2c58b2d2d503a2c843ee2b20459d5267f4e230096.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/a46c72b1296ee5a6c9cdb8f3680368f6f7c669b6bcd6ee5a0cdbaf264b10eb33.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/a60fc0c8126f1bb3a26b618c449c32dd7e31adf317909c65870746bb591edb6d.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/ab927d9148e894212abc26a59210c103594c3011ea30fc469f7d4589bb21ce0b.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/abf173105c169b364e331941cc67d8cc0d536d0f3be6929c6263c0723a9d4866.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/b8d8e765bcf5093d0e0bace2da23d7404858002b7317d7a631945d0c88750744.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/ba42c897ff6d7e342bde2802ce6f09148ec02b4d55251d369f73271a5ec42e8a.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/baaf234d6e1634b6a6f9429d7acf4375be15b4b5fbd1053b7e51c63a9f10fb71.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/c508d039e49400d06e73f392a48d90456e319a3539068c4ff03a22ccb3d32f78.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/c5319c912823888084c13f9685cecc5c38f000ba27e2af76dc90f8873e173a1d.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/c958e5c3432ecd677239b31036af2375afa7453464afed1eb2e87f45c04aeec5.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/c96114c9bc12736206834f31273d44e04e87ad810f816ea5ae69a50315fa9f29.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/c9a5b6d4c67c75a68740873137d2d9180afe574f99116cd77a0e7106b02c0cd1.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/ca6c462fe6ec1e8169f27f1123566b98e0d58ecac03b9313b39a092edec23a4d.xml",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/cc8ff9b4410d8b9ff9e1c862db22a7a8c971e3c63a4171dd93c46df0fb0bf8b9.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/d2ca74232a03a5db7bc7f3f026d0efac9e02d7a267dc380266140cd7fc0b5073.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/d88a5a1eeaaa1d597b1b791caa36166f52da6bf710764f1da712c76b64de7966.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/de730f05b620e8d26021c5263b30599ccd26c8ce3f320e99bb71c85ec4d8ceeb.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/ea6c5eca432eef64c81bf3a2c7f6df5e41347fd50f65dba5f93a6924806d5d85.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/eeedd4d09eaa3c350a6b1010c7e6349656bd1afe2278f4029e532fa68829cfca.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/f1270674d5a87ee07dd8842fceb9600d316ec860bfb14e17e44fa700c19aabe5.json",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/f6a16fcc295e454fb3cddafbc6501f7f4ef5ac469bb360271ee467cbc8eb908b.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/f79963970dc3d6bd285fcaa6ab4df8337ea7a5fd9140a2f1352d262e123c14cc.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/fbbb93dd5687892c49fe31bfcbbad86e816129a817b551339f1810bca72df9fb.log",
        "reports/assurance/OCOR-DEV-REM-0060-RCCAD/artefacts/fe4aa3ad34adc9223ad9673ca51bb3da97aaee822abe237b02ad2cc9b9d7e06c.json",
        # OCOR-DEV-REM-0060: the regression-only requalification of 0031 (mission thread adapted under
        # NCP-U12-TEST-REALIGNMENT-SCOPE and NCP-U12-MISSION-THREAD-RESIDUAL-ASSERTIONS; BR-003 not bindable,
        # NCP-UNBINDABLE-REQUALIFICATIONS point 3) and the six decision requests of the unit, byte-identical.
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0060.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0060.log",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0060.trace",
        "reports/development/decision_requests/NCP-U12-C6-COMMIT-REFUSAL-TRANSITIONS.md",
        "reports/development/decision_requests/NCP-U12-CONTRACT-ERROR-CODES.md",
        "reports/development/decision_requests/NCP-U12-MISSION-THREAD-RESIDUAL-ASSERTIONS.md",
        "reports/development/decision_requests/NCP-U12-REASON-CODE-ENTRIES-PLAN.md",
        "reports/development/decision_requests/NCP-U12-TEST-REALIGNMENT-SCOPE.md",
        "reports/development/decision_requests/NCP-U12-UNPRODUCED-REASON-CODES.md",
        "reports/tests/check_rem0022_ci_evidence.py",
        # REM-0022 repair 1: distinct candidate paths, preserved sealed history.
        'reports/tests/test_rem0022_case_identity.py',
        'reports/assurance/OCOR-DEV-REM-0022-RCCAD/ci-evidence-supersession.json',
        'reports/assurance/OCOR-DEV-REM-0022-RCCAD/ci-evidence-supersession.log',
        'reports/evidence/G2/OCOR-DEV-REM-0022.ci-evidence-supersession.json',
        'reports/evidence/G2/OCOR-DEV-REM-0022.ci-evidence-supersession.log',
        'reports/evidence/G2/OCOR-DEV-0019.requalified-rem0022-ci.json',
        'reports/evidence/G2/OCOR-DEV-0019.requalified-rem0022-ci.log',
        'reports/evidence/G4/OCOR-DEV-0040.requalified-rem0022-ci.json',
        'reports/evidence/G4/OCOR-DEV-0040.requalified-rem0022-ci.log',
        'reports/evidence/G5/OCOR-DEV-0050.requalified-rem0022-ci.json',
        'reports/evidence/G5/OCOR-DEV-0050.requalified-rem0022-ci.log',
        "reports/assurance/OCOR-DEV-REM-0022-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0022-RCCAD/OCOR-DEV-REM-0022.json",
        "reports/assurance/OCOR-DEV-REM-0022-RCCAD/OCOR-DEV-REM-0022.log",
        "reports/evidence/G2/OCOR-DEV-REM-0022.json",
        "reports/evidence/G2/OCOR-DEV-REM-0022.log",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0022.json",
        "reports/evidence/G2/OCOR-DEV-0019.requalified-rem0022.log",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0022.json",
        "reports/evidence/G4/OCOR-DEV-0040.requalified-rem0022.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0022.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0022.log",
        "reports/review/OCOR_FULL_CODE_REVIEW_2026-09-15.md",
        "reports/development/METHOD_COMPLIANCE.json",
        "reports/development/MODEL_HANDOFF.json",
        "reports/development/RECONCILIATION_2026-09-03_DEC-211.md",
        "reports/development/RECONCILIATION_2026-09-12_STATE.md",
        "reports/development/OCOR_DEV_0048_ESCALATION.md",
        "reports/development/OCOR_DEV_0049_ESCALATION.md",
        "reports/development/TERMINAL_BLOCKED_REPORT.json",
        "reports/development/TOOLING_STATE.json",
        "reports/evidence/G0/MANIFEST.json",
        "reports/evidence/G0/OCOR-DEV-0002.requalified.json",
        "reports/evidence/G0/OCOR-DEV-0002.requalified.log",
        "reports/evidence/G0/OCOR-DEV-0003.requalified.json",
        "reports/evidence/G0/OCOR-DEV-0003.requalified.log",
        "reports/evidence/G0/OCOR-DEV-0004.requalified.json",
        "reports/evidence/G0/OCOR-DEV-0004.requalified.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified.log",
        "reports/evidence/G0/OCOR-DEV-0006.requalified.json",
        "reports/evidence/G0/OCOR-DEV-0006.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0007.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0007.requalified.log",
        "reports/evidence/G1/MANIFEST.json",
        "reports/evidence/G1/OCOR-DEV-0008.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0008.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0009.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0009.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0010.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0010.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0011.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0011.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0012.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0012.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0013.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0013.requalified.log",
        "reports/evidence/G1/OCOR-DEV-0014.requalified.json",
        "reports/evidence/G1/OCOR-DEV-0014.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0015.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0015.requalified.log",
        "reports/evidence/G2/MANIFEST.json",
        "reports/evidence/G2/OCOR-DEV-0016.json",
        "reports/evidence/G2/OCOR-DEV-0016.log",
        "reports/evidence/G2/OCOR-DEV-0017.json",
        "reports/evidence/G2/OCOR-DEV-0017.log",
        "reports/evidence/G2/OCOR-DEV-0018.json",
        "reports/evidence/G2/OCOR-DEV-0019.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0019.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0020.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0020.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0018.log",
        "reports/evidence/G2/OCOR-DEV-0021.json",
        "reports/evidence/G2/OCOR-DEV-0022.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0022.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0023.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0023.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0021.log",
        "reports/evidence/G2/OCOR-DEV-0024.json",
        "reports/evidence/G2/OCOR-DEV-0024.log",
        "reports/evidence/G2/OCOR-DEV-0025.json",
        "reports/evidence/G2/OCOR-DEV-0025.log",
        "reports/evidence/G2/OCOR-DEV-0026.json",
        "reports/evidence/G2/OCOR-DEV-0026.log",
        "reports/evidence/G2/OCOR-DEV-0027.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0071.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0071.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0072.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0072.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0070.requalified2.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified2.log",
        "reports/evidence/G2/OCOR-DEV-0071.requalified2.json",
        "reports/evidence/G2/OCOR-DEV-0071.requalified2.log",
        "reports/evidence/G2/OCOR-DEV-0072.requalified2.json",
        "reports/evidence/G2/OCOR-DEV-0072.archive-requalified.json",
        "reports/evidence/G2/OCOR-DEV-0072.archive-requalified.log",
        "reports/evidence/G2/OCOR-DEV-0075.archive-requalified.json",
        "reports/evidence/G2/OCOR-DEV-0075.archive-requalified.log",
        "reports/evidence/G2/OCOR-DEV-0075.rem0017-requalified.json",
        "reports/evidence/G2/OCOR-DEV-0075.rem0017-requalified.log",
        "reports/evidence/G2/OCOR-DEV-0072.requalified2.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0074.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0074.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0076.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0076.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0077.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0077.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0078.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0078.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0027.log",
        "reports/evidence/G2/OCOR-DEV-0079.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0079.log",
        "reports/evidence/G2/OCOR-DEV-0080.json",
        "reports/evidence/G2/OCOR-DEV-0080.log",
        "reports/evidence/G2/OCOR-DEV-0081.json",
        "reports/evidence/G2/OCOR-DEV-0081.requalified.json",
        "reports/evidence/G2/OCOR-DEV-0081.requalified.log",
        "reports/evidence/G2/OCOR-DEV-0081.log",
        "reports/evidence/G2/OCOR-DEV-0082.json",
        "reports/evidence/G2/OCOR-DEV-0082.log",
        "reports/evidence/G2/OCOR-DEV-0083.json",
        "reports/evidence/G2/OCOR-DEV-0083.log",
        "reports/evidence/G2/OCOR-DEV-0084.json",
        "reports/evidence/G2/OCOR-DEV-0084.log",
        "reports/evidence/G2/blockers/MANIFEST.json",
        "reports/evidence/G3/MANIFEST.json",
        "reports/evidence/G3/OCOR-DEV-0028.json",
        "reports/evidence/G3/OCOR-DEV-0028.log",
        "reports/evidence/G3/OCOR-DEV-0029.json",
        "reports/evidence/G3/OCOR-DEV-0029.log",
        "reports/evidence/G3/OCOR-DEV-0030.json",
        "reports/evidence/G3/OCOR-DEV-0030.log",
        "reports/evidence/G3/OCOR-DEV-0031.json",
        "reports/evidence/G3/OCOR-DEV-0031.log",
        "reports/evidence/G4/MANIFEST.json",
        "reports/evidence/G4/OCOR-DEV-0032.json",
        "reports/evidence/G4/OCOR-DEV-0032.requalified.json",
        "reports/evidence/G4/OCOR-DEV-0032.requalified.log",
        "reports/evidence/G4/OCOR-DEV-0032.log",
        "reports/evidence/G4/OCOR-DEV-0033.json",
        "reports/evidence/G4/OCOR-DEV-0033.log",
        "reports/evidence/G4/OCOR-DEV-0034.json",
        "reports/evidence/G4/OCOR-DEV-0034.log",
        "reports/evidence/G4/OCOR-DEV-0035.json",
        "reports/evidence/G4/OCOR-DEV-0035.log",
        "reports/evidence/G4/OCOR-DEV-0036.json",
        "reports/evidence/G4/OCOR-DEV-0036.log",
        "reports/evidence/G4/OCOR-DEV-0037.json",
        "reports/evidence/G4/OCOR-DEV-0037.requalified.json",
        "reports/evidence/G4/OCOR-DEV-0037.requalified.log",
        "reports/evidence/G4/OCOR-DEV-0037.log",
        "reports/evidence/G4/OCOR-DEV-0038.json",
        "reports/evidence/G4/OCOR-DEV-0038.requalified.json",
        "reports/evidence/G4/OCOR-DEV-0038.requalified.log",
        "reports/evidence/G4/OCOR-DEV-0038.log",
        "reports/evidence/G4/OCOR-DEV-0039.json",
        "reports/evidence/G4/OCOR-DEV-0039.log",
        "reports/evidence/G4/OCOR-DEV-0040.json",
        "reports/evidence/G4/OCOR-DEV-0040.log",
        "reports/evidence/G4/OCOR-DEV-0041.json",
        "reports/evidence/G4/OCOR-DEV-0041.log",
        "reports/evidence/G4/OCOR-DEV-0042.json",
        "reports/evidence/G4/OCOR-DEV-0042.log",
        "reports/evidence/G4/OCOR-DEV-0043.json",
        "reports/evidence/G4/OCOR-DEV-0043.log",
        "reports/evidence/G4/OCOR-DEV-0044.json",
        "reports/evidence/G4/OCOR-DEV-0044.log",
        "reports/evidence/G4/OCOR-DEV-0045.json",
        "reports/evidence/G4/OCOR-DEV-0045.log",
        "reports/evidence/G4/OCOR-DEV-0046.json",
        "reports/evidence/G4/OCOR-DEV-0046.log",
        "reports/evidence/G4/OCOR-DEV-0047.json",
        "reports/evidence/G4/OCOR-DEV-0047.log",
        "reports/evidence/G5/MANIFEST.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified.log",
        "reports/evidence/G5/OCOR-DEV-0050.rem0017-requalified.json",
        "reports/evidence/G5/OCOR-DEV-0050.rem0017-requalified.log",
        "reports/evidence/G5/OCOR-DEV-0050.rem0017-parallel-requalified.json",
        "reports/evidence/G5/OCOR-DEV-0050.rem0017-parallel-requalified.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0020.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0020.log",
        "reports/evidence/G5/OCOR-DEV-0051.requalified.json",
        "reports/evidence/G5/OCOR-DEV-0051.requalified.log",
        "reports/evidence/G5/OCOR-DEV-0052.requalified.json",
        "reports/evidence/G5/OCOR-DEV-0052.requalified.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0021.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0021.log",
        "reports/evidence/G5/OCOR-DEV-0052.requalified-rem0021.json",
        "reports/evidence/G5/OCOR-DEV-0052.requalified-rem0021.log",
        "reports/evidence/local-gates/phase0-reconciliation-20260912.json",
        "reports/evidence/local-gates/phase1-language-policy-20260912.json",
        "reports/evidence/local-gates/phase1b-independent-review-corrections-20260912.json",
        "reports/evidence/local-gates/phase2-1-mypy-ruff-gates-20260912.json",
        "reports/evidence/local-gates/phase2-2-interpreter-pin-20260912.json",
        "reports/evidence/local-gates/phase2-3-typescript-sdk-20260912.json",
        "reports/evidence/local-gates/phase2-4-fr047-traceability-20260912.json",
        "reports/evidence/local-gates/phase2-4-backlog-generator-drift-20260912.json",
        "reports/evidence/local-gates/phase3-language-migration-benchmark-20260912.json",
        "reports/evidence/local-gates/phase3-escalation-disposition-20260913.json",
        "reports/development/environment-evidence-dec-211.json",
        "reports/development/PHASE3_LANGUAGE_MIGRATION_DECISION.md",
        "reports/benchmarks/fixtures/phase3_canonical_corpus.json",
        "reports/benchmarks/phase3_language_migration_benchmark_20260912.json",
        "reports/tests/autonomous_tooling_tdd_evidence.json",
        "reports/tests/evidence/dec211/green.log",
        "reports/tests/evidence/dec211/red.log",
        "reports/tests/evidence/dec211/refactor.log",
        "reports/tests/evidence/dec212/green.log",
        "reports/tests/evidence/dec212/red.log",
        "reports/tests/evidence/dec212/refactor.log",
        "reports/tests/language_policy_tdd_evidence.json",
        "reports/tests/evidence/rem_generate_contracts_refs/red.log",
        "reports/tests/evidence/rem_backlog_generator_drift/red.log",
        "reports/tests/evidence/rem_evidence_input_drift/red.log",
        "reports/tests/test_backlog_generator_reality_parity.py",
        "reports/tests/test_bootstrap_lock_validation.py",
        "reports/tests/test_evidence_input_drift.py",
        "reports/tests/test_runtime_evidence_validator.py",
        "reports/tests/test_generate_contracts_reference_resolution.py",
        "reports/tests/test_language_migration_benchmark_harness.py",
        "reports/tests/test_autonomous_tooling_policy.py",
        "reports/tests/test_rccad_methodology.py",
        "reports/tests/test_validate_language_policy.py",
        "scripts/bootstrap_ci_environment.py",
        "scripts/acquire_fuseki_archive.py",
        "scripts/run_qualifying_campaign.py",
        "reports/development/decision_requests/REM-0017-CI-0049-RELAY-HEALTH.md",
        "reports/development/decision_requests/REM-0017-CI-KIND-INSPECT-TIMEOUT.md",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/pin-rebalance-20261015.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/pin-rebalance-20261015.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-pin-rebalance-20261015.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-pin-rebalance-20261015.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/kind-timeout-20261014.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/kind-timeout-20261014.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-kind-timeout-20261014.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-kind-timeout-20261014.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/relay-observation-20261014.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/relay-observation-20261014.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-relay-20261014.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-relay-20261014.log",
        "scripts/observe_kind_teardown.py",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0017-20261014.json",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0017-20261014.log",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-resume-20261014.json",
        "reports/assurance/OCOR-DEV-REM-0017-RCCAD/repair-1-resume-20261014.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-20261014.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0017-20261014.log",
        "scripts/provision_qualification_tools.py",
        "reports/tests/test_qualifying_campaign_guard.py",
        "reports/tests/test_kind_teardown_observation.py",
        "reports/tests/test_ci_fuseki_archive.py",
        "reports/tests/test_fuseki_archive_acquisition.py",
        "scripts/bootstrap_development_environment.py",
        "scripts/build_ocor_development_plan.py",
        "scripts/capture_environment_evidence.py",
        "scripts/fault_inject_test_environment.py",
        "scripts/ocor_autonomous_delivery.py",
        "scripts/ocor_bootstrap_lib.py",
        "scripts/preflight_environment.py",
        "scripts/reset_test_environment.py",
        "scripts/run_language_migration_benchmark.py",
        "scripts/resume_autonomous_delivery.py",
        "scripts/run_dec211_evidence.py",
        "scripts/validate_evidence_input_drift.py",
        "scripts/validate_language_policy.py",
        "scripts/validate_ocor_change_scope.py",
        "scripts/validate_runtime_evidence.py",
        "scripts/verify.py",
        "scripts/verify_external_services.py",
        "scripts/validate_ocor_development_plan.py",
        "scripts/validate_rccad.py",
        "spikes/c3_backend/__init__.py",
        "spikes/c3_backend/concurrency_oracle.py",
        "spikes/typedb_exact_commit/__init__.py",
        "spikes/typedb_exact_commit/adapter.py",
        "spikes/jena_marking/__init__.py",
        "spikes/jena_marking/adapter.py",
        "spikes/control_plane_latency/__init__.py",
        "spikes/control_plane_latency/probe.py",
        "spikes/non_interference/__init__.py",
        "spikes/non_interference/equivalence.py",
        "spikes/memory_deletion/__init__.py",
        "spikes/memory_deletion/saga.py",
        "spikes/restore_no_resurrection/__init__.py",
        "spikes/restore_no_resurrection/journal.py",
        "spikes/context_replay/__init__.py",
        "spikes/context_replay/replay.py",
        # OCOR-DEV-REM-0062 (FABLE52-POST-POC-PROGRAMME point 3): post-PoC plan
        # files, validator, decision request and regression-only requalifications.
        "docs/development_plan/post_poc/README.md",
        "docs/development_plan/post_poc/OCOR_POST_POC_BACKLOG.json",
        "docs/development_plan/post_poc/OCOR_POST_POC_DEPENDENCY_GRAPH.json",
        "docs/development_plan/post_poc/OCOR_POST_POC_REQUIREMENT_ALLOCATION.json",
        "docs/development_plan/post_poc/OCOR_POST_POC_EXTERNAL_DECISIONS.json",
        "scripts/validate_post_poc_plan.py",
        "scripts/check_execution_commit_inputs.py",
        "reports/tests/test_validate_post_poc_plan.py",
        "reports/tests/test_check_execution_commit_inputs.py",
        "reports/development/decision_requests/POST-POC-BACKLOG-ACTIVATION.md",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.json",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/OCOR-DEV-REM-0062.log",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/red.log",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/green.log",
        "reports/assurance/OCOR-DEV-REM-0062-RCCAD/pre-campaign.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0062.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0062.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0062.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0062.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0062.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0062.log",
        # FUSEKI-LOCAL-IDENTITY-REBUILD-20261113 option 1: regression-only
        # requalification after the local Fuseki engine id reacquisition.
        # OCOR-DEV-0005, 0050 and 0082 are the standing allowlist amendment.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-fuseki-20261113.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-fuseki-20261113.log",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-fuseki-20261113.json",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-fuseki-20261113.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-fuseki-20261113.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-fuseki-20261113.log",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-fuseki-20261113.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-fuseki-20261113.log",
        # FUSEKI-REBUILD-IDENTITY-20261121 option 1: regression-only
        # requalification after the local Fuseki engine id reacquisition.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-fuseki-20261121.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0070.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0073.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0074.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0075.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0076.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0077.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0078.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0079.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-REM-0022.requalified-fuseki-20261121.log",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-fuseki-20261121.json",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-fuseki-20261121.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-fuseki-20261121.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-fuseki-20261121.log",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-fuseki-20261121.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-fuseki-20261121.log",
        # OCOR-DEV-REM-0064 (FABLE52-EXTENSION-NCP-U15-ID-COLLISION point 4):
        # conformance-register entries, decision file and regression-only requalifications.
        "reports/development/decision_requests/FABLE52-EXTENSION-ASSESSMENT.md",
        "reports/assurance/OCOR-DEV-REM-0064-RCCAD/README.md",
        "scripts/probe_ncr_claim_identity_mission.py",
        "reports/assurance/OCOR-DEV-REM-0064-RCCAD/OCOR-DEV-REM-0064.json",
        "reports/assurance/OCOR-DEV-REM-0064-RCCAD/integrity.log",
        "reports/assurance/OCOR-DEV-REM-0064-RCCAD/regression.log",
        "reports/assurance/OCOR-DEV-REM-0064-RCCAD/probe.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0064.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0064.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0064.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0064.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0064.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0064.log",
        # OCOR-DEV-REM-0069 (FUSEKI-ARCHIVE-COPY-20261123-CYCLE3-NO-GO option 1):
        # closed set that replaces the 23 entries. This commit adds the README only.
        "reports/assurance/OCOR-DEV-REM-0069-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0069-RCCAD/OCOR-DEV-REM-0069.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0069.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0069.log",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0069.json",
        "reports/evidence/G2/OCOR-DEV-0072.requalified-rem0069.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0069.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0069.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0069.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0069.log",
        # OCOR-DEV-REM-0068 RED: contract README, current-head test, and red.log.
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/red.log",
        "reports/tests/test_validate_current_evidence_head.py",
        # OCOR-DEV-REM-0068 GREEN: production gate, green.log, and one
        # reconciliation JSON and log per completed task.
        "scripts/validate_current_evidence_head.py",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/green.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0001.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0001.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0002.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0002.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0003.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0003.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0004.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0004.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0005.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0005.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0006.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0006.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0007.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0007.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0008.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0008.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0009.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0009.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0010.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0010.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0011.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0011.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0012.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0012.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0013.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0013.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0014.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0014.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0015.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0015.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0016.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0016.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0017.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0017.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0018.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0018.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0019.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0019.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0020.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0020.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0021.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0021.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0022.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0022.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0023.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0023.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0024.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0024.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0025.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0025.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0026.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0026.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0027.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0027.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0028.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0028.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0029.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0029.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0030.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0030.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0031.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0031.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0032.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0032.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0033.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0033.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0034.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0034.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0035.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0035.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0036.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0036.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0037.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0037.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0038.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0038.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0039.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0039.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0040.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0040.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0041.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0041.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0042.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0042.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0043.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0043.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0044.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0044.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0045.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0045.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0046.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0046.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0047.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0047.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0048.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0048.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0049.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0049.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0050.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0050.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0051.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0051.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0052.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0052.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0053.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0053.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0054.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0054.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0055.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0055.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0056.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0056.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0057.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0057.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0058.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0058.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0059.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0059.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0061.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0061.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0070.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0070.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0071.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0071.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0072.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0072.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0073.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0073.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0074.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0074.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0075.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0075.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0076.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0076.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0077.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0077.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0078.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0078.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0079.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0079.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0080.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0080.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0081.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0081.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0082.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0082.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0083.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0083.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0084.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0084.log",
        # OCOR-DEV-REM-0068 regression requalification. The evidence commit
        # that stores these records does not change this script. The unit
        # record and the pre-campaign log are allowlisted here so a later
        # evidence commit can add them without a second digest change.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068.log",
        # OCOR-DEV-REM-0068-GUARD-ADMISSION (2026-11-27) option 1. The proof
        # file change supersedes the 0005 and 0050 heads. 0082 does not pin
        # the proof file; it is requalified only because this allowlist digest
        # changes. The evidence commit does not change this script.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-guard.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-guard.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-guard.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-guard.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-guard.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-guard.log",
        # OCOR-DEV-REM-0068 repair 1. The proof file and this allowlist change
        # again. 0005 and 0050 pin the proof file. 0082 pins only this script.
        # The evidence commit does not change this script.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-repair1.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0068-repair1.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-repair1.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0068-repair1.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-repair1.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0068-repair1.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.json",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-REM-0068.log",
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/pre-campaign.log",
        # EVIDENCE-INPUTS-AND-RETENTION (2026-12-02) option A1. One
        # regression requalification. The measured command does not read
        # this file, so these allowlist lines do not require another one.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-evidence-inputs-a1.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-evidence-inputs-a1.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-evidence-inputs-a1.trace",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-evidence-inputs-a1.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-evidence-inputs-a1.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-evidence-inputs-a1.trace",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-evidence-inputs-a1.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-evidence-inputs-a1.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-evidence-inputs-a1.trace",
        # EVIDENCE-INPUTS-B2-SIZE-CEILING (2026-12-02) option 1. The cited
        # campaign result only. The measured tests do not read this path, so
        # this line does not require another requalification.
        "reports/assurance/EVIDENCE-INPUTS-A1/artefacts/3eca5630f9d0d598a06ee68123ee77a1d97aa5d304c56fb0e6ee751d047b28ba.json",
        # REM-0063-CI-ARGV-LAUNCHER (2026-11-20) option 1: regression-only
        # requalification after the counted campaign launcher. OCOR-DEV-0005,
        # 0050 and 0082 are the standing allowlist amendment.
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-ci-argv.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-ci-argv.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-ci-argv.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-ci-argv.log",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-rem0063-ci-argv.json",
        "reports/evidence/G2/OCOR-DEV-REM-0018.requalified-rem0063-ci-argv.log",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0063-ci-argv.json",
        "reports/evidence/G2/OCOR-DEV-REM-0038.requalified-rem0063-ci-argv.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-ci-argv.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-ci-argv.log",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0063-ci-argv.json",
        "reports/evidence/G5/OCOR-DEV-REM-0023.requalified-rem0063-ci-argv.log",
        # OCOR-DEV-REM-0067-HELM-OPENBAO-MOUNT (2026-12-11) option 1.
        # REM-0071 tests, recorded proofs and regression-only requalification of 0049.
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/OCOR-DEV-REM-0071.json",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/020ac87055b6f1ba9c62c2e8db270f51b226b54b94adba88829d861ba803d80f.xml",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/219e8628a3373a25af31dfe23adda0d5c920fa890cbe7215fdd80a9e9aff63e2.json",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/287459a55c7442b7f8f11f3e7888364ee52b325a4846f1215d43d26151df2e5a.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/355fc4d7d2ad90fc1af2b2912a0054d5b95df842f6e85dce3189942b62a56575.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/95e0a41d4919ffd0eda8c04785ea005b2bcc1afceeeb8674f544de24d2a83fa4.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/dcdc4522db9c939c4ae0f3ca111712f18b1d94a451c3dad256677135185aa97d.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/111f609ffa736972687122c67d04e58c4c937e11046f4672dd452a91b834558d.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/1dca912e707a4c7190ae97c9d692ce3cfa514493e03bfe5ef2a6ddd5ee303604.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/7ad693ab0953af12d43cc97c5eb470b60e061bc35b92bacc671cb6ff9eb4741a.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/832e911ad2fc3ffc57175118b63d2222b9c0ebab11e5b22da2b12a64372cddc6.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/9a1b73ad1b1dd507a73bce5a5b070ed78800f7503f04252f0e75adacbedb551c.xml",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/c25d73cd083886feaaa7682ca864bd556c357a5ae20c8c6db64841b231ee83b7.trace",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/d3f64671759c625e0fce74cb911b6640e2cc7a2b1b371798dc4d6ea6dac38c97.log",
        "reports/assurance/OCOR-DEV-REM-0071-RCCAD/artefacts/fdcc79294f78458cfbae0fa1bc6b56300fd931bdb31255848a9d0e680eaf8bc1.log",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0071.json",
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0071.log",
        "reports/tests/test_rem0071_openbao_transit_initialization.py",
        # Alignment of PR #722 onto origin/main 45784f3b0426a98be697e9aed1a3748d4a02bb91.
        # Seal 7b0b90ee79bdae51b22365faca2a54159502a44f stays in history.
        # Paths already authorized on that branch and absent from this allowlist.
        "docs/development_plan/OCOR_MCP_2026-07-28_PROFILE.md",
        "ocor-runtime/src/ocor_runtime/c1/mcp_profile.py",
        "ocor-runtime/src/ocor_runtime/c2/mcp_boundary.py",
        "ocor-runtime/src/ocor_runtime/c8/mcp_call.py",
        "ocor-runtime/tests/fixtures/mcp/2026-07-28/DEPENDENCY.md",
        "ocor-runtime/tests/fixtures/mcp/2026-07-28/LICENSE",
        "ocor-runtime/tests/fixtures/mcp/2026-07-28/changelog.mdx",
        "ocor-runtime/tests/fixtures/mcp/2026-07-28/schema.json",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063.py",
        "ocor-runtime/tests/tasks/rem0063_helpers.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_2.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_3.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_4.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_5.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_6.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_7.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_part_8.py",
        "ocor-runtime/tests/tasks/test_ocor_dev_rem_0063_partition_budget.py",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0063-partition-alignment.json",
        "reports/evidence/G3/OCOR-DEV-0031.requalified-rem0063-partition-alignment.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/536570163e96d0fe0c67607f95af149e7e5490d93299a3d68c5f11a44ac19419.xml",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/a6c2781e60fa93d50fa374c521b83be09d376e91b6574d0c4c49f37393f77f3a.trace",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/artefacts/f589d579523aa7f16b9192bf818d9660192042a2bef572792fcd2e0593129ab3.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/README.md",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/execution-commit-inputs.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/green.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/pre-campaign.log",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/red.log",
        "reports/tests/cycle11_library_probe.py",
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/cycle11_library_probe.out.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle11.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle11.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle11.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle11.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle11.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle11.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-step7.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-step7.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-step7.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-step7.log",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063.log",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063.log",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-step7.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-step7.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-step7b.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-step7b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12b.log",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12c.log",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12c.log",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12c.log",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12c.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12c.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12c.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12c.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12c.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12c.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12c.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12c.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12d.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12d.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12d.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12d.log",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12d.json",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12d.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12d-orphan.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12d-orphan.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12d-orphan.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12d-orphan.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12d-orphan.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12d-orphan.log",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-step7b.json",
        "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-step7b.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-step7b.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-step7b.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063.log",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle10.json",
        "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle10.log",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle10.json",
        "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle10.log",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle10.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle10.log",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063.json",
        "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063.log",
    }
    planning_paths = {
        "docs/development_plan/OCOR_AGENT_CONTEXT_MANIFEST.json",
        "docs/development_plan/OCOR_DEPENDENCY_DAG.mmd",
        "docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json",
        "reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md",
        "reports/planning/OCOR_PLAN_RUN_STATE.json",
        "scripts/validate_ocor_development_plan.py",
    }
    def allowed(path: str) -> bool:
        planning = path in planning_paths
        return planning or (args.authorized_extension and path in extension_paths)
    unauthorized = sorted(path for path in set(changed + untracked) if not allowed(path))
    v.check("authorized planning-only diff", not unauthorized, unauthorized)

    counts = Counter(record["status"] for record in v.records)
    critical_findings = [record for record in v.records if record["status"] == "FAIL"]
    report_lines = [
        "# OCOR Planning Validation Report", "",
        f"Validation commit/base: `{args.base_ref}`. Mechanical result: **{'PASS' if not critical_findings else 'FAIL'}**.", "",
        f"Checks: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NOT_EXECUTED']} NOT_EXECUTED. Optional unavailable tools are never counted as PASS.", "",
        "## Mechanical checks", "", "| Check | Status | Detail |", "|---|---|---|",
    ]
    for record in v.records:
        detail = json.dumps(record["detail"], ensure_ascii=False).replace("|", "\\|")
        report_lines.append(f"| {record['check']} | `{record['status']}` | {detail} |")
    report_lines.extend([
        "", "## Independent adversarial review", "",
        "The first complete plan was challenged for stale component naming, 32-vs-44 FSM drift, mock/compatibility evidence promotion, late integration, missing memory, unsafe shared-file parallelism, rollback ambiguity, unbounded contexts, real-backend gaps and Production-claim leakage.", "",
        "Closed remediations: authoritative C1-C8 ownership is explicit; G2 contains 13 bounded spikes; G3 integrates early; G5 covers every memory kind/scope/lifecycle; G6 requires real non-skipped BA/FGM/FSM/mission/recovery evidence; exact ownership is collision-checked; every task has negative criteria, evidence, rollback and <=60k context; prohibited claims are mechanically scanned.", "",
        "Residual limitations: external markdownlint and Mermaid rendering are `NOT_EXECUTED` because executables are unavailable. Deterministic local fallbacks validate Markdown structure and Mermaid nodes/edges. This is not a runtime limitation and does not convert those optional checks to PASS.", "",
        "## Findings ledger", "",
        "| Finding | Initial severity | Remediation | Revalidation |", "|---|---|---|---|",
        "| PL-AR-001 component-label drift | CRITICAL | Replace label-derived planning with approved C1-C8 workstreams and explicit migration tasks | PASS: C1-C8 coverage |",
        "| PL-AR-002 32/44 FSM | CRITICAL | Add fidelity spike, exact implementation and 44-case campaign | PASS: 44 exact IDs |",
        "| PL-AR-003 mock evidence risk | CRITICAL | Mark existing EV/BA as compatibility/preparatory and require selected real services | PASS: qualifying trace checks |",
        "| PL-AR-004 integration too late | HIGH | Put real C1-C8 thread at G3 and full thread at G6 | PASS: DAG paths |",
        "| PL-AR-005 memory absent | CRITICAL | Nine implementation tasks plus FGM-01–20 | PASS: taxonomy/scope/lifecycle/FGM coverage |",
        "| PL-AR-006 unsafe parallel edits | HIGH | Exact task ownership and mechanical same-wave collision test | PASS |",
        "| PL-AR-007 vague rollback/context | HIGH | Per-task revert/migration protocol and bounded context budget | PASS |",
        "| PL-AR-008 hidden Production claim | CRITICAL | Separate Production campaign and prohibited-claim scanner | PASS |",
    ])
    report_path = REPORT / "OCOR_PLANNING_VALIDATION_REPORT.md"
    report_path.write_text("\n".join(report_lines).rstrip() + "\n", encoding="utf-8")

    if state.get("completed_phase") != "DELIVER":
        state["completed_phase"] = "VALIDATE" if not critical_findings else "REPAIR"
    state["validation_status"] = "PASS" if not critical_findings else "FAIL"
    state["validation_summary"] = dict(counts)
    # Report and validator are added after validation; run-state itself is excluded to avoid a self-hash.
    for path in (report_path, ROOT / "scripts/validate_ocor_development_plan.py"):
        state.setdefault("artifact_hashes", {})[str(path.relative_to(ROOT))] = sha256(path)
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": "PASS" if not critical_findings else "FAIL", "counts": dict(counts), "tasks": len(tasks), "requirements": len(trace_rows), "waves": max(waves.values()), "critical_days": duration}, ensure_ascii=False))
    return 0 if not critical_findings else 1


if __name__ == "__main__":
    sys.exit(main())
