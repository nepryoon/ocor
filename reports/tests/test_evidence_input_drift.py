#!/usr/bin/env python3
"""Regression tests for scripts/validate_evidence_input_drift.py.

These tests are hermetic: they build a temporary repository fixture and assert the
validator's fail-closed behaviour (PASS on matching inputs, FAIL on drift or missing
files) without depending on the drift state of the real repository.
"""

from __future__ import annotations

import contextlib
import errno
import hashlib
import io
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock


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


PHOTOGRAPH_NAMES = (
    "0608f3d08a2ee367d2594d4161a965076b49915170b2c6c3d90519c9fc9d723d.txt",
    "0be94c13461bf6d48d2666f74515759c738e047ba6a626b4dda388003b99a322.txt",
    "0ce312c0335db84d15e2e6054f1c9dad3eb38b737b1e54159721dea648ce1b47.json",
    "130d8a74e613a0e1e9e000ea1a64a852902d713c9bbe368907668bb664b83e4f.txt",
    "15aa83b306970085089bba2800583c4d00c7325417901f06a37d7d98a8328810.json",
    "167cde95193ddbb007019d0e55775cb91a699baf3cb8be536d02218411d11f70.out",
    "1c414d6f6d38561bb05648ddd42e9a8ec865c0a36ae975e95667d745bd1cdba7.out",
    "266e3883d374f888226e40144d2339268564708ec26d9b29a63ce2998922ab62.json",
    "33c2ee680865b09fa2e190f800b91303ec34834ac90f73fb992e66dd128610f4.json",
    "48c37939f985645e2c6a4eaf2ca7c5ee3f7d8213641c9b36b466cfd0d765f078.txt",
    "4ef7ae7a0c878cdb9cffe6fef0ffc2ae7665b2c75d212bfc224d217cefcbb0f4.out",
    "4f1adbdde6b95b477ef027c6f889441f932173626bab83a50b1816c7660f040b.json",
    "5473b407d43922044c7ce35c6f36ffed6aba5955cf6233b43b381c4b7f4b253c.txt",
    "597797fc4f81213224c512d32a26cc9ea5879fc75461947ed9d8f74ec9543dd4.json",
    "5c5e08181a50370d7f004a509ed546069e831f29b7859efeb155abf8ee23bbed.out",
    "6423327b76b8325fc7333c2c4178849bb70b69e0c64438d4f8b92e01ca7e99d1.json",
    "66c7ea6cc53bc83074970e244fde7e1d0d53dbab36e03516f3ade87e51e03e1c.log",
    "6dcec10739bd73c80b0584c4d70813c4dc1e2e1d5c1dfc85cb4b39342e75730f.txt",
    "7c1a75f3f2d7ae78e1ebd5fd10fe3c7624d1ddb3b77fae5a51cf9f783c3cb83a.json",
    "8093bff07d1d2481f56b9d5aab724265d1e4230245fa2295c8cf0db49c9235b3.out",
    "814b7aad13192b906a8a857e1357e0f1c7aaa26a148eb75089c6b759d3455552.json",
    "82eb13e4458cfc0bed9f7f050ee9e3e7596fbc591150228f63bd380e48388439.json",
    "86b04e922b482d8b83d775d4e2b43ec7a207ef94eb005535598f467d30d50bdf.out",
    "8b2e3e0e8875fb338d08b622b778795a59ba497fe57c8017749742906deb8f57.log",
    "8b377c40d4755e89b1699fd6a66a1887af04f2260e1b83418488403d74db554a.json",
    "931b118c922b5222ad8d1bbcbd2c37ed623ca8c7d59490956fcc954056254f3a.txt",
    "9686e512f44d42e5b9e642855e985d5f96b76c266835188a742971d1868016e0.json",
    "9686e512f44d42e5b9e642855e985d5f96b76c266835188a742971d1868016e0.stdout",
    "9fa407fce0d9606eb28990264494ddb506d3b36ec145685d326f3f19216a9f9c.json",
    "b224eff7807a688eba6e88fd28995617e0867a78980e43ded15ec0fd9550a4e0.out",
    "bcdb68f1d71ece43f9ddc3b6c846da5b5a4d1223fe31abec308068d1524b61e3.out",
    "be0d0fe481cb67d33bac1f044f4a7fe0ce3a1593e3f52a300be309f448125c54.json",
    "c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba.log",
    "c5acfefaa6dacbfb286efc925aa4b67a7356d517fb5398fae86365acba7ab0e1.json",
    "d00a2b5fec16972b10826dfcadc06128527c59996acf07f076dd6e57ac78a20d.out",
    "d2cd1b743eda79a8e1b45e71475f10a074da66ffc830698719b7cad130157e98.out",
    "d41b9efd7502895149f527fe81b92bfb6da80a899190f84e8158ca4e899d5bf6.stdout",
    "d672dcbbbea84f0f12463b02397378373bd1c4c1f3456c4a4f8f5bb22af20429.json",
    "dc78bad9e3a38cd32a1ad173f72689f7cbe04fda64e469e413c62e10e3198833.json",
    "e1ddce86c00d17ce522ca6c906910846ec2c6b56ae443ad09000c2e2eed096df.stdout",
    "e638baf84fcd3748fdaba59823be6e45a787e16e01b7b548a5bb20069a08331c.json",
    "ecc4290dc3fc03a254b7162bbf5b0245834df3bfa27d1125de002d6afc7744c8.json",
    "f1201c3e3942263d94062b50a92460a9fa8e6c4ae6e7401844aa171197250310.json",
    "f3622bc9a9d0664a299b8142cbe9a1737cb579fbd1e8214331e9904669991021.json",
    "f564c7aba0519601bee9e2a82b8c1e3e12999221ce238c8e332798fd75bf3ecc.json",
)
PHOTOGRAPH_NAMES_SHA256 = "631ce15a7da5fd975a4b9a73f37e664fa9b4717ff9fc58c8ac65fa9662cbb05f"
INDEX_SHA256 = "d76855b36bd0b06e18dea8bec2c1249befa23d8fa82bcb0a7fb90159ef95a1e9"
UNAVAILABLE_SHA256 = "fb2989323b717f2e869a06272d8ee4b35b4e516d6a555f4ce3d19f9ee3606ff0"
MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARTEFACT_CEILING = 2097152
ADMITTED_EXTENSIONS = ("json", "xml", "log")
CITED_DIGEST_KEYS = {
    "cell_scan": "stdout_sha256",
    "path_scan": "stdout_sha256",
    "pre_campaign_gate": "raw_sha256",
    "review": "receipt_sha256",
    "route_proofs": "proof_sha256",
    "full_campaign": "result_sha256",
    "distinct_check": "result_sha256",
    "roles_scan": "stdout_sha256",
    "verification": "receipt_sha256",
}
_HEX64 = "0123456789abcdef"
CAMPAIGN_STEPS = ("full_campaign", "distinct_check")
LANE_FILE_NAMES = (
    "runtime_junit_post_approval.xml",
    "lane_spec.json",
    "bootstrap.log",
    "kubernetes-runtime.log",
    "kind-teardown-observations.json",
)
# The 21 files of a campaign: five for each of the four lanes and the campaign JUnit file.
CAMPAIGN_ATTACHMENTS = frozenset(
    {(lane, name) for lane in (1, 2, 3, 4) for name in LANE_FILE_NAMES}
    | {(0, "runtime_junit_post_approval.xml")}
)


def _is_digest(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in _HEX64 for c in value)


def _refuse_constant(token: str) -> object:
    raise ValueError(token)


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(key)
        result[key] = value
    return result


def _finite(token: str) -> float:
    value = float(token)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(token)
    return value


def _strict_object(path: Path) -> dict[str, object] | None:
    """A strictly decoded JSON object, or None. Standard library only.

    UTF-8, finite numbers, unique keys, no lone surrogate and at most 32
    nested containers.
    """
    try:
        value = json.loads(
            path.read_bytes().decode("utf-8"),
            parse_constant=_refuse_constant,
            parse_float=_finite,
            object_pairs_hook=_unique_keys,
        )
    except (OSError, ValueError, RecursionError):
        return None
    pending: list[tuple[object, int]] = [(value, 1)]
    while pending:
        item, containers = pending.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError:
                return None
            continue
        if not isinstance(item, (dict, list)):
            continue
        if containers > 32:
            return None
        children = [*item.keys(), *item.values()] if isinstance(item, dict) else item
        pending.extend((child, containers + 1) for child in children)
    return value if isinstance(value, dict) else None


def cited_artefact_names(root: Path) -> set[str]:
    """File names the cycle cites, computed here from the two files.

    The cycle is the manifest and the manifests of the history after its
    first two elements. A step cites a JSON file; an attachment cites a file
    with the extension of its name. The original review outcome and the
    verdict stay outside the repository and are not files of the deposit.
    """
    manifest = _strict_object(root / MANIFEST_REL)
    archive = _strict_object(root / RECORD_REL)
    if manifest is None or archive is None:
        return set()
    history = archive.get("history")
    if not isinstance(history, list):
        return set()
    names: set[str] = set()
    for document in (manifest, *history[2:]):
        if not isinstance(document, dict):
            continue
        for step_name, digest_key in CITED_DIGEST_KEYS.items():
            step = document.get(step_name)
            if not isinstance(step, dict):
                continue
            if _is_digest(step.get(digest_key)):
                names.add(f"{step[digest_key]}.json")
            attachments = step.get("attachments")
            if step_name not in CAMPAIGN_STEPS or not isinstance(attachments, list):
                continue
            for entry in attachments:
                # An entry of another form, lane or name cites nothing.
                if not isinstance(entry, dict) or sorted(entry) != ["lane", "name", "sha256"]:
                    continue
                lane, name = entry["lane"], entry["name"]
                if type(lane) is not int or not isinstance(name, str) or not _is_digest(entry["sha256"]):
                    continue
                if (lane, name) in CAMPAIGN_ATTACHMENTS:
                    names.add(f"{entry['sha256']}.{name.rsplit('.', 1)[-1]}")
    return names


def admission_oracle(
    root: Path,
    relative: str,
    *,
    citation: bool = True,
    digest: bool = True,
) -> str | None:
    """None when the typed rule of the plan admits the path, else the reason."""
    import os
    import re
    import stat

    match = re.fullmatch(re.escape(ARTEFACT_REL) + r"/([0-9a-f]{64})\.([0-9A-Za-z]+)", relative)
    if match is None:
        return "name"
    if match.group(2) not in ADMITTED_EXTENSIONS:
        return "extension"
    try:
        info = os.lstat(root / relative)
    except OSError:
        return "absent"
    if not stat.S_ISREG(info.st_mode):
        return "absent"
    if info.st_size > ARTEFACT_CEILING:
        return "size"
    if digest and hashlib.sha256((root / relative).read_bytes()).hexdigest() != match.group(1):
        return "digest"
    if citation and relative.rsplit("/", 1)[-1] not in cited_artefact_names(root):
        return "not cited"
    return None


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
        names = {
            path.name
            for path in artefacts.iterdir()
            if re.fullmatch(r"[0-9a-f]{64}\..+", path.name)
        }
        # The photograph of 63ec8cdb: its 45 files, byte for byte.
        self.assertEqual(45, len(PHOTOGRAPH_NAMES))
        self.assertEqual(
            PHOTOGRAPH_NAMES_SHA256,
            hashlib.sha256(("\n".join(sorted(PHOTOGRAPH_NAMES)) + "\n").encode()).hexdigest(),
        )
        self.assertEqual(set(), set(PHOTOGRAPH_NAMES) - names)
        self.assertEqual(
            196990, sum((artefacts / name).stat().st_size for name in PHOTOGRAPH_NAMES)
        )
        for name in sorted(names):
            stem = name.split(".", 1)[0]
            self.assertEqual(stem, hashlib.sha256((artefacts / name).read_bytes()).hexdigest())
        # Every other file is cited by the cycle, and every citation has its file.
        cited = cited_artefact_names(ROOT)
        self.assertEqual(set(PHOTOGRAPH_NAMES) | cited, names)
        added = cited - set(PHOTOGRAPH_NAMES)
        self.assertEqual(45 + len(added), len(names))
        self.assertEqual(
            196990 + sum((artefacts / name).stat().st_size for name in added),
            sum((artefacts / name).stat().st_size for name in names),
        )
        for name in sorted(added):
            self.assertIsNone(admission_oracle(ROOT, f"{ARTEFACT_REL}/{name}"), name)
        for digest, size in PUBLISHED_JSON_BLOBS.items():
            blob = artefacts / f"{digest}.json"
            self.assertEqual(size, blob.stat().st_size)
            self.assertIn(b"/home/", blob.read_bytes())
        self.assertEqual(
            INDEX_SHA256, hashlib.sha256((artefacts / "index.json").read_bytes()).hexdigest()
        )
        self.assertEqual(
            UNAVAILABLE_SHA256,
            hashlib.sha256((artefacts / "unavailable.json").read_bytes()).hexdigest(),
        )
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


PROJECTION = ROOT / "scripts" / "rem0066_cycle_projection.py"
PLAN_VALIDATOR = ROOT / "scripts" / "validate_ocor_development_plan.py"
SOURCE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/scan_source.json"
PRODUCER_REL = "scripts/rem0066_scan_produce.py"
ADMITTED_KEYS = ("scan", "result", "junit", "log_one", "log_two", "superseded", "proof")
# Files an attachment of another form, lane, name or step names: they are not cited.
UNCITED_ATTACHMENT_KEYS = (
    "other_lane_and_name",
    "other_lane",
    "other_name",
    "campaign_level_log",
    "lane_boolean",
    "lane_real",
    "lane_text",
    "extra_key",
    "name_list",
    "other_step",
)


