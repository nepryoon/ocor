"""Reverse traceability index of the tests, from already acquired data.

Ported from row 276 of the OCOR-DEV-REM-0075 inventory,
``rem-0046/build_reverse_index.py``, SHA-256
``743d76a504972665e270a7f2d0788e80ab8364a7afec1e272daf58be72756a1b``. The
source builds ``reports/traceability/OCOR_TEST_REVERSE_TRACEABILITY_INDEX.json``
(REM-0046, NCR-PLAN-006): it reads the Requirement Register, the approved
backlog, every test file under ``ocor-runtime/tests`` and ``reports/tests``,
and the assurance records of the REM tasks, then binds each test file to the
requirement identifiers it names or that its task, its remediation record or a
curated subject task attributes to it. The caller supplies the register text,
the backlog tasks, the test file sources and the remediation records. This
module reads no file, runs no process and takes no Git. The fixed metadata of
the index is reproduced; the caller writes the returned text.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

REQUIREMENT = re.compile(r"\b(?:BR|FR|NFR)-\d{3}\b", re.ASCII)
REGISTER_ROW = re.compile(r"^\| `?((?:BR|FR|NFR)-\d{3})`? \|", re.MULTILINE)
DEV_TEST = re.compile(r"/test_ocor_dev_(\d{4})\.py$", re.ASCII)
REM_TEST = re.compile(r"test_(?:ocor_dev_)?rem_?(\d{4})", re.ASCII)
_EXACT_REQUIREMENT = re.compile(r"(?:BR|FR|NFR)-\d{3}", re.ASCII)

EXPECTED_REQUIREMENTS = 285
GAP_EXIT = 2
TASK_SOURCE = "docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json"
REQUIREMENT_REGISTER = (
    "ocor-runtime/docs/governance_dossier/registers/"
    "OCOR_Requirement_Register_v1.1_APPROVED.md"
)
INDEX_ID = "OCOR-TEST-REVERSE-TRACEABILITY-INDEX"
SCHEMA_VERSION = "1.0"
PRODUCED_BY = "OCOR-DEV-REM-0046 (NCP-U13)"
NATURE = (
    "NON-NORMATIVE index of the reverse traceability of tests (LLD v1.1 §8, "
    "docs/OCOR_LLD_v1.1.md:434; NCR-PLAN-006). A binding of kind task_binding, "
    "remediation_record or subject_task is a traceability link, not a "
    "declaration by the test: only named_in_test is a declaration "
    "(scripts/validate_runtime_evidence.py). Not evidence; E1=0, E2=0, "
    "Verified=0 unchanged."
)
BASIS_KINDS = {
    "named_in_test": "the requirement identifier appears in the test file source",
    "task_binding": (
        "requirement_ids of the backlog task that owns the test file "
        "(expected_file_areas or test_ocor_dev_NNNN name)"
    ),
    "remediation_record": (
        "requirement_id of a requirement_results case of the remediation "
        "record of the REM the test belongs to"
    ),
    "subject_task": (
        "requirement_ids of the backlog task whose deliverable the test "
        "exercises, with the recorded rationale; used only when no other "
        "basis exists"
    ),
}


def _text(value: object, name: str, *, empty: bool = False) -> str:
    if type(value) is not str or (not value and not empty):
        raise ValueError(f"{name}: not a string")
    return value


def _requirement(value: object, name: str) -> str:
    text = _text(value, name)
    if _EXACT_REQUIREMENT.fullmatch(text) is None:
        raise ValueError(f"{name}: not a requirement identifier")
    return text


def _requirements(value: object, name: str) -> list[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{name}: not a sequence of requirement identifiers")
    return [_requirement(item, name) for item in value]


def _sequence(value: object, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{name}: not a sequence")
    return value


def _mapping(value: object, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name}: not an object")
    for key in value:
        if type(key) is not str:
            raise ValueError(f"{name}: a key is not a string")
    return value


def _tasks(value: object) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _sequence(value, "tasks"):
        row = _mapping(item, "task")
        task_id = _text(row.get("id"), "task id")
        if task_id in seen:
            raise ValueError(f"task {task_id}: duplicate id")
        seen.add(task_id)
        areas = row.get("expected_file_areas")
        if isinstance(areas, (str, bytes)) or not isinstance(areas, Sequence):
            raise ValueError(f"task {task_id}: expected_file_areas is not a sequence")
        for area in areas:
            _text(area, f"task {task_id}: expected file area")
        rows.append(
            {
                "id": task_id,
                "expected_file_areas": list(areas),
                "requirement_ids": _requirements(
                    row.get("requirement_ids"), f"task {task_id}: requirement_ids"
                ),
            }
        )
    return rows


def _task_requirements(tasks: Sequence[Mapping[str, Any]], task_id: str) -> list[str]:
    for task in tasks:
        if task["id"] == task_id:
            return list(task["requirement_ids"])
    raise ValueError(f"task {task_id}: not among the tasks")


def _files(value: object) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in _sequence(value, "files"):
        row = _mapping(item, "file")
        path = _text(row.get("path"), "file path")
        if path in seen:
            raise ValueError(f"file {path}: duplicate path")
        seen.add(path)
        rows.append({"path": path, "source": _text(row.get("source"), "file source", empty=True)})
    return sorted(rows, key=lambda row: row["path"])


def _records(value: object) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in _sequence(value, "records"):
        row = _mapping(item, "record")
        rows.append(
            {
                "task_id": _text(row.get("task_id"), "record task_id"),
                "source": _text(row.get("source"), "record source"),
                "requirement_results": row.get("requirement_results"),
            }
        )
    return sorted(rows, key=lambda row: (row["task_id"], row["source"]))


def _curated(value: object) -> dict[str, tuple[list[str], str]]:
    rows: dict[str, tuple[list[str], str]] = {}
    for path, entry in _mapping(value, "curated").items():
        _text(path, "curated path")
        pair = _sequence(entry, f"curated {path}")
        if len(pair) != 2:
            raise ValueError(f"curated {path}: not a pair")
        subject_tasks = [
            _text(task, f"curated {path}: task")
            for task in _sequence(pair[0], f"curated {path}: tasks")
        ]
        rows[path] = (
            subject_tasks,
            _text(pair[1], f"curated {path}: rationale", empty=True),
        )
    return rows


def register_requirements(register_text: object) -> list[str]:
    """The requirement identifiers of the register tables, sorted and unique.

    The source is
    ``REG=set(re.findall(r"^\\| `?((?:BR|FR|NFR)-\\d{3})`? \\|", reg_text, re.M))``
    followed by ``assert len(REG)==285``. A register with a different number of
    rows is refused, as the source assertion does; the empty register is
    refused too.
    """
    text = _text(register_text, "register_text", empty=True)
    found = sorted(set(REGISTER_ROW.findall(text)))
    if len(found) != EXPECTED_REQUIREMENTS:
        raise ValueError(
            f"register: {len(found)} requirements, expected {EXPECTED_REQUIREMENTS}"
        )
    return found


def named_requirements(test_source: object, known: object) -> list[str]:
    """The known requirement identifiers named in a test file source, sorted.

    The source is
    ``sorted(set(RID.findall(source)) & REG)`` with
    ``RID=re.compile(r"\\b(?:BR|FR|NFR)-\\d{3}\\b")``.
    """
    text = _text(test_source, "test_source", empty=True)
    register = set(_requirements(known, "known"))
    return sorted(set(REQUIREMENT.findall(text)) & register)


def owning_tasks(path: object, tasks: object) -> list[str]:
    """The backlog tasks that own a test file, in backlog order.

    The source is ``owners=[t["id"] for t in tasks if f in
    t["expected_file_areas"]]``; then, for a path matching
    ``/test_ocor_dev_(\\d{4})\\.py$``, it appends ``OCOR-DEV-<NNNN>`` when that
    task exists and is not already an owner.
    """
    test = _text(path, "path")
    rows = _tasks(tasks)
    known = {row["id"] for row in rows}
    owners = [row["id"] for row in rows if test in row["expected_file_areas"]]
    match = DEV_TEST.search(test)
    if match:
        task_id = f"OCOR-DEV-{match.group(1)}"
        if task_id in known and task_id not in owners:
            owners.append(task_id)
    return owners


def remediation_bindings(path: object, known: object, records: object) -> list[dict[str, str]]:
    """The remediation-record bindings of a test file, one per requirement.

    The source takes ``m=re.search(r"test_(?:ocor_dev_)?rem_?(\\d{4})", f)``,
    then every JSON record of ``reports/assurance/OCOR-DEV-REM-<NNNN>-RCCAD``
    in sorted path order. For each, ``ids={str(c.get("requirement_id")) for c
    in data.get("requirement_results",[]) if isinstance(c,dict)}`` when
    ``requirement_results`` is a list, else the empty set, and each
    ``r in sorted(ids & REG)`` gets ``{"kind": "remediation_record",
    "task_id": ..., "source": record path}``.
    """
    test = _text(path, "path")
    register = set(_requirements(known, "known"))
    match = REM_TEST.search(test)
    if match is None:
        return []
    task_id = f"OCOR-DEV-REM-{match.group(1)}"
    bindings: list[dict[str, str]] = []
    for record in _records(records):
        if record["task_id"] != task_id:
            continue
        results = record["requirement_results"]
        ids: set[str] = set()
        if isinstance(results, list):
            for case in results:
                row = _mapping(case, f"{task_id}: requirement_results")
                value = row.get("requirement_id")
                # Sealed records bind some cases to a normative element and
                # leave requirement_id null; the source turns None into the
                # string "None", which is never a requirement, so it binds
                # nothing. Keep that outcome without str() conversion.
                if value is None:
                    continue
                ids.add(
                    _requirement(
                        value,
                        f"{task_id}: requirement_results requirement_id",
                    )
                )
        for requirement in sorted(ids & register):
            bindings.append(
                {
                    "requirement_id": requirement,
                    "kind": "remediation_record",
                    "task_id": task_id,
                    "source": record["source"],
                }
            )
    return bindings


def subject_bindings(
    path: object, tasks: object, curated: object
) -> list[dict[str, str]]:
    """The curated subject-task bindings of a test file, in curated order.

    The source applies them only when no other basis exists and the path is in
    ``CURATED``: ``subject_tasks, rationale = CURATED[f]``, then for each task
    and each of its ``requirement_ids`` a binding with the rationale.
    """
    test = _text(path, "path")
    rows = _tasks(tasks)
    entries = _curated(curated)
    if test not in entries:
        return []
    subject_tasks, rationale = entries[test]
    bindings: list[dict[str, str]] = []
    for task_id in subject_tasks:
        for requirement in _task_requirements(rows, task_id):
            bindings.append(
                {
                    "requirement_id": requirement,
                    "kind": "subject_task",
                    "task_id": task_id,
                    "rationale": rationale,
                    "source": TASK_SOURCE,
                }
            )
    return bindings


def build_index(
    files: object,
    register_text: object,
    tasks: object,
    records: object,
    curated: object,
) -> dict[str, Any]:
    """The reverse index, or the gaps that prevent writing it.

    The source exits with code 2 and writes nothing when a test file has no
    basis. The result is ``{"status": "GAPS", "gaps": [...], "tests": [...],
    "index": None}`` in that case, and ``{"status": "WRITTEN", "gaps": [],
    "tests": [...], "index": {...}}`` otherwise; the caller decides the exit
    code (``GAP_EXIT``) and writes ``render_index(index)``.
    """
    register = register_requirements(register_text)
    task_rows = _tasks(tasks)
    record_rows = _records(records)
    curated_rows = _curated(curated)
    tests: list[dict[str, Any]] = []
    gaps: list[str] = []
    for row in _files(files):
        path, source = row["path"], row["source"]
        basis: dict[str, list[dict[str, str]]] = {}
        for requirement in named_requirements(source, register):
            basis.setdefault(requirement, []).append({"kind": "named_in_test"})
        for task_id in owning_tasks(path, task_rows):
            for requirement in _task_requirements(task_rows, task_id):
                basis.setdefault(requirement, []).append(
                    {
                        "kind": "task_binding",
                        "task_id": task_id,
                        "source": TASK_SOURCE,
                    }
                )
        for binding in remediation_bindings(path, register, record_rows):
            requirement = binding["requirement_id"]
            basis.setdefault(requirement, []).append(
                {
                    "kind": binding["kind"],
                    "task_id": binding["task_id"],
                    "source": binding["source"],
                }
            )
        if not basis and path in curated_rows:
            for binding in subject_bindings(path, task_rows, curated_rows):
                requirement = binding["requirement_id"]
                basis.setdefault(requirement, []).append(
                    {
                        "kind": binding["kind"],
                        "task_id": binding["task_id"],
                        "rationale": binding["rationale"],
                        "source": binding["source"],
                    }
                )
        if not basis:
            gaps.append(path)
            continue
        tests.append(
            {
                "path": path,
                "requirement_ids": sorted(basis),
                "basis": {requirement: basis[requirement] for requirement in sorted(basis)},
            }
        )
    if gaps:
        return {"status": "GAPS", "gaps": gaps, "tests": tests, "index": None}
    index = {
        "index_id": INDEX_ID,
        "nature": NATURE,
        "produced_by": PRODUCED_BY,
        "basis_kinds": dict(BASIS_KINDS),
        "requirement_register": REQUIREMENT_REGISTER,
        "schema_version": SCHEMA_VERSION,
        "tests": tests,
    }
    return {"status": "WRITTEN", "gaps": [], "tests": tests, "index": index}


def render_index(index: object) -> str:
    """The canonical text the source writes: ``json.dumps(index, indent=2,
    sort_keys=True) + "\\n"``."""
    data = _mapping(index, "index")
    try:
        return json.dumps(data, indent=2, sort_keys=True) + "\n"
    except (TypeError, ValueError) as error:
        raise ValueError(f"index: not JSON serialisable ({error})") from error
