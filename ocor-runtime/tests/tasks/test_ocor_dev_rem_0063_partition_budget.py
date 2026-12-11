"""Partition budget for the OCOR-DEV-REM-0063 test modules.

OCOR-DEV-REM-0063-CI-PART-WALL-REFORMULATION-2 (2026-12-03), options A1 and B1.
``partition_units`` keeps every module other than the 0049 module whole, so each
REM-0063 module must weigh at most 1800 seconds. The 2700-second part limit and
the 1800-second rebalance ceiling stay unchanged.
"""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from collections import Counter
from pathlib import Path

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
    fillers = [f"tests/tasks/test_partition_pad_{index}.py::test_pad" for index in range(5)]
    for count in (4, 5):
        parts = campaign.partition([*own, *fillers], count)
        for part in parts:
            grouped: dict[str, list[str]] = {}
            for node in part:
                module = node.split("::", 1)[0]
                if "test_ocor_dev_rem_0063" not in module:
                    continue
                grouped.setdefault(module, []).append(node)
            for module, group in grouped.items():
                weight = sum(campaign.node_weight(node) for node in group)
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
        parts = campaign.partition(nodes, count)
        union = [node for part in parts for node in part]
        assert sorted(union) == sorted(nodes)
        observed[count] = max(sum(campaign.node_weight(node) for node in part) for part in parts)
    assert observed[4] > _CEILING_SECONDS
    assert observed[6] <= _CEILING_SECONDS


def test_costly_closure_product_is_distributed_across_parts() -> None:
    campaign = _campaign()
    nodes = campaign.collect_nodeids(_RUNTIME, ["tests/"])
    parts = campaign.partition(nodes, 7)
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
        parts = campaign.partition(nodes, count)
        assert sorted(node for part in parts for node in part) == sorted(nodes)
        for index, part in enumerate(parts, 1):
            loads = Counter(node.split("::", 1)[0] for node in part)
            costly = {module: loads[module] for module in groups if loads[module]}
            assert len(costly) <= 1 and sum(costly.values()) <= 1152, (count, index, costly)
    assert set(matrix_sizes.values()) == {11}, matrix_sizes
