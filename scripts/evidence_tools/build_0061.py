"""Rebuild the first 0061 G6 deposit in memory from the original capture.

Usage: python scripts/evidence_tools/build_0061.py ARCHIVE
Only the original, digest-bound profile is supported. Never execute archived
scripts, publish private capture bytes or overwrite the sealed repository.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

def _reject_non_finite(token: str) -> Any:
    """Reject NaN and Infinity in JSON input: they are not JSON numbers."""
    raise ValueError(f"non-finite JSON number: {token}")


def _finite_float(token: str) -> float:
    """Reject a JSON number that overflows to infinity, such as 1e999."""
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite JSON number: {token}")
    return value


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


def _loads(text: str | bytes, **options: Any) -> Any:
    value = json.loads(
        text, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


def _load(stream: Any, **options: Any) -> Any:
    value = json.load(
        stream, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


type Row = dict[str, Any]
TASK = "OCOR-DEV-0061"
CODE = "4ab9cafc0935fc62e8a8862f582330522793a885"
CREATED = "2026-10-26T09:15:09Z"
ARCHIVE = "fb0a8cf80b6e36e3d3ea32e3fba196d0da64fe50ed46db941dc38915abe854dc"
LABELS = (
    "inputs",
    "sync-lint",
    "harness",
    "drift",
    "ruff",
    "mypy",
    "language",
    "rccad",
    "scope",
    "plan",
    "reports-portfolio",
    "task-run-1",
    "task-run-2",
    "task-run-3",
    "task-validation-command-project",
)
MODULE = "ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py"
FIXTURE_MODULES = [
    "ocor-runtime/tests/tasks/test_ocor_dev_0051.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0052.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0053.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0054.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0055.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0057.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_0059.py",
    "ocor-runtime/tests/tasks/test_ocor_dev_rem_0023.py",
]
RUNTIME_MODULES = [
    f"ocor-runtime/src/ocor_runtime/memory/{n}.py"
    for n in (
        "model",
        "stores",
        "embeddings",
        "retrieval",
        "consolidation",
        "lifecycle",
        "context",
        "operations",
    )
]
INPUT_PATHS = [MODULE, *FIXTURE_MODULES, *RUNTIME_MODULES]


ARTIFACTS = [
    (
        "full-suite-junit",
        "full/runtime_junit_post_approval.xml",
        "JUnit XML (parameterized names published as SHA256) of the governed serial full suite (scripts/run_qualifying_campaign.py --repository . --expected-head <code commit>)",
    ),
    (
        "full-suite-campaign-result",
        "full/campaign_result.json",
        "run_qualifying_campaign.py result (75-min limit, stack guard, required modules)",
    ),
    (
        "exact-junit-union",
        "q/exact-junit-union.json",
        "unsharded full JUnit exact multiset match with pytest --collect-only on the same HEAD: no missing/duplicate/extra/skipped test",
    ),
    (
        "full-kind-teardown",
        "full/kind-teardown-observations.json",
        "repository kind v2 guard: destroy/remover proof and rejection observations",
    ),
    (
        "task-junit",
        "q/task-3.xml",
        "JUnit XML of task-run-3 (third of three consecutive live runs of the FGM module)",
    ),
    (
        "validation-command-junit",
        "q/task-validation-command-project.xml",
        "JUnit XML of the backlog validation command scoped to the runtime project",
    ),
    (
        "reports-portfolio-junit",
        "q/reports-portfolio.xml",
        "JUnit XML of the reports/tests portfolio",
    ),
    (
        "mutation-probe-result",
        "q/mutation-probe.json",
        "one mutant per FGM identifier removes the runtime control its case relies on, in a git-archive scratch of the code commit; M0 baseline 0 failed; each mutant must fail the FGM module",
    ),
    (
        "mutation-probe-script",
        "mutation_probe.py",
        "exact mutation harness, archived for reproduction",
    ),
    (
        "stack-summary",
        "q/stack-summary.json",
        "ocor-bootstrap services running, no OOM, zero restarts, before the task runs",
    ),
    (
        "toolchain-lock-match",
        "q/toolchain.json",
        "infra/toolchain.lock.json tools matched by version and sha256 on the campaign PATH",
    ),
    (
        "session-teardown-result",
        "q/teardown.json",
        "final documented bootstrap teardown: zero owned containers/volumes/networks",
    ),
    ("evidence-builder-script", "build_evidence.py", "exact evidence builder"),
    ("gate-runner-script", "gates.py", "exact clean-shell gate runner"),
]
INTERRUPTED = [
    (
        "diagnostic-attempt1-campaign-result",
        "attempts/attempt1-host-battery-critical/full/campaign_result.json",
        "first locked-toolchain full suite: 75-minute limit reached at 3060/3202 cases with 0 failures/errors/skips",
    ),
    (
        "diagnostic-attempt1-campaign-log",
        "attempts/attempt1-host-battery-critical/full-suite.log",
        "run_qualifying_campaign.py log of the first locked-toolchain full suite",
    ),
    (
        "diagnostic-attempt1-junit",
        "attempts/attempt1-host-battery-critical/full/runtime_junit_post_approval.xml",
        "partial JUnit of the first locked-toolchain full suite (per-case times used for the timing analysis)",
    ),
    (
        "diagnostic-attempt1-analysis",
        "attempts/attempt1-host-battery-critical/attempt1-analysis.json",
        "per-module timing against the same-host REM-0031 reference and the UPower battery history: critical battery 07:40-07:57Z explains the 1.9-8.4x slowdown of the live memory modules",
    ),
    (
        "diagnostic-attempt1-power-supply",
        "attempts/attempt1-host-battery-critical/power-supply-now.txt",
        "power supply state read after the attempt (mains online, battery charging from 7%)",
    ),
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def acquire(root: Path, name: str) -> bytes:
    path = root
    for part in name.split("/"):
        if part in ("", ".", ".."):
            raise ValueError
        path = path / part
        if path.is_symlink():
            raise ValueError
    if not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        data = stream.read(2097153)
    if len(data) > 2097152:
        raise ValueError
    return data


def verify_sources(files: dict[str, bytes]) -> None:
    digests = {k: sha(data) for k, data in files.items()}
    if sha(json.dumps(digests, sort_keys=True).encode()) != ARCHIVE:
        raise ValueError


def capture(root: Path) -> dict[str, bytes]:
    if root.is_symlink():
        raise ValueError
    paths = [
        "q/commands.json",
        "evidence_meta.json",
        "red-absent.log",
        "power-monitor.log",
        "attempts/attempt0-host-toolchain/full-suite.log",
        *(f"q/{label}.log" for label in LABELS),
        *(path for _, path, _ in ARTIFACTS + INTERRUPTED),
    ]
    files = {path: acquire(root, path) for path in paths}
    # Authenticate *all* bytes before parsing the first field. In particular,
    # command labels cannot choose paths and no live secrets are required.
    verify_sources(files)
    return files


def git(kind: str, path: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "cat-file", kind, f"{CODE}:{path}"],
        cwd=Path(__file__).resolve().parents[2],
        stderr=subprocess.DEVNULL,
        timeout=15,
    )


class Log:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.sources: dict[str, str] = {}
        self.identities: dict[str, int] = {}

    def add(self, label: str, command: str, exit_code: int, data: bytes) -> str:
        if label in self.sources:
            raise ValueError
        source = sha(data)
        if label.endswith("junit"):
            root = ET.fromstring(data)
            total = 0
            for case in root.iter("testcase"):
                name = case.get("name", "")
                if "[" in name:
                    case.set(
                        "name",
                        name.split("[", 1)[0] + "[sha256:" + sha(name.encode()) + "]",
                    )
                    total += 1
            self.identities[label] = total
            data = ET.tostring(root, encoding="utf-8")
        digest = sha(data)
        self.lines.append(
            json.dumps(
                dict(
                    label=label,
                    command=command,
                    exit_code=exit_code,
                    sha256=digest,
                    output=data.decode(),
                ),
                sort_keys=True,
                ensure_ascii=False,
            )
        )
        self.sources[label] = source
        return digest

    def bytes(self) -> bytes:
        return ("\n".join(self.lines) + "\n").encode()


def counts(outcomes: list[str]) -> dict[str, int]:
    return dict(
        passed=outcomes.count("passed"),
        failed=outcomes.count("failed"),
        skipped=outcomes.count("skipped"),
        not_executed=0,
    )


_DECIMAL = re.compile(r"[0-9]+")


def _decimal(value: object) -> int:
    if not isinstance(value, str) or _DECIMAL.fullmatch(value) is None:
        raise ValueError("not a decimal integer")
    return int(value)


def cases(data: bytes, *, subtests: int = 0) -> list[tuple[str, str]]:
    root = ET.fromstring(data)
    suites = [root] if root.tag == "testsuite" else list(root)
    result = []
    if not suites or (subtests and len(suites) != 1):
        raise ValueError
    for suite in suites:
        actual: Counter[str] = Counter()
        if suite.tag != "testsuite":
            raise ValueError
        for case in suite.findall("testcase"):
            flags = [c.tag for c in case if c.tag in ("failure", "error", "skipped")]
            if len(flags) > 1 or not case.get("name"):
                raise ValueError
            flag = flags[0] if flags else "passed"
            actual[flag] += 1
            result.append(
                (
                    case.attrib["name"],
                    "failed" if flag in ("failure", "error") else flag,
                )
            )
        if (
            _decimal(suite.attrib.get("tests")) != actual.total() + subtests
            or _decimal(suite.attrib.get("failures")) != actual["failure"]
            or _decimal(suite.attrib.get("errors")) != actual["error"]
            or _decimal(suite.attrib.get("skipped")) != actual["skipped"]
        ):
            raise ValueError
    return result


def bind(source: bytes, data: bytes) -> tuple[list[str], list[Row]]:
    body = ast.parse(source).body
    (campaign,) = [
        n.value
        for n in body
        if isinstance(n, ast.AnnAssign)
        and isinstance(n.target, ast.Name)
        and n.target.id == "CAMPAIGN"
    ]
    if not isinstance(campaign, ast.Dict):
        raise ValueError
    bindings = ast.literal_eval(campaign)
    if len(campaign.keys) != 10 or list(bindings) != [
        f"FGM-{i:02}" for i in range(1, 11)
    ]:
        raise ValueError
    functions = [
        n for n in body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
    ]
    live = {
        n.name
        for n in functions
        if [a.arg for a in n.args.args] == ["campaign"]
        and not (
            n.args.kwonlyargs or n.args.posonlyargs or n.args.vararg or n.args.kwarg
        )
    }
    names = {n.name for n in functions}
    results = cases(data)
    outcomes = dict(results)
    if not (
        len(names) == len(functions) == len(results) == 22
        and names == outcomes.keys()
        and len(live) == 20
    ):
        raise ValueError
    rows = []
    for fgm, (scenario, oracle, reqs) in bindings.items():
        prefix = f"test_fgm_{fgm[4:]}_"
        tests = sorted(t for t in live if t.startswith(prefix))
        (positive,) = [t for t in tests if t.startswith(prefix + "positive_")]
        (negative,) = [t for t in tests if t.startswith(prefix + "negative_")]
        res = counts([outcomes[t] for t in tests])
        for req in reqs:
            rows.append(
                dict(
                    case_id=f"{TASK}-{fgm}-{req}",
                    fgm_id=fgm,
                    requirement_id=req,
                    lld_v1_1_section_7_2=dict(scenario=scenario, oracle=oracle),
                    positive_test=positive,
                    negative_test=negative,
                    real_backend_tests=tests,
                    required_backend="real memory metadata/content/full-text/vector stack: PostgreSQL 16, Qdrant 1.15.1, OpenBao 2.6.2 transit",
                    result=res,
                    status="PASS" if res["passed"] == 2 else "FAIL",
                )
            )
    if len(rows) != 13 or len({r["case_id"] for r in rows}) != 13:
        raise ValueError
    return sorted(names - live), rows


def manifest(previous: Row, rows: list[Row], ev: bytes, raw: bytes) -> Row:
    artifacts = [
        a for a in previous["artifacts"] if a["task_id"] not in (TASK, TASK + "-RAW")
    ]
    results = [r for r in previous["requirement_results"] if r["task_id"] != TASK]
    digest = sha(raw)
    artifacts.extend(
        [
            dict(path=TASK + ".json", sha256=sha(ev), task_id=TASK),
            dict(path=TASK + ".log", sha256=digest, task_id=TASK + "-RAW"),
        ]
    )
    for row in rows:
        results.append(
            dict(
                case_id=row["case_id"],
                evidence_path=TASK + ".json",
                fgm_id=row["fgm_id"],
                raw_output_path=TASK + ".log",
                raw_output_sha256=digest,
                requirement_id=row["requirement_id"],
                status=row["status"],
                task_id=TASK,
                tests=row["real_backend_tests"],
            )
        )
    return dict(previous, artifacts=artifacts, requirement_results=results)


def artifact(
    log: Log, label: str, note: str, data: bytes, summary: bytes | None = None
) -> Row:
    cmd = f"captured artifact: {note}"
    entry: Row = dict(
        label=label,
        command=cmd,
        raw_sha256=log.add(label, cmd, 0, data),
        status="PASS",
        exit_code=0,
    )
    if label.endswith("junit"):
        if label == "reports-portfolio-junit":
            # Pytest included successful subtests only in the suite counter.
            # Reconcile the original transcript without fabricating identities.
            match = re.fullmatch(
                rb"(\d+) passed, (\d+) subtests passed in [0-9]+\.[0-9]+s",
                (summary or b"").strip().split(b"\n")[-1],
            )
            if not match:
                raise ValueError
            passed, subtests = map(int, match.groups())
            result = counts([o for _, o in cases(data, subtests=subtests)])
            if result["passed"] != passed:
                raise ValueError
            result["passed"] += subtests
        else:
            if summary is not None:
                raise ValueError
            result = counts([o for _, o in cases(data)])
        entry["result"] = result
        if result["failed"] or result["skipped"]:
            entry["status"] = "FAIL"
    elif label == "full-suite-campaign-result":
        res = _loads(data)
        c = res["counts"]
        if (
            res["status"] != "PASS"
            or res["candidate_head"] != CODE
            or c["errors"]
            or c["failures"]
            or c["skipped"]
        ):
            entry["status"] = "FAIL"
        entry["result"] = dict(
            passed=c["tests"],
            failed=c["errors"] + c["failures"],
            skipped=c["skipped"],
            not_executed=0,
        )
    elif label in ("session-teardown-result", "exact-junit-union"):
        if _loads(data)["status"] != "PASS":
            entry["status"] = "FAIL"
    elif label == "mutation-probe-result":
        probe = _loads(data)
        total = len(probe["mutants"])
        failed = len(probe["survivors"])
        entry["result"] = dict(mutants=total, killed=total - failed, failed=failed)
        if failed or probe["M0-baseline"]["exit_code"] != 0:
            entry["status"] = "FAIL"
    return entry


def command_rows(files: dict[str, bytes], log: Log) -> list[Row]:
    rows = _loads(files["q/commands.json"])
    worktree = rows[2]["command"][0].removesuffix("/ocor-runtime/.venv/bin/python")
    home = Path(worktree).parents[4]
    entries = []
    for label, row in zip(LABELS, rows, strict=True):
        if row["label"] != label or row["head_sha"] != CODE:
            raise ValueError
        cmd = (
            " ".join(row["command"])
            .replace(worktree, "<worktree>")
            .replace(str(home), "~")
        )
        if row.get("environment"):
            cmd = f"{row['environment']} {cmd}"
        entry = {
            k: row[k]
            for k in ("label", "exit_code", "status", "duration_seconds", "head_sha")
        }
        entry.update(
            command=cmd,
            raw_sha256=log.add(label, cmd, row["exit_code"], files[f"q/{label}.log"]),
        )
        if row.get("restored_tracked_rewrites"):
            entry["restored_tracked_rewrites"] = row["restored_tracked_rewrites"]
        if "result" in row:
            r = row["result"]
            entry["result"] = dict(
                passed=r["passed"],
                failed=r["failed"] + r["errors"],
                skipped=r["skipped"],
                not_executed=0,
            )
        entries.append(entry)
    return entries


def build(root: Path) -> tuple[bytes, bytes, bytes]:
    files = capture(root)
    log = Log()
    commands = command_rows(files, log)
    commands.extend(
        artifact(
            log,
            label,
            note,
            files[path],
            files["q/reports-portfolio.log"]
            if label == "reports-portfolio-junit"
            else None,
        )
        for label, path, note in ARTIFACTS
    )
    observations: list[Row] = []
    red_digest = log.add(
        "tdd-red-module-absent",
        "RED before the module existed (git archive of origin/main 607ed958899c): <worktree>/ocor-runtime/.venv/bin/python -m pytest -q -p no:cacheprovider ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py",
        4,
        files["red-absent.log"],
    )
    observations.append(
        {
            "label": "diagnostic-attempt0-host-toolchain",
            "note": "NOT_EXECUTED, never counted: a first full-suite start on the same code commit used host tools that do not match infra/toolchain.lock.json (uv 0.13.5, docker CLI 29.9.2, node 22) and lacked the locked kind/helm/kubectl; the implementer interrupted it with SIGINT before any result, tore the stack down and re-bootstrapped with the locked toolchain; the qualifying campaign is the later complete run",
            "raw_sha256": log.add(
                "diagnostic-attempt0-host-toolchain",
                "interrupted non-qualifying start (never PASS or FAIL)",
                1,
                files["attempts/attempt0-host-toolchain/full-suite.log"],
            ),
        }
    )
    pm = files["power-monitor.log"]
    pm_lines = pm.decode().splitlines()
    off = [line.split()[0] for line in pm_lines if " ac=0 " in line]
    observations.append(
        {
            "label": "full-suite-power-monitor",
            "raw_sha256": log.add(
                "full-suite-power-monitor",
                "per-minute mains/battery/load samples during the qualifying full suite",
                0,
                pm,
            ),
            "note": f"context only, not a gate: mains online in {len(pm_lines) - len(off)} of {len(pm_lines)} per-minute samples; on battery at {', '.join(off) or 'none'} (battery not critical, >= 20%); the qualifying full suite PASS 3202/3202 in its archived campaign result.",
        }
    )
    for label, path, note in INTERRUPTED:
        observations.append(
            {
                "label": label,
                "note": "NOT_EXECUTED (infrastructure interruption: host on critical battery), never counted as PASS or FAIL; the qualifying campaign is the complete repeat on mains power. "
                + note,
                "raw_sha256": log.add(
                    label,
                    f"diagnostic artifact: {note}",
                    1 if label.endswith("result") else 0,
                    files[path],
                ),
            }
        )
    raw = log.bytes()
    blobs = {path: git("blob", path) for path in INPUT_PATHS}
    structural, requirement_results = bind(blobs[MODULE], files["q/task-3.xml"])
    tree = subprocess.check_output(
        ["git", "--no-replace-objects", "rev-parse", CODE + ":inputs"],
        cwd=Path(__file__).resolve().parents[2],
        stderr=subprocess.DEVNULL,
        timeout=15,
    )
    inputs = {
        "inputs_tree": tree.decode().strip(),
        **{p: sha(b) for p, b in blobs.items()},
    }
    meta = _loads(files["evidence_meta.json"])
    record = {
        "schema_version": "1.0",
        "task_id": TASK,
        "repair_cycle": meta["repair_cycle"],
        "status": "CANDIDATE_AWAITING_INDEPENDENT_VERIFICATION",
        "result": "PASS",
        "commit": CODE,
        "created_at": CREATED,
        "environment": meta["environment"],
        "inputs": inputs,
        "inputs_tree_definition": "git rev-parse <commit>:inputs (tree della directory inputs/ immutabile)",
        "raw_output_format": "JSONL: una riga per comando/artefatto con label, command, exit_code, sha256 dei byte UTF-8 archiviati e output integrale; le credenziali locali generate (valori di .ocor/bootstrap.env) sono sostituite prima dell'archiviazione e dell'hash; DSN mostrato come <local generated credential>",
        "raw_output_redactions": {},
        "raw_output_sha256": sha(raw),
        "commands": commands,
        "parameterized_case_identity_publication": {
            "authority": "REM-0019-SEALED-SYNTHETIC-SECRET-SCANNER (2026-10-15)",
            "method": "All parametrized JUnit testcase names retain the test function name and replace the full parameterized identity by SHA256; only publication changes, original counts and local exact JUnit union unchanged",
            "redacted_identity_counts": log.identities,
            "acquired_source_sha256_before_publication_redaction": log.sources,
        },
        "backend_classification": "AST: a test whose only parameter is the campaign fixture (real PostgreSQL 16, Qdrant 1.15.1 and OpenBao 2.6.2) is a real_backend test; every FGM positive and negative case is one; the two structural tests take no fixture and are never counted as FGM results",
        "structural_tests": structural,
        "requirement_results": requirement_results,
        "observations": observations,
        "tdd": dict(meta["tdd"], red_raw_sha256=red_digest),
        "sealed_dependencies": meta["sealed_dependencies"],
        "session_teardown": _loads(files["q/teardown.json"]),
        "design": meta["design"],
        "normative_interpretations": meta["normative_interpretations"],
        "residual_risks": meta["residual_risks"],
        "requirement_coverage_note": meta["requirement_coverage_note"],
        "rollback_procedure_verified": meta["rollback"],
        "roles": meta["roles"],
        "reproducible_check": meta["reproducible_check"],
        "claims": {
            "E1": 0,
            "E2": 0,
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO_GO",
            "runtime_conformance": "NOT_ESTABLISHED",
        },
    }
    if any(c["status"] != "PASS" for c in commands) or any(
        r["status"] != "PASS" for r in requirement_results
    ):
        record["result"] = "FAIL"
    ev = (
        json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()
    initial = dict(
        artifacts=[],
        created_at=CREATED,
        gate="G6",
        requirement_results=[],
        schema_version="1.0",
    )
    index = manifest(initial, requirement_results, ev, raw)
    return ev, raw, (json.dumps(index, indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    try:
        _, archive = sys.argv
        ev, raw, _ = build(Path(archive))
        record = _loads(ev)
        result = next(
            c["result"] for c in record["commands"] if c["label"] == "task-junit"
        )
        print(
            json.dumps(
                dict(
                    result=record["result"],
                    cases=sum(result.values()),
                    requirement_results=len(record["requirement_results"]),
                    raw_sha256=sha(raw),
                    evidence_sha256=sha(ev),
                )
            )
        )
        return 0
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ET.ParseError,
        subprocess.SubprocessError,
        StopIteration,
        SyntaxError,
    ):
        print("Invalid 0061 archive or Git input", file=sys.stderr)
        return 2


# -- REM-0049 producer profile (inventory row 189) -----------------------------
# Ported from ~/.ocor-codex/rem-0049-tools/build_evidence.py, 610 lines, SHA-256
# 01f646046f909ec1d44107cc30e281356b5feb9649427f8178e563542aea2654.
# Only the pure transformations from data and observations to cited results are
# ported: JUnit reading and counting, case identity, the failure excerpt and the
# manifest insertion. Campaign orchestration, Git and file access, credential
# loading, state and manifest writes are excluded and stay in the source record.
# Every function rejects a wrong type with ValueError; it never mutates its
# arguments and never touches the filesystem.


def rem0049_junit_cases(xml_text: str) -> list[tuple[str, str, str]]:
    """(classname, name, outcome) per testcase, exactly as the source loop."""
    if not isinstance(xml_text, str):
        raise ValueError("expected the JUnit XML text")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as error:
        raise ValueError("invalid JUnit XML") from error
    out: list[tuple[str, str, str]] = []
    for case in root.iter("testcase"):
        classname, name = case.get("classname", ""), case.get("name", "")
        outcome = "PASS"
        for child in case:
            if child.tag in ("failure", "error"):
                outcome = "FAIL"
            elif child.tag == "skipped":
                outcome = "SKIPPED"
        out.append((classname, name, outcome))
    return out


def rem0049_counts(cases: list[tuple[str, str, str]]) -> dict[str, int]:
    """The source Counter over the third field, with not_executed fixed to 0."""
    if not isinstance(cases, list):
        raise ValueError("expected a list of cases")
    for case in cases:
        if (
            not isinstance(case, tuple)
            or len(case) != 3
            or not all(isinstance(part, str) for part in case)
        ):
            raise ValueError("expected (classname, name, outcome) strings")
    counter = Counter(outcome for *_, outcome in cases)
    return {
        "passed": counter["PASS"],
        "failed": counter["FAIL"],
        "skipped": counter["SKIPPED"],
        "not_executed": 0,
    }


def rem0049_node_id(classname: str, name: str) -> str:
    """The source's pytest node id for a JUnit testcase."""
    if not isinstance(classname, str) or not isinstance(name, str):
        raise ValueError("expected strings")
    return "ocor-runtime/" + classname.replace(".", "/") + ".py::" + name


