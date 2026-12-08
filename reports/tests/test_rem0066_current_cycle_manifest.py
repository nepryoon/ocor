"""Oracle and probes for the OCOR-DEV-REM-0066 current cycle.

The oracle uses the standard library. It imports neither the producer, the
scanners, the projection check nor the plan validator. It reads the bytes of
a fixture directory or of Git and computes digests, kinds, subjects and
transitions itself. The scripts are exercised through their command lines
and, for the generated product, through the helper the scanners import.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import itertools
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
HISTORICAL_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
ARTEFACT_DIR = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
SOURCE_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/scan_source.json"
SCANNERS = {
    "cell": "scripts/rem0066_scan_cell.py",
    "path": "scripts/rem0066_scan_path.py",
    "roles": "scripts/rem0066_scan_roles.py",
}
HELPER = "scripts/rem0066_current_cycle.py"
PRODUCER = "scripts/rem0066_scan_produce.py"
PROJECTION = "scripts/rem0066_cycle_projection.py"
INPUT_CHECK = "scripts/check_execution_commit_inputs.py"
LAUNCHER = "scripts/run_local_lane_campaign.py"
SHA40 = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{40}(?![0-9a-fA-F])")
HEX = "0123456789abcdef"
CEILING = 2097152
DEPTH_LIMIT = 32
Q = "a" * 40
OLD = "b" * 40
SECOND_Q = "0123456789abcdef0123456789abcdef01234567"
ROLE_STEPS = (
    "cell_scan",
    "path_scan",
    "pre_campaign_gate",
    "review",
    "route_proofs",
    "full_campaign",
    "distinct_check",
)
STEP_KEYS: dict[str, frozenset[str]] = {
    "cell_scan": frozenset({"scanned_head", "stdout_sha256"}),
    "path_scan": frozenset({"scanned_head", "stdout_sha256"}),
    "pre_campaign_gate": frozenset({"head", "raw_sha256"}),
    "review": frozenset({"reviewed_head", "outcome_sha256", "receipt_sha256"}),
    "route_proofs": frozenset({"head", "proof_sha256"}),
    "full_campaign": frozenset({"head", "result_sha256", "attachments"}),
    "distinct_check": frozenset({"head", "result_sha256", "attachments"}),
    "roles_scan": frozenset({"scanned_head", "stdout_sha256"}),
    "verification": frozenset({"verified_head", "verdict_sha256", "receipt_sha256"}),
}
STEP_HEAD = {
    "cell_scan": "scanned_head",
    "path_scan": "scanned_head",
    "pre_campaign_gate": "head",
    "review": "reviewed_head",
    "route_proofs": "head",
    "full_campaign": "head",
    "distinct_check": "head",
    "roles_scan": "scanned_head",
    "verification": "verified_head",
}
STEP_DIGEST = {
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
HEAD_CODE = {
    "cell_scan": "ARTEFACT_SUBJECT_MISMATCH",
    "path_scan": "ARTEFACT_SUBJECT_MISMATCH",
    "pre_campaign_gate": "REVIEWED_HEAD_MISMATCH",
    "review": "REVIEWED_HEAD_MISMATCH",
    "route_proofs": "REVIEWED_HEAD_MISMATCH",
    "full_campaign": "REVIEWED_HEAD_MISMATCH",
    "distinct_check": "REVIEWED_HEAD_MISMATCH",
}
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
CAMPAIGN_JUNIT = "runtime_junit_post_approval.xml"
LANE_FILES = (
    CAMPAIGN_JUNIT,
    "lane_spec.json",
    "bootstrap.log",
    "kubernetes-runtime.log",
    "kind-teardown-observations.json",
)
REQUIRED_ATTACHMENTS = frozenset(
    {(lane, name) for lane in (1, 2, 3, 4) for name in LANE_FILES} | {(0, CAMPAIGN_JUNIT)}
)
DECISIONS = {
    "cell_scan": "SELF-CHECK-CELL-SCAN (2026-11-09)",
    "path_scan": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
}
CELL_KEYS = frozenset(
    {
        "cells",
        "cited_tests",
        "collect_exit",
        "counts",
        "decision",
        "errors",
        "kind",
        "rows",
        "scanned_head",
        "status",
    }
)
PATH_KEYS = frozenset(
    {
        "absent_paths",
        "change_set_files",
        "commit",
        "cycle_data_files",
        "decision",
        "errors",
        "files_with_rows",
        "files_without_rows",
        "functions_examined",
        "inputs",
        "kind",
        "rows",
        "scanned_head",
        "status",
    }
)
RECEIPT_KEYS = frozenset(
    {
        "kind",
        "head_sha",
        "request_id",
        "outcome_sha256",
        "verdict",
        "findings",
        "blocking_dispositions",
        "reviewer",
        "implementers",
        "verifier_excluded_providers",
        "roles_decision",
        "declared_exception",
    }
)
VERIFICATION_KEYS = frozenset(
    {"kind", "head_sha", "verdict_id", "verdict_sha256", "verifier", "result", "findings"}
)
ROUTE_KEYS = frozenset({"kind", "head", "probe_base", "probe_base_files", "pull_requests"})
PULL_KEYS = frozenset({"number", "head", "changed_files", "observed_route", "runs"})
RUN_KEYS = frozenset({"id", "workflow", "conclusion", "duration_seconds", "jobs"})
JOB_KEYS = frozenset({"name", "conclusion"})
# The files that distinguish the probe base from the qualifying commit, the
# workflows that select the route and the job that classifies it.
PROBE_BASE_FILES = (
    ".github/workflows/ocor-delivery-activation.yml",
    ".github/workflows/ocor-rccad.yml",
    ".github/workflows/ocor-validation-closure.yml",
    "reports/tests/test_kind_teardown_observation.py",
)
ROUTE_WORKFLOWS = (
    "OCOR RCCAD methodology gates",
    "OCOR autonomous delivery controls",
    "OCOR governance and validation closure",
)
ROUTE_JOB = "classify-ci-route"
# The required aggregator of each route workflow, and the job of the closure
# workflow that provisions the conditional infrastructure.
ROUTE_AGGREGATORS = dict(
    zip(ROUTE_WORKFLOWS, ("rccad-methodology", "delivery-activation", "validation-closure"), strict=True)
)
CONDITIONAL_JOB = "conditional-infrastructure-0049"
CHECK_KEYS = frozenset(
    {
        "boundary_digests",
        "complete_normative_records",
        "finite_numbers",
        "processes_and_resources",
        "strict_decoding",
        "types_before_conversions",
    }
)
REREAD_KEYS = ("strict_decoding", "types_before_conversions", "finite_numbers")
ROW_KEYS = ("file", "function", "paths", "tests", "checks", "rereads_stored_data")
ROW_OPTIONAL = frozenset({"text_form", "oracle"})
STATE_FILES = (
    "reports/development/EXECUTION_STATE.json",
    "reports/development/ITERATION_LOG.md",
    "reports/development/MODEL_HANDOFF.json",
    "reports/development/TERMINAL_BLOCKED_REPORT.json",
)
PHOTOGRAPH = (
    "c6d3d8e1a7ac6b92a5a2d4ec22d492d409f8a78a0c49b75327cb35a3b4aae53b",
    "4c5a9b17e9add4dacaa30404b691ed42ef69f699d54bb45f858f05f2dbf7f756",
)


# --- small standard-library helpers of the oracle ---------------------------


def canonical(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _is_hex(value: Any, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in HEX for c in value)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _count(value: Any) -> bool:
    return _is_int(value) and value >= 0


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _refuse_constant(token: str) -> Any:
    raise ValueError(f"constant {token}")


def _finite_float(token: str) -> float:
    value = float(token)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"number {token}")
    return value


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def strict_json(raw: bytes) -> Any:
    """Strict UTF-8 JSON: finite numbers, unique keys, no lone surrogate, bounded nesting."""
    try:
        value = json.loads(
            raw.decode("utf-8"),
            parse_constant=_refuse_constant,
            parse_float=_finite_float,
            object_pairs_hook=_unique_pairs,
        )
    except RecursionError as exc:
        raise ValueError("nesting") from exc
    pending: list[tuple[Any, int]] = [(value, 1)]
    while pending:
        item, containers = pending.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError("lone surrogate") from exc
            continue
        if not isinstance(item, (dict, list)):
            continue
        if containers > DEPTH_LIMIT:
            raise ValueError("nesting")
        children = [*item.keys(), *item.values()] if isinstance(item, dict) else item
        pending.extend((child, containers + 1) for child in children)
    return value


def _regular_bytes(root: Path, relative: str) -> bytes | None:
    """Bytes of a regular file inside root and within the ceiling, else None."""
    path = root / relative
    try:
        info = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > CEILING:
        return None
    if not os.path.realpath(path).startswith(os.path.realpath(root) + os.sep):
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


# --- oracle of the three scanners ---------------------------------------------


@dataclass(frozen=True)
class Probe:
    """One switch for each property a mutation probe removes."""

    digest: bool = True
    subject: bool = True
    outcome: bool = True
    path: bool = True
    precedence: bool = True
    reviewed_head: bool = True


FULL = Probe()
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


def _cited_bytes(root: Path, cited: Any, extension: str, probe: Probe) -> tuple[str | None, bytes]:
    if isinstance(cited, str) and ("/home/" in cited or "/tmp/" in cited):
        return "ARTEFACT_ABSENT", b""
    if not _is_hex(cited, 64):
        return "ARTEFACT_ABSENT", b""
    raw = _regular_bytes(root, f"{ARTEFACT_DIR}/{cited}.{extension}")
    if raw is None:
        return "ARTEFACT_ABSENT", b""
    if probe.digest and sha256(raw) != cited:
        return "ARTEFACT_DIGEST_MISMATCH", b""
    return None, raw


def _object(raw: bytes) -> dict[str, Any] | None:
    try:
        value = strict_json(raw)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _sorted_texts(value: Any) -> bool:
    """A list of texts in ascending order, each once."""
    if not isinstance(value, list) or not all(_text(item) for item in value):
        return False
    return all(one < two for one, two in zip(value, value[1:], strict=False))


def _scan_report_code(kind: str, raw: bytes, commit: str, probe: Probe) -> str | None:
    blob = _object(raw)
    keys = CELL_KEYS if kind == "cell_scan" else PATH_KEYS
    if blob is None or set(blob) != keys or blob["kind"] != kind:
        return "ARTEFACT_KIND_MISMATCH"
    errors = blob["errors"]
    typed = (
        isinstance(blob["scanned_head"], str)
        and isinstance(blob["status"], str)
        and blob["decision"] == DECISIONS[kind]
        and isinstance(errors, list)
        and all(isinstance(item, str) for item in errors)
        and _count(blob["rows"])
    )
    if typed and kind == "cell_scan":
        counts = blob["counts"]
        typed = (
            _count(blob["cells"])
            and _count(blob["cited_tests"])
            and (blob["collect_exit"] is None or _is_int(blob["collect_exit"]))
            and isinstance(counts, dict)
            and set(counts) == {"PASS", "FIXED", "N/A"}
            and all(_count(item) for item in counts.values())
        )
    elif typed:
        inputs = blob["inputs"]
        typed = (
            isinstance(blob["commit"], str)
            and all(
                _count(blob[key])
                for key in (
                    "change_set_files",
                    "files_with_rows",
                    "files_without_rows",
                    "functions_examined",
                )
            )
            and isinstance(inputs, dict)
            and all(
                _is_hex(value, 40 if key == "inputs_tree" else 64)
                for key, value in inputs.items()
            )
            and _sorted_texts(blob["absent_paths"])
            and _count(blob["cycle_data_files"])
        )
    if not typed:
        return "ARTEFACT_KIND_MISMATCH"
    if probe.subject and blob["scanned_head"] != commit:
        return "ARTEFACT_SUBJECT_MISMATCH"
    if probe.subject and kind == "path_scan" and blob["commit"] != commit:
        return "ARTEFACT_SUBJECT_MISMATCH"
    if blob["status"] != "PASS" or errors:
        return "ARTEFACT_RESULT_NOT_PASS"
    if kind == "cell_scan" and blob["collect_exit"] != 0:
        return "ARTEFACT_RESULT_NOT_PASS"
    if kind == "path_scan":
        inputs = blob["inputs"]
        if "inputs_tree" not in inputs or len(inputs) < 2:
            return "ARTEFACT_RESULT_NOT_PASS"
        # Every path of the change set is an input, an absent path or cycle data.
        files = set(inputs) - {"inputs_tree"}
        absent = set(blob["absent_paths"])
        cycle = blob["cycle_data_files"]
        if (
            cycle > 2
            or MANIFEST_REL in files
            or files & absent
            or blob["change_set_files"] != len(files) + len(absent) + cycle
        ):
            return "ARTEFACT_RESULT_NOT_PASS"
    # The totals of a passing scan: what the producer writes with PASS.
    rows = blob["rows"]
    if kind == "cell_scan":
        counted = blob["counts"]["PASS"] + blob["counts"]["FIXED"] + blob["counts"]["N/A"]
        if rows < 1 or blob["cells"] != rows * 6 or counted != blob["cells"] or blob["cited_tests"] < 1:
            return "ARTEFACT_RESULT_NOT_PASS"
    else:
        with_rows, sentences, functions = blob["files_with_rows"], blob["files_without_rows"], blob["functions_examined"]
        if with_rows < 1 or functions < with_rows or rows < functions:
            return "ARTEFACT_RESULT_NOT_PASS"
        if sentences > blob["change_set_files"] or with_rows + sentences < blob["change_set_files"]:
            return "ARTEFACT_RESULT_NOT_PASS"
    return None


def _gate_code(raw: bytes, commit: str, probe: Probe) -> str | None:
    blob = _object(raw)
    if blob is None:
        return "ARTEFACT_KIND_MISMATCH"
    steps = blob.get("steps")
    failed = blob.get("failed_steps")
    typed = (
        isinstance(blob.get("head"), str)
        and isinstance(blob.get("status"), str)
        and isinstance(failed, list)
        and isinstance(steps, list)
        and bool(steps)
        and all(
            isinstance(step, dict) and _text(step.get("name")) and isinstance(step.get("status"), str)
            for step in steps
        )
    )
    if not typed:
        return "ARTEFACT_KIND_MISMATCH"
    assert isinstance(steps, list)
    if probe.subject and blob["head"] != commit:
        return "ARTEFACT_SUBJECT_MISMATCH"
    if blob["status"] != "PASS" or failed or any(step["status"] != "PASS" for step in steps):
        return "ARTEFACT_RESULT_NOT_PASS"
    return None


def _agent(value: Any, keys: set[str]) -> bool:
    return isinstance(value, dict) and set(value) == keys and all(_text(item) for item in value.values())


def _receipt_typed(blob: dict[str, Any]) -> bool:
    if set(blob) != RECEIPT_KEYS or blob["kind"] != "review_receipt":
        return False
    findings = blob["findings"]
    dispositions = blob["blocking_dispositions"]
    implementers = blob["implementers"]
    excluded = blob["verifier_excluded_providers"]
    if not (
        isinstance(blob["head_sha"], str)
        and _text(blob["request_id"])
        and _is_hex(blob["outcome_sha256"], 64)
        and blob["verdict"] in ("NO_BLOCKING_FINDINGS", "BLOCKING_FINDINGS")
        and isinstance(findings, dict)
        and set(findings) == {"blocking", "advisory"}
        and all(_count(item) for item in findings.values())
        and isinstance(dispositions, list)
        and all(_text(item) for item in dispositions)
        and _agent(blob["reviewer"], {"agent", "model", "effort", "provider"})
        and isinstance(implementers, list)
        and bool(implementers)
        and all(_agent(item, {"agent", "model", "provider"}) for item in implementers)
        and isinstance(excluded, list)
        and all(_text(item) for item in excluded)
        and _text(blob["roles_decision"])
        and _text(blob["declared_exception"])
    ):
        return False
    if len(dispositions) != findings["blocking"]:
        return False
    return (blob["verdict"] == "BLOCKING_FINDINGS") == (findings["blocking"] > 0)


def _provider(value: str) -> str:
    return value.strip().casefold()


def _receipt_code(raw: bytes, commit: str, review: dict[str, Any], probe: Probe) -> str | None:
    blob = _object(raw)
    if blob is None or not _receipt_typed(blob):
        return "ARTEFACT_KIND_MISMATCH"
    if probe.subject and (blob["head_sha"] != commit or commit[:12] not in blob["request_id"]):
        return "ARTEFACT_SUBJECT_MISMATCH"
    if probe.outcome and blob["outcome_sha256"] != review["outcome_sha256"]:
        return "OUTCOME_MISMATCH"
    implementers = {_provider(item["provider"]) for item in blob["implementers"]}
    excluded = {_provider(item) for item in blob["verifier_excluded_providers"]}
    if _provider(blob["reviewer"]["provider"]) in implementers or not implementers <= excluded:
        return "ARTEFACT_RESULT_NOT_PASS"
    return None


def _routes_typed(blob: dict[str, Any]) -> bool:
    if set(blob) != ROUTE_KEYS or blob["kind"] != "route_proofs":
        return False
    files = blob["probe_base_files"]
    pulls = blob["pull_requests"]
    if not (
        isinstance(blob["head"], str)
        and _is_hex(blob["probe_base"], 40)
        and isinstance(files, list)
        and bool(files)
        and all(_text(item) for item in files)
        and isinstance(pulls, list)
    ):
        return False
    for pull in pulls:
        if not isinstance(pull, dict) or set(pull) != PULL_KEYS:
            return False
        changed = pull["changed_files"]
        runs = pull["runs"]
        if not (
            _is_int(pull["number"])
            and pull["number"] > 0
            and _is_hex(pull["head"], 40)
            and isinstance(changed, list)
            and bool(changed)
            and all(_text(item) for item in changed)
            and isinstance(pull["observed_route"], str)
            and isinstance(runs, list)
            and bool(runs)
        ):
            return False
        for run in runs:
            if not isinstance(run, dict) or set(run) != RUN_KEYS:
                return False
            jobs = run["jobs"]
            duration = run["duration_seconds"]
            if not (
                _is_int(run["id"])
                and run["id"] > 0
                and _text(run["workflow"])
                and isinstance(run["conclusion"], str)
                and isinstance(duration, (int, float))
                and not isinstance(duration, bool)
                and duration >= 0
                and isinstance(jobs, list)
                and bool(jobs)
                and all(
                    isinstance(job, dict)
                    and set(job) == JOB_KEYS
                    and _text(job["name"])
                    and isinstance(job["conclusion"], str)
                    for job in jobs
                )
            ):
                return False
    return True


def _routes_code(raw: bytes, commit: str, probe: Probe) -> str | None:
    blob = _object(raw)
    if blob is None or not _routes_typed(blob):
        return "ARTEFACT_KIND_MISMATCH"
    if probe.subject and blob["head"] != commit:
        return "ARTEFACT_SUBJECT_MISMATCH"
    return None if _routes_shown(blob, commit) else "ARTEFACT_RESULT_NOT_PASS"


def _routes_shown(blob: dict[str, Any], commit: str) -> bool:
    """Option F1: a state-only and a code pull request on the probe base of Q."""
    pulls = blob["pull_requests"]
    if sorted(blob["probe_base_files"]) != sorted(PROBE_BASE_FILES):
        return False
    if len(pulls) != 2 or pulls[0]["number"] == pulls[1]["number"]:
        return False
    heads = [pull["head"] for pull in pulls]
    if len({commit, blob["probe_base"], *heads}) != 4:
        return False
    by_route = {pull["observed_route"]: pull for pull in pulls}
    if set(by_route) != {"state_only", "full"}:
        return False
    fast, complete_route = by_route["state_only"]["changed_files"], by_route["full"]["changed_files"]
    if len(fast) != 1 or fast[0] not in STATE_FILES:
        return False
    if len(complete_route) != 1 or not complete_route[0].endswith(".py") or complete_route[0] in STATE_FILES:
        return False
    identifiers = [run["id"] for pull in pulls for run in pull["runs"]]
    if len(identifiers) != len(set(identifiers)):
        return False
    for pull in pulls:
        names = [run["workflow"] for run in pull["runs"]]
        if len(names) != len(set(names)) or not set(ROUTE_WORKFLOWS) <= set(names):
            return False
        for run in pull["runs"]:
            conclusions = [job["conclusion"] for job in run["jobs"]]
            if run["conclusion"] != "success" or "success" not in conclusions:
                return False
            if any(item not in ("success", "skipped") for item in conclusions):
                return False
            if run["workflow"] in ROUTE_WORKFLOWS and {"conclusion": "success", "name": ROUTE_JOB} not in run["jobs"]:
                return False
            if run["workflow"] in ROUTE_WORKFLOWS and not _jobs_show_the_route(
                run["workflow"], run["jobs"], pull["observed_route"]
            ):
                return False
    return True


def _jobs_show_the_route(workflow: str, jobs: list[dict[str, Any]], route: str) -> bool:
    """CI-STATO-RAPIDA points 3 and 4: which jobs ran tells which route started.

    The required aggregator passed on both routes. On the full route every
    regression part ran and passed. On the state-only route no part ran: at
    least one is listed and every one was skipped.
    """
    aggregator = ROUTE_AGGREGATORS[workflow]
    listed = [(job["name"], job["conclusion"]) for job in jobs]
    if [conclusion for name, conclusion in listed if name == aggregator] != ["success"]:
        return False
    regression = [
        (name, conclusion)
        for name, conclusion in listed
        if name.startswith(aggregator + " part ") or name.startswith(CONDITIONAL_JOB)
    ]
    if route == "state_only":
        parts = [name for name, _ in regression if name.startswith(aggregator + " part ")]
        return bool(parts) and all(conclusion == "skipped" for _, conclusion in regression)
    wanted = [(f"{aggregator} part {number}/4", "success") for number in (1, 2, 3, 4)]
    if workflow == ROUTE_WORKFLOWS[2]:
        wanted += [(f"{CONDITIONAL_JOB} part {number}/5", "success") for number in (1, 2, 3, 4, 5)]
        wanted.append((CONDITIONAL_JOB, "success"))
    return sorted(regression) == sorted(wanted)


def _campaign_typed(blob: dict[str, Any], full: bool) -> bool:
    counts = blob.get("counts")
    union = blob.get("union")
    teardown = blob.get("teardown")
    if not (
        isinstance(blob.get("head"), str)
        and isinstance(blob.get("status"), str)
        and isinstance(blob.get("mode"), str)
        and _is_int(blob.get("lanes_admitted"))
        and _is_int(blob.get("lanes_run"))
        and isinstance(blob.get("selection_scope"), str)
        and isinstance(blob.get("qualifying_scope"), bool)
        and isinstance(counts, dict)
        and all(_count(counts.get(key)) for key in ("tests", "skipped", "errors", "failures"))
        and isinstance(union, dict)
        and _count(union.get("collected"))
        and _count(union.get("executed"))
        and all(isinstance(union.get(key), list) for key in ("missing", "duplicated", "unexpected"))
        and isinstance(teardown, list)
        and all(
            isinstance(item, dict) and _is_int(item.get("lane")) and isinstance(item.get("status"), str)
            for item in teardown
        )
    ):
        return False
    scope = ("FULL_SUITE", True) if full else ("EXPLICIT_NON_QUALIFYING", False)
    return (blob["selection_scope"], blob["qualifying_scope"]) == scope


def _campaign_code(name: str, raw: bytes, commit: str, probe: Probe) -> str | None:
    blob = _object(raw)
    if blob is None or not _campaign_typed(blob, name == "full_campaign"):
        return "ARTEFACT_KIND_MISMATCH"
    if probe.subject and blob["head"] != commit:
        return "ARTEFACT_SUBJECT_MISMATCH"
    counts, union, teardown = blob["counts"], blob["union"], blob["teardown"]
    passed = (
        blob["status"] == "PASS"
        and blob["mode"] == "FOUR_LANE"
        and blob["lanes_admitted"] == 4
        and blob["lanes_run"] == 4
        and counts["tests"] > 0
        and counts["skipped"] == 0
        and counts["errors"] == 0
        and counts["failures"] == 0
        and not union["missing"]
        and not union["duplicated"]
        and not union["unexpected"]
        and union["collected"] == union["executed"] == counts["tests"]
        and sorted(item["lane"] for item in teardown) == [1, 2, 3, 4]
        and all(item["status"] == "PASS" for item in teardown)
    )
    return None if passed else "ARTEFACT_RESULT_NOT_PASS"


def _attachments_code(entries: list[Any], root: Path, probe: Probe) -> str | None:
    seen: set[tuple[int, str]] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"lane", "name", "sha256"}:
            return "ARTEFACT_KIND_MISMATCH"
        lane, name = entry["lane"], entry["name"]
        if not _is_int(lane) or not isinstance(name, str):
            return "ARTEFACT_KIND_MISMATCH"
        if (lane, name) not in REQUIRED_ATTACHMENTS or (lane, name) in seen:
            return "ARTEFACT_KIND_MISMATCH"
        seen.add((lane, name))
        code, _ = _cited_bytes(root, entry["sha256"], name.rsplit(".", 1)[-1], probe)
        if code is not None:
            return code
    return None if seen == REQUIRED_ATTACHMENTS else "ARTEFACT_ABSENT"


def _step_code(
    name: str,
    step: Any,
    commit: str,
    root: Path,
    outcome: str | None,
    probe: Probe,
) -> str | None:
    """Head first, then the byte checks of the same step."""
    if not isinstance(step, dict) or set(step) != STEP_KEYS[name]:
        return HEAD_CODE[name]
    compared = probe.reviewed_head or name != "review"
    if compared and step[STEP_HEAD[name]] != commit:
        return HEAD_CODE[name]
    cited = step[STEP_DIGEST[name]]
    if name == "review":
        if not _is_hex(step["outcome_sha256"], 64) or not _is_hex(cited, 64):
            return "ARTEFACT_ABSENT"
        if probe.outcome and outcome != f"{ARTEFACT_DIR}/{cited}.json":
            return "OUTCOME_MISMATCH"
        raw = _regular_bytes(root, f"{ARTEFACT_DIR}/{cited}.json")
        if raw is None:
            return "ARTEFACT_ABSENT"
        if probe.digest and sha256(raw) != cited:
            return "OUTCOME_MISMATCH"
        return _receipt_code(raw, commit, step, probe)
    if name in ("full_campaign", "distinct_check") and not isinstance(step["attachments"], list):
        return HEAD_CODE[name]
    code, raw = _cited_bytes(root, cited, "json", probe)
    if code is not None:
        return code
    if name in ("cell_scan", "path_scan"):
        return _scan_report_code(name, raw, commit, probe)
    if name == "pre_campaign_gate":
        return _gate_code(raw, commit, probe)
    if name == "route_proofs":
        return _routes_code(raw, commit, probe)
    code = _campaign_code(name, raw, commit, probe)
    if code is not None:
        return code
    return _attachments_code(step["attachments"], root, probe)


def oracle(
    kind: str,
    root: Path,
    manifest_rel: str,
    outcome: str | None = None,
    probe: Probe = FULL,
) -> dict[str, Any]:
    """Reference result of one scanner invocation on a directory."""

    def result(base: dict[str, Any], commit: str | None, missing: list[str], checked: list[str]) -> dict[str, Any]:
        payload = dict(base)
        if kind == "roles":
            payload.update(kind="roles_scan", scanned_head=commit, missing=missing, checked=checked)
        return payload

    if probe.path and manifest_rel != MANIFEST_REL:
        return result(fail("HISTORICAL_CYCLE_REJECTED"), None, [], [])
    raw = _regular_bytes(root, manifest_rel)
    document = _object(raw) if raw is not None else None
    if document is None or not _text(document.get("cycle_id")):
        return result(fail("CYCLE_ID_ABSENT"), None, [], [])
    commit = document.get("qualifying_commit")
    if not _is_hex(commit, 40):
        return result(fail("ARTEFACT_SUBJECT_MISMATCH"), None, [], [])
    assert isinstance(commit, str)
    if kind in ("cell", "path"):
        name = f"{kind}_scan"
        step = document.get(name)
        if step is None:
            return dict(NOT_READY)
        code = _step_code(name, step, commit, root, None, probe)
        return dict(PASS) if code is None else fail(code)
    missing = [name for name in ROLE_STEPS if document.get(name) is None]
    if missing and not probe.precedence:
        return result(NOT_READY, commit, missing, [])
    checked: list[str] = []
    for name in ROLE_STEPS:
        step = document.get(name)
        if step is None:
            continue
        code = _step_code(name, step, commit, root, outcome, probe)
        if code is not None:
            return result(fail(code), commit, missing, checked)
        checked.append(name)
    return result(NOT_READY if missing else PASS, commit, missing, checked)


# --- fixture worlds ---------------------------------------------------------------


def cell_report(commit: str, **changes: Any) -> dict[str, Any]:
    report: dict[str, Any] = {
        "cells": 12,
        "cited_tests": 2,
        "collect_exit": 0,
        "counts": {"FIXED": 1, "N/A": 4, "PASS": 7},
        "decision": DECISIONS["cell_scan"],
        "errors": [],
        "kind": "cell_scan",
        "rows": 2,
        "scanned_head": commit,
        "status": "PASS",
    }
    report.update(changes)
    return report


def path_report(commit: str, **changes: Any) -> dict[str, Any]:
    report: dict[str, Any] = {
        "absent_paths": [],
        "change_set_files": 3,
        "commit": commit,
        "cycle_data_files": 2,
        "decision": DECISIONS["path_scan"],
        "errors": [],
        "files_with_rows": 1,
        "files_without_rows": 2,
        "functions_examined": 2,
        "inputs": {"inputs_tree": "c" * 40, "scripts/sample_parser.py": "d" * 64},
        "kind": "path_scan",
        "rows": 2,
        "scanned_head": commit,
        "status": "PASS",
    }
    report.update(changes)
    return report


def gate_raw(commit: str, **changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "base": OLD,
        "branch": "governed/unit",
        "failed_steps": [],
        "head": commit,
        "not_executed": [{"name": "mandatory-gates", "reason": "No local job graph."}],
        "status": "PASS",
        "steps": [
            {"command": "git rev-parse HEAD", "exit_code": 0, "name": "prove-head", "status": "PASS"},
            {"command": "ruff check .", "exit_code": 0, "name": "ruff", "status": "PASS"},
        ],
        "steps_failed": 0,
    }
    raw.update(changes)
    return raw


def review_receipt(commit: str, outcome_sha256: str, **changes: Any) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "blocking_dispositions": [],
        "declared_exception": "Reviewer and verifier are of the same provider, point 2.",
        "findings": {"advisory": 1, "blocking": 0},
        "head_sha": commit,
        "implementers": [
            {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"},
            {"agent": "Claude Code", "model": "claude-fable-5-2", "provider": "Anthropic"},
        ],
        "kind": "review_receipt",
        "outcome_sha256": outcome_sha256,
        "request_id": f"OCOR-DEV-REM-0066-{commit[:12]}-pre",
        "reviewer": {
            "agent": "Codex",
            "effort": "ultra",
            "model": "gpt-6.2-astra",
            "provider": "OpenAI",
        },
        "roles_decision": "CICLO-REM-0066 (2026-12-06)",
        "verdict": "NO_BLOCKING_FINDINGS",
        "verifier_excluded_providers": ["xAI", "Anthropic"],
    }
    receipt.update(changes)
    return receipt


def verification_receipt(head: str, **changes: Any) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "findings": {"critical": 0, "high": 0, "low": 0, "medium": 0},
        "head_sha": head,
        "kind": "verification_receipt",
        "result": "GO_FOR_EVIDENCE_SEAL",
        "verdict_id": f"OCOR-DEV-REM-0066-{head[:12]}-0",
        "verdict_sha256": "9" * 64,
        "verifier": {"agent": "Codex", "model": "default", "provider": "OpenAI"},
    }
    receipt.update(changes)
    return receipt


def route_jobs(workflow: str, route: str) -> list[dict[str, Any]]:
    """The jobs GitHub lists for a run of a workflow on a route.

    The names are those the archived proofs of pull requests 750 and 751
    recorded: a matrix job that is skipped as a whole keeps its template name.
    """
    aggregator = ROUTE_AGGREGATORS.get(workflow)
    if aggregator is None:
        return [{"conclusion": "success", "name": "tooling-policy"}]
    closure = workflow == ROUTE_WORKFLOWS[2]
    jobs: list[dict[str, Any]] = [{"conclusion": "success", "name": ROUTE_JOB}]
    if route == "full":
        if closure:
            jobs.extend({"conclusion": "success", "name": f"{CONDITIONAL_JOB} part {number}/5"} for number in range(1, 6))
            jobs.append({"conclusion": "success", "name": CONDITIONAL_JOB})
        jobs.extend({"conclusion": "success", "name": f"{aggregator} part {number}/4"} for number in range(1, 5))
        jobs.append({"conclusion": "success", "name": aggregator})
        return jobs
    jobs.append({"conclusion": "success", "name": aggregator})
    jobs.append({"conclusion": "skipped", "name": aggregator + " part ${{ matrix.part }}/4"})
    if closure:
        jobs.append({"conclusion": "skipped", "name": CONDITIONAL_JOB + " part ${{ matrix.part }}/5"})
        jobs.append({"conclusion": "skipped", "name": CONDITIONAL_JOB})
    return jobs


def _run(identifier: int, workflow: str, conclusion: str = "success", route: str = "state_only") -> dict[str, Any]:
    return {
        "conclusion": conclusion,
        "duration_seconds": 258,
        "id": identifier,
        "jobs": route_jobs(workflow, route),
        "workflow": workflow,
    }


def route_proofs(commit: str, **changes: Any) -> dict[str, Any]:
    descriptor: dict[str, Any] = {
        "head": commit,
        "kind": "route_proofs",
        "probe_base": "e" * 40,
        "probe_base_files": list(PROBE_BASE_FILES),
        "pull_requests": [
            {
                "changed_files": ["reports/development/ITERATION_LOG.md"],
                "head": "f" * 40,
                "number": 901,
                "observed_route": "state_only",
                "runs": [_run(1001 + index, workflow) for index, workflow in enumerate(ROUTE_WORKFLOWS)],
            },
            {
                "changed_files": ["scripts/run_state_only_ci_path.py"],
                "head": "1" * 40,
                "number": 902,
                "observed_route": "full",
                "runs": [_run(1011 + index, workflow, route="full") for index, workflow in enumerate(ROUTE_WORKFLOWS)],
            },
        ],
    }
    descriptor.update(changes)
    return descriptor


def campaign_result(commit: str, full: bool, **changes: Any) -> dict[str, Any]:
    tests = 5826 if full else 410
    result: dict[str, Any] = {
        "admission_level": "FOUR_LANE",
        "counts": {"errors": 0, "failures": 0, "skipped": 0, "tests": tests},
        "head": commit,
        "lanes": [{"lane": lane, "mounts": ["/home/example/tools"]} for lane in (1, 2, 3, 4)],
        "lanes_admitted": 4,
        "lanes_run": 4,
        "mode": "FOUR_LANE",
        "qualifying_scope": full,
        "selection": ["tests/"] if full else ["tests/tasks/test_ocor_dev_0048.py"],
        "selection_scope": "FULL_SUITE" if full else "EXPLICIT_NON_QUALIFYING",
        "status": "PASS",
        "teardown": [{"lane": lane, "sandbox_found": True, "status": "PASS"} for lane in (1, 2, 3, 4)],
        "total_duration_seconds": 1889.696,
        "union": {
            "collected": tests,
            "duplicated": [],
            "executed": tests,
            "lanes": [1, 2, 3, 4],
            "missing": [],
            "unexpected": [],
        },
    }
    result.update(changes)
    return result


class World:
    """One manifest and its artefact files, built with real digests."""

    def __init__(self, commit: str = Q) -> None:
        self.commit = commit
        self.files: dict[str, bytes] = {}
        self.special: dict[str, str] = {}
        self.manifest: dict[str, Any] = {name: None for name in STEP_KEYS}
        self.manifest["cycle_id"] = "assigned-cycle-1"
        self.manifest["qualifying_commit"] = commit
        self.manifest_rel = MANIFEST_REL
        self.raw_manifest: bytes | None = None
        self.outcome: str | None = None
        self.relocated = False

    def put(self, raw: bytes, extension: str = "json") -> str:
        cited = sha256(raw)
        self.files[f"{cited}.{extension}"] = raw
        return cited

    def attachments(self, tag: str) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for lane, name in sorted(REQUIRED_ATTACHMENTS):
            raw = f"{tag} {self.commit} lane {lane} {name}\n".encode()
            cited = self.put(raw, name.rsplit(".", 1)[-1])
            entries.append({"lane": lane, "name": name, "sha256": cited})
        return entries

    def default_blob(self, name: str, commit: str | None = None) -> dict[str, Any]:
        subject = commit or self.commit
        if name == "cell_scan":
            return cell_report(subject)
        if name == "path_scan":
            return path_report(subject)
        if name == "pre_campaign_gate":
            return gate_raw(subject)
        if name == "review":
            return review_receipt(subject, "7" * 64)
        if name == "route_proofs":
            return route_proofs(subject)
        return campaign_result(subject, name == "full_campaign")

    def cite(self, name: str, blob: Any = None, raw: bytes | None = None) -> World:
        """Cite a step with the true digest of its bytes. The head stays the commit."""
        if raw is None:
            raw = canonical(self.default_blob(name) if blob is None else blob)
        cited = self.put(raw)
        previous = self.manifest.get(name)
        step: dict[str, Any] = {STEP_HEAD[name]: self.commit, STEP_DIGEST[name]: cited}
        if name == "review":
            step["outcome_sha256"] = "7" * 64
            self.outcome = f"{ARTEFACT_DIR}/{cited}.json"
        if name in ("full_campaign", "distinct_check"):
            step["attachments"] = (
                previous["attachments"] if isinstance(previous, dict) else self.attachments(name)
            )
        self.manifest[name] = step
        return self

    def through(self, last: str | None) -> World:
        """Cite every step of the roles order up to and including ``last``."""
        if last is None:
            return self
        for name in ROLE_STEPS:
            self.cite(name)
            if name == last:
                break
        return self

    def cited_name(self, name: str) -> str:
        return f"{self.manifest[name][STEP_DIGEST[name]]}.json"


def complete(commit: str = Q) -> World:
    return World(commit).through("distinct_check")


def materialise(world: World, root: Path) -> None:
    target = root / world.manifest_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(canonical(world.manifest) if world.raw_manifest is None else world.raw_manifest)
    artefacts = root / ARTEFACT_DIR
    artefacts.mkdir(parents=True, exist_ok=True)
    for name, raw in world.files.items():
        (artefacts / name).write_bytes(raw)
    for name, how in world.special.items():
        path = artefacts / name
        if path.exists() or path.is_symlink():
            path.unlink()
        if how == "absent":
            continue
        if how == "directory":
            path.mkdir()
        elif how.startswith("symlink:"):
            path.symlink_to(how.split(":", 1)[1])
    if world.relocated:
        outside = root.parent / f"{root.name}-outside"
        artefacts.rename(outside)
        artefacts.symlink_to(outside, target_is_directory=True)


# --- defects: one function for each class of the acceptance matrix ---------------


def _recite(world: World, name: str, raw: bytes) -> None:
    """Replace the bytes of a step and cite their true digest."""
    world.cite(name, raw=raw)


def defect(world: World, name: str, what: str) -> None:
    step = world.manifest[name]
    if what == "absent":
        del world.files[world.cited_name(name)]
    elif what == "digest":
        world.files[world.cited_name(name)] += b" "
    elif what == "unreadable":
        _recite(world, name, b"\xff\xfe not json")
    elif what == "kind":
        other = "path_scan" if name != "path_scan" else "cell_scan"
        _recite(world, name, canonical(world.default_blob(other)))
    elif what == "subject":
        _recite(world, name, canonical(world.default_blob(name, OLD)))
    elif what == "result":
        _recite(world, name, canonical(_failing(world, name)))
    elif what == "head":
        step[STEP_HEAD[name]] = OLD
    elif what == "shape":
        step["note"] = "extra"
    elif what == "workstation":
        step[STEP_DIGEST[name]] = "/home/example/blob.json"
    else:
        raise AssertionError(what)


def _failing(world: World, name: str) -> dict[str, Any]:
    if name == "cell_scan":
        return cell_report(
            world.commit, status="FAIL", errors=["row 0 strict_decoding empty"], collect_exit=None
        )
    if name == "path_scan":
        return path_report(world.commit, status="FAIL", errors=["function without a row: a.py::f"])
    if name == "pre_campaign_gate":
        return gate_raw(world.commit, status="FAIL", failed_steps=["ruff"])
    if name == "review":
        return review_receipt(
            world.commit,
            "7" * 64,
            reviewer={"agent": "Cursor", "effort": "xhigh", "model": "grok", "provider": "xai"},
        )
    if name == "route_proofs":
        descriptor = route_proofs(world.commit)
        descriptor["pull_requests"][0]["observed_route"] = "full"
        return descriptor
    result = campaign_result(world.commit, name == "full_campaign")
    result["counts"]["skipped"] = 1
    return result


DEFECT_CODE = {
    "absent": "ARTEFACT_ABSENT",
    "digest": "ARTEFACT_DIGEST_MISMATCH",
    "unreadable": "ARTEFACT_KIND_MISMATCH",
    "kind": "ARTEFACT_KIND_MISMATCH",
    "subject": "ARTEFACT_SUBJECT_MISMATCH",
    "result": "ARTEFACT_RESULT_NOT_PASS",
    "workstation": "ARTEFACT_ABSENT",
}


def defect_code(name: str, what: str) -> str:
    """The literal code of the acceptance matrix for one defect of one step."""
    if what in ("head", "shape"):
        return HEAD_CODE[name]
    if name == "review" and what == "digest":
        return "OUTCOME_MISMATCH"
    return DEFECT_CODE[what]


@dataclass(frozen=True)
class Case:
    name: str
    kind: str
    build: Callable[[], World]
    expected: dict[str, Any] | None = None
    outcome: str | None = "cited"


def _with(world: World, change: Callable[[World], Any]) -> World:
    change(world)
    return world


def _set(world: World, name: str, value: Any) -> None:
    world.manifest[name] = value


def _field(world: World, name: str, key: str, value: Any) -> None:
    world.manifest[name][key] = value


def _historical(world: World) -> None:
    world.manifest_rel = HISTORICAL_REL


def named_cases() -> list[Case]:
    """The rows of the acceptance matrix, each with its literal result."""
    return [
        Case("cell-pass", "cell", complete, dict(PASS)),
        Case("path-pass", "path", complete, dict(PASS)),
        Case("historical-path", "cell", lambda: _with(complete(), _historical), fail("HISTORICAL_CYCLE_REJECTED")),
        Case("cell-not-ready", "cell", lambda: _with(complete(), lambda w: _set(w, "cell_scan", None)), dict(NOT_READY)),
        Case(
            "cell-subject-mismatch",
            "cell",
            lambda: _with(complete(), lambda w: defect(w, "cell_scan", "head")),
            fail("ARTEFACT_SUBJECT_MISMATCH"),
        ),
        Case(
            "blob-subject-mismatch",
            "path",
            lambda: _with(complete(), lambda w: defect(w, "path_scan", "subject")),
            fail("ARTEFACT_SUBJECT_MISMATCH"),
        ),
        Case(
            "blob-absent",
            "cell",
            lambda: _with(complete(), lambda w: defect(w, "cell_scan", "absent")),
            fail("ARTEFACT_ABSENT"),
        ),
        Case(
            "cycle-id-absent",
            "roles",
            lambda: _with(complete(), lambda w: _set(w, "cycle_id", "")),
            fail("CYCLE_ID_ABSENT"),
        ),
        Case("review-absent", "roles", lambda: _with(complete(), lambda w: _set(w, "review", None)), dict(NOT_READY)),
        Case(
            "reviewed-head-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "review", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "distinct-not-ready",
            "roles",
            lambda: _with(complete(), lambda w: _set(w, "distinct_check", None)),
            dict(NOT_READY),
        ),
        Case(
            "gate-head-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "pre_campaign_gate", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "workstation-path",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "review", "workstation")),
            fail("ARTEFACT_ABSENT"),
        ),
        Case("roles-pass", "roles", complete, dict(PASS)),
        Case("second-commit-cell-pass", "cell", lambda: complete(SECOND_Q), dict(PASS)),
        Case("second-commit-path-pass", "path", lambda: complete(SECOND_Q), dict(PASS)),
        Case("second-commit-roles-pass", "roles", lambda: complete(SECOND_Q), dict(PASS)),
        Case("path-not-ready", "path", lambda: _with(complete(), lambda w: _set(w, "path_scan", None)), dict(NOT_READY)),
        Case("historical-path-path", "path", lambda: _with(complete(), _historical), fail("HISTORICAL_CYCLE_REJECTED")),
        Case("historical-path-roles", "roles", lambda: _with(complete(), _historical), fail("HISTORICAL_CYCLE_REJECTED")),
        Case(
            "cell-digest-mismatch",
            "cell",
            lambda: _with(complete(), lambda w: defect(w, "cell_scan", "digest")),
            fail("ARTEFACT_DIGEST_MISMATCH"),
        ),
        Case(
            "path-digest-mismatch",
            "path",
            lambda: _with(complete(), lambda w: defect(w, "path_scan", "digest")),
            fail("ARTEFACT_DIGEST_MISMATCH"),
        ),
        Case(
            "roles-gate-digest-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "pre_campaign_gate", "digest")),
            fail("ARTEFACT_DIGEST_MISMATCH"),
        ),
        Case(
            "cell-cites-the-path-report",
            "cell",
            lambda: _with(complete(), lambda w: defect(w, "cell_scan", "kind")),
            fail("ARTEFACT_KIND_MISMATCH"),
        ),
        Case(
            "path-cites-the-cell-report",
            "path",
            lambda: _with(complete(), lambda w: defect(w, "path_scan", "kind")),
            fail("ARTEFACT_KIND_MISMATCH"),
        ),
        Case(
            "cell-report-fail",
            "cell",
            lambda: _with(complete(), lambda w: defect(w, "cell_scan", "result")),
            fail("ARTEFACT_RESULT_NOT_PASS"),
        ),
        Case(
            "path-report-pass-with-errors",
            "path",
            lambda: _with(
                complete(),
                lambda w: _recite(w, "path_scan", canonical(path_report(w.commit, errors=["row without a function: a.py::f"]))),
            ),
            fail("ARTEFACT_RESULT_NOT_PASS"),
        ),
        Case(
            "path-report-without-inputs",
            "path",
            lambda: _with(
                complete(),
                lambda w: _recite(w, "path_scan", canonical(path_report(w.commit, inputs={"inputs_tree": "c" * 40}))),
            ),
            fail("ARTEFACT_RESULT_NOT_PASS"),
        ),
        Case(
            "roles-first-moment",
            "roles",
            lambda: World().through("review"),
            dict(NOT_READY),
        ),
        Case(
            "roles-first-moment-with-route-proofs",
            "roles",
            lambda: World().through("route_proofs"),
            dict(NOT_READY),
        ),
        Case(
            "missing-campaign-does-not-hide-the-gate-head",
            "roles",
            lambda: _with(World().through("review"), lambda w: defect(w, "pre_campaign_gate", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "missing-campaign-does-not-hide-the-absent-receipt",
            "roles",
            lambda: _with(
                complete(),
                lambda w: (
                    defect(w, "review", "absent"),
                    defect(w, "distinct_check", "head"),
                    _set(w, "full_campaign", None),
                ),
            ),
            fail("ARTEFACT_ABSENT"),
        ),
        Case("outcome-argument-absent", "roles", complete, fail("OUTCOME_MISMATCH"), outcome=None),
        Case(
            "outcome-argument-of-another-path",
            "roles",
            complete,
            fail("OUTCOME_MISMATCH"),
            outcome="copy",
        ),
        Case(
            "outcome-with-other-bytes",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "review", "digest")),
            fail("OUTCOME_MISMATCH"),
        ),
        Case(
            "receipt-of-another-commit",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "review", "subject")),
            fail("ARTEFACT_SUBJECT_MISMATCH"),
        ),
        Case(
            "review-and-receipt-of-another-commit",
            "roles",
            lambda: _with(
                complete(), lambda w: (defect(w, "review", "subject"), defect(w, "review", "head"))
            ),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "route-proofs-head-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "route_proofs", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "full-campaign-head-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "full_campaign", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "distinct-check-head-mismatch",
            "roles",
            lambda: _with(complete(), lambda w: defect(w, "distinct_check", "head")),
            fail("REVIEWED_HEAD_MISMATCH"),
        ),
        Case(
            "roles-scan-and-verification-are-not-read",
            "roles",
            lambda: _with(
                complete(),
                lambda w: (_set(w, "roles_scan", "not read"), _set(w, "verification", ["not read"])),
            ),
            dict(PASS),
        ),
    ]


ROLES_MISSING = {
    "review-absent": ["review"],
    "distinct-not-ready": ["distinct_check"],
    "roles-first-moment": ["route_proofs", "full_campaign", "distinct_check"],
    "roles-first-moment-with-route-proofs": ["full_campaign", "distinct_check"],
    "missing-campaign-does-not-hide-the-gate-head": [
        "route_proofs",
        "full_campaign",
        "distinct_check",
    ],
    "missing-campaign-does-not-hide-the-absent-receipt": ["full_campaign"],
}
ROLES_CHECKED = {
    "roles-pass": list(ROLE_STEPS),
    "roles-first-moment": ["cell_scan", "path_scan", "pre_campaign_gate", "review"],
    "roles-first-moment-with-route-proofs": [
        "cell_scan",
        "path_scan",
        "pre_campaign_gate",
        "review",
        "route_proofs",
    ],
    "missing-campaign-does-not-hide-the-gate-head": ["cell_scan", "path_scan"],
    "gate-head-mismatch": ["cell_scan", "path_scan"],
    "reviewed-head-mismatch": ["cell_scan", "path_scan", "pre_campaign_gate"],
}


def _mutated(change: Callable[[World], Any]) -> Callable[[], World]:
    return lambda: _with(complete(), change)


def _manifest_bytes(raw: bytes) -> Callable[[], World]:
    def build() -> World:
        world = complete()
        world.raw_manifest = raw
        return world

    return build


def _blob_bytes(name: str, raw: bytes) -> Callable[[], World]:
    return _mutated(lambda world: _recite(world, name, raw))


def _blob(name: str, **changes: Any) -> Callable[[], World]:
    def change(world: World) -> None:
        blob = world.default_blob(name)
        for key, value in changes.items():
            if value is _DROP:
                del blob[key]
            else:
                blob[key] = value
        _recite(world, name, canonical(blob))

    return _mutated(change)


_DROP = object()
_NESTED = b"[" * 200000 + b"]" * 200000


def _nested(containers: int) -> str:
    """A JSON text of that many nested lists."""
    return "[" * containers + "]" * containers


def manifest_classes() -> Iterator[tuple[str, Callable[[], World]]]:
    """Malformed manifests. Every kind of scanner reads each of them."""
    text = canonical(complete().manifest).decode()
    yield "manifest-not-utf8", _manifest_bytes(b"\xff\xfe" + text.encode())
    yield "manifest-not-json", _manifest_bytes(b"{")
    yield "manifest-empty", _manifest_bytes(b"")
    yield "manifest-nan", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": NaN').encode())
    yield "manifest-infinity", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": [-Infinity]').encode())
    yield "manifest-overflowing-number", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": 1e999').encode())
    yield "manifest-duplicate-key", _manifest_bytes(text.replace('"cycle_id":', '"cycle_id": "x", "cycle_id":', 1).encode())
    yield "manifest-lone-surrogate", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": "\\ud800"').encode())
    yield "manifest-lone-surrogate-key", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": {"\\udfff": 1}').encode())
    yield "manifest-list", _manifest_bytes(b"[]\n")
    yield "manifest-string", _manifest_bytes(b'"manifest"\n')
    yield "manifest-deep-nesting", _manifest_bytes(_NESTED)
    yield "manifest-nesting-of-600", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": ' + _nested(600)).encode())
    yield "manifest-nesting-above-the-limit", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": ' + _nested(DEPTH_LIMIT)).encode())
    yield "manifest-nesting-at-the-limit", _manifest_bytes(text.replace('"roles_scan": null', '"roles_scan": ' + _nested(DEPTH_LIMIT - 1)).encode())
    for label, value in (
        ("none", None),
        ("number", 5),
        ("boolean", True),
        ("list", ["assigned-cycle-1"]),
        ("object", {"id": "assigned-cycle-1"}),
        ("blank", " \t"),
    ):
        yield f"cycle-id-{label}", _mutated(lambda world, value=value: _set(world, "cycle_id", value))
    for label, value in (
        ("none", None),
        ("number", 0),
        ("boolean", True),
        ("short", "a" * 39),
        ("long", "a" * 41),
        ("uppercase", "A" * 40),
        ("not-hexadecimal", "g" * 40),
        ("not-ascii", "１" * 40),
        ("empty", ""),
        ("list", [Q]),
    ):
        yield f"commit-{label}", _mutated(lambda world, value=value: _set(world, "qualifying_commit", value))


def _manifest_file(how: str) -> Callable[[], World]:
    def build() -> World:
        world = complete()
        world.special["../current_cycle.json"] = how
        return world

    return build


def _relocated() -> World:
    world = complete()
    world.relocated = True
    return world


def step_classes(name: str) -> Iterator[tuple[str, Callable[[], World]]]:
    """Malformed step objects and cited digests of one step."""
    for label, value in (
        ("string", "PASS"),
        ("list", []),
        ("number", 1),
        ("boolean", True),
        ("empty-object", {}),
    ):
        yield f"{name}-step-{label}", _mutated(lambda world, value=value: _set(world, name, value))
    head = STEP_HEAD[name]
    for label, value in (("none", None), ("number", 1), ("list", [Q]), ("uppercase", Q.upper())):
        yield f"{name}-head-{label}", _mutated(lambda world, value=value: _field(world, name, head, value))
    yield f"{name}-head-key-missing", _mutated(lambda world: world.manifest[name].pop(head))
    yield f"{name}-extra-key", _mutated(lambda world: defect(world, name, "shape"))
    cited = STEP_DIGEST[name]
    yield f"{name}-digest-key-missing", _mutated(lambda world: world.manifest[name].pop(cited))
    for label, value in (
        ("none", None),
        ("number", 7),
        ("boolean", False),
        ("list", ["7" * 64]),
        ("empty", ""),
        ("short", "7" * 63),
        ("long", "7" * 65),
        ("uppercase", "A" * 64),
        ("not-ascii", "７" * 64),
        ("tmp-path", "/tmp/blob.json"),
        ("traversal", "../" * 21 + "x"),
    ):
        yield f"{name}-digest-{label}", _mutated(lambda world, value=value: _field(world, name, cited, value))
    if name == "review":
        for label, value in (
            ("none", None),
            ("number", 7),
            ("short", "7" * 63),
            ("uppercase", "F" * 64),
            ("home-path", "/home/example/outcome.json"),
        ):
            yield f"review-outcome-digest-{label}", _mutated(
                lambda world, value=value: _field(world, "review", "outcome_sha256", value)
            )
        yield "review-outcome-digest-key-missing", _mutated(lambda world: world.manifest["review"].pop("outcome_sha256"))


def _special(name: str, how: str) -> Callable[[], World]:
    def change(world: World) -> None:
        cited = world.cited_name(name)
        del world.files[cited]
        world.special[cited] = how

    return _mutated(change)


def _padded(name: str, size: int) -> Callable[[], World]:
    def change(world: World) -> None:
        raw = canonical(world.default_blob(name))
        _recite(world, name, raw + b" " * (size - len(raw)))

    return _mutated(change)


def blob_classes(name: str) -> Iterator[tuple[str, Callable[[], World]]]:
    """Unreadable, mistyped and out-of-contract bytes under a true digest."""
    yield f"{name}-file-is-a-directory", _special(name, "directory")
    yield f"{name}-file-is-a-link-outside", _special(name, "symlink:/etc/hostname")
    yield f"{name}-file-is-a-link-inside", _special(name, "symlink:../current_cycle.json")
    yield f"{name}-at-the-ceiling", _padded(name, CEILING)
    yield f"{name}-above-the-ceiling", _padded(name, CEILING + 1)
    yield f"{name}-not-utf8", _blob_bytes(name, b"\xff\xfe{}")
    yield f"{name}-not-json", _blob_bytes(name, b"{")
    yield f"{name}-empty", _blob_bytes(name, b"")
    yield f"{name}-list", _blob_bytes(name, b"[]\n")
    yield f"{name}-nan", _blob_bytes(name, b'{"kind": NaN}')
    yield f"{name}-nested-infinity", _blob_bytes(name, b'{"kind": [{"n": -Infinity}]}')
    yield f"{name}-lone-surrogate", _blob_bytes(name, b'{"kind": "\\udc00"}')
    yield f"{name}-duplicate-key", _blob_bytes(name, b'{"kind": 1, "kind": 2}')
    yield f"{name}-deep-nesting", _blob_bytes(name, _NESTED)
    yield f"{name}-nesting-of-600", _blob_bytes(name, ('{"kind": ' + _nested(600) + "}").encode())


_STATE_LOG = "reports/development/ITERATION_LOG.md"
_SAMPLE = "scripts/sample_parser.py"
# Path reports: the change of the report and the literal code. None is PASS.
PATH_RECORD_CASES: dict[str, dict[str, Any]] = {
    "path-absent-paths-missing": {"absent_paths": _DROP},
    "path-cycle-data-files-missing": {"cycle_data_files": _DROP},
    "path-absent-paths-string": {"absent_paths": "README.md"},
    "path-absent-paths-of-numbers": {"absent_paths": [1]},
    "path-absent-paths-unsorted": {"absent_paths": ["b.md", "a.md"], "change_set_files": 5},
    "path-absent-paths-twice": {"absent_paths": ["a.md", "a.md"], "change_set_files": 5},
    "path-absent-paths-blank-name": {"absent_paths": [" "], "change_set_files": 4},
    "path-cycle-data-files-list": {"cycle_data_files": [MANIFEST_REL, HISTORICAL_REL]},
    "path-cycle-data-files-boolean": {"cycle_data_files": True, "change_set_files": 2},
    "path-cycle-data-files-negative": {"cycle_data_files": -1, "change_set_files": 0},
    "path-cycle-data-files-real": {"cycle_data_files": 2.0},
    "path-three-cycle-data-files": {"cycle_data_files": 3, "change_set_files": 4},
    "path-input-omitted": {"change_set_files": 4},
    "path-more-inputs-than-the-change-set": {"change_set_files": 2},
    "path-input-listed-as-absent-too": {"absent_paths": [_SAMPLE], "change_set_files": 4},
    "path-manifest-among-the-inputs": {
        "inputs": {"inputs_tree": "c" * 40, MANIFEST_REL: "d" * 64, _SAMPLE: "d" * 64},
        "cycle_data_files": 1,
    },
    "path-one-absent-path-is-a-valid-record": {"absent_paths": ["README.md"], "change_set_files": 4, "files_without_rows": 3},
    "path-without-cycle-data-is-a-valid-record": {"cycle_data_files": 0, "change_set_files": 1, "files_without_rows": 0},
}
# Totals of a scan report: the step, the change of the report and, below, the literal code. None is PASS.
_NO_COUNTS = {"FIXED": 0, "N/A": 0, "PASS": 0}
SCAN_TOTAL_CASES: dict[str, tuple[str, dict[str, Any]]] = {
    "cell-totals-a-row-without-cells": ("cell_scan", {"rows": 1, "cells": 0, "cited_tests": 0, "counts": dict(_NO_COUNTS)}),
    "cell-totals-no-rows": ("cell_scan", {"rows": 0, "cells": 0, "cited_tests": 0, "counts": dict(_NO_COUNTS)}),
    "cell-totals-no-rows-and-cells": ("cell_scan", {"rows": 0}),
    "cell-totals-no-rows-with-a-cited-test": ("cell_scan", {"rows": 0, "cells": 0, "counts": dict(_NO_COUNTS)}),
    "cell-totals-five-cells-for-each-row": ("cell_scan", {"cells": 10, "counts": {"FIXED": 1, "N/A": 4, "PASS": 5}}),
    "cell-totals-seven-cells-for-each-row": ("cell_scan", {"cells": 14, "counts": {"FIXED": 1, "N/A": 4, "PASS": 9}}),
    "cell-totals-counts-below-the-cells": ("cell_scan", {"counts": {"FIXED": 1, "N/A": 4, "PASS": 6}}),
    "cell-totals-counts-above-the-cells": ("cell_scan", {"counts": {"FIXED": 1, "N/A": 4, "PASS": 8}}),
    "cell-totals-no-count": ("cell_scan", {"counts": dict(_NO_COUNTS)}),
    "cell-totals-no-cited-test": ("cell_scan", {"cited_tests": 0}),
    "cell-totals-three-rows-is-a-valid-record": ("cell_scan", {"rows": 3, "cells": 18, "cited_tests": 1, "counts": {"FIXED": 0, "N/A": 0, "PASS": 18}}),
    "path-totals-no-rows": ("path_scan", {"rows": 0}),
    "path-totals-fewer-rows-than-functions": ("path_scan", {"functions_examined": 3}),
    "path-totals-no-function": ("path_scan", {"functions_examined": 0}),
    "path-totals-no-file-with-rows": ("path_scan", {"files_with_rows": 0, "files_without_rows": 3}),
    "path-totals-more-files-than-functions": ("path_scan", {"files_with_rows": 3}),
    "path-totals-a-file-of-the-change-set-is-not-covered": ("path_scan", {"files_without_rows": 1}),
    "path-totals-more-sentences-than-files": ("path_scan", {"files_without_rows": 4}),
    "path-totals-rows-of-a-file-outside-the-change-set-is-a-valid-record": ("path_scan", {"files_with_rows": 2}),
    "path-totals-two-rows-of-one-function-is-a-valid-record": ("path_scan", {"rows": 3}),
}
SCAN_TOTAL_CODES: dict[str, str | None] = {
    label: None if label.endswith("-is-a-valid-record") else "ARTEFACT_RESULT_NOT_PASS" for label in SCAN_TOTAL_CASES
}
PATH_RECORD_CODES: dict[str, str | None] = {
    "path-absent-paths-missing": "ARTEFACT_KIND_MISMATCH",
    "path-cycle-data-files-missing": "ARTEFACT_KIND_MISMATCH",
    "path-absent-paths-string": "ARTEFACT_KIND_MISMATCH",
    "path-absent-paths-of-numbers": "ARTEFACT_KIND_MISMATCH",
    "path-absent-paths-unsorted": "ARTEFACT_KIND_MISMATCH",
    "path-absent-paths-twice": "ARTEFACT_KIND_MISMATCH",
    "path-absent-paths-blank-name": "ARTEFACT_KIND_MISMATCH",
    "path-cycle-data-files-list": "ARTEFACT_KIND_MISMATCH",
    "path-cycle-data-files-boolean": "ARTEFACT_KIND_MISMATCH",
    "path-cycle-data-files-negative": "ARTEFACT_KIND_MISMATCH",
    "path-cycle-data-files-real": "ARTEFACT_KIND_MISMATCH",
    "path-three-cycle-data-files": "ARTEFACT_RESULT_NOT_PASS",
    "path-input-omitted": "ARTEFACT_RESULT_NOT_PASS",
    "path-more-inputs-than-the-change-set": "ARTEFACT_RESULT_NOT_PASS",
    "path-input-listed-as-absent-too": "ARTEFACT_RESULT_NOT_PASS",
    "path-manifest-among-the-inputs": "ARTEFACT_RESULT_NOT_PASS",
    "path-one-absent-path-is-a-valid-record": None,
    "path-without-cycle-data-is-a-valid-record": None,
}


def _jobs(descriptor: dict[str, Any], conclusion: str, pulls: tuple[int, ...] = (0, 1), runs: tuple[int, ...] = (0, 1, 2)) -> None:
    for pull in pulls:
        for run in runs:
            for job in descriptor["pull_requests"][pull]["runs"][run]["jobs"]:
                job["conclusion"] = conclusion


def _job(descriptor: dict[str, Any], pull: int, run: int, name: str) -> dict[str, Any]:
    """The one job of that name in a run of the descriptor."""
    found = [job for job in descriptor["pull_requests"][pull]["runs"][run]["jobs"] if job["name"] == name]
    assert len(found) == 1, (pull, run, name)
    job: dict[str, Any] = found[0]
    return job


def _drop_job(descriptor: dict[str, Any], pull: int, run: int, name: str) -> None:
    descriptor["pull_requests"][pull]["runs"][run]["jobs"].remove(_job(descriptor, pull, run, name))


# Route proofs: the change of the descriptor. The literal codes are in ROUTE_PROOF_CODES.
ROUTE_PROOF_CASES: dict[str, Callable[[dict[str, Any]], Any]] = {
    "routes-probe-base-files-of-another-change": lambda d: d.update(probe_base_files=["README.md"]),
    "routes-probe-base-files-without-the-guard": lambda d: d.update(probe_base_files=list(PROBE_BASE_FILES[:3])),
    "routes-probe-base-files-without-a-workflow": lambda d: d.update(probe_base_files=list(PROBE_BASE_FILES[1:])),
    "routes-probe-base-files-with-a-code-file": lambda d: d.update(probe_base_files=[*PROBE_BASE_FILES, "scripts/run_state_only_ci_path.py"]),
    "routes-probe-base-file-listed-twice": lambda d: d.update(probe_base_files=[*PROBE_BASE_FILES, PROBE_BASE_FILES[0]]),
    "routes-probe-base-files-with-another-fourth-file": lambda d: d.update(probe_base_files=[*PROBE_BASE_FILES[:3], "scripts/run_state_only_ci_path.py"]),
    "routes-probe-base-file-twice-in-place-of-another": lambda d: d.update(probe_base_files=[PROBE_BASE_FILES[0], *PROBE_BASE_FILES[:3]]),
    "routes-probe-base-is-the-qualifying-commit": lambda d: d.update(probe_base=d["head"]),
    "routes-pull-head-is-the-qualifying-commit": lambda d: d["pull_requests"][0].update(head=d["head"]),
    "routes-pull-head-is-the-probe-base": lambda d: d["pull_requests"][1].update(head=d["probe_base"]),
    "routes-both-pulls-on-one-head": lambda d: d["pull_requests"][1].update(head=d["pull_requests"][0]["head"]),
    "routes-both-pulls-change-the-same-state-file": lambda d: d["pull_requests"][1].update(changed_files=[_STATE_LOG]),
    "routes-state-only-pull-changes-a-code-file": lambda d: d["pull_requests"][0].update(changed_files=["scripts/run_state_only_ci_path.py"]),
    "routes-state-only-pull-changes-two-state-files": lambda d: d["pull_requests"][0].update(changed_files=[_STATE_LOG, "reports/development/MODEL_HANDOFF.json"]),
    "routes-state-only-pull-changes-a-decision-request": lambda d: d["pull_requests"][0].update(changed_files=["reports/development/decision_requests/EXAMPLE.md"]),
    "routes-state-only-pull-changes-a-similar-name": lambda d: d["pull_requests"][0].update(changed_files=[_STATE_LOG + " "]),
    "routes-full-pull-changes-two-files": lambda d: d["pull_requests"][1].update(changed_files=["scripts/a.py", "scripts/b.py"]),
    "routes-full-pull-changes-a-document": lambda d: d["pull_requests"][1].update(changed_files=["docs/note.md"]),
    "routes-full-pull-changes-a-state-file-and-code": lambda d: d["pull_requests"][1].update(changed_files=[_STATE_LOG, "scripts/a.py"]),
    "routes-all-jobs-skipped": lambda d: _jobs(d, "skipped"),
    "routes-one-run-with-all-jobs-skipped": lambda d: _jobs(d, "skipped", (1,), (2,)),
    "routes-a-fourth-workflow-with-all-jobs-skipped": lambda d: d["pull_requests"][1]["runs"].append(
        dict(_run(1099, "OCOR tooling bootstrap"), jobs=[{"conclusion": "skipped", "name": "tooling-policy"}])
    ),
    "routes-a-job-failed-in-a-successful-run": lambda d: d["pull_requests"][1]["runs"][1]["jobs"][1].update(conclusion="failure"),
    "routes-a-job-cancelled": lambda d: d["pull_requests"][0]["runs"][0]["jobs"][1].update(conclusion="cancelled"),
    "routes-a-job-conclusion-in-upper-case": lambda d: d["pull_requests"][0]["runs"][0]["jobs"][0].update(conclusion="SUCCESS"),
    "routes-classify-job-skipped": lambda d: d["pull_requests"][0]["runs"][0].update(jobs=[{"conclusion": "skipped", "name": ROUTE_JOB}, {"conclusion": "success", "name": "aggregate"}]),
    "routes-classify-job-absent-from-a-route-workflow": lambda d: d["pull_requests"][1]["runs"][2].update(jobs=[{"conclusion": "success", "name": "aggregate"}]),
    "routes-a-route-workflow-is-missing": lambda d: d["pull_requests"][0]["runs"].pop(1),
    "routes-a-route-workflow-of-another-name": lambda d: d["pull_requests"][0]["runs"][1].update(workflow="OCOR tooling bootstrap"),
    "routes-a-workflow-listed-twice": lambda d: d["pull_requests"][0]["runs"].append(dict(d["pull_requests"][0]["runs"][0], id=1099)),
    "routes-run-id-shared-by-the-two-pulls": lambda d: d["pull_requests"][1]["runs"][0].update(id=1001),
    "routes-with-a-fourth-workflow-is-a-valid-proof": lambda d: d["pull_requests"][1]["runs"].append(_run(1099, "OCOR tooling bootstrap")),
    # The jobs show the route: the pull requests are 0 (state only) and 1 (full), the runs 0, 1 and 2 (closure).
    "routes-full-pull-with-the-jobs-of-the-state-only-route": lambda d: [run.update(jobs=route_jobs(run["workflow"], "state_only")) for run in d["pull_requests"][1]["runs"]],
    "routes-full-pull-with-one-run-of-the-state-only-route": lambda d: d["pull_requests"][1]["runs"][0].update(jobs=route_jobs(ROUTE_WORKFLOWS[0], "state_only")),
    "routes-state-only-pull-with-the-jobs-of-the-full-route": lambda d: [run.update(jobs=route_jobs(run["workflow"], "full")) for run in d["pull_requests"][0]["runs"]],
    "routes-state-only-pull-with-one-run-of-the-full-route": lambda d: d["pull_requests"][0]["runs"][2].update(jobs=route_jobs(ROUTE_WORKFLOWS[2], "full")),
    "routes-full-pull-with-only-the-classifier-and-a-skipped-part": lambda d: d["pull_requests"][1]["runs"][1].update(
        jobs=[{"conclusion": "success", "name": ROUTE_JOB}, {"conclusion": "skipped", "name": "delivery-activation part 1/4"}]
    ),
    "routes-full-pull-without-one-part": lambda d: _drop_job(d, 1, 0, "rccad-methodology part 3/4"),
    "routes-full-pull-with-one-part-skipped": lambda d: _job(d, 1, 1, "delivery-activation part 2/4").update(conclusion="skipped"),
    "routes-full-pull-with-one-part-listed-twice": lambda d: d["pull_requests"][1]["runs"][0]["jobs"].append({"conclusion": "success", "name": "rccad-methodology part 4/4"}),
    "routes-full-pull-with-a-fifth-part": lambda d: d["pull_requests"][1]["runs"][0]["jobs"].append({"conclusion": "success", "name": "rccad-methodology part 5/4"}),
    "routes-full-pull-with-the-template-part-skipped-too": lambda d: d["pull_requests"][1]["runs"][0]["jobs"].append({"conclusion": "skipped", "name": "rccad-methodology part ${{ matrix.part }}/4"}),
    "routes-full-pull-without-the-aggregator": lambda d: _drop_job(d, 1, 0, "rccad-methodology"),
    "routes-full-pull-with-the-aggregator-skipped": lambda d: _job(d, 1, 2, "validation-closure").update(conclusion="skipped"),
    "routes-full-pull-with-the-aggregator-listed-twice": lambda d: d["pull_requests"][1]["runs"][1]["jobs"].append({"conclusion": "success", "name": "delivery-activation"}),
    "routes-full-pull-with-the-aggregator-of-another-workflow": lambda d: _job(d, 1, 0, "rccad-methodology").update(name="delivery-activation"),
    "routes-full-closure-without-one-conditional-part": lambda d: _drop_job(d, 1, 2, CONDITIONAL_JOB + " part 5/5"),
    "routes-full-closure-without-the-conditional-aggregator": lambda d: _drop_job(d, 1, 2, CONDITIONAL_JOB),
    "routes-full-closure-with-the-conditional-aggregator-skipped": lambda d: _job(d, 1, 2, CONDITIONAL_JOB).update(conclusion="skipped"),
    "routes-full-rccad-with-a-conditional-job": lambda d: d["pull_requests"][1]["runs"][0]["jobs"].append({"conclusion": "success", "name": CONDITIONAL_JOB}),
    "routes-state-only-pull-without-the-aggregator": lambda d: _drop_job(d, 0, 1, "delivery-activation"),
    "routes-state-only-pull-with-the-aggregator-skipped": lambda d: _job(d, 0, 0, "rccad-methodology").update(conclusion="skipped"),
    "routes-state-only-pull-without-a-listed-part": lambda d: _drop_job(d, 0, 0, "rccad-methodology part ${{ matrix.part }}/4"),
    "routes-state-only-pull-with-a-part-that-ran": lambda d: d["pull_requests"][0]["runs"][0]["jobs"].append({"conclusion": "success", "name": "rccad-methodology part 1/4"}),
    "routes-state-only-closure-with-a-conditional-part-that-ran": lambda d: d["pull_requests"][0]["runs"][2]["jobs"].append({"conclusion": "success", "name": CONDITIONAL_JOB + " part 1/5"}),
    "routes-state-only-closure-with-the-conditional-aggregator-that-ran": lambda d: _job(d, 0, 2, CONDITIONAL_JOB).update(conclusion="success"),
    "routes-state-only-with-the-four-parts-skipped-is-a-valid-proof": lambda d: d["pull_requests"][0]["runs"][0].update(
        jobs=[
            {"conclusion": "success", "name": ROUTE_JOB},
            {"conclusion": "success", "name": "rccad-methodology"},
            *({"conclusion": "skipped", "name": f"rccad-methodology part {number}/4"} for number in (1, 2, 3, 4)),
        ]
    ),
    "routes-state-only-closure-without-the-conditional-jobs-is-a-valid-proof": lambda d: (
        _drop_job(d, 0, 2, CONDITIONAL_JOB),
        _drop_job(d, 0, 2, CONDITIONAL_JOB + " part ${{ matrix.part }}/5"),
    ),
    "routes-full-pull-with-the-jobs-in-another-order-is-a-valid-proof": lambda d: d["pull_requests"][1]["runs"][2]["jobs"].reverse(),
    "routes-full-pull-with-another-job-of-the-workflow-is-a-valid-proof": lambda d: d["pull_requests"][1]["runs"][0]["jobs"].append({"conclusion": "success", "name": "upload summary"}),
    "routes-on-another-state-file-is-a-valid-proof": lambda d: d["pull_requests"][0].update(changed_files=["reports/development/EXECUTION_STATE.json"]),
    "routes-probe-base-files-in-another-order-is-a-valid-proof": lambda d: d.update(probe_base_files=list(reversed(PROBE_BASE_FILES))),
    "routes-pulls-in-the-other-order-is-a-valid-proof": lambda d: d["pull_requests"].reverse(),
}
ROUTE_PROOF_CODES: dict[str, str | None] = {
    label: None if label.endswith("-is-a-valid-proof") else "ARTEFACT_RESULT_NOT_PASS" for label in ROUTE_PROOF_CASES
}


def content_classes() -> Iterator[tuple[str, Callable[[], World]]]:
    """Blobs of the right kind whose fields break the contract of their kind."""
    for name in ("cell_scan", "path_scan"):
        yield f"{name}-kind-missing", _blob(name, kind=_DROP)
        yield f"{name}-extra-field", _blob(name, note="extra")
        yield f"{name}-status-number", _blob(name, status=1)
        yield f"{name}-status-lowercase", _blob(name, status="pass")
        yield f"{name}-errors-string", _blob(name, errors="none")
        yield f"{name}-errors-of-numbers", _blob(name, errors=[1])
        yield f"{name}-rows-boolean", _blob(name, rows=True)
        yield f"{name}-rows-negative", _blob(name, rows=-1)
        yield f"{name}-rows-real", _blob(name, rows=2.0)
        yield f"{name}-decision-of-the-other-scan", _blob(name, decision="SELF-CHECK")
        yield f"{name}-scanned-head-none", _blob(name, scanned_head=None)
    yield "cell-counts-keys", _blob("cell_scan", counts={"PASS": 1})
    yield "cell-counts-boolean", _blob("cell_scan", counts={"FIXED": 0, "N/A": 0, "PASS": True})
    yield "cell-collect-exit-nonzero", _blob("cell_scan", collect_exit=4)
    yield "cell-collect-exit-none", _blob("cell_scan", collect_exit=None)
    yield "cell-collect-exit-string", _blob("cell_scan", collect_exit="0")
    yield "path-commit-of-another-head", _blob("path_scan", commit=OLD)
    yield "path-commit-none", _blob("path_scan", commit=None)
    yield "path-inputs-list", _blob("path_scan", inputs=[])
    yield "path-inputs-empty", _blob("path_scan", inputs={})
    yield "path-inputs-value-short", _blob("path_scan", inputs={"inputs_tree": "c" * 40, "a.py": "d" * 63})
    yield "path-inputs-value-number", _blob("path_scan", inputs={"inputs_tree": "c" * 40, "a.py": 5})
    yield "path-inputs-tree-as-a-digest", _blob("path_scan", inputs={"inputs_tree": "c" * 64, "a.py": "d" * 64})
    yield "path-inputs-without-the-tree", _blob("path_scan", inputs={"a.py": "d" * 64})
    for label, changes in PATH_RECORD_CASES.items():
        yield label, _blob("path_scan", **changes)
    for label, (name, changes) in SCAN_TOTAL_CASES.items():
        yield label, _blob(name, **changes)
    gate = "pre_campaign_gate"
    yield "gate-head-missing", _blob(gate, head=_DROP)
    yield "gate-status-missing", _blob(gate, status=_DROP)
    yield "gate-status-none", _blob(gate, status=None)
    yield "gate-steps-empty", _blob(gate, steps=[])
    yield "gate-steps-object", _blob(gate, steps={})
    yield "gate-step-without-a-name", _blob(gate, steps=[{"status": "PASS"}])
    yield "gate-step-not-an-object", _blob(gate, steps=["prove-head"])
    yield "gate-failed-steps-missing", _blob(gate, failed_steps=_DROP)
    yield "gate-failed-steps-named", _blob(gate, failed_steps=["ruff"])
    yield "gate-step-failed", _blob(gate, steps=[{"name": "ruff", "status": "FAIL"}])
    yield "gate-step-not-executed", _blob(gate, steps=[{"name": "ruff", "status": "NOT_EXECUTED"}])
    yield "gate-status-fail", _blob(gate, status="FAIL")
    yield "gate-nesting-above-the-limit", _blob(gate, note=json.loads(_nested(DEPTH_LIMIT)))
    yield "gate-nesting-at-the-limit", _blob(gate, note=json.loads(_nested(DEPTH_LIMIT - 1)))
    yield "full-campaign-nesting-above-the-limit", _blob("full_campaign", note=json.loads(_nested(DEPTH_LIMIT)))
    yield "full-campaign-nesting-at-the-limit", _blob("full_campaign", note=json.loads(_nested(DEPTH_LIMIT - 1)))
    for key in sorted(RECEIPT_KEYS - {"kind"}):
        yield f"receipt-{key}-missing", _blob("review", **{key: _DROP})
    yield "receipt-extra-field", _blob("review", finding_text="copied text")
    yield "receipt-verdict-unknown", _blob("review", verdict="GO")
    yield "receipt-blocking-without-disposition", _blob(
        "review", verdict="BLOCKING_FINDINGS", findings={"advisory": 0, "blocking": 2}, blocking_dispositions=["fixed"]
    )
    yield "receipt-blocking-with-dispositions", _blob(
        "review",
        verdict="BLOCKING_FINDINGS",
        findings={"advisory": 0, "blocking": 2},
        blocking_dispositions=["Corrected before the campaign.", "Contested with a reproducible proof."],
    )
    yield "receipt-no-blocking-verdict-with-blocking-count", _blob(
        "review", findings={"advisory": 0, "blocking": 1}, blocking_dispositions=["fixed"]
    )
    yield "receipt-findings-boolean", _blob("review", findings={"advisory": True, "blocking": 0})
    yield "receipt-findings-extra-severity", _blob("review", findings={"advisory": 0, "blocking": 0, "high": 0})
    yield "receipt-request-of-another-commit", _blob("review", request_id=f"OCOR-DEV-REM-0066-{OLD[:12]}-pre")
    yield "receipt-request-empty", _blob("review", request_id="")
    yield "receipt-outcome-of-another-file", _blob("review", outcome_sha256="8" * 64)
    yield "receipt-outcome-not-a-digest", _blob("review", outcome_sha256="8" * 63)
    yield "receipt-reviewer-is-an-implementer", _blob(
        "review", reviewer={"agent": "Claude Code", "effort": "max", "model": "claude", "provider": "Anthropic"}
    )
    yield "receipt-reviewer-is-an-implementer-in-another-case", _blob(
        "review", reviewer={"agent": "Cursor", "effort": "xhigh", "model": "grok", "provider": " XAI "}
    )
    yield "receipt-reviewer-without-provider", _blob(
        "review", reviewer={"agent": "Codex", "effort": "ultra", "model": "gpt-6.2-astra"}
    )
    yield "receipt-reviewer-provider-blank", _blob(
        "review", reviewer={"agent": "Codex", "effort": "ultra", "model": "gpt-6.2-astra", "provider": " "}
    )
    yield "receipt-excluded-providers-miss-an-implementer", _blob("review", verifier_excluded_providers=["xAI"])
    yield "receipt-excluded-providers-empty", _blob("review", verifier_excluded_providers=[])
    yield "receipt-excluded-providers-string", _blob("review", verifier_excluded_providers="xAI, Anthropic")
    yield "receipt-implementers-empty", _blob("review", implementers=[])
    yield "receipt-implementer-with-extra-field", _blob(
        "review", implementers=[{"agent": "a", "model": "m", "provider": "xAI", "scope": "all"}]
    )
    for key in sorted(ROUTE_KEYS - {"kind"}):
        yield f"routes-{key}-missing", _blob("route_proofs", **{key: _DROP})
    yield "routes-probe-base-short", _blob("route_proofs", probe_base="e" * 39)
    yield "routes-probe-base-files-empty", _blob("route_proofs", probe_base_files=[])
    yield "routes-pull-requests-object", _blob("route_proofs", pull_requests={})
    yield "routes-one-pull-request", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"].pop()))
    yield "routes-three-pull-requests", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"].append(dict(d["pull_requests"][0], number=903))))
    yield "routes-two-full-routes", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0].update(observed_route="full")))
    yield "routes-two-state-only-routes", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][1].update(observed_route="state_only")))
    yield "routes-same-pull-request-twice", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][1].update(number=901)))
    yield "routes-run-failed", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][1]["runs"][0].update(conclusion="failure")))
    yield "routes-run-without-jobs", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][1]["runs"][0].update(jobs=[])))
    yield "routes-run-duration-boolean", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0]["runs"][0].update(duration_seconds=True)))
    yield "routes-run-duration-negative", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0]["runs"][0].update(duration_seconds=-1)))
    yield "routes-run-duration-real", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0]["runs"][0].update(duration_seconds=258.5)))
    yield "routes-pull-number-boolean", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0].update(number=True)))
    yield "routes-pull-head-short", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0].update(head="f" * 39)))
    yield "routes-pull-without-changed-files", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0].update(changed_files=[])))
    yield "routes-job-with-extra-field", _mutated(lambda w: _routes(w, lambda d: d["pull_requests"][0]["runs"][0]["jobs"][0].update(url="x")))
    for label, change in ROUTE_PROOF_CASES.items():
        yield label, _mutated(lambda w, change=change: _routes(w, change))
    for name in ("full_campaign", "distinct_check"):
        full = name == "full_campaign"
        yield f"{name}-cites-the-other-scope", _mutated(
            lambda w, name=name, full=full: _recite(w, name, canonical(campaign_result(w.commit, not full)))
        )
        for key in ("head", "status", "mode", "lanes_admitted", "lanes_run", "selection_scope", "qualifying_scope", "counts", "union", "teardown"):
            yield f"{name}-without-{key}", _blob(name, **{key: _DROP})
        yield f"{name}-status-fail", _blob(name, status="FAIL")
        yield f"{name}-serial-fallback", _blob(name, status="SERIAL_FALLBACK", mode="SERIAL")
        yield f"{name}-two-lanes", _blob(name, mode="TWO_LANE", lanes_admitted=2, lanes_run=2)
        yield f"{name}-three-lanes-run", _blob(name, lanes_run=3)
        yield f"{name}-mode-of-two-lanes-only", _blob(name, mode="TWO_LANE")
        yield f"{name}-mode-in-lower-case", _blob(name, mode="four_lane")
        yield f"{name}-two-lanes-admitted-only", _blob(name, lanes_admitted=2)
        yield f"{name}-five-lanes-admitted", _blob(name, lanes_admitted=5)
        yield f"{name}-lanes-run-boolean", _blob(name, lanes_run=True)
        yield f"{name}-qualifying-scope-number", _blob(name, qualifying_scope=1 if full else 0)
        for key in ("skipped", "errors", "failures"):
            yield f"{name}-one-{key}", _mutated(lambda w, name=name, key=key: _campaign(w, name, lambda r: r["counts"].update({key: 1})))
        yield f"{name}-no-tests", _mutated(lambda w, name=name: _campaign(w, name, lambda r: (r["counts"].update(tests=0), r["union"].update(collected=0, executed=0))))
        yield f"{name}-count-boolean", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["counts"].update(skipped=False)))
        yield f"{name}-count-missing", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["counts"].pop("errors")))
        for key in ("missing", "duplicated", "unexpected"):
            yield f"{name}-union-{key}", _mutated(lambda w, name=name, key=key: _campaign(w, name, lambda r: r["union"].update({key: ["tests.a::test_b"]})))
        yield f"{name}-union-executed-fewer", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["union"].update(executed=r["union"]["executed"] - 1)))
        yield f"{name}-union-collected-other", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["union"].update(collected=1, executed=1)))
        yield f"{name}-union-missing-not-a-list", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["union"].update(missing=0)))
        yield f"{name}-teardown-one-fail", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["teardown"][2].update(status="FAIL")))
        yield f"{name}-teardown-three-lanes", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["teardown"].pop()))
        yield f"{name}-teardown-lane-twice", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["teardown"][3].update(lane=1)))
        yield f"{name}-teardown-entry-not-an-object", _mutated(lambda w, name=name: _campaign(w, name, lambda r: r["teardown"].append("lane 5")))
        yield f"{name}-attachments-object", _mutated(lambda w, name=name: _field(w, name, "attachments", {}))
        yield f"{name}-attachments-empty", _mutated(lambda w, name=name: _field(w, name, "attachments", []))
        yield f"{name}-attachment-missing", _mutated(lambda w, name=name: w.manifest[name]["attachments"].pop(3))
        yield f"{name}-attachment-twice", _mutated(lambda w, name=name: w.manifest[name]["attachments"].append(dict(w.manifest[name]["attachments"][0])))
        yield f"{name}-attachment-unknown-name", _mutated(lambda w, name=name: w.manifest[name]["attachments"][1].update(name="runtime_coverage_post_approval.json"))
        yield f"{name}-attachment-unknown-lane", _mutated(lambda w, name=name: w.manifest[name]["attachments"][1].update(lane=5))
        yield f"{name}-attachment-lane-boolean", _mutated(lambda w, name=name: w.manifest[name]["attachments"][5].update(lane=True))
        yield f"{name}-attachment-lane-string", _mutated(lambda w, name=name: w.manifest[name]["attachments"][5].update(lane="1"))
        yield f"{name}-attachment-name-number", _mutated(lambda w, name=name: w.manifest[name]["attachments"][5].update(name=1))
        yield f"{name}-attachment-not-an-object", _mutated(lambda w, name=name: w.manifest[name]["attachments"].__setitem__(2, "bootstrap.log"))
        yield f"{name}-attachment-extra-field", _mutated(lambda w, name=name: w.manifest[name]["attachments"][2].update(size=10))
        yield f"{name}-attachment-digest-short", _mutated(lambda w, name=name: w.manifest[name]["attachments"][2].update(sha256="1" * 63))
        yield f"{name}-attachment-digest-number", _mutated(lambda w, name=name: w.manifest[name]["attachments"][2].update(sha256=1))
        yield f"{name}-attachment-workstation-path", _mutated(lambda w, name=name: w.manifest[name]["attachments"][2].update(sha256="/home/example/bootstrap.log"))
        yield f"{name}-attachment-file-absent", _mutated(lambda w, name=name: _attachment_file(w, name, 4, None))
        yield f"{name}-attachment-bytes-changed", _mutated(lambda w, name=name: _attachment_file(w, name, 4, b"changed"))
        yield f"{name}-attachment-above-the-ceiling", _mutated(lambda w, name=name: _attachment_big(w, name, 6, CEILING + 1))
        yield f"{name}-attachment-at-the-ceiling", _mutated(lambda w, name=name: _attachment_big(w, name, 6, CEILING))
        yield f"{name}-attachments-swapped", _mutated(lambda w, name=name: _attachment_swap(w, name, 7, 8))
        yield f"{name}-attachment-under-another-extension", _mutated(lambda w, name=name: _attachment_extension(w, name, 0))


def _routes(world: World, change: Callable[[dict[str, Any]], Any]) -> None:
    descriptor = route_proofs(world.commit)
    change(descriptor)
    _recite(world, "route_proofs", canonical(descriptor))


def _campaign(world: World, name: str, change: Callable[[dict[str, Any]], Any]) -> None:
    result = campaign_result(world.commit, name == "full_campaign")
    change(result)
    _recite(world, name, canonical(result))


def _attachment_name(entry: dict[str, Any]) -> str:
    return f"{entry['sha256']}.{entry['name'].rsplit('.', 1)[-1]}"


def _attachment_file(world: World, name: str, index: int, raw: bytes | None) -> None:
    file_name = _attachment_name(world.manifest[name]["attachments"][index])
    if raw is None:
        del world.files[file_name]
    else:
        world.files[file_name] = raw


def _attachment_big(world: World, name: str, index: int, size: int) -> None:
    entry = world.manifest[name]["attachments"][index]
    entry["sha256"] = world.put(b"x" * size, entry["name"].rsplit(".", 1)[-1])


def _attachment_swap(world: World, name: str, first: int, second: int) -> None:
    entries = world.manifest[name]["attachments"]
    one, two = _attachment_name(entries[first]), _attachment_name(entries[second])
    size = max(len(world.files[one]), len(world.files[two]))
    world.files[one], world.files[two] = world.files[two].ljust(size), world.files[one].ljust(size)


def _attachment_extension(world: World, name: str, index: int) -> None:
    entry = world.manifest[name]["attachments"][index]
    old = _attachment_name(entry)
    world.files[f"{entry['sha256']}.txt"] = world.files.pop(old)


def class_cases() -> list[Case]:
    """Every class of input, with the result the oracle computes."""
    cases: list[Case] = []
    for label, build in manifest_classes():
        cases.extend(Case(f"{kind}-{label}", kind, build) for kind in SCANNERS)
    for kind in SCANNERS:
        cases.append(Case(f"{kind}-manifest-absent", kind, _manifest_file("absent")))
        cases.append(Case(f"{kind}-manifest-is-a-directory", kind, _manifest_file("directory")))
        cases.append(Case(f"{kind}-manifest-is-a-link", kind, _manifest_file("symlink:artefacts")))
        cases.append(Case(f"{kind}-artefact-directory-is-a-link-outside", kind, _relocated))
    for name in ROLE_STEPS:
        for label, build in (*step_classes(name), *blob_classes(name)):
            cases.append(Case(f"roles-{label}", "roles", build))
            if name in ("cell_scan", "path_scan"):
                cases.append(Case(f"{name[:4]}-{label}", name[:4], build))
    for label, build in content_classes():
        cases.append(Case(f"roles-{label}", "roles", build))
        for kind in ("cell", "path"):
            if label.startswith(f"{kind}_scan") or label.startswith(f"{kind}-"):
                cases.append(Case(f"{kind}-{label}", kind, build))
    return cases


def product_cases() -> list[tuple[Case, str]]:
    """Step, defect, phase and second defect. The literal code comes with each case."""
    cases: list[tuple[Case, str]] = []
    defects = ("absent", "digest", "unreadable", "kind", "subject", "result", "head", "shape", "workstation")
    for index, name in enumerate(ROLE_STEPS):
        for what in defects:
            code = defect_code(name, what)
            for phase in ("alone", "complete"):

                def build(name: str = name, what: str = what, phase: str = phase) -> World:
                    world = World().through(name) if phase == "alone" else complete()
                    defect(world, name, what)
                    return world

                cases.append((Case(f"roles-{name}-{what}-{phase}", "roles", build), code))
            if name in ("cell_scan", "path_scan"):
                cases.append((Case(f"{name[:4]}-{name}-{what}", name[:4], _mutated(lambda w, name=name, what=what: defect(w, name, what))), code))
            for later in ROLE_STEPS[index + 1 :]:
                for other in ("head", "digest"):

                    def both(name: str = name, what: str = what, later: str = later, other: str = other) -> World:
                        world = complete()
                        defect(world, later, other)
                        defect(world, name, what)
                        return world

                    cases.append((Case(f"roles-{name}-{what}-before-{later}-{other}", "roles", both), code))
    return cases


def _outcome_argument(case: Case, world: World, root: Path) -> str | None:
    if case.kind != "roles" or case.outcome is None:
        return None
    if case.outcome == "copy" and world.outcome is not None:
        copy = root / ARTEFACT_DIR / "copy-of-the-receipt.json"
        copy.write_bytes((root / world.outcome).read_bytes())
        return f"{ARTEFACT_DIR}/copy-of-the-receipt.json"
    return world.outcome


def _load(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{relative} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
    )
    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        payload = {
            "code": None,
            "status": "UNPARSEABLE",
            "stderr": completed.stderr[-400:].decode("utf-8", "replace"),
        }
    payload["exit"] = completed.returncode
    payload["stdout"] = completed.stdout
    return payload


def _helper_result(module: Any, kind: str, manifest_rel: str, root: Path, outcome: str | None) -> dict[str, Any]:
    try:
        result = module.evaluate(kind, manifest_rel, root, outcome)
    except (TypeError, ValueError, KeyError, AttributeError, IndexError, OSError, RecursionError) as exc:
        return {"code": f"{exc.__class__.__name__}: {exc}"[:160], "status": "RAISED"}
    return result if isinstance(result, dict) else {"code": repr(result)[:160], "status": "NOT_A_RESULT"}


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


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
        cases = named_cases()
        self.assertEqual(sorted(expected), sorted(case.name for case in cases[:14]))
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(cases):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                actual = oracle(case.kind, root, world.manifest_rel, _outcome_argument(case, world, root))
                literal = expected.get(case.name, case.expected)
                self.assertEqual(case.expected, literal, case.name)
                self.assertEqual(literal, {"status": actual["status"], "code": actual["code"]}, case.name)
                if case.kind != "roles":
                    self.assertEqual({"status", "code"}, set(actual), case.name)
                    continue
                self.assertEqual("roles_scan", actual["kind"], case.name)
                if actual["code"] in ("HISTORICAL_CYCLE_REJECTED", "CYCLE_ID_ABSENT"):
                    self.assertIsNone(actual["scanned_head"], case.name)
                    self.assertEqual(([], []), (actual["missing"], actual["checked"]), case.name)
                    continue
                self.assertEqual(world.commit, actual["scanned_head"], case.name)
                self.assertEqual(ROLES_MISSING.get(case.name, []), actual["missing"], case.name)
                if case.name in ROLES_CHECKED:
                    self.assertEqual(ROLES_CHECKED[case.name], actual["checked"], case.name)

    def test_removing_reviewed_head_comparison_changes_the_result(self) -> None:
        case = next(item for item in named_cases() if item.name == "reviewed-head-mismatch")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            world = case.build()
            materialise(world, root)
            outcome = _outcome_argument(case, world, root)
            actual = oracle(case.kind, root, world.manifest_rel, outcome)
            mutant = oracle(case.kind, root, world.manifest_rel, outcome, Probe(reviewed_head=False))
        self.assertEqual(fail("REVIEWED_HEAD_MISMATCH"), {"status": actual["status"], "code": actual["code"]})
        self.assertNotEqual(actual, mutant)
        self.assertEqual(dict(PASS), {"status": mutant["status"], "code": mutant["code"]})

    def test_path_records_and_route_proofs_have_their_literal_code(self) -> None:
        """Options A1 and F1: the literal result of each class, written here and not computed."""
        literal = {**PATH_RECORD_CODES, **ROUTE_PROOF_CODES, **SCAN_TOTAL_CODES}
        self.assertEqual(set(PATH_RECORD_CASES), set(PATH_RECORD_CODES))
        # The totals of a scan report: three valid records and seventeen that the producer cannot write with PASS.
        self.assertEqual((20, 3), (len(SCAN_TOTAL_CODES), sum(1 for code in SCAN_TOTAL_CODES.values() if code is None)))
        self.assertEqual(8, sum(1 for code in ROUTE_PROOF_CODES.values() if code is None))
        self.assertEqual(63, len(ROUTE_PROOF_CODES))
        seen: set[str] = set()
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(class_cases()):
                label = case.name.split("-", 1)[1]
                if label not in literal:
                    continue
                seen.add(label)
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                actual = oracle(case.kind, root, world.manifest_rel, world.outcome)
                wanted = dict(PASS) if literal[label] is None else fail(str(literal[label]))
                self.assertEqual(wanted, {"status": actual["status"], "code": actual["code"]}, case.name)
        self.assertEqual(set(literal), seen)

    def test_every_defect_of_every_step_has_its_literal_code(self) -> None:
        cases = product_cases()
        self.assertEqual(7 * 9 * 2 + 2 * 9 + 21 * 2 * 9, len(cases))
        with tempfile.TemporaryDirectory() as tmp:
            for index, (case, code) in enumerate(cases):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                actual = oracle(case.kind, root, world.manifest_rel, world.outcome)
                self.assertEqual(fail(code), {"status": actual["status"], "code": actual["code"]}, case.name)

    def test_class_results_are_never_a_pass_unless_named(self) -> None:
        passing = (
            "at-the-ceiling",
            "at-the-limit",
            "receipt-blocking-with-dispositions",
            "routes-run-duration-real",
            "-is-a-valid-proof",
            "-is-a-valid-record",
        )
        cases = class_cases()
        self.assertEqual(len(cases), len({case.name for case in cases}))
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(cases):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                actual = oracle(case.kind, root, world.manifest_rel, world.outcome)
                wanted = "PASS" if case.name.endswith(passing) else "FAIL"
                self.assertEqual(wanted, actual["status"], (case.name, actual))


class MutationProbeTests(unittest.TestCase):
    """Each property has a case of the command-line matrix that only it decides."""

    def _killed(self, probe: Probe) -> dict[str, tuple[Any, Any]]:
        killed: dict[str, tuple[Any, Any]] = {}
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(named_cases()):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                outcome = _outcome_argument(case, world, root)
                actual = oracle(case.kind, root, world.manifest_rel, outcome)
                mutant = oracle(case.kind, root, world.manifest_rel, outcome, probe)
                if (actual["status"], actual["code"]) != (mutant["status"], mutant["code"]):
                    killed[case.name] = (actual["code"], mutant["status"])
        return killed

    def test_removing_the_digest_comparison_changes_the_result(self) -> None:
        killed = self._killed(Probe(digest=False))
        self.assertEqual(
            {
                "cell-digest-mismatch": ("ARTEFACT_DIGEST_MISMATCH", "PASS"),
                "path-digest-mismatch": ("ARTEFACT_DIGEST_MISMATCH", "PASS"),
                "roles-gate-digest-mismatch": ("ARTEFACT_DIGEST_MISMATCH", "PASS"),
                "outcome-with-other-bytes": ("OUTCOME_MISMATCH", "PASS"),
            },
            killed,
        )

    def test_removing_the_subject_comparison_changes_the_result(self) -> None:
        killed = self._killed(Probe(subject=False))
        self.assertEqual(
            {
                "blob-subject-mismatch": ("ARTEFACT_SUBJECT_MISMATCH", "PASS"),
                "receipt-of-another-commit": ("ARTEFACT_SUBJECT_MISMATCH", "PASS"),
            },
            killed,
        )

    def test_removing_the_outcome_check_changes_the_result(self) -> None:
        killed = self._killed(Probe(outcome=False))
        self.assertEqual(
            {
                "outcome-argument-absent": ("OUTCOME_MISMATCH", "PASS"),
                "outcome-argument-of-another-path": ("OUTCOME_MISMATCH", "PASS"),
            },
            killed,
        )

    def test_removing_the_path_refusal_changes_the_result(self) -> None:
        killed = self._killed(Probe(path=False))
        self.assertEqual(
            {
                "historical-path": ("HISTORICAL_CYCLE_REJECTED", "PASS"),
                "historical-path-path": ("HISTORICAL_CYCLE_REJECTED", "PASS"),
                "historical-path-roles": ("HISTORICAL_CYCLE_REJECTED", "PASS"),
            },
            killed,
        )

    def test_removing_the_precedence_of_errors_changes_the_result(self) -> None:
        killed = self._killed(Probe(precedence=False))
        self.assertEqual(
            {
                "missing-campaign-does-not-hide-the-gate-head": ("REVIEWED_HEAD_MISMATCH", "NOT_READY"),
                "missing-campaign-does-not-hide-the-absent-receipt": ("ARTEFACT_ABSENT", "NOT_READY"),
            },
            killed,
        )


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
            for relative in (MANIFEST_REL, SOURCE_REL):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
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
            self.assertIn(SOURCE_REL, paths)


class ScannerSourceTests(unittest.TestCase):
    def test_scanner_sources_reject_the_historical_record_name(self) -> None:
        violations: list[str] = []
        for relative in (*SCANNERS.values(), HELPER):
            text = (ROOT / relative).read_text(encoding="utf-8")
            if "OCOR-DEV-REM-0066.json" in text:
                violations.append(f"{relative} names the historical record")
            if SHA40.search(text):
                violations.append(f"{relative} contains a 40-character hexadecimal id")
            if '["preventive_review"]' in text or "record['preventive_review']" in text:
                violations.append(f"{relative} reads preventive_review")
        self.assertEqual([], violations)

    def test_scanners_import_only_the_helper_and_the_standard_library(self) -> None:
        allowed = set(sys.stdlib_module_names) | {"rem0066_current_cycle", "__future__"}
        violations: list[str] = []
        for relative in (*SCANNERS.values(), HELPER):
            tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names: list[str] = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    if name.split(".")[0] not in allowed:
                        violations.append(f"{relative} imports {name}")
        self.assertEqual([], violations)

    def test_attachment_names_are_those_of_the_campaign_launcher(self) -> None:
        text = (ROOT / LAUNCHER).read_text(encoding="utf-8")
        for name in LANE_FILES:
            self.assertIn(f'"{name}"', text, name)
        self.assertIn(f'LANE_JUNIT = "{CAMPAIGN_JUNIT}"', text)

    def test_route_proof_names_are_those_of_the_workflows_and_of_the_classifier(self) -> None:
        """The scanner knows the probe by the names the repository gives them."""
        helper = _load("rem0066_current_cycle_names", HELPER)
        self.assertEqual(PROBE_BASE_FILES, helper.PROBE_BASE_FILES)
        self.assertEqual(ROUTE_WORKFLOWS, helper.ROUTE_WORKFLOWS)
        self.assertEqual(ROUTE_JOB, helper.ROUTE_JOB)
        self.assertEqual(frozenset(STATE_FILES), helper.STATE_ONLY_FILES)
        names: list[str] = []
        for relative in PROBE_BASE_FILES[:3]:
            lines = (ROOT / relative).read_text(encoding="utf-8").split("\n")
            self.assertEqual("name: ", lines[0][:6], relative)
            names.append(lines[0][6:])
            self.assertEqual(1, lines.count(f"  {ROUTE_JOB}:"), relative)
        self.assertEqual(sorted(ROUTE_WORKFLOWS), sorted(names))
        guard = (ROOT / PROBE_BASE_FILES[3]).read_text(encoding="utf-8")
        for relative in PROBE_BASE_FILES[:3]:
            self.assertIn(f"'{relative}'", guard, relative)
        classifier = _load("classify_route_names", "scripts/classify_pull_request_ci_route.py")
        self.assertEqual(frozenset(STATE_FILES), classifier.STATE_FILES)


def _compare(case_name: str, expected: dict[str, Any], actual: dict[str, Any], kind: str) -> str | None:
    keys = ("status", "code", "kind", "scanned_head", "missing", "checked") if kind == "roles" else ("status", "code")
    observed = {key: actual.get(key) for key in keys}
    wanted = {key: expected.get(key) for key in keys}
    if observed != wanted:
        return f"{case_name}: expected {wanted} got {observed}"
    return None


class ScannerBehaviourTests(unittest.TestCase):
    def test_scanners_match_the_oracle(self) -> None:
        """Every row of the acceptance matrix through the three command lines."""
        mismatches: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(named_cases()):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                outcome = _outcome_argument(case, world, root)
                expected = oracle(case.kind, root, world.manifest_rel, outcome)
                actual = _run_scanner(root, case.kind, world.manifest_rel, outcome)
                problem = _compare(case.name, expected, actual, case.kind)
                if problem is None and actual["exit"] != expected_exit(expected):
                    problem = f"{case.name}: exit {actual['exit']} for {expected['status']}"
                if problem is None and set(actual) - {"exit", "stdout"} != set(expected):
                    problem = f"{case.name}: stdout keys {sorted(set(actual) - {'exit', 'stdout'})}"
                if problem is not None:
                    mismatches.append(problem)
        self.assertEqual([], mismatches)

    def test_command_lines_match_the_oracle_on_every_class(self) -> None:
        """One run of each command line for each class of input: every class, none left out."""
        selected = class_cases()
        mismatches: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(selected):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                expected = oracle(case.kind, root, world.manifest_rel, world.outcome)
                actual = _run_scanner(root, case.kind, world.manifest_rel, world.outcome)
                problem = _compare(case.name, expected, actual, case.kind)
                if problem is None and actual["exit"] != expected_exit(expected):
                    problem = f"{case.name}: exit {actual['exit']} for {expected['status']}"
                if problem is not None:
                    mismatches.append(problem)
        self.assertEqual([], mismatches[:40], f"{len(mismatches)} of {len(selected)} cases differ")

    def test_the_command_lines_run_on_every_class_and_not_on_a_sample(self) -> None:
        """Option «Oracolo»: each command line is exercised on every class."""
        runs: list[str] = []

        def answered(root: Path, kind: str, manifest_path: str, outcome: str | None) -> dict[str, Any]:
            # The answer of the reference in the place of the process: the runs are counted, not paid.
            runs.append(kind)
            expected = oracle(kind, root, manifest_path, outcome)
            return {**expected, "exit": expected_exit(expected), "stdout": b""}

        with mock.patch.object(sys.modules[__name__], "_run_scanner", answered):
            ScannerBehaviourTests("test_command_lines_match_the_oracle_on_every_class").test_command_lines_match_the_oracle_on_every_class()
        classes = class_cases()
        self.assertEqual(len(classes), len({case.name for case in classes}))
        self.assertEqual(
            {kind: sum(1 for case in classes if case.kind == kind) for kind in SCANNERS},
            {kind: runs.count(kind) for kind in SCANNERS},
        )
        self.assertEqual(len(classes), len(runs))

    def test_helper_matches_the_oracle_on_the_generated_product(self) -> None:
        """Generated cases: every class and the product of step, defect and phase."""
        module = _load("rem0066_current_cycle_under_test", HELPER)
        cases = [case for case, _ in product_cases()] + class_cases() + named_cases()
        mismatches: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for index, case in enumerate(cases):
                root = Path(tmp) / str(index)
                world = case.build()
                materialise(world, root)
                outcome = _outcome_argument(case, world, root)
                expected = oracle(case.kind, root, world.manifest_rel, outcome)
                actual = _helper_result(module, case.kind, world.manifest_rel, root, outcome)
                problem = _compare(case.name, expected, actual, case.kind)
                if problem is None and set(actual) != set(expected):
                    problem = f"{case.name}: result keys {sorted(actual)}"
                if problem is None and module.exit_code(actual) != expected_exit(expected):
                    problem = f"{case.name}: exit code {module.exit_code(actual)}"
                if problem is not None:
                    mismatches.append(problem)
        self.assertEqual([], mismatches[:40], f"{len(mismatches)} of {len(cases)} cases differ")

    def test_roles_stdout_is_reproducible_and_does_not_read_its_own_citation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            world = complete()
            materialise(world, root)
            first = _run_scanner(root, "roles", MANIFEST_REL, world.outcome)
            self.assertEqual(0, first["exit"], first)
            self.assertEqual(
                canonical_line(oracle("roles", root, MANIFEST_REL, world.outcome)), first["stdout"]
            )
            world.manifest["roles_scan"] = {
                "scanned_head": world.commit,
                "stdout_sha256": world.put(first["stdout"]),
            }
            materialise(world, root)
            second = _run_scanner(root, "roles", MANIFEST_REL, world.outcome)
            self.assertEqual(first["stdout"], second["stdout"])
            self.assertEqual(world.manifest["roles_scan"]["stdout_sha256"], sha256(second["stdout"]))

    def test_deposited_campaign_and_gate_raws_have_the_native_form(self) -> None:
        """Real files of earlier runs, read from the deposit of this repository."""
        samples = {
            "full_campaign": "7c1a75f3f2d7ae78e1ebd5fd10fe3c7624d1ddb3b77fae5a51cf9f783c3cb83a",
            "distinct_check": "f3622bc9a9d0664a299b8142cbe9a1737cb579fbd1e8214331e9904669991021",
            "pre_campaign_gate": "dc78bad9e3a38cd32a1ad173f72689f7cbe04fda64e469e413c62e10e3198833",
        }
        raws = {name: (ROOT / ARTEFACT_DIR / f"{cited}.json").read_bytes() for name, cited in samples.items()}
        for name, cited in samples.items():
            self.assertEqual(cited, sha256(raws[name]), name)
        heads = {name: json.loads(raw)["head"] for name, raw in raws.items()}
        module = _load("rem0066_current_cycle_samples", HELPER)
        with tempfile.TemporaryDirectory() as tmp:
            for index, name in enumerate(samples):
                root = Path(tmp) / str(index)
                world = World(heads[name]).through("distinct_check")
                world.cite(name, raw=raws[name])
                materialise(world, root)
                expected = oracle("roles", root, MANIFEST_REL, world.outcome)
                self.assertEqual("PASS", expected["status"], (name, expected))
                actual = _helper_result(module, "roles", MANIFEST_REL, root, world.outcome)
                self.assertIsNone(_compare(name, expected, actual, "roles"))
            root = Path(tmp) / "swapped"
            world = World(heads["full_campaign"]).through("distinct_check")
            world.cite("full_campaign", raw=raws["distinct_check"])
            materialise(world, root)
            expected = oracle("roles", root, MANIFEST_REL, world.outcome)
            self.assertEqual("FAIL", expected["status"])
            actual = _helper_result(module, "roles", MANIFEST_REL, root, world.outcome)
            self.assertIsNone(_compare("swapped", expected, actual, "roles"))


def canonical_line(value: dict[str, Any]) -> bytes:
    """The one line a scanner prints: sorted keys and a final newline."""
    return (json.dumps(value, sort_keys=True) + "\n").encode("utf-8")


# --- producer of the cell and path scans ---------------------------------------------

SENTENCE = "This file holds no parser. It does not receive external data."
PARSER = '''"""Sample parser of the producer fixture."""


def load(path):
    return open(path, encoding="utf-8").read()


class Reader:
    def read(self):
        return None

    async def poll(self):
        return None
'''
TESTS = '''import unittest


def test_load():
    assert True


class SampleTests(unittest.TestCase):
    def test_read(self):
        assert True
'''
# Every class of identifier of a module: what a syntax tree shows and what pytest collects differ.
COLLECTION_MODULE = "reports/tests/test_collection_classes.py"
COLLECTION_CLASSES = '''import unittest

import pytest


def test_function():
    assert True


def helper():
    return None


async def test_async():
    assert True


@pytest.mark.parametrize("value", [1, 2])
def test_parametrized(value):
    assert value


class TestPlain:
    def test_method(self):
        assert True

    def helper(self):
        return None


class TestWithInit:
    def __init__(self):
        self.value = 1

    def test_method(self):
        assert True


class Helper:
    def test_method(self):
        assert True


class CaseTests(unittest.TestCase):
    def test_method(self):
        assert True

    def helper(self):
        return None


class Mixin:
    def test_inherited(self):
        assert True


class InheritingTests(Mixin, unittest.TestCase):
    pass


test_alias = test_function
'''
BROKEN_MODULE = "reports/tests/test_broken.py"
# The literal result of each identifier cited alone: the exit code of the collection and, with
# exit 0, whether the identifier is one collected test. None stands for a PASS report.
COLLECTION_CASES: dict[str, tuple[int, bool | None]] = {
    f"{COLLECTION_MODULE}::test_function": (0, True),
    f"{COLLECTION_MODULE}::test_async": (0, True),
    f"{COLLECTION_MODULE}::test_alias": (0, True),
    f"{COLLECTION_MODULE}::TestPlain::test_method": (0, True),
    f"{COLLECTION_MODULE}::CaseTests::test_method": (0, True),
    f"{COLLECTION_MODULE}::InheritingTests::test_inherited": (0, True),
    f"{COLLECTION_MODULE}::test_parametrized": (0, False),
    f"{COLLECTION_MODULE}::TestPlain": (0, False),
    f"{COLLECTION_MODULE}::CaseTests": (0, False),
    f"{COLLECTION_MODULE}::InheritingTests": (0, False),
    f"{COLLECTION_MODULE}::helper": (4, None),
    f"{COLLECTION_MODULE}::test_missing": (4, None),
    f"{COLLECTION_MODULE}::TestPlain::helper": (4, None),
    f"{COLLECTION_MODULE}::TestPlain::test_missing": (4, None),
    f"{COLLECTION_MODULE}::TestWithInit::test_method": (4, None),
    f"{COLLECTION_MODULE}::Helper": (4, None),
    f"{COLLECTION_MODULE}::Helper::test_method": (4, None),
    f"{COLLECTION_MODULE}::CaseTests::helper": (4, None),
    f"{COLLECTION_MODULE}::Mixin": (4, None),
    f"{COLLECTION_MODULE}::Mixin::test_inherited": (4, None),
    f"{COLLECTION_MODULE}::Missing::test_method": (4, None),
    f"{COLLECTION_MODULE}::TestWithInit": (5, None),
    f"{BROKEN_MODULE}::test_function": (4, None),
    "scripts/sample_parser.py::load": (4, None),
    "scripts/sample_parser.py::Reader::read": (4, None),
}
# Mixtures of two identifiers that change the exit code or the errors of the collection.
COLLECTION_MIXTURES: tuple[tuple[tuple[str, str], int, tuple[str, ...]], ...] = (
    (("test_function", "TestPlain::test_method"), 0, ()),
    (("test_function", "test_function"), 0, ()),
    (("test_function", "TestWithInit"), 0, ("TestWithInit",)),
    (("TestWithInit", "test_function"), 0, ("TestWithInit",)),
    (("test_parametrized", "CaseTests"), 0, ("CaseTests", "test_parametrized")),
    (("test_function", "helper"), 4, ()),
    (("helper", "test_function"), 4, ()),
    (("TestWithInit", "helper"), 4, ()),
    (("TestWithInit", "TestWithInit"), 5, ()),
)
CHECKS_REREAD = {
    "boundary_digests": "N/A: this path does not compare or emit a digest of any kind.",
    "complete_normative_records": "N/A: this path does not build a normative governance record.",
    "finite_numbers": "PASS: no numeric token is parsed on this path.",
    "processes_and_resources": "N/A: this path does not start, wait or release a process.",
    "strict_decoding": "FIXED: strict decoding (every decoding and parsing error of the reader).",
    "types_before_conversions": "PASS: the type of each field is checked before any conversion.",
}
CHECKS_PLAIN = dict(
    CHECKS_REREAD,
    finite_numbers="N/A: this path receives no number, neither as input nor reread.",
)


def source_document(base: str) -> dict[str, Any]:
    def row(function: str, checks: dict[str, str], rereads: bool, tests: list[str]) -> dict[str, Any]:
        return {
            "checks": dict(checks),
            "file": "scripts/sample_parser.py",
            "function": function,
            "paths": [function],
            "rereads_stored_data": rereads,
            "tests": tests,
        }

    return {
        "base": base,
        "files_without_rows": {
            "docs/note.md": SENTENCE,
            "reports/tests/test_sample_parser.py": SENTENCE,
            MANIFEST_REL: SENTENCE,
            HISTORICAL_REL: SENTENCE,
            SOURCE_REL: SENTENCE,
        },
        "searches": ["ast walk of scripts/sample_parser.py", "git diff --name-only base head"],
        "table": [
            row("load", CHECKS_REREAD, True, ["reports/tests/test_sample_parser.py::test_load"]),
            dict(
                row("Reader.read", CHECKS_PLAIN, False, ["reports/tests/test_sample_parser.py::SampleTests::test_read"]),
                text_form="No text of a fixed form is received.",
            ),
            dict(
                row("Reader.poll", CHECKS_PLAIN, False, ["reports/tests/test_sample_parser.py::test_load"]),
                oracle="No oracle exists for this path.",
            ),
        ],
    }


class ProducerRepository:
    """A temporary repository: a base commit and one head commit for each variant."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "ocor-test@example.com")
        _git(root, "config", "user.name", "ocor test")
        self.write({"inputs/normative/a.md": b"normative\n", "README.md": b"base\n"})
        self.base = self.commit("base")
        _git(root, "checkout", "-q", "--orphan", "unrelated")
        self.unrelated = self.commit("unrelated")
        _git(root, "checkout", "-q", "--detach", self.base)

    def write(self, files: dict[str, bytes | None]) -> None:
        for relative, raw in files.items():
            path = self.root / relative
            if raw is None:
                path.unlink(missing_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def commit(self, message: str) -> str:
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "--allow-empty", "-m", message)
        return _git(self.root, "rev-parse", "HEAD").stdout.strip()

    def head(
        self,
        source: Any = None,
        files: dict[str, bytes | None] | None = None,
        raw_source: bytes | None = None,
    ) -> str:
        """A fresh child of the base commit with the fixture files."""
        _git(self.root, "checkout", "-q", "--detach", self.base)
        _git(self.root, "clean", "-q", "-f", "-d", "-x")
        document = source_document(self.base) if source is None else source
        content: dict[str, bytes | None] = {
            "scripts/sample_parser.py": PARSER.encode(),
            "reports/tests/test_sample_parser.py": TESTS.encode(),
            "docs/note.md": b"note\n",
            MANIFEST_REL: canonical({"cycle_id": "fixture"}),
            HISTORICAL_REL: canonical({"current": {}, "history": []}),
            SOURCE_REL: canonical(document) if raw_source is None else raw_source,
        }
        content.update(files or {})
        self.write(content)
        return self.commit("head")


