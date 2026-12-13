"""OCOR-DEV-REM-0063 tests moved whole from the original module.

Each module stays at or under the 1800-second partition weight.
"""

from __future__ import annotations

from rem0063_helpers import (
    copy,
    importlib,
    re,
    pytest,
    C1Error,
    DiagnosticCode,
    _validate,
    _CYCLE10_FIELDS,
    _CYCLE10_STATUS,
    _CYCLE10_TYPE_NAME,
    _cycle10_base,
    _cycle10_schema,
    _cycle10_standalone_oracle,
    _cycle10_delivered,
    _cycle10_products,
    _cycle10_generated,
    _cycle10_cross,
    _cycle10_layers,
    _cycle10_profile_expectation,
    _cycle10_repeated_resource_boundary,
    _CYCLE10_EDGE_ROOTS,
    _CYCLE10_EDGE_IDS,
    _CYCLE10_EDGE_POSITIONS,
    _cycle10_edge_place,
    _cycle10_edge_schema,
    _cycle11_deliver,
    _CYCLE12_INDEXES,
    _CYCLE12_LOOSE,
    _CYCLE12_ORDERS,
    _CYCLE12_RULE4,
    _cycle12_planted_key,
    _cycle12_index_schema,
    _cycle12_library_target,
    _cycle13_restored,
    _cycle13_assert_delivery,
    _CYCLE13_EVALUATION_POSITIONS,
    _cycle13_evaluator_carrier,
    _cycle13_evaluator_oracle,
    _cycle13_historical_cycle,
    _cycle13_expect_historical_cycle,
    _cycle10_layer_products_input_schema,
)

@pytest.mark.parametrize(
    "field,root,outer_id,inner_id,position,reference",
    _cycle10_layer_products_input_schema(),
)
def test_cycle10_two_level_resource_product_input_schema(field: str, root: str, outer_id: str, inner_id: str, position: str, reference: str) -> None:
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

@pytest.mark.parametrize("field,root,identifier,position,ref,sibling", _cycle10_products())
def test_cycle10_delivered_cartesian_standalone_oracle(field: str, root: str, identifier: str, position: str, ref: str, sibling: bool) -> None:
    """Cycle-10 contract: original standalone library result controls admission."""
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema, _ = _cycle10_schema(field, root, identifier, position, ref, sibling)
    oracle_accepts, trace = _cycle10_standalone_oracle(schema, field)
    # The governed profile's preexisting fragment-only rule is stricter than
    # JSON Schema URI resolution (module docstring; decision cycle 7 point 2).
    expected = oracle_accepts and ref != "resource-uri"
    if expected and ref == "empty" and position == "allOf" and _cycle13_historical_cycle(schema, field):
        _cycle13_expect_historical_cycle(_cycle10_delivered(schema, field), field)
        expected = False
    try:
        _validate(_cycle10_delivered(schema, field))
    except McpProfileError as exc:
        assert str(exc).startswith("MCP ") and any(
            text in str(exc) for text in ("resolve", "schema", "fragment", "anchor", "URI", "bounds")
        ), "profile refusal must retain its typed diagnostic reason"
        actual = False
    else:
        actual = True
    assert actual == expected, ("standalone oracle disagreement", field, root, identifier, position, ref, sibling, trace)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("root", ["", "relative/root", "https://evaluation.invalid/root"])
@pytest.mark.parametrize("origin,reference", [
    ("delivery", "#/$defs/x"), ("delivery", "#hit"), ("delivery", "#/%24defs/x"),
    ("restored", "#/$defs/x"),
])
@pytest.mark.parametrize("placement", ["none", "child", "both"])
@pytest.mark.parametrize("mode,position,parent_reaches,witness", _CYCLE13_EVALUATION_POSITIONS)
def test_cycle13_evaluator_contexts(field, root, origin, reference, placement, mode, position,
                                    parent_reaches, witness):
    subject = {"$id": "https://evaluation.invalid/subject", "$ref": reference}
    target = {"$anchor": "hit"}
    if placement != "none":
        subject["$defs"] = {"x": target.copy()}
    holder, instance = _cycle13_evaluator_carrier(mode, position, subject)
    schema = {"type": "object", "properties": {"payload": holder}}
    if root:
        schema["$id"] = root
    if placement == "both":
        schema["$defs"] = {"x": target.copy()}
        # This second, optional reference also keeps the root definition live
        # through the IR generator's symbol closure.
        schema["properties"]["retain"] = {"$ref": "#/$defs/x"}
    missing, lookup_failed = _cycle13_evaluator_oracle(field, schema, subject, parent_reaches, instance)
    assert ("structural" in missing) == (placement == "none")
    # Crawling a relative root ID can register its anchor under a different
    # URI. Keep the actual resolver result for this independently measured case.
    relative_anchor = root == "relative/root" and reference == "#hit"
    assert ("parent" in missing) == (parent_reaches and (placement != "both" or relative_anchor))
    if placement != "none":
        assert lookup_failed == (witness and "parent" in missing)

    if origin == "delivery":
        _cycle13_assert_delivery(schema, field, bool(missing))
        return
    # The IR stores symbols. Only the generated standalone field has pointers.
    expected_holder = copy.deepcopy(holder)
    subject["$ref"] = "x"
    if placement == "both":
        schema["properties"]["retain"]["$ref"] = "x"
    if missing:
        with pytest.raises(C1Error) as caught:
            _cycle13_restored(field, schema)
        diagnostic, = caught.value.diagnostics
        assert diagnostic.code == DiagnosticCode.UNRESOLVED_REFERENCE
        if placement == "none":
            assert diagnostic.message == "unresolved MCP definition x"
        else:
            assert diagnostic.message == "MCP $ref does not resolve in the descriptor"
        return
    descriptor = _cycle13_restored(field, schema)
    emitted, = [tool[field] for tool in descriptor["tools"] if "payload" in tool[field].get("properties", {})]
    assert emitted["properties"]["payload"] == expected_holder
    _validate(descriptor)

