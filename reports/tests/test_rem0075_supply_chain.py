"""REM-0075: compare the evidence CLI with the exact six-source scanner."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/supply_chain.py"
WORKFLOW = ROOT / ".github/workflows/ocor-supply-chain.yml"
PROFILE = "d575d51b1c89de9acc99110e07e06e109753d683473d25a240e9eec01b20633e"
REGISTRY = Path(
    "reports/assurance/OCOR-DEV-REM-0034-RCCAD/synthetic-secret-occurrences.json"
)
SEALED = Path("reports/evidence/G5/OCOR-DEV-0050.requalified-rem0019-marker.json")
LOCK = Path("ocor-runtime/uv.lock")
REPORTS = {"static", "secrets", "dependencies", "summary", "sbom.cdx"}
MARKER = b"AK" + b"IA" + b"A" * 16


def put(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    (tmp_path / ".git").mkdir()
    put(tmp_path / REGISTRY, (ROOT / REGISTRY).read_bytes())
    root = tmp_path / "source"
    put(root / LOCK, b"version = 1\npackage = []\n")
    return root


def compare(tree: Path, blockers: int) -> dict[str, Any]:
    # The pinned workflow body is an independent, offline copy of the historical CLI.
    checkout = tree.parent
    source = (
        WORKFLOW.read_text()
        .split("python - <<'PY'\n", 1)[1]
        .split("\n          PY\n", 1)[0]
    )
    script = (textwrap.dedent(source) + "\n").encode()
    assert hashlib.sha256(script).hexdigest() == PROFILE
    reference = checkout / "original.py"
    reference.write_bytes(script)
    output = tree / "out" / "reports"
    snapshots = []
    for command in (reference, TOOL):
        put(output / "stale.py", b"exec('old')\n")
        put(output / "static.json", MARKER)
        result = subprocess.run(
            [sys.executable, str(command)],
            cwd=tree,
            env=os.environ
            | {
                "OCOR_SCAN_ROOT": ".",
                "OCOR_SCAN_OUTPUT": "out/reports",
                "OCOR_SCANNER_VERSION": "1.1.0-test",
            },
            capture_output=True,
            timeout=30,
        )
        assert result.returncode == int(bool(blockers)), result.stderr
        assert result.stderr == b""
        assert {p.name for p in output.iterdir()} == {f"{k}.json" for k in REPORTS} | {
            "stale.py"
        }
        files = {k: (output / f"{k}.json").read_bytes() for k in REPORTS}
        assert json.loads(result.stdout) == json.loads(files["summary"])
        assert json.loads(result.stdout)["blocking_findings"] == blockers
        assert json.loads(result.stdout)["scanner_version"] == "1.1.0-test"
        snapshots.append((result.stdout, files))
        for name in REPORTS:
            (output / f"{name}.json").unlink()
    assert snapshots[0] == snapshots[1]
    return {k: json.loads(data) for k, data in snapshots[1][1].items()}


def test_clean_selection_and_output_exclusion(tree: Path) -> None:
    for folder in (".git", ".ocor", ".venv", "__pycache__"):
        put(tree / "nested" / folder / "x.py", b"exec('ignored')\n#" + MARKER)
    put(tree / "ignored.bin", MARKER)
    put(tree / "binary.txt", b"\xff" + MARKER)
    put(tree / "safe.py", b"obj.eval('x')\ncall(shell=1)\nraise RuntimeError\n")
    result = compare(tree, 0)
    assert result["summary"]["result"] == "PASS"
    assert result["secrets"]["suspended_findings"] == []
    assert result["sbom.cdx"]["components"] == []


@pytest.mark.parametrize("size", [1_999_999, 2_000_000, 2_000_001])
def test_byte_ceiling(tree: Path, size: int) -> None:
    data = b"eval('1')\n#" + MARKER + "è".encode()
    put(tree / "out" / "reports2" / "boundary.PY", data.ljust(size))
    expected = int(size <= 2_000_000)
    reports = compare(tree, 2 * expected)
    for name in ("static", "secrets"):
        assert reports[name]["blocking_findings"] == expected


def test_static_order_and_diagnostics(tree: Path) -> None:
    put(tree / "z.py", b"if :\n")
    put(tree / "a.py", b"f(shell=True)\neval(x)\nexec(y)\n")
    findings = compare(tree, 4)["static"]["findings"]
    assert [(f["path"], f["rule_id"], f["line"]) for f in findings] == [
        ("a.py", "DYNAMIC_CODE_EXECUTION", 2),
        ("a.py", "DYNAMIC_CODE_EXECUTION", 3),
        ("a.py", "SUBPROCESS_SHELL_TRUE", 1),
        ("z.py", "PYTHON_SYNTAX_ERROR", 1),
    ]


def test_text_extensions_patterns_and_locations(tree: Path) -> None:
    for ext in ("json", "md", "proto", "py", "toml", "ttl", "txt", "yaml", "YML"):
        put(tree / f"report.{ext}", b"\n#" + MARKER)
    put(
        tree / "more.txt",
        b"ghp" + b"_" + b"A" * 36 + b"\n-----BEGIN " + b"PRIVATE KEY-----",
    )
    findings = compare(tree, 11)["secrets"]["findings"]
    assert [f["rule_id"] for f in findings] == ["GITHUB_TOKEN", "PRIVATE_KEY"] + [
        "AWS_ACCESS_KEY"
    ] * 9
    assert [f["line"] for f in findings] == [1] + [2] * 10


@pytest.mark.parametrize("case", ["valid", "tampered", "oversize", "binary", "copy"])
def test_sealed_binding(tree: Path, case: str) -> None:
    data = (ROOT / SEALED).read_bytes()
    if case == "copy":
        put(tree / "copy.json", data)
    put(
        tree / SEALED,
        {"tampered": data + b" ", "oversize": b" " * 2_000_001, "binary": b"\xff"}.get(
            case, data
        ),
    )
    reports = compare(tree, {"valid": 0, "tampered": 5, "copy": 3}.get(case, 1))
    secrets = reports["secrets"]
    if case in {"valid", "copy"}:
        assert {f["registry_entry_id"] for f in secrets["suspended_findings"]} == {
            "REM0034-140",
            "REM0034-141",
            "REM0034-175",
        }
        assert reports["summary"]["suspended_findings"] == secrets["suspended_findings"]
        assert all(f["path"] == "copy.json" for f in secrets["findings"])
    else:
        assert not secrets["suspended_findings"]
        assert any(
            f["rule_id"] == "SYNTHETIC_RECORD_BINDING_INVALID"
            for f in secrets["findings"]
        )


@pytest.mark.parametrize(
    "case", ["missing", "duplicate", "changed", "type", "reformatted"]
)
def test_checkout_registry_is_the_only_authority(tree: Path, case: str) -> None:
    path = tree.parent / REGISTRY
    put(tree / REGISTRY, path.read_bytes())
    registry = json.loads(path.read_bytes())
    put(tree / SEALED, (ROOT / SEALED).read_bytes())
    if case == "missing":
        path.unlink()
    elif case == "duplicate":
        path.write_text('{"schema_version":"1.0",' + json.dumps(registry)[1:])
    else:
        if case == "type":
            registry["entries"][0]["element"] = True
        if case == "changed":
            registry["entries"][0]["rule_id"] = "PRIVATE"
        path.write_text(json.dumps(registry, separators=(",", ":")))
    valid = case == "reformatted"
    result = compare(tree, 0 if valid else 4)["secrets"]
    assert len(result["suspended_findings"]) == (3 if valid else 0)
    if not valid:
        assert result["findings"][0]["rule_id"] == "SYNTHETIC_REGISTRY_INVALID"


@pytest.mark.parametrize("case", ["absent", "malformed"])
def test_unreadable_lock(tree: Path, case: str) -> None:
    if case == "absent":
        (tree / LOCK).unlink()
    else:
        put(tree / LOCK, b"[")
    assert (
        compare(tree, 1)["dependencies"]["findings"][0]["rule_id"] == "LOCK_UNREADABLE"
    )


def test_non_utf8_lock_is_a_typed_finding(tree: Path) -> None:
    put(tree / LOCK, b"\xff\xfe")
    result = run_tool(tree, tool_environment())
    assert result.returncode == 1
    assert result.stderr == b""
    dependencies = json.loads((tree / "out/typed/dependencies.json").read_bytes())
    assert [f["rule_id"] for f in dependencies["findings"]] == ["LOCK_UNREADABLE"]


def test_packages_and_sbom(tree: Path) -> None:
    valid = "sha256:" + "a" * 64
    other = "sha256:" + "b" * 64
    (tree / LOCK).write_text(f"""
