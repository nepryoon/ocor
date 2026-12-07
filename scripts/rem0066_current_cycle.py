#!/usr/bin/env python3
"""Checks for the OCOR-DEV-REM-0066 current-cycle manifest.

The three scanners call this module. It never opens the historical assurance
record. A path other than the manifest is rejected before any read.

Every cited digest names one file of the artefact directory. The bytes are
read once and checked in this order: presence, digest, kind, subject, result.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any, TypeGuard

MANIFEST_REL = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/current_cycle.json"
ARTEFACT_DIR = "reports/assurance/OCOR-DEV-REM-0066-RCCAD/artefacts"
CEILING = 2097152
JSON_DEPTH_LIMIT = 32
ROLE_STEPS = (
    "cell_scan",
    "path_scan",
    "pre_campaign_gate",
    "review",
    "route_proofs",
    "full_campaign",
    "distinct_check",
)
# Step name: the keys of the step, the key of its head, the key of its digest.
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
}
# Names the campaign launcher gives the files of a lane, and the campaign JUnit.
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
SCAN_DECISIONS = {
    "cell_scan": "SELF-CHECK-CELL-SCAN (2026-11-09)",
    "path_scan": "SELF-CHECK-PATH-INVENTORY (2026-11-09)",
}
CELL_REPORT_KEYS = frozenset(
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
PATH_REPORT_KEYS = frozenset(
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
# The receipt of the verdict the seal cites, and the step that cites it.
VERIFICATION_KEYS = frozenset(
    {"kind", "head_sha", "verdict_id", "verdict_sha256", "verifier", "result", "findings"}
)
VERIFICATION_STEP_KEYS = frozenset({"verified_head", "verdict_sha256", "receipt_sha256"})
SEVERITIES = frozenset({"critical", "high", "medium", "low"})
SEAL_RESULT = "GO_FOR_EVIDENCE_SEAL"
ROUTE_KEYS = frozenset({"kind", "head", "probe_base", "probe_base_files", "pull_requests"})
PULL_KEYS = frozenset({"number", "head", "changed_files", "observed_route", "runs"})
RUN_KEYS = frozenset({"id", "workflow", "conclusion", "duration_seconds", "jobs"})
JOB_KEYS = frozenset({"name", "conclusion"})
# The route proofs. The probe base differs from the qualifying commit in the
# three workflows that select the route and in the workflow guard test. One
# pull request changes a file of the closed state-only list, one a code file.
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
# The required aggregator of each route workflow. Its regression parts are
# named after it. The closure workflow also runs the conditional job.
ROUTE_AGGREGATORS = {
    "OCOR RCCAD methodology gates": "rccad-methodology",
    "OCOR autonomous delivery controls": "delivery-activation",
    "OCOR governance and validation closure": "validation-closure",
}
CONDITIONAL_JOB = "conditional-infrastructure-0049"
CONDITIONAL_WORKFLOW = "OCOR governance and validation closure"
STATE_ONLY_FILES = frozenset(
    {
        "reports/development/EXECUTION_STATE.json",
        "reports/development/ITERATION_LOG.md",
        "reports/development/MODEL_HANDOFF.json",
        "reports/development/TERMINAL_BLOCKED_REPORT.json",
    }
)
JOB_CONCLUSIONS = ("success", "skipped")
_HEX = "0123456789abcdef"
PASS = {"code": None, "status": "PASS"}
NOT_READY = {"code": None, "status": "NOT_READY"}


class Refusal(Exception):
    """One typed refusal. The code is the scanner code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def fail(code: str) -> dict[str, Any]:
    return {"code": code, "status": "FAIL"}


def exit_code(result: dict[str, Any]) -> int:
    if result["status"] == "PASS":
        return 0
    if result["status"] == "NOT_READY":
        return 2
    return 1