def _load_script(name: str, path: Path) -> object:
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{path} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _admission_fixture(root: Path, tag: str) -> dict[str, str]:
    """A deposit with cited, superseded, photographed-only and orphan files."""
    artefacts = root / ARTEFACT_REL
    artefacts.mkdir(parents=True)
    names: dict[str, str] = {}

    def put(key: str, extension: str) -> str:
        raw = f"{tag} {key:<12}\n".encode()
        digest = hashlib.sha256(raw).hexdigest()
        names[key] = f"{digest}.{extension}"
        (artefacts / names[key]).write_bytes(raw)
        return digest

    commit = "a" * 40
    manifest = {
        "cell_scan": {"scanned_head": commit, "stdout_sha256": put("scan", "json")},
        "cycle_id": "assigned-cycle-1",
        "full_campaign": {
            "attachments": [
                {"lane": 0, "name": "runtime_junit_post_approval.xml", "sha256": put("junit", "xml")},
                {"lane": 1, "name": "bootstrap.log", "sha256": put("log_one", "log")},
                {"lane": 2, "name": "bootstrap.log", "sha256": put("log_two", "log")},
                # Entries that are not one of the 21 files of a campaign cite nothing.
                {"lane": 9, "name": "other.log", "sha256": put("other_lane_and_name", "log")},
                {"lane": 5, "name": "bootstrap.log", "sha256": put("other_lane", "log")},
                {"lane": 1, "name": "other.log", "sha256": put("other_name", "log")},
                {"lane": 0, "name": "bootstrap.log", "sha256": put("campaign_level_log", "log")},
                {"lane": True, "name": "kind-teardown-observations.json", "sha256": put("lane_boolean", "json")},
                {"lane": 1.0, "name": "kubernetes-runtime.log", "sha256": put("lane_real", "log")},
                {"lane": "2", "name": "lane_spec.json", "sha256": put("lane_text", "json")},
                {"lane": 3, "name": "bootstrap.log", "sha256": put("extra_key", "log"), "note": "x"},
                {"lane": 4, "name": ["bootstrap.log"], "sha256": put("name_list", "log")},
            ],
            "head": commit,
            "result_sha256": put("result", "json"),
        },
        "route_proofs": {
            "attachments": [{"lane": 4, "name": "bootstrap.log", "sha256": put("other_step", "log")}],
            "head": commit,
            "proof_sha256": put("proof", "json"),
        },
        "qualifying_commit": commit,
        "review": {
            "outcome_sha256": put("outcome", "json"),
            "receipt_sha256": None,
            "reviewed_head": commit,
        },
    }
    superseded = {
        "cell_scan": {"scanned_head": "b" * 40, "stdout_sha256": put("superseded", "json")},
        "cycle_id": "redesign-1",
        "qualifying_commit": "b" * 40,
    }
    photographed = {
        "cell_scan": {"scanned_head": "c" * 40, "stdout_sha256": put("photographed", "json")},
    }
    put("orphan", "json")
    put("orphan_xml", "xml")
    (root / MANIFEST_REL).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    archive = {"current": manifest, "history": [photographed, photographed, superseded]}
    (root / RECORD_REL).write_text(
        json.dumps(archive, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return names


class PlanAdmissionTests(unittest.TestCase):
    """Option B1 of OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06).

    A file of the artefact directory that is not a literal entry of the plan
    is admitted only when its extension is in the list, its size is within
    the ceiling, its name is the sha256 of its bytes and the cycle cites it.
    """

    def _refusal(self, root: Path, relative: str) -> object:
        module = _load_script("rem0066_cycle_projection_admission", PROJECTION)
        rule = getattr(module, "artefact_refusal", None)
        if rule is None:
            return "the projection module has no artefact_refusal"
        return rule(root, relative)

    def _both(self, root: Path, relative: str, reason: str | None) -> None:
        self.assertEqual(reason, admission_oracle(root, relative), relative)
        self.assertEqual(reason, self._refusal(root, relative), relative)

    def test_admitted_files_are_exactly_the_cited_files(self) -> None:
        seen: list[set[str]] = []
        for tag in ("first qualifying commit", "second qualifying commit"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                names = _admission_fixture(root, tag)
                cited = {names[key] for key in ADMITTED_KEYS}
                self.assertEqual(cited, cited_artefact_names(root))
                present = {path.name for path in (root / ARTEFACT_REL).iterdir()}
                admitted = {
                    name
                    for name in present
                    if admission_oracle(root, f"{ARTEFACT_REL}/{name}") is None
                }
                self.assertEqual(cited, admitted)
                for name in sorted(present):
                    reason = None if name in cited else "not cited"
                    self._both(root, f"{ARTEFACT_REL}/{name}", reason)
                for key in UNCITED_ATTACHMENT_KEYS:
                    self.assertIn(names[key], present, key)
                    self.assertNotIn(names[key], cited, key)
                    self._both(root, f"{ARTEFACT_REL}/{names[key]}", "not cited")
                seen.append(cited)
        self.assertEqual(set(), seen[0] & seen[1])

    def test_each_refusal_has_its_own_reason(self) -> None:
        def rename(root: Path, names: dict[str, str], key: str, new: str) -> str:
            (root / ARTEFACT_REL / names[key]).rename(root / ARTEFACT_REL / new)
            return f"{ARTEFACT_REL}/{new}"

        def rewrite(root: Path, names: dict[str, str], key: str, raw: bytes) -> str:
            (root / ARTEFACT_REL / names[key]).write_bytes(raw)
            return f"{ARTEFACT_REL}/{names[key]}"

        def cite_big(root: Path, size: int) -> str:
            raw = b"x" * size
            digest = hashlib.sha256(raw).hexdigest()
            (root / ARTEFACT_REL / f"{digest}.log").write_bytes(raw)
            for relative in (MANIFEST_REL, RECORD_REL):
                document = json.loads((root / relative).read_text(encoding="utf-8"))
                target = document if relative == MANIFEST_REL else document["history"][2]
                target["distinct_check"] = {
                    "attachments": [{"lane": 1, "name": "bootstrap.log", "sha256": digest}],
                    "head": "a" * 40,
                    "result_sha256": None,
                }
                (root / relative).write_text(json.dumps(document), encoding="utf-8")
            return f"{ARTEFACT_REL}/{digest}.log"

        def replace(root: Path, names: dict[str, str], key: str, how: str) -> str:
            path = root / ARTEFACT_REL / names[key]
            path.unlink()
            if how == "directory":
                path.mkdir()
            elif how == "link":
                path.symlink_to(names["result"])
            return f"{ARTEFACT_REL}/{names[key]}"

        def spoil(root: Path, names: dict[str, str], relative: str, raw: bytes) -> str:
            (root / relative).write_bytes(raw)
            return f"{ARTEFACT_REL}/{names['scan']}"

        stem = "0" * 64
        cases: list[tuple[str, str | None, object]] = [
            ("orphan file", "not cited", lambda r, n: f"{ARTEFACT_REL}/{n['orphan']}"),
            ("orphan of another extension", "not cited", lambda r, n: f"{ARTEFACT_REL}/{n['orphan_xml']}"),
            ("cited by the photographed elements only", "not cited", lambda r, n: f"{ARTEFACT_REL}/{n['photographed']}"),
            ("the original review outcome", "not cited", lambda r, n: f"{ARTEFACT_REL}/{n['outcome']}"),
            ("cited as an attachment, stored as a step", "not cited", lambda r, n: rename(r, n, "junit", n["junit"].replace(".xml", ".json"))),
            ("cited as a step, stored as a log", "not cited", lambda r, n: rename(r, n, "scan", n["scan"].replace(".json", ".log"))),
            ("bytes changed under the same name", "digest", lambda r, n: rewrite(r, n, "scan", b"changed\n")),
            ("one byte appended", "digest", lambda r, n: rewrite(r, n, "junit", (r / ARTEFACT_REL / n["junit"]).read_bytes() + b" ")),
            ("extension outside the list", "extension", lambda r, n: rename(r, n, "log_one", n["log_one"].replace(".log", ".txt"))),
            ("extension in upper case", "extension", lambda r, n: rename(r, n, "scan", n["scan"].replace(".json", ".JSON"))),
            ("two extensions", "name", lambda r, n: rename(r, n, "scan", n["scan"] + ".json")),
            ("no extension", "name", lambda r, n: rename(r, n, "scan", n["scan"].split(".")[0])),
            ("file above the ceiling", "size", lambda r, n: cite_big(r, ARTEFACT_CEILING + 1)),
            ("file at the ceiling", None, lambda r, n: cite_big(r, ARTEFACT_CEILING)),
            ("citation without a file", "absent", lambda r, n: replace(r, n, "result", "absent")),
            ("a directory under the cited name", "absent", lambda r, n: replace(r, n, "scan", "directory")),
            ("a link under the cited name", "absent", lambda r, n: replace(r, n, "scan", "link")),
            ("name of 63 digits", "name", lambda r, n: rename(r, n, "scan", n["scan"][1:])),
            ("name of 65 digits", "name", lambda r, n: rename(r, n, "scan", "0" + n["scan"])),
            ("name in upper case", "name", lambda r, n: rename(r, n, "scan", n["scan"].split(".")[0].upper() + ".json")),
            ("name that is not hexadecimal", "name", lambda r, n: f"{ARTEFACT_REL}/{'g' * 64}.json"),
            ("a subdirectory of the deposit", "name", lambda r, n: f"{ARTEFACT_REL}/sub/{stem}.json"),
            ("a parent segment", "name", lambda r, n: f"{ARTEFACT_REL}/../artefacts/{n['scan']}"),
            ("the unit directory", "name", lambda r, n: f"reports/assurance/OCOR-DEV-REM-0066-RCCAD/{n['scan']}"),
            ("another unit", "name", lambda r, n: f"reports/assurance/OCOR-DEV-REM-0068-RCCAD/artefacts/{n['scan']}"),
            ("an absolute path", "name", lambda r, n: f"/{ARTEFACT_REL}/{n['scan']}"),
            ("a trailing newline", "name", lambda r, n: f"{ARTEFACT_REL}/{n['scan']}\n"),
            ("name with non-ASCII digits", "name", lambda r, n: f"{ARTEFACT_REL}/{'\uff11' * 64}.json"),
            ("extension with a non-ASCII letter", "name", lambda r, n: f"{ARTEFACT_REL}/{n['scan'].split('.')[0]}.js\u00f6n"),
            ("empty path", "name", lambda r, n: ""),
            ("the deposit directory itself", "name", lambda r, n: ARTEFACT_REL),
            ("manifest that is not UTF-8", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b"\xff\xfe")),
            ("manifest that is not an object", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b"[]")),
            ("manifest with a non-finite number", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b'{"cell_scan": NaN}')),
            ("manifest with a repeated key", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b'{"a": 1, "a": 2}')),
            ("manifest with an overflowing number", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b'{"cell_scan": 1e999}')),
            ("manifest with a lone surrogate", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b'{"cycle_id": "\\ud800"}')),
            ("manifest nested above the limit", "not cited", lambda r, n: spoil(r, n, MANIFEST_REL, b'{"a": ' + b"[" * 32 + b"]" * 32 + b"}")),
            ("archive nested far above the limit", "not cited", lambda r, n: spoil(r, n, RECORD_REL, b'{"history": ' + b"[" * 600 + b"]" * 600 + b"}")),
            ("archive that is not JSON", "not cited", lambda r, n: spoil(r, n, RECORD_REL, b"{")),
            ("archive without a history", "not cited", lambda r, n: spoil(r, n, RECORD_REL, b'{"current": {}}')),
            ("archive with a history that is not a list", "not cited", lambda r, n: spoil(r, n, RECORD_REL, b'{"current": {}, "history": {}}')),
        ]
        for label, reason, change in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                names = _admission_fixture(root, "refusals")
                relative = change(root, names)  # type: ignore[operator]
                self._both(root, relative, reason)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = _admission_fixture(root, "types")
            cited = f"{ARTEFACT_REL}/{names['scan']}"
            self._both(root, cited, None)
            # A path that is not text names no file, whatever it holds.
            for value in (None, 7, True, cited.encode(), [cited], {"path": cited}):
                with self.subTest(value=repr(value)[:40]):
                    self.assertEqual("name", self._refusal(root, value))  # type: ignore[arg-type]

    def test_two_swapped_files_fail_with_the_total_size_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = _admission_fixture(root, "swap")
            one = root / ARTEFACT_REL / names["log_one"]
            two = root / ARTEFACT_REL / names["log_two"]
            before = one.stat().st_size + two.stat().st_size
            first, second = one.read_bytes(), two.read_bytes()
            self.assertEqual(len(first), len(second))
            one.write_bytes(second)
            two.write_bytes(first)
            self.assertEqual(before, one.stat().st_size + two.stat().st_size)
            for key in ("log_one", "log_two"):
                self._both(root, f"{ARTEFACT_REL}/{names[key]}", "digest")
            self._both(root, f"{ARTEFACT_REL}/{names['junit']}", None)

    def test_removing_the_citation_or_the_digest_condition_changes_the_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = _admission_fixture(root, "probes")
            orphan = f"{ARTEFACT_REL}/{names['orphan']}"
            self.assertEqual("not cited", admission_oracle(root, orphan))
            self.assertIsNone(admission_oracle(root, orphan, citation=False))
            scan = f"{ARTEFACT_REL}/{names['scan']}"
            (root / scan).write_bytes(b"changed\n")
            self.assertEqual("digest", admission_oracle(root, scan))
            self.assertIsNone(admission_oracle(root, scan, digest=False))
            self.assertEqual("digest", self._refusal(root, scan))
            self.assertEqual("not cited", self._refusal(root, orphan))

    def test_validator_rule_keeps_the_literal_entries_and_adds_the_typed_rule(self) -> None:
        module = _load_script("validate_ocor_development_plan_admission", PLAN_VALIDATOR)
        rule = getattr(module, "rem0066_extension_allowed", None)
        self.assertIsNotNone(rule, "the plan validator has no rem0066_extension_allowed")
        assert rule is not None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = _admission_fixture(root, "validator")
            literal = frozenset({f"{ARTEFACT_REL}/{names['orphan']}", "scripts/example.py"})
            self.assertIs(True, rule(f"{ARTEFACT_REL}/{names['orphan']}", literal, root))
            self.assertIs(True, rule("scripts/example.py", literal, root))
            self.assertIs(False, rule("scripts/other.py", literal, root))
            for key in ADMITTED_KEYS:
                self.assertIs(True, rule(f"{ARTEFACT_REL}/{names[key]}", literal, root), key)
            for key in ("orphan_xml", "photographed", "outcome"):
                self.assertIs(False, rule(f"{ARTEFACT_REL}/{names[key]}", literal, root), key)
            self.assertIs(False, rule(f"{ARTEFACT_REL}/", literal, root))
            self.assertIs(False, rule(ARTEFACT_REL, literal, root))
            (root / ARTEFACT_REL / names["scan"]).write_bytes(b"changed\n")
            self.assertIs(False, rule(f"{ARTEFACT_REL}/{names['scan']}", literal, root))

    def test_validator_calls_the_rule_and_lists_the_two_fixed_paths(self) -> None:
        import ast

        text = PLAN_VALIDATOR.read_text(encoding="utf-8")
        tree = ast.parse(text)
        main = next(
            node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        allowed = [
            node
            for node in ast.walk(main)
            if isinstance(node, ast.FunctionDef) and node.name == "allowed"
        ]
        self.assertEqual(1, len(allowed))
        calls = {
            node.func.id
            for node in ast.walk(allowed[0])
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        self.assertIn("rem0066_extension_allowed", calls)
        literals = {
            node.value
            for node in ast.walk(main)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        self.assertIn(SOURCE_REL, literals)
        self.assertIn(PRODUCER_REL, literals)
        for name in PHOTOGRAPH_NAMES:
            self.assertIn(f"{ARTEFACT_REL}/{name}", literals)
        typed = [
            value
            for value in literals
            if value.startswith(ARTEFACT_REL) and value.rsplit("/", 1)[-1] not in PHOTOGRAPH_NAMES
        ]
        self.assertEqual(
            [f"{ARTEFACT_REL}/index.json", f"{ARTEFACT_REL}/unavailable.json"], sorted(typed)
        )

    def test_repository_deposit_is_the_photograph_plus_the_cited_files(self) -> None:
        import re

        artefacts = ROOT / ARTEFACT_REL
        names = {
            path.name
            for path in artefacts.iterdir()
            if re.fullmatch(r"[0-9a-f]{64}\..+", path.name)
        }
        added = names - set(PHOTOGRAPH_NAMES)
        self.assertEqual(cited_artefact_names(ROOT) - set(PHOTOGRAPH_NAMES), added)
        for name in sorted(added):
            self._both(ROOT, f"{ARTEFACT_REL}/{name}", None)
        self._both(ROOT, f"{ARTEFACT_REL}/{'0' * 64}.json", "absent")
        self.assertEqual({"index.json", "unavailable.json"}, {p.name for p in artefacts.iterdir()} - names)



CURRENT_HEAD_GATE = ROOT / "scripts" / "validate_current_evidence_head.py"
ALIGN_TASK = "OCOR-DEV-0005"
ALIGN_OTHER_TASK = "OCOR-DEV-0050"
ALIGN_OTHER_HEAD = "OCOR-DEV-0050-only-record"
ALIGN_GRAPH_HEAD = "OCOR-DEV-0005-graph-head"
ALIGN_PINNED_REL = "reports/evidence/G0/OCOR-DEV-0005.pinned.json"
ALIGN_GRAPH_REL = "reports/evidence/G0/OCOR-DEV-0005.graph-head.json"
ALIGN_OTHER_REL = "reports/evidence/G5/OCOR-DEV-0050.json"
ALIGN_STRAY_REL = "reports/evidence/G0/OCOR-DEV-0005.stray.txt"
ALIGN_DEPTH_LIMIT = 11
ALIGN_COMMIT = "c" * 40
UNREADABLE_ARCHIVE = [{"code": "UNREADABLE_JSON", "entry": "E1", "task_id": "UNSCOPED"}]
NO_CURRENT_HEAD = [{"code": "NOT_CURRENT_HEAD", "entry": "E1", "task_id": ALIGN_TASK}]


def _alignment_pin() -> str:
    """The identity the drift selector pins for the task of the fixture."""
    pins = getattr(_load_validator(), "SELECTION_BASE_HEADS")
    return str(pins[ALIGN_TASK])


def _disposition_archive(rows: object, *, top: object = None) -> bytes:
    """An archive of the unit with its rows inside the first history element."""
    document: dict[str, object] = {
        "current": {"cycle_id": "assigned-cycle-1"},
        "history": [{"unsealed_candidate_disposition": rows}, {"cycle_id": "redesign-1"}],
    }
    if top is not None:
        document["unsealed_candidate_disposition"] = top
    return json.dumps(document).encode("utf-8")


def _disposing(path: object = ALIGN_GRAPH_REL, effect: object = "NOT_CURRENT_HEAD") -> dict[str, object]:
    return {"bytes": "kept", "effect": effect, "path": path}


def _nested_json(depth: int) -> bytes:
    """A JSON object whose value nests ``depth`` containers in all."""
    return b'{"history": [], "deep": ' + b"[" * (depth - 1) + b"]" * (depth - 1) + b"}"


def _alignment_strict(raw: bytes) -> object:
    """The strict reading of the gate, with the standard library only.

    UTF-8, finite numbers, no lone surrogate and at most eleven nested
    containers. ``ValueError`` for anything else. A repeated key keeps the
    last value, as the gate documents.
    """
    try:
        value = json.loads(raw.decode("utf-8"), parse_constant=_refuse_constant, parse_float=_finite)
    except RecursionError as error:
        raise ValueError("depth") from error
    pending: list[tuple[object, int]] = [(value, 1)]
    while pending:
        item, containers = pending.pop()
        if isinstance(item, str):
            item.encode("utf-8")
            continue
        if not isinstance(item, (dict, list)):
            continue
        if containers > ALIGN_DEPTH_LIMIT:
            raise ValueError("depth")
        children = [*item.keys(), *item.values()] if isinstance(item, dict) else item
        pending.extend((child, containers + 1) for child in children)
    return value


def disposed_paths_oracle(present: bool, raw: bytes | None) -> set[str] | None:
    """Paths the archive disposes as ``NOT_CURRENT_HEAD``.

    An absent archive disposes nothing. ``None`` is an archive that is there
    and is not the archive: no bytes, not strict JSON, not an object, a place
    of rows of another type, a row that is not an object, an effect that is
    not a string, or a disposing row without a path.
    """
    import posixpath

    if not present:
        return set()
    if raw is None:
        return None
    try:
        document = _alignment_strict(raw)
    except ValueError:
        return None
    if not isinstance(document, dict):
        return None
    holders: list[object] = [document]
    if "history" in document:
        if not isinstance(document["history"], list):
            return None
        holders.extend(document["history"])
    found: set[str] = set()
    for holder in holders:
        if not isinstance(holder, dict):
            return None
        if "unsealed_candidate_disposition" not in holder:
            continue
        rows = holder["unsealed_candidate_disposition"]
        if not isinstance(rows, list):
            return None
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("effect"), str):
                return None
            if row["effect"] != "NOT_CURRENT_HEAD":
                continue
            path = row.get("path")
            if not isinstance(path, str) or not path:
                return None
            found.add(posixpath.normpath(path))
    return found


def replacement_oracle(
    task: str, chosen: str | None, disposed: set[str], record_at: dict[str, tuple[str, str]]
) -> str | None:
    """Identity that replaces a disposed head of the task, or ``None``.

    ``chosen`` is the path the drift selector names. ``record_at`` gives the
    task and the identity of every record of the graph by its path. The
    chosen file counts only when it is a record of that task in the graph
    and is not disposed.
    """
    if chosen is None or chosen in disposed or chosen not in record_at:
        return None
    owner, identity = record_at[chosen]
    return identity if owner == task else None


def head_paths_oracle(task: str, identity: str, record_at: dict[str, tuple[str, str]]) -> set[str]:
    """Paths of the records of one task that carry an identity.

    The identity is local to the task: a record of another task with the
    same identity is not a path of this head.
    """
    return {path for path, (owner, name) in record_at.items() if owner == task and name == identity}


def alignment_oracle(
    disposed: set[str] | None,
    graph_heads: dict[str, str],
    record_at: dict[str, tuple[str, str]],
    drift: dict[str, str | None],
) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """Status, findings and heads of the E1 entry after the disposition.

    ``record_at`` gives the task and the identity of a record by its path.
    ``drift`` gives the path the drift selector names for a task, or ``None``.
    """
    if disposed is None:
        return "FAIL", list(UNREADABLE_ARCHIVE), {}
    heads = dict(graph_heads)
    findings: list[dict[str, str]] = []
    for task in sorted(graph_heads):
        if not head_paths_oracle(task, graph_heads[task], record_at) & disposed:
            continue
        replacement = replacement_oracle(task, drift.get(task), disposed, record_at)
        if replacement is None:
            findings.append({"code": "NOT_CURRENT_HEAD", "entry": "E1", "task_id": task})
        else:
            heads[task] = replacement
    if findings:
        return "FAIL", findings, {}
    return "PASS", [], heads


def named_record_oracle(
    disposed: set[str] | None,
    graph_heads: dict[str, str],
    record_at: dict[str, tuple[str, str]],
    drift: dict[str, str | None],
    focus: str,
) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """Status, findings and heads of the E2 entry on one record of the graph.

    The record passes only when it is the head E1 names for its task on the
    same tree: the head of the graph, or its replacement when the archive
    disposes that head.
    """
    if disposed is None:
        return "FAIL", [{"code": "UNREADABLE_JSON", "entry": "E2", "task_id": "UNSCOPED"}], {}
    task, identity = record_at[focus]
    current: str | None = graph_heads[task]
    if head_paths_oracle(task, graph_heads[task], record_at) & disposed:
        current = replacement_oracle(task, drift.get(task), disposed, record_at)
    if current == identity:
        return "PASS", [], {task: identity}
    return "FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": task}], {}


def _selector_stub(discover: str, select: str, prelude: str = "") -> str:
    """Source of a selector that answers as the two bodies say."""
    return (
        "from pathlib import Path\n"
        f"{prelude}\n"
        "def discover_records(evidence_dir):\n"
        f"    {discover}\n"
        "def select_most_recent(paths):\n"
        f"    {select}\n"
    )


_STUB_DISCOVER = (
    "return {'OCOR-DEV-0005': [evidence_dir / 'G0' / 'OCOR-DEV-0005.pinned.json',"
    " evidence_dir / 'G0' / 'OCOR-DEV-0005.graph-head.json'],"
    " 'OCOR-DEV-0050': [evidence_dir / 'G5' / 'OCOR-DEV-0050.json']}"
)
_STUB_PINNED = "return [p for p in paths if p.name.endswith('.pinned.json') or p.name == 'OCOR-DEV-0050.json'][0]"
_STUB_STRAY = "return paths[0].parent / 'OCOR-DEV-0005.stray.txt'"
_STUB_DISPOSED = "return [p for p in paths if p.name.endswith('.graph-head.json')][0]"
_STUB_OTHER_TASK = "return paths[0].parent.parent / 'G5' / 'OCOR-DEV-0050.json'"

# Selector programs that name no identity for the task. Each is one way the
# program, or the record it chooses, can fail.
SELECTORS_WITHOUT_IDENTITY: dict[str, str | None] = {
    "no selector script": None,
    "selector with a syntax error": "def discover_records(:\n",
    "selector that raises at import": "raise RuntimeError('stopped')\n",
    "selector that exits at import": "raise SystemExit(3)\n",
    "selector that is not UTF-8": "\udcff",
    "selector without the two functions": "VALUE = 1\n",
    "discover raises": _selector_stub("raise KeyError('task')", _STUB_PINNED),
    "discover returns a list": _selector_stub("return [1, 2]", _STUB_PINNED),
    "discover returns no task": _selector_stub("return {}", _STUB_PINNED),
    "discover returns an empty list": _selector_stub("return {'OCOR-DEV-0005': []}", _STUB_PINNED),
    "discover returns a string for the task": _selector_stub("return {'OCOR-DEV-0005': 'x.json'}", _STUB_PINNED),
    "select raises ValueError": _selector_stub(_STUB_DISCOVER, "raise ValueError('selection base missing')"),
    "select raises TypeError": _selector_stub(_STUB_DISCOVER, "raise TypeError('unorderable')"),
    "select returns None": _selector_stub(_STUB_DISCOVER, "return None"),
    "select returns a string": _selector_stub(_STUB_DISCOVER, "return str(paths[0])"),
    "select returns a boolean": _selector_stub(_STUB_DISCOVER, "return True"),
    "select returns an absent file": _selector_stub(_STUB_DISCOVER, "return paths[0].parent / 'absent.json'"),
    "select returns a directory": _selector_stub(_STUB_DISCOVER, "return paths[0].parent"),
    "select returns the disposed record": _selector_stub(
        _STUB_DISCOVER, "return [p for p in paths if p.name.endswith('.graph-head.json')][0]"
    ),
    # Answers of another type that would work if the type were not checked.
    "discover returns a mapping that is not a dict": _selector_stub(
        "import types; return types.MappingProxyType("
        "{'OCOR-DEV-0005': [evidence_dir / 'G0' / 'OCOR-DEV-0005.pinned.json']})",
        "return paths[0]",
    ),
    "discover returns a tuple for the task": _selector_stub(
        "return {'OCOR-DEV-0005': (evidence_dir / 'G0' / 'OCOR-DEV-0005.pinned.json',)}",
        "return paths[0]",
    ),
    "select returns an object that is not a path": _selector_stub(
        _STUB_DISCOVER,
        "return Readable()",
        "class Readable:\n    def read_bytes(self):\n        return b'{\"record_id\": \"READABLE\"}'\n",
    ),
}

# Bodies of the record the selector chooses that name no identity.
CHOSEN_WITHOUT_IDENTITY: dict[str, bytes] = {
    "not UTF-8": b'{"record_id": "\xff"}',
    "truncated": b'{"record_id": "ID"',
    "empty": b"",
    "NaN": b'{"record_id": "ID", "value": NaN}',
    "Infinity": b'{"record_id": "ID", "value": [Infinity]}',
    "negative Infinity": b'{"record_id": "ID", "value": {"deep": -Infinity}}',
    "number that decodes to infinity": b'{"record_id": "ID", "value": 1e999}',
    "lone surrogate in a value": b'{"record_id": "ID", "value": "\\ud800"}',
    "lone surrogate in the identity": b'{"record_id": "ID\\udfff"}',
    "lone surrogate in a nested key": b'{"record_id": "ID", "value": [{"\\udc00": 1}]}',
    "too deep": b'{"record_id": "ID", "deep": ' + b"[" * 11 + b"]" * 11 + b"}",
    "far too deep": b"[" * 5000 + b"]" * 5000,
    "list root": b'["ID"]',
    "string root": b'"ID"',
    "null root": b"null",
    "number root": b"7",
    "identity is a number": b'{"record_id": 7, "commit": "' + ALIGN_COMMIT.encode() + b'"}',
    "identity is true": b'{"record_id": true, "commit": "' + ALIGN_COMMIT.encode() + b'"}',
    "identity is null": b'{"record_id": null, "commit": "' + ALIGN_COMMIT.encode() + b'"}',
    "identity is a list": b'{"record_id": ["ID"]}',
    "identity is an object": b'{"record_id": {"id": "ID"}}',
    "no identity and no commit": b'{"task_id": "OCOR-DEV-0005"}',
    "empty identity and empty commit": b'{"record_id": "", "commit": ""}',
    "empty identity and commit is a number": b'{"record_id": "", "commit": 7}',
    "no identity and commit is false": b'{"commit": false}',
    "no identity and commit is a list": b'{"commit": ["' + ALIGN_COMMIT.encode() + b'"]}',
}

