"""Black-box checks against two commits of a disposable Git repository."""

import hashlib
import json
import runpy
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
    if variant.startswith("noncanonical-"):
        form = {
            "plus": "+1",
            "underscore": "1_0",
            "space": " 1",
            "leading-zero": "01",
        }[variant.removeprefix("noncanonical-")]
        suite = f'<testsuite tests="5" failures="{form}"/>'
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
        ("noncanonical-plus", "non-canonical JUnit counter failures: '+1'"),
        ("noncanonical-underscore", "non-canonical JUnit counter failures: '1_0'"),
        ("noncanonical-space", "non-canonical JUnit counter failures: ' 1'"),
        ("noncanonical-leading-zero", "non-canonical JUnit counter failures: '01'"),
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


# Pin the oracles independently of the tool. A shallow checkout need not
# contain these six historical objects to exercise the selection rules.
LATE = {
    "0055-r1": (
        "1584b5e5626fb738dd0c4fde01957cda7a5fb80c",
        1,
        "retention-expiry-revocation-forgetting-legal-hold",
    ),
    "0056-repair1": (
        "1bf0e9244e2e831c396813bf7bdea0999bba0623",
        1,
        "deletion-saga-restore-reconciliation",
    ),
    "0057": (
        "e6d80fe37f6d4ffdd8c71bc51e4a5ede2515b432",
        0,
        "context-assembly-receipts",
    ),
    "0058-repair1": (
        "e53d602e1e6e00c8b5d6270c7f4c059f36193bde",
        1,
        "memory-promotion-c6-c3",
    ),
    "0058-repair2": (
        "e53d602e1e6e00c8b5d6270c7f4c059f36193bde",
        2,
        "memory-promotion-c6-c3",
    ),
    "0059": ("5ea0713db2844e67de488e916466d6058adaeaf9", 0, "memory-operations"),
    "0059-repair1": (
        "5ea0713db2844e67de488e916466d6058adaeaf9",
        1,
        "memory-operations",
    ),
}
WIP_REF = "5edd6cdb526dab1be7d3f71d534b34622f870aee"
SAMPLES = {
    "0055": {
        "red": "ModuleNotFoundError: No module named 'ocor_runtime.memory.lifecycle'",
        "red-cycle-1-vf001": "DID NOT RAISE MemoryAdmissionError\n" * 3,
        "red-cycle-1-vf002": "DID NOT RAISE MemoryRetrievalError\n" * 13,
    },
    "0056": {
        "repair1-uppercase-reason": "CLASSIFIED_CONTENT",
        "repair1-success-audit": "DID NOT RAISE",
        "repair1-unit": "unexpected keyword argument 'audit'",
        "repair1-live": "restore denial returned without a durable audit event",
        "claude-red-authority": "has no attribute 'AuthenticatedDeletionCheckpointAuthority'\n"
        * 21,
        "claude-red-restored-search": "has no attribute 'RestoredMemorySearch'\n" * 4,
        "codex-red-checkpoint": "No module named 'ocor_runtime.memory.deletion'",
        "extra": "FAILED",
    },
    "0057": {
        "red-module-absent": "No module named 'ocor_runtime.memory.context'",
        "extra": "FAILED",
    },
    "0058": {
        "red-module-absent": "No module named 'ocor_runtime.memory.promotion'",
        "red-c6-consumer-absent": "cannot import name 'C6MemoryPromotionConsumer'",
        "red-self-vouched-delegation": "DID NOT RAISE",
        "repair1-evidence-classification": "wrongly_classified_as_real_backend",
    },
    "0059": {
        "module-absent": "No module named 'ocor_runtime.memory.operations'",
        "inventory-race": "DID NOT RAISE",
        "quota-writer": "cannot import name 'MemoryQuotaWriter'\n" * 4,
        "backup-restore": "cannot import name 'MemoryBackupService'",
    },
}


