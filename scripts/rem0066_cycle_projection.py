#!/usr/bin/env python3
"""Projection check for the OCOR-DEV-REM-0066 current cycle.

This is not a scanner. The scanners do not import it and do not open the
historical record. The check fails when the archive is not the manifest plus
the appended history, when the photographed elements changed, when a
transition is not legal, when a verification does not cite the receipt of
its verdict, and with a parent commit when the history does not start with
the history of that commit or a new verification does not name it.

The module also holds the admission rule of the plan validator for the files
the cycle cites.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARCHIVE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
ARTEFACT_DIR = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
CEILING = 2097152
ADMITTED_EXTENSIONS = ("json", "xml", "log")
# Canonical sha256 of the first two history elements: indent 2, sorted keys,
# final newline.
PHOTOGRAPH = (
    "c6d3d8e1a7ac6b92a5a2d4ec22d492d409f8a78a0c49b75327cb35a3b4aae53b",
    "4c5a9b17e9add4dacaa30404b691ed42ef69f699d54bb45f858f05f2dbf7f756",
)
# Step name: the key of its head and the key of the digest of its file.
STEP_FORM: dict[str, tuple[frozenset[str], str, str]] = {
    "cell_scan": (frozenset({"scanned_head", "stdout_sha256"}), "scanned_head", "stdout_sha256"),
    "path_scan": (frozenset({"scanned_head", "stdout_sha256"}), "scanned_head", "stdout_sha256"),
    "pre_campaign_gate": (frozenset({"head", "raw_sha256"}), "head", "raw_sha256"),
    "review": (
        frozenset({"reviewed_head", "outcome_sha256", "receipt_sha256"}),
        "reviewed_head",
        "receipt_sha256",
    ),
    "route_proofs": (frozenset({"head", "proof_sha256"}), "head", "proof_sha256"),
    "full_campaign": (frozenset({"head", "result_sha256", "attachments"}), "head", "result_sha256"),
    "distinct_check": (frozenset({"head", "result_sha256", "attachments"}), "head", "result_sha256"),
    "roles_scan": (frozenset({"scanned_head", "stdout_sha256"}), "scanned_head", "stdout_sha256"),
    "verification": (
        frozenset({"verified_head", "verdict_sha256", "receipt_sha256"}),
        "verified_head",
        "receipt_sha256",
    ),
}
# A manifest written before the route proofs and the verification existed has
# the first set of keys. No other key is known.
CORE_KEYS = frozenset(
    {
        "qualifying_commit",
        "cycle_id",
        "cell_scan",
        "path_scan",
        "pre_campaign_gate",
        "review",
        "full_campaign",
        "distinct_check",
        "roles_scan",
    }
)
KNOWN_KEYS = CORE_KEYS | {"route_proofs", "verification"}
CAMPAIGN_STEPS = ("full_campaign", "distinct_check")
GIT_TIMEOUT_SECONDS = 120
_ARTEFACT_NAME = re.compile(re.escape(ARTEFACT_DIR) + r"/([0-9a-f]{64})\.([0-9A-Za-z]+)")


def _helper() -> ModuleType:
    """The module the scanners use. It decodes JSON strictly and checks forms."""
    scripts = Path(__file__).resolve().parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import rem0066_current_cycle

    return rem0066_current_cycle


def _read_object(path: Path) -> dict[str, Any] | str:
    """A strictly decoded JSON object, or the reason it is not one."""
    try:
        raw = path.read_bytes()
    except OSError:
        return "unreadable"
    return _decode_object(raw)


def _decode_object(raw: bytes) -> dict[str, Any] | str:
    try:
        value = _helper().strict_json(raw)
    except ValueError:
        return "unreadable"
    if not isinstance(value, dict):
        return "root type"
    return value


def manifest_shape(document: Any) -> bool:
    """True when the manifest has the keys, the forms and the heads of the contract."""
    helper = _helper()
    if not isinstance(document, dict) or not CORE_KEYS <= set(document) <= KNOWN_KEYS:
        return False
    commit = document["qualifying_commit"]
    if not helper.is_commit(commit) or not helper.is_text(document["cycle_id"]):
        return False
    for name, (keys, head_key, _) in STEP_FORM.items():
        step = document.get(name)
        if step is None:
            continue
        if not isinstance(step, dict) or set(step) != keys:
            return False
        head = step[head_key]
        # The verification names the verified citation, not the qualifying commit.
        if not helper.is_commit(head) or (name != "verification" and head != commit):
            return False
        if any(key.endswith("_sha256") and not helper.is_digest(value) for key, value in step.items()):
            return False
        if "attachments" in step and not _campaign_attachments(step["attachments"]):
            return False
    # The seal comes last: a verification stands only on a manifest with every other step.
    if document.get("verification") is not None and any(
        document.get(name) is None for name in STEP_FORM if name != "verification"
    ):
        return False
    return True


def _campaign_attachments(entries: Any) -> bool:
    """True when the list is the 21 files of a campaign, each once, and no other."""
    helper = _helper()
    if not isinstance(entries, list) or len(entries) != len(helper.REQUIRED_ATTACHMENTS):
        return False
    listed: set[tuple[int, str]] = set()
    for entry in entries:
        if not (
            isinstance(entry, dict)
            and set(entry) == {"lane", "name", "sha256"}
            and helper.is_count(entry["lane"])
            and helper.is_text(entry["name"])
            and helper.is_digest(entry["sha256"])
        ):
            return False
        listed.add((entry["lane"], entry["name"]))
    return bool(listed == helper.REQUIRED_ATTACHMENTS)


def same_json(one: Any, two: Any) -> bool:
    """Equality of two decoded JSON values that keeps the types apart.

    Python reads ``True == 1`` and ``1 == 1.0`` as equal. The canonical text
    writes them as ``true``, ``1`` and ``1.0``, so the three stay different.
    The values come from the strict decoder: no number is NaN or infinite.
    """
    return _canonical_text(one) == _canonical_text(two)


def _canonical_text(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def legal_transition(previous: dict[str, Any], current: dict[str, Any]) -> bool:
    """Rebind: every step null. Advance: same commit, cycle and keys, steps only gained.

    No transition loses a key: a key that is left out is not a step that is
    null. A rebind may add keys, an advance has the keys of the manifest
    before it. The seal writes the verification alone: the manifest before it
    has every other step.
    """
    if same_json(previous, current):
        return False
    if not set(previous) <= set(current):
        return False
    if all(current.get(name) is None for name in STEP_FORM):
        return True
    if set(previous) != set(current):
        return False
    if previous.get("verification") is None and current.get("verification") is not None:
        if any(previous.get(name) is None for name in STEP_FORM if name != "verification"):
            return False
    if not same_json(previous.get("qualifying_commit"), current.get("qualifying_commit")):
        return False
    if not same_json(previous.get("cycle_id"), current.get("cycle_id")):
        return False
    gained = False
    for name in STEP_FORM:
        before, after = previous.get(name), current.get(name)
        if before is not None:
            if not same_json(after, before):
                return False
        elif after is not None:
            gained = True
    return gained


def _committed_object(root: Path, commit: str, relative: str) -> dict[str, Any] | str:
    """Read the recorded object from the resolved commit, independently of the working tree."""
    try:
        shown = subprocess.run(
            ["git", "-C", str(root), "show", "--end-of-options", f"{commit}:{relative}"],
            check=False,
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return "unreadable"
    return _decode_object(shown.stdout) if shown.returncode == 0 else "unreadable"


def _parent_failures(
    root: Path,
    parent: str,
    history: list[Any],
    current: dict[str, Any],
) -> list[str]:
    """The history starts with the history of the parent and appends its manifest.

    The parent is resolved as a commit first. An empty text, a tree, a file of
    a commit and a text Git would read as an option name no commit. A
    verification the manifest of the parent does not have names that commit
    as its verified head: the seal is the child of the verified citation.
    """
    helper = _helper()
    try:
        named = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", "--end-of-options", f"{parent}^{{commit}}"],
            check=False,
            capture_output=True,
            timeout=120,
        )
        commit = helper.git_object_id(named.stdout) if named.returncode == 0 else None
        if commit is None:
            return ["parent unreadable"]
    except (OSError, ValueError, subprocess.SubprocessError):
        return ["parent unreadable"]
    before = _committed_object(root, commit, ARCHIVE_REL)
    if isinstance(before, str) or not isinstance(before.get("history"), list) or "current" not in before:
        return ["parent unreadable"]
    earlier = before["history"]
    previous = before["current"]
    failures: list[str] = []
    if not same_json(history[: len(earlier)], earlier):
        failures.append("history prefix differs from the parent")
    elif same_json(current, previous):
        if len(history) != len(earlier):
            failures.append("history changed without a new manifest")
    elif len(history) <= len(earlier) or not same_json(history[len(earlier)], previous):
        failures.append("superseded manifest not appended")
    # S is the child of V: a verification that is new here names the parent commit.
    sealed = current.get("verification")
    if sealed is not None:
        replay = same_json(current, previous)
        if not replay and (not isinstance(sealed, dict) or sealed.get("verified_head") != commit):
            failures.append("verified head is not the parent")
        else:
            verified_manifest = _committed_object(root, commit, MANIFEST_REL)
            if isinstance(verified_manifest, str):
                failures.append("parent unreadable")
            elif not same_json(verified_manifest, previous):
                failures.append("transition")
            elif not replay and (
                len(history) != len(earlier) + 1
                or not same_json(verified_manifest, dict(current, verification=None))
            ):
                failures.append("transition")
    return failures


def projection_failures(root: Path, parent: str | None = None) -> list[str]:
    """Return reasons the archive is not the manifest plus appended history."""
    manifest = _read_object(root / MANIFEST_REL)
    if manifest == "unreadable":
        return ["manifest unreadable"]
    archive = _read_object(root / ARCHIVE_REL)
    if archive == "unreadable":
        return ["archive unreadable"]
    if isinstance(manifest, str) or isinstance(archive, str):
        return ["root type"]
    failures: list[str] = []
    if set(archive) != {"current", "history"}:
        failures.append("archive keys")
    current = archive.get("current")
    if not same_json(current, manifest):
        failures.append("current differs from the manifest")
    history = archive.get("history")
    if not isinstance(history, list) or len(history) < 2:
        failures.append("history missing")
        return failures
    if any(not isinstance(item, dict) for item in history) or not isinstance(current, dict):
        failures.append("history item")
        return failures
    photographed = tuple(
        hashlib.sha256(
            (json.dumps(item, indent=2, sort_keys=True) + "\n").encode("utf-8")
        ).hexdigest()
        for item in history[:2]
    )
    if photographed != PHOTOGRAPH:
        failures.append("photograph")
    sequence = [*history[1:], current]
    # The form is checked on the manifest file too, not only on its copy.
    if any(not manifest_shape(item) for item in (*sequence, manifest)):
        failures.append("manifest shape")
    if any(
        not legal_transition(one, two) for one, two in zip(sequence, sequence[1:], strict=False)
    ):
        failures.append("transition")
    # The seal: the receipt the verification cites is the receipt of that verdict.
    sealed = manifest.get("verification")
    if isinstance(sealed, dict) and _helper().verification_refusal(root, sealed, manifest.get("review")) is not None:
        failures.append("verification receipt")
    if parent is not None:
        failures.extend(_parent_failures(root, parent, history, current))
    return failures


def cited_names(root: Path) -> set[str]:
    """File names the cycle cites.

    The cycle is the manifest and the manifests of the history after its
    first two elements. A step cites a JSON file. An attachment cites a file
    with the extension of its name. Nothing is cited when a file is unreadable.
    """
    helper = _helper()
    manifest = _read_object(root / MANIFEST_REL)
    archive = _read_object(root / ARCHIVE_REL)
    if isinstance(manifest, str) or isinstance(archive, str):
        return set()
    history = archive.get("history")
    if not isinstance(history, list):
        return set()
    names: set[str] = set()
    for document in (manifest, *history[2:]):
        if not isinstance(document, dict):
            continue
        for name, (_, _, digest_key) in STEP_FORM.items():
            step = document.get(name)
            if not isinstance(step, dict):
                continue
            cited = step.get(digest_key)
            if helper.is_digest(cited):
                names.add(f"{cited}.json")
            if name in CAMPAIGN_STEPS:
                names.update(_attached_names(step.get("attachments")))
    return names


def _attached_names(attachments: Any) -> set[str]:
    """File names the attachments of a campaign step cite.

    An entry cites a file only when it is an object with exactly its three
    keys and its lane and name are one of the 21 files of a campaign. Another
    lane, another name or another form cites nothing.
    """
    helper = _helper()
    names: set[str] = set()
    for entry in attachments if isinstance(attachments, list) else []:
        if not isinstance(entry, dict) or set(entry) != {"lane", "name", "sha256"}:
            continue
        lane, label, attached = entry["lane"], entry["name"], entry["sha256"]
        if not helper.is_int(lane) or not isinstance(label, str) or not helper.is_digest(attached):
            continue
        if (lane, label) in helper.REQUIRED_ATTACHMENTS:
            names.add(f"{attached}.{label.rsplit('.', 1)[-1]}")
    return names


def _git_stdout(root: Path, *args: str) -> bytes | None:
    """Stdout of one Git command in root, or None when it fails or does not start."""
    try:
        done = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def listed_paths(root: Path, base_ref: str) -> list[str] | None:
    """Paths that differ from the base commit and untracked paths, as Git names them.

    These are the paths the plan validator checks in ``authorized
    planning-only diff``. None when Git does not give both lists. The base is
    resolved as a commit first: a text Git would read as an option, a tree
    and a file of a commit name no commit. The lists are separated by NUL and
    decoded as strict UTF-8, so a name is never quoted and never split. A
    list that does not end with NUL, or holds an empty name, is not read. A
    renamed file is listed with its old path and with its new path, whatever
    the configuration of Git says about renames.
    """
    helper = _helper()
    named = _git_stdout(
        root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{base_ref}^{{commit}}"
    )
    commit = helper.git_object_id(named)
    if commit is None:
        return None
    names: set[str] = set()
    for arguments in (
        ("diff", "--name-only", "--no-renames", "-z", commit, "--"),
        ("ls-files", "--others", "--exclude-standard", "-z"),
    ):
        listed = _git_stdout(root, *arguments)
        found: list[str] | None = helper.nul_names(listed) if listed is not None else None
        if found is None:
            return None
        names.update(found)
    return sorted(names)


def artefact_refusal(root: Path, relative: str) -> str | None:
    """None when the path is an admitted file of the cycle, else the reason.

    The file is admitted only when its extension is in the list, its size is
    within the ceiling, its name is the sha256 of its bytes and the cycle
    cites that name.
    """
    match = _ARTEFACT_NAME.fullmatch(relative) if isinstance(relative, str) else None
    if match is None:
        return "name"
    if match.group(2) not in ADMITTED_EXTENSIONS:
        return "extension"
    path = root / relative
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            return "absent"
        if info.st_size > CEILING:
            return "size"
        with open(path, "rb") as handle:
            raw = handle.read(CEILING + 1)
    except (OSError, ValueError):
        return "absent"
    if len(raw) > CEILING:
        return "size"
    if hashlib.sha256(raw).hexdigest() != match.group(1):
        return "digest"
    if relative.rsplit("/", 1)[-1] not in cited_names(root):
        return "not cited"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", default=None, help="commit whose history is the prefix")
    args = parser.parse_args(argv)
    failures = projection_failures(Path("."), args.parent)
    print(json.dumps({"failures": failures, "status": "PASS" if not failures else "FAIL"}, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
