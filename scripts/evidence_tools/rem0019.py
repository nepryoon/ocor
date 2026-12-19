"""Pure historical REM-0019 projections on already acquired, redacted data.

The caller supplies observations (including Git status and tree IDs). This
module neither attests their origin nor reads, executes or publishes artifacts.
The October review profile must not be used to qualify later campaigns.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable, Collection, Mapping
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


def _finite(text: str) -> float:
    number = float(text)
    _require(math.isfinite(number), "non-finite number")
    return number


def _reject_surrogates(value: Any) -> None:
    """Reject isolated UTF-16 surrogates produced by JSON escape sequences."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
                    raise ValueError("isolated surrogate in JSON string")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise ValueError("isolated surrogate in JSON string")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def _json(text: str) -> Any:
    try:
        value = json.loads(
            text, object_pairs_hook=_unique, parse_float=_finite, parse_constant=_finite
        )
    except RecursionError as exc:
        raise ValueError("JSON depth") from exc
    _reject_surrogates(value)
    return value


def _object(data: bytes) -> Row:
    row = _json(data.decode())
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


def _junit(xml: bytes) -> tuple[ET.Element, dict[str, int]]:
    try:
        text = xml.decode()
        declaration = re.match(
            r"""^\ufeff?<\?xml\s+[^?]*?encoding\s*=\s*["']([^"']+)""", text
        )
        if declaration and declaration[1].lower() != "utf-8":
            raise ValueError("JUnit encoding")
        root = ET.fromstring(text)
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
    return root, totals


def _counts(xml: bytes) -> dict[str, int]:
    return _junit(xml)[1]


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


GENERATED_PREFIX = "qualification-generated-"
_REPORT_OUTPUT = re.compile(r"reports/tests/[\w.-]+\.json")


def generated_reports(changed: list[str]) -> Row:
    """Map changed tracked report outputs to their preserved copies.

    ``changed`` is the already acquired output of ``git diff --name-only`` in
    the historical worktree. Only report JSON files under ``reports/tests`` are
    accepted, each preserved name must be unique, and nothing is copied or
    restored here.
    """
    _require(isinstance(changed, list), "changed paths")
    row: Row = {}
    for path in changed:
        if not isinstance(path, str) or not _REPORT_OUTPUT.fullmatch(path):
            raise ValueError("changed path")
        name = GENERATED_PREFIX + PurePosixPath(path).name
        _require(name not in row, "duplicate changed path")
        row[name] = path
    return row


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


# Historical build_evidence.py, execution fragments only. The two probe
# sections are NOT adjacent in the original raw (inject500.py lies between).
_BASE = "df444af855e884d7783612b302e008b90105fe13"
_CYCLE0 = "9099f7b6a677cc9695dec61150340911271bde5a"
_CYCLE1 = "63a0a939d84402af4ed91acd77de2dac341ee976"
_MODULE = "test_ocor_dev_0049"
_BACKUP = "test_backup_seals_an_encrypted_signed_immutable_recovery_point"
_RESTORE = "test_isolated_restore_replays_tombstones_and_passes_the_recovery_gate"
_SEALS = "test_concurrent_seals_each_download_their_own_index_snapshot"
_RED_CASES = {
    "ready-alone": [
        "test_readiness_turns_ready_only_with_a_signed_passed_restore_receipt"
    ],
    "publicdep-alone": [
        "test_public_network_dependency_prevents_the_process_from_starting"
    ],
    "logs-alone": ["test_logs_and_traces_carry_governed_fields_and_no_secrets"],
    "estop-alone": [
        "test_emergency_stop_denies_mutative_capabilities_within_10_seconds"
    ],
    "fault-alone": [
        "test_dependency_fault_blocks_readiness_and_degrades_posture[qdrant]"
    ],
    "coherent-alone": ["test_custodian_signed_coherent_receipt_is_accepted"],
    "untested-after-restore": [
        _BACKUP,
        _RESTORE,
        "test_ops_process_serves_health_and_blocks_readiness_until_restore_is_tested",
    ],
    "reopen-after-replay": [
        _BACKUP,
        _RESTORE,
        "test_restore_replay_is_deterministic",
        "test_mutative_path_reopens_only_by_a_human_bound_to_the_passed_receipt",
    ],
}
_PROBES = {
    "vf001-probe-red": ("RED", _CYCLE1),
    "vf001-probe-green": ("GREEN", _CYCLE1),
    "marker-targeted": ("RED", "ac71229709fdc0f8f64223725ada0ea4b9999691"),
    "marker-targeted-green": ("GREEN", "2d6d2370fa1495bd2b23770665696e59cd548e01"),
    "marker-targeted-final": (
        "GREEN_REPEAT",
        "9a38548752e56e6239313a9dbe32e5578e638777",
    ),
}


def _logged_command(
    log: bytes, head: str, label: str, module: str, names: list[str]
) -> list[str]:
    lines = log.decode().splitlines()
    _require(
        len(lines) >= 2
        and lines[0] == "HEAD " + head
        and lines[1].startswith("COMMAND "),
        "log header",
    )
    args = _json(lines[1][8:])
    prefix = "uv run --project ocor-runtime --frozen --extra test --extra lint pytest".split()
    if label.startswith("probe-"):
        prefix.extend(["-p", "inject500"])
    prefix.extend(["-v", "-ra", "-p", "no:cacheprovider"])
    nodes = [f"ocor-runtime/tests/tasks/{module}.py::{name}" for name in names]
    i = len(prefix)
    if (
        not isinstance(args, list)
        or not all(isinstance(a, str) for a in args)
        or len(args) != i + 2 + len(nodes)
    ):
        raise ValueError("argv")
    _require(args[:i] == prefix and args[i + 2 :] == nodes, "command")
    folder, sep, filename = args[i + 1].removeprefix("--junitxml=").rpartition("/")
    _require(
        args[i + 1].startswith("--junitxml=")
        and sep
        and filename == label + ".xml"
        and folder.startswith("/")
        and not any(c.isspace() for c in folder)
        and args[i] == "--basetemp=" + folder + "/bt-" + label,
        "output paths",
    )
    return args


