#!/usr/bin/env python3
"""Run the complete runtime suite, stopping on stack failure or the governed 90-minute full-suite limit.

In CI the suite runs as N >= 2 deterministic parts, each on its own runner and
stack (45-minute part limit), and an aggregator proves that the union of the
parts' JUnit equals ``pytest --collect-only`` on the same HEAD
(PO decision REM-0017-CI-CAMPAIGN-DURATION, 2026-10-09).
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import shutil
import os
import re
import select
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

import generate_campaign_weights as weights
import bootstrap_ci_environment as bootstrap_ci
import observe_kind_teardown as kind_observer

from bootstrap_ci_environment import SessionRecorder, collect_stack_diagnostics, redact, redact_campaign_log


FULL_SUITE_LIMIT_SECONDS = 5400
PO_DECISION_THRESHOLD_SECONDS = 3600
PART_LIMIT_SECONDS = 2700
PART_REBALANCE_SECONDS = 1800
# Every service of deploy/bootstrap/compose.yaml: the eleven original containers
# plus Temporal, its PostgreSQL, its admin-tools and SeaweedFS (OCOR-DEV-REM-0038).
MANDATORY_CONTAINERS = 15
PART_ARTIFACTS = ("partition.json", "campaign_result.json", "runtime_junit_post_approval.xml", "runtime_coverage.data")

# PO REM-0017-CI-0049-RELAY-HEALTH: observation only. These limits apply to
# diagnostic work, never to pytest, the campaign clock or the qualifying gate.
HEALTH_DATA_LIMIT = 16 * 1024 * 1024
HEALTH_COMMAND_LIMIT = 256 * 1024
HEALTH_SAMPLE_SECONDS = 5


class HealthJournal:
    """Bounded, immediately redacted diagnostic data shared by observer threads."""

    def __init__(self, output: Path, secrets: list[str], *, max_bytes: int = HEALTH_DATA_LIMIT,
                 source: tuple[Path, dict[str, str]] | None = None):
        self.path = output / "health-observer.jsonl"
        self.secrets = secrets
        self.max_bytes = max_bytes
        self.bytes_written = 0
        self.truncated = False
        self.lock = threading.Lock()
        self.source = source
        self.unavailable = threading.Event()

    def available(self) -> bool:
        # Latch a discrepancy. A later successful read cannot restore trust
        # in a Docker response that was in flight at the time.
        if self.source is not None and not self.unavailable.is_set():
            try:
                _check_inputs(*self.source)
            except (OSError, ValueError, RuntimeError):
                self.unavailable.set()
        return not self.unavailable.is_set()

    def write(self, record: dict[str, Any]) -> None:
        if not self.available():
            return
        # Redact before JSON escaping can split a credential across escape sequences.
        safe = {key: redact(value, self.secrets) if isinstance(value, str) else value
                for key, value in record.items()}
        text = json.dumps({"observed_unix_ns": time.time_ns(), **safe}, sort_keys=True,
                          ensure_ascii=False, allow_nan=False)
        data = (redact(text, self.secrets) + "\n").encode()
        with self.lock:
            if self.bytes_written + len(data) > self.max_bytes:
                self.truncated = True
                return
            with self.path.open("ab") as log:
                log.write(data)
            self.bytes_written += len(data)


def _release_diagnostic(process: subprocess.Popen[Any], *, observer: bool = False) -> list[str]:
    """Bound retries even when the child disappears between polling and signalling."""
    errors = []
    try:
        try:
            if process.poll() is None:
                if observer:
                    process.terminate()
                else:
                    process.kill()
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(type(exc).__name__)
        try:
            process.wait(timeout=2 if observer else 1)
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(type(exc).__name__)
            try:
                if observer:
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except OSError as signal_error:
                errors.append(type(signal_error).__name__)
            try:
                process.wait(timeout=1)
            except (OSError, subprocess.SubprocessError) as wait_error:
                errors.append(type(wait_error).__name__)
    finally:
        if not observer and process.stdout is not None:
            try:
                process.stdout.close()
            except OSError as close_error:
                errors.append(type(close_error).__name__)
    return errors


def health_command(command: list[str], *, timeout: float = 5, max_bytes: int = HEALTH_COMMAND_LIMIT) -> dict[str, Any]:
    """Read-only diagnostics with bounded pipe buffering, output and duration."""
    result: dict[str, Any] = {"command": command, "output": "", "exit_code": None, "truncated": False}
    process: subprocess.Popen[bytes] | None = None
    data = bytearray()
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        assert process.stdout is not None
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                result["error"] = "TIMEOUT"
                break
            readable, _, _ = select.select([process.stdout], [], [], min(remaining, 0.1))
            if readable:
                chunk = os.read(process.stdout.fileno(), min(65536, max_bytes - len(data) + 1))
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > max_bytes:
                    del data[max_bytes:]
                    result["truncated"] = True
                    break
            elif process.poll() is not None:
                break
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        result["error"] = str(exc)
    finally:
        if process is not None:
            errors = _release_diagnostic(process)
            if errors:
                result["cleanup_errors"] = errors
                result.setdefault("error", "COMMAND_CLEANUP")
            result["exit_code"] = process.returncode
    try:
        result["output"] = data.decode("utf-8")
    except UnicodeError:
        result["error"] = "INVALID_UTF8"
    if result["exit_code"] != 0:
        result.setdefault("error", "COMMAND_FAILED")
    return result


def observe_health_event(event: dict[str, Any], journal: HealthJournal) -> None:
    if not isinstance(event, dict):
        journal.write({"kind": "observer_error", "error": "INVALID_EVENT"})
        return
    if event.get("Type") != "container" or event.get("Action") != "health_status: unhealthy":
        return
    actor = event.get("Actor")
    if (not isinstance(actor, dict) or not isinstance(actor.get("Attributes"), dict)
            or ("timeNano" in event and not _counter(event["timeNano"]))):
        journal.write({"kind": "observer_error", "error": "INVALID_CONTAINER_EVENT"})
        return
    attributes = actor.get("Attributes", {})
    name, identity = attributes.get("name", ""), actor.get("ID", "")
    if (not isinstance(name, str) or not re.fullmatch(r"ocor-poc-[A-Za-z0-9_.-]+", name)
            or not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{64}", identity)):
        return
    # Persist the event first; inspect by immutable UUID before any slower logs
    # or stats. Do not read Env/configuration, which can contain credentials.
    journal.write({"kind": "unhealthy_event", "identity": identity, "name": name,
                   "docker_time_ns": event.get("timeNano")})
    if not journal.available():
        return
    health_state = health_command([
        "docker", "inspect", "--format", '{{json .State}} {{json .RestartCount}}', identity])
    journal.write({"kind": "docker_diagnostic", **health_state})
    commands = [["docker", "logs", "--timestamps", "--tail", "200", identity]]
    service = attributes.get("com.docker.compose.service", "")
    if isinstance(service, str) and service.startswith("ocor-relay-"):
        upstream = service.removeprefix("ocor-relay-")
        if upstream in {"terminusdb", "typedb", "fuseki", "opa", "keycloak", "openbao", "kafka", "postgresql", "qdrant", "spire-server"}:
            # Fixed PoC recipe uses this dedicated project's service name.
            commands.append(["docker", "inspect", "--format", '{{json .State}} {{json .RestartCount}}', f"ocor-bootstrap-{upstream}-1"])
            commands.append(["docker", "logs", "--timestamps", "--tail", "200", f"ocor-bootstrap-{upstream}-1"])
    if not journal.available():
        return
    stack = health_command(["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=ocor-bootstrap"])
    ids = stack["output"].split()
    if (_complete_diagnostic(stack) and ids and len(ids) == len(set(ids)) and all(re.fullmatch(r"[0-9a-f]{12,64}", value) for value in ids)):
        commands.append(["docker", "stats", "--no-stream", "--format", "{{json .}}", identity, *ids[:MANDATORY_CONTAINERS]])
    else:
        journal.write({"kind": "stack_inventory", **stack, "inventory_error": "INVALID_STACK_INVENTORY"})
        commands.append(["docker", "stats", "--no-stream", "--format", "{{json .}}", identity])
    # Capture the state immediately, before inventory/stats can delay it.
    relay_logs = {}
    for command in commands:
        if not journal.available():
            return
        diagnostic = health_command(command)
        journal.write({"kind": "docker_diagnostic", **diagnostic})
        if command[:2] == ["docker", "logs"] and command[-1] == identity:
            relay_logs = diagnostic
    journal.write({"kind": "unhealthy_classification", "identity": identity, "name": name,
                   "classification": classify_readiness_gate(name, health_state, relay_logs),
                   "affects_test_outcome": False})


def _complete_diagnostic(record: dict[str, Any]) -> bool:
    return (isinstance(record, dict) and type(record.get("exit_code")) is int
            and record["exit_code"] == 0 and record.get("truncated") is False
            and "error" not in record and isinstance(record.get("output"), str))


def classify_readiness_gate(name: str, state: dict[str, Any], logs: dict[str, Any]) -> str:
    """PO readiness interpretation: classify only the approved ops /readyz gate.

    The fixed ops healthcheck calls /readyz. Its HTTP 503 Health.Log and the
    same container's structured readiness_scan must corroborate RESTORE_UNTESTED.
    Missing, truncated, malformed or contradictory diagnostics stay UNCLASSIFIED.
    This function is never consumed by a qualifying gate.
    """
    if (not isinstance(name, str) or not re.fullmatch(r"ocor-poc-.+-ocor-ops-[A-Za-z0-9_.-]+", name)
            or not _complete_diagnostic(state) or not _complete_diagnostic(logs)):
        return "UNCLASSIFIED"
    try:
        # Docker template prints the JSON state and a separate restart count.
        raw, count = state["output"].rstrip("\n").rsplit(" ", 1)
        if not re.fullmatch("[0-9]+", count):
            return "UNCLASSIFIED"
        health = weights.document(raw.encode("utf-8"))
        entries = health["Health"]["Log"]
        if not isinstance(entries, list) or not entries:
            return "UNCLASSIFIED"
        latest = entries[-1]
        if (type(latest["ExitCode"]) is not int or latest["ExitCode"] == 0
                or not isinstance(latest["Output"], str) or "HTTP Error 503:" not in latest["Output"]):
            return "UNCLASSIFIED"
        for line in reversed(logs["output"].splitlines()):
            if "{" not in line:
                continue
            entry = weights.document(line[line.index("{"):].encode("utf-8"))
            trace = entry.get("span", {})
            if trace.get("operation") == "readiness_scan":
                if (trace.get("status") == "DENY" and trace.get("reason_code") == "RESTORE_UNTESTED"
                        and trace.get("ready_reasons") == ["RESTORE_UNTESTED"]):
                    return "EXPECTED_READINESS_GATE"
                return "UNCLASSIFIED"
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError):
        pass
    return "UNCLASSIFIED"


def runner_health_sample() -> dict[str, Any]:
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in {"MemTotal", "MemAvailable", "MemFree", "SwapTotal", "SwapFree"}:
            if key in memory:
                raise ValueError("duplicate memory sample")
            memory[key] = int(value.split()[0])
    load, cpus = list(os.getloadavg()), os.cpu_count()
    ticks = [int(value) for value in Path("/proc/stat").read_text().splitlines()[0].split()[1:]]
    if (len(memory) != 5 or any(n < 0 for n in memory.values()) or len(ticks) < 4 or any(t < 0 for t in ticks)
            or not _counter(cpus) or not cpus or len(load) != 3
            or any(type(n) not in (int, float) or not math.isfinite(n) or n < 0 for n in load)):
        raise ValueError("invalid runner health sample")
    return {"kind": "runner_sample", "sample_interval_seconds": HEALTH_SAMPLE_SECONDS,
            "load_average": load, "cpu_count": cpus, "cpu_ticks": ticks,
            "memory_kib": memory}


def run_health_observer(output: Path, timeout: int, since: int) -> int:
    """Separate process: errors here are diagnostic and never gate decisions."""
    output.mkdir(parents=True, exist_ok=True)
    repository = Path(__file__).resolve().parents[1]
    # Consume the private binding before starting any thread or Docker process.
    expected = os.environ.pop(_OBSERVER_BINDING, None)
    try:
        credentials = _redaction_inputs(repository)
        if expected != _binding(credentials):
            raise CampaignError("observer credentials differ")
    except (OSError, ValueError, RuntimeError):
        _observer_unavailable(output)
        return 0
    journal = HealthJournal(output, _secret_values(credentials), source=(repository, credentials))
    finished = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: finished.set())
    start = time.monotonic()
    deadline = start + timeout

    def sample() -> None:
        while not finished.is_set() and time.monotonic() < deadline:
            try:
                journal.write(runner_health_sample())
            except (OSError, ValueError, IndexError, TypeError, OverflowError) as exc:
                journal.write({"kind": "observer_error", "error": str(exc)})
            finished.wait(HEALTH_SAMPLE_SECONDS)

    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    events: subprocess.Popen[bytes] | None = None
    try:
        # Replay events since launch to cover listener startup, never previous runs.
        events = subprocess.Popen(["docker", "events", "--since", str(since),
                                   "--filter", "type=container", "--filter", "event=health_status: unhealthy",
                                   "--format", "{{json .}}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        assert events.stdout is not None
        pending = bytearray()
        while not finished.is_set() and time.monotonic() < deadline:
            ready, _, _ = select.select([events.stdout], [], [], 0.5)
            if ready:
                data = os.read(events.stdout.fileno(), 65536)
                if not data:
                    raise OSError("Docker health event stream ended")
                pending.extend(data)
                while b"\n" in pending:
                    line, _, pending = pending.partition(b"\n")
                    try:
                        if len(line) > HEALTH_COMMAND_LIMIT:
                            raise ValueError("Docker event line exceeds observer byte limit")
                        event = weights.document(bytes(line))
                        observe_health_event(event, journal)
                    except (ValueError, TypeError, AttributeError, RecursionError) as exc:
                        journal.write({"kind": "observer_error", "error": str(exc)})
                if len(pending) > HEALTH_COMMAND_LIMIT:
                    raise ValueError("Docker event line exceeds observer byte limit")
        if not finished.is_set():
            journal.write({"kind": "observer_error", "error": "OBSERVER_TIMEOUT"})
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        journal.write({"kind": "observer_error", "error": str(exc)})
    finally:
        finished.set()
        sampler.join(timeout=1)
        if events is not None:
            errors = _release_diagnostic(events)
            if errors:
                journal.write({"kind": "observer_error", "error": "EVENT_CLEANUP", "failures": errors})
        status = {"error": "observer unavailable"} if not journal.available() else {}
        (output / "health-observer-status.json").write_text(json.dumps({
            **status, "status": "DIAGNOSTIC_ONLY", "bytes_written": journal.bytes_written,
            "truncated": journal.truncated, "max_bytes": HEALTH_DATA_LIMIT,
            "command_max_bytes": HEALTH_COMMAND_LIMIT, "command_timeout_seconds": 5,
            "sample_interval_seconds": HEALTH_SAMPLE_SECONDS, "timeout_seconds": timeout,
        }, indent=2, sort_keys=True) + "\n")
    return 0


_OBSERVER_BINDING = "OCOR_HEALTH_REDACTION_BINDING"


def _binding(credentials: dict[str, str]) -> str:
    canonical = json.dumps(credentials, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _observer_unavailable(output: Path) -> None:
    message = {"status": "OBSERVER_START_FAILED_DIAGNOSTIC_ONLY", "error": "observer unavailable"}
    try:
        (output / "health-observer-status.json").write_text(json.dumps(message, sort_keys=True) + "\n")
    except OSError:
        print(json.dumps(message), file=sys.stderr)


def start_health_observer(output: Path, limit: int,
                          credentials: dict[str, str] | None = None) -> subprocess.Popen[Any] | None:
    try:
        # The local lane launcher also uses this port, without a campaign snapshot.
        if credentials is None:
            credentials = _redaction_inputs(Path(__file__).resolve().parents[1])
        environment = {**os.environ, _OBSERVER_BINDING: _binding(credentials)}
        return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--execute", "--observe-health",
                                 "--output-dir", str(output), "--observer-timeout", str(limit + 60),
                                 "--observer-since", str(int(time.time()))],
                                env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        _observer_unavailable(output)
        return None


def finish_health_observer(process: subprocess.Popen[Any] | None, output: Path) -> None:
    """Never raise into the qualifying gate, including on observer crashes."""
    try:
        errors = _release_diagnostic(process, observer=True) if process is not None else []
        artifacts = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in output.glob("health-observer*") if path.is_file() and path.name != "health-observer-manifest.json"}
        (output / "health-observer-manifest.json").write_text(json.dumps({
            "status": "DIAGNOSTIC_ONLY", "observer_exit_code": process.returncode if process is not None else None,
            "cleanup_errors": errors, "artifacts": artifacts, "interpretation": "REM-0017-CI-0049-RELAY-HEALTH (2026-10-14), option 1",
        }, indent=2, sort_keys=True) + "\n")
    except (OSError, subprocess.SubprocessError) as exc:
        # Even inability to write diagnostic output cannot change pytest's result.
        print(json.dumps({"health_observer_error": type(exc).__name__, "status": "DIAGNOSTIC_ONLY"}), file=sys.stderr)

WEIGHTS_PATH = Path(__file__).with_name("campaign_test_weights.json")
DEFAULT_TEST_WEIGHT = 0.1  # Minimum measured seconds per case.
HELM_NODE = "tests/tasks/test_ocor_dev_0049.py::test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness"
INDEPENDENT_MODULES = frozenset({"tests/tasks/test_ocor_dev_0049.py"})
SEPARABLE_NODES = frozenset({HELM_NODE})
FUNCTION_MODULES = frozenset({
    "tests/tasks/test_ocor_dev_rem_0063.py",
    "tests/tasks/test_ocor_dev_rem_0063_part_2.py",
})
COSTLY_MODULES = frozenset(f"tests/tasks/test_ocor_dev_rem_0063_part_{n}.py" for n in (4, 5, 7, 8))
PREDICTION_FACTOR = 1.4
PREDICTION_LIMIT = 2430


class WeightProfile:
    """One validated snapshot for assignment, prediction and the published digest."""

    def __init__(self, raw: bytes) -> None:
        data = weights.document(raw)
        self.sha256 = weights.digest(raw)
        expected = {"generator_version", "head", "groups", "functions", "unmeasured_seconds"}
        require = weights.require
        require(set(data) in (expected, expected | {"local"}), "unexpected fields")
        require(type(data["generator_version"]) is int and data["generator_version"] == weights.VERSION,
                "wrong generator version")
        require(_hex(data["head"], 40), "invalid head")
        self.default = _seconds(data["unmeasured_seconds"])
        require(self.default == 1.0, "wrong default")
        groups = data["groups"]
        require(isinstance(groups, dict) and groups.keys() == weights.GROUPS, "missing CI provenance")
        artifacts: set[int] = set()
        merges: set[str] = set()
        hashes = {"projection_sha256", "junit_sha256", "result_sha256", "zip_sha256"}
        for name, source in groups.items():
            require(isinstance(source, dict) and set(source) == hashes | {
                "head", "merge_sha", "group", "run_id", "artifact_id"
            }, "malformed source")
            require(source["head"] == data["head"] and source["group"] == name
                    and _hex(source["merge_sha"], 40), "inconsistent provenance")
            require(all(_hex(source[field], 64) for field in hashes), "invalid source hash")
            require(_positive_int(source["run_id"]) and _positive_int(source["artifact_id"]), "invalid Actions ID")
            artifacts.add(source["artifact_id"])
            merges.add(source["merge_sha"])
        require(len(artifacts) == len(groups) and len(merges) == 1, "inconsistent campaign")
        if "local" in data:
            local = data["local"]
            require(isinstance(local, dict) and set(local) == {"scale", "common", "junit_sha256"}
                    and _hex(local["junit_sha256"], 64) and _positive_int(local["common"])
                    and _seconds(local["scale"]) > 0, "invalid calibration")
        functions = data["functions"]
        require(isinstance(functions, dict) and bool(functions), "missing measurements")
        self.means: dict[str, float] = {}
        for key, stats in functions.items():
            classname, _, function = key.partition("::")
            require(weights.function_key(classname, function) == key, "invalid function key")
            require(isinstance(stats, dict) and set(stats) == {"count", "mean", "maximum"}
                    and _positive_int(stats["count"]), "invalid measurement")
            mean = _seconds(stats["mean"])
            require(mean <= _seconds(stats["maximum"]), "mean exceeds maximum")
            self.means[key] = max(DEFAULT_TEST_WEIGHT, mean)


def _hex(value: object, size: int) -> bool:
    return isinstance(value, str) and len(value) == size and re.fullmatch("[a-f0-9]+", value) is not None


def _positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _seconds(value: Any) -> float:
    if type(value) not in (int, float) or value < 0 or value > sys.float_info.max or not math.isfinite(value):
        raise ValueError("invalid duration")
    return float(value)


def load_weights() -> WeightProfile:
    try:
        return WeightProfile(WEIGHTS_PATH.read_bytes())
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        raise CampaignError(f"invalid weights profile: {exc}") from exc


class CampaignError(RuntimeError):
    """The campaign cannot supply qualifying evidence."""



def check_deadline(elapsed: float, *, limit: int = FULL_SUITE_LIMIT_SECONDS, threshold: int = PO_DECISION_THRESHOLD_SECONDS) -> bool:
    if elapsed >= limit:
        raise CampaignError(f"{limit // 60}-minute campaign limit reached")
    return elapsed > threshold


def junit_identity(nodeid: str) -> tuple[str, str]:
    """(classname, name) that pytest's junitxml reports for a node ID."""
    path, bracket, params = nodeid.partition("[")
    names = path.split("::")
    names[0] = names[0].replace("/", ".")
    if names[0].endswith(".py"):
        names[0] = names[0][:-3]
    names[-1] += bracket + params
    return ".".join(names[:-1]), names[-1]