def evaluate(
    kind: str,
    manifest_rel: str,
    root: Path,
    outcome: str | None = None,
) -> dict[str, Any]:
    """Return the scanner result for one manifest path. Do not read other paths."""
    try:
        document, commit = _manifest(manifest_rel, root)
    except Refusal as refusal:
        return _result(kind, fail(refusal.code), None, [], [])
    if kind in ("cell", "path"):
        name = f"{kind}_scan"
        step = document.get(name)
        if step is None:
            return dict(NOT_READY)
        try:
            _step(name, step, commit, root, None)
        except Refusal as refusal:
            return fail(refusal.code)
        return dict(PASS)
    if kind != "roles":
        return fail("HISTORICAL_CYCLE_REJECTED")
    # Every present step is checked before a missing step is reported.
    missing = [name for name in ROLE_STEPS if document.get(name) is None]
    checked: list[str] = []
    for name in ROLE_STEPS:
        step = document.get(name)
        if step is None:
            continue
        try:
            _step(name, step, commit, root, outcome)
        except Refusal as refusal:
            return _result(kind, fail(refusal.code), commit, missing, checked)
        checked.append(name)
    return _result(kind, NOT_READY if missing else PASS, commit, missing, checked)


def _result(
    kind: str,
    base: dict[str, Any],
    commit: str | None,
    missing: list[str],
    checked: list[str],
) -> dict[str, Any]:
    """The roles result also names its kind, its subject and the steps it saw."""
    result = dict(base)
    if kind == "roles":
        result.update(
            checked=list(checked), kind="roles_scan", missing=list(missing), scanned_head=commit
        )
    return result


def _manifest(manifest_rel: str, root: Path) -> tuple[dict[str, Any], str]:
    if manifest_rel != MANIFEST_REL:
        raise Refusal("HISTORICAL_CYCLE_REJECTED")
    raw = regular_bytes(root, manifest_rel)
    document = strict_object(raw) if raw is not None else None
    if document is None or not is_text(document.get("cycle_id")):
        raise Refusal("CYCLE_ID_ABSENT")
    commit = document.get("qualifying_commit")
    if not is_commit(commit):
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    return document, commit


def is_hex(value: Any, length: int) -> TypeGuard[str]:
    return (
        isinstance(value, str)
        and len(value) == length
        and all(character in _HEX for character in value)
    )


def is_commit(value: Any) -> TypeGuard[str]:
    return is_hex(value, 40)


def is_digest(value: Any) -> TypeGuard[str]:
    return is_hex(value, 64)


def is_int(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def is_count(value: Any) -> TypeGuard[int]:
    return is_int(value) and value >= 0


def is_text(value: Any) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value.strip())


def is_ascending_texts(value: Any) -> TypeGuard[list[str]]:
    """A list of texts in ascending order, each once."""
    if not isinstance(value, list) or not all(is_text(item) for item in value):
        return False
    return all(value[index] < value[index + 1] for index in range(len(value) - 1))


def git_object_id(raw: Any) -> str | None:
    """The object id one answer of Git names, or None when the answer is not one id.

    The answer is 40 lowercase hexadecimal characters and one line feed, and
    nothing else. It is never trimmed: a blank of any kind, another line end,
    a second line and a character that is not ASCII are not that answer.
    """
    if not isinstance(raw, bytes) or len(raw) != 41 or raw[40:] != b"\n":
        return None
    try:
        text = raw[:40].decode("ascii")
    except UnicodeDecodeError:
        return None
    return text if is_hex(text, 40) else None


def nul_names(raw: Any) -> list[str] | None:
    """The names of a list Git separates by NUL, or None when it is not such a list.

    The list is empty, or every name ends with NUL and no name is empty. The
    names are strict UTF-8. An output without the final NUL may be a list
    that was cut, and an empty name is no path: neither is read.
    """
    if not isinstance(raw, bytes):
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text:
        return []
    if not text.endswith("\0"):
        return None
    names = text[:-1].split("\0")
    if any(not name for name in names):
        return None
    return names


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
            raise ValueError(f"repeated key {key!r}")
        result[key] = value
    return result


