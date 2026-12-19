"""JUnit fingerprint of the REM-0053 RED/GREEN qualification.

Ported from row 111 of the OCOR-DEV-REM-0075 inventory,
``rem-0053/redgreen.sh``, SHA-256
``4ddb07588bed24ca297d03491fbe2e1c9bed17a241d6c96ab85986cae8c6aae8``. The
source runs pytest on the real backends and reads the DSN and the environment
from the workstation. Only the fingerprint is transferred: for every JUnit
``testcase`` a line ``classname::name outcome``, outcome in
``passed``/``failed``/``error``/``skipped``, sorted, newline-joined with the
trailing newline that ``print`` adds, and its SHA-256. The caller supplies the
XML text. This module runs no process, reads no file, takes no Git and writes
nothing.
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET

OUTCOMES = (
    ("failure", "failed"),
    ("error", "error"),
    ("skipped", "skipped"),
)


def _xml_text(value: object) -> str:
    if type(value) is not str or not value:
        raise ValueError("junit: not a non-empty string")
    return value


def _testcases(xml_text: object) -> list[ET.Element]:
    text = _xml_text(xml_text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise ValueError(f"junit: malformed XML: {error}") from None
    cases = list(root.iter("testcase"))
    for case in cases:
        for attribute in ("classname", "name"):
            value = case.get(attribute)
            if value is None or not value:
                raise ValueError(f"junit: testcase without {attribute}")
    return cases


def junit_rows(xml_text: object) -> list[str]:
    """The sorted ``classname::name outcome`` lines of the JUnit XML."""
    rows = []
    for case in _testcases(xml_text):
        outcome = "passed"
        for tag, kind in OUTCOMES:
            if case.find(tag) is not None:
                outcome = kind
        rows.append(f"{case.get('classname')}::{case.get('name')} {outcome}")
    return sorted(rows)


def junit_document(xml_text: object) -> str:
    """The text the source prints: the joined lines and a trailing newline."""
    return "\n".join(junit_rows(xml_text)) + "\n"


def fingerprint_of(document: object) -> str:
    """SHA-256 of the document, as ``sha256sum`` of the source pipeline."""
    if type(document) is not str or not document:
        raise ValueError("document: not a non-empty string")
    return hashlib.sha256(document.encode()).hexdigest()


def junit_fingerprint(xml_text: object) -> str:
    """The fingerprint of the JUnit XML, as the source writes it."""
    return fingerprint_of(junit_document(xml_text))
