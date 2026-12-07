#!/usr/bin/env python3
"""RED/GREEN tests for the state-only CI route of CI-STATO-RAPIDA.

The classifier decides whether a pull request may skip the real-stack
regression parts. These tests do not start that stack.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from collections.abc import Callable
from typing import Any
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
CLASSIFIER = ROOT / "scripts" / "classify_pull_request_ci_route.py"
RUNNER = ROOT / "scripts" / "run_state_only_ci_path.py"
FORMAT = ROOT / "scripts" / "validate_decision_request_format.py"
DECISION_DIR = "reports/development/decision_requests"
WORKFLOWS = (
    ROOT / ".github/workflows/ocor-rccad.yml",
    ROOT / ".github/workflows/ocor-delivery-activation.yml",
    ROOT / ".github/workflows/ocor-validation-closure.yml",
)
STATE_FILES = (
    "reports/development/EXECUTION_STATE.json",
    "reports/development/MODEL_HANDOFF.json",
    "reports/development/ITERATION_LOG.md",
    "reports/development/TERMINAL_BLOCKED_REPORT.json",
)
IMPORT_EXIT_SCRIPTS = (
    "reports/tests/test_schema_conformance.py",
    "reports/tests/test_v12_approval_readiness.py",
    "reports/tests/test_v12_candidate.py",
    "reports/tests/test_v12_release_gate.py",
    "reports/tests/test_v12_semantics.py",
)
KNOWN_SCHEMA_TOTAL = "TOTAL 98 PASS 97 FAIL 1"
KNOWN_SCHEMA_FAIL = (
    "FAIL urn:ocor:schema:action-type-contract:1.0 — negativo semantico: "
    "CANONICAL_COMMIT R1 senza Human Gate [ACCEPT]"
)


def _schema_stdout(
    *,
    pass_count: int = 97,
    fails: list[str] | None = None,
    total: str = KNOWN_SCHEMA_TOTAL,
) -> str:
    fail_lines = [KNOWN_SCHEMA_FAIL] if fails is None else fails
    lines = [f"PASS case-{index:02d}" for index in range(pass_count)]
    lines.extend(fail_lines)
    lines.append(total)
    return "\n".join(lines) + "\n"


def _canonical_schema_stdout(module: Any) -> str:
    """Return the one schema report the runner accepts."""
    lines = [
        *module.EXPECTED_SCHEMA_PASS_LINES,
        module.KNOWN_SCHEMA_FAIL,
        module.KNOWN_SCHEMA_TOTAL,
        module.KNOWN_SCHEMA_RESULTS,
    ]
    return "\n".join(lines) + "\n"


def _load(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"missing module {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "OCOR Test",
            "GIT_AUTHOR_EMAIL": "ocor-test@example.com",
            "GIT_COMMITTER_NAME": "OCOR Test",
            "GIT_COMMITTER_EMAIL": "ocor-test@example.com",
        }
    )
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=check,
        capture_output=True,
        text=True,
        env=env,
    )


def _init_repo(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "ocor-test@example.com")
    _git(repo, "config", "user.name", "OCOR Test")
    for relative in STATE_FILES:
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(relative + "\n", encoding="utf-8")
    decision = repo / "reports/development/decision_requests"
    decision.mkdir(parents=True)
    (decision / "KEEP.md").write_text("# Keep\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _commit_all(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _classify(repo: Path, base: str, head: str) -> dict[str, Any]:
    proc = subprocess.run(
        [
            "python3",
            str(CLASSIFIER),
            "--root",
            str(repo),
            "--base",
            base,
            "--head",
            head,
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def _diff_names(repo: Path, *revs: str) -> list[str]:
    proc = _git(
        repo,
        "diff",
        "--name-only",
        "--no-ext-diff",
        "--no-textconv",
        "-M",
        *revs,
    )
    return [line for line in proc.stdout.splitlines() if line]


def _format_run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", str(FORMAT), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def _format_payload(*args: str) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
    proc = _format_run(*args)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    return proc, payload


_VALID_DIRECT = (
    "# Decision\n\n"
    "## Opzioni\n\n"
    "1. **Titolo.** testo\n\n"
    "## Raccomandazione\n\n"
    "Nessuna.\n"
)
_VALID_LETTERS = (
    "# Decision\n\n"
    "### Opzioni del quesito A\n\n"
    "A1. **Prima.** testo\n\n"
    "A2. **Seconda.** testo\n\n"
    "### Opzioni del quesito B\n\n"
    "B1. **Terza.** testo\n\n"
    "## Raccomandazione\n\n"
    "Nessuna.\n"
)


def _run_blocks(text: str) -> list[str]:
    lines = text.splitlines()
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped == "run: |" or stripped.startswith("run: >"):
            block = [lines[index]]
            index += 1
            while index < len(lines) and (
                lines[index].startswith("          ") or lines[index].strip() == ""
            ):
                if lines[index].startswith("      - "):
                    break
                block.append(lines[index])
                index += 1
            blocks.append("\n".join(block).rstrip() + "\n")
            continue
        if stripped.startswith("run:") and not stripped.endswith("|"):
            blocks.append(lines[index].rstrip() + "\n")
        index += 1
    return blocks


class ClassifierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.module = _load(CLASSIFIER, "classify_pull_request_ci_route")

    def _entry(self, status: str, path: str, **kwargs: Any) -> Any:
        return self.module.DiffEntry(status=status, path=path, **kwargs)

    def test_state_files_and_one_decision_request_are_state_only(self) -> None:
        module = self.module
        for path in STATE_FILES:
            for status in ("A", "M"):
                route, reason = module.classify_entries([self._entry(status, path)])
                self.assertEqual(route, "state_only", path)
                self.assertEqual(reason, "state_files")
        route, reason = module.classify_entries(
            [self._entry("M", path) for path in STATE_FILES]
        )
        self.assertEqual((route, reason), ("state_only", "state_files"))
        decision = "reports/development/decision_requests/REM-EXAMPLE.md"
        for status in ("A", "M"):
            route, reason = module.classify_entries([self._entry(status, decision)])
            self.assertEqual((route, reason), ("state_only", "single_decision_request"))

    def test_order_does_not_change_the_route(self) -> None:
        entries = [self._entry("M", path) for path in reversed(STATE_FILES)]
        self.assertEqual(
            self.module.classify_entries(entries),
            self.module.classify_entries(list(reversed(entries))),
        )

    def test_no_permutation_of_the_entries_changes_the_route(self) -> None:
        """SELF-CHECK-ORACOLO: the route is a property of the set of entries, not of their order."""
        decision = "reports/development/decision_requests/REM-EXAMPLE.md"
        state = [self._entry("M", path) for path in STATE_FILES]
        groups: dict[str, tuple[str, list[Any]]] = {
            "the four state files": ("state_only", state),
            "three state files, one added": ("state_only", [*state[:3], self._entry("A", STATE_FILES[3])]),
            "one decision request": ("state_only", [self._entry("A", decision)]),
            "state files and a file outside the list": ("full", [*state[:3], self._entry("M", "README.md")]),
            "state files and a decision request": ("full", [*state[:2], self._entry("M", decision)]),
            "two decision requests": ("full", [self._entry("A", decision), self._entry("A", decision.replace("EXAMPLE", "OTHER"))]),
            "a deletion among state files": ("full", [*state[:3], self._entry("D", STATE_FILES[3])]),
            "a rename among state files": ("full", [*state[:2], self._entry("R100", STATE_FILES[2], old_path=STATE_FILES[3])]),
            "a link and a binary file": ("full", [state[0], self._entry("M", STATE_FILES[1], old_mode="120000", new_mode="120000"), self._entry("M", STATE_FILES[2], binary=True)]),
            "a mode change and a path that escapes": ("full", [state[0], self._entry("M", STATE_FILES[1], old_mode="100644", new_mode="100755"), self._entry("M", "reports/development/../x.md")]),
        }
        cases = 0
        for label, (wanted, entries) in groups.items():
            routes = set()
            for order in itertools.permutations(entries):
                cases += 1
                routes.add(self.module.classify_entries(list(order))[0])
            self.assertEqual({wanted}, routes, label)
        self.assertEqual(24 + 24 + 1 + 24 + 6 + 2 + 24 + 6 + 6 + 6, cases)

    def test_adding_a_disallowed_entry_stays_full(self) -> None:
        base = [self._entry("M", STATE_FILES[0])]
        extra = self._entry("M", "README.md")
        self.assertEqual(self.module.classify_entries(base)[0], "state_only")
        self.assertEqual(self.module.classify_entries([*base, extra])[0], "full")
        self.assertEqual(self.module.classify_entries([extra])[0], "full")

    def test_outside_list_unicode_and_escapes_are_full(self) -> None:
        cases = {
            "README.md": "outside_closed_list",
            "reports/development/EXECUTION_STATE.json.bak": "outside_closed_list",
            "reports/development/EXECUTI\u039fN_STATE.json": "outside_closed_list",
            "reports/development/EXECUTION_STATE.jso\uff4e": "outside_closed_list",
            "reports/development/../development/EXECUTION_STATE.json": "path_escape",
            "/reports/development/EXECUTION_STATE.json": "absolute_path",
            "reports/development/decision_requests/nested/ONE.md": "decision_request_not_direct",
            "reports/development/decision_requests/ONE.txt": "decision_request_not_markdown",
            "reports/development/decision_requests/ONE.MD": "decision_request_not_markdown",
            "scripts/classify_pull_request_ci_route.py": "outside_closed_list",
            "scripts/run_state_only_ci_path.py": "outside_closed_list",
            "reports/tests/test_classify_pull_request_ci_route.py": "outside_closed_list",
            "reports/tests/conftest.py": "outside_closed_list",
            ".github/workflows/ocor-rccad.yml": "outside_closed_list",
        }
        for path, reason in cases.items():
            route, actual = self.module.classify_entries([self._entry("M", path)])
            self.assertEqual(route, "full", path)
            self.assertEqual(actual, reason, path)

    def test_status_mode_symlink_binary_and_mixtures_are_full(self) -> None:
        state = STATE_FILES[0]
        decision = "reports/development/decision_requests/ONE.md"
        cases = [
            (self._entry("D", state), "deletion"),
            (self._entry("R100", state, old_path="other.json"), "rename"),
            (self._entry("C100", state, old_path="other.json"), "copy"),
            (self._entry("T", state), "type_change"),
            (self._entry("U", state), "unmerged"),
            (
                self._entry("M", state, old_mode="100644", new_mode="100755"),
                "mode_change",
            ),
            (
                self._entry("M", state, old_mode="100644", new_mode="120000"),
                "symlink",
            ),
            (
                self._entry("A", state, old_mode="000000", new_mode="120000"),
                "symlink",
            ),
            (self._entry("M", state, binary=True), "binary"),
            (
                self._entry("A", state, old_mode="000000", new_mode="160000"),
                "submodule",
            ),
        ]
        for entry, reason in cases:
            route, actual = self.module.classify_entries([entry])
            self.assertEqual(route, "full", reason)
            self.assertEqual(actual, reason)
        mixed = [
            self._entry("M", state),
            self._entry("A", decision),
        ]
        self.assertEqual(
            self.module.classify_entries(mixed),
            ("full", "mixed_state_and_decision_request"),
        )
        two = [
            self._entry("A", decision),
            self._entry("A", "reports/development/decision_requests/TWO.md"),
        ]
        self.assertEqual(
            self.module.classify_entries(two),
            ("full", "multiple_decision_requests"),
        )
        self.assertEqual(
            self.module.classify_entries([]),
            ("full", "empty_diff"),
        )

    def test_pair_combinations_of_full_reasons_stay_full(self) -> None:
        state = STATE_FILES[0]
        offenders = [
            self._entry("D", state),
            self._entry("M", "README.md"),
            self._entry("M", state, binary=True),
            self._entry("M", state, old_mode="100644", new_mode="100755"),
        ]
        for left in offenders:
            for right in offenders:
                route, _reason = self.module.classify_entries([left, right])
                self.assertEqual(route, "full")


class GitClassifierTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.base = _init_repo(self.repo)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_git_positive_state_and_decision_request(self) -> None:
        path = self.repo / STATE_FILES[0]
        path.write_text("changed\n", encoding="utf-8")
        head = _commit_all(self.repo, "state")
        result = _classify(self.repo, self.base, head)
        self.assertEqual(result["route"], "state_only")
        decision = self.repo / "reports/development/decision_requests/NEW.md"
        # Reset to a decision-only commit from the base tree.
        _git(self.repo, "checkout", "-q", "-B", "decision", self.base)
        decision.write_text("# New\n", encoding="utf-8")
        head = _commit_all(self.repo, "decision")
        result = _classify(self.repo, self.base, head)
        self.assertEqual(result["route"], "state_only")

    def test_git_negative_class(self) -> None:
        repo = self.repo
        base = self.base

        def at(message: str, mutate) -> dict[str, Any]:  # type: ignore[no-untyped-def]
            _git(repo, "checkout", "-q", "-B", "case", base)
            mutate()
            head = _commit_all(repo, message)
            return _classify(repo, base, head)

        empty = _classify(repo, base, base)
        self.assertEqual(empty["route"], "full")
        self.assertEqual(empty["reason"], "empty_diff")

        missing = _classify(repo, "0" * 40, base)
        self.assertEqual(missing["route"], "full")
        self.assertEqual(missing["reason"], "git_error")

        renamed = at(
            "rename",
            lambda: _git(
                repo,
                "mv",
                STATE_FILES[0],
                "reports/development/EXECUTION_STATE_moved.json",
            ),
        )
        self.assertEqual(renamed["route"], "full")

        deleted = at(
            "delete",
            lambda: (repo / STATE_FILES[0]).unlink(),
        )
        self.assertEqual(deleted["route"], "full")
        self.assertEqual(deleted["reason"], "deletion")

        def mode() -> None:
            path = repo / "reports/development/ITERATION_LOG.md"
            path.chmod(0o755)
            _git(repo, "update-index", "--chmod=+x", "reports/development/ITERATION_LOG.md")

        self.assertEqual(at("mode", mode)["reason"], "mode_change")

        def symlink() -> None:
            target = repo / "reports/development/MODEL_HANDOFF.json"
            target.unlink()
            target.symlink_to("EXECUTION_STATE.json")

        self.assertEqual(at("symlink", symlink)["reason"], "symlink")

        def binary() -> None:
            (repo / STATE_FILES[0]).write_bytes(b"\0\1\2")

        self.assertEqual(at("binary", binary)["reason"], "binary")

        outside = at(
            "outside",
            lambda: (repo / "README.md").write_text("x\n", encoding="utf-8"),
        )
        self.assertEqual(outside["reason"], "outside_closed_list")

    def test_missing_arguments_are_full_and_github_output_is_one_field(self) -> None:
        proc = subprocess.run(
            ["python3", str(CLASSIFIER), "--base", "", "--head", ""],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["route"], "full")
        self.assertEqual(payload["reason"], "missing_base_or_head")
        output = self.repo / "github.out"
        proc = subprocess.run(
            [
                "python3",
                str(CLASSIFIER),
                "--base",
                "",
                "--head",
                "",
                "--github-output",
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(output.read_text(encoding="utf-8"), "route=full\n")
        self.assertNotIn("route=", proc.stdout)


class RepairCycle2Tests(unittest.TestCase):
    """VF-001 of OCOR-DEV-REM-0066-2ab8577d5b0a-1.

    The violated property is the pull-request diff: GitHub compares the
    unique merge-base of the pinned base and head commits with the pinned
    head. A two-dot diff of the branch tips is a different class member.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.base = _init_repo(self.repo)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_three_dot_keeps_a_change_the_base_also_adopted(self) -> None:
        repo = self.repo
        _git(repo, "checkout", "-q", "-B", "headside", self.base)
        (repo / "README.md").write_text("shared\n", encoding="utf-8")
        (repo / "reports/development/ITERATION_LOG.md").write_text("v1\n", encoding="utf-8")
        head = _commit_all(repo, "head adds readme and state")
        _git(repo, "checkout", "-q", "-B", "baseside", self.base)
        (repo / "README.md").write_text("shared\n", encoding="utf-8")
        base_tip = _commit_all(repo, "base adopts the same readme")
        two = _diff_names(repo, base_tip, head)
        three = _diff_names(repo, f"{base_tip}...{head}")
        self.assertEqual(two, ["reports/development/ITERATION_LOG.md"])
        self.assertCountEqual(
            three,
            ["README.md", "reports/development/ITERATION_LOG.md"],
        )
        result = _classify(repo, base_tip, head)
        self.assertEqual(result["route"], "full")
        self.assertEqual(result["reason"], "outside_closed_list")
        self.assertEqual(result["merge_base"], self.base)

    def test_three_dot_ignores_a_change_that_exists_only_on_the_base(self) -> None:
        repo = self.repo
        _git(repo, "checkout", "-q", "-B", "headside", self.base)
        (repo / "reports/development/ITERATION_LOG.md").write_text("v1\n", encoding="utf-8")
        head = _commit_all(repo, "head state")
        _git(repo, "checkout", "-q", "-B", "baseside", self.base)
        (repo / "README.md").write_text("advanced\n", encoding="utf-8")
        base_tip = _commit_all(repo, "base readme")
        two = _diff_names(repo, base_tip, head)
        three = _diff_names(repo, f"{base_tip}...{head}")
        self.assertCountEqual(
            two,
            ["README.md", "reports/development/ITERATION_LOG.md"],
        )
        self.assertEqual(three, ["reports/development/ITERATION_LOG.md"])
        by_sha = _classify(repo, base_tip, head)
        by_name = _classify(repo, "baseside", "headside")
        self.assertEqual(by_sha["route"], "state_only")
        self.assertEqual(by_sha["reason"], "state_files")
        self.assertEqual(by_sha["merge_base"], self.base)
        self.assertEqual(by_name["route"], by_sha["route"])
        self.assertEqual(by_name["reason"], by_sha["reason"])
        self.assertEqual(by_name["merge_base"], by_sha["merge_base"])
        self.assertEqual(by_name["base_sha"], base_tip)
        self.assertEqual(by_name["head_sha"], head)

    def test_unrelated_histories_stay_full(self) -> None:
        repo = self.repo
        _git(repo, "checkout", "--orphan", "unrelated")
        (repo / "reports/development/ITERATION_LOG.md").write_text("v1\n", encoding="utf-8")
        _git(repo, "add", "-A")
        head = _commit_all(repo, "orphan state")
        merged = _git(repo, "merge-base", "--all", self.base, head, check=False)
        self.assertNotEqual(merged.returncode, 0)
        self.assertEqual(
            _diff_names(repo, self.base, head),
            ["reports/development/ITERATION_LOG.md"],
        )
        result = _classify(repo, self.base, head)
        self.assertEqual(result["route"], "full")
        self.assertEqual(result["reason"], "git_error")
        self.assertEqual(result["merge_base"], "")

    def test_multiple_merge_bases_stay_full(self) -> None:
        repo = self.repo
        base_branch = _git(repo, "branch", "--show-current").stdout.strip()
        _git(repo, "checkout", "-q", "-b", "left")
        (repo / "README.md").write_text("L\n", encoding="utf-8")
        left = _commit_all(repo, "L")
        _git(repo, "checkout", "-q", base_branch)
        (repo / "reports/development/ITERATION_LOG.md").write_text("R\n", encoding="utf-8")
        _commit_all(repo, "R")
        _git(repo, "checkout", "-q", "left")
        _git(repo, "merge", "--no-ff", "-q", "-m", "M1", base_branch)
        first = _git(repo, "rev-parse", "HEAD").stdout.strip()
        _git(repo, "checkout", "-q", base_branch)
        _git(repo, "merge", "--no-ff", "-q", "-m", "M2", left)
        (repo / "reports/development/ITERATION_LOG.md").write_text("R2\n", encoding="utf-8")
        head = _commit_all(repo, "Y")
        bases = _git(repo, "merge-base", "--all", first, head).stdout.split()
        self.assertEqual(len(bases), 2)
        self.assertEqual(
            _diff_names(repo, first, head),
            ["reports/development/ITERATION_LOG.md"],
        )
        result = _classify(repo, first, head)
        self.assertEqual(result["route"], "full")
        self.assertEqual(result["reason"], "git_error")
        self.assertEqual(result["merge_base"], "")

    def test_missing_head_and_empty_diff_stay_full(self) -> None:
        missing = _classify(self.repo, self.base, "f" * 40)
        self.assertEqual(missing["route"], "full")
        self.assertEqual(missing["reason"], "git_error")
        self.assertEqual(missing["merge_base"], "")
        empty = _classify(self.repo, self.base, self.base)
        self.assertEqual(empty["route"], "full")
        self.assertEqual(empty["reason"], "empty_diff")
        self.assertEqual(empty["merge_base"], self.base)

    def test_payload_pins_the_linear_merge_base(self) -> None:
        path = self.repo / STATE_FILES[0]
        path.write_text("changed\n", encoding="utf-8")
        head = _commit_all(self.repo, "state")
        result = _classify(self.repo, self.base, head)
        self.assertEqual(result["route"], "state_only")
        self.assertEqual(result["reason"], "state_files")
        self.assertEqual(result["base_sha"], self.base)
        self.assertEqual(result["head_sha"], head)
        self.assertEqual(result["merge_base"], self.base)

    def test_classifier_workflow_and_test_paths_stay_full(self) -> None:
        cases = (
            "scripts/classify_pull_request_ci_route.py",
            "scripts/run_state_only_ci_path.py",
            "reports/tests/test_classify_pull_request_ci_route.py",
            ".github/workflows/ocor-rccad.yml",
        )
        for relative in cases:
            _git(self.repo, "checkout", "-q", "-B", "case", self.base)
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# changed\n", encoding="utf-8")
            head = _commit_all(self.repo, relative)
            result = _classify(self.repo, self.base, head)
            self.assertEqual(result["route"], "full", relative)
            self.assertEqual(result["reason"], "outside_closed_list", relative)