def strict_json(raw: bytes) -> Any:
    """Decode one JSON text strictly, or raise ValueError.

    UTF-8 only, finite numbers only, no repeated key, no lone surrogate and at
    most JSON_DEPTH_LIMIT nested containers. The walk keeps its own stack, so
    a deep document is refused and never exhausts the call stack.
    """
    try:
        value = json.loads(
            raw.decode("utf-8"),
            parse_constant=_refuse_constant,
            parse_float=_finite_float,
            object_pairs_hook=_unique_pairs,
        )
    except RecursionError as error:
        raise ValueError("nesting") from error
    stack: list[tuple[Any, int]] = [(value, 0)]
    while stack:
        current, depth = stack.pop()
        if isinstance(current, str):
            try:
                current.encode("utf-8")
            except UnicodeEncodeError as error:
                raise ValueError("lone surrogate") from error
        elif isinstance(current, (dict, list)):
            if depth >= JSON_DEPTH_LIMIT:
                raise ValueError("nesting")
            if isinstance(current, dict):
                stack.extend((key, depth + 1) for key in current)
                stack.extend((item, depth + 1) for item in current.values())
            else:
                stack.extend((item, depth + 1) for item in current)
    return value


def strict_object(raw: bytes) -> dict[str, Any] | None:
    """A JSON object decoded strictly, or None."""
    try:
        value = strict_json(raw)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def regular_bytes(root: Path, relative: str) -> bytes | None:
    """Bytes of a regular file inside root and within the ceiling, else None."""
    path = root / relative
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size > CEILING:
            return None
        if not os.path.realpath(path).startswith(os.path.realpath(root) + os.sep):
            return None
        with open(path, "rb") as handle:
            raw = handle.read(CEILING + 1)
    except (OSError, ValueError):
        return None
    return raw if len(raw) <= CEILING else None


def _cited_bytes(root: Path, cited: Any, extension: str) -> bytes:
    """The bytes a digest cites. Presence first, then the digest of the bytes."""
    if not is_digest(cited):
        # A workstation path, another type or another form names no artefact.
        raise Refusal("ARTEFACT_ABSENT")
    raw = regular_bytes(root, f"{ARTEFACT_DIR}/{cited}.{extension}")
    if raw is None:
        raise Refusal("ARTEFACT_ABSENT")
    if hashlib.sha256(raw).hexdigest() != cited:
        raise Refusal("ARTEFACT_DIGEST_MISMATCH")
    return raw


def _kind(raw: bytes) -> dict[str, Any]:
    blob = strict_object(raw)
    if blob is None:
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    return blob


def _scan_report(kind: str, raw: bytes, commit: str) -> None:
    blob = _kind(raw)
    keys = CELL_REPORT_KEYS if kind == "cell_scan" else PATH_REPORT_KEYS
    if set(blob) != keys or blob["kind"] != kind:
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    errors = blob["errors"]
    typed = (
        isinstance(blob["scanned_head"], str)
        and isinstance(blob["status"], str)
        and blob["decision"] == SCAN_DECISIONS[kind]
        and isinstance(errors, list)
        and all(isinstance(item, str) for item in errors)
        and is_count(blob["rows"])
    )
    if typed and kind == "cell_scan":
        counts = blob["counts"]
        typed = (
            is_count(blob["cells"])
            and is_count(blob["cited_tests"])
            and (blob["collect_exit"] is None or is_int(blob["collect_exit"]))
            and isinstance(counts, dict)
            and set(counts) == {"PASS", "FIXED", "N/A"}
            and all(is_count(item) for item in counts.values())
        )
    elif typed:
        inputs = blob["inputs"]
        typed = (
            isinstance(blob["commit"], str)
            and is_count(blob["change_set_files"])
            and is_count(blob["files_with_rows"])
            and is_count(blob["files_without_rows"])
            and is_count(blob["functions_examined"])
            and isinstance(inputs, dict)
            and all(
                is_hex(value, 40 if key == "inputs_tree" else 64)
                for key, value in inputs.items()
            )
            and is_ascending_texts(blob["absent_paths"])
            and is_count(blob["cycle_data_files"])
        )
    if not typed:
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    if blob["scanned_head"] != commit:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if kind == "path_scan" and blob["commit"] != commit:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if blob["status"] != "PASS" or errors:
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")
    if kind == "cell_scan" and blob["collect_exit"] != 0:
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")
    if kind == "path_scan" and not _record_adds_up(blob):
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")
    if not _totals_of_a_passing_scan(kind, blob):
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")


