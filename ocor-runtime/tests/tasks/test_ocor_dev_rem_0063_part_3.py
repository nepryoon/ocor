"""OCOR-DEV-REM-0063 tests moved whole from the original module.

Each module stays at or under the 1800-second partition weight.
"""

from __future__ import annotations

from rem0063_helpers import (
    ast,
    copy,
    hashlib,
    importlib,
    re,
    inspect,
    json,
    Mapping,
    MappingProxyType,
    Any,
    pytest,
    C1Error,
    DiagnosticCode,
    ROOT,
    FIXTURE,
    PROFILE,
    SCHEMA_SHA256,
    CHANGELOG_SHA256,
    LICENSE_SHA256,
    REVISION,
    DRAFT_2020,
    CONTEXT_REF,
    _fleet,
    _descriptor,
    _contract,
    _with_contracts,
    _official_schema,
    _validate,
    _reason,
    _registry,
    _bare_descriptor,
    _choices_descriptor,
    _nested,
    _with_ref,
    _ENCODED_POINTERS,
    _MALFORMED_FRAGMENTS,
    _PLANTED_LIBRARY_ACCEPTS,
    _PLANTED_MALFORMED_FRAGMENTS,
    _NON_SCHEMA_TARGETS,
    _CYCLE3_REACHED_TARGETS,
    _CYCLE3_DATA_LOCATIONS,
    _cycle3_reached,
    _CYCLE3_BAD_POINTERS,
    _CYCLE3_GOOD_POINTERS,
    _cycle4_anchor_document,
    _cycle4_library_contents,
    _cycle4_embedded_tool,
    _assert_standalone_integer,
    _CYCLE5_LOCATIONS,
    _CYCLE5_CASES,
    _cycle5_case_id,
    _cycle5_placed,
    _cycle5_document,
    _cycle5_current_resource,
    _cycle5_lookup,
    _cycle5_library_accepts,
    _cycle5_counterproof,
    _cycle5_expect_target,
    _cycle5_corrupt,
    _CYCLE6_URI,
    _CYCLE6_DISTINCT,
    _cycle6_same_resource,
    _CYCLE6_CASES,
    _cycle6_case_id,
    _cycle6_descriptor,
    _cycle6_document,
    _cycle6_lookup,
    _cycle6_nested_realignment,
    _cycle6_schema_alone,
    _cycle6_library_accepts,
    _cycle6_ruin,
    _cycle6_tool_schema_hides_ruin,
    _CYCLE6_P1_CASES,
    _cycle6_p1_case_id,
    _cycle6_p1_document,
    _CYCLE6_P2_HOLDERS,
    _cycle6_p2_document,
    _CYCLE6_P2_CASES,
    _CYCLE7_BASE,
    _CYCLE7_SLOTS,
    _CYCLE7_EMPTY_CASES,
    _CYCLE7_DIFFERENTIAL_CASES,
    _cycle7_root,
    _cycle7_holder_pointer,
    _cycle7_pointer_crossing_document,
    _CYCLE7_REPAIR_ROOT,
    _CYCLE7_REPAIR_CHILD,
    _CYCLE7_REPAIR_BAD_IDS,
    _cycle7_repair_pointer,
    _cycle7_repair_decoy_descriptor,
    _cycle8_ref_names,
    _CYCLE8_ANCHOR_IDS,
    _CYCLE8_ANCHOR_FRAGMENTS,
    _CYCLE8_REPEAT_URI,
    _CYCLE8_NON_STRING_IDS,
    _CYCLE8_BRIDGE_DIRECTIONS,
    _CYCLE8_BRIDGE_TARGETS,
    _CYCLE8_BRIDGE_FIELDS,
    _CYCLE8_URI_COLLISION_FIELDS,
    _CYCLE8_URI_COLLISION_MODES,
    _CYCLE8_DEPTH_CASES,
    _cycle8_noop_pointer_descriptor,
    _cycle8_anchor_descriptor,
    _cycle8_repeated_id_bodies,
    _cycle8_bridge_document,
    _cycle8_uri_collision_document,
    _cycle8_deep_holder,
    _cycle8_depth_members,
    _CYCLE9_CHILD,
    _CYCLE9_FIELDS,
    _CYCLE9_SLOTS,
    _CYCLE9_STATUS,
    _CYCLE9_STATUS_NAME,
    _CYCLE9_VESSEL,
    _CYCLE9_HULL,
    _CYCLE9_PROPERTY,
    _cycle9_schema,
    _cycle9_instance,
    _cycle9_render,
    _cycle9_find,
    _cycle9_enum_oracle,
    _CYCLE9_ROOT,
    _CYCLE9_SAME,
    _CYCLE9_NOOP_IDS,
    _cycle9_noop_schema,
    _cycle9_attach,
    _Cycle9Mapping,
    _CYCLE10_FIELDS,
    _CYCLE10_ROOTS,
    _CYCLE10_POSITIONS,
    _CYCLE10_ORIGINS,
    _CYCLE10_ROOT_URI,
    _CYCLE10_CHILD_URI,
    _CYCLE10_STATUS,
    _CYCLE10_TYPE_NAME,
    _cycle10_base,
    _cycle10_identifier,
    _cycle10_place,
    _cycle10_schema,
    _cycle10_standalone_oracle,
    _cycle10_delivered,
    _cycle10_products,
    _cycle10_generated,
    _cycle10_size,
    _CYCLE10_CRAWL_TYPE_ERRORS,
    _cycle10_rejoin_source,
    _cycle10_chain_documents,
    _cycle10_cross,
    _cycle10_layers,
    _cycle10_profile_expectation,
    _cycle10_generated_layer_products,
    _cycle10_repeated_resource_boundary,
    _CYCLE10_STATIC_ROOTS,
    _CYCLE10_STATIC_SHAPES,
    _cycle10_static_descent_schema,
    _cycle10_static_library,
    _cycle10_ref_spellings,
    _CYCLE11_KEYWORD_CASES,
    _CYCLE11_PLANTED,
    _CYCLE11_ADDITIONAL,
    _CYCLE11_GENERATED_ADDITIONAL,
    _CYCLE11_CONTAINERS,
    _CYCLE11_SIBLINGS,
    _cycle11_fixed_base,
    _cycle11_library_registry,
    _cycle11_library_accepts,
    _cycle11_keyword_schema,
    _cycle11_additional_schema,
    _cycle11_deliver,
    _cycle11_generate,
    _cycle11_def_names,
    _cycle11_unreachable_schema,
    _CYCLE12_ORDERS,
    _CYCLE12_RULE4,
    _cycle12_index_schema,
    _cycle12_library_target,
    _cycle12_depth_schema,
    _cycle12_deep_reference,
    _CYCLE12_LIBRARY_WALK_NAMES,
    _CYCLE12_UNWALKABLE,
    _cycle13_restored,
    _CYCLE13_ROOT_URI,
    _cycle13_context_oracle,
    _cycle13_assert_delivery,
    _cycle13_evaluator_carrier,
    _cycle13_evaluator_oracle,
    _cycle13_progress_oracle,
    _CYCLE13_PROGRESS_STEPS,
    _cycle13_step,
    _cycle13_historical_cycle,
    _cycle13_expect_historical_cycle,
    _cycle10_layer_products_output_schema,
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

@pytest.mark.parametrize("field,root,outer_id,inner_id,position,reach", _cycle10_generated_layer_products())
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

@pytest.mark.parametrize("field,root,identifier,position,ref,sibling", _cycle10_products(generated=True))
def test_cycle10_generated_cartesian_standalone_oracle(field: str, root: str, identifier: str, position: str, ref: str, sibling: bool) -> None:
    """Every emitted field works alone; typed refusal is required if it cannot.

    All render successes are checked by both libraries on their actual bytes.
    Compiler admission is not bypassed or patched. Duplicate resource roots
    may be rejected by the existing DUPLICATE_RESOURCE rule.
    """
    schema: dict[str, Any] = {"type": "object"}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI if root == "absolute" else "relative/root.json"
    holder: dict[str, Any] = {"type": "object"}
    declared = _cycle10_identifier(identifier, root, field)
    if declared is not None:
        holder["$id"] = declared
    relative_pointer = _cycle10_place(holder, position, {"$ref": _CYCLE10_STATUS})
    schema["properties"] = {"nested": holder}
    if identifier == "duplicate":
        schema["properties"]["shadow"] = {"$id": _CYCLE10_CHILD_URI, "type": "object"}
    if sibling:
        # A type absent from the closure: there is no reference to vessel here.
        schema["$defs"] = {"unused": {"type": "string"}}
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    # Independently construct the prescribed one-type closure. The library
    # decides whether the holder starts a resource; no generator helper is
    # imported and the original $id strings are left unchanged.
    expected_body = copy.deepcopy(schema)
    expected_holder = expected_body["properties"]["nested"]
    _cycle10_place(expected_holder, position, {"$ref": "#/$defs/" + _CYCLE10_TYPE_NAME})
    root_resource = DRAFT202012.create_resource(expected_body)
    root_uri = _cycle10_base(expected_body, field)
    root_resolver = Registry().with_resource(root_uri, root_resource).resolver(root_uri)
    holder_resolver = root_resolver.in_subresource(DRAFT202012.create_resource(expected_holder))
    owner = expected_body if holder_resolver._base_uri == root_resolver._base_uri else expected_holder
    if position == "$defs":
        # No OaC local reference selects this definition: it is unreachable,
        # and the generator must omit it (generator decision point 1).
        expected_holder.pop("$defs")
        probes: tuple[str, ...] = ()
    else:
        owner.setdefault("$defs", {})[_CYCLE10_TYPE_NAME] = {
            "title": _CYCLE10_STATUS, "type": "string", "enum": ["ACTIVE", "LAID_UP"],
        }
        probes = ("#/properties/nested/" + relative_pointer,)
    oracle_accepts, oracle_trace = _cycle10_standalone_oracle(expected_body, field, probes=probes)
    if not oracle_accepts or identifier == "duplicate":
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, schema)
        expected_code = DiagnosticCode.DUPLICATE_RESOURCE if identifier == "duplicate" else DiagnosticCode.UNRESOLVED_REFERENCE
        assert caught.value.diagnostics[0].code == expected_code, oracle_trace
        return
    descriptor, body, _ = _cycle10_generated(field, schema)
    tools = descriptor["tools"]
    for index, tool in enumerate(tools):
        for current_field in _CYCLE10_FIELDS:
            if current_field not in tool:
                continue
            current_probes = probes if tool["name"] == "cycle10" and current_field == field else ()
            okay, trace = _cycle10_standalone_oracle(tool[current_field], current_field, probes=current_probes, index=index)
            assert okay, ("generator emitted an unresolvable autonomous schema", field, root, identifier, position, ref, sibling, trace)
    assert "$defs" not in descriptor
    _validate(descriptor)
    # Compare the entire closure, including the absence of unused user defs.
    if sibling:
        expected_body.get("$defs", {}).pop("unused", None)
        if not expected_body.get("$defs"):
            expected_body.pop("$defs", None)
    assert body == expected_body

@pytest.mark.parametrize(
    ("position", "order", "identifier", "placement", "fragment", "field"),
    _CYCLE8_DEPTH_CASES,
    ids=[
        f"{position}-{order}-{identifier}-{placement}-{fragment}-{field}"
        for position, order, identifier, placement, fragment, field in _CYCLE8_DEPTH_CASES
    ],
)
def test_cycle8_depth_and_order_differential_matches_the_library(
    position: str,
    order: str,
    identifier: str,
    placement: str,
    fragment: str,
    field: str,
) -> None:
    """Generated differential: anchor depth and member order never diverge.

    P3 of the prereview OCOR-DEV-REM-0063-d2e922ecb7c3-pre. The ``#hold``
    entry point sits at the root, one level down, two levels down, inside
    ``allOf`` or inside ``items``, with ``$defs`` before or after the
    keyword that carries it; the holder declares each no-op ``$id`` and
    ``private`` lives in the root, in the holder or in both. referencing
    0.37.0 resolves or rejects the schema alone, and the profile must
    follow it in every case. RED on the pre-fix head: 80 cases accepted by
    the library are rejected by the profile.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    members, definitions, sample = _cycle8_depth_members(
        position=position,
        identifier=identifier,
        placement=placement,
        fragment=fragment,
    )
    body: dict[str, Any] = {"$id": _CYCLE7_REPAIR_ROOT, "type": "object"}
    if order == "defs_first":
        body["$defs"] = definitions
        body.update(members)
    else:
        body.update(members)
        body["$defs"] = definitions
    document = _bare_descriptor()
    document["tools"][0][field] = body
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    validator = Draft202012Validator(
        body,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    try:
        list(validator.iter_errors(sample))
        oracle_resolves = True
    except _WrappedReferencingError:
        oracle_resolves = False
    try:
        _validate(document)
    except profile.McpProfileError as exc:
        assert not oracle_resolves, (
            position,
            order,
            identifier,
            placement,
            fragment,
            field,
            exc,
        )
        assert "does not resolve" in str(exc)
    else:
        assert oracle_resolves, (
            position,
            order,
            identifier,
            placement,
            fragment,
            field,
        )

@pytest.mark.parametrize("field,root,position,reference,order", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_ROOTS, _CYCLE10_POSITIONS, ("pointer", "anchor", "missing", "non-schema"), ("holder-first", "shadow-first"),
))
def test_cycle10_duplicate_sibling_orders(field: str, root: str, position: str, reference: str, order: str) -> None:
    """Both library insertion orders are exercised, not just the winning one."""
    schema, _ = _cycle10_schema(field, root, "duplicate", position, reference, False)
    if order == "shadow-first":
        schema["$defs"] = dict(reversed(list(schema["$defs"].items())))
    accepted, _ = _cycle10_standalone_oracle(schema, field)
    _cycle10_profile_expectation(schema, field, accepted)

@pytest.mark.parametrize(
    ("location", "identifier", "ref", "sibling"),
    _CYCLE6_CASES,
    ids=[_cycle6_case_id(case) for case in _CYCLE6_CASES],
)
def test_cycle6_ref_targets_match_referencing_on_the_effective_resource(
    location: str,
    identifier: str,
    ref: str,
    sibling: int | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each accepted ``$ref`` lands on the object referencing 0.37.0 returns.

    The landed object is the oracle object by identity. Ruining that object
    must make the profile refuse when the ruin is not also the tool schema.
    A no-op ``$id`` keeps the parent resource, except the 36 A1 cases under
    ``$defs`` and ``nested``: those use the libraries on the tool schema
    alone, so a pointer that the library cannot resolve is refused and ``#``
    lands on the holder.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document, parent, holder = _cycle6_document(location, identifier, ref, sibling)
    realign = _cycle6_nested_realignment(location, identifier, ref)
    if realign:
        contents, error = _cycle6_schema_alone(document, ref)
    else:
        contents, error = _cycle6_lookup(parent, ref)
    library_ok = _cycle6_library_accepts(contents, error)
    seen: list[object] = []
    original = profile._require_schema

    def record(target: object) -> None:
        seen.append(target)
        original(target)

    monkeypatch.setattr(profile, "_require_schema", record)
    try:
        _validate(document)
    except profile.McpProfileError as exc:
        profile_error: profile.McpProfileError | None = exc
    else:
        profile_error = None
    if library_ok:
        assert profile_error is None, (
            location,
            identifier,
            ref,
            sibling,
            profile_error,
        )
        assert isinstance(contents, dict)
        assert contents in seen, (location, identifier, ref, sibling)
        if realign and ref == "#":
            assert contents is holder
            assert parent not in seen
        elif ref == "#" and _cycle6_same_resource(identifier):
            assert contents is parent
            assert holder not in seen
        if _cycle6_tool_schema_hides_ruin(location):
            return
        _cycle6_ruin(contents)
        with pytest.raises(profile.McpProfileError):
            _validate(document)
        return
    assert profile_error is not None, (location, identifier, ref, sibling)

@pytest.mark.parametrize("field,position,form,state", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_POSITIONS,
    ("pointer", "anchor", "percent-pointer", "percent-anchor", "percent-leading-pointer", "resource-uri"),
    ("present", "missing", "invalid-schema"),
))
def test_cycle10_reference_form_by_target_state(field: str, position: str, form: str, state: str) -> None:
    """Cross reference spelling and target validity; literals stay unmodified."""
    schema, _ = _cycle10_schema(field, "absolute", "absolute", position, form, False)
    holder = schema["$defs"]["holder"]
    if state == "missing":
        holder["$defs"].pop("leaf")
    elif state == "invalid-schema":
        holder["$defs"]["leaf"]["type"] = 17
    accepted, _ = _cycle10_standalone_oracle(schema, field)
    # The current fragment-only restriction is preserved, pending question Q3.
    _cycle10_profile_expectation(schema, field, accepted and form != "resource-uri")

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("origin", ["delivery", "restored"])
@pytest.mark.parametrize("first", _CYCLE13_PROGRESS_STEPS)
@pytest.mark.parametrize("second", _CYCLE13_PROGRESS_STEPS)
def test_cycle13_static_progress(field, origin, first, second):
    from ocor_runtime.c1.mcp_profile import McpProfileError

    # Both schema nodes are in a dormant conditional. This discriminates
    # structural admission from validation of any concrete instance.
    message = "MCP schema contains a non-progressing evaluation cycle"
    ref = "part" if origin == "restored" else "#/$defs/part"
    definition = _cycle13_step(first, _cycle13_step(second, {"$ref": ref}))
    schema = {"type": "object", "$defs": {"part": definition},
              "if": False, "then": {"$ref": ref}}
    steps = (_CYCLE13_PROGRESS_STEPS[first], _CYCLE13_PROGRESS_STEPS[second])
    # dependentSchemas keeps the object instance but is unreachable on a name.
    edges = {0: [(1, steps[0])], 1: [(0, steps[1])]}
    accepted = _cycle13_progress_oracle(edges)
    if origin == "restored":
        if accepted:
            _validate(_cycle13_restored(field, schema))
        else:
            with pytest.raises(C1Error) as exc:
                _cycle13_restored(field, schema)
            diagnostic, = exc.value.diagnostics
            assert (diagnostic.code, diagnostic.message) == (DiagnosticCode.TYPE_ERROR, message)
    else:
        descriptor = _bare_descriptor()
        descriptor["tools"][0][field] = schema
        if accepted:
            _validate(descriptor)
        else:
            with pytest.raises(McpProfileError) as exc:
                _validate(descriptor)
            assert str(exc.value) == message

@pytest.mark.parametrize("field,form,location,position", _cycle10_cross(
    _CYCLE10_FIELDS, ("pointer", "anchor", "percent-pointer"),
    ("other-field", "other-tool", "descriptor"), _CYCLE10_POSITIONS,
))
def test_cycle10_no_cross_schema_fallback(field: str, form: str, location: str, position: str) -> None:
    """A target in another field, tool or descriptor never enters this registry."""
    from ocor_runtime.c1.mcp_profile import McpProfileError

    prefix = "#/x-ocor-foreign/" if location == "descriptor" else "#/"
    reference = {"pointer": prefix + "$defs/foreign", "anchor": "#foreign", "percent-pointer": prefix + "%24defs/foreign"}[form]
    schema: dict[str, Any] = {"type": "object"}
    pointer = "#/" + _cycle10_place(schema, position, {"$ref": reference})
    schema.setdefault("properties", {})["entry"] = {"$ref": pointer}
    descriptor = _cycle10_delivered(schema, field)
    foreign = {"type": "object", "$defs": {"foreign": {"$anchor": "foreign", "type": "object"}}}
    if location == "other-field":
        descriptor["tools"][0]["outputSchema" if field == "inputSchema" else "inputSchema"] = foreign
    elif location == "other-tool":
        descriptor["tools"].append({"name": "foreign", "inputSchema": foreign})
    else:
        descriptor["x-ocor-foreign"] = foreign
    accepted, _ = _cycle10_standalone_oracle(schema, field)
    assert not accepted
    with pytest.raises(McpProfileError, match=r"\$ref does not resolve"):
        _validate(descriptor)

@pytest.mark.parametrize(
    ("kind", "location", "with_id", "sibling", "ref"),
    _CYCLE5_CASES,
    ids=[_cycle5_case_id(case) for case in _CYCLE5_CASES],
)
def test_cycle5_ref_targets_match_referencing_on_the_current_resource(
    kind: str,
    location: str,
    with_id: bool,
    sibling: int | None,
    ref: str,
) -> None:
    """Each accepted ``$ref`` lands on the object referencing 0.37.0 returns.

    A profile rejection is allowed when the oracle also rejects the target, or
    when two anchors make the target ambiguous. Corrupting the oracle target
    must make an accepted descriptor fail, including ``#`` on an ``$id`` resource
    whose descriptor holds an unreferenced non-schema sibling.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle5_document(kind, location, with_id, sibling, ref)
    resource = _cycle5_current_resource(document, kind, location, with_id)
    contents, error = _cycle5_lookup(resource, ref)
    library_ok = _cycle5_library_accepts(contents, error)
    try:
        _validate(document)
    except profile.McpProfileError as exc:
        profile_error: profile.McpProfileError | None = exc
    else:
        profile_error = None
    if profile_error is None:
        assert library_ok, (kind, location, with_id, sibling, ref)
        _cycle5_expect_target(contents, ref, with_id=with_id)
        if with_id and kind == "matrix":
            _cycle5_counterproof(_cycle5_placed(document, location), ref)
        corrupted = _cycle5_corrupt(document, location, with_id, ref)
        with pytest.raises(profile.McpProfileError):
            _validate(corrupted)
        return
    if library_ok:
        assert kind == "ambiguous", str(profile_error)
        assert "ambiguous" in str(profile_error)
        return
    assert profile_error is not None

@pytest.mark.parametrize(
    ("root_id", "child_id", "location", "ref", "poison"),
    _CYCLE6_P1_CASES,
    ids=[_cycle6_p1_case_id(case) for case in _CYCLE6_P1_CASES],
)
def test_cycle6_empty_fragment_suffix_stays_on_the_root_resource(
    root_id: str | None,
    child_id: str,
    location: str,
    ref: str,
    poison: bool,
) -> None:
    """An ``$id`` that is ``#``, empty, ``urn:`` or a trailing ``#`` stays put.

    referencing 0.37.0 strips the empty fragment before joining. ``#`` on that
    resource sees a non-schema sibling and is refused. A pointer or anchor on
    the same resource resolves. RED before the strip: the pointer does not
    resolve, or the poisoned ``#`` is accepted.
    """
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle6_p1_document(root_id, child_id, location, ref, poison=poison)
    if location == "outputSchema":
        root = document["tools"][0]["outputSchema"]
    else:
        root = document["tools"][0]["inputSchema"]
    assert isinstance(root, dict)
    body = copy.deepcopy(root)
    body.setdefault("$schema", DRAFT_2020)
    if location == "nested":
        child = body["properties"]["inner"]
    else:
        child = body["$defs"]["child"]
    resource = DRAFT202012.create_resource(body)
    uri = resource.id() or "urn:ocor-rem0063-empty"
    registry = Registry().with_resource(uri, resource)
    entered = registry.resolver(uri).in_subresource(DRAFT202012.create_resource(child))
    try:
        oracle = entered.lookup(ref).contents
        oracle_error: BaseException | None = None
    except Exception as exc:
        oracle = None
        oracle_error = exc
    if poison:
        assert oracle is body, (root_id, child_id, location, oracle_error)
        with pytest.raises(
            profile.McpProfileError, match="target is not a JSON Schema"
        ):
            _validate(document)
        return
    assert oracle_error is None, (root_id, child_id, location, ref, oracle_error)
    assert isinstance(oracle, dict)
    _validate(document)

@pytest.mark.parametrize("field,root,position,order", _cycle10_cross(
    _CYCLE10_FIELDS, _CYCLE10_ROOTS, _CYCLE10_POSITIONS, ("holder-first", "shadow-first"),
))
def test_cycle10_generated_duplicate_orders_are_typed_refusals(field: str, root: str, position: str, order: str) -> None:
    """The producer's existing duplicate-resource rule covers both orders."""
    holder: dict[str, Any] = {"$id": _CYCLE10_CHILD_URI, "type": "object"}
    _cycle10_place(holder, position, {"$ref": _CYCLE10_STATUS})
    siblings = {"holder": holder, "shadow": {"$id": _CYCLE10_CHILD_URI, "type": "object"}}
    schema: dict[str, Any] = {"type": "object", "properties": siblings if order == "holder-first" else dict(reversed(list(siblings.items())))}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI if root == "absolute" else "relative/root.json"
    with pytest.raises(C1Error, match="repeats a resource URI") as caught:
        _cycle10_generated(field, schema)
    assert caught.value.diagnostics[0].code == DiagnosticCode.DUPLICATE_RESOURCE

