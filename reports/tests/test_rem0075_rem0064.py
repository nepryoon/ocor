"""Differential checks of the REM-0064 roles scan. No campaign credit."""

from __future__ import annotations

import ast
import copy
import importlib.util
import itertools
import json
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]

SCAN_ROLES_HEAD = "abc123def456" + "0" * 28
SCAN_ROLES_REQUEST = "OCOR-DEV-REM-0064-abc123def456-pre"
SCAN_ROLES_LIMITS = "Revisore di riserva: Cursor grok-4.7-xhigh (xAI)."
SCAN_ROLES_CITATION = "Quoted from the preventive review outcome file."
SCAN_ROLES_REVIEWER = {
    "agent": "Cursor",
    "model": "grok-4.7-xhigh",
    "provider": "xAI",
    "reserve": True,
    "independence_limits": SCAN_ROLES_LIMITS,
    "independence_limits_citation": SCAN_ROLES_CITATION,
}


@pytest.fixture(scope="module")
def tool() -> Any:
    spec = importlib.util.spec_from_file_location(
        "rem0064", ROOT / "scripts/evidence_tools/rem0064.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _scan_roles_inputs() -> tuple[dict[str, Any], dict[str, Any]]:
    implementers = [{"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"}]
    role_reviewer = dict(
        SCAN_ROLES_REVIEWER,
        request_id=SCAN_ROLES_REQUEST,
        result="NO_BLOCKING_FINDINGS",
    )
    record = {
        "implementers": copy.deepcopy(implementers),
        "roles": {
            "implementers": copy.deepcopy(implementers),
            "verifier_excluded_providers": ["xAI"],
            "preventive_reviewer": role_reviewer,
        },
        "preventive_review": {
            "request_id": SCAN_ROLES_REQUEST,
            "result": "NO_BLOCKING_FINDINGS",
            "reviewed_head": SCAN_ROLES_HEAD,
            "reviewer": dict(SCAN_ROLES_REVIEWER),
        },
        "pre_campaign_gate": {"same_fact_as_review": True, "head": SCAN_ROLES_HEAD},
        "note": "English record text.",
    }
    outcome = {
        "request_id": SCAN_ROLES_REQUEST,
        "verdict": "NO_BLOCKING_FINDINGS",
        "head_sha": SCAN_ROLES_HEAD,
        "reviewer": {
            "process": "Cursor",
            "model": "grok-4.7-xhigh",
            "vendor": "xAI",
            "independence_limits": SCAN_ROLES_LIMITS,
        },
    }
    return record, outcome


def _scan_roles_oracle(
    record: dict[str, Any], outcome: dict[str, Any]
) -> tuple[int, list[str]]:
    """Transcribes rem-0064/scan_roles.py without running it.

    The record and the outcome are the data the source would have read from
    its two fixed paths. The source's comparisons and its counter are kept;
    the messages follow the convention of the port's ``same`` helper.
    """
    errors: list[str] = []
    compared = 0

    def same(label: str, left: object, right: object) -> None:
        nonlocal compared
        compared += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    roles = record["roles"]
    implementers = record["implementers"]
    same("roles.implementers", roles["implementers"], implementers)
    providers = {item["provider"] for item in roles["implementers"]}
    excluded = set(roles["verifier_excluded_providers"])
    compared += len(providers) + len(excluded)
    missing = sorted(providers - excluded)
    if missing:
        errors.append(f"excluded providers miss implementers: {missing}")
    allowed = {("Grok Build", "grok-4.7", "xAI")}
    for item in roles["implementers"]:
        compared += 3
        if (
            item.get("agent"),
            item.get("model"),
            item.get("provider"),
        ) not in allowed:
            errors.append(f"implementer identity {item}")
    review = record["preventive_review"]
    role_reviewer = roles["preventive_reviewer"]
    for key in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(
            f"preventive reviewer {key}",
            review["reviewer"].get(key),
            role_reviewer.get(key),
        )
    for key in ("request_id", "result"):
        same(f"preventive review {key}", review.get(key), role_reviewer.get(key))
    reviewer_provider = review["reviewer"].get("provider")
    compared += 1
    if reviewer_provider not in excluded:
        errors.append(f"excluded providers miss preventive reviewer: {reviewer_provider}")
    limits = str(review["reviewer"].get("independence_limits") or "")
    compared += 1
    if not limits.startswith("Revisore di riserva"):
        errors.append("independence_limits is not the outcome citation")
    citation = review["reviewer"].get("independence_limits_citation")
    compared += 1
    if citation != role_reviewer.get("independence_limits_citation"):
        errors.append("independence_limits_citation differs between review and roles")
    compared += 1
    if not str(citation).startswith("Quoted from "):
        errors.append("independence_limits_citation does not name its source")
    outcome_reviewer = outcome["reviewer"]
    mapped = {
        "agent": outcome_reviewer["process"],
        "model": outcome_reviewer["model"],
        "provider": outcome_reviewer["vendor"],
    }
    for key, value in mapped.items():
        same(
            f"preventive reviewer {key} vs outcome",
            review["reviewer"].get(key),
            value,
        )
    same(
        "independence_limits vs outcome",
        review["reviewer"].get("independence_limits"),
        outcome_reviewer.get("independence_limits"),
    )
    compared += 1
    outcome_reserve = str(outcome_reviewer.get("independence_limits", "")).startswith(
        "Revisore di riserva"
    )
    if review["reviewer"].get("reserve") is not outcome_reserve:
        errors.append("preventive reviewer reserve differs from the outcome file")
    for key, outcome_key in (
        ("request_id", "request_id"),
        ("result", "verdict"),
        ("reviewed_head", "head_sha"),
    ):
        same(
            f"preventive review {key} vs outcome",
            review.get(key),
            outcome.get(outcome_key),
        )
    compared += 1
    head_prefix = str(review["request_id"]).split("-pre")[0][-12:]
    if not str(review["reviewed_head"]).startswith(head_prefix):
        errors.append("request id does not cite the reviewed head")
    gate = record.get("pre_campaign_gate") or {}
    compared += 2
    if gate.get("same_fact_as_review") is True and gate.get("head") != review.get(
        "reviewed_head"
    ):
        errors.append("gate head and reviewed head are marked as one fact but differ")
    compared += 1
    if review.get("result") == "NO_BLOCKING_FINDINGS" and outcome.get(
        "verdict"
    ) != "NO_BLOCKING_FINDINGS":
        errors.append("NO_BLOCKING_FINDINGS disagrees with the outcome verdict")
    blob = json.dumps(record, sort_keys=True)
    for banned in ("Il record dell'unità esiste", "come letterale"):
        compared += 1
        if banned in blob:
            errors.append("preventive finding text was copied into the record")
    return compared, errors


def test_scan_roles(tool: Any) -> None:
    record, outcome = _scan_roles_inputs()
    expected = _scan_roles_oracle(record, outcome)
    assert expected == (31, [])
    result = tool.scan_roles(record, outcome)
    assert result == {
        "errors": [],
        "fields_compared": expected[0],
        "status": "PASS",
    }
    assert tool.SCAN_ROLES_ALLOWED_IMPLEMENTER == ("Grok Build", "grok-4.7", "xAI")
    assert tool.SCAN_ROLES_RESERVE_PREFIX == "Revisore di riserva"
    assert tool.SCAN_ROLES_CITATION_PREFIX == "Quoted from "
    assert tool.SCAN_ROLES_BANNED_TEXTS == (
        "Il record dell'unità esiste",
        "come letterale",
    )


def test_scan_roles_reports_a_failed_comparison(tool: Any) -> None:
    record, outcome = _scan_roles_inputs()
    record["roles"]["implementers"][0]["model"] = "grok-4.6"
    expected = _scan_roles_oracle(record, outcome)
    result = tool.scan_roles(record, outcome)
    assert result == {
        "errors": expected[1],
        "fields_compared": expected[0],
        "status": "FAIL",
    }
    assert result["errors"]


def test_scan_roles_rejects_malformed_input(tool: Any) -> None:
    record, outcome = _scan_roles_inputs()
    for bad_record in (None, [], "", 3, {}):
        with pytest.raises(ValueError):
            tool.scan_roles(bad_record, outcome)
    for bad_outcome in (None, [], "", 3, {}):
        with pytest.raises(ValueError):
            tool.scan_roles(record, bad_outcome)
    broken = copy.deepcopy(record)
    broken["roles"] = {}
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["implementers"] = [{"agent": "Grok Build"}]
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    del broken["preventive_review"]
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["preventive_review"]["reviewer"] = {}
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["roles"]["preventive_reviewer"] = {"agent": "Cursor"}
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["preventive_review"]["reviewer"]["reserve"] = "yes"
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["pre_campaign_gate"] = ["x"]
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken = copy.deepcopy(record)
    broken["pre_campaign_gate"] = {"same_fact_as_review": "yes"}
    with pytest.raises(ValueError):
        tool.scan_roles(broken, outcome)
    broken_outcome = copy.deepcopy(outcome)
    del broken_outcome["reviewer"]["process"]
    with pytest.raises(ValueError):
        tool.scan_roles(record, broken_outcome)
    broken_outcome = copy.deepcopy(outcome)
    broken_outcome["reviewer"]["process"] = 3
    with pytest.raises(ValueError):
        tool.scan_roles(record, broken_outcome)
    broken_outcome = copy.deepcopy(outcome)
    broken_outcome["reviewer"]["independence_limits"] = 3
    with pytest.raises(ValueError):
        tool.scan_roles(record, broken_outcome)


def test_scan_roles_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the roles scan of REM-0064, row 296.

    The oracle transcribes rem-0064/scan_roles.py: the same comparisons over
    the two implementer lists, the excluded providers, the preventive review,
    its role entry, the outcome file and the record's own texts. It imports no
    production code and never runs the source.
    """
    record, outcome = _scan_roles_inputs()
    assert _scan_roles_oracle(record, outcome)[1] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = copy.deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("roles", "implementers", 0, "model"), "grok-4.6"),
        (("roles", "implementers", 0, "agent"), "Codex"),
        (("roles", "verifier_excluded_providers"), ["OpenAI"]),
        (("roles", "preventive_reviewer", "request_id"), "OCOR-DEV-REM-0064-zzz-pre"),
        (
            ("roles", "preventive_reviewer", "independence_limits_citation"),
            "Quoted from elsewhere",
        ),
        (("preventive_review", "reviewer", "model"), "claude-opus-5-5"),
        (("preventive_review", "reviewer", "reserve"), False),
        (("preventive_review", "reviewer", "independence_limits"), "Other"),
        (
            ("preventive_review", "reviewer", "independence_limits_citation"),
            "No source",
        ),
        (("preventive_review", "request_id"), "OCOR-DEV-REM-0064-zzz-pre"),
        (("preventive_review", "result"), "GO"),
        (("preventive_review", "reviewed_head"), "f" * 40),
        (("pre_campaign_gate", "head"), "0" * 40),
        (
            ("implementers",),
            [{"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI", "scope": "x"}],
        ),
        (("note",), "come letterale"),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _scan_roles_oracle(changed, outcome)
        result = tool.scan_roles(changed, outcome)
        assert (result["fields_compared"], result["errors"]) == expected, path
        assert result["errors"], path
        assert result["status"] == "FAIL", path

    # The first banned text contains a non-ASCII character, which json.dumps
    # escapes by default: the source itself cannot detect it in the dump. The
    # port reproduces that behaviour, so this case proves agreement, not a hit.
    changed = mutate(("note",), "Il record dell'unità esiste")
    expected = _scan_roles_oracle(changed, outcome)
    result = tool.scan_roles(changed, outcome)
    assert (result["fields_compared"], result["errors"]) == expected
    assert result["errors"] == []

    def probe(changed_outcome: dict[str, Any]) -> None:
        expected = _scan_roles_oracle(record, changed_outcome)
        result = tool.scan_roles(record, changed_outcome)
        assert (result["fields_compared"], result["errors"]) == expected
        assert result["errors"]

    changed_outcome = copy.deepcopy(outcome)
    changed_outcome["reviewer"]["process"] = "Codex"
    probe(changed_outcome)
    changed_outcome = copy.deepcopy(outcome)
    changed_outcome["reviewer"]["independence_limits"] = "Other"
    probe(changed_outcome)
    changed_outcome = copy.deepcopy(outcome)
    changed_outcome["verdict"] = "GO"
    probe(changed_outcome)
    changed_outcome = copy.deepcopy(outcome)
    changed_outcome["head_sha"] = "f" * 40
    probe(changed_outcome)
    changed_outcome = copy.deepcopy(outcome)
    changed_outcome["request_id"] = "OCOR-DEV-REM-0064-zzz-pre"
    probe(changed_outcome)


PATH_INVENTORY_BASE = "41abc9cc28f1cba91b51401bcbb1bee9acdcd93b"
PATH_INVENTORY_HELPERS = {
    "accept_head",
    "read_repository_text",
    "line_text",
    "observed_head",
    "_py_text",
    "_has",
}
PATH_INVENTORY_PROBE = (
    "def accept_head():\n"
    "    read_repository_text()\n"
    "    line_text()\n"
    "\n"
    "def helper():\n"
    "    pass\n"
    "\n"
    "class ProbeNcrClaimIdentityMissionTest:\n"
    "    def observed_head(self):\n"
    "        _has()\n"
    "        _py_text()\n"
)
PATH_INVENTORY_TESTS = (
    "def _load_probe():\n"
    "    pass\n"
    "\n"
    "def helper():\n"
    "    pass\n"
    "\n"
    "class ProbeNcrClaimIdentityMissionTest:\n"
    "    def test_a(self):\n"
    "        pass\n"
    "    def test_b(self):\n"
    "        pass\n"
)
PATH_INVENTORY_DIFF = ["alpha.py", "docs/readme.md", "alpha.py"]
PATH_INVENTORY_UNTRACKED = ["beta.py", "docs/readme.md"]
PATH_INVENTORY_NOTE = "Not in the table: this source only reads configuration."


def _path_inventory_functions(source: str) -> list[str]:
    found: list[str] = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found.append(node.name)
        elif isinstance(node, ast.ClassDef):
            found.extend(
                f"{node.name}.{item.name}"
                for item in node.body
                if isinstance(item, ast.FunctionDef)
            )
    return found


def _path_inventory_facts(
    diff: list[str], untracked: list[str], probe: str, tests: str
) -> dict[str, Any]:
    calls = Counter(
        node.func.id
        for node in ast.walk(ast.parse(probe))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in PATH_INVENTORY_HELPERS
    )
    probe_functions = _path_inventory_functions(probe)
    test_functions = [
        name
        for name in _path_inventory_functions(tests)
        if name.startswith("ProbeNcrClaimIdentityMissionTest.") or name == "_load_probe"
    ]
    return {
        "base": PATH_INVENTORY_BASE,
        "calls": dict(sorted(calls.items())),
        "change_set": sorted(set(diff + untracked)),
        "consumption_points_examined": sum(calls.values()),
        "functions_examined": len(probe_functions) + len(test_functions),
        "probe_functions": probe_functions,
        "test_functions": test_functions,
        "validator_functions_added": 0,
    }


def _path_inventory_record(
    facts: dict[str, Any], table_files: list[str], notes: dict[str, str]
) -> dict[str, Any]:
    rows = Counter(table_files)
    return {
        "self_check": {"table": [{"file": name} for name in table_files]},
        "path_inventory": {
            "base": facts["base"],
            "calls": copy.deepcopy(facts["calls"]),
            "consumption_points_examined": facts["consumption_points_examined"],
            "file_notes": dict(notes),
            "functions_examined": facts["functions_examined"],
            "probe_functions": list(facts["probe_functions"]),
            "rows_by_file": dict(sorted(rows.items())),
            "test_functions": list(facts["test_functions"]),
        },
    }


def _path_inventory_inputs() -> tuple[
    dict[str, Any], list[str], list[str], str, str
]:
    facts = _path_inventory_facts(
        PATH_INVENTORY_DIFF,
        PATH_INVENTORY_UNTRACKED,
        PATH_INVENTORY_PROBE,
        PATH_INVENTORY_TESTS,
    )
    record = _path_inventory_record(
        facts, ["alpha.py"], {"beta.py": PATH_INVENTORY_NOTE}
    )
    return (
        record,
        list(PATH_INVENTORY_DIFF),
        list(PATH_INVENTORY_UNTRACKED),
        PATH_INVENTORY_PROBE,
        PATH_INVENTORY_TESTS,
    )


def _path_inventory_oracle(
    record: dict[str, Any],
    diff: list[str],
    untracked: list[str],
    probe: str,
    tests: str,
) -> dict[str, Any]:
    """Transcribes rem-0064/path_inventory.py without running it.

    The record, the two path lists and the two sources are the data the
    source would have read from its fixed paths and from Git.
    """
    facts = _path_inventory_facts(diff, untracked, probe, tests)
    table = record["self_check"]["table"]
    inventory = record["path_inventory"]
    errors: list[str] = []
    rows = Counter(row["file"] for row in table)
    if inventory.get("base") != facts["base"]:
        errors.append("base differs")
    if inventory.get("functions_examined") != facts["functions_examined"]:
        errors.append(
            f"functions_examined record {inventory.get('functions_examined')} "
            f"computed {facts['functions_examined']}"
        )
    if inventory.get("consumption_points_examined") != facts[
        "consumption_points_examined"
    ]:
        errors.append(
            "consumption_points_examined "
            f"record {inventory.get('consumption_points_examined')} "
            f"computed {facts['consumption_points_examined']}"
        )
    if inventory.get("calls") != facts["calls"]:
        errors.append(f"calls differ: {facts['calls']}")
    if inventory.get("probe_functions") != facts["probe_functions"]:
        errors.append("probe_functions differ")
    if inventory.get("test_functions") != facts["test_functions"]:
        errors.append("test_functions differ")
    declared_rows = inventory.get("rows_by_file")
    if declared_rows != dict(sorted(rows.items())):
        errors.append(f"rows_by_file computed {dict(sorted(rows.items()))}")
    notes = inventory.get("file_notes") or {}
    for path in facts["change_set"]:
        if not path.endswith(".py"):
            continue
        if rows[path] > 0:
            continue
        note = notes.get(path)
        if not isinstance(note, str) or len(note) < 40 or "." not in note:
            errors.append(f"source file without a row or a sentence: {path}")
    return {
        "calls": facts["calls"],
        "change_set_files": len(facts["change_set"]),
        "consumption_points_examined": facts["consumption_points_examined"],
        "errors": errors,
        "functions_examined": facts["functions_examined"],
        "rows_by_file": dict(sorted(rows.items())),
        "status": "PASS" if not errors else "FAIL",
    }


def test_path_inventory(tool: Any) -> None:
    record, diff, untracked, probe, tests = _path_inventory_inputs()
    expected = _path_inventory_oracle(record, diff, untracked, probe, tests)
    assert expected["errors"] == []
    result = tool.path_inventory(record, diff, untracked, probe, tests)
    assert result == expected
    assert result["change_set_files"] == 3
    assert result["consumption_points_examined"] == 4
    assert result["functions_examined"] == 6
    assert result["rows_by_file"] == {"alpha.py": 1}
    assert result["status"] == "PASS"
    assert tool.change_set(diff, untracked) == [
        "alpha.py",
        "beta.py",
        "docs/readme.md",
    ]
    assert tool.PATH_INVENTORY_BASE == PATH_INVENTORY_BASE
    assert tool.PATH_INVENTORY_HELPERS == frozenset(PATH_INVENTORY_HELPERS)


def test_path_inventory_reports_failures(tool: Any) -> None:
    record, diff, untracked, probe, tests = _path_inventory_inputs()
    mutations: list[tuple[str, Any]] = [
        ("base", "0" * 40),
        ("calls", {"accept_head": 99}),
        ("functions_examined", 7),
        ("consumption_points_examined", 5),
        ("probe_functions", []),
        ("test_functions", []),
        ("rows_by_file", {}),
        ("file_notes", {"beta.py": "too short"}),
        ("file_notes", {"beta.py": "x" * 60}),
        ("file_notes", {}),
    ]
    for key, value in mutations:
        changed = copy.deepcopy(record)
        changed["path_inventory"][key] = value
        expected = _path_inventory_oracle(changed, diff, untracked, probe, tests)
        result = tool.path_inventory(changed, diff, untracked, probe, tests)
        assert result == expected, key
        assert result["errors"], key
        assert result["status"] == "FAIL", key


def test_path_inventory_rejects_malformed_input(tool: Any) -> None:
    record, diff, untracked, probe, tests = _path_inventory_inputs()
    for bad in (None, [], "", 3, {}):
        with pytest.raises(ValueError):
            tool.path_inventory(bad, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    del broken["self_check"]
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    broken["self_check"]["table"] = {}
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    broken["self_check"]["table"] = [None]
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    broken["self_check"]["table"] = [{"file": 3}]
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    broken["path_inventory"] = []
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    broken = copy.deepcopy(record)
    broken["path_inventory"]["file_notes"] = ["x"]
    with pytest.raises(ValueError):
        tool.path_inventory(broken, diff, untracked, probe, tests)
    for bad_diff in (None, "alpha.py", [1], [""]):
        with pytest.raises(ValueError):
            tool.path_inventory(record, bad_diff, untracked, probe, tests)
    for bad_untracked in (None, "beta.py", [1], [""]):
        with pytest.raises(ValueError):
            tool.path_inventory(record, diff, bad_untracked, probe, tests)
    for bad_source in (None, 3, ["def f(): pass"], "def ("):
        with pytest.raises(ValueError):
            tool.path_inventory(record, diff, untracked, bad_source, tests)
        with pytest.raises(ValueError):
            tool.path_inventory(record, diff, untracked, probe, bad_source)


def test_path_inventory_matches_the_source_expressions(tool: Any) -> None:
    paths = ["alpha.py", "beta.py", "notes.md"]
    states = ("absent", "diff", "untracked", "both")
    mutations: list[tuple[str, Any]] = [
        ("correct", None),
        ("base", "0" * 40),
        ("calls", {"accept_head": 99}),
        ("functions", 99),
        ("consumption", 99),
        ("probe functions", []),
        ("test functions", []),
        ("rows", {"alpha.py": 9}),
        ("short note", "too short"),
        ("note without a dot", "x" * 60),
        ("no note", None),
    ]
    cases = 0
    skipped_note_cases = 0
    for combination in itertools.product(states, repeat=len(paths)):
        diff = [
            path
            for path, state in zip(paths, combination)
            if state in ("diff", "both")
        ]
        untracked = [
            path
            for path, state in zip(paths, combination)
            if state in ("untracked", "both")
        ]
        facts = _path_inventory_facts(
            diff, untracked, PATH_INVENTORY_PROBE, PATH_INVENTORY_TESTS
        )
        table_files = [path for path in facts["change_set"] if path.endswith(".py")][
            :1
        ]
        notes = {
            path: PATH_INVENTORY_NOTE
            for path in facts["change_set"]
            if path.endswith(".py") and path not in table_files
        }
        note_target = next(
            (
                path
                for path in facts["change_set"]
                if path.endswith(".py") and path not in table_files
            ),
            None,
        )
        for label, value in mutations:
            if label in ("short note", "note without a dot", "no note"):
                if note_target is None:
                    skipped_note_cases += 1
                    continue
                value = (
                    {} if label == "no note" else {note_target: value}
                )
            record = _path_inventory_record(facts, table_files, notes)
            if label == "base":
                record["path_inventory"]["base"] = value
            elif label == "calls":
                record["path_inventory"]["calls"] = value
            elif label == "functions":
                record["path_inventory"]["functions_examined"] = value
            elif label == "consumption":
                record["path_inventory"]["consumption_points_examined"] = value
            elif label == "probe functions":
                record["path_inventory"]["probe_functions"] = value
            elif label == "test functions":
                record["path_inventory"]["test_functions"] = value
            elif label == "rows":
                record["path_inventory"]["rows_by_file"] = value
            elif label != "correct":
                record["path_inventory"]["file_notes"] = value
            expected = _path_inventory_oracle(
                record,
                diff,
                untracked,
                PATH_INVENTORY_PROBE,
                PATH_INVENTORY_TESTS,
            )
            result = tool.path_inventory(
                record,
                diff,
                untracked,
                PATH_INVENTORY_PROBE,
                PATH_INVENTORY_TESTS,
            )
            assert result == expected, (combination, label)
            if label == "correct":
                assert result["errors"] == [], combination
            else:
                assert result["errors"], (combination, label)
            cases += 1
    assert cases + skipped_note_cases == 64 * len(mutations)
    assert skipped_note_cases == 84


SELF_CHECK_KEYS = {
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
}
SELF_CHECK_REREAD_KEYS = (
    "strict_decoding",
    "types_before_conversions",
    "finite_numbers",
)
SELF_CHECK_ROW_KEYS = (
    "file",
    "function",
    "paths",
    "tests",
    "checks",
    "rereads_stored_data",
)
SELF_CHECK_TEST = "reports/tests/test_demo.py::test_one"
SELF_CHECK_VALUES = {
    "valid": "PASS: all digests recomputed",
    "empty": "",
    "unknown": "MAYBE: unknown kind",
    "na short": "N/A: breve",
    "na no dot": "N/A: " + "x" * 50,
    "na valid": "N/A: " + "x" * 40 + ".",
    "fixed no class": "FIXED: closed",
    "fixed class": "FIXED: closed (decoding)",
}


def _self_check_row(
    values: tuple[str, str] = ("valid", "valid"),
    tests_state: str = "valid",
    rereads: bool = False,
) -> dict[str, Any]:
    keys = sorted(SELF_CHECK_KEYS)
    checks = {key: SELF_CHECK_VALUES["valid"] for key in keys}
    checks[keys[0]] = SELF_CHECK_VALUES[values[0]]
    checks[keys[1]] = SELF_CHECK_VALUES[values[1]]
    tests: dict[str, Any] = {
        "valid": [SELF_CHECK_TEST],
        "empty": [],
        "no separator": ["not-a-node-id"],
        "non string": [3],
    }
    return {
        "file": "scripts/demo.py",
        "function": "demo",
        "paths": "scripts/demo.py",
        "tests": tests[tests_state],
        "checks": checks,
        "rereads_stored_data": rereads,
    }


def _self_check_oracle(record: Any, collect_exit: int) -> dict[str, Any]:
    table = record["self_check"]["table"]
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    for index, row in enumerate(table):
        for key in SELF_CHECK_ROW_KEYS:
            if key not in row or row[key] in ("", None, [], {}):
                errors.append(f"row {index} missing {key}")
        tests = row.get("tests") or []
        if not isinstance(tests, list) or not tests:
            errors.append(f"row {index} has no tests")
        if isinstance(tests, list):
            for test in tests:
                if not isinstance(test, str) or "::" not in test:
                    errors.append(
                        f"row {index} test is not path::function: {test!r}"
                    )
                else:
                    cited.append(test)
        checks = row.get("checks") or {}
        if not isinstance(checks, dict):
            errors.append(f"row {index} checks is not an object")
            continue
        if set(checks) != SELF_CHECK_KEYS:
            errors.append(f"row {index} check keys {sorted(checks)}")
        for name, value in checks.items():
            cells += 1
            if not isinstance(value, str) or not value:
                errors.append(f"row {index} {name} empty")
                continue
            kind = value.split(":", 1)[0].split(" ", 1)[0]
            if kind not in counts:
                errors.append(f"row {index} {name} kind {kind!r}")
                continue
            counts[kind] += 1
            if kind == "N/A" and (len(value) < 40 or "." not in value):
                errors.append(f"row {index} {name} N/A without a sentence")
            if kind == "FIXED" and "(" not in value:
                errors.append(f"row {index} {name} FIXED does not name a class")
            if (
                row.get("rereads_stored_data")
                and name in SELF_CHECK_REREAD_KEYS
                and kind == "N/A"
            ):
                errors.append(f"row {index} {name} is N/A on a reread path")
    unique = sorted(set(cited))
    return {
        "cells": cells,
        "cited_tests": len(unique),
        "collect_exit": collect_exit,
        "counts": counts,
        "errors": errors,
        "rows": len(table),
        "status": "PASS" if not errors else "FAIL",
    }


def test_scan_self_check(tool: Any) -> None:
    record = {"self_check": {"table": [_self_check_row()]}}
    expected = _self_check_oracle(record, 0)
    assert expected["errors"] == []
    result = tool.scan_self_check(record, 0)
    assert result == expected
    assert result["cells"] == 6
    assert result["counts"] == {"PASS": 6, "FIXED": 0, "N/A": 0}
    assert result["cited_tests"] == 1
    assert result["rows"] == 1
    assert result["collect_exit"] == 0
    assert result["status"] == "PASS"
    assert tool.SELF_CHECK_CHECK_KEYS == frozenset(SELF_CHECK_KEYS)
    assert tool.SELF_CHECK_REREAD_KEYS == SELF_CHECK_REREAD_KEYS


def test_scan_self_check_reports_failures(tool: Any) -> None:
    mutations: list[tuple[str, Any]] = [
        ("missing", "file"),
        ("missing", "function"),
        ("missing", "paths"),
        ("missing", "tests"),
        ("missing", "checks"),
        ("missing", "rereads_stored_data"),
        ("empty", "function"),
        ("tests", "empty"),
        ("tests", "no separator"),
        ("tests", "non string"),
        ("checks", "missing key"),
        ("checks", "extra key"),
        ("value", ""),
        ("value", "MAYBE: unknown kind"),
        ("value", "N/A: breve"),
        ("value", "N/A: " + "x" * 50),
        ("value", "FIXED: closed"),
        ("rereads", True),
    ]
    for kind, value in mutations:
        row = _self_check_row()
        if kind == "missing":
            del row[value]
        elif kind == "empty":
            row[value] = ""
        elif kind == "tests":
            row["tests"] = {
                "empty": [],
                "no separator": ["not-a-node-id"],
                "non string": [3],
            }[value]
        elif kind == "checks":
            checks = row["checks"]
            if value == "missing key":
                del checks[sorted(checks)[0]]
            else:
                checks["extra_key"] = "PASS: extra"
        elif kind == "value":
            checks = row["checks"]
            checks[sorted(checks)[0]] = value
        elif kind == "rereads":
            row["rereads_stored_data"] = value
            checks = row["checks"]
            checks["strict_decoding"] = "N/A: " + "x" * 40 + "."
        record = {"self_check": {"table": [row]}}
        expected = _self_check_oracle(record, 1)
        result = tool.scan_self_check(record, 1)
        assert result == expected, (kind, value)
        assert result["errors"], (kind, value)
        assert result["status"] == "FAIL", (kind, value)


def test_scan_self_check_rejects_malformed_input(tool: Any) -> None:
    record = {"self_check": {"table": [_self_check_row()]}}
    for bad in (None, [], "", 3, {}):
        with pytest.raises(ValueError):
            tool.scan_self_check(bad, 0)
    broken = copy.deepcopy(record)
    del broken["self_check"]
    with pytest.raises(ValueError):
        tool.scan_self_check(broken, 0)
    broken = copy.deepcopy(record)
    broken["self_check"] = []
    with pytest.raises(ValueError):
        tool.scan_self_check(broken, 0)
    broken = copy.deepcopy(record)
    broken["self_check"]["table"] = {}
    with pytest.raises(ValueError):
        tool.scan_self_check(broken, 0)
    broken = copy.deepcopy(record)
    broken["self_check"]["table"] = [None]
    with pytest.raises(ValueError):
        tool.scan_self_check(broken, 0)
    for bad_exit in (None, "0", True, 0.0):
        with pytest.raises(ValueError):
            tool.scan_self_check(record, bad_exit)


def test_scan_self_check_matches_the_source_expressions(tool: Any) -> None:
    value_states = (
        "valid",
        "empty",
        "unknown",
        "na short",
        "na no dot",
        "na valid",
        "fixed no class",
        "fixed class",
    )
    test_states = ("valid", "empty", "no separator", "non string")
    cases = 0
    for values in itertools.product(value_states, repeat=2):
        for tests_state in test_states:
            for rereads in (False, True):
                for rows in (1, 2):
                    table = [_self_check_row(values, tests_state, rereads)]
                    if rows == 2:
                        table.append(_self_check_row())
                    record = {"self_check": {"table": table}}
                    expected = _self_check_oracle(record, 2)
                    result = tool.scan_self_check(record, 2)
                    assert result == expected, (values, tests_state, rereads, rows)
                    cases += 1
    assert cases == 8 * 8 * 4 * 2 * 2
