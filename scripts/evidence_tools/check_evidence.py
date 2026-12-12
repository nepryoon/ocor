"""Reproduce historical G5 diagnostics (0050–0059) from committed objects.

This is not a qualification gate. In particular the original task JUnit map
uses the last outcome for each name, and the full suite compares counters.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
    verdict = json.loads(output)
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
        campaign = json.loads(outputs["full-suite-campaign-result"])
        if (
            campaign.get("status") != "PASS"
            or campaign.get("candidate_head") != record["commit"]
            or campaign["counts"]["tests"] != totals["tests"]
        ):
            errors.append("full-suite campaign not PASS on the commit")
    elif json.loads(outputs["full-suite-runner-result"]).get("status") != "PASS":
        errors.append("full-suite runner not PASS")
    probe = json.loads(outputs["mutation-probe-result"])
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
    entries = [json.loads(line) for line in raw.decode().splitlines()]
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
        key: sum(int(suite.get(key, "0")) for suite in suites)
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
        original = json.loads(repo.blob(base, MANIFEST))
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
        task, json.loads(manifest), json.loads(data), validator.parents[1]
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


def check(repo: Repository, revision: str, profile: str) -> dict[str, Any]:
    task = "OCOR-DEV-" + profile[:4]
    head = repo.resolve(revision + "^{commit}")
    data = repo.blob(head, f"{GATE}/{task}.json")
    record = json.loads(data)
    raw = repo.blob(head, f"{GATE}/{task}.log")
    manifest_bytes = repo.blob(head, MANIFEST)
    manifest = json.loads(manifest_bytes)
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
        "--profile", required=True, choices=[LEGACY, *SIGNATURES, *FIXED]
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
        AttributeError,
        StopIteration,
        RecursionError,
    ) as exc:
        # Never echo Git diagnostics or malformed raw output.
        report = dict(status="FAIL", errors=[f"invalid evidence: {type(exc).__name__}"])
    print(json.dumps(report, indent=2))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