def late_repo(repo: Path, profile: str, fault: str, baseline: bytes, wip: bytes) -> str:
    number = profile[:4]
    _, cycle, suffix = LATE[profile]
    task = "OCOR-DEV-" + number
    gate = repo / GATE
    diagnostic_repo(repo, "0054", "good")
    record = json.loads((gate / "OCOR-DEV-0054.json").read_bytes())
    rows = [
        json.loads(line)
        for line in (gate / "OCOR-DEV-0054.log").read_bytes().splitlines()
    ][1:]
    case = record["requirement_results"][0]
    if number in ("0058", "0059"):
        source = repo / f"ocor-runtime/tests/tasks/test_ocor_dev_{number}.py"
        source.parent.mkdir(parents=True)
        source.write_text(
            "raise RuntimeError('never import')\ndef test_real(backends): pass\ndef test_mixed(live,backends): pass\ndef test_local(): pass\n"
        )
        git(repo, "add", "ocor-runtime")
        git(repo, "commit", "-qm", "test definitions")
        mixed = number == "0059"
        case.update(
            tests=["test_real", "test_mixed", "test_local"],
            real_backend_tests=["test_real"] if mixed else ["test_real", "test_mixed"],
            unit_fixture_tests=["test_local"],
            mixed_unit_and_live_parametrized_tests=["test_mixed"] if mixed else [],
        )
        if fault == "classification":
            case["unit_fixture_tests"] = []
        if fault == "mixed":
            case["mixed_unit_and_live_parametrized_tests"] = []
        for row in rows:
            if row["label"] == "task-junit":
                row["output"] = row["output"].replace(REFERENCE, "test_real")
    commit = git(repo, "rev-parse", "HEAD")
    record.update(
        task_id=task,
        commit=commit,
        repair_cycle=cycle + int(fault == "cycle"),
        environment=dict(
            branch=f"task/{task}-{suffix}" + ("!" if fault == "branch" else "")
        ),
    )
    samples = dict(SAMPLES[number])
    if profile == "0059-repair1":
        samples["repair1-stop-inventory"] = "DID NOT RAISE\n" * 12
    if fault == "missing":
        del samples["inventory-race"]
    reds = []
    hashes = {}
    for key, text in samples.items():
        if fault == key:
            text = "\n".join(text.splitlines()[1:])
        red = entry(("tdd-red-" if number == "0059" else "tdd-") + key, text)
        red["exit_code"] = 0 if fault == "exit" else 1
        reds.append(red)
        hashes[key] = red["sha256"]
    if number == "0055":
        record["tdd"] = dict(
            RED=dict(raw_sha256=hashes["red"]),
            RED_repair_cycle_1={
                f"VF-00{i}": dict(raw_sha256=hashes[f"red-cycle-1-vf00{i}"])
                for i in [1, 2]
            },
        )
    else:
        record["tdd"] = dict(red_raw_sha256=hashes)
    if number == "0056":
        saved = entry(
            "codex-wip-log-5edd6cd", wip.decode() + ("!" if fault == "wip" else "")
        )
        record["tdd"]["codex_wip_log_sha256"] = saved["sha256"]
        reds.append(saved)
    if number == "0058":
        previous = entry(
            "previous-external-verdict",
            json.dumps(
                dict(
                    request_id="prior", verdict="GO" if fault == "verdict" else "NO_GO"
                )
            ),
        )
        record["repair_of"] = dict(
            request_id="other" if fault == "request" else "prior",
            verdict_sha256="0" * 64 if fault == "digest" else previous["sha256"],
        )
        record["observations"].append(
            dict(label=previous["label"], raw_sha256=previous["sha256"])
        )
        reds.append(previous)
    if fault == "alias":
        record["observations"].append(dict(label="alias", raw_sha256=rows[0]["sha256"]))
    for cmd, row in zip(record["commands"], rows[1:], strict=True):
        if number != "0055":
            if row["label"] == "task-validation-command":
                row["label"] += "-project"
            if row["label"] == "full-suite-runner-result":
                row["label"] = "full-suite-campaign-result"
                row["output"] = json.dumps(
                    dict(
                        status="FAIL" if fault == "campaign" else "PASS",
                        candidate_head="other" if fault == "head" else commit,
                        counts=dict(tests=6 if fault == "total" else 5),
                    )
                )
        if row["label"] == "mutation-probe-result":
            cmd["equivalent_mutants"] = {"M": "allowed"} if fault == "command" else {}
            row["output"] = json.dumps(
                {
                    "M": dict(
                        killed=fault
                        not in ("command", "equivalent", "reason", "survivor"),
                        equivalent=fault in ("equivalent", "reason"),
                        equivalence_reason="" if fault == "reason" else "same",
                    )
                }
            )
        row["sha256"] = sha(row["output"].encode())
        cmd.update(label=row["label"], raw_sha256=row["sha256"])
    raw = "".join(json.dumps(row) + "\n" for row in reds + rows).encode()
    record["raw_output_sha256"] = sha(raw)
    case["raw_log"] = dict(path=task + ".log", sha256=sha(raw))
    data = json.dumps(record).encode()
    (gate / (task + ".log")).write_bytes(raw)
    (gate / (task + ".json")).write_bytes(data)
    original = json.loads(baseline)
    manifest: dict[str, Any] = {"gate": "G5"}
    for key in ("artifacts", "requirement_results"):
        manifest[key] = [
            item
            for item in original[key]
            if item["task_id"] not in (task, task + "-RAW")
        ]
        if key == fault:
            manifest[key].append(dict(task_id="foreign"))
    manifest["artifacts"].extend(
        [
            dict(task_id=task, path=task + ".json", sha256=sha(data)),
            dict(task_id=task + "-RAW", **case["raw_log"]),
        ]
    )
    (gate / "MANIFEST.json").write_text(json.dumps(manifest))
    git(repo, "add", "reports")
    git(repo, "commit", "-qm", "diagnostic")
    return git(repo, "rev-parse", "HEAD")