def weight_key(nodeid: str) -> str:
    classname, name = junit_identity(nodeid)
    return f"{classname}::{name.partition('[')[0]}"


def node_weight(nodeid: str, profile: WeightProfile | None = None) -> float:
    snapshot = profile or load_weights()
    seconds = snapshot.means.get(weight_key(nodeid), snapshot.default)
    return max(1200.0, seconds) if nodeid == HELM_NODE else seconds


def collection_digest(nodeids: list[str]) -> str:
    return hashlib.sha256("\n".join(nodeids).encode()).hexdigest()


def partition_digest(parts: list[list[str]]) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def pytest_environment(directory: Path) -> dict[str, str]:
    """Resolve runtime and root packages from the suite's own checkout in every phase."""
    suite = directory.resolve()
    environment = os.environ.copy()
    paths = [str(suite / "src"), str(suite.parent)]
    if inherited := environment.get("PYTHONPATH"):
        paths.append(inherited)
    environment["PYTHONPATH"] = os.pathsep.join(paths)
    return environment


def collect_nodeids(directory: Path, selection: list[str]) -> list[str]:
    """Node IDs pytest collects in ``directory``; any collection error fails closed."""
    result = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection],
                            cwd=directory, env=pytest_environment(directory), capture_output=True, text=True, timeout=600, check=False)
    nodeids = [line for line in result.stdout.splitlines() if "::" in line and not line.startswith(" ")]
    if result.returncode or not nodeids or len(nodeids) != len(set(nodeids)):
        raise CampaignError(f"pytest collection failed (exit {result.returncode}): {result.stdout[-2000:]}{result.stderr[-2000:]}")
    return nodeids


