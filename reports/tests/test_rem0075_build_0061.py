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
    [
        "missing",
        "duplicate",
        "other",
        "wrong_fixture",
        "pair",
        "multiple",
        "count",
        "decimal",
        "missing_count",
    ],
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
    elif fault == "decimal":
        xml[0].set("tests", "+" + xml[0].attrib["tests"])
    elif fault == "missing_count":
        del xml[0].attrib["tests"]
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


# -- REM-0051 producer profile (inventory row 190) -----------------------------


def _source_rem0051_node_id(classname: str, name: str) -> str:
    """The REM-0051 source expression, transcribed from its body."""
    parts = classname.split(".")
    if parts[0] != "ocor-runtime":
        parts = ["ocor-runtime", *parts]
    k = next(i for i, p in enumerate(parts) if p.startswith("test_"))
    return "/".join(parts[: k + 1]) + ".py::" + "::".join(parts[k + 1 :] + [name])


def _source_rem0051_report_node(classname: str, name: str) -> str:
    """The REM-0051 report-node expression, transcribed from its body."""
    parts = classname.split(".")
    k = next(i for i, p in enumerate(parts) if p.startswith("test_"))
    return "/".join(parts[: k + 1]) + ".py::" + "::".join(parts[k + 1 :] + [name])


def _source_rem0051_counts(cases: list[tuple[str, str, str]]) -> dict[str, int]:
    """The REM-0051 source Counter, transcribed from its body."""
    from collections import Counter

    c = Counter(o for *_, o in cases)
    return {"passed": c["PASS"], "failed": c["FAIL"], "skipped": c["SKIPPED"], "not_executed": 0}


def _source_rem0051_junit_cases(xml_text: str) -> list[tuple[str, str, str]]:
    """The REM-0051 JUnit loop, transcribed from its body."""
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


def test_rem0051_node_id_matches_the_source(builder: Any) -> None:
    classnames = [
        "ocor-runtime.tests.tasks.test_x",
        "tests.tasks.test_x.Cls",
        "ocor-runtime.test_x",
        "a.test_b.c",
    ]
    for classname in classnames:
        for name in ("", "t", "t[1]", "t[x-y]"):
            assert builder.rem0051_node_id(classname, name) == _source_rem0051_node_id(classname, name)
    bad_values: tuple[Any, ...] = (None, 1, True, b"x", [])
    for bad in bad_values:
        with pytest.raises(ValueError):
            builder.rem0051_node_id(bad, "t")
        with pytest.raises(ValueError):
            builder.rem0051_node_id("a.test_b", bad)
    # the source raises StopIteration when no part starts with test_
    for classname in ("a.b", "ocor-runtime"):
        with pytest.raises(ValueError):
            builder.rem0051_node_id(classname, "t")


def test_rem0051_report_node_matches_the_source(builder: Any) -> None:
    classnames = ["test_x", "tests.tasks.test_x.Cls", "a.test_b.c", "test_a.test_b"]
    for classname in classnames:
        for name in ("", "t", "t[1]", "t[x-y]"):
            assert builder.rem0051_report_node(classname, name) == _source_rem0051_report_node(classname, name)
    bad_values: tuple[Any, ...] = (None, 1, True, b"x", [])
    for bad in bad_values:
        with pytest.raises(ValueError):
            builder.rem0051_report_node(bad, "t")
        with pytest.raises(ValueError):
            builder.rem0051_report_node("test_a", bad)
    with pytest.raises(ValueError):
        builder.rem0051_report_node("a.b", "t")


def test_rem0051_module_cases_matches_the_source(builder: Any) -> None:
    def source(cases: list[tuple[str, str, str]], module: str) -> list[tuple[str, str, str]]:
        return [
            (_source_rem0051_node_id(cls, name), name, outcome)
            for cls, name, outcome in cases
            if cls.endswith(module)
        ]

    cases = [
        ("tests.tasks.test_a.T", "t1", "PASS"),
        ("tests.tasks.test_b.T", "t2", "FAIL"),
        ("test_a", "t3", "SKIPPED"),
        ("x.test_ab.C", "t4", "PASS"),
        ("x.mytest_a.C", "t5", "PASS"),
        ("x.test_a.mytest_b", "t6", "PASS"),
    ]
    for module in ("test_a", "test_b", "test_ab", "test_a.T", "missing"):
        assert builder.rem0051_module_cases(cases, module) == source(cases, module)
    assert builder.rem0051_module_cases([], "test_a") == []
    for bad_cases in (None, "x", [("a",)]):
        with pytest.raises(ValueError):
            builder.rem0051_module_cases(bad_cases, "test_a")
    with pytest.raises(ValueError):
        builder.rem0051_module_cases(cases, None)


