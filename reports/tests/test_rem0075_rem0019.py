"""Differential checks of historical projections. No campaign credit."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import xml.etree.ElementTree as ET
from collections import Counter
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


@pytest.fixture
def red_rows(archive: dict[str, Any]) -> list[dict[str, Any]]:
    lines = (
        archive["historical-OCOR-DEV-REM-0019.log"]["output"].encode().splitlines(True)
    )
    block = b"".join(lines[6:22])
    assert (
        hashlib.sha256(block).hexdigest()
        == "098cad5a567906455c6c968a874ba2d04bc9f8adf9f019427fe72077f1f3aac4"
    )
    return list(map(json.loads, lines[6:22]))


def test_cycle_zero_projection(
    tool: Any, archive: dict[str, Any], red_rows: list[dict[str, Any]]
) -> None:
    record = json.loads(archive["historical-OCOR-DEV-REM-0019.json"]["output"])
    groups, raw = tool.red_groups(red_rows)
    assert groups == record["tdd"]["RED"]["groups"]
    assert (
        hashlib.sha256(raw).hexdigest()
        == "098cad5a567906455c6c968a874ba2d04bc9f8adf9f019427fe72077f1f3aac4"
    )
    assert groups[1]["failing_cases"] == groups[1]["order"] * 2


def test_red_inventory(tool: Any, red_rows: list[dict[str, Any]]) -> None:
    for i in range(len(red_rows)):
        for change in ([], [red_rows[i], red_rows[i]], [red_rows[i - 1]]):
            with pytest.raises(ValueError):
                tool.red_groups(red_rows[:i] + change + red_rows[i + 1 :])


@pytest.mark.parametrize(
    "index,field,value",
    [
        (0, "command", "pytest"),
        (0, "exit_code", True),
        (0, "exit_code", 0),
        (1, "exit_code", False),
        (1, "sha256", "0" * 64),
        (0, "output", "different"),
        (1, "label", "other"),
    ],
)
def test_red_pair(
    tool: Any, red_rows: list[dict[str, Any]], index: int, field: str, value: Any
) -> None:
    red_rows[index][field] = value
    with pytest.raises(ValueError):
        tool.red_groups(red_rows)


@pytest.mark.parametrize(
    "index,old,new",
    [
        (0, "HEAD df", "HEAD 00"),
        (0, "COMMAND ", "command "),
        (1, "test_readiness", "test_another"),
        (1, 'failures="1"', 'failures="0"'),
        (3, "<error ", "<failure "),
        (3, "tests.tasks.", "tests.fake."),
    ],
)
def test_red_rehashed(
    tool: Any, red_rows: list[dict[str, Any]], index: int, old: str, new: str
) -> None:
    row = red_rows[index]
    assert old in row["output"]
    row["output"] = row["output"].replace(old, new, 1)
    row["sha256"] = hashlib.sha256(row["output"].encode()).hexdigest()
    with pytest.raises(ValueError):
        tool.red_groups(red_rows)


@pytest.fixture
def probes(archive: dict[str, Any]) -> dict[str, bytes]:
    return {
        name: row["output"].encode()
        for name, row in archive.items()
        if name.startswith(("marker-", "vf001-"))
    }


def test_marker_projections(tool: Any, probes: dict[str, bytes]) -> None:
    vf, marker, vf_lines, marker_lines = tool.marker_probes(probes)
    assert list(vf) == ["RED", "GREEN"]
    assert list(marker) == ["RED", "GREEN", "GREEN_REPEAT"]
    assert [r["duration_seconds"] for r in marker.values()] == [30.4, 55.3, 30.4]
    expected = []
    for label, phase, prefix in [
        ("probe-red", "RED", "vf001"),
        ("probe-green", "GREEN", "vf001"),
        ("targeted", "RED", "marker"),
        ("targeted-green", "GREEN", "marker"),
        ("targeted-final", "GREEN_REPEAT", "marker"),
    ]:
        key = prefix + "-" + label
        meta = json.loads(probes[key + ".json"])
        log = probes[key + ".log"]
        xml = probes[key + ".xml"]
        fail = int(phase == "RED")
        row = (vf if prefix == "vf001" else marker)[phase]
        result = dict(
            label=label,
            exit_code=fail,
            result=dict(passed=1 - fail, failed=fail, skipped=0, not_executed=0),
            node=meta["command"][-1].split("::")[1],
            raw_sha256=hashlib.sha256(log).hexdigest(),
            junit_sha256=hashlib.sha256(xml).hexdigest(),
        )
        if prefix == "vf001":
            result.update(head_recorded_in_log=log.decode().splitlines()[0][5:])
        else:
            result.update(
                head_sha=meta["head_sha"],
                duration_seconds=round(meta["duration_seconds"], 1),
            )
        assert row == result
        for suffix, command, rc, data in [
            ("", " ".join(meta["command"]), fail, log),
            ("-junit", "captured artifact: JUnit XML", 0, xml),
        ]:
            obj = dict(
                label="tdd-" + key + suffix,
                command=command,
                exit_code=rc,
                sha256=hashlib.sha256(data).hexdigest(),
                output=data.decode(),
            )
            expected.append(
                (json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n").encode()
            )
    assert vf_lines == b"".join(expected[:4])
    assert marker_lines == b"".join(expected[4:])
    assert vf["RED"]["head_recorded_in_log"].startswith("9099f7b6")
    assert marker["GREEN_REPEAT"]["head_sha"].startswith("9a385487")


def test_probe_inventory(tool: Any, probes: dict[str, bytes]) -> None:
    for name in probes:
        with pytest.raises(ValueError):
            tool.marker_probes({k: v for k, v in probes.items() if k != name})
    with pytest.raises(ValueError):
        tool.marker_probes(probes | {"extra.log": b""})


@pytest.mark.parametrize(
    "field,value",
    [
        ("head_sha", "0" * 40),
        ("exit_code", False),
        ("exit_code", 1),
        ("command", ["pytest"]),
        ("duration_seconds", -1),
        ("duration_seconds", True),
        ("duration_seconds", float("inf")),
        ("counts", dict(errors=False, tests=1, failures=0, skipped=0)),
        ("watchdog_error", "timeout"),
    ],
)
def test_probe_meta(
    tool: Any, probes: dict[str, bytes], field: str, value: Any
) -> None:
    key = "marker-targeted-green.json"
    probes[key] = encode(json.loads(probes[key]) | {field: value})
    with pytest.raises(ValueError):
        tool.marker_probes(probes)


@pytest.mark.parametrize(
    "key,old,new",
    [
        ("vf001-probe-red.log", b"InvalidURL", b"other"),
        ("vf001-probe-red.log", b"9099f7b6", b"63a0a939"),
        ("vf001-probe-green.log", b"inject500", b"other"),
        ("marker-targeted-final.log", b"9a385487", b"2d6d2370"),
        ("marker-targeted-green.xml", b"test_backup", b"test_other"),
        ("marker-targeted.xml", b"failure", b"skipped"),
        ("marker-targeted.json", b"{", b'{"exit_code":1,'),
    ],
)
def test_probe_content(
    tool: Any, probes: dict[str, bytes], key: str, old: bytes, new: bytes
) -> None:
    assert old in probes[key]
    probes[key] = probes[key].replace(old, new)
    with pytest.raises(ValueError):
        tool.marker_probes(probes)


def test_swapped_green_runs(tool: Any, probes: dict[str, bytes]) -> None:
    for ext in (".log", ".xml", ".json"):
        a, b = "marker-targeted-green" + ext, "marker-targeted-final" + ext
        probes[a], probes[b] = probes[b], probes[a]
    with pytest.raises(ValueError):
        tool.marker_probes(probes)


def test_same_case_different_run(tool: Any, probes: dict[str, bytes]) -> None:
    probes["marker-targeted-green.xml"] = probes["marker-targeted-final.xml"]
    with pytest.raises(ValueError):
        tool.marker_probes(probes)


@pytest.mark.parametrize(
    "field,value",
    [
        ("started_at", "2026-10-11T07:02:49"),
        ("finished_at", None),
        ("duration_seconds", 1.0),
        ("duration_seconds", 10**400),
    ],
)
def test_probe_window(
    tool: Any, probes: dict[str, bytes], field: str, value: Any
) -> None:
    name = "marker-targeted-green.json"
    probes[name] = encode(json.loads(probes[name]) | {field: value})
    with pytest.raises(ValueError):
        tool.marker_probes(probes)


def test_all_probe_substitutions(tool: Any, probes: dict[str, bytes]) -> None:
    """Every other run's capture of the same kind must be distinguishable."""
    reference = tool.marker_probes(probes)
    assert tool.marker_probes(dict(reversed(probes.items()))) == reference
    for target in probes:
        for source in probes:
            if target != source and Path(target).suffix == Path(source).suffix:
                with pytest.raises(ValueError):
                    tool.marker_probes(probes | {target: probes[source]})


def test_all_red_swaps(tool: Any, red_rows: list[dict[str, Any]]) -> None:
    for i in range(len(red_rows)):
        for j in range(i):
            rows = red_rows.copy()
            rows[i], rows[j] = rows[j], rows[i]
            with pytest.raises(ValueError):
                tool.red_groups(rows)


def test_consistent_skip_is_not_a_pass(tool: Any, probes: dict[str, bytes]) -> None:
    from xml.etree import ElementTree

    for key in ("marker-targeted-green", "marker-targeted-final", "vf001-probe-green"):
        root = ElementTree.fromstring(probes[key + ".xml"])
        suite = next(root.iter("testsuite"))
        suite.set("skipped", "1")
        ElementTree.SubElement(next(suite.iter("testcase")), "skipped")
        meta = json.loads(probes[key + ".json"])
        meta["counts"]["skipped"] = 1
        with pytest.raises(ValueError):
            tool.marker_probes(
                probes
                | {
                    key + ".xml": ElementTree.tostring(root),
                    key + ".json": encode(meta),
                }
            )


def test_probe_decoding(tool: Any, probes: dict[str, bytes]) -> None:
    for key in probes:
        with pytest.raises(ValueError):
            tool.marker_probes(probes | {key: b"\xff" + probes[key]})


@pytest.mark.parametrize(
    "ext,mutant",
    [
        (".xml", b'<?xml version="1.0" encoding="unknown-charset"?><testsuites/>'),
        (".json", b"[" * 12000 + b"]" * 12000),
        (
            ".log",
            b"HEAD 2d6d2370fa1495bd2b23770665696e59cd548e01\nCOMMAND "
            + b"[" * 12000
            + b"]" * 12000,
        ),
    ],
)
def test_probe_malformed_capture(
    tool: Any, probes: dict[str, bytes], ext: str, mutant: bytes
) -> None:
    with pytest.raises(ValueError):
        tool.marker_probes(probes | {"marker-targeted-green" + ext: mutant})


def test_probe_unexpected_field(tool: Any, probes: dict[str, bytes]) -> None:
    key = "marker-targeted-green.json"
    with pytest.raises(ValueError):
        tool.marker_probes(
            probes | {key: encode(json.loads(probes[key]) | {"unexpected": 1})}
        )


def test_backup_oracle(tool: Any) -> None:
    import base64

    data = b"PGDMP tenant-a evt-del"
    blob = json.dumps(
        {
            "key": "ocor-poc-backup-enc",
            "chunks": ["vault:v1:" + base64.b64encode(data).decode()],
        }
    ).encode()
    expected = (
        blob,
        {
            "bytes": len(data),
            "plaintext_sha256": hashlib.sha256(data).hexdigest(),
            "ciphertext_sha256": hashlib.sha256(blob).hexdigest(),
        },
        {},
    )
    seen: list[tuple[Any, ...]] = []

    def oracle(*args: Any) -> None:
        seen.append(args)
        assert args == expected
        raise AssertionError("disguised plaintext rejected")

    green = tool.backup_oracle(oracle)
    assert seen == [expected]
    assert green == b"GREEN: disguised plaintext rejected\n"
    assert (
        hashlib.sha256(green).hexdigest()
        == "d2d9d9bc3c91d9ebcb8ac0234ef6446195a389c0f5b51976ba70942c67f6b6f1"
    )

    def accept(*args: Any) -> None:
        return None

    with pytest.raises(ValueError) as caught:
        tool.backup_oracle(accept)
    assert str(caught.value) == (
        "RED: lexical backup oracle accepted base64 plaintext disguised "
        "as vault:v1 chunk without authenticated decryption"
    )

    def broken(*args: Any) -> None:
        raise RuntimeError("driver")

    with pytest.raises(RuntimeError):
        tool.backup_oracle(broken)
    with pytest.raises(ValueError):
        tool.backup_oracle(None)


ASSURANCE19 = ROOT / "reports/assurance/OCOR-DEV-REM-0019-RCCAD"
REPAIR_LOG = "historical-marker-repair.log"
REPAIR_WIP = "historical-marker-repair-WIP.json"


@pytest.fixture(scope="module")
def marker19() -> dict[str, Any]:
    raw = (ASSURANCE19 / "OCOR-DEV-REM-0019.r1-marker.log").read_bytes()
    return {row["label"]: row for row in map(json.loads, raw.splitlines())}


@pytest.fixture
def repair(marker19: dict[str, Any]) -> dict[str, bytes]:
    return {
        "log": marker19[REPAIR_LOG]["output"].encode(),
        "wip": marker19[REPAIR_WIP]["output"].encode(),
        "assertion_map": (ASSURANCE19 / "assertion-map.json").read_bytes(),
    }


def replace_section(log: bytes, name: str, mutate: Any) -> bytes:
    lines = log.split(b"\n")
    starts = [i for i, line in enumerate(lines) if line.startswith(b"=== ")]
    for k, start in enumerate(starts):
        if lines[start].startswith(b"=== " + name.encode() + b" sha256 "):
            end = starts[k + 1] if k + 1 < len(starts) else len(lines)
            return b"\n".join(lines[:start] + mutate(lines[start:end]) + lines[end:])
    raise AssertionError(name)


def encode_section(name: str, value: Any) -> list[bytes]:
    content = encode(value)[:-1]
    header = (
        b"=== "
        + name.encode()
        + b" sha256 "
        + hashlib.sha256(content).hexdigest().encode()
        + b" ==="
    )
    return [header, *content.split(b"\n")]


def swap_sections(log: bytes, first: str, second: str) -> bytes:
    lines = log.split(b"\n")
    starts = [i for i, line in enumerate(lines) if line.startswith(b"=== ")]
    bounds = {}
    for k, start in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        bounds[lines[start].split(b" ")[1].decode()] = (start, end)
    a, b = bounds[first], bounds[second]
    assert a[0] < b[0]
    return b"\n".join(
        lines[: a[0]] + lines[b[0] : b[1]] + lines[a[1] : b[0]]
        + lines[a[0] : a[1]] + lines[b[1] :]
    )


def test_marker_repair(tool: Any, repair: dict[str, bytes]) -> None:
    record = json.loads((ASSURANCE19 / "OCOR-DEV-REM-0019.r1-marker.json").read_bytes())
    assert hashlib.sha256(repair["log"]).hexdigest() == (
        "06799e2525982e86e1399482543e91e4c6713e9f52f1eb4142390c72bb363932"
    )
    assert hashlib.sha256(repair["wip"]).hexdigest() == (
        "264d0d91d7979bbfb852a13a31585922ba552eb897ba4fbd73f45f8240e5607c"
    )
    entry, sections = tool.marker_repair(
        repair["log"], repair["wip"], repair["assertion_map"]
    )
    assert entry == record["tdd"]["BACKUP_CIPHERTEXT_MARKER"]
    assert len(sections) == 28
    artifacts = record["full_regression"]["artifacts"]
    anchored = 0
    for name, content in sections.items():
        key = "marker-" + name if name.startswith("targeted") else name
        if key in artifacts:
            assert artifacts[key] == hashlib.sha256(content).hexdigest()
            anchored += 1
    assert anchored == 9


@pytest.mark.parametrize(
    "fault",
    ["tampered", "duplicate", "missing", "swapped", "collected", "node_sets"],
)
def test_marker_repair_log_faults(
    tool: Any, repair: dict[str, bytes], fault: str
) -> None:
    log = repair["log"]
    if fault == "tampered":
        bad = replace_section(
            log, "targeted.log", lambda block: block[:-1] + [block[-1] + b"X"]
        )
    elif fault == "duplicate":
        bad = replace_section(log, "gates-marker-wip.json", lambda block: block + block)
    elif fault == "missing":
        bad = replace_section(log, "collection-identity.json", lambda block: [])
    elif fault == "swapped":
        bad = swap_sections(log, "targeted-green.json", "targeted-final.log")
    elif fault == "collected":
        bad = replace_section(
            log,
            "collection-identity.json",
            lambda block: encode_section(
                "collection-identity.json",
                {"current_count": 391, "node_sets_identical": True, "previous_count": 390},
            ),
        )
    else:
        bad = replace_section(
            log,
            "collection-identity.json",
            lambda block: encode_section(
                "collection-identity.json",
                {"current_count": 390, "node_sets_identical": False, "previous_count": 390},
            ),
        )
    with pytest.raises(ValueError):
        tool.marker_repair(bad, repair["wip"], repair["assertion_map"])


@pytest.mark.parametrize(
    "field,value",
    [
        ("sha256", "0" * 64),
        ("test_functions", 73),
        ("collected_cases", 389),
        ("path", "reports/other.json"),
        ("authorized_replaced_assertions", 1),
        ("other_assertions", "CHANGED"),
        ("collected_cases", True),
    ],
)
def test_marker_repair_wip_faults(
    tool: Any, repair: dict[str, bytes], field: str, value: Any
) -> None:
    wip = json.loads(repair["wip"])
    wip["assertion_correspondence"][field] = value
    with pytest.raises(ValueError):
        tool.marker_repair(repair["log"], encode(wip), repair["assertion_map"])


def test_marker_repair_wip_shape(tool: Any, repair: dict[str, bytes]) -> None:
    extra = json.loads(repair["wip"])
    extra["assertion_correspondence"]["extra"] = 1
    missing = json.loads(repair["wip"])
    del missing["assertion_correspondence"]["collected_cases"]
    for wip in (extra, missing):
        with pytest.raises(ValueError):
            tool.marker_repair(repair["log"], encode(wip), repair["assertion_map"])


@pytest.mark.parametrize(
    "mutate",
    [
        lambda m: m.__setitem__("test_functions", 71),
        lambda m: m["tests"].__setitem__("test_admission_branches_of_the_posture", 5),
        lambda m: m["tests"]["test_backup_seals_an_encrypted_signed_immutable_recovery_point"][
            "removed_assertions"
        ].pop(),
        lambda m: m.__setitem__(
            "authorized_assertion_change", "REM-0019-BACKUP-CIPHERTEXT-MARKER, option 1"
        ),
    ],
)
def test_marker_repair_assertion_map_faults(
    tool: Any, repair: dict[str, bytes], mutate: Any
) -> None:
    changed = json.loads(repair["assertion_map"])
    mutate(changed)
    with pytest.raises(ValueError):
        tool.marker_repair(repair["log"], repair["wip"], encode(changed))


ORDERS = (
    "order-collection",
    "order-reverse",
    "order-seed-190001",
    "order-seed-190002",
    "order-seed-190003",
)
HELM = "test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness"


@pytest.fixture(scope="module")
def order_xmls(archive: dict[str, Any]) -> list[bytes]:
    return [archive[label + "-junit"]["output"].encode() for label in ORDERS]


def test_module_case_times(
    tool: Any, order_xmls: list[bytes]
) -> None:
    times = tool.module_case_times(order_xmls)
    expected: dict[str, list[float]] = {}
    for xml in order_xmls:
        for case in ET.fromstring(xml).iter("testcase"):
            expected.setdefault(case.get("name"), []).append(float(case.get("time")))
    assert times == {k: sum(v) / len(v) for k, v in expected.items()}
    assert len(times) == 390
    assert times[HELM] == pytest.approx(594.8246)
    for bad in ([], [b"<testsuites/>"], [order_xmls[0], b"\xff"]):
        with pytest.raises(ValueError):
            tool.module_case_times(bad)


def test_module_alignment(
    tool: Any, archive: dict[str, Any], order_xmls: list[bytes]
) -> None:
    done: list[bytes] = []
    for index, label in enumerate(ORDERS):
        nodes = archive[label + "-order"]["output"].splitlines()
        times = tool.module_case_times(done) if done else {}
        alignment = tool.module_alignment(nodes, times, 123.0)
        archived = json.loads(archive[label + "-alignment"]["output"])
        # The archived prediction also averaged captures of other directories,
        # which are not archived; the position is the reproducible part.
        assert alignment["helm_case_position"] == archived["helm_case_position"]
        assert alignment["target_seconds_after_tick"] == archived[
            "target_seconds_after_tick"
        ]
        predicted = alignment["predicted_helm_case_start_offset_seconds"]
        assert alignment["delay_seconds"] == round((550 - (123.0 + 20 + predicted)) % 900, 1)
        if times:
            assert alignment["prediction_source"] == archived["prediction_source"]
            assert predicted == round(
                sum(
                    times[n.split("::", 1)[1]]
                    for n in nodes[: alignment["helm_case_position"]]
                )
                + 8,
                1,
            )
        else:
            assert alignment["prediction_source"] == (
                "first run: 1440 s observed in the 0049 stability runs"
            )
            assert predicted == 1440.0
        done.append(order_xmls[index])


def test_module_alignment_faults(
    tool: Any, archive: dict[str, Any], order_xmls: list[bytes]
) -> None:
    nodes = archive["order-collection-order"]["output"].splitlines()
    times = tool.module_case_times(order_xmls)
    helm = next(n for n in nodes if HELM in n)
    for bad_nodes in (
        [],
        [nodes[0].split("::")[0]],
        [n for n in nodes if HELM not in n],
        nodes + [helm],
    ):
        with pytest.raises(ValueError):
            tool.module_alignment(bad_nodes, times, 0.0)
    for bad_times in (
        {k: v for k, v in times.items() if k != nodes[0].split("::", 1)[1]},
        times | {nodes[0].split("::", 1)[1]: float("nan")},
        times | {nodes[0].split("::", 1)[1]: -1.0},
        times | {nodes[0].split("::", 1)[1]: True},
    ):
        with pytest.raises(ValueError):
            tool.module_alignment(nodes, bad_times, 0.0)
    with pytest.raises(ValueError):
        tool.module_alignment(nodes, times, float("inf"))


def test_resource_residue(tool: Any, archive: dict[str, Any]) -> None:
    before = json.loads(archive["campaign-full-resources-before.json"]["output"])
    after = json.loads(archive["campaign-session-resources-after.json"]["output"])
    assert set(before) == {"containers", "networks", "volumes"}
    assert tool.resource_residue(before, after) == {
        "containers": [],
        "networks": [],
        "volumes": [],
    }
    assert tool.resource_residue(
        {"containers": ["a", "a"], "networks": [], "volumes": []},
        {"containers": ["b", "a"], "networks": [], "volumes": []},
    ) == {"containers": ["b"], "networks": [], "volumes": []}
    for bad_before, bad_after in (
        ({"containers": []}, {"networks": []}),
        ({"containers": ["a"]}, {"containers": [1]}),
        ({"containers": ["a"]}, {"containers": [""]}),
        ({"containers": "a"}, {"containers": []}),
    ):
        with pytest.raises(ValueError):
            tool.resource_residue(bad_before, bad_after)


def test_module_progress(tool: Any, archive: dict[str, Any]) -> None:
    lines = archive["campaign-modules.progress"]["output"].encode().splitlines(True)
    assert len(lines) == 5
    for line in lines:
        row = json.loads(line)
        ok, rendered = tool.module_progress(
            row["label"], row["exit"], row["counts"], row["duration_seconds"], row["residue"]
        )
        assert ok is True and row["ok"] is True
        assert rendered == line
    row = json.loads(lines[0])
    for counts, residue in (
        (row["counts"] | {"tests": 389}, row["residue"]),
        (row["counts"] | {"skipped": 1}, row["residue"]),
        (row["counts"] | {"failures": 1}, row["residue"]),
        (row["counts"], {"containers": ["c"], "networks": [], "volumes": []}),
    ):
        ok, _ = tool.module_progress("x", 0, counts, 1.0, residue)
        assert ok is False
    assert tool.module_progress("x", 1, row["counts"], 1.0, row["residue"])[0] is False
    for args in (
        ("", 0, row["counts"], 1.0, row["residue"]),
        ("x", True, row["counts"], 1.0, row["residue"]),
        ("x", 0, row["counts"] | {"extra": 0}, 1.0, row["residue"]),
        ("x", 0, row["counts"], float("nan"), row["residue"]),
        ("x", 0, row["counts"], -1.0, row["residue"]),
    ):
        with pytest.raises(ValueError):
            tool.module_progress(*args)
    assert tool.modules_done([]) == b"PASS\n"
    assert (
        tool.modules_done(["order-seed-190002", "order-seed-190003"])
        == b"FAILED order-seed-190002 order-seed-190003\n"
    )
    with pytest.raises(ValueError):
        tool.modules_done([""])


def test_run_limit(tool: Any) -> None:
    assert tool.run_limit("full") == 4500
    assert tool.run_limit("iso-001") == 900
    for label in ("order-collection", "probe-x", "focused-y", "reports"):
        assert tool.run_limit(label) == 2700
    with pytest.raises(ValueError):
        tool.run_limit("")


def test_run_command(tool: Any, archive: dict[str, Any]) -> None:
    meta = json.loads(archive["full-metadata"]["output"])
    out = meta["command"][14].split("=", 1)[1].rsplit("/", 1)[0]
    assert tool.run_command("full", None, out) == meta["command"]
    order = archive["order-collection-order"]["output"].splitlines()
    ordered = tool.run_command("order-collection", order, out)
    assert ordered[:14] == meta["command"][:14]
    assert ordered[14].endswith("/bt-order-collection")
    assert ordered[15].endswith("/order-collection.xml")
    assert ordered[16:] == order
    probe = tool.run_command("probe-x", None, out)
    assert probe[:10] == meta["command"][:10]
    assert probe[10:12] == ["-p", "inject500"]
    assert tool.run_command("reports", None, out)[16:] == [
        "reports/tests/test_generate_contracts_reference_resolution.py",
        "reports/tests/test_language_migration_benchmark_harness.py",
        "reports/tests/test_backlog_generator_reality_parity.py",
        "reports/tests/test_runtime_evidence_validator.py",
        "reports/tests/test_evidence_input_drift.py",
    ]
    focused = tool.run_command("focused-x", None, out)
    assert focused[16] == "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
    assert focused[17] == "-k"
    for args in (("", None, out), ("x/y", None, out), ("x", [""], out), ("x", None, "")):
        with pytest.raises(ValueError):
            tool.run_command(*args)


def test_run_result(tool: Any, archive: dict[str, Any]) -> None:
    meta = json.loads(archive["full-metadata"]["output"])
    xml = archive["full-junit"]["output"].encode()
    fields = (
        meta["command"],
        meta["started_at"],
        meta["finished_at"],
        meta["duration_seconds"],
        meta["exit_code"],
        meta["watchdog_error"],
        meta["head_sha"],
    )
    rendered = tool.run_result(*fields, xml)
    result = json.loads(rendered)
    assert rendered == encode(result)
    for key in ("command", "counts", "duration_seconds", "exit_code", "finished_at", "head_sha", "started_at", "watchdog_error"):
        assert result[key] == meta[key]
    assert "counts" not in json.loads(tool.run_result(*fields, None))
    for index, value in (
        (3, float("nan")),
        (3, -1.0),
        (4, True),
        (6, "abc"),
        (1, ""),
    ):
        changed = list(fields)
        changed[index] = value
        with pytest.raises(ValueError):
            tool.run_result(*changed, xml)
    with pytest.raises(ValueError):
        tool.run_result(*fields, b"<testsuites/>")


RAW = PAIR.with_suffix(".log")


def _raw_row(label: str, **changes: Any) -> dict[str, Any]:
    output = changes.pop("output", "x")
    row: dict[str, Any] = {
        "label": label,
        "command": "cmd",
        "exit_code": 0,
        "sha256": hashlib.sha256(output.encode()).hexdigest(),
        "output": output,
    }
    row.update(changes)
    return row


