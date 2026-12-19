"""Register the OCOR control plane on the disposable ocor-bootstrap SPIRE stack.

Run once on a fresh development stack. The CI bootstrap already creates this
entry. A failed fetch does not undo creation: tear down before a new run.
"""

from __future__ import annotations

from typing import Any

import argparse
import json
import math
import subprocess
import sys
import time

def _reject_non_finite(token: str) -> Any:
    """Reject NaN and Infinity in JSON input: they are not JSON numbers."""
    raise ValueError(f"non-finite JSON number: {token}")


def _finite_float(token: str) -> float:
    """Reject a JSON number that overflows to infinity, such as 1e999."""
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite JSON number: {token}")
    return value


def _reject_surrogates(value: Any) -> None:
    """Reject isolated UTF-16 surrogates produced by JSON escape sequences."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
                    raise ValueError("isolated surrogate in JSON string")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise ValueError("isolated surrogate in JSON string")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def _loads(text: str | bytes, **options: Any) -> Any:
    value = json.loads(
        text, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


def _load(stream: Any, **options: Any) -> Any:
    value = json.load(
        stream, parse_constant=_reject_non_finite, parse_float=_finite_float, **options
    )
    _reject_surrogates(value)
    return value


SERVER = [
    "docker",
    "exec",
    "ocor-bootstrap-spire-server-1",
    "/opt/spire/bin/spire-server",
]
SOCKET = ["-socketPath", "/run/spire/sockets/server.sock"]
FETCH = [
    "docker",
    "exec",
    "ocor-bootstrap-spire-agent-1",
    "/opt/spire/bin/spire-agent",
    "api",
    "fetch",
    "x509",
    "-socketPath",
    "/run/spire/sockets/agent.sock",
    "-output",
    "json",
]
WORKLOAD = "spiffe://ocor.test/ocor/control-plane"
SELECTOR = "unix:uid:0"
DELAYS = (1, 2, 4, 8)


def server(*args: str) -> str:
    result = subprocess.run(
        SERVER + list(args), capture_output=True, text=True, timeout=30
    )
    result.check_returncode()
    return result.stdout


def attested_parent(wait: bool) -> str:
    delays = DELAYS if wait else ()
    for attempt in range(len(delays) + 1):
        agents = _loads(server("agent", "list", *SOCKET, "-output", "json"))[
            "agents"
        ]
        if not isinstance(agents, list):
            raise ValueError("invalid agent list")
        if len(agents) == 1 and agents[0]["id"]["trust_domain"] == "ocor.test":
            path = agents[0]["id"]["path"]
            if not isinstance(path, str) or not path.startswith("/"):
                raise ValueError("invalid agent path")
            return "spiffe://ocor.test" + path
        if attempt < len(delays):
            time.sleep(delays[attempt])
    raise ValueError("expected exactly one attested agent in ocor.test")


def fetch_workload() -> None:
    for attempt in range(len(DELAYS) + 1):
        result = subprocess.run(FETCH, capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            svids = _loads(result.stdout).get("svids", [])
            if not isinstance(svids, list):
                raise ValueError("invalid SVID list")
            if any(item.get("spiffe_id") == WORKLOAD for item in svids):
                return
        if attempt < len(DELAYS):
            time.sleep(DELAYS[attempt])
    raise ValueError("control-plane SVID unavailable")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--execute", action="store_true", required=True)
    parser.add_argument(
        "--profile",
        choices=("once", "wait"),
        required=True,
        help="check the attested agent once or up to five times",
    )
    args = parser.parse_args()
    stage = "agent-list"
    try:
        parent = attested_parent(args.profile == "wait")
        stage = "entry-create"
        server(
            "entry",
            "create",
            *SOCKET,
            "-parentID",
            parent,
            "-spiffeID",
            WORKLOAD,
            "-selector",
            SELECTOR,
        )
        stage = "fetch-x509"
        fetch_workload()
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ) as error:
        # Never forward Docker output or exception text: the payload can contain a key.
        print(
            json.dumps(
                {"status": "ERROR", "stage": stage, "error": type(error).__name__}
            ),
            file=sys.stderr,
        )
        return 1
    print(
        json.dumps(
            {
                "status": "PASS",
                "parent": parent,
                "spiffe_id": WORKLOAD,
                "selector": SELECTOR,
                "svid_fetched": True,
                "private_material": "NOT_LOGGED",
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
