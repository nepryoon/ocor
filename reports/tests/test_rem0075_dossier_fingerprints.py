"""OCOR-DEV-REM-0075. The dossier fingerprint index is bound to repository content.

The dossier records, for every tool and every REM-0075 test module, the commit
that last changed it and its SHA-256 at that commit. This guard recomputes both
from Git and refuses a stale or partial index. It also checks that each origin
row it lists still has the digest of the source inventory in the dossier.
"""

from __future__ import annotations

import glob
import hashlib
import json
import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "reports/assurance/OCOR-DEV-REM-0075-RCCAD/README.md"
START = "<!-- rem0075-fingerprint-index -->"
END = "<!-- /rem0075-fingerprint-index -->"
SELF = "reports/tests/test_rem0075_dossier_fingerprints.py"
DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)
COMMIT = re.compile(r"[0-9a-f]{40}", re.ASCII)
ENTRY_KEYS = {
    "path",
    "kind",
    "execution_commit",
    "sha256",
    "bytes",
    "origins",
    "scan",
}
SCAN_CLASSES = {
    "credential_assignment",
    "email",
    "home_path",
    "hostname",
    "private_ipv4",
    "private_key_header",
    # REM-0075-REDESIGN (2026-12-18) B1 adds agent SPIFFE identifiers to the scan.
    "spiffe_agent",
}
INVENTORY_ROW = re.compile(
    r"^\| ([^|]+) \| `([^`]+)` \| `([0-9a-f]{64})` \|", re.MULTILINE
)


class IndexError(Exception):
    """The dossier index is stale, partial or malformed."""


def parse_index(text: str) -> dict[str, Any]:
    if text.count(START) != 1 or text.count(END) != 1:
        raise IndexError("the dossier has no single fingerprint index")
    block = text.split(START, 1)[1].split(END, 1)[0]
    fence = re.search(r"```json\n(.*?)\n```", block, re.DOTALL)
    if fence is None:
        raise IndexError("the fingerprint index is not a json code block")
    try:
        index = json.loads(fence.group(1))
    except json.JSONDecodeError as exc:
        raise IndexError(f"the fingerprint index is not valid json: {exc.msg}") from exc
    if not isinstance(index, dict) or set(index) != {
        "index_id",
        "measurement",
        "origin_measurement",
        "scan",
        "files",
    }:
        raise IndexError("the fingerprint index has unexpected keys")
    if index["index_id"] != "REM-0075-FINAL-FINGERPRINTS":
        raise IndexError("unexpected index_id")
    if not isinstance(index["files"], list):
        raise IndexError("files is not a list")
    return index


def check_entry(entry: object, show: Callable[[str, str], bytes]) -> None:
    if not isinstance(entry, dict) or not ENTRY_KEYS <= set(entry):
        raise IndexError("an index entry is not a mapping with the required keys")
    extra = set(entry) - ENTRY_KEYS - {"origin_note"}
    if extra:
        raise IndexError(f"an index entry has unexpected keys: {sorted(extra)}")
    path = entry["path"]
    if not isinstance(path, str) or not path or path.startswith("/") or ".." in Path(path).parts:
        raise IndexError(f"invalid path: {path!r}")
    if entry["kind"] not in {"tool", "test"}:
        raise IndexError(f"{path}: invalid kind")
    if not isinstance(entry["execution_commit"], str) or not COMMIT.fullmatch(
        entry["execution_commit"]
    ):
        raise IndexError(f"{path}: execution_commit is not a full commit")
    if not isinstance(entry["sha256"], str) or not DIGEST.fullmatch(entry["sha256"]):
        raise IndexError(f"{path}: sha256 is not a lowercase digest")
    if not isinstance(entry["bytes"], int) or isinstance(entry["bytes"], bool):
        raise IndexError(f"{path}: bytes is not an integer")
    data = show(path, entry["execution_commit"])
    actual = hashlib.sha256(data).hexdigest()
    if actual != entry["sha256"]:
        raise IndexError(
            f"{path}: recorded {entry['sha256']} but {entry['execution_commit']} has {actual}"
        )
    if len(data) != entry["bytes"]:
        raise IndexError(f"{path}: recorded {entry['bytes']} bytes, found {len(data)}")
    origins = entry["origins"]
    if not isinstance(origins, list):
        raise IndexError(f"{path}: origins is not a list")
    for origin in origins:
        if not isinstance(origin, dict) or set(origin) != {"inventory_line", "path", "sha256"}:
            raise IndexError(f"{path}: an origin row is malformed")
        if not isinstance(origin["inventory_line"], int) or isinstance(
            origin["inventory_line"], bool
        ):
            raise IndexError(f"{path}: origin inventory_line is not an integer")
        if not isinstance(origin["path"], str) or not origin["path"]:
            raise IndexError(f"{path}: origin path is not a string")
        if not isinstance(origin["sha256"], str) or not DIGEST.fullmatch(origin["sha256"]):
            raise IndexError(f"{path}: origin sha256 is not a digest")
    scan = entry["scan"]
    if not isinstance(scan, dict) or set(scan) != {"result", "classes", "redactions"}:
        raise IndexError(f"{path}: scan is malformed")
    if scan["result"] not in {"PASS", "REVIEW"}:
        raise IndexError(f"{path}: invalid scan result")
    if not isinstance(scan["classes"], list) or not set(scan["classes"]) <= SCAN_CLASSES:
        raise IndexError(f"{path}: scan classes are unknown")
    if not isinstance(scan["redactions"], int) or isinstance(scan["redactions"], bool):
        raise IndexError(f"{path}: redactions is not an integer")


