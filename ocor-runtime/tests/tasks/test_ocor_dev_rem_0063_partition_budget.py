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