def _totals_of_a_passing_scan(kind: str, blob: dict[str, Any]) -> bool:
    """True when the totals are those the producer writes with ``PASS``.

    Cell: a row at least, six cells for each row, counts that add up to the
    cells, a cited test at least. Path: a file with rows at least, no fewer
    functions than files with rows, no fewer rows than functions; the
    sentences are no more than the files of the change set, and the files
    with rows and the sentences together are no fewer than those files.
    """
    rows = blob["rows"]
    if kind == "cell_scan":
        return bool(
            rows >= 1
            and blob["cells"] == 6 * rows
            and sum(blob["counts"].values()) == blob["cells"]
            and blob["cited_tests"] >= 1
        )
    with_rows, sentences = blob["files_with_rows"], blob["files_without_rows"]
    return bool(
        1 <= with_rows <= blob["functions_examined"] <= rows
        and sentences <= blob["change_set_files"] <= with_rows + sentences
    )


def _record_adds_up(blob: dict[str, Any]) -> bool:
    """The input record names the tree and a file, and it counts every path once.

    A path of the change set is an input, an absent path or one of the two
    cycle data files. The manifest is never an input.
    """
    inputs = blob["inputs"]
    if "inputs_tree" not in inputs or len(inputs) < 2:
        return False
    files = len(inputs) - 1
    absent = blob["absent_paths"]
    cycle = blob["cycle_data_files"]
    if cycle > 2 or MANIFEST_REL in inputs or any(path in inputs for path in absent):
        return False
    return bool(blob["change_set_files"] == files + len(absent) + cycle)


def _gate(raw: bytes, commit: str) -> None:
    blob = _kind(raw)
    steps = blob.get("steps")
    failed = blob.get("failed_steps")
    if not (
        isinstance(blob.get("head"), str)
        and isinstance(blob.get("status"), str)
        and isinstance(failed, list)
        and isinstance(steps, list)
        and steps
        and all(
            isinstance(step, dict)
            and is_text(step.get("name"))
            and isinstance(step.get("status"), str)
            for step in steps
        )
    ):
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    if blob["head"] != commit:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if blob["status"] != "PASS" or failed or any(step["status"] != "PASS" for step in steps):
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")


def _is_agent(value: Any, keys: frozenset[str]) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == keys
        and all(is_text(item) for item in value.values())
    )


def _review_receipt(raw: bytes) -> dict[str, Any]:
    """The review receipt the bytes hold, with its keys and their types, or ``ARTEFACT_KIND_MISMATCH``."""
    blob = _kind(raw)
    if set(blob) != RECEIPT_KEYS or blob["kind"] != "review_receipt":
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    findings = blob["findings"]
    dispositions = blob["blocking_dispositions"]
    implementers = blob["implementers"]
    excluded = blob["verifier_excluded_providers"]
    if not (
        isinstance(blob["head_sha"], str)
        and is_text(blob["request_id"])
        and is_digest(blob["outcome_sha256"])
        and blob["verdict"] in ("NO_BLOCKING_FINDINGS", "BLOCKING_FINDINGS")
        and isinstance(findings, dict)
        and set(findings) == {"blocking", "advisory"}
        and all(is_count(item) for item in findings.values())
        and isinstance(dispositions, list)
        and all(is_text(item) for item in dispositions)
        and len(dispositions) == findings["blocking"]
        and (blob["verdict"] == "BLOCKING_FINDINGS") == (findings["blocking"] > 0)
        and _is_agent(blob["reviewer"], frozenset({"agent", "model", "effort", "provider"}))
        and isinstance(implementers, list)
        and implementers
        and all(_is_agent(item, frozenset({"agent", "model", "provider"})) for item in implementers)
        and isinstance(excluded, list)
        and all(is_text(item) for item in excluded)
        and is_text(blob["roles_decision"])
        and is_text(blob["declared_exception"])
    ):
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    return blob


def _provider(name: str) -> str:
    """A provider as it is compared: without case and outer spaces."""
    return name.strip().casefold()


def _receipt(raw: bytes, commit: str, outcome_sha256: str) -> None:
    blob = _review_receipt(raw)
    if blob["head_sha"] != commit or commit[:12] not in blob["request_id"]:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if blob["outcome_sha256"] != outcome_sha256:
        raise Refusal("OUTCOME_MISMATCH")
    providers = {_provider(item["provider"]) for item in blob["implementers"]}
    barred = {_provider(item) for item in blob["verifier_excluded_providers"]}
    if _provider(blob["reviewer"]["provider"]) in providers or not providers <= barred:
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")