def _produce(root: Path, kind: str, expected_head: str) -> subprocess.CompletedProcess[bytes]:
    # The producer itself must keep the checkout clean: the variable that stops
    # bytecode files is taken out of the environment it starts with.
    environment = {key: value for key, value in os.environ.items() if key != "PYTHONDONTWRITEBYTECODE"}
    return subprocess.run(
        [
            sys.executable,
            str(ROOT / PRODUCER),
            "--kind",
            kind,
            "--root",
            str(root),
            "--expected-head",
            expected_head,
        ],
        check=False,
        cwd=ROOT,
        env=environment,
        capture_output=True,
    )


def _functions(raw: bytes) -> list[str] | None:
    try:
        tree = ast.parse(raw.decode("utf-8"))
    except (SyntaxError, ValueError):
        return None
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append(node.name)
        elif isinstance(node, ast.ClassDef):
            found.extend(
                f"{node.name}.{item.name}"
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
    return found


def _git_bytes(root: Path, *args: str) -> bytes | None:
    done = subprocess.run(["git", "-C", str(root), *args], check=False, capture_output=True)
    return done.stdout if done.returncode == 0 else None


_COLLECTED_ALONE: dict[tuple[str, str, str], tuple[int, frozenset[str]]] = {}


def collected_alone(root: Path, identifier: str) -> tuple[int, frozenset[str]]:
    """Exit code and lines of ``pytest --collect-only -q`` asked for one identifier in ROOT.

    The answer is kept for the bytes of the file the identifier names.
    """
    raw = _regular_bytes(root, identifier.split("::")[0])
    key = (str(root), identifier, "" if raw is None else sha256(raw))
    if key not in _COLLECTED_ALONE:
        # The checkout stays clean: no bytecode and no cache directory is written.
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "--", identifier],
            check=False,
            cwd=root,
            env=environment,
            capture_output=True,
        )
        _COLLECTED_ALONE[key] = (done.returncode, frozenset(done.stdout.decode("utf-8", "replace").split("\n")))
    return _COLLECTED_ALONE[key]


