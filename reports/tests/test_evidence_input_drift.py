#!/usr/bin/env python3
"""Regression tests for scripts/validate_evidence_input_drift.py.

These tests are hermetic: they build a temporary repository fixture and assert the
validator's fail-closed behaviour (PASS on matching inputs, FAIL on drift or missing
files) without depending on the drift state of the real repository.
"""

from __future__ import annotations

import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "scripts" / "validate_evidence_input_drift.py"
HEAD_GATE = ROOT / "scripts" / "validate_current_evidence_head.py"

_TASK = "OCOR-DEV-9999"
_CONTENT = b"governed evidence input\n"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_fixture(base: Path, inputs: dict[str, str], tasks: list[str]) -> None:
    (base / "reports" / "development").mkdir(parents=True)
    (base / "reports" / "evidence" / "G9").mkdir(parents=True)
    state = {"completed_evidence_tasks": tasks}
    (base / "reports" / "development" / "EXECUTION_STATE.json").write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    _write_json(
        base / "reports/evidence/G9/MANIFEST.json",
        {
            "artifacts": [{"task_id": _TASK, "path": f"{_TASK}.json"}],
        },
    )
    record = {
        "task_id": _TASK,
        "record_id": _TASK + "-original",
        "commit": "0" * 40,
        "created_at": "2026-10-01T00:00:00Z",
        "inputs": {"inputs_tree": "0" * 40, **inputs},
    }
    (base / "reports" / "evidence" / "G9" / f"{_TASK}.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _run_validator(base: Path) -> subprocess.CompletedProcess[str]:
    return _run(VALIDATOR, base)


class EvidenceInputDriftValidatorTests(unittest.TestCase):
    def test_accepts_matching_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "ocor-runtime" / "src").mkdir(parents=True)
            target = base / "ocor-runtime" / "src" / "kernel.py"
            target.write_bytes(_CONTENT)
            _build_fixture(
                base, {"ocor-runtime/src/kernel.py": _sha256(_CONTENT)}, [_TASK]
            )
            result = _run_validator(base)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual("PASS", json.loads(result.stdout)["status"])

    def test_rejects_drifted_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "module.py"
            target.write_bytes(b"current content")
            _build_fixture(base, {"module.py": _sha256(b"original content")}, [_TASK])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            self.assertEqual("FAIL", payload["status"])
            self.assertIn("module.py", {f["path"] for f in payload["findings"]})

    def test_rejects_missing_input_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _build_fixture(base, {"deleted.py": _sha256(_CONTENT)}, [_TASK])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            findings = payload["findings"]
            self.assertTrue(
                any(
                    f["path"] == "deleted.py" and f["reason"] == "file missing at HEAD"
                    for f in findings
                )
            )

    def test_rejects_task_without_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _build_fixture(base, {}, [_TASK, "OCOR-DEV-8888"])
            result = _run_validator(base)
            self.assertNotEqual(0, result.returncode)
            payload = json.loads(result.stdout)
            self.assertTrue(
                any(f["task_id"] == "OCOR-DEV-8888" for f in payload["findings"])
            )

    def test_ignores_inputs_tree_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "module.py"
            target.write_bytes(_CONTENT)
            _build_fixture(base, {"module.py": _sha256(_CONTENT)}, [_TASK])
            # Corrupt only the tree-level digest; per-file hash still matches.
            record_path = base / "reports" / "evidence" / "G9" / f"{_TASK}.json"
            record = json.loads(record_path.read_text(encoding="utf-8"))
            record["inputs"]["inputs_tree"] = "f" * 40
            record_path.write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            result = _run_validator(base)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual("PASS", json.loads(result.stdout)["status"])


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")


def _run(script: Path, base: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), "--root", str(base), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )


# Nodes have a canonical identity and one optional predecessor. Aliases in
# presented records are a fixture detail and never enter the graph oracle.
_GRAPHS: dict[str, tuple[tuple[str, str | None], ...]] = {
    "single": (("a", None),),
    "chain": (("a", None), ("b", "a"), ("c", "b")),
    "alias": (("a", None), ("b", "a")),
    "fork": (("a", None), ("b", "a"), ("c", "a")),
    "disconnected": (("a", None), ("b", None)),
    "self-edge": (("a", "a"),),
    "cycle": (("a", "b"), ("b", "a"), ("c", None)),
    "identity-collision": (("a", None), ("a", None)),
    "unknown-predecessor": (("a", None), ("b", "z")),
}