def test_raw_document(tool: Any, archive: dict[str, Any]) -> None:
    raw = RAW.read_bytes()
    rows = list(archive.values())
    assert tool.raw_document(rows) == raw
    assert tool.raw_document(rows[:3]) == b"\n".join(raw.splitlines()[:3]) + b"\n"
    row = _raw_row("a")
    assert tool.raw_document([row]) == (
        json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()
    surrogate = {
        "label": "a",
        "command": "c",
        "exit_code": 0,
        "sha256": hashlib.sha256(b"x").hexdigest(),
        "output": "\ud800",
    }
    for bad in (
        [],
        [_raw_row("a"), _raw_row("a")],
        [_raw_row("a", sha256="0" * 64)],
        [{"label": "a", "command": "c", "exit_code": 0, "sha256": "0" * 64}],
        [_raw_row("a", extra=1)],
        [_raw_row("")],
        [_raw_row("a", exit_code=True)],
        [_raw_row("a", exit_code=0.0)],
        [_raw_row("a", command="")],
        [_raw_row("a", sha256="A" * 64)],
        [surrogate],
    ):
        with pytest.raises(ValueError):
            tool.raw_document(bad)


def test_raw_entries(tool: Any, archive: dict[str, Any]) -> None:
    raw = RAW.read_bytes()
    rows = tool.raw_entries(raw)
    assert rows == list(archive.values())
    assert len(rows) == 622
    assert tool.raw_document(rows) == raw
    assert hashlib.sha256(raw).hexdigest() == json.loads(PAIR.read_bytes())[
        "raw_output_sha256"
    ]
    duplicate = b'{"label":"a","label":"b","command":"c","exit_code":0,"sha256":"'
    for bad in (
        b"",
        b"\n",
        raw.rstrip(b"\n"),
        b" " + raw,
        raw.replace(b'"exit_code": 0', b'"exit_code": 0.0', 1),
        b"\xff\n",
        (json.dumps(archive["full"], indent=2) + "\n").encode(),
        duplicate + b"0" * 64 + b'","output":"x"}\n',
    ):
        with pytest.raises(ValueError):
            tool.raw_entries(bad)


def test_raw_entry(tool: Any, archive: dict[str, Any]) -> None:
    clean = [r for r in archive.values() if "postgresql://ocor:" not in r["output"]]
    assert len(clean) == 619
    for row in clean[:5] + clean[-5:]:
        assert (
            tool.raw_entry(
                row["label"], row["command"], row["exit_code"], row["output"].encode(), {}
            )
            == row
        )
    dirty = next(r for r in archive.values() if "postgresql://ocor:" in r["output"])
    changed = tool.raw_entry(
        dirty["label"], dirty["command"], dirty["exit_code"], dirty["output"].encode(), {}
    )
    assert changed["output"] != dirty["output"]
    assert "<redacted:dsn-password>" in changed["output"]
    assert changed["sha256"] == hashlib.sha256(changed["output"].encode()).hexdigest()
    for args in (
        ("", "c", 0, b"x", {}),
        ("a", "", 0, b"x", {}),
        ("a", "c", True, b"x", {}),
        ("a", "c", 0, "x", {}),
    ):
        with pytest.raises(ValueError):
            tool.raw_entry(*args)


def test_redact(tool: Any) -> None:
    data = b"token s3cr3t and s3cr3t, dsn postgresql://ocor:pw@127.0.0.1:55433/ocor"
    assert tool.redact(data, {"TOKEN": "s3cr3t"}) == (
        b"token <redacted:TOKEN> and <redacted:TOKEN>, "
        b"dsn postgresql://ocor:<redacted:dsn-password>@127.0.0.1:55433/ocor",
        {"TOKEN": 2},
    )
    assert tool.redact("café".encode(), {"A": "café"}) == (b"<redacted:A>", {"A": 1})
    assert tool.redact(b"abcdefghij", {"A": "abcdefgh", "B": "abcdefghij"}) == (
        b"<redacted:B>",
        {"B": 1},
    )
    assert tool.redact(b"none", {}) == (b"none", {})
    for bad_data, bad_secrets in (
        (b"caf\xe9", {}),
        (bytearray(b"x"), {}),
        (b"x", {"": "a"}),
        (b"x", {"A": ""}),
        (b"x", {"A": 1}),
        (b"x", {"A": "aa", "B": "aa"}),
        (b"x", ["A"]),
    ):
        with pytest.raises(ValueError):
            tool.redact(bad_data, bad_secrets)


def test_requirement_results(tool: Any, archive: dict[str, Any]) -> None:
    sealed = json.loads((G4 / "OCOR-DEV-0049.json").read_bytes())
    marker = json.loads(PAIR.read_bytes())
    per: dict[str, int] = {}
    for label in ORDERS:
        root = ET.fromstring(archive[label + "-junit"]["output"].encode())
        for case in root.iter("testcase"):
            name = case.get("name", "").split("[", 1)[0]
            per[name] = per.get(name, 0) + 1
    before = json.dumps(sealed["requirement_results"], sort_keys=True)
    result = tool.requirement_results(sealed["requirement_results"], per)
    assert result == marker["requirement_results"]
    assert sum(r["result"]["passed"] for r in result) == 1950
    assert json.dumps(sealed["requirement_results"], sort_keys=True) == before
    first = sealed["requirement_results"][0]
    name = first["command"].rsplit("(", 1)[1].rstrip(")")
    for bad in (
        {k: v for k, v in per.items() if k != name},
        per | {name: 0},
        per | {name: True},
        per | {name: 1.0},
    ):
        with pytest.raises(ValueError):
            tool.requirement_results(sealed["requirement_results"], bad)
    for bad_sealed in ([], [first, first], [{**first, "command": "no name"}]):
        with pytest.raises(ValueError):
            tool.requirement_results(bad_sealed, per)


REM0 = ROOT / "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json"
REM_MARKER = (
    ROOT / "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.r1-marker.json"
)
SEALED = G4 / "OCOR-DEV-0049.json"
OLD_REQ = G4 / "OCOR-DEV-0049.requalified-rem0019.json"
MANIFEST = G4 / "MANIFEST.json"
TEST_PATH = "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
COMMAND = {"label": "module", "exit_code": 0, "status": "PASS"}


def common(tool: Any) -> dict[str, Any]:
    pair = json.loads(PAIR.read_bytes())
    cycle0 = json.loads(REM0.read_bytes())
    fields = {
        key: pair[key]
        for key in (
            "change_set",
            "claims",
            "commit",
            "created_at",
            "environment",
            "full_regression",
            "independent_verification",
            "raw_output_format",
            "roles",
        )
    }
    fields["inputs_tree_definition"] = cycle0["inputs_tree_definition"]
    fields["raw_output_redactions"] = cycle0["raw_output_redactions"]
    return tool.record_common(PAIR.with_suffix(".log").read_bytes(), **fields)  # type: ignore[no-any-return]


def test_record_common(tool: Any) -> None:
    pair = json.loads(PAIR.read_bytes())
    raw = PAIR.with_suffix(".log").read_bytes()
    result = common(tool)
    assert set(result) == set(tool.COMMON_FIELDS)
    assert result["schema_version"] == "1.0"
    assert result["raw_output_sha256"] == pair["raw_output_sha256"]
    assert result["raw_output_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["claims"] == pair["claims"]
    cycle0 = json.loads(REM0.read_bytes())
    assert result["raw_output_redactions"] == dict(
        sorted(cycle0["raw_output_redactions"].items())
    )
    fields = dict(result)
    del fields["schema_version"], fields["raw_output_sha256"]
    for key, value in (
        ("commit", "A" * 40),
        ("created_at", ""),
        ("created_at", 1),
        ("claims", {"E1": True}),
        ("claims", {"E1": 1.0}),
        ("claims", {}),
        ("roles", {"x": 1}),
        ("raw_output_redactions", {"X": -1}),
        ("raw_output_redactions", {"X": True}),
        ("environment", []),
        ("change_set", "x"),
    ):
        with pytest.raises(ValueError):
            tool.record_common(raw, **(fields | {key: value}))
    with pytest.raises(ValueError):
        tool.record_common("raw", **fields)


def test_marker_requalified_record(tool: Any) -> None:
    pair = json.loads(PAIR.read_bytes())
    sealed_bytes = SEALED.read_bytes()
    sealed = json.loads(sealed_bytes)
    old_bytes = OLD_REQ.read_bytes()
    old = json.loads(old_bytes)
    repair = {"repair_cycle": 1, "fix": {"VF-001": "x"}}
    marker_residual = ["a", "b", "c", "d", "e", "f"]
    record = tool.marker_requalified_record(
        common(tool),
        sealed=sealed_bytes,
        sealed_path="reports/evidence/G4/OCOR-DEV-0049.json",
        sealed_base="df444af855e884d7783612b302e008b90105fe13",
        sealed_go="OCOR-DEV-0049-b14e4bf",
        old_requalification=old_bytes,
        old_requalification_path=(
            "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json"
        ),
        repair=repair,
        test_path=TEST_PATH,
        inputs=pair["inputs"],
        module_commands=[COMMAND],
        isolated_command={"label": "isolated-runs", "exit_code": 0, "status": "PASS"},
        assertion_command={"label": "assertion-identity", "exit_code": 0, "status": "PASS"},
        full_command={"label": "full-runtime", "exit_code": 0, "status": "PASS"},
        gate_commands=[{"label": "gate-ruff", "exit_code": 0, "status": "PASS"}],
        requirement_results=pair["requirement_results"],
        prior_attempts=[{"label": "attempt"}],
        residual_risks=marker_residual,
        rollback_procedure_verified=pair["rollback_procedure_verified"],
        reproducible_check=pair["reproducible_check"],
    )
    assert record["record_id"] == pair["record_id"]
    assert record["task_id"] == "OCOR-DEV-0049"
    assert record["status"] == "CANDIDATE_AWAITING_INDEPENDENT_VERIFICATION"
    assert record["result"] == "PASS"
    assert record["repair_cycle"] == 1
    assert record["repair"] == repair
    expected = (
        "reports/evidence/G4/OCOR-DEV-0049.json@sha256:"
        + hashlib.sha256(sealed_bytes).hexdigest()
        + " (sigillato in df444af855e884d7783612b302e008b90105fe13, "
        "GO OCOR-DEV-0049-b14e4bf; nessun record_id); "
        "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json@sha256:"
        + hashlib.sha256(old_bytes).hexdigest()
        + f" ({old['record_id']}, candidato del ciclo 0 non sigillato, NO_GO)"
    )
    assert record["supersedes"] == expected
    requalification = record["requalification"]
    assert requalification["previous_inputs"] == sealed["inputs"]
    assert requalification["changed_inputs"] == pair["requalification"]["changed_inputs"]
    assert requalification["changed_inputs"] == [TEST_PATH]
    assert record["inputs"] == pair["inputs"]
    assert record["residual_risks"] == sealed["residual_risks"] + marker_residual[:5]
    assert record["not_claimed"] == sealed["not_claimed"]
    assert record["requirement_results"] == pair["requirement_results"]
    assert record["commands"] == [
        COMMAND,
        {"label": "isolated-runs", "exit_code": 0, "status": "PASS"},
        {"label": "assertion-identity", "exit_code": 0, "status": "PASS"},
        {"label": "full-runtime", "exit_code": 0, "status": "PASS"},
        {"label": "gate-ruff", "exit_code": 0, "status": "PASS"},
    ]
    assert pair["requalification"]["changed_inputs"] == [TEST_PATH]
    args = dict(
        sealed=sealed_bytes,
        sealed_path="reports/evidence/G4/OCOR-DEV-0049.json",
        sealed_base="df444af855e884d7783612b302e008b90105fe13",
        sealed_go="OCOR-DEV-0049-b14e4bf",
        old_requalification=old_bytes,
        old_requalification_path=(
            "reports/evidence/G4/OCOR-DEV-0049.requalified-rem0019.json"
        ),
        repair=repair,
        test_path=TEST_PATH,
        inputs=pair["inputs"],
        module_commands=[COMMAND],
        isolated_command={"label": "isolated-runs", "exit_code": 0, "status": "PASS"},
        assertion_command={"label": "assertion-identity", "exit_code": 0, "status": "PASS"},
        full_command={"label": "full-runtime", "exit_code": 0, "status": "PASS"},
        gate_commands=[{"label": "gate-ruff", "exit_code": 0, "status": "PASS"}],
        requirement_results=pair["requirement_results"],
        prior_attempts=[],
        residual_risks=marker_residual,
        rollback_procedure_verified=pair["rollback_procedure_verified"],
        reproducible_check=pair["reproducible_check"],
    )
    other = "ocor-runtime/tests/tasks/test_ocor_dev_0050.py"
    unchanged = dict(pair["inputs"])
    unchanged[TEST_PATH] = sealed["inputs"][TEST_PATH]
    for bad in (
        {"sealed": b"{}"},
        {"sealed": sealed_bytes.replace(b'"inputs"', b'"inputz"', 1)},
        {"old_requalification": (json.dumps({k: v for k, v in old.items() if k != "record_id"}, indent=2, sort_keys=True) + "\n").encode()},
        {"test_path": "/" + TEST_PATH},
        {"inputs": unchanged},
        {"inputs": pair["inputs"] | {other: "0" * 64}},
        {"inputs": pair["inputs"] | {TEST_PATH: "Z" * 64}},
        {"inputs": pair["inputs"] | {"inputs_tree": "0" * 40}},
        {"inputs": pair["inputs"] | {"inputs_tree": "Z" * 40}},
        {"module_commands": [{"label": "module", "exit_code": 1, "status": "PASS"}]},
        {"gate_commands": [{"label": "gate", "exit_code": 0, "status": "FAIL"}]},
        {"requirement_results": [{**pair["requirement_results"][0], "result": {"passed": 0, "failed": 1, "skipped": 0, "not_executed": 0}}]},
        {"requirement_results": [{**pair["requirement_results"][0], "status": "FAIL"}]},
        {"residual_risks": ["a"]},
        {"repair": {"repair_cycle": 0}},
        {"repair": {"fix": {}}},
    ):
        with pytest.raises(ValueError):
            tool.marker_requalified_record(common(tool), **(args | bad))


def test_marker_rem_record(tool: Any) -> None:
    old_bytes = REM0.read_bytes()
    old = json.loads(old_bytes)
    marker = json.loads(REM_MARKER.read_bytes())
    pair = json.loads(PAIR.read_bytes())
    groups = [{"group": "ready-alone"}]
    vf001 = {"probe": "p"}
    marker_tdd = {"method": "m"}
    args = dict(
        old_rem=old_bytes,
        repair={"repair_cycle": 1, "fix": {"VF-001": "x"}},
        red_groups=groups,
        vf001=vf001,
        marker_tdd=marker_tdd,
        design=marker["design"],
        independence=marker["independence"],
        test_path=TEST_PATH,
        test_sha256=pair["inputs"][TEST_PATH],
        inputs_tree=pair["inputs"]["inputs_tree"],
        module_commands=[COMMAND],
        isolated_command={"label": "isolated-runs", "exit_code": 0, "status": "PASS"},
        assertion_command={"label": "assertion-identity", "exit_code": 0, "status": "PASS"},
        full_command={"label": "full-runtime", "exit_code": 0, "status": "PASS"},
        gate_commands=[{"label": "gate-ruff", "exit_code": 0, "status": "PASS"}],
        requalifications=[{"task_id": "OCOR-DEV-0050", "record_id": "r"}],
        normative_interpretation="new reading",
        residual_risks=["r1", "r2"],
        findings_scope=marker["findings_scope"],
        rollback_procedure_verified=marker["rollback_procedure_verified"],
        reproducible_check=marker["reproducible_check"],
    )
    record = tool.marker_rem_record(common(tool), **args)
    assert record["record_id"] == marker["record_id"]
    assert record["task_id"] == "OCOR-DEV-REM-0019"
    assert record["status"] == "CANDIDATE_AWAITING_INDEPENDENT_VERIFICATION"
    assert record["result"] == "PASS"
    assert record["supersedes"].startswith(
        "reports/assurance/OCOR-DEV-REM-0019-RCCAD/OCOR-DEV-REM-0019.json@sha256:"
        + hashlib.sha256(old_bytes).hexdigest()
        + f" ({old['record_id']}, candidato del ciclo 0 non sigillato, NO_GO)"
    )
    assert record["origin_finding"] == old["origin_finding"] == marker["origin_finding"]
    assert record["inputs"] == marker["inputs"] == {
        TEST_PATH: pair["inputs"][TEST_PATH],
        "inputs_tree": pair["inputs"]["inputs_tree"],
    }
    assert record["tdd"]["RED"] == {**old["tdd"]["RED"], "groups": groups}
    assert record["tdd"]["GREEN"].startswith("le dipendenze sono coperte")
    assert record["tdd"]["VF-001"] == vf001
    assert record["tdd"]["BACKUP-CIPHERTEXT-MARKER"] == marker_tdd
    assert record["normative_interpretations"] == (
        old["normative_interpretations"] + ["new reading"]
    )
    assert record["residual_risks"] == ["r1", "r2"]
    assert record["commands"] == [
        COMMAND,
        {"label": "isolated-runs", "exit_code": 0, "status": "PASS"},
        {"label": "assertion-identity", "exit_code": 0, "status": "PASS"},
        {"label": "full-runtime", "exit_code": 0, "status": "PASS"},
        {"label": "gate-ruff", "exit_code": 0, "status": "PASS"},
    ]
    for bad in (
        {"old_rem": b"{}"},
        {"old_rem": (json.dumps({k: v for k, v in old.items() if k != "record_id"}, indent=2, sort_keys=True) + "\n").encode()},
        {"old_rem": (json.dumps({k: v for k, v in old.items() if k != "origin_finding"}, indent=2, sort_keys=True) + "\n").encode()},
        {"old_rem": (json.dumps({k: v for k, v in old.items() if k != "tdd"}, indent=2, sort_keys=True) + "\n").encode()},
        {"test_path": ""},
        {"test_sha256": "0" * 63},
        {"inputs_tree": "0" * 39},
        {"module_commands": [{"label": "module", "exit_code": 0, "status": "FAIL"}]},
        {"normative_interpretation": ""},
        {"residual_risks": "r"},
        {"residual_risks": [1]},
    ):
        with pytest.raises(ValueError):
            tool.marker_rem_record(common(tool), **(args | bad))


def test_redirect_manifest(tool: Any) -> None:
    manifest = json.loads(MANIFEST.read_bytes())
    data, raw = PAIR.read_bytes(), PAIR.with_suffix(".log").read_bytes()
    artifact = next(a for a in manifest["artifacts"] if a["path"] == PAIR.name)
    raw_entry = next(
        a for a in manifest["artifacts"] if a["path"] == PAIR.with_suffix(".log").name
    )
    result = next(
        r for r in manifest["requirement_results"] if r["task_id"] == "OCOR-DEV-0049"
    ) | {
        "evidence_path": PAIR.name,
        "raw_output_path": PAIR.with_suffix(".log").name,
    }
    decoy = {"path": "other.json", "sha256": "0" * 64, "task_id": "OCOR-DEV-9999"}
    other = {
        **result,
        "task_id": "OCOR-DEV-9999",
        "evidence_path": "keep.json",
        "raw_output_path": "keep.log",
    }
    small = {
        key: manifest[key]
        for key in ("schema_version", "gate", "created_at")
    } | {"artifacts": [decoy, artifact, raw_entry], "requirement_results": [result, other]}
    assert tool.redirect_manifest(
        small, json_name=PAIR.name, json_data=data, raw_data=raw
    ) == small
    mutated = json.loads(json.dumps(small))
    mutated["artifacts"][1].update(path="old.json", sha256="1" * 64)
    mutated["artifacts"][2].update(path="old.log", sha256="2" * 64)
    mutated["requirement_results"][0].update(
        evidence_path="old.json", raw_output_path="old.log"
    )
    assert tool.redirect_manifest(
        mutated, json_name=PAIR.name, json_data=data, raw_data=raw
    ) == small
    with pytest.raises(ValueError):
        tool.redirect_manifest(manifest, json_name=PAIR.name, json_data=data, raw_data=raw)
    for bad in (
        {"json_name": "sub/" + PAIR.name},
        {"json_name": PAIR.name.replace(".json", ".txt")},
        {"json_data": "x"},
        {"raw_data": "x"},
    ):
        with pytest.raises(ValueError):
            tool.redirect_manifest(small, **(dict(json_name=PAIR.name, json_data=data, raw_data=raw) | bad))
    for broken in (
        {**small, "artifacts": [*small["artifacts"], artifact]},
        {**small, "artifacts": [decoy, artifact]},
        {**small, "artifacts": [decoy, {**artifact, "sha256": "0" * 63}, raw_entry]},
        {**small, "artifacts": [decoy, {k: v for k, v in artifact.items() if k != "task_id"}, raw_entry]},
        {**small, "artifacts": [decoy, artifact, {k: v for k, v in raw_entry.items() if k != "sha256"}]},
        {**small, "artifacts": [{**decoy, "task_id": 1}, artifact, raw_entry]},
        {**small, "requirement_results": [other]},
        {**small, "requirement_results": [{k: v for k, v in result.items() if k != "task_id"}]},
        {k: v for k, v in small.items() if k != "artifacts"},
    ):
        with pytest.raises(ValueError):
            tool.redirect_manifest(broken, json_name=PAIR.name, json_data=data, raw_data=raw)


def test_full_regression(tool: Any, archive: dict[str, Any]) -> None:
    expected = json.loads(PAIR.read_bytes())["full_regression"]
    artifacts = {
        label: archive[label]["output"].encode() for label in expected["artifacts"]
    }
    assert {
        label: hashlib.sha256(data).hexdigest() for label, data in artifacts.items()
    } == expected["artifacts"]
    reports_logs = {
        row["label"]: archive["reports-" + row["label"]]["output"].encode()
        for row in expected["reports_acceptance"]["results"]
    }
    args = dict(
        metadata_raw=archive["full-metadata"]["output"].encode(),
        attempt_raw=archive["full-attempt-result"]["output"].encode(),
        full_log=archive["full"]["output"].encode(),
        junit_xml=archive["full-junit"]["output"].encode(),
        artifacts=artifacts,
        reports_raw=archive["assurance-qualification-reports.json"]["output"].encode(),
        reports_logs=reports_logs,
    )
    block = tool.full_regression(**args)
    assert block == expected
    assert block["command"]["raw_sha256"] == archive["full"]["sha256"]
    assert block["command"]["junit_sha256"] == archive["full-junit"]["sha256"]
    assert block["command"]["metadata_sha256"] == archive["full-metadata"]["sha256"]
    metadata = json.loads(args["metadata_raw"])
    attempt = json.loads(args["attempt_raw"])
    reports = json.loads(args["reports_raw"])
    xml = args["junit_xml"]
    cut = xml.index(b"</testcase>")
    failure = xml[:cut] + b"<failure/>" + xml[cut:]
    first = reports["results"][0]["label"]
    for bad in (
        {"metadata_raw": b"{}"},
        {"metadata_raw": b"not json"},
        {"metadata_raw": encode(metadata | {"exit_code": 1})},
        {"metadata_raw": encode(metadata | {"command": "x"})},
        {"metadata_raw": encode(metadata | {"head_sha": "z" * 40})},
        {"metadata_raw": encode(metadata | {"started_at": "2026-10-13T15:20:12"})},
        {"metadata_raw": encode(metadata | {"duration_seconds": float("nan")})},
        {"attempt_raw": encode(attempt | {"head_sha": "0" * 40})},
        {"attempt_raw": encode(attempt | {"union": {**attempt["union"], "executed": 1}})},
        {"attempt_raw": encode(attempt | {"union": {**attempt["union"], "missing": ["x"]}})},
        {"attempt_raw": encode(attempt | {"resources": {**attempt["resources"], "status": "FAIL"}})},
        {"attempt_raw": encode(attempt | {"resources": {**attempt["resources"], "new_resources": {**attempt["resources"]["new_resources"], "volumes": ["v"]}}})},
        {"attempt_raw": encode(attempt | {"valid_attempt": "attempt-0"})},
        {"junit_xml": b"<testsuite tests='1'></testsuite>"},
        {"junit_xml": failure},
        {"artifacts": {}},
        {"artifacts": {"": b"x"}},
        {"artifacts": {"label": "text"}},
        {"reports_raw": encode(reports | {"status": "FAIL"})},
        {"reports_raw": encode(reports | {"head_sha": "z" * 40})},
        {"reports_raw": encode(reports | {"results": []})},
        {"reports_raw": encode(reports | {"results": [{**reports["results"][0], "exit_code": 1}]})},
        {"reports_logs": {}},
        {"reports_logs": {k: v for k, v in reports_logs.items() if k != first}},
        {"reports_logs": reports_logs | {first: b"x"}},
        {"full_log": ""},
        {"full_log": "x"},
        {"junit_xml": "x"},
    ):
        with pytest.raises(ValueError):
            tool.full_regression(**(args | bad))


def test_attempt_descriptors(tool: Any) -> None:
    fixed = [
        {
            "label": "attempt1-order-reverse",
            "order": "order-reverse",
            "repair_cycle": 0,
            "status": "FAIL_INFRASTRUCTURE",
            "diagnosis": "containerd terminated",
            "extras": [["containerd-journal", "journal.txt", "containerd lines"]],
        }
    ]
    diagnosis = {
        "order": "order-seed-190002",
        "status": "FAIL_INFRASTRUCTURE",
        "diagnosis": "fuseki OOM kill",
        "extras": [["kernel-oom", "oom.txt", "kernel lines"]],
    }
    entries = [
        "attempt2-a.json",
        "attempt2-a.diagnosis.json",
        "attempt2-a-residue.json",
        "attempt2-b-alignment.json",
    ]
    assert tool.attempt_descriptors(
        fixed, entries, {"attempt2-a": diagnosis}
    ) == [
        fixed[0],
        {
            "label": "attempt2-a",
            "order": "order-seed-190002",
            "repair_cycle": 1,
            "status": "FAIL_INFRASTRUCTURE",
            "diagnosis": "fuseki OOM kill",
            "extras": [["kernel-oom", "oom.txt", "kernel lines"]],
        },
    ]
    assert tool.attempt_descriptors(
        [fixed[0]], ["attempt2-a-residue.json"], {}
    ) == [fixed[0]]
    for bad in (
        {"fixed": []},
        {"fixed": [{**fixed[0], "repair_cycle": True}]},
        {"fixed": [{**fixed[0], "extras": [["k", "n"]]}]},
        {"fixed": [{**fixed[0], "extras": [["", "n", "w"]]}]},
        {"fixed": [{**fixed[0], "label": ""}]},
        {"fixed": [{**fixed[0], "extra": []}]},
        {"marker_entries": ["attempt2-c.json"]},
        {"marker_entries": [1]},
        {"marker_entries": ["attempt2-a.txt"]},
        {"diagnoses": {"attempt2-a": {**diagnosis, "status": ""}}},
        {"diagnoses": {"attempt2-a": {**diagnosis, "unexpected": 1}}},
        {"fixed": [fixed[0], fixed[0]]},
    ):
        args = dict(
            fixed=fixed, marker_entries=entries, diagnoses={"attempt2-a": diagnosis}
        )
        with pytest.raises(ValueError):
            tool.attempt_descriptors(**(args | bad))


def test_attempts_projection(tool: Any) -> None:
    result = {
        "command": ["pytest", "-q", "module.py"],
        "exit_code": 1,
        "duration_seconds": 12.34,
        "watchdog_error": "halted",
    }
    junit = (
        b"<testsuite tests='2' failures='1' errors='0' skipped='1'>"
        b"<testcase name='a'><failure/></testcase>"
        b"<testcase name='b'><skipped/></testcase>"
        b"</testsuite>"
    )
    log, extra = b"line sekret\n", b"journal\n"
    descriptor = {
        "label": "attempt1-order-reverse",
        "order": "order-reverse",
        "repair_cycle": 0,
        "status": "FAIL_INFRASTRUCTURE",
        "diagnosis": "containerd terminated",
        "extras": [["containerd-journal", "journal.txt", "containerd lines"]],
    }
    captures = {
        "attempt1-order-reverse": {
            "result": encode(result),
            "junit": junit,
            "log": log,
            "journal.txt": extra,
        }
    }
    secrets = {"token": "sekret"}
    assert tool.attempts_projection([descriptor], captures, secrets) == [
        {
            "label": "attempt1-order-reverse",
            "order": "order-reverse",
            "repair_cycle": 0,
            "status": "FAIL_INFRASTRUCTURE",
            "exit_code": 1,
            "result": {"passed": 0, "failed": 1, "skipped": 1, "not_executed": 0},
            "duration_seconds": 12.3,
            "watchdog_error": "halted",
            "failing_cases": ["a"],
            "diagnosis": "containerd terminated",
            "raw_sha256": tool.raw_entry(
                "attempt1-order-reverse",
                "non-qualifying attempt: pytest -q module.py",
                1,
                log,
                secrets,
            )["sha256"],
            "junit_sha256": tool.raw_entry(
                "attempt1-order-reverse-junit",
                "captured artifact: JUnit XML of the non-qualifying attempt",
                0,
                junit,
                secrets,
            )["sha256"],
            "containerd_journal_sha256": tool.raw_entry(
                "attempt1-order-reverse-containerd-journal",
                "captured artifact: containerd lines",
                0,
                extra,
                secrets,
            )["sha256"],
        }
    ]
    bare = tool.attempts_projection(
        [{**descriptor, "extras": []}],
        {"attempt1-order-reverse": {"result": encode(result), "log": b"x"}},
        {},
    )
    assert bare[0]["result"] == {} and bare[0]["failing_cases"] == []
    assert "junit_sha256" not in bare[0]
    for bad in (
        {"descriptors": []},
        {"descriptors": [descriptor, descriptor]},
        {"captures": {}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result)}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result), "log": "x"}}},
        {"captures": {"attempt1-order-reverse": {"result": b"{}", "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result | {"exit_code": True}), "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result | {"command": []}), "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result | {"duration_seconds": float("nan")}), "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result | {"duration_seconds": -1}), "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result | {"watchdog_error": 1}), "log": b"x"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result), "log": b"x", "junit": b"<testsuite/>"}}},
        {"captures": {"attempt1-order-reverse": {"result": encode(result), "log": b"x"}}},
        {"secrets": {"token": ""}},
    ):
        args = dict(descriptors=[descriptor], captures=captures, secrets=secrets)
        with pytest.raises(ValueError):
            tool.attempts_projection(**(args | bad))


GATE_ROLE = (
    "staging component precheck; final-head gate acceptance is separately "
    "hash-bound in verify_request.qualification_acceptance"
)


def test_gate_commands(tool: Any) -> None:
    logs = {
        "gate-inputs.log": b"inputs: 8/8\n",
        "gate-ruff.log": b"All checks passed!\n",
        "gate-plan.log": b"PASS\n",
    }
    gates = [
        {
            "label": "inputs",
            "command": "sha256sum -c inputs/normative/SHA256SUMS",
            "exit_code": 0,
            "log": "gate-inputs.log",
        },
        {
            "label": "ruff",
            "command": "ruff check .",
            "exit_code": 0,
            "log": "gate-ruff.log",
            "note": "ruff 0.13.1",
        },
        {
            "label": "plan",
            "command": "scripts/validate_ocor_development_plan.py",
            "exit_code": 0,
            "log": "gate-plan.log",
        },
    ]
    assert tool.gate_commands(gates, logs) == [
        {
            "label": "gate-inputs",
            "command": "sha256sum -c inputs/normative/SHA256SUMS",
            "exit_code": 0,
            "raw_sha256": hashlib.sha256(b"inputs: 8/8\n").hexdigest(),
            "status": "PASS",
            "qualification_role": GATE_ROLE,
        },
        {
            "label": "gate-ruff",
            "command": "ruff check .",
            "exit_code": 0,
            "raw_sha256": hashlib.sha256(b"All checks passed!\n").hexdigest(),
            "status": "PASS",
            "qualification_role": GATE_ROLE,
            "note": "ruff 0.13.1",
        },
        {
            "label": "gate-plan",
            "command": "scripts/validate_ocor_development_plan.py",
            "exit_code": 0,
            "raw_sha256": hashlib.sha256(b"PASS\n").hexdigest(),
            "status": "PASS",
            "qualification_role": GATE_ROLE,
        },
    ]
    for bad in (
        {"gates": []},
        {"gates": "x"},
        {"gates": [gates[0], gates[0]]},
        {"gates": [{**gates[0], "exit_code": 1}]},
        {"gates": [{**gates[0], "exit_code": True}]},
        {"gates": [{**gates[0], "label": ""}]},
        {"gates": [{**gates[0], "command": ""}]},
        {"gates": [{**gates[0], "log": ""}]},
        {"gates": [{**gates[0], "extra": 1}]},
        {"gates": [{**gates[0], "note": ""}]},
        {"gates": [{**gates[0], "note": 1}]},
        {"gates": [1]},
        {"logs": {**logs, "gate-inputs.log": "text"}},
        {"logs": {k: v for k, v in logs.items() if k != "gate-plan.log"}},
        {"logs": logs | {"gate-extra.log": b"x"}},
    ):
        with pytest.raises(ValueError):
            tool.gate_commands(**(dict(gates=gates, logs=logs) | bad))


PREPARATION_STEPS = ("presync", "reset", "bootstrap-ci", "sync", "health")


def test_full_preparation(tool: Any) -> None:
    steps = {
        name: {
            "command": ["scripts/prepare.py", name],
            "exit_code": 0,
            "log": f"{name}\n".encode(),
        }
        for name in reversed(PREPARATION_STEPS)
    }
    environment = encode(
        {"containers": [{"name": "postgresql", "running": True, "restarts": 0}]}
    )
    assert tool.full_preparation(steps, environment) == {
        "preparation": [
            {
                "label": name,
                "command": f"scripts/prepare.py {name}",
                "exit_code": 0,
                "raw_sha256": hashlib.sha256(f"{name}\n".encode()).hexdigest(),
            }
            for name in PREPARATION_STEPS
        ],
        "environment": json.loads(environment),
        "environment_sha256": hashlib.sha256(environment).hexdigest(),
    }
    first = steps["presync"]
    for bad in (
        {"steps": {}},
        {"steps": {k: v for k, v in steps.items() if k != "health"}},
        {"steps": steps | {"extra": first}},
        {"steps": steps | {"presync": {**first, "exit_code": 1}}},
        {"steps": steps | {"presync": {**first, "exit_code": True}}},
        {"steps": steps | {"presync": {**first, "command": []}}},
        {"steps": steps | {"presync": {**first, "command": ["x", 1]}}},
        {"steps": steps | {"presync": {**first, "log": "text"}}},
        {"steps": steps | {"presync": {**first, "extra": 1}}},
        {"steps": steps | {"presync": 1}},
        {"environment_raw": "text"},
        {"environment_raw": b"[]"},
        {"environment_raw": b"not json"},
        {"environment_raw": b'{"x": NaN}'},
    ):
        with pytest.raises(ValueError):
            tool.full_preparation(
                **(dict(steps=steps, environment_raw=environment) | bad)
            )


def test_artifact_capture(tool: Any) -> None:
    artifacts = {
        "full.json": b'{"status": "PASS"}\n',
        "full-worker-result.json": b"token s3cr3t\n",
    }
    secrets = {"token": "s3cr3t"}
    assert tool.artifact_capture(artifacts, secrets) == {
        name: tool.raw_entry(
            f"full-artifact-{name}", f"captured artifact: {name}", 0, data, secrets
        )["sha256"]
        for name, data in artifacts.items()
    }
    assert tool.artifact_capture(artifacts, secrets)["full-worker-result.json"] == (
        hashlib.sha256(b"token <redacted:token>\n").hexdigest()
    )
    for bad in (
        {"artifacts": {}},
        {"artifacts": "x"},
        {"artifacts": {"": b"x"}},
        {"artifacts": {"label": "text"}},
        {"artifacts": {"label": None}},
        {"secrets": {"token": ""}},
    ):
        with pytest.raises(ValueError):
            tool.artifact_capture(**(dict(artifacts=artifacts, secrets=secrets) | bad))


def test_reports_attempt_capture(tool: Any) -> None:
    artifacts = {
        "qualification-reports-pytest.log": b"one failure\n",
        "qualification-reports.json": b'{"status": "FAIL"}\n',
        "diagnosis.json": b'{"cause": "stack"}\n',
        "qualification-reports.xml": b"<testsuite/>\n",
    }
    failing = {"qualification-reports-pytest.log", "qualification-reports.json", "diagnosis.json"}
    secrets = {"token": "s3cr3t"}
    rows = tool.reports_attempt_capture(artifacts, failing, secrets)
    assert [row["label"] for row in rows] == [
        f"reports-attempt1-{name}" for name in sorted(artifacts)
    ]
    assert [row["exit_code"] for row in rows] == [
        1 if name in failing else 0 for name in sorted(artifacts)
    ]
    assert [row["command"] for row in rows] == [
        f"non-qualifying reports environment attempt: {name}"
        for name in sorted(artifacts)
    ]
    assert [row["sha256"] for row in rows] == [
        hashlib.sha256(artifacts[name]).hexdigest() for name in sorted(artifacts)
    ]
    for bad in (
        {"artifacts": {}},
        {"artifacts": "x"},
        {"artifacts": {"": b"x"}},
        {"artifacts": {"label": "text"}},
        {"failing": "qualification-reports.json"},
        {"failing": {"unknown"}},
        {"failing": {1}},
        {"secrets": {"token": ""}},
    ):
        with pytest.raises(ValueError):
            tool.reports_attempt_capture(
                **(dict(artifacts=artifacts, failing=failing, secrets=secrets) | bad)
            )


def test_toolchain_check(tool: Any) -> None:
    assert (
        tool.toolchain_check(
            [
                {"id": "helm", "version_match": True, "digest_match": True},
                {"id": "kind", "version_match": True, "digest_match": True},
            ]
        )
        is None
    )
    for bad in (
        [],
        "x",
        [1],
        [{}],
        [{"version_match": True}],
        [{"digest_match": True}],
        [{"version_match": False, "digest_match": True}],
        [{"version_match": True, "digest_match": False}],
        [{"version_match": 1, "digest_match": True}],
        [{"version_match": True, "digest_match": "true"}],
    ):
        with pytest.raises(ValueError):
            tool.toolchain_check(bad)


def test_gate_result(tool: Any) -> None:
    row = tool.gate_result(
        "inputs", ["sha256sum", "-c", "inputs/normative/SHA256SUMS"], 0, "gate-a-inputs.log"
    )
    assert row == {
        "label": "inputs",
        "command": "sha256sum -c inputs/normative/SHA256SUMS",
        "exit_code": 0,
        "log": "gate-a-inputs.log",
    }
    assert tool.gate_result("plan", ["python", "plan.py"], 1, "plan.log", "a note") == {
        "label": "plan",
        "command": "python plan.py",
        "exit_code": 1,
        "log": "plan.log",
        "note": "a note",
    }
    good = dict(label="inputs", command=["git"], exit_code=0, log="gate.log")
    for bad in (
        {"label": ""},
        {"label": None},
        {"command": []},
        {"command": "git"},
        {"command": ["git", ""]},
        {"command": [1]},
        {"exit_code": True},
        {"exit_code": "0"},
        {"log": ""},
        {"log": None},
        {"note": ""},
    ):
        with pytest.raises(ValueError):
            tool.gate_result(**(good | bad))


def test_gates_document(tool: Any) -> None:
    rows = [
        tool.gate_result("inputs", ["sha256sum", "-c", "inputs/normative/SHA256SUMS"], 0, "gate-a-inputs.log"),
        tool.gate_result("ruff", ["ruff", "check", "."], 0, "gate-a-ruff.log", "locked ruff"),
    ]
    porcelain = " M reports/verify_report.json\n"
    document = tool.gates_document(HEAD, TASK, rows, porcelain, "")
    assert document == encode(
        {
            "head_sha": HEAD,
            "base_sha": TASK,
            "gates": rows,
            "porcelain_before_restore": porcelain,
            "porcelain_after_restore": "",
        }
    )
    assert json.loads(tool.gates_document(HEAD, TASK, rows, "", ""))["gates"] == rows
    good = dict(head=HEAD, base=TASK, gates=rows, porcelain_before="", porcelain_after="")
    for bad in (
        {"head": "A" * 40},
        {"head": ""},
        {"base": "b" * 39},
        {"gates": []},
        {"gates": "x"},
        {"gates": [rows[0], rows[0]]},
        {"gates": [{**rows[0], "extra": 1}]},
        {"gates": [{k: v for k, v in rows[0].items() if k != "log"}]},
        {"gates": [{**rows[0], "exit_code": True}]},
        {"gates": [{**rows[0], "command": ""}]},
        {"gates": [{**rows[0], "note": ""}]},
        {"porcelain_before": None},
        {"porcelain_after": 1},
    ):
        with pytest.raises(ValueError):
            tool.gates_document(**(good | bad))


def test_generated_reports(tool: Any) -> None:
    changed = [
        "reports/tests/c5_openapi_validation_results.json",
        "reports/tests/openapi_31_validation_results.json",
    ]
    assert tool.generated_reports(changed) == {
        "qualification-generated-c5_openapi_validation_results.json": changed[0],
        "qualification-generated-openapi_31_validation_results.json": changed[1],
    }
    assert tool.generated_reports([]) == {}
    for bad in (
        "x",
        [1],
        [""],
        ["reports/other/result.json"],
        ["reports/tests/"],
        ["reports/tests/../result.json"],
        ["reports/tests/result.txt"],
        ["reports/tests/result.json", "reports/tests/result.json"],
    ):
        with pytest.raises(ValueError):
            tool.generated_reports(bad)


def test_case_identity(tool: Any) -> None:
    assert tool.case_identity(
        "ocor-runtime/tests/tasks/test_x.py::TestA::test_b"
    ) == ("tests.tasks.test_x.TestA", "test_b")
    assert tool.case_identity("tests/acceptance_ev/test_ev.py::test_ev") == (
        "tests.acceptance_ev.test_ev",
        "test_ev",
    )
    for bad in ("", "no-separator", "x.txt::t", "a.py::", "a.py::b::", 3, None, ["a.py::b"]):
        with pytest.raises(ValueError):
            tool.case_identity(bad)


def test_junit_identities(tool: Any) -> None:
    xml = (
        b'<testsuites><testsuite tests="2" failures="0" errors="0" skipped="0">'
        b'<testcase classname="a.B" name="test_x"/>'
        b'<testcase classname="a.C" name="test_y"/></testsuite></testsuites>'
    )
    assert tool.junit_identities(xml) == [("a.B", "test_x"), ("a.C", "test_y")]
    for bad in (
        b"<testsuites>",
        b'<testsuite tests="1" failures="0" errors="0" skipped="0">'
        b'<testcase name="test_x"/></testsuite>',
        b'<testsuite tests="1" failures="0" errors="0" skipped="0">'
        b'<testcase classname="a.B"/></testsuite>',
        "<testsuites/>",
    ):
        with pytest.raises(ValueError):
            tool.junit_identities(bad)


def test_collection_union(tool: Any, archive: dict[str, Any]) -> None:
    nodes = json.loads(archive["campaign-full-collected.json"]["output"])
    xml = archive["full-junit"]["output"].encode()
    assert len(nodes) == 2224
    assert tool.collection_union(nodes, xml) == {
        "collected": 2224,
        "executed": 2224,
        "missing": [],
        "unexpected": [],
        "duplicated": [],
        "exact": True,
    }
    absent = tool.collection_union([*nodes, "tests/xxx/test_absent.py::test_absent"], xml)
    assert absent["exact"] is False and absent["collected"] == 2225
    assert absent["missing"] == [["tests.xxx.test_absent", "test_absent"]]
    short = tool.collection_union(nodes[:-1], xml)
    assert short["exact"] is False and short["collected"] == 2223
    assert short["unexpected"] == [list(tool.case_identity(nodes[-1]))]
    repeated = tool.collection_union([*nodes, nodes[0]], xml)
    assert repeated["exact"] is False and repeated["collected"] == 2225
    assert repeated["duplicated"] == [list(tool.case_identity(nodes[0]))]
    replaced = tool.collection_union(
        [*nodes[:-1], "tests/xxx/test_zzz.py::test_not_there"], xml
    )
    assert replaced["exact"] is False
    assert replaced["missing"] == [["tests.xxx.test_zzz", "test_not_there"]]
    assert replaced["unexpected"] == [list(tool.case_identity(nodes[-1]))]
    for bad in ([], [1], [""], "node", [*nodes, ""]):
        with pytest.raises(ValueError):
            tool.collection_union(bad, xml)


@pytest.mark.parametrize(
    ("preexisting", "fail_at", "interrupt", "exception"),
    [
        (False, "create", False, "RuntimeError"),
        (False, "create", True, "InterruptedSetup"),
        (False, "attach", True, "InterruptedSetup"),
        (False, "image", False, "RuntimeError"),
        (False, "namespace", False, "RuntimeError"),
        (False, "helm", False, "RuntimeError"),
        (False, None, False, None),
        (True, None, False, None),
    ],
)
def test_fixture_lifecycle_cases(
    tool: Any, preexisting: bool, fail_at: str | None, interrupt: bool, exception: str | None
) -> None:
    outcome = tool.fixture_lifecycle(preexisting, fail_at, interrupt)
    assert outcome["preexisting"] is preexisting
    assert outcome["stage"] == fail_at
    assert outcome["exception"] == exception
    assert outcome["cluster_present"] is preexisting
    assert outcome["volume_present"] is preexisting
    assert outcome["cluster_delete_issued"] is (not preexisting)
    if not preexisting:
        assert outcome["attachment_present"] is False
    assert tool.fixture_cleanup_ok(outcome) is True


