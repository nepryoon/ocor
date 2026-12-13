"""Contract checks for the shared Helm and Compose OpenBao initialiser."""

from __future__ import annotations

import http.client
import importlib.util
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import types
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Lock
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def ops_agent(tmp_path_factory: pytest.TempPathFactory) -> types.ModuleType:
    profile = ROOT / "deploy/helm/ocor-poc/compose.profiles.yaml"
    source = yaml.safe_load(profile.read_text(encoding="utf-8"))["configs"]["ocor-ops-agent"]["content"]
    module_path = tmp_path_factory.mktemp("rem0071") / "ocor_ops_agent.py"
    module_path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("_rem0071_ops_agent", module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module.__name__] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        del sys.modules[module.__name__]


def _docker(*args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ("docker", *args), env=env, capture_output=True, timeout=30, check=False,
    )
    if result.returncode:
        # Keep invocation arguments and backend output out of failures.
        pytest.fail(f"disposable OpenBao: docker {args[0]} returned {result.returncode}")
    return result.stdout.decode("utf-8").strip()


@pytest.fixture(scope="module")
def openbao() -> tuple[str, str]:
    lock = json.loads((ROOT / "infra/services.lock.json").read_text(encoding="utf-8"))
    image = next(service["image"] for service in lock["services"] if service["id"] == "openbao")
    name = f"ocor-rem0071-{secrets.token_hex(8)}"
    token = secrets.token_urlsafe(32)
    _docker("image", "inspect", image)
    try:
        _docker(
            "run", "--detach", "--pull=never", "--name", name,
            "--label", "org.ocor.test=rem0071", "--publish", "127.0.0.1::8200",
            "--env", "BAO_DEV_ROOT_TOKEN_ID", image, "server", "-dev",
            "-dev-listen-address=0.0.0.0:8200",
            env={**os.environ, "BAO_DEV_ROOT_TOKEN_ID": token},
        )
        address = f"http://{_docker('port', name, '8200/tcp')}"
        deadline = time.monotonic() + 30
        while True:
            try:
                with urllib.request.urlopen(f"{address}/v1/sys/health", timeout=1) as response:
                    assert response.status == 200
                break
            except OSError:
                if time.monotonic() >= deadline:
                    pytest.fail("disposable OpenBao did not become ready")
                time.sleep(0.1)
        yield address, token
    finally:
        if name in _docker("ps", "-a", "--filter", f"name=^{name}$", "--format", "{{.Names}}").splitlines():
            _docker("rm", "--force", "--volumes", name)
        assert not _docker("ps", "-a", "--filter", f"name=^{name}$", "--format", "{{.Names}}")


def test_concurrent_initialisers_confirm_real_mount_and_keys(
    ops_agent: types.ModuleType, openbao: tuple[str, str],
) -> None:
    """For the mount race, the real stack is mandatory."""
    initial_reads = Barrier(2, timeout=10)
    calls_lock = Lock()
    mount_attempts: list[int] = []

    class ConcurrentTransit(ops_agent.Transit):
        first_mount_read = True

        def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
            if (method, path) == ("GET", "sys/mounts") and self.first_mount_read:
                self.first_mount_read = False
                reply = super().call(method, path, body)
                assert f"{self.mount}/" not in reply.get("data", reply)
                initial_reads.wait()
                return reply
            if (method, path) != ("POST", f"sys/mounts/{self.mount}"):
                return super().call(method, path, body)
            try:
                reply = super().call(method, path, body)
            except OSError as error:
                with calls_lock:
                    mount_attempts.append(getattr(error, "errno", None) or int(str(error).rsplit(" ", 1)[-1]))
                raise
            with calls_lock:
                mount_attempts.append(204)
            return reply

    def init_and_use(payload: bytes) -> tuple[bytes, bool]:
        transit = ConcurrentTransit(*openbao, "race")
        transit.ensure_keys("enc", "sign")
        chunks = transit.encrypt("enc", payload)
        signature = transit.sign("sign", payload)
        return transit.decrypt("enc", chunks), transit.verify("sign", payload, signature)

    payloads = (b"manual backup", b"scheduled backup")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(init_and_use, payloads))
    assert sorted(mount_attempts) == [204, 400]
    assert results == [(payload, True) for payload in payloads]


@pytest.mark.parametrize("key", ("enc", "sign"))
def test_incompatible_existing_key_fails_closed(
    ops_agent: types.ModuleType, openbao: tuple[str, str], key: str,
) -> None:
    """For existing key metadata, the real stack is mandatory."""
    mount = f"wrong-{key}"
    transit = ops_agent.Transit(*openbao, mount)
    transit.call("POST", f"sys/mounts/{mount}", {"type": "transit"})
    transit.call("POST", f"{mount}/keys/{key}", {"type": "ecdsa-p256"})
    with pytest.raises(OSError, match="OpenBao Transit key metadata mismatch"):
        transit.ensure_keys("enc", "sign")
    assert transit.call("GET", f"{mount}/keys/{key}")["data"]["type"] == "ecdsa-p256"