# Bodies of a chosen file that name an identity. The file is not a record of
# the graph, so none of them names a head.
CHOSEN_WITH_IDENTITY: dict[str, tuple[bytes, str]] = {
    "identity": (b'{"record_id": "STRAY-ID"}', "STRAY-ID"),
    "identity wins over the commit": (
        b'{"record_id": "STRAY-ID", "commit": "' + ALIGN_COMMIT.encode() + b'"}',
        "STRAY-ID",
    ),
    "commit when there is no identity": (b'{"commit": "' + ALIGN_COMMIT.encode() + b'"}', ALIGN_COMMIT),
    "commit when the identity is empty": (
        b'{"record_id": "", "commit": "' + ALIGN_COMMIT.encode() + b'"}',
        ALIGN_COMMIT,
    ),
    "valid surrogate pair": (b'{"record_id": "ID-\\ud83d\\ude00"}', "ID-\U0001f600"),
    "non-ASCII identity": ('{"record_id": "ID-è"}'.encode(), "ID-è"),
    "ten nested containers": (b'{"record_id": "ID", "deep": ' + b"[" * 10 + b"]" * 10 + b"}", "ID"),
    "repeated key keeps the last": (b'{"record_id": "FIRST", "record_id": "LAST"}', "LAST"),
}

# Archives that are there and are not the archive.
ARCHIVES_UNREADABLE: dict[str, bytes] = {
    "not UTF-8": b'{"history": []}\xff',
    "truncated": b'{"history": [',
    "empty": b"",
    "NaN": b'{"history": [], "value": NaN}',
    "Infinity in a row": _disposition_archive([_disposing()]).replace(b'"kept"', b"Infinity"),
    "negative Infinity nested": b'{"history": [{"value": [-Infinity]}]}',
    "number that decodes to infinity": b'{"history": [], "value": 1e999}',
    "lone surrogate in a value": b'{"history": [], "value": "\\ud800"}',
    "lone surrogate in a key": b'{"history": [{"\\udfff": 1}]}',
    "lone surrogate in the path": _disposition_archive([_disposing()]).replace(b"graph-head", b"graph\\ud800head"),
    "twelve nested containers": _nested_json(12),
    "five thousand nested containers": b"[" * 5000 + b"]" * 5000,
    "list root": b"[]",
    "string root": b'"history"',
    "null root": b"null",
    "number root": b"0",
    "true root": b"true",
    "history is an object": b'{"history": {}}',
    "history is a string": b'{"history": "none"}',
    "history is null": b'{"history": null}',
    "history is a number": b'{"history": 0}',
    "history is false": b'{"history": false}',
    "history item is null": b'{"history": [null]}',
    "history item is a list": b'{"history": [[]]}',
    "history item is a string": b'{"history": [{}, "manifest"]}',
    "history item is a number": b'{"history": [{}, 1]}',
    "rows are an object": _disposition_archive({"effect": "NOT_CURRENT_HEAD", "path": ALIGN_GRAPH_REL}),
    "rows are a string": _disposition_archive("NOT_CURRENT_HEAD"),
    "rows are null": b'{"history": [{"unsealed_candidate_disposition": null}]}',
    "rows are true": _disposition_archive(True),
    "top rows are an object": _disposition_archive([], top={}),
    "top rows are a number": _disposition_archive([], top=3),
    "row is null": _disposition_archive([None]),
    "row is a string": _disposition_archive([ALIGN_GRAPH_REL]),
    "row is a list": _disposition_archive([["NOT_CURRENT_HEAD", ALIGN_GRAPH_REL]]),
    "row is a number": _disposition_archive([_disposing(), 4]),
    "row without an effect": _disposition_archive([{"path": ALIGN_GRAPH_REL}]),
    "effect is null": _disposition_archive([_disposing(effect=None)]),
    "effect is true": _disposition_archive([_disposing(effect=True)]),
    "effect is a number": _disposition_archive([_disposing(effect=1)]),
    "effect is a list": _disposition_archive([_disposing(effect=["NOT_CURRENT_HEAD"])]),
    "effect is an object": _disposition_archive([_disposing(effect={})]),
    "disposing row without a path": _disposition_archive([{"effect": "NOT_CURRENT_HEAD"}]),
    "disposing row with an empty path": _disposition_archive([_disposing(path="")]),
    "disposing row with a null path": _disposition_archive([_disposing(path=None)]),
    "disposing row with a true path": _disposition_archive([_disposing(path=True)]),
    "disposing row with a number path": _disposition_archive([_disposing(path=5)]),
    "disposing row with a list path": _disposition_archive([_disposing(path=[ALIGN_GRAPH_REL])]),
    "disposing row with an object path": _disposition_archive([_disposing(path={"path": ALIGN_GRAPH_REL})]),
    "second disposing row without a path": _disposition_archive([_disposing(), {"effect": "NOT_CURRENT_HEAD"}]),
    "malformed row in the top place": _disposition_archive([_disposing()], top=[7]),
}

# Archives that are the archive and dispose the graph head of the task.
ARCHIVES_DISPOSING: dict[str, bytes] = {
    "row in the history": _disposition_archive([_disposing()]),
    "row in the top place": _disposition_archive([], top=[_disposing()]),
    "row among other rows": _disposition_archive(
        [_disposing(path="reports/evidence/G0/OCOR-DEV-0005.absent.log"), _disposing(), _disposing(effect="KEPT")]
    ),
    "path with a leading dot": _disposition_archive([_disposing(path="./" + ALIGN_GRAPH_REL)]),
    "path with a doubled separator": _disposition_archive(
        [_disposing(path=ALIGN_GRAPH_REL.replace("evidence/", "evidence//"))]
    ),
    "eleven nested containers": _disposition_archive([_disposing()]).replace(
        b'"kept"', b"[" * 6 + b"]" * 6
    ),
    "valid surrogate pair in a value": _disposition_archive([_disposing()]).replace(b"kept", b"\\ud83d\\ude00"),
    "repeated key keeps the last": b'{"history": [], ' + _disposition_archive([_disposing()])[1:],
}

# Archives that are the archive and do not dispose the graph head of the task.
ARCHIVES_SILENT: dict[str, bytes] = {
    "no rows": b"{}",
    "empty history": b'{"current": {}, "history": []}',
    "empty rows": _disposition_archive([]),
    "another effect": _disposition_archive([_disposing(effect="KEPT")]),
    "empty effect": _disposition_archive([_disposing(effect="")]),
    "effect in another case": _disposition_archive([_disposing(effect="not_current_head")]),
    "another effect with a path that is not text": _disposition_archive([_disposing(path=None, effect="KEPT")]),
    "another record": _disposition_archive([_disposing(path=ALIGN_PINNED_REL.replace("pinned", "absent"))]),
    "a log of the same record": _disposition_archive([_disposing(path=ALIGN_GRAPH_REL[: -len("json")] + "log")]),
    "non-ASCII path": _disposition_archive([_disposing(path="reports/evidence/G0/OCOR-DEV-0005.gràph-head.json")]),
    "absolute path": _disposition_archive([_disposing(path="/" + ALIGN_GRAPH_REL)]),
    "path that leaves the tree": _disposition_archive([_disposing(path="../" + ALIGN_GRAPH_REL)]),
    "path with a trailing space": _disposition_archive([_disposing(path=ALIGN_GRAPH_REL + " ")]),
    "path in another case": _disposition_archive([_disposing(path=ALIGN_GRAPH_REL.upper())]),
}


def _alignment_tree(
    root: Path,
    *,
    archive: bytes | None,
    selector: str | None | bool = True,
    stray: bytes | None = None,
) -> str:
    """A tree with one task whose graph head and drift head differ.

    The pinned record is the one the drift selector names. A later record
    supersedes it with an earlier date: the graph follows it and the drift
    selector does not. A second task has one record. ``selector`` is True for
    the script of the repository, None for no script, or the source of a
    stub. Returns the pinned identity.
    """
    pinned = _alignment_pin()
    development = root / "reports" / "development"
    development.mkdir(parents=True)
    (development / "EXECUTION_STATE.json").write_text(
        json.dumps({"completed_evidence_tasks": [ALIGN_TASK, ALIGN_OTHER_TASK]}), encoding="utf-8"
    )
    records = {
        ALIGN_PINNED_REL: {"created_at": "2026-12-02T12:06:50Z", "record_id": pinned, "task_id": ALIGN_TASK},
        ALIGN_GRAPH_REL: {
            "created_at": "2026-12-02T02:47:10Z",
            "record_id": ALIGN_GRAPH_HEAD,
            "supersedes": pinned,
            "task_id": ALIGN_TASK,
        },
        ALIGN_OTHER_REL: {
            "created_at": "2026-12-02T12:06:50Z",
            "record_id": ALIGN_OTHER_HEAD,
            "task_id": ALIGN_OTHER_TASK,
        },
    }
    listed: dict[str, list[dict[str, str]]] = {}
    for rel, body in records.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body, sort_keys=True), encoding="utf-8")
        listed.setdefault(path.parent.as_posix(), []).append({"path": path.name, "task_id": str(body["task_id"])})
    for directory, artifacts in listed.items():
        Path(directory, "MANIFEST.json").write_text(json.dumps({"artifacts": artifacts}), encoding="utf-8")
    if stray is not None:
        (root / ALIGN_STRAY_REL).write_bytes(stray)
    scripts = root / "scripts"
    scripts.mkdir()
    if selector is True:
        (scripts / VALIDATOR.name).write_bytes(VALIDATOR.read_bytes())
    elif isinstance(selector, str):
        (scripts / VALIDATOR.name).write_bytes(selector.encode("utf-8", "surrogateescape"))
    if archive is not None:
        target = root / RECORD_REL
        target.parent.mkdir(parents=True)
        target.write_bytes(archive)
    return pinned


def _load_gate() -> object:
    """The current-head gate as a module, loaded once.

    Its dataclasses look the module up by name while it loads, so the name is
    registered before the body runs.
    """
    import importlib.util

    name = "validate_current_evidence_head_alignment_under_test"
    loaded = sys.modules.get(name)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name, CURRENT_HEAD_GATE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{CURRENT_HEAD_GATE} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def _alignment_result(root: Path) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """The E1 decision of the gate on the working tree ``root``, in this process."""
    gate = _load_gate()
    store = gate.Store(root, None)  # type: ignore[attr-defined]
    status, findings, heads = gate.evaluate(store, "E1", None, None)  # type: ignore[attr-defined]
    return status, [dict(item) for item in findings], dict(heads)


