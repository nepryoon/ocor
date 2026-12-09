#!/usr/bin/env python3
"""Run the ordinary state-only gates against the pull-request head.

The head is the pull-request commit SHA, never the literal HEAD. A synthetic
merge checkout hides the pull-request tree, so format and scope name that SHA.
The command list is fixed in this module. A programme outside the repository
is not run. Schema acceptance and JSON restore of the five import-exit
programmes are the next subproblem and are not exit-code gates here.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

RUNTIME_EVIDENCE = (
    ("OCOR-DEV-0005", "reports/evidence/G0/MANIFEST.json"),
    ("OCOR-DEV-0049", "reports/evidence/G4/MANIFEST.json"),
    ("OCOR-DEV-0050", "reports/evidence/G5/MANIFEST.json"),
    ("OCOR-DEV-0072", "reports/evidence/G2/MANIFEST.json"),
    ("OCOR-DEV-0082", "reports/evidence/G2/MANIFEST.json"),
)
# Pytest ignores these programmes. Running them, and accepting the known
# schema report, is the next subproblem; their historical exit is not a gate.
SCRIPT_PATHS = (
    "reports/tests/test_schema_conformance.py",
    "reports/tests/test_v12_approval_readiness.py",
    "reports/tests/test_v12_candidate.py",
    "reports/tests/test_v12_release_gate.py",
    "reports/tests/test_v12_semantics.py",
)
BASE_REF_PATTERN = re.compile(r"^(?:[0-9a-f]{40}|origin/main)$")
BRANCH_PATTERN = re.compile(
    r"^(?:task/OCOR-DEV-[0-9]{4}-[a-z0-9][a-z0-9-]*|"
    r"governed/[a-z0-9][a-z0-9._/-]*)$"
)
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
_COMMIT_LINE = re.compile(rb"[0-9a-f]{40}\n")
_GIT_TIMEOUT_SECONDS = 120


def ref_is_data(value: str, pattern: re.Pattern[str]) -> bool:
    """Return whether value is one complete governed token and nothing else."""
    return pattern.fullmatch(value) is not None


def gate_commands(python: str, base_ref: str, branch: str, head: str) -> list[list[str]]:
    """Return the ordinary fast-path commands. This function reads no file.

    Format runs before the plan and names the pull-request head. Scope names
    the same head and does not replay a path list. The plan stays blocking.
    """
    commands = [
        [python, "scripts/validate_evidence_input_drift.py"],
        [python, "scripts/validate_current_evidence_head.py", "--root", "."],
        [python, "scripts/verify.py", "--json"],
        ["sha256sum", "-c", "inputs/normative/SHA256SUMS"],
        [python, "scripts/validate_language_policy.py"],
        [python, "-m", "mypy"],
        [
            python,
            "scripts/validate_decision_request_format.py",
            "--base",
            base_ref,
            "--head",
            head,
        ],
        [
            python,
            "scripts/validate_ocor_development_plan.py",
            "--authorized-extension",
            "--base-ref",
            base_ref,
        ],
        [python, "scripts/validate_rccad.py", "--base-ref", base_ref],
        ["ruff", "check", "."],
        [
            python,
            "scripts/validate_ocor_change_scope.py",
            "--base",
            base_ref,
            "--head",
            head,
            "--branch",
            branch,
        ],
    ]
    for task, manifest in RUNTIME_EVIDENCE:
        commands.append(
            [
                python,
                "scripts/validate_runtime_evidence.py",
                "--task",
                task,
                "--non-skipped",
                "--manifest",
                manifest,
            ]
        )
    commands.append(
        [
            python,
            "-m",
            "pytest",
            "reports/tests",
            "-m",
            "not requires_live_stack",
            *[f"--ignore={path}" for path in SCRIPT_PATHS],
            "-q",
        ]
    )
    return commands


def execute_commands(
    commands: Sequence[Sequence[str]],
    runner: Callable[[list[str]], int],
) -> int:
    """Run commands in order and stop at the first non-zero status."""
    for command in commands:
        code = runner(list(command))
        if code != 0:
            return code
    return 0


def _subprocess_runner(command: list[str]) -> int:
    """Exit status of one gate. A command that does not start is a failed gate."""
    try:
        completed = subprocess.run(command, check=False)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1
    return int(completed.returncode)


def _git_result(args: Sequence[str]) -> tuple[int, bytes] | None:
    """Return code and stdout of one Git command.

    None when Git does not start, does not answer within 120 seconds, or
    returns a stdout that is not bytes. The stdout is not trimmed.
    """
    try:
        completed = subprocess.run(
            ["git", *args],
            check=False,
            capture_output=True,
            timeout=_GIT_TIMEOUT_SECONDS,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    payload = completed.stdout
    if not isinstance(payload, bytes):
        return None
    return int(completed.returncode), payload


def _one_commit(ref: str) -> str | None:
    """One commit id, or None.

    The answer is 40 lowercase hexadecimal characters and one line feed, and
    nothing else. A blank, another line end, a second line or any other byte
    is not that answer, and the answer is never trimmed.
    """
    result = _git_result(
        ["rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"]
    )
    if result is None or result[0] != 0 or _COMMIT_LINE.fullmatch(result[1]) is None:
        return None
    return result[1][:40].decode("ascii")


def _checkout_matches(base_ref: str, head: str) -> bool:
    """Whether HEAD is the pull-request head or GitHub's two-parent merge.

    The checkout matches when it is the pull-request head and that head has
    one merge-base with the base, or when HEAD^1 is the base, HEAD^2 is the
    pull-request head and HEAD^3 does not exist. A Git that does not start is
    not a match.
    """
    checkout = _one_commit("HEAD")
    base = _one_commit(base_ref)
    resolved_head = _one_commit(head)
    if checkout is None or base is None or resolved_head != head:
        return False
    if checkout == head:
        merged = _git_result(
            ["merge-base", "--all", "--end-of-options", "HEAD", base_ref]
        )
        if merged is None or merged[0] != 0:
            return False
        return _COMMIT_LINE.fullmatch(merged[1]) is not None
    if _one_commit("HEAD^1") != base or _one_commit("HEAD^2") != head:
        return False
    third = _git_result(["rev-parse", "--verify", "--end-of-options", "HEAD^3"])
    if third is None:
        return False
    return third[0] != 0


def _event_shas(path: str) -> tuple[str, str] | None:
    """Base and head SHA from a pull-request event, or None when unusable."""
    try:
        payload = json.loads(Path(path).read_bytes())
    except (OSError, UnicodeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    pull = payload.get("pull_request")
    if not isinstance(pull, dict):
        return None
    base = pull.get("base")
    head = pull.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        return None
    base_sha = base.get("sha")
    head_sha = head.get("sha")
    if not isinstance(base_sha, str) or not isinstance(head_sha, str):
        return None
    if not ref_is_data(base_sha, SHA_PATTERN) or not ref_is_data(head_sha, SHA_PATTERN):
        return None
    return base_sha, head_sha


def resolve_pr_head(base_ref: str, head: str | None, event: str | None) -> str | None:
    """The pull-request head, after the event and the checkout both agree.

    An event is read before any Git command. A missing, malformed or
    disagreeing event does not fall back to ``--head``. The literal HEAD is
    not a commit id.
    """
    chosen = head
    if event is not None:
        parsed = _event_shas(event)
        if parsed is None or parsed[0] != base_ref:
            return None
        if head is not None and head != parsed[1]:
            return None
        chosen = parsed[1]
    if chosen is None or not ref_is_data(chosen, SHA_PATTERN):
        return None
    if not _checkout_matches(base_ref, chosen):
        return None
    return chosen


def _text(value: object) -> str | None:
    if isinstance(value, str):
        return value
    return None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--head", default=None)
    parser.add_argument("--event", default=None)
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args(list(argv) if argv is not None else None)
    base_ref = _text(args.base_ref)
    branch = _text(args.branch)
    python = _text(args.python)
    if base_ref is None or branch is None or python is None:
        return 1
    if branch == "main" or not ref_is_data(branch, BRANCH_PATTERN):
        return 1
    if not ref_is_data(base_ref, BASE_REF_PATTERN):
        return 1
    head = _text(args.head)
    if args.head is not None and head is None:
        return 1
    event_arg = args.event
    if event_arg is None:
        env_event = os.environ.get("GITHUB_EVENT_PATH", "")
        event = env_event if env_event else None
    else:
        # An empty --event disables GITHUB_EVENT_PATH. A bad file still fails.
        event = _text(event_arg)
        if event == "":
            event = None
        elif event is None:
            return 1
    resolved = resolve_pr_head(base_ref, head, event)
    if resolved is None:
        return 1
    return execute_commands(
        gate_commands(python, base_ref, branch, resolved),
        _subprocess_runner,
    )


if __name__ == "__main__":
    raise SystemExit(main())
