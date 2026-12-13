#!/usr/bin/env python3
"""The agentic risk inventory is generated, and the map does not claim conformance."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "generate_agentic_risk_inventory.py"
ASI_NAMES = (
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
OPTION_LINE = re.compile(r"^[A-Z]?[0-9]{1,2}\. \*\*")


def _load() -> Any:
    spec = importlib.util.spec_from_file_location(
        "generate_agentic_risk_inventory", MODULE_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AgenticRiskInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load()
        cls.inventory = cls.mod.build(ROOT)

    def test_rows_follow_the_ten_named_categories(self) -> None:
        rows = self.inventory["rows"]
        self.assertEqual([(row["id"], row["name"]) for row in rows], list(ASI_NAMES))
        for row in rows:
            self.assertIn(row["outcome"], ("CONTROL_PRESENT", "PARTIAL", "GAP"))

    def test_no_row_is_control_present_while_the_review_is_unsealed(self) -> None:
        completed = set(self.inventory["completed_evidence_tasks"])
        self.assertNotIn("OCOR-DEV-0062", completed)
        self.assertTrue(self.inventory["rows"])
        self.assertTrue(
            all(row["outcome"] != "CONTROL_PRESENT" for row in self.inventory["rows"])
        )

    def test_every_citation_anchor_is_on_the_cited_line(self) -> None:
        for row in self.inventory["rows"]:
            for ref in row["references"]:
                path = ROOT / ref["path"]
                self.assertTrue(path.is_file(), ref["path"])
                line = path.read_text(encoding="utf-8").splitlines()[ref["line"] - 1]
                self.assertIn(ref["anchor"], line)

    def test_register_lines_are_the_approved_v1_1_rows(self) -> None:
        lines = self.inventory["register_lines"]
        self.assertEqual(lines["NFR-038"], 292)
        self.assertEqual(lines["NFR-048"], 314)
        self.assertEqual(lines["NFR-050"], 318)

    def test_roles_come_from_the_orchestrator_and_have_no_capability_list(self) -> None:
        labels = [role["label"] for role in self.inventory["agent_roles"]]
        self.assertEqual(
            labels,
            [
                "Fusion/Identity",
                "Hypothesis",
                "Causal",
                "Policy",
                "Challenger",
                "Coordinator",
            ],
        )
        for role in self.inventory["agent_roles"]:
            self.assertEqual(role["admitted_capabilities"], [])
            self.assertEqual(
                role["capability_binding"], "ABSENT_NO_ROLE_CAPABILITY_REGISTER"
            )
            self.assertTrue(role["outputs"])

    def test_a_declared_capability_map_is_read_and_a_schema_is_not_a_tool(self) -> None:
        source = (
            "class AgentRole:\n"
            "    POLICY = 'Policy'\n"
            "ROLE_CAPABILITIES = {'POLICY': ('cap:read',)}\n"
        )
        # The repository parser accepts the real Enum form, not this shorthand.
        parsed = self.mod.parse_agent_roles(
            "from enum import Enum\n"
            "class AgentRole(Enum):\n"
            "    POLICY = 'Policy'\n"
            "ROLE_CAPABILITIES = {AgentRole.POLICY: ('cap:read',)}\n"
        )
        self.assertEqual(parsed[0]["admitted_capabilities"], ["cap:read"])
        self.assertEqual(parsed[0]["capability_binding"], "DECLARED")
        self.assertFalse(
            self.mod.tool_record(
                {
                    "tool_name": {"type": "string"},
                    "effect_class": {"enum": ["ANALYZE"]},
                    "risk_class": {"enum": ["LOW"]},
                    "approval": {"type": "object"},
                }
            )
        )
        self.assertEqual(
            self.mod.tool_record(
                {
                    "tool_name": "note",
                    "effect_class": "ANALYZE",
                    "risk_class": "LOW",
                    "approval": {"mode": "HUMAN_GATE"},
                }
            ),
            {
                "approval": {"mode": "HUMAN_GATE"},
                "effect_class": "ANALYZE",
                "risk_class": "LOW",
                "tool_name": "note",
            },
        )
        self.assertIn("POLICY", source)

    def test_contract_directories_do_not_invent_tools(self) -> None:
        for tool in self.inventory["tools"]:
            self.assertRegex(tool["tool_name"], r"^[a-z][a-z0-9_-]{0,64}$")
            self.assertIsInstance(tool["effect_class"], str)
            self.assertIsInstance(tool["risk_class"], str)
            self.assertIsInstance(tool["approval"], dict)
            self.assertTrue(tool["source"].startswith(self.mod.SCAN_ROOTS))

    def test_document_is_not_a_conformance_claim(self) -> None:
        text = (ROOT / "docs" / "security" / "OCOR_AGENTIC_RISK_MAP.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(text.startswith("# "))
        self.assertIn("not evidence", text)
        self.assertIn("not a conformance claim", text)
        self.assertIn("NFR-050", text)
        self.assertIn("E1=0", text)
        self.assertNotIn("Agent Goal Hijack occurs", text)
        for _asi, name in ASI_NAMES:
            self.assertEqual(text.count(name), 1)

    def test_committed_outputs_match_the_generator(self) -> None:
        self.assertEqual(self.mod.differences(ROOT), [])

    def test_one_decision_request_lists_every_open_row_and_blocks_nobody(self) -> None:
        path = (
            ROOT
            / "reports"
            / "development"
            / "decision_requests"
            / "AGENTIC-RISK-MAP-PARTIAL-GAPS.md"
        )
        text = path.read_text(encoding="utf-8")
        options = [line for line in text.splitlines() if OPTION_LINE.match(line)]
        self.assertEqual(len(options), 3)
        self.assertIn("non blocca alcun task", text)
        open_rows = [
            row["id"]
            for row in self.inventory["rows"]
            if row["outcome"] in ("PARTIAL", "GAP")
        ]
        self.assertTrue(open_rows)
        for identifier in open_rows:
            self.assertIn(identifier, text)
        self.assertEqual(
            json.loads(
                (ROOT / "docs" / "security" / "agentic_risk_inventory.json").read_text(
                    encoding="utf-8"
                )
            )["rows"][0]["id"],
            "ASI01",
        )


class RiskMapRefreshTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_each_table_row_locates_requirements_both_designs_code_and_test(
        self,
    ) -> None:
        inventory = self.mod.build(ROOT)
        text = self.mod.render_markdown(inventory)
        for row in inventory["rows"]:
            with self.subTest(category=row["id"]):
                (line,) = [
                    s for s in text.splitlines() if s.startswith("| " + row["id"])
                ]
                for requirement, number in inventory["register_lines"].items():
                    self.assertIn(f"{requirement} L{number}", line)
                paths = {r["path"] for r in row["references"]}
                self.assertIn(self.mod.ADD, paths)
                self.assertIn(self.mod.LLD, paths)
                self.assertTrue(any("tests/" in path for path in paths))
                for ref in row["references"]:
                    self.assertIn(f"../../{ref['path']}#L{ref['line']}", line)

    def test_regeneration_preserves_the_decided_request_and_detects_drift(self) -> None:
        sources = {
            self.mod.REGISTER,
            self.mod.ORCHESTRATOR,
            self.mod.STATE,
            self.mod.REQUEST_PATH,
        }
        for row in self.mod.build(ROOT)["rows"]:
            sources.update(ref["path"] for ref in row["references"])
        for path in sources:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_bytes((ROOT / path).read_bytes())
        for base in self.mod.SCAN_ROOTS:
            (self.root / base).mkdir(parents=True, exist_ok=True)
        request = self.root / self.mod.REQUEST_PATH
        decided = request.read_bytes()
        self.mod.write(self.root)
        self.assertEqual(request.read_bytes(), decided)
        self.assertEqual(self.mod.differences(self.root), [])
        for data in (decided + b" ", None):
            if data is None:
                request.unlink()
            else:
                request.write_bytes(data)
            self.assertEqual(self.mod.differences(self.root), [self.mod.REQUEST_PATH])
            with self.assertRaises(SystemExit):
                self.mod.write(self.root)
            self.assertEqual(request.read_bytes() if request.exists() else None, data)

    def test_binding_requires_the_exact_contract_version_and_digest(self) -> None:
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        base = self.root / self.mod.SCAN_ROOTS[0]
        contract = dict(
            contract_id="tool.note",
            version="1.0.0",
            contract_digest="sha256:" + "a" * 64,
            approval={"mode": "HUMAN_GATE"},
            risk_class="HIGH",
            effect_class="ANALYZE",
        )
        binding = dict(
            tool_name="note",
            contract_id="tool.note",
            contract_version="1.0.0",
            contract_digest=contract["contract_digest"],
            binding_id="binding.note",
        )
        (base / "contract.json").write_text(json.dumps(contract))
        self.assertEqual(self.mod.scan_tools(self.root), [])
        path = base / "binding.json"
        path.write_text(json.dumps(binding))
        (tool,) = self.mod.scan_tools(self.root)
        self.assertEqual(tool["contract_id"], contract["contract_id"])
        self.assertEqual(tool["approval"], contract["approval"])
        self.assertEqual(tool["risk_class"], "HIGH")
        self.assertEqual(tool["effect_class"], "ANALYZE")
        inventory = self.mod.build(ROOT)
        inventory.update(tools=[tool], tool_instance_register="INSTANCES")
        rendered = self.mod.render_markdown(inventory)
        self.assertIn("tool.note@1.0.0", rendered)
        self.assertIn("HUMAN_GATE", rendered)
        for field in ("contract_id", "contract_version", "contract_digest"):
            with self.subTest(field=field):
                path.write_text(json.dumps({**binding, field: "other"}))
                with self.assertRaises(SystemExit):
                    self.mod.scan_tools(self.root)
        path.write_text(json.dumps(binding))
        (base / "ambiguous.json").write_text(
            json.dumps({**contract, "risk_class": "LOW"})
        )
        with self.assertRaises(SystemExit):
            self.mod.scan_tools(self.root)

    def test_unreadable_inventory_is_not_an_empty_register(self) -> None:
        with self.assertRaises(SystemExit):
            self.mod.scan_tools(self.root)
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True)
        (self.root / self.mod.SCAN_ROOTS[0] / "tools.json").write_text("{")
        with self.assertRaises(SystemExit):
            self.mod.scan_tools(self.root)

    def test_strict_json_is_shared_by_the_task_and_tool_readers(self) -> None:
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True)
        path = self.root / self.mod.SCAN_ROOTS[0] / "tools.json"
        state = self.root / self.mod.STATE
        state.parent.mkdir(parents=True)
        for value in (
            b"NaN",
            b"Infinity",
            b"-Infinity",
            b"1e400",
            b'{"a":1,"a":2}',
            b'"\xff"',
        ):
            for target, reader in (
                (state, self.mod._completed),
                (path, self.mod.scan_tools),
            ):
                with self.subTest(path=target.name, value=value):
                    target.write_bytes(
                        b'{"completed_evidence_tasks":[],"data":' + value + b"}"
                    )
                    with self.assertRaises(SystemExit):
                        reader(self.root)

    def test_malformed_role_maps_cannot_masquerade_as_absent(self) -> None:
        prefix = "class AgentRole(Enum):\n    POLICY = 'Policy'\n"
        for value in (
            "None",
            "{AgentRole.UNKNOWN: ('a',)}",
            "{AgentRole.POLICY: (1,)}",
            "{AgentRole.POLICY: ('a',), AgentRole.POLICY: ()}",
        ):
            with self.subTest(value=value), self.assertRaises(SystemExit):
                self.mod.parse_agent_roles(prefix + "ROLE_CAPABILITIES = " + value)

    def test_contract_matching_is_independent_of_declaration_order(self) -> None:
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True)
        path = self.root / self.mod.SCAN_ROOTS[0] / "registry.json"
        records = []
        for name, risk in (("x", "LOW"), ("y", "HIGH")):
            key = dict(contract_id=name, contract_digest="sha256:" + "b" * 64)
            records.extend(
                [
                    dict(
                        **key,
                        version="1.0.0",
                        approval={"mode": "DUAL_CONTROL"},
                        effect_class="READ_ONLY",
                        risk_class=risk,
                    ),
                    dict(
                        **key, tool_name=name, binding_id=name, contract_version="1.0.0"
                    ),
                ]
            )
        for order in permutations(records):
            path.write_text(json.dumps(order))
            actual = self.mod.scan_tools(self.root)
            self.assertEqual(
                [(t["tool_name"], t["risk_class"]) for t in actual],
                [("x", "LOW"), ("y", "HIGH")],
            )

    def test_tool_binding_cannot_override_or_erase_the_approval(self) -> None:
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True)
        path = self.root / self.mod.SCAN_ROOTS[0] / "registry.json"
        key = dict(contract_id="note", contract_digest="sha256:" + "a" * 64)
        binding = dict(
            **key, tool_name="note", binding_id="note", contract_version="1.0.0"
        )
        contract = dict(
            **key,
            version="1.0.0",
            effect_class="READ_ONLY",
            risk_class="HIGH",
            approval={"mode": "HUMAN_GATE"},
        )
        for changes in (
            {"approval": {}},
            {"approval": {"mode": True}},
            {"risk_class": "unknown"},
            {"effect_class": ""},
        ):
            for side in (0, 1):
                with self.subTest(changes=changes, side=side):
                    docs = [contract.copy(), binding.copy()]
                    docs[side].update(changes)
                    path.write_text(json.dumps(docs))
                    with self.assertRaises(SystemExit):
                        self.mod.scan_tools(self.root)

    def test_missing_or_duplicate_register_rows_and_missing_anchors(self) -> None:
        register = self.root / self.mod.REGISTER
        register.parent.mkdir(parents=True)
        for requirement in ("NFR-038", "NFR-048", "NFR-050"):
            for count in (0, 2):
                lines = (ROOT / self.mod.REGISTER).read_text().splitlines(keepends=True)
                register.write_text(
                    "".join(
                        line * count if f"| `{requirement}` |" in line else line
                        for line in lines
                    )
                )
                with (
                    self.subTest(req=requirement, count=count),
                    self.assertRaises(SystemExit),
                ):
                    self.mod._register_lines(self.root)
        with self.assertRaises(SystemExit):
            self.mod._cite(self.root, self.mod.REGISTER, "missing-anchor")
        with self.assertRaises(SystemExit):
            self.mod._cite(self.root, self.mod.ADD, "missing-file")

    def test_stale_outputs_and_links_cannot_change_the_decision(self) -> None:
        for directory in self.mod.SCAN_ROOTS:
            (self.root / directory).mkdir(parents=True)
        sources = {
            self.mod.REGISTER,
            self.mod.ORCHESTRATOR,
            self.mod.STATE,
            self.mod.REQUEST_PATH,
        }
        for row in self.mod.build(ROOT)["rows"]:
            sources.update(ref["path"] for ref in row["references"])
        for path in sources:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_bytes((ROOT / path).read_bytes())
        cli = ["--root", str(self.root)]
        self.assertEqual(self.mod.main(cli + ["--check"]), 1)
        self.assertEqual(self.mod.main(cli + ["--write"]), 0)
        expected = self.mod.render_all(self.root)
        self.assertEqual(self.mod.main(cli + ["--write"]), 0)
        self.assertEqual(self.mod.main(cli + ["--check"]), 0)
        decision = self.root / self.mod.REQUEST_PATH
        original = decision.read_bytes()
        for relative, text in expected.items():
            output = self.root / relative
            self.assertEqual(output.read_bytes(), text.encode())
            for kind in ("hard", "symbolic"):
                with self.subTest(output=relative, kind=kind):
                    output.unlink()
                    if kind == "hard":
                        output.hardlink_to(decision)
                    else:
                        output.symlink_to(decision)
                    try:
                        with self.assertRaises(SystemExit):
                            self.mod.write(self.root)
                        self.assertEqual(decision.read_bytes(), original)
                    finally:
                        output.unlink()
                        decision.write_bytes(original)
                        output.write_text(text)
        with self.assertRaises(SystemExit):
            self.mod.main(cli + ["--check", "--write"])

    def test_all_outcomes_and_invalid_task_shapes(self) -> None:
        for resolved, sealed, expected in (
            (False, False, "GAP"),
            (False, True, "GAP"),
            (True, False, "PARTIAL"),
            (True, True, "CONTROL_PRESENT"),
        ):
            with self.subTest(resolved=resolved, sealed=sealed):
                self.assertEqual(self.mod._outcome(resolved, sealed)[0], expected)
        path = self.root / self.mod.STATE
        path.parent.mkdir(parents=True)
        for invalid in (None, {}, [False], [""], ["OCOR-DEV-0062"] * 2):
            path.write_text(json.dumps({"completed_evidence_tasks": invalid}))
            with self.subTest(invalid=invalid), self.assertRaises(SystemExit):
                self.mod._completed(self.root)


if __name__ == "__main__":
    unittest.main()