def _source_rem0051r1_module_cases(
    cases: list[tuple[str, str, str]], module: str
) -> list[tuple[str, str, str]]:
    """The REM-0051 repair-1 per-module selection, transcribed from its body."""
    return [
        (_source_rem0051_node_id(cls, name), name, outcome)
        for cls, name, outcome in cases
        if module in cls.split(".")
    ]


def test_rem0051r1_module_cases_matches_the_source(builder: Any) -> None:
    cases = [
        ("tests.tasks.test_a.T", "t1", "PASS"),
        ("tests.tasks.test_b.T", "t2", "FAIL"),
        ("test_a", "t3", "SKIPPED"),
        ("x.test_ab.C", "t4", "PASS"),
        ("x.mytest_a.C", "t5", "PASS"),
        ("x.test_a.mytest_b", "t6", "PASS"),
    ]
    for module in ("test_a", "test_b", "test_ab", "test_a.T", "missing"):
        assert builder.rem0051r1_module_cases(cases, module) == _source_rem0051r1_module_cases(
            cases, module
        )
    assert builder.rem0051r1_module_cases([], "test_a") == []
    for bad_cases in (None, "x", [("a",)]):
        with pytest.raises(ValueError):
            builder.rem0051r1_module_cases(bad_cases, "test_a")
    with pytest.raises(ValueError):
        builder.rem0051r1_module_cases(cases, None)


def test_rem0051_result_for_matches_the_source(builder: Any) -> None:
    for outcomes in ([], ["PASS"], ["PASS", "PASS"], ["FAIL"], ["SKIPPED"], ["OTHER"], ["PASS", "SKIPPED"]):
        cases = [(f"c{i}", f"n{i}", o) for i, o in enumerate(outcomes)]
        expected_counts = _source_rem0051_counts(cases)
        expected = (
            expected_counts,
            "PASS"
            if expected_counts["failed"] == expected_counts["skipped"] == 0 and expected_counts["passed"]
            else "FAIL",
        )
        assert builder.rem0051_result_for(cases) == expected
    for bad in (None, "PASS", [("a", "b")], [("a", "b", 1)]):
        with pytest.raises(ValueError):
            builder.rem0051_result_for(bad)


def _source_rem0051_redact(data: bytes, secrets: dict[str, str]) -> tuple[bytes, dict[str, int]]:
    """The REM-0051 redaction, transcribed from its body with a local state."""
    import re as re_module

    redactions: dict[str, int] = {}
    text = data.decode("utf-8")
    for key, value in secrets.items():
        name = key.split("@", 1)[0]
        n = text.count(value)
        if n:
            redactions[name] = redactions.get(name, 0) + n
            text = text.replace(value, f"<redacted:{name}>")
    text, n = re_module.subn(r"\b((?:OCOR_LOCAL|OCOR_SPIRE_JOIN)[A-Z0-9_]*)=([^\s\"',<]{8,})", r"\1=<redacted:\1>", text)
    if n:
        redactions["lane-env-assignment"] = redactions.get("lane-env-assignment", 0) + n
    text = re_module.sub(r"postgresql://(ocor|temporal):[^@\s]+@", r"postgresql://\1:<redacted:dsn-password>@", text)
    return text.encode("utf-8"), redactions


def test_rem0051_redact_matches_the_source(builder: Any) -> None:
    secrets = {
        "OCOR_LOCAL_PASSWORD@bootstrap": "s3cret-value",
        "OCOR_SPIRE_JOIN_TOKEN@dev": "join-token-123",
        "OCOR_LOCAL_PASSWORD@other": "s3cret-value",
    }
    texts = [
        b"",
        b"plain text",
        b"line OCOR_LOCAL_PASSWORD=s3cret-value end",
        b"postgresql://ocor:pw@host/db postgresql://temporal:tp@h/x",
        b"OCOR_LOCAL_X=abcdefgh OCOR_SPIRE_JOIN_Y=short OCOR_OTHER=abcdefgh",
        b"s3cret-value s3cret-value join-token-123",
        "riga con àccenti e s3cret-value".encode(),
    ]
    for data in texts:
        original = dict(secrets)
        assert builder.rem0051_redact(data, secrets) == _source_rem0051_redact(data, secrets)
        assert secrets == original
    out, counts = builder.rem0051_redact(b"a s3cret-value b OCOR_LOCAL_Z=12345678", secrets)
    assert out == b"a <redacted:OCOR_LOCAL_PASSWORD> b OCOR_LOCAL_Z=<redacted:OCOR_LOCAL_Z>"
    assert counts == {"OCOR_LOCAL_PASSWORD": 1, "lane-env-assignment": 1}
    bad_data_values: tuple[Any, ...] = (None, "text", 1, [])
    for bad_data in bad_data_values:
        with pytest.raises(ValueError):
            builder.rem0051_redact(bad_data, secrets)
    bad_secrets_values: tuple[Any, ...] = (None, [], {1: "x"}, {"k": 1}, {"k": None}, {"k": ""})
    for bad_secrets in bad_secrets_values:
        with pytest.raises(ValueError):
            builder.rem0051_redact(b"data", bad_secrets)
    with pytest.raises(ValueError):
        builder.rem0051_redact(b"\xff\xfe", {})