def rem0049_base_name(name: str) -> str:
    """The source's parametrisation stripping."""
    if not isinstance(name, str):
        raise ValueError("expected a test name")
    return re.sub(r"\[.*", "", name)


def rem0049_excerpt(text: str) -> bytes:
    """The source's failure lines and final counters, as UTF-8 bytes."""
    if not isinstance(text, str):
        raise ValueError("expected the pytest output text")
    return (
        "".join(
            line + "\n"
            for line in text.splitlines()
            if line.startswith(("FAILED ", "ERROR "))
            or re.match(r"^=*\s*\d+ (failed|passed|error)", line)
        )
    ).encode()


def rem0049_manifest_prepend(
    manifest: dict[str, Any],
    new_name: str,
    task_id: str,
    data: bytes,
    raw: bytes,
) -> dict[str, Any]:
    """A copy of the manifest with the record and its raw log prepended."""
    if not isinstance(manifest, dict) or not isinstance(manifest.get("artifacts"), list):
        raise ValueError("expected a manifest with an artifacts list")
    if not isinstance(new_name, str) or not new_name.endswith(".json"):
        raise ValueError("expected the record file name")
    if not isinstance(task_id, str) or not task_id:
        raise ValueError("expected a task id")
    if not isinstance(data, bytes) or not isinstance(raw, bytes):
        raise ValueError("expected the record and raw bytes")
    artifacts = manifest["artifacts"]
    for artifact in artifacts:
        if not isinstance(artifact, dict) or not isinstance(artifact.get("path"), str):
            raise ValueError("expected artifact entries with a path")
        if artifact["path"] in (new_name, new_name.removesuffix(".json") + ".log"):
            raise ValueError("the record is already listed")
    entries = [
        {"path": new_name, "sha256": sha(data), "task_id": task_id},
        {
            "path": new_name.removesuffix(".json") + ".log",
            "sha256": sha(raw),
            "task_id": task_id + "-RAW",
        },
    ]
    return dict(manifest, artifacts=entries + artifacts)