def _oracle_head(nodes: tuple[tuple[str, str | None], ...]) -> str | None:
    edges = dict(nodes)
    if len(edges) != len(nodes):
        return None
    successors = Counter(
        predecessor for predecessor in edges.values() if predecessor is not None
    )
    if any(
        predecessor not in edges or count > 1
        for predecessor, count in successors.items()
    ):
        return None
    for node in edges:
        seen: set[str] = set()
        current: str | None = node
        while current is not None:
            if current in seen:
                return None
            seen.add(current)
            current = edges[current]
    heads = edges.keys() - successors.keys()
    return next(iter(heads)) if len(heads) == 1 else None


def _write_graph(
    base: Path,
    nodes: tuple[tuple[str, str | None], ...],
    *,
    permutation: int,
    reversed_dates: bool,
    head_digest: object,
    alias: str = "none",
) -> None:
    evidence = base / "reports/evidence/G9"
    _write_json(
        base / "reports/development/EXECUTION_STATE.json",
        {"completed_evidence_tasks": [_TASK]},
    )
    (base / "subject.py").write_bytes(_CONTENT)
    head = _oracle_head(nodes)
    order = list(range(len(nodes)))
    random.Random(permutation).shuffle(order)
    manifest: list[dict[str, str]] = []
    old_name = f"{order[0]}-record.json"
    old_relative = f"reports/evidence/G9/{old_name}"
    for index, (identity, predecessor) in enumerate(nodes):
        name = f"{order[index]}-record.json"
        day = len(nodes) - index if reversed_dates else index + 1
        payload: dict[str, object] = {
            "task_id": _TASK,
            "record_id": identity,
            "created_at": f"2026-10-{day:02d}T00:00:00Z",
            "inputs": {
                "subject.py": head_digest if identity == head else _sha256(_CONTENT)
            },
        }
        if alias != "none" and index == 0:
            del payload["record_id"]
        if predecessor is not None:
            payload["supersedes"] = old_relative if alias != "none" else predecessor
        _write_json(evidence / name, payload)
        manifest.append({"path": name, "task_id": _TASK})
    random.Random(permutation + 1).shuffle(manifest)
    _write_json(evidence / "MANIFEST.json", {"artifacts": manifest})
    if alias in {"valid", "inconsistent"}:
        _write_json(
            base
            / f"reports/assurance/OCOR-DEV-REM-0068-RCCAD/reconciliation/{_TASK}.json",
            {
                "remaining_head": str(head) if alias == "valid" else "unknown-head",
                "reconciles": {old_relative: "a"},
                "selection_proof": {
                    "selected_path": f"reports/evidence/G9/{order[-1]}-record.json"
                },
                "supersedes": ["a"],
            },
        )


@pytest.mark.parametrize(
    ("shape", "permutation", "reversed_dates"),
    list(product(_GRAPHS, (7, 42), (False, True))),
)
def test_common_selection_graph_matrix(
    tmp_path: Path, shape: str, permutation: int, reversed_dates: bool
) -> None:
    nodes = _GRAPHS[shape]
    head = _oracle_head(nodes)
    _write_graph(
        tmp_path,
        nodes,
        permutation=permutation,
        reversed_dates=reversed_dates,
        head_digest=_sha256(_CONTENT),
        alias="valid" if shape == "alias" else "none",
    )
    structural = _run(HEAD_GATE, tmp_path)
    structure = json.loads(structural.stdout)
    assert structural.returncode == (0 if head is not None else 1), structure
    assert structure["validated_heads"] == (
        {_TASK: head} if head is not None else {}
    ), structure

    drift = _run(VALIDATOR, tmp_path)
    observed = json.loads(drift.stdout)
    assert drift.returncode == structural.returncode, (
        structure,
        observed,
        drift.stderr,
    )
    if head is None:
        assert observed["checked_tasks"] == observed["checked_inputs"] == 0
        codes = {
            entry["code"]
            for entry in structure["findings"]
            if entry["task_id"] == _TASK
        }
        assert codes and any(
            entry["task_id"] == _TASK and any(code in entry["reason"] for code in codes)
            for entry in observed["findings"]
        ), observed
    else:
        assert (observed["checked_tasks"], observed["checked_inputs"]) == (1, 1)


@pytest.mark.parametrize("alias", ["missing", "inconsistent"])
def test_common_selection_rejects_unproven_alias(tmp_path: Path, alias: str) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["alias"],
        permutation=7,
        reversed_dates=False,
        head_digest=_sha256(_CONTENT),
        alias=alias,
    )
    structural = _run(HEAD_GATE, tmp_path)
    structure = json.loads(structural.stdout)
    assert structural.returncode == 1 and not structure["validated_heads"], structure
    drift = _run(VALIDATOR, tmp_path)
    assert drift.returncode == 1 and json.loads(drift.stdout)["checked_inputs"] == 0, (
        drift.stdout
    )


