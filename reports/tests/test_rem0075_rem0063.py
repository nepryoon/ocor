"""Oracles for the registry integrity checks of the REM-0063 evidence entries.

Row 290 of the OCOR-DEV-REM-0075 inventory,
``rem-0063/cycle13-review-fix-20261120/registry-check.py``. The loop of the
source is transcribed below with the Git commands replaced by plain accessors;
nothing outside the standard library is imported and no production module is
used by the oracles.
"""

from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import random
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0063.py"

INSTALLED = int(datetime.datetime.fromisoformat("2026-11-10T00:06:00+01:00").timestamp())
REQUEST = "reports/development/decision_requests/X.md"
COMMIT = "a" * 40
OTHER_COMMIT = "b" * 40
THIRD_COMMIT = "c" * 40
SHORT = "b" * 12


class SourceFailure(Exception):
    """A replaced Git call of the source that would fail."""


def _source_registry(
    state: dict[str, Any],
    installed: int,
    rev_parse: Any,
    commit_exists: Any,
    is_ancestor: Any,
    show: Any,
    commit_time: Any,
) -> dict[str, Any]:
    """The loop of the source, transcribed; the subprocess calls are replaced.

    The accessors return ``None`` where the source's Git call would fail; the
    typed messages are those documented by the port for the same branches.
    """
    integrated = set(state["completed_evidence_tasks"])
    for key, row in state.get("remediation_status", {}).items():
        if not isinstance(row, dict):
            continue
        status = str(row.get("status", ""))
        number = re.match(r"REM_(\d{4})_", key)
        if (
            number
            and ("MERGED" in status or "INTEGRATED" in status)
            and not any(x in status for x in ("NOT_MERGED", "NOT_INTEGRATED", "AWAITING", "PENDING"))
        ):
            integrated.add("OCOR-DEV-REM-" + number.group(1))
    errors: list[list[str]] = []
    historical: list[list[str]] = []
    scanned = 0
    headers = 0
    for index, row in enumerate(state["blockers"]):
        identifier = row["id"]
        if "OPEN" not in row["status"]:
            for task in row.get("blocked_tasks_after_decision", row.get("blocked_tasks", [])) or []:
                if task in integrated:
                    historical.append([identifier, "lists integrated task", task])
        for key in ("evidence", "po_decision_ref"):
            ref = row.get(key)
            if not isinstance(ref, dict) or "decision_requests/" not in str(ref.get("path", "")):
                continue
            scanned += 1
            try:
                commit, path, digest = ref["commit"], ref["path"], ref["sha256"]
                branch = ref["branch"] if key == "evidence" else ref.get("branch")
                if key == "evidence":
                    if re.fullmatch("[0-9a-f]{40}", commit) is None:
                        raise SourceFailure("abbreviated evidence commit")
                elif len(commit) != 40:
                    historical.append([identifier, "abbreviated disposition commit", commit])
                    resolved = rev_parse(commit + "^{commit}")
                    if resolved is None:
                        raise SourceFailure("revision not found")
                    commit = resolved.strip()
                if not commit_exists(commit):
                    raise SourceFailure("commit missing")
                if branch and not is_ancestor(commit, "origin/" + branch):
                    raise SourceFailure("commit not on origin/" + branch)
                blob = show(commit, path)
                if blob is None:
                    raise SourceFailure("file missing")
                if hashlib.sha256(blob).hexdigest() != digest:
                    raise SourceFailure("sha256 mismatch")
                if key == "po_decision_ref" and commit_time(commit) >= installed:
                    headers += 1
                    header = next(
                        (
                            line
                            for line in blob.decode().splitlines()[:20]
                            if re.match(r"\s*(?:\*\*)?(?:Status|Stato)\b", line, re.I)
                        ),
                        "",
                    )
                    if not re.search(r"\b" + re.escape(row["status"]) + r"\b", header):
                        historical.append([identifier, "disposition header", header[:130], row["status"]])
            except (KeyError, SourceFailure) as exc:
                errors.append([identifier, key, str(exc) or type(exc).__name__])
    return {
        "references": scanned,
        "headers": headers,
        "historical_discrepancies": historical,
        "integrity_errors": errors,
    }


@pytest.fixture
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0063", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry(
    identifier: str = "B-1",
    status: str = "DECIDED_BY_PO",
    evidence: Any = None,
    po_decision_ref: Any = None,
    **extra: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {"id": identifier, "status": status}
    if evidence is not None:
        entry["evidence"] = evidence
    if po_decision_ref is not None:
        entry["po_decision_ref"] = po_decision_ref
    entry.update(extra)
    return entry


