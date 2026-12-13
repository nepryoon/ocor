"""Shared helpers for the OCOR-DEV-REM-0063 tests.

The module name does not start with ``test_``, so collection does not run it.
"""


from __future__ import annotations

import ast
import copy
import hashlib
import importlib
import re
import importlib.util
import inspect
import json
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any

import pytest

from ocor_runtime.c1.ports import C1Error, DiagnosticCode

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "ocor-runtime/tests/fixtures/mcp/2026-07-28"
PROFILE = ROOT / "docs/development_plan/OCOR_MCP_2026-07-28_PROFILE.md"
SCHEMA_SHA256 = "edbb197ed0f92e90d658866e23cf76f107df0caac5ce25c2b9e64e1ca9a6314a"
CHANGELOG_SHA256 = "b327e576f4c96b34e92f338f8ffefc35e13d0e953ab76bdb3aab342d104c8e53"
LICENSE_SHA256 = "0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a"
REVISION = "2026-07-28"
DRAFT_2020 = "https://json-schema.org/draft/2020-12/schema"
CONTEXT_REF = "urn:sha256:" + "ab" * 32


def _fleet() -> ModuleType:
    path = Path(__file__).with_name("test_ocor_dev_rem_0047.py")
    spec = importlib.util.spec_from_file_location("rem0047_fleet_for_rem0063", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load the fleet compiler fixture from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _descriptor(documents: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], bytes]:
    fleet = _fleet()
    request = fleet.oac_request(documents=documents) if documents is not None else fleet.oac_request()
    release = fleet.compiler().build(request)
    files = fleet.c1("codegen").IrArtifactGenerator().render(release)
    raw = files["urn:ocor:package:fleet:mcp-descriptor"]
    document = json.loads(raw)
    if not isinstance(document, dict):
        raise AssertionError("generated MCP descriptor is not an object")
    return document, raw


def _contract(
    contract_id: str,
    *,
    input_schema: Mapping[str, Any] | None = None,
    output_schema: Mapping[str, Any] | None = None,
    kind: str = "MCP_TOOL",
) -> dict[str, Any]:
    return {
        "construct": "ContractDefinition",
        "contract_id": contract_id,
        "kind": kind,
        "input_schema": dict(input_schema or {"type": "object", "properties": {"name": {"type": "string"}}}),
        "output_schema": dict(output_schema or {"type": "object"}),
        "error_model": ["CAPABILITY_DENIED"],
        "effect_class": "READ_ONLY",
        "risk_class": "R1",
        "policy_refs": [],
        "approval_refs": [],
        "version": "1.0.0",
    }


def _with_contracts(*contracts: Mapping[str, Any]) -> dict[str, Any]:
    fleet = _fleet()
    documents = copy.deepcopy(fleet.oac_documents())
    documents["module.yaml"]["definitions"].extend(contracts)
    return documents


def _official_schema() -> dict[str, Any]:
    schema = json.loads((FIXTURE / "schema.json").read_text(encoding="utf-8"))
    if not isinstance(schema, dict):
        raise AssertionError("official MCP schema fixture is not an object")
    return schema


def _validate(document: Mapping[str, Any], *, expected_revision: str = REVISION) -> None:
    profile = importlib.import_module("ocor_runtime.c1.mcp_profile")
    profile.validate_mcp_descriptor(document, _official_schema(), expected_revision=expected_revision)


def _reason(excinfo: pytest.ExceptionInfo[BaseException]) -> str:
    return str(getattr(excinfo.value, "reason_code", ""))




























def _registry() -> Any:
    mcp_call = importlib.import_module("ocor_runtime.c8.mcp_call")
    registry = mcp_call.GovernedContextRegistry()
    record = {"tenant_id": "fleet", "nested": {"purpose": "query"}}
    registry.register(CONTEXT_REF, record)
    record["tenant_id"] = "changed-after-register"
    record["nested"]["purpose"] = "changed-after-register"
    return mcp_call, registry










def _bare_descriptor() -> dict[str, Any]:
    return {
        "x-ocor-mcp-protocol-revision": REVISION,
        "tools": [
            {
                "name": "get-vessel",
                "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}},
                "outputSchema": {"type": "object"},
            }
        ],
    }
















def _choices_descriptor() -> dict[str, Any]:
    """A tool schema whose anyOf list has indexes 0 through 10."""
    document = _bare_descriptor()
    document["tools"][0]["inputSchema"]["$defs"] = {
        "choices": {"anyOf": [{"type": "string", "const": str(index)} for index in range(11)]}
    }
    return document












def _nested(depth: int, leaf: object) -> object:
    node = leaf
    for _ in range(depth):
        node = {"x": node}
    return node






def _with_ref(ref: str, definitions: Mapping[str, Any], *, field: str = "inputSchema") -> dict[str, Any]:
    """Point one tool schema at ``ref``. Definitions live inside that tool schema."""
    document = _bare_descriptor()
    schema = document["tools"][0][field]
    if not isinstance(schema, dict):
        raise AssertionError("tool schema is not an object")
    schema["$defs"] = dict(definitions)
    schema["properties"] = {"name": {"$ref": ref}}
    return document


# VF-001 class: percent-decode the fragment (UTF-8), then apply JSON Pointer escapes.
# The three verdict positives are space, pi and the encoded dollar. The other rows are
# the same class: hex case, an encoded separator, tilde before and after encoding,
# raw characters, plus, and a single percent-decode.
_ENCODED_POINTERS = (
    ("space", "#/$defs/a%20b", {"a b": {"type": "string"}}),
    ("pi", "#/$defs/%CF%80", {"π": {"type": "string"}}),
    ("pi-lower", "#/$defs/%cf%80", {"π": {"type": "string"}}),
    ("dollar", "#/%24defs/foo", {"foo": {"type": "integer"}}),
    ("encoded-slash", "#%2F$defs/a%20b", {"a b": {"type": "string"}}),
    ("tilde-slash", "#/$defs/a~1b", {"a/b": {"type": "string"}}),
    ("tilde-slash-encoded", "#/$defs/a%7E1b", {"a/b": {"type": "string"}}),
    ("tilde-literal", "#/$defs/a~0b", {"a~b": {"type": "string"}}),
    ("tilde-literal-encoded", "#/$defs/a%7E0b", {"a~b": {"type": "string"}}),
    ("tilde-order", "#/$defs/~01", {"~1": {"type": "string"}}),
    ("raw-space", "#/$defs/a b", {"a b": {"type": "string"}}),
    ("raw-pi", "#/$defs/π", {"π": {"type": "string"}}),
    ("plus-is-not-space", "#/$defs/a+b", {"a+b": {"type": "string"}}),
    ("single-decode", "#/$defs/a%2520b", {"a%20b": {"type": "string"}}),
    ("boolean-true", "#/$defs/flag", {"flag": True}),
    ("boolean-false", "#/$defs/flag", {"flag": False}),
    ("empty-object", "#/$defs/open", {"open": {}}),
    ("integer-schema", "#/$defs/count", {"count": {"type": "integer"}}),
    ("all-of", "#/$defs/bundle", {"bundle": {"allOf": [{"type": "string"}]}}),
)










# Truncated escapes, non-hex escapes, and byte sequences that are not UTF-8.
_MALFORMED_FRAGMENTS = (
    "#/$defs/%",
    "#/$defs/%2",
    "#/$defs/%ZZ",
    "#/$defs/%2G",
    "#/$defs/a%",
    "#/$defs/%C3",
    "#/$defs/%C3%28",
    "#/$defs/%C0%80",
    "#/$defs/%ED%A0%80",
    "#/$defs/%80",
    "#not-a-pointer",
    "#%2e%2e",
)




# Class: the undecoded token is a real key whose value is a 2020-12 schema.
# referencing 0.37.0 resolves the loose percent spellings below. Those rows
# are accepted. A lookup that is PointerToNowhere stays a typed refusal for
# the recorded percent-encoding or UTF-8 reason.
# Members: truncated escape, non-hex, incomplete UTF-8, bad continuation,
# overlong, surrogate, lone continuation, the same bytes after other text,
# a bad escape after a well-formed encoding, and a bad escape that is not
# the last pointer segment.
# Spellings the probe resolved. The other 9 rows stay refused.
_PLANTED_LIBRARY_ACCEPTS = frozenset(
    {
        "#/$defs/%",
        "#/$defs/%2",
        "#/$defs/%ZZ",
        "#/$defs/%2G",
        "#/$defs/a%",
        "#/$defs/a%ZZb",
        "#/$defs/%ZZ/properties/name",
    }
)
_PLANTED_MALFORMED_FRAGMENTS = (
    ("truncated-percent", "#/$defs/%", {"%": {"type": "string"}}, "percent-encoding"),
    ("truncated-digit", "#/$defs/%2", {"%2": {"type": "string"}}, "percent-encoding"),
    ("non-hex", "#/$defs/%ZZ", {"%ZZ": {"type": "string"}}, "percent-encoding"),
    ("non-hex-digit", "#/$defs/%2G", {"%2G": {"type": "string"}}, "percent-encoding"),
    ("trailing-percent", "#/$defs/a%", {"a%": {"type": "string"}}, "percent-encoding"),
    ("embedded-non-hex", "#/$defs/a%ZZb", {"a%ZZb": {"type": "string"}}, "percent-encoding"),
    ("incomplete-utf8", "#/$defs/%C3", {"%C3": {"type": "string"}}, "UTF-8"),
    ("incomplete-utf8-lower", "#/$defs/%c3", {"%c3": {"type": "string"}}, "UTF-8"),
    ("bad-continuation", "#/$defs/%C3%28", {"%C3%28": {"type": "string"}}, "UTF-8"),
    ("overlong", "#/$defs/%C0%80", {"%C0%80": {"type": "string"}}, "UTF-8"),
    ("surrogate", "#/$defs/%ED%A0%80", {"%ED%A0%80": {"type": "string"}}, "UTF-8"),
    ("surrogate-lower", "#/$defs/%ed%a0%80", {"%ed%a0%80": {"type": "string"}}, "UTF-8"),
    ("lone-continuation", "#/$defs/%80", {"%80": {"type": "string"}}, "UTF-8"),
    ("embedded-continuation", "#/$defs/a%80b", {"a%80b": {"type": "string"}}, "UTF-8"),
    (
        "after-valid-encoding",
        "#/$defs/a%20b/%",
        {"a%20b": {"%": {"type": "string"}}},
        "percent-encoding",
    ),
    (
        "non-final-segment",
        "#/$defs/%ZZ/properties/name",
        {"%ZZ": {"type": "object", "properties": {"name": {"type": "string"}}}},
        "percent-encoding",
    ),
)
















# VF-002 class: the resolved target must be a JSON Schema 2020-12 schema.
# Booleans, {}, an integer schema and allOf are accepted above. These are not.
_NON_SCHEMA_TARGETS = (
    ("number", 7),
    ("float", 1.5),
    ("string", "not-a-schema"),
    ("empty-string", ""),
    ("null", None),
    ("empty-array", []),
    ("array", [{"type": "string"}]),
    ("bad-type", {"type": "not-a-json-schema-type"}),
    ("type-number", {"type": 1}),
    ("type-boolean", {"type": True}),
    ("minimum-string", {"minimum": "nope"}),
)










# Cycle 3 of OCOR-DEV-REM-0063, verdict OCOR-DEV-REM-0063-19f63aeec7d1-2.
# REM-0063-CYCLE2-NO-GO (2026-11-14) option 1, and SELF-CHECK-CLASS-COVERAGE.
#
# VF-001 class: a schema a ``$ref`` actually reaches is checked with the dialect,
# local-reference and resolution rules, including a target read from instance data
# (``const``, ``default``, ``enum``, or any other non-keyword). The same rules
# already reject that schema when it sits directly under ``$defs``. Instance data
# that no ``$ref`` reaches stays data. Visited schema objects and the existing
# depth and node limits are unchanged.
# VF-002 class: after percent-decoding, every ``~`` in a JSON Pointer token must
# introduce ``~0`` or ``~1``. An incomplete escape, or any other escape, is
# ``McpProfileError`` before substitution, even when the literal key is planted.
# VF-003 class: an array index that cannot address a bounded document does not
# call an unbounded integer conversion. The refusal is ``McpProfileError``.

_DRAFT_07 = "http://json-schema.org/draft-07/schema#"
_CYCLE3_REACHED_TARGETS = (
    ("external", {"$ref": "https://example.invalid/evil.json"}),
    ("dangling", {"$ref": "#/$defs/missing"}),
    ("foreign-dialect", {"$schema": _DRAFT_07}),
    ("foreign-dialect-without-hash", {"$schema": "http://json-schema.org/draft-07/schema"}),
    ("dynamic-ref", {"$dynamicRef": "https://example.invalid/evil.json"}),
    ("recursive-ref", {"$recursiveRef": "https://example.invalid/evil.json"}),
    ("nested-external", {"properties": {"name": {"$ref": "https://example.invalid/nested.json"}}}),
    ("nested-anyof", {"anyOf": [{"$ref": "https://example.invalid/nested.json"}]}),
    ("dialect-not-a-string", {"$schema": 7}),
)
_CYCLE3_DATA_LOCATIONS = ("const", "default", "enum", "example")


def _cycle3_reached(target: object, *, location: str, field: str = "inputSchema") -> dict[str, Any]:
    """Point one tool schema at ``target`` through ``location`` or its own ``$defs``."""
    document = _bare_descriptor()
    schema = document["tools"][0][field]
    if not isinstance(schema, dict):
        raise AssertionError("tool schema is not an object")
    if location == "const":
        schema["$defs"] = {"holder": {"const": target}}
        ref = "#/$defs/holder/const"
    elif location == "default":
        schema["$defs"] = {"holder": {"default": target}}
        ref = "#/$defs/holder/default"
    elif location == "enum":
        schema["$defs"] = {"holder": {"enum": [target]}}
        ref = "#/$defs/holder/enum/0"
    elif location == "example":
        schema["$defs"] = {"holder": {"example": target}}
        ref = "#/$defs/holder/example"
    elif location == "defs":
        schema["$defs"] = {"target": target}
        ref = "#/$defs/target"
    else:
        raise AssertionError(location)
    schema["properties"] = {"name": {"$ref": ref}}
    return document


















# VF-002. The literal key is planted, so a missing-key refusal would not fire.
_CYCLE3_BAD_POINTERS = (
    ("verdict-tilde-two", "~2", "~2"),
    ("verdict-lone-tilde", "~", "~"),
    ("verdict-embedded", "a~3b", "a~3b"),
    ("tilde-three", "~3", "~3"),
    ("tilde-letter", "~a", "~a"),
    ("double-tilde", "~~", "~~"),
    ("trailing-tilde", "abc~", "abc~"),
    ("after-valid-escape", "~0~2", "~~2"),
    ("encoded-tilde-two", "%7E2", "~2"),
    ("encoded-lone-tilde", "%7E", "~"),
    ("non-final", "~2/type", "~2"),
)
_CYCLE3_GOOD_POINTERS = (
    ("verdict-escaped-two", "~02", "~2"),
    ("verdict-escaped-tilde", "~0", "~"),
    ("verdict-escaped-embedded", "a~03b", "a~3b"),
    ("tilde-then-one", "~01", "~1"),
    ("slash", "~1", "/"),
    ("slash-then-zero", "~10", "/0"),
    ("encoded-escape", "%7E0", "~"),
    ("encoded-slash", "%7E1", "/"),
)