@pytest.mark.parametrize("digest", [_sha256(b"different"), "not-a-sha256", False, None])
def test_common_selection_checks_the_selected_inputs(
    tmp_path: Path, digest: object
) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["chain"],
        permutation=7,
        reversed_dates=True,
        head_digest=digest,
    )
    structural = _run(HEAD_GATE, tmp_path)
    assert structural.returncode == 0, structural.stdout
    assert json.loads(structural.stdout)["validated_heads"] == {_TASK: "c"}
    drift = _run(VALIDATOR, tmp_path)
    observed = json.loads(drift.stdout)
    assert drift.returncode == 1, (observed, drift.stderr)
    assert len(observed["findings"]) == 1
    assert observed["findings"][0]["path"] == "subject.py"
    assert observed["findings"][0]["task_id"] == _TASK


@pytest.mark.parametrize(
    ("relative", "invalid"),
    list(
        product(
            (
                "reports/development/EXECUTION_STATE.json",
                "reports/evidence/G9/MANIFEST.json",
                "reports/evidence/G9/0-record.json",
            ),
            (None, b"\xff", b"{", b"[]"),
        )
    ),
)
def test_common_selection_rejects_missing_or_malformed_source(
    tmp_path: Path, relative: str, invalid: bytes | None
) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["single"],
        permutation=7,
        reversed_dates=False,
        head_digest=_sha256(_CONTENT),
    )
    target = tmp_path / relative
    if invalid is None:
        target.unlink()
    else:
        target.write_bytes(invalid)
    structural = _run(HEAD_GATE, tmp_path)
    structure = json.loads(structural.stdout)
    assert structural.returncode == 1 and not structure["validated_heads"], structure
    drift = _run(VALIDATOR, tmp_path)
    assert drift.returncode == 1 and not drift.stderr, (drift.stdout, drift.stderr)
    assert json.loads(drift.stdout)["status"] == "FAIL"


@pytest.mark.parametrize("override", ["state", "evidence-dir"])
def test_common_selection_uses_only_the_explicit_source(
    tmp_path: Path, override: str
) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["single"],
        permutation=7,
        reversed_dates=False,
        head_digest=_sha256(_CONTENT),
    )
    if override == "state":
        default = tmp_path / "reports/development/EXECUTION_STATE.json"
    else:
        default = tmp_path / "reports/evidence"
    alternate = tmp_path / "alternate"
    default.rename(alternate)
    selected = _run(VALIDATOR, tmp_path, f"--{override}", str(alternate))
    assert selected.returncode == 0, (selected.stdout, selected.stderr)
    assert json.loads(selected.stdout)["checked_inputs"] == 1
    assert _run(VALIDATOR, tmp_path).returncode == 1

    alternate.rename(default)
    if override == "state":
        alternate.write_bytes(b"[]")
    else:
        alternate.mkdir()
        (alternate / "MANIFEST.json").write_bytes(b"[]")
    rejected = _run(VALIDATOR, tmp_path, f"--{override}", str(alternate))
    assert rejected.returncode == 1 and not rejected.stderr, (
        rejected.stdout,
        rejected.stderr,
    )
    assert json.loads(rejected.stdout)["status"] == "FAIL"


