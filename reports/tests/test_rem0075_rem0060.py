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


# The cell scan, from row 279 of the inventory.

CELL_COLUMNS = (
    "file",
    "strict_decoding",
    "types_before_conversions",
    "finite_numbers",
    "runtime_errors",
)
REREAD = ("strict_decoding", "types_before_conversions", "finite_numbers")


def _source_cell_scan(
    record: dict[str, Any],
    collect_stdout: str,
    collect_exit: int,
) -> dict[str, Any]:
    """The loop of ``rem-0060/iter6/cell_scan.py``, transcribed."""
    sc = record["input_robustness_self_check"]
    cols = list(sc["columns"])
    errors: list[str] = []
    counts = {"PASS": 0, "FIXED": 0, "N/A": 0, "OTHER": 0}
    cited: set[str] = set()
    for i, row in enumerate(sc["table"], 1):
        for key in ("file", "function", "paths", "tests"):
            if not row.get(key):
                errors.append(f"row {i}: missing {key}")
        if not isinstance(row.get("reads_stored_data"), bool):
            errors.append(f"row {i}: reads_stored_data classification missing")
        checks = row.get("checks", {})
        if set(checks) != set(cols):
            errors.append(f"row {i}: columns {sorted(checks)} differ from {sorted(cols)}")
        for col, cell in checks.items():
            text = cell.strip()
            if text.startswith("N/A"):
                counts["N/A"] += 1
                reason = text[3:].lstrip(":- ").strip()
                if len(reason.split()) < 6 or not reason.rstrip(")").strip():
                    errors.append(f"row {i} {col}: N/A without a one-sentence reason")
                if col in REREAD and row.get("reads_stored_data"):
                    errors.append(f"row {i} {col}: N/A on a path that re-reads stored data")
            elif text.startswith("FIXED"):
                counts["FIXED"] += 1
                if not re.match(r"FIXED \([^)]{10,}", text):
                    errors.append(f"row {i} {col}: FIXED without the class of the defect")
            elif text.startswith("PASS"):
                counts["PASS"] += 1
                if (
                    col in REREAD
                    and row.get("reads_stored_data")
                    and not re.match(r"PASS \(.{10,}", text)
                ):
                    errors.append(
                        f"row {i} {col}: PASS on a re-reading path without the reason "
                        "or the line that checks the data"
                    )
            else:
                counts["OTHER"] += 1
                errors.append(f"row {i} {col}: cell does not start with PASS, FIXED or N/A")
        for t in row.get("tests", []):
            if "::" not in t:
                errors.append(f"row {i}: test cited without its function: {t}")
            else:
                cited.add(t)
    collected: set[str] = set()
    for line in collect_stdout.splitlines():
        if "::" in line:
            node = line.split("[")[0]
            node = (
                node
                if node.startswith(("ocor-runtime/", "reports/"))
                else "ocor-runtime/" + node
            )
            collected.add(node)
    for t in sorted(cited):
        if t not in collected:
            errors.append(f"cited test not collected: {t}")
    return {
        "rows": len(sc["table"]),
        "cells": sum(counts.values()),
        "counts": counts,
        "cited_tests": len(cited),
        "collected_cited": len(cited & collected),
        "collect_exit": collect_exit,
        "errors": errors,
    }


def _cell(
    row: int = 1,
    *,
    checks: dict[str, str] | None = None,
    reads: Any = False,
    tests: list[str] | None = None,
    **fields: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "file": f"module_{row}.py",
        "function": f"function_{row}",
        "paths": f"path_{row}",
        "tests": tests if tests is not None else ["reports/tests/test_x.py::test_one"],
        "reads_stored_data": reads,
        "checks": checks
        if checks is not None
        else {column: "PASS" for column in CELL_COLUMNS},
    }
    entry.update(fields)
    return entry


def _cell_record(*rows: dict[str, Any], columns: tuple[str, ...] = CELL_COLUMNS) -> dict[str, Any]:
    return {"input_robustness_self_check": {"columns": list(columns), "table": list(rows)}}


COLLECTED = "reports/tests/test_x.py::test_one\n"


