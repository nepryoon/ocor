"""OCOR-DEV-0001 delivery-control and autonomous-runner tests."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from argparse import Namespace
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def load_module(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


delivery = load_module("ocor_autonomous_delivery", "scripts/ocor_autonomous_delivery.py")
scope = load_module("validate_ocor_change_scope", "scripts/validate_ocor_change_scope.py")


@pytest.fixture(scope="module")
def plan():
    loaded = delivery.Plan.load(ROOT)
    assert loaded.validate() == []
    return loaded


def test_backlog_schema_context_and_dag_parse(plan):
    original = {f"OCOR-DEV-{number:04d}" for number in range(1, 70)}
    bootstrap = {f"OCOR-DEV-{number:04d}" for number in range(70, 85)}
    assert set(plan.tasks) == original | bootstrap
    assert len(plan.dag_nodes) == 84
    assert plan.context_for("OCOR-DEV-0001")["max_input_tokens"] == 28000


def test_dependency_ready_selection_starts_with_task_0001(plan):
    state = delivery.new_state(plan)
    assert [task["id"] for task in delivery.ready_tasks(plan, state)] == ["OCOR-DEV-0001"]


def test_hard_dependency_blocks_and_acceptance_unblocks_task_0002(plan):
    state = delivery.new_state(plan)
    assert "OCOR-DEV-0002" not in {task["id"] for task in delivery.ready_tasks(plan, state)}
    state["tasks"]["OCOR-DEV-0001"]["status"] = "ACCEPTED"
    ready = {task["id"] for task in delivery.ready_tasks(plan, state)}
    assert {"OCOR-DEV-0002", "OCOR-DEV-0004"} <= ready


def test_delivery_gate_blocks_later_gate_until_prior_gate_closes(plan):
    state = delivery.new_state(plan)
    for task_id in plan.backlog["gates"]["G0"]["required_tasks"]:
        state["tasks"][task_id]["status"] = "ACCEPTED"
    assert any(task["delivery_gate"] == "G1" for task in delivery.ready_tasks(plan, state))
    state["tasks"]["OCOR-DEV-0006"]["status"] = "PENDING"
    assert all(task["delivery_gate"] == "G0" for task in delivery.ready_tasks(plan, state))


def test_cycle_detection_fails_closed():
    tasks = {
        "OCOR-DEV-0001": {"hard_dependencies": ["OCOR-DEV-0002"], "soft_dependencies": []},
        "OCOR-DEV-0002": {"hard_dependencies": ["OCOR-DEV-0001"], "soft_dependencies": []},
    }
    with pytest.raises(delivery.DeliveryError, match="cycle"):
        delivery.topological_order(tasks)


def test_retry_exhaustion_is_invalid(plan):
    state = delivery.new_state(plan)
    state["tasks"]["OCOR-DEV-0001"]["retries"] = plan.config["max_retries"] + 1
    assert any("retry budget exceeded" in error for error in delivery.validate_state(plan, state))


def test_state_recovery_releases_interrupted_ownership(plan):
    state = delivery.new_state(plan)
    state["tasks"]["OCOR-DEV-0001"]["status"] = "RUNNING"
    state["ownership_locks"]["OCOR-DEV-0001"] = [".github/CODEOWNERS"]
    assert delivery.recover_interrupted(state) == ["OCOR-DEV-0001"]
    assert state["tasks"]["OCOR-DEV-0001"]["status"] == "PENDING"
    assert not state["ownership_locks"]


def test_bounded_retry_recovery_stops_at_budget(plan):
    state = delivery.new_state(plan)
    task = state["tasks"]["OCOR-DEV-0001"]
    task.update(status="FAILED_IMPLEMENTATION", retries=1)
    assert delivery.recover_interrupted(state, max_retries=2) == ["OCOR-DEV-0001"]
    task.update(status="FAILED_IMPLEMENTATION", retries=2)
    assert delivery.recover_interrupted(state, max_retries=2) == []


@pytest.mark.parametrize("status", sorted(delivery.EXTERNAL_WAITING))
def test_external_waiting_is_valid_nonterminal_and_not_recovered(plan, status):
    state = delivery.new_state(plan)
    state["tasks"]["OCOR-DEV-0001"].update(
        status=status,
        external_blocker={
            "code": status,
            "evidence_sha256": "a" * 64,
            "recorded_against_commit": "b" * 40,
        },
    )
    assert delivery.validate_state(plan, state) == []
    assert delivery.recover_interrupted(state) == []
    assert state["tasks"]["OCOR-DEV-0001"]["status"] == status
    assert delivery.ready_tasks(plan, state) == []


def test_external_waiting_record_and_clear_are_auditable(plan):
    state = delivery.new_state(plan)
    record = {
        "detail": "real backend is not locally available",
        "evidence_path": "reports/evidence/G2/blockers/OCOR-DEV-0016.json",
        "evidence_sha256": "b" * 64,
        "recorded_against_commit": "c" * 40,
        "external_action_required": "preload the approved backend image",
    }
    delivery.record_external_waiting(
        state, "OCOR-DEV-0001", "WAITING_EXTERNAL_SERVICE", record
    )
    summary = delivery.summarize(plan, state)
    assert summary["status_counts"]["WAITING_EXTERNAL_SERVICE"] == 1
    assert summary["dependency_ready"] == []
    assert summary["external_blockers"][0]["task_id"] == "OCOR-DEV-0001"
    assert state["history"][-1]["event"] == "EXTERNAL_BLOCKER_RECORDED"
    delivery.clear_external_waiting(state, "OCOR-DEV-0001")
    assert state["tasks"]["OCOR-DEV-0001"]["status"] == "PENDING"
    assert "external_blocker" not in state["tasks"]["OCOR-DEV-0001"]
    assert state["history"][-1]["event"] == "EXTERNAL_BLOCKER_CLEARED"


def test_external_blocker_evidence_is_nonqualifying_and_content_addressed(
    plan, tmp_path
):
    isolated = replace(plan, root=tmp_path)
    task = plan.tasks["OCOR-DEV-0016"]
    path = tmp_path / "reports/evidence/G2/blockers/OCOR-DEV-0016.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "task_id": task["id"],
                "delivery_gate": "G2",
                "status": "WAITING_EXTERNAL_SERVICE",
                "recorded_against_commit": "c" * 40,
                "inputs_tree_sha": plan.config["compensating_protection"]["inputs_tree_sha"],
                "mandatory_test_disposition": "NOT_EXECUTED",
                "summary": "TerminusDB is absent.",
                "required_services": ["TerminusDB"],
                "observations": [{"check": "local image inventory", "outcome": "ABSENT"}],
                "external_action_required": "Preload the approved TerminusDB artifact.",
                "claims": {
                    "E1": 0,
                    "E2": 0,
                    "production_readiness": "NO-GO",
                    "task_accepted": False,
                },
            }
        ),
        encoding="utf-8",
    )
    (path.parent / "MANIFEST.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "gate": "G2",
                "evidence_class": "EXTERNAL_BLOCKER_NON_QUALIFYING",
                "artifacts": [
                    {
                        "task_id": task["id"],
                        "path": path.name,
                        "status": "WAITING_EXTERNAL_SERVICE",
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    record = delivery.external_blocker_record(
        isolated, task, "WAITING_EXTERNAL_SERVICE", path, "c" * 40
    )
    assert record["evidence_path"] == "reports/evidence/G2/blockers/OCOR-DEV-0016.json"
    assert len(record["evidence_sha256"]) == 64
    assert delivery.evidence_qualifies(tmp_path, task)[0] is False


def test_external_blocker_evidence_rejects_pass_claim(plan, tmp_path):
    isolated = replace(plan, root=tmp_path)
    task = plan.tasks["OCOR-DEV-0016"]
    path = tmp_path / "reports/evidence/G2/blockers/OCOR-DEV-0016.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "task_id": task["id"],
                "delivery_gate": "G2",
                "status": "WAITING_EXTERNAL_SERVICE",
                "recorded_against_commit": "c" * 40,
                "inputs_tree_sha": plan.config["compensating_protection"]["inputs_tree_sha"],
                "mandatory_test_disposition": "PASS",
                "summary": "invalid",
                "required_services": ["TerminusDB"],
                "observations": [{"check": "inventory", "outcome": "ABSENT"}],
                "external_action_required": "provide it",
                "claims": {
                    "E1": 0,
                    "E2": 0,
                    "production_readiness": "NO-GO",
                    "task_accepted": False,
                },
            }
        ),
        encoding="utf-8",
    )
    (path.parent / "MANIFEST.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "gate": "G2",
                "evidence_class": "EXTERNAL_BLOCKER_NON_QUALIFYING",
                "artifacts": [
                    {
                        "task_id": task["id"],
                        "path": path.name,
                        "status": "WAITING_EXTERNAL_SERVICE",
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(delivery.DeliveryError, match="identity, fence, or claim"):
        delivery.external_blocker_record(
            isolated, task, "WAITING_EXTERNAL_SERVICE", path, "c" * 40
        )


def test_file_ownership_collision_is_rejected(plan):
    state = delivery.new_state(plan)
    state["ownership_locks"]["other"] = [".github"]
    with pytest.raises(delivery.DeliveryError, match="collision"):
        delivery.acquire_ownership(plan, state, "OCOR-DEV-0001")


def test_dry_run_does_not_create_state(plan, tmp_path, capsys):
    state_path = tmp_path / "state.json"
    assert delivery.main(["--repo", str(ROOT), "--state", str(state_path), "--dry-run"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["mutated"] is False
    assert output["selected"] == ["OCOR-DEV-0001"]
    assert not state_path.exists()


def test_red_ci_and_absent_required_context_block_promotion():
    green, reason = delivery.ci_is_green(
        [{"name": "validation-closure", "status": "COMPLETED", "conclusion": "FAILURE"}],
        ["validation-closure"],
    )
    assert green is False and "red" in reason
    green, reason = delivery.ci_is_green([], ["validation-closure"])
    assert green is False and "absent" in reason


@pytest.mark.parametrize("status", ["SKIPPED", "UNAVAILABLE", "NOT_EXECUTED", "XFAIL"])
def test_nonexecuted_results_cannot_be_promoted(plan, status):
    state = delivery.new_state(plan)
    state["tasks"]["OCOR-DEV-0001"]["status"] = status
    assert delivery.validate_state(plan, state)
    assert delivery.status_is_qualifying(status) is False


def test_stop_after_task_and_gate_are_deterministic():
    task = {"delivery_gate": "G0"}
    assert delivery.should_stop_after(task, Namespace(stop_after_task=True, stop_after_gate=None))
    assert delivery.should_stop_after(task, Namespace(stop_after_task=False, stop_after_gate="G0"))
    assert not delivery.should_stop_after(task, Namespace(stop_after_task=False, stop_after_gate="G1"))


def test_immutable_path_guard_rejects_negative_fixture():
    assert scope.is_immutable("inputs/normative/fixture.md")
    assert scope.main(["--repo", str(ROOT), "--path", "inputs/normative/fixture.md"]) == 1


def test_scope_validator_accepts_delivery_control_fixture():
    assert scope.main(["--repo", str(ROOT), "--path", ".github/CODEOWNERS"]) == 0


def test_task_branch_scope_accepts_owned_evidence_and_rejects_unowned_code():
    branch = "task/OCOR-DEV-0070-container-runtime"
    assert scope.task_scope_errors(
        ROOT, branch, ["reports/evidence/G2/OCOR-DEV-0070.json"]
    ) == []
    assert scope.task_scope_errors(ROOT, branch, ["scripts/verify_external_services.py"]) == [
        "task branch changed unowned paths: scripts/verify_external_services.py"
    ]


@pytest.mark.parametrize(
    ("branch", "accepted"),
    [
        ("task/OCOR-DEV-0002-pin-toolchains", True),
        ("governed/compensating-main-protection", True),
        ("main", False),
        ("feature/uncontrolled", False),
        ("task/not-a-stable-id", False),
    ],
)
def test_change_branch_protocol_is_fail_closed(branch, accepted):
    assert scope.valid_change_branch(branch) is accepted


def test_execution_preflight_rejects_main_dirty_detached_and_stale(plan, monkeypatch):
    values = {
        ("status", "--porcelain"): "",
        ("branch", "--show-current"): "main",
        ("rev-parse", "origin/main"): "a" * 40,
        ("rev-parse", "HEAD"): "a" * 40,
        ("rev-parse", "HEAD:inputs"): plan.config["compensating_protection"]["inputs_tree_sha"],
    }

    monkeypatch.setattr(delivery, "git_output", lambda _root, *args: values[args])
    with pytest.raises(delivery.DeliveryError, match="on main"):
        delivery.execution_preflight(plan)
    values[("branch", "--show-current")] = ""
    with pytest.raises(delivery.DeliveryError, match="detached"):
        delivery.execution_preflight(plan)
    values[("branch", "--show-current")] = "governed/test-run"
    values[("status", "--porcelain")] = " M dirty"
    with pytest.raises(delivery.DeliveryError, match="dirty"):
        delivery.execution_preflight(plan)
    values[("status", "--porcelain")] = ""
    values[("rev-parse", "HEAD")] = "b" * 40
    with pytest.raises(delivery.DeliveryError, match="stale"):
        delivery.execution_preflight(plan)


def test_execution_preflight_accepts_clean_governed_branch_at_exact_main(plan, monkeypatch):
    expected = plan.config["compensating_protection"]["inputs_tree_sha"]

    def fake(_root, *args):
        return {
            ("status", "--porcelain"): "",
            ("branch", "--show-current"): "governed/test-run",
            ("rev-parse", "origin/main"): "a" * 40,
            ("rev-parse", "HEAD"): "a" * 40,
            ("rev-parse", "HEAD:inputs"): expected,
        }[args]

    monkeypatch.setattr(delivery, "git_output", fake)
    delivery.execution_preflight(plan)


def test_task_branch_is_exact_and_never_main(plan, monkeypatch):
    task = plan.tasks["OCOR-DEV-0002"]
    expected = delivery.expected_task_branch(plan, task)
    monkeypatch.setattr(delivery, "git_output", lambda *_args: expected)
    assert delivery.assert_task_branch(plan, ROOT, task) == expected
    monkeypatch.setattr(delivery, "git_output", lambda *_args: "task/OCOR-DEV-0002-wrong")
    with pytest.raises(delivery.DeliveryError, match="unrecognised"):
        delivery.assert_task_branch(plan, ROOT, task)


def test_validation_launchers_are_deterministic(monkeypatch):
    monkeypatch.setattr(delivery.sys, "executable", "/qualified/python")
    assert delivery.validation_arguments("python scripts/check.py --flag") == [
        "/qualified/python",
        "scripts/check.py",
        "--flag",
    ]
    assert delivery.validation_arguments("uv run pytest -q tests/test_one.py") == [
        "uv",
        "run",
        "--project",
        "ocor-runtime",
        "--frozen",
        "pytest",
        "-q",
        "tests/test_one.py",
    ]


def test_compensating_mode_is_explicitly_not_server_side_equivalent(plan):
    compensation = plan.config["compensating_protection"]
    assert plan.config["require_branch_protection_for_merge"] is True
    assert compensation == {
        "enabled": False,
        "status": "RESOLVED_SERVER_SIDE",
        "server_side_equivalent": False,
        "inputs_tree_sha": "60a73de8e47b38e94aeb0e2b8dedc689fab6eb35",
        "coordinator_branch_pattern": "^governed/[a-z0-9][a-z0-9._/-]*$",
    }


def test_prepare_existing_task_worktree_rejects_divergence(plan, monkeypatch, tmp_path):
    isolated = replace(plan, root=tmp_path)
    task = plan.tasks["OCOR-DEV-0002"]
    target = tmp_path / ".ocor/worktrees/OCOR-DEV-0002"
    target.mkdir(parents=True)

    def fake(_root, *args):
        if args == ("status", "--porcelain"):
            return ""
        if args == ("rev-parse", "HEAD"):
            return "a" * 40 if _root == tmp_path else "b" * 40
        raise AssertionError(args)

    class Result:
        returncode = 1

    monkeypatch.setattr(delivery, "git_output", fake)
    monkeypatch.setattr(delivery.subprocess, "run", lambda *_args, **_kwargs: Result())
    with pytest.raises(delivery.DeliveryError, match="diverged"):
        delivery.prepare_worktree(isolated, task)


def test_bounded_prompt_contains_one_task_and_prohibited_claims(plan):
    prompt = delivery.bounded_prompt(plan, plan.tasks["OCOR-DEV-0001"])
    assert "OCOR-DEV-0001" in prompt
    assert "OCOR-DEV-0002" not in prompt
    assert "Production readiness" in prompt


def test_content_addressed_evidence_includes_matching_raw_log(tmp_path):
    gate = tmp_path / "reports/evidence/G0"
    gate.mkdir(parents=True)
    raw = gate / "task.log"
    raw.write_text("qualifying\n", encoding="utf-8")
    raw_digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    record = gate / "task.json"
    record.write_text(
        json.dumps(
            {
                "task_id": "OCOR-DEV-0001",
                "commit": "a" * 40,
                "result": "PASS",
                "raw_output_sha256": raw_digest,
                "commands": [{"status": "PASS"}],
            }
        ),
        encoding="utf-8",
    )
    (gate / "MANIFEST.json").write_text(
        json.dumps(
            {
                "artifacts": [
                    {
                        "task_id": "OCOR-DEV-0001",
                        "path": record.name,
                        "sha256": hashlib.sha256(record.read_bytes()).hexdigest(),
                    },
                    {
                        "task_id": "OCOR-DEV-0001-RAW",
                        "path": raw.name,
                        "sha256": raw_digest,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    qualifying, commit = delivery.evidence_qualifies(
        tmp_path, {"id": "OCOR-DEV-0001", "delivery_gate": "G0"}
    )
    assert qualifying is True
    assert len(commit) == 40
