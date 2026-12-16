#!/usr/bin/env python3
"""Provision the complete disposable CI stack from the governed build recipes.

The local bootstrap's machine-specific Fuseki image identity check is unchanged.
CI builds the locked Dockerfile (pinned base and SHA-512 source), records its image
identity on a dedicated CI tag, and qualifies it through the typed service validator.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, NoReturn, TypedDict

from acquire_fuseki_archive import SOURCES, acquire, build_context
from bootstrap_development_environment import GENERATED_SECRET_KEYS, replace_env, write_secret_file
from ocor_bootstrap_lib import BootstrapError, root, run, validate_locks
from verify_external_services import CI_FUSEKI_IMAGE


def redact(text: str, secrets: list[str]) -> str:
    for value in secrets:
        if value:
            text = text.replace(value, "[REDACTED]")
    return re.sub(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----.*?-----END (?:RSA |EC )?PRIVATE KEY-----", "[REDACTED PRIVATE KEY]", text, flags=re.DOTALL)


def redact_campaign_log(repository: Path, path: Path) -> None:
    env_file = repository / ".ocor/bootstrap.env"
    secrets = [line.split("=", 1)[1] for line in env_file.read_text().splitlines()
               if "=" in line and line.split("=", 1)[0].endswith(("TOKEN", "PASSWORD"))]
    path.write_text(redact(path.read_text(), secrets))


def collect_stack_diagnostics(repository: Path, output: Path) -> None:
    """Capture only this Compose project; redact generated credentials in logs."""
    def diagnostic(command: list[str], timeout: int) -> str:
        result = _provision_result(repository, command, timeout)
        if result.returncode:
            raise _Rejected("Docker diagnostic command failed")
        return result.stdout if command[1] == "ps" else result.stdout + result.stderr

    ids = diagnostic(["docker", "ps", "-aq", "--filter",
                      "label=com.docker.compose.project=ocor-bootstrap"], 10).split()
    if len(set(ids)) != len(ids) or any(not re.fullmatch(r"[a-f0-9]{12}(?:[a-f0-9]{52})?", i) for i in ids):
        raise _Rejected("invalid diagnostic container identity")
    if output.is_symlink() or (output.exists() and (not output.is_file() or output.stat().st_nlink != 1)):
        raise _Rejected("invalid diagnostic destination")
    with output.open("w", encoding="utf-8") as log:
        if not ids:
            log.write("No ocor-bootstrap containers\n")
            return
        env = _credentials(repository, repository / ".ocor/bootstrap.env")
        secrets = [value for key, value in env.items() if key.endswith(("TOKEN", "PASSWORD"))]
        stats = diagnostic(["docker", "stats", "--no-stream", *ids], 20)
        log.write(redact(stats, secrets))
        for identity in ids:
            text = diagnostic(["docker", "logs", "--tail", "100", identity], 10)
            log.write(f"\nContainer {identity}\n{redact(text, secrets)}")


def execute(repository: Path, command: list[str], label: str, timeout: int) -> str:
    result = run(command, cwd=repository, timeout=timeout)
    print(json.dumps({"operation": label, "exit_code": result.returncode}), flush=True)
    if result.returncode:
        # Commands can contain generated tokens: never print their argument vectors.
        raise BootstrapError(f"{label} failed")
    return result.stdout


def retained_recipe_log(log: Path) -> str:
    """Read a recipe log without following a symlink.

    Lane teardown deletes the checkout, so the caller also prints this text.
    Surrogate escapes keep every byte inside a JSON string.
    """
    if log.is_symlink() or not log.is_file():
        raise BootstrapError(f"recipe build log must be a regular file, not a symlink: {log.name}")
    return log.read_bytes().decode("utf-8", errors="surrogateescape")


def execute_logged(repository: Path, command: list[str], label: str, timeout: int, log_name: str) -> None:
    """Retain build progress even when the process fails or reaches its deadline.

    Used only before credential generation, for the locked Docker recipe.
    The on-disk log lives in the lane checkout, which teardown removes. The
    same bytes are printed on stdout so the lane's bootstrap.log keeps them.
    """
    log = repository / "reports/tests" / log_name
    log.parent.mkdir(parents=True, exist_ok=True)
    if log.is_symlink():
        raise BootstrapError(f"recipe build log must be a regular file, not a symlink: {log.name}")
    with log.open("w") as stream:
        try:
            result = subprocess.run(command, cwd=repository, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            print(json.dumps({"operation": label, "exit_code": 124, "log": str(log),
                              "retained_log": retained_recipe_log(log)}), flush=True)
            raise BootstrapError(f"timeout after {timeout}s: {label}; see {log_name}") from exc
    print(json.dumps({"operation": label, "exit_code": result.returncode, "log": str(log),
                      "retained_log": retained_recipe_log(log)}), flush=True)
    if result.returncode:
        raise BootstrapError(f"{label} failed; see {log_name}")


def owned_resources(repository: Path) -> dict[str, list[str]]:
    """Inventory every resource kind under the exact disposable Compose label."""
    commands = {
        "containers": ["docker", "ps", "-aq"],
        "volumes": ["docker", "volume", "ls", "-q"],
        "networks": ["docker", "network", "ls", "-q"],
    }
    return {
        kind: execute(repository, command + ["--filter", "label=com.docker.compose.project=ocor-bootstrap"],
                      f"teardown inventory {kind}", 10).split()
        for kind, command in commands.items()
    }


class ResourceInventory(TypedDict):
    containers: dict[str, str]
    volumes: list[str]
    networks: dict[str, str]


def _ownership_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("ambiguous ownership object")
    return result


def _ownership_json(text: str) -> dict[str, Any]:
    value = json.loads(text, object_pairs_hook=_ownership_object)
    if not isinstance(value, dict):
        raise ValueError("invalid ownership object")
    # Reject NaN, infinities (including exponent overflow) and lone surrogates
    # even inside Docker extensions that will not be retained.
    json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8")
    return value


def _identity(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", value):
        raise ValueError("invalid resource identity")
    return value


def _identities(values: object) -> list[str]:
    if not isinstance(values, list):
        raise ValueError("invalid resource list")
    result = [_identity(item) for item in values]
    if len(set(result)) != len(result):
        raise ValueError("duplicate identity")
    return result


def _named_resources(values: object, *, live: bool) -> dict[str, str]:
    if not isinstance(values, dict):
        raise ValueError("invalid resource map")
    result = {_identity(k): _identity(v) for k, v in values.items()}
    # A name may be reused across a campaign, never within one snapshot.
    if live and len(set(result.values())) != len(result):
        raise ValueError("duplicate name")
    return result


def _docker_rows(text: str, field: str) -> dict[str, str]:
    result = {}
    for line in text.splitlines():
        row = _ownership_json(line)
        key = _identity(row.get("ID"))
        if key in result:
            raise ValueError("duplicate Docker identity")
        result[key] = _identity(row.get(field))
    return _named_resources(result, live=True)


def session_inventory(repository: Path) -> ResourceInventory:
    try:
        containers = execute(repository, ["docker", "ps", "-a", "--no-trunc", "--format", "{{json .}}"], "session container inventory", 10)
        volumes = execute(repository, ["docker", "volume", "ls", "-q"], "session volume inventory", 10)
        networks = execute(repository, ["docker", "network", "ls", "--no-trunc", "--format", "{{json .}}"], "session network inventory", 10)
        return {"containers": _docker_rows(containers, "Names"), "volumes": _identities(volumes.splitlines()),
                "networks": _docker_rows(networks, "Name")}
    except (OSError, ValueError, TypeError, RecursionError, BootstrapError, subprocess.SubprocessError):
        raise BootstrapError("session inventory acquisition failed") from None


def _snapshot(repository: Path, *, short: bool = False) -> ResourceInventory:
    try:
        current = session_inventory(repository)
        if short and set(current) == {"containers", "volumes"}:
            current = {**current, "networks": {}}
        if set(current) != {"containers", "volumes", "networks"}:
            raise ValueError("incomplete inventory")
        return {"containers": _named_resources(current["containers"], live=True),
                "volumes": _identities(current["volumes"]),
                "networks": _named_resources(current["networks"], live=True)}
    except (OSError, KeyError, TypeError, ValueError, BootstrapError, subprocess.SubprocessError):
        raise BootstrapError("invalid session inventory") from None


def owned_test_name(name: str) -> bool:
    return bool(re.fullmatch(r"ocor-(?:spike|poc|c5-backbone)-[A-Za-z0-9_.-]+", name))


def _event_binding(event: dict[str, Any]) -> dict[str, Any] | None:
    kind = event["Type"]
    if not isinstance(kind, str) or not kind.strip():
        raise ValueError("invalid event type")
    if kind not in ("container", "network", "volume"):
        return None
    action, actor = event["Action"], event["Actor"]
    if not isinstance(action, str) or not action.strip() or not isinstance(actor, dict):
        raise ValueError("invalid ownership event")
    identity = _identity(actor["ID"])
    attributes = actor.get("Attributes", {})
    if not isinstance(attributes, dict):
        raise ValueError("invalid attributes")
    if (kind == "container" and action in ("create", "start")) or (kind == "network" and action == "create"):
        fields = {"name": _identity(attributes["name"])}
    elif kind == "volume" and action == "mount":
        fields = {"container": _identity(attributes["container"])}
    else:
        return None
    return {"Type": kind, "Action": action, "Actor": {"ID": identity, "Attributes": fields}}


def session_resources(events: list[dict[str, Any]]) -> ResourceInventory:
    """Bind mounts independently of order. Conflicting names invalidate the capture."""
    names: dict[str, dict[str, str]] = {"container": {}, "network": {}}
    mounts = set()
    try:
        for raw in events:
            event = _event_binding(raw)
            if event is None:
                continue
            kind, actor = event["Type"], event["Actor"]
            identity, fields = actor["ID"], actor["Attributes"]
            if kind == "volume":
                mounts.add((identity, fields["container"]))
            elif names[kind].setdefault(identity, fields["name"]) != fields["name"]:
                raise ValueError("conflicting ownership")
    except (ValueError, KeyError, TypeError):
        raise BootstrapError("invalid ownership event sequence") from None
    containers = {key: name for key, name in names["container"].items() if owned_test_name(name)}
    volumes = {key for key, owner in mounts if owner in containers}
    networks = {key: name for key, name in names["network"].items()
                if owned_test_name(name) or (name == "kind" and "ocor-poc-control-plane" in containers.values())}
    return {"containers": containers, "volumes": sorted(volumes), "networks": networks}


class SessionRecorder:
    """Bind disposal to this session, including failures during startup."""

    def __init__(self, repository: Path):
        self.repository = repository
        self.path = repository / ".ocor/campaign-resources.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.marker = self.path.with_suffix(".incomplete")
        try:
            self.marker.touch(exist_ok=False)
        except FileExistsError as exc:
            raise BootstrapError("incomplete ownership capture already exists") from exc
        self.events: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self._finish_once = threading.Lock()
        self.stopping = threading.Event()
        self.cancel_read = threading.Event()
        self.before: ResourceInventory = {"containers": {}, "networks": {}, "volumes": []}
        self.thread: threading.Thread | None = None
        started = False
        try:
            self.since = str(int(time.time()))
            self.before = _snapshot(repository)
            self.process = subprocess.Popen(
                ["docker", "events", "--since", self.since, "--format", "{{json .}}"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            started = True
            self.thread = threading.Thread(target=self._read_stream, daemon=True)
            self.thread.start()
        except Exception as exc:
            self.errors.append(f"startup: {type(exc).__name__}")
            if started:
                self._release()
            self._deposit("INTERRUPTED" if started else "NOT_STARTED")
            raise BootstrapError("ownership capture failed during startup") from None

    def _read_stream(self) -> None:
        # Never block close() behind a buffered readline if the child survives
        # a failed signal or another process still holds a pipe open.
        import os
        import selectors

        stdout, stderr = self.process.stdout, self.process.stderr
        try:
            assert stdout is not None and stderr is not None
            pending = bytearray()
            with selectors.DefaultSelector() as streams:
                streams.register(stdout, selectors.EVENT_READ)
                streams.register(stderr, selectors.EVENT_READ)
                while not self.cancel_read.is_set():
                    for key, _ in streams.select(timeout=0.1):
                        data = os.read(key.fd, 65536)
                        if not data:
                            streams.unregister(key.fd)
                            if key.fileobj is stdout:
                                if pending or not self.stopping.is_set():
                                    self.errors.append("ownership stream incomplete")
                                return
                        elif key.fileobj is stdout:
                            pending.extend(data)
                            *lines, tail = pending.split(b"\n")
                            pending = tail
                            self.observe(lines)
                            if self.errors:
                                return
        except Exception as exc:
            self.errors.append(f"stream: {type(exc).__name__}")

    def observe(self, lines: list[bytearray] | None = None) -> None:
        try:
            assert self.process.stdout is not None
            for line in self.process.stdout if lines is None else lines:
                event = _event_binding(_ownership_json(
                    line.decode("utf-8") if isinstance(line, (bytes, bytearray)) else line))
                if event is not None:
                    self.events.append(event)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            self.errors.append(f"event: {type(exc).__name__}")

    def _attempt(self, operation: str, call: Callable[[], object]) -> object:
        try:
            return call()
        except Exception as exc:
            # Release actions are independent. Never expose exception payloads.
            self.errors.append(f"{operation}: {type(exc).__name__}")
            return None

    def _release(self) -> None:
        child = self.process
        thread = self.thread
        if thread is not None and not self._attempt("thread state", thread.is_alive):
            self.errors.append("Docker ownership observer ended unexpectedly")
        self.stopping.set()
        if self._attempt("poll", child.poll) is not None:
            self.errors.append("Docker ownership event stream ended unexpectedly")
        else:
            self._attempt("terminate", child.terminate)
        status = self._attempt("wait", lambda: child.wait(timeout=10))
        if status is None:
            self._attempt("kill", child.kill)
            self._attempt("reap", lambda: child.wait(timeout=10))
            self.cancel_read.set()
        elif status not in (0, -15, 143):  # Docker CLI can map SIGTERM to 128 + 15.
            self.errors.append("Docker ownership process failed")
        if thread is not None:
            self._attempt("join", lambda: thread.join(timeout=10))
            if self._attempt("thread state", thread.is_alive) is not False:
                self.errors.append("Docker ownership recorder did not stop")
                self.cancel_read.set()
                self._attempt("final join", lambda: thread.join(timeout=10))
        for name, stream in (("stdout", child.stdout), ("stderr", child.stderr)):
            if stream is not None:
                self._attempt(name, stream.close)

    def _deposit(self, capture: str) -> None:
        import tempfile

        try:
            try:
                resources = session_resources(self.events.copy())
            except BootstrapError:
                self.errors.append("event: BootstrapError")
                capture = "INTERRUPTED"
                resources = {"containers": {}, "networks": {}, "volumes": []}
            record = {"repository": str(self.repository.resolve()), "before_volumes": self.before["volumes"],
                      "before_containers": list(self.before["containers"]), "before_networks": list(self.before["networks"]),
                      "resources": resources, "errors": self.errors.copy(), "capture": capture}
            _validate_record(record, self.repository)
            out = tempfile.NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8", delete=False)
            temporary = Path(out.name)
            try:
                with out:
                    out.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
                temporary.replace(self.path)
            finally:
                temporary.unlink(missing_ok=True)
            self.marker.unlink()
        except Exception:
            raise BootstrapError("ownership capture could not be deposited") from None

    def finish(self) -> None:
        # A late caller must not replace another session's ledger or marker.
        if not self._finish_once.acquire(blocking=False):
            raise BootstrapError("ownership recorder already finished")
        self._release()
        self._deposit("INTERRUPTED" if self.errors else "COMPLETE")
        if self.errors:
            raise BootstrapError("ownership capture failed; session resources require diagnosis")


def _validate_record(record: dict[str, Any], repository: Path) -> bool:
    """Return whether this is the legacy volume-only format, after checking all fields."""
    if record.get("repository") != str(repository.resolve()):
        raise ValueError("wrong repository")
    short = set(record) == {"repository", "before_volumes", "resources"}
    required = {"repository", "resources", "before_containers", "before_volumes", "before_networks", "errors"}
    if not short and set(record) not in (required, required | {"capture"}):
        raise ValueError("invalid ledger fields")
    resources = record["resources"]
    expected = {"containers", "volumes"} if short else {"containers", "volumes", "networks"}
    if not isinstance(resources, dict) or set(resources) != expected:
        raise ValueError("invalid resource fields")
    for key in expected:
        if not (short and key == "containers"):
            _identities(record["before_" + key])
    containers = _named_resources(resources["containers"], live=False)
    networks = _named_resources(resources.get("networks", {}), live=False)
    _identities(resources["volumes"])
    if (short and containers) or not all(owned_test_name(name) for name in containers.values()):
        raise ValueError("unattributed container")
    for name in networks.values():
        if not owned_test_name(name) and not (name == "kind" and "ocor-poc-control-plane" in containers.values()):
            raise ValueError("unattributed network")
    errors = record.get("errors", [])
    if not isinstance(errors, list) or any(not isinstance(err, str) or not err.strip() for err in errors):
        raise ValueError("invalid capture errors")
    if "capture" in record:
        state = record["capture"]
        if state not in ("COMPLETE", "INTERRUPTED", "NOT_STARTED") or (state == "COMPLETE") == bool(errors):
            raise ValueError("inconsistent capture")
        if state == "NOT_STARTED" and (
            any(resources.values()) or len(errors) != 1 or not errors[0].startswith("startup: ")
        ):
            raise ValueError("inconsistent startup failure")
        for err in errors:
            if err not in {"Docker ownership observer ended unexpectedly", "Docker ownership event stream ended unexpectedly",
                           "Docker ownership process failed", "Docker ownership recorder did not stop", "ownership stream incomplete"} and not re.fullmatch(
                r"(?:startup|event|stream|thread state|poll|terminate|wait|kill|reap|join|final join|stdout|stderr): [A-Za-z_][A-Za-z0-9_]*", err
            ):
                raise ValueError("invalid diagnostic")
    return short


def _read_ledger(repository: Path) -> tuple[dict[str, Any], bool] | None:
    path = repository / ".ocor/campaign-resources.json"
    try:
        try:
            path.with_suffix(".incomplete").lstat()
        except FileNotFoundError:
            pass
        else:
            raise BootstrapError("incomplete ownership capture requires diagnosis")
        try:
            path.lstat()
        except FileNotFoundError:
            return None
        if path.is_symlink() or not path.is_file():
            raise BootstrapError("invalid ownership ledger")
        record = _ownership_json(path.read_bytes().decode("utf-8"))
        return record, _validate_record(record, repository)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise BootstrapError("invalid ownership ledger") from None


def cleanup_session_resources(repository: Path) -> dict[str, list[str]]:
    ledger = _read_ledger(repository)
    if ledger is None:
        return {"containers": [], "volumes": []}
    record, short = ledger
    resources = record["resources"]
    eligible = {key: set(resources.get(key, {})) - set(record.get("before_" + key, []))
                for key in ("containers", "volumes", "networks")}

    errors = ["ownership capture failed"] if record.get("errors") else []

    def observe() -> dict[str, set[str]]:
        try:
            return remaining()
        except BootstrapError as exc:
            raise BootstrapError("; ".join([*errors, str(exc)])) from None

    def remaining() -> dict[str, set[str]]:
        current = _snapshot(repository, short=short)
        for key, names in (("containers", current["containers"]), ("networks", current["networks"])):
            for identity in eligible[key].intersection(names):
                if names[identity] != resources[key][identity]:
                    raise BootstrapError("session inventory ownership mismatch")
        return {"containers": eligible["containers"].intersection(current["containers"]),
                "volumes": eligible["volumes"].intersection(current["volumes"]),
                "networks": eligible["networks"].intersection(current["networks"])}

    # Disappearance never grants authority to a later object of the same name.
    present = observe()
    for kind, command, label, timeout in (
        ("containers", ["docker", "rm", "--force"], "owned test container teardown", 60),
        ("volumes", ["docker", "volume", "rm"], "attributed session volume teardown", 30),
        ("networks", ["docker", "network", "rm"], "attributed test network teardown", 30),
    ):
        for identity in sorted(present[kind]):
            try:
                execute(repository, [*command, identity], label, timeout)
            except (BootstrapError, OSError, ValueError, subprocess.SubprocessError):
                errors.append(label + " failed")
        after = observe()
        if any(after[key] - present[key] for key in eligible):
            raise BootstrapError("; ".join([*errors, "session inventory identity appeared during teardown"]))
        present = after
    residual = {key: sorted(values) for key, values in present.items()}
    print(json.dumps({"operation": "session resource residual", "residual": residual,
                      "errors": errors, "status": "FAIL" if errors or any(residual.values()) else "PASS"}), flush=True)
    if errors or any(residual.values()):
        raise BootstrapError("; ".join(["session resources remain or cleanup failed", *errors]))
    return residual


def teardown(repository: Path) -> dict[str, object]:
    """Always export residue and preserve failures; remove test attachments first."""
    errors = []
    try:
        cleanup_session_resources(repository)
    except (BootstrapError, OSError, ValueError, subprocess.SubprocessError) as exc:
        errors.append(str(exc))
    credentials = (repository / ".ocor/bootstrap.env").is_file()
    if credentials:
        try:
            execute(repository, [sys.executable, "scripts/reset_test_environment.py", "--execute"], "governed teardown", 180)
        except (BootstrapError, OSError, subprocess.SubprocessError) as exc:
            errors.append(str(exc))
    residual = owned_resources(repository)
    failed = bool(errors or any(residual.values()))
    print(json.dumps({"operation": "teardown residual", "residual": residual, "errors": errors,
                      "status": "FAIL" if failed else "PASS"}), flush=True)
    if failed:
        detail = "owned resources remain after teardown" if credentials else "teardown credentials absent but owned resources remain"
        raise BootstrapError(detail + ("; " + "; ".join(errors) if errors else ""))
    return {"status": "PASS", "operation": "teardown", "result": "REMOVED" if credentials else "ALREADY_REMOVED", "residual": residual}


_TYPED_SERVICES = frozenset({
    "terminusdb", "typedb", "fuseki", "opa-keycloak", "openbao", "spiffe-spire",
    "postgresql", "kafka", "qdrant", "temporal", "seaweedfs",
})
_CONTROL_PLANE = "spiffe://ocor.test/ocor/control-plane"


class _Rejected(BootstrapError):
    """Only locally defined messages may cross the provisioning boundary."""


class _LockRejected(_Rejected):
    """Lock and recipe admission failed before any provisioning action."""


_LOCK_TOOL_IDS = frozenset({
    "docker", "git", "github-cli", "java", "node", "python", "ruff", "typescript", "uv",
})
_LOCK_SERVICE_IDS = frozenset({
    "fuseki", "kafka", "keycloak", "opa", "openbao", "postgresql", "qdrant", "seaweedfs",
    "spire-agent", "spire-server", "temporal", "temporal-admin-tools", "terminusdb", "typedb",
})
_LOCK_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_LOCK_SHA512 = re.compile(r"^[0-9a-f]{128}$")
_LOCK_IMAGE = re.compile(r"^[^\s@]+@sha256:([0-9a-f]{64})$")
_LOCK_ID = re.compile(r"^[a-z0-9-]+$")
_LOCK_SOURCE = re.compile(r"^https://")
_LOCK_COMMAND = re.compile(r"^[a-zA-Z0-9._-]+$")
_LOCK_VERSION_ENV = re.compile(r"^[A-Z][A-Z0-9_]*$")
_LOCK_DOCKERFILE = re.compile(r"^infra/[A-Za-z0-9_./-]+$")
_LOCK_OUTPUT_IMAGE = re.compile(r"^[a-z0-9_./-]+:[a-zA-Z0-9_.-]+$")


def _lock_fail() -> NoReturn:
    raise _LockRejected("invalid bootstrap locks") from None


def _lock_str(value: object) -> str:
    if not isinstance(value, str) or type(value) is not str:
        _lock_fail()
    return value


def _lock_dict(value: object) -> dict[str, Any]:
    if not isinstance(value, dict) or type(value) is not dict:
        _lock_fail()
    return value


def _lock_list(value: object) -> list[Any]:
    if not isinstance(value, list) or type(value) is not list:
        _lock_fail()
    return value


def _lock_strict_json(data: bytes) -> dict[str, Any]:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError
        return result

    def constant(value: str) -> Any:
        raise ValueError

    def finite(value: str) -> float:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError
        return number

    try:
        text = data.decode("utf-8")
        value = json.loads(text, object_pairs_hook=unique, parse_constant=constant, parse_float=finite)
        if type(value) is not dict:
            _lock_fail()
        canonical = json.dumps(value, indent=2, sort_keys=True) + "\n"
        if canonical != text or canonical.encode("utf-8") != data:
            _lock_fail()
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (UnicodeDecodeError, ValueError, TypeError, RecursionError, OverflowError):
        _lock_fail()
    return value


def _lock_root(doc: dict[str, Any], key: str) -> None:
    if set(doc) != {"schema_version", "architecture", "acquired_at", key}:
        _lock_fail()
    if _lock_str(doc["schema_version"]) != "1.0":
        _lock_fail()
    if _lock_str(doc["architecture"]) != platform.machine():
        _lock_fail()
    acquired = _lock_str(doc["acquired_at"])
    try:
        datetime.fromisoformat(acquired.replace("Z", "+00:00"))
    except ValueError:
        _lock_fail()


def _lock_ids(items: list[Any], expected: frozenset[str], count: int) -> None:
    if len(items) != count:
        _lock_fail()
    ids = [_lock_str(_lock_dict(item).get("id")) for item in items]
    if len(set(ids)) != count or set(ids) != expected:
        _lock_fail()


def _lock_tools(doc: dict[str, Any]) -> None:
    _lock_root(doc, "tools")
    items = _lock_list(doc["tools"])
    common = {"id", "version", "source", "official_source", "license", "provider", "integrity"}
    for raw in items:
        item = _lock_dict(raw)
        provider = _lock_str(item.get("provider"))
        if provider == "container":
            if set(item) != common | {"container_image", "version_env"}:
                _lock_fail()
            match = _LOCK_IMAGE.fullmatch(_lock_str(item["container_image"]))
            if match is None or match.group(1) != _lock_str(item["integrity"]):
                _lock_fail()
            if _LOCK_VERSION_ENV.fullmatch(_lock_str(item["version_env"])) is None:
                _lock_fail()
        elif provider in ("host", "repository"):
            if set(item) != common | {"command", "version_args", "version_pattern"}:
                _lock_fail()
            if _LOCK_COMMAND.fullmatch(_lock_str(item["command"])) is None:
                _lock_fail()
            args = _lock_list(item["version_args"])
            if not args or any(type(argument) is not str for argument in args):
                _lock_fail()
            pattern = _lock_str(item["version_pattern"])
            if not pattern:
                _lock_fail()
            try:
                re.compile(pattern)
            except re.error:
                _lock_fail()
        else:
            _lock_fail()
        if _LOCK_ID.fullmatch(_lock_str(item["id"])) is None:
            _lock_fail()
        if not _lock_str(item["version"]) or not _lock_str(item["license"]):
            _lock_fail()
        if item["official_source"] is not True:
            _lock_fail()
        if _LOCK_SOURCE.match(_lock_str(item["source"])) is None:
            _lock_fail()
        if _LOCK_SHA256.fullmatch(_lock_str(item["integrity"])) is None:
            _lock_fail()
    _lock_ids(items, _LOCK_TOOL_IDS, len(_LOCK_TOOL_IDS))


def _lock_services(doc: dict[str, Any]) -> None:
    _lock_root(doc, "services")
    items = _lock_list(doc["services"])
    common = {"id", "version", "source", "official_source", "license"}
    build_fields = {"base_image", "dockerfile", "output_image", "output_sha256", "source_sha512"}
    for raw in items:
        item = _lock_dict(raw)
        has_image = "image" in item
        has_build = "build" in item
        if has_image == has_build:
            _lock_fail()
        if has_image:
            if set(item) != common | {"image"}:
                _lock_fail()
            if _LOCK_IMAGE.fullmatch(_lock_str(item["image"])) is None:
                _lock_fail()
        else:
            if set(item) != common | {"build"}:
                _lock_fail()
            build = _lock_dict(item["build"])
            if set(build) != build_fields:
                _lock_fail()
            if _LOCK_IMAGE.fullmatch(_lock_str(build["base_image"])) is None:
                _lock_fail()
            if _LOCK_DOCKERFILE.fullmatch(_lock_str(build["dockerfile"])) is None:
                _lock_fail()
            if _LOCK_OUTPUT_IMAGE.fullmatch(_lock_str(build["output_image"])) is None:
                _lock_fail()
            if _LOCK_SHA256.fullmatch(_lock_str(build["output_sha256"])) is None:
                _lock_fail()
            if _LOCK_SHA512.fullmatch(_lock_str(build["source_sha512"])) is None:
                _lock_fail()
        if _LOCK_ID.fullmatch(_lock_str(item["id"])) is None:
            _lock_fail()
        if not _lock_str(item["version"]) or not _lock_str(item["license"]):
            _lock_fail()
        if item["official_source"] is not True:
            _lock_fail()
        if _LOCK_SOURCE.match(_lock_str(item["source"])) is None:
            _lock_fail()
    _lock_ids(items, _LOCK_SERVICE_IDS, len(_LOCK_SERVICE_IDS))


def _verify_admitted(repository: Path, admitted: dict[str, bytes]) -> None:
    try:
        for name in ("toolchain", "services"):
            if _regular(repository / f"infra/{name}.lock.json") != admitted[name]:
                raise _LockRejected("bootstrap locks changed between reads")
    except _LockRejected:
        raise
    except (BootstrapError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, RecursionError, subprocess.SubprocessError):
        _lock_fail()


def _response_object(text: str, label: str) -> dict[str, Any]:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError
        return result

    try:
        if not isinstance(text, str):
            raise ValueError
        value = json.loads(text, object_pairs_hook=unique)
        if not isinstance(value, dict):
            raise ValueError
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value
    except (ValueError, RecursionError):
        raise _Rejected(f"invalid {label} JSON") from None


def _typed_report(text: str) -> dict[str, Any]:
    report = _response_object(text, "typed service health")
    rows = report.get("services")
    if (set(report) != {"status", "services"} or report["status"] != "PASS"
            or not isinstance(rows, list) or len(rows) != len(_TYPED_SERVICES)):
        raise _Rejected("typed service report incomplete or not PASS")
    expected = set(_TYPED_SERVICES)
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {"service", "status", "detail"}
                or not isinstance(row["service"], str) or row["service"] not in expected
                or row["status"] != "READY" or not isinstance(row["detail"], dict)):
            raise _Rejected("invalid or unready typed service")
        expected.remove(row["service"])
    return report


def _setup_report(text: str, *, fixtures: bool) -> None:
    collection, field = ("fixtures", "target") if fixtures else ("steps", "step")
    expected = ({"terminusdb", "typedb"} if fixtures else
                {"spire_trust", "keycloak_realm", "opa_policy", "openbao_paths", "graph_databases"})
    report = _response_object(text, collection)
    rows = report.get(collection)
    if (set(report) != {"status", collection} or report["status"] != "PASS"
            or not isinstance(rows, list) or len(rows) != len(expected)):
        raise _Rejected(f"invalid {collection} report")
    for row in rows:
        key = row.get(field) if isinstance(row, dict) else None
        if (not isinstance(key, str) or key not in expected
                or row.get("result") not in ("CREATED", "ALREADY_INITIALIZED")):
            raise _Rejected(f"invalid {collection} outcome")
        expected.remove(key)
        if fixtures:
            count = row.get("operation_count")
            if (set(row) != {"target", "result", "operation_count", "source_sha256", "verification_sha256"}
                    or type(count) is not int or count < 0
                    or not all(isinstance(row[k], str) and re.fullmatch("[0-9a-f]{64}", row[k])
                               for k in ("source_sha256", "verification_sha256"))):
                raise _Rejected("invalid fixture measurement")
        elif set(row) != {"step", "result", "detail"} or not isinstance(row["detail"], dict):
            raise _Rejected("invalid initialization detail")


def _spiffe_path(value: object) -> bool:
    return (isinstance(value, str) and re.fullmatch(r"(?:/[a-zA-Z0-9._-]+)+", value) is not None
            and not {".", ".."}.intersection(value.split("/")))


def _agent_parent(text: str) -> str:
    agents = _response_object(text, "SPIRE agent").get("agents")
    if isinstance(agents, list) and len(agents) == 1 and isinstance(agents[0], dict):
        identity = agents[0].get("id")
        if (isinstance(identity, dict) and identity.get("trust_domain") == "ocor.test"
                and _spiffe_path(identity.get("path"))):
            return "spiffe://ocor.test" + str(identity["path"])
    raise _Rejected("unexpected SPIRE attested agent set")


def _validate_svids(text: str) -> None:
    entries = _response_object(text, "SPIRE material").get("svids")
    if not isinstance(entries, list):
        raise _Rejected("invalid SVID list")
    seen: set[str] = set()
    for entry in entries:
        name = entry.get("spiffe_id") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.startswith("spiffe://") or name in seen:
            raise _Rejected("invalid or ambiguous SVID identity")
        domain, _, path = name[len("spiffe://"):].partition("/")
        if not re.fullmatch(r"[a-z0-9._-]{1,255}", domain) or not _spiffe_path("/" + path):
            raise _Rejected("invalid SVID identity")
        seen.add(name)
    if _CONTROL_PLANE not in seen:
        raise _Rejected("control-plane SVID absent")


def _provision_result(repository: Path, command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    result = run(command, cwd=repository, timeout=timeout)
    if (type(result.returncode) is not int or not isinstance(result.stdout, str)
            or not isinstance(result.stderr, str)):
        raise _Rejected("invalid provisioning command response")
    result.stdout.encode("utf-8")
    result.stderr.encode("utf-8")
    return result


def _provision_execute(repository: Path, command: list[str], label: str, timeout: int) -> str:
    result = _provision_result(repository, command, timeout)
    print(json.dumps({"operation": label, "exit_code": result.returncode}), flush=True)
    if result.returncode:
        raise _Rejected(f"{label} failed")
    return result.stdout


def _regular(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise _Rejected("expected a regular provisioning file")
    return path.read_bytes()


def _recipe(repository: Path, admitted_services: bytes | None = None) -> tuple[list[dict[str, Any]], dict[str, Any], str, bytes]:
    raw = _regular(repository / "infra/services.lock.json")
    if admitted_services is not None and raw != admitted_services:
        raise _Rejected("bootstrap locks changed between reads")
    lock = _response_object(raw.decode("utf-8"), "services lock")
    rows = lock.get("services")
    if not isinstance(rows, list):
        raise _Rejected("invalid service list")
    images: dict[str, str] = {}
    build: dict[str, Any] = {}
    for service in rows:
        name = service.get("id") if isinstance(service, dict) else None
        if not isinstance(name, str) or not re.fullmatch("[a-z0-9-]+", name) or name in images:
            raise _Rejected("invalid service identity")
        if name == "fuseki":
            if build or "image" in service or not isinstance(service.get("build"), dict) or not service["build"]:
                raise _Rejected("invalid Fuseki build")
            build = service["build"]
        else:
            image = service.get("image")
            if not isinstance(image, str) or not re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", image):
                raise _Rejected("invalid service image")
            images[name] = image
    if ("spire-server" not in images or build.get("dockerfile") != "infra/fuseki/Dockerfile"
            or not all(isinstance(build.get(key), str) and re.fullmatch(pattern, build[key]) for key, pattern in (
                ("source_sha512", "[0-9a-f]{128}"), ("output_sha256", "[0-9a-f]{64}"),
                ("base_image", r"[^\s@]+@sha256:[0-9a-f]{64}")))):
        raise _Rejected("incomplete locked recipe")
    recipe = _regular(repository / build["dockerfile"])
    lines = recipe.decode("utf-8").splitlines()
    bases = [line for line in lines if re.match(r"\s*FROM\b", line, re.I)]
    digests = [line for line in lines if re.match(r"\s*ARG\s+FUSEKI_SHA512\b", line, re.I)]
    if bases != ["FROM " + build["base_image"]] or digests != ["ARG FUSEKI_SHA512=" + build["source_sha512"]]:
        raise _Rejected("Fuseki recipe differs from the locked base/source")
    return rows, build, images["spire-server"], recipe


def _admit_locks(repository: Path) -> dict[str, bytes]:
    admitted: dict[str, bytes] = {}
    try:
        for name in ("toolchain", "services"):
            admitted[name] = _regular(repository / f"infra/{name}.lock.json")
        _lock_tools(_lock_strict_json(admitted["toolchain"]))
        _lock_services(_lock_strict_json(admitted["services"]))
    except _LockRejected:
        raise
    except (BootstrapError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, RecursionError, subprocess.SubprocessError):
        _lock_fail()
    try:
        errors = validate_locks(repository)
        if type(errors) is not list or errors or any(type(item) is not str for item in errors):
            _lock_fail()
    except _LockRejected:
        raise
    except (BootstrapError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, RecursionError, subprocess.SubprocessError):
        _lock_fail()
    _verify_admitted(repository, admitted)
    return admitted


def _admit_recipe(repository: Path, admitted: dict[str, bytes]) -> tuple[list[dict[str, Any]], dict[str, Any], str, bytes]:
    try:
        return _recipe(repository, admitted["services"])
    except _LockRejected:
        raise
    except _Rejected as exc:
        raise _LockRejected(str(exc)) from None
    except (BootstrapError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, RecursionError, subprocess.SubprocessError):
        _lock_fail()


def _check_bootstrap_locks(repository: Path) -> list[str]:
    admitted = _admit_locks(repository)
    _admit_recipe(repository, admitted)
    return []


def _validate_archive(repository: Path, archive: Path, result: dict[str, object], digest: str) -> None:
    source = result.get("source") if isinstance(result, dict) else None
    if (not isinstance(source, str) or result.get("cache") not in ("HIT", "MISS")
            or (source not in SOURCES and not (result["cache"] == "HIT"
                and source == "CONTENT_ADDRESSED_CACHE; original source NOT_EXECUTED"))
            or result.get("cache_key") != "fuseki-sha512-" + digest or result.get("verified_sha512") != digest
            or archive != repository / ".ocor/cache/fuseki/sha512" / digest / "apache-jena-fuseki.tar.gz"
            or archive.is_symlink() or not archive.is_file()):
        raise _Rejected("invalid Fuseki acquisition result")
    json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8")


def _credentials(repository: Path, env_file: Path) -> dict[str, str]:
    if env_file != repository / ".ocor/bootstrap.env" or env_file.stat().st_mode & 0o077:
        raise _Rejected("invalid CI credential file")
    entries: dict[str, str] = {}
    for line in _regular(env_file).decode("utf-8").splitlines():
        key, _, value = line.partition("=")
        if key in entries or not key or not value:
            raise _Rejected("invalid CI credential entry")
        entries[key] = value
    if (set(entries) != {*GENERATED_SECRET_KEYS, "OCOR_SPIRE_BOOTSTRAP_DIR", "OCOR_SPIRE_JOIN_TOKEN"}
            or entries["OCOR_SPIRE_BOOTSTRAP_DIR"] != str(repository / ".ocor/spire")):
        raise _Rejected("invalid CI credential set")
    return entries


def prepare_ca(repository: Path, env_file: Path) -> None:
    directory = Path(_credentials(repository, env_file)["OCOR_SPIRE_BOOTSTRAP_DIR"])
    paths = [directory / "ca.key", directory / "ca.crt", directory]
    if any(path.is_symlink() for path in paths) or not all(path.exists() for path in paths):
        raise BootstrapError("invalid CI CA paths")
    # SPIRE's pinned image runs as 1000:1000. Hosted runners can have a different UID.
    # Restrict chown to the generated CA, leaving the runner-owned env file 0600.
    for path in paths:
        if (path.stat().st_uid, path.stat().st_gid) != (1000, 1000):
            _provision_execute(repository, ["sudo", "-n", "chown", "1000:1000", str(path)], "CA ownership", 10)
    # Modes were set before chown by write_secret_file; changing them after chown
    # would require an unnecessary second privileged operation on hosted runners.


def ci_resources(repository: Path) -> Path:
    """Constrain Fuseki's default 4 GiB heap within its unchanged 2 GiB cgroup."""
    profile = repository / ".ocor/ci-resources.yaml"
    if profile.is_symlink():
        raise BootstrapError("CI resource profile must not be a symlink")
    fuseki = {
        "environment": {"JVM_ARGS": "-Xms128m -Xmx1G"},
        "image": CI_FUSEKI_IMAGE,
    }
    if profile.exists() and (not profile.is_file() or profile.stat().st_nlink != 1):
        raise _Rejected("invalid CI resource profile")
    content = json.dumps({"services": {"fuseki": fuseki}}, indent=2, sort_keys=True) + "\n"
    profile.write_text(content, encoding="utf-8")
    if _regular(profile) != content.encode("utf-8"):
        raise _Rejected("CI resource profile mismatch")
    return profile