def test_clean_cell_record_matches_the_source(tools: Any) -> None:
    record = _cell_record(_cell(1), _cell(2))
    assert tools.scan_cells(record, COLLECTED, 0) == _source_cell_scan(record, COLLECTED, 0)
    report = tools.scan_cells(record, COLLECTED, 0)
    assert report["rows"] == 2
    assert report["cells"] == 2 * len(CELL_COLUMNS)
    assert report["counts"] == {"PASS": 10, "FIXED": 0, "N/A": 0, "OTHER": 0}
    assert report["cited_tests"] == 1
    assert report["collected_cited"] == 1
    assert report["errors"] == []


@pytest.mark.parametrize("field", ["file", "function", "paths", "tests"])
def test_missing_cell_row_fields_are_reported(tools: Any, field: str) -> None:
    row = _cell()
    row[field] = [] if field == "tests" else ""
    record = _cell_record(row)
    report = tools.scan_cells(record, COLLECTED, 0)
    assert f"row 1: missing {field}" in report["errors"]


def test_cell_columns_must_match_the_declared_checks(tools: Any) -> None:
    record = _cell_record(_cell(checks={"file": "PASS"}))
    report = tools.scan_cells(record, COLLECTED, 0)
    assert any(error.startswith("row 1: columns") for error in report["errors"])


def test_reads_stored_data_must_be_classified(tools: Any) -> None:
    for value in (None, 0, 1, "yes"):
        row = _cell(reads=value)
        if value is None:
            del row["reads_stored_data"]
        record = _cell_record(row)
        report = tools.scan_cells(record, COLLECTED, 0)
        assert "row 1: reads_stored_data classification missing" in report["errors"]


@pytest.mark.parametrize(
    ("text", "accepted"),
    [
        ("N/A: nothing external is read in this path", True),
        ("N/A: one two three four five six", True),
        ("N/A: one two three four five", False),
        ("N/A )))", False),
        ("N/A : nothing external is read in this path", True),
    ],
)
def test_na_requires_a_one_sentence_reason(tools: Any, text: str, accepted: bool) -> None:
    record = _cell_record(_cell(checks={**dict.fromkeys(CELL_COLUMNS, "PASS"), "runtime_errors": text}))
    report = tools.scan_cells(record, COLLECTED, 0)
    message = "row 1 runtime_errors: N/A without a one-sentence reason"
    assert (message not in report["errors"]) is accepted


@pytest.mark.parametrize("column", REREAD)
def test_na_on_a_rereading_path_is_refused(tools: Any, column: str) -> None:
    checks = dict.fromkeys(CELL_COLUMNS, "PASS")
    checks[column] = "N/A: this path reads nothing external at all"
    record = _cell_record(_cell(checks=checks, reads=True))
    report = tools.scan_cells(record, COLLECTED, 0)
    assert f"row 1 {column}: N/A on a path that re-reads stored data" in report["errors"]
    not_stored = _cell_record(_cell(checks=checks, reads=False))
    assert (
        f"row 1 {column}: N/A on a path that re-reads stored data"
        not in tools.scan_cells(not_stored, COLLECTED, 0)["errors"]
    )


def test_na_on_a_non_rereading_column_is_not_checked(tools: Any) -> None:
    checks = dict.fromkeys(CELL_COLUMNS, "PASS (checked in validate_input)")
    checks["runtime_errors"] = "N/A: this path reads nothing external at all"
    report = tools.scan_cells(_cell_record(_cell(checks=checks, reads=True)), COLLECTED, 0)
    assert report["errors"] == []


@pytest.mark.parametrize(
    ("text", "accepted"),
    [
        ("FIXED (decoding class)", True),
        ("FIXED (short)", False),
        ("FIXED no parenthesis", False),
        ("FIXED (unclosed class", True),
    ],
)
def test_fixed_requires_the_class_of_the_defect(tools: Any, text: str, accepted: bool) -> None:
    checks = dict.fromkeys(CELL_COLUMNS, "PASS")
    checks["runtime_errors"] = text
    report = tools.scan_cells(_cell_record(_cell(checks=checks)), COLLECTED, 0)
    message = "row 1 runtime_errors: FIXED without the class of the defect"
    assert (message not in report["errors"]) is accepted


