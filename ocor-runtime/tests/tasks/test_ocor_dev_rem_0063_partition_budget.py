"""Partition budget for the OCOR-DEV-REM-0063 test modules.

OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2 (2026-12-03), options A1 and B1.
``partition_units`` keeps every module other than the 0049 module whole, so historically each
REM-0063 module must weigh at most 1800 seconds. The 2700-second part limit and
the 1800-second rebalance ceiling stay unchanged.
The CI-only function units introduced by REM-0073 are checked separately.
"""

from __future__ import annotations

import hashlib
import heapq
import importlib.util
import sys
from collections import Counter
from pathlib import Path

import pytest

_REPOSITORY = Path(__file__).resolve().parents[3]
_RUNTIME = _REPOSITORY / "ocor-runtime"
_TASKS = Path(__file__).resolve().parent
_ORIGINAL_CASE_DIGEST = "54f28ff585680b66bfd9a8251944e360201a13d2bb48c21ef8b27f22dbdaf56c"
_ORIGINAL_NODE_COUNT = 53597
_SPLIT_FUNCTION = "test_cycle10_two_level_resource_product"
_CEILING_SECONDS = 1800.0


def _campaign():
    scripts = _REPOSITORY / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    path = scripts / "run_qualifying_campaign.py"
    spec = importlib.util.spec_from_file_location("rem0063_campaign_budget", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _modules() -> list[str]:
    names = sorted(
        path.name
        for path in _TASKS.glob("test_ocor_dev_rem_0063*.py")
        if path.name != Path(__file__).name
    )
    return [f"tests/tasks/{name}" for name in names]


def _normalise(function: str) -> str:
    name, bracket, params = function.partition("[")
    for suffix in ("_input_schema", "_output_schema"):
        if name == f"{_SPLIT_FUNCTION}{suffix}":
            name = _SPLIT_FUNCTION
            break
    return f"{name}{bracket}{params}"


def test_rem0063_modules_stay_within_the_part_rebalance_ceiling() -> None:
    """Shard counts 4 and 5 keep every REM-0063 module at or under 1800 seconds."""

    campaign = _campaign()
    assert campaign.PART_LIMIT_SECONDS == 2700
    assert campaign.PART_REBALANCE_SECONDS == 1800
    assert campaign.DEFAULT_TEST_WEIGHT == 0.1
    assert campaign.INDEPENDENT_MODULES == frozenset({"tests/tasks/test_ocor_dev_0049.py"})
    nodes = campaign.collect_nodeids(_RUNTIME, _modules())
    own = [node for node in nodes if node.startswith("tests/tasks/test_ocor_dev_rem_0063")]
    assert len(own) == _ORIGINAL_NODE_COUNT
    keys = sorted(_normalise(node.split("::", 1)[1]) for node in own)
    digest = hashlib.sha256("\n".join(keys).encode()).hexdigest()
    assert digest == _ORIGINAL_CASE_DIGEST
    profile = campaign.load_weights()
    units = campaign.ci_units(own)
    assert sorted(node for unit in units for node in unit) == sorted(own)
    for unit in units:
        assert sum(campaign.node_weight(node, profile) for node in unit) <= _CEILING_SECONDS
    fillers = [f"tests/tasks/test_partition_pad_{index}.py::test_pad" for index in range(5)]
    for count in (4, 5):
        parts = _historical_partition(campaign, [*own, *fillers], count)
        for part in parts:
            grouped: dict[str, list[str]] = {}
            for node in part:
                module = node.split("::", 1)[0]
                if "test_ocor_dev_rem_0063" not in module:
                    continue
                grouped.setdefault(module, []).append(node)
            for module, group in grouped.items():
                weight = sum(_historical_weight(campaign, node) for node in group)
                assert weight <= _CEILING_SECONDS, {
                    "shard_count": count,
                    "module": module,
                    "nodes": len(group),
                    "selected_weight_seconds": weight,
                }


def test_full_suite_rebalances_at_six_parts() -> None:
    """Four parts still exceed 1800 seconds. Six parts do not. Ceilings stay put."""

    campaign = _campaign()
    nodes = campaign.collect_nodeids(_RUNTIME, ["tests/"])
    observed: dict[int, float] = {}
    for count in (4, 6):
        parts = _historical_partition(campaign, nodes, count)
        union = [node for part in parts for node in part]
        assert sorted(union) == sorted(nodes)
        observed[count] = max(sum(_historical_weight(campaign, node) for node in part) for part in parts)
    assert observed[4] > _CEILING_SECONDS
    assert observed[6] <= _CEILING_SECONDS
    with pytest.raises(campaign.CampaignError, match="2430.*minimum_parts="):
        campaign.check_partition_budget(nodes, 6)
    result = campaign.check_partition_budget(nodes, 11)
    assert max(result["predicted_seconds"]) * 1.4 <= 2430
    assert result["parts"][0] == [campaign.HELM_NODE]
    positions = {node: i for i, node in enumerate(nodes)}
    assert sorted(n for part in result["parts"] for n in part) == sorted(nodes)
    for part in result["parts"]:
        assert part == sorted(part, key=positions.__getitem__)


def test_costly_closure_product_is_distributed_across_parts() -> None:
    campaign = _campaign()
    nodes = campaign.collect_nodeids(_RUNTIME, ["tests/"])
    parts = _historical_partition(campaign, nodes, 7)
    assert sorted(node for part in parts for node in part) == sorted(nodes)

    closure_product = "::test_cycle10_generated_two_level_exact_closure["
    closure_loads = [
        sum(closure_product in node for node in part)
        for part in parts
    ]
    assert max(closure_loads) <= 2304, closure_loads
    groups = Counter(node.split("::", 1)[0] for node in nodes if closure_product in node)
    assert groups == {
        f"tests/tasks/test_ocor_dev_rem_0063_part_{number}.py": 1152
        for number in (4, 5, 7, 8)
    }

    standalone_module = "tests/tasks/test_ocor_dev_rem_0063_part_6.py::"
    resource_product = "::test_cycle10_two_level_resource_product_output_schema["
    module_nodes = [node for node in nodes if node.startswith(standalone_module)]
    assert len(module_nodes) == 9216
    assert all(resource_product in node for node in module_nodes)
    assert sum(resource_product in node for node in nodes) == len(module_nodes)

    _assert_costly_groups_are_isolated_in_ci(campaign, nodes, groups)
    measured = campaign.check_partition_budget(nodes, 11)["parts"]
    for part in measured:
        costly = [node for node in part if closure_product in node]
        assert len(costly) <= 1152
        assert len({node.split("::", 1)[0] for node in costly}) <= 1
    owners: dict[str, int] = {}
    for index, part in enumerate(measured):
        for node in part:
            module = node.split("::", 1)[0]
            if module == "tests/tasks/test_ocor_dev_0049.py":
                continue
            key = node.split("[", 1)[0] if module in {
                "tests/tasks/test_ocor_dev_rem_0063.py",
                "tests/tasks/test_ocor_dev_rem_0063_part_2.py",
            } else module
            assert owners.setdefault(key, index) == index


def _assert_costly_groups_are_isolated_in_ci(campaign, nodes, groups) -> None:
    """Apply each CI matrix to the full collection without adding a case ID."""

    import yaml

    workflow_jobs = {
        "ocor-rccad.yml": ("rccad-methodology-part",),
        "ocor-delivery-activation.yml": ("delivery-activation-part",),
        "ocor-validation-closure.yml": (
            "validation-closure-part", "conditional-infrastructure-0049-part",
        ),
    }
    matrix_sizes = {}
    for workflow, job_names in workflow_jobs.items():
        jobs = yaml.safe_load((_REPOSITORY / ".github/workflows" / workflow).read_text())["jobs"]
        for name in job_names:
            matrix = jobs[name]["strategy"]["matrix"]["part"]
            assert matrix == list(range(1, len(matrix) + 1)), name
            matrix_sizes[name] = len(matrix)

    for count in set(matrix_sizes.values()):
        parts = _historical_partition(campaign, nodes, count)
        assert sorted(node for part in parts for node in part) == sorted(nodes)
        for index, part in enumerate(parts, 1):
            loads = Counter(node.split("::", 1)[0] for node in part)
            costly = {module: loads[module] for module in groups if loads[module]}
            assert len(costly) <= 1 and sum(costly.values()) <= 1152, (count, index, costly)
    assert set(matrix_sizes.values()) == {11}, matrix_sizes


# Frozen REM-0063 control from c8a75a2a. No Git lookup or measured profile.
_HISTORICAL_WEIGHTS = {
    "tests.mission_thread.test_first_governed_slice::test_a_real_kafka_broker_restart_during_the_event_step_is_detected_and_recovers": 22,
    "tests.mission_thread.test_first_governed_slice::test_causal_receipt_reproduces_identically_with_the_same_pinned_inputs": 11,
    "tests.mission_thread.test_first_governed_slice::test_mission_thread_produces_correlated_receipts_across_all_governed_components": 11,
    "tests.tasks.test_ocor_dev_0019::test_campaign_uses_real_healthy_kafka": 21,
    "tests.tasks.test_ocor_dev_0021::test_paused_opa_is_denied_within_the_bounded_timeout_with_audit_evidence": 3,
    "tests.tasks.test_ocor_dev_0021::test_paused_openbao_is_denied_within_the_bounded_timeout_with_audit_evidence": 3,
    "tests.tasks.test_ocor_dev_0025::test_saga_reports_deletion_incomplete_when_typedb_is_paused_then_recovers": 22,
    "tests.tasks.test_ocor_dev_0040::test_a_registered_schema_event_publishes_and_is_consumed_preserving_all_fields": 10,
    "tests.tasks.test_ocor_dev_0040::test_a_replayed_idempotency_key_is_a_safe_no_op_not_a_duplicate_publish": 10,
    "tests.tasks.test_ocor_dev_0040::test_an_out_of_order_aggregate_effect_is_quarantined_and_never_published": 10,
    "tests.tasks.test_ocor_dev_0040::test_an_unknown_schema_is_quarantined_and_never_published": 7,
    "tests.tasks.test_ocor_dev_0040::test_missing_governed_context_is_quarantined_before_publication": 7,
    "tests.tasks.test_ocor_dev_0040::test_partition_order_is_preserved_for_a_single_aggregate": 14,
    "tests.tasks.test_ocor_dev_0041::test_a_failed_publish_is_recorded_as_an_immutable_permanent_dead_letter": 6,
    "tests.tasks.test_ocor_dev_0041::test_a_poisoned_event_cannot_be_replayed_without_explicit_operator_release": 6,
    "tests.tasks.test_ocor_dev_0041::test_a_valid_event_publishes_through_backpressure_and_is_delivered": 10,
    "tests.tasks.test_ocor_dev_0041::test_a_valid_replay_preserves_the_original_event_id_and_never_double_publishes": 9,
    "tests.tasks.test_ocor_dev_0041::test_backpressure_refuses_admission_once_a_tenant_is_at_its_bounded_quota": 7,
    "tests.tasks.test_ocor_dev_0041::test_operator_release_still_cannot_replay_past_an_incompatible_schema": 7,
    "tests.tasks.test_ocor_dev_0041::test_repeated_failures_of_the_same_event_are_classified_poison": 7,
    "tests.tasks.test_ocor_dev_0041::test_replay_of_lost_marking_is_blocked_exactly_like_a_fresh_publish": 7,
    "tests.tasks.test_ocor_dev_0048::test_client_rejects_peer_with_different_spiffe_id": 6,
    "tests.tasks.test_ocor_dev_0048::test_installed_bundle_expiry_fails_closed_at_decision_time": 3,
    "tests.tasks.test_ocor_dev_0048::test_paused_opa_fails_closed_within_bounded_timeout": 3,
    "tests.tasks.test_ocor_dev_0048::test_repair4_bundle_expiry_during_real_install": 3,
    "tests.tasks.test_ocor_dev_0048::test_repair4_decision_capped_at_canonical_authority": 4,
    "tests.tasks.test_ocor_dev_0048::test_repair4_expiry_during_real_secret_read": 3,
    "tests.tasks.test_ocor_dev_0048::test_repair4_openbao_scheduled_deletion_bounds_lease": 4,
    "tests.tasks.test_ocor_dev_0048::test_repair4_openbao_token_bounds_lease": 5,
    "tests.tasks.test_ocor_dev_0048::test_repair4_queued_delegation_expires": 3,
    "tests.tasks.test_ocor_dev_0048::test_repair4_svid_bounds_identity_and_secret": 19,
    "tests.tasks.test_ocor_dev_0048::test_repair4_svid_bounds_policy_and_rejects_expired_context": 14,
    "tests.tasks.test_ocor_dev_0048::test_repair4_token_expiry_during_real_authentication": 3,
    "tests.tasks.test_ocor_dev_0048::test_repair5_grant_cannot_be_transferred_to_another_workload": 7,
    "tests.tasks.test_ocor_dev_0049::test_backup_seals_an_encrypted_signed_immutable_recovery_point": 11,
    "tests.tasks.test_ocor_dev_0049::test_capture_fails_explicitly_when_the_database_is_unreachable": 13,
    "tests.tasks.test_ocor_dev_0049::test_concurrent_seals_each_download_their_own_index_snapshot": 4,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_coherent_receipt_is_accepted": 11,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_incoherent_receipt_blocks_readiness_reopen_and_admission": 10,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_receipt_incoherent_with_its_checkpoint_is_refused": 10,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_receipt_time_branches": 10,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_receipt_unbound_from_its_recovery_point_is_refused": 10,
    "tests.tasks.test_ocor_dev_0049::test_custodian_signed_receipt_with_coherent_details_is_accepted": 10,
    "tests.tasks.test_ocor_dev_0049::test_dependency_fault_blocks_readiness_and_degrades_posture": 13,
    "tests.tasks.test_ocor_dev_0049::test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness": 1200,
    "tests.tasks.test_ocor_dev_0049::test_inconsistent_deletion_journal_blocks_materialisation_and_readiness": 29,
    "tests.tasks.test_ocor_dev_0049::test_isolated_restore_replays_tombstones_and_passes_the_recovery_gate": 11,
    "tests.tasks.test_ocor_dev_0049::test_mutative_path_reopens_only_by_a_human_bound_to_the_passed_receipt": 6,
    "tests.tasks.test_ocor_dev_0049::test_new_release_is_ready_only_after_its_own_backup_and_tested_restore": 40,
    "tests.tasks.test_ocor_dev_0049::test_open_public_egress_blocks_readiness": 3,
    "tests.tasks.test_ocor_dev_0049::test_ops_process_serves_health_and_blocks_readiness_until_restore_is_tested": 24,
    "tests.tasks.test_ocor_dev_0049::test_policy_digest_in_logs_and_traces_covers_the_complete_opa_inventory": 14,
    "tests.tasks.test_ocor_dev_0049::test_quota_exceeded_backpressures_without_semantic_downgrade": 16,
    "tests.tasks.test_ocor_dev_0049::test_readiness_turns_ready_only_with_a_signed_passed_restore_receipt": 5,
    "tests.tasks.test_ocor_dev_0049::test_receipt_memory_branch_must_match_its_recovery_point": 10,
    "tests.tasks.test_ocor_dev_0049::test_release_drift_blocks_readiness_and_mutative_commands": 30,
    "tests.tasks.test_ocor_dev_0049::test_restart_under_another_release_profile_or_pins_blocks_readiness_reopen_and_admission": 4,
    "tests.tasks.test_ocor_dev_0049::test_restart_under_the_tested_release_is_ready_and_reopenable": 4,
    "tests.tasks.test_ocor_dev_0049::test_restore_replay_is_deterministic": 15,
    "tests.tasks.test_ocor_dev_0049::test_restore_scope_mismatch_blocks_materialisation": 33,
    "tests.tasks.test_ocor_dev_0049::test_scanner_failure_denies_every_admission_until_the_scan_recovers": 10,
    "tests.tasks.test_ocor_dev_0049::test_seal_and_restore_tied_epoch_tombstones_are_locale_independent": 248,
    "tests.tasks.test_ocor_dev_0049::test_tampered_recovery_point_is_rejected_before_restore": 7,
    "tests.tasks.test_ocor_dev_0049::test_tampered_restore_receipt_blocks_readiness": 5,
}


def _historical_weight(campaign, node: str) -> float:
    classname, name = campaign.junit_identity(node)
    return _HISTORICAL_WEIGHTS.get(f"{classname}::{name.split('[', 1)[0]}", 0.1)


def _historical_partition(campaign, nodes: list[str], count: int) -> list[list[str]]:
    reserved = campaign.HELM_NODE in nodes
    units = campaign.partition_units([node for node in nodes if node != campaign.HELM_NODE])
    assigned: list[list[str]] = [[] for _ in range(count)]
    if reserved:
        assigned[0].append(campaign.HELM_NODE)
    loads = [(0.0, index) for index in range(int(reserved), count)]
    weighted = [(sum(_historical_weight(campaign, n) for n in unit), unit) for unit in units]
    for weight, unit in sorted(weighted, key=lambda pair: (-pair[0], pair[1][0])):
        load, index = heapq.heappop(loads)
        assigned[index].extend(unit)
        heapq.heappush(loads, (load + weight, index))
    order = {node: position for position, node in enumerate(nodes)}
    parts = [sorted(part, key=order.__getitem__) for part in assigned]
    assert all(parts)
    return parts