def running_jvm_args(processes: str) -> list[str]:
    rows = [line.split() for line in processes.splitlines() if line.split()]
    commands = [row[1:] if row[0].isdigit() else row for row in rows]
    jvms = [argv for argv in commands if argv and Path(argv[0]).name == "java"]
    if len(jvms) != 1:
        raise BootstrapError("Fuseki Java process is absent or ambiguous")
    argv = jvms[0]
    heap_args = [arg for arg in argv if arg.startswith(("-Xms", "-Xmx"))]
    if heap_args != ["-Xms128m", "-Xmx1G"] or any(arg.startswith(("-XX:MaxHeapSize", "-XX:InitialHeapSize", "-XX:MaxRAM")) for arg in argv):
        raise BootstrapError("Fuseki running JVM did not consume the CI heap bounds")
    return argv


def provision(repository: Path, timeout: int) -> dict[str, object]:
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise _Rejected("invalid provisioning timeout")
    try:
        return _provision(repository, timeout)
    except _Rejected:
        raise
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, subprocess.SubprocessError) as exc:
        # External exceptions can embed argv, response bodies and credentials.
        raise BootstrapError(f"provisioning operation failed ({type(exc).__name__})") from None


def _provision(repository: Path, timeout: int) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    def budget() -> int:
        seconds = int(deadline - time.monotonic())
        if seconds < 1:
            raise _Rejected("total provisioning budget exhausted")
        return seconds

    def bounded_retry(command: list[str], *, operation_timeout: int, attempts: int = 5) -> subprocess.CompletedProcess[str]:
        for attempt in range(attempts):
            result = _provision_result(repository, command, min(operation_timeout, budget()))
            if result.returncode == 0:
                return result
            if attempt + 1 < attempts:
                time.sleep(min(2 ** attempt, budget()))
        return result

    budget()
    admitted = _admit_locks(repository)
    services, fuseki, server_image, recipe = _admit_recipe(repository, admitted)
    _verify_admitted(repository, admitted)
    env_file = repository / ".ocor/bootstrap.env"
    if env_file.parent.is_symlink() or env_file.is_symlink() or env_file.exists():
        raise BootstrapError("CI provisioning requires a fresh worktree-local credential file")
    present = _provision_execute(repository, ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=ocor-bootstrap"], "single stack guard", min(30, budget()))
    if present.strip():
        raise BootstrapError("reset the existing ocor-bootstrap stack before CI provisioning")
    _verify_admitted(repository, admitted)
    for service in services:
        if "image" in service:
            result = bounded_retry(["docker", "pull", service["image"]], operation_timeout=timeout)
            if result.returncode:
                raise BootstrapError(f"pinned pull failed: {service['id']}")
    archive, acquisition = acquire(repository, timeout=budget())
    _verify_admitted(repository, admitted)
    _validate_archive(repository, archive, acquisition, fuseki["source_sha512"])
    with build_context(repository, archive) as context:
        if (not isinstance(context, Path) or context.parent != repository / ".ocor"
                or context.is_symlink() or _regular(context / "Dockerfile") != recipe):
            raise _Rejected("invalid Fuseki build context")
        execute_logged(repository, ["docker", "build", "--progress=plain", "--pull", "-t", CI_FUSEKI_IMAGE, str(context)], "Fuseki recipe build", budget(), "ci_fuseki_build.log")
    image_id = _provision_execute(repository, ["docker", "image", "inspect", CI_FUSEKI_IMAGE, "--format", "{{.Id}}"], "Fuseki identity capture", min(30, budget())).strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise _Rejected("invalid Fuseki image identity")
    ca = repository / ".ocor/spire"
    if ca.is_symlink() or any((ca / name).is_symlink() for name in ("ca.key", "ca.crt")):
        raise _Rejected("invalid SPIRE CA location")
    env_file = write_secret_file(repository)
    entries = _credentials(repository, env_file)
    if ca.is_symlink() or not all(_regular(ca / name) for name in ("ca.key", "ca.crt")):
        raise _Rejected("invalid generated CA")
    ca.chmod(0o700)
    (ca / "ca.key").chmod(0o600)
    (ca / "ca.crt").chmod(0o600)
    prepare_ca(repository, env_file)
    resources = ci_resources(repository)
    compose = ["docker", "compose", "-p", "ocor-bootstrap", "--env-file", str(env_file), "-f", "deploy/bootstrap/compose.yaml", "-f", str(resources)]
    user = _provision_execute(repository, ["docker", "image", "inspect", server_image, "--format", "{{.Config.User}}"], "SPIRE image UID", min(30, budget())).strip()
    if user != "1000:1000":
        raise BootstrapError("unexpected pinned SPIRE image UID")
    _provision_execute(repository, compose + ["up", "--detach", "--wait", "--wait-timeout", str(budget()), "spire-server"], "SPIRE server", budget())
    token = _provision_execute(repository, compose + ["exec", "-T", "spire-server", "/opt/spire/bin/spire-server", "token", "generate", "-socketPath", "/run/spire/sockets/server.sock"], "SPIRE token", min(30, budget()))
    tokens = [line.strip() for line in token.splitlines() if "Token:" in line]
    match = re.fullmatch(r"Token:[ \t]*([A-Za-z0-9._/-]+)", tokens[0]) if len(tokens) == 1 else None
    if not match:
        raise _Rejected("SPIRE token output invalid")
    entries["OCOR_SPIRE_JOIN_TOKEN"] = match[1]
    replace_env(env_file, "OCOR_SPIRE_JOIN_TOKEN", match[1])
    if _credentials(repository, env_file) != entries:
        raise _Rejected("SPIRE credential update failed")
    _provision_execute(repository, compose + ["up", "--detach", "--wait", "--wait-timeout", str(budget()), "--no-build"], "complete stack", budget())
    # The pinned image contains a JRE, not jcmd, and PID 1 is Docker's init.
    # Bind the actual Java process to a flag probe in that same runtime.
    processes = _provision_execute(repository, ["docker", "top", "ocor-bootstrap-fuseki-1", "-eo", "pid,args"], "Fuseki running JVM arguments", min(30, budget()))
    running_jvm_args(processes)
    flags = _provision_execute(repository, ["docker", "exec", "ocor-bootstrap-fuseki-1", "java", "-Xms128m", "-Xmx1G", "-XX:+PrintFlagsFinal", "-version"], "Fuseki JVM heap flag probe", min(30, budget()))
    heap = [line for line in flags.splitlines() if re.search(r"\bMaxHeapSize\b", line)]
    if len(heap) != 1 or not re.fullmatch(
            r"\s*(?:size_t\s+)?MaxHeapSize\s*=\s*1073741824(?:\s+\{[^{}]*\})*\s*", heap[0]):
        raise BootstrapError("Fuseki heap is not bounded to 1 GiB inside its 2 GiB cgroup")
    agent = ["docker", "exec", "ocor-bootstrap-spire-agent-1", "/opt/spire/bin/spire-agent"]
    ready = bounded_retry(agent + ["healthcheck", "-socketPath", "/run/spire/sockets/agent.sock"], operation_timeout=10)
    if ready.returncode:
        raise BootstrapError("SPIRE agent did not become healthy")
    server = ["docker", "exec", "ocor-bootstrap-spire-server-1", "/opt/spire/bin/spire-server"]
    parent = _agent_parent(_provision_execute(repository, server + ["agent", "list", "-socketPath", "/run/spire/sockets/server.sock", "-output", "json"], "SPIRE attested agent", min(30, budget())))
    _provision_execute(repository, server + ["entry", "create", "-socketPath", "/run/spire/sockets/server.sock", "-parentID", parent, "-spiffeID", "spiffe://ocor.test/ocor/control-plane", "-selector", "unix:uid:0"], "control-plane workload entry", min(30, budget()))
    material = bounded_retry(agent + ["api", "fetch", "x509", "-socketPath", "/run/spire/sockets/agent.sock", "-output", "json"], operation_timeout=15)
    if material.returncode:
        raise _Rejected("SPIRE workload fetch failed")
    _validate_svids(material.stdout)
    print(json.dumps({"operation": "control-plane SVID", "exit_code": 0}), flush=True)
    for script, fixtures in (("deploy/bootstrap/init/initialize_services.py", False),
                             ("deploy/bootstrap/fixtures/load_fixtures.py", True)):
        response = _provision_execute(repository, [sys.executable, script, "--env-file", str(env_file)], script, budget())
        _setup_report(response, fixtures=fixtures)
    health = _typed_report(_provision_execute(repository, [
        sys.executable, "scripts/verify_external_services.py", "--execute", "--typed",
        "--expected-fuseki-image", CI_FUSEKI_IMAGE,
    ], "typed service health", budget()))
    elapsed = timeout - (deadline - time.monotonic())
    if not math.isfinite(elapsed) or elapsed < 0:
        raise _Rejected("invalid provisioning duration")
    return {"status": "PASS", "fuseki_built_image_id": image_id, "fuseki_lock_image_id": fuseki["output_sha256"], "fuseki_max_heap_bytes": 1073741824, "services": health, "fuseki_archive": acquisition, "provisioning_seconds": round(elapsed, 3)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--teardown", action="store_true", help="remove this disposable CI stack or verify its absence")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 600:
        parser.error("timeout must be between 1 and 600 seconds")
    try:
        repository = root()
    except (BootstrapError, OSError, ValueError, subprocess.SubprocessError):
        print(json.dumps({"status": "FAIL", "error": "invalid bootstrap repository"}))
        return 1
    if args.teardown:
        if not args.execute:
            print(json.dumps({"mode": "CHECK_ONLY", "operation": "teardown", "status": "PASS"}))
            return 0
        try:
            print(json.dumps(teardown(repository), indent=2, sort_keys=True))
            return 0
        except (BootstrapError, OSError, ValueError, subprocess.SubprocessError) as exc:
            print(json.dumps({"status": "FAIL", "operation": "teardown", "error": str(exc)}))
            return 1
    if not args.execute:
        try:
            errors = _check_bootstrap_locks(repository)
        except (BootstrapError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
                OverflowError, RecursionError, subprocess.SubprocessError) as exc:
            message = str(exc) if isinstance(exc, _Rejected) else "invalid bootstrap locks"
            print(json.dumps({"mode": "CHECK_ONLY", "status": "FAIL", "errors": [message]}))
            return 1
        print(json.dumps({"mode": "CHECK_ONLY", "status": "FAIL" if errors else "PASS", "errors": errors}))
        return int(bool(errors))
    try:
        print(json.dumps(provision(repository, args.timeout), indent=2, sort_keys=True))
        return 0
    except _LockRejected as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}))
        return 1
    except (BootstrapError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}))
        try:
            collect_stack_diagnostics(repository, repository / "reports/tests/ci_bootstrap_diagnostics.log")
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, AttributeError,
                OverflowError, subprocess.SubprocessError):
            print("bootstrap diagnostics unavailable", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
