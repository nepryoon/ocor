"""Pure historical REM-0019 projections on already acquired, redacted data.

The caller supplies observations (including Git status and tree IDs). This
module neither attests their origin nor reads, executes or publishes artifacts.
The October review profile must not be used to qualify later campaigns.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any

Row = dict[str, Any]
Run = tuple[str, list[str], int, float, bytes]
CAMPAIGN = "60c859a8c61c541f7bce89ab0b5d6a4e27c62ab1"
ROOTS = {
    "deploy",
    "ocor-runtime/src",
    "ocor-runtime/tests",
    "ocor-runtime/tools",
    "ocor-runtime/sdk",
    "inputs",
    "infra",
}
ORDERS = {
    "order-collection",
    "order-reverse",
    "order-seed-190001",
    "order-seed-190002",
    "order-seed-190003",
}
REPORT_TESTS = (
    "generate_contracts_reference_resolution",
    "language_migration_benchmark_harness",
    "backlog_generator_reality_parity",
    "runtime_evidence_validator",
    "evidence_input_drift",
)
LABELS = (
    "sdk-provision",
    "sdk-build",
    "reports-pytest",
    "test_v12_candidate",
    "test_v12_semantics",
    "test_v12_release_gate",
    "test_v12_approval_readiness",
    "validate_openapi_governed",
)
ARTIFACTS = (
    "check-final.json",
    "gates-final.json",
    "full-worker-result.json",
    "full.json",
    "full-resource-audit.json",
    "qualification-reports.json",
    "qualification-toolchain.json",
)


def _require(condition: object, field: str) -> None:
    if not condition:
        raise ValueError(field)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode(obj: object) -> bytes:
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _unique(items: list[tuple[str, Any]]) -> Row:
    row = dict(items)
    _require(len(row) == len(items), "duplicate key")
    return row


def _object(data: bytes) -> Row:
    row = json.loads(data.decode(), object_pairs_hook=_unique)
    if not isinstance(row, dict):
        raise ValueError("JSON object")
    return row


def _oid(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value) is not None


def _duration(value: object) -> bool:
    return (
        type(value) in (float, int)
        and isinstance(value, (float, int))
        and math.isfinite(value)
        and value >= 0
    )


def _zero(value: object) -> bool:
    return type(value) is int and value == 0


def _counts(xml: bytes) -> dict[str, int]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("JUnit") from exc
    suites = list(root.iter("testsuite"))
    _require(suites and root.tag in ("testsuite", "testsuites"), "suites")
    totals = dict(tests=0, errors=0, failures=0, skipped=0)
    for suite in suites:
        cases = suite.findall("testcase")
        actual = dict(tests=len(cases), errors=0, failures=0, skipped=0)
        for case in cases:
            outcomes = [c.tag for c in case if c.tag in ("error", "failure", "skipped")]
            _require(len(outcomes) <= 1 and case.get("name"), "case")
            if outcomes:
                tag = outcomes[0]
                actual[tag if tag == "skipped" else tag + "s"] += 1
        for key, count in actual.items():
            _require(suite.get(key) == str(count), key)
            totals[key] += count
    _require(
        totals["tests"] and totals["tests"] == len(list(root.iter("testcase"))),
        "test count",
    )
    return totals


def _commands(python: str, xml: str) -> list[list[str]]:
    _require(
        python.endswith("/ocor-runtime/.venv/bin/python")
        and xml.startswith("--junitxml=/")
        and xml.endswith("/qualification-reports.xml"),
        "capture paths",
    )
    npm = ["timeout", "180", "npm", "--prefix", "ocor-runtime/sdk/typescript"]
    return [
        [*npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
        [*npm, "run", "build"],
        [
            python,
            "-m",
            "pytest",
            "-q",
            "-ra",
            "-p",
            "no:cacheprovider",
            xml,
            *[f"reports/tests/test_{t}.py" for t in REPORT_TESTS],
        ],
        *[[python, "reports/tests/" + label + ".py"] for label in LABELS[3:]],
    ]


def reports(head: str, runs: list[Run], xml: bytes, restored: list[str]) -> bytes:
    """Recreate qualification-reports.json, including failed command results."""
    _require(_oid(head) and tuple(run[0] for run in runs) == LABELS, "head or labels")
    _require(
        len(restored) == len(set(restored))
        and all(re.fullmatch(r"reports/tests/[\w.-]+\.json", p) for p in restored),
        "restored",
    )
    pytest = runs[2][1]
    _require(len(pytest) >= 8, "pytest")
    expected = _commands(pytest[0], pytest[7])
    counts = _counts(xml)
    ok = not any(counts[k] for k in ("failures", "errors", "skipped"))
    results = []
    for (label, args, code, duration, log), command in zip(runs, expected, strict=True):
        _require(
            command == args and type(code) is int and _duration(duration), "execution"
        )
        row: Row = dict(
            label=label,
            command=args,
            exit_code=code,
            duration_seconds=round(duration, 2),
            raw_sha256=_sha(log),
            log=f"qualification-{label}.log",
        )
        if label == "reports-pytest":
            row["counts"] = counts
        results.append(row)
        ok = ok and code == 0
    return _encode(
        dict(
            head_sha=head,
            status="PASS" if ok else "FAIL",
            results=results,
            generated_reports_restored=restored,
        )
    )


def report_lines(report: bytes, logs: dict[str, bytes]) -> bytes:
    """Project the eight already sanitised report outputs into the shared raw."""
    data = _object(report)
    _require(data.get("status") == "PASS", "reports")
    _require(_oid(data.get("head_sha")), "reports HEAD")
    rows = data.get("results")
    if (
        not isinstance(rows, list)
        or len(rows) != len(LABELS)
        or not all(isinstance(row, dict) for row in rows)
    ):
        raise ValueError("results")
    cmd = rows[2].get("command")
    if (
        not isinstance(cmd, list)
        or len(cmd) < 8
        or not all(isinstance(v, str) for v in cmd)
    ):
        raise ValueError("pytest")
    expected = _commands(cmd[0], cmd[7])
    counts = rows[2].get("counts")
    if (
        not isinstance(counts, dict)
        or type(counts.get("tests")) is not int
        or counts["tests"] < 1
    ):
        raise ValueError("JUnit")
    _check_counts(counts, counts["tests"])
    lines = []
    for label, row, command in zip(LABELS, rows, expected, strict=True):
        name = f"qualification-{label}.log"
        _require(
            row.get("label") == label
            and row.get("log") == name
            and _zero(row.get("exit_code"))
            and row.get("command") == command
            and _duration(row.get("duration_seconds")),
            label,
        )
        _require(
            name in logs and _sha(logs[name]) == row.get("raw_sha256"), "log digest"
        )
        item = dict(
            command=" ".join(row["command"]),
            exit_code=0,
            label="reports-" + label,
            output=logs[name].decode(),
            sha256=row["raw_sha256"],
        )
        lines.append(json.dumps(item, sort_keys=True, ensure_ascii=False))
    return ("\n".join(lines) + "\n").encode()


def _full(worker: Row, meta: Row, audit: Row, report: Row) -> None:
    _require(
        worker["status"] == audit["status"] == report["status"] == "PASS", "full status"
    )
    _require(worker["head_sha"] == meta["head_sha"] == CAMPAIGN, "campaign")
    _require(_zero(worker["teardown_exit_code"]) and _zero(meta["exit_code"]), "exit")
    union = worker["union"]
    size = union["collected"]
    _require(
        type(size) is int
        and size > 0
        and type(union["executed"]) is int
        and size == union["executed"],
        "union",
    )
    for field in ("missing", "unexpected", "duplicated"):
        _require(union[field] == [] or _zero(union[field]), field)
    _require(
        meta["watchdog_error"] is None
        and _duration(meta["duration_seconds"])
        and meta["duration_seconds"] <= 4500,
        "watchdog",
    )
    _check_counts(meta["counts"], size)


def _check_counts(counts: Row, size: int) -> None:
    _require(
        _encode(counts) == _encode(dict(tests=size, failures=0, errors=0, skipped=0)),
        "counts",
    )


def _progress(isolated: list[Row], modules: list[Row]) -> None:
    _require(len(isolated) == 119, "isolated")
    for n, row in enumerate(isolated, 1):
        _require(row["ok"] is True and row["label"] == f"iso-{n:03d}", "isolated run")
    # Historical modules.progress retained prior attempts and used the last by label.
    last = {row["label"]: row for row in modules}
    _require(set(last) == ORDERS, "orders")
    for row in last.values():
        _require(row["ok"] is True, "order")
        _check_counts(row["counts"], 390)


def _gate_logs(
    gates: Row, integration: Row, head: str, task: str, directory: str
) -> list[str]:
    _require(
        gates["porcelain_after_restore"] == ""
        and integration["status"] == "PASS"
        and integration["qualified_for_final_merge"] is False,
        "integration",
    )
    root = PurePosixPath(directory)
    _require(root.is_absolute() and ".." not in root.parts, "capture")
    names = []
    for stage, count in ((gates, 11), (integration, 5)):
        _require(
            stage["head_sha"] == head
            and stage["base_sha"] == task
            and len(stage["gates"]) == count,
            "gates",
        )
        for gate in stage["gates"]:
            _require(_zero(gate["exit_code"]), "gate")
            path = PurePosixPath(gate["log"])
            if stage is integration:
                path = path.relative_to(root)
            _require(
                path.parts and not path.is_absolute() and ".." not in path.parts, "log"
            )
            names.append(str(path))
    return names


def complete(
    *,
    head: str,
    task: str,
    clean: tuple[bool, bool],
    trees: dict[str, dict[str, str]],
    directory: str,
    acquired_at: str,
    files: dict[str, bytes],
    isolated: list[Row],
    modules: list[Row],
) -> tuple[bytes, bytes]:
    """Replay the old review decision only. Return both JSON documents."""
    _require(
        all(_oid(s) for s in (head, task))
        and len(clean) == 2
        and all(v is True for v in clean),
        "worktrees",
    )
    _require(datetime.fromisoformat(acquired_at).tzinfo is not None, "timestamp")
    for sha in (head, task, CAMPAIGN):
        _require(
            sha in trees
            and set(trees[sha]) == ROOTS
            and all(_oid(t) for t in trees[sha].values())
            and trees[sha] == trees[head],
            "trees",
        )
    _progress(isolated, modules)
    gate = "integration-base-gate.json"
    _require(set((*ARTIFACTS, gate)) <= files.keys(), "missing artifact")
    try:
        check, gates, worker, meta, audit, report = (
            _object(files[p]) for p in ARTIFACTS[:6]
        )
        _full(worker, meta, audit, report)
        _require(check["head"] == head and check["status"] == "PASS", "check")
        integration = _object(files[gate])
        paths = [*ARTIFACTS, *_gate_logs(gates, integration, head, task, directory)]
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid review capture") from exc
    _require(
        gate not in paths
        and len(set(paths)) == len(paths)
        and set(paths) <= files.keys(),
        "artifact identity",
    )
    result = _encode(
        dict(
            status="PASS",
            head_sha=head,
            task_head_sha=task,
            campaign_head_sha=CAMPAIGN,
            acquired_at=acquired_at,
            artifact_sha256={p: _sha(files[p]) for p in paths},
            qualification_complete=True,
            qualified_for_final_merge=False,
            scope="Review eligibility only; independent GO, REM-0017 and actual main-base CI remain required.",
        )
    )
    integration.update(
        qualification_complete=True, qualification_acceptance_sha256=_sha(result)
    )
    return result, _encode(integration)


def project(previous: Row, record: bytes, raw: bytes) -> bytes:
    """Project only a single-generation G4 manifest, without changing its input."""
    task = "OCOR-DEV-0049"
    stem = task + ".requalified-rem0019-r1-marker"
    data = _object(record)
    _require(
        raw
        and data.get("task_id") == task
        and data.get("raw_output_sha256") == _sha(raw),
        "pair",
    )
    manifest = _object(_encode(previous))
    for suffix, ext, content in (("", ".json", record), ("-RAW", ".log", raw)):
        entries = [r for r in manifest["artifacts"] if r["task_id"] == task + suffix]
        _require(len(entries) == 1, "artifact cardinality")
        entries[0].update(path=stem + ext, sha256=_sha(content))
    rows = [r for r in manifest["requirement_results"] if r.get("task_id") == task]

    def identities(items: list[Row]) -> set[tuple[str, str]]:
        _require(len(items) == 72, "result count")
        return {(r["requirement_id"], r["case_id"]) for r in items}

    keys = identities(rows)
    _require(
        len(keys) == 72 and keys == identities(data["requirement_results"]),
        "case identity",
    )
    for row in rows:
        row.update(evidence_path=stem + ".json", raw_output_path=stem + ".log")
    return _encode(manifest)