@pytest.mark.parametrize("column", REREAD)
def test_pass_on_a_rereading_path_requires_its_reason(tools: Any, column: str) -> None:
    reasoned = {name: "PASS (checked in validate_input)" for name in CELL_COLUMNS}
    checks = dict.fromkeys(CELL_COLUMNS, "PASS")
    checks[column] = "PASS"
    report = tools.scan_cells(_cell_record(_cell(checks=checks, reads=True)), COLLECTED, 0)
    assert (
        f"row 1 {column}: PASS on a re-reading path without the reason "
        "or the line that checks the data"
    ) in report["errors"]
    assert tools.scan_cells(_cell_record(_cell(checks=reasoned, reads=True)), COLLECTED, 0)[
        "errors"
    ] == []


def test_unknown_cell_prefix_is_other(tools: Any) -> None:
    checks = dict.fromkeys(CELL_COLUMNS, "PASS")
    checks["runtime_errors"] = "TODO"
    report = tools.scan_cells(_cell_record(_cell(checks=checks)), COLLECTED, 0)
    assert report["counts"]["OTHER"] == 1
    assert "row 1 runtime_errors: cell does not start with PASS, FIXED or N/A" in report["errors"]


def test_a_cell_prefix_is_matched_before_the_rest(tools: Any) -> None:
    checks = dict.fromkeys(CELL_COLUMNS, "PASS")
    checks["runtime_errors"] = "PASSING"
    report = tools.scan_cells(_cell_record(_cell(checks=checks)), COLLECTED, 0)
    assert report["counts"]["PASS"] == len(CELL_COLUMNS)


def test_cited_test_without_its_function_is_an_error(tools: Any) -> None:
    record = _cell_record(_cell(tests=["reports/tests/test_x.py"]))
    report = tools.scan_cells(record, COLLECTED, 0)
    assert "row 1: test cited without its function: reports/tests/test_x.py" in report["errors"]
    assert report["cited_tests"] == 0


def test_every_cited_test_must_be_collected(tools: Any) -> None:
    record = _cell_record(_cell(tests=["reports/tests/test_x.py::test_one", "reports/tests/test_y.py::test_two"]))
    report = tools.scan_cells(record, COLLECTED, 0)
    assert "cited test not collected: reports/tests/test_y.py::test_two" in report["errors"]
    assert report["cited_tests"] == 2
    assert report["collected_cited"] == 1


def test_collected_normalisation(tools: Any) -> None:
    stdout = (
        "ocor-runtime/tests/a.py::test_a[param]\n"
        "tests/b.py::test_b\n"
        "reports/tests/c.py::test_c\n"
        "noise without a node\n"
    )
    assert tools.normalise_collected(stdout) == {
        "ocor-runtime/tests/a.py::test_a",
        "ocor-runtime/tests/b.py::test_b",
        "reports/tests/c.py::test_c",
    }
    assert tools.normalise_collected("") == set()


def test_collect_exit_is_carried_into_the_report(tools: Any) -> None:
    for exit_status in (0, 1, 5):
        assert tools.scan_cells(_cell_record(), COLLECTED, exit_status)["collect_exit"] == exit_status


def test_cells_count_only_the_checks_cells(tools: Any) -> None:
    checks = {"file": "PASS", "runtime_errors": "N/A: nothing external is read here"}
    report = tools.scan_cells(_cell_record(_cell(checks=checks)), COLLECTED, 0)
    assert report["cells"] == 2
    assert report["counts"] == {"PASS": 1, "FIXED": 0, "N/A": 1, "OTHER": 0}


def test_cell_report_key_order_is_the_source_order(tools: Any) -> None:
    report = tools.scan_cells(_cell_record(_cell()), COLLECTED, 0)
    assert list(report) == [
        "rows",
        "cells",
        "counts",
        "cited_tests",
        "collected_cited",
        "collect_exit",
        "errors",
    ]
    assert list(report["counts"]) == ["PASS", "FIXED", "N/A", "OTHER"]