# -- REM-0051 producer profile (inventory row 190) -----------------------------
# Ported from ~/.ocor-codex/rem-0051-tools/build_evidence.py, 675 lines, SHA-256
# f7f3750de95a2bd5fd944bb5bf9b07565c19dcc6204cef217a941aef6d5a447a.
# Only the pure transformations from data and observations to cited results are
# ported: case identity (with and without the ocor-runtime prefix), per-module
# selection, the PASS/FAIL result of matched cases, the credential and DSN
# redaction, and the manifest insertion that preserves the original key order.
# The JUnit loop, the outcome counter and the parametrisation stripping are
# repeated verbatim from row 189 and are proven against this source by a
# differential test. Campaign orchestration, Git and file access, credential
# loading, state and manifest writes are excluded and stay in the source record.
# Every function rejects a wrong type with ValueError; it never mutates its
# arguments and never touches the filesystem.


def rem0051_node_id(classname: str, name: str) -> str:
    """The source's pytest node id, prefixing ocor-runtime when absent."""
    if not isinstance(classname, str) or not isinstance(name, str):
        raise ValueError("expected strings")
    parts = classname.split(".")
    if parts[0] != "ocor-runtime":
        parts = ["ocor-runtime", *parts]
    try:
        k = next(i for i, p in enumerate(parts) if p.startswith("test_"))
    except StopIteration as error:
        raise ValueError("no test module part in the classname") from error
    return "/".join(parts[: k + 1]) + ".py::" + "::".join(parts[k + 1 :] + [name])