def _evidence(
    path: str = REQUEST,
    commit: str = COMMIT,
    branch: str = "governed/decision-request-x",
    digest: str | None = None,
    content: bytes = b"request\n",
) -> dict[str, Any]:
    return {
        "path": path,
        "commit": commit,
        "branch": branch,
        "sha256": digest if digest is not None else hashlib.sha256(content).hexdigest(),
    }


def _state(entries: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    state: dict[str, Any] = {"blockers": entries, "completed_evidence_tasks": []}
    state.update(extra)
    return state


class _Git:
    """The five accessors of the port, fed from plain dictionaries."""

    def __init__(
        self,
        commits: tuple[str, ...] = (COMMIT, OTHER_COMMIT, THIRD_COMMIT),
        ancestors: tuple[tuple[str, str], ...] = (
            (COMMIT, "origin/governed/decision-request-x"),
            (OTHER_COMMIT, "origin/governed/decision-request-x"),
            (THIRD_COMMIT, "origin/governed/decision-request-x"),
        ),
        blobs: dict[tuple[str, str], bytes] | None = None,
        times: dict[str, int] | None = None,
        resolutions: dict[str, str] | None = None,
    ) -> None:
        self.commits = commits
        self.ancestors = ancestors
        self.blobs = blobs if blobs is not None else {}
        self.times = times if times is not None else {}
        self.resolutions = resolutions if resolutions is not None else {}

    def rev_parse(self, value: str) -> str | None:
        return self.resolutions.get(value.removesuffix("^{commit}"))

    def commit_exists(self, commit: str) -> bool:
        return commit in self.commits

    def is_ancestor(self, commit: str, ref: str) -> bool:
        return (commit, ref) in self.ancestors

    def show(self, commit: str, path: str) -> bytes | None:
        return self.blobs.get((commit, path))

    def commit_time(self, commit: str) -> int | None:
        return self.times.get(commit)

    def accessors(self) -> tuple[Any, Any, Any, Any, Any]:
        return self.rev_parse, self.commit_exists, self.is_ancestor, self.show, self.commit_time


def _request_text(
    status: str = "DECIDED_BY_PO",
    prefix: str = "# X\n\nStatus:",
    suffix: str = "",
) -> bytes:
    return f"{prefix} `{status}`{suffix}\n".encode()


def test_clean_state_has_no_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence())])
    git = _Git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report == {
        "references": 1,
        "headers": 0,
        "historical_discrepancies": [],
        "integrity_errors": [],
    }


def test_both_reference_kinds_are_scanned(tools: Any) -> None:
    text = _request_text()
    state = _state(
        [
            _entry(
                evidence=_evidence(),
                po_decision_ref={
                    "commit": OTHER_COMMIT,
                    "path": REQUEST,
                    "sha256": hashlib.sha256(text).hexdigest(),
                },
            )
        ]
    )
    git = _Git(
        blobs={(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text},
        times={OTHER_COMMIT: INSTALLED - 1},
    )
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["references"] == 2


def test_entries_without_a_decision_request_path_are_skipped(tools: Any) -> None:
    state = _state(
        [
            _entry("A", evidence=_evidence(path="reports/development/EXECUTION_STATE.json")),
            _entry("B", evidence={"path": "docs/other.md"}),
            _entry("C", evidence="not an object"),
            _entry("D"),
        ]
    )
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["references"] == 0


@pytest.mark.parametrize("commit", ["a" * 39, "A" * 40, "g" * 40, ""])
def test_evidence_commit_must_be_full_hex(tools: Any, commit: str) -> None:
    state = _state([_entry(evidence=_evidence(commit=commit))])
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [["B-1", "evidence", "abbreviated evidence commit"]]


def test_abbreviated_disposition_commit_is_resolved_and_noted(tools: Any) -> None:
    text = _request_text()
    state = _state(
        [
            _entry(
                po_decision_ref={
                    "commit": SHORT,
                    "path": REQUEST,
                    "sha256": hashlib.sha256(text).hexdigest(),
                }
            )
        ]
    )
    git = _Git(
        blobs={(OTHER_COMMIT, REQUEST): text},
        times={OTHER_COMMIT: INSTALLED - 1},
        resolutions={SHORT: OTHER_COMMIT},
    )
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["historical_discrepancies"] == [["B-1", "abbreviated disposition commit", SHORT]]
    assert report["integrity_errors"] == []


def test_unresolvable_disposition_commit_is_an_integrity_error(tools: Any) -> None:
    state = _state(
        [
            _entry(
                po_decision_ref={"commit": SHORT, "path": REQUEST, "sha256": "d" * 64}
            )
        ]
    )
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["historical_discrepancies"] == [["B-1", "abbreviated disposition commit", SHORT]]
    assert report["integrity_errors"] == [["B-1", "po_decision_ref", "revision not found"]]


def test_missing_commit_is_an_integrity_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence())])
    git = _Git(commits=())
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [["B-1", "evidence", "commit missing"]]