[[package]]
name = "z"
version = "1"
source = {{registry = "local"}}
license = "GPL-3.0"
wheels = [{{hash = "bad"}}]
[[package]]
name = "a"
version = "2"
source = {{registry = "local"}}
sdist = {{hash = "{other}"}}
wheels = [{{hash = "{valid}"}}, {{hash = "{other}"}}]
[[package]]
name = "missing"
version = "3"
source = {{registry = "local"}}
[[package]]
name = "local"
version = "4"
[[package]]
name = "unversioned"
""")
    reports = compare(tree, 4)
    assert [f["rule_id"] for f in reports["dependencies"]["findings"]] == [
        "UNVERSIONED_DEPENDENCY",
        "MISSING_OR_INVALID_ARTIFACT_HASH",
        "DISALLOWED_LICENSE",
        "MISSING_OR_INVALID_ARTIFACT_HASH",
    ]
    sbom = reports["sbom.cdx"]
    assert [c["name"] for c in sbom["components"]] == ["a", "local", "missing", "z"]
    assert [h["content"] for h in sbom["components"][0]["hashes"]] == [
        "a" * 64,
        "b" * 64,
    ]
    assert (
        sbom["metadata"]["properties"][0]["value"]
        == hashlib.sha256((tree / LOCK).read_bytes()).hexdigest()
    )


def run_tool(tree: Path, environment: dict[str, str]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, str(TOOL)],
        cwd=tree,
        env=environment,
        capture_output=True,
        timeout=30,
    )


def tool_environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "OCOR_SCAN_ROOT": ".",
            "OCOR_SCAN_OUTPUT": "out/typed",
            "OCOR_SCANNER_VERSION": "1.1.0-test",
        }
    )
    return environment


def test_non_utf8_python_source_is_a_typed_finding(tree: Path) -> None:
    put(tree / "bad.py", b"\xff\xfe")
    result = run_tool(tree, tool_environment())
    assert result.returncode == 1
    assert result.stderr == b""
    static = json.loads((tree / "out/typed/static.json").read_bytes())
    assert [f["rule_id"] for f in static["findings"]] == ["PYTHON_ENCODING_ERROR"]


@pytest.mark.parametrize("shape", ['["not-a-table"]', "{a = 1}", '"text"'])
def test_malformed_package_tables_are_a_typed_finding(tree: Path, shape: str) -> None:
    put(tree / LOCK, f"version = 1\npackage = {shape}\n".encode())
    result = run_tool(tree, tool_environment())
    assert result.returncode == 1
    assert result.stderr == b""
    dependencies = json.loads((tree / "out/typed/dependencies.json").read_bytes())
    assert [f["rule_id"] for f in dependencies["findings"]] == ["LOCK_MALFORMED"]


@pytest.mark.parametrize(
    "package",
    [
        "[{name = 123}]",
        "[{version = true}]",
        '[{license = {id = "MIT"}}]',
        '[{source = "registry"}]',
        '[{sdist = "x"}]',
        "[{wheels = [1]}]",
        "[{wheels = [{hash = 1}]}]",
    ],
)
def test_malformed_package_fields_are_a_typed_finding(
    tree: Path, package: str
) -> None:
    put(tree / LOCK, f"version = 1\npackage = {package}\n".encode())
    result = run_tool(tree, tool_environment())
    assert result.returncode == 1
    assert result.stderr == b""
    dependencies = json.loads((tree / "out/typed/dependencies.json").read_bytes())
    assert [f["rule_id"] for f in dependencies["findings"]] == ["LOCK_MALFORMED"]


@pytest.mark.parametrize(
    "missing", ["OCOR_SCAN_ROOT", "OCOR_SCAN_OUTPUT", "OCOR_SCANNER_VERSION"]
)
def test_missing_configuration_is_a_typed_error(tree: Path, missing: str) -> None:
    environment = tool_environment()
    del environment[missing]
    result = run_tool(tree, environment)
    assert result.returncode == 2
    assert result.stderr == b""
    payload = json.loads(result.stdout)
    assert payload["result"] == "ERROR"
    assert missing in payload["error"]
