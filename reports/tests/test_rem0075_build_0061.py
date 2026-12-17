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


# -- REM-0049 producer profile (inventory row 189) -----------------------------


def _junit_document(cases: list[tuple[str | None, str | None, list[str]]]) -> str:
    suite = ET.Element("testsuite")
    for classname, name, children in cases:
        case = ET.SubElement(suite, "testcase")
        if classname is not None:
            case.set("classname", classname)
        if name is not None:
            case.set("name", name)
        for child in children:
            ET.SubElement(case, child)
    return ET.tostring(suite, encoding="unicode")


def _source_junit_cases(xml_text: str) -> list[tuple[str, str, str]]:
    """The REM-0049 source loop, transcribed from its body."""
    out = []
    for case in ET.fromstring(xml_text).iter("testcase"):
        outcome = "PASS"
        for child in case:
            if child.tag in ("failure", "error"):
                outcome = "FAIL"
            elif child.tag == "skipped":
                outcome = "SKIPPED"
        out.append((case.get("classname", ""), case.get("name", ""), outcome))
    return out


def test_rem0049_junit_cases_matches_the_source_loop(builder: Any) -> None:
    classnames = ["", "a.b", "ocor.dev.foo"]
    names = ["", "t[1]", "case[x-y]"]
    children = [[], ["failure"], ["skipped"], ["error"], ["failure", "skipped"], ["skipped", "failure"], ["system-out"]]
    documents = [
        _junit_document([(c, n, ch)])
        for c in classnames
        for n in names
        for ch in children
    ] + [
        _junit_document([(None, None, [])]),
        _junit_document([("x", "y", []), ("x", "y", ["failure"]), ("", "", ["skipped"])]),
    ]
    for document in documents:
        assert builder.rem0049_junit_cases(document) == _source_junit_cases(document)
    with pytest.raises(ValueError):
        builder.rem0049_junit_cases("<testsuite>")
    with pytest.raises(ValueError):
        builder.rem0049_junit_cases(b"<testsuite />")


def test_rem0049_counts_matches_the_source_counter(builder: Any) -> None:
    outcomes = ["PASS", "FAIL", "SKIPPED", "OTHER", "PASS"]
    from collections import Counter

    counter = Counter(outcomes)
    expected = {"passed": counter["PASS"], "failed": counter["FAIL"], "skipped": counter["SKIPPED"], "not_executed": 0}
    cases = [(f"c{i}", f"n{i}", o) for i, o in enumerate(outcomes)]
    assert builder.rem0049_counts(cases) == expected
    assert builder.rem0049_counts([]) == {"passed": 0, "failed": 0, "skipped": 0, "not_executed": 0}
    for bad in ((), "PASS", [("a", "b")], [("a", "b", 1)], [None]):
        bad_any: Any = bad
        with pytest.raises(ValueError):
            builder.rem0049_counts(bad_any)


def test_rem0049_case_identity_matches_the_source(builder: Any) -> None:
    for classname in ("", "a.b", "pkg.mod.Class"):
        for name in ("", "t", "t[1]", "t[a-b]"):
            assert builder.rem0049_node_id(classname, name) == "ocor-runtime/" + classname.replace(".", "/") + ".py::" + name
    for name in ("t", "t[1]", "t[a][b]", "t[x\ny]", "[only]"):
        assert builder.rem0049_base_name(name) == __import__("re").sub(r"\[.*", "", name)
    bad_values: tuple[Any, ...] = (None, 1, True, b"x", [])
    for bad in bad_values:
        bad_any: Any = bad
        with pytest.raises(ValueError):
            builder.rem0049_node_id(bad_any, "t")
        with pytest.raises(ValueError):
            builder.rem0049_node_id("a", bad_any)
        with pytest.raises(ValueError):
            builder.rem0049_base_name(bad_any)


def test_rem0049_excerpt_matches_the_source_regex(builder: Any) -> None:
    import re as re_module

    texts = [
        "",
        "FAILED a.py::t - AssertionError\nERROR b.py::u - ValueError\n",
        "================ 3 failed, 2 passed in 1.0s ================\n",
        "===== 1 passed, 1 skipped in 0.1s =====",
        "no summary here\n",
        "FAILED without newline",
        "= 12 errors in 3s",
    ]
    for text in texts:
        expected = (
            "".join(
                line + "\n"
                for line in text.splitlines()
                if line.startswith(("FAILED ", "ERROR ")) or re_module.match(r"^=*\s*\d+ (failed|passed|error)", line)
            )
        ).encode()
        assert builder.rem0049_excerpt(text) == expected
    bad_texts: tuple[Any, ...] = (None, 1, b"text", [])
    for bad in bad_texts:
        bad_any: Any = bad
        with pytest.raises(ValueError):
            builder.rem0049_excerpt(bad_any)


def test_rem0049_manifest_prepend_prepends_a_copy(builder: Any) -> None:
    manifest = {"artifacts": [{"path": "old.json", "sha256": "0" * 64, "task_id": "OLD"}], "other": 1}
    data, raw = b"record", b"raw"
    result = builder.rem0049_manifest_prepend(manifest, "T.requalified.json", "T", data, raw)
    assert manifest == {"artifacts": [{"path": "old.json", "sha256": "0" * 64, "task_id": "OLD"}], "other": 1}
    assert result["other"] == 1
    assert result["artifacts"] == [
        {"path": "T.requalified.json", "sha256": hashlib.sha256(data).hexdigest(), "task_id": "T"},
        {"path": "T.requalified.log", "sha256": hashlib.sha256(raw).hexdigest(), "task_id": "T-RAW"},
        {"path": "old.json", "sha256": "0" * 64, "task_id": "OLD"},
    ]
    bad_manifests: tuple[Any, ...] = (
        None,
        {},
        {"artifacts": {}},
        {"artifacts": ["old.json"]},
        {"artifacts": [{"sha256": "0"}]},
        {"artifacts": [{"path": "T.requalified.json"}]},
        {"artifacts": [{"path": "T.requalified.log"}]},
    )
    for bad_manifest in bad_manifests:
        bad_any: Any = bad_manifest
        with pytest.raises(ValueError):
            builder.rem0049_manifest_prepend(bad_any, "T.requalified.json", "T", data, raw)
    for bad_name, bad_task, bad_data in (
        ("T.requalified.log", "T", data),
        ("T.requalified.json", "", data),
        ("T.requalified.json", "T", "record"),
    ):
        with pytest.raises(ValueError):
            builder.rem0049_manifest_prepend({"artifacts": []}, bad_name, bad_task, bad_data, raw)
    with pytest.raises(ValueError):
        builder.rem0049_manifest_prepend({"artifacts": []}, "T.requalified.json", "T", data, "raw")
