#!/usr/bin/env python3
"""Check one decision-request file against the PO option-line count.

SCOMPOSIZIONE-REM-0066 (2026-12-08) point 5. The counted lines are the
lines of the file, read as bytes, that
``LC_ALL=C grep -cE '^[A-Z]?[0-9]{1,2}\\. \\*\\*' FILE`` counts. Fences
have no meaning. A file passes when the count is at least one and every
counted label is unlettered 1..n under an exact ``## Opzioni``, or
lettered with an independent 1..n counter per uppercase letter under the
exact ``### Opzioni del quesito X``. A line whose first byte is ``#``
ends the open section unless that line is the next exact heading. A read
failure is a reason, never an empty pass.

``assess_bytes`` and ``assess_path`` are the same check. ``--path`` reads
one local file. Selecting blobs from a pull-request diff is a later step.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

_GREP_ARGUMENT = r"^[A-Z]?[0-9]{1,2}\. \*\*"
_PLAIN_HEADING = b"## Opzioni"
_QUESTION_HEADING = b"### Opzioni del quesito "
_OPTION_PREFIX = re.compile(br"^([A-Z]?)([0-9]{1,2})\. \*\*")


class CountedLine:
    """One line the prescribed grep counts, with its place in the file.

    A plain class keeps ``importlib`` loading working when the caller has
    not inserted the module into ``sys.modules`` yet.
    """

    def __init__(
        self,
        offset: int,
        index: int,
        label: str,
        number: int,
        letter: str | None,
        section: str | None,
    ) -> None:
        self.offset = offset
        self.index = index
        self.label = label
        self.number = number
        self.letter = letter
        self.section = section


class Assessment:
    """The decision for one blob. ``count`` is the grep count, or ``None``."""

    def __init__(
        self,
        ok: bool,
        reason: str | None,
        count: int | None,
        lines: tuple[CountedLine, ...],
    ) -> None:
        self.ok = ok
        self.reason = reason
        self.count = count
        self.lines = lines


def _records(blob: bytes) -> list[tuple[int, bytes]]:
    """Records GNU grep 3.12 counts in the C locale: split on LF and NUL.

    A trailing separator does not add an empty record. The prescribed
    ``grep -c`` is still the count; this walk only places each label.
    """
    found: list[tuple[int, bytes]] = []
    start = 0
    for index, byte in enumerate(blob):
        if byte in (0x0A, 0x00):
            found.append((start, blob[start:index]))
            start = index + 1
    if start < len(blob) or not blob:
        found.append((start, blob[start:]))
    return found


def _heading_name(record: bytes) -> str | None:
    if record == _PLAIN_HEADING:
        return "plain"
    if len(record) == len(_QUESTION_HEADING) + 1 and record.startswith(_QUESTION_HEADING):
        letter = record[-1:]
        if b"A" <= letter <= b"Z":
            return letter.decode("ascii")
    return None


def _belongs(letter: str | None, section: str | None) -> bool:
    if section == "plain":
        return letter is None
    return letter is not None and letter == section


def _counted(blob: bytes) -> tuple[CountedLine, ...]:
    section: str | None = None
    lines: list[CountedLine] = []
    for index, (offset, record) in enumerate(_records(blob)):
        heading = _heading_name(record)
        if heading is not None:
            section = heading
            continue
        if record.startswith(b"#"):
            section = None
            continue
        matched = _OPTION_PREFIX.match(record)
        if matched is None:
            continue
        letter = matched.group(1).decode("ascii") or None
        lines.append(
            CountedLine(
                offset,
                index,
                (matched.group(1) + matched.group(2)).decode("ascii"),
                int(matched.group(2)),
                letter,
                section if _belongs(letter, section) else None,
            )
        )
    return tuple(lines)


def _decision(lines: tuple[CountedLine, ...]) -> str | None:
    if not lines:
        return "no_counted_line"
    if any(line.section is None for line in lines):
        return "outside_heading"
    letters = {line.letter for line in lines}
    if None in letters and len(letters) > 1:
        return "mixed_family"
    grouped: dict[str | None, list[int]] = {}
    for line in lines:
        grouped.setdefault(line.letter, []).append(line.number)
    for numbers in grouped.values():
        if numbers != list(range(1, len(numbers) + 1)):
            return "numbering"
    return None


def _prescribed_count(blob: bytes) -> int | None:
    try:
        with tempfile.NamedTemporaryFile() as handle:
            handle.write(blob)
            handle.flush()
            completed = subprocess.run(
                ["grep", "-cE", _GREP_ARGUMENT, handle.name],
                capture_output=True,
                env={**os.environ, "LC_ALL": "C"},
                timeout=30,
            )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode not in (0, 1) or not completed.stdout.endswith(b"\n"):
        return None
    body = completed.stdout[:-1]
    if not body.isdigit() or (len(body) > 1 and body.startswith(b"0")):
        return None
    count = int(body)
    if completed.returncode == 0 and count > 0:
        return count
    if completed.returncode == 1 and count == 0:
        return count
    return None


def assess_bytes(blob: bytes) -> Assessment:
    """Decide one blob. The count is the prescribed grep command."""
    count = _prescribed_count(blob)
    if count is None:
        return Assessment(False, "grep_error", None, ())
    lines = _counted(blob)
    if len(lines) != count:
        return Assessment(False, "grep_disagreement", count, lines)
    reason = _decision(lines)
    return Assessment(reason is None, reason, count, lines)


def assess_path(path: Path) -> Assessment:
    """Read one local file and decide those bytes."""
    try:
        blob = Path(path).read_bytes()
    except OSError:
        return Assessment(False, "read_error", None, ())
    return assess_bytes(blob)


def _payload(result: Assessment) -> dict[str, object]:
    return {
        "count": result.count,
        "lines": [
            {
                "index": line.index,
                "label": line.label,
                "letter": line.letter,
                "number": line.number,
                "offset": line.offset,
                "section": line.section,
            }
            for line in result.lines
        ],
        "ok": result.ok,
        "reason": result.reason,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True, help="one local file to read as bytes")
    args = parser.parse_args(argv)
    result = assess_path(Path(args.path))
    sys.stdout.write(json.dumps(_payload(result), indent=2, sort_keys=True) + "\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