def collection_reference(root: Path, cited: list[str]) -> tuple[int, set[str]]:
    """Exit code and errors of the collection of the cited tests: what pytest collects.

    pytest is asked for one identifier at a time, never for the list the
    producer gives it. An identifier it does not find stops the collection
    of all (exit 4). When no identifier collects a test, nothing is collected
    (exit 5). A collected identifier that is not a line of its own list is a
    class or a parametrized function, not one test.
    """
    alone = {identifier: collected_alone(root, identifier) for identifier in cited}
    codes = {code for code, _ in alone.values()}
    if not codes <= {0, 4, 5}:
        raise AssertionError(f"collection outside the reference: exit codes {sorted(codes)}")
    if 4 in codes:
        return 4, {"pytest collect failed with exit 4"}
    if codes == {5}:
        return 5, {"pytest collect failed with exit 5"}
    return 0, {
        f"cited test is not one collected test: {identifier}"
        for identifier, (_, lines) in alone.items()
        if identifier not in lines
    }


_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_TREE_RECORD = rb"(?:100644|100755|120000|160000) (?:blob|commit) [0-9a-f]{40}\t[^\0]+\0"


def _is_test_id(value: Any) -> bool:
    """``path.py::function`` or ``path.py::Class::function``: a path without outer blanks, then names."""
    if not isinstance(value, str):
        return False
    parts = value.split("::")
    return (
        len(parts) in (2, 3)
        and parts[0] == parts[0].strip()
        and parts[0].endswith(".py")
        and all(_NAME.fullmatch(part) is not None for part in parts[1:])
    )