# Cycle 4 of OCOR-DEV-REM-0063, verdict OCOR-DEV-REM-0063-660a8c6e129c-3 VF-001.
# REM-0063-CYCLE3-NO-GO (2026-11-14) option 1, and SELF-CHECK-CLASS-COVERAGE.
#
# Class: after percent-decoding, a same-document ``$ref`` fragment is either a
# JSON Pointer (the decoded text starts with ``/``) or a JSON Schema 2020-12
# plain-name anchor. The pinned ``referencing`` resolver indexes ``$anchor``
# and ``$dynamicAnchor``. This profile does too, then fails closed when two
# different schema objects carry the same name (the resolver keeps one).
# Members: an existing anchor resolves to the same schema as its JSON Pointer;
# an absent anchor is rejected; an ambiguous anchor is rejected; a
# percent-encoded fragment is classified only after decoding; an external
# reference stays rejected; a JSON Pointer stays accepted; the value landed on
# is still checked as a 2020-12 schema; the visited set and the depth bound
# stay in force. An anchor written only inside instance data is not a target.


def _cycle4_anchor_document(
    ref: str,
    definitions: Mapping[str, Any],
    *,
    field: str = "inputSchema",
) -> dict[str, Any]:
    """Point one tool schema at ``ref``. ``definitions`` join its own ``$defs``."""
    return _with_ref(ref, definitions, field=field)


def _cycle4_library_contents(
    document: Mapping[str, Any], ref: str, *, field: str = "inputSchema"
) -> Any:
    """Return the schema the pinned resolver yields for a same-document ``ref``."""
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    schema = document["tools"][0][field]
    if not isinstance(schema, Mapping):
        raise AssertionError("tool schema is not an object")
    resource = Resource.from_contents({"$schema": DRAFT_2020, **dict(schema)}, DRAFT202012)
    registry = Registry().with_resource("urn:ocor-rem0063", resource)
    contents = registry.resolver("urn:ocor-rem0063").lookup(ref).contents
    if not isinstance(contents, Mapping):
        raise AssertionError("pinned resolver did not return a schema object")
    return contents




































# Same class, after the cycle-4 review. An embedded tool schema is its own
# JSON Schema tree (MCP-TOOL-SCHEMA-AUTONOMO): a ref inside it sees anchors
# and pointers only in that schema. Two different objects with one plain name
# inside one resource are ambiguous. A nested non-empty ``$id`` is a separate
# resource. ``additionalItems`` is not a JSON Schema 2020-12 anchor applicator.


