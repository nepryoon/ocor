"""Oracles for the JUnit fingerprint of the REM-0053 RED/GREEN script.

Row 111 of the OCOR-DEV-REM-0075 inventory, ``rem-0053/redgreen.sh``. The
source runs pytest on the real backends and reads the DSN and the environment
from the workstation; the port receives the JUnit XML text and keeps only the
fingerprint. The iteration of the source is transcribed in the oracles;
nothing outside the standard library is imported.
"""

from __future__ import annotations

import hashlib
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0053.py"

JUNIT = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="pytest" tests="4">
  <testcase classname="reports.tests.test_a" name="test_one" />
  <testcase classname="reports.tests.test_a" name="test_two">
    <failure message="boom">trace</failure>
  </testcase>
  <testcase classname="reports.tests.test_b" name="test_three">
    <error message="kaboom">trace</error>
  </testcase>
  <testcase classname="reports.tests.test_b" name="test_four">
    <skipped message="no stack" />
  </testcase>
</testsuite>
"""


def _source_rows(xml_text: str) -> list[str]:
    """The loop of the source, transcribed."""
    rows = []
    for testcase in ET.fromstring(xml_text).iter("testcase"):
        kind = "passed"
        for key in ("failure", "error", "skipped"):
            if testcase.find(key) is not None:
                kind = {"failure": "failed"}.get(key, key)
        rows.append(f"{testcase.get('classname')}::{testcase.get('name')} {kind}")
    return sorted(rows)


def _source_fingerprint(xml_text: str) -> str:
    """``sha256sum`` of the printed lines: join and trailing newline."""
    lines = "\n".join(_source_rows(xml_text))
    return hashlib.sha256((lines + "\n").encode()).hexdigest()


@pytest.fixture(scope="module")
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0053", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rows_match_the_source_loop(tools: Any) -> None:
    assert tools.junit_rows(JUNIT) == _source_rows(JUNIT)
    assert tools.junit_rows(JUNIT) == [
        "reports.tests.test_a::test_one passed",
        "reports.tests.test_a::test_two failed",
        "reports.tests.test_b::test_four skipped",
        "reports.tests.test_b::test_three error",
    ]


def test_fingerprint_matches_the_source_pipeline(tools: Any) -> None:
    assert tools.junit_fingerprint(JUNIT) == _source_fingerprint(JUNIT)


def test_the_document_is_the_printed_lines(tools: Any) -> None:
    document = tools.junit_document(JUNIT)
    assert document == "\n".join(_source_rows(JUNIT)) + "\n"
    assert tools.fingerprint_of(document) == _source_fingerprint(JUNIT)


def test_the_order_of_the_testcases_does_not_matter(tools: Any) -> None:
    first = '  <testcase classname="reports.tests.test_a" name="test_one" />\n'
    reordered = JUNIT.replace(first, "").replace("</testsuite>", first + "</testsuite>")
    assert reordered != JUNIT
    assert tools.junit_fingerprint(reordered) == tools.junit_fingerprint(JUNIT)


def test_the_empty_suite_gives_the_hash_of_one_newline(tools: Any) -> None:
    empty = '<testsuite name="pytest" />'
    assert tools.junit_rows(empty) == []
    assert tools.junit_fingerprint(empty) == hashlib.sha256(b"\n").hexdigest()


def test_malformed_input_is_refused(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.junit_rows("<testsuite>")
    with pytest.raises(ValueError):
        tools.junit_rows(b"<testsuite />")
    with pytest.raises(ValueError):
        tools.junit_rows('<testsuite><testcase classname="a" /></testsuite>')
    with pytest.raises(ValueError):
        tools.junit_rows('<testsuite><testcase name="a" /></testsuite>')
    with pytest.raises(ValueError):
        tools.junit_rows('<testsuite><testcase classname="" name="a" /></testsuite>')
    with pytest.raises(ValueError):
        tools.fingerprint_of(None)
    with pytest.raises(ValueError):
        tools.fingerprint_of("")