def test_render_cell_report_is_the_indented_json_with_a_newline(tools: Any) -> None:
    report = tools.scan_cells(_cell_record(_cell()), COLLECTED, 0)
    assert tools.render_cell_report(report) == json.dumps(report, indent=2) + "\n"


def test_cell_exit_code_is_one_only_with_errors(tools: Any) -> None:
    clean = tools.scan_cells(_cell_record(_cell()), COLLECTED, 0)
    dirty = tools.scan_cells(_cell_record(_cell(checks={})), COLLECTED, 0)
    assert tools.cell_exit_code(clean) == 0
    assert tools.cell_exit_code(dirty) == 1


def test_generated_cell_records_match_the_source(tools: Any) -> None:
    generator = random.Random(190081)
    prefixes = ("PASS", "PASS (checked at line 3)", "FIXED (decoding class)", "FIXED", "N/A: one two three four five six", "N/A: short", "OTHER")
    for _ in range(60):
        columns = generator.sample(CELL_COLUMNS, generator.randint(1, len(CELL_COLUMNS)))
        table = []
        for row in range(generator.randint(0, 4)):
            checks = {
                column: generator.choice(prefixes)
                for column in columns
                if generator.random() < 0.9
            }
            tests = [
                generator.choice(
                    ("reports/tests/test_x.py::test_one", "tests/test_y.py::test_two", "no_function")
                )
                for _ in range(generator.randint(0, 2))
            ]
            entry: dict[str, Any] = {"checks": checks, "tests": tests}
            if generator.random() < 0.9:
                entry["file"] = "module.py"
            if generator.random() < 0.9:
                entry["function"] = "function"
            if generator.random() < 0.9:
                entry["paths"] = "path"
            if generator.random() < 0.9:
                entry["reads_stored_data"] = generator.choice((True, False))
            table.append(entry)
        record = {"input_robustness_self_check": {"columns": columns, "table": table}}
        stdout = generator.choice(
            ("", COLLECTED, "tests/test_y.py::test_two[1]\nreports/tests/test_x.py::test_one\n")
        )
        exit_status = generator.choice((0, 1, 2))
        assert tools.scan_cells(record, stdout, exit_status) == _source_cell_scan(
            record, stdout, exit_status
        )


@pytest.mark.parametrize(
    "record",
    [
        {},
        {"input_robustness_self_check": {}},
        {"input_robustness_self_check": {"columns": [], "table": {}}},
        {"input_robustness_self_check": {"columns": [1], "table": []}},
        {"input_robustness_self_check": {"columns": [], "table": ["row"]}},
        {"input_robustness_self_check": {"columns": [], "table": [{"checks": []}]}},
        {"input_robustness_self_check": {"columns": [], "table": [{"checks": {"a": 1}}]}},
        {"input_robustness_self_check": {"columns": [], "table": [{"checks": {}, "tests": "x"}]}},
        {"input_robustness_self_check": {"columns": [], "table": [{"checks": {}, "tests": [1]}]}},
        "not a record",
    ],
)
def test_scan_cells_rejects_a_malformed_record(tools: Any, record: Any) -> None:
    with pytest.raises(ValueError):
        tools.scan_cells(record, "", 0)


@pytest.mark.parametrize("stdout", [None, 1, b"text", ["line"]])
def test_normalise_collected_rejects_malformed_input(tools: Any, stdout: Any) -> None:
    with pytest.raises(ValueError):
        tools.normalise_collected(stdout)


@pytest.mark.parametrize("exit_status", [None, True, False, "0", 1.0])
def test_scan_cells_rejects_a_malformed_collect_exit(tools: Any, exit_status: Any) -> None:
    with pytest.raises(ValueError):
        tools.scan_cells(_cell_record(), "", exit_status)


