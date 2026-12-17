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