def test_commit_off_the_branch_is_an_integrity_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence(branch="governed/other"))])
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [
        ["B-1", "evidence", "commit not on origin/governed/other"]
    ]


def test_evidence_without_a_branch_is_an_integrity_error(tools: Any) -> None:
    state = _state([_entry(evidence={"path": REQUEST, "commit": COMMIT, "sha256": "d" * 64})])
    git = _Git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [
        ["B-1", "evidence", "blockers[0].evidence: missing branch"]
    ]


def test_digest_mismatch_is_an_integrity_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence(digest="d" * 64))])
    git = _Git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [["B-1", "evidence", "sha256 mismatch"]]


def test_missing_blob_is_an_integrity_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence())])
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["integrity_errors"] == [["B-1", "evidence", "file missing"]]


def test_status_header_is_compared_only_after_the_cutoff(tools: Any) -> None:
    text = _request_text("OPEN_PO_DECISION_REQUIRED")
    reference = {
        "commit": OTHER_COMMIT,
        "path": REQUEST,
        "sha256": hashlib.sha256(text).hexdigest(),
    }
    blobs = {(OTHER_COMMIT, REQUEST): text}
    after = _state([_entry(status="DECIDED_BY_PO", po_decision_ref=reference)])
    git = _Git(blobs=blobs, times={OTHER_COMMIT: INSTALLED})
    report = tools.scan_registry(after, INSTALLED, *git.accessors())
    assert report == _source_registry(after, INSTALLED, *git.accessors())
    assert report["headers"] == 1
    assert report["historical_discrepancies"] == [
        ["B-1", "disposition header", "Status: `OPEN_PO_DECISION_REQUIRED`", "DECIDED_BY_PO"]
    ]
    before = _state([_entry(status="DECIDED_BY_PO", po_decision_ref=reference)])
    git = _Git(blobs=blobs, times={OTHER_COMMIT: INSTALLED - 1})
    report = tools.scan_registry(before, INSTALLED, *git.accessors())
    assert report == _source_registry(before, INSTALLED, *git.accessors())
    assert report["headers"] == 0
    assert report["historical_discrepancies"] == []


@pytest.mark.parametrize(
    "line",
    ["Status: `DECIDED_BY_PO`", "**Status** `DECIDED_BY_PO`", "Stato: `DECIDED_BY_PO`", "  status: `DECIDED_BY_PO`"],
)
def test_status_header_matching_is_case_insensitive_and_accepts_stato(tools: Any, line: str) -> None:
    text = f"# X\n{line}\n".encode()
    state = _state(
        [
            _entry(
                po_decision_ref={
                    "commit": OTHER_COMMIT,
                    "path": REQUEST,
                    "sha256": hashlib.sha256(text).hexdigest(),
                }
            )
        ]
    )
    git = _Git(blobs={(OTHER_COMMIT, REQUEST): text}, times={OTHER_COMMIT: INSTALLED})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["historical_discrepancies"] == []


def test_status_header_is_searched_in_the_first_twenty_lines(tools: Any) -> None:
    text = ("# X\n" + "filler\n" * 19 + "Status: `DECIDED_BY_PO`\n").encode()
    state = _state(
        [
            _entry(
                po_decision_ref={
                    "commit": OTHER_COMMIT,
                    "path": REQUEST,
                    "sha256": hashlib.sha256(text).hexdigest(),
                }
            )
        ]
    )
    git = _Git(blobs={(OTHER_COMMIT, REQUEST): text}, times={OTHER_COMMIT: INSTALLED})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["historical_discrepancies"] == [["B-1", "disposition header", "", "DECIDED_BY_PO"]]