@pytest.mark.parametrize("field,root_id,outer,identifier,position", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_EDGE_ROOTS, ("same-resource", "new-absolute"),
    _CYCLE10_EDGE_IDS, _CYCLE10_EDGE_POSITIONS,
))
def test_cycle10_generated_relative_root_behaviour_classes(
    field: str, root_id: str, outer: str, identifier: str, position: str,
) -> None:
    """Both public origins cover the same relative-root and nested-ID classes."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    schema, inner = _cycle10_edge_schema(root_id, outer, identifier)
    # The two root definitions here are test scaffolding, with no incoming OaC
    # reference; only the inner path is live in the generated source schema.
    schema["properties"] = {"outer": schema.pop("$defs")["holder"]}
    inner = schema["properties"]["outer"].pop("$defs")["inner"]
    schema["properties"]["outer"]["properties"] = {"inner": inner}
    local = _cycle10_edge_place(inner, position, {"$ref": _CYCLE10_STATUS})
    if _cycle10_repeated_resource_boundary(schema, field):
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, schema)
        assert caught.value.diagnostics[0].code == DiagnosticCode.DUPLICATE_RESOURCE
        return
    expected = copy.deepcopy(schema)
    expected_inner = expected["properties"]["outer"]["properties"]["inner"]
    _cycle10_edge_place(expected_inner, position, {"$ref": "#/$defs/" + _CYCLE10_TYPE_NAME})
    pointer = "#/properties/outer/properties/inner/" + local
    if position == "$defs":
        expected_inner.pop("$defs")
        probes: tuple[str, ...] = ()
    else:
        base = _cycle10_base(expected, field)
        resolver = Registry().with_resource(base, DRAFT202012.create_resource(expected)).resolver(base)
        try:
            owner = resolver.lookup(pointer).resolver.lookup("#").contents
        except Unresolvable:
            with pytest.raises(C1Error) as caught:
                _cycle10_generated(field, schema)
            assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE
            return
        assert isinstance(owner, dict)
        owner.setdefault("$defs", {})[_CYCLE10_TYPE_NAME] = {
            "title": _CYCLE10_STATUS, "type": "string", "enum": ["ACTIVE", "LAID_UP"],
        }
        probes = (pointer,)
    accepted, trace = _cycle10_standalone_oracle(expected, field, probes=probes)
    if not accepted:
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, schema)
        assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE, trace
        return
    descriptor, body, _ = _cycle10_generated(field, schema)
    assert body == expected
    _validate(descriptor)
    for index, tool in enumerate(descriptor["tools"]):
        for emitted_field in _CYCLE10_FIELDS:
            okay, actual_trace = _cycle10_standalone_oracle(tool[emitted_field], emitted_field, index=index)
            assert okay, actual_trace
    if position != "$defs":
        base = _cycle10_base(body, field)
        resolver = Registry().with_resource(base, DRAFT202012.create_resource(body)).resolver(base)
        selected = resolver.lookup(pointer)
        validator = Draft202012Validator(selected.contents, _resolver=selected.resolver)
        assert validator.is_valid("ACTIVE")
        assert not validator.is_valid("WRONG")

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("order", _CYCLE12_ORDERS)
@pytest.mark.parametrize("loose", _CYCLE12_LOOSE)
@pytest.mark.parametrize("index", _CYCLE12_INDEXES)
def test_cycle12_vf001_noncanonical_index_is_refused_beside_a_loose_segment(
    field: str,
    order: str,
    loose: str,
    index: str,
) -> None:
    """VF-001: rule 4 refuses the index even when another segment bails the strict decoder.

    ``referencing`` 0.37.0 resolves the pointer. The profile must still refuse
    it as a non-canonical array index. On 5defee743612 the early return in
    ``_reject_noncanonical_array_index`` accepts the pointer.
    """
    schema = _cycle12_index_schema(index, loose, order)
    target = _cycle12_library_target(schema, field)
    assert isinstance(target, dict)
    if order == "index-first":
        assert target == {"type": "integer"}
    else:
        assert target.get("type") == "object"
        assert _cycle12_planted_key(loose) in target["$defs"]
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError, match=re.escape(_CYCLE12_RULE4)):
        _validate(_cycle11_deliver(schema, field))