@pytest.mark.parametrize("field,order,form,position", _cycle10_cross(
    _CYCLE10_FIELDS, ("a-first", "b-first"), ("anchor", "percent-anchor"), _CYCLE10_POSITIONS,
))
def test_cycle10_ambiguous_anchor_remains_a_profile_refusal(field: str, order: str, form: str, position: str) -> None:
    """The documented stricter anchor rule is separate from library validity."""
    defs = {"a": {"$anchor": "leaf", "type": "object"}, "b": {"$anchor": "leaf", "type": "object"}}
    schema: dict[str, Any] = {"type": "object", "$defs": defs if order == "a-first" else dict(reversed(list(defs.items())))}
    pointer = "#/" + _cycle10_place(schema, position, {"$ref": "#leaf" if form == "anchor" else "#%6Ceaf"})
    schema.setdefault("properties", {})["entry"] = {"$ref": pointer}
    accepted, _ = _cycle10_standalone_oracle(schema, field)
    assert accepted == (form == "anchor")
    _cycle10_profile_expectation(schema, field, False, reason=r"(anchor is ambiguous|does not resolve)")

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("keyword", ["$defs", "definitions"])
@pytest.mark.parametrize("hops", [1, 2, 3])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("incoming_target", [False, True])
def test_cycle13_context_unused_definition_seeds_paths(
    field: str, keyword: str, hops: int, reverse: bool, incoming_target: bool,
) -> None:
    # The sole initial anchor reference belongs to an unused definition.
    # Further hops traverse opaque instance data by pointer, discovered only
    # after the lookup has switched to the duplicate resource.
    definitions = {"subject": {"$anchor": "subject", "$ref": "#/$defs/x"}}
    definitions["entry"] = {"$ref": "#subject" if hops == 1 else "#bridge"}
    if hops > 1:
        definitions["bridge"] = {"$anchor": "bridge", "$ref": "#/const/step"}
    repeated: dict[str, Any] = {"$id": _CYCLE13_ROOT_URI, "$defs": {"x": {}} if incoming_target else {}}
    repeated["const"] = {"step": {"$ref": "#subject" if hops == 2 else "#/const/last"},
                         "last": {"$ref": "#subject"}}
    # Give the uncrawled root the opposite value, including a static pointer
    # for the bridge that seeds a harmless target when checked in isolation.
    schema: dict[str, Any] = {"type": "object", "$id": _CYCLE13_ROOT_URI, "const": {"step": {}},
                              "$defs": {} if incoming_target else {"x": {}}, "allOf": [repeated]}
    schema.setdefault(keyword, {}).update(definitions)
    if reverse:
        schema = dict(reversed(schema.items()))
        schema[keyword] = dict(reversed(schema[keyword].items()))
    witness, misses = _cycle13_context_oracle(schema, field, [{}])
    assert not witness
    assert bool(misses) == (not incoming_target)
    if misses:
        assert all(origin == "reference" and ref == "#/$defs/x" for origin, _, _, ref in misses)
    _cycle13_assert_delivery(schema, field, bool(misses))

@pytest.mark.parametrize("field", ("inputSchema", "outputSchema"))
@pytest.mark.parametrize("identifier", _CYCLE8_ANCHOR_IDS)
@pytest.mark.parametrize("placement", ("root", "holder", "both"))
@pytest.mark.parametrize("fragment", _CYCLE8_ANCHOR_FRAGMENTS)
def test_cycle8_anchor_ref_follows_the_referencing_crawl(
    field: str,
    identifier: str,
    placement: str,
    fragment: str,
) -> None:
    """The anchor path keeps the crawl the library triggers, pointer included."""
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle8_anchor_descriptor(
        field=field,
        identifier=identifier,
        placement=placement,
        fragment=fragment,
    )
    body = document["tools"][0][field]
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    validator = Draft202012Validator(
        body,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    if placement == "root":
        with pytest.raises(_WrappedReferencingError):
            validator.is_valid({"n": 11})
        with pytest.raises(profile.McpProfileError, match="does not resolve"):
            _validate(document)
    else:
        assert validator.is_valid({"n": 11})
        assert not validator.is_valid({"n": "bad"})
        _validate(document)

@pytest.mark.parametrize("field", ("inputSchema", "outputSchema"))
@pytest.mark.parametrize("slot", ("const", "default", "examples"))
@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
@pytest.mark.parametrize("fragment", ("#/$defs/private", "#/$defs/pri%76ate"))
def test_cycle8_noop_id_local_target_resolves_through_instance_data(
    field: str,
    slot: str,
    identifier: str,
    fragment: str,
) -> None:
    """The inner ``$ref`` resolves the tool schema's own ``private``.

    The no-op ``$id`` does not detach the embedded resource, so the local
    definition wins and the library evaluator selects the integer, accepting
    ``{"n": 11}`` and refusing ``{"n": "bad"}``.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    document = _cycle8_noop_pointer_descriptor(
        field=field,
        slot=slot,
        identifier=identifier,
        placement="local",
        fragment=fragment,
    )
    body = document["tools"][0][field]
    local_registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    evaluator = Draft202012Validator(
        body,
        registry=local_registry,
        _resolver=local_registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    assert evaluator.is_valid({"n": 11})
    assert not evaluator.is_valid({"n": "bad"})
    _validate(document)

@pytest.mark.parametrize("field", ("inputSchema", "outputSchema"))
@pytest.mark.parametrize("slot", ("const", "default", "examples"))
@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
@pytest.mark.parametrize("fragment", ("#/$defs/private", "#/$defs/pri%76ate"))
def test_cycle8_noop_id_outer_target_is_refused_as_top_level_defs(
    field: str,
    slot: str,
    identifier: str,
    fragment: str,
) -> None:
    """The ``outer`` placement is refused as top-level ``$defs``, before any fallback.

    MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE (2026-11-15): the descriptor must
    not declare top-level ``$defs``, so the placement where ``private``
    lives only in the descriptor is refused with the typed top-level error
    (old expectation: the resolution reason ``does not resolve``). A miss
    in the tool schema can never leak into another tree.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(
            _cycle8_noop_pointer_descriptor(
                field=field,
                slot=slot,
                identifier=identifier,
                placement="outer",
                fragment=fragment,
            )
        )

@pytest.mark.parametrize("field", ("inputSchema", "outputSchema"))
@pytest.mark.parametrize("slot", ("const", "default", "examples"))
@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
@pytest.mark.parametrize("fragment", ("#/$defs/private", "#/$defs/pri%76ate"))
def test_cycle8_noop_id_two_targets_are_refused_as_top_level_defs(
    field: str,
    slot: str,
    identifier: str,
    fragment: str,
) -> None:
    """The ``both`` placement is refused as top-level ``$defs``.

    MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE (2026-11-15): a descriptor that
    declares top-level ``$defs`` is refused, so the former acceptance —
    the tool schema's own ``private`` winning over the descriptor copy —
    becomes the typed top-level refusal (old expectation: accepted).
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(
            _cycle8_noop_pointer_descriptor(
                field=field,
                slot=slot,
                identifier=identifier,
                placement="both",
                fragment=fragment,
            )
        )

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("origin", ["delivery", "generation", "restored"])
@pytest.mark.parametrize("identifier,accepted", [
    ("https://[::1]/schema#", True), ("relative.json#", True),
    ("http://[x#frag", False), ("http://[x#", False), ("https://[abc]#part", False),
    ("https://missing]#part", False), ("https://[:zzz]#frag", False),
])
def test_cycle13_boundary_identifier(field: str, origin: str, identifier: str, accepted: bool) -> None:
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema = {"type": "object", "$id": identifier}

    def submit() -> None:
        if origin == "delivery":
            document = _bare_descriptor()
            document["tools"][0][field] = schema
        elif origin == "generation":
            document, _, _ = _cycle10_generated(field, schema)
        else:
            document = _cycle13_restored(field, schema)
        _validate(document)

    if accepted:
        submit()
    elif origin == "delivery":
        with pytest.raises(McpProfileError) as failure:
            submit()
        assert str(failure.value) == "MCP $id is not a valid URI reference"
    else:
        with pytest.raises(C1Error) as rejected:
            submit()
        diagnostic, = rejected.value.diagnostics
        if origin == "generation" and not identifier.endswith("#"):
            # The source grammar rejects non-empty URI fragments before rendering.
            assert diagnostic.code == DiagnosticCode.SOURCE_INVALID
            assert diagnostic.path.endswith("/" + {"inputSchema": "input_schema", "outputSchema": "output_schema"}[field])
            assert diagnostic.message == f"{identifier!r} does not match '^[^#]*#?$'"
        else:
            assert (diagnostic.code, diagnostic.message) == (
                DiagnosticCode.TYPE_ERROR, "MCP $id is not a valid URI reference"
            )

@pytest.mark.parametrize(
    ("target", "location"),
    [(case[1], location) for case in _CYCLE3_REACHED_TARGETS for location in _CYCLE3_DATA_LOCATIONS],
    ids=[f"{case[0]}-{location}" for case in _CYCLE3_REACHED_TARGETS for location in _CYCLE3_DATA_LOCATIONS],
)
def test_cycle3_a_schema_reached_through_instance_data_is_checked(target: object, location: str) -> None:
    """VF-001: dialect and resolution apply to a target read from instance data."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        _validate(_cycle3_reached(target, location=location))

@pytest.mark.parametrize(
    ("slot", "fragment", "available_in", "where"),
    _CYCLE7_DIFFERENTIAL_CASES,
    ids=[
        f"{slot}-{fragment}-{available_in}-{where}"
        for slot, fragment, available_in, where in _CYCLE7_DIFFERENTIAL_CASES
    ],
)
def test_cycle7_pointer_crossing_resource_preserves_resolver(
    slot: str,
    fragment: str,
    available_in: str,
    where: str,
) -> None:
    """A target reached through an intermediate ``$id`` keeps that resource."""
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    document, _, entry = _cycle7_pointer_crossing_document(
        slot,
        fragment,
        available_in,
        where,
    )
    tool_root = document["tools"][0][where]
    assert isinstance(tool_root, dict)
    resource = DRAFT202012.create_resource(tool_root)
    uri = resource.id() or "urn:ocor-rem0063-crossing"
    resolver = Registry().with_resource(uri, resource).resolver(uri)
    reached = resolver.lookup(_cycle7_holder_pointer(slot))
    if available_in == "holder":
        assert reached.resolver.lookup(fragment).contents is entry
        _validate(document)
    else:
        with pytest.raises(Unresolvable):
            reached.resolver.lookup(fragment)
        profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
        with pytest.raises(profile.McpProfileError, match="does not resolve"):
            _validate(document)

@pytest.mark.parametrize("field,index,fragment,origin,collision", _cycle10_cross(
    _CYCLE10_FIELDS, (0, 1), ("", "#"), _CYCLE10_ORIGINS, (False, True),
))
def test_cycle10_fixed_base_at_multiple_tool_indices(
    field: str, index: int, fragment: str, origin: str, collision: bool,
) -> None:
    """P5: local collision includes the empty-fragment spelling, at both indices.

    Cross-tree collision scope and root empty-ID semantics remain open questions;
    these rows assert only the already-decided local collision rule B1.
    """
    from ocor_runtime.c1.mcp_profile import McpProfileError

    uri = f"urn:ocor:embedded-tool:{index}:{field}" if collision else "https://cycle10.invalid/non-collision.json"
    schema: dict[str, Any] = {"type": "object", "properties": {"child": {"$id": uri + fragment, "type": "object"}}}
    if origin == "delivered":
        document = _cycle10_delivered(schema, field)
        if index:
            document["tools"].insert(0, {"name": "aaa-prefix", "inputSchema": {"type": "object"}})
        if collision:
            with pytest.raises(McpProfileError, match=r"(colli|URI)"):
                _validate(document)
        else:
            _validate(document)
        return
    documents = copy.deepcopy(_fleet().oac_documents())
    if index:
        documents["module.yaml"]["definitions"].append(_contract("urn:ocor:contract:aaa-prefix"))
    if collision:
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, schema, documents=documents)
        assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR
    else:
        descriptor, _, _ = _cycle10_generated(field, schema, documents=documents)
        assert descriptor["tools"][index]["name"] == "cycle10"
        _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("origin", ["delivery", "restored"])
@pytest.mark.parametrize("case", [
    "unused", "dead-condition", "after-child", "finite-child", "finite-name",
    "from-name", "object-only-on-name", "array-only-on-name",
])
def test_cycle13_progress_reachability(field, origin, case):
    from jsonschema import Draft202012Validator
    from ocor_runtime.c1.mcp_profile import McpProfileError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    # The outer false branch makes all specimens safe to evaluate. The B1
    # decision still requires static inspection of that branch on both paths.
    pointer = "#/$defs/first"
    second = "#/$defs/second"
    ref1, ref2 = (pointer, second) if origin == "delivery" else ("first", "second")
    first, last = {"$ref": ref2}, {"$ref": ref1}
    use = {"$ref": ref1}
    if case == "after-child":
        use = {"properties": {"entry": use}}
    elif case in {"from-name", "object-only-on-name", "array-only-on-name"}:
        use = {"propertyNames": use}
    if case == "finite-child":
        last = {"prefixItems": [last]}
    elif case == "finite-name":
        last = {"propertyNames": last}
    elif case == "object-only-on-name":
        last = {"dependentSchemas": {"entry": last}}
    elif case == "array-only-on-name":
        last = {"unevaluatedItems": False, "contains": last}
    schema = {"type": "object", "$defs": {"first": first, "second": last}}
    if case != "unused":
        schema.update({"if": False, "then": use})

    refused = case in {"dead-condition", "after-child", "from-name"}
    message = "MCP schema contains a non-progressing evaluation cycle"
    if origin == "restored":
        if refused:
            with pytest.raises(C1Error) as caught:
                _cycle13_restored(field, schema)
            diagnostic, = caught.value.diagnostics
            assert (diagnostic.code, diagnostic.message) == (DiagnosticCode.TYPE_ERROR, message)
            return
        descriptor = _cycle13_restored(field, schema)
        _validate(descriptor)
        return
    # On a finite instance the dormant path is never entered. The static
    # refusal of exactly the three reachable same-instance cycles is stronger.
    registry = Registry().with_resource("urn:progress", DRAFT202012.create_resource(schema))
    evaluator = Draft202012Validator(schema, _resolver=registry.resolver("urn:progress"))
    assert list(evaluator.iter_errors({"entry": {}})) == []
    descriptor = _cycle10_delivered(schema, field)
    if refused:
        with pytest.raises(McpProfileError) as err:
            _validate(descriptor)
        assert str(err.value) == message
    else:
        _validate(descriptor)

@pytest.mark.parametrize(
    ("where", "identifier", "poison"),
    _CYCLE7_EMPTY_CASES,
    ids=[f"{where}-{identifier}-{poison}" for where, identifier, poison in _CYCLE7_EMPTY_CASES],
)
def test_cycle7_empty_pointer_uses_the_effective_resource(
    where: str,
    identifier: str,
    poison: bool,
) -> None:
    """``#`` after crossing or declaring an ``$id`` selects its resource.

    MCP-TOOL-SCHEMA-AUTONOMO: the effective root is the tool schema, not the
    descriptor. The poisoned root is refused with the target reason when the
    ``#`` lands on it; when the ``#`` lands on the valid holder the poisoned
    root is still refused by the whole-schema check that autonomy applies to
    every tool schema.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012
    from urllib.parse import urljoin

    document = _bare_descriptor()
    mark = {"type": "not-a-type"} if poison else {"type": "integer"}
    holder = {
        "$id": identifier,
        "type": "object",
        "additionalProperties": {"$ref": "#"},
    }
    if where == "$defs":
        root = _cycle7_root(mark)
        root["$defs"]["independent_holder"] = holder
        document["tools"][0]["inputSchema"] = root
    elif where == "nested":
        root = _cycle7_root(mark)
        root["allOf"] = [holder]
        document["tools"][0]["inputSchema"] = root
    elif where == "outputSchema":
        root = _cycle7_root(mark)
        root["properties"] = {"independent_holder": holder}
        document["tools"][0]["outputSchema"] = root
    else:
        root = _cycle7_root(mark)
        root["properties"] = {"independent_holder": holder}
        document["tools"][0]["inputSchema"] = root
    resource = DRAFT202012.create_resource(root)
    registry = Registry().with_resource(_CYCLE7_BASE, resource)
    holder_resource = DRAFT202012.create_resource(holder)
    effective = urljoin(_CYCLE7_BASE, holder_resource.id() or "")
    if effective != _CYCLE7_BASE:
        registry = registry.with_resource(effective, holder_resource)
    target = registry.resolver(_CYCLE7_BASE).in_subresource(holder_resource).lookup("#").contents
    try:
        Draft202012Validator.check_schema(target)
    except (SchemaError, TypeError, ValueError):
        profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
        with pytest.raises(profile.McpProfileError, match="target is not a JSON Schema"):
            _validate(document)
        return
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    if poison:
        with pytest.raises(
            profile.McpProfileError,
            match=r"MCP tool \d+ (?:inputSchema|outputSchema) is not a JSON Schema",
        ):
            _validate(document)
    else:
        _validate(document)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("origin", ["delivery", "restored"])
@pytest.mark.parametrize("mode,position,uses_outer", [
    ("validate", "not", True), ("validate", "oneOf-later", True),
    ("validate", "properties", False), ("keys", "dependentSchemas", True),
    ("keys", "properties", False), ("indexes", "nested", True),
    ("indexes", "items-short-circuit", False),
])
def test_cycle13_progress_in_evaluation_context(field, origin, mode, position, uses_outer):
    from ocor_runtime.c1.mcp_profile import McpProfileError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    # Only the outer definition returns to itself. The nested definition
    # terminates. The false condition keeps both paths dormant on every input.
    ref = "#/$defs/x" if origin == "delivery" else "x"
    subject = {"$id": "https://progress.invalid/inner", "$ref": ref, "$defs": {"x": {"title": "leaf"}}}
    holder, _ = _cycle13_evaluator_carrier(mode, position, subject)
    parent = {"$ref": ref}
    schema = {"type": "object", "if": False, "then": {"properties": {"p": holder}}, "$defs": {"x": parent}}
    uri = f"urn:ocor:embedded-tool:0:{field}"
    resolver = Registry().with_resource(uri, DRAFT202012.create_resource(schema)).resolver(uri)
    inner = resolver.in_subresource(DRAFT202012.create_resource(subject))
    pointer = "#/$defs/x"
    assert inner.lookup(pointer).contents == {"title": "leaf"}
    outer = resolver.lookup(pointer)
    assert outer.resolver.lookup(pointer).contents is parent
    message = "MCP schema contains a non-progressing evaluation cycle"
    if origin == "delivery":
        descriptor = _cycle10_delivered(schema, field)
        if uses_outer:
            with pytest.raises(McpProfileError) as caught:
                _validate(descriptor)
            assert str(caught.value) == message
        else:
            _validate(descriptor)
    elif uses_outer:
        with pytest.raises(C1Error) as rejected:
            _cycle13_restored(field, schema)
        diagnostic, = rejected.value.diagnostics
        assert (diagnostic.code, diagnostic.message) == (DiagnosticCode.TYPE_ERROR, message)
    else:
        _validate(_cycle13_restored(field, schema))

@pytest.mark.parametrize("field,root,noop,order", _cycle10_cross(
    _CYCLE10_FIELDS, ("absent", "absolute-fragment", "empty-fragment"), ("", "#"), ("noop-first", "noop-last"),
))
def test_cycle10_oracle_preserves_lookup_state_and_root_fragment(field: str, root: str, noop: str, order: str) -> None:
    """Library-only control: an anchor lookup changes the registry for a chain."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    definitions = {"a": {"$anchor": "a", "$ref": "#/$defs/b"}, "b": {"type": "object"}, "noop": {"$id": noop, "type": "object"}}
    if order == "noop-first":
        definitions = {"noop": definitions["noop"], "a": definitions["a"], "b": definitions["b"]}
    schema: dict[str, Any] = {"type": "object", "$defs": definitions, "properties": {"entry": {"$ref": "#a"}}}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI + "#" if root == "absolute-fragment" else "#"
    base = _cycle10_base(schema, field)
    resolver = Registry().with_resource(base, DRAFT202012.create_resource(schema)).resolver(base)
    with pytest.raises(Unresolvable):
        list(Draft202012Validator(schema, _resolver=resolver).iter_errors({"entry": {}}))
    accepted, trace = _cycle10_standalone_oracle(schema, field)
    assert not accepted, trace

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("root", _CYCLE10_STATIC_ROOTS)
@pytest.mark.parametrize("shape", _CYCLE10_STATIC_SHAPES)
def test_cycle10_static_descent_inside_a_nested_resource(
    field: str,
    root: str,
    shape: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A statically reached nested node uses the library object for its spelling.

    ``static_only`` is not the target of a reference. ``plain`` has no
    rejoining descendant. ``empty-descendant`` and ``hash-descendant`` add one.
    ``relative`` is a relative root. Equal acceptance is not agreement: the
    profile must check the object the library returns.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = _cycle10_static_descent_schema(root, shape)
    marked = schema.pop("x-cycle10-static")
    holder = marked["holder"]
    holder_shared = marked["holder_shared"]
    inner_shared = marked["inner_shared"]
    static = marked["static"]
    assert "static_only" not in json.dumps(
        [value for value in _cycle10_ref_spellings(schema)]
    )
    contents, error = _cycle10_static_library(schema, field)
    if error is None and isinstance(contents, dict):
        try:
            Draft202012Validator.check_schema(contents)
        except (SchemaError, TypeError, ValueError) as exc:
            contents, error = None, exc
    library_ok = error is None and isinstance(contents, dict)
    if root == "relative":
        # A relative root and a relative nested ``$id`` do not resolve.
        # referencing 0.37.0 raises Unresolvable for every shape, including
        # the empty fragment. That is the library result on the schema alone.
        assert not library_ok
    elif shape == "plain":
        assert library_ok and contents is holder_shared
    elif shape == "empty-descendant":
        assert not library_ok
    elif shape == "hash-descendant":
        assert library_ok and contents is inner_shared and contents is not holder_shared
    elif shape == "fragment":
        assert library_ok and contents is holder
    else:
        raise AssertionError(shape)
    seen: list[object] = []
    original = profile._require_schema

    def record(target: object) -> None:
        seen.append(target)
        original(target)

    monkeypatch.setattr(profile, "_require_schema", record)
    if library_ok:
        _validate(_cycle10_delivered(schema, field))
        assert contents in seen
        if contents is not holder_shared:
            assert holder_shared not in seen
        assert static is not contents
        return
    with pytest.raises(profile.McpProfileError):
        _validate(_cycle10_delivered(schema, field))

@pytest.mark.parametrize(
    ("holder_id", "inner_id", "ref"),
    _CYCLE6_P2_CASES,
    ids=[f"{holder}-{inner}-{ref}" for holder, inner, ref in _CYCLE6_P2_CASES],
)
def test_cycle6_relative_id_is_joined_once_when_a_pointer_reenters_it(
    holder_id: str,
    inner_id: str,
    ref: str,
) -> None:
    """A relative ``$id`` is not joined again for a schema reached by pointer.

    ``#/const`` lands inside the holder. The inner schema redeclares that
    holder's canonical URI. referencing 0.37.0 keeps the holder and resolves
    the fragment there. RED before the single join: ``sub/child.json`` and
    ``./sub/child.json`` raise ``MCP $ref does not resolve``.
    """
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    document = _cycle6_p2_document(holder_id, inner_id, ref)
    parent = document["tools"][0]["inputSchema"]
    assert isinstance(parent, dict)
    resource = DRAFT202012.create_resource(parent)
    registry = Registry().with_resource(resource.id(), resource)
    holder = registry.resolver(resource.id()).lookup("#/properties/holder")
    inner = parent["properties"]["holder"]["const"]["properties"]["inner"]
    entered = holder.resolver.in_subresource(DRAFT202012.create_resource(inner))
    oracle = entered.lookup(ref).contents
    assert oracle == {"type": "integer"} or oracle.get("$anchor") == "part"
    _validate(document)

@pytest.mark.parametrize("container", [
    "dict", "list", "tuple", "proxy", "range", "memoryview", "array", "deque", "user-list",
    "user-dict", "chain-map",
])
@pytest.mark.parametrize("nested", [False, True])
def test_cycle13_boundary_json_containers(container: str, nested: bool) -> None:
    from array import array
    from collections import ChainMap, UserDict, UserList, deque
    from ocor_runtime.c1.mcp_profile import SchemaCalculationFailure, json_bounds

    value = {
        "dict": {"a": 1}, "list": [1], "tuple": (1,), "proxy": MappingProxyType({"a": (1,)}),
        "range": range(2), "memoryview": memoryview(b"ab"), "array": array("i", [1]),
        "deque": deque([1]), "user-list": UserList([1]), "user-dict": UserDict({"a": 1}),
        "chain-map": ChainMap({"a": 1}),
    }[container]
    document = {"child": [value]} if nested else value
    if container in {"dict", "list", "tuple", "proxy"}:
        json_bounds(document)
    else:
        with pytest.raises(SchemaCalculationFailure) as rejected:
            json_bounds(document)
        assert rejected.value.code == "NOT_JSON"

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("schema", [
    {"type": "object"}, {"type": "object", "minProperties": 0},
    {"type": "object", "minProperties": -1}, {"type": "object", "minLength": -1},
    {"type": "object", "required": [1]}, True, False, None, 7, "object", [],
])
def test_cycle13_boundary_restored_fields(field: str, schema: object) -> None:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    tool_field = _official_schema()["$defs"]["Tool"]["properties"][field]
    valid = Draft202012Validator(tool_field).is_valid(schema)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError:
        valid = False
    if valid:
        _validate(_cycle13_restored(field, schema))
    else:
        with pytest.raises(C1Error) as rejected:
            _cycle13_restored(field, schema)
        diagnostic, = rejected.value.diagnostics
        assert diagnostic.code == DiagnosticCode.TYPE_ERROR
        if isinstance(schema, dict) and schema.get("required") != [1]:
            assert diagnostic.message.endswith(f"{field} is not a JSON Schema 2020-12 schema")

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("shape", _CYCLE10_CRAWL_TYPE_ERRORS)
def test_cycle10_crawl_type_error_is_typed(field: str, shape: Mapping[str, Any]) -> None:
    """A library TypeError from crawl is the profile's typed refusal.

    The same shape on the direct generator path is a typed ``C1Error``.
    A null element inside ``allOf`` stays the generator's unresolved
    definition: that branch is the null-applicator translation, not this class.
    """

    from ocor_runtime.c1.mcp_profile import McpProfileError

    with pytest.raises(McpProfileError, match="resource index is not resolvable"):
        _validate(_cycle10_delivered(shape, field))
    with pytest.raises(C1Error, match="not resolvable") as caught:
        _cycle9_attach(shape)
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

@pytest.mark.parametrize("bad_id", _CYCLE8_NON_STRING_IDS)
@pytest.mark.parametrize(
    "where",
    ("descriptor_root", "descriptor_defs", "tool_root", "tool_defs"),
)
def test_cycle8_non_string_schema_id_is_typed(
    bad_id: object,
    where: str,
) -> None:
    """P3: a non-string ``$id`` at a schema position is a typed rejection.

    The pinned crawl raises on a non-string ``$id`` and the profile must
    translate it to ``MCP schema resource index is not resolvable``; a raw
    library exception must never escape the module, and the failure must
    not silently treat the identifier as absent. The ``descriptor_defs``
    placement plants the bad ``$id`` under the descriptor ``$defs``:
    MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE (2026-11-15) refuses every
    descriptor with top-level ``$defs`` before resolution, so that
    placement now expects the typed top-level refusal (old expectation:
    ``resource index is not resolvable``). The ``descriptor_root``
    placement is no longer a schema position: the descriptor is not a
    schema tree, so its root ``$id`` is not inspected and the descriptor
    is accepted (old expectation: typed ``resource index is not
    resolvable``).
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    if where == "descriptor_root":
        document["$id"] = bad_id
        _validate(document)
        return
    elif where == "descriptor_defs":
        document["$id"] = _CYCLE7_REPAIR_ROOT
        document["$defs"] = {"bad": {"$id": bad_id, "type": "object"}}
        match = r"top-level \$defs"
    elif where == "tool_root":
        document["tools"][0]["inputSchema"] = {
            "$id": bad_id,
            "type": "object",
        }
        match = "resource index is not resolvable"
    else:
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "$defs": {"bad": {"$id": bad_id, "type": "object"}},
        }
        match = "resource index is not resolvable"
    with pytest.raises(profile.McpProfileError, match=match):
        _validate(document)

@pytest.mark.parametrize(
    "schema",
    [
        {"allOf": [{"$ref": "#/$defs/bad"}]},
        {"anyOf": [{"$ref": "#/$defs/bad"}]},
        {"oneOf": [{"$ref": "#/$defs/bad"}]},
        {"prefixItems": [{"$ref": "#/$defs/bad"}]},
        {"not": {"$ref": "#/$defs/bad"}},
        {"if": {"$ref": "#/$defs/bad"}},
        {"then": {"$ref": "#/$defs/bad"}},
        {"else": {"$ref": "#/$defs/bad"}},
        {"contains": {"$ref": "#/$defs/bad"}},
        {"items": {"$ref": "#/$defs/bad"}},
        {"additionalProperties": {"$ref": "#/$defs/bad"}},
        {"propertyNames": {"$ref": "#/$defs/bad"}},
        {"unevaluatedProperties": {"$ref": "#/$defs/bad"}},
        {"unevaluatedItems": {"$ref": "#/$defs/bad"}},
        {"contentSchema": {"$ref": "#/$defs/bad"}},
        {"additionalItems": {"$ref": "#/$defs/bad"}},
        {"dependentSchemas": {"name": {"$ref": "#/$defs/bad"}}},
        {"patternProperties": {".*": {"$ref": "#/$defs/bad"}}},
        {"$defs": {"inner": {"$ref": "#/$defs/bad"}}},
    ],
)
def test_every_schema_keyword_validates_its_resolved_target(schema: Mapping[str, Any]) -> None:
    """A non-schema target is refused wherever a schema keyword carries the $ref."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["$defs"] = {"bad": 7}
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict):
        raise AssertionError("input schema is not an object")
    body.update(schema)
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize(
    ("ref", "definitions"),
    [(case[1], case[2]) for case in _ENCODED_POINTERS],
    ids=[case[0] for case in _ENCODED_POINTERS],
)
def test_percent_encoded_fragments_resolve_before_the_pointer(ref: str, definitions: Mapping[str, Any]) -> None:
    """VF-001 and the schema-shaped targets of VF-002.

    REM-0063-CYCLE10-REMAINING-CONTRACT-QUESTIONS A1: case ``encoded-slash``
    (``#%2F$defs/a%20b``) is refused. The other 18 cases stay accepted.
    Old expectation for ``encoded-slash``: the profile accepted the reference.
    ORACLE-CONFLICT A1 does not name this test.
    """
    if ref == "#%2F$defs/a%20b":
        profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
        with pytest.raises(profile.McpProfileError):
            _validate(_with_ref(ref, definitions))
        return
    _validate(_with_ref(ref, definitions))