def test_existing_non_transit_mount_is_rejected_before_key_creation(
    ops_agent: types.ModuleType, openbao: tuple[str, str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    """For an incompatible engine, the real stack is mandatory."""
    transit = ops_agent.Transit(*openbao, "wrong-engine")
    transit.call("POST", "sys/mounts/wrong-engine", {"type": "kv"})
    calls: list[tuple[str, str]] = []
    actual = transit.call

    def observe(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        calls.append((method, path))
        return actual(method, path, body)

    monkeypatch.setattr(transit, "call", observe)
    with pytest.raises(OSError, match="OpenBao Transit mount type mismatch"):
        transit.ensure_keys("enc", "sign")
    assert calls == [("GET", "sys/mounts")]


def test_http_400_with_mount_still_absent_is_rejected(
    ops_agent: types.ModuleType, openbao: tuple[str, str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    """For the negative mount reread, the real stack is mandatory."""
    transit = ops_agent.Transit(*openbao, "still-absent")
    actual = transit.call

    def invalid_mount_type(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        if (method, path) == ("POST", "sys/mounts/still-absent"):
            body = {"type": "invalid-rem0071-engine"}
        return actual(method, path, body)

    monkeypatch.setattr(transit, "call", invalid_mount_type)
    with pytest.raises(OSError, match="OpenBao Transit mount is absent"):
        transit.ensure_keys("enc", "sign")
    mounts = actual("GET", "sys/mounts")
    assert "still-absent/" not in mounts.get("data", mounts)


def test_denied_mount_read_is_fatal(ops_agent: types.ModuleType, openbao: tuple[str, str]) -> None:
    """For an access denial, the real stack is mandatory."""
    address, _token = openbao
    transit = ops_agent.Transit(address, secrets.token_urlsafe(32), "access-denied")
    with pytest.raises(OSError, match="openbao GET sys -> 403"):
        transit.ensure_keys("enc", "sign")


def test_unavailable_openbao_is_fatal(ops_agent: types.ModuleType) -> None:
    with socket.socket() as stopped_listener:
        stopped_listener.bind(("127.0.0.1", 0))
        port = stopped_listener.getsockname()[1]
        transit = ops_agent.Transit(f"http://127.0.0.1:{port}", "unused", "unavailable")
        with pytest.raises(OSError):
            transit.ensure_keys("enc", "sign")


@pytest.mark.parametrize(
    "error",
    [http.client.BadStatusLine("backend response"), http.client.LineTooLong("backend header")],
)
def test_invalid_openbao_http_response_reports_typed_error(
    ops_agent: types.ModuleType, monkeypatch: pytest.MonkeyPatch, error: http.client.HTTPException,
) -> None:
    def reject_response(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(ops_agent.urllib.request, "urlopen", reject_response)
    transit = ops_agent.Transit("http://127.0.0.1:0", "unused", "malformed")
    with pytest.raises(OSError, match="^OpenBao HTTP response is invalid$"):
        transit.ensure_keys("enc", "sign")


def test_truncated_openbao_http_response_reports_typed_error_and_closes_response(
    ops_agent: types.ModuleType, monkeypatch: pytest.MonkeyPatch,
) -> None:
    class TruncatedResponse(io.BytesIO):
        def read(self, size: int = -1) -> bytes:
            raise http.client.IncompleteRead(b"partial body", 1)

    response = TruncatedResponse()
    monkeypatch.setattr(ops_agent.urllib.request, "urlopen", lambda *args, **kwargs: response)
    transit = ops_agent.Transit("http://127.0.0.1:0", "unused", "truncated")
    with pytest.raises(OSError, match="^OpenBao HTTP response is invalid$"):
        transit.ensure_keys("enc", "sign")
    assert response.closed


@pytest.mark.parametrize(
    "raw",
    (
        b"\xff", b"{", b"null", b"[]", b'{"value":NaN}', b'{"value":Infinity}',
        b'{"value":-Infinity}', b'{"value":1e999}', rb'{"data":{"k":"\ud800"}}',
        rb'{"data":{"\udfff":0}}',
        pytest.param(b'{"data":' + b"[" * 10_000 + b"0" + b"]" * 10_000 + b"}", id="json-nesting"),
    ),
)
def test_malformed_openbao_response_is_a_typed_error(
    ops_agent: types.ModuleType, monkeypatch: pytest.MonkeyPatch, raw: bytes,
) -> None:
    monkeypatch.setattr(ops_agent.urllib.request, "urlopen", lambda *args, **kwargs: io.BytesIO(raw))
    transit = ops_agent.Transit("http://127.0.0.1:0", "unused", "malformed")
    with pytest.raises(OSError, match="OpenBao response is not a JSON object"):
        transit.ensure_keys("enc", "sign")


def test_valid_utf8_and_surrogate_pair_are_accepted(
    ops_agent: types.ModuleType, monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = rb'{"value":"\ud83d\ude00"}'
    monkeypatch.setattr(ops_agent.urllib.request, "urlopen", lambda *args, **kwargs: io.BytesIO(raw))
    transit = ops_agent.Transit("http://127.0.0.1:0", "unused", "well-formed")
    assert transit.call("GET", "sys/mounts") == {"value": "😀"}


def test_existing_compatible_keys_are_unchanged(
    ops_agent: types.ModuleType, openbao: tuple[str, str],
) -> None:
    """For idempotent key initialisation, the real stack is mandatory."""
    mount = "existing-compatible"
    transit = ops_agent.Transit(*openbao, mount)
    transit.ensure_keys("enc", "sign")
    keys = [transit.call("GET", f"{mount}/keys/{key}")["data"] for key in ("enc", "sign")]
    transit.ensure_keys("enc", "sign")
    assert [transit.call("GET", f"{mount}/keys/{key}")["data"] for key in ("enc", "sign")] == keys