def late_cases() -> list[tuple[str, str, list[str]]]:
    cases = []
    for profile in LATE:
        number = profile[:4]
        faults: dict[str, str] = {
            "good": "",
            "branch": "repair cycle or branch mismatch",
            "cycle": "repair cycle or branch mismatch",
            "survivor": "mutation survivor",
        }
        for key in ("artifacts", "requirement_results"):
            faults[key] = f"pre-existing manifest {key} not preserved"
        for key in SAMPLES[number]:
            label = (
                ("RED" if key == "red" else "tdd-" + key) if number == "0055" else key
            )
            faults[key] = f"tdd {label} raw mismatch"
        faults["alias"] = "observation without raw entry" if number == "0055" else ""
        if number != "0055":
            faults.update(
                dict.fromkeys(
                    ["campaign", "head", "total"],
                    "full-suite campaign not PASS on the commit",
                )
            )
        if number == "0056":
            faults["wip"] = "codex WIP log mismatch"
        ast_profile = number in ("0058", "0059")
        faults["equivalent"] = "" if ast_profile else "mutation survivor"
        faults["command"] = "" if number in ("0056", "0057") else "mutation survivor"
        if ast_profile:
            faults.update(
                reason="mutation survivor",
                classification="AST backend classification mismatch C",
            )
        if number == "0058":
            faults.update(
                dict.fromkeys(
                    ["request", "digest", "verdict"],
                    "previous verdict provenance mismatch",
                )
            )
        if number == "0059":
            faults.update(
                mixed="AST backend classification mismatch C",
                missing="tdd red set mismatch",
            )
            if profile == "0059-repair1":
                faults["repair1-stop-inventory"] = (
                    "tdd repair1-stop-inventory raw mismatch"
                )
        for fault, error in faults.items():
            errors = [error] if error else []
            # Bare historical function names lack the path required today.
            if ast_profile:
                errors.append("validate_runtime_evidence failed")
            cases.append((profile, fault, errors))
        if number == "0059":
            cases.append(
                (
                    profile,
                    "exit",
                    [
                        f"tdd {k} raw mismatch"
                        for k in [
                            *SAMPLES[number],
                            *(
                                ["repair1-stop-inventory"]
                                if profile == "0059-repair1"
                                else []
                            ),
                        ]
                    ]
                    + ["validate_runtime_evidence failed"],
                )
            )
    return cases


@pytest.mark.parametrize("profile,fault,errors", late_cases())
def test_fixed_history(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    profile: str,
    fault: str,
    errors: list[str],
) -> None:
    baseline = json.dumps(
        dict(artifacts=[dict(task_id="older")], requirement_results=[])
    ).encode()
    head = late_repo(tmp_path, profile, fault, baseline, b"fixture WIP")
    tool = runpy.run_path(str(TOOL))
    repo = tool["Repository"](tmp_path)
    blob = repo.blob
    seen = set()

    def read(self: object, ref: str, path: str) -> bytes:
        if (ref, path) == (LATE[profile][0], "reports/evidence/G5/MANIFEST.json"):
            seen.add("manifest")
            return baseline
        if (ref, path) == (WIP_REF, "reports/evidence/G5/OCOR-DEV-0056.log"):
            seen.add("wip")
            return b"fixture WIP"
        return bytes(blob(ref, path))

    monkeypatch.setattr(type(repo), "blob", read)
    report = tool["check"](repo, head, profile)
    assert seen == ({"manifest", "wip"} if profile == "0056-repair1" else {"manifest"})
    assert report == dict(
        head=head,
        status="FAIL" if errors else "PASS",
        errors=errors,
        full_suite=TOTALS,
        task_cases=2,
        mutants=1,
    )


# Literal oracles from the nine independently fingerprinted programs.
PAIRS = {
    "20": {
        "0050": ("requalified-rem0020.json", "requalified.json"),
        "0051": ("requalified.json", "json"),
        "0052": ("requalified.json", "json"),
    },
    "21": {
        "0050": ("requalified-rem0021.json", "requalified-rem0020.json"),
        "0052": ("requalified-rem0021.json", "requalified.json"),
    },
    "24": {
        "0044": ("requalified-rem0024.json", "json"),
        "0047": ("requalified-rem0024.json", "json"),
        "0050": ("requalified-rem0024.json", "requalified-rem0026.json"),
    },
    "25": {
        "0040": ("requalified-rem0025.json", "requalified-rem0022-ci.json"),
        "0050": ("requalified-rem0025.json", "requalified-rem0022-ci.json"),
    },
    "26": {
        "0040": ("requalified-rem0026.json", "requalified-rem0025.json"),
        "0041": ("requalified-rem0026.json", "json"),
        "0050": ("requalified-rem0026.json", "requalified-rem0025.json"),
    },
    "27": {
        "0047": ("requalified-rem0027.json", "json"),
        "0050": ("requalified-rem0027.json", "requalified-rem0026.json"),
    },
}
ORIGINAL_RED = {
    "test_r2_a_selective_kind_search_ignores_other_kinds_in_a_large_partition": "PASS",
    "test_r2b_other_kinds_matching_the_query_never_exhaust_the_declared_bound": "FAIL",
    "test_r3_a_corrected_item_occupies_one_slot_with_its_current_head": "FAIL",
    "test_r4_every_hybrid_factor_is_the_real_value_over_the_pool_union[20]": "FAIL",
    "test_r4_every_hybrid_factor_is_the_real_value_over_the_pool_union[10]": "FAIL",
    "test_r5_a_stop_raised_while_the_first_hit_is_read_returns_no_hit_and_is_audited": "FAIL",
    "test_r6_structured_returns_the_deterministic_top_k_of_a_large_eligible_set": "FAIL",
}
REPAIR_FAILURES = [
    "test_a_parent_bound_to_no_epoch_cannot_delegate_after_a_stop_and_reset",
    "test_a_parent_bound_to_no_epoch_cannot_delegate_even_without_a_stop",
    "test_a_slow_tool_without_any_stop_is_bounded_by_the_call_deadline",
    "test_a_stop_during_a_non_cooperative_tool_that_swallows_errors_still_prevents_its_late_effect",
    "test_a_stop_during_a_slow_non_cooperative_tool_refuses_the_next_tool_within_the_target",
    "test_another_gate_sharing_the_bound_authority_refuses_a_pre_stop_lease",
    "test_the_bound_authority_refuses_a_lease_bound_to_no_epoch",
    "test_the_bound_authority_refuses_a_pre_stop_lease_after_the_reset_and_revokes_it_in_its_ledger",
    "test_the_bound_authority_refuses_every_lease_while_the_stop_is_active",
]
RED_ANCHORS = {
    "24": (
        "HEAD 1a09bce5dcccf69e3c92b9fa125756fe2b9d308b parent 19ef2a2d76c794c1e665ed4ced681ad8c94b2e9a",
        "governed/ocor-dev-rem-0024-break-glass-conformance",
    ),
    "25": (
        "HEAD 2116ec686604dfe3f00430e328150f74a1336e81 parent c2f9e5046f77bc6b005d37938ba329cc757fee1f",
        "governed/ocor-dev-rem-0025-c5-isolation-scoped-dedup",
    ),
    "26": (
        "HEAD 034e53d156b9c8b2323a41a52db89ddd8f21c2a4 parent c0bbf8a65c9beec274e322b220ab8858e51e3a52",
        "governed/ocor-dev-rem-0026-c5-durable-atomic-dedup-quota",
    ),
    "27": (
        "HEAD 0249a28fc0939b6dd3f396fd9615672bab1f10f3 parent 299a6a6c2122c5c79ad2e87131b8fe327275931b",
        "governed/ocor-dev-rem-0027-c8-preemptive-kill-switch",
    ),
}
PROBES = (
    '"P1_forged_grant_unregistered_approvers": "AUTHORIZED"',
    '"P2_workload_principal_as_approver_at_grant": "AUTHORIZED"',
    '"P3_expired_grant_with_caller_backdated_at": "AUTHORIZED"',
    '"P3_grant_at_caller_future_dated": "AUTHORIZED"',
    '"X1_capability_outside_scope": "AUTHORIZED"',
)