@pytest.mark.parametrize(
    "kwargs",
    [
        {"arguments": None},
        {"arguments": []},
        {"arguments": True},
        {"arguments": "x"},
        {"arguments": b"x"},
        {"arguments": {1: "a"}},
        {"arguments": {"n": float("nan")}},
        {"arguments": {"n": float("inf")}},
        {"arguments": {"n": float("-inf")}},
        {"arguments": {"nested": [{"n": float("nan")}]}},
        {"arguments": {"note": "\ud800"}},
        {"tool_name": None},
        {"tool_name": ""},
        {"tool_name": 1},
        {"tool_name": True},
        {"registry": None},
        {"registry": {}},
        {"registry": object()},
    ],
)
def test_a_malformed_call_is_capability_denied(kwargs: Mapping[str, Any]) -> None:
    """Wrong types, non-finite numbers and a missing registry stay on the typed refusal."""
    mcp_call, registry = _registry()
    boundary = importlib.import_module("ocor_runtime.c2.mcp_boundary")
    payload: dict[str, Any] = {
        "tool_name": "get-vessel",
        "arguments": {"name": "Aurora"},
        "governed_context_ref": CONTEXT_REF,
        "registry": registry,
    }
    payload.update(kwargs)
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        with pytest.raises(mcp_call.McpCallError) as excinfo:
            entry(**payload)
        assert _reason(excinfo) == "CAPABILITY_DENIED"

@pytest.mark.parametrize("field,position,state", _cycle10_cross(
    _CYCLE10_FIELDS, ("const", "default", "examples"), ("valid", "invalid-schema", "non-schema"),
))
def test_cycle10_resolved_data_target_is_checked_as_a_schema(field: str, position: str, state: str) -> None:
    """P4: check_schema(root) alone cannot validate a target under instance data."""
    from jsonschema import Draft202012Validator

    target: Any = {"type": "object"} if state == "valid" else {"type": 17} if state == "invalid-schema" else 17
    schema: dict[str, Any] = {"type": "object"}
    if position == "examples":
        schema[position] = [{"target": target}]
        pointer = "#/examples/0/target"
    else:
        schema[position] = {"target": target}
        pointer = "#/" + position + "/target"
    schema["properties"] = {"entry": {"$ref": pointer}}
    Draft202012Validator.check_schema(schema)
    accepted, trace = _cycle10_standalone_oracle(schema, field)
    assert accepted == (state == "valid"), trace
    _cycle10_profile_expectation(schema, field, accepted)

@pytest.mark.parametrize("present", [False, True])
@pytest.mark.parametrize("mutation", [
    "original", "optional-pointer", "missing-anchor", "missing-dynamic-anchor",
    "transitive", "external", "regex", "minimum", "foreign-draft",
])
def test_cycle13_boundary_official_fixture(mutation: str, present: bool) -> None:
    from ocor_runtime.c1.mcp_profile import McpProfileError, validate_mcp_descriptor

    schema = _official_schema()
    tool = schema["$defs"]["Tool"]
    target = {"type": "string"}
    if mutation in ("optional-pointer", "missing-anchor", "external"):
        target = {"$ref": {
            "optional-pointer": "#/$defs/missing", "missing-anchor": "#missing",
            "external": "https://example.invalid/outside",
        }[mutation]}
    elif mutation == "missing-dynamic-anchor":
        target = {"$dynamicRef": "#missing"}
    elif mutation == "transitive":
        schema["$defs"]["Intermediate"] = {"$ref": "#/$defs/missing"}
        target = {"$ref": "#/$defs/Intermediate"}
    elif mutation == "regex":
        tool["patternProperties"] = {"[": {}}
    elif mutation == "minimum":
        tool["minLength"] = -1
    elif mutation == "foreign-draft":
        schema["$schema"] = "http://json-schema.org/draft-07/schema#"
    tool["properties"]["x-cycle13-probe"] = target
    document = _bare_descriptor()
    if present:
        document["tools"][0]["x-cycle13-probe"] = "present"
    if mutation == "original":
        validate_mcp_descriptor(document, schema, expected_revision=REVISION)
    else:
        with pytest.raises(McpProfileError) as rejected:
            validate_mcp_descriptor(document, schema, expected_revision=REVISION)
        assert str(rejected.value) == "official MCP schema fixture is not a JSON Schema"

@pytest.mark.parametrize(
    ("ref", "definitions", "reason"),
    [case[1:] for case in _PLANTED_MALFORMED_FRAGMENTS],
    ids=[case[0] for case in _PLANTED_MALFORMED_FRAGMENTS],
)
def test_a_planted_literal_key_does_not_admit_a_malformed_fragment(
    ref: str,
    definitions: Mapping[str, Any],
    reason: str,
) -> None:
    """Library-resolved spellings are accepted. The other rows stay refused."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref(ref, definitions)
    if ref in _PLANTED_LIBRARY_ACCEPTS:
        _validate(document)
        return
    with pytest.raises(profile.McpProfileError, match=reason):
        _validate(document)

@pytest.mark.parametrize("field,identifier,fragment", _cycle10_cross(
    _CYCLE10_FIELDS, ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"),
    ("#/$defs/private", "#/$defs/pri%76ate"),
))
def test_cycle10_preserves_existing_anchor_lookup_context(field: str, identifier: str, fragment: str) -> None:
    """P3: the instance-path library oracle preserves the existing crawl state.

    The broad static matrix oracle has a deliberately narrower domain. It must
    not replace the existing public anchor-context tests or their expectations.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    document = _cycle8_anchor_descriptor(field=field, identifier=identifier, placement="holder", fragment=fragment)
    body = document["tools"][0][field]
    registry = Registry().with_resource(body["$id"], DRAFT202012.create_resource(body))
    resolver = registry.resolver(body["$id"])
    validator = Draft202012Validator(body, _resolver=resolver)
    assert validator.is_valid({"n": 11})
    assert not validator.is_valid({"n": "bad"})
    _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("keyword", ["$defs", "definitions"])
@pytest.mark.parametrize("referenced", [False, True])
@pytest.mark.parametrize("deciding_target", [False, True])
def test_cycle13_context_definition_only(field: str, keyword: str, referenced: bool, deciding_target: bool) -> None:
    # Swap target availability between the uncrawled root and the resource
    # selected after anchor lookup. Only the deciding lookup may reject.
    root_has_x = deciding_target != referenced
    schema: dict[str, Any] = {"type": "object", "$id": _CYCLE13_ROOT_URI,
                              "$defs": {"x": {}} if root_has_x else {}}
    schema.setdefault(keyword, {})["subject"] = {"$anchor": "subject", "$ref": "#/$defs/x"}
    schema["allOf"] = [{"$id": _CYCLE13_ROOT_URI, "$defs": {} if root_has_x else {"x": {}}}]
    if referenced:
        schema["properties"] = {"used": {"$ref": "#subject"}}
    witness, misses = _cycle13_context_oracle(schema, field, [{"used": {}}, {}])
    assert witness == (referenced and not deciding_target)
    assert bool(misses) == (not deciding_target)
    if misses:
        assert {entry[0] for entry in misses} == {"reference" if referenced else "definition"}
    _cycle13_assert_delivery(schema, field, witness or bool(misses))

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("index", [0, 1])
@pytest.mark.parametrize("fragment", ["", "#"])
@pytest.mark.parametrize("origin", ["generated", "delivered"])
def test_cycle13_exact_fixed_base_collision(field, index, fragment, origin):
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema = {"type": "object", "properties": {
        "child": {"$id": f"urn:ocor:embedded-tool:{index}:{field}" + fragment, "type": "object"}
    }}
    message = "MCP schema base collides with a declared $id"
    if origin == "delivered":
        document = _cycle10_delivered(schema, field)
        if index:
            document["tools"].insert(0, {"name": "aaa-prefix", "inputSchema": {"type": "object"}})
        with pytest.raises(McpProfileError) as caught:
            _validate(document)
        assert str(caught.value) == message
    else:
        documents = copy.deepcopy(_fleet().oac_documents())
        if index:
            documents["module.yaml"]["definitions"].append(_contract("urn:ocor:contract:aaa-prefix"))
        with pytest.raises(C1Error) as rejected:
            _cycle10_generated(field, schema, documents=documents)
        diagnostic, = rejected.value.diagnostics
        assert (diagnostic.code, diagnostic.message) == (DiagnosticCode.TYPE_ERROR, message)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("form", ("anchor", "pointer"))
@pytest.mark.parametrize("chain", (26, 27, 28, 29))
def test_cycle13_exact_graph_depth(field, form, chain):
    from jsonschema import Draft202012Validator
    from ocor_runtime.c1 import mcp_profile as profile

    schema = _cycle12_depth_schema(form, chain, deep=4)
    Draft202012Validator.check_schema(schema)
    resolver = _cycle11_library_registry(schema, field).resolver(_cycle11_fixed_base(field))
    target = resolver.lookup(_cycle12_deep_reference(schema, 4)).contents
    assert target is schema["$defs"]["a"]
    # The independent count for this construction is four schema steps plus
    # one per 'not' on the target's chain. Both production paths must meet it.
    exceeded = chain + 4 > 32
    tree = profile._schema_tree(schema, _cycle11_fixed_base(field))
    if exceeded:
        with pytest.raises(profile.SchemaCalculationFailure) as bound:
            profile.assert_reference_path_bound(schema, resolver)
        assert (bound.value.code, bound.value.message) == ("BOUNDS", "MCP schema exceeds the revision bounds")
        with pytest.raises(profile.McpProfileError) as graph:
            profile._resolve_graph([(tree.root, profile._root_context(tree))])
        assert str(graph.value) == "MCP schema exceeds the revision bounds"
    else:
        profile.assert_reference_path_bound(schema, resolver)
        order, states = profile._resolve_graph([(tree.root, profile._root_context(tree))])
        profile._check_reached_schemas(order, states)

@pytest.mark.parametrize(
    ("label", "schema"),
    _CYCLE12_UNWALKABLE,
    ids=[item[0] for item in _CYCLE12_UNWALKABLE],
)
def test_cycle12_vf003_unwalkable_schema_resource_is_not_resolvable(
    label: str,
    schema: dict[str, Any],
) -> None:
    """A schema the pinned library cannot crawl is a typed TYPE_ERROR.

    The class is a scalar, a string or a list in a schema position, and a
    container of the wrong kind under a list or map keyword. ``properties:
    None`` and ``allOf: [None]`` stay on their existing diagnostics and are
    not in this class. On 49fc2d1adf0b every row is accepted.
    """
    del label
    with pytest.raises(C1Error, match="MCP schema resource is not resolvable") as caught:
        _cycle9_attach(schema)
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

@pytest.mark.parametrize("field,root,reference", _cycle10_cross(
    _CYCLE10_FIELDS, ("absent", "absolute-fragment", "empty-fragment"), ("#leaf", "#/$defs/leaf"),
))
def test_cycle10_oracle_accepts_the_root_fragment_positive_twin(field: str, root: str, reference: str) -> None:
    """Trailing-fragment controls also have terminating accepted instances."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    schema: dict[str, Any] = {"type": "object", "$defs": {"leaf": {"$anchor": "leaf", "type": "object"}}, "properties": {"entry": {"$ref": reference}}}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI + "#" if root == "absolute-fragment" else "#"
    base = _cycle10_base(schema, field)
    resolver = Registry().with_resource(base, DRAFT202012.create_resource(schema)).resolver(base)
    assert not list(Draft202012Validator(schema, _resolver=resolver).iter_errors({"entry": {}}))
    accepted, trace = _cycle10_standalone_oracle(schema, field)
    assert accepted, trace

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("form", ("anchor", "pointer"))
@pytest.mark.parametrize(("ref_depth", "chain"), ((31, 27), (32, 28), (33, 29)))
def test_cycle12_vf002_reference_path_depth_matches_the_shared_bound(
    field: str,
    form: str,
    ref_depth: int,
    chain: int,
) -> None:
    """VF-002: the shared bound accepts 31 and 32; the public document does not.

    The schema carries two ``$ref`` paths. ``properties.q`` is the shallow one.
    ``allOf`` nests four ``not`` keywords before the same reference. Reference
    depths 31 and 32 put the delivered document at JSON depth 36 and 37, so
    ``json_bounds`` refuses it. The test still records that
    ``assert_reference_path_bound`` accepts those depths. Depth 33 is refused
    by both. The profile graph is compared on the schema, not on the document.
    """
    from jsonschema import Draft202012Validator

    deep = 4
    schema = _cycle12_depth_schema(form, chain, deep=deep)
    shallow = schema["properties"]["q"]["$ref"]
    assert _cycle12_deep_reference(schema, deep) == shallow
    assert schema["allOf"][0] != schema["properties"]["q"]
    Draft202012Validator.check_schema(schema)
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    registry = _cycle11_library_registry(schema, field)
    try:
        profile.assert_reference_path_bound(schema, registry.resolver(_cycle11_fixed_base(field)))
    except profile.SchemaCalculationFailure as exc:
        assert "bounds" in str(exc)
        bound_accepts = False
    else:
        bound_accepts = True
    assert bound_accepts is (ref_depth <= 32), ref_depth
    with pytest.raises(profile.McpProfileError, match="exceeds the revision bounds"):
        _validate(_cycle11_deliver(schema, field))

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("form", ("anchor", "pointer"))
@pytest.mark.parametrize("chain", (26, 27, 28))
def test_cycle12_vf002_schema_graph_matches_the_shared_bound(
    field: str,
    form: str,
    chain: int,
) -> None:
    """The profile graph and the shared bound have the same outcome on the schema.

    Chains 26, 27 and 28 are reference depths 30, 31 and 32. The graph is
    ``_resolve_graph`` followed by ``_check_reached_schemas``, the same two
    calls the public descriptor path makes after ``json_bounds``. The
    comparison does not deliver a descriptor, so ``json_bounds`` is not the
    result. On 49fc2d1adf0b the six anchor cells still diverge.
    """
    schema = _cycle12_depth_schema(form, chain, deep=4)
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    base = _cycle11_fixed_base(field)
    registry = _cycle11_library_registry(schema, field)
    shared_refused = False
    try:
        profile.assert_reference_path_bound(schema, registry.resolver(base))
    except profile.SchemaCalculationFailure as exc:
        assert "bounds" in str(exc)
        shared_refused = True
    tree = profile._schema_tree(schema, base)
    graph_refused = False
    try:
        order, ref_states = profile._resolve_graph([(tree.root, profile._root_context(tree))])
        profile._check_reached_schemas(order, ref_states)
    except profile.McpProfileError as exc:
        assert "bounds" in str(exc)
        graph_refused = True
    assert graph_refused is shared_refused

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("mode,position", [("validate", "not"), ("keys", "allOf"), ("indexes", "then")])
@pytest.mark.parametrize("retain", [False, True])
def test_cycle13_evaluator_compiled_source(field, mode, position, retain):
    body = {"title": _CYCLE10_STATUS, "type": "string", "enum": ["ACTIVE", "LAID_UP"]}
    subject = {"$id": "https://evaluation.invalid/compiled", "$ref": _CYCLE10_STATUS}
    holder, instance = _cycle13_evaluator_carrier(mode, position, subject)
    source = {"type": "object", "properties": {"payload": holder}}
    if retain:
        source["properties"]["retain"] = {"$ref": _CYCLE10_STATUS}
    symbol = "#/$defs/" + _CYCLE10_TYPE_NAME
    expected_subject = dict(subject, **{"$ref": symbol, "$defs": {_CYCLE10_TYPE_NAME: body}})
    expected_holder, _ = _cycle13_evaluator_carrier(mode, position, expected_subject)
    expected = {"type": "object", "properties": {"payload": expected_holder}}
    if retain:
        expected["properties"]["retain"] = {"$ref": symbol}
        expected["$defs"] = {_CYCLE10_TYPE_NAME: body}
    missing, _ = _cycle13_evaluator_oracle(field, expected, expected_subject, True, instance)
    assert missing == ([] if retain else ["parent"])
    if missing:
        with pytest.raises(C1Error) as caught:
            _cycle10_generated(field, source)
        diagnostic, = caught.value.diagnostics
        assert (diagnostic.code, diagnostic.message) == (
            DiagnosticCode.UNRESOLVED_REFERENCE, "MCP $ref does not resolve in the descriptor"
        )
        return
    document, emitted, _ = _cycle10_generated(field, source)
    assert emitted == expected
    _validate(document)

@pytest.mark.parametrize("identifier", ["#", "", _CYCLE6_URI, "./root.json"])
@pytest.mark.parametrize("location", ["inputSchema", "outputSchema", "$defs"])
def test_cycle6_noop_id_empty_fragment_lands_on_the_parent_resource(
    identifier: str,
    location: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``#`` after a no-op ``$id`` is the resource the pinned libraries name.

    On inputSchema and outputSchema, and for an empty ``$id`` under ``$defs``,
    that resource is still the parent. The three ``$defs`` cases whose
    identifier is ``#``, the parent URI or ``./root.json`` are the A1 list:
    the same inputs, and the expectation is referencing 0.37.0 on the tool
    schema alone, which names the holder.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document, parent, holder = _cycle6_document(location, identifier, "#")
    realign = _cycle6_nested_realignment(location, identifier, "#")
    if realign:
        contents, error = _cycle6_schema_alone(document, "#")
        expected = holder
        unexpected = parent
    else:
        contents, error = _cycle6_lookup(parent, "#")
        expected = parent
        unexpected = holder
    assert error is None
    assert contents is expected
    assert holder is not parent
    seen: list[object] = []
    original = profile._require_schema

    def record(target: object) -> None:
        seen.append(target)
        original(target)

    monkeypatch.setattr(profile, "_require_schema", record)
    _validate(document)
    assert expected in seen, (identifier, location)
    assert unexpected not in seen, (identifier, location)

@pytest.mark.parametrize("slot", ("const", "default", "examples"))
@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
def test_cycle8_noop_id_missing_target_is_rejected_for_the_right_reason(
    slot: str,
    identifier: str,
) -> None:
    """A target present in neither resource fails with the resolution reason."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(
            _cycle8_noop_pointer_descriptor(
                field="inputSchema",
                slot=slot,
                identifier=identifier,
                placement="none",
                fragment="#/$defs/private",
            )
        )

