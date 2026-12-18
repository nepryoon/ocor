"""Oracles for the registry checks of the REM-0060 evidence entries.

Row 278 of the OCOR-DEV-REM-0075 inventory,
``rem-0060/iter2/registry_check.py``. The loop of the source is transcribed
below, with the Git commands replaced by plain accessors; nothing outside the
standard library is imported and no production module is used by the oracles.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/rem0060.py"

INSTALLED = "2026-11-10T00:06"
REQUEST = "reports/development/decision_requests/X.md"
COMMIT = "a" * 40
OTHER_COMMIT = "b" * 40


def _source_check(
    state: dict[str, Any],
    commit_exists: Any,
    is_ancestor: Any,
    show: Any,
) -> dict[str, Any]:
    """The loop of the source, transcribed; the subprocess calls are replaced.

    The source also computes ``integrated`` and ``done_rem`` and has a final
    block on ``blocked_tasks_after_decision`` that does nothing: they are not
    transcribed because they have no observable effect.
    """
    errors: list[tuple[str, str]] = []
    checked = 0
    for b in state["blockers"]:
        ev = b.get("evidence")
        if not isinstance(ev, dict) or "path" not in ev or "decision_requests/" not in str(ev.get("path")):
            continue
        checked += 1
        c, br, p, h = ev.get("commit", ""), ev.get("branch", ""), ev["path"], ev.get("sha256", "")
        if not re.fullmatch(r"[0-9a-f]{40}", c) or not re.fullmatch(r"[0-9a-f]{64}", h):
            errors.append((b["id"], "abbreviated commit or sha256"))
            continue
        if not commit_exists(c):
            errors.append((b["id"], "commit missing"))
            continue
        if not is_ancestor(c, f"origin/{br}"):
            errors.append((b["id"], f"commit not on origin/{br}"))
            continue
        blob = show(c, p)
        if hashlib.sha256(blob).hexdigest() != h:
            errors.append((b["id"], "sha256 mismatch"))
        ref = b.get("po_decision_ref")
        if (
            isinstance(ref, dict)
            and min(
                (h2.get("until", "") for h2 in b.get("status_history", []) if "OPEN" in h2.get("status", "")),
                default="",
            )
            >= INSTALLED
        ):
            head = show(ref["commit"], ref["path"]).decode().splitlines()
            status_line = next((line for line in head if line.startswith("Status:")), "")
            if f"`{b['status']}`" not in status_line.split("(")[0]:
                errors.append((b["id"], f"header {status_line[:60]!r} != {b['status']}"))
            if hashlib.sha256(show(ref["commit"], ref["path"])).hexdigest() != ref.get("sha256"):
                errors.append((b["id"], "disposition sha256 mismatch"))
    open_ids = [
        b["id"]
        for b in state["blockers"]
        if "OPEN" in b["status"] and "DECISION" in b["status"] and "REQUIRED" in b["status"]
    ]
    return {"checked_entries": checked, "errors": errors, "open_decision_requests": open_ids}


@pytest.fixture
def tools() -> Any:
    spec = importlib.util.spec_from_file_location("rem0060", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry(
    identifier: str = "B-1",
    status: str = "DECIDED_BY_PO",
    evidence: Any = None,
    **extra: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {"id": identifier, "status": status}
    if evidence is not None:
        entry["evidence"] = evidence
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


def _git(
    commits: tuple[str, ...] = (COMMIT, OTHER_COMMIT),
    ancestors: tuple[tuple[str, str], ...] = ((COMMIT, "origin/governed/decision-request-x"),),
    blobs: dict[tuple[str, str], bytes] | None = None,
) -> tuple[Any, Any, Any]:
    content = blobs if blobs is not None else {}

    def commit_exists(commit: str) -> bool:
        return commit in commits

    def is_ancestor(commit: str, ref: str) -> bool:
        return (commit, ref) in ancestors

    def show(commit: str, path: str) -> bytes:
        return content[(commit, path)]

    return commit_exists, is_ancestor, show


def _request_text(
    status: str = "DECIDED_BY_PO",
    prefix: str = "# X\n\nStatus:",
    suffix: str = "",
) -> bytes:
    return f"{prefix} `{status}`{suffix}\n".encode()


def _state(entries: list[dict[str, Any]]) -> dict[str, Any]:
    return {"blockers": entries}


def test_clean_state_reports_nothing(tools: Any) -> None:
    entry = _entry(evidence=_evidence())
    state = _state([entry])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report == {"checked_entries": 1, "errors": [], "open_decision_requests": []}


def test_open_decision_requests_are_listed(tools: Any) -> None:
    state = _state(
        [
            _entry("A", "OPEN_PO_DECISION_REQUIRED"),
            _entry("B", "OPEN_PO_NORMATIVE_DECISION_REQUIRED"),
            _entry("C", "DECIDED_BY_PO"),
            _entry("D", "OPEN"),
        ]
    )
    git = _git()
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["open_decision_requests"] == ["A", "B"]


def test_entries_without_a_decision_request_path_are_skipped(tools: Any) -> None:
    state = _state(
        [
            _entry("A", evidence=_evidence(path="reports/development/EXECUTION_STATE.json")),
            _entry("B", evidence={"path": "docs/other.md"}),
            _entry("C", evidence="not an object"),
            _entry("D"),
        ]
    )
    git = _git()
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["checked_entries"] == 0


@pytest.mark.parametrize(
    "evidence",
    [
        _evidence(commit="a" * 39),
        _evidence(commit="A" * 40),
        _evidence(commit="g" * 40),
        _evidence(commit=""),
        _evidence(digest="a" * 63),
        _evidence(digest="A" * 64),
        _evidence(digest=""),
    ],
)
def test_abbreviated_commit_or_sha256_is_an_error(tools: Any, evidence: dict[str, Any]) -> None:
    state = _state([_entry(evidence=evidence)])
    git = _git()
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "abbreviated commit or sha256")]


def test_missing_commit_is_an_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence())])
    git = _git(commits=())
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "commit missing")]


def test_commit_not_on_origin_branch_is_an_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence(branch="governed/other"))])
    git = _git()
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "commit not on origin/governed/other")]


def test_sha256_mismatch_is_an_error(tools: Any) -> None:
    state = _state([_entry(evidence=_evidence(digest="c" * 64))])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n"})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "sha256 mismatch")]


def test_reference_header_and_digest_are_checked_after_the_cutoff(tools: Any) -> None:
    text = _request_text("DECIDED_BY_PO")
    entry = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": hashlib.sha256(text).hexdigest()},
        status_history=[{"status": "OPEN_PO_DECISION_REQUIRED", "until": "2026-11-11T00:00:00Z"}],
    )
    state = _state([entry])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == []


def test_reference_header_mismatch_is_an_error(tools: Any) -> None:
    text = _request_text("OPEN_PO_DECISION_REQUIRED")
    entry = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": hashlib.sha256(text).hexdigest()},
        status_history=[{"status": "OPEN_PO_DECISION_REQUIRED", "until": "2026-11-11T00:00:00Z"}],
    )
    state = _state([entry])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "header 'Status: `OPEN_PO_DECISION_REQUIRED`' != DECIDED_BY_PO")]


def test_reference_header_is_compared_before_a_parenthesis(tools: Any) -> None:
    text = _request_text("DECIDED_BY_PO", suffix=" (note)")
    entry = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": hashlib.sha256(text).hexdigest()},
        status_history=[{"status": "OPEN", "until": "2026-11-11T00:00:00Z"}],
    )
    state = _state([entry])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == []


def test_reference_digest_mismatch_is_an_error(tools: Any) -> None:
    text = _request_text("DECIDED_BY_PO")
    entry = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": "d" * 64},
        status_history=[{"status": "OPEN", "until": "2026-11-11T00:00:00Z"}],
    )
    state = _state([entry])
    git = _git(blobs={(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text})
    report = tools.check_registry(state, *git)
    assert report == _source_check(state, *git)
    assert report["errors"] == [("B-1", "disposition sha256 mismatch")]


def test_history_before_the_cutoff_is_not_checked(tools: Any) -> None:
    entry = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": "d" * 64},
        status_history=[{"status": "OPEN_PO_DECISION_REQUIRED", "until": "2026-11-09T00:00:00Z"}],
    )
    state = _state([entry])

    def commit_exists(commit: str) -> bool:
        return commit == COMMIT

    def is_ancestor(commit: str, ref: str) -> bool:
        return True

    def show(commit: str, path: str) -> bytes:
        if commit != COMMIT:
            raise AssertionError("the reference must not be read")
        return b"request\n"

    report = tools.check_registry(state, commit_exists, is_ancestor, show)
    assert report == _source_check(state, commit_exists, is_ancestor, show)
    assert report["errors"] == []


def test_the_earliest_open_history_entry_governs(tools: Any) -> None:
    text = _request_text("DECIDED_BY_PO")
    reference = {"commit": OTHER_COMMIT, "path": REQUEST, "sha256": "d" * 64}
    blobs = {(COMMIT, REQUEST): b"request\n", (OTHER_COMMIT, REQUEST): text}
    early = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref=reference,
        status_history=[
            {"status": "OPEN", "until": "2026-11-09T00:00:00Z"},
            {"status": "OPEN_PO_DECISION_REQUIRED", "until": "2026-11-12T00:00:00Z"},
        ],
    )
    late = _entry(
        status="DECIDED_BY_PO",
        evidence=_evidence(),
        po_decision_ref=reference,
        status_history=[{"status": "OPEN_PO_DECISION_REQUIRED", "until": "2026-11-12T00:00:00Z"}],
    )
    git = _git(blobs=blobs)
    for entry, expected in ((early, []), (late, [("B-1", "disposition sha256 mismatch")])):
        state = _state([entry])
        report = tools.check_registry(state, *git)
        assert report == _source_check(state, *git)
        assert report["errors"] == expected


def test_render_is_the_indented_json_with_a_newline(tools: Any) -> None:
    report = tools.check_registry(
        _state([_entry(evidence=_evidence())]), *_git(blobs={(COMMIT, REQUEST): b"request\n"})
    )
    rendered = tools.render(report)
    assert rendered == '{\n "checked_entries": 1,\n "errors": [],\n "open_decision_requests": []\n}\n'
    assert tools.render(report) == json.dumps(report, indent=1) + "\n"


def test_exit_code_is_one_only_with_errors(tools: Any) -> None:
    clean = tools.check_registry(
        _state([_entry(evidence=_evidence())]), *_git(blobs={(COMMIT, REQUEST): b"request\n"})
    )
    dirty = tools.check_registry(_state([_entry(evidence=_evidence(commit=""))]), *_git())
    assert tools.exit_code(clean) == 0
    assert tools.exit_code(dirty) == 1


def _generated(rng: random.Random) -> tuple[dict[str, Any], tuple[Any, Any, Any]]:
    commits = [f"{number:040x}" for number in range(4)]
    statuses = [
        "OPEN_PO_DECISION_REQUIRED",
        "OPEN_PO_NORMATIVE_DECISION_REQUIRED",
        "DECIDED_BY_PO",
        "RESOLVED",
        "OPEN",
    ]
    paths = [REQUEST, "reports/development/decision_requests/Y.md", "reports/development/other.md", "docs/x.md"]
    entries: list[dict[str, Any]] = []
    blobs: dict[tuple[str, str], bytes] = {}
    for commit in commits:
        for path in paths:
            blobs[(commit, path)] = f"{commit}:{path}:{rng.random()}".encode() + (
                b"\nStatus: `DECIDED_BY_PO` (note)\n" if rng.random() < 0.5 else b"\nno status line\n"
            )
    for number in range(rng.randint(0, 6)):
        entry: dict[str, Any] = {"id": f"B-{number}", "status": rng.choice(statuses)}
        if rng.random() < 0.85:
            path = rng.choice(paths)
            commit = rng.choice(commits + ["abc", "e" * 40])
            evidence: dict[str, Any] = {"path": path}
            if rng.random() < 0.95:
                evidence["commit"] = commit
            if rng.random() < 0.95:
                evidence["branch"] = rng.choice(["governed/decision-request-x", "governed/other"])
            if rng.random() < 0.95:
                evidence["sha256"] = rng.choice(
                    [hashlib.sha256(blobs[(commit, path)]).hexdigest() if (commit, path) in blobs else "f" * 64, "a" * 64, "short"]
                )
            entry["evidence"] = evidence if rng.random() < 0.9 else rng.choice(["not an object", {"no": "path"}])
        if rng.random() < 0.5:
            entry["po_decision_ref"] = {
                "commit": rng.choice(commits),
                "path": rng.choice(paths),
                "sha256": rng.choice(["a" * 64, "b" * 64]),
            }
        if rng.random() < 0.6:
            entry["status_history"] = [
                {
                    "status": rng.choice(["OPEN", "OPEN_PO_DECISION_REQUIRED", "DECIDED_BY_PO"]),
                    "until": rng.choice(["2026-11-09T00:00:00Z", "2026-11-11T00:00:00Z", "2026-12-01T00:00:00Z"]),
                }
                for _ in range(rng.randint(0, 3))
            ]
        entries.append(entry)

    def commit_exists(commit: str) -> bool:
        return commit in commits

    def is_ancestor(commit: str, ref: str) -> bool:
        return (commit, ref) in {
            (commits[0], "origin/governed/decision-request-x"),
            (commits[1], "origin/governed/other"),
        }

    def show(commit: str, path: str) -> bytes:
        return blobs[(commit, path)]

    return _state(entries), (commit_exists, is_ancestor, show)


def test_generated_states_match_the_source(tools: Any) -> None:
    rng = random.Random(190_080)
    for _ in range(60):
        state, git = _generated(rng)
        assert tools.check_registry(state, *git) == _source_check(state, *git)


MALFORMED_STATES = [
    None,
    [],
    "state",
    {},
    {"blockers": {}},
    {"blockers": "entry"},
    {"blockers": [None]},
    {"blockers": [[]]},
    {"blockers": [{"status": "OPEN"}]},
    {"blockers": [{"id": 1, "status": "OPEN"}]},
    {"blockers": [{"id": "B-1", "status": 1}]},
    {"blockers": [{"id": "B-1", "status": "OPEN", "evidence": {"path": 1}}]},
    {"blockers": [{"id": "B-1", "status": "OPEN", "evidence": {"path": REQUEST, "commit": 1}}]},
    {"blockers": [{"id": "B-1", "status": "OPEN", "evidence": {"path": REQUEST, "branch": 1}}]},
    {"blockers": [{"id": "B-1", "status": "OPEN", "evidence": {"path": REQUEST, "sha256": 1}}]},
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": 1, "path": REQUEST},
                "status_history": [{"status": "OPEN", "until": "2026-12-01T00:00:00Z"}],
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": 1},
                "status_history": [{"status": "OPEN", "until": "2026-12-01T00:00:00Z"}],
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": REQUEST, "sha256": 1},
                "status_history": [{"status": "OPEN", "until": "2026-12-01T00:00:00Z"}],
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": REQUEST},
                "status_history": "history",
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": REQUEST},
                "status_history": [None],
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": REQUEST},
                "status_history": [{"status": 1, "until": "2026-12-01T00:00:00Z"}],
            }
        ]
    },
    {
        "blockers": [
            {
                "id": "B-1",
                "status": "OPEN",
                "evidence": _evidence(),
                "po_decision_ref": {"commit": COMMIT, "path": REQUEST},
                "status_history": [{"status": "OPEN", "until": 1}],
            }
        ]
    },
]


@pytest.mark.parametrize("state", MALFORMED_STATES)
def test_check_rejects_a_malformed_state(tools: Any, state: Any) -> None:
    with pytest.raises(ValueError):
        tools.check_registry(
            state,
            lambda commit: True,
            lambda commit, ref: True,
            lambda commit, path: b"request\n",
        )


@pytest.mark.parametrize(
    "accessors",
    [
        (None, lambda commit, ref: True, lambda commit, path: b""),
        (lambda commit: True, None, lambda commit, path: b""),
        (lambda commit: True, lambda commit, ref: True, None),
    ],
)
def test_check_rejects_a_non_callable_accessor(tools: Any, accessors: tuple[Any, Any, Any]) -> None:
    with pytest.raises(ValueError):
        tools.check_registry(_state([_entry()]), *accessors)


def test_check_rejects_non_boolean_accessor_results(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.check_registry(
            _state([_entry(evidence=_evidence())]),
            lambda commit: 1,
            lambda commit, ref: True,
            lambda commit, path: b"",
        )


def test_check_rejects_a_non_bytes_blob(tools: Any) -> None:
    with pytest.raises(ValueError):
        tools.check_registry(
            _state([_entry(evidence=_evidence())]),
            lambda commit: True,
            lambda commit, ref: True,
            lambda commit, path: "text",
        )


def test_check_rejects_a_reference_that_is_not_utf8(tools: Any) -> None:
    entry = _entry(
        evidence=_evidence(),
        po_decision_ref={"commit": OTHER_COMMIT, "path": REQUEST, "sha256": "a" * 64},
        status_history=[{"status": "OPEN", "until": "2026-12-01T00:00:00Z"}],
    )

    def show(commit: str, path: str) -> bytes:
        return b"request\n" if commit == COMMIT else b"\xff\xfe"

    with pytest.raises(ValueError):
        tools.check_registry(_state([entry]), lambda commit: True, lambda commit, ref: True, show)


MALFORMED_REPORTS = [
    None,
    [],
    "report",
    {},
    {"checked_entries": True, "errors": [], "open_decision_requests": []},
    {"checked_entries": -1, "errors": [], "open_decision_requests": []},
    {"checked_entries": 1, "errors": "no", "open_decision_requests": []},
    {"checked_entries": 1, "errors": [("a",)], "open_decision_requests": []},
    {"checked_entries": 1, "errors": [("a", 1)], "open_decision_requests": []},
    {"checked_entries": 1, "errors": [], "open_decision_requests": "no"},
    {"checked_entries": 1, "errors": [], "open_decision_requests": [1]},
]


@pytest.mark.parametrize("report", MALFORMED_REPORTS)
def test_render_and_exit_reject_a_malformed_report(tools: Any, report: Any) -> None:
    with pytest.raises(ValueError):
        tools.render(report)
    with pytest.raises(ValueError):
        tools.exit_code(report)
