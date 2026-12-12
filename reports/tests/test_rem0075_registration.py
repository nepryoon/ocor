"""Executable oracle for registration at the record commit (REM-0075)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

CLI = Path(__file__).resolve().parents[2] / "scripts/evidence_tools/registration.py"
NAME = "scripts/evidence_tools/probe.py"
CODE = b"raise RuntimeError('never execute tools')\r\n"
HOME = "/ho" + "me/person-1"
MAIL = "first.last+tag" + "@private.invalid"
PUBLIC = "123+contributor@users.noreply.github.com"
RAW = f"{HOME}/a {MAIL}\r\n{HOME} {PUBLIC}\n"
CLEAN = f"~/a [redacted-email]\r\n~ {PUBLIC}\n"


def git(root: Path, *args: str) -> str:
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
                "-c",
                "core.autocrlf=false",
                *args,
            ],
            cwd=root,
            timeout=10,
        )
        .decode()
        .strip()
    )


@pytest.fixture
def source(tmp_path: Path) -> dict[str, Any]:
    git(tmp_path, "init", "-q")
    script = tmp_path / NAME
    script.parent.mkdir(parents=True)
    script.write_bytes(CODE)
    (script.parent / "link.py").symlink_to("probe.py")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "record")
    commit = git(tmp_path, "rev-parse", "HEAD")
    script.write_text("changed")
    git(tmp_path, "commit", "-qam", "later")
    script.unlink()
    return {
        "tools": [NAME],
        "record": {"commit": commit, "context": [{"path": HOME, MAIL: ["é", 2, None]}]},
        "raw_output": RAW,
    }


def invoke(
    root: Path, mode: str, data: object, *, reject: bool = False
) -> dict[str, Any]:
    result = subprocess.run(
        [sys.executable, str(CLI), mode],
        cwd=root,
        input=data if isinstance(data, bytes) else json.dumps(data).encode(),
        capture_output=True,
        timeout=15,
    )
    for private in (HOME, MAIL):
        assert private.encode() not in result.stderr + result.stdout
    if reject:
        assert result.returncode == 1
        assert not result.stdout
        assert result.stderr == b"Invalid evidence registration\n"
        return {}
    assert result.returncode == 0 and not result.stderr
    value = json.loads(result.stdout)
    assert isinstance(value, dict)
    return value


def test_record_commit_not_worktree_or_latest(
    tmp_path: Path, source: dict[str, Any]
) -> None:
    result = invoke(tmp_path, "prepare", source)
    assert result == {
        "record": {
            "commit": source["record"]["commit"],
            "context": [{"path": "~", "[redacted-email]": ["é", 2, None]}],
            "raw_output_sha256": hashlib.sha256(CLEAN.encode()).hexdigest(),
            "evidence_tools": {NAME: hashlib.sha256(CODE).hexdigest()},
            "raw_output_redactions": {"home": 3, "email": 2},
        },
        "raw_output": CLEAN,
    }
    assert invoke(tmp_path, "check", result) == {"status": "PASS"}
    assert invoke(tmp_path, "compare", {"source": source, "published": result}) == {
        "status": "PASS"
    }


@pytest.mark.parametrize(
    "tools",
    [
        [],
        [NAME, NAME],
        ["/" + NAME],
        ["../" + NAME],
        ["./" + NAME],
        [NAME.replace("/", "//")],
        ["scripts/evidence_tools/link.py"],
        ["scripts/evidence_tools"],
        ["scripts/evidence_tools/missing.py"],
        ["*.py"],
        [":(glob)**"],
        ["~/.ocor-codex/a.py"],
        [NAME + "\0"],
        [None],
        [False],
        NAME,
        {},
    ],
)
def test_bad_tool(tmp_path: Path, source: dict[str, Any], tools: object) -> None:
    invoke(tmp_path, "prepare", dict(source, tools=tools), reject=True)


@pytest.mark.parametrize(
    "value", ["HEAD", "--help", None, True, "a" * 40, "a" * 39, "tree", "blob"]
)
def test_noncommit(tmp_path: Path, source: dict[str, Any], value: object) -> None:
    if value in ("tree", "blob"):
        value = git(
            tmp_path, "rev-parse", "HEAD^{tree}" if value == "tree" else "HEAD:" + NAME
        )
    source["record"]["commit"] = value
    invoke(tmp_path, "prepare", source, reject=True)


@pytest.mark.parametrize(
    "case",
    [
        "raw",
        "rehashed_home",
        "rehashed_mail",
        "nested",
        "key",
        "tool",
        "later",
        "no_tools",
        "negative",
        "bool",
        "missing",
        "unknown",
        "extra",
        "script",
        "external_raw",
    ],
)
def test_bad_publication(tmp_path: Path, source: dict[str, Any], case: str) -> None:
    result = invoke(tmp_path, "prepare", source)
    record = result["record"]
    if case == "raw":
        result["raw_output"] += " "
    elif case in ("rehashed_home", "rehashed_mail", "external_raw"):
        leaked = {
            "rehashed_home": HOME,
            "rehashed_mail": MAIL,
            "external_raw": "~/.ocor-codex/tool.sh",
        }[case]
        result["raw_output"] = leaked
        record["raw_output_sha256"] = hashlib.sha256(leaked.encode()).hexdigest()
    elif case == "nested":
        record["context"][0]["path"] = HOME
    elif case == "key":
        record[MAIL] = None
    elif case == "tool":
        record["evidence_tools"][NAME] = "0" * 64
    elif case == "later":
        record["commit"] = git(tmp_path, "rev-parse", "HEAD")
    elif case == "no_tools":
        record["evidence_tools"] = {}
    elif case in ("bool", "negative", "unknown"):
        record["raw_output_redactions"]["email" if case != "unknown" else MAIL] = (
            True if case == "bool" else -1 if case == "negative" else 1
        )
    elif case == "missing":
        del record["raw_output_redactions"]
    elif case == "extra":
        result["extra"] = MAIL
    else:
        record["command"] = "python ~/.ocor-codex/other/script.py"
    invoke(tmp_path, "check", result, reject=True)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("", ""),
        ("é 𝄞\r\n", "é 𝄞\r\n"),
        ("noreply@public.invalid", "noreply@public.invalid"),
        ("person" + "@users.noreply.github.com.example.net", "[redacted-email]"),
        ("notnoreply" + "@private.invalid", "[redacted-email]"),
        (
            "a" + "@private.invalid,b" + "@private.invalid",
            "[redacted-email],[redacted-email]",
        ),
        (HOME + ".other/file", "~/file"),
        ("éloïse" + "@exemple.fr", "[redacted-email]"),
    ],
)
def test_raw(tmp_path: Path, source: dict[str, Any], text: str, expected: str) -> None:
    result = invoke(tmp_path, "prepare", dict(source, raw_output=text))
    assert result["raw_output"] == expected
    assert invoke(tmp_path, "check", result) == {"status": "PASS"}


def test_compare_original_counts(tmp_path: Path, source: dict[str, Any]) -> None:
    result = invoke(tmp_path, "prepare", source)
    result["record"]["raw_output_redactions"]["home"] += 1
    invoke(tmp_path, "compare", {"source": source, "published": result}, reject=True)


@pytest.mark.parametrize(
    "field",
    [
        "raw_output_redactions",
        "raw_output_sha256",
        "evidence_tools",
        "[redacted-email]",
    ],
)
def test_never_overwrite(tmp_path: Path, source: dict[str, Any], field: str) -> None:
    if field.startswith("["):
        source["record"]["context"][0][field] = 0
    else:
        source["record"][field] = None
    invoke(tmp_path, "prepare", source, reject=True)


@pytest.mark.parametrize(
    "data",
    [
        b"[]",
        b"null",
        b"{}",
        b"\xff",
        b'{"a":1,"a":2}',
        b'{"a":NaN}',
    ],
)
def test_invalid_input(tmp_path: Path, data: bytes) -> None:
    invoke(tmp_path, "prepare", data, reject=True)


def test_cli_arguments_and_home_remain_separate(
    tmp_path: Path, source: dict[str, Any]
) -> None:
    raw = f"--owner={MAIL} {HOME}/inbox/{MAIL} --to=noreply@public.invalid"
    result = invoke(tmp_path, "prepare", dict(source, raw_output=raw))
    assert (
        result["raw_output"]
        == "--owner=[redacted-email] ~/inbox/[redacted-email] --to=noreply@public.invalid"
    )
    assert result["record"]["raw_output_redactions"] == {"home": 2, "email": 3}


def test_missing_citation_in_nested_command(
    tmp_path: Path, source: dict[str, Any]
) -> None:
    source["record"]["context"].append({"args": ["scripts/evidence_tools/missing.py"]})
    invoke(tmp_path, "prepare", source, reject=True)


@pytest.mark.parametrize(
    "command",
    [
        "../scripts/evidence_tools/probe.py",
        "/tmp/tool.py",
        "python ~/.ocor-codex/job/run.sh",
        "python /opt/scripts/evidence_tools/probe.py",
    ],
)
def test_external_command(tmp_path: Path, source: dict[str, Any], command: str) -> None:
    source["record"]["command"] = command
    invoke(tmp_path, "prepare", source, reject=True)


def test_multiple_tools_and_no_redactions(
    tmp_path: Path, source: dict[str, Any]
) -> None:
    another = "scripts/evidence_tools/second.py"
    (tmp_path / another).write_bytes(b"pass")
    git(tmp_path, "add", another)
    git(tmp_path, "commit", "-qm", "add another")
    data = {
        "record": {
            "commit": git(tmp_path, "rev-parse", "HEAD"),
            "command": f"python {another} && python {NAME}",
        },
        "tools": [another, NAME],
        "raw_output": "",
    }
    result = invoke(tmp_path, "prepare", data)
    assert result["record"]["raw_output_redactions"] == {}
    assert result["record"]["evidence_tools"] == {
        NAME: hashlib.sha256(b"changed").hexdigest(),
        another: hashlib.sha256(b"pass").hexdigest(),
    }
    del result["record"]["evidence_tools"][NAME]
    invoke(tmp_path, "check", result, reject=True)
