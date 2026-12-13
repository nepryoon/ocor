"""Generated MCP exact-closure cases for outputSchema, product index parity 1."""

from __future__ import annotations

from rem0063_helpers import (
    Any,
    C1Error,
    DiagnosticCode,
    _CYCLE10_FIELDS,
    _CYCLE10_ROOT_URI,
    _CYCLE10_STATUS,
    _CYCLE10_TYPE_NAME,
    _cycle10_base,
    _cycle10_generated,
    _cycle10_generated_layer_products,
    _cycle10_identifier,
    _cycle10_place,
    _cycle10_repeated_resource_boundary,
    _cycle10_standalone_oracle,
    _fleet,
    _validate,
    copy,
    pytest,
)


@pytest.mark.parametrize(
    "field,root,outer_id,inner_id,position,reach",
    [
        case
        for index, case in enumerate(_cycle10_generated_layer_products())
        if case[0] == "outputSchema" and index % 2 == 1
    ],
)
def test_cycle10_generated_two_level_exact_closure(field: str, root: str, outer_id: str, inner_id: str, position: str, reach: str) -> None:
    """Public producer/consumer agreement, exact closure and instance twins.

    The expected type definitions are a literal encoding of this test's OaC
    enum and one-property struct. Only referencing selects the resource owner.
    The original emitted schema, never a normalised copy, is used by both
    independent libraries and the profile.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    enum_definition = {"title": _CYCLE10_STATUS, "type": "string", "enum": ["ACTIVE", "LAID_UP"]}
    wrapper_id = "urn:ocor:type:cycle10-wrapper"
    wrapper_name = "urn.ocor.type.cycle10-wrapper"
    property_id = "urn:ocor:property:cycle10-status"
    wrapper_definition = {
        "title": wrapper_id, "type": "object", "additionalProperties": False,
        "properties": {property_id: {"$ref": "#/$defs/" + _CYCLE10_TYPE_NAME}},
        "required": [property_id],
    }
    documents = copy.deepcopy(_fleet().oac_documents())
    documents["module.yaml"]["definitions"].append({
        "construct": "TypeDefinition", "type_id": wrapper_id, "kind": "STRUCT", "version": "1.0.0",
        "properties": [{"property_id": property_id, "value_type_ref": "enum:" + _CYCLE10_STATUS,
                        "cardinality": "ONE", "nullable": False, "constraint_refs": []}],
        "keys": [], "interfaces": [], "security_profile_ref": "urn:ocor:security-profile:restricted",
    })
    schema: dict[str, Any] = {"type": "object"}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI if root == "absolute" else "relative/root.json"
    outer: dict[str, Any] = {"type": "object"}
    inner: dict[str, Any] = {"type": "object"}
    for node, kind in ((outer, outer_id), (inner, inner_id)):
        declared = _cycle10_identifier(kind, root, field)
        if declared is not None:
            node["$id"] = declared
    symbol = _CYCLE10_STATUS if reach == "direct" else wrapper_id
    local_path = _cycle10_place(inner, position, {"$ref": symbol})
    outer["properties"] = {"inner": inner}
    schema["properties"] = {"outer": outer}
    if _cycle10_repeated_resource_boundary(schema, field):
        with pytest.raises(C1Error, match="repeats a resource URI") as caught:
            _cycle10_generated(field, schema, documents=documents)
        assert caught.value.diagnostics[0].code == DiagnosticCode.DUPLICATE_RESOURCE
        return
    expected = copy.deepcopy(schema)
    expected_inner = expected["properties"]["outer"]["properties"]["inner"]
    type_name = _CYCLE10_TYPE_NAME if reach == "direct" else wrapper_name
    _cycle10_place(expected_inner, position, {"$ref": "#/$defs/" + type_name})
    pointer = "#/properties/outer/properties/inner/" + local_path
    if position == "$defs":
        expected_inner.pop("$defs")
    else:
        # No handwritten pointer traversal, base selection, or identity alias.
        base = _cycle10_base(expected, field)
        resolver = Registry().with_resource(base, DRAFT202012.create_resource(expected)).resolver(base)
        try:
            context = resolver.lookup(pointer).resolver
            owner = context.lookup("#").contents
        except Unresolvable:
            with pytest.raises(C1Error) as caught:
                _cycle10_generated(field, schema, documents=documents)
            assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE
            return
        assert isinstance(owner, dict)
        owner.setdefault("$defs", {})[_CYCLE10_TYPE_NAME] = copy.deepcopy(enum_definition)
        if reach == "transitive":
            owner["$defs"][wrapper_name] = copy.deepcopy(wrapper_definition)
    probes = () if position == "$defs" else (pointer,)
    accepted, trace = _cycle10_standalone_oracle(expected, field, probes=probes)
    if not accepted:
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, schema, documents=documents)
        assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE, trace
        return
    descriptor, body, _ = _cycle10_generated(field, schema, documents=documents)
    assert body == expected
    assert "$defs" not in descriptor
    _validate(descriptor)
    for index, tool in enumerate(descriptor["tools"]):
        for emitted_field in _CYCLE10_FIELDS:
            actual = tool[emitted_field]
            okay, actual_trace = _cycle10_standalone_oracle(actual, emitted_field, index=index)
            assert okay, actual_trace
    if position != "$defs":
        base = _cycle10_base(body, field)
        resolver = Registry().with_resource(base, DRAFT202012.create_resource(body)).resolver(base)
        selected = resolver.lookup(pointer)
        validator = Draft202012Validator(selected.contents, _resolver=selected.resolver)
        good: Any = "ACTIVE" if reach == "direct" else {property_id: "ACTIVE"}
        bad: Any = "WRONG" if reach == "direct" else {property_id: "WRONG"}
        assert validator.is_valid(good)
        assert not validator.is_valid(bad)