def _source_rem0051_manifest_prepend(original: str, new_name: str, task_id: str, data: bytes, raw: bytes) -> str:
    """The REM-0051 manifest block, transcribed without the filesystem."""
    manifest = json.loads(original)
    stem = new_name.removesuffix(".json")
    assert not any(a["path"] in (new_name, f"{stem}.log") for a in manifest["artifacts"])
    manifest["artifacts"] = [
        {"path": new_name, "sha256": hashlib.sha256(data).hexdigest(), "task_id": task_id},
        {"path": f"{stem}.log", "sha256": hashlib.sha256(raw).hexdigest(), "task_id": f"{task_id}-RAW"},
    ] + manifest["artifacts"]
    sort = original == json.dumps(json.loads(original), indent=2, sort_keys=True) + "\n"
    return json.dumps(manifest, indent=2, sort_keys=sort) + "\n"


def test_rem0051_manifest_prepend_preserves_the_key_order(builder: Any) -> None:
    unsorted = '{\n  "artifacts": [\n    {\n      "path": "old.json",\n      "sha256": "0",\n      "task_id": "OLD"\n    }\n  ],\n  "zeta": 1,\n  "alpha": 2\n}\n'
    sorted_text = '{\n  "alpha": 2,\n  "artifacts": []\n}\n'
    for original in (unsorted, sorted_text):
        result = builder.rem0051_manifest_prepend(original, "T.requalified.json", "T", b"record", b"raw")
        assert result == _source_rem0051_manifest_prepend(original, "T.requalified.json", "T", b"record", b"raw")
    parsed = json.loads(builder.rem0051_manifest_prepend(unsorted, "T.requalified.json", "T", b"record", b"raw"))
    assert list(parsed) == ["artifacts", "zeta", "alpha"]
    assert parsed["artifacts"][0] == {
        "path": "T.requalified.json",
        "sha256": hashlib.sha256(b"record").hexdigest(),
        "task_id": "T",
    }
    assert parsed["artifacts"][1]["task_id"] == "T-RAW"
    for bad_original in (None, 1, "[]", '{"no_artifacts": []}', '{"artifacts": [{"sha256": "0"}]}'):
        with pytest.raises(ValueError):
            builder.rem0051_manifest_prepend(bad_original, "T.requalified.json", "T", b"record", b"raw")
    already = '{"artifacts": [{"path": "T.requalified.log"}]}'
    with pytest.raises(ValueError):
        builder.rem0051_manifest_prepend(already, "T.requalified.json", "T", b"record", b"raw")
    with pytest.raises(ValueError):
        builder.rem0051_manifest_prepend(sorted_text, "T.requalified.log", "T", b"record", b"raw")
    with pytest.raises(ValueError):
        builder.rem0051_manifest_prepend(sorted_text, "T.requalified.json", "", b"record", b"raw")
    with pytest.raises(ValueError):
        builder.rem0051_manifest_prepend(sorted_text, "T.requalified.json", "T", "record", b"raw")


def test_rem0051_shared_variants_match_the_row_189_profiles(builder: Any) -> None:
    """The 0051 source repeats three transformations of row 189: same expressions."""
    documents = [
        _junit_document([(c, n, ch)])
        for c in ("", "a.b", "ocor.dev.foo")
        for n in ("", "t[1]", "case[x-y]")
        for ch in ([], ["failure"], ["skipped"], ["error"], ["failure", "skipped"], ["skipped", "failure"])
    ]
    for document in documents:
        assert builder.rem0049_junit_cases(document) == _source_rem0051_junit_cases(document)
    cases = [("a", "b", o) for o in ("PASS", "FAIL", "SKIPPED", "OTHER", "PASS")]
    assert builder.rem0049_counts(cases) == _source_rem0051_counts(cases)
    for name in ("t", "t[1]", "t[a][b]", "t[x\ny]", "[only]"):
        import re as re_module

        assert builder.rem0049_base_name(name) == re_module.sub(r"\[.*", "", name)