def _cycle4_embedded_tool(
    schema: Mapping[str, Any],
    *,
    field: str = "inputSchema",
    definitions: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Put ``schema`` on one tool. Definitions, when given, join its own ``$defs``.

    MCP-TOOL-SCHEMA-AUTONOMO: every tool schema is its own tree, so the
    descriptor has no ``$defs`` position for these fixtures anymore.
    """
    document = _bare_descriptor()
    placed = dict(schema)
    if definitions:
        own = placed.setdefault("$defs", {})
        if not isinstance(own, dict):
            raise AssertionError("schema $defs is not an object")
        own.update(definitions)
    document["tools"][0][field] = placed
    return document


def _assert_standalone_integer(schema: Mapping[str, Any]) -> None:
    """The pinned metaschema accepts an integer and rejects a string."""
    from jsonschema import Draft202012Validator

    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors({"x": 7})) == []
    assert list(validator.iter_errors({"x": "no"}))






































# VF-001 repair cycle 5, REM-0063-CYCLE5-NO-GO (2026-11-14).
# Class: the empty fragment ``#`` of a same-document ``$ref`` resolves on the
# current schema resource, the schema that contains the reference, identified
# by its ``$id`` when present, and not on the enclosing document when that
# document is not that resource.
# Members covered here:
# 1. a resource with ``$id`` and ``$ref`` ``#`` is accepted against itself;
# 2. the same resource stays accepted against itself in ``inputSchema``,
#    ``outputSchema``, under ``$defs``, and nested under ``inputSchema``;
# 3. an unreferenced sibling that is not a schema does not become the root;
# 4. a negative ``#/$defs/bad`` distinguishes that root from the descriptor;
# 5. JSON Pointer, plain-name anchor, percent-encoded fragment, external
#    reference and the ambiguous-anchor rule stay on the paths already green.
# Oracle: referencing 0.37.0 on the current resource. Draft202012Validator is
# the acceptance counterproof. A percent-encoded anchor spelling is refused:
# the library does not decode anchor names (ORACLE-CONFLICT A1). It is not
# compared with the decoded plain name.
# SELF-CHECK-CLASS-COVERAGE. SELF-CHECK-ORACOLO.

_CYCLE5_ID = "https://example.invalid/independent.json"
_CYCLE5_EXTERNAL = "https://example.invalid/other.json"
_CYCLE5_LOCATIONS = ("inputSchema", "outputSchema", "$defs", "nested")
_CYCLE5_REFS = (
    "#",
    "#/$defs/part",
    "#/$defs/p%61rt",
    "#part",
    "#p%61rt",
    "#/$defs/a%20b",
)
# referencing 0.37.0 percent-decodes pointer tokens and leaves anchor names raw.
_CYCLE5_ORACLE_FRAGMENT = {
    "#": "#",
    "#/$defs/part": "#/$defs/part",
    "#/$defs/p%61rt": "#/$defs/p%61rt",
    "#part": "#part",
    "#p%61rt": "#p%61rt",
    "#/$defs/a%20b": "#/$defs/a%20b",
    "#/$defs/bad": "#/$defs/bad",
}


def _cycle5_cases() -> list[tuple[str, str, bool, int | None, str]]:
    """Every accepted schema shape in this cycle, plus the closed negatives."""
    cases: list[tuple[str, str, bool, int | None, str]] = []
    for location in _CYCLE5_LOCATIONS:
        for with_id in (False, True):
            for sibling in (None, 7):
                for ref in _CYCLE5_REFS:
                    cases.append(("matrix", location, with_id, sibling, ref))
        cases.append(("external", location, True, None, _CYCLE5_EXTERNAL))
        cases.append(("foreign-root", location, True, None, "#/$defs/bad"))
    cases.append(("ambiguous", "inputSchema", False, None, "#part"))
    return cases


_CYCLE5_CASES = _cycle5_cases()


def _cycle5_case_id(case: tuple[str, str, bool, int | None, str]) -> str:
    kind, location, with_id, sibling, ref = case
    return f"{kind}-{location}-id{int(with_id)}-sib{sibling}-{ref}"


def _cycle5_attach_target(holder: dict[str, Any], ref: str) -> None:
    """Put the object ``ref`` names on ``holder`` and nowhere else."""
    if ref in ("#", _CYCLE5_EXTERNAL):
        return
    definitions = holder.setdefault("$defs", {})
    if not isinstance(definitions, dict):
        raise AssertionError("$defs is not an object")
    if ref in ("#/$defs/part", "#/$defs/p%61rt"):
        definitions["part"] = {"type": "integer"}
    elif ref in ("#part", "#p%61rt"):
        definitions["holder"] = {"$anchor": "part", "type": "integer"}
    elif ref == "#/$defs/a%20b":
        definitions["a b"] = {"type": "integer"}
    elif ref == "#/$defs/bad":
        definitions["bad"] = 7
    else:
        raise AssertionError(ref)


def _cycle5_place(document: dict[str, Any], location: str, schema: dict[str, Any]) -> None:
    """Install ``schema`` at one of the four class positions."""
    if location == "inputSchema":
        document["tools"][0]["inputSchema"] = schema
    elif location == "outputSchema":
        document["tools"][0]["outputSchema"] = schema
    elif location == "$defs":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "$defs": {"sub": schema},
        }
    elif location == "nested":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "properties": {"inner": schema},
        }
    else:
        raise AssertionError(location)


def _cycle5_placed(document: Mapping[str, Any], location: str) -> dict[str, Any]:
    """Return the schema object installed by :func:`_cycle5_place`."""
    tool = document["tools"][0]
    if not isinstance(tool, dict):
        raise AssertionError("tool is not an object")
    if location == "inputSchema":
        placed = tool["inputSchema"]
    elif location == "outputSchema":
        placed = tool["outputSchema"]
    elif location == "$defs":
        wrapper = tool["inputSchema"]
        if not isinstance(wrapper, dict):
            raise AssertionError("input schema is not an object")
        defs = wrapper["$defs"]
        if not isinstance(defs, dict):
            raise AssertionError("$defs is not an object")
        placed = defs["sub"]
    elif location == "nested":
        body = tool["inputSchema"]
        if not isinstance(body, dict):
            raise AssertionError("input schema is not an object")
        properties = body["properties"]
        if not isinstance(properties, dict):
            raise AssertionError("properties is not an object")
        placed = properties["inner"]
    else:
        raise AssertionError(location)
    if not isinstance(placed, dict):
        raise AssertionError("placed schema is not an object")
    return placed


def _cycle5_document(
    kind: str,
    location: str,
    with_id: bool,
    sibling: int | None,
    ref: str,
) -> dict[str, Any]:
    """Build one generated descriptor. Targets live on the current resource."""
    document = _bare_descriptor()
    if kind == "ambiguous":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "$defs": {
                "local": {"$anchor": "part", "type": "integer"},
                "remote": {"$anchor": "part", "type": "string"},
            },
            "properties": {"n": {"$ref": "#part"}},
        }
        return document
    if kind == "foreign-root":
        schema = {
            "$id": _CYCLE5_ID,
            "type": "object",
            "$defs": {"bad": 7},
            "properties": {"n": {"$ref": "#/$defs/bad"}},
        }
        _cycle5_place(document, location, schema)
        return document
    schema = {
        "type": "object",
        "required": ["n"],
        "properties": {
            "n": {"type": "integer"},
            "next": {"$ref": ref},
        },
    }
    if with_id:
        schema["$id"] = _CYCLE5_ID
        _cycle5_attach_target(schema, ref)
    _cycle5_place(document, location, schema)
    root = _cycle5_root(document, location)
    if not with_id:
        _cycle5_attach_target(root, ref)
    if sibling is not None:
        root.setdefault("default", {})["unreferenced"] = sibling
    return document


def _cycle5_root(document: Mapping[str, Any], location: str) -> dict[str, Any]:
    """The autonomous tool schema resource that owns the placed schema."""
    if location in ("inputSchema", "outputSchema"):
        root = document["tools"][0][location]
    else:
        root = document["tools"][0]["inputSchema"]
    if not isinstance(root, dict):
        raise AssertionError("tool schema is not an object")
    return root


def _cycle5_current_resource(
    document: Mapping[str, Any],
    kind: str,
    location: str,
    with_id: bool,
) -> Mapping[str, Any]:
    """The resource referencing must use: the ``$id`` schema, else the tool schema."""
    if kind == "ambiguous" or not with_id:
        return _cycle5_root(document, location)
    return _cycle5_placed(document, location)


def _cycle5_lookup(resource: Mapping[str, Any], ref: str) -> tuple[Any, BaseException | None]:
    """Resolve ``ref`` with referencing 0.37.0. The oracle does not rewrite it."""
    import importlib.metadata
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    if importlib.metadata.version("referencing") != "0.37.0":
        raise AssertionError("cycle-5 oracle is referencing 0.37.0")
    body = dict(resource)
    body.setdefault("$schema", DRAFT_2020)
    uri = body.get("$id")
    if not isinstance(uri, str) or not uri:
        uri = "urn:ocor-rem0063"
    registry = Registry().with_resource(uri, Resource.from_contents(body, DRAFT202012))
    fragment = _CYCLE5_ORACLE_FRAGMENT.get(ref, ref)
    try:
        return registry.resolver(uri).lookup(fragment).contents, None
    except Exception as exc:
        return None, exc


def _cycle5_library_accepts(contents: Any, error: BaseException | None) -> bool:
    """True when the oracle target exists and Draft 2020-12 accepts it as a schema."""
    if error is not None or contents is None:
        return False
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    try:
        Draft202012Validator.check_schema(contents)
    except (SchemaError, TypeError, ValueError):
        return False
    return True


def _cycle5_counterproof(schema: Mapping[str, Any], ref: str) -> None:
    """Draft202012Validator accepts a good instance and rejects a bad one.

    The instance check uses the original reference. REM-0063-CYCLE10-ORACLE-CONFLICT
    A1: the counterproof does not replace ``#p%61rt`` with ``#part``.
    """
    from jsonschema import Draft202012Validator

    body = copy.deepcopy(dict(schema))
    properties = body.get("properties")
    if not isinstance(properties, dict):
        raise AssertionError("counterproof schema has no properties")
    nxt = properties.get("next")
    if not isinstance(nxt, dict):
        raise AssertionError("counterproof schema has no next")
    nxt["$ref"] = _CYCLE5_ORACLE_FRAGMENT.get(ref, ref)
    if ref == "#":
        good: dict[str, Any] = {"n": 1, "next": {"n": 2}}
        bad: dict[str, Any] = {"n": 1, "next": {"n": "bad"}}
    else:
        good = {"n": 1, "next": 2}
        bad = {"n": 1, "next": "bad"}
    validator = Draft202012Validator(body)
    assert list(validator.iter_errors(good)) == []
    assert list(validator.iter_errors(bad))


def _cycle5_expect_target(contents: Any, ref: str, *, with_id: bool) -> None:
    """The oracle object for ``ref`` is the current resource or its definition."""
    if not isinstance(contents, dict):
        raise AssertionError(f"oracle target for {ref} is not an object")
    if ref == "#":
        if with_id:
            assert contents.get("$id") == _CYCLE5_ID
        else:
            assert "$id" not in contents
            assert "properties" in contents or "$defs" in contents
        return
    if ref in ("#part", "#p%61rt"):
        assert contents.get("$anchor") == "part"
        return
    assert contents.get("type") == "integer"


def _cycle5_corrupt(
    document: Mapping[str, Any],
    location: str,
    with_id: bool,
    ref: str,
) -> dict[str, Any]:
    """Replace the oracle target with a non-schema so the profile must reject it."""
    corrupted = copy.deepcopy(document)
    if ref == "#":
        target = (
            _cycle5_placed(corrupted, location)
            if with_id
            else _cycle5_root(corrupted, location)
        )
        definitions = target.get("$defs")
        if isinstance(definitions, dict):
            definitions["bad"] = 7
        else:
            target["$defs"] = {"bad": 7}
        return corrupted
    holder = (
        _cycle5_placed(corrupted, location)
        if with_id
        else _cycle5_root(corrupted, location)
    )
    definitions = holder["$defs"]
    if not isinstance(definitions, dict):
        raise AssertionError("$defs is not an object")
    if ref in ("#/$defs/part", "#/$defs/p%61rt"):
        definitions["part"] = 7
    elif ref in ("#part", "#p%61rt"):
        definitions["holder"] = 7
    elif ref == "#/$defs/a%20b":
        definitions["a b"] = 7
    else:
        raise AssertionError(ref)
    return corrupted








# VF-001 repair cycle 6, REM-0063-CYCLE6-NO-GO (2026-11-15), option 1.
# Class: the current resource is the URI after joining ``$id``, not the
# presence of a lexically non-empty ``$id``. ``#`` stays the empty JSON
# Pointer on that resource. It does not become a branch that always selects
# the whole document. Members: ``$id`` ``#``; an ``$id`` that joins to the
# same URI (the same absolute URI, and ``./root.json``); a non-schema target
# rejected when referencing 0.37.0 names it and Draft202012Validator rejects
# it; an empty ``$id`` and a distinct ``$id`` stay on the paths already green.
# Oracle: referencing 0.37.0. SELF-CHECK-CLASS-COVERAGE. SELF-CHECK-ORACOLO.

_CYCLE6_URI = "https://verifier.invalid/root.json"
_CYCLE6_DISTINCT = "https://example.invalid/independent.json"
_CYCLE6_LOCATIONS = ("inputSchema", "outputSchema", "$defs", "nested")
_CYCLE6_IDENTIFIERS = (
    "#",
    "",
    _CYCLE6_URI,
    "./root.json",
    _CYCLE6_DISTINCT,
    "child.json",
)
_CYCLE6_REFS = ("#", "#/$defs/part", "#/$defs/p%61rt", "#part", "#p%61rt")
_CYCLE6_ORACLE_FRAGMENT = {
    "#": "#",
    "#/$defs/part": "#/$defs/part",
    "#/$defs/p%61rt": "#/$defs/p%61rt",
    "#part": "#part",
    "#p%61rt": "#p%61rt",
}


def _cycle6_same_resource(identifier: str) -> bool:
    """True when ``identifier`` joins to the parent URI on the governed Python."""
    from urllib.parse import urljoin

    if identifier == "":
        return True
    return urljoin(_CYCLE6_URI, identifier) == _CYCLE6_URI


def _cycle6_cases() -> list[tuple[str, str, str, int | None]]:
    """Locations, identifiers, fragments and the non-schema sibling.

    ``sibling`` is ``7`` or absent. It is a ``$defs`` entry of the descriptor,
    beside the schema under test, the same class member as cycle 5.
    """
    return [
        (location, identifier, ref, sibling)
        for sibling in (None, 7)
        for location in _CYCLE6_LOCATIONS
        for identifier in _CYCLE6_IDENTIFIERS
        for ref in _CYCLE6_REFS
    ]


_CYCLE6_CASES = _cycle6_cases()


def _cycle6_case_id(case: tuple[str, str, str, int | None]) -> str:
    location, identifier, ref, sibling = case
    label = identifier if identifier else "empty"
    suffix = "" if sibling is None else "-sibling"
    return f"{location}-{label}-{ref}{suffix}"


def _cycle6_descriptor() -> dict[str, Any]:
    return {
        "x-ocor-mcp-protocol-revision": REVISION,
        "tools": [
            {
                "name": "probe",
                "inputSchema": {"type": "object"},
                "outputSchema": {"type": "object"},
            }
        ],
    }


def _cycle6_attach(owner: dict[str, Any], ref: str) -> None:
    """Put the object ``ref`` names on the resource that owns the reference."""
    if ref == "#":
        return
    definitions = owner.setdefault("$defs", {})
    if not isinstance(definitions, dict):
        raise AssertionError("$defs is not an object")
    if ref in ("#/$defs/part", "#/$defs/p%61rt"):
        definitions["part"] = {"type": "integer"}
    elif ref in ("#part", "#p%61rt"):
        definitions["anchor"] = {"$anchor": "part", "type": "integer"}
    else:
        raise AssertionError(ref)


def _cycle6_place(
    document: dict[str, Any], location: str, parent: dict[str, Any]
) -> None:
    """Install ``parent`` at one class position. ``nested`` sits under properties."""
    if location == "inputSchema":
        document["tools"][0]["inputSchema"] = parent
    elif location == "outputSchema":
        document["tools"][0]["outputSchema"] = parent
    elif location == "$defs":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "$defs": {"root": parent},
        }
    elif location == "nested":
        document["tools"][0]["inputSchema"] = {
            "type": "object",
            "properties": {"inner": parent},
        }
    else:
        raise AssertionError(location)


def _cycle6_document(
    location: str,
    identifier: str,
    ref: str,
    sibling: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Return the descriptor, the parent resource and the schema that holds ``$ref``.

    ``sibling`` is stored beside the schema, under the descriptor ``$defs``, and
    is not part of the parent resource. A non-schema sibling must not decide a
    reference whose current resource is the parent.
    """
    document = _cycle6_descriptor()
    holder: dict[str, Any] = {
        "type": "object",
        "properties": {"n": {"type": "integer"}, "next": {"$ref": ref}},
    }
    if identifier != "":
        holder["$id"] = identifier
    parent: dict[str, Any] = {
        "$id": _CYCLE6_URI,
        "type": "object",
        "properties": {"holder": holder},
    }
    if _cycle6_same_resource(identifier):
        _cycle6_attach(parent, ref)
    else:
        _cycle6_attach(holder, ref)
    _cycle6_place(document, location, parent)
    if sibling is not None:
        if location in ("inputSchema", "outputSchema"):
            root = parent
        else:
            root = document["tools"][0]["inputSchema"]
            if not isinstance(root, dict):
                raise AssertionError("input schema is not an object")
        root.setdefault("default", {})["not_schema"] = sibling
    return document, parent, holder


def _cycle6_lookup(
    parent: Mapping[str, Any], ref: str
) -> tuple[Any, BaseException | None]:
    """Resolve ``ref`` with referencing 0.37.0 after entering the holder."""
    import importlib.metadata
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    if importlib.metadata.version("referencing") != "0.37.0":
        raise AssertionError("cycle-6 oracle is referencing 0.37.0")
    registry = Registry().with_resource(
        _CYCLE6_URI,
        Resource.from_contents(parent, DRAFT202012),
    )
    holder = registry.resolver(_CYCLE6_URI).lookup("#/properties/holder")
    fragment = _CYCLE6_ORACLE_FRAGMENT.get(ref, ref)
    try:
        return holder.resolver.lookup(fragment).contents, None
    except Exception as exc:
        return None, exc


# REM-0063-CYCLE10-NESTED-RESOURCE-RESOLUTION (2026-11-17), options A1 and B1.
# These identities are the explicit list of the 39 cycle-6 cases whose
# expectation becomes the pinned libraries on the tool schema alone.
_CYCLE6_NESTED_REALIGN_IDS = frozenset({"#", _CYCLE6_URI, "./root.json"})
_CYCLE6_NESTED_REALIGN_REFS = frozenset({"#", "#/$defs/part", "#/$defs/p%61rt"})
_CYCLE6_NESTED_REALIGN_LOCATIONS = frozenset({"$defs", "nested"})


def _cycle6_nested_realignment(location: str, identifier: str, ref: str) -> bool:
    """True for one of the 39 cases A1 names. Inputs stay the same."""
    return (
        location in _CYCLE6_NESTED_REALIGN_LOCATIONS
        and identifier in _CYCLE6_NESTED_REALIGN_IDS
        and ref in _CYCLE6_NESTED_REALIGN_REFS
    )


def _independent_tool_base(schema: object, *, index: int, field: str) -> str:
    """B1 base, computed here. No production import.

    Absent, non-string, ``""`` and an empty pre-fragment use the fixed URI.
    Every other root ``$id`` uses its pre-fragment part. A fixed URI that
    collides with any string ``$id`` in the schema is a lookup failure.
    """

    from urllib.parse import urldefrag

    fixed = f"urn:ocor:embedded-tool:{index}:{field}"
    declared = schema.get("$id") if isinstance(schema, Mapping) else None
    if isinstance(declared, str) and declared != "" and urldefrag(declared)[0] != "":
        return urldefrag(declared)[0]

    found: set[str] = set()
    seen: set[int] = set()

    def walk(node: object) -> None:
        if isinstance(node, (str, bool)) or node is None or isinstance(node, (int, float, bytes)):
            return
        identity = id(node)
        if identity in seen:
            return
        seen.add(identity)
        if isinstance(node, Mapping):
            item = node.get("$id")
            if isinstance(item, str):
                found.add(item)
            for value in node.values():
                walk(value)
            return
        if isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    for item in found:
        if item == fixed or item.rstrip("#") == fixed:
            raise LookupError("MCP schema base collides with a declared $id")
    return fixed


def _cycle6_schema_alone(document: Mapping[str, Any], ref: str) -> tuple[Any, BaseException | None]:
    """Resolve ``ref`` with referencing 0.37.0 on the tool schema alone.

    The registry pins only that schema at the independent B1 base. No nested
    ``with_resource`` and no ``PointerToNowhere`` retry. The object returned
    is the library object for that spelling.
    """
    import importlib.metadata
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    if importlib.metadata.version("referencing") != "0.37.0":
        raise AssertionError("cycle-6 oracle is referencing 0.37.0")
    schema = document["tools"][0]["inputSchema"]
    if not isinstance(schema, dict):
        raise AssertionError("tool schema is not an object")
    base = _independent_tool_base(schema, index=0, field="inputSchema")
    resource = DRAFT202012.create_resource(schema)
    resolver = Registry().with_resource(base, resource).resolver(base)
    queue: list[tuple[Any, Any]] = [(resource, resolver)]
    seen: set[tuple[int, object]] = set()
    while queue:
        current, context = queue.pop(0)
        identity = (id(current.contents), getattr(context, "_base_uri", None))
        if identity in seen:
            continue
        seen.add(identity)
        contents = current.contents
        if isinstance(contents, dict) and contents.get("$ref") == ref:
            try:
                return context.lookup(ref).contents, None
            except Exception as exc:
                return None, exc
        try:
            children = list(current.subresources())
        except (AttributeError, TypeError, ValueError):
            children = []
        for child in children:
            queue.append((child, context.in_subresource(child)))
    return None, LookupError(ref)


def _cycle6_library_accepts(contents: Any, error: BaseException | None) -> bool:
    """True when the oracle target exists and Draft 2020-12 accepts it as a schema."""
    if error is not None or not isinstance(contents, dict):
        return False
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    try:
        Draft202012Validator.check_schema(contents)
    except (SchemaError, TypeError, ValueError):
        return False
    return True


def _cycle6_ruin(contents: dict[str, Any]) -> None:
    """Make this object fail ``check_schema`` without replacing its identity.

    The object stays in place, including a ``$ref`` it contains. Clearing it
    would delete that reference, so a later profile run would no longer land
    on the resource ``#`` names when the resource is not a tool schema.
    """
    contents["type"] = 7










def _cycle6_tool_schema_hides_ruin(location: str) -> bool:
    """True when the oracle object sits inside a tool schema.

    ``inputSchema`` and ``outputSchema`` are checked again at the end of
    ``validate_mcp_descriptor``. Ruining an object inside them makes that check
    fail even when ``$ref`` landed on a different object. ``$defs`` does not.
    """
    return location in ("inputSchema", "outputSchema", "nested")




# Review repair of OCOR-DEV-REM-0063-2018893ae8f3-pre, findings P1 and P2.
# The resource identifier strips a trailing empty fragment before urljoin,
# matching referencing 0.37.0 Resource.id. A relative identifier is joined
# once, when the resource is entered.

_CYCLE6_P1_ROOTS = (None, "", "urn:ocor:root", "https://verifier.invalid/root.json#")
_CYCLE6_P1_REFS = ("#", "#/$defs/part", "#part")


def _cycle6_p1_children(root_id: str | None) -> tuple[str, ...]:
    """Identifiers that name the same resource as ``root_id`` after the strip."""
    if root_id is None or root_id == "":
        return ("#",)
    if root_id == "urn:ocor:root":
        return ("#", "urn:ocor:root")
    bare = root_id.rstrip("#")
    return ("#", bare, "./root.json")


def _cycle6_p1_cases() -> list[tuple[str | None, str, str, str, bool]]:
    """Root identifier, child identifier, location, fragment, and the sibling poison."""
    cases: list[tuple[str | None, str, str, str, bool]] = []
    for root_id in _CYCLE6_P1_ROOTS:
        for child_id in _cycle6_p1_children(root_id):
            for location in _CYCLE6_LOCATIONS:
                for ref in _CYCLE6_P1_REFS:
                    cases.append((root_id, child_id, location, ref, ref == "#"))
    return cases


_CYCLE6_P1_CASES = _cycle6_p1_cases()


def _cycle6_p1_case_id(case: tuple[str | None, str, str, str, bool]) -> str:
    root_id, child_id, location, ref, poison = case
    root = "absent" if root_id is None else (root_id if root_id else "empty")
    return f"{root}-{child_id}-{location}-{ref}-{poison}"


def _cycle6_p1_document(
    root_id: str | None,
    child_id: str,
    location: str,
    ref: str,
    *,
    poison: bool,
) -> dict[str, Any]:
    """A tool schema whose child ``$id`` must not leave the root resource.

    MCP-TOOL-SCHEMA-AUTONOMO: the descriptor is not a schema tree, so the
    root resource of this class is the tool schema itself. The child that
    used to replace the whole tool schema now sits inside it, keeping the
    ``$id``-join class unchanged.
    """
    document = _cycle6_descriptor()
    root: dict[str, Any] = {"type": "object", "$defs": {}}
    if root_id is not None:
        root["$id"] = root_id
    if poison:
        root["$defs"]["not_schema"] = 7
    if ref in ("#/$defs/part",):
        root["$defs"]["part"] = {"type": "integer"}
    elif ref == "#part":
        root["$defs"]["anchor"] = {"$anchor": "part", "type": "integer"}
    elif ref != "#":
        raise AssertionError(ref)
    child: dict[str, Any] = {
        "type": "object",
        "properties": {"tail": {"$ref": ref}},
    }
    if child_id != "":
        child["$id"] = child_id
    if location == "nested":
        root["properties"] = {"inner": child}
        document["tools"][0]["inputSchema"] = root
    elif location == "outputSchema":
        root["$defs"]["child"] = child
        document["tools"][0]["outputSchema"] = root
    else:
        root["$defs"]["child"] = child
        document["tools"][0]["inputSchema"] = root
    return document




_CYCLE6_P2_HOLDERS = (
    "sub/child.json",
    "./sub/child.json",
    "../other.json",
    "child.json",
)
_CYCLE6_P2_REFS = ("#/$defs/part", "#part")


def _cycle6_p2_canonical(holder_id: str) -> str:
    from urllib.parse import urljoin

    return urljoin(_CYCLE6_URI, holder_id)


def _cycle6_p2_inner_ids(holder_id: str) -> tuple[str, ...]:
    canonical = _cycle6_p2_canonical(holder_id)
    leaf = canonical.rsplit("/", 1)[-1]
    return ("#", canonical, "./" + leaf)


def _cycle6_p2_document(holder_id: str, inner_id: str, ref: str) -> dict[str, Any]:
    """A pointer reaches a schema that redeclares the holder's canonical URI."""
    part: dict[str, Any]
    if ref == "#part":
        part = {"$anchor": "part", "type": "integer"}
    else:
        part = {"type": "integer"}
    holder: dict[str, Any] = {
        "$id": holder_id,
        "type": "object",
        "$defs": {"part": part},
        "properties": {"probe": {"$ref": "#/const"}},
        "const": {
            "type": "object",
            "properties": {
                "inner": {
                    "$id": inner_id,
                    "type": "object",
                    "properties": {"self": {"$ref": ref}},
                }
            },
        },
    }
    parent: dict[str, Any] = {
        "$id": _CYCLE6_URI,
        "type": "object",
        "properties": {"holder": holder},
    }
    document = _cycle6_descriptor()
    document["tools"][0]["inputSchema"] = parent
    return document


def _cycle6_p2_cases() -> list[tuple[str, str, str]]:
    return [
        (holder_id, inner_id, ref)
        for holder_id in _CYCLE6_P2_HOLDERS
        for inner_id in _cycle6_p2_inner_ids(holder_id)
        for ref in _CYCLE6_P2_REFS
    ]


_CYCLE6_P2_CASES = _cycle6_p2_cases()






# Cycle 7 of OCOR-DEV-REM-0063, verdict OCOR-DEV-REM-0063-d70920ea901f-6 VF-001.
# REM-0063-CYCLE7-NO-GO (2026-11-15) option 1 and SELF-CHECK-ORACOLO.
#
# Class: resolution context, meaning the effective resource and base URI, is
# kept at every JSON Pointer step, including a step that crosses an intermediate
# ``$id``. References inside the reached target inherit that context and not the
# descriptor the pointer started from. The empty fragment remains the empty JSON
# Pointer and selects the effective resource. The class members cover
# ``const``, ``default`` and ``examples``; ``inputSchema`` and ``outputSchema``;
# a definition only in the nested resource and one only outside it; pointers,
# percent-encoded pointers, anchors and ``#``. The generated differential suite
# uses referencing 0.37.0 as the oracle.

_CYCLE7_BASE = "https://independent.invalid/review/root.json"
_CYCLE7_WHERE = ("inputSchema", "outputSchema", "$defs", "nested")
_CYCLE7_IDENTIFIERS = (
    "#",
    "./other/../root.json#",
    "../review/root.json",
    "child/schema.json#",
)
_CYCLE7_SLOTS = ("const", "default", "examples")
_CYCLE7_FRAGMENTS = (
    "#/$defs/only_here",
    "#/%24defs/only_here",
    "#independent_anchor",
)
_CYCLE7_AVAILABILITY = ("outer", "holder")
_CYCLE7_FIELDS = ("inputSchema", "outputSchema")
_CYCLE7_EMPTY_CASES = tuple(
    (where, identifier, poison)
    for where in _CYCLE7_WHERE
    for identifier in _CYCLE7_IDENTIFIERS
    for poison in (False, True)
)
_CYCLE7_DIFFERENTIAL_CASES = tuple(
    (slot, fragment, available_in, where)
    for slot in _CYCLE7_SLOTS
    for fragment in _CYCLE7_FRAGMENTS
    for available_in in _CYCLE7_AVAILABILITY
    for where in _CYCLE7_FIELDS
)


def _cycle7_root(mark: Mapping[str, Any]) -> dict[str, Any]:
    """The autonomous tool schema resource hosting the cycle-7 holder."""
    return {"$id": _CYCLE7_BASE, "type": "object", "$defs": {"root_mark": mark}}


def _cycle7_holder_pointer(slot: str) -> str:
    suffix = "/0" if slot == "examples" else ""
    return f"#/$defs/holder/{slot}{suffix}/target"


def _cycle7_pointer_crossing_document(
    slot: str,
    fragment: str,
    available_in: str,
    where: str,
) -> tuple[dict[str, Any], dict[str, Any], Mapping[str, Any]]:
    """One tool schema whose holder is crossed by the pointer under test.

    MCP-TOOL-SCHEMA-AUTONOMO: the descriptor has no tree, so the holder and
    the outer ``$defs`` live in the tool schema that carries the ``$ref``.
    """
    document = _bare_descriptor()
    target = {
        "type": "object",
        "properties": {"value": {"$ref": fragment}},
    }
    box = {"target": target}
    holder = {
        "$id": "review-child/holder.json",
        "type": "object",
        slot: [box] if slot == "examples" else box,
    }
    entry = {"$anchor": "independent_anchor", "type": "integer"}
    root = {
        "$id": _CYCLE7_BASE,
        "type": "object",
        "$defs": {"holder": holder},
        "$ref": _cycle7_holder_pointer(slot),
    }
    owner = root if available_in == "outer" else holder
    definitions = owner.setdefault("$defs", {})
    if not isinstance(definitions, dict):
        raise AssertionError("$defs is not an object")
    definitions["only_here"] = entry
    document["tools"][0][where] = root
    return document, holder, entry










# Repair of the cycle-7 preventive review, findings P1-P4. The class is the one
# the manual resource index and the lexical pointer filters left open: resource
# roots come from the current library resolver, an ``$id`` that does not change
# the URI stays on the current resource, numeric tokens are filtered only when
# their resolved parent is an array, and malformed schema identifiers are typed
# profile errors. Oracle: referencing 0.37.0 and RFC 6901.

_CYCLE7_REPAIR_ROOT = "https://example.invalid/root.json"
_CYCLE7_REPAIR_CHILD = "https://example.invalid/child.json"
_CYCLE7_REPAIR_BAD_IDS = ("http://[::1", "http://[zz]/x.json", "//[x")


def _cycle7_repair_pointer(*tokens: str) -> str:
    from urllib.parse import quote

    return "#/" + "/".join(quote(token, safe="~") for token in tokens)


def _cycle7_repair_decoy_descriptor(
    *,
    decoy_part: object,
    real_part: object | None,
) -> dict[str, Any]:
    """MCP-TOOL-SCHEMA-AUTONOMO: decoy and real live in the tool schema."""
    document = _bare_descriptor()
    real: dict[str, Any] = {
        "$id": _CYCLE7_REPAIR_CHILD,
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/part"}},
    }
    if real_part is not None:
        real["$defs"] = {"part": copy.deepcopy(real_part)}
    root = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "$defs": {
            "decoy": {
                "const": {
                    "$id": _CYCLE7_REPAIR_CHILD,
                    "$defs": {"part": copy.deepcopy(decoy_part)},
                }
            },
            "real": real,
        },
        "properties": {"value": {"$ref": "#/$defs/real"}},
    }
    document["tools"][0]["inputSchema"] = root
    return document
























