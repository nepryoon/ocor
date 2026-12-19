"""Oracles for the OCOR-DEV-0048 candidate check of the repair 7 script.

Row 176 of the OCOR-DEV-REM-0075 inventory,
``repair7/check_candidate.py``. The source runs ``git show`` and
``git rev-parse`` on the exact commit; the port receives the decoded record,
the raw log, the manifest, the record bytes and the Git facts, and keeps only
the recomputation and the comparisons. The loop of the source is transcribed
in the oracles; nothing outside the standard library is imported.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/repair7.py"

EVIDENCE = "reports/evidence/G4/OCOR-DEV-0048.json"
RAW = "reports/evidence/G4/OCOR-DEV-0048.log"
MANIFEST = "reports/evidence/G4/MANIFEST.json"
ALLOWED = {EVIDENCE, RAW, MANIFEST}
CLAIMS = {
    "E1": 0,
    "E2": 0,
    "Production_readiness": "NO_GO",
    "runtime_conformance": "NOT_ESTABLISHED",
}
COMMIT = "c" * 40
HEAD = "d" * 40
TREE = "e" * 40


def _tool() -> Any:
    spec = importlib.util.spec_from_file_location("rem0075_repair7", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _world() -> dict[str, Any]:
    other = b"other artifact"
    red = b'{"name": "red", "output": "x", "sha256": "0"}\n'
    green = b'{"name": "green", "output": "y", "sha256": "1"}\n'
    entries = [
        {"name": "red", "output": "x", "sha256": _sha(b"x")},
        {"name": "gate", "output": "z", "sha256": _sha(b"z")},
        {"name": "green", "output": "y", "sha256": _sha(b"y")},
    ]
    raw = "".join(json.dumps(e) + "\n" for e in entries).encode()
    evidence = json.dumps(
        {
            "inputs": {"inputs_tree": TREE, "reports/x.json": "a" * 64},
            "commit": COMMIT,
            "environment": {
                "acquired_from_head": COMMIT,
                "main_head": "f" * 40,
                "toolchain": {"python": "3.12.11"},
                "toolchain_preflight": {
                    "commands": {"python": "3.12.11"},
                    "status": "PASS",
                    "errors": [],
                },
            },
            "raw_output_sha256": _sha(raw),
            "local_gates": {"unit": {"raw_output_sha256": _sha(b"z")}},
            "tdd": {
                "RED": {"raw_output_sha256": _sha(b"x")},
                "GREEN": {"raw_output_sha256": _sha(b"y")},
            },
            "requirement_results": [{"case_id": "case-1"}, {"case_id": "case-2"}],
            "claims": dict(CLAIMS),
        }
    ).encode()
    record = json.loads(evidence)
    manifest = {
        "artifacts": [
            {"task_id": "OCOR-DEV-0048", "path": "OCOR-DEV-0048.json", "sha256": _sha(evidence)},
            {"task_id": "OCOR-DEV-0048-RAW", "path": "OCOR-DEV-0048.log", "sha256": _sha(raw)},
            {"task_id": "OCOR-DEV-OTHER-1", "path": "OTHER-1.json", "sha256": _sha(other)},
        ],
        "requirement_results": [
            {"task_id": "OCOR-DEV-0048", "case_id": "case-1"},
            {"task_id": "OCOR-DEV-0048", "case_id": "case-2"},
            {"task_id": "OCOR-DEV-OTHER-1", "case_id": "other"},
        ],
    }
    facts = {
        "head": HEAD,
        "commit_is_ancestor": True,
        "changed_after_commit": [EVIDENCE, RAW],
        "inputs_head": {"inputs_tree": TREE, "reports/x.json": "a" * 64},
        "inputs_commit": {"reports/x.json": "a" * 64},
        "inputs_tree_at_commit": TREE,
        "inputs_tree_at_head": TREE,
        "main_head_is_on_origin_main": True,
        "other_artifacts": {"reports/evidence/G4/OTHER-1.json": other},
    }
    return {
        "record": record,
        "raw": raw,
        "manifest": manifest,
        "evidence": evidence,
        "facts": facts,
        "red": red,
        "green": green,
    }


def _oracle(world: dict[str, Any]) -> dict[str, Any]:
    """The source loop, transcribed with the Git reads replaced by the facts."""
    record = world["record"]
    raw = world["raw"]
    manifest = world["manifest"]
    evidence = world["evidence"]
    facts = world["facts"]
    checks: list[dict[str, Any]] = []
    failures: list[str] = []

    def check(name: str, ok: Any, detail: Any = "") -> None:
        passed = bool(ok)
        checks.append({"check": name, "ok": passed, "detail": str(detail)})
        if not passed:
            failures.append(name)

    for path, recorded in record["inputs"].items():
        actual = facts["inputs_head"].get(path)
        if actual is None:
            check(f"inputs[{path}]", False, "no measured value")
            continue
        check(f"inputs[{path}]", recorded == actual, f"recorded={recorded} actual={actual}")
    commit = record["commit"]
    check("commit is ancestor of head", facts["commit_is_ancestor"], commit)
    changed = set(facts["changed_after_commit"])
    check("commit..head touches only evidence outputs", changed <= ALLOWED, sorted(changed))
    check(
        "inputs_tree unchanged between commit and head",
        facts["inputs_tree_at_commit"] == facts["inputs_tree_at_head"],
    )
    for path in record["inputs"]:
        if path == "inputs_tree":
            continue
        before = facts["inputs_commit"].get(path)
        after = facts["inputs_head"].get(path)
        check(
            f"input {path} identical at commit and head",
            type(before) is str and type(after) is str and before == after,
        )
    env = record["environment"]
    check("environment.acquired_from_head == commit", env.get("acquired_from_head") == commit)
    check(
        "environment.main_head is a commit of origin/main",
        facts["main_head_is_on_origin_main"],
        env["main_head"],
    )
    check(
        "environment.toolchain matches preflight",
        env["toolchain"] == env["toolchain_preflight"]["commands"],
    )
    check(
        "toolchain preflight PASS",
        env["toolchain_preflight"].get("status") == "PASS"
        and not env["toolchain_preflight"].get("errors"),
    )
    check(
        "raw_output_sha256",
        record["raw_output_sha256"] == _sha(raw),
        f"{record['raw_output_sha256']} vs {_sha(raw)}",
    )
    entries = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    for entry in entries:
        check(
            f"raw[{entry['name']}].sha256",
            _sha(entry["output"].encode("utf-8")) == entry["sha256"],
        )
    by_name = {e["name"]: e for e in entries}
    for name, gate in record["local_gates"].items():
        if "raw_output_sha256" in gate and name in by_name:
            check(
                f"local_gates[{name}] raw hash in JSONL",
                gate["raw_output_sha256"] == by_name[name]["sha256"],
            )
    for key in ("RED", "GREEN"):
        hit = [e for e in entries if e["sha256"] == record["tdd"][key]["raw_output_sha256"]]
        check(f"tdd.{key} raw log present", bool(hit))
    items = {a["task_id"]: a for a in manifest["artifacts"]}
    check("manifest record hash", items["OCOR-DEV-0048"]["sha256"] == _sha(evidence))
    check("manifest raw hash", items["OCOR-DEV-0048-RAW"]["sha256"] == _sha(raw))
    ids = [r["case_id"] for r in record["requirement_results"]]
    check("requirement case ids unique", len(ids) == len(set(ids)))
    mids = {
        r["case_id"]
        for r in manifest["requirement_results"]
        if r.get("task_id") == "OCOR-DEV-0048"
    }
    check("manifest lists every requirement case", set(ids) <= mids, sorted(set(ids) - mids)[:5])
    check("claims unchanged", record["claims"] == CLAIMS)
    others = [a for a in manifest["artifacts"] if not a["task_id"].startswith("OCOR-DEV-0048")]
    for artifact in others:
        path = "reports/evidence/G4/" + artifact["path"]
        check(
            f"other artifact {artifact['task_id']}",
            _sha(facts["other_artifacts"][path]) == artifact["sha256"],
        )
    return {
        "head": facts["head"],
        "status": "PASS" if not failures else "FAIL",
        "checked": len(checks),
        "failures": failures,
        "checks": checks,
    }


def _run(world: dict[str, Any]) -> dict[str, Any]:
    return _tool().check_candidate(
        world["record"], world["raw"], world["manifest"], world["evidence"], world["facts"]
    )


def test_clean_world_matches_the_source() -> None:
    world = _world()
    report = _run(world)
    assert report == _oracle(world)
    assert report["status"] == "PASS"
    assert report["failures"] == []


def test_input_digest_mismatch_is_reported() -> None:
    world = _world()
    world["facts"]["inputs_head"]["reports/x.json"] = "b" * 64
    world["facts"]["inputs_commit"]["reports/x.json"] = "b" * 64
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["inputs[reports/x.json]"]


def test_missing_measured_input_is_reported() -> None:
    world = _world()
    del world["facts"]["inputs_head"]["reports/x.json"]
    report = _run(world)
    assert report["failures"] == [
        "inputs[reports/x.json]",
        "input reports/x.json identical at commit and head",
    ]
    assert report["checks"][1]["detail"] == "no measured value"


def test_commit_ancestry_and_changed_paths() -> None:
    world = _world()
    world["facts"]["commit_is_ancestor"] = False
    world["facts"]["changed_after_commit"] = [EVIDENCE, "reports/other.json"]
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == [
        "commit is ancestor of head",
        "commit..head touches only evidence outputs",
    ]


def test_inputs_changed_between_commit_and_head() -> None:
    world = _world()
    world["facts"]["inputs_tree_at_head"] = "f" * 40
    world["facts"]["inputs_commit"]["reports/x.json"] = "b" * 64
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == [
        "inputs_tree unchanged between commit and head",
        "input reports/x.json identical at commit and head",
    ]


def test_environment_declarations_are_checked() -> None:
    world = _world()
    environment = world["record"]["environment"]
    environment["acquired_from_head"] = HEAD
    environment["toolchain"] = {"python": "3.11.9"}
    environment["toolchain_preflight"] = {
        "commands": {"python": "3.12.11"},
        "status": "FAIL",
        "errors": ["python"],
    }
    world["facts"]["main_head_is_on_origin_main"] = False
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == [
        "environment.acquired_from_head == commit",
        "environment.main_head is a commit of origin/main",
        "environment.toolchain matches preflight",
        "toolchain preflight PASS",
    ]


def test_raw_hash_and_entries_are_checked() -> None:
    world = _world()
    world["record"]["raw_output_sha256"] = "0" * 64
    entries = [json.loads(line) for line in world["raw"].decode().splitlines()]
    entries[0]["output"] = "tampered"
    world["raw"] = "".join(json.dumps(e) + "\n" for e in entries).encode()
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["raw_output_sha256", "raw[red].sha256", "manifest raw hash"]


def test_local_gate_hash_must_be_in_the_jsonl() -> None:
    world = _world()
    world["record"]["local_gates"]["red"] = {"raw_output_sha256": "2" * 64}
    world["record"]["local_gates"]["absent"] = {"raw_output_sha256": "3" * 64}
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["local_gates[red] raw hash in JSONL"]


def test_tdd_logs_must_be_present() -> None:
    world = _world()
    world["record"]["tdd"]["GREEN"]["raw_output_sha256"] = "4" * 64
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["tdd.GREEN raw log present"]


def test_manifest_hashes_are_checked() -> None:
    world = _world()
    world["manifest"]["artifacts"][0]["sha256"] = "5" * 64
    world["manifest"]["artifacts"][1]["sha256"] = "6" * 64
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["manifest record hash", "manifest raw hash"]


def test_missing_manifest_entries_are_failed_checks() -> None:
    world = _world()
    world["manifest"]["artifacts"] = world["manifest"]["artifacts"][2:]
    report = _run(world)
    assert report["failures"] == ["manifest record hash", "manifest raw hash"]
    assert [
        c["detail"] for c in report["checks"] if c["check"] in ("manifest record hash", "manifest raw hash")
    ] == ["", ""]


def test_requirement_ids_are_unique_and_listed() -> None:
    world = _world()
    world["record"]["requirement_results"] = [{"case_id": "case-1"}, {"case_id": "case-1"}]
    world["manifest"]["requirement_results"] = [{"task_id": "OCOR-DEV-0048", "case_id": "case-1"}]
    world["record"]["requirement_results"].append({"case_id": "case-3"})
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["requirement case ids unique", "manifest lists every requirement case"]


def test_claims_must_be_unchanged() -> None:
    world = _world()
    world["record"]["claims"]["E1"] = 1
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["claims unchanged"]


def test_other_artifacts_are_checked() -> None:
    world = _world()
    world["facts"]["other_artifacts"]["reports/evidence/G4/OTHER-1.json"] = b"changed"
    report = _run(world)
    assert report == _oracle(world)
    assert report["failures"] == ["other artifact OCOR-DEV-OTHER-1"]
    del world["facts"]["other_artifacts"]["reports/evidence/G4/OTHER-1.json"]
    report = _run(world)
    assert report["failures"] == ["other artifact OCOR-DEV-OTHER-1"]
    assert report["checks"][-1]["detail"] == "no blob"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("head", "d" * 39),
        ("head", "D" * 40),
        ("head", ""),
        ("head", 40),
        ("commit_is_ancestor", 1),
        ("changed_after_commit", "reports/x"),
        ("inputs_head", []),
        ("inputs_tree_at_commit", 40),
        ("main_head_is_on_origin_main", "yes"),
        ("other_artifacts", {"p": "text"}),
    ],
)
def test_malformed_facts_are_refused(field: str, value: object) -> None:
    world = _world()
    world["facts"][field] = value
    with pytest.raises(ValueError):
        _run(world)


def test_missing_fact_is_refused() -> None:
    world = _world()
    del world["facts"]["inputs_commit"]
    with pytest.raises(ValueError, match="missing inputs_commit"):
        _run(world)


@pytest.mark.parametrize(
    "raw",
    [
        "text",
        b"\xff\xfe",
        b"not json\n",
        b'{"name": "", "output": "x", "sha256": "0"}\n',
        b'{"name": "x", "output": "x", "sha256": "0"}\n',
        b'{"name": "x", "output": 1, "sha256": "0"}\n',
    ],
)
def test_malformed_raw_is_refused(raw: object) -> None:
    world = _world()
    world["raw"] = raw
    with pytest.raises(ValueError):
        _run(world)


def test_malformed_record_and_manifest_are_refused() -> None:
    world = _world()
    world["record"] = []
    with pytest.raises(ValueError, match="record: not a mapping"):
        _run(world)
    world = _world()
    world["record"]["raw_output_sha256"] = "non-ascii-\u00e9"
    with pytest.raises(ValueError, match="not a lowercase sha256"):
        _run(world)
    world = _world()
    world["manifest"]["artifacts"] = {}
    with pytest.raises(ValueError, match="manifest.artifacts: not a list"):
        _run(world)
    world = _world()
    world["manifest"]["artifacts"][0]["path"] = ""
    with pytest.raises(ValueError, match="empty"):
        _run(world)
    world = _world()
    world["evidence"] = "text"
    with pytest.raises(ValueError, match="evidence: not bytes"):
        _run(world)


def test_generated_worlds_match_the_source() -> None:
    generator = random.Random(176176)
    for _ in range(40):
        world = _world()
        record = world["record"]
        facts = world["facts"]
        manifest = world["manifest"]
        match generator.randrange(10):
            case 0:
                path = generator.choice(list(record["inputs"]))
                facts["inputs_head"][path] = "%064x" % generator.getrandbits(256)
            case 1:
                facts["commit_is_ancestor"] = generator.random() < 0.5
                facts["changed_after_commit"] = generator.choice(
                    [[EVIDENCE], [EVIDENCE, RAW], [EVIDENCE, "extra.json"], []]
                )
            case 2:
                facts["inputs_tree_at_head"] = "%040x" % generator.getrandbits(160)
            case 3:
                record["environment"]["toolchain_preflight"]["status"] = generator.choice(
                    ["PASS", "FAIL"]
                )
                record["environment"]["toolchain_preflight"]["errors"] = generator.choice(
                    [[], ["python"]]
                )
            case 4:
                entries = [json.loads(line) for line in world["raw"].decode().splitlines()]
                entry = generator.choice(entries)
                entry["output"] = entry["output"] + str(generator.randrange(3))
                world["raw"] = "".join(json.dumps(e) + "\n" for e in entries).encode()
                record["raw_output_sha256"] = _sha(world["raw"])
            case 5:
                gate = generator.choice(list(record["local_gates"]))
                record["local_gates"][gate]["raw_output_sha256"] = "%064x" % generator.getrandbits(
                    256
                )
            case 6:
                key = generator.choice(["RED", "GREEN"])
                record["tdd"][key]["raw_output_sha256"] = generator.choice(
                    [record["tdd"][key]["raw_output_sha256"], "7" * 64]
                )
            case 7:
                manifest["artifacts"][0]["sha256"] = generator.choice(
                    [manifest["artifacts"][0]["sha256"], "8" * 64]
                )
            case 8:
                record["requirement_results"].append(
                    {"case_id": generator.choice(["case-1", "case-2", "case-9"])}
                )
            case 9:
                record["claims"]["E2"] = generator.choice([0, 1])
        assert _run(world) == _oracle(world)
