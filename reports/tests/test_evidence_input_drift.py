#!/usr/bin/env python3
"""Regression tests for scripts/validate_evidence_input_drift.py.

These tests are hermetic: they build a temporary repository fixture and assert the
validator's fail-closed behaviour (PASS on matching inputs, FAIL on drift or missing
files) without depending on the drift state of the real repository.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "scripts" / "validate_evidence_input_drift.py"

_TASK = "OCOR-DEV-9999"
_CONTENT = b"governed evidence input\n"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_fixture(base: Path, inputs: dict[str, str], tasks: list[str]) -> None:
    (base / "reports" / "development").mkdir(parents=True)
    (base / "reports" / "evidence" / "G9").mkdir(parents=True)
    state = {"completed_evidence_tasks": tasks}
    (base / "reports" / "development" / "EXECUTION_STATE.json").write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    record = {
        "task_id": _TASK,
        "commit": "0" * 40,
        "created_at": "2026-10-01T00:00:00Z",
        "inputs": {"inputs_tree": "0" * 40, **inputs},
    }
    (base / "reports" / "evidence" / "G9" / f"{_TASK}.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _run_validator(base: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), "--root", str(base)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


class EvidenceInputDriftValidatorTests(unittest.TestCase):
    def test_accepts_matching_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "ocor-runtime" / "src").mkdir(parents=True)
            target = base / "ocor-runtime" / "src" / "kernel.py"
            target.write_bytes(_CONTENT)
            _build_fixture(base, {"ocor-runtime/src/kernel.py": _sha256(_CONTENT)}, [_TASK])
            result = _run_validator(base)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual("PASS", json.loads(result.stdout)["status"])

    def test_rejects_drifted_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "module.py"
            target.write_bytes(b"current content")
            _build_fixture(base, {"module.py": _sha256(b"original content")}, [_TASK])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            self.assertEqual("FAIL", payload["status"])
            self.assertIn("module.py", {f["path"] for f in payload["findings"]})

    def test_rejects_missing_input_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _build_fixture(base, {"deleted.py": _sha256(_CONTENT)}, [_TASK])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            findings = payload["findings"]
            self.assertTrue(any(f["path"] == "deleted.py" and f["reason"] == "file missing at HEAD" for f in findings))

    def test_rejects_task_without_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _build_fixture(base, {}, [_TASK, "OCOR-DEV-8888"])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            self.assertTrue(any(f["task_id"] == "OCOR-DEV-8888" for f in payload["findings"]))

    def test_ignores_inputs_tree_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "module.py"
            target.write_bytes(_CONTENT)
            _build_fixture(base, {"module.py": _sha256(_CONTENT)}, [_TASK])
            # Corrupt only the tree-level digest; per-file hash still matches.
            record_path = base / "reports" / "evidence" / "G9" / f"{_TASK}.json"
            record = json.loads(record_path.read_text(encoding="utf-8"))
            record["inputs"]["inputs_tree"] = "f" * 40
            record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            result = _run_validator(base)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual("PASS", json.loads(result.stdout)["status"])



PARENT_SHA = "61b953fdc272f6ecdc4fee336697a701ab3acc7c"
SELECTION_BASE_COMMIT = "05dea9786fecce11d984c613c8f736562bc03c69"
# The registration is read on the range of its own epoch. The archived object
# names that range with the value that ends at HEAD; that value is a name and
# is never evaluated on the repository under control.
REGISTRATION_RANGE = (
    "08962c3c7eaa353f76bd452d8aecaa25a962878f.."
    "63ec8cdbb195dd3be38639ff612351f787aa829f"
)
REGISTRATION_RANGE_NAME = "08962c3c7eaa353f76bd452d8aecaa25a962878f..HEAD"
HISTORICAL_SENTENCE = (
    "Deferred to the post-verify state sync. This unit does not edit "
    "EXECUTION_STATE.json, MODEL_HANDOFF.json, or ITERATION_LOG.md."
)
HISTORICAL_STATUS = "HISTORICAL_AND_FALSE_AT_THIS_HEAD"
FUSEKI_SENTENCE = (
    "The hour, command and both ids are in this record and in loop_status.json. "
    "Transcription into the iteration log waits for the post-verify state sync."
)
REGISTRATION_KEYS = (
    "historical_sentence",
    "historical_sentence_status",
    "range",
    "paths",
    "commits",
)
NEGATION_PHRASES = (
    "does not edit",
    "does not modify",
    "does not change",
    "non modifica",
    "non cambia",
)
DEV_FILE_NAMES = (
    "EXECUTION_STATE.json",
    "MODEL_HANDOFF.json",
    "ITERATION_LOG.md",
)
DEV_PATHS = (
    "reports/development/EXECUTION_STATE.json",
    "reports/development/ITERATION_LOG.md",
    "reports/development/MODEL_HANDOFF.json",
)
RECORD_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
ARTEFACT_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
A1_HEADS = {
    "OCOR-DEV-0005": "OCOR-DEV-0005-requalified-evidence-inputs-a1-c3d0bd1f7deb",
    "OCOR-DEV-0050": "OCOR-DEV-0050-requalified-evidence-inputs-a1-c3d0bd1f7deb",
    "OCOR-DEV-0082": "OCOR-DEV-0082-requalified-evidence-inputs-a1-c3d0bd1f7deb",
}
PIN_CREATED = "2026-12-02T02:47:10Z"
UNSEALED_PATHS = (
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0066.json",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0066.json",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0066.json",
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0066-repair4.json",
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0066-repair4.log",
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0066-repair4.trace",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0066-repair4.json",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0066-repair4.log",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0066-repair4.trace",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0066-repair4.json",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0066-repair4.log",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0066-repair4.trace",
)
PUBLISHED_JSON_BLOBS = {
    "7c1a75f3f2d7ae78e1ebd5fd10fe3c7624d1ddb3b77fae5a51cf9f783c3cb83a": 9145,
    "8b377c40d4755e89b1699fd6a66a1887af04f2260e1b83418488403d74db554a": 9034,
    "33c2ee680865b09fa2e190f800b91303ec34834ac90f73fb992e66dd128610f4": 9027,
    "814b7aad13192b906a8a857e1357e0f1c7aaa26a148eb75089c6b759d3455552": 9038,
    "4f1adbdde6b95b477ef027c6f889441f932173626bab83a50b1816c7660f040b": 9113,
    "82eb13e4458cfc0bed9f7f050ee9e3e7596fbc591150228f63bd380e48388439": 9020,
    "f3622bc9a9d0664a299b8142cbe9a1737cb579fbd1e8214331e9904669991021": 9097,
}
INDEX_KEYS = (
    "campo",
    "tipo",
    "percorso_del_blob",
    "estensione_originale",
    "dimensione",
    "sha256",
)
CHANGED_INPUTS = {
    "scripts/validate_evidence_input_drift.py",
    "reports/tests/test_evidence_input_drift.py",
    "scripts/validate_ocor_development_plan.py",
    "reports/planning/OCOR_PLAN_RUN_STATE.json",
    RECORD_REL,
}


def _historical_body(document: dict[str, object]) -> dict[str, object]:
    """Return the archived record when the file is the current-cycle projection."""
    current = document.get("current")
    history = document.get("history")
    if isinstance(current, dict) and isinstance(history, list) and history:
        archived = history[0]
        if isinstance(archived, dict):
            return archived
    return document


def _load_validator() -> object:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "validate_evidence_input_drift_under_test", VALIDATOR
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("validator module spec missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(
    cwd: Path,
    *args: str,
    check: bool = True,
    input_bytes: bytes | None = None,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        input=input_bytes,
        capture_output=True,
        check=check,
    )


def _git_env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    env["GIT_AUTHOR_NAME"] = "ocor test"
    env["GIT_AUTHOR_EMAIL"] = "ocor-test@example.com"
    env["GIT_COMMITTER_NAME"] = "ocor test"
    env["GIT_COMMITTER_EMAIL"] = "ocor-test@example.com"
    return env


def _init_repo(base: Path) -> None:
    _git(base, "init", "-q")
    _git(base, "config", "user.email", "ocor-test@example.com")
    _git(base, "config", "user.name", "ocor test")
    dev = base / "reports" / "development"
    dev.mkdir(parents=True)
    (dev / "EXECUTION_STATE.json").write_text(
        json.dumps({"completed_evidence_tasks": []}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _git(base, "add", ".")
    _git(base, "commit", "-q", "-m", "state")


def _point_origin_main(base: Path) -> None:
    _git(base, "update-ref", "refs/remotes/origin/main", "HEAD")


def _bind_registration_range(repo: Path) -> None:
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "ocor-test@example.com")
    _git(repo, "config", "user.name", "ocor test")
    for sha in (
        "08962c3c7eaa353f76bd452d8aecaa25a962878f",
        "2efbe2bbe1ce6d4598c22f58e49edd9586792fda",
    ):
        fetch = _git(
            repo,
            "fetch",
            "--depth=1",
            "--no-tags",
            str(ROOT),
            sha,
            check=False,
        )
        if fetch.returncode != 0:
            raise RuntimeError(fetch.stderr.decode())
    _git(repo, "update-ref", "HEAD", "2efbe2bbe1ce6d4598c22f58e49edd9586792fda")
    _git(
        repo,
        "update-ref",
        "refs/remotes/origin/main",
        "2efbe2bbe1ce6d4598c22f58e49edd9586792fda",
    )


def _write_assurance_shape(repo: Path, payload: object) -> None:
    path = repo / "reports" / "assurance" / "shape.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _write_record(
    path: Path,
    *,
    task: str,
    ident: str,
    created: str,
    supersedes: str | None,
) -> None:
    payload: dict[str, str] = {
        "created_at": created,
        "record_id": ident,
        "task_id": task,
    }
    if supersedes is not None:
        payload["supersedes"] = supersedes
    path.write_text(json.dumps(payload), encoding="utf-8")


def _require_pin(test: unittest.TestCase, module: object) -> None:
    if not hasattr(module, "SELECTION_BASE_HEADS"):
        test.fail("SELECTION_BASE_HEADS missing")


def git_registration_paths(
    root: Path, revision_range: str = REGISTRATION_RANGE
) -> list[str] | None:
    result = subprocess.run(
        ["git", "diff", "--name-only", revision_range, "--", *DEV_PATHS],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line]


def git_registration_commits(
    root: Path, revision_range: str = REGISTRATION_RANGE
) -> list[str] | None:
    result = subprocess.run(
        ["git", "log", "--format=%H", revision_range, "--", *DEV_PATHS],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line]


def _origin_main_resolves(root: Path) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "origin/main"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def _blob_matches(root: Path, rel: str, raw: bytes) -> bool:
    result = subprocess.run(
        ["git", "cat-file", "blob", f"origin/main:{rel}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout == raw


def _walk_strings(value: object) -> list[str]:
    found: list[str] = []
    if isinstance(value, str):
        found.append(value)
    elif isinstance(value, dict):
        for item in value.values():
            found.extend(_walk_strings(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_walk_strings(item))
    return found


def _is_free_sentence(value: str) -> bool:
    if value == HISTORICAL_SENTENCE:
        return False
    if value == HISTORICAL_STATUS or value in (REGISTRATION_RANGE, REGISTRATION_RANGE_NAME):
        return False
    return any(character.isspace() for character in value)


def registration_object_failures(
    root: Path, registration: object, revision_range: str = REGISTRATION_RANGE
) -> list[str]:
    """Return failures for one ``execution_state_registration`` value.

    ``revision_range`` is the range the lists are read on. The object always
    carries the name of the range, never the range that is evaluated.
    """
    if not _origin_main_resolves(root):
        return ["origin/main unresolved"]
    paths = git_registration_paths(root, revision_range)
    commits = git_registration_commits(root, revision_range)
    if paths is None or commits is None:
        return ["range unresolved"]
    if not isinstance(registration, dict):
        return ["registration is not an object"]
    failures: list[str] = []
    if set(registration) != set(REGISTRATION_KEYS):
        failures.append("keys")
    if registration.get("historical_sentence") != HISTORICAL_SENTENCE:
        failures.append("historical_sentence")
    if registration.get("historical_sentence_status") != HISTORICAL_STATUS:
        failures.append("historical_sentence_status")
    if registration.get("range") != REGISTRATION_RANGE_NAME:
        failures.append("range")
    for key, value in registration.items():
        if key == "historical_sentence":
            continue
        if value == HISTORICAL_SENTENCE:
            failures.append("historical sentence outside its field")
        if isinstance(value, str) and _is_free_sentence(value):
            failures.append(f"free sentence:{key}")
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str) and _is_free_sentence(item):
                    failures.append(f"free sentence:{key}")
    if not paths:
        failures.append("paths empty")
    elif registration.get("paths") != paths:
        failures.append("paths")
    if not commits:
        failures.append("commits empty")
    elif registration.get("commits") != commits:
        failures.append("commits")
    return failures


def _active_dev_names(
    root: Path, revision_range: str = REGISTRATION_RANGE
) -> list[str] | None:
    diff = subprocess.run(
        ["git", "diff", "--name-only", revision_range],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if diff.returncode != 0:
        return None
    changed = set(diff.stdout.splitlines())
    return [name for name, rel in zip(DEV_FILE_NAMES, DEV_PATHS, strict=True) if rel in changed]


def negation_failures_in_value(value: object, active_names: list[str]) -> list[str]:
    failures: list[str] = []
    for text in _walk_strings(value):
        if text == HISTORICAL_SENTENCE:
            continue
        folded = text.casefold()
        if not any(phrase.casefold() in folded for phrase in NEGATION_PHRASES):
            continue
        for name in active_names:
            if name.casefold() in folded:
                failures.append("negation")
                return failures
    return failures


def document_control_failures(
    root: Path, document: dict[str, object], revision_range: str = REGISTRATION_RANGE
) -> list[str]:
    """Control one assurance document against git at ``root``."""
    if not _origin_main_resolves(root):
        return ["origin/main unresolved"]
    active = _active_dev_names(root, revision_range)
    if active is None:
        return ["range unresolved"]
    failures: list[str] = []
    targets: list[dict[str, object]] = [document]
    history = document.get("history")
    if isinstance(history, list):
        targets.extend(item for item in history if isinstance(item, dict))
    seen: set[int] = set()
    for item in targets:
        registration = item.get("execution_state_registration")
        if not isinstance(registration, dict):
            continue
        identity = id(registration)
        if identity in seen:
            continue
        seen.add(identity)
        failures.extend(registration_object_failures(root, registration, revision_range))
    failures.extend(negation_failures_in_value(document, active))
    return failures


def assurance_tree_control_failures(
    root: Path, revision_range: str = REGISTRATION_RANGE
) -> list[str]:
    """Recalculate the registration lists and scan differing assurance JSON."""
    if not _origin_main_resolves(root):
        return ["origin/main unresolved"]
    active = _active_dev_names(root, revision_range)
    if active is None:
        return ["range unresolved"]
    assurance = root / "reports" / "assurance"
    if not assurance.is_dir():
        return []
    failures: list[str] = []
    for path in sorted(assurance.rglob("*.json")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if _blob_matches(root, rel, raw):
            continue
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            failures.append(f"unreadable:{rel}")
            continue
        if isinstance(document, dict):
            failures.extend(document_control_failures(root, document, revision_range))
        elif isinstance(document, list) or isinstance(document, str):
            failures.extend(negation_failures_in_value(document, active))
        else:
            failures.append("root type")
    return failures


def _matching_registration(
    root: Path, revision_range: str = REGISTRATION_RANGE
) -> dict[str, object]:
    paths = git_registration_paths(root, revision_range)
    commits = git_registration_commits(root, revision_range)
    if paths is None or commits is None:
        raise RuntimeError("range unresolved")
    return {
        "historical_sentence": HISTORICAL_SENTENCE,
        "historical_sentence_status": HISTORICAL_STATUS,
        "range": REGISTRATION_RANGE_NAME,
        "paths": paths,
        "commits": commits,
    }


def _finding_paths(stdout: str) -> set[str]:
    payload = json.loads(stdout)
    return {str(item.get("path")) for item in payload.get("findings", [])}


class SelectionPinTests(unittest.TestCase):
    def test_unfiltered_selects_newest_non_superseded(self) -> None:
        module = _load_validator()
        function = getattr(module, "select_most_recent_unfiltered", None)
        if function is None:
            self.fail("select_most_recent_unfiltered missing")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older = base / "older.json"
            newer = base / "newer.json"
            _write_record(
                older,
                task="OCOR-DEV-0005",
                ident="OLDER",
                created="2026-11-15T07:51:15Z",
                supersedes=None,
            )
            _write_record(
                newer,
                task="OCOR-DEV-0005",
                ident="NEWER",
                created="2026-12-02T12:06:50Z",
                supersedes="OLDER",
            )
            self.assertEqual(newer, function([older, newer]))

    def test_lateral_chain_does_not_move_pinned_head(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {"OCOR-DEV-0005": "PIN-ID"}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin = base / "pin.json"
            lateral = base / "lateral.json"
            _write_record(
                pin,
                task="OCOR-DEV-0005",
                ident="PIN-ID",
                created=PIN_CREATED,
                supersedes="OLDER",
            )
            self.assertEqual(pin, module.select_most_recent([pin]))  # type: ignore[attr-defined]
            _write_record(
                lateral,
                task="OCOR-DEV-0005",
                ident="LATERAL",
                created="2026-12-03T00:00:00Z",
                supersedes="SOME-OTHER-ID",
            )
            chosen = module.select_most_recent([pin, lateral])  # type: ignore[attr-defined]
            self.assertEqual(pin, chosen)

    def test_older_supersede_does_not_move_pinned_head(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {"OCOR-DEV-0005": "PIN-ID"}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin = base / "pin.json"
            older = base / "older.json"
            _write_record(
                pin,
                task="OCOR-DEV-0005",
                ident="PIN-ID",
                created=PIN_CREATED,
                supersedes="BASE",
            )
            _write_record(
                older,
                task="OCOR-DEV-0005",
                ident="OLDER",
                created="2026-11-15T07:51:15Z",
                supersedes="PIN-ID",
            )
            chosen = module.select_most_recent([pin, older])  # type: ignore[attr-defined]
            self.assertEqual(pin, chosen)

    def test_strict_successor_moves_pinned_head(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {"OCOR-DEV-0005": "PIN-ID"}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin = base / "pin.json"
            successor = base / "successor.json"
            lateral = base / "lateral.json"
            _write_record(
                pin,
                task="OCOR-DEV-0005",
                ident="PIN-ID",
                created=PIN_CREATED,
                supersedes="BASE",
            )
            _write_record(
                successor,
                task="OCOR-DEV-0005",
                ident="SUCCESSOR",
                created="2026-12-02T12:06:50Z",
                supersedes="PIN-ID",
            )
            _write_record(
                lateral,
                task="OCOR-DEV-0005",
                ident="LATERAL",
                created="2026-12-03T00:00:00Z",
                supersedes="SOME-OTHER-ID",
            )
            chosen = module.select_most_recent([pin, successor, lateral])  # type: ignore[attr-defined]
            self.assertEqual(successor, chosen)

    def test_two_valid_successors_raise(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {"OCOR-DEV-0005": "PIN-ID"}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin = base / "pin.json"
            first = base / "first.json"
            second = base / "second.json"
            _write_record(
                pin,
                task="OCOR-DEV-0005",
                ident="PIN-ID",
                created=PIN_CREATED,
                supersedes="BASE",
            )
            _write_record(
                first,
                task="OCOR-DEV-0005",
                ident="FIRST",
                created="2026-12-02T12:06:50Z",
                supersedes="PIN-ID",
            )
            _write_record(
                second,
                task="OCOR-DEV-0005",
                ident="SECOND",
                created="2026-12-03T00:00:00Z",
                supersedes="PIN-ID",
            )
            with self.assertRaises(ValueError) as caught:
                module.select_most_recent([pin, first, second])  # type: ignore[attr-defined]
            self.assertEqual("more than one valid successor", str(caught.exception))

    def test_task_absent_from_pin_raises_selection_base_missing(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = base / "first.json"
            second = base / "second.json"
            _write_record(
                first,
                task="OCOR-DEV-0005",
                ident="FIRST",
                created=PIN_CREATED,
                supersedes=None,
            )
            _write_record(
                second,
                task="OCOR-DEV-0005",
                ident="SECOND",
                created="2026-12-03T00:00:00Z",
                supersedes="FIRST",
            )
            with self.assertRaises(ValueError) as caught:
                module.select_most_recent([first, second])  # type: ignore[attr-defined]
            self.assertIn("selection base missing", str(caught.exception))

    def test_absent_pin_record_raises(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        module.SELECTION_BASE_HEADS = {"OCOR-DEV-0005": "PIN-ID"}  # type: ignore[attr-defined]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = base / "first.json"
            second = base / "second.json"
            _write_record(
                first,
                task="OCOR-DEV-0005",
                ident="FIRST",
                created=PIN_CREATED,
                supersedes=None,
            )
            _write_record(
                second,
                task="OCOR-DEV-0005",
                ident="SECOND",
                created="2026-12-03T00:00:00Z",
                supersedes="FIRST",
            )
            with self.assertRaises(ValueError) as caught:
                module.select_most_recent([first, second])  # type: ignore[attr-defined]
            self.assertEqual("selection base record absent", str(caught.exception))

    def test_candidate_heads_are_a1_and_do_not_read_changed_paths(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        records = module.discover_records(ROOT / "reports" / "evidence")  # type: ignore[attr-defined]
        for task, ident in A1_HEADS.items():
            chosen = module.select_most_recent(records[task])  # type: ignore[attr-defined]
            data = json.loads(chosen.read_text(encoding="utf-8"))
            self.assertEqual(ident, data.get("record_id"))
            self.assertFalse(set(data.get("inputs", {})) & CHANGED_INPUTS)


class AssurancePrefixGateTests(unittest.TestCase):
    def test_exempt_sha_json_passes_and_index_with_home_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            artefacts = base / ARTEFACT_REL
            artefacts.mkdir(parents=True)
            payload = json.dumps({"note": "/home/example"}).encode()
            digest = hashlib.sha256(payload).hexdigest()
            (artefacts / f"{digest}.json").write_bytes(payload)
            index = artefacts / "index.json"
            index.write_text(json.dumps({"citazioni": ["/home/example"]}), encoding="utf-8")
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
            paths = _finding_paths(result.stdout)
            self.assertIn(f"{ARTEFACT_REL}/index.json", paths)
            self.assertNotIn(f"{ARTEFACT_REL}/{digest}.json", paths)

    def test_hex_name_that_is_not_content_sha256_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            artefacts = base / ARTEFACT_REL
            artefacts.mkdir(parents=True)
            payload = json.dumps({"note": "/tmp/example"}).encode()
            fake = "ab" * 32
            self.assertNotEqual(fake, hashlib.sha256(payload).hexdigest())
            rel = f"{ARTEFACT_REL}/{fake}.json"
            (base / rel).write_bytes(payload)
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(rel, _finding_paths(result.stdout))

    def test_published_home_path_stays_green_and_new_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            published = base / "reports" / "assurance" / "published.json"
            published.parent.mkdir(parents=True)
            published.write_text(json.dumps({"note": "/home/published"}), encoding="utf-8")
            _git(base, "add", ".")
            _git(base, "commit", "-q", "-m", "publish")
            _point_origin_main(base)
            fresh = base / "reports" / "assurance" / "fresh.json"
            fresh.write_text(json.dumps({"note": "/home/fresh"}), encoding="utf-8")
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
            paths = _finding_paths(result.stdout)
            self.assertIn("reports/assurance/fresh.json", paths)
            self.assertNotIn("reports/assurance/published.json", paths)

    def test_unresolved_origin_main_reports_assurance_base_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            note = base / "reports" / "assurance" / "note.json"
            note.parent.mkdir(parents=True)
            note.write_text(json.dumps({"note": "no workstation prefix"}), encoding="utf-8")
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("assurance base unavailable", result.stdout)


class RegistrationControlTests(unittest.TestCase):
    def test_parent_record_fails_control(self) -> None:
        raw = subprocess.check_output(
            ["git", "show", f"{PARENT_SHA}:{RECORD_REL}"],
            cwd=ROOT,
        )
        document = json.loads(raw.decode("utf-8"))
        failures = document_control_failures(ROOT, document)
        self.assertTrue(failures)

    def test_lists_follow_git_and_later_commit_is_stale_until_recalculated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _git(repo, "init", "-q")
            _git(repo, "config", "user.email", "ocor-test@example.com")
            _git(repo, "config", "user.name", "ocor test")
            fetch = _git(
                repo,
                "fetch",
                "--depth=50",
                "--no-tags",
                str(ROOT),
                PARENT_SHA,
                check=False,
            )
            self.assertEqual(0, fetch.returncode, fetch.stderr.decode())
            _git(repo, "update-ref", "HEAD", PARENT_SHA)
            _git(repo, "update-ref", "refs/remotes/origin/main", PARENT_SHA)
            # This fixture has no commit of the registration epoch: the mechanism is
            # exercised on the range that ends at the fixture head.
            fixture_range = REGISTRATION_RANGE_NAME
            registration = _matching_registration(repo, fixture_range)
            self.assertEqual([], registration_object_failures(repo, registration, fixture_range))
            stale = dict(registration)
            stale["commits"] = list(registration["commits"])[1:]  # type: ignore[index]
            self.assertIn("commits", registration_object_failures(repo, stale, fixture_range))
            prose = dict(registration)
            prose["note"] = "this unit does not edit ITERATION_LOG.md"
            self.assertTrue(registration_object_failures(repo, prose, fixture_range))
            raw = _git(
                repo,
                "cat-file",
                "blob",
                f"{PARENT_SHA}:reports/development/EXECUTION_STATE.json",
            ).stdout
            blob = subprocess.check_output(
                ["git", "hash-object", "-w", "--stdin"],
                cwd=repo,
                input=raw + b"\n",
            ).decode().strip()
            _git(repo, "read-tree", PARENT_SHA)
            _git(
                repo,
                "update-index",
                "--cacheinfo",
                f"100644,{blob},reports/development/EXECUTION_STATE.json",
            )
            tree = _git(repo, "write-tree").stdout.decode().strip()
            commit = subprocess.check_output(
                ["git", "commit-tree", tree, "-p", PARENT_SHA, "-m", "touch state"],
                cwd=repo,
                env=_git_env(),
            ).decode().strip()
            _git(repo, "update-ref", "HEAD", commit)
            self.assertIn("commits", registration_object_failures(repo, registration, fixture_range))
            refreshed = _matching_registration(repo, fixture_range)
            self.assertEqual(refreshed["commits"][0], commit)  # type: ignore[index]
            self.assertEqual([], registration_object_failures(repo, refreshed, fixture_range))
            assurance = repo / "reports" / "assurance"
            assurance.mkdir(parents=True)
            bad = {
                "execution_state_registration": refreshed,
                "note": "this unit does not edit ITERATION_LOG.md",
            }
            (assurance / "extra.json").write_text(json.dumps(bad), encoding="utf-8")
            self.assertTrue(assurance_tree_control_failures(repo, fixture_range))
            bad["note"] = "transcription waits for the post-verify state sync"
            (assurance / "extra.json").write_text(json.dumps(bad), encoding="utf-8")
            self.assertEqual([], assurance_tree_control_failures(repo, fixture_range))
            _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
            self.assertTrue(assurance_tree_control_failures(repo, fixture_range))

    def test_non_object_assurance_roots_scan_or_fail_closed(self) -> None:
        note = "The unit DOES NOT MODIFY iteration_log.md."
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _bind_registration_range(repo)
            fixture_range = REGISTRATION_RANGE_NAME
            paths = git_registration_paths(repo, fixture_range)
            self.assertIsNotNone(paths)
            self.assertIn("reports/development/ITERATION_LOG.md", paths)
            cases: tuple[tuple[object, str], ...] = (
                ({"note": note}, "negation"),
                ([note], "negation"),
                (note, "negation"),
                (1, "root type"),
                (True, "root type"),
                (False, "root type"),
                (None, "root type"),
            )
            for payload, fragment in cases:
                _write_assurance_shape(repo, payload)
                failures = assurance_tree_control_failures(repo, fixture_range)
                self.assertTrue(
                    any(fragment in item for item in failures),
                    (type(payload).__name__, failures),
                )
                if not isinstance(payload, dict):
                    self.assertNotIn("registration is not an object", failures)
                    self.assertFalse(any(item == "keys" for item in failures))

    def test_unresolved_range_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            registration = {
                "historical_sentence": HISTORICAL_SENTENCE,
                "historical_sentence_status": HISTORICAL_STATUS,
                "range": REGISTRATION_RANGE_NAME,
                "paths": list(DEV_PATHS),
                "commits": [PARENT_SHA],
            }
            failures = registration_object_failures(base, registration)
            self.assertIn("range unresolved", failures)

    def test_working_tree_record_passes_control(self) -> None:
        document = json.loads((ROOT / RECORD_REL).read_text(encoding="utf-8"))
        archived = _historical_body(document)
        self.assertEqual([], assurance_tree_control_failures(ROOT))
        self.assertEqual([], document_control_failures(ROOT, document))
        self.assertEqual(FUSEKI_SENTENCE, archived["fuseki_label_restore"]["iteration_log"])
        sentence = archived["fuseki_label_restore"]["iteration_log"]
        for name in DEV_FILE_NAMES:
            self.assertNotIn(name, sentence)
        for phrase in NEGATION_PHRASES:
            self.assertNotIn(phrase, sentence.casefold())
        text = (ROOT / RECORD_REL).read_text(encoding="utf-8")
        self.assertNotIn("/home/", text)
        self.assertNotIn("/tmp/", text)

    def test_deposit_index_and_drift_are_green(self) -> None:
        module = _load_validator()
        _require_pin(self, module)
        self.assertEqual(
            SELECTION_BASE_COMMIT,
            getattr(module, "SELECTION_BASE_COMMIT", None),
        )
        import re

        artefacts = ROOT / ARTEFACT_REL
        self.assertTrue(artefacts.is_dir(), ARTEFACT_REL)
        blobs = [
            path
            for path in artefacts.iterdir()
            if re.fullmatch(r"[0-9a-f]{64}\..+", path.name)
        ]
        self.assertEqual(45, len(blobs))
        self.assertEqual(196990, sum(path.stat().st_size for path in blobs))
        for path in blobs:
            stem = path.name.split(".", 1)[0]
            self.assertEqual(stem, hashlib.sha256(path.read_bytes()).hexdigest())
        for digest, size in PUBLISHED_JSON_BLOBS.items():
            blob = artefacts / f"{digest}.json"
            self.assertEqual(size, blob.stat().st_size)
            self.assertIn(b"/home/", blob.read_bytes())
        index = json.loads((artefacts / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(["citazioni"], list(index))
        citations = index["citazioni"]
        self.assertEqual(45, len(citations))
        for item in citations:
            self.assertEqual(list(INDEX_KEYS), list(item))
        unavailable = json.loads((artefacts / "unavailable.json").read_text(encoding="utf-8"))
        self.assertEqual({"rows": []}, unavailable)
        index_text = (artefacts / "index.json").read_text(encoding="utf-8")
        self.assertNotIn("/home/", index_text)
        self.assertNotIn("/tmp/", index_text)
        record = _historical_body(json.loads((ROOT / RECORD_REL).read_text(encoding="utf-8")))
        rows = record["unsealed_candidate_disposition"]
        self.assertEqual(list(UNSEALED_PATHS), [row["path"] for row in rows])
        for row in rows:
            self.assertEqual("NOT_CURRENT_HEAD", row["effect"])
            self.assertEqual("UNCHANGED", row["bytes"])
            self.assertEqual("NOT_REWRITTEN", row["supersedes_field"])
            self.assertIs(False, row["files_removed"])
            self.assertIs(True, row["remains_after_merge"])
            self.assertEqual(
                subprocess.check_output(["git", "show", f"{PARENT_SHA}:{row['path']}"], cwd=ROOT),
                (ROOT / row["path"]).read_bytes(),
            )
        result = _run_validator(ROOT)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("PASS", json.loads(result.stdout)["status"])


REGISTRATION_EPOCH_RANGE = (
    "08962c3c7eaa353f76bd452d8aecaa25a962878f.."
    "63ec8cdbb195dd3be38639ff612351f787aa829f"
)
ARCHIVED_RANGE_NAME = "08962c3c7eaa353f76bd452d8aecaa25a962878f..HEAD"
REGISTERED_COMMITS = (
    "61b953fdc272f6ecdc4fee336697a701ab3acc7c",
    "670656274cbb85fe72759fb8a308676f21772060",
    "31068902fbc75ba1347ff441646b1651ef0c3518",
)


def _archived_registration() -> dict[str, object]:
    document = json.loads((ROOT / RECORD_REL).read_text(encoding="utf-8"))
    registration = _historical_body(document)["execution_state_registration"]
    assert isinstance(registration, dict)
    return json.loads(json.dumps(registration))


def _oracle_range_lists(repo: Path) -> tuple[list[str], list[str]]:
    """Paths and commits of the closed registration range, read from Git here."""
    paths = subprocess.check_output(
        ["git", "diff", "--name-only", REGISTRATION_EPOCH_RANGE, "--", *DEV_PATHS],
        cwd=repo,
        text=True,
    ).splitlines()
    commits = subprocess.check_output(
        ["git", "log", "--format=%H", REGISTRATION_EPOCH_RANGE, "--", *DEV_PATHS],
        cwd=repo,
        text=True,
    ).splitlines()
    return paths, commits


def _repo_with_a_later_state_commit(repo: Path) -> str:
    """A repository that sees every object of ROOT and has one more state commit.

    The new commit is a child of the current head of ROOT and changes one of
    the three state files. Nothing is written in ROOT.
    """
    common = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=ROOT,
        text=True,
    ).strip()
    parent = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "ocor-test@example.com")
    _git(repo, "config", "user.name", "ocor test")
    alternates = repo / ".git" / "objects" / "info" / "alternates"
    alternates.write_text(str(Path(common) / "objects") + "\n", encoding="utf-8")
    raw = _git(
        repo,
        "cat-file",
        "blob",
        f"{parent}:reports/development/EXECUTION_STATE.json",
    ).stdout
    blob = subprocess.check_output(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=repo,
        input=raw + b"\n",
    ).decode().strip()
    _git(repo, "read-tree", parent)
    _git(
        repo,
        "update-index",
        "--cacheinfo",
        f"100644,{blob},reports/development/EXECUTION_STATE.json",
    )
    tree = _git(repo, "write-tree").stdout.decode().strip()
    commit = subprocess.check_output(
        ["git", "commit-tree", tree, "-p", parent, "-m", "later state commit"],
        cwd=repo,
        env=_git_env(),
    ).decode().strip()
    _git(repo, "update-ref", "HEAD", commit)
    _git(repo, "update-ref", "refs/remotes/origin/main", commit)
    return commit


class RegistrationEpochTests(unittest.TestCase):
    """Option G1 of OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06).

    The archived registration is read on the range of its own epoch. The
    value written in the archived object, which ends at HEAD, is the name
    of that range. A later commit on a state file does not move the lists.
    """

    def test_registration_lists_are_those_of_the_closed_range(self) -> None:
        paths, commits = _oracle_range_lists(ROOT)
        self.assertEqual(list(DEV_PATHS), paths)
        self.assertEqual(list(REGISTERED_COMMITS), commits)
        self.assertEqual(paths, git_registration_paths(ROOT))
        self.assertEqual(commits, git_registration_commits(ROOT))

    def test_archived_registration_passes_at_this_head(self) -> None:
        registration = _archived_registration()
        self.assertEqual(ARCHIVED_RANGE_NAME, registration["range"])
        self.assertEqual(list(REGISTERED_COMMITS), registration["commits"])
        self.assertEqual(list(DEV_PATHS), registration["paths"])
        self.assertEqual([], registration_object_failures(ROOT, registration))

    def test_altered_archived_lists_fail_with_their_own_reason(self) -> None:
        cases: tuple[tuple[str, object, list[str]], ...] = (
            ("commits", list(REGISTERED_COMMITS[1:]), ["commits"]),
            ("commits", list(reversed(REGISTERED_COMMITS)), ["commits"]),
            ("commits", [*REGISTERED_COMMITS, REGISTERED_COMMITS[0]], ["commits"]),
            ("paths", list(DEV_PATHS[:2]), ["paths"]),
            ("paths", list(reversed(DEV_PATHS)), ["paths"]),
            ("range", REGISTRATION_EPOCH_RANGE, ["range"]),
            ("range", "08962c3c7eaa353f76bd452d8aecaa25a962878f..origin/main", ["range"]),
        )
        for key, value, expected in cases:
            with self.subTest(key=key, value=value):
                registration = _archived_registration()
                registration[key] = value
                self.assertEqual(
                    expected, registration_object_failures(ROOT, registration)
                )

    def test_a_later_state_commit_does_not_move_the_registration(self) -> None:
        registration = _archived_registration()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            later = _repo_with_a_later_state_commit(repo)
            newest = subprocess.check_output(
                ["git", "log", "-1", "--format=%H", "--", *DEV_PATHS],
                cwd=repo,
                text=True,
            ).strip()
            self.assertEqual(later, newest)
            self.assertEqual(
                (list(DEV_PATHS), list(REGISTERED_COMMITS)),
                _oracle_range_lists(repo),
            )
            self.assertEqual([], registration_object_failures(repo, registration))
            stale = dict(registration)
            stale["commits"] = [later, *REGISTERED_COMMITS]
            self.assertEqual(
                ["commits"], registration_object_failures(repo, stale)
            )


_SCAN_RECORD = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
_SCAN_CITATION_KEY = "cycle5_p2_scans"
_SCAN_CHECK_KEYS = (
    "boundary_digests",
    "complete_normative_records",
    "finite_numbers",
    "processes_and_resources",
    "strict_decoding",
    "types_before_conversions",
)
_SCAN_SOURCES = {
    "scripts/classify_pull_request_ci_route.py": "def route() -> None:\n    return None\n",
    "scripts/run_state_only_ci_path.py": "def run() -> None:\n    return None\n",
    "scripts/validate_decision_request_format.py": "def validate() -> None:\n    return None\n",
    "scripts/validate_evidence_input_drift.py": "def validate_drift() -> None:\n    return None\n",
    "reports/tests/conftest.py": "def helper() -> None:\n    return None\n",
}


def _git_text(repo: Path, *args: str) -> str:
    return _git(repo, *args).stdout.decode()


def _head(repo: Path) -> str:
    return _git_text(repo, "rev-parse", "HEAD").strip()


def _commit_paths(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _head(repo)


def _show_bytes(repo: Path, spec: str) -> bytes:
    return _git(repo, "show", spec).stdout


def _scan_table_counts(document: dict[str, object]) -> tuple[int, int]:
    self_check = document["self_check"]
    if not isinstance(self_check, dict):
        raise AssertionError("self_check is not an object")
    table = self_check["table"]
    if not isinstance(table, list):
        raise AssertionError("self_check.table is not a list")
    cells = 0
    for row in table:
        if not isinstance(row, dict):
            raise AssertionError("table row is not an object")
        checks = row["checks"]
        if not isinstance(checks, dict):
            raise AssertionError("checks is not an object")
        cells += len(checks)
    return len(table), cells


def scan_binding_citation_errors(repo: Path, scanned: str, later: str) -> list[str]:
    """Read the commit after S and compare it with git show of S."""

    errors: list[str] = []
    scanned_doc = json.loads(_show_bytes(repo, f"{scanned}:{_SCAN_RECORD}"))
    later_doc = json.loads(_show_bytes(repo, f"{later}:{_SCAN_RECORD}"))
    if not isinstance(scanned_doc, dict) or not isinstance(later_doc, dict):
        return ["record is not an object"]
    if _SCAN_CITATION_KEY in scanned_doc:
        errors.append("citation is inside S")
    citation = later_doc.get(_SCAN_CITATION_KEY)
    if not isinstance(citation, dict):
        errors.append("citation missing")
        return errors
    rows, cells = _scan_table_counts(scanned_doc)
    if later_doc.get("self_check") != scanned_doc.get("self_check"):
        errors.append("later commit changes rows or cells relative to git show of S")
    if citation.get("rows") != rows or citation.get("cells") != cells:
        errors.append("cited row or cell count differs from git show of S")
    names = {
        "cell_scan": "scans/cell.stdout",
        "path_inventory": "scans/path.stdout",
        "roles_scan": "scans/roles.stdout",
    }
    for name, rel in names.items():
        item = citation.get(name)
        if not isinstance(item, dict):
            errors.append(f"{name} citation missing")
            continue
        if item.get("scanned_head") != scanned:
            errors.append(f"{name} scanned_head differs from S")
        deposited = _show_bytes(repo, f"{later}:{rel}")
        if _sha256(deposited) != item.get("stdout_sha256"):
            errors.append(f"{name} deposited stdout hash differs")
    return errors


class ScanBindingProofTests(unittest.TestCase):
    def test_temporary_commit_s_binds_scans_before_the_citation(self) -> None:
        scripts = (
            ROOT / "scripts" / "rem0066_legacy_scan_cell.py",
            ROOT / "scripts" / "rem0066_legacy_scan_path.py",
            ROOT / "scripts" / "rem0066_legacy_scan_roles.py",
        )
        for script in scripts:
            self.assertTrue(script.is_file(), str(script))
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _git(repo, "init", "-q")
            _git(repo, "config", "user.email", "ocor-test@example.com")
            _git(repo, "config", "user.name", "ocor test")
            for rel, body in _SCAN_SOURCES.items():
                path = repo / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            fixture = repo / "tests" / "test_fixture.py"
            fixture.parent.mkdir(parents=True, exist_ok=True)
            fixture.write_text("def test_ok() -> None:\n    assert True\n", encoding="utf-8")
            base = _commit_paths(repo, "base")
            (repo / "notes.txt").write_text("noted\n", encoding="utf-8")
            execution = _commit_paths(repo, "execution")
            record = _binding_record(base, execution)
            record_path = repo / _SCAN_RECORD
            record_path.parent.mkdir(parents=True, exist_ok=True)
            record_path.write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            scanned = _commit_paths(repo, "S")
            shown = json.loads(_show_bytes(repo, f"{scanned}:{_SCAN_RECORD}"))
            self.assertNotIn(_SCAN_CITATION_KEY, shown)
            outcome = repo / "outcome.json"
            outcome.write_text(
                json.dumps(_binding_outcome(), indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            stdout = {
                "cell_scan": _run_scan(scripts[0], repo),
                "path_inventory": _run_scan(scripts[1], repo),
                "roles_scan": _run_scan(scripts[2], repo, "--outcome", str(outcome)),
            }
            for name, payload in stdout.items():
                self.assertEqual("PASS", json.loads(payload)["status"], name)
            rows, cells = _scan_table_counts(shown)
            citation = {
                "cells": cells,
                "rows": rows,
                "cell_scan": {
                    "scanned_head": scanned,
                    "stdout_sha256": _sha256(stdout["cell_scan"]),
                },
                "path_inventory": {
                    "scanned_head": scanned,
                    "stdout_sha256": _sha256(stdout["path_inventory"]),
                },
                "roles_scan": {
                    "scanned_head": scanned,
                    "stdout_sha256": _sha256(stdout["roles_scan"]),
                },
            }
            record[_SCAN_CITATION_KEY] = citation
            record_path.write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            deposit = repo / "scans"
            deposit.mkdir()
            (deposit / "cell.stdout").write_bytes(stdout["cell_scan"])
            (deposit / "path.stdout").write_bytes(stdout["path_inventory"])
            (deposit / "roles.stdout").write_bytes(stdout["roles_scan"])
            later = _commit_paths(repo, "citation")
            self.assertNotEqual(later, scanned)
            self.assertEqual([], scan_binding_citation_errors(repo, scanned, later))
            self.assertTrue(scan_binding_citation_errors(repo, later, later))
            broken = json.loads(record_path.read_text(encoding="utf-8"))
            broken[_SCAN_CITATION_KEY]["cell_scan"]["scanned_head"] = base
            record_path.write_text(
                json.dumps(broken, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            moved = _commit_paths(repo, "moved head")
            self.assertTrue(scan_binding_citation_errors(repo, scanned, moved))
            broken[_SCAN_CITATION_KEY]["cell_scan"]["scanned_head"] = scanned
            broken["self_check"]["table"].append(broken["self_check"]["table"][0])
            record_path.write_text(
                json.dumps(broken, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            resized = _commit_paths(repo, "resized table")
            self.assertTrue(scan_binding_citation_errors(repo, scanned, resized))

    def test_altered_stdout_or_cited_hash_fails_with_the_hash_reason(self) -> None:
        """Same HEAD and table: a changed deposit or cited hash fails the hash check.

        Removing the comparison of the expected hash with the deposited stdout
        makes this countercase fail. The scanned commit and its table stay put.
        """
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            scanned, later = _prepare_binding(repo)
            cell = repo / "scans" / "cell.stdout"
            cell.write_bytes(cell.read_bytes() + b"x")
            altered = _commit_paths(repo, "altered stdout")
            self.assertEqual(
                ["cell_scan deposited stdout hash differs"],
                scan_binding_citation_errors(repo, scanned, altered),
            )
            _git(repo, "checkout", later, "--", "scans/cell.stdout", _SCAN_RECORD)
            cited = json.loads((repo / _SCAN_RECORD).read_text(encoding="utf-8"))
            cited[_SCAN_CITATION_KEY]["cell_scan"]["stdout_sha256"] = "0" * 64
            (repo / _SCAN_RECORD).write_text(
                json.dumps(cited, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            moved = _commit_paths(repo, "altered cited hash")
            self.assertEqual(
                ["cell_scan deposited stdout hash differs"],
                scan_binding_citation_errors(repo, scanned, moved),
            )
            shown = json.loads(_show_bytes(repo, f"{scanned}:{_SCAN_RECORD}"))
            self.assertNotIn(_SCAN_CITATION_KEY, shown)
            self.assertEqual(
                shown.get("self_check"),
                json.loads(_show_bytes(repo, f"{moved}:{_SCAN_RECORD}")).get("self_check"),
            )


def _prepare_binding(repo: Path) -> tuple[str, str]:
    """Commit S, then a later citation whose deposited stdout matches the citation."""
    scripts = (
        ROOT / "scripts" / "rem0066_legacy_scan_cell.py",
        ROOT / "scripts" / "rem0066_legacy_scan_path.py",
        ROOT / "scripts" / "rem0066_legacy_scan_roles.py",
    )
    for script in scripts:
        if not script.is_file():
            raise AssertionError(str(script))
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "ocor-test@example.com")
    _git(repo, "config", "user.name", "ocor test")
    for rel, body in _SCAN_SOURCES.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    fixture = repo / "tests" / "test_fixture.py"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text("def test_ok() -> None:\n    assert True\n", encoding="utf-8")
    base = _commit_paths(repo, "base")
    (repo / "notes.txt").write_text("noted\n", encoding="utf-8")
    execution = _commit_paths(repo, "execution")
    record = _binding_record(base, execution)
    record_path = repo / _SCAN_RECORD
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    scanned = _commit_paths(repo, "S")
    shown = json.loads(_show_bytes(repo, f"{scanned}:{_SCAN_RECORD}"))
    outcome = repo / "outcome.json"
    outcome.write_text(
        json.dumps(_binding_outcome(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    stdout = {
        "cell_scan": _run_scan(scripts[0], repo),
        "path_inventory": _run_scan(scripts[1], repo),
        "roles_scan": _run_scan(scripts[2], repo, "--outcome", str(outcome)),
    }
    rows, cells = _scan_table_counts(shown)
    record[_SCAN_CITATION_KEY] = {
        "cells": cells,
        "rows": rows,
        "cell_scan": {
            "scanned_head": scanned,
            "stdout_sha256": _sha256(stdout["cell_scan"]),
        },
        "path_inventory": {
            "scanned_head": scanned,
            "stdout_sha256": _sha256(stdout["path_inventory"]),
        },
        "roles_scan": {
            "scanned_head": scanned,
            "stdout_sha256": _sha256(stdout["roles_scan"]),
        },
    }
    record_path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    deposit = repo / "scans"
    deposit.mkdir()
    (deposit / "cell.stdout").write_bytes(stdout["cell_scan"])
    (deposit / "path.stdout").write_bytes(stdout["path_inventory"])
    (deposit / "roles.stdout").write_bytes(stdout["roles_scan"])
    later = _commit_paths(repo, "citation")
    return scanned, later


def _binding_outcome() -> dict[str, object]:
    return {
        "head_sha": "fixture-head",
        "reviewer": {
            "independence_limits": "Revisore di riserva per questo fixture.",
            "model": "m",
            "process": "Reviewer",
            "vendor": "other",
        },
        "verdict": "GO",
    }


def _fn_name(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("def "):
            return line.split("def ", 1)[1].split("(", 1)[0]
    raise AssertionError("fixture source has no function")


def _binding_record(base: str, execution: str) -> dict[str, object]:
    checks = {key: "PASS:checked in the fixture." for key in _SCAN_CHECK_KEYS}
    row = {
        "checks": checks,
        "file": "tests/test_fixture.py",
        "function": "test_ok",
        "paths": ["tests/test_fixture.py"],
        "rereads_stored_data": False,
        "tests": ["tests/test_fixture.py::test_ok"],
    }
    reviewer = {
        "agent": "Reviewer",
        "independence_limits": "Revisore di riserva per questo fixture.",
        "independence_limits_citation": "Quoted from the outcome file.",
        "model": "m",
        "provider": "other",
        "request_id": "req-1",
        "reserve": True,
        "result": "GO",
    }
    implementer = {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"}
    functions = {rel: [_fn_name(body)] for rel, body in _SCAN_SOURCES.items()}
    return {
        "full_campaign": {"head": "fixture-head"},
        "implementers": [implementer],
        "path_inventory": {
            "base": base,
            "change_set": ["notes.txt"],
            "execution_commit": execution,
            "files_without_rows": ["notes.txt"],
            "functions_by_file": functions,
            "functions_examined": len(_SCAN_SOURCES),
            "rows_by_file": {"tests/test_fixture.py": 1},
        },
        "pre_campaign_gate": {"head": "fixture-head"},
        "preventive_review": {
            "request_id": "req-1",
            "result": "GO",
            "reviewed_head": "fixture-head",
            "reviewer": reviewer,
        },
        "roles": {
            "implementers": [implementer],
            "preventive_reviewer": reviewer,
            "verifier_excluded_providers": ["other", "xAI"],
        },
        "self_check": {"table": [row]},
    }


def _run_scan(script: Path, repo: Path, *extra: str) -> bytes:
    proc = subprocess.run(
        [sys.executable, str(script), "--root", str(repo), *extra],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(proc.stderr.decode() + proc.stdout.decode())
    return proc.stdout


class Repair4HeadAlignmentTests(unittest.TestCase):
    def test_not_current_repair4_records_match_the_drift_head(self) -> None:
        """Repair4 records disposed NOT_CURRENT_HEAD do not stay the selected head.

        The current-head gate and the drift selector name the same record for
        OCOR-DEV-0005, OCOR-DEV-0050 and OCOR-DEV-0082. The repair4 bytes stay
        disposed as NOT_CURRENT_HEAD.
        """
        document = _historical_body(json.loads((ROOT / RECORD_REL).read_text(encoding="utf-8")))
        rows = [
            row
            for row in document["unsealed_candidate_disposition"]
            if str(row["path"]).endswith(".requalified-rem0066-repair4.json")
        ]
        self.assertEqual(
            [
                "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0066-repair4.json",
                "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0066-repair4.json",
                "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0066-repair4.json",
            ],
            [row["path"] for row in rows],
        )
        for row in rows:
            self.assertEqual("NOT_CURRENT_HEAD", row["effect"])
        drift = _load_validator()
        records = drift.discover_records(ROOT / "reports" / "evidence")
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "validate_current_evidence_head.py"),
                "--root",
                str(ROOT),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual("PASS", payload["status"])
        self.assertEqual([], payload["findings"])
        heads = payload["validated_heads"]
        for task, ident in A1_HEADS.items():
            chosen = drift.select_most_recent(records[task])
            data = json.loads(chosen.read_text(encoding="utf-8"))
            self.assertEqual(ident, data.get("record_id"))
            self.assertEqual(data.get("record_id"), heads[task])


if __name__ == "__main__":
    unittest.main()
