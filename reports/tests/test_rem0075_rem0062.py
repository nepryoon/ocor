"""Differential checks of the REM-0062 allowlist precheck. No campaign credit."""

from __future__ import annotations

import importlib.util
import itertools
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]

EVIDENCE_A = "reports/evidence/G5/OCOR-DEV-0001.json"
EVIDENCE_B = "reports/assurance/OCOR-DEV-REM-0001-RCCAD/record.json"
OTHER = "scripts/validate_ocor_development_plan.py"
LOOKALIKE = "reports/evidenceX/G5/OCOR-DEV-0001.json"
PREFIX_ONLY = "reports/evidence"


@pytest.fixture(scope="module")
def tool() -> Any:
    spec = importlib.util.spec_from_file_location(
        "rem0062", ROOT / "scripts/evidence_tools/rem0062.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _precheck_oracle(
    diff_paths: list[str],
    untracked_paths: list[str],
    text: str,
    mutation: str | None = None,
) -> dict[str, Any]:
    """Transcribes rem-0062/allowlist_precheck.py without running it.

    The two path lists and the allowlist text are the data the source would
    have obtained from Git and from the working tree. ``mutation`` changes one
    expression at a time, to show that the comparison detects it.
    """
    paths = diff_paths + untracked_paths
    if mutation == "no-dedupe":
        paths = sorted(paths)
    else:
        paths = sorted(set(paths))
    if mutation == "evidence-only":
        evidence = [path for path in paths if path.startswith("reports/evidence/")]
    elif mutation == "no-slash":
        evidence = [
            path
            for path in paths
            if path.startswith("reports/evidence")
            or path.startswith("reports/assurance")
        ]
    else:
        evidence = [
            path
            for path in paths
            if path.startswith("reports/evidence/")
            or path.startswith("reports/assurance/")
        ]
    if mutation == "bare":
        missing = [path for path in evidence if path not in text]
    elif mutation == "inverted":
        missing = [path for path in evidence if f'"{path}"' in text]
    elif mutation == "never-missing":
        missing = []
    else:
        missing = [path for path in evidence if f'"{path}"' not in text]
    status = "PASS" if not missing else "FAIL"
    if mutation == "always-pass":
        status = "PASS"
    return {
        "checked": len(evidence),
        "evidence_paths": evidence,
        "missing_from_allowlist": missing,
        "status": status,
    }


def _cases() -> list[tuple[list[str], list[str], str]]:
    """Generates the matrix: path state x quoting of the two evidence paths."""
    paths = [EVIDENCE_A, EVIDENCE_B, OTHER, LOOKALIKE, PREFIX_ONLY]
    states = ("absent", "diff", "untracked", "both")
    quotes = ("quoted", "bare", "absent")
    cases = []
    for state in itertools.product(states, repeat=len(paths)):
        for quote_a, quote_b in itertools.product(quotes, repeat=2):
            diff: list[str] = []
            untracked: list[str] = []
            for path, value in zip(paths, state):
                if value in ("diff", "both"):
                    diff.append(path)
                if value in ("untracked", "both"):
                    untracked.append(path)
            if diff:
                diff.append(diff[0])
            lines = []
            for path, quote in ((EVIDENCE_A, quote_a), (EVIDENCE_B, quote_b)):
                if quote == "quoted":
                    lines.append(f'    "{path}",')
                elif quote == "bare":
                    lines.append(f"    {path},")
            text = "extension_paths = [\n" + "\n".join(lines) + "\n]\n"
            cases.append((diff, untracked, text))
    return cases


