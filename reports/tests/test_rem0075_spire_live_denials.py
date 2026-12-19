"""REM-0075: live SPIRE denial matrix on a disposable stack.

Admitted by ``REM-0075-EVIDENCE-AND-PARITY (2026-12-18)``, option B1: the
three states that must deny the control-plane registration (zero attested
agents, two attested agents, wrong trust domain) and the two positive profiles
run against real SPIRE server and agent containers, never against a replaced
process. The tool under test is ``scripts/evidence_tools/register_control_plane.py``
and it reaches the containers by their fixed names, so the disposable stack
uses those names and the shared ``ocor-bootstrap`` stack is torn down first
with the documented procedure and restarted at the end; when it was absent it
stays absent.

Raw logs go to a temporary directory. Set ``OCOR_REM0075_ARTEFACTS`` to a
directory to copy them there as well; without it nothing is written into the
tracked artefact directory. This module is not part of the CI guard selection:
it runs when the REM-0075 suite is invoked.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from collections.abc import Callable
from typing import Any, Iterator

import pytest

ROOT = Path(__file__).resolve().parents[2]
ARTEFACTS = ROOT / "reports/assurance/OCOR-DEV-REM-0075-RCCAD/artefacts"
# The whole module needs the real disposable stack, Docker and openssl.
pytestmark = pytest.mark.requires_live_stack
TOOL = ROOT / "scripts/evidence_tools/register_control_plane.py"
BOOTSTRAP = ROOT / "scripts/bootstrap_ci_environment.py"
LOCK = ROOT / "infra/services.lock.json"
ENV_FILE = ROOT / ".ocor/bootstrap.env"

SERVER = "ocor-bootstrap-spire-server-1"
AGENT = "ocor-bootstrap-spire-agent-1"
AGENT_TWO = "ocor-bootstrap-spire-agent-2"
NETWORK = "ocor-rem0075-spire-live"
SOCKET = "/run/spire/sockets/server.sock"
SERVER_SOCKET = ["-socketPath", SOCKET]
WORKLOAD = "spiffe://ocor.test/ocor/control-plane"
PROFILES = ("once", "wait")
STATES = ("zero_agents", "two_agents", "wrong_domain")

SERVER_CONFIG = """\
server {{
  bind_address = "0.0.0.0"
  bind_port = "8081"
  socket_path = "{socket}"
  trust_domain = "{domain}"
  data_dir = "/run/spire/data"
  log_level = "INFO"
  ca_subject {{
    country = ["IT"]
    organization = ["OCOR REM-0075 live test"]
    common_name = "OCOR REM-0075 live test CA"
  }}
}}
plugins {{
  DataStore "sql" {{
    plugin_data {{ database_type = "sqlite3" connection_string = "/run/spire/data/datastore.sqlite3" }}
  }}
  NodeAttestor "join_token" {{ plugin_data {{}} }}
  KeyManager "disk" {{
    plugin_data {{ keys_path = "/run/spire/data/keys.json" }}
  }}
  UpstreamAuthority "disk" {{
    plugin_data {{
      cert_file_path = "/run/spire/bootstrap/ca.crt"
      key_file_path = "/run/spire/bootstrap/ca.key"
    }}
  }}
}}
"""

AGENT_CONFIG = """\
agent {{
  data_dir = "/run/spire/data"
  log_level = "INFO"
  server_address = "{server}"
  server_port = "8081"
  socket_path = "/run/spire/sockets/agent.sock"
  trust_bundle_path = "/run/spire/bootstrap/ca.crt"
  trust_domain = "{domain}"
}}
plugins {{
  KeyManager "disk" {{ plugin_data {{ directory = "/run/spire/data" }} }}
  NodeAttestor "join_token" {{ plugin_data {{}} }}
  WorkloadAttestor "unix" {{ plugin_data {{}} }}
}}
"""


def command(
    argv: list[str], *, timeout: int = 180, check: bool = True
) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        argv, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=False
    )
    if check and completed.returncode:
        raise RuntimeError(
            f"command failed ({completed.returncode}): {' '.join(argv)}: "
            f"{completed.stderr.strip()[-800:]}"
        )
    return completed


def repository_relative(argv: list[str]) -> list[str]:
    """Paths of the repository are recorded relative to it, never as host paths."""
    recorded = []
    for item in argv:
        path = Path(item)
        recorded.append(
            path.relative_to(ROOT).as_posix()
            if path.is_absolute() and path.is_relative_to(ROOT)
            else item
        )
    return recorded


def deposit_destination(environment: dict[str, str]) -> Path | None:
    """Where the live logs are copied: only an explicitly given directory, never by default."""
    value = environment.get("OCOR_REM0075_ARTEFACTS")
    return Path(value) if value else None


def pinned_images() -> dict[str, str]:
    services = json.loads(LOCK.read_text(encoding="utf-8"))["services"]
    pair = {
        str(service["id"]): str(service["image"])
        for service in services
        if service.get("id") in {"spire-server", "spire-agent"}
    }
    assert set(pair) == {"spire-server", "spire-agent"}
    return pair


def shared_containers() -> list[str]:
    completed = command(
        [
            "docker",
            "ps",
            "-a",
            "--filter",
            "label=com.docker.compose.project=ocor-bootstrap",
            "--format",
            "{{.Names}}",
        ],
        timeout=30,
    )
    return [name for name in completed.stdout.split() if name]


def remove_container(name: str) -> None:
    command(["docker", "rm", "-f", name], timeout=60, check=False)


def remove_network() -> None:
    command(["docker", "network", "rm", NETWORK], timeout=60, check=False)


def wait_for(
    predicate: Callable[[], bool], timeout: float, interval: float = 1.0
) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def write_ca(directory: Path) -> None:
    directory.mkdir(mode=0o700)
    command(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(directory / "ca.key"),
            "-out",
            str(directory / "ca.crt"),
            "-days",
            "2",
            "-subj",
            "/CN=OCOR REM-0075 live test CA",
        ],
        timeout=120,
    )
    (directory / "ca.key").chmod(0o600)
    (directory / "ca.crt").chmod(0o644)


class Live:
    """One disposable SPIRE stack at a time, with a log for every step."""

    def __init__(self, work: Path, images: dict[str, str]) -> None:
        self.work = work
        self.images = images
        self.ca = work / "ca"
        self.logs = work / "logs"
        self.logs.mkdir()
        self.results: dict[tuple[str, str], dict[str, Any]] = {}

    def server_argv(self, domain: str) -> list[str]:
        config = self.work / "server.conf"
        config.write_text(
            SERVER_CONFIG.format(socket=SOCKET, domain=domain), encoding="utf-8"
        )
        return [
            "docker",
            "run",
            "-d",
            "--name",
            SERVER,
            "--network",
            NETWORK,
            "--network-alias",
            "spire-server",
            "-v",
            f"{config}:/run/spire/config/server.conf:ro",
            "-v",
            f"{self.ca}:/run/spire/bootstrap:ro",
            "--tmpfs",
            "/run/spire/data:rw,size=128m,mode=0700,uid=1000,gid=1000",
            "--tmpfs",
            "/run/spire/sockets:rw,size=16m,mode=0755,uid=1000,gid=1000",
            self.images["spire-server"],
            "-config",
            "/run/spire/config/server.conf",
        ]

    def agent_argv(self, name: str, domain: str, token: str) -> list[str]:
        config = self.work / f"agent-{name}.conf"
        config.write_text(
            AGENT_CONFIG.format(server=SERVER, domain=domain), encoding="utf-8"
        )
        return [
            "docker",
            "run",
            "-d",
            "--name",
            name,
            "--network",
            NETWORK,
            "-v",
            f"{config}:/run/spire/config/agent.conf:ro",
            "-v",
            f"{self.ca}:/run/spire/bootstrap:ro",
            "--tmpfs",
            "/run/spire/data:rw,size=128m,mode=0700",
            "--tmpfs",
            "/run/spire/sockets:rw,size=16m,mode=0755",
            self.images["spire-agent"],
            "-config",
            "/run/spire/config/agent.conf",
            "-joinToken",
            token,
        ]

    def server(self, *args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
        return command(
            ["docker", "exec", SERVER, "/opt/spire/bin/spire-server", *args],
            timeout=timeout,
            check=False,
        )

    def start_server(self, domain: str) -> None:
        remove_container(SERVER)
        command(self.server_argv(domain), timeout=120)
        healthy = wait_for(
            lambda: self.server("healthcheck", *SERVER_SOCKET).returncode == 0, 90
        )
        assert healthy, "disposable SPIRE server did not become healthy"

    def token(self, domain: str, suffix: str) -> str:
        completed = self.server(
            "token", "generate", *SERVER_SOCKET, "-spiffeID", f"spiffe://{domain}/agent/{suffix}"
        )
        assert completed.returncode == 0, completed.stderr
        assert "Token:" in completed.stdout, completed.stdout
        return completed.stdout.split("Token:", 1)[1].splitlines()[0].strip()

    def start_agent(self, name: str, domain: str, suffix: str) -> None:
        remove_container(name)
        command(self.agent_argv(name, domain, self.token(domain, suffix)), timeout=120)
        attested = wait_for(lambda: len(self.agent_list()) >= 1, 90)
        assert attested, f"disposable SPIRE agent {name} was not attested"

    def agent_list(self) -> list[Any]:
        completed = self.server("agent", "list", *SERVER_SOCKET, "-output", "json")
        if completed.returncode:
            return []
        try:
            agents = json.loads(completed.stdout).get("agents", [])
        except (ValueError, AttributeError):
            return []
        return agents if isinstance(agents, list) else []

    def entries(self) -> str:
        completed = self.server("entry", "show", *SERVER_SOCKET)
        return completed.stdout if completed.returncode == 0 else completed.stderr

    def delete_control_plane_entries(self) -> None:
        for block in self.entries().split("\n\n"):
            if f"SPIFFE ID               : {WORKLOAD}" not in block:
                continue
            for line in block.splitlines():
                if line.startswith("Entry ID"):
                    entry_id = line.split(":", 1)[1].strip()
                    self.server("entry", "delete", *SERVER_SOCKET, "-entryID", entry_id)

    def invoke(self, profile: str) -> subprocess.CompletedProcess[str]:
        return command(
            [sys.executable, str(TOOL), "--execute", "--profile", profile],
            timeout=120,
            check=False,
        )

    def record(
        self,
        state: str,
        profile: str,
        completed: subprocess.CompletedProcess[str],
        before: str,
    ) -> None:
        after = self.entries()
        result = {
            "command": repository_relative(
                [sys.executable, str(TOOL), "--execute", "--profile", profile]
            ),
            "entry_count_before": before.count("Entry ID"),
            "entry_count_after": after.count("Entry ID"),
            "entry_text_before": before,
            "entry_text_after": after,
            "entry_text_equal": before == after,
            "exit_code": completed.returncode,
            "profile": profile,
            "server_agents": self.agent_list(),
            "stderr": completed.stderr,
            "stdout": completed.stdout,
            "state": state,
        }
        self.results[(state, profile)] = result
        body = json.dumps(result, indent=2, sort_keys=True) + "\n"
        (self.logs / f"live-spire-{state}-{profile}.json").write_text(body, encoding="utf-8")

    def run_state(self, state: str, domain: str = "ocor.test") -> None:
        self.start_server(domain)
        try:
            if state == "positive":
                self.start_agent(AGENT, domain, "one")
            elif state == "two_agents":
                self.start_agent(AGENT, domain, "one")
                self.start_agent(AGENT_TWO, domain, "two")
            # zero_agents leaves the server without agents; wrong_domain
            # attests the one agent under the other trust domain.
            if state == "wrong_domain":
                self.start_agent(AGENT, domain, "one")
            for profile in PROFILES:
                if state == "positive":
                    # Both positive profiles run on the same server: remove the
                    # entry the previous profile created, or entry create fails
                    # on the duplicate.
                    self.delete_control_plane_entries()
                before = self.entries()
                completed = self.invoke(profile)
                self.record(state, profile, completed, before)
        finally:
            for name in (AGENT_TWO, AGENT):
                remove_container(name)
            remove_container(SERVER)

    def deposit(self, directory: Path | None) -> None:
        if directory is None:
            return
        directory.mkdir(parents=True, exist_ok=True)
        for path in sorted(self.logs.iterdir()):
            shutil.copy2(path, directory / path.name)


@pytest.fixture(scope="module")
def live() -> Iterator[Live]:
    if shutil.which("docker") is None:
        pytest.fail("docker is required for the live SPIRE denial matrix")
    if shutil.which("openssl") is None:
        pytest.fail("openssl is required to create the disposable SPIRE CA")
    images = pinned_images()
    work = Path(tempfile.mkdtemp(prefix="rem0075-spire-live-"))
    try:
        stack_was_present = bool(shared_containers())
        saved_env: Path | None = None
        harness = Live(work, images)
        restored: subprocess.CompletedProcess[str] | None = None
        try:
            write_ca(harness.ca)
            if stack_was_present:
                teardown = command(
                    [sys.executable, str(BOOTSTRAP), "--teardown", "--execute"],
                    timeout=300,
                    check=False,
                )
                assert teardown.returncode == 0, teardown.stdout + teardown.stderr
                if ENV_FILE.exists():
                    saved_env = work / "bootstrap.env.saved"
                    shutil.move(str(ENV_FILE), str(saved_env))
            for name in (AGENT_TWO, AGENT, SERVER):
                remove_container(name)
            remove_network()
            command(["docker", "network", "create", NETWORK], timeout=60)
            for state in ("positive", *STATES):
                harness.run_state(state, "other.test" if state == "wrong_domain" else "ocor.test")
            yield harness
        finally:
            for name in (AGENT_TWO, AGENT, SERVER):
                remove_container(name)
            remove_network()
            if stack_was_present:
                restored = command(
                    [sys.executable, str(BOOTSTRAP), "--execute", "--timeout", "600"],
                    timeout=900,
                    check=False,
                )
                if restored.returncode and saved_env is not None:
                    shutil.move(str(saved_env), str(ENV_FILE))
                (harness.logs / "live-spire-shared-stack-restart.json").write_text(
                    json.dumps(
                        {
                            "exit_code": restored.returncode,
                            "stderr": restored.stderr[-4000:],
                            "stdout": restored.stdout[-4000:],
                        },
                        indent=2,
                        sort_keys=True,
                    )
                    + "\n",
                    encoding="utf-8",
                )
            harness.deposit(deposit_destination(dict(os.environ)))
            if restored is not None:
                assert restored.returncode == 0, (
                    "the shared stack was not restarted: " + restored.stdout[-1000:]
                )
    finally:
        shutil.rmtree(work, ignore_errors=True)


@pytest.mark.parametrize("profile", PROFILES)
def test_positive_profiles_register_and_fetch(live: Live, profile: str) -> None:
    result = live.results[("positive", profile)]
    assert result["exit_code"] == 0, json.dumps(result, indent=2)
    receipt = json.loads(result["stdout"])
    assert receipt["status"] == "PASS"
    assert receipt["spiffe_id"] == WORKLOAD
    assert receipt["svid_fetched"] is True
    assert result["stderr"] == ""


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("profile", PROFILES)
def test_denied_states_stop_at_agent_list(
    live: Live, state: str, profile: str
) -> None:
    result = live.results[(state, profile)]
    assert result["exit_code"] == 1, json.dumps(result, indent=2)
    assert result["stdout"] == ""
    error = json.loads(result["stderr"])
    assert error["status"] == "ERROR"
    assert error["stage"] == "agent-list"
    assert error["error"] in {"ValueError", "KeyError", "TypeError"}
    assert result["entry_text_equal"], json.dumps(result, indent=2)


@pytest.mark.parametrize("state", STATES)
def test_entry_set_is_identical_before_and_after(live: Live, state: str) -> None:
    for profile in PROFILES:
        result = live.results[(state, profile)]
        assert result["entry_text_equal"], json.dumps(result, indent=2)