def _barred_providers(root: Path, review: Any) -> set[str]:
    """Providers the review receipt of a manifest bars from the verification.

    The providers of the implementers and the excluded providers of the
    receipt the ``review`` step cites. A step of another form names no file,
    and the receipt is read as every cited file: presence, digest, kind.
    """
    keys = frozenset({"reviewed_head", "outcome_sha256", "receipt_sha256"})
    if not isinstance(review, dict) or set(review) != keys:
        raise Refusal("ARTEFACT_ABSENT")
    blob = _review_receipt(_cited_bytes(root, review["receipt_sha256"], "json"))
    providers = {_provider(item["provider"]) for item in blob["implementers"]}
    return providers | {_provider(item) for item in blob["verifier_excluded_providers"]}


def verification_refusal(root: Path, step: Any, review: Any) -> str | None:
    """None when the receipt a verification step cites is the receipt of that verdict.

    Else the code of the first check that fails, in the order of every cited
    file: presence, digest, kind, subject, the digest of the verdict, the
    result. Then the independence of the verifier: its provider is none of
    the providers the review receipt of the same manifest bars, the receipt
    ``review`` cites. The roles scanner does not call this function: the
    projection check does, when the manifest has a verification.
    """
    if not isinstance(step, dict) or set(step) != VERIFICATION_STEP_KEYS:
        return "ARTEFACT_ABSENT"
    try:
        blob = _kind(_cited_bytes(root, step["receipt_sha256"], "json"))
        if set(blob) != VERIFICATION_KEYS or blob["kind"] != "verification_receipt":
            raise Refusal("ARTEFACT_KIND_MISMATCH")
        findings = blob["findings"]
        if not (
            isinstance(blob["head_sha"], str)
            and is_text(blob["verdict_id"])
            and is_digest(blob["verdict_sha256"])
            and _is_agent(blob["verifier"], frozenset({"agent", "model", "provider"}))
            and isinstance(blob["result"], str)
            and isinstance(findings, dict)
            and set(findings) == SEVERITIES
            and all(is_count(item) for item in findings.values())
        ):
            raise Refusal("ARTEFACT_KIND_MISMATCH")
        head = step["verified_head"]
        if not is_commit(head) or blob["head_sha"] != head or head[:12] not in blob["verdict_id"]:
            raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
        if blob["verdict_sha256"] != step["verdict_sha256"]:
            raise Refusal("OUTCOME_MISMATCH")
        if blob["result"] != SEAL_RESULT:
            raise Refusal("ARTEFACT_RESULT_NOT_PASS")
        if _provider(blob["verifier"]["provider"]) in _barred_providers(root, review):
            raise Refusal("ARTEFACT_RESULT_NOT_PASS")
    except Refusal as refusal:
        return refusal.code
    return None


def _is_run(run: Any) -> bool:
    if not isinstance(run, dict) or set(run) != RUN_KEYS:
        return False
    jobs = run["jobs"]
    duration = run["duration_seconds"]
    return (
        is_int(run["id"])
        and run["id"] > 0
        and is_text(run["workflow"])
        and isinstance(run["conclusion"], str)
        and isinstance(duration, (int, float))
        and not isinstance(duration, bool)
        and duration >= 0
        and isinstance(jobs, list)
        and bool(jobs)
        and all(
            isinstance(job, dict)
            and set(job) == JOB_KEYS
            and is_text(job["name"])
            and isinstance(job["conclusion"], str)
            for job in jobs
        )
    )


def _is_pull(pull: Any) -> bool:
    if not isinstance(pull, dict) or set(pull) != PULL_KEYS:
        return False
    changed = pull["changed_files"]
    runs = pull["runs"]
    return (
        is_int(pull["number"])
        and pull["number"] > 0
        and is_commit(pull["head"])
        and isinstance(changed, list)
        and bool(changed)
        and all(is_text(item) for item in changed)
        and isinstance(pull["observed_route"], str)
        and isinstance(runs, list)
        and bool(runs)
        and all(_is_run(run) for run in runs)
    )