def test_fixture_lifecycle_preexisting_cluster_skips_creation(tool: Any) -> None:
    outcome = tool.fixture_lifecycle(True, "create")
    assert outcome["exception"] is None
    assert outcome["cluster_present"] is True
    assert outcome["cluster_delete_issued"] is False
    assert tool.fixture_cleanup_ok(outcome) is True


def test_fixture_lifecycle_rejects_invalid_inputs(tool: Any) -> None:
    for args in (
        (1,),
        ("no",),
        (None,),
        (False, "bogus"),
        (False, 3),
        (False, None, True),
        (False, "helm", 1),
        (False, "helm", "yes"),
    ):
        with pytest.raises(ValueError):
            tool.fixture_lifecycle(*args)


def test_fixture_cleanup_ok_rejects_invalid_outcomes(tool: Any) -> None:
    good = tool.fixture_lifecycle(False, "helm")
    assert tool.fixture_cleanup_ok(good) is True
    leaked = dict(good, cluster_present=True)
    assert tool.fixture_cleanup_ok(leaked) is False
    attached = dict(good, attachment_present=True)
    assert tool.fixture_cleanup_ok(attached) is False
    for bad in (
        None,
        {},
        dict(good, preexisting=1),
        dict(good, cluster_present="yes"),
        dict(good, volume_present=None),
        dict(good, attachment_present=0),
        {k: v for k, v in good.items() if k != "preexisting"},
    ):
        with pytest.raises(ValueError):
            tool.fixture_cleanup_ok(bad)


def test_clean_clone_branch_ok(tool: Any) -> None:
    branch = "governed/ocor-dev-rem-0019-evidence-stage"
    assert tool.clean_clone_branch_ok(branch, branch) is True
    assert tool.clean_clone_branch_ok(branch, "governed/other") is False
    assert tool.clean_clone_branch_ok(branch, "") is False
    assert tool.clean_clone_branch_ok(branch, branch + "\n") is False
    for bad in (
        ("", branch),
        (None, branch),
        (branch, None),
        (branch, 3),
        (branch, ["governed/x"]),
        (3, branch),
    ):
        with pytest.raises(ValueError):
            tool.clean_clone_branch_ok(*bad)


def test_absent_node(tool: Any) -> None:
    node = "a" * 64
    assert tool.absent_node(node, 1, "[]\n", "Error: No such object: " + node) is True
    assert tool.absent_node(node, 1, "[]", "error: no such container: " + node) is True
    assert tool.absent_node(node, 0, "[]", "Error: No such object: " + node) is False
    assert tool.absent_node(node, 1, "", "Error: No such object: " + node) is False
    assert tool.absent_node(node, 1, "[]", "Error: No such object: " + "b" * 64) is False
    assert tool.absent_node(node, 1, "[]", "Cannot connect to the Docker daemon") is False
    for bad in (
        (None, 1, "[]", ""),
        (node, True, "[]", ""),
        (node, 1, None, ""),
        (node, 1, "[]", 3),
        ("", 1, "[]", ""),
    ):
        with pytest.raises(ValueError):
            tool.absent_node(*bad)


def test_destroy_event_kind(tool: Any) -> None:
    node = "a" * 64
    owned = {
        "Type": "container",
        "Action": "destroy",
        "timeNano": 1,
        "Actor": {
            "ID": node,
            "Attributes": {"name": "ocor-poc-control-plane", "io.x-k8s.kind.cluster": "ocor-poc"},
        },
    }
    assert tool.destroy_event_kind(owned, node) == "OWNED_DESTROY"
    foreign = json.loads(json.dumps(owned))
    foreign["Actor"]["ID"] = "b" * 64
    assert tool.destroy_event_kind(foreign, node) == "IGNORED"
    unowned = json.loads(json.dumps(owned))
    unowned["Actor"]["Attributes"]["io.x-k8s.kind.cluster"] = "other"
    assert tool.destroy_event_kind(unowned, node) == "IGNORED"
    unnamed = json.loads(json.dumps(owned))
    unnamed["Actor"]["Attributes"]["name"] = "other"
    assert tool.destroy_event_kind(unnamed, node) == "IGNORED"
    for action in ("oom", "restart"):
        event = json.loads(json.dumps(owned))
        event["Action"] = action
        assert tool.destroy_event_kind(event, node) == "OOM_OR_RESTART"
    assert tool.destroy_event_kind({"Type": "network"}, node) == "IGNORED"
    for bad in (
        ({"Type": 3}, node),
        (owned, None),
        ([], node),
        ({"Type": "container", "Action": "destroy", "Actor": []}, node),
        ({"Type": "container", "Action": "destroy", "Actor": {"ID": node, "Attributes": {"name": 3}}}, node),
    ):
        with pytest.raises(ValueError):
            tool.destroy_event_kind(*bad)


def test_runtime_check(tool: Any) -> None:
    healthy = {"restarts": 0, "active": "active", "pid": 111, "admitted": True}
    first = tool.runtime_check("a" * 64 + ":containerd", healthy, None)
    assert first["failure"] is None and first["recorded"] is True
    for changed in ({"restarts": 1}, {"active": "failed"}, {"active": "inactive"}, {"pid": 0}):
        after = dict(healthy)
        after.update(changed)
        row = tool.runtime_check("a" * 64 + ":containerd", after, None)
        assert row["failure"], (changed, row)
        assert row["recorded"] is False
    moved = dict(healthy)
    moved["pid"] = 222
    row = tool.runtime_check("a" * 64 + ":containerd", moved, dict(healthy))
    assert row["failure"] and row["recorded"] is False
    initializing = {"restarts": 0, "active": "inactive", "pid": 0, "admitted": False}
    row = tool.runtime_check("a" * 64 + ":kubelet", initializing, None)
    assert row["failure"] is None and row["recorded"] is False
    for bad in (
        (None, healthy, None),
        ("x:containerd", [], None),
        ("x:containerd", {"restarts": True, "active": "active", "pid": 1}, None),
        ("x:containerd", {"restarts": 0, "active": "active", "pid": "1"}, None),
        ("x:containerd", {"restarts": 0, "active": "active", "pid": 1, "admitted": "yes"}, None),
        ("x:containerd", healthy, {"pid": 1}),
    ):
        with pytest.raises(ValueError):
            tool.runtime_check(*bad)


def test_missing_identities(tool: Any) -> None:
    node_a, node_b = "a" * 64, "b" * 64
    empty_row: dict[str, Any] = {}
    assert tool.missing_identities({}, {}) == {"nodes": [], "identities": {}}
    history = {
        node_a + ":containerd": empty_row,
        node_a + ":kubelet": empty_row,
        node_b + ":containerd": empty_row,
    }
    current = {node_b + ":containerd": empty_row}
    assert tool.missing_identities(history, current) == {
        "nodes": [node_a],
        "identities": {node_a: [node_a + ":containerd", node_a + ":kubelet"]},
    }
    for bad in ((None, {}), ({}, None), ({3: empty_row}, {}), ({node_a + ":containerd": 3}, {})):
        with pytest.raises(ValueError):
            tool.missing_identities(*bad)


def test_observed_nodes_missing(tool: Any) -> None:
    node = "a" * 64
    snapshot: dict[str, Any] = {node + ":containerd": {}, node + ":kubelet": {}}
    assert tool.observed_nodes_missing(snapshot, {node: 1}, []) == []
    assert tool.observed_nodes_missing({node + ":containerd": {}}, {node: 1}, []) == [node]
    assert tool.observed_nodes_missing({}, {node: 1}, [{"node_id": node}]) == []
    assert tool.observed_nodes_missing({}, {node: 1}, [{"node_id": "b" * 64}]) == [node]
    for bad in (
        (None, {}, []),
        ({}, None, []),
        ({}, {}, None),
        ({}, {3: 1}, []),
        ({}, {}, [{"node_id": 3}]),
    ):
        with pytest.raises(ValueError):
            tool.observed_nodes_missing(*bad)


def test_command_record(tool: Any) -> None:
    log = b"boot failed\n"
    record = tool.command_record("bootstrap", ["python", "prepare.py"], 1, 12.5, log)
    assert record == {
        "command": ["python", "prepare.py"],
        "duration_seconds": 12.5,
        "exit_code": 1,
        "label": "bootstrap",
        "raw_sha256": hashlib.sha256(log).hexdigest(),
    }
    assert tool.command_record("reset", ["python"], 0, 0, b"")["raw_sha256"] == (
        hashlib.sha256(b"").hexdigest()
    )
    valid = dict(label="reset", command=["python"], exit_code=0, duration_seconds=0, log=b"")
    for bad in (
        {"label": ""},
        {"label": "a/b"},
        {"label": "."},
        {"label": None},
        {"command": []},
        {"command": "python"},
        {"command": [""]},
        {"command": [1]},
        {"exit_code": True},
        {"exit_code": 0.0},
        {"exit_code": "0"},
        {"duration_seconds": -1},
        {"duration_seconds": float("nan")},
        {"duration_seconds": float("inf")},
        {"duration_seconds": True},
        {"log": "text"},
        {"log": None},
    ):
        with pytest.raises(ValueError):
            tool.command_record(**(valid | bad))


def test_progress_stage(tool: Any) -> None:
    assert tool.progress_stage("bootstrap", 1234.5) == encode(
        {"stage": "bootstrap", "started_at": 1234.5}
    )
    assert tool.progress_stage("x", 0) == tool.progress_stage("x", 0)
    valid = dict(label="x", started_at=1.0)
    for bad in (
        {"label": ""},
        {"label": 1},
        {"started_at": -1},
        {"started_at": float("nan")},
        {"started_at": float("inf")},
        {"started_at": "1"},
        {"started_at": True},
    ):
        with pytest.raises(ValueError):
            tool.progress_stage(**(valid | bad))


def test_commands_document(tool: Any) -> None:
    first = tool.command_record("reset", ["python"], 0, 1.0, b"ok\n")
    failed = tool.command_record("bootstrap", ["python", "b.py"], 1, 2.5, b"no\n")
    assert tool.commands_document([], first) == encode([first])
    assert json.loads(tool.commands_document([first], failed)) == [first, failed]
    assert json.loads(tool.commands_document([first], failed))[0] == first
    valid = dict(records=[first], record=failed)
    for bad in (
        {"records": {}},
        {"records": [{}]},
        {"records": [dict(first, extra=1)]},
        {"records": [dict(first, exit_code=True)]},
        {"records": [dict(first, raw_sha256="0" * 63)]},
        {"record": {}},
        {"record": dict(failed, command="python")},
    ):
        with pytest.raises(ValueError):
            tool.commands_document(**(valid | bad))


def test_stage_failure(tool: Any) -> None:
    assert tool.stage_failure(tool.command_record("reset", ["python"], 0, 1.0, b"")) is None
    assert (
        tool.stage_failure(tool.command_record("bootstrap", ["python"], 2, 1.0, b""))
        == "bootstrap failed"
    )
    record = tool.command_record("x", ["p"], 0, 1.0, b"")
    for bad in ({}, [], {"label": "x"}, dict(record, exit_code=True)):
        with pytest.raises(ValueError):
            tool.stage_failure(bad)


def test_idempotency_cross_context(tool: Any) -> None:
    delivery = {"event_id": "event-a", "governed_context_digest": "urn:sha256:" + "a" * 64}
    other = {"event_id": "event-b", "governed_context_digest": "urn:sha256:" + "b" * 64}
    assert tool.idempotency_cross_context(None, [], [delivery], other["event_id"]) == {
        "delivered_gcs": [delivery["governed_context_digest"]],
        "publish_b_error": None,
        "quarantine_after_b": [],
        "tenant_b_event_dropped_silently": True,
    }
    for error in (None, "Error('boom')"):
        for reasons in ([], ["DUPLICATE"]):
            for delivered in ([], [delivery], [other]):
                expected = (
                    error is None
                    and not reasons
                    and all(row["event_id"] != other["event_id"] for row in delivered)
                )
                record = tool.idempotency_cross_context(
                    error, reasons, delivered, other["event_id"]
                )
                assert record["tenant_b_event_dropped_silently"] is expected
    assert (
        tool.idempotency_cross_context(None, [], [other], other["event_id"])[
            "tenant_b_event_dropped_silently"
        ]
        is False
    )
    assert tool.idempotency_cross_context(None, [], [delivery, other], other["event_id"])[
        "delivered_gcs"
    ] == [delivery["governed_context_digest"], other["governed_context_digest"]]
    valid = dict(
        publish_error=None, quarantine=[], deliveries=[delivery], tenant_b_event_id="event-b"
    )
    for bad in (
        {"publish_error": 1},
        {"publish_error": ""},
        {"quarantine": "DUPLICATE"},
        {"quarantine": [""]},
        {"quarantine": [1]},
        {"deliveries": {}},
        {"deliveries": [{}]},
        {"deliveries": [dict(delivery, extra=1)]},
        {"deliveries": [dict(delivery, event_id="")]},
        {"deliveries": [dict(delivery, governed_context_digest=1)]},
        {"tenant_b_event_id": ""},
        {"tenant_b_event_id": None},
    ):
        with pytest.raises(ValueError):
            tool.idempotency_cross_context(**(valid | bad))


def test_operations_cross_context(tool: Any) -> None:
    assert tool.operations_cross_context(
        "Error('requested 3 events, received 2')", ["event-a", "event-c"], 0
    ) == {
        "consume_3_error": "Error('requested 3 events, received 2')",
        "dead_letters": 0,
        "delivered_event_ids": ["event-a", "event-c"],
        "tenant_b_event_dropped_silently": True,
    }
    for error in (None, "Error('requested 3 events, received 2')", "Error('timeout')"):
        for dead in (0, 1):
            expected = error is not None and "received 2" in error and dead == 0
            record = tool.operations_cross_context(error, [], dead)
            assert record["tenant_b_event_dropped_silently"] is expected
    valid = dict(consume_error=None, delivered_event_ids=[], dead_letters=0)
    for bad in (
        {"consume_error": 1},
        {"consume_error": ""},
        {"delivered_event_ids": "event-a"},
        {"delivered_event_ids": [""]},
        {"delivered_event_ids": [1]},
        {"dead_letters": True},
        {"dead_letters": -1},
        {"dead_letters": 0.0},
        {"dead_letters": "0"},
    ):
        with pytest.raises(ValueError):
            tool.operations_cross_context(**(valid | bad))


def test_shared_aggregate_sequence(tool: Any) -> None:
    assert tool.shared_aggregate_sequence(
        ["DUPLICATE", "OUT_OF_ORDER"], "Error('OUT_OF_ORDER for aggregate')"
    ) == {
        "last_quarantine_reason": "OUT_OF_ORDER",
        "publish_tenant_b_seq1_error": "Error('OUT_OF_ORDER for aggregate')",
        "tenant_b_event_quarantined_by_tenant_a_sequence": True,
    }
    for error in (None, "Error('OUT_OF_ORDER for aggregate')", "Error('timeout')"):
        for reasons in ([], ["DUPLICATE"]):
            expected = error is not None and "OUT_OF_ORDER" in error
            record = tool.shared_aggregate_sequence(reasons, error)
            assert record["tenant_b_event_quarantined_by_tenant_a_sequence"] is expected
            assert record["last_quarantine_reason"] == (reasons[-1] if reasons else None)
    valid = dict(quarantine=[], publish_error=None)
    for bad in (
        {"quarantine": "DUPLICATE"},
        {"quarantine": [""]},
        {"quarantine": [1]},
        {"publish_error": 1},
        {"publish_error": ""},
    ):
        with pytest.raises(ValueError):
            tool.shared_aggregate_sequence(**(valid | bad))


def test_restart_replay(tool: Any) -> None:
    assert tool.restart_replay(None, 1, 1, 0) == {
        "duplicate_published": False,
        "publish_error": None,
        "records_on_topic": 1,
        "seen_keys_after_restart_before_replay": 0,
        "seen_keys_before_restart": 1,
    }
    for records in (0, 1, 2, 3):
        assert tool.restart_replay(None, records, 1, 0)["duplicate_published"] is (
            records > 1
        )
    valid = dict(
        publish_error=None,
        records_on_topic=1,
        seen_keys_before_restart=1,
        seen_keys_after_restart_before_replay=0,
    )
    for bad in (
        {"publish_error": 1},
        {"publish_error": ""},
        {"records_on_topic": True},
        {"records_on_topic": -1},
        {"records_on_topic": 1.0},
        {"seen_keys_before_restart": True},
        {"seen_keys_before_restart": -1},
        {"seen_keys_after_restart_before_replay": "0"},
    ):
        with pytest.raises(ValueError):
            tool.restart_replay(**(valid | bad))


def test_restart_stale_sequence(tool: Any) -> None:
    assert tool.restart_stale_sequence(None, [5, 4], "ACCEPTED") == {
        "control_same_instance": "ACCEPTED",
        "publish_error": None,
        "sequences_on_topic_in_offset_order": [5, 4],
        "stale_sequence_published": True,
    }
    for error in (None, "Error('OUT_OF_ORDER')"):
        record = tool.restart_stale_sequence(error, [5], None)
        assert record["stale_sequence_published"] is (error is None)
        assert record["control_same_instance"] is None
    valid = dict(publish_error=None, sequences_in_offset_order=[5], control_same_instance=None)
    for bad in (
        {"publish_error": 1},
        {"publish_error": ""},
        {"sequences_in_offset_order": "5"},
        {"sequences_in_offset_order": [True]},
        {"sequences_in_offset_order": [-1]},
        {"sequences_in_offset_order": [5.0]},
        {"control_same_instance": 1},
        {"control_same_instance": ""},
    ):
        with pytest.raises(ValueError):
            tool.restart_stale_sequence(**(valid | bad))


def test_concurrent_same_key(tool: Any) -> None:
    assert tool.concurrent_same_key([None, "DUPLICATE"], 1) == {
        "duplicate_published": False,
        "outcomes": [None, "DUPLICATE"],
        "records_on_topic": 1,
    }
    for records in (0, 1, 2):
        assert tool.concurrent_same_key([None, None], records)[
            "duplicate_published"
        ] is (records > 1)
    valid = dict(outcomes=[None, None], records_on_topic=1)
    for bad in (
        {"outcomes": "ok"},
        {"outcomes": [None]},
        {"outcomes": [None, None, None]},
        {"outcomes": [""]},
        {"outcomes": [1, None]},
        {"records_on_topic": True},
        {"records_on_topic": -1},
        {"records_on_topic": 1.0},
    ):
        with pytest.raises(ValueError):
            tool.concurrent_same_key(**(valid | bad))


def test_concurrent_sequences(tool: Any) -> None:
    assert tool.concurrent_sequences([None, None], [3, 5, 4], 5) == {
        "both_accepted": True,
        "last_sequence_after": 5,
        "outcomes": [None, None],
        "sequences_on_topic_in_offset_order": [3, 5, 4],
    }
    assert tool.concurrent_sequences([None, "OUT_OF_ORDER"], [], None) == {
        "both_accepted": False,
        "last_sequence_after": None,
        "outcomes": [None, "OUT_OF_ORDER"],
        "sequences_on_topic_in_offset_order": [],
    }
    valid = dict(outcomes=[None, None], sequences_in_offset_order=[], last_sequence_after=None)
    for bad in (
        {"outcomes": [None]},
        {"outcomes": [None, 1]},
        {"sequences_in_offset_order": [True]},
        {"sequences_in_offset_order": [-1]},
        {"last_sequence_after": True},
        {"last_sequence_after": -1},
    ):
        with pytest.raises(ValueError):
            tool.concurrent_sequences(**(valid | bad))


def test_quota_forced_interleaving(tool: Any) -> None:
    assert tool.quota_forced_interleaving(
        1, [None, "BACKPRESSURE_EXCEEDED"], 1, 2, {"tenant-a": 0}
    ) == {
        "final_counter": {"tenant-a": 0},
        "max_in_flight_counter_value": 2,
        "outcomes": [None, "BACKPRESSURE_EXCEEDED"],
        "quota": 1,
        "quota_exceeded": False,
        "records_on_topic": 1,
    }
    for records in (1, 2):
        for outcomes in ([None, None], [None, "BACKPRESSURE_EXCEEDED"]):
            expected = records > 1 and "BACKPRESSURE_EXCEEDED" not in outcomes
            assert tool.quota_forced_interleaving(
                1, outcomes, records, 2, {"tenant-a": 0}
            )["quota_exceeded"] is expected
    valid = dict(
        quota=1,
        outcomes=[None, None],
        records_on_topic=1,
        max_in_flight_counter_value=1,
        final_counter={"tenant-a": 0},
    )
    for bad in (
        {"quota": True},
        {"quota": 0},
        {"quota": -1},
        {"outcomes": [None, 1]},
        {"records_on_topic": True},
        {"records_on_topic": -1},
        {"max_in_flight_counter_value": True},
        {"max_in_flight_counter_value": -1},
        {"final_counter": []},
        {"final_counter": {"tenant-a": True}},
        {"final_counter": {"tenant-a": -1}},
    ):
        with pytest.raises(ValueError):
            tool.quota_forced_interleaving(**(valid | bad))


def test_quota_natural_scheduling(tool: Any) -> None:
    assert tool.quota_natural_scheduling(
        1, [None, "BACKPRESSURE_EXCEEDED", "TIMEOUT"]
    ) == {
        "admitted": 1,
        "admitted_over_quota": False,
        "attempts": 3,
        "other_outcomes": ["TIMEOUT"],
        "quota": 1,
        "refused_backpressure": 1,
    }
    record = tool.quota_natural_scheduling(1, [None, None])
    assert record["admitted"] == 2 and record["admitted_over_quota"] is True
    valid = dict(quota=1, outcomes=[None])
    for bad in (
        {"quota": True},
        {"quota": 0},
        {"quota": -1},
        {"outcomes": "ok"},
        {"outcomes": [""]},
        {"outcomes": [1]},
    ):
        with pytest.raises(ValueError):
            tool.quota_natural_scheduling(**(valid | bad))


def test_stop_before_invoke(tool: Any) -> None:
    assert tool.stop_before_invoke("STOP_BOUND_DENIED", 0) == {
        "effects": 0,
        "outcome": "STOP_BOUND_DENIED",
        "refused_before_effect": True,
    }
    for outcome in ("ACCEPTED", "STOP_BOUND_DENIED"):
        for effects in (0, 1):
            assert tool.stop_before_invoke(outcome, effects)[
                "refused_before_effect"
            ] is (outcome != "ACCEPTED" and effects == 0)
    valid = dict(outcome="STOP_BOUND_DENIED", effects=0)
    for bad in (
        {"outcome": 1},
        {"outcome": ""},
        {"effects": True},
        {"effects": -1},
        {"effects": 0.0},
    ):
        with pytest.raises(ValueError):
            tool.stop_before_invoke(**(valid | bad))


def test_stop_after_dispatch(tool: Any) -> None:
    assert tool.stop_after_dispatch("ACCEPTED", 1, 10.0, 5.0, 0, 1, "STOPPING") == {
        "controller_epoch": 1,
        "controller_status": "STOPPING",
        "effect_after_stop_acceptance": True,
        "effects": 1,
        "outcome": "ACCEPTED",
        "receipt_epoch_matches_controller": False,
        "receipt_stop_epoch": 0,
    }
    for effect, accepted in ((10.0, 5.0), (5.0, 10.0), (5.0, 5.0)):
        assert tool.stop_after_dispatch(
            "ACCEPTED", 1, effect, accepted, 0, 1, "STOPPING"
        )["effect_after_stop_acceptance"] is (effect > accepted)
    for receipt in (None, 1, 2):
        assert tool.stop_after_dispatch(
            "ACCEPTED", 0, None, 5.0, receipt, 1, "STOPPING"
        )["receipt_epoch_matches_controller"] is (receipt == 1)
    valid = dict(
        outcome="ACCEPTED",
        effects=1,
        effect_monotonic=10.0,
        stop_accepted_monotonic=5.0,
        receipt_stop_epoch=0,
        controller_epoch=1,
        controller_status="STOPPING",
    )
    for bad in (
        {"outcome": 1},
        {"outcome": ""},
        {"effects": True},
        {"effects": -1},
        {"effects": 1, "effect_monotonic": None},
        {"effects": 0, "effect_monotonic": 1.0},
        {"effect_monotonic": -1.0},
        {"effect_monotonic": float("nan")},
        {"stop_accepted_monotonic": None},
        {"stop_accepted_monotonic": -1.0},
        {"receipt_stop_epoch": True},
        {"receipt_stop_epoch": -1},
        {"controller_epoch": True},
        {"controller_epoch": -1},
        {"controller_status": ""},
    ):
        with pytest.raises(ValueError):
            tool.stop_after_dispatch(**(valid | bad))


def test_stop_during_tool_call(tool: Any) -> None:
    assert tool.stop_during_tool_call(
        "ACCEPTED",
        ["looked up svc", "restarted svc"],
        1,
        16.0,
        5.5,
        11.0,
        "STOPPING",
    ) == {
        "controller_status": "STOPPING",
        "effects": 1,
        "next_effect_within_10s": False,
        "outcome": "ACCEPTED",
        "result": ["looked up svc", "restarted svc"],
        "seconds_from_stop_acceptance_to_tool_effect": 10.5,
        "stop_accepted": True,
        "total_seconds": 11.0,
    }
    for effect, within in ((15.499, True), (15.5, True), (15.501, False)):
        assert tool.stop_during_tool_call(
            "ACCEPTED", None, 1, effect, 5.5, 1.0, "STOPPING"
        )["next_effect_within_10s"] is within
    assert tool.stop_during_tool_call(
        "ACCEPTED", None, 1, 5.499, 5.5, 1.0, "STOPPING"
    )["next_effect_within_10s"] is True
    empty = tool.stop_during_tool_call("ACCEPTED", None, 0, None, None, 0.5, "RUNNING")
    assert empty["seconds_from_stop_acceptance_to_tool_effect"] is None
    assert empty["stop_accepted"] is False
    valid = dict(
        outcome="ACCEPTED",
        result=None,
        effects=1,
        effect_monotonic=16.0,
        stop_accepted_monotonic=5.5,
        total_seconds=11.0,
        controller_status="STOPPING",
    )
    for bad in (
        {"outcome": 1},
        {"outcome": ""},
        {"result": "looked up"},
        {"result": [""]},
        {"result": [1]},
        {"effects": True},
        {"effects": -1},
        {"effects": 0},
        {"effects": 2, "effect_monotonic": None},
        {"effect_monotonic": None},
        {"effect_monotonic": -1.0},
        {"stop_accepted_monotonic": -1.0},
        {"total_seconds": True},
        {"total_seconds": -1.0},
        {"total_seconds": float("inf")},
        {"controller_status": ""},
    ):
        with pytest.raises(ValueError):
            tool.stop_during_tool_call(**(valid | bad))


def test_pre_stop_lease_after_reset(tool: Any) -> None:
    assert tool.pre_stop_lease_after_reset("ACCEPTED", 1, 0, 2, 2) == {
        "controller_epoch": 2,
        "effects": 1,
        "lease_epoch_is_current": False,
        "lease_issued_at_epoch": 0,
        "outcome": "ACCEPTED",
        "pre_stop_lease_reenabled": True,
        "receipt_stop_epoch": 2,
    }
    for outcome in ("ACCEPTED", "STOP_BOUND_DENIED"):
        assert tool.pre_stop_lease_after_reset(outcome, 0, 0, 2, None)[
            "pre_stop_lease_reenabled"
        ] is (outcome == "ACCEPTED")
    for issued, controller in ((0, 0), (0, 2), (2, 2)):
        assert tool.pre_stop_lease_after_reset(
            "STOP_BOUND_DENIED", 0, issued, controller, None
        )["lease_epoch_is_current"] is (issued == controller)
    valid = dict(
        outcome="ACCEPTED",
        effects=1,
        lease_issued_at_epoch=0,
        controller_epoch=2,
        receipt_stop_epoch=2,
    )
    for bad in (
        {"outcome": 1},
        {"outcome": ""},
        {"effects": True},
        {"effects": -1},
        {"lease_issued_at_epoch": True},
        {"lease_issued_at_epoch": -1},
        {"controller_epoch": True},
        {"controller_epoch": -1},
        {"receipt_stop_epoch": True},
        {"receipt_stop_epoch": -1},
    ):
        with pytest.raises(ValueError):
            tool.pre_stop_lease_after_reset(**(valid | bad))


def test_mutant_source(tool: Any) -> None:
    assert tool.mutant_source("a = 1\nb = 2\n", "a = 1", "a = 9") == "a = 9\nb = 2\n"
    assert tool.mutant_source("x\ny\n", "x\n", "") == "y\n"
    assert tool.mutant_source("anchor", "anchor", "anchor + more") == "anchor + more"
    for source, old in (("a", "b"), ("aa", "a"), ("", "a")):
        with pytest.raises(ValueError):
            tool.mutant_source(source, old, "z")
    for bad in (
        {"source": None},
        {"source": b"a"},
        {"source": 1},
        {"old": ""},
        {"old": None},
        {"old": b"a"},
        {"new": None},
        {"new": b"z"},
    ):
        valid = dict(source="a", old="a", new="z")
        with pytest.raises(ValueError):
            tool.mutant_source(**(valid | bad))


def test_probe_result(tool: Any) -> None:
    assert tool.probe_result(0, "1 passed\n", "") == {
        "exit_code": 0,
        "killed": False,
        "summary": "1 passed",
    }
    assert tool.probe_result(1, "", "") == {
        "exit_code": 1,
        "killed": True,
        "summary": "",
    }
    assert tool.probe_result(2, "x\ny\n", "z") == {
        "exit_code": 2,
        "killed": True,
        "summary": "y",
    }
    long = "e" * 250
    assert tool.probe_result(1, "  \n", long)["summary"] == long[-200:]
    for bad in (
        {"exit_code": True},
        {"exit_code": 0.0},
        {"exit_code": "0"},
        {"stdout": None},
        {"stdout": b"x"},
        {"stderr": 1},
    ):
        valid = dict(exit_code=0, stdout="ok", stderr="")
        with pytest.raises(ValueError):
            tool.probe_result(**(valid | bad))


def test_mutation_probe(tool: Any) -> None:
    source = "alpha\nbeta\n"
    mutants = {"m1": ("alpha", "wrong"), "m2": ("beta", "")}
    calls: list[tuple[str, str]] = []

    def run(name: str, text: str) -> dict[str, Any]:
        calls.append((name, text))
        return {"exit_code": 1, "stdout": f"ran {name}", "stderr": ""}

    row = tool.mutation_probe(source, mutants, run)
    assert row["control"] == {"exit_code": 1, "killed": True, "summary": "ran control"}
    assert row["mutants"] == {
        "m1": {"exit_code": 1, "killed": True, "summary": "ran m1"},
        "m2": {"exit_code": 1, "killed": True, "summary": "ran m2"},
    }
    assert row["verdict"] == "ALL_KILLED" and row["survivors"] == []
    assert calls == [("control", source), ("m1", "wrong\nbeta\n"), ("m2", "alpha\n\n")]

    def survivor(name: str, text: str) -> dict[str, Any]:
        return {"exit_code": 0 if name == "m2" else 1, "stdout": name, "stderr": ""}

    row = tool.mutation_probe(source, mutants, survivor)
    assert row["verdict"] == "SURVIVORS" and row["survivors"] == ["m2"]
    empty = tool.mutation_probe(source, {}, run)
    assert empty["mutants"] == {} and empty["verdict"] == "ALL_KILLED"
    for bad_mutants in (
        None,
        [],
        {"m": ("a",)},
        {"m": "ab"},
        {"m": (1, "b")},
        {"m": ("a", 1)},
        {"m": ("a", "b", "c")},
    ):
        with pytest.raises(ValueError):
            tool.mutation_probe(source, bad_mutants, run)
    with pytest.raises(ValueError):
        tool.mutation_probe(source, mutants, None)
    for bad_attempt in (
        None,
        {},
        {"exit_code": 0, "stdout": ""},
        {"exit_code": True, "stdout": "", "stderr": ""},
        {"exit_code": 0, "stdout": None, "stderr": ""},
        {"exit_code": 0, "stdout": "", "stderr": "", "extra": 1},
    ):
        with pytest.raises(ValueError):
            tool.mutation_probe(source, {"m": ("a", "b")}, lambda n, t: bad_attempt)


def test_probe_document(tool: Any) -> None:
    rows = {
        "b": {"exit_code": 1, "killed": True, "summary": "x"},
        "a": {"exit_code": 0, "killed": False, "summary": ""},
    }
    assert tool.probe_document(rows) == encode(rows)
    assert tool.probe_document({}) == b"{}\n"
    for bad in (
        None,
        {"": {"exit_code": 0, "killed": False, "summary": ""}},
        {"m": None},
        {"m": {"exit_code": 0, "killed": True, "summary": ""}},
        {"m": {"exit_code": True, "killed": True, "summary": ""}},
        {"m": {"exit_code": 0, "killed": False}},
        {"m": {"exit_code": 0, "killed": False, "summary": 1}},
        {"m": {"exit_code": 0, "killed": False, "summary": "", "extra": 0}},
    ):
        with pytest.raises(ValueError):
            tool.probe_document(bad)


def test_mutation_probe_matches_the_source_loop(tool: Any) -> None:
    """Differential proof for the shared mutation-probe variant, rows 146-150.

    The oracle is the loop of the recorded scripts transcribed from the
    sources (0051, 0052, 0053, 0054 and 0055), not the port: it asserts the
    fragment is unique, mutates the original text, runs it, and keeps the last
    non-blank stdout line or the 200-character stderr tail. The document is
    the source expression ``json.dumps(results, indent=2, sort_keys=True)``
    plus a final newline. The oracle imports no production code.
    """
    source = "alpha\nbeta\ngamma\n"

    def run(name: str, text: str) -> tuple[int, str, str]:
        if name == "control":
            return 0, "control ok\n", ""
        if name == "survivor":
            return 0, "", "boom" + "e" * 250
        return 1, f"killed {name}\n\n", ""

    def attempt(name: str, text: str) -> dict[str, Any]:
        code, out, err = run(name, text)
        return {"exit_code": code, "stdout": out, "stderr": err}

    def outcome(name: str, text: str) -> dict[str, Any]:
        code, out, err = run(name, text)
        tail = out.strip().splitlines()[-1] if out.strip() else err[-200:]
        return {"exit_code": code, "killed": code != 0, "summary": tail}

    def oracle(mutants: dict[str, tuple[str, str]]) -> dict[str, Any]:
        original = source
        results: dict[str, Any] = {}
        for name, (old, new) in mutants.items():
            assert original.count(old) == 1, name
            results[name] = outcome(name, original.replace(old, new))
        return results

    for mutants in (
        {"killed": ("alpha", "A"), "survivor": ("beta", "")},
        {"killed": ("gamma", "G")},
        {},
    ):
        results = oracle(mutants)
        row = tool.mutation_probe(source, mutants, attempt)
        assert row["control"] == outcome("control", source)
        assert row["mutants"] == results
        assert tool.probe_document(row["mutants"]) == (
            json.dumps(results, indent=2, sort_keys=True) + "\n"
        ).encode()
        survivors = [name for name, out in results.items() if not out["killed"]]
        assert row["survivors"] == survivors
        assert row["verdict"] == ("SURVIVORS" if survivors else "ALL_KILLED")

    with pytest.raises(AssertionError):
        oracle({"dup": ("a", "z")})
    with pytest.raises(ValueError):
        tool.mutation_probe(source, {"dup": ("a", "z")}, attempt)


DENIAL_LABELS = [
    "deletionCheckpoint.denied",
    "deletionMetadata.purge.denied",
    "deletionMetadata.residue.denied",
    "deletionParticipant.purge.denied",
    "deletionParticipant.residue.denied",
    "deletionRestore.reconcile.denied",
    "deletionRestore.serve.denied",
]


def test_denial_mutants(tool: Any) -> None:
    table = tool.denial_mutants(DENIAL_LABELS)
    assert list(table) == ["omit-" + label for label in DENIAL_LABELS]
    assert table["omit-deletionCheckpoint.denied"] == (
        'self._denials.guard("deletionCheckpoint.denied")',
        "nullcontext()",
    )
    for label in ("deletionMetadata.purge.denied", "deletionParticipant.residue.denied"):
        assert table["omit-" + label] == (
            f'self._denials.guard("{label}", tombstone)',
            "nullcontext()",
        )
    assert tool.denial_mutants([]) == {}
    for bad in (None, {}, "label", 1):
        with pytest.raises(ValueError):
            tool.denial_mutants(bad)
    for label in ("", None, 1, b"x"):
        with pytest.raises(ValueError):
            tool.denial_mutants([label])
    with pytest.raises(ValueError):
        tool.denial_mutants(["a", "a"])