# Cycle 8 — MCP-TOOL-SCHEMA-AUTONOMO-GENERATORE (2026-11-15). The generator
# emits one autonomous schema per tool field: every type definition it uses,
# transitively and only those, lives in its own ``$defs``; the descriptor has
# no top-level ``$defs``; a definition name clash is a typed generation error;
# two generations of the same release are byte-identical.


def _cycle8_ref_names(schema: Any, names: set[str]) -> None:
    """Collect ``#/$defs/<name>`` targets of one schema, instance data included."""
    if isinstance(schema, Mapping):
        for key, value in schema.items():
            if key == "$ref" and isinstance(value, str):
                if value.startswith("#/$defs/"):
                    names.add(value[len("#/$defs/") :])
            else:
                _cycle8_ref_names(value, names)
    elif isinstance(schema, (list, tuple)):
        for item in schema:
            _cycle8_ref_names(item, names)


_CYCLE8_ANCHOR_IDS = ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json")
_CYCLE8_ANCHOR_FRAGMENTS = ("#/$defs/private", "#/$defs/pri%76ate")
_CYCLE8_REPEAT_URI = "https://example.invalid/h.json"
_CYCLE8_NON_STRING_IDS = (7, True, 1.5, ["child.json"], {"child": "child.json"})
_CYCLE8_BRIDGE_DIRECTIONS = ("descriptor_to_tool", "tool_to_descriptor")
_CYCLE8_BRIDGE_TARGETS = ("node", "root")
_CYCLE8_BRIDGE_FIELDS = ("inputSchema", "outputSchema")
_CYCLE8_URI_COLLISION_FIELDS = ("inputSchema", "outputSchema")
_CYCLE8_URI_COLLISION_MODES = ("resolvable", "missing")
_CYCLE8_DEPTH_POSITIONS = ("root", "properties", "properties_nested", "allOf", "items")
_CYCLE8_DEPTH_ORDERS = ("defs_first", "props_first")
_CYCLE8_DEPTH_IDS = ("", "#", _CYCLE7_REPAIR_ROOT, "./root.json")
_CYCLE8_DEPTH_PLACEMENTS = ("root", "holder", "both")
_CYCLE8_DEPTH_FRAGMENTS = ("#/$defs/private", "#/$defs/pri%76ate")
_CYCLE8_DEPTH_FIELDS = ("inputSchema", "outputSchema")
_CYCLE8_DEPTH_CASES = tuple(
    (position, order, identifier, placement, fragment, field)
    for position in _CYCLE8_DEPTH_POSITIONS
    for order in _CYCLE8_DEPTH_ORDERS
    for identifier in _CYCLE8_DEPTH_IDS
    for placement in _CYCLE8_DEPTH_PLACEMENTS
    for fragment in _CYCLE8_DEPTH_FRAGMENTS
    for field in _CYCLE8_DEPTH_FIELDS
)


def _cycle8_noop_pointer_descriptor(
    *,
    field: str,
    slot: str,
    identifier: str,
    placement: str,
    fragment: str,
) -> dict[str, Any]:
    """Build the cycle-8 matrix descriptor of the cycle-7 verifier.

    A tool schema reaches ``localHolder`` through ``const``, ``default`` or
    ``examples``, and ``localHolder`` declares an ``$id`` that joins to the
    descriptor base. The inner ``$ref`` then targets ``private``, which lives
    only in the tool schema (``local``), only in the descriptor (``outer``),
    in both (``both``) or in neither (``none``).
    """

    target = {"type": "object", "properties": {"n": {"$ref": fragment}}}
    holder: dict[str, Any] = {"$id": identifier, "type": "object"}
    if slot == "examples":
        holder["examples"] = [{"novel": 0}, {"payload": target}]
        pointer = _cycle7_repair_pointer(
            "$defs", "localHolder", "examples", "1", "payload"
        )
    else:
        holder[slot] = {"payload": target}
        pointer = _cycle7_repair_pointer("$defs", "localHolder", slot, "payload")
    body: dict[str, Any] = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "$defs": {"localHolder": holder},
        "$ref": pointer,
    }
    if placement in ("local", "both"):
        body["$defs"]["private"] = {"type": "integer"}
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["tools"][0][field] = body
    if placement in ("outer", "both"):
        document["$defs"] = {"private": {"type": "string"}}
    return document


def _cycle8_anchor_descriptor(
    *,
    field: str,
    identifier: str,
    placement: str,
    fragment: str,
) -> dict[str, Any]:
    """A tool schema whose root ``$ref`` is the ``#hold`` anchor.

    ``holder`` declares an ``$id`` that joins to the descriptor base and an
    ``$anchor``. Its inner ``$ref`` targets ``private``, which lives only in
    the tool schema root (``root``), only in ``holder`` (``holder``), in both
    (``both``) or in neither (unused by this matrix).
    """
    holder: dict[str, Any] = {
        "$id": identifier,
        "$anchor": "hold",
        "type": "object",
        "properties": {"n": {"$ref": fragment}},
    }
    if placement in ("holder", "both"):
        holder["$defs"] = {"private": {"type": "integer"}}
    body: dict[str, Any] = {
        "$id": _CYCLE7_REPAIR_ROOT,
        "type": "object",
        "$ref": "#hold",
        "$defs": {"holder": holder},
    }
    if placement in ("root", "both"):
        body["$defs"]["private"] = {"type": "integer"}
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["tools"][0][field] = body
    return document