def command_vector_fits(argv: list[str], env: Mapping[str, str]) -> bool:
    """True when this host can execve ``argv`` with ``env``.

    The kernel counts each string's bytes, its NUL and one pointer, plus a
    second copy of the executable path, and rejects one string of 32 pages
    or more. ``SC_ARG_MAX`` already includes the environment.
    """
    if not argv:
        return False
    page = os.sysconf("SC_PAGE_SIZE")
    limit = os.sysconf("SC_ARG_MAX")
    pointer = struct.calcsize("P")
    encoded = [os.fsencode(item) for item in argv]
    encoded.extend(os.fsencode(f"{key}={value}") for key, value in env.items())
    if any(len(item) >= 32 * page for item in encoded):
        return False
    return sum(len(item) + 1 + pointer for item in encoded) + len(encoded[0]) + 1 <= limit


# Same delivery as the lane launchers. The lane module imports this supervisor,
# so the programs are copied here and that module stays byte-identical.
# A short process assigns the argv pytest would see after ``python -m pytest``.
# The interpreter consumes ``-m`` and ``pytest``; copying that execve vector
# into sys.argv makes ``-m`` a marker expression and deselects the part.
# The short commands carry only a parent-computed hex digest, never IDs.
# The same snapshot must pass byte authentication and structural checks.
_SELECTION_READER = """\
import hashlib, json, runpy, sys
from pathlib import Path

try:
    raw = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != "EXPECTED_SHA256":
        raise ValueError("digest")
    document = json.loads(raw.decode("utf-8"))
    if not isinstance(document, dict) or set(document) != {"selection"}:
        raise ValueError("fields")
    selection = document["selection"]
    if (not isinstance(selection, list) or not selection
            or any(not isinstance(item, str) or not item or "\\x00" in item for item in selection)
            or len(set(selection)) != len(selection)):
        raise ValueError("node IDs")
    for item in selection:
        item.encode("utf-8")
    # The parent's unique representation also rejects repeated JSON keys.
    if raw != (json.dumps(document, sort_keys=True) + "\\n").encode("utf-8"):
        raise ValueError("representation")
except (OSError, ValueError, RecursionError, OverflowError):
    raise SystemExit("invalid part selection")
"""

_PART_PYTEST_LAUNCHER = _SELECTION_READER + """\
output, junit = json.loads(sys.argv[2])
sys.argv = ["pytest", "-v", "--cov=src", "--cov-report=term-missing",
            "--cov-report=json:" + str(Path(output) / "runtime_coverage_post_approval.json"),
            "--junitxml=" + junit, *selection]
runpy.run_module("pytest", run_name="__main__")
"""

_PART_COLLECT_LAUNCHER = _SELECTION_READER + """\
sys.argv = ["pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection]
runpy.run_module("pytest", run_name="__main__")
"""


def _write_selection_spec(spec_path: Path, selection: list[str]) -> str:
    raw = (json.dumps({"selection": selection}, sort_keys=True) + "\n").encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_bytes(raw)
    return digest


