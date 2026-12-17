"""Differential checks of the REM-0062 allowlist precheck. No campaign credit."""

from __future__ import annotations

import importlib.util
import itertools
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