def rem0051_report_node(classname: str, name: str) -> str:
    """The source's report node id: no ocor-runtime prefix is inserted."""
    if not isinstance(classname, str) or not isinstance(name, str):
        raise ValueError("expected strings")
    parts = classname.split(".")
    try:
        k = next(i for i, p in enumerate(parts) if p.startswith("test_"))
    except StopIteration as error:
        raise ValueError("no test module part in the classname") from error
    return "/".join(parts[: k + 1]) + ".py::" + "::".join(parts[k + 1 :] + [name])


def rem0051_module_cases(cases: list[tuple[str, str, str]], module: str) -> list[tuple[str, str, str]]:
    """The source's per-module selection, with the node id of each case (suffix form)."""
    return _rem0051_select_module(cases, module, whole_part=False)


def rem0051r1_module_cases(
    cases: list[tuple[str, str, str]], module: str
) -> list[tuple[str, str, str]]:
    """The repair-1/2 selection: the module must be a whole classname part."""
    return _rem0051_select_module(cases, module, whole_part=True)


def _rem0051_select_module(
    cases: list[tuple[str, str, str]], module: str, *, whole_part: bool
) -> list[tuple[str, str, str]]:
    if not isinstance(module, str):
        raise ValueError("expected the module name")
    if not isinstance(cases, list):
        raise ValueError("expected a list of cases")
    out: list[tuple[str, str, str]] = []
    for case in cases:
        if (
            not isinstance(case, tuple)
            or len(case) != 3
            or not all(isinstance(part, str) for part in case)
        ):
            raise ValueError("expected (classname, name, outcome) strings")
        classname, name, outcome = case
        if whole_part:
            selected = module in classname.split(".")
        else:
            selected = classname.endswith(module)
        if selected:
            out.append((rem0051_node_id(classname, name), name, outcome))
    return out


