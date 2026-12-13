"""Standalone partition unit for the 9,216 delivered MCP resource cases."""

from __future__ import annotations

from rem0063_helpers import (
    _cycle10_delivered,
    _cycle10_layer_products_output_schema,
    _cycle10_layers,
    _cycle10_profile_expectation,
    _cycle10_standalone_oracle,
    _cycle13_expect_historical_cycle,
    _cycle13_historical_cycle,
    pytest,
)


@pytest.mark.parametrize(
    "field,root,outer_id,inner_id,position,reference",
    _cycle10_layer_products_output_schema(),
)
def test_cycle10_two_level_resource_product_output_schema(field: str, root: str, outer_id: str, inner_id: str, position: str, reference: str) -> None:
    """Cross both ID dimensions, including ancestor/no-op and repeated URIs."""
    schema = _cycle10_layers(field, root, outer_id, inner_id, position, reference)
    accepted, trace = _cycle10_standalone_oracle(schema, field)
    if accepted and reference == "empty" and position == "allOf" and _cycle13_historical_cycle(schema, field):
        _cycle13_expect_historical_cycle(_cycle10_delivered(schema, field), field)
        accepted = False
    try:
        _cycle10_profile_expectation(schema, field, accepted)
    except (AssertionError, ValueError) as exc:
        raise AssertionError(("two-level library outcome", trace)) from exc