def tree_listing_reference(raw: bytes | None) -> set[str] | None:
    """The regular files of one answer of ``git ls-tree -r -z``, or None when it is not that answer.

    The answer is zero or more records, and nothing else: a mode, a type, an
    object id, a tab, a name and NUL. A regular file is a blob with the mode
    of a file. Every name is UTF-8.
    """
    if raw is None or re.fullmatch(rb"(?:" + _TREE_RECORD + rb")*", raw, re.DOTALL) is None:
        return None
    files: set[str] = set()
    for record in re.findall(_TREE_RECORD, raw, re.DOTALL):
        described, name = record[:-1].split(b"\t", 1)
        try:
            text = name.decode("utf-8")
        except UnicodeDecodeError:
            return None
        if described[:6] in (b"100644", b"100755") and described[7:11] == b"blob":
            files.add(text)
    return files


def regular_files_reference(root: Path, head: str) -> set[str]:
    """The regular files of a commit, from the listing of its tree."""
    files = tree_listing_reference(_git_bytes(root, "ls-tree", "-r", "-z", "--full-tree", head))
    assert files is not None
    return files


def _names_a_class(value: str) -> bool:
    """``FIXED: <class> (<members>)``: the class and its members hold a letter or a digit."""
    body = value[len("FIXED:") :]
    opening = body.find("(")
    closing = body.find(")", opening + 1)
    if opening < 0 or closing < 0:
        return False
    named = any(character.isalnum() for character in body[:opening])
    return named and any(character.isalnum() for character in body[opening + 1 : closing])