@pytest.mark.parametrize(
    "report",
    [
        None,
        {},
        {"rows": -1, "cells": 0, "counts": {}, "cited_tests": 0, "collected_cited": 0, "collect_exit": 0, "errors": []},
        {"rows": 0, "cells": 0, "counts": {"PASS": 0, "FIXED": 0, "N/A": 0}, "cited_tests": 0, "collected_cited": 0, "collect_exit": 0, "errors": []},
        {"rows": 0, "cells": 0, "counts": {"PASS": -1, "FIXED": 0, "N/A": 0, "OTHER": 0}, "cited_tests": 0, "collected_cited": 0, "collect_exit": 0, "errors": []},
        {"rows": 0, "cells": 0, "counts": {"PASS": 0, "FIXED": 0, "N/A": 0, "OTHER": 0}, "cited_tests": 0, "collected_cited": 0, "collect_exit": 0, "errors": [1]},
        {"rows": True, "cells": 0, "counts": {"PASS": 0, "FIXED": 0, "N/A": 0, "OTHER": 0}, "cited_tests": 0, "collected_cited": 0, "collect_exit": 0, "errors": []},
    ],
)
def test_render_and_cell_exit_reject_a_malformed_report(tools: Any, report: Any) -> None:
    with pytest.raises(ValueError):
        tools.render_cell_report(report)
    with pytest.raises(ValueError):
        tools.cell_exit_code(report)


# ---------------------------------------------------------------------------
# Coherence scan, row 280 of the inventory: ``rem-0060/iter6/coherence_scan.py``
# (RECORD-ROLES-COHERENCE-SCAN). The source loop is transcribed below with the
# Git commands and filesystem reads replaced by plain accessors.
# ---------------------------------------------------------------------------

ITALIAN = re.compile(
    r"\b(della|delle|degli|che|una|sono|nella|questo|questa|iterazione|decisione)\b"
)


def _source_coherence(
    rec: dict[str, Any],
    show: Any,
    read_file: Any,
    is_ancestor: Any,
    path_exists: Any,
) -> dict[str, Any]:
    """The loop of the source, transcribed; accessors replace git and Path."""
    errors: list[str] = []
    compared = 0
    keys = {"agent", "iterations", "model", "provider", "role"}
    idents: set[tuple[Any, Any, Any]] = set()
    for imp in rec.get("implementers", []):
        compared += 1
        if set(imp) != keys:
            errors.append(f"implementer keys {sorted(imp)} differ from {sorted(keys)}")
        idents.add((imp.get("agent"), imp.get("model"), imp.get("provider")))
    roles = rec.get("roles") or {}
    for imp in roles.get("implementers", []):
        compared += 1
        if (imp.get("agent"), imp.get("model"), imp.get("provider")) not in idents:
            errors.append(f"roles.implementers {imp} not in implementers")
    pr = rec.get("preventive_review") or {}
    if pr and roles.get("preventive_reviewer"):
        compared += 1
        a, b = pr.get("reviewer", {}), roles["preventive_reviewer"]
        for k in ("agent", "model", "provider"):
            if a.get(k) != b.get(k):
                errors.append(f"preventive reviewer {k}: {a.get(k)!r} vs roles {b.get(k)!r}")
        if pr.get("reserve_reviewer") != b.get("reserve_reviewer"):
            errors.append(
                "reserve flag of the preventive reviewer differs between preventive_review and roles"
            )
    for d in rec.get("decided_requests", []):
        for commit, digest in (
            (d["commit"], d["sha256"]),
            (d["disposition_commit"], d["disposition_sha256"]),
        ):
            compared += 1
            shown = show(commit, d["path"])
            if shown is None or hashlib.sha256(shown).hexdigest() != digest:
                errors.append(
                    f"{d['id']}: {d['path']} at {commit[:12]} does not have sha256 {digest[:12]}"
                )
            if len(commit) != 40 or len(digest) != 64:
                errors.append(f"{d['id']}: abbreviated commit or digest")
        compared += 1
        head = read_file(d["path"]) or b""
        if hashlib.sha256(head).hexdigest() != d["disposition_sha256"]:
            errors.append(
                f"{d['id']}: the file on the head is not byte-identical to the disposition commit"
            )
    commits = {
        k: v["commit"]
        for k, v in rec.get("tdd", {}).items()
        if isinstance(v, dict) and "commit" in v
    }
    sc = rec.get("input_robustness_self_check", {})
    for k in ("refactor",):
        if sc.get(k):
            commits[f"self_check.{k}"] = sc[k]
    for k in ("red", "green"):
        for i, c in enumerate(sc.get(k, [])):
            commits[f"self_check.{k}[{i}]"] = c
    for k, c in commits.items():
        compared += 1
        if not is_ancestor(c):
            errors.append(f"{k}: commit {c} not in the history of the head")
    for c in rec.get("requalifications_planned", {}).get("classification", []):
        compared += 1
        if not path_exists(c["latest_record"]):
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
            if ITALIAN.search(o) and "NCP-" not in o[:0]:
                errors.append(f"{path}: free text not in the language of the record: {o[:80]!r}")

    walk(
        {k: v for k, v in rec.items() if k not in ("acceptance_criteria_results",)},
        "record",
    )
    return {"fields_compared": compared, "errors": errors}