@pytest.mark.parametrize("ref", _MALFORMED_FRAGMENTS)
def test_malformed_uri_fragments_fail_closed(ref: str) -> None:
    """VF-001: a malformed fragment is a typed refusal, not a literal key.

    These rows do not plant the undecoded token. A resolver that skips
    percent-decoding still refuses them, because the key is absent. The
    planted-key rows below are the members that fail only when the decoder
    is removed.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref(ref, {"a b": {"type": "string"}, "present": {"type": "string"}})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize(
    "target",
    [case[1] for case in _NON_SCHEMA_TARGETS],
    ids=[case[0] for case in _NON_SCHEMA_TARGETS],
)
def test_a_resolved_target_that_is_not_a_schema_fails_closed(target: object) -> None:
    """VF-002: number, string, null, array and a non-schema object are refused."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref("#/$defs/bad", {"bad": target})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize(
    "schema",
    [
        None,
        [],
        "Tool",
        True,
        {"$defs": 1},
        {"$defs": None},
        {"$defs": "Tool"},
        {"$defs": {"Tool": 1}},
        {"$defs": {"Tool": None}},
        {"$defs": {"Tool": "object"}},
        {"$defs": {"Tool": {"type": "not-a-type"}}},
    ],
)
def test_a_tampered_official_schema_fails_closed(schema: object) -> None:
    """A damaged official fixture is a typed profile error, never a library exception."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        profile.validate_mcp_descriptor(_bare_descriptor(), schema, expected_revision=REVISION)

@pytest.mark.parametrize(
    ("token", "key"),
    [case[1:] for case in _CYCLE3_BAD_POINTERS],
    ids=[case[0] for case in _CYCLE3_BAD_POINTERS],
)
def test_cycle3_a_bad_tilde_escape_is_rejected_before_substitution(token: str, key: str) -> None:
    """A literal ``~`` key that referencing resolves is accepted.

    ``~2/type`` still fails: the validator rejects the schema the pointer
    reaches. The 11 tokens and keys are unchanged.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    if "/" in token:
        document = _bare_descriptor()
        # Segment ``type`` lands on a schema when the bad escape is treated as a literal key.
        body = document["tools"][0]["inputSchema"]
        if not isinstance(body, dict):
            raise AssertionError("input schema is not an object")
        body["$defs"] = {key: {"type": {"type": "string"}}}
        body["properties"] = {"name": {"$ref": "#/$defs/" + token}}
    else:
        document = _with_ref("#/$defs/" + token, {key: {"type": "string"}})
    if token == "~2/type":
        with pytest.raises(profile.McpProfileError, match="not a JSON Schema 2020-12 schema"):
            _validate(document)
        return
    _validate(document)

@pytest.mark.parametrize(
    ("kwargs",),
    [
        ({"governed_context_ref": None},),
        ({},),
        ({"governed_context_ref": ""},),
        ({"governed_context_ref": "urn:sha256:" + "AB" * 32},),
        ({"governed_context_ref": "urn:sha256:" + "c" * 64},),
        ({"governed_context_ref": "urn:sha256:" + "a" * 63},),
        ({"governed_context_ref": "urn:sha256:" + "gg" * 32},),
        ({"governed_context_ref": "urn:sha256:\u00e9" + "ab" * 31},),
        ({"governed_context_ref": CONTEXT_REF, "arguments": {"governed_context_ref": CONTEXT_REF}},),
        ({"governed_context_ref": CONTEXT_REF, "arguments": {"nested": {"governed_context_ref": "x"}}},),
    ],
)
def test_a_call_without_a_usable_context_ref_is_capability_denied(kwargs: Mapping[str, Any]) -> None:
    mcp_call, registry = _registry()
    boundary = importlib.import_module("ocor_runtime.c2.mcp_boundary")
    payload: dict[str, Any] = {"tool_name": "get-vessel", "arguments": {"name": "Aurora"}, "registry": registry}
    payload.update(kwargs)
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        with pytest.raises(Exception) as excinfo:
            entry(**payload)
        assert _reason(excinfo) == "CAPABILITY_DENIED"

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("case_id", _CYCLE11_KEYWORD_CASES)
def test_cycle11_vf001_generator_refuses_profile_keyword_rules(
    field: str, case_id: str
) -> None:
    """VF-001: an emitted schema must fail the shared profile rule before artifacts return.

    The libraries accept the schema. The delivered twin already fails closed.
    The generator still returns the descriptor. Rule 3 is dialect 2020-12 and
    the refusal of ``$dynamicRef`` and ``$recursiveRef``.
    """
    schema, message = _cycle11_keyword_schema(case_id)
    _cycle11_library_accepts(schema, field)
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError) as delivered:
        _validate(_cycle11_deliver(schema, field))
    assert message in str(delivered.value)
    with pytest.raises(C1Error) as generated:
        _cycle11_generate(schema, field)
    assert message in str(generated.value)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("reference,expected", [
    ("#/$defs/okay", None),
    ("#/$defs/absent", "MCP $ref does not resolve in the descriptor"),
    ("#/const", "MCP $ref target is not a JSON Schema 2020-12 schema"),
    ("#/examples/00", "MCP $ref fragment is not a valid JSON Pointer"),
    ("https://example.invalid/elsewhere", "MCP $ref must be a same-document fragment"),
])
def test_cycle13_exact_reference_outcome(field, reference, expected):
    from jsonschema import Draft202012Validator
    from ocor_runtime.c1.mcp_profile import McpProfileError
    from referencing.exceptions import Unresolvable

    schema = {"type": "object", "properties": {"entry": {"$ref": reference}},
              "$defs": {"okay": {"type": "string"}}, "const": 7, "examples": [{"type": "number"}]}
    Draft202012Validator.check_schema(schema)
    resolve = _cycle11_library_registry(schema, field).resolver(_cycle11_fixed_base(field))
    if reference in {"#/$defs/absent", "https://example.invalid/elsewhere"}:
        with pytest.raises(Unresolvable):
            resolve.lookup(reference)
    else:
        target = resolve.lookup(reference).contents
        assert target == {"#/$defs/okay": {"type": "string"}, "#/const": 7,
                          "#/examples/00": {"type": "number"}}[reference]
    document = _cycle10_delivered(schema, field)
    if expected is None:
        _validate(document)
    else:
        with pytest.raises(McpProfileError) as caught:
            _validate(document)
        assert str(caught.value) == expected

@pytest.mark.parametrize("token", ("01", "007", "-1", "+1", "١"))
@pytest.mark.parametrize("parent", ("$defs", "properties"))
def test_cycle7_repair_numeric_object_members_still_resolve(token: str, parent: str) -> None:
    """P3: canonical-index syntax applies to an array parent, not to object names."""
    document = _bare_descriptor()
    tool_root: dict[str, Any] = {"type": "object"}
    if parent == "$defs":
        tool_root["$defs"] = {token: {"type": "integer"}}
        ref = _cycle7_repair_pointer("$defs", token)
    else:
        tool_root["$defs"] = {
            "holder": {"type": "object", "properties": {token: {"type": "integer"}}}
        }
        ref = _cycle7_repair_pointer("$defs", "holder", "properties", token)
    tool_root["properties"] = {"value": {"$ref": ref}}
    document["tools"][0]["inputSchema"] = tool_root
    _validate(document)

@pytest.mark.parametrize(
    "target",
    [case[1] for case in _CYCLE3_REACHED_TARGETS],
    ids=[case[0] for case in _CYCLE3_REACHED_TARGETS],
)
def test_cycle3_the_same_target_directly_in_defs_stays_rejected(target: object) -> None:
    """The five verdict targets, and the same class, stay rejected under ``$defs``."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        _validate(_cycle3_reached(target, location="defs"))

@pytest.mark.parametrize(
    "target",
    [case[1] for case in _CYCLE3_REACHED_TARGETS],
    ids=[case[0] for case in _CYCLE3_REACHED_TARGETS],
)
def test_cycle3_unreferenced_instance_data_stays_accepted(target: object) -> None:
    """No ``$ref`` lands on these values, so they are not schemas to resolve."""
    document = _bare_descriptor()
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict):
        raise AssertionError("input schema is not an object")
    body["$defs"] = {
        "holder": {
            "const": target,
            "default": copy.deepcopy(target),
            "enum": [copy.deepcopy(target)],
        }
    }
    _validate(document)

@pytest.mark.parametrize("identifier", _CYCLE7_REPAIR_BAD_IDS)
@pytest.mark.parametrize("slot", _CYCLE7_SLOTS)
def test_cycle7_repair_malformed_id_in_reached_instance_data_is_typed(
    identifier: str,
    slot: str,
) -> None:
    """P4: once a ``$ref`` reaches it, the malformed ``$id`` is a schema error."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    target = {"$id": identifier, "type": "object"}
    box = {"target": target}
    document["$defs"] = {"holder": {slot: [box] if slot == "examples" else box}}
    suffix = "/0" if slot == "examples" else ""
    document["tools"][0]["inputSchema"] = {
        "type": "object",
        "properties": {
            "value": {"$ref": f"#/$defs/holder/{slot}{suffix}/target"}
        },
    }
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("identifier", _CYCLE7_REPAIR_BAD_IDS)
@pytest.mark.parametrize("slot", _CYCLE7_SLOTS)
def test_cycle7_repair_malformed_id_in_unreferenced_instance_data_is_accepted(
    identifier: str,
    slot: str,
) -> None:
    """P4: instance data is not a schema resource merely because it has ``$id``.

    MCP-TOOL-SCHEMA-AUTONOMO: the holder sits in the tool schema ``$defs`` and
    its instance data is still not part of the schema tree.
    """
    document = _bare_descriptor()
    box = {"$id": identifier}
    document["tools"][0]["inputSchema"] = {
        "type": "object",
        "$defs": {
            "holder": {slot: [box] if slot == "examples" else box},
        },
    }
    _validate(document)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("depth", (32, 33))
@pytest.mark.parametrize("origin", _CYCLE10_ORIGINS)
def test_cycle10_final_depth_boundary(field: str, depth: int, origin: str) -> None:
    """Depth is measured on the emitted descriptor, never a pre-closure tree."""
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema: dict[str, Any] = {"type": "object", "properties": {"status": {"$ref": _CYCLE10_STATUS}}, "default": []}
    # Four JSON values enclose the root schema: descriptor, tools, tool, schema.
    nested: Any = 0
    for _ in range(depth - 5):
        nested = [nested]
    schema["default"] = nested
    if origin == "generated":
        if depth > 32:
            with pytest.raises(C1Error, match="exceeds the revision bounds"):
                _cycle10_generated(field, schema)
            return
        descriptor, _, _ = _cycle10_generated(field, schema)
    else:
        baseline, _, _ = _cycle10_generated(field, {"type": "object"})
        descriptor = copy.deepcopy(baseline)
        next(tool for tool in descriptor["tools"] if tool["name"] == "cycle10")[field] = {"type": "object", "default": nested}
    assert _cycle10_size(descriptor)[1] == depth
    if depth == 32:
        _validate(descriptor)
    else:
        with pytest.raises(McpProfileError, match="exceeds the revision bounds"):
            _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("nodes", (4096, 4097))
@pytest.mark.parametrize("origin", _CYCLE10_ORIGINS)
def test_cycle10_final_node_boundary(field: str, nodes: int, origin: str) -> None:
    """VF-002: count the final JSON including definitions added by closure."""
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema: dict[str, Any] = {"type": "object", "properties": {"status": {"$ref": _CYCLE10_STATUS}}, "examples": []}
    baseline, _, _ = _cycle10_generated(field, schema)
    count, _ = _cycle10_size(baseline)
    schema["examples"] = list(range(nodes - count))
    if origin == "generated":
        if nodes > 4096:
            with pytest.raises(C1Error, match="exceeds the revision bounds"):
                _cycle10_generated(field, schema)
            return
        descriptor, _, _ = _cycle10_generated(field, schema)
    else:
        descriptor = copy.deepcopy(baseline)
        next(tool for tool in descriptor["tools"] if tool["name"] == "cycle10")[field]["examples"] = schema["examples"]
    assert _cycle10_size(descriptor)[0] == nodes
    if nodes == 4096:
        _validate(descriptor)
    else:
        with pytest.raises(McpProfileError, match="exceeds the revision bounds"):
            _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("nodes", (4096, 4097))
@pytest.mark.parametrize("type_id", (_CYCLE10_STATUS, "urn:ocor:type:vessel"))
def test_cycle10_node_growth_from_reachable_types(field: str, nodes: int, type_id: str) -> None:
    """Direct and transitive IR type closure count towards the final limit."""
    schema = {"type": "object", "properties": {"value": {"$ref": type_id}}, "examples": []}
    fleet = _fleet()
    documents = copy.deepcopy(fleet.oac_documents())
    definitions = documents["module.yaml"]["definitions"]
    enum = next(item for item in definitions if item.get("type_id") == _CYCLE10_STATUS)
    baseline, _, _ = _cycle10_generated(field, schema, documents=documents)
    base_count = _cycle10_size(baseline)[0]
    original = list(enum["values"])
    enum["values"] = [*original, "CYCLE10_EXTRA"]
    one_more, _, _ = _cycle10_generated(field, schema, documents=documents)
    copies = _cycle10_size(one_more)[0] - base_count
    assert copies > 0
    added, remainder = divmod(nodes - base_count, copies)
    enum["values"] = [*original, *(f"CYCLE10_{index:04d}" for index in range(added))]
    schema["examples"] = list(range(remainder))
    if nodes > 4096:
        with pytest.raises(C1Error, match="exceeds the revision bounds"):
            _cycle10_generated(field, schema, documents=documents)
    else:
        descriptor, _, _ = _cycle10_generated(field, schema, documents=documents)
        assert _cycle10_size(descriptor)[0] == nodes
        _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize(
    ("label", "inner_id"),
    (("empty", ""), ("fragment", "#"), ("relative-name", "child.json"), ("no-rejoin", None)),
)
def test_cycle10_rejoined_resource_closure(field: str, label: str, inner_id: str | None) -> None:
    """A type reference on the boundary is closed on the library owner.

    When a descendant rejoins the boundary URI, ``$defs`` are written on
    the object ``lookup("#")`` returns, and the boundary is still scanned.
    Without that descendant the boundary itself owns the closure.
    """

    descriptor, body, _raw = _cycle10_generated(field, _cycle10_rejoin_source(inner_id))
    holder = body["properties"]["holder"]
    inner = holder["properties"]["inner"]
    if label == "no-rejoin":
        assert holder["$defs"][_CYCLE10_TYPE_NAME]["enum"] == ["ACTIVE", "LAID_UP"]
        assert "$defs" not in inner
    else:
        assert inner["$defs"][_CYCLE10_TYPE_NAME]["enum"] == ["ACTIVE", "LAID_UP"]
        assert "$defs" not in holder
    assert holder["properties"]["probe"]["$ref"] == "#/$defs/" + _CYCLE10_TYPE_NAME
    accepted, trace = _cycle10_standalone_oracle(body, field)
    assert accepted, (label, field, trace)
    _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize(("label", "ref", "key"), _CYCLE11_PLANTED)
def test_cycle11_vf002_planted_pointer_follows_the_libraries(
    field: str, label: str, ref: str, key: str
) -> None:
    """VF-002: a planted literal key follows referencing, including ``~2`` and loose percent forms.

    ``label`` keeps the parameter in the node id. No stricter rule without a
    contract source remains. The generated origin cannot carry these ``$ref``
    spellings: the contract symbol table rejects them before ``_mcp``.
    """
    del label
    from jsonschema import Draft202012Validator

    schema = {
        "type": "object",
        "properties": {"p": {"$ref": ref}},
        "$defs": {key: {"type": "string"}},
    }
    registry = _cycle11_library_accepts(schema, field)
    target = registry.resolver(_cycle11_fixed_base(field)).lookup(ref)
    assert target.contents == {"type": "string"}
    validator = Draft202012Validator(schema, registry=registry)
    assert list(validator.iter_errors({"p": "a"})) == []
    assert list(validator.iter_errors({"p": 1})) != []
    try:
        _validate(_cycle11_deliver(schema, field))
    except Exception as exc:
        profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
        if isinstance(exc, profile.McpProfileError):
            pytest.fail(f"profile refused a reference the libraries resolve: {exc}")
        raise

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("content", _CYCLE11_ADDITIONAL)
def test_cycle11_vf003_delivered_additional_items_follow_the_libraries(
    field: str, content: str
) -> None:
    """VF-003: ``additionalItems`` is not a 2020-12 keyword, so the profile does not index it."""
    schema = _cycle11_additional_schema(content)
    registry = _cycle11_library_accepts(schema, field)
    if content == "anchor":
        resolved = registry.resolver(_cycle11_fixed_base(field)).lookup("#x")
        assert resolved.contents == {"$anchor": "x", "type": "string"}
    try:
        _validate(_cycle11_deliver(schema, field))
    except Exception as exc:
        profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
        if isinstance(exc, profile.McpProfileError):
            pytest.fail(
                f"profile indexed additionalItems ({content}) against the libraries: {exc}"
            )
        raise

@pytest.mark.parametrize("location", ["const", "default"])
@pytest.mark.parametrize(
    "target",
    [True, {}, {"type": "integer"}, {"$schema": DRAFT_2020}],
    ids=["boolean", "empty-object", "integer-schema", "draft-2020-12"],
)
def test_cycle3_a_valid_schema_reached_through_instance_data_is_accepted(
    location: str,
    target: object,
) -> None:
    """Positive: a real schema read from ``const`` or ``default`` is in profile."""
    _validate(_cycle3_reached(target, location=location))

@pytest.mark.parametrize(
    ("token", "key"),
    [case[1:] for case in _CYCLE3_GOOD_POINTERS],
    ids=[case[0] for case in _CYCLE3_GOOD_POINTERS],
)
def test_cycle3_a_well_formed_tilde_escape_resolves_the_planted_key(token: str, key: str) -> None:
    """The three verdict positives and the other legal escapes still resolve."""
    _validate(_with_ref("#/$defs/" + token, {key: {"type": "string"}}))

@pytest.mark.parametrize("token", (" 1", "1 ", "1_0", "0_1", "+١", "", "00", "-1"))
def test_cycle7_repair_array_index_must_be_canonical(token: str) -> None:
    """P3: an array parent admits only ``0`` or an ASCII decimal without a leading zero."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _choices_descriptor()
    document["tools"][0]["inputSchema"]["properties"]["name"] = {
        "$ref": _cycle7_repair_pointer("$defs", "choices", "anyOf", token)
    }
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
@pytest.mark.parametrize("where", ("tool", "child"))
def test_cycle7_repair_noop_id_keeps_the_embedded_tool_resource(
    identifier: str,
    where: str,
) -> None:
    """P2: an ``$id`` that joins to the current URI does not start a new resource.

    ``""`` and ``#`` join to the tool schema resource and its ``$defs`` stay
    visible. An absolute or differently-joined identifier starts its own
    resource, which has no ``$defs`` and fails closed
    (MCP-TOOL-SCHEMA-AUTONOMO 2026-11-15). For ``where=tool`` the ``$ref``
    resolves inside the tool schema root for every identifier.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    local = {
        "type": "object",
        "$defs": {"part": {"type": "integer"}},
        "properties": {"value": {"$ref": "#/$defs/part"}},
    }
    if where == "tool":
        local["$id"] = identifier
        body = local
    else:
        body = {
            "type": "object",
            "$defs": local["$defs"],
            "properties": {
                "nested": {"type": "object", "$id": identifier, "$ref": "#/$defs/part"}
            },
        }
    document["tools"][0]["inputSchema"] = body
    if where == "child" and identifier not in ("", "#"):
        with pytest.raises(profile.McpProfileError, match="does not resolve"):
            _validate(document)
    else:
        _validate(document)