HISTORIC_CLAIMS = {
    "E1": 0,
    "E2": 0,
    "PoC_GO": "NO-GO",
    "Production_readiness": "NO_GO",
    "runtime_conformance": "NOT_ESTABLISHED",
}
PROFILES = ["20", "21", "24", "25", "26", "27", "27-r1"]
TEST49 = "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
SEALED49 = "df444af855e884d7783612b302e008b90105fe13"


class Archive:
    """Small object store for histories missing from shallow CI clones."""

    def __init__(self) -> None:
        self.files: dict[tuple[str, str], bytes] = {}
        self.changes: dict[tuple[str, str], list[str]] = {}

    def blob(self, ref: str, path: str) -> bytes:
        return self.files[ref, path]

    def resolve(self, spec: str) -> str:
        if spec.endswith("^{commit}"):
            return spec[:-9]
        return "input-tree" if spec.endswith(":inputs") else "test-blob"

    def is_ancestor(self, commit: str, head: str) -> bool:
        return commit in ("code", "campaign") and head == "candidate"

    def git(self, *args: str) -> bytes:
        assert args[:2] == ("diff", "--name-only")
        return "\n".join(self.changes.get((args[2], args[3]), [])).encode()

    def put(self, path: str, data: object, ref: str = "candidate") -> bytes:
        value = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.files[ref, path] = value
        return value


def xml_cases(outcomes: dict[str, str], module: str = "tests.task") -> str:
    return (
        "<testsuite>"
        + "".join(
            f'<testcase classname="{module}" name="{name}">'
            + (
                "<failure/>"
                if result == "FAIL"
                else "<skipped/>"
                if result == "SKIP"
                else ""
            )
            + "</testcase>"
            for name, result in outcomes.items()
        )
        + "</testsuite>"
    )


def red_examples(n: str) -> tuple[str, dict[str, str]]:
    if n == "20":
        return "2c110c19a2518b79f3411e781b5e613fc191c911", dict(ORIGINAL_RED)
    if n == "21":
        return (
            "06620513d7543f084112854858e38fc54b6bd0c4 retrieval.py unchanged from origin/main: True",
            {
                **{
                    f"test_a_correction_committed_during_the_read_leaves_no_hit[{i}]": "FAIL"
                    for i in range(28)
                },
                **{str(i): "PASS" for i in range(14)},
            },
        )
    markers = {
        "24": [
            "safety.py unchanged from parent: True",
            "rem-0024-red/ocor-runtime/src/ocor_runtime/c6/safety.py",
            *PROBES,
        ],
        "25": ["backbone.py"],
        "26": ["backbone.py", "operations.py"],
        "27": [
            "c8/tool_runtime.py",
            "c8_agent.py",
            "c6_capabilities.py",
            "c6/safety.py",
        ],
    }[n]
    size = {"24": 99, "25": 11, "26": 16, "27": 18}[n]
    text = (
        RED_ANCHORS[n][0]
        + " "
        + " ".join(f"{m} unchanged from origin/main: True" for m in markers)
    )
    return text, {str(i): "FAIL" for i in range(size)}