def _cycle8_repeated_id_bodies(
    *,
    placement: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Two schema trees that both declare the nested ``$id`` ``h.json``.

    The first tree reaches its ``h`` through a root ``$ref``; the inner ``$ref``
    targets ``t``, which lives only in the first (``first``) or only in the
    second (``second``) tree.
    """
    inner_first: dict[str, Any] = {
        "$id": _CYCLE8_REPEAT_URI,
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/t"}},
    }
    if placement == "first":
        inner_first["$defs"] = {"t": {"type": "integer"}}
    inner_second: dict[str, Any] = {
        "$id": _CYCLE8_REPEAT_URI,
        "type": "object",
    }
    if placement == "second":
        inner_second["$defs"] = {"t": {"type": "integer"}}
    first: dict[str, Any] = {
        "type": "object",
        "properties": {"a": {"$ref": "#/$defs/h"}},
        "$defs": {"h": inner_first},
    }
    second: dict[str, Any] = {
        "type": "object",
        "$defs": {"h": inner_second},
    }
    return first, second


def _cycle8_bridge_document(
    direction: str,
    field: str,
    target: str,
) -> dict[str, Any]:
    """Descriptor and tool schema each own a distinct definition.

    ``descriptor_to_tool``: the descriptor root carries a ``$ref`` whose
    pointer enters ``tools``, the only place the target exists; ``target``
    selects a pointer onto a tool node or onto the tool schema root.
    ``tool_to_descriptor``: the tool schema ``$ref`` points at a definition
    that lives only on the descriptor root.
    """
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["type"] = "object"
    body: dict[str, Any] = {
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/x"}},
    }
    document["tools"][0][field] = body
    # ``x`` lives only on the descriptor root, exactly the bridge of the
    # prereview probe G1/G2/G3: the tool reference resolves only when the
    # descriptor resolver leaks into the tool tree.
    document["$defs"] = {"x": {"type": "integer"}}
    if direction == "descriptor_to_tool":
        pointer = (
            f"#/tools/0/{field}"
            if target == "root"
            else f"#/tools/0/{field}/properties/n"
        )
        document["$defs"]["d"] = {"$ref": pointer}
    return document


def _cycle8_uri_collision_document(field: str, mode: str) -> dict[str, Any]:
    """An ``$id``-less tool schema whose nested ``$id`` spells the synthetic URI."""
    holder: dict[str, Any] = {
        "$id": f"urn:ocor:embedded-tool:0:{field}",
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/t"}},
    }
    if mode == "resolvable":
        holder["$defs"] = {"t": {"type": "integer"}}
    body: dict[str, Any] = {
        "type": "object",
        "properties": {"a": {"$ref": "#/$defs/h"}},
        "$defs": {"h": holder},
    }
    document = _bare_descriptor()
    document["$id"] = _CYCLE7_REPAIR_ROOT
    document["tools"][0][field] = body
    return document


def _cycle8_deep_holder() -> dict[str, Any]:
    """The holder for the deep/lateral anchor matrix."""
    return {
        "$anchor": "deep",
        "type": "object",
        "properties": {"n": {"$ref": "#/$defs/x"}},
    }


def _cycle8_depth_members(
    position: str,
    identifier: str,
    placement: str,
    fragment: str,
) -> tuple[dict[str, Any], dict[str, Any], object]:
    """Build the keyword members, the definitions and the probe instance."""
    holder: dict[str, Any] = {
        "$id": identifier,
        "$anchor": "hold",
        "type": "object",
        "properties": {"n": {"$ref": fragment}},
    }
    if placement in ("holder", "both"):
        holder["$defs"] = {"private": {"type": "integer"}}
    definitions: dict[str, Any] = {"holder": holder}
    if placement in ("root", "both"):
        definitions["private"] = {"type": "integer"}
    if position == "root":
        members = {"properties": {"a": {"$ref": "#hold"}}}
        sample: object = {"a": {"n": 11}}
    elif position == "properties":
        members = {
            "properties": {"w": {"type": "object", "properties": {"a": {"$ref": "#hold"}}}}
        }
        sample = {"w": {"a": {"n": 11}}}
    elif position == "properties_nested":
        members = {
            "properties": {
                "w": {
                    "type": "object",
                    "properties": {
                        "inner": {
                            "type": "object",
                            "properties": {"a": {"$ref": "#hold"}},
                        }
                    },
                }
            }
        }
        sample = {"w": {"inner": {"a": {"n": 11}}}}
    elif position == "allOf":
        members = {"allOf": [{"$ref": "#hold"}]}
        sample = {"n": 11}
    else:
        members = {
            "properties": {"w": {"type": "array", "items": {"$ref": "#hold"}}}
        }
        sample = {"w": [{"n": 11}]}
    return members, definitions, sample










































# Cycle 9 — VF-001 of OCOR-DEV-REM-0063-875169cae96f-8. Each JSON Schema
# resource receives the closure of the ``#/$defs`` references that resolve
# against that resource. A nested ``$id`` does not see the parent closure,
# and a definition nobody references is not emitted.


_CYCLE9_CHILD = "https://verifier.invalid/child.json"
_CYCLE9_FIELDS = ("inputSchema", "outputSchema")
_CYCLE9_SLOTS = ("properties", "allOf", "anyOf", "oneOf")
_CYCLE9_STATUS = "urn:ocor:type:vessel-status"
_CYCLE9_STATUS_NAME = "urn.ocor.type.vessel-status"
_CYCLE9_VESSEL = "urn:ocor:type:vessel"
_CYCLE9_HULL = "urn:ocor:type:hull"
_CYCLE9_PROPERTY = "urn:ocor:property:vessel-name"


def _cycle9_child(ref: str, *, nested_id: str | None) -> dict[str, Any]:
    child: dict[str, Any] = {
        "type": "object",
        "properties": {"status": {"$ref": ref}},
    }
    if nested_id is not None:
        child["$id"] = nested_id
    return child


def _cycle9_schema(slot: str, ref: str, *, nested_id: str | None) -> dict[str, Any]:
    child = _cycle9_child(ref, nested_id=nested_id)
    if slot == "properties":
        return {"type": "object", "properties": {"nested": child}}
    return {"type": "object", slot: [child]}


def _cycle9_instance(slot: str, status: str, *, nested: bool) -> dict[str, Any]:
    if slot == "properties":
        return {"nested": {"status": status}}
    if nested:
        return {"status": status}
    return {"status": status}


def _cycle9_render(field: str, schema: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if field == "inputSchema":
        contract = _contract("urn:ocor:contract:cycle9-closure", input_schema=schema)
    else:
        contract = _contract(
            "urn:ocor:contract:cycle9-closure",
            input_schema={"type": "object", "properties": {"name": {"type": "string"}}},
            output_schema=schema,
        )
    document, first = _descriptor(_with_contracts(contract))
    _, second = _descriptor(_with_contracts(contract))
    assert first == second
    tool = next(item for item in document["tools"] if item["name"] == "cycle9-closure")
    body = tool[field]
    if not isinstance(body, dict):
        raise AssertionError("rendered tool schema is not an object")
    return document, body


def _cycle9_find(schema: Mapping[str, Any], identifier: str) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None

    def visit(node: object) -> None:
        nonlocal found
        if found is not None:
            return
        if isinstance(node, Mapping):
            if node.get("$id") == identifier and isinstance(node, dict):
                found = node
                return
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(schema)
    return found


def _cycle9_enum_oracle(schema: Mapping[str, Any], uri: str, instance: Mapping[str, Any], *, bad: Mapping[str, Any]) -> None:
    """referencing 0.37.0 and Draft202012Validator on one autonomous schema."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    resource = DRAFT202012.create_resource(dict(schema))
    registry = Registry().with_resource(uri, resource)
    resolved = registry.resolver(uri).lookup(f"#/$defs/{_CYCLE9_STATUS_NAME}")
    assert resolved.contents["enum"] == ["ACTIVE", "LAID_UP"]
    validator = Draft202012Validator(dict(schema), registry=registry)
    assert validator.is_valid(dict(instance))
    assert not validator.is_valid(dict(bad))


















# Cycle 9 prereview repair. Class: a generated tool schema resolves on its
# own, the same way referencing 0.37.0 resolves it. Members added here, each
# with a positive twin or a typed refusal: repeated resource URI, ``$id``
# that does not change the resource, ``additionalItems``, unreachable nested
# ``$defs``, and the typed refusals of the generator bounds.


_CYCLE9_ROOT = "https://probe.invalid/root.json"
_CYCLE9_SAME = "https://probe.invalid/x.json"
_CYCLE9_NOOP_IDS = ("#", "root.json", _CYCLE9_ROOT)


def _cycle9_noop_schema(identifier: str) -> dict[str, Any]:
    return {
        "$id": _CYCLE9_ROOT,
        "type": "object",
        "properties": {
            "n": {
                "$id": identifier,
                "type": "object",
                "properties": {"status": {"$ref": _CYCLE9_STATUS}},
            }
        },
    }














def _cycle9_attach(schema: object) -> None:
    codegen = importlib.import_module("ocor_runtime.c1.codegen")
    codegen._mcp_attach_definitions(
        schema,
        {},
        path="mcp-descriptor/probe",
        base_uri="urn:ocor:embedded-tool:0:inputSchema",
    )




class _Cycle9Mapping(Mapping[str, Any]):
    """A mapping that is not a dict, so the resource-object check can fire."""

    def __init__(self, data: Mapping[str, Any]) -> None:
        self._data = dict(data)

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __iter__(self) -> Any:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)






# Cycle 10 phase A. REM-0063-CICLO-10-CONTRATTO (2026-11-16) points 2-3:
# append-only contract tests; no production edit or alteration of earlier tests.
# The oracle consumes the original standalone schema, never a rewritten registry.
_CYCLE10_FIELDS = ("inputSchema", "outputSchema")
_CYCLE10_ROOTS = ("absent", "absolute", "relative")
_CYCLE10_IDS = ("absent", "empty", "fragment", "same-relative", "same-absolute", "relative", "absolute", "duplicate")
_CYCLE10_POSITIONS = ("properties", "$defs", "allOf", "const", "default", "examples")
_CYCLE10_REFS = ("empty", "pointer", "anchor", "percent-pointer", "percent-leading-pointer", "percent-anchor", "resource-uri", "missing", "non-schema")
_CYCLE10_ORIGINS = ("delivered", "generated")
_CYCLE10_ROOT_URI = "https://cycle10.invalid/root.json"
_CYCLE10_CHILD_URI = "https://cycle10.invalid/child.json"
_CYCLE10_STATUS = "urn:ocor:type:vessel-status"
_CYCLE10_TYPE_NAME = "urn.ocor.type.vessel-status"


def _cycle10_base(schema: Mapping[str, Any], field: str, *, index: int = 0) -> str:
    """B1 base. No code under test. Absent, non-string, ``""`` and an empty pre-fragment use the fixed URI.

    Old oracle: ``urldefrag(schema.get("$id") or fixed)[0]``, so ``"#"`` became
    the empty string. New oracle: that identifier uses the fixed URI.
    """
    from urllib.parse import urldefrag

    fixed = f"urn:ocor:embedded-tool:{index}:{field}"
    declared = schema.get("$id")
    if not isinstance(declared, str) or declared == "":
        return fixed
    base = urldefrag(declared)[0]
    if base == "":
        return fixed
    return base


def _cycle10_identifier(kind: str, root: str, field: str) -> str | None:
    if kind == "absent":
        return None
    if kind == "empty":
        return ""
    if kind == "fragment":
        return "#"
    if kind == "same-relative":
        return "#" if root == "absent" else "root.json"
    if kind == "same-absolute":
        # No declared absolute root exists in the other two root modes. A
        # fragment is the no-new-resource representative in those cells.
        return _CYCLE10_ROOT_URI if root == "absolute" else "#"
    if kind == "relative":
        return "sub/branch.json"
    return _CYCLE10_CHILD_URI


def _cycle10_place(holder: dict[str, Any], position: str, target: dict[str, Any]) -> str:
    if position == "examples":
        holder[position] = [{"target": target}]
        return "examples/0/target"
    if position == "allOf":
        holder[position] = [target]
        return "allOf/0"
    if position in ("properties", "$defs"):
        holder.setdefault(position, {})["target"] = target
    else:
        holder[position] = {"target": target}
    return position + "/target"


def _cycle10_schema(field: str, root: str, identifier: str, position: str, ref: str, sibling: bool) -> tuple[dict[str, Any], str]:
    """Build inputs by Cartesian dimensions; lookup is left to referencing."""
    schema: dict[str, Any] = {"type": "object"}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI if root == "absolute" else "relative/root.json"
    holder: dict[str, Any] = {
        "type": "object",
        "$defs": {"leaf": {"$anchor": "leaf", "type": "object", "properties": {"ok": {"const": True}}}},
        "x-cycle10-not-schema": 17,
    }
    declared = _cycle10_identifier(identifier, root, field)
    if declared is not None:
        holder["$id"] = declared
    reference = {
        "empty": "#", "pointer": "#/$defs/leaf", "anchor": "#leaf",
        "percent-pointer": "#/%24defs/leaf", "percent-leading-pointer": "#%2F$defs/leaf", "percent-anchor": "#%6Ceaf",
        "resource-uri": _CYCLE10_CHILD_URI + "#/$defs/leaf",
        "missing": "#/$defs/missing", "non-schema": "#/x-cycle10-not-schema",
    }[ref]
    pointer = "#/$defs/holder/" + _cycle10_place(holder, position, {"$ref": reference})
    schema["$defs"] = {"holder": holder}
    if identifier == "duplicate":
        schema["$defs"]["shadow"] = {"$id": _CYCLE10_CHILD_URI, "type": "object"}
    if sibling:
        schema["$defs"]["unused"] = {"type": "object", "properties": {"unrelated": {"type": "integer"}}}
    schema["properties"] = {"entry": {"$ref": pointer}}
    return schema, pointer


def _cycle10_standalone_oracle(schema: Mapping[str, Any], field: str, *, probes: tuple[str, ...] = (), index: int = 0) -> tuple[bool, tuple[str, ...]]:
    """Unmodified DRAFT202012 + Draft202012Validator, without retrieval.

    The library alone follows pointers and changes resolver context. The queue
    just visits schema children via Resource.subresources and resolved targets.
    Explicit probes reach schemas inside instance data, which the draft does
    not crawl. No production helper, pointer parser or $id rewrite is used.
    """
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    resource = DRAFT202012.create_resource(schema)
    registry = Registry().with_resource(_cycle10_base(schema, field, index=index), resource)
    resolver = registry.resolver(_cycle10_base(schema, field, index=index))
    queue = [(resource, resolver)]
    trace: list[str] = []
    seen: set[tuple[object, ...]] = set()
    try:
        Draft202012Validator.check_schema(schema)
        for pointer in probes:
            selected = resolver.lookup(pointer)
            queue.append((DRAFT202012.create_resource(selected.contents), selected.resolver))
        while queue:
            current, context = queue.pop(0)
            # A lookup can crawl the immutable registry and change its resource
            # winner. The same node/base with that new registry is a new state.
            # This observes library state; it never resolves a URI or pointer.
            identity = (
                id(current.contents), context._base_uri,
                tuple(sorted((uri, id(value.contents)) for uri, value in context._registry._resources.items())),
                tuple(sorted(context._registry._uncrawled)),
                tuple(sorted((str(key), id(value)) for key, value in context._registry._anchors.items())),
            )
            if identity in seen:
                continue
            seen.add(identity)
            Draft202012Validator.check_schema(current.contents)
            if isinstance(current.contents, dict) and "$ref" in current.contents:
                ref = current.contents["$ref"]
                selected = context.lookup(ref)
                trace.append(ref + " -> " + json.dumps(selected.contents, sort_keys=True))
                Draft202012Validator.check_schema(selected.contents)
                queue.append((DRAFT202012.create_resource(selected.contents), selected.resolver))
            for child in current.subresources():
                queue.append((child, context.in_subresource(child)))
        # The instance reaches entry, unlike the former vacuous {} check.
        # Use the same fixed base, without adding/changing a schema $id.
        # Ordinary validation errors are data mismatches, not lookup failures.
        # A recursive schema remains resolvable; no terminating validation is
        # claimed for the unguarded allOf/$ref:'#' cell (contract exclusion V1).
        try:
            errors = list(Draft202012Validator(schema, _resolver=resolver).iter_errors({"entry": {"ok": True}}))
            trace.append("validator reached entry; instance errors=" + str(len(errors)))
        except RecursionError:
            trace.append("recursive instance evaluation: NOT_EXECUTED; resolution checked")
    except (Unresolvable, SchemaError, AttributeError, TypeError, ValueError) as exc:
        return False, (*trace, type(exc).__name__ + ": " + str(exc))
    return True, tuple(trace)


def _cycle10_delivered(schema: Mapping[str, Any], field: str) -> dict[str, Any]:
    return {
        "x-ocor-mcp-protocol-revision": REVISION,
        "tools": [{"name": "cycle10", "inputSchema": {"type": "object"}, "outputSchema": {"type": "object"}, field: dict(schema)}],
    }


def _cycle10_products(*, generated: bool = False) -> list[tuple[str, str, str, str, str, bool]]:
    from itertools import product

    # OaC named-contract $ref accepts symbol-table IDs only. Its generated
    # form is #/$defs/<type>, so the other eight reference forms belong to
    # the delivered-schema product (README: exclusions G1, G2).
    refs = ("pointer",) if generated else _CYCLE10_REFS
    return list(product(_CYCLE10_FIELDS, _CYCLE10_ROOTS, _CYCLE10_IDS, _CYCLE10_POSITIONS, refs, (False, True)))




def _cycle10_generated(field: str, schema: Mapping[str, Any], *, documents: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any], bytes]:
    """Public compiler().build -> IrArtifactGenerator.render -> profile path."""
    fleet = _fleet()
    source = copy.deepcopy(documents) if documents is not None else copy.deepcopy(fleet.oac_documents())
    contract = _contract("urn:ocor:contract:cycle10", **{"input_schema" if field == "inputSchema" else "output_schema": schema})
    source["module.yaml"]["definitions"].append(contract)
    request = fleet.oac_request(documents=source)
    release = fleet.compiler().build(request)
    generator = fleet.c1("codegen").IrArtifactGenerator()
    first = generator.render(release)["urn:ocor:package:fleet:mcp-descriptor"]
    second = generator.render(release)["urn:ocor:package:fleet:mcp-descriptor"]
    assert first == second
    descriptor = json.loads(first)
    tool = next(item for item in descriptor["tools"] if item["name"] == "cycle10")
    return descriptor, tool[field], first




