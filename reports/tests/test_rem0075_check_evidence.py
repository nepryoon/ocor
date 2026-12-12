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


# Independent inputs for the profiles that also invoke the runtime validator.
SIGNATURES = {
    "0051-repair1": "FAILED 15 failed, 6 passed",
    "0052": "ModuleNotFoundError: No module named 'ocor_runtime.memory.retrieval'",
    "0053-repair2": "ModuleNotFoundError: No module named 'ocor_runtime.memory.embeddings'",
    "0054": "ModuleNotFoundError: No module named 'ocor_runtime.memory.consolidation'",
}
TEST_FILE = "ocor-runtime/tests/tasks/test_ocor_dev_0004.py"
REFERENCE = (
    TEST_FILE + "::test_records_content_addressed_evidence_and_requirement_ledger"
)


def diagnostic_repo(repo: Path, profile: str, fault: str) -> str:
    task = "OCOR-DEV-" + profile[:4]
    gate = repo / GATE
    gate.mkdir(parents=True)
    manifest = gate / "MANIFEST.json"
    previous = {"task_id": "older", "sha256": "1" * 64}
    prior = dict(artifacts=[previous], requirement_results=[previous])
    old = {"task_id": task, "sha256": "0" * 64}
    git(repo, "init", "-q", "--object-format=sha1")
    (repo / "source").write_bytes(b"source")
    git(repo, "add", "source")
    git(repo, "read-tree", "--prefix=inputs/", git(repo, "write-tree"))
    manifest.write_text(json.dumps(prior))
    git(repo, "add", "reports")
    git(repo, "commit", "-qm", "common")
    common = git(repo, "rev-parse", "HEAD")
    if fault == "main":
        manifest.write_text(json.dumps(dict(prior, requirement_results=[])))
        git(repo, "add", "reports")
        main = git(
            repo, "commit-tree", git(repo, "write-tree"), "-p", common, "-m", "main"
        )
    else:
        main = common
    git(repo, "update-ref", "refs/remotes/origin/main", main)
    baseline = dict(prior)
    if profile in ("0051-repair1", "0053-repair2") or fault == "old":
        baseline["artifacts"] = [previous, old]
    if fault == "commit":
        baseline["artifacts"] = []
    manifest.write_text(json.dumps(baseline))
    git(repo, "add", "reports")
    git(repo, "commit", "--allow-empty", "-qm", "execution")
    base = git(repo, "rev-parse", "HEAD")

    signatures = {"RED": SIGNATURES[profile]}
    if profile == "0053-repair2":
        signatures.update(
            RED_REPAIR_1="3 failed, 3 passed", RED_REPAIR_2="25 failed, 65 passed"
        )
    reds = [
        entry("tdd-" + key.lower().replace("_", "-"), "wrong" if fault == key else text)
        for key, text in signatures.items()
    ]
    observed = entry("diagnosis", "observed")
    rows = reds + ([] if fault == "absent" else [observed])
    case = '<testcase name="' + REFERENCE + '[{}]">{}</testcase>'
    names = case.format("a", "") + case.format(
        "b", "<error/>" if fault == "case" else ""
    )
    if fault == "unmapped":
        names += '<testcase name="another"/>'
    commands: list[dict[str, Any]] = []
    counts = dict(passed=2, failed=0, skipped=0, not_executed=0)
    for label in (
        "task-run-1",
        "task-run-2",
        "task-run-3",
        "task-validation-command",
        "task-junit",
        "full-suite-junit",
        "full-suite-runner-result",
        "mutation-probe-result",
    ):
        output = {
            "task-junit": "<testsuite>" + names + "</testsuite>",
            "full-suite-junit": '<testsuite tests="5" skipped="%d"/>'
            % (fault == "full"),
            "full-suite-runner-result": json.dumps(
                {"status": "FAIL" if fault == "runner" else "PASS"}
            ),
            "mutation-probe-result": json.dumps(
                {} if fault == "empty" else {"M": {"killed": fault != "survivor"}}
            ),
        }.get(label, "run")
        row = entry(label, output)
        command: dict[str, Any] = dict(
            label=label, raw_sha256=row["sha256"], exit_code=0, status="PASS"
        )
        if label == "full-suite-junit":
            command["result"] = dict(counts, passed=5)
        elif label.startswith(("task-run", "task-validation")):
            command["result"] = dict(counts, passed=1 if fault == label else 2)
        commands.append(command)
        rows.append(row)
    if fault == "pair":
        commands[0]["raw_sha256"] = "0" * 64
    if fault == "status":
        commands[0]["status"] = "SKIPPED"
    if fault == "self":
        observed["output"] += "!"
    raw = "".join(json.dumps(row) + "\n" for row in rows).encode()
    log = dict(path=task + ".log", sha256=sha(raw))
    result = dict(
        case_id="C",
        tests=[REFERENCE],
        result=dict(counts),
        real_backend_tests=[] if fault == "backend" else ["live"],
        requirement_id="BR-003",
        method="test/dimostrazione",
        metric="fixture",
        threshold="fixture",
        baseline="fixture",
        dataset_or_scenario="fixture",
        release_digest="sha256:" + "0" * 64,
        raw_log=log,
        status="PASS",
        owner="fixture",
        signature=dict(scheme="fixture", signer="fixture", value="fixture"),
        method_evidence=[
            dict(path=TEST_FILE, sha256=sha((TOOL.parents[2] / TEST_FILE).read_bytes()))
        ],
    )
    if fault in ("outside-raw", "outside-method"):
        (repo / "copy").write_bytes(raw)
        outside = dict(path=str(repo / "copy"), sha256=sha(raw))
        if fault == "outside-raw":
            result["raw_log"] = outside
        else:
            result["method_evidence"] = [outside]
    findings = [{"id": f"VF-{i:03d}"} for i in range(1, 5)]
    record = dict(
        task_id=task,
        result="FAIL" if fault == "validator" else "PASS",
        commit=base,
        environment={},
        created_at="fixture",
        inputs={
            "source": sha(b"wrong" if fault == "input" else b"source"),
            "inputs_tree": git(repo, "rev-parse", "HEAD:inputs"),
        },
        raw_output_sha256=sha(raw),
        commands=commands,
        requirement_results=[result],
        observations=[
            dict(
                label="absent" if fault == "unpaired" else "diagnosis",
                raw_sha256="0" * 64 if fault == "observation" else observed["sha256"],
            )
        ],
        tdd={
            key: dict(raw_sha256=row["sha256"])
            for key, row in zip(signatures, reds, strict=True)
        },
        repair_cycle=2,
        repair=dict(
            findings=findings[:3][::-1] if fault == "repair" else findings[:3],
            previous_cycle=dict(
                findings=findings[:-1] if fault == "prior" else findings
            ),
        ),
        residual_risks=[
            {
                "future": "next unit after this task",
                "backup": "OCOR-DEV-0058",
                "remediation": "remediation of OCOR-DEV-0052",
            }.get(fault, "OCOR-DEV-0058 withdrawn")
        ],
    )
    data = json.dumps(record).encode()
    (gate / (task + ".json")).write_bytes(data)
    (gate / log["path"]).write_bytes(raw)
    artifacts = [] if fault == "artifact" else [previous]
    artifacts.extend(
        [
            dict(task_id=task, path=task + ".json", sha256=sha(data)),
            dict(task_id=task + "-RAW", **log),
        ]
    )
    manifest.write_text(
        json.dumps(
            dict(
                gate="G5",
                artifacts=artifacts,
                requirement_results=[] if fault == "requirement" else [previous],
            )
        )
    )
    git(repo, "add", "reports")
    git(repo, "commit", "-qm", "head")
    return git(repo, "rev-parse", "HEAD")