def remediation_archive(profile: str, fault: str) -> Archive:
    a = Archive()
    n = profile[:2]
    rid = "OCOR-DEV-REM-00" + n
    folder = f"reports/assurance/{rid}-RCCAD"
    paths = {rid: f"{folder}/{rid}.json"}
    manifests: dict[str, dict[str, Any]] = {}
    seals: dict[str, bytes] = {}
    for number, (new, old) in PAIRS[n].items():
        task = "OCOR-DEV-" + number
        gate = "reports/evidence/G" + number[2]
        paths[task] = f"{gate}/{task}.{new}"
        prior = f"{gate}/{task}.{old}"
        seals[task] = a.put(
            prior,
            dict(record_id="prior", requirement_results=[dict(case_id=task + "-one")]),
        )
        a.put(prior, seals[task], "origin/main")
        a.put(prior[:-4] + "log", b"old")
        a.put(
            prior[:-4] + "log", b"changed" if fault == "old" else b"old", "origin/main"
        )
        mp = gate + "/MANIFEST.json"
        if mp not in manifests:
            manifests[mp] = dict(artifacts=[], requirement_results=[])
            a.put(mp, manifests[mp], "origin/main")
            if fault == "foreign":
                manifests[mp]["requirement_results"].append(
                    dict(task_id="other", case_id="other-one")
                )
    modules = {t: "test_" + t.lower().replace("-", "_") for t in paths}
    outcomes = {"test_one[x]": "SKIP" if fault == "skip" else "PASS"}
    task_xml = (
        "<suites>"
        + "".join(xml_cases(outcomes, m) for m in modules.values())
        + "</suites>"
    )
    raw = [
        entry("task-junit", task_xml),
        entry("full-suite-junit", xml_cases({"a": "PASS"})),
        entry(
            "full-collection-union",
            json.dumps(
                dict(status="PASS", collected=1, junit_cases=int(fault != "union"))
            ),
        ),
    ]
    text, red = red_examples(n)
    tdd: dict[str, Any] = {}

    def add_red(key: str, label: str, body: str, cases: dict[str, str]) -> None:
        raw.extend([entry(label, body), entry(label + "-junit", xml_cases(cases))])
        tdd[key] = dict(
            raw_sha256=raw[-2]["sha256"],
            junit_raw_sha256=raw[-1]["sha256"],
            outcomes=cases,
        )

    if fault == "red":
        red.popitem()
    add_red("RED", "tdd-red", "" if fault == "base" else text, red)
    if n == "27":
        raw.append(
            entry(
                "tdd-red-supplementary",
                ""
                if fault == "supp"
                else f"RED worktree {text} 2 failed, 18 deselected 1 passed, 20 deselected",
            )
        )
        tdd["RED"]["supplementary_raw_sha256"] = raw[-1]["sha256"]
    if profile == "27-r1":
        repair = {
            **dict.fromkeys(REPAIR_FAILURES, "FAIL"),
            **{str(i): "PASS" for i in range(23)},
        }
        if fault == "repair":
            repair.popitem()
        add_red(
            "RED_REPAIR_1",
            "tdd-red-repair1",
            "HEAD f48452c647772a6dd0ab17fdbd88e8543113ed57 == d577c62 blob test-blob test file blob test-blob ",
            repair,
        )
        path = "ocor-runtime/tests/tasks/test_ocor_dev_rem_0027.py"
        a.put(path, b"original", "d577c62bc66cd1da3afdf33628ae2b09421cb4aa")
        a.put(path, b"replacement" if fault == "blob" else b"original", "code")
    count = {"24": 15, "25": 5, "26": 8, "27": 14, "27-r1": 22}.get(profile, 1)
    probe: dict[str, Any] = dict(
        total=count - int(fault == "probe"),
        killed=count - int(fault == "probe"),
        restored_blob_equals_head=True,
        worktree_clean_after=True,
        head="code",
        results=[dict(mutant="m", killed=False)],
    )
    if n in ("20", "21"):
        probe = {} if fault == "empty" else {"m": dict(killed=fault != "probe")}
    raw.append(entry("mutation-probe-result", json.dumps(probe)))
    log = b"".join(json.dumps(r).encode() + b"\n" for r in raw)
    commands = [
        dict(
            label=e["label"],
            raw_sha256=e["sha256"],
            exit_code=0,
            status="PASS",
            result=dict(equivalent_declared=[] if fault == "survivor" else ["m"]),
        )
        for e in raw
        if not e["label"].startswith("tdd-red")
    ]
    for task, path in paths.items():
        result = dict(
            case_id=task + "-one",
            tests=["test_one"],
            result=dict(passed=1),
            status="PASS",
            test_case_sha256=[
                sha(f"ocor-runtime/{modules[task]}.py::test_one[x]".encode())
            ],
        )
        if fault == "identity":
            result["test_case_sha256"] = []
        record: dict[str, Any] = dict(
            commit="code",
            task_id=task,
            claims=HISTORIC_CLAIMS,
            result="PASS",
            inputs=dict(inputs_tree="input-tree"),
            raw_output_sha256=sha(log),
            commands=commands,
            requirement_results=[result],
            environment=dict(
                branch="" if fault == "branch" else RED_ANCHORS.get(n, ("", ""))[1]
            ),
        )
        a.put(path[:-4] + "log", b"wrong" if fault == "log" and task != rid else log)
        if task == rid:
            record.update(
                tdd=tdd,
                repair_cycle=int(fault != "verdict"),
                repair=dict(
                    verdict=dict(request_id="OCOR-DEV-REM-0027-f48452c64777-0")
                ),
            )
            a.put(path, record)
            continue
        record.update(
            supersedes="x" if fault == "supersession" else "prior",
            requalification=dict(superseded_evidence_sha256=sha(seals[task])),
        )
        data = a.put(path, record)
        m = manifests[str(Path(path).with_name("MANIFEST.json"))]
        m["artifacts"].extend(
            [
                dict(task_id=task, path=Path(path).name, sha256=sha(data)),
                dict(task_id=task + "-RAW", sha256=sha(log)),
            ]
        )
        m["requirement_results"].append(dict(task_id=task, case_id=task + "-one"))
    for mp, m in manifests.items():
        a.put(mp, m)
    return a


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize(
    "fault,reason",
    [
        ("", ""),
        ("log", "raw log mismatch"),
        ("skip", "task junit"),
        ("foreign", "not preserved"),
        ("old", "sealed record or raw"),
        ("supersession", "supersession mismatch"),
        ("red", "RED outcomes"),
        ("base", "unremediated"),
        ("probe", "mutation probe"),
    ],
)
def test_shared_requalification(profile: str, fault: str, reason: str) -> None:
    report = runpy.run_path(str(TOOL))["check"](
        remediation_archive(profile, fault), "candidate", "rem-00" + profile
    )
    assert report["status"] == ("FAIL" if fault else "PASS")
    assert (
        any(reason in e for e in report["errors"]) if fault else report["errors"] == []
    )