def _source_rem0051r2_power_summary(lines: list[str]) -> tuple[bool, dict[str, Any]]:
    """The REM-0051 repair-2 power summary, transcribed from its body."""
    MAINS = all(" ac=1 " in line for line in lines if line.strip())
    POWER_READINGS = [line.split() for line in lines if line.strip()]
    BATTERY_INTERVALS, _cur = [], None
    for ts, ac, bat in POWER_READINGS:
        if ac == "ac=0":
            _cur = _cur or {"first_battery_reading": ts, "battery_capacity_start": bat.removeprefix("bat=")}
            _cur.update({"last_battery_reading": ts, "battery_capacity_end": bat.removeprefix("bat=")})
        elif _cur:
            BATTERY_INTERVALS.append(_cur)
            _cur = None
    if _cur:
        BATTERY_INTERVALS.append(_cur)
    POWER_SUMMARY = {
        "readings": len(POWER_READINGS),
        "mains_readings": sum(1 for r in POWER_READINGS if r[1] == "ac=1"),
        "battery_readings": sum(1 for r in POWER_READINGS if r[1] == "ac=0"),
        "battery_intervals": BATTERY_INTERVALS,
        "battery_capacity_first": POWER_READINGS[0][2].removeprefix("bat="),
        "battery_capacity_last": POWER_READINGS[-1][2].removeprefix("bat="),
    }
    return MAINS, POWER_SUMMARY


def test_rem0051r2_power_summary_matches_the_source(builder: Any) -> None:
    documents = [
        ["2026-12-17T10:00:00Z ac=1 bat=87"],
        ["t1 ac=1 bat=87", "t2 ac=1 bat=86", "t3 ac=1 bat=86"],
        ["t1 ac=1 bat=87", "t2 ac=0 bat=86", "t3 ac=0 bat=85", "t4 ac=1 bat=85"],
        ["t1 ac=0 bat=80", "t2 ac=0 bat=79", "t3 ac=1 bat=79", "t4 ac=0 bat=78"],
        ["", "t1 ac=0 bat=80", "   ", "t2 ac=0 bat=70"],
        ["t1 ac=0 bat=80", "t2 ac=1 bat=80", "t3 ac=0 bat=75", "t4 ac=0 bat=70", "t5 ac=1 bat=70"],
    ]
    for lines in documents:
        assert builder.rem0051r2_power_summary(lines) == _source_rem0051r2_power_summary(lines)
    mains, summary = builder.rem0051r2_power_summary(documents[2])
    assert mains is False and summary["battery_intervals"] == [
        {"first_battery_reading": "t2", "battery_capacity_start": "86", "last_battery_reading": "t3", "battery_capacity_end": "85"}
    ]
    for bad_lines in (None, "t1 ac=1 bat=87", [1], ["t1 ac=1"], ["t1 ac=2 bat=1"], ["t1 ac=1"]):
        with pytest.raises(ValueError):
            builder.rem0051r2_power_summary(bad_lines)


def _source_rem0051r2_mem_observation(raw_lines: list[str], log_sha256: str) -> dict[str, Any]:
    """The REM-0051 repair-2 memory observation, transcribed from its body."""
    mem_lines = [line.split() for line in raw_lines if line.strip()]
    mem_avail = [int(x[2]) for x in mem_lines]
    return {
        "interval_seconds": 5,
        "samples": len(mem_lines),
        "mem_total_kib": int(mem_lines[0][1]),
        "mem_available_start_mib": round(mem_avail[0] / 1024, 1),
        "mem_available_min_mib": round(min(mem_avail) / 1024, 1),
        "peak_two_lane_occupancy_mib": round((mem_avail[0] - min(mem_avail)) / 1024, 1),
        "guard_mib": 3000,
        "guard_respected": min(mem_avail) / 1024 > 3000,
        "log_sha256": log_sha256,
    }


