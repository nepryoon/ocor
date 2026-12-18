"""Recomputation of the OCOR-DEV-0048 candidate record, from the repair 7 check.

Ported from row 176 of the OCOR-DEV-REM-0075 inventory,
``repair7/check_candidate.py``, SHA-256
``31b1e037d7884d34439af07c9375cecb8a2bbc9d8f15594a8962a0d3495fef47``. The
source runs ``git show`` and ``git rev-parse`` on the exact commit and compares
every derived field of the candidate record with its recomputation: the record
inputs, the paths changed after the commit, the input tree, the environment
declarations, the raw log entries, the local gates, the TDD logs, the manifest
hashes, the requirement case identities and the other artifacts. The caller
supplies the decoded record, the raw log, the manifest, the record bytes and
the facts that only Git can establish. This module runs no process, reads no
file, takes no Git and writes nothing.

Declared differences: a manifest without the expected entries, an input path
without its measured value and an artifact without its supplied blob give
failed checks instead of the source's exception; a value of the wrong type is
refused with ``ValueError`` instead of being converted; the ``detail`` of each
check is a string.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Mapping, TypedDict

def _reject_non_finite(token: str) -> Any:
    """Reject NaN and Infinity in JSON input: they are not JSON numbers."""
    raise ValueError(f"non-finite JSON number: {token}")


def _finite_float(token: str) -> float:
    """Reject a JSON number that overflows to infinity, such as 1e999."""
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite JSON number: {token}")
    return value


def _reject_surrogates(value: Any) -> None:
    """Reject isolated UTF-16 surrogates produced by JSON escape sequences."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
                    raise ValueError("isolated surrogate in JSON string")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise ValueError("isolated surrogate in JSON string")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def _loads(text: str | bytes, **options: Any) -> Any:
    value = json.loads(
        text, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


def _load(stream: Any, **options: Any) -> Any:
    value = json.load(
        stream, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


EVIDENCE = "reports/evidence/G4/OCOR-DEV-0048.json"
RAW = "reports/evidence/G4/OCOR-DEV-0048.log"
MANIFEST = "reports/evidence/G4/MANIFEST.json"
ALLOWED_AFTER_COMMIT: frozenset[str] = frozenset({EVIDENCE, RAW, MANIFEST})
CLAIMS: dict[str, object] = {
    "E1": 0,
    "E2": 0,
    "Production_readiness": "NO_GO",
    "runtime_conformance": "NOT_ESTABLISHED",
}
FACT_KEYS = (
    "head",
    "commit_is_ancestor",
    "changed_after_commit",
    "inputs_head",
    "inputs_commit",
    "inputs_tree_at_commit",
    "inputs_tree_at_head",
    "main_head_is_on_origin_main",
    "other_artifacts",
)


class Check(TypedDict):
    check: str
    ok: bool
    detail: str


class Report(TypedDict):
    head: str
    status: str
    checked: int
    failures: list[str]
    checks: list[Check]


class _Checks:
    """The accumulator of the source's ``check`` helper."""

    def __init__(self) -> None:
        self.rows: list[Check] = []
        self.failures: list[str] = []

    def add(self, name: str, ok: object, detail: object = "") -> None:
        passed = ok is True
        self.rows.append({"check": name, "ok": passed, "detail": str(detail)})
        if not passed:
            self.failures.append(name)


def _mapping(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field}: not a mapping")
    for key in value:
        if type(key) is not str:
            raise ValueError(f"{field}: not a string key")
    return value


def _sequence(value: object, field: str) -> list[object]:
    if type(value) is not list:
        raise ValueError(f"{field}: not a list")
    return value


def _text(value: object, field: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field}: not a string")
    return value


def _non_empty(value: object, field: str) -> str:
    text = _text(value, field)
    if not text:
        raise ValueError(f"{field}: empty")
    return text


def _digest(value: object, field: str) -> str:
    text = _text(value, field)
    if len(text) != 64 or any(c not in "0123456789abcdef" for c in text):
        raise ValueError(f"{field}: not a lowercase sha256")
    return text


def _commit(value: object, field: str) -> str:
    text = _text(value, field)
    if len(text) != 40 or any(c not in "0123456789abcdef" for c in text):
        raise ValueError(f"{field}: not a full lowercase commit")
    return text


def _bytes(value: object, field: str) -> bytes:
    if type(value) is not bytes:
        raise ValueError(f"{field}: not bytes")
    return value


def _boolean(value: object, field: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{field}: not a boolean")
    return value


def _texts(value: object, field: str) -> list[str]:
    items = _sequence(value, field)
    return [_non_empty(item, f"{field}[{number}]") for number, item in enumerate(items)]


def sha256(data: bytes) -> str:
    """The digest the source computes with ``hashlib.sha256``."""
    return hashlib.sha256(data).hexdigest()


def raw_entries(raw: object) -> list[dict[str, str]]:
    """The JSON lines of the raw log, each with name, output and sha256."""
    data = _bytes(raw, "raw")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("raw: not UTF-8") from None
    entries: list[dict[str, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        try:
            value = _loads(line)
        except json.JSONDecodeError:
            raise ValueError(f"raw: line {number} is not JSON") from None
        row = _mapping(value, f"raw line {number}")
        entries.append(
            {
                "name": _non_empty(row.get("name"), f"raw line {number} name"),
                "output": _text(row.get("output"), f"raw line {number} output"),
                "sha256": _digest(row.get("sha256"), f"raw line {number} sha256"),
            }
        )
    return entries


def input_checks(record: object, inputs_head: object) -> list[Check]:
    """Whether each recorded input equals its measured value at the head."""
    row = _mapping(record, "record")
    inputs = _mapping(row.get("inputs"), "record.inputs")
    measured = _mapping(inputs_head, "facts.inputs_head")
    checks = _Checks()
    for path, recorded in inputs.items():
        expected = _text(recorded, f"record.inputs[{path}]")
        actual = measured.get(path)
        if type(actual) is not str or not actual:
            checks.add(f"inputs[{path}]", False, "no measured value")
            continue
        checks.add(
            f"inputs[{path}]",
            expected == actual,
            f"recorded={expected} actual={actual}",
        )
    return checks.rows


def post_commit_checks(record: object, facts: object) -> list[Check]:
    """The checks of the source between the commit and the head."""
    row = _mapping(record, "record")
    declared = _mapping(facts, "facts")
    commit = _commit(row.get("commit"), "record.commit")
    changed = set(_texts(declared.get("changed_after_commit"), "facts.changed_after_commit"))
    tree_commit = _non_empty(declared.get("inputs_tree_at_commit"), "facts.inputs_tree_at_commit")
    tree_head = _non_empty(declared.get("inputs_tree_at_head"), "facts.inputs_tree_at_head")
    inputs = _mapping(row.get("inputs"), "record.inputs")
    at_commit = _mapping(declared.get("inputs_commit"), "facts.inputs_commit")
    at_head = _mapping(declared.get("inputs_head"), "facts.inputs_head")
    checks = _Checks()
    checks.add(
        "commit is ancestor of head",
        _boolean(declared.get("commit_is_ancestor"), "facts.commit_is_ancestor"),
        commit,
    )
    checks.add(
        "commit..head touches only evidence outputs",
        changed <= ALLOWED_AFTER_COMMIT,
        sorted(changed),
    )
    checks.add(
        "inputs_tree unchanged between commit and head", tree_commit == tree_head
    )
    for path in inputs:
        if path == "inputs_tree":
            continue
        before = at_commit.get(path)
        after = at_head.get(path)
        checks.add(
            f"input {path} identical at commit and head",
            type(before) is str and type(after) is str and before == after,
        )
    return checks.rows


def environment_checks(record: object, main_head_is_on_origin_main: object) -> list[Check]:
    """The environment declarations of the record, against the commit and preflight."""
    row = _mapping(record, "record")
    commit = _commit(row.get("commit"), "record.commit")
    environment = _mapping(row.get("environment"), "record.environment")
    checks = _Checks()
    checks.add(
        "environment.acquired_from_head == commit",
        environment.get("acquired_from_head") == commit,
    )
    checks.add(
        "environment.main_head is a commit of origin/main",
        _boolean(main_head_is_on_origin_main, "facts.main_head_is_on_origin_main"),
        environment.get("main_head"),
    )
    preflight = _mapping(environment.get("toolchain_preflight"), "record.environment.toolchain_preflight")
    checks.add(
        "environment.toolchain matches preflight",
        environment.get("toolchain") == preflight.get("commands"),
    )
    checks.add(
        "toolchain preflight PASS",
        preflight.get("status") == "PASS" and not preflight.get("errors"),
    )
    return checks.rows


def raw_checks(record: object, raw: object) -> list[Check]:
    """The raw log digest and the digest of every JSON line it carries."""
    row = _mapping(record, "record")
    data = _bytes(raw, "raw")
    recorded = _digest(row.get("raw_output_sha256"), "record.raw_output_sha256")
    checks = _Checks()
    checks.add(
        "raw_output_sha256",
        recorded == sha256(data),
        f"{recorded} vs {sha256(data)}",
    )
    for entry in raw_entries(data):
        checks.add(
            f"raw[{entry['name']}].sha256",
            sha256(entry["output"].encode("utf-8")) == entry["sha256"],
        )
    return checks.rows


def gate_checks(record: object, entries: object) -> list[Check]:
    """Whether a local gate raw digest is one of the raw log entries."""
    row = _mapping(record, "record")
    by_name = {entry["name"]: entry for entry in _entry_rows(entries)}
    gates = _mapping(row.get("local_gates"), "record.local_gates")
    checks = _Checks()
    for name, gate in gates.items():
        gate_row = _mapping(gate, f"record.local_gates[{name}]")
        if "raw_output_sha256" in gate_row and name in by_name:
            checks.add(
                f"local_gates[{name}] raw hash in JSONL",
                _digest(gate_row["raw_output_sha256"], f"record.local_gates[{name}].raw_output_sha256")
                == by_name[name]["sha256"],
            )
    return checks.rows


def tdd_checks(record: object, entries: object) -> list[Check]:
    """Whether the RED and GREEN raw logs are among the raw log entries."""
    row = _mapping(record, "record")
    tdd = _mapping(row.get("tdd"), "record.tdd")
    present = {entry["sha256"] for entry in _entry_rows(entries)}
    checks = _Checks()
    for key in ("RED", "GREEN"):
        step = _mapping(tdd.get(key), f"record.tdd.{key}")
        digest = _digest(step.get("raw_output_sha256"), f"record.tdd.{key}.raw_output_sha256")
        checks.add(f"tdd.{key} raw log present", digest in present)
    return checks.rows


def manifest_checks(manifest: object, evidence: object, raw: object) -> list[Check]:
    """The manifest digests of the candidate record and of its raw log."""
    items = _artifacts(manifest)
    record_bytes = _bytes(evidence, "evidence")
    raw_bytes = _bytes(raw, "raw")
    checks = _Checks()
    record_item = items.get("OCOR-DEV-0048")
    checks.add(
        "manifest record hash",
        record_item is not None and record_item["sha256"] == sha256(record_bytes),
    )
    raw_item = items.get("OCOR-DEV-0048-RAW")
    checks.add(
        "manifest raw hash",
        raw_item is not None and raw_item["sha256"] == sha256(raw_bytes),
    )
    return checks.rows


def requirement_checks(record: object, manifest: object) -> list[Check]:
    """Unique case ids, all listed in the manifest for the same task."""
    row = _mapping(record, "record")
    results = _sequence(row.get("requirement_results"), "record.requirement_results")
    ids = [
        _non_empty(_mapping(item, f"record.requirement_results[{number}]").get("case_id"), f"record.requirement_results[{number}].case_id")
        for number, item in enumerate(results)
    ]
    listed = _mapping(manifest, "manifest").get("requirement_results")
    manifest_ids: set[str] = set()
    for number, item in enumerate(_sequence(listed, "manifest.requirement_results")):
        entry = _mapping(item, f"manifest.requirement_results[{number}]")
        if entry.get("task_id") == "OCOR-DEV-0048":
            manifest_ids.add(_non_empty(entry.get("case_id"), f"manifest.requirement_results[{number}].case_id"))
    checks = _Checks()
    checks.add("requirement case ids unique", len(ids) == len(set(ids)))
    checks.add(
        "manifest lists every requirement case",
        set(ids) <= manifest_ids,
        sorted(set(ids) - manifest_ids)[:5],
    )
    return checks.rows


def claims_check(record: object) -> list[Check]:
    """Whether the record keeps the claims of the candidate unchanged."""
    row = _mapping(record, "record")
    checks = _Checks()
    checks.add("claims unchanged", _mapping(row.get("claims"), "record.claims") == CLAIMS)
    return checks.rows


def other_artifact_checks(manifest: object, other_artifacts: object) -> list[Check]:
    """The digests of the manifest artifacts that do not belong to the task."""
    supplied = _mapping(other_artifacts, "facts.other_artifacts")
    for path, data in supplied.items():
        _bytes(data, f"facts.other_artifacts[{path}]")
    checks = _Checks()
    for task, path, digest in _artifact_rows(manifest):
        if task.startswith("OCOR-DEV-0048"):
            continue
        data = supplied.get("reports/evidence/G4/" + path)
        if type(data) is not bytes:
            checks.add(f"other artifact {task}", False, "no blob")
            continue
        checks.add(f"other artifact {task}", sha256(data) == digest)
    return checks.rows


def _entry_rows(entries: object) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for number, item in enumerate(_sequence(entries, "entries")):
        row = _mapping(item, f"entries[{number}]")
        rows.append(
            {
                "name": _non_empty(row.get("name"), f"entries[{number}].name"),
                "sha256": _digest(row.get("sha256"), f"entries[{number}].sha256"),
            }
        )
    return rows


def _artifact_rows(manifest: object) -> list[tuple[str, str, str]]:
    artifacts = _sequence(_mapping(manifest, "manifest").get("artifacts"), "manifest.artifacts")
    rows: list[tuple[str, str, str]] = []
    for number, item in enumerate(artifacts):
        row = _mapping(item, f"manifest.artifacts[{number}]")
        rows.append(
            (
                _non_empty(row.get("task_id"), f"manifest.artifacts[{number}].task_id"),
                _non_empty(row.get("path"), f"manifest.artifacts[{number}].path"),
                _digest(row.get("sha256"), f"manifest.artifacts[{number}].sha256"),
            )
        )
    return rows


def _artifacts(manifest: object) -> dict[str, dict[str, str]]:
    return {
        task: {"path": path, "sha256": digest}
        for task, path, digest in _artifact_rows(manifest)
    }


def check_candidate(
    record: object,
    raw: object,
    manifest: object,
    evidence: object,
    facts: object,
) -> Report:
    """The report of the source: every check in order, and the failures."""
    declared = _mapping(facts, "facts")
    for key in FACT_KEYS:
        if key not in declared:
            raise ValueError(f"facts: missing {key}")
    head = _commit(declared["head"], "facts.head")
    raw_bytes = _bytes(raw, "raw")
    entries = raw_entries(raw_bytes)
    checks = _Checks()
    for group in (
        input_checks(record, declared["inputs_head"]),
        post_commit_checks(record, declared),
        environment_checks(record, declared["main_head_is_on_origin_main"]),
        raw_checks(record, raw_bytes),
        gate_checks(record, entries),
        tdd_checks(record, entries),
        manifest_checks(manifest, evidence, raw_bytes),
        requirement_checks(record, manifest),
        claims_check(record),
        other_artifact_checks(manifest, declared["other_artifacts"]),
    ):
        for row in group:
            checks.add(row["check"], row["ok"], row["detail"])
    return {
        "head": head,
        "status": "PASS" if not checks.failures else "FAIL",
        "checked": len(checks.rows),
        "failures": checks.failures,
        "checks": checks.rows,
    }