def _routes(raw: bytes, commit: str) -> None:
    blob = _kind(raw)
    if set(blob) != ROUTE_KEYS or blob["kind"] != "route_proofs":
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    files = blob["probe_base_files"]
    pulls = blob["pull_requests"]
    if not (
        isinstance(blob["head"], str)
        and is_commit(blob["probe_base"])
        and isinstance(files, list)
        and files
        and all(is_text(item) for item in files)
        and isinstance(pulls, list)
        and all(_is_pull(pull) for pull in pulls)
    ):
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    if blob["head"] != commit:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if not (
        _probe_is_shown(blob, commit)
        and all(_runs_are_shown(pull["runs"], pull["observed_route"]) for pull in pulls)
    ):
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")


def _probe_is_shown(blob: dict[str, Any], commit: str) -> bool:
    """Two pull requests on the probe base: one state-only file, one code file."""
    pulls = blob["pull_requests"]
    files = blob["probe_base_files"]
    if len(files) != len(PROBE_BASE_FILES) or set(files) != set(PROBE_BASE_FILES):
        return False
    if len(pulls) != 2 or pulls[0]["number"] == pulls[1]["number"]:
        return False
    # Four different commits: the qualifying one, the probe base and the two heads.
    if len({commit, blob["probe_base"], pulls[0]["head"], pulls[1]["head"]}) != 4:
        return False
    changed: dict[str, list[str]] = {}
    for pull in pulls:
        changed[pull["observed_route"]] = pull["changed_files"]
    if set(changed) != {"state_only", "full"}:
        return False
    fast, complete = changed["state_only"], changed["full"]
    if len(fast) != 1 or fast[0] not in STATE_ONLY_FILES:
        return False
    if len(complete) != 1 or not complete[0].endswith(".py"):
        return False
    identifiers = [run["id"] for pull in pulls for run in pull["runs"]]
    return len(identifiers) == len(set(identifiers))


def _runs_are_shown(runs: list[dict[str, Any]], route: str) -> bool:
    """A run of each route workflow, each a success whose jobs show the route."""
    workflows = [run["workflow"] for run in runs]
    if len(workflows) != len(set(workflows)) or any(name not in workflows for name in ROUTE_WORKFLOWS):
        return False
    for run in runs:
        conclusions = [job["conclusion"] for job in run["jobs"]]
        if run["conclusion"] != "success" or "success" not in conclusions:
            return False
        if any(conclusion not in JOB_CONCLUSIONS for conclusion in conclusions):
            return False
        classified = any(
            job["name"] == ROUTE_JOB and job["conclusion"] == "success" for job in run["jobs"]
        )
        if run["workflow"] in ROUTE_WORKFLOWS and not classified:
            return False
        if run["workflow"] in ROUTE_WORKFLOWS and not _route_is_shown(run["workflow"], run["jobs"], route):
            return False
    return True


def _route_is_shown(workflow: str, jobs: list[dict[str, Any]], route: str) -> bool:
    """The jobs of one route workflow show the route the pull request took.

    The required aggregator is listed once and passed, on both routes. On
    ``full`` the four regression parts, and in the closure workflow the five
    conditional parts and their job, are listed once each and passed, and no
    other job of those names is listed. On ``state_only`` a regression part
    is listed and every regression job was skipped: none ran.
    """
    aggregator = ROUTE_AGGREGATORS[workflow]
    concluded: dict[str, list[str]] = {}
    for job in jobs:
        concluded.setdefault(job["name"], []).append(job["conclusion"])
    if concluded.get(aggregator) != ["success"]:
        return False
    parts = {name for name in concluded if name.startswith(f"{aggregator} part ")}
    conditional = {name for name in concluded if name.startswith(CONDITIONAL_JOB)}
    if route == "full":
        wanted = {f"{aggregator} part {number}/4" for number in (1, 2, 3, 4)}
        if workflow == CONDITIONAL_WORKFLOW:
            wanted |= {f"{CONDITIONAL_JOB} part {number}/5" for number in (1, 2, 3, 4, 5)}
            wanted.add(CONDITIONAL_JOB)
        return parts | conditional == wanted and all(concluded[name] == ["success"] for name in wanted)
    if route != "state_only" or not parts:
        return False
    return all(conclusion == "skipped" for name in parts | conditional for conclusion in concluded[name])