@pytest.mark.parametrize("identifier", ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json"))
@pytest.mark.parametrize("where", ("tool", "child"))
def test_cycle7_repair_noop_id_keeps_two_resource_ambiguity(
    identifier: str,
    where: str,
) -> None:
    """P2: two plain-name owners in the same resource stay ambiguous.

    The descriptor is no longer a fallback (MCP-TOOL-SCHEMA-AUTONOMO
    2026-11-15): only owners inside the tool schema tree collide. A
    differently-joined identifier that starts its own resource fails closed
    on the missing anchor instead.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    local = {
        "type": "object",
        "$defs": {
            "a": {"$anchor": "part", "type": "integer"},
            "b": {"$anchor": "part", "type": "string"},
        },
        "properties": {"value": {"$ref": "#part"}},
    }
    if where == "tool":
        local["$id"] = identifier
        body = local
        expected = "ambiguous"
    else:
        body = {
            "type": "object",
            "$defs": local["$defs"],
            "properties": {
                "nested": {"type": "object", "$id": identifier, "$ref": "#part"}
            },
        }
        expected = "ambiguous" if identifier in ("", "#") else "does not resolve"
    document["tools"][0]["inputSchema"] = body
    with pytest.raises(profile.McpProfileError, match=expected):
        _validate(document)

@pytest.mark.parametrize("direction", _CYCLE8_BRIDGE_DIRECTIONS)
@pytest.mark.parametrize("target", _CYCLE8_BRIDGE_TARGETS)
@pytest.mark.parametrize("field", _CYCLE8_BRIDGE_FIELDS)
def test_cycle8_descriptor_tool_bridge_is_rejected_in_both_directions(
    direction: str,
    field: str,
    target: str,
) -> None:
    """No ``$ref`` crosses the boundary between descriptor and tool schema.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the descriptor and every tool
    schema are autonomous resources; a descriptor ``$ref`` whose pointer
    enters a tool node does not resolve, and a tool ``$ref`` never sees
    descriptor definitions. MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE
    (2026-11-15): the descriptor planted by this test declares top-level
    ``$defs``, so the profile now refuses it with the typed top-level
    error before resolution (old expectation: ``does not resolve``). The
    library oracle still rejects both directions on the resource taken
    alone.
    """
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle8_bridge_document(
        direction=direction,
        field=field,
        target=target,
    )
    if direction == "descriptor_to_tool":
        pointer = (
            f"#/tools/0/{field}"
            if target == "root"
            else f"#/tools/0/{field}/properties/n"
        )
        pruned = {key: value for key, value in document.items() if key != "tools"}
        registry = Registry().with_resource(
            _CYCLE7_REPAIR_ROOT,
            DRAFT202012.create_resource(pruned),
        )
        with pytest.raises(Unresolvable):
            registry.resolver(_CYCLE7_REPAIR_ROOT).lookup(pointer)
    else:
        body = document["tools"][0][field]
        registry = Registry().with_resource(
            _CYCLE7_REPAIR_ROOT,
            DRAFT202012.create_resource(body),
        )
        with pytest.raises(Unresolvable):
            registry.resolver(_CYCLE7_REPAIR_ROOT).lookup("#/$defs/x")
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
@pytest.mark.parametrize("slot", _CYCLE9_SLOTS)
def test_cycle9_nested_id_closure_is_placed_on_that_resource(field: str, slot: str) -> None:
    """A nested ``$id`` keeps the closure of the references it alone resolves.

    Oracle: referencing 0.37.0 plus Draft202012Validator on the child
    resource. Eight cases (2 fields x 4 slots). The parent resource does
    not receive those definitions. A wrong enum is rejected and the
    governed value is accepted.
    """
    from referencing.exceptions import Unresolvable

    document, body = _cycle9_render(
        field,
        _cycle9_schema(slot, _CYCLE9_STATUS, nested_id=_CYCLE9_CHILD),
    )
    child = _cycle9_find(body, _CYCLE9_CHILD)
    assert child is not None
    assert set(child.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    assert _CYCLE9_STATUS_NAME not in body.get("$defs", {})
    _validate(document)
    _cycle9_enum_oracle(
        child,
        _CYCLE9_CHILD,
        {"status": "ACTIVE"},
        bad={"status": "WRONG"},
    )
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    root_uri = body["$id"] if isinstance(body.get("$id"), str) and body.get("$id") else "urn:ocor:probe:cycle9"
    root = Registry().with_resource(root_uri, DRAFT202012.create_resource(body))
    with pytest.raises(Unresolvable):
        root.resolver(root_uri).lookup(f"#/$defs/{_CYCLE9_STATUS_NAME}")

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
@pytest.mark.parametrize("slot", _CYCLE9_SLOTS)
def test_cycle9_plain_twin_keeps_the_closure_on_the_root(field: str, slot: str) -> None:
    """The same schema without a nested ``$id`` keeps the closure on the root.

    Eight twin cases. The profile accepts the descriptor. The wrong enum
    is rejected on the rendered schema and the governed value is accepted.
    """
    schema = _cycle9_schema(slot, _CYCLE9_STATUS, nested_id=None)
    document, body = _cycle9_render(field, schema)
    assert set(body.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    if slot == "properties":
        assert "$defs" not in body["properties"]["nested"]
    else:
        assert "$defs" not in body[slot][0]
    _validate(document)
    good = _cycle9_instance(slot, "ACTIVE", nested=False)
    bad = _cycle9_instance(slot, "WRONG", nested=False)
    uri = body["$id"] if isinstance(body.get("$id"), str) and body.get("$id") else "urn:ocor:probe:cycle9-plain"
    _cycle9_enum_oracle(body, uri, good, bad=bad)

@pytest.mark.parametrize("cause", [OverflowError, ZeroDivisionError, FloatingPointError])
@pytest.mark.parametrize("stage", ["fixture", "tool"])
def test_cycle13_arithmetic_error_ownership(monkeypatch, stage, cause):
    """The public boundary translates arithmetic failures at their owning stage."""
    from ocor_runtime.c1 import mcp_profile as profile

    fixture = _official_schema()
    document = _bare_descriptor()
    if stage == "fixture":
        def build(_snapshot):
            raise cause()
        monkeypatch.setattr(profile, "_official_tool_validator", build)
        expected = "official MCP schema fixture is not a JSON Schema"
    else:
        class FailingValidator:
            def iter_errors(self, instance):
                assert instance is document["tools"][0]
                raise cause()
        monkeypatch.setattr(profile, "_official_tool_validator", lambda _: (fixture, FailingValidator()))
        expected = "MCP tool 0 is not a Tool of the pinned revision: arithmetic evaluation failed"
    with pytest.raises(profile.McpProfileError) as rejected:
        profile.validate_mcp_descriptor(document, fixture, expected_revision=REVISION)
    assert str(rejected.value) == expected
    assert type(rejected.value.__cause__) is cause

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("mode,position", [("validate", "not"), ("keys", "dependentSchemas"), ("indexes", "then")])
def test_cycle13_evaluator_keeps_both_lookup_resolvers(field, mode, position):
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    def bridge(name):
        return {"$id": "https://evaluation.invalid/" + name, "$ref": "#/$defs/leaf", "$defs": {"leaf": {"title": name}}}

    subject = {"$id": "https://evaluation.invalid/subject", "$ref": "#/$defs/bridge", "$defs": {"bridge": bridge("inner")}}
    holder, instance = _cycle13_evaluator_carrier(mode, position, subject)
    schema = {"type": "object", "properties": {"payload": holder}, "$defs": {"bridge": bridge("outer")}}
    assert _cycle13_evaluator_oracle(field, schema, subject, True, instance) == ([], False)
    base = f"urn:ocor:embedded-tool:0:{field}"
    parent = Registry().with_resource(base, DRAFT202012.create_resource(schema)).resolver(base)
    child = parent.in_subresource(DRAFT202012.create_resource(subject))
    for context, title in ((parent, "outer"), (child, "inner")):
        resolved = context.lookup(subject["$ref"])
        leaf = resolved.resolver.lookup(resolved.contents["$ref"])
        assert leaf.contents == {"title": title}
    _cycle13_assert_delivery(schema, field, False)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("mode,position", [("validate", "not"), ("keys", "dependentSchemas"), ("indexes", "nested")])
def test_cycle13_evaluator_preserves_declared_parent_target(field, mode, position):
    # The only symbol occurrence is in the nested resource. It is evaluated
    # on the outer resource too. Both explicit declarations are used.
    subject = {"$id": "https://evaluation.invalid/subject", "$ref": "x", "$defs": {"x": {"title": "inner"}}}
    holder, instance = _cycle13_evaluator_carrier(mode, position, subject)
    schema = {"type": "object", "properties": {"payload": holder}, "$defs": {"x": {"title": "outer"}}}
    expect = copy.deepcopy(schema)
    subject["$ref"] = "#/$defs/x"
    missing, witness = _cycle13_evaluator_oracle(field, schema, subject, True, instance)
    assert (missing, witness) == ([], False)
    descriptor = _cycle13_restored(field, expect)
    emitted, = [tool[field] for tool in descriptor["tools"] if "payload" in tool[field].get("properties", {})]
    assert emitted == schema
    _validate(descriptor)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("mode", ["validate", "keys", "indexes"])
def test_cycle13_immutable_registry_visits(field, mode):
    """No-op indexing preserves a visit. The initial indexing is observable."""
    from dataclasses import replace
    from ocor_runtime.c1 import mcp_profile as profile

    base = _cycle11_fixed_base(field)
    leaf = {"type": "string", "$anchor": "text"}
    schema = {"type": "object", "$defs": {"leaf": leaf}, "$ref": "#/$defs/leaf"}
    tree = profile._schema_tree(schema, base)
    original = profile._root_context(tree)
    initial = original.registry
    indexed = initial.crawl()
    again = indexed.crawl()
    assert indexed is not again
    # Compare the pinned library's resource, anchor and pending inventories.
    assert indexed == again and initial != indexed
    contexts = [replace(original, resolver=r.resolver(base)) for r in (initial, indexed, again)]
    first, second, third = (profile._evaluator_state(schema, c, mode) for c in contexts)
    assert first != second
    assert second == third

    order, _ = profile._resolve_graph([(schema, c) for c in contexts])
    assert sum(node is schema for node, _ in order) == 2
    # Two static and two reference visits of the same leaf, one per snapshot.
    assert sum(node is leaf for node, _ in order) == 4

@pytest.mark.parametrize("identifier", _CYCLE7_REPAIR_BAD_IDS)
@pytest.mark.parametrize("where", ("root", "keyword"))
def test_cycle7_repair_malformed_schema_id_is_typed(identifier: str, where: str) -> None:
    """P4: a malformed ``$id`` at a schema position raises McpProfileError.

    MCP-TOOL-SCHEMA-AUTONOMO: both the root position and the keyword position
    are inside the autonomous tool schema.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    if where == "root":
        root: dict[str, Any] = {"$id": identifier, "type": "object"}
    else:
        root = {
            "$id": _CYCLE7_REPAIR_ROOT,
            "type": "object",
            "$defs": {"bad": {"$id": identifier, "type": "object"}},
        }
    document["tools"][0]["inputSchema"] = root
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
@pytest.mark.parametrize("identifier", _CYCLE9_NOOP_IDS)
def test_cycle9_an_id_that_joins_the_current_resource_keeps_the_root_closure(
    field: str,
    identifier: str,
) -> None:
    """``#``, a same-URI relative and the root URI do not start a resource.

    The closure stays on the root. referencing 0.37.0 and
    Draft202012Validator accept the governed value and reject a wrong enum.
    Six cases, two fields by three identifiers.
    """
    document, body = _cycle9_render(field, _cycle9_noop_schema(identifier))
    assert set(body.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    nested = body["properties"]["n"]
    assert "$defs" not in nested
    _validate(document)
    uri = body["$id"] if isinstance(body.get("$id"), str) else _CYCLE9_ROOT
    _cycle9_enum_oracle(body, uri, {"n": {"status": "ACTIVE"}}, bad={"n": {"status": "WRONG"}})

@pytest.mark.parametrize("document", [None, [], "descriptor", True, 1])
def test_a_descriptor_of_the_wrong_type_fails_closed(document: object) -> None:
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=REVISION)

@pytest.mark.parametrize("dialect", [[], {}, 1, True, None])
def test_a_malformed_schema_dialect_is_a_profile_error(dialect: object) -> None:
    """VF-002: a dialect that is not the 2020-12 string is a typed refusal, never TypeError."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"]["$schema"] = dialect
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize(
    "schema",
    (
        {"type": "object", "additionalProperties": False},
        {"type": "array", "items": False},
        {"allOf": [True], "type": "object"},
        {"type": "object", "properties": {"p": False}},
        {"not": False, "type": "object"},
    ),
    ids=("additionalProperties", "items", "allOf", "property", "not"),
)
def test_cycle12_vf003_boolean_schemas_stay_accepted(schema: dict[str, Any]) -> None:
    """A boolean schema is a schema. The library crawls it and the generator accepts it."""
    _cycle9_attach(schema)

@pytest.mark.parametrize("index", ["00", "01", "-1", "11", "\u0661"])
def test_json_pointer_rejects_a_non_canonical_array_index(index: str) -> None:
    """VF-001: leading zeros, a missing index, a sign and a non-ASCII digit stay closed."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _choices_descriptor()
    document["tools"][0]["inputSchema"]["properties"]["name"] = {
        "$ref": f"#/$defs/choices/anyOf/{index}"
    }
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("index", ["0", "1", "2", "9", "10"])
def test_json_pointer_resolves_a_single_digit_array_index(index: str) -> None:
    """VF-001: ASCII indexes 0-9 and a two-digit index resolve when the target exists."""
    document = _choices_descriptor()
    document["tools"][0]["inputSchema"]["properties"]["name"] = {
        "$ref": f"#/$defs/choices/anyOf/{index}"
    }
    _validate(document)

@pytest.mark.parametrize("tools", [None, {}, "tools", True, 1])
def test_tools_of_the_wrong_type_fail_closed(tools: object) -> None:
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["tools"] = tools
    with pytest.raises(profile.McpProfileError):
        profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=REVISION)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("depth", (32, 33))
def test_cycle10_depth_growth_from_reachable_types(field: str, depth: int) -> None:
    """The deepest resource's newly attached $defs can cross the depth limit."""
    source: dict[str, Any] = {"$id": _CYCLE10_CHILD_URI, "type": "object", "properties": {"status": {"$ref": _CYCLE10_STATUS}}}
    expected: dict[str, Any] = {
        "$id": _CYCLE10_CHILD_URI, "type": "object",
        "properties": {"status": {"$ref": "#/$defs/" + _CYCLE10_TYPE_NAME}},
        "$defs": {_CYCLE10_TYPE_NAME: {"title": _CYCLE10_STATUS, "type": "string", "enum": ["ACTIVE", "LAID_UP"]}},
    }
    while _cycle10_size(expected)[1] + 3 < depth:
        remaining = depth - _cycle10_size(expected)[1] - 3
        if remaining >= 2:
            source = {"type": "object", "properties": {"child": source}}
            expected = {"type": "object", "properties": {"child": expected}}
        else:
            source = {"type": "object", "not": source}
            expected = {"type": "object", "not": expected}
    assert _cycle10_size(expected)[1] + 3 == depth
    if depth > 32:
        with pytest.raises(C1Error, match="exceeds the revision bounds"):
            _cycle10_generated(field, source)
    else:
        descriptor, body, _ = _cycle10_generated(field, source)
        assert body == expected
        assert _cycle10_size(descriptor)[1] == depth
        _validate(descriptor)

@pytest.mark.parametrize("field,origin", _cycle10_cross(_CYCLE10_FIELDS, _CYCLE10_ORIGINS))
def test_cycle10_fixed_base_collision_for_both_public_origins(field: str, origin: str) -> None:
    """B1 decision: the producer must refuse before returning an invalid tool."""
    schema = {"type": "object", "properties": {"collision": {"$id": f"urn:ocor:embedded-tool:0:{field}", "type": "integer"}}}
    if origin == "generated":
        with pytest.raises(C1Error, match=r"(collision|collides)") as caught:
            _cycle10_generated(field, schema)
        assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR
    else:
        _cycle10_profile_expectation(schema, field, False, reason=r"(collision|collides)")

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("content", _CYCLE11_GENERATED_ADDITIONAL)
def test_cycle11_vf003_generated_additional_items_follow_the_libraries(
    field: str, content: str
) -> None:
    """VF-003: the generator uses the same enumeration and emits what the libraries accept."""
    schema = _cycle11_additional_schema(content)
    _cycle11_library_accepts(schema, field)
    try:
        document = _cycle11_generate(schema, field)
    except C1Error as exc:
        pytest.fail(f"generator refused additionalItems {content}: {exc}")
    _validate(document)

@pytest.mark.parametrize("container", _CYCLE11_CONTAINERS)
@pytest.mark.parametrize("sibling", _CYCLE11_SIBLINGS)
def test_cycle11_vf008_unreachable_user_definition_is_omitted(
    container: str, sibling: str
) -> None:
    """VF-008: an unreachable user definition is omitted, including a resource under a non-resource."""
    schema = _cycle11_unreachable_schema(container, sibling)
    document = _cycle11_generate(schema, "inputSchema")
    emitted = document["tools"][0]["inputSchema"]
    assert "unused" not in _cycle11_def_names(emitted)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("order", _CYCLE12_ORDERS)
def test_cycle12_vf001_canonical_index_beside_a_loose_segment_stays_accepted(
    field: str,
    order: str,
) -> None:
    """A pointer whose every array index is canonical is not a rule-4 refusal."""
    schema = _cycle12_index_schema("2", "%ZZ", order)
    target = _cycle12_library_target(schema, field)
    assert isinstance(target, dict)
    _validate(_cycle11_deliver(schema, field))

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("form", ("anchor", "pointer"))
def test_cycle12_vf002_public_acceptance_stops_at_reference_depth_27(
    field: str,
    form: str,
) -> None:
    """Chain 23 is the deepest public acceptance of this family.

    The document is JSON depth 32. Anchor and pointer are accepted, and the
    reference depth is 27. It does not stand in for depths 31 and 32.
    """
    schema = _cycle12_depth_schema(form, 23, deep=4)
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    registry = _cycle11_library_registry(schema, field)
    profile.assert_reference_path_bound(schema, registry.resolver(_cycle11_fixed_base(field)))
    _validate(_cycle11_deliver(schema, field))

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
@pytest.mark.parametrize("present", [False, True])
def test_cycle13_optional_child_progress_witness(field, present):
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    # Follow a child-consuming recursion on two finite witnesses. The oracle
    # counts the member steps independently of OCOR before the real evaluation.
    instance = {"entry": {"entry": {}}} if present else {}
    schema = {"type": "object", "properties": {"entry": {"$ref": "#"}}}
    base = _cycle11_fixed_base(field)
    resolver = Registry().with_resource(base, DRAFT202012.create_resource(schema)).resolver(base)
    cursor = instance
    depth = 0
    while "entry" in cursor:
        cursor = cursor["entry"]
        assert resolver.lookup(schema["properties"]["entry"]["$ref"]).contents is schema
        depth += 1
    assert depth == (2 if present else 0)
    assert list(Draft202012Validator(schema, _resolver=resolver).iter_errors(instance)) == []
    _validate(_cycle10_delivered(schema, field))

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
@pytest.mark.parametrize("keyword,refused", [("allOf", True), ("properties", False)])
def test_cycle13_reindexed_progress_edges(field, keyword, refused):
    """The graph classification is invariant under an empty library crawl."""
    from dataclasses import replace
    from ocor_runtime.c1 import mcp_profile as profile

    node = {"type": "object"}
    base = _cycle11_fixed_base(field)
    original = profile._root_context(profile._schema_tree(node, base))
    snapshot = original.registry.crawl()
    states = [profile._evaluator_state(node, replace(original, resolver=r.resolver(base)), "validate")
              for r in (snapshot, snapshot.crawl())]
    edges = {states[1]: [], states[0]: [(states[1], keyword)]}
    if refused:
        with pytest.raises(profile.McpProfileError) as rejected:
            profile._require_evaluation_progress(states[0], edges)
        assert str(rejected.value) == "MCP schema contains a non-progressing evaluation cycle"
    else:
        profile._require_evaluation_progress(states[0], edges)

@pytest.mark.parametrize("location", _CYCLE5_LOCATIONS)
def test_cycle5_empty_fragment_on_an_id_resource_ignores_a_non_schema_sibling(
    location: str,
) -> None:
    """``#`` on an ``$id`` resource stays that resource when the descriptor is not a schema.

    RED fingerprint of VF-001 before the empty-pointer repair: the profile
    checks the descriptor, and ``$defs.unreferenced = 7`` makes that check fail.
    referencing 0.37.0 and Draft202012Validator accept the resource itself.
    """
    document = _cycle5_document("matrix", location, True, 7, "#")
    schema = _cycle5_placed(document, location)
    _cycle5_counterproof(schema, "#")
    contents, error = _cycle5_lookup(schema, "#")
    assert error is None
    _cycle5_expect_target(contents, "#", with_id=True)
    _validate(document)

@pytest.mark.parametrize("holder_id", _CYCLE6_P2_HOLDERS)
def test_cycle6_a_different_inner_id_does_not_see_the_holder_definitions(
    holder_id: str,
) -> None:
    """An inner URI that really differs stays its own resource and fails closed."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle6_p2_document(
        holder_id,
        "https://example.invalid/elsewhere.json",
        "#/$defs/part",
    )
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

@pytest.mark.parametrize("member_order", ("a_first", "b_first"))
@pytest.mark.parametrize("defs_order", ("defs_first", "props_first"))
def test_cycle8_pointer_and_anchor_paths_are_each_resolved(
    defs_order: str,
    member_order: str,
) -> None:
    """P1: every path a reference reaches resolves, in any member order.

    The same ``$id``-less holder is reached by a JSON Pointer and by an
    anchor. The pointer path keeps the tree registry (the pointer does not
    start a subresource), where ``#/$defs/x`` does not resolve; the anchor
    path keeps the crawl state referencing 0.37.0 returns, where the holder
    owns the base URI and the fragment resolves. The library rejects the
    pointer path (``_WrappedReferencingError``), so the profile must reject
    the descriptor with the typed resolution error, and neither the order
    of the ``$defs`` member nor the order of the two properties may change
    the outcome (the pre-fix profile accepted ``b`` before ``a`` with
    ``$defs`` last, because the first context to reach the holder won).
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    holder: dict[str, Any] = {
        "$id": "#",
        "$anchor": "hold",
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/x"}},
        "$defs": {"x": {"type": "integer"}},
    }
    body: dict[str, Any] = {"type": "object"}
    pointer_member = ("a", {"$ref": "#/$defs/h"})
    anchor_member = ("b", {"$ref": "#hold"})
    members = (
        [pointer_member, anchor_member]
        if member_order == "a_first"
        else [anchor_member, pointer_member]
    )
    properties = dict(members)
    if defs_order == "defs_first":
        body["$defs"] = {"h": holder}
        body["properties"] = properties
    else:
        body["properties"] = properties
        body["$defs"] = {"h": holder}
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["tools"][0]["inputSchema"] = body
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    validator = Draft202012Validator(
        body,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    with pytest.raises(_WrappedReferencingError):
        validator.is_valid({"a": {"n": 1}})
    assert validator.is_valid({"b": {"n": 1}})
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

@pytest.mark.parametrize("arrangement", ("two_tools", "in_out"))
@pytest.mark.parametrize("placement", ("first", "second"))
def test_cycle8_repeated_nested_id_resolves_in_the_current_tree(
    arrangement: str,
    placement: str,
) -> None:
    """Two trees sharing one nested ``$id`` stay separate resources."""
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    first, second = _cycle8_repeated_id_bodies(placement=placement)
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    if arrangement == "two_tools":
        document["tools"] = [
            {"name": "t0", "inputSchema": first, "outputSchema": {"type": "object"}},
            {"name": "t1", "inputSchema": second, "outputSchema": {"type": "object"}},
        ]
    else:
        document["tools"] = [
            {"name": "t0", "inputSchema": first, "outputSchema": second},
        ]
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(first),
    )
    validator = Draft202012Validator(
        first,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    if placement == "first":
        assert validator.is_valid({"a": {"n": 11}})
        assert not validator.is_valid({"a": {"n": "bad"}})
        _validate(document)
    else:
        with pytest.raises(_WrappedReferencingError):
            list(validator.iter_errors({"a": {"n": 11}}))
        with pytest.raises(profile.McpProfileError, match="does not resolve"):
            _validate(document)

@pytest.mark.parametrize("field", _CYCLE8_URI_COLLISION_FIELDS)
@pytest.mark.parametrize("mode", _CYCLE8_URI_COLLISION_MODES)
def test_cycle8_synthetic_uri_avoids_declared_id_collisions(
    field: str,
    mode: str,
) -> None:
    """Both modes refuse the fixed base before lookup.

    REM-0063-CYCLE10-ORACLE-CONFLICT B1. The name, the field and mode
    parameters and the four cases stay. The fixture is unchanged. Old
    expectation: mode ``resolvable`` was accepted because a suffix avoided
    the collision, and the other mode failed with ``does not resolve``.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle8_uri_collision_document(field=field, mode=mode)
    with pytest.raises(profile.McpProfileError, match=r"collid"):
        _validate(document)

@pytest.mark.parametrize("properties", ["nope", ["name"], True, None])
def test_input_schema_properties_of_the_wrong_type_fail_closed(properties: object) -> None:
    """Point 1(a): inputSchema is a JSON Schema 2020-12 schema, not only a Tool-shaped object."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = {"type": "object", "properties": properties}
    with pytest.raises(profile.McpProfileError):
        profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=REVISION)

@pytest.mark.parametrize("properties", ["nope", ["name"], True, None])
def test_output_schema_properties_of_the_wrong_type_fail_closed(properties: object) -> None:
    """Point 1(a) applies to outputSchema as well as inputSchema."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["tools"][0]["outputSchema"] = {"type": "object", "properties": properties}
    with pytest.raises(profile.McpProfileError):
        profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=REVISION)

@pytest.mark.parametrize("location", ["inputSchema", "outputSchema", "$defs"])
def test_cycle6_hash_id_does_not_hide_a_non_schema_current_resource(
    location: str,
) -> None:
    """``$id`` ``#`` keeps the tool schema resource; a non-schema on it is refused.

    MCP-TOOL-SCHEMA-AUTONOMO: the descriptor is not a schema tree, so the
    non-schema sibling that used to sit on the descriptor now sits on the tool
    schema root. referencing 0.37.0 resolves ``#`` to that root.
    Draft202012Validator.check_schema rejects it, and so must the profile:
    the ``$id`` of ``#`` does not hide the invalid current resource.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle6_descriptor()
    child: dict[str, Any] = {
        "$id": "#",
        "type": "object",
        "properties": {"tail": {"$ref": "#"}},
    }
    if location == "$defs":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "$defs": {"child": child, "not_schema": 7},
        }
        root = document["tools"][0]["inputSchema"]
    else:
        child["$defs"] = {"not_schema": 7}
        document["tools"][0][location] = child
        root = child
    if not isinstance(root, dict):
        raise AssertionError("tool schema is not an object")
    resource = Resource.from_contents(root, DRAFT202012)
    resolver = Registry().with_resource(_CYCLE6_URI, resource).resolver(_CYCLE6_URI)
    if location == "$defs":
        entered = resolver.lookup("#/$defs/child").resolver
    else:
        entered = resolver.in_subresource(Resource.from_contents(child, DRAFT202012))
    resolved = entered.lookup("#").contents
    assert resolved is root
    with pytest.raises(SchemaError):
        Draft202012Validator.check_schema(resolved)
    with pytest.raises(profile.McpProfileError, match="target is not a JSON Schema"):
        _validate(document)

@pytest.mark.parametrize("slot", _CYCLE7_SLOTS)
def test_cycle7_empty_pointer_after_crossing_resource_ignores_outer_poison(
    slot: str,
) -> None:
    """``#`` after a pointer crossing an ``$id`` uses the nested resource.

    MCP-TOOL-SCHEMA-AUTONOMO: the poisoned sibling lives in the same autonomous
    tool schema, so the whole-schema check refuses it. The library oracle still
    shows that the ``#`` after the crossing selects the nested resource.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    target = {
        "type": "object",
        "properties": {"value": {"$ref": "#"}},
    }
    box = {"target": target}
    holder = {
        "$id": "child.json",
        "type": "object",
        slot: [box] if slot == "examples" else box,
    }
    root = {
        "$id": _CYCLE7_BASE,
        "type": "object",
        "$defs": {
            "holder": holder,
            "outer_poison": {"type": "not-a-type"},
        },
        "$ref": _cycle7_holder_pointer(slot),
    }
    document["tools"][0]["inputSchema"] = root
    resource = DRAFT202012.create_resource(root)
    reached = Registry().with_resource(_CYCLE7_BASE, resource).resolver(_CYCLE7_BASE).lookup(
        _cycle7_holder_pointer(slot)
    )
    assert reached.resolver.lookup("#").contents is holder
    Draft202012Validator.check_schema(holder)
    with pytest.raises(
        profile.McpProfileError,
        match=r"MCP tool \d+ inputSchema is not a JSON Schema",
    ):
        _validate(document)

@pytest.mark.parametrize("properties", ["nope", ["name"], True])
def test_projection_rejects_properties_that_are_not_an_object(properties: object) -> None:
    """The generator projection checks the properties type before it removes the transport field."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {"type": "object", "properties": properties}
    with pytest.raises(profile.McpProfileError):
        profile.without_context_overwrite(schema)

@pytest.mark.parametrize("required", ["name", True, b"name"])
def test_projection_rejects_required_that_is_not_a_list(required: object) -> None:
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {"type": "object", "properties": {"name": {"type": "string"}}, "required": required}
    with pytest.raises(profile.McpProfileError):
        profile.without_context_overwrite(schema)

