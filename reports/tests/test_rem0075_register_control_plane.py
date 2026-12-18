"""REM-0075: local command traces for the two historical SPIRE profiles.

No Docker access. The disposable workload check is recorded separately.
"""

from __future__ import annotations

import json
import runpy
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

TOOL = (
    Path(__file__).resolve().parents[2]
    / "scripts/evidence_tools/register_control_plane.py"
)
SERVER = "docker exec ocor-bootstrap-spire-server-1 /opt/spire/bin/spire-server"
SOCKET = "-socketPath /run/spire/sockets/server.sock"
LIST = f"{SERVER} agent list {SOCKET} -output json"
PARENT = "spiffe://ocor.test/spire/agent/test"
WORKLOAD = "spiffe://ocor.test/ocor/control-plane"
CREATE = (
    f"{SERVER} entry create {SOCKET} -parentID {PARENT} "
    f"-spiffeID {WORKLOAD} -selector unix:uid:0"
)
FETCH = (
    "docker exec ocor-bootstrap-spire-agent-1 /opt/spire/bin/spire-agent "
    "api fetch x509 -socketPath /run/spire/sockets/agent.sock -output json"
)
PRIVATE = "must-never-be-printed"
AGENT = {"id": {"trust_domain": "ocor.test", "path": "/spire/agent/test"}}
ATTESTED = json.dumps({"agents": [AGENT]})
FOUND = json.dumps({"svids": [{}, {"spiffe_id": WORKLOAD, "key": PRIVATE}]})
OTHER = json.dumps({"svids": [{"spiffe_id": PARENT}]})
RECEIPT = (
    json.dumps(
        {
            "status": "PASS",
            "parent": PARENT,
            "spiffe_id": WORKLOAD,
            "selector": "unix:uid:0",
            "svid_fetched": True,
            "private_material": "NOT_LOGGED",
        }
    )
    + "\n"
)
DELAYS = [1, 2, 4, 8]
Step = tuple[str, int, str | bytes | int] | int


def exercise(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    steps: list[Step],
    code: int,
    error: str | None = None,
) -> None:
    pending = iter(steps)

    def invoke(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        step = next(pending)
        assert isinstance(step, tuple)
        argv, limit, reply = step
        assert cmd == argv.split()
        assert kwargs == {"capture_output": True, "text": True, "timeout": limit}
        if reply == -1:
            raise subprocess.TimeoutExpired(cmd, limit, output=PRIVATE)
        if isinstance(reply, int):
            return subprocess.CompletedProcess(cmd, reply, PRIVATE, PRIVATE)
        return subprocess.CompletedProcess(cmd, 0, reply, PRIVATE)

    def pause(seconds: int) -> None:
        assert seconds == next(pending)

    monkeypatch.setattr(subprocess, "run", invoke)
    monkeypatch.setattr(time, "sleep", pause)
    monkeypatch.setattr(sys, "argv", [str(TOOL), *args])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(TOOL), run_name="__main__")
    assert exit_info.value.code == code
    assert list(pending) == []
    stdout, stderr = capsys.readouterr()
    assert PRIVATE not in stdout + stderr
    if code == 0:
        assert stdout == RECEIPT
        assert stderr == ""
    elif code == 1:
        assert stdout == ""
        report = json.loads(stderr)
        assert report["status"] == "ERROR"
        if error is not None:
            assert report["error"] == error
        assert "Traceback" not in stderr


def retries(command: str, limit: int, reply: str | bytes | int) -> list[Step]:
    steps: list[Step] = []
    for delay in DELAYS:
        steps.extend([(command, limit, reply), delay])
    return steps


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--execute"],
        ["--profile", "once"],
        ["--execute", "--profile", "unknown"],
        ["--exec", "--profile", "wait"],
    ],
)
def test_explicit_opt_in(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], args: list[str]
) -> None:
    exercise(monkeypatch, capsys, args, [], 2)