def test_common_selection_uses_acquired_record_bytes(tmp_path: Path) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["chain"],
        permutation=7,
        reversed_dates=False,
        head_digest=_sha256(_CONTENT),
    )
    head = next(
        path
        for path in (tmp_path / "reports/evidence/G9").glob("*-record.json")
        if json.loads(path.read_bytes())["record_id"] == "c"
    )
    # Count reads in the CLI subprocess without importing either selector into
    # the test oracle. A second read would be a different observation.
    harness = """
import json
import runpy
import sys

script, root, head = sys.argv[1:]
sys.path.insert(0, script.rsplit('/', 1)[0])
sys.argv = [script, '--root', root]
reads = 0

def observe(event, args):
    global reads
    if event == 'open' and args[0] == head and args[1] == 'r':
        reads += 1

sys.addaudithook(observe)
try:
    runpy.run_path(script, run_name='__main__')
finally:
    print(json.dumps({'record_reads': reads}), file=sys.stderr)
"""
    result = subprocess.run(
        [sys.executable, "-c", harness, str(VALIDATOR), str(tmp_path), str(head)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert json.loads(result.stdout)["checked_inputs"] == 1
    assert json.loads(result.stderr) == {"record_reads": 1}


def test_common_selection_preserves_the_git_and_manifest_projections(
    tmp_path: Path,
) -> None:
    _write_graph(
        tmp_path,
        _GRAPHS["chain"],
        permutation=7,
        reversed_dates=True,
        head_digest=_sha256(_CONTENT),
    )
    head = next(
        path.relative_to(tmp_path).as_posix()
        for path in (tmp_path / "reports/evidence/G9").glob("*-record.json")
        if json.loads(path.read_bytes())["record_id"] == "c"
    )
    for args in (
        ("init", "--quiet"),
        ("add", "."),
        (
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--quiet",
            "-m",
            "Evidence fixture",
        ),
    ):
        subprocess.run(
            ["git", *args], cwd=tmp_path, check=True, capture_output=True, timeout=15
        )
    committed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout.strip()
    fs = _run(HEAD_GATE, tmp_path)
    assert fs.returncode == 0, (fs.stdout, fs.stderr)
    (tmp_path / "reports/development/EXECUTION_STATE.json").write_bytes(b"not JSON")
    git = _run(HEAD_GATE, tmp_path, "--execution-commit", committed, "--record", head)
    assert git.returncode == 0, (git.stdout, git.stderr)
    assert (
        json.loads(git.stdout)["validated_heads"]
        == json.loads(fs.stdout)["validated_heads"]
        == {_TASK: "c"}
    )
    manifest_path = "reports/evidence/G9/MANIFEST.json"
    e3 = _run(HEAD_GATE, tmp_path, "--manifest", manifest_path)
    assert e3.returncode == 0, (e3.stdout, e3.stderr)
    assert json.loads(e3.stdout)["validated_heads"] == {}
    (tmp_path / manifest_path).write_bytes(b"[]")
    rejected = _run(HEAD_GATE, tmp_path, "--manifest", manifest_path)
    assert rejected.returncode == 1, (rejected.stdout, rejected.stderr)
    assert {row["code"] for row in json.loads(rejected.stdout)["findings"]} == {
        "UNREADABLE_JSON"
    }


@pytest.mark.parametrize("entry", ("E1", "drift", "E3"))
@pytest.mark.parametrize("fault", ("none", "enumeration", "read"))
def test_shared_filesystem_acquisition_reports_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    entry: str, fault: str,
) -> None:
    from scripts import validate_current_evidence_head as structural
    from scripts import validate_evidence_input_drift as drift

    _write_graph(tmp_path, _GRAPHS["single"], permutation=7, reversed_dates=False, head_digest=_sha256(_CONTENT))
    evidence = tmp_path / "reports/evidence/G9"
    record = evidence / "0-record.json"
    denied = PermissionError(13, "fixture denied access", str(evidence))
    if fault == "enumeration":
        scan = structural.os.scandir

        def fail_enumeration(path):  # type: ignore[no-untyped-def]
            if isinstance(path, (str, Path)) and Path(path) == evidence:
                raise denied
            return scan(path)

        monkeypatch.setattr(structural.os, "scandir", fail_enumeration)
    if fault == "read":
        read_bytes = Path.read_bytes

        def fail_read(path: Path) -> bytes:
            if path == record:
                raise denied
            return read_bytes(path)

        monkeypatch.setattr(Path, "read_bytes", fail_read)

    args = ["--root", str(tmp_path)]
    if entry == "E3":
        args += ["--manifest", "reports/evidence/G9/MANIFEST.json"]
    code = (drift if entry == "drift" else structural).main(args)
    output = capsys.readouterr()
    payload = json.loads(output.out)
    assert output.err == ""
    if fault == "none":
        assert (code, payload["status"], payload["findings"]) == (0, "PASS", [])
    else:
        assert (code, payload["status"]) == (1, "FAIL")
        key = "reason" if entry == "drift" else "code"
        assert "UNREADABLE_JSON" in {finding[key] for finding in payload["findings"]}
        empty_head = payload["checked_tasks"] == 0 if entry == "drift" else payload["validated_heads"] == {}
        assert empty_head


@pytest.mark.parametrize(
    ("kind", "fault"),
    [
        (kind, fault)
        for kind in ("tree", "point", "blob")
        for fault in ("none", "oserror", "nonzero", "timeout", "unbounded")
    ]
    + [(kind, fault) for kind in ("tree", "point") for fault in ("truncated", "empty-entry")],
)
def test_git_acquisition_is_bounded_and_rejects_partial_responses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    kind: str, fault: str,
) -> None:
    from scripts import validate_current_evidence_head as structural

    head = "reports/evidence/G9/1-record.json"
    recon = f"{structural.RECON_DIR}/{_TASK}.json"
    _write_graph(
        tmp_path, _GRAPHS["alias"], permutation=0, reversed_dates=False,
        head_digest=_sha256(_CONTENT), alias="valid",
    )
    for args in (
        ("init", "--quiet"),
        ("add", "."),
        ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
         "commit", "--quiet", "-m", "Evidence fixture"),
    ):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, timeout=15)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True, timeout=15).strip()
    run = subprocess.run
    observed: list[object] = []

    def inject(command, **kwargs):  # type: ignore[no-untyped-def]
        if kind == "tree":
            target = command[1] == "ls-tree" and "-r" in command
        elif kind == "point":
            target = command[1] == "ls-tree" and command[-1] == recon
        else:
            target = command[1] == "cat-file" and command[-1] == f"{commit}:{head}"
        if not target:
            return run(command, **kwargs)
        observed.append(kwargs.get("timeout"))
        if fault == "oserror":
            raise OSError("fixture Git unavailable")
        if fault == "timeout":
            raise subprocess.TimeoutExpired(command, timeout=1)
        if fault == "nonzero":
            return subprocess.CompletedProcess(command, 128, b"", b"fixture Git failed")
        result = run(command, **kwargs)
        if fault == "truncated":
            assert result.stdout.endswith(b"\0")
            result.stdout = result.stdout[:-1]
        if fault == "empty-entry":
            result.stdout = b"\0" + result.stdout
        return result

    monkeypatch.setattr(structural.subprocess, "run", inject)
    code = structural.main(["--root", str(tmp_path), "--execution-commit", commit, "--record", head])
    output = capsys.readouterr()
    payload = json.loads(output.out)
    assert output.err == ""
    assert observed, "the injection did not reach the selected adapter"
    if fault == "unbounded":
        assert all(isinstance(value, (int, float)) and 0 < value <= 120 for value in observed)
    if fault in {"none", "unbounded"}:
        assert (code, payload["status"], payload["validated_heads"]) == (0, "PASS", {_TASK: "b"})
    else:
        assert (code, payload["status"], payload["validated_heads"]) == (1, "FAIL", {})
        wanted = "RECONCILIATION_ABSENT" if kind == "point" else "UNREADABLE_JSON"
        assert wanted in {finding["code"] for finding in payload["findings"]}