@pytest.mark.parametrize("profile", ["20", "21"])
def test_shared_requalification_rejects_an_empty_mutation_probe(profile: str) -> None:
    report = runpy.run_path(str(TOOL))["check"](
        remediation_archive(profile, "empty"), "candidate", "rem-00" + profile
    )
    assert report["status"] == "FAIL"
    assert report["errors"] == ["mutation probe has survivors"]


@pytest.mark.parametrize(
    "profile,fault,reason",
    [
        (p, f, r)
        for p in PROFILES[2:]
        for f, r in [
            ("identity", "identity mismatch"),
            ("union", "union not exact"),
            ("branch", "branch mismatch"),
        ]
    ]
    + [
        ("27", "supp", "supplementary"),
        ("27-r1", "verdict", "repair cycle"),
        ("27-r1", "blob", "file differs"),
        ("27-r1", "repair", "repair-1 outcomes"),
        ("27-r1", "survivor", "survivors"),
    ],
)
def test_later_remediation_checks(profile: str, fault: str, reason: str) -> None:
    report = runpy.run_path(str(TOOL))["check"](
        remediation_archive(profile, fault), "candidate", "rem-00" + profile
    )
    assert report["status"] == "FAIL" and any(reason in e for e in report["errors"])


def order_history(marker: bool, fault: str) -> Archive:
    a = Archive()
    rem = "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json"
    req = "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json"
    sealed = "reports/evidence/G4/OCOR-DEV-0049.json"
    manifest = "reports/evidence/G4/MANIFEST.json"
    a.put(sealed, b"seal", SEALED49)
    a.put(sealed, b"seal")
    counts = dict(passed=390, failed=0, skipped=0, not_executed=0)
    names = [f"test_order[{i}]" for i in range(390)]
    collection = "\n".join(f"module::{n}" for n in names)
    raw = [
        entry("artifact-collected.txt", collection),
        entry("tdd-red-one-junit", xml_cases({"negative": "FAIL"})),
    ]
    commands: list[dict[str, Any]] = []
    for i in range(5):
        label = f"order-{i}"
        commands.append(
            dict(label=label, head_sha="campaign", result=counts, residue={})
        )
        raw.append(entry(label + "-junit", xml_cases(dict.fromkeys(names, "PASS"))))
        raw.append(
            entry(
                label + "-order",
                collection
                if i or fault != "order"
                else "\n".join(reversed(collection.splitlines())),
            )
        )
    isolated = []
    for i, name in enumerate(names[:119]):
        label = f"single-{i}"
        isolated.append(
            dict(
                label=label,
                node="module::" + name,
                residue={"volume": fault == "residue" and i == 1},
            )
        )
        raw.append(entry(label + "-junit", xml_cases({name: "PASS"})))
    if fault == "duplicate":
        isolated[1] = isolated[0]
    tdd: dict[str, Any] = {
        "RED": dict(groups=[dict(group="one", failing_cases=["negative"])])
    }
    extra: dict[str, Any] = {}
    if marker:
        code1 = "63a0a939d84402af4ed91acd77de2dac341ee976"
        a.changes[SEALED49, code1] = [TEST49]
        a.changes["c5a02c4", "code"] = [TEST49]
        for old in (rem, req):
            a.put(old, b"old", "9099f7b6a677cc9695dec61150340911271bde5a")
            a.put(old, b"changed" if fault == "old" else b"old")
        rem = rem[:-5] + ".r1-marker.json"
        req = req[:-5] + "-r1-marker.json"
        for ref in ("code", "campaign"):
            a.put(TEST49, b"module", ref)
        for file in (
            "ocor-runtime/pyproject.toml",
            "ocor-runtime/uv.lock",
            "pyproject.toml",
            "scripts/validate_ocor_development_plan.py",
        ):
            a.put(file, b"pin", "campaign")
            a.put(file, b"new" if fault == "pin" and "lock" in file else b"pin")
        for file in ("EXECUTION_STATE.json", "MODEL_HANDOFF.json", "ITERATION_LOG.md"):
            for ref in ("candidate", "main"):
                a.put("reports/development/" + file, b"state", ref)
        extra["change_set"] = dict(
            campaign_head="campaign",
            integration=dict(main_base_sha="main", task_head_sha="stage"),
        )
        tdd["VF-001"] = dict(GREEN_code=code1)
        tdd["BACKUP-CIPHERTEXT-MARKER"] = {
            p: dict(label=p, head_sha="code") for p in ("RED", "GREEN", "GREEN_REPEAT")
        }
        for label in (
            "vf001-probe-red",
            "vf001-probe-green",
            "marker-RED",
            "marker-GREEN",
            "marker-GREEN_REPEAT",
        ):
            fail = label.endswith(("red", "RED")) or (
                fault == "repeat" and label.endswith("REPEAT")
            )
            raw.append(
                entry(
                    "tdd-" + label + "-junit",
                    xml_cases({"case": "FAIL" if fail else "PASS"}),
                )
            )
        commands.append(
            dict(
                label="full-runtime",
                head_sha="campaign",
                result={**counts, "passed": 1},
            )
        )
        raw.append(entry("full-runtime-junit", xml_cases({"test": "PASS"})))
        artifacts = {
            "full-collected": [
                "ocor-runtime/tests/task.py::test"
                if fault != "union"
                else "wrong.py::test"
            ],
            "full-worker-result": dict(status="PASS", teardown_exit_code=0),
            "full": dict(
                watchdog_error=None,
                exit_code=0,
                head_sha="campaign",
                duration_seconds=4500 + int(fault == "duration"),
            ),
            "full-resource-audit": dict(
                status="PASS",
                owned_residue={},
                bootstrap_residue={"network": fault == "audit"},
            ),
            "qualification-reports": dict(
                status="PASS", results=[dict(exit_code=int(fault == "reports"))]
            ),
        }
        raw.extend(
            entry("full-artifact-" + k + ".json", json.dumps(v))
            for k, v in artifacts.items()
        )
    else:
        a.changes[SEALED49, "code"] = [TEST49]
    if fault == "digest":
        commands[0]["raw_sha256"] = "deadbeef"
    log = b"".join(json.dumps(e).encode() + b"\n" for e in raw)
    for c in commands:
        c["status"] = "PASS"
    common = dict(
        commit="code",
        result="PASS",
        commands=commands,
        claims=HISTORIC_CLAIMS,
        inputs={},
        raw_output_sha256=sha(log),
        repair_cycle=1,
        supersedes=[sha(b"old"), sha(b"seal")],
    )
    a.put(
        rem, dict(**common, tdd=tdd, independence=dict(isolated_runs=isolated), **extra)
    )
    data = a.put(
        req,
        dict(
            **common,
            requirement_results=[
                dict(
                    command="tests (test_order)",
                    case_id="order",
                    result=dict(passed=1950),
                    status="PASS",
                )
            ],
        ),
    )
    for p in (rem, req):
        a.put(p[:-4] + "log", log)
    a.put(manifest, dict(artifacts=[]), "stage" if marker else SEALED49)
    manifest_pair = [
        dict(path=Path(req).name, sha256=sha(data), task_id="OCOR-DEV-0049"),
        dict(
            path=Path(req).stem + ".log", sha256=sha(log), task_id="OCOR-DEV-0049-RAW"
        ),
    ]
    metadata = {"version": 1} if fault == "meta" else {}
    a.put(manifest, dict(artifacts=manifest_pair, **metadata))
    return a