def rem0051_result_for(cases: list[tuple[str, str, str]]) -> tuple[dict[str, int], str]:
    """The source's counts and PASS/FAIL status for the matched cases."""
    counts = rem0049_counts(cases)
    return counts, "PASS" if counts["failed"] == counts["skipped"] == 0 and counts["passed"] else "FAIL"


def rem0051_redact(data: bytes, secrets: dict[str, str]) -> tuple[bytes, dict[str, int]]:
    """The source's credential and DSN redaction, with the counts it records."""
    if not isinstance(data, bytes):
        raise ValueError("expected the raw bytes")
    if not isinstance(secrets, dict):
        raise ValueError("expected the secrets mapping")
    for key, value in secrets.items():
        if not isinstance(key, str) or not isinstance(value, str) or not key or not value:
            raise ValueError("expected non-empty string secret names and values")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("the raw output is not valid UTF-8") from error
    redactions: dict[str, int] = {}
    for key, value in secrets.items():
        name = key.split("@", 1)[0]
        n = text.count(value)
        if n:
            redactions[name] = redactions.get(name, 0) + n
            text = text.replace(value, f"<redacted:{name}>")
    text, n = re.subn(
        r"\b((?:OCOR_LOCAL|OCOR_SPIRE_JOIN)[A-Z0-9_]*)=([^\s\"',<]{8,})",
        r"\1=<redacted:\1>",
        text,
    )
    if n:
        redactions["lane-env-assignment"] = redactions.get("lane-env-assignment", 0) + n
    text = re.sub(
        r"postgresql://(ocor|temporal):[^@\s]+@",
        r"postgresql://\1:<redacted:dsn-password>@",
        text,
    )
    return text.encode("utf-8"), redactions