def _time(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp")
    stamp = datetime.fromisoformat(value)
    _require(stamp.tzinfo is not None, "timezone")
    return stamp


def _window(meta: Row, root: ET.Element) -> None:
    start, finish = _time(meta.get("started_at")), _time(meta.get("finished_at"))
    suites = list(root.iter("testsuite"))
    _require(
        len(suites) == 1 and start <= _time(suites[0].get("timestamp")) <= finish,
        "JUnit outside run",
    )
    elapsed = (finish - start).total_seconds()
    # The historical record retains one decimal place.
    duration = meta.get("duration_seconds")
    if (
        not isinstance(duration, (float, int))
        or isinstance(duration, bool)
        or not 0 <= duration <= (datetime.max - datetime.min).total_seconds()
    ):
        raise ValueError("duration")
    _require(round(duration, 1) == round(elapsed, 1), "elapsed")


def _execution(
    xml: bytes,
    module: str,
    names: list[str],
    outcomes: list[str],
    meta: Row | None = None,
) -> tuple[dict[str, int], Row]:
    root, totals = _junit(xml)
    if meta is not None:
        _window(meta, root)
    cases = list(root.iter("testcase"))
    _require(
        [c.get("name") for c in cases] == names
        and all(c.get("classname") == "tests.tasks." + module for c in cases),
        "case order",
    )
    observed = [
        next(
            (item.tag for item in c if item.tag in ("error", "failure", "skipped")),
            "pass",
        )
        for c in cases
    ]
    _require(observed == outcomes, "outcomes")
    failed = totals["errors"] + totals["failures"]
    return totals, dict(
        passed=totals["tests"] - failed, failed=failed, skipped=0, not_executed=0
    )


def _tdd_pair(
    label: str, args: list[str], rc: int, log: bytes, xml: bytes
) -> tuple[list[Row], Row]:
    rows = [
        dict(
            label=label,
            command=" ".join(args),
            exit_code=rc,
            sha256=_sha(log),
            output=log.decode(),
        ),
        dict(
            label=label + "-junit",
            command="captured artifact: JUnit XML",
            exit_code=0,
            sha256=_sha(xml),
            output=xml.decode(),
        ),
    ]
    return rows, dict(
        exit_code=rc, raw_sha256=rows[0]["sha256"], junit_sha256=rows[1]["sha256"]
    )


def _jsonl(rows: list[Row]) -> bytes:
    return "".join(
        json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        for r in rows
    ).encode()


def red_groups(rows: list[Row]) -> tuple[list[Row], bytes]:
    """Rebuild the eight cycle-0 groups from the sixteen captured JSONL rows."""
    _require(
        isinstance(rows, list) and len(rows) == 2 * len(_RED_CASES), "RED inventory"
    )
    groups = []
    raw = []
    module = _MODULE + "_rem0019_red"
    for i, (group, order) in enumerate(_RED_CASES.items()):
        pair = rows[2 * i : 2 * i + 2]
        _require(
            all(
                isinstance(r, dict)
                and isinstance(r.get("output"), str)
                and type(r.get("exit_code")) is int
                for r in pair
            ),
            "RED pair",
        )
        log, xml = (r["output"].encode() for r in pair)
        args = _logged_command(log, _BASE, "red-" + group, module, order)
        expected, fields = _tdd_pair("tdd-red-" + group, args, 1, log, xml)
        _require(expected == pair, "RED capture")
        # A teardown error produced a second testcase, not a second invocation.
        names = order * 2 if group == "publicdep-alone" else order.copy()
        outcomes = ["pass"] * (len(order) - 1) + ["failure"]
        if group == "publicdep-alone":
            outcomes.append("error")
        elif group == "coherent-alone":
            outcomes = ["error"]
        _, result = _execution(xml, module, names, outcomes)
        failing = [n for n, o in zip(names, outcomes, strict=True) if o != "pass"]
        groups.append(
            dict(
                group=group,
                order=order.copy(),
                failing_cases=failing,
                result=result,
                **fields,
            )
        )
        raw.extend(expected)
    return groups, _jsonl(raw)


def marker_probes(captures: dict[str, bytes]) -> tuple[Row, Row, bytes, bytes]:
    """Project the historical probes. Preserve the RED checkout's actual log HEAD."""
    required = {key + ext for key in _PROBES for ext in (".log", ".xml", ".json")}
    _require(
        isinstance(captures, dict)
        and set(captures) == required
        and all(isinstance(v, bytes) for v in captures.values()),
        "probe inventory",
    )
    records: dict[str, Row] = {"vf001": {}, "marker": {}}
    raw: dict[str, list[Row]] = {"vf001": [], "marker": []}
    for key, (phase, head) in _PROBES.items():
        family, label = key.split("-", 1)
        log, xml = captures[key + ".log"], captures[key + ".xml"]
        meta = _object(captures[key + ".json"])
        _require(
            set(meta)
            == {
                "command",
                "counts",
                "duration_seconds",
                "exit_code",
                "finished_at",
                "head_sha",
                "started_at",
                "watchdog_error",
            },
            "probe fields",
        )
        before = key == "vf001-probe-red"
        logged = _CYCLE0 if before else head
        module = _MODULE + "_rem0019_r1_red" if before else _MODULE
        node = _SEALS if family == "vf001" else _BACKUP
        args = _logged_command(log, logged, label, module, [node])
        _require(
            meta.get("head_sha") == head and meta.get("command") == args,
            "probe identity",
        )
        _require(not before or b"InvalidURL" in log, "VF-001 signature")
        rc = int(phase == "RED")
        _require(
            type(meta.get("exit_code")) is int
            and meta["exit_code"] == rc
            and meta["watchdog_error"] is None,
            "exit",
        )
        totals, result = _execution(
            xml, module, [node], ["failure" if rc else "pass"], meta
        )
        counts = meta.get("counts")
        _require(
            counts == totals and all(type(v) is int for v in counts.values()),
            "probe counts",
        )
        pair, fields = _tdd_pair("tdd-" + key, args, rc, log, xml)
        raw[family].extend(pair)
        if family == "vf001":
            fields.update(head_recorded_in_log=logged)
        else:
            fields.update(
                head_sha=head, duration_seconds=round(meta["duration_seconds"], 1)
            )
        records[family][phase] = dict(label=label, result=result, node=node, **fields)
    return (
        records["vf001"],
        records["marker"],
        _jsonl(raw["vf001"]),
        _jsonl(raw["marker"]),
    )


_ORACLE_DATA = b"PGDMP tenant-a evt-del"


def backup_oracle(check: Callable[[bytes, Row, Row], None]) -> bytes:
    """Replay rem-0019-marker/red_oracle.py against a caller-supplied checker.

    The checker must reject, by AssertionError, base64 plaintext disguised as a
    ``vault:v1:`` chunk. Return the historical GREEN line only then; an accepted
    artifact is the RED condition of the original script. Other exceptions are
    the checker's own defects and propagate unchanged.
    """
    _require(callable(check), "checker")
    data = _ORACLE_DATA
    blob = json.dumps(
        {
            "key": "ocor-poc-backup-enc",
            "chunks": ["vault:v1:" + base64.b64encode(data).decode()],
        }
    ).encode()
    meta = dict(
        bytes=len(data),
        plaintext_sha256=_sha(data),
        ciphertext_sha256=_sha(blob),
    )
    try:
        check(blob, meta, {})
    except AssertionError:
        return b"GREEN: disguised plaintext rejected\n"
    raise ValueError(
        "RED: lexical backup oracle accepted base64 plaintext disguised as "
        "vault:v1 chunk without authenticated decryption"
    )


MARKER_SECTIONS = (
    "red-oracle.log",
    "green-oracle.log",
    "targeted.log",
    "targeted.xml",
    "targeted.json",
    "targeted-green.log",
    "targeted-green.xml",
    "targeted-green.json",
    "targeted-final.log",
    "targeted-final.xml",
    "targeted-final.json",
    "requal-0050-corrected.log",
    "requal-0050-corrected.xml",
    "bootstrap-results.json",
    "bootstrap-retry-results.json",
    "initialization-results.json",
    "fuseki-tag-restored.json",
    "inherited-driver-stop.json",
    "toolchain.json",
    "collection-identity.json",
    "drift-red-0050.json",
    "drift-green.json",
    "gates-marker-wip.json",
    "reports-result.json",
    "reports-corrected-results.json",
    "reports-provisioned-result.json",
    "reports-provisioned.log",
    "reports-provisioned.xml",
)
MARKER_CORRESPONDENCE = (
    "authorized_replaced_assertions",
    "collected_cases",
    "other_assertions",
    "path",
    "sha256",
    "test_functions",
)
MARKER_ASSERTION_MAP = "reports/assurance/OCOR-DEV-REM-0019-RCCAD/assertion-map.json"
MARKER_AUTHORIZATION = "REM-0019-BACKUP-CIPHERTEXT-MARKER (2026-10-11), option 1"
MARKER_EVIDENCE = "marker-repair-WIP.json and marker-repair.log archived with content hashes"
_UNCHANGED = "UNCHANGED_OR_CARRIER_RENAME"


def _sections(log: bytes) -> Row:
    """Split a repair log into digest-verified ``=== name sha256 digest ===`` sections.

    Return each section's content, anchored to its declared digest.
    """
    sections: Row = {}
    order: list[str] = []
    name: str | None = None
    digest = ""
    body: list[bytes] = []

    def flush() -> None:
        nonlocal name
        if name is None:
            return
        content = b"\n".join(body)
        _require(_sha(content) == digest, "section digest")
        sections[name] = content
        name = None

    for line in log.split(b"\n"):
        header = re.fullmatch(rb"=== (.+?) sha256 ([0-9a-f]{64}) ===", line)
        if header or re.fullmatch(rb"=== .+ ===", line):
            flush()
            if header:
                name = header.group(1).decode()
                digest = header.group(2).decode()
                _require(name not in sections, "duplicate section")
                order.append(name)
                body = []
        elif name is not None:
            body.append(line)
    flush()
    _require(tuple(order) == MARKER_SECTIONS, "section order")
    return sections


def marker_repair(
    log: bytes, wip: bytes, assertion_map: bytes
) -> tuple[Row, Row]:
    """Project the historical marker repair entry from its archived artefacts.

    Every section of the repair log must match its declared digest. The
    assertion correspondence must match the archived assertion map, and the
    collected case count must match the archived collection identity.
    """
    sections = _sections(log)
    raw = _object(wip)
    _require("assertion_correspondence" in raw, "correspondence")
    correspondence = raw["assertion_correspondence"]
    _require(isinstance(correspondence, dict), "correspondence")
    _require(set(correspondence) == set(MARKER_CORRESPONDENCE), "fields")
    for field in ("authorized_replaced_assertions", "collected_cases", "test_functions"):
        _require(type(correspondence[field]) is int, field)
    _require(correspondence["path"] == MARKER_ASSERTION_MAP, "path")
    _require(correspondence["sha256"] == _sha(assertion_map), "assertion map digest")
    _require(correspondence["other_assertions"] == _UNCHANGED, "other assertions")
    identity = _object(sections["collection-identity.json"])
    _require(
        set(identity) == {"current_count", "node_sets_identical", "previous_count"},
        "identity shape",
    )
    _require(
        identity["node_sets_identical"] is True
        and type(identity["current_count"]) is int
        and identity["current_count"]
        == identity["previous_count"]
        == correspondence["collected_cases"],
        "collected cases",
    )
    data = _object(assertion_map)
    _require(
        set(data) == {"authorized_assertion_change", "baseline", "head", "test_functions", "tests"},
        "assertion map shape",
    )
    _require(
        type(data["test_functions"]) is int
        and data["test_functions"] == correspondence["test_functions"],
        "test functions",
    )
    authorization = data["authorized_assertion_change"]
    _require(authorization == "PO " + MARKER_AUTHORIZATION, "authorization")
    tests = data["tests"]
    _require(isinstance(tests, dict) and len(tests) == data["test_functions"], "tests")
    changed = [row for row in tests.values() if row != _UNCHANGED]
    removed = 0
    for row in changed:
        _require(isinstance(row, dict) and "removed_assertions" in row, "changed test")
        assertions = row["removed_assertions"]
        _require(
            isinstance(assertions, list)
            and assertions
            and all(isinstance(a, str) and a for a in assertions),
            "removed assertions",
        )
        removed += len(assertions)
    _require(removed == correspondence["authorized_replaced_assertions"], "replaced")
    entry = {
        "authorization": authorization[3:],
        "correspondence": correspondence,
        "historical_evidence": MARKER_EVIDENCE,
    }
    return entry, sections


MODULE_HELM_CASE = "test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness"
MODULE_TARGET_SECONDS = 550
MODULE_TICK_SECONDS = 900
MODULE_FIRST_RUN_SECONDS = 1440
MODULE_EXPECTED_CASES = 390
MODULE_MEAN_SOURCE = (
    "mean per-case JUnit time of previous module runs (cycle 0 and cycle 1)"
)
MODULE_FIRST_SOURCE = "first run: 1440 s observed in the 0049 stability runs"
RUN_FULL_LIMIT_SECONDS = 4500
RUN_LIMIT_SECONDS = 2700
RUN_ISOLATED_LIMIT_SECONDS = 900
RUN_MODULE = "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
RUN_FOCUSED = (
    "tied_epoch or checkpoint or recovery_point or time_branches or backup_seals "
    "or isolated_restore or coherent or incoherent or memory_branch"
)


def _text(value: object, field: str) -> str:
    _require(isinstance(value, str) and value, field)
    return str(value)


def _integer(value: object, field: str) -> int:
    _require(type(value) is int, field)
    return int(value) if type(value) is int else 0


def _strings(value: object, field: str) -> list[str]:
    _require(isinstance(value, list), field)
    assert isinstance(value, list)
    return [_text(item, field) for item in value]


def module_case_times(xmls: list[bytes]) -> Row:
    """Mean per-case JUnit time of the module runs, in the given order.

    Each capture must be a valid JUnit document. A case declared in several
    runs gets the mean of its declared times.
    """
    _require(isinstance(xmls, list) and xmls, "xmls")
    totals: dict[str, list[float]] = {}
    for xml in xmls:
        _require(isinstance(xml, bytes), "xml")
        root, _ = _junit(xml)
        for case in root.iter("testcase"):
            name = _text(case.get("name"), "case name")
            value = _finite(case.get("time", "0"))
            _require(value >= 0, "case time")
            totals.setdefault(name, []).append(value)
    return {name: sum(values) / len(values) for name, values in totals.items()}


def module_alignment(nodes: list[str], times: Row, now: float) -> Row:
    """Predict the start offset of the Helm case and the alignment delay.

    The Helm case must appear exactly once. Without previous times the first
    run offset (1440 s) is declared; otherwise the offset is the sum of the
    mean times of the cases before it plus 8 s. The delay waits for the
    predicted start to fall ``MODULE_TARGET_SECONDS`` after a tick.
    """
    _require(type(now) in (float, int) and math.isfinite(now), "now")
    _require(isinstance(times, dict), "times")
    _require(isinstance(nodes, list) and nodes, "nodes")
    names: list[str] = []
    for node in nodes:
        text = _text(node, "node")
        _require("::" in text, "node id")
        names.append(_text(text.split("::", 1)[1], "case name"))
    _require(names.count(MODULE_HELM_CASE) == 1, "helm case")
    position = names.index(MODULE_HELM_CASE)
    source = MODULE_FIRST_SOURCE
    predicted = float(MODULE_FIRST_RUN_SECONDS)
    if times:
        predicted = 8.0
        for name in names[:position]:
            value = times.get(name)
            if value is None or not _duration(value):
                raise ValueError("case time")
            predicted += value
        source = MODULE_MEAN_SOURCE
    delay = (MODULE_TARGET_SECONDS - (now + 20 + predicted)) % MODULE_TICK_SECONDS
    return {
        "delay_seconds": round(delay, 1),
        "helm_case_position": position,
        "predicted_helm_case_start_offset_seconds": round(predicted, 1),
        "prediction_source": source,
        "target_seconds_after_tick": MODULE_TARGET_SECONDS,
    }


def resource_residue(before: Row, after: Row) -> Row:
    """New Docker resources per kind: ``after`` minus ``before``, sorted."""
    _require(set(before) == set(after), "resource keys")
    residue: Row = {}
    for key in after:
        residue[key] = sorted(
            set(_strings(after[key], key)) - set(_strings(before[key], key))
        )
    return residue


def module_progress(
    label: str, exit_code: int, counts: Row, duration_seconds: float, residue: Row
) -> tuple[bool, bytes]:
    """The progress row of one module run and whether it qualifies.

    A run qualifies only with exit 0, the expected case count, no failures,
    errors or skips, and an empty residue.
    """
    _text(label, "label")
    _integer(exit_code, "exit")
    _require(
        isinstance(counts, dict)
        and set(counts) == {"tests", "failures", "errors", "skipped"},
        "counts",
    )
    assert isinstance(counts, dict)
    for key, value in counts.items():
        _integer(value, key)
    _require(_duration(duration_seconds), "duration")
    _require(isinstance(residue, dict), "residue")
    for key, value in residue.items():
        _strings(value, key)
    ok = (
        exit_code == 0
        and counts["tests"] == MODULE_EXPECTED_CASES
        and not any(counts[k] for k in ("failures", "errors", "skipped"))
        and not any(residue.values())
    )
    row: Row = {
        "counts": counts,
        "duration_seconds": round(duration_seconds, 1),
        "exit": exit_code,
        "label": label,
        "ok": ok,
        "residue": residue,
    }
    return ok, (json.dumps(row, sort_keys=True, allow_nan=False) + "\n").encode()


def modules_done(failed: list[str]) -> bytes:
    """The final module status line: PASS or the failed labels."""
    _require(isinstance(failed, list), "failed")
    labels = [_text(item, "label") for item in failed]
    if not labels:
        return b"PASS\n"
    return ("FAILED " + " ".join(labels) + "\n").encode()


def run_limit(label: str) -> int:
    """The wall-clock limit of one node run: full, isolated or ordinary."""
    text = _text(label, "label")
    if text == "full":
        return RUN_FULL_LIMIT_SECONDS
    if text.startswith("iso-"):
        return RUN_ISOLATED_LIMIT_SECONDS
    return RUN_LIMIT_SECONDS


def run_command(label: str, order: list[str] | None, out: str) -> list[str]:
    """The pytest command of one node run.

    ``out`` is the run directory; an order selects its node ids, otherwise the
    label selects the default selection. Probe labels load ``inject500``.
    """
    text = _text(label, "label")
    _require("/" not in text, "label")
    directory = _text(out, "out")
    _require(not directory.endswith("/"), "out")
    command = [
        "uv",
        "run",
        "--project",
        "ocor-runtime",
        "--frozen",
        "--extra",
        "test",
        "--extra",
        "lint",
        "pytest",
        "-v",
        "-ra",
        "-p",
        "no:cacheprovider",
        f"--basetemp={directory}/bt-{text}",
        f"--junitxml={directory}/{text}.xml",
    ]
    if text.startswith("probe-"):
        command[10:10] = ["-p", "inject500"]
    if order is not None:
        command += _strings(order, "order")
    elif text == "full":
        command.append("ocor-runtime/tests/")
    elif text == "reports":
        command += [f"reports/tests/test_{name}.py" for name in REPORT_TESTS]
    else:
        command.append(RUN_MODULE)
        if text.startswith("focused"):
            command += ["-k", RUN_FOCUSED]
    return command


def run_result(
    command: list[str],
    started_at: str,
    finished_at: str,
    duration_seconds: float,
    exit_code: int,
    watchdog_error: str | None,
    head_sha: str,
    xml: bytes | None,
) -> bytes:
    """Compose the canonical result document of one node run.

    Counts are read from the JUnit capture when one exists. Types and ranges
    are checked before composition; nothing is inferred.
    """
    _require(isinstance(command, list), "command")
    for item in command:
        _text(item, "command")
    _text(started_at, "started_at")
    _text(finished_at, "finished_at")
    _require(_duration(duration_seconds), "duration")
    _integer(exit_code, "exit")
    _require(
        watchdog_error is None
        or (isinstance(watchdog_error, str) and watchdog_error),
        "watchdog",
    )
    _require(_oid(head_sha), "head")
    result: Row = {
        "command": command,
        "duration_seconds": duration_seconds,
        "exit_code": exit_code,
        "finished_at": finished_at,
        "head_sha": head_sha,
        "started_at": started_at,
        "watchdog_error": watchdog_error,
    }
    if xml is not None:
        _require(isinstance(xml, bytes), "xml")
        result["counts"] = _counts(xml)
    return _encode(result)


RAW_FIELDS = ("label", "command", "exit_code", "sha256", "output")


def redact(data: bytes, secrets: Mapping[str, str]) -> tuple[bytes, Row]:
    """Replace given secret values and the PostgreSQL DSN password.

    Values are replaced longest first, then by name. The DSN substitution is
    not counted, as in the historical builder. Not idempotent on text that was
    already redacted: a placeholder may itself look like a DSN.
    """
    _require(type(data) is bytes, "raw data")
    _require(isinstance(secrets, Mapping), "secrets")
    values: list[tuple[str, str]] = []
    for name, value in secrets.items():
        _require(
            isinstance(name, str)
            and name
            and isinstance(value, str)
            and value,
            "secret",
        )
        values.append((name, value))
    _require(len({value for _, value in values}) == len(values), "duplicate secret")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("raw UTF-8") from exc
    counts: dict[str, int] = {}
    for name, value in sorted(values, key=lambda item: (-len(item[1]), item[0])):
        count = text.count(value)
        if count:
            counts[name] = count
            text = text.replace(value, f"<redacted:{name}>")
    text = re.sub(
        r"postgresql://ocor:[^@\s]+@",
        "postgresql://ocor:<redacted:dsn-password>@",
        text,
    )
    return text.encode("utf-8"), dict(sorted(counts.items()))


def raw_entry(
    label: str, command: str, exit_code: int, data: bytes, secrets: Mapping[str, str]
) -> Row:
    """Compose one raw JSONL row from captured, not yet redacted output."""
    _require(isinstance(label, str) and label, "raw label")
    _require(isinstance(command, str) and command, "raw command")
    _require(type(exit_code) is int, "raw exit code")
    output, _ = redact(data, secrets)
    return {
        "label": label,
        "command": command,
        "exit_code": exit_code,
        "sha256": _sha(output),
        "output": output.decode("utf-8"),
    }


def _raw_row(row: object) -> Row:
    if not isinstance(row, dict) or set(row) != set(RAW_FIELDS):
        raise ValueError("raw fields")
    label, command, exit_code, digest, output = (row[k] for k in RAW_FIELDS)
    if not isinstance(label, str) or not label:
        raise ValueError("raw label")
    if not isinstance(command, str) or not command:
        raise ValueError("raw command")
    if type(exit_code) is not int:
        raise ValueError("raw exit code")
    if not isinstance(digest, str) or re.fullmatch("[0-9a-f]{64}", digest) is None:
        raise ValueError("raw digest")
    if not isinstance(output, str):
        raise ValueError("raw output")
    try:
        encoded = output.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("raw output") from exc
    if _sha(encoded) != digest:
        raise ValueError("raw digest")
    result: Row = {k: row[k] for k in RAW_FIELDS}
    return result


def raw_document(entries: list[Row]) -> bytes:
    """Serialise validated raw rows as the archived canonical JSONL document."""
    _require(isinstance(entries, list) and entries, "raw entries")
    rows = [_raw_row(row) for row in entries]
    _require(len({row["label"] for row in rows}) == len(rows), "raw duplicate label")
    lines = []
    for row in rows:
        try:
            lines.append(
                json.dumps(row, sort_keys=True, ensure_ascii=False).encode("utf-8")
            )
        except UnicodeEncodeError as exc:
            raise ValueError("raw output") from exc
    return b"\n".join(lines) + b"\n"


def raw_entries(document: bytes) -> list[Row]:
    """Parse a canonical raw JSONL document back into validated rows."""
    _require(type(document) is bytes and document.endswith(b"\n"), "raw document")
    rows = []
    for line in document.split(b"\n")[:-1]:
        _require(line, "raw line")
        try:
            text = line.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("raw UTF-8") from exc
        row = _json(text)
        _require(isinstance(row, dict), "raw row")
        rows.append(_raw_row(row))
    _require(raw_document(rows) == document, "raw document not canonical")
    return rows


def requirement_results(
    sealed: list[Row], per_function: dict[str, int]
) -> list[Row]:
    """Project requirement results of a record from per-function JUnit counts."""
    _require(isinstance(sealed, list) and sealed, "requirement results")
    _require(isinstance(per_function, dict) and per_function, "per-function counts")
    for name, count in per_function.items():
        _require(
            isinstance(name, str) and name and type(count) is int and count >= 0,
            "per-function counts",
        )
    results = []
    names = set()
    for entry in sealed:
        _require(isinstance(entry, dict), "requirement entry")
        command = entry.get("command")
        if not (isinstance(command, str) and command.endswith(")") and "(" in command):
            raise ValueError("requirement command")
        name = command.rsplit("(", 1)[1].rstrip(")")
        if not name or name in names:
            raise ValueError("requirement name")
        names.add(name)
        passed = per_function.get(name)
        if passed is None or type(passed) is bool or passed <= 0:
            raise ValueError("requirement count")
        results.append(
            {
                **entry,
                "result": {
                    "passed": passed,
                    "failed": 0,
                    "skipped": 0,
                    "not_executed": 0,
                },
                "status": "PASS",
            }
        )
    return results


COMMON_FIELDS = (
    "change_set",
    "claims",
    "commit",
    "created_at",
    "environment",
    "full_regression",
    "independent_verification",
    "inputs_tree_definition",
    "raw_output_format",
    "raw_output_redactions",
    "raw_output_sha256",
    "roles",
    "schema_version",
)
_DIGEST = re.compile("[0-9a-f]{64}")
_MARKER_GREEN = (
    "le dipendenze sono coperte dalle esecuzioni isolate dei 119 casi e dai 5 run "
    "del modulo sul candidato finale"
)
_MARKER_REASON = (
    "OCOR-DEV-REM-0019 modifica {path}, input del record sigillato di "
    "OCOR-DEV-0049; il record sigillato, il suo raw e il verdetto restano storici "
    "e invariati"
)


def _digest(value: object) -> bool:
    return isinstance(value, str) and _DIGEST.fullmatch(value) is not None


def _path(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and not value.startswith("/")
        and all(part not in ("", ".", "..") for part in value.split("/"))
    )


def _row(value: object, field: str) -> Row:
    if not isinstance(value, dict) or not all(
        isinstance(key, str) for key in value
    ):
        raise ValueError(field)
    return {key: value[key] for key in value}


def _mapping(value: object, field: str) -> Row:
    row = _row(value, field)
    if not row:
        raise ValueError(field)
    return row


def _texts(value: object, field: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(field)
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError(field)
        result.append(item)
    return result


def _command(value: object) -> Row:
    row = _row(value, "command")
    status, exit_code = row.get("status"), row.get("exit_code")
    if status not in ("PASS", "FAIL") or type(exit_code) is not int:
        raise ValueError("command")
    if (exit_code == 0) != (status == "PASS"):
        raise ValueError("command outcome")
    return row


def _command_list(value: object, field: str) -> list[Row]:
    if not isinstance(value, list):
        raise ValueError(field)
    return [_command(row) for row in value]


def _repair(value: object) -> Row:
    row = _row(value, "repair")
    cycle = row.get("repair_cycle")
    if type(cycle) is not int or cycle < 1:
        raise ValueError("repair cycle")
    if not isinstance(row.get("fix"), dict) or not row["fix"]:
        raise ValueError("repair fix")
    return row


def _requirement(value: object) -> Row:
    row = _row(value, "requirement entry")
    result = row.get("result")
    if row.get("status") != "PASS" or not isinstance(result, dict):
        raise ValueError("requirement")
    passed = result.get("passed")
    if type(passed) is not int or passed <= 0:
        raise ValueError("passed")
    if not all(_zero(result.get(key)) for key in ("failed", "skipped", "not_executed")):
        raise ValueError("requirement counts")
    return row


def _common(common: Row) -> Row:
    _require(isinstance(common, dict), "common")
    _require(set(common) == set(COMMON_FIELDS), "common fields")
    _require(common["schema_version"] == "1.0", "schema version")
    _require(_oid(common["commit"]), "commit")
    _require(_digest(common["raw_output_sha256"]), "raw digest")
    for field in ("created_at", "inputs_tree_definition", "raw_output_format"):
        _require(isinstance(common[field], str) and common[field], field)
    for field in ("change_set", "environment", "full_regression", "independent_verification", "roles"):
        _require(isinstance(common[field], dict), field)
    redactions = common["raw_output_redactions"]
    _require(isinstance(redactions, dict), "raw redactions")
    for name, count in redactions.items():
        _require(isinstance(name, str) and name, "redaction name")
        _require(type(count) is int and count >= 0, "redaction count")
    return {field: common[field] for field in COMMON_FIELDS}


def record_common(
    raw: bytes,
    *,
    created_at: str,
    commit: str,
    claims: Mapping[str, object],
    roles: Mapping[str, object],
    change_set: Row,
    inputs_tree_definition: str,
    full_regression: Row,
    raw_output_format: str,
    raw_output_redactions: Mapping[str, int],
    independent_verification: Row,
    environment: Row,
) -> Row:
    """Compose the thirteen fields shared by the two marker-cycle records."""
    _require(type(raw) is bytes, "raw")
    _require(isinstance(created_at, str) and created_at, "created_at")
    _require(_oid(commit), "commit")
    _require(isinstance(claims, dict) and claims, "claims")
    for value in claims.values():
        _require(
            (isinstance(value, str) and value) or type(value) is int, "claim value"
        )
    _require(isinstance(roles, dict) and roles, "roles")
    for role, value in roles.items():
        _require(isinstance(role, str) and role, "role name")
        _require(isinstance(value, str) and value, "role value")
    _require(isinstance(raw_output_redactions, dict), "raw redactions")
    redactions = dict(raw_output_redactions)
    for name, count in redactions.items():
        _require(isinstance(name, str) and name, "redaction name")
        _require(type(count) is int and count >= 0, "redaction count")
    _require(isinstance(inputs_tree_definition, str) and inputs_tree_definition, "tree definition")
    _require(isinstance(raw_output_format, str) and raw_output_format, "raw format")
    verification = _mapping(independent_verification, "independent verification")
    _require(isinstance(verification.get("status"), str) and verification["status"], "verification status")
    _require(isinstance(verification.get("verifier"), str) and verification["verifier"], "verifier")
    return {
        "change_set": _mapping(change_set, "change set"),
        "claims": dict(claims),
        "commit": commit,
        "created_at": created_at,
        "environment": _mapping(environment, "environment"),
        "full_regression": _mapping(full_regression, "full regression"),
        "independent_verification": verification,
        "inputs_tree_definition": inputs_tree_definition,
        "raw_output_format": raw_output_format,
        "raw_output_redactions": dict(sorted(redactions.items())),
        "raw_output_sha256": _sha(raw),
        "roles": dict(roles),
        "schema_version": "1.0",
    }


def marker_requalified_record(
    common: Row,
    *,
    sealed: bytes,
    sealed_path: str,
    sealed_base: str,
    sealed_go: str,
    old_requalification: bytes,
    old_requalification_path: str,
    repair: Row,
    test_path: str,
    inputs: Row,
    module_commands: list[Row],
    isolated_command: Row,
    assertion_command: Row,
    full_command: Row,
    gate_commands: list[Row],
    requirement_results: list[Row],
    prior_attempts: list[Row],
    residual_risks: list[str],
    rollback_procedure_verified: str,
    reproducible_check: Row,
) -> Row:
    """Compose the 0049 requalification record of the marker cycle."""
    base = _common(common)
    _require(type(sealed) is bytes and type(old_requalification) is bytes, "records")
    sealed_row = _object(sealed)
    _require("record_id" not in sealed_row, "sealed record id")
    old = _object(old_requalification)
    old_id = old.get("record_id")
    _require(isinstance(old_id, str) and old_id, "old record id")
    _require(isinstance(sealed_path, str) and sealed_path, "sealed path")
    _require(isinstance(old_requalification_path, str) and old_requalification_path, "old path")
    _require(_oid(sealed_base), "sealed base")
    _require(
        isinstance(sealed_go, str)
        and re.fullmatch("OCOR-DEV-0049-[0-9a-f]{7}", sealed_go) is not None,
        "sealed GO",
    )
    repair_row = _repair(repair)
    _require(_path(test_path), "test path")
    previous = _mapping(sealed_row.get("inputs"), "sealed inputs")
    for path, digest in previous.items():
        _require(
            _path(path) and (_oid(digest) if path == "inputs_tree" else _digest(digest)),
            "previous input",
        )
    _require(isinstance(inputs, dict) and set(inputs) == set(previous), "input keys")
    for path, digest in inputs.items():
        _require(
            _path(path) and (_oid(digest) if path == "inputs_tree" else _digest(digest)),
            "input",
        )
    _require(test_path in previous, "test path input")
    _require(inputs["inputs_tree"] == previous.get("inputs_tree"), "inputs tree")
    changed = sorted(
        path
        for path in previous
        if path != "inputs_tree" and inputs[path] != previous[path]
    )
    _require(changed == [test_path], "changed inputs")
    sealed_residual = _texts(sealed_row.get("residual_risks"), "sealed residual risks")
    marker_residual = _texts(residual_risks, "residual risks")
    _require(len(marker_residual) >= 5, "residual risks")
    not_claimed = _texts(sealed_row.get("not_claimed"), "not claimed")
    _require(isinstance(rollback_procedure_verified, str) and rollback_procedure_verified, "rollback")
    results = [_requirement(row) for row in requirement_results] if isinstance(requirement_results, list) else []
    _require(results, "requirement results")
    if not isinstance(prior_attempts, list):
        raise ValueError("prior attempts")
    attempts = [_row(row, "prior attempt") for row in prior_attempts]
    commands = [
        *_command_list(module_commands, "module commands"),
        _command(isolated_command),
        _command(assertion_command),
        _command(full_command),
        *_command_list(gate_commands, "gate commands"),
    ]
    return {
        **base,
        "record_id": f"OCOR-DEV-0049-requalified-rem0019-r1-marker-{base['commit'][:12]}",
        "task_id": "OCOR-DEV-0049",
        "status": "CANDIDATE_AWAITING_INDEPENDENT_VERIFICATION",
        "result": "PASS",
        "repair_cycle": repair_row["repair_cycle"],
        "repair": repair_row,
        "supersedes": (
            f"{sealed_path}@sha256:{_sha(sealed)} (sigillato in {sealed_base}, GO "
            f"{sealed_go}; nessun record_id); {old_requalification_path}@sha256:"
            f"{_sha(old_requalification)} ({old_id}, candidato del ciclo 0 non "
            "sigillato, NO_GO)"
        ),
        "requalification": {
            "reason": _MARKER_REASON.format(path=test_path),
            "previous_inputs": dict(previous),
            "changed_inputs": changed,
        },
        "inputs": dict(inputs),
        "commands": commands,
        "requirement_results": results,
        "prior_attempts": [dict(row) for row in attempts],
        "not_claimed": not_claimed,
        "residual_risks": [*sealed_residual, *marker_residual[:5]],
        "rollback_procedure_verified": rollback_procedure_verified,
        "reproducible_check": _mapping(reproducible_check, "reproducible check"),
    }


def marker_rem_record(
    common: Row,
    *,
    old_rem: bytes,
    repair: Row,
    red_groups: list[Row],
    vf001: Row,
    marker_tdd: Row,
    design: Row,
    independence: Row,
    test_path: str,
    test_sha256: str,
    inputs_tree: str,
    module_commands: list[Row],
    isolated_command: Row,
    assertion_command: Row,
    full_command: Row,
    gate_commands: list[Row],
    requalifications: list[Row],
    normative_interpretation: str,
    residual_risks: list[str],
    findings_scope: str,
    rollback_procedure_verified: str,
    reproducible_check: Row,
) -> Row:
    """Compose the REM-0019 marker-cycle record."""
    base = _common(common)
    _require(type(old_rem) is bytes, "old record")
    old = _object(old_rem)
    old_id = old.get("record_id")
    _require(isinstance(old_id, str) and old_id, "old record id")
    origin = old.get("origin_finding")
    if not isinstance(origin, (str, dict)) or not origin:
        raise ValueError("origin finding")
    tdd = _mapping(old.get("tdd"), "old tdd")
    old_red = _mapping(tdd.get("RED"), "old RED")
    old_normative = _texts(old.get("normative_interpretations"), "old interpretations")
    repair_row = _repair(repair)
    _require(_path(test_path), "test path")
    _require(_digest(test_sha256), "test digest")
    _require(_oid(inputs_tree), "inputs tree")
    _require(isinstance(red_groups, list) and all(isinstance(g, dict) for g in red_groups), "RED groups")
    _require(isinstance(vf001, dict), "VF-001")
    _require(isinstance(marker_tdd, dict), "marker TDD")
    _require(isinstance(normative_interpretation, str) and normative_interpretation, "interpretation")
    risks = _texts(residual_risks, "residual risks")
    _require(isinstance(findings_scope, str) and findings_scope, "findings scope")
    _require(isinstance(rollback_procedure_verified, str) and rollback_procedure_verified, "rollback")
    _require(isinstance(requalifications, list) and all(isinstance(r, dict) for r in requalifications), "requalifications")
    commands = [
        *_command_list(module_commands, "module commands"),
        _command(isolated_command),
        _command(assertion_command),
        _command(full_command),
        *_command_list(gate_commands, "gate commands"),
    ]
    return {
        **base,
        "record_id": f"OCOR-DEV-REM-0019-r1-marker-{base['commit'][:12]}",
        "task_id": "OCOR-DEV-REM-0019",
        "status": "CANDIDATE_AWAITING_INDEPENDENT_VERIFICATION",
        "result": "PASS",
        "repair_cycle": repair_row["repair_cycle"],
        "repair": repair_row,
        "supersedes": (
            "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json"
            f"@sha256:{_sha(old_rem)} ({old_id}, candidato del ciclo 0 non "
            "sigillato, NO_GO)"
        ),
        "origin_finding": copy.deepcopy(origin),
        "findings_scope": findings_scope,
        "inputs": {test_path: test_sha256, "inputs_tree": inputs_tree},
        "design": _mapping(design, "design"),
        "independence": _mapping(independence, "independence"),
        "tdd": {
            "RED": {**old_red, "groups": [dict(g) for g in red_groups]},
            "GREEN": _MARKER_GREEN,
            "REFACTOR": "nessuno oltre la correzione",
            "VF-001": dict(vf001),
            "BACKUP-CIPHERTEXT-MARKER": dict(marker_tdd),
        },
        "commands": commands,
        "requalifications": [dict(r) for r in requalifications],
        "normative_interpretations": [*old_normative, normative_interpretation],
        "residual_risks": risks,
        "rollback_procedure_verified": rollback_procedure_verified,
        "reproducible_check": _mapping(reproducible_check, "reproducible check"),
    }


def redirect_manifest(
    manifest: Row, *, json_name: str, json_data: bytes, raw_data: bytes
) -> Row:
    """Redirect the 0049 evidence entries of a G4 manifest to a new pair.

    Unlike the historical script, which overwrote every entry of the task, this
    port refuses an ambiguous manifest: exactly one artifact per task id.
    """
    _require(isinstance(manifest, dict), "manifest")
    _require(
        _path(json_name)
        and "/" not in json_name
        and json_name.endswith(".json")
        and len(json_name) > len(".json"),
        "json name",
    )
    _require(type(json_data) is bytes and type(raw_data) is bytes, "data")
    _object(json_data)
    raw_name = json_name[: -len(".json")] + ".log"
    artifacts = manifest.get("artifacts")
    results = manifest.get("requirement_results")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("artifacts")
    if not isinstance(results, list) or not results:
        raise ValueError("requirement results")
    for entry in artifacts:
        _require(isinstance(entry, dict), "artifact")
        _require(isinstance(entry.get("task_id"), str) and entry["task_id"], "artifact task")
        _require(_path(entry.get("path")), "artifact path")
        _require(_digest(entry.get("sha256")), "artifact digest")
    for entry in results:
        _require(isinstance(entry, dict), "requirement result")
        _require(isinstance(entry.get("task_id"), str) and entry["task_id"], "result task")
        _require(isinstance(entry.get("evidence_path"), str), "evidence path")
        _require(isinstance(entry.get("raw_output_path"), str), "raw path")
    for task in ("OCOR-DEV-0049", "OCOR-DEV-0049-RAW"):
        _require(sum(1 for e in artifacts if e["task_id"] == task) == 1, task)
    _require(
        sum(1 for e in results if e["task_id"] == "OCOR-DEV-0049") >= 1,
        "requalification results",
    )
    updated = copy.deepcopy(manifest)
    for entry in updated["artifacts"]:
        if entry["task_id"] == "OCOR-DEV-0049":
            entry.update(path=json_name, sha256=_sha(json_data))
        elif entry["task_id"] == "OCOR-DEV-0049-RAW":
            entry.update(path=raw_name, sha256=_sha(raw_data))
    for entry in updated["requirement_results"]:
        if entry["task_id"] == "OCOR-DEV-0049":
            entry.update(evidence_path=json_name, raw_output_path=raw_name)
    return updated


def _timestamp(value: object, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError(field)
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(field) from exc
    if parsed.tzinfo is None:
        raise ValueError(field)
    return parsed


def _junit_counts(value: object) -> Row:
    row = _mapping(value, "JUnit counts")
    if set(row) != {"tests", "errors", "failures", "skipped"}:
        raise ValueError("JUnit counts")
    for count in row.values():
        if type(count) is not int or count < 0:
            raise ValueError("JUnit counts")
    return row


def _words(value: object, field: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise ValueError(field)
    for word in value:
        if not isinstance(word, str) or not word:
            raise ValueError(field)
    return list(value)


def full_regression(
    *,
    metadata_raw: bytes,
    attempt_raw: bytes,
    full_log: bytes,
    junit_xml: bytes,
    artifacts: Mapping[str, bytes],
    reports_raw: bytes,
    reports_logs: Mapping[str, bytes],
) -> Row:
    """Compose the full-regression block of the marker record.

    The caller supplies the already acquired artefacts: the archived metadata
    and attempt documents, the full-run log and JUnit XML, the captured
    artefacts by label, the qualification reports document and the logs of its
    commands. The block is derived and cross-checked; nothing is read here.
    """
    _require(type(metadata_raw) is bytes, "metadata")
    _require(type(attempt_raw) is bytes, "attempt")
    _require(type(full_log) is bytes and full_log, "full log")
    _require(type(junit_xml) is bytes, "JUnit")
    _require(type(reports_raw) is bytes, "reports")
    metadata = _object(metadata_raw)
    attempt = _object(attempt_raw)
    command_line = _words(metadata.get("command"), "command")
    head = metadata.get("head_sha")
    _require(_oid(head), "head")
    _require(attempt.get("head_sha") == head, "attempt head")
    _require(_zero(metadata.get("exit_code")), "exit")
    _require(_duration(metadata.get("duration_seconds")), "duration")
    started = _timestamp(metadata.get("started_at"), "started_at")
    finished = _timestamp(metadata.get("finished_at"), "finished_at")
    _require(started <= finished, "timestamps")
    counts = _junit_counts(metadata.get("counts"))
    _require(counts["tests"] > 0, "test count")
    _require(
        counts["errors"] == counts["failures"] == counts["skipped"] == 0, "counts"
    )
    union = _mapping(attempt.get("union"), "collection union")
    size = union.get("collected")
    _require(
        type(size) is int and size > 0 and union.get("executed") == size,
        "collection union",
    )
    for field in ("missing", "unexpected", "duplicated"):
        _require(union.get(field) == [], field)
    resources = _mapping(attempt.get("resources"), "resources")
    _require(resources.get("status") == "PASS", "resources status")
    new = _mapping(resources.get("new_resources"), "new resources")
    _require(set(new) == {"containers", "networks", "volumes"}, "new resources")
    _require(all(value == [] for value in new.values()), "new resources")
    valid = attempt.get("valid_attempt")
    if not isinstance(valid, str) or re.fullmatch("attempt-[1-9][0-9]*", valid) is None:
        raise ValueError("valid attempt")
    _, totals = _junit(junit_xml)
    _require(
        totals["errors"] == totals["failures"] == totals["skipped"] == 0
        and totals["tests"] == size == counts["tests"],
        "JUnit totals",
    )
    _require(
        not isinstance(artifacts, (str, bytes))
        and isinstance(artifacts, Mapping)
        and artifacts,
        "artifacts",
    )
    digests = {}
    for name, data in artifacts.items():
        _require(isinstance(name, str) and name, "artifact name")
        _require(type(data) is bytes, "artifact data")
        digests[name] = _sha(data)
    reports = _object(reports_raw)
    _require(reports.get("status") == "PASS", "reports status")
    _require(_oid(reports.get("head_sha")), "reports head")
    _texts(reports.get("generated_reports_restored"), "restored reports")
    results = reports.get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("reports results")
    _require(
        not isinstance(reports_logs, (str, bytes)) and isinstance(reports_logs, Mapping),
        "reports logs",
    )
    labels: list[str] = []
    for row in results:
        entry = _row(row, "report result")
        label = entry.get("label")
        if not isinstance(label, str) or not label:
            raise ValueError("report label")
        labels.append(label)
        _require(_zero(entry.get("exit_code")), "report exit")
        _require(_duration(entry.get("duration_seconds")), "report duration")
        _words(entry.get("command"), "report command")
        _require(isinstance(entry.get("log"), str) and entry["log"], "report log")
        _require(_digest(entry.get("raw_sha256")), "report digest")
    _require(len(set(labels)) == len(labels), "report labels")
    _require(set(reports_logs) == set(labels), "report logs")
    for label in labels:
        _require(type(reports_logs[label]) is bytes, "report log data")
        _require(
            _sha(reports_logs[label])
            == next(r["raw_sha256"] for r in results if r["label"] == label),
            "report log digest",
        )
    return {
        "artifacts": dict(sorted(digests.items())),
        "collection_union": dict(union),
        "command": {
            "command": " ".join(command_line),
            "duration_seconds": metadata["duration_seconds"],
            "exit_code": 0,
            "finished_at": metadata["finished_at"],
            "head_sha": head,
            "junit_sha256": _sha(junit_xml),
            "label": "full-runtime",
            "metadata_sha256": _sha(metadata_raw),
            "raw_sha256": _sha(full_log),
            "result": {
                "failed": totals["failures"],
                "not_executed": totals["errors"],
                "passed": totals["tests"]
                - totals["errors"]
                - totals["failures"]
                - totals["skipped"],
                "skipped": totals["skipped"],
            },
            "started_at": metadata["started_at"],
            "status": "PASS",
            "valid_attempt": int(valid.split("-", 1)[1]),
        },
        "reports_acceptance": reports,
        "resource_audit": dict(resources),
    }


_DESCRIPTOR_FIELDS = ("label", "order", "repair_cycle", "status", "diagnosis", "extras")


def _attempt_extra(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError("attempt extra")
    key, name, what = value
    for item in (key, name, what):
        if not isinstance(item, str) or not item:
            raise ValueError("attempt extra")
    return [key, name, what]


def _attempt_descriptor(value: object, cycle: int | None) -> Row:
    row = _row(value, "attempt descriptor")
    if set(row) != set(_DESCRIPTOR_FIELDS):
        raise ValueError("attempt descriptor")
    for field in ("label", "order", "status", "diagnosis"):
        if not isinstance(row[field], str) or not row[field]:
            raise ValueError("attempt descriptor")
    repair_cycle = row["repair_cycle"]
    if type(repair_cycle) is not int or repair_cycle < 0:
        raise ValueError("attempt cycle")
    if cycle is not None and repair_cycle != cycle:
        raise ValueError("attempt cycle")
    extras = row["extras"]
    if not isinstance(extras, list):
        raise ValueError("attempt extras")
    return {**row, "extras": [_attempt_extra(extra) for extra in extras]}


def attempt_descriptors(
    fixed: list[Row], marker_entries: list[str], diagnoses: Mapping[str, Row]
) -> list[Row]:
    """Merge the fixed attempt descriptors with the diagnosed marker attempts.

    ``marker_entries`` are the names found in the attempts directory: the
    diagnosis documents and the alignment/residue side files are skipped, as
    the historical builder did. Every remaining name needs a diagnosis with
    order, status, diagnosis and optional extras; the merged attempt is a
    cycle-1 descriptor.
    """
    _require(isinstance(fixed, list) and fixed, "attempt descriptors")
    _require(isinstance(marker_entries, list), "marker entries")
    _require(isinstance(diagnoses, Mapping), "attempt diagnoses")
    rows = [_attempt_descriptor(descriptor, None) for descriptor in fixed]
    for name in marker_entries:
        _require(
            isinstance(name, str) and name.endswith(".json"), "marker entry"
        )
    for name in sorted(marker_entries):
        stem = name.removesuffix(".json")
        if name.endswith(".diagnosis.json") or stem.endswith(
            ("-alignment", "-residue")
        ):
            continue
        meta = diagnoses.get(stem)
        if meta is None:
            raise ValueError("undiagnosed attempt")
        meta = _row(meta, "attempt diagnosis")
        if not set(meta) <= {"order", "status", "diagnosis", "extras"}:
            raise ValueError("attempt diagnosis")
        rows.append(
            _attempt_descriptor(
                {
                    "label": stem,
                    "order": meta.get("order"),
                    "repair_cycle": 1,
                    "status": meta.get("status"),
                    "diagnosis": meta.get("diagnosis"),
                    "extras": meta.get("extras", []),
                },
                1,
            )
        )
    labels = [row["label"] for row in rows]
    _require(len(set(labels)) == len(labels), "attempt label")
    return rows


def attempts_projection(
    descriptors: list[Row],
    captures: Mapping[str, Mapping[str, bytes]],
    secrets: Mapping[str, str],
) -> list[Row]:
    """Project the non-qualifying attempts of the marker record.

    Each descriptor names one attempt; ``captures`` maps its label to the
    already acquired bytes: ``result`` (the run-nodes result document),
    ``log``, optionally ``junit``, and one entry per extra named by the
    descriptor. Digests come from :func:`raw_entry` on those bytes; nothing is
    read or executed here.
    """
    _require(isinstance(descriptors, list) and descriptors, "attempt descriptors")
    _require(isinstance(captures, Mapping) and captures, "attempt captures")
    rows = []
    labels = set()
    for value in descriptors:
        descriptor = _attempt_descriptor(value, None)
        label = descriptor["label"]
        if label in labels:
            raise ValueError("attempt label")
        labels.add(label)
        captured = captures.get(label)
        if not isinstance(captured, Mapping):
            raise ValueError("attempt captures")
        result_raw, log = captured.get("result"), captured.get("log")
        if type(result_raw) is not bytes or type(log) is not bytes:
            raise ValueError("attempt capture")
        result = _object(result_raw)
        command = _words(result.get("command"), "command")
        exit_code = result.get("exit_code")
        if type(exit_code) is not int:
            raise ValueError("exit code")
        if not _duration(result.get("duration_seconds")):
            raise ValueError("duration")
        watchdog = result.get("watchdog_error")
        if watchdog is not None and not isinstance(watchdog, str):
            raise ValueError("watchdog")
        xml = captured.get("junit")
        counts: Row = {}
        failing: list[str] = []
        if xml is not None:
            if type(xml) is not bytes:
                raise ValueError("attempt JUnit")
            root, totals = _junit(xml)
            counts = {
                "passed": totals["tests"]
                - totals["failures"]
                - totals["errors"]
                - totals["skipped"],
                "failed": totals["failures"] + totals["errors"],
                "skipped": totals["skipped"],
                "not_executed": 0,
            }
            for case in root.iter("testcase"):
                if any(child.tag in ("failure", "error") for child in case):
                    name = case.get("name")
                    if not name:
                        raise ValueError("case name")
                    failing.append(name)
        entry: Row = {
            "label": label,
            "order": descriptor["order"],
            "repair_cycle": descriptor["repair_cycle"],
            "status": descriptor["status"],
            "exit_code": exit_code,
            "result": counts,
            "duration_seconds": round(result["duration_seconds"], 1),
            "watchdog_error": watchdog,
            "failing_cases": failing,
            "diagnosis": descriptor["diagnosis"],
            "raw_sha256": raw_entry(
                label,
                "non-qualifying attempt: " + " ".join(command[:13]),
                exit_code,
                log,
                secrets,
            )["sha256"],
        }
        if xml is not None:
            entry["junit_sha256"] = raw_entry(
                f"{label}-junit",
                "captured artifact: JUnit XML of the non-qualifying attempt",
                0,
                xml,
                secrets,
            )["sha256"]
        for key, name, what in descriptor["extras"]:
            data = captured.get(name)
            if type(data) is not bytes:
                raise ValueError("attempt extra capture")
            entry[f"{key.replace('-', '_')}_sha256"] = raw_entry(
                f"{label}-{key}", f"captured artifact: {what}", 0, data, secrets
            )["sha256"]
        rows.append(entry)
    return rows


GATE_ROLE = (
    "staging component precheck; final-head gate acceptance is separately "
    "hash-bound in verify_request.qualification_acceptance"
)

PREPARATION_STEPS = ("presync", "reset", "bootstrap-ci", "sync", "health")


def gate_commands(gates: list[Row], logs: Mapping[str, bytes]) -> list[Row]:
    """Project the gate command entries captured in the marker raw document.

    ``gates`` are the already acquired gate descriptors (label, command,
    exit code, log name and an optional note) and ``logs`` maps each log name
    to its already redacted bytes. Every gate must have passed; digests are
    computed from the supplied bytes. Nothing is executed here.
    """
    _require(isinstance(gates, list) and gates, "gates")
    _require(isinstance(logs, Mapping), "gate logs")
    rows = []
    labels: set[str] = set()
    log_names: set[str] = set()
    for value in gates:
        gate = _row(value, "gate")
        if not set(gate) <= {"label", "command", "exit_code", "log", "note"}:
            raise ValueError("gate")
        label = gate.get("label")
        if not isinstance(label, str) or not label or label in labels:
            raise ValueError("gate label")
        labels.add(label)
        command = gate.get("command")
        if not isinstance(command, str) or not command:
            raise ValueError("gate command")
        exit_code = gate.get("exit_code")
        if type(exit_code) is not int:
            raise ValueError("gate exit")
        _require(exit_code == 0, "gate exit")
        log_name = gate.get("log")
        if not isinstance(log_name, str) or not log_name:
            raise ValueError("gate log")
        log_names.add(log_name)
        data = logs.get(log_name)
        if type(data) is not bytes:
            raise ValueError("gate log data")
        entry: Row = {
            "label": f"gate-{label}",
            "command": command,
            "exit_code": exit_code,
            "raw_sha256": _sha(data),
            "status": "PASS",
            "qualification_role": GATE_ROLE,
        }
        if "note" in gate:
            note = gate["note"]
            if not isinstance(note, str) or not note:
                raise ValueError("gate note")
            entry["note"] = note
        rows.append(entry)
    _require(set(logs) == log_names, "gate logs")
    return rows


GATE_FIELDS = ("label", "command", "exit_code", "log", "note")


def gate_result(
    label: str, command: list[str], exit_code: int, log: str, note: str | None = None
) -> Row:
    """Project one executed gate to its result row.

    ``label`` names the gate, ``command`` is its word list, ``exit_code`` its
    observed code and ``log`` the captured log name; ``note`` is optional and,
    when given, must be a non-empty string. The command words are joined as the
    historical document did. Nothing is executed here.
    """
    if not isinstance(label, str) or not label:
        raise ValueError("gate label")
    words = _words(command, "gate command")
    if type(exit_code) is not int:
        raise ValueError("gate exit")
    if not isinstance(log, str) or not log:
        raise ValueError("gate log")
    row: Row = {
        "label": label,
        "command": " ".join(words),
        "exit_code": exit_code,
        "log": log,
    }
    if note is not None:
        if not isinstance(note, str) or not note:
            raise ValueError("gate note")
        row["note"] = note
    return row


def gates_document(
    head: str, base: str, gates: list[Row], porcelain_before: str, porcelain_after: str
) -> bytes:
    """Compose the historical gates JSON document from acquired gate rows.

    ``gates`` are result rows already projected from executed commands, with
    unique labels; the two porcelain strings are the observed worktree
    statuses before restoring generated files and after it. Nothing is
    executed or read here.
    """
    if not _oid(head) or not _oid(base):
        raise ValueError("head or base")
    if not isinstance(gates, list) or not gates:
        raise ValueError("gates")
    if not isinstance(porcelain_before, str) or not isinstance(porcelain_after, str):
        raise ValueError("porcelain")
    rows = []
    labels: set[str] = set()
    for value in gates:
        row = _row(value, "gate")
        if not set(row) <= set(GATE_FIELDS):
            raise ValueError("gate")
        label = row.get("label")
        if not isinstance(label, str) or not label or label in labels:
            raise ValueError("gate label")
        labels.add(label)
        command = row.get("command")
        if not isinstance(command, str) or not command:
            raise ValueError("gate command")
        if type(row.get("exit_code")) is not int:
            raise ValueError("gate exit")
        log = row.get("log")
        if not isinstance(log, str) or not log:
            raise ValueError("gate log")
        if "note" in row and (not isinstance(row["note"], str) or not row["note"]):
            raise ValueError("gate note")
        rows.append(dict(row))
    return _encode(
        {
            "head_sha": head,
            "base_sha": base,
            "gates": rows,
            "porcelain_before_restore": porcelain_before,
            "porcelain_after_restore": porcelain_after,
        }
    )


def full_preparation(steps: Mapping[str, Row], environment_raw: bytes) -> Row:
    """Project the fresh-stack preparation of the full regression.

    ``steps`` maps each of the five preparation steps, in any order, to its
    command words, exit code and log bytes; ``environment_raw`` is the
    captured environment document. Every step must have succeeded. The
    returned preparation is in the source's fixed order, with digests from
    the supplied bytes; nothing is read or executed here.
    """
    _require(isinstance(steps, Mapping), "preparation steps")
    _require(set(steps) == set(PREPARATION_STEPS), "preparation steps")
    _require(type(environment_raw) is bytes, "environment")
    rows = []
    for step in PREPARATION_STEPS:
        value = steps[step]
        row = _row(value, "preparation step")
        if not set(row) <= {"command", "exit_code", "log"}:
            raise ValueError("preparation step")
        command = _words(row.get("command"), "preparation command")
        exit_code = row.get("exit_code")
        if type(exit_code) is not int:
            raise ValueError("preparation exit")
        _require(exit_code == 0, "preparation exit")
        log = row.get("log")
        if type(log) is not bytes:
            raise ValueError("preparation log")
        rows.append(
            {
                "label": step,
                "command": " ".join(command),
                "exit_code": exit_code,
                "raw_sha256": _sha(log),
            }
        )
    return {
        "preparation": rows,
        "environment": _object(environment_raw),
        "environment_sha256": _sha(environment_raw),
    }


def artifact_capture(
    artifacts: Mapping[str, bytes], secrets: Mapping[str, str]
) -> Row:
    """Project the captured artefacts of the full regression to their digests.

    ``artifacts`` maps each captured file name to its already acquired bytes;
    ``secrets`` are the values redacted before hashing, as in the historical
    builder. Nothing is read or executed here.
    """
    _require(
        not isinstance(artifacts, (str, bytes))
        and isinstance(artifacts, Mapping)
        and artifacts,
        "artifacts",
    )
    rows: Row = {}
    for name, data in artifacts.items():
        if not isinstance(name, str) or not name:
            raise ValueError("artifact name")
        if type(data) is not bytes:
            raise ValueError("artifact data")
        rows[name] = raw_entry(
            f"full-artifact-{name}", f"captured artifact: {name}", 0, data, secrets
        )["sha256"]
    return rows


def reports_attempt_capture(
    artifacts: Mapping[str, bytes],
    failing: Collection[str],
    secrets: Mapping[str, str],
) -> list[Row]:
    """Project the raw entries of a non-qualifying reports environment attempt.

    ``artifacts`` maps each file of the attempt to its acquired bytes and
    ``failing`` names the files whose command failed. Entries are ordered by
    file name, as the historical builder did; nothing is read here.
    """
    _require(
        not isinstance(artifacts, (str, bytes))
        and isinstance(artifacts, Mapping)
        and artifacts,
        "reports attempt artifacts",
    )
    _require(
        not isinstance(failing, (str, bytes)) and isinstance(failing, Collection),
        "reports attempt failing artifacts",
    )
    names = set()
    for name in artifacts:
        if not isinstance(name, str) or not name:
            raise ValueError("reports attempt artifact")
        names.add(name)
    failed = set()
    for name in failing:
        if not isinstance(name, str) or name not in names:
            raise ValueError("reports attempt failing artifact")
        failed.add(name)
    rows = []
    for name in sorted(artifacts):
        data = artifacts[name]
        if type(data) is not bytes:
            raise ValueError("reports attempt data")
        rows.append(
            raw_entry(
                f"reports-attempt1-{name}",
                f"non-qualifying reports environment attempt: {name}",
                1 if name in failed else 0,
                data,
                secrets,
            )
        )
    return rows


def toolchain_check(tools: object) -> None:
    """Require every qualification tool to match its version and digest.

    The historical builder asserted both flags for each entry of the captured
    qualification toolchain document. Only an actual boolean true is accepted;
    a missing, false or non-boolean value is rejected.
    """
    if not isinstance(tools, list) or not tools:
        raise ValueError("qualification toolchain")
    for value in tools:
        tool = _row(value, "qualification tool")
        _require(tool.get("version_match") is True, "toolchain version")
        _require(tool.get("digest_match") is True, "toolchain digest")


def case_identity(node: str) -> tuple[str, str]:
    """Project a collected pytest node id to its (module, test) identity.

    Ports the ``identity`` helper of rem0019-assembly-20261014/check.py: the
    ``ocor-runtime/`` prefix is dropped, the ``.py`` suffix becomes part of the
    dotted module, the class parts stay joined to it and the last part is the
    test name. Malformed ids are rejected instead of raising IndexError.
    """
    if type(node) is not str or not node:
        raise ValueError("node")
    path, *parts = node.removeprefix("ocor-runtime/").split("::")
    if not path.endswith(".py") or not parts or any(not part for part in parts):
        raise ValueError("node identity")
    return (".".join([path[:-3].replace("/", "."), *parts[:-1]]), parts[-1])


def junit_identities(xml: bytes) -> list[tuple[str, str]]:
    """Return the (classname, name) identity of every JUnit case, in order.

    ``_junit`` validates the document and its declared counts; this function
    only reads the identity attributes used to compare collected nodes with
    executed cases. A case without class name or name is rejected.
    """
    if type(xml) is not bytes:
        raise ValueError("JUnit")
    root, _ = _junit(xml)
    cases: list[tuple[str, str]] = []
    for case in root.iter("testcase"):
        classname, name = case.get("classname"), case.get("name")
        if not classname or not name:
            raise ValueError("JUnit case identity")
        cases.append((classname, name))
    return cases


def collection_union(collected: list[str], xml: bytes) -> Row:
    """Recompute the exact JUnit union of a collected node list.

    The historical check compared the multiset of collected node identities
    with the multiset of executed cases, independently of the ``union`` block
    already archived in the record. ``missing`` and ``unexpected`` follow the
    multiset difference, ``duplicated`` lists every identity repeated on either
    side, and ``exact`` is true only when the two multisets are equal.
    """
    if type(collected) is not list or not collected:
        raise ValueError("collected nodes")
    nodes = [case_identity(node) for node in collected]
    cases = junit_identities(xml)
    if not cases:
        raise ValueError("executed cases")
    node_counts, case_counts = Counter(nodes), Counter(cases)
    duplicated = sorted(
        identity
        for identity in node_counts | case_counts
        if max(node_counts[identity], case_counts[identity]) > 1
    )
    return {
        "collected": len(nodes),
        "executed": len(cases),
        "missing": [list(identity) for identity in sorted(node_counts - case_counts)],
        "unexpected": [list(identity) for identity in sorted(case_counts - node_counts)],
        "duplicated": [list(identity) for identity in duplicated],
        "exact": node_counts == case_counts,
    }


FIXTURE_STAGES = ("create", "attach", "image", "namespace", "helm")


def fixture_lifecycle(
    preexisting: bool, fail_at: str | None = None, interrupt: bool = False
) -> Row:
    """Model the ownership invariants of the kind fixture of OCOR-DEV-0049.

    Ports the deterministic model of
    rem0019-kind-fix-20261013/test_fixture_cleanup.py: setup creates the
    cluster, attaches the node to the bootstrap network, loads the images,
    creates the namespace and installs the chart; the ``finally`` clause
    deletes the cluster only when the fixture created it. The historical test
    remounts the real fixture with mocked orchestration; this function returns
    only the expected observation: exception, final resources and cluster
    deletion. A fault at the creation stage fires only when the cluster is not
    preexisting, as in the source.
    """
    if type(preexisting) is not bool:
        raise ValueError("preexisting")
    if fail_at is not None and (type(fail_at) is not str or fail_at not in FIXTURE_STAGES):
        raise ValueError("stage")
    if type(interrupt) is not bool:
        raise ValueError("interrupt")
    if interrupt and fail_at is None:
        raise ValueError("interrupt without stage")
    cluster = volume = preexisting
    attachment = False
    exception: str | None = None
    for stage in FIXTURE_STAGES:
        if stage == "create":
            if not preexisting:
                cluster = volume = True
        elif stage == "attach":
            attachment = True
        if stage == fail_at and not (stage == "create" and preexisting):
            exception = "InterruptedSetup" if interrupt else "RuntimeError"
            break
    if not preexisting:
        cluster = volume = attachment = False
    outcome: Row = {
        "preexisting": preexisting,
        "stage": fail_at,
        "exception": exception,
        "cluster_present": cluster,
        "volume_present": volume,
        "attachment_present": attachment,
        "cluster_delete_issued": not preexisting,
    }
    outcome["cleanup_ok"] = fixture_cleanup_ok(outcome)
    return outcome


def fixture_cleanup_ok(outcome: Row) -> bool:
    """Recompute the fixture ownership invariant from an outcome row.

    Cluster and volume must be back to their initial presence, and an owned
    cluster must not leave the node attached to the bootstrap network. A
    stored ``cleanup_ok`` field is never trusted: the invariant is derived
    again from the typed fields.
    """
    if type(outcome) is not dict:
        raise ValueError("outcome")
    preexisting = outcome.get("preexisting")
    cluster = outcome.get("cluster_present")
    volume = outcome.get("volume_present")
    attachment = outcome.get("attachment_present")
    values = (
        (preexisting, "preexisting"),
        (cluster, "cluster"),
        (volume, "volume"),
        (attachment, "attachment"),
    )
    for value, field in values:
        if type(value) is not bool:
            raise ValueError(field)
    return cluster == preexisting and volume == preexisting and (preexisting or not attachment)


def clean_clone_branch_ok(declared: object, observed: object) -> bool:
    """Compare the record's environment branch with the clone's branch.

    Ports the only assertion that differs between
    rem0019-assembly-20261014/check.py, which compares the recorded branch
    with a hard-coded name, and check_clean_clone.py, which compares it with
    ``git branch --show-current``: a record is accepted only when its declared
    branch equals the branch read from the clone. A detached HEAD reads as an
    empty branch and is rejected, as the historical assertion would fail. The
    git read stays outside: the observed value is passed in as data.
    """
    if type(declared) is not str or not declared:
        raise ValueError("declared branch")
    if type(observed) is not str:
        raise ValueError("observed branch")
    return bool(observed) and declared == observed


RUNTIME_SERVICES = ("containerd", "kubelet")


def absent_node(node: object, returncode: object, stdout: object, stderr: object) -> bool:
    """Docker inspect proof that an owned node UUID no longer exists.

    Ports observe_kind_teardown.absent_node: the command must have exited 1
    with an empty JSON list and an error naming the same UUID, in any case.
    """
    node_id = _text(node, "node id")
    if type(returncode) is not int:
        raise ValueError("returncode")
    if type(stdout) is not str or type(stderr) is not str:
        raise ValueError("output")
    text = stderr.lower()
    return (
        returncode == 1
        and stdout.strip() == "[]"
        and ("no such object: " + node_id in text or "no such container: " + node_id in text)
    )


def destroy_event_kind(event: object, node: object) -> str:
    """Classify one docker event line for an owned kind node.

    Ports the two conditions of the event loop in
    observe_kind_teardown.confirm_missing_node: an oom or restart event of
    the node is fatal, and only a destroy event of the same Actor.ID with an
    ocur-poc name and cluster label proves the intended removal.
    """
    row = _row(event, "event")
    node_id = _text(node, "node id")
    for key in ("Type", "Action"):
        if key in row and type(row[key]) is not str:
            raise ValueError(key)
    actor = row.get("Actor", {})
    if type(actor) is not dict:
        raise ValueError("actor")
    actor_id = actor.get("ID", "")
    if type(actor_id) is not str:
        raise ValueError("actor id")
    attributes = actor.get("Attributes", {})
    if type(attributes) is not dict or any(
        type(key) is not str or type(value) is not str
        for key, value in attributes.items()
    ):
        raise ValueError("attributes")
    if row.get("Type") == "container" and actor_id == node_id and row.get("Action") in ("oom", "restart"):
        return "OOM_OR_RESTART"
    if (
        row.get("Type") == "container"
        and row.get("Action") == "destroy"
        and actor_id == node_id
        and attributes.get("name", "").startswith("ocor-poc-")
        and attributes.get("io.x-k8s.kind.cluster") == "ocor-poc"
    ):
        return "OWNED_DESTROY"
    return "IGNORED"


def _runtime_snapshot(value: object, field: str) -> Row:
    row = _row(value, field)
    restarts = row.get("restarts")
    active = row.get("active")
    pid = row.get("pid")
    admitted = row.get("admitted", True)
    if type(restarts) is not int or restarts < 0:
        raise ValueError(field + " restarts")
    if type(active) is not str or not active:
        raise ValueError(field + " active")
    if type(pid) is not int:
        raise ValueError(field + " pid")
    if type(admitted) is not bool:
        raise ValueError(field + " admitted")
    return {"restarts": restarts, "active": active, "pid": pid, "admitted": admitted}


def runtime_check(identity: object, after: object, before: object) -> Row:
    """One service row of run_qualifying_campaign.check_kubernetes_runtimes.

    Returns the failure text, or None, and whether the row enters the
    history. A kubelet still initialising, not admitted and without history,
    neither fails nor is recorded.
    """
    name = _text(identity, "identity")
    current = _runtime_snapshot(after, "after")
    previous = None if before is None else _runtime_snapshot(before, "before")
    initializing = name.endswith(":kubelet") and not current["admitted"] and previous is None
    failure = None
    if (
        current["restarts"] != 0
        or current["active"] == "failed"
        or (current["admitted"] and (current["active"] != "active" or current["pid"] <= 0))
        or (previous is not None and (current["active"] != "active" or current["pid"] != previous["pid"]))
    ):
        failure = "Kubernetes service restarted or failed: " + name
    recorded = failure is None and not initializing and current["active"] == "active" and current["pid"] > 0
    return {"failure": failure, "recorded": recorded}


def _identity_rows(value: object, field: str) -> Row:
    row = _row(value, field)
    for key, entry in row.items():
        if not key or ":" not in key:
            raise ValueError(field + " identity")
        _row(entry, field + " entry")
    return row


def missing_identities(history: object, current: object) -> Row:
    """Node UUIDs whose service identities disappeared, with those identities.

    The pure part of the history branch of check_kubernetes_runtimes: before
    an identity leaves the history, the caller must prove the v2 removal of
    each returned node.
    """
    previous = _identity_rows(history, "history")
    now = _identity_rows(current, "current")
    grouped: dict[str, list[str]] = {}
    for identity in sorted(set(previous) - set(now)):
        grouped.setdefault(identity.split(":", 1)[0], []).append(identity)
    nodes = sorted(grouped)
    return {"nodes": nodes, "identities": {node: sorted(grouped[node]) for node in nodes}}


def observed_nodes_missing(snapshot: object, observed: object, removals: object) -> list[str]:
    """Observed node UUIDs absent from the fresh snapshot without removal proof.

    Ports observe_kind_teardown._require_observed_nodes: after a recovered
    probe no observed node may disappear silently, and a node already proven
    removed by the v2 path is exempt.
    """
    services = _row(snapshot, "snapshot")
    seen = _row(observed, "observed")
    if not isinstance(removals, list):
        raise ValueError("removals")
    proven: set[str] = set()
    for entry in removals:
        row = _row(entry, "removal")
        proven.add(_text(row.get("node_id"), "removal node"))
    missing = []
    for node in seen:
        if not node:
            raise ValueError("observed node")
        if node in proven:
            continue
        if any(node + ":" + service not in services for service in RUNTIME_SERVICES):
            missing.append(node)
    return sorted(missing)


COMMAND_FIELDS = ("command", "duration_seconds", "exit_code", "label", "raw_sha256")


def _command_row(value: object) -> Row:
    row = _row(value, "record")
    if set(row) != set(COMMAND_FIELDS):
        raise ValueError("record fields")
    label = _text(row["label"], "label")
    _require("/" not in label and label not in (".", ".."), "label")
    command = row["command"]
    _require(isinstance(command, list) and command, "command")
    assert isinstance(command, list)
    for item in command:
        _text(item, "command")
    _integer(row["exit_code"], "exit")
    _require(_duration(row["duration_seconds"]), "duration")
    _require(_digest(row["raw_sha256"]), "raw_sha256")
    return {field: row[field] for field in COMMAND_FIELDS}


def command_record(
    label: str,
    command: list[str],
    exit_code: int,
    duration_seconds: float,
    log: bytes,
) -> Row:
    """One stage record: exit code, duration and raw log digest.

    Ports the record composition of finish_qualification.run: the record is
    written to the history even when the stage fails, and the failure is
    raised afterwards (``stage_failure``). ``label`` names ``<label>.log``, so
    it cannot contain a path separator. Types are checked before hashing.
    """
    text = _text(label, "label")
    _require("/" not in text and text not in (".", ".."), "label")
    _require(isinstance(command, list) and command, "command")
    for item in command:
        _text(item, "command")
    _integer(exit_code, "exit")
    _require(_duration(duration_seconds), "duration")
    _require(type(log) is bytes, "log")
    return {
        "command": list(command),
        "duration_seconds": duration_seconds,
        "exit_code": exit_code,
        "label": text,
        "raw_sha256": _sha(log),
    }


def progress_stage(label: str, started_at: float) -> bytes:
    """The canonical progress marker written before a stage runs.

    Ports the ``progress.json`` write of finish_qualification.run: sorted
    keys, one trailing newline and a finite non-negative moment.
    """
    text = _text(label, "label")
    _require(_duration(started_at), "started_at")
    return _encode({"stage": text, "started_at": started_at})


def commands_document(records: object, record: object) -> bytes:
    """The canonical commands document after appending one record.

    Ports the ``commands.json`` update of finish_qualification.run: previous
    records keep their order and the new one is last, so a failed stage stays
    in the history as a diagnostic. Every record has exactly the five fields.
    """
    _require(isinstance(records, list), "records")
    assert isinstance(records, list)
    rows = [_command_row(item) for item in records]
    return _encode([*rows, _command_row(record)])


def stage_failure(record: object) -> str | None:
    """The error raised after a stage record is persisted, or None on success.

    Ports the ``RuntimeError(label + ' failed')`` of finish_qualification.run:
    the record is validated first, so a partial document cannot be mistaken
    for a success.
    """
    row = _command_row(record)
    label, exit_code = row["label"], row["exit_code"]
    return None if exit_code == 0 else f"{label} failed"


DELIVERY_FIELDS = ("event_id", "governed_context_digest")


def _optional_text(value: object, field: str) -> str | None:
    return None if value is None else _text(value, field)


def _delivery(value: object) -> Row:
    row = _row(value, "delivery")
    if set(row) != set(DELIVERY_FIELDS):
        raise ValueError("delivery fields")
    return {field: _text(row[field], "delivery " + field) for field in DELIVERY_FIELDS}


def idempotency_cross_context(
    publish_error: object,
    quarantine: object,
    deliveries: object,
    tenant_b_event_id: object,
) -> Row:
    """The INFO-A P1 record: one idempotency key from two governed contexts.

    Ports the P1 observation of infoa-audit-20261012/probe.py: the second
    envelope is dropped silently only when publishing raised no error, the
    quarantine is empty and no delivery carries its event id. The delivered
    governed context digests are projected in delivery order.
    """
    error = _optional_text(publish_error, "publish error")
    reasons = _texts(quarantine, "quarantine")
    _require(isinstance(deliveries, list), "deliveries")
    assert isinstance(deliveries, list)
    rows = [_delivery(item) for item in deliveries]
    target = _text(tenant_b_event_id, "tenant b event")
    return {
        "publish_b_error": error,
        "quarantine_after_b": reasons,
        "delivered_gcs": [row["governed_context_digest"] for row in rows],
        "tenant_b_event_dropped_silently": error is None
        and not reasons
        and all(row["event_id"] != target for row in rows),
    }


def operations_cross_context(
    consume_error: object,
    delivered_event_ids: object,
    dead_letters: object,
) -> Row:
    """The INFO-A P2 record: the same key through the operations coordinator.

    Ports the P2 observation of infoa-audit-20261012/probe.py: the topic held
    two of the three expected events, so the second envelope is dropped
    silently only when consuming raised an error that reports two received
    events and no dead letter was produced.
    """
    error = _optional_text(consume_error, "consume error")
    ids = _texts(delivered_event_ids, "delivered event")
    count = _integer(dead_letters, "dead letters")
    _require(count >= 0, "dead letters")
    return {
        "consume_3_error": error,
        "delivered_event_ids": ids,
        "dead_letters": count,
        "tenant_b_event_dropped_silently": error is not None
        and "received 2" in error
        and count == 0,
    }


def shared_aggregate_sequence(quarantine: object, publish_error: object) -> Row:
    """The INFO-A P3 record: sequence state keyed by aggregate reference only.

    Ports the P3 observation of infoa-audit-20261012/probe.py: the tenant B
    event is quarantined by the tenant A sequence only when publishing it
    raised an error that names OUT_OF_ORDER.
    """
    reasons = _texts(quarantine, "quarantine")
    error = _optional_text(publish_error, "publish error")
    return {
        "publish_tenant_b_seq1_error": error,
        "last_quarantine_reason": reasons[-1] if reasons else None,
        "tenant_b_event_quarantined_by_tenant_a_sequence": error is not None
        and "OUT_OF_ORDER" in error,
    }


def _integers(value: object, field: str) -> list[int]:
    _require(isinstance(value, list), field)
    assert isinstance(value, list)
    return [_integer(item, field) for item in value]


def _optional_int(value: object, field: str) -> int | None:
    return None if value is None else _integer(value, field)


def _optional_texts(value: object, field: str) -> list[str | None]:
    _require(isinstance(value, list), field)
    assert isinstance(value, list)
    return [_optional_text(item, field) for item in value]


def _two_outcomes(value: object, field: str) -> list[str | None]:
    outcomes = _optional_texts(value, field)
    if len(outcomes) != 2:
        raise ValueError(field)
    return outcomes


def restart_replay(
    publish_error: object,
    records_on_topic: object,
    seen_keys_before_restart: object,
    seen_keys_after_restart_before_replay: object,
) -> Row:
    """The INFO-C R1 record: replay of a durable event after a restart.

    Ports the R1 observation of infoc-audit-20261012/probe_c5.py: a new
    CanonicalEventBackbone bound to the same broker and topic replays an
    already-published envelope with the same idempotency key. The record keeps
    the publish error, the records actually on the topic and the process-local
    seen-key counters before and after the restart; a topic with more than one
    record shows that the replay was published again.
    """
    error = _optional_text(publish_error, "publish error")
    records = _integer(records_on_topic, "records on topic")
    _require(records >= 0, "records on topic")
    before = _integer(seen_keys_before_restart, "seen keys before restart")
    _require(before >= 0, "seen keys before restart")
    after = _integer(
        seen_keys_after_restart_before_replay, "seen keys after restart"
    )
    _require(after >= 0, "seen keys after restart")
    return {
        "publish_error": error,
        "records_on_topic": records,
        "duplicate_published": records > 1,
        "seen_keys_before_restart": before,
        "seen_keys_after_restart_before_replay": after,
    }


def restart_stale_sequence(
    publish_error: object,
    sequences_in_offset_order: object,
    control_same_instance: object,
) -> Row:
    """The INFO-C R2 record: stale sequence for an aggregate after a restart.

    Ports the R2 observation of infoc-audit-20261012/probe_c5.py: after a
    restart, an envelope with a lower sequence than the durable one for the
    same aggregate is published. ``stale_sequence_published`` is true only
    when publishing raised no error; the control on the same instance records
    ``ACCEPTED`` or the refusal reason code.
    """
    error = _optional_text(publish_error, "publish error")
    sequences = _integers(sequences_in_offset_order, "sequence")
    for sequence in sequences:
        _require(sequence >= 0, "sequence")
    control = _optional_text(control_same_instance, "control same instance")
    return {
        "publish_error": error,
        "sequences_on_topic_in_offset_order": sequences,
        "stale_sequence_published": error is None,
        "control_same_instance": control,
    }


def concurrent_same_key(outcomes: object, records_on_topic: object) -> Row:
    """The INFO-C K1 record: two concurrent publishes of one envelope.

    Ports the K1 observation of infoc-audit-20261012/probe_c5.py: two threads
    publish the same envelope, with the same idempotency key, at the same time.
    ``outcomes`` holds the reason code or exception name of each call, ``None``
    when it succeeded, and more than one record on the topic shows that the key
    did not deduplicate the concurrent pair.
    """
    results = _two_outcomes(outcomes, "outcome")
    records = _integer(records_on_topic, "records on topic")
    _require(records >= 0, "records on topic")
    return {
        "outcomes": results,
        "records_on_topic": records,
        "duplicate_published": records > 1,
    }


def concurrent_sequences(
    outcomes: object,
    sequences_in_offset_order: object,
    last_sequence_after: object,
) -> Row:
    """The INFO-C K2 record: concurrent sequences 5 and 4 for one aggregate.

    Ports the K2 observation of infoc-audit-20261012/probe_c5.py: after
    sequence 3, two threads publish sequences 5 and 4 for the same aggregate.
    ``both_accepted`` is true only when neither call raised, and
    ``last_sequence_after`` is the in-memory last sequence of the aggregate.
    """
    results = _two_outcomes(outcomes, "outcome")
    sequences = _integers(sequences_in_offset_order, "sequence")
    for sequence in sequences:
        _require(sequence >= 0, "sequence")
    last = _optional_int(last_sequence_after, "last sequence")
    if last is not None:
        _require(last >= 0, "last sequence")
    return {
        "outcomes": results,
        "sequences_on_topic_in_offset_order": sequences,
        "both_accepted": all(outcome is None for outcome in results),
        "last_sequence_after": last,
    }


def quota_forced_interleaving(
    quota: object,
    outcomes: object,
    records_on_topic: object,
    max_in_flight_counter_value: object,
    final_counter: object,
) -> Row:
    """The INFO-C Q1 record: per-tenant quota with a forced interleaving.

    Ports the Q1 observation of infoc-audit-20261012/probe_c5.py: with a
    per-tenant quota of one, two publishes are preempted between the unlocked
    read and the write of the in-flight counter. ``quota_exceeded`` is true
    only when the topic holds more records than the quota and no call was
    refused with BACKPRESSURE_EXCEEDED: the quota was bypassed in silence.
    ``max_in_flight_counter_value`` is the highest value the instrument saw
    and ``final_counter`` the counter left after the run.
    """
    limit = _integer(quota, "quota")
    _require(limit > 0, "quota")
    results = _optional_texts(outcomes, "outcome")
    records = _integer(records_on_topic, "records on topic")
    _require(records >= 0, "records on topic")
    peak = _integer(max_in_flight_counter_value, "max in flight")
    _require(peak >= 0, "max in flight")
    counter = _row(final_counter, "final counter")
    final = {tenant: _integer(value, "final counter") for tenant, value in counter.items()}
    for value in final.values():
        _require(value >= 0, "final counter")
    return {
        "quota": limit,
        "outcomes": results,
        "records_on_topic": records,
        "max_in_flight_counter_value": peak,
        "quota_exceeded": records > limit
        and "BACKPRESSURE_EXCEEDED" not in results,
        "final_counter": final,
    }


def quota_natural_scheduling(quota: object, outcomes: object) -> Row:
    """The INFO-C Q2 record: per-tenant quota under natural scheduling.

    Ports the Q2 observation of infoc-audit-20261012/probe_c5.py: eight
    concurrent publishes against a per-tenant quota of one, with a tiny GIL
    switch interval and no instrument. ``admitted_over_quota`` is the probe's
    note: more admissions than the quota, with overlapping publishes, would
    show the race.
    """
    limit = _integer(quota, "quota")
    _require(limit > 0, "quota")
    results = _optional_texts(outcomes, "outcome")
    admitted = results.count(None)
    return {
        "quota": limit,
        "attempts": len(results),
        "admitted": admitted,
        "refused_backpressure": results.count("BACKPRESSURE_EXCEEDED"),
        "other_outcomes": [
            outcome
            for outcome in results
            if outcome not in (None, "BACKPRESSURE_EXCEEDED")
        ],
        "admitted_over_quota": admitted > limit,
    }


def _seconds(value: object, field: str) -> float:
    _require(
        type(value) in (int, float)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value >= 0,
        field,
    )
    assert isinstance(value, (int, float))
    return float(value)


def _optional_seconds(value: object, field: str) -> float | None:
    return None if value is None else _seconds(value, field)


def stop_before_invoke(outcome: object, effects: object) -> Row:
    """The INFO-C C8-0 record: stop accepted before invoke.

    Ports the C8-0 observation of infoc-audit-20261012/probe_c8.py: the stop
    is activated before the call, so the call must be refused and no tool
    effect may happen. ``refused_before_effect`` is true only with an outcome
    other than ACCEPTED and no effect.
    """
    text = _text(outcome, "outcome")
    count = _integer(effects, "effects")
    _require(count >= 0, "effects")
    return {
        "outcome": text,
        "effects": count,
        "refused_before_effect": text != "ACCEPTED" and count == 0,
    }


def stop_after_dispatch(
    outcome: object,
    effects: object,
    effect_monotonic: object,
    stop_accepted_monotonic: object,
    receipt_stop_epoch: object,
    controller_epoch: object,
    controller_status: object,
) -> Row:
    """The INFO-C C8-1 record: stop accepted after dispatch, before execute.

    Ports the C8-1 observation of infoc-audit-20261012/probe_c8.py: the stop
    is activated inside the token budget consumption, after guard dispatch and
    before the sandbox execution. ``effect_after_stop_acceptance`` is the
    source comparison between the first effect instant and the acceptance
    instant; ``receipt_epoch_matches_controller`` is true only with a receipt
    whose stop epoch equals the controller epoch.
    """
    text = _text(outcome, "outcome")
    count = _integer(effects, "effects")
    _require(count >= 0, "effects")
    effect = _optional_seconds(effect_monotonic, "effect monotonic")
    _require((count == 0) == (effect is None), "effects")
    accepted = _seconds(stop_accepted_monotonic, "stop accepted monotonic")
    receipt = _optional_int(receipt_stop_epoch, "receipt stop epoch")
    if receipt is not None:
        _require(receipt >= 0, "receipt stop epoch")
    controller = _integer(controller_epoch, "controller epoch")
    _require(controller >= 0, "controller epoch")
    status = _text(controller_status, "controller status")
    return {
        "outcome": text,
        "effects": count,
        "effect_after_stop_acceptance": effect is not None and effect > accepted,
        "receipt_stop_epoch": receipt,
        "controller_epoch": controller,
        "controller_status": status,
        "receipt_epoch_matches_controller": receipt is not None and receipt == controller,
    }


def stop_during_tool_call(
    outcome: object,
    result: object,
    effects: object,
    effect_monotonic: object,
    stop_accepted_monotonic: object,
    total_seconds: object,
    controller_status: object,
) -> Row:
    """The INFO-C C8-2 record: stop accepted during a tool call.

    Ports the C8-2 observation of infoc-audit-20261012/probe_c8.py: the stop
    is accepted while the first tool call of the expression is running.
    ``seconds_from_stop_acceptance_to_tool_effect`` is the rounded difference
    between the first effect instant and the acceptance instant, None without
    both. ``next_effect_within_10s`` applies the ADD v1.3 5.5 target: true when
    no effect follows the stop, or when the first following effect arrives
    within ten seconds.
    """
    text = _text(outcome, "outcome")
    rows = None if result is None else _strings(result, "result")
    count = _integer(effects, "effects")
    _require(count >= 0, "effects")
    effect = _optional_seconds(effect_monotonic, "effect monotonic")
    _require((count == 0) == (effect is None), "effects")
    accepted = _optional_seconds(stop_accepted_monotonic, "stop accepted monotonic")
    total = _seconds(total_seconds, "total seconds")
    status = _text(controller_status, "controller status")
    delay = (
        round(effect - accepted, 3)
        if effect is not None and accepted is not None
        else None
    )
    return {
        "outcome": text,
        "result": rows,
        "effects": count,
        "stop_accepted": accepted is not None,
        "seconds_from_stop_acceptance_to_tool_effect": delay,
        "total_seconds": total,
        "controller_status": status,
        "next_effect_within_10s": delay is None or delay <= 10.0,
    }


def pre_stop_lease_after_reset(
    outcome: object,
    effects: object,
    lease_issued_at_epoch: object,
    controller_epoch: object,
    receipt_stop_epoch: object,
) -> Row:
    """The INFO-C C8-3 record: a lease issued before the stop, used after it.

    Ports the C8-3 observation of infoc-audit-20261012/probe_c8.py: the lease
    is issued at epoch zero, the stop is activated and reset with dual control,
    and the old lease is then used with the new epoch.
    ``pre_stop_lease_reenabled`` is the source formula (the call was
    ACCEPTED); ``lease_epoch_is_current`` compares the lease epoch with the
    controller epoch.
    """
    text = _text(outcome, "outcome")
    count = _integer(effects, "effects")
    _require(count >= 0, "effects")
    issued = _integer(lease_issued_at_epoch, "lease issued at epoch")
    _require(issued >= 0, "lease issued at epoch")
    controller = _integer(controller_epoch, "controller epoch")
    _require(controller >= 0, "controller epoch")
    receipt = _optional_int(receipt_stop_epoch, "receipt stop epoch")
    if receipt is not None:
        _require(receipt >= 0, "receipt stop epoch")
    return {
        "outcome": text,
        "effects": count,
        "lease_issued_at_epoch": issued,
        "controller_epoch": controller,
        "receipt_stop_epoch": receipt,
        "pre_stop_lease_reenabled": text == "ACCEPTED",
        "lease_epoch_is_current": issued == controller,
    }


def mutant_source(source: object, old: object, new: object) -> str:
    """One mutant of a probe table applied to its original source.

    Ports the loop body of ocor-dev-0051-repair1/campaign/mutation_probe.py,
    SHA-256 76805faa60ffc7b1fba70528994822b41fd7cc79f1bca717747ba760dd425fce:
    the fragment must occur exactly once in the original source, and the
    replacement is always applied to the original, never to a text already
    mutated by a previous mutant.
    """
    if type(source) is not str:
        raise ValueError("source")
    fragment = _text(old, "fragment")
    if type(new) is not str:
        raise ValueError("replacement")
    _require(source.count(fragment) == 1, "mutant fragment")
    return source.replace(fragment, new)


def probe_result(exit_code: object, stdout: object, stderr: object) -> Row:
    """The recorded outcome of one probe run.

    Ports the result row of ocor-dev-0051-repair1/campaign/mutation_probe.py:
    the mutant is killed when the suite exits non-zero, and the summary is the
    last non-blank line of stdout, or the tail of stderr (200 characters) when
    stdout has no line.
    """
    code = _integer(exit_code, "exit code")
    if type(stdout) is not str:
        raise ValueError("stdout")
    if type(stderr) is not str:
        raise ValueError("stderr")
    lines = stdout.strip().splitlines()
    return {
        "exit_code": code,
        "killed": code != 0,
        "summary": lines[-1] if lines else stderr[-200:],
    }


def _attempt(value: object) -> Row:
    row = _row(value, "attempt")
    if set(row) != {"exit_code", "stdout", "stderr"}:
        raise ValueError("attempt")
    return probe_result(row["exit_code"], row["stdout"], row["stderr"])


def _mutant(value: object) -> tuple[str, str]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("mutant")
    old, new = value
    if type(old) is not str or not old or type(new) is not str:
        raise ValueError("mutant")
    return old, new


def mutation_probe(
    source: object, mutants: object, run: Callable[[str, str], object]
) -> Row:
    """The mutation-probe record of a G5 task, with its control kept apart.

    Ports the loop of ocor-dev-0051-repair1/campaign/mutation_probe.py: the
    unmutated source is run first and its outcome is preserved separately, it
    does not count towards the verdict. Each mutant is applied to the original
    source and run in table order; the verdict is ALL_KILLED when every mutant
    is killed, SURVIVORS otherwise, with the surviving names in table order.
    ``run`` is the caller's runner: it receives a name and the source to test
    and returns the attempt row (exit code, stdout and stderr); the process
    stays outside.
    """
    if type(source) is not str:
        raise ValueError("source")
    table = _row(mutants, "mutants")
    if not callable(run):
        raise ValueError("run")
    control = _attempt(run("control", source))
    outcomes: Row = {}
    for name, value in table.items():
        old, new = _mutant(value)
        outcomes[name] = _attempt(run(name, mutant_source(source, old, new)))
    survivors = [name for name, outcome in outcomes.items() if not outcome["killed"]]
    return {
        "control": control,
        "mutants": outcomes,
        "verdict": "SURVIVORS" if survivors else "ALL_KILLED",
        "survivors": survivors,
    }


def probe_document(outcomes: object) -> bytes:
    """The probe result document written by the source, in canonical order.

    Ports ``out.write_text(json.dumps(results, indent=2, sort_keys=True))`` of
    ocor-dev-0051-repair1/campaign/mutation_probe.py: the per-mutant rows are
    validated closed (exit code, killed consistent with it, summary) and
    serialized sorted by name with a final newline.
    """
    rows = _row(outcomes, "outcomes")
    checked: Row = {}
    for name, outcome in rows.items():
        _text(name, "outcome name")
        row = _row(outcome, "outcome")
        if set(row) != {"exit_code", "killed", "summary"}:
            raise ValueError("outcome")
        code = _integer(row["exit_code"], "exit code")
        killed = row["killed"]
        if type(killed) is not bool or killed is not (code != 0):
            raise ValueError("killed")
        summary = row["summary"]
        if type(summary) is not str:
            raise ValueError("summary")
        checked[name] = {"exit_code": code, "killed": killed, "summary": summary}
    return _encode(checked)


def denial_mutants(labels: object) -> Row:
    """The denial-guard mutant table of ocor-dev-0056/repair1/mutation_probe.py.

    Ports the table comprehension, SHA-256
    6adc91b060d2b1f69ab1fa8c7222fe6aeccd62757b21486cbe8a9c9b01d1e67e: each
    label becomes ``omit-<label>`` with the guard call as the fragment and
    ``nullcontext()`` as the replacement; the guard call carries the tombstone
    argument only for the deletionMetadata and deletionParticipant labels.
    Labels are non-empty distinct strings, kept in the given order.
    """
    if not isinstance(labels, list):
        raise ValueError("labels")
    table: Row = {}
    for label in labels:
        text = _text(label, "label")
        name = f"omit-{text}"
        if name in table:
            raise ValueError("label")
        argument = (
            ", tombstone)"
            if text.startswith(("deletionMetadata", "deletionParticipant"))
            else ")"
        )
        table[name] = (f'self._denials.guard("{text}"' + argument, "nullcontext()")
    return table


def probe_mutant(
    source: object, old: object, new: object, imports: object = None
) -> str:
    """One mutant of the 0056 probe: an optional import rewrite, then the fragment.

    Ports the loop body of ocor-dev-0056/repair1/mutation_probe.py: the
    fragment must occur exactly once in the original source, then the import
    pair (when given, and itself unique) and the fragment are replaced on the
    original text, never on a text already mutated by a previous mutant.
    """
    if type(source) is not str:
        raise ValueError("source")
    fragment = _text(old, "fragment")
    if type(new) is not str:
        raise ValueError("replacement")
    _require(source.count(fragment) == 1, "mutant fragment")
    text = source
    if imports is not None:
        if not isinstance(imports, (list, tuple)) or len(imports) != 2:
            raise ValueError("imports")
        old_import, new_import = imports
        old_text = _text(old_import, "import fragment")
        if type(new_import) is not str:
            raise ValueError("import replacement")
        _require(text.count(old_text) == 1, "import fragment")
        text = text.replace(old_text, new_import)
    return text.replace(fragment, new)


def probe_kill(exit_code: object, raw: object) -> bool:
    """Kill classification of ocor-dev-0056/repair1/mutation_probe.py.

    A kill must be exit code 1 with an assertion or expected-exception
    failure (AssertionError, DID NOT RAISE or FAILED in the combined output),
    never a collection or import failure.
    """
    code = _integer(exit_code, "exit code")
    if type(raw) is not str:
        raise ValueError("raw")
    return (
        code == 1
        and ("AssertionError" in raw or "DID NOT RAISE" in raw or "FAILED" in raw)
        and "ERROR collecting" not in raw
    )


def probe_entry(exit_code: object, raw: object) -> Row:
    """One result row of ocor-dev-0056/repair1/mutation_probe.py.

    Ports ``{'killed', 'exit_code', 'raw_sha256', 'summary'}``: the kill
    classification, the exit code, the SHA-256 of the combined output and its
    last non-blank line. The source would raise IndexError on blank output;
    the port rejects it with ValueError.
    """
    code = _integer(exit_code, "exit code")
    if type(raw) is not str:
        raise ValueError("raw")
    lines = raw.strip().splitlines()
    if not lines:
        raise ValueError("summary")
    return {
        "killed": probe_kill(code, raw),
        "exit_code": code,
        "raw_sha256": _sha(raw.encode()),
        "summary": lines[-1],
    }


def probe_entries_document(entries: object) -> bytes:
    """The probe document of ocor-dev-0056/repair1/mutation_probe.py, canonical.

    Ports ``(d/'mutation-probe.json').write_text(json.dumps(results,
    indent=2, sort_keys=True)+'\\n')``: the rows are validated closed (kill
    flag consistent with the exit code, hexadecimal raw digest, non-empty
    summary) and serialized sorted by name with a final newline.
    """
    rows = _row(entries, "entries")
    checked: Row = {}
    for name, entry in rows.items():
        _text(name, "entry name")
        row = _row(entry, "entry")
        if set(row) != {"killed", "exit_code", "raw_sha256", "summary"}:
            raise ValueError("entry")
        killed = row["killed"]
        code = _integer(row["exit_code"], "exit code")
        if type(killed) is not bool or (killed and code != 1):
            raise ValueError("killed")
        digest = row["raw_sha256"]
        if (
            type(digest) is not str
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
        ):
            raise ValueError("raw_sha256")
        summary = _text(row["summary"], "summary")
        checked[name] = {
            "killed": killed,
            "exit_code": code,
            "raw_sha256": digest,
            "summary": summary,
        }
    return _encode(checked)


def first_failure(stdout: object) -> list[str]:
    """First failing line of a probe run, as the source selects it.

    Ports ``[l for l in p.stdout.splitlines() if l.startswith(('FAILED',
    'ERROR'))][:1]`` of ocor-dev-0058/repair2/mutation_probe.py, SHA-256
    a1ca988489126e7cf47e832d2f8c0ac695d7f14bcd77d59bbe8ede977cd2d1b9.
    """
    if type(stdout) is not str:
        raise ValueError("stdout")
    return [
        line for line in stdout.splitlines() if line.startswith(("FAILED", "ERROR"))
    ][:1]


def _equivalents(value: object) -> dict[str, str]:
    row = _row(value, "equivalents")
    declared: dict[str, str] = {}
    for name, reason in row.items():
        _text(name, "equivalent name")
        declared[name] = _text(reason, "equivalence reason")
    return declared


def in_place_outcome(
    name: object, exit_code: object, stdout: object, equivalents: object
) -> Row:
    """One mutant row of ocor-dev-0058/repair2/mutation_probe.py.

    Ports ``out[name] = {'exit_code', 'killed', 'first_failure',
    'equivalent', 'equivalence_reason'}``: equivalence is accepted only for
    a declared name whose run exited zero, while the declared reason is
    recorded even when the mutant was killed.
    """
    mutant = _text(name, "mutant name")
    code = _integer(exit_code, "exit code")
    declared = _equivalents(equivalents)
    return {
        "exit_code": code,
        "killed": code != 0,
        "first_failure": first_failure(stdout),
        "equivalent": mutant in declared and code == 0,
        "equivalence_reason": declared.get(mutant),
    }


def _in_place_mutant(value: object) -> tuple[str, str, str]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError("mutant")
    name, old, new = value
    if type(new) is not str:
        raise ValueError("replacement")
    return _text(name, "mutant name"), _text(old, "fragment"), new


def _in_place_attempt(value: object) -> Row:
    row = _row(value, "attempt")
    if set(row) != {"exit_code", "stdout"}:
        raise ValueError("attempt")
    code = _integer(row["exit_code"], "exit code")
    if type(row["stdout"]) is not str:
        raise ValueError("stdout")
    return {"exit_code": code, "stdout": row["stdout"]}


def in_place_probe(
    source: object,
    mutants: object,
    run: Callable[[str, str], object],
    equivalents: object,
) -> Row:
    """The in-place mutation record of ocor-dev-0058/repair2/mutation_probe.py.

    Each mutant of the table is applied to the original source, never to a
    text already mutated, and run in table order through ``run``, which
    returns the attempt row (exit code and stdout). The restoration of the
    file is orchestration and stays outside; the source is immutable here.
    """
    if type(source) is not str:
        raise ValueError("source")
    if not isinstance(mutants, list):
        raise ValueError("mutants")
    if not callable(run):
        raise ValueError("run")
    declared = _equivalents(equivalents)
    table = [_in_place_mutant(item) for item in mutants]
    names = [name for name, _, _ in table]
    _require(len(set(names)) == len(names), "mutant name")
    outcomes: Row = {}
    for name, old, new in table:
        attempt = _in_place_attempt(run(name, mutant_source(source, old, new)))
        outcomes[name] = in_place_outcome(
            name, attempt["exit_code"], attempt["stdout"], declared
        )
    return outcomes


def in_place_document(outcomes: object) -> bytes:
    """The in-place probe document of 0058, in canonical order.

    Ports ``Path(sys.argv[1]).write_text(json.dumps(out, indent=2,
    sort_keys=True) + "\\n")``: rows are validated closed, the kill flag and
    the equivalence flag must be consistent with the exit code and the
    declared reason, then serialized sorted by name with a final newline.
    """
    rows = _row(outcomes, "outcomes")
    checked: Row = {}
    for name, outcome in rows.items():
        _text(name, "outcome name")
        row = _row(outcome, "outcome")
        if set(row) != {
            "exit_code",
            "killed",
            "first_failure",
            "equivalent",
            "equivalence_reason",
        }:
            raise ValueError("outcome")
        code = _integer(row["exit_code"], "exit code")
        killed = row["killed"]
        if type(killed) is not bool or killed is not (code != 0):
            raise ValueError("killed")
        failure = row["first_failure"]
        if not isinstance(failure, list) or len(failure) > 1:
            raise ValueError("first_failure")
        for item in failure:
            _text(item, "first failure")
        equivalent = row["equivalent"]
        if type(equivalent) is not bool:
            raise ValueError("equivalent")
        reason = row["equivalence_reason"]
        if reason is not None:
            _text(reason, "equivalence reason")
        if equivalent != (reason is not None and code == 0):
            raise ValueError("equivalent")
        checked[name] = {
            "exit_code": code,
            "killed": killed,
            "first_failure": list(failure),
            "equivalent": equivalent,
            "equivalence_reason": reason,
        }
    return _encode(checked)


def replacement_digest(old: object, new: object) -> str:
    """The digest of one mutant replacement of 0059's archived-tree probe.

    Ports ``hashlib.sha256((a + '\\0' + b).encode()).hexdigest()`` of
    ocor-dev-0059/repair1/mutation_probe.py, SHA-256
    0de9938219feaf430e14f5d0f3409e62804206462a95a3b8bfaaa0de21035fee:
    the old fragment is a non-empty string and the replacement a string,
    which may be empty.
    """
    fragment = _text(old, "fragment")
    if type(new) is not str:
        raise ValueError("replacement")
    return _sha((fragment + "\0" + new).encode())


def _archive_attempt(value: object) -> tuple[int, str]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("attempt")
    code, stdout = value
    if type(stdout) is not str:
        raise ValueError("stdout")
    return _integer(code, "exit code"), stdout


def _digest_text(value: object, field: str) -> str:
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(field)
    return value


def archive_probe_outcome(
    exit_code: object, stdout: object, replacement: object
) -> Row:
    """The recorded outcome of one archived-tree probe run of 0059.

    Ports the results row of ocor-dev-0059/repair1/mutation_probe.py: the
    mutant is killed when the suite exits non-zero, the summary is the last
    line of stripped stdout or the empty string, the first failure is the
    first line starting with ``FAILED`` or the empty string, and the digest of
    the replacement pair is recorded. ``equivalent`` is always false: the
    source declares no equivalence.
    """
    code = _integer(exit_code, "exit code")
    if type(stdout) is not str:
        raise ValueError("stdout")
    digest = _digest_text(replacement, "replacement")
    lines = stdout.strip().splitlines()
    failing = next(
        (line for line in stdout.splitlines() if line.startswith("FAILED")), ""
    )
    return {
        "killed": code != 0,
        "equivalent": False,
        "exit_code": code,
        "summary": lines[-1] if lines else "",
        "first_failure": failing,
        "replacement_sha256": digest,
    }


def archive_probe_document(outcomes: object) -> bytes:
    """The probe document written by 0059's source, in canonical order.

    Ports ``out.write_text(json.dumps(results, indent=2, sort_keys=True))``
    of ocor-dev-0059/repair1/mutation_probe.py: every row is validated closed
    (the six fields, killed consistent with the exit code, no equivalence,
    a digest of 64 lowercase hex characters) and serialized sorted by name
    with a final newline.
    """
    rows = _row(outcomes, "outcomes")
    checked: Row = {}
    fields = {
        "killed",
        "equivalent",
        "exit_code",
        "summary",
        "first_failure",
        "replacement_sha256",
    }
    for name, outcome in rows.items():
        if type(name) is not str or not name:
            raise ValueError("outcome name")
        row = _row(outcome, "outcome")
        if set(row) != fields:
            raise ValueError("outcome")
        code = _integer(row["exit_code"], "exit code")
        killed = row["killed"]
        if type(killed) is not bool or killed is not (code != 0):
            raise ValueError("killed")
        if row["equivalent"] is not False:
            raise ValueError("equivalent")
        summary = row["summary"]
        if type(summary) is not str:
            raise ValueError("summary")
        failing = row["first_failure"]
        if type(failing) is not str or (failing and not failing.startswith("FAILED")):
            raise ValueError("first failure")
        digest = _digest_text(row["replacement_sha256"], "replacement")
        checked[name] = {
            "killed": killed,
            "equivalent": False,
            "exit_code": code,
            "summary": summary,
            "first_failure": failing,
            "replacement_sha256": digest,
        }
    return _encode(checked)


def archive_probe(
    source: object, mutants: object, run: Callable[[str, str], object]
) -> bytes:
    """The archived-tree mutation probe of 0059, baseline required to pass.

    Ports the loop of ocor-dev-0059/repair1/mutation_probe.py: the table is
    walked in order, each mutant is applied to the original source (never to
    an already mutated text) and run; then the unmutated source is run as the
    baseline and a non-zero exit is a failure. The process stays outside:
    ``run`` receives a name and the source and returns ``(exit_code, stdout)``.
    Returns the source document.
    """
    if type(source) is not str:
        raise ValueError("source")
    table = _row(mutants, "mutants")
    if not callable(run):
        raise ValueError("run")
    results: Row = {}
    for name, value in table.items():
        if type(name) is not str or not name:
            raise ValueError("mutant name")
        old, new = _mutant(value)
        code, stdout = _archive_attempt(run(name, mutant_source(source, old, new)))
        results[name] = archive_probe_outcome(
            code, stdout, replacement_digest(old, new)
        )
    baseline, _ = _archive_attempt(run("baseline", source))
    _require(baseline == 0, "baseline")
    return archive_probe_document(results)


_EXIT_READ_NAMES = ("guards", "mermaid", "plan")


def exit_read_rows(base: object, read: Callable[[str], object]) -> list[Row]:
    """The three recorded exit codes of REM-0069's pregate, read under base.

    Ports the loop of ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py
    (SHA-256 a75a106f44eec739a18ce9aa8b880b6c495d8dfea1ad1fda875c8d8bb668b7e9;
    the pregate-eaae5f0 copy differs only in the base directory): for guards,
    mermaid and plan the source checks ``path.is_file()``, reads
    ``path.read_text(encoding="utf-8").strip()`` when present and records None
    otherwise, with the absence flag. The filesystem stays outside: ``read``
    receives ``str(base / f"{name}.exit")`` and returns the text, or None when
    the file is absent. The path is built with PurePosixPath, equal on Linux
    to the source's Path.
    """
    root = _text(base, "base")
    if not callable(read):
        raise ValueError("read")
    rows: list[Row] = []
    for name in _EXIT_READ_NAMES:
        path = str(PurePosixPath(root) / f"{name}.exit")
        content = read(path)
        if content is None:
            rows.append(
                {
                    "content": None,
                    "exit_file_absent": True,
                    "name": name,
                    "path": path,
                }
            )
        elif type(content) is str:
            rows.append(
                {
                    "content": content.strip(),
                    "exit_file_absent": False,
                    "name": name,
                    "path": path,
                }
            )
        else:
            raise ValueError("content")
    return rows


def exit_read_document(rows: object) -> bytes:
    """The exit-read document of REM-0069's pregate, in canonical order.

    Ports ``print(json.dumps(rows, indent=2, sort_keys=True))`` of
    ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py: every row is
    validated closed (exactly the four fields, a boolean absence flag
    consistent with the content, a non-empty name and path) and serialized
    sorted with two-space indentation and a final newline.
    """
    if not isinstance(rows, list):
        raise ValueError("rows")
    checked: list[Row] = []
    for row in rows:
        item = _row(row, "row")
        if set(item) != {"content", "exit_file_absent", "name", "path"}:
            raise ValueError("row")
        name = _text(item["name"], "name")
        path = _text(item["path"], "path")
        absent = item["exit_file_absent"]
        if type(absent) is not bool:
            raise ValueError("exit file absent")
        content = item["content"]
        if content is not None and type(content) is not str:
            raise ValueError("content")
        if absent is not (content is None):
            raise ValueError("content")
        checked.append(
            {
                "content": content,
                "exit_file_absent": absent,
                "name": name,
                "path": path,
            }
        )
    return _encode(checked)


_RVW03_OUTCOMES = (
    "P1_forged_grant_unregistered_approvers",
    "P2_workload_principal_as_approver_at_grant",
    "P3_expired_grant_with_caller_backdated_at",
    "P3_grant_at_caller_future_dated",
    "P5_expiry_boundary_exact",
    "P5_revoked",
    "X1_capability_outside_scope",
)
_RVW03_FLAGS = (
    "P2_grant_signature_has_requester_param",
    "P4_renew_api_present",
    "X2_grant_has_named_capabilities_field",
)
_RVW03_TTL = "P4_ttl_16min"
_RVW03_REASON = re.compile(r"[A-Za-z0-9_.-]+")


def rvw03_outcome(error: str | None) -> str:
    """The ``outcome`` helper of the RVW-03 probe on an observed error.

    Ports rvw03-audit-20261012/probe.py: ``"AUTHORIZED"`` when the call
    raises nothing, ``"REFUSED:" + e.reason_code`` when it raises
    SafetyError. The call arrives as data: None means no error, a string is
    the reason code.
    """
    if error is None:
        return "AUTHORIZED"
    return "REFUSED:" + _text(error, "error")


def requester_parameter_present(names: object) -> bool:
    """``"requester" in ctl.grant.__code__.co_varnames`` of the RVW-03 probe."""
    return "requester" in _texts(names, "names")


def renew_api_present(names: object) -> bool:
    """``any("renew" in n or "extend" in n for n in dir(ctl))`` of the probe."""
    return any("renew" in name or "extend" in name for name in _texts(names, "names"))


def rvw03_ttl_outcome(constructed: bool) -> str:
    """The ``P4_ttl_16min`` result: a sixteen-minute grant at construction.

    Ports the try/except of the probe around
    ``BreakGlassGrant(..., ttl=timedelta(minutes=16))``: "CONSTRUCTED" when
    nothing is raised, "REFUSED:ValueError" when ValueError is.
    """
    if type(constructed) is not bool:
        raise ValueError("constructed")
    return "CONSTRUCTED" if constructed else "REFUSED:ValueError"


def _rvw03_value(key: str, value: object) -> None:
    if key in _RVW03_OUTCOMES:
        if not isinstance(value, str):
            raise ValueError(key)
        if value != "AUTHORIZED":
            if not value.startswith("REFUSED:"):
                raise ValueError(key)
            if _RVW03_REASON.fullmatch(value[len("REFUSED:") :]) is None:
                raise ValueError(key)
    elif key in _RVW03_FLAGS:
        if type(value) is not bool:
            raise ValueError(key)
    elif value not in ("CONSTRUCTED", "REFUSED:ValueError"):
        raise ValueError(key)


def rvw03_document(results: object) -> bytes:
    """The probe's printed document: validated results in canonical order.

    Ports ``print(json.dumps(results, indent=2, sort_keys=True))`` of
    rvw03-audit-20261012/probe.py. The mapping carries exactly the eleven
    keys the probe sets: seven outcome strings, three booleans and the TTL
    result. An outcome is "AUTHORIZED" or "REFUSED:<reason code>"; the TTL
    result is "CONSTRUCTED" or "REFUSED:ValueError".
    """
    row = _row(results, "results")
    if set(row) != set(_RVW03_OUTCOMES) | set(_RVW03_FLAGS) | {_RVW03_TTL}:
        raise ValueError("results")
    checked: Row = {}
    for key in sorted(row):
        _rvw03_value(key, row[key])
        checked[key] = row[key]
    return _encode(checked)


FUSEKI_SCOPE = "READ_ONLY_ARTIFACT_ID; not an executed bootstrap"
_FUSEKI_IDENTITY_FIELDS = frozenset(
    {"expected_image_id", "observed_image_id", "scope", "status"}
)


def fuseki_expected_image_id(lock: object) -> str:
    """The Fuseki image id the services lock expects.

    Ports the lookup of
    repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py:
    ``next(s for s in lock['services'] if s['id'] == 'fuseki')`` and
    ``'sha256:' + entry['build']['output_sha256']``. The lock arrives as
    data; every service is validated (a non-empty string id and a
    64-character lowercase hexadecimal build digest) and exactly one Fuseki
    entry must exist, so a missing or duplicated entry is rejected instead
    of silently taking the first or raising StopIteration.
    """
    services = _row(lock, "lock").get("services")
    if not isinstance(services, list) or not services:
        raise ValueError("services")
    found: list[str] = []
    for value in services:
        service = _row(value, "service")
        name = _text(service.get("id"), "service id")
        build = _row(service.get("build"), "build")
        digest = build.get("output_sha256")
        if not _digest(digest):
            raise ValueError("output sha256")
        if name == "fuseki":
            found.append(str(digest))
    if len(found) != 1:
        raise ValueError("fuseki entry")
    return "sha256:" + found[0]


def fuseki_identity(lock: object, observed: object) -> Row:
    """The local Fuseki identity document from the lock and an observation.

    The observation is the already captured
    ``docker image inspect ocor/jena-fuseki:6.2.0 --format '{{.Id}}'`` output,
    stripped by the caller: a non-empty string without whitespace. The
    document carries the PASS/FAIL comparison, both ids and the source's
    read-only scope note.
    """
    image = _text(observed, "observed image id")
    if any(character.isspace() for character in image):
        raise ValueError("observed image id")
    expected = fuseki_expected_image_id(lock)
    return {
        "expected_image_id": expected,
        "observed_image_id": image,
        "scope": FUSEKI_SCOPE,
        "status": "PASS" if image == expected else "FAIL",
    }


def _fuseki_identity(value: object) -> Row:
    row = _row(value, "identity")
    if set(row) != _FUSEKI_IDENTITY_FIELDS:
        raise ValueError("identity")
    status = _text(row["status"], "status")
    if status not in ("PASS", "FAIL"):
        raise ValueError("status")
    expected = _text(row["expected_image_id"], "expected image id")
    observed = _text(row["observed_image_id"], "observed image id")
    if _text(row["scope"], "scope") != FUSEKI_SCOPE:
        raise ValueError("scope")
    if (status == "PASS") != (expected == observed):
        raise ValueError("status")
    return {
        "expected_image_id": expected,
        "observed_image_id": observed,
        "scope": FUSEKI_SCOPE,
        "status": status,
    }


def fuseki_identity_document(identity: object) -> bytes:
    """The printed identity document of the local Fuseki check.

    Ports ``print(json.dumps({...}, indent=2, sort_keys=True))``: the row is
    validated closed and serialized in canonical order with a final newline.
    """
    return _encode(_fuseki_identity(identity))


def fuseki_identity_exit_code(identity: object) -> int:
    """``sys.exit(0 if observed == expected else 1)`` of the Fuseki check."""
    return 0 if _fuseki_identity(identity)["status"] == "PASS" else 1


def receipt_event_ids_digest(ids: object) -> str:
    """Digest of a receipt's replayed event ids.

    Ports ``hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode())
    .hexdigest()`` of repair0049c8/red_probe.py. The ids arrive as data: a
    list of non-empty strings, possibly empty. The JSON text keeps the
    source's default ``ensure_ascii=True`` and the compact separators.
    """
    values = _strings(ids, "event ids")
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def receipt_case_event_ids(sealed: object) -> Row:
    """The six counterexample event-id lists of the 0049 receipt probe.

    Ports the ``cases`` mapping of repair0049c8/red_probe.py: the sealed
    list is ``canonical`` and, extended with ``evt-del-d``, ``addition``;
    the other four cases are the source's fixed lists, unchanged by the
    sealed value. Values are equal to the source's; list identity is not
    preserved. A sealed value that is not a list of non-empty strings is
    rejected with ``ValueError`` instead of the source's later failure.
    """
    ids = _strings(sealed, "sealed event ids")
    return {
        "canonical": list(ids),
        "middle_swap": ["evt-del-a", "evt-del-B", "evt-del-c"],
        "foreign_nonfinal": ["evt-del-FOREIGN", "evt-del-a", "evt-del-c"],
        "omission": ["evt-del-B", "evt-del-c"],
        "addition": [*ids, "evt-del-d"],
        "duplication": ["evt-del-B", "evt-del-B", "evt-del-c"],
    }


def receipt_probe_memory(sealed: object) -> Row:
    """The sealed-memory document the 0049 receipt probe feeds the agent.

    Ports the ``memory`` literal of repair0049c8/red_probe.py: three journal
    entries at deletion epoch 9 with the last event ``evt-del-c`` and the
    digest of the sealed list, matching deletion epochs, and two live items.
    As in the source, ``entries``, the epochs and ``last_event_id`` are
    fixed values and only the digest depends on the sealed list.
    """
    ids = _strings(sealed, "sealed event ids")
    return {
        "status": "PRESENT",
        "journalCheckpoints": {
            "entries": 3,
            "max_deletion_epoch": 9,
            "last_event_id": "evt-del-c",
            "event_ids_digest": receipt_event_ids_digest(ids),
        },
        "deletionEpochs": {"journal_max": 9, "metadata_max": 9},
        "liveItems": {"count": 2, "ids_digest": "b" * 64, "scope_digest": "c" * 64},
    }


def receipt_probe_gate() -> Row:
    """The recovery gate the 0049 receipt probe feeds the agent.

    Ports the ``gate`` literal of repair0049c8/red_probe.py: the projection
    drift check and the watermark both pass on matching counts. Each call
    returns a fresh structure, so a caller cannot mutate the shared value.
    """
    return {
        "projection_drift_or_stale_deletion_epoch": {
            "pass": True,
            "detail": {
                "journal_max": 9,
                "metadata_max": 9,
                "missing_live": [],
                "version_drift": [],
            },
        },
        "watermark": {
            "pass": True,
            "detail": {"index_items": 2, "live_metadata_items": 2},
        },
    }


CYCLE11_CODE_HEAD = "c03073f7dfad399f6e07ae45ac9a8780ee0f8f97"
CYCLE11_ARGV_REQUEST = "1ffdbaaf23a82753df87c136989c51e23bffe40b"
CYCLE11_INOTIFY_REQUEST = "3b1ecc02b8e732ee8d2bdc5c9a5c8b64385aa56c"


def _scan_string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} is not a non-empty string")
    return value


def _scan_mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    return value


def _scan_list(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{field} is not a list")
    return value


def _scan_field(value: Mapping[str, object], key: str, field: str) -> object:
    if key not in value:
        raise ValueError(f"{field}.{key} is missing")
    return value[key]


def _scan_mappings(value: object, field: str) -> list[Mapping[str, object]]:
    return [_scan_mapping(item, f"{field}[]") for item in _scan_list(value, field)]


def _scan_strings(value: object, field: str) -> list[str]:
    return [_scan_string(item, f"{field}[]") for item in _scan_list(value, field)]


def _scan_same(
    label: str, left: object, right: object, errors: list[str], compared: list[int]
) -> None:
    compared[0] += 1
    if left != right:
        errors.append(f"{label} disagrees: {left!r} != {right!r}")


def _scan_applied(
    value: Mapping[str, Mapping[str, object]], key: str
) -> Mapping[str, object]:
    if key not in value:
        raise ValueError(f"applied decision {key} is missing")
    return value[key]


def role_scan_cycle11(record: object, head: object) -> Row:
    """Role-coherence scan of the REM-0063 cycle-11 record alignment.

    Ported from row 286 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle11/role_scan_cycle11.py``, SHA-256
    ``81e7a6fa12c51817d443782a168aa42f66e0910690dbe50b62873d3d3dda7119``.
    The source reads a record file and a head from the command line, compares
    facts the record states in more than one place and prints a summary. Only
    the comparison is transferred: the caller supplies the decoded record and
    the head, and receives the head, the number of compared fields and the
    errors. The scan does not read the input-robustness self-check metadata.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    head_text = _scan_string(head, "head")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    same("cycle11 implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")

    excluded = set(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    implementer_providers = {
        _scan_string(item.get("provider"), "roles.implementers[].provider")
        for item in listed
    }
    role_history = _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    )
    reviewer_providers = {
        _scan_string(
            _scan_field(item, "provider", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].provider",
        )
        for item in role_history
    }
    preventive = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"),
        "roles.preventive_reviewer",
    )
    reviewer_providers.add(
        _scan_string(
            _scan_field(preventive, "provider", "roles.preventive_reviewer"),
            "roles.preventive_reviewer.provider",
        )
    )
    final_verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    assigned = _scan_string(
        _scan_field(final_verifier, "provider", "roles.final_verifier"),
        "roles.final_verifier.provider",
    )
    for provider in sorted(implementer_providers):
        same(f"excluded contains implementer {provider}", provider in excluded, True)
    for provider in sorted(reviewer_providers):
        if provider == assigned:
            same(
                f"assigned verifier {provider} is not an implementer",
                provider in implementer_providers,
                False,
            )
            same(
                f"assigned verifier {provider} stays out of the excluded list",
                provider in excluded,
                False,
            )
        else:
            same(f"excluded contains reviewer {provider}", provider in excluded, True)

    history = _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    )
    by_request: dict[str, Mapping[str, object]] = {}
    for item in role_history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        if request_id in by_request:
            errors.append(f"duplicate role history {request_id}")
        by_request[request_id] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        if request_id in seen:
            errors.append(f"duplicate history request {request_id}")
        seen.add(request_id)
        other = by_request.get(request_id)
        if other is None:
            errors.append(f"history request {request_id} missing from roles")
            continue
        same(
            f"history {request_id} result",
            _scan_field(item, "result", "preventive_review_history[]"),
            _scan_field(other, "result", "roles.preventive_review_history[]"),
        )
        same(
            f"history {request_id} reviewed_head",
            _scan_field(item, "reviewed_head", "preventive_review_history[]"),
            _scan_field(other, "reviewed_head", "roles.preventive_review_history[]"),
        )
        reviewer = _scan_mapping(
            _scan_field(item, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        for label in ("agent", "model", "provider", "reserve"):
            same(
                f"history {request_id} {label}",
                _scan_field(reviewer, label, "preventive_review_history[].reviewer"),
                _scan_field(other, label, "roles.preventive_review_history[]"),
            )
    same("history request ids", set(by_request), seen)

    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")

    repair11 = _scan_mapping(
        _scan_field(document, "repair_cycle_11", "record"), "repair_cycle_11"
    )
    alignment = _scan_mapping(
        _scan_field(repair11, "record_alignment", "repair_cycle_11"),
        "repair_cycle_11.record_alignment",
    )
    same(
        "alignment code head",
        _scan_field(alignment, "code_head", "repair_cycle_11.record_alignment"),
        CYCLE11_CODE_HEAD,
    )
    same("argv head", head_text, CYCLE11_CODE_HEAD)
    repair10 = _scan_mapping(
        _scan_field(document, "repair_cycle_10", "record"), "repair_cycle_10"
    )
    lane = _scan_mapping(
        _scan_field(repair10, "lane_argv_decision_request", "repair_cycle_10"),
        "repair_cycle_10.lane_argv_decision_request",
    )
    inotify = _scan_mapping(
        _scan_field(repair10, "inotify_instances_decision", "repair_cycle_10"),
        "repair_cycle_10.inotify_instances_decision",
    )
    applied: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(repair10, "decisions_applied", "repair_cycle_10"),
        "repair_cycle_10.decisions_applied",
    ):
        ident = _scan_string(
            _scan_field(item, "id", "repair_cycle_10.decisions_applied[]"),
            "repair_cycle_10.decisions_applied[].id",
        )
        applied[ident.split(" ", 1)[0]] = item
    same(
        "lane status",
        _scan_field(lane, "status", "lane_argv_decision_request"),
        "DECIDED_AND_APPLIED",
    )
    same(
        "lane option",
        _scan_field(lane, "adopted_option", "lane_argv_decision_request"),
        "1",
    )
    same(
        "lane request",
        _scan_field(lane, "commit", "lane_argv_decision_request"),
        CYCLE11_ARGV_REQUEST,
    )
    argv = _scan_applied(applied, "REM-0063-CYCLE10-LANE-ARGV-LIMIT")
    same("lane applied option", _scan_field(argv, "adopted_options", "argv"), ["1"])
    same(
        "lane applied request",
        _scan_field(argv, "request_commit", "argv"),
        _scan_field(lane, "commit", "lane_argv_decision_request"),
    )
    same(
        "lane applied sha",
        _scan_field(argv, "request_sha256", "argv"),
        _scan_field(lane, "sha256", "lane_argv_decision_request"),
    )
    same(
        "inotify status",
        _scan_field(inotify, "status", "inotify_instances_decision"),
        "DECIDED_AND_APPLIED",
    )
    same(
        "inotify option",
        _scan_field(inotify, "adopted_option", "inotify_instances_decision"),
        "1",
    )
    same(
        "inotify request",
        _scan_field(inotify, "request_commit", "inotify_instances_decision"),
        CYCLE11_INOTIFY_REQUEST,
    )
    note = _scan_applied(applied, "REM-0063-CYCLE10-INOTIFY-INSTANCES")
    same("inotify applied option", _scan_field(note, "adopted_options", "note"), ["1"])
    same(
        "inotify applied request",
        _scan_field(note, "request_commit", "note"),
        _scan_field(inotify, "request_commit", "inotify_instances_decision"),
    )
    same(
        "inotify applied sha",
        _scan_field(note, "request_sha256", "note"),
        _scan_field(inotify, "request_sha256", "inotify_instances_decision"),
    )
    same(
        "decisions marked",
        _scan_field(alignment, "decisions_marked", "repair_cycle_11.record_alignment"),
        [
            "REM-0063-CYCLE10-LANE-ARGV-LIMIT",
            "REM-0063-CYCLE10-INOTIFY-INSTANCES",
        ],
    )
    commit_3ae = _scan_mapping(
        _scan_field(alignment, "commit_3ae28472", "repair_cycle_11.record_alignment"),
        "repair_cycle_11.record_alignment.commit_3ae28472",
    )
    red = _scan_mapping(
        _scan_field(commit_3ae, "campaign_red", "commit_3ae28472"),
        "commit_3ae28472.campaign_red",
    )
    same("campaign red id", _scan_field(red, "campaign", "campaign_red"), "8037040f14cc-1794928763")
    same("campaign red status", _scan_field(red, "status", "campaign_red"), "FAIL")
    diff_check = _scan_mapping(
        _scan_field(alignment, "git_diff_check", "repair_cycle_11.record_alignment"),
        "repair_cycle_11.record_alignment.git_diff_check",
    )
    same("diff check exit", _scan_field(diff_check, "exit_code", "git_diff_check"), 0)

    return {"head": head_text, "compared_fields": compared[0], "errors": errors}


CYCLE12_REQUEST = "OCOR-DEV-REM-0063-88ce3e0f2c59-pre"
CYCLE12_REVIEWED = "88ce3e0f2c59392a1e92b0e5e9b99ce278ac0906"
CYCLE12_OUTCOME = "d73e3da48da111a1093aee70cb55f7c270798a787a8308b9b16987b795ea5859"
CYCLE12_FINGERPRINT = "43fdba6d6bfd93bd215ea37cc3d28ea462341839"
CYCLE12_GREEN = "b1cd08324fa3f64a2c5f95fd4c4a9596a9c302ac"
CYCLE12_PRODUCTION_BRANCH = "5ffc19bddca6bf0176575191e6bc3f0d4ea717d8"


def role_scan_cycle12(record: object) -> Row:
    """Role-coherence scan of the REM-0063 cycle-12 record.

    Ported from row 287 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle12/role_scan_cycle12.py``, SHA-256
    ``fe35ddddbf5ce27a174e2958281c356edaaf6eed2e74ab5670fb406cea184ae1``.
    The source reads a record file from the command line, compares facts the
    record states in more than one place and prints a summary. Only the
    comparison is transferred: the caller supplies the decoded record and
    receives the number of compared fields and the errors. The handler does
    not take an head, because the source does not read one.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    same("cycle12 implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    same("fingerprint commit", document.get("commit"), CYCLE12_FINGERPRINT)
    scope = implementer.get("scope", "")
    if not isinstance(scope, str):
        raise ValueError("implementer.scope is not a string")
    same("scope names the green", CYCLE12_GREEN in scope, True)

    reviewer = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"), "roles.preventive_reviewer"
    )
    same("reviewer.agent", reviewer.get("agent"), "Cursor CLI")
    same("reviewer.model", reviewer.get("model"), "cursor-grok-4.6-xhigh")
    same("reviewer.provider", reviewer.get("provider"), "xAI")
    same("reviewer.reserve", reviewer.get("reserve"), True)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12_REQUEST)
    same("reviewer.status", reviewer.get("status"), "NO_BLOCKING_FINDINGS")

    historical = _scan_mapping(
        _scan_field(
            roles, "historical_preventive_reviewer_before_cycle12_record", "roles"
        ),
        "roles.historical_preventive_reviewer_before_cycle12_record",
    )
    same("historical reviewer model", historical.get("model"), "claude-fable-5-2")
    same("historical reviewer provider", historical.get("provider"), "Anthropic")

    verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    same("verifier.agent", verifier.get("agent"), "Claude Code")
    same("verifier.model", verifier.get("model"), "claude-opus-5-5")
    same("verifier.provider", verifier.get("provider"), "Anthropic")
    same(
        "verifier differs from reviewer",
        verifier.get("provider") != reviewer.get("provider"),
        True,
    )

    excluded = set(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        by_request[request_id] = item
    top: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        top[request_id] = item
    same("history ids", set(by_request), set(top))
    same("cycle11 request in roles history", CYCLE12_REQUEST in by_request, True)
    if CYCLE12_REQUEST not in by_request or CYCLE12_REQUEST not in top:
        raise ValueError(f"request {CYCLE12_REQUEST} is missing from the review history")
    role_item = by_request[CYCLE12_REQUEST]
    top_item = top[CYCLE12_REQUEST]
    same(
        "history result",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "history result matches",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        _scan_field(top_item, "result", "preventive_review_history[]"),
    )
    same(
        "history head",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        CYCLE12_REVIEWED,
    )
    same(
        "history head matches",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        _scan_field(top_item, "reviewed_head", "preventive_review_history[]"),
    )
    reviewer_of_top = _scan_mapping(
        _scan_field(top_item, "reviewer", "preventive_review_history[]"),
        "preventive_review_history[].reviewer",
    )
    same(
        "history agent",
        _scan_field(role_item, "agent", "roles.preventive_review_history[]"),
        _scan_field(reviewer_of_top, "agent", "preventive_review_history[].reviewer"),
    )
    same(
        "history model",
        _scan_field(role_item, "model", "roles.preventive_review_history[]"),
        _scan_field(reviewer_of_top, "model", "preventive_review_history[].reviewer"),
    )
    same(
        "history provider",
        _scan_field(role_item, "provider", "roles.preventive_review_history[]"),
        _scan_field(reviewer_of_top, "provider", "preventive_review_history[].reviewer"),
    )
    same(
        "history reserve",
        _scan_field(role_item, "reserve", "roles.preventive_review_history[]"),
        _scan_field(reviewer_of_top, "reserve", "preventive_review_history[].reviewer"),
    )
    same(
        "outcome sha",
        _scan_field(top_item, "outcome_sha256", "preventive_review_history[]"),
        CYCLE12_OUTCOME,
    )
    repair11 = _scan_mapping(
        _scan_field(document, "repair_cycle_11", "record"), "repair_cycle_11"
    )
    prior = _scan_mapping(
        _scan_field(repair11, "preventive_review", "repair_cycle_11"),
        "repair_cycle_11.preventive_review",
    )
    same(
        "cycle11 block request",
        _scan_field(prior, "request_id", "repair_cycle_11.preventive_review"),
        CYCLE12_REQUEST,
    )
    same(
        "cycle11 block result",
        _scan_field(prior, "result", "repair_cycle_11.preventive_review"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "cycle11 block head",
        _scan_field(prior, "reviewed_head", "repair_cycle_11.preventive_review"),
        CYCLE12_REVIEWED,
    )
    same(
        "cycle11 block outcome",
        _scan_field(prior, "outcome_sha256", "repair_cycle_11.preventive_review"),
        CYCLE12_OUTCOME,
    )

    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")

    cycle12 = _scan_mapping(
        _scan_field(document, "repair_cycle_12", "record"), "repair_cycle_12"
    )
    green = _scan_mapping(
        _scan_field(cycle12, "green", "repair_cycle_12"), "repair_cycle_12.green"
    )
    same(
        "visit key",
        _scan_field(cycle12, "visit_key", "repair_cycle_12"),
        "(node, base, registry identity)",
    )
    same("vf008", _scan_field(cycle12, "vf008", "repair_cycle_12"), "TRACKED_NOT_FIXED")
    same(
        "campaign",
        _scan_field(cycle12, "qualifying_campaign", "repair_cycle_12"),
        "NOT_EXECUTED",
    )
    same("green", _scan_field(green, "commit", "repair_cycle_12.green"), CYCLE12_GREEN)
    same(
        "production unmoved",
        _scan_field(green, "production_unmoved", "repair_cycle_12.green"),
        True,
    )
    same(
        "production branch",
        _scan_field(green, "production_branch", "repair_cycle_12.green"),
        CYCLE12_PRODUCTION_BRANCH,
    )
    alignment = _scan_mapping(
        _scan_field(repair11, "record_alignment", "repair_cycle_11"),
        "repair_cycle_11.record_alignment",
    )
    same(
        "cycle11 code head",
        _scan_field(alignment, "code_head", "repair_cycle_11.record_alignment"),
        CYCLE11_CODE_HEAD,
    )
    diff_check = _scan_mapping(
        _scan_field(alignment, "git_diff_check", "repair_cycle_11.record_alignment"),
        "repair_cycle_11.record_alignment.git_diff_check",
    )
    same(
        "cycle11 diff exit",
        _scan_field(diff_check, "exit_code", "git_diff_check"),
        0,
    )

    return {"compared_fields": compared[0], "errors": errors}


CYCLE12_REVIEW_REQUEST = "OCOR-DEV-REM-0063-49fc2d1adf0b-pre"
CYCLE12_REVIEW_REVIEWED = "49fc2d1adf0b5fa5107087675264addf4279002f"
CYCLE12_REVIEW_OUTCOME = (
    "ae501632a3a46ae5e17dca796f16a5c10878054c3b9bff3d0571a7cf2b59f8e0"
)
CYCLE12_REVIEW_REQUEST_11 = "OCOR-DEV-REM-0063-88ce3e0f2c59-pre"
CYCLE12_REVIEW_REVIEWED_11 = "88ce3e0f2c59392a1e92b0e5e9b99ce278ac0906"
CYCLE12_REVIEW_OUTCOME_11 = (
    "d73e3da48da111a1093aee70cb55f7c270798a787a8308b9b16987b795ea5859"
)
CYCLE12_REVIEW_FINGERPRINT = "43fdba6d6bfd93bd215ea37cc3d28ea462341839"
CYCLE12_REVIEW_GREEN = "b1cd08324fa3f64a2c5f95fd4c4a9596a9c302ac"
CYCLE12_REVIEW_CODE_HEAD = "da754e862a2c2fba621cf5d4534fcc5396299b6a"
CYCLE12_REVIEW_CODE11 = "c03073f7dfad399f6e07ae45ac9a8780ee0f8f97"
CYCLE12_REVIEW_SCHEMA_RED = (
    "8d09f40dd57b693205a471b89c981788fda300ba47ec4c32cea9e155c1963032"
)
CYCLE12_REVIEW_PRODUCTION_BRANCH = "5ffc19bddca6bf0176575191e6bc3f0d4ea717d8"
CYCLE12_REVIEW_SCHEMA_COMMIT = "bc6af772c09eabad698e4ac97fec425556a4466f"


def role_scan_cycle12_review(record: object) -> Row:
    """Role-coherence scan after the REM-0063 cycle-12 review disposal.

    Ported from row 288 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle12/role_scan_cycle12_review.py``, SHA-256
    ``da00cc69e6c8bb8abd4558392267a0d59e7eac1d14a99328cb856e9a825c8db5``.
    The source reads a record file from the command line, compares facts the
    record states in more than one place and prints a summary. Only the
    comparison is transferred: the caller supplies the decoded record and
    receives the number of compared fields and the errors. The handler does
    not take an head, because the source does not read one.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    scope = implementer.get("scope", "")
    if not isinstance(scope, str):
        raise ValueError("implementer.scope is not a string")
    same("cycle12 implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    same("fingerprint commit", document.get("commit"), CYCLE12_REVIEW_FINGERPRINT)
    same("scope names the green", CYCLE12_REVIEW_GREEN in scope, True)
    same("scope names the code head", CYCLE12_REVIEW_CODE_HEAD in scope, True)
    same(
        "scope names no production change",
        "No production file changes in this commit." in scope,
        True,
    )
    same("scope names P5", "P5 is not applied." in scope, True)
    same("scope names VF-008", "VF-008 is not corrected." in scope, True)
    same(
        "scope names the allowlist",
        "The plan-validator allowlist is not extended." in scope,
        True,
    )

    reviewer = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"), "roles.preventive_reviewer"
    )
    same("reviewer.agent", reviewer.get("agent"), "Claude Code")
    same("reviewer.model", reviewer.get("model"), "claude-fable-5-2")
    same("reviewer.provider", reviewer.get("provider"), "Anthropic")
    same("reviewer.reserve", reviewer.get("reserve"), False)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12_REVIEW_REQUEST)
    same("reviewer.status", reviewer.get("status"), "BLOCKING_FINDINGS")
    same("reviewer.head", reviewer.get("reviewed_head"), CYCLE12_REVIEW_REVIEWED)
    same("reviewer.outcome", reviewer.get("outcome_sha256"), CYCLE12_REVIEW_OUTCOME)

    historical = _scan_mapping(
        _scan_field(
            roles,
            "historical_preventive_reviewer_before_cycle12_review_disposal",
            "roles",
        ),
        "roles.historical_preventive_reviewer_before_cycle12_review_disposal",
    )
    same("historical reviewer agent", historical.get("agent"), "Cursor CLI")
    same(
        "historical reviewer model",
        historical.get("model"),
        "cursor-grok-4.6-xhigh",
    )
    same("historical reviewer provider", historical.get("provider"), "xAI")
    same("historical reviewer reserve", historical.get("reserve"), True)
    same(
        "historical reviewer request",
        historical.get("request_id"),
        CYCLE12_REVIEW_REQUEST_11,
    )

    verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    same("verifier.agent", verifier.get("agent"), "Claude Code")
    same("verifier.model", verifier.get("model"), "claude-opus-5-5")
    same("verifier.provider", verifier.get("provider"), "Anthropic")
    same(
        "verifier same provider different model",
        verifier.get("provider") == reviewer.get("provider")
        and verifier.get("model") != reviewer.get("model"),
        True,
    )
    limits = verifier.get("independence_limits", "")
    if not isinstance(limits, str):
        raise ValueError("roles.final_verifier.independence_limits is not a string")
    same("limits name the same provider", "same provider" in limits, True)
    same("limits name a different model", "different model" in limits, True)

    excluded = set(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        by_request[request_id] = item
    top: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        top[request_id] = item
    same("history ids", set(by_request), set(top))
    same("cycle12 request in roles history", CYCLE12_REVIEW_REQUEST in by_request, True)
    same(
        "cycle11 request in roles history",
        CYCLE12_REVIEW_REQUEST_11 in by_request,
        True,
    )
    same("cycle12 request in top history", CYCLE12_REVIEW_REQUEST in top, True)
    same("cycle11 request in top history", CYCLE12_REVIEW_REQUEST_11 in top, True)
    if CYCLE12_REVIEW_REQUEST not in by_request or CYCLE12_REVIEW_REQUEST not in top:
        raise ValueError(
            f"request {CYCLE12_REVIEW_REQUEST} is missing from the review history"
        )
    role_item = by_request[CYCLE12_REVIEW_REQUEST]
    top_item = top[CYCLE12_REVIEW_REQUEST]
    top_reviewer = _scan_mapping(
        _scan_field(top_item, "reviewer", "preventive_review_history[]"),
        "preventive_review_history[].reviewer",
    )
    same(
        "history result",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        "BLOCKING_FINDINGS",
    )
    same(
        "history result matches",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        _scan_field(top_item, "result", "preventive_review_history[]"),
    )
    same(
        "history head",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        CYCLE12_REVIEW_REVIEWED,
    )
    same(
        "history head matches",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        _scan_field(top_item, "reviewed_head", "preventive_review_history[]"),
    )
    same(
        "history agent",
        _scan_field(role_item, "agent", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "agent", "preventive_review_history[].reviewer"),
    )
    same(
        "history model",
        _scan_field(role_item, "model", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "model", "preventive_review_history[].reviewer"),
    )
    same(
        "history provider",
        _scan_field(role_item, "provider", "roles.preventive_review_history[]"),
        _scan_field(
            top_reviewer, "provider", "preventive_review_history[].reviewer"
        ),
    )
    same(
        "history reserve",
        _scan_field(role_item, "reserve", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "reserve", "preventive_review_history[].reviewer"),
    )
    same(
        "outcome sha",
        _scan_field(top_item, "outcome_sha256", "preventive_review_history[]"),
        CYCLE12_REVIEW_OUTCOME,
    )
    cycle11 = by_request.get(CYCLE12_REVIEW_REQUEST_11)
    cycle11_top = top.get(CYCLE12_REVIEW_REQUEST_11)
    if cycle11 is None or cycle11_top is None:
        raise ValueError(
            f"request {CYCLE12_REVIEW_REQUEST_11} is missing from the review history"
        )
    same(
        "cycle11 history result",
        _scan_field(cycle11, "result", "roles.preventive_review_history[]"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "cycle11 history result matches",
        _scan_field(cycle11, "result", "roles.preventive_review_history[]"),
        _scan_field(cycle11_top, "result", "preventive_review_history[]"),
    )
    same(
        "cycle11 history head",
        _scan_field(cycle11, "reviewed_head", "roles.preventive_review_history[]"),
        CYCLE12_REVIEW_REVIEWED_11,
    )
    same(
        "cycle11 outcome",
        _scan_field(cycle11_top, "outcome_sha256", "preventive_review_history[]"),
        CYCLE12_REVIEW_OUTCOME_11,
    )
    repair11 = _scan_mapping(
        _scan_field(document, "repair_cycle_11", "record"), "repair_cycle_11"
    )
    prior = _scan_mapping(
        _scan_field(repair11, "preventive_review", "repair_cycle_11"),
        "repair_cycle_11.preventive_review",
    )
    same(
        "cycle11 block request",
        _scan_field(prior, "request_id", "repair_cycle_11.preventive_review"),
        CYCLE12_REVIEW_REQUEST_11,
    )
    same(
        "cycle11 block result",
        _scan_field(prior, "result", "repair_cycle_11.preventive_review"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "cycle11 block head",
        _scan_field(prior, "reviewed_head", "repair_cycle_11.preventive_review"),
        CYCLE12_REVIEW_REVIEWED_11,
    )
    same(
        "cycle11 block outcome",
        _scan_field(prior, "outcome_sha256", "repair_cycle_11.preventive_review"),
        CYCLE12_REVIEW_OUTCOME_11,
    )

    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")

    cycle12 = _scan_mapping(
        _scan_field(document, "repair_cycle_12", "record"), "repair_cycle_12"
    )
    green = _scan_mapping(
        _scan_field(cycle12, "green", "repair_cycle_12"), "repair_cycle_12.green"
    )
    same(
        "visit key",
        _scan_field(cycle12, "visit_key", "repair_cycle_12"),
        "(node, base, registry identity)",
    )
    same("vf008", _scan_field(cycle12, "vf008", "repair_cycle_12"), "TRACKED_NOT_FIXED")
    same(
        "campaign",
        _scan_field(cycle12, "qualifying_campaign", "repair_cycle_12"),
        "NOT_EXECUTED",
    )
    same("green", _scan_field(green, "commit", "repair_cycle_12.green"), CYCLE12_REVIEW_GREEN)
    same(
        "production unmoved",
        _scan_field(green, "production_unmoved", "repair_cycle_12.green"),
        True,
    )
    same(
        "production branch",
        _scan_field(green, "production_branch", "repair_cycle_12.green"),
        CYCLE12_REVIEW_PRODUCTION_BRANCH,
    )
    red = _scan_mapping(
        _scan_field(cycle12, "red", "repair_cycle_12"), "repair_cycle_12.red"
    )
    schema = _scan_mapping(
        _scan_field(red, "schema_graph", "repair_cycle_12.red"),
        "repair_cycle_12.red.schema_graph",
    )
    same("schema red sha", schema.get("raw_sha256"), CYCLE12_REVIEW_SCHEMA_RED)
    same("schema red commit", schema.get("commit"), CYCLE12_REVIEW_SCHEMA_COMMIT)
    disposal = _scan_mapping(
        _scan_field(cycle12, "review_disposal", "repair_cycle_12"),
        "repair_cycle_12.review_disposal",
    )
    same("disposal head", disposal.get("head"), CYCLE12_REVIEW_CODE_HEAD)
    drift = _scan_mapping(
        _scan_field(disposal, "drift", "repair_cycle_12.review_disposal"),
        "repair_cycle_12.review_disposal.drift",
    )
    same("disposal drift", _scan_field(drift, "status", "drift"), "FAIL")
    same("disposal drift count", _scan_field(drift, "drifted_inputs", "drift"), 3)
    alignment = _scan_mapping(
        _scan_field(repair11, "record_alignment", "repair_cycle_11"),
        "repair_cycle_11.record_alignment",
    )
    same(
        "cycle11 code head",
        _scan_field(alignment, "code_head", "repair_cycle_11.record_alignment"),
        CYCLE12_REVIEW_CODE11,
    )
    diff_check = _scan_mapping(
        _scan_field(alignment, "git_diff_check", "repair_cycle_11.record_alignment"),
        "repair_cycle_11.record_alignment.git_diff_check",
    )
    same(
        "cycle11 diff exit",
        _scan_field(diff_check, "exit_code", "git_diff_check"),
        0,
    )

    return {"compared_fields": compared[0], "errors": errors}


CYCLE12C_REQUEST = "OCOR-DEV-REM-0063-49fc2d1adf0b-pre"
CYCLE12C_REVIEWED = "49fc2d1adf0b5fa5107087675264addf4279002f"
CYCLE12C_OUTCOME = "ae501632a3a46ae5e17dca796f16a5c10878054c3b9bff3d0571a7cf2b59f8e0"
CYCLE12C_REQUEST_11 = "OCOR-DEV-REM-0063-88ce3e0f2c59-pre"
CYCLE12C_REVIEWED_11 = "88ce3e0f2c59392a1e92b0e5e9b99ce278ac0906"
CYCLE12C_OUTCOME_11 = (
    "d73e3da48da111a1093aee70cb55f7c270798a787a8308b9b16987b795ea5859"
)
CYCLE12C_CAMPAIGN = "a3bd36d3ab51ba79e5ca8cec795237206c0944ce"
CYCLE12C_GREEN = "b1cd08324fa3f64a2c5f95fd4c4a9596a9c302ac"
CYCLE12C_CODE_HEAD = "da754e862a2c2fba621cf5d4534fcc5396299b6a"
CYCLE12C_CODE11 = "c03073f7dfad399f6e07ae45ac9a8780ee0f8f97"
CYCLE12C_PRODUCTION = "5ffc19bddca6bf0176575191e6bc3f0d4ea717d8"
CYCLE12C_SCHEMA_RED = (
    "8d09f40dd57b693205a471b89c981788fda300ba47ec4c32cea9e155c1963032"
)
CYCLE12C_SCHEMA_COMMIT = "bc6af772c09eabad698e4ac97fec425556a4466f"
CYCLE12C_CHECK_HEAD = "0c48624c879e3c898de146e8da5fb2a88aee1263"
CYCLE12C_CHECK_STDOUT = (
    "854fff56efe802b6f5df48f61c5a222381f2959fbf56c7017cebe4d7744760b9"
)
CYCLE12C_DRIFT_STDOUT = (
    "5c5e08181a50370d7f004a509ed546069e831f29b7859efeb155abf8ee23bbed"
)
CYCLE12C_PLAN_LOG = "c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba"
CYCLE12C_CELL_STDOUT = (
    "93704190aae4b0d84a48a8bc838a35438c402806dd783825be0091bb98e7ecb4"
)
CYCLE12C_FROZEN = "673656f343d7df4fe25ca206fef307a7103dd464"
CYCLE12C_ALLOWLIST = "2b8a9c333c95b6a12608fd7973413d5f56e99843"
CYCLE12C_REGRESSION = (
    "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12c.json"
)
CYCLE12C_REGRESSION_ID = (
    "OCOR-DEV-REM-0062-requalified-rem0063-cycle12c-673656f343d7"
)
CYCLE12C_REGRESSION_SHA = (
    "c9711e036190aaed5f8c1121260460222e0a3983a064222d845c146af03d2338"
)
CYCLE12C_DECISION = "REM-0063-CYCLE12-REGRESSION-DRIFT"
CYCLE12C_DISPOSITION = "302ad1e71e5c6dcf1d055af20982934467fec13a"
CYCLE12C_DISTINCT_ID = "a3bd36d3ab51-1795093212"
CYCLE12C_SIXTEEN = (
    "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-REM-0037.requalified-rem0063-cycle12c.log",
    "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-REM-0047.requalified-rem0063-cycle12c.log",
    "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-REM-0056.requalified-rem0063-cycle12c.log",
    "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-REM-0064.requalified-rem0063-cycle12c.log",
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12c.json",
    "reports/evidence/G0/OCOR-DEV-0005.requalified-rem0063-cycle12c.log",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12c.json",
    "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0063-cycle12c.log",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-0082.requalified-rem0063-cycle12c.log",
    "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12c.json",
    "reports/evidence/G2/OCOR-DEV-REM-0062.requalified-rem0063-cycle12c.log",
)


def _scan_paths(value: object) -> frozenset[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Collection):
        raise ValueError("existing_paths is not a collection of strings")
    paths: set[str] = set()
    for item in value:
        paths.add(_scan_string(item, "existing_paths[]"))
    return frozenset(paths)


def _scan_text(value: Mapping[str, object], key: str, field: str) -> str:
    item = value.get(key, "")
    if not isinstance(item, str):
        raise ValueError(f"{field}.{key} is not a string")
    return item


def role_scan_cycle12c(
    record: object,
    *,
    regression: object,
    regression_sha256: object,
    existing_paths: object,
    preserved_stdout_sha256: object,
) -> Row:
    """Role-coherence scan after the REM-0063 cycle-12c record realignment.

    Ported from row 289 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle12/role_scan_cycle12c.py``, SHA-256
    ``6a0fc24d6d67c3661113da0d58c980da41266ba16a0f28f1ac980ef65b5e4041``.
    The source reads the record, the regression record and the preserved
    stdout from the filesystem and prints a summary. Only the comparison is
    transferred: the caller supplies the decoded record, the decoded
    regression record and the digests of the two files, and the set of
    repository paths that exist. It receives the number of compared fields
    and the errors, with the same labels and the same order as the source.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    regression_document = _scan_mapping(regression, "regression")
    regression_digest = _digest_text(regression_sha256, "regression_sha256")
    preserved_digest = _digest_text(preserved_stdout_sha256, "preserved_stdout_sha256")
    existing = _scan_paths(existing_paths)
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    scope = _scan_string(
        _scan_field(implementer, "scope", "implementer"), "implementer.scope"
    )
    same("cycle12c implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    same("campaign fingerprint", document.get("commit"), CYCLE12C_CAMPAIGN)
    same("scope names the code head", CYCLE12C_CODE_HEAD in scope, True)
    same(
        "scope names no production change",
        "No production file changes in this commit." in scope,
        True,
    )
    same("scope names VF-003", "VF-003 is not corrected." in scope, True)
    same("scope names VF-008", "VF-008 is not corrected." in scope, True)
    same(
        "scope names the surrogate",
        "The lone-surrogate refusal of P5 is not applied." in scope,
        True,
    )
    same("scope names the allowlist commit", CYCLE12C_ALLOWLIST in scope, True)
    same("scope names cycle12c", "cycle12c" in scope, True)
    historical_top = _scan_mapping(
        _scan_field(
            document,
            "historical_top_level_implementer_before_cycle12c_realignment",
            "record",
        ),
        "historical_top_level_implementer_before_cycle12c_realignment",
    )
    historical_scope = _scan_field(
        historical_top, "scope", "historical_top_level_implementer_before_cycle12c_realignment"
    )
    same("historical scope differs", historical_scope != scope, True)
    commit_role = document.get("commit_role", "")
    if not isinstance(commit_role, str):
        raise ValueError("commit_role is not a string")
    same("commit role names the campaign", CYCLE12C_CAMPAIGN in commit_role, True)
    same("commit role names the check head", CYCLE12C_CHECK_HEAD in commit_role, True)

    reviewer = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"), "roles.preventive_reviewer"
    )
    same("reviewer.agent", reviewer.get("agent"), "Claude Code")
    same("reviewer.model", reviewer.get("model"), "claude-fable-5-2")
    same("reviewer.provider", reviewer.get("provider"), "Anthropic")
    same("reviewer.reserve", reviewer.get("reserve"), False)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12C_REQUEST)
    same("reviewer.status", reviewer.get("status"), "BLOCKING_FINDINGS")
    same("reviewer.head", reviewer.get("reviewed_head"), CYCLE12C_REVIEWED)
    same("reviewer.outcome", reviewer.get("outcome_sha256"), CYCLE12C_OUTCOME)

    historical = _scan_mapping(
        _scan_field(
            roles,
            "historical_preventive_reviewer_before_cycle12_review_disposal",
            "roles",
        ),
        "roles.historical_preventive_reviewer_before_cycle12_review_disposal",
    )
    same("historical reviewer agent", historical.get("agent"), "Cursor CLI")
    same(
        "historical reviewer model",
        historical.get("model"),
        "cursor-grok-4.6-xhigh",
    )
    same("historical reviewer provider", historical.get("provider"), "xAI")
    same("historical reviewer reserve", historical.get("reserve"), True)
    same(
        "historical reviewer request",
        historical.get("request_id"),
        CYCLE12C_REQUEST_11,
    )

    verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    same("verifier.agent", verifier.get("agent"), "Claude Code")
    same("verifier.model", verifier.get("model"), "claude-opus-5-5")
    same("verifier.provider", verifier.get("provider"), "Anthropic")
    same(
        "verifier same provider different model",
        verifier.get("provider") == reviewer.get("provider")
        and verifier.get("model") != reviewer.get("model"),
        True,
    )
    limits = verifier.get("independence_limits", "")
    if not isinstance(limits, str):
        raise ValueError("roles.final_verifier.independence_limits is not a string")
    same("limits name the same provider", "same provider" in limits, True)
    same("limits name a different model", "different model" in limits, True)

    excluded = set(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        by_request[request_id] = item
    top: dict[str, Mapping[str, object]] = {}
    for item in _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    ):
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        top[request_id] = item
    same("history ids", set(by_request), set(top))
    same("cycle12 request in roles history", CYCLE12C_REQUEST in by_request, True)
    same(
        "cycle11 request in roles history", CYCLE12C_REQUEST_11 in by_request, True
    )
    if CYCLE12C_REQUEST not in by_request or CYCLE12C_REQUEST not in top:
        raise ValueError(
            f"request {CYCLE12C_REQUEST} is missing from the review history"
        )
    role_item = by_request[CYCLE12C_REQUEST]
    top_item = top[CYCLE12C_REQUEST]
    same(
        "history result",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        "BLOCKING_FINDINGS",
    )
    same(
        "history result matches",
        _scan_field(role_item, "result", "roles.preventive_review_history[]"),
        _scan_field(top_item, "result", "preventive_review_history[]"),
    )
    same(
        "history head",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        CYCLE12C_REVIEWED,
    )
    same(
        "history head matches",
        _scan_field(role_item, "reviewed_head", "roles.preventive_review_history[]"),
        _scan_field(top_item, "reviewed_head", "preventive_review_history[]"),
    )
    top_reviewer = _scan_mapping(
        _scan_field(top_item, "reviewer", "preventive_review_history[]"),
        "preventive_review_history[].reviewer",
    )
    same(
        "history agent",
        _scan_field(role_item, "agent", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "agent", "preventive_review_history[].reviewer"),
    )
    same(
        "history model",
        _scan_field(role_item, "model", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "model", "preventive_review_history[].reviewer"),
    )
    same(
        "history provider",
        _scan_field(role_item, "provider", "roles.preventive_review_history[]"),
        _scan_field(
            top_reviewer, "provider", "preventive_review_history[].reviewer"
        ),
    )
    same(
        "history reserve",
        _scan_field(role_item, "reserve", "roles.preventive_review_history[]"),
        _scan_field(top_reviewer, "reserve", "preventive_review_history[].reviewer"),
    )
    same(
        "outcome sha",
        _scan_field(top_item, "outcome_sha256", "preventive_review_history[]"),
        CYCLE12C_OUTCOME,
    )
    cycle11 = by_request.get(CYCLE12C_REQUEST_11)
    cycle11_top = top.get(CYCLE12C_REQUEST_11)
    if cycle11 is None or cycle11_top is None:
        raise ValueError(
            f"request {CYCLE12C_REQUEST_11} is missing from the review history"
        )
    same(
        "cycle11 history result",
        _scan_field(cycle11, "result", "roles.preventive_review_history[]"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "cycle11 history result matches",
        _scan_field(cycle11, "result", "roles.preventive_review_history[]"),
        _scan_field(cycle11_top, "result", "preventive_review_history[]"),
    )
    same(
        "cycle11 history head",
        _scan_field(cycle11, "reviewed_head", "roles.preventive_review_history[]"),
        CYCLE12C_REVIEWED_11,
    )
    same(
        "cycle11 outcome",
        _scan_field(cycle11_top, "outcome_sha256", "preventive_review_history[]"),
        CYCLE12C_OUTCOME_11,
    )
    repair11 = _scan_mapping(
        _scan_field(document, "repair_cycle_11", "record"), "repair_cycle_11"
    )
    prior = _scan_mapping(
        _scan_field(repair11, "preventive_review", "repair_cycle_11"),
        "repair_cycle_11.preventive_review",
    )
    same(
        "cycle11 block request",
        _scan_field(prior, "request_id", "repair_cycle_11.preventive_review"),
        CYCLE12C_REQUEST_11,
    )
    same(
        "cycle11 block result",
        _scan_field(prior, "result", "repair_cycle_11.preventive_review"),
        "NO_BLOCKING_FINDINGS",
    )
    same(
        "cycle11 block head",
        _scan_field(prior, "reviewed_head", "repair_cycle_11.preventive_review"),
        CYCLE12C_REVIEWED_11,
    )
    same(
        "cycle11 block outcome",
        _scan_field(prior, "outcome_sha256", "repair_cycle_11.preventive_review"),
        CYCLE12C_OUTCOME_11,
    )

    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")

    cycle12 = _scan_mapping(
        _scan_field(document, "repair_cycle_12", "record"), "repair_cycle_12"
    )
    green = _scan_mapping(
        _scan_field(cycle12, "green", "repair_cycle_12"), "repair_cycle_12.green"
    )
    same(
        "visit key",
        _scan_field(cycle12, "visit_key", "repair_cycle_12"),
        "(node, base, registry identity)",
    )
    same("vf008", _scan_field(cycle12, "vf008", "repair_cycle_12"), "TRACKED_NOT_FIXED")
    same("green", _scan_field(green, "commit", "repair_cycle_12.green"), CYCLE12C_GREEN)
    same(
        "production unmoved",
        _scan_field(green, "production_unmoved", "repair_cycle_12.green"),
        True,
    )
    same(
        "production branch",
        _scan_field(green, "production_branch", "repair_cycle_12.green"),
        CYCLE12C_PRODUCTION,
    )
    red = _scan_mapping(
        _scan_field(cycle12, "red", "repair_cycle_12"), "repair_cycle_12.red"
    )
    schema = _scan_mapping(
        _scan_field(red, "schema_graph", "repair_cycle_12.red"),
        "repair_cycle_12.red.schema_graph",
    )
    same("schema red sha", schema.get("raw_sha256"), CYCLE12C_SCHEMA_RED)
    same("schema red commit", schema.get("commit"), CYCLE12C_SCHEMA_COMMIT)
    disposal = _scan_mapping(
        _scan_field(cycle12, "review_disposal", "repair_cycle_12"),
        "repair_cycle_12.review_disposal",
    )
    same("disposal head", disposal.get("head"), CYCLE12C_CODE_HEAD)
    drift = _scan_mapping(
        _scan_field(disposal, "drift", "repair_cycle_12.review_disposal"),
        "repair_cycle_12.review_disposal.drift",
    )
    same(
        "disposal drift stays the historical FAIL",
        _scan_field(drift, "status", "drift"),
        "FAIL",
    )
    alignment = _scan_mapping(
        _scan_field(repair11, "record_alignment", "repair_cycle_11"),
        "repair_cycle_11.record_alignment",
    )
    same(
        "cycle11 code head",
        _scan_field(alignment, "code_head", "repair_cycle_11.record_alignment"),
        CYCLE12C_CODE11,
    )
    campaign = _scan_mapping(
        _scan_field(cycle12, "qualifying_campaign", "repair_cycle_12"),
        "repair_cycle_12.qualifying_campaign",
    )
    same(
        "campaign code head",
        _scan_field(campaign, "code_head", "qualifying_campaign"),
        CYCLE12C_CODE_HEAD,
    )
    same(
        "campaign production",
        _scan_field(campaign, "production_branch", "qualifying_campaign"),
        CYCLE12C_PRODUCTION,
    )
    distinct = _scan_mapping(
        _scan_field(campaign, "distinct_check", "qualifying_campaign"),
        "qualifying_campaign.distinct_check",
    )
    same("distinct status", _scan_field(distinct, "status", "distinct_check"), "PASS")
    same(
        "distinct id",
        _scan_field(distinct, "campaign_id", "distinct_check"),
        CYCLE12C_DISTINCT_ID,
    )

    same(
        "regression path",
        _scan_field(cycle12, "regression_record", "repair_cycle_12"),
        CYCLE12C_REGRESSION,
    )
    same(
        "regression id",
        _scan_field(cycle12, "regression_record_id", "repair_cycle_12"),
        CYCLE12C_REGRESSION_ID,
    )
    same(
        "regression sha",
        _scan_field(cycle12, "regression_record_sha256", "repair_cycle_12"),
        CYCLE12C_REGRESSION_SHA,
    )
    same(
        "regression commit",
        _scan_field(cycle12, "regression_record_commit", "repair_cycle_12"),
        CYCLE12C_FROZEN,
    )
    same(
        "regression file id",
        _scan_field(regression_document, "record_id", "regression"),
        CYCLE12C_REGRESSION_ID,
    )
    same(
        "regression file commit",
        _scan_field(regression_document, "commit", "regression"),
        CYCLE12C_FROZEN,
    )
    same("regression file sha", regression_digest, CYCLE12C_REGRESSION_SHA)

    decisions = [
        item
        for item in _scan_mappings(
            _scan_field(cycle12, "decisions", "repair_cycle_12"),
            "repair_cycle_12.decisions",
        )
        if item.get("id") == CYCLE12C_DECISION
    ]
    same("drift decision listed once", len(decisions), 1)
    if decisions:
        same("drift decision option", decisions[0].get("adopted_option"), "1")
        same(
            "drift decision disposition",
            decisions[0].get("disposition"),
            CYCLE12C_DISPOSITION,
        )
    request = _scan_mapping(
        _scan_field(disposal, "decision_request", "review_disposal"),
        "review_disposal.decision_request",
    )
    same("drift request status", request.get("status"), "DECIDED_BY_PO")
    same("drift request option", request.get("adopted_option"), "1")
    dispositions = _scan_mappings(
        _scan_field(top_item, "dispositions", "preventive_review_history[]"),
        "preventive_review_history[].dispositions",
    )

    def finding(name: str) -> Mapping[str, object]:
        for item in dispositions:
            if item.get("finding") == name:
                return item
        raise ValueError(f"finding {name} is missing")

    p3 = finding("P3")
    p5 = finding("P5")
    same("P3 disposition", p3.get("disposition"), "CLOSED")
    same(
        "P3 names the disposition commit",
        CYCLE12C_DISPOSITION in _scan_text(p3, "row", "dispositions[]"),
        True,
    )
    same("P5 disposition", p5.get("disposition"), "NOT_APPLIED")
    same(
        "P5 names the structural test",
        "test_cycle12_vf003_generator_enters_resources_only_through_the_profile"
        in _scan_text(p5, "row", "dispositions[]"),
        True,
    )
    same(
        "P5 names the refusal",
        "is not applied" in _scan_text(p5, "row", "dispositions[]"),
        True,
    )

    precheck = _scan_mapping(
        _scan_field(document, "allowlist_precheck", "record"), "allowlist_precheck"
    )
    same("precheck verdict", precheck.get("verdict"), "PASS")
    same("precheck exit", precheck.get("exit_code"), 0)
    same("precheck log", precheck.get("log_sha256"), CYCLE12C_PLAN_LOG)
    same("precheck fingerprint", precheck.get("fingerprint"), CYCLE12C_FROZEN)
    same("precheck head", precheck.get("head"), CYCLE12C_CHECK_HEAD)
    paths = precheck.get("paths", ())
    if isinstance(paths, (str, bytes)) or not isinstance(paths, (list, tuple)):
        raise ValueError("allowlist_precheck.paths is not a sequence")
    same("precheck paths", tuple(paths), CYCLE12C_SIXTEEN)
    for rel in CYCLE12C_SIXTEEN:
        same(f"path exists {rel}", rel in existing, True)

    check = _scan_mapping(
        _scan_field(cycle12, "execution_commit_input_check_cycle12c", "repair_cycle_12"),
        "repair_cycle_12.execution_commit_input_check_cycle12c",
    )
    same("check head", check.get("head"), CYCLE12C_CHECK_HEAD)
    same("check stdout", check.get("stdout_sha256"), CYCLE12C_CHECK_STDOUT)
    same("check pass", check.get("pass"), 8)
    same("check fail", check.get("fail"), 30)
    same("check file sha", preserved_digest, CYCLE12C_CHECK_STDOUT)
    drift_after = _scan_mapping(
        _scan_field(cycle12, "drift_after_cycle12c_records", "repair_cycle_12"),
        "repair_cycle_12.drift_after_cycle12c_records",
    )
    same("drift status", drift_after.get("status"), "PASS")
    same("drift stdout", drift_after.get("stdout_sha256"), CYCLE12C_DRIFT_STDOUT)
    same("drift inputs", drift_after.get("drifted_inputs"), 0)

    self_check = _scan_mapping(
        _scan_field(document, "input_robustness_self_check", "record"),
        "input_robustness_self_check",
    )
    cell = _scan_mapping(
        _scan_field(self_check, "cell_scan", "input_robustness_self_check"),
        "input_robustness_self_check.cell_scan",
    )
    same("cell head", cell.get("head"), CYCLE12C_CODE_HEAD)
    same("cell errors", cell.get("errors"), 0)
    same("cell rows", cell.get("rows"), 91)
    same("cell stdout", cell.get("stdout_sha256"), CYCLE12C_CELL_STDOUT)
    table = _scan_mappings(
        _scan_field(self_check, "table", "input_robustness_self_check"),
        "input_robustness_self_check.table",
    )
    functions = [
        _scan_string(_scan_field(row, "function", "table[]"), "table[].function")
        for row in table
    ]
    same("walkable row", functions.count("assert_walkable_schema_resource"), 1)
    table_text = json.dumps(table)
    same("table omits removed counter name", "_mcp_bounds" in table_text, False)

    return {"compared_fields": compared[0], "errors": errors}


CYCLE13_RECORD_PATH = (
    "reports/assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json"
)
CYCLE13_DESIGN_REVIEW = "OCOR-DEV-REM-0063-010f1f6faba3-pre"
CYCLE13_PRE_CAMPAIGN_REVIEW = "OCOR-DEV-REM-0063-0856cece3435-pre"
CYCLE13_PROVIDERS = ["DeepSeek", "OpenAI", "xAI"]
CYCLE13_MODELS = [
    "deepseek-flash",
    "deepseek-v4-pro",
    "gpt-6.1-sol",
    "gpt-6.2-astra",
    "grok-4.7",
]
CYCLE13_ROLE_ASSIGNMENTS = (
    ("preventive_reviewer", "pre_campaign_reviewer", "claude-fable-5-2"),
    ("final_verifier", "assigned_final_verifier", "claude-opus-5-5"),
)
CYCLE13_OWNER = ["Codex", "gpt-6.2-astra", "OpenAI", "ultra"]
CYCLE13_OWNER_KEYS = ("agent", "model", "provider", "effort")
CYCLE13_IMPLEMENTER_KEYS = ("agent", "provider", "model", "effort", "scope")
CYCLE13_IDENTITY_KEYS = (
    ("agent", "process"),
    ("model", "model"),
    ("provider", "vendor"),
)
CYCLE13_B1_COMMIT = "a1bb900b"


def _scan_int(value: object, field: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{field} is not an integer")
    return value


def _scan_history(value: list[Mapping[str, object]], field: str) -> dict[str, Mapping[str, object]]:
    entries: dict[str, Mapping[str, object]] = {}
    for item in value:
        request_id = _scan_string(
            _scan_field(item, "request_id", f"{field}[]"), f"{field}[].request_id"
        )
        entries[request_id] = item
    return entries


def _scan_history_entry(
    history: Mapping[str, Mapping[str, object]], request_id: str
) -> Mapping[str, object]:
    if request_id not in history:
        raise ValueError(f"request {request_id} is missing from the review history")
    return history[request_id]


def role_scan_cycle13(
    record: object,
    *,
    design_review: object,
    design_review_sha256: object,
    pre_campaign_review: object,
    pre_campaign_review_sha256: object,
    code_tree_returncode: object,
    ancestor_returncode: object,
    historical_b1_code: object,
    gate_trace_head: object = None,
) -> Row:
    """Role and commit assertions of the REM-0063 cycle-13 review fix.

    Ported from row 291 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle13-review-fix-20261120/role-scan.py``, SHA-256
    ``d737d7ff5efa0ded69541d7d266e1a8a74744c0083b24e8c33483edf958803ba``.
    The source reads the record with ``git show``, reads two prereview files
    from the home directory and runs three Git commands, then prints a
    summary. Only the comparison is transferred: the caller supplies the
    decoded record, the two decoded prereview documents with the digests of
    their bytes, the exit codes of the code-tree diff and of the ancestry
    check, the ``rev-parse`` output of the historical B1 commit and, when
    the record has a gate receipt, the head read from its local log. It
    receives the number of compared fields and the errors, with the same
    labels and the same order as the source.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    design_digest = _digest_text(design_review_sha256, "design_review_sha256")
    campaign_digest = _digest_text(
        pre_campaign_review_sha256, "pre_campaign_review_sha256"
    )
    design = _scan_mapping(design_review, "design_review")
    campaign = _scan_mapping(pre_campaign_review, "pre_campaign_review")
    tree_exit = _scan_int(code_tree_returncode, "code_tree_returncode")
    ancestor_exit = _scan_int(ancestor_returncode, "ancestor_returncode")
    b1_measured = _scan_string(historical_b1_code, "historical_b1_code")
    errors: list[dict[str, object]] = []
    compared = [0]

    def equal(label: str, value: object, required: object) -> None:
        compared[0] += 1
        if value != required:
            errors.append({"where": label, "actual": value, "expected": required})

    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    stage = _scan_mapping(
        _scan_field(document, "repair_cycle_13", "record"), "repair_cycle_13"
    )
    ownership = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    implementers = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    provider_set = {
        _scan_string(
            _scan_field(item, "provider", "roles.implementers[]"),
            "roles.implementers[].provider",
        )
        for item in implementers
    }
    equal("implementer providers", sorted(provider_set), list(CYCLE13_PROVIDERS))
    equal(
        "declared models",
        sorted(
            {
                _scan_string(
                    _scan_field(item, "model", "roles.implementers[]"),
                    "roles.implementers[].model",
                )
                for item in implementers
            }
        ),
        sorted(CYCLE13_MODELS),
    )
    stage_implementer = _scan_mapping(
        _scan_field(stage, "implementer", "repair_cycle_13"),
        "repair_cycle_13.implementer",
    )
    astra = next(
        (item for item in implementers if item.get("model") == "gpt-6.2-astra"), None
    )
    if astra is None:
        raise ValueError("roles.implementers has no gpt-6.2-astra entry")
    for key in CYCLE13_IMPLEMENTER_KEYS:
        equal(
            "cycle 13 vs ownership " + key,
            _scan_field(stage_implementer, key, "repair_cycle_13.implementer"),
            _scan_field(ownership, key, "implementer"),
        )
        equal(
            "ownership vs roles " + key,
            _scan_field(ownership, key, "implementer"),
            _scan_field(astra, key, "roles.implementers[]"),
        )
    equal(
        "code owner",
        [_scan_field(ownership, k, "implementer") for k in CYCLE13_OWNER_KEYS],
        list(CYCLE13_OWNER),
    )
    for who, stage_key, model in CYCLE13_ROLE_ASSIGNMENTS:
        stage_role = _scan_mapping(
            _scan_field(stage, stage_key, "repair_cycle_13"),
            f"repair_cycle_13.{stage_key}",
        )
        role = _scan_mapping(_scan_field(roles, who, "roles"), f"roles.{who}")
        for key in stage_role:
            equal(f"{who}.{key}", stage_role[key], _scan_field(role, key, f"roles.{who}"))
        equal(
            who + " assignment",
            [_scan_field(role, k, f"roles.{who}") for k in CYCLE13_OWNER_KEYS],
            ["Claude Code", model, "Anthropic", "max"],
        )
    reviewer = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"), "roles.preventive_reviewer"
    )
    verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    equal(
        "preventive reviewer reserve",
        _scan_field(reviewer, "reserve", "roles.preventive_reviewer"),
        False,
    )
    equal(
        "independence disclosure",
        _scan_field(reviewer, "independence_limits", "roles.preventive_reviewer"),
        _scan_field(verifier, "independence_limits", "roles.final_verifier"),
    )
    excluded = frozenset(
        _scan_strings(
            _scan_field(roles, "verifier_excluded_providers", "roles"),
            "roles.verifier_excluded_providers",
        )
    )
    equal("excluded implementers", provider_set.issubset(excluded), True)
    verifier_provider = _scan_string(
        _scan_field(verifier, "provider", "roles.final_verifier"),
        "roles.final_verifier.provider",
    )
    reviewer_provider = _scan_string(
        _scan_field(reviewer, "provider", "roles.preventive_reviewer"),
        "roles.preventive_reviewer.provider",
    )
    equal(
        "authorised provider exception",
        verifier_provider == reviewer_provider and verifier_provider not in excluded,
        True,
    )
    equal(
        "distinct reviewed models",
        _scan_field(verifier, "model", "roles.final_verifier")
        != _scan_field(reviewer, "model", "roles.preventive_reviewer"),
        True,
    )

    roles_history = _scan_history(
        _scan_mappings(
            _scan_field(roles, "preventive_review_history", "roles"),
            "roles.preventive_review_history",
        ),
        "roles.preventive_review_history",
    )
    top_history = _scan_history(
        _scan_mappings(
            _scan_field(document, "preventive_review_history", "record"),
            "preventive_review_history",
        ),
        "preventive_review_history",
    )
    equal("history identifiers", sorted(top_history), sorted(roles_history))
    for key in top_history.keys() & roles_history.keys():
        left, right = top_history[key], roles_history[key]
        left_reviewer = _scan_mapping(
            _scan_field(left, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        for k in ("agent", "model", "provider", "reserve"):
            equal(key + "." + k, left_reviewer.get(k), right.get(k))
        for k in ("result", "reviewed_head"):
            equal(
                key + "." + k,
                _scan_field(left, k, "preventive_review_history[]"),
                _scan_field(right, k, "roles.preventive_review_history[]"),
            )

    design_entry = _scan_history_entry(top_history, CYCLE13_DESIGN_REVIEW)
    equal(
        "design review digest",
        _scan_field(design_entry, "outcome_sha256", "roles.preventive_review_history[]"),
        design_digest,
    )
    equal(
        "design review decision",
        _scan_field(design_entry, "result", "roles.preventive_review_history[]"),
        _scan_field(design, "verdict", "design_review"),
    )
    equal(
        "design review head",
        _scan_field(design_entry, "reviewed_head", "roles.preventive_review_history[]"),
        _scan_field(design, "head_sha", "design_review"),
    )
    design_entry_reviewer = _scan_mapping(
        _scan_field(design_entry, "reviewer", "roles.preventive_review_history[]"),
        "roles.preventive_review_history[].reviewer",
    )
    design_reviewer = _scan_mapping(
        _scan_field(design, "reviewer", "design_review"), "design_review.reviewer"
    )
    for k, src in CYCLE13_IDENTITY_KEYS:
        value = design_reviewer.get(k, design_reviewer.get(src))
        if k == "agent":
            value = _scan_string(value, "design_review.reviewer.agent").split(",", 1)[
                0
            ].strip()
        equal(
            "design review identity " + k,
            _scan_field(design_entry_reviewer, k, "roles.preventive_review_history[]"),
            value,
        )

    campaign_entry = _scan_history_entry(top_history, CYCLE13_PRE_CAMPAIGN_REVIEW)
    equal(
        "pre-campaign SHA256",
        _scan_field(campaign_entry, "outcome_sha256", "roles.preventive_review_history[]"),
        campaign_digest,
    )
    equal(
        "pre-campaign verdict",
        _scan_field(campaign_entry, "result", "roles.preventive_review_history[]"),
        _scan_field(campaign, "verdict", "pre_campaign_review"),
    )
    equal(
        "pre-campaign reviewed head",
        _scan_field(campaign_entry, "reviewed_head", "roles.preventive_review_history[]"),
        _scan_field(campaign, "head_sha", "pre_campaign_review"),
    )
    campaign_entry_reviewer = _scan_mapping(
        _scan_field(campaign_entry, "reviewer", "roles.preventive_review_history[]"),
        "roles.preventive_review_history[].reviewer",
    )
    campaign_reviewer = _scan_mapping(
        _scan_field(campaign, "reviewer", "pre_campaign_review"),
        "pre_campaign_review.reviewer",
    )
    equal(
        "pre-campaign actual model",
        _scan_field(campaign_entry_reviewer, "model", "roles.preventive_review_history[]"),
        _scan_field(campaign_reviewer, "model", "pre_campaign_review.reviewer"),
    )

    inventory = _scan_mapping(
        _scan_field(stage, "cycle13_inventory", "repair_cycle_13"),
        "repair_cycle_13.cycle13_inventory",
    )
    code = _scan_string(
        _scan_field(inventory, "code_head", "repair_cycle_13.cycle13_inventory"),
        "repair_cycle_13.cycle13_inventory.code_head",
    )
    equal("cycle 13 code tree", tree_exit, 0)
    contexts = _scan_mapping(
        _scan_field(stage, "evaluation_contexts_A1", "repair_cycle_13"),
        "repair_cycle_13.evaluation_contexts_A1",
    )
    _scan_string(
        _scan_field(contexts, "code_head", "repair_cycle_13.evaluation_contexts_A1"),
        "repair_cycle_13.evaluation_contexts_A1.code_head",
    )
    equal("prior code baseline is an ancestor", ancestor_exit, 0)
    if "evaluation_progress_B1" in stage:
        b1 = _scan_mapping(
            stage["evaluation_progress_B1"],
            "repair_cycle_13.evaluation_progress_B1",
        )
        equal(
            "historical B1 measured code",
            _scan_field(b1, "code_head", "repair_cycle_13.evaluation_progress_B1"),
            b1_measured,
        )
        correction = _scan_mapping(
            _scan_field(stage, "post_review_correction", "repair_cycle_13"),
            "repair_cycle_13.post_review_correction",
        )
        equal(
            "current measured code",
            _scan_field(
                correction, "code_head", "repair_cycle_13.post_review_correction"
            ),
            code,
        )
        if "gate_receipt" in b1:
            gate = _scan_mapping(
                b1["gate_receipt"],
                "repair_cycle_13.evaluation_progress_B1.gate_receipt",
            )
            equal(
                "gate trace head",
                _scan_string(gate_trace_head, "gate_trace_head"),
                _scan_field(
                    gate, "head", "repair_cycle_13.evaluation_progress_B1.gate_receipt"
                ),
            )

    return {"compared_fields": compared[0], "errors": errors}


CYCLE9_CODE_HEAD = "1284f91e1c4e110706ca654a27d193d60c7f9152"
CYCLE9_CYCLE8_CODE = "53c2e3d50f7d3d74677dde695dd89bdd079961f0"
CYCLE9_REVIEW_ID = "OCOR-DEV-REM-0063-23e92ef60dd8-pre"


def role_scan_cycle9(record: object, head: object) -> Row:
    """Role-coherence scan of the REM-0063 cycle-9 record.

    Ported from row 293 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle9/role_scan_cycle9.py``, SHA-256
    ``ffaac62a4713f12e9e4fffa0bcdc5243c1045617eab22933262c3b50fcc1da6d``.
    The source reads a record file and a head from the command line, compares
    facts the record states in more than one place and prints a summary. Only
    the comparison is transferred: the caller supplies the decoded record and
    the head, and receives the head, the number of compared fields and the
    errors. It does not read the scan metadata.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    head_text = _scan_string(head, "head")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    review = _scan_mapping(
        _scan_field(document, "preventive_review", "record"), "preventive_review"
    )
    role = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"),
        "roles.preventive_reviewer",
    )
    reviewer = _scan_mapping(
        _scan_field(review, "reviewer", "preventive_review"), "preventive_review.reviewer"
    )
    same(
        "request_id",
        _scan_field(review, "request_id", "preventive_review"),
        _scan_field(role, "request_id", "roles.preventive_reviewer"),
    )
    same(
        "request_id source",
        _scan_field(review, "request_id", "preventive_review"),
        CYCLE9_REVIEW_ID,
    )
    same(
        "result",
        _scan_field(review, "result", "preventive_review"),
        _scan_field(role, "result", "roles.preventive_reviewer"),
    )
    same(
        "result source",
        _scan_field(review, "result", "preventive_review"),
        "BLOCKING_FINDINGS",
    )
    same(
        "reviewed_head",
        _scan_field(review, "reviewed_head", "preventive_review"),
        _scan_field(role, "reviewed_head", "roles.preventive_reviewer"),
    )
    for label in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(
            f"reviewer.{label}",
            _scan_field(reviewer, label, "preventive_review.reviewer"),
            _scan_field(role, label, "roles.preventive_reviewer"),
        )
    same(
        "reviewer.agent source",
        _scan_field(reviewer, "agent", "preventive_review.reviewer"),
        "Cursor CLI",
    )
    same(
        "reviewer.model source",
        _scan_field(reviewer, "model", "preventive_review.reviewer"),
        "cursor-grok-4.6-xhigh",
    )
    same(
        "reviewer.provider source",
        _scan_field(reviewer, "provider", "preventive_review.reviewer"),
        "xAI",
    )
    same(
        "reviewer.reserve source",
        _scan_field(reviewer, "reserve", "preventive_review.reviewer"),
        True,
    )

    history = _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    )
    role_history = _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    )
    by_request: dict[str, Mapping[str, object]] = {}
    for item in role_history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        if request_id in by_request:
            errors.append(f"duplicate role history {request_id}")
        by_request[request_id] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        if request_id in seen:
            errors.append(f"duplicate history request {request_id}")
        seen.add(request_id)
        if request_id == _scan_field(review, "request_id", "preventive_review"):
            errors.append("history request id repeats the current review")
        other = by_request.get(request_id)
        if other is None:
            errors.append(f"history request {request_id} missing from roles")
            continue
        same(
            f"history {request_id} result",
            _scan_field(item, "result", "preventive_review_history[]"),
            _scan_field(other, "result", "roles.preventive_review_history[]"),
        )
        same(
            f"history {request_id} reviewed_head",
            _scan_field(item, "reviewed_head", "preventive_review_history[]"),
            _scan_field(other, "reviewed_head", "roles.preventive_review_history[]"),
        )
        item_reviewer = _scan_mapping(
            _scan_field(item, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        for label in ("agent", "model", "provider"):
            same(
                f"history {request_id} {label}",
                _scan_field(item_reviewer, label, "preventive_review_history[].reviewer"),
                _scan_field(other, label, "roles.preventive_review_history[]"),
            )
        same(
            f"history {request_id} reserve",
            _scan_field(item_reviewer, "reserve", "preventive_review_history[].reviewer"),
            _scan_field(other, "reserve", "roles.preventive_review_history[]"),
        )
    compared[0] += 1
    if set(by_request) != seen:
        errors.append(
            f"history request ids differ roles_only={sorted(set(by_request) - seen)} "
            f"top_only={sorted(seen - set(by_request))}"
        )

    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    listed = _scan_mappings(_scan_field(roles, "implementers", "roles"), "roles.implementers")
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
    ]
    compared[0] += 1
    if not matched:
        errors.append("top-level implementer identity is absent from roles.implementers")
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    cycle9 = []
    for item in listed:
        if (
            item.get("agent") == "Grok Build"
            and item.get("model") == "grok-4.7"
            and item.get("provider") == "xAI"
        ):
            scope = item.get("scope", "")
            if not isinstance(scope, str):
                raise ValueError("roles.implementers[].scope is not a string")
            if "cycle 9" in scope:
                cycle9.append(item)
    compared[0] += 1
    if len(cycle9) != 1:
        errors.append(f"cycle-9 implementer entries: {len(cycle9)}")
    deepseek = [item for item in listed if item.get("provider") == "DeepSeek"]
    compared[0] += 1
    if len(deepseek) < 2:
        errors.append(f"DeepSeek implementer entries: {len(deepseek)}")
    excluded = _scan_strings(
        _scan_field(roles, "verifier_excluded_providers", "roles"),
        "roles.verifier_excluded_providers",
    )
    providers = {
        _scan_string(item.get("provider"), "roles.implementers[].provider") for item in listed
    }
    providers.add(
        _scan_string(reviewer.get("provider"), "preventive_review.reviewer.provider")
    )
    for item in history:
        item_reviewer = _scan_mapping(
            _scan_field(item, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        providers.add(
            _scan_string(
                item_reviewer.get("provider"),
                "preventive_review_history[].reviewer.provider",
            )
        )
    for provider in sorted(providers):
        same(f"excluded contains {provider}", provider in excluded, True)
    same("OpenAI excluded", "OpenAI" in excluded, False)
    for required in ("xAI", "Google", "DeepSeek", "Anthropic"):
        same(f"excluded required {required}", required in excluded, True)

    same("commit", _scan_field(document, "commit", "record"), CYCLE9_CODE_HEAD)
    same("argv head", head_text, CYCLE9_CODE_HEAD)
    repair9 = _scan_mapping(
        _scan_field(document, "repair_cycle_9", "record"), "repair_cycle_9"
    )
    repair8 = _scan_mapping(
        _scan_field(document, "repair_cycle_8", "record"), "repair_cycle_8"
    )
    same(
        "repair_cycle_9.code_commit",
        _scan_field(repair9, "code_commit", "repair_cycle_9"),
        CYCLE9_CODE_HEAD,
    )
    same(
        "repair_cycle_8.code_commit",
        _scan_field(repair8, "code_commit", "repair_cycle_8"),
        CYCLE9_CYCLE8_CODE,
    )
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")
    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    pre_campaign = _scan_mapping(
        _scan_field(document, "pre_campaign_gate", "record"), "pre_campaign_gate"
    )
    gate = _scan_mapping(
        _scan_field(pre_campaign, "git_diff_check", "pre_campaign_gate"),
        "pre_campaign_gate.git_diff_check",
    )
    same(
        "pre_campaign git_diff status",
        _scan_field(gate, "status", "pre_campaign_gate.git_diff_check"),
        "NOT_GREEN",
    )
    same(
        "pre_campaign git_diff disposition",
        _scan_field(gate, "disposition", "pre_campaign_gate.git_diff_check"),
        "OPEN_PO_DECISION_REQUIRED",
    )
    local_gate = _scan_mapping(
        _scan_field(repair9, "local_gate", "repair_cycle_9"), "repair_cycle_9.local_gate"
    )
    cycle9_gate = _scan_mapping(
        _scan_field(local_gate, "git_diff_check", "repair_cycle_9.local_gate"),
        "repair_cycle_9.local_gate.git_diff_check",
    )
    same(
        "cycle9 git_diff status",
        _scan_field(cycle9_gate, "status", "repair_cycle_9.local_gate.git_diff_check"),
        "NOT_GREEN",
    )
    same(
        "cycle9 git_diff disposition",
        _scan_field(
            cycle9_gate, "disposition", "repair_cycle_9.local_gate.git_diff_check"
        ),
        "OPEN_PO_DECISION_REQUIRED",
    )
    same(
        "cycle9 local gate",
        _scan_field(local_gate, "status", "repair_cycle_9.local_gate"),
        "NOT_RUN",
    )
    not_invented = (
        "has not returned"
        in _scan_string(
            _scan_field(cycle9[0], "scope", "roles.implementers[cycle 9]"),
            "roles.implementers[cycle 9].scope",
        )
        if cycle9
        else False
    )
    same("cycle9 review not invented", not_invented, True)

    return {"head": head_text, "compared_fields": compared[0], "errors": errors}


CYCLE9_REPAIR_CODE_HEAD = "3c2a95f4f00553b181e4ba2d54f69a7d7bd76d4c"
CYCLE9_REPAIR_CYCLE8_CODE = "53c2e3d50f7d3d74677dde695dd89bdd079961f0"
CYCLE9_REPAIR_REVIEW_ID = "OCOR-DEV-REM-0063-3c1fa6fa53a6-pre"
CYCLE9_REPAIR_PRIOR_ID = "OCOR-DEV-REM-0063-23e92ef60dd8-pre"
CYCLE9_REPAIR_D2_ID = "OCOR-DEV-REM-0063-d2e922ecb7c3-pre"


def role_scan_cycle9_repair(record: object, head: object) -> Row:
    """Role-coherence scan after the REM-0063 cycle-9 prereview repair.

    Ported from row 294 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle9/role_scan_cycle9_repair.py``, SHA-256
    ``6edcc5e6786e397fd0a1755a34d2265a06a0db734cbf411475d8a579923ba93f``.
    The source reads a record file and a head from the command line, compares
    facts the record states in more than one place and prints a summary. Only
    the comparison is transferred: the caller supplies the decoded record and
    the head, and receives the head, the number of compared fields and the
    errors. It does not read the scan metadata in the record.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    head_text = _scan_string(head, "head")
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        _scan_same(label, left, right, errors, compared)

    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    review = _scan_mapping(
        _scan_field(document, "preventive_review", "record"), "preventive_review"
    )
    role = _scan_mapping(
        _scan_field(roles, "preventive_reviewer", "roles"),
        "roles.preventive_reviewer",
    )
    reviewer = _scan_mapping(
        _scan_field(review, "reviewer", "preventive_review"),
        "preventive_review.reviewer",
    )
    same(
        "request_id",
        _scan_field(review, "request_id", "preventive_review"),
        _scan_field(role, "request_id", "roles.preventive_reviewer"),
    )
    same(
        "request_id source",
        _scan_field(review, "request_id", "preventive_review"),
        CYCLE9_REPAIR_REVIEW_ID,
    )
    same(
        "result",
        _scan_field(review, "result", "preventive_review"),
        _scan_field(role, "result", "roles.preventive_reviewer"),
    )
    same(
        "result source",
        _scan_field(review, "result", "preventive_review"),
        "BLOCKING_FINDINGS",
    )
    same(
        "reviewed_head",
        _scan_field(review, "reviewed_head", "preventive_review"),
        _scan_field(role, "reviewed_head", "roles.preventive_reviewer"),
    )
    for label in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(
            f"reviewer.{label}",
            _scan_field(reviewer, label, "preventive_review.reviewer"),
            _scan_field(role, label, "roles.preventive_reviewer"),
        )
    same(
        "reviewer.agent source",
        _scan_field(reviewer, "agent", "preventive_review.reviewer"),
        "Claude Code",
    )
    same(
        "reviewer.model source",
        _scan_field(reviewer, "model", "preventive_review.reviewer"),
        "claude-fable-5-2",
    )
    same(
        "reviewer.provider source",
        _scan_field(reviewer, "provider", "preventive_review.reviewer"),
        "Anthropic",
    )
    same(
        "reviewer.reserve source",
        _scan_field(reviewer, "reserve", "preventive_review.reviewer"),
        False,
    )

    history = _scan_mappings(
        _scan_field(document, "preventive_review_history", "record"),
        "preventive_review_history",
    )
    role_history = _scan_mappings(
        _scan_field(roles, "preventive_review_history", "roles"),
        "roles.preventive_review_history",
    )
    by_request: dict[str, Mapping[str, object]] = {}
    for item in role_history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "roles.preventive_review_history[]"),
            "roles.preventive_review_history[].request_id",
        )
        if request_id in by_request:
            errors.append(f"duplicate role history {request_id}")
        by_request[request_id] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        request_id = _scan_string(
            _scan_field(item, "request_id", "preventive_review_history[]"),
            "preventive_review_history[].request_id",
        )
        if request_id in seen:
            errors.append(f"duplicate history request {request_id}")
        seen.add(request_id)
        if request_id == _scan_field(review, "request_id", "preventive_review"):
            errors.append("history request id repeats the current review")
        other = by_request.get(request_id)
        if other is None:
            errors.append(f"history request {request_id} missing from roles")
            continue
        same(
            f"history {request_id} result",
            _scan_field(item, "result", "preventive_review_history[]"),
            _scan_field(other, "result", "roles.preventive_review_history[]"),
        )
        same(
            f"history {request_id} reviewed_head",
            _scan_field(item, "reviewed_head", "preventive_review_history[]"),
            _scan_field(other, "reviewed_head", "roles.preventive_review_history[]"),
        )
        item_reviewer = _scan_mapping(
            _scan_field(item, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        for label in ("agent", "model", "provider"):
            same(
                f"history {request_id} {label}",
                _scan_field(item_reviewer, label, "preventive_review_history[].reviewer"),
                _scan_field(other, label, "roles.preventive_review_history[]"),
            )
        same(
            f"history {request_id} reserve",
            _scan_field(item_reviewer, "reserve", "preventive_review_history[].reviewer"),
            _scan_field(other, "reserve", "roles.preventive_review_history[]"),
        )
    compared[0] += 1
    if set(by_request) != seen:
        errors.append(
            f"history request ids differ roles_only={sorted(set(by_request) - seen)} "
            f"top_only={sorted(seen - set(by_request))}"
        )
    for required in (CYCLE9_REPAIR_PRIOR_ID, CYCLE9_REPAIR_D2_ID):
        same(f"history contains {required}", required in seen, True)

    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    listed = _scan_mappings(_scan_field(roles, "implementers", "roles"), "roles.implementers")
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
    ]
    compared[0] += 1
    if not matched:
        errors.append("top-level implementer identity is absent from roles.implementers")
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    cycle9 = []
    for item in listed:
        if (
            item.get("agent") == "Grok Build"
            and item.get("model") == "grok-4.7"
            and item.get("provider") == "xAI"
        ):
            scope = item.get("scope", "")
            if not isinstance(scope, str):
                raise ValueError("roles.implementers[].scope is not a string")
            if "cycle 9" in scope:
                cycle9.append(item)
    compared[0] += 1
    if len(cycle9) != 1:
        errors.append(f"cycle-9 implementer entries: {len(cycle9)}")
    deepseek = [item for item in listed if item.get("provider") == "DeepSeek"]
    compared[0] += 1
    if len(deepseek) < 2:
        errors.append(f"DeepSeek implementer entries: {len(deepseek)}")
    excluded = _scan_strings(
        _scan_field(roles, "verifier_excluded_providers", "roles"),
        "roles.verifier_excluded_providers",
    )
    providers = {
        _scan_string(item.get("provider"), "roles.implementers[].provider") for item in listed
    }
    providers.add(
        _scan_string(reviewer.get("provider"), "preventive_review.reviewer.provider")
    )
    for item in history:
        item_reviewer = _scan_mapping(
            _scan_field(item, "reviewer", "preventive_review_history[]"),
            "preventive_review_history[].reviewer",
        )
        providers.add(
            _scan_string(
                item_reviewer.get("provider"),
                "preventive_review_history[].reviewer.provider",
            )
        )
    for provider in sorted(providers):
        same(f"excluded contains {provider}", provider in excluded, True)
    same("OpenAI excluded", "OpenAI" in excluded, False)
    for required in ("xAI", "Google", "DeepSeek", "Anthropic"):
        same(f"excluded required {required}", required in excluded, True)

    same("commit", _scan_field(document, "commit", "record"), CYCLE9_REPAIR_CODE_HEAD)
    same("argv head", head_text, CYCLE9_REPAIR_CODE_HEAD)
    repair9 = _scan_mapping(
        _scan_field(document, "repair_cycle_9", "record"), "repair_cycle_9"
    )
    repair8 = _scan_mapping(
        _scan_field(document, "repair_cycle_8", "record"), "repair_cycle_8"
    )
    same(
        "repair_cycle_9.code_commit",
        _scan_field(repair9, "code_commit", "repair_cycle_9"),
        CYCLE9_REPAIR_CODE_HEAD,
    )
    same(
        "repair_cycle_8.code_commit",
        _scan_field(repair8, "code_commit", "repair_cycle_8"),
        CYCLE9_REPAIR_CYCLE8_CODE,
    )
    same("status", _scan_field(document, "status", "record"), "CANDIDATE")
    claims = _scan_mapping(_scan_field(document, "claims", "record"), "claims")
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    pre_campaign = _scan_mapping(
        _scan_field(document, "pre_campaign_gate", "record"), "pre_campaign_gate"
    )
    gate = _scan_mapping(
        _scan_field(pre_campaign, "git_diff_check", "pre_campaign_gate"),
        "pre_campaign_gate.git_diff_check",
    )
    same(
        "pre_campaign git_diff status",
        _scan_field(gate, "status", "pre_campaign_gate.git_diff_check"),
        "NOT_GREEN",
    )
    same(
        "pre_campaign git_diff disposition",
        _scan_field(gate, "disposition", "pre_campaign_gate.git_diff_check"),
        "OPEN_PO_DECISION_REQUIRED",
    )
    local_gate = _scan_mapping(
        _scan_field(repair9, "local_gate", "repair_cycle_9"), "repair_cycle_9.local_gate"
    )
    cycle9_gate = _scan_mapping(
        _scan_field(local_gate, "git_diff_check", "repair_cycle_9.local_gate"),
        "repair_cycle_9.local_gate.git_diff_check",
    )
    same(
        "cycle9 git_diff status",
        _scan_field(cycle9_gate, "status", "repair_cycle_9.local_gate.git_diff_check"),
        "NOT_GREEN",
    )
    same(
        "cycle9 git_diff disposition",
        _scan_field(
            cycle9_gate, "disposition", "repair_cycle_9.local_gate.git_diff_check"
        ),
        "OPEN_PO_DECISION_REQUIRED",
    )
    same(
        "cycle9 local gate",
        _scan_field(local_gate, "status", "repair_cycle_9.local_gate"),
        "PASS",
    )
    recorded = (
        CYCLE9_REPAIR_REVIEW_ID
        in _scan_string(
            _scan_field(cycle9[0], "scope", "roles.implementers[cycle 9]"),
            "roles.implementers[cycle 9].scope",
        )
        if cycle9
        else False
    )
    same("cycle9 review recorded", recorded, True)

    return {"head": head_text, "compared_fields": compared[0], "errors": errors}


COHERENCE_KEYS: frozenset[str] = frozenset(
    {"agent", "iterations", "model", "provider", "role"}
)
COHERENCE_ITALIAN = re.compile(
    r"\b(della|delle|degli|che|una|sono|nella|questo|questa|iterazione|decisione)\b"
)


def _scan_bytes_mapping(value: object, field: str) -> Mapping[str, bytes]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    checked: dict[str, bytes] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise ValueError(f"{field} key is not a string")
        if not isinstance(item, bytes):
            raise ValueError(f"{field} value is not bytes")
        checked[key] = item
    return checked


def _scan_objects(value: object, field: str) -> Mapping[tuple[str, str], bytes]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} is not an object")
    checked: dict[tuple[str, str], bytes] = {}
    for key, item in value.items():
        if (
            not isinstance(key, tuple)
            or len(key) != 2
            or not all(isinstance(part, str) for part in key)
        ):
            raise ValueError(f"{field} key is not a commit and path pair")
        if not isinstance(item, bytes):
            raise ValueError(f"{field} value is not bytes")
        checked[(key[0], key[1])] = item
    return checked


def _scan_names(value: object, field: str) -> set[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Collection):
        raise ValueError(f"{field} is not a collection of strings")
    names: set[str] = set()
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"{field} contains a non-string")
        names.add(item)
    return names


def coherence_scan(
    record: object,
    *,
    objects: Mapping[tuple[str, str], bytes],
    head_files: Mapping[str, bytes],
    ancestors: Collection[str],
    existing_paths: Collection[str],
) -> Row:
    """Record-roles coherence scan of the REM-0060 iteration-6 record.

    Ported from row 280 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0060/iter6/coherence_scan.py``, SHA-256
    ``fa17106063c170651cfe60201342097dbe47fcd69922129de962c3cdb3c498ff``.
    The source reads a record file and runs Git and filesystem probes; only
    the comparison is transferred. The caller supplies the decoded record, the
    bytes of every ``git show <commit>:<path>`` the record cites, the bytes of
    the cited files on the head, the commits in the history of the head and
    the paths that exist as regular files.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    shown = _scan_objects(objects, "objects")
    heads = _scan_bytes_mapping(head_files, "head_files")
    history = _scan_names(ancestors, "ancestors")
    existing = _scan_names(existing_paths, "existing_paths")
    errors: list[str] = []
    compared = [0]
    identities: set[tuple[object, object, object]] = set()
    for implementer in _scan_mappings(
        document.get("implementers", []), "implementers"
    ):
        compared[0] += 1
        if set(implementer) != COHERENCE_KEYS:
            errors.append(
                f"implementer keys {sorted(implementer)} differ from "
                f"{sorted(COHERENCE_KEYS)}"
            )
        identities.add(
            (
                implementer.get("agent"),
                implementer.get("model"),
                implementer.get("provider"),
            )
        )
    roles = _scan_mapping(document.get("roles") or {}, "roles")
    for implementer in _scan_mappings(
        roles.get("implementers", []), "roles.implementers"
    ):
        compared[0] += 1
        identity = (
            implementer.get("agent"),
            implementer.get("model"),
            implementer.get("provider"),
        )
        if identity not in identities:
            errors.append(f"roles.implementers {implementer} not in implementers")
    review = _scan_mapping(
        document.get("preventive_review") or {}, "preventive_review"
    )
    role = roles.get("preventive_reviewer")
    if review and role:
        compared[0] += 1
        reviewer = _scan_mapping(
            review.get("reviewer", {}), "preventive_review.reviewer"
        )
        authority = _scan_mapping(role, "roles.preventive_reviewer")
        for key in ("agent", "model", "provider"):
            if reviewer.get(key) != authority.get(key):
                errors.append(
                    f"preventive reviewer {key}: {reviewer.get(key)!r} vs roles "
                    f"{authority.get(key)!r}"
                )
        if review.get("reserve_reviewer") != authority.get("reserve_reviewer"):
            errors.append(
                "reserve flag of the preventive reviewer differs between "
                "preventive_review and roles"
            )
    for item in _scan_mappings(
        document.get("decided_requests", []), "decided_requests"
    ):
        request = _scan_string(
            _scan_field(item, "id", "decided_requests[]"), "decided_requests[].id"
        )
        path = _scan_string(
            _scan_field(item, "path", "decided_requests[]"),
            "decided_requests[].path",
        )
        for commit_key, digest_key in (
            ("commit", "sha256"),
            ("disposition_commit", "disposition_sha256"),
        ):
            commit = _scan_string(
                _scan_field(item, commit_key, "decided_requests[]"),
                f"decided_requests[].{commit_key}",
            )
            digest = _scan_string(
                _scan_field(item, digest_key, "decided_requests[]"),
                f"decided_requests[].{digest_key}",
            )
            compared[0] += 1
            content = shown.get((commit, path))
            if content is None or hashlib.sha256(content).hexdigest() != digest:
                errors.append(
                    f"{request}: {path} at {commit[:12]} does not have sha256 "
                    f"{digest[:12]}"
                )
            if len(commit) != 40 or len(digest) != 64:
                errors.append(f"{request}: abbreviated commit or digest")
        compared[0] += 1
        disposition = _scan_string(
            _scan_field(item, "disposition_sha256", "decided_requests[]"),
            "decided_requests[].disposition_sha256",
        )
        if hashlib.sha256(heads.get(path, b"")).hexdigest() != disposition:
            errors.append(
                f"{request}: the file on the head is not byte-identical to the "
                "disposition commit"
            )
    commits: dict[str, str] = {}
    for key, value in _scan_mapping(document.get("tdd", {}), "tdd").items():
        if isinstance(value, Mapping) and "commit" in value:
            commits[key] = _scan_string(value["commit"], f"tdd.{key}.commit")
    self_check = _scan_mapping(
        document.get("input_robustness_self_check", {}),
        "input_robustness_self_check",
    )
    refactor = self_check.get("refactor")
    if refactor:
        commits["self_check.refactor"] = _scan_string(
            refactor, "input_robustness_self_check.refactor"
        )
    for kind in ("red", "green"):
        for index, entry_commit in enumerate(
            _scan_list(
                self_check.get(kind, []), f"input_robustness_self_check.{kind}"
            )
        ):
            commits[f"self_check.{kind}[{index}]"] = _scan_string(
                entry_commit, f"input_robustness_self_check.{kind}[]"
            )
    for label, commit in commits.items():
        compared[0] += 1
        if commit not in history:
            errors.append(f"{label}: commit {commit} not in the history of the head")
    planned = _scan_mapping(
        document.get("requalifications_planned", {}), "requalifications_planned"
    )
    for entry in _scan_mappings(
        planned.get("classification", []),
        "requalifications_planned.classification",
    ):
        compared[0] += 1
        task = _scan_string(
            _scan_field(
                entry, "task_id", "requalifications_planned.classification[]"
            ),
            "requalifications_planned.classification[].task_id",
        )
        latest = _scan_string(
            _scan_field(
                entry, "latest_record", "requalifications_planned.classification[]"
            ),
            "requalifications_planned.classification[].latest_record",
        )
        if latest not in existing:
            errors.append(f"{task}: latest record {latest} missing")

    def walk(value: object, path: str) -> None:
        if isinstance(value, Mapping):
            for key, item in value.items():
                walk(item, f"{path}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f"{path}[{index}]")
        elif isinstance(value, str) and " " in value:
            compared[0] += 1
            if COHERENCE_ITALIAN.search(value):
                errors.append(
                    f"{path}: free text not in the language of the record: "
                    f"{value[:80]!r}"
                )

    walk(
        {
            key: value
            for key, value in document.items()
            if key != "acceptance_criteria_results"
        },
        "record",
    )
    return {"fields_compared": compared[0], "errors": errors}


CYCLE10_CONTRACT_REVIEWER_KEYS = (
    "agent",
    "model",
    "provider",
    "reserve",
    "assignment",
    "status",
)


def role_scan_cycle10_contract(
    record: object,
    *,
    prereviews: Mapping[str, bytes],
    branch: object,
    external: Mapping[str, bytes],
) -> Row:
    """Role-coherence scan of the REM-0063 cycle-10 contract record.

    Ported from row 284 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle10-contract-final/scan_roles.py``, SHA-256
    ``0cd2211dab63b4a1b6b51184e7eac9877a1c2debc886957b16f035a039b0cada``.
    The source reads a record file, one prereview file per contract review, the
    current Git branch and two external campaign files, and prints a summary.
    Only the comparison is transferred: the caller supplies the decoded
    record, the raw bytes of each prereview document by request id, the
    observed branch and the bytes of the external files, and receives the
    source's summary document. It does not read the scan metadata, run Git or
    exit.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    reviews_input = _scan_bytes_mapping(prereviews, "prereviews")
    branch_text = _scan_string(branch, "branch")
    external_files = _scan_bytes_mapping(external, "external")
    head = _scan_string(_scan_field(document, "commit", "record"), "commit")
    checks: list[tuple[str, bool]] = []
    cycle = _scan_mapping(
        _scan_field(document, "repair_cycle_10", "record"), "repair_cycle_10"
    )
    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    contract_reviewer = _scan_mapping(
        _scan_field(cycle, "contract_reviewer", "repair_cycle_10"),
        "repair_cycle_10.contract_reviewer",
    )
    role_contract_reviewer = _scan_mapping(
        _scan_field(roles, "contract_reviewer", "roles"), "roles.contract_reviewer"
    )
    for key in CYCLE10_CONTRACT_REVIEWER_KEYS:
        checks.append(
            (
                "contract reviewer " + key,
                _scan_field(
                    contract_reviewer, key, "repair_cycle_10.contract_reviewer"
                )
                == _scan_field(role_contract_reviewer, key, "roles.contract_reviewer"),
            )
        )
    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    if not listed:
        raise ValueError("roles.implementers is empty")
    for key in ("agent", "model", "provider"):
        checks.append(
            (
                "implementer " + key,
                _scan_field(implementer, key, "implementer")
                == _scan_field(listed[-1], key, "roles.implementers[-1]"),
            )
        )
    contract_reviews = _scan_mappings(
        _scan_field(cycle, "contract_reviews", "repair_cycle_10"),
        "repair_cycle_10.contract_reviews",
    )
    for review in contract_reviews:
        request_id = _scan_string(
            _scan_field(review, "request_id", "repair_cycle_10.contract_reviews[]"),
            "repair_cycle_10.contract_reviews[].request_id",
        )
        if request_id not in reviews_input:
            raise ValueError(f"prereview {request_id} is missing")
        raw = reviews_input[request_id]
        source = _object(raw)
        agent = _scan_mapping(
            _scan_field(source, "reviewer", "prereview"), "prereview.reviewer"
        )
        findings = _scan_mappings(
            _scan_field(source, "findings", "prereview"), "prereview.findings"
        )
        finding_ids = {
            _scan_string(
                _scan_field(item, "id", "prereview.findings[]"),
                "prereview.findings[].id",
            )
            for item in findings
        }
        severities = [
            _scan_string(
                _scan_field(item, "severity", "prereview.findings[]"),
                "prereview.findings[].severity",
            )
            for item in findings
        ]
        dispositions = _scan_mappings(
            _scan_field(review, "dispositions", "repair_cycle_10.contract_reviews[]"),
            "repair_cycle_10.contract_reviews[].dispositions",
        )
        disposition_ids = {
            _scan_string(
                _scan_field(
                    item, "id", "repair_cycle_10.contract_reviews[].dispositions[]"
                ),
                "repair_cycle_10.contract_reviews[].dispositions[].id",
            )
            for item in dispositions
        }
        for label, okay in (
            (
                "sha256",
                hashlib.sha256(raw).hexdigest()
                == _scan_field(
                    review, "sha256", "repair_cycle_10.contract_reviews[]"
                ),
            ),
            (
                "head",
                _scan_field(source, "head_sha", "prereview")
                == _scan_field(
                    review, "reviewed_head", "repair_cycle_10.contract_reviews[]"
                ),
            ),
            (
                "verdict",
                _scan_field(source, "verdict", "prereview")
                == _scan_field(review, "result", "repair_cycle_10.contract_reviews[]"),
            ),
            (
                "model",
                _scan_field(agent, "model", "prereview.reviewer")
                == _scan_field(review, "model", "repair_cycle_10.contract_reviews[]"),
            ),
            (
                "provider",
                agent.get("provider", agent.get("vendor"))
                == _scan_field(review, "provider", "repair_cycle_10.contract_reviews[]"),
            ),
            ("complete dispositions", disposition_ids == finding_ids),
            (
                "finding counts",
                dict(Counter(severities))
                == _scan_field(
                    review, "finding_counts", "repair_cycle_10.contract_reviews[]"
                ),
            ),
        ):
            checks.append((request_id + " " + label, okay))
    providers = {
        _scan_string(item.get("provider"), "roles.implementers[].provider")
        for item in listed
    }
    excluded = _scan_strings(
        _scan_field(roles, "verifier_excluded_providers", "roles"),
        "roles.verifier_excluded_providers",
    )
    verifier = _scan_mapping(
        _scan_field(roles, "final_verifier", "roles"), "roles.final_verifier"
    )
    environment = _scan_mapping(
        _scan_field(document, "environment", "record"), "environment"
    )
    red = _scan_mapping(
        _scan_field(cycle, "red", "repair_cycle_10"), "repair_cycle_10.red"
    )
    commands = _scan_mappings(_scan_field(document, "commands", "record"), "commands")
    if not commands:
        raise ValueError("commands is empty")
    limits = _scan_mapping(
        _scan_field(cycle, "limits", "repair_cycle_10"), "repair_cycle_10.limits"
    )
    checks.extend(
        [
            ("exact excluded implementer providers", set(excluded) == providers),
            ("no Anthropic implementation", "Anthropic" not in providers),
            (
                "assigned verifier agent",
                _scan_field(verifier, "agent", "roles.final_verifier")
                == "Claude Code",
            ),
            (
                "assigned verifier model",
                _scan_field(verifier, "model", "roles.final_verifier")
                == "claude-opus-5-5",
            ),
            (
                "assigned verifier provider",
                _scan_field(verifier, "provider", "roles.final_verifier")
                == "Anthropic",
            ),
            (
                "assigned verifier effort",
                _scan_field(verifier, "effort", "roles.final_verifier") == "max",
            ),
            (
                "assigned verifier decision",
                _scan_field(verifier, "assignment", "roles.final_verifier")
                == "VERIFIER-CLAUDE-REM0063 (2026-11-16)",
            ),
            (
                "assigned reviewer model",
                _scan_field(
                    contract_reviewer, "model", "repair_cycle_10.contract_reviewer"
                )
                == "claude-fable-5-2",
            ),
            (
                "different reviewer/verifier models",
                _scan_field(verifier, "model", "roles.final_verifier")
                != _scan_field(
                    contract_reviewer, "model", "repair_cycle_10.contract_reviewer"
                ),
            ),
            (
                "same-provider limit declared",
                bool(
                    _scan_field(
                        verifier, "independence_limits", "roles.final_verifier"
                    )
                )
                and _scan_field(verifier, "provider", "roles.final_verifier")
                == _scan_field(
                    contract_reviewer, "provider", "repair_cycle_10.contract_reviewer"
                ),
            ),
            (
                "execution commit",
                _scan_field(cycle, "test_contract_commit", "repair_cycle_10") == head,
            ),
            (
                "RED commit",
                _scan_field(red, "execution_commit", "repair_cycle_10.red") == head,
            ),
            (
                "RED command",
                _scan_field(red, "command", "repair_cycle_10.red")
                == _scan_field(commands[0], "command", "commands[0]"),
            ),
            (
                "actual branch",
                _scan_field(environment, "branch", "environment") == branch_text,
            ),
            (
                "two completed contract reviews",
                _scan_field(cycle, "contract_reviews_completed", "repair_cycle_10")
                == len(contract_reviews)
                == _scan_field(cycle, "maximum_contract_reviews", "repair_cycle_10")
                == 2,
            ),
            (
                "full suite absent",
                _scan_field(limits, "full_campaign", "repair_cycle_10.limits")
                == "NOT_EXECUTED",
            ),
            (
                "new environment jsonschema",
                _scan_field(environment, "jsonschema", "environment") == "4.26.0",
            ),
            (
                "new environment referencing",
                _scan_field(environment, "referencing", "environment") == "0.37.0",
            ),
        ]
    )
    for name, key in (("matrix.raw.log", "raw_sha256"), ("matrix.xml", "junit_sha256")):
        if name not in external_files:
            raise ValueError(f"external {name} is missing")
        checks.append(
            (
                "external " + name,
                hashlib.sha256(external_files[name]).hexdigest()
                == _scan_field(red, key, "repair_cycle_10.red"),
            )
        )
    errors = [name for name, okay in checks if not okay]
    return {
        "head": head,
        "compared_fields": len(checks),
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "implementer_providers": sorted(providers),
        "excluded_verifier_providers": excluded,
        "assigned_verifier": dict(verifier),
        "phase": "A_COMPLETE_CONTRACT_ONLY",
        "production_review_not_performed": True,
    }


def role_scan_cycle10_phase_a_review2(
    record: object,
    *,
    prereviews: Mapping[str, bytes],
    branch: object,
    changed_paths: object,
    external: Mapping[str, bytes],
) -> Row:
    """Role-coherence scan of the REM-0063 cycle-10 second contract review.

    Ported from row 285 of the OCOR-DEV-REM-0075 inventory,
    ``rem-0063/cycle10-phase-a-review2/scan_roles.py``, SHA-256
    ``75dde34a23472632846b3636207fb8490e9dc361342e8bbfa59117f081401320``.
    The source reads a record file, one prereview file per historical contract
    review, the current Git branch, the paths changed by Git since the cycle
    start and two external campaign files, and prints a summary. Only the
    comparison is transferred: the caller supplies the decoded record, the raw
    bytes of each prereview document by request id, the observed branch, the
    observed changed path lines and the bytes of the external files, and
    receives the source's summary document. It does not read the scan
    metadata, run Git or exit.

    Every malformed value the source would have failed on later raises
    ``ValueError`` here: the typed error of the module.
    """
    document = _scan_mapping(record, "record")
    reviews_input = _scan_bytes_mapping(prereviews, "prereviews")
    branch_text = _scan_string(branch, "branch")
    changed = _scan_strings(changed_paths, "changed_paths")
    external_files = _scan_bytes_mapping(external, "external")
    head = _scan_string(_scan_field(document, "commit", "record"), "commit")
    checks: list[tuple[str, bool]] = []
    cycle = _scan_mapping(
        _scan_field(document, "repair_cycle_10", "record"), "repair_cycle_10"
    )
    roles = _scan_mapping(_scan_field(document, "roles", "record"), "roles")
    contract_reviewer = _scan_mapping(
        _scan_field(cycle, "contract_reviewer", "repair_cycle_10"),
        "repair_cycle_10.contract_reviewer",
    )
    role_contract_reviewer = _scan_mapping(
        _scan_field(roles, "contract_reviewer", "roles"), "roles.contract_reviewer"
    )
    for key in CYCLE10_CONTRACT_REVIEWER_KEYS:
        checks.append(
            (
                "current contract reviewer " + key,
                _scan_field(
                    contract_reviewer, key, "repair_cycle_10.contract_reviewer"
                )
                == _scan_field(role_contract_reviewer, key, "roles.contract_reviewer"),
            )
        )
    implementer = _scan_mapping(
        _scan_field(document, "implementer", "record"), "implementer"
    )
    listed = _scan_mappings(
        _scan_field(roles, "implementers", "roles"), "roles.implementers"
    )
    if not listed:
        raise ValueError("roles.implementers is empty")
    for key in ("agent", "model", "provider"):
        checks.append(
            (
                "current implementer " + key,
                _scan_field(implementer, key, "implementer")
                == _scan_field(listed[-1], key, "roles.implementers[-1]"),
            )
        )
    environment = _scan_mapping(
        _scan_field(document, "environment", "record"), "environment"
    )
    red = _scan_mapping(
        _scan_field(cycle, "red", "repair_cycle_10"), "repair_cycle_10.red"
    )
    commands = _scan_mappings(_scan_field(document, "commands", "record"), "commands")
    if not commands:
        raise ValueError("commands is empty")
    checks.extend(
        [
            (
                "execution commit",
                _scan_field(cycle, "test_contract_commit", "repair_cycle_10")
                == head,
            ),
            (
                "RED execution commit",
                _scan_field(red, "execution_commit", "repair_cycle_10.red") == head,
            ),
            (
                "RED command",
                _scan_field(red, "command", "repair_cycle_10.red")
                == _scan_field(commands[0], "command", "commands[0]"),
            ),
            (
                "actual branch",
                _scan_field(environment, "branch", "environment") == branch_text,
            ),
            (
                "review number",
                _scan_field(
                    cycle, "contract_review_number_requested", "repair_cycle_10"
                )
                == 2
                and _scan_field(
                    cycle, "maximum_contract_reviews", "repair_cycle_10"
                )
                == 2,
            ),
        ]
    )
    providers = {
        _scan_string(item.get("provider"), "roles.implementers[].provider")
        for item in listed
    }
    excluded = _scan_strings(
        _scan_field(roles, "verifier_excluded_providers", "roles"),
        "roles.verifier_excluded_providers",
    )
    for provider in sorted(providers):
        checks.append(("exclude implementer " + provider, provider in excluded))
    checks.append(
        (
            "exclude contract reviewer",
            _scan_field(
                contract_reviewer, "provider", "repair_cycle_10.contract_reviewer"
            )
            in excluded,
        )
    )
    contract_reviews = _scan_mappings(
        _scan_field(cycle, "contract_reviews", "repair_cycle_10"),
        "repair_cycle_10.contract_reviews",
    )
    for review in contract_reviews:
        request_id = _scan_string(
            _scan_field(review, "request_id", "repair_cycle_10.contract_reviews[]"),
            "repair_cycle_10.contract_reviews[].request_id",
        )
        if request_id not in reviews_input:
            raise ValueError(f"prereview {request_id} is missing")
        raw = reviews_input[request_id]
        source = _object(raw)
        agent = _scan_mapping(
            _scan_field(source, "reviewer", "prereview"), "prereview.reviewer"
        )
        for label, okay in (
            (
                "sha256",
                hashlib.sha256(raw).hexdigest()
                == _scan_field(
                    review, "sha256", "repair_cycle_10.contract_reviews[]"
                ),
            ),
            (
                "head",
                _scan_field(source, "head_sha", "prereview")
                == _scan_field(
                    review, "reviewed_head", "repair_cycle_10.contract_reviews[]"
                ),
            ),
            (
                "verdict",
                _scan_field(source, "verdict", "prereview")
                == _scan_field(review, "result", "repair_cycle_10.contract_reviews[]"),
            ),
            (
                "model",
                _scan_field(agent, "model", "prereview.reviewer")
                == _scan_field(review, "model", "repair_cycle_10.contract_reviews[]"),
            ),
            (
                "provider",
                agent.get("provider", agent.get("vendor"))
                == _scan_field(
                    review, "provider", "repair_cycle_10.contract_reviews[]"
                ),
            ),
        ):
            checks.append(("previous contract review " + label, okay))
    for name, key in (("matrix.raw.log", "raw_sha256"), ("matrix.xml", "junit_sha256")):
        if name not in external_files:
            raise ValueError(f"external {name} is missing")
        checks.append(
            (
                "external digest " + name,
                hashlib.sha256(external_files[name]).hexdigest()
                == _scan_field(red, key, "repair_cycle_10.red"),
            )
        )
    status = _scan_string(_scan_field(document, "status", "record"), "status")
    qualifies = _scan_field(document, "qualifies_requirements", "record")
    if not isinstance(qualifies, bool):
        raise ValueError("qualifies_requirements is not a boolean")
    limits = _scan_mapping(
        _scan_field(cycle, "limits", "repair_cycle_10"), "repair_cycle_10.limits"
    )
    checks.extend(
        [
            ("draft status", status == "IN_PROGRESS" and not qualifies),
            (
                "full suite not executed",
                _scan_field(limits, "full_campaign", "repair_cycle_10.limits")
                == "NOT_EXECUTED",
            ),
            ("production unchanged", not "\n".join(changed).strip()),
        ]
    )
    errors = [name for name, okay in checks if not okay]
    return {
        "head": head,
        "compared_fields": len(checks),
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "implementer_providers": sorted(providers),
        "excluded_verifier_providers": excluded,
        "phase": "A_SECOND_CONTRACT_REVIEW_ONLY",
        "production_review_not_performed": True,
    }