def test_drift_reports_a_selected_input_read_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts import validate_evidence_input_drift as drift

    _write_graph(tmp_path, _GRAPHS["chain"], permutation=7, reversed_dates=True, head_digest=_sha256(_CONTENT))
    read_bytes = Path.read_bytes

    def fail_read(path: Path) -> bytes:
        if path == tmp_path / "subject.py":
            raise PermissionError(13, "fixture denied access", str(path))
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_read)
    assert drift.main(["--root", str(tmp_path)]) == 1
    output = capsys.readouterr()
    assert output.err == ""
    payload = json.loads(output.out)
    assert payload["checked_tasks"] == payload["checked_inputs"] == 1
    assert payload["findings"] == [{
        "task_id": _TASK, "path": "subject.py", "recorded_sha256": _sha256(_CONTENT), "head_sha256": None,
        "reason": "cannot read input at HEAD",
    }]


@pytest.mark.parametrize(
    ("path", "digest", "reason"),
    [("subject.py", value, "invalid input SHA-256") for value in (
        None, False, 1, [], {}, "", "0" * 63, "0" * 65, "A" * 64, "ａ" * 64,
    )]
    + [(value, _sha256(_CONTENT), "invalid input path") for value in (
        "", ".", "./subject.py", "child//subject.py", "child/../subject.py", "/subject.py",
    )],
)
def test_drift_rejects_bad_pin_before_reading_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    path: str, digest: object, reason: str,
) -> None:
    from scripts import validate_evidence_input_drift as drift

    _write_graph(tmp_path, _GRAPHS["single"], permutation=7, reversed_dates=False, head_digest=_sha256(_CONTENT))
    record = tmp_path / "reports/evidence/G9/0-record.json"
    data = json.loads(record.read_bytes())
    data["inputs"] = {path: digest}
    _write_json(record, data)

    def unexpected_read(_path: Path) -> str:
        pytest.fail("a malformed pin must be rejected before hashing the input")

    monkeypatch.setattr(drift, "sha256_of", unexpected_read)
    assert drift.main(["--root", str(tmp_path)]) == 1
    output = capsys.readouterr()
    assert output.err == ""
    [finding] = json.loads(output.out)["findings"]
    assert (finding["task_id"], finding["path"], finding["reason"]) == (_TASK, path, reason)


if __name__ == "__main__":
    unittest.main()