def rem0051_manifest_prepend(
    original: str,
    new_name: str,
    task_id: str,
    data: bytes,
    raw: bytes,
) -> str:
    """The source's manifest insertion, keeping the original key order when unsorted."""
    if not isinstance(original, str):
        raise ValueError("expected the manifest text")
    if not isinstance(new_name, str) or not new_name.endswith(".json"):
        raise ValueError("expected the record file name")
    if not isinstance(task_id, str) or not task_id:
        raise ValueError("expected a task id")
    if not isinstance(data, bytes) or not isinstance(raw, bytes):
        raise ValueError("expected the record and raw bytes")
    try:
        manifest = _loads(original)
    except json.JSONDecodeError as error:
        raise ValueError("invalid manifest JSON") from error
    if not isinstance(manifest, dict) or not isinstance(manifest.get("artifacts"), list):
        raise ValueError("expected a manifest with an artifacts list")
    stem = new_name.removesuffix(".json")
    for artifact in manifest["artifacts"]:
        if not isinstance(artifact, dict) or not isinstance(artifact.get("path"), str):
            raise ValueError("expected artifact entries with a path")
        if artifact["path"] in (new_name, f"{stem}.log"):
            raise ValueError("the record is already listed")
    manifest["artifacts"] = [
        {"path": new_name, "sha256": sha(data), "task_id": task_id},
        {"path": f"{stem}.log", "sha256": sha(raw), "task_id": f"{task_id}-RAW"},
    ] + manifest["artifacts"]
    sort = original == json.dumps(_loads(original), indent=2, sort_keys=True) + "\n"
    return json.dumps(manifest, indent=2, sort_keys=sort) + "\n"


