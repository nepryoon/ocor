#!/usr/bin/env python3
"""RED tests for the OCOR-DEV-REM-0068 current-evidence-head gate.

The reference selector in this module is the oracle. It uses the Python standard
library only and does not import production code. The production subject is
``scripts/validate_current_evidence_head.py``, which this RED commit does not add.
Tests that invoke it fail while the script is absent. Cell count is 3 entries by
17 classes (51). No cell outcome is a silent skip. OCOR-DEV-REM-0068-REDESIGN
(2026-11-28) option 1 adds 18 cells. OCOR-DEV-REM-0068-REDESIGN-NO-GO
(2026-11-28) option 1 compares this oracle with production on all 69 declared
cells, on the forms of the two previous verdicts, and on the six blocking
findings, including the paths E3 actually reads. The oracle stays on the
standard library and does not import production.
OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28) option 1 keeps those tests and
limits ``_e3_reads`` to the requested manifest and the members it lists.
OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST-REFORMULATION (2026-11-29) option 1
moves cell (17, E3) to ``UNREADABLE_JSON`` on ``UNSCOPED``: an unreadable or
absent manifest opens no directory JSON.
OCOR-DEV-REM-0068-VERIFICATION-NO-GO (2026-11-29) option 1 is the RED for
VF-001 through VF-008 of verdict OCOR-DEV-REM-0068-0f436d27ecb2-0. The one
green expectation rewritten before any edit of the production script is
``VERIFICATION_NO_GO_GREEN_EXPECTATIONS_REWRITTEN``. VF-009 is not a source test.
OCOR-DEV-REM-0068-REPAIR1-NO-GO (2026-11-30) option 1 is the RED for VF-001,
VF-002, and VF-003 of verdict OCOR-DEV-REM-0068-c48294df6100-1. No green test
expects PASS on a behaviour those findings already forbid, so
``REPAIR1_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty and no green expectation
is rewritten. The production script is not edited in this commit.
The preventive review OCOR-DEV-REM-0068-a09cfc7222a5-pre left the same class
open. ``Repair1PrereviewTests`` is the RED for findings P1 and P2. It does not
rewrite a green expectation. P5 keeps the three acquisitions the option requires.
OCOR-DEV-REM-0068-CYCLE2-NO-GO (2026-11-30) option 1 is the RED for VF-001,
VF-002, and VF-003 of verdict OCOR-DEV-REM-0068-b1919254fb6d-2. No green test
expects PASS on a behaviour those findings already forbid, so
``CYCLE2_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty and no green expectation
is rewritten. The production script is not edited in this commit. VF-004 is not
a source test.
The preventive review OCOR-DEV-REM-0068-8bd400a50032-pre left the same class
open. ``Cycle2PrereviewRepairTests`` is the RED for findings P1, P2, and P4.
It does not rewrite a green expectation. Sixteen cells of
``Repair1PrereviewTests.test_repeated_node_is_not_less_severe_than_its_own_path``
stay: realigning them needs a decision this option does not contain.
OCOR-DEV-REM-0068-CYCLE3-NO-GO (2026-11-30) option 1 is the RED for VF-001,
VF-002, and VF-003 of verdict OCOR-DEV-REM-0068-1d1c987122cb-3. No green test
expects PASS on a behaviour those findings already forbid, so
``CYCLE3_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty and no green expectation
is rewritten. The production script is not edited in this commit. VF-004 is not
a source test. The sixteen cells stay.
OCOR-DEV-REM-0068-CYCLE4-NO-GO-REFORMULATION (2026-12-01) option 1 is the RED
for VF-001, VF-002, and VF-003 of verdict OCOR-DEV-REM-0068-450ea022100f-4.
No green test expects PASS on a behaviour those findings already forbid, so
``CYCLE4_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty and no green expectation
is rewritten. The production script is not edited in this commit. The sixteen
cells stay.
CICLO-REM-0068 (2026-11-30) assigned cycle 1 adds ``AssignedCycle1ClassTests``:
generated products and properties for the class members the cycle-4 RED leaves
open on E2, on E3 and on the shared acquisition. No green expectation is
rewritten, so ``ASSIGNED_CYCLE1_GREEN_EXPECTATIONS_REWRITTEN`` is empty. The
production script is not edited in this commit. The E1 role of a node
presented only as a manifest is the open request
OCOR-DEV-REM-0068-E1-MANIFEST-ROLE and is not a subject of those tests.
The preventive review OCOR-DEV-REM-0068-8671263facba-pre of that cycle returned
twelve blocking findings. ``AssignedCycle1PrereviewTests`` is the RED for the
ones that do not depend on a reading of the norm. No green expectation of an
earlier cycle is rewritten, so
``ASSIGNED_CYCLE1_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN`` is empty. The
reference selector iterates the completed tasks, rejects a number that decodes
to a non-finite float, and admits a manifest against the files of its own
directory. The production script is not edited in this commit. The code E1
gives to an unlisted JSON name whose body is unreadable is the open request
OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE and is not a subject of those tests.
OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE (2026-12-01) option 1 decides that
point: on E1 class 16 is decided by the name, as on E3, and an unreadable body
adds class 17. Cell (17, E1) moves from ``UNREADABLE_JSON`` on the task to
``MANIFEST_UNLISTED`` and ``UNREADABLE_JSON`` on the task. The four green
expectations that option names are rewritten and listed in
``E1_UNLISTED_UNREADABLE_GREEN_EXPECTATIONS_REWRITTEN`` before any edit of the
production script on that point. ``E1UnlistedUnreadableTests`` is the RED.
The preventive review OCOR-DEV-REM-0068-1dc956b71ccd-pre of assigned cycle 2
returned six blocking findings on the script that cycle had left unchanged.
``AssignedCycle2PrereviewTests`` is the RED for the five that do not depend on
a decision. No green expectation of an earlier cycle is rewritten, so
``ASSIGNED_CYCLE2_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN`` is empty. The
reference selector judges every pair of the reconciles map: a pair that
designates no listed record is ``RECONCILIATION_UNLISTED``. The production
script is not edited in this commit. What E1 admits when the state cannot name
the completed set is the open request OCOR-DEV-REM-0068-E1-UNREADABLE-STATE and
is not a subject of those tests.
OCOR-DEV-REM-0068-E1-UNREADABLE-STATE (2026-12-01) option 1 decides that
point: on E1 the manifest admission does not depend on the state. With an
absent or malformed completed set E1 is ``UNREADABLE_JSON`` on ``UNSCOPED``,
validates no head, and still runs its whole manifest admission. The one green
expectation that option names is rewritten and listed in
``E1_UNREADABLE_STATE_GREEN_EXPECTATIONS_REWRITTEN`` before any edit of the
production script on that point. ``E1UnreadableStateTests`` is the RED.

Contract: reports/assurance/OCOR-DEV-REM-0068-RCCAD/README.md, including
OCOR-DEV-REM-0068-PIN-INVENTORY (2026-11-27).
"""

from __future__ import annotations

import ast
import hashlib
import itertools
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_current_evidence_head.py"
TASK = "OCOR-DEV-0099"
GATE = "G0"
CREATED = "2026-11-27T00:00:00Z"

# Listed before any edit of scripts/validate_current_evidence_head.py.
# The only green test that expected PASS on a behaviour VF-001–VF-008 forbid.
VERIFICATION_NO_GO_GREEN_EXPECTATIONS_REWRITTEN = (
    "RedesignOption1Tests.test_select_graph_presents_a_non_bytes_raw_as_unreadable",
)

# Listed before any edit of scripts/validate_current_evidence_head.py.
# No green test expects PASS on the behaviour VF-001, VF-002, or VF-003 forbid.
REPAIR1_NO_GO_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# Listed before any edit of scripts/validate_current_evidence_head.py for the
# further cycle of verdict OCOR-DEV-REM-0068-b1919254fb6d-2. No green expectation
# is rewritten.
CYCLE2_NO_GO_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# Listed before any edit of scripts/validate_current_evidence_head.py for the
# further cycle of verdict OCOR-DEV-REM-0068-1d1c987122cb-3. No green expectation
# is rewritten.
CYCLE3_NO_GO_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# Listed before any edit of scripts/validate_current_evidence_head.py for the
# further cycle of verdict OCOR-DEV-REM-0068-450ea022100f-4. No green expectation
# is rewritten.
CYCLE4_NO_GO_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# Listed before any edit of scripts/validate_current_evidence_head.py.
# OCOR-DEV-REM-0068-E1-MANIFEST-ROLE option 1: a node presented only as a
# manifest is a manifest on E1, whatever its file name is. The one green
# expectation that fixed ``RECONCILIATION_ABSENT`` for a valid record and a
# manifest of an arbitrary name that lists it is rewritten to ``PASS``.
E1_MANIFEST_ROLE_GREEN_EXPECTATIONS_REWRITTEN = (
    "Cycle3PrereviewClassTests.test_manifest_on_any_path_does_not_change_e2",
)

# Listed before any edit of scripts/validate_current_evidence_head.py in assigned
# cycle 1 of CICLO-REM-0068 (2026-11-30). No green expectation is rewritten by
# ``AssignedCycle1ClassTests``. The E1 role of a node presented only as a
# manifest is the open request OCOR-DEV-REM-0068-E1-MANIFEST-ROLE: its fixtures
# are not touched here.
ASSIGNED_CYCLE1_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# Listed before any edit of scripts/validate_current_evidence_head.py after the
# preventive review OCOR-DEV-REM-0068-8671263facba-pre of assigned cycle 1.
# No green expectation of an earlier cycle is rewritten by
# ``AssignedCycle1PrereviewTests``.
ASSIGNED_CYCLE1_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# One product written in this same cycle is tightened, not loosened. A node
# presented as a manifest and listed by another manifest is read as a manifest,
# so a record-shaped body there is ``UNREADABLE_JSON`` and no longer ``PASS``.
# Three cells of that product. The source is the sentence of
# OCOR-DEV-REM-0068-E1-MANIFEST-ROLE option 1: such a node is not an evidence
# record on E1, E2, and E3.
ASSIGNED_CYCLE1_PREREVIEW_OWN_CYCLE_EXPECTATIONS_TIGHTENED = (
    "AssignedCycle1ClassTests.test_e3_presence_and_member_reading_match_the_model",
)

# OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE (2026-12-01), adopted option.
E1_UNLISTED_UNREADABLE_OPTION = 1

# Listed before any edit of scripts/validate_current_evidence_head.py on this
# point. Option 1: on E1 class 16 is decided by the name, as on E3, and an
# unreadable body adds class 17. The four green expectations that fixed
# ``UNREADABLE_JSON`` alone for an unlisted name whose body is unreadable move
# to ``MANIFEST_UNLISTED`` and ``UNREADABLE_JSON``, with the same task. The
# tests keep their names. The declared cell count stays 69.
E1_UNLISTED_UNREADABLE_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = (
    "E3UnreadableManifestReformulationTests.test_cell_17_e1_stays_unreadable_json_on_the_task",
    "OracleTests.test_nan_and_lone_surrogate_are_unreadable",
    "ClosureOption1Tests.test_lone_surrogate_task_id_stays_out_of_the_emitted_json",
    "RedesignOption1Tests.test_select_graph_presents_a_non_bytes_raw_as_unreadable",
)

# Listed before any edit of scripts/validate_current_evidence_head.py after the
# preventive review OCOR-DEV-REM-0068-1dc956b71ccd-pre of assigned cycle 2.
# No green expectation of an earlier cycle is rewritten by
# ``AssignedCycle2PrereviewTests``.
ASSIGNED_CYCLE2_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = ()

# One mutation probe of assigned cycle 1 names three lines of the script. The
# middle one was the guard for a marker record, which the script no longer
# builds. The probe keeps its property and follows the new text.
ASSIGNED_CYCLE2_PREREVIEW_PROBE_ANCHORS_REALIGNED = (
    "E1UnlistedUnreadableTests.test_rule_of_the_decided_option_is_observable",
)

# The reference selector now judges every pair of the reconciles map. In the
# third world of this cycle-0 repair test an arc walks a pair to an unlisted
# identity: the reference outcome, and production, gain
# ``RECONCILIATION_UNLISTED`` beside ``SUPERSEDES_UNRESOLVED``. The assertions
# written in the test stay as they are and still hold.
ASSIGNED_CYCLE2_PREREVIEW_REFERENCE_OUTCOMES_EXTENDED = (
    "RepairCycle1Tests.test_alias_must_name_a_listed_distinct_record",
)

# OCOR-DEV-REM-0068-E1-UNREADABLE-STATE (2026-12-01), adopted option.
E1_UNREADABLE_STATE_OPTION = 1

# Listed before any edit of scripts/validate_current_evidence_head.py on this
# point. Option 1: on E1 the manifest admission does not depend on the state.
# The one green expectation that fixed ``UNREADABLE_JSON`` alone on E1 for a
# completed set JSON cannot encode, one evidence record and no manifest moves
# to ``MANIFEST_UNLISTED`` and ``UNREADABLE_JSON``. The test keeps its name and
# its assertions on the status, the heads and E2. The declared cell count
# stays 69.
E1_UNREADABLE_STATE_GREEN_EXPECTATIONS_REWRITTEN: tuple[str, ...] = (
    "RedesignOption1Tests.test_select_graph_refuses_a_non_json_completed_set",
)

# Cells of Repair1PrereviewTests.test_repeated_node_is_not_less_severe_than_its_own_path
# that keep an E3 stamp for a collision on the exact reconciliation path.
# Pairs are reconciliation/record and reconciliation/manifest. Bodies are
# valid, truncated, non-utf8, and depth-12, in both orders. Sixteen cells.
# A collision that is only reconciliations, or a path outside evidence and
# outside that directory, is not one of these cells.
CYCLE2_PREREVIEW_FIXED_RECON_CELLS: tuple[str, ...] = tuple(
    f"{pair}/{body}/{order}"
    for pair in ("reconciliation/record", "reconciliation/manifest")
    for body in ("valid", "truncated", "non-utf8", "depth-12")
    for order in ("second-last", "second-first")
)

CODES = frozenset(
    {
        "NOT_CURRENT_HEAD",
        "RECONCILIATION_ABSENT",
        "SELF_SUPERSEDES",
        "TWO_SUCCESSORS",
        "MULTIPLE_HEADS",
        "SUPERSEDES_UNRESOLVED",
        "CYCLE",
        "RECONCILIATION_UNLISTED",
        "MANIFEST_FIELD",
        "MANIFEST_MISSING",
        "MANIFEST_UNLISTED",
        "UNREADABLE_JSON",
        "OUTSIDE_EVIDENCE",
        "AMBIGUOUS_IDENTITY",
    }
)
ENTRIES = ("E1", "E2", "E3")
MUTATION_CHECKS = (
    "SELF_SUPERSEDES",
    "TWO_SUCCESSORS",
    "MULTIPLE_HEADS",
    "CYCLE",
    "RECONCILIATION_ABSENT",
    "RECONCILIATION_UNLISTED",
    "SUPERSEDES_UNRESOLVED",
    "NOT_CURRENT_HEAD",
    "MANIFEST_FIELD",
    "MANIFEST_MISSING",
    "MANIFEST_UNLISTED",
    "UNREADABLE_JSON",
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lone_surrogate(value: str) -> bool:
    return any(0xD800 <= ord(char) <= 0xDFFF for char in value)


@dataclass(frozen=True)
class Record:
    path: str
    record_id: str | None = None
    supersedes: str | None = None
    commit: str | None = None
    unreadable: bool = False
    non_utf8: bool = False
    nan_literal: bool = False
    broken: bool = False
    literal: bytes | None = None


@dataclass(frozen=True)
class Reconciliation:
    task_id: str
    remaining_head: str
    supersedes: tuple[str, ...]
    reconciles: tuple[tuple[str, str], ...]
    selected_path: str
    embedded_task_id: str | None = None
    unreadable: bool = False
    under_evidence: bool = False
    missing: bool = False
    literal: bytes | None = None
    reject: bool = False


@dataclass(frozen=True)
class ManifestEntry:
    path: object
    task_id: object


@dataclass(frozen=True)
class Manifest:
    relative_path: str
    entries: tuple[ManifestEntry, ...]
    unreadable: bool = False
    literal: bytes | None = None
    reject: bool = False


@dataclass(frozen=True)
class World:
    completed: tuple[str, ...]
    records: tuple[Record, ...]
    reconciliations: tuple[Reconciliation, ...]
    manifests: tuple[Manifest, ...]
    state_bytes: bytes | None = None
    state_unreadable: bool = False
    state_missing: bool = False


@dataclass(frozen=True)
class Finding:
    task_id: str
    code: str
    entry: str


@dataclass(frozen=True)
class Outcome:
    status: str
    findings: tuple[Finding, ...]
    validated_heads: tuple[tuple[str, str], ...]


def _record_payload(record: Record) -> dict[str, object]:
    payload: dict[str, object] = {"created_at": CREATED, "task_id": TASK}
    if record.commit is not None:
        payload["commit"] = record.commit
    if record.record_id is not None:
        payload["record_id"] = record.record_id
    if record.supersedes is not None:
        payload["supersedes"] = record.supersedes
    return payload


def record_bytes(record: Record) -> bytes:
    if record.literal is not None:
        return record.literal
    if record.non_utf8:
        return b"\xff\xfe not utf-8"
    if record.nan_literal:
        return b'{"task_id": "OCOR-DEV-0099", "score": NaN}\n'
    if record.unreadable:
        return b"{\n"
    return (json.dumps(_record_payload(record), indent=2, sort_keys=True) + "\n").encode("utf-8")


def _rejected(record: Record) -> bool:
    return record.unreadable or record.non_utf8 or record.nan_literal or record.broken


def _path(name: str) -> str:
    return f"reports/evidence/{GATE}/{name}"


def _manifest_for(names: Sequence[str], extra: tuple[ManifestEntry, ...] = ()) -> Manifest:
    entries = tuple(ManifestEntry(name, TASK) for name in names) + extra
    return Manifest(f"reports/evidence/{GATE}/MANIFEST.json", entries)


def _listed_names(records: Sequence[Record]) -> tuple[str, ...]:
    return tuple(Path(record.path).name for record in records if not _rejected(record))


def _world(
    records: Sequence[Record],
    reconciliations: Sequence[Reconciliation] = (),
    manifest: Manifest | None = None,
) -> World:
    chosen = manifest if manifest is not None else _manifest_for(_listed_names(records))
    return World((TASK,), tuple(records), tuple(reconciliations), (chosen,))


def _historical(value: str, records: Sequence[Record]) -> bool:
    if any(value == record.path for record in records):
        return True
    if "@sha256:" in value:
        return True
    return len(value) == 40 and all(char in "0123456789abcdef" for char in value)


def _referenced(value: str, record: Record) -> bool:
    """True when a historical supersedes string names this listed record."""
    if value == record.path:
        return True
    if value == f"{record.path}@sha256:{_sha256(record_bytes(record))}":
        return True
    return record.commit is not None and value == record.commit


def _text_fields(record: Record, task_id: str = TASK) -> tuple[str, ...]:
    values = [record.path, task_id]
    for value in (record.record_id, record.supersedes, record.commit):
        if isinstance(value, str):
            values.append(value)
    return tuple(values)


_REFERENCE_BLOB = "reports/evidence/G4/OCOR-DEV-0049.json"
_REFERENCE_DIGEST = "c2355d6d25714fb21b03f473c330d997e3ba4749bfc123ae490c4938c6c2683f"
# The one published long historical key. A long-form alias counts only when the
# whole key equals this string. The seal commit and the GO id are part of it.
REFERENCE_LONG_FORM = (
    f"{_REFERENCE_BLOB}@sha256:{_REFERENCE_DIGEST} "
    "(sigillato in df444af855e884d7783612b302e008b90105fe13, "
    "GO OCOR-DEV-0049-b14e4bf; nessun record_id)"
)


def _long_prefix(key: str) -> str | None:
    """Prefix of the one authorized long historical key, or None.

    The long form identifies the reference record only when ``key`` equals
    ``REFERENCE_LONG_FORM`` for its whole length. An altered seal commit or an
    altered GO id is not that key. The short digest key has no trailing space.
    """
    if key != REFERENCE_LONG_FORM:
        return None
    head, space, _tail = key.partition(" ")
    if not space:
        return None
    return f"{head} "


def _historical_keys(record: Record) -> list[str]:
    keys = [record.path, f"{record.path}@sha256:{_sha256(record_bytes(record))}"]
    if record.commit is not None:
        keys.append(record.commit)
    return keys


def _ambiguous_keys(readable: Sequence[Record], reconciles: Mapping[str, str]) -> set[str]:
    """Historical keys that more than one record without ``record_id`` receives."""
    receivers: dict[str, set[str]] = {}
    for record in readable:
        if isinstance(record.record_id, str) and record.record_id:
            continue
        for key in _historical_keys(record):
            mapped = reconciles.get(key)
            if isinstance(mapped, str) and mapped:
                receivers.setdefault(key, set()).add(record.path)
    for key, mapped in reconciles.items():
        prefix = _long_prefix(key)
        if prefix is None or not isinstance(mapped, str) or not mapped:
            continue
        for record in readable:
            if isinstance(record.record_id, str) and record.record_id:
                continue
            if f"{record.path}@sha256:{_sha256(record_bytes(record))} " == prefix:
                receivers.setdefault(key, set()).add(record.path)
    return {key for key, paths in receivers.items() if len(paths) > 1}


def _canonical(record: Record, reconciles: Mapping[str, str], ambiguous: set[str] | None = None) -> str | None:
    if isinstance(record.record_id, str) and record.record_id:
        return record.record_id
    blocked = ambiguous or set()
    for key in _historical_keys(record):
        if key in blocked:
            continue
        mapped = reconciles.get(key)
        if isinstance(mapped, str) and mapped:
            return mapped
    prefix = f"{record.path}@sha256:{_sha256(record_bytes(record))} "
    for key, mapped in reconciles.items():
        if key in blocked or _long_prefix(key) != prefix or not isinstance(mapped, str) or not mapped:
            continue
        return mapped
    return None


def _is_evidence_path(relative: str) -> bool:
    """A descendant of ``reports/evidence``. ``reports/evidence-archive`` is outside."""
    parts = PurePosixPath(relative).parts
    return len(parts) >= 3 and parts[0] == "reports" and parts[1] == "evidence"


def _container_depth(raw: bytes) -> int:
    """Container nesting. Strings do not count. A document past 11 is unreadable."""
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        return 0
    maximum = 0
    depth = 0
    in_string = False
    escape = False
    for char in text:
        if in_string:
            if escape:
                escape = False
                continue
            if char == "\\":
                escape = True
                continue
            if char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if char in "{[":
            depth += 1
            if depth > maximum:
                maximum = depth
            continue
        if char in "}]" and depth:
            depth -= 1
    return maximum


def _finite_document(raw: bytes) -> bool:
    """True when no number of the document decodes to a non-finite float.

    ``1e9999`` is valid JSON text. ``json.loads`` returns an infinite float for
    it. The walk uses an explicit stack. A document that does not parse has no
    number to judge here.
    """
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return True
    stack: list[object] = [data]
    while stack:
        current = stack.pop()
        if isinstance(current, float) and not math.isfinite(current):
            return False
        if isinstance(current, dict):
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)
    return True


def _root_task(raw: bytes) -> str | None:
    """Task named at the root of a document the depth limit still rejects."""
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    task = data.get("task_id")
    if isinstance(task, str) and task and not _lone_surrogate(task):
        return task
    return None


def _prepare(record: Record) -> tuple[Record, str]:
    """Identity fields carried only in literal bytes, and a depth rejection.

    Records built by the matrix keep their dataclass fields. A literal fills a
    field only when that field was left unset. Depth above 11, and a number
    that decodes to a non-finite float, stay unreadable and keep the root task
    name.
    """
    if record.literal is None or _rejected(record):
        return record, TASK
    raw = record.literal
    if _container_depth(raw) > 11 or not _finite_document(raw):
        rejected = Record(
            record.path,
            record.record_id,
            record.supersedes,
            record.commit,
            True,
            record.non_utf8,
            record.nan_literal,
            record.broken,
            record.literal,
        )
        return rejected, _root_task(raw) or TASK
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return record, TASK
    if not isinstance(data, dict):
        return record, TASK
    task_id = TASK
    task = data.get("task_id")
    if isinstance(task, str) and task and not _lone_surrogate(task):
        task_id = task
    record_id = record.record_id
    supersedes = record.supersedes
    commit = record.commit
    if record_id is None and isinstance(data.get("record_id"), str):
        record_id = data["record_id"] or None
    if supersedes is None and isinstance(data.get("supersedes"), str):
        supersedes = data["supersedes"]
    if commit is None and isinstance(data.get("commit"), str):
        commit = data["commit"] or None
    return (
        Record(
            record.path,
            record_id,
            supersedes,
            commit,
            record.unreadable,
            record.non_utf8,
            record.nan_literal,
            record.broken,
            record.literal,
        ),
        task_id,
    )


def _with_records(world: World, records: tuple[Record, ...]) -> World:
    return World(
        world.completed,
        records,
        world.reconciliations,
        world.manifests,
        world.state_bytes,
        world.state_unreadable,
        world.state_missing,
    )


def _e3_reads(world: World, manifest_path: str) -> frozenset[str]:
    """Paths E3 may open: the requested manifest and the members a readable manifest lists.

    An unreadable or absent manifest names no members, so E3 opens only that
    manifest. A JSON name the manifest does not list is not a read. A file of
    another gate is not a member of this manifest.
    """
    directory = str(Path(manifest_path).parent)
    reads = {manifest_path}
    manifest = next((item for item in world.manifests if item.relative_path == manifest_path), None)
    if manifest is None or manifest.unreadable:
        return frozenset(reads)
    for item in manifest.entries:
        if isinstance(item.path, str) and item.path:
            reads.add(str(Path(directory) / item.path))
    return frozenset(reads)


def _graph(world: World, entry: str, focus: str | None, task_id: str = TASK) -> Outcome:
    findings: set[Finding] = set()
    records = [record for record in world.records if record.path.startswith("reports/evidence/")]
    if focus is not None:
        named = [record for record in records if record.path == focus]
        if not named or _rejected(named[0]):
            findings.add(Finding(task_id, "UNREADABLE_JSON", entry))
            return Outcome("FAIL", tuple(sorted(findings, key=_finding_key)), ())
    for record in records:
        if _rejected(record) or any(_lone_surrogate(value) for value in _text_fields(record, task_id)):
            findings.add(Finding(task_id, "UNREADABLE_JSON", entry))
    readable = [record for record in records if not _rejected(record)]
    recon = next((item for item in world.reconciliations if item.task_id == task_id), None)
    recon_unusable = (
        recon is None
        or recon.missing
        or recon.unreadable
        or recon.reject
        or recon.under_evidence
        or bool(recon.embedded_task_id)
    )
    reconciles: dict[str, str] = {}
    if recon is not None and not recon_unusable:
        # A pair with an empty key or an empty value maps nothing.
        reconciles = {key: value for key, value in dict(recon.reconciles).items() if key and value}
        if not recon.selected_path or any(_lone_surrogate(value) for value in [recon.remaining_head, recon.selected_path, *recon.supersedes]):
            findings.add(Finding(task_id, "RECONCILIATION_ABSENT", entry))
            recon_unusable = True
    ambiguous = _ambiguous_keys(readable, reconciles) if reconciles else set()
    if ambiguous:
        findings.add(Finding(task_id, "AMBIGUOUS_IDENTITY", entry))
    identities = {record.path: _canonical(record, reconciles, ambiguous) for record in readable}
    # A repeated explicit record_id is ambiguous before any successor retires the pair.
    seen_record_ids: dict[str, str] = {}
    for record in readable:
        record_id = record.record_id
        if not isinstance(record_id, str) or not record_id:
            continue
        prior = seen_record_ids.get(record_id)
        if prior is not None and prior != record.path:
            findings.add(Finding(task_id, "AMBIGUOUS_IDENTITY", entry))
        else:
            seen_record_ids[record_id] = record.path
    # The same canonical identity on two listed records is ambiguous, including
    # when the reconciles map assigned it. Alias keys of one record stay one identity.
    seen_canonical: dict[str, str] = {}
    for record in readable:
        identity = identities.get(record.path)
        if not isinstance(identity, str) or not identity:
            continue
        prior_path = seen_canonical.get(identity)
        if prior_path is not None and prior_path != record.path:
            findings.add(Finding(task_id, "AMBIGUOUS_IDENTITY", entry))
        else:
            seen_canonical[identity] = record.path
    listed_ids = {value for value in identities.values() if value}
    needs_recon = any(identities[record.path] is None for record in readable)
    resolved: dict[str, str | None] = {}
    for record in readable:
        raw = record.supersedes
        if raw is None:
            resolved[record.path] = None
            continue
        if _lone_surrogate(raw):
            continue
        identity = identities[record.path]
        mapped = reconciles.get(raw)
        mapped_listed = isinstance(mapped, str) and bool(mapped) and mapped in listed_ids
        if identity is not None and raw == identity:
            resolved[record.path] = raw
            findings.add(Finding(task_id, "SELF_SUPERSEDES", entry))
            continue
        if raw in listed_ids:
            resolved[record.path] = raw
            continue
        if _historical(raw, readable):
            if mapped_listed:
                resolved[record.path] = mapped
                if mapped == identity:
                    findings.add(Finding(task_id, "SELF_SUPERSEDES", entry))
            elif isinstance(mapped, str) and mapped:
                resolved[record.path] = None
                findings.add(Finding(task_id, "SUPERSEDES_UNRESOLVED", entry))
            else:
                needs_recon = True
                resolved[record.path] = None
            continue
        if mapped_listed:
            resolved[record.path] = mapped
            if mapped == identity:
                findings.add(Finding(task_id, "SELF_SUPERSEDES", entry))
            continue
        resolved[record.path] = None
        findings.add(Finding(task_id, "SUPERSEDES_UNRESOLVED", entry))
    if needs_recon:
        findings.add(Finding(task_id, "RECONCILIATION_ABSENT", entry))
    if recon is not None and (recon.unreadable or recon.reject or recon.under_evidence or bool(recon.embedded_task_id)):
        findings.add(Finding(task_id, "RECONCILIATION_ABSENT", entry))
    listed = listed_ids
    if recon is not None and not recon_unusable:
        listed_ok = recon.remaining_head in listed and recon.selected_path in identities and identities.get(recon.selected_path) == recon.remaining_head
        # Every pair of ``reconciles`` designates a listed record: its value is
        # the canonical identity of one. A pair with an empty key or an empty
        # value designates none.
        unlisted_pair = any(not key or not value for key, value in dict(recon.reconciles).items()) or any(
            value not in listed for value in reconciles.values()
        )
        if recon.remaining_head in recon.supersedes or any(item not in listed for item in recon.supersedes) or not listed_ok or unlisted_pair:
            findings.add(Finding(task_id, "RECONCILIATION_UNLISTED", entry))
    unresolved_targets: set[str] = set()
    for record in readable:
        raw = record.supersedes
        if not isinstance(raw, str) or not _historical(raw, readable) or reconciles.get(raw) or raw in listed_ids:
            continue
        for other in readable:
            if other.path != record.path and _referenced(raw, other):
                unresolved_targets.add(other.path)
    edges: dict[str, set[str]] = {}
    retired: set[str] = set()
    for record in readable:
        source = identities[record.path]
        target = resolved.get(record.path)
        if source and target and target != source and target in listed:
            edges.setdefault(source, set()).add(target)
            retired.add(target)
    if recon is not None and not recon_unusable:
        for item in recon.supersedes:
            if item in listed and item != recon.remaining_head:
                retired.add(item)
    if _cyclic(edges):
        findings.add(Finding(task_id, "CYCLE", entry))
    current = [
        record
        for record in readable
        if identities[record.path] and identities[record.path] not in retired and record.path not in unresolved_targets
    ]
    groups: dict[str, list[Record]] = {}
    for record in current:
        target = resolved.get(record.path)
        if target:
            groups.setdefault(target, []).append(record)
    fork_groups = [group for group in groups.values() if len(group) >= 2]
    fork = bool(fork_groups)
    if fork:
        findings.add(Finding(task_id, "TWO_SUCCESSORS", entry))
    fork_members = sum(len(group) for group in fork_groups)
    # One fork whose members are every current head stays TWO_SUCCESSORS only.
    # Two independent forks are also MULTIPLE_HEADS. An extra head outside the
    # single fork stays MULTIPLE_HEADS, as before.
    if len(current) >= 2 and (len(fork_groups) >= 2 or not (fork and len(current) == fork_members)):
        findings.add(Finding(task_id, "MULTIPLE_HEADS", entry))
    if len(current) == 0 and not findings:
        findings.add(Finding(task_id, "RECONCILIATION_ABSENT", entry))
    if recon is not None and not recon_unusable and not findings:
        chain = {recon.remaining_head}
        growing = True
        while growing:
            growing = False
            for record in readable:
                source = identities[record.path]
                target = resolved.get(record.path)
                if source and target in chain and source not in chain:
                    chain.add(source)
                    growing = True
        if any(identities[record.path] not in chain for record in current):
            findings.add(Finding(task_id, "MULTIPLE_HEADS", entry))
    validated: tuple[tuple[str, str], ...] = ()
    if not findings and len(current) == 1:
        head = identities[current[0].path]
        if head is not None:
            validated = ((task_id, head),)
    if focus is not None and not any(item.code == "UNREADABLE_JSON" for item in findings):
        named_id = identities.get(focus)
        heads = {head for _, head in validated}
        if not findings and named_id not in heads:
            findings.add(Finding(task_id, "NOT_CURRENT_HEAD", entry))
            validated = ()
        elif findings and named_id and validated and named_id not in {head for _, head in validated}:
            validated = ()
    status = "PASS" if not findings else "FAIL"
    return Outcome(status, tuple(sorted(findings, key=_finding_key)), validated)


def _cyclic(edges: Mapping[str, set[str]]) -> bool:
    """True when a supersedes arc returns to an identity already on the path.

    The search uses an explicit stack. A chain longer than the interpreter
    limit does not raise RecursionError. A neighbour on the stack is a cycle.
    Starts are the keys of ``edges``, the same nodes the previous walk started.
    """
    white = 0
    gray = 1
    black = 2
    color: dict[str, int] = {}
    for start in list(edges):
        if color.get(start, white) != white:
            continue
        pending: list[tuple[str, Iterator[str]]] = [(start, iter(edges.get(start, ())))]
        color[start] = gray
        while pending:
            node, children = pending[-1]
            try:
                target = next(children)
            except StopIteration:
                color[node] = black
                pending.pop()
                continue
            state = color.get(target, white)
            if state == gray:
                return True
            if state == white:
                color[target] = gray
                pending.append((target, iter(edges.get(target, ()))))
    return False


def _document_task(record: Record) -> str | None:
    """Task the bytes of a fixture record name at their root, or None when they name none."""
    try:
        data = json.loads(record_bytes(record).decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    task = data.get("task_id")
    if isinstance(task, str) and task and not _lone_surrogate(task):
        return task
    return None


def _named_task(own: str | None, fallback: str | None) -> str:
    """Task of a manifest finding on E1.

    With the lone completed task of the fixtures the finding names ``TASK``.
    Without a completed set there is no lone task: ``fallback`` is given, and
    the finding names the task its entry or its document names, otherwise the
    fallback.
    """
    if fallback is None:
        return TASK
    return own or fallback


def _manifest_outcome(
    world: World,
    entry: str,
    manifest_path: str | None,
    fallback: str | None = None,
    uncovered: bool = True,
) -> Outcome:
    findings: set[Finding] = set()
    manifests = world.manifests
    if manifest_path is not None:
        manifests = tuple(item for item in manifests if item.relative_path == manifest_path)
        if not manifests:
            findings.add(Finding("UNSCOPED" if entry == "E3" else TASK, "UNREADABLE_JSON", entry))
    for manifest in manifests:
        if manifest.unreadable or manifest.reject:
            findings.add(Finding(fallback or ("UNSCOPED" if entry == "E3" else TASK), "UNREADABLE_JSON", entry))
            continue
        listed: set[str] = set()
        directory = str(Path(manifest.relative_path).parent)
        for item in manifest.entries:
            path_ok = isinstance(item.path, str) and bool(item.path)
            task_ok = isinstance(item.task_id, str) and bool(item.task_id)
            if not path_ok or not task_ok:
                findings.add(Finding(_named_task(str(item.task_id) if task_ok else None, fallback), "MANIFEST_FIELD", entry))
                continue
            assert isinstance(item.path, str)
            listed.add(item.path)
            full = str(Path(directory) / item.path)
            # A file on disk is present even when its JSON is rejected. Absence is a path with no record.
            # A manifest admits the files of its own directory: a path that names a file of another
            # gate, or of a nested directory, is not a member, on E1 as on E3.
            present = str(Path(full).parent) == directory and any(record.path == full for record in world.records)
            if not present:
                findings.add(Finding(str(item.task_id), "MANIFEST_MISSING", entry))
        for record in world.records:
            if str(Path(record.path).parent) != directory:
                continue
            # A readable manifest's E3 projection does not open an unlisted body.
            # The name is MANIFEST_UNLISTED. E1 decides class 16 by the name too
            # and still inspects that body: an unlisted rejected document is
            # MANIFEST_UNLISTED and UNREADABLE_JSON on E1.
            if entry == "E3" and Path(record.path).name not in listed:
                findings.add(Finding(TASK, "MANIFEST_UNLISTED", entry))
                continue
            named = _named_task(_document_task(record), fallback)
            if Path(record.path).name not in listed:
                findings.add(Finding(named, "MANIFEST_UNLISTED", entry))
            if _rejected(record):
                findings.add(Finding(named, "UNREADABLE_JSON", entry))
    # A named manifest is one directory. E3 does not visit another gate.
    # ``uncovered`` is false only where the decided option does not run the
    # scan of directories no manifest covers.
    if manifest_path is None and uncovered:
        covered = {str(Path(manifest.relative_path).parent) for manifest in manifests}
        for record in world.records:
            if not record.path.startswith("reports/evidence/"):
                continue
            if str(Path(record.path).parent) not in covered:
                findings.add(Finding(_named_task(_document_task(record), fallback), "MANIFEST_UNLISTED", entry))
    status = "PASS" if not findings else "FAIL"
    return Outcome(status, tuple(sorted(findings, key=_finding_key)), ())


def _finding_key(finding: Finding) -> tuple[str, str, str]:
    return (finding.task_id, finding.code, finding.entry)


def evaluate(world: World, entry: str, focus: str | None = None, manifest_path: str | None = None) -> Outcome:
    """Return the reference outcome for one entry point. Never skips."""
    if entry not in ENTRIES:
        raise ValueError(entry)
    state_rejected = world.state_unreadable or world.state_missing or _state_document_rejected(world.state_bytes)
    # E3 does not open the execution state. An absent state is not UNREADABLE_JSON there.
    # E2 has no task to select without the state. E1 has no head to validate
    # either, and still admits the manifests: a finding names the task its
    # entry or its document names, otherwise ``UNSCOPED``. The body of every
    # evidence JSON is still read.
    if state_rejected and entry == "E2":
        return Outcome("FAIL", (Finding("UNSCOPED", "UNREADABLE_JSON", entry),), ())
    if state_rejected and entry == "E1":
        readable_world = _with_records(world, tuple(_prepare(record)[0] for record in world.records))
        refused = {Finding("UNSCOPED", "UNREADABLE_JSON", entry)}
        refused.update(_manifest_outcome(readable_world, entry, None, "UNSCOPED", E1_UNREADABLE_STATE_OPTION == 1).findings)
        for record in readable_world.records:
            if _is_evidence_path(record.path) and _rejected(record):
                refused.add(Finding(_document_task(record) or "UNSCOPED", "UNREADABLE_JSON", entry))
        return Outcome("FAIL", tuple(sorted(refused, key=_finding_key)), ())
    if entry == "E2" and focus is not None and not _is_evidence_path(focus):
        named = next((record for record in world.records if record.path == focus), None)
        task_id = _prepare(named)[1] if named is not None else TASK
        return Outcome("FAIL", (Finding(task_id, "OUTSIDE_EVIDENCE", entry),), ())
    prepared = [_prepare(record) for record in world.records]
    prepared_world = _with_records(world, tuple(record for record, _task in prepared))
    if entry == "E3":
        return _manifest_outcome(prepared_world, entry, manifest_path)
    groups: dict[str, list[Record]] = {}
    for record, task_id in prepared:
        groups.setdefault(task_id, []).append(record)
    # No records still names the one completed task, so the absent head stays a finding.
    single = world.completed == (TASK,) and (list(groups) == [TASK] or not groups)
    if single:
        graph = _graph(prepared_world, entry, focus, TASK)
    else:
        # The head property belongs to the completed tasks. A completed task
        # that no record names still gets its finding.
        selected = {task: groups.get(task, []) for task in world.completed}
        if entry == "E2" and focus is not None:
            owner = next((task for task, records in groups.items() if any(record.path == focus for record in records)), TASK)
            selected = {owner: groups.get(owner, [])}
        findings_set: set[Finding] = set()
        heads: list[tuple[str, str]] = []
        for task_id, records in selected.items():
            outcome = _graph(_with_records(world, tuple(records)), entry, focus if entry == "E2" else None, task_id)
            findings_set.update(outcome.findings)
            if not findings_set:
                heads.extend(outcome.validated_heads)
        graph = Outcome(
            "PASS" if not findings_set else "FAIL",
            tuple(sorted(findings_set, key=_finding_key)),
            tuple(sorted(heads)) if not findings_set else (),
        )
    if entry == "E2":
        return graph
    manifest = _manifest_outcome(prepared_world, entry, None)
    findings = tuple(sorted(set(graph.findings) | set(manifest.findings), key=_finding_key))
    validated = () if findings else graph.validated_heads
    return Outcome("PASS" if not findings else "FAIL", findings, validated)


def _state_document_rejected(raw: bytes | None) -> bool:
    """True when an explicit state document cannot name the completed-task set."""
    if raw is None:
        return False
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return True
    if not _finite_document(raw):
        return True
    if not isinstance(data, dict) or "completed_evidence_tasks" not in data:
        return True
    tasks = data["completed_evidence_tasks"]
    return not isinstance(tasks, list) or any(not isinstance(item, str) or not item for item in tasks)


def _record(name: str, record_id: str | None, supersedes: str | None = None, commit: str | None = None) -> Record:
    return Record(_path(name), record_id, supersedes, commit)


def world_for(class_id: int, entry: str) -> tuple[World, str | None]:
    """Build the fixture for one matrix cell. The second item is the E2 record path."""
    head = _record("head.json", f"{TASK}-head")
    old = _record("old.json", f"{TASK}-old", commit="a" * 40)
    nxt = _record("next.json", f"{TASK}-next", old.record_id)
    if class_id == 1:
        return _world((head,)), head.path
    if class_id == 2:
        return _world((old, nxt)), nxt.path
    if class_id == 3:
        linked = _record("next.json", f"{TASK}-next", old.path)
        return _world((old, linked)), linked.path
    if class_id == 4:
        digest = _sha256(record_bytes(old))
        linked = _record("next.json", f"{TASK}-next", f"{old.path}@sha256:{digest}")
        return _world((old, linked)), linked.path
    if class_id == 5:
        linked = _record("next.json", f"{TASK}-next", old.commit)
        return _world((old, linked)), linked.path
    if class_id == 6:
        self_edge = _record("head.json", f"{TASK}-head", f"{TASK}-head")
        return _world((self_edge,)), self_edge.path
    if class_id == 7:
        left = _record("left.json", f"{TASK}-left", old.record_id)
        right = _record("right.json", f"{TASK}-right", old.record_id)
        return _world((old, left, right)), left.path
    if class_id == 8:
        other = _record("other.json", f"{TASK}-other")
        return _world((head, other)), head.path
    if class_id == 9:
        dangling = _record("head.json", f"{TASK}-head", f"{TASK}-missing")
        return _world((dangling,)), dangling.path
    if class_id == 10:
        first = _record("first.json", f"{TASK}-first", f"{TASK}-second")
        second = _record("second.json", f"{TASK}-second", f"{TASK}-first")
        return _world((first, second)), first.path
    if class_id == 11:
        bare = Record(old.path, None, None, old.commit)
        linked = _record("next.json", f"{TASK}-next", bare.path)
        recon = Reconciliation(TASK, f"{TASK}-next", (f"{TASK}-old",), ((bare.path, f"{TASK}-old"),), linked.path)
        return _world((bare, linked), (recon,)), linked.path
    if class_id == 12:
        bare = Record(old.path, None, None, old.commit)
        linked = _record("next.json", f"{TASK}-next", bare.path)
        return _world((bare, linked)), linked.path
    if class_id == 13:
        recon = Reconciliation(TASK, f"{TASK}-unlisted", (), (), head.path)
        return _world((head,), (recon,)), head.path
    if class_id == 14:
        manifest = _manifest_for(("head.json",), (ManifestEntry("", TASK),))
        return _world((head,), manifest=manifest), head.path
    if class_id == 15:
        manifest = _manifest_for(("head.json", "missing.json"))
        return _world((head,), manifest=manifest), head.path
    if class_id == 16:
        extra = _record("extra.json", f"{TASK}-extra")
        listed = _record("head.json", f"{TASK}-head", extra.record_id)
        manifest = _manifest_for(("head.json",))
        return _world((listed, extra), manifest=manifest), listed.path
    if class_id == 17 and entry == "E3":
        manifest = Manifest(_manifest_for(("head.json",)).relative_path, _manifest_for(("head.json",)).entries, True)
        return _world((head,), manifest=manifest), head.path
    if class_id == 17:
        broken = Record(_path("broken.json"), None, unreadable=True)
        return _world((head, broken)), broken.path
    raise ValueError(class_id)


def expected_codes(class_id: int, entry: str) -> frozenset[str]:
    """Contract codes for one cell. E3 does not select heads. E2 does not read manifests."""
    if class_id in {1, 2, 11} and entry in {"E1", "E2"}:
        return frozenset()
    if class_id in {1, 2, 11} and entry == "E3":
        return frozenset()
    graph = {
        3: "RECONCILIATION_ABSENT",
        4: "RECONCILIATION_ABSENT",
        5: "RECONCILIATION_ABSENT",
        6: "SELF_SUPERSEDES",
        7: "TWO_SUCCESSORS",
        8: "MULTIPLE_HEADS",
        9: "SUPERSEDES_UNRESOLVED",
        10: "CYCLE",
        12: "RECONCILIATION_ABSENT",
        13: "RECONCILIATION_UNLISTED",
    }
    if class_id in graph:
        if entry == "E3":
            return frozenset()
        return frozenset({graph[class_id]})
    manifest = {14: "MANIFEST_FIELD", 15: "MANIFEST_MISSING", 16: "MANIFEST_UNLISTED", 17: "UNREADABLE_JSON"}
    if entry == "E2" and class_id in {14, 15, 16}:
        return frozenset()
    if class_id == 17 and entry == "E2":
        return frozenset({"UNREADABLE_JSON"})
    if class_id == 17 and entry == "E1":
        # The unreadable file of the fixture is not listed: class 16 by the name, class 17 by the body.
        return frozenset({"MANIFEST_UNLISTED", "UNREADABLE_JSON"})
    return frozenset({manifest[class_id]})


def cell_disposition(class_id: int, entry: str) -> str:
    """Name how the cell is proved. Never ``SKIP``."""
    if class_id <= 13 and entry == "E3":
        return f"CARRIED_BY_E1:{','.join(sorted(expected_codes(class_id, 'E1'))) or 'PASS'}"
    if class_id in {14, 15, 16} and entry == "E2":
        carried = ",".join(sorted(expected_codes(class_id, "E1")))
        return f"CARRIED_BY_E1:{carried}"
    codes = expected_codes(class_id, entry)
    return "PASS" if not codes else ",".join(sorted(codes))


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def materialise(root: Path, world: World) -> None:
    if not world.state_missing:
        state = {"completed_evidence_tasks": list(world.completed)}
        state_bytes = world.state_bytes if world.state_bytes is not None else (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8")
        _write(root / "reports" / "development" / "EXECUTION_STATE.json", state_bytes)
    for record in world.records:
        _write(root / record.path, record_bytes(record))
    written_recons: set[Path] = set()
    for recon in world.reconciliations:
        if recon.missing:
            continue
        body: dict[str, object] = {
            "reconciles": dict(recon.reconciles),
            "remaining_head": recon.remaining_head,
            "selection_proof": {"base": "fixture", "selected_path": recon.selected_path, "selector": "select_most_recent"},
            "supersedes": list(recon.supersedes),
        }
        if recon.embedded_task_id is not None:
            body["task_id"] = recon.embedded_task_id
        target = root / "reports" / "assurance" / "OCOR-DEV-REM-0068-RCCAD" / "reconciliation" / f"{recon.task_id}.json"
        if recon.under_evidence:
            target = root / "reports" / "evidence" / GATE / f"{recon.task_id}.reconciliation.json"
        if recon.literal is not None:
            data = recon.literal
        elif recon.unreadable:
            data = b"{\n"
        else:
            data = (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8")
        # The oracle keeps the first reconciliation of a task. A later file for the same path would hide it.
        if target in written_recons:
            continue
        written_recons.add(target)
        _write(target, data)
    for manifest in world.manifests:
        if manifest.literal is not None:
            _write(root / manifest.relative_path, manifest.literal)
            continue
        if manifest.unreadable:
            _write(root / manifest.relative_path, b"{\n")
            continue
        payload = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
        _write(root / manifest.relative_path, (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def _run(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, text=True, capture_output=True, check=False)


def _production(world: World, entry: str, focus: str | None = None, script: Path | None = None) -> Outcome:
    subject = script or SCRIPT
    if not subject.is_file():
        raise AssertionError(f"production script missing: {SCRIPT.relative_to(ROOT)}")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materialise(root, world)
        if entry == "E1":
            args = ["--root", str(root)]
        elif entry == "E2":
            if focus is None:
                raise AssertionError("E2 requires a record path")
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            args = ["--root", str(root), "--execution-commit", commit, "--record", focus]
        else:
            if not world.manifests:
                raise AssertionError("E3 requires a manifest path")
            args = ["--root", str(root), "--manifest", world.manifests[0].relative_path]
        completed = subprocess.run([sys.executable, str(subject), *args], cwd=root, text=True, capture_output=True, check=False)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(completed.stderr or completed.stdout) from exc
    findings = tuple(sorted((Finding(str(item["task_id"]), str(item["code"]), str(item["entry"])) for item in payload["findings"]), key=_finding_key))
    heads = tuple(sorted((str(key), str(value)) for key, value in payload["validated_heads"].items()))
    return Outcome(str(payload["status"]), findings, heads)


def _commit(root: Path) -> None:
    subprocess.check_call(["git", "init", "-q"], cwd=root)
    # Quote non-ASCII names, as Git does by default. Listing must not depend on quotepath=false.
    subprocess.check_call(["git", "config", "core.quotepath", "true"], cwd=root)
    subprocess.check_call(["git", "add", "-A"], cwd=root)
    subprocess.check_call(["git", "-c", "user.email=dev@example.com", "-c", "user.name=OCOR Test", "commit", "-q", "-m", "fixture"], cwd=root)


def _rewrite_alias(value: str | None, path_map: Mapping[str, str], id_map: Mapping[str, str]) -> str | None:
    if value is None:
        return None
    if value in id_map:
        return id_map[value]
    if value in path_map:
        return path_map[value]
    marker = "@sha256:"
    if marker in value:
        path, _sep, digest = value.partition(marker)
        if path in path_map:
            return f"{path_map[path]}{marker}{digest}"
    return value


def _suffix_world(world: World, suffix: str) -> World:
    """Disjoint copy so a combined graph keeps every record as its own file."""
    path_map = {
        record.path: str(Path(record.path).with_name(f"{Path(record.path).stem}-{suffix}{Path(record.path).suffix}"))
        for record in world.records
    }
    id_map = {record.record_id: f"{record.record_id}-{suffix}" for record in world.records if record.record_id}
    records = tuple(
        Record(
            path_map[record.path],
            id_map.get(record.record_id) if record.record_id else None,
            _rewrite_alias(record.supersedes, path_map, id_map),
            record.commit,
            record.unreadable,
            record.non_utf8,
            record.nan_literal,
            record.broken,
            record.literal,
        )
        for record in world.records
    )
    reconciliations = tuple(
        Reconciliation(
            recon.task_id,
            id_map.get(recon.remaining_head, recon.remaining_head),
            tuple(id_map.get(item, item) for item in recon.supersedes),
            tuple((_rewrite_alias(key, path_map, id_map) or key, id_map.get(value, value)) for key, value in recon.reconciles),
            path_map.get(recon.selected_path, recon.selected_path),
            recon.embedded_task_id,
            recon.unreadable,
            recon.under_evidence,
            recon.missing,
            recon.literal,
            recon.reject,
        )
        for recon in world.reconciliations
    )
    return World(world.completed, records, reconciliations, world.manifests, world.state_bytes, world.state_unreadable, world.state_missing)


def _combine(left: World, right: World) -> World:
    shifted = _suffix_world(right, "b")
    return World(left.completed, left.records + shifted.records, left.reconciliations + shifted.reconciliations, left.manifests)


def _random_world(seed: int) -> World:
    rng = random.Random(seed)
    count = rng.randint(1, 4)
    records = []
    for index in range(count):
        record_id = f"{TASK}-r{index}"
        supersedes = f"{TASK}-r{rng.randrange(count)}" if index and rng.random() < 0.7 else None
        records.append(_record(f"r{index}.json", record_id, supersedes))
    return _world(records)


class OracleTests(unittest.TestCase):
    def test_oracle_source_does_not_import_production(self) -> None:
        source = Path(__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or "", *[alias.name for alias in node.names]]
            else:
                continue
            for name in names:
                self.assertNotIn("validate_current_evidence_head", name)

    def test_cell_count_is_51_and_never_skips(self) -> None:
        cells = [(entry, class_id) for entry in ENTRIES for class_id in range(1, 18)]
        self.assertEqual(51, len(cells))
        for entry, class_id in cells:
            disposition = cell_disposition(class_id, entry)
            self.assertNotIn("SKIP", disposition)
            self.assertTrue(disposition)

    def test_each_class_matches_the_contract_code(self) -> None:
        for entry in ENTRIES:
            for class_id in range(1, 18):
                with self.subTest(entry=entry, class_id=class_id):
                    world, focus = world_for(class_id, entry)
                    record = focus if entry == "E2" and class_id not in {14, 15, 16} else None
                    if class_id == 2 and entry == "E2":
                        outcome = evaluate(world, entry, focus)
                        self.assertEqual(frozenset(), {item.code for item in outcome.findings})
                        superseded = evaluate(world, entry, _path("old.json"))
                        self.assertEqual(frozenset({"NOT_CURRENT_HEAD"}), {item.code for item in superseded.findings})
                        continue
                    if entry == "E2" and class_id in {14, 15, 16}:
                        carried = evaluate(world, "E1", None)
                        self.assertEqual(expected_codes(class_id, "E1"), {item.code for item in carried.findings})
                        continue
                    if entry == "E3" and class_id <= 13:
                        carried = evaluate(world, "E1", None)
                        self.assertEqual(expected_codes(class_id, "E1"), {item.code for item in carried.findings})
                        manifest = evaluate(world, "E3", None)
                        self.assertEqual((), manifest.validated_heads)
                        continue
                    outcome = evaluate(world, entry, record)
                    self.assertEqual(expected_codes(class_id, entry), {item.code for item in outcome.findings})
                    if outcome.status == "PASS":
                        self.assertEqual((), outcome.findings)
                        if entry != "E3":
                            self.assertEqual(1, len(outcome.validated_heads))

    def test_positive_example_validates_only_the_successor(self) -> None:
        world, focus = world_for(2, "E1")
        root = evaluate(world, "E1")
        self.assertEqual("PASS", root.status)
        self.assertEqual(((TASK, f"{TASK}-next"),), root.validated_heads)
        current = evaluate(world, "E2", focus)
        self.assertEqual("PASS", current.status)
        previous = evaluate(world, "E2", _path("old.json"))
        self.assertEqual("FAIL", previous.status)
        self.assertEqual("NOT_CURRENT_HEAD", previous.findings[0].code)

    def test_negative_example_rejects_two_successors(self) -> None:
        world, _focus = world_for(7, "E1")
        outcome = evaluate(world, "E1")
        self.assertEqual(frozenset({"TWO_SUCCESSORS"}), {item.code for item in outcome.findings})
        self.assertEqual((), outcome.validated_heads)
        for name in ("left.json", "right.json"):
            probed = evaluate(world, "E2", _path(name))
            self.assertNotEqual("PASS", probed.status)
            self.assertIn("TWO_SUCCESSORS", {item.code for item in probed.findings})

    def test_pairwise_oracle_is_deterministic_and_closed(self) -> None:
        for left in range(1, 18):
            for right in range(left + 1, 18):
                with self.subTest(left=left, right=right):
                    first, _focus = world_for(left, "E1")
                    second, _other = world_for(right, "E1")
                    merged = _combine(first, second)
                    once = evaluate(merged, "E1")
                    twice = evaluate(merged, "E1")
                    produced = _production(merged, "E1")
                    self.assertEqual(once, twice)
                    self.assertEqual(once.status, produced.status)
                    self.assertEqual(
                        tuple((item.task_id, item.code) for item in once.findings),
                        tuple((item.task_id, item.code) for item in produced.findings),
                    )
                    self.assertTrue({item.code for item in once.findings} <= CODES)
                    if once.status == "PASS":
                        self.assertEqual(once.validated_heads, produced.validated_heads)
                        self.assertEqual(1, len(once.validated_heads))
                        self.assertEqual((), once.findings)

    def test_seeded_random_graphs_stay_inside_the_outcome_function(self) -> None:
        for offset in range(40):
            world = _random_world(680068 + offset)
            once = evaluate(world, "E1")
            twice = evaluate(world, "E1")
            produced = _production(world, "E1")
            self.assertEqual(once, twice)
            self.assertEqual(once.status, produced.status)
            self.assertEqual(
                tuple((item.task_id, item.code) for item in once.findings),
                tuple((item.task_id, item.code) for item in produced.findings),
            )
            self.assertTrue({item.code for item in once.findings} <= CODES)
            if once.status == "PASS":
                self.assertEqual(once.validated_heads, produced.validated_heads)
                self.assertEqual(1, len(once.validated_heads))
                identity = once.validated_heads[0][1]
                focus = next(record.path for record in world.records if record.record_id == identity)
                self.assertEqual(evaluate(world, "E2", focus), _production(world, "E2", focus))
            else:
                self.assertGreaterEqual(len(once.findings), 1)

    def test_class_12_variants_are_reconciliation_absent(self) -> None:
        bare = Record(_path("old.json"), None, None, "b" * 40)
        linked = _record("next.json", f"{TASK}-next", bare.path)
        variants = (
            Reconciliation(TASK, f"{TASK}-next", (f"{TASK}-old",), ((bare.path, f"{TASK}-old"),), linked.path, unreadable=True),
            Reconciliation(TASK, f"{TASK}-next", (f"{TASK}-old",), ((bare.path, f"{TASK}-old"),), linked.path, embedded_task_id=TASK),
            Reconciliation(TASK, f"{TASK}-next", (f"{TASK}-old",), ((bare.path, f"{TASK}-old"),), linked.path, under_evidence=True),
        )
        for recon in variants:
            outcome = evaluate(_world((bare, linked), (recon,)), "E1")
            self.assertIn("RECONCILIATION_ABSENT", {item.code for item in outcome.findings})

    def test_nan_and_lone_surrogate_are_unreadable(self) -> None:
        nan = Record(_path("nan.json"), f"{TASK}-nan", nan_literal=True)
        surrogate = Record(_path("bad.json"), f"{TASK}-bad\ud800")
        for record in (nan, surrogate):
            outcome = evaluate(_world((record,)), "E1")
            # The fixture does not list the NaN record: class 16 by the name and class 17 by the
            # body. It lists the record whose identity carries a lone surrogate: class 17 alone.
            expected = {"UNREADABLE_JSON"} if record is surrogate else {"MANIFEST_UNLISTED", "UNREADABLE_JSON"}
            self.assertEqual(frozenset(expected), {item.code for item in outcome.findings})

    def test_non_ascii_record_id_is_a_canonical_identity(self) -> None:
        record = _record("head.json", f"{TASK}-t\u00eate")
        outcome = evaluate(_world((record,)), "E1")
        self.assertEqual("PASS", outcome.status)
        self.assertEqual(((TASK, f"{TASK}-t\u00eate"),), outcome.validated_heads)


class ProductionTests(unittest.TestCase):
    def test_every_matrix_cell_matches_the_oracle(self) -> None:
        for entry in ENTRIES:
            for class_id in range(1, 18):
                with self.subTest(entry=entry, class_id=class_id):
                    world, focus = world_for(class_id, entry)
                    if entry == "E3" and class_id <= 13:
                        produced = _production(world, "E3")
                        self.assertEqual((), produced.validated_heads)
                        self.assertEqual(evaluate(world, "E1"), _production(world, "E1"))
                        continue
                    if entry == "E2" and class_id in {14, 15, 16}:
                        self.assertEqual(evaluate(world, "E1"), _production(world, "E1"))
                        continue
                    record = focus if entry == "E2" else None
                    self.assertEqual(evaluate(world, entry, record), _production(world, entry, record))

    def test_negative_record_of_a_passing_chain_is_not_current(self) -> None:
        world, _focus = world_for(2, "E2")
        expected = evaluate(world, "E2", _path("old.json"))
        self.assertEqual(expected, _production(world, "E2", _path("old.json")))

    def test_mutation_of_each_check_disagrees_with_the_oracle(self) -> None:
        """Each marked check is a function body. Replacing it with ``return []`` must drop that code."""
        if not SCRIPT.is_file():
            self.fail(f"production script missing: {SCRIPT.relative_to(ROOT)}")
        source = SCRIPT.read_text(encoding="utf-8")
        classes = {
            "SELF_SUPERSEDES": 6,
            "TWO_SUCCESSORS": 7,
            "MULTIPLE_HEADS": 8,
            "CYCLE": 10,
            "RECONCILIATION_ABSENT": 12,
            "RECONCILIATION_UNLISTED": 13,
            "SUPERSEDES_UNRESOLVED": 9,
            "NOT_CURRENT_HEAD": 2,
            "MANIFEST_FIELD": 14,
            "MANIFEST_MISSING": 15,
            "MANIFEST_UNLISTED": 16,
            "UNREADABLE_JSON": 17,
        }
        for name in MUTATION_CHECKS:
            with self.subTest(check=name):
                start = f"# CHECK {name}\n"
                end = f"# END CHECK {name}\n"
                self.assertIn(start, source)
                self.assertLess(source.index(start), source.index(end))
                block = source.split(start, 1)[1].split(end, 1)[0]
                mutated = source.replace(start + block + end, start + "    return []\n" + end, 1)
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(mutated, encoding="utf-8")
                    class_id = classes[name]
                    entry = "E2" if name == "NOT_CURRENT_HEAD" else "E1"
                    world, focus = world_for(class_id, entry)
                    record = _path("old.json") if name == "NOT_CURRENT_HEAD" else focus
                    expected = evaluate(world, entry, record if entry == "E2" else None)
                    produced = _production(world, entry, record if entry == "E2" else None, script)
                self.assertNotEqual(expected, produced)
                self.assertNotIn(name, {item.code for item in produced.findings})

    def test_strict_documents_match_the_oracle(self) -> None:
        """Non-RFC JSON and wrong types fail closed; finite wrong manifest fields do not."""
        head = _record("head.json", f"{TASK}-head")

        def evidence(raw: bytes) -> World:
            return _world((head, Record(_path("bad.json"), broken=True, literal=raw)))

        def recon(raw: bytes) -> World:
            item = Reconciliation(TASK, f"{TASK}-head", (), (), head.path, literal=raw, reject=True)
            return _world((head,), (item,))

        def state(raw: bytes) -> World:
            return World((TASK,), (head,), (), (_manifest_for(("head.json",)),), raw, True)

        def manifest(raw: bytes) -> World:
            chosen = Manifest(
                f"reports/evidence/{GATE}/MANIFEST.json",
                (ManifestEntry("head.json", TASK),),
                literal=raw,
                reject=True,
            )
            return _world((head,), manifest=chosen)

        valid = {
            "reconciles": {},
            "remaining_head": f"{TASK}-head",
            "selection_proof": {"base": "fixture", "selected_path": head.path, "selector": "select_most_recent"},
            "supersedes": [],
        }

        def patched(payload: dict[str, object], token: str, replacement: str) -> bytes:
            text = json.dumps(payload, indent=2, sort_keys=True).replace(f'"{token}"', replacement, 1)
            return (text + "\n").encode("utf-8")

        nan_recon = dict(valid)
        nan_recon["note"] = "NAN_TOKEN"
        number_recon = dict(valid)
        number_recon["reconciles"] = {"extra": "NUM_TOKEN"}
        embedded = dict(valid)
        embedded["task_id"] = "NUM_TOKEN"
        remaining = dict(valid)
        remaining["remaining_head"] = "NUM_TOKEN"
        selected = dict(valid)
        selected["selection_proof"] = {
            "base": "fixture",
            "selected_path": "NUM_TOKEN",
            "selector": "select_most_recent",
        }
        surrogate_note = dict(valid)
        surrogate_note["note"] = "SUR_TOKEN"
        lone_head = json.dumps(valid, indent=2, sort_keys=True).replace(f'"{TASK}-head"', '"\\ud800"', 1)

        cases: list[tuple[str, World, str, str | None]] = [
            ("nan", evidence(b'{"score": NaN, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("infinity", evidence(b'{"score": Infinity, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("negative-infinity", evidence(b'{"meta": {"bound": -Infinity}, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("supersedes-list", evidence(b'{"record_id": "OCOR-DEV-0099-list", "supersedes": ["B"], "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("supersedes-null", evidence(b'{"record_id": "OCOR-DEV-0099-null", "supersedes": null, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("task-id-number", evidence(b'{"record_id": "OCOR-DEV-0099-num", "task_id": 1}\n'), "E1", None),
            ("task-id-bool", evidence(b'{"record_id": "OCOR-DEV-0099-bool", "task_id": true}\n'), "E1", None),
            ("task-id-empty", evidence(b'{"record_id": "OCOR-DEV-0099-empty", "task_id": ""}\n'), "E1", None),
            ("record-id-number", evidence(b'{"record_id": 4, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("record-id-null", evidence(b'{"record_id": null, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("commit-number", evidence(b'{"commit": 1, "record_id": "OCOR-DEV-0099-c", "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("commit-null", evidence(b'{"commit": null, "record_id": "OCOR-DEV-0099-c", "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("nested-surrogate", evidence(b'{"note": {"k": "\\ud800"}, "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("key-surrogate", evidence(b'{"\\ud800": "x", "task_id": "OCOR-DEV-0099"}\n'), "E1", None),
            ("nan-e2", evidence(b'{"score": NaN, "task_id": "OCOR-DEV-0099"}\n'), "E2", _path("bad.json")),
            ("recon-nan", recon(patched(nan_recon, "NAN_TOKEN", "NaN")), "E1", None),
            ("recon-infinity", recon(patched(nan_recon, "NAN_TOKEN", "Infinity")), "E1", None),
            ("recon-number-value", recon(patched(number_recon, "NUM_TOKEN", "1")), "E1", None),
            ("recon-embedded-number", recon(patched(embedded, "NUM_TOKEN", "1")), "E1", None),
            ("recon-remaining-number", recon(patched(remaining, "NUM_TOKEN", "1")), "E1", None),
            ("recon-selected-number", recon(patched(selected, "NUM_TOKEN", "1")), "E1", None),
            ("recon-lone-remaining", recon((lone_head + "\n").encode("utf-8")), "E1", None),
            ("recon-nested-surrogate", recon(patched(surrogate_note, "SUR_TOKEN", '"\\ud800"')), "E1", None),
            ("state-nan", state(b'{"completed_evidence_tasks": ["OCOR-DEV-0099"], "score": NaN}\n'), "E1", None),
            ("state-infinity", state(b'{"completed_evidence_tasks": [Infinity]}\n'), "E1", None),
            ("state-number", state(b'{"completed_evidence_tasks": [1]}\n'), "E1", None),
            ("state-bool", state(b'{"completed_evidence_tasks": [true]}\n'), "E1", None),
            ("state-container", state(b'{"completed_evidence_tasks": {"task": "OCOR-DEV-0099"}}\n'), "E1", None),
            ("state-not-object", state(b"[1]\n"), "E1", None),
            ("state-non-utf8", state(b"\xff"), "E1", None),
            ("manifest-nan", manifest(b'{"artifacts": [{"n": NaN, "path": "head.json", "task_id": "OCOR-DEV-0099"}]}\n'), "E1", None),
            ("manifest-nan-e3", manifest(b'{"artifacts": [{"n": NaN, "path": "head.json", "task_id": "OCOR-DEV-0099"}]}\n'), "E3", None),
            ("manifest-surrogate", manifest(b'{"artifacts": [{"path": "\\ud800", "task_id": "OCOR-DEV-0099"}]}\n'), "E1", None),
            ("manifest-number", _world((head,), manifest=_manifest_for(("head.json",), (ManifestEntry(1, TASK),))), "E1", None),
            ("manifest-bool-task", _world((head,), manifest=_manifest_for(("head.json",), (ManifestEntry("also.json", True),))), "E1", None),
            ("empty-supersedes", _world((_record("head.json", f"{TASK}-head", ""),)), "E1", None),
            ("empty-record-id", _world((Record(_path("head.json"), None, literal=b'{"record_id": "", "task_id": "OCOR-DEV-0099"}\n'),)), "E1", None),
            ("emoji-pair", _world((_record("head.json", f"{TASK}-t\U0001f600"),)), "E1", None),
            ("duplicate-keys", _world((Record(_path("head.json"), f"{TASK}-dup", literal=b'{"record_id": "OCOR-DEV-0099-dup", "task_id": "OCOR-DEV-0099", "task_id": "OCOR-DEV-0099"}\n'),)), "E1", None),
        ]
        for name, world, entry, focus in cases:
            with self.subTest(name=name):
                self.assertEqual(evaluate(world, entry, focus), _production(world, entry, focus))


class RepairCycle1Tests(unittest.TestCase):
    """Negatives for OCOR-DEV-REM-0068-c6410c0c7c31-0. The oracle is the expected result."""

    def _assert_gate(self, world: World, entry: str, focus: str | None = None) -> Outcome:
        expected = evaluate(world, entry, focus)
        self.assertEqual(expected, _production(world, entry, focus))
        return expected

    def test_missing_execution_state_is_rejected(self) -> None:
        head = _record("head.json", f"{TASK}-head")
        world = World((TASK,), (head,), (), (_manifest_for(("head.json",)),), state_missing=True)
        outcome = self._assert_gate(world, "E1")
        self.assertEqual(frozenset({("UNSCOPED", "UNREADABLE_JSON")}), {(item.task_id, item.code) for item in outcome.findings})
        self.assertEqual((), outcome.validated_heads)

    def test_missing_completed_key_is_rejected(self) -> None:
        head = _record("head.json", f"{TASK}-head")
        world = World((TASK,), (head,), (), (_manifest_for(("head.json",)),), b'{"other": []}\n')
        outcome = self._assert_gate(world, "E1")
        self.assertEqual(frozenset({("UNSCOPED", "UNREADABLE_JSON")}), {(item.task_id, item.code) for item in outcome.findings})

    def test_completed_task_without_records_has_a_finding(self) -> None:
        world = World((TASK,), (), (), (_manifest_for(()),))
        outcome = self._assert_gate(world, "E1")
        self.assertEqual(frozenset({"RECONCILIATION_ABSENT"}), {item.code for item in outcome.findings})
        self.assertEqual(TASK, outcome.findings[0].task_id)
        self.assertEqual((), outcome.validated_heads)

    def test_positive_chain_still_validates_one_head(self) -> None:
        world, focus = world_for(2, "E1")
        root = self._assert_gate(world, "E1")
        self.assertEqual("PASS", root.status)
        self.assertEqual(((TASK, f"{TASK}-next"),), root.validated_heads)
        current = self._assert_gate(world, "E2", focus)
        self.assertEqual("PASS", current.status)
        manifest = self._assert_gate(world, "E3")
        self.assertEqual((), manifest.findings)

    def test_escaped_git_path_second_head_is_examined(self) -> None:
        first = _record("a.json", f"{TASK}-a")
        second = _record("t\u00eate.json", f"{TASK}-tete")
        world = _world((first, second))
        outcome = self._assert_gate(world, "E1")
        self.assertEqual(frozenset({"MULTIPLE_HEADS"}), {item.code for item in outcome.findings})
        probed = self._assert_gate(world, "E2", first.path)
        self.assertNotEqual("PASS", probed.status)
        self.assertIn("MULTIPLE_HEADS", {item.code for item in probed.findings})

    def test_non_utf8_git_path_second_head_is_examined(self) -> None:
        """A blob name Git cannot show as UTF-8 is still a second head under core.quotepath=true."""
        bad_name = os.fsdecode(b"bad\xff.json")
        self.assertIn(b"\xff", os.fsencode(bad_name))
        first = _record("a.json", f"{TASK}-a")
        second = _record(bad_name, f"{TASK}-b")
        world = _world((first, second))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            _commit(root)
            quoted = subprocess.check_output(["git", "config", "--get", "core.quotepath"], cwd=root, text=True).strip()
            self.assertEqual("true", quoted)
            listing = subprocess.check_output(["git", "ls-tree", "-r", "-z", "--name-only", "HEAD"], cwd=root)
            self.assertIn(os.fsencode(second.path), listing.split(b"\0"))
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--execution-commit", commit, "--record", first.path],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        payload = json.loads(completed.stdout)
        self.assertNotEqual("PASS", payload["status"], payload)
        self.assertEqual({}, payload["validated_heads"])
        self.assertIn("MULTIPLE_HEADS", {item["code"] for item in payload["findings"]})

    def test_alias_must_name_a_listed_distinct_record(self) -> None:
        old = _record("a.json", f"{TASK}-a")
        nxt = _record("b.json", f"{TASK}-b", "old-string")
        valid = Reconciliation(TASK, f"{TASK}-b", (f"{TASK}-a",), (("old-string", f"{TASK}-a"),), nxt.path)
        accepted = self._assert_gate(_world((old, nxt), (valid,)), "E1")
        self.assertEqual("PASS", accepted.status)
        self.assertEqual(((TASK, f"{TASK}-b"),), accepted.validated_heads)
        self.assertEqual("PASS", self._assert_gate(_world((old, nxt), (valid,)), "E2", nxt.path).status)
        ghost = Reconciliation(TASK, f"{TASK}-b", (f"{TASK}-a",), (("old-string", "ghost"),), nxt.path)
        rejected = self._assert_gate(_world((old, nxt), (ghost,)), "E1")
        self.assertIn("SUPERSEDES_UNRESOLVED", {item.code for item in rejected.findings})
        self.assertNotEqual("PASS", rejected.status)
        self_record = _record("b.json", f"{TASK}-b", _path("b.json"))
        recon = Reconciliation(TASK, f"{TASK}-b", (), ((_path("b.json"), f"{TASK}-b"),), self_record.path)
        aliased = self._assert_gate(_world((self_record,), (recon,)), "E1")
        self.assertIn("SELF_SUPERSEDES", {item.code for item in aliased.findings})
        self.assertNotEqual("PASS", self._assert_gate(_world((self_record,), (recon,)), "E2", self_record.path).status)

    def test_reconciliation_rejects_an_extraneous_branch(self) -> None:
        chosen = _record("a.json", f"{TASK}-a")
        retired = _record("b.json", f"{TASK}-b", f"{TASK}-a")
        stray = _record("c.json", f"{TASK}-c")
        recon = Reconciliation(TASK, f"{TASK}-a", (f"{TASK}-b",), (), chosen.path)
        outcome = self._assert_gate(_world((chosen, retired, stray), (recon,)), "E1")
        self.assertIn("MULTIPLE_HEADS", {item.code for item in outcome.findings})
        self.assertNotEqual("PASS", outcome.status)
        self.assertEqual((), outcome.validated_heads)

    def test_reconciliation_accepts_a_successor_of_the_choice(self) -> None:
        chosen = _record("a.json", f"{TASK}-a")
        isolated = _record("b.json", f"{TASK}-b")
        successor = _record("c.json", f"{TASK}-c", f"{TASK}-a")
        recon = Reconciliation(TASK, f"{TASK}-a", (f"{TASK}-b",), (), chosen.path)
        outcome = self._assert_gate(_world((chosen, isolated, successor), (recon,)), "E1")
        self.assertEqual("PASS", outcome.status)
        self.assertEqual(((TASK, f"{TASK}-c"),), outcome.validated_heads)

    def test_missing_gate_manifest_is_unlisted(self) -> None:
        record = _record("a.json", f"{TASK}-a")
        world = World((TASK,), (record,), (), ())
        outcome = self._assert_gate(world, "E1")
        self.assertIn("MANIFEST_UNLISTED", {item.code for item in outcome.findings})
        self.assertNotEqual("PASS", outcome.status)
        self.assertEqual((), outcome.validated_heads)

    def test_incomplete_cli_pair_and_manifest_combination_are_rejected(self) -> None:
        world, focus = world_for(2, "E1")
        assert focus is not None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            manifest = world.manifests[0].relative_path
            refused = (
                ["--root", str(root), "--execution-commit", "0" * 40],
                ["--root", str(root), "--record", focus],
                ["--root", str(root), "--manifest", manifest, "--execution-commit", commit, "--record", focus],
                ["--root", str(root), "--manifest", manifest, "--execution-commit", commit],
            )
            for args in refused:
                with self.subTest(args=args[-2:]):
                    completed = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, text=True, capture_output=True, check=False)
                    self.assertNotEqual(0, completed.returncode, completed.stdout)
                    payload = json.loads(completed.stdout)
                    self.assertEqual("FAIL", payload["status"])
                    self.assertNotEqual("E1", payload["entry"])
                    self.assertEqual([], payload["validated_heads"] if isinstance(payload["validated_heads"], list) else list(payload["validated_heads"]))
                    self.assertTrue(payload["findings"])
        self.assertEqual("PASS", self._assert_gate(world, "E1").status)
        self.assertEqual("PASS", self._assert_gate(world, "E2", focus).status)
        self.assertEqual((), self._assert_gate(world, "E3").findings)


def json_depth(value: object) -> int:
    """Contract depth: a scalar is 0; an empty container is 1; any other container is 1 plus its deepest child."""
    if isinstance(value, dict):
        if not value:
            return 1
        return 1 + max(json_depth(item) for item in value.values())
    if isinstance(value, list):
        if not value:
            return 1
        return 1 + max(json_depth(item) for item in value)
    return 0


def _document(task_id: str, record_id: str, supersedes: str | None = None, commit: str | None = None) -> bytes:
    payload: dict[str, object] = {"record_id": record_id, "task_id": task_id}
    if commit is not None:
        payload["commit"] = commit
    if supersedes is not None:
        payload["supersedes"] = supersedes
    return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")


def document_at_depth(depth: int) -> bytes:
    """One evidence object whose contract depth is exactly ``depth``."""
    inner: object = "x"
    for _ in range(depth - 1):
        inner = {"k": inner}
    payload = {"nest": inner, "record_id": f"{TASK}-deep", "task_id": TASK}
    if json_depth(payload) != depth:
        raise AssertionError(json_depth(payload))
    return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")


class RedesignOption1Tests(unittest.TestCase):
    """Eighteen cells of OCOR-DEV-REM-0068-REDESIGN (2026-11-28) option 1.

    The production script is the subject. This class does not remove or loosen a cycle-0 test.
    ``select_graph`` is the one pure function on the explicit graph. E1, E2, and E3 project it.
    """

    def _module(self):
        import importlib.util

        name = "validate_current_evidence_head_subject"
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
        if spec is None or spec.loader is None:
            self.fail(f"production script missing: {SCRIPT}")
        module = importlib.util.module_from_spec(spec)
        # dataclasses resolve the class module through sys.modules during exec.
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise
        return module

    def _completed(self, world: World, entry: str, focus: str | None = None) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            if entry == "E1":
                args = ["--root", str(root)]
            elif entry == "E2":
                if focus is None:
                    self.fail("E2 requires a record path")
                _commit(root)
                commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
                args = ["--root", str(root), "--execution-commit", commit, "--record", focus]
            else:
                if not world.manifests:
                    self.fail("E3 requires a manifest")
                args = ["--root", str(root), "--manifest", world.manifests[0].relative_path]
            return subprocess.run(
                [sys.executable, str(SCRIPT), *args],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )

    def _payload(self, completed: subprocess.CompletedProcess[str]) -> dict[str, object]:
        self.assertTrue(completed.stdout.strip(), completed.stderr[-800:])
        self.assertNotIn("Traceback", completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertIsInstance(payload, dict)
        return payload

    def _assert_codes(self, world: World, entry: str, focus: str | None, required: frozenset[str], *, passed: bool) -> None:
        payload = self._payload(self._completed(world, entry, focus))
        codes = {str(item["code"]) for item in payload["findings"]}  # type: ignore[index]
        self.assertTrue(codes <= CODES, codes)
        if passed:
            self.assertEqual("PASS", payload["status"])
            self.assertEqual(set(), codes)
            return
        self.assertNotEqual("PASS", payload["status"])
        self.assertTrue(required <= codes, payload)
        for item in payload["findings"]:  # type: ignore[union-attr]
            self.assertTrue(item["task_id"])
            self.assertEqual(entry, item["entry"])

    def _archive_world(self) -> tuple[World, str, str]:
        inside = _record("A.json", f"{TASK}-A")
        outside = Record("reports/evidence-archive/G0/B.json", f"{TASK}-B", f"{TASK}-A")
        world = _world((inside, outside), manifest=_manifest_for(("A.json",)))
        return world, inside.path, outside.path

    def _suffix_world(self) -> tuple[World, str]:
        first = _record("a.json", f"{TASK}-A")
        second = _record("b.json", f"{TASK}-B", f"{TASK}-A")
        extra = _record("second.reconciliation.json", f"{TASK}-D")
        manifest = _manifest_for(("a.json", "b.json", "second.reconciliation.json"))
        return _world((first, second, extra), manifest=manifest), second.path

    def _collision_world(self, include_new: bool) -> tuple[World, str]:
        """Cycle-1 VF-004. The commit key is not an identity. ``C`` shares A's execution commit."""
        shared = "4" * 40
        old = Record(_path("a.json"), None, None, shared)
        digest = _sha256(record_bytes(old))
        successor = Record(_path("b.json"), "B", "A")
        records = [old, successor]
        names = ["a.json", "b.json"]
        if include_new:
            fresh = Record(
                _path("c.json"),
                literal=(
                    json.dumps(
                        {"commit": shared, "created_at": "2026-11-28T03:00:00Z", "task_id": TASK},
                        sort_keys=True,
                    )
                    + "\n"
                ).encode("utf-8"),
            )
            records.append(fresh)
            names.append("c.json")
        recon = Reconciliation(
            TASK,
            "A",
            (),
            ((old.path, "A"), (shared, "A"), (f"{old.path}@sha256:{digest}", "A")),
            old.path,
        )
        return _world(records, (recon,), _manifest_for(tuple(names))), successor.path

    def _ambiguous_world(self) -> tuple[World, str]:
        shared = "d" * 40
        left = Record(_path("a.json"), None, None, shared)
        right = Record(_path("b.json"), None, None, shared)
        recon = Reconciliation(TASK, "SHARED", (), ((shared, "SHARED"),), left.path)
        world = _world((left, right), (recon,), _manifest_for(("a.json", "b.json")))
        return world, left.path

    def _depth_world(self, raw: bytes) -> World:
        return _world((Record(_path("deep.json"), literal=raw),), manifest=_manifest_for(("deep.json",)))

    def _two_gates(self, *, state_missing: bool) -> World:
        other = "OCOR-DEV-0098"
        records = (
            Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A")),
            Record("reports/evidence/G0/b.json", literal=_document(TASK, f"{TASK}-B", f"{TASK}-A")),
            Record("reports/evidence/G1/x.json", literal=_document(other, f"{other}-X")),
        )
        manifests = (
            Manifest(
                "reports/evidence/G0/MANIFEST.json",
                (ManifestEntry("a.json", TASK), ManifestEntry("b.json", TASK)),
            ),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("x.json", other),)),
        )
        return World((TASK, other), records, (), manifests, state_missing=state_missing)

    def test_select_graph_projects_the_three_entries(self) -> None:
        """One pure function. The three entries on the same graph are its projections."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        old = _record("old.json", f"{TASK}-old")
        nxt = _record("next.json", f"{TASK}-next", old.record_id)
        manifest = _manifest_for(("old.json", "next.json"))
        manifest_bytes = (
            json.dumps(
                {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        graph = {
            "completed": [TASK],
            "manifests": [{"path": manifest.relative_path, "raw": manifest_bytes}],
            "reconciliations": [],
            "records": [
                {"path": old.path, "raw": record_bytes(old)},
                {"path": nxt.path, "raw": record_bytes(nxt)},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                decision = select(graph)  # type: ignore[misc]
            finally:
                os.chdir(previous)
        self.assertEqual("PASS", decision["entries"]["E1"]["status"])
        self.assertEqual({TASK: f"{TASK}-next"}, decision["entries"]["E1"]["validated_heads"])
        self.assertEqual("FAIL", decision["entries"]["E2"][old.path]["status"])
        self.assertIn("NOT_CURRENT_HEAD", {item["code"] for item in decision["entries"]["E2"][old.path]["findings"]})
        self.assertEqual("PASS", decision["entries"]["E2"][nxt.path]["status"])
        self.assertEqual({TASK: f"{TASK}-next"}, decision["entries"]["E2"][nxt.path]["validated_heads"])
        self.assertEqual("PASS", decision["entries"]["E3"][manifest.relative_path]["status"])
        self.assertEqual([], decision["entries"]["E3"][manifest.relative_path]["findings"])
        world = _world((old, nxt), manifest=manifest)
        root = self._payload(self._completed(world, "E1"))
        current = self._payload(self._completed(world, "E2", nxt.path))
        retired = self._payload(self._completed(world, "E2", old.path))
        admitted = self._payload(self._completed(world, "E3"))
        self.assertEqual(decision["entries"]["E1"]["status"], root["status"])
        self.assertEqual(decision["entries"]["E1"]["validated_heads"], root["validated_heads"])
        self.assertEqual(decision["entries"]["E2"][nxt.path]["status"], current["status"])
        self.assertEqual(decision["entries"]["E2"][nxt.path]["validated_heads"], current["validated_heads"])
        self.assertEqual(decision["entries"]["E2"][old.path]["status"], retired["status"])
        self.assertEqual(
            {item["code"] for item in decision["entries"]["E2"][old.path]["findings"]},
            {item["code"] for item in retired["findings"]},
        )
        self.assertEqual(decision["entries"]["E3"][manifest.relative_path]["status"], admitted["status"])
        self.assertEqual(decision["entries"]["E3"][manifest.relative_path]["findings"], admitted["findings"])

    def test_select_graph_refuses_a_non_object(self) -> None:
        """A graph that is not an object is unreadable. It does not raise."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        decision = select("nope")  # type: ignore[misc]
        entry = decision["entries"]["E1"]
        self.assertEqual("FAIL", entry["status"])
        self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]])
        self.assertEqual({}, entry["validated_heads"])
        self.assertEqual({}, decision["entries"]["E2"])
        self.assertEqual({}, decision["entries"]["E3"])

    def test_select_graph_refuses_a_non_json_completed_set(self) -> None:
        """A completed item that JSON cannot encode is unreadable. The record stays in E2."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        record = _record("kept.json", f"{TASK}-kept")
        graph = {
            "completed": [b"not-json"],
            "manifests": [],
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)}],
        }
        decision = select(graph)  # type: ignore[misc]
        self.assertEqual("FAIL", decision["entries"]["E1"]["status"])
        self.assertEqual(["MANIFEST_UNLISTED", "UNREADABLE_JSON"], [item["code"] for item in decision["entries"]["E1"]["findings"]])
        self.assertEqual({}, decision["entries"]["E1"]["validated_heads"])
        self.assertIn(record.path, decision["entries"]["E2"])
        projected = decision["entries"]["E2"][record.path]
        self.assertEqual("FAIL", projected["status"])
        self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in projected["findings"]])
        self.assertEqual({}, projected["validated_heads"])

    def test_select_graph_refuses_each_non_object_graph(self) -> None:
        """None, a bool, a number and a list are the same unreadable graph."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        for graph in (None, True, 1, ["x"]):
            decision = select(graph)  # type: ignore[misc]
            entry = decision["entries"]["E1"]
            self.assertEqual("FAIL", entry["status"], graph)
            self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]], graph)
            self.assertEqual({}, entry["validated_heads"], graph)
            self.assertEqual({}, decision["entries"]["E2"], graph)
            self.assertEqual({}, decision["entries"]["E3"], graph)

    def test_select_graph_refuses_each_non_json_completed_member(self) -> None:
        """A set, and NaN or Infinity, including nested, are unreadable."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        members = (
            set(),
            float("nan"),
            float("inf"),
            float("-inf"),
            {"nested": float("nan")},
            [float("inf")],
        )
        for member in members:
            decision = select(
                {"completed": [member], "manifests": [], "reconciliations": [], "records": []}
            )
            entry = decision["entries"]["E1"]
            self.assertEqual("FAIL", entry["status"], member)
            self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]], member)
            self.assertEqual({}, entry["validated_heads"], member)

    def test_select_graph_completed_set_matches_the_json_oracle(self) -> None:
        """stdlib json is the oracle. The module is stricter only for a non-empty string."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        unencodable = (
            b"raw",
            set(),
            float("nan"),
            float("inf"),
            float("-inf"),
            {"nested": float("nan")},
            [float("-inf")],
        )
        # json.dumps coerces an int key to a string, so this object encodes.
        # _completed still refuses it: a completed item must be a non-empty string.
        stricter = (None, True, False, 0, 1.5, "", {1: "x"}, {"task": "x"}, ["nested"])
        usable = ("OCOR-DEV-0099", "\ud800\udc00")
        lone_surrogate = ("\ud800",)
        seen = 0
        for member in unencodable:
            with self.assertRaises((TypeError, ValueError)):
                json.dumps({"completed_evidence_tasks": [member]}, allow_nan=False)
            decision = select({"completed": [member], "records": [], "manifests": [], "reconciliations": []})
            entry = decision["entries"]["E1"]
            self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]], member)
            seen += 1
        for member in stricter:
            json.dumps({"completed_evidence_tasks": [member]}, allow_nan=False)
            decision = select({"completed": [member], "records": [], "manifests": [], "reconciliations": []})
            entry = decision["entries"]["E1"]
            self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]], member)
            seen += 1
        for member in usable:
            json.dumps({"completed_evidence_tasks": [member]}, allow_nan=False)
            decision = select({"completed": [member], "records": [], "manifests": [], "reconciliations": []})
            self.assertNotIn(
                "UNREADABLE_JSON",
                [item["code"] for item in decision["entries"]["E1"]["findings"]],
                member,
            )
            seen += 1
        for member in lone_surrogate:
            json.dumps({"completed_evidence_tasks": [member]}, allow_nan=False)
            decision = select({"completed": [member], "records": [], "manifests": [], "reconciliations": []})
            entry = decision["entries"]["E1"]
            self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]], member)
            seen += 1
        empty = select({"completed": [], "records": [], "manifests": [], "reconciliations": []})
        self.assertEqual("PASS", empty["entries"]["E1"]["status"])
        seen += 1
        self.assertEqual(20, seen)

    def test_select_graph_ignores_a_collection_that_is_not_a_list(self) -> None:
        """A records, manifests, or reconciliations value that is not a list is absent."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        decision = select(
            {"completed": [], "records": "nope", "manifests": None, "reconciliations": {"a": 1}}
        )
        self.assertEqual("PASS", decision["entries"]["E1"]["status"])
        self.assertEqual({}, decision["entries"]["E1"]["validated_heads"])
        self.assertEqual({}, decision["entries"]["E2"])
        self.assertEqual({}, decision["entries"]["E3"])

    def test_select_graph_presents_a_non_bytes_raw_as_unreadable(self) -> None:
        """A node whose raw is not bytes stays in the decision as UNREADABLE_JSON.

        VF-002 forbids dropping that node. The previous green expectation was
        E1 PASS. This name is the only member of
        ``VERIFICATION_NO_GO_GREEN_EXPECTATIONS_REWRITTEN``, listed before any
        edit of ``scripts/validate_current_evidence_head.py``. E2 still names
        the path. Chosen code, from the closed set: UNREADABLE_JSON.
        """
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        path = "reports/evidence/G0/x.json"
        decision = select(
            {
                "completed": [],
                "manifests": [],
                "reconciliations": [],
                "records": [{"path": path, "raw": "not-bytes"}],
            }
        )
        e1 = decision["entries"]["E1"]
        self.assertEqual("FAIL", e1["status"])
        self.assertEqual(["MANIFEST_UNLISTED", "UNREADABLE_JSON"], [item["code"] for item in e1["findings"]])
        self.assertEqual({}, decision["entries"]["E3"])
        projected = decision["entries"]["E2"][path]
        self.assertEqual("FAIL", projected["status"])
        self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in projected["findings"]])
        self.assertEqual({}, projected["validated_heads"])

    def test_evidence_archive_is_not_an_evidence_node_on_e1(self) -> None:
        world, _inside, _outside = self._archive_world()
        payload = self._payload(self._completed(world, "E1"))
        self.assertEqual("PASS", payload["status"])
        self.assertEqual({TASK: f"{TASK}-A"}, payload["validated_heads"])
        self.assertNotIn(f"{TASK}-B", set(payload["validated_heads"].values()))

    def test_evidence_archive_does_not_retire_the_evidence_head_on_e2(self) -> None:
        world, inside, _outside = self._archive_world()
        payload = self._payload(self._completed(world, "E2", inside))
        self.assertEqual("PASS", payload["status"], payload)
        self.assertEqual({TASK: f"{TASK}-A"}, payload["validated_heads"])

    def test_record_outside_the_evidence_directory_is_outside_evidence(self) -> None:
        world, _inside, outside = self._archive_world()
        self._assert_codes(world, "E2", outside, frozenset({"OUTSIDE_EVIDENCE"}), passed=False)

    def test_reconciliation_suffix_under_evidence_is_a_second_head_on_e1(self) -> None:
        world, _focus = self._suffix_world()
        self._assert_codes(world, "E1", None, frozenset({"MULTIPLE_HEADS"}), passed=False)

    def test_reconciliation_suffix_under_evidence_is_a_second_head_on_e2(self) -> None:
        world, focus = self._suffix_world()
        self._assert_codes(world, "E2", focus, frozenset({"MULTIPLE_HEADS"}), passed=False)

    def test_execution_commit_collision_is_reconciliation_absent_on_e1(self) -> None:
        base, _focus = self._collision_world(False)
        held = self._payload(self._completed(base, "E1"))
        self.assertEqual("PASS", held["status"], held)
        self.assertEqual({TASK: "B"}, held["validated_heads"])
        world, _focus = self._collision_world(True)
        self._assert_codes(world, "E1", None, frozenset({"RECONCILIATION_ABSENT"}), passed=False)

    def test_execution_commit_collision_is_reconciliation_absent_on_e2(self) -> None:
        world, focus = self._collision_world(True)
        self._assert_codes(world, "E2", focus, frozenset({"RECONCILIATION_ABSENT"}), passed=False)

    def test_one_historical_key_on_two_records_is_ambiguous_on_e1(self) -> None:
        world, _focus = self._ambiguous_world()
        self._assert_codes(world, "E1", None, frozenset({"AMBIGUOUS_IDENTITY"}), passed=False)

    def test_one_historical_key_on_two_records_is_ambiguous_on_e2(self) -> None:
        world, focus = self._ambiguous_world()
        self._assert_codes(world, "E2", focus, frozenset({"AMBIGUOUS_IDENTITY"}), passed=False)

    def _assert_depth_accepted(self, entry: str) -> None:
        raw = document_at_depth(11)
        world = self._depth_world(raw)
        focus = _path("deep.json") if entry == "E2" else None
        payload = self._payload(self._completed(world, entry, focus))
        self.assertEqual("PASS", payload["status"], payload)
        if entry == "E3":
            self.assertEqual({}, payload["validated_heads"])
        else:
            self.assertEqual({TASK: f"{TASK}-deep"}, payload["validated_heads"])

    def _assert_depth_rejected(self, entry: str) -> None:
        focus = _path("deep.json") if entry == "E2" else None
        with self.subTest(document="depth-12"):
            bounded = self._depth_world(document_at_depth(12))
            self._assert_codes(bounded, entry, focus, frozenset({"UNREADABLE_JSON"}), passed=False)
        with self.subTest(document="depth-600"):
            nested = '{"extension":' + ("[" * 600) + "0" + ("]" * 600)
            nested += ',"record_id":"' + TASK + '-deep","task_id":"' + TASK + '"}'
            crashed = self._depth_world(nested.encode("utf-8") + b"\n")
            self._assert_codes(crashed, entry, focus, frozenset({"UNREADABLE_JSON"}), passed=False)

    def test_depth_11_is_loaded_on_e1(self) -> None:
        self._assert_depth_accepted("E1")

    def test_depth_11_is_loaded_on_e2(self) -> None:
        self._assert_depth_accepted("E2")

    def test_depth_11_is_loaded_on_e3(self) -> None:
        self._assert_depth_accepted("E3")

    def test_depth_above_the_limit_is_unreadable_json_on_e1(self) -> None:
        self._assert_depth_rejected("E1")

    def test_depth_above_the_limit_is_unreadable_json_on_e2(self) -> None:
        self._assert_depth_rejected("E2")

    def test_depth_above_the_limit_is_unreadable_json_on_e3(self) -> None:
        self._assert_depth_rejected("E3")

    def test_e3_on_one_manifest_does_not_fail_for_another_gate(self) -> None:
        world = self._two_gates(state_missing=False)
        root = self._payload(self._completed(world, "E1"))
        self.assertEqual("PASS", root["status"], root)
        self.assertEqual({"OCOR-DEV-0098": "OCOR-DEV-0098-X", TASK: f"{TASK}-B"}, root["validated_heads"])
        admitted = self._payload(self._completed(world, "E3"))
        self.assertEqual("PASS", admitted["status"], admitted)
        self.assertEqual([], admitted["findings"])
        self.assertNotIn("MANIFEST_UNLISTED", {item["code"] for item in admitted["findings"]})

    def test_e3_without_execution_state_is_not_unreadable_json(self) -> None:
        world = self._two_gates(state_missing=True)
        # The requested manifest and its listed files are enough. The absent state file is not a record.
        admitted = self._payload(self._completed(world, "E3"))
        self.assertEqual("PASS", admitted["status"], admitted)
        self.assertNotIn("UNREADABLE_JSON", {item["code"] for item in admitted["findings"]})
        self.assertEqual([], admitted["findings"])

    def test_removing_each_new_check_changes_the_outcome(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        for name, (entry, focus, world) in (
            ("OUTSIDE_EVIDENCE", ("E2", self._archive_world()[2], self._archive_world()[0])),
            ("AMBIGUOUS_IDENTITY", ("E1", None, self._ambiguous_world()[0])),
        ):
            with self.subTest(check=name):
                start = f"# CHECK {name}\n"
                end = f"# END CHECK {name}\n"
                if start not in source or end not in source or source.index(start) > source.index(end):
                    self.fail(f"production is missing the marked check {name}")
                block = source.split(start, 1)[1].split(end, 1)[0]
                mutated = source.replace(start + block + end, start + "    return []\n" + end, 1)
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(mutated, encoding="utf-8")
                    expected = self._payload(self._completed(world, entry, focus))
                    self.assertIn(name, {item["code"] for item in expected["findings"]})
                    produced = _production(world, entry, focus, script)
                self.assertNotIn(name, {item.code for item in produced.findings})


class ClosureOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-REDESIGN-NO-GO (2026-11-28) option 1.

    The six blocking findings are oracle comparisons. They are not cells 70–75.
    This class does not subclass the redesign tests: unittest would collect them twice.
    """

    _module = RedesignOption1Tests._module
    _completed = RedesignOption1Tests._completed
    _payload = RedesignOption1Tests._payload
    _assert_codes = RedesignOption1Tests._assert_codes
    _two_gates = RedesignOption1Tests._two_gates

    def _select(self, graph: object) -> dict[str, object]:
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                decision = select(graph)  # type: ignore[misc]
            finally:
                os.chdir(previous)
        self.assertIsInstance(decision, dict)
        return decision

    def _graph(self, world: World) -> dict[str, object]:
        """The explicit graph ``select_graph`` consumes. Bytes match ``materialise``."""
        self.assertIsNone(world.state_bytes)
        manifests: list[dict[str, object]] = []
        for manifest in world.manifests:
            body = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
            manifests.append(
                {
                    "path": manifest.relative_path,
                    "raw": (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8"),
                }
            )
        return {
            "completed": list(world.completed),
            "manifests": manifests,
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)} for record in world.records],
        }

    def _e1(self, decision: Mapping[str, object]) -> Mapping[str, object]:
        entries = decision["entries"]
        self.assertIsInstance(entries, dict)
        entry = entries["E1"]  # type: ignore[index]
        self.assertIsInstance(entry, dict)
        return entry

    def _codes(self, payload: Mapping[str, object]) -> list[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return sorted(str(item["code"]) for item in findings)  # type: ignore[index]

    def _unreadable_tasks(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["task_id"]) for item in findings if item["code"] == "UNREADABLE_JSON"}  # type: ignore[index]

    def test_one_acquisition_reads_each_input_once(self) -> None:
        """One acquisition. Each path is read at most once. Projections do not rescan."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select), "production must expose select_graph")
        old = _record("old.json", f"{TASK}-old")
        nxt = _record("next.json", f"{TASK}-next", old.record_id)
        manifest = _manifest_for(("old.json", "next.json"))
        world = _world((old, nxt), manifest=manifest)
        graph = self._graph(world)
        reads: list[str] = []
        original = module.Store.read

        def counted(store: object, relative: str) -> bytes | None:
            reads.append(relative)
            return original(store, relative)  # type: ignore[misc]

        module.Store.read = counted  # type: ignore[method-assign]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                previous = os.getcwd()
                os.chdir(tmp)
                try:
                    decision = select(graph)  # type: ignore[misc]
                finally:
                    os.chdir(previous)
        finally:
            module.Store.read = original  # type: ignore[method-assign]
        seen: dict[str, int] = {}
        for path in reads:
            seen[path] = seen.get(path, 0) + 1
        repeated = {path: count for path, count in seen.items() if count > 1}
        with self.subTest(check="status"):
            self.assertEqual("PASS", self._e1(decision)["status"])
        with self.subTest(check="acquired"):
            self.assertTrue(reads)
        with self.subTest(check="once"):
            self.assertEqual({}, repeated)

    def test_empty_object_completed_set_does_not_pass_on_the_pure_entry(self) -> None:
        """``{}`` does not become ``[]`` and does not PASS on the pure entry."""
        with self.subTest(completed="object"):
            decision = self._select({"completed": {}, "manifests": [], "reconciliations": [], "records": []})
            entry = self._e1(decision)
            self.assertNotEqual("PASS", entry["status"])
            self.assertEqual(["UNREADABLE_JSON"], self._codes(entry))
        with self.subTest(completed="empty-list"):
            decision = self._select({"completed": [], "manifests": [], "reconciliations": [], "records": []})
            self.assertEqual("PASS", self._e1(decision)["status"])

    def test_absent_completed_set_does_not_pass_on_the_pure_entry(self) -> None:
        """A graph with no completed key is unreadable on the pure entry."""
        graph = {"manifests": [], "reconciliations": [], "records": []}
        self.assertNotIn("completed", graph)
        entry = self._e1(self._select(graph))
        self.assertNotEqual("PASS", entry["status"])
        self.assertEqual(["UNREADABLE_JSON"], self._codes(entry))

    def test_cli_and_pure_entry_agree_on_the_rejected_completed_object(self) -> None:
        """CLI and the pure entry share status and codes. The rejected object is not PASS."""
        with self.subTest(graph="valid"):
            old = _record("old.json", f"{TASK}-old")
            nxt = _record("next.json", f"{TASK}-next", old.record_id)
            world = _world((old, nxt), manifest=_manifest_for(("old.json", "next.json")))
            cli = self._payload(self._completed(world, "E1"))
            pure = self._e1(self._select(self._graph(world)))
            self.assertEqual("PASS", cli["status"])
            self.assertEqual(cli["status"], pure["status"])
            self.assertEqual(self._codes(cli), self._codes(pure))
            self.assertEqual(cli["validated_heads"], pure["validated_heads"])
        with self.subTest(graph="completed-object"):
            raw = (json.dumps({"completed_evidence_tasks": {}}) + "\n").encode("utf-8")
            world = World((), (), (), (), state_bytes=raw)
            cli = self._payload(self._completed(world, "E1"))
            pure = self._e1(self._select({"completed": {}, "manifests": [], "reconciliations": [], "records": []}))
            self.assertEqual("FAIL", cli["status"])
            self.assertEqual(["UNREADABLE_JSON"], self._codes(cli))
            self.assertNotEqual("PASS", pure["status"])
            self.assertEqual(cli["status"], pure["status"])
            self.assertEqual(self._codes(cli), self._codes(pure))

    def _gates_with_unlisted(self, *, state_missing: bool) -> World:
        base = self._two_gates(state_missing=state_missing)
        extra = Record(
            "reports/evidence/G1/extra.json",
            literal=_document("OCOR-DEV-0098", "OCOR-DEV-0098-Y"),
        )
        return World(
            base.completed,
            (*base.records, extra),
            base.reconciliations,
            base.manifests,
            base.state_bytes,
            base.state_unreadable,
            state_missing,
        )

    def _e3_audit(self, *, state_missing: bool) -> tuple[str, list[dict[str, str]], list[str], list[str]]:
        module = self._module()
        world = self._gates_with_unlisted(state_missing=state_missing)

        class Audited(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.reads: list[str] = []
                self.listings: list[str] = []

            def read(self, relative: str) -> bytes | None:
                self.reads.append(relative)
                return super().read(relative)

            def files(self, prefix: str) -> list[str]:
                self.listings.append(prefix)
                return super().files(prefix)

            def list_dir(self, prefix: str) -> list[str]:
                self.listings.append(prefix)
                return super().list_dir(prefix)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = Audited(root)
            status, findings, _heads = module.evaluate(store, "E3", None, "reports/evidence/G0/MANIFEST.json")
            return status, findings, list(store.reads), list(store.listings)

    def test_e3_read_audit_uses_two_gates(self) -> None:
        """E3 opens neither the state file nor the other gate, present or absent."""
        allowed = {
            "reports/evidence/G0/a.json",
            "reports/evidence/G0/b.json",
            "reports/evidence/G0/MANIFEST.json",
        }
        state = "reports/development/EXECUTION_STATE.json"
        for state_missing in (False, True):
            with self.subTest(state_missing=state_missing):
                status, findings, reads, listings = self._e3_audit(state_missing=state_missing)
                self.assertEqual("PASS", status, findings)
                self.assertEqual([], findings)
                self.assertIn("reports/evidence/G0/MANIFEST.json", reads)
                self.assertNotIn(state, reads)
                self.assertFalse(any(path.startswith("reports/evidence/G1/") for path in reads), reads)
                self.assertNotIn("reports/evidence", listings)
                self.assertFalse(
                    any(prefix == "reports/evidence/G1" or prefix.startswith("reports/evidence/G1/") for prefix in listings),
                    listings,
                )
                self.assertTrue(set(reads) <= allowed, reads)

    def test_class_16_presence_stays_inside_the_requested_manifest_directory(self) -> None:
        """An unlisted file of the other gate is not read and that directory is not listed."""
        for state_missing in (False, True):
            with self.subTest(state_missing=state_missing):
                status, findings, reads, listings = self._e3_audit(state_missing=state_missing)
                self.assertEqual("PASS", status, findings)
                self.assertNotIn("MANIFEST_UNLISTED", {item["code"] for item in findings})
                self.assertNotIn("reports/evidence/G1/extra.json", reads)
                self.assertFalse(any(path.startswith("reports/evidence/G1/") for path in reads), reads)
                self.assertFalse(
                    any(prefix == "reports/evidence/G1" or prefix.startswith("reports/evidence/G1/") for prefix in listings),
                    listings,
                )

    def _depth_pair(self, raw: bytes, *, sibling: bool) -> tuple[World, str, str | None]:
        other = "OCOR-DEV-0098"
        deep = Record(_path("b.json"), literal=raw)
        other_record = Record("reports/evidence/G1/x.json", literal=_document(other, f"{other}-X"))
        records: list[Record] = [deep, other_record]
        listed = [ManifestEntry("b.json", TASK)]
        readable: str | None = None
        if sibling:
            head = Record(_path("a.json"), literal=_document(TASK, f"{TASK}-A"))
            records.insert(0, head)
            listed.insert(0, ManifestEntry("a.json", TASK))
            readable = head.path
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", tuple(listed)),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("x.json", other),)),
        )
        world = World((TASK, other), tuple(records), (), manifests)
        return world, deep.path, readable

    def test_depth_rejection_keeps_the_task_with_a_second_completed_task(self) -> None:
        """Depth 11 still loads. Depth 12 names the task, and the readable sibling does not PASS."""
        with self.subTest(document="depth-11"):
            world, focus, _readable = self._depth_pair(document_at_depth(11), sibling=False)
            payload = self._payload(self._completed(world, "E2", focus))
            self.assertEqual("PASS", payload["status"], payload)
            self.assertEqual({TASK: f"{TASK}-deep"}, payload["validated_heads"])
        world, deep, readable = self._depth_pair(document_at_depth(12), sibling=True)
        assert readable is not None
        with self.subTest(document="depth-12", entry="E2", focus="readable"):
            payload = self._payload(self._completed(world, "E2", readable))
            self.assertNotEqual("PASS", payload["status"])
            self.assertEqual({TASK}, self._unreadable_tasks(payload), payload)
        with self.subTest(document="depth-12", entry="E2", focus="rejected"):
            payload = self._payload(self._completed(world, "E2", deep))
            self.assertNotEqual("PASS", payload["status"])
            self.assertEqual({TASK}, self._unreadable_tasks(payload), payload)
        with self.subTest(document="depth-12", entry="E1"):
            payload = self._payload(self._completed(world, "E1"))
            self.assertNotEqual("PASS", payload["status"])
            self.assertEqual({TASK}, self._unreadable_tasks(payload), payload)
        with self.subTest(document="depth-12", entry="select"):
            entries = self._select(self._graph(world))["entries"]
            self.assertIsInstance(entries, dict)
            projected_records = entries["E2"]  # type: ignore[index]
            self.assertIn(deep, projected_records)
            projected = projected_records[deep]
            self.assertNotEqual("PASS", projected["status"])
            self.assertEqual({TASK}, self._unreadable_tasks(projected), projected)

    def _record_id_commit_world(self, collide: bool) -> tuple[World, str, str]:
        """The second head's commit is the predecessor ``record_id`` only when ``collide`` is set."""
        predecessor = _record("a.json", "a" * 40)
        successor = _record("b.json", f"{TASK}-S", predecessor.record_id)
        commit = predecessor.record_id if collide else "b" * 40
        second = _record("c.json", f"{TASK}-H", commit=commit)
        return _world((predecessor, successor, second)), successor.path, second.path

    def test_canonical_record_id_arc_prevails_over_the_commit(self) -> None:
        """An arc already resolved on ``record_id`` prevails over historical reconciliation by commit."""
        for collide in (True, False):
            world, successor, second = self._record_id_commit_world(collide)
            with self.subTest(collide=collide, entry="E1"):
                self._assert_codes(world, "E1", None, frozenset({"MULTIPLE_HEADS"}), passed=False)
            for focus in (second, successor):
                with self.subTest(collide=collide, entry="E2", focus=Path(focus).name):
                    self._assert_codes(world, "E2", focus, frozenset({"MULTIPLE_HEADS"}), passed=False)

    def test_exact_long_historical_form_needs_no_second_alias(self) -> None:
        """The long form alone names the reference blob. The test adds no second alias."""
        blob = "reports/evidence/G4/OCOR-DEV-0049.json"
        digest = "c2355d6d25714fb21b03f473c330d997e3ba4749bfc123ae490c4938c6c2683f"
        raw = (ROOT / blob).read_bytes()
        self.assertEqual(digest, _sha256(raw))
        document = json.loads(raw.decode("utf-8"))
        self.assertEqual("OCOR-DEV-0049", document["task_id"])
        self.assertNotIn("record_id", document)
        long_form = (
            f"{blob}@sha256:{digest} "
            "(sigillato in df444af855e884d7783612b302e008b90105fe13, "
            "GO OCOR-DEV-0049-b14e4bf; nessun record_id)"
        )
        task_id = "OCOR-DEV-0049"
        sealed = "OCOR-DEV-0049-sealed"
        successor_id = "OCOR-DEV-0049-next"
        recon = Reconciliation(task_id, sealed, (), ((long_form, sealed),), blob)
        keys = {key for key, _value in recon.reconciles}
        banned = {blob, f"{blob}@sha256:{digest}"}
        commit = document.get("commit")
        if isinstance(commit, str):
            banned.add(commit)
        self.assertEqual({long_form}, keys)
        self.assertTrue(keys.isdisjoint(banned))
        historical = Record(blob, literal=raw)
        successor = Record(
            "reports/evidence/G4/next.json",
            literal=_document(task_id, successor_id, long_form),
        )
        manifest = Manifest(
            "reports/evidence/G4/MANIFEST.json",
            (
                ManifestEntry("OCOR-DEV-0049.json", task_id),
                ManifestEntry("next.json", task_id),
            ),
        )
        world = World((task_id,), (historical, successor), (recon,), (manifest,))
        for entry, focus in (("E1", None), ("E2", successor.path)):
            with self.subTest(entry=entry):
                payload = self._payload(self._completed(world, entry, focus))
                self.assertEqual("PASS", payload["status"], payload)
                self.assertEqual({task_id: successor_id}, payload["validated_heads"])
                self.assertNotIn("RECONCILIATION_ABSENT", set(self._codes(payload)))
                self.assertNotIn("SUPERSEDES_UNRESOLVED", set(self._codes(payload)))

    def _agree(self, world: World, entry: str, focus: str | None = None, manifest: str | None = None) -> Outcome:
        """The standard-library oracle and the production CLI on the same world."""
        expected = evaluate(world, entry, focus, manifest)
        produced = _production(world, entry, focus)
        self.assertEqual(expected, produced)
        return expected

    def _production_e3_reads(self, world: World, manifest_path: str) -> list[str]:
        module = self._module()

        class Audited(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.reads: list[str] = []

            def read(self, relative: str) -> bytes | None:
                self.reads.append(relative)
                return super().read(relative)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = Audited(root)
            module.evaluate(store, "E3", None, manifest_path)
            return list(store.reads)

    def test_oracle_matches_production_on_the_sixty_nine_cells_and_six_findings(self) -> None:
        """Option 1: the oracle meets production on the 69 cells and the six findings.

        The 51 matrix cells are already compared by ``ProductionTests``. The 18
        redesign cells are the forms carried from the previous verdict. The six
        findings of ``OCOR-DEV-REM-0068-bb9986ce1b32-redesign`` are compared here,
        including the paths E3 reads.
        """
        redesign = RedesignOption1Tests()
        archive, inside, outside = redesign._archive_world()
        self._agree(archive, "E1")
        self._agree(archive, "E2", inside)
        self._agree(archive, "E2", outside)
        suffix, suffix_focus = redesign._suffix_world()
        self._agree(suffix, "E1")
        self._agree(suffix, "E2", suffix_focus)
        held, _held_focus = redesign._collision_world(False)
        self._agree(held, "E1")
        collision, collision_focus = redesign._collision_world(True)
        self._agree(collision, "E1")
        self._agree(collision, "E2", collision_focus)
        ambiguous, ambiguous_focus = redesign._ambiguous_world()
        self._agree(ambiguous, "E1")
        self._agree(ambiguous, "E2", ambiguous_focus)
        deep = _path("deep.json")
        accepted = redesign._depth_world(document_at_depth(11))
        manifest = accepted.manifests[0].relative_path
        self._agree(accepted, "E1")
        self._agree(accepted, "E2", deep)
        self._agree(accepted, "E3", manifest=manifest)
        rejected = redesign._depth_world(document_at_depth(12))
        rejected_manifest = rejected.manifests[0].relative_path
        self._agree(rejected, "E1")
        self._agree(rejected, "E2", deep)
        self._agree(rejected, "E3", manifest=rejected_manifest)
        present = redesign._two_gates(state_missing=False)
        gate = present.manifests[0].relative_path
        self._agree(present, "E1")
        self._agree(present, "E3", manifest=gate)
        absent = redesign._two_gates(state_missing=True)
        self._agree(absent, "E3", manifest=absent.manifests[0].relative_path)
        for state_missing in (False, True):
            world = self._gates_with_unlisted(state_missing=state_missing)
            manifest_path = world.manifests[0].relative_path
            self._agree(world, "E3", manifest=manifest_path)
            reads = self._production_e3_reads(world, manifest_path)
            self.assertEqual(_e3_reads(world, manifest_path), frozenset(reads))
            self.assertNotIn("reports/development/EXECUTION_STATE.json", reads)
            self.assertFalse(any(path.startswith("reports/evidence/G1/") for path in reads), reads)
        for collide in (True, False):
            world, successor, second = self._record_id_commit_world(collide)
            self._agree(world, "E1")
            self._agree(world, "E2", successor)
            self._agree(world, "E2", second)
        bounded, deep_path, readable = self._depth_pair(document_at_depth(12), sibling=True)
        assert readable is not None
        self._agree(bounded, "E1")
        self._agree(bounded, "E2", readable)
        self._agree(bounded, "E2", deep_path)
        loaded, _focus, _readable = self._depth_pair(document_at_depth(11), sibling=False)
        self._agree(loaded, "E2", _focus)
        blob = "reports/evidence/G4/OCOR-DEV-0049.json"
        raw = (ROOT / blob).read_bytes()
        digest = _sha256(raw)
        long_form = (
            f"{blob}@sha256:{digest} "
            "(sigillato in df444af855e884d7783612b302e008b90105fe13, "
            "GO OCOR-DEV-0049-b14e4bf; nessun record_id)"
        )
        task_id = "OCOR-DEV-0049"
        recon = Reconciliation(task_id, "OCOR-DEV-0049-sealed", (), ((long_form, "OCOR-DEV-0049-sealed"),), blob)
        historical = Record(blob, literal=raw)
        successor_record = Record(
            "reports/evidence/G4/next.json",
            literal=_document(task_id, "OCOR-DEV-0049-next", long_form),
        )
        long_manifest = Manifest(
            "reports/evidence/G4/MANIFEST.json",
            (ManifestEntry("OCOR-DEV-0049.json", task_id), ManifestEntry("next.json", task_id)),
        )
        long_world = World((task_id,), (historical, successor_record), (recon,), (long_manifest,))
        self._agree(long_world, "E1")
        self._agree(long_world, "E2", successor_record.path)
        empty_state = (json.dumps({"completed_evidence_tasks": {}}) + "\n").encode("utf-8")
        empty_world = World((), (), (), (), state_bytes=empty_state)
        empty = self._agree(empty_world, "E1")
        self.assertEqual(frozenset({"UNREADABLE_JSON"}), {item.code for item in empty.findings})
        pure = self._e1(self._select({"completed": {}, "manifests": [], "reconciliations": [], "records": []}))
        self.assertEqual(empty.status, pure["status"])
        self.assertEqual(["UNREADABLE_JSON"], self._codes(pure))

    def test_lone_surrogate_task_id_stays_out_of_the_emitted_json(self) -> None:
        """A rejected document whose root task_id is a lone surrogate still emits JSON.

        ``_loads`` refuses the document. The delimited read must not put that
        surrogate into the finding: ``json.dumps`` would then raise and the CLI
        would not return the contract object.
        """
        raw = b'{"task_id": "OCOR-DEV-0099\\uD800", "record_id": "x"}\n'
        world = _world((Record(_path("bad.json"), broken=True, literal=raw),))
        produced = self._agree(world, "E1")
        self.assertEqual(
            frozenset({("OCOR-DEV-0099", "MANIFEST_UNLISTED"), ("OCOR-DEV-0099", "UNREADABLE_JSON")}),
            {(item.task_id, item.code) for item in produced.findings},
        )
        for item in produced.findings:
            self.assertFalse(_lone_surrogate(item.task_id))
        decision = self._select(
            {
                "completed": [TASK],
                "manifests": [],
                "reconciliations": [],
                "records": [{"path": _path("bad.json"), "raw": raw}],
            }
        )
        encoded = json.dumps(decision, ensure_ascii=False).encode("utf-8")
        self.assertTrue(encoded)
        entry = self._e1(decision)
        self.assertEqual(["MANIFEST_UNLISTED", "UNREADABLE_JSON"], self._codes(entry))
        self.assertEqual({TASK}, self._unreadable_tasks(entry))

    def test_declared_cell_count_stays_69(self) -> None:
        """51 matrix cells plus 18 redesign cells. The six findings are not extra cells."""
        added = (
            "the pure-function projection",
            "reports/evidence-archive on E1",
            "reports/evidence-archive on E2",
            "E2 OUTSIDE_EVIDENCE",
            "second.reconciliation.json under evidence on E1",
            "second.reconciliation.json under evidence on E2",
            "the execution-commit collision on E1",
            "the execution-commit collision on E2",
            "AMBIGUOUS_IDENTITY on E1",
            "AMBIGUOUS_IDENTITY on E2",
            "depth 11 accepted on E1",
            "depth 11 accepted on E2",
            "depth 11 accepted on E3",
            "depth 12 rejected on E1",
            "depth 12 rejected on E2",
            "depth 12 rejected on E3",
            "the foreign-record E3 case",
            "E3 without the state file",
        )
        blocking = ("VF-001", "VF-002", "VF-003", "VF-004", "VF-005", "VF-006")
        self.assertEqual(18, len(added))
        self.assertEqual(69, 51 + len(added))
        self.assertEqual(6, len(blocking))
        self.assertNotIn("VF-007", blocking)
        self.assertTrue(set(blocking).isdisjoint(added))


def _nested_completed(depth: int) -> list[object]:
    """Completed set whose contract depth is ``depth``. ``[]`` is depth 1. No recursion."""
    if depth < 1:
        raise ValueError(depth)
    value: list[object] = []
    for _ in range(depth - 1):
        value = [value]
    return value


def _completed_state_bytes(depth: int) -> bytes:
    """State document whose ``completed_evidence_tasks`` value has contract depth ``depth``.

    The bytes are built with a loop. ``json.dumps`` is not used: a depth past the
    interpreter limit must not raise ``RecursionError`` in the test.
    """
    body = "[]"
    for _ in range(depth - 1):
        body = f"[{body}]"
    return f'{{"completed_evidence_tasks": {body}}}\n'.encode("utf-8")


class ClosureNoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-CLOSURE-NO-GO (2026-11-28) option 1.

    BR-003: the link is the reverse traceability of the current-head gate required
    by LLD v1.1 section 8 and is not a product qualifying case.

    The five findings of verdict OCOR-DEV-REM-0068-8ed01d00ecd3-0 are not cells of
    the 69. This class does not subclass the closure tests: unittest would collect
    them twice. Tests this verdict already records as green stay in their classes.
    """

    _module = RedesignOption1Tests._module
    _completed = RedesignOption1Tests._completed
    _payload = RedesignOption1Tests._payload
    _select = ClosureOption1Tests._select
    _graph = ClosureOption1Tests._graph

    def test_reverse_traceability_names_only_br_003(self) -> None:
        """The module names BR-003 and no other requirement. The link is not a product case."""
        source = Path(__file__).read_text(encoding="utf-8")
        found = set(re.findall(r"\b(?:BR|FR|NFR)-\d{3}\b", source))
        self.assertEqual({"BR-003"}, found)
        self.assertIn(
            "the link is the reverse traceability of the current-head gate required by LLD v1.1 section 8 and is not a product qualifying case",
            source,
        )

    def _same_directory_unlisted(self, *, state_missing: bool) -> World:
        """G0 lists only ``a.json``. ``unlisted.json`` sits beside it. G1 is another task."""
        listed = Record("reports/evidence/G0/a.json", literal=_document("OCOR-DEV-0096", "OCOR-DEV-0096-A"))
        hidden = Record("reports/evidence/G0/unlisted.json", literal=_document("OCOR-DEV-0096", "OCOR-DEV-0096-U"))
        other = Record("reports/evidence/G1/x.json", literal=_document("OCOR-DEV-0097", "OCOR-DEV-0097-X"))
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", "OCOR-DEV-0096"),)),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("x.json", "OCOR-DEV-0097"),)),
        )
        return World(
            ("OCOR-DEV-0096", "OCOR-DEV-0097"),
            (listed, hidden, other),
            (),
            manifests,
            state_missing=state_missing,
        )

    def _e3_perimeter(self, world: World) -> tuple[str, list[dict[str, str]], list[str], list[str]]:
        module = self._module()
        manifest_path = "reports/evidence/G0/MANIFEST.json"

        class Audited(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.reads: list[str] = []
                self.listings: list[str] = []

            def read(self, relative: str) -> bytes | None:
                self.reads.append(relative)
                return super().read(relative)

            def files(self, prefix: str) -> list[str]:
                self.listings.append(prefix)
                return super().files(prefix)

            def list_dir(self, prefix: str) -> list[str]:
                self.listings.append(prefix)
                return super().list_dir(prefix)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = Audited(root)
            status, findings, _heads = module.evaluate(store, "E3", None, manifest_path)
            return status, findings, list(store.reads), list(store.listings)

    def test_e3_does_not_read_an_unlisted_json_in_the_requested_directory(self) -> None:
        """E3 emits MANIFEST_UNLISTED for ``unlisted.json`` and does not read its bytes.

        State present and state absent share that perimeter. Another gate is not
        visited. The oracle lists the manifest and the members it names.
        """
        unlisted = "reports/evidence/G0/unlisted.json"
        state = "reports/development/EXECUTION_STATE.json"
        other_gate = "reports/evidence/G1/"
        perimeters: list[tuple[list[str], list[str]]] = []
        for state_missing in (False, True):
            world = self._same_directory_unlisted(state_missing=state_missing)
            manifest_path = "reports/evidence/G0/MANIFEST.json"
            allowed = _e3_reads(world, manifest_path)
            self.assertNotIn(unlisted, allowed)
            self.assertIn(manifest_path, allowed)
            self.assertIn("reports/evidence/G0/a.json", allowed)
            status, findings, reads, listings = self._e3_perimeter(world)
            codes = {item["code"] for item in findings}
            with self.subTest(state_missing=state_missing, check="class-16"):
                self.assertIn("MANIFEST_UNLISTED", codes)
                self.assertNotEqual("PASS", status)
            with self.subTest(state_missing=state_missing, check="unread"):
                self.assertNotIn(unlisted, reads)
                self.assertEqual(allowed, frozenset(reads))
            with self.subTest(state_missing=state_missing, check="state"):
                self.assertNotIn(state, reads)
            with self.subTest(state_missing=state_missing, check="other-gate"):
                self.assertFalse(any(path.startswith(other_gate) for path in reads), reads)
                self.assertFalse(
                    any(prefix == "reports/evidence/G1" or prefix.startswith(other_gate) for prefix in listings),
                    listings,
                )
            with self.subTest(state_missing=state_missing, check="name-visible"):
                self.assertIn("reports/evidence/G0", listings)
            perimeters.append((reads, listings))
        self.assertEqual(perimeters[0], perimeters[1])

    def _type_rejection_world(self, rejected: bytes) -> tuple[World, str, str]:
        """Two completed tasks. The rejected record keeps root task ``OCOR-DEV-0096``."""
        focus_task = "OCOR-DEV-0096"
        other = "OCOR-DEV-0097"
        rejected_path = "reports/evidence/G0/b.json"
        readable_path = "reports/evidence/G1/a.json"
        records = (
            Record(rejected_path, literal=rejected),
            Record(readable_path, literal=_document(other, f"{other}-A")),
        )
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("b.json", focus_task),)),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("a.json", other),)),
        )
        world = World((focus_task, other), records, (), manifests)
        return world, rejected_path, readable_path

    def test_type_rejection_keeps_the_root_task_when_another_task_is_completed(self) -> None:
        """A later type rejection names OCOR-DEV-0096. The other completed task stays PASS."""
        focus_task = "OCOR-DEV-0096"
        other = "OCOR-DEV-0097"
        cases = (
            ("supersedes-list", {"record_id": f"{focus_task}-B", "supersedes": ["B"], "task_id": focus_task}),
            ("record-id-not-string", {"record_id": 1, "task_id": focus_task}),
            ("commit-not-string", {"commit": 1, "record_id": f"{focus_task}-B", "task_id": focus_task}),
        )
        for name, payload in cases:
            raw = (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
            world, rejected_path, readable_path = self._type_rejection_world(raw)
            with self.subTest(case=name, record="rejected"):
                completed = self._completed(world, "E2", rejected_path)
                self.assertEqual(1, completed.returncode, completed.stdout)
                produced = self._payload(completed)
                self.assertEqual("FAIL", produced["status"])
                unreadable = {
                    str(item["task_id"])
                    for item in produced["findings"]  # type: ignore[index]
                    if item["code"] == "UNREADABLE_JSON"
                }
                self.assertEqual({focus_task}, unreadable, produced)
                self.assertNotIn("UNSCOPED", unreadable)
            with self.subTest(case=name, record="other-task"):
                completed = self._completed(world, "E2", readable_path)
                self.assertEqual(0, completed.returncode, completed.stdout)
                produced = self._payload(completed)
                self.assertEqual("PASS", produced["status"], produced)
                self.assertEqual({other: f"{other}-A"}, produced["validated_heads"])

    def test_cli_and_select_graph_reject_a_deep_completed_set_without_recursion_error(self) -> None:
        """Depth 12 and depth 1200 are FAIL UNREADABLE_JSON on the CLI and on select_graph."""
        for depth in (12, 1200):
            with self.subTest(depth=depth, entry="CLI"):
                world = World((), (), (), (), state_bytes=_completed_state_bytes(depth))
                completed = self._completed(world, "E1")
                self.assertEqual(1, completed.returncode, completed.stderr[-800:])
                self.assertNotIn("Traceback", completed.stderr)
                self.assertNotIn("RecursionError", completed.stderr)
                produced = self._payload(completed)
                self.assertEqual("FAIL", produced["status"])
                self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in produced["findings"]])  # type: ignore[index]
            with self.subTest(depth=depth, entry="select_graph"):
                graph = {
                    "completed": _nested_completed(depth),
                    "manifests": [],
                    "reconciliations": [],
                    "records": [],
                }
                try:
                    decision = self._select(graph)
                except RecursionError as exc:
                    self.fail(f"select_graph propagated RecursionError at depth {depth}: {exc}")
                entries = decision["entries"]
                self.assertIsInstance(entries, dict)
                entry = entries["E1"]  # type: ignore[index]
                self.assertEqual("FAIL", entry["status"])
                self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in entry["findings"]])
                self.assertNotIn("RecursionError", json.dumps(decision))

    def _finding_pairs(self, findings: object) -> set[tuple[str, str]]:
        self.assertIsInstance(findings, list)
        return {(str(item["task_id"]), str(item["code"])) for item in findings}  # type: ignore[index]

    def _e3_pairs(self, world: World, manifest_path: str) -> tuple[set[tuple[str, str]], set[tuple[str, str]], set[tuple[str, str]]]:
        """Oracle, CLI, and select_graph pairs for one readable E3 manifest."""
        self.assertEqual(manifest_path, world.manifests[0].relative_path)
        oracle = evaluate(world, "E3", None, manifest_path)
        oracle_pairs = {(item.task_id, item.code) for item in oracle.findings}
        produced = self._payload(self._completed(world, "E3"))
        cli_pairs = self._finding_pairs(produced["findings"])
        pure = self._select(self._graph(world))["entries"]["E3"][manifest_path]  # type: ignore[index]
        pure_pairs = self._finding_pairs(pure["findings"])  # type: ignore[index]
        return oracle_pairs, cli_pairs, pure_pairs

    def test_readable_manifest_e3_ignores_unlisted_bodies(self) -> None:
        """A readable manifest yields MANIFEST_UNLISTED from the name, not the body.

        The unlisted file may be unreadable, readable and of this task, or readable
        and of another task. State present and state absent share the E3 outcome.
        CLI, select_graph, and the oracle name the listed task. This is not a new cell.
        """
        listed = _record("head.json", f"{TASK}-head")
        manifest_path = f"reports/evidence/{GATE}/MANIFEST.json"
        other = "OCOR-DEV-0097"
        bodies = {
            "unreadable": Record(_path("unlisted.json"), unreadable=True),
            "same-task": _record("unlisted.json", f"{TASK}-extra"),
            "other-task": Record(_path("unlisted.json"), literal=_document(other, f"{other}-A")),
        }
        for state_missing in (False, True):
            for name, hidden in bodies.items():
                world = _world((listed, hidden), manifest=_manifest_for(("head.json",)))
                world = World(
                    world.completed,
                    world.records,
                    world.reconciliations,
                    world.manifests,
                    state_missing=state_missing,
                )
                with self.subTest(state_missing=state_missing, body=name):
                    oracle_pairs, cli_pairs, pure_pairs = self._e3_pairs(world, manifest_path)
                    expected = {(TASK, "MANIFEST_UNLISTED")}
                    self.assertEqual(expected, oracle_pairs)
                    self.assertEqual(oracle_pairs, cli_pairs)
                    self.assertEqual(oracle_pairs, pure_pairs)
                    self.assertNotIn((TASK, "UNREADABLE_JSON"), pure_pairs)
                    self.assertNotIn((other, "MANIFEST_UNLISTED"), pure_pairs)

    def _linear_chain(self, count: int, *, head_first: bool) -> World:
        """``count`` records. ``H0000`` supersedes ``H0001``. Every record has ``record_id``.

        Head-first names sort the head first. Reverse names sort the head last.
        """
        records: list[Record] = []
        names: list[str] = []
        for index in range(count):
            record_id = f"H{index:04d}"
            supersedes = f"H{index + 1:04d}" if index + 1 < count else None
            slot = index if head_first else count - 1 - index
            name = f"r{slot:04d}.json"
            records.append(_record(name, record_id, supersedes))
            names.append(name)
        return _world(records, manifest=_manifest_for(tuple(names)))

    def test_linear_chain_past_the_interpreter_limit_has_one_head(self) -> None:
        """A valid chain of 1200 records PASSes in both name orders.

        The head-first order used to raise RecursionError from the cycle walk.
        The oracle, select_graph, and the CLI each return one head, ``H0000``.
        The completed-set depth test is a different document and is unchanged.
        Mutating ``check_cycle`` to return nothing still disagrees with the oracle
        on the two-record cycle; that proof stays in the existing mutation test.
        """
        count = 1200
        for head_first in (True, False):
            world = self._linear_chain(count, head_first=head_first)
            with self.subTest(head_first=head_first, entry="oracle"):
                outcome = evaluate(world, "E1")
                self.assertEqual("PASS", outcome.status)
                self.assertEqual(((TASK, "H0000"),), outcome.validated_heads)
                self.assertFalse(any(item.code == "CYCLE" for item in outcome.findings))
            with self.subTest(head_first=head_first, entry="select_graph"):
                try:
                    decision = self._select(self._graph(world))
                except RecursionError as exc:
                    self.fail(f"select_graph propagated RecursionError: {exc}")
                entry = decision["entries"]["E1"]  # type: ignore[index]
                self.assertEqual("PASS", entry["status"])
                self.assertEqual({TASK: "H0000"}, entry["validated_heads"])
                self.assertNotIn("RecursionError", json.dumps(decision))
            with self.subTest(head_first=head_first, entry="CLI"):
                completed = self._completed(world, "E1")
                self.assertEqual(0, completed.returncode, completed.stderr[-800:])
                self.assertNotIn("Traceback", completed.stderr)
                self.assertNotIn("RecursionError", completed.stderr)
                produced = self._payload(completed)
                self.assertEqual("PASS", produced["status"])
                self.assertEqual({TASK: "H0000"}, produced["validated_heads"])

    def test_surrogate_pair_in_a_rejected_task_id_is_kept(self) -> None:
        """A JSON surrogate pair is one task id. A non-JSON hex escape is not.

        Depth 12 with the default ASCII escapes used to drop the root task.
        E2 on the readable sibling and on the rejected record then failed closed
        only for the UTF-8 spelling. Both spellings name the same task. The other
        completed task stays PASS.
        """
        focus = "OCOR-DEV-0096\U0001F600"
        other = "OCOR-DEV-0097"
        rejected_path = "reports/evidence/G0/rejected.json"
        sibling_path = "reports/evidence/G0/sibling.json"
        other_path = "reports/evidence/G1/other.json"
        sibling = (
            json.dumps({"record_id": f"{focus}-ok", "task_id": focus}, ensure_ascii=False, sort_keys=True) + "\n"
        ).encode("utf-8")
        manifests = (
            Manifest(
                "reports/evidence/G0/MANIFEST.json",
                (ManifestEntry("rejected.json", focus), ManifestEntry("sibling.json", focus)),
            ),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("other.json", other),)),
        )
        for ensure_ascii in (True, False):
            inner: object = "x"
            for _ in range(11):
                inner = {"k": inner}
            payload = {"nest": inner, "record_id": f"{focus}-rejected", "task_id": focus}
            self.assertEqual(12, json_depth(payload))
            rejected = (json.dumps(payload, ensure_ascii=ensure_ascii, sort_keys=True) + "\n").encode("utf-8")
            world = World(
                (focus, other),
                (
                    Record(rejected_path, literal=rejected),
                    Record(sibling_path, literal=sibling),
                    Record(other_path, literal=_document(other, f"{other}-A")),
                ),
                (),
                manifests,
            )
            for label, path in (("rejected", rejected_path), ("sibling", sibling_path)):
                with self.subTest(ensure_ascii=ensure_ascii, record=label):
                    completed = self._completed(world, "E2", path)
                    self.assertEqual(1, completed.returncode, completed.stdout)
                    produced = self._payload(completed)
                    self.assertEqual("FAIL", produced["status"])
                    unreadable = {
                        str(item["task_id"])
                        for item in produced["findings"]  # type: ignore[index]
                        if item["code"] == "UNREADABLE_JSON"
                    }
                    self.assertEqual({focus}, unreadable, produced)
                    self.assertNotIn("UNSCOPED", unreadable)
                    self.assertNotEqual("PASS", produced["status"])
            with self.subTest(ensure_ascii=ensure_ascii, record="other-task"):
                completed = self._completed(world, "E2", other_path)
                self.assertEqual(0, completed.returncode, completed.stdout)
                produced = self._payload(completed)
                self.assertEqual("PASS", produced["status"], produced)
                self.assertEqual({other: f"{other}-A"}, produced["validated_heads"])
        module = self._module()
        kept = module._top_level_task_id(b'{"score": NaN, "task_id": "\\ud83d\\ude00"}\n')
        self.assertEqual("\U0001F600", kept)
        self.assertIsNone(module._top_level_task_id(b'{"score": NaN, "task_id": "\\u+041"}\n'))
        self.assertIsNone(module._top_level_task_id(b'{"score": NaN, "task_id": "\\u1_ab"}\n'))

    def test_null_and_bool_type_rejection_keeps_the_root_task(self) -> None:
        """Null and bool are not strings. The root task stays. This does not loosen the int cases."""
        focus_task = "OCOR-DEV-0096"
        cases = (
            ("record-id-null", {"record_id": None, "task_id": focus_task}),
            ("record-id-bool", {"record_id": True, "task_id": focus_task}),
            ("supersedes-null", {"record_id": f"{focus_task}-B", "supersedes": None, "task_id": focus_task}),
            ("supersedes-bool", {"record_id": f"{focus_task}-B", "supersedes": False, "task_id": focus_task}),
            ("commit-null", {"commit": None, "record_id": f"{focus_task}-B", "task_id": focus_task}),
            ("commit-bool", {"commit": True, "record_id": f"{focus_task}-B", "task_id": focus_task}),
        )
        for name, payload in cases:
            raw = (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
            world, rejected_path, readable_path = self._type_rejection_world(raw)
            with self.subTest(case=name, record="rejected"):
                completed = self._completed(world, "E2", rejected_path)
                self.assertEqual(1, completed.returncode, completed.stdout)
                produced = self._payload(completed)
                self.assertEqual("FAIL", produced["status"])
                unreadable = {
                    str(item["task_id"])
                    for item in produced["findings"]  # type: ignore[index]
                    if item["code"] == "UNREADABLE_JSON"
                }
                self.assertEqual({focus_task}, unreadable, produced)
            with self.subTest(case=name, record="other-task"):
                completed = self._completed(world, "E2", readable_path)
                self.assertEqual(0, completed.returncode, completed.stdout)
                produced = self._payload(completed)
                self.assertEqual("PASS", produced["status"], produced)

    def test_oserror_on_read_or_list_emits_json(self) -> None:
        """Permission errors and a missing git binary are absent reads, not tracebacks.

        A mode-000 file that the directory listing still names stays an unreadable
        record. The state file in that mode is UNREADABLE_JSON for UNSCOPED. E2 with
        git absent from PATH returns JSON. Root ignores mode 000, so that part skips.
        """
        head = _record("head.json", f"{TASK}-head")
        world = _world((head,), manifest=_manifest_for(("head.json",)))
        manifest_path = world.manifests[0].relative_path
        if os.geteuid() != 0:
            module = self._module()
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                materialise(root, world)
                record_path = root / head.path
                record_path.chmod(0)
                try:
                    store = module.Store(root, None)
                    self.assertIsNone(store.read(head.path))
                    self.assertIn(head.path, store.files("reports/evidence"))
                    for args in (
                        ["--root", str(root)],
                        ["--root", str(root), "--manifest", manifest_path],
                    ):
                        with self.subTest(mode="record", args=args[-1]):
                            completed = subprocess.run(
                                [sys.executable, str(SCRIPT), *args],
                                cwd=root,
                                text=True,
                                capture_output=True,
                                check=False,
                            )
                            self.assertNotIn("Traceback", completed.stderr)
                            self.assertNotIn("PermissionError", completed.stderr)
                            produced = self._payload(completed)
                            self.assertEqual("FAIL", produced["status"])
                            self.assertIn("UNREADABLE_JSON", {item["code"] for item in produced["findings"]})  # type: ignore[index]
                            self.assertNotEqual("PASS", produced["status"])
                finally:
                    record_path.chmod(0o644)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                materialise(root, world)
                state = root / "reports" / "development" / "EXECUTION_STATE.json"
                state.chmod(0)
                try:
                    completed = subprocess.run(
                        [sys.executable, str(SCRIPT), "--root", str(root)],
                        cwd=root,
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                    self.assertNotIn("Traceback", completed.stderr)
                    self.assertNotIn("PermissionError", completed.stderr)
                    produced = self._payload(completed)
                    self.assertEqual("FAIL", produced["status"])
                    unreadable = {
                        str(item["task_id"])
                        for item in produced["findings"]  # type: ignore[index]
                        if item["code"] == "UNREADABLE_JSON"
                    }
                    self.assertEqual({"UNSCOPED"}, unreadable, produced)
                finally:
                    state.chmod(0o644)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            env = dict(os.environ)
            env["PATH"] = "/nonexistent"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "--execution-commit",
                    commit,
                    "--record",
                    head.path,
                ],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
                env=env,
            )
            self.assertNotIn("Traceback", completed.stderr)
            self.assertNotIn("FileNotFoundError", completed.stderr)
            produced = self._payload(completed)
            self.assertEqual("FAIL", produced["status"])
            self.assertEqual(["UNREADABLE_JSON"], sorted({item["code"] for item in produced["findings"]}))  # type: ignore[index]


class E3UnreadableManifestReformulationTests(unittest.TestCase):
    """Option 1 of OCOR-DEV-REM-0068-E3-UNREADABLE-MANIFEST-REFORMULATION (2026-11-29).

    Cell (17, E3) is ``UNREADABLE_JSON`` on ``UNSCOPED``. Cell (17, E1) stays on
    the task. An unreadable or absent manifest opens no directory JSON.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select

    def _pairs(self, findings: object) -> set[tuple[str, str]]:
        self.assertIsInstance(findings, list)
        return {(str(item["task_id"]), str(item["code"])) for item in findings}  # type: ignore[index]

    def _audit(self, world: World, manifest_path: str) -> tuple[str, list[dict[str, str]], list[str]]:
        module = self._module()

        class Audited(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.reads: list[str] = []

            def read(self, relative: str) -> bytes | None:
                self.reads.append(relative)
                return super().read(relative)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = Audited(root)
            status, findings, _heads = module.evaluate(store, "E3", None, manifest_path)
            return status, findings, list(store.reads)

    def test_cell_17_e3_is_unreadable_json_on_unscoped(self) -> None:
        """CLI, select_graph, and the oracle name UNSCOPED. The open audit skips head.json."""
        world, _focus = world_for(17, "E3")
        manifest_path = world.manifests[0].relative_path
        head = _path("head.json")
        state = "reports/development/EXECUTION_STATE.json"
        oracle = evaluate(world, "E3", None, manifest_path)
        expected = frozenset({("UNSCOPED", "UNREADABLE_JSON")})
        self.assertEqual(expected, {(item.task_id, item.code) for item in oracle.findings})
        self.assertEqual(oracle, _production(world, "E3"))
        status, findings, reads = self._audit(world, manifest_path)
        self.assertEqual("FAIL", status)
        self.assertEqual(expected, self._pairs(findings))
        self.assertEqual([manifest_path], reads)
        self.assertNotIn(head, reads)
        self.assertNotIn(state, reads)
        self.assertEqual(_e3_reads(world, manifest_path), frozenset(reads))
        graph = {
            "completed": list(world.completed),
            "manifests": [{"path": manifest_path, "raw": b"{\n"}],
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)} for record in world.records],
        }
        projected = self._select(graph)["entries"]["E3"][manifest_path]  # type: ignore[index]
        self.assertEqual("FAIL", projected["status"])
        self.assertEqual(expected, self._pairs(projected["findings"]))

    def test_cell_17_e1_stays_unreadable_json_on_the_task(self) -> None:
        """The unlisted unreadable JSON stays UNREADABLE_JSON on the task, with MANIFEST_UNLISTED for its name.

        OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE (2026-12-01) option 1 moves
        cell (17, E1): class 16 is decided by the name on E1 as on E3.
        """
        world, focus = world_for(17, "E1")
        self.assertTrue(any(record.unreadable and record.path == focus for record in world.records))
        oracle = evaluate(world, "E1")
        self.assertEqual(
            frozenset({(TASK, "MANIFEST_UNLISTED"), (TASK, "UNREADABLE_JSON")}),
            {(item.task_id, item.code) for item in oracle.findings},
        )
        self.assertEqual(oracle, _production(world, "E1"))

    def test_absent_manifest_opens_no_directory_json(self) -> None:
        """An absent manifest is UNREADABLE_JSON on UNSCOPED and does not open head.json."""
        head = _record("head.json", f"{TASK}-head")
        world = _world((head,))
        missing = "reports/evidence/G0/ABSENT.json"
        state = "reports/development/EXECUTION_STATE.json"
        oracle = evaluate(world, "E3", None, missing)
        expected = frozenset({("UNSCOPED", "UNREADABLE_JSON")})
        self.assertEqual(expected, {(item.task_id, item.code) for item in oracle.findings})
        status, findings, reads = self._audit(world, missing)
        self.assertEqual("FAIL", status)
        self.assertEqual(expected, self._pairs(findings))
        self.assertEqual([missing], reads)
        self.assertNotIn(head.path, reads)
        self.assertNotIn(state, reads)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", missing],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertEqual(1, completed.returncode, completed.stderr[-800:])
        payload = json.loads(completed.stdout)
        self.assertEqual(expected, self._pairs(payload["findings"]))
        graph = {
            "completed": list(world.completed),
            "manifests": [{"path": missing}],
            "reconciliations": [],
            "records": [{"path": head.path, "raw": record_bytes(head)}],
        }
        projected = self._select(graph)["entries"]["E3"][missing]  # type: ignore[index]
        self.assertEqual(expected, self._pairs(projected["findings"]))

    def test_reading_the_directory_again_names_the_record_task(self) -> None:
        """Restoring ``allowed is None`` names OCOR-DEV-0099 and disagrees with the oracle."""
        world, _focus = world_for(17, "E3")
        manifest_path = world.manifests[0].relative_path
        oracle = evaluate(world, "E3", None, manifest_path)
        source = SCRIPT.read_text(encoding="utf-8")
        original = "    allowed: set[str] | None = set()\n"
        restored = "    allowed: set[str] | None = None\n"
        self.assertEqual(1, source.count(original))
        mutated = source.replace(original, restored, 1)
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "validate_current_evidence_head.py"
            script.write_text(mutated, encoding="utf-8")
            produced = _production(world, "E3", None, script)
        self.assertEqual(frozenset({(TASK, "UNREADABLE_JSON")}), {(item.task_id, item.code) for item in produced.findings})
        self.assertNotEqual(oracle, produced)


class VerificationNoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-VERIFICATION-NO-GO (2026-11-29) option 1.

    VF-001 through VF-008 of verdict ``OCOR-DEV-REM-0068-0f436d27ecb2-0``.
    This commit does not edit ``scripts/validate_current_evidence_head.py``.
    Chosen codes, from the closed set: an enumeration error and a non-bytes
    body are ``UNREADABLE_JSON``; a path collision and a repeated ``record_id``
    are ``AMBIGUOUS_IDENTITY``. VF-009 is not a test.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _audit = E3UnreadableManifestReformulationTests._audit

    def test_rewritten_green_expectations_are_listed_before_production_edits(self) -> None:
        """The cycle record names the one green expectation this RED rewrites."""
        self.assertEqual(
            ("RedesignOption1Tests.test_select_graph_presents_a_non_bytes_raw_as_unreadable",),
            VERIFICATION_NO_GO_GREEN_EXPECTATIONS_REWRITTEN,
        )
        source = Path(__file__).read_text(encoding="utf-8")
        self.assertIn("UNREADABLE_JSON", source)
        self.assertNotIn(
            'self.assertEqual("PASS", decision["entries"]["E1"]["status"])',
            source.split("def test_select_graph_presents_a_non_bytes_raw_as_unreadable", 1)[1].split(
                "def test_evidence_archive_is_not_an_evidence_node_on_e1", 1
            )[0],
        )

    def _e1(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_vf001_one_head_full_scan_passes(self) -> None:
        """Positive: one head and a complete scan stay PASS."""
        head = _record("a.json", f"{TASK}-A")
        produced = _production(_world((head,)), "E1")
        self.assertEqual("PASS", produced.status)
        self.assertEqual(((TASK, f"{TASK}-A"),), produced.validated_heads)

    def test_vf001_unreadable_subtree_does_not_exit_zero(self) -> None:
        """Two heads. Mode 000 on the second directory must not let E1 exit 0.

        A readable control of the same tree is MULTIPLE_HEADS. If mode 000 is
        still reachable, the test fails instead of skipping.
        """
        head = Record("reports/evidence/G0/a.json", f"{TASK}-A")
        hidden = Record("reports/evidence/G0/hidden/b.json", f"{TASK}-B")
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),
            Manifest("reports/evidence/G0/hidden/MANIFEST.json", (ManifestEntry("b.json", TASK),)),
        )
        world = World((TASK,), (head, hidden), (), manifests)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            visible = self._e1(root)
            visible_payload = json.loads(visible.stdout)
            self.assertNotEqual("PASS", visible_payload["status"], visible_payload)
            visible_codes = {item["code"] for item in visible_payload["findings"]}
            self.assertIn("MULTIPLE_HEADS", visible_codes, visible_payload)
            hidden_dir = root / "reports" / "evidence" / "G0" / "hidden"
            hidden_dir.chmod(0)
            try:
                if os.access(hidden_dir, os.X_OK):
                    self.fail("mode 000 stayed readable; the VF-001 negative is not proved")
                completed = self._e1(root)
                self.assertNotEqual(0, completed.returncode, completed.stdout)
                payload = json.loads(completed.stdout)
                self.assertNotEqual("PASS", payload["status"], payload)
                named = [
                    item
                    for item in payload["findings"]
                    if item["task_id"] == TASK and item["code"] == "UNREADABLE_JSON"
                ]
                self.assertTrue(named, payload)
            finally:
                hidden_dir.chmod(0o755)

    def test_vf002_listed_head_plus_non_bytes_body_is_unreadable(self) -> None:
        """A valid head plus a non-bytes body is UNREADABLE_JSON on E1 and on E2.

        The non-bytes node is not dropped. Code: UNREADABLE_JSON.
        """
        path_a = "reports/evidence/G0/a.json"
        path_b = "reports/evidence/G0/b.json"
        manifest = _manifest_for(("a.json",))
        body = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
        decision = self._select(
            {
                "completed": [TASK],
                "manifests": [
                    {
                        "path": manifest.relative_path,
                        "raw": (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8"),
                    }
                ],
                "reconciliations": [],
                "records": [
                    {"path": path_a, "raw": _document(TASK, f"{TASK}-A")},
                    {"path": path_b, "raw": "not-bytes"},
                ],
            }
        )
        e1 = decision["entries"]["E1"]
        self.assertNotEqual("PASS", e1["status"], e1)
        self.assertIn("UNREADABLE_JSON", [item["code"] for item in e1["findings"]])
        self.assertTrue(
            any(item["task_id"] == TASK and item["code"] == "UNREADABLE_JSON" for item in e1["findings"]),
            e1,
        )
        projected = decision["entries"]["E2"][path_b]
        self.assertEqual("FAIL", projected["status"])
        self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in projected["findings"]])

    def test_vf002_path_collision_is_ambiguous_identity(self) -> None:
        """Two entries of one path are AMBIGUOUS_IDENTITY on E1 and on E2.

        The later body must not replace the earlier one in silence. Code:
        AMBIGUOUS_IDENTITY.
        """
        path = "reports/evidence/G0/a.json"
        manifest = _manifest_for(("a.json",))
        body = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
        decision = self._select(
            {
                "completed": [TASK],
                "manifests": [
                    {
                        "path": manifest.relative_path,
                        "raw": (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8"),
                    }
                ],
                "reconciliations": [],
                "records": [
                    {"path": path, "raw": _document(TASK, f"{TASK}-A")},
                    {"path": path, "raw": _document(TASK, f"{TASK}-B")},
                ],
            }
        )
        e1 = decision["entries"]["E1"]
        self.assertNotEqual("PASS", e1["status"], e1)
        self.assertIn("AMBIGUOUS_IDENTITY", [item["code"] for item in e1["findings"]])
        projected = decision["entries"]["E2"][path]
        self.assertNotEqual("PASS", projected["status"], projected)
        self.assertIn("AMBIGUOUS_IDENTITY", [item["code"] for item in projected["findings"]])

    def test_vf003_e3_does_not_open_a_nested_manifest_directory(self) -> None:
        """E3 opens the requested directory only. The unlisted sibling stays closed."""
        task_foreign = "OCOR-DEV-0098"
        records = (
            Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A")),
            Record("reports/evidence/G0/unlisted.json", literal=_document(TASK, f"{TASK}-U")),
            Record(
                "reports/evidence/G0/sibling/foreign.json",
                literal=_document(task_foreign, f"{task_foreign}-F"),
            ),
        )
        manifest_path = "reports/evidence/G0/MANIFEST.json"
        manifests = (
            Manifest(
                manifest_path,
                (ManifestEntry("a.json", TASK), ManifestEntry("sibling/foreign.json", task_foreign)),
            ),
            Manifest(
                "reports/evidence/G0/sibling/MANIFEST.json",
                (ManifestEntry("foreign.json", task_foreign),),
            ),
        )
        world = World((TASK, task_foreign), records, (), manifests)
        _status, _findings, reads = self._audit(world, manifest_path)
        directory = "reports/evidence/G0"
        outside = [path for path in reads if path != manifest_path and str(Path(path).parent) != directory]
        self.assertIn(manifest_path, reads)
        self.assertIn("reports/evidence/G0/a.json", reads)
        self.assertNotIn("reports/evidence/G0/unlisted.json", reads)
        self.assertEqual([], outside, reads)

    def test_vf004_reconciliation_suffix_under_excluded_parts_is_a_head(self) -> None:
        """``.reconciliation.json`` under an excluded part is a second head."""
        for part in ("local-gates", "blockers"):
            with self.subTest(part=part):
                head = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
                suffix_name = "second.reconciliation.json"
                suffix = Record(
                    f"reports/evidence/G0/{part}/{suffix_name}",
                    literal=_document(TASK, f"{TASK}-B"),
                )
                manifests = (
                    Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),
                    Manifest(
                        f"reports/evidence/G0/{part}/MANIFEST.json",
                        (ManifestEntry(suffix_name, TASK),),
                    ),
                )
                world = World((TASK,), (head, suffix), (), manifests)
                produced = _production(world, "E1")
                codes = {item.code for item in produced.findings}
                self.assertNotEqual("PASS", produced.status, produced)
                self.assertIn("MULTIPLE_HEADS", codes, produced)

    def _long_world(self, key: str) -> World:
        blob = _REFERENCE_BLOB
        raw = (ROOT / blob).read_bytes()
        self.assertEqual(_REFERENCE_DIGEST, _sha256(raw))
        task_id = "OCOR-DEV-0049"
        recon = Reconciliation(task_id, "OCOR-DEV-0049-sealed", (), ((key, "OCOR-DEV-0049-sealed"),), blob)
        historical = Record(blob, literal=raw)
        successor = Record(
            "reports/evidence/G4/next.json",
            literal=_document(task_id, "OCOR-DEV-0049-next", key),
        )
        manifest = Manifest(
            "reports/evidence/G4/MANIFEST.json",
            (ManifestEntry("OCOR-DEV-0049.json", task_id), ManifestEntry("next.json", task_id)),
        )
        return World((task_id,), (historical, successor), (recon,), (manifest,))

    def test_vf005_exact_long_form_stays_admitted(self) -> None:
        """The reference blob's exact long key still matches production and PASSes."""
        world = self._long_world(REFERENCE_LONG_FORM)
        expected = evaluate(world, "E1")
        self.assertEqual("PASS", expected.status, expected)
        self.assertEqual(expected, _production(world, "E1"))
        focused = evaluate(world, "E2", "reports/evidence/G4/next.json")
        self.assertEqual("PASS", focused.status, focused)
        self.assertEqual(focused, _production(world, "E2", "reports/evidence/G4/next.json"))

    def test_vf005_altered_seal_or_go_is_not_the_authorized_key(self) -> None:
        """An altered seal commit alone, or an altered GO id alone, is not PASS."""
        altered = {
            "seal": REFERENCE_LONG_FORM.replace(
                "df444af855e884d7783612b302e008b90105fe13",
                "ef444af855e884d7783612b302e008b90105fe13",
                1,
            ),
            "go": REFERENCE_LONG_FORM.replace("OCOR-DEV-0049-b14e4bf", "OCOR-DEV-0049-b14e4b0", 1),
        }
        for label, key in altered.items():
            with self.subTest(label=label):
                self.assertNotEqual(REFERENCE_LONG_FORM, key)
                world = self._long_world(key)
                expected = evaluate(world, "E1")
                codes = {item.code for item in expected.findings}
                self.assertNotEqual("PASS", expected.status, expected)
                self.assertTrue(codes & {"RECONCILIATION_ABSENT", "SUPERSEDES_UNRESOLVED"}, expected)
                self.assertEqual(expected, _production(world, "E1"))

    def test_vf006_duplicate_record_id_stays_ambiguous_when_retired(self) -> None:
        """Two records with one record_id stay AMBIGUOUS_IDENTITY after a successor."""
        first = _record("a.json", "A")
        duplicate = _record("a2.json", "A")
        successor = _record("b.json", "B", "A")
        world = _world((first, duplicate, successor))
        for entry, focus in (("E1", None), ("E2", successor.path)):
            with self.subTest(entry=entry):
                expected = evaluate(world, entry, focus)
                codes = {item.code for item in expected.findings}
                self.assertNotEqual("PASS", expected.status, expected)
                self.assertIn("AMBIGUOUS_IDENTITY", codes, expected)
                self.assertEqual(expected, _production(world, entry, focus))

    def test_vf006_single_identity_chain_stays_pass(self) -> None:
        """Class 2, one identity per record, stays PASS and matches production."""
        world, focus = world_for(2, "E2")
        for entry, chosen in (("E1", None), ("E2", focus)):
            with self.subTest(entry=entry):
                expected = evaluate(world, entry, chosen)
                self.assertEqual("PASS", expected.status, expected)
                self.assertEqual(expected, _production(world, entry, chosen))

    def _manifest_bytes(self, manifest: Manifest) -> bytes:
        body = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
        return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8")

    def _e3_cli(self, world: World, manifest_path: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            return subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", manifest_path],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )

    def test_vf007_cli_and_selector_admit_the_same_explicit_manifest(self) -> None:
        """A valid explicit path is PASS on both. An absent path is the same rejection.

        The path does not end in ``MANIFEST.json``. The absent path already
        agrees; the valid path is the RED.
        """
        record = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
        manifest_path = "reports/evidence/G0/requested.manifest"
        manifest = Manifest(manifest_path, (ManifestEntry("a.json", TASK),))
        world = World((TASK,), (record,), (), (manifest,))
        missing = "reports/evidence/G0/absent.manifest"
        absent_cli = self._e3_cli(world, missing)
        absent_payload = json.loads(absent_cli.stdout)
        absent_graph = {
            "completed": [TASK],
            "manifests": [{"path": missing}],
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)}],
        }
        absent_projected = self._select(absent_graph)["entries"]["E3"][missing]
        absent_cli_pairs = {(item["task_id"], item["code"]) for item in absent_payload["findings"]}
        absent_sel_pairs = {(item["task_id"], item["code"]) for item in absent_projected["findings"]}
        self.assertEqual({("UNSCOPED", "UNREADABLE_JSON")}, absent_cli_pairs, absent_payload)
        self.assertEqual(absent_cli_pairs, absent_sel_pairs)
        self.assertEqual(absent_payload["status"], absent_projected["status"])
        present_cli = self._e3_cli(world, manifest_path)
        present_payload = json.loads(present_cli.stdout)
        present_graph = {
            "completed": [TASK],
            "manifests": [{"path": manifest_path, "raw": self._manifest_bytes(manifest)}],
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)}],
        }
        present_projected = self._select(present_graph)["entries"]["E3"][manifest_path]
        self.assertEqual(present_payload["status"], present_projected["status"], present_projected)
        self.assertEqual("PASS", present_payload["status"], present_payload)
        self.assertEqual("PASS", present_projected["status"], present_projected)
        cli_pairs = {(item["task_id"], item["code"]) for item in present_payload["findings"]}
        sel_pairs = {(item["task_id"], item["code"]) for item in present_projected["findings"]}
        self.assertEqual(cli_pairs, sel_pairs)

    def test_vf008_one_fork_stays_two_successors_only(self) -> None:
        """Class 7 stays TWO_SUCCESSORS. One fork plus another head keeps both codes."""
        world, _focus = world_for(7, "E1")
        expected = evaluate(world, "E1")
        self.assertEqual(frozenset({"TWO_SUCCESSORS"}), {item.code for item in expected.findings})
        self.assertEqual(expected, _production(world, "E1"))
        extra = _record("extra.json", f"{TASK}-extra")
        wider = _world((*world.records, extra))
        both = evaluate(wider, "E1")
        self.assertTrue({"TWO_SUCCESSORS", "MULTIPLE_HEADS"} <= {item.code for item in both.findings}, both)
        self.assertEqual(both, _production(wider, "E1"))

    def test_vf008_two_independent_forks_emit_both_codes(self) -> None:
        """Two forks emit TWO_SUCCESSORS and MULTIPLE_HEADS together."""
        records = (
            _record("a.json", "A"),
            _record("b.json", "B", "A"),
            _record("c.json", "C", "A"),
            _record("d.json", "D"),
            _record("e.json", "E", "D"),
            _record("f.json", "F", "D"),
        )
        world = _world(records)
        expected = evaluate(world, "E1")
        codes = {item.code for item in expected.findings}
        self.assertNotEqual("PASS", expected.status, expected)
        self.assertTrue({"TWO_SUCCESSORS", "MULTIPLE_HEADS"} <= codes, expected)
        self.assertEqual(expected, _production(world, "E1"))


_AUDIT_EVENTS: list[tuple[str, str]] = []
_AUDIT_ON = False
_AUDIT_HOOK = False


def _audit_text(value: object) -> str:
    if isinstance(value, bytes):
        return os.fsdecode(value)
    return str(value)


def _audit_hook(event: str, args: tuple[object, ...]) -> None:
    if not _AUDIT_ON or not args:
        return
    if event == "os.scandir":
        _AUDIT_EVENTS.append(("scandir", _audit_text(args[0])))
    elif event == "open" and not isinstance(args[0], int):
        _AUDIT_EVENTS.append(("open", _audit_text(args[0])))


def _arm_audit() -> None:
    global _AUDIT_HOOK, _AUDIT_ON
    if not _AUDIT_HOOK:
        sys.addaudithook(_audit_hook)
        _AUDIT_HOOK = True
    _AUDIT_EVENTS.clear()
    _AUDIT_ON = True


def _disarm_audit() -> None:
    global _AUDIT_ON
    _AUDIT_ON = False


class PreReview8a919277RepairTests(unittest.TestCase):
    """RED for the preventive review of 8a919277. The production script stays unchanged.

    The class is the product of the members: permission modes, graph-node defects,
    identity source, and manifest name. A subtest that already fails closed stays.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _RECON = f"reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/{TASK}.json"

    def _e1(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )

    def _pairs(self, findings: object) -> set[tuple[str, str]]:
        self.assertIsInstance(findings, list)
        return {(str(item["task_id"]), str(item["code"])) for item in findings}  # type: ignore[index]

    def _two_head_world(self) -> World:
        head = Record("reports/evidence/G0/a.json", f"{TASK}-A")
        hidden = Record("reports/evidence/G0/hidden/b.json", f"{TASK}-B")
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),
            Manifest("reports/evidence/G0/hidden/MANIFEST.json", (ManifestEntry("b.json", TASK),)),
        )
        return World((TASK,), (head, hidden), (), manifests)

    def test_vf001_permission_modes_do_not_pass(self) -> None:
        """Modes 000, 100, 200, 300, 400, 500, 600, and the 700 control.

        A mode that still exposes the hidden head is MULTIPLE_HEADS. A mode that
        does not is UNREADABLE_JSON. PASS is neither. Root cannot prove the modes.
        """
        if os.geteuid() == 0:
            self.fail("permission modes are not proved as root")
        world = self._two_head_world()
        restrictive = {0o000, 0o100, 0o200, 0o300, 0o400, 0o600}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            hidden_dir = root / "reports" / "evidence" / "G0" / "hidden"
            hidden_file = hidden_dir / "b.json"
            try:
                for mode in (0o000, 0o100, 0o200, 0o300, 0o400, 0o500, 0o600, 0o700):
                    with self.subTest(mode=oct(mode)):
                        hidden_dir.chmod(mode)
                        reachable = os.access(hidden_dir, os.R_OK | os.X_OK)
                        try:
                            exposed = reachable and hidden_file.is_file()
                        except OSError:
                            exposed = False
                        if mode in restrictive and exposed:
                            self.fail(f"mode {oct(mode)} stayed readable")
                        completed = self._e1(root)
                        self.assertTrue(completed.stdout, completed.stderr[-500:])
                        payload = json.loads(completed.stdout)
                        self.assertNotEqual(0, completed.returncode, payload)
                        self.assertNotEqual("PASS", payload["status"], payload)
                        codes = {item["code"] for item in payload["findings"]}
                        if exposed:
                            self.assertIn("MULTIPLE_HEADS", codes, payload)
                        else:
                            named = [
                                item
                                for item in payload["findings"]
                                if item["task_id"] == TASK and item["code"] == "UNREADABLE_JSON"
                            ]
                            self.assertTrue(named, payload)
            finally:
                hidden_dir.chmod(0o755)

    def test_vf001_git_listing_failure_does_not_pass_e2(self) -> None:
        """E2 of the visible head is MULTIPLE_HEADS until the hidden tree object is gone.

        After that object is removed, ``git ls-tree`` fails and the same E2 command
        must not PASS.
        """
        world = self._two_head_world()
        focus = "reports/evidence/G0/a.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            def invoke() -> dict[str, object]:
                completed = subprocess.run(
                    [sys.executable, str(SCRIPT), "--root", str(root), "--execution-commit", commit, "--record", focus],
                    cwd=root,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertTrue(completed.stdout, completed.stderr[-500:])
                payload = json.loads(completed.stdout)
                self.assertIsInstance(payload, dict)
                return payload

            visible = invoke()
            self.assertNotEqual("PASS", visible["status"], visible)
            self.assertIn("MULTIPLE_HEADS", {item["code"] for item in visible["findings"]})  # type: ignore[index]
            tree = subprocess.check_output(
                ["git", "rev-parse", f"{commit}:reports/evidence/G0/hidden"],
                cwd=root,
                text=True,
            ).strip()
            object_path = root / ".git" / "objects" / tree[:2] / tree[2:]
            self.assertTrue(object_path.is_file(), tree)
            object_path.unlink()
            listing = subprocess.run(
                ["git", "ls-tree", "-r", "-z", "--name-only", commit],
                cwd=root,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(0, listing.returncode, listing.stderr)
            hidden = invoke()
            self.assertNotEqual("PASS", hidden["status"], hidden)
            self.assertTrue(
                any(item["task_id"] == TASK and item["code"] == "UNREADABLE_JSON" for item in hidden["findings"]),  # type: ignore[index]
                hidden,
            )

    def _head_graph(self) -> dict[str, object]:
        path = "reports/evidence/G0/a.json"
        manifest = _manifest_for(("a.json",))
        body = {"artifacts": [{"path": item.path, "task_id": item.task_id} for item in manifest.entries]}
        return {
            "completed": [TASK],
            "manifests": [
                {"path": manifest.relative_path, "raw": (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8")}
            ],
            "reconciliations": [],
            "records": [{"path": path, "raw": _document(TASK, f"{TASK}-A")}],
        }

    def _codes(self, payload: object) -> set[str]:
        self.assertIsInstance(payload, dict)
        findings = payload["findings"]  # type: ignore[index]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def test_vf002_every_collection_defect_reaches_a_finding(self) -> None:
        """Record, manifest, and reconciliation, each with a node the admission must not drop."""
        second = _document(TASK, f"{TASK}-B")
        manifest_path = "reports/evidence/G1/MANIFEST.json"
        listed = {"artifacts": [{"path": "a.json", "task_id": TASK}]}
        valid_manifest = (json.dumps(listed, indent=2, sort_keys=True) + "\n").encode("utf-8")
        valid_recon = (
            json.dumps(
                {
                    "reconciles": {},
                    "remaining_head": f"{TASK}-A",
                    "selection_proof": {
                        "base": "fixture",
                        "selected_path": "reports/evidence/G0/a.json",
                        "selector": "select_most_recent",
                    },
                    "supersedes": [],
                },
                indent=2,
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        defects: list[tuple[str, dict[str, object]]] = [
            ("record-not-object", {"records": ["garbage", None, 7, []]}),
            ("record-path", {"records": [{"path": None, "raw": second}]}),
            ("record-raw", {"records": [{"path": "reports/evidence/G0/b.json", "raw": "not-bytes"}]}),
            ("record-repeat", {"records": [
                {"path": "reports/evidence/G0/a.json", "raw": _document(TASK, f"{TASK}-A")},
                {"path": "reports/evidence/G0/a.json", "raw": second},
            ]}),
            ("manifest-not-object", {"manifests": ["garbage", None, 7, []]}),
            ("manifest-path", {"manifests": [{"path": None, "raw": valid_manifest}]}),
            ("manifest-raw", {"manifests": [{"path": manifest_path, "raw": "not-bytes"}]}),
            ("manifest-repeat", {"manifests": [
                {"path": "reports/evidence/G0/MANIFEST.json", "raw": b"{\n"},
                {"path": "reports/evidence/G0/MANIFEST.json", "raw": valid_manifest},
            ]}),
            ("recon-not-object", {"reconciliations": ["garbage", None, 7, []]}),
            ("recon-path", {"reconciliations": [{"path": None, "raw": b"{\n"}]}),
            ("recon-raw", {"reconciliations": [{"path": self._RECON, "raw": "not-bytes"}]}),
            ("recon-repeat", {"reconciliations": [
                {"path": self._RECON, "raw": b"{\n"},
                {"path": self._RECON, "raw": valid_recon},
            ]}),
        ]
        for label, extra in defects:
            with self.subTest(label=label):
                graph = self._head_graph()
                for key, nodes in extra.items():
                    if label.endswith("-repeat") or label.endswith("-raw"):
                        if key == "records" and label == "record-repeat":
                            graph[key] = nodes
                        elif key == "manifests" and label == "manifest-repeat":
                            graph[key] = nodes
                        else:
                            current = list(graph[key])  # type: ignore[arg-type]
                            current.extend(nodes)  # type: ignore[arg-type]
                            graph[key] = current
                    else:
                        current = list(graph[key])  # type: ignore[arg-type]
                        current.extend(nodes)  # type: ignore[arg-type]
                        graph[key] = current
                decision = self._select(graph)
                e1 = decision["entries"]["E1"]
                self.assertNotEqual("PASS", e1["status"], e1)
                codes = self._codes(e1)
                self.assertTrue(codes & {"UNREADABLE_JSON", "AMBIGUOUS_IDENTITY", "RECONCILIATION_ABSENT"}, e1)
                if label == "record-raw":
                    projected = decision["entries"]["E2"]["reports/evidence/G0/b.json"]
                    self.assertIn("UNREADABLE_JSON", self._codes(projected), projected)
                if label == "record-repeat":
                    projected = decision["entries"]["E2"]["reports/evidence/G0/a.json"]
                    self.assertIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                if label == "manifest-raw":
                    projected = decision["entries"]["E3"][manifest_path]
                    self.assertNotEqual("PASS", projected["status"], projected)
                    self.assertIn("UNREADABLE_JSON", self._codes(projected), projected)
                if label == "manifest-repeat":
                    projected = decision["entries"]["E3"]["reports/evidence/G0/MANIFEST.json"]
                    self.assertNotEqual("PASS", projected["status"], projected)
                if label == "recon-raw":
                    self.assertIn("RECONCILIATION_ABSENT", codes, e1)
                if label == "recon-repeat":
                    self.assertTrue(codes & {"RECONCILIATION_ABSENT", "AMBIGUOUS_IDENTITY"}, e1)

    def test_vf003_e3_listing_does_not_open_the_sibling_directory(self) -> None:
        """E3 lists only the requested directory. The sibling manifest directory stays closed."""
        task_foreign = "OCOR-DEV-0098"
        records = (
            Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A")),
            Record("reports/evidence/G0/sibling/foreign.json", literal=_document(task_foreign, f"{task_foreign}-F")),
        )
        manifest_path = "reports/evidence/G0/MANIFEST.json"
        manifests = (
            Manifest(manifest_path, (ManifestEntry("a.json", TASK), ManifestEntry("sibling/foreign.json", task_foreign))),
            Manifest("reports/evidence/G0/sibling/MANIFEST.json", (ManifestEntry("foreign.json", task_foreign),)),
        )
        world = World((TASK, task_foreign), records, (), manifests)
        module = self._module()

        class Audited(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.reads: list[str] = []
                self.file_calls: list[tuple[str, list[str]]] = []

            def read(self, relative: str) -> bytes | None:
                self.reads.append(relative)
                return super().read(relative)

            def files(self, prefix: str) -> list[str]:
                found = super().files(prefix)
                self.file_calls.append((prefix, list(found)))
                return found

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = Audited(root)
            _arm_audit()
            try:
                status, findings, _heads = module.evaluate(store, "E3", None, manifest_path)
            finally:
                _disarm_audit()
            scandir = [path for kind, path in _AUDIT_EVENTS if kind == "scandir" and str(root) in path]
            opened = [path for kind, path in _AUDIT_EVENTS if kind == "open" and str(root) in path]
        self.assertEqual("FAIL", status)
        self.assertIn((task_foreign, "MANIFEST_MISSING"), self._pairs(findings))
        self.assertEqual([manifest_path, "reports/evidence/G0/a.json"], store.reads)
        self.assertFalse(any("sibling" in path for _prefix, found in store.file_calls for path in found), store.file_calls)
        self.assertTrue(scandir, _AUDIT_EVENTS)
        self.assertFalse(any(path.rstrip("/").endswith("reports/evidence/G0/sibling") for path in scandir), scandir)
        relative_opens = [str(Path(path).relative_to(root)) for path in opened]
        self.assertEqual([manifest_path, "reports/evidence/G0/a.json"], relative_opens)

    def test_vf006_reconciled_canonical_identity_is_ambiguous(self) -> None:
        """Two listed records that receive one canonical identity stay ambiguous after retirement."""
        successor = _record("b.json", "B", "A")
        explicit = _world((_record("a.json", "A"), _record("a2.json", "A"), successor))
        for entry, focus in (("E1", None), ("E2", successor.path)):
            with self.subTest(shape="explicit", entry=entry):
                expected = evaluate(explicit, entry, focus)
                self.assertIn("AMBIGUOUS_IDENTITY", {item.code for item in expected.findings})
                self.assertEqual(expected, _production(explicit, entry, focus))
        bare = Record(_path("h.json"), None)
        recon = Reconciliation(TASK, "B", ("A",), ((bare.path, "A"),), successor.path)
        reconciled = _world((_record("a.json", "A"), bare, successor), (recon,))
        for entry, focus in (("E1", None), ("E2", successor.path)):
            with self.subTest(shape="reconciled", entry=entry):
                expected = evaluate(reconciled, entry, focus)
                self.assertIn("AMBIGUOUS_IDENTITY", {item.code for item in expected.findings})
                self.assertNotEqual("PASS", expected.status, expected)
                self.assertEqual(expected, _production(reconciled, entry, focus))
        left = Record(_path("h1.json"), None)
        right = Record(_path("h2.json"), None)
        head = _record("b.json", "B", "X")
        both = Reconciliation(TASK, "B", ("X",), ((left.path, "X"), (right.path, "X")), head.path)
        collapsed = _world((left, right, head), (both,))
        bare_head = _record("b.json", "B")
        listed = Reconciliation(TASK, "B", ("X",), ((left.path, "X"), (right.path, "X")), bare_head.path)
        listed_only = _world((left, right, bare_head), (listed,))
        for label, world, focus in (
            ("two-keys", collapsed, head.path),
            ("list-only", listed_only, bare_head.path),
        ):
            for entry, chosen in (("E1", None), ("E2", focus)):
                with self.subTest(shape=label, entry=entry):
                    expected = evaluate(world, entry, chosen)
                    self.assertIn("AMBIGUOUS_IDENTITY", {item.code for item in expected.findings})
                    self.assertEqual(expected, _production(world, entry, chosen))
        alias = Record(_path("h.json"), None)
        digest = f"{alias.path}@sha256:{_sha256(record_bytes(alias))}"
        one = Reconciliation(TASK, "B", ("X",), ((alias.path, "X"), (digest, "X")), head.path)
        single = _world((alias, head), (one,))
        for entry, chosen in (("E1", None), ("E2", head.path)):
            with self.subTest(shape="alias-keys", entry=entry):
                expected = evaluate(single, entry, chosen)
                self.assertEqual("PASS", expected.status, expected)
                self.assertEqual(expected, _production(single, entry, chosen))

    def _manifest_bytes(self, names: Sequence[str]) -> bytes:
        body = {"artifacts": [{"path": name, "task_id": TASK} for name in names]}
        return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode("utf-8")

    def test_vf007_one_acquisition_and_one_task_name(self) -> None:
        """An explicit manifest is one projection. CLI, select_graph, and the oracle name the same task."""
        module = self._module()
        select = getattr(module, "select_graph", None)
        self.assertTrue(callable(select))
        old = _record("old.json", f"{TASK}-old")
        nxt = _record("next.json", f"{TASK}-next", old.record_id)
        for name in ("MANIFEST.json", "requested.manifest"):
            with self.subTest(name=name, check="once"):
                manifest_path = f"reports/evidence/G0/{name}"
                graph = {
                    "completed": [TASK],
                    "manifests": [{"path": manifest_path, "raw": self._manifest_bytes(("old.json", "next.json"))}],
                    "reconciliations": [],
                    "records": [
                        {"path": old.path, "raw": record_bytes(old)},
                        {"path": nxt.path, "raw": record_bytes(nxt)},
                    ],
                }
                reads: list[str] = []
                original = module.Store.read

                def counted(store: object, relative: str) -> bytes | None:
                    reads.append(relative)
                    return original(store, relative)  # type: ignore[misc]

                module.Store.read = counted  # type: ignore[method-assign]
                try:
                    decision = select(graph)  # type: ignore[misc]
                finally:
                    module.Store.read = original  # type: ignore[method-assign]
                repeated = {path: reads.count(path) for path in reads if reads.count(path) > 1}
                self.assertEqual("PASS", decision["entries"]["E3"][manifest_path]["status"], decision)
                self.assertEqual({}, repeated, reads)
        record = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
        bad = Record("reports/evidence/G0/bad.json", unreadable=True, literal=b"{\n")
        expected = frozenset({(TASK, "UNREADABLE_JSON")})
        for name in ("MANIFEST.json", "requested.manifest"):
            with self.subTest(name=name, check="task"):
                manifest_path = f"reports/evidence/G0/{name}"
                manifest = Manifest(manifest_path, (ManifestEntry("a.json", TASK), ManifestEntry("bad.json", TASK)))
                world = World((TASK,), (record, bad), (), (manifest,))
                oracle = evaluate(world, "E3", None, manifest_path)
                self.assertEqual(expected, {(item.task_id, item.code) for item in oracle.findings})
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    materialise(root, world)
                    completed = subprocess.run(
                        [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", manifest_path],
                        cwd=root,
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                self.assertTrue(completed.stdout, completed.stderr[-500:])
                payload = json.loads(completed.stdout)
                self.assertEqual(expected, self._pairs(payload["findings"]))
                graph = {
                    "completed": [TASK],
                    "manifests": [{"path": manifest_path, "raw": self._manifest_bytes(("a.json", "bad.json"))}],
                    "reconciliations": [],
                    "records": [
                        {"path": record.path, "raw": record_bytes(record)},
                        {"path": bad.path, "raw": record_bytes(bad)},
                    ],
                }
                projected = self._select(graph)["entries"]["E3"][manifest_path]
                self.assertEqual(expected, self._pairs(projected["findings"]))
        missing = "reports/evidence/G0/absent.manifest"
        absent = {
            "completed": [TASK],
            "manifests": [{"path": missing}],
            "reconciliations": [],
            "records": [{"path": record.path, "raw": record_bytes(record)}],
        }
        absent_world = World((TASK,), (record,), (), ())
        oracle_absent = evaluate(absent_world, "E3", None, missing)
        self.assertEqual(frozenset({("UNSCOPED", "UNREADABLE_JSON")}), {(item.task_id, item.code) for item in oracle_absent.findings})
        projected_absent = self._select(absent)["entries"]["E3"][missing]
        self.assertEqual({("UNSCOPED", "UNREADABLE_JSON")}, self._pairs(projected_absent["findings"]))

    def test_outside_evidence_non_utf8_name_emits_json(self) -> None:
        """A non-UTF-8 ``--record`` outside the perimeter is one UTF-8 JSON object."""
        head = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
        world = World((TASK,), (head,), (), (Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),))
        raw_name = bytes([0xFF]).decode("utf-8", "surrogateescape")
        outside = f"reports/other/{raw_name}.json"
        inside = f"reports/evidence/G0/{raw_name}.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            def invoke(record: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, str(SCRIPT), "--root", str(root), "--execution-commit", commit, "--record", record],
                    cwd=root,
                    text=True,
                    capture_output=True,
                    check=False,
                )

            control = invoke("reports/other/x.json")
            payload = json.loads(control.stdout)
            self.assertEqual(1, control.returncode)
            self.assertEqual({("reports/other/x.json", "OUTSIDE_EVIDENCE")}, self._pairs(payload["findings"]))
            broken = invoke(outside)
            self.assertEqual(1, broken.returncode)
            self.assertNotIn("Traceback", broken.stderr)
            self.assertTrue(broken.stdout, broken.stderr[-500:])
            broken.stdout.encode("utf-8")
            emitted = json.loads(broken.stdout)
            self.assertEqual("FAIL", emitted["status"])
            self.assertIn("OUTSIDE_EVIDENCE", {item["code"] for item in emitted["findings"]})
            self.assertNotIn("UNREADABLE_JSON", {item["code"] for item in emitted["findings"]})
            held = invoke(inside)
            held_payload = json.loads(held.stdout)
            self.assertEqual(1, held.returncode)
            self.assertEqual({(TASK, "UNREADABLE_JSON")}, self._pairs(held_payload["findings"]))

    def test_non_bytes_outside_evidence_does_not_fail_e1(self) -> None:
        """A non-bytes body outside ``reports/evidence`` is not an E1 evidence node."""
        path = "reports/evidence-archive/x.json"
        listed = self._head_graph()
        records = list(listed["records"])  # type: ignore[arg-type]
        records.append({"path": path, "raw": "not-bytes"})
        listed["records"] = records
        decision = self._select(listed)
        e1 = decision["entries"]["E1"]
        self.assertEqual("PASS", e1["status"], e1)
        self.assertEqual({TASK: f"{TASK}-A"}, e1["validated_heads"])
        projected = decision["entries"]["E2"][path]
        self.assertEqual("FAIL", projected["status"])
        self.assertEqual({(path, "OUTSIDE_EVIDENCE")}, self._pairs(projected["findings"]))


class Repair1NoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-REPAIR1-NO-GO (2026-11-30) option 1.

    Verdict ``OCOR-DEV-REM-0068-c48294df6100-1``. The production script is the
    subject and is not modified by this commit. ``REPAIR1_NO_GO_GREEN_EXPECTATIONS_REWRITTEN``
    is empty: no green test expected PASS on a behaviour VF-001, VF-002, or VF-003
    already forbid. VF-004 is not a source test.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select

    def _evaluate(self, world: World, entry: str, focus: str | None, fail_on: int) -> tuple[str, list[str], int]:
        """``fail_on`` is the 1-based ``Store.files`` call that records an enumeration error.

        The listing itself still succeeds. Status ``PASS`` is exit 0.
        """
        module = self._module()

        class LateEnumeration(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, root: Path) -> None:
                super().__init__(root, None)
                self.calls = 0

            def files(self, prefix: str) -> list[str]:
                found = super().files(prefix)
                if prefix == "reports/evidence":
                    self.calls += 1
                    if fail_on and self.calls == fail_on:
                        self.enumeration_errors.append(prefix)
                return found

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            store = LateEnumeration(root)
            status, findings, _heads = module.evaluate(store, entry, focus, None)
        codes = [item["code"] for item in findings]
        return status, codes, store.calls

    def _two_task_world(self) -> tuple[World, str]:
        other = "OCOR-DEV-0098"
        focus = "reports/evidence/G0/a.json"
        records = (
            Record(focus, literal=_document(TASK, f"{TASK}-A")),
            Record("reports/evidence/G1/x.json", literal=_document(other, f"{other}-X")),
        )
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),
            Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("x.json", other),)),
        )
        return World((TASK, other), records, (), manifests), focus

    def test_enumeration_error_after_the_first_acquisition_is_not_pass(self) -> None:
        """E1 is not exit 0 when the second or third acquisition records the error.

        The first acquisition remains the positive control. A point read is not
        PASS while the UNSCOPED marker exists, including when two tasks are completed.
        """
        world, focus = self._two_task_world()
        status, codes, calls = self._evaluate(world, "E1", None, 0)
        self.assertEqual(3, calls)
        self.assertEqual("PASS", status, codes)
        status, codes, _calls = self._evaluate(world, "E1", None, 1)
        self.assertNotEqual("PASS", status, codes)
        self.assertIn("UNREADABLE_JSON", codes)
        for call in (2, 3):
            with self.subTest(acquisition=call, entry="E1"):
                status, codes, calls = self._evaluate(world, "E1", None, call)
                self.assertEqual(3, calls)
                self.assertNotEqual("PASS", status, codes)
        for call in (1, 2, 3):
            with self.subTest(acquisition=call, entry="E2"):
                status, codes, _calls = self._evaluate(world, "E2", focus, call)
                self.assertNotEqual("PASS", status, codes)

    def test_duplicate_manifest_node_is_not_discarded(self) -> None:
        """A manifest node that lists a missing file is not dropped for a same path.

        The record collection holds a valid ``MANIFEST.json``. The manifest
        collection holds the same path and lists ``missing.json``. E1 and E3 are
        not PASS. Two manifest nodes on that path keep ``MANIFEST_MISSING``.
        """
        listed = (
            json.dumps({"artifacts": [{"path": "a.json", "task_id": TASK}]}, sort_keys=True) + "\n"
        ).encode("utf-8")
        missing = (
            json.dumps({"artifacts": [{"path": "missing.json", "task_id": TASK}]}, sort_keys=True) + "\n"
        ).encode("utf-8")
        record = _document(TASK, f"{TASK}-A")
        path = "reports/evidence/G0/MANIFEST.json"
        graph = {
            "completed": [TASK],
            "manifests": [{"path": path, "raw": missing}],
            "reconciliations": [],
            "records": [
                {"path": "reports/evidence/G0/a.json", "raw": record},
                {"path": path, "raw": listed},
            ],
        }
        decision = self._select(graph)
        e1 = decision["entries"]["E1"]
        e3 = decision["entries"]["E3"][path]
        self.assertNotEqual("PASS", e1["status"], e1)
        self.assertNotEqual("PASS", e3["status"], e3)
        duplicate = {
            "completed": [TASK],
            "manifests": [{"path": path, "raw": listed}, {"path": path, "raw": missing}],
            "reconciliations": [],
            "records": [{"path": "reports/evidence/G0/a.json", "raw": record}],
        }
        again = self._select(duplicate)
        codes = [item["code"] for item in again["entries"]["E1"]["findings"]]
        self.assertIn("MANIFEST_MISSING", codes, again["entries"]["E1"])
        projected = again["entries"]["E3"][path]
        self.assertIn("MANIFEST_MISSING", [item["code"] for item in projected["findings"]], projected)

    def test_second_identity_and_non_bytes_body_stay_in_the_decision(self) -> None:
        """Two identities on one path do not leave E2 PASS, and a non-bytes body stays."""
        first = record_bytes(_record("b.json", "B1"))
        second = record_bytes(_record("b.json", "B2"))
        head = record_bytes(_record("a.json", "A", "B1"))
        manifest = (
            json.dumps(
                {
                    "artifacts": [
                        {"path": "a.json", "task_id": TASK},
                        {"path": "b.json", "task_id": TASK},
                    ]
                },
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        path_b = "reports/evidence/G0/b.json"
        path_a = "reports/evidence/G0/a.json"
        graph = {
            "completed": [TASK],
            "manifests": [{"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest}],
            "reconciliations": [],
            "records": [
                {"path": path_b, "raw": first},
                {"path": path_b, "raw": second},
                {"path": path_a, "raw": head},
            ],
        }
        decision = self._select(graph)
        self.assertNotEqual("PASS", decision["entries"]["E1"]["status"], decision["entries"]["E1"])
        projected = decision["entries"]["E2"][path_a]
        self.assertNotEqual("PASS", projected["status"], projected)
        collision = {
            "completed": [TASK],
            "manifests": [
                {
                    "path": "reports/evidence/G0/MANIFEST.json",
                    "raw": (
                        json.dumps({"artifacts": [{"path": "b.json", "task_id": TASK}]}, sort_keys=True) + "\n"
                    ).encode("utf-8"),
                }
            ],
            "reconciliations": [],
            "records": [
                {"path": path_b, "raw": first},
                {"path": path_b, "raw": "not-bytes"},
            ],
        }
        held = self._select(collision)
        e1_codes = [item["code"] for item in held["entries"]["E1"]["findings"]]
        e2_codes = [item["code"] for item in held["entries"]["E2"][path_b]["findings"]]
        self.assertIn("UNREADABLE_JSON", e1_codes, held["entries"]["E1"])
        self.assertIn("AMBIGUOUS_IDENTITY", e1_codes, held["entries"]["E1"])
        self.assertIn("UNREADABLE_JSON", e2_codes, held["entries"]["E2"][path_b])

    def _manifest_projection(self, name: str, extra: bool) -> tuple[dict[str, object], dict[str, object]]:
        record = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
        records = [record]
        if extra:
            records.append(Record("reports/evidence/G0/extra.json", literal=_document(TASK, f"{TASK}-E")))
        path = f"reports/evidence/G0/{name}"
        listed = ["a.json"]
        manifest = Manifest(path, tuple(ManifestEntry(item, TASK) for item in listed))
        world = World((TASK,), tuple(records), (), (manifest,))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", path],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertTrue(completed.stdout, completed.stderr[-500:])
        self.assertNotIn("Traceback", completed.stderr)
        payload = json.loads(completed.stdout)
        raw = (
            json.dumps({"artifacts": [{"path": "a.json", "task_id": TASK}]}, sort_keys=True) + "\n"
        ).encode("utf-8")
        graph = {
            "completed": [TASK],
            "manifests": [{"path": path, "raw": raw}],
            "reconciliations": [],
            "records": [{"path": item.path, "raw": record_bytes(item)} for item in records],
        }
        projected = self._select(graph)["entries"]["E3"][path]
        return payload, projected

    def test_requested_manifest_is_identified_by_path(self) -> None:
        """Class 16 uses the requested path. An alternate ``.json`` name is not unlisted by itself.

        ``MANIFEST.json`` and the admitted suffix stay PASS. ``requested.json`` with
        only the listed member is PASS. The same name plus a real unlisted member
        is ``MANIFEST_UNLISTED``. CLI and ``select_graph`` agree.
        """
        for name in ("MANIFEST.json", "requested.manifest"):
            with self.subTest(name=name):
                payload, projected = self._manifest_projection(name, extra=False)
                self.assertEqual("PASS", payload["status"], payload)
                self.assertEqual(payload["status"], projected["status"], projected)
                self.assertEqual([], payload["findings"])
        payload, projected = self._manifest_projection("requested.json", extra=False)
        self.assertEqual("PASS", payload["status"], payload)
        self.assertEqual(payload["status"], projected["status"], projected)
        self.assertNotIn("MANIFEST_UNLISTED", {item["code"] for item in payload["findings"]})
        refused, refused_projected = self._manifest_projection("requested.json", extra=True)
        self.assertNotEqual("PASS", refused["status"], refused)
        self.assertEqual(["MANIFEST_UNLISTED"], sorted(item["code"] for item in refused["findings"]))
        self.assertEqual(refused["status"], refused_projected["status"], refused_projected)
        self.assertEqual(
            sorted(item["code"] for item in refused["findings"]),
            sorted(item["code"] for item in refused_projected["findings"]),
        )


class Repair1PrereviewTests(unittest.TestCase):
    """RED for P1 and P2 of review OCOR-DEV-REM-0068-a09cfc7222a5-pre.

    The production script is the subject and is not modified by this commit.
    Collisions are the product of collection, collection, second-body class,
    order, and projection. The graph that repeats a node is never less severe
    than the same graph with that node on its own path, and an unreadable
    byte string is not dropped. The requested manifest is one normalised path
    during acquisition and in class 16. A ``MANIFEST.json`` that is not that
    path is a member, with the same outcome as any other ``.json`` name.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _RECON = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"

    def _bytes(self, kind: str, body: str, task: str = TASK) -> object:
        if body == "non-bytes":
            return "not-bytes"
        if body == "truncated":
            return b"{\n"
        if body == "non-utf8":
            return b"\xff\xfe"
        if body == "depth-12":
            return document_at_depth(12)
        if kind == "manifest":
            payload = {"artifacts": [{"path": "missing.json", "task_id": task}]}
            return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
        if kind == "reconciliation":
            payload = {
                "reconciles": {},
                "remaining_head": f"{task}-A",
                "selection_proof": {"selected_path": "reports/evidence/G0/a.json"},
                "supersedes": [f"{task}-B"],
            }
            return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
        payload = {"record_id": f"{task}-B", "task_id": task}
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _baseline_graph(self) -> dict[str, object]:
        record = (json.dumps({"record_id": f"{TASK}-A", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        manifest = (
            json.dumps({"artifacts": [{"path": "a.json", "task_id": TASK}]}, sort_keys=True) + "\n"
        ).encode("utf-8")
        return {
            "completed": [TASK],
            "manifests": [{"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest}],
            "reconciliations": [],
            "records": [{"path": "reports/evidence/G0/a.json", "raw": record}],
        }

    def _shared_path(self, first: str, second: str) -> str:
        if "reconciliation" in (first, second):
            return self._RECON
        return "reports/evidence/G0/b.json"

    def _own_path(self, kind: str) -> str:
        if kind == "reconciliation":
            return "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0098.json"
        if kind == "manifest":
            return "reports/evidence/G0/other.json"
        return "reports/evidence/G0/c.json"

    def _place(self, graph: dict[str, object], kind: str, path: str, raw: object) -> None:
        collection = {"record": "records", "manifest": "manifests", "reconciliation": "reconciliations"}[kind]
        nodes = graph[collection]
        self.assertIsInstance(nodes, list)
        nodes.append({"path": path, "raw": raw})  # type: ignore[attr-defined]

    def _project(self, decision: dict[str, object], entry: str, path: str | None = None) -> dict[str, object]:
        entries = decision["entries"]
        self.assertIsInstance(entries, dict)
        chosen = entries[entry]  # type: ignore[index]
        if path is None:
            self.assertIsInstance(chosen, dict)
            return chosen
        self.assertIsInstance(chosen, dict)
        projected = chosen[path]  # type: ignore[index]
        self.assertIsInstance(projected, dict)
        return projected

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _less_severe(self, collision: dict[str, object], own: dict[str, object]) -> str | None:
        """FAIL when the repeated node is accepted more readily than its own path."""
        for entry, path in (("E1", None),):
            left = self._project(collision, entry, path)
            right = self._project(own, entry, path)
            if right["status"] != "PASS" and left["status"] == "PASS":
                return f"{entry} PASS hides {right['status']}"
            if "UNREADABLE_JSON" in self._codes(right) and "UNREADABLE_JSON" not in self._codes(left):
                return f"{entry} dropped UNREADABLE_JSON"
        for entry in ("E2", "E3"):
            left_map = self._project(collision, entry)
            right_map = self._project(own, entry)
            for path in sorted(set(left_map) & set(right_map)):
                left = left_map[path]
                right = right_map[path]
                self.assertIsInstance(left, dict)
                self.assertIsInstance(right, dict)
                if right["status"] != "PASS" and left["status"] == "PASS":
                    return f"{entry} {path} PASS hides a failure"
                if "UNREADABLE_JSON" in self._codes(right) and "UNREADABLE_JSON" not in self._codes(left):
                    return f"{entry} {path} dropped UNREADABLE_JSON"
        return None

    def test_repeated_node_is_not_less_severe_than_its_own_path(self) -> None:
        """Generated product for P1. A repeated node is never silently weaker."""
        kinds = ("record", "manifest", "reconciliation")
        bodies = ("valid", "non-bytes", "truncated", "non-utf8", "depth-12")
        failures: list[str] = []
        for first in kinds:
            for second in kinds:
                for body in bodies:
                    for order in ("second-last", "second-first"):
                        label = f"{first}/{second}/{body}/{order}"
                        shared = self._shared_path(first, second)
                        own = self._own_path(second)
                        collision = self._baseline_graph()
                        separated = self._baseline_graph()
                        pair = (
                            (first, shared, self._bytes(first, "valid")),
                            (second, shared, self._bytes(second, body)),
                        )
                        separated_pair = (
                            (first, shared, self._bytes(first, "valid")),
                            (second, own, self._bytes(second, body)),
                        )
                        if order == "second-first":
                            pair = (pair[1], pair[0])
                            separated_pair = (separated_pair[1], separated_pair[0])
                        for kind, path, raw in pair:
                            self._place(collision, kind, path, raw)
                        for kind, path, raw in separated_pair:
                            self._place(separated, kind, path, raw)
                        try:
                            reason = self._less_severe(self._select(collision), self._select(separated))
                        except Exception as exc:  # noqa: BLE001 - the product must not raise
                            reason = f"raised {type(exc).__name__}: {exc}"
                        if reason is not None:
                            failures.append(f"{label}: {reason}")
        self.assertEqual([], failures, failures[:12])

    def test_cross_collection_collision_reaches_e1_and_e2(self) -> None:
        """P1(a): a record and a reconciliation on one path are not a PASS head."""
        record = (json.dumps({"record_id": f"{TASK}-A", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        other = (json.dumps({"record_id": f"{TASK}-B", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        kept = self._bytes("reconciliation", "valid")
        manifest = (
            json.dumps(
                {
                    "artifacts": [
                        {"path": "a.json", "task_id": TASK},
                        {"path": "b.json", "task_id": TASK},
                    ]
                },
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        graph = {
            "completed": [TASK],
            "manifests": [{"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest}],
            "reconciliations": [{"path": self._RECON, "raw": b"{\n"}],
            "records": [
                {"path": "reports/evidence/G0/a.json", "raw": record},
                {"path": "reports/evidence/G0/b.json", "raw": other},
                {"path": self._RECON, "raw": kept},
            ],
        }
        decision = self._select(graph)
        e1 = self._project(decision, "E1")
        e2 = self._project(decision, "E2", "reports/evidence/G0/a.json")
        self.assertNotEqual("PASS", e1["status"], e1)
        self.assertNotEqual("PASS", e2["status"], e2)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(e1), e1)

    def test_repeated_reconciliation_reaches_the_task_projection(self) -> None:
        """P1(b): two reconciliations on one path do not leave E2 PASS."""
        record = (json.dumps({"record_id": f"{TASK}-A", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        other = (json.dumps({"record_id": f"{TASK}-B", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        manifest = (
            json.dumps(
                {
                    "artifacts": [
                        {"path": "a.json", "task_id": TASK},
                        {"path": "b.json", "task_id": TASK},
                    ]
                },
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        graph = {
            "completed": [TASK],
            "manifests": [{"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest}],
            "reconciliations": [
                {"path": self._RECON, "raw": self._bytes("reconciliation", "valid")},
                {"path": self._RECON, "raw": b"{\n"},
            ],
            "records": [
                {"path": "reports/evidence/G0/a.json", "raw": record},
                {"path": "reports/evidence/G0/b.json", "raw": other},
            ],
        }
        decision = self._select(graph)
        e1 = self._project(decision, "E1")
        e2 = self._project(decision, "E2", "reports/evidence/G0/a.json")
        self.assertNotEqual("PASS", e1["status"], e1)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(e1), e1)
        self.assertNotEqual("PASS", e2["status"], e2)

    def test_collision_reaches_a_distant_head_and_another_task(self) -> None:
        """P1(c): a discarded body reaches a head two arcs away and the other task."""
        other = "OCOR-DEV-0098"
        manifest = (
            json.dumps(
                {
                    "artifacts": [
                        {"path": "a.json", "task_id": TASK},
                        {"path": "b.json", "task_id": TASK},
                        {"path": "c.json", "task_id": TASK},
                    ]
                },
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")

        def chain(second_path: str, second_task: str, second_id: str, supersedes: str | None) -> dict[str, object]:
            def raw(task: str, record_id: str, previous: str | None = None) -> bytes:
                payload: dict[str, str] = {"record_id": record_id, "task_id": task}
                if previous is not None:
                    payload["supersedes"] = previous
                return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

            second_payload: dict[str, str] = {"record_id": second_id, "task_id": second_task}
            if supersedes is not None:
                second_payload["supersedes"] = supersedes
            records = [
                {"path": "reports/evidence/G0/b.json", "raw": raw(TASK, f"{TASK}-B1")},
                {"path": second_path, "raw": (json.dumps(second_payload, sort_keys=True) + "\n").encode("utf-8")},
                {"path": "reports/evidence/G0/a.json", "raw": raw(TASK, f"{TASK}-A", f"{TASK}-B1")},
                {"path": "reports/evidence/G0/c.json", "raw": raw(TASK, f"{TASK}-C", f"{TASK}-A")},
            ]
            return {
                "completed": [TASK],
                "manifests": [{"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest}],
                "reconciliations": [],
                "records": records,
            }

        colliding = self._select(chain("reports/evidence/G0/b.json", TASK, f"{TASK}-B2", f"{TASK}-C"))
        separated = self._select(chain("reports/evidence/G0/d.json", TASK, f"{TASK}-B2", f"{TASK}-C"))
        distant = self._project(colliding, "E2", "reports/evidence/G0/c.json")
        own_distant = self._project(separated, "E2", "reports/evidence/G0/c.json")
        self.assertNotEqual("PASS", own_distant["status"], own_distant)
        self.assertNotEqual("PASS", distant["status"], distant)
        plain = self._select(chain("reports/evidence/G0/b.json", TASK, f"{TASK}-B2", None))
        self.assertNotEqual("PASS", self._project(plain, "E2", "reports/evidence/G0/c.json")["status"])
        foreign_manifest = (
            json.dumps({"artifacts": [{"path": "y.json", "task_id": other}]}, sort_keys=True) + "\n"
        ).encode("utf-8")
        foreign = {
            "completed": [TASK, other],
            "manifests": [
                {"path": "reports/evidence/G0/MANIFEST.json", "raw": manifest},
                {"path": "reports/evidence/G1/MANIFEST.json", "raw": foreign_manifest},
            ],
            "reconciliations": [],
            "records": [
                {
                    "path": "reports/evidence/G0/b.json",
                    "raw": (json.dumps({"record_id": f"{TASK}-B1", "task_id": TASK}, sort_keys=True) + "\n").encode(),
                },
                {
                    "path": "reports/evidence/G0/b.json",
                    "raw": (json.dumps({"record_id": f"{other}-X", "task_id": other}, sort_keys=True) + "\n").encode(),
                },
                {
                    "path": "reports/evidence/G1/y.json",
                    "raw": (json.dumps({"record_id": f"{other}-Y", "task_id": other}, sort_keys=True) + "\n").encode(),
                },
            ],
        }
        projected = self._project(self._select(foreign), "E2", "reports/evidence/G1/y.json")
        self.assertNotEqual("PASS", projected["status"], projected)

    def test_unreadable_bytes_on_a_colliding_path_reach_e3(self) -> None:
        """P1(d): a second body of unreadable bytes keeps UNREADABLE_JSON."""
        first = (json.dumps({"record_id": f"{TASK}-B1", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        head = (json.dumps({"record_id": f"{TASK}-A", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        manifest = (
            json.dumps(
                {
                    "artifacts": [
                        {"path": "a.json", "task_id": TASK},
                        {"path": "b.json", "task_id": TASK},
                    ]
                },
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        manifest_path = "reports/evidence/G0/MANIFEST.json"
        for raw in (b"{\n", b"\xff\xfe", document_at_depth(12)):
            graph = {
                "completed": [TASK],
                "manifests": [{"path": manifest_path, "raw": manifest}],
                "reconciliations": [],
                "records": [
                    {"path": "reports/evidence/G0/b.json", "raw": first},
                    {"path": "reports/evidence/G0/b.json", "raw": raw},
                    {"path": "reports/evidence/G0/a.json", "raw": head},
                ],
            }
            decision = self._select(graph)
            with self.subTest(body=raw[:8]):
                e1 = self._project(decision, "E1")
                e3 = self._project(decision, "E3", manifest_path)
                self.assertIn("UNREADABLE_JSON", self._codes(e1), e1)
                self.assertIn("AMBIGUOUS_IDENTITY", self._codes(e1), e1)
                self.assertIn("UNREADABLE_JSON", self._codes(e3), e3)
                self.assertNotEqual("PASS", e3["status"], e3)

    def _cli(self, world: World, manifest: str) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", manifest],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertNotIn("Traceback", completed.stderr)
        self.assertTrue(completed.stdout, completed.stderr[-500:])
        payload = json.loads(completed.stdout)
        self.assertIsInstance(payload, dict)
        return payload

    def test_requested_manifest_spelling_is_the_same_path(self) -> None:
        """P2(a): an equivalent spelling of the requested path is not MANIFEST_UNLISTED."""
        for name in ("MANIFEST.json", "requested.json", "requested.manifest"):
            record = Record("reports/evidence/G0/a.json", literal=_document(TASK, f"{TASK}-A"))
            path = f"reports/evidence/G0/{name}"
            world = World((TASK,), (record,), (), (Manifest(path, (ManifestEntry("a.json", TASK),)),))
            spellings = (path, f"./{path}", path.replace("evidence/", "evidence//", 1))
            for spelling in spellings:
                with self.subTest(name=name, spelling=spelling):
                    payload = self._cli(world, spelling)
                    self.assertEqual("PASS", payload["status"], payload)
                    self.assertNotIn("MANIFEST_UNLISTED", {item["code"] for item in payload["findings"]})  # type: ignore[index]

    def test_conventional_manifest_name_is_an_ordinary_member(self) -> None:
        """P2(b)(c): ``MANIFEST.json`` beside the requested manifest matches ``b.json``.

        Listed and unreadable is ``UNREADABLE_JSON``. Present and unlisted is
        ``MANIFEST_UNLISTED`` and the body stays closed. CLI and ``select_graph`` agree.
        """
        head = _document(TASK, f"{TASK}-A")
        for mode in ("listed-unreadable", "unlisted"):
            for member in ("b.json", "MANIFEST.json"):
                records = [Record("reports/evidence/G0/a.json", literal=head)]
                listed = ["a.json"]
                if mode == "listed-unreadable":
                    records.append(Record(f"reports/evidence/G0/{member}", literal=b"{\n"))
                    listed.append(member)
                else:
                    records.append(Record(f"reports/evidence/G0/{member}", literal=b"{\n"))
                path = "reports/evidence/G0/requested.json"
                manifest = Manifest(path, tuple(ManifestEntry(item, TASK) for item in listed))
                world = World((TASK,), tuple(records), (), (manifest,))
                payload = self._cli(world, path)
                raw_manifest = (
                    json.dumps(
                        {"artifacts": [{"path": item, "task_id": TASK} for item in listed]},
                        sort_keys=True,
                    )
                    + "\n"
                ).encode("utf-8")
                graph = {
                    "completed": [TASK],
                    "manifests": [{"path": path, "raw": raw_manifest}],
                    "reconciliations": [],
                    "records": [
                        {"path": item.path, "raw": record_bytes(item)}
                        for item in records
                    ],
                }
                projected = self._project(self._select(graph), "E3", path)
                with self.subTest(mode=mode, member=member):
                    self.assertEqual(payload["status"], projected["status"], (payload, projected))
                    self.assertEqual(
                        sorted(item["code"] for item in payload["findings"]),  # type: ignore[index]
                        sorted(self._codes(projected)),
                    )
                    if mode == "listed-unreadable":
                        self.assertIn("UNREADABLE_JSON", self._codes(projected), projected)
                        self.assertNotEqual("PASS", projected["status"], projected)
                    else:
                        self.assertIn("MANIFEST_UNLISTED", self._codes(projected), projected)
                        self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)
        listed_codes = {}
        for member in ("b.json", "MANIFEST.json"):
            records = [
                Record("reports/evidence/G0/a.json", literal=head),
                Record(f"reports/evidence/G0/{member}", literal=b"{\n"),
            ]
            path = "reports/evidence/G0/requested.json"
            manifest = Manifest(
                path,
                (ManifestEntry("a.json", TASK), ManifestEntry(member, TASK)),
            )
            payload = self._cli(World((TASK,), tuple(records), (), (manifest,)), path)
            listed_codes[member] = sorted(item["code"] for item in payload["findings"])  # type: ignore[index]
        self.assertEqual(listed_codes["b.json"], listed_codes["MANIFEST.json"], listed_codes)


class Cycle2NoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-CYCLE2-NO-GO (2026-11-30) option 1.

    Verdict ``OCOR-DEV-REM-0068-b1919254fb6d-2``. The production script is the
    subject and is not modified by this commit.
    ``CYCLE2_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty. VF-004 is not a
    source test. A later listing that adds a second current record must not
    leave E1 ``PASS``. A manifest and an unreadable body stay on the nodes that
    produce them. A literal backslash is not a POSIX separator.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _bytes(self, task: str, record_id: str) -> bytes:
        return (json.dumps({"record_id": record_id, "task_id": task}, sort_keys=True) + "\n").encode("utf-8")

    def _manifest_bytes(self, names: Sequence[str], task: str = TASK) -> bytes:
        payload = {"artifacts": [{"path": name, "task_id": task} for name in names]}
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _evaluate_listing(self, files: dict[str, bytes], hide_on_first: str | None) -> tuple[str, list[dict[str, str]], dict[str, str], int]:
        module = self._module()

        class View(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self) -> None:
                super().__init__(Path("."), None, files)
                self.calls = 0

            def files(self, prefix: str) -> list[str]:
                found = super().files(prefix)
                if prefix == "reports/evidence":
                    self.calls += 1
                    if hide_on_first and self.calls == 1:
                        return [path for path in found if path != hide_on_first]
                return found

        store = View()
        status, findings, heads = module.evaluate(store, "E1", None, None)
        return status, findings, heads, store.calls

    def test_later_listing_of_a_second_current_record_is_not_pass(self) -> None:
        """E1 is not exit 0 when ``b.json`` appears only after the first listing.

        Both records are current heads of the same task. The manifest lists both.
        The stable listing of the same bytes is ``MULTIPLE_HEADS``.
        """
        record_a = "reports/evidence/G0/a.json"
        record_b = "reports/evidence/G0/b.json"
        manifest = "reports/evidence/G0/MANIFEST.json"
        state = (json.dumps({"completed_evidence_tasks": [TASK]}, sort_keys=True) + "\n").encode("utf-8")
        files = {
            record_a: self._bytes(TASK, "A"),
            record_b: self._bytes(TASK, "B"),
            manifest: self._manifest_bytes(("a.json", "b.json")),
            "reports/development/EXECUTION_STATE.json": state,
        }
        status, findings, _heads, calls = self._evaluate_listing(files, record_b)
        self.assertGreaterEqual(calls, 2)
        self.assertNotEqual("PASS", status, findings)
        self.assertIn("UNREADABLE_JSON", [item["code"] for item in findings], findings)

    def test_stable_listing_with_one_current_head_stays_pass(self) -> None:
        """The same acquisition with one current head and a constant listing stays PASS."""
        record_a = "reports/evidence/G0/a.json"
        manifest = "reports/evidence/G0/MANIFEST.json"
        state = (json.dumps({"completed_evidence_tasks": [TASK]}, sort_keys=True) + "\n").encode("utf-8")
        files = {
            record_a: self._bytes(TASK, "A"),
            manifest: self._manifest_bytes(("a.json",)),
            "reports/development/EXECUTION_STATE.json": state,
        }
        status, findings, heads, _calls = self._evaluate_listing(files, None)
        self.assertEqual("PASS", status, findings)
        self.assertEqual({TASK: "A"}, heads)

    def test_stable_listing_of_two_current_heads_is_multiple_heads(self) -> None:
        """Every path visible on the first listing is ``MULTIPLE_HEADS``, not a partial PASS."""
        record_a = "reports/evidence/G0/a.json"
        record_b = "reports/evidence/G0/b.json"
        manifest = "reports/evidence/G0/MANIFEST.json"
        state = (json.dumps({"completed_evidence_tasks": [TASK]}, sort_keys=True) + "\n").encode("utf-8")
        files = {
            record_a: self._bytes(TASK, "A"),
            record_b: self._bytes(TASK, "B"),
            manifest: self._manifest_bytes(("a.json", "b.json")),
            "reports/development/EXECUTION_STATE.json": state,
        }
        status, findings, _heads, _calls = self._evaluate_listing(files, None)
        self.assertEqual("FAIL", status, findings)
        self.assertEqual(["MULTIPLE_HEADS"], sorted(item["code"] for item in findings))

    def test_duplicate_manifest_does_not_fail_e2_of_the_valid_record(self) -> None:
        """A second manifest that names ``OCOR-DEV-0099`` is not an input of E2.

        The control without that node is PASS. The collision stays off the valid record.
        """
        record = "reports/evidence/G0/a.json"
        manifest = "reports/evidence/G0/MANIFEST.json"
        body = self._bytes(TASK, "A")
        control = {
            "completed": [TASK],
            "manifests": [{"path": manifest, "raw": self._manifest_bytes(("a.json",))}],
            "reconciliations": [],
            "records": [{"path": record, "raw": body}],
        }
        held = self._select(control)["entries"]["E2"][record]
        self.assertEqual("PASS", held["status"], held)
        colliding = {
            "completed": [TASK],
            "manifests": [
                {"path": manifest, "raw": self._manifest_bytes(("a.json",))},
                {"path": manifest, "raw": self._manifest_bytes(("a.json", "missing.json"))},
            ],
            "reconciliations": [],
            "records": [{"path": record, "raw": body}],
        }
        projected = self._select(colliding)["entries"]["E2"][record]
        self.assertEqual("PASS", projected["status"], projected)
        self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
        self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    def test_other_gate_unreadable_body_does_not_fail_e3(self) -> None:
        """Two presentations of ``G1/z.json``, one truncated, do not fail E3 of G0."""
        g0 = "reports/evidence/G0/requested.json"
        g1 = "reports/evidence/G1/MANIFEST.json"
        head = {"path": "reports/evidence/G0/a.json", "raw": self._bytes(TASK, "HEAD")}
        other = {"path": "reports/evidence/G1/z.json", "raw": self._bytes(TASK, "OTHER")}
        manifests = [
            {"path": g0, "raw": self._manifest_bytes(("a.json",))},
            {"path": g1, "raw": self._manifest_bytes(("z.json",))},
        ]
        baseline = {"completed": [TASK], "records": [head, other], "manifests": manifests, "reconciliations": []}
        control = self._select(baseline)["entries"]["E3"][g0]
        self.assertEqual("PASS", control["status"], control)
        duplicate = {
            "completed": [TASK],
            "records": [head, other, {"path": other["path"], "raw": b"{\n"}],
            "manifests": manifests,
            "reconciliations": [],
        }
        projected = self._select(duplicate)["entries"]["E3"][g0]
        self.assertEqual("PASS", projected["status"], projected)
        self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
        self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    def test_g0_cli_stays_pass_when_g1_is_unreadable(self) -> None:
        """The filesystem boundary already keeps E3 of G0 PASS while G1 is truncated."""
        head = Record("reports/evidence/G0/a.json", literal=self._bytes(TASK, "HEAD"))
        other = Record("reports/evidence/G1/z.json", literal=b"{\n")
        g0 = "reports/evidence/G0/requested.json"
        world = World(
            (TASK,),
            (head, other),
            (),
            (
                Manifest(g0, (ManifestEntry("a.json", TASK),)),
                Manifest("reports/evidence/G1/MANIFEST.json", (ManifestEntry("z.json", TASK),)),
            ),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", g0],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual(0, completed.returncode, completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual("PASS", payload["status"], payload)

    def test_disjoint_unreadable_duplicate_does_not_contaminate_e2(self) -> None:
        """An unreadable duplicate of another task does not add ``UNREADABLE_JSON`` to E2."""
        head_path = "reports/evidence/G0/a.json"
        other_task = "OCOR-DEV-0098"
        other_path = "reports/evidence/G1/y.json"
        manifest = "reports/evidence/G0/requested.json"
        head = {"path": head_path, "raw": self._bytes(TASK, "HEAD")}
        collision = {"path": head_path, "raw": self._bytes(TASK, "HEAD-OTHER")}
        manifests = [{"path": manifest, "raw": self._manifest_bytes(("a.json",))}]
        control = self._select(
            {
                "completed": [TASK, other_task],
                "records": [head, collision],
                "manifests": manifests,
                "reconciliations": [],
            }
        )["entries"]["E2"][head_path]
        disjoint = self._select(
            {
                "completed": [TASK, other_task],
                "records": [
                    head,
                    collision,
                    {"path": other_path, "raw": self._bytes(other_task, "OTHER-Y")},
                    {"path": other_path, "raw": b"{\n"},
                ],
                "manifests": manifests,
                "reconciliations": [],
            }
        )["entries"]["E2"][head_path]
        self.assertNotIn("UNREADABLE_JSON", self._codes(control), control)
        self.assertNotIn("UNREADABLE_JSON", self._codes(disjoint), disjoint)
        self.assertEqual(self._codes(control), self._codes(disjoint), (control, disjoint))

    def test_literal_backslash_is_not_a_posix_separator(self) -> None:
        """``requested\\variant.json`` stays one component and is not ``UNREADABLE_JSON``."""
        module = self._module()
        plain = "reports/evidence/G0/requested.json"
        self.assertEqual(module._posix_norm("./" + plain), module._posix_norm(plain))
        doubled = plain.replace("evidence/", "evidence//", 1)
        self.assertEqual(module._posix_norm(doubled), module._posix_norm(plain))
        backslash = "reports/evidence/G0/requested\\variant.json"
        slash = "reports/evidence/G0/requested/variant.json"
        self.assertNotEqual(module._posix_norm(backslash), module._posix_norm(slash))
        self.assertIn("\\", module._posix_norm(backslash))

    def test_backslash_manifest_is_recognised_by_its_preserved_path(self) -> None:
        """Acquisition and class 16 keep the literal backslash. ``requested.json`` stays exit 0."""
        backslash = "reports/evidence/G0/requested\\variant.json"
        slash = "reports/evidence/G0/requested/variant.json"
        record = Record("reports/evidence/G0/a.json", literal=self._bytes(TASK, "A"))
        extra = Record(slash, literal=b"{\n")
        world = World(
            (TASK,),
            (record, extra),
            (),
            (Manifest(backslash, (ManifestEntry("a.json", TASK),)),),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", backslash],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
            other_name = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", slash],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual(0, completed.returncode, completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual("PASS", payload["status"], payload)
        self.assertEqual([], payload["findings"])
        self.assertNotEqual(0, other_name.returncode, other_name.stdout)
        graph = {
            "completed": [TASK],
            "manifests": [{"path": backslash, "raw": self._manifest_bytes(("a.json",))}],
            "reconciliations": [],
            "records": [{"path": "reports/evidence/G0/a.json", "raw": self._bytes(TASK, "A")}],
        }
        projected_map = self._select(graph)["entries"]["E3"]
        self.assertIn(backslash, projected_map)
        projected = projected_map[backslash]
        self.assertEqual("PASS", projected["status"], projected)

    def test_lexical_spellings_of_requested_json_stay_pass(self) -> None:
        """``./`` and ``//`` are the same path. ``requested.json`` stays exit 0."""
        plain = "reports/evidence/G0/requested.json"
        world = World(
            (TASK,),
            (Record("reports/evidence/G0/a.json", literal=self._bytes(TASK, "A")),),
            (),
            (Manifest(plain, (ManifestEntry("a.json", TASK),)),),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            for spelling in (plain, "./" + plain, plain.replace("evidence/", "evidence//", 1)):
                with self.subTest(spelling=spelling):
                    completed = subprocess.run(
                        [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", spelling],
                        cwd=root,
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(0, completed.returncode, completed.stdout)
                    payload = json.loads(completed.stdout)
                    self.assertEqual("PASS", payload["status"], payload)

    def test_unlisted_member_stays_manifest_unlisted(self) -> None:
        """A real unlisted member is ``MANIFEST_UNLISTED``. The requested name alone is not."""
        plain = "reports/evidence/G0/requested.json"
        records = (
            Record("reports/evidence/G0/a.json", literal=self._bytes(TASK, "A")),
            Record("reports/evidence/G0/extra.json", literal=self._bytes(TASK, "E")),
        )
        world = World((TASK,), records, (), (Manifest(plain, (ManifestEntry("a.json", TASK),)),))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--manifest", plain],
                cwd=root,
                text=True,
                capture_output=True,
                check=False,
            )
        payload = json.loads(completed.stdout)
        self.assertEqual(["MANIFEST_UNLISTED"], sorted(item["code"] for item in payload["findings"]))
        self.assertNotEqual("PASS", payload["status"], payload)


class Cycle2PrereviewRepairTests(Cycle2NoGoOption1Tests):
    """RED for OCOR-DEV-REM-0068-8bd400a50032-pre findings P1, P2, and P4.

    The production script is the subject and is not modified by the RED commit.
    No green expectation is rewritten. The sixteen cells in
    ``CYCLE2_PREREVIEW_FIXED_RECON_CELLS`` stay outside this product.
    """

    _RECON = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"
    _RECORD = "reports/evidence/G0/a.json"
    _MANIFEST = "reports/evidence/G0/MANIFEST.json"

    def _base_graph(self) -> dict[str, object]:
        return {
            "completed": [TASK],
            "manifests": [{"path": self._MANIFEST, "raw": self._manifest_bytes(("a.json",))}],
            "reconciliations": [],
            "records": [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}],
        }

    def _collection(self, kind: str) -> str:
        return {"record": "records", "manifest": "manifests", "reconciliation": "reconciliations"}[kind]

    def _place(self, graph: dict[str, object], kind: str, path: str, raw: object) -> None:
        nodes = graph[self._collection(kind)]
        self.assertIsInstance(nodes, list)
        nodes.append({"path": path, "raw": raw})

    def _kind_bytes(self, kind: str, body: str) -> object:
        if body == "truncated":
            return b"{\n"
        if body == "non-bytes":
            return "not-bytes"
        if body == "non-utf8":
            return b"\xff\xfe"
        if kind == "manifest":
            return self._manifest_bytes(("a.json", "missing.json"))
        if kind == "reconciliation":
            payload = {
                "reconciles": {},
                "remaining_head": f"{TASK}-A",
                "selection_proof": {"selected_path": self._RECORD},
                "supersedes": [f"{TASK}-B"],
            }
            return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
        return self._bytes(TASK, "B")

    def _projection(self, decision: dict[str, object], entry: str) -> dict[str, object]:
        entries = decision["entries"]
        self.assertIsInstance(entries, dict)
        chosen = entries[entry]
        self.assertIsInstance(chosen, dict)
        key = self._RECORD if entry == "E2" else self._MANIFEST
        projected = chosen[key]
        self.assertIsInstance(projected, dict)
        return projected

    def _signature(self, payload: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
        return str(payload["status"]), tuple(sorted(self._codes(payload)))

    def test_fixed_recon_cells_are_sixteen_and_outside_this_product(self) -> None:
        """The written exception is exactly those sixteen labels."""
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))
        self.assertEqual(len(set(CYCLE2_PREREVIEW_FIXED_RECON_CELLS)), 16)
        for label in CYCLE2_PREREVIEW_FIXED_RECON_CELLS:
            self.assertTrue(label.startswith("reconciliation/"), label)

    def test_repeated_reconciliation_does_not_change_e3(self) -> None:
        """P1(a): two reconciliations on the exact path leave E3 as the single one does."""
        single = self._base_graph()
        double = self._base_graph()
        body = self._kind_bytes("reconciliation", "other")
        self._place(single, "reconciliation", self._RECON, body)
        self._place(double, "reconciliation", self._RECON, body)
        self._place(double, "reconciliation", self._RECON, b"{\n")
        one = self._projection(self._select(single), "E3")
        two = self._projection(self._select(double), "E3")
        self.assertEqual("PASS", one["status"], one)
        self.assertEqual(self._signature(one), self._signature(two), (one, two))

    def test_outside_record_collision_does_not_change_e2_or_e3(self) -> None:
        """P1(b): a repeated record outside evidence and the reconciliation directory stays off."""
        single = self._base_graph()
        double = self._base_graph()
        path = "reports/other/x.json"
        body = self._bytes(TASK, "X")
        self._place(single, "record", path, body)
        self._place(double, "record", path, body)
        self._place(double, "record", path, b"{\n")
        for entry in ("E2", "E3"):
            one = self._projection(self._select(single), entry)
            two = self._projection(self._select(double), entry)
            self.assertEqual("PASS", one["status"], (entry, one))
            self.assertEqual(self._signature(one), self._signature(two), (entry, one, two))

    def test_outside_reconciliation_name_does_not_change_e2_or_e3(self) -> None:
        """P1(c): a repeated reconciliation file outside the exact directory stays off."""
        single = self._base_graph()
        double = self._base_graph()
        path = "reports/elsewhere/OCOR-DEV-0099.json"
        body = self._kind_bytes("reconciliation", "other")
        self._place(single, "reconciliation", path, body)
        self._place(double, "reconciliation", path, body)
        self._place(double, "reconciliation", path, body)
        for entry in ("E2", "E3"):
            one = self._projection(self._select(single), entry)
            two = self._projection(self._select(double), entry)
            self.assertEqual("PASS", one["status"], (entry, one))
            self.assertEqual(self._signature(one), self._signature(two), (entry, one, two))

    def test_non_admitted_collision_keeps_the_same_projection(self) -> None:
        """Generated isolation product: one presentation and two have the same projection.

        A projection that does not admit the node is unchanged by a second body.
        E2 admits an evidence record and the exact reconciliation directory.
        E3 admits the requested manifest and the members it lists. The sixteen
        fixed cells are not in this product.
        """
        placements = (
            ("recon-exact", "reconciliation", self._RECON, frozenset({"E2"})),
            ("outside-record", "record", "reports/other/x.json", frozenset()),
            ("outside-manifest", "manifest", "reports/other/m.json", frozenset()),
            ("outside-recon-name", "reconciliation", "reports/elsewhere/OCOR-DEV-0099.json", frozenset()),
        )
        bodies = ("equal", "other", "truncated", "non-bytes")
        failures: list[str] = []
        checked = 0
        for label, kind, path, admitted in placements:
            first = self._kind_bytes(kind, "other")
            for body in bodies:
                second: object = first if body == "equal" else self._kind_bytes(kind, body)
                single = self._base_graph()
                double = self._base_graph()
                self._place(single, kind, path, first)
                self._place(double, kind, path, first)
                self._place(double, kind, path, second)
                try:
                    one_decision = self._select(single)
                    two_decision = self._select(double)
                except Exception as exc:  # noqa: BLE001 - the product must not raise
                    failures.append(f"{label}/{kind}/{body}: raised {type(exc).__name__}: {exc}")
                    continue
                for entry in ("E2", "E3"):
                    if entry in admitted:
                        continue
                    checked += 1
                    one = self._projection(one_decision, entry)
                    two = self._projection(two_decision, entry)
                    if self._signature(one) != self._signature(two):
                        failures.append(
                            f"{label}/{kind}/{body}/{entry}: {self._signature(one)} != {self._signature(two)}"
                        )
        self.assertGreaterEqual(checked, 24)
        self.assertEqual([], failures, failures[:12])

    def _spellings(self, path: str) -> tuple[str, ...]:
        dotted = "./" + path
        if "/" in path:
            doubled = path.replace("/", "//", 1)
            head, tail = path.split("/", 1)
            inside = f"{head}/./{tail}"
        else:
            doubled = "//" + path
            inside = "/./" + path
        return (path, dotted, doubled, inside)

    def test_record_spellings_match_the_plain_path(self) -> None:
        """P2: ``--record`` spellings ``./``, ``//`` and ``/./`` are the plain path."""
        plain = self._RECORD
        world = World(
            (TASK,),
            (Record(plain, literal=self._bytes(TASK, "A")),),
            (),
            (Manifest(self._MANIFEST, (ManifestEntry("a.json", TASK),)),),
        )
        expected = _production(world, "E2", plain)
        self.assertEqual("PASS", expected.status, expected)
        for spelling in self._spellings(plain)[1:]:
            with self.subTest(spelling=spelling):
                outcome = _production(world, "E2", spelling)
                self.assertEqual(expected, outcome, spelling)

    def test_backslash_record_spellings_match_the_plain_path(self) -> None:
        """P2: a literal backslash stays one name under the same spellings."""
        plain = "reports/evidence/G0/b\\c.json"
        world = World(
            (TASK,),
            (Record(plain, literal=self._bytes(TASK, "A")),),
            (),
            (Manifest(self._MANIFEST, (ManifestEntry("b\\c.json", TASK),)),),
        )
        expected = _production(world, "E2", plain)
        self.assertEqual("PASS", expected.status, expected)
        for spelling in self._spellings(plain)[1:]:
            with self.subTest(spelling=spelling):
                outcome = _production(world, "E2", spelling)
                self.assertEqual(expected, outcome, spelling)

    def test_manifest_entry_spellings_match_the_plain_entry(self) -> None:
        """P2: class 16 treats ``./``, ``//`` and ``/./`` as the listed member."""
        record = Record(self._RECORD, literal=self._bytes(TASK, "A"))
        for entry in self._spellings("a.json"):
            with self.subTest(entry=entry):
                world = World(
                    (TASK,),
                    (record,),
                    (),
                    (Manifest(self._MANIFEST, (ManifestEntry(entry, TASK),)),),
                )
                outcome = _production(world, "E3")
                self.assertEqual("PASS", outcome.status, outcome)
                self.assertEqual((), outcome.findings, outcome)

    def test_unlisted_member_stays_unlisted_beside_a_spelled_entry(self) -> None:
        """A real extra file is still ``MANIFEST_UNLISTED`` when the entry uses ``./``."""
        world = World(
            (TASK,),
            (
                Record(self._RECORD, literal=self._bytes(TASK, "A")),
                Record("reports/evidence/G0/extra.json", literal=self._bytes(TASK, "E")),
            ),
            (),
            (Manifest(self._MANIFEST, (ManifestEntry("./a.json", TASK),)),),
        )
        outcome = _production(world, "E3")
        self.assertEqual(frozenset({("MANIFEST_UNLISTED", "E3")}), frozenset((item.code, item.entry) for item in outcome.findings))
        self.assertNotEqual("PASS", outcome.status, outcome)

    def test_posix_norm_matches_posixpath_except_two_written_rules(self) -> None:
        """P4: the oracle is ``posixpath.normpath``, plus the two written differences."""
        import posixpath

        module = self._module()
        components = ("a", "b\\c", ".", "..", "", " ", "é", "MANIFEST.json", "x.json")
        prefixes = ("", "/", "./", "//")
        empty_for_dot = 0
        leading_double_slash = 0
        other: list[tuple[str, str, str]] = []
        idempotent_breaks = 0
        generated = 0

        def consider(path: str) -> None:
            nonlocal empty_for_dot, leading_double_slash, idempotent_breaks, generated
            generated += 1
            got = module._posix_norm(path)
            if module._posix_norm(got) != got:
                idempotent_breaks += 1
            oracle = posixpath.normpath(path)
            if got == oracle:
                return
            if got == "" and oracle == ".":
                empty_for_dot += 1
                return
            if oracle.startswith("//") and got == oracle[1:]:
                leading_double_slash += 1
                return
            if len(other) < 8:
                other.append((path, got, oracle))

        consider("")
        for prefix in prefixes:
            consider(prefix)
        for length in range(1, 5):
            seeds = [0] * length
            while True:
                body = "/".join(components[index] for index in seeds)
                for prefix in prefixes:
                    if prefix in ("", "./", "//"):
                        consider(prefix + body)
                    else:
                        consider("/" + body)
                cursor = length - 1
                while cursor >= 0:
                    seeds[cursor] += 1
                    if seeds[cursor] < len(components):
                        break
                    seeds[cursor] = 0
                    cursor -= 1
                else:
                    break
        self.assertGreater(generated, 20000)
        self.assertGreater(empty_for_dot, 0)
        self.assertGreater(leading_double_slash, 0)
        self.assertEqual(0, idempotent_breaks)
        self.assertEqual([], other)

    def test_coherent_files_change_never_passes_and_constant_matches(self) -> None:
        """P4: a later listing that differs never PASSes. A constant listing matches ``files``."""
        module = self._module()
        record_a = self._RECORD
        record_b = "reports/evidence/G0/b.json"
        manifest = self._MANIFEST
        note = "reports/evidence/note.txt"
        other_manifest = "reports/evidence/G1/MANIFEST.json"
        state = (json.dumps({"completed_evidence_tasks": [TASK]}, sort_keys=True) + "\n").encode("utf-8")
        # The constant tree is one current head. Added names are injected by the view
        # and are not part of that photograph.
        files = {
            record_a: self._bytes(TASK, "A"),
            manifest: self._manifest_bytes(("a.json",)),
            "reports/development/EXECUTION_STATE.json": state,
        }
        plain = module.Store(Path("."), None, files)
        plain_status, plain_findings, _heads = module.evaluate(plain, "E1", None, None)
        self.assertEqual("PASS", plain_status, plain_findings)

        class View(module.Store):  # type: ignore[name-defined, misc]
            def __init__(self, mutate_call: int, operation: str, extra: str) -> None:
                super().__init__(Path("."), None, files)
                self.calls = 0
                self.mutate_call = mutate_call
                self.operation = operation
                self.extra = extra

            def files(self, prefix: str) -> list[str]:
                found = list(super().files(prefix))
                if prefix != "reports/evidence":
                    return found
                self.calls += 1
                if self.calls != self.mutate_call:
                    return found
                if self.operation == "add" and self.extra not in found:
                    return sorted([*found, self.extra])
                if self.operation == "drop":
                    return [path for path in found if path != record_a]
                return found

        constant = View(0, "add", record_b)
        constant_status, constant_findings, _heads = module.evaluate(constant, "E1", None, None)
        self.assertEqual(plain_status, constant_status, constant_findings)
        observed = 0
        for entry in ("E1", "E2"):
            focus = None if entry == "E1" else record_a
            for mutate_call in (1, 2, 3):
                for operation, extra in (
                    ("add", record_b),
                    ("add", other_manifest),
                    ("add", note),
                    ("drop", record_a),
                ):
                    store = View(mutate_call, operation, extra)
                    status, findings, _heads = module.evaluate(store, entry, focus, None)
                    if store.calls < mutate_call:
                        continue
                    observed += 1
                    self.assertNotEqual(
                        "PASS",
                        status,
                        (entry, mutate_call, operation, extra, findings),
                    )
        self.assertGreaterEqual(observed, 16)


class Cycle3NoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-CYCLE3-NO-GO (2026-11-30) option 1.

    Verdict ``OCOR-DEV-REM-0068-1d1c987122cb-3``. The production script is the
    subject and is not modified by this commit.
    ``CYCLE3_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty. VF-004 is not a
    source test. The sixteen cells of
    ``Repair1PrereviewTests.test_repeated_node_is_not_less_severe_than_its_own_path``
    stay. A manifest of any name is not an input of E2. Two copies of the
    dependency a direct arc names, a truncated body of another task, and an
    out-of-perimeter homonym do not change E2 of the valid record. An unlisted
    file in the requested directory counts only as ``MANIFEST_UNLISTED``.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _RECORD = "reports/evidence/G0/a.json"
    _HEAD = "reports/evidence/G0/head.json"
    _PRIOR = "reports/evidence/G0/prior.json"
    _OTHER = "OCOR-DEV-0098"

    def test_green_expectations_are_not_rewritten(self) -> None:
        """No green expectation is rewritten before the production edit."""
        self.assertEqual((), CYCLE3_NO_GO_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _signature(self, payload: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
        return str(payload["status"]), tuple(sorted(self._codes(payload)))

    def _bytes(self, task: str, record_id: str, supersedes: str | None = None) -> bytes:
        payload: dict[str, str] = {"record_id": record_id, "task_id": task}
        if supersedes is not None:
            payload["supersedes"] = supersedes
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _manifest_bytes(self, names: Sequence[str], task: str = TASK) -> bytes:
        body = {"artifacts": [{"path": name, "task_id": task} for name in names]}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _e2(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E2"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _e3(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E3"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _record_graph(self, manifests: list[dict[str, object]] | None = None) -> dict[str, object]:
        return {
            "completed": [TASK],
            "manifests": [] if manifests is None else manifests,
            "reconciliations": [],
            "records": [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}],
        }

    def test_record_without_a_manifest_stays_pass(self) -> None:
        """The valid record alone is E2 ``PASS``. That is the control."""
        projected = self._e2(self._record_graph(), self._RECORD)
        self.assertEqual(("PASS", ()), self._signature(projected), projected)

    def test_arbitrary_manifest_name_does_not_change_e2(self) -> None:
        """A manifest is not an E2 input, whatever its file name.

        The readable manifest that lists ``a.json`` does not yield
        ``RECONCILIATION_ABSENT``. The same manifest truncated does not yield
        ``UNREADABLE_JSON``. The name is not only ``requested.json``.
        """
        control = self._signature(self._e2(self._record_graph(), self._RECORD))
        names = ("requested.json", "notes.json", "gate-index.json")
        for name in names:
            path = f"reports/evidence/G0/{name}"
            readable = self._record_graph([{"path": path, "raw": self._manifest_bytes(("a.json",))}])
            truncated = self._record_graph([{"path": path, "raw": b"{\n"}])
            for label, graph in (("readable", readable), ("truncated", truncated)):
                with self.subTest(name=name, body=label):
                    projected = self._e2(graph, self._RECORD)
                    self.assertEqual(control, self._signature(projected), projected)
                    self.assertNotIn("RECONCILIATION_ABSENT", self._codes(projected), projected)
                    self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    def test_conventional_manifest_name_stays_a_manifest(self) -> None:
        """``MANIFEST.json`` stays a manifest projection and is not an E2 record."""
        path = "reports/evidence/G0/MANIFEST.json"
        graph = self._record_graph([{"path": path, "raw": self._manifest_bytes(("a.json",))}])
        decision = self._select(graph)
        self.assertIn(path, decision["entries"]["E3"])
        self.assertNotIn(path, decision["entries"]["E2"])
        projected = decision["entries"]["E2"][self._RECORD]
        self.assertEqual(("PASS", ()), self._signature(projected), projected)
        truncated = self._record_graph([{"path": path, "raw": b"{\n"}])
        held = self._e2(truncated, self._RECORD)
        self.assertNotIn("UNREADABLE_JSON", self._codes(held), held)
        self.assertNotIn("RECONCILIATION_ABSENT", self._codes(held), held)

    def _chain(self, extras: list[dict[str, object]], tasks: Sequence[str] = (TASK,)) -> dict[str, object]:
        records: list[dict[str, object]] = [
            {"path": self._PRIOR, "raw": self._bytes(TASK, "P")},
            {"path": self._HEAD, "raw": self._bytes(TASK, "A", "P")},
        ]
        records.extend(extras)
        return {
            "completed": list(tasks),
            "manifests": [],
            "reconciliations": [],
            "records": records,
        }

    def test_unique_predecessor_and_successor_stay_pass(self) -> None:
        """``P`` and ``A`` unique and valid stay E2 ``PASS`` on the successor."""
        projected = self._e2(self._chain([]), self._HEAD)
        self.assertEqual(("PASS", ()), self._signature(projected), projected)

    def test_direct_arc_deviations_do_not_change_e2_of_the_valid_record(self) -> None:
        """The three verdict deviations, and the same class on another path.

        Two readable copies of the dependency, a truncated presentation of
        another task, and an out-of-perimeter record with the same id do not
        add ``AMBIGUOUS_IDENTITY`` or ``UNREADABLE_JSON`` to E2 of ``A``.
        """
        control = self._signature(self._e2(self._chain([]), self._HEAD))
        other = "reports/evidence/G1/OCOR-DEV-0098.b.json"
        other_class = "reports/evidence/G2/OCOR-DEV-0097.c.json"
        outside = "reports/local/disjoint.json"
        outside_class = "reports/staging/homonym.json"
        deviations: dict[str, dict[str, object]] = {
            "two-readable-copies": self._chain(
                [{"path": self._PRIOR, "raw": self._bytes(TASK, "P")}]
            ),
            "truncated-other-task": self._chain(
                [
                    {"path": self._PRIOR, "raw": self._bytes(TASK, "P")},
                    {"path": other, "raw": self._bytes(self._OTHER, "X")},
                    {"path": other, "raw": b"{\n"},
                ],
                (TASK, self._OTHER),
            ),
            "truncated-other-task-alone": self._chain(
                [
                    {"path": other_class, "raw": self._bytes("OCOR-DEV-0097", "Y")},
                    {"path": other_class, "raw": b"{\n"},
                ],
                (TASK, "OCOR-DEV-0097"),
            ),
            "outside-homonym": self._chain(
                [
                    {"path": outside, "raw": self._bytes(self._OTHER, "P")},
                    {"path": outside, "raw": self._bytes(self._OTHER, "P")},
                ],
                (TASK, self._OTHER),
            ),
            "outside-homonym-other-path": self._chain(
                [
                    {"path": outside_class, "raw": self._bytes(self._OTHER, "P")},
                    {"path": outside_class, "raw": b"{\n"},
                ],
                (TASK, self._OTHER),
            ),
        }
        for label, graph in deviations.items():
            with self.subTest(label=label):
                projected = self._e2(graph, self._HEAD)
                self.assertEqual(control, self._signature(projected), projected)
                self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    def _admission(self, extras: list[dict[str, object]], tasks: Sequence[str] = (TASK,)) -> tuple[str, dict[str, object]]:
        path = "reports/evidence/G0/requested.json"
        records: list[dict[str, object]] = [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}]
        records.extend(extras)
        graph = {
            "completed": list(tasks),
            "manifests": [{"path": path, "raw": self._manifest_bytes(("a.json",))}],
            "reconciliations": [],
            "records": records,
        }
        return path, graph

    def test_unlisted_file_counts_only_as_presence(self) -> None:
        """E3 admits the requested manifest and the members it lists.

        ``loose.json`` of the same task is ``MANIFEST_UNLISTED``. A second
        truncated copy, another unlisted name, and another task do not add
        ``AMBIGUOUS_IDENTITY`` or ``UNREADABLE_JSON``. The manifest that lists
        only ``a.json`` stays ``PASS``.
        """
        path, listed = self._admission([])
        control = self._e3(listed, path)
        self.assertEqual(("PASS", ()), self._signature(control), control)
        loose = "reports/evidence/G0/loose.json"
        stray = "reports/evidence/G0/stray.json"
        cases = {
            "loose-valid": self._admission([{"path": loose, "raw": self._bytes(TASK, "L")}]),
            "loose-second-truncated": self._admission(
                [
                    {"path": loose, "raw": self._bytes(TASK, "L")},
                    {"path": loose, "raw": b"{\n"},
                ]
            ),
            "stray-second-truncated": self._admission(
                [
                    {"path": stray, "raw": self._bytes(TASK, "S")},
                    {"path": stray, "raw": b"{\n"},
                ]
            ),
            "loose-other-task-truncated": self._admission(
                [
                    {"path": loose, "raw": self._bytes(self._OTHER, "L")},
                    {"path": loose, "raw": b"{\n"},
                ],
                (TASK, self._OTHER),
            ),
        }
        for label, (manifest, graph) in cases.items():
            with self.subTest(label=label):
                projected = self._e3(graph, manifest)
                self.assertEqual(("FAIL", ("MANIFEST_UNLISTED",)), self._signature(projected), projected)
                self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)


class Cycle3PrereviewClassTests(unittest.TestCase):
    """Class members left open by the cycle-3 preventive review.

    Option 1 removes manifest nodes from the E2 projection only. E3 still reads
    a listed member. Identical byte copies of a dependency stay one identity.
    A different body of that same dependency stays a collision. A disjoint task
    does not lend its ``record_id``. Generated products use the standard library.
    No green expectation of ``Cycle3NoGoOption1Tests`` is rewritten.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _RECORD = "reports/evidence/G0/a.json"
    _HEAD = "reports/evidence/G0/head.json"
    _PRIOR = "reports/evidence/G0/prior.json"
    _GRAND = "reports/evidence/G0/grand.json"
    _OTHER = "OCOR-DEV-0098"
    _RECON = (
        "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"
    )

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _signature(self, payload: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
        return str(payload["status"]), tuple(sorted(self._codes(payload)))

    def _bytes(self, task: str, record_id: str, supersedes: str | None = None, **extra: str) -> bytes:
        payload: dict[str, str] = {"record_id": record_id, "task_id": task}
        if supersedes is not None:
            payload["supersedes"] = supersedes
        payload.update(extra)
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _manifest_bytes(self, names: Sequence[str], task: str = TASK) -> bytes:
        body = {"artifacts": [{"path": name, "task_id": task} for name in names]}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _e1(self, graph: dict[str, object]) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E1"]
        self.assertIsInstance(projected, dict)
        return projected

    def _e2(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E2"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _e3(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E3"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _record_graph(self, manifests: list[dict[str, object]] | None = None) -> dict[str, object]:
        return {
            "completed": [TASK],
            "manifests": [] if manifests is None else manifests,
            "reconciliations": [],
            "records": [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}],
        }

    def _chain(self, records: list[dict[str, object]], tasks: Sequence[str] = (TASK,)) -> dict[str, object]:
        base = [
            {"path": self._PRIOR, "raw": self._bytes(TASK, "P")},
            {"path": self._HEAD, "raw": self._bytes(TASK, "A", "P")},
        ]
        return {
            "completed": list(tasks),
            "manifests": [],
            "reconciliations": [],
            "records": [*base, *records],
        }

    def test_listed_member_presented_as_manifest_stays_unreadable_on_e3(self) -> None:
        """E3 still reads a listed member whose declared type is manifest.

        The same node does not change E2 of the valid record. Presented as a
        record, the unreadable body was already ``UNREADABLE_JSON``.
        """
        requested = "reports/evidence/G0/requested.json"
        nested = "reports/evidence/G0/nested.json"
        control = self._signature(self._e2(self._record_graph(), self._RECORD))
        bodies = (b"{\n", b"\xff", b"", b"[]")
        for body in bodies:
            graph = {
                "completed": [TASK],
                "reconciliations": [],
                "records": [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}],
                "manifests": [
                    {"path": requested, "raw": self._manifest_bytes(("a.json", "nested.json"))},
                    {"path": nested, "raw": body},
                ],
            }
            with self.subTest(body=body):
                projected = self._e3(graph, requested)
                self.assertIn("UNREADABLE_JSON", self._codes(projected), projected)
                self.assertEqual("FAIL", projected["status"], projected)
                held = self._e2(graph, self._RECORD)
                self.assertEqual(control, self._signature(held), held)

    def test_manifest_on_any_path_does_not_change_e2(self) -> None:
        """E2 of the valid record is unchanged for every manifest path and body.

        The product includes the exact reconciliation path. ``itertools.product``
        is the generator. E1 of a manifest that lists the record is ``PASS``
        with the record as the validated head: the manifest is not a record,
        whatever its name is. That expectation is the one listed in
        ``E1_MANIFEST_ROLE_GREEN_EXPECTATIONS_REWRITTEN``.
        """
        control = self._signature(self._e2(self._record_graph(), self._RECORD))
        listing = self._manifest_bytes(("a.json",))
        nested = {"artifacts": [{"path": "a.json", "task_id": TASK}]}
        deep: object = nested
        for _depth in range(12):
            deep = {"wrap": deep}
        bodies = (
            listing,
            b"{\n",
            b"",
            b"\xff",
            b"[]",
            b"1\n",
            (json.dumps(deep) + "\n").encode("utf-8"),
            self._bytes(TASK, "M"),
        )
        paths = (
            "reports/evidence/G0/requested.json",
            "reports/evidence/G0/notes.json",
            "reports/evidence/G1/gate.json",
            "reports/evidence/G0/MANIFEST.json",
            self._RECON,
            "reports/local/note.json",
        )
        seen = 0
        for path, body in itertools.product(paths, bodies):
            seen += 1
            graph = self._record_graph([{"path": path, "raw": body}])
            with self.subTest(path=path, body=body[:12]):
                projected = self._e2(graph, self._RECORD)
                self.assertEqual(control, self._signature(projected), projected)
        self.assertEqual(len(paths) * len(bodies), seen)
        listed = self._record_graph(
            [{"path": "reports/evidence/G0/requested.json", "raw": listing}]
        )
        root = self._e1(listed)
        self.assertEqual(("PASS", ()), self._signature(root), root)
        self.assertEqual({TASK: "A"}, root["validated_heads"], root)
        renamed = self._record_graph(
            [{"path": "reports/evidence/G0/requested.manifest", "raw": listing}]
        )
        self.assertEqual(root, self._e1(renamed))

    def test_disjoint_homonym_inside_evidence_does_not_change_e2(self) -> None:
        """A collision of another task, even with the same id, is not the dependency.

        The product places that collision in several evidence directories and
        varies the second body. ``itertools.product`` is the generator.
        """
        control = self._signature(self._e2(self._chain([]), self._HEAD))
        paths = (
            "reports/evidence/G1/OCOR-DEV-0098.b.json",
            "reports/evidence/G2/OCOR-DEV-0097.c.json",
            "reports/evidence/G3/note.json",
        )
        seconds = (
            b"{\n",
            b"",
            b"\xff",
            self._bytes(self._OTHER, "Q"),
            self._bytes(self._OTHER, "P"),
            b"[]",
        )
        seen = 0
        for path, second in itertools.product(paths, seconds):
            seen += 1
            graph = self._chain(
                [
                    {"path": path, "raw": self._bytes(self._OTHER, "P")},
                    {"path": path, "raw": second},
                ],
                (TASK, self._OTHER),
            )
            with self.subTest(path=path, second=second[:16]):
                projected = self._e2(graph, self._HEAD)
                self.assertEqual(control, self._signature(projected), projected)
                self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)
        self.assertEqual(len(paths) * len(seconds), seen)

    def test_different_body_of_the_dependency_stays_a_collision(self) -> None:
        """Identical copies stay ``PASS``. A different body does not.

        The adopted example leaves two copies of the dependency on ``PASS``.
        The same ``record_id`` with another task, no task, or an extra field is
        not a copy. An ancestor disagreement of the same task reaches the head.
        Two identical copies of that ancestor do not.
        """
        copies = self._chain([{"path": self._PRIOR, "raw": self._bytes(TASK, "P")}])
        held = self._e2(copies, self._HEAD)
        self.assertEqual(("PASS", ()), self._signature(held), held)
        disagreements = {
            "other-task": self._bytes(self._OTHER, "P"),
            "no-task": (json.dumps({"record_id": "P"}, sort_keys=True) + "\n").encode("utf-8"),
            "extra-field": self._bytes(TASK, "P", execution_commit="abc"),
        }
        for label, body in disagreements.items():
            graph = self._chain([{"path": self._PRIOR, "raw": body}], (TASK, self._OTHER))
            with self.subTest(label=label):
                projected = self._e2(graph, self._HEAD)
                self.assertIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)
                self.assertEqual("FAIL", projected["status"], projected)
        ancestor = {
            "completed": [TASK, self._OTHER],
            "manifests": [],
            "reconciliations": [],
            "records": [
                {"path": self._GRAND, "raw": self._bytes(TASK, "G")},
                {"path": self._GRAND, "raw": self._bytes(self._OTHER, "G")},
                {"path": self._PRIOR, "raw": self._bytes(TASK, "P", "G")},
                {"path": self._HEAD, "raw": self._bytes(TASK, "A", "P")},
            ],
        }
        projected = self._e2(ancestor, self._HEAD)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
        self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)
        ancestor_copies = {
            "completed": [TASK],
            "manifests": [],
            "reconciliations": [],
            "records": [
                {"path": self._GRAND, "raw": self._bytes(TASK, "G")},
                {"path": self._GRAND, "raw": self._bytes(TASK, "G")},
                {"path": self._PRIOR, "raw": self._bytes(TASK, "P", "G")},
                {"path": self._HEAD, "raw": self._bytes(TASK, "A", "P")},
            ],
        }
        held = self._e2(ancestor_copies, self._HEAD)
        self.assertEqual(("PASS", ()), self._signature(held), held)

    def test_unlisted_file_outcome_does_not_depend_on_the_body(self) -> None:
        """E3 of an unlisted file in the requested directory is presence only.

        ``itertools.product`` varies the body, the collection and a second
        presentation. The signature stays ``MANIFEST_UNLISTED`` alone.
        """
        requested = "reports/evidence/G0/requested.json"
        loose = "reports/evidence/G0/loose.json"
        bodies = (
            self._bytes(TASK, "L"),
            self._bytes(self._OTHER, "L"),
            b"{\n",
            b"",
            b"\xff",
            b"[]",
            self._manifest_bytes(("a.json",)),
            (json.dumps({"record_id": "L"}) + "\n").encode("utf-8"),
        )
        collections = ("records", "manifests")
        repeats = (False, True)
        seen = 0
        for body, collection, repeat in itertools.product(bodies, collections, repeats):
            seen += 1
            records: list[dict[str, object]] = [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}]
            manifests: list[dict[str, object]] = [
                {"path": requested, "raw": self._manifest_bytes(("a.json",))}
            ]
            node = {"path": loose, "raw": body}
            second = {"path": loose, "raw": b"{\n"}
            if collection == "records":
                records.append(node)
                if repeat:
                    records.append(second)
            else:
                manifests.append(node)
                if repeat:
                    manifests.append(second)
            graph = {
                "completed": [TASK, self._OTHER],
                "manifests": manifests,
                "reconciliations": [],
                "records": records,
            }
            with self.subTest(collection=collection, repeat=repeat, body=body[:12]):
                projected = self._e3(graph, requested)
                self.assertEqual(("FAIL", ("MANIFEST_UNLISTED",)), self._signature(projected), projected)
        self.assertEqual(len(bodies) * len(collections) * len(repeats), seen)


class Cycle4NoGoOption1Tests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-CYCLE4-NO-GO-REFORMULATION (2026-12-01) option 1.

    Verdict ``OCOR-DEV-REM-0068-450ea022100f-4``. The production script is the
    subject and is not modified by this commit.
    ``CYCLE4_NO_GO_GREEN_EXPECTATIONS_REWRITTEN`` is empty. A node presented
    only as a manifest does not become an E1 head. E2 counts a collision only
    on presentations it admits, so a manifest on the head or the predecessor
    does not change E2. E3 keeps a presented path even when the raw is not
    bytes: an unlisted file is ``MANIFEST_UNLISTED`` and a listed unreadable
    member is ``UNREADABLE_JSON``. The sixteen cells stay.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _RECORD = "reports/evidence/G0/a.json"
    _HEAD = "reports/evidence/G0/a.json"
    _PRIOR = "reports/evidence/G0/p.json"
    _ACCEPTED = "reports/evidence/G0/m.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"

    def test_green_expectations_are_not_rewritten(self) -> None:
        """No green expectation is rewritten before the production edit."""
        self.assertEqual((), CYCLE4_NO_GO_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))
        self.assertTrue(
            hasattr(
                Repair1PrereviewTests,
                "test_repeated_node_is_not_less_severe_than_its_own_path",
            )
        )

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _signature(self, payload: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
        return str(payload["status"]), tuple(sorted(self._codes(payload)))

    def _heads(self, payload: Mapping[str, object]) -> dict[str, str]:
        heads = payload["validated_heads"]
        self.assertIsInstance(heads, dict)
        return {str(key): str(value) for key, value in heads.items()}  # type: ignore[attr-defined]

    def _bytes(self, task: str, record_id: str, supersedes: str | None = None, **extra: str) -> bytes:
        payload: dict[str, str] = {"record_id": record_id, "task_id": task}
        if supersedes is not None:
            payload["supersedes"] = supersedes
        payload.update(extra)
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _manifest_bytes(self, names: Sequence[str], task: str = TASK) -> bytes:
        body = {"artifacts": [{"path": name, "task_id": task} for name in names]}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _head_json(self) -> bytes:
        """The record-shaped manifest body named by the verdict."""
        body = {"artifacts": [], "record_id": "M", "task_id": TASK}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _e1(self, graph: dict[str, object]) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E1"]
        self.assertIsInstance(projected, dict)
        return projected

    def _e2(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E2"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _e3(self, graph: dict[str, object], path: str) -> dict[str, object]:
        projected = self._select(graph)["entries"]["E3"][path]
        self.assertIsInstance(projected, dict)
        return projected

    def _e2_paths(self, graph: dict[str, object]) -> set[str]:
        entries = self._select(graph)["entries"]["E2"]
        self.assertIsInstance(entries, dict)
        return set(entries)  # type: ignore[arg-type]

    def _empty(self) -> dict[str, object]:
        return {"completed": [TASK], "manifests": [], "reconciliations": [], "records": []}

    def test_manifest_alone_is_not_an_e1_head(self) -> None:
        """A manifest is not an E1 head, whatever its file name.

        With ``completed`` equal to ``[OCOR-DEV-0099]`` and no records, the
        manifest whose bytes carry ``record_id`` ``M`` does not yield E1
        ``PASS`` and does not validate head ``M``. The outcome is
        ``RECONCILIATION_ABSENT``, the same as the graph without that node.
        The name is not only ``index.json``.
        """
        absent = self._e1(self._empty())
        control = self._signature(absent)
        self.assertEqual(("FAIL", ("RECONCILIATION_ABSENT",)), control, absent)
        self.assertEqual({}, self._heads(absent), absent)
        names = ("index.json", "notes.json", "gate-index.json")
        for name in names:
            path = f"reports/evidence/G0/{name}"
            graph = {
                "completed": [TASK],
                "manifests": [{"path": path, "raw": self._head_json()}],
                "reconciliations": [],
                "records": [],
            }
            with self.subTest(name=name):
                projected = self._e1(graph)
                self.assertEqual(control, self._signature(projected), projected)
                self.assertEqual({}, self._heads(projected), projected)
                self.assertNotIn("M", self._heads(projected).values(), projected)
                self.assertNotIn(path, self._e2_paths(graph), graph)

    def _accepted(self, extra: list[dict[str, object]] | None = None) -> dict[str, object]:
        manifests: list[dict[str, object]] = [
            {"path": self._CONVENTIONAL, "raw": self._manifest_bytes(("m.json",))}
        ]
        if extra is not None:
            manifests.extend(extra)
        return {
            "completed": [TASK],
            "manifests": manifests,
            "reconciliations": [],
            "records": [{"path": self._ACCEPTED, "raw": self._head_json()}],
        }

    def test_record_presentation_remains_the_validated_head(self) -> None:
        """The same JSON as a record stays the head. A listing is not a second head.

        The graph the contract already accepts stays ``PASS`` with head ``M``.
        A manifest of an arbitrary name that lists that record, and the same
        JSON presented again only as a manifest, do not become a second head.
        E1 admits that second manifest with the rule E3 applies to it: the
        conventional manifest does not list it, so the outcome is
        ``MANIFEST_UNLISTED`` alone and no head is validated. Two manifests
        that list each other stay ``PASS`` with head ``M``.
        """
        accepted = self._e1(self._accepted())
        self.assertEqual(("PASS", ()), self._signature(accepted), accepted)
        self.assertEqual({TASK: "M"}, self._heads(accepted), accepted)
        self.assertEqual({self._ACCEPTED}, self._e2_paths(self._accepted()))
        names = ("notes.json", "gate-index.json")
        for name in names:
            path = f"reports/evidence/G0/{name}"
            listing = self._accepted([{"path": path, "raw": self._manifest_bytes(("m.json",))}])
            same = self._accepted([{"path": path, "raw": self._head_json()}])
            for label, graph in (("listing", listing), ("same-json", same)):
                with self.subTest(name=name, body=label):
                    projected = self._e1(graph)
                    self.assertEqual(("FAIL", ("MANIFEST_UNLISTED",)), self._signature(projected), projected)
                    self.assertEqual({}, self._heads(projected), projected)
                    self.assertNotIn(path, self._e2_paths(graph), graph)
                    for requested in (self._CONVENTIONAL, path):
                        admitted = self._e3(graph, requested)
                        self.assertEqual(("FAIL", ("MANIFEST_UNLISTED",)), self._signature(admitted), admitted)
            mutual = {
                "completed": [TASK],
                "manifests": [
                    {"path": self._CONVENTIONAL, "raw": self._manifest_bytes(("m.json", name))},
                    {"path": path, "raw": self._manifest_bytes(("m.json", "MANIFEST.json"))},
                ],
                "reconciliations": [],
                "records": [{"path": self._ACCEPTED, "raw": self._head_json()}],
            }
            with self.subTest(name=name, body="mutual"):
                projected = self._e1(mutual)
                self.assertEqual(("PASS", ()), self._signature(projected), projected)
                self.assertEqual({TASK: "M"}, self._heads(projected), projected)
                self.assertEqual(("PASS", ()), self._signature(self._e3(mutual, self._CONVENTIONAL)))
                self.assertEqual(("PASS", ()), self._signature(self._e3(mutual, path)))

    def _rejected(self, extra: list[dict[str, object]] | None = None) -> dict[str, object]:
        raw = (json.dumps({"note": "x", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8")
        manifests: list[dict[str, object]] = [
            {"path": self._CONVENTIONAL, "raw": self._manifest_bytes(("a.json",))}
        ]
        if extra is not None:
            manifests.extend(extra)
        return {
            "completed": [TASK],
            "manifests": manifests,
            "reconciliations": [],
            "records": [{"path": self._RECORD, "raw": raw}],
        }

    def test_listing_does_not_replace_reconciliation(self) -> None:
        """A record already ``RECONCILIATION_ABSENT`` stays so when a manifest lists it.

        The listing does not become head ``M``. An arbitrary name is covered,
        not only the conventional manifest.
        """
        control = self._e1(self._rejected())
        self.assertIn("RECONCILIATION_ABSENT", self._codes(control), control)
        self.assertNotEqual("PASS", control["status"], control)
        self.assertEqual({}, self._heads(control), control)
        names = ("notes.json", "gate-index.json")
        for name in names:
            path = f"reports/evidence/G0/{name}"
            cases = {
                "listing": self._rejected([{"path": path, "raw": self._manifest_bytes(("a.json",))}]),
                "record-shaped": self._rejected([{"path": path, "raw": self._head_json()}]),
            }
            for label, graph in cases.items():
                with self.subTest(name=name, body=label):
                    projected = self._e1(graph)
                    self.assertIn("RECONCILIATION_ABSENT", self._codes(projected), projected)
                    self.assertNotEqual("PASS", projected["status"], projected)
                    self.assertNotIn("M", self._heads(projected).values(), projected)

    def test_manifest_on_the_reconciliation_path_is_not_the_reconciliation(self) -> None:
        """A node presented only as a manifest is not a reconciliation record.

        OCOR-DEV-REM-0068-E1-MANIFEST-ROLE option 1. The valid record with its
        conventional manifest is ``PASS`` with head ``A``. A manifest presented
        on the exact reconciliation path of that task, readable or not as a
        reconciliation, does not give ``RECONCILIATION_ABSENT``. The same
        bytes presented in the reconciliation collection still do.
        """
        recon = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"
        records: list[dict[str, object]] = [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}]
        listing: dict[str, object] = {"path": self._CONVENTIONAL, "raw": self._manifest_bytes(("a.json",))}
        empty = self._manifest_bytes(())
        graph = {
            "completed": [TASK],
            "manifests": [listing, {"path": recon, "raw": empty}],
            "reconciliations": [],
            "records": records,
        }
        projected = self._e1(graph)
        self.assertEqual(("PASS", ()), self._signature(projected), projected)
        self.assertEqual({TASK: "A"}, self._heads(projected), projected)
        held = self._e2(graph, self._RECORD)
        self.assertEqual(("PASS", ()), self._signature(held), held)
        declared = {
            "completed": [TASK],
            "manifests": [listing],
            "reconciliations": [{"path": recon, "raw": empty}],
            "records": records,
        }
        refused = self._e1(declared)
        self.assertEqual("FAIL", refused["status"], refused)
        self.assertIn("RECONCILIATION_ABSENT", self._codes(refused), refused)

    def _chain(self, manifests: list[dict[str, object]] | None = None) -> dict[str, object]:
        return {
            "completed": [TASK],
            "manifests": [] if manifests is None else manifests,
            "reconciliations": [],
            "records": [
                {"path": self._PRIOR, "raw": self._bytes(TASK, "P")},
                {"path": self._HEAD, "raw": self._bytes(TASK, "A", "P")},
            ],
        }

    def test_chain_without_a_manifest_stays_pass(self) -> None:
        """``P`` then ``A`` is E2 ``PASS`` on the successor. That is the control."""
        projected = self._e2(self._chain(), self._HEAD)
        self.assertEqual(("PASS", ()), self._signature(projected), projected)

    def test_manifest_on_the_chain_does_not_change_e2(self) -> None:
        """E2 drops a manifest before it counts a collision or unreadability.

        The four verdict deviations, on ``a.json`` and on ``p.json``, stay
        ``PASS``. Another evidence path of the same chain, declared only as a
        manifest, does not change E2 either. The path is not only those two.
        """
        control = self._signature(self._e2(self._chain(), self._HEAD))
        cases = {
            "readable-on-head": (self._HEAD, self._manifest_bytes(("a.json",))),
            "readable-on-predecessor": (self._PRIOR, self._manifest_bytes(("p.json",))),
            "truncated-on-head": (self._HEAD, b"{\n"),
            "truncated-on-predecessor": (self._PRIOR, b"{\n"),
            "readable-on-ledger": ("reports/evidence/G0/ledger.json", self._manifest_bytes(("a.json",))),
            "readable-on-roster": ("reports/evidence/G1/roster.json", self._manifest_bytes(("a.json",))),
        }
        for label, (path, raw) in cases.items():
            graph = self._chain([{"path": path, "raw": raw}])
            with self.subTest(label=label):
                projected = self._e2(graph, self._HEAD)
                self.assertEqual(control, self._signature(projected), projected)
                self.assertNotIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    def test_different_record_body_of_the_dependency_stays_ambiguous(self) -> None:
        """A second record presentation of the dependency, with another body, stays a collision."""
        graph = self._chain()
        records = graph["records"]
        self.assertIsInstance(records, list)
        records.append({"path": self._PRIOR, "raw": self._bytes(TASK, "P", note="other")})
        projected = self._e2(graph, self._HEAD)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
        self.assertEqual("FAIL", projected["status"], projected)

    def _admission(
        self,
        extras: list[dict[str, object]],
        *,
        kind: str,
        listing: Sequence[str] = ("a.json",),
    ) -> tuple[str, dict[str, object]]:
        path = "reports/evidence/G0/index.json"
        records: list[dict[str, object]] = [{"path": self._RECORD, "raw": self._bytes(TASK, "A")}]
        manifests: list[dict[str, object]] = [{"path": path, "raw": self._manifest_bytes(listing)}]
        if kind == "record":
            records.extend(extras)
        else:
            manifests.extend(extras)
        graph = {
            "completed": [TASK],
            "manifests": manifests,
            "reconciliations": [],
            "records": records,
        }
        return path, graph

    def test_manifest_that_lists_only_the_record_stays_pass(self) -> None:
        """The manifest that lists only ``a.json`` stays E3 ``PASS``."""
        path, graph = self._admission([], kind="record")
        projected = self._e3(graph, path)
        self.assertEqual(("PASS", ()), self._signature(projected), projected)

    def test_unlisted_presence_does_not_read_the_body(self) -> None:
        """An unlisted file is ``MANIFEST_UNLISTED`` and the body adds no code.

        The raw may be non-bytes or ``b'{\\n'``. The node may be a record or a
        manifest. The name is not only ``extra.json``.
        """
        names = ("extra.json", "stray.json")
        raws = {"not-bytes": "not-bytes", "truncated": b"{\n"}
        for name in names:
            path = f"reports/evidence/G0/{name}"
            for kind in ("record", "manifest"):
                for label, raw in raws.items():
                    _, graph = self._admission([{"path": path, "raw": raw}], kind=kind)
                    with self.subTest(name=name, kind=kind, body=label):
                        projected = self._e3(graph, "reports/evidence/G0/index.json")
                        self.assertEqual(
                            ("FAIL", ("MANIFEST_UNLISTED",)),
                            self._signature(projected),
                            projected,
                        )

    def test_listed_non_bytes_member_is_unreadable_json(self) -> None:
        """A listed member whose raw is not bytes is ``UNREADABLE_JSON``.

        It is not ``MANIFEST_MISSING``. The node may be a record or a manifest.
        The name is not only ``extra.json``.
        """
        names = ("extra.json", "stray.json")
        for name in names:
            path = f"reports/evidence/G0/{name}"
            listing = ("a.json", name)
            for kind in ("record", "manifest"):
                _, graph = self._admission(
                    [{"path": path, "raw": "not-bytes"}],
                    kind=kind,
                    listing=listing,
                )
                with self.subTest(name=name, kind=kind):
                    projected = self._e3(graph, "reports/evidence/G0/index.json")
                    self.assertEqual(("FAIL", ("UNREADABLE_JSON",)), self._signature(projected), projected)
                    self.assertNotIn("MANIFEST_MISSING", self._codes(projected), projected)


class AssignedCycle1ClassTests(unittest.TestCase):
    """RED of assigned cycle 1 under CICLO-REM-0068 (2026-11-30).

    Verdict ``OCOR-DEV-REM-0068-450ea022100f-4``. The production script is the
    subject and is not modified by this commit.
    ``ASSIGNED_CYCLE1_GREEN_EXPECTATIONS_REWRITTEN`` is empty. No test here
    depends on the E1 role of a node presented only as a manifest: that is the
    open request OCOR-DEV-REM-0068-E1-MANIFEST-ROLE, and the fixtures it names
    stay as the cycle-4 RED left them.

    Each test is a generated product or a property, with a positive and a
    negative control. E2 is one projection whatever manifests the graph
    presents: the whole payload is compared, tasks and heads included. E3
    follows a model written here on the standard library: presence comes from
    the node, the body of a listed member is read whatever collection
    presented it, and the body of an unlisted name stays closed. E3 does not
    depend on the completed set. The reconciliation file is present whatever
    its body is. A collision of an ancestor reaches the head at every distance
    inside the task. The conventional manifest is the whole name. The order of
    presentation is not an input. The sixteen cells stay, and the four
    non-bytes cells of the same pairs keep the severity relation.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _OTHER = "OCOR-DEV-0098"
    _HEAD = "reports/evidence/G0/a.json"
    _PRIOR = "reports/evidence/G0/p.json"
    _GRAND = "reports/evidence/G0/g.json"
    _SECOND = "reports/evidence/G0/b.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"
    _REQUESTED = "reports/evidence/G0/index.json"
    _RECON = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"

    def test_e1_manifest_role_rewrites_one_listed_green_expectation(self) -> None:
        """OCOR-DEV-REM-0068-E1-MANIFEST-ROLE option 1 rewrites one green expectation, listed here."""
        self.assertEqual(
            ("Cycle3PrereviewClassTests.test_manifest_on_any_path_does_not_change_e2",),
            E1_MANIFEST_ROLE_GREEN_EXPECTATIONS_REWRITTEN,
        )
        source = Path(__file__).read_text(encoding="utf-8")
        body = source.split("def test_manifest_on_any_path_does_not_change_e2", 1)[1].split(
            "def test_disjoint_homonym_inside_evidence_does_not_change_e2", 1
        )[0]
        self.assertNotIn('self.assertIn("RECONCILIATION_ABSENT"', body)
        self.assertIn('self.assertEqual({TASK: "A"}', body)

    def test_green_expectations_are_not_rewritten(self) -> None:
        """No green expectation is rewritten by this RED."""
        self.assertEqual((), ASSIGNED_CYCLE1_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual((), CYCLE4_NO_GO_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))

    def _codes(self, payload: Mapping[str, object]) -> set[str]:
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        return {str(item["code"]) for item in findings}  # type: ignore[index]

    def _signature(self, payload: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
        return str(payload["status"]), tuple(sorted(self._codes(payload)))

    def _bytes(self, task: str, record_id: str, supersedes: str | None = None, **extra: str) -> bytes:
        payload: dict[str, str] = {"record_id": record_id, "task_id": task}
        if supersedes is not None:
            payload["supersedes"] = supersedes
        payload.update(extra)
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _manifest_bytes(self, names: Sequence[str], task: str = TASK) -> bytes:
        body = {"artifacts": [{"path": name, "task_id": task} for name in names]}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _recon_bytes(self, remaining: str, selected: str, supersedes: Sequence[str] = ()) -> bytes:
        body = {
            "reconciles": {},
            "remaining_head": remaining,
            "selection_proof": {"selected_path": selected},
            "supersedes": list(supersedes),
        }
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    def _graph(
        self,
        records: Sequence[tuple[str, object]],
        manifests: Sequence[tuple[str, object]] = (),
        reconciliations: Sequence[tuple[str, object]] = (),
        completed: object = (TASK,),
    ) -> dict[str, object]:
        graph: dict[str, object] = {
            "manifests": [{"path": path, "raw": raw} for path, raw in manifests],
            "reconciliations": [{"path": path, "raw": raw} for path, raw in reconciliations],
            "records": [{"path": path, "raw": raw} for path, raw in records],
        }
        if completed is not None:
            graph["completed"] = list(completed) if isinstance(completed, tuple) else completed
        return graph

    def _entries(self, graph: dict[str, object]) -> dict[str, object]:
        entries = self._select(graph)["entries"]
        self.assertIsInstance(entries, dict)
        return entries  # type: ignore[return-value]

    # E2: one projection whatever manifests the graph presents.

    def _e2_bases(self) -> dict[str, dict[str, object]]:
        chain: list[tuple[str, object]] = [
            (self._GRAND, self._bytes(TASK, "G")),
            (self._PRIOR, self._bytes(TASK, "P", "G")),
            (self._HEAD, self._bytes(TASK, "A", "P")),
        ]
        return {
            "chain": self._graph(chain),
            "two-tasks": self._graph(
                [*chain, ("reports/evidence/G1/x.json", self._bytes(self._OTHER, "X"))],
                completed=(TASK, self._OTHER),
            ),
            "fork": self._graph(
                [
                    (self._PRIOR, self._bytes(TASK, "P")),
                    (self._HEAD, self._bytes(TASK, "A", "P")),
                    (self._SECOND, self._bytes(TASK, "B", "P")),
                ]
            ),
            "reconciled": self._graph(
                [(self._HEAD, self._bytes(TASK, "A")), (self._SECOND, self._bytes(TASK, "B"))],
                reconciliations=[(self._RECON, self._recon_bytes("A", self._HEAD, ("B",)))],
            ),
            "duplicate-dependency": self._graph([*chain, (self._PRIOR, self._bytes(TASK, "P", "G", note="other"))]),
        }

    def _manifest_presentations(self) -> list[tuple[str, list[tuple[str, object]]]]:
        paths = (
            self._HEAD,
            self._PRIOR,
            self._GRAND,
            "reports/evidence/G0/ledger.json",
            self._CONVENTIONAL,
            "reports/evidence/G1/roster.json",
            self._RECON,
            "reports/local/note.json",
        )
        bodies: dict[str, object] = {
            "listing": self._manifest_bytes(("a.json",)),
            "record-shaped": self._bytes(TASK, "A", "P"),
            "truncated": b"{\n",
            "non-bytes": "not-bytes",
            "empty": b"",
            "array": b"[]",
        }
        cases: list[tuple[str, list[tuple[str, object]]]] = []
        for path, (label, body) in itertools.product(paths, bodies.items()):
            cases.append((f"one/{path}/{label}", [(path, body)]))
        twice = (("listing", "truncated"), ("truncated", "non-bytes"), ("record-shaped", "listing"))
        for path, (first, second) in itertools.product(paths, twice):
            cases.append((f"two/{path}/{first}+{second}", [(path, bodies[first]), (path, bodies[second])]))
        across = (("listing", "listing"), ("truncated", "truncated"), ("non-bytes", "record-shaped"))
        for first, second in across:
            cases.append(
                (f"head-and-predecessor/{first}+{second}", [(self._HEAD, bodies[first]), (self._PRIOR, bodies[second])])
            )
        return cases

    def test_e2_is_one_projection_for_every_manifest_presentation(self) -> None:
        """Adding, changing or repeating a manifest leaves the whole E2 projection unchanged.

        The comparison is the complete payload of every E2 key: status, the
        triples of task, code and entry, and the validated heads. The product
        covers the head, the predecessor, an ancestor, other evidence paths,
        the conventional name, the exact reconciliation path and a path
        outside evidence, with readable, record-shaped, truncated, non-bytes,
        empty and array bodies, alone, twice on one path, and on two paths.
        """
        bases = self._e2_bases()
        positive = self._entries(bases["chain"])["E2"]
        self.assertEqual(("PASS", ()), self._signature(positive[self._HEAD]), positive)  # type: ignore[index]
        reconciled = self._entries(bases["reconciled"])["E2"]
        self.assertEqual(("PASS", ()), self._signature(reconciled[self._HEAD]), reconciled)  # type: ignore[index]
        presentations = self._manifest_presentations()
        self.assertEqual(75, len(presentations))
        seen = 0
        failures: list[str] = []
        for name, base in bases.items():
            control = self._entries(base)["E2"]
            for label, nodes in presentations:
                seen += 1
                graph = {key: list(value) if isinstance(value, list) else value for key, value in base.items()}
                graph["manifests"] = [{"path": path, "raw": raw} for path, raw in nodes]
                projected = self._entries(graph)["E2"]
                if projected != control:
                    failures.append(f"{name}:{label}")
        self.assertEqual(len(bases) * len(presentations), seen)
        self.assertEqual([], failures, failures[:12])
        # Negative control: the same body presented as a record is an input of E2.
        changed = self._graph(
            [
                (self._GRAND, self._bytes(TASK, "G")),
                (self._PRIOR, self._bytes(TASK, "P", "G")),
                (self._HEAD, self._bytes(TASK, "A", "P")),
                (self._PRIOR, b"{\n"),
            ]
        )
        self.assertNotEqual(self._entries(bases["chain"])["E2"], self._entries(changed)["E2"])

    # E3: presence comes from the node, the body of a listed member is read.

    def _e3_model(self, listed: bool, collection: str, labels: Sequence[str]) -> tuple[str, tuple[str, ...]]:
        """Expected E3 signature of the requested manifest. Standard library only.

        ``labels`` are the body classes of the presentations of one name, none
        when the name is absent. ``valid`` and ``listing`` are the readable
        ones for a record or a reconciliation node. A node of the manifest
        collection is read as a manifest, so only ``listing`` is readable
        there: a record-shaped body is not a manifest document. A listed
        member presented twice is a collision of that member,
        except when every presentation is a reconciliation: that collision is
        not an input of E3 and leaves no readable survivor.
        """
        codes: set[str] = set()
        readable = {"listing"} if collection == "manifests" else {"valid", "listing"}
        if listed:
            if not labels:
                codes.add("MANIFEST_MISSING")
            else:
                if len(labels) > 1 or any(label not in readable for label in labels):
                    codes.add("UNREADABLE_JSON")
                if len(labels) > 1 and collection != "reconciliations":
                    codes.add("AMBIGUOUS_IDENTITY")
        elif labels:
            codes.add("MANIFEST_UNLISTED")
        return ("FAIL" if codes else "PASS"), tuple(sorted(codes))

    def test_e3_presence_and_member_reading_match_the_model(self) -> None:
        """The product of collection, name, listing, body and repetition against the model.

        A listed name that no node presents is ``MANIFEST_MISSING``. A listed
        member whose body cannot be read is ``UNREADABLE_JSON`` and never
        ``MANIFEST_MISSING``, whatever collection presented it and whatever its
        name is, the conventional manifest name included. An unlisted JSON
        name is ``MANIFEST_UNLISTED`` alone: neither its body nor a second
        presentation adds a code. Names that are not JSON are outside this
        product: the explicit graph has no collection for a file that is not
        a record, a manifest or a reconciliation.
        """
        bodies: dict[str, object] = {
            "valid": self._bytes(TASK, "E"),
            "listing": self._manifest_bytes(("a.json",)),
            "truncated": b"{\n",
            "empty": b"",
            "non-utf8": b"\xff\xfe",
            "array": b"[]",
            "depth-12": document_at_depth(12),
            "non-bytes": "not-bytes",
        }
        names = ("extra.json", "MANIFEST.json", "second.reconciliation.json")
        collections = ("records", "manifests", "reconciliations")
        seen = 0
        failures: list[str] = []
        for collection, name, listed, label, repeat in itertools.product(
            collections, names, (True, False), bodies, (False, True)
        ):
            seen += 1
            path = f"reports/evidence/G0/{name}"
            listing = ("a.json", name) if listed else ("a.json",)
            graph = self._graph(
                [(self._HEAD, self._bytes(TASK, "A"))],
                manifests=[(self._REQUESTED, self._manifest_bytes(listing))],
            )
            labels = [label, "truncated"] if repeat else [label]
            nodes = graph[collection]
            self.assertIsInstance(nodes, list)
            for item in labels:
                nodes.append({"path": path, "raw": bodies[item]})  # type: ignore[attr-defined]
            expected = self._e3_model(listed, collection, labels)
            projected = self._entries(graph)["E3"][self._REQUESTED]  # type: ignore[index]
            if self._signature(projected) != expected:
                failures.append(f"{collection}/{name}/listed={listed}/{label}/repeat={repeat}: {self._signature(projected)} != {expected}")
        self.assertEqual(len(collections) * len(names) * 2 * len(bodies) * 2, seen)
        self.assertEqual([], failures, failures[:12])
        # Controls: the name really absent, and the manifest with no extra name.
        for name in names:
            with self.subTest(absent=name):
                graph = self._graph(
                    [(self._HEAD, self._bytes(TASK, "A"))],
                    manifests=[(self._REQUESTED, self._manifest_bytes(("a.json", name)))],
                )
                projected = self._entries(graph)["E3"][self._REQUESTED]  # type: ignore[index]
                self.assertEqual(("FAIL", ("MANIFEST_MISSING",)), self._signature(projected), projected)
        plain = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[(self._REQUESTED, self._manifest_bytes(("a.json",)))],
        )
        projected = self._entries(plain)["E3"][self._REQUESTED]  # type: ignore[index]
        self.assertEqual(("PASS", ()), self._signature(projected), projected)

    def test_e3_does_not_depend_on_the_completed_set(self) -> None:
        """E3 does not read the state: every completed set gives the same E3 payload.

        The comparison is the complete payload, task names included. An
        unreadable member that names no task is ``UNSCOPED`` whatever the
        completed set says.
        """
        head = (self._HEAD, self._bytes(TASK, "A"))
        graphs: dict[str, tuple[list[tuple[str, object]], list[tuple[str, object]], list[tuple[str, object]]]] = {
            "pass": ([head], [(self._REQUESTED, self._manifest_bytes(("a.json",)))], []),
            "unreadable-member-alone": (
                [("reports/evidence/G0/m.json", b"{\n")],
                [(self._REQUESTED, self._manifest_bytes(("m.json",)))],
                [],
            ),
            "unreadable-member-beside-a-record": (
                [head, ("reports/evidence/G0/m.json", b"{\n")],
                [(self._REQUESTED, self._manifest_bytes(("a.json", "m.json")))],
                [],
            ),
            "unlisted": (
                [head, ("reports/evidence/G0/extra.json", self._bytes(TASK, "E"))],
                [(self._REQUESTED, self._manifest_bytes(("a.json",)))],
                [],
            ),
            "missing": ([head], [(self._REQUESTED, self._manifest_bytes(("a.json", "gone.json")))], []),
            "member-collision": (
                [head, (self._HEAD, self._bytes(TASK, "A", note="other"))],
                [(self._REQUESTED, self._manifest_bytes(("a.json",)))],
                [],
            ),
            "reconciliation-collision": (
                [head, (self._RECON, self._bytes(TASK, "B"))],
                [(self._REQUESTED, self._manifest_bytes(("a.json",)))],
                [(self._RECON, self._recon_bytes("A", self._HEAD))],
            ),
            "unreadable-manifest": ([head], [(self._REQUESTED, b"{\n")], []),
        }
        completed_sets: tuple[object, ...] = (
            (TASK,),
            (),
            (TASK, self._OTHER),
            (self._OTHER,),
            {},
            "not-a-list",
            None,
        )
        seen = 0
        for label, (records, manifests, reconciliations) in graphs.items():
            control = self._entries(self._graph(records, manifests, reconciliations))["E3"]
            for completed in completed_sets:
                seen += 1
                with self.subTest(graph=label, completed=repr(completed)):
                    projected = self._entries(self._graph(records, manifests, reconciliations, completed))["E3"]
                    self.assertEqual(control, projected)
        self.assertEqual(len(graphs) * len(completed_sets), seen)
        alone = self._entries(self._graph(*graphs["unreadable-member-alone"]))["E3"][self._REQUESTED]  # type: ignore[index]
        self.assertEqual(
            [{"code": "UNREADABLE_JSON", "entry": "E3", "task_id": "UNSCOPED"}],
            alone["findings"],  # type: ignore[index]
            alone,
        )

    def test_reconciliation_file_presence_does_not_depend_on_the_body(self) -> None:
        """A reconciliation file that is present and cannot be read is class 12.

        The file may be presented in the record collection or in the
        reconciliation collection. A raw that is not bytes does not make it
        absent. Absent, the valid record stays ``PASS``.
        """
        records: list[tuple[str, object]] = [(self._HEAD, self._bytes(TASK, "A"))]
        manifests: list[tuple[str, object]] = [(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))]
        absent = self._entries(self._graph(records, manifests))
        self.assertEqual(("PASS", ()), self._signature(absent["E1"]), absent["E1"])  # type: ignore[arg-type]
        self.assertEqual(("PASS", ()), self._signature(absent["E2"][self._HEAD]), absent["E2"])  # type: ignore[index]
        valid = self._recon_bytes("A", self._HEAD)
        bodies: dict[str, object] = {"non-bytes": "not-bytes", "truncated": b"{\n", "empty": b"", "array": b"[]"}
        seen = 0
        for collection, (label, body) in itertools.product(("records", "reconciliations"), bodies.items()):
            seen += 1
            with self.subTest(collection=collection, body=label):
                if collection == "records":
                    graph = self._graph([*records, (self._RECON, body)], manifests)
                    control = self._graph([*records, (self._RECON, valid)], manifests)
                else:
                    graph = self._graph(records, manifests, [(self._RECON, body)])
                    control = self._graph(records, manifests, [(self._RECON, valid)])
                accepted = self._entries(control)
                self.assertEqual(("PASS", ()), self._signature(accepted["E1"]), accepted["E1"])  # type: ignore[arg-type]
                self.assertEqual(("PASS", ()), self._signature(accepted["E2"][self._HEAD]), accepted["E2"])  # type: ignore[index]
                projected = self._entries(graph)
                self.assertEqual("FAIL", projected["E1"]["status"], projected["E1"])  # type: ignore[index]
                self.assertIn("RECONCILIATION_ABSENT", self._codes(projected["E1"]), projected["E1"])  # type: ignore[arg-type]
                held = projected["E2"][self._HEAD]  # type: ignore[index]
                self.assertEqual("FAIL", held["status"], held)
                self.assertIn("RECONCILIATION_ABSENT", self._codes(held), held)
        self.assertEqual(2 * len(bodies), seen)

    # E2: a collision of an ancestor reaches the head at every distance.

    def _long_chain(self, length: int, second: object | None) -> tuple[str, dict[str, object]]:
        records: list[tuple[str, object]] = []
        previous: str | None = None
        for index in range(length + 1):
            identity = f"R{index}"
            records.append((f"reports/evidence/G0/r{index}.json", self._bytes(TASK, identity, previous)))
            previous = identity
        if second is not None:
            records.append(("reports/evidence/G0/r0.json", second))
        return f"reports/evidence/G0/r{length}.json", self._graph(records)

    def test_ancestor_collision_reaches_the_head_at_every_distance(self) -> None:
        """A different body of an ancestor is a collision of the head, near or far.

        The distance is the number of arcs between the head and the ancestor.
        Identical copies of that ancestor stay one identity at every distance,
        and the chain without a second body stays ``PASS``.
        """
        distances = (1, 2, 8, 15, 16, 17, 18, 24, 40)
        for distance in distances:
            with self.subTest(distance=distance):
                head, plain = self._long_chain(distance, None)
                control = self._entries(plain)["E2"][head]  # type: ignore[index]
                self.assertEqual(("PASS", ()), self._signature(control), control)
                _, copies = self._long_chain(distance, self._bytes(TASK, "R0"))
                held = self._entries(copies)["E2"][head]  # type: ignore[index]
                self.assertEqual(("PASS", ()), self._signature(held), held)
                _, other = self._long_chain(distance, self._bytes(TASK, "R0", note="other"))
                projected = self._entries(other)["E2"][head]  # type: ignore[index]
                self.assertEqual("FAIL", projected["status"], projected)
                self.assertIn("AMBIGUOUS_IDENTITY", self._codes(projected), projected)
                self.assertNotIn("UNREADABLE_JSON", self._codes(projected), projected)

    # The conventional manifest is the whole name.

    def test_longer_name_is_not_the_conventional_manifest(self) -> None:
        """A record whose name only ends with ``MANIFEST.json`` is a record, not a manifest.

        The CLI and the pure entry agree. The record is listed, supersedes the
        first one and is the validated head. The exact name in another
        directory stays a manifest: a record body there is unreadable.
        """
        for name in ("OLD-MANIFEST.json", "XMANIFEST.json"):
            first = Record(_path("a.json"), literal=_document(TASK, f"{TASK}-A"))
            second = Record(_path(name), literal=_document(TASK, f"{TASK}-B", f"{TASK}-A"))
            manifest = _manifest_for(("a.json", name))
            world = _world((first, second), manifest=manifest)
            with self.subTest(name=name, entry="E1"):
                produced = _production(world, "E1")
                self.assertEqual("PASS", produced.status, produced)
                self.assertEqual(((TASK, f"{TASK}-B"),), produced.validated_heads, produced)
            with self.subTest(name=name, entry="E2"):
                produced = _production(world, "E2", _path(name))
                self.assertEqual("PASS", produced.status, produced)
            with self.subTest(name=name, entry="pure"):
                entries = self._entries(ClosureOption1Tests._graph(self, world))  # type: ignore[arg-type]
                self.assertEqual(("PASS", ()), self._signature(entries["E1"]), entries["E1"])  # type: ignore[arg-type]
                self.assertEqual({TASK: f"{TASK}-B"}, entries["E1"]["validated_heads"])  # type: ignore[index]
                self.assertEqual(("PASS", ()), self._signature(entries["E2"][_path(name)]), entries["E2"])  # type: ignore[index]
        # Negative control: the exact name is a manifest wherever it sits under evidence.
        stray = Record("reports/evidence/G1/MANIFEST.json", literal=_document(TASK, f"{TASK}-C"))
        base = Record(_path("a.json"), literal=_document(TASK, f"{TASK}-A"))
        world = _world((base, stray), manifest=_manifest_for(("a.json",)))
        produced = _production(world, "E1")
        self.assertEqual("FAIL", produced.status, produced)
        self.assertIn("UNREADABLE_JSON", {item.code for item in produced.findings}, produced)

    # One rule for the scan and for the explicit graph.

    def _tree_payloads(self, files: Mapping[str, bytes], records: Sequence[str], manifest: str) -> dict[str, object]:
        """CLI payloads of one tree: E1, E2 of each named record, and E3 of one manifest.

        The tree is committed once. E2 reads that commit.
        """
        state = (json.dumps({"completed_evidence_tasks": [TASK]}, indent=2, sort_keys=True) + "\n").encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root / "reports" / "development" / "EXECUTION_STATE.json", state)
            for path, raw in files.items():
                _write(root / path, raw)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            def run(args: list[str]) -> dict[str, object]:
                completed = _run(root, ["--root", str(root), *args])
                self.assertNotIn("Traceback", completed.stderr)
                payload = json.loads(completed.stdout)
                self.assertIsInstance(payload, dict)
                return {key: payload[key] for key in ("findings", "status", "validated_heads")}

            return {
                "E1": run([]),
                "E2": {path: run(["--execution-commit", commit, "--record", path]) for path in records},
                "E3": run(["--manifest", manifest]),
            }

    def test_cli_and_pure_entry_agree_on_representable_trees(self) -> None:
        """The scan and the explicit graph read one tree with one rule.

        The graph presents every file of the tree once, in the record
        collection. The pure E1 and every pure E2 equal the CLI payload:
        status, triples and heads. For E3 the requested manifest moves to the
        manifest collection. The trees add, one at a time, a file the scan
        does not read as a record: a JSON under an excluded part, a log, a
        text file, the reconciliation suffix under an excluded part, the
        conventional name in another directory holding a record body, a
        truncated record, the reconciliation file, and a path outside the
        evidence directory.
        """
        manifest = self._CONVENTIONAL
        other_head = self._bytes(TASK, "Z")
        recon = self._recon_bytes("A", self._HEAD)
        additions: dict[str, tuple[dict[str, bytes], tuple[str, ...]]] = {
            "none": ({}, ("a.json",)),
            "excluded-blockers": ({"reports/evidence/G0/blockers/z.json": other_head}, ("a.json",)),
            "excluded-local-gates": ({"reports/evidence/G0/local-gates/z.json": other_head}, ("a.json",)),
            "suffix-under-excluded": (
                {"reports/evidence/G0/blockers/second.reconciliation.json": other_head},
                ("a.json",),
            ),
            "listed-log": ({"reports/evidence/G0/a.log": b"plain text\n"}, ("a.json", "a.log")),
            "unlisted-log": ({"reports/evidence/G0/a.log": b"plain text\n"}, ("a.json",)),
            "unlisted-text": ({"reports/evidence/G0/notes.txt": b"note\n"}, ("a.json",)),
            "conventional-name-elsewhere": ({"reports/evidence/G1/MANIFEST.json": other_head}, ("a.json",)),
            "listed-truncated": ({"reports/evidence/G0/b.json": b"{\n"}, ("a.json", "b.json")),
            "unlisted-truncated": ({"reports/evidence/G0/b.json": b"{\n"}, ("a.json",)),
            "second-head": ({"reports/evidence/G0/b.json": other_head}, ("a.json", "b.json")),
            "reconciliation-file": ({self._RECON: recon}, ("a.json",)),
            "truncated-reconciliation-file": ({self._RECON: b"{\n"}, ("a.json",)),
            "outside-evidence": ({"reports/evidence-archive/x.json": other_head}, ("a.json",)),
        }
        seen = 0
        for label, (extra, listing) in additions.items():
            files: dict[str, bytes] = {
                self._HEAD: self._bytes(TASK, "A"),
                manifest: self._manifest_bytes(listing),
                **extra,
            }
            named = [path for path in files if path != manifest]
            cli = self._tree_payloads(files, named, manifest)
            whole = self._entries(self._graph([(path, raw) for path, raw in files.items()]))
            with self.subTest(tree=label, entry="E1"):
                seen += 1
                self.assertEqual(cli["E1"], whole["E1"])
            for path in named:
                with self.subTest(tree=label, entry="E2", record=path):
                    seen += 1
                    self.assertEqual(cli["E2"][path], whole["E2"][path])  # type: ignore[index]
            requested = self._entries(
                self._graph(
                    [(path, raw) for path, raw in files.items() if path != manifest],
                    manifests=[(manifest, files[manifest])],
                )
            )
            with self.subTest(tree=label, entry="E3"):
                seen += 1
                self.assertEqual(cli["E3"], requested["E3"][manifest])  # type: ignore[index]
            with self.subTest(tree=label, entry="E1-with-declared-manifest"):
                seen += 1
                self.assertEqual(cli["E1"], requested["E1"])
        self.assertEqual(sum(3 + len(extra) + 1 for extra, _listing in additions.values()), seen)

    # The order of presentation is not an input.

    def _order_graphs(self) -> dict[str, dict[str, object]]:
        listing_both = self._manifest_bytes(("a.json", "b.json"))
        return {
            "two-tasks-on-one-path": self._graph(
                [
                    (self._SECOND, self._bytes(TASK, "B1")),
                    (self._SECOND, self._bytes(self._OTHER, "X")),
                    (self._HEAD, self._bytes(TASK, "A", "B1")),
                    ("reports/evidence/G1/y.json", self._bytes(self._OTHER, "Y")),
                ],
                manifests=[
                    (self._CONVENTIONAL, listing_both),
                    ("reports/evidence/G1/MANIFEST.json", self._manifest_bytes(("y.json",), self._OTHER)),
                ],
                completed=(TASK, self._OTHER),
            ),
            "conventional-name-in-records": self._graph(
                [
                    (self._CONVENTIONAL, self._manifest_bytes(("a.json",))),
                    (self._CONVENTIONAL, self._bytes(TASK, "M")),
                    (self._HEAD, self._bytes(TASK, "A")),
                ]
            ),
            "outside-evidence": self._graph(
                [
                    ("reports/local/n.json", self._bytes(TASK, "N")),
                    ("reports/local/n.json", self._bytes(self._OTHER, "N")),
                    ("reports/local/n.json", "not-bytes"),
                    (self._HEAD, self._bytes(TASK, "A")),
                ],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
                completed=(TASK, self._OTHER),
            ),
            "reconciliation-path-in-records": self._graph(
                [
                    (self._RECON, self._recon_bytes("A", self._HEAD, ("B",))),
                    (self._RECON, self._recon_bytes("B", self._SECOND, ("A",))),
                    (self._HEAD, self._bytes(TASK, "A")),
                    (self._SECOND, self._bytes(TASK, "B")),
                ],
                manifests=[(self._CONVENTIONAL, listing_both)],
            ),
            "bodies-of-one-record": self._graph(
                [
                    (self._SECOND, self._bytes(TASK, "B")),
                    (self._SECOND, "not-bytes"),
                    (self._SECOND, b"{\n"),
                    (self._HEAD, self._bytes(TASK, "A", "B")),
                ],
                manifests=[(self._CONVENTIONAL, listing_both), (self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
            ),
            "two-reconciliations": self._graph(
                [(self._HEAD, self._bytes(TASK, "A")), (self._SECOND, self._bytes(TASK, "B"))],
                manifests=[(self._CONVENTIONAL, listing_both)],
                reconciliations=[
                    (self._RECON, self._recon_bytes("A", self._HEAD, ("B",))),
                    (self._RECON, b"{\n"),
                ],
            ),
        }

    def test_order_of_presentation_is_not_an_input(self) -> None:
        """Every permutation of the nodes of each collection gives the same decision.

        The graphs repeat a path with different bodies, tasks and collections.
        The comparison is the whole decision: E1, every E2 key and every E3 key.
        """
        seen = 0
        for label, graph in self._order_graphs().items():
            control = self._entries(graph)
            records = graph["records"]
            manifests = graph["manifests"]
            reconciliations = graph["reconciliations"]
            self.assertIsInstance(records, list)
            self.assertIsInstance(manifests, list)
            self.assertIsInstance(reconciliations, list)
            failures: list[str] = []
            for first, second, third in itertools.product(
                itertools.permutations(records),  # type: ignore[arg-type]
                itertools.permutations(manifests),  # type: ignore[arg-type]
                itertools.permutations(reconciliations),  # type: ignore[arg-type]
            ):
                seen += 1
                permuted = dict(graph)
                permuted["records"] = list(first)
                permuted["manifests"] = list(second)
                permuted["reconciliations"] = list(third)
                if self._entries(permuted) != control:
                    failures.append(
                        "/".join(str(records.index(item)) for item in first)  # type: ignore[attr-defined]
                    )
            with self.subTest(graph=label):
                self.assertEqual([], failures[:6], label)
        self.assertEqual(24 * 2 + 6 + 24 + 24 * 1 + 24 * 2 + 2 * 2, seen)

    # The sixteen cells stay; the non-bytes cells of the same pairs keep the relation.

    def test_non_bytes_cells_keep_the_severity_relation(self) -> None:
        """Presence kept on the separated graph does not make the repeated node weaker.

        For the pairs reconciliation/record and reconciliation/manifest with a
        second body that is not bytes, the separated graph presents an
        unlisted name in the manifest directory: E3 is ``MANIFEST_UNLISTED``.
        The graph that repeats the node on the reconciliation path is not
        ``PASS`` on E3 either. Both orders are covered.
        """
        helper = Repair1PrereviewTests
        manifest_path = "reports/evidence/G0/MANIFEST.json"
        seen = 0
        for second in ("record", "manifest"):
            for order in ("second-last", "second-first"):
                seen += 1
                shared = helper._shared_path(self, "reconciliation", second)  # type: ignore[arg-type]
                own = helper._own_path(self, second)  # type: ignore[arg-type]
                collision = helper._baseline_graph(self)  # type: ignore[arg-type]
                separated = helper._baseline_graph(self)  # type: ignore[arg-type]
                pair = [
                    ("reconciliation", shared, helper._bytes(self, "reconciliation", "valid")),  # type: ignore[arg-type]
                    (second, shared, "not-bytes"),
                ]
                apart = [
                    ("reconciliation", shared, helper._bytes(self, "reconciliation", "valid")),  # type: ignore[arg-type]
                    (second, own, "not-bytes"),
                ]
                if order == "second-first":
                    pair.reverse()
                    apart.reverse()
                for kind, path, raw in pair:
                    helper._place(self, collision, kind, path, raw)  # type: ignore[arg-type]
                for kind, path, raw in apart:
                    helper._place(self, separated, kind, path, raw)  # type: ignore[arg-type]
                with self.subTest(second=second, order=order):
                    alone = self._entries(separated)["E3"][manifest_path]  # type: ignore[index]
                    self.assertIn("MANIFEST_UNLISTED", self._codes(alone), alone)
                    self.assertEqual("FAIL", alone["status"], alone)
                    repeated = self._entries(collision)["E3"][manifest_path]  # type: ignore[index]
                    self.assertEqual("FAIL", repeated["status"], repeated)
        self.assertEqual(4, seen)


    # Mutation probes of the projections, and two characterisations.

    def _load_script(self, script: Path, name: str):  # type: ignore[no-untyped-def]
        import importlib.util

        spec = importlib.util.spec_from_file_location(name, script)
        if spec is None or spec.loader is None:
            self.fail(f"cannot load {script}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(name, None)
            raise
        return module

    def _probes(self) -> dict[str, tuple[str, str, object]]:
        """Each entry is one rule of the projections: the text removed, its replacement, the property."""
        head_chain = self._graph(
            [(self._PRIOR, self._bytes(TASK, "P")), (self._HEAD, self._bytes(TASK, "A", "P"))],
            manifests=[(self._HEAD, b"{\n")],
        )
        alone = self._graph([], manifests=[(self._REQUESTED, (json.dumps({"artifacts": [], "record_id": "M", "task_id": TASK}, sort_keys=True) + "\n").encode("utf-8"))])
        unlisted = self._graph(
            [(self._HEAD, self._bytes(TASK, "A")), ("reports/evidence/G0/extra.json", "not-bytes")],
            manifests=[(self._REQUESTED, self._manifest_bytes(("a.json",)))],
        )
        member = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[(self._REQUESTED, self._manifest_bytes(("a.json", "nested.json")))],
            reconciliations=[("reports/evidence/G0/nested.json", b"{\n")],
        )
        far_head, far = self._long_chain(17, self._bytes(TASK, "R0", note="other"))
        listed = self._graph(
            [(self._HEAD, self._bytes(TASK, "A")), ("reports/evidence/G0/extra.json", "not-bytes")],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json", "extra.json")))],
        )
        order = self._order_graphs()["two-tasks-on-one-path"]
        reverse = dict(order)
        reverse["records"] = list(reversed(order["records"]))  # type: ignore[call-overload]

        def e2_ignores_a_manifest(select) -> bool:  # type: ignore[no-untyped-def]
            projected = select(head_chain)["entries"]["E2"][self._HEAD]
            return (projected["status"], projected["findings"]) == ("PASS", [])

        def manifest_is_not_a_head(select) -> bool:  # type: ignore[no-untyped-def]
            projected = select(alone)["entries"]["E1"]
            return projected["status"] == "FAIL" and projected["validated_heads"] == {}

        def presence_is_not_the_body(select) -> bool:  # type: ignore[no-untyped-def]
            projected = select(unlisted)["entries"]["E3"][self._REQUESTED]
            return [item["code"] for item in projected["findings"]] == ["MANIFEST_UNLISTED"]

        def member_is_read_in_any_collection(select) -> bool:  # type: ignore[no-untyped-def]
            projected = select(member)["entries"]["E3"][self._REQUESTED]
            return "UNREADABLE_JSON" in {item["code"] for item in projected["findings"]}

        def far_ancestor_reaches_the_head(select) -> bool:  # type: ignore[no-untyped-def]
            projected = select(far)["entries"]["E2"][far_head]
            return "AMBIGUOUS_IDENTITY" in {item["code"] for item in projected["findings"]}

        def e1_presence_is_not_the_body(select) -> bool:  # type: ignore[no-untyped-def]
            codes = {item["code"] for item in select(listed)["entries"]["E1"]["findings"]}
            return "UNREADABLE_JSON" in codes and "MANIFEST_MISSING" not in codes

        def order_is_not_an_input(select) -> bool:  # type: ignore[no-untyped-def]
            return bool(select(order) == select(reverse))

        return {
            "e2-admits-a-manifest": (
                '    admitted = [node for node in nodes if node.role != "manifest"]\n',
                "    admitted = list(nodes)\n",
                e2_ignores_a_manifest,
            ),
            "manifest-read-as-a-record": (
                '        elif node.role == "manifest":\n            continue\n        elif node.path != named and not _record_name(node.path):\n',
                "        elif node.path != named and not _record_name(node.path):\n",
                manifest_is_not_a_head,
            ),
            "e3-presence-from-the-body": (
                "        names = {node.path for node in nodes if node.path == path or _path_parent(node.path) == directory}\n",
                "        names = {\n"
                "            node.path\n"
                "            for node in nodes\n"
                "            if node.body is not None and (node.path == path or _path_parent(node.path) == directory)\n"
                "        }\n",
                presence_is_not_the_body,
            ),
            "member-read-only-from-records": (
                '        elif members:\n            if not node.path.endswith(".json") or _skip_excluded(node.path):\n',
                '        elif members:\n            if node.role != "record" or not node.path.endswith(".json") or _skip_excluded(node.path):\n',
                member_is_read_in_any_collection,
            ),
            "ancestor-walk-capped": (
                "            visited.add(target)\n",
                "            visited.add(target)\n            if len(visited) > 16:\n                break\n",
                far_ancestor_reaches_the_head,
            ),
            "e1-presence-from-the-body": (
                "    names = {node.path for node in nodes}\n",
                "    names = {node.path for node in nodes if node.body is not None}\n",
                e1_presence_is_not_the_body,
            ),
            "first-presented-body-wins": (
                "    records.sort(key=lambda record: (record.path, record.unreadable, record.raw))\n    return records\n",
                "    return records\n",
                order_is_not_an_input,
            ),
        }

    def test_mutations_of_the_projections_are_detected(self) -> None:
        """Removing one rule of the projections breaks the property that rule gives.

        Each mutation is one replacement in the source of the production
        script. The property holds on the script and fails on the mutated
        copy. The replaced text must exist exactly once.
        """
        source = SCRIPT.read_text(encoding="utf-8")
        subject = self._module()
        seen = 0
        for name, (removed, replacement, holds) in self._probes().items():
            seen += 1
            with self.subTest(mutation=name):
                self.assertEqual(1, source.count(removed), name)
                self.assertTrue(holds(subject.select_graph), name)  # type: ignore[operator]
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(source.replace(removed, replacement), encoding="utf-8")
                    label = "validate_current_evidence_head_mutation_" + name.replace("-", "_")
                    mutated = self._load_script(script, label)
                    try:
                        self.assertFalse(holds(mutated.select_graph), name)  # type: ignore[operator]
                    finally:
                        sys.modules.pop(label, None)
        self.assertEqual(7, seen)

    def test_identical_predecessor_is_one_identity_for_the_successor(self) -> None:
        """Two identical copies of the predecessor: the two focuses are asserted apart.

        With the focus on the successor the copies are one identity and E2 is
        ``PASS``. With the focus on the predecessor the collision stays on
        that path: ``AMBIGUOUS_IDENTITY``, and no ``UNREADABLE_JSON``.
        """
        graph = self._graph(
            [
                (self._PRIOR, self._bytes(TASK, "P")),
                (self._PRIOR, self._bytes(TASK, "P")),
                (self._HEAD, self._bytes(TASK, "A", "P")),
            ]
        )
        entries = self._entries(graph)["E2"]
        successor = entries[self._HEAD]  # type: ignore[index]
        self.assertEqual(("PASS", ()), self._signature(successor), successor)
        self.assertEqual({TASK: "A"}, successor["validated_heads"], successor)
        predecessor = entries[self._PRIOR]  # type: ignore[index]
        self.assertEqual("FAIL", predecessor["status"], predecessor)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(predecessor), predecessor)
        self.assertNotIn("UNREADABLE_JSON", self._codes(predecessor), predecessor)

    def test_foreign_nodes_are_not_inputs_of_e2_or_e3(self) -> None:
        """Nodes of another gate, a nested directory, an excluded part or another task change nothing.

        The E3 payload of the manifest and the E2 payload of the two records
        of the chain stay the same for every foreign node, alone or twice on
        one path, in each collection.
        """
        other = self._OTHER

        def base() -> dict[str, object]:
            return self._graph(
                [(self._PRIOR, self._bytes(TASK, "P")), (self._HEAD, self._bytes(TASK, "A", "P"))],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json", "p.json")))],
                completed=(TASK, other),
            )

        control = self._entries(base())
        paths = (
            "reports/evidence/G1/y.json",
            "reports/evidence/G0/sub/n.json",
            "reports/evidence/G0/blockers/z.json",
            "reports/local/n.json",
            "reports/evidence-archive/x.json",
            "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0098.json",
            "reports/assurance/other/OCOR-DEV-0099.json",
        )
        bodies: dict[str, object] = {
            "other-record": self._bytes(other, "Y"),
            "other-record-again": self._bytes(other, "Y", note="2"),
            "truncated": b"{\n",
            "non-bytes": "not-bytes",
            "listing": self._manifest_bytes(("y.json",), other),
        }
        seconds: tuple[str | None, ...] = (None, *bodies)
        seen = 0
        failures: list[str] = []
        for path, collection, first, second in itertools.product(
            paths, ("records", "manifests", "reconciliations"), bodies, seconds
        ):
            seen += 1
            graph = base()
            nodes = graph[collection]
            self.assertIsInstance(nodes, list)
            nodes.append({"path": path, "raw": bodies[first]})  # type: ignore[attr-defined]
            if second is not None:
                nodes.append({"path": path, "raw": bodies[second]})  # type: ignore[attr-defined]
            entries = self._entries(graph)
            same = entries["E3"][self._CONVENTIONAL] == control["E3"][self._CONVENTIONAL]  # type: ignore[index]
            for record in (self._HEAD, self._PRIOR):
                same = same and entries["E2"][record] == control["E2"][record]  # type: ignore[index]
            if not same:
                failures.append(f"{path}/{collection}/{first}/{second}")
        self.assertEqual(len(paths) * 3 * len(bodies) * len(seconds), seen)
        self.assertEqual([], failures, failures[:12])


class AssignedCycle1PrereviewTests(unittest.TestCase):
    """RED for preventive review ``OCOR-DEV-REM-0068-8671263facba-pre`` of assigned cycle 1.

    The review returned twelve blocking findings on HEAD
    ``8671263facbacb592fabc8f461ffc1d7b298dbcb``. This class closes by class
    the ones that do not depend on a reading of the norm. The production
    script is the subject and is not modified by this commit.
    ``ASSIGNED_CYCLE1_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN`` is empty: no
    green expectation of an earlier cycle changes. Three cells of
    ``AssignedCycle1ClassTests.test_e3_presence_and_member_reading_match_the_model``
    and three mutation probes, written in this cycle, follow the declared role
    of a listed member and the new text of the script.

    The code E1 gives to an unlisted JSON name whose body is unreadable is the
    open request OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE. No test of this
    class depends on it: the generated graphs keep every unreadable body
    either listed or out of the product.

    Each test is a generated product or a comparison with the reference
    selector, with a positive and a negative control.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _codes = AssignedCycle1ClassTests._codes
    _signature = AssignedCycle1ClassTests._signature
    _bytes = AssignedCycle1ClassTests._bytes
    _manifest_bytes = AssignedCycle1ClassTests._manifest_bytes
    _graph = AssignedCycle1ClassTests._graph
    _entries = AssignedCycle1ClassTests._entries
    _long_chain = AssignedCycle1ClassTests._long_chain
    _load_script = AssignedCycle1ClassTests._load_script
    _OTHER = "OCOR-DEV-0098"
    _G0 = "reports/evidence/G0"
    _HEAD = "reports/evidence/G0/a.json"
    _PRIOR = "reports/evidence/G0/p.json"
    _GRAND = "reports/evidence/G0/g.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"
    _RECON_DIR = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation"
    _RECON = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"

    def test_no_green_expectation_of_an_earlier_cycle_is_rewritten(self) -> None:
        """The constants of this RED, and the open request, are named before the production edit."""
        self.assertEqual((), ASSIGNED_CYCLE1_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual(
            ("AssignedCycle1ClassTests.test_e3_presence_and_member_reading_match_the_model",),
            ASSIGNED_CYCLE1_PREREVIEW_OWN_CYCLE_EXPECTATIONS_TIGHTENED,
        )
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))

    def _doc(self, record_id: str | None, task: str | None = TASK, **extra: object) -> bytes:
        payload: dict[str, object] = {}
        if record_id is not None:
            payload["record_id"] = record_id
        if task is not None:
            payload["task_id"] = task
        payload.update(extra)
        return (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")

    def _recon_doc(
        self,
        remaining: str,
        selected: str | None,
        supersedes: Sequence[str] = (),
        reconciles: Mapping[str, str] | None = None,
    ) -> bytes:
        body: dict[str, object] = {
            "reconciles": dict(reconciles or {}),
            "remaining_head": remaining,
            "supersedes": list(supersedes),
        }
        if selected is not None:
            body["selection_proof"] = {"selected_path": selected}
        return (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")

    # P1. A dependency is found by the identities the selection resolves.

    def _dependency_graph(self, form: str, inherited: bool, distance: int, second: str | None) -> dict[str, object]:
        """The chain ``g <- p`` and the head ``a``, which reaches ``p`` in one of six forms.

        ``second`` is one more presentation of the record at ``distance`` arcs
        from the head: ``p`` at distance 1, ``g`` at distance 2.
        """
        commit = "c" * 40
        task = None if inherited else TASK
        grand = self._doc("G", task)
        prior_fields: dict[str, object] = {"supersedes": "G"}
        if form == "commit":
            prior_fields["commit"] = commit
        prior = self._doc(None if form == "assigned" else "P", task, **prior_fields)
        digest_key = f"{self._PRIOR}@sha256:{_sha256(prior)}"
        link = {
            "canonical": "P",
            "path": self._PRIOR,
            "digest": digest_key,
            "commit": commit,
            "assigned": "P",
            "list": None,
        }[form]
        head_fields: dict[str, object] = {} if link is None else {"supersedes": link}
        head = self._doc("A", task, **head_fields)
        reconciles = {
            "canonical": None,
            "path": {self._PRIOR: "P"},
            "digest": {digest_key: "P"},
            "commit": {commit: "P"},
            "assigned": {self._PRIOR: "P"},
            "list": {},
        }[form]
        records: list[tuple[str, object]] = [(self._GRAND, grand), (self._PRIOR, prior), (self._HEAD, head)]
        manifests: list[tuple[str, object]] = []
        collided, first = (self._PRIOR, prior) if distance == 1 else (self._GRAND, grand)
        other = json.loads(first.decode("utf-8"))
        other["note"] = "other"
        noted = (json.dumps(other, sort_keys=True) + "\n").encode("utf-8")
        if second == "identical":
            records.append((collided, first))
        elif second == "note":
            records.append((collided, noted))
        elif second == "truncated":
            records.append((collided, b"{\n"))
        elif second == "non-bytes":
            records.append((collided, "not-bytes"))
        elif second == "manifest":
            manifests.append((collided, noted))
        reconciliations: list[tuple[str, object]] = []
        if reconciles is not None:
            retired = ("P",) if form == "list" else ()
            reconciliations.append((self._RECON, self._recon_doc("A", self._HEAD, retired, reconciles)))
        return self._graph(records, manifests, reconciliations)

    def test_dependency_collision_does_not_depend_on_the_form_of_the_arc(self) -> None:
        """A second body of a dependency is a collision of the head, whatever names the dependency.

        The head reaches its predecessor by the canonical ``record_id``, by a
        path, a path with digest or a commit that the reconciliation maps, by
        an identity the reconciliation assigns to a record without
        ``record_id``, or by the reconciliation list. The task is written in
        the bytes or inherited from the lone completed task. The collided
        record is the predecessor or its own predecessor. Identical copies
        and a manifest on the same path are not a collision. The comparison
        is the exact set of codes and the validated head.
        """
        forms = ("canonical", "path", "digest", "commit", "assigned", "list")
        seconds: tuple[str | None, ...] = (None, "identical", "manifest", "note", "truncated", "non-bytes")
        expected: dict[str | None, tuple[str, tuple[str, ...]]] = {
            None: ("PASS", ()),
            "identical": ("PASS", ()),
            "manifest": ("PASS", ()),
            "note": ("FAIL", ("AMBIGUOUS_IDENTITY",)),
            "truncated": ("FAIL", ("AMBIGUOUS_IDENTITY", "UNREADABLE_JSON")),
            "non-bytes": ("FAIL", ("AMBIGUOUS_IDENTITY", "UNREADABLE_JSON")),
        }
        seen = 0
        failures: list[str] = []
        for form, inherited, distance, second in itertools.product(forms, (False, True), (1, 2), seconds):
            seen += 1
            projected = self._entries(self._dependency_graph(form, inherited, distance, second))["E2"][self._HEAD]  # type: ignore[index]
            signature = self._signature(projected)
            heads = projected["validated_heads"]
            wanted_heads = {TASK: "A"} if expected[second][0] == "PASS" else {}
            if signature != expected[second] or heads != wanted_heads:
                failures.append(f"{form}/inherited={inherited}/distance={distance}/{second}: {signature} {heads}")
        self.assertEqual(len(forms) * 2 * 2 * len(seconds), seen)
        self.assertEqual([], failures, failures[:12])

    def test_inherited_task_gives_the_same_e2_decision_as_the_written_one(self) -> None:
        """E2 does not depend on where the task comes from.

        Every graph is built twice: with ``task_id`` written in each body, and
        with no ``task_id`` at all, so that the lone completed task owns every
        record. The second path of the task carries one body, two identical
        copies, or two bodies that differ in a note, in the ``record_id``, or
        in readability, with and without a ``record_id``. The status and the
        codes of every E2 key are the same in the two graphs.
        """
        layouts: dict[str, list[dict[str, object] | bytes | str]] = {
            "one-body": [{"record_id": "B"}],
            "identical-copies": [{"record_id": "B"}, {"record_id": "B"}],
            "identical-copies-without-id": [{}, {}],
            "note": [{"record_id": "B"}, {"record_id": "B", "note": "other"}],
            "note-without-id": [{}, {"note": "other"}],
            "two-ids": [{"record_id": "X"}, {"record_id": "Y"}],
            "id-and-none": [{"record_id": "B"}, {}],
            "truncated": [{"record_id": "B"}, b"{\n"],
            "non-bytes": [{"record_id": "B"}, "not-bytes"],
            "truncated-without-id": [{}, b"{\n"],
        }
        relations = ("sibling", "predecessor", "reconciled-sibling")
        second = f"{self._G0}/b.json"
        seen = 0
        failures: list[str] = []
        for (label, bodies), relation in itertools.product(layouts.items(), relations):
            seen += 1
            projections: list[dict[str, tuple[str, tuple[str, ...]]]] = []
            for task in (TASK, None):
                head_fields: dict[str, object] = {"supersedes": "B"} if relation == "predecessor" else {}
                records: list[tuple[str, object]] = [(self._HEAD, self._doc("A", task, **head_fields))]
                for body in bodies:
                    if isinstance(body, dict):
                        fields = dict(body)
                        identity = fields.pop("record_id", None)
                        records.append((second, self._doc(identity, task, **fields)))  # type: ignore[arg-type]
                    else:
                        records.append((second, body))
                reconciliations: list[tuple[str, object]] = []
                if relation == "reconciled-sibling":
                    reconciliations.append((self._RECON, self._recon_doc("A", self._HEAD, ("B",), {second: "B"})))
                e2 = self._entries(self._graph(records, reconciliations=reconciliations))["E2"]
                projections.append({path: self._signature(payload) for path, payload in e2.items()})  # type: ignore[union-attr]
            if projections[0] != projections[1]:
                failures.append(f"{label}/{relation}: written {projections[0]} inherited {projections[1]}")
        self.assertEqual(len(layouts) * len(relations), seen)
        self.assertEqual([], failures, failures[:6])

    # P4. A collision travels only from a path the projection reads for the task.

    def test_collision_outside_the_inputs_stays_on_its_own_node(self) -> None:
        """Two bodies on a path that is not an input of E2 or of E3 change neither.

        The path is under an excluded part, has a name that is not JSON, is
        another file of the reconciliation directory, is the reconciliation
        file of another task, or is nested under that directory. The bodies
        name the task of the valid record. The whole E2 payload of the valid
        records and the whole E3 payload of the manifest stay the ones of the
        graph without those nodes. Negative controls: the same two bodies on
        a record name, on the reconciliation suffix under an excluded part,
        and on the reconciliation file of the task, do reach E2.
        """

        def base() -> dict[str, object]:
            return self._graph(
                [(self._PRIOR, self._bytes(TASK, "P")), (self._HEAD, self._bytes(TASK, "A", "P"))],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json", "p.json")))],
            )

        control = self._entries(base())
        self.assertEqual(("PASS", ()), self._signature(control["E2"][self._HEAD]), control)  # type: ignore[index]
        self.assertEqual(("PASS", ()), self._signature(control["E3"][self._CONVENTIONAL]), control)  # type: ignore[index]
        outside = (
            f"{self._G0}/blockers/z.json",
            f"{self._G0}/local-gates/z.json",
            f"{self._G0}/notes.log",
            f"{self._G0}/notes.txt",
            f"{self._RECON_DIR}/notes.json",
            f"{self._RECON_DIR}/OCOR-DEV-0098.json",
            f"{self._RECON_DIR}/OCOR-DEV-0099.json.bak",
            f"{self._RECON_DIR}/.json",
            f"{self._RECON_DIR}/sub/OCOR-DEV-0099.json",
            "reports/assurance/OCOR-DEV-REM-0068-RCCAD/OCOR-DEV-0099.json",
        )
        pairs: dict[str, tuple[object, object]] = {
            "two-ids": (self._bytes(TASK, "X"), self._bytes(TASK, "Y")),
            "truncated": (self._bytes(TASK, "X"), b"{\n"),
            "non-bytes": (self._bytes(TASK, "X"), "not-bytes"),
        }
        placements = (("records", "records"), ("reconciliations", "reconciliations"), ("records", "reconciliations"))
        seen = 0
        failures: list[str] = []
        for path, (label, bodies), collections in itertools.product(outside, pairs.items(), placements):
            seen += 1
            graph = base()
            for collection, raw in zip(collections, bodies):
                graph[collection].append({"path": path, "raw": raw})  # type: ignore[attr-defined]
            entries = self._entries(graph)
            same = entries["E3"][self._CONVENTIONAL] == control["E3"][self._CONVENTIONAL]  # type: ignore[index]
            for record in (self._HEAD, self._PRIOR):
                same = same and entries["E2"][record] == control["E2"][record]  # type: ignore[index]
            if not same:
                failures.append(f"{path}/{label}/{'+'.join(collections)}")
        self.assertEqual(len(outside) * len(pairs) * len(placements), seen)
        self.assertEqual([], failures, failures[:12])
        inputs = (
            f"{self._G0}/b.json",
            f"{self._G0}/blockers/second.reconciliation.json",
            self._RECON,
        )
        for path in inputs:
            with self.subTest(input=path):
                graph = base()
                first, second = pairs["two-ids"]
                graph["records"].append({"path": path, "raw": first})  # type: ignore[attr-defined]
                graph["records"].append({"path": path, "raw": second})  # type: ignore[attr-defined]
                held = self._entries(graph)["E2"][self._HEAD]  # type: ignore[index]
                self.assertEqual("FAIL", held["status"], held)
                self.assertIn("AMBIGUOUS_IDENTITY", self._codes(held), held)

    def test_conventional_manifest_name_in_records_does_not_reach_e2(self) -> None:
        """Two bodies on the conventional manifest name are a collision of the manifest, not of a record.

        E2 of the valid record does not receive it. E2 of that path itself,
        E1, and E3 of that manifest still do.
        """
        graph = self._graph(
            [
                (self._HEAD, self._bytes(TASK, "A")),
                (self._CONVENTIONAL, self._manifest_bytes(("a.json",))),
                (self._CONVENTIONAL, self._bytes(TASK, "M")),
            ]
        )
        entries = self._entries(graph)
        held = entries["E2"][self._HEAD]  # type: ignore[index]
        self.assertEqual(("PASS", ()), self._signature(held), held)
        self.assertEqual({TASK: "A"}, held["validated_heads"], held)
        own = entries["E2"][self._CONVENTIONAL]  # type: ignore[index]
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(own), own)
        self.assertIn("AMBIGUOUS_IDENTITY", self._codes(entries["E1"]), entries["E1"])  # type: ignore[arg-type]

    # P3. A listed member is read in the role its collection declares.

    def _member_model(self, collection: str, name: str, label: str) -> tuple[str, tuple[str, ...]]:
        """Expected E3 signature for one listed member. Standard library only.

        A node of the manifest collection is a manifest whatever its name is:
        it is readable when its document is an object with an ``artifacts``
        list, and the fields of a record are not applied to it. Any other
        node follows the scan: a JSON name is read as a record, and a name
        that is not JSON is a presence whose body is not read.
        """
        manifest_like = {"listing", "listing-with-record-fields"}
        record_like = {"listing", "record"}
        if collection == "manifests":
            readable = label in manifest_like
        elif name.endswith(".json"):
            readable = label in record_like
        else:
            readable = True
        return ("PASS", ()) if readable else ("FAIL", ("UNREADABLE_JSON",))

    def test_listed_member_is_read_in_its_declared_role(self) -> None:
        """The product of collection, name and body for one listed member, against the model.

        The requested manifest lists the valid record and the member. A
        declared manifest with a valid ``artifacts`` list is admitted even
        when it carries a field that only a record must type, and a declared
        manifest that cannot be read is ``UNREADABLE_JSON`` whatever its name
        is. A record-collection node keeps the rule of the scan: a log is a
        presence. E1 is never ``PASS`` where E3 of the requested manifest is
        ``FAIL``.
        """
        bodies: dict[str, object] = {
            "listing": self._manifest_bytes(("a.json", "MANIFEST.json")),
            "listing-with-record-fields": (
                json.dumps(
                    {
                        "artifacts": [
                            {"path": "a.json", "task_id": TASK},
                            {"path": "MANIFEST.json", "task_id": TASK},
                        ],
                        "record_id": 12,
                        "supersedes": ["x"],
                    },
                    sort_keys=True,
                )
                + "\n"
            ).encode("utf-8"),
            "record": self._bytes(TASK, "E", "A"),
            "truncated": b"{\n",
            "array": b"[]",
            "non-bytes": None,
        }
        names = ("extra.json", "extra.manifest", "notes.log", "index")
        collections = ("manifests", "records", "reconciliations")
        seen = 0
        failures: list[str] = []
        for collection, name, (label, body) in itertools.product(collections, names, bodies.items()):
            seen += 1
            path = f"{self._G0}/{name}"
            graph = self._graph(
                [(self._HEAD, self._bytes(TASK, "A"))],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json", name)))],
            )
            graph[collection].append({"path": path, "raw": body})  # type: ignore[attr-defined]
            entries = self._entries(graph)
            projected = entries["E3"][self._CONVENTIONAL]  # type: ignore[index]
            expected = self._member_model(collection, name, label)
            if self._signature(projected) != expected:
                failures.append(f"{collection}/{name}/{label}: {self._signature(projected)} != {expected}")
            if projected["status"] == "FAIL" and entries["E1"]["status"] == "PASS":  # type: ignore[index]
                failures.append(f"{collection}/{name}/{label}: E1 PASS hides the E3 finding")
        self.assertEqual(len(collections) * len(names) * len(bodies), seen)
        self.assertEqual([], failures, failures[:12])
        # The positive of two manifests that list each other, with a record field in one of them.
        both = self._graph(
            [(f"{self._G0}/m.json", self._bytes(TASK, "M"))],
            manifests=[
                (self._CONVENTIONAL, self._manifest_bytes(("m.json", "notes.json"))),
                (
                    f"{self._G0}/notes.json",
                    (
                        json.dumps(
                            {
                                "artifacts": [
                                    {"path": "m.json", "task_id": TASK},
                                    {"path": "MANIFEST.json", "task_id": TASK},
                                ],
                                "record_id": 12,
                            },
                            sort_keys=True,
                        )
                        + "\n"
                    ).encode("utf-8"),
                ),
            ],
        )
        entries = self._entries(both)
        self.assertEqual(("PASS", ()), self._signature(entries["E1"]), entries["E1"])  # type: ignore[arg-type]
        self.assertEqual({TASK: "M"}, entries["E1"]["validated_heads"])  # type: ignore[index]
        for manifest in (self._CONVENTIONAL, f"{self._G0}/notes.json"):
            projected = entries["E3"][manifest]  # type: ignore[index]
            self.assertEqual(("PASS", ()), self._signature(projected), projected)

    # P2. E1 admits a manifest against the names of its own directory.

    def test_e1_admits_a_declared_manifest_against_its_own_directory(self) -> None:
        """A manifest declared outside ``reports/evidence`` gets on E1 the rule E3 applies to it.

        Two manifests of one directory that do not list each other are
        ``MANIFEST_UNLISTED`` on E1 and on both E3. When they list each
        other, E1 validates the head and both E3 are ``PASS``. A listed
        member of that directory is present, an absent one is
        ``MANIFEST_MISSING``, and a listed member whose body cannot be read is
        ``UNREADABLE_JSON``, on E1 as on E3. The directories are the
        reconciliation directory, a directory outside evidence, and one
        under an excluded part of evidence.
        """
        head = (self._HEAD, self._bytes(TASK, "A"))
        conventional = (self._CONVENTIONAL, self._manifest_bytes(("a.json",)))
        directories = (self._RECON_DIR, "reports/local", f"{self._G0}/blockers")
        seen = 0
        for directory in directories:
            first = f"{directory}/OCOR-DEV-0099.json"
            second = f"{directory}/index.json"
            member = f"{directory}/member.json"
            cases: dict[str, tuple[list[tuple[str, object]], list[tuple[str, object]], tuple[str, ...]]] = {
                "neither-lists-the-other": (
                    [head],
                    [conventional, (first, self._manifest_bytes(())), (second, self._manifest_bytes(()))],
                    ("MANIFEST_UNLISTED",),
                ),
                "one-lists-the-other": (
                    [head],
                    [conventional, (first, self._manifest_bytes(("index.json",))), (second, self._manifest_bytes(()))],
                    ("MANIFEST_UNLISTED",),
                ),
                "each-lists-the-other": (
                    [head],
                    [
                        conventional,
                        (first, self._manifest_bytes(("index.json",))),
                        (second, self._manifest_bytes(("OCOR-DEV-0099.json",))),
                    ],
                    (),
                ),
                "listed-member-present": (
                    [head, (member, self._bytes(TASK, "N"))],
                    [conventional, (second, self._manifest_bytes(("member.json",)))],
                    (),
                ),
                "listed-member-absent": (
                    [head],
                    [conventional, (second, self._manifest_bytes(("member.json",)))],
                    ("MANIFEST_MISSING",),
                ),
                "listed-member-truncated": (
                    [head, (member, b"{\n")],
                    [conventional, (second, self._manifest_bytes(("member.json",)))],
                    ("UNREADABLE_JSON",),
                ),
                "listed-member-non-bytes": (
                    [head, (member, "not-bytes")],
                    [conventional, (second, self._manifest_bytes(("member.json",)))],
                    ("UNREADABLE_JSON",),
                ),
            }
            for label, (records, manifests, codes) in cases.items():
                if directory.endswith("/blockers") and label != "listed-member-absent":
                    # Under an excluded part class 16 counts no name and no member body is read.
                    codes = ()
                seen += 1
                with self.subTest(directory=directory, case=label):
                    entries = self._entries(self._graph(records, manifests))
                    e1 = entries["E1"]
                    self.assertEqual(tuple(sorted(codes)), tuple(sorted(self._codes(e1))), e1)  # type: ignore[arg-type]
                    self.assertEqual({} if codes else {TASK: "A"}, e1["validated_heads"], e1)  # type: ignore[index]
                    union: set[str] = set()
                    for manifest, _raw in manifests:
                        union |= self._codes(entries["E3"][manifest])  # type: ignore[index]
                    self.assertEqual(set(codes), union, entries["E3"])
        self.assertEqual(len(directories) * 7, seen)

    def _gate_world(self, extra: str | None, nested: bool) -> World:
        """One task whose head sits in a second directory. ``extra`` is one more entry of the first manifest."""
        first = Record(_path("head.json"), literal=_document(TASK, f"{TASK}-head"))
        directory = f"reports/evidence/{GATE}/sub" if nested else "reports/evidence/G1"
        second = Record(f"{directory}/next.json", literal=_document(TASK, f"{TASK}-next", f"{TASK}-head"))
        entries = [ManifestEntry("head.json", TASK)]
        if extra is not None:
            entries.append(ManifestEntry(extra, TASK))
        manifests = (
            Manifest(f"reports/evidence/{GATE}/MANIFEST.json", tuple(entries)),
            Manifest(f"{directory}/MANIFEST.json", (ManifestEntry("next.json", TASK),)),
        )
        return World((TASK,), (first, second), (), manifests)

    def test_member_of_another_directory_is_missing_on_e1_as_on_e3(self) -> None:
        """A manifest admits the files of its own directory, on E1 as on E3.

        A listed path that names a present file of another gate, or of a
        nested directory, is ``MANIFEST_MISSING`` on E3, which does not open
        or list that directory. E1 gives the same code: it does not take the
        presence from the whole evidence tree. The reference selector, the
        CLI and the pure entry agree, and the graph without the entry is
        ``PASS`` with the head.
        """
        cases = {
            "other-gate": ("../G1/next.json", False),
            "nested": ("sub/next.json", True),
        }
        for label, (extra, nested) in cases.items():
            control = self._gate_world(None, nested)
            with self.subTest(case=label, graph="control"):
                expected = evaluate(control, "E1")
                self.assertEqual("PASS", expected.status, expected)
                self.assertEqual(((TASK, f"{TASK}-next"),), expected.validated_heads)
                self.assertEqual(expected, _production(control, "E1"))
            world = self._gate_world(extra, nested)
            manifest_path = world.manifests[0].relative_path
            for entry in ("E1", "E3"):
                with self.subTest(case=label, entry=entry):
                    expected = evaluate(world, entry, None, manifest_path if entry == "E3" else None)
                    self.assertEqual(
                        frozenset({(TASK, "MANIFEST_MISSING")}),
                        {(item.task_id, item.code) for item in expected.findings},
                        expected,
                    )
                    self.assertEqual(expected, _production(world, entry))
            with self.subTest(case=label, entry="pure"):
                entries = self._entries(ClosureOption1Tests._graph(self, world))  # type: ignore[arg-type]
                self.assertEqual(("FAIL", ("MANIFEST_MISSING",)), self._signature(entries["E1"]), entries["E1"])  # type: ignore[arg-type]
                self.assertEqual(
                    ("FAIL", ("MANIFEST_MISSING",)),
                    self._signature(entries["E3"][manifest_path]),  # type: ignore[index]
                    entries["E3"],
                )

    # P6. A reconciliation without a usable proof of the selection is not ignored.

    def _tree_graph(self, world: World) -> dict[str, object]:
        """The explicit graph of the tree ``materialise`` writes: the same bytes on the same paths."""
        graph: dict[str, object] = {"completed": list(world.completed), "manifests": [], "reconciliations": [], "records": []}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            for path in sorted(item for item in root.rglob("*") if item.is_file()):
                relative = path.relative_to(root).as_posix()
                if relative == "reports/development/EXECUTION_STATE.json":
                    continue
                if relative.startswith(self._RECON_DIR + "/"):
                    collection = "reconciliations"
                elif PurePosixPath(relative).name == "MANIFEST.json":
                    collection = "manifests"
                else:
                    collection = "records"
                graph[collection].append({"path": relative, "raw": path.read_bytes()})  # type: ignore[attr-defined]
        return graph

    def _pure_outcome(self, payload: Mapping[str, object]) -> Outcome:
        findings = tuple(
            sorted(
                (Finding(str(item["task_id"]), str(item["code"]), str(item["entry"])) for item in payload["findings"]),  # type: ignore[union-attr]
                key=_finding_key,
            )
        )
        heads = tuple(sorted((str(key), str(value)) for key, value in payload["validated_heads"].items()))  # type: ignore[union-attr]
        return Outcome(str(payload["status"]), findings, heads)

    def test_reconciliation_without_a_selection_proof_matches_the_oracle(self) -> None:
        """A reconciliation that is present and names no selected path is ``RECONCILIATION_ABSENT``.

        The reference selector says so for every graph. The product is the
        graph (one record, a chain, two heads the list reconciles, a
        historical path the map reconciles) by the proof (valid, empty,
        absent). The CLI on E1 and on E2 and the pure entry equal the
        reference outcome: status, triples and heads. With a valid proof
        every graph is ``PASS``.
        """
        head = _record("head.json", f"{TASK}-head")
        old = _record("old.json", f"{TASK}-old")
        nxt = _record("next.json", f"{TASK}-next", old.record_id)
        other = _record("other.json", f"{TASK}-other")
        bare = Record(old.path, None, None, "a" * 40)
        linked = _record("next.json", f"{TASK}-next", bare.path)
        graphs: dict[str, tuple[tuple[Record, ...], str, str, tuple[str, ...], tuple[tuple[str, str], ...]]] = {
            "one-record": ((head,), f"{TASK}-head", head.path, (), ()),
            "chain": ((old, nxt), f"{TASK}-next", nxt.path, (), ()),
            "two-heads": ((head, other), f"{TASK}-head", head.path, (f"{TASK}-other",), ()),
            "historical-path": ((bare, linked), f"{TASK}-next", linked.path, (), ((bare.path, f"{TASK}-old"),)),
        }
        seen = 0
        for label, (records, remaining, selected, retired, reconciles) in graphs.items():
            for proof in ("valid", "empty", "absent"):
                literal: bytes | None = None
                if proof == "absent":
                    literal = self._recon_doc(remaining, None, retired, dict(reconciles))
                recon = Reconciliation(
                    TASK, remaining, retired, reconciles, selected if proof == "valid" else "", literal=literal
                )
                world = _world(records, (recon,))
                expected = evaluate(world, "E1")
                with self.subTest(graph=label, proof=proof, entry="oracle"):
                    seen += 1
                    if proof == "valid":
                        self.assertEqual("PASS", expected.status, expected)
                    else:
                        self.assertIn((TASK, "RECONCILIATION_ABSENT"), {(item.task_id, item.code) for item in expected.findings})
                        self.assertEqual((), expected.validated_heads)
                with self.subTest(graph=label, proof=proof, entry="E1"):
                    self.assertEqual(expected, _production(world, "E1"))
                with self.subTest(graph=label, proof=proof, entry="E2"):
                    self.assertEqual(evaluate(world, "E2", selected), _production(world, "E2", selected))
                with self.subTest(graph=label, proof=proof, entry="pure"):
                    entries = self._entries(self._tree_graph(world))
                    self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]
                    self.assertEqual(
                        evaluate(world, "E2", selected),
                        self._pure_outcome(entries["E2"][selected]),  # type: ignore[index]
                    )
        self.assertEqual(len(graphs) * 3, seen)

    # P7. One parent for every path, the root of ``--root`` included.

    def test_manifest_in_the_root_of_the_tree_reads_its_members(self) -> None:
        """E3 gives the same outcome whatever the depth of the directory of the manifest.

        The requested manifest sits in the root of ``--root``, one directory
        below, or under ``reports/evidence``. Its listed member is valid,
        truncated or absent, and an unlisted JSON name is present or not. The
        codes follow one model at every depth, and the CLI payload equals the
        pure entry on the same paths.
        """
        members: dict[str, bytes | None] = {"valid": self._bytes(TASK, "A"), "truncated": b"{\n", "absent": None}
        directories = ("", "gate", self._G0)
        names = ("index.manifest", "MANIFEST.json", "requested.json")
        seen = 0
        for directory, name, (label, body), loose in itertools.product(directories, names, members.items(), (False, True)):
            seen += 1
            prefix = f"{directory}/" if directory else ""
            manifest = f"{prefix}{name}"
            files: dict[str, bytes] = {manifest: self._manifest_bytes(("member.json",))}
            if body is not None:
                files[f"{prefix}member.json"] = body
            if loose:
                files[f"{prefix}loose.json"] = self._bytes(TASK, "L")
            codes: set[str] = set()
            if label == "truncated":
                codes.add("UNREADABLE_JSON")
            if label == "absent":
                codes.add("MANIFEST_MISSING")
            if loose:
                codes.add("MANIFEST_UNLISTED")
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for path, raw in files.items():
                    _write(root / path, raw)
                completed = _run(root, ["--root", str(root), "--manifest", manifest])
            with self.subTest(directory=directory or ".", name=name, member=label, loose=loose):
                self.assertNotIn("Traceback", completed.stderr)
                payload = json.loads(completed.stdout)
                self.assertEqual(codes, {str(item["code"]) for item in payload["findings"]}, payload)
                self.assertEqual(0 if not codes else 1, completed.returncode, payload)
                graph = self._graph(
                    [(path, raw) for path, raw in files.items() if path != manifest],
                    manifests=[(manifest, files[manifest])],
                )
                pure = self._entries(graph)["E3"][manifest]  # type: ignore[index]
                self.assertEqual({key: payload[key] for key in ("findings", "status", "validated_heads")}, pure)
        self.assertEqual(len(directories) * len(names) * len(members) * 2, seen)

    # P8. A number that decodes to a non-finite float is not a value this gate loads.

    def _number_document(self, literal: str, position: str) -> bytes:
        """One record document that carries ``literal`` at ``position``. The text is written by hand."""
        value = {
            "top": literal,
            "object": '{"deep": {"score": ' + literal + "}}",
            "array": "[0, [1, " + literal + "]]",
            "depth-10": "[" * 9 + literal + "]" * 9,
        }[position]
        text = '{"record_id": "' + TASK + '-head", "score": ' + value + ', "task_id": "' + TASK + '"}\n'
        return text.encode("utf-8")

    def test_non_finite_number_is_unreadable_in_every_document(self) -> None:
        """``1e9999`` is valid JSON text and decodes to an infinite float: the document is unreadable.

        The product is the number by its position in a listed record. The
        reference selector, the CLI on E1, E2 and E3, and the pure entry
        agree: a non-finite value is ``UNREADABLE_JSON`` on the task the
        root names, and a finite value of the same shape stays ``PASS`` with
        the head. A manifest, a reconciliation and the state document that
        carry such a number are unreadable too.
        """
        rejected = ("1e9999", "-1e9999", "1E400", "2e308", "-2e308", "123456789e999", "0.1e999999")
        accepted = ("1e308", "-1e308", "1e-9999", "0.5", "-0.0", "1" + "0" * 400, "1.7976931348623157e308")
        positions = ("top", "object", "array", "depth-10")
        seen = 0
        for literal, position in itertools.product((*rejected, *accepted), positions):
            seen += 1
            raw = self._number_document(literal, position)
            self.assertEqual(literal not in rejected, _finite_document(raw), literal)
            record = Record(_path("head.json"), literal=raw)
            world = _world((record,))
            expected = evaluate(world, "E1")
            with self.subTest(number=literal, position=position, entry="oracle"):
                if literal in rejected:
                    self.assertEqual(
                        frozenset({(TASK, "UNREADABLE_JSON")}),
                        {(item.task_id, item.code) for item in expected.findings},
                        expected,
                    )
                else:
                    self.assertEqual("PASS", expected.status, expected)
                    self.assertEqual(((TASK, f"{TASK}-head"),), expected.validated_heads)
            entries = self._entries(self._tree_graph(world))
            with self.subTest(number=literal, position=position, entry="pure"):
                self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]
                self.assertEqual(
                    evaluate(world, "E2", record.path),
                    self._pure_outcome(entries["E2"][record.path]),  # type: ignore[index]
                )
                manifest_path = world.manifests[0].relative_path
                self.assertEqual(
                    evaluate(world, "E3", None, manifest_path),
                    self._pure_outcome(entries["E3"][manifest_path]),  # type: ignore[index]
                )
            if position == "top" or literal in ("1e9999", "1e308"):
                for entry in ENTRIES:
                    with self.subTest(number=literal, position=position, entry=entry):
                        focus = record.path if entry == "E2" else None
                        manifest_arg = world.manifests[0].relative_path if entry == "E3" else None
                        self.assertEqual(
                            evaluate(world, entry, focus, manifest_arg),
                            _production(world, entry, focus),
                        )
        self.assertEqual((len(rejected) + len(accepted)) * len(positions), seen)
        head = _record("head.json", f"{TASK}-head")
        infinite_manifest = b'{"artifacts": [{"path": "head.json", "task_id": "OCOR-DEV-0099"}], "weight": 1e9999}\n'
        manifest = Manifest(_manifest_for(("head.json",)).relative_path, _manifest_for(("head.json",)).entries, literal=infinite_manifest, reject=True)
        with self.subTest(document="manifest"):
            world = _world((head,), manifest=manifest)
            for entry in ("E1", "E3"):
                expected = evaluate(world, entry, None, manifest.relative_path if entry == "E3" else None)
                self.assertIn("UNREADABLE_JSON", {item.code for item in expected.findings})
                self.assertEqual(expected, _production(world, entry))
        with self.subTest(document="reconciliation"):
            literal = b'{"reconciles": {}, "remaining_head": "OCOR-DEV-0099-head", "selection_proof": {"selected_path": "reports/evidence/G0/head.json", "weight": -1e9999}, "supersedes": []}\n'
            recon = Reconciliation(TASK, f"{TASK}-head", (), (), head.path, literal=literal, reject=True)
            world = _world((head,), (recon,))
            expected = evaluate(world, "E1")
            self.assertEqual(
                frozenset({(TASK, "RECONCILIATION_ABSENT")}),
                {(item.task_id, item.code) for item in expected.findings},
            )
            self.assertEqual(expected, _production(world, "E1"))
        with self.subTest(document="state"):
            state = b'{"completed_evidence_tasks": ["OCOR-DEV-0099"], "weight": 1e9999}\n'
            base = _world((head,))
            world = World(base.completed, base.records, base.reconciliations, base.manifests, state)
            expected = evaluate(world, "E1")
            self.assertEqual((Finding("UNSCOPED", "UNREADABLE_JSON", "E1"),), expected.findings)
            self.assertEqual(expected, _production(world, "E1"))

    # P9. The reconciliation file is only ``<OCOR-DEV-NNNN>.json``.

    def test_reconciliation_authority_needs_the_exact_task_name(self) -> None:
        """A file ``<task_id>.json`` of the reconciliation directory is a reconciliation only for ``OCOR-DEV-NNNN``.

        The record has no ``record_id``: without a reconciliation it is
        ``RECONCILIATION_ABSENT``. A file named after any other task id gives
        it no identity: the whole decision is the one of the graph without
        that file. The exact name gives the identity and the head. The CLI
        agrees for the names a file can carry.
        """
        record_path = f"{self._G0}/r.json"
        names = (
            "notes",
            "OCOR-DEV-99",
            "OCOR-DEV-00990",
            "OCOR-DEV-009",
            "OCOR-DEV-REM-0018",
            "ocor-dev-0099",
            "OCOR-DEV-009x",
            "OCOR-DEV-００９９",
            "OCOR-DEV-0099 ",
            "./OCOR-DEV-0099",
            "x/../OCOR-DEV-0099",
        )

        def graph(task: str, with_file: bool) -> dict[str, object]:
            reconciliations: list[tuple[str, object]] = []
            if with_file:
                reconciliations.append(
                    (f"{self._RECON_DIR}/{task}.json", self._recon_doc("R", record_path, (), {record_path: "R"}))
                )
            return self._graph(
                [(record_path, self._doc(None, task))],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("r.json",), task))],
                reconciliations=reconciliations,
                completed=(task,),
            )

        positive = self._entries(graph(TASK, True))
        self.assertEqual(("PASS", ()), self._signature(positive["E1"]), positive["E1"])  # type: ignore[arg-type]
        self.assertEqual({TASK: "R"}, positive["E1"]["validated_heads"])  # type: ignore[index]
        self.assertEqual(("PASS", ()), self._signature(positive["E2"][record_path]), positive["E2"])  # type: ignore[index]
        for name in names:
            with self.subTest(task=name, entry="pure"):
                without = self._entries(graph(name, False))
                self.assertEqual(("FAIL", ("RECONCILIATION_ABSENT",)), self._signature(without["E1"]), without["E1"])  # type: ignore[arg-type]
                held = self._entries(graph(name, True))
                self.assertEqual(without["E1"], held["E1"])
                self.assertEqual(without["E2"], held["E2"])
        state_names = ("notes", "OCOR-DEV-99", "OCOR-DEV-REM-0018", "ocor-dev-0099", "./OCOR-DEV-0099", TASK)
        for name in state_names:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                state = (json.dumps({"completed_evidence_tasks": [name]}, sort_keys=True) + "\n").encode("utf-8")
                _write(root / "reports" / "development" / "EXECUTION_STATE.json", state)
                _write(root / record_path, self._doc(None, name))
                _write(root / self._CONVENTIONAL, self._manifest_bytes(("r.json",), name))
                # ``./`` in a task id spells the reconciliation file of another task on disk.
                _write(root / f"{self._RECON_DIR}/{name}.json", self._recon_doc("R", record_path, (), {record_path: "R"}))
                completed = _run(root, ["--root", str(root)])
            with self.subTest(task=name, entry="E1"):
                payload = json.loads(completed.stdout)
                if name == TASK:
                    self.assertEqual("PASS", payload["status"], payload)
                    self.assertEqual({TASK: "R"}, payload["validated_heads"])
                else:
                    self.assertEqual("FAIL", payload["status"], payload)
                    self.assertEqual(["RECONCILIATION_ABSENT"], [item["code"] for item in payload["findings"]], payload)

    # P12. The reference selector names every completed task.

    def test_reference_selector_names_a_completed_task_without_a_head(self) -> None:
        """A completed task with no record is a finding of the reference selector, as of production.

        The reference selector iterates the completed tasks, not the tasks
        the records name. The CLI and the pure entry equal it: status,
        triples and heads. A record of a task that is not completed gives no
        head.
        """
        record = Record(_path("a.json"), literal=_document(TASK, f"{TASK}-A"))
        manifest = _manifest_for(("a.json",))
        positive = World((TASK,), (record,), (), (manifest,))
        expected = evaluate(positive, "E1")
        self.assertEqual("PASS", expected.status, expected)
        self.assertEqual(((TASK, f"{TASK}-A"),), expected.validated_heads)
        completed_sets = ((TASK, self._OTHER), (self._OTHER, TASK), (self._OTHER,), (self._OTHER, "OCOR-DEV-0097"))
        for completed in completed_sets:
            world = World(completed, (record,), (), (manifest,))
            expected = evaluate(world, "E1")
            with self.subTest(completed=completed, entry="oracle"):
                self.assertEqual("FAIL", expected.status, expected)
                self.assertEqual((), expected.validated_heads)
                self.assertEqual(
                    {(task, "RECONCILIATION_ABSENT") for task in completed if task != TASK},
                    {(item.task_id, item.code) for item in expected.findings},
                    expected,
                )
            with self.subTest(completed=completed, entry="E1"):
                self.assertEqual(expected, _production(world, "E1"))
            with self.subTest(completed=completed, entry="pure"):
                entries = self._entries(self._tree_graph(world))
                self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]

    # P11. The two acquisition helpers have their own properties.

    def test_presented_nodes_conserve_every_presentation(self) -> None:
        """Acquisition keeps every well-formed node, in its role, and merges nothing.

        The product is three collections by seven item shapes, alone and in
        pairs on one path. Every item that is a mapping with a string path
        gives exactly one node with the role of its collection, the normalised
        path and the body, which is the raw when it is bytes and nothing
        otherwise. An item of another shape gives no node and sets the flag.
        A collection that is not a list gives no node and no flag.
        """
        subject = self._module()
        path = f"{self._G0}/x.json"
        shapes: dict[str, object] = {
            "bytes": {"path": path, "raw": b"{}"},
            "other-bytes": {"path": path, "raw": b"[]"},
            "non-bytes": {"path": path, "raw": "not-bytes"},
            "no-raw": {"path": path},
            "dotted-path": {"path": f"{self._G0}/./x.json", "raw": b"{}"},
            "path-not-text": {"path": 7, "raw": b"{}"},
            "not-a-mapping": ["x"],
        }
        roles = {"records": "record", "manifests": "manifest", "reconciliations": "reconciliation"}
        seen = 0
        for collection, role in roles.items():
            for first, second in itertools.product(shapes, (None, *shapes)):
                seen += 1
                items = [shapes[first]] if second is None else [shapes[first], shapes[second]]
                graph: dict[str, object] = {"completed": [TASK], "manifests": [], "reconciliations": [], "records": []}
                graph[collection] = list(items)
                nodes, malformed = subject._presented_nodes(graph)
                wanted = []
                for item in items:
                    if isinstance(item, dict) and isinstance(item.get("path"), str):
                        raw = item.get("raw")
                        wanted.append((role, path, raw if isinstance(raw, bytes) else None))
                with self.subTest(collection=collection, first=first, second=second):
                    self.assertEqual(wanted, [(node.role, node.path, node.body) for node in nodes])
                    self.assertEqual(len(wanted) != len(items), malformed)
        self.assertEqual(3 * len(shapes) * (len(shapes) + 1), seen)
        for value in (None, {}, "x", 7):
            with self.subTest(collection_value=repr(value)):
                nodes, malformed = subject._presented_nodes({"completed": [TASK], "records": value})
                self.assertEqual(([], False), (nodes, malformed))

    def test_graph_manifests_keep_one_object_for_each_distinct_body(self) -> None:
        """Identical bodies of one manifest path are one manifest; each distinct body is its own.

        The product is the multiset of bodies presented on one path: readable
        listings, a truncated body and a raw that is not bytes, each once or
        twice. The result has one object for each distinct bytes body, and one
        unreadable object for the path when a raw is not bytes and no bytes
        body of that path is unreadable. Appending an identical copy of every
        node changes nothing. A record node under another name gives no
        manifest, and the conventional name does, whatever collection
        presented it.
        """
        subject = self._module()
        first = self._manifest_bytes(("a.json",))
        second = self._manifest_bytes(("a.json", "b.json"))
        bodies: dict[str, object] = {"first": first, "second": second, "truncated": b"{\n", "non-bytes": "not-bytes"}
        seen = 0
        for size in (1, 2, 3):
            for labels in itertools.combinations_with_replacement(sorted(bodies), size):
                seen += 1
                graph = self._graph([], manifests=[(self._CONVENTIONAL, bodies[label]) for label in labels])
                nodes, _malformed = subject._presented_nodes(graph)
                found = subject._graph_manifests(nodes)
                distinct = {bodies[label] for label in labels if isinstance(bodies[label], bytes)}
                expected = len(distinct)
                if "non-bytes" in labels and "truncated" not in labels:
                    expected += 1
                with self.subTest(bodies=labels):
                    self.assertEqual(expected, len(found), found)
                    self.assertEqual({self._CONVENTIONAL}, {item.relative_path for item in found})
                    unreadable = sum(1 for item in found if item.unreadable)
                    self.assertEqual(1 if {"truncated", "non-bytes"} & set(labels) else 0, unreadable, found)
                    doubled = subject._graph_manifests([*nodes, *nodes])
                    self.assertEqual(
                        sorted((item.relative_path, item.unreadable, item.entries) for item in found),
                        sorted((item.relative_path, item.unreadable, item.entries) for item in doubled),
                    )
        self.assertEqual(4 + 10 + 20, seen)
        graph = self._graph(
            [(f"{self._G0}/extra.json", first), (self._CONVENTIONAL, first)],
            reconciliations=[(f"{self._G0}/G1-MANIFEST.json", first)],
        )
        nodes, _malformed = subject._presented_nodes(graph)
        self.assertEqual([self._CONVENTIONAL], [item.relative_path for item in subject._graph_manifests(nodes)])

    # Mutation probes of the rules this RED adds.

    def _prereview_probes(self) -> dict[str, tuple[str, str, object]]:
        """Each entry is one rule: the text removed, its replacement, the property it gives."""
        alias = self._dependency_graph("path", False, 1, "note")
        inherited = self._dependency_graph("canonical", True, 1, "note")
        listed = self._dependency_graph("list", False, 1, "note")
        copies = self._dependency_graph("assigned", False, 1, "identical")
        sibling = self._graph(
            [
                (self._HEAD, self._doc("A", None)),
                (f"{self._G0}/b.json", self._doc("X", None)),
                (f"{self._G0}/b.json", self._doc("Y", None)),
            ]
        )
        excluded = self._graph(
            [
                (self._HEAD, self._bytes(TASK, "A")),
                (f"{self._G0}/blockers/z.json", self._bytes(TASK, "X")),
                (f"{self._G0}/blockers/z.json", self._bytes(TASK, "Y")),
            ],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
        )
        stray = self._graph(
            [
                (self._HEAD, self._bytes(TASK, "A")),
                (f"{self._RECON_DIR}/notes.json", self._bytes(TASK, "X")),
                (f"{self._RECON_DIR}/notes.json", self._bytes(TASK, "Y")),
            ],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
        )
        declared = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[
                (self._CONVENTIONAL, self._manifest_bytes(("a.json", "extra.manifest"))),
                (f"{self._G0}/extra.manifest", None),
            ],
        )
        elsewhere = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[
                (self._CONVENTIONAL, self._manifest_bytes(("a.json",))),
                (f"{self._RECON_DIR}/OCOR-DEV-0099.json", self._manifest_bytes(())),
                (f"{self._RECON_DIR}/index.json", self._manifest_bytes(())),
            ],
        )
        unread = self._graph(
            [(self._HEAD, self._bytes(TASK, "A")), ("reports/local/member.json", b"{\n")],
            manifests=[
                (self._CONVENTIONAL, self._manifest_bytes(("a.json",))),
                ("reports/local/index.json", self._manifest_bytes(("member.json",))),
            ],
        )
        proofless = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
            reconciliations=[(self._RECON, self._recon_doc("A", None))],
        )
        infinite = self._graph(
            [(self._HEAD, self._number_document("1e9999", "top").replace(b"-head", b"-A"))],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
        )
        other_name = self._graph(
            [(f"{self._G0}/r.json", self._doc(None, "notes"))],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("r.json",), "notes"))],
            reconciliations=[
                (
                    f"{self._RECON_DIR}/notes.json",
                    self._recon_doc("R", f"{self._G0}/r.json", (), {f"{self._G0}/r.json": "R"}),
                )
            ],
            completed=("notes",),
        )
        other_gate = ClosureOption1Tests._graph(self, self._gate_world("../G1/next.json", False))  # type: ignore[arg-type]

        def e2_codes(select, graph: dict[str, object], path: str) -> set[str]:  # type: ignore[no-untyped-def]
            return {item["code"] for item in select(graph)["entries"]["E2"][path]["findings"]}

        def e1_codes(select, graph: dict[str, object]) -> set[str]:  # type: ignore[no-untyped-def]
            return {item["code"] for item in select(graph)["entries"]["E1"]["findings"]}

        def root_member_is_read(module) -> bool:  # type: ignore[no-untyped-def]
            store = module.Store(
                Path("."),
                None,
                {"index.manifest": self._manifest_bytes(("member.json",)), "member.json": b"{\n"},
            )
            _status, findings, _heads = module.evaluate(store, "E3", None, "index.manifest")
            return [item["code"] for item in findings] == ["UNREADABLE_JSON"]

        return {
            "alias-not-resolved": (
                "                mapped = reconciles.get(raw)\n                if isinstance(mapped, str) and mapped in listed and mapped != identity:\n                    targets.append(mapped)\n",
                "                mapped = None\n",
                lambda module: "AMBIGUOUS_IDENTITY" in e2_codes(module.select_graph, alias, self._HEAD),
            ),
            "task-read-from-the-bytes": (
                "        for record in _task_records(records, task_id)\n        if not record.unreadable and not _text_broken(record)\n    ]\n    recon = snapshot.recons.get(task_id)\n",
                "        for record in _task_records(records, task_id)\n        if not record.unreadable and not _text_broken(record) and b'\"task_id\"' in record.raw\n    ]\n    recon = snapshot.recons.get(task_id)\n",
                lambda module: "AMBIGUOUS_IDENTITY" in e2_codes(module.select_graph, inherited, self._HEAD),
            ),
            "list-is-not-an-arc": (
                "        if identity and identity == remaining:\n            targets.extend(item for item in retires if item in listed and item != identity)\n",
                "",
                lambda module: "AMBIGUOUS_IDENTITY" in e2_codes(module.select_graph, listed, self._HEAD),
            ),
            "collision-travels-from-any-path": (
                "            for node in group:\n                path_tasks.update(_tasks_of_body(node.role, path, node.body))\n        else:\n            continue\n",
                "            for node in group:\n                path_tasks.update(_tasks_of_body(node.role, path, node.body))\n        else:\n            for node in group:\n                path_tasks.update(_tasks_of_body(node.role, path, node.body))\n",
                lambda module: e2_codes(module.select_graph, excluded, self._HEAD) == set(),
            ),
            "identical-copies-are-two-bodies": (
                "            identical\n            or (\n",
                "            (\n",
                lambda module: e2_codes(module.select_graph, copies, self._HEAD) == set(),
            ),
            "task-of-a-collision-read-from-the-bytes": (
                '            for record in snapshot.records:\n                if record.path == path and record.task_id and record.task_id != "UNSCOPED":\n                    path_tasks.add(record.task_id)\n',
                "",
                lambda module: "AMBIGUOUS_IDENTITY" in e2_codes(module.select_graph, sibling, self._HEAD),
            ),
            "any-file-of-the-reconciliation-directory": (
                "                if owner is None or owner not in manifest_tasks:\n                    continue\n",
                "",
                lambda module: module.select_graph(stray)["entries"]["E3"][self._CONVENTIONAL]["findings"] == [],
            ),
            "declared-manifest-read-as-a-record": (
                '        declared_manifest = members and node.role == "manifest"\n',
                "        declared_manifest = False\n",
                lambda module: "UNREADABLE_JSON"
                in {
                    item["code"]
                    for item in module.select_graph(declared)["entries"]["E3"][self._CONVENTIONAL]["findings"]
                },
            ),
            "inventory-only-under-evidence": (
                "    names = {node.path for node in nodes}\n",
                '    names = {node.path for node in nodes if _below(node.path, "reports/evidence")}\n',
                lambda module: "MANIFEST_UNLISTED" in e1_codes(module.select_graph, elsewhere),
            ),
            "member-outside-evidence-not-read": (
                "    if unread_members:\n",
                "    if False:\n",
                lambda module: "UNREADABLE_JSON" in e1_codes(module.select_graph, unread),
            ),
            "member-of-another-directory-present": (
                "            if member not in present_norm or _path_parent(member) != directory:\n",
                "            if member not in present_norm:\n",
                lambda module: "MANIFEST_MISSING" in e1_codes(module.select_graph, other_gate),
            ),
            "proof-ignored": (
                "    if proof_unusable:\n        findings.append(_finding(task_id, \"RECONCILIATION_ABSENT\", entry))\n",
                "",
                lambda module: "RECONCILIATION_ABSENT" in e1_codes(module.select_graph, proofless),
            ),
            "non-finite-number-loaded": (
                "            parse_float=_finite_float,\n",
                "",
                lambda module: "UNREADABLE_JSON" in e1_codes(module.select_graph, infinite),
            ),
            "any-name-is-a-reconciliation": (
                "    if not _recon_task(task_id):\n        return _missing_recon(task_id)\n    relative = f\"{RECON_DIR}/{task_id}.json\"\n    found = [node for node in nodes if node.path == relative]\n",
                "    relative = f\"{RECON_DIR}/{task_id}.json\"\n    found = [node for node in nodes if node.path == relative]\n",
                lambda module: "RECONCILIATION_ABSENT" in e1_codes(module.select_graph, other_name),
            ),
            "root-parent-is-a-dot": (
                "        allowed = {path for path in listed if _path_parent(path) == directory}\n",
                "        allowed = {path for path in listed if str(Path(path).parent) == directory}\n",
                root_member_is_read,
            ),
        }

    def test_mutations_of_the_prereview_rules_are_detected(self) -> None:
        """Removing one rule this RED adds breaks the property that rule gives.

        Each mutation is one replacement in the source of the production
        script. The property holds on the script and fails on the mutated
        copy. The replaced text must exist exactly once.
        """
        source = SCRIPT.read_text(encoding="utf-8")
        subject = self._module()
        seen = 0
        for name, (removed, replacement, holds) in self._prereview_probes().items():
            seen += 1
            with self.subTest(mutation=name):
                self.assertEqual(1, source.count(removed), name)
                self.assertTrue(holds(subject), name)  # type: ignore[operator]
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(source.replace(removed, replacement), encoding="utf-8")
                    label = "validate_current_evidence_head_prereview_" + name.replace("-", "_")
                    mutated = self._load_script(script, label)
                    try:
                        self.assertFalse(holds(mutated), name)  # type: ignore[operator]
                    finally:
                        sys.modules.pop(label, None)
        self.assertEqual(15, seen)


class E1UnlistedUnreadableTests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE (2026-12-01) option 1.

    Finding P5 of preventive review ``OCOR-DEV-REM-0068-8671263facba-pre``.
    On E1 class 16 is decided by the name, as on E3: a JSON name of the
    directory of a manifest that the manifest does not list, and an evidence
    JSON name in a directory no manifest covers, is ``MANIFEST_UNLISTED``
    whatever its body is, and an unreadable body adds ``UNREADABLE_JSON``.
    The production script is the subject and is not modified by this commit.
    The four rewritten green expectations are listed in
    ``E1_UNLISTED_UNREADABLE_GREEN_EXPECTATIONS_REWRITTEN``."""

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _codes = AssignedCycle1ClassTests._codes
    _signature = AssignedCycle1ClassTests._signature
    _bytes = AssignedCycle1ClassTests._bytes
    _manifest_bytes = AssignedCycle1ClassTests._manifest_bytes
    _graph = AssignedCycle1ClassTests._graph
    _entries = AssignedCycle1ClassTests._entries
    _load_script = AssignedCycle1ClassTests._load_script
    _tree_graph = AssignedCycle1PrereviewTests._tree_graph
    _pure_outcome = AssignedCycle1PrereviewTests._pure_outcome
    _RECON_DIR = AssignedCycle1PrereviewTests._RECON_DIR
    _G0 = "reports/evidence/G0"
    _HEAD = "reports/evidence/G0/a.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"
    # Option of OCOR-DEV-REM-0068-E1-UNLISTED-UNREADABLE this module implements.
    _OPTION = 1

    def test_decided_option_and_rewritten_expectations_are_listed(self) -> None:
        """The decided option names the green expectations it rewrites, before the production edit."""
        self.assertEqual(self._OPTION, E1_UNLISTED_UNREADABLE_OPTION)
        if self._OPTION == 1:
            self.assertEqual(
                (
                    "E3UnreadableManifestReformulationTests.test_cell_17_e1_stays_unreadable_json_on_the_task",
                    "OracleTests.test_nan_and_lone_surrogate_are_unreadable",
                    "ClosureOption1Tests.test_lone_surrogate_task_id_stays_out_of_the_emitted_json",
                    "RedesignOption1Tests.test_select_graph_presents_a_non_bytes_raw_as_unreadable",
                ),
                E1_UNLISTED_UNREADABLE_GREEN_EXPECTATIONS_REWRITTEN,
            )
            self.assertEqual(frozenset({"MANIFEST_UNLISTED", "UNREADABLE_JSON"}), expected_codes(17, "E1"))
        else:
            self.assertEqual((), E1_UNLISTED_UNREADABLE_GREEN_EXPECTATIONS_REWRITTEN)
            self.assertEqual(frozenset({"UNREADABLE_JSON"}), expected_codes(17, "E1"))
        self.assertEqual(51, len([(entry, class_id) for entry in ENTRIES for class_id in range(1, 18)]))

    def _extra_record(self, directory: str, body: str) -> Record:
        path = f"{directory}/extra.json"
        if body == "valid":
            return Record(path, literal=_document(TASK, f"{TASK}-extra", f"{TASK}-head"))
        if body == "truncated":
            return Record(path, None, unreadable=True)
        if body == "non-utf8":
            return Record(path, None, non_utf8=True)
        if body == "nan":
            return Record(path, None, nan_literal=True)
        return Record(path, literal=document_at_depth(12))

    def _name_model(self, covered: bool, listed: bool, body: str) -> set[str]:
        """Expected E1 codes for one more evidence JSON name. Standard library only."""
        codes: set[str] = set()
        unlisted = not covered or not listed
        if body != "valid":
            codes.add("UNREADABLE_JSON")
        if unlisted and (body == "valid" or self._OPTION == 1):
            codes.add("MANIFEST_UNLISTED")
        return codes

    def test_class_16_on_e1_for_an_unlisted_name(self) -> None:
        """The product of directory, listing and body for one more evidence JSON name.

        The name sits beside the listed head, in the directory of the
        manifest, listed or not, or in a directory no manifest covers. Its
        body is a valid successor of the head, truncated, not UTF-8, a NaN
        literal, or past depth 11. The reference selector follows the model
        of the decided option, and the CLI and the pure entry equal the
        reference selector: status, triples and heads. E3 of the manifest
        does not change with the option: an unlisted name is
        ``MANIFEST_UNLISTED`` whatever its body is, and a listed unreadable
        member is ``UNREADABLE_JSON``.
        """
        head = Record(_path("head.json"), literal=_document(TASK, f"{TASK}-head"))
        bodies = ("valid", "truncated", "non-utf8", "nan", "depth-12")
        placements = (("covered", True), ("covered", False), ("uncovered", False))
        seen = 0
        for (placement, listed), body in itertools.product(placements, bodies):
            seen += 1
            covered = placement == "covered"
            directory = self._G0 if covered else "reports/evidence/G1"
            extra = self._extra_record(directory, body)
            names = ("head.json", "extra.json") if listed else ("head.json",)
            world = World((TASK,), (head, extra), (), (_manifest_for(names),))
            manifest_path = world.manifests[0].relative_path
            expected = evaluate(world, "E1")
            with self.subTest(placement=placement, listed=listed, body=body, entry="oracle"):
                self.assertEqual(self._name_model(covered, listed, body), {item.code for item in expected.findings}, expected)
                self.assertEqual({TASK}, {item.task_id for item in expected.findings} or {TASK})
                if not expected.findings:
                    self.assertEqual(((TASK, f"{TASK}-extra"),), expected.validated_heads)
            with self.subTest(placement=placement, listed=listed, body=body, entry="E1"):
                self.assertEqual(expected, _production(world, "E1"))
            entries = self._entries(self._tree_graph(world))
            with self.subTest(placement=placement, listed=listed, body=body, entry="pure"):
                self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]
            with self.subTest(placement=placement, listed=listed, body=body, entry="E3"):
                e3 = evaluate(world, "E3", None, manifest_path)
                wanted: set[str] = set()
                if covered and not listed:
                    wanted.add("MANIFEST_UNLISTED")
                if covered and listed and body != "valid":
                    wanted.add("UNREADABLE_JSON")
                self.assertEqual(wanted, {item.code for item in e3.findings}, e3)
                self.assertEqual(e3, _production(world, "E3"))
                self.assertEqual(e3, self._pure_outcome(entries["E3"][manifest_path]))  # type: ignore[index]
        self.assertEqual(len(placements) * len(bodies), seen)
        # A raw that is not bytes has no file: the pure entry alone.
        for placement, listed in placements:
            covered = placement == "covered"
            directory = self._G0 if covered else "reports/evidence/G1"
            names = ("a.json", "extra.json") if listed else ("a.json",)
            graph = self._graph(
                [(self._HEAD, self._bytes(TASK, "A")), (f"{directory}/extra.json", "not-bytes")],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(names))],
            )
            with self.subTest(placement=placement, listed=listed, body="non-bytes"):
                projected = self._entries(graph)["E1"]
                self.assertEqual(self._name_model(covered, listed, "non-bytes"), self._codes(projected), projected)  # type: ignore[arg-type]
                self.assertEqual({}, projected["validated_heads"])  # type: ignore[index]

    def _relation_graphs(self) -> Iterator[tuple[str, dict[str, object]]]:
        """Graphs with one or two manifests of one directory and one more name in any state."""
        states: dict[str, object | None] = {
            "absent": None,
            "valid": self._bytes(TASK, "B", "A"),
            "listing": self._manifest_bytes(("a.json",)),
            "truncated": b"{\n",
            "non-bytes": "not-bytes",
        }
        directories = (self._G0, "reports/local", self._RECON_DIR)
        for directory, (state, body), collection, listed, second in itertools.product(
            directories, states.items(), ("records", "manifests", "reconciliations"), (False, True), (False, True)
        ):
            requested = f"{directory}/MANIFEST.json" if directory == self._G0 else f"{directory}/index.json"
            names = ["a.json"] if directory == self._G0 else []
            if listed:
                names.append("b.json")
            if second:
                names.append("notes.json")
            manifests: list[tuple[str, object]] = [(requested, self._manifest_bytes(names))]
            if directory != self._G0:
                manifests.append((self._CONVENTIONAL, self._manifest_bytes(("a.json",))))
            if second:
                manifests.append((f"{directory}/notes.json", self._manifest_bytes(())))
            graph = self._graph([(self._HEAD, self._bytes(TASK, "A"))], manifests=manifests)
            if body is not None:
                graph[collection].append({"path": f"{directory}/b.json", "raw": body})  # type: ignore[attr-defined]
            yield f"{directory}/{state}/{collection}/listed={listed}/second={second}", graph

    def test_e1_carries_what_e3_gives_to_a_manifest(self) -> None:
        """E1 and E3 of one graph, for every manifest the graph presents.

        E1 is never ``PASS`` when E3 of a manifest is ``FAIL``. With option 1
        every code E3 gives to a manifest is also on E1, so the sentence of
        the contract that E1 already admits every manifest holds for the
        codes. With option 2 the one written difference stays: E1 reads the
        body of an unlisted name, so where E3 says ``MANIFEST_UNLISTED`` for
        a name whose body is unreadable E1 says ``UNREADABLE_JSON``.
        """
        seen = 0
        failures: list[str] = []
        for label, graph in self._relation_graphs():
            seen += 1
            entries = self._entries(graph)
            e1 = self._codes(entries["E1"])  # type: ignore[arg-type]
            for manifest, payload in entries["E3"].items():  # type: ignore[union-attr]
                e3 = self._codes(payload)
                if e3 and entries["E1"]["status"] == "PASS":  # type: ignore[index]
                    failures.append(f"{label}: E1 PASS hides E3 of {manifest}: {sorted(e3)}")
                missing = e3 - e1
                if self._OPTION == 2 and missing == {"MANIFEST_UNLISTED"} and "UNREADABLE_JSON" in e1:
                    missing = set()
                if missing:
                    failures.append(f"{label}: E1 lacks {sorted(missing)} of {manifest}")
        self.assertEqual(3 * 5 * 3 * 2 * 2, seen)
        self.assertEqual([], failures, failures[:8])

    def test_rule_of_the_decided_option_is_observable(self) -> None:
        """A mutation of the rule the decided option fixes breaks the property that rule gives."""
        source = SCRIPT.read_text(encoding="utf-8")
        unlisted = self._graph(
            [(self._HEAD, self._bytes(TASK, "A")), (f"{self._G0}/extra.json", b"{\n")],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
        )
        uncovered = self._graph(
            [(self._HEAD, self._bytes(TASK, "A")), ("reports/evidence/G1/extra.json", b"{\n")],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
        )
        wanted = ["MANIFEST_UNLISTED", "UNREADABLE_JSON"] if self._OPTION == 1 else ["UNREADABLE_JSON"]

        def holds(module, graph: dict[str, object]) -> bool:  # type: ignore[no-untyped-def]
            findings = module.select_graph(graph)["entries"]["E1"]["findings"]
            return sorted(item["code"] for item in findings) == wanted

        probes = {
            "class-16-skips-an-unreadable-record": (
                "            if _path_parent(record.path) != directory:\n                continue\n            if _posix_norm(record.path) not in listed:\n",
                "            if _path_parent(record.path) != directory or record.unreadable or _text_broken(record):\n                continue\n            if _posix_norm(record.path) not in listed:\n",
                unlisted,
            ),
            "uncovered-directory-skips-an-unreadable-record": (
                '            if not record.path.startswith("reports/evidence/"):\n                continue\n            if _path_parent(record.path) not in covered:\n',
                '            if not record.path.startswith("reports/evidence/"):\n                continue\n            if record.unreadable or _text_broken(record):\n                continue\n            if _path_parent(record.path) not in covered:\n',
                uncovered,
            ),
        }
        subject = self._module()
        seen = 0
        for name, (removed, replacement, graph) in probes.items():
            seen += 1
            with self.subTest(mutation=name):
                self.assertEqual(1, source.count(removed), name)
                self.assertTrue(holds(subject, graph), name)
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(source.replace(removed, replacement), encoding="utf-8")
                    label = "validate_current_evidence_head_option_" + name.replace("-", "_")
                    mutated = self._load_script(script, label)
                    try:
                        self.assertFalse(holds(mutated, graph), name)
                    finally:
                        sys.modules.pop(label, None)
        self.assertEqual(2, seen)


class AssignedCycle2PrereviewTests(unittest.TestCase):
    """RED for preventive review ``OCOR-DEV-REM-0068-1dc956b71ccd-pre`` of assigned cycle 2.

    The review returned six blocking findings on HEAD
    ``1dc956b71ccdb01342a513bd2747bf61a405e828``, all on the production script,
    which assigned cycle 2 had left unchanged. This class closes by class the
    five that do not depend on a decision. The production script is the
    subject and is not modified by this commit.
    ``ASSIGNED_CYCLE2_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN`` is empty: no
    green expectation of an earlier cycle changes. One mutation probe of
    assigned cycle 1 follows the new text of the script, and the reference
    outcome of one world of a cycle-0 repair test gains one code: both are
    named in the constants of this module.

    What E1 admits when the state cannot name the completed set is the open
    request OCOR-DEV-REM-0068-E1-UNREADABLE-STATE. No test of this class
    depends on it: every world here has a readable completed set.

    Each test is a generated product, a comparison with the reference
    selector or with the pure entry, or a property, with a positive and a
    negative control.
    """

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _codes = AssignedCycle1ClassTests._codes
    _signature = AssignedCycle1ClassTests._signature
    _bytes = AssignedCycle1ClassTests._bytes
    _manifest_bytes = AssignedCycle1ClassTests._manifest_bytes
    _recon_bytes = AssignedCycle1ClassTests._recon_bytes
    _graph = AssignedCycle1ClassTests._graph
    _entries = AssignedCycle1ClassTests._entries
    _load_script = AssignedCycle1ClassTests._load_script
    _tree_graph = AssignedCycle1PrereviewTests._tree_graph
    _pure_outcome = AssignedCycle1PrereviewTests._pure_outcome
    _G0 = "reports/evidence/G0"
    _HEAD = "reports/evidence/G0/a.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"
    _RECON_DIR = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation"
    _RECON = "reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/OCOR-DEV-0099.json"
    _STATE = "reports/development/EXECUTION_STATE.json"

    def test_constants_of_this_red_are_named_before_the_production_edit(self) -> None:
        """No green expectation is rewritten. The realigned probe and the extended reference outcome are named."""
        self.assertEqual((), ASSIGNED_CYCLE2_PREREVIEW_GREEN_EXPECTATIONS_REWRITTEN)
        self.assertEqual(
            ("E1UnlistedUnreadableTests.test_rule_of_the_decided_option_is_observable",),
            ASSIGNED_CYCLE2_PREREVIEW_PROBE_ANCHORS_REALIGNED,
        )
        self.assertEqual(
            ("RepairCycle1Tests.test_alias_must_name_a_listed_distinct_record",),
            ASSIGNED_CYCLE2_PREREVIEW_REFERENCE_OUTCOMES_EXTENDED,
        )
        self.assertEqual(16, len(CYCLE2_PREREVIEW_FIXED_RECON_CELLS))
        source = Path(__file__).read_text(encoding="utf-8")
        body = source.split("def test_alias_must_name_a_listed_distinct_record", 1)[1].split(
            "def test_reconciliation_rejects_an_extraneous_branch", 1
        )[0]
        # The assertions written in that test stay as cycle 0 left them.
        self.assertIn('self.assertIn("SUPERSEDES_UNRESOLVED", {item.code for item in rejected.findings})', body)
        self.assertIn('self.assertNotEqual("PASS", rejected.status)', body)

    # P1. A read that fails on a name the tree has is not absence.

    def _write_tree(self, root: Path, recon: bytes | None) -> None:
        _write(root / self._STATE, (json.dumps({"completed_evidence_tasks": [TASK]}) + "\n").encode("utf-8"))
        _write(root / self._HEAD, self._bytes(TASK, "A"))
        _write(root / self._CONVENTIONAL, self._manifest_bytes(("a.json",)))
        if recon is not None:
            _write(root / self._RECON, recon)

    def _cli(self, root: Path, *args: str) -> tuple[int, Outcome]:
        completed = _run(root, ["--root", str(root), *args])
        self.assertTrue(completed.stdout, completed.stderr[-500:])
        return completed.returncode, self._pure_outcome(json.loads(completed.stdout))

    def _reference_without_a_body(self) -> tuple[Outcome, Outcome]:
        """The pure entry on the same graph, with the reconciliation presented without bytes."""
        graph = self._graph(
            [(self._HEAD, self._bytes(TASK, "A"))],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
            reconciliations=[(self._RECON, "not-bytes")],
        )
        entries = self._entries(graph)
        return self._pure_outcome(entries["E1"]), self._pure_outcome(entries["E2"][self._HEAD])  # type: ignore[arg-type,index]

    def _unreadable_reconciliations(self) -> dict[str, object]:
        """Each entry turns the reconciliation name of a tree into one that is there and gives no bytes."""

        def mode_000(path: Path) -> None:
            path.chmod(0o000)

        def directory(path: Path) -> None:
            path.unlink()
            path.mkdir()

        def dangling_link(path: Path) -> None:
            path.unlink()
            os.symlink("nowhere", path)

        def link_loop(path: Path) -> None:
            path.unlink()
            os.symlink(path.name, path)

        def fifo(path: Path) -> None:
            path.unlink()
            os.mkfifo(path)

        return {
            "mode-000": mode_000,
            "directory": directory,
            "dangling-link": dangling_link,
            "link-loop": link_loop,
            "fifo": fifo,
        }

    def test_reconciliation_that_is_there_and_gives_no_bytes_is_not_absent(self) -> None:
        """The worktree scan and the pure entry agree on a reconciliation without bytes.

        The head is canonical and needs no alias, so an absent reconciliation
        is ``PASS`` and a valid one is ``PASS``: the two controls. A name that
        is there and cannot be read as a regular file is class 12,
        ``RECONCILIATION_ABSENT``, as a node the explicit graph presents
        without a body. A read error is never absence. Root cannot prove the
        mode.
        """
        if os.geteuid() == 0:
            self.fail("permission modes are not proved as root")
        valid = self._recon_bytes("A", self._HEAD)
        wanted_e1, _wanted_e2 = self._reference_without_a_body()
        self.assertEqual("FAIL", wanted_e1.status)
        self.assertEqual({(TASK, "RECONCILIATION_ABSENT")}, {(item.task_id, item.code) for item in wanted_e1.findings})
        for label, recon in (("absent", None), ("valid", valid)):
            with self.subTest(control=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, recon)
                code, outcome = self._cli(root)
                self.assertEqual((0, "PASS", ((TASK, "A"),)), (code, outcome.status, outcome.validated_heads), outcome)
        seen = 0
        for label, spoil in self._unreadable_reconciliations().items():
            seen += 1
            with self.subTest(reconciliation=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, valid)
                target = root / self._RECON
                spoil(target)  # type: ignore[operator]
                try:
                    code, outcome = self._cli(root)
                finally:
                    if not target.is_symlink() and target.is_file():
                        target.chmod(0o644)
                self.assertEqual(1, code, outcome)
                self.assertEqual(wanted_e1, outcome)
        self.assertEqual(5, seen)

    def test_git_tree_entry_that_gives_no_blob_is_not_an_absent_reconciliation(self) -> None:
        """E2 on a commit: the reconciliation name is in the tree and no blob can be read.

        A tree at that name, and a read of the blob that fails, are class 12.
        A listing of that name that fails is not absence either. The absent
        name and the valid blob stay ``PASS``.
        """
        module = self._module()
        valid = self._recon_bytes("A", self._HEAD)
        _wanted_e1, wanted_e2 = self._reference_without_a_body()
        self.assertEqual({(TASK, "RECONCILIATION_ABSENT")}, {(item.task_id, item.code) for item in wanted_e2.findings})

        def e2(root: Path) -> tuple[int, Outcome]:
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            return self._cli(root, "--execution-commit", commit, "--record", self._HEAD)

        for label, recon in (("absent", None), ("valid", valid)):
            with self.subTest(control=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, recon)
                _commit(root)
                code, outcome = e2(root)
                self.assertEqual((0, "PASS", ((TASK, "A"),)), (code, outcome.status, outcome.validated_heads), outcome)
        with self.subTest(reconciliation="tree-at-the-name"), tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_tree(root, None)
            _write(root / self._RECON / "inner.json", valid)
            _commit(root)
            code, outcome = e2(root)
            self.assertEqual(1, code, outcome)
            self.assertEqual(wanted_e2, outcome)
        real_run = subprocess.run
        for label, failing in (("blob-read-fails", "cat-file"), ("name-listing-fails", "ls-tree")):
            with self.subTest(reconciliation=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, valid)
                _commit(root)
                commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
                calls: list[list[str]] = []

                def run(command, *args, _failing=failing, _calls=calls, **kwargs):  # type: ignore[no-untyped-def]
                    words = [str(item) for item in command]
                    names_the_file = any(item.endswith(self._RECON) for item in words)
                    if names_the_file and _failing in words and "-r" not in words:
                        _calls.append(words)
                        return subprocess.CompletedProcess(command, 128, b"", b"fatal: injected")
                    return real_run(command, *args, **kwargs)

                module.subprocess.run = run
                try:
                    status, findings, heads = module.evaluate(module.Store(root, commit), "E2", self._HEAD, None)
                finally:
                    module.subprocess.run = real_run
                self.assertTrue(calls, "the injected failure was never reached")
                self.assertEqual("FAIL", status, findings)
                self.assertEqual({(TASK, "RECONCILIATION_ABSENT")}, {(item["task_id"], item["code"]) for item in findings})
                self.assertEqual({}, heads)

    def test_presence_in_a_memory_tree_is_the_key(self) -> None:
        """``read_present`` on an explicit tree: a key is present with its bytes, any other name is absent."""
        module = self._module()
        store = module.Store(Path("."), None, {self._RECON: b"{}", "a//b.json": b"x"})
        self.assertEqual((True, b"{}"), store.read_present(self._RECON))
        self.assertEqual((True, b"x"), store.read_present("a/b.json"))
        self.assertEqual((False, None), store.read_present(self._RECON + ".missing"))

    def test_name_the_system_cannot_express_is_absent_and_never_raises(self) -> None:
        """A name with an embedded NUL, or with a surrogate no encoding carries, is in no tree.

        Every method of the store answers without raising, on the worktree and
        on a commit. E3 of such a manifest path is ``UNREADABLE_JSON`` on
        ``UNSCOPED``, as for any manifest that is not there.
        """
        module = self._module()
        names = ("reports/evidence/G0/MANI\x00FEST.json", "reports/evi\x00dence/G0/MANIFEST.json", "reports/evidence/G0/\ud800.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_tree(root, None)
            _commit(root)
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            seen = 0
            for name, transport in itertools.product(names, ("worktree", "commit")):
                seen += 1
                with self.subTest(name=ascii(name), transport=transport):
                    store = module.Store(root, commit if transport == "commit" else None)
                    self.assertIsNone(store.read(name))
                    present, body = store.read_present(name)
                    self.assertIsNone(body)
                    if transport == "worktree":
                        self.assertFalse(present)
                    directory = str(PurePosixPath(name).parent)
                    self.assertNotIn(name, store.files(directory))
                    self.assertNotIn(name, store.list_dir(directory))
                    if transport == "worktree":
                        status, findings, heads = module.evaluate(module.Store(root, None), "E3", None, name)
                        self.assertEqual("FAIL", status)
                        self.assertEqual({("UNSCOPED", "UNREADABLE_JSON")}, {(item["task_id"], item["code"]) for item in findings})
                        self.assertEqual({}, heads)
            self.assertEqual(6, seen)

    # P1, the same class on the listing: an inspection that fails is not an empty tree.

    def _lenient_predicates(self):  # type: ignore[no-untyped-def]
        """``Path.is_file`` and ``Path.exists`` as a later interpreter writes them: every ``OSError`` is ``False``."""
        from unittest import mock

        def is_file(path: Path) -> bool:
            try:
                return os.path.isfile(path)
            except OSError:
                return False

        def exists(path: Path) -> bool:
            try:
                os.stat(path)
            except (OSError, ValueError):
                return False
            return True

        return mock.patch.multiple(Path, is_file=is_file, exists=exists)

    def test_inspection_does_not_depend_on_the_pathlib_predicates(self) -> None:
        """A directory whose names are listed and cannot be inspected is not ``PASS``.

        ``pathlib`` predicates differ between interpreter versions on which
        errors they swallow. With the predicates that swallow every
        ``OSError``, the scan still records the failed inspection: modes 400
        and 600 of the directory of the second head are ``UNREADABLE_JSON`` on
        the task, and mode 700, the control, exposes both heads. Root cannot
        prove the modes.
        """
        if os.geteuid() == 0:
            self.fail("permission modes are not proved as root")
        module = self._module()
        head = Record("reports/evidence/G0/a.json", f"{TASK}-A")
        hidden = Record("reports/evidence/G0/hidden/b.json", f"{TASK}-B")
        manifests = (
            Manifest("reports/evidence/G0/MANIFEST.json", (ManifestEntry("a.json", TASK),)),
            Manifest("reports/evidence/G0/hidden/MANIFEST.json", (ManifestEntry("b.json", TASK),)),
        )
        world = World((TASK,), (head, hidden), (), manifests)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialise(root, world)
            hidden_dir = root / "reports" / "evidence" / "G0" / "hidden"
            try:
                for mode, exposed in ((0o700, True), (0o400, False), (0o600, False)):
                    for predicates in ("interpreter", "lenient"):
                        with self.subTest(mode=oct(mode), predicates=predicates):
                            hidden_dir.chmod(mode)
                            if predicates == "lenient":
                                with self._lenient_predicates():
                                    status, findings, heads = module.evaluate(module.Store(root, None), "E1", None, None)
                            else:
                                status, findings, heads = module.evaluate(module.Store(root, None), "E1", None, None)
                            self.assertEqual("FAIL", status, findings)
                            self.assertEqual({}, heads)
                            pairs = {(item["task_id"], item["code"]) for item in findings}
                            if exposed:
                                self.assertIn((TASK, "MULTIPLE_HEADS"), pairs)
                            else:
                                self.assertIn((TASK, "UNREADABLE_JSON"), pairs)
            finally:
                hidden_dir.chmod(0o755)

    def test_name_that_cannot_be_inspected_is_on_e1_as_on_e3(self) -> None:
        """A link that loops in a gate directory: E3 of the manifest and E1 both refuse.

        The inspection of that name fails with an error that is not absence.
        E3 gives ``UNREADABLE_JSON``, and E1 carries it. Without the link the
        same tree is ``PASS`` on both. A link that leads nowhere is a name
        without a file and stays ``PASS``.
        """
        seen = 0
        for label, target, refused in (("none", None, False), ("dangling", "nowhere", False), ("loop", "loop", True)):
            seen += 1
            with self.subTest(link=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, None)
                if target is not None:
                    os.symlink(target, root / self._G0 / "loop")
                e3_code, e3 = self._cli(root, "--manifest", self._CONVENTIONAL)
                e1_code, e1 = self._cli(root)
                if refused:
                    self.assertEqual((1, "FAIL"), (e3_code, e3.status), e3)
                    self.assertEqual({"UNREADABLE_JSON"}, {item.code for item in e3.findings})
                    self.assertEqual((1, "FAIL"), (e1_code, e1.status), e1)
                    self.assertEqual({(TASK, "UNREADABLE_JSON")}, {(item.task_id, item.code) for item in e1.findings})
                    self.assertEqual((), e1.validated_heads)
                else:
                    self.assertEqual((0, "PASS"), (e3_code, e3.status), e3)
                    self.assertEqual((0, "PASS", ((TASK, "A"),)), (e1_code, e1.status, e1.validated_heads), e1)
        self.assertEqual(3, seen)

    # P2. An error of the acquisition is a field of the snapshot, never a record under a name.

    def test_enumeration_error_does_not_depend_on_a_member_name(self) -> None:
        """E3 with a failed inspection, for every name the listed member can have.

        The member is a readable record the manifest lists. Whatever its name
        is, a failed inspection of the directory is ``UNREADABLE_JSON`` and the
        outcome is the same as with any other name. The error comes from a
        link that loops, on the command line, and from the store, in the
        process. Without an error every name is ``PASS``.
        """
        module = self._module()
        names = ("record.json", ".enumeration.json", "enumeration.json", "MANIFEST.copy.json")
        outcomes: dict[tuple[str, str], set[tuple[str, tuple[tuple[str, str], ...]]]] = {}
        seen = 0
        for name, listed in itertools.product(names, (True, False)):
            seen += 1
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                _write(root / self._G0 / name, self._bytes(TASK, "A"))
                _write(root / self._CONVENTIONAL, self._manifest_bytes((name,) if listed else ()))
                with self.subTest(name=name, listed=listed, error="none"):
                    code, clean = self._cli(root, "--manifest", self._CONVENTIONAL)
                    wanted = set() if listed else {"MANIFEST_UNLISTED"}
                    self.assertEqual(wanted, {item.code for item in clean.findings}, clean)
                    self.assertEqual(0 if listed else 1, code)
                store = module.Store(root, None)
                store.enumeration_errors.append(self._G0)
                status, findings, heads = module.evaluate(store, "E3", None, self._CONVENTIONAL)
                with self.subTest(name=name, listed=listed, error="store"):
                    self.assertEqual("FAIL", status, findings)
                    self.assertIn("UNREADABLE_JSON", {item["code"] for item in findings})
                    self.assertEqual({}, heads)
                outcomes.setdefault(("store", str(listed)), set()).add(
                    (status, tuple(sorted((item["task_id"], item["code"]) for item in findings)))
                )
                os.symlink("loop", root / self._G0 / "loop")
                code, looped = self._cli(root, "--manifest", self._CONVENTIONAL)
                with self.subTest(name=name, listed=listed, error="link-loop"):
                    self.assertEqual(1, code, looped)
                    self.assertIn("UNREADABLE_JSON", {item.code for item in looped.findings}, looped)
                outcomes.setdefault(("link-loop", str(listed)), set()).add(
                    (looped.status, tuple(sorted((item.task_id, item.code) for item in looped.findings)))
                )
        self.assertEqual(len(names) * 2, seen)
        for key, found in outcomes.items():
            with self.subTest(same_outcome_for_every_name=key):
                self.assertEqual(1, len(found), found)

    def test_acquisition_presents_only_names_of_the_tree(self) -> None:
        """No record of a snapshot is a name the tree does not have, with or without an error.

        The error of a listing is the field ``enumeration_error``. The records
        of an acquisition are a subset of the names the listing gave.
        """
        module = self._module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_tree(root, None)
            for failed in (False, True):
                with self.subTest(acquisition="E3", failed=failed):
                    store = module.Store(root, None)
                    if failed:
                        store.enumeration_errors.append(self._G0)
                    snapshot = module._acquire_e3(store, self._CONVENTIONAL)
                    self.assertIs(failed, getattr(snapshot, "enumeration_error", None))
                    self.assertLessEqual({record.path for record in snapshot.records}, set(store.list_dir(self._G0)))
                with self.subTest(acquisition="full", failed=failed):
                    store = module.Store(root, None)
                    if failed:
                        store.enumeration_errors.append("reports/evidence")
                    snapshot = module._acquire_full(store)
                    self.assertIs(failed, getattr(snapshot, "enumeration_error", None))
                    self.assertLessEqual({record.path for record in snapshot.records}, set(snapshot.files))
                    status, findings, heads = module._decide(snapshot, "E1", None, None)
                    if failed:
                        self.assertEqual("FAIL", status)
                        self.assertEqual({(TASK, "UNREADABLE_JSON")}, {(item["task_id"], item["code"]) for item in findings})
                        self.assertEqual({}, heads)
                    else:
                        self.assertEqual(("PASS", [], {TASK: "A"}), (status, findings, heads))

    # P3. Every pair of the reconciles map designates a listed record.

    def _pair_worlds(self) -> Iterator[tuple[str, World, str, bool]]:
        """Worlds with one chain and one reconciliation. The flag says whether a pair designates no listed record."""
        old = _record("a.json", f"{TASK}-a")
        head = _record("b.json", f"{TASK}-b", f"{TASK}-a")
        digest = _sha256(record_bytes(old))
        pairs: dict[str, tuple[tuple[tuple[str, str], ...], bool]] = {
            "no-pair": ((), False),
            "path-to-its-identity": (((old.path, f"{TASK}-a"),), False),
            "head-path-to-its-identity": (((head.path, f"{TASK}-b"),), False),
            "digest-to-its-identity": (((f"{old.path}@sha256:{digest}", f"{TASK}-a"),), False),
            "free-string-to-a-listed-identity": ((("old-string", f"{TASK}-a"),), False),
            "path-to-an-unlisted-identity": (((old.path, "ghost"),), True),
            "free-string-to-an-unlisted-identity": ((("old-string", "ghost"),), True),
            "commit-to-an-unlisted-identity": ((("c" * 40, "ghost"),), True),
            "empty-value": (((old.path, ""),), True),
            "empty-key": ((("", f"{TASK}-a"),), True),
            "one-listed-one-unlisted": (((old.path, f"{TASK}-a"), ("old-string", "ghost")), True),
        }
        for label, (reconciles, bad) in pairs.items():
            recon = Reconciliation(TASK, f"{TASK}-b", (), reconciles, head.path)
            yield f"chain/{label}", _world((old, head), (recon,)), head.path, bad
        walked = _record("b.json", f"{TASK}-b", "old-string")
        for label, value, bad in (("listed", f"{TASK}-a", False), ("unlisted", "ghost", True)):
            recon = Reconciliation(TASK, f"{TASK}-b", (f"{TASK}-a",), (("old-string", value),), walked.path)
            yield f"walked/{label}", _world((old, walked), (recon,)), walked.path, bad
        bare = Record(old.path, None, None, "a" * 40)
        linked = _record("next.json", f"{TASK}-next", bare.path)
        recon = Reconciliation(TASK, f"{TASK}-next", (f"{TASK}-old",), ((bare.path, f"{TASK}-old"),), linked.path)
        yield "assigned-identity/listed-by-the-pair", _world((bare, linked), (recon,)), linked.path, False

    def test_every_pair_of_reconciles_designates_a_listed_record(self) -> None:
        """The product of pairs, on the reference selector, on the pure entry, and on the command line.

        The value of a pair is the canonical identity of a listed record of
        the task, the one a record carries or the one the pair itself assigns
        to a record without ``record_id``. A pair whose value is not one, and
        a pair with an empty key or an empty value, is
        ``RECONCILIATION_UNLISTED``, whether or not an arc walks it. The key
        may be any string. A pair an arc walks to an unlisted identity keeps
        ``SUPERSEDES_UNRESOLVED`` too.
        """
        seen = 0
        for label, world, focus, bad in self._pair_worlds():
            seen += 1
            expected = evaluate(world, "E1")
            with self.subTest(world=label, entry="oracle"):
                codes = {item.code for item in expected.findings}
                if bad:
                    self.assertIn("RECONCILIATION_UNLISTED", codes, expected)
                    self.assertEqual((), expected.validated_heads)
                    walked_unlisted = label == "walked/unlisted"
                    self.assertEqual(
                        {"RECONCILIATION_UNLISTED", "SUPERSEDES_UNRESOLVED"} if walked_unlisted else {"RECONCILIATION_UNLISTED"},
                        codes,
                    )
                else:
                    self.assertEqual(("PASS", ()), (expected.status, expected.findings), expected)
                    self.assertEqual(1, len(expected.validated_heads))
            with self.subTest(world=label, entry="E1"):
                self.assertEqual(expected, _production(world, "E1"))
            with self.subTest(world=label, entry="E2"):
                self.assertEqual(evaluate(world, "E2", focus), _production(world, "E2", focus))
            entries = self._entries(self._tree_graph(world))
            with self.subTest(world=label, entry="pure"):
                self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]
                self.assertEqual(evaluate(world, "E2", focus), self._pure_outcome(entries["E2"][focus]))  # type: ignore[index]
        self.assertEqual(11 + 2 + 1, seen)

    def test_value_of_a_key_two_records_receive_is_judged_as_the_others(self) -> None:
        """A key that two records without ``record_id`` receive assigns nothing, and its value is still judged.

        The head is canonical and the reconciliation is otherwise sufficient.
        The key is ``AMBIGUOUS_IDENTITY``, the two records left without
        identity are ``RECONCILIATION_ABSENT``, and the value, which is the
        identity of no listed record, is ``RECONCILIATION_UNLISTED``: the rule
        of the pairs has no exception.
        """
        head = _record("head.json", f"{TASK}-head")
        first = Record(_path("x.json"), None, None, "b" * 40)
        second = Record(_path("y.json"), None, None, "b" * 40)
        recon = Reconciliation(TASK, f"{TASK}-head", (), (("b" * 40, f"{TASK}-shared"),), head.path)
        world = _world((head, first, second), (recon,))
        expected = evaluate(world, "E1")
        self.assertEqual(
            {"AMBIGUOUS_IDENTITY", "RECONCILIATION_ABSENT", "RECONCILIATION_UNLISTED"},
            {item.code for item in expected.findings},
            expected,
        )
        self.assertEqual(expected, _production(world, "E1"))
        self.assertEqual(expected, self._pure_outcome(self._entries(self._tree_graph(world))["E1"]))  # type: ignore[arg-type]

    # P4. A collision on the requested manifest, or on a member it lists, counts wherever the manifest is.

    def _placed(self, directory: str, subject: str) -> tuple[str, dict[str, object]]:
        requested = f"{directory}/index.json" if directory else "index.json"
        member = f"{directory}/m.json" if directory else "m.json"
        listing = self._manifest_bytes(("m.json",))
        revised = (json.dumps({"artifacts": [{"path": "m.json", "task_id": TASK}], "revision": 2}, sort_keys=True) + "\n").encode("utf-8")
        manifests: list[tuple[str, object]] = [(requested, listing)]
        records: list[tuple[str, object]] = [(member, self._bytes(TASK, "M"))]
        if subject == "manifest-two-bodies":
            manifests.append((requested, revised))
        elif subject == "manifest-twice":
            manifests.append((requested, listing))
        elif subject == "manifest-and-non-bytes":
            manifests.append((requested, "not-bytes"))
        elif subject == "member-two-bodies":
            records.append((member, self._bytes(TASK, "N")))
        elif subject == "member-twice":
            records.append((member, self._bytes(TASK, "M")))
        elif subject == "member-and-truncated":
            records.append((member, b"{\n"))
        elif subject != "single":
            raise ValueError(subject)
        return requested, self._graph(records, manifests=manifests, completed=())

    def test_collision_on_the_requested_manifest_counts_wherever_it_is(self) -> None:
        """E3 of one manifest, for every place the manifest can be and every repeated presentation.

        The requested manifest, or the member it lists in its directory, is
        presented once, twice with the same bytes, with two bodies, or with a
        body that cannot be read. The projection does not depend on the
        directory: under ``reports/evidence``, outside it, in the
        reconciliation directory, in the root of the tree. One presentation
        is ``PASS`` everywhere. A repeated one is ``AMBIGUOUS_IDENTITY``
        everywhere, and an unreadable body adds ``UNREADABLE_JSON``.
        """
        directories = (self._G0, "reports/local", "reports", self._RECON_DIR, "")
        subjects = (
            "single",
            "manifest-two-bodies",
            "manifest-twice",
            "manifest-and-non-bytes",
            "member-two-bodies",
            "member-twice",
            "member-and-truncated",
        )
        seen = 0
        for subject in subjects:
            signatures: dict[str, tuple[str, tuple[str, ...]]] = {}
            for directory in directories:
                seen += 1
                requested, graph = self._placed(directory, subject)
                signatures[directory] = self._signature(self._entries(graph)["E3"][requested])  # type: ignore[index]
            reference = signatures[self._G0]
            with self.subTest(subject=subject, check="reference"):
                if subject == "single":
                    self.assertEqual(("PASS", ()), reference)
                else:
                    self.assertEqual("FAIL", reference[0])
                    self.assertIn("AMBIGUOUS_IDENTITY", reference[1])
                    unreadable = subject in {"manifest-and-non-bytes", "member-and-truncated"}
                    self.assertEqual(unreadable, "UNREADABLE_JSON" in reference[1], reference)
            for directory in directories:
                with self.subTest(subject=subject, directory=directory or "root"):
                    self.assertEqual(reference, signatures[directory])
        self.assertEqual(len(directories) * len(subjects), seen)

    # P5. The same bytes are read once for each role that reads them.

    def test_second_presentation_never_removes_a_code_of_the_first(self) -> None:
        """A listed member presented in one collection, and then also in another one.

        The product of the body, the collections and the order. A node
        presented as a manifest is read as a manifest, and a node presented as
        a record is read as a record, also when the bytes are the same. So the
        codes E3 gives to the manifest with both presentations contain the
        codes it gives with each one alone, and the repeated path is
        ``AMBIGUOUS_IDENTITY``. E1 carries every code E3 gives.
        """
        member = f"{self._G0}/member.json"
        bodies: dict[str, bytes] = {
            "record-shaped": self._bytes(TASK, "A"),
            "manifest-shaped": self._manifest_bytes(()),
            "truncated": b"{\n",
        }
        seen = 0
        for (label, body), first, second in itertools.product(bodies.items(), ("records", "manifests"), ("records", "manifests")):
            if first == second:
                continue
            seen += 1

            def graph_of(collections: Sequence[str], _body: bytes = body) -> dict[str, object]:
                graph = self._graph([], manifests=[(self._CONVENTIONAL, self._manifest_bytes(("member.json",)))])
                for collection in collections:
                    graph[collection].append({"path": member, "raw": _body})  # type: ignore[attr-defined]
                return graph

            alone = {name: self._codes(self._entries(graph_of((name,)))["E3"][self._CONVENTIONAL]) for name in (first, second)}  # type: ignore[index]
            both_entries = self._entries(graph_of((first, second)))
            both = self._codes(both_entries["E3"][self._CONVENTIONAL])  # type: ignore[index]
            with self.subTest(body=label, order=(first, second), check="single-role-model"):
                self.assertEqual(label == "truncated", "UNREADABLE_JSON" in alone["records"], alone)
                self.assertEqual(label != "manifest-shaped", "UNREADABLE_JSON" in alone["manifests"], alone)
            with self.subTest(body=label, order=(first, second), check="both"):
                self.assertIn("AMBIGUOUS_IDENTITY", both)
                self.assertLessEqual(alone[first] | alone[second], both, both_entries["E3"])
                self.assertLessEqual(both, self._codes(both_entries["E1"]), both_entries["E1"])  # type: ignore[arg-type]
        self.assertEqual(3 * 2, seen)

    # Mutation probes of the rules this RED adds.

    def _cycle2_probes(self) -> dict[str, tuple[str, str, object]]:
        """Each entry is one rule: the text removed, its replacement, the property it gives."""
        valid = self._recon_bytes("A", self._HEAD)

        def worktree_codes(module, entry: str, prepare) -> set[str]:  # type: ignore[no-untyped-def]
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_tree(root, valid)
                target = root / self._RECON
                prepare(root)
                try:
                    manifest = self._CONVENTIONAL if entry == "E3" else None
                    _status, findings, _heads = module.evaluate(module.Store(root, None), entry, None, manifest)
                finally:
                    if not target.is_symlink() and target.is_file():
                        target.chmod(0o644)
            return {item["code"] for item in findings}

        def spoil_recon(root: Path) -> None:
            (root / self._RECON).chmod(0o000)

        def loop_in_gate(root: Path) -> None:
            os.symlink("loop", root / self._G0 / "loop")

        def e1_codes(module, graph: dict[str, object]) -> set[str]:  # type: ignore[no-untyped-def]
            return {item["code"] for item in module.select_graph(graph)["entries"]["E1"]["findings"]}

        def e3_codes(module, graph: dict[str, object], manifest: str) -> set[str]:  # type: ignore[no-untyped-def]
            return {item["code"] for item in module.select_graph(graph)["entries"]["E3"][manifest]["findings"]}

        def pair_graph(key: str, value: str) -> dict[str, object]:
            body = {"reconciles": {key: value}, "remaining_head": "A", "selection_proof": {"selected_path": self._HEAD}, "supersedes": []}
            return self._graph(
                [(self._HEAD, self._bytes(TASK, "A"))],
                manifests=[(self._CONVENTIONAL, self._manifest_bytes(("a.json",)))],
                reconciliations=[(self._RECON, (json.dumps(body, sort_keys=True) + "\n").encode("utf-8"))],
            )

        outside_requested, outside = self._placed("reports/local", "manifest-two-bodies")
        member = f"{self._G0}/member.json"
        two_roles = self._graph(
            [(member, self._bytes(TASK, "A"))],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("member.json",))), (member, self._bytes(TASK, "A"))],
        )
        return {
            "unreadable-reconciliation-read-as-absent": (
                "    if not isinstance(raw, bytes):\n        return _bad_recon(task_id, False)\n",
                "    if not isinstance(raw, bytes):\n        return _missing_recon(task_id)\n",
                lambda module: "RECONCILIATION_ABSENT" in worktree_codes(module, "E1", spoil_recon),
            ),
            "failed-inspection-read-as-no-file": (
                "        if error.errno in _ABSENT_ERRNOS:\n            return False\n        raise\n    return stat.S_ISREG(info.st_mode)\n",
                "        return False\n    return stat.S_ISREG(info.st_mode)\n",
                lambda module: "UNREADABLE_JSON" in worktree_codes(module, "E1", loop_in_gate),
            ),
            "e3-enumeration-error-dropped": (
                "    return Snapshot([], records, manifests, {}, files, {}, bool(store.enumeration_errors))\n",
                "    return Snapshot([], records, manifests, {}, files, {}, False)\n",
                lambda module: "UNREADABLE_JSON" in worktree_codes(module, "E3", loop_in_gate),
            ),
            "full-enumeration-error-dropped": (
                "    return Snapshot(completed, records, manifests, recons, files, extras, bool(store.enumeration_errors))\n",
                "    return Snapshot(completed, records, manifests, recons, files, extras, False)\n",
                lambda module: "UNREADABLE_JSON" in worktree_codes(module, "E1", loop_in_gate),
            ),
            "unlisted-value-of-a-pair-accepted": (
                "    if bad_list or bad_map or not selected_ok:\n",
                "    if bad_list or not selected_ok:\n",
                lambda module: "RECONCILIATION_UNLISTED" in e1_codes(module, pair_graph("old-string", "ghost")),
            ),
            "empty-pair-dropped": (
                "        else:\n            empty_pair = True\n",
                "",
                lambda module: "RECONCILIATION_UNLISTED" in e1_codes(module, pair_graph(self._HEAD, "")),
            ),
            "collision-outside-evidence-skipped-before-the-requested-path": (
                "            if node_path not in relevant:\n                in_evidence = _is_evidence_path(node_path)\n                if not in_evidence and _path_parent(node_path) != RECON_DIR:\n                    continue\n",
                "            in_evidence = _is_evidence_path(node_path)\n            if not in_evidence and _path_parent(node_path) != RECON_DIR:\n                continue\n            if node_path not in relevant:\n",
                lambda module: "AMBIGUOUS_IDENTITY" in e3_codes(module, outside, outside_requested),
            ),
            "same-bytes-read-in-one-role-only": (
                "        key = (declared_manifest, node.path, body)\n",
                "        key = (False, node.path, body)\n",
                lambda module: "UNREADABLE_JSON" in e3_codes(module, two_roles, self._CONVENTIONAL),
            ),
        }

    def test_mutations_of_the_cycle2_rules_are_detected(self) -> None:
        """Removing one rule this RED adds breaks the property that rule gives.

        Each mutation is one replacement in the source of the production
        script. The property holds on the script and fails on the mutated
        copy. The replaced text must exist exactly once. Root cannot prove
        the mode of the first probe.
        """
        if os.geteuid() == 0:
            self.fail("permission modes are not proved as root")
        source = SCRIPT.read_text(encoding="utf-8")
        subject = self._module()
        seen = 0
        for name, (removed, replacement, holds) in self._cycle2_probes().items():
            seen += 1
            with self.subTest(mutation=name):
                self.assertEqual(1, source.count(removed), name)
                self.assertTrue(holds(subject), name)  # type: ignore[operator]
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(source.replace(removed, replacement), encoding="utf-8")
                    label = "validate_current_evidence_head_cycle2_" + name.replace("-", "_")
                    mutated = self._load_script(script, label)
                    try:
                        self.assertFalse(holds(mutated), name)  # type: ignore[operator]
                    finally:
                        sys.modules.pop(label, None)
        self.assertEqual(8, seen)


class E1UnreadableStateTests(unittest.TestCase):
    """RED for OCOR-DEV-REM-0068-E1-UNREADABLE-STATE (2026-12-01) option 1.

    Finding P6 of preventive review ``OCOR-DEV-REM-0068-1dc956b71ccd-pre``.
    When the state cannot name the completed set, E1 is ``UNREADABLE_JSON`` on
    ``UNSCOPED``, validates no head, and still admits the manifests: every
    code E3 gives to a manifest of the graph is on E1 whatever the state is.
    With option 1 the admission is whole, and an evidence JSON name in a
    directory no manifest covers is ``MANIFEST_UNLISTED`` also without the
    state. With option 2 that scan is not run without the completed set. The
    production script is the subject and is not modified by this commit. The
    rewritten green expectations are listed in
    ``E1_UNREADABLE_STATE_GREEN_EXPECTATIONS_REWRITTEN``."""

    _module = RedesignOption1Tests._module
    _select = ClosureOption1Tests._select
    _codes = AssignedCycle1ClassTests._codes
    _bytes = AssignedCycle1ClassTests._bytes
    _manifest_bytes = AssignedCycle1ClassTests._manifest_bytes
    _graph = AssignedCycle1ClassTests._graph
    _entries = AssignedCycle1ClassTests._entries
    _load_script = AssignedCycle1ClassTests._load_script
    _tree_graph = AssignedCycle1PrereviewTests._tree_graph
    _pure_outcome = AssignedCycle1PrereviewTests._pure_outcome
    _relation_graphs = E1UnlistedUnreadableTests._relation_graphs
    _RECON_DIR = AssignedCycle1PrereviewTests._RECON_DIR
    _G0 = "reports/evidence/G0"
    _HEAD = "reports/evidence/G0/a.json"
    _CONVENTIONAL = "reports/evidence/G0/MANIFEST.json"
    # Option of OCOR-DEV-REM-0068-E1-UNREADABLE-STATE this module implements.
    _OPTION = 1

    def test_decided_option_and_rewritten_expectations_are_listed(self) -> None:
        """The decided option names the green expectations it rewrites, before the production edit."""
        self.assertEqual(self._OPTION, E1_UNREADABLE_STATE_OPTION)
        source = Path(__file__).read_text(encoding="utf-8")
        body = source.split("def test_select_graph_refuses_a_non_json_completed_set", 1)[1].split(
            "def test_select_graph_presents_a_non_bytes_raw_as_unreadable", 1
        )[0]
        whole = 'self.assertEqual(["MANIFEST_UNLISTED", "UNREADABLE_JSON"], [item["code"] for item in decision["entries"]["E1"]["findings"]])'
        single = 'self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in decision["entries"]["E1"]["findings"]])'
        if self._OPTION == 1:
            self.assertEqual(
                ("RedesignOption1Tests.test_select_graph_refuses_a_non_json_completed_set",),
                E1_UNREADABLE_STATE_GREEN_EXPECTATIONS_REWRITTEN,
            )
            self.assertIn(whole, body)
            self.assertNotIn(single, body)
        else:
            self.assertEqual((), E1_UNREADABLE_STATE_GREEN_EXPECTATIONS_REWRITTEN)
            self.assertIn(single, body)
        # The assertions of that test on E2 stay as the redesign left them.
        self.assertIn('self.assertEqual(["UNREADABLE_JSON"], [item["code"] for item in projected["findings"]])', body)
        self.assertEqual(51, len([(entry, class_id) for entry in ENTRIES for class_id in range(1, 18)]))

    def _worlds(self) -> dict[str, World]:
        """Graphs S0-S9 of the request: one gate, one more name, with and without a manifest."""
        head = Record(_path("head.json"), literal=_document(TASK, f"{TASK}-head"))
        extra = Record(_path("extra.json"), literal=_document(TASK, f"{TASK}-extra", f"{TASK}-head"))
        broken = Record(_path("broken.json"), None, unreadable=True)
        elsewhere = Record("reports/evidence/G1/extra.json", literal=_document(TASK, f"{TASK}-extra", f"{TASK}-head"))
        elsewhere_broken = Record("reports/evidence/G1/broken.json", None, unreadable=True)
        elsewhere_deep = Record("reports/evidence/G1/deep.json", literal=document_at_depth(12))
        listing = _manifest_for(("head.json",))
        return {
            "S0-head-listed": World((TASK,), (head,), (), (listing,)),
            "S1-listed-and-absent": World((TASK,), (), (), (_manifest_for(("absent.json",)),)),
            "S2-unlisted-valid": World((TASK,), (head, extra), (), (listing,)),
            "S3-listed-truncated": World((TASK,), (head, broken), (), (_manifest_for(("head.json", "broken.json")),)),
            "S4-entry-with-an-empty-path": World((TASK,), (head,), (), (_manifest_for(("head.json",), (ManifestEntry("", TASK),)),)),
            "S5-record-without-a-manifest": World((TASK,), (head,), (), ()),
            "S6-uncovered-valid": World((TASK,), (head, elsewhere), (), (listing,)),
            "S7-unlisted-truncated": World((TASK,), (head, broken), (), (listing,)),
            "S8-uncovered-truncated": World((TASK,), (head, elsewhere_broken), (), (listing,)),
            "S9-uncovered-past-the-depth": World((TASK,), (head, elsewhere_deep), (), (listing,)),
        }

    def _model(self, label: str) -> set[tuple[str, str]]:
        """Expected E1 pairs of one graph with an unreadable state. Standard library only."""
        pairs = {("UNSCOPED", "UNREADABLE_JSON")}
        key = label.split("-", 1)[0]
        if key == "S1":
            pairs.add((TASK, "MANIFEST_MISSING"))
        elif key == "S2":
            pairs.add((TASK, "MANIFEST_UNLISTED"))
        elif key == "S4":
            pairs.add((TASK, "MANIFEST_FIELD"))
        elif key == "S7":
            pairs.add(("UNSCOPED", "MANIFEST_UNLISTED"))
        elif key in {"S5", "S6"} and self._OPTION == 1:
            pairs.add((TASK, "MANIFEST_UNLISTED"))
        elif key == "S8" and self._OPTION == 1:
            pairs.add(("UNSCOPED", "MANIFEST_UNLISTED"))
        elif key == "S9":
            pairs.add((TASK, "UNREADABLE_JSON"))
            if self._OPTION == 1:
                pairs.add((TASK, "MANIFEST_UNLISTED"))
        return pairs

    def _unreadable_graph_states(self) -> dict[str, object]:
        """Forms of ``completed`` the explicit graph can carry that cannot name the set."""
        return {
            "absent": None,
            "object": {},
            "null": "NULL",
            "text": "x",
            "number-item": [1],
            "empty-text-item": [""],
            "bytes-item": [b"not-json"],
        }

    def _unreadable_state_files(self) -> dict[str, bytes | None]:
        """Forms of the state file that cannot name the set. ``None`` is no file."""
        return {
            "no-file": None,
            "not-json": b"{\n",
            "not-utf8": b"\xff\xfe",
            "array": b"[]\n",
            "object-without-the-key": b"{}\n",
            "value-not-a-list": b'{"completed_evidence_tasks": {}}\n',
            "number-item": b'{"completed_evidence_tasks": [1]}\n',
            "empty-text-item": b'{"completed_evidence_tasks": [""]}\n',
        }

    def test_e1_admits_the_manifests_whatever_the_state_is(self) -> None:
        """The product of the graphs and the unreadable forms of the state.

        The reference selector follows the model of the decided option. The
        pure entry and the command line equal the reference selector: status,
        triples and heads. E1 is never ``PASS`` and validates no head. E3 of
        the manifest does not read the state, and E1 carries each of its codes.
        """
        seen = 0
        for label, base in self._worlds().items():
            rejected = World(base.completed, base.records, base.reconciliations, base.manifests, state_missing=True)
            expected = evaluate(rejected, "E1")
            with self.subTest(graph=label, entry="oracle"):
                self.assertEqual(self._model(label), {(item.task_id, item.code) for item in expected.findings}, expected)
                self.assertEqual(("FAIL", ()), (expected.status, expected.validated_heads))
            e3_codes: set[str] = set()
            if base.manifests:
                manifest_path = base.manifests[0].relative_path
                e3 = evaluate(rejected, "E3", None, manifest_path)
                e3_codes = {item.code for item in e3.findings}
                with self.subTest(graph=label, entry="E3"):
                    self.assertEqual(e3, evaluate(base, "E3", None, manifest_path))
                    self.assertEqual(e3, _production(rejected, "E3"))
                    self.assertLessEqual(e3_codes, {item.code for item in expected.findings})
            graph = self._tree_graph(base)
            for state, value in self._unreadable_graph_states().items():
                seen += 1
                presented = dict(graph)
                if value is None:
                    presented.pop("completed")
                else:
                    presented["completed"] = None if value == "NULL" else value
                entries = self._entries(presented)
                with self.subTest(graph=label, state=state, entry="pure"):
                    self.assertEqual(expected, self._pure_outcome(entries["E1"]))  # type: ignore[arg-type]
                    for payload in entries["E3"].values():  # type: ignore[union-attr]
                        self.assertLessEqual(self._codes(payload), self._codes(entries["E1"]))  # type: ignore[arg-type]
            for state, raw in self._unreadable_state_files().items():
                seen += 1
                world = World(
                    base.completed,
                    base.records,
                    base.reconciliations,
                    base.manifests,
                    state_bytes=raw,
                    state_missing=raw is None,
                )
                with self.subTest(graph=label, state=state, entry="E1"):
                    self.assertEqual(expected, evaluate(world, "E1"))
                    self.assertEqual(expected, _production(world, "E1"))
        self.assertEqual(10 * (7 + 8), seen)

    def test_empty_absent_and_malformed_sets_stay_distinct(self) -> None:
        """An empty list is a usable set. Any unreadable form is never ``PASS``.

        On the graph without a defect the empty list is ``PASS`` with no head
        and no finding, and every unreadable form is ``FAIL`` with
        ``UNREADABLE_JSON`` on ``UNSCOPED``. On every graph an unreadable form
        is ``FAIL`` with that finding.
        """
        for label, base in self._worlds().items():
            graph = self._tree_graph(base)
            if label.startswith("S0"):
                empty = dict(graph)
                empty["completed"] = []
                with self.subTest(graph=label, completed="empty-list"):
                    payload = self._entries(empty)["E1"]
                    self.assertEqual(("PASS", [], {}), (payload["status"], payload["findings"], payload["validated_heads"]))  # type: ignore[index]
            for state, value in self._unreadable_graph_states().items():
                presented = dict(graph)
                if value is None:
                    presented.pop("completed")
                else:
                    presented["completed"] = None if value == "NULL" else value
                with self.subTest(graph=label, completed=state):
                    payload = self._entries(presented)["E1"]
                    self.assertEqual("FAIL", payload["status"])  # type: ignore[index]
                    self.assertEqual({}, payload["validated_heads"])  # type: ignore[index]
                    self.assertIn(
                        ("UNSCOPED", "UNREADABLE_JSON"),
                        {(item["task_id"], item["code"]) for item in payload["findings"]},  # type: ignore[index]
                    )

    def test_e2_without_the_state_is_unchanged(self) -> None:
        """A manifest is not an E2 input: without the state E2 is the one ``UNREADABLE_JSON`` on ``UNSCOPED``."""
        wanted = Outcome("FAIL", (Finding("UNSCOPED", "UNREADABLE_JSON", "E2"),), ())
        for label, base in self._worlds().items():
            if not base.records:
                continue
            focus = base.records[0].path
            rejected = World(base.completed, base.records, base.reconciliations, base.manifests, state_missing=True)
            with self.subTest(graph=label, entry="oracle"):
                self.assertEqual(wanted, evaluate(rejected, "E2", focus))
            with self.subTest(graph=label, entry="E2"):
                self.assertEqual(wanted, _production(rejected, "E2", focus))
            graph = self._tree_graph(base)
            graph.pop("completed")
            with self.subTest(graph=label, entry="pure"):
                self.assertEqual(wanted, self._pure_outcome(self._entries(graph)["E2"][focus]))  # type: ignore[index]

    def test_e1_carries_what_e3_gives_for_every_form_of_the_state(self) -> None:
        """The generated relation graphs, for each unreadable form of the completed set.

        Every code E3 gives to a manifest of the graph is on E1, and E1 is
        never ``PASS``. With a readable set the same property is the one of
        ``E1UnlistedUnreadableTests``.
        """
        seen = 0
        failures: list[str] = []
        for state, value in self._unreadable_graph_states().items():
            for label, graph in self._relation_graphs():
                seen += 1
                if value is None:
                    graph.pop("completed")
                else:
                    graph["completed"] = None if value == "NULL" else value
                entries = self._entries(graph)
                e1 = self._codes(entries["E1"])  # type: ignore[arg-type]
                if entries["E1"]["status"] != "FAIL" or "UNREADABLE_JSON" not in e1:  # type: ignore[index]
                    failures.append(f"{state}/{label}: E1 does not refuse the state")
                for manifest, payload in entries["E3"].items():  # type: ignore[union-attr]
                    missing = self._codes(payload) - e1
                    if missing:
                        failures.append(f"{state}/{label}: E1 lacks {sorted(missing)} of {manifest}")
        self.assertEqual(7 * 3 * 5 * 3 * 2 * 2, seen)
        self.assertEqual([], failures, failures[:8])

    def test_rule_of_the_decided_option_is_observable(self) -> None:
        """A mutation of the rule the decided option fixes breaks the property that rule gives."""
        source = SCRIPT.read_text(encoding="utf-8")
        listed_absent = self._graph(
            [],
            manifests=[(self._CONVENTIONAL, self._manifest_bytes(("absent.json",)))],
            completed=None,
        )
        uncovered = self._graph([(self._HEAD, self._bytes(TASK, "A"))], completed=None)

        def codes(module, graph: dict[str, object]) -> list[str]:  # type: ignore[no-untyped-def]
            return sorted(item["code"] for item in module.select_graph(graph)["entries"]["E1"]["findings"])

        probes: dict[str, tuple[str, str, object]] = {
            "e1-returns-before-the-admission": (
                '    if completed is None and entry == "E2":\n',
                '    if completed is None and entry != "E3":\n',
                lambda module: codes(module, listed_absent) == ["MANIFEST_MISSING", "UNREADABLE_JSON"],
            ),
        }
        if self._OPTION == 1:
            probes["uncovered-scan-tied-to-the-state"] = (
                '        scan_uncovered = manifest_path is None and entry != "E3"\n',
                '        scan_uncovered = manifest_path is None and entry != "E3" and not state_unreadable\n',
                lambda module: codes(module, uncovered) == ["MANIFEST_UNLISTED", "UNREADABLE_JSON"],
            )
        else:
            probes["uncovered-scan-run-without-the-state"] = (
                '        scan_uncovered = manifest_path is None and entry != "E3" and not state_unreadable\n',
                '        scan_uncovered = manifest_path is None and entry != "E3"\n',
                lambda module: codes(module, uncovered) == ["UNREADABLE_JSON"],
            )
        subject = self._module()
        seen = 0
        for name, (removed, replacement, holds) in probes.items():
            seen += 1
            with self.subTest(mutation=name):
                self.assertEqual(1, source.count(removed), name)
                self.assertTrue(holds(subject), name)  # type: ignore[operator]
                with tempfile.TemporaryDirectory() as tmp:
                    script = Path(tmp) / "validate_current_evidence_head.py"
                    script.write_text(source.replace(removed, replacement), encoding="utf-8")
                    label = "validate_current_evidence_head_state_" + name.replace("-", "_")
                    mutated = self._load_script(script, label)
                    try:
                        self.assertFalse(holds(mutated), name)  # type: ignore[operator]
                    finally:
                        sys.modules.pop(label, None)
        self.assertEqual(2, seen)


if __name__ == "__main__":
    unittest.main()