def _campaign(name: str, raw: bytes, commit: str) -> None:
    blob = _kind(raw)
    counts = blob.get("counts")
    union = blob.get("union")
    teardown = blob.get("teardown")
    if not (
        isinstance(blob.get("head"), str)
        and isinstance(blob.get("status"), str)
        and isinstance(blob.get("mode"), str)
        and is_int(blob.get("lanes_admitted"))
        and is_int(blob.get("lanes_run"))
        and isinstance(blob.get("selection_scope"), str)
        and isinstance(blob.get("qualifying_scope"), bool)
        and isinstance(counts, dict)
        and all(is_count(counts.get(key)) for key in ("tests", "skipped", "errors", "failures"))
        and isinstance(union, dict)
        and is_count(union.get("collected"))
        and is_count(union.get("executed"))
        and all(isinstance(union.get(key), list) for key in ("missing", "duplicated", "unexpected"))
        and isinstance(teardown, list)
        and all(
            isinstance(item, dict)
            and is_int(item.get("lane"))
            and isinstance(item.get("status"), str)
            for item in teardown
        )
    ):
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    # The campaign is the full suite. The distinct check is an explicit selection.
    scope = ("FULL_SUITE", True) if name == "full_campaign" else ("EXPLICIT_NON_QUALIFYING", False)
    if (blob["selection_scope"], blob["qualifying_scope"]) != scope:
        raise Refusal("ARTEFACT_KIND_MISMATCH")
    if blob["head"] != commit:
        raise Refusal("ARTEFACT_SUBJECT_MISMATCH")
    if not (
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
    ):
        raise Refusal("ARTEFACT_RESULT_NOT_PASS")


def _attachments(entries: list[Any], root: Path) -> None:
    """Every listed attachment is a required one, present, intact and within the ceiling."""
    seen: set[tuple[int, str]] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"lane", "name", "sha256"}:
            raise Refusal("ARTEFACT_KIND_MISMATCH")
        lane, name = entry["lane"], entry["name"]
        if not is_int(lane) or not isinstance(name, str):
            raise Refusal("ARTEFACT_KIND_MISMATCH")
        if (lane, name) not in REQUIRED_ATTACHMENTS or (lane, name) in seen:
            raise Refusal("ARTEFACT_KIND_MISMATCH")
        seen.add((lane, name))
        _cited_bytes(root, entry["sha256"], name.rsplit(".", 1)[-1])
    if seen != REQUIRED_ATTACHMENTS:
        raise Refusal("ARTEFACT_ABSENT")


def _step(name: str, step: Any, commit: str, root: Path, outcome: str | None) -> None:
    """One cited step: its head first, then the byte checks of its files."""
    keys, head_key, digest_key = STEP_FORM[name]
    head_code = (
        "ARTEFACT_SUBJECT_MISMATCH" if name in ("cell_scan", "path_scan") else "REVIEWED_HEAD_MISMATCH"
    )
    if not isinstance(step, dict) or set(step) != keys or step[head_key] != commit:
        raise Refusal(head_code)
    cited = step[digest_key]
    if name == "review":
        _review(step, cited, commit, root, outcome)
        return
    if name in ("full_campaign", "distinct_check") and not isinstance(step["attachments"], list):
        raise Refusal(head_code)
    raw = _cited_bytes(root, cited, "json")
    if name in ("cell_scan", "path_scan"):
        _scan_report(name, raw, commit)
    elif name == "pre_campaign_gate":
        _gate(raw, commit)
    elif name == "route_proofs":
        _routes(raw, commit)
    else:
        _campaign(name, raw, commit)
        _attachments(step["attachments"], root)


def _review(step: dict[str, Any], cited: Any, commit: str, root: Path, outcome: str | None) -> None:
    """The receipt of the review. The outcome argument must name the cited receipt."""
    original = step["outcome_sha256"]
    if not is_digest(original) or not is_digest(cited):
        raise Refusal("ARTEFACT_ABSENT")
    relative = f"{ARTEFACT_DIR}/{cited}.json"
    if outcome != relative:
        raise Refusal("OUTCOME_MISMATCH")
    raw = regular_bytes(root, relative)
    if raw is None:
        raise Refusal("ARTEFACT_ABSENT")
    if hashlib.sha256(raw).hexdigest() != cited:
        raise Refusal("OUTCOME_MISMATCH")
    _receipt(raw, commit, original)