def _cycle10_size(value: object) -> tuple[int, int]:
    """Independent JSON value count/depth, root = one, keys not values."""
    children = list(value.values()) if isinstance(value, dict) else value if isinstance(value, list) else []
    measures = [_cycle10_size(child) for child in children]
    return 1 + sum(n for n, _ in measures), 1 + max((d for _, d in measures), default=0)












_CYCLE10_CRAWL_TYPE_ERRORS = (
    {"type": "object", "$anchor": []},
    {"type": "object", "$anchor": {}},
    {"type": "object", "$dynamicAnchor": []},
    {"type": "object", "allOf": 7},
    {"type": "object", "allOf": None},
    {"type": "object", "anyOf": True},
    {"type": "object", "oneOf": 1.5},
    {"type": "object", "prefixItems": 7},
    {"type": "object", "properties": {"p": {"$anchor": []}}},
    {"type": "object", "$defs": {"d": {"allOf": 7}}},
)






def _cycle10_rejoin_source(inner_id: str | None) -> dict[str, Any]:
    inner: dict[str, Any] = {"type": "object"}
    if inner_id is not None:
        inner["$id"] = inner_id
    return {
        "type": "object",
        "properties": {
            "holder": {
                "type": "object",
                "$id": "https://f.invalid/child.json",
                "properties": {
                    "inner": inner,
                    "probe": {"$ref": _CYCLE10_STATUS},
                },
            }
        },
    }




def _cycle10_chain_documents(count: int) -> dict[str, Any]:
    documents = copy.deepcopy(_fleet().oac_documents())
    definitions = documents["module.yaml"]["definitions"]
    for index in range(count):
        type_id = f"urn:ocor:type:chain-{index:02d}"
        if index + 1 == count:
            value_ref = "enum:" + _CYCLE10_STATUS
        else:
            value_ref = f"struct:urn:ocor:type:chain-{index + 1:02d}"
        definitions.append({
            "construct": "TypeDefinition",
            "type_id": type_id,
            "kind": "STRUCT",
            "version": "1.0.0",
            "properties": [{
                "property_id": f"urn:ocor:property:chain-{index:02d}",
                "value_type_ref": value_ref,
                "cardinality": "ONE",
                "nullable": False,
                "constraint_refs": [],
            }],
            "keys": [],
            "interfaces": [],
            "security_profile_ref": "urn:ocor:security-profile:restricted",
        })
    return documents






# Second contract review: extend the product, not the production code. These
# additions retain every phase-A cell above; exclusions are listed in README.
_CYCLE10_LAYER_REFS = ("empty", "child-pointer", "child-anchor", "parent-pointer", "parent-anchor", "root-pointer", "root-anchor", "absent-anchor")


def _cycle10_cross(*dimensions: tuple[object, ...]) -> list[tuple[Any, ...]]:
    from itertools import product

    return list(product(*dimensions))


def _cycle10_layers(field: str, root: str, outer_id: str, inner_id: str, position: str, reference: str) -> dict[str, Any]:
    schema: dict[str, Any] = {"type": "object"}
    if root != "absent":
        schema["$id"] = _CYCLE10_ROOT_URI if root == "absolute" else "relative/root.json"
    outer: dict[str, Any] = {"type": "object", "$defs": {"parent": {"$anchor": "parent", "type": "object"}}}
    inner: dict[str, Any] = {"type": "object", "$defs": {"child": {"$anchor": "child", "type": "object"}}}
    for node, kind in ((outer, outer_id), (inner, inner_id)):
        declared = _cycle10_identifier(kind, root, field)
        if declared is not None:
            node["$id"] = declared
    refs = {
        "empty": "#", "child-pointer": "#/$defs/child", "child-anchor": "#child",
        "parent-pointer": "#/$defs/parent", "parent-anchor": "#parent",
        "root-pointer": "#/$defs/root", "root-anchor": "#root", "absent-anchor": "#absent",
    }
    pointer = "#/$defs/holder/$defs/inner/" + _cycle10_place(inner, position, {"$ref": refs[reference]})
    outer["$defs"]["inner"] = inner
    schema["$defs"] = {"root": {"$anchor": "root", "type": "object"}, "holder": outer}
    schema["properties"] = {"entry": {"$ref": pointer}}
    return schema


def _cycle10_layer_products() -> list[tuple[str, ...]]:
    from itertools import product

    return list(product(_CYCLE10_FIELDS, _CYCLE10_ROOTS, _CYCLE10_IDS, _CYCLE10_IDS, _CYCLE10_POSITIONS, _CYCLE10_LAYER_REFS))


def _cycle10_profile_expectation(schema: Mapping[str, Any], field: str, expected: bool, *, reason: str | None = None) -> None:
    from ocor_runtime.c1.mcp_profile import McpProfileError

    if expected:
        _validate(_cycle10_delivered(schema, field))
    else:
        with pytest.raises(McpProfileError, match=reason or r"MCP (\$ref|schema|input schema)"):
            _validate(_cycle10_delivered(schema, field))






















def _cycle10_generated_layer_products() -> list[tuple[object, ...]]:
    from itertools import product

    return list(product(_CYCLE10_FIELDS, _CYCLE10_ROOTS, _CYCLE10_IDS, _CYCLE10_IDS, _CYCLE10_POSITIONS, ("direct", "transitive")))


def _cycle10_repeated_resource_boundary(schema: Mapping[str, Any], field: str) -> bool:
    """Observe the existing producer duplicate rule with library URI contexts."""
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    resource = DRAFT202012.create_resource(schema)
    base = _cycle10_base(schema, field)
    resolver = Registry().with_resource(base, resource).resolver(base)
    claimed = {base: id(schema)}
    queue = [(resource, resolver)]
    while queue:
        current, context = queue.pop()
        for child in current.subresources():
            next_context = context.in_subresource(child)
            uri = next_context._base_uri
            if uri != context._base_uri:
                if uri in claimed and claimed[uri] != id(child.contents):
                    return True
                claimed[uri] = id(child.contents)
            queue.append((child, next_context))
    return False




# Second contract-review dispositions, phase A only. Earlier tests, fixtures and
# oracles remain byte-identical. The six root spellings represent distinct
# behaviour classes of referencing 0.37.0, not interchangeable URI aliases.
_CYCLE10_EDGE_ROOTS = (
    "root.json", "./root.json", "../up/root.json", "relative/root.json",
    "rel/dir/", _CYCLE10_ROOT_URI,
)
_CYCLE10_EDGE_IDS = ("absent", "root-literal", "fragment", "basename", "relative", "absolute")
_CYCLE10_EDGE_POSITIONS = (*_CYCLE10_POSITIONS, "not", "items")
_CYCLE10_EDGE_REFS = (
    "#", "#/$defs/child", "#child", "#/$defs/root", "#root",
    "#/%24defs/child", "#%2F$defs/child", "#/$defs/missing",
)


def _cycle10_edge_place(node: dict[str, Any], position: str, target: dict[str, Any]) -> str:
    if position in ("not", "items"):
        node[position] = target
        return position
    return _cycle10_place(node, position, target)


def _cycle10_edge_schema(root_id: str, outer: str, identifier: str) -> tuple[dict[str, Any], dict[str, Any]]:
    schema: dict[str, Any] = {"$id": root_id, "type": "object"}
    inner: dict[str, Any] = {"type": "object"}
    declared = {
        "absent": None, "root-literal": root_id, "fragment": "#",
        "basename": "root.json", "relative": "sub/branch.json",
        "absolute": _CYCLE10_CHILD_URI,
    }[identifier]
    if declared is not None:
        inner["$id"] = declared
    holder: dict[str, Any] = {"type": "object", "$defs": {"inner": inner}}
    if outer == "new-absolute":
        holder["$id"] = "https://cycle10.invalid/outer.json"
    schema["$defs"] = {"holder": holder, "root": {"$anchor": "root", "type": "object"}}
    return schema, inner












# REM-0063-CYCLE10-NESTED-RESOURCE-RESOLUTION (2026-11-17), option C1.
# Nodes reached only by static descent inside a nested resource. The original
# 40180 cells stay. The oracle is referencing 0.37.0 and Draft202012Validator
# on the original schema bytes, never a production helper.

_CYCLE10_STATIC_ROOTS = ("absent", "absolute", "relative")
_CYCLE10_STATIC_SHAPES = ("plain", "empty-descendant", "hash-descendant", "fragment")


def _cycle10_static_descent_schema(root: str, shape: str) -> dict[str, Any]:
    """One nested resource whose probe node is not the target of a reference."""
    if root == "relative":
        root_id: str | None = "rel/root.json"
        child_id = "child.json"
    elif root == "absolute":
        root_id = "https://nested.invalid/root.json"
        child_id = "https://nested.invalid/child.json"
    elif root == "absent":
        root_id = None
        child_id = "https://nested.invalid/child.json"
    else:
        raise AssertionError(root)
    holder_shared: dict[str, Any] = {"type": "integer"}
    inner_shared: dict[str, Any] = {"type": "string"}
    static: dict[str, Any] = {
        "type": "object",
        "properties": {
            "probe": {"$ref": "#" if shape == "fragment" else "#/$defs/shared"},
        },
    }
    if shape == "empty-descendant":
        static["properties"]["inner"] = {"$id": "", "type": "object"}
    elif shape == "hash-descendant":
        static["properties"]["inner"] = {
            "$id": "#",
            "type": "object",
            "$defs": {"shared": inner_shared},
        }
    holder: dict[str, Any] = {
        "$id": child_id,
        "type": "object",
        "$defs": {"shared": holder_shared},
        "properties": {"static_only": static},
    }
    schema: dict[str, Any] = {"type": "object", "properties": {"holder": holder}}
    if root_id is not None:
        schema["$id"] = root_id
    schema["x-cycle10-static"] = {
        "holder": holder,
        "holder_shared": holder_shared,
        "inner_shared": inner_shared,
        "static": static,
    }
    return schema


def _cycle10_static_library(schema: Mapping[str, Any], field: str) -> tuple[Any, BaseException | None]:
    """Lookup the only ``$ref`` with the libraries pinned on this schema alone."""
    import importlib.metadata
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    if importlib.metadata.version("referencing") != "0.37.0":
        raise AssertionError("cycle-10 oracle is referencing 0.37.0")
    if importlib.metadata.version("jsonschema") != "4.26.0":
        raise AssertionError("cycle-10 oracle is jsonschema 4.26.0")
    body = {key: value for key, value in schema.items() if key != "x-cycle10-static"}
    base = _independent_tool_base(body, index=0, field=field)
    resource = DRAFT202012.create_resource(body)
    resolver = Registry().with_resource(base, resource).resolver(base)
    queue: list[tuple[Any, Any]] = [(resource, resolver)]
    seen: set[tuple[int, object]] = set()
    found: tuple[Any, BaseException | None] | None = None
    while queue:
        current, context = queue.pop(0)
        identity = (id(current.contents), getattr(context, "_base_uri", None))
        if identity in seen:
            continue
        seen.add(identity)
        contents = current.contents
        if isinstance(contents, dict) and isinstance(contents.get("$ref"), str):
            ref = contents["$ref"]
            try:
                found = (context.lookup(ref).contents, None)
            except Exception as exc:
                found = (None, exc)
        try:
            children = list(current.subresources())
        except (AttributeError, TypeError, ValueError):
            children = []
        for child in children:
            queue.append((child, context.in_subresource(child)))
    if found is None:
        raise AssertionError("static-descent schema has no reference")
    return found






def _cycle10_ref_spellings(node: object) -> list[str]:
    """Reference spellings only. A static node name must not appear here."""
    found: list[str] = []
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            found.append(ref)
        for value in node.values():
            found.extend(_cycle10_ref_spellings(value))
    elif isinstance(node, list):
        for value in node:
            found.extend(_cycle10_ref_spellings(value))
    return found


# Cycle 11 RED. REM-0063-CYCLE10-NO-GO (2026-11-18) option 1, step 1.
# These tests fail on 3b4894d181b7 before any edit under ocor-runtime/src.
# The oracle is referencing 0.37.0 and Draft202012Validator on the tool schema
# alone. The base is the fixed URI, computed here, never operational_base.
_CYCLE11_DRAFT07 = "http://json-schema.org/draft-07/schema#"
_CYCLE11_KEYWORD_CASES = (
    "root-dialect",
    "nested-dialect",
    "resource-dialect",
    "dynamic-ref",
    "recursive-ref",
)
_CYCLE11_PLANTED = (
    ("tilde", "#/$defs/x~2y", "x~2y"),
    ("percent-zz", "#/$defs/%ZZ", "%ZZ"),
    ("percent-final", "#/$defs/a%", "a%"),
    ("percent-ff", "#/$defs/%FF", "\ufffd"),
)
_CYCLE11_ADDITIONAL = ("anchor", "non-string-id", "unresolvable-ref", "string-id")
# non-string-id and string-id reach _mcp. anchor and unresolvable-ref are
# rejected by the contract symbol table in ir.py before _mcp. ir.py is not a
# file of this option, so those two contents are RED only on the delivered
# origin. The generated origin covers the two contents that reach _mcp.
_CYCLE11_GENERATED_ADDITIONAL = ("non-string-id", "string-id")
_CYCLE11_CONTAINERS = ("root", "nested-non-resource")
_CYCLE11_SIBLINGS = ("simple", "resource")


def _cycle11_fixed_base(field: str, index: int = 0) -> str:
    """B1 base. No production import. Schemas in this section declare no $id at the root."""
    return f"urn:ocor:embedded-tool:{index}:{field}"


def _cycle11_library_registry(schema: Mapping[str, Any], field: str) -> Any:
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012

    base = _cycle11_fixed_base(field)
    resource = DRAFT202012.create_resource(schema)
    return Registry().with_resource(base, resource)


def _cycle11_library_accepts(schema: Mapping[str, Any], field: str = "inputSchema") -> Any:
    from jsonschema import Draft202012Validator

    Draft202012Validator.check_schema(schema)
    return _cycle11_library_registry(schema, field)


def _cycle11_keyword_schema(case_id: str) -> tuple[dict[str, Any], str]:
    draft = _CYCLE11_DRAFT07
    dialect = "MCP schema dialect must be JSON Schema 2020-12"
    dynamic = "MCP $ref resolution does not follow dynamic references"
    if case_id == "root-dialect":
        body = {
            "type": "object",
            "$schema": draft,
            "properties": {"n": {"type": "string"}},
        }
        return body, dialect
    if case_id == "nested-dialect":
        body = {
            "type": "object",
            "properties": {"inner": {"$schema": draft, "type": "string"}},
        }
        return body, dialect
    if case_id == "resource-dialect":
        body = {
            "type": "object",
            "properties": {
                "child": {
                    "$id": "https://cycle11.invalid/child.json",
                    "$schema": draft,
                    "type": "object",
                }
            },
        }
        return body, dialect
    if case_id == "dynamic-ref":
        return {"type": "object", "$dynamicRef": "#x"}, dynamic
    if case_id == "recursive-ref":
        return {"type": "object", "$recursiveRef": "#"}, dynamic
    raise AssertionError(case_id)