def collect_part_selection(directory: Path, selection: list[str], spec_path: Path) -> list[str]:
    """Direct collection, or the same collection from the selection spec when argv does not fit."""
    env = pytest_environment(directory)
    direct = [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection]
    if command_vector_fits(direct, env):
        return collect_nodeids(directory, selection)
    digest = _write_selection_spec(spec_path, selection)
    completed = subprocess.run(
        [sys.executable, "-c", _PART_COLLECT_LAUNCHER.replace("EXPECTED_SHA256", digest), str(spec_path)],
        cwd=directory, env=env, capture_output=True, text=True, timeout=600, check=False)
    nodeids = [line for line in completed.stdout.splitlines() if "::" in line and not line.startswith(" ")]
    if completed.returncode or not nodeids or len(nodeids) != len(set(nodeids)):
        raise CampaignError(f"pytest collection failed (exit {completed.returncode}): {completed.stdout[-2000:]}{completed.stderr[-2000:]}")
    return nodeids


def part_pytest_command(output: Path, selection: list[str], *, env: Mapping[str, str], spec_path: Path,
                        junit: Path | None = None) -> list[str]:
    """The direct pytest command, or a short launcher when that command does not fit."""
    junit = junit or output / "runtime_junit_post_approval.xml"
    direct = [sys.executable, "-m", "pytest", "-v", "--cov=src", "--cov-report=term-missing",
              f"--cov-report=json:{output / 'runtime_coverage_post_approval.json'}",
              f"--junitxml={junit}", *selection]
    if command_vector_fits(direct, env):
        return direct
    digest = _write_selection_spec(spec_path, selection)
    return [sys.executable, "-c", _PART_PYTEST_LAUNCHER.replace("EXPECTED_SHA256", digest), str(spec_path),
            json.dumps([str(output), str(junit)])]


def partition_units(nodeids: list[str]) -> list[list[str]]:
    """Keep other modules whole; qualified 0049 cases are independent units."""
    units: dict[str, list[str]] = {}
    for node in nodeids:
        module = node.split("::", 1)[0]
        units.setdefault(node if module in INDEPENDENT_MODULES else module, []).append(node)
    return list(units.values())


def ci_units(nodeids: list[str]) -> list[list[str]]:
    """Only the two oversized CI modules have whole-function granularity."""
    groups: dict[str, list[str]] = {}
    for unit in partition_units(nodeids):
        module = unit[0].split("::", 1)[0]
        if module in FUNCTION_MODULES:
            for node in unit:
                groups.setdefault(node.partition("[")[0], []).append(node)
        else:
            groups[unit[0]] = unit
    return list(groups.values())


def _total(costs: Mapping[str, float], nodes: list[str]) -> float:
    try:
        return math.fsum(costs[n] for n in nodes)
    except OverflowError as exc:
        raise CampaignError("weights prediction overflow") from exc


def within_budget(seconds: float) -> bool:
    return seconds * PREDICTION_FACTOR <= PREDICTION_LIMIT


class _Allocation:
    """Compute each cost once, including when searching for a feasible part count."""

    def __init__(self, nodes: list[str], count: int, profile: WeightProfile) -> None:
        if count < 2:
            raise CampaignError("the suite must run in at least 2 parts")
        if len(nodes) != len(set(nodes)) or len(nodes) < count:
            raise CampaignError(f"cannot partition {len(nodes)} collected tests into {count} nonempty parts")
        if len({junit_identity(node) for node in nodes}) != len(nodes):
            raise CampaignError("collected node IDs are not uniquely identifiable in JUnit")
        self.order = {node: position for position, node in enumerate(nodes)}
        self.helm = HELM_NODE in self.order
        self.unknown = sum(weight_key(node) not in profile.means for node in nodes) / len(nodes)
        self.costs = {node: node_weight(node, profile) for node in nodes}
        self.units = ci_units([node for node in nodes if node != HELM_NODE])
        if len(self.units) + self.helm < count:
            raise CampaignError(f"cannot partition {len(self.units) + self.helm} units into {count} nonempty parts")
        self.weights = {unit[0]: _total(self.costs, unit) for unit in self.units}
        self.units.sort(key=lambda unit: (-self.weights[unit[0]], unit[0]))

    def assign(self, count: int) -> list[list[str]]:
        loads = [(0.0, index) for index in range(int(self.helm), count)]
        assigned: list[list[str]] = [[] for _ in range(count)]
        if self.helm:
            assigned[0] = [HELM_NODE]
        for unit in self.units:
            load, index = heapq.heappop(loads)
            assigned[index].extend(unit)
            heapq.heappush(loads, (load + self.weights[unit[0]], index))
        if not all(assigned):
            raise CampaignError("a part received no tests")
        return [sorted(part, key=self.order.__getitem__) for part in assigned]

    def predict(self, parts: list[list[str]]) -> list[float]:
        return [_total(self.costs, part) for part in parts]

    def minimum(self) -> tuple[int | None, str | None]:
        if self.helm and not within_budget(self.costs[HELM_NODE]):
            return None, HELM_NODE
        for unit in self.units:
            if not within_budget(self.weights[unit[0]]) or not isolated([unit]):
                module = unit[0].split("::", 1)[0]
                return None, weight_key(unit[0]) if module in FUNCTION_MODULES else module
        for count in range(2, len(self.units) + self.helm + 1):
            parts = self.assign(count)
            if within_budget(max(self.predict(parts))) and isolated(parts):
                return count, None
        return None, None


def isolated(parts: list[list[str]]) -> bool:
    for part in parts:
        costly = Counter(module for node in part if (module := node.split("::", 1)[0]) in COSTLY_MODULES)
        if len(costly) > 1 or sum(costly.values()) > 1152:
            return False
    return True


def partition(nodeids: list[str], count: int) -> list[list[str]]:
    """Assignment alone, also available for diagnostics on refused campaigns."""
    return _Allocation(nodeids, count, load_weights()).assign(count)


def check_partition_budget(nodeids: list[str], count: int) -> dict[str, Any]:
    """Local gate and common precondition for every shard and the aggregator."""
    profile = load_weights()
    allocation = _Allocation(nodeids, count, profile)
    parts = allocation.assign(count)
    predicted = allocation.predict(parts)
    peak = max(predicted)
    if not within_budget(peak) or not isolated(parts):
        minimum, blocker = allocation.minimum()
        raise CampaignError(
            f"CI budget or isolation failed: predicted={peak} adjusted={peak * PREDICTION_FACTOR:g} "
            f"limit={PREDICTION_LIMIT} minimum_parts={minimum} unmeasured={allocation.unknown} "
            f"blocking_unit={blocker}"
        )
    return dict(parts=parts, predicted_seconds=predicted, weights_sha256=profile.sha256,
                unmeasured_fraction=allocation.unknown)


def _part_document(path: Path) -> dict[str, Any]:
    try:
        return weights.document(path.read_bytes())
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        raise CampaignError(f"invalid {path.name}: {exc}") from exc


def _guard_bytes(path: Path) -> bytes:
    import stat

    try:
        resolved = path.resolve()
    except RuntimeError as exc:
        raise ValueError("unresolvable guard path") from exc
    if resolved != path or not path.is_file():
        raise ValueError("invalid guard file")
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("linked guard file")
        return stream.read()


def _guard_subtests(proof: Path, xml: bytes, cases: list[ET.Element]) -> int:
    raw = _guard_bytes(proof)
    data = weights.document(raw)

    def encode() -> bytes:
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()

    if (set(data) != {"cases", "junit_sha256", "checksum"} or raw != encode()
            or data["junit_sha256"] != hashlib.sha256(xml).hexdigest()):
        raise ValueError("invalid guard proof or JUnit digest")
    checksum = data.pop("checksum")
    rows = data["cases"]
    if (checksum != hashlib.sha256(encode()).hexdigest()
            or not isinstance(rows, list) or len(rows) != len(cases)):
        raise ValueError("invalid guard checksum or case count")
    total = 0
    for row, case in zip(rows, cases, strict=True):
        if (not isinstance(row, dict) or set(row) != {"classname", "name", "calls", "subtests"}
                or any(not case.get(key, "").strip() or row[key] != case.get(key)
                       for key in ("classname", "name"))
                or type(row["calls"]) is not int or row["calls"] != 1
                or type(row["subtests"]) is not int or row["subtests"] < 0):
            raise ValueError("invalid guard case or report count")
        total += row["subtests"]
    return total