def _is_sentence(value: Any) -> bool:
    return isinstance(value, str) and len(value) >= 40 and "." in value


def _source_error(document: Any) -> str | None:
    if not isinstance(document, dict):
        return "source unreadable"
    if set(document) != {"base", "table", "files_without_rows", "searches"}:
        return "source keys"
    if not _is_hex(document["base"], 40):
        return "source base"
    table = document["table"]
    if not isinstance(table, list) or not table:
        return "source table"
    sentences = document["files_without_rows"]
    if not isinstance(sentences, dict) or any(not isinstance(item, str) for item in sentences.values()):
        return "source files_without_rows"
    searches = document["searches"]
    if not isinstance(searches, list) or not searches or any(not _text(item) for item in searches):
        return "source searches"
    return None


def _cell_table(table: list[Any], files: set[str]) -> tuple[set[str], dict[str, int], int, list[str]]:
    """The errors of the table. No error holds a text of the table: rows and tests are named by position."""
    errors: set[str] = set()
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0}
    cells = 0
    cited: list[str] = []
    for index, row in enumerate(table):
        if not isinstance(row, dict):
            errors.add(f"row {index} is not an object")
            continue
        for key in ROW_KEYS:
            if key not in row or row[key] in ("", None, [], {}):
                errors.add(f"row {index} missing {key}")
        if any(key not in ROW_KEYS and key not in ROW_OPTIONAL for key in row):
            errors.add(f"row {index} has an unknown key")
        for key in ("file", "function"):
            if key in row and not isinstance(row[key], str):
                errors.add(f"row {index} {key} is not a string")
        if "rereads_stored_data" in row and not isinstance(row["rereads_stored_data"], bool):
            errors.add(f"row {index} rereads_stored_data is not a boolean")
        paths = row.get("paths")
        if paths is not None and (not isinstance(paths, list) or any(not _text(item) for item in paths)):
            errors.add(f"row {index} paths is not a list of strings")
        tests = row.get("tests")
        if not isinstance(tests, list) or not tests:
            errors.add(f"row {index} has no tests")
            tests = []
        for position, test in enumerate(tests):
            if not _is_test_id(test):
                errors.add(f"row {index} test {position} is not path::function")
            elif test.split("::")[0] not in files:
                errors.add(f"row {index} test {position} is not a file of the scanned head")
            else:
                cited.append(test)
        checks = row.get("checks")
        if not isinstance(checks, dict):
            errors.add(f"row {index} checks is not an object")
            continue
        if set(checks) != CHECK_KEYS:
            errors.add(f"row {index} check keys are not the six")
        for name, value in checks.items():
            cells += 1
            kind = value.split(":", 1)[0] if isinstance(value, str) and value else None
            if kind in counts:
                counts[kind] += 1
            if name not in CHECK_KEYS:
                # Reported once, by the row: a key that is not one of the six is never copied.
                continue
            if kind is None:
                errors.add(f"row {index} {name} empty")
            elif kind not in counts:
                errors.add(f"row {index} {name} is not PASS, FIXED or N/A")
            else:
                if kind == "N/A" and not _is_sentence(value):
                    errors.add(f"row {index} {name} N/A without a sentence")
                if kind == "FIXED" and not _names_a_class(value):
                    errors.add(f"row {index} {name} FIXED does not name a class")
                if row.get("rereads_stored_data") is True and name in REREAD_KEYS and kind == "N/A":
                    errors.add(f"row {index} {name} is N/A on a reread path")
    return errors, counts, cells, sorted(set(cited))


def producer_oracle(root: Path, kind: str, expected_head: str) -> dict[str, Any]:
    """The report the contract asks, computed here from Git and the syntax trees."""
    head_raw = _git_bytes(root, "rev-parse", "HEAD")
    head = head_raw[:40].decode("ascii") if head_raw is not None and is_git_id_answer(head_raw) else None
    errors: set[str] = set()
    if head != expected_head:
        errors.add("head is not the expected head")
    status = _git_bytes(root, "status", "--porcelain", "--untracked-files=normal")
    if status != b"":
        errors.add("tree has changes or untracked files")
    document: Any = None
    raw = _regular_bytes(root, SOURCE_REL)
    try:
        document = strict_json(raw) if raw is not None else None
    except ValueError:
        document = None
    problem = _source_error(document)
    if problem is not None:
        errors.add(problem)
    elif head is None or subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", document["base"], head],
        check=False,
        capture_output=True,
    ).returncode != 0:
        errors.add("base is not an ancestor of the scanned head")
    if kind == "cell":
        report: dict[str, Any] = {
            "cells": 0,
            "cited_tests": 0,
            "collect_exit": None,
            "counts": {"FIXED": 0, "N/A": 0, "PASS": 0},
            "decision": DECISIONS["cell_scan"],
            "kind": "cell_scan",
            "rows": 0,
            "scanned_head": head,
        }
        if not errors:
            assert head is not None
            table_errors, counts, cells, cited = _cell_table(document["table"], regular_files_reference(root, head))
            errors |= table_errors
            report.update(cells=cells, cited_tests=len(cited), counts=counts, rows=len(document["table"]))
            if not table_errors:
                report["collect_exit"], collection_errors = collection_reference(root, cited)
                errors |= collection_errors
    else:
        report = {
            "absent_paths": [],
            "change_set_files": 0,
            "commit": head,
            "cycle_data_files": 0,
            "decision": DECISIONS["path_scan"],
            "files_with_rows": 0,
            "files_without_rows": 0,
            "functions_examined": 0,
            "inputs": {},
            "kind": "path_scan",
            "rows": 0,
            "scanned_head": head,
        }
        if not errors:
            assert head is not None
            errors |= _path_report(root, document, head, report)
    report["errors"] = sorted(errors)
    report["status"] = "PASS" if not errors else "FAIL"
    return report


def input_record(root: Path, head: str, change_set: list[str], errors: set[str]) -> tuple[dict[str, str], list[str], list[str]]:
    """Digest of every file of the change set the tree of ``head`` lists.

    A path the tree does not list is absent. The manifest and the archive are
    cycle data. A listed file whose bytes Git cannot give is an error.
    """
    listed = _git_bytes(root, "ls-tree", "-r", "-z", "--name-only", head)
    assert listed is not None
    present = set(listed.decode("utf-8").split("\0"))
    inputs: dict[str, str] = {}
    absent: list[str] = []
    cycle: list[str] = []
    for path in change_set:
        if path not in present:
            absent.append(path)
        elif path in (MANIFEST_REL, HISTORICAL_REL):
            cycle.append(path)
        else:
            raw = _git_bytes(root, "show", f"{head}:{path}")
            if raw is None:
                errors.add(f"input unreadable at the scanned head: {path}")
            else:
                inputs[path] = sha256(raw)
    return inputs, sorted(absent), sorted(cycle)


def _path_report(root: Path, document: dict[str, Any], head: str, report: dict[str, Any]) -> set[str]:
    errors: set[str] = set()
    listed = _git_bytes(root, "diff", "--name-only", "--no-renames", "-z", document["base"], head)
    assert listed is not None
    change_set = [name for name in listed.decode("utf-8").split("\0") if name]
    table = document["table"]
    sentences = document["files_without_rows"]
    # A file and a function of the table are texts of the source: an error names
    # them by the first row that holds them, unless Git lists the file.
    files = regular_files_reference(root, head)
    rows: dict[str, dict[str, int]] = {}
    for index, row in enumerate(table):
        if not isinstance(row, dict) or not _text(row.get("file")) or not _text(row.get("function")):
            errors.add(f"row {index} has no file or function")
            continue
        rows.setdefault(row["file"], {}).setdefault(row["function"], index)
    examined = 0
    for file, named in sorted(rows.items()):
        if file not in files:
            errors.add(f"row {min(named.values())} file is absent at the scanned head")
            continue
        raw = _git_bytes(root, "show", f"{head}:{file}")
        if raw is None:
            errors.add(f"row file unreadable at the scanned head: {file}")
            continue
        found = _functions(raw)
        if found is None:
            errors.add(f"row file does not parse: {file}")
            continue
        examined += len(found)
        errors |= {f"function without a row: {file}::{name}" for name in set(found) - set(named)}
        errors |= {f"row {index} function is not in its file" for name, index in named.items() if name not in found}
        if file in sentences:
            errors.add(f"file has rows and a sentence: {file}")
    for path in change_set:
        if path in STATE_FILES:
            errors.add(f"change set holds a state file: {path}")
        if path not in rows and path not in sentences:
            errors.add(f"file without a row or a sentence: {path}")
    for position, (path, sentence) in enumerate(sentences.items()):
        if path not in change_set:
            errors.add(f"sentence {position} is for a path outside the change set")
        if not _is_sentence(sentence):
            errors.add(f"sentence {position} is not a sentence")
    inputs, absent, cycle = input_record(root, head, change_set, errors)
    tree = _git_bytes(root, "rev-parse", "--verify", f"{head}:inputs")
    if tree is None:
        errors.add("inputs tree unresolved")
    else:
        inputs["inputs_tree"] = tree.decode().strip()
    report.update(
        absent_paths=absent,
        cycle_data_files=len(cycle),
        change_set_files=len(change_set),
        files_with_rows=len(rows),
        files_without_rows=len(sentences),
        functions_examined=examined,
        inputs=inputs,
        rows=len(table),
    )
    return errors


def _changed(base: str, change: Callable[[dict[str, Any]], Any]) -> dict[str, Any]:
    document = source_document(base)
    change(document)
    return document


class ProducerTests(unittest.TestCase):
    """Option A1: the producer runs on a temporary qualifying commit."""

    repository: ProducerRepository
    _directory: tempfile.TemporaryDirectory[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls._directory = tempfile.TemporaryDirectory()
        cls.repository = ProducerRepository(Path(cls._directory.name) / "repository")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._directory.cleanup()

    def _check(self, kind: str, head: str, expected_head: str | None = None) -> dict[str, Any]:
        """Run the producer and compare its stdout, byte for byte, with the oracle."""
        root = self.repository.root
        wanted = producer_oracle(root, kind, expected_head or head)
        done = _produce(root, kind, expected_head or head)
        self.assertEqual(canonical(wanted), done.stdout, done.stderr.decode("utf-8", "replace")[-600:])
        self.assertEqual(0 if wanted["status"] == "PASS" else 1, done.returncode)
        return wanted

    def test_valid_source_gives_a_pass_report_of_the_head(self) -> None:
        repository = self.repository
        head = repository.head()
        root = repository.root
        for kind, name in (("cell", "cell_scan"), ("path", "path_scan")):
            report = self._check(kind, head)
            self.assertEqual(("PASS", [], head, name), (report["status"], report["errors"], report["scanned_head"], report["kind"]))
            first = _produce(root, kind, head)
            second = _produce(root, kind, head)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(b"", _git_bytes(root, "status", "--porcelain", "--untracked-files=normal"))
            text = first.stdout.decode("utf-8")
            self.assertNotIn(str(root), text)
            self.assertNotIn("/tmp/", text)
            self.assertNotIn("/home/", text)
        cell = producer_oracle(root, "cell", head)
        self.assertEqual((3, 18, 2, 0), (cell["rows"], cell["cells"], cell["cited_tests"], cell["collect_exit"]))
        self.assertEqual({"FIXED": 3, "N/A": 11, "PASS": 4}, cell["counts"])
        path = producer_oracle(root, "path", head)
        self.assertEqual(head, path["commit"])
        self.assertEqual((6, 1, 5, 3, 3), (path["change_set_files"], path["files_with_rows"], path["files_without_rows"], path["functions_examined"], path["rows"]))
        self.assertEqual(
            {"docs/note.md", "inputs_tree", "reports/tests/test_sample_parser.py", "scripts/sample_parser.py", SOURCE_REL},
            set(path["inputs"]),
        )
        self.assertEqual(sha256(PARSER.encode()), path["inputs"]["scripts/sample_parser.py"])
        self.assertEqual(_git(root, "rev-parse", f"{head}:inputs").stdout.strip(), path["inputs"]["inputs_tree"])
        self.assertEqual(([], 2), (path["absent_paths"], path["cycle_data_files"]))

    def test_removed_file_is_listed_and_an_unreadable_input_is_an_error(self) -> None:
        """Matrix row «Controllo degli input»: an input that is omitted is a failure."""
        with tempfile.TemporaryDirectory() as tmp:
            repository = ProducerRepository(Path(tmp) / "repository")
            root = repository.root
            removed = _changed(repository.base, lambda d: d["files_without_rows"].update({"README.md": SENTENCE}))
            head = repository.head(source=removed, files={"README.md": None})
            wanted = producer_oracle(root, "path", head)
            done = _produce(root, "path", head)
            self.assertEqual(canonical(wanted), done.stdout, done.stderr.decode("utf-8", "replace")[-600:])
            self.assertEqual(("PASS", ["README.md"]), (wanted["status"], wanted["absent_paths"]))
            self.assertNotIn("README.md", wanted["inputs"])
            self.assertEqual(
                wanted["change_set_files"],
                len(wanted["inputs"]) - 1 + len(wanted["absent_paths"]) + wanted["cycle_data_files"],
            )
            self.assertEqual(7, wanted["change_set_files"])
            # The tree of the head lists the file and its bytes cannot be read.
            blob = _git(root, "rev-parse", f"{head}:docs/note.md").stdout.strip()
            self.assertTrue(_is_hex(blob, 40))
            (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
            self.assertIsNone(_git_bytes(root, "cat-file", "blob", f"{head}:docs/note.md"))
            wanted = producer_oracle(root, "path", head)
            done = _produce(root, "path", head)
            self.assertEqual(canonical(wanted), done.stdout, done.stderr.decode("utf-8", "replace")[-600:])
            self.assertEqual(1, done.returncode)
            self.assertEqual(
                ("FAIL", ["input unreadable at the scanned head: docs/note.md"]),
                (wanted["status"], wanted["errors"]),
            )
            self.assertNotIn("docs/note.md", wanted["inputs"])

    def test_git_answers_that_are_missing_or_disagree_stop_the_path_scan(self) -> None:
        """The list of the removed paths is a second answer of Git: it must be read and be part of the first."""
        module = _load("rem0066_scan_produce_under_test", PRODUCER)
        repository = self.repository
        head = repository.head()
        real = module._git
        self.assertEqual("PASS", module.produce("path", repository.root, head)["status"])
        answers: dict[str, Callable[[tuple[str, ...]], bool]] = {
            "no list of the change set": lambda args: args[:2] == ("diff", "--name-only") and "--diff-filter=D" not in args,
            "no list of the removed paths": lambda args: "--diff-filter=D" in args,
        }
        for label, selected in answers.items():

            def unanswered(root: Path, *args: str, selected: Callable[[tuple[str, ...]], bool] = selected) -> bytes | None:
                return None if selected(args) else real(root, *args)

            with self.subTest(label=label), mock.patch.object(module, "_git", unanswered):
                report = module.produce("path", repository.root, head)
                self.assertEqual(("FAIL", ["change set unreadable"]), (report["status"], report["errors"]))

        def stranger(root: Path, *args: str) -> bytes | None:
            return b"docs/never.md\0" if "--diff-filter=D" in args else real(root, *args)

        with mock.patch.object(module, "_git", stranger):
            report = module.produce("path", repository.root, head)
        self.assertEqual(("FAIL", ["change set unreadable"]), (report["status"], report["errors"]))

        def undecodable(root: Path, *args: str) -> bytes | None:
            return b"docs/\xff.md\0" if "--diff-filter=D" in args else real(root, *args)

        with mock.patch.object(module, "_git", undecodable):
            report = module.produce("path", repository.root, head)
        self.assertEqual(("FAIL", ["change set unreadable"]), (report["status"], report["errors"]))

    def test_a_change_set_that_is_cut_or_holds_an_empty_name_is_not_read(self) -> None:
        module = _load("rem0066_scan_produce_lists_under_test", PRODUCER)
        repository = self.repository
        head = repository.head()
        real = module._git
        listed = real(repository.root, "diff", "--name-only", "--no-renames", "-z", repository.base, head)
        assert listed is not None
        self.assertTrue(listed.endswith(b"\0") and listed.count(b"\0") == 6, listed)
        answers = {
            "without the final NUL": listed[:-1],
            "one more NUL at the end": listed + b"\0",
            "a NUL at the start": b"\0" + listed,
            "an empty name in the middle": listed.replace(b"\0", b"\0\0", 1),
            "a lone NUL": b"\0",
            "a name without NUL": b"docs/note.md",
        }
        for selected in ("the change set", "the removed paths"):
            for label, answer in answers.items():

                def given(root: Path, *args: str, selected: str = selected, answer: bytes = answer) -> bytes | None:
                    removed = "--diff-filter=D" in args
                    if args[:2] == ("diff", "--name-only") and removed == (selected == "the removed paths"):
                        return answer
                    return real(root, *args)

                with self.subTest(list=selected, answer=label), mock.patch.object(module, "_git", given):
                    self.assertIsNone(module._change_set(repository.root, repository.base, head, *(["--diff-filter=D"] if selected == "the removed paths" else [])))
                    report = module.produce("path", repository.root, head)
                    self.assertEqual(("FAIL", ["change set unreadable"]), (report["status"], report["errors"]))
        self.assertEqual("PASS", module.produce("path", repository.root, head)["status"])

    def test_reports_are_accepted_by_their_consumers(self) -> None:
        """Producer to consumer: the stdout is the blob the scanner checks."""
        repository = self.repository
        head = repository.head()
        with tempfile.TemporaryDirectory() as tmp:
            citation = Path(tmp)
            world = World(head)
            for kind, name in (("cell", "cell_scan"), ("path", "path_scan")):
                world.cite(name, raw=_produce(repository.root, kind, head).stdout)
            materialise(world, citation)
            for kind in ("cell", "path"):
                self.assertEqual("PASS", oracle(kind, citation, MANIFEST_REL)["status"], kind)
                actual = _run_scanner(citation, kind, MANIFEST_REL, None)
                self.assertEqual(("PASS", None, 0), (actual["status"], actual["code"], actual["exit"]), kind)
            swapped = World(head)
            swapped.cite("cell_scan", raw=world.files[world.cited_name("path_scan")])
            materialise(swapped, citation / "swapped")
            actual = _run_scanner(citation / "swapped", "cell", MANIFEST_REL, None)
            self.assertEqual(("FAIL", "ARTEFACT_KIND_MISMATCH", 1), (actual["status"], actual["code"], actual["exit"]))

    def test_preconditions_stop_the_producer_without_a_pass_report(self) -> None:
        repository = self.repository
        root = repository.root
        head = repository.head()
        for kind in ("cell", "path"):
            report = self._check(kind, head, expected_head=repository.base)
            self.assertEqual(["head is not the expected head"], report["errors"])
        # The expected head is compared as text with the head Git prints: 40 lowercase hexadecimal characters.
        for label, text in (
            ("empty", ""),
            ("abbreviated", head[:12]),
            ("upper case", head.upper()),
            ("non-ASCII digits", "\uff11" * 40),
            ("symbolic name", "HEAD"),
            ("padded", f" {head}"),
        ):
            for kind in ("cell", "path"):
                with self.subTest(expected=label, kind=kind):
                    wanted = producer_oracle(root, kind, text)
                    self.assertEqual(["head is not the expected head"], wanted["errors"])
                    done = _produce(root, kind, text)
                    self.assertEqual(canonical(wanted), done.stdout)
                    self.assertEqual(1, done.returncode)
        (root / "docs" / "note.md").write_bytes(b"changed\n")
        self.assertEqual(["tree has changes or untracked files"], self._check("path", head)["errors"])
        _git(root, "checkout", "-q", "--", "docs/note.md")
        (root / "untracked.txt").write_bytes(b"new\n")
        self.assertEqual(["tree has changes or untracked files"], self._check("cell", head)["errors"])
        (root / "untracked.txt").unlink()
        for label, base in (("unrelated", repository.unrelated), ("unknown", "9" * 40)):
            other = repository.head(source=source_document(base))
            for kind in ("cell", "path"):
                report = self._check(kind, other)
                self.assertEqual(["base is not an ancestor of the scanned head"], report["errors"], label)

    def test_unreadable_or_malformed_source_is_a_typed_failure(self) -> None:
        repository = self.repository
        text = canonical(source_document(repository.base)).decode()
        variants: list[tuple[str, dict[str, Any]]] = [
            ("source unreadable", {"raw_source": b"\xff\xfe"}),
            ("source unreadable", {"raw_source": b"{"}),
            ("source unreadable", {"raw_source": b"[]"}),
            ("source unreadable", {"raw_source": text.replace('"searches": [', '"searches": [NaN, ').encode()}),
            ("source unreadable", {"raw_source": text.replace('"base":', '"base": "x", "base":', 1).encode()}),
            ("source unreadable", {"raw_source": text.replace('"base"', '"\\ud800"', 1).encode()}),
            ("source unreadable", {"files": {SOURCE_REL: None}}),
            ("source keys", {"source": _changed(repository.base, lambda d: d.update(note="x"))}),
            ("source keys", {"source": _changed(repository.base, lambda d: d.pop("searches"))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base="HEAD"))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base=7))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base=""))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base=repository.base[:39]))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base=repository.base.upper()))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base="\uff11" * 40))}),
            ("source base", {"source": _changed(repository.base, lambda d: d.update(base=None))}),
            ("source table", {"source": _changed(repository.base, lambda d: d.update(table=[]))}),
            ("source table", {"source": _changed(repository.base, lambda d: d.update(table={}))}),
            ("source files_without_rows", {"source": _changed(repository.base, lambda d: d.update(files_without_rows=[]))}),
            ("source files_without_rows", {"source": _changed(repository.base, lambda d: d["files_without_rows"].update({"docs/note.md": 1}))}),
            ("source searches", {"source": _changed(repository.base, lambda d: d.update(searches=[]))}),
            ("source searches", {"source": _changed(repository.base, lambda d: d.update(searches=[""]))}),
        ]
        for error, arguments in variants:
            head = repository.head(**arguments)
            for kind in ("cell", "path"):
                with self.subTest(error=error, kind=kind, arguments=sorted(arguments)):
                    self.assertEqual([error], self._check(kind, head)["errors"])

    def test_each_cell_rule_has_its_own_error(self) -> None:
        repository = self.repository

        def checks(row: int, name: str, value: Any) -> Callable[[dict[str, Any]], Any]:
            return lambda d: d["table"][row]["checks"].update({name: value})

        cases: list[tuple[list[str], Callable[[dict[str, Any]], Any]]] = [
            (["row 1 boundary_digests N/A without a sentence"], checks(1, "boundary_digests", "N/A")),
            (["row 1 boundary_digests N/A without a sentence"], checks(1, "boundary_digests", "N/A: no digest on this path, none at all here")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: the decoding error is now typed.")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: ()")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: (")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: (every decoding error)")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: strict decoding ()")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: strict decoding ( . )")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: strict decoding (every decoding error")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: - (every decoding error)")),
            (["row 0 strict_decoding FIXED does not name a class"], checks(0, "strict_decoding", "FIXED: strict decoding )every decoding error(")),
            (["row 0 finite_numbers is N/A on a reread path"], checks(0, "finite_numbers", CHECKS_PLAIN["finite_numbers"])),
            (["row 0 strict_decoding is N/A on a reread path"], checks(0, "strict_decoding", CHECKS_PLAIN["finite_numbers"])),
            (["row 0 types_before_conversions is N/A on a reread path"], checks(0, "types_before_conversions", CHECKS_PLAIN["finite_numbers"])),
            (["row 2 finite_numbers is not PASS, FIXED or N/A"], checks(2, "finite_numbers", "TODO: later")),
            (["row 2 finite_numbers is not PASS, FIXED or N/A"], checks(2, "finite_numbers", "/home/example/cell: later")),
            (["row 2 finite_numbers empty"], checks(2, "finite_numbers", "")),
            (["row 2 finite_numbers empty"], checks(2, "finite_numbers", None)),
            (
                ["row 1 check keys are not the six"],
                lambda d: d["table"][1]["checks"].pop("types_before_conversions"),
            ),
            (["row 1 checks is not an object", "row 1 missing checks"], lambda d: d["table"][1].update(checks=[])),
            (["row 0 has no tests", "row 0 missing tests"], lambda d: d["table"][0].update(tests=[])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py"])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=[5])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py::"])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["::test_load"])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py::test_load "])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser::test_load"])),
            (["row 0 test 0 is not path::function"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py::SampleTests::test_read::extra"])),
            (["cited test is not one collected test: reports/tests/test_sample_parser.py::SampleTests"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py::SampleTests"])),
            (
                ["cited test is not one collected test: reports/tests/test_sample_parser.py::SampleTests"],
                lambda d: d["table"][1].update(tests=["reports/tests/test_sample_parser.py::SampleTests", "reports/tests/test_sample_parser.py::test_load"]),
            ),
            (["pytest collect failed with exit 4"], lambda d: d["table"][0].update(tests=["reports/tests/test_sample_parser.py::test_absent"])),
            (["row 1 test 0 is not a file of the scanned head"], lambda d: d["table"][1].update(tests=["reports/tests/test_absent.py::test_load"])),
            (["row 1 test 1 is not a file of the scanned head"], lambda d: d["table"][1].update(tests=["reports/tests/test_sample_parser.py::test_load", "reports/tests/test_absent.py::test_load"])),
            (["row 2 test 1 is not path::function"], lambda d: d["table"][2].update(tests=["reports/tests/test_sample_parser.py::test_load", "/tmp/static-probe.py"])),
            (["row 1 check keys are not the six"], lambda d: d["table"][1]["checks"].update({"/home/example/check": ""})),
            (["row 1 check keys are not the six"], lambda d: d["table"][1]["checks"].update({"extra": "TODO: later"})),
            (["row 2 missing function"], lambda d: d["table"][2].pop("function")),
            (["row 2 missing paths"], lambda d: d["table"][2].update(paths=[])),
            (["row 2 paths is not a list of strings"], lambda d: d["table"][2].update(paths=[1])),
            (["row 2 file is not a string"], lambda d: d["table"][2].update(file=5)),
            (["row 1 missing rereads_stored_data"], lambda d: d["table"][1].pop("rereads_stored_data")),
            (["row 1 rereads_stored_data is not a boolean"], lambda d: d["table"][1].update(rereads_stored_data=0)),
            (["row 1 rereads_stored_data is not a boolean"], lambda d: d["table"][1].update(rereads_stored_data="false")),
            (["row 1 has an unknown key"], lambda d: d["table"][1].update(note="x")),
            (["row 1 has an unknown key"], lambda d: d["table"][1].update({"note": "x", "/home/example/key": "y"})),
            (["row 1 is not an object"], lambda d: d["table"].__setitem__(1, "row")),
        ]
        for errors, change in cases:
            head = repository.head(source=_changed(repository.base, change))
            with self.subTest(errors=errors):
                report = self._check("cell", head)
                self.assertEqual(errors, report["errors"])
                self.assertEqual("FAIL", report["status"])

    def test_a_cited_test_is_what_pytest_collects_and_not_what_the_syntax_tree_shows(self) -> None:
        """Option A1: a cited test is one test ``pytest --collect-only`` lists in ROOT."""
        repository = self.repository
        files = {COLLECTION_MODULE: COLLECTION_CLASSES.encode(), BROKEN_MODULE: b"def broken(:\n"}

        def citing(*cited: str) -> str:
            def change(document: dict[str, Any]) -> None:
                # Every row cites the same tests: no other cited test is collected with them.
                for row in document["table"]:
                    row.update(tests=list(cited))
                document["files_without_rows"].update({COLLECTION_MODULE: SENTENCE, BROKEN_MODULE: SENTENCE})

            return repository.head(source=_changed(repository.base, change), files=files)

        def wanted(code: int, others: list[str]) -> tuple[str, int, list[str]]:
            if code != 0:
                return "FAIL", code, [f"pytest collect failed with exit {code}"]
            errors = [f"cited test is not one collected test: {identifier}" for identifier in sorted(others)]
            return ("FAIL" if errors else "PASS"), 0, errors

        self.assertEqual(25, len(COLLECTION_CASES))
        self.assertEqual({(0, True): 6, (0, False): 4, (4, None): 14, (5, None): 1}, {key: list(COLLECTION_CASES.values()).count(key) for key in set(COLLECTION_CASES.values())})
        for identifier, (code, one_test) in COLLECTION_CASES.items():
            head = citing(identifier)
            with self.subTest(cited=identifier):
                report = self._check("cell", head)
                self.assertEqual(
                    wanted(code, [] if one_test is not False else [identifier]),
                    (report["status"], report["collect_exit"], report["errors"]),
                )
        for names, code, others in COLLECTION_MIXTURES:
            cited = [f"{COLLECTION_MODULE}::{name}" for name in names]
            head = citing(*cited)
            with self.subTest(mixture=names):
                report = self._check("cell", head)
                self.assertEqual(
                    wanted(code, [f"{COLLECTION_MODULE}::{name}" for name in others]),
                    (report["status"], report["collect_exit"], report["errors"]),
                )

    def test_a_cited_test_names_a_regular_file_of_the_scanned_head(self) -> None:
        """A cited test that names no regular file of the head is refused by its position: pytest never reads it."""
        repository = self.repository
        sample = "reports/tests/test_sample_parser.py"
        not_a_file = ["row 0 test 0 is not a file of the scanned head"]
        not_an_id = ["row 0 test 0 is not path::function"]
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "test_outside.py"
            collected = Path(tmp) / "collected"
            outside.write_text(
                f"from pathlib import Path\n\nPath({str(collected)!r}).write_text('x')\n\n\ndef test_outside():\n    assert True\n",
                encoding="utf-8",
            )
            cases: list[tuple[str, str, list[str]]] = [
                ("a file the head does not hold", "reports/tests/test_absent.py::test_load", not_a_file),
                ("a file outside the checkout", f"{outside}::test_outside", not_a_file),
                ("a path above the checkout", f"../{sample}::test_load", not_a_file),
                ("a path that begins with a dot", f"./{sample}::test_load", not_a_file),
                ("a path with a doubled separator", sample.replace("tests/", "tests//") + "::test_load", not_a_file),
                ("a path in another case", sample.replace("reports", "Reports") + "::test_load", not_a_file),
                ("a link to a test file", "reports/tests/test_link.py::test_load", not_a_file),
                ("a directory", "reports/tests/directory.py::test_load", not_a_file),
                ("an option of pytest", "--rootdir=reports/tests/test_sample_parser.py::test_load", not_a_file),
                ("a path with a line feed at its end", f"{sample}\n::test_load", not_an_id),
                ("a case of a parametrized test", f"{sample}::test_load[1]", not_an_id),
                ("a function with a blank inside", f"{sample}::test load", not_an_id),
                ("a function with a letter that is not ASCII", f"{sample}::test_lo\u00e0d", not_an_id),
                ("a function with a digit that is not ASCII", f"{sample}::test_load\uff11", not_an_id),
                ("a function that begins with a digit", f"{sample}::1test", not_an_id),
                ("a function with a dash", f"{sample}::test-load", not_an_id),
                ("a function that is an option", f"{sample}::--collect-only", not_an_id),
                ("a function with a final line feed", f"{sample}::test_load\n", not_an_id),
                ("a class with a blank inside", f"{sample}::Sample Tests::test_read", not_an_id),
                ("a class with a full stop", f"{sample}::Sample.Tests::test_read", not_an_id),
                ("an empty class", f"{sample}::::test_read", not_an_id),
                ("a workstation path without a function", "/tmp/static-probe.py", not_an_id),
            ]
            for label, identifier, errors in cases:
                repository.head(
                    source=_changed(repository.base, lambda d, identifier=identifier: d["table"][0].update(tests=[identifier])),
                    files={"reports/tests/directory.py/test_inside.py": TESTS.encode()},
                )
                (repository.root / "reports/tests/test_link.py").symlink_to("test_sample_parser.py")
                head = repository.commit("a link to a test file")
                with self.subTest(cited=label):
                    report = self._check("cell", head)
                    self.assertEqual(("FAIL", None, errors), (report["status"], report["collect_exit"], report["errors"]))
                    # The file outside the checkout was never imported.
                    self.assertFalse(collected.exists())
            # The link and the directory are entries of the tree, and neither is a regular file.
            files = regular_files_reference(repository.root, head)
            self.assertIn(sample, files)
            self.assertNotIn("reports/tests/test_link.py", files)
            self.assertIn("reports/tests/directory.py/test_inside.py", files)

    def test_a_cited_test_is_never_an_option_of_pytest(self) -> None:
        """A file whose name begins with a dash is a file: the cited tests follow ``--``."""
        repository = self.repository
        for name in ("-k.py", "--collect-only.py"):

            def change(document: dict[str, Any], name: str = name) -> None:
                for row in document["table"]:
                    row.update(tests=[f"{name}::test_dash"])

            head = repository.head(source=_changed(repository.base, change), files={name: b"def test_dash():\n    assert True\n"})
            with self.subTest(file=name):
                report = self._check("cell", head)
                self.assertEqual(("PASS", 0, []), (report["status"], report["collect_exit"], report["errors"]))

    def test_no_text_of_the_source_reaches_the_report(self) -> None:
        """The report holds no workstation path: a text of the source is never copied, also when it is FAIL."""
        repository = self.repository
        sample = "reports/tests/test_sample_parser.py"

        def slots(marker: str) -> dict[str, Callable[[dict[str, Any]], Any]]:
            return {
                "cited test": lambda d: d["table"][0].update(tests=[marker]),
                "second cited test": lambda d: d["table"][1].update(tests=[f"{sample}::test_load", marker]),
                "path of a cited test": lambda d: d["table"][0].update(tests=[f"{marker}.py::test_load"]),
                "class of a cited test": lambda d: d["table"][0].update(tests=[f"{sample}::{marker}::test_read"]),
                "function of a cited test": lambda d: d["table"][0].update(tests=[f"{sample}::{marker}"]),
                "key of a row": lambda d: d["table"][1].update({marker: "x"}),
                "key of the checks": lambda d: d["table"][1]["checks"].update({marker: "PASS: x"}),
                "key of the checks with an empty cell": lambda d: d["table"][1]["checks"].update({marker: ""}),
                "kind of a cell": lambda d: d["table"][2]["checks"].update(finite_numbers=f"{marker}: later"),
                "file of a row": lambda d: d["table"].append(dict(d["table"][0], file=marker)),
                "function of a row": lambda d: d["table"].append(dict(d["table"][0], function=marker)),
                "path of a sentence": lambda d: d["files_without_rows"].update({marker: SENTENCE}),
                "sentence": lambda d: d["files_without_rows"].update({"docs/note.md": marker}),
                "texts the scans do not check": lambda d: (d["table"][0].update(paths=[marker], text_form=marker, oracle=marker), d["searches"].append(marker)),
                "base": lambda d: d.update(base=marker),
                "key of the source": lambda d: d.update({marker: 1}),
            }

        runs = 0
        failed = 0
        for marker in ("/home/ocor-marker/probe.py", "/tmp/ocor-marker/probe.py::test_probe"):
            for slot, change in slots(marker).items():
                head = repository.head(source=_changed(repository.base, change))
                for kind in ("cell", "path"):
                    done = _produce(repository.root, kind, head)
                    runs += 1
                    failed += done.returncode == 1
                    with self.subTest(marker=marker, slot=slot, kind=kind):
                        self.assertNotIn(b"ocor-marker", done.stdout)
                        self.assertNotIn(str(repository.root).encode(), done.stdout)
                        self.assertEqual(canonical(producer_oracle(repository.root, kind, head)), done.stdout)
        self.assertEqual(2 * 16 * 2, runs)
        # For each marker: nine texts only the cell scan reads, four only the path scan reads, two both read.
        self.assertEqual(2 * (9 + 4 + 2 * 2), failed)

    def test_the_tree_of_the_scanned_head_is_read_in_the_exact_form(self) -> None:
        """The listing of the tree is an answer of Git: its records, each ended by NUL, or no list at all."""
        module = _load("rem0066_scan_produce_tree_under_test", PRODUCER)
        repository = self.repository
        head = repository.head()
        real = module._git
        listed = real(repository.root, "ls-tree", "-r", "-z", "--full-tree", head)
        assert listed is not None
        self.assertEqual(8, len(regular_files_reference(repository.root, head)))
        # No list, and a list that is not the listing, stop both scans.
        answers: dict[str, bytes | None] = {
            "no answer": None,
            "a cut listing": listed[:-1],
            "an empty record": listed + b"\0",
            "another mode": listed.replace(b"100644", b"100600", 1),
            "a text that is not the listing": b"fatal: not a tree object\n",
        }
        for label, answer in answers.items():

            def given(root: Path, *args: str, answer: bytes | None = answer) -> bytes | None:
                return answer if args[0] == "ls-tree" else real(root, *args)

            with self.subTest(answer=label), mock.patch.object(module, "_git", given):
                for kind in ("cell", "path"):
                    report = module.produce(kind, repository.root, head)
                    self.assertEqual(("FAIL", ["tree of the scanned head unreadable"]), (report["status"], report["errors"]))
        self.assertEqual("PASS", module.produce("path", repository.root, head)["status"])
        # The reader itself, on every answer built from two records at most, against the reference.
        self.assertEqual(regular_files_reference(repository.root, head), module._regular_files(repository.root, head))
        oid = b"a" * 40
        pieces = {
            "a file": b"100644 blob " + oid + b"\ta.py\0",
            "an executable file": b"100755 blob " + oid + b"\tb.py\0",
            "a link": b"120000 blob " + oid + b"\tlink.py\0",
            "a submodule": b"160000 commit " + oid + b"\tmodule\0",
            "a name with a tab and a line feed": b"100644 blob " + oid + b"\ta\tb\nc.py\0",
            "a record without the final NUL": b"100644 blob " + oid + b"\tc.py",
            "an empty record": b"\0",
            "a record without a tab": b"100644 blob " + oid + b" d.py\0",
            "a record without a name": b"100644 blob " + oid + b"\t\0",
            "another mode": b"100600 blob " + oid + b"\te.py\0",
            "a tree": b"040000 tree " + oid + b"\tdirectory\0",
            "the mode of a file with the type of a tree": b"100644 tree " + oid + b"\tj.py\0",
            "a type in upper case": b"100644 BLOB " + oid + b"\tk.py\0",
            "an object id of 39 characters": b"100644 blob " + oid[:39] + b"\tf.py\0",
            "an object id in upper case": b"100644 blob " + oid.upper() + b"\tg.py\0",
            "a name that is not UTF-8": b"100644 blob " + oid + b"\t\xff.py\0",
            "a mode with one more blank": b"100644  blob " + oid + b"\th.py\0",
            "a line feed after the record": b"100644 blob " + oid + b"\ti.py\0\n",
        }
        cases = 0
        read = 0
        for size in (0, 1, 2):
            for chosen in itertools.product(pieces.values(), repeat=size):
                raw = b"".join(chosen)

                def answered(root: Path, *args: str, raw: bytes = raw) -> bytes | None:
                    return raw if args[0] == "ls-tree" else real(root, *args)

                with mock.patch.object(module, "_git", answered):
                    self.assertEqual(tree_listing_reference(raw), module._regular_files(repository.root, head), raw)
                cases += 1
                read += tree_listing_reference(raw) is not None
        self.assertEqual((1 + 18 + 324, 1 + 5 + 40), (cases, read))
        self.assertEqual({"a.py", "b.py"}, tree_listing_reference(b"".join(list(pieces.values())[:4])))
        self.assertIsNone(module._regular_files(repository.root, "0" * 40))
        for label, answer in answers.items():

            def given_again(root: Path, *args: str, answer: bytes | None = answer) -> bytes | None:
                return answer if args[0] == "ls-tree" else real(root, *args)

            with self.subTest(reader=label), mock.patch.object(module, "_git", given_again):
                self.assertIsNone(module._regular_files(repository.root, head))

    def test_a_row_file_the_tree_lists_and_git_does_not_give_is_unreadable(self) -> None:
        repository = self.repository
        root = repository.root
        head = repository.head()
        blob = _git(root, "rev-parse", f"{head}:scripts/sample_parser.py").stdout.strip()
        self.assertTrue(_is_hex(blob, 40))
        (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        report = self._check("path", head)
        self.assertEqual(
            ("FAIL", ["input unreadable at the scanned head: scripts/sample_parser.py", "row file unreadable at the scanned head: scripts/sample_parser.py"]),
            (report["status"], report["errors"]),
        )

    def test_each_path_rule_has_its_own_error(self) -> None:
        repository = self.repository
        base = repository.base
        extra_function = PARSER.encode() + b"\n\ndef added():\n    return 1\n"
        state = {"reports/development/EXECUTION_STATE.json": b"{}\n"}
        cases: list[tuple[list[str], dict[str, Any]]] = [
            (["function without a row: scripts/sample_parser.py::added"], {"files": {"scripts/sample_parser.py": extra_function}}),
            (["row 2 function is not in its file"], {"files": {"scripts/sample_parser.py": PARSER.replace("async def poll", "async def wait").encode()}, "source": _changed(base, lambda d: d["table"].append(dict(d["table"][2], function="Reader.wait")))}),
            (["row file does not parse: scripts/sample_parser.py"], {"files": {"scripts/sample_parser.py": b"def broken(:\n"}}),
            (["row file does not parse: scripts/sample_parser.py"], {"files": {"scripts/sample_parser.py": b"\xff\xfe"}}),
            (["row 3 file is absent at the scanned head"], {"source": _changed(base, lambda d: d["table"].append(dict(d["table"][0], file="scripts/absent.py")))}),
            (["file without a row or a sentence: docs/extra.md"], {"files": {"docs/extra.md": b"extra\n"}}),
            (["file without a row or a sentence: docs/note.md"], {"source": _changed(base, lambda d: d["files_without_rows"].pop("docs/note.md"))}),
            (["file without a row or a sentence: README.md"], {"files": {"README.md": None}}),
            (
                ["change set holds a state file: reports/development/EXECUTION_STATE.json"],
                {"files": state, "source": _changed(base, lambda d: d["files_without_rows"].update({"reports/development/EXECUTION_STATE.json": SENTENCE}))},
            ),
            (
                ["change set holds a state file: reports/development/TERMINAL_BLOCKED_REPORT.json"],
                {"files": {"reports/development/TERMINAL_BLOCKED_REPORT.json": b"{}\n"}, "source": _changed(base, lambda d: d["files_without_rows"].update({"reports/development/TERMINAL_BLOCKED_REPORT.json": SENTENCE}))},
            ),
            (["file has rows and a sentence: scripts/sample_parser.py"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"scripts/sample_parser.py": SENTENCE}))}),
            (["sentence 0 is for a path outside the change set"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"docs/absent.md": SENTENCE}))}),
            (["sentence 0 is not a sentence"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"docs/note.md": "No parser"}))}),
            (["sentence 0 is not a sentence"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"docs/note.md": ""}))}),
            (["sentence 4 is not a sentence"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"reports/tests/test_sample_parser.py": "/home/example/sentence"}))}),
            (["sentence 0 is for a path outside the change set", "sentence 0 is not a sentence"], {"source": _changed(base, lambda d: d["files_without_rows"].update({"/home/example/absent.md": "short"}))}),
            (["row 3 file is absent at the scanned head"], {"source": _changed(base, lambda d: d["table"].append(dict(d["table"][0], file="./scripts/sample_parser.py")))}),
            (["row 3 function is not in its file", "row 4 function is not in its file"], {"source": _changed(base, lambda d: d["table"].extend([dict(d["table"][0], function="/home/example/function"), dict(d["table"][0], function="absent"), dict(d["table"][0], function="absent")]))}),
            (["row 1 has no file or function"], {"source": _changed(base, lambda d: (d["table"][1].pop("function"), d["table"].append(dict(d["table"][0], function="Reader.read"))))}),
            (["inputs tree unresolved"], {"files": {"inputs/normative/a.md": None}, "source": _changed(base, lambda d: d["files_without_rows"].update({"inputs/normative/a.md": SENTENCE}))}),
        ]
        for errors, arguments in cases:
            head = repository.head(**arguments)
            with self.subTest(errors=errors):
                report = self._check("path", head)
                self.assertEqual(errors, report["errors"])
                self.assertEqual("FAIL", report["status"])

    def test_path_report_is_the_input_record_of_the_qualifying_commit(self) -> None:
        """Q, a citation and V: the input check passes, then fails on a changed input."""
        repository = self.repository
        root = repository.root
        head = repository.head()
        report = _produce(root, "path", head).stdout
        wanted = producer_oracle(root, "path", head)
        self.assertEqual(canonical(wanted), report)
        record = f"{ARTEFACT_DIR}/{sha256(report)}.json"
        repository.write({record: report, MANIFEST_REL: canonical({"cycle_id": "fixture", "cited": True})})
        repository.commit("citation")

        def check() -> dict[str, Any]:
            done = subprocess.run(
                [sys.executable, str(ROOT / INPUT_CHECK), "--root", str(root), "--execution-commit", head, "--record", str(root / record)],
                check=False,
                capture_output=True,
            )
            payload = json.loads(done.stdout)
            self.assertEqual(0 if payload["status"] == "PASS" else 1, done.returncode)
            return dict(payload)

        payload = check()
        self.assertEqual("PASS", payload["status"], payload)
        self.assertEqual(len(wanted["inputs"]) - 1, payload["checked_inputs"])
        self.assertEqual(4, payload["checked_inputs"])
        repository.write({"scripts/sample_parser.py": PARSER.encode() + b"# changed after the qualifying commit\n"})
        repository.commit("a code change after the qualifying commit")
        payload = check()
        self.assertEqual("FAIL", payload["status"])
        self.assertIn(
            ("scripts/sample_parser.py", "changed between the execution commit and HEAD"),
            {(item.get("input_path"), item["reason"]) for item in payload["findings"]},
        )