def expected_files() -> list[str]:
    paths = glob.glob(str(ROOT / "scripts/evidence_tools/*.py"))
    paths += glob.glob(str(ROOT / "reports/tests/test_rem0075_*.py"))
    paths += [
        str(ROOT / "reports/tests/rem0075_record_tools.py"),
        str(ROOT / "reports/tests/rem0075_self_check_inventory.py"),
    ]
    names = sorted(
        Path(path).relative_to(ROOT).as_posix()
        for path in paths
        if not path.endswith("__init__.py")
    )
    return [name for name in names if name != SELF]


def check_index(
    index: dict[str, Any],
    show: Callable[[str, str], bytes],
    files: list[str],
    inventory: dict[int, str],
) -> None:
    seen = []
    for entry in index["files"]:
        check_entry(entry, show)
        seen.append(entry["path"])
        for origin in entry["origins"]:
            line = origin["inventory_line"]
            if line not in inventory:
                raise IndexError(f"{entry['path']}: origin line {line} is not in the inventory")
            if inventory[line] != origin["sha256"]:
                raise IndexError(f"{entry['path']}: origin line {line} has another digest")
    if len(seen) != len(set(seen)):
        raise IndexError("a file is indexed twice")
    if sorted(seen) != sorted(files):
        missing = sorted(set(files) - set(seen))
        extra = sorted(set(seen) - set(files))
        raise IndexError(f"missing {missing}, unexpected {extra}")


def git_show(path: str, commit: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if result.returncode != 0:
        raise IndexError(f"{path}: git show {commit} failed")
    last = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", path],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
        timeout=60,
    )
    if last.returncode != 0 or last.stdout.strip() != commit:
        raise IndexError(
            f"{path}: the index is stale, {commit} is not the last commit "
            f"({last.stdout.strip()!r})"
        )
    return result.stdout


def inventory() -> dict[int, str]:
    text = README.read_text(encoding="utf-8")
    rows = {}
    for match in INVENTORY_ROW.finditer(text):
        rows[text.count("\n", 0, match.start()) + 1] = match.group(3)
    return rows


def test_index_is_complete_and_bound() -> None:
    index = parse_index(README.read_text(encoding="utf-8"))
    check_index(index, git_show, expected_files(), inventory())


def test_index_covers_every_tool_and_test() -> None:
    index = parse_index(README.read_text(encoding="utf-8"))
    paths = {entry["path"] for entry in index["files"]}
    assert len(paths) == 50
    assert sum(1 for path in paths if path.startswith("scripts/")) == 23
    assert sum(1 for path in paths if path.startswith("reports/")) == 27


def test_missing_and_extra_file_are_rejected() -> None:
    index = parse_index(README.read_text(encoding="utf-8"))
    rows = inventory()
    with pytest.raises(IndexError, match="missing"):
        check_index(
            index, git_show, expected_files() + ["reports/tests/test_rem0075_new.py"], rows
        )
    with pytest.raises(IndexError, match="unexpected"):
        check_index(index, git_show, expected_files()[1:], rows)


def test_wrong_digest_is_rejected() -> None:
    entry = {
        "path": "scripts/evidence_tools/rem0062.py",
        "kind": "tool",
        "execution_commit": "0" * 40,
        "sha256": "0" * 64,
        "bytes": 1,
        "origins": [],
        "scan": {"result": "PASS", "classes": [], "redactions": 0},
    }
    with pytest.raises(IndexError, match="recorded 0{64}"):
        check_entry(entry, lambda path, commit: b"x")
    entry["sha256"] = hashlib.sha256(b"xy").hexdigest()
    with pytest.raises(IndexError, match="recorded 1 bytes, found 2"):
        check_entry(entry, lambda path, commit: b"xy")


def test_unreadable_commit_is_rejected() -> None:
    entry = {
        "path": "scripts/evidence_tools/rem0062.py",
        "kind": "tool",
        "execution_commit": "0" * 40,
        "sha256": hashlib.sha256(b"x").hexdigest(),
        "bytes": 1,
        "origins": [],
        "scan": {"result": "PASS", "classes": [], "redactions": 0},
    }

    def show(path: str, commit: str) -> bytes:
        raise IndexError("git show failed")

    with pytest.raises(IndexError, match="git show failed"):
        check_entry(entry, show)


def test_malformed_block_is_rejected() -> None:
    with pytest.raises(IndexError, match="no single fingerprint index"):
        parse_index("nothing here")
    with pytest.raises(IndexError, match="not a json code block"):
        parse_index(START + "\n```text\n{}\n```\n" + END)
    with pytest.raises(IndexError, match="not valid json"):
        parse_index(START + "\n```json\n{\n```\n" + END)


def test_origin_line_must_match_the_inventory() -> None:
    index = parse_index(README.read_text(encoding="utf-8"))
    inventory_rows = inventory()
    first = next(entry for entry in index["files"] if entry["origins"])
    line = first["origins"][0]["inventory_line"]
    changed = dict(inventory_rows)
    changed[line] = "0" * 64
    with pytest.raises(IndexError, match=f"origin line {line} has another digest"):
        check_index(index, git_show, expected_files(), changed)