# -- REM-0051 repair-2 producer profile (inventory row 191) --------------------
# Ported from ~/.ocor-codex/rem-0051-r2-tools/build_evidence.py, 764 lines,
# SHA-256 8a0d7e684a76600c6157a15126ea3549d4761fbf7ce8e1dc2b728168fb07b782.
# Only the pure projections of observations to cited results are ported: the
# power summary of the campaign readings, the memory observation of the host
# samples, and the typed service status of a verification log. The JUnit loop,
# the outcome counter, the node identity, the redaction and the manifest
# insertion are repeated from rows 189 and 190 and are proven against this
# source by differential tests. Excluded and left in the source record: the
# campaign orchestration, Git and filesystem access, credential loading, the
# writes of records and manifests, the sealing, and nodes_result, which maps
# unit node lists over the three campaign runs. Every function rejects a wrong
# type with ValueError, never mutates its arguments and never touches the
# filesystem or a process.

_DIGEST_HEX = re.compile(r"[0-9a-f]{64}")


def rem0051r2_power_summary(lines: list[str]) -> tuple[bool, dict[str, object]]:
    """The source's mains flag and power summary of the campaign readings."""
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise ValueError("expected the power log lines")
    readings = [line.split() for line in lines if line.strip()]
    if not readings:
        raise ValueError("no power readings")
    for reading in readings:
        if (
            len(reading) != 3
            or reading[1] not in ("ac=0", "ac=1")
            or not reading[2].startswith("bat=")
        ):
            raise ValueError("malformed power reading")
    mains = all(" ac=1 " in line for line in lines if line.strip())
    intervals: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for timestamp, source, battery in readings:
        if source == "ac=0":
            if current is None:
                current = {
                    "first_battery_reading": timestamp,
                    "battery_capacity_start": battery.removeprefix("bat="),
                }
            current.update(
                {
                    "last_battery_reading": timestamp,
                    "battery_capacity_end": battery.removeprefix("bat="),
                }
            )
        elif current is not None:
            intervals.append(current)
            current = None
    if current is not None:
        intervals.append(current)
    summary: dict[str, object] = {
        "readings": len(readings),
        "mains_readings": sum(1 for reading in readings if reading[1] == "ac=1"),
        "battery_readings": sum(1 for reading in readings if reading[1] == "ac=0"),
        "battery_intervals": intervals,
        "battery_capacity_first": readings[0][2].removeprefix("bat="),
        "battery_capacity_last": readings[-1][2].removeprefix("bat="),
    }
    return mains, summary


def rem0051r2_mem_observation(
    lines: list[str], log_sha256: str
) -> dict[str, object]:
    """The source's memory observation of the host samples of the campaign."""
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise ValueError("expected the memory log lines")
    if not isinstance(log_sha256, str) or _DIGEST_HEX.fullmatch(log_sha256) is None:
        raise ValueError("expected the raw log digest")
    samples = [line.split() for line in lines if line.strip()]
    if not samples:
        raise ValueError("no memory samples")
    for sample in samples:
        if len(sample) < 3:
            raise ValueError("malformed memory sample")
    try:
        available = [_decimal(sample[2]) for sample in samples]
        total = _decimal(samples[0][1])
    except ValueError as error:
        raise ValueError("non-numeric memory sample") from error
    return {
        "interval_seconds": 5,
        "samples": len(samples),
        "mem_total_kib": total,
        "mem_available_start_mib": round(available[0] / 1024, 1),
        "mem_available_min_mib": round(min(available) / 1024, 1),
        "peak_two_lane_occupancy_mib": round((available[0] - min(available)) / 1024, 1),
        "guard_mib": 3000,
        "guard_respected": min(available) / 1024 > 3000,
        "log_sha256": log_sha256,
    }


def rem0051r2_typed_status(log_text: str) -> dict[str, str]:
    """The source's service statuses of a passing typed verification log."""
    if not isinstance(log_text, str):
        raise ValueError("expected the typed check log text")
    try:
        payload = _loads(log_text)
    except json.JSONDecodeError as error:
        raise ValueError("invalid typed check log JSON") from error
    if not isinstance(payload, dict):
        raise ValueError("expected a typed check log object")
    if payload.get("status") != "PASS":
        raise ValueError("the typed check did not pass")
    services = payload.get("services")
    if not isinstance(services, list):
        raise ValueError("expected a services list")
    statuses: dict[str, str] = {}
    for item in services:
        if not isinstance(item, dict):
            raise ValueError("expected service entries")
        service = item.get("service")
        status = item.get("status")
        if not isinstance(service, str) or not isinstance(status, str):
            raise ValueError("expected string service and status")
        statuses[service] = status
    return statuses


