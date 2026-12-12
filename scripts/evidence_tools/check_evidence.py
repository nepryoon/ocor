"""Reproduce the historical 0050 repair 1 diagnostic from committed objects.

This is not a qualification gate. In particular the original task JUnit map
uses the last outcome for each name, and the full suite compares counters.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TASK = "OCOR-DEV-0050"
GATE = "reports/evidence/G5"
RECORD = f"{GATE}/{TASK}.json"
RAW = f"{GATE}/{TASK}.log"
MANIFEST = f"{GATE}/MANIFEST.json"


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
    repo: Repository, head: str, record: dict[str, Any], errors: list[str]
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
    extra = set(paths.split("\0")) - {"", RECORD, RAW, MANIFEST}
    if extra:
        errors.append(f"non-evidence changes after commit: {sorted(extra)}")
    for path, digest in record["inputs"].items():
        for ref in (commit, head):
            if path == "inputs_tree":
                if repo.resolve(f"{ref}:inputs") != digest:
                    errors.append(f"inputs tree mismatch at {ref}")
            elif sha(repo.blob(ref, path)) != digest:
                errors.append(f"input hash mismatch {path} at {ref}")


def check_raw(raw: bytes, record: dict[str, Any], errors: list[str]) -> dict[str, str]:
    if sha(raw) != record["raw_output_sha256"]:
        errors.append("raw_output_sha256 mismatch")
    entries = [json.loads(line) for line in raw.decode().splitlines()]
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
    outputs: dict[str, str], record: dict[str, Any], errors: list[str]
) -> tuple[int, dict[str, int]]:
    passed: dict[str, bool] = {}
    for case in ET.fromstring(outputs["task-junit"]).iter("testcase"):
        passed[case.attrib["name"]] = not any(
            child.tag in ("failure", "error", "skipped") for child in case
        )
    for result in record["requirement_results"]:
        tests = set(result["tests"])
        matched = [ok for name, ok in passed.items() if name.partition("[")[0] in tests]
        if not all(matched) or len(matched) != result["result"]["passed"]:
            errors.append(f"case count mismatch {result['case_id']}")

    full = ET.fromstring(outputs["full-suite-junit"])
    suites = [full] if full.tag == "testsuite" else list(full)
    totals = {
        key: sum(int(suite.get(key, "0")) for suite in suites)
        for key in ("tests", "failures", "errors", "skipped")
    }
    # The 0050 profile compares 'passed' to 'tests' without subtracting failures.
    command = next(c for c in record["commands"] if c["label"] == "full-suite-junit")
    if command["result"] != {
        "passed": totals["tests"],
        "failed": totals["failures"] + totals["errors"],
        "skipped": totals["skipped"],
        "not_executed": 0,
    }:
        errors.append(f"full-suite counts mismatch {totals}")
    return len(passed), totals


def check(repo: Repository, revision: str) -> dict[str, Any]:
    head = repo.resolve(revision + "^{commit}")
    data = repo.blob(head, RECORD)
    record = json.loads(data)
    raw = repo.blob(head, RAW)
    manifest = json.loads(repo.blob(head, MANIFEST))
    errors: list[str] = []
    check_inputs(repo, head, record, errors)
    outputs = check_raw(raw, record, errors)
    artifacts = {a["task_id"]: a["sha256"] for a in manifest["artifacts"]}
    if artifacts[TASK] != sha(data) or artifacts[f"{TASK}-RAW"] != sha(raw):
        errors.append("manifest artifact hash mismatch")
    count, totals = check_junit(outputs, record, errors)
    return dict(
        head=revision,
        status="FAIL" if errors else "PASS",
        errors=errors,
        full_suite=totals,
        task_cases=count,
    )


def main() -> int:
    # A revision supplied as "--help" must not turn a check into exit 0.
    parser = argparse.ArgumentParser(
        description=__doc__, add_help=False, allow_abbrev=False
    )
    parser.add_argument("repo", type=Path)
    parser.add_argument("head")
    parser.add_argument("--profile", required=True, choices=["0050-repair1"])
    if sys.argv[1:] in (["--help"], ["-h"]):
        parser.print_help()
        return 0
    args = parser.parse_args()
    try:
        report = check(Repository(args.repo), args.head)
    except (
        OSError,
        subprocess.SubprocessError,
        ET.ParseError,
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