def test_rem0051r2_mem_observation_matches_the_source(builder: Any) -> None:
    digest = "0" * 64
    documents = [
        ["t1 67108864 40000000"],
        ["t1 67108864 40000000", "t2 67108864 30000000", "t3 67108864 35000000"],
        ["t1 67108864 2000000", "t2 67108864 3072000"],
        ["t1 67108864 3072001", "t2 67108864 3072000"],
        ["t1 67108864 40000000 cpu 1 2", "t2 67108864 39999999 cpu 2 2"],
    ]
    for mem_lines in documents:
        assert builder.rem0051r2_mem_observation(mem_lines, digest) == _source_rem0051r2_mem_observation(mem_lines, digest)
    observed = builder.rem0051r2_mem_observation(documents[1], digest)
    assert observed["mem_total_kib"] == 67108864
    assert observed["mem_available_start_mib"] == 39062.5
    assert observed["mem_available_min_mib"] == 29296.9
    assert observed["peak_two_lane_occupancy_mib"] == 9765.6
    assert observed["guard_respected"] is True
    for bad_lines in (
        None,
        "t1 1 2",
        ["t1 67108864"],
        ["t1 67108864 x"],
        [],
        ["t1 67108864 1_0"],
        ["t1 67108864 +10"],
        ["t1 6_7 1"],
    ):
        with pytest.raises(ValueError):
            builder.rem0051r2_mem_observation(bad_lines, digest)
    for bad_digest in (None, "", "sha256:" + digest, ("ab" * 32).upper(), digest[:-1] + "g", 1):
        with pytest.raises(ValueError):
            builder.rem0051r2_mem_observation(documents[0], bad_digest)


def _source_rem0051r2_typed_status(log_text: str) -> dict[str, str]:
    """The REM-0051 repair-2 typed service status, transcribed from its body."""
    payload = json.loads(log_text)
    assert payload["status"] == "PASS"
    return {item["service"]: item["status"] for item in payload["services"]}


def test_rem0051r2_typed_status_matches_the_source(builder: Any) -> None:
    documents = [
        json.dumps({"status": "PASS", "services": []}),
        json.dumps({"status": "PASS", "services": [{"service": "a", "status": "READY"}]}),
        json.dumps({"status": "PASS", "services": [{"service": "a", "status": "READY"}, {"service": "b", "status": "READY"}, {"service": "a", "status": "DOWN"}]}),
    ]
    for text in documents:
        assert builder.rem0051r2_typed_status(text) == _source_rem0051r2_typed_status(text)
    assert builder.rem0051r2_typed_status(documents[2]) == {"a": "DOWN", "b": "READY"}
    for bad_text in (
        None,
        1,
        b"{}",
        "not json",
        "[]",
        json.dumps({"status": "FAIL", "services": []}),
        json.dumps({"status": "PASS"}),
        json.dumps({"status": "PASS", "services": [{"service": 1, "status": "READY"}]}),
        json.dumps({"status": "PASS", "services": [{"service": "a"}]}),
        json.dumps({"status": "PASS", "services": ["a"]}),
    ):
        with pytest.raises(ValueError):
            builder.rem0051r2_typed_status(bad_text)


# -- REM-0052 producer profile (inventory row 193) -----------------------------