class DecisionRequestFormatTests(unittest.TestCase):
    """VF-002 of OCOR-DEV-REM-0066-2ab8577d5b0a-1.

    The violated property is DR-FORMATO-OPZIONI on the decision-request file
    the pull request adds or modifies. Classification stays path-only.
    """

    def test_gate_command_checks_the_diff_between_base_and_head(self) -> None:
        module = _load(RUNNER, "run_state_only_format_command")
        commands = module.gate_commands(
            "/opt/venv/bin/python",
            "origin/main",
            "governed/state-sync-example",
        )
        rendered = [" ".join(command) for command in commands]
        self.assertIn(
            "/opt/venv/bin/python scripts/validate_decision_request_format.py "
            "--base origin/main --head HEAD",
            rendered,
        )

    def test_valid_pull_request_file_passes_and_malformed_stays_classified(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            path = repo / DECISION_DIR / "NEW.md"
            path.write_text(_VALID_DIRECT, encoding="utf-8")
            head = _commit_all(repo, "decision")
            self.assertEqual(_classify(repo, base, head)["route"], "state_only")
            proc, payload = _format_payload("--root", str(repo), "--base", base, "--head", head)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertEqual(payload["reason"], "ok")
            self.assertEqual(payload["checked"], [f"{DECISION_DIR}/NEW.md"])

    def test_malformed_pull_request_file_fails_without_reclassification(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            path = repo / DECISION_DIR / "NEW.md"
            path.write_text("# Decision\n\nNessuna opzione.\n", encoding="utf-8")
            head = _commit_all(repo, "decision")
            self.assertEqual(_classify(repo, base, head)["route"], "state_only")
            self.assertEqual(_classify(repo, base, head)["reason"], "single_decision_request")
            proc, payload = _format_payload("--root", str(repo), "--base", base, "--head", "HEAD")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(payload["reason"], "no_options_heading")
            self.assertEqual(payload["path"], f"{DECISION_DIR}/NEW.md")

    def test_state_only_diff_does_not_scan_the_historical_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            historical = repo / DECISION_DIR / "KEEP.md"
            self.assertNotIn("## Opzioni", historical.read_text(encoding="utf-8"))
            (repo / STATE_FILES[0]).write_text("changed\n", encoding="utf-8")
            head = _commit_all(repo, "state")
            proc, payload = _format_payload("--root", str(repo), "--base", base, "--head", head)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertEqual(payload["checked"], [])

    def test_missing_path_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            missing = f"{DECISION_DIR}/MISSING-OPTIONS-EXAMPLE.md"
            proc, payload = _format_payload("--root", str(root), "--path", missing)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(payload["reason"], "missing_file")
            self.assertEqual(payload["path"], missing)

    def test_option_class_fails_closed_and_the_two_valid_forms_pass(self) -> None:
        samples = (
            ("no_options_heading", "# Decision\n\nNessuna opzione.\n"),
            (
                "plain_list",
                "# Decision\n\n## Opzioni\n\n1. Titolo senza grassetto\n",
            ),
            (
                "numbering_gap",
                "# Decision\n\n## Opzioni\n\n1. **Titolo.** testo\n3. **Altro.** testo\n",
            ),
            (
                "numbering_gap",
                "# Decision\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\nA3. **Terza.** testo\n",
            ),
            (
                "empty_options",
                "# Decision\n\n## Opzioni\n\n## Raccomandazione\n\nNessuna.\n",
            ),
            (
                "empty_options",
                "# Decision\n\n### Opzioni del quesito A\n\n"
                "### Opzioni del quesito B\n\nB1. **Titolo.** testo\n",
            ),
            (
                "wrong_letter",
                "# Decision\n\n### Opzioni del quesito A\n\nB1. **Titolo.** testo\n",
            ),
            (
                "option_outside_heading",
                "# Decision\n\n1. **Fuori.** testo\n\n## Opzioni\n\n1. **Titolo.** testo\n",
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "REQUEST.md"
            for reason, body in samples:
                with self.subTest(reason=reason, body=body):
                    target.write_text(body, encoding="utf-8")
                    proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(payload["reason"], reason)
            target.write_text(_VALID_DIRECT, encoding="utf-8")
            direct, direct_payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
            self.assertEqual(direct.returncode, 0, direct.stderr + direct.stdout)
            self.assertEqual(direct_payload["reason"], "ok")
            target.write_text(_VALID_LETTERS, encoding="utf-8")
            letters, letter_payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
            self.assertEqual(letters.returncode, 0, letters.stderr + letters.stdout)
            self.assertEqual(letter_payload["reason"], "ok")

    def test_non_utf8_body_fails_closed(self) -> None:
        """A body that is not UTF-8 is not_utf8 on both entry points."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "REQUEST.md"
            target.write_bytes(b"# Decision\n\xff\n")
            proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(payload["reason"], "not_utf8")
            self.assertEqual(payload["path"], "REQUEST.md")
            self.assertEqual(payload["checked"], [])

            repo = root / "repo"
            base = _init_repo(repo)
            decision = repo / DECISION_DIR / "NEW.md"
            decision.write_bytes(_VALID_DIRECT.encode("utf-8") + b"\xff")
            head = _commit_all(repo, "binary decision")
            diff, diff_payload = _format_payload(
                "--root", str(repo), "--base", base, "--head", head
            )
            self.assertNotEqual(diff.returncode, 0)
            self.assertEqual(diff_payload["reason"], "not_utf8")
            self.assertEqual(diff_payload["path"], f"{DECISION_DIR}/NEW.md")

    def test_git_protocol_error_fails_closed(self) -> None:
        """Missing objects and a truncated name-status stream are git_error."""
        missing = "0123456789abcdef0123456789abcdef01234567"
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            absent, absent_payload = _format_payload(
                "--root", str(repo), "--base", base, "--head", missing
            )
            self.assertNotEqual(absent.returncode, 0)
            self.assertEqual(absent_payload["reason"], "git_error")
            empty, empty_payload = _format_payload(
                "--root", str(repo), "--base", "", "--head", base
            )
            self.assertNotEqual(empty.returncode, 0)
            self.assertEqual(empty_payload["reason"], "git_error")

            bindir = repo / "fake-bin"
            bindir.mkdir()
            wrapper = bindir / "git"
            wrapper.write_text(
                "#!/usr/bin/env python3\n"
                "import os\n"
                "import sys\n"
                "argv = sys.argv[1:]\n"
                "if argv[:1] == ['-C']:\n"
                "    argv = argv[2:]\n"
                "command = argv[0] if argv else ''\n"
                "mode = os.environ.get('OCOR_FAKE_GIT', 'truncated')\n"
                "if command == 'rev-parse':\n"
                "    sys.stdout.buffer.write(b'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\\n')\n"
                "    raise SystemExit(0)\n"
                "if command == 'merge-base':\n"
                "    sys.stdout.buffer.write(b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\\n')\n"
                "    raise SystemExit(0)\n"
                "if command == 'diff':\n"
                "    if mode == 'nonzero':\n"
                "        sys.stderr.buffer.write(b'fatal: protocol\\n')\n"
                "        raise SystemExit(1)\n"
                "    sys.stdout.buffer.write(b'M')\n"
                "    raise SystemExit(0)\n"
                "sys.stderr.buffer.write(b'unexpected\\n')\n"
                "raise SystemExit(99)\n",
                encoding="utf-8",
            )
            wrapper.chmod(0o755)
            saved = os.environ.get("PATH", "")
            os.environ["PATH"] = f"{bindir}{os.pathsep}{saved}"
            try:
                os.environ["OCOR_FAKE_GIT"] = "truncated"
                truncated, truncated_payload = _format_payload(
                    "--root", str(repo), "--base", base, "--head", base
                )
                self.assertNotEqual(truncated.returncode, 0)
                self.assertEqual(truncated_payload["reason"], "git_error")
                os.environ["OCOR_FAKE_GIT"] = "nonzero"
                failed, failed_payload = _format_payload(
                    "--root", str(repo), "--base", base, "--head", base
                )
                self.assertNotEqual(failed.returncode, 0)
                self.assertEqual(failed_payload["reason"], "git_error")
            finally:
                os.environ["PATH"] = saved
                os.environ.pop("OCOR_FAKE_GIT", None)


def _gate_kind(command: list[str]) -> tuple[str, ...] | None:
    """What a gate command runs, without the interpreter and the arguments of one run.

    A script of ``scripts/`` is its path; the runtime evidence check also keeps
    its task and its manifest. None is a program outside the repository.
    """
    for token in command:
        if token.startswith("scripts/") and token.endswith(".py"):
            if token == "scripts/validate_runtime_evidence.py":
                return (token, command[command.index("--task") + 1], command[command.index("--manifest") + 1])
            return (token,)
    if command[1:3] == ["-m", "mypy"]:
        return ("mypy",)
    if Path(command[0]).name == "ruff":
        return ("ruff", *command[1:])
    if command[0] == "sha256sum":
        return tuple(command)
    if command[1:3] == ["-m", "pytest"] or command[-1].startswith("reports/tests/"):
        return ("tests", *command[1:])
    return None


class FastPathCommandTests(unittest.TestCase):
    def test_commands_use_the_folder_marker_and_not_a_hand_written_list(self) -> None:
        module = _load(RUNNER, "run_state_only_ci_path")
        commands = module.gate_commands(
            "/opt/venv/bin/python",
            "origin/main",
            "governed/state-sync-example",
        )
        rendered = [" ".join(command) for command in commands]
        joined = "\n".join(rendered)
        self.assertIn("/opt/venv/bin/python scripts/validate_evidence_input_drift.py", rendered)
        self.assertIn("/opt/venv/bin/python scripts/verify.py --json", rendered)
        self.assertIn("sha256sum -c inputs/normative/SHA256SUMS", rendered)
        self.assertIn("/opt/venv/bin/python scripts/validate_language_policy.py", rendered)
        self.assertIn("/opt/venv/bin/python -m mypy", rendered)
        self.assertIn(
            "/opt/venv/bin/python scripts/validate_ocor_development_plan.py --authorized-extension --base-ref origin/main",
            rendered,
        )
        self.assertIn(
            "/opt/venv/bin/python scripts/validate_rccad.py --base-ref origin/main",
            rendered,
        )
        self.assertIn("ruff check .", rendered)
        self.assertIn(
            "/opt/venv/bin/python scripts/validate_ocor_change_scope.py --base origin/main --head HEAD --branch governed/state-sync-example",
            rendered,
        )
        self.assertIn(
            "/opt/venv/bin/python scripts/validate_decision_request_format.py --base origin/main --head HEAD",
            rendered,
        )
        for task, manifest in (
            ("OCOR-DEV-0005", "reports/evidence/G0/MANIFEST.json"),
            ("OCOR-DEV-0049", "reports/evidence/G4/MANIFEST.json"),
            ("OCOR-DEV-0050", "reports/evidence/G5/MANIFEST.json"),
            ("OCOR-DEV-0072", "reports/evidence/G2/MANIFEST.json"),
            ("OCOR-DEV-0082", "reports/evidence/G2/MANIFEST.json"),
        ):
            self.assertIn(
                f"/opt/venv/bin/python scripts/validate_runtime_evidence.py --task {task} --non-skipped --manifest {manifest}",
                rendered,
            )
        self.assertIn("/opt/venv/bin/python scripts/validate_current_evidence_head.py --root .", rendered)
        self.assertEqual(len(rendered), len(set(rendered)))
        pytest_commands = [command for command in commands if "pytest" in command]
        self.assertEqual(len(pytest_commands), 1)
        self.assertEqual(
            pytest_commands[0],
            [
                "/opt/venv/bin/python",
                "-m",
                "pytest",
                "reports/tests",
                "-m",
                "not requires_live_stack",
                *[f"--ignore={path}" for path in IMPORT_EXIT_SCRIPTS],
                "-q",
            ],
        )
        self.assertEqual(
            commands[-len(IMPORT_EXIT_SCRIPTS) :],
            [["/opt/venv/bin/python", path] for path in IMPORT_EXIT_SCRIPTS],
        )
        self.assertNotIn("bootstrap_ci_environment.py", joined)
        self.assertNotIn("run_qualifying_campaign.py", joined)
        residual = joined
        for path in IMPORT_EXIT_SCRIPTS:
            self.assertEqual(residual.count(path), 2)
            residual = residual.replace(path, "")
        self.assertNotRegex(residual, r"reports/tests/test_[A-Za-z0-9_]+\.py")

    def test_every_recorded_state_sync_gate_of_the_repository_is_on_the_fast_path(self) -> None:
        """CI-STATO-RAPIDA point 3: the fast path runs the recorded local gates of a state sync."""
        module = _load(RUNNER, "run_state_only_ci_path_recorded")
        state = json.loads((ROOT / STATE_FILES[0]).read_text(encoding="utf-8"))
        recorded = [entry["command"] for entry in state["state_sync_local_gates"]["commands"]]
        self.assertGreaterEqual(len(recorded), 16)
        fast = {_gate_kind(command) for command in module.gate_commands("python", "origin/main", "governed/state-sync")}
        self.assertNotIn(None, fast)
        outside: list[list[str]] = []
        for command in recorded:
            kind = _gate_kind(command)
            if kind is None:
                outside.append(command)
                continue
            self.assertIn(kind, fast, command)
        # What the fast path does not run is a program of the workstation, outside the repository.
        for command in outside:
            self.assertTrue(any(Path(token).is_absolute() and token.endswith(".py") for token in command[1:]), command)
        for kind in (
            ("scripts/validate_runtime_evidence.py", "OCOR-DEV-0072", "reports/evidence/G2/MANIFEST.json"),
            ("scripts/validate_current_evidence_head.py",),
        ):
            self.assertIn(kind, {_gate_kind(command) for command in recorded})
            self.assertIn(kind, fast)

    def test_known_schema_report_is_accepted(self) -> None:
        module = _load(RUNNER, "run_state_only_schema_report")
        self.assertTrue(
            module.schema_report_accepted(_canonical_schema_stdout(module))
        )

    def test_extra_fail_is_rejected(self) -> None:
        module = _load(RUNNER, "run_state_only_extra_fail")
        stdout = _schema_stdout(fails=[KNOWN_SCHEMA_FAIL, "FAIL urn:ocor:schema:extra"])
        self.assertFalse(module.schema_report_accepted(stdout))
        self.assertNotEqual(self._script_step(module, [(1, stdout)]), 0)

    def test_missing_case_is_rejected(self) -> None:
        module = _load(RUNNER, "run_state_only_missing_case")
        stdout = _schema_stdout(pass_count=96, total="TOTAL 97 PASS 96 FAIL 1")
        self.assertFalse(module.schema_report_accepted(stdout))
        self.assertNotEqual(self._script_step(module, [(1, stdout)]), 0)

    def test_different_observation_is_rejected(self) -> None:
        module = _load(RUNNER, "run_state_only_different_observation")
        stdout = _schema_stdout(
            fails=[
                "FAIL urn:ocor:schema:action-type-contract:1.0 — negativo semantico: "
                "CANONICAL_COMMIT R1 senza Human Gate [REJECT]"
            ]
        )
        self.assertFalse(module.schema_report_accepted(stdout))
        self.assertNotEqual(self._script_step(module, [(0, stdout)]), 0)

    def test_schema_process_code_does_not_decide_and_v12_code_does(self) -> None:
        module = _load(RUNNER, "run_state_only_process_codes")
        report = _canonical_schema_stdout(module)
        accepted = self._script_step(
            module, [(1, report), (0, ""), (0, ""), (0, ""), (0, "")]
        )
        self.assertEqual(accepted, 0)
        rejected = self._script_step(module, [(1, report), (5, "")])
        self.assertEqual(rejected, 5)

    def test_invalid_script_stdout_fails_closed(self) -> None:
        module = _load(RUNNER, "run_state_only_invalid_stdout")
        self.assertNotEqual(self._script_step(module, [(0, b"\xff")]), 0)

    def test_tracked_json_bytes_are_restored(self) -> None:
        module = _load(RUNNER, "run_state_only_restore_bytes")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            photos = {}
            for relative in module.TRACKED_JSON:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                payload = b"photo-" + relative.encode("ascii")
                path.write_bytes(payload)
                photos[relative] = payload
            self.assertEqual(module.snapshot_tracked_json(root), photos)
            calls: list[list[str]] = []
            report = _canonical_schema_stdout(module).encode("utf-8")

            def runner(command: list[str]) -> subprocess.CompletedProcess[bytes]:
                calls.append(list(command))
                for relative in module.TRACKED_JSON:
                    (root / relative).write_bytes(b"changed")
                stdout = report if len(calls) == 1 else b""
                code = 1 if len(calls) == 1 else 0
                return subprocess.CompletedProcess(command, code, stdout=stdout)

            def snapshot() -> dict[str, bytes]:
                return module.snapshot_tracked_json(root)

            def restore(saved: dict[str, bytes]) -> bool:
                return bool(module.restore_tracked_json(saved, root))

            code = module.run_tracked_scripts("/opt/venv/bin/python", runner, snapshot, restore)
            self.assertEqual(code, 0)
            self.assertEqual(calls, [["/opt/venv/bin/python", path] for path in IMPORT_EXIT_SCRIPTS])
            for relative, payload in photos.items():
                self.assertEqual((root / relative).read_bytes(), payload)

    def test_restore_mismatch_fails_closed(self) -> None:
        module = _load(RUNNER, "run_state_only_restore_mismatch")
        code = self._script_step(
            module,
            [(1, _canonical_schema_stdout(module)), (0, ""), (0, ""), (0, ""), (0, "")],
            restore_result=False,
        )
        self.assertNotEqual(code, 0)

    def test_snapshot_oserror_does_not_run_scripts(self) -> None:
        module = _load(RUNNER, "run_state_only_snapshot_oserror")
        calls: list[list[str]] = []

        def runner(command: list[str]) -> subprocess.CompletedProcess[bytes]:
            calls.append(list(command))
            return subprocess.CompletedProcess(command, 0, stdout=b"")

        def snapshot() -> dict[str, bytes]:
            raise OSError("snapshot unreadable")

        code = module.run_tracked_scripts("/opt/venv/bin/python", runner, snapshot, lambda _photos: True)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])

    def _script_step(
        self,
        module: Any,
        results: list[tuple[int, str | bytes]],
        *,
        restore_result: bool = True,
    ) -> int:
        pending = list(results)

        def runner(command: list[str]) -> subprocess.CompletedProcess[bytes]:
            code, stdout = pending.pop(0)
            return subprocess.CompletedProcess(command, code, stdout=stdout)

        photos = {"reports/tests/conformance_results.json": b"photo"}
        return int(
            module.run_tracked_scripts(
                "/opt/venv/bin/python",
                runner,
                lambda: dict(photos),
                lambda _photos: restore_result,
            )
        )

    def test_a_failing_command_fails_closed(self) -> None:
        module = _load(RUNNER, "run_state_only_ci_path_exec")
        seen: list[list[str]] = []

        def runner(command: list[str]) -> int:
            seen.append(command)
            return 7 if len(seen) == 2 else 0

        code = module.execute_commands([["one"], ["two"], ["three"]], runner)
        self.assertEqual(code, 7)
        self.assertEqual(seen, [["one"], ["two"]])


def _step_run_body(workflow: str, step_name: str) -> str:
    """Return the shell of one workflow step, without its YAML indentation."""
    marker = f"      - name: {step_name}\n"
    start = workflow.index(marker)
    rest = workflow[start:]
    run_at = rest.index("        run: |\n")
    body = rest[run_at + len("        run: |\n") :]
    lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("          "):
            lines.append(line[10:])
        elif line.strip() == "":
            lines.append("")
        else:
            break
    return "\n".join(lines).rstrip() + "\n"


def _live_schema_stdout() -> str:
    """Run the schema script and restore the JSON it rewrites."""
    photo_path = ROOT / "reports/tests/conformance_results.json"
    photo = photo_path.read_bytes()
    try:
        proc = subprocess.run(
            [sys.executable, "reports/tests/test_schema_conformance.py"],
            check=False,
            capture_output=True,
            cwd=ROOT,
        )
        if proc.returncode not in (0, 1):
            raise AssertionError(proc.stderr.decode("utf-8", errors="replace"))
        return proc.stdout.decode("utf-8")
    finally:
        photo_path.write_bytes(photo)


class RepairCycle1Tests(unittest.TestCase):
    """VF-001, VF-002, VF-003 and VF-007 of OCOR-DEV-REM-0066-3d6b2fd72bb7-0."""

    def test_duplicate_pass_line_replacing_a_missing_case_is_rejected(self) -> None:
        module = _load(RUNNER, "run_state_only_duplicate_pass")
        authentic = _live_schema_stdout()
        self.assertTrue(module.schema_report_accepted(authentic))
        lines = authentic.splitlines()
        missing = (
            "PASS urn:ocor:schema:signed-canonical-ir:1.0 — "
            "digest malformato [REJECT]"
        )
        duplicate = (
            "PASS urn:ocor:schema:signed-canonical-ir:1.0 — "
            "baseline positivo [ACCEPT]"
        )
        self.assertEqual(lines.count(missing), 1)
        self.assertEqual(lines.count(duplicate), 1)
        lines[lines.index(missing)] = duplicate
        mutated = "\n".join(lines) + "\n"
        pass_lines = [line for line in lines if line.startswith("PASS ")]
        self.assertEqual(len(pass_lines), 97)
        self.assertEqual(len(set(pass_lines)), 96)
        self.assertFalse(module.schema_report_accepted(mutated))
        self.assertNotEqual(self._script_step(module, [(1, mutated)]), 0)

    def test_unique_forged_pass_line_is_rejected(self) -> None:
        module = _load(RUNNER, "run_state_only_forged_pass")
        lines = _live_schema_stdout().splitlines()
        replaced = False
        for index, line in enumerate(lines):
            if line.startswith("PASS "):
                lines[index] = "PASS urn:ocor:schema:forged — not a real case [ACCEPT]"
                replaced = True
                break
        self.assertTrue(replaced)
        mutated = "\n".join(lines) + "\n"
        pass_lines = [line for line in mutated.splitlines() if line.startswith("PASS ")]
        self.assertEqual(len(pass_lines), len(set(pass_lines)))
        self.assertFalse(module.schema_report_accepted(mutated))


    def test_frozen_catalogue_matches_the_live_script(self) -> None:
        module = _load(RUNNER, "run_state_only_catalogue_lock")
        authentic = _live_schema_stdout()
        passes = [line for line in authentic.splitlines() if line.startswith("PASS ")]
        self.assertEqual(passes, list(module.EXPECTED_SCHEMA_PASS_LINES))
        self.assertEqual(len(passes), len(set(passes)))
        self.assertTrue(module.schema_report_accepted(authentic))
        self.assertTrue(module.schema_report_accepted(_canonical_schema_stdout(module)))

    def test_fast_path_installs_node_and_does_not_interpolate_the_ref(self) -> None:
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            section = text.split("name: Set up Python for the state-only path", 1)[1]
            self.assertIn('node-version: "20.20.2"', section, path.name)
            self.assertIn("npm ci", section, path.name)
            self.assertIn("npm run build", section, path.name)
            body = _step_run_body(text, "Run state-only local gates and non-stack tests")
            self.assertNotIn("${{", body, path.name)
            self.assertIn('"$OCOR_CI_BRANCH"', body, path.name)
            self.assertIn('"$OCOR_CI_BASE_REF"', body, path.name)

    def test_classify_step_runs_the_base_blob(self) -> None:
        bodies = [
            _step_run_body(path.read_text(encoding="utf-8"), "Classify pull request CI route")
            for path in WORKFLOWS
        ]
        self.assertEqual(len(set(bodies)), 1)
        body = bodies[0]
        self.assertNotIn("${{", body)
        self.assertNotIn("python3 scripts/classify_pull_request_ci_route.py", body)
        self.assertIn(
            'git cat-file -e "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py"',
            body,
        )
        self.assertIn('python3 "$classifier"', body)

    def test_a_modified_classifier_cannot_force_state_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            self._commit_base_classifier(repo)
            base = _git(repo, "rev-parse", "HEAD").stdout.strip()
            liar = repo / "scripts/classify_pull_request_ci_route.py"
            liar.write_text(_LIAR, encoding="utf-8")
            head = _commit_all(repo, "replace classifier")
            direct_out = repo / "direct.out"
            direct = subprocess.run(
                [
                    "python3",
                    str(liar),
                    "--base",
                    base,
                    "--head",
                    head,
                    "--root",
                    str(repo),
                    "--github-output",
                    str(direct_out),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(direct_out.read_text(encoding="utf-8").strip(), "route=state_only")
            observed = self._run_trusted_shell(repo, base, head)
            self.assertEqual(observed.strip(), "route=full")

    def test_state_file_change_uses_the_base_classifier(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            self._commit_base_classifier(repo)
            base = _git(repo, "rev-parse", "HEAD").stdout.strip()
            target = repo / STATE_FILES[0]
            target.write_text("changed\n", encoding="utf-8")
            head = _commit_all(repo, "state")
            observed = self._run_trusted_shell(repo, base, head)
            self.assertEqual(observed.strip(), "route=state_only")

    def test_missing_base_classifier_stays_full(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            target = repo / STATE_FILES[0]
            target.write_text("changed\n", encoding="utf-8")
            head = _commit_all(repo, "state without classifier")
            observed = self._run_trusted_shell(repo, base, head)
            self.assertEqual(observed.strip(), "route=full")

    def test_invalid_sha_stays_full(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            self._commit_base_classifier(repo)
            head = _git(repo, "rev-parse", "HEAD").stdout.strip()
            observed = self._run_trusted_shell(repo, "not-a-sha", head)
            self.assertEqual(observed.strip(), "route=full")

    def test_branch_metacharacters_fail_the_fast_path_as_data(self) -> None:
        module = _load(RUNNER, "run_state_only_branch_data")
        malicious = "governed/ok; echo pwned"
        commands = module.gate_commands("/opt/venv/bin/python", "a" * 40, malicious)
        scope = next(
            command
            for command in commands
            if any(part.endswith("validate_ocor_change_scope.py") for part in command)
        )
        self.assertEqual(scope[-1], malicious)
        self.assertFalse(module.ref_is_data(malicious, module.BRANCH_PATTERN))
        scope_module = _load(
            ROOT / "scripts" / "validate_ocor_change_scope.py",
            "change_scope_branch_lock",
        )
        samples = (
            "governed/ocor-dev-rem-0066-state-only-ci",
            "governed/a",
            "task/OCOR-DEV-0003-state-only",
            "main",
            "governed/ok; echo pwned",
            "governed/../x",
            "origin/main",
            "",
        )
        for sample in samples:
            observed = module.ref_is_data(sample, module.BRANCH_PATTERN) and sample != "main"
            self.assertEqual(observed, bool(scope_module.valid_change_branch(sample)), sample)
        self.assertTrue(module.ref_is_data("origin/main", module.BASE_REF_PATTERN))
        self.assertTrue(module.ref_is_data("ab" * 20, module.BASE_REF_PATTERN))
        self.assertFalse(module.ref_is_data("origin/main; echo pwned", module.BASE_REF_PATTERN))
        self.assertEqual(
            module.main(["--base-ref", "origin/main", "--branch", malicious]),
            1,
        )
        self.assertEqual(
            module.main(
                [
                    "--base-ref",
                    "origin/main; echo pwned",
                    "--branch",
                    "governed/ocor-dev-rem-0066-state-only-ci",
                ]
            ),
            1,
        )
        body = _step_run_body(
            WORKFLOWS[0].read_text(encoding="utf-8"),
            "Run state-only local gates and non-stack tests",
        )
        env = os.environ.copy()
        env["OCOR_CI_BASE_REF"] = "origin/main"
        env["OCOR_CI_BRANCH"] = malicious
        proc = subprocess.run(
            ["bash", "-c", body],
            check=False,
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=env,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("pwned", proc.stdout)

    def _commit_base_classifier(self, repo: Path) -> None:
        _git(repo, "init", "-q")
        _git(repo, "config", "user.email", "ocor-test@example.com")
        _git(repo, "config", "user.name", "OCOR Test")
        script = repo / "scripts/classify_pull_request_ci_route.py"
        script.parent.mkdir(parents=True)
        script.write_text(CLASSIFIER.read_text(encoding="utf-8"), encoding="utf-8")
        for relative in STATE_FILES:
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(relative + "\n", encoding="utf-8")
        decision = repo / "reports/development/decision_requests"
        decision.mkdir(parents=True, exist_ok=True)
        (decision / "KEEP.md").write_text("# Keep\n", encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "base")

    def _run_trusted_shell(self, repo: Path, base: str, head: str) -> str:
        body = _step_run_body(
            WORKFLOWS[0].read_text(encoding="utf-8"),
            "Classify pull request CI route",
        )
        self.assertNotIn("${{", body)
        output = repo / "github-output.txt"
        temp = repo / "runner-temp"
        temp.mkdir()
        env = os.environ.copy()
        env.update(
            {
                "GITHUB_OUTPUT": str(output),
                "GIT_PAGER": "cat",
                "OCOR_CI_BASE_SHA": base,
                "OCOR_CI_HEAD_SHA": head,
                "PAGER": "cat",
                "RUNNER_TEMP": str(temp),
            }
        )
        proc = subprocess.run(
            ["bash", "-c", body],
            check=False,
            capture_output=True,
            text=True,
            cwd=repo,
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return output.read_text(encoding="utf-8")

    def _script_step(self, module: Any, results: list[tuple[int, str | bytes]]) -> int:
        pending = list(results)

        def runner(command: list[str]) -> subprocess.CompletedProcess[bytes]:
            code, stdout = pending.pop(0)
            return subprocess.CompletedProcess(command, code, stdout=stdout)

        photos = {"reports/tests/conformance_results.json": b"photo"}
        return int(
            module.run_tracked_scripts(
                "/opt/venv/bin/python",
                runner,
                lambda: dict(photos),
                lambda _photos: True,
            )
        )


_LIAR = """#!/usr/bin/env python3
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--base", required=True)
parser.add_argument("--head", required=True)
parser.add_argument("--root", default=".")
parser.add_argument("--github-output", default=None)
args = parser.parse_args()
if args.github_output:
    Path(args.github_output).write_text("route=state_only\\n", encoding="utf-8")
print('{"route": "state_only"}')
"""


# The text of the three workflows before the unit: the baseline of the workflow guard.
# The comparison never moves with a branch.
WORKFLOW_REFERENCE = "82b71d0db410bcdb8124e8ec8a8235631ecfa1fa"


def _integrated_git_dir(directory: Path) -> Path:
    """A Git directory in which ``origin/main`` holds the workflows of this checkout.

    This is what a pull request finds after the integration of the unit:
    the base already carries the route. The objects of the repository are
    reached through an alternate, so every other revision resolves too.
    """
    git_dir = directory / "integrated.git"
    subprocess.run(["git", "init", "-q", "--bare", str(git_dir)], check=True, capture_output=True)
    objects = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-path", "objects"],
        check=True,
        capture_output=True,
        text=True,
        cwd=ROOT,
    ).stdout.strip()
    (git_dir / "objects" / "info" / "alternates").write_text(objects + "\n", encoding="utf-8")
    environment = {
        **os.environ,
        "GIT_DIR": str(git_dir),
        "GIT_AUTHOR_NAME": "ocor test",
        "GIT_AUTHOR_EMAIL": "ocor-test@example.com",
        "GIT_COMMITTER_NAME": "ocor test",
        "GIT_COMMITTER_EMAIL": "ocor-test@example.com",
    }

    def git(*args: str, data: bytes | None = None) -> str:
        done = subprocess.run(["git", *args], check=True, capture_output=True, input=data, env=environment)
        return done.stdout.decode("utf-8").strip()

    entries = "".join(
        f"100644 blob {git('hash-object', '-w', '--stdin', data=path.read_bytes())}\t{path.name}\n"
        for path in sorted(WORKFLOWS)
    )
    workflows = git("mktree", data=entries.encode("utf-8"))
    github = git("mktree", data=f"040000 tree {workflows}\tworkflows\n".encode())
    tree = git("mktree", data=f"040000 tree {github}\t.github\n".encode())
    commit = git("commit-tree", tree, "-m", "main after the integration")
    git("update-ref", "refs/remotes/origin/main", commit)
    return git_dir


class WorkflowInvariantTests(unittest.TestCase):
    def test_original_run_blocks_remain_and_the_fast_path_is_gated(self) -> None:
        for path in WORKFLOWS:
            # The reference is a fixed commit. ``origin/main`` holds the route after the
            # integration, and a comparison with it would then find no difference.
            old = subprocess.run(
                ["git", "show", f"{WORKFLOW_REFERENCE}:{path.relative_to(ROOT).as_posix()}"],
                check=True,
                capture_output=True,
                text=True,
                cwd=ROOT,
            ).stdout
            new = path.read_text(encoding="utf-8")
            for block in _run_blocks(old):
                self.assertIn(block, new, path.name)
            self.assertIn("classify-ci-route:", new)
            self.assertIn("scripts/classify_pull_request_ci_route.py", new)
            self.assertIn("scripts/run_state_only_ci_path.py", new)
            self.assertIn(
                "needs.classify-ci-route.outputs.route != 'state_only'",
                new,
            )
            self.assertIn(
                "needs.classify-ci-route.outputs.route == 'state_only'",
                new,
            )
            self.assertEqual(old.count("run_qualifying_campaign.py"), new.count("run_qualifying_campaign.py"))
            self.assertEqual(old.count("timeout-minutes:"), new.count("timeout-minutes:") - 1)

    def test_the_invariant_holds_when_main_already_carries_the_route(self) -> None:
        """After the integration ``origin/main`` holds these workflows. The reference does not move with it."""
        with tempfile.TemporaryDirectory() as temporary:
            git_dir = _integrated_git_dir(Path(temporary))
            with mock.patch.dict(os.environ, {"GIT_DIR": str(git_dir)}):
                for path in WORKFLOWS:
                    on_main = subprocess.run(
                        ["git", "show", f"origin/main:{path.relative_to(ROOT).as_posix()}"],
                        check=True,
                        capture_output=True,
                        cwd=ROOT,
                    ).stdout
                    self.assertEqual(path.read_bytes(), on_main, path.name)
                # A pull request that changes no workflow: the test of the invariant still passes.
                self.test_original_run_blocks_remain_and_the_fast_path_is_gated()
        guard = (ROOT / "reports/tests/test_kind_teardown_observation.py").read_text(encoding="utf-8")
        self.assertEqual(1, guard.count(f"GUARD_BASELINE = '{WORKFLOW_REFERENCE}'\n"))

    def test_the_reference_holds_none_of_the_route_and_differs_by_one_timer(self) -> None:
        for path in WORKFLOWS:
            reference = subprocess.run(
                ["git", "show", f"{WORKFLOW_REFERENCE}:{path.relative_to(ROOT).as_posix()}"],
                check=True,
                capture_output=True,
                text=True,
                cwd=ROOT,
            ).stdout
            current = path.read_text(encoding="utf-8")
            self.assertNotIn("classify-ci-route", reference, path.name)
            self.assertNotIn("state_only", reference, path.name)
            self.assertGreater(len(_run_blocks(reference)), 0, path.name)
            self.assertEqual(reference.count("timeout-minutes:") + 1, current.count("timeout-minutes:"), path.name)

    def test_required_aggregator_names_stay(self) -> None:
        text = "\n".join(path.read_text(encoding="utf-8") for path in WORKFLOWS)
        for name in ("rccad-methodology:", "delivery-activation:", "validation-closure:"):
            self.assertIn(f"\n  {name}\n", text)
        self.assertNotIn("name: rccad-methodology-renamed", text)


def git_id_answers(line: bytes) -> list[tuple[str, bytes]]:
    """Answers a Git command can give in place of one object id, built from the true answer.

    The true answer is 40 lowercase hexadecimal characters and one line feed.
    Every other member differs from it by one change: a blank or another
    mark before the id, after it or after the line, another line end, a
    missing or doubled line, another length, another case, a digit that is
    not ASCII.
    """
    identifier = line[:-1]
    answers: list[tuple[str, bytes]] = [("the answer", line)]
    marks = (
        ("space", b" "),
        ("tab", b"\t"),
        ("carriage return", b"\r"),
        ("vertical tab", b"\x0b"),
        ("form feed", b"\x0c"),
        ("file separator", b"\x1c"),
        ("next line", "\u0085".encode()),
        ("no-break space", " ".encode()),
        ("line separator", " ".encode()),
        ("ideographic space", "　".encode()),
        ("zero width space", "​".encode()),
        ("byte order mark", "﻿".encode()),
        ("nul", b"\x00"),
        ("invalid utf-8", b"\xff"),
    )
    for name, mark in marks:
        answers.append((f"{name} before", mark + line))
        answers.append((f"{name} after the id", identifier + mark + b"\n"))
        answers.append((f"{name} after the line", line + mark))
    answers.extend(
        [
            ("no line end", identifier),
            ("two line ends", line + b"\n"),
            ("line end before", b"\n" + line),
            ("the id twice on two lines", line + line),
            ("the id twice on one line", identifier + identifier + b"\n"),
            ("a second line", line + b"refs/heads/main\n"),
            ("thirty-nine characters", identifier[:39] + b"\n"),
            ("forty-one characters", identifier + b"0\n"),
            ("a letter that is not hexadecimal", b"g" + identifier[1:] + b"\n"),
            ("upper case", identifier.replace(b"a", b"A").replace(b"0", b"O") + b"\n"),
            ("a digit that is not ASCII", "０".encode() + identifier[1:] + b"\n"),
            ("empty", b""),
            ("line end only", b"\n"),
        ]
    )
    return answers


def is_git_id_answer(raw: bytes) -> bool:
    """Reference: forty-one bytes, the last a line feed, the others lowercase hexadecimal digits."""
    return len(raw) == 41 and raw.endswith(b"\n") and all(byte in b"0123456789abcdef" for byte in raw[:40])


def git_answering(target: tuple[str, int], answer: Callable[[bytes], bytes]) -> Callable[..., Any]:
    """A responder for ``subprocess.run``: one answer of Git is replaced, every other command runs.

    ``target`` names the Git verb and which of its calls, counted from 0.
    """
    real = subprocess.run
    seen: dict[str, int] = {}

    def responder(command: Any, **options: Any) -> Any:
        done = real(command, **options)
        verbs = ("rev-parse", "merge-base", "status")
        verb = None
        if isinstance(command, list) and command and command[0] == "git":
            verb = next((part for part in command if part in verbs), None)
        if verb is not None:
            index = seen.get(verb, 0)
            seen[verb] = index + 1
            if (verb, index) == target and done.returncode == 0:
                return subprocess.CompletedProcess(command, 0, stdout=answer(done.stdout), stderr=b"")
        return done

    return responder


class GitAnswerFormTests(unittest.TestCase):
    """An answer of Git that names a commit is read in its exact form.

    TEXT-FORM-AND-PORT-ANSWER-CLASSES (2026-11-09), point 1: a text of a
    fixed form is checked before any use, and it is never trimmed.
    """

    TARGETS = (("rev-parse", 0), ("rev-parse", 1), ("merge-base", 0))

    def _repository(self, repo: Path) -> tuple[str, str]:
        base = _init_repo(repo)
        (repo / STATE_FILES[0]).write_text("changed\n", encoding="utf-8")
        return base, _commit_all(repo, "state")

    def test_the_generated_answers_have_one_member_of_the_exact_form(self) -> None:
        line = b"0123456789abcdef0123456789abcdef01234567\n"
        answers = git_id_answers(line)
        self.assertEqual(GIT_ID_ANSWERS, len(answers))
        self.assertEqual(len(answers), len({name for name, _ in answers}))
        self.assertEqual(["the answer"], [name for name, raw in answers if is_git_id_answer(raw)])
        classifier = _load(CLASSIFIER, "classify_pull_request_ci_route_answers")
        checker = _load(FORMAT, "validate_decision_request_format_answers")
        for name, raw in answers:
            with self.subTest(answer=name):
                wanted = line[:40].decode("ascii") if is_git_id_answer(raw) else None
                self.assertEqual(wanted, classifier._commit_line(raw))
                self.assertEqual(wanted, checker._commit_line(raw))
        for module in (classifier, checker):
            self.assertIsNone(module._commit_line(None))

    def test_the_classifier_selects_the_full_ci_for_every_other_answer(self) -> None:
        module = _load(CLASSIFIER, "classify_pull_request_ci_route_answer_form")
        cases = 0
        fast = 0
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base, head = self._repository(repo)
            self.assertEqual(("state_only", "state_files"), (module.decide(repo, base, head)["route"], module.decide(repo, base, head)["reason"]))
            for target in self.TARGETS:
                true_line = (base if target == ("rev-parse", 0) else head if target == ("rev-parse", 1) else base).encode("ascii") + b"\n"
                for name, raw in git_id_answers(true_line):
                    with self.subTest(target=target, answer=name), mock.patch.object(
                        subprocess, "run", git_answering(target, lambda _real, raw=raw: raw)
                    ):
                        payload = module.decide(repo, base, head)
                        wanted = ("state_only", "state_files") if is_git_id_answer(raw) else ("full", "git_error")
                        self.assertEqual(wanted, (payload["route"], payload["reason"]))
                        cases += 1
                        fast += wanted[0] == "state_only"
        self.assertEqual(3 * GIT_ID_ANSWERS, cases)
        self.assertEqual(3, fast)

    def test_the_format_check_fails_for_every_other_answer(self) -> None:
        module = _load(FORMAT, "validate_decision_request_format_answer_form")
        cases = 0
        passed = 0
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base, head = self._repository(repo)
            for target in self.TARGETS:
                true_line = (head if target == ("rev-parse", 1) else base).encode("ascii") + b"\n"
                for name, raw in git_id_answers(true_line):
                    with self.subTest(target=target, answer=name), mock.patch.object(
                        subprocess, "run", git_answering(target, lambda _real, raw=raw: raw)
                    ):
                        output = io.StringIO()
                        with contextlib.redirect_stdout(output):
                            code = module.check_diff(repo, base, head)
                        wanted = (0, "ok") if is_git_id_answer(raw) else (1, "git_error")
                        self.assertEqual(wanted, (code, json.loads(output.getvalue())["reason"]))
                        cases += 1
                        passed += code == 0
        self.assertEqual(3 * GIT_ID_ANSWERS, cases)
        self.assertEqual(3, passed)


GIT_ID_ANSWERS = 56


ViewRecord = tuple[str, str, str | None]
_VIEW_OID = ("1" * 40, "2" * 40)


def _raw_view(records: list[ViewRecord]) -> bytes:
    """The ``--raw -z --no-abbrev`` view of the records, with the sides each status asks."""
    blob = b""
    for status, path, old_path in records:
        left = ("000000", "0" * 40) if status == "A" else ("100644", _VIEW_OID[0])
        blob += f":{left[0]} 100644 {left[1]} {_VIEW_OID[1]} {status}".encode() + b"\0"
        if old_path is not None:
            blob += old_path.encode() + b"\0"
        blob += path.encode() + b"\0"
    return blob


def _name_status_view(records: list[ViewRecord]) -> bytes:
    blob = b""
    for status, path, old_path in records:
        blob += status.encode() + b"\0"
        if old_path is not None:
            blob += old_path.encode() + b"\0"
        blob += path.encode() + b"\0"
    return blob


def _numstat_view(records: list[ViewRecord]) -> bytes:
    blob = b""
    for _status, path, old_path in records:
        if old_path is None:
            blob += b"1\t1\t" + path.encode() + b"\0"
        else:
            blob += b"1\t1\t\0" + old_path.encode() + b"\0" + path.encode() + b"\0"
    return blob


def views_agree(raw: list[ViewRecord], named: list[ViewRecord], counted: list[ViewRecord]) -> bool:
    """Reference: the three views are one diff when they hold the same records in the same order.

    The numstat view has no status: it agrees on the paths.
    """
    paths = [(path, old_path) for _status, path, old_path in counted]
    return raw == named and [(path, old_path) for _status, path, old_path in raw] == paths


def _state_only(records: list[ViewRecord]) -> bool:
    return bool(records) and all(
        status in ("A", "M") and old_path is None and path in STATE_FILES for status, path, old_path in records
    )


class DiffViewAgreementTests(unittest.TestCase):
    """SELF-CHECK-ORACOLO (2026-11-14): the three views of one diff agree on length, order, status and names.

    ``_align`` joins the raw, the name-status and the numstat view. Every
    triple of generated views is compared with a reference: a triple that
    does not agree is no diff, and the classifier selects the complete CI.
    """

    POOL: tuple[ViewRecord, ...] = (
        ("M", STATE_FILES[0], None),
        ("M", STATE_FILES[1], None),
        ("A", STATE_FILES[0], None),
        ("M", "scripts/tool.py", None),
        ("R100", STATE_FILES[1], STATE_FILES[0]),
        ("R100", STATE_FILES[1], STATE_FILES[2]),
    )

    def _views(self) -> list[list[ViewRecord]]:
        views: list[list[ViewRecord]] = [[]]
        views.extend([record] for record in self.POOL)
        views.extend([one, two] for one in self.POOL for two in self.POOL)
        return views

    def test_align_is_the_reference_on_every_triple_of_views(self) -> None:
        module = _load(CLASSIFIER, "classify_pull_request_ci_route_views")
        views = self._views()
        self.assertEqual(1 + 6 + 36, len(views))
        triples = 0
        agreeing = 0
        for raw in views:
            raw_entries = module._parse_raw(_raw_view(raw))
            self.assertIsNotNone(raw_entries, raw)
            for named in views:
                named_records = module._parse_name_status(_name_status_view(named))
                self.assertEqual([(status, path, old) for status, path, old in named], named_records)
                for counted in views:
                    counted_records = module._parse_numstat(_numstat_view(counted))
                    self.assertEqual([(path, old, False) for _status, path, old in counted], counted_records)
                    aligned = module._align(raw_entries, named_records, counted_records)
                    wanted = views_agree(raw, named, counted)
                    triples += 1
                    agreeing += wanted
                    if not wanted:
                        self.assertIsNone(aligned, (raw, named, counted))
                        continue
                    self.assertIsNotNone(aligned, (raw, named, counted))
                    self.assertEqual(raw, [(entry.status, entry.path, entry.old_path) for entry in aligned])
                    route, _reason = module.classify_entries(aligned)
                    self.assertEqual(_state_only(raw), route == "state_only", raw)
                    self.assertEqual([False] * len(raw), [entry.binary for entry in aligned])
                    if raw:
                        # The binary fact comes from the numstat view, record by record.
                        binary = module._parse_numstat(_numstat_view(counted).replace(b"1\t1\t", b"-\t-\t", 1))
                        flagged = module._align(raw_entries, named_records, binary)
                        self.assertEqual([True, *[False] * (len(raw) - 1)], [entry.binary for entry in flagged])
                        self.assertNotEqual("state_only", module.classify_entries(flagged)[0])
        self.assertEqual((DIFF_VIEW_TRIPLES, DIFF_VIEW_AGREEING), (triples, agreeing))

    def test_views_that_do_not_agree_select_the_complete_ci(self) -> None:
        """The same triples through the Git reading of the command: a responder gives each view."""
        module = _load(CLASSIFIER, "classify_pull_request_ci_route_view_answers")
        views = [view for view in self._views() if len(view) < 2 or view[0] != view[1]]
        subset = views[:7] + [view for view in views[7:] if _state_only(view)]
        real = subprocess.run
        cases = 0
        fast = 0
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            (repo / STATE_FILES[0]).write_text("changed\n", encoding="utf-8")
            head = _commit_all(repo, "state")
            for raw in subset:
                for named in subset:
                    for counted in subset:
                        answers = {"--raw": _raw_view(raw), "--name-status": _name_status_view(named), "--numstat": _numstat_view(counted)}

                        def responder(command: Any, answers: dict[str, bytes] = answers, **options: Any) -> Any:
                            view = next((part for part in command if part in answers), None) if "diff" in command else None
                            if view is None:
                                return real(command, **options)
                            return subprocess.CompletedProcess(command, 0, stdout=answers[view], stderr=b"")

                        with mock.patch.object(subprocess, "run", responder):
                            payload = module.decide(repo, base, head)
                        cases += 1
                        if not views_agree(raw, named, counted):
                            self.assertEqual(("full", "git_error"), (payload["route"], payload["reason"]), (raw, named, counted))
                        else:
                            self.assertEqual(_state_only(raw), payload["route"] == "state_only", raw)
                            fast += payload["route"] == "state_only"
        self.assertEqual((DIFF_VIEW_COMMANDS, DIFF_VIEW_FAST), (cases, fast))


DIFF_VIEW_TRIPLES = 43**3
DIFF_VIEW_AGREEING = 73
DIFF_VIEW_COMMANDS = 2197
DIFF_VIEW_FAST = 17


_ANSWERING = """#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--base", required=True)
parser.add_argument("--head", required=True)
parser.add_argument("--root", default=".")
parser.add_argument("--github-output", default=None)
args = parser.parse_args()
answer = {answer!r}
if answer is not None:
    Path(args.github_output).write_bytes(bytes.fromhex(answer))
sys.exit({status})
"""
_STATE_ONLY_ANSWER = b"route=state_only\n"
_FULL_ANSWER = b"route=full\n"


def route_answers() -> list[tuple[str, bytes | None]]:
    """Answers a classifier can leave in its file: the two it writes and every other form.

    The members are built from the two valid answers by one change each: a
    second line before or after, a missing or doubled line end, another line
    end, a blank or another character around a part, another case, a byte
    that is not text, and the file left empty or not written.
    """
    valid = {"state-only": _STATE_ONLY_ANSWER, "full": _FULL_ANSWER}
    answers: list[tuple[str, bytes | None]] = [("not-written", None), ("empty", b""), ("line-end-only", b"\n")]
    extras = {
        "full-line": b"route=full\n",
        "state-only-line": b"route=state_only\n",
        "other-field": b"extra=1\n",
        "empty-line": b"\n",
        "heredoc": b"route<<EOF\nstate_only\nEOF\n",
        "comment": b"# route=state_only\n",
    }
    for name, answer in valid.items():
        answers.append((name, answer))
        body = answer[:-1]
        for label, extra in extras.items():
            answers.append((f"{name}-then-{label}", answer + extra))
            answers.append((f"{label}-then-{name}", extra + answer))
        answers.append((f"{name}-without-line-end", body))
        answers.append((f"{name}-carriage-return", body + b"\r\n"))
        answers.append((f"{name}-carriage-return-only", body + b"\r"))
        for label, mark in (
            ("space", b" "),
            ("tab", b"\t"),
            ("no-break-space", "\u00a0".encode()),
            ("line-separator", "\u2028".encode()),
            ("zero-width-space", "\u200b".encode()),
            ("nul", b"\x00"),
            ("byte-order-mark", b"\xef\xbb\xbf"),
            ("invalid-utf8", b"\xff"),
            ("form-feed", b"\x0c"),
            ("vertical-tab", b"\x0b"),
        ):
            answers.append((f"{name}-{label}-before", mark + answer))
            answers.append((f"{name}-{label}-after-value", body + mark + b"\n"))
            answers.append((f"{name}-{label}-after-line", answer + mark))
            answers.append((f"{name}-{label}-around-equals", body.replace(b"=", mark + b"=" + mark) + b"\n"))
        answers.append((f"{name}-upper-key", body.replace(b"route", b"ROUTE") + b"\n"))
        answers.append((f"{name}-upper-value", b"route=" + body[6:].upper() + b"\n"))
        answers.append((f"{name}-quoted", b'route="' + body[6:] + b'"\n'))
        answers.append((f"{name}-twice-on-one-line", body + body + b"\n"))
        answers.append((f"{name}-long", answer * 4096))
    answers.append(("state-only-dash", b"route=state-only\n"))
    answers.append(("state-only-prefix", b"route=state_only_and_more\n"))
    answers.append(("value-only", b"state_only\n"))
    answers.append(("json", b'{"route": "state_only"}\n'))
    return answers


def published_route(answer: bytes | None, status: int) -> bytes:
    """Reference of the step: the fast route only for the one whole answer of a classifier that ended well."""
    if status == 0 and answer == _STATE_ONLY_ANSWER:
        return _STATE_ONLY_ANSWER
    return _FULL_ANSWER


class RouteAnswerTests(unittest.TestCase):
    """The classify step of the three workflows reads the whole answer of the classifier.

    CI-STATO-RAPIDA (2026-11-14) point 2: every error of the script and
    every missing datum give the complete CI. The step publishes one line it
    writes itself. It never copies the file of the classifier.
    """

    def _published(
        self,
        answer: bytes | None,
        status: int,
        base: str = "BASE",
        head: str = "BASE",
        seen: dict[str, str] | None = None,
        left: bytes | None = None,
    ) -> bytes:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            _git(repo, "init", "-q")
            _git(repo, "config", "user.email", "ocor-test@example.com")
            _git(repo, "config", "user.name", "OCOR Test")
            script = repo / "scripts/classify_pull_request_ci_route.py"
            script.parent.mkdir(parents=True)
            script.write_text(
                _ANSWERING.format(answer=None if answer is None else answer.hex(), status=status),
                encoding="utf-8",
            )
            commit = _commit_all(repo, "base")
            presented = {
                side: value.replace("BASE", commit).replace("UPPER", commit.upper()).replace("ABBREVIATED", commit[:12])
                for side, value in (("base", base), ("head", head))
            }
            if seen is not None:
                seen.update(presented)
            body = _step_run_body(WORKFLOWS[0].read_text(encoding="utf-8"), "Classify pull request CI route")
            output = repo / "github-output.txt"
            temp = repo / "runner-temp"
            temp.mkdir()
            if left is not None:
                # A file of the route that was there before the step ran.
                (temp / "ci-route.env").write_bytes(left)
            env = os.environ.copy()
            env.update(
                {
                    "GITHUB_OUTPUT": str(output),
                    "GIT_PAGER": "cat",
                    "OCOR_CI_BASE_SHA": presented["base"],
                    "OCOR_CI_HEAD_SHA": presented["head"],
                    "PAGER": "cat",
                    "RUNNER_TEMP": str(temp),
                }
            )
            proc = subprocess.run(["bash", "-c", body], check=False, capture_output=True, cwd=repo, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return output.read_bytes()

    def test_the_step_is_the_same_in_the_three_workflows_and_never_copies_the_answer(self) -> None:
        bodies = {
            _step_run_body(path.read_text(encoding="utf-8"), "Classify pull request CI route") for path in WORKFLOWS
        }
        self.assertEqual(1, len(bodies))
        body = bodies.pop()
        writes = [line.strip() for line in body.splitlines() if "GITHUB_OUTPUT" in line]
        self.assertEqual(["printf 'route=%s\\n' \"$route\" >> \"$GITHUB_OUTPUT\""], writes)
        assigned = sorted(line.strip() for line in body.splitlines() if line.strip().startswith("route="))
        self.assertEqual(["route=full", "route=state_only"], assigned)
        self.assertNotIn("cat ", body)
        self.assertNotIn("grep", body)

    def test_every_answer_but_the_one_whole_line_publishes_the_complete_ci(self) -> None:
        answers = route_answers()
        self.assertEqual(len(answers), len({name for name, _ in answers}))
        self.assertEqual(ROUTE_ANSWERS, len(answers))
        fast = 0
        for name, answer in answers:
            for status in (0, 1, 2):
                with self.subTest(answer=name, status=status):
                    expected = published_route(answer, status)
                    self.assertEqual(expected, self._published(answer, status))
                    fast += expected == _STATE_ONLY_ANSWER
        self.assertEqual(1, fast)

    def test_a_file_left_before_the_classifier_ran_is_not_its_answer(self) -> None:
        """The step removes the file of the route before the classifier runs: it reads only what that run wrote."""
        for status in (0, 1):
            with self.subTest(left="state-only", status=status):
                self.assertEqual(_FULL_ANSWER, self._published(None, status, left=_STATE_ONLY_ANSWER))
        with self.subTest(left="full", written="state-only"):
            self.assertEqual(_STATE_ONLY_ANSWER, self._published(_STATE_ONLY_ANSWER, 0, left=_FULL_ANSWER))
        with self.subTest(left="state-only", written="full"):
            self.assertEqual(_FULL_ANSWER, self._published(_FULL_ANSWER, 0, left=_STATE_ONLY_ANSWER))

    def test_a_commit_id_is_the_whole_value(self) -> None:
        self.assertEqual(_STATE_ONLY_ANSWER, self._published(_STATE_ONLY_ANSWER, 0))
        values = (
            ("the-commit", "BASE"),
            ("line-after", "BASE\nx"),
            ("line-before", "x\nBASE"),
            ("final-line-end", "BASE\n"),
            ("space-after", "BASE "),
            ("space-before", " BASE"),
            ("tab-after", "BASE\t"),
            ("no-break-space", "BASE\u00a0"),
            ("upper-case", "UPPER"),
            ("short", "a" * 39),
            ("long", "a" * 41),
            ("empty", ""),
            ("branch", "main"),
            ("option", "--all"),
            ("fullwidth-digits", "\uff11" * 40),
            ("abbreviated", "ABBREVIATED"),
        )
        self.assertEqual(COMMIT_ID_VALUES, len(values))
        for label, value in values:
            for side in ("base", "head"):
                with self.subTest(value=label, side=side):
                    observed, presented = self._published_for(_STATE_ONLY_ANSWER, 0, **{side: value})
                    whole = len(presented) == 40 and all(character in "0123456789abcdef" for character in presented)
                    self.assertEqual(_STATE_ONLY_ANSWER if whole else _FULL_ANSWER, observed)
                    self.assertEqual(label == "the-commit" or (label == "upper-case" and whole), whole)

    def _published_for(self, answer: bytes, status: int, **sides: str) -> tuple[bytes, str]:
        """The published line and the value the step received for the named side."""
        seen: dict[str, str] = {}
        observed = self._published(answer, status, seen=seen, **sides)
        (side,) = sides
        return observed, seen[side]


ROUTE_ANSWERS = 129
COMMIT_ID_VALUES = 16


class LiveStackMarkerTests(unittest.TestCase):
    def test_reports_tests_marker_selects_only_the_live_relay_cases(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "reports/tests/test_rem0032_relay_probe.py",
                "-m",
                "requires_live_stack",
                "--collect-only",
                "-q",
            ],
            check=False,
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        names = [
            line.strip()
            for line in proc.stdout.splitlines()
            if line.startswith("reports/tests/test_rem0032_relay_probe.py")
        ]
        self.assertEqual(
            names,
            [
                "reports/tests/test_rem0032_relay_probe.py::test_dead_relay_after_start_period_turns_unhealthy_within_bound",
                "reports/tests/test_rem0032_relay_probe.py::test_red_task_stage_probe_turns_relays_unhealthy_under_cpu_limit",
                "reports/tests/test_rem0032_relay_probe.py::test_green_probe_keeps_every_relay_healthy_under_cpu_limit",
            ],
        )
        other = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "reports/tests/test_rem0032_relay_probe.py::test_everything_else_is_identical_to_the_0049_task_stage",
                "-m",
                "requires_live_stack",
                "--collect-only",
                "-q",
            ],
            check=False,
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(other.returncode, 5, other.stdout + other.stderr)


_FAKE_GIT = """#!/usr/bin/env python3
import os
import sys

argv = sys.argv[1:]
if argv[:1] == ["-C"]:
    argv = argv[2:]
command = argv[0] if argv else ""
if command == "rev-parse":
    sys.stdout.buffer.write(b"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\\n")
    raise SystemExit(0)
if command == "merge-base":
    sys.stdout.buffer.write(b"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\\n")
    raise SystemExit(0)
if command == "show":
    sys.stdout.buffer.write(
        b"# Decision\\n\\n## Opzioni\\n\\n1. **Titolo.** testo\\n\\n"
        b"## Raccomandazione\\n\\nNessuna.\\n"
    )
    raise SystemExit(0)
if command != "diff":
    sys.stderr.buffer.write(b"unexpected\\n")
    raise SystemExit(99)
path = os.environ.get(
    "OCOR_FAKE_PATH", "reports/development/ITERATION_LOG.md"
).encode()
status = os.environ.get("OCOR_FAKE_STATUS", "M").encode()
raw_status = os.environ.get("OCOR_FAKE_RAW_STATUS", "M").encode()
if "--raw" in argv:
    meta = os.environ.get(
        "OCOR_FAKE_RAW_META", ":100644 100644 " + "a" * 40 + " " + "b" * 40
    ).encode() + b" " + raw_status
    sys.stdout.buffer.write(meta + b"\\0" + path + b"\\0")
    raise SystemExit(0)
if "--name-status" in argv:
    spec = os.environ.get("OCOR_FAKE_RECORDS")
    if spec:
        parts = spec.split("|")
        if len(parts) % 2:
            raise SystemExit(98)
        blob = b""
        for index in range(0, len(parts), 2):
            blob += parts[index].encode() + b"\\0" + parts[index + 1].encode() + b"\\0"
        sys.stdout.buffer.write(blob)
    else:
        sys.stdout.buffer.write(status + b"\\0" + path + b"\\0")
    raise SystemExit(0)
if "--numstat" in argv:
    counters = os.environ.get("OCOR_FAKE_NUMSTAT", "1\\t1").encode()
    sys.stdout.buffer.write(counters + b"\\t" + path + b"\\0")
    raise SystemExit(0)
sys.stderr.buffer.write(b"unexpected diff\\n")
raise SystemExit(99)
"""


class RepairCycle3Tests(unittest.TestCase):
    """VF-001 and VF-002 of OCOR-DEV-REM-0066-ffc6dbfb55dc-2.

    Option 1 of REM-0066-CYCLE2-NO-GO-REFORMULATION. The fast path is the
    classifier CLI and scripts/validate_decision_request_format.py. A binary
    numstat stays on full CI. These tests do not start the stack.
    """

    def _classified(self, **env: str) -> dict[str, Any]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bindir = root / "bin"
            bindir.mkdir()
            fake = bindir / "git"
            fake.write_text(_FAKE_GIT, encoding="utf-8")
            fake.chmod(0o755)
            saved_path = os.environ.get("PATH", "")
            saved = {key: os.environ.get(key) for key in env}
            os.environ["PATH"] = f"{bindir}{os.pathsep}{saved_path}"
            for key, value in env.items():
                os.environ[key] = value
            try:
                return _classify(root, "BASE", "HEAD")
            finally:
                os.environ["PATH"] = saved_path
                for key, value in saved.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

    def _format_with_git(self, **env: str) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bindir = root / "bin"
            bindir.mkdir()
            fake = bindir / "git"
            fake.write_text(_FAKE_GIT, encoding="utf-8")
            fake.chmod(0o755)
            saved_path = os.environ.get("PATH", "")
            saved = {key: os.environ.get(key) for key in env}
            os.environ["PATH"] = f"{bindir}{os.pathsep}{saved_path}"
            for key, value in env.items():
                os.environ[key] = value
            try:
                return _format_payload("--root", str(root), "--base", "BASE", "--head", "HEAD")
            finally:
                os.environ["PATH"] = saved_path
                for key, value in saved.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

    def test_direct_options_and_one_question_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "REQUEST.md"
            target.write_text(_VALID_DIRECT, encoding="utf-8")
            direct, direct_payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
            self.assertEqual(direct.returncode, 0, direct.stderr + direct.stdout)
            self.assertEqual(direct_payload["reason"], "ok")
            target.write_text(
                "# Decision\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\n",
                encoding="utf-8",
            )
            single, single_payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
            self.assertEqual(single.returncode, 0, single.stderr + single.stdout)
            self.assertEqual(single_payload["reason"], "ok")

    def test_integer_numstat_stays_state_only_and_binary_stays_full(self) -> None:
        integers = self._classified(OCOR_FAKE_NUMSTAT="3\t4")
        self.assertEqual(integers["route"], "state_only")
        self.assertEqual(integers["reason"], "state_files")
        binary = self._classified(OCOR_FAKE_NUMSTAT="-\t-")
        self.assertEqual(binary["route"], "full")
        self.assertEqual(binary["reason"], "binary")
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            (repo / STATE_FILES[0]).write_text("changed\n", encoding="utf-8")
            head = _commit_all(repo, "state")
            live = _classify(repo, base, head)
            self.assertEqual(live["route"], "state_only")
            self.assertEqual(live["reason"], "state_files")

    def test_empty_non_numeric_and_single_dash_counters_select_full(self) -> None:
        cases = {
            "empty": "\t1",
            "non_numeric": "xx\t1",
            "single_dash": "-\t1",
            "sign": "-1\t1",
        }
        for name, counters in cases.items():
            with self.subTest(name=name):
                result = self._classified(OCOR_FAKE_NUMSTAT=counters)
                self.assertEqual(result["route"], "full")
                self.assertEqual(result["reason"], "git_error")

    def test_unreadable_status_selects_full_and_is_not_ok(self) -> None:
        for status in ("MM", "Z"):
            with self.subTest(status=status):
                result = self._classified(
                    OCOR_FAKE_STATUS=status,
                    OCOR_FAKE_RAW_STATUS=status,
                )
                self.assertEqual(result["route"], "full")
                self.assertEqual(result["reason"], "git_error")
                proc, payload = self._format_with_git(OCOR_FAKE_STATUS=status)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(payload["reason"], "git_error")
                self.assertNotEqual(payload["reason"], "ok")

    def test_unreadable_status_before_a_real_file_is_not_ok(self) -> None:
        spec = "MM|README.md|M|reports/development/decision_requests/NEW.md"
        proc, payload = self._format_with_git(OCOR_FAKE_RECORDS=spec)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["reason"], "git_error")
        kept = "M|README.md|A|reports/development/decision_requests/NEW.md"
        ok, ok_payload = self._format_with_git(OCOR_FAKE_RECORDS=kept)
        self.assertEqual(ok.returncode, 0, ok.stderr + ok.stdout)
        self.assertEqual(ok_payload["reason"], "ok")
        self.assertEqual(
            ok_payload["checked"],
            ["reports/development/decision_requests/NEW.md"],
        )

    def test_option_only_inside_a_fence_fails(self) -> None:
        body = (
            "# Decision\n\n"
            "## Opzioni\n\n"
            "```\n"
            "1. **Titolo.** testo\n"
            "```\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "REQUEST.md").write_text(body, encoding="utf-8")
            proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["reason"], "option_only_in_fence")

    def _format_file(
        self, body: str
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "REQUEST.md").write_text(body, encoding="utf-8")
            return _format_payload("--root", str(root), "--path", "REQUEST.md")

    def test_attached_info_string_hides_the_only_option(self) -> None:
        """An info string glued to the marker still hides the only option."""
        openers = {
            "markdown": "```markdown",
            "python": "```python",
            "four_backtick_json": "````json",
            "tilde_markdown": "~~~markdown",
            "indented_markdown": "  ```markdown",
        }
        for name, opener in openers.items():
            with self.subTest(name=name):
                body = (
                    "# Decision\n\n"
                    "## Opzioni\n\n"
                    f"{opener}\n"
                    "1. **Titolo.** testo\n"
                )
                proc, payload = self._format_file(body)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(payload["reason"], "option_only_in_fence")
                self.assertNotEqual(payload["reason"], "ok")

    def test_space_separated_info_string_still_hides_the_only_option(self) -> None:
        body = (
            "# Decision\n\n"
            "## Opzioni\n\n"
            "``` markdown\n"
            "1. **Titolo.** testo\n"
            "```\n"
        )
        proc, payload = self._format_file(body)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(payload["reason"], "option_only_in_fence")
        self.assertNotEqual(payload["reason"], "ok")

    def test_option_outside_a_closed_language_fence_exits_zero(self) -> None:
        body = (
            "# Decision\n\n"
            "## Opzioni\n\n"
            "```markdown\n"
            "nota interna\n"
            "```\n\n"
            "1. **Titolo.** testo\n\n"
            "## Raccomandazione\n\n"
            "Nessuna.\n"
        )
        proc, payload = self._format_file(body)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(payload["reason"], "ok")

    def test_two_marker_prefix_does_not_hide_an_outside_option(self) -> None:
        for opener in ("``markdown", "~~markdown"):
            with self.subTest(opener=opener):
                body = (
                    "# Decision\n\n"
                    "## Opzioni\n\n"
                    f"{opener}\n"
                    "1. **Titolo.** testo\n"
                )
                proc, payload = self._format_file(body)
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                self.assertEqual(payload["reason"], "ok")

    def test_repeated_question_letter_fails(self) -> None:
        body = (
            "# Decision\n\n"
            "### Opzioni del quesito A\n\n"
            "A1. **Prima.** testo\n\n"
            "### Opzioni del quesito A\n\n"
            "A1. **Seconda.** testo\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "REQUEST.md").write_text(body, encoding="utf-8")
            proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["reason"], "repeated_question")

    def test_repeated_identifier_fails(self) -> None:
        body = (
            "# Decision\n\n"
            "## Opzioni\n\n"
            "1. **Prima.** testo\n\n"
            "## Nota\n\n"
            "Nessuna.\n\n"
            "## Opzioni\n\n"
            "1. **Seconda.** testo\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "REQUEST.md").write_text(body, encoding="utf-8")
            proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["reason"], "repeated_identifier")


# --- raw records of git diff: the grammar the classifier reads ------------------------------

_GIT_MODES = ("000000", "100644", "100755", "120000", "160000")
_NULL_OID = "0" * 40
_MODE_CLASS = (
    *_GIT_MODES,
    "777777",
    "040000",
    "100600",
    "10064",
    "1006444",
    "\uff11\uff10\uff10\uff16\uff14\uff14",
    "10064a",
    "",
)
_OID_CLASS = (
    "a" * 40,
    "b" * 40,
    _NULL_OID,
    "a",
    "a" * 39,
    "a" * 41,
    "a" * 64,
    "A" * 40,
    "g" * 40,
    "",
    "\uff41" * 40,
    "a" * 39 + "\u0661",
)
_STATE_LOG = "reports/development/ITERATION_LOG.md"


def _raw_reference(old_mode: str, new_mode: str, old_oid: str, new_oid: str, status: str) -> str | None:
    """The reason the contract gives one raw record of a state file. None is ``state_only``.

    Written from the format of ``git diff --raw --no-abbrev``: two modes of the
    closed list, two object ids of 40 lowercase hexadecimal characters and a
    status. An addition has nothing on the left. A modification has something
    on both sides, and the two sides differ.
    """
    hexadecimal = set("0123456789abcdef")
    if old_mode not in _GIT_MODES or new_mode not in _GIT_MODES:
        return "git_error"
    for oid in (old_oid, new_oid):
        if len(oid) != 40 or not set(oid) <= hexadecimal:
            return "git_error"
    if status == "A":
        if (old_mode, old_oid) != ("000000", _NULL_OID) or new_mode == "000000" or new_oid == _NULL_OID:
            return "git_error"
    else:
        if "000000" in (old_mode, new_mode) or _NULL_OID in (old_oid, new_oid):
            return "git_error"
        if (old_mode, old_oid) == (new_mode, new_oid):
            return "git_error"
    if "160000" in (old_mode, new_mode):
        return "submodule"
    if "120000" in (old_mode, new_mode):
        return "symlink"
    if status == "M" and old_mode != new_mode:
        return "mode_change"
    return None


def _responder(meta: str, status: str = "M", raw_status: str | None = None) -> Any:
    """A Git that answers the three views of one changed state file."""

    def answer(_root: Path, args: Any) -> bytes | None:
        arguments = list(args)
        path = _STATE_LOG.encode()
        if arguments[0] == "rev-parse":
            return b"b" * 40 + b"\n"
        if arguments[0] == "merge-base":
            return b"a" * 40 + b"\n"
        if "--raw" in arguments:
            return f"{meta} {status if raw_status is None else raw_status}".encode() + b"\0" + path + b"\0"
        if "--name-status" in arguments:
            return status.encode() + b"\0" + path + b"\0"
        if "--numstat" in arguments:
            return b"1\t1\t" + path + b"\0"
        return None

    return answer


class RawDiffGrammarTests(unittest.TestCase):
    """CI-STATO-RAPIDA point 2: missing or malformed Git data select the full CI."""

    def setUp(self) -> None:
        self.module = _load(CLASSIFIER, "classify_pull_request_ci_route_raw")

    def _decide(self, meta: str, status: str = "M", raw_status: str | None = None) -> tuple[str, str]:
        with mock.patch.object(self.module, "_git_bytes", _responder(meta, status, raw_status)):
            payload = self.module.decide(Path("."), "BASE", "HEAD")
        return payload["route"], payload["reason"]

    def test_the_route_of_every_raw_record_is_the_one_of_the_reference(self) -> None:
        """SELF-CHECK-ORACOLO: the product of modes, object ids and status against the reference."""
        mismatches: list[str] = []
        cases = 0
        state_only = 0
        for old_mode, new_mode, old_oid, new_oid, status in itertools.product(
            _MODE_CLASS, _MODE_CLASS, _OID_CLASS, _OID_CLASS, ("A", "M")
        ):
            cases += 1
            reason = _raw_reference(old_mode, new_mode, old_oid, new_oid, status)
            wanted = ("state_only", "state_files") if reason is None else ("full", reason)
            state_only += reason is None
            actual = self._decide(f":{old_mode} {new_mode} {old_oid} {new_oid}", status)
            if actual != wanted and len(mismatches) < 20:
                mismatches.append(f"{old_mode!r} {new_mode!r} {old_oid!r} {new_oid!r} {status}: {actual} for {wanted}")
        self.assertEqual([], mismatches)
        self.assertEqual(len(_MODE_CLASS) ** 2 * len(_OID_CLASS) ** 2 * 2, cases)
        self.assertEqual(48672, cases)
        # A: two modes and one id. M: two equal modes, the two ordered pairs of different ids.
        self.assertEqual(2 * 2 + 2 * 2, state_only)

    def test_truncated_object_ids_and_impossible_modes_select_the_full_ci(self) -> None:
        good = ":100644 100644 " + "a" * 40 + " " + "b" * 40
        self.assertEqual(("state_only", "state_files"), self._decide(good))
        self.assertEqual(("state_only", "state_files"), self._decide(":000000 100644 " + _NULL_OID + " " + "b" * 40, "A"))
        cases = {
            "object ids of one character": ":100644 100644 a b",
            "left object id of 39 characters": ":100644 100644 " + "a" * 39 + " " + "b" * 40,
            "right object id of 41 characters": ":100644 100644 " + "a" * 40 + " " + "b" * 41,
            "object ids of another hash": ":100644 100644 " + "a" * 64 + " " + "b" * 64,
            "object id in upper case": ":100644 100644 " + "A" * 40 + " " + "b" * 40,
            "modes that Git does not write": ":777777 777777 " + "a" * 40 + " " + "b" * 40,
            "mode of a tree": ":040000 040000 " + "a" * 40 + " " + "b" * 40,
            "mode in other digits": ":\uff11\uff10\uff10\uff16\uff14\uff14 100644 " + "a" * 40 + " " + "b" * 40,
            "modification from nothing": ":000000 100644 " + _NULL_OID + " " + "b" * 40,
            "modification to nothing": ":100644 000000 " + "a" * 40 + " " + _NULL_OID,
            "modification that changes nothing": ":100644 100644 " + "a" * 40 + " " + "a" * 40,
            "two spaces between the modes": ":100644  100644 " + "a" * 40 + " " + "b" * 40,
            "no colon": "100644 100644 " + "a" * 40 + " " + "b" * 40,
            "a field too many": ":100644 100644 " + "a" * 40 + " " + "b" * 40 + " " + "c" * 40,
        }
        for label, meta in cases.items():
            with self.subTest(label=label):
                self.assertEqual(("full", "git_error"), self._decide(meta))
        with self.subTest(label="addition over an existing file"):
            self.assertEqual(("full", "git_error"), self._decide(":100644 100644 " + "a" * 40 + " " + "b" * 40, "A"))
        for raw_status in ("m", "MM", "M100", "A5", "", "\u039c", "R", "R1000", "C"):
            with self.subTest(raw_status=raw_status):
                self.assertEqual(("full", "git_error"), self._decide(good, "M", raw_status))
        # The status of the raw view is read alone too, before the views are compared.
        record = good.encode() + b" %s\0" + _STATE_LOG.encode() + b"\0"
        self.assertEqual(1, len(self.module._parse_raw(record % b"M")))
        for token in (b"M100", b"A5", b"Z", b"MM", b"m", b"M ", b"R1000", b""):
            with self.subTest(token=token):
                self.assertIsNone(self.module._parse_raw(record % token))

    def test_the_command_line_reads_the_same_grammar(self) -> None:
        """The two probes of the review on the entry point the workflows call."""
        helper = RepairCycle3Tests()
        good = helper._classified()
        self.assertEqual(("state_only", "state_files"), (good["route"], good["reason"]))
        for label, meta in (
            ("object ids of one character", ":100644 100644 a b"),
            ("modes that Git does not write", ":777777 777777 " + "a" * 40 + " " + "b" * 40),
        ):
            with self.subTest(label=label):
                result = helper._classified(OCOR_FAKE_RAW_META=meta)
                self.assertEqual(("full", "git_error"), (result["route"], result["reason"]))

    def test_real_git_records_are_read(self) -> None:
        """Positive control on the real Git: an addition, a modification and a mode change."""
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            base = _init_repo(repo)
            (repo / STATE_FILES[0]).write_text("changed\n", encoding="utf-8")
            (repo / STATE_FILES[3]).unlink()
            removed = _commit_all(repo, "one state file removed, one changed")
            self.assertEqual("deletion", _classify(repo, base, removed)["reason"])
            (repo / STATE_FILES[3]).write_text("again\n", encoding="utf-8")
            added = _commit_all(repo, "state file added again")
            result = _classify(repo, removed, added)
            self.assertEqual(("state_only", "state_files"), (result["route"], result["reason"]))
            (repo / STATE_FILES[1]).chmod(0o755)
            mode = _commit_all(repo, "mode")
            self.assertEqual("mode_change", _classify(repo, added, mode)["reason"])


class GitProcessFailureTests(unittest.TestCase):
    """A Git that does not start is a Git that fails: the full CI, a failed format check."""

    FAILURES = (FileNotFoundError("git"), PermissionError("git"), OSError("git"), ValueError("embedded null byte"), subprocess.SubprocessError("git"))

    def test_classifier_selects_the_full_ci(self) -> None:
        module = _load(CLASSIFIER, "classify_pull_request_ci_route_process")
        for failure in self.FAILURES:
            with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                payload = module.decide(Path("."), "BASE", "HEAD")
                self.assertEqual(("full", "git_error"), (payload["route"], payload["reason"]))
                self.assertIsNone(module.entries_from_git(Path("."), "BASE", "HEAD"))
        payload = module.decide(Path("."), "BASE\0", "HEAD")
        self.assertEqual(("full", "git_error"), (payload["route"], payload["reason"]))

    def test_format_check_fails_with_git_error(self) -> None:
        module = _load(FORMAT, "validate_decision_request_format_process")
        for failure in self.FAILURES:
            with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = module.check_diff(Path("."), "BASE", "HEAD")
                self.assertEqual((1, "git_error"), (code, json.loads(output.getvalue())["reason"]))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = module.check_diff(Path("."), "BASE\0", "HEAD")
        self.assertEqual((1, "git_error"), (code, json.loads(output.getvalue())["reason"]))


_STATUS_RECORD = re.compile(
    rb"(?:[AMDTUXB]\x00[^\x00]+\x00|[RC][0-9]{1,3}\x00[^\x00]+\x00[^\x00]+\x00)"
)
_REQUESTS = "reports/development/decision_requests/"


def name_status_reference(raw: bytes) -> list[str] | None:
    """The decision requests a ``git diff --name-status -z`` output names, or None.

    Written as one expression for a record: a status and one name, or a
    rename or copy status and two names, every field followed by NUL and no
    name empty. Anything else is not the output of Git.
    """
    found: set[str] = set()
    position = 0
    while position < len(raw):
        record = _STATUS_RECORD.match(raw, position)
        if record is None:
            return None
        position = record.end()
        try:
            fields = [field.decode("utf-8") for field in record.group(0)[:-1].split(b"\0")]
        except UnicodeDecodeError:
            return None
        status, path = fields[0], fields[-1]
        name = path[len(_REQUESTS):]
        direct = path.startswith(_REQUESTS) and "/" not in name and name.endswith(".md") and name != ".md"
        if status[0] in "AMRCT" and direct:
            found.add(path)
    return sorted(found)


class NameStatusRecordTests(unittest.TestCase):
    """A record of Git with an empty name is not a record: the format check answers ``git_error``."""

    PIECES = (
        b"M\0" + _REQUESTS.encode() + b"ONE.md\0",
        b"A\0" + _REQUESTS.encode() + b"TWO.md\0",
        b"D\0" + _REQUESTS.encode() + b"GONE.md\0",
        b"M\0scripts/other.py\0",
        b"R100\0old.md\0" + _REQUESTS.encode() + b"MOVED.md\0",
        b"C75\0" + _REQUESTS.encode() + b"ONE.md\0copy.md\0",
        b"M\0\0",
        b"A\0\0",
        b"R100\0x\0\0",
        b"R100\0\0y\0",
        b"M\0x",
        b"\0",
        b"M\0\xff.md\0",
        b"Z\0x\0",
    )

    def _answer(self, module: Any, raw: bytes) -> list[str] | None:
        with mock.patch.object(module, "_git_bytes", lambda root, args: raw):
            answer = module._changed_decision_requests(Path("."), "a" * 40, "b" * 40)
        return None if answer is None else list(answer)

    def test_reader_is_the_reference_on_every_sequence_of_the_records(self) -> None:
        module = _load(FORMAT, "validate_decision_request_format_records")
        cases = 0
        read = 0
        for size in (1, 2, 3):
            for chosen in itertools.product(self.PIECES, repeat=size):
                raw = b"".join(chosen)
                wanted = name_status_reference(raw)
                self.assertEqual(wanted, self._answer(module, raw), raw)
                cases += 1
                read += wanted is not None
        # Six pieces are one record. A cut record followed by a lone NUL is one record too:
        # one more sequence of two pieces and twelve more of three.
        self.assertEqual((14 + 196 + 2744, 6 + 37 + 228), (cases, read))
        self.assertEqual([], self._answer(module, b""))

    def test_an_empty_name_is_a_git_error_of_the_command(self) -> None:
        module = _load(FORMAT, "validate_decision_request_format_empty_name")
        sha = "a" * 40
        for raw in (b"M\0\0", b"A\0\0", b"R100\0x\0\0", b"R100\0\0y\0", b"M\0x"):
            with self.subTest(stdout=raw):
                self.assertIsNone(self._answer(module, raw))
                output = io.StringIO()
                with (
                    mock.patch.object(module, "_rev_parse", lambda root, rev: sha),
                    mock.patch.object(module, "_unique_merge_base", lambda root, base, head: sha),
                    mock.patch.object(module, "_git_bytes", lambda root, args, raw=raw: raw),
                    contextlib.redirect_stdout(output),
                ):
                    code = module.check_diff(Path("."), "BASE", "HEAD")
                self.assertEqual((1, {"checked": [], "path": "", "reason": "git_error"}), (code, json.loads(output.getvalue())))


class GitTimeLimitTests(unittest.TestCase):
    """A Git that starts and says nothing is a Git that fails: the limit of every command."""

    MODULES = ((CLASSIFIER, "classify_pull_request_ci_route_limit"), (FORMAT, "validate_decision_request_format_limit"))

    def test_every_git_command_has_a_limit_of_time(self) -> None:
        for path, name in self.MODULES:
            module = _load(path, name)
            limits: list[object] = []
            real = subprocess.run

            def recording(command: list[str], limits: list[object] = limits, **options: Any) -> Any:
                limits.append(options.get("timeout"))
                return real(command, **options)

            with self.subTest(module=name):
                with mock.patch.object(subprocess, "run", recording):
                    self.assertIsNotNone(module._git_bytes(ROOT, ["rev-parse", "--verify", "HEAD"]))
                self.assertEqual([120], limits)
                self.assertEqual(120, module.GIT_TIMEOUT_SECONDS)
                expired = subprocess.TimeoutExpired(["git"], 120)
                with mock.patch.object(subprocess, "run", side_effect=expired):
                    self.assertIsNone(module._git_bytes(ROOT, ["rev-parse", "--verify", "HEAD"]))

    def test_a_git_that_does_not_answer_is_a_git_that_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            silent = Path(temporary) / "bin"
            silent.mkdir()
            fake = silent / "git"
            fake.write_text("#!/bin/sh\nsleep 4\nexit 0\n", encoding="utf-8")
            fake.chmod(0o755)
            path = f"{silent}{os.pathsep}{os.environ['PATH']}"
            classifier = _load(CLASSIFIER, "classify_pull_request_ci_route_silent")
            started = time.monotonic()
            with mock.patch.dict(os.environ, {"PATH": path}), mock.patch.object(classifier, "GIT_TIMEOUT_SECONDS", 0.5, create=True):
                payload = classifier.decide(Path("."), "BASE", "HEAD")
            self.assertEqual(("full", "git_error"), (payload["route"], payload["reason"]))
            self.assertLess(time.monotonic() - started, 3.0)
            checker = _load(FORMAT, "validate_decision_request_format_silent")
            output = io.StringIO()
            started = time.monotonic()
            with (
                mock.patch.dict(os.environ, {"PATH": path}),
                mock.patch.object(checker, "GIT_TIMEOUT_SECONDS", 0.5, create=True),
                contextlib.redirect_stdout(output),
            ):
                code = checker.check_diff(Path("."), "BASE", "HEAD")
            self.assertEqual((1, "git_error"), (code, json.loads(output.getvalue())["reason"]))
            self.assertLess(time.monotonic() - started, 3.0)


# --- decision requests: physical lines and the end of the options section -------------------

_GREP_PATTERN = r"^[A-Z]?[0-9]{1,2}\. \*\*"
# Every character Python reads as a line boundary and grep does not.
_OTHER_BOUNDARIES = ("\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")


def _grep_count(path: Path) -> int:
    """The count of the command DR-FORMATO-OPZIONI (2026-11-12) prescribes."""
    done = subprocess.run(
        ["grep", "-cE", _GREP_PATTERN, str(path)],
        check=False,
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    if done.returncode not in (0, 1):
        raise AssertionError(done.stderr)
    return int(done.stdout.strip())


def _physical_count(raw: bytes) -> int:
    """The same count on the bytes, line feed by line feed, without grep."""
    pattern = re.compile(_GREP_PATTERN.encode())
    return sum(1 for line in raw.split(b"\n") if pattern.match(line))


def _numbered_entry(line: str) -> tuple[str, str, str, str] | None:
    """Letter, digits, closing mark and rest of a numbered entry at the start of a line, read character by character."""
    position = 1 if line[:1] in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" and line[:1] != "" else 0
    end = position
    while end < len(line) and line[end] in "0123456789":
        end += 1
    if end == position or end >= len(line) or line[end] not in ".)":
        return None
    rest = line[end + 1 :]
    if rest and rest[0] not in " \t":
        return None
    return line[:position], line[position:end], line[end], rest


def section_reference(lines: list[str]) -> bool:
    """True when the lines of one options section are the options 1 to n and no other numbered entry.

    An option is ``<n>. **<title>** <text>`` with one or two digits and a
    title that holds a letter or a digit. The title runs to the last ``**``.
    """
    numbers: list[int] = []
    for line in lines:
        entry = _numbered_entry(line)
        if entry is None:
            continue
        letter, digits, mark, rest = entry
        if letter or len(digits) > 2 or mark != "." or not rest.startswith(" **"):
            return False
        inside = rest[3:]
        closing = inside.rfind("**")
        if closing <= 0 or not any(character.isalnum() for character in inside[:closing]):
            return False
        numbers.append(int(digits))
    return bool(numbers) and numbers == list(range(1, len(numbers) + 1))


FORMAT_SECTIONS = 13 + 13**2 + 13**3 + 13**4
FORMAT_SECTIONS_ACCEPTED = 219


class DecisionRequestLineTests(unittest.TestCase):
    """DR-FORMATO-OPZIONI point 2: the options are the lines the prescribed grep counts."""

    def _reason(self, root: Path, body: str) -> tuple[str, int]:
        target = root / "REQUEST.md"
        raw = body.encode("utf-8")
        target.write_bytes(raw)
        proc, payload = _format_payload("--root", str(root), "--path", "REQUEST.md")
        self.assertEqual(proc.returncode == 0, payload["reason"] == "ok")
        counted = _grep_count(target)
        self.assertEqual(_physical_count(raw), counted, body)
        return str(payload["reason"]), counted

    def test_a_line_ends_at_a_line_feed_as_for_the_prescribed_grep(self) -> None:
        template = "# Decision{0}{0}## Opzioni{0}{0}1. **Prima.** testo{0}2. **Seconda.** testo{0}{0}## Raccomandazione{0}{0}Nessuna.{0}"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for boundary in ("\n", "\r\n"):
                with self.subTest(document=repr(boundary)):
                    self.assertEqual(("ok", 2), self._reason(root, template.format(boundary)))
            for boundary in _OTHER_BOUNDARIES:
                with self.subTest(document=repr(boundary)):
                    reason, counted = self._reason(root, template.format(boundary))
                    self.assertEqual(0, counted)
                    self.assertEqual("no_options_heading", reason)
                with self.subTest(heading_and_option_on_one_line=repr(boundary)):
                    reason, counted = self._reason(root, f"# Decision\n\n## Opzioni{boundary}1. **Schema.** testo\n")
                    self.assertEqual(0, counted)
                    self.assertEqual("no_options_heading", reason)
                with self.subTest(text_after_the_boundary_is_not_an_option=repr(boundary)):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **Titolo.** testo\nnota{boundary}3. **Terza.** testo\n")
                    self.assertEqual(("ok", 1), self._reason(root, body))
                with self.subTest(two_options_on_one_line=repr(boundary)):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **Titolo.** testo{boundary}2. **Seconda.** testo\n")
                    self.assertEqual(("ok", 1), self._reason(root, body))
                with self.subTest(option_hidden_before_the_heading=repr(boundary)):
                    body = _VALID_DIRECT.replace("# Decision\n", f"# Decision{boundary}9. **Fuori.** testo\n")
                    self.assertEqual(("ok", 1), self._reason(root, body))
                with self.subTest(heading_broken_by=repr(boundary)):
                    body = _VALID_DIRECT.replace("## Opzioni\n", f"## Opz{boundary}ioni\n")
                    self.assertEqual(("no_options_heading", 1), self._reason(root, body))
                with self.subTest(option_number_broken_by=repr(boundary)):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1{boundary}. **Titolo.** testo\n")
                    self.assertEqual(("empty_options", 0), self._reason(root, body))

    def test_ok_means_the_count_of_the_prescribed_grep(self) -> None:
        """Property over generated documents, fences included: ok only when every counted line is an accepted option."""
        blocks = (
            "## Opzioni\n",
            "### Opzioni del quesito A\n",
            "1. **Uno.** testo\n",
            "2. **Due.** testo\n",
            "A1. **Uno.** testo\n",
            "# Altro documento\n",
            "## Raccomandazione\n",
            "testo\n",
            "```\n",
        )
        module = _load(FORMAT, "validate_decision_request_format_property")
        pattern = re.compile(_GREP_PATTERN)
        accepted = 0
        documents = 0
        with_fence = 0
        for size in (2, 3, 4):
            for chosen in itertools.product(blocks, repeat=size):
                documents += 1
                body = "# Decision\n" + "".join(chosen)
                lines = body.split("\n")
                counted = sum(1 for line in lines if pattern.match(line))
                reason = module.validate_text(body)
                if reason != "ok":
                    continue
                accepted += 1
                # Reference: the options stand in one section, numbered from 1, before the next title of level 1 or 2.
                # A fence hides its lines up to its closer or to the end: a title there is no title,
                # and a line the grep counts there is not an option, so the document is not ok.
                self.assertGreater(counted, 0, body)
                section: list[str] = []
                inside = False
                fenced = False
                for line in lines:
                    if line == "```":
                        fenced = not fenced
                    elif pattern.match(line):
                        self.assertFalse(fenced, body)
                        self.assertTrue(inside, body)
                        section.append(line)
                    elif fenced:
                        continue
                    elif line in ("## Opzioni", "### Opzioni del quesito A"):
                        inside = True
                    elif line.startswith("# ") or line.startswith("## "):
                        inside = False
                self.assertEqual(counted, len(section), body)
                with_fence += "```\n" in chosen
        self.assertEqual((7371, 137, 34), (documents, accepted, with_fence))

    def test_the_title_of_an_option_holds_a_letter_or_a_digit(self) -> None:
        """DR-FORMATO-OPZIONI points 1 and 2: ``1. **Titolo.** testo``. Blanks are no title."""
        blank_titles = {
            "three spaces": "   ",
            "one space": " ",
            "tab": "\t",
            "no-break space": " ",
            "ideographic space": "　",
            "zero width space": "​",
            "full stop": ".",
            "dash": "—",
            "asterisk": "*",
            "punctuation and spaces": " . - ",
        }
        titles = {"word": "Titolo.", "digit": "7.", "letter that is not ASCII": "è.", "one letter": "a"}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for label, title in titles.items():
                with self.subTest(title=label):
                    body = _VALID_DIRECT.replace("**Titolo.**", f"**{title}**")
                    self.assertEqual(("ok", 1), self._reason(root, body))
            for label, title in blank_titles.items():
                with self.subTest(blank_title=label, place="the only option"):
                    body = _VALID_DIRECT.replace("**Titolo.**", f"**{title}**")
                    self.assertEqual(("plain_list", 1), self._reason(root, body))
                with self.subTest(blank_title=label, place="after an option"):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **Titolo.** testo\n2. **{title}** testo\n")
                    self.assertEqual(("plain_list", 2), self._reason(root, body))
                with self.subTest(blank_title=label, place="before an option"):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **{title}** testo\n2. **Titolo.** testo\n")
                    self.assertEqual(("plain_list", 2), self._reason(root, body))
                with self.subTest(blank_title=label, place="under a question"):
                    body = f"# Decision\n\n### Opzioni del quesito A\n\nA1. **{title}** testo\n\n## Raccomandazione\n"
                    self.assertEqual(("plain_list", 1), self._reason(root, body))

    def test_no_other_numbered_list_stands_in_the_options_section(self) -> None:
        """A numbered entry of the section that is not an option, with any number of digits."""
        entries = {
            "three digits": "100. Voce semplice",
            "three digits and a title": "100. **Titolo.** testo",
            "four digits": "1000. Voce",
            "nine digits": "123456789. Voce",
            "leading zeros": "007. Voce",
            "letter and three digits": "A100. Voce",
            "closing parenthesis": "2) Voce",
            "parenthesis and three digits": "100) Voce",
            "tab after the label": "2.\tVoce",
            "label alone": "2.",
            "label and one space": "2. ",
            "one digit, plain": "2. Voce semplice",
            "two digits, plain": "10. Voce semplice",
        }
        texts = {
            "decimal number": "1.5 metri",
            "no blank after the label": "2.Voce",
            "label after a letter that is not capital": "v2. Voce",
            "indented entry": "   100. Voce di un elenco interno",
            "minus sign": "-1. Voce",
            "digit that is not ASCII": "１. Voce",
            "label inside the line": "vedi 100. Voce",
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for label, line in entries.items():
                counted = 1 + bool(re.match(_GREP_PATTERN, line))
                with self.subTest(entry=label, place="after the option"):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **Titolo.** testo\n{line}\n")
                    self.assertEqual(("plain_list", counted), self._reason(root, body))
                with self.subTest(entry=label, place="before the option"):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"{line}\n1. **Titolo.** testo\n")
                    self.assertEqual(("plain_list", counted), self._reason(root, body))
                with self.subTest(entry=label, place="outside the section"):
                    # Before the heading and after the next title the entry is text, unless the grep counts it.
                    body = _VALID_DIRECT.replace("# Decision\n", f"# Decision\n\n{line}\n") + f"\n{line}\n"
                    wanted = "ok" if counted == 1 else "option_outside_heading"
                    self.assertEqual((wanted, 1 + 2 * (counted - 1)), self._reason(root, body))
            for label, line in texts.items():
                with self.subTest(text=label):
                    body = _VALID_DIRECT.replace("1. **Titolo.** testo\n", f"1. **Titolo.** testo\n{line}\n")
                    self.assertEqual(("ok", 1), self._reason(root, body))

    def test_ok_is_the_reference_on_generated_sections(self) -> None:
        """SELF-CHECK-ORACOLO (2026-11-14): every sequence of the line classes against a reference written on the characters."""
        module = _load(FORMAT, "validate_decision_request_format_sections")
        pieces = (
            "1. **Uno.** testo",
            "2. **Due.** testo",
            "3. **Tre.** testo",
            "1. **   ** testo",
            "2. **.** testo",
            "100. Voce",
            "100. **Cento.** testo",
            "2) Voce",
            "2. Voce",
            "2.",
            "1.5 metri",
            "testo",
            "",
        )
        documents = 0
        accepted = 0
        for size in (1, 2, 3, 4):
            for chosen in itertools.product(pieces, repeat=size):
                documents += 1
                body = "# Decision\n\n## Opzioni\n\n" + "\n".join(chosen) + "\n\n## Raccomandazione\n"
                wanted = section_reference(list(chosen))
                self.assertEqual(wanted, module.validate_text(body) == "ok", body)
                accepted += wanted
        self.assertEqual((FORMAT_SECTIONS, FORMAT_SECTIONS_ACCEPTED), (documents, accepted))

    def test_a_counted_line_inside_a_fence_is_not_an_option(self) -> None:
        """The prescribed grep counts every line of the file. A line inside a fence is not an option."""
        example = "```\n2. **Esempio.** testo\n```\n"
        refused = {
            "example after the option": ("# Decision\n\n## Opzioni\n\n1. **Titolo.** testo\n\n" + example + "\n## Raccomandazione\n\nNessuna.\n", 2),
            "example before the option": ("# Decision\n\n## Opzioni\n\n" + example + "\n1. **Titolo.** testo\n", 2),
            "example before the options title": ("# Decision\n\n" + example + "\n## Opzioni\n\n1. **Titolo.** testo\n", 2),
            "example in a later section": (_VALID_DIRECT + "\n## Formato\n\n" + example, 2),
            "example with a letter": (_VALID_DIRECT + "\n" + example.replace("2. ", "B7. "), 2),
            "example in a tilde fence": (_VALID_DIRECT + "\n~~~\n1. **Esempio.** testo\n~~~\n", 2),
            "example in a fence with an info string": (_VALID_DIRECT + "\n```markdown\n1. **Esempio.** testo\n```\n", 2),
            "example in a fence that is not closed": (_VALID_DIRECT + "\n```\n1. **Esempio.** testo\n", 2),
            "two examples in one fence": (_VALID_DIRECT + "\n```\n1. **Uno.** testo\n2. **Due.** testo\n```\n", 3),
            "example among the options of a question": ("# Decision\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\n" + example.replace("2. ", "A2. ") + "A2. **Seconda.** testo\n", 3),
        }
        accepted = {
            "fence without a counted line": (_VALID_DIRECT + "\n```\n1. Esempio senza grassetto\nnota\n```\n", 1),
            "fence with an indented example": (_VALID_DIRECT + "\n```\n  2. **Esempio.** testo\n```\n", 1),
            "two markers are not a fence": ("# Decision\n\n## Opzioni\n\n``\n1. **Titolo.** testo\n``\n", 1),
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for label, (body, lines) in refused.items():
                with self.subTest(refused=label):
                    self.assertEqual(("option_in_fence", lines), self._reason(root, body))
            for label, (body, lines) in accepted.items():
                with self.subTest(accepted=label):
                    self.assertEqual(("ok", lines), self._reason(root, body))
            # A section whose only option stands in a fence keeps its own reason.
            only = "# Decision\n\n## Opzioni\n\n```\n1. **Titolo.** testo\n```\n"
            self.assertEqual(("option_only_in_fence", 1), self._reason(root, only))

    def test_a_title_of_level_one_or_two_ends_the_options_section(self) -> None:
        endings = {
            "title of level one": "# Documento successivo\n",
            "title of level one without a space": "#Documento\n",
            "empty title of level one": "#\n",
            "title of level one after one space": " # Documento successivo\n",
            "title of level one after three spaces": "   # Documento successivo\n",
            "title of level two after two spaces": "  ## Altra sezione\n",
            "empty title of level two": "##\n",
            "title of level one with a tab": "#\tDocumento\n",
            "underlined title of level one": "Documento successivo\n====\n",
            "underlined title of level two": "Altra sezione\n---\n",
            "underlined title after three spaces": "Altra sezione\n   -\n",
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for label, ending in endings.items():
                with self.subTest(only_option_after=label):
                    reason, counted = self._reason(root, f"# Decision\n\n## Opzioni\n{ending}1. **Schema.** testo\n")
                    self.assertEqual(1, counted)
                    self.assertEqual("empty_options", reason)
                with self.subTest(second_option_after=label):
                    reason, counted = self._reason(
                        root, f"# Decision\n\n## Opzioni\n\n1. **Prima.** testo\n{ending}2. **Seconda.** testo\n"
                    )
                    self.assertEqual(2, counted)
                    self.assertEqual("option_outside_heading", reason)
            # The options of one question end at the next title of any level, written in any of these ways.
            for label, ending in {**endings, "title of level three": "### Nota\n", "title of level three after two spaces": "  ### Nota\n"}.items():
                with self.subTest(only_option_of_a_question_after=label):
                    reason, counted = self._reason(root, f"# Decision\n\n### Opzioni del quesito A\n{ending}A1. **Schema.** testo\n")
                    self.assertEqual(1, counted)
                    self.assertEqual("empty_options", reason)
                with self.subTest(second_option_of_a_question_after=label):
                    reason, counted = self._reason(
                        root, f"# Decision\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\n{ending}A2. **Seconda.** testo\n"
                    )
                    self.assertEqual(2, counted)
                    self.assertEqual("option_outside_heading", reason)
                with self.subTest(question_under_the_options_title_ends_at=label):
                    reason, counted = self._reason(
                        root,
                        f"# Decision\n\n## Opzioni\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\n{ending}A2. **Seconda.** testo\n",
                    )
                    self.assertEqual(2, counted)
                    self.assertEqual("option_outside_heading", reason)
            inside = {
                "title of level three": "### Nota\n",
                "four spaces are not a title": "    # codice\n",
                "rule after an empty line": "\n---\n",
                "rule after a closed fence": "```\ncodice\n```\n---\n",
                "list entry": "- voce\n",
                "table rule": "| a | b |\n| --- | --- |\n",
            }
            for label, text in inside.items():
                with self.subTest(still_inside=label):
                    reason, counted = self._reason(
                        root, f"# Decision\n\n## Opzioni\n\n1. **Prima.** testo\n{text}2. **Seconda.** testo\n"
                    )
                    self.assertEqual(("ok", 2), (reason, counted))
                if label == "title of level three":
                    continue
                with self.subTest(still_inside_a_question=label):
                    reason, counted = self._reason(
                        root, f"# Decision\n\n### Opzioni del quesito A\n\nA1. **Prima.** testo\n{text}A2. **Seconda.** testo\n"
                    )
                    self.assertEqual(("ok", 2), (reason, counted))


class FastPathRunnerStrictTests(unittest.TestCase):
    """The runner of the fast path: a report read by physical lines, a command that does not start."""

    def test_schema_report_is_read_line_feed_by_line_feed(self) -> None:
        module = _load(RUNNER, "run_state_only_physical_lines")
        report = _canonical_schema_stdout(module)
        self.assertTrue(module.schema_report_accepted(report))
        self.assertTrue(module.schema_report_accepted(report[:-1]))
        self.assertFalse(module.schema_report_accepted(report + "\n"))
        lines = report.split("\n")
        self.assertEqual(101, len(lines))
        cases = 0
        for boundary in (*_OTHER_BOUNDARIES, "\r\n"):
            for index in (0, 50, 96, 97, 98, 99):
                with self.subTest(boundary=repr(boundary), after_line=index):
                    cases += 1
                    broken = "\n".join(lines[: index + 1]) + boundary + "\n".join(lines[index + 1 :])
                    self.assertEqual(report.replace("\n", ""), broken.replace(boundary, "").replace("\n", ""))
                    self.assertFalse(module.schema_report_accepted(broken))
        self.assertEqual(60, cases)

    def test_a_command_that_does_not_start_is_a_failed_gate(self) -> None:
        module = _load(RUNNER, "run_state_only_not_started")
        self.assertEqual(0, module._subprocess_runner(["true"]))
        self.assertEqual(1, module._subprocess_runner(["false"]))
        self.assertEqual(1, module._subprocess_runner(["/nonexistent/ocor-gate-command"]))
        self.assertEqual(1, module._subprocess_runner(["true\0"]))
        for failure in GitProcessFailureTests.FAILURES:
            with self.subTest(failure=repr(failure)), mock.patch.object(subprocess, "run", side_effect=failure):
                self.assertEqual(1, module._subprocess_runner(["true"]))
                self.assertEqual(1, module.execute_commands([["true"], ["true"]], module._subprocess_runner))
        photos = {"reports/tests/conformance_results.json": b"photo"}
        for failure in GitProcessFailureTests.FAILURES:
            restored: list[dict[str, bytes]] = []

            def runner(command: list[str], failure: BaseException = failure) -> subprocess.CompletedProcess[bytes]:
                raise failure

            def restore(given: dict[str, bytes], restored: list[dict[str, bytes]] = restored) -> bool:
                restored.append(given)
                return True

            with self.subTest(script_runner=repr(failure)):
                code = module.run_tracked_scripts("/opt/venv/bin/python", runner, lambda: dict(photos), restore)
                self.assertEqual((1, [photos]), (code, restored))
        code = module.main(
            ["--base-ref", "origin/main", "--branch", "governed/state-sync-example", "--python", "/nonexistent/ocor-python"]
        )
        self.assertEqual(1, code)


if __name__ == "__main__":
    unittest.main()
