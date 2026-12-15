"""Oracles for the original 0061 deposit. No live campaign is run here."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
G6 = ROOT / "reports/evidence/G6"
TASK = "OCOR-DEV-0061"
MODULE = ROOT / "ocor-runtime/tests/conformance/fgm/test_fgm_01_10.py"
CODE = "4ab9cafc0935fc62e8a8862f582330522793a885"
TOOL = ROOT / "scripts/evidence_tools/build_0061.py"


@pytest.fixture(scope="module")
def builder() -> Any:
    spec = importlib.util.spec_from_file_location("build_0061", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def xml() -> ET.Element:
    raw = (G6 / f"{TASK}.log").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "35277c4e1de5de7cd3bfc0593e37e6d3a0613f4e9ed6d47aad606574e079c7ab"
    )
    outputs = [json.loads(row) for row in raw.splitlines()]
    return ET.fromstring(
        next(v["output"] for v in outputs if v["label"] == "task-junit")
    )


def test_bindings_in_both_orders_and_manifest(builder: Any, xml: ET.Element) -> None:
    record = json.loads((G6 / f"{TASK}.json").read_bytes())
    original = json.loads((G6 / "MANIFEST.json").read_bytes())
    expected = [r for r in original["requirement_results"] if r["task_id"] == TASK]
    assert len(expected) == len(record["requirement_results"]) == 13
    for _ in range(2):
        structural, rows = builder.bind(MODULE.read_bytes(), ET.tostring(xml))
        assert structural == record["structural_tests"] and len(structural) == 2
        assert rows == record["requirement_results"]
        xml[0][:] = reversed(xml[0][:])
    old = {
        "artifacts": [
            {"task_id": "other"},
            {"task_id": TASK},
            {"task_id": TASK + "-RAW"},
        ],
        "requirement_results": [{"task_id": TASK}, {"task_id": "keep"}],
        "gate": "G6",
    }
    manifest = builder.manifest(old, rows, b"record", (G6 / f"{TASK}.log").read_bytes())
    assert manifest["artifacts"] == [
        {"task_id": "other"},
        {
            "task_id": TASK,
            "path": TASK + ".json",
            "sha256": hashlib.sha256(b"record").hexdigest(),
        },
        {
            "task_id": TASK + "-RAW",
            "path": TASK + ".log",
            "sha256": record["raw_output_sha256"],
        },
    ]
    assert manifest["requirement_results"] == [{"task_id": "keep"}, *expected]
    assert (
        builder.manifest(manifest, rows, b"record", (G6 / f"{TASK}.log").read_bytes())
        == manifest
    )


@pytest.mark.parametrize("kind", ["failure", "error", "skipped"])
@pytest.mark.parametrize("number", range(1, 11))
def test_outcome_propagates_only_to_related_rows(
    builder: Any, xml: ET.Element, kind: str, number: int
) -> None:
    case = next(
        t
        for t in xml[0]
        if t.get("name", "").startswith(f"test_fgm_{number:02}_negative_")
    )
    ET.SubElement(case, kind)
    xml[0].set(
        "failures" if kind == "failure" else "errors" if kind == "error" else "skipped",
        "1",
    )
    _, rows = builder.bind(MODULE.read_bytes(), ET.tostring(xml))
    bad = [r for r in rows if r["status"] == "FAIL"]
    assert len(bad) == (2 if number in (1, 2, 10) else 1)
    assert all(
        r["negative_test"] == case.get("name")
        and r["result"]
        == {
            "passed": 1,
            "failed": int(kind != "skipped"),
            "skipped": int(kind == "skipped"),
            "not_executed": 0,
        }
        for r in bad
    )


@pytest.mark.parametrize(
    "fault",
    ["missing", "duplicate", "other", "wrong_fixture", "pair", "multiple", "count"],
)
def test_bad_identity_or_count(builder: Any, xml: ET.Element, fault: str) -> None:
    source = MODULE.read_bytes()
    if fault == "missing":
        del xml[0][0]
        xml[0].set("tests", "21")
    elif fault == "duplicate":
        xml[0].append(xml[0][0])
        xml[0].set("tests", "23")
    elif fault == "other":
        xml[0][0].set("name", "test_other")
    elif fault == "wrong_fixture":
        source = source.replace(b"campaign: Campaign", b"untrusted: Campaign")
    elif fault == "pair":
        source = source.replace(b"test_fgm_01_negative_", b"test_fgm_01_positive_")
        xml[0][1].set(
            "name", xml[0][1].attrib["name"].replace("_negative_", "_positive_")
        )
    elif fault == "multiple":
        ET.SubElement(xml[0][0], "error")
        ET.SubElement(xml[0][0], "skipped")
    else:
        xml[0].set("tests", "23")
    with pytest.raises(ValueError):
        builder.bind(source, ET.tostring(xml))


def test_raw_publication(builder: Any) -> None:
    raw = '<testsuite><testcase name="alpha[è]"/><testcase name="beta"/></testsuite>'.encode()
    log = builder.Log()
    digest = log.add("probe-junit", "cmd", 0, raw)
    row = json.loads(log.bytes())
    assert row["sha256"] == digest == hashlib.sha256(row["output"].encode()).hexdigest()
    assert log.sources == {"probe-junit": hashlib.sha256(raw).hexdigest()}
    assert log.identities == {"probe-junit": 1}
    name = "alpha[sha256:" + hashlib.sha256("alpha[è]".encode()).hexdigest() + "]"
    assert [t.get("name") for t in ET.fromstring(row["output"])] == [name, "beta"]
    with pytest.raises(ValueError):
        log.add("probe-junit", "cmd", 0, raw)


@pytest.mark.parametrize(
    ("label", "data", "bad"),
    [
        (
            "full-suite-campaign-result",
            dict(
                candidate_head=CODE,
                counts=dict(tests=22, skipped=0, failures=0, errors=0),
                status="PASS",
            ),
            dict(candidate_head="wrong"),
        ),
        ("exact-junit-union", dict(status="PASS"), dict(status="FAIL")),
        ("session-teardown-result", dict(status="PASS"), dict(status="FAIL")),
        (
            "mutation-probe-result",
            {"M0-baseline": {"exit_code": 0}, "mutants": {"a": {}}, "survivors": []},
            {"survivors": ["a"]},
        ),
        (
            "mutation-probe-result",
            {"M0-baseline": {"exit_code": 0}, "mutants": {"a": {}}, "survivors": []},
            {"M0-baseline": {"exit_code": 1}},
        ),
    ],
)
def test_artifact_status(
    builder: Any, label: str, data: dict[str, Any], bad: dict[str, Any]
) -> None:
    for patch, expected in (({}, "PASS"), (bad, "FAIL")):
        row = builder.artifact(
            builder.Log(), label, "note", json.dumps(data | patch).encode()
        )
        assert row["status"] == expected


@pytest.mark.parametrize("fault", ["missing", "symlink", "changed", "outside", "large"])
def test_archive_boundary(builder: Any, tmp_path: Path, fault: str) -> None:
    folder = tmp_path / "archive"
    folder.mkdir()
    target = tmp_path / "data"
    target.write_bytes(b"private")
    path = folder / "item"
    if fault == "symlink":
        path.symlink_to(target)
    elif fault == "large":
        path.write_bytes(b"x" * 2097153)
    elif fault == "changed":
        path.write_bytes(b"changed")
    name = "../data" if fault == "outside" else "item"
    if fault == "changed":
        with pytest.raises(ValueError):
            builder.verify_sources({name: path.read_bytes()})
    else:
        with pytest.raises((ValueError, OSError)):
            builder.acquire(folder, name)


def test_no_partial_output(tmp_path: Path) -> None:
    (tmp_path / "q").mkdir()
    (tmp_path / "q/commands.json").write_text('[{"label":"private"}]')
    result = subprocess.run(
        [sys.executable, str(TOOL), str(tmp_path)], capture_output=True, timeout=10
    )
    assert result.returncode == 2 and not result.stdout
    assert result.stderr == b"Invalid 0061 archive or Git input\n"


def test_portfolio_subtests_are_not_extra_testcases(builder: Any) -> None:
    raw = [json.loads(row) for row in (G6 / f"{TASK}.log").read_bytes().splitlines()]
    outputs = {row["label"]: row["output"].encode() for row in raw}
    xml = outputs["reports-portfolio-junit"]
    summary = outputs["reports-portfolio"]
    assert len(list(ET.fromstring(xml).iter("testcase"))) == 297
    assert b"297 passed, 103 subtests passed" in summary
    row = builder.artifact(
        builder.Log(), "reports-portfolio-junit", "note", xml, summary
    )
    assert row["result"] == {
        "passed": 400,
        "failed": 0,
        "skipped": 0,
        "not_executed": 0,
    }
    for fault in (
        b"",
        summary.replace(b"103", b"102"),
        summary.replace(b"297", b"298"),
        summary.replace(b"subtests passed", b"subtests failed"),
    ):
        with pytest.raises(ValueError):
            builder.artifact(
                builder.Log(), "reports-portfolio-junit", "note", xml, fault
            )
    with pytest.raises(ValueError):
        builder.artifact(builder.Log(), "task-junit", "note", xml, summary)


def test_interrupted_junit_is_only_a_diagnostic(builder: Any) -> None:
    data = b'<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase /></testsuite>'
    log = builder.Log()
    log.add("diagnostic-attempt1-junit", "diagnostic", 0, data)
    assert log.identities == {"diagnostic-attempt1-junit": 0}
    assert json.loads(log.bytes())["output"].encode() == data
    with pytest.raises(ValueError):
        builder.artifact(builder.Log(), "task-junit", "note", data)