@pytest.mark.parametrize(
    "marker,fault,reason",
    [
        (m, f, r)
        for m in (False, True)
        for f, r in [
            ("", ""),
            ("order", "case set"),
            ("residue", "isolated outcome"),
            ("duplicate", "distinct isolated"),
            ("digest", "not in the raw log"),
            ("meta", "metadata"),
        ]
    ]
    + [
        (True, f, r)
        for f, r in [
            ("pin", "executed input"),
            ("old", "cycle-0"),
            ("repeat", "marker RED/GREEN"),
            ("union", "union mismatch"),
            ("duration", "duration mismatch"),
            ("audit", "left owned"),
            ("reports", "reports regression"),
        ]
    ],
)
def test_historical_order_and_marker(marker: bool, fault: str, reason: str) -> None:
    profile = "rem-0019-r1m" if marker else "rem-0019"
    report = runpy.run_path(str(TOOL))["check"](
        order_history(marker, fault), "candidate", profile
    )
    assert report["status"] == ("FAIL" if fault else "PASS")
    assert (
        any(reason in e for e in report["errors"]) if fault else report["errors"] == []
    )


def test_incomplete_marker_record(tmp_path: Path) -> None:
    # Reject an incomplete archive without printing raw data.
    git(tmp_path, "init", "-q")
    path = tmp_path / "reports/assurance/OCOR-DEV-REM-0019-RCCAD"
    path.mkdir(parents=True)
    (path / "OCOR-DEV-REM-0019.r1-marker.json").write_text('{"private-fixture": 1}')
    gate = tmp_path / "reports/evidence/G4"
    gate.mkdir(parents=True)
    (gate / "OCOR-DEV-0049.requalified-rem0019-r1-marker.json").write_text("{}")
    git(tmp_path, "add", "reports")
    git(tmp_path, "commit", "-qm", "incomplete marker")
    result = diagnose(tmp_path, "rem-0019-r1m", "HEAD")
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout) == dict(
        status="FAIL", errors=["invalid evidence: KeyError"]
    )