def _source_rem0052_listed_for(
    path: str, listed: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The REM-0052 realigned-test selector, transcribed from its body."""
    return [x for x in listed if path in [p.strip() for p in x["path"].split(",")]]


def test_rem0052_listed_for_matches_the_source(builder: Any) -> None:
    listed = [
        {"path": "a.py", "kind": "REALIGN"},
        {"path": "b.py, c.py", "kind": "ADAPT_CONSTRUCTION"},
        {"path": " a.py ", "kind": "OTHER"},
        {"path": "d.py,,e.py", "kind": "EMPTY_PART"},
    ]
    for path in ("a.py", "b.py", "c.py", "d.py", "e.py", "missing"):
        assert builder.rem0052_listed_for(path, listed) == _source_rem0052_listed_for(
            path, listed
        )
    assert builder.rem0052_listed_for("a.py", listed) == [listed[0], listed[2]]
    assert builder.rem0052_listed_for("missing", listed) == []
    assert listed == [
        {"path": "a.py", "kind": "REALIGN"},
        {"path": "b.py, c.py", "kind": "ADAPT_CONSTRUCTION"},
        {"path": " a.py ", "kind": "OTHER"},
        {"path": "d.py,,e.py", "kind": "EMPTY_PART"},
    ]
    bad_paths: tuple[Any, ...] = (None, 1, True, b"a.py", [])
    for bad_path in bad_paths:
        with pytest.raises(ValueError):
            builder.rem0052_listed_for(bad_path, listed)
    bad_listed_values: tuple[Any, ...] = (
        None,
        "a.py",
        [None],
        [{}],
        [{"path": 1}],
        [{"path": ""}],
    )
    for bad_listed in bad_listed_values:
        with pytest.raises(ValueError):
            builder.rem0052_listed_for("a.py", bad_listed)


# -- REM-0054 producer profile (inventory row 195) -----------------------------


def _source_rem0054_listed_for(
    path: str, listed: dict[str, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    """The REM-0054 three-category listed-test selector, transcribed from its body."""
    return [
        x
        for x in [
            *listed["adapted"],
            *listed["adapted_by_decision"],
            *listed["realigned"],
        ]
        if path in [p.strip() for p in x["path"].split(",")]
    ]


def test_rem0054_listed_for_keeps_the_three_categories_in_source_order(
    builder: Any,
) -> None:
    listed: dict[str, list[dict[str, Any]]] = {
        "adapted": [{"path": "b.py, c.py", "kind": "ADAPT_CONSTRUCTION"}],
        "adapted_by_decision": [
            {"path": "a.py", "kind": "ADAPTED_BY_DECISION"},
            {"path": " a.py ", "kind": "ADAPTED_BY_DECISION"},
        ],
        "realigned": [{"path": "a.py", "kind": "REALIGN"}],
    }
    for path in ("a.py", "b.py", "c.py", "missing"):
        assert builder.rem0054_listed_for(
            path, listed
        ) == _source_rem0054_listed_for(path, listed)
    assert builder.rem0054_listed_for("a.py", listed) == [
        listed["adapted_by_decision"][0],
        listed["adapted_by_decision"][1],
        listed["realigned"][0],
    ]
    assert builder.rem0054_listed_for("missing", listed) == []
    assert list(listed) == ["adapted", "adapted_by_decision", "realigned"]
    assert listed["adapted_by_decision"] == [
        {"path": "a.py", "kind": "ADAPTED_BY_DECISION"},
        {"path": " a.py ", "kind": "ADAPTED_BY_DECISION"},
    ]
    bad_paths: tuple[Any, ...] = (None, 1, True, b"a.py", [])
    for bad_path in bad_paths:
        with pytest.raises(ValueError):
            builder.rem0054_listed_for(bad_path, listed)
    bad_mappings: tuple[Any, ...] = (
        None,
        [{"path": "a.py"}],
        "a.py",
        {"adapted": [], "adapted_by_decision": []},
        {"adapted": [], "adapted_by_decision": [], "realigned": None},
        {"adapted": None, "adapted_by_decision": [], "realigned": []},
        {"adapted": [], "adapted_by_decision": "x", "realigned": []},
        {"adapted": [None], "adapted_by_decision": [], "realigned": []},
        {"adapted": [{}], "adapted_by_decision": [], "realigned": []},
        {"adapted": [], "adapted_by_decision": [], "realigned": [{"path": 1}]},
    )
    for bad_mapping in bad_mappings:
        with pytest.raises(ValueError):
            builder.rem0054_listed_for("a.py", bad_mapping)


def test_rem0052_shared_variants_match_the_earlier_profiles(builder: Any) -> None:
    """The 0052 source repeats transformations already ported from rows 189-191."""
    documents = [
        _junit_document([(c, n, ch)])
        for c in ("", "a.b", "ocor.dev.foo")
        for n in ("", "t[1]", "case[x-y]")
        for ch in ([], ["failure"], ["skipped"], ["error"], ["failure", "skipped"])
    ]
    for document in documents:
        assert builder.rem0049_junit_cases(document) == _source_rem0051_junit_cases(
            document
        )
    case_rows = [("a", "b", o) for o in ("PASS", "FAIL", "SKIPPED", "OTHER", "PASS")]
    assert builder.rem0049_counts(case_rows) == _source_rem0051_counts(case_rows)
    for name in ("t", "t[1]", "t[a][b]", "t[x\ny]", "[only]"):
        assert builder.rem0049_base_name(name) == __import__("re").sub(
            r"\[.*", "", name
        )
    for classname in (
        "test_x",
        "ocor-runtime.tests.tasks.test_x",
        "tests.tasks.test_x.Cls",
        "a.test_b.c",
    ):
        for name in ("", "t", "t[1]", "t[x-y]"):
            assert builder.rem0051_node_id(
                classname, name
            ) == _source_rem0051_node_id(classname, name)
            assert builder.rem0051_report_node(
                classname, name
            ) == _source_rem0051_report_node(classname, name)
    module_rows = [
        ("tests.tasks.test_a.T", "t1", "PASS"),
        ("tests.tasks.test_b.T", "t2", "FAIL"),
        ("test_a", "t3", "SKIPPED"),
    ]
    for module in ("test_a", "test_b", "test_ab", "test_a.T", "missing"):
        assert builder.rem0051r1_module_cases(
            module_rows, module
        ) == _source_rem0051r1_module_cases(module_rows, module)
    expected_counts = _source_rem0051_counts(case_rows)
    assert builder.rem0051_result_for(case_rows) == (
        expected_counts,
        "PASS"
        if expected_counts["failed"] == expected_counts["skipped"] == 0
        and expected_counts["passed"]
        else "FAIL",
    )
    secrets = {"OCOR_LOCAL_PASSWORD@bootstrap": "s3cret-value"}
    for data in (
        b"",
        b"plain",
        b"OCOR_LOCAL_PASSWORD=s3cret-value",
        b"postgresql://ocor:pw@host/db",
    ):
        assert builder.rem0051_redact(data, secrets) == _source_rem0051_redact(
            data, secrets
        )
    original = '{\n  "artifacts": [],\n  "zeta": 1\n}\n'
    assert builder.rem0051_manifest_prepend(
        original, "T.requalified.json", "T", b"record", b"raw"
    ) == _source_rem0051_manifest_prepend(
        original, "T.requalified.json", "T", b"record", b"raw"
    )
    typed = json.dumps(
        {"status": "PASS", "services": [{"service": "a", "status": "READY"}]}
    )
    assert builder.rem0051r2_typed_status(typed) == _source_rem0051r2_typed_status(
        typed
    )


# -- REM-0053 producer profile (inventory row 194) -----------------------------


def test_rem0053_shared_variants_match_the_earlier_profiles(builder: Any) -> None:
    """The 0053 source repeats transformations already ported from rows 189-193."""
    documents = [
        _junit_document([(c, n, ch)])
        for c in ("", "a.b", "ocor.dev.foo")
        for n in ("", "t[1]", "case[x-y]")
        for ch in ([], ["failure"], ["skipped"], ["error"], ["failure", "skipped"])
    ]
    for document in documents:
        assert builder.rem0049_junit_cases(document) == _source_rem0051_junit_cases(
            document
        )
    case_rows = [("a", "b", o) for o in ("PASS", "FAIL", "SKIPPED", "OTHER", "PASS")]
    assert builder.rem0049_counts(case_rows) == _source_rem0051_counts(case_rows)
    for name in ("t", "t[1]", "t[a][b]", "t[x\ny]", "[only]"):
        assert builder.rem0049_base_name(name) == __import__("re").sub(
            r"\[.*", "", name
        )
    for classname in (
        "test_x",
        "ocor-runtime.tests.tasks.test_x",
        "tests.tasks.test_x.Cls",
        "a.test_b.c",
    ):
        for name in ("", "t", "t[1]", "t[x-y]"):
            assert builder.rem0051_node_id(
                classname, name
            ) == _source_rem0051_node_id(classname, name)
            assert builder.rem0051_report_node(
                classname, name
            ) == _source_rem0051_report_node(classname, name)
    module_rows = [
        ("tests.tasks.test_a.T", "t1", "PASS"),
        ("tests.tasks.test_b.T", "t2", "FAIL"),
        ("test_a", "t3", "SKIPPED"),
    ]
    for module in ("test_a", "test_b", "test_ab", "test_a.T", "missing"):
        assert builder.rem0051r1_module_cases(
            module_rows, module
        ) == _source_rem0051r1_module_cases(module_rows, module)
    expected_counts = _source_rem0051_counts(case_rows)
    assert builder.rem0051_result_for(case_rows) == (
        expected_counts,
        "PASS"
        if expected_counts["failed"] == expected_counts["skipped"] == 0
        and expected_counts["passed"]
        else "FAIL",
    )
    secrets = {"OCOR_LOCAL_PASSWORD@bootstrap": "s3cret-value"}
    for data in (
        b"",
        b"plain",
        b"OCOR_LOCAL_PASSWORD=s3cret-value",
        b"postgresql://ocor:pw@host/db",
    ):
        assert builder.rem0051_redact(data, secrets) == _source_rem0051_redact(
            data, secrets
        )
    original = '{\n  "artifacts": [],\n  "zeta": 1\n}\n'
    assert builder.rem0051_manifest_prepend(
        original, "T.requalified.json", "T", b"record", b"raw"
    ) == _source_rem0051_manifest_prepend(
        original, "T.requalified.json", "T", b"record", b"raw"
    )
    typed = json.dumps(
        {"status": "PASS", "services": [{"service": "a", "status": "READY"}]}
    )
    assert builder.rem0051r2_typed_status(typed) == _source_rem0051r2_typed_status(
        typed
    )
    power_documents = [
        ["t1 ac=1 bat=87", "t2 ac=0 bat=86", "t3 ac=0 bat=85", "t4 ac=1 bat=85"],
        ["t1 ac=0 bat=80", "t2 ac=0 bat=79", "t3 ac=1 bat=79"],
        ["", "t1 ac=0 bat=80", "   ", "t2 ac=0 bat=70"],
    ]
    for lines in power_documents:
        assert builder.rem0051r2_power_summary(
            lines
        ) == _source_rem0051r2_power_summary(lines)
    digest = "0" * 64
    mem_documents = [
        ["t1 67108864 40000000"],
        ["t1 67108864 40000000", "t2 67108864 30000000"],
        ["t1 67108864 2000000", "t2 67108864 3072001"],
    ]
    for mem_lines in mem_documents:
        assert builder.rem0051r2_mem_observation(
            mem_lines, digest
        ) == _source_rem0051r2_mem_observation(mem_lines, digest)
    listed = [
        {"path": "a.py", "kind": "REALIGN"},
        {"path": "b.py, c.py", "kind": "ADAPT_CONSTRUCTION"},
        {"path": " a.py ", "kind": "OTHER"},
    ]
    for path in ("a.py", "b.py", "c.py", "missing"):
        assert builder.rem0052_listed_for(
            path, listed
        ) == _source_rem0052_listed_for(path, listed)


# -- REM-0054 repair cycle 1 producer profile (inventory row 196) -------------


def _source_rem0054_cycle1_requalification_gates(
    classification: list[dict[str, Any]],
) -> dict[str, str]:
    """The REM-0054 cycle-1 gate map, transcribed from its module-level body."""
    return {
        c["task_id"]: (
            c.get("requalification_record") or c["latest_record"]
        ).split("/")[2]
        for c in classification
    }


def _source_rem0054_cycle1_expected_drift(
    gates: dict[str, str], not_selected: str
) -> list[str]:
    """The REM-0054 cycle-1 expected drift set, transcribed from its body."""
    assert not_selected in gates
    return sorted(t for t in gates if t != not_selected)


def test_rem0054_cycle1_requalification_gates_prefer_the_new_record(
    builder: Any,
) -> None:
    classification: list[dict[str, Any]] = [
        {
            "task_id": "OCOR-DEV-REM-0053",
            "latest_record": "reports/evidence/G4/OCOR-DEV-REM-0053.json",
            "requalification_record": "reports/evidence/G4/OCOR-DEV-REM-0053.requalified.json",
        },
        {
            "task_id": "OCOR-DEV-0005",
            "latest_record": "reports/evidence/G0/OCOR-DEV-0005.json",
        },
        {
            "task_id": "OCOR-DEV-0050",
            "latest_record": "reports/evidence/G5/OCOR-DEV-0050.json",
            "requalification_record": None,
        },
    ]
    gates = builder.rem0054_requalification_gates(classification)
    assert gates == _source_rem0054_cycle1_requalification_gates(classification)
    assert list(gates) == ["OCOR-DEV-REM-0053", "OCOR-DEV-0005", "OCOR-DEV-0050"]
    assert builder.rem0054_expected_drift(
        gates, "OCOR-DEV-REM-0053"
    ) == _source_rem0054_cycle1_expected_drift(gates, "OCOR-DEV-REM-0053")
    assert builder.rem0054_expected_drift(gates, "OCOR-DEV-REM-0053") == [
        "OCOR-DEV-0005",
        "OCOR-DEV-0050",
    ]
    assert classification[0]["requalification_record"].endswith("requalified.json")

    bad_classifications: tuple[Any, ...] = (
        None,
        "x",
        {},
        [None],
        [{}],
        [{"task_id": 1, "latest_record": "reports/evidence/G0/a.json"}],
        [{"task_id": "", "latest_record": "reports/evidence/G0/a.json"}],
        [{"task_id": "T", "latest_record": None}],
        [{"task_id": "T", "latest_record": 1}],
        [{"task_id": "T", "latest_record": ""}],
        [{"task_id": "T", "latest_record": "reports/evidence/G0/a.json", "requalification_record": 1}],
        [{"task_id": "T", "latest_record": "reports/evidence/G0/a.json", "requalification_record": ""}],
        [{"task_id": "T", "latest_record": "G0/a.json"}],
        [{"task_id": "T", "latest_record": "reports/evidence/0/a.json"}],
        [{"task_id": "T", "latest_record": "reports/evidence/G/a.json"}],
        [
            {"task_id": "T", "latest_record": "reports/evidence/G0/a.json"},
            {"task_id": "T", "latest_record": "reports/evidence/G1/b.json"},
        ],
    )
    for bad in bad_classifications:
        with pytest.raises(ValueError):
            builder.rem0054_requalification_gates(bad)

    bad_gates: tuple[Any, ...] = (
        None,
        [],
        {"T": 1},
        {1: "G0"},
        {"": "G0"},
    )
    for bad in bad_gates:
        with pytest.raises(ValueError):
            builder.rem0054_expected_drift(bad, "T")
    for bad_not_selected in (None, 1, "", "absent"):
        with pytest.raises(ValueError):
            builder.rem0054_expected_drift({"T": "G0"}, bad_not_selected)
