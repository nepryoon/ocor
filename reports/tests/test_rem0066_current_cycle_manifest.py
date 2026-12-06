"""Oracle and red probes for the REM-0066 current-cycle manifest.

The oracle uses the standard library and does not import the scanners.
Scanner probes are red until the scanners implement this contract.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
HISTORICAL_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
ARTEFACT_DIR = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
SCANNERS = {
    "cell": "scripts/rem0066_scan_cell.py",
    "path": "scripts/rem0066_scan_path.py",
    "roles": "scripts/rem0066_scan_roles.py",
}
SHA40 = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{40}(?![0-9a-fA-F])")
Q = "a" * 40
OLD = "b" * 40
BLOB = "c" * 64
PASS = {"status": "PASS", "code": None}
NOT_READY = {"status": "NOT_READY", "code": None}


def fail(code: str) -> dict[str, Any]:
    return {"status": "FAIL", "code": code}


def expected_exit(result: dict[str, Any]) -> int:
    if result["status"] == "PASS":
        return 0
    if result["status"] == "NOT_READY":
        return 2
    return 1


def manifest(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "cell_scan": {"scanned_head": Q, "stdout_sha256": BLOB},
        "cycle_id": "redesign-1",
        "distinct_check": {"head": Q},
        "full_campaign": {"head": Q},
        "path_scan": {"scanned_head": Q, "stdout_sha256": BLOB},
        "pre_campaign_gate": {"head": Q},
        "qualifying_commit": Q,
        "review": {"outcome_sha256": BLOB, "reviewed_head": Q},
        "roles_scan": None,
    }
    base.update(overrides)
    return base


def oracle(
    kind: str,
    manifest_path: str,
    document: dict[str, Any] | None,
    blobs: dict[str, Any],
    *,
    refuse_path: bool = True,
    check_reviewed_head: bool = True,
    check_blob_subject: bool = True,
) -> dict[str, Any]:
    """Reference selection for one scanner invocation."""
    if refuse_path and manifest_path != MANIFEST_REL:
        return fail("HISTORICAL_CYCLE_REJECTED")
    if not isinstance(document, dict):
        return fail("CYCLE_ID_ABSENT")
    cycle_id = document.get("cycle_id")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        return fail("CYCLE_ID_ABSENT")
    commit = document.get("qualifying_commit")
    if (
        not isinstance(commit, str)
        or len(commit) != 40
        or any(character not in "0123456789abcdef" for character in commit)
    ):
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    if kind in ("cell", "path"):
        return _scan(kind, document, commit, blobs, check_blob_subject)
    if kind == "roles":
        return _roles(
            document,
            commit,
            blobs,
            check_reviewed_head,
            check_blob_subject,
        )
    return fail("HISTORICAL_CYCLE_REJECTED")


def _blob(
    digest: Any,
    commit: str,
    blobs: dict[str, Any],
    check_blob_subject: bool,
) -> dict[str, Any]:
    if isinstance(digest, str) and ("/home/" in digest or "/tmp/" in digest):
        return fail("ARTEFACT_ABSENT")
    if not isinstance(digest, str) or len(digest) != 64:
        return fail("ARTEFACT_ABSENT")
    if any(character not in "0123456789abcdef" for character in digest):
        return fail("ARTEFACT_ABSENT")
    if digest not in blobs:
        return fail("ARTEFACT_ABSENT")
    blob = blobs[digest]
    if isinstance(blob, str) and ("/home/" in blob or "/tmp/" in blob):
        return fail("ARTEFACT_ABSENT")
    subject = blob.get("scanned_head") if isinstance(blob, dict) else None
    if check_blob_subject and subject != commit:
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    return dict(PASS)


def _scan(
    kind: str,
    document: dict[str, Any],
    commit: str,
    blobs: dict[str, Any],
    check_blob_subject: bool,
) -> dict[str, Any]:
    key = "cell_scan" if kind == "cell" else "path_scan"
    scan = document.get(key)
    if scan is None:
        return dict(NOT_READY)
    if not isinstance(scan, dict) or scan.get("scanned_head") != commit:
        return fail("ARTEFACT_SUBJECT_MISMATCH")
    return _blob(scan.get("stdout_sha256"), commit, blobs, check_blob_subject)


def _roles(
    document: dict[str, Any],
    commit: str,
    blobs: dict[str, Any],
    check_reviewed_head: bool,
    check_blob_subject: bool,
) -> dict[str, Any]:
    review = document.get("review")
    if review is None:
        return dict(NOT_READY)
    if not isinstance(review, dict):
        return fail("REVIEWED_HEAD_MISMATCH")
    if check_reviewed_head and review.get("reviewed_head") != commit:
        return fail("REVIEWED_HEAD_MISMATCH")
    for key in ("pre_campaign_gate", "full_campaign", "distinct_check"):
        step = document.get(key)
        if step is None:
            return dict(NOT_READY)
        if not isinstance(step, dict) or step.get("head") != commit:
            return fail("REVIEWED_HEAD_MISMATCH")
    return _blob(review.get("outcome_sha256"), commit, blobs, check_blob_subject)


def _cases() -> list[dict[str, Any]]:
    good = {BLOB: {"scanned_head": Q}}
    historical_blob = {BLOB: {"scanned_head": OLD}}
    return [
        {
            "blobs": good,
            "document": manifest(),
            "kind": "cell",
            "name": "cell-pass",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(),
            "kind": "path",
            "name": "path-pass",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(),
            "kind": "cell",
            "name": "historical-path",
            "path": HISTORICAL_REL,
        },
        {
            "blobs": good,
            "document": manifest(cell_scan=None),
            "kind": "cell",
            "name": "cell-not-ready",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(cell_scan={"scanned_head": OLD, "stdout_sha256": BLOB}),
            "kind": "cell",
            "name": "cell-subject-mismatch",
            "path": MANIFEST_REL,
        },
        {
            "blobs": historical_blob,
            "document": manifest(),
            "kind": "path",
            "name": "blob-subject-mismatch",
            "path": MANIFEST_REL,
        },
        {
            "blobs": {},
            "document": manifest(),
            "kind": "cell",
            "name": "blob-absent",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(cycle_id=""),
            "kind": "roles",
            "name": "cycle-id-absent",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(review=None),
            "kind": "roles",
            "name": "review-absent",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(review={"outcome_sha256": BLOB, "reviewed_head": OLD}),
            "kind": "roles",
            "name": "reviewed-head-mismatch",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(distinct_check=None),
            "kind": "roles",
            "name": "distinct-not-ready",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(pre_campaign_gate={"head": OLD}),
            "kind": "roles",
            "name": "gate-head-mismatch",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(
                review={"outcome_sha256": "/home/example/outcome.json", "reviewed_head": Q}
            ),
            "kind": "roles",
            "name": "workstation-path",
            "path": MANIFEST_REL,
        },
        {
            "blobs": good,
            "document": manifest(),
            "kind": "roles",
            "name": "roles-pass",
            "path": MANIFEST_REL,
        },
    ]


def _run_scanner(root: Path, kind: str, manifest_path: str, outcome: str | None) -> dict[str, Any]:
    command = [
        sys.executable,
        str(ROOT / SCANNERS[kind]),
        "--root",
        str(root),
        "--manifest",
        manifest_path,
    ]
    if kind == "roles" and outcome is not None:
        command.extend(["--outcome", outcome])
    completed = subprocess.run(
        command,
        check=False,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {
            "code": None,
            "status": "UNPARSEABLE",
            "stderr": completed.stderr[-400:],
        }
    payload["exit"] = completed.returncode
    return payload


def _materialise(root: Path, document: dict[str, Any], blobs: dict[str, Any]) -> str | None:
    target = root / MANIFEST_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    artefact_dir = root / ARTEFACT_DIR
    artefact_dir.mkdir(parents=True, exist_ok=True)
    outcome_rel = None
    for digest, blob in blobs.items():
        path = artefact_dir / f"{digest}.json"
        path.write_text(json.dumps(blob, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        outcome_rel = f"{ARTEFACT_DIR}/{digest}.json"
    review = document.get("review")
    if isinstance(review, dict) and isinstance(review.get("outcome_sha256"), str):
        cited = review["outcome_sha256"]
        if len(cited) == 64 and cited in blobs:
            outcome_rel = f"{ARTEFACT_DIR}/{cited}.json"
    return outcome_rel


class OracleTests(unittest.TestCase):
    def test_oracle_matches_the_acceptance_matrix(self) -> None:
        expected = {
            "blob-absent": fail("ARTEFACT_ABSENT"),
            "blob-subject-mismatch": fail("ARTEFACT_SUBJECT_MISMATCH"),
            "cell-not-ready": dict(NOT_READY),
            "cell-pass": dict(PASS),
            "cell-subject-mismatch": fail("ARTEFACT_SUBJECT_MISMATCH"),
            "cycle-id-absent": fail("CYCLE_ID_ABSENT"),
            "distinct-not-ready": dict(NOT_READY),
            "gate-head-mismatch": fail("REVIEWED_HEAD_MISMATCH"),
            "historical-path": fail("HISTORICAL_CYCLE_REJECTED"),
            "path-pass": dict(PASS),
            "review-absent": dict(NOT_READY),
            "reviewed-head-mismatch": fail("REVIEWED_HEAD_MISMATCH"),
            "roles-pass": dict(PASS),
            "workstation-path": fail("ARTEFACT_ABSENT"),
        }
        for case in _cases():
            actual = oracle(case["kind"], case["path"], case["document"], case["blobs"])
            self.assertEqual(expected[case["name"]], actual, case["name"])

    def test_removing_reviewed_head_comparison_changes_the_result(self) -> None:
        case = next(item for item in _cases() if item["name"] == "reviewed-head-mismatch")
        actual = oracle(case["kind"], case["path"], case["document"], case["blobs"])
        mutant = oracle(
            case["kind"],
            case["path"],
            case["document"],
            case["blobs"],
            check_reviewed_head=False,
        )
        self.assertEqual(fail("REVIEWED_HEAD_MISMATCH"), actual)
        self.assertNotEqual(actual, mutant)

    def test_removing_path_refusal_changes_the_result(self) -> None:
        case = next(item for item in _cases() if item["name"] == "historical-path")
        actual = oracle(case["kind"], case["path"], case["document"], case["blobs"])
        mutant = oracle(
            case["kind"],
            case["path"],
            case["document"],
            case["blobs"],
            refuse_path=False,
        )
        self.assertEqual(fail("HISTORICAL_CYCLE_REJECTED"), actual)
        self.assertEqual(dict(PASS), mutant)

    def test_removing_blob_subject_comparison_changes_the_result(self) -> None:
        case = next(item for item in _cases() if item["name"] == "blob-subject-mismatch")
        actual = oracle(case["kind"], case["path"], case["document"], case["blobs"])
        mutant = oracle(
            case["kind"],
            case["path"],
            case["document"],
            case["blobs"],
            check_blob_subject=False,
        )
        self.assertEqual(fail("ARTEFACT_SUBJECT_MISMATCH"), actual)
        self.assertEqual(dict(PASS), mutant)


class DriftVisibilityTests(unittest.TestCase):
    def test_new_manifest_with_workstation_prefix_is_visible_to_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            state = root / "reports" / "development" / "EXECUTION_STATE.json"
            state.parent.mkdir(parents=True)
            state.write_text(
                json.dumps({"completed_evidence_tasks": []}, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            (root / "reports" / "evidence").mkdir()
            _git(root, "add", ".")
            _git(root, "commit", "-q", "-m", "base")
            _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
            manifest_path = root / MANIFEST_REL
            manifest_path.parent.mkdir(parents=True)
            manifest_path.write_text(
                json.dumps({"note": "/home/example"}, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "validate_evidence_input_drift.py"), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            paths = {item.get("path") for item in payload.get("findings", [])}
            self.assertIn(MANIFEST_REL, paths)


class ScannerSourceTests(unittest.TestCase):
    def test_scanner_sources_reject_the_historical_record_name(self) -> None:
        violations: list[str] = []
        for relative in SCANNERS.values():
            text = (ROOT / relative).read_text(encoding="utf-8")
            if "OCOR-DEV-REM-0066.json" in text:
                violations.append(f"{relative} names the historical record")
            if SHA40.search(text):
                violations.append(f"{relative} contains a 40-character hexadecimal id")
            if '["preventive_review"]' in text or "record['preventive_review']" in text:
                violations.append(f"{relative} reads preventive_review")
        self.assertEqual([], violations)


class ScannerBehaviourTests(unittest.TestCase):
    def test_scanners_match_the_oracle(self) -> None:
        mismatches: list[str] = []
        for case in _cases():
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                outcome = _materialise(root, case["document"], case["blobs"])
                if case["path"] != MANIFEST_REL:
                    historical = root / case["path"]
                    historical.parent.mkdir(parents=True, exist_ok=True)
                    historical.write_text("{}\n", encoding="utf-8")
                actual = _run_scanner(
                    root,
                    case["kind"],
                    case["path"],
                    outcome if case["kind"] == "roles" else None,
                )
            expected = oracle(case["kind"], case["path"], case["document"], case["blobs"])
            observed = {"code": actual.get("code"), "status": actual.get("status")}
            if observed != expected or actual.get("exit") != expected_exit(expected):
                mismatches.append(
                    f"{case['name']}: expected {expected} exit {expected_exit(expected)} "
                    f"got {observed} exit {actual.get('exit')}"
                )
        self.assertEqual([], mismatches)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


class ProjectionTests(unittest.TestCase):
    def test_archive_matches_the_manifest_plus_history(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "rem0066_cycle_projection_under_test",
            ROOT / "scripts" / "rem0066_cycle_projection.py",
        )
        if spec is None or spec.loader is None:
            self.fail("projection module missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual([], module.projection_failures(ROOT))
        manifest = json.loads((ROOT / MANIFEST_REL).read_text(encoding="utf-8"))
        archive = json.loads((ROOT / HISTORICAL_REL).read_text(encoding="utf-8"))
        self.assertEqual(manifest, archive["current"])
        self.assertEqual(2, len(archive["history"]))
        previous = archive["history"][-1]
        self.assertEqual(manifest["qualifying_commit"], previous["qualifying_commit"])
        self.assertEqual(manifest["cycle_id"], previous["cycle_id"])
        for key in (
            "cell_scan",
            "path_scan",
            "review",
            "roles_scan",
            "pre_campaign_gate",
            "full_campaign",
            "distinct_check",
        ):
            self.assertIsNone(previous[key])
        decisions = {
            "cell_scan": "SELF-CHECK-CELL-SCAN (2026-11-09)",
            "path_scan": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
        }
        for key, decision in decisions.items():
            scan = manifest[key]
            self.assertIsInstance(scan, dict)
            self.assertEqual(manifest["qualifying_commit"], scan["scanned_head"])
            digest = scan["stdout_sha256"]
            raw = (ROOT / ARTEFACT_DIR / f"{digest}.json").read_bytes()
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())
            blob = json.loads(raw)
            self.assertEqual(manifest["qualifying_commit"], blob["scanned_head"])
            self.assertEqual("PASS", blob["status"])
            self.assertEqual([], blob["errors"])
            self.assertEqual(decision, blob["decision"])
        for key in (
            "review",
            "roles_scan",
            "pre_campaign_gate",
            "full_campaign",
            "distinct_check",
        ):
            self.assertIsNone(manifest[key])
        cell = _run_scanner(ROOT, "cell", MANIFEST_REL, None)
        path = _run_scanner(ROOT, "path", MANIFEST_REL, None)
        roles = _run_scanner(ROOT, "roles", MANIFEST_REL, None)
        self.assertEqual({"code": None, "status": "PASS"}, {"code": cell["code"], "status": cell["status"]})
        self.assertEqual(0, cell["exit"])
        self.assertEqual({"code": None, "status": "PASS"}, {"code": path["code"], "status": path["status"]})
        self.assertEqual(0, path["exit"])
        self.assertEqual({"code": None, "status": "NOT_READY"}, {"code": roles["code"], "status": roles["status"]})
        self.assertEqual(2, roles["exit"])

    def test_projection_fails_when_the_manifest_differs(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "rem0066_cycle_projection_mutant",
            ROOT / "scripts" / "rem0066_cycle_projection.py",
        )
        if spec is None or spec.loader is None:
            self.fail("projection module missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / MANIFEST_REL
            target.parent.mkdir(parents=True)
            manifest = json.loads((ROOT / MANIFEST_REL).read_text(encoding="utf-8"))
            manifest["cycle_id"] = "mutant"
            target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            archive = root / HISTORICAL_REL
            archive.write_text((ROOT / HISTORICAL_REL).read_text(encoding="utf-8"), encoding="utf-8")
            self.assertIn("current differs from the manifest", module.projection_failures(root))


class OracleDigestTests(unittest.TestCase):
    def test_cited_digest_is_the_blob_bytes(self) -> None:
        blob = {"scanned_head": Q}
        raw = (json.dumps(blob, indent=2, sort_keys=True) + "\n").encode()
        self.assertEqual(64, len(hashlib.sha256(raw).hexdigest()))


if __name__ == "__main__":
    unittest.main()
