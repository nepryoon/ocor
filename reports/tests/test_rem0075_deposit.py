"""REM-0075: the deposit procedure scans, redacts and indexes one artefact.

Every sample is synthetic. The scanner classes are the ones of DEPOSITI-REDATTI
(2026-12-17) plus the agent SPIFFE identifiers of REM-0075-REDESIGN (2026-12-18)
option B1. A deposit never reproduces a value: the index keeps classes,
positions, counts and, for SPIFFE identifiers, a placeholder mapped to a digest.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts/evidence_tools/deposit.py"
FAKE_HOST = "workstation-test-1"
FAKE_USER = "person-1"
UNIT = "reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts"
PUBLIC = "123+contributor@users.noreply.github.com"
PRIVATE_MAIL = "first.last" + "@private.invalid"
PRIVATE_IPS = ["192.168." + "7.9", "10." + "1.2.3", "172." + "16.4.5"]
KEY_HEADER = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
KEY_FOOTER = "-----END " + "OPENSSH PRIVATE KEY-----"
TOKEN = "ghp_" + "a" * 36
CREDENTIAL = "OCOR_LOCAL_POSTGRES_PASSWORD=" + "hunter2hunter2"
SPIFFE = "spiffe://example.org/" + "agent/join-token-abc"
SAMPLE = "\n".join(
    [
        f"/home/{FAKE_USER}/notes.txt",
        f"host {FAKE_HOST}",
        f"contact {PRIVATE_MAIL} and {PUBLIC}",
        "peer " + " and ".join(PRIVATE_IPS) + " and 127.0.0.1 and 8.8.8.8",
        KEY_HEADER,
        "AAAA",
        KEY_FOOTER,
        f"token {TOKEN}",
        CREDENTIAL,
        SPIFFE,
    ]
) + "\n"


def git(root: Path, *arguments: str) -> str:
    return (
        subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Tester",
                "-c",
                "user.email=" + PUBLIC,
                "-c",
                "commit.gpgsign=false",
                *arguments,
            ],
            cwd=root,
            timeout=10,
        )
        .decode()
        .strip()
    )


@pytest.fixture
def workspace(tmp_path: Path) -> dict[str, Any]:
    repository = tmp_path / "repository"
    (repository / "scripts/evidence_tools").mkdir(parents=True)
    shutil.copyfile(TOOL, repository / "scripts/evidence_tools/deposit.py")
    git(repository, "init", "-q")
    git(repository, "add", ".")
    git(repository, "commit", "-qm", "tool")
    home = tmp_path / "home"
    (home / ".ocor-codex").mkdir(parents=True)
    return {
        "commit": git(repository, "rev-parse", "HEAD"),
        "home": home,
        "repository": repository,
        "tmp": tmp_path,
    }


def invoke(
    workspace: dict[str, Any],
    source: Path,
    repository_path: str,
    *extra: str,
    index: Path | None = None,
    expect: int = 0,
) -> subprocess.CompletedProcess[bytes]:
    index = index if index is not None else workspace["tmp"] / "index.json"
    result = subprocess.run(
        [
            sys.executable,
            str(TOOL),
            "--source",
            str(source),
            "--repository-path",
            repository_path,
            "--index",
            str(index),
            "--execution-commit",
            workspace["commit"],
            "--hostname",
            FAKE_HOST,
            "--home",
            str(workspace["home"]),
            *extra,
        ],
        cwd=workspace["repository"],
        capture_output=True,
        timeout=120,
    )
    assert result.returncode == expect, result.stderr.decode(errors="replace")
    return result


def deposit_text(
    workspace: dict[str, Any],
    name: str,
    text: str,
    *extra: str,
    index: Path | None = None,
) -> dict[str, Any]:
    source = workspace["home"] / ".ocor-codex" / name
    source.write_text(text, encoding="utf-8")
    result = invoke(workspace, source, f"{UNIT}/{name}", *extra, index=index)
    return cast(dict[str, Any], json.loads(result.stdout))


def read_index(workspace: dict[str, Any], index: Path | None = None) -> dict[str, Any]:
    path = index if index is not None else workspace["tmp"] / "index.json"
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def test_every_class_is_detected_and_never_reproduced(workspace: dict[str, Any]) -> None:
    result = deposit_text(workspace, "campaign.json", SAMPLE)
    entry = result["artefact"]
    assert entry["redactions"] == {
        "credential_assignment": 1,
        "email": 1,
        "home_path": 1,
        "hostname": 1,
        "private_ipv4": 3,
        "private_key_header": 1,
        "spiffe_agent": 1,
        "token": 1,
    }
    assert entry["redacted"] is True
    deposited = (workspace["repository"] / UNIT / "campaign.json").read_text(encoding="utf-8")
    for value in (
        f"/home/{FAKE_USER}",
        FAKE_HOST,
        PRIVATE_MAIL,
        *PRIVATE_IPS,
        TOKEN,
        "hunter2hunter2",
        SPIFFE,
    ):
        assert value not in deposited
    assert PUBLIC in deposited
    assert "127.0.0.1" in deposited and "8.8.8.8" in deposited
    assert "SPIFFE-AGENT-1" in deposited
    assert entry["original_sha256"] != entry["deposited_sha256"]


def test_registry_has_one_position_per_substitution_and_never_a_value(
    workspace: dict[str, Any],
) -> None:
    deposit_text(workspace, "campaign.json", SAMPLE)
    index = read_index(workspace)
    assert {entry["class"] for entry in index["redactions"]} == {
        "credential_assignment",
        "email",
        "home_path",
        "hostname",
        "private_ipv4",
        "private_key_header",
        "spiffe_agent",
        "token",
    }
    for entry in index["redactions"]:
        assert len(entry["positions"]) == entry["count"]
        assert all(position.startswith("line:") for position in entry["positions"])
        text = json.dumps(entry)
        assert FAKE_HOST not in text and "private.invalid" not in text


def test_spiffe_placeholder_is_stable_across_files(workspace: dict[str, Any]) -> None:
    index = workspace["tmp"] / "index.json"
    first = SPIFFE
    second = "spiffe://example.org/" + "agent/join-token-def"
    deposit_text(workspace, "one.json", f"{first} and {second}\n", index=index)
    deposit_text(workspace, "two.json", f"{first}\n", index=index)
    mapping = read_index(workspace, index)["spiffe_placeholders"]
    assert sorted(mapping) == ["SPIFFE-AGENT-1", "SPIFFE-AGENT-2"]
    assert mapping["SPIFFE-AGENT-1"] == hashlib.sha256(first.encode()).hexdigest()
    assert mapping["SPIFFE-AGENT-2"] == hashlib.sha256(second.encode()).hexdigest()
    second_file = (workspace["repository"] / UNIT / "two.json").read_text(encoding="utf-8")
    assert second_file.strip() == "SPIFFE-AGENT-1"


def test_a_clean_source_is_not_redacted(workspace: dict[str, Any]) -> None:
    result = deposit_text(workspace, "clean.json", '{"status": "PASS", "n": 3}\n')
    entry = result["artefact"]
    assert entry["redacted"] is False
    assert entry["redactions"] == {}
    assert entry["original_sha256"] == entry["deposited_sha256"]
    index = read_index(workspace)
    assert index["redactions"] == []
    assert index["spiffe_placeholders"] == {}


def test_redeposit_is_idempotent(workspace: dict[str, Any]) -> None:
    deposit_text(workspace, "campaign.json", SAMPLE)
    before = read_index(workspace)
    deposit_text(workspace, "campaign.json", SAMPLE)
    after = read_index(workspace)
    assert after == before
    assert len(after["artefacts"]) == 1


def test_originals_comparison_is_explicit(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    originals = workspace["tmp"] / "originals"
    originals.mkdir()
    shutil.copyfile(source, originals / "campaign.json")
    assert (
        deposit_text(workspace, "campaign.json", SAMPLE)["originals_comparison"]
        == "NOT_EXECUTED"
    )
    index = workspace["tmp"] / "second.json"
    result = invoke(
        workspace,
        source,
        f"{UNIT}/campaign.json",
        "--originals",
        str(originals),
        index=index,
    )
    assert json.loads(result.stdout)["originals_comparison"] == "PASS"


def test_an_altered_original_is_refused(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    originals = workspace["tmp"] / "originals"
    originals.mkdir()
    (originals / "campaign.json").write_text(SAMPLE + "extra\n", encoding="utf-8")
    invoke(
        workspace,
        source,
        f"{UNIT}/campaign.json",
        "--originals",
        str(originals),
        expect=1,
    )


def test_a_missing_original_is_refused(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    empty = workspace["tmp"] / "originals"
    empty.mkdir()
    invoke(workspace, source, f"{UNIT}/campaign.json", "--originals", str(empty), expect=1)


def test_non_utf8_source_is_refused(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "raw.bin"
    source.write_bytes(b"\xff\xfe\x00")
    result = invoke(workspace, source, f"{UNIT}/raw.bin", expect=1)
    assert b"not valid UTF-8" in result.stderr


def test_a_commit_without_the_tool_is_refused(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            str(TOOL),
            "--source",
            str(source),
            "--repository-path",
            f"{UNIT}/campaign.json",
            "--index",
            str(workspace["tmp"] / "index.json"),
            "--execution-commit",
            "a" * 40,
            "--hostname",
            FAKE_HOST,
            "--home",
            str(workspace["home"]),
        ],
        cwd=workspace["repository"],
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 1
    assert b"absent" in result.stderr


def test_the_repository_path_must_be_a_relative_reports_path(
    workspace: dict[str, Any],
) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    for path in ("scripts/evidence_tools/deposit.py", "/reports/x/campaign.json", f"{UNIT}/../x.json"):
        invoke(workspace, source, path, expect=1)


def test_the_source_name_must_match_the_repository_path(workspace: dict[str, Any]) -> None:
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    invoke(workspace, source, f"{UNIT}/other.json", expect=1)


def test_a_missing_source_is_refused(workspace: dict[str, Any]) -> None:
    invoke(workspace, workspace["tmp"] / "absent.json", f"{UNIT}/absent.json", expect=1)


def test_an_index_with_an_unknown_class_is_refused(workspace: dict[str, Any]) -> None:
    index = workspace["tmp"] / "index.json"
    index.write_text(
        json.dumps(
            {
                "artefacts": [],
                "redactions": [
                    {"class": "secret", "count": 1, "file": "x", "positions": ["line:1"]}
                ],
                "spiffe_placeholders": {},
            }
        ),
        encoding="utf-8",
    )
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    result = invoke(workspace, source, f"{UNIT}/campaign.json", index=index, expect=1)
    assert b"forbidden class" in result.stderr


@pytest.mark.parametrize(
    "document",
    [
        {},
        {"artefacts": {}, "redactions": [], "spiffe_placeholders": {}},
        {"artefacts": [], "redactions": [], "spiffe_placeholders": []},
        {"artefacts": [], "redactions": [], "spiffe_placeholders": {"OTHER": "a" * 64}},
        {"artefacts": [], "redactions": [], "spiffe_placeholders": {"SPIFFE-AGENT-1": "x"}},
        {"artefacts": [], "redactions": [1], "spiffe_placeholders": {}},
    ],
)
def test_a_malformed_index_is_refused(
    workspace: dict[str, Any], document: dict[str, Any]
) -> None:
    index = workspace["tmp"] / "index.json"
    index.write_text(json.dumps(document), encoding="utf-8")
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    invoke(workspace, source, f"{UNIT}/campaign.json", index=index, expect=1)


def test_the_index_is_canonical_json(workspace: dict[str, Any]) -> None:
    deposit_text(workspace, "campaign.json", SAMPLE)
    raw = (workspace["tmp"] / "index.json").read_bytes()
    document = json.loads(raw)
    expected = (
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode()
    assert raw == expected


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rem0075_deposit", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("text", "hostname", "file"),
    [(None, "host", "f"), ("x", "", "f"), ("x", "host", "")],
)
def test_scan_rejects_bad_types(text: Any, hostname: str, file: str) -> None:
    module = _module()
    with pytest.raises(module.DepositError):
        module.scan(text, hostname=hostname, file=file)


def test_decode_is_strict() -> None:
    module = _module()
    with pytest.raises(module.DepositError):
        module.decode(b"\xff")
    assert module.decode("città\n".encode()) == "città\n"


def test_the_unit_record_is_the_index(workspace: dict[str, Any]) -> None:
    record = workspace["tmp"] / "OCOR-DEV-REM-0075.json"
    record.write_text(
        json.dumps({"artifact_digests": {}, "provenance_index": {"count": 1, "files": []}}),
        encoding="utf-8",
    )
    result = deposit_text(workspace, "campaign.json", SAMPLE, index=record)
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["provenance_index"]["count"] == 1
    assert document["provenance_index"]["files"] == []
    entries = document["provenance_index"]["artefacts"]
    assert [entry["repository_path"] for entry in entries] == [f"{UNIT}/campaign.json"]
    assert document["provenance_index"]["redactions"]
    assert document["artifact_digests"] == {
        f"{UNIT}/campaign.json": result["artefact"]["deposited_sha256"]
    }
    raw = record.read_bytes()
    expected = (
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode()
    assert raw == expected


def test_a_spiffe_identifier_stops_before_a_json_escape() -> None:
    module = _module()
    value = "spiffe://example.org/" + "agent/join-token-abc"
    found = module.occurrences(value + "\\nX509", hostname="host")
    assert [(item.kind, item.start, item.end) for item in found] == [
        ("spiffe_agent", 0, len(value))
    ]


def test_an_unterminated_private_key_header_is_an_occurrence() -> None:
    module = _module()
    header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    found = module.occurrences(header + "\nAAAA\n", hostname="host")
    assert [item.kind for item in found] == ["private_key_header"]


@pytest.mark.parametrize("prefix", ["tests/x.py::test_a[", 'name="test_a['])
def test_a_sensitive_assignment_after_a_non_sensitive_pair_is_an_occurrence(
    prefix: str,
) -> None:
    module = _module()
    text = prefix + "password = " + "hunter2hunter2]"
    found = module.occurrences(text, hostname="host")
    assert [item.kind for item in found] == ["credential_assignment"]


@pytest.mark.parametrize(
    "value",
    [
        "Bearer " + "abcdefgh12345",
        "eyJ" + "a" * 10 + "." + "eyJ" + "b" * 10 + "." + "c" * 10,
    ],
)
def test_bearer_and_jwt_shaped_tokens_are_occurrences(value: str) -> None:
    module = _module()
    found = module.occurrences(value, hostname="host")
    assert [item.kind for item in found] == ["token"]


def test_a_deposited_json_with_an_escaped_newline_stays_valid(
    workspace: dict[str, Any],
) -> None:
    value = "spiffe://example.org/" + "agent/join-token-abc"
    source = json.dumps({"after": "ok", "before": value + "\nX509"}) + "\n"
    deposit_text(workspace, "live.json", source)
    deposited = json.loads(
        (workspace["repository"] / UNIT / "live.json").read_text(encoding="utf-8")
    )
    assert deposited == {"after": "ok", "before": "SPIFFE-AGENT-1\nX509"}
    assert read_index(workspace)["spiffe_placeholders"] == {
        "SPIFFE-AGENT-1": hashlib.sha256(value.encode()).hexdigest()
    }


def test_a_redacted_text_rescans_clean() -> None:
    module = _module()
    for text in (
        SAMPLE,
        '"API_' + 'KEY": "' + "abcdefgh12345" + '"',
        'PASSWORD="' + "hunter2hunter2" + '"',
    ):
        first = module.scan(text, hostname=FAKE_HOST, file="f")
        assert first.counts
        again = module.scan(first.text, hostname=FAKE_HOST, file="f")
        assert again.counts == {}, again.text


def test_the_credential_class_covers_key_names_and_quoted_forms() -> None:
    module = _module()
    value = "abcdefgh12345"
    for text in ("SERVICE_" + "KEY" + "=" + value, '"API_' + 'KEY": "' + value + '"'):
        result = module.scan(text, hostname="host", file="f")
        assert result.counts == {"credential_assignment": 1}, text
        assert value not in result.text
    quoted = module.scan('PASSWORD="' + "hunter2hunter2" + '"', hostname="host", file="f")
    assert quoted.text == 'PASSWORD="[redacted-credential]"'
    for text in ("sort_" + "keys=True", "MON" + "KEY=abcdefgh12345"):
        result = module.scan(text, hostname="host", file="f")
        assert result.counts == {}, text


@pytest.mark.parametrize(
    "raw",
    [
        '{"artefacts": [null], "redactions": [], "spiffe_placeholders": {}}',
        '{"artefacts": [], "redactions": [], "spiffe_placeholders": {}, "x": NaN}',
        '{"artefacts": [], "redactions": [], "spiffe_placeholders": {}, "x": 1e999}',
        '{"artefacts": [], "redactions": [], "spiffe_placeholders": {}, "x": "\\ud800"}',
        '{"artefacts": [], "redactions": [], "spiffe_placeholders": {}, "x": 1, "x": 2}',
        '{"artefacts": [], "redactions": [], "spiffe_placeholders": {"SPIFFE-AGENT-2": "'
        + "a" * 64
        + '"}}',
        '{"artefacts": [{"repository_path": "reports/x.json"}], "redactions": [], '
        '"spiffe_placeholders": {}}',
    ],
)
def test_a_hostile_index_is_refused(workspace: dict[str, Any], raw: str) -> None:
    index = workspace["tmp"] / "index.json"
    index.write_text(raw, encoding="utf-8")
    source = workspace["home"] / ".ocor-codex" / "campaign.json"
    source.write_text(SAMPLE, encoding="utf-8")
    result = invoke(workspace, source, f"{UNIT}/campaign.json", index=index, expect=1)
    assert b"deposit refused" in result.stderr
    assert b"Traceback" not in result.stderr


def test_a_placeholder_suffix_never_collides() -> None:
    module = _module()
    value = "spiffe://example.org/" + "agent/join-token-new"
    known = {"SPIFFE-AGENT-2": "a" * 64}
    result = module.scan(value, hostname="host", file="f", known_spiffe=known)
    assert result.spiffe == {
        "SPIFFE-AGENT-2": "a" * 64,
        "SPIFFE-AGENT-3": hashlib.sha256(value.encode()).hexdigest(),
    }
    assert result.text == "SPIFFE-AGENT-3"


def test_only_ascii_digits_are_accepted() -> None:
    module = _module()
    with pytest.raises(module.DepositError):
        module.validate_registry_entry(
            {"class": "home_path", "count": 1, "file": "x", "positions": ["line:\u0661"]}
        )
    with pytest.raises(module.DepositError):
        module.scan(
            "x", hostname="host", file="f", known_spiffe={"SPIFFE-AGENT-\u0661": "a" * 64}
        )