def _cycle11_additional_schema(content: str) -> dict[str, Any]:
    if content == "anchor":
        return {
            "type": "object",
            "$defs": {"a": {"$anchor": "x", "type": "string"}},
            "additionalItems": {"$anchor": "x", "type": "number"},
            "properties": {"p": {"$ref": "#x"}},
        }
    if content == "non-string-id":
        return {"type": "object", "additionalItems": {"$id": 1, "type": "string"}}
    if content == "unresolvable-ref":
        return {"type": "object", "additionalItems": {"$ref": "#/$defs/missing"}}
    if content == "string-id":
        return {
            "type": "object",
            "additionalItems": {
                "$id": "https://cycle11.invalid/extra.json",
                "type": "string",
            },
        }
    raise AssertionError(content)


def _cycle11_deliver(schema: Mapping[str, Any], field: str) -> dict[str, Any]:
    document = _bare_descriptor()
    document["tools"][0][field] = dict(schema)
    return document


def _cycle11_generate(schema: Mapping[str, Any], field: str) -> dict[str, Any]:
    kwargs = {"input_schema": schema} if field == "inputSchema" else {"output_schema": schema}
    documents = _with_contracts(
        _contract("urn:ocor:contract:cycle11-red", **kwargs)
    )
    document, _raw = _descriptor(documents)
    return document


def _cycle11_def_names(node: object) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        defs = node.get("$defs")
        if isinstance(defs, dict):
            found.update(name for name in defs if isinstance(name, str))
        for value in node.values():
            found.update(_cycle11_def_names(value))
    elif isinstance(node, list):
        for value in node:
            found.update(_cycle11_def_names(value))
    return found


def _cycle11_unreachable_schema(container: str, sibling: str) -> dict[str, Any]:
    if sibling == "simple":
        body: dict[str, Any] = {"type": "integer"}
    elif sibling == "resource":
        body = {"$id": "https://v.invalid/r.json", "type": "string"}
    else:
        raise AssertionError(sibling)
    if container == "root":
        return {
            "type": "object",
            "$defs": {"unused": body},
            "properties": {"p": {"type": "string"}},
        }
    if container == "nested-non-resource":
        return {
            "type": "object",
            "properties": {
                "h": {
                    "type": "object",
                    "$defs": {"unused": body},
                    "properties": {"s": {"type": "string"}},
                }
            },
        }
    raise AssertionError(container)
















# Cycle 12 RED. REM-0063-CYCLE11-NO-GO option 1, steps 1-4. These tests are
# the new matrix cells. They fail on 5defee743612 before any change under
# ocor-runtime/src. The libraries are the resolution oracle. Production
# code is not the oracle, except assert_reference_path_bound, which option 1
# names as the depth outcome the profile must match.
_CYCLE12_INDEXES = ("02", "00", "-1", "+2", "%202", "２")
_CYCLE12_LOOSE = ("%ZZ", "%", "%FF", "%ED%A0%80", "x~2y", "~")
_CYCLE12_ORDERS = ("index-first", "loose-first")
_CYCLE12_REF_DEPTHS = (31, 32, 33)
_CYCLE12_RULE4 = "MCP $ref fragment is not a valid JSON Pointer"


def _cycle12_planted_key(segment: str) -> str:
    """Key spelling ``referencing`` looks up: unquote, then the document key."""
    from urllib.parse import unquote

    return unquote(segment)


def _cycle12_index_payload() -> dict[str, Any]:
    definitions = {
        _cycle12_planted_key(segment): {"type": "integer"} for segment in _CYCLE12_LOOSE
    }
    definitions["k"] = {"type": "integer"}
    return {"type": "object", "$defs": definitions}


def _cycle12_index_items() -> list[dict[str, Any]]:
    """Index 0, index 2 and index -1 of a three-item array all hold the payload."""
    payload = _cycle12_index_payload()
    return [payload, {"type": "string"}, copy.deepcopy(payload)]


def _cycle12_index_schema(index: str, loose: str, order: str) -> dict[str, Any]:
    """One non-canonical array index beside one loose segment, in either order."""
    items = _cycle12_index_items()
    if order == "index-first":
        reference = f"#/prefixItems/{index}/$defs/{loose}"
        return {
            "type": "object",
            "prefixItems": items,
            "properties": {"r": {"$ref": reference}},
        }
    if order == "loose-first":
        reference = f"#/$defs/{loose}/prefixItems/{index}"
        return {
            "type": "object",
            "$defs": {
                _cycle12_planted_key(loose): {"type": "array", "prefixItems": items},
            },
            "properties": {"r": {"$ref": reference}},
        }
    raise AssertionError(order)


def _cycle12_library_target(schema: Mapping[str, Any], field: str) -> object:
    registry = _cycle11_library_accepts(schema, field)
    reference = schema["properties"]["r"]["$ref"]
    assert isinstance(reference, str)
    resolved = registry.resolver(_cycle11_fixed_base(field)).lookup(reference)
    return resolved.contents








def _cycle12_nots(count: int, inner: dict[str, Any]) -> dict[str, Any]:
    node = inner
    for _ in range(count):
        node = {"not": node}
    return node


def _cycle12_depth_schema(form: str, chain: int, *, deep: int = 4) -> dict[str, Any]:
    """Anchor or pointer to one target, from two static paths of different depth."""
    if form == "anchor":
        reference = "#x"
    elif form == "pointer":
        reference = "#/$defs/a"
    else:
        raise AssertionError(form)
    target = {
        "$anchor": "x",
        "type": "object",
        "properties": {"c": _cycle12_nots(chain, {"type": "string"})},
    }
    return {
        "type": "object",
        "$defs": {"a": target},
        "properties": {"q": {"$ref": reference}},
        "allOf": [_cycle12_nots(deep, {"$ref": reference})],
    }


def _cycle12_deep_reference(schema: Mapping[str, Any], deep: int) -> str:
    node: object = schema["allOf"][0]
    for _ in range(deep):
        assert isinstance(node, dict)
        node = node["not"]
    assert isinstance(node, dict)
    reference = node["$ref"]
    assert isinstance(reference, str)
    return reference








_CYCLE12_LIBRARY_WALK_NAMES = frozenset(
    {"subresources", "in_subresource", "subresources_of", "maybe_in_subresource", "DRAFT202012"}
)




_CYCLE12_UNWALKABLE: tuple[tuple[str, dict[str, Any]], ...] = (
    ("items-int", {"type": "array", "items": 5}),
    ("items-string", {"type": "array", "items": "abc"}),
    ("property-int", {"type": "object", "properties": {"p": 5}}),
    ("property-list", {"type": "object", "properties": {"p": []}}),
    ("nested-properties-list", {"type": "object", "properties": {"p": {"properties": []}}}),
    ("properties-list", {"type": "object", "properties": []}),
    ("allof-string", {"allOf": "abc", "type": "object"}),
    ("allof-int", {"allOf": [5], "type": "object"}),
    ("not-string", {"not": "x", "type": "object"}),
    ("not-list", {"not": [], "type": "object"}),
    ("prefix-items", {"type": "array", "prefixItems": [1, 2]}),
    ("if-int", {"if": 3, "type": "object"}),
    ("defs-scalar", {"type": "object", "$defs": {"x": 5}}),
)







# Cycle 13 public-boundary examples and class coverage (PO, 2026-11-20).


def _cycle13_restored(field: str, value: object) -> dict[str, Any]:
    from ocor_runtime.c1.ports import CanonicalIrRelease

    fleet = _fleet()
    release = fleet.compiler().build(fleet.oac_request())
    core = json.loads(release.canonical_bytes)
    contract = next(item for item in core["named_contracts"] if item["kind"] != "EVENT")
    contract[{"inputSchema": "input_schema", "outputSchema": "output_schema"}[field]] = value
    restored = CanonicalIrRelease.create(
        core=core, artifacts=release.artifacts, signature_envelope_ref=release.signature_envelope_ref
    )
    files = fleet.c1("codegen").IrArtifactGenerator().render(restored)
    return json.loads(files["urn:ocor:package:fleet:mcp-descriptor"])














_CYCLE13_POSITIONS = (
    "properties", "patternProperties", "additionalProperties", "propertyNames",
    "items", "prefixItems", "allOf", "anyOf", "oneOf", "not", "if", "then",
    "else", "dependentSchemas", "contains", "unevaluatedItems",
    "unevaluatedProperties", "contentSchema",
)
_CYCLE13_ROOT_URI = "https://context.invalid/dir/tool.json"


def _cycle13_context_oracle(schema: dict, field: str, instances: list) -> tuple:
    """Independently enumerate §2 on finite matrix graphs, using only the pinned libraries."""
    from urllib.parse import urldefrag

    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    base = urldefrag(schema.get("$id", ""))[0] or f"urn:ocor:embedded-tool:0:{field}"
    root = DRAFT202012.create_resource(schema)
    resolver = Registry().with_resource(base, root).resolver(base)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, _resolver=resolver)
    witness = False
    for instance in instances:
        try:
            list(validator.iter_errors(instance))
        except Unresolvable:
            witness = True

    # The generated graphs have no cycles. Walk each path independently. A
    # successful static lookup also seeds paths from an unused definition.
    incoming = set()
    misses = []

    def visit(node, context, origin, path):
        if not isinstance(node, dict):
            return
        if origin == "reference":
            incoming.add(id(node))
        if "$ref" in node:
            try:
                target = context.lookup(node["$ref"])
            except Unresolvable:
                misses.append((id(node), origin, path, context._base_uri, node["$ref"]))
            else:
                visit(target.contents, target.resolver, "reference", (*path, node["$ref"]))
        for keyword, value in node.items():
            children = DRAFT202012.subresources_of({keyword: value})
            for child in children:
                child_origin = origin
                if origin == "root" and keyword in {"$defs", "definitions"}:
                    child_origin = "definition"
                visit(child, context.in_subresource(DRAFT202012.create_resource(child)),
                      child_origin, (*path, keyword))

    visit(schema, resolver, "root", ())
    deciding = tuple((origin, path, uri, ref) for identity, origin, path, uri, ref in misses
                     if origin != "definition" or identity not in incoming)
    return witness, deciding


def _cycle13_carrier(position: str, node: dict[str, Any]) -> tuple[dict[str, Any], object]:
    if position in {"properties", "patternProperties", "dependentSchemas"}:
        # A property named '$defs' is an ordinary applicator edge.
        member = "^\\$defs$" if position == "patternProperties" else "$defs"
        return {position: {member: node}}, {"$defs": "value"}
    if position in {"allOf", "anyOf", "oneOf", "prefixItems"}:
        return {position: [node]}, ["value"] if position == "prefixItems" else {}
    if position in {"then", "else"}:
        return {"if": position == "then", position: node}, {}
    if position in {"items", "contains", "unevaluatedItems"}:
        return {position: node}, ["value"]
    if position in {"additionalProperties", "propertyNames", "unevaluatedProperties"}:
        return {position: node}, {"p": "value"}
    return {position: node}, "value"


def _cycle13_context_schema(position: str, anchor_entry: str, spelling: str, location: str,
                            reverse: bool, root_target: bool) -> tuple[dict[str, Any], list[object]]:
    subject = {"$ref": "#/$defs/x"}
    carrier, instance = _cycle13_carrier(position, subject)
    properties = {"carrier": carrier}
    defs: dict[str, Any] = {"x": {}} if root_target else {}
    if anchor_entry != "none":
        anchor, entry = anchor_entry.split("/")
        subject[anchor] = "subject"
        (defs if entry == "definition" else properties)["entry"] = {"$ref": "#subject"}
    duplicate = {"$id": spelling, "$defs": {"x": {}}}
    schema: dict[str, Any] = {"type": "object", "$id": _CYCLE13_ROOT_URI, "properties": properties}
    if location == "$defs":
        defs["duplicate"] = duplicate
    else:
        schema[location] = duplicate if location == "not" else [duplicate]
    schema["$defs"] = defs
    if reverse:
        schema = dict(reversed(schema.items()))
        schema["$defs"] = dict(reversed(defs.items()))
        schema["properties"] = dict(reversed(properties.items()))
    return schema, [{"carrier": instance}, {"entry": {}}, {}]


def _cycle13_assert_delivery(schema: dict[str, Any], field: str, refuse: bool) -> None:
    from ocor_runtime.c1.mcp_profile import McpProfileError

    document = _bare_descriptor()
    document["tools"][0][field] = schema
    if refuse:
        with pytest.raises(McpProfileError) as error:
            _validate(document)
        assert str(error.value) == "MCP $ref does not resolve in the descriptor"
    else:
        _validate(document)










# Each row identifies a path in the pinned evaluator or in one of its two
# annotation collectors. The third column says whether the parent resolver
# reaches the subject. The fourth says whether our concrete witness takes it.
_CYCLE13_EVALUATION_POSITIONS = (
    ("validate", "not", True, True),
    ("validate", "if", True, True),
    ("validate", "contains", True, True),
    ("validate", "oneOf-first", False, False),
    ("validate", "oneOf-later", True, True),
    ("validate", "oneOf-dormant", True, False),
    ("validate", "then", False, False),
    ("validate", "unevaluatedItems", True, True),
    ("validate", "unevaluatedProperties", False, False),
    ("keys", "allOf", True, True),
    ("keys", "anyOf", True, True),
    ("keys", "oneOf", True, True),
    ("keys", "if", True, True),
    ("keys", "then", True, True),
    ("keys", "else", True, True),
    ("keys", "dependentSchemas", True, True),
    ("keys", "properties", False, False),
    ("keys", "patternProperties", False, False),
    ("keys", "additionalProperties", False, False),
    ("keys", "nested", True, True),
    ("indexes", "allOf", True, True),
    ("indexes", "anyOf", True, True),
    ("indexes", "oneOf", True, True),
    ("indexes", "if", True, True),
    ("indexes", "then", True, True),
    ("indexes", "else", True, True),
    ("indexes", "dependentSchemas", False, False),
    ("indexes", "prefixItems", False, False),
    ("indexes", "contains", True, True),
    ("indexes", "unevaluatedItems", True, True),
    ("indexes", "items-short-circuit", False, False),
    ("indexes", "nested", True, True),
)


def _cycle13_evaluator_carrier(mode, position, subject):
    instance = [1] if mode == "indexes" or position in {"contains", "unevaluatedItems"} else {"p": 1}
    if position == "oneOf-first":
        holder = {"oneOf": [subject, False]}
    elif position.startswith("oneOf-"):
        holder = {"oneOf": [position == "oneOf-later", subject]}
    elif position == "items-short-circuit":
        holder = {"items": True, "allOf": [subject]}
    elif position == "nested":
        holder = {"allOf": [{"then": subject, "if": True}]}
    elif position in {"allOf", "oneOf", "anyOf", "prefixItems"}:
        holder = {position: [subject]}
    elif position in {"then", "else"}:
        holder = {"if": position == "then", position: subject}
    elif position in {"properties", "patternProperties", "dependentSchemas"}:
        holder = {position: {"p": subject}}
    else:
        holder = {position: subject}
    if mode != "validate":
        holder.setdefault("unevaluatedProperties" if mode == "keys" else "unevaluatedItems", True)
    return holder, {"payload": instance}


