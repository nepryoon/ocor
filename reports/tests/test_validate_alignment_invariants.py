#!/usr/bin/env python3
"""Positive and negative cases for scripts/validate_alignment_invariants.py.

Hermetic: snapshot checks run on an in-memory tree, difference checks on a
temporary git repository with one base commit and one head commit. Every rule has
a case that passes and a case that fails for the reason the rule states, so that a
rejection for another reason is not mistaken for the rule working.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def load_validator() -> ModuleType:
    path = ROOT / "scripts" / "validate_alignment_invariants.py"
    spec = importlib.util.spec_from_file_location("validate_alignment_invariants", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


V = load_validator()
FENCE = {"E1": 0, "E2": 0, "PoC_GO": "NO-GO", "Production_readiness": "NO-GO", "runtime_conformance": "NOT_ESTABLISHED"}


class MemoryTree(V.Tree):  # type: ignore[misc, name-defined]
    def __init__(self, files: dict[str, str]) -> None:
        self.entries = files

    def read(self, path: str) -> str | None:
        return self.entries.get(path)

    def exists(self, path: str) -> bool:
        prefix = path.rstrip("/") + "/"
        return path in self.entries or any(name.startswith(prefix) for name in self.entries)

    def files(self, prefix: str, suffix: str) -> list[str]:
        start = prefix.rstrip("/") + "/"
        return sorted(name for name in self.entries if name.startswith(start) and name.endswith(suffix))


def keys(check: Any) -> list[str]:
    return [item.key for item in check.findings]


def plan_tree(stated_tasks: int, stated_waves: int, gate_row: str) -> MemoryTree:
    backlog = {
        "gates": {"G0": {"required_tasks": ["OCOR-DEV-0001", "OCOR-DEV-0002"]}},
        "graph_analysis": {"parallel_waves": 2},
        "tasks": [{"id": "OCOR-DEV-0001"}, {"id": "OCOR-DEV-0002"}],
    }
    plan = (
        f"All workstreams are represented in the {stated_tasks}-task backlog.\n"
        f"The machine DAG has {stated_waves} waves.\n"
        f"| G0 | {gate_row} | entry |\n"
    )
    return MemoryTree({V.BACKLOG: json.dumps(backlog), V.PLAN_MD: plan})


class SnapshotChecks(unittest.TestCase):
    def test_plan_parity_passes_when_text_and_backlog_agree(self) -> None:
        check = V.check_plan_parity(plan_tree(2, 2, "OCOR-DEV-0001, OCOR-DEV-0002"))
        self.assertEqual(keys(check), [])

    def test_plan_parity_reports_each_disagreement(self) -> None:
        check = V.check_plan_parity(plan_tree(1, 3, "OCOR-DEV-0001"))
        self.assertEqual(keys(check), ["S01:task-count", "S01:waves", "S01:gate:G0"])

    def test_workflow_pins(self) -> None:
        pinned = "    steps:\n      - uses: actions/checkout@" + "a" * 40 + " # v4\n    runs-on: ubuntu-24.04\n"
        floating = "    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - uses: ./local\n"
        good = V.check_workflow_pins(MemoryTree({".github/workflows/a.yml": pinned}))
        bad = V.check_workflow_pins(MemoryTree({".github/workflows/a.yml": floating}))
        self.assertEqual(keys(good), [])
        self.assertEqual(
            keys(bad),
            ["S05:.github/workflows/a.yml:runs-on:ubuntu-latest", "S05:.github/workflows/a.yml:actions/checkout@v4"],
        )

    def test_dependency_pins_and_runtime_imports(self) -> None:
        pyproject = (
            '[build-system]\nrequires = ["setuptools==80.0.0"]\n'
            '[project]\ndependencies = ["PyYAML==6.0.2", "jsonschema>=4.18"]\n'
            '[project.optional-dependencies]\ntest = ["psycopg[binary]==3.2.10"]\n'
        )
        source = "import json\nimport yaml\nimport psycopg\nfrom ocor_runtime import errors\nfrom . import local\n"
        tree = MemoryTree(
            {
                V.RUNTIME_PYPROJECT: pyproject,
                "ocor-runtime/src/ocor_runtime/__init__.py": "",
                "ocor-runtime/src/ocor_runtime/adapter.py": source,
            }
        )
        self.assertEqual(keys(V.check_dependency_pins(tree)), ["S06:jsonschema"])
        self.assertEqual(keys(V.check_runtime_imports(tree)), ["S07:psycopg"])

    def test_document_links(self) -> None:
        readme = "[plan](docs/plan.md) [ci](.github/workflows) [gone](docs/missing.md#x) [web](https://example.org)"
        tree = MemoryTree({"README.md": readme, "docs/plan.md": "", ".github/workflows/a.yml": ""})
        self.assertEqual(keys(V.check_document_links(tree)), ["S08:README.md:docs/missing.md"])

    def test_fence_parity(self) -> None:
        def tree(e1: int) -> MemoryTree:
            claims = dict(FENCE, E1=e1)
            return MemoryTree(
                {
                    V.STATE: json.dumps({"claims": claims}),
                    V.METHODOLOGY: json.dumps({"evidence_fence": {"E1": 0, "E2": 0}}),
                }
            )

        self.assertEqual(keys(V.check_fence_parity(tree(0))), [])
        self.assertEqual(keys(V.check_fence_parity(tree(1))), [f"S09:{V.STATE}:E1"])

    def test_register_status_follows_merged_units(self) -> None:
        def tree(unit_status: str) -> MemoryTree:
            state = {"remediation_status": {"REM_0047_NCP_U01": {"status": unit_status}}}
            entries = [{"id": "NCR-C1-002", "remediation_unit": "OCOR-DEV-REM-0047", "status": "IN_REMEDIATION"}]
            return MemoryTree({V.STATE: json.dumps(state), V.NCR_REGISTER: json.dumps({"entries": entries})})

        self.assertEqual(keys(V.check_register_status(tree("IN_PROGRESS"))), [])
        merged = V.check_register_status(tree("RESOLVED_VERIFIED_SEALED_MERGED"))
        self.assertEqual(keys(merged), ["S10:in-remediation-with-merged-unit"])

    def test_unreadable_input_is_not_executed_never_pass(self) -> None:
        check = V.execute("S01", V.check_plan_parity, MemoryTree({}))
        self.assertTrue(check.not_executed)
        result = V.report([check], {"S01": V.BLOCKING}, {}, {})
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["checks"][0]["status"], "NOT_EXECUTED")


class Repository:
    """Temporary git repository: files of the base commit, then of the head commit."""

    def __init__(self, base: dict[str, str], head: dict[str, str | None]) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name)
        self.git("init", "-q", "-b", "main")
        self.commit(base)
        self.base = self.git("rev-parse", "HEAD")
        self.commit(head)
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args: str) -> str:
        address = "@".join(("test", "example.org"))
        identity = ["-c", "user.name=test", "-c", f"user.email={address}", "-c", "commit.gpgsign=false"]
        done = subprocess.run(["git", "-C", str(self.path), *identity, *args], capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def commit(self, files: dict[str, str] | dict[str, str | None]) -> None:
        for name, content in files.items():
            target = self.path / name
            if content is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "change")

    def difference(self) -> Any:
        return V.difference(self.path, self.base, self.head)

    def close(self) -> None:
        self.directory.cleanup()


BASE_FILES = {
    "inputs/normative/a.md": "source\n",
    "docs/OCOR_LLD_v1.1.md": "lld\n",
    V.DOSSIER + "registers/r.md": "register\n",
    V.STATE: json.dumps({"claims": FENCE}),
    V.METHODOLOGY: json.dumps({"evidence_fence": {"E1": 0, "E2": 0}}),
    "reports/evidence/G1/sealed.json": json.dumps({"status": "SEALED", "task_id": "T"}),
    "reports/evidence/G1/sealed.log": "raw\n",
    "reports/evidence/G1/candidate.json": json.dumps({"status": "CANDIDATE", "task_id": "T"}),
    "reports/evidence/G1/MANIFEST.json": json.dumps({"artifacts": [{"path": "sealed.json", "sha256": "1", "task_id": "T"}]}),
}


class DifferenceChecks(unittest.TestCase):
    def run_checks(self, head: dict[str, str | None]) -> dict[str, list[str]]:
        repository = Repository(BASE_FILES, head)
        self.addCleanup(repository.close)
        diff = repository.difference()
        return {identifier: keys(function(diff)) for identifier, function in V.DIFFERENCE_CHECKS}

    def test_permitted_change_passes_every_blocking_check(self) -> None:
        manifest = {
            "artifacts": [
                {"path": "sealed.json", "sha256": "1", "task_id": "T"},
                {"path": "new.json", "sha256": "2", "task_id": "U"},
            ]
        }
        found = self.run_checks(
            {
                V.DOSSIER + "registers/r2.md": "new register version\n",
                "reports/evidence/G1/new.json": json.dumps({"status": "SEALED", "tool": "scripts/verify.py"}),
                "reports/evidence/G1/candidate.json": json.dumps({"status": "SEALED", "task_id": "T"}),
                "reports/evidence/G1/MANIFEST.json": json.dumps(manifest),
                "ocor-runtime/src/x.py": "VALUE = 1\n",
            }
        )
        self.assertEqual([found[name] for name in ("D01", "D02", "D03", "D04", "D05", "D06", "D07")], [[]] * 7)

    def test_immutable_surfaces(self) -> None:
        found = self.run_checks(
            {
                "inputs/normative/b.md": "added\n",
                "docs/OCOR_LLD_v1.1.md": "edited\n",
                V.DOSSIER + "registers/r.md": None,
            }
        )
        self.assertEqual(
            found["D01"],
            ["D01:docs/OCOR_LLD_v1.1.md", "D01:inputs/normative/b.md", f"D01:{V.DOSSIER}registers/r.md"],
        )

    def test_claim_change_and_fence_change(self) -> None:
        found = self.run_checks(
            {
                V.STATE: json.dumps({"claims": dict(FENCE, PoC_GO="GO", Verified=0)}),
                V.METHODOLOGY: json.dumps({"evidence_fence": {"E1": 1, "E2": 0}}),
            }
        )
        self.assertEqual(found["D02"], [f"D02:{V.STATE}:PoC_GO", f"D02:{V.METHODOLOGY}:evidence_fence"])

    def test_sealed_evidence_is_append_only(self) -> None:
        found = self.run_checks(
            {
                "reports/evidence/G1/sealed.json": json.dumps({"status": "SEALED", "task_id": "changed"}),
                "reports/evidence/G1/sealed.log": "rewritten\n",
                "reports/evidence/G1/candidate.json": None,
                "reports/evidence/G1/MANIFEST.json": json.dumps({"artifacts": []}),
            }
        )
        self.assertEqual(
            found["D03"],
            [
                "D03:reports/evidence/G1/MANIFEST.json:sealed.json",
                "D03:reports/evidence/G1/candidate.json",
                "D03:reports/evidence/G1/sealed.json",
                "D03:reports/evidence/G1/sealed.log",
            ],
        )

    def test_out_of_repo_tool_personal_data_workflow_and_control_surface(self) -> None:
        # Fixture strings are assembled here so that this file holds no address or home path of its own.
        home = "/" + "home"
        record = {"tool": "~/.ocor-codex/unit/check_evidence.py", "contact": "@".join(("someone", "mail.example.net"))}
        found = self.run_checks(
            {
                "reports/assurance/U/record.json": json.dumps(record),
                "reports/assurance/U/notes.md": f"run in {home}/someone/projects and {home}/runner/work\n",
                ".github/workflows/new.yml": "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n",
            }
        )
        self.assertEqual(found["D04"], ["D04:reports/assurance/U/record.json:~/.ocor-codex/unit/check_evidence.py"])
        self.assertEqual(
            found["D05"],
            ["D05:reports/assurance/U/notes.md:home path", "D05:reports/assurance/U/record.json:e-mail address"],
        )
        self.assertEqual(
            found["D06"],
            ["D06:.github/workflows/new.yml:runs-on:ubuntu-latest", "D06:.github/workflows/new.yml:actions/checkout@v4"],
        )
        self.assertEqual(found["D07"], ["D07:.github/workflows/new.yml"])


class BaselineAndReport(unittest.TestCase):
    def finding(self, identifier: str, key: str) -> Any:
        check = V.Check(identifier, "title")
        check.add(key, "detail")
        return check

    def test_new_finding_fails_only_in_a_blocking_check(self) -> None:
        advisory = V.report([self.finding("S05", "x")], {}, {}, {})
        blocking = V.report([self.finding("S05", "x")], {"S05": V.BLOCKING}, {}, {})
        default_blocking = V.report([self.finding("D01", "inputs/a")], {}, {}, {})
        self.assertEqual((advisory["status"], blocking["status"], default_blocking["status"]), ("PASS", "FAIL", "FAIL"))

    def test_baselined_finding_does_not_fail_and_a_second_one_does(self) -> None:
        check = self.finding("S05", "x")
        accepted = {"S05:x": "F-08"}
        self.assertEqual(V.report([check], {"S05": V.BLOCKING}, accepted, {})["checks"][0]["status"], "BASELINED")
        check.add("y", "detail")
        result = V.report([check], {"S05": V.BLOCKING}, accepted, {})
        self.assertEqual((result["status"], result["summary"]["blocking_new_findings"]), ("FAIL", 1))

    def test_baseline_round_trip_and_rejections(self) -> None:
        document = V.baseline_document([self.finding("S05", "x")], "c" * 40, "F-08")
        modes, accepted = V.load_baseline(json.dumps(document))
        self.assertEqual((modes["D01"], modes["S05"], accepted), (V.BLOCKING, V.ADVISORY, {"S05:x": "F-08"}))
        with self.assertRaises(V.ValidatorError):
            V.load_baseline(json.dumps({"schema": "other"}))
        with self.assertRaises(V.ValidatorError):
            V.load_baseline(json.dumps(dict(document, modes={"S05": "OFF"})))


class BoundaryChecks(unittest.TestCase):
    def repository(self, base: dict[str, str], head: dict[str, str | None]) -> Repository:
        repository = Repository(base, head)
        self.addCleanup(repository.close)
        return repository

    def unavailable(self, identifier: str, subject: Any) -> None:
        function = dict(V.SNAPSHOT_CHECKS + V.DIFFERENCE_CHECKS)[identifier]
        check = V.execute(identifier, function, subject)
        self.assertTrue(check.not_executed, check)
        result = V.report([check], {identifier: V.BLOCKING}, {}, {})
        self.assertEqual((result["status"], result["checks"][0]["status"]), ("FAIL", "NOT_EXECUTED"))

    def test_strict_json_on_disk_and_git(self) -> None:
        repository = self.repository({"data": '{"v":1.5}'}, {})
        directory = V.DirectoryTree(repository.path)
        self.assertEqual(directory.json("data"), {"v": 1.5})
        for raw in (b'{"v":"\xff"}', b'{"a":{"v":1,"v":0}}', b'{"v":NaN}', b'{"v":Infinity}',
                    b'{"v":-Infinity}', b'{"v":1e9999}', b'{"v":"\\ud800"}', b'{"\\udfff":0}'):
            (repository.path / "data").write_bytes(raw)
            repository.commit({})
            for tree in (directory, V.GitTree(repository.path, "HEAD")):
                with self.subTest(raw=raw, source=type(tree).__name__), self.assertRaises(V.ValidatorError):
                    tree.json("data")

    def test_optional_absence_and_failed_directory_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = V.DirectoryTree(root)
            self.assertIsNone(tree.read("missing"))
            self.assertFalse(tree.exists("missing"))
            self.assertEqual(tree.files("missing", ".py"), [])
            (root / "folder").mkdir()
            (root / "file").write_text("ok", encoding="utf-8")
            (root / "broken").symlink_to(root / "missing")
            for path in ("folder", "broken", "file/child"):
                with self.subTest(path=path), self.assertRaises(V.ValidatorError):
                    tree.read(path)
            with self.assertRaises(V.ValidatorError):
                tree.files("file", ".py")
            with self.assertRaises(V.ValidatorError):
                tree.exists("file/child")
            with self.assertRaises(V.ValidatorError):
                V.DirectoryTree(root / "missing")

    def test_path_obstruction_is_not_optional_absence(self) -> None:
        for component in ("reports", "reports/development"):
            for kind in ("file", "link"):
                repo = self.repository({"ok/data": "content"}, {})
                target = repo.path / component
                target.parent.mkdir(parents=True, exist_ok=True)
                if kind == "file":
                    target.write_text("not a directory", encoding="utf-8")
                else:
                    target.symlink_to(repo.path / "ok", target_is_directory=True)
                repo.commit({})
                for tree in (V.DirectoryTree(repo.path), V.GitTree(repo.path, "HEAD")):
                    with self.subTest(component=component, kind=kind, source=type(tree).__name__):
                        self.assertEqual(tree.read("ok/data"), "content")
                        self.assertTrue(tree.exists("ok/data"))
                        self.assertEqual(tree.files("ok", "data"), ["ok/data"])
                        self.assertIsNone(tree.read("ok/missing/file"))
                        self.assertFalse(tree.exists("ok/missing/file"))
                        self.assertEqual(tree.files("ok/missing/file", ".json"), [])
                    for action in (tree.read, tree.exists, tree.files):
                        args = (V.STATE, ".json") if action == tree.files else (V.STATE,)
                        with self.subTest(component=component, kind=kind, action=action), self.assertRaises(V.ValidatorError):
                            action(*args)
                # difference() compares against the merge base. A real
                # removal commit is needed to exercise a blocked base.
                obstructed = repo.git("rev-parse", "HEAD")
                removal: dict[str, str | None] = {component: None}
                repo.commit(removal)
                for base, head in ((repo.base, obstructed), (obstructed, "HEAD")):
                    with self.subTest(component=component, kind=kind, obstructed_base=base == obstructed):
                        self.unavailable("D02", V.difference(repo.path, base, head))

    def test_path_links_are_not_regular_entries(self) -> None:
        for destination in ("present", "missing"):
            repo = self.repository({"README.md": "[reference](docs/link)", "docs/present": "text"}, {})
            (repo.path / "docs/link").symlink_to(destination)
            repo.commit({})
            for tree in (V.DirectoryTree(repo.path), V.GitTree(repo.path, "HEAD")):
                with self.subTest(destination=destination, source=type(tree).__name__):
                    self.unavailable("S08", tree)
                for suffix in ("link", ".md"):
                    with self.subTest(destination=destination, suffix=suffix, source=type(tree).__name__):
                        with self.assertRaises(V.ValidatorError):
                            tree.files("docs", suffix)

    def test_git_absence_listing_and_io_failure(self) -> None:
        repository = self.repository({"docs/é a.md": "first"}, {"docs/é a.md": "second"})
        tree = V.GitTree(repository.path, "HEAD")
        self.assertIsNone(tree.read("absent"))
        self.assertFalse(tree.exists("absent"))
        self.assertTrue(tree.exists("docs"))
        self.assertEqual(tree.files("docs", ".md"), ["docs/é a.md"])
        self.assertEqual(repository.difference().changes, (("M", "docs/é a.md"),))
        self.assertEqual(repository.difference().added_lines("docs"), [("docs/é a.md", "second")])
        repository.close()
        for read in (tree.read, tree.exists, lambda path: tree.files(path, ".md")):
            with self.subTest(read=read), self.assertRaises(V.ValidatorError):
                read("docs")

    def test_git_process_errors_and_malformed_output(self) -> None:
        from unittest.mock import patch

        repo = self.repository(BASE_FILES, {})
        for fault in (OSError("unavailable"), subprocess.TimeoutExpired("git", 1)):
            with self.subTest(fault=fault), patch.object(subprocess, "run", side_effect=fault):
                with self.assertRaises(V.ValidatorError):
                    V.run_git(repo.path, "status")
        invalid = subprocess.CompletedProcess([], 0, "bad output", "")
        with patch.object(V, "run_git", return_value=invalid), self.assertRaises(V.ValidatorError):
            V.GitTree(repo.path, "HEAD")
        tree = V.GitTree(repo.path, "HEAD")
        with patch.object(V, "run_git", return_value=invalid), self.assertRaises(V.ValidatorError):
            tree.files("docs", ".md")
        with patch.object(V, "run_git", return_value=invalid), self.assertRaises(V.ValidatorError):
            tree.read("docs/a")

    def test_bad_baseline_and_explicit_missing_baseline(self) -> None:
        import contextlib
        import io

        document = {"schema": V.BASELINE_SCHEMA}
        self.assertEqual(V.load_baseline(json.dumps(document)), ({}, {}))
        bad: dict[str, Any]
        for bad in ({"modes": 1}, {"modes": [["D01", "ADVISORY"]]}, {"accepted_findings": []},
                    {"accepted_findings": {"S01:x": 4}}, {"modes": {"D02": None}}, {"note": False}):
            with self.subTest(bad=bad), self.assertRaises(V.ValidatorError):
                V.load_baseline(json.dumps(document | bad))
        with self.assertRaises(V.ValidatorError):
            V.load_baseline('{"schema":"ocor-alignment-baseline/1","modes":{},"modes":{}}')
        repo = self.repository(BASE_FILES, {})
        baseline = repo.path / "invalid"
        baseline.write_bytes(b"\xff")
        for args in (["--baseline", str(baseline)], ["--baseline-ref", repo.base]):
            with self.subTest(args=args), contextlib.redirect_stdout(io.StringIO()) as output:
                rc = V.main(["--repo", str(repo.path), "--head-ref", repo.head, *args])
                self.assertEqual((rc, json.loads(output.getvalue())["status"]), (2, "NOT_EXECUTED"))

    def test_d02_claims_and_methodology_types_on_both_sides(self) -> None:
        for path, obj in (
            (V.STATE, {"claims": dict(FENCE, E1=False)}),
            (V.STATE, {"claims": dict(FENCE, E2=0.0)}),
            (V.STATE, {"claims": []}),
            (V.STATE, {"claims": {"PoC_GO": 0}}),
            (V.METHODOLOGY, {"evidence_fence": {"E1": False, "E2": 0}}),
            (V.METHODOLOGY, {"evidence_fence": None}),
        ):
            invalid = {**BASE_FILES, path: json.dumps(obj)}
            with self.subTest(path=path, obj=obj):
                self.unavailable("S09", MemoryTree(invalid))
                for base, head in ((BASE_FILES, invalid), (invalid, BASE_FILES)):
                    self.unavailable("D02", self.repository(base, {path: head[path]}).difference())

    def test_d03_malformed_base_record_does_not_authorise_rewrite(self) -> None:
        for raw in ("{", "[]", '{"status":false}', '{"status":"SEALED","status":"CANDIDATE"}'):
            with self.subTest(raw=raw):
                path = "reports/evidence/G1/sealed.json"
                repo = self.repository({**BASE_FILES, path: raw}, {"reports/evidence/G1/sealed.log": "edit"})
                self.unavailable("D03", repo.difference())
        diff = self.repository({"reports/assurance/note.md": "a"}, {"reports/assurance/note.md": "b"}).difference()
        self.assertEqual(keys(V.check_sealed_evidence(diff)), [])

    def test_d03_malformed_manifest_never_becomes_an_empty_set(self) -> None:
        path = "reports/evidence/G1/MANIFEST.json"
        valid = '{"artifacts":[]}'
        for raw in ("{", "[]", "{}", '{"artifacts":{}}', '{"artifacts":[null]}',
                    '{"artifacts":[{"path":"p","task_id":"T"}]}',
                    '{"artifacts":[{"path":"p","task_id":"T","sha256":1}]}'):
            for before, after in ((valid, raw), (raw, valid)):
                with self.subTest(before=before, after=after):
                    repo = self.repository({path: before}, {path: after})
                    self.unavailable("D03", repo.difference())

    def rejected_snapshot(self, identifier: str, files: dict[str, str], reason: str) -> None:
        tree = MemoryTree(files)
        check = V.execute(identifier, dict(V.SNAPSHOT_CHECKS)[identifier], tree)
        self.assertEqual(check.not_executed, reason)
        self.unavailable(identifier, tree)

    def test_s02_traceability_columns_rows_and_strict_quotes(self) -> None:
        files = {
            V.REGISTER: "| FR-001 | One |\n",
            V.MATRIX: '{"rows":[{"requirement_id":"FR-001"}]}',
            V.BACKLOG: '{"tasks":[{"requirement_ids":["FR-001"]}]}',
        }
        for header, row in (("requirement_id,note", 'FR-001,"x,y"'), ("note,requirement_id", '"x,y",FR-001')):
            with self.subTest(header=header):
                valid = {**files, V.TRACE_CSV: f"{header}\n{row}\n"}
                self.assertEqual(keys(V.check_requirement_universe(MemoryTree(valid))), [])
                different = {**valid, V.TRACE_CSV: valid[V.TRACE_CSV].replace("FR-001", "FR-002")}
                self.assertEqual(keys(V.check_requirement_universe(MemoryTree(different))), ["S02:traceability-plan"])
        columns = "ValidatorError: invalid traceability columns"
        shape = "ValidatorError: invalid traceability row"
        for csv_text, reason in (
            ("requirement_id,note,note\nFR-001,x,y\n", columns),
            ("requirement_id,requirement_id\nFR-001,FR-001\n", columns),
            ("id,note\nFR-001,x\n", columns),
            ("", columns),
            ("requirement_id,note\nFR-001,x,y\n", shape),
            ("requirement_id,note\nFR-001\n", shape),
            ('requirement_id,note\nFR-001,"x\n', "Error: unexpected end of data"),
        ):
            with self.subTest(csv=csv_text):
                self.rejected_snapshot("S02", {**files, V.TRACE_CSV: csv_text}, reason)
        self.rejected_snapshot("S02", files, f"ValidatorError: {V.TRACE_CSV} is absent")

        complete = {**files, V.TRACE_CSV: "requirement_id\nFR-001\n"}
        for path, key, valid_row, field, content in (
            (V.MATRIX, "rows", {"requirement_id": "FR-001"}, "requirement_id", 1),
            (V.BACKLOG, "tasks", {"requirement_ids": ["FR-001"]}, "requirement_ids", [1]),
        ):
            for values, expected in (({}, "an array"), ([False], "an object"), ([{**valid_row, field: content}], "a string")):
                with self.subTest(source=path, expected=expected):
                    self.rejected_snapshot("S02", {**complete, path: json.dumps({key: values})},
                                           f"ValidatorError: expected {expected}")
        self.rejected_snapshot("S02", {**complete, V.BACKLOG: '{"tasks":[{"requirement_ids":"FR-001"}]}'},
                               "ValidatorError: expected an array")
        self.rejected_snapshot("S02", {k: v for k, v in complete.items() if k != V.REGISTER},
                               f"ValidatorError: {V.REGISTER} is absent")

    def test_s03_s04_typed_state_and_config_fields(self) -> None:
        identifier = "GITHUB-BRANCH-PROTECTION-001"
        entry = {"id": identifier, "status": "RESOLVED"}
        state = {"remediation_status": {identifier: entry}, "blockers": [entry],
                 "latest_ci_evidence": {"required_checks": ["unit"]}}
        config = {"mandatory_check_contexts": ["unit"], "compensating_protection": {"status": "RESOLVED"}}
        services = {"services": [{"id": "test"}]}
        infra = {"services_ready": ["test"]}
        method = {"deviations": [entry]}
        data = {V.STATE: state, V.RUNNER_CONFIG: config, V.SERVICES_LOCK: services,
                V.INFRASTRUCTURE_STATE: infra, V.METHOD_COMPLIANCE: method}

        def snapshot(path: str, change: Any) -> dict[str, str]:
            return {name: json.dumps(value) for name, value in {**data, path: change}.items()}

        ok = MemoryTree(snapshot(V.STATE, state))
        self.assertEqual(keys(V.check_state_satellites(ok)), [])
        self.assertEqual(keys(V.check_runner_config(ok)), [])
        missing = MemoryTree(snapshot(V.INFRASTRUCTURE_STATE, {"services_ready": []}))
        self.assertEqual(keys(V.check_state_satellites(missing)), ["S03:infrastructure-services"])
        stale = MemoryTree(snapshot(V.METHOD_COMPLIANCE, {"deviations": [dict(entry, status="OPEN")]}))
        self.assertEqual(keys(V.check_state_satellites(stale)), [f"S03:method-compliance:{identifier}"])
        pending = dict(config, mandatory_check_contexts=[], compensating_protection={"status": "EXTERNAL_CONTROL_PENDING"})
        self.assertEqual(keys(V.check_runner_config(MemoryTree(snapshot(V.RUNNER_CONFIG, pending)))),
                         ["S04:mandatory-check-contexts", "S04:compensating-protection"])

        # Change only one cell per case. Valid neighbours keep earlier reads live.
        for rule, path, parts, expected in (
            ("S03", V.SERVICES_LOCK, ("services",), "an array"),
            ("S03", V.SERVICES_LOCK, ("services", 0), "an object"),
            ("S03", V.SERVICES_LOCK, ("services", 0, "id"), "a string"),
            ("S03", V.INFRASTRUCTURE_STATE, ("services_ready",), "an array"),
            ("S03", V.INFRASTRUCTURE_STATE, ("services_ready", 0), "a string"),
            ("S03", V.STATE, ("remediation_status",), "an object"),
            ("S03", V.STATE, ("remediation_status", identifier), "an object"),
            ("S03", V.STATE, ("remediation_status", identifier, "status"), "a string"),
            ("S03", V.METHOD_COMPLIANCE, ("deviations",), "an array"),
            ("S03", V.METHOD_COMPLIANCE, ("deviations", 0), "an object"),
            ("S03", V.METHOD_COMPLIANCE, ("deviations", 0, "id"), "a string"),
            ("S03", V.METHOD_COMPLIANCE, ("deviations", 0, "status"), "a string"),
            ("S04", V.STATE, ("latest_ci_evidence",), "an object"),
            ("S04", V.STATE, ("latest_ci_evidence", "required_checks"), "an array"),
            ("S04", V.STATE, ("latest_ci_evidence", "required_checks", 0), "a string"),
            ("S04", V.RUNNER_CONFIG, ("mandatory_check_contexts",), "an array"),
            ("S04", V.RUNNER_CONFIG, ("mandatory_check_contexts", 0), "a string"),
            ("S04", V.RUNNER_CONFIG, ("compensating_protection",), "an object"),
            ("S04", V.RUNNER_CONFIG, ("compensating_protection", "status"), "a string"),
            ("S04", V.STATE, ("blockers",), "an array"),
            ("S04", V.STATE, ("blockers", 0), "an object"),
            ("S04", V.STATE, ("blockers", 0, "id"), "a string"),
            ("S04", V.STATE, ("blockers", 0, "status"), "a string"),
        ):
            invalid_values: tuple[object, ...] = (None, False, 1, [], {}, "text")
            for bad in invalid_values:
                if type(bad) is {"an object": dict, "an array": list, "a string": str}[expected]:
                    continue
                with self.subTest(rule=rule, source=path, field=parts, value=bad):
                    changed = json.loads(json.dumps(data[path]))
                    parent = changed
                    for part in parts[:-1]:
                        parent = parent[part]
                    parent[parts[-1]] = bad
                    self.rejected_snapshot(rule, snapshot(path, changed), f"ValidatorError: expected {expected}")

    def test_s10_incomplete_register_entries(self) -> None:
        entry = {"id": "NCR-C1-002", "status": "IN_REMEDIATION", "remediation_unit": "OCOR-DEV-REM-0047"}

        def files(row: Any) -> dict[str, str]:
            return {V.STATE: "{}", V.NCR_REGISTER: json.dumps({"entries": [row]})}

        for row in (entry, dict(entry, status="OPEN", remediation_unit="")):
            self.assertEqual(keys(V.check_register_status(MemoryTree(files(row)))), [])
        for field in entry:
            for blank in ("", " \t"):
                with self.subTest(field=field, blank=blank):
                    self.rejected_snapshot("S10", files({**entry, field: blank}), "ValidatorError: incomplete register entry")
            missing = {key: value for key, value in entry.items() if key != field}
            self.rejected_snapshot("S10", files(missing), "ValidatorError: expected a string")
        self.rejected_snapshot("S10", files(dict(entry, status=False)), "ValidatorError: expected a string")
        self.rejected_snapshot("S10", files([]), "ValidatorError: expected an object")

    def test_snapshot_fields_reject_implicit_coercion(self) -> None:
        plan = plan_tree(2, 2, "OCOR-DEV-0001, OCOR-DEV-0002")
        services = {V.STATE: "{}", V.METHOD_COMPLIANCE: "{}", V.SERVICES_LOCK: '{"services":[{"id":"1"}]}',
                    V.INFRASTRUCTURE_STATE: '{"services_ready":[1]}'}
        for identifier, files in (
            ("S01", {**plan.entries, V.BACKLOG: plan.entries[V.BACKLOG].replace('"parallel_waves": 2', '"parallel_waves": true')}),
            ("S02", {V.REGISTER: "", V.MATRIX: '{"rows":{}}', V.TRACE_CSV: "requirement_id\n", V.BACKLOG: '{"tasks":[]}'}),
            ("S03", services),
            ("S03", {**services, V.INFRASTRUCTURE_STATE: "{}", V.METHOD_COMPLIANCE: '{"deviations":[{"status":2}]}'}),
            ("S04", {V.STATE: '{"blockers":[false]}', V.RUNNER_CONFIG: "{}"}),
            ("S04", {V.STATE: "{}", V.RUNNER_CONFIG: '{"mandatory_check_contexts":"a"}'}),
            ("S06", {V.RUNTIME_PYPROJECT: "[project]\ndependencies=[1]"}),
            ("S07", {V.RUNTIME_PYPROJECT: '[project]\ndependencies="abc"'}),
            ("S10", {V.STATE: '{"remediation_status":{"REM_0001":[]}}', V.NCR_REGISTER: "{}"}),
        ):
            with self.subTest(identifier=identifier, files=files):
                self.unavailable(identifier, MemoryTree(files))

    def test_permutations_and_round_trips(self) -> None:
        from itertools import permutations

        entries = [{"path": p, "sha256": str(i), "task_id": "T"} for i, p in enumerate(("a", "b", "é"))]
        expected = {(e["path"], e["sha256"], "T") for e in entries}
        for order in permutations(entries):
            for ascii_only in (True, False):
                data = {"artifacts": list(order), "extra": {"empty": [], "other": [None, False, 1, 1.5]}}
                tree = MemoryTree({"data": json.dumps(data, ensure_ascii=ascii_only)})
                with self.subTest(order=[e["path"] for e in order], ascii_only=ascii_only):
                    self.assertEqual(tree.json("data"), data)
                    self.assertEqual(V.manifest_entries(tree, "data"), expected)

    def test_typed_fields_and_non_finite_numbers(self) -> None:
        value: Any
        entry: dict[str, Any]
        for name, valid in V.EXPECTED_CLAIMS.items():
            for value in (None, [], {}, False, True, 0.0, 0, "0"):
                if type(value) is type(valid):
                    continue
                with self.subTest(claim=name, value=value), self.assertRaises(V.ValidatorError):
                    V.claims_of(MemoryTree({"p": json.dumps({"claims": {name: value}})}), "p")
        for field in ("path", "sha256", "task_id"):
            for value in (None, [], {}, False, 1, 1.0, ""):
                entry = {"path": "p", "sha256": "1", "task_id": "T", field: value}
                with self.subTest(field=field, value=value), self.assertRaises(V.ValidatorError):
                    V.manifest_entries(MemoryTree({"p": json.dumps({"artifacts": [entry]})}), "p")
        for token in ("NaN", "Infinity", "-Infinity", "1e999", "-1e999"):
            for form in ('{"v":%s}', '{"v":[{"nested":%s}]}'):
                with self.subTest(token=token, form=form), self.assertRaises(V.ValidatorError):
                    MemoryTree({"p": form % token}).json("p")

    def test_git_names_round_trip_without_newline_translation(self) -> None:
        from itertools import product

        separators = ("\r", "\n", "\r\n")
        files = {f"d/a{x}b{y}c": f"value {i}\n" for i, (x, y) in enumerate(product(separators, repeat=2))}
        repo = self.repository({}, dict(files))
        diff = repo.difference()
        self.assertEqual(diff.changes, tuple(("A", name) for name in sorted(files)))
        self.assertEqual(diff.head.files("d", "c"), sorted(files))
        self.assertEqual({name: diff.head.read(name) for name in files}, files)
        self.assertEqual(diff.added_lines(), [(name, files[name].rstrip("\n")) for name in sorted(files)])

    def test_git_response_types_and_object_ids(self) -> None:
        from unittest.mock import patch

        good = "1" * 40
        self.assertEqual(V._oid(good + "\n"), good)
        for oid in ("", "é" * 40, "g" * 40, good + "\n\n", good[:-1]):
            with self.subTest(oid=oid), self.assertRaises(V.ValidatorError):
                V._oid(oid)
        invalid_code: Any = 0.0
        result: Any
        for result in (None, {}, [None], subprocess.CompletedProcess([], False, good, ""),
                       subprocess.CompletedProcess([], invalid_code, good, ""), subprocess.CompletedProcess([], 0, None, ""),
                       subprocess.CompletedProcess([], 0, good, []), subprocess.CompletedProcess([], 1, good, "")):
            with self.subTest(result=result), patch.object(V, "run_git", return_value=result):
                with self.assertRaises(V.ValidatorError):
                    V._git(Path("."), "rev-parse", "HEAD")

    def test_nested_unicode_keys_and_values(self) -> None:
        for encoded in (r'"\ud800"', r'"\udfff"', r'"\ud83d\ude00"'):
            for pair in (encoded + ":1", '"key":' + encoded):
                data = '{"nested":[{' + pair + '}]}'
                with self.subTest(pair=pair):
                    if encoded == r'"\ud83d\ude00"':
                        self.assertEqual(V._document(data, "fixture"), json.loads(data))
                    else:
                        with self.assertRaises(V.ValidatorError):
                            V._document(data, "fixture")

    def test_added_lines_are_data_even_if_they_look_like_headers(self) -> None:
        paths = ("a", "d/b c", "d/é", "d/with\ttab", "d/with\nline")
        content = "++ b/file\n@@ -0 +1 @@\n+more\n"
        repo = self.repository({}, dict.fromkeys(paths, content))
        diff = repo.difference()
        self.assertEqual(diff.changes, tuple(("A", path) for path in sorted(paths)))
        self.assertEqual(diff.added_lines(), [(p, line) for p in sorted(paths) for line in content.splitlines()])

    def test_git_invalid_utf8_and_missing_blob(self) -> None:
        repo = self.repository({"data": "{}"}, {})
        tree = V.GitTree(repo.path, "HEAD")
        path = repo.path / "data"
        path.write_bytes(b"\xff")
        repo.commit({})
        with self.assertRaises(V.ValidatorError):
            V.GitTree(repo.path, "HEAD").read("data")
        with self.assertRaises(V.ValidatorError):
            V.difference(repo.path, repo.base, "HEAD").added_lines()
        oid = repo.git("rev-parse", f"{repo.base}:data")
        (repo.path / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
        with self.assertRaises(V.ValidatorError):
            tree.read("data")

    def test_listing_and_process_failures_are_typed(self) -> None:
        from unittest.mock import patch

        repo = self.repository(BASE_FILES, {})
        for fault in (ProcessLookupError(), subprocess.SubprocessError(), UnicodeDecodeError("utf8", b"\xff", 0, 1, "bad")):
            with self.subTest(fault=fault), patch.object(subprocess, "run", side_effect=fault):
                with self.assertRaises(V.ValidatorError):
                    V.run_git(repo.path, "status")
        original = V.run_git
        for output in ("M\0", "?\0path\0", "M\0path", "M\0\0"):
            def malformed(root: Path, *args: str) -> Any:
                if args[0] == "diff":
                    return subprocess.CompletedProcess(args, 0, output, "")
                return original(root, *args)
            with self.subTest(output=output), patch.object(V, "run_git", side_effect=malformed):
                with self.assertRaises(V.ValidatorError):
                    repo.difference()
        tree = V.DirectoryTree(repo.path)
        with patch.object(Path, "iterdir", side_effect=PermissionError()):
            with self.assertRaises(V.ValidatorError):
                tree.files("reports", ".json")
        with patch.object(Path, "read_text", side_effect=PermissionError()):
            with self.assertRaises(V.ValidatorError):
                tree.read(V.STATE)

    def test_baseline_write_error_and_incomplete_snapshot(self) -> None:
        import contextlib
        import io

        repo = self.repository(BASE_FILES, {})
        output = repo.path / "baseline"
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            rc = V.main(["--root", str(repo.path), "--write-baseline", str(output)])
        self.assertEqual((rc, json.loads(stream.getvalue())["status"]), (2, "NOT_EXECUTED"))
        self.assertFalse(output.exists())

    def test_listed_snapshot_file_disappears_or_is_invalid(self) -> None:
        from unittest.mock import patch

        for identifier, path in (("S05", ".github/workflows/a.yaml"), ("S07", "ocor-runtime/src/b.py")):
            tree = MemoryTree({path: "", V.RUNTIME_PYPROJECT: "[project]"})
            with self.subTest(identifier=identifier), patch.object(tree, "read", side_effect=lambda p: None if p == path else tree.entries[p]):
                self.unavailable(identifier, tree)
        self.unavailable("S07", MemoryTree({V.RUNTIME_PYPROJECT: "[project]", "ocor-runtime/src/b.py": "def ("}))
        self.unavailable("S06", MemoryTree({V.RUNTIME_PYPROJECT: "[project"}))
        self.unavailable("S02", MemoryTree({V.REGISTER: "", V.MATRIX: '{"rows":[]}', V.TRACE_CSV: "requirement_id,requirement_id\n", V.BACKLOG: '{"tasks":[]}'}))

    def test_review_toml_checks_every_float_before_projection(self) -> None:
        files = {"ocor-runtime/src/ocor_runtime/__init__.py": ""}
        prefix = '[project]\ndependencies=["PyYAML==6.0.2"]\n[tool.nested]\ndata=[{x='
        good = MemoryTree({**files, V.RUNTIME_PYPROJECT: prefix + "1e2}]"})
        self.assertEqual(V.runtime_requirements(good), (["PyYAML==6.0.2"], []))
        for token in ("nan", "+nan", "-nan", "inf", "+inf", "-inf", "1e999", "-1e999", "?"):
            bad = MemoryTree({**files, V.RUNTIME_PYPROJECT: prefix + token + "}]"})
            with self.subTest(token=token), self.assertRaises(V.ValidatorError):
                V.runtime_requirements(bad)
            for check in ("S06", "S07"):
                with self.subTest(token=token, check=check):
                    self.unavailable(check, bad)

    def test_review_claims_closed_and_required_on_both_sides(self) -> None:
        from types import SimpleNamespace

        base = MemoryTree(BASE_FILES)
        for path, field, valid in (
            (V.STATE, "claims", FENCE),
            (V.METHODOLOGY, "evidence_fence", {"E1": 0, "E2": 0}),
        ):
            invalid = [{}, {field: {}}, {field: {**valid, "MVP_GO": "GO"}}]
            invalid.extend({field: {**valid, "E3": x}} for x in (0, False, 0.0, 99))
            invalid.extend({field: {k: v for k, v in valid.items() if k != key}} for key in valid)
            for row in invalid:
                tree = MemoryTree({**BASE_FILES, path: json.dumps(row)})
                with self.subTest(path=path, row=row):
                    self.unavailable("S09", tree)
                    for left, right in ((base, tree), (tree, base)):
                        self.unavailable("D02", SimpleNamespace(base=left, head=right))
        extended = MemoryTree({**BASE_FILES, V.STATE: json.dumps({"claims": dict(FENCE, Verified=0)})})
        self.assertEqual(keys(V.check_claims_unchanged(SimpleNamespace(base=base, head=extended))), [])
        self.assertEqual(keys(V.check_fence_parity(extended)), [])

    def test_review_baseline_grammar(self) -> None:
        good = V.baseline_document([], "c" * 40, "ref")
        good["accepted_findings"] = {"S01:docs/è": "rapporto §1"}
        self.assertEqual(V.load_baseline(json.dumps(good))[1], good["accepted_findings"])
        for commit in ("", "c" * 39, "c" * 41, "c" * 40 + "\n", "z" * 40, "１" * 40):
            with self.subTest(commit=commit), self.assertRaises(V.ValidatorError):
                V.load_baseline(json.dumps(dict(good, analysed_commit=commit)))
        for key in ("", "S01 ", "S00", "D08", "S１１", "S1", "S11", "D07\n"):
            with self.subTest(mode=key), self.assertRaises(V.ValidatorError):
                V.load_baseline(json.dumps(dict(good, modes={key: "BLOCKING"})))
        for key, value in (("", "x"), ("S01:", "x"), ("S01:x", " "), ("D08:x", "ok"), ("S01", "ref")):
            with self.subTest(key=key, value=value), self.assertRaises(V.ValidatorError):
                V.load_baseline(json.dumps(dict(good, accepted_findings={key: value})))
        with self.assertRaises(V.ValidatorError):
            V.load_baseline(json.dumps(dict(good, unknown=True)))

    def test_review_unconditional_register_fields(self) -> None:
        def tree(unit: Any, entry: dict[str, Any]) -> MemoryTree:
            return MemoryTree({
                V.STATE: json.dumps({"remediation_status": {"OTHER": unit}}),
                V.NCR_REGISTER: json.dumps({"entries": [entry]}),
            })

        valid = {"id": "NCR-C1-002", "status": "OPEN", "remediation_unit": ""}
        self.assertEqual(keys(V.check_register_status(tree({"status": "OPEN"}, valid))), [])
        invalid_units: tuple[object, ...] = (False, None, [], {"status": 1})
        for bad in invalid_units:
            with self.subTest(unit=bad):
                self.unavailable("S10", tree(bad, valid))
        for status in ("OPEN", "IN_REMEDIATION", "REFUTED"):
            for field in ("id", "remediation_unit"):
                for value in (None, [None], 123, False):
                    entry = dict(valid, status=status, remediation_unit="OCOR-DEV-REM-0047")
                    with self.subTest(status=status, field=field, value=value):
                        self.unavailable("S10", tree({}, {**entry, field: value}))

    def test_review_relative_link_parity(self) -> None:
        names = ("docs//plan.md", "docs/./plan.md", ".", "./", "docs/", "docs//missing")
        repo = self.repository({"docs/plan.md": "", "README.md": "\n".join(f"[p]({n})" for n in names)}, {})
        for tree in (V.DirectoryTree(repo.path), V.GitTree(repo.path, "HEAD")):
            with self.subTest(source=type(tree).__name__):
                self.assertEqual(keys(V.check_document_links(tree)), ["S08:README.md:docs//missing"])

    def test_boundary_oracle_directory_root_and_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            (root / "inside").write_text("ok", encoding="utf-8")
            outside = root.parent / "outside"
            outside.write_text("not in tree", encoding="utf-8")
            tree = V.DirectoryTree(root)
            self.assertEqual(tree.read("inside"), "ok")
            with self.assertRaises(V.ValidatorError) as caught:
                V.DirectoryTree(outside)
            self.assertIn(f"{outside} is not a directory", str(caught.exception))
            for path in (str(outside), "../outside", "sub/../inside"):
                for action in (tree.read, tree.exists, tree.files):
                    args = (path, ".md") if action == tree.files else (path,)
                    with self.subTest(path=path, action=action):
                        with self.assertRaises(V.ValidatorError) as caught:
                            action(*args)
                        self.assertEqual(str(caught.exception), f"path outside tree: {path}")

    def test_boundary_oracle_existing_blob_and_tree(self) -> None:
        repo = self.repository({"docs/guide.md": "guide"}, {})
        for tree in (V.DirectoryTree(repo.path), V.GitTree(repo.path, repo.head)):
            with self.subTest(source=type(tree).__name__):
                self.assertEqual(tree.read("docs/guide.md"), "guide")
                self.assertEqual(tree.files("docs", ".md"), ["docs/guide.md"])
                with self.assertRaises(V.ValidatorError) as caught:
                    tree.read("docs")
                self.assertEqual(str(caught.exception), "docs is not a regular file")
                with self.assertRaises(V.ValidatorError) as caught:
                    tree.files("docs/guide.md", ".md")
                self.assertEqual(str(caught.exception), "docs/guide.md is not a directory")

    def test_boundary_oracle_document_links_before_lookup(self) -> None:
        for name in ("README.md", "AGENTS.md", "PLANS.md"):
            tree = MemoryTree({name: "[plan](./docs/plan.md#intro)", "docs/plan.md": ""})
            self.assertEqual(keys(V.check_document_links(tree)), [])
            for target in ("/outside", "../outside", "dir/../../outside"):
                with self.subTest(document=name, target=target):
                    # The in-memory reader itself permits these names. Only S08 can reject them.
                    files = {name: f"[external]({target}#section)", target: "exists"}
                    self.rejected_snapshot("S08", files, f"ValidatorError: path outside tree: {target}")

    def test_boundary_oracle_cli_revisions(self) -> None:
        import contextlib
        import io

        baseline = {"schema": V.BASELINE_SCHEMA, "modes": {"S08": "BLOCKING"}}
        repo = self.repository({**BASE_FILES, V.BASELINE_PATH: json.dumps(baseline)}, {"README.md": "[d](docs)"})
        args = ["--repo", str(repo.path), "--head-ref", repo.head, "--base-ref", repo.base, "--baseline-ref", repo.base]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(V.main(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["context"], {"head": repo.head, "base": repo.base})
        checks = {row["id"]: row for row in result["checks"]}
        self.assertEqual((checks["S08"]["mode"], checks["S08"]["status"]), ("BLOCKING", "PASS"))
        for index in range(1, 8):
            self.assertEqual(checks[f"D{index:02}"]["status"], "PASS")
        for flag in ("--head-ref", "--base-ref", "--baseline-ref"):
            invalid = args.copy()
            invalid[invalid.index(flag) + 1] = ""
            with self.subTest(flag=flag), contextlib.redirect_stderr(io.StringIO()) as error:
                with contextlib.redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as caught:
                    V.main(invalid)
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("error: revision cannot be empty", error.getvalue())
                self.assertEqual(output.getvalue(), "")

    def test_recursive_listing_and_optional_parents(self) -> None:
        repo = self.repository({"docs/nested/page.md": "ok", "docs/nested/other": ""}, {})
        for tree in (V.DirectoryTree(repo.path), V.GitTree(repo.path, repo.head)):
            with self.subTest(source=type(tree).__name__):
                self.assertEqual(tree.files("docs", ".md"), ["docs/nested/page.md"])
                self.assertIsNone(tree.read("missing/parent/file"))
                self.assertIsNone(tree.read("missing/file"))
                self.assertEqual(tree.files("docs/nested", ".txt"), [])

    def test_missing_plan_and_fence_boundaries(self) -> None:
        files = plan_tree(2, 2, "OCOR-DEV-0001, OCOR-DEV-0002").entries
        del files[V.PLAN_MD]
        self.rejected_snapshot("S01", files, f"ValidatorError: {V.PLAN_MD} is absent")
        self.assertEqual(V.load_baseline(None), ({}, {}))
        for blocker in ({"id": "OTHER", "status": "RESOLVED"},
                        {"id": "GITHUB-BRANCH-PROTECTION-001", "status": "OPEN"}):
            state = json.dumps({"blockers": [blocker]})
            config = '{"compensating_protection":{"status":"EXTERNAL_CONTROL_PENDING"}}'
            self.assertEqual(keys(V.check_runner_config(MemoryTree({V.STATE: state, V.RUNNER_CONFIG: config}))), [])
        self.assertEqual(keys(V.check_claims_unchanged(self.repository({"doc": ""}, {}).difference())), [])
        repo = self.repository(BASE_FILES, {V.METHODOLOGY: None})
        self.assertEqual(keys(V.check_claims_unchanged(repo.difference())), [f"D02:{V.METHODOLOGY}:evidence_fence"])
        for field in ("E1", "E2"):
            with self.subTest(field=field):
                fence = {"E1": 0, "E2": 0, field: 1}
                tree = MemoryTree({V.METHODOLOGY: json.dumps({"evidence_fence": fence})})
                self.assertEqual(keys(V.check_fence_parity(tree)), [f"S09:{V.METHODOLOGY}:{field}"])

    def test_cli_writes_and_reloads_complete_baselines(self) -> None:
        import contextlib
        import io

        files = {
            **BASE_FILES, V.BACKLOG: '{"tasks":[],"graph_analysis":{"parallel_waves":0}}',
            V.PLAN_MD: "0-task backlog. machine DAG has 0 waves.", V.MATRIX: '{"rows":[]}',
            V.REGISTER: "", V.TRACE_CSV: "requirement_id\n", V.SERVICES_LOCK: '{"services":[]}',
            V.INFRASTRUCTURE_STATE: "{}", V.METHOD_COMPLIANCE: "{}", V.RUNNER_CONFIG: "{}",
            V.RUNTIME_PYPROJECT: "[project]\n", V.NCR_REGISTER: json.dumps({"claims": FENCE}),
            "README.md": "[unresolved](not-here)",
        }
        repo = self.repository(files, {})
        root = ["--root", str(repo.path)]
        git = ["--repo", str(repo.path), "--head-ref", repo.head]
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as caught:
            V.main([*root, "--base-ref", repo.base])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("error: --base-ref needs --head-ref", err.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as initial:
            self.assertEqual(V.main(root), 0)
        self.assertEqual(json.loads(initial.getvalue())["summary"]["advisory_new_findings"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "baseline.json"
            for args in (root, git):
                with self.subTest(source=args[0]), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(V.main([*args, "--write-baseline", str(dest), "--reference", "review"]), 0)
                    saved = json.loads(dest.read_bytes())
                    if args == git:
                        self.assertEqual(saved["analysed_commit"], repo.head)
                    else:
                        self.assertNotIn("analysed_commit", saved)
                    self.assertEqual(saved["accepted_findings"], {"S08:README.md:not-here": "review"})
                    with contextlib.redirect_stdout(io.StringIO()) as report:
                        self.assertEqual(V.main([*args, "--baseline", str(dest)]), 0)
                    result = json.loads(report.getvalue())
                    self.assertEqual((result["summary"]["not_executed"], result["summary"]["baselined_findings"]), (0, 1))
                    with contextlib.redirect_stdout(io.StringIO()) as failed:
                        self.assertEqual(V.main([*args, "--write-baseline", tmp]), 2)
                    self.assertEqual(json.loads(failed.getvalue())["status"], "NOT_EXECUTED")
                    dest.unlink()

    def test_review_cli_ambiguous_or_indirect_sources(self) -> None:
        import contextlib
        import io

        repo = self.repository(BASE_FILES, {})
        direct = repo.path / "data"
        direct.write_text(json.dumps({"schema": V.BASELINE_SCHEMA}), encoding="utf-8")
        link = repo.path / "link"
        link.symlink_to(direct)
        args = ["--repo", str(repo.path), "--head-ref", repo.head]
        for extra in (["--root", str(repo.path)], ["--baseline", str(direct), "--baseline-ref", repo.head]):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    V.main(args + extra)
                self.assertEqual(caught.exception.code, 2)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(V.main(args + ["--baseline", str(link)]), 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "NOT_EXECUTED")


    def cli_diff(self, changes: dict[str, str | None], expected_exit: int) -> dict[str, Any]:
        import contextlib
        import io

        files = {
            **BASE_FILES, V.BACKLOG: '{"tasks":[],"graph_analysis":{"parallel_waves":0}}',
            V.PLAN_MD: "0-task backlog. machine DAG has 0 waves.", V.MATRIX: '{"rows":[]}',
            V.REGISTER: "", V.TRACE_CSV: "requirement_id\n", V.SERVICES_LOCK: '{"services":[]}',
            V.INFRASTRUCTURE_STATE: "{}", V.METHOD_COMPLIANCE: "{}", V.RUNNER_CONFIG: "{}",
            V.RUNTIME_PYPROJECT: "[project]\n", V.NCR_REGISTER: json.dumps({"claims": FENCE}),
            "reports/assurance/T/record.json": '{"status":"SEALED"}',
            "reports/assurance/T/record.log": "raw\n",
            "reports/assurance/T/draft.json": '{"status":"CANDIDATE"}',
            V.BASELINE_PATH: json.dumps({"schema": V.BASELINE_SCHEMA, "modes": {
                "D01": "BLOCKING", "D02": "BLOCKING", "D03": "BLOCKING", "S08": "ADVISORY",
            }}),
        }
        repo = self.repository(files, changes)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rc = V.main(["--repo", str(repo.path), "--base-ref", repo.base, "--head-ref", repo.head,
                         "--baseline-ref", repo.base])
        result: dict[str, Any] = json.loads(output.getvalue())
        self.assertEqual(result["context"], {"base": repo.base, "head": repo.head})
        self.assertEqual((rc, result["status"]), (expected_exit, "FAIL" if expected_exit else "PASS"))
        return {row["id"]: row for row in result["checks"] if row["status"] != "PASS"}

    def test_cli_exit_tracks_blocking_findings_and_unavailable_checks(self) -> None:
        self.assertEqual(self.cli_diff({"README.md": "note\n"}, 0), {})
        for path, content, code, mode, rc in (
            ("README.md", "[missing](absent)", "S08", "ADVISORY", 0),
            ("inputs/normative/a.md", "edited\n", "D01", "BLOCKING", 1),
        ):
            with self.subTest(check=code):
                failed = self.cli_diff({path: content}, rc)
                self.assertEqual(set(failed), {code})
                row = failed[code]
                self.assertEqual((row["mode"], row["status"]), (mode, "FAIL"))
                self.assertEqual([f["key"] for f in row["findings"]],
                                 ["S08:README.md:absent" if code == "S08" else "D01:inputs/normative/a.md"])
        with self.subTest(check="D02"):
            unavailable = self.cli_diff({V.STATE: '{"claims":[]}'}, 1)
            self.assertEqual(set(unavailable), {"S09", "D02"})
            self.assertEqual(unavailable["D02"]["mode"], "BLOCKING")
            for row in unavailable.values():
                self.assertEqual((row["status"], row["not_executed"], row["findings"]),
                                 ("NOT_EXECUTED", "ValidatorError: expected an object", []))

    def test_cli_d03_protects_assurance_records_and_logs(self) -> None:
        prefix = "reports/assurance/T/"
        self.assertEqual(self.cli_diff({prefix + "draft.json": '{"status":"CANDIDATE","revision":2}'}, 0), {})
        content: str | None
        for name, content in (("record.json", '{"status":"CANDIDATE"}'), ("record.log", "altered\n"),
                              ("draft.json", None)):
            with self.subTest(name=name):
                failed = self.cli_diff({prefix + name: content}, 1)
                self.assertEqual(set(failed), {"D03"})
                row = failed["D03"]
                self.assertEqual((row["mode"], row["status"]), ("BLOCKING", "FAIL"))
                self.assertEqual([f["key"] for f in row["findings"]], ["D03:" + prefix + name])

    def test_git_listing_rejects_duplicate_and_unrequested_paths(self) -> None:
        from unittest.mock import patch

        tree = self.repository({"dir/a": "text"}, {}).difference().head
        for recursive, spec in ((False, "dir/a"), (True, "dir")):
            row = "100644 blob " + "1" * 40 + "\tdir/a\0"
            for listing in (row + row, row.replace("dir/a", "directory/a")):
                with self.subTest(spec=spec, listing=listing), patch.object(V, "_git", return_value=listing):
                    with self.assertRaisesRegex(V.ValidatorError, "^invalid Git tree listing$"):
                        tree._listing(spec, recursive=recursive)

    def test_methodology_rejects_verified_even_when_zero(self) -> None:
        extra = {V.METHODOLOGY: '{"evidence_fence":{"E1":0,"E2":0,"Verified":0}}'}
        with self.assertRaisesRegex(V.ValidatorError, "^missing or unknown fields in evidence_fence$"):
            V.check_fence_parity(MemoryTree(extra))
        for base, head in ((BASE_FILES, extra), ({**BASE_FILES, **extra}, BASE_FILES)):
            self.unavailable("D02", self.repository(base, {V.METHODOLOGY: head[V.METHODOLOGY]}).difference())

    def test_open_entry_with_merged_unit_is_not_in_remediation(self) -> None:
        for status, expected in (("OPEN", []), ("IN_REMEDIATION", ["S10:in-remediation-with-merged-unit"])):
            entry = {"id": "NCR-C1-002", "status": status, "remediation_unit": "OCOR-DEV-REM-0047"}
            tree = MemoryTree({
                V.STATE: '{"remediation_status":{"REM_0047":{"status":"RESOLVED_VERIFIED_SEALED_MERGED"}}}',
                V.NCR_REGISTER: json.dumps({"entries": [entry]}),
            })
            with self.subTest(status=status):
                self.assertEqual(keys(V.check_register_status(tree)), expected)


class BlockingPolicyCLI(unittest.TestCase):
    """Literal policy oracle. Each comparison goes through the public CLI on real Git objects."""

    state = "reports/development/EXECUTION_STATE.json"
    register = "reports/development/NORMATIVE_CONFORMANCE_REGISTER.json"
    terminal = "reports/development/TERMINAL_BLOCKED_REPORT.json"
    baseline = "reports/development/ALIGNMENT_BASELINE.json"
    immutable = "inputs/normative/SHA256SUMS"
    record = "reports/evidence/G1/record.json"
    fence = {"E1": 0, "E2": 0, "Verified": 0, "PoC_GO": "NO-GO",
             "Production_readiness": "NO-GO", "runtime_conformance": "NOT_ESTABLISHED"}

    @staticmethod
    def policy(accepted: str = "", mode: str = "BLOCKING") -> str:
        return json.dumps({"schema": "ocor-alignment-baseline/1", "modes": {"D01": mode},
                           "accepted_findings": {accepted: "review"} if accepted else {}})

    def fixture(self) -> dict[str, str]:
        claims = json.dumps({"claims": self.fence})
        return {
            self.state: claims, self.register: claims, self.terminal: claims,
            self.immutable: "original", self.baseline: self.policy(),
            "docs/development_methodology/methodology.json": '{"evidence_fence":{"E1":0,"E2":0}}',
            "docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json": '{"tasks":[],"graph_analysis":{"parallel_waves":0}}',
            "docs/development_plan/OCOR_AI_FIRST_DEVELOPMENT_PLAN.md": "0-task backlog. machine DAG has 0 waves.",
            "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json": '{"rows":[]}',
            "ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md": "",
            "docs/development_plan/OCOR_TRACEABILITY_PLAN.csv": "requirement_id\n",
            "infra/services.lock.json": '{"services":[]}',
            "reports/development/INFRASTRUCTURE_STATE.json": "{}",
            "reports/development/METHOD_COMPLIANCE.json": "{}",
            "docs/development_plan/OCOR_DELIVERY_RUNNER_CONFIG.json": "{}",
            "ocor-runtime/pyproject.toml": "[project]\n",
        }

    def compare(self, repo: Repository, blocked: str = "", *, accepted: str = "",
                advisory: tuple[str, ...] = (), tip: str = "", policy_file: Path | None = None,
                unavailable: tuple[str, ...] = ()) -> None:
        import contextlib
        import io

        policy = ["--baseline", str(policy_file)] if policy_file else ["--baseline-ref", tip or repo.base]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rc = V.main(["--repo", str(repo.path), "--base-ref", tip or repo.base, "--head-ref", repo.head, *policy])
        result = json.loads(output.getvalue())
        self.assertEqual((rc, result["status"]), (1, "FAIL") if blocked else (0, "PASS"))
        self.assertEqual(result["context"], {"base": repo.base, "head": repo.head})
        checks = result["checks"]
        self.assertCountEqual([row["id"] for row in checks if row["mode"] == "BLOCKING"], ["D01", "D02", "D03"])
        self.assertCountEqual([row["id"] for row in checks if row["status"] == "NOT_EXECUTED"], unavailable)
        expected = [(key, "ADVISORY", "FAIL", False, "") for key in advisory]
        if blocked:
            expected.append((blocked, "BLOCKING", "FAIL", False, ""))
        if accepted:
            expected.append((accepted, "BLOCKING", "BASELINED", True, "review"))
        self.assertCountEqual(
            [(f["key"], row["mode"], row["status"], f["baselined"], f["reference"])
             for row in checks for f in row["findings"]], expected,
        )
        self.assertEqual(result["summary"], {
            "checks": 17, "blocking_new_findings": int(bool(blocked)), "baselined_findings": int(bool(accepted)),
            "advisory_new_findings": len(advisory), "not_executed": len(unavailable),
        })

    def test_claim_transitions(self) -> None:
        outside = {"E1": 1, "E2": 2, "Verified": 5, "PoC_GO": "GO",
                   "Production_readiness": "GO", "runtime_conformance": "ESTABLISHED"}
        normal = json.dumps({"claims": self.fence})
        optional = json.dumps({"claims": {k: v for k, v in self.fence.items() if k != "Verified"}})
        for path in (self.state, self.register, self.terminal):
            # Removing a whole state or register also removes required advisory snapshot inputs.
            missing = {self.state: ("S03", "S04", "S10"), self.register: ("S10",)}.get(path, ())
            for name, value in outside.items():
                key = f"{path}:{name}"
                changed = json.dumps({"claims": {**self.fence, name: value}})
                transitions = [("add", None, normal), ("remove", normal, None), ("replace", normal, json.dumps({"claims": self.fence}, indent=2))]
                if name == "Verified":
                    transitions.extend([("add-key", optional, normal), ("remove-key", normal, optional)])
                for operation, before, after in transitions:
                    for forbidden in (False, True):
                        with self.subTest(path=path, claim=name, operation=operation, forbidden=forbidden):
                            removing = operation.startswith("remove")
                            base = self.fixture()
                            if before is None:
                                del base[path]
                            else:
                                base[path] = changed if forbidden and removing else before
                            head = changed if forbidden and not removing else after
                            repo = Repository(base, {path: head})
                            try:
                                self.compare(repo, "D02:" + key if forbidden else "",
                                             advisory=("S09:" + key,) if head == changed else (),
                                             unavailable=missing if head is None else ())
                            finally:
                                repo.close()

    def test_base_authority_and_exact_admission(self) -> None:
        key = "D01:" + self.immutable
        strict, admitted = self.policy(), self.policy(key)
        for base, head, edit, blocked, accepted in (
            (strict, admitted, True, key, ""),
            (strict, self.policy(mode="ADVISORY"), True, key, ""),
            (admitted, strict, True, "", key),
            (strict, admitted, False, "", ""),
            (self.policy(key[:-1]), strict, True, key, ""),
        ):
            with self.subTest(base=base, head=head, edit=edit):
                changes: dict[str, str | None]
                changes = {self.baseline: head, **({self.immutable: "edited"} if edit else {"note": "ok"})}
                repo = Repository({**self.fixture(), self.baseline: base}, changes)
                self.addCleanup(repo.close)
                self.compare(repo, blocked, accepted=accepted, advisory=("D07:" + self.baseline,))

    def test_seal_and_default_mode(self) -> None:
        for status in ("CANDIDATE", "SEALED", "SEALED_VERIFIED"):
            with self.subTest(status=status):
                base = {**self.fixture(), self.record: json.dumps({"status": status})}
                repo = Repository(base, {self.record: '{"status":"changed"}'})
                self.addCleanup(repo.close)
                self.compare(repo, "" if status == "CANDIDATE" else "D03:" + self.record)

    def test_generated_modes_with_base(self) -> None:
        import contextlib
        import io

        repo = Repository(self.fixture(), {"note": "permitted"})
        self.addCleanup(repo.close)
        policy = repo.path / "generated.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = V.main(["--repo", str(repo.path), "--base-ref", repo.base, "--head-ref", repo.head,
                         "--write-baseline", str(policy)])
        self.assertEqual(rc, 0)
        saved = json.loads(policy.read_bytes())
        self.assertEqual(saved["analysed_commit"], repo.head)
        self.assertEqual(saved["accepted_findings"], {})
        self.assertEqual({k for k, v in saved["modes"].items() if v == "BLOCKING"}, {"D01", "D02", "D03"})
        self.compare(repo, policy_file=policy)
        repo.commit({self.immutable: "forbidden"})
        repo.head = repo.git("rev-parse", "HEAD")
        self.compare(repo, "D01:" + self.immutable, policy_file=policy)

    def test_divergent_base_tip(self) -> None:
        for edit in (False, True):
            with self.subTest(edit=edit):
                repo = Repository(self.fixture(), {self.immutable: "edited"} if edit else {"note": "ok"})
                self.addCleanup(repo.close)
                repo.git("checkout", "-q", "-b", "base-tip", repo.base)
                repo.commit({"inputs/base-only": "unrelated"})
                self.compare(repo, "D01:" + self.immutable if edit else "", tip=repo.git("rev-parse", "HEAD"))


if __name__ == "__main__":
    unittest.main()