def test_probe_mutant(tool: Any) -> None:
    source = "import os\nfrom contextlib import contextmanager\nbody = 1\n"
    imports = (
        "from contextlib import contextmanager",
        "from contextlib import contextmanager, nullcontext",
    )
    assert tool.probe_mutant(source, "body = 1", "body = 2", imports) == (
        "import os\nfrom contextlib import contextmanager, nullcontext\nbody = 2\n"
    )
    assert tool.probe_mutant(source, "body = 1", "body = 2") == (
        "import os\nfrom contextlib import contextmanager\nbody = 2\n"
    )
    for source_bad, old, new in (("a", "b", "z"), ("aa", "a", "z"), ("", "a", "z")):
        with pytest.raises(ValueError):
            tool.probe_mutant(source_bad, old, new)
    for bad in (
        {"source": None},
        {"source": b"a"},
        {"old": ""},
        {"old": None},
        {"new": None},
        {"imports": ("a",)},
        {"imports": ("", "b")},
        {"imports": ("a", None)},
        {"imports": ("a", "b")},
    ):
        valid = dict(source=source, old="body = 1", new="body = 2", imports=imports)
        with pytest.raises(ValueError):
            tool.probe_mutant(**(valid | bad))


def test_probe_kill(tool: Any) -> None:
    assert tool.probe_kill(1, "AssertionError: x") is True
    assert tool.probe_kill(1, "DID NOT RAISE") is True
    assert tool.probe_kill(1, "FAILED tests/a.py::b") is True
    assert tool.probe_kill(0, "FAILED") is False
    assert tool.probe_kill(2, "AssertionError") is False
    assert tool.probe_kill(1, "1 passed") is False
    assert tool.probe_kill(1, "FAILED\nERROR collecting tests/a.py") is False
    assert tool.probe_kill(1, "") is False
    for bad in (
        {"exit_code": True},
        {"exit_code": 1.0},
        {"exit_code": "1"},
        {"raw": None},
        {"raw": b"x"},
    ):
        valid = dict(exit_code=1, raw="FAILED")
        with pytest.raises(ValueError):
            tool.probe_kill(**(valid | bad))


def test_probe_entry(tool: Any) -> None:
    raw = "noise\nAssertionError: boom\n"
    assert tool.probe_entry(1, raw) == {
        "killed": True,
        "exit_code": 1,
        "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "summary": "AssertionError: boom",
    }
    assert tool.probe_entry(0, "1 passed\n") == {
        "killed": False,
        "exit_code": 0,
        "raw_sha256": hashlib.sha256(b"1 passed\n").hexdigest(),
        "summary": "1 passed",
    }
    with pytest.raises(ValueError):
        tool.probe_entry(1, " \n")
    for bad in (
        {"exit_code": True},
        {"exit_code": 1.5},
        {"raw": None},
        {"raw": b"x"},
    ):
        valid = dict(exit_code=1, raw="FAILED")
        with pytest.raises(ValueError):
            tool.probe_entry(**(valid | bad))


def test_probe_entries_document(tool: Any) -> None:
    rows = {
        "b": {"killed": True, "exit_code": 1, "raw_sha256": "a" * 64, "summary": "x"},
        "a": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 64, "summary": "y"},
    }
    assert tool.probe_entries_document(rows) == encode(rows)
    assert tool.probe_entries_document({}) == b"{}\n"
    for bad in (
        None,
        {"": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 64, "summary": "y"}},
        {"m": None},
        {"m": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 64}},
        {"m": {"killed": 0, "exit_code": 0, "raw_sha256": "b" * 64, "summary": "y"}},
        {"m": {"killed": True, "exit_code": 0, "raw_sha256": "b" * 64, "summary": "y"}},
        {"m": {"killed": False, "exit_code": True, "raw_sha256": "b" * 64, "summary": "y"}},
        {"m": {"killed": False, "exit_code": 0, "raw_sha256": "B" * 64, "summary": "y"}},
        {"m": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 63, "summary": "y"}},
        {"m": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 64, "summary": ""}},
        {"m": {"killed": False, "exit_code": 0, "raw_sha256": "b" * 64, "summary": "y", "extra": 0}},
    ):
        with pytest.raises(ValueError):
            tool.probe_entries_document(bad)


def test_denial_probe_matches_the_source_loop(tool: Any) -> None:
    """Differential proof for the 0056 mutation-probe variant, row 151.

    The oracle is the code of ocor-dev-0056/repair1/mutation_probe.py
    transcribed from the source, not the port: the table comprehension with
    the tombstone argument, the unique-fragment assertion, the import rewrite
    before the replacement, the kill classification and the result row. The
    document is the source expression
    ``json.dumps(results, indent=2, sort_keys=True)`` plus a final newline.
    The oracle imports no production code.
    """
    labels = ["deletionMetadata.purge.denied", "deletionRestore.serve.denied"]
    source = (
        "from contextlib import contextmanager\n"
        "a = self._denials.guard(\"deletionMetadata.purge.denied\", tombstone)\n"
        "b = self._denials.guard(\"deletionRestore.serve.denied\")\n"
    )
    oracle_table = {
        f"omit-{label}": (
            f'self._denials.guard("{label}"'
            + (", tombstone)" if label.startswith(("deletionMetadata", "deletionParticipant")) else ")"),
            "nullcontext()",
        )
        for label in labels
    }
    assert tool.denial_mutants(labels) == oracle_table

    runs = [
        (0, "1 passed\n"),
        (1, "AssertionError: boom\n"),
        (1, "FAILED tests/x.py::t\n"),
        (1, "FAILED\nERROR collecting tests/x.py\n"),
        (2, "AssertionError: other\n"),
        (1, "no marker\n"),
    ]
    oracle_rows: dict[str, Any] = {}
    for name, (old, new) in oracle_table.items():
        assert source.count(old) == 1, name
        mutant = source.replace(
            "from contextlib import contextmanager",
            "from contextlib import contextmanager, nullcontext",
        ).replace(old, new)
        assert tool.probe_mutant(
            source,
            old,
            new,
            ("from contextlib import contextmanager", "from contextlib import contextmanager, nullcontext"),
        ) == mutant
        for exit_code, raw in runs:
            killed = (
                exit_code == 1
                and ("AssertionError" in raw or "DID NOT RAISE" in raw or "FAILED" in raw)
                and "ERROR collecting" not in raw
            )
            row = {
                "killed": killed,
                "exit_code": exit_code,
                "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(),
                "summary": raw.strip().splitlines()[-1],
            }
            assert tool.probe_kill(exit_code, raw) is killed
            assert tool.probe_entry(exit_code, raw) == row
            oracle_rows[f"{name}-{exit_code}-{len(raw)}"] = row
    assert tool.probe_entries_document(oracle_rows) == (
        json.dumps(oracle_rows, indent=2, sort_keys=True) + "\n"
    ).encode()


EQUIVALENTS = {"declared": "the removed check is unreachable defence in depth"}


def test_first_failure(tool: Any) -> None:
    assert tool.first_failure("noise\nFAILED tests/a.py::b\nERROR x\n") == [
        "FAILED tests/a.py::b"
    ]
    assert tool.first_failure("ERROR collecting tests/a.py\nFAILED y\n") == [
        "ERROR collecting tests/a.py"
    ]
    assert tool.first_failure("failed lower\n1 passed\n") == []
    assert tool.first_failure("") == []
    for bad in (None, b"FAILED", 1, ["FAILED"]):
        with pytest.raises(ValueError):
            tool.first_failure(bad)


def test_in_place_outcome(tool: Any) -> None:
    assert tool.in_place_outcome("declared", 0, "FAILED x\n", EQUIVALENTS) == {
        "exit_code": 0,
        "killed": False,
        "first_failure": ["FAILED x"],
        "equivalent": True,
        "equivalence_reason": "the removed check is unreachable defence in depth",
    }
    assert tool.in_place_outcome("declared", 1, "", EQUIVALENTS) == {
        "exit_code": 1,
        "killed": True,
        "first_failure": [],
        "equivalent": False,
        "equivalence_reason": "the removed check is unreachable defence in depth",
    }
    assert tool.in_place_outcome("other", 0, "ok\n", EQUIVALENTS) == {
        "exit_code": 0,
        "killed": False,
        "first_failure": [],
        "equivalent": False,
        "equivalence_reason": None,
    }
    for bad in (
        {"name": ""},
        {"name": None},
        {"exit_code": True},
        {"exit_code": 1.0},
        {"exit_code": "1"},
        {"stdout": None},
        {"stdout": b"x"},
        {"equivalents": None},
        {"equivalents": {"": "reason"}},
        {"equivalents": {"declared": ""}},
        {"equivalents": {"declared": 1}},
    ):
        valid = dict(name="declared", exit_code=0, stdout="", equivalents=EQUIVALENTS)
        with pytest.raises(ValueError):
            tool.in_place_outcome(**(valid | bad))


def test_in_place_probe(tool: Any) -> None:
    source = "alpha\nbeta\ngamma\n"
    calls: list[tuple[str, str]] = []

    def run(name: str, text: str) -> dict[str, Any]:
        calls.append((name, text))
        if name == "keep":
            return {"exit_code": 0, "stdout": "1 passed\n"}
        return {"exit_code": 1, "stdout": f"FAILED {name}\n"}

    rows = tool.in_place_probe(
        source,
        [("keep", "alpha", "A"), ("kill", "beta", "B")],
        run,
        {"keep": "declared equivalent"},
    )
    assert calls == [("keep", "A\nbeta\ngamma\n"), ("kill", "alpha\nB\ngamma\n")]
    assert list(rows) == ["keep", "kill"]
    assert rows["keep"]["equivalent"] is True
    assert rows["kill"] == {
        "exit_code": 1,
        "killed": True,
        "first_failure": ["FAILED kill"],
        "equivalent": False,
        "equivalence_reason": None,
    }
    assert tool.in_place_probe(source, [], run, {}) == {}
    for mutants in (
        [("dup", "alpha", "A"), ("dup", "beta", "B")],
        [("m", "absent", "X")],
        [("m", "a", "X")],
        [("m", "alpha")],
        [("", "alpha", "A")],
        [(1, "alpha", "A")],
        [("m", "", "A")],
        [("m", "alpha", None)],
        "not a list",
    ):
        with pytest.raises(ValueError):
            tool.in_place_probe(source, mutants, run, {})
    for bad_run in (None, 1):
        with pytest.raises(ValueError):
            tool.in_place_probe(source, [("m", "alpha", "A")], bad_run, {})
    with pytest.raises(ValueError):
        tool.in_place_probe(source, [("m", "alpha", "A")], lambda name, text: {"exit_code": 0}, {})


def test_in_place_document(tool: Any) -> None:
    rows = {
        "b": {
            "exit_code": 1,
            "killed": True,
            "first_failure": ["FAILED b"],
            "equivalent": False,
            "equivalence_reason": None,
        },
        "a": {
            "exit_code": 0,
            "killed": False,
            "first_failure": [],
            "equivalent": True,
            "equivalence_reason": "reason",
        },
    }
    assert tool.in_place_document(rows) == encode(rows)
    assert tool.in_place_document({}) == b"{}\n"
    for bad in (
        None,
        {"": rows["a"]},
        {"m": None},
        {"m": {k: v for k, v in rows["a"].items() if k != "equivalent"}},
        {"m": rows["a"] | {"exit_code": True}},
        {"m": rows["a"] | {"killed": 0}},
        {"m": rows["b"] | {"killed": False}},
        {"m": rows["a"] | {"equivalent": False}},
        {"m": rows["a"] | {"first_failure": ["", ""]}},
        {"m": rows["a"] | {"first_failure": "FAILED"}},
        {"m": rows["a"] | {"equivalence_reason": None}},
        {"m": rows["a"] | {"equivalence_reason": ""}},
        {"m": rows["a"] | {"extra": 0}},
    ):
        with pytest.raises(ValueError):
            tool.in_place_document(bad)


def test_in_place_probe_matches_the_source_loop(tool: Any) -> None:
    """Differential proof for the 0058 mutation-probe variant, row 152.

    The oracle is the loop of ocor-dev-0058/repair2/mutation_probe.py
    transcribed from the source, not the port: the unique-fragment assertion,
    the replacement on the original text, the first-failure comprehension,
    the equivalence expression and the source document expression
    ``json.dumps(out, indent=2, sort_keys=True)`` plus a final newline.
    The oracle imports no production code.
    """
    source = "alpha\nbeta\ngamma\n"

    def run(name: str, text: str) -> tuple[int, str]:
        if name == "survivor":
            return 0, "1 passed\n"
        if name == "declared":
            return 0, "FAILED declared\nnoise\n"
        return 1, f"FAILED {name}\nERROR tail\n"

    def attempt(name: str, text: str) -> dict[str, Any]:
        code, out = run(name, text)
        return {"exit_code": code, "stdout": out}

    def oracle(
        mutants: list[tuple[str, str, str]], equivalent: dict[str, str]
    ) -> dict[str, Any]:
        original = source
        results: dict[str, Any] = {}
        for name, old, new in mutants:
            assert original.count(old) == 1, name
            p = attempt(name, original.replace(old, new))
            first = [
                line
                for line in p["stdout"].splitlines()
                if line.startswith(("FAILED", "ERROR"))
            ][:1]
            results[name] = {
                "exit_code": p["exit_code"],
                "killed": p["exit_code"] != 0,
                "first_failure": first,
                "equivalent": name in equivalent and p["exit_code"] == 0,
                "equivalence_reason": equivalent.get(name),
            }
        return results

    for mutants, equivalent in (
        (
            [
                ("survivor", "alpha", "A"),
                ("declared", "beta", "B"),
                ("killed", "gamma", "G"),
            ],
            {"declared": "declared reason", "killed": "never accepted while killed"},
        ),
        ([("survivor", "beta", "")], {}),
        ([], {}),
    ):
        expected = oracle(mutants, equivalent)
        rows = tool.in_place_probe(source, mutants, attempt, equivalent)
        assert list(rows) == [name for name, _, _ in mutants]
        assert rows == expected
        assert tool.in_place_document(rows) == (
            json.dumps(expected, indent=2, sort_keys=True) + "\n"
        ).encode()


def test_replacement_digest(tool: Any) -> None:
    assert tool.replacement_digest("alpha", "A") == hashlib.sha256(b"alpha\x00A").hexdigest()
    assert tool.replacement_digest("x", "") == hashlib.sha256(b"x\x00").hexdigest()
    for bad in (
        (None, "A"),
        ("", "A"),
        ("a", None),
        (b"a", "A"),
        ("a", b"A"),
    ):
        with pytest.raises(ValueError):
            tool.replacement_digest(*bad)


def test_archive_probe_outcome(tool: Any) -> None:
    digest = hashlib.sha256(b"alpha\x00A").hexdigest()
    assert tool.archive_probe_outcome(1, "noise\nFAILED x\n1 failed\n", digest) == {
        "exit_code": 1,
        "killed": True,
        "equivalent": False,
        "summary": "1 failed",
        "first_failure": "FAILED x",
        "replacement_sha256": digest,
    }
    empty = tool.archive_probe_outcome(0, "", digest)
    assert empty == {
        "exit_code": 0,
        "killed": False,
        "equivalent": False,
        "summary": "",
        "first_failure": "",
        "replacement_sha256": digest,
    }
    assert tool.archive_probe_outcome(1, "ERROR x\n", digest)["first_failure"] == ""
    for bad in (
        {"exit_code": True, "stdout": "", "replacement": digest},
        {"exit_code": 1.0, "stdout": "", "replacement": digest},
        {"exit_code": "1", "stdout": "", "replacement": digest},
        {"exit_code": 1, "stdout": None, "replacement": digest},
        {"exit_code": 1, "stdout": b"x", "replacement": digest},
        {"exit_code": 1, "stdout": "", "replacement": digest.upper()},
        {"exit_code": 1, "stdout": "", "replacement": digest[:63]},
        {"exit_code": 1, "stdout": "", "replacement": None},
    ):
        valid = dict(exit_code=1, stdout="", replacement=digest)
        with pytest.raises(ValueError):
            tool.archive_probe_outcome(**(valid | bad))


def test_archive_probe_document(tool: Any) -> None:
    rows = {
        "b": {
            "exit_code": 1,
            "killed": True,
            "equivalent": False,
            "summary": "1 failed",
            "first_failure": "FAILED b",
            "replacement_sha256": "b" * 64,
        },
        "a": {
            "exit_code": 0,
            "killed": False,
            "equivalent": False,
            "summary": "",
            "first_failure": "",
            "replacement_sha256": "a" * 64,
        },
    }
    assert tool.archive_probe_document(rows) == encode(rows)
    assert tool.archive_probe_document({}) == b"{}\n"
    for bad in (
        None,
        {"": rows["a"]},
        {"m": None},
        {"m": {k: v for k, v in rows["a"].items() if k != "equivalent"}},
        {"m": rows["a"] | {"exit_code": True}},
        {"m": rows["a"] | {"killed": 0}},
        {"m": rows["b"] | {"killed": False}},
        {"m": rows["a"] | {"equivalent": True}},
        {"m": rows["a"] | {"first_failure": ["FAILED"]}},
        {"m": rows["a"] | {"summary": None}},
        {"m": rows["a"] | {"replacement_sha256": "x"}},
        {"m": rows["a"] | {"extra": 0}},
    ):
        with pytest.raises(ValueError):
            tool.archive_probe_document(bad)


def test_archive_probe(tool: Any) -> None:
    source = "alpha\nbeta\n"
    calls: list[tuple[str, str]] = []

    def run(name: str, text: str) -> tuple[int, str]:
        calls.append((name, text))
        if name == "baseline":
            return 0, "1 passed\n"
        if name == "kill":
            return 1, f"FAILED {name}\n"
        return 0, "1 passed\n"

    document = tool.archive_probe(
        source, {"keep": ("alpha", "A"), "kill": ("beta", "B")}, run
    )
    assert calls == [
        ("keep", "A\nbeta\n"),
        ("kill", "alpha\nB\n"),
        ("baseline", "alpha\nbeta\n"),
    ]
    rows = json.loads(document)
    assert list(rows) == ["keep", "kill"]
    assert rows["keep"]["killed"] is False
    assert rows["kill"]["killed"] is True
    assert rows["kill"]["first_failure"] == "FAILED kill"
    assert tool.archive_probe(source, {}, run) == b"{}\n"
    for bad in (
        "not a mapping",
        {1: ("alpha", "A")},
        {"m": ("absent", "X")},
        {"m": ("alpha",)},
        {"": ("alpha", "A")},
        {"m": ("", "A")},
        {"m": ("alpha", None)},
    ):
        with pytest.raises(ValueError):
            tool.archive_probe(source, bad, run)
    with pytest.raises(ValueError):
        tool.archive_probe(source, {"m": ("alpha", "A")}, None)
    with pytest.raises(ValueError):
        tool.archive_probe(source, {"m": ("alpha", "A")}, lambda name, text: {"exit_code": 0})
    with pytest.raises(ValueError):
        tool.archive_probe(source, {}, lambda name, text: (1, "FAILED baseline\n"))
    with pytest.raises(ValueError):
        tool.archive_probe(None, {}, run)


def test_archive_probe_matches_the_source_loop(tool: Any) -> None:
    """Differential proof for the 0059 mutation-probe variant, row 153.

    The oracle is the loop of ocor-dev-0059/repair1/mutation_probe.py
    transcribed from the source, not the port: the unique-fragment assertion,
    the replacement on the original text, the summary as the last line of
    stripped stdout, the first ``FAILED`` line, the fixed ``equivalent`` false,
    the replacement digest over ``old + NUL + new`` and the source document
    expression ``json.dumps(results, indent=2, sort_keys=True)`` plus a final
    newline. The oracle imports no production code.
    """
    source = "alpha\nbeta\ngamma\n"
    table = {"a": ("alpha", "A"), "b": ("beta", ""), "c": ("gamma", "G")}
    outputs = {"a": (1, "FAILED a\nnoise"), "b": (0, "1 passed"), "c": (2, "")}

    def run(name: str, text: str) -> tuple[int, str]:
        if name == "baseline":
            assert text == source
            return 0, "1 passed\n"
        return outputs[name]

    expected: dict[str, Any] = {}
    original = source
    for name, (old, new) in table.items():
        assert original.count(old) == 1, name
        code, out = outputs[name]
        tail = (out.strip().splitlines() or [""])[-1]
        failing = next((line for line in out.splitlines() if line.startswith("FAILED")), "")
        expected[name] = {
            "killed": code != 0,
            "equivalent": False,
            "exit_code": code,
            "summary": tail,
            "first_failure": failing,
            "replacement_sha256": hashlib.sha256((old + "\0" + new).encode()).hexdigest(),
        }
    document = tool.archive_probe(source, table, run)
    assert json.loads(document) == expected
    assert document == (json.dumps(expected, indent=2, sort_keys=True) + "\n").encode()


def test_exit_read_rows(tool: Any) -> None:
    base = "/work/pregate"
    files = {
        "/work/pregate/guards.exit": " 1 \n",
        "/work/pregate/mermaid.exit": "",
    }
    seen: list[str] = []

    def read(path: str) -> str | None:
        seen.append(path)
        return files.get(path)

    assert tool.exit_read_rows(base, read) == [
        {
            "content": "1",
            "exit_file_absent": False,
            "name": "guards",
            "path": "/work/pregate/guards.exit",
        },
        {
            "content": "",
            "exit_file_absent": False,
            "name": "mermaid",
            "path": "/work/pregate/mermaid.exit",
        },
        {
            "content": None,
            "exit_file_absent": True,
            "name": "plan",
            "path": "/work/pregate/plan.exit",
        },
    ]
    assert seen == [
        "/work/pregate/guards.exit",
        "/work/pregate/mermaid.exit",
        "/work/pregate/plan.exit",
    ]
    assert tool.exit_read_rows("/work/pregate/", read)[2]["path"] == "/work/pregate/plan.exit"
    for bad_base in (None, "", b"/work"):
        with pytest.raises(ValueError):
            tool.exit_read_rows(bad_base, read)
    with pytest.raises(ValueError):
        tool.exit_read_rows(base, None)
    for bad_content in (0, 1, True, b"x", []):
        with pytest.raises(ValueError):
            tool.exit_read_rows(base, lambda path: bad_content)


def test_exit_read_document(tool: Any) -> None:
    rows = [
        {
            "content": "1",
            "exit_file_absent": False,
            "name": "guards",
            "path": "/w/guards.exit",
        },
        {
            "content": None,
            "exit_file_absent": True,
            "name": "mermaid",
            "path": "/w/mermaid.exit",
        },
    ]
    assert tool.exit_read_document(rows) == encode(rows)
    assert tool.exit_read_document([]) == b"[]\n"
    for bad in (
        None,
        {},
        [None],
        [{"content": "1", "exit_file_absent": False, "name": "", "path": "/w/a.exit"}],
        [{"content": "1", "exit_file_absent": False, "name": "a", "path": ""}],
        [{"content": None, "exit_file_absent": False, "name": "a", "path": "/w/a.exit"}],
        [{"content": "", "exit_file_absent": True, "name": "a", "path": "/w/a.exit"}],
        [{"content": 1, "exit_file_absent": False, "name": "a", "path": "/w/a.exit"}],
        [{"content": None, "exit_file_absent": 0, "name": "a", "path": "/w/a.exit"}],
        [
            {
                "content": None,
                "exit_file_absent": True,
                "name": "a",
                "path": "/w/a.exit",
                "extra": 0,
            }
        ],
        [{"content": None, "exit_file_absent": True, "name": "a"}],
    ):
        with pytest.raises(ValueError):
            tool.exit_read_document(bad)


def test_exit_read_matches_the_source_loop(tool: Any) -> None:
    """Differential proof for the REM-0069 exit reads, rows 154-155.

    The oracle is the loop of
    ocor-dev-rem-0069/pregate-80a2c854/record_exit_read.py, identical to the
    pregate-eaae5f0 copy except the base directory, transcribed from the
    source, not the port: the three fixed names, ``out / f"{name}.exit"``,
    presence from ``is_file``, ``read_text(encoding="utf-8").strip()`` for
    present files, None for absent ones and
    ``json.dumps(rows, indent=2, sort_keys=True)``. The oracle imports no
    production code.
    """

    def oracle(base: str, files: dict[str, str]) -> bytes:
        out = Path(base)
        rows: list[dict[str, Any]] = []
        for name in ("guards", "mermaid", "plan"):
            path = out / f"{name}.exit"
            exists = str(path) in files
            content = files[str(path)].strip() if exists else None
            rows.append(
                {
                    "content": content,
                    "exit_file_absent": not exists,
                    "name": name,
                    "path": str(path),
                }
            )
        return (json.dumps(rows, indent=2, sort_keys=True) + "\n").encode()

    for base, files in (
        (
            "/w/pregate-80a2c854",
            {
                "/w/pregate-80a2c854/guards.exit": " 0\n",
                "/w/pregate-80a2c854/mermaid.exit": "",
                "/w/pregate-80a2c854/plan.exit": "1",
            },
        ),
        ("/w/pregate-eaae5f0", {"/w/pregate-eaae5f0/plan.exit": "2\n"}),
        ("/w/x/", {}),
    ):
        assert tool.exit_read_document(
            tool.exit_read_rows(base, files.get)
        ) == oracle(base, files)


def rvw03_results() -> dict[str, Any]:
    """The eleven results the RVW-03 probe sets, in the shape it prints."""
    return {
        "P1_forged_grant_unregistered_approvers": "REFUSED:GRANT_NOT_REGISTERED",
        "P2_workload_principal_as_approver_at_grant": "AUTHORIZED",
        "P2_grant_signature_has_requester_param": False,
        "P3_expired_grant_with_caller_backdated_at": "REFUSED:GRANT_EXPIRED",
        "P3_grant_at_caller_future_dated": "AUTHORIZED",
        "P4_ttl_16min": "REFUSED:ValueError",
        "P4_renew_api_present": True,
        "P5_expiry_boundary_exact": "REFUSED:GRANT_EXPIRED",
        "P5_revoked": "REFUSED:GRANT_REVOKED",
        "X1_capability_outside_scope": "REFUSED:CAPABILITY_DENIED",
        "X2_grant_has_named_capabilities_field": False,
    }


def test_rvw03_outcome(tool: Any) -> None:
    assert tool.rvw03_outcome(None) == "AUTHORIZED"
    assert tool.rvw03_outcome("GRANT_NOT_REGISTERED") == "REFUSED:GRANT_NOT_REGISTERED"
    for bad in ("", 0, True, b"x", [], {}):
        with pytest.raises(ValueError):
            tool.rvw03_outcome(bad)


def test_requester_parameter_present(tool: Any) -> None:
    assert tool.requester_parameter_present(["self", "requester", "at"]) is True
    assert tool.requester_parameter_present(["self", "at"]) is False
    assert tool.requester_parameter_present([]) is False
    for bad in (
        None,
        "requester",
        ("requester",),
        ["requester", ""],
        ["requester", 0],
        [True],
    ):
        with pytest.raises(ValueError):
            tool.requester_parameter_present(bad)


def test_renew_api_present(tool: Any) -> None:
    assert tool.renew_api_present(["grant", "renew_grant"]) is True
    assert tool.renew_api_present(["grant", "extend_ttl"]) is True
    assert tool.renew_api_present(["grant", "revoke"]) is False
    assert tool.renew_api_present([]) is False
    for bad in (None, "renew", ["renew", ""], ["renew", 0], [False]):
        with pytest.raises(ValueError):
            tool.renew_api_present(bad)


def test_rvw03_ttl_outcome(tool: Any) -> None:
    assert tool.rvw03_ttl_outcome(True) == "CONSTRUCTED"
    assert tool.rvw03_ttl_outcome(False) == "REFUSED:ValueError"
    for bad in (None, 0, 1, "true", [], {}):
        with pytest.raises(ValueError):
            tool.rvw03_ttl_outcome(bad)


def test_rvw03_document(tool: Any) -> None:
    results = rvw03_results()
    assert tool.rvw03_document(results) == encode(results)
    assert tool.rvw03_document(dict(reversed(list(results.items())))) == encode(results)
    without_key = dict(results)
    without_key.pop("P5_revoked")
    for bad in (
        None,
        [],
        {},
        {**results, "extra": "AUTHORIZED"},
        without_key,
        {**results, "P1_forged_grant_unregistered_approvers": ""},
        {**results, "P1_forged_grant_unregistered_approvers": "AUTHORIZED "},
        {**results, "P1_forged_grant_unregistered_approvers": "REFUSED"},
        {**results, "P1_forged_grant_unregistered_approvers": "REFUSED:"},
        {**results, "P1_forged_grant_unregistered_approvers": "REFUSED:two words"},
        {**results, "P1_forged_grant_unregistered_approvers": True},
        {**results, "P2_workload_principal_as_approver_at_grant": 0},
        {**results, "P2_grant_signature_has_requester_param": "false"},
        {**results, "P2_grant_signature_has_requester_param": 0},
        {**results, "P4_renew_api_present": 1},
        {**results, "P4_ttl_16min": "CONSTRUCTEDX"},
        {**results, "P4_ttl_16min": True},
    ):
        with pytest.raises(ValueError):
            tool.rvw03_document(bad)


def test_rvw03_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the RVW-03 probe, row 177.

    The oracle transcribes the expressions of
    rvw03-audit-20261012/probe.py: ``"AUTHORIZED"`` or ``"REFUSED:" +
    e.reason_code`` from ``outcome``, ``"requester" in
    ctl.grant.__code__.co_varnames``, ``any("renew" in n or "extend" in n for
    n in dir(ctl))``, the try/except around the sixteen-minute grant and
    ``json.dumps(results, indent=2, sort_keys=True)``. It imports no
    production code.
    """

    def oracle_outcome(error: str | None) -> str:
        if error is None:
            return "AUTHORIZED"
        return "REFUSED:" + error

    for error in (None, "A", "GRANT_EXPIRED", "ValueError"):
        assert tool.rvw03_outcome(error) == oracle_outcome(error)

    for names in ([], ["requester"], ["self", "at"], ["requester", "x"]):
        assert tool.requester_parameter_present(names) == ("requester" in names)
    for names in ([], ["renew"], ["extend_grant"], ["revoke", "renewed"]):
        assert tool.renew_api_present(names) == any(
            "renew" in name or "extend" in name for name in names
        )

    for constructed in (True, False):
        expected = "CONSTRUCTED" if constructed else "REFUSED:ValueError"
        assert tool.rvw03_ttl_outcome(constructed) == expected

    results = rvw03_results()
    assert tool.rvw03_document(results) == (
        json.dumps(results, indent=2, sort_keys=True) + "\n"
    ).encode()


FUSEKI_SCOPE = "READ_ONLY_ARTIFACT_ID; not an executed bootstrap"


def _fuseki_lock(digest: str = "a" * 64) -> dict[str, Any]:
    return {
        "services": [
            {"id": "postgres", "build": {"output_sha256": "0" * 64}},
            {"id": "fuseki", "build": {"output_sha256": digest}},
        ]
    }


def test_fuseki_expected_image_id(tool: Any) -> None:
    assert tool.fuseki_expected_image_id(_fuseki_lock()) == "sha256:" + "a" * 64
    assert (
        tool.fuseki_expected_image_id(_fuseki_lock("0123456789abcdef" * 4))
        == "sha256:" + "0123456789abcdef" * 4
    )
    for bad in (
        None,
        [],
        {},
        {"services": []},
        {"services": {}},
        {"services": [None]},
        {"services": [{"id": "fuseki"}]},
        {"services": [{"id": "", "build": {"output_sha256": "a" * 64}}]},
        {"services": [{"id": 1, "build": {"output_sha256": "a" * 64}}]},
        {"services": [{"id": "fuseki", "build": {}}]},
        {"services": [{"id": "fuseki", "build": {"output_sha256": "A" * 64}}]},
        {"services": [{"id": "fuseki", "build": {"output_sha256": "a" * 63}}]},
        {"services": [{"id": "fuseki", "build": {"output_sha256": "g" * 64}}]},
        {"services": [{"id": "fuseki", "build": {"output_sha256": 1}}]},
        {"services": [{"id": "other", "build": {"output_sha256": "a" * 64}}]},
        {
            "services": [
                {"id": "fuseki", "build": {"output_sha256": "a" * 64}},
                {"id": "fuseki", "build": {"output_sha256": "a" * 64}},
            ]
        },
    ):
        with pytest.raises(ValueError):
            tool.fuseki_expected_image_id(bad)


def test_fuseki_identity(tool: Any) -> None:
    lock = _fuseki_lock()
    expected = "sha256:" + "a" * 64
    assert tool.fuseki_identity(lock, expected) == {
        "expected_image_id": expected,
        "observed_image_id": expected,
        "scope": FUSEKI_SCOPE,
        "status": "PASS",
    }
    other = "sha256:" + "b" * 64
    assert tool.fuseki_identity(lock, other) == {
        "expected_image_id": expected,
        "observed_image_id": other,
        "scope": FUSEKI_SCOPE,
        "status": "FAIL",
    }
    for bad in (None, 0, False, b"sha256:x", "", " sha256:x", "sha256:x ", "sh a", "x\n"):
        with pytest.raises(ValueError):
            tool.fuseki_identity(lock, bad)
    with pytest.raises(ValueError):
        tool.fuseki_identity(None, expected)


def test_fuseki_identity_document(tool: Any) -> None:
    row = {
        "expected_image_id": "sha256:" + "a" * 64,
        "observed_image_id": "sha256:" + "b" * 64,
        "scope": FUSEKI_SCOPE,
        "status": "FAIL",
    }
    assert tool.fuseki_identity_document(row) == encode(row)
    same = dict(
        row, observed_image_id=row["expected_image_id"], status="PASS"
    )
    assert tool.fuseki_identity_document(same) == encode(same)
    for bad in (
        None,
        [],
        {},
        {key: row[key] for key in row if key != "status"},
        dict(row, extra=0),
        dict(row, status="pass"),
        dict(row, status=1),
        dict(row, expected_image_id=""),
        dict(row, observed_image_id=""),
        dict(row, scope=""),
        dict(row, scope="OTHER"),
        dict(row, status="PASS"),
        dict(same, status="FAIL"),
    ):
        with pytest.raises(ValueError):
            tool.fuseki_identity_document(bad)


def test_fuseki_identity_exit_code(tool: Any) -> None:
    base = {
        "expected_image_id": "sha256:" + "a" * 64,
        "observed_image_id": "sha256:" + "a" * 64,
        "scope": FUSEKI_SCOPE,
    }
    assert tool.fuseki_identity_exit_code(dict(base, status="PASS")) == 0
    assert (
        tool.fuseki_identity_exit_code(
            dict(base, observed_image_id="sha256:" + "b" * 64, status="FAIL")
        )
        == 1
    )
    for bad in (
        None,
        dict(base),
        dict(base, status="PASS", observed_image_id="sha256:" + "b" * 64),
        dict(base, status="OK"),
    ):
        with pytest.raises(ValueError):
            tool.fuseki_identity_exit_code(bad)


def test_fuseki_identity_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the local Fuseki identity check, row 174.

    The oracle transcribes
    repair0049c7/resume-20261007T1128/check_local_fuseki_identity.py:
    ``next(s for s in lock['services'] if s['id'] == 'fuseki')``,
    ``'sha256:' + entry['build']['output_sha256']``, the PASS/FAIL comparison
    with the stripped docker observation, the printed document
    ``json.dumps({...}, indent=2, sort_keys=True)`` and ``sys.exit(0 if
    observed == expected else 1)``. It imports no production code.
    """

    def oracle(
        lock: dict[str, Any], observed: str
    ) -> tuple[str, dict[str, Any], str, int]:
        entry = next(s for s in lock["services"] if s["id"] == "fuseki")
        expected = "sha256:" + entry["build"]["output_sha256"]
        document = {
            "status": "PASS" if observed == expected else "FAIL",
            "expected_image_id": expected,
            "observed_image_id": observed,
            "scope": "READ_ONLY_ARTIFACT_ID; not an executed bootstrap",
        }
        return (
            expected,
            document,
            json.dumps(document, indent=2, sort_keys=True),
            0 if observed == expected else 1,
        )

    for digest in ("a" * 64, "0123456789abcdef" * 4):
        lock = _fuseki_lock(digest)
        for observed in ("sha256:" + digest, "sha256:" + "f" * 64, "docker-error"):
            expected, document, text, code = oracle(lock, observed)
            row = tool.fuseki_identity(lock, observed)
            assert row["expected_image_id"] == expected
            assert row == document
            assert tool.fuseki_identity_document(row).decode() == text + "\n"
            assert tool.fuseki_identity_exit_code(row) == code


RED_PROBE_SEALED = ["evt-del-B", "evt-del-a", "evt-del-c"]