# --- projection: photograph, transitions and the parent commit ---------------------


def manifest_shape(document: Any) -> bool:
    if not isinstance(document, dict) or not CORE_KEYS <= set(document) <= KNOWN_KEYS:
        return False
    commit = document["qualifying_commit"]
    if not _is_hex(commit, 40) or not _text(document["cycle_id"]):
        return False
    for name, keys in STEP_KEYS.items():
        step = document.get(name)
        if step is None:
            continue
        if not isinstance(step, dict) or set(step) != keys:
            return False
        head = step[STEP_HEAD[name]]
        if not _is_hex(head, 40) or (name != "verification" and head != commit):
            return False
        if any(key.endswith("_sha256") and not _is_hex(value, 64) for key, value in step.items()):
            return False
        if "attachments" not in step:
            continue
        entries = step["attachments"]
        if not isinstance(entries, list):
            return False
        listed: list[tuple[int, str]] = []
        for entry in entries:
            if not (
                isinstance(entry, dict)
                and set(entry) == {"lane", "name", "sha256"}
                and _count(entry["lane"])
                and _text(entry["name"])
                and _is_hex(entry["sha256"], 64)
            ):
                return False
            listed.append((entry["lane"], entry["name"]))
        # The 21 files of a campaign, each once, and no other.
        if len(listed) != len(REQUIRED_ATTACHMENTS) or set(listed) != REQUIRED_ATTACHMENTS:
            return False
    # The seal comes last: a verification stands only on a manifest with every other step.
    if document.get("verification") is not None and any(
        document.get(name) is None for name in STEP_KEYS if name != "verification"
    ):
        return False
    return True


SEVERITIES = frozenset({"critical", "high", "medium", "low"})


def _cited_json(root: Path, cited: Any) -> tuple[str | None, bytes]:
    """The bytes of a cited JSON file, or the code that refuses the file."""
    if not _is_hex(cited, 64):
        return "ARTEFACT_ABSENT", b""
    path = root / ARTEFACT_DIR / f"{cited}.json"
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size > CEILING:
            return "ARTEFACT_ABSENT", b""
        raw = path.read_bytes()
    except OSError:
        return "ARTEFACT_ABSENT", b""
    if sha256(raw) != cited:
        return "ARTEFACT_DIGEST_MISMATCH", b""
    return None, raw


def barred_providers_reference(root: Path, review: Any) -> tuple[str | None, set[str]]:
    """The providers the review receipt of a manifest bars from the verification, or the code that refuses it."""
    if not isinstance(review, dict) or set(review) != STEP_KEYS["review"]:
        return "ARTEFACT_ABSENT", set()
    code, raw = _cited_json(root, review["receipt_sha256"])
    if code is not None:
        return code, set()
    blob = _object(raw)
    if blob is None or not _receipt_typed(blob):
        return "ARTEFACT_KIND_MISMATCH", set()
    barred = {_provider(item["provider"]) for item in blob["implementers"]}
    return None, barred | {_provider(item) for item in blob["verifier_excluded_providers"]}


def seal_receipt_code(root: Path, step: Any, review: Any) -> str | None:
    """The code that refuses the receipt a verification step cites, or None.

    Option F1: the receipt has ``kind`` ``verification_receipt``, ``head_sha``
    equal to ``verified_head``, the id and the sha256 of the verdict, the
    verifier, the result and the findings by severity. The order is the one
    of every cited file: presence, digest, kind, subject, result. Then the
    provider of the verifier against the review receipt of the same manifest.
    """
    if not isinstance(step, dict) or set(step) != STEP_KEYS["verification"]:
        return "ARTEFACT_ABSENT"
    cited, head = step["receipt_sha256"], step["verified_head"]
    if not _is_hex(cited, 64):
        return "ARTEFACT_ABSENT"
    path = root / ARTEFACT_DIR / f"{cited}.json"
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size > CEILING:
            return "ARTEFACT_ABSENT"
        raw = path.read_bytes()
    except OSError:
        return "ARTEFACT_ABSENT"
    if sha256(raw) != cited:
        return "ARTEFACT_DIGEST_MISMATCH"
    blob = _object(raw)
    if blob is None or set(blob) != VERIFICATION_KEYS or blob["kind"] != "verification_receipt":
        return "ARTEFACT_KIND_MISMATCH"
    verifier, findings = blob["verifier"], blob["findings"]
    typed = (
        isinstance(blob["head_sha"], str)
        and _text(blob["verdict_id"])
        and _is_hex(blob["verdict_sha256"], 64)
        and isinstance(verifier, dict)
        and set(verifier) == {"agent", "model", "provider"}
        and all(_text(item) for item in verifier.values())
        and isinstance(blob["result"], str)
        and isinstance(findings, dict)
        and set(findings) == SEVERITIES
        and all(_count(item) for item in findings.values())
    )
    if not typed:
        return "ARTEFACT_KIND_MISMATCH"
    if not _is_hex(head, 40) or blob["head_sha"] != head or head[:12] not in blob["verdict_id"]:
        return "ARTEFACT_SUBJECT_MISMATCH"
    if blob["verdict_sha256"] != step["verdict_sha256"]:
        return "OUTCOME_MISMATCH"
    if blob["result"] != "GO_FOR_EVIDENCE_SEAL":
        return "ARTEFACT_RESULT_NOT_PASS"
    code, barred = barred_providers_reference(root, review)
    if code is not None:
        return code
    if _provider(verifier["provider"]) in barred:
        return "ARTEFACT_RESULT_NOT_PASS"
    return None


def same_json(one: Any, two: Any) -> bool:
    """Equality of two decoded JSON values that keeps the types apart.

    Python reads ``True == 1`` and ``1 == 1.0`` as equal. Here a boolean, an
    integer and a real are three different values.
    """
    if type(one) is not type(two):
        return False
    if isinstance(one, dict):
        return set(one) == set(two) and all(same_json(one[key], two[key]) for key in one)
    if isinstance(one, list):
        return len(one) == len(two) and all(same_json(a, b) for a, b in zip(one, two, strict=True))
    if isinstance(one, float):
        return repr(one) == repr(two)
    return bool(one == two)


def legal_transition(previous: dict[str, Any], current: dict[str, Any]) -> bool:
    """Reference of the two transitions. A key that is not there is never read as ``null``."""
    if same_json(previous, current):
        return False
    if [key for key in previous if key not in current]:
        return False
    if all(current.get(name) is None for name in STEP_KEYS):
        return True
    if [key for key in current if key not in previous]:
        return False
    if any(not same_json(previous[key], current[key]) for key in ("qualifying_commit", "cycle_id") if key in previous):
        return False
    held = [name for name in STEP_KEYS if previous.get(name) is not None]
    gained = [name for name in STEP_KEYS if previous.get(name) is None and current.get(name) is not None]
    if not gained or any(not same_json(current.get(name), previous[name]) for name in held):
        return False
    # The seal writes the verification alone, on a manifest that has every other step.
    if "verification" in gained:
        return gained == ["verification"] and all(current.get(name) is not None for name in STEP_KEYS)
    return True


def _plain(root: Path, relative: str) -> Any:
    try:
        return strict_json((root / relative).read_bytes())
    except (OSError, ValueError):
        return _UNREADABLE


_UNREADABLE = object()