def test_integrated_tasks_merge_completed_and_remediation_rows(tools: Any) -> None:
    state = {
        "completed_evidence_tasks": ["OCOR-DEV-0005", "OCOR-DEV-0050"],
        "remediation_status": {
            "REM_0001_ALPHA": {"status": "MERGED"},
            "REM_0002_BETA": {"status": "INTEGRATED_ON_MAIN"},
            "REM_0003_GAMMA": {"status": "NOT_MERGED"},
            "REM_0004_DELTA": {"status": "AWAITING_VERIFICATION"},
            "REM_0005_EPSILON": {"status": "PENDING"},
            "REM_0006_ZETA": {"status": "IN_PROGRESS"},
            "OTHER_KEY": {"status": "MERGED"},
            "REM_0007_ETA": "not an object",
        },
        "blockers": [],
    }
    assert tools.integrated_tasks(state) == (
        "OCOR-DEV-0005",
        "OCOR-DEV-0050",
        "OCOR-DEV-REM-0001",
        "OCOR-DEV-REM-0002",
    )


def test_blocked_tasks_of_a_closed_entry_are_listed_when_integrated(tools: Any) -> None:
    state = _state(
        [
            _entry("A", status="DECIDED_BY_PO", blocked_tasks=["OCOR-DEV-0005", "OCOR-DEV-0099"]),
            _entry(
                "B",
                status="DECIDED_BY_PO",
                blocked_tasks=["OCOR-DEV-0005"],
                blocked_tasks_after_decision=["OCOR-DEV-0050"],
            ),
            _entry("C", status="OPEN_PO_DECISION_REQUIRED", blocked_tasks=["OCOR-DEV-0005"]),
            _entry("D", status="DECIDED_BY_PO", blocked_tasks=None),
        ],
        completed_evidence_tasks=["OCOR-DEV-0005", "OCOR-DEV-0050"],
    )
    git = _Git()
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    assert report == _source_registry(state, INSTALLED, *git.accessors())
    assert report["historical_discrepancies"] == [
        ["A", "lists integrated task", "OCOR-DEV-0005"],
        ["B", "lists integrated task", "OCOR-DEV-0050"],
    ]


def test_cutoff_does_not_depend_on_the_local_timezone(tools: Any) -> None:
    assert tools.installed_epoch("2026-11-10T00:06:00+01:00") == INSTALLED
    assert tools.installed_epoch("2026-11-09T23:06:00+00:00") == INSTALLED
    assert tools.installed_epoch("2026-11-10T08:06:00+09:00") == INSTALLED
    git = _Git()
    empty = {"blockers": [], "completed_evidence_tasks": []}
    assert tools.scan_registry(empty, INSTALLED, *git.accessors())["references"] == 0


@pytest.mark.parametrize(
    "state",
    [
        None,
        [],
        {"blockers": "not a sequence"},
        {"blockers": [None]},
        {"blockers": [{"id": 1, "status": "DECIDED_BY_PO"}]},
        {"blockers": [{"id": "A"}]},
        {"blockers": [{"id": "A", "status": 1}]},
        {"blockers": [{"id": "A", "status": "DECIDED_BY_PO", "blocked_tasks": "OCOR-DEV-0005"}]},
        {"blockers": [{"id": "A", "status": "DECIDED_BY_PO", "blocked_tasks": [1]}]},
        {"blockers": [], "completed_evidence_tasks": "OCOR-DEV-0005"},
        {"blockers": [], "remediation_status": []},
        {"blockers": [], "remediation_status": {"REM_0001_X": {"status": 1}}},
    ],
)
def test_malformed_states_are_refused(tools: Any, state: Any) -> None:
    git = _Git()
    with pytest.raises(ValueError):
        tools.scan_registry(state, INSTALLED, *git.accessors())


def test_malformed_references_are_recorded(tools: Any) -> None:
    state = _state(
        [
            _entry("A", evidence={"path": REQUEST, "commit": 1, "branch": "b", "sha256": "d" * 64}),
            _entry("B", po_decision_ref={"path": REQUEST, "commit": COMMIT}),
        ]
    )
    git = _Git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.scan_registry(state, INSTALLED, *git.accessors())
    messages = [error[2] for error in report["integrity_errors"]]
    assert any("commit: not a string" in message for message in messages)
    assert any("missing sha256" in message for message in messages)