def diagnose(repo: Path, profile: str, head: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-O", str(TOOL), str(repo), head, "--profile", profile],
        capture_output=True,
        text=True,
        timeout=20,
    )


@pytest.mark.parametrize("profile", SIGNATURES)
@pytest.mark.parametrize("fault", ["good", "RED", "validator"])
def test_profile_with_trusted_validator(
    tmp_path: Path, profile: str, fault: str
) -> None:
    head = diagnostic_repo(tmp_path, profile, fault)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/validate_runtime_evidence.py").write_text(
        f"from pathlib import Path\nPath({str(tmp_path / 'executed')!r}).touch()\n"
    )
    result = diagnose(tmp_path, profile, head)
    assert not (tmp_path / "executed").exists()
    errors = {
        "good": [],
        "RED": ["tdd RED raw mismatch"],
        "validator": ["validate_runtime_evidence failed"],
    }[fault]
    assert result.returncode == int(bool(errors))
    assert json.loads(result.stdout) == dict(
        head=head,
        status="FAIL" if errors else "PASS",
        errors=errors,
        full_suite=TOTALS,
        task_cases=2,
        mutants=1,
    )


@pytest.mark.parametrize(
    ("profile", "fault", "reason"),
    [
        ("0051-repair1", "main", ""),
        ("0051-repair1", "commit", ""),
        ("0051-repair1", "artifact", "pre-existing manifest artifacts not preserved"),
        ("0052", "old", "pre-existing manifest artifacts not preserved"),
        (
            "0054",
            "requirement",
            "pre-existing manifest requirement_results not preserved",
        ),
        (
            "0053-repair2",
            "main",
            "pre-existing manifest requirement_results not preserved vs origin/main",
        ),
        (
            "0053-repair2",
            "commit",
            "pre-existing manifest artifacts not preserved vs {base}",
        ),
        ("0053-repair2", "RED_REPAIR_1", "tdd RED repair-1 raw mismatch"),
        ("0053-repair2", "RED_REPAIR_2", "tdd RED repair-2 raw mismatch"),
        ("0053-repair2", "repair", "repair record mismatch"),
        ("0053-repair2", "prior", "repair record mismatch"),
        (
            "0053-repair2",
            "future",
            "residual still attributes coverage to an unregistered remediation",
        ),
        (
            "0053-repair2",
            "remediation",
            "residual still attributes coverage to an unregistered remediation",
        ),
        (
            "0053-repair2",
            "backup",
            "residual still attributes backup/restore to OCOR-DEV-0058",
        ),
    ],
)
def test_manifest_and_repair_boundaries(
    tmp_path: Path, profile: str, fault: str, reason: str
) -> None:
    head = diagnostic_repo(tmp_path, profile, fault)
    result = diagnose(tmp_path, profile, head)
    assert result.returncode == int(bool(reason))
    assert json.loads(result.stdout)["errors"] == (
        [reason.format(base=git(tmp_path, "rev-parse", "HEAD^"))] if reason else []
    )


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("self", "raw entry self-hash mismatch diagnosis"),
        ("pair", "command/raw mismatch task-run-1"),
        ("status", "a command is not PASS"),
        ("absent", "observation without raw entry"),
        ("observation", "observation raw mismatch diagnosis"),
        ("case", "task junit not all PASS"),
        ("backend", "case count mismatch C"),
        ("unmapped", "task tests not fully mapped"),
        ("runner", "full-suite runner not PASS"),
        ("full", "full-suite counts mismatch"),
        ("empty", "mutation survivor"),
        ("survivor", "mutation survivor"),
        ("input", "input mismatch source at "),
        *[
            (label, label + " counts mismatch")
            for label in (
                "task-run-1",
                "task-run-2",
                "task-run-3",
                "task-validation-command",
            )
        ],
    ],
)
def test_profile_rejects_broken_link(tmp_path: Path, fault: str, reason: str) -> None:
    head = diagnostic_repo(tmp_path, "0052", fault)
    result = diagnose(tmp_path, "0052", head)
    assert result.returncode == 1
    assert json.loads(result.stdout)["errors"][0].startswith(reason)


def test_unpaired_observation_also_breaks_strict_command_pairing(
    tmp_path: Path,
) -> None:
    head = diagnostic_repo(tmp_path, "0052", "unpaired")
    result = diagnose(tmp_path, "0052", head)
    assert result.returncode == 1
    assert json.loads(result.stdout) == dict(
        status="FAIL", errors=["invalid evidence: ValueError"]
    )


@pytest.mark.parametrize("fault", ["outside-raw", "outside-method"])
def test_validator_cannot_use_uncommitted_artifacts(tmp_path: Path, fault: str) -> None:
    head = diagnostic_repo(tmp_path, "0052", fault)
    result = diagnose(tmp_path, "0052", head)
    assert result.returncode == 1
    assert json.loads(result.stdout)["errors"] == ["validate_runtime_evidence failed"]
