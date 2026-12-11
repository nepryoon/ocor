"""OCOR-DEV-REM-0063: MCP profile for protocol revision 2026-07-28.

FABLE52-POST-POC-PROGRAMME (2026-11-11) point 1. The decision names FR-047
(Requirement Register v1.1 line 143), FR-169 (line 417) and NFR-022 (line 153).
This module does not claim those requirements verified. ADD v1.3 line 382: an MCP
call carries ``governed_context_ref`` of transport origin, the input schema cannot
overwrite it, and a call without it is ``CAPABILITY_DENIED``. The Tool Contract
schema of ADD v1.3 section 3.5 is unchanged.

Required backend: none. The official Tool schema is a pinned test fixture.
"""

from __future__ import annotations

from rem0063_helpers import (
    Any,
    pytest,
    _CYCLE10_FIELDS,
    _CYCLE10_POSITIONS,
    _cycle10_place,
    _cycle10_standalone_oracle,
    _cycle10_delivered,
    _cycle10_cross,
    _cycle10_profile_expectation,
    _CYCLE10_EDGE_ROOTS,
    _CYCLE10_EDGE_IDS,
    _CYCLE10_EDGE_POSITIONS,
    _CYCLE10_EDGE_REFS,
    _cycle10_edge_place,
    _cycle10_edge_schema,
    _CYCLE13_POSITIONS,
    _CYCLE13_ROOT_URI,
    _cycle13_context_oracle,
    _cycle13_context_schema,
    _cycle13_assert_delivery,
    _cycle13_historical_cycle,
    _cycle13_expect_historical_cycle,
)

@pytest.mark.parametrize("field,root_id,outer,identifier,position,reference", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_EDGE_ROOTS, ("same-resource", "new-absolute"),
    _CYCLE10_EDGE_IDS, _CYCLE10_EDGE_POSITIONS, _CYCLE10_EDGE_REFS,
))
def test_cycle10_relative_root_behaviour_classes(
    field: str, root_id: str, outer: str, identifier: str, position: str, reference: str,
) -> None:
    """P1: literal root repetition, stable/dot/directory roots and two levels.

    Targets and outcomes come only from the pinned libraries on the original
    resource. Single-schema keywords supplement map/list and data positions.
    """
    schema, inner = _cycle10_edge_schema(root_id, outer, identifier)
    inner["$defs"] = {"child": {"$anchor": "child", "type": "object"}}
    pointer = "#/$defs/holder/$defs/inner/" + _cycle10_edge_place(inner, position, {"$ref": reference})
    schema["properties"] = {"entry": {"$ref": pointer}}
    accepted, trace = _cycle10_standalone_oracle(schema, field)
    if accepted and reference == "#" and position in {"allOf", "not"} and _cycle13_historical_cycle(schema, field):
        _cycle13_expect_historical_cycle(_cycle10_delivered(schema, field), field)
        accepted = False
    try:
        _cycle10_profile_expectation(schema, field, accepted)
    except (AssertionError, ValueError) as exc:
        raise AssertionError(("root behaviour class", root_id, outer, identifier, position, reference, trace)) from exc

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("position", _CYCLE13_POSITIONS)
@pytest.mark.parametrize("anchor_entry", ["none", "$anchor/property", "$anchor/definition",
                                          "$dynamicAnchor/property", "$dynamicAnchor/definition"])
@pytest.mark.parametrize("spelling", [_CYCLE13_ROOT_URI, _CYCLE13_ROOT_URI + "#", "tool.json"])
@pytest.mark.parametrize("location", ["allOf", "anyOf", "not", "$defs"])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("root_target", [False, True])
def test_cycle13_context_root_and_incoming(field: str, position: str, anchor_entry: str, spelling: str,
                                          location: str, reverse: bool, root_target: bool) -> None:
    schema, probes = _cycle13_context_schema(position, anchor_entry, spelling, location, reverse, root_target)
    witness, misses = _cycle13_context_oracle(schema, field, probes)
    assert bool(misses) == (not root_target), misses
    if misses:
        assert any(origin == "root" and path[-1] == position and ref == "#/$defs/x"
                   for origin, path, _, ref in misses), misses
    # contentSchema is indexed by the draft but does not evaluate its content.
    assert witness == (not root_target and position != "contentSchema")
    _cycle13_assert_delivery(schema, field, witness or bool(misses))

@pytest.mark.parametrize("field,position,key,form", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_POSITIONS, ("a/b", "a~b", "café", "2"),
    ("valid", "missing", "malformed-escape"),
))
def test_cycle10_pointer_token_product(field: str, position: str, key: str, form: str) -> None:
    """Token escaping, non-ASCII percent segments and nonzero array indices."""
    from urllib.parse import quote

    token = quote(key.replace("~", "~0").replace("/", "~1"), safe="~")
    if form == "missing":
        token += "-absent"
    elif form == "malformed-escape":
        token = "bad~2"
    schema: dict[str, Any] = {"type": "object", "$defs": {key: {"type": "object"}}}
    if form == "malformed-escape" and key != "2":
        # A decoy target exists: the negative must be for token syntax,
        # not a failure to find an unrelated absent key.
        schema["$defs"]["bad~2"] = {"type": "object"}
    if key == "2":
        schema["x-cycle10-array"] = [0, 1, {"type": "object"}]
        reference = "#/x-cycle10-array/" + ("2" if form == "valid" else "3" if form == "missing" else "02")
    else:
        reference = "#/$defs/" + token
    pointer = "#/" + _cycle10_place(schema, position, {"$ref": reference})
    schema.setdefault("properties", {})["entry"] = {"$ref": pointer}
    accepted, _ = _cycle10_standalone_oracle(schema, field)
    # Leading-zero array indices are explicitly stricter than referencing.
    # Any other malformed escape follows the library outcome for the planted key.
    if form == "malformed-escape" and key == "2":
        expected = False
        reason: str | None = r"(valid JSON Pointer|array index)"
    elif form == "malformed-escape":
        expected = accepted
        reason = None if accepted else r"(valid JSON Pointer|array index)"
    else:
        expected = accepted and form == "valid"
        reason = None
    _cycle10_profile_expectation(schema, field, expected, reason=reason)

