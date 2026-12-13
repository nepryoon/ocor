#!/usr/bin/env python3
"""Generate the agentic risk inventory from repository registers and contracts.

The map is a derived reading. It is not evidence and it is not a conformance
claim. Category names are the labels named by the Product Owner; their
descriptions are not copied.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, TypedDict

SCAN_ROOTS = (
    "ocor-runtime/docs/governance_dossier/contracts",
    "ocor-runtime/schemas",
    "reports/contracts",
)
REGISTER = (
    "ocor-runtime/docs/governance_dossier/registers/"
    "OCOR_Requirement_Register_v1.1_APPROVED.md"
)
ADD = "ocor-runtime/docs/governance_dossier/OCOR_ADD_v1.3_APPROVED_BASELINE.md"
LLD = "docs/OCOR_LLD_v1.1.md"
ORCHESTRATOR = "ocor-runtime/src/ocor_runtime/c8/orchestrator.py"
STATE = "reports/development/EXECUTION_STATE.json"
MAP_PATH = "docs/security/OCOR_AGENTIC_RISK_MAP.md"
INVENTORY_PATH = "docs/security/agentic_risk_inventory.json"
REQUEST_PATH = "reports/development/decision_requests/AGENTIC-RISK-MAP-PARTIAL-GAPS.md"
REQUIREMENTS = ("NFR-038", "NFR-048", "NFR-050")
ABSENT = "ABSENT_NO_ROLE_CAPABILITY_REGISTER"
DECLARED = "DECLARED"


class Reference(TypedDict):
    anchor: str
    line: int
    path: str


class Control(TypedDict):
    anchor: str
    control_id: str
    path: str
    summary: str


class Row(TypedDict):
    id: str
    name: str
    outcome: str
    reason: str
    references: list[Reference]
    requirements: list[str]
    summaries: list[str]


class RoleRecord(TypedDict):
    admitted_capabilities: list[str]
    capability_binding: str
    enum_name: str
    label: str
    outputs: list[str]


class ToolRecord(TypedDict):
    contract_id: str
    contract_version: str
    contract_digest: str
    contract_source: str
    approval: dict[str, object]
    effect_class: str
    risk_class: str
    source: str
    tool_name: str


class Inventory(TypedDict):
    agent_roles: list[RoleRecord]
    completed_evidence_tasks: list[str]
    orchestrator_sha256: str
    register_lines: dict[str, int]
    review_sealed: bool
    rows: list[Row]
    tool_instance_register: str
    tools: list[ToolRecord]


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise SystemExit(f"cannot read {path} as UTF-8") from error


def _json(path: Path) -> object:
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate key")
        return result

    def finite(token: str) -> float:
        number = float(token)
        if not math.isfinite(number):
            raise ValueError("nonfinite number")
        return number

    try:
        return json.loads(
            _text(path),
            object_pairs_hook=unique,
            parse_float=finite,
            parse_constant=finite,
        )
    except (ValueError, RecursionError) as error:
        raise SystemExit(f"invalid inventory data: {path}") from error


def _line_of(text: str, anchor: str) -> int:
    for index, line in enumerate(text.splitlines(), start=1):
        if anchor in line:
            return index
    raise SystemExit(f"anchor not found: {anchor}")


def _cite(root: Path, path: str, anchor: str) -> Reference:
    return {
        "anchor": anchor,
        "line": _line_of(_text(root / path), anchor),
        "path": path,
    }


def _string_tuple(node: ast.AST) -> list[str] | None:
    if not isinstance(node, ast.Tuple):
        return None
    values: list[str] = []
    for element in node.elts:
        if isinstance(element, ast.Constant) and isinstance(element.value, str):
            values.append(element.value)
        else:
            return None
    return values


def _role_key(node: ast.AST) -> str | None:
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "AgentRole"
    ):
        return node.attr
    return None


def _role_map(node: ast.AST) -> dict[str, list[str]] | None:
    if isinstance(node, ast.Call):
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "MappingProxyType"
            and len(node.args) == 1
        ):
            return _role_map(node.args[0])
        return None
    if not isinstance(node, ast.Dict):
        return None
    found: dict[str, list[str]] = {}
    for key, value in zip(node.keys, node.values, strict=True):
        if key is None or value is None:
            return None
        role = _role_key(key)
        strings = _string_tuple(value)
        if role is None or role in found or strings is None or not all(strings):
            return None
        found[role] = strings
    return found


def _assignment_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
        if isinstance(target, ast.Name):
            return target.id
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return None


def _assignment_value(node: ast.AST) -> ast.AST | None:
    if isinstance(node, ast.Assign):
        return node.value
    if isinstance(node, ast.AnnAssign):
        return node.value
    return None


def parse_agent_roles(source: str) -> list[RoleRecord]:
    """Read agent roles, outputs and any declared capability allow-list."""

    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError) as error:
        raise SystemExit("invalid orchestrator source") from error
    labels: list[tuple[str, str]] = []
    outputs: dict[str, list[str]] = {}
    capabilities: dict[str, list[str]] | None = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "AgentRole":
            for item in node.body:
                if not isinstance(item, ast.Assign) or len(item.targets) != 1:
                    continue
                target = item.targets[0]
                if not isinstance(target, ast.Name):
                    continue
                if isinstance(item.value, ast.Constant) and isinstance(
                    item.value.value, str
                ):
                    labels.append((target.id, item.value.value))
            continue
        name = _assignment_name(node)
        value = _assignment_value(node)
        if name not in ("ROLE_CAPABILITIES", "ROLE_OUTPUTS"):
            continue
        mapping = _role_map(value) if value is not None else None
        if mapping is None:
            raise SystemExit(f"invalid role declaration: {name}")
        if name == "ROLE_CAPABILITIES":
            if capabilities is not None:
                raise SystemExit("duplicate capability map")
            capabilities = mapping
        else:
            outputs = mapping
    names = {name for name, _ in labels}
    if (
        not names
        or len(names) != len(labels)
        or (outputs.keys() | (capabilities or {}).keys()) - names
    ):
        raise SystemExit("unresolved or duplicate agent role")
    binding = DECLARED if capabilities is not None else ABSENT
    allowed = capabilities or {}
    return [
        {
            "admitted_capabilities": list(allowed.get(enum_name, [])),
            "capability_binding": binding if enum_name in allowed else ABSENT,
            "enum_name": enum_name,
            "label": label,
            "outputs": list(outputs.get(enum_name, [])),
        }
        for enum_name, label in labels
    ]


def tool_record(value: object) -> dict[str, object] | None:
    """Return a tool instance, or None when the object is a schema fragment."""

    if not isinstance(value, dict):
        return None
    name = value.get("tool_name")
    effect = value.get("effect_class")
    risk = value.get("risk_class")
    approval = value.get("approval")
    if not isinstance(name, str) or not isinstance(effect, str):
        return None
    if not isinstance(risk, str) or not isinstance(approval, dict):
        return None
    if not re.fullmatch("[a-z][a-z0-9_]{0,63}", name):
        return None
    if risk not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        return None
    if effect not in (
        "READ_ONLY",
        "ANALYZE",
        "SIMULATE",
        "PROPOSE_ACTION",
        "EXECUTE_APPROVED_ACTION",
    ):
        return None
    if approval.get("mode") not in ("NONE", "HUMAN_GATE", "DUAL_CONTROL"):
        return None
    cleaned: dict[str, object] = {}
    for key, item in approval.items():
        if not isinstance(key, str):
            return None
        cleaned[key] = item
    return {
        "approval": cleaned,
        "effect_class": effect,
        "risk_class": risk,
        "tool_name": name,
    }


def _objects(node: object) -> Iterator[dict[str, Any]]:
    if isinstance(node, dict):
        yield node
        for item in node.values():
            yield from _objects(item)
    elif isinstance(node, list):
        for item in node:
            yield from _objects(item)


def _identity(
    item: dict[str, Any], version_key: str, source: str
) -> tuple[str, str, str]:
    identifier, version, digest = (
        item.get(k) for k in ("contract_id", version_key, "contract_digest")
    )
    if not (
        isinstance(identifier, str)
        and identifier.strip()
        and isinstance(version, str)
        and version.strip()
        and isinstance(digest, str)
        and re.fullmatch("sha256:[a-f0-9]{64}", digest)
    ):
        raise SystemExit(f"invalid contract reference in {source}")
    return identifier, version, digest


def scan_tools(root: Path) -> list[ToolRecord]:
    """Join static ToolBinding declarations to ToolContracts without executing adapters."""
    contracts: dict[tuple[str, str, str], tuple[str, dict[str, Any]]] = {}
    bindings: list[tuple[str, dict[str, Any]]] = []
    for prefix in SCAN_ROOTS:
        base = root / prefix
        if not base.is_dir():
            raise SystemExit(f"missing contract directory: {prefix}")
        for path in sorted(base.rglob("*.json")):
            if path.name.endswith(".schema.json"):
                continue
            relative = path.relative_to(root).as_posix()
            payload = _json(path)
            for item in _objects(payload):
                if "tool_name" in item:
                    bindings.append((relative, item))
                if (
                    "contract_id" in item
                    and "version" in item
                    and ("effect_class" in item or "approval" in item)
                ):
                    key = _identity(item, "version", relative)
                    if key in contracts and contracts[key][1] != item:
                        raise SystemExit(f"conflicting tool contracts in {relative}")
                    contracts.setdefault(key, (relative, item))

    found: list[ToolRecord] = []
    for source, binding in bindings:
        identity = _identity(binding, "contract_version", source)
        if identity not in contracts:
            raise SystemExit(f"unresolved tool binding in {source}")
        contract_path, contract = contracts[identity]
        name = binding["tool_name"]
        if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_]{0,63}", name):
            raise SystemExit(f"invalid tool name in {source}")
        if any(
            k in binding and binding[k] != contract.get(k)
            for k in ("risk_class", "effect_class", "approval")
        ):
            raise SystemExit(f"tool binding overrides its contract in {source}")
        if tool_record({**contract, "tool_name": name}) is None:
            raise SystemExit(f"incomplete tool contract in {contract_path}")
        found.append(
            {
                "tool_name": name,
                "source": source,
                "contract_source": contract_path,
                "contract_id": identity[0],
                "contract_version": identity[1],
                "contract_digest": identity[2],
                "approval": contract["approval"],
                "effect_class": contract["effect_class"],
                "risk_class": contract["risk_class"],
            }
        )
    return sorted(found, key=lambda tool: (tool["source"], tool["tool_name"]))


def _completed(root: Path) -> list[str]:
    payload = _json(root / STATE)
    if not isinstance(payload, dict):
        raise SystemExit("execution state is not an object")
    tasks = payload.get("completed_evidence_tasks")
    if not isinstance(tasks, list) or not all(isinstance(item, str) for item in tasks):
        raise SystemExit("completed_evidence_tasks is not a list of strings")
    if any(not re.fullmatch(r"OCOR-DEV-[0-9]{4}", task) for task in tasks) or len(
        tasks
    ) != len(set(tasks)):
        raise SystemExit("invalid or duplicate completed task")
    return sorted(tasks)


def _register_lines(root: Path) -> dict[str, int]:
    text = _text(root / REGISTER)
    lines: dict[str, int] = {}
    for requirement_id in REQUIREMENTS:
        needle = f"| `{requirement_id}` |"
        found = [
            index
            for index, line in enumerate(text.splitlines(), start=1)
            if needle in line
        ]
        if len(found) != 1:
            raise SystemExit(f"{requirement_id} not found once in the register")
        lines[requirement_id] = found[0]
    return lines


def _controls() -> dict[str, tuple[Control, ...]]:
    return {
        "ASI01": (
            {
                "anchor": "instruction_pin: str",
                "control_id": "C8-INSTRUCTION-PIN",
                "path": "ocor-runtime/src/ocor_runtime/c8/tool_runtime.py",
                "summary": "Each agent run carries a model pin and an instruction pin.",
            },
        ),
        "ASI02": (
            {
                "anchor": 'TOOL_CONTRACT_SCHEMA_ID = "urn:ocor:schema:mcp-tool-contract:1.2"',
                "control_id": "C8-TOOL-CONTRACT",
                "path": "ocor-runtime/src/ocor_runtime/c8/tool_contract.py",
                "summary": "Admitted tools use the closed mcp-tool-contract schema.",
            },
            {
                "anchor": (
                    "The risk class of an action is the risk class of its "
                    "signed ActionType"
                ),
                "control_id": "C6-SIGNED-RISK",
                "path": "ocor-runtime/src/ocor_runtime/c6/contract.py",
                "summary": "Risk and effect come from the signed ActionType.",
            },
        ),
        "ASI03": (
            {
                "anchor": "class IdentityRegistry:",
                "control_id": "C2-IDENTITY-REGISTRY",
                "path": "ocor-runtime/src/ocor_runtime/c2_identity.py",
                "summary": "Principals are read from the identity registry.",
            },
            {
                "anchor": "def verify_signed_delegation(",
                "control_id": "SIGNED-DELEGATION",
                "path": "ocor-runtime/src/ocor_runtime/security/control_plane.py",
                "summary": "A delegation is accepted only when its signature verifies.",
            },
            {
                "anchor": "workload_identity must be a SPIFFE ID",
                "control_id": "C8-SPIFFE-BINDING",
                "path": "ocor-runtime/src/ocor_runtime/c8/tool_runtime.py",
                "summary": "Workload identity on a tool call is a SPIFFE ID.",
            },
        ),
        "ASI04": (
            {
                "anchor": '"acquired_at": "2026-10-01T16:38:05Z"',
                "control_id": "TOOLCHAIN-LOCK",
                "path": "infra/toolchain.lock.json",
                "summary": "Host tools are digest-pinned in the toolchain lock.",
            },
            {
                "anchor": "name: OCOR supply-chain gates",
                "control_id": "CI-SUPPLY-CHAIN",
                "path": ".github/workflows/ocor-supply-chain.yml",
                "summary": "CI runs a supply-chain gate on pull requests.",
            },
            {
                "anchor": "Fuseki SHA512 mismatch; possible supply-chain failure",
                "control_id": "FUSEKI-SHA512",
                "path": "scripts/acquire_fuseki_archive.py",
                "summary": "The Fuseki archive is refused when its SHA-512 mismatches.",
            },
        ),
        "ASI05": (
            {
                "anchor": "if name not in grant.tool_names:",
                "control_id": "C8-NAMED-TOOL-GRANT",
                "path": "ocor-runtime/src/ocor_runtime/c8/tool_runtime.py",
                "summary": "A call is refused when the tool is outside the grant.",
            },
        ),
        "ASI06": (
            {
                "anchor": '"instruction_eligible": item.instruction_eligible',
                "control_id": "MEMORY-INSTRUCTION-ELIGIBLE",
                "path": "ocor-runtime/src/ocor_runtime/memory/context.py",
                "summary": "Memory context carries the instruction-eligible flag.",
            },
            {
                "anchor": "exclude_taint_labels",
                "control_id": "MEMORY-TAINT-FILTER",
                "path": "ocor-runtime/src/ocor_runtime/memory/retrieval.py",
                "summary": "Retrieval can exclude taint labels inside the query.",
            },
        ),
        "ASI07": (
            {
                "anchor": 'MESSAGE_TAINT: tuple[str, ...] = ("AGENT_MESSAGE", "UNTRUSTED")',
                "control_id": "C8-MESSAGE-TAINT",
                "path": "ocor-runtime/src/ocor_runtime/c8/orchestrator.py",
                "summary": "Agent messages are tainted as untrusted.",
            },
        ),
        "ASI08": (
            {
                "anchor": "stop atomically increments a monotonic",
                "control_id": "C6-STOP-EPOCH",
                "path": "ocor-runtime/src/ocor_runtime/c6/safety.py",
                "summary": "Stop increments a monotonic stop epoch.",
            },
        ),
        "ASI09": (
            {
                "anchor": "def gate_disposition(",
                "control_id": "C6-HUMAN-GATE",
                "path": "ocor-runtime/src/ocor_runtime/c6/human_gate.py",
                "summary": "Approval follows the risk class, not the caller.",
            },
            {
                "anchor": "class BreakGlassController:",
                "control_id": "C6-BREAK-GLASS",
                "path": "ocor-runtime/src/ocor_runtime/c6/safety.py",
                "summary": "Break-glass is a verified, short-lived grant.",
            },
        ),
        "ASI10": (
            {
                "anchor": "EMERGENCY_STOP_ACTIVE",
                "control_id": "C8-EMERGENCY-STOP",
                "path": "ocor-runtime/src/ocor_runtime/c8/tool_runtime.py",
                "summary": "An active emergency stop refuses the tool effect.",
            },
            {
                "anchor": "stop atomically increments a monotonic",
                "control_id": "C6-STOP-EPOCH",
                "path": "ocor-runtime/src/ocor_runtime/c6/safety.py",
                "summary": "The stop epoch is outside the agent.",
            },
        ),
    }


def _normative() -> dict[str, tuple[tuple[str, str], ...]]:
    add_goal = "Prompt, Goal, Message o Memory non modificano il Tool Contract"
    add_unlisted = "tool non allow-listed non sono capability esportabili"
    return {
        "ASI01": ((ADD, add_goal), (LLD, "instruction_eligible=true")),
        "ASI02": ((ADD, add_unlisted), (LLD, "capability_id")),
        "ASI03": (
            (ADD, "SVID scaduto, revocato o non attestato"),
            (LLD, "delegation_ref"),
        ),
        "ASI04": (
            (ADD, "OCOR sovereign trust boundary"),
            (LLD, "Immagini, SBOM, schema, policy"),
        ),
        "ASI05": ((ADD, add_unlisted), (LLD, "capability_id")),
        "ASI06": (
            (ADD, "Memory non modificano il Tool Contract"),
            (LLD, "instruction_eligible=true"),
        ),
        "ASI07": (
            (ADD, "Message o Memory non modificano il Tool Contract"),
            (LLD, "Handoff conserva sender, recipient"),
        ),
        "ASI08": (
            (ADD, "L'attivazione incrementa un"),
            (LLD, "L'accettazione dello stop incrementa atomicamente"),
        ),
        "ASI09": (
            (ADD, "Il break-glass è una Delegation eccezionale firmata"),
            (LLD, "Reset richiede dual control"),
        ),
        "ASI10": (
            (ADD, "Emergency Control Plane è esterno agli agenti"),
            (LLD, "L'accettazione dello stop incrementa atomicamente"),
        ),
    }


def _tests() -> dict[str, tuple[tuple[str, str], ...]]:
    c8 = "ocor-runtime/tests/tasks/test_ocor_dev_rem_0058.py"
    return {
        "ASI01": (
            (
                c8,
                "def test_ncr_c8_005_the_agent_binding_pins_its_model_and_instructions(",
            ),
        ),
        "ASI02": (
            (
                c8,
                "def test_ncr_c8_004_only_allow_listed_tools_are_exported_and_callable(",
            ),
        ),
        "ASI03": (
            (
                "ocor-runtime/tests/tasks/test_ocor_dev_0048.py",
                "def test_forged_delegation_chain_fails_closed(",
            ),
        ),
        "ASI04": (
            (
                "reports/tests/test_fuseki_archive_acquisition.py",
                "def test_wrong_download_digest_is_not_retried_or_cached(",
            ),
        ),
        "ASI05": (
            (
                c8,
                "def test_ncr_c8_004_the_runtime_dispatches_only_contract_bound_allow_listed_tools(",
            ),
        ),
        "ASI06": (
            (
                "ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py",
                "def test_fgm_08_positive_injected_memory_is_tainted_escaped_untrusted_data_and_grants_no_authority(",
            ),
        ),
        "ASI07": (
            (
                c8,
                "def test_ncr_c8_001_a_message_injection_changes_neither_state_nor_capability(",
            ),
        ),
        "ASI08": (
            (
                "ocor-runtime/tests/tasks/test_ocor_dev_0047.py",
                "def test_a_call_fenced_to_a_stale_epoch_produces_no_tool_effect(",
            ),
        ),
        "ASI09": (
            (
                "ocor-runtime/tests/tasks/test_ocor_dev_0044.py",
                "def test_a_grant_without_two_distinct_approvers_is_refused(",
            ),
        ),
        "ASI10": (
            (
                "ocor-runtime/tests/tasks/test_ocor_dev_0047.py",
                "def test_an_active_emergency_stop_produces_no_tool_effect(",
            ),
        ),
    }


def _outcome(resolved: bool, review_sealed: bool) -> tuple[str, str]:
    if not resolved:
        return (
            "GAP",
            "No cited control resolves at this head.",
        )
    if not review_sealed:
        return (
            "PARTIAL",
            "Controls resolve, and OCOR-DEV-0062 is not a completed evidence task. "
            "NFR-048 is therefore not sealed. This map is not that campaign.",
        )
    return (
        "CONTROL_PRESENT",
        "Cited controls resolve and OCOR-DEV-0062 is completed.",
    )


def build(root: Path) -> Inventory:
    source = _text(root / ORCHESTRATOR)
    roles = parse_agent_roles(source)
    tools = scan_tools(root)
    completed = _completed(root)
    review_sealed = "OCOR-DEV-0062" in completed
    register_lines = _register_lines(root)
    controls = _controls()
    normative = _normative()
    tests = _tests()
    names = (
        ("ASI01", "Agent Goal Hijack"),
        ("ASI02", "Tool Misuse and Exploitation"),
        ("ASI03", "Identity and Privilege Abuse"),
        ("ASI04", "Agentic Supply Chain Vulnerabilities"),
        ("ASI05", "Unexpected Code Execution"),
        ("ASI06", "Memory and Context Poisoning"),
        ("ASI07", "Insecure Inter-Agent Communication"),
        ("ASI08", "Cascading Failures"),
        ("ASI09", "Human-Agent Trust Exploitation"),
        ("ASI10", "Rogue Agents"),
    )
    rows: list[Row] = []
    for identifier, name in names:
        references: list[Reference] = []
        summaries: list[str] = []
        for control in controls[identifier]:
            references.append(_cite(root, control["path"], control["anchor"]))
            summaries.append(f"{control['control_id']}: {control['summary']}")
        for path, anchor in normative[identifier]:
            references.append(_cite(root, path, anchor))
        for path, anchor in tests[identifier]:
            references.append(_cite(root, path, anchor))
        outcome, reason = _outcome(bool(summaries), review_sealed)
        rows.append(
            {
                "id": identifier,
                "name": name,
                "outcome": outcome,
                "reason": reason,
                "references": references,
                "requirements": list(REQUIREMENTS),
                "summaries": summaries,
            }
        )
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
    register = "INSTANCES" if tools else "NO_ADMITTED_INSTANCE"
    return {
        "agent_roles": roles,
        "completed_evidence_tasks": completed,
        "orchestrator_sha256": digest,
        "register_lines": register_lines,
        "review_sealed": review_sealed,
        "rows": rows,
        "tool_instance_register": register,
        "tools": tools,
    }


def _cell(value: str) -> str:
    return value.replace("|", r"\|")


def render_markdown(inventory: Inventory) -> str:
    lines = [
        "# OCOR agentic risk map",
        "",
        "This document is a derived reading of the repository at the head that",
        "generated it. It is not evidence and it is not a conformance claim.",
        "NFR-050 forbids a PoC claim of legal conformity, certification,",
        "accreditation, classified-data authorisation or operational readiness.",
        "Claims stay E1=0, E2=0, Verified=0, runtime NOT_ESTABLISHED, PoC NO-GO",
        "and Production NO-GO. Where this page and a normative source disagree,",
        "the normative source prevails.",
        "",
        "Category labels are those of the OWASP Top 10 for Agentic Applications",
        "2026 (OWASP GenAI Security Project, 9 December 2025). This page does",
        "not copy that text. The agent and tool inventory is generated by",
        "`scripts/generate_agentic_risk_inventory.py` and is not written by hand.",
        "",
        "OCOR-DEV-0062 covers NFR-048. "
        + (
            "The task appears in the completed task list."
            if inventory["review_sealed"]
            else "The task is still pending."
        ),
        "This map is an informative annex for the future OCOR-DEV-0069 package.",
        "",
        "| Category | Outcome | Controls | Register v1.1 | ADD and LLD | Implementation | Test |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in inventory["rows"]:
        controls = " ".join(row["summaries"])
        requirements = ", ".join(
            f"[{req} L{number}](../../{REGISTER}#L{number})"
            for req in row["requirements"]
            for number in [inventory["register_lines"][req]]
        )
        design: list[str] = []
        code: list[str] = []
        tests: list[str] = []
        for ref in row["references"]:
            path, line = ref["path"], ref["line"]
            label = {ADD: "ADD", LLD: "LLD"}.get(path, Path(path).name)
            link = f"[{label} L{line}](../../{path}#L{line})"
            if path in (ADD, LLD):
                design.append(link)
            elif "tests/" in path:
                tests.append(link)
            else:
                code.append(link)
        lines.append(
            f"| {row['id']} {row['name']} | {row['outcome']} | {_cell(controls)} | "
            f"{requirements} | {', '.join(design)} | {', '.join(code)} | {', '.join(tests)} |"
        )
    lines.extend(
        [
            "",
            "## How a row is scored",
            "",
            "A row is `GAP` when none of its controls resolve. A resolved row is",
            "`PARTIAL` while OCOR-DEV-0062 is unsealed. `CONTROL_PRESENT` would",
            "require that seal. Requirements on every row are NFR-038, NFR-048",
            "and NFR-050. Code, tests and normative lines are in the inventory.",
            "",
            "## Agent roles",
            "",
            "Roles are the `AgentRole` enum in `c8/orchestrator.py`. Admitted",
            "capabilities are a role allow-list when the module declares one.",
            "An absent binding conveys no role-level permission.",
            "",
            "| Role | Outputs | Admitted capabilities | Binding |",
            "| --- | --- | --- | --- |",
        ]
    )
    for role in inventory["agent_roles"]:
        outputs = ", ".join(role["outputs"]) or "(none)"
        capabilities = ", ".join(role["admitted_capabilities"]) or "(none)"
        lines.append(
            f"| {role['label']} | {_cell(outputs)} | {capabilities} | "
            f"{role['capability_binding']} |"
        )
    lines.extend(
        [
            "",
            "## Tools",
            "",
            "The inventory links tool bindings to contracts by identifier, version",
            "and digest, following the [registry](../../ocor-runtime/src/ocor_runtime/c8/tool_contract.py).",
            "It reads static JSON declarations in the following directories.",
            "",
            *[f"- `{path}`" for path in SCAN_ROOTS],
            "",
            "Schemas describe possible values. Runtime registrations are outside this scan.",
            "",
            f"Register status: `{inventory['tool_instance_register']}`.",
            f"Instances: {len(inventory['tools'])}.",
            "",
        ]
    )
    if not inventory["tools"]:
        lines.append("No tool binding was found in the scanned directories.")
    else:
        lines.extend(
            [
                "| Tool | Contract | Effect | Risk | Approval | Binding source |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for tool in inventory["tools"]:
            approval = _cell(json.dumps(tool["approval"], sort_keys=True))
            lines.append(
                f"| {tool['tool_name']} | [{tool['contract_id']}@{tool['contract_version']}]"
                f"(../../{tool['contract_source']}) | {tool['effect_class']} | "
                f"{tool['risk_class']} | {approval} | {tool['source']} |"
            )
    lines.extend(["", "## References", ""])
    for row in inventory["rows"]:
        lines.append(f"### {row['id']}")
        lines.append("")
        lines.append(row["reason"])
        lines.append("")
        for ref in row["references"]:
            lines.append(f"- `{ref['path']}` line {ref['line']}: `{ref['anchor']}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_json(inventory: Inventory) -> str:
    return json.dumps(inventory, indent=2, sort_keys=True, allow_nan=False) + "\n"


# The disposition at 9dee4e03 is a read-only input after the PO decision.
DECIDED_SHA256 = "8b5387d46714436e8713b624fbbadb4e062e787407298017d9f11b717c6d020e"


def _decision_intact(root: Path) -> bool:
    path = root / REQUEST_PATH
    return (
        path.is_file()
        and hashlib.sha256(path.read_bytes()).hexdigest() == DECIDED_SHA256
    )


def render_all(root: Path) -> dict[str, str]:
    inventory = build(root)
    return {
        INVENTORY_PATH: render_json(inventory),
        MAP_PATH: render_markdown(inventory),
    }


def differences(root: Path) -> list[str]:
    problems: list[str] = [] if _decision_intact(root) else [REQUEST_PATH]
    for relative, text in render_all(root).items():
        path = root / relative
        if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
            problems.append(relative)
    return problems


def write(root: Path) -> None:
    if not _decision_intact(root):
        raise SystemExit(f"missing or changed PO disposition: {REQUEST_PATH}")
    outputs = render_all(root)
    for relative in outputs:
        path = root / relative
        if path.resolve() != root.resolve() / relative or (
            path.exists() and (not path.is_file() or path.stat().st_nlink != 1)
        ):
            raise SystemExit(f"unsafe output path: {relative}")
    for relative, text in outputs.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.write:
            write(args.root)
            return 0
        problems = differences(args.root)
    except (OSError, UnicodeError, RecursionError) as error:
        raise SystemExit(f"inventory operation failed: {error}") from error
    if problems:
        print("mismatch: " + ", ".join(problems), file=sys.stderr)
        return 1
    print("match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
