"""Black-box checks against two commits of a disposable Git repository."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

TOOL = Path(__file__).resolve().parents[2] / "scripts/evidence_tools/check_evidence.py"
TASK = "OCOR-DEV-0050"
GATE = Path("reports/evidence/G5")
TOTALS = {"tests": 5, "failures": 0, "errors": 0, "skipped": 0}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@localhost",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=repo,
        text=True,
        timeout=10,
    ).strip()


def entry(label: str, output: str) -> dict[str, Any]:
    return dict(label=label, output=output, sha256=sha(output.encode()), exit_code=0)


def candidate(repo: Path, variant: str) -> tuple[str, str]:
    git(repo, "init", "-q", "--object-format=sha1")
    (repo / "source").write_bytes(b"version 1\n")
    git(repo, "add", "source")
    # Populate the index only. No checkout of the fixture's normative tree.
    git(repo, "read-tree", "--prefix=inputs/", git(repo, "write-tree"))
    git(repo, "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD")
    if variant == "unrelated":
        base = git(repo, "commit-tree", "HEAD^{tree}", "-m", "other root")
    if variant == "changed":
        (repo / "source").write_bytes(b"version 2\n")
        git(repo, "add", "source")
    if variant == "tree-changed":
        git(
            repo,
            "update-index",
            "--add",
            "--cacheinfo",
            "100644",
            git(repo, "rev-parse", "HEAD:source"),
            "inputs/extra",
        )
    gate = repo / GATE
    gate.mkdir(parents=True)
    tag = f"<{variant}/>" if variant in ("skipped", "failure", "error") else ""
    second = (
        "" if variant == "omitted" else f'<testcase name="read[b]">{tag}</testcase>'
    )
    if variant == "replaced":
        second = '<testcase name="read[a]"/>'
    if variant == "repeated":
        second += second
    if variant == "added":
        second += '<testcase name="read[c]"/>'
    red = entry("tdd-red", "diagnostic")
    task = entry(
        "task-junit", '<testsuite><testcase name="read[a]"/>' + second + "</testsuite>"
    )
    suite = '<testsuites><testsuite tests="2"/><testsuite tests="3"/></testsuites>'
    if variant == "single":
        suite = '<testsuite tests="5"/>'
    if variant == "full-errors":
        suite = '<testsuite tests="5" failures="1" errors="2" skipped="1"/>'
    full = entry("full-suite-junit", suite)
    rows = [red, task, full]
    commands = [
        dict(label=e["label"], raw_sha256=e["sha256"], exit_code=0) for e in rows[1:]
    ]
    commands[1]["result"] = dict(passed=5, failed=0, skipped=0, not_executed=0)
    if variant == "duplicate-red":
        rows.insert(0, red)
    if variant == "missing-red":
        rows.pop(0)
    if variant == "red-hash":
        red["output"] += "!"
    if variant == "entry-hash":
        full["output"] += " "
    if variant == "command-hash":
        commands[0]["raw_sha256"] = "0" * 64
    if variant == "exit":
        task["exit_code"] = 1
    if variant == "label":
        commands[0]["label"] = "different"
    if variant == "short":
        commands.pop()
    if variant == "long":
        rows.append(task)
    if variant == "xml":
        task["output"] = "private invalid xml"
    raw = "".join(json.dumps(e) + "\n" for e in rows).encode()
    record: dict[str, Any] = dict(
        commit=base,
        inputs={
            "source": sha(b"version 1\n"),
            "inputs_tree": git(repo, "rev-parse", "HEAD:inputs"),
        },
        raw_output_sha256=sha(raw),
        commands=commands,
        tdd={"RED": {"raw_sha256": red["sha256"]}},
        requirement_results=[dict(case_id="R", tests=["read"], result=dict(passed=2))],
    )
    if variant == "reference":
        record["commit"] = "--help"
    if variant == "raw-hash":
        record["raw_output_sha256"] = "0" * 64
    if variant == "red-reference":
        record["tdd"]["RED"]["raw_sha256"] = "0" * 64
    if variant == "input":
        record["inputs"]["source"] = "0" * 64
    if variant == "tree":
        record["inputs"]["inputs_tree"] = "0" * 40
    data = json.dumps(record).encode()
    (gate / f"{TASK}.json").write_bytes(data)
    (gate / f"{TASK}.log").write_bytes(raw)
    artifacts = [
        dict(task_id=TASK, sha256=sha(data)),
        dict(task_id=TASK + "-RAW", sha256=sha(raw)),
    ]
    if variant in ("manifest-record", "manifest-log"):
        artifacts[int(variant == "manifest-log")]["sha256"] = "0" * 64
    (gate / "MANIFEST.json").write_text(json.dumps(dict(artifacts=artifacts)))
    git(repo, "add", "reports")
    git(repo, "commit", "-qm", "candidate")
    (gate / f"{TASK}.log").write_text("dirty working tree")
    return base, git(repo, "rev-parse", "HEAD")


def check(repo: Path, head: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-O", str(TOOL), str(repo), head, "--profile", "0050-repair1"],
        capture_output=True,
        text=True,
        timeout=15,
    )


@pytest.mark.parametrize("variant", ["good", "single"])
def test_counts_from_committed_bytes(tmp_path: Path, variant: str) -> None:
    _, head = candidate(tmp_path, variant)
    result = check(tmp_path, head)
    assert result.returncode == 0
    assert json.loads(result.stdout) == dict(
        head=head, status="PASS", errors=[], full_suite=TOTALS, task_cases=2
    )


@pytest.mark.parametrize(
    ("variant", "reason"),
    [
        ("unrelated", "commit is not an ancestor of head"),
        ("tree", "inputs tree mismatch at {base}"),
        ("tree-changed", "inputs tree mismatch at {head}"),
        ("input", "input hash mismatch source at {base}"),
        ("changed", "input hash mismatch source at {head}"),
        ("raw-hash", "raw_output_sha256 mismatch"),
        ("missing-red", "tdd RED raw mismatch"),
        ("duplicate-red", "tdd RED raw mismatch"),
        ("red-hash", "tdd RED raw mismatch"),
        ("red-reference", "tdd RED raw mismatch"),
        ("entry-hash", "raw entry hash mismatch full-suite-junit"),
        ("command-hash", "raw entry hash mismatch task-junit"),
        ("exit", "command/raw mismatch task-junit"),
        ("label", "command/raw mismatch task-junit"),
        ("manifest-record", "manifest artifact hash mismatch"),
        ("manifest-log", "manifest artifact hash mismatch"),
        ("omitted", "case count mismatch R"),
        ("added", "case count mismatch R"),
        ("replaced", "case count mismatch R"),
        ("failure", "case count mismatch R"),
        ("error", "case count mismatch R"),
        ("skipped", "case count mismatch R"),
        (
            "full-errors",
            "full-suite counts mismatch {'tests': 5, 'failures': 1, 'errors': 2, 'skipped': 1}",
        ),
    ],
)
def test_one_broken_link(tmp_path: Path, variant: str, reason: str) -> None:
    base, head = candidate(tmp_path, variant)
    result = check(tmp_path, head)
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report["status"] == "FAIL"
    expected = [reason.replace("{base}", base).replace("{head}", head)]
    if variant in {"tree", "input"}:
        expected.append(expected[0].replace(base, head))
    if variant in {"changed", "tree-changed"}:
        path = "source" if variant == "changed" else "inputs/extra"
        expected.insert(0, f"non-evidence changes after commit: ['{path}']")
    assert report["errors"] == expected


@pytest.mark.parametrize(
    "variant", ["reference", "short", "long", "xml", "missing", "bad-head"]
)
def test_malformed_input(tmp_path: Path, variant: str) -> None:
    base, head = candidate(tmp_path, variant)
    ref = {"missing": base, "bad-head": "--help"}.get(variant, head)
    result = check(tmp_path, ref)
    assert result.returncode != 0
    assert "private" not in result.stderr + result.stdout
    assert "Traceback" not in result.stderr
    assert '"PASS"' not in result.stdout
    if variant == "bad-head":
        assert result.returncode == 2
        assert "usage:" in result.stderr
    else:
        assert json.loads(result.stdout)["status"] == "FAIL"


def test_historical_name_map_is_not_a_uniqueness_check(tmp_path: Path) -> None:
    _, head = candidate(tmp_path, "repeated")
    result = check(tmp_path, head)
    # A third element with the same name leaves two unique outcomes in this profile.
    assert result.returncode == 0
    assert json.loads(result.stdout)["task_cases"] == 2


def test_standalone_help_and_explicit_profile(tmp_path: Path) -> None:
    for args, code in [
        (["--help"], 0),
        ([".", "HEAD"], 2),
        ([".", "HEAD", "--profile", "other"], 2),
    ]:
        result = subprocess.run(
            [sys.executable, str(TOOL), *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == code
        assert "usage:" in result.stdout + result.stderr