def test_undecodable_agent_list_is_rejected(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    exercise(
        monkeypatch,
        capsys,
        ["--execute", "--profile", "once"],
        [(LIST, 30, b"\xff")],
        1,
        "UnicodeDecodeError",
    )


def test_undecodable_svid_is_rejected(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    exercise(
        monkeypatch,
        capsys,
        ["--execute", "--profile", "once"],
        [LIST_OK, CREATE_OK, (FETCH, 15, b"\xff")],
        1,
        "UnicodeDecodeError",
    )


CREATE_OK = (CREATE, 30, PRIVATE)
LIST_OK = (LIST, 30, ATTESTED)
FETCH_OK = (FETCH, 15, FOUND)


@pytest.mark.parametrize("profile", ["once", "wait"])
@pytest.mark.parametrize(
    "agents",
    [
        [],
        [AGENT, AGENT],
        [{"id": {"trust_domain": "other.test", "path": "/wrong"}}],
    ],
)
@pytest.mark.parametrize("recovers", [False, True])
def test_attestation_window(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    profile: str,
    agents: list[object],
    recovers: bool,
) -> None:
    rejected = json.dumps({"agents": agents})
    prefix = retries(LIST, 30, rejected) if profile == "wait" else []
    tail: list[Step] = (
        [LIST_OK, CREATE_OK, FETCH_OK] if recovers else [(LIST, 30, rejected)]
    )
    exercise(
        monkeypatch,
        capsys,
        ["--execute", "--profile", profile],
        prefix + tail,
        0 if recovers else 1,
    )


@pytest.mark.parametrize("profile", ["once", "wait"])
@pytest.mark.parametrize("unavailable", [7, OTHER, "{}", '{"svids":[]}'])
@pytest.mark.parametrize("recovers", [False, True])
def test_fetch_window(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    profile: str,
    unavailable: str | int,
    recovers: bool,
) -> None:
    steps: list[Step] = [LIST_OK, CREATE_OK, *retries(FETCH, 15, unavailable)]
    steps.append(FETCH_OK if recovers else (FETCH, 15, unavailable))
    exercise(
        monkeypatch,
        capsys,
        ["--execute", "--profile", profile],
        steps,
        0 if recovers else 1,
    )


@pytest.mark.parametrize("profile", ["once", "wait"])
@pytest.mark.parametrize(
    "steps",
    [
        [(LIST, 30, 2)],
        [(LIST, 30, -1)],
        [(LIST, 30, PRIVATE)],
        [(LIST, 30, '{"agents":{}}')],
        [(LIST, 30, '{"agents":[{"id":{"trust_domain":"ocor.test","path":"bad"}}]}')],
        [LIST_OK, CREATE_OK, (FETCH, 15, '{"svids":{}}')],
        [(LIST, 30, "{}")],
        [(LIST, 30, '{"agents":[{}]}')],
        [(LIST, 30, '{"agents":[{"id":{"trust_domain":"ocor.test"}}]}')],
        [LIST_OK, (CREATE, 30, 3)],
        [LIST_OK, (CREATE, 30, -1)],
        [LIST_OK, CREATE_OK, (FETCH, 15, -1)],
        [LIST_OK, CREATE_OK, (FETCH, 15, PRIVATE)],
        [LIST_OK, CREATE_OK, (FETCH, 15, '{"svids":[null]}')],
        [LIST_OK, CREATE_OK, (FETCH, 15, '{"svids":null}')],
    ],
)
def test_fatal_error_never_retries(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    profile: str,
    steps: list[Step],
) -> None:
    exercise(monkeypatch, capsys, ["--execute", "--profile", profile], steps, 1)


def test_independent_budgets(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    exercise(
        monkeypatch,
        capsys,
        ["--execute", "--profile", "wait"],
        [
            *retries(LIST, 30, '{"agents":[]}'),
            LIST_OK,
            CREATE_OK,
            *retries(FETCH, 15, OTHER),
            FETCH_OK,
        ],
        0,
    )