def _cycle13_evaluator_oracle(field, schema, subject, parent_reaches, instance):
    """Inspect the two specified resolver states independently of OCOR."""
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable
    from referencing.jsonschema import DRAFT202012

    Draft202012Validator.check_schema(schema)
    base = schema.get("$id", f"urn:ocor:embedded-tool:0:{field}")
    registry = Registry().with_resource(base, DRAFT202012.create_resource(schema))
    parent = registry.resolver(base)
    entered = parent.in_subresource(DRAFT202012.create_resource(subject))
    contexts = [("structural", entered)]
    if parent_reaches:
        contexts.append(("parent", parent))
    missing = []
    for label, resolver in contexts:
        try:
            resolver.lookup(subject["$ref"])
        except Unresolvable:
            missing.append(label)
    try:
        list(Draft202012Validator(schema, _resolver=parent).iter_errors(instance))
    except Unresolvable:
        return missing, True
    return missing, False










# The reachability oracle works on labelled edges, independently of the schema
# renderer and profile. It never evaluates a recursive schema against an instance.
def _cycle13_progress_oracle(edges):
    """Enumerate simple paths until progress, termination, or a repeated state."""
    pending = [(0, False, frozenset())]
    reached = set()
    while pending:
        node, name, ancestors = pending.pop()
        state = (node, name)
        if state in ancestors:
            return False
        entry = (state, ancestors)
        if entry in reached:
            continue
        reached.add(entry)
        for target, step in edges.get(node, ()):
            if step == "same" or (step == "object" and not name):
                pending.append((target, name, ancestors | {state}))
            elif not name:
                pending.append((target, step == "name", frozenset()))
    return True


_CYCLE13_PROGRESS_STEPS = {
    "allOf": "same", "not": "same", "dependentSchemas": "object",
    "properties": "child", "items": "child", "propertyNames": "name",
}


def _cycle13_step(keyword, value):
    if keyword == "allOf":
        return {keyword: [value]}
    if keyword in {"properties", "dependentSchemas"}:
        return {keyword: {"entry": value}}
    return {keyword: value}




def _cycle13_historical_cycle(schema, field):
    """Find a same-instance return in the historical property, applicator and reference cases."""
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012
    from urllib.parse import urldefrag

    uri = urldefrag(schema.get("$id", ""))[0] or f"urn:ocor:embedded-tool:0:{field}"
    root = Registry().with_resource(uri, DRAFT202012.create_resource(schema)).resolver(uri)
    # Start fresh at each child value. Keep node, base and the crawled
    # registry for every lookup in the path so resource collisions are visible.
    def identity(node, resolver):
        registry = resolver._registry
        resources = frozenset((uri, id(res.contents)) for uri, res in registry._resources.items())
        anchors = frozenset((key, id(anchor.resource.contents)) for key, anchor in registry._anchors.items())
        return id(node), resolver._base_uri, resources, anchors, frozenset(registry._uncrawled)

    children = [(schema, root)]
    starts = set()
    while children:
        start, ctx = children.pop()
        entry = identity(start, ctx)
        if entry in starts:
            continue
        starts.add(entry)
        pending = [(start, ctx, (), ())]
        while pending:
            node, ctx, ancestors, steps = pending.pop()
            if not isinstance(node, dict):
                continue
            state = identity(node, ctx)
            if state in ancestors:
                return steps[ancestors.index(state):]
            path = ancestors + (state,)
            if "$ref" in node:
                resolved = ctx.lookup(node["$ref"])
                pending.append((resolved.contents, resolved.resolver, path,
                                (*steps, (ctx._base_uri, node["$ref"]))))
            if "not" in node:
                pending.append((node["not"], ctx, path, (*steps, (ctx._base_uri, "not"))))
            for index, sub in enumerate(node.get("allOf", ())):
                resolver = ctx.in_subresource(DRAFT202012.create_resource(sub))
                pending.append((sub, resolver, path, (*steps, (ctx._base_uri, f"allOf/{index}"))))
            for sub in node.get("properties", {}).values():
                children.append((sub, ctx.in_subresource(DRAFT202012.create_resource(sub))))
    return ()


def _cycle13_expect_historical_cycle(descriptor, field):
    from ocor_runtime.c1.mcp_profile import McpProfileError

    assert _cycle13_historical_cycle(descriptor["tools"][0][field], field)
    with pytest.raises(McpProfileError) as caught:
        _validate(descriptor)
    assert str(caught.value) == "MCP schema contains a non-progressing evaluation cycle"























def _cycle10_layer_products_input_schema() -> list[tuple[str, ...]]:
    """Rows of the two-level product whose field is inputSchema."""

    return [row for row in _cycle10_layer_products() if row[0] == "inputSchema"]


def _cycle10_layer_products_output_schema() -> list[tuple[str, ...]]:
    """Rows of the two-level product whose field is outputSchema."""

    return [row for row in _cycle10_layer_products() if row[0] == "outputSchema"]

__all__ = (
    'annotations',
    'ast',
    'copy',
    'hashlib',
    'importlib',
    're',
    'inspect',
    'json',
    'Mapping',
    'Path',
    'MappingProxyType',
    'ModuleType',
    'Any',
    'pytest',
    'C1Error',
    'DiagnosticCode',
    'ROOT',
    'FIXTURE',
    'PROFILE',
    'SCHEMA_SHA256',
    'CHANGELOG_SHA256',
    'LICENSE_SHA256',
    'REVISION',
    'DRAFT_2020',
    'CONTEXT_REF',
    '_fleet',
    '_descriptor',
    '_contract',
    '_with_contracts',
    '_official_schema',
    '_validate',
    '_reason',
    '_registry',
    '_bare_descriptor',
    '_choices_descriptor',
    '_nested',
    '_with_ref',
    '_ENCODED_POINTERS',
    '_MALFORMED_FRAGMENTS',
    '_PLANTED_LIBRARY_ACCEPTS',
    '_PLANTED_MALFORMED_FRAGMENTS',
    '_NON_SCHEMA_TARGETS',
    '_DRAFT_07',
    '_CYCLE3_REACHED_TARGETS',
    '_CYCLE3_DATA_LOCATIONS',
    '_cycle3_reached',
    '_CYCLE3_BAD_POINTERS',
    '_CYCLE3_GOOD_POINTERS',
    '_cycle4_anchor_document',
    '_cycle4_library_contents',
    '_cycle4_embedded_tool',
    '_assert_standalone_integer',
    '_CYCLE5_ID',
    '_CYCLE5_EXTERNAL',
    '_CYCLE5_LOCATIONS',
    '_CYCLE5_REFS',
    '_CYCLE5_ORACLE_FRAGMENT',
    '_cycle5_cases',
    '_CYCLE5_CASES',
    '_cycle5_case_id',
    '_cycle5_attach_target',
    '_cycle5_place',
    '_cycle5_placed',
    '_cycle5_document',
    '_cycle5_root',
    '_cycle5_current_resource',
    '_cycle5_lookup',
    '_cycle5_library_accepts',
    '_cycle5_counterproof',
    '_cycle5_expect_target',
    '_cycle5_corrupt',
    '_CYCLE6_URI',
    '_CYCLE6_DISTINCT',
    '_CYCLE6_LOCATIONS',
    '_CYCLE6_IDENTIFIERS',
    '_CYCLE6_REFS',
    '_CYCLE6_ORACLE_FRAGMENT',
    '_cycle6_same_resource',
    '_cycle6_cases',
    '_CYCLE6_CASES',
    '_cycle6_case_id',
    '_cycle6_descriptor',
    '_cycle6_attach',
    '_cycle6_place',
    '_cycle6_document',
    '_cycle6_lookup',
    '_CYCLE6_NESTED_REALIGN_IDS',
    '_CYCLE6_NESTED_REALIGN_REFS',
    '_CYCLE6_NESTED_REALIGN_LOCATIONS',
    '_cycle6_nested_realignment',
    '_independent_tool_base',
    '_cycle6_schema_alone',
    '_cycle6_library_accepts',
    '_cycle6_ruin',
    '_cycle6_tool_schema_hides_ruin',
    '_CYCLE6_P1_ROOTS',
    '_CYCLE6_P1_REFS',
    '_cycle6_p1_children',
    '_cycle6_p1_cases',
    '_CYCLE6_P1_CASES',
    '_cycle6_p1_case_id',
    '_cycle6_p1_document',
    '_CYCLE6_P2_HOLDERS',
    '_CYCLE6_P2_REFS',
    '_cycle6_p2_canonical',
    '_cycle6_p2_inner_ids',
    '_cycle6_p2_document',
    '_cycle6_p2_cases',
    '_CYCLE6_P2_CASES',
    '_CYCLE7_BASE',
    '_CYCLE7_WHERE',
    '_CYCLE7_IDENTIFIERS',
    '_CYCLE7_SLOTS',
    '_CYCLE7_FRAGMENTS',
    '_CYCLE7_AVAILABILITY',
    '_CYCLE7_FIELDS',
    '_CYCLE7_EMPTY_CASES',
    '_CYCLE7_DIFFERENTIAL_CASES',
    '_cycle7_root',
    '_cycle7_holder_pointer',
    '_cycle7_pointer_crossing_document',
    '_CYCLE7_REPAIR_ROOT',
    '_CYCLE7_REPAIR_CHILD',
    '_CYCLE7_REPAIR_BAD_IDS',
    '_cycle7_repair_pointer',
    '_cycle7_repair_decoy_descriptor',
    '_cycle8_ref_names',
    '_CYCLE8_ANCHOR_IDS',
    '_CYCLE8_ANCHOR_FRAGMENTS',
    '_CYCLE8_REPEAT_URI',
    '_CYCLE8_NON_STRING_IDS',
    '_CYCLE8_BRIDGE_DIRECTIONS',
    '_CYCLE8_BRIDGE_TARGETS',
    '_CYCLE8_BRIDGE_FIELDS',
    '_CYCLE8_URI_COLLISION_FIELDS',
    '_CYCLE8_URI_COLLISION_MODES',
    '_CYCLE8_DEPTH_POSITIONS',
    '_CYCLE8_DEPTH_ORDERS',
    '_CYCLE8_DEPTH_IDS',
    '_CYCLE8_DEPTH_PLACEMENTS',
    '_CYCLE8_DEPTH_FRAGMENTS',
    '_CYCLE8_DEPTH_FIELDS',
    '_CYCLE8_DEPTH_CASES',
    '_cycle8_noop_pointer_descriptor',
    '_cycle8_anchor_descriptor',
    '_cycle8_repeated_id_bodies',
    '_cycle8_bridge_document',
    '_cycle8_uri_collision_document',
    '_cycle8_deep_holder',
    '_cycle8_depth_members',
    '_CYCLE9_CHILD',
    '_CYCLE9_FIELDS',
    '_CYCLE9_SLOTS',
    '_CYCLE9_STATUS',
    '_CYCLE9_STATUS_NAME',
    '_CYCLE9_VESSEL',
    '_CYCLE9_HULL',
    '_CYCLE9_PROPERTY',
    '_cycle9_child',
    '_cycle9_schema',
    '_cycle9_instance',
    '_cycle9_render',
    '_cycle9_find',
    '_cycle9_enum_oracle',
    '_CYCLE9_ROOT',
    '_CYCLE9_SAME',
    '_CYCLE9_NOOP_IDS',
    '_cycle9_noop_schema',
    '_cycle9_attach',
    '_Cycle9Mapping',
    '_CYCLE10_FIELDS',
    '_CYCLE10_ROOTS',
    '_CYCLE10_IDS',
    '_CYCLE10_POSITIONS',
    '_CYCLE10_REFS',
    '_CYCLE10_ORIGINS',
    '_CYCLE10_ROOT_URI',
    '_CYCLE10_CHILD_URI',
    '_CYCLE10_STATUS',
    '_CYCLE10_TYPE_NAME',
    '_cycle10_base',
    '_cycle10_identifier',
    '_cycle10_place',
    '_cycle10_schema',
    '_cycle10_standalone_oracle',
    '_cycle10_delivered',
    '_cycle10_products',
    '_cycle10_generated',
    '_cycle10_size',
    '_CYCLE10_CRAWL_TYPE_ERRORS',
    '_cycle10_rejoin_source',
    '_cycle10_chain_documents',
    '_CYCLE10_LAYER_REFS',
    '_cycle10_cross',
    '_cycle10_layers',
    '_cycle10_layer_products',
    '_cycle10_profile_expectation',
    '_cycle10_generated_layer_products',
    '_cycle10_repeated_resource_boundary',
    '_CYCLE10_EDGE_ROOTS',
    '_CYCLE10_EDGE_IDS',
    '_CYCLE10_EDGE_POSITIONS',
    '_CYCLE10_EDGE_REFS',
    '_cycle10_edge_place',
    '_cycle10_edge_schema',
    '_CYCLE10_STATIC_ROOTS',
    '_CYCLE10_STATIC_SHAPES',
    '_cycle10_static_descent_schema',
    '_cycle10_static_library',
    '_cycle10_ref_spellings',
    '_CYCLE11_DRAFT07',
    '_CYCLE11_KEYWORD_CASES',
    '_CYCLE11_PLANTED',
    '_CYCLE11_ADDITIONAL',
    '_CYCLE11_GENERATED_ADDITIONAL',
    '_CYCLE11_CONTAINERS',
    '_CYCLE11_SIBLINGS',
    '_cycle11_fixed_base',
    '_cycle11_library_registry',
    '_cycle11_library_accepts',
    '_cycle11_keyword_schema',
    '_cycle11_additional_schema',
    '_cycle11_deliver',
    '_cycle11_generate',
    '_cycle11_def_names',
    '_cycle11_unreachable_schema',
    '_CYCLE12_INDEXES',
    '_CYCLE12_LOOSE',
    '_CYCLE12_ORDERS',
    '_CYCLE12_REF_DEPTHS',
    '_CYCLE12_RULE4',
    '_cycle12_planted_key',
    '_cycle12_index_payload',
    '_cycle12_index_items',
    '_cycle12_index_schema',
    '_cycle12_library_target',
    '_cycle12_nots',
    '_cycle12_depth_schema',
    '_cycle12_deep_reference',
    '_CYCLE12_LIBRARY_WALK_NAMES',
    '_CYCLE12_UNWALKABLE',
    '_cycle13_restored',
    '_CYCLE13_POSITIONS',
    '_CYCLE13_ROOT_URI',
    '_cycle13_context_oracle',
    '_cycle13_carrier',
    '_cycle13_context_schema',
    '_cycle13_assert_delivery',
    '_CYCLE13_EVALUATION_POSITIONS',
    '_cycle13_evaluator_carrier',
    '_cycle13_evaluator_oracle',
    '_cycle13_progress_oracle',
    '_CYCLE13_PROGRESS_STEPS',
    '_cycle13_step',
    '_cycle13_historical_cycle',
    '_cycle13_expect_historical_cycle',
    '_cycle10_layer_products_input_schema',
    '_cycle10_layer_products_output_schema',
)