def test_allowlist_precheck(tool: Any) -> None:
    diff = [EVIDENCE_A, OTHER, EVIDENCE_A]
    untracked = [EVIDENCE_B]
    text = f'extension_paths = ["{EVIDENCE_A}", "{EVIDENCE_B}"]\n'
    expected = _precheck_oracle(diff, untracked, text)
    assert expected == {
        "checked": 2,
        "evidence_paths": [EVIDENCE_B, EVIDENCE_A],
        "missing_from_allowlist": [],
        "status": "PASS",
    }
    assert tool.allowlist_precheck(diff, untracked, text) == expected
    assert tool.ALLOWLIST_EVIDENCE_PREFIXES == (
        "reports/evidence/",
        "reports/assurance/",
    )
    result = tool.allowlist_precheck([EVIDENCE_A], [], "")
    assert result["missing_from_allowlist"] == [EVIDENCE_A]
    assert result["status"] == "FAIL"


def test_allowlist_precheck_rejects_malformed_input(tool: Any) -> None:
    text = f'"{EVIDENCE_A}"\n'
    for bad_diff in (None, "", {}, ("a",), [1], [None], [b"x"], [""]):
        with pytest.raises(ValueError):
            tool.allowlist_precheck(bad_diff, [], text)
    for bad_untracked in (None, "x", 3, (1,), [1], [None], [b"x"], [""]):
        with pytest.raises(ValueError):
            tool.allowlist_precheck([], bad_untracked, text)
    for bad_text in (None, b"x", 3, [text], {}):
        with pytest.raises(ValueError):
            tool.allowlist_precheck([], [], bad_text)


def test_allowlist_precheck_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the allowlist precheck of REM-0062, row 281.

    The oracle transcribes rem-0062/allowlist_precheck.py: the union of the
    two path lists, the sort, the evidence prefix filter and the literal
    search in the allowlist text. It imports no production code and never runs
    the source.
    """
    cases = _cases()
    statuses = set()
    for diff, untracked, text in cases:
        expected = _precheck_oracle(diff, untracked, text)
        assert tool.allowlist_precheck(diff, untracked, text) == expected
        statuses.add(expected["status"])
    assert statuses == {"PASS", "FAIL"}

    mutations = (
        "no-dedupe",
        "evidence-only",
        "no-slash",
        "bare",
        "inverted",
        "never-missing",
        "always-pass",
    )
    for mutation in mutations:
        assert any(
            tool.allowlist_precheck(diff, untracked, text)
            != _precheck_oracle(diff, untracked, text, mutation)
            for diff, untracked, text in cases
        ), mutation


AREA_PATHS = ("a.py", "dir/b.py", "dir/sub/c.py", "other/x/y.py")


def _inventory_oracle(
    diff_paths: list[str],
    untracked_paths: list[str],
    mutation: str | None = None,
) -> dict[str, Any]:
    """Transcribes rem-0062/path_inventory.py without running it.

    The two path lists are the data the source would have obtained from Git.
    ``mutation`` changes one expression at a time, to show that the
    comparison detects it.
    """
    if mutation == "no-dedupe":
        paths = sorted(diff_paths + untracked_paths)
    else:
        paths = sorted(set(diff_paths + untracked_paths))
    counts: Counter[str] = Counter()
    for path in paths:
        if mutation == "first-segment":
            key = path.split("/")[0] if "/" in path else path
        elif mutation == "full-path":
            key = path
        else:
            key = "/".join(path.split("/")[:2]) if "/" in path else path
        counts[key] += 1
    if mutation == "discard-counts":
        counts = Counter()
    return {
        "counts_by_area": dict(sorted(counts.items())),
        "paths": len(diff_paths) if mutation == "diff-only" else len(paths),
        "status": "FAIL" if mutation == "always-fail" else "PASS",
    }


def _inventory_cases() -> list[tuple[list[str], list[str]]]:
    """Generates the matrix: path state for each of the four area samples."""
    states = ("absent", "diff", "untracked", "both")
    cases = []
    for state in itertools.product(states, repeat=len(AREA_PATHS)):
        diff: list[str] = []
        untracked: list[str] = []
        for path, value in zip(AREA_PATHS, state):
            if value in ("diff", "both"):
                diff.append(path)
            if value in ("untracked", "both"):
                untracked.append(path)
        if diff:
            diff.append(diff[0])
        cases.append((diff, untracked))
    return cases


def test_path_inventory(tool: Any) -> None:
    diff = ["dir/b.py", "a.py", "dir/b.py"]
    untracked = ["other/x/y.py", "dir/sub/c.py"]
    expected = _inventory_oracle(diff, untracked)
    assert expected == {
        "counts_by_area": {"a.py": 1, "dir/b.py": 1, "dir/sub": 1, "other/x": 1},
        "paths": 4,
        "status": "PASS",
    }
    assert tool.path_inventory(diff, untracked) == expected
    assert tool.path_inventory(["top.py"], []) == {
        "counts_by_area": {"top.py": 1},
        "paths": 1,
        "status": "PASS",
    }


def test_path_inventory_rejects_malformed_input(tool: Any) -> None:
    for bad_diff in (None, "", {}, ("a",), [1], [None], [b"x"], [""]):
        with pytest.raises(ValueError):
            tool.path_inventory(bad_diff, [])
    for bad_untracked in (None, "x", 3, (1,), [1], [None], [b"x"], [""]):
        with pytest.raises(ValueError):
            tool.path_inventory([], bad_untracked)


def test_path_inventory_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the path inventory of REM-0062, row 282.

    The oracle transcribes rem-0062/path_inventory.py: the union of the two
    path lists, the sort, the counter keyed by the first two path segments,
    the sorted payload and the constant status. It imports no production code
    and never runs the source.
    """
    cases = _inventory_cases()
    for diff, untracked in cases:
        assert tool.path_inventory(diff, untracked) == _inventory_oracle(
            diff, untracked
        )

    mutations = (
        "no-dedupe",
        "first-segment",
        "full-path",
        "discard-counts",
        "diff-only",
        "always-fail",
    )
    for mutation in mutations:
        assert any(
            tool.path_inventory(diff, untracked)
            != _inventory_oracle(diff, untracked, mutation)
            for diff, untracked in cases
        ), mutation