REQUEST_2 = "reports/development/decision_requests/Y.md"
HEAD_COMMIT = "c" * 40


def _coherence_record() -> dict[str, Any]:
    content = b"request\n"
    return {
        "implementers": [
            {
                "agent": "OpenCode",
                "iterations": "1-2",
                "model": "subq-savant-1.4-free",
                "provider": "Subquadratic",
                "role": "implementer",
            }
        ],
        "roles": {
            "implementers": [
                {"agent": "OpenCode", "model": "subq-savant-1.4-free", "provider": "Subquadratic"}
            ],
            "preventive_reviewer": {
                "agent": "Antigravity",
                "model": "gemini-4-carbon-high",
                "provider": "Google",
                "reserve_reviewer": False,
            },
        },
        "preventive_review": {
            "reviewer": {
                "agent": "Antigravity",
                "model": "gemini-4-carbon-high",
                "provider": "Google",
            },
            "reserve_reviewer": False,
        },
        "decided_requests": [
            {
                "id": "REQ-1",
                "path": REQUEST,
                "commit": COMMIT,
                "sha256": hashlib.sha256(content).hexdigest(),
                "disposition_commit": OTHER_COMMIT,
                "disposition_sha256": hashlib.sha256(content).hexdigest(),
            }
        ],
        "tdd": {"red": {"commit": COMMIT}, "green": {"commit": OTHER_COMMIT}},
        "input_robustness_self_check": {
            "red": [COMMIT],
            "green": [OTHER_COMMIT],
            "refactor": HEAD_COMMIT,
        },
        "requalifications_planned": {
            "classification": [
                {"task_id": "OCOR-DEV-0005", "latest_record": "reports/evidence/G0/x.json"}
            ]
        },
        "summary": "All checks passed.",
    }


def _coherence_accessors(
    blobs: dict[str, bytes] | None = None,
    ancestry: set[str] | None = None,
    existing: set[str] | None = None,
) -> tuple[Any, Any, Any, Any]:
    contents = blobs if blobs is not None else {REQUEST: b"request\n"}
    known = ancestry if ancestry is not None else {COMMIT, OTHER_COMMIT, HEAD_COMMIT}
    paths = existing if existing is not None else {"reports/evidence/G0/x.json"}
    def show(commit: str, path: str) -> bytes | None:
        return contents.get(path) if commit in known else None

    def read_file(path: str) -> bytes | None:
        return contents.get(path)

    def is_ancestor(commit: str) -> bool:
        return commit in known

    def path_exists(path: str) -> bool:
        return path in paths

    return show, read_file, is_ancestor, path_exists


def test_coherence_clean_record_has_no_error(tools: Any) -> None:
    record = _coherence_record()
    report = tools.scan_coherence(record, *_coherence_accessors())
    assert report == _source_coherence(record, *_coherence_accessors())
    assert report["errors"] == []
    assert tools.coherence_exit_code(report) == 0


def test_coherence_record_requires_exact_implementer_keys(tools: Any) -> None:
    record = _coherence_record()
    record["implementers"][0]["vendor"] = "Subquadratic"
    errors, identities = tools.implementer_errors(record)
    assert errors == ["implementer keys ['agent', 'iterations', 'model', 'provider', 'role', 'vendor'] "
                      "differ from ['agent', 'iterations', 'model', 'provider', 'role']"]
    assert identities == {("OpenCode", "subq-savant-1.4-free", "Subquadratic")}


