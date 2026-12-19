"""Pure line map of the RED logs cited by the cycle-0 disposition seal of REM-0071.

Ported from row 198 of the OCOR-DEV-REM-0075 inventory,
``rem-0071/cycle0-disposition/seal.py``, SHA-256
``5f58e547971b91605dc34c01567aefa1c49853f0b3a20864dc3656e5697292ce``. The
source seals the cycle-0 disposition of the unit: it reads environment paths,
the verdict, the request and the candidate records, asserts their mutual
agreement, writes the sealed records and the manifest. Only the mapping of the
already acquired RED log lines to the cited redaction entry is transferred,
with the count check the source asserts, and the collector of executed checks.
The caller supplies the lines and the digest of the log. This module reads no
file, runs no process and takes no Git.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

MARKER = "[REDACTED_DISPOSABLE_TOKEN]"
MODULE_PREFIX = "reports/tests/"
EXPECTED_MODULE_LINES = 32
EXPECTED_FUNCTION_LINES = 4
_DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)


def _text(value: object, name: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{name}: not a non-empty string")
    return value


def _lines(lines: object) -> list[str]:
    if isinstance(lines, (str, bytes)) or not isinstance(lines, Sequence):
        raise ValueError("lines: not a sequence of strings")
    out: list[str] = []
    for line in lines:
        if type(line) is not str:
            raise ValueError("line is not a string")
        out.append(line)
    return out


def _count(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name}: not a non-negative integer")
    return value


def marker_lines(lines: object, marker: object = MARKER) -> dict[str, list[int]]:
    """One-based numbers of the lines that carry the marker, in file order.

    The source computes
    ``nodes=[i for i,line in enumerate(lines,1) if 'reports/tests/'+marker+'.py' in line]``
    and
    ``funcs=[i for i,line in enumerate(lines,1) if '::'+marker in line or 'in '+marker in line]``.
    The marker is matched literally, not as a regular expression, and a line
    can belong to both maps.
    """
    text = _text(marker, "marker")
    rows = _lines(lines)
    return {
        "module_lines": [
            number
            for number, line in enumerate(rows, 1)
            if MODULE_PREFIX + text + ".py" in line
        ],
        "function_lines": [
            number
            for number, line in enumerate(rows, 1)
            if "::" + text in line or "in " + text in line
        ],
    }


def redaction_entry(
    lines: object,
    sha256: object,
    marker: object = MARKER,
    expected_module_lines: object = EXPECTED_MODULE_LINES,
    expected_function_lines: object = EXPECTED_FUNCTION_LINES,
) -> dict[str, Any]:
    """The cited redaction entry, after the count check of the source.

    The source asserts ``len(nodes)==32 and len(funcs)==4`` for each of the two
    RED logs and appends ``dict(sha256=..., module_lines=..., function_lines=...)``.
    A log whose counts differ is refused: no entry is produced with a partial
    map.
    """
    modules = _count(expected_module_lines, "expected_module_lines")
    functions = _count(expected_function_lines, "expected_function_lines")
    digest = _text(sha256, "sha256")
    if _DIGEST.fullmatch(digest) is None:
        raise ValueError("sha256: not 64 lowercase hexadecimal characters")
    mapped = marker_lines(lines, marker)
    if (
        len(mapped["module_lines"]) != modules
        or len(mapped["function_lines"]) != functions
    ):
        raise ValueError(
            f"counts differ: {len(mapped['module_lines'])}/{modules} module lines, "
            f"{len(mapped['function_lines'])}/{functions} function lines"
        )
    return {
        "sha256": digest,
        "module_lines": mapped["module_lines"],
        "function_lines": mapped["function_lines"],
    }


def checked(name: object, values: object) -> str:
    """The name of a check whose values are at least two and all equal.

    The source helper is ``check(name,*values)``: it asserts
    ``len(values)>=2 and all(v==values[0] ...)`` and appends the name to the
    list of executed checks, later written to ``roles.json`` and cited by its
    digest in the record. Equality is typed: a boolean never equals an integer
    and an integer never equals a float, unlike the bare ``==`` of the source.
    """
    label = _text(name, "name")
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise ValueError("values: not a sequence")
    if len(values) < 2:
        raise ValueError("values: fewer than two")
    first = values[0]
    for value in values[1:]:
        if type(value) is not type(first) or value != first:
            raise ValueError(f"check {label}: values differ")
    return label