@pytest.mark.parametrize("keyword", ["$dynamicRef", "$recursiveRef"])
def test_a_dynamic_reference_keyword_is_rejected(keyword: str) -> None:
    """VF-002: a real dynamic-reference keyword is still a profile error."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"]["properties"]["name"] = {keyword: "#/$defs/missing"}
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("ref", ["", "#/"])
def test_an_empty_ref_or_an_empty_pointer_token_fails_closed(ref: str) -> None:
    """An empty ref is not a fragment. An empty pointer token does not resolve."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref(ref, {"present": {"type": "string"}})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
def test_cycle10_fixed_base_collision_is_a_typed_refusal(field: str) -> None:
    """Generator decision point 2: the fixed URI cannot match a declared $id.

    Existing cycle-8 suffix-selection assertions are left unchanged in phase
    A. Their conflict with this prescribed refusal is an open contract question.
    """
    from ocor_runtime.c1.mcp_profile import McpProfileError

    schema = {"type": "object", "$defs": {"collision": {"$id": f"urn:ocor:embedded-tool:0:{field}", "type": "integer"}}}
    with pytest.raises(McpProfileError):
        _validate(_cycle10_delivered(schema, field))

@pytest.mark.parametrize("count", (16, 20))
def test_cycle10_type_chain_bound_matches_profile(count: int) -> None:
    """A chain of named types is not a generator-only depth limit.

    The public renderer emits the chain. The profile accepts that descriptor.
    Static depth past 32 stays refused by the existing depth-boundary tests.
    """

    schema = {"type": "object", "properties": {"first": {"$ref": "urn:ocor:type:chain-00"}}}
    descriptor, body, _raw = _cycle10_generated(
        "outputSchema", schema, documents=_cycle10_chain_documents(count),
    )
    assert len(body["$defs"]) == count + 1
    _validate(descriptor)

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
def test_cycle11_vf003_items_remain_indexed(field: str) -> None:
    """Negative: ``items`` is a real keyword, so an unresolvable ref there stays refused."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {"type": "array", "items": {"$ref": "#/$defs/missing"}}
    with pytest.raises(profile.McpProfileError):
        _validate(_cycle11_deliver(schema, field))

@pytest.mark.parametrize("field", _CYCLE10_FIELDS)
def test_cycle12_vf001_noncanonical_index_with_a_canonical_segment_is_refused(
    field: str,
) -> None:
    """The same index is already refused when the other segment does not bail the decoder."""
    schema = _cycle12_index_schema("02", "k", "index-first")
    # ``k`` is canonical. The strict decoder does not return early, so rule 4
    # already refuses ``02``. The libraries still resolve the pointer.
    registry = _cycle11_library_accepts(schema, field)
    resolved = registry.resolver(_cycle11_fixed_base(field)).lookup("#/prefixItems/02/$defs/k")
    assert resolved.contents == {"type": "integer"}
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError, match=re.escape(_CYCLE12_RULE4)):
        _validate(_cycle11_deliver(schema, field))

@pytest.mark.parametrize("suffix", ["", "example"])
def test_cycle13_boundary_derived_name(suffix: str) -> None:
    source = _with_contracts(_contract("urn:ocor:contract:" + suffix))
    if suffix:
        document, _ = _descriptor(source)
        assert suffix in [tool["name"] for tool in document["tools"]]
        _validate(document)
    else:
        with pytest.raises(C1Error) as rejected:
            _descriptor(source)
        diagnostic, = rejected.value.diagnostics
        assert (diagnostic.code, diagnostic.message) == (
            DiagnosticCode.TYPE_ERROR, "MCP tool name must be a non-empty string"
        )

@pytest.mark.parametrize("value,accepted", [(4, True), (3, False)])
def test_cycle13_tool_arithmetic_predicate(value, accepted):
    from jsonschema import Draft202012Validator
    from ocor_runtime.c1 import mcp_profile as profile

    fixture = _official_schema()
    pair = {"type": "integer", "multipleOf": 2}
    fixture["$defs"]["Tool"]["properties"]["x-pair"] = pair
    document = _bare_descriptor()
    document["tools"][0]["x-pair"] = value
    assert Draft202012Validator(pair).is_valid(value) is accepted
    if accepted:
        profile.validate_mcp_descriptor(document, fixture, expected_revision=REVISION)
    else:
        with pytest.raises(profile.McpProfileError) as rejected:
            profile.validate_mcp_descriptor(document, fixture, expected_revision=REVISION)
        assert str(rejected.value) == "MCP tool 0 is not a Tool of the pinned revision: 3 is not a multiple of 2"

@pytest.mark.parametrize("location", ["const", "default"])
def test_cycle3_a_local_ref_inside_instance_data_resolves(location: str) -> None:
    """A reached schema may itself point at a local schema. That hop is checked.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the local schema lives inside the
    tool schema, the only resource the reached ``$ref`` can resolve.
    """
    document = _cycle3_reached({"$ref": "#/$defs/good"}, location=location)
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict) or not isinstance(body["$defs"], dict):
        raise AssertionError("input schema $defs is not an object")
    body["$defs"]["good"] = {"type": "string"}
    _validate(document)
    nested = _cycle3_reached(
        {"properties": {"name": {"$ref": "#/$defs/good"}}},
        location=location,
    )
    nested_body = nested["tools"][0]["inputSchema"]
    if not isinstance(nested_body, dict) or not isinstance(nested_body["$defs"], dict):
        raise AssertionError("input schema $defs is not an object")
    nested_body["$defs"]["good"] = {"type": "string"}
    _validate(nested)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_a_document_pointer_still_resolves_beside_a_local_definition(field: str) -> None:
    """A tool-schema ref to descriptor ``$defs`` is refused: schemas are autonomous.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the descriptor has no resolution
    tree and a descriptor that declares top-level ``$defs`` is a typed
    refusal, so the old acceptance is the new refusal.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"other": {"type": "string"}},
        "properties": {"x": {"$ref": "#/$defs/part"}},
    }
    document = _cycle4_embedded_tool(schema, field=field)
    document["$defs"] = {"part": {"type": "integer"}}
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_a_local_pointer_in_the_tool_schema_resolves(field: str) -> None:
    """``#/$defs/part`` inside the tool schema is that schema's own definition."""
    schema = {
        "type": "object",
        "$defs": {"part": {"type": "integer"}},
        "properties": {"x": {"$ref": "#/$defs/part"}},
    }
    document = _cycle4_embedded_tool(schema, field=field)
    standalone = document["tools"][0][field]
    if not isinstance(standalone, Mapping):
        raise AssertionError("tool schema is not an object")
    _assert_standalone_integer(standalone)
    _validate(document)

@pytest.mark.parametrize("keyword", ["$anchor", "$dynamicAnchor"])
def test_cycle4_a_percent_encoded_tool_schema_anchor_is_decoded(keyword: str) -> None:
    """``#p%61rt`` inside the tool schema is refused for both anchor keywords.

    REM-0063-CYCLE10-ORACLE-CONFLICT A1. Old expectation: acceptance after
    decoding, for ``$anchor`` and ``$dynamicAnchor``.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"part": {keyword: "part", "type": "integer"}},
        "properties": {"x": {"$ref": "#p%61rt"}},
    }
    with pytest.raises(profile.McpProfileError):
        _validate(_cycle4_embedded_tool(schema))

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_a_pointer_in_both_the_tool_schema_and_the_document_is_ambiguous(field: str) -> None:
    """The removed document/tool ambiguity check is superseded by the typed refusal."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"part": {"type": "string"}},
        "properties": {"x": {"$ref": "#/$defs/part"}},
    }
    document = _cycle4_embedded_tool(schema, field=field)
    document["$defs"] = {"part": {"type": "integer"}}
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_a_tool_schema_anchor_duplicated_on_the_document_is_ambiguous(field: str) -> None:
    """Descriptor ``$defs`` beside a tool anchor are refused as top-level defs."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"two": {"$anchor": "part", "type": "string"}},
        "properties": {"x": {"$ref": "#part"}},
    }
    document = _cycle4_embedded_tool(schema, field=field)
    document["$defs"] = {"one": {"$anchor": "part", "type": "integer"}}
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_an_anchor_local_to_the_tool_schema_resolves(field: str) -> None:
    """``#part`` inside the tool schema is the same integer schema as its pointer."""
    schema = {
        "type": "object",
        "$defs": {"part": {"$anchor": "part", "type": "integer"}},
        "properties": {"x": {"$ref": "#part"}},
    }
    document = _cycle4_embedded_tool(schema, field=field)
    standalone = document["tools"][0][field]
    if not isinstance(standalone, Mapping):
        raise AssertionError("tool schema is not an object")
    _assert_standalone_integer(standalone)
    _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_an_anchor_on_the_tool_schema_itself_resolves(field: str) -> None:
    """The tool schema object can carry the plain name the ref uses."""
    schema = {"$anchor": "part", "type": "object", "properties": {"x": {"$ref": "#part"}}}
    _validate(_cycle4_embedded_tool(schema, field=field))

@pytest.mark.parametrize("keyword", ["$anchor", "$dynamicAnchor"])
def test_cycle4_an_anchor_under_additional_items_is_not_indexed(keyword: str) -> None:
    """``additionalItems`` is not an applicator in draft 2020-12."""
    from referencing import Registry, Resource
    from referencing.exceptions import NoSuchAnchor
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "#part",
        {"holder": {"additionalItems": {keyword: "part", "type": "integer"}}},
    )
    schema = document["tools"][0]["inputSchema"]
    if not isinstance(schema, Mapping):
        raise AssertionError("tool schema is not an object")
    resource = Resource.from_contents({"$schema": DRAFT_2020, **dict(schema)}, DRAFT202012)
    registry = Registry().with_resource("urn:ocor-rem0063", resource)
    with pytest.raises(NoSuchAnchor):
        registry.resolver("urn:ocor-rem0063").lookup("#part")
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_an_anchor_under_tool_schema_properties_resolves(field: str) -> None:
    """A plain name on a property schema is in the tool schema's resource."""
    schema = {
        "type": "object",
        "properties": {
            "name": {"$anchor": "part", "type": "integer"},
            "x": {"$ref": "#part"},
        },
    }
    document = _cycle4_embedded_tool(schema, field=field)
    _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_cycle4_two_anchors_inside_one_tool_schema_are_ambiguous(field: str) -> None:
    """Two objects in the tool schema with one plain name do not pick a winner."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {
            "one": {"$anchor": "part", "type": "integer"},
            "two": {"$dynamicAnchor": "part", "type": "string"},
        },
        "properties": {"x": {"$ref": "#part"}},
    }
    with pytest.raises(profile.McpProfileError, match="ambiguous"):
        _validate(_cycle4_embedded_tool(schema, field=field))

@pytest.mark.parametrize("defs_order", ("wrap_first", "x_first"))
def test_cycle8_deep_lateral_anchor_resolves_in_any_defs_order(
    defs_order: str,
) -> None:
    """A deep anchor target resolves its own pointer in any ``$defs`` order.

    P3 of the prereview: depth and member order do not change the outcome.
    The anchor ``deep`` sits two levels under the root, inside the same
    resource, and the referenced definition ``x`` lives beside the wrapper.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    holder = _cycle8_deep_holder()
    definitions = {
        "wrap": {"type": "object", "$defs": {"h": holder}},
        "x": {"type": "integer"},
    }
    if defs_order == "x_first":
        definitions = dict(reversed(list(definitions.items())))
    body: dict[str, Any] = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "properties": {"a": {"$ref": "#deep"}},
        "$defs": definitions,
    }
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = body
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    validator = Draft202012Validator(
        body,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    assert validator.is_valid({"a": {"n": 11}})
    assert not validator.is_valid({"a": {"n": "bad"}})
    _validate(document)

@pytest.mark.parametrize("member_order", ("pointer_first", "anchor_first"))
def test_cycle8_deep_pointer_and_anchor_paths_keep_the_library_outcome(
    member_order: str,
) -> None:
    """A deep pointer path and an anchor path reach the same holder.

    The pointer path keeps the tree registry, where ``#/$defs/x`` does not
    resolve; the anchor path would keep the crawl state. The library
    rejects the descriptor because the pointer path exists, and the
    profile must too, in any member order (P3 of the prereview).
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    holder = _cycle8_deep_holder()
    holder["$id"] = "#"
    holder["$defs"] = {"x": {"type": "integer"}}
    pointer_member = ("p", {"$ref": "#/$defs/wrap/h"})
    anchor_member = ("a", {"$ref": "#deep"})
    members = (
        [pointer_member, anchor_member]
        if member_order == "pointer_first"
        else [anchor_member, pointer_member]
    )
    body: dict[str, Any] = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "properties": dict(members),
        "$defs": {"wrap": {"type": "object", "$defs": {"h": holder}}},
    }
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = body
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(body),
    )
    validator = Draft202012Validator(
        body,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    with pytest.raises(_WrappedReferencingError):
        list(validator.iter_errors({"p": {"n": 11}, "a": {"n": 11}}))
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

@pytest.mark.parametrize("placement", ("first", "second"))
def test_cycle8_repeated_nested_descriptor_defs_are_refused_as_top_level_defs(
    placement: str,
) -> None:
    """Descriptor ``$defs`` with the repeated ``$id`` are refused, not ignored.

    MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE (2026-11-15): a descriptor with
    top-level ``$defs`` is refused before resolution, so both placements
    now expect the typed top-level refusal (old expectation: acceptance
    for ``first``, ``does not resolve`` for ``second``). The resource
    independence demonstrated by the library oracle is unchanged.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    first, second = _cycle8_repeated_id_bodies(placement=placement)
    first.pop("properties", None)
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["$defs"] = {"h": second["$defs"]["h"]}
    document["tools"] = [
        {"name": "t0", "inputSchema": first, "outputSchema": {"type": "object"}},
    ]
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(first),
    )
    entered = registry.resolver(_CYCLE7_REPAIR_ROOT).lookup("#/$defs/h")
    if placement == "first":
        target = entered.resolver.lookup("#/$defs/t").contents
        Draft202012Validator.check_schema(target)
    else:
        with pytest.raises(Exception):
            entered.resolver.lookup("#/$defs/t")
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

