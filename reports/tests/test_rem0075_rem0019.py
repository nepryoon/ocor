"""Differential checks of historical projections. No campaign credit."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
G4 = ROOT / "reports/evidence/G4"
PAIR = G4 / "OCOR-DEV-0049.requalified-rem0019-r1-marker.json"
CAMPAIGN = "60c859a8c61c541f7bce89ab0b5d6a4e27c62ab1"
HEAD, TASK = "a" * 40, "b" * 40
STAMP = "2026-10-11T13:05:10+00:00"


def encode(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


@pytest.fixture(scope="module")
def tool() -> Any:
    spec = importlib.util.spec_from_file_location(
        "rem0019", ROOT / "scripts/evidence_tools/rem0019.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def archive() -> dict[str, Any]:
    raw = PAIR.with_suffix(".log").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "59dcafc26ca4de88b41d44e3db74e78249be356a51fae517b0cd4b1be8e60823"
    )
    return {row["label"]: row for row in map(json.loads, raw.splitlines())}


@pytest.fixture
def capture(archive: dict[str, Any]) -> dict[str, Any]:
    report = json.loads(PAIR.read_bytes())["full_regression"]["reports_acceptance"]
    runs = [
        (
            r["label"],
            r["command"],
            r["exit_code"],
            r["duration_seconds"],
            archive["reports-" + r["label"]]["output"].encode(),
        )
        for r in report["results"]
    ]
    return dict(
        head=report["head_sha"],
        runs=runs,
        xml=archive["assurance-qualification-reports.xml"]["output"].encode(),
        restored=report["generated_reports_restored"],
    )


def test_reports(tool: Any, capture: dict[str, Any], archive: dict[str, Any]) -> None:
    expected = archive["assurance-qualification-reports.json"]["output"].encode()
    assert (
        hashlib.sha256(expected).hexdigest()
        == "55af949a2dee6923171849b2182e33e02c36275e6189f6c5e97f41662406dcf9"
    )
    actual = tool.reports(**capture)
    assert actual == expected
    logs = {f"qualification-{r[0]}.log": r[-1] for r in capture["runs"]}
    lines = tool.report_lines(actual, logs)
    assert [json.loads(line) for line in lines.splitlines()] == [
        row for name, row in archive.items() if name.startswith("reports-")
    ]
    for key in logs:
        with pytest.raises(ValueError):
            tool.report_lines(actual, logs | {key: logs[key] + b"!"})


@pytest.mark.parametrize("index", range(8))
def test_command_failure(tool: Any, capture: dict[str, Any], index: int) -> None:
    label, args, _, duration, log = capture["runs"][index]
    capture["runs"][index] = (label, args, 1, duration, log)
    failed = tool.reports(**capture)
    assert json.loads(failed)["status"] == "FAIL"
    with pytest.raises(ValueError):
        tool.report_lines(failed, {})


@pytest.mark.parametrize("tag", ["error", "failure", "skipped"])
def test_junit(tool: Any, capture: dict[str, Any], tag: str) -> None:
    key = tag if tag == "skipped" else tag + "s"
    capture["xml"] = (
        f'<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="case"><{tag}/></testcase></testsuite></testsuites>'.encode()
    )
    with pytest.raises(ValueError):
        tool.reports(**capture)
    capture["xml"] = capture["xml"].replace(
        f'{key}="0"'.encode(), f'{key}="1"'.encode()
    )
    result = json.loads(tool.reports(**capture))
    assert result["status"] == "FAIL" and result["results"][2]["counts"][key] == 1


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "missing",
        "order",
        "bad-command",
        "exit-bool",
        "empty",
        "restored",
        "nonfinite",
    ],
)
def test_bad_capture(tool: Any, capture: dict[str, Any], fault: str) -> None:
    rows = capture["runs"]
    if fault == "duplicate":
        rows[1] = rows[0]
    elif fault == "missing":
        rows.pop()
    elif fault == "order":
        rows.reverse()
    elif fault == "bad-command":
        rows[2][1].pop()
    elif fault == "exit-bool":
        rows[0] = (*rows[0][:2], False, *rows[0][3:])
    elif fault == "empty":
        capture["xml"] = b"<testsuites/>"
    elif fault == "restored":
        capture["restored"].append("reports/tests/../bad")
    else:
        rows[0] = (*rows[0][:3], float("nan"), rows[0][4])
    with pytest.raises(ValueError):
        tool.reports(**capture)


@pytest.fixture
def sample() -> dict[str, Any]:
    # Only the historical decision function is exercised on these small inputs.
    counts = dict(tests=390, errors=0, failures=0, skipped=0)
    files = {
        "check-final.json": dict(status="PASS", head=HEAD),
        "gates-final.json": dict(
            head_sha=HEAD,
            base_sha=TASK,
            porcelain_after_restore="",
            gates=[dict(exit_code=0, log=f"g{i}") for i in range(11)],
        ),
        "full-worker-result.json": dict(
            status="PASS",
            head_sha=CAMPAIGN,
            teardown_exit_code=0,
            union=dict(
                collected=2, executed=2, missing=[], unexpected=[], duplicated=[]
            ),
        ),
        "full.json": dict(
            head_sha=CAMPAIGN,
            exit_code=0,
            watchdog_error=None,
            duration_seconds=4500,
            counts=counts | dict(tests=2),
        ),
        "full-resource-audit.json": dict(status="PASS"),
        "qualification-reports.json": dict(status="PASS"),
        "qualification-toolchain.json": [],
        "integration-base-gate.json": dict(
            qualified_for_final_merge=False,
            status="PASS",
            head_sha=HEAD,
            base_sha=TASK,
            gates=[dict(exit_code=0, log=f"/capture/i{i}") for i in range(5)],
        ),
    }
    logs = {f"g{i}": bytes([i]) for i in range(11)} | {
        f"i{i}": bytes([i]) for i in range(5)
    }
    roots = "deploy ocor-runtime/src ocor-runtime/tests ocor-runtime/tools ocor-runtime/sdk inputs infra".split()
    return dict(
        head=HEAD,
        task=TASK,
        clean=(True, True),
        directory="/capture",
        acquired_at=STAMP,
        files={k: encode(v) for k, v in files.items()} | logs,
        trees={
            sha: {root: str(i) * 40 for i, root in enumerate(roots)}
            for sha in (HEAD, TASK, CAMPAIGN)
        },
        isolated=[dict(label=f"iso-{i:03d}", ok=True) for i in range(1, 120)],
        modules=[
            dict(label="order-" + name, ok=True, counts=counts.copy())
            for name in [
                "collection",
                "reverse",
                "seed-190001",
                "seed-190002",
                "seed-190003",
            ]
        ],
    )


def test_review_only(tool: Any, sample: dict[str, Any]) -> None:
    files = sample["files"]
    result, gate = tool.complete(**sample)
    original = json.loads(files["integration-base-gate.json"])
    assert json.loads(gate) == original | dict(
        qualification_complete=True,
        qualification_acceptance_sha256=hashlib.sha256(result).hexdigest(),
    )
    hashes = {
        k: hashlib.sha256(v).hexdigest()
        for k, v in files.items()
        if k != "integration-base-gate.json"
    }
    assert len(hashes) == 23
    assert result == encode(
        dict(
            status="PASS",
            head_sha=HEAD,
            task_head_sha=TASK,
            campaign_head_sha=CAMPAIGN,
            acquired_at=STAMP,
            artifact_sha256=hashes,
            qualification_complete=True,
            qualified_for_final_merge=False,
            scope="Review eligibility only; independent GO, REM-0017 and actual main-base CI remain required.",
        )
    )
    assert (
        not original["qualified_for_final_merge"]
        and "qualification_complete" not in original
    )
    for name in files:
        with pytest.raises(ValueError):
            tool.complete(
                **(sample | {"files": {k: v for k, v in files.items() if k != name}})
            )


@pytest.mark.parametrize(
    "file,path,value",
    [
        ("check-final", "head", TASK),
        ("gates-final", "porcelain_after_restore", "dirty"),
        ("gates-final", "gates", []),
        ("integration-base-gate", "qualified_for_final_merge", True),
        ("integration-base-gate", "base_sha", HEAD),
        ("integration-base-gate", "gates", []),
        ("full-worker-result", "union.executed", 1),
        ("full-worker-result", "union.duplicated", ["x"]),
        ("full-worker-result", "union.missing", ["x"]),
        ("full-worker-result", "union.unexpected", ["x"]),
        ("full-worker-result", "teardown_exit_code", False),
        ("full-worker-result", "head_sha", TASK),
        ("full", "watchdog_error", "timeout"),
        ("full", "counts.skipped", 1),
        ("full", "counts.tests", 1),
        ("full", "duration_seconds", 4500.1),
        ("full-resource-audit", "status", "FAIL"),
        ("qualification-reports", "status", "FAIL"),
    ],
)
def test_gate_failures(
    tool: Any, sample: dict[str, Any], file: str, path: str, value: object
) -> None:
    name = file + ".json"
    doc = json.loads(sample["files"][name])
    row = doc
    for key in path.split(".")[:-1]:
        row = row[key]
    row[path.split(".")[-1]] = value
    sample["files"][name] = encode(doc)
    with pytest.raises(ValueError):
        tool.complete(**sample)


@pytest.mark.parametrize(
    "fault",
    [
        "dirty",
        "root",
        "mismatch",
        "missing",
        "swap",
        "extra",
        "count",
        "order",
        "failed",
        "collision",
        "escape",
        "gate",
    ],
)
def test_progress(tool: Any, sample: dict[str, Any], fault: str) -> None:
    isolated, modules = sample["isolated"], sample["modules"]
    if fault == "dirty":
        sample["clean"] = (True, False)
    elif fault == "root":
        del sample["trees"][HEAD]["inputs"]
    elif fault == "mismatch":
        sample["trees"][TASK]["deploy"] = "c" * 40
    elif fault == "missing":
        isolated.pop()
    elif fault == "swap":
        isolated.reverse()
    elif fault == "extra":
        modules.append(dict(label="extra", ok=True, counts=modules[0]["counts"]))
    elif fault == "count":
        modules[0]["counts"]["tests"] = 389
    elif fault == "order":
        modules.pop()
    elif fault == "failed":
        modules[2]["ok"] = False
    else:
        gate = json.loads(sample["files"]["integration-base-gate.json"])
        gate["gates"][0].update(
            {
                "collision": dict(log="/capture/g1"),
                "escape": dict(log="/capture/../g1"),
                "gate": dict(exit_code=1),
            }[fault]
        )
        sample["files"]["integration-base-gate.json"] = encode(gate)
    with pytest.raises(ValueError):
        tool.complete(**sample)


def test_projection(tool: Any) -> None:
    previous = json.loads((G4 / "MANIFEST.json").read_bytes())
    pair = PAIR.read_bytes()
    raw = PAIR.with_suffix(".log").read_bytes()
    # The current manifest has multiple generations. Never rewrite all of them.
    with pytest.raises(ValueError):
        tool.project(previous, pair, raw)
    previous["artifacts"] = [
        r
        for r in previous["artifacts"]
        if r["task_id"] not in ("OCOR-DEV-0049", "OCOR-DEV-0049-RAW")
        or r["path"] in (PAIR.name, PAIR.with_suffix(".log").name)
    ]
    manifest = json.loads(tool.project(previous, pair, raw))
    entries = [
        r
        for r in manifest["artifacts"]
        if r["task_id"] in ("OCOR-DEV-0049", "OCOR-DEV-0049-RAW")
    ]
    assert len(entries) == 2
    for row in entries:
        data = raw if row["task_id"].endswith("-RAW") else pair
        assert row["sha256"] == hashlib.sha256(data).hexdigest()
    rows = [
        r for r in manifest["requirement_results"] if r["task_id"] == "OCOR-DEV-0049"
    ]
    assert len(rows) == 72 and all(
        r["evidence_path"] == PAIR.name
        and r["raw_output_path"] == PAIR.with_suffix(".log").name
        for r in rows
    )
    assert tool.project(manifest, pair, raw) == encode(manifest)
    for data, log in [(pair, raw + b"X"), (pair, b""), (b"{}", raw)]:
        with pytest.raises(ValueError):
            tool.project(previous, data, log)
    for field in ("requirement_results", "artifacts"):
        row = next(x for x in previous[field] if x["task_id"] == "OCOR-DEV-0049")
        previous[field].remove(row)
        with pytest.raises(ValueError):
            tool.project(previous, pair, raw)
        previous[field].extend([row, row])
        with pytest.raises(ValueError):
            tool.project(previous, pair, raw)
        previous[field].pop()


@pytest.mark.parametrize("fault", ["exit", "counts", "arguments", "head", "duration"])
def test_tampered_pass(tool: Any, capture: dict[str, Any], fault: str) -> None:
    report = json.loads(tool.reports(**capture))
    logs = {f"qualification-{r[0]}.log": r[-1] for r in capture["runs"]}
    pytest_row = report["results"][2]
    if fault == "exit":
        pytest_row["exit_code"] = 1
    elif fault == "counts":
        pytest_row["counts"]["skipped"] = 1
    elif fault == "arguments":
        pytest_row["command"].pop()
    elif fault == "head":
        report["head_sha"] = ""
    else:
        pytest_row["duration_seconds"] = -1
    with pytest.raises(ValueError):
        tool.report_lines(encode(report), logs)


def test_progress_recovery(tool: Any, sample: dict[str, Any]) -> None:
    before = tool.complete(**sample)
    sample["modules"].insert(0, dict(label="order-collection", ok=False))
    assert tool.complete(**sample) == before
    sample["modules"].reverse()
    with pytest.raises(ValueError):
        tool.complete(**sample)


def test_duplicate_keys(tool: Any, sample: dict[str, Any]) -> None:
    files = sample["files"]
    files["check-final.json"] = files["check-final.json"].replace(
        b"{", b'{"status":"FAIL",'
    )
    with pytest.raises(ValueError):
        tool.complete(**sample)