SIX_CHECKS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)
REVIEWED_HEAD = "abcdef1234567890abcdef1234567890abcdef12"
REQUEST_ID = "OCOR-DEV-REM-0099-abcdef123456-pre"
LIMITS = "Revisore di riserva: reserve reviewer of the same vendor (xAI)."


def _base_scan_record() -> dict[str, Any]:
    """A record that satisfies every comparison of rem-0062/scan_self_check.py."""
    reviewer = {
        "agent": "Cursor",
        "model": "grok-4.7-xhigh",
        "provider": "xAI",
        "reserve": True,
        "independence_limits": LIMITS,
    }
    checks = {
        "boundary_digests": "PASS: digests recomputed at the boundary.",
        "complete_normative_records": "PASS: records built with the kernel codec.",
        "finite_numbers": "PASS: every number is finite.",
        "processes_and_resources": (
            "FIXED (TimeoutExpired): typed outcome on every exit path."
        ),
        "strict_decoding": "PASS: strict UTF-8 decoding.",
        "types_before_conversions": "PASS: types checked before conversion.",
    }
    reread_checks = dict(checks)
    plain_checks = dict(checks)
    plain_checks["strict_decoding"] = "N/A because this row reads no stored data at all."
    record: dict[str, Any] = {
        "input_robustness_self_check": {
            "table": [
                {
                    "file": "a.py",
                    "function": "f",
                    "paths": ["p"],
                    "tests": ["reports/tests/test_a.py::test_one"],
                    "checks": reread_checks,
                    "rereads_stored_data": True,
                },
                {
                    "file": "b.py",
                    "function": "g",
                    "paths": ["q"],
                    "tests": ["reports/tests/test_b.py::test_two"],
                    "checks": plain_checks,
                    "rereads_stored_data": False,
                },
            ]
        },
        "roles": {
            "implementers": [
                {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"},
                {
                    "agent": "Codex",
                    "model": "NOT_EXPOSED_BY_RUNTIME",
                    "provider": "OpenAI",
                },
            ],
            "verifier_excluded_providers": ["xAI", "OpenAI"],
            "preventive_reviewer": dict(
                reviewer,
                request_id=REQUEST_ID,
                result="NO_BLOCKING_FINDINGS",
            ),
        },
        "implementer": {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"},
        "pre_campaign_gate": {"same_fact_as_review": True, "head": REVIEWED_HEAD},
        "preventive_review_1": {
            "request_id": REQUEST_ID,
            "result": "NO_BLOCKING_FINDINGS",
            "reviewed_head": REVIEWED_HEAD,
            "reviewer": dict(reviewer),
            "findings_by_severity": {"blocking": 0},
        },
    }
    return record


def _base_outcome() -> dict[str, Any]:
    return {
        "request_id": REQUEST_ID,
        "verdict": "NO_BLOCKING_FINDINGS",
        "head_sha": REVIEWED_HEAD,
        "reviewer": {
            "process": "Cursor",
            "model": "grok-4.7-xhigh",
            "vendor": "xAI",
            "independence_limits": LIMITS,
        },
    }


def _scan_inputs(name: str) -> tuple[Any, int, str, Any]:
    """One perturbation of the base inputs for each name."""
    record = _base_scan_record()
    outcome: Any = _base_outcome()
    exit_code = 0
    output = ""
    table = record["input_robustness_self_check"]["table"]
    roles = record["roles"]
    review = record["preventive_review_1"]
    if name == "base":
        pass
    elif name == "short-n-a":
        table[1]["checks"]["strict_decoding"] = "N/A short."
    elif name == "fixed-without-class":
        table[0]["checks"]["processes_and_resources"] = "FIXED: no class named."
    elif name == "n-a-on-reread":
        table[0]["checks"]["strict_decoding"] = (
            "N/A because the reread path is not exercised here."
        )
    elif name == "implementer-provider-not-excluded":
        roles["verifier_excluded_providers"] = ["OpenAI"]
    elif name == "reserve-differs-from-outcome":
        review["reviewer"]["reserve"] = False
    elif name == "gate-head-differs":
        record["pre_campaign_gate"]["head"] = "0" * 40
    elif name == "blocking-count-differs":
        review["findings_by_severity"]["blocking"] = 1
    elif name == "unknown-kind":
        table[0]["checks"]["finite_numbers"] = "MAYBE: not a kind."
    elif name == "test-without-separator":
        table[0]["tests"] = ["not-a-test"]
    elif name == "duplicate-test":
        table[0]["tests"] = [
            "reports/tests/test_a.py::test_one",
            "reports/tests/test_a.py::test_one",
        ]
    elif name == "identity-reserve-differs":
        roles["preventive_reviewer"]["reserve"] = False
    elif name == "gate-flag-false":
        record["pre_campaign_gate"]["same_fact_as_review"] = False
        record["pre_campaign_gate"]["head"] = "0" * 40
    elif name == "collect-fails":
        exit_code = 1
        output = "collection error: " + "x" * 600
    elif name == "summary-result-differs":
        roles["preventive_reviewer"]["result"] = "BLOCKING_FINDINGS"
    else:
        raise AssertionError(name)
    return record, exit_code, output, outcome


def _scan_oracle(
    record: dict[str, Any],
    collect_exit: int,
    collect_output: str,
    outcome: dict[str, Any],
    mutation: str | None = None,
) -> dict[str, Any]:
    """Transcribes rem-0062/scan_self_check.py without importing or running it.

    ``mutation`` changes one expression at a time, to show that the
    comparison detects it.
    """
    table = record["input_robustness_self_check"]["table"]
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    reread_keys = ("strict_decoding", "types_before_conversions", "finite_numbers")
    for index, row in enumerate(table):
        for key in (
            "file",
            "function",
            "paths",
            "tests",
            "checks",
            "rereads_stored_data",
        ):
            if key not in row or row[key] in ("", None, [], {}):
                errors.append(f"row {index} missing {key}")
        tests = row.get("tests") or []
        if not isinstance(tests, list) or not tests:
            errors.append(f"row {index} has no tests")
        for test in tests:
            if not isinstance(test, str) or (
                "::" not in test and mutation != "no-test-colon"
            ):
                errors.append(f"row {index} test is not path::function: {test!r}")
            else:
                cited.append(test)
        checks = row.get("checks") or {}
        if set(checks) != set(SIX_CHECKS):
            errors.append(f"row {index} check keys {sorted(checks)}")
        for name, value in checks.items():
            cells += 1
            if not isinstance(value, str) or not value:
                errors.append(f"row {index} {name} empty")
                continue
            kind = value.split(":", 1)[0].split(" ", 1)[0]
            if kind not in ("PASS", "FIXED", "N/A"):
                if mutation == "kind-as-pass":
                    kind = "PASS"
                else:
                    errors.append(f"row {index} {name} kind {kind!r}")
                    continue
            counts[kind] += 1
            if (
                kind == "N/A"
                and mutation != "no-n-a-length"
                and (len(value) < 40 or "." not in value)
            ):
                errors.append(f"row {index} {name} N/A without a sentence")
            if kind == "FIXED" and mutation != "fixed-any" and "(" not in value:
                errors.append(f"row {index} {name} FIXED does not name a class")
            if (
                row.get("rereads_stored_data")
                and name in reread_keys
                and kind == "N/A"
                and mutation != "no-reread"
            ):
                errors.append(f"row {index} {name} is N/A on a reread path")
    unique = sorted(set(cited))
    if mutation == "no-dedupe-tests":
        unique = sorted(cited)
    roles = record["roles"]
    compared = 0
    providers = {item["provider"] for item in roles["implementers"]}
    excluded = set(roles["verifier_excluded_providers"])
    compared += len(providers) + len(excluded)
    missing = sorted(providers - excluded)
    if missing and mutation != "no-excluded":
        errors.append(f"excluded providers miss implementers: {missing}")
    allowed_implementers = {
        ("Grok Build", "grok-4.7", "xAI"),
        ("Codex", "NOT_EXPOSED_BY_RUNTIME", "OpenAI"),
    }
    for item in roles["implementers"]:
        compared += 3
        if (item.get("agent"), item.get("model"), item.get("provider")) not in (
            allowed_implementers
        ):
            errors.append(f"implementer identity {item}")
    impl = record["implementer"]
    compared += 3
    if (impl["agent"], impl["model"], impl["provider"]) != (
        "Grok Build",
        "grok-4.7",
        "xAI",
    ):
        errors.append("top-level implementer differs from roles")
    role_reviewer = roles.get("preventive_reviewer")
    review = None
    if role_reviewer is not None:
        wanted = role_reviewer.get("request_id")
        for key, value in record.items():
            if (
                key.startswith("preventive_review")
                and isinstance(value, dict)
                and value.get("request_id") == wanted
            ):
                review = value
                break
    if review is None or role_reviewer is None:
        errors.append("preventive review identity is missing from the record")
    else:
        identity_keys = ("agent", "model", "provider", "reserve")
        if mutation == "identity-no-reserve":
            identity_keys = ("agent", "model", "provider")
        for key in identity_keys:
            compared += 1
            if review["reviewer"].get(key) != role_reviewer.get(key):
                errors.append(
                    f"preventive reviewer {key} differs between review and roles"
                )
        for key in ("request_id", "result"):
            compared += 1
            if review.get(key) != role_reviewer.get(key):
                errors.append(f"preventive review {key} differs between review and roles")
        reviewer_provider = review["reviewer"].get("provider")
        compared += 1
        if reviewer_provider not in excluded:
            errors.append(f"excluded providers miss preventive reviewer: {reviewer_provider}")
        limits = str(review["reviewer"].get("independence_limits") or "")
        role_limits = str(role_reviewer.get("independence_limits") or "")
        compared += 2
        if "xAI" not in limits or "reserve" not in limits.lower():
            errors.append(
                "preventive reviewer independence_limits does not state the xAI reserve limit"
            )
        if limits != role_limits:
            errors.append("independence_limits differs between review and roles")
        outcome_reviewer = outcome["reviewer"]
        mapped = {
            "agent": outcome_reviewer["process"],
            "model": outcome_reviewer["model"],
            "provider": outcome_reviewer["vendor"],
        }
        for key, value in mapped.items():
            compared += 1
            if review["reviewer"].get(key) != value:
                errors.append(f"preventive reviewer {key} differs from the outcome file")
        compared += 1
        outcome_reserve = str(
            outcome_reviewer.get("independence_limits", "")
        ).startswith("Revisore di riserva")
        if mutation == "reserve-always":
            outcome_reserve = False
        if review["reviewer"].get("reserve") is not outcome_reserve:
            errors.append("preventive reviewer reserve differs from the outcome file")
        for key, outcome_key in (
            ("request_id", "request_id"),
            ("result", "verdict"),
            ("reviewed_head", "head_sha"),
        ):
            compared += 1
            if review.get(key) != outcome.get(outcome_key):
                errors.append(f"preventive review {key} differs from the outcome file")
        compared += 1
        if not str(review["reviewed_head"]).startswith(
            str(review["request_id"]).split("-pre")[0][-12:]
        ):
            errors.append("request id does not cite the reviewed head")
        gate = record.get("pre_campaign_gate") or {}
        compared += 2
        if mutation == "no-gate":
            pass
        elif mutation == "gate-any":
            if gate.get("head") != review.get("reviewed_head"):
                errors.append(
                    "gate head and reviewed head are marked as one fact but differ"
                )
        elif gate.get("same_fact_as_review") is True and gate.get("head") != review.get(
            "reviewed_head"
        ):
            errors.append("gate head and reviewed head are marked as one fact but differ")
        blocking = (review.get("findings_by_severity") or {}).get("blocking")
        compared += 1
        if (
            mutation != "no-blocking"
            and review.get("result") == "NO_BLOCKING_FINDINGS"
            and blocking != 0
        ):
            errors.append("NO_BLOCKING_FINDINGS disagrees with the blocking count")
    if collect_exit != 0:
        errors.append("pytest collect failed: " + collect_output[-500:])
    return {
        "cells": cells,
        "cited_tests": len(unique),
        "collect_exit": collect_exit,
        "counts": counts,
        "errors": errors,
        "fields_compared": compared,
        "rows": len(table),
    }


def test_scan_self_check(tool: Any) -> None:
    record, exit_code, output, outcome = _scan_inputs("base")
    expected = _scan_oracle(record, exit_code, output, outcome)
    assert expected == {
        "cells": 12,
        "cited_tests": 2,
        "collect_exit": 0,
        "counts": {"PASS": 9, "FIXED": 2, "N/A": 1},
        "errors": [],
        "fields_compared": 33,
        "rows": 2,
    }
    assert tool.scan_self_check(record, exit_code, output, outcome) == expected
    assert tool.CHECK_KEYS == SIX_CHECKS
    assert tool.REREAD_CHECK_KEYS == (
        "strict_decoding",
        "types_before_conversions",
        "finite_numbers",
    )
    failing = tool.scan_self_check(record, 1, "boom", outcome)
    assert failing["collect_exit"] == 1
    assert failing["errors"] == ["pytest collect failed: boom"]


def test_scan_self_check_rejects_malformed_input(tool: Any) -> None:
    record, exit_code, output, outcome = _scan_inputs("base")
    for bad_record in (None, [], "x", 3):
        with pytest.raises(ValueError):
            tool.scan_self_check(bad_record, exit_code, output, outcome)
    for bad_exit in (None, True, "0", 0.0):
        with pytest.raises(ValueError):
            tool.scan_self_check(record, bad_exit, output, outcome)
    for bad_output in (None, b"x", 3):
        with pytest.raises(ValueError):
            tool.scan_self_check(record, exit_code, bad_output, outcome)

    def rejected(change: Any) -> None:
        broken = _base_scan_record()
        broken.update(change)
        with pytest.raises(ValueError):
            tool.scan_self_check(broken, 0, "", _base_outcome())

    missing = _base_scan_record()
    del missing["input_robustness_self_check"]
    with pytest.raises(ValueError):
        tool.scan_self_check(missing, 0, "", _base_outcome())
    rejected({"input_robustness_self_check": {"table": "x"}})
    rejected({"input_robustness_self_check": {"table": [1]}})
    row_record = _base_scan_record()
    row_record["input_robustness_self_check"]["table"][0]["tests"] = "x"
    with pytest.raises(ValueError):
        tool.scan_self_check(row_record, 0, "", _base_outcome())
    checks_record = _base_scan_record()
    checks_record["input_robustness_self_check"]["table"][0]["checks"] = "x"
    with pytest.raises(ValueError):
        tool.scan_self_check(checks_record, 0, "", _base_outcome())
    rejected({"roles": "x"})
    rejected({"roles": {"implementers": "x"}})
    roles_record = _base_scan_record()
    roles_record["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.scan_self_check(roles_record, 0, "", _base_outcome())
    rejected({"implementer": {"agent": "Grok Build", "model": "grok-4.7"}})
    reviewer_roles = _base_scan_record()
    reviewer_roles["roles"]["preventive_reviewer"] = "x"
    with pytest.raises(ValueError):
        tool.scan_self_check(reviewer_roles, 0, "", _base_outcome())
    reviewer_record = _base_scan_record()
    reviewer_record["preventive_review_1"]["reviewer"] = "x"
    with pytest.raises(ValueError):
        tool.scan_self_check(reviewer_record, 0, "", _base_outcome())
    limits_record = _base_scan_record()
    limits_record["preventive_review_1"]["reviewer"]["independence_limits"] = [
        "xAI reserve"
    ]
    with pytest.raises(ValueError):
        tool.scan_self_check(limits_record, 0, "", _base_outcome())
    role_limits_record = _base_scan_record()
    role_limits_record["roles"]["preventive_reviewer"]["independence_limits"] = 3
    with pytest.raises(ValueError):
        tool.scan_self_check(role_limits_record, 0, "", _base_outcome())
    bad_limits_outcome = _base_outcome()
    bad_limits_outcome["reviewer"]["independence_limits"] = ["xAI reserve"]
    with pytest.raises(ValueError):
        tool.scan_self_check(record, exit_code, output, bad_limits_outcome)
    for bad_outcome in (None, [], {"reviewer": {}}, {"reviewer": {"process": "Cursor"}}):
        with pytest.raises(ValueError):
            tool.scan_self_check(record, exit_code, output, bad_outcome)


def test_scan_self_check_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the self-check scan of REM-0062, row 283.

    The oracle transcribes rem-0062/scan_self_check.py: the cell scan over the
    self-check table, the pytest collection tail and the roles coherence scan
    against the preventive review and its outcome. It imports no production
    code and never runs the source.
    """
    names = (
        "base",
        "short-n-a",
        "fixed-without-class",
        "n-a-on-reread",
        "implementer-provider-not-excluded",
        "reserve-differs-from-outcome",
        "gate-head-differs",
        "blocking-count-differs",
        "unknown-kind",
        "test-without-separator",
        "duplicate-test",
        "identity-reserve-differs",
        "gate-flag-false",
        "collect-fails",
        "summary-result-differs",
    )
    cases = [_scan_inputs(name) for name in names]
    for case in cases:
        assert tool.scan_self_check(*case) == _scan_oracle(*case)

    mutations = (
        "no-n-a-length",
        "fixed-any",
        "no-reread",
        "no-excluded",
        "reserve-always",
        "no-gate",
        "gate-any",
        "no-blocking",
        "kind-as-pass",
        "no-test-colon",
        "no-dedupe-tests",
        "identity-no-reserve",
    )
    for mutation in mutations:
        assert any(
            tool.scan_self_check(*case) != _scan_oracle(*case, mutation)
            for case in cases
        ), mutation