@pytest.mark.parametrize("placement", ("first", "second"))
def test_cycle8_repeated_root_id_resolves_in_the_current_tree(
    placement: str,
) -> None:
    """Two tool roots declaring the same ``$id`` stay separate resources."""
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    first: dict[str, Any] = {
        "$id": _CYCLE8_REPEAT_URI,
        "type": "object",
        "properties": {"a": {"$ref": "#/$defs/t"}},
    }
    second: dict[str, Any] = {
        "$id": _CYCLE8_REPEAT_URI,
        "type": "object",
    }
    if placement == "first":
        first["$defs"] = {"t": {"type": "integer"}}
    else:
        second["$defs"] = {"t": {"type": "integer"}}
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["tools"] = [
        {"name": "t0", "inputSchema": first, "outputSchema": {"type": "object"}},
        {"name": "t1", "inputSchema": second, "outputSchema": {"type": "object"}},
    ]
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(first),
    )
    validator = Draft202012Validator(
        first,
        registry=registry,
        _resolver=registry.resolver(_CYCLE7_REPAIR_ROOT),
    )
    if placement == "first":
        assert validator.is_valid({"a": 11})
        assert not validator.is_valid({"a": "bad"})
        _validate(document)
    else:
        with pytest.raises(_WrappedReferencingError):
            list(validator.iter_errors({"a": 11}))
        with pytest.raises(profile.McpProfileError, match="does not resolve"):
            _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_a_ref_inside_const_is_closed_on_its_resource(field: str) -> None:
    """A ``$ref`` inside ``const`` is a target of the resource that holds it.

    ``const`` is not a schema applicator. The reference still names a
    definition, and that definition is placed on the nested resource, not
    on the parent. Two cases, one per tool field.
    """
    document, body = _cycle9_render(
        field,
        {
            "type": "object",
            "properties": {
                "nested": {
                    "$id": _CYCLE9_CHILD,
                    "const": {"$ref": _CYCLE9_STATUS},
                }
            },
        },
    )
    child = _cycle9_find(body, _CYCLE9_CHILD)
    assert child is not None
    assert set(child.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    assert _CYCLE9_STATUS_NAME not in body.get("$defs", {})
    _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_a_repeated_resource_uri_is_a_typed_generation_error(field: str) -> None:
    """Two nodes that join to one URI are not emitted with a dangling ref.

    referencing keeps a single resource. The generator fails closed before
    the profile can see the descriptor. The sibling shape and the
    properties/allOf shape are both refused.
    """
    siblings = {
        "type": "object",
        "properties": {
            "a": {
                "$id": _CYCLE9_SAME,
                "type": "object",
                "properties": {"status": {"$ref": _CYCLE9_STATUS}},
            },
            "b": {
                "$id": _CYCLE9_SAME,
                "type": "object",
                "properties": {"hull": {"$ref": _CYCLE9_HULL}},
            },
        },
    }
    mixed = {
        "type": "object",
        "properties": {
            "a": {"$id": _CYCLE9_SAME, "$ref": _CYCLE9_STATUS},
        },
        "allOf": [{"$id": _CYCLE9_SAME, "type": "object"}],
    }
    for schema in (siblings, mixed):
        with pytest.raises(C1Error, match="repeats a resource URI") as caught:
            _cycle9_render(field, schema)
        assert caught.value.diagnostics[0].code == DiagnosticCode.DUPLICATE_RESOURCE

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_additional_items_ref_is_closed_on_the_current_resource(field: str) -> None:
    """A ``$ref`` under ``additionalItems`` receives the root closure.

    The draft does not crawl ``additionalItems``. The profile still resolves
    the reference on the current resource. The wrong enum is rejected.
    """
    document, body = _cycle9_render(
        field,
        {
            "type": "object",
            "properties": {
                "rows": {
                    "type": "array",
                    "additionalItems": {"$ref": _CYCLE9_STATUS},
                }
            },
        },
    )
    assert set(body.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    assert body["properties"]["rows"]["additionalItems"]["$ref"] == f"#/$defs/{_CYCLE9_STATUS_NAME}"
    _validate(document)
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    uri = body["$id"] if isinstance(body.get("$id"), str) and body.get("$id") else "urn:ocor:probe:cycle9-items"
    registry = Registry().with_resource(uri, DRAFT202012.create_resource(body))
    resolved = registry.resolver(uri).lookup(f"#/$defs/{_CYCLE9_STATUS_NAME}")
    assert resolved.contents["enum"] == ["ACTIVE", "LAID_UP"]

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_an_id_inside_const_does_not_start_a_resource(field: str) -> None:
    """An ``$id`` inside ``const`` stays instance data.

    referencing 0.37.0 does not crawl ``const``, so both references stay
    on the root resource. Two cases, one per tool field.
    """
    document, body = _cycle9_render(
        field,
        {
            "type": "object",
            "properties": {
                "status": {"$ref": _CYCLE9_STATUS},
                "sample": {"const": {"$id": _CYCLE9_CHILD, "$ref": _CYCLE9_HULL}},
            },
        },
    )
    assert set(body.get("$defs", {})) == {_CYCLE9_STATUS_NAME, "urn.ocor.type.hull"}
    sample = body["properties"]["sample"]["const"]
    assert sample["$id"] == _CYCLE9_CHILD
    assert sample["$ref"] == "#/$defs/urn.ocor.type.hull"
    assert "$defs" not in body["properties"]["sample"]
    _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_an_unreferenced_local_definition_is_not_emitted(field: str) -> None:
    """A local ``$defs`` entry that no reference reaches is left out.

    The twin without that entry renders the same schema. The profile
    accepts the descriptor.
    """
    unused = {
        "type": "object",
        "properties": {"n": {"type": "integer"}},
        "$defs": {"independent-unreachable": {"type": "string"}},
    }
    twin = {"type": "object", "properties": {"n": {"type": "integer"}}}
    document, body = _cycle9_render(field, unused)
    _, plain = _cycle9_render(field, twin)
    assert "independent-unreachable" not in body.get("$defs", {})
    assert "$defs" not in body
    assert body == plain
    _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_an_unreferenced_nested_defs_map_is_not_emitted(field: str) -> None:
    """A ``$defs`` map on a node that is not a resource root is omitted.

    References that occur only inside that map do not enter the root
    closure. The twin without the map renders the same schema.
    """
    unused = {
        "type": "object",
        "properties": {
            "n": {
                "type": "integer",
                "$defs": {"local-unused": {"$ref": _CYCLE9_VESSEL}},
            }
        },
    }
    twin = {"type": "object", "properties": {"n": {"type": "integer"}}}
    document, body = _cycle9_render(field, unused)
    _, plain = _cycle9_render(field, twin)
    assert body == plain
    assert _CYCLE9_VESSEL.split(":")[-1] not in json.dumps(body)
    assert "urn.ocor.type.vessel" not in json.dumps(body)
    _validate(document)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_an_unresolvable_definition_is_a_typed_generation_error(field: str) -> None:
    """A symbol that is not a type is not emitted as a dangling ``$ref``.

    ``urn:ocor:property:vessel-name`` is in the IR symbol table, so the
    compiler accepts the contract. The generator has no schema for that
    component and fails closed. Two cases, one per tool field.
    """
    schema = {
        "type": "object",
        "properties": {"x": {"$ref": _CYCLE9_PROPERTY}},
    }
    with pytest.raises(C1Error, match="unresolved MCP definition") as caught:
        _cycle9_render(field, schema)
    assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_nested_vessel_closure_includes_only_the_reachable_types(field: str) -> None:
    """A vessel reference inside a nested resource carries its own closure."""
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    child_schema = {
        "$id": _CYCLE9_CHILD,
        "type": "object",
        "properties": {"vessel": {"$ref": _CYCLE9_VESSEL}},
    }
    document, body = _cycle9_render(
        field,
        {"type": "object", "properties": {"nested": child_schema}},
    )
    child = _cycle9_find(body, _CYCLE9_CHILD)
    assert child is not None
    names = set(child.get("$defs", {}))
    assert {
        "urn.ocor.type.vessel",
        "urn.ocor.type.vessel-status",
        "urn.ocor.type.hull",
    } <= names
    assert names.isdisjoint(body.get("$defs", {}))
    _validate(document)
    registry = Registry().with_resource(
        _CYCLE9_CHILD,
        DRAFT202012.create_resource(child),
    )
    resolver = registry.resolver(_CYCLE9_CHILD)
    for name in (
        "urn.ocor.type.vessel",
        "urn.ocor.type.vessel-status",
        "urn.ocor.type.hull",
    ):
        target = resolver.lookup(f"#/$defs/{name}")
        assert isinstance(target.contents, dict)

@pytest.mark.parametrize("field", _CYCLE9_FIELDS)
def test_cycle9_root_and_nested_resources_keep_separate_closures(field: str) -> None:
    """A root reference and a nested reference do not share one closure."""
    schema = {
        "type": "object",
        "properties": {
            "status": {"$ref": _CYCLE9_STATUS},
            "nested": {
                "$id": _CYCLE9_CHILD,
                "type": "object",
                "properties": {"hull": {"$ref": _CYCLE9_HULL}},
            },
        },
    }
    document, body = _cycle9_render(field, schema)
    child = _cycle9_find(body, _CYCLE9_CHILD)
    assert child is not None
    assert set(body.get("$defs", {})) == {_CYCLE9_STATUS_NAME}
    assert set(child.get("$defs", {})) == {"urn.ocor.type.hull"}
    _validate(document)

@pytest.mark.parametrize("field", ["inputSchema", "outputSchema"])
def test_verdict_fragments_resolve_on_input_and_output_schemas(field: str) -> None:
    """The three verdict positives are the same check on both tool schemas."""
    _validate(_with_ref("#/$defs/a%20b", {"a b": {"type": "string"}}, field=field))
    _validate(_with_ref("#/$defs/%CF%80", {"π": {"type": "string"}}, field=field))
    _validate(_with_ref("#/%24defs/foo", {"foo": {"type": "integer"}}, field=field))

def test_a_bare_descriptor_matches_the_official_tool_definition() -> None:
    """The negative schema cases below start from a descriptor the Tool definition accepts."""
    _validate(_bare_descriptor())

def test_a_descriptor_with_another_revision_fails() -> None:
    """(d) a descriptor that declares a different revision fails the check."""
    document, _ = _descriptor()
    other = dict(document)
    other["x-ocor-mcp-protocol-revision"] = "2025-11-25"
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        _validate(other)
    missing = dict(document)
    missing.pop("x-ocor-mcp-protocol-revision")
    with pytest.raises(profile.McpProfileError):
        _validate(missing)

def test_a_planted_root_key_does_not_admit_a_malformed_fragment() -> None:
    """A malformed token at the document root is the same encoding refusal."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref("#/%ZZ", {"unused": {"type": "string"}})
    document["%ZZ"] = {"type": "string"}
    with pytest.raises(profile.McpProfileError, match="percent-encoding"):
        _validate(document)

def test_a_reference_array_index_with_a_leading_zero_fails_closed() -> None:
    """A JSON pointer segment is not an array index when it has a leading zero."""
    document, _ = _descriptor()
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document["tools"][0]["inputSchema"]["properties"]["name"] = {"$ref": "#/tools/01"}
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_a_well_formed_encoding_reaches_the_literal_percent_key() -> None:
    """``%25ZZ`` is the key ``%ZZ``. The malformed twin ``%ZZ`` stays refused."""
    _validate(_with_ref("#/$defs/%25ZZ", {"%ZZ": {"type": "string"}}))

def test_a_whole_document_fragment_is_checked_as_a_schema() -> None:
    """``#`` is the document. A schema-shaped document is accepted."""
    _validate(_with_ref("#", {"present": {"type": "string"}}))

def test_a_whole_document_fragment_rejects_a_non_schema_document() -> None:
    """``#`` lands on the document, so a non-schema ``$defs`` entry is in the target."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref("#", {"unused": 7})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_an_encoded_array_index_resolves_and_a_leading_zero_stays_closed() -> None:
    """``%31`` is index 1. ``%30%31`` is ``01`` and is not an index."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    accepted = _choices_descriptor()
    accepted["tools"][0]["inputSchema"]["properties"]["name"] = {"$ref": "#/$defs/choices/anyOf/%31"}
    _validate(accepted)
    rejected = _choices_descriptor()
    rejected["tools"][0]["inputSchema"]["properties"]["name"] = {"$ref": "#/$defs/choices/anyOf/%30%31"}
    with pytest.raises(profile.McpProfileError):
        _validate(rejected)

def test_an_encoded_fragment_does_not_select_the_literal_percent_key() -> None:
    """``a%20b`` decodes to a space. The literal key is a different pointer."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref("#/$defs/a%20b", {"a%20b": {"type": "string"}})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_an_external_percent_encoded_ref_stays_rejected() -> None:
    """Percent-encoding does not make an external reference same-document."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _with_ref("https://example.invalid/%24defs/foo", {"foo": {"type": "string"}})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_an_unreferenced_non_schema_definition_is_not_a_resolved_target() -> None:
    """A descriptor with top-level ``$defs`` is refused, even for one unused entry.

    MCP-TOOL-SCHEMA-AUTONOMO: the descriptor is not a schema tree. The old
    expectation (an unused non-schema definition stays data) moved into the
    tool schema, where the whole-schema 2020-12 check refuses it.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    document["$defs"] = {"unused": 7}
    with pytest.raises(profile.McpProfileError, match="top-level \\$defs"):
        _validate(document)

def test_c2_boundary_delegates_to_the_same_call() -> None:
    mcp_call, registry = _registry()
    boundary = importlib.import_module("ocor_runtime.c2.mcp_boundary")
    signature = inspect.signature(boundary.admit_mcp_tool_call)
    for forbidden in ("session_id", "handshake", "initialize"):
        assert forbidden not in signature.parameters
    admitted = boundary.admit_mcp_tool_call(
        tool_name="get-vessel",
        arguments={"name": "Aurora"},
        governed_context_ref=CONTEXT_REF,
        registry=registry,
    )
    direct = mcp_call.call_tool(
        tool_name="get-vessel",
        arguments={"name": "Aurora"},
        governed_context_ref=CONTEXT_REF,
        registry=registry,
    )
    assert admitted["governed_context"] == direct["governed_context"]
    assert isinstance(admitted, MappingProxyType)

def test_call_carries_its_own_context_and_needs_no_handshake() -> None:
    """(c) the first call succeeds with its own ref and no session or initialize."""
    mcp_call, registry = _registry()
    signature = inspect.signature(mcp_call.call_tool)
    assert "governed_context_ref" in signature.parameters
    assert signature.parameters["governed_context_ref"].default is None
    for forbidden in ("session_id", "handshake", "initialize", "protocol_version"):
        assert forbidden not in signature.parameters
    assert not hasattr(mcp_call, "initialize")
    result = mcp_call.call_tool(
        tool_name="get-vessel",
        arguments={"name": "Aurora"},
        governed_context_ref=CONTEXT_REF,
        registry=registry,
    )
    assert isinstance(result, Mapping)
    assert result["tool_name"] == "get-vessel"
    assert result["governed_context_ref"] == CONTEXT_REF
    assert result["origin"] == "TRANSPORT"
    assert result["governed_context"]["tenant_id"] == "fleet"
    assert result["governed_context"]["nested"]["purpose"] == "query"
    with pytest.raises(TypeError):
        result["tool_name"] = "other"  # type: ignore[index]
    with pytest.raises(TypeError):
        result["arguments"]["name"] = "other"  # type: ignore[index]

def test_correspondence_table_covers_the_changelog_that_was_read() -> None:
    """One row per changelog entry. The record cites the same URL, date and sha256."""
    text = PROFILE.read_text(encoding="utf-8")
    assert "https://modelcontextprotocol.io/specification/2026-07-28/changelog" in text
    assert "2026-11-13" in text
    assert CHANGELOG_SHA256 in text
    assert SCHEMA_SHA256 in text
    for prefix, count in (("major", 9), ("minor", 12), ("deprecated", 4)):
        for number in range(1, count + 1):
            assert f"| {prefix}-{number} |" in text
    for row in ("other-schema-1", "governance-1", "process-1"):
        assert f"| {row} |" in text
    assert "NON_CONFORMANT" not in text
    assert "docs/development_plan/post_poc/README.md" in text

def test_cycle10_attached_type_chain_of_forty_matches_profile() -> None:
    """Direct closure of forty sibling definitions stays inside the shared bound."""

    from ocor_runtime.c1.codegen import _mcp_attach_definitions
    from ocor_runtime.c1.mcp_profile import operational_base

    types: dict[str, Any] = {}
    for index in range(39, -1, -1):
        name = f"t{index:02d}"
        if index == 39:
            types[name] = {"type": "string", "title": name}
        else:
            types[name] = {
                "type": "object",
                "title": name,
                "properties": {"next": {"$ref": f"#/$defs/t{index + 1:02d}"}},
            }
    schema = {"type": "object", "properties": {"first": {"$ref": "#/$defs/t00"}}}
    base = operational_base(schema, index=0, field="outputSchema")
    emitted = _mcp_attach_definitions(
        schema, types, path="mcp-descriptor/probe", base_uri=base,
    )
    assert isinstance(emitted, dict)
    assert len(emitted["$defs"]) == 40
    _validate(_cycle10_delivered(emitted, "outputSchema"))

def test_cycle10_null_applicator_stays_an_unresolved_definition() -> None:
    """``allOf: [null]`` is the existing crawl translation, not a raw TypeError."""

    from ocor_runtime.c1.mcp_profile import McpProfileError

    with pytest.raises(C1Error, match="unresolved MCP definition") as caught:
        _cycle9_attach({"allOf": [None], "type": "object"})
    assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE
    with pytest.raises(McpProfileError, match="not a JSON Schema 2020-12 schema"):
        _validate(_cycle10_delivered({"allOf": [None], "type": "object"}, "inputSchema"))

def test_cycle10_static_descent_extension_keeps_the_original_matrix() -> None:
    """C1 adds cells. It does not remove the original delivered or generated product."""
    assert len(_cycle10_products()) == 5184
    assert len(_cycle10_products(generated=True)) == 576
    assert len(_CYCLE10_STATIC_ROOTS) * len(_CYCLE10_STATIC_SHAPES) * len(_CYCLE10_FIELDS) == 24

def test_cycle11_vf004_oracles_do_not_call_a_production_base() -> None:
    """VF-004: the 63 oracle helpers must not call ``operational_base`` or import the profile."""
    forbidden_import = "from ocor_runtime.c1.mcp_profile import operational_base"
    for helper in (_cycle6_schema_alone, _cycle10_static_library):
        source = inspect.getsource(helper)
        assert forbidden_import not in source
        assert "operational_base(" not in source

def test_cycle12_vf003_generator_enters_resources_only_through_the_profile() -> None:
    """VF-003: codegen must not walk resources itself, and rule 3 has one predicate.

    ``contained_subschemas`` and ``enter_subschema`` are the shared entry.
    ``_check_schema_keywords`` must call ``enforce_emitted_schema_rules``.
    A name, an attribute, a call or a constant that reaches the library
    enumeration directly is the same breach as ``subresources()``.
    """
    codegen = (ROOT / "ocor-runtime/src/ocor_runtime/c1/codegen.py").read_text(encoding="utf-8")
    profile_source = (ROOT / "ocor-runtime/src/ocor_runtime/c1/mcp_profile.py").read_text(
        encoding="utf-8"
    )
    problems: list[str] = []
    for node in ast.walk(ast.parse(codegen)):
        if isinstance(node, ast.Attribute) and node.attr in _CYCLE12_LIBRARY_WALK_NAMES:
            problems.append(f"codegen.py:{node.lineno} attribute {node.attr}")
        elif isinstance(node, ast.Name) and node.id in _CYCLE12_LIBRARY_WALK_NAMES:
            problems.append(f"codegen.py:{node.lineno} name {node.id}")
        elif isinstance(node, ast.Constant) and node.value in _CYCLE12_LIBRARY_WALK_NAMES:
            problems.append(f"codegen.py:{node.lineno} constant {node.value}")
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in _CYCLE12_LIBRARY_WALK_NAMES or alias.asname in _CYCLE12_LIBRARY_WALK_NAMES:
                    problems.append(f"codegen.py:{node.lineno} imports {alias.name}")
    predicate = None
    for node in ast.walk(ast.parse(profile_source)):
        if isinstance(node, ast.FunctionDef) and node.name == "_check_schema_keywords":
            predicate = node
            break
    assert predicate is not None
    calls = [
        child.func.id
        for child in ast.walk(predicate)
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
    ]
    if "enforce_emitted_schema_rules" not in calls:
        problems.append("_check_schema_keywords does not call enforce_emitted_schema_rules")
    assert problems == []

def test_cycle13_boundary_opaque_extension_characterization() -> None:
    schema = {"type": "object", "x-ocor-opaque": {"$ref": "urn:ocor:type:vessel"}}
    document, field, _ = _cycle10_generated("outputSchema", schema)
    assert field == {"type": "object", "x-ocor-opaque": {"$ref": "#/$defs/urn.ocor.type.vessel"}}
    _validate(document)

def test_cycle13_boundary_unused_definition_characterization() -> None:
    schema = {"type": "object", "$defs": {"unused": {"$schema": "http://json-schema.org/draft-07/schema#", "type": "integer"}}}
    with pytest.raises(C1Error) as rejected:
        _cycle10_generated("outputSchema", schema)
    diagnostic, = rejected.value.diagnostics
    assert (diagnostic.code, diagnostic.message) == (
        DiagnosticCode.TYPE_ERROR, "MCP schema dialect must be JSON Schema 2020-12"
    )

def test_cycle13_context_oracle_runs_without_production_imports() -> None:
    import subprocess
    import sys

    source = inspect.getsource(_cycle13_context_oracle)
    probe = """
import sys
assert _cycle13_context_oracle({"type": "object"}, "inputSchema", [{}]) == (False, ())
assert not any(n == 'ocor_runtime' or n.startswith('ocor_runtime.') for n in sys.modules)
"""
    subprocess.run([sys.executable, "-I", "-c", source + probe], check=True, timeout=30)

def test_cycle13_progress_oracle_in_isolation():
    import subprocess
    import sys

    source = inspect.getsource(_cycle13_progress_oracle)
    probe = """
import sys
assert _cycle13_progress_oracle({0: [(1, "child")], 1: [(0, "same")]})
assert not _cycle13_progress_oracle({0: [(1, "child")], 1: [(1, "same")]})
assert _cycle13_progress_oracle({0: [(1, "name")], 1: [(1, "object")]})
assert not any(n == 'ocor_runtime' or n.startswith('ocor_runtime.') for n in sys.modules)
"""
    subprocess.run([sys.executable, "-I", "-c", source + probe], check=True, timeout=30)

def test_cycle3_a_canonical_array_index_still_resolves() -> None:
    """The bound does not reject a one-digit index that addresses the array."""
    document = _choices_descriptor()
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict):
        raise AssertionError("input schema is not an object")
    body["properties"] = {"name": {"$ref": "#/$defs/choices/anyOf/0"}}
    _validate(document)

def test_cycle3_a_long_data_position_chain_still_hits_the_depth_bound() -> None:
    """The depth limit is unchanged. A short chain passes and a 40-hop chain fails."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")

    def chain(length: int) -> dict[str, Any]:
        document = _bare_descriptor()
        body = document["tools"][0]["inputSchema"]
        if not isinstance(body, dict):
            raise AssertionError("input schema is not an object")
        definitions: dict[str, Any] = {}
        for index in range(length):
            nxt = f"#/$defs/h{index + 1}/const" if index + 1 < length else "#/$defs/leaf"
            definitions[f"h{index}"] = {"const": {"$ref": nxt}}
        definitions["leaf"] = {"type": "string"}
        body["$defs"] = definitions
        body["properties"] = {"name": {"$ref": "#/$defs/h0/const"}}
        return document

    _validate(chain(4))
    with pytest.raises(profile.McpProfileError, match="bounds"):
        _validate(chain(40))

def test_cycle3_a_self_ref_through_const_stays_inside_the_visited_set() -> None:
    """Lookup through instance data resolves, but evaluation returns to the same value.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the cycle lives inside the tool
    schema, the only resource the ref can resolve.
    """
    document = _bare_descriptor()
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict):
        raise AssertionError("input schema is not an object")
    body["$defs"] = {"holder": {"const": {"$ref": "#/$defs/holder/const"}}}
    body["properties"] = {"name": {"$ref": "#/$defs/holder/const"}}
    _cycle13_expect_historical_cycle(document, "inputSchema")

def test_cycle3_an_impossible_array_index_is_a_profile_error() -> None:
    """VF-003: 5000 digits, the 4300-digit boundary, and any index past the node budget."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    for token in ("9" * 5000, "9" * 4300, "1" + "0" * 4299, "9" * 5, "0" * 5000):
        document = _choices_descriptor()
        body = document["tools"][0]["inputSchema"]
        if not isinstance(body, dict):
            raise AssertionError("input schema is not an object")
        body["properties"] = {"name": {"$ref": "#/$defs/choices/anyOf/" + token}}
        with pytest.raises(profile.McpProfileError):
            _validate(document)

def test_cycle3_output_schema_reaches_a_data_position_target() -> None:
    """``outputSchema`` is the twin of ``inputSchema`` on the same resolver."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle3_reached(
        {"$ref": "https://example.invalid/evil.json"},
        location="const",
        field="outputSchema",
    )
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_cycle4_a_decoded_absent_name_does_not_select_the_undecoded_anchor() -> None:
    """``#mis%73ing`` is ``missing``. The planted undecoded anchor is not the target."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document("#mis%73ing", {"decoy": {"$anchor": "mis%73ing", "type": "string"}})
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle4_a_document_ref_does_not_use_a_tool_only_anchor() -> None:
    """A descriptor-side ``$defs`` holder is refused with the typed top-level error."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_embedded_tool(
        {
            "type": "object",
            "properties": {"x": {"type": "string"}},
        }
    )
    document["$defs"] = {"holder": {"$ref": "#part"}}
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(document)

def test_cycle4_a_dynamic_anchor_resolves_when_the_pinned_resolver_does() -> None:
    """``$dynamicAnchor`` is an anchor the pinned resolver indexes by plain name."""
    document = _cycle4_anchor_document("#part", {"part": {"$dynamicAnchor": "part", "type": "integer"}})
    contents = _cycle4_library_contents(document, "#part")
    assert contents["type"] == "integer"
    _validate(document)

def test_cycle4_a_local_anchor_target_that_is_not_a_schema_is_rejected() -> None:
    """A plain name inside the tool schema is not exempt from the schema check."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"part": {"$anchor": "part", "type": "not-a-json-schema-type"}},
        "properties": {"x": {"$ref": "#part"}},
    }
    with pytest.raises(profile.McpProfileError, match="not a JSON Schema"):
        _validate(_cycle4_embedded_tool(schema))

def test_cycle4_a_local_pointer_to_a_non_schema_is_rejected() -> None:
    """Landing inside the tool schema still runs the 2020-12 schema check."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"part": 7},
        "properties": {"x": {"$ref": "#/$defs/part"}},
    }
    with pytest.raises(profile.McpProfileError, match="not a JSON Schema"):
        _validate(_cycle4_embedded_tool(schema))

def test_cycle4_a_non_string_anchor_keyword_is_not_a_match() -> None:
    """A boolean ``$anchor`` is not the plain name ``part``."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document("#part", {"part": {"$anchor": True, "type": "integer"}})
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle4_a_percent_encoded_plain_name_is_decoded_before_classification() -> None:
    """``#p%61rt`` is refused. The library does not decode anchor names.

    REM-0063-CYCLE10-ORACLE-CONFLICT A1. Old expectation: the profile accepted
    ``#p%61rt`` as ``#part``.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document("#p%61rt", {"part": {"$anchor": "part", "type": "integer"}})
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_cycle4_a_percent_encoded_slash_stays_a_json_pointer() -> None:
    """``#%2F$defs/part`` is refused. The library does not treat ``%2F`` as ``/``.

    REM-0063-CYCLE10-ORACLE-CONFLICT A1. Old expectation: the profile accepted
    the reference as a JSON Pointer.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "#%2F$defs/part",
        {"part": {"$anchor": "part", "type": "integer"}},
    )
    with pytest.raises(profile.McpProfileError):
        _validate(document)

def test_cycle4_a_self_anchor_inside_the_tool_schema_stays_visited() -> None:
    """The field resolves its own anchor and reports the B1 evaluation-cycle error."""
    schema = {
        "type": "object",
        "$defs": {"part": {"$anchor": "part", "$ref": "#part"}},
        "properties": {"x": {"$ref": "#part"}},
    }
    _cycle13_expect_historical_cycle(_cycle4_embedded_tool(schema), "inputSchema")

def test_cycle4_a_self_anchor_stays_inside_the_visited_set() -> None:
    """A self-anchor resolves and then fails the B1 instance-progress check.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the chain lives inside the tool
    schema resource, the only tree the ``$ref`` can resolve in.
    """
    document = _with_ref("#part", {"part": {"$anchor": "part", "$ref": "#part"}})
    _cycle13_expect_historical_cycle(document, "inputSchema")

def test_cycle4_an_absent_anchor_does_not_resolve() -> None:
    """A plain name with no ``$anchor`` or ``$dynamicAnchor`` is not a pointer."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document("#missing", {"part": {"$anchor": "part", "type": "integer"}})
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle4_an_absent_tool_schema_anchor_does_not_resolve() -> None:
    """A plain name that the tool schema does not declare is not a pointer."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "$defs": {"part": {"$anchor": "part", "type": "integer"}},
        "properties": {"x": {"$ref": "#missing"}},
    }
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(_cycle4_embedded_tool(schema))

def test_cycle4_an_ambiguous_anchor_is_rejected() -> None:
    """Two schema objects with the same plain name do not pick a winner."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "#part",
        {
            "one": {"$anchor": "part", "type": "integer"},
            "two": {"$anchor": "part", "type": "string"},
        },
    )
    with pytest.raises(profile.McpProfileError, match="ambiguous"):
        _validate(document)

def test_cycle4_an_anchor_behind_an_id_is_not_a_parent_anchor() -> None:
    """A nested ``$id`` keeps its plain name out of the parent resource."""
    from referencing import Registry, Resource
    from referencing.exceptions import NoSuchAnchor
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {"type": "object", "properties": {"x": {"$ref": "#part"}}}
    document = _cycle4_embedded_tool(
        schema,
        definitions={
            "sub": {
                "$id": "https://example.invalid/sub.json",
                "$anchor": "part",
                "type": "integer",
            }
        },
    )
    resource = Resource.from_contents({"$schema": DRAFT_2020, **dict(schema)}, DRAFT202012)
    registry = Registry().with_resource("urn:ocor-rem0063", resource)
    with pytest.raises(NoSuchAnchor):
        registry.resolver("urn:ocor-rem0063").lookup("#part")
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle4_an_anchor_hop_does_not_lift_the_depth_bound() -> None:
    """The last hop is an anchor. Four hops pass and forty still hit the bound.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the chain lives inside the tool
    schema resource, the only tree the ``$ref`` can resolve in.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")

    def chain(length: int) -> dict[str, Any]:
        definitions: dict[str, Any] = {"leaf": {"$anchor": "leaf", "type": "string"}}
        for index in range(length):
            nxt = f"#/$defs/h{index + 1}/const" if index + 1 < length else "#leaf"
            definitions[f"h{index}"] = {"const": {"$ref": nxt}}
        body = _bare_descriptor()["tools"][0]["inputSchema"]
        if not isinstance(body, dict):
            raise AssertionError("input schema is not an object")
        body["$defs"] = definitions
        body["properties"] = {"name": {"$ref": "#/$defs/h0/const"}}
        document = _bare_descriptor()
        document["tools"][0]["inputSchema"] = body
        return document

    _validate(chain(4))
    with pytest.raises(profile.McpProfileError, match="bounds"):
        _validate(chain(40))

def test_cycle4_an_anchor_inside_an_id_resource_resolves_there() -> None:
    """Inside the nested resource, ``#part`` is that resource's own anchor."""
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = {
        "type": "object",
        "$defs": {
            "sub": {
            "$id": "https://example.invalid/sub.json",
            "$anchor": "part",
            "type": "object",
            "properties": {"x": {"$ref": "#part"}},
            }
        }
    }
    _validate(document)

def test_cycle4_an_anchor_inside_instance_data_is_not_a_plain_name_target() -> None:
    """``const`` is not crawled for anchors. The JSON Pointer to that value still resolves."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    hidden = {"holder": {"const": {"$anchor": "hidden", "type": "integer"}}}
    absent = _cycle4_anchor_document("#hidden", hidden)
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(absent)
    _validate(_cycle4_anchor_document("#/$defs/holder/const", hidden))

def test_cycle4_an_anchor_shared_by_dynamic_and_plain_keywords_is_ambiguous() -> None:
    """The same name on two objects is ambiguous even across the two keywords."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "#part",
        {
            "one": {"$anchor": "part", "type": "integer"},
            "two": {"$dynamicAnchor": "part", "type": "string"},
        },
    )
    with pytest.raises(profile.McpProfileError, match="ambiguous"):
        _validate(document)

def test_cycle4_an_anchor_target_that_is_not_a_schema_is_rejected() -> None:
    """Landing on the anchor still runs the 2020-12 schema check."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "#part",
        {"part": {"$anchor": "part", "type": "not-a-json-schema-type"}},
    )
    with pytest.raises(profile.McpProfileError, match="not a JSON Schema"):
        _validate(document)

def test_cycle4_an_anchor_under_additional_items_in_the_tool_schema_is_not_indexed() -> None:
    """The tool schema uses the same 2020-12 applicator set."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    schema = {
        "type": "object",
        "additionalItems": {"$anchor": "part", "type": "integer"},
        "properties": {"x": {"$ref": "#part"}},
    }
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(_cycle4_embedded_tool(schema))

def test_cycle4_an_anchor_under_properties_matches_its_json_pointer() -> None:
    """A plain name and the pointer of that schema object land on one target."""
    definitions = {
        "holder": {
            "type": "object",
            "properties": {"name": {"$anchor": "part", "type": "integer"}},
        }
    }
    _validate(_cycle4_anchor_document("#part", definitions))
    _validate(_cycle4_anchor_document("#/$defs/holder/properties/name", definitions))

def test_cycle4_an_existing_anchor_matches_the_pinned_resolver_and_the_pointer() -> None:
    """VF-001: ``#part`` and ``#/$defs/part`` are the same integer schema.

    The pinned resolver and ``Draft202012Validator`` accept an integer and
    reject a string. The profile accepts both descriptors.
    """
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    definitions = {"part": {"$anchor": "part", "type": "integer"}}
    for ref in ("#part", "#/$defs/part"):
        document = _cycle4_anchor_document(ref, definitions)
        schema = document["tools"][0]["inputSchema"]
        if not isinstance(schema, Mapping):
            raise AssertionError("tool schema is not an object")
        resource = Resource.from_contents({"$schema": DRAFT_2020, **dict(schema)}, DRAFT202012)
        registry = Registry().with_resource("urn:ocor-rem0063", resource)
        contents = registry.resolver("urn:ocor-rem0063").lookup(ref).contents
        assert isinstance(contents, Mapping)
        assert contents["type"] == "integer"
        validator = Draft202012Validator({"$ref": "urn:ocor-rem0063" + ref}, registry=registry)
        assert list(validator.iter_errors(7)) == []
        assert list(validator.iter_errors("not-an-integer"))
        profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=REVISION)