def _junit_snapshot(
    path: Path, *, part: bool = False, required_modules: list[str] | None = None,
    guard: bool = False,
) -> tuple[ET.Element, dict[str, int], list[tuple[str, str]]]:
    """Validate the same tree used for identities, totals and the merged output."""
    try:
        try:
            checkout = Path(__file__).resolve().parents[1]
        except RuntimeError as exc:
            raise CampaignError("unresolvable checkout path") from exc
        measured = guard and not part and path.absolute() == checkout / "reports/tests/guards_junit.xml"
        raw = _guard_bytes(path.absolute()) if measured else path.read_bytes()
        text = raw.decode("utf-8-sig")
        if "\x00" in text or text.startswith("\ufeff"):
            raise ValueError("invalid JUnit encoding")
        declaration = re.match(r"<\?xml[ \t\r\n]+([^?]*)\?>", text)
        if declaration:
            encoding = re.search(r"""\bencoding\s*=\s*['"]([^'"]*)['"]""", declaration[1])
            if encoding and encoding[1].lower() != "utf-8":
                raise ValueError("expected UTF-8 JUnit XML")
        root = ET.fromstring(text)
        suites = list(root) if root.tag == "testsuites" else [root]
        if not suites or ((part or measured) and len(suites) != 1):
            raise CampaignError("nonqualifying JUnit: wrong suite count")
        cases: list[tuple[str, str]] = []
        allowed = {"properties", "system-out", "system-err"}
        for suite in suites:
            children = suite.findall("testcase")
            extra = _guard_subtests(checkout / ".ocor/guards_junit.proof.json", raw, children) if measured else 0
            if (suite.tag != "testsuite" or not children
                    or any(child.tag not in allowed | {"testcase"} for child in suite)
                    or suite.get("tests") != str(len(children) + extra)
                    or any(suite.get(key, "" if part or measured else "0") != "0"
                           for key in ("errors", "failures", "skipped"))):
                raise CampaignError("nonqualifying JUnit: incorrect suite or totals")
            for case in children:
                identity = (case.get("classname", ""), case.get("name", ""))
                if (part or measured) and (not all(field.strip() for field in identity) or "time" not in case.attrib):
                    raise CampaignError("nonqualifying JUnit: missing identity or time")
                if any(child.tag not in allowed for child in case):
                    raise CampaignError("nonqualifying JUnit case: " + "::".join(identity))
                if "classname" in case.attrib and "name" in case.attrib:
                    weights.function_key(*identity)
                cases.append(identity)
        counts = {"tests": len(cases), "failures": 0, "errors": 0, "skipped": 0}
        weights.check_junit_tree(root, len(suites), len(cases))
        if len(set(cases)) != len(cases):
            raise CampaignError("nonqualifying JUnit: duplicated tests")
        modules = {component for classname, _ in cases for component in classname.split(".")}
        if missing := set(required_modules or []) - modules:
            raise CampaignError(f"required guard not executed: {sorted(missing)}")
        return root, counts, cases
    except (OSError, ET.ParseError, ValueError, LookupError, RecursionError, OverflowError) as exc:
        raise CampaignError(f"JUnit absent or invalid: {exc}") from exc


def junit_cases(path: Path) -> list[tuple[str, str]]:
    """Every executed case; a case with failure, error or skip is nonqualifying."""
    return _junit_snapshot(path)[2]


def combine_coverage(suite: Path, files: list[Path], output: Path) -> None:
    data = output / "runtime_coverage.combined"
    copies = []
    for index, source in enumerate(files, start=1):
        copies.append(output / f"runtime_coverage.part-{index}")
        shutil.copyfile(source, copies[-1])
    for command in ([sys.executable, "-m", "coverage", "combine", f"--data-file={data}", *map(str, copies)],
                    [sys.executable, "-m", "coverage", "json", f"--data-file={data}", "-o", str(output / "runtime_coverage_post_approval.json")]):
        result = subprocess.run(command, cwd=suite, capture_output=True, text=True, timeout=600, check=False)
        if result.returncode:
            raise CampaignError(f"coverage aggregation failed: {result.stdout[-1000:]}{result.stderr[-1000:]}")