def _red_probe_digest(ids: list[str]) -> str:
    return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def test_receipt_event_ids_digest(tool: Any) -> None:
    for ids in (
        RED_PROBE_SEALED,
        [],
        ["z"],
        ["evt-del-B", "evt-del-a", "evt-del-c", "evt-del-d"],
        ["non ASCII \u00e8", "evt-del-a"],
    ):
        assert tool.receipt_event_ids_digest(ids) == _red_probe_digest(ids)
    for bad in (None, {}, "", "evt-del-a", [1], [""], ["a", 1], ("a",), ["a", None]):
        with pytest.raises(ValueError):
            tool.receipt_event_ids_digest(bad)


def test_receipt_case_event_ids(tool: Any) -> None:
    assert tool.receipt_case_event_ids(RED_PROBE_SEALED) == {
        "canonical": RED_PROBE_SEALED,
        "middle_swap": ["evt-del-a", "evt-del-B", "evt-del-c"],
        "foreign_nonfinal": ["evt-del-FOREIGN", "evt-del-a", "evt-del-c"],
        "omission": ["evt-del-B", "evt-del-c"],
        "addition": RED_PROBE_SEALED + ["evt-del-d"],
        "duplication": ["evt-del-B", "evt-del-B", "evt-del-c"],
    }
    other = ["e3", "e1", "e2"]
    cases = tool.receipt_case_event_ids(other)
    assert cases["canonical"] == other
    assert cases["addition"] == other + ["evt-del-d"]
    assert cases["middle_swap"] == ["evt-del-a", "evt-del-B", "evt-del-c"]
    for bad in (None, {}, "", [1], [""], ["a", None], ("a",)):
        with pytest.raises(ValueError):
            tool.receipt_case_event_ids(bad)


def test_receipt_probe_memory(tool: Any) -> None:
    assert tool.receipt_probe_memory(RED_PROBE_SEALED) == {
        "status": "PRESENT",
        "journalCheckpoints": {
            "entries": 3,
            "max_deletion_epoch": 9,
            "last_event_id": "evt-del-c",
            "event_ids_digest": _red_probe_digest(RED_PROBE_SEALED),
        },
        "deletionEpochs": {"journal_max": 9, "metadata_max": 9},
        "liveItems": {"count": 2, "ids_digest": "b" * 64, "scope_digest": "c" * 64},
    }
    other = tool.receipt_probe_memory(["x", "y", "z"])
    assert other["journalCheckpoints"]["event_ids_digest"] == _red_probe_digest(
        ["x", "y", "z"]
    )
    assert other["journalCheckpoints"]["entries"] == 3
    assert other["journalCheckpoints"]["last_event_id"] == "evt-del-c"
    for bad in (None, {}, "", [1], [""], ["a", None]):
        with pytest.raises(ValueError):
            tool.receipt_probe_memory(bad)


def test_receipt_probe_gate(tool: Any) -> None:
    expected = {
        "projection_drift_or_stale_deletion_epoch": {
            "pass": True,
            "detail": {
                "journal_max": 9,
                "metadata_max": 9,
                "missing_live": [],
                "version_drift": [],
            },
        },
        "watermark": {"pass": True, "detail": {"index_items": 2, "live_metadata_items": 2}},
    }
    gate = tool.receipt_probe_gate()
    assert gate == expected
    assert tool.receipt_probe_gate() == gate
    assert tool.receipt_probe_gate() is not gate
    gate["watermark"]["detail"]["index_items"] = 0
    gate["projection_drift_or_stale_deletion_epoch"]["detail"]["missing_live"].append(
        "evt"
    )
    fresh = tool.receipt_probe_gate()
    assert fresh == expected
    assert fresh["watermark"]["detail"]["index_items"] == 2
    assert fresh["projection_drift_or_stale_deletion_epoch"]["detail"][
        "missing_live"
    ] == []


def test_receipt_probe_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the receipt probe of 0049, row 175.

    The oracle transcribes repair0049c8/red_probe.py: the sealed list, the
    digest ``hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode())``,
    the memory document, the recovery gate and the six counterexample cases.
    It imports no production code and never imports the 0049 agent.
    """

    def oracle(sealed: list[str]) -> tuple[Any, dict[str, Any], dict[str, Any], dict[str, Any]]:
        def digest(ids: list[str]) -> str:
            return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
        memory = {
            "status": "PRESENT",
            "journalCheckpoints": {
                "entries": 3,
                "max_deletion_epoch": 9,
                "last_event_id": "evt-del-c",
                "event_ids_digest": digest(sealed),
            },
            "deletionEpochs": {"journal_max": 9, "metadata_max": 9},
            "liveItems": {"count": 2, "ids_digest": "b" * 64, "scope_digest": "c" * 64},
        }
        gate = {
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
        cases = {
            "canonical": sealed,
            "middle_swap": ["evt-del-a", "evt-del-B", "evt-del-c"],
            "foreign_nonfinal": ["evt-del-FOREIGN", "evt-del-a", "evt-del-c"],
            "omission": ["evt-del-B", "evt-del-c"],
            "addition": sealed + ["evt-del-d"],
            "duplication": ["evt-del-B", "evt-del-B", "evt-del-c"],
        }
        return digest, memory, gate, cases

    for sealed in (
        RED_PROBE_SEALED,
        ["s1"],
        ["s3", "s1", "s2", "s0"],
        ["non ASCII \u00e8", "x"],
    ):
        digest, memory, gate, cases = oracle(sealed)
        assert tool.receipt_event_ids_digest(sealed) == digest(sealed)
        assert tool.receipt_probe_memory(sealed) == memory
        assert tool.receipt_probe_gate() == gate
        assert tool.receipt_case_event_ids(sealed) == cases


CYCLE11_CODE_HEAD = "c03073f7dfad399f6e07ae45ac9a8780ee0f8f97"
CYCLE11_ARGV_REQUEST = "1ffdbaaf23a82753df87c136989c51e23bffe40b"
CYCLE11_INOTIFY_REQUEST = "3b1ecc02b8e732ee8d2bdc5c9a5c8b64385aa56c"


def _cycle11_record() -> dict[str, Any]:
    """Synthetic REM-0063 cycle-11 record that satisfies every comparison."""
    role_history = [
        {
            "request_id": "OCOR-DEV-REM-0063-bbb-pre",
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "b" * 40,
            "agent": "Codex",
            "model": "gpt-6.3-astra",
            "provider": "OpenAI",
            "reserve": False,
        }
    ]
    return {
        "implementer": {
            "agent": "Grok Build",
            "model": "grok-4.7",
            "provider": "xAI",
            "scope": "unit",
        },
        "roles": {
            "implementers": [
                {
                    "agent": "Grok Build",
                    "model": "grok-4.7",
                    "provider": "xAI",
                    "scope": "unit",
                },
                {
                    "agent": "Codex",
                    "model": "gpt-6.3-astra",
                    "provider": "OpenAI",
                    "scope": "unit",
                },
            ],
            "verifier_excluded_providers": ["xAI", "OpenAI", "Anthropic"],
            "preventive_reviewer": {"provider": "Anthropic"},
            "preventive_review_history": role_history,
            "final_verifier": {"provider": "Moonshot AI"},
        },
        "preventive_review_history": [
            {
                "request_id": "OCOR-DEV-REM-0063-bbb-pre",
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "b" * 40,
                "reviewer": {
                    "agent": "Codex",
                    "model": "gpt-6.3-astra",
                    "provider": "OpenAI",
                    "reserve": False,
                },
            }
        ],
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "status": "CANDIDATE",
        "repair_cycle_11": {
            "record_alignment": {
                "code_head": CYCLE11_CODE_HEAD,
                "decisions_marked": [
                    "REM-0063-CYCLE10-LANE-ARGV-LIMIT",
                    "REM-0063-CYCLE10-INOTIFY-INSTANCES",
                ],
                "commit_3ae28472": {
                    "campaign_red": {
                        "campaign": "8037040f14cc-1794928763",
                        "status": "FAIL",
                    }
                },
                "git_diff_check": {"exit_code": 0},
            }
        },
        "repair_cycle_10": {
            "lane_argv_decision_request": {
                "status": "DECIDED_AND_APPLIED",
                "adopted_option": "1",
                "commit": CYCLE11_ARGV_REQUEST,
                "sha256": "1" * 64,
            },
            "inotify_instances_decision": {
                "status": "DECIDED_AND_APPLIED",
                "adopted_option": "1",
                "request_commit": CYCLE11_INOTIFY_REQUEST,
                "request_sha256": "2" * 64,
            },
            "decisions_applied": [
                {
                    "id": "REM-0063-CYCLE10-LANE-ARGV-LIMIT adopted",
                    "adopted_options": ["1"],
                    "request_commit": CYCLE11_ARGV_REQUEST,
                    "request_sha256": "1" * 64,
                },
                {
                    "id": "REM-0063-CYCLE10-INOTIFY-INSTANCES adopted",
                    "adopted_options": ["1"],
                    "request_commit": CYCLE11_INOTIFY_REQUEST,
                    "request_sha256": "2" * 64,
                },
            ],
        },
    }


def _cycle11_oracle(record: dict[str, Any], head: str) -> tuple[int, list[str]]:
    """Transcription of rem-0063/cycle11/role_scan_cycle11.py, without the tool."""
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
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

    excluded = set(record["roles"]["verifier_excluded_providers"])
    implementer_providers = {item.get("provider") for item in listed}
    reviewer_providers = {
        item["provider"] for item in record["roles"]["preventive_review_history"]
    }
    reviewer_providers.add(record["roles"]["preventive_reviewer"]["provider"])
    assigned = record["roles"]["final_verifier"]["provider"]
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

    history = record["preventive_review_history"]
    role_history = record["roles"]["preventive_review_history"]
    by_request = {}
    for item in role_history:
        compared[0] += 1
        if item["request_id"] in by_request:
            errors.append(f"duplicate role history {item['request_id']}")
        by_request[item["request_id"]] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        request_id = item["request_id"]
        if request_id in seen:
            errors.append(f"duplicate history request {request_id}")
        seen.add(request_id)
        other = by_request.get(request_id)
        if other is None:
            errors.append(f"history request {request_id} missing from roles")
            continue
        same(f"history {request_id} result", item["result"], other["result"])
        same(
            f"history {request_id} reviewed_head",
            item["reviewed_head"],
            other["reviewed_head"],
        )
        reviewer = item["reviewer"]
        for label in ("agent", "model", "provider", "reserve"):
            same(f"history {request_id} {label}", reviewer[label], other[label])
    same("history request ids", set(by_request), seen)

    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", record["status"], "CANDIDATE")

    alignment = record["repair_cycle_11"]["record_alignment"]
    same("alignment code head", alignment["code_head"], CYCLE11_CODE_HEAD)
    same("argv head", head, CYCLE11_CODE_HEAD)
    lane = record["repair_cycle_10"]["lane_argv_decision_request"]
    inotify = record["repair_cycle_10"]["inotify_instances_decision"]
    applied = {
        item["id"].split(" ", 1)[0]: item
        for item in record["repair_cycle_10"]["decisions_applied"]
    }
    same("lane status", lane["status"], "DECIDED_AND_APPLIED")
    same("lane option", lane["adopted_option"], "1")
    same("lane request", lane["commit"], CYCLE11_ARGV_REQUEST)
    argv = applied["REM-0063-CYCLE10-LANE-ARGV-LIMIT"]
    same("lane applied option", argv["adopted_options"], ["1"])
    same("lane applied request", argv["request_commit"], lane["commit"])
    same("lane applied sha", argv["request_sha256"], lane["sha256"])
    same("inotify status", inotify["status"], "DECIDED_AND_APPLIED")
    same("inotify option", inotify["adopted_option"], "1")
    same("inotify request", inotify["request_commit"], CYCLE11_INOTIFY_REQUEST)
    note = applied["REM-0063-CYCLE10-INOTIFY-INSTANCES"]
    same("inotify applied option", note["adopted_options"], ["1"])
    same("inotify applied request", note["request_commit"], inotify["request_commit"])
    same("inotify applied sha", note["request_sha256"], inotify["request_sha256"])
    same(
        "decisions marked",
        alignment["decisions_marked"],
        [
            "REM-0063-CYCLE10-LANE-ARGV-LIMIT",
            "REM-0063-CYCLE10-INOTIFY-INSTANCES",
        ],
    )
    same(
        "campaign red id",
        alignment["commit_3ae28472"]["campaign_red"]["campaign"],
        "8037040f14cc-1794928763",
    )
    same(
        "campaign red status",
        alignment["commit_3ae28472"]["campaign_red"]["status"],
        "FAIL",
    )
    same("diff check exit", alignment["git_diff_check"]["exit_code"], 0)
    return compared[0], errors


def test_role_scan_cycle11(tool: Any) -> None:
    record = _cycle11_record()
    result = tool.role_scan_cycle11(record, CYCLE11_CODE_HEAD)
    assert result == {
        "head": CYCLE11_CODE_HEAD,
        "compared_fields": _cycle11_oracle(record, CYCLE11_CODE_HEAD)[0],
        "errors": [],
    }
    assert tool.CYCLE11_CODE_HEAD == CYCLE11_CODE_HEAD
    assert tool.CYCLE11_ARGV_REQUEST == CYCLE11_ARGV_REQUEST
    assert tool.CYCLE11_INOTIFY_REQUEST == CYCLE11_INOTIFY_REQUEST


def test_role_scan_cycle11_rejects_malformed_input(tool: Any) -> None:
    record = _cycle11_record()
    for bad_record in (None, {}, [], "", 3, {"implementer": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle11(bad_record, CYCLE11_CODE_HEAD)
    for bad_head in (None, "", 3, ["a"]):
        with pytest.raises(ValueError):
            tool.role_scan_cycle11(record, bad_head)
    broken = _cycle11_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle11(broken, CYCLE11_CODE_HEAD)
    broken = _cycle11_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle11(broken, CYCLE11_CODE_HEAD)
    broken = _cycle11_record()
    broken["repair_cycle_10"]["decisions_applied"][0]["id"] = 7
    with pytest.raises(ValueError):
        tool.role_scan_cycle11(broken, CYCLE11_CODE_HEAD)


def test_role_scan_cycle11_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 286.

    The oracle transcribes rem-0063/cycle11/role_scan_cycle11.py: the same
    comparisons over implementer, roles, review history, claims and record
    alignment. It imports no production code and never runs the source.
    """
    record = _cycle11_record()
    assert tool.role_scan_cycle11(record, CYCLE11_CODE_HEAD)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("implementer", "model"), "grok-4.6"),
        (("roles", "verifier_excluded_providers"), ["OpenAI", "Anthropic"]),
        (("preventive_review_history", 0, "reviewer", "reserve"), True),
        (("preventive_review_history", 0, "result"), "PASS"),
        (("claims", "E2"), 1),
        (("status",), "VERIFIED"),
        (("repair_cycle_11", "record_alignment", "code_head"), "0" * 40),
        (("repair_cycle_10", "lane_argv_decision_request", "commit"), "3" * 40),
        (
            ("repair_cycle_11", "record_alignment", "decisions_marked"),
            ["REM-0063-CYCLE10-INOTIFY-INSTANCES", "REM-0063-CYCLE10-LANE-ARGV-LIMIT"],
        ),
        (
            ("repair_cycle_11", "record_alignment", "commit_3ae28472", "campaign_red", "status"),
            "PASS",
        ),
        (("repair_cycle_11", "record_alignment", "git_diff_check", "exit_code"), 1),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle11_oracle(changed, CYCLE11_CODE_HEAD)
        result = tool.role_scan_cycle11(changed, CYCLE11_CODE_HEAD)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path

    wrong_head = tool.role_scan_cycle11(record, "0" * 40)
    assert wrong_head["errors"] == _cycle11_oracle(record, "0" * 40)[1]
    assert wrong_head["errors"] == [
        "argv head disagrees: "
        "'0000000000000000000000000000000000000000' != "
        "'c03073f7dfad399f6e07ae45ac9a8780ee0f8f97'"
    ]


CYCLE12_REQUEST = "OCOR-DEV-REM-0063-88ce3e0f2c59-pre"
CYCLE12_REVIEWED = "88ce3e0f2c59392a1e92b0e5e9b99ce278ac0906"
CYCLE12_OUTCOME = "d73e3da48da111a1093aee70cb55f7c270798a787a8308b9b16987b795ea5859"
CYCLE12_FINGERPRINT = "43fdba6d6bfd93bd215ea37cc3d28ea462341839"
CYCLE12_GREEN = "b1cd08324fa3f64a2c5f95fd4c4a9596a9c302ac"
CYCLE12_PRODUCTION_BRANCH = "5ffc19bddca6bf0176575191e6bc3f0d4ea717d8"


def _cycle12_record() -> dict[str, Any]:
    """Synthetic REM-0063 cycle-12 record that satisfies every comparison."""
    implementer = {
        "agent": "Grok Build",
        "model": "grok-4.7",
        "provider": "xAI",
        "scope": f"evidence at {CYCLE12_GREEN}",
    }
    reviewer = {
        "agent": "Cursor CLI",
        "model": "cursor-grok-4.6-xhigh",
        "provider": "xAI",
        "reserve": True,
        "request_id": CYCLE12_REQUEST,
        "status": "NO_BLOCKING_FINDINGS",
    }
    return {
        "implementer": implementer,
        "commit": CYCLE12_FINGERPRINT,
        "roles": {
            "implementers": [
                implementer,
                {
                    "agent": "Codex",
                    "model": "gpt-6.3-astra",
                    "provider": "OpenAI",
                    "scope": "unit",
                },
            ],
            "preventive_reviewer": reviewer,
            "historical_preventive_reviewer_before_cycle12_record": {
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
            },
            "final_verifier": {
                "agent": "Claude Code",
                "model": "claude-opus-5-5",
                "provider": "Anthropic",
            },
            "verifier_excluded_providers": ["xAI", "OpenAI"],
            "preventive_review_history": [
                {
                    "request_id": CYCLE12_REQUEST,
                    "result": "NO_BLOCKING_FINDINGS",
                    "reviewed_head": CYCLE12_REVIEWED,
                    "agent": "Cursor CLI",
                    "model": "cursor-grok-4.6-xhigh",
                    "provider": "xAI",
                    "reserve": True,
                    "outcome_sha256": CYCLE12_OUTCOME,
                }
            ],
        },
        "preventive_review_history": [
            {
                "request_id": CYCLE12_REQUEST,
                "result": "NO_BLOCKING_FINDINGS",
                "reviewed_head": CYCLE12_REVIEWED,
                "reviewer": {
                    "agent": "Cursor CLI",
                    "model": "cursor-grok-4.6-xhigh",
                    "provider": "xAI",
                    "reserve": True,
                },
                "outcome_sha256": CYCLE12_OUTCOME,
            }
        ],
        "repair_cycle_11": {
            "preventive_review": {
                "request_id": CYCLE12_REQUEST,
                "result": "NO_BLOCKING_FINDINGS",
                "reviewed_head": CYCLE12_REVIEWED,
                "outcome_sha256": CYCLE12_OUTCOME,
            },
            "record_alignment": {
                "code_head": CYCLE11_CODE_HEAD,
                "git_diff_check": {"exit_code": 0},
            },
        },
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "status": "CANDIDATE",
        "repair_cycle_12": {
            "visit_key": "(node, base, registry identity)",
            "vf008": "TRACKED_NOT_FIXED",
            "qualifying_campaign": "NOT_EXECUTED",
            "green": {
                "commit": CYCLE12_GREEN,
                "production_unmoved": True,
                "production_branch": CYCLE12_PRODUCTION_BRANCH,
            },
        },
    }


def _cycle12_oracle(record: dict[str, Any]) -> tuple[int, list[str]]:
    """Transcription of rem-0063/cycle12/role_scan_cycle12.py, without the tool."""
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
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
    same("fingerprint commit", record.get("commit"), CYCLE12_FINGERPRINT)
    same("scope names the green", CYCLE12_GREEN in implementer.get("scope", ""), True)

    reviewer = record["roles"]["preventive_reviewer"]
    same("reviewer.agent", reviewer.get("agent"), "Cursor CLI")
    same("reviewer.model", reviewer.get("model"), "cursor-grok-4.6-xhigh")
    same("reviewer.provider", reviewer.get("provider"), "xAI")
    same("reviewer.reserve", reviewer.get("reserve"), True)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12_REQUEST)
    same("reviewer.status", reviewer.get("status"), "NO_BLOCKING_FINDINGS")

    historical = record["roles"]["historical_preventive_reviewer_before_cycle12_record"]
    same("historical reviewer model", historical.get("model"), "claude-fable-5-2")
    same("historical reviewer provider", historical.get("provider"), "Anthropic")

    verifier = record["roles"]["final_verifier"]
    same("verifier.agent", verifier.get("agent"), "Claude Code")
    same("verifier.model", verifier.get("model"), "claude-opus-5-5")
    same("verifier.provider", verifier.get("provider"), "Anthropic")
    same(
        "verifier differs from reviewer",
        verifier.get("provider") != reviewer.get("provider"),
        True,
    )

    excluded = set(record["roles"]["verifier_excluded_providers"])
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request = {
        item["request_id"]: item
        for item in record["roles"]["preventive_review_history"]
    }
    top = {item["request_id"]: item for item in record["preventive_review_history"]}
    same("history ids", set(by_request), set(top))
    same("cycle11 request in roles history", CYCLE12_REQUEST in by_request, True)
    role_item = by_request[CYCLE12_REQUEST]
    top_item = top[CYCLE12_REQUEST]
    same("history result", role_item["result"], "NO_BLOCKING_FINDINGS")
    same("history result matches", role_item["result"], top_item["result"])
    same("history head", role_item["reviewed_head"], CYCLE12_REVIEWED)
    same("history head matches", role_item["reviewed_head"], top_item["reviewed_head"])
    same("history agent", role_item["agent"], top_item["reviewer"]["agent"])
    same("history model", role_item["model"], top_item["reviewer"]["model"])
    same("history provider", role_item["provider"], top_item["reviewer"]["provider"])
    same("history reserve", role_item["reserve"], top_item["reviewer"]["reserve"])
    same("outcome sha", top_item["outcome_sha256"], CYCLE12_OUTCOME)
    prior = record["repair_cycle_11"]["preventive_review"]
    same("cycle11 block request", prior["request_id"], CYCLE12_REQUEST)
    same("cycle11 block result", prior["result"], "NO_BLOCKING_FINDINGS")
    same("cycle11 block head", prior["reviewed_head"], CYCLE12_REVIEWED)
    same("cycle11 block outcome", prior["outcome_sha256"], CYCLE12_OUTCOME)

    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", record["status"], "CANDIDATE")

    cycle12 = record["repair_cycle_12"]
    same("visit key", cycle12["visit_key"], "(node, base, registry identity)")
    same("vf008", cycle12["vf008"], "TRACKED_NOT_FIXED")
    same("campaign", cycle12["qualifying_campaign"], "NOT_EXECUTED")
    same("green", cycle12["green"]["commit"], CYCLE12_GREEN)
    same("production unmoved", cycle12["green"]["production_unmoved"], True)
    same(
        "production branch",
        cycle12["green"]["production_branch"],
        CYCLE12_PRODUCTION_BRANCH,
    )
    same(
        "cycle11 code head",
        record["repair_cycle_11"]["record_alignment"]["code_head"],
        CYCLE11_CODE_HEAD,
    )
    same(
        "cycle11 diff exit",
        record["repair_cycle_11"]["record_alignment"]["git_diff_check"]["exit_code"],
        0,
    )
    return compared[0], errors


def test_role_scan_cycle12(tool: Any) -> None:
    record = _cycle12_record()
    result = tool.role_scan_cycle12(record)
    assert result == {
        "compared_fields": _cycle12_oracle(record)[0],
        "errors": [],
    }
    assert tool.CYCLE12_REQUEST == CYCLE12_REQUEST
    assert tool.CYCLE12_REVIEWED == CYCLE12_REVIEWED
    assert tool.CYCLE12_OUTCOME == CYCLE12_OUTCOME
    assert tool.CYCLE12_FINGERPRINT == CYCLE12_FINGERPRINT
    assert tool.CYCLE12_GREEN == CYCLE12_GREEN
    assert tool.CYCLE12_PRODUCTION_BRANCH == CYCLE12_PRODUCTION_BRANCH