def test_cycle4_an_external_anchor_fragment_stays_rejected() -> None:
    """Percent-encoding and a plain name do not make an external reference local."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle4_anchor_document(
        "https://example.invalid/schema.json#part",
        {"part": {"$anchor": "part", "type": "integer"}},
    )
    with pytest.raises(profile.McpProfileError, match="same-document"):
        _validate(document)

def test_cycle4_one_schema_with_both_anchor_keywords_is_a_single_target() -> None:
    """The same object declaring both keywords under one name is not ambiguous."""
    document = _cycle4_anchor_document(
        "#part",
        {"part": {"$anchor": "part", "$dynamicAnchor": "part", "type": "integer"}},
    )
    contents = _cycle4_library_contents(document, "#part")
    assert contents["type"] == "integer"
    _validate(document)

def test_cycle4_the_same_anchor_is_accepted_on_the_output_schema() -> None:
    """``outputSchema`` is the twin of ``inputSchema`` for a plain-name anchor."""
    document = _cycle4_anchor_document(
        "#part",
        {"part": {"$anchor": "part", "type": "integer"}},
        field="outputSchema",
    )
    _validate(document)

def test_cycle5_generated_case_count_is_stable() -> None:
    """The cycle record cites this count. The oracle package stays pinned."""
    import importlib.metadata

    assert importlib.metadata.version("referencing") == "0.37.0"
    assert len(_CYCLE5_CASES) == 105

def test_cycle6_a_distinct_id_stays_inside_its_own_resource() -> None:
    """A different joined URI is still its own resource. An unreferenced sibling is ignored."""
    document = _cycle6_descriptor()
    document["tools"][0]["inputSchema"] = {
        "$id": _CYCLE6_DISTINCT,
        "default": {"not_schema": 7},
        "type": "object",
        "properties": {"tail": {"$ref": "#"}},
    }
    _validate(document)

def test_cycle6_generated_case_count_is_stable() -> None:
    """The cycle record cites this count. The oracle package stays pinned."""
    import importlib.metadata

    assert importlib.metadata.version("referencing") == "0.37.0"
    assert len(_CYCLE6_CASES) == 240

def test_cycle7_generated_case_count_is_stable() -> None:
    """The cycle record cites the generated case count and the pinned oracle."""
    import importlib.metadata

    assert importlib.metadata.version("referencing") == "0.37.0"
    assert len(_CYCLE7_EMPTY_CASES) == 32
    assert len(_CYCLE7_DIFFERENTIAL_CASES) == 36
    assert len(_CYCLE7_SLOTS) == 3

def test_cycle7_repair_duplicate_keyword_id_follows_the_crawled_resource() -> None:
    """P1: a duplicate ``$id`` does not let the first keyword schema win."""
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    root = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "$defs": {
            "w": {
                "properties": {
                    "a": {
                        "$id": _CYCLE7_REPAIR_CHILD,
                        "type": "object",
                        "$defs": {"x": {"type": "integer"}},
                        "properties": {"n": {"$ref": "#/$defs/x"}},
                    }
                },
                "not": {"$id": _CYCLE7_REPAIR_CHILD, "type": "object"},
            }
        },
        "$ref": "#/$defs/w/properties/a",
    }
    document["tools"][0]["inputSchema"] = root
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(root),
    )
    with pytest.raises(_WrappedReferencingError):
        list(
            Draft202012Validator(
                {
                    "$ref": (
                        _CYCLE7_REPAIR_ROOT
                        + "#/$defs/w/properties/a"
                    )
                },
                registry=registry,
            ).iter_errors({"n": 1})
        )
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle7_repair_instance_id_does_not_decide_a_schema_resource() -> None:
    """P1: a decoy ``$id`` in ``const`` cannot make a missing definition resolve."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _cycle7_repair_decoy_descriptor(
        decoy_part={"type": "integer"},
        real_part=None,
    )
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle7_repair_instance_id_does_not_hide_the_real_schema_resource() -> None:
    """P1: a non-schema definition in the decoy is not the real target."""
    document = _cycle7_repair_decoy_descriptor(
        decoy_part=7,
        real_part={"type": "integer"},
    )
    _validate(document)

def test_cycle7_repair_instance_reached_id_does_not_create_a_resource() -> None:
    """P1: a nested ``$id`` reached through ``const`` is not registered."""
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document = _bare_descriptor()
    root = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "$defs": {
            "holder": {
                "const": {
                    "target": {
                        "type": "object",
                        "properties": {
                            "p": {
                                "$id": "inner.json",
                                "$ref": "#/$defs/q",
                                "$defs": {"q": {"type": "integer"}},
                            }
                        },
                    }
                }
            }
        },
        "$ref": "#/$defs/holder/const/target",
    }
    document["tools"][0]["inputSchema"] = root
    registry = Registry().with_resource(
        _CYCLE7_REPAIR_ROOT,
        DRAFT202012.create_resource(root),
    )
    with pytest.raises(_WrappedReferencingError):
        list(
            Draft202012Validator(
                {
                    "$ref": (
                        _CYCLE7_REPAIR_ROOT
                        + "#/$defs/holder/const/target"
                    )
                },
                registry=registry,
            ).iter_errors({"p": 1})
        )
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)

def test_cycle8_a_definition_name_clash_is_a_typed_generation_error() -> None:
    """A contract ``$defs`` clashing with an included type fails with C1Error."""
    documents = _with_contracts(
        _contract(
            "urn:ocor:contract:clash",
            input_schema={
                "type": "object",
                "properties": {"vessel": {"$ref": "urn:ocor:type:vessel"}},
                "$defs": {"urn.ocor.type.vessel": {"type": "string"}},
            },
        )
    )
    fleet = _fleet()
    with pytest.raises(C1Error, match="MCP definition name clash"):
        fleet.c1("codegen").IrArtifactGenerator().render(
            fleet.compiler().build(fleet.oac_request(documents=documents))
        )

def test_cycle8_a_descriptor_with_top_level_defs_is_refused() -> None:
    """A descriptor that declares top-level ``$defs`` is a typed refusal."""
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    document, _ = _descriptor()
    tampered = dict(document)
    tampered["$defs"] = {"anything": {"type": "integer"}}
    with pytest.raises(profile.McpProfileError, match=r"top-level \$defs"):
        _validate(tampered)

def test_cycle8_each_generated_tool_schema_is_standalone_and_closed() -> None:
    """Every tool schema is valid alone, refs resolve alone, defs are the closure."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    document, _ = _descriptor()
    for tool in document["tools"]:
        for field in ("inputSchema", "outputSchema"):
            schema = tool.get(field)
            if not isinstance(schema, Mapping):
                continue
            Draft202012Validator.check_schema(schema)
            names: set[str] = set()
            _cycle8_ref_names(schema, names)
            assert set(schema.get("$defs", {})) == names
            declared = schema.get("$id")
            root_uri = declared if isinstance(declared, str) and declared else "urn:ocor:cycle8:root"
            resource = DRAFT202012.create_resource(schema)
            registry = Registry().with_resource(root_uri, resource)
            resolver = registry.resolver(root_uri)
            for name in sorted(names):
                target = resolver.lookup(f"#/$defs/{name}")
                Draft202012Validator.check_schema(target.contents)

def test_cycle8_generated_descriptor_has_no_top_level_defs_and_passes_the_profile() -> None:
    """The generated descriptor passes the profile and declares no top-level ``$defs``."""
    document, _ = _descriptor()
    assert "$defs" not in document
    _validate(document)

def test_cycle8_two_generations_of_one_release_are_byte_identical() -> None:
    """Two renders of the same release are byte for byte identical."""
    _, first = _descriptor()
    _, second = _descriptor()
    assert first == second
    assert hashlib.sha256(first).digest() == hashlib.sha256(second).digest()

def test_cycle9_a_crawl_failure_is_a_typed_unresolved_reference(monkeypatch: pytest.MonkeyPatch) -> None:
    """A crawl error from referencing becomes the generator's typed error."""
    from referencing.exceptions import Unresolvable

    codegen = importlib.import_module("ocor_runtime.c1.codegen")

    class _BrokenRegistry:
        def with_resource(self, *_args: object, **_kwargs: object) -> "_BrokenRegistry":
            return self

        def crawl(self) -> object:
            raise Unresolvable("crawl refused the schema")

    monkeypatch.setattr(codegen, "Registry", lambda: _BrokenRegistry())
    with pytest.raises(C1Error, match="unresolved MCP definition") as caught:
        _cycle9_attach({"type": "object"})
    assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE

def test_cycle9_a_resource_that_is_not_a_dict_is_a_typed_error() -> None:
    """A stored schema object that is not a dict fails closed."""
    schema = {
        "type": "object",
        "properties": {
            "n": _Cycle9Mapping({"$id": _CYCLE9_SAME, "type": "string"}),
        },
    }
    with pytest.raises(C1Error, match="resource is not an object") as caught:
        _cycle9_attach(schema)
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

def test_cycle9_a_shadowed_duplicate_id_is_refused_by_the_profile() -> None:
    """The profile does not resolve a shadowed ``$ref`` on the parent resource.

    Two subschemas share one ``$id``. referencing keeps the last body, which
    has no ``$defs``. The shadowed ``$ref`` does not resolve. The same schema
    without the second subschema is refused as well, because the reference
    points at the nested resource rather than the parent.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import _WrappedReferencingError
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    status = {"type": "string", "enum": ["ACTIVE", "LAID_UP"]}
    schema = {
        "type": "object",
        "$defs": {"S": status},
        "properties": {"a": {"$id": _CYCLE9_SAME, "$ref": "#/$defs/S"}},
        "allOf": [{"$id": _CYCLE9_SAME, "type": "object"}],
    }
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = schema
    with pytest.raises(profile.McpProfileError, match="does not resolve"):
        _validate(document)
    registry = Registry().with_resource(
        "urn:ocor:embedded-tool:0:inputSchema",
        DRAFT202012.create_resource(schema),
    )
    with pytest.raises(_WrappedReferencingError):
        Draft202012Validator(schema, registry=registry).validate({"a": "ACTIVE"})

def test_cycle9_an_unresolved_name_does_not_depend_on_hash_seed() -> None:
    """Several missing definitions report the least name, in every process."""
    import os
    import subprocess
    import sys

    script = (
        "from ocor_runtime.c1.codegen import _mcp_attach_definitions\n"
        "from ocor_runtime.c1.ports import C1Error\n"
        "schema = {'type': 'object', 'properties': {\n"
        " 'a': {'$ref': '#/$defs/alpha'},\n"
        " 'b': {'$ref': '#/$defs/beta'},\n"
        " 'c': {'$ref': '#/$defs/gamma'}}}\n"
        "try:\n"
        "    _mcp_attach_definitions(schema, {}, path='p',\n"
        "        base_uri='urn:ocor:embedded-tool:0:inputSchema')\n"
        "except C1Error as exc:\n"
        "    print(exc.diagnostics[0].message)\n"
    )
    src = str(ROOT / "ocor-runtime" / "src")
    messages: set[str] = set()
    for seed in range(4):
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = str(seed)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
        completed = subprocess.run(
            [sys.executable, "-c", script],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )
        assert completed.returncode == 0, completed.stderr
        messages.add(completed.stdout.strip())
    assert messages == {"unresolved MCP definition alpha"}

def test_cycle9_generator_bounds_null_and_bad_defs_fail_closed() -> None:
    """Typed refusals for bounds, a bad ``$defs``, a foreign ref and null.

    These inputs reach ``_mcp_attach_definitions`` from a stored schema.
    Removing the check would accept the schema or raise a raw exception.
    """
    deep: dict[str, Any] = {"type": "string"}
    for _ in range(40):
        deep = {"type": "object", "properties": {"n": deep}}
    with pytest.raises(C1Error, match="exceeds the revision bounds") as caught:
        _cycle9_attach(deep)
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

    wide = {
        "type": "object",
        "properties": {f"n{index}": {"type": "string"} for index in range(5000)},
    }
    with pytest.raises(C1Error, match="exceeds the revision bounds") as caught:
        _cycle9_attach(wide)
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

    with pytest.raises(C1Error, match=r"\$defs must be an object") as caught:
        _cycle9_attach({"type": "object", "$defs": ["no"]})
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

    with pytest.raises(C1Error, match="not a valid URI reference") as caught:
        _cycle9_attach(
            {"type": "object", "properties": {"n": {"$id": "http://[bad", "type": "string"}}}
        )
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

    with pytest.raises(C1Error, match="unresolved MCP definition") as caught:
        _cycle9_attach(
            {"type": "object", "properties": {"n": {"$ref": "https://example.invalid/ext.json"}}}
        )
    assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE

    with pytest.raises(C1Error, match="not resolvable") as caught:
        _cycle9_attach({"type": "object", "properties": None})
    assert caught.value.diagnostics[0].code == DiagnosticCode.TYPE_ERROR

    # A null schema element is not a raw exception: the crawl fails closed.
    with pytest.raises(C1Error, match="unresolved MCP definition") as caught:
        _cycle9_attach({"allOf": [None], "type": "object"})
    assert caught.value.diagnostics[0].code == DiagnosticCode.UNRESOLVED_REFERENCE

def test_deep_decoded_arguments_return_or_refuse_with_capability_denied() -> None:
    """VF-003: depth 1 and 300 return; depth 600 returns or refuses; no generic exception."""
    mcp_call, registry = _registry()
    boundary = importlib.import_module("ocor_runtime.c2.mcp_boundary")
    for depth in (1, 300):
        arguments = _nested(depth, 0)
        for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
            result = entry(
                tool_name="get-vessel",
                arguments=arguments,
                governed_context_ref=CONTEXT_REF,
                registry=registry,
            )
            assert result["tool_name"] == "get-vessel"
            assert result["governed_context_ref"] == CONTEXT_REF
    deep = json.loads('{"x":' * 600 + "0" + "}" * 600)
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        try:
            result = entry(
                tool_name="get-vessel",
                arguments=deep,
                governed_context_ref=CONTEXT_REF,
                registry=registry,
            )
        except mcp_call.McpCallError as exc:
            assert exc.reason_code == "CAPABILITY_DENIED"
        else:
            assert result["tool_name"] == "get-vessel"
    buried = _nested(300, {"governed_context_ref": "x"})
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        with pytest.raises(mcp_call.McpCallError) as excinfo:
            entry(
                tool_name="get-vessel",
                arguments=buried,
                governed_context_ref=CONTEXT_REF,
                registry=registry,
            )
        assert _reason(excinfo) == "CAPABILITY_DENIED"
    over = _nested(4097, 0)
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        with pytest.raises(mcp_call.McpCallError) as excinfo:
            entry(
                tool_name="get-vessel",
                arguments=over,
                governed_context_ref=CONTEXT_REF,
                registry=registry,
            )
        assert _reason(excinfo) == "CAPABILITY_DENIED"
    cyclic: dict[str, Any] = {}
    cyclic["self"] = cyclic
    for entry in (mcp_call.call_tool, boundary.admit_mcp_tool_call):
        with pytest.raises(mcp_call.McpCallError) as excinfo:
            entry(
                tool_name="get-vessel",
                arguments=cyclic,
                governed_context_ref=CONTEXT_REF,
                registry=registry,
            )
        assert _reason(excinfo) == "CAPABILITY_DENIED"

def test_duplicate_tool_names_fail_closed() -> None:
    documents = _with_contracts(_contract("urn:ocor:alias:get-vessel"))
    with pytest.raises(C1Error) as excinfo:
        _descriptor(documents)
    assert any(item.code == DiagnosticCode.TYPE_ERROR for item in excinfo.value.diagnostics)

def test_external_dangling_and_foreign_dialect_refs_fail() -> None:
    document = _bare_descriptor()
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    external = copy.deepcopy(document)
    external["tools"][0]["inputSchema"]["properties"]["name"] = {"$ref": "https://example.invalid/schema.json"}
    dangling = copy.deepcopy(document)
    dangling["tools"][0]["inputSchema"]["properties"]["name"] = {"$ref": "#/$defs/missing"}
    foreign = copy.deepcopy(document)
    foreign["tools"][0]["inputSchema"]["$schema"] = "https://json-schema.org/draft/2019-09/schema"
    for candidate in (external, dangling, foreign):
        with pytest.raises(profile.McpProfileError):
            _validate(candidate)
    accepted = copy.deepcopy(document)
    accepted["tools"][0]["inputSchema"]["$schema"] = DRAFT_2020
    _validate(accepted)
    accepted["tools"][0]["inputSchema"]["$schema"] = DRAFT_2020 + "#"
    _validate(accepted)

def test_fixture_is_the_pinned_2026_07_28_schema() -> None:
    """External dependency policy: exact version, source, licence and sha256."""
    schema_bytes = (FIXTURE / "schema.json").read_bytes()
    changelog = (FIXTURE / "changelog.mdx").read_bytes()
    licence = (FIXTURE / "LICENSE").read_bytes()
    assert hashlib.sha256(schema_bytes).hexdigest() == SCHEMA_SHA256
    assert hashlib.sha256(changelog).hexdigest() == CHANGELOG_SHA256
    assert hashlib.sha256(licence).hexdigest() == LICENSE_SHA256
    record = (FIXTURE / "DEPENDENCY.md").read_text(encoding="utf-8")
    assert REVISION in record
    assert "Apache-2.0" in record
    assert SCHEMA_SHA256 in record
    assert CHANGELOG_SHA256 in record
    assert "https://modelcontextprotocol.io/specification/2026-07-28/changelog" in record

def test_generated_tools_match_the_official_tool_schema_and_resolve_refs() -> None:
    """(a) every generated tool is a Tool of revision 2026-07-28; $ref resolve in-document."""
    document, _ = _descriptor(_with_contracts(_contract("urn:ocor:contract:arrive-vessel")))
    _validate(document)
    names = [tool["name"] for tool in document["tools"]]
    assert names == ["arrive-vessel", "get-vessel"]
    assert names == sorted(names)
    get_vessel = next(tool for tool in document["tools"] if tool["name"] == "get-vessel")
    assert get_vessel["inputSchema"]["type"] == "object"
    assert get_vessel["outputSchema"]["properties"]["vessel"]["$ref"] == "#/$defs/urn.ocor.type.vessel"
    assert "$defs" not in document
    assert "urn.ocor.type.vessel" in get_vessel["outputSchema"]["$defs"]
    assert get_vessel["annotations"]["riskClass"] == "R0"
    assert "governed_context_ref" not in get_vessel["inputSchema"].get("properties", {})

def test_input_schema_cannot_overwrite_governed_context_ref() -> None:
    """ADD v1.3 line 382: the projected input schema drops a top-level overwrite.

    MCP-TOOL-SCHEMA-AUTONOMO (2026-11-15): the generated descriptor carries a
    cross-tree ``$ref`` and is now rejected, so the profile check runs on a
    bare self-contained descriptor that plants the transport field.
    """
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    documents = _with_contracts(
        _contract(
            "urn:ocor:contract:context-overwrite",
            input_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "governed_context_ref": {"type": "string"},
                },
                "required": ["name", "governed_context_ref"],
            },
        )
    )
    document, _ = _descriptor(documents)
    tool = next(item for item in document["tools"] if item["name"] == "context-overwrite")
    assert "governed_context_ref" not in tool["inputSchema"].get("properties", {})
    assert tool["inputSchema"].get("required") == ["name"]
    planted = _bare_descriptor()
    planted_body = planted["tools"][0]["inputSchema"]
    planted_body["properties"] = {
        "name": {"type": "string"},
        "governed_context_ref": {"type": "string"},
    }
    planted_body["required"] = ["name", "governed_context_ref"]
    with pytest.raises(profile.McpProfileError, match="cannot overwrite"):
        _validate(planted)
    clean = copy.deepcopy(planted)
    del clean["tools"][0]["inputSchema"]["properties"]["governed_context_ref"]
    clean["tools"][0]["inputSchema"]["required"] = ["name"]
    _validate(clean)

def test_instance_data_does_not_validate_a_non_schema_target() -> None:
    """const, enum and default are instance data, not schema keywords."""
    document = _bare_descriptor()
    body = document["tools"][0]["inputSchema"]
    if not isinstance(body, dict):
        raise AssertionError("input schema is not an object")
    body["const"] = {"$ref": "#/$defs/missing"}
    body["default"] = {"$ref": "#/$defs/missing"}
    body["enum"] = [{"$ref": "https://example.invalid/%20"}, {"$ref": "#/$defs/%"}]
    _validate(document)

def test_non_object_input_schema_fails_closed() -> None:
    documents = _with_contracts(_contract("urn:ocor:contract:bare-name", input_schema={"type": "string"}))
    with pytest.raises(C1Error) as excinfo:
        _descriptor(documents)
    assert any(item.code == DiagnosticCode.TYPE_ERROR for item in excinfo.value.diagnostics)

def test_property_names_and_instance_data_are_not_schema_keywords() -> None:
    """VF-002: names and instance data may contain keyword spellings without being keywords."""
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"] = {
        "type": "object",
        "properties": {
            "$ref": {"type": "string"},
            "$schema": {"type": "string"},
            "$dynamicRef": {"type": "string"},
            "$recursiveRef": {"type": "string"},
        },
        "default": {
            "$ref": "https://example.invalid/not-a-keyword",
            "$schema": {"type": "string"},
            "$dynamicRef": "#ignored",
        },
        "const": {"$recursiveRef": "#ignored", "$schema": {}},
        "enum": [{"$ref": "https://example.invalid/also-data"}, {"$schema": []}],
    }
    _validate(document)

def test_registry_rejects_a_second_registration_and_non_json_records() -> None:
    mcp_call = importlib.import_module("ocor_runtime.c8.mcp_call")
    registry = mcp_call.GovernedContextRegistry()
    registry.register(CONTEXT_REF, {"tenant_id": "fleet"})
    with pytest.raises(Exception) as excinfo:
        registry.register(CONTEXT_REF, {"tenant_id": "other"})
    assert _reason(excinfo) == "CAPABILITY_DENIED"
    for bad in ({"value": float("nan")}, {"value": "\ud800"}, {"value": b"bytes"}, ["not-an-object"]):
        fresh = mcp_call.GovernedContextRegistry()
        with pytest.raises(Exception) as excinfo:
            fresh.register(CONTEXT_REF, bad)
        assert _reason(excinfo) == "CAPABILITY_DENIED"

def test_revision_constant_lives_only_in_the_c1_generator() -> None:
    """One constant, in the C1 generator. The descriptor reports it under x-ocor-."""
    codegen = importlib.import_module("ocor_runtime.c1.codegen")
    assert codegen.MCP_PROTOCOL_REVISION == REVISION
    source_root = ROOT / "ocor-runtime/src/ocor_runtime"
    generator = (source_root / "c1/codegen.py").read_text(encoding="utf-8")
    assert generator.count(f'MCP_PROTOCOL_REVISION = "{REVISION}"') == 1
    for path in sorted(source_root.rglob("*.py")):
        if path.name == "codegen.py":
            continue
        assert "MCP_PROTOCOL_REVISION" not in path.read_text(encoding="utf-8")
    document, first = _descriptor()
    _, second = _descriptor()
    assert first == second
    assert document["x-ocor-mcp-protocol-revision"] == REVISION
    assert set(document["x-ocor-release"]) == {
        "ontologyRelease",
        "irDigest",
        "compilerVersion",
        "mappingVersion",
    }

def test_schema_bounds_surrogates_and_non_finite_numbers_fail_closed() -> None:
    document, _ = _descriptor()
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    deep = copy.deepcopy(document)
    node = deep["tools"][0]["inputSchema"]
    for _ in range(40):
        node["properties"] = {"child": {"type": "object"}}
        node = node["properties"]["child"]
    wide = copy.deepcopy(document)
    wide["tools"][0]["inputSchema"]["properties"] = {f"p{index}": {"type": "string"} for index in range(5000)}
    surrogate = copy.deepcopy(document)
    surrogate["tools"][0]["description"] = "bad \ud800 name"
    non_finite = copy.deepcopy(document)
    non_finite["x-probe"] = float("nan")
    for candidate in (deep, wide, surrogate, non_finite):
        with pytest.raises(profile.McpProfileError):
            _validate(candidate)

def test_tool_order_is_the_emitted_name_and_a_reversed_list_fails() -> None:
    """(b) tools/list order is deterministic by emitted name, not by source order."""
    document, _ = _descriptor(_with_contracts(_contract("urn:ocor:contract:arrive-vessel")))
    assert [tool["name"] for tool in document["tools"]] == ["arrive-vessel", "get-vessel"]
    reversed_tools = dict(document)
    reversed_tools["tools"] = list(reversed(document["tools"]))
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    with pytest.raises(profile.McpProfileError):
        _validate(reversed_tools)