# -- REM-0052 producer profile (inventory row 193) -----------------------------
# Ported from ~/.ocor-codex/rem-0052-tools/build_evidence.py, 724 lines, SHA-256
# 6b9385384dc284099fa7a72d15e1f6b5de18bccce17b20e3655ecc74a247d04d.
# Only the pure projection of the unit's listed tests to the entries that back a
# test path is ported. The campaign orchestration, Git and filesystem access,
# credential loading, record and manifest writes, sealing, and the helpers that
# depend on the three campaign runs (nodes_result, previous_of, record_base,
# inputs_for, why) are excluded and stay in the source record. The JUnit loop,
# the counter, the node identities, the per-module selection, the redaction, the
# result, the typed status and the manifest insertion are shared variants,
# proven against this source by differential tests.


def rem0052_listed_for(
    path: str, listed: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The source's listed-test entries whose path field names the test path."""
    if not isinstance(path, str) or not path:
        raise ValueError("expected the test path")
    if not isinstance(listed, list):
        raise ValueError("expected the listed tests")
    out: list[dict[str, Any]] = []
    for item in listed:
        if not isinstance(item, dict):
            raise ValueError("expected listed test entries")
        value = item.get("path")
        if not isinstance(value, str) or not value:
            raise ValueError("expected a path in each listed test")
        if path in [part.strip() for part in value.split(",")]:
            out.append(dict(item))
    return out


# -- REM-0054 producer profile (inventory row 195) -----------------------------
# Ported from ~/.ocor-codex/rem-0054-tools/build_evidence.py, 731 lines,
# SHA-256 a81b92ef2b502d1f63e2585d90de52d5c5d108079fda089a874b519d423edfc4.
# Only the pure projection of the unit's listed tests to the entries that back a
# test path is new: the source concatenates three categories before selecting.
# The campaign orchestration, Git and filesystem access, credential loading,
# record and manifest writes, sealing, and the helpers that depend on the
# campaign runs (nodes_result, previous_of, record_base, inputs_for, why) are
# excluded and stay in the source record. The JUnit loop, the counter, the node
# identities, the per-module selection, the redaction, the result, the typed
# status and the manifest insertion are shared variants, proven against their
# sources by differential tests.

LISTED_CATEGORIES = ("adapted", "adapted_by_decision", "realigned")


def rem0054_listed_for(
    path: str, listed: dict[str, Any]
) -> list[dict[str, Any]]:
    """The source's listed tests across the three categories, in source order."""
    if not isinstance(path, str) or not path:
        raise ValueError("expected the test path")
    if not isinstance(listed, dict):
        raise ValueError("expected the listed tests by category")
    entries: list[dict[str, Any]] = []
    for category in LISTED_CATEGORIES:
        bucket = listed.get(category)
        if not isinstance(bucket, list):
            raise ValueError(f"expected a list for {category}")
        entries.extend(bucket)
    return rem0052_listed_for(path, entries)


# -- REM-0054 repair cycle 1 producer profile (inventory row 196) -------------
# Ported from ~/.ocor-codex/rem-0054-tools/build_evidence_cycle1.py, 816 lines,
# SHA-256 5022d4ba50e42bebc9a420cef3811dd39c51b5403dce47830c93d32ad5423a6c.
# Only the pure selection of the requalification records and of the tasks the
# drift validator must list is ported: the source prefers an explicit
# requalification record, excludes the sealed record it computes by hand, and
# keeps the plan order. The campaign assembly, Git and filesystem access,
# credential loading, record and manifest writes, sealing, and the helpers
# that depend on the campaign runs (previous_of, why, record_base, inputs_for,
# nodes_result) are excluded and stay in the source record.


def rem0054_requalification_gates(classification: object) -> dict[str, str]:
    """The gate of each planned requalification, preferring its new record."""
    if not isinstance(classification, list):
        raise ValueError("expected the planned requalifications")
    gates: dict[str, str] = {}
    for entry in classification:
        if not isinstance(entry, dict):
            raise ValueError("expected requalification entries")
        task_id = entry.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("expected a task identifier")
        if task_id in gates:
            raise ValueError(f"duplicate task {task_id}")
        requalification = entry.get("requalification_record")
        if requalification is None:
            selected = entry.get("latest_record")
        elif isinstance(requalification, str) and requalification:
            selected = requalification
        else:
            raise ValueError(f"expected a requalification record for {task_id}")
        if not isinstance(selected, str) or not selected:
            raise ValueError(f"expected a record path for {task_id}")
        parts = selected.split("/")
        if len(parts) < 3:
            raise ValueError(f"expected a gate in the record path of {task_id}")
        gate = parts[2]
        if len(gate) < 2 or gate[0] != "G" or not gate[1:].isdigit():
            raise ValueError(f"expected a gate in the record path of {task_id}")
        gates[task_id] = gate
    return gates


def rem0054_expected_drift(gates: object, not_selected: object) -> list[str]:
    """The tasks the drift validator must list, excluding the unselected one."""
    if not isinstance(gates, dict):
        raise ValueError("expected the requalification gates")
    for task_id, gate in gates.items():
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("expected a task identifier")
        if not isinstance(gate, str) or not gate:
            raise ValueError(f"expected a gate for {task_id}")
    if not isinstance(not_selected, str) or not not_selected:
        raise ValueError("expected the task the drift validator does not select")
    if not_selected not in gates:
        raise ValueError(f"the unselected task {not_selected} is not planned")
    return sorted(task_id for task_id in gates if task_id != not_selected)


if __name__ == "__main__":
    sys.exit(main())
