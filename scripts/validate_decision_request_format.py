#!/usr/bin/env python3
"""Check decision-request bytes against the PO option-line count.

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
one local file. ``--base`` and ``--head`` select the direct decision-request
files added or modified from the unique merge-base to the head, and read
each head blob with ``git cat-file``. A Git failure is ``git_error``. Zero
selected files is success. A selected blob that cannot be read is
``read_error``, and the selected paths stay in the answer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

_GREP_ARGUMENT = r"^[A-Z]?[0-9]{1,2}\. \*\*"
DECISION_PREFIX = "reports/development/decision_requests/"
# Seconds one Git command may take. A Git that does not answer is a Git that fails.
GIT_TIMEOUT_SECONDS = 120
_COMMIT_LINE = re.compile(rb"[0-9a-f]{40}\n")
_STATUS_TOKEN = re.compile(r"^(?:[AMDTUXB]|[RC][0-9]{1,3})$")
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


def _exit_status(code: object) -> int | None:
    """An exit status is an int. A boolean is not one: False equals 0."""
    if isinstance(code, bool) or not isinstance(code, int):
        return None
    return code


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
    code = _exit_status(completed.returncode)
    payload = completed.stdout
    if code not in (0, 1) or not isinstance(payload, bytes) or not payload.endswith(b"\n"):
        return None
    body = payload[:-1]
    if not body.isdigit() or (len(body) > 1 and body.startswith(b"0")):
        return None
    count = int(body)
    if code == 0 and count > 0:
        return count
    if code == 1 and count == 0:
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


def _line_payload(line: CountedLine) -> dict[str, object]:
    return {
        "index": line.index,
        "label": line.label,
        "letter": line.letter,
        "number": line.number,
        "offset": line.offset,
        "section": line.section,
    }


def _payload(result: Assessment) -> dict[str, object]:
    return {
        "count": result.count,
        "lines": [_line_payload(line) for line in result.lines],
        "ok": result.ok,
        "reason": result.reason,
    }


# Partial adaptation of the Git acquisition in
# f8147f1ae584c7377d69c3f456d92be7167c9ac4:scripts/validate_decision_request_format.py
# (rev-parse, one merge-base, NUL name-status). Not a byte copy: only an exact
# A or M of a direct decision-request is read, the blob is `git cat-file`, and
# a repeated A/M destination is `git_error`. Editorial rules from that revision
# are not used.


def _git_bytes(root: Path, args: Sequence[str]) -> bytes | None:
    """Stdout of one Git command, or None.

    None when Git fails, does not start, does not answer within the limit,
    or returns a status or a stdout of the wrong type.
    """
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if _exit_status(completed.returncode) != 0:
        return None
    if not isinstance(completed.stdout, bytes):
        return None
    return completed.stdout


def _commit_line(blob: bytes | None) -> str | None:
    """The commit one answer of Git names, or None when the answer is not one commit id.

    The answer is 40 lowercase hexadecimal characters and one line feed, and
    nothing else. It is never trimmed: a blank of any kind, another line end
    and a second line are not that answer.
    """
    if blob is None or _COMMIT_LINE.fullmatch(blob) is None:
        return None
    return blob[:40].decode("ascii")


def _rev_parse(root: Path, rev: str) -> str | None:
    return _commit_line(
        _git_bytes(root, ["rev-parse", "--verify", "--end-of-options", f"{rev}^{{commit}}"])
    )


def _unique_merge_base(root: Path, base_sha: str, head_sha: str) -> str | None:
    """The one merge-base. No answer, or more than one line, is no unique merge-base."""
    return _commit_line(
        _git_bytes(root, ["merge-base", "--all", "--end-of-options", base_sha, head_sha])
    )


def _read_field(blob: bytes, pos: int) -> tuple[bytes, int] | None:
    end = blob.find(b"\0", pos)
    if end < 0:
        return None
    return blob[pos:end], end + 1


def _decode_path(blob: bytes) -> str | None:
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _is_direct_decision_request(path: str) -> bool:
    if path.startswith("/") or path.startswith("\\") or ".." in path.split("/"):
        return False
    if not path.startswith(DECISION_PREFIX):
        return False
    name = path[len(DECISION_PREFIX):]
    return bool(name) and "/" not in name and name.endswith(".md") and name != ".md"


def _selected_decision_requests(blob: bytes) -> list[str] | None:
    """Sorted direct A/M decision requests, or None when a record is not Git's.

    Every record is checked before an empty selection is success. A repeated
    added or modified destination is not a record of one change, whether or
    not the path is a decision request. Rename, copy, deletion and the other
    well-formed statuses are not selected and are not read.
    """
    selected: list[str] = []
    seen: set[str] = set()
    pos = 0
    while pos < len(blob):
        status_field = _read_field(blob, pos)
        if status_field is None:
            return None
        status_bytes, pos = status_field
        status = _decode_path(status_bytes)
        if status is None or _STATUS_TOKEN.fullmatch(status) is None:
            return None
        path_field = _read_field(blob, pos)
        if path_field is None:
            return None
        path_bytes, pos = path_field
        path = _decode_path(path_bytes)
        if path is None or path == "":
            return None
        if status[:1] in {"R", "C"}:
            new_field = _read_field(blob, pos)
            if new_field is None:
                return None
            new_bytes, pos = new_field
            new_path = _decode_path(new_bytes)
            if new_path is None or new_path == "":
                return None
        if status in {"A", "M"}:
            if path in seen:
                return None
            seen.add(path)
            if _is_direct_decision_request(path):
                selected.append(path)
    return sorted(selected)


def _head_blob(root: Path, head_sha: str, path: str) -> bytes | None:
    return _git_bytes(root, ["cat-file", "blob", "--end-of-options", f"{head_sha}:{path}"])


def _diff_payload(
    *,
    ok: bool,
    reason: str | None,
    path: str,
    files: list[str],
    results: list[dict[str, object]],
) -> dict[str, object]:
    return {"files": files, "ok": ok, "path": path, "reason": reason, "results": results}


def _git_error_payload() -> dict[str, object]:
    return _diff_payload(ok=False, reason="git_error", path="", files=[], results=[])


def _usage_payload() -> dict[str, object]:
    return _diff_payload(ok=False, reason="usage", path="", files=[], results=[])


def _file_payload(path: str, result: Assessment, digest: str | None) -> dict[str, object]:
    body = _payload(result)
    body["path"] = path
    body["sha256"] = digest
    return body


def assess_diff(root: Path, base: str, head: str) -> dict[str, object]:
    """Decide added and modified decision requests between ``base`` and ``head``.

    The range is the unique merge-base. Blobs come from the head commit, not
    from the worktree and not from the merge-base. An empty selection does not
    read a blob. A later read failure keeps the selected paths.
    """
    if not base.strip() or not head.strip():
        return _git_error_payload()
    base_sha = _rev_parse(root, base)
    head_sha = _rev_parse(root, head)
    if base_sha is None or head_sha is None:
        return _git_error_payload()
    merge_base = _unique_merge_base(root, base_sha, head_sha)
    if merge_base is None:
        return _git_error_payload()
    diff = _git_bytes(
        root,
        [
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "-M",
            "--name-status",
            "-z",
            "--end-of-options",
            merge_base,
            head_sha,
        ],
    )
    if diff is None:
        return _git_error_payload()
    paths = _selected_decision_requests(diff)
    if paths is None:
        return _git_error_payload()
    results: list[dict[str, object]] = []
    first_path = ""
    first_reason: str | None = None
    for path in paths:
        blob = _head_blob(root, head_sha, path)
        if blob is None:
            result = Assessment(False, "read_error", None, ())
            digest = None
        else:
            result = assess_bytes(blob)
            digest = hashlib.sha256(blob).hexdigest()
        results.append(_file_payload(path, result, digest))
        if not result.ok and first_reason is None:
            first_path = path
            first_reason = result.reason if result.reason is not None else "read_error"
    if first_reason is None:
        return _diff_payload(ok=True, reason=None, path="", files=paths, results=results)
    return _diff_payload(
        ok=False,
        reason=first_reason,
        path=first_path,
        files=paths,
        results=results,
    )


def _emit(payload: dict[str, object]) -> int:
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0 if payload["ok"] is True else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", default=None, help="one local file to read as bytes")
    parser.add_argument("--base", default=None, help="base revision of the pull request")
    parser.add_argument("--head", default=None, help="head revision of the pull request")
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args(list(argv) if argv is not None else None)
    raw_path = None if args.path is None else str(args.path)
    base = None if args.base is None else str(args.base)
    head = None if args.head is None else str(args.head)
    if raw_path is not None and (base is not None or head is not None):
        return _emit(_usage_payload())
    if raw_path is not None:
        result = assess_path(Path(raw_path))
        sys.stdout.write(json.dumps(_payload(result), indent=2, sort_keys=True) + "\n")
        return 0 if result.ok else 1
    if base is None or head is None:
        return _emit(_usage_payload())
    return _emit(assess_diff(Path(str(args.root)), base, head))


if __name__ == "__main__":
    raise SystemExit(main())