def aggregate(parts_dir: Path, suite_repository: Path, count: int, output: Path, *, required_modules: list[str]) -> dict[str, Any]:
    """Accept the parts only if their union is exactly the suite collected on this HEAD."""
    output.mkdir(parents=True, exist_ok=True)
    try:
        suite = suite_repository / "ocor-runtime"
        collected = collect_nodeids(suite, ["tests/"])
        plan = check_partition_budget(collected, count)
        expected = plan["parts"]
        found: dict[int, Path] = {}
        metadata: dict[int, dict[str, Any]] = {}
        for meta_path in sorted(parts_dir.rglob("partition.json")):
            meta = _part_document(meta_path)
            index = meta.get("shard_index")
            if type(meta.get("shard_count")) is not int or meta["shard_count"] != count or type(index) is not int or not 1 <= index <= count or index in found:
                raise CampaignError(f"invalid or repeated shard metadata: {meta_path}")
            found[index] = meta_path.parent
            metadata[index] = meta
        if sorted(found) != list(range(1, count + 1)):
            raise CampaignError(f"expected parts 1..{count}, found {sorted(found)}")
        executed: list[tuple[str, str]] = []
        parts: list[dict[str, Any]] = []
        durations: list[float] = []
        snapshots = []
        for index in range(1, count + 1):
            directory = found[index]
            if missing_files := [name for name in PART_ARTIFACTS if not (directory / name).is_file()]:
                raise CampaignError(f"part {index} lacks {missing_files} (coverage data is mandatory)")
            meta = metadata[index]
            if meta.get("weights_sha256") != plan["weights_sha256"]:
                raise CampaignError(f"part {index} uses different weights")
            if (_seconds(meta.get("selected_weight_seconds")) != plan["predicted_seconds"][index - 1]):
                raise CampaignError(f"part {index} reports a different weight")
            if type(meta.get("collected_count")) is not int or meta.get("collected_sha256") != collection_digest(collected) or meta.get("collected_count") != len(collected):
                raise CampaignError(f"part {index} ran a different collection than this HEAD")
            if meta.get("selected") != expected[index - 1] or meta.get("partition_sha256") != partition_digest(expected):
                raise CampaignError(f"part {index} selection differs from the deterministic partition")
            result = _part_document(directory / "campaign_result.json")
            if (result.get("status") != "PASS" or type(result.get("shard_index")) is not int
                    or type(result.get("shard_count")) is not int
                    or result.get("shard_index") != index or result.get("shard_count") != count):
                raise CampaignError(f"part {index} campaign is not PASS for this shard")
            duration = _seconds(result["duration_seconds"])
            check_deadline(duration, limit=PART_LIMIT_SECONDS, threshold=PART_REBALANCE_SECONDS)
            root, _, cases = _junit_snapshot(directory / "runtime_junit_post_approval.xml", part=True)
            snapshots.append((root, cases))
            executed.extend(cases)
            durations.append(duration)
            parts.append({"shard_index": index, "tests": len(cases), "duration_seconds": duration,
                          "predicted_seconds": plan["predicted_seconds"][index - 1],
                          "selected_sha256": hashlib.sha256(json.dumps(expected[index - 1]).encode()).hexdigest()})
        wanted = {junit_identity(node) for node in collected}
        occurrences = Counter(executed)
        seen = set(occurrences)
        duplicated = sorted(case for case, times in occurrences.items() if times > 1)
        discrepancies = {"missing": sorted("::".join(case) for case in wanted - seen),
                         "duplicated": ["::".join(case) for case in duplicated],
                         "unexpected": sorted("::".join(case) for case in seen - wanted)}
        for key, cases_found in discrepancies.items():
            if cases_found:
                raise CampaignError(f"union of parts has {key} tests: {cases_found[:20]}")
        union = {"collected": len(collected), "executed": len(executed), **discrepancies}
        modules = {part for classname, _ in executed for part in classname.split(".")}
        if absent := set(required_modules) - modules:
            raise CampaignError(f"required guard not executed: {sorted(absent)}")
        merged = ET.Element("testsuites")
        for index, (root, cases) in enumerate(snapshots, start=1):
            if sorted(cases) != sorted(junit_identity(node) for node in expected[index - 1]):
                raise CampaignError(f"part {index} JUnit differs from its selection")
        for index, (root, _) in enumerate(snapshots, start=1):
            suite_element = root if root.tag == "testsuite" else root[0]
            suite_element.set("name", f"{suite_element.get('name', 'pytest')}-part-{index}")
            merged.append(suite_element)
        ET.ElementTree(merged).write(output / "runtime_junit_post_approval.xml", encoding="utf-8", xml_declaration=True)
        check_junit(output / "runtime_junit_post_approval.xml", required_modules=required_modules)
        combine_coverage(suite, [found[index] / "runtime_coverage.data" for index in range(1, count + 1)], output)
        longest = max(durations)
        refresh = plan["unmeasured_fraction"] > 0.05 or any(
            Decimal(str(actual)) > Decimal(str(predicted)) * Decimal(str(PREDICTION_FACTOR))
            for actual, predicted in zip(durations, plan["predicted_seconds"], strict=True)
        )
        summary = {"weights_sha256": plan["weights_sha256"], "weights_refresh_required": refresh,
                   "unmeasured_fraction": plan["unmeasured_fraction"],
                   "status": "PASS", "mode": "AGGREGATE", "shard_count": count, "parts": parts, "union": union,
                   "counts": {"tests": len(executed), "failures": 0, "errors": 0, "skipped": 0},
                   "collected_sha256": collection_digest(collected), "partition_sha256": partition_digest(expected),
                   "required_modules": required_modules, "longest_part_seconds": longest,
                   "rebalance_required": longest > PART_REBALANCE_SECONDS}
        (output / "campaign_result.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        return summary
    except (CampaignError, OSError, ValueError, KeyError, TypeError, RecursionError, ET.ParseError, subprocess.SubprocessError) as exc:
        (output / "campaign_result.json").write_text(json.dumps({"status": "FAIL", "mode": "AGGREGATE", "error": str(exc)}, indent=2, sort_keys=True) + "\n")
        if isinstance(exc, CampaignError):
            raise
        raise CampaignError(str(exc)) from exc


def _counter(value: Any) -> bool:
    return type(value) is int and value >= 0


def _running(entry: Any) -> None:
    if not isinstance(entry, dict) or not isinstance(entry.get("State"), dict):
        raise CampaignError("invalid Docker state")
    state = entry["State"]
    identity = entry.get("Id")
    if (not isinstance(identity, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", identity)
            or not _counter(entry.get("RestartCount"))
            or state.get("Running") is not True or state.get("OOMKilled") is not False
            or ("StartedAt" in state and (not isinstance(state["StartedAt"], str) or not state["StartedAt"].strip()))):
        raise CampaignError("invalid, stopped or OOM killed Docker service")


def check_stack(initial: dict[str, Any], current: dict[str, Any]) -> None:
    if (not isinstance(initial, dict) or not isinstance(current, dict)
            or not initial or initial.keys() != current.keys()):
        raise CampaignError("mandatory stack disappeared")
    for name, before in initial.items():
        if not isinstance(name, str) or not name.strip():
            raise CampaignError("invalid stack identity")
        after = current[name]
        _running(before)
        _running(after)
        if (after["Id"] != before["Id"] or after["RestartCount"] != before["RestartCount"]
                or after["State"].get("StartedAt") != before["State"].get("StartedAt")):
            raise CampaignError(f"service restarted, stopped or OOM killed: {name}")


def check_junit(path: Path, *, required_modules: list[str] | None = None) -> dict[str, int]:
    return _junit_snapshot(path, required_modules=required_modules, guard=True)[1]


def verify_revision(repository: Path, expected_head: str) -> None:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repository, capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    if head != expected_head:
        raise CampaignError(f"candidate HEAD mismatch: {head}")
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=repository, capture_output=True, text=True, timeout=10, check=True).stdout
    if dirty:
        raise CampaignError("candidate has tracked changes")


def _probe_output(command: list[str], *, kind: bool) -> str:
    run = kind_observer.run_probe if kind else subprocess.run
    try:
        # Keep CalledProcessError and TimeoutExpired intact for the v2 observer.
        result = run(command, capture_output=True, text=True, encoding="utf-8", errors="strict",
                     timeout=10, check=True)
        if type(result.returncode) is not int or result.returncode != 0 or not isinstance(result.stdout, str):
            raise CampaignError("expected text from stack probe")
        result.stdout.encode("utf-8")
        return result.stdout
    except UnicodeError as exc:
        raise CampaignError("invalid UTF-8 from stack probe") from exc


def _inventory(*, kind: bool) -> list[dict[str, Any]]:
    project = "ocor-poc" if kind else "ocor-bootstrap"
    label = "io.x-k8s.kind.cluster" if kind else "com.docker.compose.project"
    listing = _probe_output(["docker", "ps", "-q" if kind else "-aq", "--filter",
                             f"label={label}={project}"], kind=kind)
    if listing and not re.fullmatch(r"(?:[a-zA-Z0-9_.-]+\n)*[a-zA-Z0-9_.-]+\n?", listing):
        raise CampaignError("malformed Docker listing")
    ids = listing.splitlines()
    if not ids:
        return []
    if len(set(ids)) != len(ids) or any(not i[0].isalnum() for i in ids):
        raise CampaignError("invalid Docker inventory")
    raw = _probe_output(["docker", "inspect", *ids], kind=kind)
    try:
        entries = json.loads(raw, object_pairs_hook=weights.unique, parse_float=weights._finite_float)
        json.dumps(entries, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError) as exc:
        raise CampaignError("invalid Docker inspect JSON") from exc
    if not isinstance(entries, list) or len(entries) != len(ids):
        raise CampaignError("incomplete Docker inspection")
    names: set[str] = set()
    seen: set[str] = set()
    for requested, entry in zip(ids, entries, strict=True):
        _running(entry)
        identity, name = entry["Id"], entry.get("Name")
        config = entry.get("Config")
        labels = config.get("Labels") if isinstance(config, dict) else None
        if (not isinstance(name, str) or not re.fullmatch(rf"/{project}-[A-Za-z0-9_.-]+", name)
                or not isinstance(labels, dict) or labels.get(label) != project
                or name in names or identity in seen
                or not (identity == requested or (re.fullmatch("[0-9a-f]{12}", requested)
                        and re.fullmatch("[0-9a-f]{64}", identity) and identity.startswith(requested)))):
            raise CampaignError("Docker identity mismatch or outside owned scope")
        if kind:
            if not re.fullmatch("[0-9a-f]{64}", identity) or entry["RestartCount"] != 0:
                raise CampaignError("invalid or restarted kind container")
            settings = entry.get("NetworkSettings")
            networks = settings.get("Networks") if isinstance(settings, dict) else None
            if (not isinstance(networks, dict) or not networks
                    or any(not name.strip() or not isinstance(net, dict) for name, net in networks.items())):
                raise CampaignError("invalid kind network inventory")
            # Before attachment require evidence of the kind bridge or an
            # isolated OCOR test network. An unrelated bridge gives no grace.
            if not any(name in ("kind", "ocor-bootstrap_ocor-bootstrap")
                       or name.startswith("ocor-poc-") for name in networks):
                raise CampaignError("kind node outside owned network scope")
        if not kind and (not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?Z",
                                           entry["State"].get("StartedAt", ""))
                         or not re.fullmatch("[0-9a-f]{64}", identity)):
            raise CampaignError("missing Docker start or invalid container ID")
        names.add(name)
        seen.add(identity)
    return entries


def inspect_stack() -> dict[str, Any]:
    return {entry["Name"]: entry for entry in _inventory(kind=False)}


def _properties(text: str) -> dict[str, Any]:
    fields: dict[str, str] = {}
    for line in text.removesuffix("\n").split("\n"):
        key, sep, value = line.partition("=")
        if not sep or key in fields:
            raise CampaignError("malformed or duplicate systemctl property")
        fields[key] = value
    if (fields.keys() != {"NRestarts", "MainPID", "ActiveState"}
            or any(not re.fullmatch("[0-9]{1,10}", fields[k]) for k in ("NRestarts", "MainPID"))):
        raise CampaignError("missing or invalid systemctl property")
    pid, restarts = int(fields["MainPID"]), int(fields["NRestarts"])
    if pid > 2**31 - 1 or restarts > 2**32 - 1:
        raise CampaignError("out-of-range systemctl counter")
    return {"restarts": restarts, "active": fields["ActiveState"], "pid": pid}


def _validate_runtime(identity: str, values: Any) -> None:
    if (not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*:(containerd|kubelet)", identity)
            or not isinstance(values, dict) or not _counter(values.get("pid"))
            or not _counter(values.get("restarts")) or type(values.get("admitted", True)) is not bool
            or values.get("active") not in ("active", "activating", "inactive", "failed", "deactivating",
                                            "maintenance", "reloading", "refreshing")):
        raise CampaignError("invalid Kubernetes service observation")


def inspect_kubernetes_runtimes_raw() -> dict[str, dict[str, Any]]:
    """Observe systemd inside only the disposable OCOR kind nodes."""
    current = {}
    for node in _inventory(kind=True):
        admitted = "ocor-bootstrap_ocor-bootstrap" in node["NetworkSettings"]["Networks"]
        for service in ("containerd", "kubelet"):
            identity = node["Id"] + ":" + service
            values = _properties(_probe_output(["docker", "exec", node["Id"], "systemctl", "show", service,
                                                "--property=ActiveState,MainPID,NRestarts"], kind=True))
            values["admitted"] = admitted
            _validate_runtime(identity, values)
            current[identity] = values
    return current


def inspect_kubernetes_runtimes() -> dict[str, dict[str, Any]]:
    return kind_observer.inspect_kubernetes_runtimes(inspect_kubernetes_runtimes_raw)


def qualification_kind_binary(repository: Path) -> Path:
    for parent in (repository, *repository.parents):
        binary = parent / ".ocor/tools/bin/kind"
        if binary.is_file():
            return binary.resolve()
    found = shutil.which("kind")
    if found:
        return Path(found).resolve()
    # An absent official binary cannot prove intended removal.
    return repository / ".ocor/tools/bin/kind"


