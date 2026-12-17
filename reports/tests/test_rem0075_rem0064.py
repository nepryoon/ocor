"""Differential checks of the REM-0064 roles scan. No campaign credit."""

from __future__ import annotations

import copy
import importlib.util
import json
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