def _alignment_cli(root: Path) -> tuple[int, dict[str, object]]:
    proc = subprocess.run(
        [sys.executable, str(CURRENT_HEAD_GATE), "--root", str(root)],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    payload = json.loads(proc.stdout.decode("utf-8"))
    assert isinstance(payload, dict), proc.stderr
    return proc.returncode, payload


# The path the selector of the repository names for each task of the fixture.
REPOSITORY_SELECTOR_CHOICE: dict[str, str | None] = {
    ALIGN_TASK: ALIGN_PINNED_REL,
    ALIGN_OTHER_TASK: ALIGN_OTHER_REL,
}


def _alignment_graph(pinned: str) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    """Heads of the graph of the fixture, and task and identity of each record by path."""
    heads = {ALIGN_TASK: ALIGN_GRAPH_HEAD, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD}
    record_at = {
        ALIGN_PINNED_REL: (ALIGN_TASK, pinned),
        ALIGN_GRAPH_REL: (ALIGN_TASK, ALIGN_GRAPH_HEAD),
        ALIGN_OTHER_REL: (ALIGN_OTHER_TASK, ALIGN_OTHER_HEAD),
    }
    return heads, record_at


class DisposedHeadAlignmentTests(unittest.TestCase):
    """The disposition of the unit record on the heads of the current-head gate.

    An archive that is there is a presented input of the gate: it is read
    strictly and it is never skipped. A head it disposes as
    ``NOT_CURRENT_HEAD`` is replaced by the head the drift selector names, or
    the task has no current head.
    """

    def _graph(self, pinned: str) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
        return _alignment_graph(pinned)

    def _check(
        self,
        archive: bytes | None,
        selector: str | None | bool,
        drift: dict[str, str | None] | None,
        stray: bytes | None = None,
    ) -> tuple[str, list[dict[str, str]], dict[str, str]]:
        """Run the gate on one tree and compare it with the oracle."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=selector, stray=stray)
            heads, record_at = self._graph(pinned)
            if drift is None:
                drift = dict(REPOSITORY_SELECTOR_CHOICE)
            expected = alignment_oracle(
                disposed_paths_oracle(archive is not None, archive), heads, record_at, drift
            )
            observed = _alignment_result(root)
        self.assertEqual(expected, observed)
        return observed

    def test_disposed_graph_head_becomes_the_drift_head(self) -> None:
        pinned = _alignment_pin()
        for name, archive in ARCHIVES_DISPOSING.items():
            with self.subTest(archive=name):
                status, findings, heads = self._check(archive, True, None)
                self.assertEqual("PASS", status)
                self.assertEqual([], findings)
                self.assertEqual({ALIGN_TASK: pinned, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD}, heads)

    def test_absent_or_silent_archive_keeps_the_graph_head(self) -> None:
        cases: dict[str, bytes | None] = {"absent": None, **ARCHIVES_SILENT}
        for name, archive in cases.items():
            for selector in (True, None):
                with self.subTest(archive=name, selector=selector):
                    status, findings, heads = self._check(archive, selector, {})
                    self.assertEqual("PASS", status)
                    self.assertEqual([], findings)
                    self.assertEqual({ALIGN_TASK: ALIGN_GRAPH_HEAD, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD}, heads)

    def test_archive_that_is_not_the_archive_is_unreadable(self) -> None:
        for name, archive in ARCHIVES_UNREADABLE.items():
            with self.subTest(archive=name):
                self.assertIsNone(disposed_paths_oracle(True, archive))
                status, findings, heads = self._check(archive, True, None)
                self.assertEqual("FAIL", status)
                self.assertEqual(UNREADABLE_ARCHIVE, findings)
                self.assertEqual({}, heads)

    def test_archive_name_that_gives_no_bytes_is_unreadable(self) -> None:
        def directory(target: Path) -> None:
            target.mkdir(parents=True)

        def dangling(target: Path) -> None:
            target.parent.mkdir(parents=True)
            target.symlink_to(target.parent / "absent.json")

        def looping(target: Path) -> None:
            target.parent.mkdir(parents=True)
            target.symlink_to(target)

        for name, make in (("directory", directory), ("dangling link", dangling), ("link to itself", looping)):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                _alignment_tree(root, archive=None)
                make(root / RECORD_REL)
                self.assertEqual(("FAIL", UNREADABLE_ARCHIVE, {}), _alignment_result(root))

    def test_parent_of_the_archive_that_is_a_file_is_absence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _alignment_tree(root, archive=None)
            parent = (root / RECORD_REL).parent
            parent.parent.mkdir(parents=True)
            parent.write_bytes(b"not a directory\n")
            status, findings, heads = _alignment_result(root)
        self.assertEqual(("PASS", []), (status, findings))
        self.assertEqual(ALIGN_GRAPH_HEAD, heads[ALIGN_TASK])

    def test_disposed_head_without_a_drift_identity_has_no_current_head(self) -> None:
        archive = ARCHIVES_DISPOSING["row in the history"]
        for name, selector in SELECTORS_WITHOUT_IDENTITY.items():
            with self.subTest(selector=name):
                status, findings, heads = self._check(archive, selector, {})
                self.assertEqual("FAIL", status)
                self.assertEqual(NO_CURRENT_HEAD, findings)
                self.assertEqual({}, heads)
        stray = _selector_stub(_STUB_DISCOVER, _STUB_STRAY)
        for name, body in CHOSEN_WITHOUT_IDENTITY.items():
            with self.subTest(chosen=name):
                status, findings, heads = self._check(archive, stray, {}, stray=body)
                self.assertEqual("FAIL", status)
                self.assertEqual(NO_CURRENT_HEAD, findings)
                self.assertEqual({}, heads)

    def test_a_chosen_file_outside_the_graph_names_no_head(self) -> None:
        """An identity the graph does not hold is never published as a head."""
        archive = ARCHIVES_DISPOSING["row in the history"]
        stray = _selector_stub(_STUB_DISCOVER, _STUB_STRAY)
        pinned = _alignment_pin()
        bodies = dict(CHOSEN_WITH_IDENTITY)
        # The stray file may even repeat the identity of a record of the graph.
        bodies["identity of the pinned record"] = (json.dumps({"record_id": pinned}).encode(), pinned)
        bodies["identity of the disposed record"] = (json.dumps({"record_id": ALIGN_GRAPH_HEAD}).encode(), ALIGN_GRAPH_HEAD)
        for name, (body, identity) in bodies.items():
            with self.subTest(chosen=name):
                status, findings, heads = self._check(archive, stray, {ALIGN_TASK: ALIGN_STRAY_REL}, stray=body)
                self.assertEqual("FAIL", status)
                self.assertEqual(NO_CURRENT_HEAD, findings)
                self.assertEqual({}, heads)
                self.assertNotIn(identity, heads.values())

    def test_only_a_record_of_the_task_in_the_graph_replaces_a_disposed_head(self) -> None:
        archive = ARCHIVES_DISPOSING["row in the history"]
        pinned = _alignment_pin()
        chosen_pinned = _selector_stub(_STUB_DISCOVER, _STUB_PINNED)
        status, findings, heads = self._check(archive, chosen_pinned, {ALIGN_TASK: ALIGN_PINNED_REL})
        self.assertEqual(("PASS", [], pinned), (status, findings, heads[ALIGN_TASK]))
        for name, body, chosen in (
            ("the record of another task", _STUB_OTHER_TASK, ALIGN_OTHER_REL),
            ("the disposed record", _STUB_DISPOSED, ALIGN_GRAPH_REL),
            ("a manifest of the directory", "return paths[0].parent / 'MANIFEST.json'", "reports/evidence/G0/MANIFEST.json"),
            ("a path outside the tree", "return Path('/') / 'OCOR-DEV-0005.pinned.json'", None),
            ("the same name in another directory", "return paths[0].parent.parent / 'OCOR-DEV-0005.pinned.json'", "reports/evidence/OCOR-DEV-0005.pinned.json"),
        ):
            with self.subTest(chosen=name):
                selector = _selector_stub(_STUB_DISCOVER, body)
                status, findings, heads = self._check(archive, selector, {ALIGN_TASK: chosen})
                self.assertEqual(("FAIL", NO_CURRENT_HEAD, {}), (status, findings, heads))

    def test_selector_is_consulted_only_for_a_disposed_head(self) -> None:
        # The selector runs on a copy of the records, so it leaves its mark in a
        # directory the test names, outside every tree. One mark for each consultation.
        for name, archive, expected in (
            ("silent", ARCHIVES_SILENT["another effect"], 0),
            ("absent", None, 0),
            ("disposing", ARCHIVES_DISPOSING["row in the history"], 1),
        ):
            with self.subTest(archive=name), tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
                root = Path(tmp)
                consulted = Path(outside) / "CONSULTED"
                discover = f"open({str(consulted)!r}, 'a').write('x'); " + _STUB_DISCOVER
                selector = _selector_stub(discover, _STUB_PINNED)
                pinned = _alignment_tree(root, archive=archive, selector=selector)
                status, findings, heads = _alignment_result(root)
                self.assertEqual(("PASS", []), (status, findings))
                self.assertEqual(ALIGN_OTHER_HEAD, heads[ALIGN_OTHER_TASK])
                self.assertEqual(pinned if expected else ALIGN_GRAPH_HEAD, heads[ALIGN_TASK])
                self.assertEqual(expected, len(consulted.read_text()) if consulted.exists() else 0)
                self.assertEqual([VALIDATOR.name], sorted(path.name for path in (root / "scripts").iterdir()))
                # The same count on the bytes in memory and on their graph: one consultation for each decision.
                gate = _load_gate()
                files = _tree_files(root)
                for store in ("memory", "graph"):
                    consulted.unlink(missing_ok=True)
                    if store == "memory":
                        again = gate.evaluate(gate.Store(NOWHERE, None, files), "E1", None, None)  # type: ignore[attr-defined]
                        observed = (again[0], [dict(item) for item in again[1]], dict(again[2]))
                    else:
                        observed = _unpacked(gate.select_graph(_graph_of(files))["entries"]["E1"])  # type: ignore[attr-defined]
                    with self.subTest(archive=name, store=store):
                        self.assertEqual((status, findings, heads), observed)
                        if store == "memory":
                            self.assertEqual(expected, len(consulted.read_text()) if consulted.exists() else 0)

    def test_replacement_is_the_record_id_of_a_readable_record_of_the_task(self) -> None:
        """The rule on its own: the gate takes the identity from a record of its graph."""
        gate = _load_gate()

        def record(path: str, task: str, identity: str | None, unreadable: bool = False) -> object:
            return gate.Rec(path, task, identity, None, ALIGN_COMMIT, b"{}", unreadable)  # type: ignore[attr-defined]

        graph = [
            record(ALIGN_PINNED_REL, ALIGN_TASK, "PINNED"),
            record(ALIGN_GRAPH_REL, ALIGN_TASK, ALIGN_GRAPH_HEAD),
            record(ALIGN_OTHER_REL, ALIGN_OTHER_TASK, ALIGN_OTHER_HEAD),
            record("reports/evidence/G0/OCOR-DEV-0005.commit-only.json", ALIGN_TASK, None),
            record("reports/evidence/G0/OCOR-DEV-0005.empty-identity.json", ALIGN_TASK, ""),
            record("reports/evidence/G0/OCOR-DEV-0005.unreadable.json", ALIGN_TASK, "UNREADABLE", True),
        ]
        disposed = {ALIGN_GRAPH_REL}
        cases: tuple[tuple[str, str | None, str | None], ...] = (
            ("a record of the task", ALIGN_PINNED_REL, "PINNED"),
            ("no choice", None, None),
            ("the disposed record", ALIGN_GRAPH_REL, None),
            ("a record of another task", ALIGN_OTHER_REL, None),
            ("a record with a commit and no identity", "reports/evidence/G0/OCOR-DEV-0005.commit-only.json", None),
            ("a record with an empty identity", "reports/evidence/G0/OCOR-DEV-0005.empty-identity.json", None),
            ("an unreadable record", "reports/evidence/G0/OCOR-DEV-0005.unreadable.json", None),
            ("a file outside the graph", ALIGN_STRAY_REL, None),
            ("the same path in another case", ALIGN_PINNED_REL.upper(), None),
        )
        record_at = {ALIGN_PINNED_REL: (ALIGN_TASK, "PINNED"), ALIGN_GRAPH_REL: (ALIGN_TASK, ALIGN_GRAPH_HEAD), ALIGN_OTHER_REL: (ALIGN_OTHER_TASK, ALIGN_OTHER_HEAD)}
        for label, chosen, wanted in cases:
            with self.subTest(chosen=label):
                self.assertEqual(wanted, gate._replacement_head(graph, ALIGN_TASK, chosen, disposed))  # type: ignore[attr-defined]
                self.assertEqual(wanted, replacement_oracle(ALIGN_TASK, chosen, disposed, record_at))
        self.assertEqual(ALIGN_GRAPH_HEAD, gate._replacement_head(graph, ALIGN_TASK, ALIGN_GRAPH_REL, set()))  # type: ignore[attr-defined]

    def test_generated_product_matches_the_oracle(self) -> None:
        """Archive classes against selector classes. The oracle decides every case.

        The selector is consulted only for a disposed head. An archive that
        disposes the head meets every selector class. Every other archive
        meets three: the selector of the repository, no selector, and the one
        that exits while it loads.
        """
        pinned = _alignment_pin()
        stray = _selector_stub(_STUB_DISCOVER, _STUB_STRAY)
        self.assertTrue(pinned)
        selectors: list[tuple[str, str | None | bool, dict[str, str | None], bytes | None]] = [
            ("repository selector", True, {ALIGN_TASK: ALIGN_PINNED_REL}, None),
            ("stub that chooses the pinned record", _selector_stub(_STUB_DISCOVER, _STUB_PINNED), {ALIGN_TASK: ALIGN_PINNED_REL}, None),
            ("stub that chooses the record of another task", _selector_stub(_STUB_DISCOVER, _STUB_OTHER_TASK), {ALIGN_TASK: ALIGN_OTHER_REL}, None),
        ]
        selectors.extend((name, source, {}, None) for name, source in SELECTORS_WITHOUT_IDENTITY.items())
        selectors.extend(
            (f"chosen: {name}", stray, {ALIGN_TASK: ALIGN_STRAY_REL}, body) for name, body in CHOSEN_WITHOUT_IDENTITY.items()
        )
        selectors.extend(
            (f"chosen: {name}", stray, {ALIGN_TASK: ALIGN_STRAY_REL}, body)
            for name, (body, _identity) in CHOSEN_WITH_IDENTITY.items()
        )
        few = [
            item
            for item in selectors
            if item[0] in ("repository selector", "no selector script", "selector that exits at import")
        ]
        self.assertEqual(3, len(few))
        archives: list[tuple[str, bytes | None, list[tuple[str, str | None | bool, dict[str, str | None], bytes | None]]]] = [
            ("absent", None, few)
        ]
        archives.extend((f"unreadable: {name}", raw, few) for name, raw in ARCHIVES_UNREADABLE.items())
        archives.extend((f"silent: {name}", raw, few) for name, raw in ARCHIVES_SILENT.items())
        archives.extend((f"disposing: {name}", raw, selectors) for name, raw in ARCHIVES_DISPOSING.items())
        cases = 0
        outcomes: dict[str, int] = {}
        for archive_name, archive, against in archives:
            for selector_name, selector, drift, body in against:
                with self.subTest(archive=archive_name, selector=selector_name):
                    status, findings, _heads = self._check(archive, selector, drift, stray=body)
                    key = status if not findings else findings[0]["code"]
                    outcomes[key] = outcomes.get(key, 0) + 1
                    cases += 1
        self.assertEqual(
            3 * (1 + len(ARCHIVES_UNREADABLE) + len(ARCHIVES_SILENT)) + len(ARCHIVES_DISPOSING) * len(selectors),
            cases,
        )
        self.assertEqual({"NOT_CURRENT_HEAD", "PASS", "UNREADABLE_JSON"}, set(outcomes))

    def test_command_line_reports_the_typed_finding_and_exits_one(self) -> None:
        cases: tuple[tuple[str, bytes | None, str | None | bool, int, str, list[dict[str, str]]], ...] = (
            ("aligned", ARCHIVES_DISPOSING["row in the history"], True, 0, "PASS", []),
            ("unreadable archive", ARCHIVES_UNREADABLE["NaN"], True, 1, "FAIL", UNREADABLE_ARCHIVE),
            ("no drift identity", ARCHIVES_DISPOSING["row in the history"], None, 1, "FAIL", NO_CURRENT_HEAD),
        )
        for name, archive, selector, code, status, findings in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                pinned = _alignment_tree(root, archive=archive, selector=selector)
                observed_code, payload = _alignment_cli(root)
                self.assertEqual(code, observed_code)
                self.assertEqual(
                    {"entry", "findings", "status", "validated_heads"}, set(payload)
                )
                self.assertEqual(status, payload["status"])
                self.assertEqual(findings, payload["findings"])
                heads = {ALIGN_TASK: pinned, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD} if code == 0 else {}
                self.assertEqual(heads, payload["validated_heads"])

def _committed(root: Path) -> str:
    """Commit every file of the tree and return the commit."""
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "ocor-test@example.com")
    _git(root, "config", "user.name", "ocor test")
    return _committed_again(root)


def _named_result(root: Path, commit: str, focus: str) -> tuple[str, list[dict[str, str]], dict[str, str]]:
    """The E2 decision of the gate on one record of the tree of a commit, in this process."""
    gate = _load_gate()
    store = gate.Store(root, commit)  # type: ignore[attr-defined]
    status, findings, heads = gate.evaluate(store, "E2", focus, None)  # type: ignore[attr-defined]
    return status, [dict(item) for item in findings], dict(heads)


NAMED_RECORDS = (ALIGN_PINNED_REL, ALIGN_GRAPH_REL, ALIGN_OTHER_REL)


class NamedRecordAlignmentTests(unittest.TestCase):
    """The disposition of the archive on entry E2: one head on both entries.

    On the tree of one commit the record E1 names for a task is the only
    record of that task that passes E2. The archive, the records and the
    drift selector are those of the commit.
    """

    def _selectors(self) -> list[tuple[str, str | None | bool, dict[str, str | None]]]:
        return [
            ("repository selector", True, dict(REPOSITORY_SELECTOR_CHOICE)),
            ("no selector script", None, {}),
            ("stub that chooses the pinned record", _selector_stub(_STUB_DISCOVER, _STUB_PINNED), {ALIGN_TASK: ALIGN_PINNED_REL}),
            ("stub that chooses the disposed record", _selector_stub(_STUB_DISCOVER, _STUB_DISPOSED), {ALIGN_TASK: ALIGN_GRAPH_REL}),
            ("stub that chooses the record of another task", _selector_stub(_STUB_DISCOVER, _STUB_OTHER_TASK), {ALIGN_TASK: ALIGN_OTHER_REL}),
            ("stub that chooses a file outside the graph", _selector_stub(_STUB_DISCOVER, _STUB_STRAY), {ALIGN_TASK: ALIGN_STRAY_REL}),
            ("selector that exits at import", "raise SystemExit(3)\n", {}),
        ]

    def test_generated_product_matches_the_oracle_and_the_other_entry(self) -> None:
        selectors = self._selectors()
        few = selectors[:2]
        archives: list[tuple[str, bytes | None, list[tuple[str, str | None | bool, dict[str, str | None]]]]] = [
            ("absent", None, few)
        ]
        archives.extend((f"unreadable: {name}", ARCHIVES_UNREADABLE[name], few) for name in ("NaN", "list root", "row is null", "disposing row without a path"))
        archives.extend((f"silent: {name}", ARCHIVES_SILENT[name], few) for name in ("no rows", "another effect", "another record"))
        archives.extend((f"disposing: {name}", raw, selectors) for name, raw in ARCHIVES_DISPOSING.items())
        cases = 0
        outcomes: dict[str, int] = {}
        for archive_name, archive, against in archives:
            for selector_name, selector, drift in against:
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    stray = b'{"record_id": "STRAY-ID"}' if selector_name.endswith("outside the graph") else None
                    pinned = _alignment_tree(root, archive=archive, selector=selector, stray=stray)
                    commit = _committed(root)
                    heads, record_at = _alignment_graph(pinned)
                    disposed = disposed_paths_oracle(archive is not None, archive)
                    first = alignment_oracle(disposed, heads, record_at, drift)
                    passing: dict[str, list[str]] = {}
                    for focus in NAMED_RECORDS:
                        with self.subTest(archive=archive_name, selector=selector_name, record=focus):
                            expected = named_record_oracle(disposed, heads, record_at, drift, focus)
                            observed = _named_result(root, commit, focus)
                            self.assertEqual(expected, observed)
                            cases += 1
                            key = observed[0] if not observed[1] else observed[1][0]["code"]
                            outcomes[key] = outcomes.get(key, 0) + 1
                            for task, identity in observed[2].items():
                                passing.setdefault(task, []).append(identity)
                    with self.subTest(archive=archive_name, selector=selector_name, entries="one head"):
                        # What E1 names on the same tree is the only record that passes E2.
                        self.assertEqual(first, _alignment_result(root))
                        if first[0] == "PASS":
                            self.assertEqual({task: [identity] for task, identity in first[2].items()}, passing)
                        self.assertTrue(all(len(found) == 1 for found in passing.values()), passing)
        self.assertEqual(3 * (2 * 8 + len(ARCHIVES_DISPOSING) * len(selectors)), cases)
        self.assertEqual({"NOT_CURRENT_HEAD", "PASS", "UNREADABLE_JSON"}, set(outcomes))

    def test_the_commit_decides_and_the_working_tree_does_not(self) -> None:
        archive = ARCHIVES_DISPOSING["row in the history"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=True)
            commit = _committed(root)
            disposed_record = ("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": ALIGN_TASK}], {})
            named_record = ("PASS", [], {ALIGN_TASK: pinned})
            self.assertEqual(disposed_record, _named_result(root, commit, ALIGN_GRAPH_REL))
            self.assertEqual(named_record, _named_result(root, commit, ALIGN_PINNED_REL))
            # The working tree loses the archive, the selector and the records.
            (root / RECORD_REL).unlink()
            (root / "scripts" / VALIDATOR.name).write_text("raise SystemExit(3)\n", encoding="utf-8")
            (root / ALIGN_PINNED_REL).write_bytes(b"{")
            (root / ALIGN_GRAPH_REL).unlink()
            self.assertEqual(disposed_record, _named_result(root, commit, ALIGN_GRAPH_REL))
            self.assertEqual(named_record, _named_result(root, commit, ALIGN_PINNED_REL))
            # A later commit without the archive names the head of the graph again.
            later = _committed_again(root)
            self.assertEqual("FAIL", _named_result(root, later, ALIGN_PINNED_REL)[0])

    def test_other_results_of_the_graph_stay(self) -> None:
        archive = ARCHIVES_DISPOSING["row in the history"]
        unreadable = ARCHIVES_UNREADABLE["NaN"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _alignment_tree(root, archive=archive, selector=True)
            (root / "reports/evidence/G0/OCOR-DEV-0005.broken.json").write_bytes(b'{"task_id": "OCOR-DEV-0005", ')
            (root / "notes.json").write_text("{}", encoding="utf-8")
            commit = _committed(root)
            gate = _load_gate()
            for focus, code in (
                ("reports/evidence/G0/OCOR-DEV-0005.absent.json", "UNREADABLE_JSON"),
                ("reports/evidence/G0/OCOR-DEV-0005.broken.json", "UNREADABLE_JSON"),
                ("notes.json", "OUTSIDE_EVIDENCE"),
            ):
                with self.subTest(record=focus):
                    status, findings, heads = _named_result(root, commit, focus)
                    self.assertEqual(("FAIL", {}), (status, heads))
                    self.assertEqual({code}, {item["code"] for item in findings})
            # The same records with an archive that cannot be read: the result of the graph stays.
            (root / RECORD_REL).write_bytes(unreadable)
            later = _committed_again(root)
            for focus, code in (
                ("reports/evidence/G0/OCOR-DEV-0005.absent.json", "UNREADABLE_JSON"),
                ("notes.json", "OUTSIDE_EVIDENCE"),
            ):
                with self.subTest(record=focus, archive="unreadable"):
                    status, findings, heads = _named_result(root, later, focus)
                    self.assertEqual({code}, {item["code"] for item in findings})
            self.assertTrue(callable(gate.evaluate))  # type: ignore[attr-defined]

    def test_command_line_names_one_head_on_both_entries(self) -> None:
        archive = ARCHIVES_DISPOSING["row in the history"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=True)
            commit = _committed(root)
            code, payload = _alignment_cli(root)
            self.assertEqual((0, pinned), (code, payload["validated_heads"][ALIGN_TASK]))  # type: ignore[index]
            for focus, wanted_code, wanted_heads in (
                (ALIGN_PINNED_REL, 0, {ALIGN_TASK: pinned}),
                (ALIGN_GRAPH_REL, 1, {}),
                (ALIGN_OTHER_REL, 0, {ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD}),
            ):
                with self.subTest(record=focus):
                    proc = subprocess.run(
                        [sys.executable, str(CURRENT_HEAD_GATE), "--root", str(root), "--execution-commit", commit, "--record", focus],
                        cwd=ROOT,
                        capture_output=True,
                        check=False,
                    )
                    named = json.loads(proc.stdout.decode("utf-8"))
                    self.assertEqual((wanted_code, "E2", wanted_heads), (proc.returncode, named["entry"], named["validated_heads"]))
                    if wanted_code:
                        self.assertEqual([{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": ALIGN_TASK}], named["findings"])

    def test_a_superseded_record_the_selector_does_not_name_stays_refused(self) -> None:
        """Only the record the drift selector names passes: not every record that is not disposed."""
        archive = ARCHIVES_DISPOSING["row in the history"]
        original_rel = "reports/evidence/G0/OCOR-DEV-0005.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=True)
            # A third record of the task: the original the pinned record supersedes.
            original = {"created_at": "2026-10-01T00:00:00Z", "record_id": "OCOR-DEV-0005-original", "task_id": ALIGN_TASK}
            (root / original_rel).write_text(json.dumps(original, sort_keys=True), encoding="utf-8")
            body = json.loads((root / ALIGN_PINNED_REL).read_text(encoding="utf-8"))
            body["supersedes"] = "OCOR-DEV-0005-original"
            (root / ALIGN_PINNED_REL).write_text(json.dumps(body, sort_keys=True), encoding="utf-8")
            manifest = root / "reports/evidence/G0/MANIFEST.json"
            listed = json.loads(manifest.read_text(encoding="utf-8"))
            listed["artifacts"].append({"path": "OCOR-DEV-0005.json", "task_id": ALIGN_TASK})
            manifest.write_text(json.dumps(listed), encoding="utf-8")
            commit = _committed(root)
            refused = ("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": ALIGN_TASK}], {})
            self.assertEqual(("PASS", [], pinned), (*_alignment_result(root)[:2], _alignment_result(root)[2][ALIGN_TASK]))
            self.assertEqual(("PASS", [], {ALIGN_TASK: pinned}), _named_result(root, commit, ALIGN_PINNED_REL))
            self.assertEqual(refused, _named_result(root, commit, original_rel))
            self.assertEqual(refused, _named_result(root, commit, ALIGN_GRAPH_REL))

    def test_the_copy_of_the_commit_never_leaves_its_directory(self) -> None:
        gate = _load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "copy"
            root.mkdir()
            for relative in ("../outside.json", "a/../../outside.json", "a/../b.json", "/absolute.json", "", ".", ".."):
                with self.subTest(refused=relative):
                    self.assertFalse(gate._write_under(root, relative, b"{}"))  # type: ignore[attr-defined]
            self.assertEqual([], sorted(path.name for path in root.rglob("*")))
            self.assertEqual(["copy"], sorted(path.name for path in Path(tmp).iterdir()))
            for relative, written in (("a/b.json", "a/b.json"), ("a/./c.json", "a/c.json"), ("d.json", "d.json")):
                with self.subTest(written=relative):
                    self.assertTrue(gate._write_under(root, relative, b"{}"))  # type: ignore[attr-defined]
                    self.assertEqual(b"{}", (root / written).read_bytes())
            self.assertEqual(["copy"], sorted(path.name for path in Path(tmp).iterdir()))

    def test_every_git_command_of_the_gate_has_a_limit_of_time(self) -> None:
        gate = _load_gate()
        archive = ARCHIVES_DISPOSING["row in the history"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _alignment_tree(root, archive=archive, selector=True)
            commit = _committed(root)
            limits: list[object] = []
            real = subprocess.run

            def recording(command: list[str], **options: object) -> object:
                limits.append(options.get("timeout"))
                return real(command, **options)  # type: ignore[call-overload]

            store = gate.Store(root, commit)  # type: ignore[attr-defined]
            with mock.patch.object(subprocess, "run", recording):
                self.assertIsNotNone(store.read(ALIGN_PINNED_REL))
                self.assertEqual(True, store.read_present(RECORD_REL)[0])
                self.assertIn(ALIGN_PINNED_REL, store.files("reports/evidence"))
            # One command reads a blob, two tell presence and read, one lists the tree.
            self.assertEqual([120, 120, 120, 120], limits)
            self.assertEqual(120, gate.GIT_TIMEOUT_SECONDS)  # type: ignore[attr-defined]
            for failure in (subprocess.TimeoutExpired(["git"], 120), subprocess.SubprocessError("git"), FileNotFoundError("git")):
                with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                    silent = gate.Store(root, commit)  # type: ignore[attr-defined]
                    self.assertIsNone(silent.read(ALIGN_PINNED_REL))
                    self.assertEqual((True, None), silent.read_present(RECORD_REL))
                    self.assertEqual([], silent.files("reports/evidence"))
                    self.assertEqual(["reports/evidence"], silent.enumeration_errors)
                    status, findings, heads = gate.evaluate(gate.Store(root, commit), "E2", ALIGN_PINNED_REL, None)  # type: ignore[attr-defined]
                    self.assertEqual(("FAIL", {}), (status, heads))
                    self.assertEqual({"UNREADABLE_JSON"}, {item["code"] for item in findings})

    def test_a_listing_of_git_that_is_cut_or_holds_an_empty_name_is_an_enumeration_error(self) -> None:
        """The listing of a commit is a list of Git separated by NUL: it is read whole or not at all."""
        gate = _load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _alignment_tree(root, archive=None, selector=True)
            commit = _committed(root)
            real = subprocess.run
            listed = real(["git", "ls-tree", "-r", "-z", "--name-only", commit], cwd=root, capture_output=True, check=True).stdout
            self.assertTrue(listed.endswith(b"\0"))
            wanted = sorted(name.decode() for name in listed[:-1].split(b"\0") if name.startswith(b"reports/evidence/"))
            self.assertEqual(5, len(wanted))

            def answering(stdout: bytes) -> object:
                def run(command: list[str], **options: object) -> object:
                    if command[:2] == ["git", "ls-tree"] and "-r" in command:
                        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr=b"")
                    return real(command, **options)  # type: ignore[call-overload]

                return run

            store = gate.Store(root, commit)  # type: ignore[attr-defined]
            self.assertEqual((wanted, []), (store.files("reports/evidence"), store.enumeration_errors))
            with mock.patch.object(subprocess, "run", answering(b"")):
                empty = gate.Store(root, commit)  # type: ignore[attr-defined]
                self.assertEqual(([], []), (empty.files("reports/evidence"), empty.enumeration_errors))
            refused = {
                "without the final NUL": listed[:-1],
                "one more NUL at the end": listed + b"\0",
                "a NUL at the start": b"\0" + listed,
                "an empty name in the middle": listed.replace(b"\0", b"\0\0", 1),
                "a lone NUL": b"\0",
                "one name without NUL": b"reports/evidence/G0/OCOR-DEV-0005.pinned.json",
            }
            for label, stdout in refused.items():
                with self.subTest(listing=label), mock.patch.object(subprocess, "run", answering(stdout)):
                    cut = gate.Store(root, commit)  # type: ignore[attr-defined]
                    self.assertEqual([], cut.files("reports/evidence"))
                    self.assertEqual(["reports/evidence"], cut.enumeration_errors)
                    status, findings, heads = gate.evaluate(gate.Store(root, commit), "E2", ALIGN_GRAPH_REL, None)  # type: ignore[attr-defined]
                    self.assertEqual(("FAIL", {}), (status, heads))
                    self.assertIn("UNREADABLE_JSON", {item["code"] for item in findings})

    def test_a_git_that_does_not_answer_never_passes_a_record(self) -> None:
        gate = _load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repository"
            root.mkdir()
            _alignment_tree(root, archive=None, selector=True)
            commit = _committed(root)
            self.assertEqual("PASS", _named_result(root, commit, ALIGN_GRAPH_REL)[0])
            silent = Path(tmp) / "bin"
            silent.mkdir()
            fake = silent / "git"
            fake.write_text("#!/bin/sh\nsleep 3\nexit 0\n", encoding="utf-8")
            fake.chmod(0o755)
            started = time.monotonic()
            with (
                mock.patch.dict(os.environ, {"PATH": f"{silent}{os.pathsep}{os.environ['PATH']}"}),
                mock.patch.object(gate, "GIT_TIMEOUT_SECONDS", 0.2, create=True),
            ):
                status, findings, heads = _named_result(root, commit, ALIGN_GRAPH_REL)
            elapsed = time.monotonic() - started
        self.assertEqual(("FAIL", {}), (status, heads))
        self.assertEqual({"UNREADABLE_JSON"}, {item["code"] for item in findings})
        self.assertLess(elapsed, 6.0)

    def test_repository_records_have_one_head_on_both_entries(self) -> None:
        """The three disposed records of the repository at its head commit."""
        commit = _git(ROOT, "rev-parse", "HEAD").stdout.decode("ascii").strip()
        gate = _load_gate()
        for task, identity in A1_HEADS.items():
            group = {"OCOR-DEV-0005": "G0", "OCOR-DEV-0050": "G5", "OCOR-DEV-0082": "G2"}[task]
            disposed = f"reports/evidence/{group}/{task}.requalified-rem0066-repair4.json"
            with self.subTest(task=task, record="disposed"):
                status, findings, heads = gate.evaluate(gate.Store(ROOT, commit), "E2", disposed, None)  # type: ignore[attr-defined]
                self.assertEqual(("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": task}], {}), (status, [dict(item) for item in findings], dict(heads)))
            if task != "OCOR-DEV-0005":
                continue
            named = f"reports/evidence/{group}/{task}.requalified-evidence-inputs-a1.json"
            with self.subTest(task=task, record="named by the drift validator"):
                status, findings, heads = gate.evaluate(gate.Store(ROOT, commit), "E2", named, None)  # type: ignore[attr-defined]
                self.assertEqual(("PASS", [], {task: identity}), (status, [dict(item) for item in findings], dict(heads)))


def _committed_again(root: Path) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "later tree of the fixture")
    return _git(root, "rev-parse", "HEAD").stdout.decode("ascii").strip()


RECONCILIATION_DIR_REL = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation"
SELECTOR_REL = "scripts/validate_evidence_input_drift.py"
STATE_REL = "reports/development/EXECUTION_STATE.json"
NOWHERE = Path("/nonexistent-root-of-a-store-in-memory")


def _tree_files(root: Path, bodies: bool = True) -> dict[str, bytes]:
    """Every regular file of a tree the gate reads, by its relative path.

    The state, the evidence directory, the reconciliations, the archive and
    the drift selector. Without ``bodies`` a file of the evidence directory
    that is not JSON is presented with no bytes: the gate reads its name only.
    """
    files: dict[str, bytes] = {}
    for relative in (STATE_REL, RECORD_REL, SELECTOR_REL):
        path = root / relative
        if path.is_file() and not path.is_symlink():
            files[relative] = path.read_bytes()
    for prefix in ("reports/evidence", RECONCILIATION_DIR_REL):
        for path in sorted((root / prefix).rglob("*")):
            if path.is_file() and not path.is_symlink():
                relative = path.relative_to(root).as_posix()
                files[relative] = path.read_bytes() if bodies or relative.endswith(".json") else b""
    return files


def _graph_of(files: dict[str, bytes]) -> dict[str, object]:
    """The explicit graph of the same files, each node in the collection its path gives it."""
    state = json.loads(files[STATE_REL].decode("utf-8"))
    records: list[dict[str, object]] = []
    manifests: list[dict[str, object]] = []
    reconciliations: list[dict[str, object]] = []
    for relative, raw in files.items():
        node: dict[str, object] = {"path": relative, "raw": raw}
        if relative.startswith("reports/evidence/"):
            (manifests if relative.endswith("/MANIFEST.json") else records).append(node)
        elif relative.startswith(RECONCILIATION_DIR_REL + "/"):
            reconciliations.append(node)
    graph: dict[str, object] = {
        "completed": state["completed_evidence_tasks"],
        "records": records,
        "manifests": manifests,
        "reconciliations": reconciliations,
    }
    if RECORD_REL in files:
        graph["archive"] = files[RECORD_REL]
    if SELECTOR_REL in files:
        graph["selector"] = files[SELECTOR_REL]
    return graph


Decision = tuple[str, list[dict[str, str]], dict[str, str]]


def _unpacked(packed: object) -> Decision:
    assert isinstance(packed, dict), packed
    return str(packed["status"]), [dict(item) for item in packed["findings"]], dict(packed["validated_heads"])


def _every_store(root: Path, focus: str | None) -> dict[str, Decision]:
    """The decision of one entry on the working tree, on the same files in memory and on their graph."""
    gate = _load_gate()
    files = _tree_files(root)
    entry = "E1" if focus is None else "E2"
    decisions: dict[str, Decision] = {}
    for name, store in (
        ("working tree", gate.Store(root, None)),  # type: ignore[attr-defined]
        ("memory", gate.Store(NOWHERE, None, files)),  # type: ignore[attr-defined]
    ):
        status, findings, heads = gate.evaluate(store, entry, focus, None)  # type: ignore[attr-defined]
        decisions[name] = (status, [dict(item) for item in findings], dict(heads))
    entries = gate.select_graph(_graph_of(files))["entries"]  # type: ignore[attr-defined]
    decisions["graph"] = _unpacked(entries["E1"] if focus is None else entries["E2"][focus])
    return decisions


class OneDecisionOnEveryStoreTests(unittest.TestCase):
    """The disposition of the archive is part of the decision on the graph.

    The working tree, the same bytes held in memory and the explicit graph of
    those bytes give one decision on each entry. No reader of the graph
    receives as the current head a record the archive disposes.
    """

    def _selectors(self) -> list[tuple[str, str | None | bool, dict[str, str | None]]]:
        return [
            ("repository selector", True, dict(REPOSITORY_SELECTOR_CHOICE)),
            ("no selector script", None, {}),
            ("stub that chooses the pinned record", _selector_stub(_STUB_DISCOVER, _STUB_PINNED), {ALIGN_TASK: ALIGN_PINNED_REL}),
            ("stub that chooses the disposed record", _selector_stub(_STUB_DISCOVER, _STUB_DISPOSED), {ALIGN_TASK: ALIGN_GRAPH_REL}),
            ("stub that chooses the record of another task", _selector_stub(_STUB_DISCOVER, _STUB_OTHER_TASK), {ALIGN_TASK: ALIGN_OTHER_REL}),
            ("stub that chooses a file outside the graph", _selector_stub(_STUB_DISCOVER, _STUB_STRAY), {ALIGN_TASK: ALIGN_STRAY_REL}),
            ("selector that exits at import", "raise SystemExit(3)\n", {}),
            ("selector that is not UTF-8", "\udcff", {}),
        ]

    def test_generated_product_gives_one_decision_on_every_store(self) -> None:
        selectors = self._selectors()
        few = selectors[:2]
        archives: list[tuple[str, bytes | None, list[tuple[str, str | None | bool, dict[str, str | None]]]]] = [
            ("absent", None, few)
        ]
        archives.extend((f"unreadable: {name}", raw, few) for name, raw in ARCHIVES_UNREADABLE.items())
        archives.extend((f"silent: {name}", raw, few) for name, raw in ARCHIVES_SILENT.items())
        archives.extend((f"disposing: {name}", raw, selectors) for name, raw in ARCHIVES_DISPOSING.items())
        cases = 0
        outcomes: dict[str, int] = {}
        for archive_name, archive, against in archives:
            for selector_name, selector, drift in against:
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    stray = b'{"record_id": "STRAY-ID"}' if selector_name.endswith("outside the graph") else None
                    pinned = _alignment_tree(root, archive=archive, selector=selector, stray=stray)
                    heads, record_at = _alignment_graph(pinned)
                    disposed = disposed_paths_oracle(archive is not None, archive)
                    for focus in (None, *NAMED_RECORDS):
                        if focus is None:
                            expected = alignment_oracle(disposed, heads, record_at, drift)
                        else:
                            expected = named_record_oracle(disposed, heads, record_at, drift, focus)
                        for store, observed in _every_store(root, focus).items():
                            with self.subTest(archive=archive_name, selector=selector_name, record=focus, store=store):
                                self.assertEqual(expected, observed)
                                cases += 1
                                key = observed[0] if not observed[1] else observed[1][0]["code"]
                                outcomes[key] = outcomes.get(key, 0) + 1
        trees = 2 * (1 + len(ARCHIVES_UNREADABLE) + len(ARCHIVES_SILENT)) + len(ARCHIVES_DISPOSING) * len(selectors)
        self.assertEqual(EVERY_STORE_TREES, trees)
        self.assertEqual(trees * 4 * 3, cases)
        self.assertEqual({"NOT_CURRENT_HEAD", "PASS", "UNREADABLE_JSON"}, set(outcomes))

    def test_a_graph_presents_the_archive_and_the_selector_as_bytes(self) -> None:
        gate = _load_gate()
        archive = ARCHIVES_DISPOSING["row in the history"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=True)
            graph = _graph_of(_tree_files(root))
        aligned = ("PASS", [], {ALIGN_TASK: pinned, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD})
        graph_heads = ("PASS", [], {ALIGN_TASK: ALIGN_GRAPH_HEAD, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD})
        no_head = ("FAIL", list(NO_CURRENT_HEAD), {})
        unreadable = ("FAIL", list(UNREADABLE_ARCHIVE), {})
        self.assertEqual(aligned, _unpacked(gate.select_graph(graph)["entries"]["E1"]))  # type: ignore[attr-defined]
        # A graph that does not present the archive is a tree without the archive.
        without = {key: value for key, value in graph.items() if key != "archive"}
        self.assertEqual(graph_heads, _unpacked(gate.select_graph(without)["entries"]["E1"]))  # type: ignore[attr-defined]
        # An archive that is presented and is not bytes is there and gives no bytes.
        for name, value in (("null", None), ("text", archive.decode("utf-8")), ("number", 7), ("list", [archive]), ("object", {"raw": archive}), ("true", True), ("bytearray", bytearray(archive))):
            with self.subTest(archive=name):
                self.assertEqual(unreadable, _unpacked(gate.select_graph({**graph, "archive": value})["entries"]["E1"]))  # type: ignore[attr-defined]
                named = _unpacked(gate.select_graph({**graph, "archive": value})["entries"]["E2"][ALIGN_PINNED_REL])  # type: ignore[attr-defined]
                self.assertEqual(("FAIL", [{"code": "UNREADABLE_JSON", "entry": "E2", "task_id": "UNSCOPED"}], {}), named)
        # A selector that is not presented as bytes names no record: the disposed head has no successor.
        absent = {key: value for key, value in graph.items() if key != "selector"}
        selectors: list[tuple[str, dict[str, object]]] = [("absent", absent)]
        selectors.extend(
            (name, {**graph, "selector": value})
            for name, value in (("null", None), ("text", "x = 1"), ("number", 7), ("list", []), ("true", True), ("empty", b""))
        )
        for name, presented in selectors:
            with self.subTest(selector=name):
                entries = gate.select_graph(presented)["entries"]  # type: ignore[attr-defined]
                self.assertEqual(no_head, _unpacked(entries["E1"]))
                for focus in (ALIGN_PINNED_REL, ALIGN_GRAPH_REL):
                    self.assertEqual(
                        ("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": ALIGN_TASK}], {}),
                        _unpacked(entries["E2"][focus]),
                    )
                self.assertEqual(("PASS", [], {ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD}), _unpacked(entries["E2"][ALIGN_OTHER_REL]))

    def test_the_graph_decision_does_not_read_the_working_tree(self) -> None:
        gate = _load_gate()
        archive = ARCHIVES_DISPOSING["row in the history"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pinned = _alignment_tree(root, archive=archive, selector=True)
            files = _tree_files(root)
        # The tree is gone. The bytes in memory and their graph still decide.
        self.assertFalse(root.exists())
        aligned = ("PASS", [], {ALIGN_TASK: pinned, ALIGN_OTHER_TASK: ALIGN_OTHER_HEAD})
        status, findings, heads = gate.evaluate(gate.Store(NOWHERE, None, files), "E1", None, None)  # type: ignore[attr-defined]
        self.assertEqual(aligned, (status, [dict(item) for item in findings], dict(heads)))
        self.assertEqual(aligned, _unpacked(gate.select_graph(_graph_of(files))["entries"]["E1"]))  # type: ignore[attr-defined]

    def _shared_identity_tree(self, root: Path, disposed_rel: str) -> None:
        """Two tasks, one record each, and both records carry the same local identity."""
        development = root / "reports" / "development"
        development.mkdir(parents=True)
        (development / "EXECUTION_STATE.json").write_text(
            json.dumps({"completed_evidence_tasks": [ALIGN_TASK, ALIGN_OTHER_TASK]}), encoding="utf-8"
        )
        for rel, task in ((SHARED_FIRST_REL, ALIGN_TASK), (SHARED_SECOND_REL, ALIGN_OTHER_TASK)):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            body = {"created_at": "2026-12-02T12:06:50Z", "record_id": SHARED_IDENTITY, "task_id": task}
            path.write_text(json.dumps(body, sort_keys=True), encoding="utf-8")
            (path.parent / "MANIFEST.json").write_text(
                json.dumps({"artifacts": [{"path": path.name, "task_id": task}]}), encoding="utf-8"
            )
        scripts = root / "scripts"
        scripts.mkdir()
        (scripts / VALIDATOR.name).write_bytes(VALIDATOR.read_bytes())
        target = root / RECORD_REL
        target.parent.mkdir(parents=True)
        target.write_bytes(_disposition_archive([_disposing(path=disposed_rel)]))

    def test_a_disposition_reaches_only_the_task_of_the_disposed_record(self) -> None:
        record_at = {SHARED_FIRST_REL: (ALIGN_TASK, SHARED_IDENTITY), SHARED_SECOND_REL: (ALIGN_OTHER_TASK, SHARED_IDENTITY)}
        heads = {ALIGN_TASK: SHARED_IDENTITY, ALIGN_OTHER_TASK: SHARED_IDENTITY}
        drift: dict[str, str | None] = {ALIGN_TASK: SHARED_FIRST_REL, ALIGN_OTHER_TASK: SHARED_SECOND_REL}
        for disposed_rel, task in ((SHARED_FIRST_REL, ALIGN_TASK), (SHARED_SECOND_REL, ALIGN_OTHER_TASK)):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._shared_identity_tree(root, disposed_rel)
                refused = ("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E1", "task_id": task}], {})
                self.assertEqual(refused, alignment_oracle({disposed_rel}, heads, record_at, drift))
                for store, observed in _every_store(root, None).items():
                    with self.subTest(disposed=disposed_rel, store=store, entry="E1"):
                        self.assertEqual(refused, observed)
                for focus, (owner, identity) in record_at.items():
                    expected = named_record_oracle({disposed_rel}, heads, record_at, drift, focus)
                    self.assertEqual("FAIL" if focus == disposed_rel else "PASS", expected[0])
                    for store, observed in _every_store(root, focus).items():
                        with self.subTest(disposed=disposed_rel, store=store, record=focus):
                            self.assertEqual(expected, observed)
                            if focus != disposed_rel:
                                self.assertEqual({owner: identity}, observed[2])

    def test_the_order_of_the_records_does_not_choose_the_task(self) -> None:
        gate = _load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._shared_identity_tree(root, SHARED_SECOND_REL)
            graph = _graph_of(_tree_files(root))
        refused = ("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E1", "task_id": ALIGN_OTHER_TASK}], {})
        records = list(graph["records"])  # type: ignore[call-overload]
        self.assertEqual(2, len(records))
        for order in (records, records[::-1]):
            with self.subTest(first=order[0]["path"]):
                self.assertEqual(refused, _unpacked(gate.select_graph({**graph, "records": order})["entries"]["E1"]))  # type: ignore[attr-defined]

    def test_a_disposed_head_without_a_record_identifier_is_disposed(self) -> None:
        """The identity of a head can come from its reconciliation. Its path is disposed all the same."""
        reconciled = "OCOR-DEV-0005-reconciled"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            development = root / "reports" / "development"
            development.mkdir(parents=True)
            (development / "EXECUTION_STATE.json").write_text(
                json.dumps({"completed_evidence_tasks": [ALIGN_TASK]}), encoding="utf-8"
            )
            record = root / SHARED_FIRST_REL
            record.parent.mkdir(parents=True)
            record.write_text(
                json.dumps({"commit": ALIGN_COMMIT, "created_at": "2026-12-02T12:06:50Z", "task_id": ALIGN_TASK}, sort_keys=True),
                encoding="utf-8",
            )
            (record.parent / "MANIFEST.json").write_text(
                json.dumps({"artifacts": [{"path": record.name, "task_id": ALIGN_TASK}]}), encoding="utf-8"
            )
            reconciliation = root / RECONCILIATION_DIR_REL / f"{ALIGN_TASK}.json"
            reconciliation.parent.mkdir(parents=True)
            reconciliation.write_text(
                json.dumps(
                    {
                        "reconciles": {SHARED_FIRST_REL: reconciled},
                        "remaining_head": reconciled,
                        "selection_proof": {"selected_path": SHARED_FIRST_REL},
                        "supersedes": [],
                    }
                ),
                encoding="utf-8",
            )
            scripts = root / "scripts"
            scripts.mkdir()
            (scripts / VALIDATOR.name).write_bytes(VALIDATOR.read_bytes())
            # Without the archive the reconciled identity is the head, on every store.
            for store, observed in _every_store(root, None).items():
                with self.subTest(store=store, archive="absent"):
                    self.assertEqual(("PASS", [], {ALIGN_TASK: reconciled}), observed)
            (root / RECORD_REL).parent.mkdir(parents=True)
            (root / RECORD_REL).write_bytes(_disposition_archive([_disposing(path=SHARED_FIRST_REL)]))
            for store, observed in _every_store(root, None).items():
                with self.subTest(store=store, entry="E1"):
                    self.assertEqual(("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E1", "task_id": ALIGN_TASK}], {}), observed)
            for store, observed in _every_store(root, SHARED_FIRST_REL).items():
                with self.subTest(store=store, entry="E2"):
                    self.assertEqual(("FAIL", [{"code": "NOT_CURRENT_HEAD", "entry": "E2", "task_id": ALIGN_TASK}], {}), observed)

    def test_the_selector_answers_for_the_list_of_records_it_is_asked_on(self) -> None:
        """One disposition, two lists of records: the answer for one list is never given for the other."""
        gate = _load_gate()
        selector = _selector_stub(
            "return {'OCOR-DEV-0005': sorted((evidence_dir / 'G0').glob('*.json'))}",
            "return paths[-1]",
        ).encode()

        def record(name: str) -> object:
            return gate.Rec(f"reports/evidence/G0/{name}", ALIGN_TASK, name, None, ALIGN_COMMIT, b"{}", False)  # type: ignore[attr-defined]

        first = "reports/evidence/G0/OCOR-DEV-0005.a.json"
        second = "reports/evidence/G0/OCOR-DEV-0005.b.json"
        one = [record("OCOR-DEV-0005.a.json")]
        two = [record("OCOR-DEV-0005.a.json"), record("OCOR-DEV-0005.b.json")]
        asked: list[str] = []

        def presented() -> bytes:
            asked.append("selector")
            return selector

        disposition = gate.Disposition(lambda: (False, None), presented)  # type: ignore[attr-defined]
        self.assertEqual(first, disposition.choice(one, ALIGN_TASK))
        self.assertEqual(second, disposition.choice(two, ALIGN_TASK))
        # The same list is asked once for a task, also after another list was asked.
        self.assertEqual(first, disposition.choice(one, ALIGN_TASK))
        self.assertEqual(second, disposition.choice(two, ALIGN_TASK))
        self.assertEqual(2, len(asked))
        # An equal list that is another list is asked on its own: the answer is kept for the list.
        self.assertEqual(first, disposition.choice(list(one), ALIGN_TASK))
        self.assertEqual(3, len(asked))
        # Another task on the same list has its own answer.
        self.assertIsNone(disposition.choice(one, ALIGN_OTHER_TASK))
        self.assertEqual(4, len(asked))

    def test_the_repository_names_the_same_heads_on_every_store(self) -> None:
        """The records of this repository: the working tree, the same bytes in memory and their graph."""
        gate = _load_gate()
        files = _tree_files(ROOT, bodies=False)
        self.assertIn(RECORD_REL, files)
        self.assertIn(SELECTOR_REL, files)
        disposed = disposed_paths_oracle(True, files[RECORD_REL])
        assert disposed is not None
        # The archive disposes the records of three tasks, with their logs and traces.
        self.assertEqual(REPOSITORY_DISPOSED_PATHS, len(disposed))
        on_disk = gate.evaluate(gate.Store(ROOT, None), "E1", None, None)  # type: ignore[attr-defined]
        in_memory = gate.evaluate(gate.Store(NOWHERE, None, files), "E1", None, None)  # type: ignore[attr-defined]
        entries = gate.select_graph(_graph_of(files))["entries"]  # type: ignore[attr-defined]
        expected = (on_disk[0], [dict(item) for item in on_disk[1]], dict(on_disk[2]))
        self.assertEqual(("PASS", []), expected[:2])
        self.assertEqual(expected, (in_memory[0], [dict(item) for item in in_memory[1]], dict(in_memory[2])))
        self.assertEqual(expected, _unpacked(entries["E1"]))
        # No store publishes a record the archive disposes, and each disposed record fails on its own.
        identity_at = {
            relative: json.loads(raw.decode("utf-8")).get("record_id")
            for relative, raw in files.items()
            if relative in disposed and relative.endswith(".json")
        }
        self.assertEqual(REPOSITORY_DISPOSED_RECORDS, len(identity_at))
        for relative, identity in identity_at.items():
            with self.subTest(disposed=relative):
                self.assertNotIn(identity, expected[2].values())
                named = _unpacked(entries["E2"][relative])
                self.assertEqual("FAIL", named[0])
                self.assertEqual({"NOT_CURRENT_HEAD"}, {item["code"] for item in named[1]})
                status, findings, _heads = gate.evaluate(gate.Store(NOWHERE, None, files), "E2", relative, None)  # type: ignore[attr-defined]
                self.assertEqual(("FAIL", {"NOT_CURRENT_HEAD"}), (status, {item["code"] for item in findings}))
        # The head each store names for a disposed task passes the other entry of the graph.
        path_of = {
            (json.loads(raw.decode("utf-8")).get("task_id"), json.loads(raw.decode("utf-8")).get("record_id")): relative
            for relative, raw in files.items()
            if relative.startswith("reports/evidence/") and relative.endswith(".json") and not relative.endswith("/MANIFEST.json")
            and "/blockers/" not in relative and "/local-gates/" not in relative
        }
        tasks = sorted({json.loads(files[relative].decode("utf-8"))["task_id"] for relative in identity_at})
        self.assertEqual(3, len(tasks))
        for task in tasks:
            with self.subTest(task=task):
                head = path_of[(task, expected[2][task])]
                self.assertNotIn(head, disposed)
                self.assertEqual(("PASS", [], {task: expected[2][task]}), _unpacked(entries["E2"][head]))


SHARED_IDENTITY = "LOCAL-IDENTITY"
SHARED_FIRST_REL = "reports/evidence/G0/OCOR-DEV-0005.json"
SHARED_SECOND_REL = "reports/evidence/G5/OCOR-DEV-0050.json"
EVERY_STORE_TREES = 196
REPOSITORY_DISPOSED_PATHS = 12
REPOSITORY_DISPOSED_RECORDS = 6


class LoneCompletedTaskTests(unittest.TestCase):
    """The row of ``_retag`` in the self-check source: the function runs and what it does."""

    def test_retag_keeps_every_field_and_changes_the_task(self) -> None:
        gate = _load_gate()
        record = gate.Rec(ALIGN_GRAPH_REL, "UNSCOPED", "ID", "OLD", ALIGN_COMMIT, b"{}", True)  # type: ignore[attr-defined]
        moved = gate._retag(record, ALIGN_TASK)  # type: ignore[attr-defined]
        self.assertEqual(ALIGN_TASK, moved.task_id)
        for field in ("path", "record_id", "supersedes", "commit", "raw", "unreadable"):
            self.assertEqual(getattr(record, field), getattr(moved, field), field)
        self.assertEqual("UNSCOPED", record.task_id)

    def test_lone_completed_task_owns_an_unreadable_record_that_names_no_task(self) -> None:
        """One completed task, and a record the loader refuses whose root says UNSCOPED."""
        gate = _load_gate()
        calls: list[str] = []
        original = gate._retag  # type: ignore[attr-defined]

        def counted(record: object, task_id: str) -> object:
            calls.append(task_id)
            return original(record, task_id)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            development = root / "reports" / "development"
            development.mkdir(parents=True)
            (development / "EXECUTION_STATE.json").write_text(
                json.dumps({"completed_evidence_tasks": [ALIGN_TASK]}), encoding="utf-8"
            )
            gate_directory = root / "reports" / "evidence" / "G0"
            gate_directory.mkdir(parents=True)
            head = {"created_at": "2026-12-02T12:06:50Z", "record_id": ALIGN_GRAPH_HEAD, "task_id": ALIGN_TASK}
            (gate_directory / "head.json").write_text(json.dumps(head), encoding="utf-8")
            (gate_directory / "refused.json").write_bytes(b'{"task_id": "UNSCOPED", "value": NaN}')
            artifacts = [{"path": name, "task_id": ALIGN_TASK} for name in ("head.json", "refused.json")]
            (gate_directory / "MANIFEST.json").write_text(json.dumps({"artifacts": artifacts}), encoding="utf-8")
            gate._retag = counted  # type: ignore[attr-defined]
            try:
                status, findings, heads = _alignment_result(root)
            finally:
                gate._retag = original  # type: ignore[attr-defined]
        self.assertEqual([ALIGN_TASK], calls)
        self.assertEqual("FAIL", status)
        self.assertEqual([{"code": "UNREADABLE_JSON", "entry": "E1", "task_id": ALIGN_TASK}], findings)
        self.assertEqual({}, heads)


# --- strict reading of the records, of the state and of the assurance files -----------------

STRICT_TASK = "OCOR-DEV-0005"
STRICT_PIN = "PIN-ID"
_DEEP = b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "deep": ' + b"[" * 200000 + b"]" * 200000 + b"}"
# Bytes that are not a strict JSON object. None is a file that is not there.
UNREADABLE_RECORDS: dict[str, bytes | None] = {
    "bytes that are not UTF-8": b'{"task_id": "OCOR-DEV-0005", "record_id": "\xff"}',
    "truncated object": b'{"task_id": "OCOR-DEV-0005", "record_id": "X"',
    "empty file": b"",
    "blank file": b" \n",
    "array at the root": b"[]",
    "text at the root": b'"OCOR-DEV-0005"',
    "number at the root": b"7",
    "boolean at the root": b"true",
    "null at the root": b"null",
    "NaN": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "weight": NaN}',
    "Infinity": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "weight": Infinity}',
    "negative Infinity in a list": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "weights": [0, [-Infinity]]}',
    "number that decodes to infinity": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "weight": 1e999}',
    "lone surrogate in a value": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "note": "\\ud800"}',
    "lone surrogate in a nested key": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "notes": [{"\\udfff": 1}]}',
    "repeated key": b'{"task_id": "OCOR-DEV-0005", "record_id": "X", "record_id": "Y"}',
    "nesting the decoder refuses": _DEEP,
    "two documents": b'{"task_id": "OCOR-DEV-0005"} {"record_id": "X"}',
    "absent file": None,
}
# Values of another type than text. None is the JSON null of a field that is there.
NOT_TEXT: tuple[object, ...] = (5, 0, 1.5, True, False, None, ["PIN-ID"], {"id": "PIN-ID"})


def _record(ident: object = "OTHER", **fields: object) -> dict[str, object]:
    record: dict[str, object] = {
        "created_at": "2027-01-01T00:00:00Z",
        "record_id": ident,
        "task_id": STRICT_TASK,
    }
    for key, value in fields.items():
        if value is _ABSENT:
            record.pop(key, None)
        else:
            record[key] = value
    return record


_ABSENT = object()
_PIN_RECORD = _record(STRICT_PIN, created_at=PIN_CREATED)


def _put(path: Path, content: object) -> Path:
    """Write a record. Bytes are written as they are, None removes the file."""
    if content is None:
        path.unlink(missing_ok=True)
    elif isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_bytes(json.dumps(content).encode("utf-8"))
    return path


def _pinned_module() -> object:
    module = _load_validator()
    module.SELECTION_BASE_HEADS = {STRICT_TASK: STRICT_PIN}  # type: ignore[attr-defined]
    return module


def _selected(module: object, paths: list[Path]) -> str:
    """The name of the chosen file, or the text of the ValueError. Nothing else may be raised."""
    try:
        chosen = module.select_most_recent(paths)  # type: ignore[attr-defined]
    except ValueError as error:
        return f"error: {error}"
    return str(Path(chosen).name)


def selection_reference(records: list[dict[str, object] | None]) -> int | None:
    """Index of the head the contract chooses among the records, or None for an error.

    Written from the table of the contract, without the validator: every record
    is an object; record_id, commit and supersedes are texts when present; an
    identifier is in one file only; the head starts at the pin and moves to
    the one record that names it with a later date, which is a text.
    """
    if any(record is None for record in records):
        return None
    documents = [record for record in records if record is not None]
    identifiers: list[object] = []
    for record in documents:
        for key in ("record_id", "commit", "supersedes"):
            # A field that is there is a text. Only a field that is not there is absent.
            if key in record and not isinstance(record[key], str):
                return None
        if record.get("record_id") == "":
            return None
        identifiers.append(record.get("record_id"))
    if len(set(map(str, identifiers))) != len(identifiers) or STRICT_PIN not in identifiers:
        return None
    head = identifiers.index(STRICT_PIN)
    while True:
        created = documents[head].get("created_at")
        if not isinstance(created, str) or not created:
            return None
        later: list[int] = []
        for index, record in enumerate(documents):
            if index == head or record.get("supersedes") != identifiers[head]:
                continue
            date = record.get("created_at")
            if not isinstance(date, str) or not date:
                return None
            if date > created:
                later.append(index)
        if not later:
            return head
        if len(later) > 1:
            return None
        head = later[0]


class StrictSelectionTests(unittest.TestCase):
    """OCOR-DEV-REM-0066-CYCLE4-NO-GO-REFORMULATION-2 option A1: one head, chosen from readable records."""

    def test_an_unreadable_record_stops_the_selection(self) -> None:
        module = _pinned_module()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin, other = base / "pin.json", base / "other.json"
            _put(pin, _PIN_RECORD)
            _put(other, _record("LATERAL", supersedes="ELSEWHERE"))
            self.assertEqual("pin.json", _selected(module, [pin, other]))
            self.assertEqual("pin.json", _selected(module, [other, pin]))
            _put(other, json.dumps(_record("PAIR", note="\ud83d\ude00")).encode())
            self.assertEqual("pin.json", _selected(module, [pin, other]))
            for label, raw in UNREADABLE_RECORDS.items():
                with self.subTest(second_record=label):
                    _put(other, raw)
                    self.assertEqual("error: record unreadable", _selected(module, [pin, other]))
                    self.assertEqual("error: record unreadable", _selected(module, [other, pin]))
                    with self.assertRaises(ValueError) as caught:
                        module.select_most_recent_unfiltered([pin, other])  # type: ignore[attr-defined]
                    self.assertEqual("record unreadable", str(caught.exception))
            _put(other, _record("SUCCESSOR", supersedes=STRICT_PIN))
            for label, raw in UNREADABLE_RECORDS.items():
                with self.subTest(pinned_record=label):
                    _put(pin, raw)
                    self.assertEqual("error: record unreadable", _selected(module, [pin, other]))
            _put(pin, _PIN_RECORD)
            other.unlink()
            other.mkdir()
            with self.subTest(second_record="a directory"):
                self.assertEqual("error: record unreadable", _selected(module, [pin, other]))

    def test_a_field_of_another_type_is_never_converted(self) -> None:
        module = _pinned_module()
        refused = "error: record field is not text"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin, other = base / "pin.json", base / "other.json"
            _put(pin, _PIN_RECORD)
            _put(other, _record("SUCCESSOR", supersedes=STRICT_PIN))
            self.assertEqual("other.json", _selected(module, [pin, other]))
            _put(other, _record("SUCCESSOR", supersedes=_ABSENT))
            self.assertEqual("pin.json", _selected(module, [pin, other]))
            cases: list[tuple[str, dict[str, object]]] = []
            for value in (*NOT_TEXT, ""):
                cases.append((f"record_id {value!r}", _record(value, supersedes=STRICT_PIN)))
                cases.append((f"commit {value!r}", _record(_ABSENT, record_id=_ABSENT, commit=value)))
            for value in NOT_TEXT:
                cases.append((f"supersedes {value!r}", _record("SUCCESSOR", supersedes=value)))
            for value in (*NOT_TEXT, "", _ABSENT):
                cases.append((f"created_at of the successor {value!r}", _record("SUCCESSOR", supersedes=STRICT_PIN, created_at=value)))
            for label, record in cases:
                with self.subTest(second_record=label):
                    _put(other, record)
                    self.assertEqual(refused, _selected(module, [pin, other]))
                    self.assertEqual(refused, _selected(module, [other, pin]))
            _put(other, _record("LATERAL", supersedes="ELSEWHERE"))
            for value in (*NOT_TEXT, "", _ABSENT):
                with self.subTest(created_at_of_the_head=repr(value)):
                    _put(pin, _record(STRICT_PIN, created_at=value))
                    self.assertEqual(refused, _selected(module, [pin, other]))
            # A boolean date of the record that names the head never selects it.
            _put(pin, _PIN_RECORD)
            _put(other, _record("SUCCESSOR", supersedes=STRICT_PIN, created_at=False))
            self.assertEqual(refused, _selected(module, [pin, other]))
            # The date of a record that does not name the head is not compared.
            _put(other, _record("LATERAL", supersedes="ELSEWHERE", created_at=False))
            self.assertEqual("pin.json", _selected(module, [pin, other]))

    def test_a_field_that_is_null_is_not_an_absent_field(self) -> None:
        """A null changes neither the identity of a record nor the arcs of the graph."""
        module = _pinned_module()
        refused = "error: record field is not text"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin, other = base / "pin.json", base / "other.json"
            _put(pin, _PIN_RECORD)
            absent = {
                "supersedes": _record("LATERAL", supersedes=_ABSENT),
                "commit": _record("LATERAL", commit=_ABSENT),
                "record_id": _record(_ABSENT, record_id=_ABSENT, commit="c" * 40),
            }
            null = {
                "supersedes": _record("LATERAL", supersedes=None),
                "commit": _record("LATERAL", commit=None),
                "record_id": _record(None, commit="c" * 40),
            }
            for key in absent:
                with self.subTest(absent=key):
                    _put(other, absent[key])
                    self.assertEqual("pin.json", _selected(module, [pin, other]))
                    self.assertEqual("pin.json", _selected(module, [other, pin]))
                with self.subTest(null=key):
                    _put(other, null[key])
                    self.assertEqual(refused, _selected(module, [pin, other]))
                    self.assertEqual(refused, _selected(module, [other, pin]))
                    with self.assertRaises(ValueError) as caught:
                        module.select_most_recent_unfiltered([pin, other])  # type: ignore[attr-defined]
                    self.assertEqual("record field is not text", str(caught.exception))
            # The null of the pinned record itself is refused too.
            _put(other, _record("SUCCESSOR", supersedes=STRICT_PIN))
            for key in ("supersedes", "commit"):
                with self.subTest(null_in_the_pinned_record=key):
                    _put(pin, dict(_PIN_RECORD, **{key: None}))
                    self.assertEqual(refused, _selected(module, [pin, other]))
            # A task name that is there and is not a text is refused, never skipped.
            _put(pin, _PIN_RECORD)
            for value in (*NOT_TEXT, ""):
                with self.subTest(task_id=repr(value)):
                    _put(other, _record("SUCCESSOR", supersedes=STRICT_PIN, task_id=value))
                    self.assertEqual(refused, _selected(module, [pin, other]))
                    self.assertEqual(refused, _selected(module, [other, pin]))

    def test_two_files_with_one_identifier_stop_the_selection_in_any_order(self) -> None:
        module = _pinned_module()
        repeated = "error: repeated record identifier"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin, first, second = base / "pin.json", base / "first.json", base / "second.json"
            _put(pin, _PIN_RECORD)
            _put(first, _record("S", supersedes=STRICT_PIN, created_at="2027-02-01T00:00:00Z"))
            _put(second, _record("S", supersedes=STRICT_PIN, created_at="2027-03-01T00:00:00Z"))
            for order in itertools.permutations((pin, first, second)):
                with self.subTest(order=[path.name for path in order]):
                    self.assertEqual(repeated, _selected(module, list(order)))
            _put(second, _record("T", supersedes=STRICT_PIN, created_at="2027-03-01T00:00:00Z"))
            for order in itertools.permutations((pin, first, second)):
                with self.subTest(two_successors=[path.name for path in order]):
                    self.assertEqual("error: more than one valid successor", _selected(module, list(order)))
            second.write_bytes(first.read_bytes())
            self.assertEqual(repeated, _selected(module, [pin, first, second]))
            _put(first, _record("S", supersedes="ELSEWHERE"))
            _put(second, _record("S", supersedes="ELSEWHERE", created_at="2027-03-01T00:00:00Z"))
            self.assertEqual(repeated, _selected(module, [pin, first, second]))
            _put(first, _record(STRICT_PIN, created_at="2027-02-01T00:00:00Z"))
            _put(second, _record("LATERAL", supersedes="ELSEWHERE"))
            self.assertEqual(repeated, _selected(module, [pin, first, second]))
            self.assertEqual(repeated, _selected(module, [first, second, pin]))

    def test_selection_is_the_one_of_the_reference_on_the_generated_product(self) -> None:
        """SELF-CHECK-ORACOLO: every pair of records of the classes, in both orders, against the reference."""
        module = _pinned_module()
        dates = {"before": "2026-01-01T00:00:00Z", "after": "2027-01-01T00:00:00Z", "later": "2028-01-01T00:00:00Z", "boolean": False, "absent": _ABSENT}
        named = {"absent": _ABSENT, "pin": STRICT_PIN, "first": "FIRST", "boolean": True, "null": None}
        identifiers = {"own": None, "pin": STRICT_PIN, "twin": "TWIN"}
        shapes = list(itertools.product(named, dates, identifiers, (True, False)))
        self.assertEqual(150, len(shapes))
        cases = 0
        chosen: dict[str, int] = {"pin.json": 0, "first.json": 0, "second.json": 0, "error": 0}
        mismatches: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pin, first, second = base / "pin.json", base / "first.json", base / "second.json"
            _put(pin, _PIN_RECORD)
            paths = [pin, first, second]
            for one, two in itertools.product(shapes, repeat=2):
                records: list[dict[str, object] | None] = [dict(_PIN_RECORD)]
                for own, (names, date, identifier, readable) in (("FIRST", one), ("SECOND", two)):
                    record = _record(identifiers[identifier] or own, supersedes=named[names], created_at=dates[date])
                    records.append(record if readable else None)
                _put(first, records[1] if records[1] is not None else b"{")
                _put(second, records[2] if records[2] is not None else b"{")
                index = selection_reference(records)
                wanted = "error" if index is None else paths[index].name
                for order in ((0, 1, 2), (2, 1, 0)):
                    cases += 1
                    actual = _selected(module, [paths[position] for position in order])
                    actual = "error" if actual.startswith("error: ") else actual
                    if actual != wanted and len(mismatches) < 10:
                        mismatches.append(f"{one} {two} {order}: {actual} for {wanted}")
                chosen[wanted] += 1
        self.assertEqual([], mismatches)
        self.assertEqual(150 * 150 * 2, cases)
        self.assertEqual(22500, sum(chosen.values()))
        self.assertTrue(all(count > 0 for count in chosen.values()), chosen)

    def test_unfiltered_selection_reads_the_same_fields_strictly(self) -> None:
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older, newer = base / "older.json", base / "newer.json"
            _put(older, _record("OLDER", created_at="2026-11-15T07:51:15Z"))
            _put(newer, _record("NEWER", supersedes="OLDER"))
            self.assertEqual(newer, module.select_most_recent_unfiltered([older, newer]))  # type: ignore[attr-defined]
            for label, record in (
                ("supersedes that is a boolean", _record("NEWER", supersedes=True)),
                ("record_id that is a number", _record(7, supersedes="OLDER")),
                ("created_at that is a boolean", _record("NEWER", created_at=False)),
                ("commit that is a list", _record(_ABSENT, record_id=_ABSENT, commit=["a"])),
            ):
                with self.subTest(label=label):
                    _put(newer, record)
                    with self.assertRaises(ValueError) as caught:
                        module.select_most_recent_unfiltered([older, newer])  # type: ignore[attr-defined]
                    self.assertEqual("record field is not text", str(caught.exception))


def _drift_tree(base: Path, state: object, records: dict[str, object]) -> None:
    """A tree the command line reads: the state and the files of the evidence directory."""
    development = base / "reports" / "development"
    development.mkdir(parents=True, exist_ok=True)
    _put(development / "EXECUTION_STATE.json", state)
    for relative, content in records.items():
        path = base / "reports" / "evidence" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        _put(path, content)


def _drift_output(base: Path) -> tuple[int, dict[str, object]]:
    done = _run_validator(base)
    return done.returncode, json.loads(done.stdout)


def _reasons(payload: dict[str, object]) -> list[tuple[object, object, object]]:
    findings = payload["findings"]
    assert isinstance(findings, list)
    return sorted((item["task_id"], item["path"], item["reason"]) for item in findings)


class StrictDriftCommandTests(unittest.TestCase):
    """Every input the command line reads is a typed result: a finding or a refused state."""

    def test_state_that_cannot_be_read_is_a_typed_failure(self) -> None:
        states: dict[str, object] = {
            **{label: raw for label, raw in UNREADABLE_RECORDS.items()},
            "list of tasks that is a text": {"completed_evidence_tasks": "OCOR-DEV-0005"},
            "list of tasks that is an object": {"completed_evidence_tasks": {"OCOR-DEV-0005": True}},
            "task that is a number": {"completed_evidence_tasks": [5]},
            "task that is a boolean": {"completed_evidence_tasks": [True]},
            "task that is a list": {"completed_evidence_tasks": [["OCOR-DEV-0005"]]},
            "task with an empty name": {"completed_evidence_tasks": [""]},
            "task that is null": {"completed_evidence_tasks": [None]},
            "object without the list": {},
            "object with another key": {"completed_tasks": ["OCOR-DEV-0005"]},
            "list that is null": {"completed_evidence_tasks": None},
            "list that is a number": {"completed_evidence_tasks": 0},
            "list that is false": {"completed_evidence_tasks": False},
        }
        for label, state in states.items():
            with self.subTest(state=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                _drift_tree(base, state, {})
                self.assertEqual((1, {"error": "cannot read state", "status": "FAIL"}), _drift_output(base))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": []}, {})
            code, payload = _drift_output(base)
            self.assertEqual((0, "PASS", 0), (code, payload["status"], payload["checked_tasks"]))
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            for label, content, wanted in (
                ("empty list", {"completed_evidence_tasks": []}, []),
                ("one task", {"completed_evidence_tasks": ["OCOR-DEV-0005"]}, ["OCOR-DEV-0005"]),
                ("no list", {}, None),
                ("another key", {"completed": []}, None),
                ("null list", {"completed_evidence_tasks": None}, None),
            ):
                with self.subTest(reader=label):
                    _put(state, content)
                    self.assertEqual(wanted, module.completed_tasks(state))  # type: ignore[attr-defined]

    def test_evidence_file_that_is_not_a_record_is_a_finding(self) -> None:
        content = b"governed evidence input\n"
        good = {"commit": "0" * 40, "created_at": "2026-10-01T00:00:00Z", "inputs": {"a.txt": _sha256(content)}, "task_id": _TASK}
        for label, raw in UNREADABLE_RECORDS.items():
            if raw is None:
                continue
            with self.subTest(record=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                _drift_tree(base, {"completed_evidence_tasks": [_TASK]}, {f"G9/{_TASK}.json": good, "G9/stray.json": raw})
                (base / "a.txt").write_bytes(content)
                code, payload = _drift_output(base)
                self.assertEqual((1, "FAIL", 1), (code, payload["status"], payload["checked_tasks"]))
                self.assertEqual([("", "reports/evidence/G9/stray.json", "evidence record unreadable")], _reasons(payload))
        for value in (*NOT_TEXT, ""):
            with self.subTest(task_id_of_another_file=repr(value)), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                stray = {"created_at": "2027-01-01T00:00:00Z", "supersedes": "0" * 40, "task_id": value}
                _drift_tree(base, {"completed_evidence_tasks": [_TASK]}, {f"G9/{_TASK}.json": good, "G9/stray.json": stray})
                (base / "a.txt").write_bytes(content)
                code, payload = _drift_output(base)
                self.assertEqual((1, "FAIL", 1), (code, payload["status"], payload["checked_tasks"]))
                self.assertEqual([("", "reports/evidence/G9/stray.json", "evidence record unreadable")], _reasons(payload))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": [_TASK]}, {f"G9/{_TASK}.json": good, "G9/note.json": {"note": "an object that names no task"}})
            (base / "a.txt").write_bytes(content)
            self.assertEqual((0, "PASS"), (_drift_output(base)[0], _drift_output(base)[1]["status"]))
            _drift_tree(base, {"completed_evidence_tasks": [_TASK]}, {"local-gates/stray.json": b"{", "G9/MANIFEST.json": b"{"})
            self.assertEqual(0, _drift_output(base)[0])

    def test_reader_of_one_record_refuses_a_task_name_that_is_not_a_text(self) -> None:
        module = _load_validator()
        content = b"governed evidence input\n"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.txt").write_bytes(content)
            record = base / "record.json"
            _put(record, {"inputs": {"a.txt": _sha256(content)}, "task_id": _TASK})
            self.assertEqual([], module.drift_for_record(base, record))  # type: ignore[attr-defined]
            _put(record, {"inputs": {"a.txt": "0" * 64}, "task_id": _TASK})
            self.assertEqual([_TASK], [item["task_id"] for item in module.drift_for_record(base, record)])  # type: ignore[attr-defined]
            _put(record, {"inputs": {"a.txt": "0" * 64}})
            self.assertEqual([("", "a.txt", "input hash mismatch")], [(item["task_id"], item["path"], item["reason"]) for item in module.drift_for_record(base, record)])  # type: ignore[attr-defined]
            for value in (*NOT_TEXT, ""):
                with self.subTest(task_id=repr(value)):
                    _put(record, {"inputs": {"a.txt": "0" * 64}, "task_id": value})
                    self.assertEqual(
                        [{"path": str(record), "reason": "evidence record unreadable", "task_id": ""}],
                        module.drift_for_record(base, record),  # type: ignore[attr-defined]
                    )

    def test_inputs_of_another_form_are_findings(self) -> None:
        content = b"governed evidence input\n"
        cases: tuple[tuple[str, object, list[tuple[object, object, object]]], ...] = (
            ("inputs that is a list", ["a.txt"], [(_TASK, None, "inputs is not an object")]),
            ("inputs that is a text", "a.txt", [(_TASK, None, "inputs is not an object")]),
            ("inputs that is null", None, [(_TASK, None, "inputs is not an object")]),
            ("hash that is a number", {"a.txt": 5}, [(_TASK, "a.txt", "recorded input hash is not a string")]),
            ("hash that is a boolean", {"a.txt": True}, [(_TASK, "a.txt", "recorded input hash is not a string")]),
            ("hash that is null", {"a.txt": None}, [(_TASK, "a.txt", "recorded input hash is not a string")]),
            ("hash that is a list", {"a.txt": [_sha256(content)]}, [(_TASK, "a.txt", "recorded input hash is not a string")]),
            ("input that is a directory", {"reports": _sha256(content)}, [(_TASK, "reports", "file missing at HEAD")]),
        )
        for label, inputs, wanted in cases:
            with self.subTest(inputs=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                record = {"commit": "0" * 40, "created_at": "2026-10-01T00:00:00Z", "inputs": inputs, "task_id": _TASK}
                _drift_tree(base, {"completed_evidence_tasks": [_TASK]}, {f"G9/{_TASK}.json": record})
                (base / "a.txt").write_bytes(content)
                code, payload = _drift_output(base)
                self.assertEqual((1, "FAIL", wanted), (code, payload["status"], _reasons(payload)))

    def test_selection_error_is_a_finding_of_its_task(self) -> None:
        module = _load_validator()
        pin_id = module.SELECTION_BASE_HEADS[STRICT_TASK]  # type: ignore[attr-defined]
        pin = _record(pin_id, created_at=PIN_CREATED, inputs={})
        successor = _record("SUCCESSOR", supersedes=pin_id, inputs={})
        cases: tuple[tuple[str, dict[str, object], str], ...] = (
            ("two successors", {"G0/a.json": successor, "G0/b.json": _record("OTHER", supersedes=pin_id, inputs={})}, "more than one valid successor"),
            ("one identifier in two files", {"G0/a.json": successor, "G0/b.json": dict(successor, created_at="2028-01-01T00:00:00Z")}, "repeated record identifier"),
            ("boolean date of the successor", {"G0/a.json": dict(successor, created_at=False)}, "record field is not text"),
            ("boolean supersedes", {"G0/a.json": dict(successor, supersedes=True)}, "record field is not text"),
            ("pin absent", {"G0/a.json": successor, "G0/pin.json": _record("ANOTHER", inputs={})}, "selection base record absent"),
        )
        for label, extra, reason in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                _drift_tree(base, {"completed_evidence_tasks": [STRICT_TASK]}, {"G0/pin.json": pin, **extra})
                code, payload = _drift_output(base)
                self.assertEqual((1, "FAIL", 0), (code, payload["status"], payload["checked_tasks"]))
                self.assertEqual([(STRICT_TASK, None, f"selection error: {reason}")], _reasons(payload))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": [STRICT_TASK]}, {"G0/pin.json": pin, "G0/a.json": successor})
            code, payload = _drift_output(base)
            self.assertEqual((0, "PASS", 1), (code, payload["status"], payload["checked_tasks"]))


class StrictAssuranceGateTests(unittest.TestCase):
    """REM-0066-DEPOSIT-GATE (2026-12-03) point 3b: a new assurance file is read, or it is a finding."""

    def _findings(self, base: Path) -> list[tuple[object, object, object]]:
        code, payload = _drift_output(base)
        self.assertEqual(0 if payload["status"] == "PASS" else 1, code)
        return _reasons(payload)

    def test_new_file_that_is_not_strict_json_is_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            legacy = base / "reports" / "assurance" / "legacy.json"
            legacy.parent.mkdir(parents=True)
            legacy.write_bytes(b'{"published before the gate": ')
            _git(base, "add", ".")
            _git(base, "commit", "-q", "-m", "publish")
            _point_origin_main(base)
            fresh = base / "reports" / "assurance" / "fresh.json"
            fresh.write_bytes(b'{"note": "clean"}')
            self.assertEqual([], self._findings(base))
            for label, raw in UNREADABLE_RECORDS.items():
                if raw is None or label.endswith("at the root"):
                    continue
                with self.subTest(new_file=label):
                    fresh.write_bytes(raw)
                    self.assertEqual([("", "reports/assurance/fresh.json", "unreadable assurance json")], self._findings(base))
            for label, raw in ((key, value) for key, value in UNREADABLE_RECORDS.items() if key.endswith("at the root")):
                with self.subTest(root_that_is_not_an_object=label):
                    assert raw is not None
                    fresh.write_bytes(raw)
                    self.assertEqual([], self._findings(base))
            fresh.write_bytes(b'["/home/example/in a list at the root"]')
            self.assertEqual([("", "reports/assurance/fresh.json", "absolute workstation path in assurance json")], self._findings(base))
            fresh.write_bytes(b'{"note": "clean"}')
            legacy.write_bytes(b'{"changed and still unreadable": ')
            self.assertEqual([("", "reports/assurance/legacy.json", "unreadable assurance json")], self._findings(base))

    def test_workstation_prefix_in_a_key_is_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            fresh = base / "reports" / "assurance" / "fresh.json"
            fresh.parent.mkdir(parents=True)
            documents: tuple[object, ...] = (
                {"/home/example/key": 1},
                {"/tmp/key": None},
                {"a": {"b": {"/home/example/nested": []}}},
                {"a": [0, {"deep": [{"/tmp/in a list": True}]}]},
                [{"/home/example/under a list root": 1}],
                {"prefix inside /home/ a key": 1},
                {"value": "/tmp/still read"},
            )
            for document in documents:
                with self.subTest(document=json.dumps(document)):
                    fresh.write_text(json.dumps(document), encoding="utf-8")
                    self.assertEqual([("", "reports/assurance/fresh.json", "absolute workstation path in assurance json")], self._findings(base))
            for document in ({"home": "tmp"}, {"/hom": "e/"}, {"a": ["/ho", "me/"]}, {"home/": "/tmp"}):
                with self.subTest(clean=json.dumps(document)):
                    fresh.write_text(json.dumps(document), encoding="utf-8")
                    self.assertEqual([], self._findings(base))
            artefacts = base / ARTEFACT_REL
            artefacts.mkdir(parents=True)
            raw = b'{"/home/example/key of a deposited raw": '
            (artefacts / f"{hashlib.sha256(raw).hexdigest()}.json").write_bytes(raw)
            self.assertEqual([], self._findings(base))

    def test_git_that_does_not_start_leaves_no_base(self) -> None:
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            note = base / "reports" / "assurance" / "note.json"
            note.parent.mkdir(parents=True)
            note.write_text(json.dumps({"note": "/home/example"}), encoding="utf-8")
            self.assertEqual((None, 1), (module.assurance_prefix_gate(base)[0], len(module.assurance_prefix_gate(base)[1])))  # type: ignore[attr-defined]
            for failure in (FileNotFoundError("git"), PermissionError("git"), OSError("git"), ValueError("embedded null byte"), subprocess.SubprocessError("git")):
                with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                    self.assertEqual(("assurance base unavailable", []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        code = module.main(["--root", str(base)])  # type: ignore[attr-defined]
                    self.assertEqual((1, {"error": "assurance base unavailable", "status": "FAIL"}), (code, json.loads(output.getvalue())))

    def test_every_git_command_has_a_limit_of_time(self) -> None:
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            note = base / "reports" / "assurance" / "note.json"
            note.parent.mkdir(parents=True)
            note.write_text(json.dumps({"note": "clean"}), encoding="utf-8")
            limits: list[object] = []
            real = subprocess.run

            def recording(command: list[str], **options: object) -> object:
                limits.append(options.get("timeout"))
                return real(command, **options)  # type: ignore[call-overload]

            with mock.patch.object(subprocess, "run", recording):
                self.assertEqual((None, []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]
            # One command resolves the base and one reads the published file.
            self.assertEqual([120, 120], limits)
            self.assertEqual(120, module.GIT_TIMEOUT_SECONDS)  # type: ignore[attr-defined]
            expired = subprocess.TimeoutExpired(["git"], 120)
            with mock.patch.object(subprocess, "run", side_effect=expired):
                self.assertEqual(("assurance base unavailable", []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]

    def test_an_answer_that_is_not_one_commit_id_leaves_no_base(self) -> None:
        """The answer that resolves origin/main is one id of 40 characters and a line feed."""
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            note = base / "reports" / "assurance" / "note.json"
            note.parent.mkdir(parents=True)
            note.write_text(json.dumps({"note": "clean"}), encoding="utf-8")
            real = subprocess.run
            true_line = real(["git", "rev-parse", "origin/main"], cwd=base, capture_output=True, check=True).stdout
            self.assertEqual(41, len(true_line))
            identifier = true_line[:-1]
            answers = {
                "the answer": true_line,
                "space before": b" " + true_line,
                "no-break space before": " ".encode() + true_line,
                "no-break space after the id": identifier + " ".encode() + b"\n",
                "space after the line": true_line + b" ",
                "carriage return": identifier + b"\r\n",
                "no line end": identifier,
                "two lines": true_line + true_line,
                "thirty-nine characters": identifier[:39] + b"\n",
                "upper case": identifier.upper() + b"\n" if identifier.upper() != identifier else b"G" * 40 + b"\n",
                "a digit that is not ASCII": "０".encode() + identifier[1:] + b"\n",
                "empty": b"",
                "nul after the line": true_line + b"\x00",
                "invalid utf-8 before": b"\xff" + true_line,
            }

            def answering(raw: bytes) -> object:
                def responder(command: list[str], **options: object) -> object:
                    done = real(command, **options)  # type: ignore[call-overload]
                    if "rev-parse" in command and done.returncode == 0:
                        return subprocess.CompletedProcess(command, 0, stdout=raw, stderr=b"")
                    return done

                return responder

            for name, raw in answers.items():
                exact = len(raw) == 41 and raw.endswith(b"\n") and all(byte in b"0123456789abcdef" for byte in raw[:40])
                self.assertEqual(name == "the answer", exact, name)
                with self.subTest(answer=name), mock.patch.object(subprocess, "run", answering(raw)):
                    wanted = (None, []) if exact else ("assurance base unavailable", [])
                    self.assertEqual(wanted, module.assurance_prefix_gate(base))  # type: ignore[attr-defined]

    def test_git_that_does_not_answer_leaves_no_base(self) -> None:
        """A Git that starts and then says nothing is stopped at the limit."""
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "repository"
            base.mkdir()
            _init_repo(base)
            _point_origin_main(base)
            note = base / "reports" / "assurance" / "note.json"
            note.parent.mkdir(parents=True)
            note.write_text(json.dumps({"note": "clean"}), encoding="utf-8")
            silent = Path(tmp) / "bin"
            silent.mkdir()
            fake = silent / "git"
            fake.write_text("#!/bin/sh\nsleep 4\nexit 0\n", encoding="utf-8")
            fake.chmod(0o755)
            started = time.monotonic()
            with (
                mock.patch.dict(os.environ, {"PATH": f"{silent}{os.pathsep}{os.environ['PATH']}"}),
                mock.patch.object(module, "GIT_TIMEOUT_SECONDS", 0.5),
            ):
                result = module.assurance_prefix_gate(base)  # type: ignore[attr-defined]
            elapsed = time.monotonic() - started
        self.assertEqual(("assurance base unavailable", []), result)
        self.assertLess(elapsed, 3.0)


def _scandir_refusing(refused: set[str], error: OSError) -> object:
    """A responder for ``os.scandir`` that refuses the named directories and lists every other one."""
    real = os.scandir

    def responder(path: object = ".") -> object:
        if os.fspath(path) in refused:  # type: ignore[call-overload]
            raise type(error)(error.errno, os.strerror(error.errno or errno.EIO), os.fspath(path))  # type: ignore[call-overload]
        return real(path)  # type: ignore[call-overload]

    return responder


ENUMERATION_ERRORS: tuple[OSError, ...] = (
    PermissionError(errno.EACCES, "denied"),
    OSError(errno.EIO, "input/output error"),
    FileNotFoundError(errno.ENOENT, "gone while listing"),
    NotADirectoryError(errno.ENOTDIR, "not a directory"),
    OSError(errno.ELOOP, "too many links"),
    OSError(errno.ENAMETOOLONG, "name too long"),
)


class EnumerationTests(unittest.TestCase):
    """A directory that cannot be listed is a finding of the drift validator.

    It is never read as an empty directory: not in the assurance walk, not in
    the selection of the evidence records.
    """

    def _assurance_tree(self, base: Path) -> None:
        _init_repo(base)
        _point_origin_main(base)
        for relative, document in (
            ("reports/assurance/top.json", {"note": "clean"}),
            ("reports/assurance/UNIT-A/record.json", {"note": "/home/example/a"}),
            ("reports/assurance/UNIT-A/deep/more.json", {"note": "clean"}),
            ("reports/assurance/UNIT-B/record.json", {"note": "/tmp/example/b"}),
        ):
            path = base / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(document), encoding="utf-8")

    def _gate(self, base: Path) -> tuple[object, list[tuple[object, object, object]]]:
        module = _load_validator()
        error, findings = module.assurance_prefix_gate(base)  # type: ignore[attr-defined]
        return error, sorted((item["task_id"], item["path"], item["reason"]) for item in findings)

    def test_an_assurance_directory_that_cannot_be_listed_is_a_finding(self) -> None:
        prefix_a = ("", "reports/assurance/UNIT-A/record.json", "absolute workstation path in assurance json")
        prefix_b = ("", "reports/assurance/UNIT-B/record.json", "absolute workstation path in assurance json")
        places: tuple[tuple[str, list[tuple[object, object, object]]], ...] = (
            ("reports/assurance", []),
            ("reports/assurance/UNIT-A", [prefix_b]),
            ("reports/assurance/UNIT-A/deep", [prefix_a, prefix_b]),
            ("reports/assurance/UNIT-B", [prefix_a]),
        )
        cases = 0
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._assurance_tree(base)
            self.assertEqual((None, [prefix_a, prefix_b]), self._gate(base))
            for place, visible in places:
                for error in ENUMERATION_ERRORS:
                    with self.subTest(place=place, error=type(error).__name__, errno=error.errno):
                        refusing = _scandir_refusing({str(base / place)}, error)
                        with mock.patch.object(os, "scandir", refusing):
                            observed = self._gate(base)
                        unreadable = ("", place, "assurance directory unreadable")
                        self.assertEqual((None, sorted([unreadable, *visible])), observed)
                        cases += 1
            # Two places at once: each is named.
            both = {str(base / "reports/assurance/UNIT-A"), str(base / "reports/assurance/UNIT-B")}
            with mock.patch.object(os, "scandir", _scandir_refusing(both, ENUMERATION_ERRORS[0])):
                self.assertEqual(
                    (None, [("", "reports/assurance/UNIT-A", "assurance directory unreadable"), ("", "reports/assurance/UNIT-B", "assurance directory unreadable")]),
                    self._gate(base),
                )
        self.assertEqual(len(places) * len(ENUMERATION_ERRORS), cases)

    def test_the_command_fails_when_an_assurance_directory_cannot_be_listed(self) -> None:
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            _drift_tree(base, {"completed_evidence_tasks": []}, {})
            clean = base / "reports" / "assurance" / "UNIT" / "record.json"
            clean.parent.mkdir(parents=True)
            clean.write_text(json.dumps({"note": "clean"}), encoding="utf-8")

            def run() -> tuple[int, dict[str, object]]:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = module.main(["--root", str(base)])  # type: ignore[attr-defined]
                return code, json.loads(output.getvalue())

            code, payload = run()
            self.assertEqual((0, "PASS"), (code, payload["status"]))
            for place in ("reports/assurance", "reports/assurance/UNIT"):
                with self.subTest(place=place), mock.patch.object(
                    os, "scandir", _scandir_refusing({str(base / place)}, ENUMERATION_ERRORS[0])
                ):
                    code, payload = run()
                    self.assertEqual((1, "FAIL"), (code, payload["status"]))
                    self.assertEqual([("", place, "assurance directory unreadable")], _reasons(payload))

    def test_a_directory_that_is_not_there_has_no_names(self) -> None:
        module = _load_validator()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual((None, []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]
            (base / "reports").mkdir()
            self.assertEqual((None, []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]
            (base / "reports" / "assurance").write_text("a file, not a directory\n", encoding="utf-8")
            self.assertEqual((None, []), module.assurance_prefix_gate(base))  # type: ignore[attr-defined]
            self.assertEqual([], module.unlisted_directories(base / "reports" / "evidence"))  # type: ignore[attr-defined]

    def test_a_tree_that_is_a_link_or_cannot_be_inspected_is_a_finding(self) -> None:
        """The tree itself: a link in its place, or a name that cannot be inspected, is never an empty tree."""
        module = _load_validator()
        unreadable = [("", "reports/assurance", "assurance directory unreadable")]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._assurance_tree(base)
            assurance = base / "reports" / "assurance"
            evidence = base / "reports" / "evidence"
            assurance.rename(base / "elsewhere")
            for label, target in (("a link to a directory", base / "elsewhere"), ("a link that leads nowhere", base / "absent")):
                assurance.symlink_to(target, target_is_directory=True)
                evidence.symlink_to(target, target_is_directory=True)
                with self.subTest(tree=label):
                    self.assertEqual(([], [assurance]), module._json_names(assurance))  # type: ignore[attr-defined]
                    self.assertEqual((None, unreadable), self._gate(base))
                    self.assertEqual([evidence], module.unlisted_directories(evidence))  # type: ignore[attr-defined]
                assurance.unlink()
                evidence.unlink()
        refusals: tuple[Exception, ...] = (
            PermissionError(errno.EACCES, "denied"),
            OSError(errno.ELOOP, "too many links"),
            OSError(errno.ENAMETOOLONG, "name too long"),
            OSError(errno.EIO, "input/output error"),
            ValueError("embedded null byte"),
        )
        for refusal in refusals:
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                self._assurance_tree(base)
                assurance = base / "reports" / "assurance"
                evidence = base / "reports" / "evidence"
                evidence.mkdir()
                real = os.lstat

                def refusing(path: object, *args: object, refusal: Exception = refusal, places: tuple[str, ...] = (os.fspath(assurance), os.fspath(evidence)), **kwargs: object) -> object:
                    if os.fspath(path) in places:  # type: ignore[call-overload]
                        raise refusal
                    return real(path, *args, **kwargs)  # type: ignore[arg-type,call-overload]

                with self.subTest(refusal=repr(refusal)), mock.patch.object(os, "lstat", refusing):
                    self.assertEqual(([], [assurance]), module._json_names(assurance))  # type: ignore[attr-defined]
                    self.assertEqual((None, unreadable), self._gate(base))
                    self.assertEqual([evidence], module.unlisted_directories(evidence))  # type: ignore[attr-defined]
        # A tree that is not there, for the same reader, has no names and no place.
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(([], []), module._json_names(Path(tmp) / "reports" / "assurance"))  # type: ignore[attr-defined]

    def test_a_name_that_is_not_a_regular_file_is_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._assurance_tree(base)
            unit = base / "reports" / "assurance" / "UNIT-C"
            unit.mkdir()
            (unit / "dangling.json").symlink_to(unit / "absent.json")
            (unit / "looping.json").symlink_to(unit / "looping.json")
            (unit / "linked.json").symlink_to(base / "reports" / "assurance" / "top.json")
            (unit / "directory.json").mkdir()
            (unit / "directory.json" / "inside.json").write_text(json.dumps({"note": "/home/example/c"}), encoding="utf-8")
            (base / "reports" / "assurance" / "LINKED-UNIT").symlink_to(unit, target_is_directory=True)
            error, findings = self._gate(base)
            self.assertIsNone(error)
            self.assertEqual(
                [
                    ("", "reports/assurance/LINKED-UNIT", "assurance directory unreadable"),
                    ("", "reports/assurance/UNIT-A/record.json", "absolute workstation path in assurance json"),
                    ("", "reports/assurance/UNIT-B/record.json", "absolute workstation path in assurance json"),
                    ("", "reports/assurance/UNIT-C/dangling.json", "unreadable assurance json"),
                    ("", "reports/assurance/UNIT-C/directory.json", "unreadable assurance json"),
                    ("", "reports/assurance/UNIT-C/directory.json/inside.json", "absolute workstation path in assurance json"),
                    ("", "reports/assurance/UNIT-C/linked.json", "unreadable assurance json"),
                    ("", "reports/assurance/UNIT-C/looping.json", "unreadable assurance json"),
                ],
                findings,
            )

    def test_an_evidence_directory_that_cannot_be_listed_is_a_finding(self) -> None:
        """The record that would be the head is in the directory that is not listed."""
        module = _pinned_module()
        older = {"created_at": "2026-01-01T00:00:00Z", "inputs": {}, "record_id": STRICT_PIN, "task_id": STRICT_TASK}
        newer = {"created_at": "2027-01-01T00:00:00Z", "inputs": {"absent.txt": "0" * 64}, "record_id": "NEWER", "supersedes": STRICT_PIN, "task_id": STRICT_TASK}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": [STRICT_TASK]}, {"G0/older.json": older, "G1/newer.json": newer})

            def run() -> tuple[int, dict[str, object]]:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = module.main(["--root", str(base)])  # type: ignore[attr-defined]
                return code, json.loads(output.getvalue())

            code, payload = run()
            self.assertEqual((1, [(STRICT_TASK, "absent.txt", "file missing at HEAD")]), (code, _reasons(payload)))
            cases = 0
            for place, also in (
                ("reports/evidence/G1", []),
                ("reports/evidence/G0", [(STRICT_TASK, "absent.txt", "file missing at HEAD")]),
                ("reports/evidence", [(STRICT_TASK, None, "no evidence record found")]),
            ):
                for error in ENUMERATION_ERRORS:
                    with self.subTest(place=place, error=type(error).__name__, errno=error.errno), mock.patch.object(
                        os, "scandir", _scandir_refusing({str(base / place)}, error)
                    ):
                        code, payload = run()
                        self.assertEqual((1, "FAIL"), (code, payload["status"]))
                        self.assertEqual(sorted([("", place, "evidence directory unreadable"), *also], key=repr), sorted(_reasons(payload), key=repr))
                        self.assertEqual([base / place], module.unlisted_directories(base / "reports" / "evidence"))  # type: ignore[attr-defined]
                        cases += 1
            self.assertEqual(3 * len(ENUMERATION_ERRORS), cases)
            # A directory of the evidence that is a link is not walked and is named.
            (base / "reports" / "evidence" / "LINKED").symlink_to(base / "reports" / "evidence" / "G1", target_is_directory=True)
            code, payload = run()
            self.assertIn(("", "reports/evidence/LINKED", "evidence directory unreadable"), _reasons(payload))

    def test_first_listing_error_is_reported_even_if_the_successor_becomes_visible(self) -> None:
        module = _pinned_module()
        content = b"input of the newer head"
        successor = _record("NEWER", supersedes=STRICT_PIN, inputs={"new.txt": _sha256(content)})
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": [STRICT_TASK]}, {
                "G0/pin.json": _PIN_RECORD,
                "G1/newer.json": successor,
            })
            hidden = base / "reports/evidence/G1"
            real_scandir = os.scandir
            unavailable = {str(hidden)}

            def refuse_once(path: str) -> object:
                if path in unavailable:
                    unavailable.remove(path)
                    raise OSError(errno.EIO, "transient listing failure", path)
                return real_scandir(path)

            def run() -> tuple[int, str, int, list[tuple[object, object, object]]]:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = module.main(["--root", str(base)])  # type: ignore[attr-defined]
                payload = json.loads(output.getvalue())
                return code, payload["status"], payload["checked_inputs"], _reasons(payload)

            with mock.patch.object(os, "scandir", refuse_once):
                result = run()
                self.assertFalse(unavailable)
                self.assertEqual((1, "FAIL", 0, [("", "reports/evidence/G1", "evidence directory unreadable")]), result)
                self.assertEqual((1, "FAIL", 1, [(STRICT_TASK, "new.txt", "file missing at HEAD")]), run())
                (base / "new.txt").write_bytes(content)
                self.assertEqual((0, "PASS", 1, []), run())

            evidence = base / "reports/evidence"
            stray = evidence / "G1/unreadable.json"
            stray.write_bytes(b"{")
            self.assertEqual(
                {STRICT_TASK: [evidence / "G0/pin.json", hidden / "newer.json"]},
                module.discover_records(evidence),  # type: ignore[attr-defined]
            )
            self.assertEqual([stray], module.unreadable_records(evidence))  # type: ignore[attr-defined]

    def test_an_input_whose_presence_cannot_be_inspected_is_a_finding(self) -> None:
        module = _load_validator()
        record = {"created_at": "2027-01-01T00:00:00Z", "inputs": {"scripts/input.py": "0" * 64}, "record_id": "ONLY", "task_id": STRICT_TASK}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _drift_tree(base, {"completed_evidence_tasks": [STRICT_TASK]}, {"G0/only.json": record})
            path = base / "reports" / "evidence" / "G0" / "only.json"
            real = Path.is_file

            def refusing(self: Path) -> bool:
                if self.name == "input.py":
                    raise PermissionError(errno.EACCES, "denied", str(self))
                return real(self)

            with mock.patch.object(Path, "is_file", refusing):
                findings = module.drift_for_record(base, path)  # type: ignore[attr-defined]
            self.assertEqual([(STRICT_TASK, "scripts/input.py", "file unreadable at HEAD")], [(item["task_id"], item["path"], item["reason"]) for item in findings])
            findings = module.drift_for_record(base, path)  # type: ignore[attr-defined]
            self.assertEqual(["file missing at HEAD"], [item["reason"] for item in findings])


WALK_TOKENS: tuple[str, ...] = (
    "/home/example",
    "text before /tmp/ and after",
    "/home/",
    "//tmp//",
    "/hom",
    "home/",
    "/tmp",
    "tmp/",
    "/Home/",
    "\\/home\\/",
    "/ho\"me/",
    "clean",
)


def _walk_skeletons(depth: int) -> list[object]:
    """Every container up to the depth with one hole, written ``...``, as a key or as a value."""
    found: list[object] = [...]
    if depth == 0:
        return found
    for inner in _walk_skeletons(depth - 1):
        found.append([inner])
        found.append(["first", inner])
        found.append([inner, {"other": 1}])
        found.append({"value": inner})
        found.append({"a": "first", "value": inner})
        found.append({"value": inner, "z": ["last"]})
        if inner is ...:
            # The hole as the key of an object, alone and among other members.
            found.append({...: 1})
            found.append({"a": "first", ...: ["under the key"]})
            found.append({...: {"nested": None}, "z": "last"})
    return found


def _walk_fill(skeleton: object, token: str) -> object:
    if skeleton is ...:
        return token
    if isinstance(skeleton, list):
        return [_walk_fill(item, token) for item in skeleton]
    if isinstance(skeleton, dict):
        return {(token if key is ... else key): _walk_fill(value, token) for key, value in skeleton.items()}
    return skeleton


def _walk_reversed(document: object) -> object:
    """The same document with the members of every container in the opposite order."""
    if isinstance(document, list):
        return [_walk_reversed(item) for item in reversed(document)]
    if isinstance(document, dict):
        return {key: _walk_reversed(value) for key, value in reversed(list(document.items()))}
    return document


def _text_names_a_workstation(raw: bytes) -> bool:
    """The oracle: the flat JSON text holds one of the two prefixes.

    The text is written without escapes of ``/`` and of non-ASCII characters,
    so a string of the document holds a prefix exactly when the text does: a
    quote always stands between two strings.
    """
    return b"/home/" in raw or b"/tmp/" in raw


class AssuranceWalkPropertyTests(unittest.TestCase):
    """SELF-CHECK-ORACOLO (2026-11-14): the visit of every key and value against the flat text."""

    def test_the_walk_finds_a_prefix_exactly_where_the_flat_text_holds_one(self) -> None:
        module = _load_validator()
        skeletons = _walk_skeletons(3)
        cases = 0
        found = 0
        for skeleton in skeletons:
            for token in WALK_TOKENS:
                document = _walk_fill(skeleton, token)
                raw = json.dumps(document, ensure_ascii=False).encode("utf-8")
                decoded = module.strict_json(raw)  # type: ignore[attr-defined]
                self.assertEqual(document, decoded)
                wanted = _text_names_a_workstation(raw)
                self.assertEqual(wanted, module._strings_have_workstation_prefix(decoded), raw)  # type: ignore[attr-defined]
                # The order of the members and one more container change nothing.
                turned = _walk_reversed(document)
                self.assertEqual(wanted, module._strings_have_workstation_prefix(turned), raw)  # type: ignore[attr-defined]
                self.assertEqual(wanted, module._strings_have_workstation_prefix([[document]]), raw)  # type: ignore[attr-defined]
                self.assertEqual(wanted, module._strings_have_workstation_prefix({"wrapped": {"again": document}}), raw)  # type: ignore[attr-defined]
                cases += 1
                found += wanted
        self.assertEqual((len(skeletons) * len(WALK_TOKENS), 4 * len(skeletons)), (cases, found))
        self.assertEqual((388, 4656, 1552), (len(skeletons), cases, found))

    def test_a_string_moved_between_key_and_value_is_still_found(self) -> None:
        module = _load_validator()
        pairs = 0
        for token in WALK_TOKENS:
            wanted = "/home/" in token or "/tmp/" in token
            for as_key, as_value in (
                ({token: "x"}, {"x": token}),
                ({"a": {token: None}}, {"a": {"k": token}}),
                ([{token: []}], [{"k": [token]}]),
                ({"a": [0, {token: {"b": 1}}]}, {"a": [0, {"b": {"c": token}}]}),
            ):
                pairs += 1
                self.assertEqual(wanted, module._strings_have_workstation_prefix(as_key), token)  # type: ignore[attr-defined]
                self.assertEqual(wanted, module._strings_have_workstation_prefix(as_value), token)  # type: ignore[attr-defined]
        self.assertEqual(4 * len(WALK_TOKENS), pairs)
        # A prefix split between two strings is in neither of them.
        for document in ({"/ho": "me/"}, ["/tm", "p/"], {"/home": "/"}, {"a": {"/": "tmp/"}}):
            raw = json.dumps(document).encode("utf-8")
            self.assertFalse(_text_names_a_workstation(raw), raw)
            self.assertFalse(module._strings_have_workstation_prefix(document), raw)  # type: ignore[attr-defined]

    def test_the_gate_reports_what_the_walk_finds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _init_repo(base)
            _point_origin_main(base)
            fresh = base / "reports" / "assurance" / "fresh.json"
            fresh.parent.mkdir(parents=True)
            module = _load_validator()
            checked = 0
            for skeleton in _walk_skeletons(1):
                for token in ("/home/example", "/tmp", "clean"):
                    raw = json.dumps(_walk_fill(skeleton, token), ensure_ascii=False).encode("utf-8")
                    fresh.write_bytes(raw)
                    error, findings = module.assurance_prefix_gate(base)  # type: ignore[attr-defined]
                    wanted = (
                        [("", "reports/assurance/fresh.json", "absolute workstation path in assurance json")]
                        if _text_names_a_workstation(raw)
                        else []
                    )
                    self.assertIsNone(error)
                    self.assertEqual(wanted, [(item["task_id"], item["path"], item["reason"]) for item in findings], raw)
                    checked += 1
            self.assertEqual(30, checked)


# --- the paths the plan validator checks -------------------------------------------------------


def _plan_repository(root: Path) -> str:
    """A repository with a base commit, a tracked change, untracked files and an ignored file."""
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "ocor-test@example.com")
    _git(root, "config", "user.name", "ocor test")
    _git(root, "config", "core.quotePath", "true")
    (root / "tracked.md").write_text("base\n", encoding="utf-8")
    (root / "stays.md").write_text("base\n", encoding="utf-8")
    (root / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").stdout.decode().strip()
    (root / "tracked.md").write_text("changed\n", encoding="utf-8")
    (root / "ignored.md").write_text("ignored\n", encoding="utf-8")
    return base


# Names Git quotes, or Python would split, when the list is read as lines of text.
ODD_NAMES = (
    "caf\u00e9.md",
    "two words.md",
    "line\u2028separator.md",
    "line\nfeed.md",
    "tab\tstop.md",
    'quo"te.md',
    "back\\slash.md",
    "next\x85line.md",
)


class PlanPathListTests(unittest.TestCase):
    """The plan validator checks the paths Git names, read once and read whole."""

    def setUp(self) -> None:
        self.module = _load_script("rem0066_cycle_projection_paths", PROJECTION)

    def test_lists_are_the_names_git_gives_separated_by_nul(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            for name in ODD_NAMES:
                (root / name).write_text("untracked\n", encoding="utf-8")
            (root / "directory").mkdir()
            (root / "directory" / "inner.md").write_text("untracked\n", encoding="utf-8")
            wanted = sorted(["tracked.md", "directory/inner.md", *ODD_NAMES])
            self.assertEqual(wanted, self.module.listed_paths(root, base))
            self.assertEqual(wanted, self.module.listed_paths(root, "HEAD"))
            self.assertEqual(wanted, self.module.listed_paths(root, base[:12]))
            # Oracle: the two lists of Git, read here as bytes.
            changed = _git(root, "diff", "--name-only", "--no-renames", "-z", base, "--").stdout.split(b"\0")
            others = _git(root, "ls-files", "--others", "--exclude-standard", "-z").stdout.split(b"\0")
            self.assertEqual(wanted, sorted({name.decode("utf-8") for name in (*changed, *others) if name}))
            # The reading it replaces: lines of text. It quotes one name and splits another.
            lines = _git(root, "ls-files", "--others", "--exclude-standard").stdout.decode("utf-8").splitlines()
            self.assertNotEqual(sorted(ODD_NAMES), sorted(set(lines) - {"directory/inner.md"}))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "all")
            self.assertEqual([], self.module.listed_paths(root, "HEAD"))
            self.assertEqual(wanted, self.module.listed_paths(root, base))

    def test_base_that_is_not_a_commit_gives_no_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            self.assertEqual(["tracked.md"], self.module.listed_paths(root, base))
            target = root / "written-by-an-option.txt"
            refused = (
                "9" * 40,
                "",
                " ",
                "HEAD^{tree}",
                "HEAD:tracked.md",
                f"--output={target}",
                "--no-index",
                "-p",
                "\uff28\uff25\uff21\uff24",
                "HEAD\0",
                "HEAD\n",
                "refs/heads/absent",
            )
            for text in refused:
                with self.subTest(base=text):
                    self.assertIsNone(self.module.listed_paths(root, text))
            self.assertFalse(target.exists())
            self.assertEqual(["tracked.md"], self.module.listed_paths(root, base.upper()))
            # The three commands of Git, as they are started: the base is after the option terminator.
            real = self.module._git_stdout
            started: list[tuple[str, ...]] = []

            def recorded(where: Path, *args: str) -> bytes | None:
                started.append(args)
                return real(where, *args)

            with mock.patch.object(self.module, "_git_stdout", recorded):
                self.assertEqual(["tracked.md"], self.module.listed_paths(root, "HEAD"))
            self.assertEqual(
                [
                    ("rev-parse", "--verify", "--quiet", "--end-of-options", "HEAD^{commit}"),
                    ("diff", "--name-only", "--no-renames", "-z", base, "--"),
                    ("ls-files", "--others", "--exclude-standard", "-z"),
                ],
                started,
            )

    def test_git_that_fails_or_gives_other_bytes_gives_no_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(self.module.listed_paths(Path(tmp), "HEAD"))
            self.assertIsNone(self.module.listed_paths(Path(tmp) / "absent", "HEAD"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            for failure in (FileNotFoundError("git"), OSError("git"), ValueError("embedded null byte"), subprocess.TimeoutExpired("git", 120), subprocess.SubprocessError("git")):
                with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                    self.assertIsNone(self.module.listed_paths(root, base))
            real = self.module._git_stdout
            for unanswered in ("diff", "ls-files"):

                def answer(root: Path, *args: str, unanswered: str = unanswered) -> bytes | None:
                    return None if args[0] == unanswered else real(root, *args)

                with self.subTest(unanswered=unanswered), mock.patch.object(self.module, "_git_stdout", answer):
                    self.assertIsNone(self.module.listed_paths(root, base))
            # A name that is not UTF-8: Git gives its bytes, and the list is not read.
            with open(os.path.join(os.fsencode(root), b"bad\xff.md"), "wb") as handle:
                handle.write(b"untracked\n")
            self.assertIsNone(self.module.listed_paths(root, base))

    def test_a_renamed_file_is_its_old_path_and_its_new_path(self) -> None:
        """The path that left is checked too, whatever Git is told about renames."""
        body = "".join(f"line {number} of a file long enough to be followed\n" for number in range(40))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            (root / "tracked.md").write_text("base\n", encoding="utf-8")
            (root / "old").mkdir()
            (root / "old" / "name.md").write_text(body, encoding="utf-8")
            (root / "kept.md").write_text(body + "kept\n", encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "second base")
            base = _git(root, "rev-parse", "HEAD").stdout.decode().strip()
            (root / "new").mkdir()
            _git(root, "mv", "old/name.md", "new/name.md")
            wanted = ["new/name.md", "old/name.md"]
            for renames in ("true", "false", "copies"):
                with self.subTest(staged=renames):
                    _git(root, "config", "diff.renames", renames)
                    self.assertEqual(wanted, self.module.listed_paths(root, base))
            # The reading it replaces follows the rename and loses the path that left.
            _git(root, "config", "diff.renames", "true")
            followed = _git(root, "diff", "--name-only", "-z", base, "--").stdout
            self.assertEqual(b"new/name.md\0", followed)
            # The oracle: the status of each path, without rename detection.
            status = _git(root, "diff", "--name-status", "--no-renames", "-z", base, "--").stdout
            self.assertEqual(b"A\0new/name.md\0D\0old/name.md\0", status)
            _git(root, "commit", "-q", "-m", "renamed")
            for renames in ("true", "false"):
                with self.subTest(committed=renames):
                    _git(root, "config", "diff.renames", renames)
                    self.assertEqual(wanted, self.module.listed_paths(root, base))
            # A copy is an addition: the path that stays is not listed.
            (root / "copy.md").write_text(body + "kept\n", encoding="utf-8")
            _git(root, "config", "diff.renames", "copies")
            self.assertEqual(["copy.md"], self.module.listed_paths(root, "HEAD"))

    def test_a_list_that_is_cut_or_holds_an_empty_name_is_not_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            real = self.module._git_stdout
            refused = (b"manifest", b"one\0two", b"\0", b"\0one\0", b"one\0\0two\0", b"one\0\0", b"one\0two\0\0", b"one\xff\0")
            read = ((b"", []), (b"one\0", ["one"]), (b"two\0one\0", ["one", "two"]), (b"one\0one\0", ["one"]), (" caf\u00e9 \0".encode(), [" caf\u00e9 "]))
            for command in ("diff", "ls-files"):
                for answer in refused:

                    def given(where: Path, *args: str, command: str = command, answer: bytes = answer) -> bytes | None:
                        if args[0] == command:
                            return answer
                        return b"" if args[0] in ("diff", "ls-files") else real(where, *args)

                    with self.subTest(command=command, refused=answer), mock.patch.object(self.module, "_git_stdout", given):
                        self.assertIsNone(self.module.listed_paths(root, base))
                for answer, wanted in read:

                    def listed(where: Path, *args: str, command: str = command, answer: bytes = answer) -> bytes | None:
                        if args[0] == command:
                            return answer
                        return b"" if args[0] in ("diff", "ls-files") else real(where, *args)

                    with self.subTest(command=command, read=answer), mock.patch.object(self.module, "_git_stdout", listed):
                        self.assertEqual(wanted, self.module.listed_paths(root, base))

    def test_validator_takes_its_paths_from_the_list_and_fails_without_it(self) -> None:
        import ast

        validator = _load_script("validate_ocor_development_plan_paths", PLAN_VALIDATOR)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _plan_repository(root)
            self.assertEqual(["tracked.md"], validator.rem0066_listed_paths(base, root))  # type: ignore[attr-defined]
            self.assertIsNone(validator.rem0066_listed_paths("--output=x", root))  # type: ignore[attr-defined]
        tree = ast.parse(PLAN_VALIDATOR.read_text(encoding="utf-8"))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        source = ast.unparse(main)
        self.assertEqual(1, source.count("rem0066_listed_paths(args.base_ref)"))
        self.assertIn("unauthorized = ['path lists unreadable'] if listed is None else", source)
        literals = {node.value for node in ast.walk(main) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        self.assertNotIn("ls-files", literals)
        self.assertNotIn("--name-only", literals)


if __name__ == "__main__":
    unittest.main()