def check_kubernetes_runtimes(history: dict[str, dict[str, Any]], current: dict[str, dict[str, Any]]) -> None:
    for snapshot in (current, history):
        if not isinstance(snapshot, dict):
            raise CampaignError("invalid Kubernetes service inventory")
        for identity, values in snapshot.items():
            _validate_runtime(identity, values)
    updates = {}
    for identity, after in current.items():
        before = history.get(identity)
        initializing_kubelet = identity.endswith(":kubelet") and not after.get("admitted", True) and before is None
        if (after["restarts"] != 0 or after["active"] == "failed"
                or (after.get("admitted", False) and (after["active"] != "active" or after["pid"] <= 0))
                or (before is not None and (after["active"] != "active" or after["pid"] != before["pid"]))):
            raise CampaignError(f"Kubernetes service restarted or failed: {identity}")
        if not initializing_kubelet and after["active"] == "active" and after["pid"] > 0:
            updates[identity] = after

    # Absence in docker ps is not proof of an intended teardown. Every UUID
    # previously observed must have the same v2 remover/destroy proof.
    missing = set(history) - set(current)
    for node in sorted({identity.split(":", 1)[0] for identity in missing}):
        kind_observer.confirm_missing_node(node)
    for identity in missing:
        del history[identity]
    history.update(updates)


def collect_kubernetes_diagnostics(output: Path) -> None:
    """Collect before SIGINT allows the fixture to remove its owned kind node."""
    with output.open("w") as log:
        try:
            current = inspect_kubernetes_runtimes()
            log.write(json.dumps(current, sort_keys=True) + "\n")
            for node in sorted({key.split(":", 1)[0] for key in current}):
                for command in (["docker", "stats", "--no-stream", node],
                                ["docker", "exec", node, "journalctl", "-u", "containerd", "-u", "kubelet", "--no-pager", "-n", "200"]):
                    result = subprocess.run(command, capture_output=True, text=True, timeout=20, check=False)
                    log.write(result.stdout + result.stderr)
        except (OSError, subprocess.SubprocessError, CampaignError, KeyError, ValueError) as exc:
            log.write(f"Kubernetes diagnostics incomplete: {exc}\n")


def stop(process: subprocess.Popen[Any], *, resume: bool = False) -> None:
    failure: OSError | subprocess.SubprocessError | None = None
    try:
        if process.poll() is not None:
            return
        os.killpg(process.pid, signal.SIGINT)
        if resume:
            os.killpg(process.pid, signal.SIGCONT)
    except ProcessLookupError:
        # Exit between poll and signal still requires reaping.
        pass
    except OSError as exc:
        failure = exc
    if failure is None:
        try:
            process.wait(timeout=60)
            return
        except subprocess.TimeoutExpired:
            pass
        except (OSError, subprocess.SubprocessError) as exc:
            failure = exc
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError as exc:
        failure = exc
        try:
            process.kill()
        except OSError:
            pass
    try:
        process.wait(timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CampaignError("could not reap pytest process") from exc
    if failure is not None:
        raise CampaignError("pytest shutdown failed") from failure


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--repository", type=Path, help="separate, immutable candidate checkout; always runs its FULL suite")
    parser.add_argument("--expected-head", help="exact candidate commit, required with --repository")
    parser.add_argument("--shard-count", type=int, help="number N >= 2 of deterministic CI parts")
    parser.add_argument("--shard-index", type=int, help="1-based part executed on this runner's own stack")
    parser.add_argument("--aggregate", type=Path, metavar="PARTS_DIR", help="verify the parts' union against --collect-only")
    parser.add_argument("--observe-health", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--observer-timeout", type=int, default=FULL_SUITE_LIMIT_SECONDS + 60, help=argparse.SUPPRESS)
    parser.add_argument("--observer-since", type=int, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.observe_health:
        if not args.execute or not 1 <= args.observer_timeout <= FULL_SUITE_LIMIT_SECONDS + 60:
            parser.error("health observation requires --execute and a bounded timeout")
    if bool(args.repository) != bool(args.expected_head):
        parser.error("--repository and --expected-head must be supplied together")
    if args.shard_count is not None and args.shard_count < 2:
        parser.error("--shard-count must be at least 2")
    if args.shard_index is not None and (args.shard_count is None or args.aggregate or not 1 <= args.shard_index <= args.shard_count):
        parser.error("--shard-index requires --shard-count and must be within 1..N")
    if args.aggregate and (args.shard_count is None or not args.execute):
        parser.error("--aggregate requires --shard-count and --execute")
    if args.shard_count is not None and args.shard_index is None and not args.aggregate:
        parser.error("--shard-count requires --shard-index or --aggregate")
    output = None
    try:
        if args.observe_health:
            return run_health_observer(args.output_dir.resolve(), args.observer_timeout, args.observer_since or int(time.time()))
        output = args.output_dir.resolve()
        if args.execute:
            output.mkdir(parents=True, exist_ok=True)
        return _campaign(args, output)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, OverflowError) as exc:
        mode = ("OBSERVE_HEALTH" if args.observe_health else "CHECK_ONLY" if not args.execute
                else "AGGREGATE" if args.aggregate else "SHARD" if args.shard_index else "FULL")
        message = type(exc).__name__ if mode in {"FULL", "SHARD"} else str(exc) or type(exc).__name__
        failure = {"status": "FAIL", "mode": mode, "error": message,
                   "error_type": type(exc).__name__}
        if output is not None and args.execute and not args.observe_health:
            try:
                (output / "campaign_result.json").write_text(json.dumps(failure, indent=2, sort_keys=True) + "\n")
            except (OSError, ValueError) as write_error:
                failure["summary_error"] = type(write_error).__name__
        print(json.dumps(failure))
        return 1


def _campaign(args: argparse.Namespace, output: Path) -> int:
    repository = Path(__file__).resolve().parents[1]
    suite_repository = args.repository.resolve() if args.repository else repository
    required_modules = ["test_ocor_dev_0048"]
    if args.repository or (suite_repository / "ocor-runtime/tests/tasks/test_ocor_dev_0049.py").is_file():
        required_modules.append("test_ocor_dev_0049")
    if not args.execute:
        if args.expected_head:
            verify_revision(suite_repository, args.expected_head)
        print(json.dumps({"status": "PASS", "mode": "CHECK_ONLY", "repository": str(suite_repository), "suite": "ocor-runtime/tests/", "limit_seconds": FULL_SUITE_LIMIT_SECONDS}))
        return 0
    if args.aggregate:
        if args.expected_head:
            verify_revision(suite_repository, args.expected_head)
        summary = aggregate(args.aggregate.resolve(), suite_repository, args.shard_count, output, required_modules=required_modules)
        if args.expected_head:
            verify_revision(suite_repository, args.expected_head)
        print(json.dumps(summary))
        return 0
    # A private sibling keeps raw output outside the artifact tree and the
    # sanitized snapshot on the destination filesystem for atomic replacement.
    target = output / "campaign_result.json"
    target.unlink(missing_ok=True)
    for name in _PRIVATE_REPORTS:
        (output / name).unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".campaign-") as work:
        result = _run_tests(args, output, Path(work), repository, suite_repository, required_modules)
    target.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps(result, allow_nan=False))
    return 0 if result["status"] == "PASS" else 1


_PRIVATE_REPORTS = (
    "post_remediation_runtime.log", "runtime_junit_post_approval.xml",
    "kubernetes-diagnostics.log", "docker-stats.log", "kubernetes-runtime.log",
    "kind-teardown-observations.json",
)


def _redaction_inputs(repository: Path) -> dict[str, str]:
    env_file = repository / ".ocor/bootstrap.env"
    if env_file.parent.is_symlink() or os.environ.get("OCOR_BOOTSTRAP_ENV", str(env_file)) != str(env_file):
        raise CampaignError("unexpected bootstrap path")
    values = bootstrap_ci._credentials(repository, env_file)
    password = values["OCOR_LOCAL_POSTGRES_PASSWORD"]
    dsn = f"postgresql://ocor:{password}@127.0.0.1:55433/ocor"
    if os.environ.get("OCOR_LIVE_POSTGRES_DSN", dsn) != dsn:
        raise CampaignError("inconsistent bootstrap DSN")
    return values


def _secret_values(credentials: dict[str, str]) -> list[str]:
    return [value for key, value in credentials.items() if key != "OCOR_SPIRE_BOOTSTRAP_DIR"]


def _check_inputs(repository: Path, credentials: dict[str, str]) -> None:
    if _redaction_inputs(repository) != credentials:
        raise CampaignError("redaction inputs changed")


def _publish_report(repository: Path, source: Path, output: Path, credentials: dict[str, str]) -> None:
    _check_inputs(repository, credentials)
    secrets = _secret_values(credentials)
    # Never rename the producer's inode. A descendant could still hold an
    # open descriptor even after the pytest process has been reaped.
    with tempfile.TemporaryDirectory(dir=source.parent) as stage:
        snapshot = Path(stage) / (source.name if source.suffix != ".json" else "snapshot.json")
        shutil.copyfile(source, snapshot)
        redact_campaign_log(repository, snapshot)
        safe = snapshot.read_text()
        _check_inputs(repository, credentials)
        if redact(safe, secrets) != safe:
            raise CampaignError("redaction inputs changed or output incomplete")
        os.replace(snapshot, output / source.name)