def test_roles_implementers_must_be_declared(tools: Any) -> None:
    record = _coherence_record()
    record["roles"]["implementers"][0]["model"] = "other"
    assert tools.roles_implementer_errors(record, {("OpenCode", "subq-savant-1.4-free", "Subquadratic")}) == [
        "roles.implementers {'agent': 'OpenCode', 'model': 'other', 'provider': 'Subquadratic'} "
        "not in implementers"
    ]


@pytest.mark.parametrize(
    ("review", "roles", "expected"),
    [
        ({}, {}, []),
        ({"reviewer": {}}, {}, []),
        (
            {"reviewer": {"agent": "A", "model": "m", "provider": "P"}},
            {"preventive_reviewer": {"agent": "A", "model": "m", "provider": "P", "reserve_reviewer": False}},
            ["reserve flag of the preventive reviewer differs between preventive_review and roles"],
        ),
        (
            {"reviewer": {"agent": "A", "model": "m2", "provider": "P"}, "reserve_reviewer": False},
            {"preventive_reviewer": {"agent": "A", "model": "m", "provider": "P", "reserve_reviewer": False}},
            ["preventive reviewer model: 'm2' vs roles 'm'"],
        ),
        (
            {"reviewer": {"agent": "A", "model": "m", "provider": "P"}, "reserve_reviewer": True},
            {"preventive_reviewer": {"agent": "A", "model": "m", "provider": "P", "reserve_reviewer": False}},
            ["reserve flag of the preventive reviewer differs between preventive_review and roles"],
        ),
    ],
)
def test_preventive_reviewer_must_match_roles(
    tools: Any, review: Any, roles: Any, expected: list[str]
) -> None:
    assert tools.preventive_review_errors(review, roles) == expected


def test_decided_request_commit_and_digest(tools: Any) -> None:
    record = _coherence_record()
    request = record["decided_requests"][0]
    show, read_file, _, _ = _coherence_accessors()
    assert tools.decided_request_errors(request, show, read_file) == []
    request["sha256"] = "0" * 64
    assert tools.decided_request_errors(request, show, read_file) == [
        f"REQ-1: {REQUEST} at {'a' * 12} does not have sha256 {'0' * 12}"
    ]
    request["commit"] = "abc"
    request["sha256"] = hashlib.sha256(b"request\n").hexdigest()
    errors = tools.decided_request_errors(request, show, read_file)
    assert "REQ-1: abbreviated commit or digest" in errors
    def missing(commit: str, path: str) -> None:
        return None

    assert len(tools.decided_request_errors(request, missing, read_file)) == 3

    def head(path: str) -> bytes:
        return b"other"

    fresh = _coherence_record()["decided_requests"][0]
    assert tools.decided_request_errors(fresh, show, head) == [
        "REQ-1: the file on the head is not byte-identical to the disposition commit"
    ]


def test_history_commits_must_be_ancestors(tools: Any) -> None:
    record = _coherence_record()
    assert tools.history_commit_errors(record, lambda c: True) == []
    errors = tools.history_commit_errors(record, lambda c: c != OTHER_COMMIT)
    assert errors == [
        f"green: commit {OTHER_COMMIT} not in the history of the head",
        f"self_check.green[0]: commit {OTHER_COMMIT} not in the history of the head",
    ]


def test_requalification_latest_record_must_exist(tools: Any) -> None:
    record = _coherence_record()
    assert tools.requalification_missing_errors(record, lambda p: True) == []
    assert tools.requalification_missing_errors(record, lambda p: False) == [
        "OCOR-DEV-0005: latest record reports/evidence/G0/x.json missing"
    ]


def test_language_of_free_texts(tools: Any) -> None:
    errors, compared = tools.language_errors({"field": "Questo record descrive la decisione."})
    assert compared == 1
    assert errors == [
        "record.field: free text not in the language of the record: "
        "'Questo record descrive la decisione.'"
    ]
    assert tools.language_errors({"field": "OneTwo"}) == ([], 0)
    assert tools.language_errors({"field": "Single"}) == ([], 0)
    assert tools.language_errors({"nested": [{"ok": "A clean English sentence."}]}) == ([], 1)


