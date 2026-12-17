"""Pure historical REM-0062 projections on already acquired data.

The caller supplies the changed and untracked paths and the allowlist text.
This module neither runs Git nor reads files, and it writes nothing.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

Row = dict[str, Any]

ALLOWLIST_EVIDENCE_PREFIXES = ("reports/evidence/", "reports/assurance/")


def _allowlist_paths(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    paths: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError(f"{field}[] is not a non-empty string")
        paths.append(item)
    return paths


def _allowlist_text(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} is not a string")
    return value


def allowlist_precheck(
    diff_paths: object, untracked_paths: object, allowlist_text: object
) -> Row:
    """Evidence paths of a change set must be literals of the plan allowlist.

    Ported from row 281 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0062/allowlist_precheck.py``, SHA-256
    ``9b9fbf088291742c387d02b8eb7965d5c5fece1afd14b4bbf127115aa3d2f117``.
    The source runs ``git diff`` and ``git ls-files`` against a fixed base,
    reads ``scripts/validate_ocor_development_plan.py`` from the working tree
    and prints a JSON summary. Only the transformation is transferred: the
    caller supplies the two path lists and the allowlist text, and receives
    the checked evidence paths, those missing from the allowlist and the
    status. It does not print and does not reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    diff = _allowlist_paths(diff_paths, "diff_paths")
    untracked = _allowlist_paths(untracked_paths, "untracked_paths")
    text = _allowlist_text(allowlist_text, "allowlist_text")
    paths = sorted(set(diff + untracked))
    evidence = [
        path
        for path in paths
        if any(path.startswith(prefix) for prefix in ALLOWLIST_EVIDENCE_PREFIXES)
    ]
    missing = [path for path in evidence if f'"{path}"' not in text]
    return {
        "checked": len(evidence),
        "evidence_paths": evidence,
        "missing_from_allowlist": missing,
        "status": "PASS" if not missing else "FAIL",
    }


def path_inventory(diff_paths: object, untracked_paths: object) -> Row:
    """Count changed paths by area, the first two path segments.

    Ported from row 282 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0062/path_inventory.py``, SHA-256
    ``ab95dc0fb891189dc8849b2558d69d8f19cb7e614a0618314b2499d005e74f8c``.
    The source runs ``git diff`` and ``git ls-files`` against a fixed base,
    counts the union of the changed paths by area and prints a sorted JSON
    summary. Only the transformation is transferred: the caller supplies the
    two path lists and receives the sorted counts, the number of distinct
    paths and the constant status. It does not run Git, does not print and
    does not reproduce the exit code.

    Malformed structures raise ``ValueError`` here: the typed error of the
    module.
    """
    diff = _allowlist_paths(diff_paths, "diff_paths")
    untracked = _allowlist_paths(untracked_paths, "untracked_paths")
    paths = sorted(set(diff + untracked))
    counts = Counter(
        "/".join(path.split("/")[:2]) if "/" in path else path for path in paths
    )
    return {
        "counts_by_area": dict(sorted(counts.items())),
        "paths": len(paths),
        "status": "PASS",
    }
