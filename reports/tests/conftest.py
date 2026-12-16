"""Mechanical marker for reports tests that need the real disposable stack.

A test is marked ``requires_live_stack`` when its own source contains a call
to ``_require_docker(`` or the sentence ``the real stack is mandatory``.
The state-only CI path selects ``reports/tests`` and excludes that marker.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
from pathlib import Path
import tempfile

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "requires_live_stack: test needs the real disposable stack",
    )

    output = config.getoption("xmlpath", default=None)
    root = Path(__file__).resolve().parents[2]
    xml = root / "reports/tests/guards_junit.xml"
    if output and Path(output).absolute() == xml:
        config.pluginmanager.register(_GuardObserver(xml, root / ".ocor/guards_junit.proof.json"))


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    del config
    for item in items:
        function = getattr(item, "obj", None)
        if function is None:
            continue
        try:
            source = inspect.getsource(function)
        except (OSError, TypeError):
            continue
        if "_require_docker(" in source or "the real stack is mandatory" in source:
            item.add_marker(pytest.mark.requires_live_stack)


class _GuardObserver:
    """Observe the guard invocation only. Never change selection or reports."""

    def __init__(self, xml: Path, proof: Path) -> None:
        self.xml = xml
        self.proof = proof
        if proof.parent.is_symlink():
            raise pytest.UsageError("linked guard proof directory")
        proof.unlink(missing_ok=True)
        self.phases: dict[str, list[str]] = {}
        self.subtests: dict[str, int] = {}
        self.valid = True

    def pytest_deselected(self) -> None:
        self.valid = False

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        from _pytest.subtests import SubtestReport

        phases = self.phases.setdefault(report.nodeid, [])
        if not report.passed or hasattr(report, "wasxfail"):
            self.valid = False
        if isinstance(report, SubtestReport):
            if report.when != "call" or phases != ["setup"]:
                self.valid = False
            self.subtests[report.nodeid] = self.subtests.get(report.nodeid, 0) + 1
        else:
            phases.append(report.when)

    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        # The pinned JUnit plugin writes its final bytes at normal priority.
        from _pytest.junitxml import bin_xml_escape, mangle_test_address

        if (exitstatus or not self.valid or session.testsfailed or not self.phases
                or list(self.phases) != [item.nodeid for item in session.items]
                or any(phases != ["setup", "call", "teardown"] for phases in self.phases.values())):
            return
        cases = []
        for nodeid in self.phases:
            *classes, name = mangle_test_address(nodeid)
            cases.append(dict(classname=".".join(classes), name=bin_xml_escape(name),
                              calls=1, subtests=self.subtests.get(nodeid, 0)))
        payload: dict[str, object] = {
            "cases": cases, "junit_sha256": hashlib.sha256(self.xml.read_bytes()).hexdigest(),
        }

        def encode() -> bytes:
            return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()

        payload["checksum"] = hashlib.sha256(encode()).hexdigest()
        self.proof.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.proof.parent, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(encode())
                stream.flush()
                os.replace(temporary, self.proof)
            finally:
                temporary.unlink(missing_ok=True)