def test_acceptance_results_are_not_scanned_for_language(tools: Any) -> None:
    record = _coherence_record()
    record["acceptance_criteria_results"] = [{"note": "Questo resta fuori dalla scansione."}]
    show, read_file, is_ancestor, path_exists = _coherence_accessors()
    assert tools.scan_coherence(record, show, read_file, is_ancestor, path_exists) == _source_coherence(
        record, show, read_file, is_ancestor, path_exists
    )
    record["summary"] = "questo invece si scansiona."
    report = tools.scan_coherence(record, show, read_file, is_ancestor, path_exists)
    assert any("record.summary" in error for error in report["errors"])
    assert tools.coherence_exit_code(report) == 1


def test_generated_coherence_records_match_the_source(tools: Any) -> None:
    generator = random.Random(190082)
    mutations = [
        lambda r: r["implementers"][0].pop("role"),
        lambda r: r["implementers"][0].update(vendor="x"),
        lambda r: r["roles"]["implementers"][0].update(model="other"),
        lambda r: (r.get("preventive_review") or {}).get("reviewer", {}).update(model="other"),
        lambda r: (r.get("preventive_review") or {}).update(reserve_reviewer=True),
        lambda r: r.pop("preventive_review"),
        lambda r: r["decided_requests"][0].update(commit="abc"),
        lambda r: r["decided_requests"][0].update(sha256="0" * 64),
        lambda r: r["tdd"].update(extra={"commit": HEAD_COMMIT}),
        lambda r: r["input_robustness_self_check"]["red"].append(HEAD_COMMIT),
        lambda r: r["requalifications_planned"]["classification"].append(
            {"task_id": "T", "latest_record": "missing.json"}
        ),
        lambda r: r.update(summary="Questo record contiene una frase italiana."),
    ]
    for _ in range(60):
        record = _coherence_record()
        for mutate in generator.sample(mutations, generator.randint(0, 4)):
            mutate(record)
        blobs = {REQUEST: b"request\n", REQUEST_2: b"other\n"}
        show, read_file, is_ancestor, path_exists = _coherence_accessors(
            blobs=blobs,
            ancestry={COMMIT, HEAD_COMMIT},
            existing={"reports/evidence/G0/x.json"},
        )
        assert tools.scan_coherence(
            record, show, read_file, is_ancestor, path_exists
        ) == _source_coherence(record, show, read_file, is_ancestor, path_exists)


@pytest.mark.parametrize(
    "record",
    [
        "not a record",
        {"implementers": "x"},
        {"implementers": [1]},
        {"roles": "x"},
        {"roles": {"implementers": [1]}},
        {"tdd": []},
        {"input_robustness_self_check": {"red": "x"}},
        {"decided_requests": [{}]},
        {"requalifications_planned": {"classification": [{}]}},
    ],
)
def test_scan_coherence_rejects_a_malformed_record(tools: Any, record: Any) -> None:
    show, read_file, is_ancestor, path_exists = _coherence_accessors()
    with pytest.raises(ValueError):
        tools.scan_coherence(record, show, read_file, is_ancestor, path_exists)


@pytest.mark.parametrize(
    "report",
    [
        None,
        {},
        {"fields_compared": -1, "errors": []},
        {"fields_compared": True, "errors": []},
        {"fields_compared": 0, "errors": [1]},
        {"fields_compared": 0, "errors": [], "extra": 0},
    ],
)
def test_coherence_exit_rejects_a_malformed_report(tools: Any, report: Any) -> None:
    with pytest.raises(ValueError):
        tools.coherence_exit_code(report)


def test_coherence_exit_code_is_one_only_with_errors(tools: Any) -> None:
    assert tools.coherence_exit_code({"fields_compared": 0, "errors": []}) == 0
    assert tools.coherence_exit_code({"fields_compared": 1, "errors": ["x"]}) == 1