@pytest.mark.parametrize("fault", ["none", "hash", "skip", "mapping"])
def test_regression_uses_full_node_identities(fault: str) -> None:
    tool = runpy.run_path(str(TOOL))
    result = dict(
        case_id="task-REGRESSION",
        result=dict(passed=1, failed=0, skipped=int(fault == "skip")),
        status="PASS",
        test_case_sha256=[
            sha(
                b"ocor-runtime/tests/module.py::other"
                if fault == "hash"
                else b"ocor-runtime/tests/module.py::run"
            )
        ],
    )
    errors: list[str] = []
    cases = [("task", "unmapped", "PASS")] if fault == "mapping" else []
    tool["mapped_cases"](
        "task",
        dict(requirement_results=[result]),
        "task",
        cases,
        [("tests.module", "run", "PASS")],
        True,
        errors,
    )
    if fault == "none":
        assert not errors
    elif fault == "mapping":
        assert errors == ["task: tests not fully mapped: 1"]
    else:
        assert errors == ["task: regression case mismatch task-REGRESSION"]


@pytest.mark.parametrize(
    "probe",
    [
        dict(
            total=10.9,
            killed=10.9,
            restored_blob_equals_head=True,
            worktree_clean_after=True,
            head="c" * 40,
            results=[],
        ),
        dict(
            total=True,
            killed=True,
            restored_blob_equals_head=True,
            worktree_clean_after=True,
            head="c" * 40,
            results=[],
        ),
        dict(
            total=10,
            killed=10,
            restored_blob_equals_head="yes",
            worktree_clean_after=True,
            head="c" * 40,
            results=[],
        ),
        dict(
            total=10,
            killed=10,
            restored_blob_equals_head=True,
            worktree_clean_after=1,
            head="c" * 40,
            results=[],
        ),
        dict(
            total=10,
            killed=10,
            restored_blob_equals_head=True,
            worktree_clean_after=True,
            head=40,
            results=[],
        ),
    ],
)
def test_mutation_probe_rejects_malformed_answers(probe: dict[str, Any]) -> None:
    tool = runpy.run_path(str(TOOL))
    remediation = tool["Remediation"](
        pairs={},
        branch="",
        minimum_mutants=1,
        red_count=0,
        red_head="",
        red_base="",
        red_pass=(),
        unchanged=(),
    )
    errors: list[str] = []
    tool["verify_mutants"](
        remediation, probe, dict(commit="c" * 40, commands=[]), False, errors
    )
    assert errors == ["mutation probe answers are malformed"]


def test_mutation_probe_accepts_the_real_non_repair_shape_without_results() -> None:
    # The sealed probes of the non-repair profiles (for example REM-0024) carry
    # no ``results`` key: the source reads it only in the repair branch.
    tool = runpy.run_path(str(TOOL))
    remediation = tool["Remediation"](
        pairs={},
        branch="",
        minimum_mutants=1,
        red_count=0,
        red_head="",
        red_base="",
        red_pass=(),
        unchanged=(),
    )
    probe = dict(
        total=15,
        killed=15,
        restored_blob_equals_head=True,
        worktree_clean_after=True,
        head="c" * 40,
    )
    errors: list[str] = []
    mutants = tool["verify_mutants"](
        remediation, probe, dict(commit="c" * 40, commands=[]), False, errors
    )
    assert errors == []
    assert mutants == 15


@pytest.mark.parametrize("probe", [[], None, "x", 3])
def test_threshold_mutation_probe_rejects_a_non_object_without_raising(
    probe: Any,
) -> None:
    tool = runpy.run_path(str(TOOL))
    remediation = tool["Remediation"](
        pairs={},
        branch="",
        minimum_mutants=1,
        red_count=0,
        red_head="",
        red_base="",
        red_pass=(),
        unchanged=(),
    )
    errors: list[str] = []
    mutants = tool["verify_mutants"](
        remediation, probe, dict(commit="c" * 40, commands=[]), False, errors
    )
    assert errors == ["mutation probe answers are malformed"]
    assert mutants == 0


def test_mutation_probe_rejects_malformed_survivors() -> None:
    tool = runpy.run_path(str(TOOL))
    remediation = tool["Remediation"](
        pairs={},
        branch="",
        minimum_mutants=1,
        red_count=0,
        red_head="",
        red_base="",
        red_pass=(),
        unchanged=(),
    )
    probe = dict(
        total=1,
        killed=1,
        restored_blob_equals_head=True,
        worktree_clean_after=True,
        head="c" * 40,
        results=[None],
    )
    errors: list[str] = []
    tool["verify_mutants"](
        remediation, probe, dict(commit="c" * 40, commands=[]), True, errors
    )
    assert errors == ["mutation probe answers are malformed"]