def projection_oracle(
    root: Path,
    parent: str | None = None,
    *,
    photograph: bool = True,
    transitions: bool = True,
    seal: bool = True,
) -> list[str]:
    manifest = _plain(root, MANIFEST_REL)
    if manifest is _UNREADABLE:
        return ["manifest unreadable"]
    archive = _plain(root, HISTORICAL_REL)
    if archive is _UNREADABLE:
        return ["archive unreadable"]
    if not isinstance(manifest, dict) or not isinstance(archive, dict):
        return ["root type"]
    failures: set[str] = set()
    if set(archive) != {"current", "history"}:
        failures.add("archive keys")
    current = archive.get("current")
    if not same_json(current, manifest):
        failures.add("current differs from the manifest")
    history = archive.get("history")
    if not isinstance(history, list) or len(history) < 2:
        failures.add("history missing")
        return sorted(failures)
    if any(not isinstance(item, dict) for item in history) or not isinstance(current, dict):
        failures.add("history item")
        return sorted(failures)
    if photograph and tuple(sha256(canonical(item)) for item in history[:2]) != PHOTOGRAPH:
        failures.add("photograph")
    sequence = [*history[1:], current]
    # The form is checked on the manifest too, not only on its copy in the archive.
    if any(not manifest_shape(item) for item in (*sequence, manifest)):
        failures.add("manifest shape")
    if transitions and any(not legal_transition(one, two) for one, two in zip(sequence, sequence[1:], strict=False)):
        failures.add("transition")
    # The seal: the receipt the verification cites is the receipt of that verdict.
    sealed = manifest.get("verification")
    if seal and isinstance(sealed, dict) and seal_receipt_code(root, sealed, manifest.get("review")) is not None:
        failures.add("verification receipt")
    if parent is not None:
        # The parent is a commit. A tree, a path of the index or a text Git reads otherwise is not.
        named = _git_bytes(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{parent}^{{commit}}")
        # One commit id and its line feed, and nothing else: the answer is never trimmed.
        commit = named[:40].decode("ascii") if named is not None and is_git_id_answer(named) else ""
        raw = _git_bytes(root, "show", f"{commit}:{HISTORICAL_REL}") if _is_hex(commit, 40) else None
        try:
            before = strict_json(raw) if raw is not None else None
        except ValueError:
            before = None
        if not isinstance(before, dict) or not isinstance(before.get("history"), list) or "current" not in before:
            failures.add("parent unreadable")
            return sorted(failures)
        earlier = before["history"]
        if not same_json(history[: len(earlier)], earlier):
            failures.add("history prefix differs from the parent")
        elif same_json(current, before["current"]):
            if len(history) != len(earlier):
                failures.add("history changed without a new manifest")
        elif len(history) <= len(earlier) or not same_json(history[len(earlier)], before["current"]):
            failures.add("superseded manifest not appended")
        # S is the child of V: a verification that is new here names the parent commit.
        previous = before["current"]
        now = current.get("verification")
        replay = same_json(current, previous)
        if seal and now is not None:
            if not replay and (not isinstance(now, dict) or now.get("verified_head") != commit):
                failures.add("verified head is not the parent")
            else:
                parent_bytes = _git_bytes(root, "show", f"{commit}:{MANIFEST_REL}")
                committed = _object(parent_bytes) if parent_bytes is not None else None
                if committed is None:
                    failures.add("parent unreadable")
                elif not same_json(committed, previous):
                    failures.add("transition")
                elif not replay and not (
                    committed.get("verification") is None
                    and same_json(current, dict(committed, verification=now))
                    and same_json(history[len(earlier):], [committed])
                ):
                    failures.add("transition")
    return sorted(failures)


def cycle_chain(commit: str) -> list[dict[str, Any]]:
    """The manifests of one qualifying commit, from the rebind to the seal."""
    world = World(commit)
    chain = [json.loads(canonical(world.manifest))]
    for names in (("cell_scan", "path_scan"), ("pre_campaign_gate",), ("review",), ("route_proofs",), ("full_campaign",), ("distinct_check",)):
        for name in names:
            world.cite(name)
        chain.append(json.loads(canonical(world.manifest)))
    # The review receipt of the chain is deposited with every fixture: the seal reads it.
    REVIEW_RECEIPTS[world.cited_name("review")] = world.files[world.cited_name("review")]
    world.manifest["roles_scan"] = {"scanned_head": commit, "stdout_sha256": "5" * 64}
    chain.append(json.loads(canonical(world.manifest)))
    chain.append(sealed(chain[-1], VERIFIED))
    return chain


# The verified citation of the fixtures that have no repository, and the
# receipts the fixtures cite, by their sha256.
VERIFIED = "4" * 40
SEAL_RECEIPTS: dict[str, bytes] = {}
REVIEW_RECEIPTS: dict[str, bytes] = {}


def sealed(manifest: dict[str, Any], head: str, raw: bytes | None = None, **changes: Any) -> dict[str, Any]:
    """The manifest with the verification of ``head``. Its receipt is kept in SEAL_RECEIPTS.

    ``changes`` alter the receipt before it is written. ``raw`` gives the
    bytes of the receipt as they are.
    """
    receipt = verification_receipt(head, **changes)
    for key in [name for name, value in receipt.items() if value is _DROP]:
        del receipt[key]
    body = canonical(receipt) if raw is None else raw
    SEAL_RECEIPTS[sha256(body)] = body
    document: dict[str, Any] = json.loads(canonical(manifest))
    document["verification"] = {
        "receipt_sha256": sha256(body),
        "verdict_sha256": "9" * 64,
        "verified_head": head,
    }
    return document


PROJECTION_RULE_CASES = 48
TRANSITION_POOL = 137
TRANSITION_LEGAL = 1748


class ProjectionFixture:
    """Archives built on the two photographed elements of this repository."""

    def __init__(self) -> None:
        archive = json.loads((ROOT / HISTORICAL_REL).read_text(encoding="utf-8"))
        self.photograph: list[dict[str, Any]] = archive["history"][:2]
        first = self.photograph[1]
        commit = first["qualifying_commit"]
        self.migrated = dict(
            first,
            cell_scan={"scanned_head": commit, "stdout_sha256": "2" * 64},
            path_scan={"scanned_head": commit, "stdout_sha256": "3" * 64},
        )
        self.chain = cycle_chain(Q)
        self.second = cycle_chain(SECOND_Q)

    def tail(self, length: int) -> list[dict[str, Any]]:
        """The first ``length`` manifests after the photograph, across two commits."""
        return json.loads(json.dumps([self.migrated, *self.chain[:7], *self.second][:length]))

    def write(self, root: Path, tail: list[Any], manifest: Any = None, history: list[Any] | None = None) -> None:
        body = [*self.photograph, *tail[:-1]] if history is None else history
        archive = {"current": tail[-1], "history": body}
        (root / MANIFEST_REL).parent.mkdir(parents=True, exist_ok=True)
        (root / MANIFEST_REL).write_bytes(canonical(tail[-1] if manifest is None else manifest))
        (root / HISTORICAL_REL).write_bytes(canonical(archive))
        # The receipt of every seal of the fixtures is deposited. A test removes or alters it.
        (root / ARTEFACT_DIR).mkdir(parents=True, exist_ok=True)
        for digest, body in SEAL_RECEIPTS.items():
            (root / ARTEFACT_DIR / f"{digest}.json").write_bytes(body)
        for name, body in REVIEW_RECEIPTS.items():
            (root / ARTEFACT_DIR / name).write_bytes(body)


def _projection_cli(root: Path, parent: str | None = None, *, joined: bool = False) -> tuple[int, Any]:
    """Run the projection check. With ``joined`` the text is one argument, ``--parent=VALUE``."""
    command = [sys.executable, str(ROOT / PROJECTION)]
    if parent is not None and joined:
        command.append(parent)
    elif parent is not None:
        command.extend(["--parent", parent])
    done = subprocess.run(command, check=False, cwd=root, capture_output=True)
    try:
        payload = json.loads(done.stdout.decode("utf-8"))
    except ValueError:
        payload = {"failures": [f"unparseable: {done.stderr[-300:]!r}"], "status": "UNPARSEABLE"}
    return done.returncode, payload


def _projection_command(root: Path, parent: str | None = None) -> list[str]:
    """The failures the command reports. Its exit code and its status are those the failures ask."""
    code, payload = _projection_cli(root, parent)
    failures = sorted(set(payload["failures"]))
    wanted = (0, "PASS") if not failures else (1, "FAIL")
    if (code, payload["status"]) != wanted:
        return [f"exit {code} and status {payload['status']} with the failures {failures}"]
    return failures


def _projection_helper(module: Any, root: Path, parent: str | None = None) -> list[str]:
    try:
        failures = module.projection_failures(root, parent)
    except (TypeError, ValueError, KeyError, AttributeError, IndexError, OSError, RecursionError) as exc:
        return [f"raised {exc.__class__.__name__}: {exc}"[:160]]
    return sorted(set(failures))


def nul_list_reference(raw: bytes) -> list[str] | None:
    """The names of a NUL-separated list of Git, written as one expression on the bytes.

    Zero or more names, each of one byte or more and each followed by NUL,
    and nothing else; every name is UTF-8.
    """
    if re.fullmatch(rb"(?:[^\x00]+\x00)*", raw) is None:
        return None
    try:
        return [name.decode("utf-8") for name in re.findall(rb"[^\x00]+", raw)]
    except UnicodeDecodeError:
        return None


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


class GitObjectIdTests(unittest.TestCase):
    """An answer of Git that names one object is read in its exact form by every reader of the unit."""

    LINE = b"0123456789abcdef0123456789abcdef01234567\n"

    def test_reader_is_the_reference_on_the_generated_answers(self) -> None:
        helper = _load("rem0066_current_cycle_object_id", HELPER)
        answers = git_id_answers(self.LINE)
        self.assertEqual(GIT_ID_ANSWERS, len(answers))
        self.assertEqual(["the answer"], [name for name, raw in answers if is_git_id_answer(raw)])
        for name, raw in answers:
            with self.subTest(answer=name):
                wanted = self.LINE[:40].decode("ascii") if is_git_id_answer(raw) else None
                self.assertEqual(wanted, helper.git_object_id(raw))
        # Every sequence of the pieces of an answer, against the reference.
        pieces = (self.LINE[:40], self.LINE[:20], b"\n", b" ", b"\r", " ".encode(), b"\x00", b"G", b"")
        cases = 0
        read = 0
        for size in (1, 2, 3):
            for chosen in itertools.product(pieces, repeat=size):
                raw = b"".join(chosen)
                wanted = raw[:40].decode("ascii") if is_git_id_answer(raw) else None
                self.assertEqual(wanted, helper.git_object_id(raw), raw)
                cases += 1
                read += wanted is not None
        self.assertEqual(9 + 81 + 729, cases)
        self.assertGreater(read, 0)
        for other in (None, self.LINE.decode("ascii"), bytearray(self.LINE), [self.LINE], 0, True):
            with self.subTest(other=repr(other)):
                self.assertIsNone(helper.git_object_id(other))

    def test_the_projection_check_reads_the_parent_and_the_base_in_the_exact_form(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_object_id", PROJECTION)
        cases = 0
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            fixture.write(root, fixture.tail(4))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "gate")
            parent = _git(root, "rev-parse", "HEAD").stdout.strip()
            fixture.write(root, fixture.tail(5))
            self.assertEqual([], _projection_helper(module, root, "HEAD"))
            self.assertEqual(sorted([MANIFEST_REL, HISTORICAL_REL]), module.listed_paths(root, "HEAD"))
            for name, raw in git_id_answers(parent.encode("ascii") + b"\n"):
                exact = is_git_id_answer(raw)
                # One responder for each reading: it replaces the first answer it sees.
                with self.subTest(answer=name, reader="reference"), mock.patch.object(
                    subprocess, "run", git_answering(("rev-parse", 0), lambda _real, raw=raw: raw)
                ):
                    self.assertEqual([] if exact else ["parent unreadable"], projection_oracle(root, "HEAD"))
                with self.subTest(answer=name, reader="projection check"), mock.patch.object(
                    subprocess, "run", git_answering(("rev-parse", 0), lambda _real, raw=raw: raw)
                ):
                    self.assertEqual([] if exact else ["parent unreadable"], _projection_helper(module, root, "HEAD"))
                    cases += 1
                with self.subTest(answer=name, reader="listed_paths"), mock.patch.object(
                    subprocess, "run", git_answering(("rev-parse", 0), lambda _real, raw=raw: raw)
                ):
                    listed = module.listed_paths(root, "HEAD")
                    self.assertEqual(sorted([MANIFEST_REL, HISTORICAL_REL]) if is_git_id_answer(raw) else None, listed)
        self.assertEqual(GIT_ID_ANSWERS, cases)

    def test_the_producer_reads_the_head_the_tree_and_the_status_in_the_exact_form(self) -> None:
        module = _load("rem0066_scan_produce_object_id", PRODUCER)
        with tempfile.TemporaryDirectory() as tmp:
            repository = ProducerRepository(Path(tmp) / "repo")
            head = repository.head()
            for kind in ("cell", "path"):
                self.assertEqual("PASS", module.produce(kind, repository.root, head)["status"], kind)
            tree = _git(repository.root, "rev-parse", f"{head}:inputs").stdout.strip()
            checks = (
                ("cell", ("rev-parse", 0), head, "head is not the expected head"),
                ("path", ("rev-parse", 0), head, "head is not the expected head"),
                ("path", ("rev-parse", 1), tree, "inputs tree unresolved"),
            )
            cases = 0
            for kind, target, true_id, error in checks:
                for name, raw in git_id_answers(true_id.encode("ascii") + b"\n"):
                    with self.subTest(kind=kind, target=target, answer=name), mock.patch.object(
                        subprocess, "run", git_answering(target, lambda _real, raw=raw: raw)
                    ):
                        report = module.produce(kind, repository.root, head)
                        if is_git_id_answer(raw):
                            self.assertEqual(("PASS", []), (report["status"], report["errors"]))
                        else:
                            self.assertEqual("FAIL", report["status"])
                            self.assertIn(error, report["errors"])
                            self.assertNotIn("inputs_tree", report.get("inputs", {}))
                        cases += 1
            self.assertEqual(3 * GIT_ID_ANSWERS, cases)
            # A clean tree is the empty answer of the status. An answer of blanks is not it.
            for name, raw in (("space", b" "), ("line end", b"\n"), ("blank line", b" \n"), ("tab", b"\t"), ("no-break space", " ".encode()), ("nul", b"\x00")):
                with self.subTest(status=name), mock.patch.object(
                    subprocess, "run", git_answering(("status", 0), lambda _real, raw=raw: raw)
                ):
                    report = module.produce("cell", repository.root, head)
                    self.assertEqual(("FAIL", ["tree has changes or untracked files"]), (report["status"], report["errors"]))
            with mock.patch.object(subprocess, "run", git_answering(("status", 0), lambda real: real)):
                self.assertEqual("PASS", module.produce("cell", repository.root, head)["status"])


GIT_ID_ANSWERS = 56


class NulListTests(unittest.TestCase):
    """SELF-CHECK-ORACOLO (2026-11-14): the reader of the lists of Git against one expression."""

    def test_reader_is_the_reference_on_every_sequence_of_the_pieces(self) -> None:
        helper = _load("rem0066_current_cycle_lists_under_test", HELPER)
        pieces = (b"", b"\0", b"a", b"a\0", b"dir/b.md\0", "caf\u00e9\0".encode(), b"\xff\0", b" \0", b"\n\0")
        cases = 0
        read = 0
        for size in (1, 2, 3, 4):
            for chosen in itertools.product(pieces, repeat=size):
                raw = b"".join(chosen)
                wanted = nul_list_reference(raw)
                self.assertEqual(wanted, helper.nul_names(raw), raw)
                cases += 1
                read += wanted is not None
        self.assertEqual(9 + 81 + 729 + 6561, cases)
        self.assertGreater(read, 0)
        self.assertGreater(cases - read, 0)
        self.assertEqual([], helper.nul_names(b""))
        self.assertEqual(["a", "a"], helper.nul_names(b"a\0a\0"))
        for other in (None, "a\0", bytearray(b"a\0"), ["a"], 0, True):
            with self.subTest(other=repr(other)):
                self.assertIsNone(helper.nul_names(other))


class ProjectionTests(unittest.TestCase):
    def test_archive_matches_the_manifest_plus_history(self) -> None:
        module = _load("rem0066_cycle_projection_under_test", PROJECTION)
        self.assertEqual([], projection_oracle(ROOT))
        self.assertEqual([], _projection_helper(module, ROOT))
        self.assertEqual((0, {"failures": [], "status": "PASS"}), _projection_cli(ROOT))
        self.assertEqual([], projection_oracle(ROOT, "HEAD"))
        self.assertEqual([], _projection_helper(module, ROOT, "HEAD"))
        manifest = json.loads((ROOT / MANIFEST_REL).read_text(encoding="utf-8"))
        archive = json.loads((ROOT / HISTORICAL_REL).read_text(encoding="utf-8"))
        self.assertEqual(manifest, archive["current"])
        history = archive["history"]
        self.assertEqual(PHOTOGRAPH, tuple(sha256(canonical(item)) for item in history[:2]))
        sequence = [*history[1:], manifest]
        for index, (one, two) in enumerate(zip(sequence, sequence[1:], strict=False)):
            self.assertTrue(legal_transition(one, two), f"transition {index}")
        commit = manifest["qualifying_commit"]
        subjects = {
            "cell_scan": "scanned_head",
            "path_scan": "scanned_head",
            "pre_campaign_gate": "head",
            "review": "head_sha",
            "route_proofs": "head",
            "full_campaign": "head",
            "distinct_check": "head",
            "roles_scan": "scanned_head",
            "verification": "head_sha",
        }
        for name, field in subjects.items():
            step = manifest.get(name)
            if step is None:
                continue
            cited = step[STEP_DIGEST[name]]
            raw = (ROOT / ARTEFACT_DIR / f"{cited}.json").read_bytes()
            self.assertEqual(cited, sha256(raw), name)
            subject = step["verified_head"] if name == "verification" else commit
            self.assertEqual(subject, strict_json(raw)[field], name)
            if name == "verification":
                # The seal: kind, subject, verdict and result of the receipt, not only its digest.
                self.assertIsNone(seal_receipt_code(ROOT, step, manifest.get("review")))
                self.assertTrue(all(manifest.get(other) is not None for other in STEP_KEYS))
            if name in DECISIONS:
                blob = strict_json(raw)
                self.assertEqual("PASS", blob["status"], name)
                self.assertEqual([], blob["errors"], name)
                self.assertEqual(DECISIONS[name], blob["decision"], name)
            for entry in step.get("attachments", []):
                extension = entry["name"].rsplit(".", 1)[-1]
                attached = (ROOT / ARTEFACT_DIR / f"{entry['sha256']}.{extension}").read_bytes()
                self.assertEqual(entry["sha256"], sha256(attached), (name, entry["lane"], entry["name"]))
                self.assertLessEqual(len(attached), CEILING)
        review = manifest.get("review")
        outcome = f"{ARTEFACT_DIR}/{review['receipt_sha256']}.json" if isinstance(review, dict) else None
        for kind in SCANNERS:
            expected = oracle(kind, ROOT, MANIFEST_REL, outcome)
            actual = _run_scanner(ROOT, kind, MANIFEST_REL, outcome)
            self.assertIsNone(_compare(kind, expected, actual, kind))
            self.assertEqual(expected_exit(expected), actual["exit"], kind)
            if kind == "roles" and manifest.get("roles_scan") is not None:
                self.assertEqual(0, actual["exit"])
                self.assertEqual(manifest["roles_scan"]["stdout_sha256"], sha256(actual["stdout"]))

    def test_cited_path_report_is_the_complete_input_record_of_its_commit(self) -> None:
        """Matrix row «Controllo degli input»: the record equals what Git holds at the commit."""
        manifest = strict_json((ROOT / MANIFEST_REL).read_bytes())
        step = manifest["path_scan"]
        if step is None:
            return
        commit = manifest["qualifying_commit"]
        blob = strict_json((ROOT / ARTEFACT_DIR / f"{step['stdout_sha256']}.json").read_bytes())
        # The record is recomputed from the objects of the qualifying commit: they must be here.
        self.assertIsNotNone(
            _git_bytes(ROOT, "cat-file", "-e", f"{commit}^{{commit}}"),
            "the qualifying commit is not in this repository",
        )
        source = _git_bytes(ROOT, "show", f"{commit}:{SOURCE_REL}")
        self.assertIsNotNone(source, "the qualifying commit holds no self-check source")
        assert source is not None
        base = strict_json(source)["base"]
        self.assertTrue(_is_hex(base, 40))
        listed = _git_bytes(ROOT, "diff", "--name-only", "--no-renames", "-z", base, commit)
        self.assertIsNotNone(listed)
        assert listed is not None
        change_set = [name for name in listed.decode("utf-8").split("\0") if name]
        errors: set[str] = set()
        inputs, absent, cycle = input_record(ROOT, commit, change_set, errors)
        self.assertEqual(set(), errors)
        tree = _git_bytes(ROOT, "rev-parse", "--verify", f"{commit}:inputs")
        assert tree is not None
        inputs["inputs_tree"] = tree.decode().strip()
        self.assertGreater(len(inputs), 1)
        self.assertEqual(inputs, blob["inputs"])
        self.assertEqual(len(change_set), blob["change_set_files"])
        self.assertEqual(len(change_set), len(inputs) - 1 + len(absent) + len(cycle))
        if "absent_paths" in blob:
            self.assertEqual((absent, len(cycle)), (blob["absent_paths"], blob["cycle_data_files"]))

    def test_projection_fails_when_the_manifest_differs(self) -> None:
        module = _load("rem0066_cycle_projection_mutant", PROJECTION)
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

    def test_every_stage_of_two_qualifying_commits_is_a_legal_projection(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_stages", PROJECTION)
        stages = 1 + 7 + len(fixture.second)
        self.assertEqual(17, stages)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for length in range(1, stages + 1):
                fixture.write(root, fixture.tail(length))
                self.assertEqual([], projection_oracle(root), length)
                self.assertEqual([], _projection_helper(module, root), length)
                self.assertEqual([], _projection_command(root), length)
            self.assertEqual((0, {"failures": [], "status": "PASS"}), _projection_cli(root))

    def test_each_projection_rule_has_its_own_failure(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_rules", PROJECTION)

        def tail(length: int, change: Callable[[list[Any]], Any]) -> list[Any]:
            items = fixture.tail(length)
            change(items)
            return items

        altered = json.loads(json.dumps(fixture.photograph))
        altered[0]["status"] = "ALTERED"
        second = json.loads(json.dumps(fixture.photograph))
        second[1]["cycle_id"] = "redesign-2"
        cases: list[tuple[str, list[str], dict[str, Any]]] = [
            ("manifest differs", ["current differs from the manifest"], {"tail": fixture.tail(4), "manifest": fixture.tail(3)[-1]}),
            ("first element altered", ["photograph"], {"tail": fixture.tail(4), "history": [*altered, *fixture.tail(4)[:-1]]}),
            ("second element altered", ["photograph", "transition"], {"tail": fixture.tail(1), "history": second}),
            ("first element removed", ["photograph"], {"tail": fixture.tail(4), "history": [fixture.photograph[1], *fixture.tail(4)[:-1]]}),
            ("history of one element", ["history missing"], {"tail": fixture.tail(1), "history": fixture.photograph[:1]}),
            ("history not a list", ["history missing"], {"tail": fixture.tail(1), "history": {}}),
            ("history element not an object", ["history item"], {"tail": fixture.tail(2), "history": [*fixture.photograph, "manifest"]}),
            ("rebind removed from the middle", ["transition"], {"tail": tail(6, lambda items: items.pop(1))}),
            ("element written twice", ["transition"], {"tail": tail(6, lambda items: items.insert(3, json.loads(json.dumps(items[3]))))}),
            ("step returns to null", ["transition"], {"tail": tail(5, lambda items: items[-1].update(cell_scan=None))}),
            ("cited step rewritten", ["transition"], {"tail": tail(5, lambda items: items[-1]["path_scan"].update(stdout_sha256="4" * 64))}),
            ("keys added without a step", ["transition"], {"tail": tail(1, lambda items: items.append(dict(items[0], route_proofs=None, verification=None)))}),
            ("cycle id changes on an advance", ["transition"], {"tail": tail(5, lambda items: items[-1].update(cycle_id="assigned-cycle-2"))}),
            ("commit changes with steps", ["manifest shape", "transition"], {"tail": tail(5, lambda items: items[-1].update(qualifying_commit=OLD))}),
            ("two elements swapped", ["transition"], {"tail": tail(6, lambda items: items.__setitem__(slice(3, 5), [items[4], items[3]]))}),
            ("unknown manifest key", ["manifest shape", "transition"], {"tail": tail(4, lambda items: [item.update(note="x") for item in items[2:]])}),
            ("step with an extra key", ["manifest shape"], {"tail": tail(4, lambda items: [item["cell_scan"].update(note="x") for item in items[2:]])}),
            ("step of another commit", ["manifest shape"], {"tail": tail(4, lambda items: [item["cell_scan"].update(scanned_head=OLD) for item in items[2:]])}),
            ("digest not hexadecimal", ["manifest shape"], {"tail": tail(4, lambda items: [item["cell_scan"].update(stdout_sha256="/home/example/x") for item in items[2:]])}),
            ("attachment not an object", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"].__setitem__(0, "junit") for item in items[6:]])}),
            ("attachment lane boolean", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"][0].update(lane=True) for item in items[6:]])}),
            ("attachment of another lane and name", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"].append({"lane": 9, "name": "other.log", "sha256": "1" * 64}) for item in items[6:]])}),
            ("attachment in place of a required one", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"][2].update(lane=9, name="other.log") for item in items[6:]])}),
            ("attachment under another name", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"][2].update(name="runtime_coverage_post_approval.xml") for item in items[6:]])}),
            ("attachment missing", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"].pop() for item in items[6:]])}),
            ("attachment listed twice", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"].append(dict(item["full_campaign"]["attachments"][0])) for item in items[6:]])}),
            ("attachment listed twice in place of another", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"]["attachments"].__setitem__(2, dict(item["full_campaign"]["attachments"][0])) for item in items[6:]])}),
            ("no attachment at all", ["manifest shape"], {"tail": tail(8, lambda items: [item["full_campaign"].update(attachments=[]) for item in items[6:]])}),
            ("cited step changes a number into a boolean", ["manifest shape", "transition"], {"tail": tail(8, lambda items: items[-1]["full_campaign"]["attachments"][1].update(lane=True))}),
            ("cited step changes a number into a real", ["manifest shape", "transition"], {"tail": tail(8, lambda items: items[-1]["full_campaign"]["attachments"][1].update(lane=1.0))}),
            (
                "manifest with a boolean for a number",
                ["current differs from the manifest", "manifest shape"],
                {"tail": fixture.tail(8), "manifest": tail(8, lambda items: items[-1]["full_campaign"]["attachments"][1].update(lane=True))[-1]},
            ),
            (
                "manifest with a real for a number",
                ["current differs from the manifest", "manifest shape"],
                {"tail": fixture.tail(8), "manifest": tail(8, lambda items: items[-1]["distinct_check"]["attachments"][1].update(lane=1.0))[-1]},
            ),
            (
                "manifest with a text for a number",
                ["current differs from the manifest", "manifest shape"],
                {"tail": fixture.tail(8), "manifest": tail(8, lambda items: items[-1]["full_campaign"]["attachments"][1].update(lane="1"))[-1]},
            ),
            ("step that is not an object", ["manifest shape"], {"tail": tail(4, lambda items: [item.update(cell_scan="PASS") for item in items[2:]])}),
            ("commit not hexadecimal", ["manifest shape", "transition"], {"tail": tail(4, lambda items: items[-1].update(qualifying_commit="HEAD"))}),
            ("cycle id blank", ["manifest shape", "transition"], {"tail": tail(4, lambda items: items[-1].update(cycle_id=" "))}),
            ("step key missing", ["manifest shape", "transition"], {"tail": tail(4, lambda items: [item.pop("review") for item in items[2:]])}),
            # A key that was there is never left out: it is not a step that is null.
            ("verification key lost on an advance", ["transition"], {"tail": tail(4, lambda items: items[-1].pop("verification"))}),
            ("route proofs key lost on an advance", ["transition"], {"tail": tail(4, lambda items: items[-1].pop("route_proofs"))}),
            ("both keys lost on an advance", ["transition"], {"tail": tail(4, lambda items: [items[-1].pop(key) for key in ("route_proofs", "verification")])}),
            ("verification key lost on a rebind", ["transition"], {"tail": tail(9, lambda items: items[-1].pop("verification"))}),
            ("route proofs key lost on a rebind", ["transition"], {"tail": tail(9, lambda items: items[-1].pop("route_proofs"))}),
            ("key lost and never written again", ["transition"], {"tail": tail(5, lambda items: [item.pop("verification") for item in items[3:]])}),
            ("key lost and written again", ["transition"], {"tail": tail(5, lambda items: items[3].pop("verification"))}),
            (
                "manifest file that lost a key",
                ["current differs from the manifest"],
                {"tail": fixture.tail(4), "manifest": {key: value for key, value in fixture.tail(4)[-1].items() if key != "verification"}},
            ),
            (
                "keys added on an advance",
                ["transition"],
                {
                    "tail": tail(
                        1,
                        lambda items: items.append(
                            dict(
                                items[0],
                                route_proofs=None,
                                verification=None,
                                pre_campaign_gate={"head": items[0]["qualifying_commit"], "raw_sha256": "6" * 64},
                            )
                        ),
                    )
                },
            ),
            # The seal writes the verification alone: V already cites the roles scan.
            ("seal written with the roles scan", ["transition"], {"tail": tail(15, lambda items: items.append(sealed(fixture.tail(16)[-1], VERIFIED)))}),
            ("seal written with the distinct check and the roles scan", ["transition"], {"tail": tail(14, lambda items: items.append(sealed(fixture.tail(16)[-1], VERIFIED)))}),
        ]
        self.assertEqual(PROJECTION_RULE_CASES, len(cases))
        with tempfile.TemporaryDirectory() as tmp:
            for index, (label, failures, arguments) in enumerate(cases):
                root = Path(tmp) / str(index)
                fixture.write(root, arguments["tail"], arguments.get("manifest"), arguments.get("history"))
                with self.subTest(label=label):
                    self.assertEqual(failures, projection_oracle(root))
                    self.assertEqual(failures, _projection_helper(module, root))
                    code, payload = _projection_cli(root)
                    self.assertEqual((1, "FAIL", failures), (code, payload["status"], sorted(set(payload["failures"]))))

    def test_the_transition_rule_is_the_reference_on_every_pair_of_manifests(self) -> None:
        """SELF-CHECK-ORACOLO (2026-11-14): every ordered pair of a generated set against the reference."""
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_pairs", PROJECTION)
        stages = [fixture.photograph[1], *fixture.tail(17)]
        pool: list[dict[str, Any]] = []
        for stage in stages:
            pool.append(stage)
            for lost in (("verification",), ("route_proofs",), ("route_proofs", "verification"), ("review",)):
                if all(key in stage for key in lost):
                    pool.append({key: value for key, value in stage.items() if key not in lost})
            if "verification" not in stage:
                pool.append(dict(stage, route_proofs=None, verification=None))
            elif stage["verification"] is None:
                pool.append(sealed(stage, VERIFIED))
            pool.append(dict(stage, cycle_id="assigned-cycle-2"))
            pool.append(dict(stage, cell_scan=None))
        self.assertEqual(TRANSITION_POOL, len(pool))
        legal = 0
        for previous in pool:
            for current in pool:
                wanted = legal_transition(previous, current)
                self.assertEqual(wanted, module.legal_transition(previous, current), (previous, current))
                legal += wanted
        self.assertEqual(TRANSITION_LEGAL, legal)
        # The chain of the fixture is legal step by step, and no stage follows itself.
        for one, two in zip(stages, stages[1:], strict=False):
            self.assertTrue(module.legal_transition(one, two))
            self.assertFalse(module.legal_transition(one, one))
        # A seal is legal only from the manifest that has every other step.
        last = fixture.tail(16)[-1]
        self.assertTrue(module.legal_transition(last, sealed(last, VERIFIED)))
        for length in range(9, 16):
            early = fixture.tail(length)[-1]
            self.assertFalse(module.legal_transition(early, sealed(early, VERIFIED)), length)
            self.assertFalse(module.legal_transition(early, sealed(last, VERIFIED)), length)

    def test_unreadable_projection_inputs_are_typed_failures(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_unreadable", PROJECTION)
        text = canonical(fixture.tail(4)[-1]).decode()
        variants: list[tuple[str, bytes | None, list[str]]] = [
            (MANIFEST_REL, None, ["manifest unreadable"]),
            (MANIFEST_REL, b"\xff\xfe", ["manifest unreadable"]),
            (MANIFEST_REL, b"{", ["manifest unreadable"]),
            (MANIFEST_REL, text.replace("null", "NaN", 1).encode(), ["manifest unreadable"]),
            (MANIFEST_REL, text.replace('"cycle_id":', '"cycle_id": "x", "cycle_id":', 1).encode(), ["manifest unreadable"]),
            (MANIFEST_REL, text.replace("assigned-cycle-1", "\\ud800").encode(), ["manifest unreadable"]),
            (MANIFEST_REL, _NESTED, ["manifest unreadable"]),
            (MANIFEST_REL, text.replace("null", _nested(600), 1).encode(), ["manifest unreadable"]),
            (MANIFEST_REL, text.replace("null", _nested(DEPTH_LIMIT), 1).encode(), ["manifest unreadable"]),
            (HISTORICAL_REL, ('{"current": {}, "history": ' + _nested(DEPTH_LIMIT) + "}").encode(), ["archive unreadable"]),
            (MANIFEST_REL, b"[]", ["root type"]),
            (HISTORICAL_REL, None, ["archive unreadable"]),
            (HISTORICAL_REL, b"\xff", ["archive unreadable"]),
            (HISTORICAL_REL, b'{"current": Infinity, "history": []}', ["archive unreadable"]),
            (HISTORICAL_REL, b'"archive"', ["root type"]),
            (HISTORICAL_REL, canonical({"current": fixture.tail(4)[-1]}), ["archive keys", "history missing"]),
            (HISTORICAL_REL, canonical({"current": [], "history": [*fixture.photograph, "x"], "note": 1}), ["archive keys", "current differs from the manifest", "history item"]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, (relative, raw, failures) in enumerate(variants):
                root = Path(tmp) / str(index)
                fixture.write(root, fixture.tail(4))
                if raw is None:
                    (root / relative).unlink()
                else:
                    (root / relative).write_bytes(raw)
                with self.subTest(relative=relative, index=index):
                    self.assertEqual(failures, projection_oracle(root))
                    self.assertEqual(failures, _projection_helper(module, root))
                    self.assertEqual(failures, _projection_command(root))

    def test_removing_the_photograph_or_the_transition_rule_changes_the_result(self) -> None:
        fixture = ProjectionFixture()
        altered = json.loads(json.dumps(fixture.photograph))
        altered[0]["status"] = "ALTERED"
        returned = fixture.tail(5)
        returned[-1]["cell_scan"] = None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture.write(root, fixture.tail(4), history=[*altered, *fixture.tail(4)[:-1]])
            self.assertEqual(["photograph"], projection_oracle(root))
            self.assertEqual([], projection_oracle(root, photograph=False))
            fixture.write(root, returned)
            self.assertEqual(["transition"], projection_oracle(root))
            self.assertEqual([], projection_oracle(root, transitions=False))

    def test_parent_commit_fixes_the_history_prefix(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_parent", PROJECTION)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            fixture.write(root, fixture.tail(1))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "migrated")
            migrated = _git(root, "rev-parse", "HEAD").stdout.strip()
            fixture.write(root, fixture.tail(3))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "rebind and scans")
            scans = _git(root, "rev-parse", "HEAD").stdout.strip()

            def expect(label: str, parent: str, failures: list[str]) -> None:
                with self.subTest(label=label):
                    self.assertEqual(failures, projection_oracle(root, parent))
                    self.assertEqual(failures, _projection_helper(module, root, parent))
                    code, payload = _projection_cli(root, parent)
                    self.assertEqual(failures, sorted(set(payload["failures"])))
                    self.assertEqual(0 if not failures else 1, code)

            expect("replay of the committed citation", "HEAD", [])
            expect("rebind citation against its parent", migrated, [])
            fixture.write(root, fixture.tail(4))
            expect("gate citation in the working tree", "HEAD", [])
            expect("two citations against the grandparent", migrated, [])
            skipped = fixture.tail(4)
            fixture.write(root, skipped, history=[*fixture.photograph, *skipped[:2]])
            expect("superseded manifest not appended", "HEAD", ["superseded manifest not appended"])
            rewritten = fixture.tail(4)
            rewritten[0]["cell_scan"]["stdout_sha256"] = "8" * 64
            fixture.write(root, rewritten)
            expect("history element rewritten", "HEAD", ["history prefix differs from the parent"])
            shorter = fixture.tail(3)
            fixture.write(root, shorter, history=[*fixture.photograph, shorter[0]])
            expect("history element removed", "HEAD", ["history prefix differs from the parent", "transition"])
            same = fixture.tail(3)
            fixture.write(root, same, history=[*fixture.photograph, *same[:2], fixture.chain[0]])
            expect("history grows without a new manifest", "HEAD", ["history changed without a new manifest", "transition"])
            fixture.write(root, fixture.tail(4))
            expect("unknown parent", "9" * 40, ["parent unreadable"])
            expect("parent without the archive", _empty_commit(root), ["parent unreadable"])
            # The parent is a commit. The empty text would name the index, where the staged archive is.
            expect("abbreviated parent", scans[:12], [])
            expect("parent by another name of the commit", "HEAD~0", [])
            expect("empty parent", "", ["parent unreadable"])
            expect("blank parent", " ", ["parent unreadable"])
            expect("parent that is a tree", "HEAD^{tree}", ["parent unreadable"])
            expect("parent that is a file of a commit", f"HEAD:{MANIFEST_REL}", ["parent unreadable"])
            expect("parent in non-ASCII letters", "\uff28\uff25\uff21\uff24", ["parent unreadable"])
            expect("parent in upper case digits, which Git reads as the commit", scans.upper(), [])
            self.assertEqual(scans, _git(root, "rev-parse", "HEAD").stdout.strip())
            # The prefix is compared with the types kept apart: true is not 1.
            fixture.write(root, fixture.tail(8))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "campaign")
            expect("campaign citation replayed", "HEAD", [])
            typed = fixture.tail(8)
            self.assertEqual(1, typed[6]["full_campaign"]["attachments"][1]["lane"])
            typed[6]["full_campaign"]["attachments"][1]["lane"] = True
            fixture.write(root, typed)
            expect(
                "history element with a boolean for a number",
                "HEAD",
                ["history prefix differs from the parent", "manifest shape", "transition"],
            )

    def test_the_seal_cites_the_receipt_of_its_verdict(self) -> None:
        """Option F1, paragraph ``verification``: the receipt is read, not only named."""
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_seal", PROJECTION)
        helper = _load("rem0066_current_cycle_seal", HELPER)
        complete = fixture.tail(16)
        self.assertTrue(all(complete[-1][name] is not None for name in STEP_KEYS if name != "verification"))
        self.assertIsNone(complete[-1].get("verification"))
        good = verification_receipt(VERIFIED)
        receipts: list[tuple[str, dict[str, Any], str | None]] = [
            ("the receipt of the verdict", {}, None),
            ("findings of every severity", {"findings": {"critical": 0, "high": 0, "low": 4, "medium": 2}}, None),
            ("kind of a review receipt", {"kind": "review_receipt"}, "ARTEFACT_KIND_MISMATCH"),
            ("kind in another case", {"kind": "Verification_Receipt"}, "ARTEFACT_KIND_MISMATCH"),
            ("no kind", {"kind": _DROP}, "ARTEFACT_KIND_MISMATCH"),
            ("one more key", {"note": "x"}, "ARTEFACT_KIND_MISMATCH"),
            ("no result", {"result": _DROP}, "ARTEFACT_KIND_MISMATCH"),
            ("result that is a boolean", {"result": True}, "ARTEFACT_KIND_MISMATCH"),
            ("head that is a number", {"head_sha": 4}, "ARTEFACT_KIND_MISMATCH"),
            ("verdict id blank", {"verdict_id": " "}, "ARTEFACT_KIND_MISMATCH"),
            ("verdict id that is a number", {"verdict_id": 7}, "ARTEFACT_KIND_MISMATCH"),
            ("verdict digest too short", {"verdict_sha256": "9" * 63}, "ARTEFACT_KIND_MISMATCH"),
            ("verdict digest in upper case", {"verdict_sha256": "A" * 64}, "ARTEFACT_KIND_MISMATCH"),
            ("verdict digest that is null", {"verdict_sha256": None}, "ARTEFACT_KIND_MISMATCH"),
            ("verifier without a provider", {"verifier": {"agent": "Codex", "model": "default"}}, "ARTEFACT_KIND_MISMATCH"),
            ("verifier with a blank model", {"verifier": {"agent": "Codex", "model": " ", "provider": "OpenAI"}}, "ARTEFACT_KIND_MISMATCH"),
            ("verifier that is a text", {"verifier": "Codex"}, "ARTEFACT_KIND_MISMATCH"),
            ("verifier with one more key", {"verifier": dict(good["verifier"], effort="xhigh")}, "ARTEFACT_KIND_MISMATCH"),
            ("findings by another scale", {"findings": {"advisory": 0, "blocking": 0}}, "ARTEFACT_KIND_MISMATCH"),
            ("findings without a severity", {"findings": {"critical": 0, "high": 0, "medium": 0}}, "ARTEFACT_KIND_MISMATCH"),
            ("findings with a negative count", {"findings": dict(good["findings"], low=-1)}, "ARTEFACT_KIND_MISMATCH"),
            ("findings with a boolean count", {"findings": dict(good["findings"], high=False)}, "ARTEFACT_KIND_MISMATCH"),
            ("findings with a real count", {"findings": dict(good["findings"], medium=1.0)}, "ARTEFACT_KIND_MISMATCH"),
            ("findings that are a list", {"findings": []}, "ARTEFACT_KIND_MISMATCH"),
            ("head of another commit", {"head_sha": OLD}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("head of the qualifying commit", {"head_sha": SECOND_Q}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("head in upper case", {"head_sha": VERIFIED[:39] + "A"}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("head with a digit that is not ASCII", {"head_sha": VERIFIED[:39] + "\uff14"}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("verdict digest with a digit that is not ASCII", {"verdict_sha256": "9" * 63 + "\uff19"}, "ARTEFACT_KIND_MISMATCH"),
            ("empty verdict digest", {"verdict_sha256": ""}, "ARTEFACT_KIND_MISMATCH"),
            ("empty head", {"head_sha": ""}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("verdict id of another head", {"verdict_id": f"OCOR-DEV-REM-0066-{OLD[:12]}-0"}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("verdict id with eleven characters of the head", {"verdict_id": f"OCOR-DEV-REM-0066-{VERIFIED[:11]}-0"}, "ARTEFACT_SUBJECT_MISMATCH"),
            ("digest of another verdict", {"verdict_sha256": "8" * 64}, "OUTCOME_MISMATCH"),
            ("result NO_GO", {"result": "NO_GO"}, "ARTEFACT_RESULT_NOT_PASS"),
            ("result of a verifier that did not conclude", {"result": "VERIFIER_ERROR"}, "ARTEFACT_RESULT_NOT_PASS"),
            ("result in lower case", {"result": "go_for_evidence_seal"}, "ARTEFACT_RESULT_NOT_PASS"),
            ("empty result", {"result": ""}, "ARTEFACT_RESULT_NOT_PASS"),
            # The provider of the verifier against the review receipt of the same manifest.
            ("verifier of the provider of the reviewer", {"verifier": dict(good["verifier"], provider="OpenAI")}, None),
            ("verifier of a provider the receipt does not name", {"verifier": dict(good["verifier"], provider="Mistral")}, None),
            ("verifier of the provider of an implementer", {"verifier": dict(good["verifier"], provider="Anthropic")}, "ARTEFACT_RESULT_NOT_PASS"),
            ("verifier of the provider of the other implementer", {"verifier": dict(good["verifier"], provider="xAI")}, "ARTEFACT_RESULT_NOT_PASS"),
            ("verifier of an implementer provider in another case", {"verifier": dict(good["verifier"], provider="ANTHROPIC")}, "ARTEFACT_RESULT_NOT_PASS"),
            ("verifier of an implementer provider with outer spaces", {"verifier": dict(good["verifier"], provider=" xai\t")}, "ARTEFACT_RESULT_NOT_PASS"),
            ("verifier of an implementer provider with a no-break space", {"verifier": dict(good["verifier"], provider="\u00a0Anthropic")}, "ARTEFACT_RESULT_NOT_PASS"),
        ]
        bodies: list[tuple[str, bytes, str]] = [
            ("receipt that is not JSON", b"{", "ARTEFACT_KIND_MISMATCH"),
            ("receipt that is a list", b"[]", "ARTEFACT_KIND_MISMATCH"),
            ("receipt with NaN", canonical(good).replace(b'"low": 0', b'"low": NaN'), "ARTEFACT_KIND_MISMATCH"),
            ("receipt with a repeated key", canonical(good).replace(b'"kind"', b'"kind": "verification_receipt", "kind"', 1), "ARTEFACT_KIND_MISMATCH"),
            ("receipt that is not UTF-8", b"\xff", "ARTEFACT_KIND_MISMATCH"),
            ("receipt with a lone surrogate in a value", canonical(good).replace(b'"default"', b'"\\ud800"'), "ARTEFACT_KIND_MISMATCH"),
            ("receipt with a lone surrogate in a nested key", canonical(good).replace(b'"low"', b'"\\udfff"'), "ARTEFACT_KIND_MISMATCH"),
            ("receipt nested too deep", canonical(good).replace(b'"default"', b"[" * 40 + b"]" * 40), "ARTEFACT_KIND_MISMATCH"),
            ("receipt with a negative infinity", canonical(good).replace(b'"low": 0', b'"low": -Infinity'), "ARTEFACT_KIND_MISMATCH"),
            ("empty receipt", b"", "ARTEFACT_KIND_MISMATCH"),
        ]
        cases: list[tuple[str, dict[str, Any], str | None]] = []
        for label, changes, code in receipts:
            cases.append((label, sealed(complete[-1], VERIFIED, **changes), code))
        for label, body, code in bodies:
            cases.append((label, sealed(complete[-1], VERIFIED, raw=body), code))
        seen: dict[str | None, int] = {}
        for _, _, code in cases:
            seen[code] = seen.get(code, 0) + 1
        self.assertEqual(
            {None: 4, "ARTEFACT_KIND_MISMATCH": 34, "ARTEFACT_SUBJECT_MISMATCH": 7, "OUTCOME_MISMATCH": 1, "ARTEFACT_RESULT_NOT_PASS": 9},
            seen,
        )
        # What the reader of the seal is asked, case by case. It is compared last, in one place.
        asked: list[tuple[str, Path, Any, Any, str | None]] = []
        with tempfile.TemporaryDirectory() as tmp:
            for index, (label, manifest, code) in enumerate(cases):
                root = Path(tmp) / str(index)
                fixture.write(root, [*complete, manifest])
                step = manifest["verification"]
                asked.append((label, root, step, manifest["review"], code))
                with self.subTest(receipt=label):
                    self.assertEqual(code, seal_receipt_code(root, step, manifest["review"]))
                    failures = [] if code is None else ["verification receipt"]
                    self.assertEqual(failures, projection_oracle(root))
                    self.assertEqual(failures, _projection_helper(module, root))
                    code_of_the_command, payload = _projection_cli(root)
                    self.assertEqual((0 if code is None else 1, failures), (code_of_the_command, payload["failures"]))
            # The file of the receipt: absent, of other bytes, a link, a directory, above the ceiling.
            manifest = sealed(complete[-1], VERIFIED)
            step = manifest["verification"]
            target = Path(ARTEFACT_DIR) / f"{step['receipt_sha256']}.json"

            def absent(root: Path) -> None:
                (root / target).unlink()

            def other_bytes(root: Path) -> None:
                (root / target).write_bytes(canonical(verification_receipt(VERIFIED, result="NO_GO")))

            def link(root: Path) -> None:
                copy = root / "copy.json"
                copy.write_bytes((root / target).read_bytes())
                (root / target).unlink()
                (root / target).symlink_to(copy)

            def directory(root: Path) -> None:
                (root / target).unlink()
                (root / target).mkdir()

            def too_large(root: Path) -> None:
                (root / target).write_bytes(b" " * (CEILING + 1))

            files = (
                ("absent", absent, "ARTEFACT_ABSENT"),
                ("other bytes", other_bytes, "ARTEFACT_DIGEST_MISMATCH"),
                ("a link", link, "ARTEFACT_ABSENT"),
                ("a directory", directory, "ARTEFACT_ABSENT"),
                ("above the ceiling", too_large, "ARTEFACT_ABSENT"),
            )
            for label, change, code in files:
                root = Path(tmp) / f"file-{label}"
                fixture.write(root, [*complete, manifest])
                change(root)
                asked.append((f"file {label}", root, step, manifest["review"], code))
                with self.subTest(file=label):
                    self.assertEqual(code, seal_receipt_code(root, step, manifest["review"]))
                    self.assertEqual(["verification receipt"], projection_oracle(root))
                    self.assertEqual(["verification receipt"], _projection_helper(module, root))
                    self.assertEqual(["verification receipt"], _projection_command(root))
            # The review receipt the same manifest cites: the seal reads the barred providers from it.
            review = manifest["review"]
            reviewed = Path(ARTEFACT_DIR) / f"{review['receipt_sha256']}.json"
            receipt = json.loads(REVIEW_RECEIPTS[reviewed.name])

            def rewritten(**changes: Any) -> Callable[[Path], None]:
                def change(root: Path) -> None:
                    (root / reviewed).write_bytes(canonical({**receipt, **changes}))

                return change

            def removed(root: Path) -> None:
                (root / reviewed).unlink()

            def emptied(root: Path) -> None:
                (root / reviewed).write_bytes(b"")

            def moved(root: Path) -> None:
                copy = root / "review-copy.json"
                copy.write_bytes((root / reviewed).read_bytes())
                (root / reviewed).unlink()
                (root / reviewed).symlink_to(copy)

            review_files = (
                ("review receipt absent", removed, "ARTEFACT_ABSENT"),
                ("review receipt that is a link", moved, "ARTEFACT_ABSENT"),
                ("review receipt of other bytes", rewritten(roles_decision="another decision"), "ARTEFACT_DIGEST_MISMATCH"),
                ("empty review receipt", emptied, "ARTEFACT_DIGEST_MISMATCH"),
            )
            for label, change, code in review_files:
                root = Path(tmp) / f"review-{label}"
                fixture.write(root, [*complete, manifest])
                change(root)
                asked.append((label, root, step, review, code))
                with self.subTest(review_file=label):
                    self.assertEqual(code, seal_receipt_code(root, step, review))
                    self.assertEqual(["verification receipt"], projection_oracle(root))
                    self.assertEqual(["verification receipt"], _projection_helper(module, root))
                    code_of_the_command, payload = _projection_cli(root)
                    self.assertEqual((1, ["verification receipt"]), (code_of_the_command, payload["failures"]))
            # A review receipt with other providers: its true digest is cited, so the receipt is read.
            recited: tuple[tuple[str, dict[str, Any], str, str | None], ...] = (
                ("the verifier among the excluded providers", {"verifier_excluded_providers": ["xAI", "Anthropic", "OpenAI"]}, "OpenAI", "ARTEFACT_RESULT_NOT_PASS"),
                ("an excluded provider that is no implementer", {"verifier_excluded_providers": ["xAI", "Anthropic", "Mistral"]}, "mistral ", "ARTEFACT_RESULT_NOT_PASS"),
                ("an excluded provider that is no implementer, another verifier", {"verifier_excluded_providers": ["xAI", "Anthropic", "Mistral"]}, "OpenAI", None),
                ("an implementer the excluded providers do not name", {"verifier_excluded_providers": ["xAI"]}, "Anthropic", "ARTEFACT_RESULT_NOT_PASS"),
                ("an implementer the excluded providers do not name, another verifier", {"verifier_excluded_providers": ["xAI"]}, "OpenAI", None),
                ("a third implementer", {"implementers": [*receipt["implementers"], {"agent": "Codex", "model": "gpt", "provider": "OpenAI"}], "verifier_excluded_providers": ["xAI", "Anthropic", "OpenAI"], "reviewer": dict(receipt["reviewer"], provider="Google")}, "openai", "ARTEFACT_RESULT_NOT_PASS"),
                ("a receipt of another kind", {"kind": "verification_receipt"}, "OpenAI", "ARTEFACT_KIND_MISMATCH"),
                ("a receipt without the excluded providers", {"verifier_excluded_providers": _DROP}, "OpenAI", "ARTEFACT_KIND_MISMATCH"),
                ("a receipt whose excluded providers are a text", {"verifier_excluded_providers": "xAI"}, "OpenAI", "ARTEFACT_KIND_MISMATCH"),
                ("a receipt with an implementer without a provider", {"implementers": [{"agent": "Grok Build", "model": "grok-4.7"}]}, "OpenAI", "ARTEFACT_KIND_MISMATCH"),
            )
            for label, changes, provider, code in recited:
                root = Path(tmp) / f"recited-{label}"
                body = canonical({key: value for key, value in {**receipt, **changes}.items() if value is not _DROP})
                other = dict(review, receipt_sha256=sha256(body))
                document = sealed(dict(complete[-1], review=other), VERIFIED, verifier=dict(good["verifier"], provider=provider))
                fixture.write(root, [*complete[:-1], dict(complete[-1], review=other), document])
                (root / ARTEFACT_DIR / f"{sha256(body)}.json").write_bytes(body)
                asked.append((f"review receipt with {label}", root, document["verification"], other, code))
                with self.subTest(review_receipt=label):
                    self.assertEqual(code, seal_receipt_code(root, document["verification"], other))
                    # The review step changed after it was cited, so the chain is not a transition either.
                    failures = ["transition"] if code is None else ["transition", "verification receipt"]
                    self.assertEqual(failures, projection_oracle(root))
                    self.assertEqual(failures, _projection_helper(module, root))
                    self.assertEqual(failures, _projection_command(root))
            # The review step itself: of another form it names no receipt.
            for index, (label, other_step) in enumerate(
                (
                    ("null", None),
                    ("a text", "reviewed"),
                    ("without the receipt digest", {key: value for key, value in review.items() if key != "receipt_sha256"}),
                    ("with one more key", dict(review, note="x")),
                    ("with a digest that names no file", dict(review, receipt_sha256="/home/example/receipt.json")),
                    ("with a digest in upper case", dict(review, receipt_sha256=review["receipt_sha256"].upper())),
                )
            ):
                root = Path(tmp) / f"review-step-{index}"
                fixture.write(root, [*complete, dict(manifest, review=other_step)])
                asked.append((f"review step {label}", root, step, other_step, "ARTEFACT_ABSENT"))
                with self.subTest(review_step=label):
                    self.assertEqual("ARTEFACT_ABSENT", seal_receipt_code(root, step, other_step))
                    failures = projection_oracle(root)
                    self.assertIn("verification receipt", failures)
                    self.assertEqual(failures, _projection_helper(module, root))
                    self.assertEqual(failures, _projection_command(root))
            # The step itself: a digest that names no file, another verdict digest, a step of another form.
            steps = (
                ("receipt digest that names no file", dict(step, receipt_sha256="/home/example/receipt.json"), ["manifest shape", "verification receipt"]),
                ("verdict digest other than the receipt", dict(step, verdict_sha256="8" * 64), ["verification receipt"]),
                ("verified head other than the receipt", dict(step, verified_head=OLD), ["verification receipt"]),
                ("verified head that is not a commit", dict(step, verified_head="HEAD"), ["manifest shape", "verification receipt"]),
                ("step with one more key", dict(step, note="x"), ["manifest shape", "verification receipt"]),
                ("step that is a text", "sealed", ["manifest shape"]),
            )
            for label, changed, failures in steps:
                root = Path(tmp) / f"step-{label}"
                fixture.write(root, [*complete, dict(manifest, verification=changed)])
                with self.subTest(step=label):
                    self.assertEqual(failures, projection_oracle(root))
                    self.assertEqual(failures, _projection_helper(module, root))
                    self.assertEqual(failures, _projection_command(root))
            # The seal comes last: no verification on a manifest that lacks another step.
            for length, missing, reviewed_already in (
                (15, "roles_scan", True),
                (14, "distinct_check", True),
                (10, "pre_campaign_gate", False),
                (9, "cell_scan", False),
            ):
                early = fixture.tail(length)
                root = Path(tmp) / f"early-{length}"
                fixture.write(root, [*early, sealed(early[-1], VERIFIED)])
                with self.subTest(seal_without=missing):
                    self.assertIsNone(early[-1][missing])
                    self.assertEqual(reviewed_already, early[-1]["review"] is not None)
                    # The form refuses the manifest, and the seal is not a transition from an incomplete one.
                    # A manifest that has no review yet names no receipt to read the barred providers from.
                    unread = [] if reviewed_already else ["verification receipt"]
                    self.assertEqual(["manifest shape", "transition", *unread], projection_oracle(root))
                    self.assertEqual(["manifest shape", "transition", *unread], _projection_helper(module, root))
                    self.assertEqual(["manifest shape", "transition", *unread], _projection_command(root))
                    self.assertEqual(["manifest shape", *unread], projection_oracle(root, transitions=False))
            # Without the rule the receipt of another verdict passes.
            root = Path(tmp) / "probe"
            fixture.write(root, [*complete, sealed(complete[-1], VERIFIED, result="NO_GO")])
            self.assertEqual(["verification receipt"], projection_oracle(root))
            self.assertEqual([], projection_oracle(root, seal=False))
            # The reader the projection check calls gives the code of the oracle on every case above.
            # It receives the review step of the same manifest.
            self.assertEqual(80, len(asked))
            answers = [(label, helper.verification_refusal(where, cited, reviewed)) for label, where, cited, reviewed, _ in asked]
            self.assertEqual([(label, code) for label, _, _, _, code in asked], answers)

    def test_the_seal_names_its_parent(self) -> None:
        """Order V then S: the verified head of a new verification is the parent commit."""
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_seal_parent", PROJECTION)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            fixture.write(root, fixture.tail(15))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "distinct check")
            earlier = _git(root, "rev-parse", "HEAD").stdout.strip()
            complete = fixture.tail(16)
            fixture.write(root, complete)
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "roles scan: the verified citation")
            verified = _git(root, "rev-parse", "HEAD").stdout.strip()

            def expect(label: str, parent: str, failures: list[str]) -> None:
                with self.subTest(label=label):
                    self.assertEqual(failures, projection_oracle(root, parent))
                    self.assertEqual(failures, _projection_helper(module, root, parent))
                    code, payload = _projection_cli(root, parent)
                    self.assertEqual(failures, sorted(set(payload["failures"])))
                    self.assertEqual(0 if not failures else 1, code)

            fixture.write(root, [*complete, sealed(complete[-1], verified)])
            expect("seal on the verified citation", "HEAD", [])
            # A seal on a parent that does not cite the roles scan: the parent is not V.
            before_roles = fixture.tail(15)
            fixture.write(root, [*before_roles, sealed(complete[-1], earlier)])
            self.assertIsNone(before_roles[-1]["roles_scan"])
            expect("seal that also writes the roles scan, checked against that parent", earlier, ["transition"])
            expect("seal that also writes the roles scan, checked against the later commit", "HEAD", ["superseded manifest not appended", "transition", "verified head is not the parent"])
            fixture.write(root, [*complete, sealed(complete[-1], verified)])
            expect("seal on the verified citation by its id", verified, [])
            expect("seal checked against the grandparent", earlier, ["verified head is not the parent"])
            fixture.write(root, [*complete, sealed(complete[-1], earlier)])
            expect("seal that names the grandparent", "HEAD", ["verified head is not the parent"])
            fixture.write(root, [*complete, sealed(complete[-1], VERIFIED)])
            expect("seal that names a commit of another history", "HEAD", ["verified head is not the parent"])
            fixture.write(root, [*complete, sealed(complete[-1], verified, result="NO_GO")])
            expect("seal on the parent with the receipt of a NO_GO", "HEAD", ["verification receipt"])
            # Without the rule a seal that names another commit passes.
            fixture.write(root, [*complete, sealed(complete[-1], earlier)])
            self.assertEqual([], projection_oracle(root, "HEAD", seal=False))
            # After S the verification is in the parent too: nothing is new, nothing is asked again.
            fixture.write(root, [*complete, sealed(complete[-1], verified)])
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "seal")
            expect("replay of the seal", "HEAD", [])
            expect("seal against its parent after the commit", verified, [])

    def test_seal_advances_only_the_manifest_present_in_the_verified_commit(self) -> None:
        fixture = ProjectionFixture()
        module = _load("rem0066_projection_committed_seal", PROJECTION)
        complete = fixture.tail(16)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            # V ranges from the rebind up to the final roles scan of the same Q.
            for length in range(9, 17):
                fixture.write(root, complete[:length])
                _git(root, "add", "-A")
                _git(root, "commit", "-q", "-m", f"stage {length}")
                parent = _git(root, "rev-parse", "HEAD").stdout.strip()
                fixture.write(root, [*complete, sealed(complete[-1], parent)])
                expected = [] if length == len(complete) else ["transition"]
                with self.subTest(length=length):
                    self.assertEqual(expected, projection_oracle(root, parent))
                    self.assertEqual(expected, _projection_helper(module, root, parent))
                    self.assertEqual(expected, _projection_command(root, parent))

            complete_parent = _git(root, "rev-parse", "HEAD").stdout.strip()
            # A complete archive in V is insufficient when V's manifest disagrees or is unreadable.
            for parent_body, failure in (
                (canonical(complete[-2]), "transition"),
                (b"{", "parent unreadable"),
                (None, "parent unreadable"),
            ):
                fixture.write(root, complete)
                manifest = root / MANIFEST_REL
                if parent_body is None:
                    manifest.unlink()
                else:
                    manifest.write_bytes(parent_body)
                _git(root, "add", "-A")
                _git(root, "commit", "-q", "-m", failure)
                parent = _git(root, "rev-parse", "HEAD").stdout.strip()
                fixture.write(root, [*complete, sealed(complete[-1], parent)])
                with self.subTest(parent_body=parent_body):
                    self.assertEqual([failure], projection_oracle(root, parent))
                    self.assertEqual([failure], _projection_helper(module, root, parent))
                    self.assertEqual([failure], _projection_command(root, parent))

            # Replaying an existing seal also requires a consistent parent projection.
            candidate = [*complete, sealed(complete[-1], complete_parent)]
            fixture.write(root, candidate, manifest=complete[-1])
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "inconsistent sealed archive")
            fixture.write(root, candidate)
            self.assertEqual(["transition"], projection_oracle(root, "HEAD"))
            self.assertEqual(["transition"], _projection_helper(module, root, "HEAD"))
            self.assertEqual(["transition"], _projection_command(root, "HEAD"))

    def test_parent_that_reads_as_an_option_is_never_an_option_of_git(self) -> None:
        """The parent is a revision. A text that begins with a dash stays a revision that does not exist."""
        fixture = ProjectionFixture()
        module = _load("rem0066_cycle_projection_option", PROJECTION)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repository"
            root.mkdir()
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "ocor-test@example.com")
            _git(root, "config", "user.name", "ocor test")
            fixture.write(root, fixture.tail(1))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "migrated")
            for index, option in enumerate(("--output=", "--no-patch", "-p", "--", "-", "--end-of-options")):
                # Git would write its output here if the text were read as the option it spells.
                leak = Path(tmp) / f"leak-{index}"
                written = Path(f"{leak}:{HISTORICAL_REL}")
                written.parent.mkdir(parents=True)
                parent = f"{option}{leak}" if option.endswith("=") else option
                with self.subTest(parent=option):
                    self.assertEqual(["parent unreadable"], _projection_helper(module, root, parent))
                    code, payload = _projection_cli(root, f"--parent={parent}", joined=True)
                    self.assertEqual((1, ["parent unreadable"]), (code, payload["failures"]))
                    self.assertEqual([], sorted(path.name for path in written.parent.iterdir()))
            self.assertEqual("", _git(root, "status", "--porcelain").stdout)


def _empty_commit(root: Path) -> str:
    tree = _git(root, "hash-object", "-t", "tree", "-w", "/dev/null").stdout.strip()
    return _git(root, "commit-tree", tree, "-m", "empty").stdout.strip()


class ArchivedRouteProofTests(unittest.TestCase):
    """The jobs of the two archived proofs show the route each was observed on."""

    def test_archived_jobs_show_their_route_and_not_the_other(self) -> None:
        helper = _load("rem0066_current_cycle_archived_proofs", HELPER)
        archive = json.loads((ROOT / HISTORICAL_REL).read_text(encoding="utf-8"))
        proofs = archive["history"][0]["ci_state_fast_proofs"]
        commit = "a" * 40
        recorded: dict[str, dict[str, list[dict[str, Any]]]] = {}
        seen = 0
        for key, route, other in (("state_only", "state_only", "full"), ("code_file", "full", "state_only")):
            self.assertEqual(route, proofs[key]["observed_route"])
            recorded[route] = {
                workflow["name"]: [{"conclusion": job["conclusion"], "name": job["name"]} for job in workflow["jobs"]]
                for workflow in proofs[key]["workflows"]
                if workflow["name"] in ROUTE_WORKFLOWS
            }
            self.assertEqual(sorted(ROUTE_WORKFLOWS), sorted(recorded[route]))
            for workflow, jobs in recorded[route].items():
                with self.subTest(pull=key, workflow=workflow):
                    seen += 1
                    # The fixture of this module lists the jobs the archive recorded.
                    listed = sorted((job["name"], job["conclusion"]) for job in jobs)
                    self.assertEqual(listed, sorted((job["name"], job["conclusion"]) for job in route_jobs(workflow, route)))
                    self.assertTrue(_jobs_show_the_route(workflow, jobs, route))
                    self.assertFalse(_jobs_show_the_route(workflow, jobs, other))
        self.assertEqual(6, seen)

        def descriptor(first: str, second: str) -> bytes:
            """The fixture with the archived jobs of ``first`` on the state-only pull request and of ``second`` on the other."""
            document = route_proofs(commit)
            for pull, source in zip(document["pull_requests"], (first, second), strict=True):
                for run in pull["runs"]:
                    run["jobs"] = [dict(job) for job in recorded[source][run["workflow"]]]
            return canonical(document)

        helper._routes(descriptor("state_only", "full"), commit)
        for first, second in (("full", "full"), ("state_only", "state_only"), ("full", "state_only")):
            with self.subTest(state_only_pull=first, full_pull=second):
                self.assertEqual("ARTEFACT_RESULT_NOT_PASS", _routes_code(descriptor(first, second), commit, Probe()))
                with self.assertRaises(helper.Refusal) as refused:
                    helper._routes(descriptor(first, second), commit)
                self.assertEqual("ARTEFACT_RESULT_NOT_PASS", refused.exception.code)


class OracleDigestTests(unittest.TestCase):
    def test_cited_digest_is_the_blob_bytes(self) -> None:
        for commit in (Q, SECOND_Q):
            world = complete(commit)
            self.assertEqual(49, len(world.files))
            for name, raw in world.files.items():
                self.assertEqual(name.split(".", 1)[0], sha256(raw))
            for name in ROLE_STEPS:
                cited = world.manifest[name][STEP_DIGEST[name]]
                self.assertEqual(cited, sha256(world.files[f"{cited}.json"]))
        self.assertNotEqual(set(complete(Q).files), set(complete(SECOND_Q).files))
        self.assertEqual(21, len(REQUIRED_ATTACHMENTS))

    def test_strict_json_refuses_what_the_contract_refuses(self) -> None:
        for raw in (b"\xff", b"{", b"NaN", b"[Infinity]", b"[-Infinity]", b"1e999", b'{"a": 1, "a": 1}', b'"\\ud800"', b'{"\\udfff": 1}', _NESTED):
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                strict_json(raw)
        self.assertEqual({"a": [1.5, "\U0001f600"]}, strict_json(b'{"a": [1.5, "\\ud83d\\ude00"]}'))
        for containers in (DEPTH_LIMIT + 1, 600, 5000):
            with self.subTest(containers=containers), self.assertRaises(ValueError):
                strict_json(_nested(containers).encode())
        strict_json(_nested(DEPTH_LIMIT).encode())
        strict_json(('{"a": ' + _nested(DEPTH_LIMIT - 1) + "}").encode())


if __name__ == "__main__":
    unittest.main()