def test_role_scan_cycle12_rejects_malformed_input(tool: Any) -> None:
    for bad_record in (None, {}, [], "", 3, {"implementer": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12(bad_record)
    broken = _cycle12_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["roles"]["preventive_review_history"][0].pop("request_id")
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["claims"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["repair_cycle_12"]["green"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["roles"]["preventive_review_history"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["preventive_review_history"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)
    broken = _cycle12_record()
    broken["implementer"]["scope"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12(broken)


def test_role_scan_cycle12_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 287.

    The oracle transcribes rem-0063/cycle12/role_scan_cycle12.py: the same
    comparisons over implementer, roles, review history, claims and record
    alignment. It imports no production code and never runs the source.
    """
    record = _cycle12_record()
    assert tool.role_scan_cycle12(record)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("implementer", "model"), "grok-4.6"),
        (("implementer", "scope"), "no green named"),
        (("commit",), "0" * 40),
        (("roles", "preventive_reviewer", "reserve"), False),
        (("roles", "verifier_excluded_providers"), ["OpenAI", "Anthropic"]),
        (("roles", "preventive_review_history", 0, "result"), "BLOCKING_FINDINGS"),
        (("preventive_review_history", 0, "reviewed_head"), "0" * 40),
        (("preventive_review_history", 0, "reviewer", "model"), "cursor-grok-4.6"),
        (("claims", "E1"), 1),
        (("status",), "VERIFIED"),
        (("repair_cycle_11", "preventive_review", "outcome_sha256"), "1" * 64),
        (("repair_cycle_12", "green", "commit"), "0" * 40),
        (("repair_cycle_11", "record_alignment", "code_head"), "0" * 40),
        (("repair_cycle_11", "record_alignment", "git_diff_check", "exit_code"), 1),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle12_oracle(changed)
        result = tool.role_scan_cycle12(changed)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path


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


def _cycle12_review_record() -> dict[str, Any]:
    scope = (
        f"green {CYCLE12_REVIEW_GREEN} and code head {CYCLE12_REVIEW_CODE_HEAD}. "
        "No production file changes in this commit. P5 is not applied. "
        "VF-008 is not corrected. The plan-validator allowlist is not extended."
    )
    implementer = {
        "agent": "Grok Build",
        "model": "grok-4.7",
        "provider": "xAI",
        "scope": scope,
    }
    reviewer = {
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
        "request_id": CYCLE12_REVIEW_REQUEST,
        "status": "BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12_REVIEW_REVIEWED,
        "outcome_sha256": CYCLE12_REVIEW_OUTCOME,
    }
    historical = {
        "agent": "Cursor CLI",
        "model": "cursor-grok-4.6-xhigh",
        "provider": "xAI",
        "reserve": True,
        "request_id": CYCLE12_REVIEW_REQUEST_11,
    }
    verifier = {
        "agent": "Claude Code",
        "model": "claude-opus-5-5",
        "provider": "Anthropic",
        "independence_limits": (
            "same provider as the preventive reviewer, different model"
        ),
    }
    roles_history = [
        {
            "request_id": CYCLE12_REVIEW_REQUEST,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": CYCLE12_REVIEW_REVIEWED,
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "reserve": False,
        },
        {
            "request_id": CYCLE12_REVIEW_REQUEST_11,
            "result": "NO_BLOCKING_FINDINGS",
            "reviewed_head": CYCLE12_REVIEW_REVIEWED_11,
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "reserve": False,
        },
    ]
    top_history = [
        {
            "request_id": CYCLE12_REVIEW_REQUEST,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": CYCLE12_REVIEW_REVIEWED,
            "outcome_sha256": CYCLE12_REVIEW_OUTCOME,
            "reviewer": {
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
            },
        },
        {
            "request_id": CYCLE12_REVIEW_REQUEST_11,
            "result": "NO_BLOCKING_FINDINGS",
            "reviewed_head": CYCLE12_REVIEW_REVIEWED_11,
            "outcome_sha256": CYCLE12_REVIEW_OUTCOME_11,
            "reviewer": {
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
            },
        },
    ]
    return {
        "commit": CYCLE12_REVIEW_FINGERPRINT,
        "implementer": implementer,
        "roles": {
            "implementers": [dict(implementer)],
            "preventive_reviewer": reviewer,
            "historical_preventive_reviewer_before_cycle12_review_disposal": historical,
            "final_verifier": verifier,
            "verifier_excluded_providers": ["xAI", "OpenAI", "Google"],
            "preventive_review_history": roles_history,
        },
        "preventive_review_history": top_history,
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "status": "CANDIDATE",
        "repair_cycle_11": {
            "preventive_review": {
                "request_id": CYCLE12_REVIEW_REQUEST_11,
                "result": "NO_BLOCKING_FINDINGS",
                "reviewed_head": CYCLE12_REVIEW_REVIEWED_11,
                "outcome_sha256": CYCLE12_REVIEW_OUTCOME_11,
            },
            "record_alignment": {
                "code_head": CYCLE12_REVIEW_CODE11,
                "git_diff_check": {"exit_code": 0},
            },
        },
        "repair_cycle_12": {
            "visit_key": "(node, base, registry identity)",
            "vf008": "TRACKED_NOT_FIXED",
            "qualifying_campaign": "NOT_EXECUTED",
            "green": {
                "commit": CYCLE12_REVIEW_GREEN,
                "production_unmoved": True,
                "production_branch": CYCLE12_REVIEW_PRODUCTION_BRANCH,
            },
            "red": {
                "schema_graph": {
                    "raw_sha256": CYCLE12_REVIEW_SCHEMA_RED,
                    "commit": CYCLE12_REVIEW_SCHEMA_COMMIT,
                }
            },
            "review_disposal": {
                "head": CYCLE12_REVIEW_CODE_HEAD,
                "drift": {"status": "FAIL", "drifted_inputs": 3},
            },
        },
    }


def _cycle12_review_oracle(record: dict[str, Any]) -> tuple[int, list[str]]:
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    scope = implementer.get("scope", "")
    same("cycle12 implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    same("fingerprint commit", record.get("commit"), CYCLE12_REVIEW_FINGERPRINT)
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

    reviewer = record["roles"]["preventive_reviewer"]
    same("reviewer.agent", reviewer.get("agent"), "Claude Code")
    same("reviewer.model", reviewer.get("model"), "claude-fable-5-2")
    same("reviewer.provider", reviewer.get("provider"), "Anthropic")
    same("reviewer.reserve", reviewer.get("reserve"), False)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12_REVIEW_REQUEST)
    same("reviewer.status", reviewer.get("status"), "BLOCKING_FINDINGS")
    same("reviewer.head", reviewer.get("reviewed_head"), CYCLE12_REVIEW_REVIEWED)
    same("reviewer.outcome", reviewer.get("outcome_sha256"), CYCLE12_REVIEW_OUTCOME)

    historical = record["roles"][
        "historical_preventive_reviewer_before_cycle12_review_disposal"
    ]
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

    verifier = record["roles"]["final_verifier"]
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
    same("limits name the same provider", "same provider" in limits, True)
    same("limits name a different model", "different model" in limits, True)

    excluded = set(record["roles"]["verifier_excluded_providers"])
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request = {
        item["request_id"]: item for item in record["roles"]["preventive_review_history"]
    }
    top = {item["request_id"]: item for item in record["preventive_review_history"]}
    same("history ids", set(by_request), set(top))
    same("cycle12 request in roles history", CYCLE12_REVIEW_REQUEST in by_request, True)
    same(
        "cycle11 request in roles history", CYCLE12_REVIEW_REQUEST_11 in by_request, True
    )
    same("cycle12 request in top history", CYCLE12_REVIEW_REQUEST in top, True)
    same("cycle11 request in top history", CYCLE12_REVIEW_REQUEST_11 in top, True)
    role_item = by_request[CYCLE12_REVIEW_REQUEST]
    top_item = top[CYCLE12_REVIEW_REQUEST]
    same("history result", role_item["result"], "BLOCKING_FINDINGS")
    same("history result matches", role_item["result"], top_item["result"])
    same("history head", role_item["reviewed_head"], CYCLE12_REVIEW_REVIEWED)
    same("history head matches", role_item["reviewed_head"], top_item["reviewed_head"])
    same("history agent", role_item["agent"], top_item["reviewer"]["agent"])
    same("history model", role_item["model"], top_item["reviewer"]["model"])
    same("history provider", role_item["provider"], top_item["reviewer"]["provider"])
    same("history reserve", role_item["reserve"], top_item["reviewer"]["reserve"])
    same("outcome sha", top_item["outcome_sha256"], CYCLE12_REVIEW_OUTCOME)
    cycle11 = by_request[CYCLE12_REVIEW_REQUEST_11]
    cycle11_top = top[CYCLE12_REVIEW_REQUEST_11]
    same("cycle11 history result", cycle11["result"], "NO_BLOCKING_FINDINGS")
    same("cycle11 history result matches", cycle11["result"], cycle11_top["result"])
    same("cycle11 history head", cycle11["reviewed_head"], CYCLE12_REVIEW_REVIEWED_11)
    same("cycle11 outcome", cycle11_top["outcome_sha256"], CYCLE12_REVIEW_OUTCOME_11)
    prior = record["repair_cycle_11"]["preventive_review"]
    same("cycle11 block request", prior["request_id"], CYCLE12_REVIEW_REQUEST_11)
    same("cycle11 block result", prior["result"], "NO_BLOCKING_FINDINGS")
    same("cycle11 block head", prior["reviewed_head"], CYCLE12_REVIEW_REVIEWED_11)
    same("cycle11 block outcome", prior["outcome_sha256"], CYCLE12_REVIEW_OUTCOME_11)

    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", record["status"], "CANDIDATE")

    cycle12 = record["repair_cycle_12"]
    same("visit key", cycle12["visit_key"], "(node, base, registry identity)")
    same("vf008", cycle12["vf008"], "TRACKED_NOT_FIXED")
    same("campaign", cycle12["qualifying_campaign"], "NOT_EXECUTED")
    same("green", cycle12["green"]["commit"], CYCLE12_REVIEW_GREEN)
    same("production unmoved", cycle12["green"]["production_unmoved"], True)
    same(
        "production branch",
        cycle12["green"]["production_branch"],
        CYCLE12_REVIEW_PRODUCTION_BRANCH,
    )
    schema = cycle12["red"]["schema_graph"]
    same("schema red sha", schema.get("raw_sha256"), CYCLE12_REVIEW_SCHEMA_RED)
    same("schema red commit", schema.get("commit"), CYCLE12_REVIEW_SCHEMA_COMMIT)
    disposal = cycle12["review_disposal"]
    same("disposal head", disposal.get("head"), CYCLE12_REVIEW_CODE_HEAD)
    same("disposal drift", disposal["drift"]["status"], "FAIL")
    same("disposal drift count", disposal["drift"]["drifted_inputs"], 3)
    same(
        "cycle11 code head",
        record["repair_cycle_11"]["record_alignment"]["code_head"],
        CYCLE12_REVIEW_CODE11,
    )
    same(
        "cycle11 diff exit",
        record["repair_cycle_11"]["record_alignment"]["git_diff_check"]["exit_code"],
        0,
    )
    return compared[0], errors


def test_role_scan_cycle12_review(tool: Any) -> None:
    record = _cycle12_review_record()
    result = tool.role_scan_cycle12_review(record)
    assert result == {
        "compared_fields": _cycle12_review_oracle(record)[0],
        "errors": [],
    }
    assert tool.CYCLE12_REVIEW_REQUEST == CYCLE12_REVIEW_REQUEST
    assert tool.CYCLE12_REVIEW_REVIEWED == CYCLE12_REVIEW_REVIEWED
    assert tool.CYCLE12_REVIEW_OUTCOME == CYCLE12_REVIEW_OUTCOME
    assert tool.CYCLE12_REVIEW_REQUEST_11 == CYCLE12_REVIEW_REQUEST_11
    assert tool.CYCLE12_REVIEW_REVIEWED_11 == CYCLE12_REVIEW_REVIEWED_11
    assert tool.CYCLE12_REVIEW_OUTCOME_11 == CYCLE12_REVIEW_OUTCOME_11
    assert tool.CYCLE12_REVIEW_FINGERPRINT == CYCLE12_REVIEW_FINGERPRINT
    assert tool.CYCLE12_REVIEW_GREEN == CYCLE12_REVIEW_GREEN
    assert tool.CYCLE12_REVIEW_CODE_HEAD == CYCLE12_REVIEW_CODE_HEAD
    assert tool.CYCLE12_REVIEW_CODE11 == CYCLE12_REVIEW_CODE11
    assert tool.CYCLE12_REVIEW_SCHEMA_RED == CYCLE12_REVIEW_SCHEMA_RED
    assert (
        tool.CYCLE12_REVIEW_PRODUCTION_BRANCH == CYCLE12_REVIEW_PRODUCTION_BRANCH
    )


def test_role_scan_cycle12_review_rejects_malformed_input(tool: Any) -> None:
    for bad_record in (None, {}, [], "", 3, {"implementer": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12_review(bad_record)
    broken = _cycle12_review_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["roles"]["preventive_review_history"][0].pop("request_id")
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["claims"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["repair_cycle_12"]["green"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["roles"]["preventive_review_history"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["preventive_review_history"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["implementer"]["scope"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["roles"]["final_verifier"]["independence_limits"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["repair_cycle_12"]["red"]["schema_graph"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["repair_cycle_12"]["review_disposal"]["drift"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)
    broken = _cycle12_review_record()
    broken["repair_cycle_11"]["record_alignment"]["git_diff_check"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle12_review(broken)


def test_role_scan_cycle12_review_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 288.

    The oracle transcribes rem-0063/cycle12/role_scan_cycle12_review.py: the
    same comparisons over implementer, roles, review history, claims, the
    cycle-12 block and the cycle-11 alignment. It imports no production code
    and never runs the source.
    """
    record = _cycle12_review_record()
    assert tool.role_scan_cycle12_review(record)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("implementer", "agent"), "Codex"),
        (("implementer", "scope"), "no green named"),
        (("commit",), "0" * 40),
        (("roles", "preventive_reviewer", "reserve"), True),
        (("roles", "preventive_reviewer", "status"), "NO_BLOCKING_FINDINGS"),
        (("roles", "historical_preventive_reviewer_before_cycle12_review_disposal", "provider"), "Anthropic"),
        (("roles", "verifier_excluded_providers"), ["OpenAI", "Anthropic"]),
        (("roles", "preventive_review_history", 0, "result"), "NO_BLOCKING_FINDINGS"),
        (("preventive_review_history", 0, "reviewed_head"), "0" * 40),
        (("preventive_review_history", 0, "reviewer", "model"), "claude-opus-5-5"),
        (("claims", "E1"), 1),
        (("status",), "VERIFIED"),
        (("repair_cycle_11", "preventive_review", "outcome_sha256"), "1" * 64),
        (("repair_cycle_12", "green", "commit"), "0" * 40),
        (("repair_cycle_12", "red", "schema_graph", "raw_sha256"), "0" * 64),
        (("repair_cycle_12", "review_disposal", "drift", "drifted_inputs"), 4),
        (("repair_cycle_11", "record_alignment", "code_head"), "0" * 40),
        (("repair_cycle_11", "record_alignment", "git_diff_check", "exit_code"), 1),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle12_review_oracle(changed)
        result = tool.role_scan_cycle12_review(changed)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path


CYCLE12C_REQUEST = "OCOR-DEV-REM-0063-49fc2d1adf0b-pre"
CYCLE12C_REVIEWED = "49fc2d1adf0b5fa5107087675264addf4279002f"
CYCLE12C_OUTCOME = "ae501632a3a46ae5e17dca796f16a5c10878054c3b9bff3d0571a7cf2b59f8e0"
CYCLE12C_REQUEST_11 = "OCOR-DEV-REM-0063-88ce3e0f2c59-pre"
CYCLE12C_REVIEWED_11 = "88ce3e0f2c59392a1e92b0e5e9b99ce278ac0906"
CYCLE12C_OUTCOME_11 = "d73e3da48da111a1093aee70cb55f7c270798a787a8308b9b16987b795ea5859"
CYCLE12C_CAMPAIGN = "a3bd36d3ab51ba79e5ca8cec795237206c0944ce"
CYCLE12C_GREEN = "b1cd08324fa3f64a2c5f95fd4c4a9596a9c302ac"
CYCLE12C_CODE_HEAD = "da754e862a2c2fba621cf5d4534fcc5396299b6a"
CYCLE12C_CODE11 = "c03073f7dfad399f6e07ae45ac9a8780ee0f8f97"
CYCLE12C_PRODUCTION = "5ffc19bddca6bf0176575191e6bc3f0d4ea717d8"
CYCLE12C_SCHEMA_RED = "8d09f40dd57b693205a471b89c981788fda300ba47ec4c32cea9e155c1963032"
CYCLE12C_SCHEMA_COMMIT = "bc6af772c09eabad698e4ac97fec425556a4466f"
CYCLE12C_CHECK_HEAD = "0c48624c879e3c898de146e8da5fb2a88aee1263"
CYCLE12C_CHECK_STDOUT = "854fff56efe802b6f5df48f61c5a222381f2959fbf56c7017cebe4d7744760b9"
CYCLE12C_DRIFT_STDOUT = "5c5e08181a50370d7f004a509ed546069e831f29b7859efeb155abf8ee23bbed"
CYCLE12C_PLAN_LOG = "c0753802bc31d2d19a9a5b77de8467f7b382f8b05832abf72af1a624819b6cba"
CYCLE12C_CELL_STDOUT = "93704190aae4b0d84a48a8bc838a35438c402806dd783825be0091bb98e7ecb4"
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


def _cycle12c_record() -> dict[str, Any]:
    """Synthetic REM-0063 cycle-12c record that satisfies every comparison."""
    scope = (
        f"code head {CYCLE12C_CODE_HEAD}. No production file changes in this commit. "
        "VF-003 is not corrected. VF-008 is not corrected. "
        "The lone-surrogate refusal of P5 is not applied. "
        f"allowlist {CYCLE12C_ALLOWLIST}, cycle12c."
    )
    implementer = {
        "agent": "Grok Build",
        "model": "grok-4.7",
        "provider": "xAI",
        "scope": scope,
    }
    reviewer = {
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
        "request_id": CYCLE12C_REQUEST,
        "status": "BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12C_REVIEWED,
        "outcome_sha256": CYCLE12C_OUTCOME,
    }
    historical = {
        "agent": "Cursor CLI",
        "model": "cursor-grok-4.6-xhigh",
        "provider": "xAI",
        "reserve": True,
        "request_id": CYCLE12C_REQUEST_11,
    }
    verifier = {
        "agent": "Claude Code",
        "model": "claude-opus-5-5",
        "provider": "Anthropic",
        "independence_limits": (
            "same provider as the preventive reviewer, different model"
        ),
    }
    history_item = {
        "request_id": CYCLE12C_REQUEST,
        "result": "BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12C_REVIEWED,
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
    }
    history_item_11 = {
        "request_id": CYCLE12C_REQUEST_11,
        "result": "NO_BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12C_REVIEWED_11,
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
    }
    top_item = {
        "request_id": CYCLE12C_REQUEST,
        "result": "BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12C_REVIEWED,
        "outcome_sha256": CYCLE12C_OUTCOME,
        "reviewer": {
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "reserve": False,
        },
        "dispositions": [
            {
                "finding": "P3",
                "disposition": "CLOSED",
                "row": f"closed at {CYCLE12C_DISPOSITION}",
            },
            {
                "finding": "P5",
                "disposition": "NOT_APPLIED",
                "row": (
                    "test_cycle12_vf003_generator_enters_resources_only_through_"
                    "the_profile: the refusal is not applied"
                ),
            },
        ],
    }
    top_item_11 = {
        "request_id": CYCLE12C_REQUEST_11,
        "result": "NO_BLOCKING_FINDINGS",
        "reviewed_head": CYCLE12C_REVIEWED_11,
        "outcome_sha256": CYCLE12C_OUTCOME_11,
        "reviewer": {
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "reserve": False,
        },
    }
    return {
        "implementer": implementer,
        "historical_top_level_implementer_before_cycle12c_realignment": {
            "scope": "older scope without the cycle12c sentences"
        },
        "commit": CYCLE12C_CAMPAIGN,
        "commit_role": f"campaign {CYCLE12C_CAMPAIGN} at check head {CYCLE12C_CHECK_HEAD}",
        "roles": {
            "implementers": [dict(implementer)],
            "preventive_reviewer": reviewer,
            "historical_preventive_reviewer_before_cycle12_review_disposal": historical,
            "final_verifier": verifier,
            "verifier_excluded_providers": ["xAI", "OpenAI", "Google"],
            "preventive_review_history": [history_item, history_item_11],
        },
        "preventive_review_history": [top_item, top_item_11],
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "status": "CANDIDATE",
        "repair_cycle_11": {
            "preventive_review": {
                "request_id": CYCLE12C_REQUEST_11,
                "result": "NO_BLOCKING_FINDINGS",
                "reviewed_head": CYCLE12C_REVIEWED_11,
                "outcome_sha256": CYCLE12C_OUTCOME_11,
            },
            "record_alignment": {
                "code_head": CYCLE12C_CODE11,
                "git_diff_check": {"exit_code": 0},
            },
        },
        "repair_cycle_12": {
            "visit_key": "(node, base, registry identity)",
            "vf008": "TRACKED_NOT_FIXED",
            "green": {
                "commit": CYCLE12C_GREEN,
                "production_unmoved": True,
                "production_branch": CYCLE12C_PRODUCTION,
            },
            "red": {
                "schema_graph": {
                    "raw_sha256": CYCLE12C_SCHEMA_RED,
                    "commit": CYCLE12C_SCHEMA_COMMIT,
                }
            },
            "review_disposal": {
                "head": CYCLE12C_CODE_HEAD,
                "drift": {"status": "FAIL", "drifted_inputs": 3},
                "decision_request": {
                    "status": "DECIDED_BY_PO",
                    "adopted_option": "1",
                },
            },
            "qualifying_campaign": {
                "code_head": CYCLE12C_CODE_HEAD,
                "production_branch": CYCLE12C_PRODUCTION,
                "distinct_check": {
                    "status": "PASS",
                    "campaign_id": CYCLE12C_DISTINCT_ID,
                },
            },
            "regression_record": CYCLE12C_REGRESSION,
            "regression_record_id": CYCLE12C_REGRESSION_ID,
            "regression_record_sha256": CYCLE12C_REGRESSION_SHA,
            "regression_record_commit": CYCLE12C_FROZEN,
            "decisions": [
                {
                    "id": "REM-0063-CYCLE12-REGRESSION-DRIFT",
                    "adopted_option": "1",
                    "disposition": CYCLE12C_DISPOSITION,
                }
            ],
            "execution_commit_input_check_cycle12c": {
                "head": CYCLE12C_CHECK_HEAD,
                "stdout_sha256": CYCLE12C_CHECK_STDOUT,
                "pass": 8,
                "fail": 30,
                "stdout_preserved": "/preserved/stdout.txt",
            },
            "drift_after_cycle12c_records": {
                "status": "PASS",
                "stdout_sha256": CYCLE12C_DRIFT_STDOUT,
                "drifted_inputs": 0,
            },
        },
        "allowlist_precheck": {
            "verdict": "PASS",
            "exit_code": 0,
            "log_sha256": CYCLE12C_PLAN_LOG,
            "fingerprint": CYCLE12C_FROZEN,
            "head": CYCLE12C_CHECK_HEAD,
            "paths": list(CYCLE12C_SIXTEEN),
        },
        "input_robustness_self_check": {
            "cell_scan": {
                "head": CYCLE12C_CODE_HEAD,
                "errors": 0,
                "rows": 91,
                "stdout_sha256": CYCLE12C_CELL_STDOUT,
            },
            "table": [
                {"function": "assert_walkable_schema_resource"},
                {"function": "another_path"},
            ],
        },
    }


def _cycle12c_oracle(
    record: dict[str, Any],
    *,
    regression: dict[str, Any],
    regression_sha256: str,
    existing_paths: set[str],
    preserved_stdout_sha256: str,
) -> tuple[int, list[str]]:
    """Transcription of rem-0063/cycle12/role_scan_cycle12c.py, without the tool.

    The source also reads three files. The oracle receives their decoded
    content and digests as arguments, as the caller of the port does.
    """
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
    matched = [
        item
        for item in listed
        if item.get("agent") == implementer.get("agent")
        and item.get("model") == implementer.get("model")
        and item.get("provider") == implementer.get("provider")
        and item.get("scope") == implementer.get("scope")
    ]
    scope = implementer.get("scope", "")
    same("cycle12c implementer scope is listed once", len(matched), 1)
    same("implementer.agent", implementer.get("agent"), "Grok Build")
    same("implementer.model", implementer.get("model"), "grok-4.7")
    same("implementer.provider", implementer.get("provider"), "xAI")
    same("campaign fingerprint", record.get("commit"), CYCLE12C_CAMPAIGN)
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
    historical_scope = record[
        "historical_top_level_implementer_before_cycle12c_realignment"
    ]["scope"]
    same("historical scope differs", historical_scope != scope, True)
    same(
        "commit role names the campaign",
        CYCLE12C_CAMPAIGN in record.get("commit_role", ""),
        True,
    )
    same(
        "commit role names the check head",
        CYCLE12C_CHECK_HEAD in record.get("commit_role", ""),
        True,
    )

    reviewer = record["roles"]["preventive_reviewer"]
    same("reviewer.agent", reviewer.get("agent"), "Claude Code")
    same("reviewer.model", reviewer.get("model"), "claude-fable-5-2")
    same("reviewer.provider", reviewer.get("provider"), "Anthropic")
    same("reviewer.reserve", reviewer.get("reserve"), False)
    same("reviewer.request", reviewer.get("request_id"), CYCLE12C_REQUEST)
    same("reviewer.status", reviewer.get("status"), "BLOCKING_FINDINGS")
    same("reviewer.head", reviewer.get("reviewed_head"), CYCLE12C_REVIEWED)
    same("reviewer.outcome", reviewer.get("outcome_sha256"), CYCLE12C_OUTCOME)

    historical = record["roles"][
        "historical_preventive_reviewer_before_cycle12_review_disposal"
    ]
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

    verifier = record["roles"]["final_verifier"]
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
    same("limits name the same provider", "same provider" in limits, True)
    same("limits name a different model", "different model" in limits, True)

    excluded = set(record["roles"]["verifier_excluded_providers"])
    same("xAI excluded", "xAI" in excluded, True)
    same("Anthropic not excluded", "Anthropic" in excluded, False)

    by_request = {
        item["request_id"]: item
        for item in record["roles"]["preventive_review_history"]
    }
    top = {item["request_id"]: item for item in record["preventive_review_history"]}
    same("history ids", set(by_request), set(top))
    same("cycle12 request in roles history", CYCLE12C_REQUEST in by_request, True)
    same("cycle11 request in roles history", CYCLE12C_REQUEST_11 in by_request, True)
    role_item = by_request[CYCLE12C_REQUEST]
    top_item = top[CYCLE12C_REQUEST]
    same("history result", role_item["result"], "BLOCKING_FINDINGS")
    same("history result matches", role_item["result"], top_item["result"])
    same("history head", role_item["reviewed_head"], CYCLE12C_REVIEWED)
    same("history head matches", role_item["reviewed_head"], top_item["reviewed_head"])
    same("history agent", role_item["agent"], top_item["reviewer"]["agent"])
    same("history model", role_item["model"], top_item["reviewer"]["model"])
    same("history provider", role_item["provider"], top_item["reviewer"]["provider"])
    same("history reserve", role_item["reserve"], top_item["reviewer"]["reserve"])
    same("outcome sha", top_item["outcome_sha256"], CYCLE12C_OUTCOME)
    cycle11 = by_request[CYCLE12C_REQUEST_11]
    cycle11_top = top[CYCLE12C_REQUEST_11]
    same("cycle11 history result", cycle11["result"], "NO_BLOCKING_FINDINGS")
    same("cycle11 history result matches", cycle11["result"], cycle11_top["result"])
    same("cycle11 history head", cycle11["reviewed_head"], CYCLE12C_REVIEWED_11)
    same("cycle11 outcome", cycle11_top["outcome_sha256"], CYCLE12C_OUTCOME_11)
    prior = record["repair_cycle_11"]["preventive_review"]
    same("cycle11 block request", prior["request_id"], CYCLE12C_REQUEST_11)
    same("cycle11 block result", prior["result"], "NO_BLOCKING_FINDINGS")
    same("cycle11 block head", prior["reviewed_head"], CYCLE12C_REVIEWED_11)
    same("cycle11 block outcome", prior["outcome_sha256"], CYCLE12C_OUTCOME_11)

    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    same("status", record["status"], "CANDIDATE")

    cycle12 = record["repair_cycle_12"]
    same("visit key", cycle12["visit_key"], "(node, base, registry identity)")
    same("vf008", cycle12["vf008"], "TRACKED_NOT_FIXED")
    same("green", cycle12["green"]["commit"], CYCLE12C_GREEN)
    same("production unmoved", cycle12["green"]["production_unmoved"], True)
    same("production branch", cycle12["green"]["production_branch"], CYCLE12C_PRODUCTION)
    schema = cycle12["red"]["schema_graph"]
    same("schema red sha", schema.get("raw_sha256"), CYCLE12C_SCHEMA_RED)
    same("schema red commit", schema.get("commit"), CYCLE12C_SCHEMA_COMMIT)
    disposal = cycle12["review_disposal"]
    same("disposal head", disposal.get("head"), CYCLE12C_CODE_HEAD)
    same(
        "disposal drift stays the historical FAIL",
        disposal["drift"]["status"],
        "FAIL",
    )
    same(
        "cycle11 code head",
        record["repair_cycle_11"]["record_alignment"]["code_head"],
        CYCLE12C_CODE11,
    )
    campaign = cycle12["qualifying_campaign"]
    same("campaign code head", campaign["code_head"], CYCLE12C_CODE_HEAD)
    same("campaign production", campaign["production_branch"], CYCLE12C_PRODUCTION)
    same("distinct status", campaign["distinct_check"]["status"], "PASS")
    same("distinct id", campaign["distinct_check"]["campaign_id"], CYCLE12C_DISTINCT_ID)

    same("regression path", cycle12["regression_record"], CYCLE12C_REGRESSION)
    same("regression id", cycle12["regression_record_id"], CYCLE12C_REGRESSION_ID)
    same("regression sha", cycle12["regression_record_sha256"], CYCLE12C_REGRESSION_SHA)
    same("regression commit", cycle12["regression_record_commit"], CYCLE12C_FROZEN)
    same("regression file id", regression["record_id"], CYCLE12C_REGRESSION_ID)
    same("regression file commit", regression["commit"], CYCLE12C_FROZEN)
    same("regression file sha", regression_sha256, CYCLE12C_REGRESSION_SHA)

    decisions = [
        item
        for item in cycle12["decisions"]
        if item.get("id") == "REM-0063-CYCLE12-REGRESSION-DRIFT"
    ]
    same("drift decision listed once", len(decisions), 1)
    if decisions:
        same("drift decision option", decisions[0].get("adopted_option"), "1")
        same(
            "drift decision disposition",
            decisions[0].get("disposition"),
            CYCLE12C_DISPOSITION,
        )
    request = disposal["decision_request"]
    same("drift request status", request.get("status"), "DECIDED_BY_PO")
    same("drift request option", request.get("adopted_option"), "1")
    p3 = next(item for item in top_item["dispositions"] if item["finding"] == "P3")
    p5 = next(item for item in top_item["dispositions"] if item["finding"] == "P5")
    same("P3 disposition", p3.get("disposition"), "CLOSED")
    same(
        "P3 names the disposition commit",
        CYCLE12C_DISPOSITION in p3.get("row", ""),
        True,
    )
    same("P5 disposition", p5.get("disposition"), "NOT_APPLIED")
    same(
        "P5 names the structural test",
        "test_cycle12_vf003_generator_enters_resources_only_through_the_profile"
        in p5.get("row", ""),
        True,
    )
    same("P5 names the refusal", "is not applied" in p5.get("row", ""), True)

    precheck = record["allowlist_precheck"]
    same("precheck verdict", precheck.get("verdict"), "PASS")
    same("precheck exit", precheck.get("exit_code"), 0)
    same("precheck log", precheck.get("log_sha256"), CYCLE12C_PLAN_LOG)
    same("precheck fingerprint", precheck.get("fingerprint"), CYCLE12C_FROZEN)
    same("precheck head", precheck.get("head"), CYCLE12C_CHECK_HEAD)
    same("precheck paths", tuple(precheck.get("paths", ())), CYCLE12C_SIXTEEN)
    for rel in CYCLE12C_SIXTEEN:
        same(f"path exists {rel}", rel in existing_paths, True)

    check = cycle12["execution_commit_input_check_cycle12c"]
    same("check head", check.get("head"), CYCLE12C_CHECK_HEAD)
    same("check stdout", check.get("stdout_sha256"), CYCLE12C_CHECK_STDOUT)
    same("check pass", check.get("pass"), 8)
    same("check fail", check.get("fail"), 30)
    same("check file sha", preserved_stdout_sha256, CYCLE12C_CHECK_STDOUT)
    drift = cycle12["drift_after_cycle12c_records"]
    same("drift status", drift.get("status"), "PASS")
    same("drift stdout", drift.get("stdout_sha256"), CYCLE12C_DRIFT_STDOUT)
    same("drift inputs", drift.get("drifted_inputs"), 0)

    cell = record["input_robustness_self_check"]["cell_scan"]
    same("cell head", cell.get("head"), CYCLE12C_CODE_HEAD)
    same("cell errors", cell.get("errors"), 0)
    same("cell rows", cell.get("rows"), 91)
    same("cell stdout", cell.get("stdout_sha256"), CYCLE12C_CELL_STDOUT)
    functions = [
        row["function"] for row in record["input_robustness_self_check"]["table"]
    ]
    same("walkable row", functions.count("assert_walkable_schema_resource"), 1)
    table_text = json.dumps(record["input_robustness_self_check"]["table"])
    same("table omits removed counter name", "_mcp_bounds" in table_text, False)
    return compared[0], errors


def _cycle12c_external(record: dict[str, Any]) -> dict[str, Any]:
    del record
    return {
        "regression": {
            "record_id": CYCLE12C_REGRESSION_ID,
            "commit": CYCLE12C_FROZEN,
        },
        "regression_sha256": CYCLE12C_REGRESSION_SHA,
        "existing_paths": set(CYCLE12C_SIXTEEN),
        "preserved_stdout_sha256": CYCLE12C_CHECK_STDOUT,
    }


def test_role_scan_cycle12c(tool: Any) -> None:
    record = _cycle12c_record()
    external = _cycle12c_external(record)
    result = tool.role_scan_cycle12c(record, **external)
    assert result == {
        "compared_fields": _cycle12c_oracle(record, **external)[0],
        "errors": [],
    }
    assert tool.CYCLE12C_REQUEST == CYCLE12C_REQUEST
    assert tool.CYCLE12C_REVIEWED == CYCLE12C_REVIEWED
    assert tool.CYCLE12C_OUTCOME == CYCLE12C_OUTCOME
    assert tool.CYCLE12C_REQUEST_11 == CYCLE12C_REQUEST_11
    assert tool.CYCLE12C_REVIEWED_11 == CYCLE12C_REVIEWED_11
    assert tool.CYCLE12C_OUTCOME_11 == CYCLE12C_OUTCOME_11
    assert tool.CYCLE12C_CAMPAIGN == CYCLE12C_CAMPAIGN
    assert tool.CYCLE12C_GREEN == CYCLE12C_GREEN
    assert tool.CYCLE12C_CODE_HEAD == CYCLE12C_CODE_HEAD
    assert tool.CYCLE12C_CODE11 == CYCLE12C_CODE11
    assert tool.CYCLE12C_PRODUCTION == CYCLE12C_PRODUCTION
    assert tool.CYCLE12C_SCHEMA_RED == CYCLE12C_SCHEMA_RED
    assert tool.CYCLE12C_CHECK_HEAD == CYCLE12C_CHECK_HEAD
    assert tool.CYCLE12C_CHECK_STDOUT == CYCLE12C_CHECK_STDOUT
    assert tool.CYCLE12C_DRIFT_STDOUT == CYCLE12C_DRIFT_STDOUT
    assert tool.CYCLE12C_PLAN_LOG == CYCLE12C_PLAN_LOG
    assert tool.CYCLE12C_CELL_STDOUT == CYCLE12C_CELL_STDOUT
    assert tool.CYCLE12C_FROZEN == CYCLE12C_FROZEN
    assert tool.CYCLE12C_ALLOWLIST == CYCLE12C_ALLOWLIST
    assert tool.CYCLE12C_REGRESSION == CYCLE12C_REGRESSION
    assert tool.CYCLE12C_REGRESSION_ID == CYCLE12C_REGRESSION_ID
    assert tool.CYCLE12C_REGRESSION_SHA == CYCLE12C_REGRESSION_SHA
    assert tool.CYCLE12C_SIXTEEN == CYCLE12C_SIXTEEN


def test_role_scan_cycle12c_rejects_malformed_input(tool: Any) -> None:
    record = _cycle12c_record()
    external = _cycle12c_external(record)
    for bad_record in (None, {}, [], "", 3, {"implementer": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12c(bad_record, **external)
    for bad_regression in (None, [], "x", 3):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12c(record, **{**external, "regression": bad_regression})
    for bad_digest in ("", "z" * 64, "0" * 63, "0" * 65, "A" * 64, None, 3):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12c(
                record, **{**external, "regression_sha256": bad_digest}
            )
        with pytest.raises(ValueError):
            tool.role_scan_cycle12c(
                record, **{**external, "preserved_stdout_sha256": bad_digest}
            )
    for bad_paths in ("abc", 3, None, [None], [""]):
        with pytest.raises(ValueError):
            tool.role_scan_cycle12c(record, **{**external, "existing_paths": bad_paths})
    broken = _cycle12c_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle12c(broken, **external)
    broken = _cycle12c_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle12c(broken, **external)
    broken = _cycle12c_record()
    broken["repair_cycle_12"]["decisions"] = {}
    with pytest.raises(ValueError):
        tool.role_scan_cycle12c(broken, **external)


def test_role_scan_cycle12c_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 289.

    The oracle transcribes rem-0063/cycle12/role_scan_cycle12c.py: the same
    comparisons over implementer, roles, review history, claims, the cycle-12
    block, the regression record and the preserved documents. It imports no
    production code and never runs the source.
    """
    record = _cycle12c_record()
    external = _cycle12c_external(record)
    assert tool.role_scan_cycle12c(record, **external)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("implementer", "agent"), "Codex"),
        (("implementer", "scope"), "no cycle12c named"),
        (("commit",), "0" * 40),
        (("commit_role",), "campaign only"),
        (
            (
                "historical_top_level_implementer_before_cycle12c_realignment",
                "scope",
            ),
            record["implementer"]["scope"],
        ),
        (("roles", "preventive_reviewer", "reserve"), True),
        (("roles", "preventive_reviewer", "status"), "NO_BLOCKING_FINDINGS"),
        (
            (
                "roles",
                "historical_preventive_reviewer_before_cycle12_review_disposal",
                "provider",
            ),
            "Anthropic",
        ),
        (("roles", "verifier_excluded_providers"), ["OpenAI", "Anthropic"]),
        (("roles", "preventive_review_history", 0, "result"), "NO_BLOCKING_FINDINGS"),
        (("preventive_review_history", 0, "reviewed_head"), "0" * 40),
        (("preventive_review_history", 0, "reviewer", "model"), "claude-opus-5-5"),
        (("claims", "E1"), 1),
        (("status",), "VERIFIED"),
        (("repair_cycle_11", "preventive_review", "outcome_sha256"), "1" * 64),
        (("repair_cycle_12", "green", "commit"), "0" * 40),
        (("repair_cycle_12", "red", "schema_graph", "raw_sha256"), "0" * 64),
        (("repair_cycle_12", "review_disposal", "drift", "status"), "PASS"),
        (("repair_cycle_12", "qualifying_campaign", "distinct_check", "status"), "FAIL"),
        (("repair_cycle_12", "decisions", 0, "adopted_option"), "2"),
        (
            ("repair_cycle_12", "review_disposal", "decision_request", "status"),
            "OPEN_PO_DECISION_REQUIRED",
        ),
        (("preventive_review_history", 0, "dispositions", 0, "disposition"), "OPEN"),
        (
            ("preventive_review_history", 0, "dispositions", 1, "row"),
            "no test named",
        ),
        (("allowlist_precheck", "paths"), list(CYCLE12C_SIXTEEN[:-1])),
        (("allowlist_precheck", "head"), "0" * 40),
        (
            ("repair_cycle_12", "execution_commit_input_check_cycle12c", "pass"),
            7,
        ),
        (("repair_cycle_12", "drift_after_cycle12c_records", "drifted_inputs"), 2),
        (("input_robustness_self_check", "cell_scan", "rows"), 90),
        (
            ("input_robustness_self_check", "table"),
            [{"function": "another_path"}],
        ),
        (("table_text",), None),
    ]
    for path, value in mutations:
        if path == ("table_text",):
            changed = __import__("copy").deepcopy(record)
            changed["input_robustness_self_check"]["table"][0][
                "note"
            ] = "_mcp_bounds"
        else:
            changed = mutate(path, value)
        expected = _cycle12c_oracle(changed, **external)
        result = tool.role_scan_cycle12c(changed, **external)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path

    # The external facts are compared too: a missing path, another digest of
    # the regression file or of the preserved stdout produces the error of the
    # source.
    for changed_external in (
        {**external, "existing_paths": set(CYCLE12C_SIXTEEN[:-1])},
        {**external, "regression": {**external["regression"], "record_id": "other"}},
        {**external, "regression_sha256": "0" * 64},
        {**external, "preserved_stdout_sha256": "0" * 64},
    ):
        expected = _cycle12c_oracle(record, **changed_external)
        result = tool.role_scan_cycle12c(record, **changed_external)
        assert (result["compared_fields"], result["errors"]) == expected
        assert result["errors"]


CYCLE13_DESIGN = "OCOR-DEV-REM-0063-010f1f6faba3-pre"
CYCLE13_CAMPAIGN = "OCOR-DEV-REM-0063-0856cece3435-pre"
CYCLE13_LIMITS = "same provider, different model"


def _cycle13_record() -> dict[str, Any]:
    implementers = [
        {
            "agent": "Grok Build",
            "provider": "xAI",
            "model": "grok-4.7",
            "effort": "xhigh",
            "scope": "unit",
        },
        {
            "agent": "Codex",
            "provider": "OpenAI",
            "model": "gpt-6.2-astra",
            "effort": "ultra",
            "scope": "unit",
        },
        {
            "agent": "DeepSeek",
            "provider": "DeepSeek",
            "model": "deepseek-v4-pro",
            "effort": "max",
            "scope": "unit",
        },
        {
            "agent": "DeepSeek",
            "provider": "DeepSeek",
            "model": "deepseek-flash",
            "effort": "max",
            "scope": "unit",
        },
        {
            "agent": "Codex",
            "provider": "OpenAI",
            "model": "gpt-6.1-sol",
            "effort": "max",
            "scope": "unit",
        },
    ]
    roles = {
        "implementers": implementers,
        "preventive_reviewer": {
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "effort": "max",
            "reserve": False,
            "request_id": CYCLE13_DESIGN,
            "reviewed_head": "a" * 40,
            "outcome_sha256": "1" * 64,
            "independence_limits": CYCLE13_LIMITS,
        },
        "final_verifier": {
            "agent": "Claude Code",
            "model": "claude-opus-5-5",
            "provider": "Anthropic",
            "effort": "max",
            "independence_limits": CYCLE13_LIMITS,
        },
        "verifier_excluded_providers": ["DeepSeek", "OpenAI", "xAI"],
        "preventive_review_history": [
            {
                "request_id": CYCLE13_DESIGN,
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "a" * 40,
                "outcome_sha256": "1" * 64,
            },
            {
                "request_id": CYCLE13_CAMPAIGN,
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
                "result": "NO_BLOCKING_FINDINGS",
                "reviewed_head": "b" * 40,
                "outcome_sha256": "2" * 64,
            },
        ],
    }
    stage = {
        "implementer": {
            "agent": "Codex",
            "provider": "OpenAI",
            "model": "gpt-6.2-astra",
            "effort": "ultra",
            "scope": "unit",
        },
        "pre_campaign_reviewer": {
            "agent": "Claude Code",
            "model": "claude-fable-5-2",
            "provider": "Anthropic",
            "effort": "max",
        },
        "assigned_final_verifier": {
            "agent": "Claude Code",
            "model": "claude-opus-5-5",
            "provider": "Anthropic",
            "effort": "max",
        },
        "cycle13_inventory": {"code_head": "c" * 40},
        "evaluation_contexts_A1": {"code_head": "d" * 40},
        "evaluation_progress_B1": {
            "code_head": "e" * 40,
            "gate_receipt": {"head": "f" * 40, "local_log": "gate.json"},
        },
        "post_review_correction": {"code_head": "c" * 40},
    }
    top_history = [
        {
            "request_id": CYCLE13_DESIGN,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "a" * 40,
            "outcome_sha256": "1" * 64,
            "reviewer": {
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
            },
        },
        {
            "request_id": CYCLE13_CAMPAIGN,
            "result": "NO_BLOCKING_FINDINGS",
            "reviewed_head": "b" * 40,
            "outcome_sha256": "2" * 64,
            "reviewer": {
                "agent": "Claude Code",
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "reserve": False,
            },
        },
    ]
    return {
        "implementer": {
            "agent": "Codex",
            "provider": "OpenAI",
            "model": "gpt-6.2-astra",
            "effort": "ultra",
            "scope": "unit",
        },
        "roles": roles,
        "repair_cycle_13": stage,
        "preventive_review_history": top_history,
    }


def _cycle13_external(record: dict[str, Any]) -> dict[str, Any]:
    design = {
        "verdict": "BLOCKING_FINDINGS",
        "head_sha": "a" * 40,
        "reviewer": {
            "process": "Claude Code, preventive",
            "model": "claude-fable-5-2",
            "vendor": "Anthropic",
        },
    }
    campaign = {
        "verdict": "NO_BLOCKING_FINDINGS",
        "head_sha": "b" * 40,
        "reviewer": {"model": "claude-fable-5-2"},
    }
    history = {x["request_id"]: x for x in record["preventive_review_history"]}
    return dict(
        design_review=design,
        design_review_sha256=history[CYCLE13_DESIGN]["outcome_sha256"],
        pre_campaign_review=campaign,
        pre_campaign_review_sha256=history[CYCLE13_CAMPAIGN]["outcome_sha256"],
        code_tree_returncode=0,
        ancestor_returncode=0,
        historical_b1_code=record["repair_cycle_13"]["evaluation_progress_B1"][
            "code_head"
        ],
        gate_trace_head=record["repair_cycle_13"]["evaluation_progress_B1"][
            "gate_receipt"
        ]["head"],
    )


def _cycle13_oracle(
    record: dict[str, Any], **external: Any
) -> tuple[int, list[dict[str, Any]]]:
    j = record
    r = j["roles"]
    stage = j["repair_cycle_13"]
    errors: list[dict[str, Any]] = []
    compared: list[str] = []

    def equal(label: str, value: Any, required: Any) -> None:
        compared.append(label)
        if value != required:
            errors.append({"where": label, "actual": value, "expected": required})

    provider_set = {x["provider"] for x in r["implementers"]}
    equal("implementer providers", sorted(provider_set), ["DeepSeek", "OpenAI", "xAI"])
    equal(
        "declared models",
        sorted({x["model"] for x in r["implementers"]}),
        sorted(
            [
                "grok-4.7",
                "deepseek-flash",
                "deepseek-v4-pro",
                "gpt-6.1-sol",
                "gpt-6.2-astra",
            ]
        ),
    )
    for key in ("agent", "provider", "model", "effort", "scope"):
        equal(
            "cycle 13 vs ownership " + key,
            stage["implementer"][key],
            j["implementer"][key],
        )
        equal(
            "ownership vs roles " + key,
            j["implementer"][key],
            next(x[key] for x in r["implementers"] if x["model"] == "gpt-6.2-astra"),
        )
    equal(
        "code owner",
        [j["implementer"][k] for k in ("agent", "model", "provider", "effort")],
        ["Codex", "gpt-6.2-astra", "OpenAI", "ultra"],
    )
    for who, stage_key, model in [
        ("preventive_reviewer", "pre_campaign_reviewer", "claude-fable-5-2"),
        ("final_verifier", "assigned_final_verifier", "claude-opus-5-5"),
    ]:
        for key in stage[stage_key]:
            equal(who + "." + key, stage[stage_key][key], r[who][key])
        equal(
            who + " assignment",
            [r[who][k] for k in ("agent", "model", "provider", "effort")],
            ["Claude Code", model, "Anthropic", "max"],
        )
    equal("preventive reviewer reserve", r["preventive_reviewer"]["reserve"], False)
    equal(
        "independence disclosure",
        r["preventive_reviewer"]["independence_limits"],
        r["final_verifier"]["independence_limits"],
    )
    equal(
        "excluded implementers",
        provider_set.issubset(r["verifier_excluded_providers"]),
        True,
    )
    equal(
        "authorised provider exception",
        r["final_verifier"]["provider"] == r["preventive_reviewer"]["provider"]
        and r["final_verifier"]["provider"] not in r["verifier_excluded_providers"],
        True,
    )
    equal(
        "distinct reviewed models",
        r["final_verifier"]["model"] != r["preventive_reviewer"]["model"],
        True,
    )
    a = {x["request_id"]: x for x in j["preventive_review_history"]}
    b = {x["request_id"]: x for x in r["preventive_review_history"]}
    equal("history identifiers", sorted(a), sorted(b))
    for key in a.keys() & b.keys():
        for k in ("agent", "model", "provider", "reserve"):
            equal(key + "." + k, a[key]["reviewer"].get(k), b[key].get(k))
        for k in ("result", "reviewed_head"):
            equal(key + "." + k, a[key][k], b[key][k])
    review = "OCOR-DEV-REM-0063-010f1f6faba3-pre"
    actual = external["design_review"]
    equal(
        "design review digest",
        a[review]["outcome_sha256"],
        external["design_review_sha256"],
    )
    equal("design review decision", a[review]["result"], actual["verdict"])
    equal("design review head", a[review]["reviewed_head"], actual["head_sha"])
    for k, src in [("agent", "process"), ("model", "model"), ("provider", "vendor")]:
        value = actual["reviewer"].get(k, actual["reviewer"].get(src))
        if k == "agent":
            value = value.split(",", 1)[0].strip()
        equal("design review identity " + k, a[review]["reviewer"][k], value)
    review13 = "OCOR-DEV-REM-0063-0856cece3435-pre"
    act = external["pre_campaign_review"]
    equal(
        "pre-campaign SHA256",
        a[review13]["outcome_sha256"],
        external["pre_campaign_review_sha256"],
    )
    equal("pre-campaign verdict", a[review13]["result"], act["verdict"])
    equal("pre-campaign reviewed head", a[review13]["reviewed_head"], act["head_sha"])
    equal(
        "pre-campaign actual model",
        a[review13]["reviewer"]["model"],
        act["reviewer"]["model"],
    )
    code = stage["cycle13_inventory"]["code_head"]
    equal("cycle 13 code tree", external["code_tree_returncode"], 0)
    equal("prior code baseline is an ancestor", external["ancestor_returncode"], 0)
    if "evaluation_progress_B1" in stage:
        b1 = stage["evaluation_progress_B1"]
        equal(
            "historical B1 measured code", b1["code_head"], external["historical_b1_code"]
        )
        equal("current measured code", stage["post_review_correction"]["code_head"], code)
        if "gate_receipt" in b1:
            gate = b1["gate_receipt"]
            equal("gate trace head", external["gate_trace_head"], gate["head"])
    return len(compared), errors


def test_role_scan_cycle13(tool: Any) -> None:
    record = _cycle13_record()
    external = _cycle13_external(record)
    result = tool.role_scan_cycle13(record, **external)
    assert result == {
        "compared_fields": _cycle13_oracle(record, **external)[0],
        "errors": [],
    }
    assert tool.CYCLE13_RECORD_PATH == (
        "reports/assurance/OCOR-DEV-REM-0063-RCCAD/OCOR-DEV-REM-0063.json"
    )
    assert tool.CYCLE13_DESIGN_REVIEW == CYCLE13_DESIGN
    assert tool.CYCLE13_PRE_CAMPAIGN_REVIEW == CYCLE13_CAMPAIGN
    assert tool.CYCLE13_PROVIDERS == ["DeepSeek", "OpenAI", "xAI"]
    assert tool.CYCLE13_MODELS == [
        "deepseek-flash",
        "deepseek-v4-pro",
        "gpt-6.1-sol",
        "gpt-6.2-astra",
        "grok-4.7",
    ]
    assert tool.CYCLE13_ROLE_ASSIGNMENTS == (
        ("preventive_reviewer", "pre_campaign_reviewer", "claude-fable-5-2"),
        ("final_verifier", "assigned_final_verifier", "claude-opus-5-5"),
    )
    assert tool.CYCLE13_OWNER == ["Codex", "gpt-6.2-astra", "OpenAI", "ultra"]
    assert tool.CYCLE13_IMPLEMENTER_KEYS == (
        "agent",
        "provider",
        "model",
        "effort",
        "scope",
    )
    assert tool.CYCLE13_IDENTITY_KEYS == (
        ("agent", "process"),
        ("model", "model"),
        ("provider", "vendor"),
    )
    assert tool.CYCLE13_B1_COMMIT == "a1bb900b"


def test_role_scan_cycle13_rejects_malformed_input(tool: Any) -> None:
    record = _cycle13_record()
    external = _cycle13_external(record)
    for bad_record in (None, {}, [], "", 3, {"implementer": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(bad_record, **external)
    for bad_document in (None, [], "x", 3):
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(record, **{**external, "design_review": bad_document})
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "pre_campaign_review": bad_document}
            )
    for bad_digest in ("", "z" * 64, "0" * 63, "0" * 65, "A" * 64, None, 3):
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "design_review_sha256": bad_digest}
            )
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "pre_campaign_review_sha256": bad_digest}
            )
    for bad_exit in (True, False, "0", None, 0.0):
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "code_tree_returncode": bad_exit}
            )
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "ancestor_returncode": bad_exit}
            )
    for bad_code in ("", None, 3):
        with pytest.raises(ValueError):
            tool.role_scan_cycle13(
                record, **{**external, "historical_b1_code": bad_code}
            )
    with pytest.raises(ValueError):
        tool.role_scan_cycle13(record, **{**external, "gate_trace_head": None})
    broken = _cycle13_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle13(broken, **external)
    broken = _cycle13_record()
    broken["preventive_review_history"][0]["reviewer"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle13(broken, **external)
    broken = _cycle13_record()
    broken["roles"]["preventive_review_history"][0]["request_id"] = 3
    with pytest.raises(ValueError):
        tool.role_scan_cycle13(broken, **external)
    broken = _cycle13_record()
    broken["repair_cycle_13"]["pre_campaign_reviewer"] = []
    with pytest.raises(ValueError):
        tool.role_scan_cycle13(broken, **external)


def test_role_scan_cycle13_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 291.

    The oracle transcribes rem-0063/cycle13-review-fix-20261120/role-scan.py:
    the same comparisons over implementer, roles, review history, the
    cycle-13 block and the two review documents. It imports no production
    code and never runs the source.
    """
    record = _cycle13_record()
    external = _cycle13_external(record)
    assert tool.role_scan_cycle13(record, **external)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    mutations = [
        (("implementer", "agent"), "Grok Build"),
        (("implementer", "scope"), "other"),
        (("roles", "implementers", 0, "provider"), "OpenAI"),
        (("roles", "implementers", 2, "model"), "deepseek-flash"),
        (("roles", "implementers", 1, "effort"), "max"),
        (("repair_cycle_13", "implementer", "model"), "gpt-6.3-astra"),
        (("repair_cycle_13", "pre_campaign_reviewer", "model"), "claude-opus-5-5"),
        (("repair_cycle_13", "assigned_final_verifier", "agent"), "Codex"),
        (("roles", "preventive_reviewer", "reserve"), True),
        (("roles", "preventive_reviewer", "independence_limits"), "other"),
        (("roles", "final_verifier", "independence_limits"), "other"),
        (("roles", "verifier_excluded_providers"), ["DeepSeek", "OpenAI"]),
        (("roles", "final_verifier", "provider"), "xAI"),
        (("roles", "final_verifier", "model"), "claude-fable-5-2"),
        (("preventive_review_history", 0, "result"), "NO_BLOCKING_FINDINGS"),
        (("preventive_review_history", 0, "reviewed_head"), "0" * 40),
        (("preventive_review_history", 0, "outcome_sha256"), "0" * 64),
        (("preventive_review_history", 0, "reviewer", "model"), "claude-opus-5-5"),
        (("roles", "preventive_review_history", 1, "reserve"), True),
        (("roles", "preventive_review_history", 1, "result"), "BLOCKING_FINDINGS"),
        (("repair_cycle_13", "cycle13_inventory", "code_head"), "0" * 40),
        (("repair_cycle_13", "post_review_correction", "code_head"), "1" * 40),
        (("repair_cycle_13", "evaluation_progress_B1", "code_head"), "2" * 40),
        (("repair_cycle_13", "evaluation_progress_B1", "gate_receipt", "head"), "3" * 40),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle13_oracle(changed, **external)
        result = tool.role_scan_cycle13(changed, **external)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path

    # The external facts are compared too: the two review documents, their
    # digests, the two Git exit codes and the head read from the local log.
    changed_externals = [
        {**external, "design_review": {**external["design_review"], "verdict": "GO"}},
        {**external, "design_review": {**external["design_review"], "head_sha": "9" * 40}},
        {
            **external,
            "design_review": {
                **external["design_review"],
                "reviewer": {
                    "process": "Other, agent",
                    "model": "claude-fable-5-2",
                    "vendor": "Anthropic",
                },
            },
        },
        {
            **external,
            "design_review": {
                **external["design_review"],
                "reviewer": {
                    "process": "Claude Code, preventive",
                    "model": "claude-opus-5-5",
                    "vendor": "Anthropic",
                },
            },
        },
        {
            **external,
            "design_review": {
                **external["design_review"],
                "reviewer": {
                    "process": "Claude Code, preventive",
                    "model": "claude-fable-5-2",
                    "vendor": "xAI",
                },
            },
        },
        {**external, "design_review_sha256": "0" * 64},
        {
            **external,
            "pre_campaign_review": {
                **external["pre_campaign_review"],
                "verdict": "BLOCKING_FINDINGS",
            },
        },
        {
            **external,
            "pre_campaign_review": {
                **external["pre_campaign_review"],
                "head_sha": "9" * 40,
            },
        },
        {
            **external,
            "pre_campaign_review": {
                **external["pre_campaign_review"],
                "reviewer": {"model": "claude-opus-5-5"},
            },
        },
        {**external, "pre_campaign_review_sha256": "0" * 64},
        {**external, "code_tree_returncode": 1},
        {**external, "ancestor_returncode": 1},
        {**external, "historical_b1_code": "0" * 40},
        {**external, "gate_trace_head": "0" * 40},
    ]
    for changed_external in changed_externals:
        expected = _cycle13_oracle(record, **changed_external)
        result = tool.role_scan_cycle13(record, **changed_external)
        assert (result["compared_fields"], result["errors"]) == expected
        assert result["errors"]


CYCLE9_CODE_HEAD = "1284f91e1c4e110706ca654a27d193d60c7f9152"
CYCLE9_CYCLE8_CODE = "53c2e3d50f7d3d74677dde695dd89bdd079961f0"
CYCLE9_REVIEW_ID = "OCOR-DEV-REM-0063-23e92ef60dd8-pre"


def _cycle9_record() -> dict[str, Any]:
    """Synthetic REM-0063 cycle-9 record that satisfies every comparison."""
    reviewer = {
        "agent": "Cursor CLI",
        "model": "cursor-grok-4.6-xhigh",
        "provider": "xAI",
        "reserve": True,
        "independence_limits": ["same vendor as the implementer"],
    }
    role_history = [
        {
            "request_id": "OCOR-DEV-REM-0063-bbb-pre",
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "b" * 40,
            "agent": "Cursor CLI",
            "model": "cursor-grok-4.6-xhigh",
            "provider": "xAI",
            "reserve": True,
        }
    ]
    implementer = {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"}
    return {
        "preventive_review": {
            "request_id": CYCLE9_REVIEW_ID,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "a" * 40,
            "reviewer": reviewer,
        },
        "roles": {
            "preventive_reviewer": {
                **reviewer,
                "request_id": CYCLE9_REVIEW_ID,
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "a" * 40,
            },
            "preventive_review_history": role_history,
            "implementers": [
                {
                    **implementer,
                    "scope": "cycle 9 implementation; the review has not returned",
                },
                {**implementer, "scope": "previous cycle"},
                {
                    "agent": "DeepSeek",
                    "model": "deepseek-v4-pro",
                    "provider": "DeepSeek",
                },
                {
                    "agent": "DeepSeek",
                    "model": "deepseek-flash",
                    "provider": "DeepSeek",
                },
                {
                    "agent": "Claude Code",
                    "model": "claude-opus-5-5",
                    "provider": "Anthropic",
                },
            ],
            "verifier_excluded_providers": ["xAI", "DeepSeek", "Anthropic", "Google"],
        },
        "preventive_review_history": [
            {
                "request_id": "OCOR-DEV-REM-0063-bbb-pre",
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "b" * 40,
                "reviewer": {
                    "agent": "Cursor CLI",
                    "model": "cursor-grok-4.6-xhigh",
                    "provider": "xAI",
                    "reserve": True,
                },
            }
        ],
        "implementer": implementer,
        "commit": CYCLE9_CODE_HEAD,
        "repair_cycle_9": {
            "code_commit": CYCLE9_CODE_HEAD,
            "local_gate": {
                "status": "NOT_RUN",
                "git_diff_check": {
                    "status": "NOT_GREEN",
                    "disposition": "OPEN_PO_DECISION_REQUIRED",
                },
            },
        },
        "repair_cycle_8": {"code_commit": CYCLE9_CYCLE8_CODE},
        "status": "CANDIDATE",
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "pre_campaign_gate": {
            "git_diff_check": {
                "status": "NOT_GREEN",
                "disposition": "OPEN_PO_DECISION_REQUIRED",
            }
        },
    }


def _cycle9_oracle(record: dict[str, Any], head: str) -> tuple[int, list[str]]:
    """Transcription of rem-0063/cycle9/role_scan_cycle9.py, without the tool."""
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    review = record["preventive_review"]
    role = record["roles"]["preventive_reviewer"]
    reviewer = review["reviewer"]
    same("request_id", review["request_id"], role["request_id"])
    same("request_id source", review["request_id"], CYCLE9_REVIEW_ID)
    same("result", review["result"], role["result"])
    same("result source", review["result"], "BLOCKING_FINDINGS")
    same("reviewed_head", review["reviewed_head"], role["reviewed_head"])
    for label in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(f"reviewer.{label}", reviewer[label], role[label])
    same("reviewer.agent source", reviewer["agent"], "Cursor CLI")
    same("reviewer.model source", reviewer["model"], "cursor-grok-4.6-xhigh")
    same("reviewer.provider source", reviewer["provider"], "xAI")
    same("reviewer.reserve source", reviewer["reserve"], True)

    history = record["preventive_review_history"]
    role_history = record["roles"]["preventive_review_history"]
    by_request = {}
    for item in role_history:
        compared[0] += 1
        if item["request_id"] in by_request:
            errors.append(f"duplicate role history {item['request_id']}")
        by_request[item["request_id"]] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        if item["request_id"] in seen:
            errors.append(f"duplicate history request {item['request_id']}")
        seen.add(item["request_id"])
        if item["request_id"] == review["request_id"]:
            errors.append("history request id repeats the current review")
        other = by_request.get(item["request_id"])
        if other is None:
            errors.append(f"history request {item['request_id']} missing from roles")
            continue
        same(f"history {item['request_id']} result", item["result"], other["result"])
        same(
            f"history {item['request_id']} reviewed_head",
            item["reviewed_head"],
            other["reviewed_head"],
        )
        for label in ("agent", "model", "provider"):
            same(
                f"history {item['request_id']} {label}",
                item["reviewer"][label],
                other[label],
            )
        same(
            f"history {item['request_id']} reserve",
            item["reviewer"]["reserve"],
            other["reserve"],
        )
    compared[0] += 1
    if set(by_request) != seen:
        errors.append(
            f"history request ids differ roles_only={sorted(set(by_request) - seen)} "
            f"top_only={sorted(seen - set(by_request))}"
        )

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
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
    cycle9 = [
        item
        for item in listed
        if item.get("agent") == "Grok Build"
        and item.get("model") == "grok-4.7"
        and item.get("provider") == "xAI"
        and "cycle 9" in item.get("scope", "")
    ]
    compared[0] += 1
    if len(cycle9) != 1:
        errors.append(f"cycle-9 implementer entries: {len(cycle9)}")
    deepseek = [item for item in listed if item.get("provider") == "DeepSeek"]
    compared[0] += 1
    if len(deepseek) < 2:
        errors.append(f"DeepSeek implementer entries: {len(deepseek)}")
    excluded = record["roles"]["verifier_excluded_providers"]
    providers = {item.get("provider") for item in listed}
    providers.add(reviewer.get("provider"))
    for item in history:
        providers.add(item["reviewer"]["provider"])
    for provider in sorted(providers):
        same(f"excluded contains {provider}", provider in excluded, True)
    same("OpenAI excluded", "OpenAI" in excluded, False)
    for required in ("xAI", "Google", "DeepSeek", "Anthropic"):
        same(f"excluded required {required}", required in excluded, True)

    same("commit", record["commit"], CYCLE9_CODE_HEAD)
    same("argv head", head, CYCLE9_CODE_HEAD)
    same(
        "repair_cycle_9.code_commit",
        record["repair_cycle_9"]["code_commit"],
        CYCLE9_CODE_HEAD,
    )
    same(
        "repair_cycle_8.code_commit",
        record["repair_cycle_8"]["code_commit"],
        CYCLE9_CYCLE8_CODE,
    )
    same("status", record["status"], "CANDIDATE")
    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    gate = record["pre_campaign_gate"]["git_diff_check"]
    same("pre_campaign git_diff status", gate["status"], "NOT_GREEN")
    same(
        "pre_campaign git_diff disposition",
        gate["disposition"],
        "OPEN_PO_DECISION_REQUIRED",
    )
    cycle9_gate = record["repair_cycle_9"]["local_gate"]["git_diff_check"]
    same("cycle9 git_diff status", cycle9_gate["status"], "NOT_GREEN")
    same(
        "cycle9 git_diff disposition",
        cycle9_gate["disposition"],
        "OPEN_PO_DECISION_REQUIRED",
    )
    same("cycle9 local gate", record["repair_cycle_9"]["local_gate"]["status"], "NOT_RUN")
    same(
        "cycle9 review not invented",
        "has not returned" in cycle9[0]["scope"] if cycle9 else False,
        True,
    )
    return compared[0], errors


def test_role_scan_cycle9(tool: Any) -> None:
    record = _cycle9_record()
    result = tool.role_scan_cycle9(record, CYCLE9_CODE_HEAD)
    assert result == {
        "head": CYCLE9_CODE_HEAD,
        "compared_fields": _cycle9_oracle(record, CYCLE9_CODE_HEAD)[0],
        "errors": [],
    }
    assert tool.CYCLE9_CODE_HEAD == CYCLE9_CODE_HEAD
    assert tool.CYCLE9_CYCLE8_CODE == CYCLE9_CYCLE8_CODE
    assert tool.CYCLE9_REVIEW_ID == CYCLE9_REVIEW_ID


def test_role_scan_cycle9_rejects_malformed_input(tool: Any) -> None:
    record = _cycle9_record()
    for bad_record in (None, {}, [], "", 3, {"preventive_review": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle9(bad_record, CYCLE9_CODE_HEAD)
    for bad_head in (None, "", 3, ["a"]):
        with pytest.raises(ValueError):
            tool.role_scan_cycle9(record, bad_head)
    broken = _cycle9_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle9(broken, CYCLE9_CODE_HEAD)
    broken = _cycle9_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle9(broken, CYCLE9_CODE_HEAD)
    broken = _cycle9_record()
    broken["repair_cycle_9"]["local_gate"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle9(broken, CYCLE9_CODE_HEAD)
    broken = _cycle9_record()
    broken["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.role_scan_cycle9(broken, CYCLE9_CODE_HEAD)


def test_role_scan_cycle9_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the role scan of REM-0063, row 293.

    The oracle transcribes rem-0063/cycle9/role_scan_cycle9.py: the same
    comparisons over the preventive review, its role entry, the two review
    histories, the implementers and the record facts. It imports no production
    code and never runs the source.
    """
    record = _cycle9_record()
    assert tool.role_scan_cycle9(record, CYCLE9_CODE_HEAD)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    duplicate_history = __import__("copy").deepcopy(
        record["preventive_review_history"][0]
    )
    mutations = [
        (("preventive_review", "request_id"), "OCOR-DEV-REM-0063-zzz-pre"),
        (("preventive_review", "reviewer", "model"), "cursor-grok-4.6-high"),
        (("preventive_review", "reviewer", "reserve"), False),
        (("preventive_review", "reviewer", "independence_limits"), []),
        (("preventive_review_history", 0, "reviewed_head"), "c" * 40),
        (("preventive_review_history", 0, "reviewer", "agent"), "Codex"),
        (("preventive_review_history", 0, "reviewer", "reserve"), False),
        (("preventive_review_history",), [duplicate_history, duplicate_history]),
        (("roles", "preventive_review_history"), []),
        (("roles", "preventive_review_history", 0, "result"), "PASS"),
        (("roles", "verifier_excluded_providers"), ["xAI", "DeepSeek", "Anthropic"]),
        (
            ("roles", "verifier_excluded_providers"),
            ["xAI", "DeepSeek", "Anthropic", "Google", "OpenAI"],
        ),
        (("roles", "implementers", 2, "provider"), "Other"),
        (("roles", "implementers", 0, "scope"), "cycle 9 implementation"),
        (("roles", "implementers", 0, "scope"), "other"),
        (("implementer", "model"), "grok-4.6"),
        (("repair_cycle_9", "code_commit"), "0" * 40),
        (("repair_cycle_8", "code_commit"), "0" * 40),
        (("claims", "E1"), 1),
        (("status",), "VERIFIED"),
        (("pre_campaign_gate", "git_diff_check", "status"), "PASS"),
        (("repair_cycle_9", "local_gate", "status"), "PASS"),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle9_oracle(changed, CYCLE9_CODE_HEAD)
        result = tool.role_scan_cycle9(changed, CYCLE9_CODE_HEAD)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path

    wrong_head = tool.role_scan_cycle9(record, "0" * 40)
    assert wrong_head["errors"] == _cycle9_oracle(record, "0" * 40)[1]
    assert wrong_head["errors"] == [
        "argv head disagrees: "
        "'0000000000000000000000000000000000000000' != "
        "'1284f91e1c4e110706ca654a27d193d60c7f9152'"
    ]


CYCLE9_REPAIR_CODE_HEAD = "3c2a95f4f00553b181e4ba2d54f69a7d7bd76d4c"
CYCLE9_REPAIR_CYCLE8_CODE = "53c2e3d50f7d3d74677dde695dd89bdd079961f0"
CYCLE9_REPAIR_REVIEW_ID = "OCOR-DEV-REM-0063-3c1fa6fa53a6-pre"
CYCLE9_REPAIR_PRIOR_ID = "OCOR-DEV-REM-0063-23e92ef60dd8-pre"
CYCLE9_REPAIR_D2_ID = "OCOR-DEV-REM-0063-d2e922ecb7c3-pre"


def _cycle9_repair_record() -> dict[str, Any]:
    """Synthetic REM-0063 cycle-9 record that satisfies the repair scan."""
    reviewer = {
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
        "independence_limits": ["same model as an implementer of cycle 7"],
    }
    history_reviewer_xai = {
        "agent": "Cursor CLI",
        "model": "cursor-grok-4.6-xhigh",
        "provider": "xAI",
        "reserve": True,
    }
    history_reviewer_anthropic = {
        "agent": "Claude Code",
        "model": "claude-fable-5-2",
        "provider": "Anthropic",
        "reserve": False,
    }
    role_history = [
        {
            "request_id": CYCLE9_REPAIR_PRIOR_ID,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "b" * 40,
            **history_reviewer_xai,
        },
        {
            "request_id": CYCLE9_REPAIR_D2_ID,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "c" * 40,
            **history_reviewer_anthropic,
        },
    ]
    implementer = {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"}
    return {
        "preventive_review": {
            "request_id": CYCLE9_REPAIR_REVIEW_ID,
            "result": "BLOCKING_FINDINGS",
            "reviewed_head": "a" * 40,
            "reviewer": reviewer,
        },
        "roles": {
            "preventive_reviewer": {
                **reviewer,
                "request_id": CYCLE9_REPAIR_REVIEW_ID,
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "a" * 40,
            },
            "preventive_review_history": role_history,
            "implementers": [
                {
                    **implementer,
                    "scope": (
                        "cycle 9 implementation; review "
                        f"{CYCLE9_REPAIR_REVIEW_ID} recorded"
                    ),
                },
                {**implementer, "scope": "previous cycle"},
                {
                    "agent": "DeepSeek",
                    "model": "deepseek-v4-pro",
                    "provider": "DeepSeek",
                },
                {
                    "agent": "DeepSeek",
                    "model": "deepseek-flash",
                    "provider": "DeepSeek",
                },
                {
                    "agent": "Claude Code",
                    "model": "claude-opus-5-5",
                    "provider": "Anthropic",
                },
            ],
            "verifier_excluded_providers": ["xAI", "DeepSeek", "Anthropic", "Google"],
        },
        "preventive_review_history": [
            {
                "request_id": CYCLE9_REPAIR_PRIOR_ID,
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "b" * 40,
                "reviewer": history_reviewer_xai,
            },
            {
                "request_id": CYCLE9_REPAIR_D2_ID,
                "result": "BLOCKING_FINDINGS",
                "reviewed_head": "c" * 40,
                "reviewer": history_reviewer_anthropic,
            },
        ],
        "implementer": implementer,
        "commit": CYCLE9_REPAIR_CODE_HEAD,
        "repair_cycle_9": {
            "code_commit": CYCLE9_REPAIR_CODE_HEAD,
            "local_gate": {
                "status": "PASS",
                "git_diff_check": {
                    "status": "NOT_GREEN",
                    "disposition": "OPEN_PO_DECISION_REQUIRED",
                },
            },
        },
        "repair_cycle_8": {"code_commit": CYCLE9_REPAIR_CYCLE8_CODE},
        "status": "CANDIDATE",
        "claims": {
            "E1": 0,
            "E2": 0,
            "Verified": 0,
            "runtime_conformance": "NOT_ESTABLISHED",
            "PoC_GO": "NO-GO",
            "Production_readiness": "NO-GO",
        },
        "pre_campaign_gate": {
            "git_diff_check": {
                "status": "NOT_GREEN",
                "disposition": "OPEN_PO_DECISION_REQUIRED",
            }
        },
    }


def _cycle9_repair_oracle(record: dict[str, Any], head: str) -> tuple[int, list[str]]:
    """Transcription of rem-0063/cycle9/role_scan_cycle9_repair.py, without the tool."""
    errors: list[str] = []
    compared = [0]

    def same(label: str, left: object, right: object) -> None:
        compared[0] += 1
        if left != right:
            errors.append(f"{label} disagrees: {left!r} != {right!r}")

    review = record["preventive_review"]
    role = record["roles"]["preventive_reviewer"]
    reviewer = review["reviewer"]
    same("request_id", review["request_id"], role["request_id"])
    same("request_id source", review["request_id"], CYCLE9_REPAIR_REVIEW_ID)
    same("result", review["result"], role["result"])
    same("result source", review["result"], "BLOCKING_FINDINGS")
    same("reviewed_head", review["reviewed_head"], role["reviewed_head"])
    for label in ("agent", "model", "provider", "reserve", "independence_limits"):
        same(f"reviewer.{label}", reviewer[label], role[label])
    same("reviewer.agent source", reviewer["agent"], "Claude Code")
    same("reviewer.model source", reviewer["model"], "claude-fable-5-2")
    same("reviewer.provider source", reviewer["provider"], "Anthropic")
    same("reviewer.reserve source", reviewer["reserve"], False)

    history = record["preventive_review_history"]
    role_history = record["roles"]["preventive_review_history"]
    by_request = {}
    for item in role_history:
        compared[0] += 1
        if item["request_id"] in by_request:
            errors.append(f"duplicate role history {item['request_id']}")
        by_request[item["request_id"]] = item
    seen: set[str] = set()
    for item in history:
        compared[0] += 1
        if item["request_id"] in seen:
            errors.append(f"duplicate history request {item['request_id']}")
        seen.add(item["request_id"])
        if item["request_id"] == review["request_id"]:
            errors.append("history request id repeats the current review")
        other = by_request.get(item["request_id"])
        if other is None:
            errors.append(f"history request {item['request_id']} missing from roles")
            continue
        same(f"history {item['request_id']} result", item["result"], other["result"])
        same(
            f"history {item['request_id']} reviewed_head",
            item["reviewed_head"],
            other["reviewed_head"],
        )
        for label in ("agent", "model", "provider"):
            same(
                f"history {item['request_id']} {label}",
                item["reviewer"][label],
                other[label],
            )
        same(
            f"history {item['request_id']} reserve",
            item["reviewer"]["reserve"],
            other["reserve"],
        )
    compared[0] += 1
    if set(by_request) != seen:
        errors.append(
            f"history request ids differ roles_only={sorted(set(by_request) - seen)} "
            f"top_only={sorted(seen - set(by_request))}"
        )
    for required in (CYCLE9_REPAIR_PRIOR_ID, CYCLE9_REPAIR_D2_ID):
        same(f"history contains {required}", required in seen, True)

    implementer = record["implementer"]
    listed = record["roles"]["implementers"]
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
    cycle9 = [
        item
        for item in listed
        if item.get("agent") == "Grok Build"
        and item.get("model") == "grok-4.7"
        and item.get("provider") == "xAI"
        and "cycle 9" in item.get("scope", "")
    ]
    compared[0] += 1
    if len(cycle9) != 1:
        errors.append(f"cycle-9 implementer entries: {len(cycle9)}")
    deepseek = [item for item in listed if item.get("provider") == "DeepSeek"]
    compared[0] += 1
    if len(deepseek) < 2:
        errors.append(f"DeepSeek implementer entries: {len(deepseek)}")
    excluded = record["roles"]["verifier_excluded_providers"]
    providers = {item.get("provider") for item in listed}
    providers.add(reviewer.get("provider"))
    for item in history:
        providers.add(item["reviewer"]["provider"])
    for provider in sorted(providers):
        same(f"excluded contains {provider}", provider in excluded, True)
    same("OpenAI excluded", "OpenAI" in excluded, False)
    for required in ("xAI", "Google", "DeepSeek", "Anthropic"):
        same(f"excluded required {required}", required in excluded, True)

    same("commit", record["commit"], CYCLE9_REPAIR_CODE_HEAD)
    same("argv head", head, CYCLE9_REPAIR_CODE_HEAD)
    same(
        "repair_cycle_9.code_commit",
        record["repair_cycle_9"]["code_commit"],
        CYCLE9_REPAIR_CODE_HEAD,
    )
    same(
        "repair_cycle_8.code_commit",
        record["repair_cycle_8"]["code_commit"],
        CYCLE9_REPAIR_CYCLE8_CODE,
    )
    same("status", record["status"], "CANDIDATE")
    claims = record["claims"]
    same("claims.E1", claims.get("E1"), 0)
    same("claims.E2", claims.get("E2"), 0)
    same("claims.Verified", claims.get("Verified"), 0)
    same("claims.runtime", claims.get("runtime_conformance"), "NOT_ESTABLISHED")
    same("claims.PoC_GO", claims.get("PoC_GO"), "NO-GO")
    same("claims.Production_readiness", claims.get("Production_readiness"), "NO-GO")
    gate = record["pre_campaign_gate"]["git_diff_check"]
    same("pre_campaign git_diff status", gate["status"], "NOT_GREEN")
    same(
        "pre_campaign git_diff disposition",
        gate["disposition"],
        "OPEN_PO_DECISION_REQUIRED",
    )
    cycle9_gate = record["repair_cycle_9"]["local_gate"]["git_diff_check"]
    same("cycle9 git_diff status", cycle9_gate["status"], "NOT_GREEN")
    same(
        "cycle9 git_diff disposition",
        cycle9_gate["disposition"],
        "OPEN_PO_DECISION_REQUIRED",
    )
    same("cycle9 local gate", record["repair_cycle_9"]["local_gate"]["status"], "PASS")
    same(
        "cycle9 review recorded",
        CYCLE9_REPAIR_REVIEW_ID in cycle9[0]["scope"] if cycle9 else False,
        True,
    )
    return compared[0], errors


def test_role_scan_cycle9_repair(tool: Any) -> None:
    record = _cycle9_repair_record()
    result = tool.role_scan_cycle9_repair(record, CYCLE9_REPAIR_CODE_HEAD)
    assert result == {
        "head": CYCLE9_REPAIR_CODE_HEAD,
        "compared_fields": _cycle9_repair_oracle(record, CYCLE9_REPAIR_CODE_HEAD)[0],
        "errors": [],
    }
    assert tool.CYCLE9_REPAIR_CODE_HEAD == CYCLE9_REPAIR_CODE_HEAD
    assert tool.CYCLE9_REPAIR_CYCLE8_CODE == CYCLE9_REPAIR_CYCLE8_CODE
    assert tool.CYCLE9_REPAIR_REVIEW_ID == CYCLE9_REPAIR_REVIEW_ID
    assert tool.CYCLE9_REPAIR_PRIOR_ID == CYCLE9_REPAIR_PRIOR_ID
    assert tool.CYCLE9_REPAIR_D2_ID == CYCLE9_REPAIR_D2_ID


def test_role_scan_cycle9_repair_rejects_malformed_input(tool: Any) -> None:
    record = _cycle9_repair_record()
    for bad_record in (None, {}, [], "", 3, {"preventive_review": {}}):
        with pytest.raises(ValueError):
            tool.role_scan_cycle9_repair(bad_record, CYCLE9_REPAIR_CODE_HEAD)
    for bad_head in (None, "", 3, ["a"]):
        with pytest.raises(ValueError):
            tool.role_scan_cycle9_repair(record, bad_head)
    broken = _cycle9_repair_record()
    broken["roles"]["implementers"] = [None]
    with pytest.raises(ValueError):
        tool.role_scan_cycle9_repair(broken, CYCLE9_REPAIR_CODE_HEAD)
    broken = _cycle9_repair_record()
    broken["preventive_review_history"][0]["reviewer"] = {"agent": "Codex"}
    with pytest.raises(ValueError):
        tool.role_scan_cycle9_repair(broken, CYCLE9_REPAIR_CODE_HEAD)
    broken = _cycle9_repair_record()
    broken["repair_cycle_9"]["local_gate"] = None
    with pytest.raises(ValueError):
        tool.role_scan_cycle9_repair(broken, CYCLE9_REPAIR_CODE_HEAD)
    broken = _cycle9_repair_record()
    broken["roles"]["verifier_excluded_providers"] = [1]
    with pytest.raises(ValueError):
        tool.role_scan_cycle9_repair(broken, CYCLE9_REPAIR_CODE_HEAD)
    broken = _cycle9_repair_record()
    broken["roles"]["implementers"][0]["scope"] = 3
    with pytest.raises(ValueError):
        tool.role_scan_cycle9_repair(broken, CYCLE9_REPAIR_CODE_HEAD)


def test_role_scan_cycle9_repair_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the cycle-9 repair scan, row 294.

    The oracle transcribes rem-0063/cycle9/role_scan_cycle9_repair.py: the same
    comparisons over the preventive review, its role entry, the two review
    histories, the implementers and the record facts. It imports no production
    code and never runs the source.
    """
    record = _cycle9_repair_record()
    assert tool.role_scan_cycle9_repair(record, CYCLE9_REPAIR_CODE_HEAD)["errors"] == []

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    duplicate_history = __import__("copy").deepcopy(record["preventive_review_history"][0])
    mutations = [
        (("preventive_review", "request_id"), "OCOR-DEV-REM-0063-zzz-pre"),
        (("preventive_review", "reviewer", "model"), "claude-opus-5-5"),
        (("preventive_review", "reviewer", "reserve"), True),
        (("preventive_review", "reviewer", "independence_limits"), []),
        (("preventive_review_history", 0, "reviewed_head"), "d" * 40),
        (("preventive_review_history", 0, "reviewer", "agent"), "Codex"),
        (("preventive_review_history", 0, "reviewer", "reserve"), False),
        (("preventive_review_history", 0, "request_id"), CYCLE9_REPAIR_REVIEW_ID),
        (("preventive_review_history",), [duplicate_history, duplicate_history]),
        (("roles", "preventive_review_history"), []),
        (("roles", "preventive_review_history", 0, "result"), "PASS"),
        (("roles", "verifier_excluded_providers"), ["xAI", "DeepSeek", "Anthropic"]),
        (
            ("roles", "verifier_excluded_providers"),
            ["xAI", "DeepSeek", "Anthropic", "Google", "OpenAI"],
        ),
        (("roles", "implementers", 2, "provider"), "Other"),
        (("roles", "implementers", 0, "scope"), "cycle 9 implementation"),
        (("roles", "implementers", 0, "scope"), "other"),
        (("implementer", "model"), "grok-4.6"),
        (("repair_cycle_9", "code_commit"), "0" * 40),
        (("repair_cycle_8", "code_commit"), "0" * 40),
        (("claims", "E1"), 1),
        (("status",), "VERIFIED"),
        (("pre_campaign_gate", "git_diff_check", "status"), "PASS"),
        (("repair_cycle_9", "local_gate", "status"), "NOT_RUN"),
    ]
    for path, value in mutations:
        changed = mutate(path, value)
        expected = _cycle9_repair_oracle(changed, CYCLE9_REPAIR_CODE_HEAD)
        result = tool.role_scan_cycle9_repair(changed, CYCLE9_REPAIR_CODE_HEAD)
        assert (result["compared_fields"], result["errors"]) == expected, path
        assert result["errors"], path

    wrong_head = tool.role_scan_cycle9_repair(record, "0" * 40)
    assert wrong_head["errors"] == _cycle9_repair_oracle(record, "0" * 40)[1]
    assert wrong_head["errors"] == [
        "argv head disagrees: "
        "'0000000000000000000000000000000000000000' != "
        "'3c2a95f4f00553b181e4ba2d54f69a7d7bd76d4c'"
    ]


COHERENCE_KEYS = {"agent", "iterations", "model", "provider", "role"}
COHERENCE_ITALIAN = (
    r"\b(della|delle|degli|che|una|sono|nella|questo|questa|iterazione|decisione)\b"
)


def _coherence_record() -> dict[str, Any]:
    request = {
        "id": "REM-0075-TRANSFER-PERIMETER",
        "path": "reports/development/decision_requests/REM-0075-TRANSFER-PERIMETER.md",
        "commit": "a" * 40,
        "sha256": hashlib.sha256(b"request at publication").hexdigest(),
        "disposition_commit": "c" * 40,
        "disposition_sha256": hashlib.sha256(b"request at disposition").hexdigest(),
    }
    return {
        "implementers": [
            {
                "agent": "OpenCode",
                "iterations": "1-36",
                "model": "subq-savant-1.4",
                "provider": "Subquadratic",
                "role": "implementer",
            },
            {
                "agent": "Codex",
                "iterations": "1-35",
                "model": "gpt-6.3-astra",
                "provider": "OpenAI",
                "role": "analyst",
            },
        ],
        "roles": {
            "implementers": [
                {
                    "agent": "OpenCode",
                    "model": "subq-savant-1.4",
                    "provider": "Subquadratic",
                },
                {"agent": "Codex", "model": "gpt-6.3-astra", "provider": "OpenAI"},
            ],
            "preventive_reviewer": {
                "agent": "Antigravity CLI",
                "model": "gemini-4-carbon-high",
                "provider": "Google",
                "reserve_reviewer": False,
            },
        },
        "preventive_review": {
            "reviewer": {
                "agent": "Antigravity CLI",
                "model": "gemini-4-carbon-high",
                "provider": "Google",
            },
            "reserve_reviewer": False,
        },
        "decided_requests": [request],
        "tdd": {"red": {"commit": "e" * 40}, "green": {"commit": "f" * 40}},
        "input_robustness_self_check": {
            "refactor": "1" * 40,
            "red": ["2" * 40],
            "green": ["3" * 40],
        },
        "requalifications_planned": {
            "classification": [
                {
                    "task_id": "OCOR-DEV-0005",
                    "latest_record": "reports/evidence/G0/OCOR-DEV-0005.json",
                }
            ]
        },
        "note": "English record text with one sentence.",
    }


def _coherence_observations(
    record: dict[str, Any],
) -> tuple[dict[tuple[str, str], bytes], dict[str, bytes], set[str], set[str]]:
    request = record["decided_requests"][0]
    objects = {
        (request["commit"], request["path"]): b"request at publication",
        (request["disposition_commit"], request["path"]): b"request at disposition",
    }
    head_files = {request["path"]: b"request at disposition"}
    ancestors = {"e" * 40, "f" * 40, "1" * 40, "2" * 40, "3" * 40}
    existing = {"reports/evidence/G0/OCOR-DEV-0005.json"}
    return objects, head_files, ancestors, existing


def _coherence_oracle(
    record: dict[str, Any],
    objects: dict[tuple[str, str], bytes],
    head_files: dict[str, bytes],
    ancestors: set[str],
    existing: set[str],
) -> tuple[int, list[str]]:
    """Transcribes rem-0060/iter6/coherence_scan.py without running it.

    Git shows, head files, ancestors and existing paths are the observations
    the caller supplies in place of subprocess and filesystem access. The
    source condition ``"NCP-" not in o[:0]`` is always true, because
    ``o[:0]`` is the empty string: the oracle keeps that effective behaviour.
    """
    italian = __import__("re").compile(COHERENCE_ITALIAN)
    errors: list[str] = []
    compared = 0
    identities = set()
    for imp in record.get("implementers", []):
        compared += 1
        if set(imp) != COHERENCE_KEYS:
            errors.append(
                f"implementer keys {sorted(imp)} differ from {sorted(COHERENCE_KEYS)}"
            )
        identities.add((imp.get("agent"), imp.get("model"), imp.get("provider")))
    roles = record.get("roles") or {}
    for imp in roles.get("implementers", []):
        compared += 1
        if (imp.get("agent"), imp.get("model"), imp.get("provider")) not in identities:
            errors.append(f"roles.implementers {imp} not in implementers")
    pr = record.get("preventive_review") or {}
    if pr and roles.get("preventive_reviewer"):
        compared += 1
        a, b = pr.get("reviewer", {}), roles["preventive_reviewer"]
        for k in ("agent", "model", "provider"):
            if a.get(k) != b.get(k):
                errors.append(
                    f"preventive reviewer {k}: {a.get(k)!r} vs roles {b.get(k)!r}"
                )
        if pr.get("reserve_reviewer") != b.get("reserve_reviewer"):
            errors.append(
                "reserve flag of the preventive reviewer differs "
                "between preventive_review and roles"
            )
    for d in record.get("decided_requests", []):
        for commit, digest in (
            (d["commit"], d["sha256"]),
            (d["disposition_commit"], d["disposition_sha256"]),
        ):
            compared += 1
            shown = objects.get((commit, d["path"]))
            if shown is None or hashlib.sha256(shown).hexdigest() != digest:
                errors.append(
                    f"{d['id']}: {d['path']} at {commit[:12]} "
                    f"does not have sha256 {digest[:12]}"
                )
            if len(commit) != 40 or len(digest) != 64:
                errors.append(f"{d['id']}: abbreviated commit or digest")
        compared += 1
        head = head_files.get(d["path"], b"")
        if hashlib.sha256(head).hexdigest() != d["disposition_sha256"]:
            errors.append(
                f"{d['id']}: the file on the head is not byte-identical "
                "to the disposition commit"
            )
    commits = {
        k: v["commit"]
        for k, v in record.get("tdd", {}).items()
        if isinstance(v, dict) and "commit" in v
    }
    sc = record.get("input_robustness_self_check", {})
    for k in ("refactor",):
        if sc.get(k):
            commits[f"self_check.{k}"] = sc[k]
    for k in ("red", "green"):
        for i, c in enumerate(sc.get(k, [])):
            commits[f"self_check.{k}[{i}]"] = c
    for k, c in commits.items():
        compared += 1
        if c not in ancestors:
            errors.append(f"{k}: commit {c} not in the history of the head")
    for c in record.get("requalifications_planned", {}).get("classification", []):
        compared += 1
        if c["latest_record"] not in existing:
            errors.append(f"{c['task_id']}: latest record {c['latest_record']} missing")

    def walk(o: Any, path: str) -> None:
        nonlocal compared
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, str) and " " in o:
            compared += 1
            if italian.search(o):
                errors.append(
                    f"{path}: free text not in the language of the record: {o[:80]!r}"
                )

    walk(
        {k: v for k, v in record.items() if k not in ("acceptance_criteria_results",)},
        "record",
    )
    return compared, errors


def test_coherence_scan(tool: Any) -> None:
    record = _coherence_record()
    objects, head_files, ancestors, existing = _coherence_observations(record)
    result = tool.coherence_scan(
        record,
        objects=objects,
        head_files=head_files,
        ancestors=ancestors,
        existing_paths=existing,
    )
    assert result == {
        "fields_compared": _coherence_oracle(
            record, objects, head_files, ancestors, existing
        )[0],
        "errors": [],
    }
    assert tool.COHERENCE_KEYS == frozenset(COHERENCE_KEYS)


def test_coherence_scan_rejects_malformed_input(tool: Any) -> None:
    record = _coherence_record()
    objects, head_files, ancestors, existing = _coherence_observations(record)

    def scan(
        value: object = record,
        obj: object = objects,
        hf: object = head_files,
        anc: object = ancestors,
        ex: object = existing,
    ) -> Any:
        return tool.coherence_scan(
            value, objects=obj, head_files=hf, ancestors=anc, existing_paths=ex
        )

    for bad_record in (None, [], "", 3):
        with pytest.raises(ValueError):
            scan(bad_record)
    for bad_objects in (None, [], {("only-one",): b"x"}, {("a" * 40, "p"): "text"}):
        with pytest.raises(ValueError):
            scan(obj=bad_objects)
    for bad_head_files in (None, [], {"p": "text"}):
        with pytest.raises(ValueError):
            scan(hf=bad_head_files)
    for bad_ancestors in (None, "a" * 40, [1]):
        with pytest.raises(ValueError):
            scan(anc=bad_ancestors)
    for bad_existing in (None, "path", [1]):
        with pytest.raises(ValueError):
            scan(ex=bad_existing)
    broken = _coherence_record()
    broken["implementers"] = [None]
    with pytest.raises(ValueError):
        scan(broken)
    broken = _coherence_record()
    broken["roles"] = {"implementers": [None]}
    with pytest.raises(ValueError):
        scan(broken)
    broken = _coherence_record()
    broken["decided_requests"][0]["commit"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _coherence_record()
    broken["tdd"]["red"]["commit"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _coherence_record()
    broken["input_robustness_self_check"]["green"] = [None]
    with pytest.raises(ValueError):
        scan(broken)
    broken = _coherence_record()
    broken["requalifications_planned"]["classification"][0]["latest_record"] = 7
    with pytest.raises(ValueError):
        scan(broken)


def test_coherence_scan_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the coherence scan of REM-0060, row 280.

    The oracle transcribes rem-0060/iter6/coherence_scan.py: the same
    comparisons over the implementers, the roles, the preventive review, the
    decided requests, the TDD and self-check commits, the planned
    requalifications and the language of the free texts. It imports no
    production code and never runs the source.
    """
    record = _coherence_record()
    objects, head_files, ancestors, existing = _coherence_observations(record)

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    def probe(
        changed: dict[str, Any],
        obj: dict[tuple[str, str], bytes] = objects,
        hf: dict[str, bytes] = head_files,
        anc: set[str] = ancestors,
        ex: set[str] = existing,
    ) -> None:
        expected = _coherence_oracle(changed, obj, hf, anc, ex)
        result = tool.coherence_scan(
            changed, objects=obj, head_files=hf, ancestors=anc, existing_paths=ex
        )
        assert (result["fields_compared"], result["errors"]) == expected
        assert result["errors"], changed

    assert _coherence_oracle(record, objects, head_files, ancestors, existing)[1] == []
    mutations = [
        (("implementers", 0, "extra"), "x"),
        (("roles", "implementers", 0, "provider"), "Other"),
        (("preventive_review", "reviewer", "model"), "gemini-4-carbon-low"),
        (("preventive_review", "reserve_reviewer"), True),
        (("decided_requests", 0, "sha256"), "0" * 64),
        (("decided_requests", 0, "commit"), "a" * 12),
        (("decided_requests", 0, "disposition_sha256"), "0" * 64),
        (("decided_requests", 0, "path"), "reports/development/decision_requests/OTHER.md"),
        (("tdd", "red", "commit"), "9" * 40),
        (("input_robustness_self_check", "green"), ["9" * 40]),
        (("note",), "Questo testo è in italiano con una decisione."),
        (
            ("requalifications_planned", "classification", 0, "latest_record"),
            "reports/evidence/G0/absent.json",
        ),
    ]
    for path, value in mutations:
        probe(mutate(path, value))

    request = record["decided_requests"][0]
    without_object = dict(objects)
    del without_object[(request["commit"], request["path"])]
    probe(record, obj=without_object)
    probe(record, hf={})
    probe(record, anc=set())
    probe(record, ex=set())


CYCLE10_BRANCH = "governed/ocor-dev-rem-0063-mcp-profile"
CYCLE10_REVIEW_ID = "OCOR-DEV-REM-0063-5c1d2e3f4a5b-pre"
CYCLE10_SECOND_REVIEW_ID = "OCOR-DEV-REM-0063-6d2e3f4a5b6c-pre"
CYCLE10_CONTRACT_REVIEWER = {
    "agent": "Claude Code",
    "model": "claude-fable-5-2",
    "provider": "Anthropic",
    "reserve": False,
    "assignment": "contract review of the cycle 10 design",
    "status": "COMPLETED",
}
CYCLE10_IMPLEMENTERS = [
    {"agent": "Grok Build", "model": "grok-4.7", "provider": "xAI"},
    {"agent": "Codex", "model": "gpt-6.3-astra", "provider": "OpenAI"},
]
CYCLE10_VERIFIER = {
    "agent": "Claude Code",
    "model": "claude-opus-5-5",
    "provider": "Anthropic",
    "effort": "max",
    "assignment": "VERIFIER-CLAUDE-REM0063 (2026-11-16)",
    "independence_limits": [
        "The preventive reviewer is of the same provider, with another model."
    ],
}


def _cycle10_prereviews() -> dict[str, bytes]:
    return {
        CYCLE10_REVIEW_ID: encode(
            {
                "head_sha": "1" * 40,
                "verdict": "BLOCKING_FINDINGS",
                "reviewer": {"model": "claude-fable-5-2", "provider": "Anthropic"},
                "findings": [
                    {"id": "P1", "severity": "blocking"},
                    {"id": "P2", "severity": "advisory"},
                ],
            }
        ),
        CYCLE10_SECOND_REVIEW_ID: encode(
            {
                "head_sha": "2" * 40,
                "verdict": "ACCEPTED",
                "reviewer": {"model": "claude-fable-5-2", "vendor": "Anthropic"},
                "findings": [],
            }
        ),
    }


def _cycle10_external() -> dict[str, bytes]:
    return {"matrix.raw.log": b"raw red log\n", "matrix.xml": b"<testsuite/>\n"}


def _cycle10_record() -> dict[str, Any]:
    prereviews = _cycle10_prereviews()
    diagnoses = (
        (CYCLE10_REVIEW_ID, "1" * 40, "BLOCKING_FINDINGS"),
        (CYCLE10_SECOND_REVIEW_ID, "2" * 40, "ACCEPTED"),
    )
    reviews = []
    for request_id, reviewed_head, result in diagnoses:
        findings = json.loads(prereviews[request_id])["findings"]
        reviews.append(
            {
                "request_id": request_id,
                "sha256": hashlib.sha256(prereviews[request_id]).hexdigest(),
                "reviewed_head": reviewed_head,
                "result": result,
                "model": "claude-fable-5-2",
                "provider": "Anthropic",
                "dispositions": [{"id": item["id"]} for item in findings],
                "finding_counts": dict(
                    Counter(item["severity"] for item in findings)
                ),
            }
        )
    external = _cycle10_external()
    return {
        "commit": "d" * 40,
        "commands": [{"command": "pytest -q reports/tests/test_ocor_dev_rem_0063.py"}],
        "environment": {
            "branch": CYCLE10_BRANCH,
            "jsonschema": "4.26.0",
            "referencing": "0.37.0",
        },
        "implementer": dict(CYCLE10_IMPLEMENTERS[-1]),
        "roles": {
            "contract_reviewer": dict(CYCLE10_CONTRACT_REVIEWER),
            "implementers": [dict(item) for item in CYCLE10_IMPLEMENTERS],
            "final_verifier": dict(CYCLE10_VERIFIER),
            "verifier_excluded_providers": ["OpenAI", "xAI"],
        },
        "repair_cycle_10": {
            "contract_reviewer": dict(CYCLE10_CONTRACT_REVIEWER),
            "contract_reviews": reviews,
            "contract_reviews_completed": 2,
            "maximum_contract_reviews": 2,
            "test_contract_commit": "d" * 40,
            "red": {
                "execution_commit": "d" * 40,
                "command": "pytest -q reports/tests/test_ocor_dev_rem_0063.py",
                "raw_sha256": hashlib.sha256(external["matrix.raw.log"]).hexdigest(),
                "junit_sha256": hashlib.sha256(external["matrix.xml"]).hexdigest(),
            },
            "limits": {"full_campaign": "NOT_EXECUTED"},
        },
    }


def _cycle10_contract_oracle(
    record: dict[str, Any],
    prereviews: dict[str, bytes],
    branch: str,
    external: dict[str, bytes],
) -> tuple[int, list[str]]:
    """Transcribes the comparisons of rem-0063/cycle10-contract-final/scan_roles.py."""
    d = record
    p = d["repair_cycle_10"]
    checks: list[tuple[str, bool]] = []
    for k in ("agent", "model", "provider", "reserve", "assignment", "status"):
        checks.append(
            (
                "contract reviewer " + k,
                p["contract_reviewer"][k] == d["roles"]["contract_reviewer"][k],
            )
        )
    for k in ("agent", "model", "provider"):
        checks.append(
            (
                "implementer " + k,
                d["implementer"][k] == d["roles"]["implementers"][-1][k],
            )
        )
    for review in p["contract_reviews"]:
        source = prereviews[review["request_id"]]
        r = json.loads(source)
        agent = r["reviewer"]
        for k, okay in [
            ("sha256", hashlib.sha256(source).hexdigest() == review["sha256"]),
            ("head", r["head_sha"] == review["reviewed_head"]),
            ("verdict", r["verdict"] == review["result"]),
            ("model", agent["model"] == review["model"]),
            (
                "provider",
                agent.get("provider", agent.get("vendor")) == review["provider"],
            ),
            (
                "complete dispositions",
                {x["id"] for x in review["dispositions"]}
                == {x["id"] for x in r["findings"]},
            ),
            (
                "finding counts",
                dict(Counter(x["severity"] for x in r["findings"]))
                == review["finding_counts"],
            ),
        ]:
            checks.append((review["request_id"] + " " + k, okay))
    providers = {x["provider"] for x in d["roles"]["implementers"]}
    verifier = d["roles"]["final_verifier"]
    checks.extend(
        [
            (
                "exact excluded implementer providers",
                set(d["roles"]["verifier_excluded_providers"]) == providers,
            ),
            ("no Anthropic implementation", "Anthropic" not in providers),
            ("assigned verifier agent", verifier["agent"] == "Claude Code"),
            ("assigned verifier model", verifier["model"] == "claude-opus-5-5"),
            ("assigned verifier provider", verifier["provider"] == "Anthropic"),
            ("assigned verifier effort", verifier["effort"] == "max"),
            (
                "assigned verifier decision",
                verifier["assignment"] == "VERIFIER-CLAUDE-REM0063 (2026-11-16)",
            ),
            (
                "assigned reviewer model",
                p["contract_reviewer"]["model"] == "claude-fable-5-2",
            ),
            (
                "different reviewer/verifier models",
                verifier["model"] != p["contract_reviewer"]["model"],
            ),
            (
                "same-provider limit declared",
                bool(verifier["independence_limits"])
                and verifier["provider"] == p["contract_reviewer"]["provider"],
            ),
            ("execution commit", p["test_contract_commit"] == d["commit"]),
            ("RED commit", p["red"]["execution_commit"] == d["commit"]),
            ("RED command", p["red"]["command"] == d["commands"][0]["command"]),
            ("actual branch", d["environment"]["branch"] == branch),
            (
                "two completed contract reviews",
                p["contract_reviews_completed"]
                == len(p["contract_reviews"])
                == p["maximum_contract_reviews"]
                == 2,
            ),
            ("full suite absent", p["limits"]["full_campaign"] == "NOT_EXECUTED"),
            ("new environment jsonschema", d["environment"]["jsonschema"] == "4.26.0"),
            ("new environment referencing", d["environment"]["referencing"] == "0.37.0"),
        ]
    )
    for name, key in [("matrix.raw.log", "raw_sha256"), ("matrix.xml", "junit_sha256")]:
        checks.append(
            (
                "external " + name,
                hashlib.sha256(external[name]).hexdigest() == p["red"][key],
            )
        )
    return len(checks), [name for name, okay in checks if not okay]


def test_role_scan_cycle10_contract(tool: Any) -> None:
    record = _cycle10_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()
    result = tool.role_scan_cycle10_contract(
        record, prereviews=prereviews, branch=CYCLE10_BRANCH, external=external
    )
    assert result == {
        "head": record["commit"],
        "compared_fields": _cycle10_contract_oracle(
            record, prereviews, CYCLE10_BRANCH, external
        )[0],
        "errors": [],
        "status": "PASS",
        "implementer_providers": ["OpenAI", "xAI"],
        "excluded_verifier_providers": ["OpenAI", "xAI"],
        "assigned_verifier": record["roles"]["final_verifier"],
        "phase": "A_COMPLETE_CONTRACT_ONLY",
        "production_review_not_performed": True,
    }


def test_role_scan_cycle10_contract_rejects_malformed_input(tool: Any) -> None:
    record = _cycle10_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()

    def scan(
        value: object = record,
        reviews: object = prereviews,
        branch: object = CYCLE10_BRANCH,
        files: object = external,
    ) -> Any:
        return tool.role_scan_cycle10_contract(
            value, prereviews=reviews, branch=branch, external=files
        )

    for bad_record in (None, [], "", 3):
        with pytest.raises(ValueError):
            scan(bad_record)
    for bad_reviews in (None, [], {"x": "text"}, {1: b"x"}):
        with pytest.raises(ValueError):
            scan(reviews=bad_reviews)
    for bad_branch in (None, 3, ""):
        with pytest.raises(ValueError):
            scan(branch=bad_branch)
    for bad_files in (None, [], {"matrix.xml": "text"}):
        with pytest.raises(ValueError):
            scan(files=bad_files)
    broken = _cycle10_record()
    del broken["repair_cycle_10"]
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["roles"]["implementers"] = []
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["roles"]["implementers"][0]["provider"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["roles"]["verifier_excluded_providers"] = "OpenAI"
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["repair_cycle_10"]["contract_reviews"][0]["request_id"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["repair_cycle_10"]["contract_reviews"][0]["dispositions"] = [None]
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_record()
    broken["commands"] = []
    with pytest.raises(ValueError):
        scan(broken)
    missing = dict(prereviews)
    del missing[CYCLE10_REVIEW_ID]
    with pytest.raises(ValueError):
        scan(reviews=missing)
    for bad_document in (b"not json", b"[]", b'{"reviewer": 1}'):
        bad_reviews = dict(prereviews)
        bad_reviews[CYCLE10_REVIEW_ID] = bad_document
        with pytest.raises(ValueError):
            scan(reviews=bad_reviews)
    broken_review = dict(prereviews)
    changed = json.loads(prereviews[CYCLE10_REVIEW_ID])
    changed["findings"] = [None]
    broken_review[CYCLE10_REVIEW_ID] = encode(changed)
    with pytest.raises(ValueError):
        scan(reviews=broken_review)


def test_role_scan_cycle10_contract_matches_the_source_expressions(tool: Any) -> None:
    """Differential proof for the contract role scan of REM-0063, row 284.

    The oracle transcribes rem-0063/cycle10-contract-final/scan_roles.py: the
    same comparisons over the contract reviewer, the implementer, every
    contract review with its prereview document, the verifier assignment and
    the two external campaign files. It imports no production code and never
    runs the source.
    """
    record = _cycle10_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    def probe(
        changed: dict[str, Any],
        reviews: dict[str, bytes] = prereviews,
        branch: str = CYCLE10_BRANCH,
        files: dict[str, bytes] = external,
    ) -> None:
        expected = _cycle10_contract_oracle(changed, reviews, branch, files)
        result = tool.role_scan_cycle10_contract(
            changed, prereviews=reviews, branch=branch, external=files
        )
        assert (result["compared_fields"], result["errors"]) == expected
        assert result["errors"], changed

    assert (
        _cycle10_contract_oracle(record, prereviews, CYCLE10_BRANCH, external)[1]
        == []
    )
    mutations = [
        (("roles", "contract_reviewer", "model"), "claude-sonnet-5-5"),
        (("implementer", "model"), "gpt-6.2-astra"),
        (("repair_cycle_10", "contract_reviews", 0, "sha256"), "0" * 64),
        (("repair_cycle_10", "contract_reviews", 0, "reviewed_head"), "9" * 40),
        (("repair_cycle_10", "contract_reviews", 0, "result"), "ACCEPTED"),
        (("repair_cycle_10", "contract_reviews", 0, "model"), "claude-opus-5-5"),
        (("repair_cycle_10", "contract_reviews", 0, "provider"), "OpenAI"),
        (("repair_cycle_10", "contract_reviews", 0, "dispositions"), []),
        (("repair_cycle_10", "contract_reviews", 0, "finding_counts"), {"blocking": 2}),
        (("roles", "verifier_excluded_providers"), ["OpenAI"]),
        (("roles", "implementers", 1, "provider"), "Anthropic"),
        (("roles", "final_verifier", "agent"), "Cursor"),
        (("roles", "final_verifier", "model"), "claude-fable-5-2"),
        (("roles", "final_verifier", "provider"), "Google"),
        (("roles", "final_verifier", "effort"), "high"),
        (("roles", "final_verifier", "assignment"), "other"),
        (("roles", "final_verifier", "independence_limits"), []),
        (("repair_cycle_10", "contract_reviewer", "model"), "claude-opus-5-5"),
        (("repair_cycle_10", "test_contract_commit"), "e" * 40),
        (("repair_cycle_10", "red", "execution_commit"), "e" * 40),
        (("repair_cycle_10", "red", "command"), "other"),
        (("environment", "branch"), "main"),
        (("repair_cycle_10", "contract_reviews_completed"), 1),
        (("repair_cycle_10", "maximum_contract_reviews"), 3),
        (("repair_cycle_10", "limits", "full_campaign"), "PASS"),
        (("environment", "jsonschema"), "4.26.1"),
        (("environment", "referencing"), "0.37.1"),
    ]
    for path, value in mutations:
        probe(mutate(path, value))
    changed_reviews = dict(prereviews)
    changed = json.loads(prereviews[CYCLE10_REVIEW_ID])
    changed["reviewer"]["model"] = "claude-opus-5-5"
    changed_reviews[CYCLE10_REVIEW_ID] = encode(changed)
    probe(record, reviews=changed_reviews)
    changed_reviews = dict(prereviews)
    changed = json.loads(prereviews[CYCLE10_REVIEW_ID])
    changed["findings"].append({"id": "P3", "severity": "blocking"})
    changed_reviews[CYCLE10_REVIEW_ID] = encode(changed)
    probe(record, reviews=changed_reviews)
    changed_external = dict(external)
    changed_external["matrix.raw.log"] = b"other"
    probe(record, files=changed_external)


def _cycle10_review2_record() -> dict[str, Any]:
    record = _cycle10_record()
    record["status"] = "IN_PROGRESS"
    record["qualifies_requirements"] = False
    record["started_from"] = "c" * 40
    record["roles"]["verifier_excluded_providers"] = ["Anthropic", "OpenAI", "xAI"]
    record["repair_cycle_10"]["contract_review_number_requested"] = 2
    return record


def _cycle10_review2_oracle(
    record: dict[str, Any],
    prereviews: dict[str, bytes],
    branch: str,
    changed: list[str],
    external: dict[str, bytes],
) -> tuple[int, list[str]]:
    """Transcribes the comparisons of rem-0063/cycle10-phase-a-review2/scan_roles.py."""
    d = record
    a = d["repair_cycle_10"]
    checks: list[tuple[str, bool]] = []
    for k in ("agent", "model", "provider", "reserve", "assignment", "status"):
        checks.append(
            (
                "current contract reviewer " + k,
                a["contract_reviewer"][k] == d["roles"]["contract_reviewer"][k],
            )
        )
    for k in ("agent", "model", "provider"):
        checks.append(
            (
                "current implementer " + k,
                d["implementer"][k] == d["roles"]["implementers"][-1][k],
            )
        )
    checks.extend(
        [
            ("execution commit", a["test_contract_commit"] == d["commit"]),
            ("RED execution commit", a["red"]["execution_commit"] == d["commit"]),
            ("RED command", a["red"]["command"] == d["commands"][0]["command"]),
            ("actual branch", d["environment"]["branch"] == branch),
            (
                "review number",
                a["contract_review_number_requested"] == 2
                and a["maximum_contract_reviews"] == 2,
            ),
        ]
    )
    providers = {x["provider"] for x in d["roles"]["implementers"]}
    for p in sorted(providers):
        checks.append(
            ("exclude implementer " + p, p in d["roles"]["verifier_excluded_providers"])
        )
    checks.append(
        (
            "exclude contract reviewer",
            a["contract_reviewer"]["provider"]
            in d["roles"]["verifier_excluded_providers"],
        )
    )
    for historical in a["contract_reviews"]:
        source = prereviews[historical["request_id"]]
        r = json.loads(source)
        agent = r["reviewer"]
        for label, match in [
            ("sha256", hashlib.sha256(source).hexdigest() == historical["sha256"]),
            ("head", r["head_sha"] == historical["reviewed_head"]),
            ("verdict", r["verdict"] == historical["result"]),
            ("model", agent["model"] == historical["model"]),
            (
                "provider",
                agent.get("provider", agent.get("vendor")) == historical["provider"],
            ),
        ]:
            checks.append(("previous contract review " + label, match))
    for name, key in [("matrix.raw.log", "raw_sha256"), ("matrix.xml", "junit_sha256")]:
        checks.append(
            (
                "external digest " + name,
                hashlib.sha256(external[name]).hexdigest() == a["red"][key],
            )
        )
    checks.extend(
        [
            (
                "draft status",
                d["status"] == "IN_PROGRESS" and not d["qualifies_requirements"],
            ),
            ("full suite not executed", a["limits"]["full_campaign"] == "NOT_EXECUTED"),
            ("production unchanged", not "\n".join(changed).strip()),
        ]
    )
    return len(checks), [name for name, okay in checks if not okay]


def test_role_scan_cycle10_phase_a_review2(tool: Any) -> None:
    record = _cycle10_review2_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()
    result = tool.role_scan_cycle10_phase_a_review2(
        record,
        prereviews=prereviews,
        branch=CYCLE10_BRANCH,
        changed_paths=[],
        external=external,
    )
    assert result == {
        "head": record["commit"],
        "compared_fields": _cycle10_review2_oracle(
            record, prereviews, CYCLE10_BRANCH, [], external
        )[0],
        "errors": [],
        "status": "PASS",
        "implementer_providers": ["OpenAI", "xAI"],
        "excluded_verifier_providers": ["Anthropic", "OpenAI", "xAI"],
        "phase": "A_SECOND_CONTRACT_REVIEW_ONLY",
        "production_review_not_performed": True,
    }


def test_role_scan_cycle10_phase_a_review2_rejects_malformed_input(tool: Any) -> None:
    record = _cycle10_review2_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()

    def scan(
        value: object = record,
        reviews: object = prereviews,
        branch: object = CYCLE10_BRANCH,
        changed: object = [],
        files: object = external,
    ) -> Any:
        return tool.role_scan_cycle10_phase_a_review2(
            value,
            prereviews=reviews,
            branch=branch,
            changed_paths=changed,
            external=files,
        )

    for bad_record in (None, [], "", 3):
        with pytest.raises(ValueError):
            scan(bad_record)
    for bad_reviews in (None, [], {"x": "text"}, {1: b"x"}):
        with pytest.raises(ValueError):
            scan(reviews=bad_reviews)
    for bad_branch in (None, 3, ""):
        with pytest.raises(ValueError):
            scan(branch=bad_branch)
    for bad_changed in (None, "text", [1], [None]):
        with pytest.raises(ValueError):
            scan(changed=bad_changed)
    for bad_files in (None, [], {"matrix.xml": "text"}):
        with pytest.raises(ValueError):
            scan(files=bad_files)
    broken = _cycle10_review2_record()
    del broken["repair_cycle_10"]
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["roles"]["implementers"] = []
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["roles"]["implementers"][0]["provider"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["roles"]["verifier_excluded_providers"] = "OpenAI"
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["repair_cycle_10"]["contract_reviews"][0]["request_id"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["commands"] = []
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["status"] = 7
    with pytest.raises(ValueError):
        scan(broken)
    broken = _cycle10_review2_record()
    broken["qualifies_requirements"] = "false"
    with pytest.raises(ValueError):
        scan(broken)
    missing = dict(prereviews)
    del missing[CYCLE10_REVIEW_ID]
    with pytest.raises(ValueError):
        scan(reviews=missing)
    for bad_document in (b"not json", b"[]", b'{"reviewer": 1}', b'{"reviewer": {}}'):
        bad_reviews = dict(prereviews)
        bad_reviews[CYCLE10_REVIEW_ID] = bad_document
        with pytest.raises(ValueError):
            scan(reviews=bad_reviews)


def test_role_scan_cycle10_phase_a_review2_matches_the_source_expressions(
    tool: Any,
) -> None:
    """Differential proof for the second contract review role scan, row 285.

    The oracle transcribes rem-0063/cycle10-phase-a-review2/scan_roles.py: the
    same comparisons over the contract reviewer, the implementer, every
    historical contract review with its prereview document, the verifier
    exclusions, the two external campaign files and the observed branch and
    changed paths. It imports no production code and never runs the source.
    """
    record = _cycle10_review2_record()
    prereviews = _cycle10_prereviews()
    external = _cycle10_external()

    def mutate(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
        changed = __import__("copy").deepcopy(record)
        target: Any = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return changed

    def probe(
        changed: dict[str, Any],
        reviews: dict[str, bytes] = prereviews,
        branch: str = CYCLE10_BRANCH,
        paths: list[str] | None = None,
        files: dict[str, bytes] = external,
    ) -> None:
        observed = [] if paths is None else paths
        expected = _cycle10_review2_oracle(changed, reviews, branch, observed, files)
        result = tool.role_scan_cycle10_phase_a_review2(
            changed,
            prereviews=reviews,
            branch=branch,
            changed_paths=observed,
            external=files,
        )
        assert (result["compared_fields"], result["errors"]) == expected
        assert result["errors"], changed

    assert (
        _cycle10_review2_oracle(record, prereviews, CYCLE10_BRANCH, [], external)[1]
        == []
    )
    mutations = [
        (("roles", "contract_reviewer", "model"), "claude-sonnet-5-5"),
        (("implementer", "model"), "gpt-6.2-astra"),
        (("repair_cycle_10", "contract_reviews", 0, "sha256"), "0" * 64),
        (("repair_cycle_10", "contract_reviews", 0, "reviewed_head"), "9" * 40),
        (("repair_cycle_10", "contract_reviews", 0, "result"), "ACCEPTED"),
        (("repair_cycle_10", "contract_reviews", 0, "model"), "claude-opus-5-5"),
        (("repair_cycle_10", "contract_reviews", 0, "provider"), "OpenAI"),
        (("roles", "verifier_excluded_providers"), ["OpenAI", "xAI"]),
        (("roles", "implementers", 1, "provider"), "Google"),
        (("repair_cycle_10", "contract_reviewer", "provider"), "OpenAI"),
        (("environment", "branch"), "main"),
        (("repair_cycle_10", "contract_review_number_requested"), 1),
        (("repair_cycle_10", "maximum_contract_reviews"), 3),
        (("repair_cycle_10", "limits", "full_campaign"), "PASS"),
        (("status",), "DRAFT"),
        (("qualifies_requirements",), True),
        (("repair_cycle_10", "test_contract_commit"), "e" * 40),
        (("repair_cycle_10", "red", "execution_commit"), "e" * 40),
        (("repair_cycle_10", "red", "command"), "other"),
        (("repair_cycle_10", "red", "raw_sha256"), "0" * 64),
        (("commands", 0, "command"), "other"),
    ]
    for path, value in mutations:
        probe(mutate(path, value))
    probe(record, paths=["ocor-runtime/src/ocor_runtime/c1/mcp_profile.py"])
    changed_reviews = dict(prereviews)
    changed = json.loads(prereviews[CYCLE10_REVIEW_ID])
    changed["reviewer"]["model"] = "claude-opus-5-5"
    changed_reviews[CYCLE10_REVIEW_ID] = encode(changed)
    probe(record, reviews=changed_reviews)
    changed_reviews = dict(prereviews)
    changed = json.loads(prereviews[CYCLE10_SECOND_REVIEW_ID])
    changed["verdict"] = "BLOCKING_FINDINGS"
    changed_reviews[CYCLE10_SECOND_REVIEW_ID] = encode(changed)
    probe(record, reviews=changed_reviews)
    changed_external = dict(external)
    changed_external["matrix.xml"] = b"<testsuite errors='1'/>\n"
    probe(record, files=changed_external)