def _run_tests(args: argparse.Namespace, output: Path, private: Path, repository: Path,
               suite_repository: Path, required_modules: list[str]) -> dict[str, Any]:
    junit = private / "runtime_junit_post_approval.xml"
    sharded = args.shard_index is not None
    limit, threshold = (PART_LIMIT_SECONDS, PART_REBALANCE_SECONDS) if sharded else (FULL_SUITE_LIMIT_SECONDS, PO_DECISION_THRESHOLD_SECONDS)
    selection = ["tests/"]
    command = [sys.executable, "-m", "pytest", "-v", "--cov=src", "--cov-report=term-missing", f"--cov-report=json:{output / 'runtime_coverage_post_approval.json'}", f"--junitxml={junit}"]
    process: subprocess.Popen[Any] | None = None
    recorder: SessionRecorder | None = None
    observer_thread = None
    health_observer = None
    decision_required = False
    shutdown_attempted = False
    cleanup_errors: list[str] = []
    # No producer (including the failure diagnostics) may start without a complete map.
    credentials = _redaction_inputs(repository)
    secrets = _secret_values(credentials)
    try:
        if args.expected_head:
            verify_revision(suite_repository, args.expected_head)
        if sharded:
            # Select explicit node IDs (never deselect) and prove pytest collects
            # exactly that selection before any test runs.
            collected = collect_nodeids(suite_repository / "ocor-runtime", ["tests/"])
            plan = check_partition_budget(collected, args.shard_count)
            parts = plan["parts"]
            selection = parts[args.shard_index - 1]
            if collect_part_selection(suite_repository / "ocor-runtime", selection, output / "part-selection.json") != selection:
                raise CampaignError("part selection does not collect exactly its node IDs")
            (output / "partition.json").write_text(json.dumps({
                "collected_count": len(collected), "collected_sha256": collection_digest(collected),
                "partition_sha256": partition_digest(parts), "selected": selection,
                "selected_weight_seconds": plan["predicted_seconds"][args.shard_index - 1],
                "weights_sha256": plan["weights_sha256"],
                "shard_count": args.shard_count, "shard_index": args.shard_index}, indent=2, sort_keys=True) + "\n")
            required_modules = []
            command = part_pytest_command(output, selection, env=pytest_environment(suite_repository / "ocor-runtime"), spec_path=output / "part-selection.json", junit=junit)
        else:
            command.extend(selection)
        initial = inspect_stack()
        if len(initial) != MANDATORY_CONTAINERS:
            raise CampaignError(f"expected {MANDATORY_CONTAINERS} mandatory containers, found {len(initial)}")
        check_stack(initial, initial)
        recorder = SessionRecorder(repository)
        health_observer = start_health_observer(output, limit, credentials)
        kubernetes_history: dict[str, dict[str, Any]] = {}
        start = time.monotonic()
        with (private / "post_remediation_runtime.log").open("w") as log:
            process = subprocess.Popen(command, cwd=suite_repository / "ocor-runtime",
                                       env=pytest_environment(suite_repository / "ocor-runtime"),
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            observer_thread = kind_observer.start_sampler(process.pid, qualification_kind_binary(suite_repository))
            while process.poll() is None:
                check_stack(initial, inspect_stack())
                current = inspect_kubernetes_runtimes()
                with (private / "kubernetes-runtime.log").open("a") as runtime_log:
                    runtime_log.write(json.dumps(current, sort_keys=True) + "\n")
                check_kubernetes_runtimes(kubernetes_history, current)
                decision_required = check_deadline(time.monotonic() - start, limit=limit, threshold=threshold) or decision_required
                time.sleep(5)
            check_stack(initial, inspect_stack())
            check_kubernetes_runtimes(kubernetes_history, inspect_kubernetes_runtimes())
        decision_required = check_deadline(time.monotonic() - start, limit=limit, threshold=threshold) or decision_required
        if process.returncode:
            raise CampaignError(f"pytest exit code {process.returncode}")
        if args.expected_head:
            verify_revision(suite_repository, args.expected_head)
        _, counts, cases = _junit_snapshot(junit, part=sharded, required_modules=required_modules)
        result = {"status": "PASS", "counts": counts, "duration_seconds": time.monotonic() - start, "candidate_head": args.expected_head, "required_modules": required_modules, "po_decision_required": decision_required}
        if sharded:
            if sorted(cases) != sorted(junit_identity(node) for node in selection):
                raise CampaignError("part JUnit differs from its selection")
            shutil.copyfile(suite_repository / "ocor-runtime/.coverage", output / "runtime_coverage.data")
            result.update({"shard_index": args.shard_index, "shard_count": args.shard_count, "limit_seconds": limit,
                           "rebalance_required": decision_required, "po_decision_required": False})
    except (CampaignError, kind_observer.TeardownObservationError, OSError, subprocess.SubprocessError, KeyError, ValueError) as exc:
        # Suspend the owned pytest process group immediately. Preserve the node
        # for diagnostics, then deliver SIGINT before resuming fixture teardown.
        frozen = False
        try:
            if process is not None and process.poll() is None:
                os.killpg(process.pid, signal.SIGSTOP)
                frozen = True
        except ProcessLookupError:
            pass
        except OSError as signal_error:
            cleanup_errors.append(type(signal_error).__name__)
        try:
            diagnostics = private / "kubernetes-diagnostics.log"
            collect_kubernetes_diagnostics(diagnostics)
            _publish_report(repository, diagnostics, output, credentials)
        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as diagnostic_error:
            cleanup_errors.append(type(diagnostic_error).__name__)
        finally:
            if process is not None:
                shutdown_attempted = True
                try:
                    stop(process, resume=frozen)
                except (CampaignError, OSError, subprocess.SubprocessError) as stop_error:
                    cleanup_errors.append(str(stop_error))
        try:
            stats = private / "docker-stats.log"
            collect_stack_diagnostics(repository, stats)
            if stats.exists():
                _publish_report(repository, stats, output, credentials)
        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as stack_error:
            cleanup_errors.append(type(stack_error).__name__)
        result = {"status": "FAIL", "error": str(exc), "po_decision_required": decision_required}
    finally:
        # Each mandatory release is independent. Keep trying even when an
        # earlier wait failed, without publishing an optimistic verdict.
        if process is not None and not shutdown_attempted:
            try:
                stop(process)
            except (CampaignError, OSError, subprocess.SubprocessError) as stop_error:
                cleanup_errors.append(str(stop_error))
        finish_health_observer(health_observer, output)
        if observer_thread is not None:
            try:
                kind_observer.stop_sampler(observer_thread)
            except (OSError, RuntimeError) as exc:
                cleanup_errors.append(f"sampler: {type(exc).__name__}")
            try:
                observations = private / "kind-teardown-observations.json"
                observations.write_text(json.dumps({
                    "removals": kind_observer.REMOVALS, "rejections": kind_observer.REJECTIONS,
                    "window_seconds": kind_observer.WINDOW_SECONDS,
                    "remover_observations": kind_observer.REMOVER_OBSERVATIONS,
                    "probe_observations": kind_observer.PROBE_OBSERVATIONS,
                    "bootstrap_recoveries": kind_observer.BOOTSTRAP_RECOVERIES,
                }, indent=2, sort_keys=True, allow_nan=False) + "\n")
                _publish_report(repository, observations, output, credentials)
            except (OSError, TypeError, ValueError, RuntimeError) as exc:
                cleanup_errors.append(f"sampler export: {type(exc).__name__}")
        if recorder is not None:
            try:
                recorder.finish()
            except (OSError, ValueError, subprocess.SubprocessError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
                cleanup_errors.append(f"recorder: {type(exc).__name__}")
        if process is not None:
            for path in (private / "post_remediation_runtime.log", junit, private / "kubernetes-runtime.log"):
                try:
                    if path.name == "kubernetes-runtime.log" and not path.exists():
                        continue
                    _publish_report(repository, path, output, credentials)
                except (OSError, ValueError, RuntimeError) as exc:
                    cleanup_errors.append(f"redaction {path.name}: {type(exc).__name__}")

    if cleanup_errors:
        if result["status"] == "PASS":
            result = {"status": "FAIL", "error": "campaign cleanup failed",
                      "po_decision_required": decision_required}
        result["cleanup_errors"] = cleanup_errors
    # Recheck even after the last replace and on the successful path.
    try:
        _check_inputs(repository, credentials)
    except (OSError, ValueError, RuntimeError):
        return {"status": "FAIL", "error": "campaign diagnostics redaction failed",
                "po_decision_required": decision_required}
    if result["status"] == "FAIL":
        result["error"] = redact(result["error"], secrets)
        if cleanup_errors:
            result["cleanup_errors"] = [redact(message, secrets) for message in cleanup_errors]
    return result


if __name__ == "__main__":
    raise SystemExit(main())
