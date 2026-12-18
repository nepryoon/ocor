"""Reproduce historical G4/G5 task and remediation diagnostics from committed objects.

This is not a qualification gate. In particular the original task JUnit map
uses the last outcome for each name, and the full suite compares counters.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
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


LEGACY = "0050-repair1"
SIGNATURES = {
    "0051-repair1": ("15 failed, 6 passed", "FAILED"),
    "0052": ("ModuleNotFoundError: No module named 'ocor_runtime.memory.retrieval'",),
    "0053-repair2": (
        "ModuleNotFoundError: No module named 'ocor_runtime.memory.embeddings'",
    ),
    "0054": (
        "ModuleNotFoundError: No module named 'ocor_runtime.memory.consolidation'",
    ),
}
GATE = "reports/evidence/G5"
MANIFEST = f"{GATE}/MANIFEST.json"


@dataclass(frozen=True)
class History:
    base: str
    cycle: int
    branch: str
    markers: dict[str, tuple[str, int]]


PROMOTION = {
    "red-module-absent": ("No module named 'ocor_runtime.memory.promotion'", 1),
    "red-c6-consumer-absent": ("cannot import name 'C6MemoryPromotionConsumer'", 1),
    "red-self-vouched-delegation": ("DID NOT RAISE", 1),
    "repair1-evidence-classification": ("wrongly_classified_as_real_backend", 1),
}
OPERATIONS = {
    "module-absent": ("No module named 'ocor_runtime.memory.operations'", 1),
    "inventory-race": ("DID NOT RAISE", 1),
    "quota-writer": ("cannot import name 'MemoryQuotaWriter'", 4),
    "backup-restore": ("cannot import name 'MemoryBackupService'", 1),
}
FIXED = {
    "0055-r1": History(
        "1584b5e5626fb738dd0c4fde01957cda7a5fb80c",
        1,
        "task/OCOR-DEV-0055-retention-expiry-revocation-forgetting-legal-hold",
        {
            "red": (
                "ModuleNotFoundError: No module named 'ocor_runtime.memory.lifecycle'",
                1,
            ),
            "red-cycle-1-vf001": ("DID NOT RAISE MemoryAdmissionError", 3),
            "red-cycle-1-vf002": ("DID NOT RAISE MemoryRetrievalError", 13),
        },
    ),
    "0056-repair1": History(
        "1bf0e9244e2e831c396813bf7bdea0999bba0623",
        1,
        "task/OCOR-DEV-0056-deletion-saga-restore-reconciliation",
        {
            "repair1-uppercase-reason": ("CLASSIFIED_CONTENT", 1),
            "repair1-success-audit": ("DID NOT RAISE", 1),
            "repair1-unit": ("unexpected keyword argument 'audit'", 1),
            "repair1-live": (
                "restore denial returned without a durable audit event",
                1,
            ),
            "claude-red-authority": (
                "has no attribute 'AuthenticatedDeletionCheckpointAuthority'",
                21,
            ),
            "claude-red-restored-search": (
                "has no attribute 'RestoredMemorySearch'",
                4,
            ),
            "codex-red-checkpoint": (
                "No module named 'ocor_runtime.memory.deletion'",
                1,
            ),
        },
    ),
    "0057": History(
        "e6d80fe37f6d4ffdd8c71bc51e4a5ede2515b432",
        0,
        "task/OCOR-DEV-0057-context-assembly-receipts",
        {
            "red-module-absent": ("No module named 'ocor_runtime.memory.context'", 1),
        },
    ),
    **{
        f"0058-repair{cycle}": History(
            "e53d602e1e6e00c8b5d6270c7f4c059f36193bde",
            cycle,
            "task/OCOR-DEV-0058-memory-promotion-c6-c3",
            PROMOTION,
        )
        for cycle in (1, 2)
    },
    **{
        name: History(
            "5ea0713db2844e67de488e916466d6058adaeaf9",
            cycle,
            "task/OCOR-DEV-0059-memory-operations",
            markers,
        )
        for cycle, (name, markers) in enumerate(
            [
                ("0059", OPERATIONS),
                (
                    "0059-repair1",
                    {**OPERATIONS, "repair1-stop-inventory": ("DID NOT RAISE", 12)},
                ),
            ]
        )
    },
}
WIP_LABEL = "codex-wip-log-5edd6cd"


def uses_campaign(profile: str) -> bool:
    return profile in FIXED and profile != "0055-r1"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Repository:
    path: Path

    def git(self, *args: str) -> bytes:
        return subprocess.check_output(
            ["git", "--no-replace-objects", *args],
            cwd=self.path,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )

    def blob(self, ref: str, path: str) -> bytes:
        return self.git("cat-file", "blob", "--end-of-options", f"{ref}:{path}")

    def resolve(self, spec: str) -> str:
        return (
            self.git("rev-parse", "--verify", "--end-of-options", spec).decode().strip()
        )

    def is_ancestor(self, commit: str, head: str) -> bool:
        try:
            self.git("merge-base", "--is-ancestor", commit, head)
        except subprocess.CalledProcessError as exc:
            if exc.returncode == 1:
                return False
            raise
        return True


def check_inputs(
    repo: Repository, head: str, record: dict[str, Any], errors: list[str], task: str
) -> None:
    commit = record["commit"]
    if (
        not re.fullmatch("[0-9a-f]{40}", commit)
        or repo.resolve(commit + "^{commit}") != commit
    ):
        raise ValueError("invalid recorded commit")
    if not repo.is_ancestor(commit, head):
        errors.append("commit is not an ancestor of head")
    paths = repo.git("diff", "--name-only", "-z", commit, head, "--").decode()
    extra = set(paths.split("\0")) - {
        "",
        f"{GATE}/{task}.json",
        f"{GATE}/{task}.log",
        MANIFEST,
    }
    if extra:
        errors.append(f"non-evidence changes after commit: {sorted(extra)}")
    for path, digest in record["inputs"].items():
        for ref in (commit, head):
            tree = path == "inputs_tree"
            actual = (
                repo.resolve(f"{ref}:inputs") if tree else sha(repo.blob(ref, path))
            )
            if actual != digest:
                message = f"input mismatch {path}"
                if task == "OCOR-DEV-0050":
                    message = (
                        "inputs tree mismatch"
                        if tree
                        else f"input hash mismatch {path}"
                    )
                errors.append(f"{message} at {ref}")


def check_repair(record: dict[str, Any], errors: list[str]) -> None:
    expected = ["VF-001", "VF-002", "VF-003"]
    if (
        record.get("repair_cycle") != 2
        or [f["id"] for f in record["repair"]["findings"]] != expected
        or [f["id"] for f in record["repair"]["previous_cycle"]["findings"]]
        != [*expected, "VF-004"]
    ):
        errors.append("repair record mismatch")
    risks = record["residual_risks"]
    if any(
        "next unit after this task" in risk or "remediation of OCOR-DEV-0052" in risk
        for risk in risks
    ):
        errors.append(
            "residual still attributes coverage to an unregistered remediation"
        )
    if any("OCOR-DEV-0058" in risk and "withdrawn" not in risk for risk in risks):
        errors.append("residual still attributes backup/restore to OCOR-DEV-0058")


def fixed_red(
    repo: Repository,
    profile: str,
    entries: list[dict[str, Any]],
    record: dict[str, Any],
    errors: list[str],
) -> set[str]:
    history = FIXED[profile]
    tdd = record["tdd"]
    operations = profile.startswith("0059")
    if profile == "0055-r1":
        repair = tdd["RED_repair_cycle_1"]
        hashes = {
            "red": tdd["RED"]["raw_sha256"],
            "red-cycle-1-vf001": repair["VF-001"]["raw_sha256"],
            "red-cycle-1-vf002": repair["VF-002"]["raw_sha256"],
        }
    else:
        hashes = tdd["red_raw_sha256"]
    if operations and hashes.keys() != history.markers.keys():
        errors.append("tdd red set mismatch")
    for key, digest in hashes.items():
        marker, minimum = (
            history.markers[key]
            if operations
            else history.markers.get(key, ("FAILED", 1))
        )
        label = ("tdd-red-" if operations else "tdd-") + key
        hits = [row for row in entries if row["label"] == label]
        if (
            len(hits) != 1
            or hits[0]["sha256"] != digest
            or hits[0]["output"].count(marker) < minimum
            or (operations and hits[0]["exit_code"] == 0)
        ):
            name = ("RED" if key == "red" else label) if profile == "0055-r1" else key
            errors.append(f"tdd {name} raw mismatch")
    prefix = "tdd-red" if profile == "0055-r1" else "tdd-"
    excluded = {row["label"] for row in entries if row["label"].startswith(prefix)}
    if profile == "0056-repair1":
        wip = [row for row in entries if row["label"] == WIP_LABEL]
        if (
            len(wip) != 1
            or wip[0]["sha256"] != tdd["codex_wip_log_sha256"]
            or wip[0]["output"].encode()
            != repo.blob(
                "5edd6cdb526dab1be7d3f71d534b34622f870aee", f"{GATE}/OCOR-DEV-0056.log"
            )
        ):
            errors.append("codex WIP log mismatch")
        excluded.add(WIP_LABEL)
    if (
        record.get("repair_cycle") != history.cycle
        or record["environment"]["branch"] != history.branch
    ):
        errors.append("repair cycle or branch mismatch")
    return excluded


def prior_verdict(
    entries: list[dict[str, Any]], record: dict[str, Any], errors: list[str]
) -> None:
    output = next(
        e["output"] for e in entries if e["label"] == "previous-external-verdict"
    )
    verdict = _loads(output)
    prior = record["repair_of"]
    if (
        sha(output.encode()) != prior["verdict_sha256"]
        or verdict["verdict"] != "NO_GO"
        or verdict["request_id"] != prior["request_id"]
    ):
        errors.append("previous verdict provenance mismatch")


def backend_classes(
    repo: Repository, head: str, profile: str
) -> tuple[set[str], set[str]]:
    number = profile[:4]
    if number not in ("0058", "0059"):
        return set(), set()
    tree = ast.parse(
        repo.blob(head, f"ocor-runtime/tests/tasks/test_ocor_dev_{number}.py").decode()
    )
    tests = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]

    def args(node: ast.FunctionDef) -> set[str]:
        return {arg.arg for arg in node.args.args}

    if number == "0058":
        return {node.name for node in tests if "backends" in args(node)}, set()
    # 0059 keeps the last definition of each function, then separates mixed tests.
    functions = {node.name: args(node) for node in tests}
    backends = {name for name, params in functions.items() if "backends" in params}
    return backends, {name for name in backends if "live" in functions[name]}


def check_campaign(
    profile: str,
    outputs: dict[str, str],
    record: dict[str, Any],
    totals: dict[str, int],
    errors: list[str],
) -> int:
    if uses_campaign(profile):
        campaign = _loads(outputs["full-suite-campaign-result"])
        if (
            campaign.get("status") != "PASS"
            or campaign.get("candidate_head") != record["commit"]
            or campaign["counts"]["tests"] != totals["tests"]
        ):
            errors.append("full-suite campaign not PASS on the commit")
    elif _loads(outputs["full-suite-runner-result"]).get("status") != "PASS":
        errors.append("full-suite runner not PASS")
    probe = _loads(outputs["mutation-probe-result"])
    equivalent: set[str] = set()
    if profile in ("0056-repair1", "0057"):
        command = next(
            c for c in record["commands"] if c["label"] == "mutation-probe-result"
        )
        equivalent = set(command.get("equivalent_mutants", {}))
    elif profile.startswith(("0058", "0059")):
        equivalent = {
            name
            for name, item in probe.items()
            if item["equivalent"]
            and (
                item["equivalence_reason"]
                if profile.startswith("0058")
                else item.get("equivalence_reason")
            )
        }
    if (
        not probe
        or {name for name, item in probe.items() if not item["killed"]} - equivalent
    ):
        errors.append("mutation survivor")
    return len(probe)


def diagnostic_outputs(
    repo: Repository,
    entries: list[dict[str, Any]],
    record: dict[str, Any],
    errors: list[str],
    profile: str,
) -> dict[str, str]:
    for row in entries:
        if sha(row["output"].encode()) != row["sha256"]:
            errors.append(f"raw entry self-hash mismatch {row['label']}")
    if profile in FIXED:
        excluded = fixed_red(repo, profile, entries, record, errors)
    else:
        markers: dict[str, tuple[str, ...]] = {"tdd-red": SIGNATURES[profile]}
        if profile == "0053-repair2":
            markers["tdd-red-repair-1"] = ("3 failed, 3 passed",)
            markers["tdd-red-repair-2"] = ("25 failed, 65 passed",)
        for label, required in markers.items():
            rows = [r for r in entries if r["label"] == label]
            key = label.removeprefix("tdd-").upper().replace("-", "_")
            if (
                len(rows) != 1
                or rows[0]["sha256"] != record["tdd"][key]["raw_sha256"]
                or not all(text in rows[0]["output"] for text in required)
            ):
                suffix = label.removeprefix("tdd-red").replace("-", " ", 1)
                errors.append(f"tdd RED{suffix} raw mismatch")
        if profile == "0053-repair2":
            check_repair(record, errors)
        excluded = set(markers)
    observed = {o["label"]: o["raw_sha256"] for o in record["observations"]}
    for row in entries:
        label = row["label"]
        if label in observed and observed[label] != row["sha256"]:
            errors.append(f"observation raw mismatch {label}")
    # From 0056 an observation may share the digest of a differently named row.
    missing = (
        set(observed.values()) - {row["sha256"] for row in entries}
        if uses_campaign(profile)
        else observed.keys() - {row["label"] for row in entries}
    )
    if missing:
        errors.append("observation without raw entry")
    if profile.startswith("0058"):
        prior_verdict(entries, record, errors)
    runs = (
        r for r in entries if r["label"] not in excluded and r["label"] not in observed
    )
    outputs: dict[str, str] = {}
    for row, command in zip(runs, record["commands"], strict=True):
        label = row["label"]
        if (
            label != command["label"]
            or row["sha256"] != command["raw_sha256"]
            or row["exit_code"] != command["exit_code"]
        ):
            errors.append(f"command/raw mismatch {label}")
        outputs[label] = row["output"]
    if any(c["status"] != "PASS" for c in record["commands"]):
        errors.append("a command is not PASS")
    return outputs


def check_raw(
    repo: Repository,
    profile: str,
    raw: bytes,
    record: dict[str, Any],
    errors: list[str],
) -> dict[str, str]:
    if sha(raw) != record["raw_output_sha256"]:
        errors.append("raw_output_sha256 mismatch")
    entries = [_loads(line) for line in raw.decode().splitlines()]
    if profile != LEGACY:
        return diagnostic_outputs(repo, entries, record, errors, profile)
    red = [entry for entry in entries if entry["label"] == "tdd-red"]
    if (
        len(red) != 1
        or red[0]["sha256"] != record["tdd"]["RED"]["raw_sha256"]
        or sha(red[0]["output"].encode()) != red[0]["sha256"]
    ):
        errors.append("tdd RED raw mismatch")

    outputs: dict[str, str] = {}
    runs = (entry for entry in entries if entry["label"] != "tdd-red")
    for entry, command in zip(runs, record["commands"], strict=True):
        label = entry["label"]
        if (
            sha(entry["output"].encode()) != entry["sha256"]
            or entry["sha256"] != command["raw_sha256"]
        ):
            errors.append(f"raw entry hash mismatch {label}")
        if entry["exit_code"] != command["exit_code"] or label != command["label"]:
            errors.append(f"command/raw mismatch {label}")
        outputs[label] = entry["output"]
    return outputs


def _junit_counter(suite: ET.Element, key: str, errors: list[str]) -> int:
    """Read a JUnit counter strictly: canonical decimal, or absent as zero."""
    text = suite.get(key)
    if text is None:
        # The JUnit schema makes the counter attributes optional; absent is zero.
        return 0
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)", text):
        errors.append(f"non-canonical JUnit counter {key}: {text!r}")
        return 0
    return int(text)


def check_junit(
    repo: Repository,
    head: str,
    profile: str,
    outputs: dict[str, str],
    record: dict[str, Any],
    errors: list[str],
) -> tuple[int, dict[str, int]]:
    passed: dict[str, bool] = {}
    for case in ET.fromstring(outputs["task-junit"]).iter("testcase"):
        passed[case.attrib["name"]] = not any(
            child.tag in ("failure", "error", "skipped") for child in case
        )
    extended = profile != LEGACY
    if extended and (not passed or not all(passed.values())):
        errors.append("task junit not all PASS")
    backends, mixed = backend_classes(repo, head, profile)
    claimed: set[str] = set()
    for result in record["requirement_results"]:
        tests = set(result["tests"])
        if profile.startswith(("0058", "0059")) and (
            set(result["real_backend_tests"]) != tests & (backends - mixed)
            or (
                profile.startswith("0059")
                and set(result["mixed_unit_and_live_parametrized_tests"])
                != tests & mixed
            )
            or set(result["unit_fixture_tests"]) != tests - backends
        ):
            errors.append("AST backend classification mismatch " + result["case_id"])
        names = {name for name in passed if name.partition("[")[0] in tests}
        claimed.update(names)
        if (
            not all(passed[name] for name in names)
            or len(names) != result["result"]["passed"]
            or (extended and not result["real_backend_tests"])
        ):
            errors.append(f"case count mismatch {result['case_id']}")
    if extended:
        if claimed != passed.keys():
            errors.append("task tests not fully mapped")
        for label in (
            "task-run-1",
            "task-run-2",
            "task-run-3",
            "task-validation-command-project"
            if uses_campaign(profile)
            else "task-validation-command",
        ):
            counts = next(c for c in record["commands"] if c["label"] == label).get(
                "result"
            )
            if counts != dict(passed=len(passed), failed=0, skipped=0, not_executed=0):
                errors.append(f"{label} counts mismatch {counts}")

    full = ET.fromstring(outputs["full-suite-junit"])
    suites = [full] if full.tag == "testsuite" else list(full)
    totals = {
        key: sum(_junit_counter(suite, key, errors) for suite in suites)
        for key in ("tests", "failures", "errors", "skipped")
    }
    # The 0050 profile compares 'passed' to 'tests' without subtracting failures.
    command = next(c for c in record["commands"] if c["label"] == "full-suite-junit")
    clean = not any(totals[k] for k in ("failures", "errors", "skipped"))
    if (extended and not clean) or command["result"] != {
        "passed": totals["tests"],
        "failed": totals["failures"] + totals["errors"],
        "skipped": totals["skipped"],
        "not_executed": 0,
    }:
        errors.append(f"full-suite counts mismatch {totals}")
    return len(passed), totals


def check_preservation(
    repo: Repository,
    profile: str,
    task: str,
    head: str,
    commit: str,
    manifest: dict[str, Any],
    errors: list[str],
) -> None:
    def other(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [r for r in rows if r["task_id"] not in (task, task + "-RAW")]

    bases = [FIXED[profile].base if profile in FIXED else commit]
    if profile == "0051-repair1":
        bases = [repo.git("merge-base", "origin/main", head).decode().strip()]
    if profile == "0053-repair2":
        bases.append("origin/main")
    for base in bases:
        original = _loads(repo.blob(base, MANIFEST))
        for key in ("artifacts", "requirement_results"):
            expected = original[key]
            if profile in FIXED or profile in ("0051-repair1", "0053-repair2"):
                expected = other(expected)
            if other(manifest[key]) != expected:
                suffix = f" vs {base}" if profile == "0053-repair2" else ""
                errors.append(f"pre-existing manifest {key} not preserved{suffix}")


def bounded_references(
    task: str, manifest: dict[str, Any], record: dict[str, Any], root: Path
) -> bool:
    # The validator resolves the first entry for each task. Only the copied
    # pair may be opened from the temporary directory.
    for identifier, suffix in ((task, ".json"), (task + "-RAW", ".log")):
        selected = next(a for a in manifest["artifacts"] if a["task_id"] == identifier)
        if selected.get("path") != task + suffix:
            return False

    def inside(path: object) -> bool:
        if not isinstance(path, str) or not path or Path(path).is_absolute():
            return False
        return (root / path).resolve().is_relative_to(root)

    # The validator already checks the containment of test references.
    # Bound its other file reads before passing any evidence to it.
    if record.get("requalification_kind") == "regression":
        return inside(record.get("previous_record", {}).get("record_path"))
    for case in record["requirement_results"]:
        raw_log = case.get("raw_log")
        if isinstance(raw_log, dict) and raw_log.get("path") != task + ".log":
            return False
        if any(
            not inside(item.get("path")) for item in case.get("method_evidence", [])
        ):
            return False
    return True


def runtime_accepts(task: str, manifest: bytes, data: bytes, raw: bytes) -> bool:
    # Never load scripts from the repo argument.
    validator = Path(__file__).resolve().parents[1] / "validate_runtime_evidence.py"
    if not bounded_references(
        task, _loads(manifest), _loads(data), validator.parents[1]
    ):
        return False
    with tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        path = directory / "MANIFEST.json"
        path.write_bytes(manifest)
        (directory / (task + ".json")).write_bytes(data)
        (directory / (task + ".log")).write_bytes(raw)
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                str(validator),
                "--task",
                task,
                "--non-skipped",
                "--manifest",
                str(path),
                "--root",
                str(validator.parents[1]),
            ],
            cwd=directory,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
        return proc.returncode == 0


Record = dict[str, Any]
Entries = dict[str, Record]
Cases = list[tuple[str, str, str]]


@dataclass(frozen=True)
class Remediation:
    # Each tuple identifies the gate, successor, predecessor and JUnit module.
    pairs: dict[str, tuple[str, str, str, str]]
    branch: str
    minimum_mutants: int
    red_count: int
    red_head: str
    red_base: str
    red_pass: tuple[str, ...]
    unchanged: tuple[str, ...]


REMEDIATIONS = {
    "rem-0020": Remediation(
        {
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0020.json",
                "OCOR-DEV-0050.requalified.json",
                "test_ocor_dev_0050",
            ),
            "OCOR-DEV-0051": (
                "G5",
                "OCOR-DEV-0051.requalified.json",
                "OCOR-DEV-0051.json",
                "test_ocor_dev_0051",
            ),
            "OCOR-DEV-0052": (
                "G5",
                "OCOR-DEV-0052.requalified.json",
                "OCOR-DEV-0052.json",
                "test_ocor_dev_0052",
            ),
        },
        "",
        0,
        7,
        "",
        "2c110c19a2518b79f3411e781b5e613fc191c911",
        (),
        (),
    ),
    "rem-0021": Remediation(
        {
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0021.json",
                "OCOR-DEV-0050.requalified-rem0020.json",
                "test_ocor_dev_0050",
            ),
            "OCOR-DEV-0052": (
                "G5",
                "OCOR-DEV-0052.requalified-rem0021.json",
                "OCOR-DEV-0052.requalified.json",
                "test_ocor_dev_0052",
            ),
        },
        "",
        0,
        42,
        "",
        "06620513d7543f084112854858e38fc54b6bd0c4",
        (),
        ("retrieval.py",),
    ),
    "rem-0024": Remediation(
        {
            "OCOR-DEV-0044": (
                "G4",
                "OCOR-DEV-0044.requalified-rem0024.json",
                "OCOR-DEV-0044.json",
                "test_ocor_dev_0044",
            ),
            "OCOR-DEV-0047": (
                "G4",
                "OCOR-DEV-0047.requalified-rem0024.json",
                "OCOR-DEV-0047.json",
                "test_ocor_dev_0047",
            ),
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0024.json",
                "OCOR-DEV-0050.requalified-rem0026.json",
                "test_ocor_dev_0050",
            ),
        },
        "governed/ocor-dev-rem-0024-break-glass-conformance",
        15,
        99,
        "1a09bce5dcccf69e3c92b9fa125756fe2b9d308b",
        "19ef2a2d76c794c1e665ed4ced681ad8c94b2e9a",
        (),
        (),
    ),
    "rem-0025": Remediation(
        {
            "OCOR-DEV-0040": (
                "G4",
                "OCOR-DEV-0040.requalified-rem0025.json",
                "OCOR-DEV-0040.requalified-rem0022-ci.json",
                "test_ocor_dev_0040",
            ),
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0025.json",
                "OCOR-DEV-0050.requalified-rem0022-ci.json",
                "test_ocor_dev_0050",
            ),
        },
        "governed/ocor-dev-rem-0025-c5-isolation-scoped-dedup",
        5,
        11,
        "2116ec686604dfe3f00430e328150f74a1336e81",
        "c2f9e5046f77bc6b005d37938ba329cc757fee1f",
        ("test_same_idempotency_key_in_the_same_context_is_still_a_safe_no_op",),
        ("backbone.py",),
    ),
    "rem-0026": Remediation(
        {
            "OCOR-DEV-0040": (
                "G4",
                "OCOR-DEV-0040.requalified-rem0026.json",
                "OCOR-DEV-0040.requalified-rem0025.json",
                "test_ocor_dev_0040",
            ),
            "OCOR-DEV-0041": (
                "G4",
                "OCOR-DEV-0041.requalified-rem0026.json",
                "OCOR-DEV-0041.json",
                "test_ocor_dev_0041",
            ),
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0026.json",
                "OCOR-DEV-0050.requalified-rem0025.json",
                "test_ocor_dev_0050",
            ),
        },
        "governed/ocor-dev-rem-0026-c5-durable-atomic-dedup-quota",
        8,
        16,
        "034e53d156b9c8b2323a41a52db89ddd8f21c2a4",
        "c0bbf8a65c9beec274e322b220ab8858e51e3a52",
        (
            "test_a_write_that_never_reached_the_broker_is_published_once_on_retry",
            "test_concurrent_publishes_of_distinct_events_are_all_written",
            "test_r1_positive_first_publish_of_a_new_key_after_restart_is_written",
        ),
        ("backbone.py", "operations.py"),
    ),
    "rem-0027": Remediation(
        {
            "OCOR-DEV-0047": (
                "G4",
                "OCOR-DEV-0047.requalified-rem0027.json",
                "OCOR-DEV-0047.json",
                "test_ocor_dev_0047",
            ),
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0027.json",
                "OCOR-DEV-0050.requalified-rem0026.json",
                "test_ocor_dev_0050",
            ),
        },
        "governed/ocor-dev-rem-0027-c8-preemptive-kill-switch",
        14,
        18,
        "0249a28fc0939b6dd3f396fd9615672bab1f10f3",
        "299a6a6c2122c5c79ad2e87131b8fe327275931b",
        (
            "test_a_lease_issued_at_the_new_epoch_is_accepted_after_a_dual_control_reset",
            "test_without_a_stop_every_authorized_tool_runs_and_the_receipt_carries_the_current_epoch",
        ),
        ("c8/tool_runtime.py", "c8_agent.py", "c6_capabilities.py", "c6/safety.py"),
    ),
    "rem-0027-r1": Remediation(
        {
            "OCOR-DEV-0047": (
                "G4",
                "OCOR-DEV-0047.requalified-rem0027.json",
                "OCOR-DEV-0047.json",
                "test_ocor_dev_0047",
            ),
            "OCOR-DEV-0050": (
                "G5",
                "OCOR-DEV-0050.requalified-rem0027.json",
                "OCOR-DEV-0050.requalified-rem0026.json",
                "test_ocor_dev_0050",
            ),
        },
        "governed/ocor-dev-rem-0027-c8-preemptive-kill-switch",
        22,
        18,
        "0249a28fc0939b6dd3f396fd9615672bab1f10f3",
        "299a6a6c2122c5c79ad2e87131b8fe327275931b",
        (
            "test_a_lease_issued_at_the_new_epoch_is_accepted_after_a_dual_control_reset",
            "test_without_a_stop_every_authorized_tool_runs_and_the_receipt_carries_the_current_epoch",
        ),
        ("c8/tool_runtime.py", "c8_agent.py", "c6_capabilities.py", "c6/safety.py"),
    ),
}
RED_EXPECTED = {
    "test_r2_a_selective_kind_search_ignores_other_kinds_in_a_large_partition": "PASS",
    "test_r2b_other_kinds_matching_the_query_never_exhaust_the_declared_bound": "FAIL",
    "test_r3_a_corrected_item_occupies_one_slot_with_its_current_head": "FAIL",
    "test_r4_every_hybrid_factor_is_the_real_value_over_the_pool_union[20]": "FAIL",
    "test_r4_every_hybrid_factor_is_the_real_value_over_the_pool_union[10]": "FAIL",
    "test_r5_a_stop_raised_while_the_first_hit_is_read_returns_no_hit_and_is_audited": "FAIL",
    "test_r6_structured_returns_the_deterministic_top_k_of_a_large_eligible_set": "FAIL",
}
NEGATIVE = (
    "test_a_head_left_active_during_its_own_read_leaves_no_hit",
    "test_a_correction_committed_during_the_read_leaves_no_hit",
    "test_a_policy_revoked_during_the_read_leaves_no_hit",
    "test_a_hit_revoked_while_a_later_hit_is_read_leaves_no_hit",
)
RED_PROBE = (
    '"P1_forged_grant_unregistered_approvers": "AUTHORIZED"',
    '"P2_workload_principal_as_approver_at_grant": "AUTHORIZED"',
    '"P3_expired_grant_with_caller_backdated_at": "AUTHORIZED"',
    '"P3_grant_at_caller_future_dated": "AUTHORIZED"',
    '"X1_capability_outside_scope": "AUTHORIZED"',
)
RED1_HEAD = "f48452c647772a6dd0ab17fdbd88e8543113ed57"
RED1_TESTS = "d577c62bc66cd1da3afdf33628ae2b09421cb4aa"
RED1_FAIL = (
    "test_a_parent_bound_to_no_epoch_cannot_delegate_after_a_stop_and_reset",
    "test_a_parent_bound_to_no_epoch_cannot_delegate_even_without_a_stop",
    "test_a_slow_tool_without_any_stop_is_bounded_by_the_call_deadline",
    "test_a_stop_during_a_non_cooperative_tool_that_swallows_errors_still_prevents_its_late_effect",
    "test_a_stop_during_a_slow_non_cooperative_tool_refuses_the_next_tool_within_the_target",
    "test_another_gate_sharing_the_bound_authority_refuses_a_pre_stop_lease",
    "test_the_bound_authority_refuses_a_lease_bound_to_no_epoch",
    "test_the_bound_authority_refuses_a_pre_stop_lease_after_the_reset_and_revokes_it_in_its_ledger",
    "test_the_bound_authority_refuses_every_lease_while_the_stop_is_active",
)
CLAIMS = {
    "E1": 0,
    "E2": 0,
    "PoC_GO": "NO-GO",
    "Production_readiness": "NO_GO",
    "runtime_conformance": "NOT_ESTABLISHED",
}
BASE = "df444af855e884d7783612b302e008b90105fe13"
TEST = "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
REM = "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json"
REQ = "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019-r1-marker.json"
SEALED = "reports/evidence/G4/OCOR-DEV-0049.json"
OLD_REM = "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json"
OLD_REQ = "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json"
CYCLE0_HEAD = "9099f7b6a677cc9695dec61150340911271bde5a"
CYCLE1_CODE = "63a0a939d84402af4ed91acd77de2dac341ee976"
MAIN_MERGE = "c5a02c4"
EVIDENCE_PREFIXES = (
    "reports/assurance/OCOR-DEV-REM-0019-RCCAD/",
    "reports/evidence/",
    "reports/planning/",
    "reports/development/decision_requests/REM-0019-BACKUP-CIPHERTEXT-MARKER.md",
    "scripts/validate_ocor_development_plan.py",
)


def changes(repo: Repository, start: str, end: str) -> list[str]:
    return repo.git("diff", "--name-only", start, end, "--").decode().splitlines()


def history_cases(text: str, redacted: bool = True) -> Cases:
    if redacted:
        text = re.sub(r"<redacted:([A-Za-z0-9_.-]+)>", r"[redacted:\1]", text)
    result = []
    for case in ET.fromstring(text).iter("testcase"):
        outcome = "PASS"
        for child in case:
            if child.tag in ("failure", "error", "skipped"):
                outcome = "SKIPPED" if child.tag == "skipped" else "FAIL"
                break
        result.append((case.get("classname", ""), case.get("name", ""), outcome))
    return result


def shared_log(raw: bytes, errors: list[str]) -> list[Record]:
    entries = [_loads(line) for line in raw.decode().splitlines()]
    for e in entries:
        if sha(e["output"].encode()) != e["sha256"]:
            errors.append(f"raw entry self-hash mismatch {e['label']}")
    return entries


def verify_pair(
    repo: Repository,
    head: str,
    commit: str,
    path: str,
    record: Record,
    raw: bytes,
    errors: list[str],
    task: str = "",
    commands: list[Record] | None = None,
) -> None:
    key = task or path
    if task and (record["task_id"] != task or record["commit"] != commit):
        errors.append(f"{task}: task/commit mismatch")
    if (
        repo.blob(head, path[:-4] + "log") != raw
        or sha(raw) != record["raw_output_sha256"]
    ):
        errors.append(f"{key}: raw log mismatch")
    if not task and record["claims"] != CLAIMS:
        errors.append(f"{key}: claims changed")
    for p, expected in record["inputs"].items():
        for ref in (commit, head):
            actual = (
                repo.resolve(f"{ref}:inputs")
                if p == "inputs_tree"
                else sha(repo.blob(ref, p))
            )
            if actual != expected:
                errors.append(f"{key}: input mismatch {p} at {ref}")
    if commands is not None:
        for e, c in zip(commands, record["commands"], strict=True):
            if (e["sha256"], e["label"], e["exit_code"]) != (
                c["raw_sha256"],
                c["label"],
                c["exit_code"],
            ):
                errors.append(f"{task}: command/raw mismatch {e['label']}")
    if (
        any(c["status"] != "PASS" for c in record["commands"])
        or record["result"] != "PASS"
    ):
        errors.append(f"{key}: not all PASS")
    if task and record["claims"] != CLAIMS:
        errors.append(f"{key}: claims changed")


def mapped_cases(
    task: str,
    record: Record,
    module: str,
    cases: Cases,
    full: Cases,
    identity: bool,
    errors: list[str],
) -> None:
    def node(c: str, n: str) -> str:
        return "ocor-runtime/" + c.replace(".", "/") + ".py::" + n if identity else n

    mine = {node(c, n): o for c, n, o in cases if c.endswith(module)}
    claimed: set[str] = set()
    for result in record["requirement_results"]:
        case_id = result["case_id"]
        counts = result["result"]
        if identity and case_id.endswith("-REGRESSION"):
            nodes = {node(c, n) for c, n, _ in full}
            if (
                counts["passed"] != len(nodes)
                or counts["failed"]
                or counts["skipped"]
                or sorted(result["test_case_sha256"])
                != sorted(sha(n.encode()) for n in nodes)
                or result["status"] != "PASS"
            ):
                errors.append(f"{task}: regression case mismatch {case_id}")
            continue
        tests = set(result["tests"])
        selected = [
            n
            for n in mine
            if (n.split("::", 1)[1] if identity else n).split("[", 1)[0] in tests
        ]
        claimed.update(selected)
        if (
            len(selected) != counts["passed"]
            or any(mine[n] != "PASS" for n in selected)
            or result["status"] != "PASS"
            or (
                identity
                and sorted(result["test_case_sha256"])
                != sorted(sha(n.encode()) for n in selected)
            )
        ):
            kind = "count/identity" if identity else "count"
            errors.append(f"{task}: case {kind} mismatch {case_id}")
    if claimed != set(mine):
        missing = sorted(set(mine) - claimed)
        errors.append(
            f"{task}: tests not fully mapped: {len(missing) if identity else missing}"
        )


def preserved(manifest: Record, key: str, tasks: set[str], prefix: bool) -> list[str]:
    def other(row: Record) -> bool:
        if prefix and key == "requirement_results":
            return not any(str(row["case_id"]).startswith(t + "-") for t in tasks)
        return bool(row["task_id"].removesuffix("-RAW") not in tasks)

    return sorted(json.dumps(r, sort_keys=True) for r in manifest[key] if other(r))


def verify_successors(
    repo: Repository,
    head: str,
    history: Remediation,
    records: Entries,
    raw: bytes,
    cases: Cases,
    full: Cases,
    errors: list[str],
) -> None:
    # From REM-0024, requirement rows belong to a task by case-id prefix.
    prefix = bool(history.branch)
    keys = ("artifacts", "requirement_results")
    for task, (gate, new, old, module) in history.pairs.items():
        folder = "reports/evidence/" + gate + "/"
        path = folder + old
        record = records[task]
        mapped_cases(task, record, module, cases, full, prefix, errors)
        sealed = repo.blob(head, path)
        if any(
            repo.blob(head, p) != repo.blob("origin/main", p)
            for p in (path, path[:-4] + "log")
        ):
            errors.append(f"{task}: sealed record or raw changed")
        prior = _loads(sealed)
        if record["supersedes"] != str(
            prior.get("record_id") or prior.get("commit")
        ) or record["requalification"]["superseded_evidence_sha256"] != sha(sealed):
            errors.append(f"{task}: supersession mismatch")
        ids = {r["case_id"] for r in record["requirement_results"]}
        if prefix and ids != {r["case_id"] for r in prior["requirement_results"]}:
            errors.append(f"{task}: requirement cases differ from the sealed record")
        mp = folder + "MANIFEST.json"
        current = _loads(repo.blob(head, mp))
        base = _loads(repo.blob("origin/main", mp))
        artifacts = {a["task_id"]: a for a in current["artifacts"]}
        if (
            artifacts[task]["path"] != new
            or artifacts[task]["sha256"] != sha(repo.blob(head, folder + new))
            or artifacts[task + "-RAW"]["sha256"] != sha(raw)
        ):
            errors.append(f"{task}: manifest artifact mismatch")
        if ids != {
            r["case_id"]
            for r in current["requirement_results"]
            if (r["case_id"].startswith(task + "-") if prefix else r["task_id"] == task)
        }:
            errors.append(f"{task}: manifest requirement results mismatch")
        if prefix:
            group = {t for t, item in history.pairs.items() if item[0] == gate}
            if any(
                preserved(current, k, group, True) != preserved(base, k, group, True)
                for k in keys
            ):
                errors.append(f"{gate}: other tasks' manifest entries not preserved")
    if not prefix:
        # REM-0020/21 preserve the single G5 manifest once for all successors.
        for k in keys:
            if preserved(current, k, set(history.pairs), False) != preserved(
                base, k, set(history.pairs), False
            ):
                errors.append(f"other tasks' manifest {k} not preserved")


def verify_red(
    profile: str, h: Remediation, entries: Entries, tdd: Record, errors: list[str]
) -> None:
    red = entries.get("tdd-red")
    junit = entries.get("tdd-red-junit")
    if (
        red is None
        or junit is None
        or red["sha256"] != tdd["raw_sha256"]
        or junit["sha256"] != tdd["junit_raw_sha256"]
    ):
        errors.append("tdd RED raw mismatch")
    else:
        observed = {
            n: o for _, n, o in history_cases(junit["output"], profile != "rem-0020")
        }
        text = red["output"]
        markers = [h.red_base]
        if profile == "rem-0020":
            expected = RED_EXPECTED
        elif profile == "rem-0021":
            expected = {
                n: "FAIL" if n.startswith(NEGATIVE) else "PASS" for n in observed
            }
        else:
            expected = {n: "PASS" if n in h.red_pass else "FAIL" for n in observed}
            markers = [f"HEAD {h.red_head}", f"parent {h.red_base}"]
        markers.extend(f"{p} unchanged from origin/main: True" for p in h.unchanged)
        if profile == "rem-0024":
            markers.extend(
                [
                    "safety.py unchanged from parent: True",
                    "rem-0024-red/ocor-runtime/src/ocor_runtime/c6/safety.py",
                ]
            )
        if (
            len(observed) != h.red_count
            or observed != expected
            or tdd["outcomes"] != expected
            or (profile == "rem-0021" and list(observed.values()).count("FAIL") != 28)
        ):
            errors.append(f"tdd RED outcomes mismatch: {observed}")
        if any(m not in text for m in markers):
            errors.append("tdd RED not on the unremediated base")
        if profile == "rem-0024" and not all(m in text for m in RED_PROBE):
            errors.append("tdd RED probe observations missing")
    if profile.startswith("rem-0027"):
        supp = entries.get("tdd-red-supplementary")
        if (
            supp is None
            or supp["sha256"] != tdd["supplementary_raw_sha256"]
            or not all(
                m in supp["output"]
                for m in (
                    f"RED worktree HEAD {h.red_head}",
                    "2 failed, 18 deselected",
                    "1 passed, 20 deselected",
                )
            )
        ):
            errors.append("tdd RED supplementary mismatch")


def repair_red(
    repo: Repository, rem: Record, entries: Entries, errors: list[str]
) -> None:
    red = entries.get("tdd-red-repair1")
    xml = entries.get("tdd-red-repair1-junit")
    tdd = rem["tdd"]["RED_REPAIR_1"]
    if (
        red is None
        or xml is None
        or red["sha256"] != tdd["raw_sha256"]
        or xml["sha256"] != tdd["junit_raw_sha256"]
    ):
        errors.append("tdd RED repair-1 raw mismatch")
        return
    observed = {n: o for _, n, o in history_cases(xml["output"])}
    expected = {n: "FAIL" if n in RED1_FAIL else "PASS" for n in observed}
    if (
        len(observed) != 32
        or observed != expected
        or tdd["outcomes"] != expected
        or not set(RED1_FAIL) <= observed.keys()
    ):
        errors.append(f"tdd RED repair-1 outcomes mismatch: {observed}")
    path = "ocor-runtime/tests/tasks/test_ocor_dev_rem_0027.py"
    blob = repo.resolve(f"{RED1_TESTS}:{path}")
    if not all(
        m in red["output"]
        for m in (
            f"HEAD {RED1_HEAD}",
            f"== d577c62 blob {blob}",
            f"test file blob {blob} ",
        )
    ):
        errors.append(
            "tdd RED repair-1 not on the NO_GO candidate sources with the repair tests"
        )
    if repo.blob(RED1_TESTS, path) != repo.blob(rem["commit"], path):
        errors.append(
            "repair-1 RED test file differs from the test file at the code commit"
        )


def _as_integer(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def verify_mutants(
    h: Remediation, probe: Record, rem: Record, repair: bool, errors: list[str]
) -> int:
    if not isinstance(probe, dict):
        errors.append("mutation probe answers are malformed")
        return 0
    if not h.minimum_mutants:
        if not probe or not all(
            isinstance(v, dict) and v.get("killed") is True for v in probe.values()
        ):
            errors.append("mutation probe has survivors")
        return len(probe)
    total = _as_integer(probe.get("total"))
    killed = _as_integer(probe.get("killed"))
    if (
        total is None
        or killed is None
        or not isinstance(probe.get("restored_blob_equals_head"), bool)
        or not isinstance(probe.get("worktree_clean_after"), bool)
        or not isinstance(probe.get("head"), str)
    ):
        errors.append("mutation probe answers are malformed")
        return 0
    if repair:
        results = probe.get("results")
        if not isinstance(results, list) or not all(
            isinstance(item, dict)
            and isinstance(item.get("mutant"), str)
            and isinstance(item.get("killed"), bool)
            for item in results
        ):
            errors.append("mutation probe answers are malformed")
            return 0
    invalid = (
        total < h.minimum_mutants
        or not probe["restored_blob_equals_head"]
        or not probe["worktree_clean_after"]
        or probe["head"] != rem["commit"]
    )
    if repair:
        declared = next(
            c for c in rem["commands"] if c["label"] == "mutation-probe-result"
        )["result"].get("equivalent_declared", [])
        survivors = sorted(r["mutant"] for r in probe["results"] if not r["killed"])
        if survivors != sorted(declared) or invalid:
            errors.append(
                f"mutation probe: survivors {survivors} differ from declared equivalents {declared} / not restored / wrong head"
            )
    elif invalid or killed != total:
        errors.append("mutation probe not all killed / not restored")
    return total


def check_remediation(repo: Repository, head: str, profile: str) -> Record:
    h = REMEDIATIONS[profile]
    rid = "OCOR-DEV-" + profile[:8].upper()
    folder = f"reports/assurance/{rid}-RCCAD"
    paths = {rid: f"{folder}/{rid}.json"}
    paths.update(
        {
            task: f"reports/evidence/{gate}/{name}"
            for task, (gate, name, _, _) in h.pairs.items()
        }
    )
    rem = _loads(repo.blob(head, paths[rid]))
    commit = repo.resolve(rem["commit"] + "^{commit}")
    errors: list[str] = []
    if not repo.is_ancestor(commit, head):
        errors.append("commit is not an ancestor of head")
    outputs = {
        f"{folder}/README.md",
        *paths.values(),
        *(p[:-4] + "log" for p in paths.values()),
        *(f"reports/evidence/{v[0]}/MANIFEST.json" for v in h.pairs.values()),
    }
    extra = set(changes(repo, commit, head)) - outputs
    if extra:
        errors.append(f"non-evidence changes after commit: {sorted(extra)}")
    raw = repo.blob(head, paths[rid][:-4] + "log")
    entries = shared_log(raw, errors)
    by_label = {e["label"]: e for e in entries}
    commands = [e for e in entries if not e["label"].startswith("tdd-red")]
    repair = profile == "rem-0027-r1"
    if repair and (
        rem.get("repair_cycle") != 1
        or rem.get("repair", {}).get("verdict", {}).get("request_id")
        != "OCOR-DEV-REM-0027-f48452c64777-0"
    ):
        errors.append("repair cycle/verdict reference mismatch")
    records: Entries = {}
    for task, path in paths.items():
        data = repo.blob(head, path)
        record = records[task] = _loads(data)
        verify_pair(repo, head, commit, path, record, raw, errors, task, commands)
        if h.branch:
            if record["environment"]["branch"] != h.branch:
                errors.append(f"{task}: environment branch mismatch")
            for pattern in (
                r"AKIA[0-9A-Z]{16}",
                r"gh[pousr]_[A-Za-z0-9]{36,}",
                r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            ):
                if re.search(pattern, data.decode()):
                    errors.append(f"{task}: supply-chain secret pattern in record JSON")
    cases = history_cases(by_label["task-junit"]["output"], profile != "rem-0020")
    full = history_cases(by_label["full-suite-junit"]["output"], profile != "rem-0020")
    if h.branch:
        union = _loads(by_label["full-collection-union"]["output"])
        if (
            union["status"] != "PASS"
            or union["collected"] != len(full)
            or union["junit_cases"] != len(full)
        ):
            errors.append("full collection/JUnit union not exact")
    if not cases or any(o != "PASS" for _, _, o in cases):
        errors.append("task junit not all PASS")
    mapped_cases(
        rid,
        rem,
        "test_" + rid.lower().replace("-", "_"),
        cases,
        full,
        bool(h.branch),
        errors,
    )
    verify_successors(repo, head, h, records, raw, cases, full, errors)
    verify_red(profile, h, by_label, rem["tdd"]["RED"], errors)
    if repair:
        repair_red(repo, rem, by_label, errors)
    count = verify_mutants(
        h, _loads(by_label["mutation-probe-result"]["output"]), rem, repair, errors
    )
    if not full or any(o != "PASS" for _, _, o in full):
        errors.append("full suite not all PASS")
    return dict(
        status="FAIL" if errors else "PASS",
        errors=errors,
        commit=commit,
        head=head,
        task_cases=len(cases),
        full_suite_cases=len(full),
        mutants=count,
    )


ORDER_PROFILES = ("rem-0019", "rem-0019-r1m")


def marker_changes(
    repo: Repository,
    head: str,
    rem: Record,
    req: Record,
    outputs: set[str],
    errors: list[str],
) -> str:
    def show(path: str, ref: str = head) -> bytes:
        return repo.blob(ref, path)

    commit = repo.resolve(rem["commit"] + "^{commit}")

    for lo, hi in ((BASE, CYCLE1_CODE), (MAIN_MERGE, commit)):
        if [
            p for p in changes(repo, lo, hi) if not p.startswith(EVIDENCE_PREFIXES)
        ] != [TEST]:
            errors.append(
                f"{lo[:7]}..{hi[:7]} changes more than the 0049 test module (besides evidence/governance outputs)"
            )
    campaign = rem["change_set"]["campaign_head"]
    if not repo.is_ancestor(repo.resolve(campaign + "^{commit}"), head) or show(
        TEST, campaign
    ) != show(TEST, commit):
        errors.append("campaign head not an ancestor of head or different test module")
    # The staged task keeps the campaign as an ancestor while separating governance.
    # Explicitly prove every execution tree is identical, including tests and pins.
    for root in (
        "deploy",
        "ocor-runtime/src",
        "ocor-runtime/tests",
        "ocor-runtime/tools",
        "ocor-runtime/sdk",
        "inputs",
        "infra",
    ):
        if repo.resolve(f"{campaign}:{root}") != repo.resolve(f"{head}:{root}"):
            errors.append(f"execution tree changed after campaign: {root}")
    for p in (
        "ocor-runtime/pyproject.toml",
        "ocor-runtime/uv.lock",
        "pyproject.toml",
        "scripts/validate_ocor_development_plan.py",
    ):
        if show(p, campaign) != show(p, head):
            errors.append(f"executed input changed after campaign: {p}")
    stage = rem["change_set"]["integration"]
    main_ref = stage["main_base_sha"]
    for p in (
        "reports/development/EXECUTION_STATE.json",
        "reports/development/MODEL_HANDOFF.json",
        "reports/development/ITERATION_LOG.md",
    ):
        if show(p, head) != show(p, main_ref):
            errors.append(f"staging modified authoritative main state: {p}")
    task_ref = stage["task_head_sha"]
    governed_changes = set(changes(repo, repo.resolve(task_ref + "^{commit}"), head))
    governed_allowed = outputs | {
        OLD_REM,
        OLD_REM.replace(".json", ".log"),
        OLD_REQ,
        OLD_REQ.replace(".json", ".log"),
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/assertion-map.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/marker-repair-WIP.json",
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/marker-repair.log",
        "reports/development/decision_requests/REM-0019-BACKUP-CIPHERTEXT-MARKER.md",
        "scripts/validate_ocor_development_plan.py",
        "reports/planning/OCOR_PLAN_RUN_STATE.json",
        "reports/planning/OCOR_PLANNING_VALIDATION_REPORT.md",
        "reports/evidence/G5/MANIFEST.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-marker.json",
        "reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-marker.log",
    }
    if governed_changes - governed_allowed:
        errors.append(
            f"unowned governed changes: {sorted(governed_changes - governed_allowed)}"
        )
    for old in (OLD_REM, OLD_REQ):
        if (
            show(old) != show(old, CYCLE0_HEAD)
            or sha(show(old)) not in (rem if old == OLD_REM else req)["supersedes"]
        ):
            errors.append(
                f"{old}: cycle-0 candidate changed or not named by supersedes"
            )

    return str(task_ref)


def named_cases(text: str) -> list[tuple[str, str]]:
    return [(n, o) for _, n, o in history_cases(text)]


def marker_runtime(
    rem: Record, by_label: Entries, campaign: str, errors: list[str]
) -> None:
    # Recompute full regression from archived collection and JUnit, including class names.
    full = next((c for c in rem["commands"] if c["label"] == "full-runtime"), None)
    if full is None:
        errors.append("mandatory full regression absent")
    else:
        nodes = _loads(by_label["full-artifact-full-collected.json"]["output"])
        xml = ET.fromstring(by_label["full-runtime-junit"]["output"])
        expected: Counter[tuple[str, str]] = Counter()
        for node in nodes:
            path, *parts = node.removeprefix("ocor-runtime/").split("::")
            expected[
                (".".join([path[:-3].replace("/", "."), *parts[:-1]]), parts[-1])
            ] += 1
        actual = Counter(
            (c.get("classname"), c.get("name")) for c in xml.iter("testcase")
        )
        worker = _loads(by_label["full-artifact-full-worker-result.json"]["output"])
        meta = _loads(by_label["full-artifact-full.json"]["output"])
        if actual != expected or any(v != 1 for v in expected.values()):
            errors.append("full collection/JUnit union mismatch")
        if any(
            c.tag in ("failure", "error", "skipped")
            for case in xml.iter("testcase")
            for c in case
        ):
            errors.append("full regression has non-PASS outcomes")
        if (
            worker["status"] != "PASS"
            or worker["teardown_exit_code"] != 0
            or meta["watchdog_error"] is not None
            or meta["exit_code"] != 0
        ):
            errors.append("full regression watchdog/teardown/result")
        if (
            meta["head_sha"] != campaign
            or full["head_sha"] != campaign
            or meta["duration_seconds"] > 4500
        ):
            errors.append("full regression head/duration mismatch")
        if full["result"] != {
            "passed": len(nodes),
            "failed": 0,
            "skipped": 0,
            "not_executed": 0,
        }:
            errors.append("full regression counts mismatch")

    audit = _loads(by_label["full-artifact-full-resource-audit.json"]["output"])
    if (
        audit["status"] != "PASS"
        or any(audit["owned_residue"].values())
        or any(audit["bootstrap_residue"].values())
    ):
        errors.append("full runtime teardown left owned resources")
    reports = _loads(by_label["full-artifact-qualification-reports.json"]["output"])
    if reports["status"] != "PASS" or any(
        row["exit_code"] for row in reports["results"]
    ):
        errors.append("CI-linked reports regression failed")


def raw_digests(node: object) -> Iterator[tuple[str, str]]:
    if isinstance(node, dict):
        for k, v in node.items():
            if (
                k.endswith("sha256")
                and isinstance(v, str)
                and k not in ("raw_output_sha256", "module_sha256", "node_ids_sha256")
            ):
                yield k, v
            yield from raw_digests(v)
    elif isinstance(node, list):
        for v in node:
            yield from raw_digests(v)


def order_runs(
    rem: Record,
    req: Record,
    by_label: Entries,
    digests: set[str],
    campaign: str | None,
    errors: list[str],
) -> None:
    commit = rem["commit"]

    for key, value in raw_digests(
        {
            "commands": rem["commands"],
            "independence": rem["independence"],
            "tdd": rem["tdd"],
        }
    ):
        if value not in digests:
            errors.append(f"recorded {key} {value[:12]} not in the raw log")

    collected = sorted(
        line.split("::", 1)[1]
        for line in by_label["artifact-collected.txt"]["output"].splitlines()
        if line
    )
    per_function: Counter[str] = Counter()
    modules = [c for c in rem["commands"] if c["label"].startswith("order-")]
    if len(modules) != 5:
        errors.append("five module runs expected")
    for run in modules:
        if campaign is not None and run.get("head_sha") != campaign:
            errors.append(f"{run['label']}: not run on the campaign head")
        got = named_cases(by_label[f"{run['label']}-junit"]["output"])
        order = [
            line.split("::", 1)[1]
            for line in by_label[f"{run['label']}-order"]["output"].splitlines()
            if line
        ]
        if (
            [n for n, _ in got] != order
            or sorted(order) != collected
            or len(got) != 390
            or {o for _, o in got} != {"PASS"}
        ):
            errors.append(f"{run['label']}: order, case set or outcomes differ")
        if run["result"] != {
            "passed": 390,
            "failed": 0,
            "skipped": 0,
            "not_executed": 0,
        } or any(run["residue"].values()):
            errors.append(f"{run['label']}: counts or residue")
        for n, _ in got:
            per_function[n.split("[", 1)[0]] += 1
    iso = rem["independence"]["isolated_runs"]
    if len(iso) != 119 or len({i["node"] for i in iso}) != 119:
        errors.append("119 distinct isolated runs expected")
    for i in iso:
        got = named_cases(by_label[f"{i['label']}-junit"]["output"])
        if got != [(i["node"].split("::")[-1], "PASS")] or any(i["residue"].values()):
            errors.append(f"{i['label']}: isolated outcome")
    if campaign is not None:
        vf = rem["tdd"]["VF-001"]
        red_cases, green_cases = (
            named_cases(by_label[f"tdd-vf001-{phase}-junit"]["output"])
            for phase in ("probe-red", "probe-green")
        )
        if (
            [o for _, o in red_cases] != ["FAIL"]
            or [o for _, o in green_cases] != ["PASS"]
            or vf["GREEN_code"] != CYCLE1_CODE
        ):
            errors.append("VF-001 RED/GREEN probe")
        mk = rem["tdd"]["BACKUP-CIPHERTEXT-MARKER"]
        mk_cases = {
            ph: named_cases(by_label[f"tdd-marker-{mk[ph]['label']}-junit"]["output"])
            for ph in ("RED", "GREEN", "GREEN_REPEAT")
        }
        if (
            [o for _, o in mk_cases["RED"]] != ["FAIL"]
            or [o for _, o in mk_cases["GREEN"]] != ["PASS"]
            or [o for _, o in mk_cases["GREEN_REPEAT"]] != ["PASS"]
            or mk["GREEN"]["head_sha"] != commit
        ):
            errors.append("marker RED/GREEN")
        if rem["repair_cycle"] != 1 or req["repair_cycle"] != 1:
            errors.append("repair_cycle 1 expected")
    for group in rem["tdd"]["RED"]["groups"]:
        observed_red = dict(
            named_cases(by_label[f"tdd-red-{group['group']}-junit"]["output"])
        )
        if not group["failing_cases"] or any(
            observed_red.get(n) != "FAIL" for n in group["failing_cases"]
        ):
            errors.append(f"RED {group['group']} did not fail")
    for result in req["requirement_results"]:
        name = result["command"].rsplit("(", 1)[1].rstrip(")")
        if (
            result["result"]["passed"] != per_function[name]
            or result["status"] != "PASS"
        ):
            errors.append(f"requirement count mismatch {result['case_id']}")
    if sum(r["result"]["passed"] for r in req["requirement_results"]) != 1950:
        errors.append("requirement results do not cover the 5 x 390 cases")

    if campaign is not None:
        marker_runtime(rem, by_label, campaign, errors)


def check_orders(repo: Repository, head: str, marker: bool) -> Record:
    rem_path, req_path = (REM, REQ) if marker else (OLD_REM, OLD_REQ)
    rem = _loads(repo.blob(head, rem_path))
    req_data = repo.blob(head, req_path)
    req = _loads(req_data)
    errors: list[str] = []
    commit = repo.resolve(rem["commit"] + "^{commit}")
    if req["commit"] != commit:
        errors.append("records name different commits")
    if not repo.is_ancestor(commit, head):
        errors.append("commit is not an ancestor of head")
    path = "reports/evidence/G4/MANIFEST.json"
    outputs = {
        rem_path,
        req_path,
        rem_path[:-4] + "log",
        req_path[:-4] + "log",
        str(Path(rem_path).with_name("README.md")),
        path,
    }
    task_ref = BASE
    campaign = None
    if marker:
        task_ref = marker_changes(repo, head, rem, req, outputs, errors)
        campaign = rem["change_set"]["campaign_head"]
    else:
        if changes(repo, BASE, commit) != [TEST]:
            errors.append("the code commit changes more than the 0049 test module")
        extra = set(changes(repo, commit, head)) - outputs
        if extra:
            errors.append(f"non-evidence changes after commit: {sorted(extra)}")
    raw = repo.blob(head, rem_path[:-4] + "log")
    for p, r in ((rem_path, rem), (req_path, req)):
        verify_pair(repo, head, commit, p, r, raw, errors)
    entries = shared_log(raw, errors)
    order_runs(
        rem,
        req,
        {e["label"]: e for e in entries},
        {e["sha256"] for e in entries},
        campaign,
        errors,
    )
    sealed = repo.blob(BASE, SEALED)
    if repo.blob(head, SEALED) != sealed or sha(sealed) not in req["supersedes"]:
        errors.append("sealed 0049 record changed or not named by supersedes")
    manifest = _loads(repo.blob(head, path))
    before = _loads(repo.blob(task_ref, path))
    mine = {e["task_id"]: e for e in manifest["artifacts"]}
    for suffix, data, name, label in (
        ("", req_data, req_path, "entry"),
        ("-RAW", raw, req_path[:-4] + "log", "raw entry"),
    ):
        task = "OCOR-DEV-0049" + suffix
        if mine[task] != dict(path=Path(name).name, sha256=sha(data), task_id=task):
            errors.append(f"manifest {label} of 0049")

    others = [
        e for e in manifest["artifacts"] if not e["task_id"].startswith("OCOR-DEV-0049")
    ]
    if others != [
        e for e in before["artifacts"] if not e["task_id"].startswith("OCOR-DEV-0049")
    ]:
        errors.append("other manifest artifacts changed")
    if {
        k: v
        for k, v in manifest.items()
        if k not in ("artifacts", "requirement_results")
    } != {
        k: v for k, v in before.items() if k not in ("artifacts", "requirement_results")
    }:
        errors.append("manifest metadata changed")
    return dict(
        head=head, commit=commit, errors=errors, status="FAIL" if errors else "PASS"
    )


def check(repo: Repository, revision: str, profile: str) -> dict[str, Any]:
    head = repo.resolve(revision + "^{commit}")
    if profile in ORDER_PROFILES or profile in REMEDIATIONS:
        report = (
            check_orders(repo, head, profile == "rem-0019-r1m")
            if profile in ORDER_PROFILES
            else check_remediation(repo, head, profile)
        )
        report["head"] = revision
        return report
    task = "OCOR-DEV-" + profile[:4]
    data = repo.blob(head, f"{GATE}/{task}.json")
    record = _loads(data)
    raw = repo.blob(head, f"{GATE}/{task}.log")
    manifest_bytes = repo.blob(head, MANIFEST)
    manifest = _loads(manifest_bytes)
    errors: list[str] = []
    check_inputs(repo, head, record, errors, task)
    outputs = check_raw(repo, profile, raw, record, errors)
    artifacts = {a["task_id"]: a for a in manifest["artifacts"]}
    if artifacts[task]["sha256"] != sha(data) or artifacts[f"{task}-RAW"][
        "sha256"
    ] != sha(raw):
        errors.append("manifest artifact hash mismatch")
    if profile != LEGACY:
        check_preservation(
            repo, profile, task, head, record["commit"], manifest, errors
        )
    count, totals = check_junit(repo, head, profile, outputs, record, errors)
    extra: dict[str, int] = {}
    if profile != LEGACY:
        extra["mutants"] = check_campaign(profile, outputs, record, totals, errors)
        if not runtime_accepts(task, manifest_bytes, data, raw):
            errors.append("validate_runtime_evidence failed")
    return dict(
        head=revision,
        status="FAIL" if errors else "PASS",
        errors=errors,
        full_suite=totals,
        task_cases=count,
        **extra,
    )


def main() -> int:
    # A revision supplied as "--help" must not turn a check into exit 0.
    parser = argparse.ArgumentParser(
        description=__doc__, add_help=False, allow_abbrev=False
    )
    parser.add_argument("repo", type=Path)
    parser.add_argument("head")
    parser.add_argument(
        "--profile",
        required=True,
        choices=[LEGACY, *SIGNATURES, *FIXED, *REMEDIATIONS, *ORDER_PROFILES],
    )
    if sys.argv[1:] in (["--help"], ["-h"]):
        parser.print_help()
        return 0
    args = parser.parse_args()
    try:
        report = check(Repository(args.repo), args.head, args.profile)
    except (
        OSError,
        subprocess.SubprocessError,
        ET.ParseError,
        SyntaxError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        StopIteration,
        RecursionError,
    ) as exc:
        # Never echo Git diagnostics or malformed raw output.
        report = dict(status="FAIL", errors=[f"invalid evidence: {type(exc).__name__}"])
    print(json.dumps(report, indent=1 if args.profile in REMEDIATIONS else 2))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