def test_non_callable_accessor_is_refused(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.scan_registry(_state([]), INSTALLED, None, lambda c: True, lambda c, r: True, lambda c, p: b"", lambda c: 0)


def test_render_is_sorted_json_with_a_final_newline(tools: Any) -> None:
    report = {
        "references": 1,
        "headers": 0,
        "historical_discrepancies": [["B-1", "lists integrated task", "OCOR-DEV-0005"]],
        "integrity_errors": [["B-1", "evidence", "commit missing"]],
    }
    text = tools.render(report)
    assert text.endswith("}\n")
    assert text == json.dumps(report, sort_keys=True, indent=2) + "\n"
    assert list(json.loads(text)) == sorted(report)


def test_exit_code_is_one_only_with_errors(tools: Any) -> None:
    clean = {
        "references": 0,
        "headers": 0,
        "historical_discrepancies": [],
        "integrity_errors": [],
    }
    assert tools.exit_code(clean) == 0
    assert tools.exit_code({**clean, "integrity_errors": [["B-1", "evidence", "commit missing"]]}) == 1


@pytest.mark.parametrize(
    "report",
    [
        None,
        {},
        {"references": -1, "headers": 0, "historical_discrepancies": [], "integrity_errors": []},
        {"references": True, "headers": 0, "historical_discrepancies": [], "integrity_errors": []},
        {"references": 0, "headers": 0, "historical_discrepancies": [], "integrity_errors": [["a", "b"]]},
        {"references": 0, "headers": 0, "historical_discrepancies": [["a"]], "integrity_errors": []},
        {"references": 0, "headers": 0, "historical_discrepancies": [], "integrity_errors": "x"},
    ],
)
def test_malformed_reports_are_refused(tools: Any, report: Any) -> None:
    with pytest.raises(ValueError):
        tools.render(report)
    with pytest.raises(ValueError):
        tools.exit_code(report)


def _generated_state(rng: random.Random) -> tuple[dict[str, Any], _Git]:
    commits = [COMMIT, OTHER_COMMIT, THIRD_COMMIT]
    blobs: dict[tuple[str, str], bytes] = {}
    times: dict[str, int] = {}
    for position, commit in enumerate(commits):
        times[commit] = INSTALLED + (position - 1) * 60
        if rng.random() < 0.8:
            status = rng.choice(["DECIDED_BY_PO", "OPEN", "RESOLVED"])
            blobs[(commit, REQUEST)] = _request_text(status)
    entries = []
    for index in range(rng.randint(1, 4)):
        entry: dict[str, Any] = {
            "id": f"B-{index}",
            "status": rng.choice(["DECIDED_BY_PO", "OPEN_PO_DECISION_REQUIRED", "RESOLVED"]),
        }
        if rng.random() < 0.7:
            commit = rng.choice(commits)
            content = blobs.get((commit, REQUEST), b"request\n")
            entry["blocked_tasks"] = rng.sample(
                ["OCOR-DEV-0005", "OCOR-DEV-0050", "OCOR-DEV-0099"], rng.randint(0, 2)
            )
            entry["evidence"] = _evidence(
                commit=commit,
                digest=hashlib.sha256(content).hexdigest() if rng.random() < 0.8 else "d" * 64,
            )
        if rng.random() < 0.5:
            commit = rng.choice(commits)
            content = blobs.get((commit, REQUEST), b"request\n")
            entry["po_decision_ref"] = {
                "commit": rng.choice([commit, commit[:12]]),
                "path": REQUEST,
                "sha256": hashlib.sha256(content).hexdigest(),
                **({"branch": "governed/decision-request-x"} if rng.random() < 0.5 else {}),
            }
        entries.append(entry)
    state = {
        "blockers": entries,
        "completed_evidence_tasks": rng.sample(["OCOR-DEV-0005", "OCOR-DEV-0050"], rng.randint(0, 2)),
        "remediation_status": {
            "REM_0001_ALPHA": {"status": rng.choice(["MERGED", "AWAITING", "IN_PROGRESS"])},
            "REM_0002_BETA": rng.choice([{"status": "INTEGRATED"}, "not an object"]),
        },
    }
    ancestors = tuple(
        (commit, "origin/governed/decision-request-x")
        for commit in commits
        if rng.random() < 0.8
    )
    resolutions = {commit[:12]: commit for commit in commits}
    return state, _Git(ancestors=ancestors, blobs=blobs, times=times, resolutions=resolutions)


def test_generated_registry_states_match_the_source(tools: Any) -> None:
    rng = random.Random(190084)
    for _ in range(60):
        state, git = _generated_state(rng)
        report = tools.scan_registry(state, INSTALLED, *git.accessors())
        assert report == _source_registry(state, INSTALLED, *git.accessors())
