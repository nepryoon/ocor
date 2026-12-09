#!/usr/bin/env python3
"""Run the ordinary state-only gates against the pull-request head.

The head is the pull-request commit SHA, never the literal HEAD. A synthetic
merge checkout hides the pull-request tree, so format and scope name that SHA.
The command list is fixed in this module. A programme outside the repository
is not run. After the gates exit 0, the five import-exit programmes run. The
schema programme is accepted only by its known report. The four v12 programmes
are accepted only when they exit 0. The five JSON files they rewrite are
restored after success and after every failure.
"""

# Cycle-2 code probe. This comment does not change behaviour.

from __future__ import annotations

import argparse
import hashlib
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
# Pytest ignores these programmes. They run after the gates. The schema
# programme is accepted by its known report, not by its historical exit 1.
SCRIPT_PATHS = (
    "reports/tests/test_schema_conformance.py",
    "reports/tests/test_v12_approval_readiness.py",
    "reports/tests/test_v12_candidate.py",
    "reports/tests/test_v12_release_gate.py",
    "reports/tests/test_v12_semantics.py",
)
TRACKED_JSON = (
    "reports/tests/conformance_results.json",
    "reports/tests/v12_approval_readiness_results.json",
    "reports/tests/v12_conformance_results.json",
    "reports/tests/v12_release_gate_results.json",
    "reports/tests/v12_semantic_results.json",
)
KNOWN_SCHEMA_TOTAL = "TOTAL 98 PASS 97 FAIL 1"
KNOWN_SCHEMA_FAIL = (
    "FAIL urn:ocor:schema:action-type-contract:1.0 \u2014 negativo semantico: "
    "CANONICAL_COMMIT R1 senza Human Gate [ACCEPT]"
)
KNOWN_SCHEMA_RESULTS = "RESULTS reports/tests/conformance_results.json"
CANONICAL_SCHEMA_SHA256 = "cadf3a414a3833681f45f7bd9007a9be05dc252de470af7e1de1a484e7c5a936"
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


def _exit_status(code: object) -> int | None:
    """An exit status is an int. A boolean is not one: False equals 0."""
    if isinstance(code, bool) or not isinstance(code, int):
        return None
    return code


def _subprocess_runner(command: list[str]) -> int:
    """Exit status of one gate. A command that does not start is a failed gate."""
    try:
        completed = subprocess.run(command, check=False)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1
    code = _exit_status(completed.returncode)
    if code is None:
        return 1
    return code


def schema_report_accepted(stdout: str) -> bool:
    """Accept only the measured schema report, not another text with its totals.

    A line ends at a line feed. A missing final line feed, a carriage return,
    a NUL, an empty line or any other line is not the known report. The report
    has ninety-seven unique PASS lines, the one known FAIL line, the known
    total and the known results path. Its UTF-8 bytes are the measured report.
    The schema process status is not an acceptance signal.
    """
    if not isinstance(stdout, str) or "\x00" in stdout or "\r" in stdout:
        return False
    if not stdout.endswith("\n"):
        return False
    lines = stdout[:-1].split("\n")
    if any(line == "" for line in lines):
        return False
    passes = [line for line in lines if line.startswith("PASS ")]
    fails = [line for line in lines if line.startswith("FAIL")]
    totals = [line for line in lines if line == KNOWN_SCHEMA_TOTAL]
    results = [line for line in lines if line == KNOWN_SCHEMA_RESULTS]
    classified = len(passes) + len(fails) + len(totals) + len(results)
    if classified != len(lines):
        return False
    if len(passes) != 97 or len(set(passes)) != 97:
        return False
    if fails != [KNOWN_SCHEMA_FAIL]:
        return False
    if totals != [KNOWN_SCHEMA_TOTAL] or results != [KNOWN_SCHEMA_RESULTS]:
        return False
    digest = hashlib.sha256(stdout.encode("utf-8")).hexdigest()
    return digest == CANONICAL_SCHEMA_SHA256


def snapshot_tracked_json(root: Path | None = None) -> dict[str, bytes]:
    """Read the bytes of the JSON files the import-exit scripts rewrite."""
    base = Path.cwd() if root is None else root
    return {relative: (base / relative).read_bytes() for relative in TRACKED_JSON}


def restore_tracked_json(photos: dict[str, bytes], root: Path | None = None) -> bool:
    """Write the photographed bytes back and read them again.

    The keys are the five tracked JSON paths, in that order, and every value
    is bytes. A write that does not read back as the same bytes has failed.
    """
    if tuple(photos) != TRACKED_JSON:
        return False
    if any(not isinstance(payload, bytes) for payload in photos.values()):
        return False
    base = Path.cwd() if root is None else root
    try:
        for relative, payload in photos.items():
            (base / relative).write_bytes(payload)
        for relative, payload in photos.items():
            if (base / relative).read_bytes() != payload:
                return False
    except OSError:
        return False
    return True


def _stdout_text(completed: subprocess.CompletedProcess[bytes]) -> str | None:
    payload = completed.stdout
    if isinstance(payload, str):
        return payload
    if not isinstance(payload, (bytes, bytearray)):
        return None
    try:
        return bytes(payload).decode("utf-8")
    except UnicodeDecodeError:
        return None


def _capturing_runner(command: list[str]) -> subprocess.CompletedProcess[bytes]:
    """Run one import-exit programme and copy its output to this process."""
    completed = subprocess.run(
        command,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if isinstance(completed.stdout, bytes) and completed.stdout:
        sys.stdout.buffer.write(completed.stdout)
        sys.stdout.buffer.flush()
    if isinstance(completed.stderr, bytes) and completed.stderr:
        sys.stderr.buffer.write(completed.stderr)
        sys.stderr.buffer.flush()
    return completed


def run_tracked_scripts(
    python: str,
    runner: Callable[[list[str]], subprocess.CompletedProcess[bytes]],
    snapshot: Callable[[], dict[str, bytes]],
    restore: Callable[[dict[str, bytes]], bool],
) -> int:
    """Run the five import-exit scripts and restore the JSON they rewrite.

    The gates must already have exited 0. The schema script is accepted only
    by its known report. Each v12 script is accepted only when it exits 0.
    The photographed JSON is restored on every path, including a script that
    does not start. A failed restore after success is exit 1. A failed restore
    after a script failure keeps that script's status.
    """
    try:
        photos = snapshot()
    except OSError:
        return 1
    code = 0
    try:
        try:
            completed = runner([python, SCRIPT_PATHS[0]])
            stdout = _stdout_text(completed)
            if stdout is None or not schema_report_accepted(stdout):
                code = 1
            else:
                for path in SCRIPT_PATHS[1:]:
                    completed = runner([python, path])
                    status = _exit_status(completed.returncode)
                    if status is None:
                        code = 1
                        break
                    if status != 0:
                        code = status
                        break
        except (OSError, ValueError, subprocess.SubprocessError):
            code = 1
    finally:
        try:
            restored = bool(restore(photos))
        except OSError:
            restored = False
    if not restored:
        return 1 if code == 0 else code
    return code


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
    code = _exit_status(completed.returncode)
    payload = completed.stdout
    if code is None or not isinstance(payload, bytes):
        return None
    return code, payload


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
    code = execute_commands(
        gate_commands(python, base_ref, branch, resolved),
        _subprocess_runner,
    )
    if code != 0:
        return code
    return run_tracked_scripts(
        python,
        _capturing_runner,
        snapshot_tracked_json,
        restore_tracked_json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
