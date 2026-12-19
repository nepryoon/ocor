"""Deposit a file into the unit artefact directory under one versioned procedure.

One command scans the source bytes for the forbidden classes, redacts every
match, writes the deposited file, and appends to the index the artefact entry
and the redaction registry. Values are never written: the registry records the
class, the positions and the count, and an agent SPIFFE identifier is replaced
by a stable placeholder whose map holds only the SHA-256 of the value.

The scan classes are the ones of DEPOSITI-REDATTI (2026-12-17): home directory
prefix, private key headers, known token formats, assignments to sensitive
names, non-noreply e-mail addresses, private IPv4 addresses, the workstation
hostname and, per REM-0075-REDESIGN (2026-12-18) option B1, agent SPIFFE
identifiers that embed a join token.

Read only outside the destination: the tool blob at the execution commit is
read from Git to record its fingerprint.
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import math
import os
import re
import socket
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TOOL = "scripts/evidence_tools/deposit.py"
COMMIT = re.compile(r"[0-9a-f]{40}", re.ASCII)
DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)
PLACEHOLDER = "SPIFFE-AGENT-{}"
CLASSES = (
    "credential_assignment",
    "email",
    "home_path",
    "hostname",
    "private_ipv4",
    "private_key_header",
    "spiffe_agent",
    "token",
)


class DepositError(Exception):
    """The deposit cannot proceed: a typed refusal, never a traceback."""


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise DepositError(f"{name} is not a non-empty string")
    return value


def _digest(value: Any, name: str) -> str:
    text = _text(value, name)
    if not DIGEST.fullmatch(text):
        raise DepositError(f"{name} is not a lowercase SHA-256 digest")
    return text


def decode(data: bytes) -> str:
    """Decode strictly as UTF-8: unreadable bytes are a typed error."""
    if not isinstance(data, bytes):
        raise DepositError("input is not bytes")
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise DepositError(f"input is not valid UTF-8: {error.reason}") from error


def _noreply(email: str) -> bool:
    local, _, domain = email.lower().partition("@")
    return local == "noreply" or domain == "users.noreply.github.com"


def _private_ipv4(value: str) -> bool:
    try:
        address = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:
        return False
    return address.is_private and not address.is_loopback and not address.is_unspecified


@dataclass(frozen=True)
class Occurrence:
    """One match of a forbidden class, with the replacement to write."""

    start: int
    end: int
    kind: str
    replacement: str


def _patterns(hostname: str) -> list[tuple[str, re.Pattern[str]]]:
    return [
        (
            "private_key_header",
            re.compile(
                r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?"
                r"-----END [A-Z0-9 ]*PRIVATE KEY-----",
                re.DOTALL,
            ),
        ),
        (
            "private_key_header",
            re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
        ),
        (
            "token",
            re.compile(
                r"AKIA[0-9A-Z]{16}"
                r"|gh[pousr]_[A-Za-z0-9]{36,}"
                r"|xox[baprs]-[A-Za-z0-9-]{10,}"
                r"|sk-[A-Za-z0-9]{20,}"
                r"|(?i:Bearer)\s+[A-Za-z0-9._~+/=-]{8,}"
                r"|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"
            ),
        ),
        (
            "credential_assignment",
            re.compile(
                r"\b([A-Z0-9_]+)\b([\"']?)(\s*[:=]\s*)([\"']?)([^\s\"'#,;]{8,})",
                re.IGNORECASE,
            ),
        ),
        ("spiffe_agent", re.compile(r"spiffe://[^\s\"'<>\\]+")),
        (
            "email",
            re.compile(r"(?<![\w.!#$%&'*+?^~{|}\x60-])[\w.!#$%&'*+?^~{|}\x60-]+@[\w-]+(?:\.[\w-]+)+"),
        ),
        ("home_path", re.compile(r"/home/[\w.-]+")),
        (
            "hostname",
            re.compile(r"(?<![\w.-])" + re.escape(hostname) + r"(?![\w.-])", re.IGNORECASE),
        ),
        (
            "private_ipv4",
            re.compile(r"(?<![\d.])(?:10|127|172|192|169)(?:\.\d{1,3}){3}(?![\d.])"),
        ),
    ]


def _sensitive(name: str) -> bool:
    """A name is sensitive when it is, or contains, a credential word.

    ``KEY`` counts as a whole underscore-delimited component, so ``API_KEY`` and
    ``SERVICE_KEY`` are sensitive while ``sort_keys`` and ``MONKEY`` are not.
    """
    upper = name.upper()
    if any(word in upper for word in ("TOKEN", "SECRET", "PASSWORD", "PASSWD", "APIKEY")):
        return True
    return "KEY" in upper.split("_")


def _candidate(kind: str, match: re.Match[str], text: str) -> Occurrence | None:
    value = match.group()
    if kind == "email" and _noreply(value):
        return None
    if kind == "private_ipv4" and not _private_ipv4(value):
        return None
    if kind == "spiffe_agent" and "/agent/" not in value:
        return None
    if kind == "credential_assignment":
        name, closing, separator, opening, value = match.group(1, 2, 3, 4, 5)
        if not _sensitive(name) or value == "[redacted-credential]":
            return None
        return Occurrence(
            match.start(),
            match.end(),
            kind,
            f"{name}{closing}{separator}{opening}[redacted-credential]",
        )
    replacements = {
        "email": "[redacted-email]",
        "home_path": "~",
        "hostname": "[redacted-hostname]",
        "private_ipv4": "[redacted-ipv4]",
        "private_key_header": "[redacted-private-key]",
        "token": "[redacted-token]",
    }
    if kind == "spiffe_agent":
        return Occurrence(match.start(), match.end(), kind, "")
    return Occurrence(match.start(), match.end(), kind, replacements[kind])


def occurrences(text: str, *, hostname: str) -> list[Occurrence]:
    """Every non-overlapping forbidden occurrence, in text order.

    Earlier classes win an overlap: a private key header before the token inside
    it, a token before the credential assignment that contains it.
    """
    patterns = _patterns(hostname)
    priority = {kind: order for order, (kind, _) in enumerate(patterns)}
    found: list[Occurrence] = []
    for kind, pattern in patterns:
        position = 0
        while True:
            match = pattern.search(text, position)
            if match is None:
                break
            candidate = _candidate(kind, match, text)
            if candidate is None:
                # A rejected match must not swallow a later occurrence: advance
                # one character, so a non-sensitive prefix cannot hide a
                # sensitive assignment that starts inside it.
                position = match.start() + 1
                continue
            found.append(candidate)
            position = match.end()
    found.sort(key=lambda item: (item.start, priority[item.kind], -(item.end - item.start)))
    kept: list[Occurrence] = []
    end = -1
    for item in found:
        if item.start >= end:
            kept.append(item)
            end = item.end
    return kept


@dataclass(frozen=True)
class Scan:
    """The redacted text with its counts, positions and SPIFFE placeholder map."""

    text: str
    counts: dict[str, int]
    registry: list[dict[str, Any]]
    spiffe: dict[str, str]


def scan(
    text: str,
    *,
    hostname: str,
    file: str,
    known_spiffe: dict[str, str] | None = None,
) -> Scan:
    """Redact every forbidden class and describe the substitutions."""
    if not isinstance(text, str) or not isinstance(hostname, str) or not hostname:
        raise DepositError("scan needs text and a non-empty hostname")
    if not isinstance(file, str) or not file:
        raise DepositError("scan needs a file name")
    mapping = dict(known_spiffe or {})
    for known_placeholder, known_digest in mapping.items():
        if not re.fullmatch(r"SPIFFE-AGENT-[0-9]+", known_placeholder):
            raise DepositError(f"unknown SPIFFE placeholder: {known_placeholder!r}")
        _digest(known_digest, "SPIFFE placeholder digest")
    by_digest = {digest: placeholder for placeholder, digest in mapping.items()}
    suffixes = [int(placeholder.rsplit("-", 1)[1]) for placeholder in mapping]
    next_suffix = max(suffixes, default=0) + 1
    counts: dict[str, int] = {}
    positions: dict[str, list[str]] = {}
    pieces: list[str] = []
    cursor = 0
    for item in occurrences(text, hostname=hostname):
        line = text.count("\n", 0, item.start) + 1
        replacement = item.replacement
        if item.kind == "spiffe_agent":
            value = text[item.start : item.end]
            digest = hashlib.sha256(value.encode()).hexdigest()
            placeholder = by_digest.get(digest)
            if placeholder is None:
                placeholder = PLACEHOLDER.format(next_suffix)
                next_suffix += 1
                mapping[placeholder] = digest
                by_digest[digest] = placeholder
            replacement = placeholder
        counts[item.kind] = counts.get(item.kind, 0) + 1
        positions.setdefault(item.kind, []).append(f"line:{line}")
        pieces.append(text[cursor : item.start])
        pieces.append(replacement)
        cursor = item.end
    pieces.append(text[cursor:])
    registry = [
        {"class": kind, "count": counts[kind], "file": file, "positions": positions[kind]}
        for kind in sorted(counts)
    ]
    return Scan("".join(pieces), counts, registry, dict(sorted(mapping.items())))


def _reject_constant(token: str) -> Any:
    """Reject NaN and Infinity: they are not JSON numbers."""
    raise DepositError(f"index has a non-finite number: {token}")


def _finite_float(token: str) -> float:
    """Reject a JSON number that overflows to infinity, such as 1e999."""
    value = float(token)
    if not math.isfinite(value):
        raise DepositError(f"index has a non-finite number: {token}")
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject a duplicate key instead of silently keeping the last value."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DepositError(f"index has a duplicate key: {key!r}")
        result[key] = value
    return result


def _reject_surrogates(value: Any) -> None:
    """Reject isolated UTF-16 surrogates that JSON escapes can produce."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
                    raise DepositError("index has an isolated surrogate")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise DepositError("index has an isolated surrogate")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def _load_index(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """The index container and its three sections.

    The container is either a standalone index or a unit record: when it has a
    ``provenance_index`` object the sections live there and the rest of the
    record is preserved, byte for byte in value.
    """
    if not path.exists():
        empty: dict[str, Any] = {
            "artefacts": [],
            "redactions": [],
            "spiffe_placeholders": {},
        }
        return empty, empty
    try:
        container = json.loads(
            decode(path.read_bytes()),
            parse_constant=_reject_constant,
            parse_float=_finite_float,
            object_pairs_hook=_unique_object,
        )
    except DepositError:
        raise
    except json.JSONDecodeError as error:
        raise DepositError(f"index is not valid JSON: {error.msg}") from error
    _reject_surrogates(container)
    if not isinstance(container, dict):
        raise DepositError("index is not a JSON object")
    nested = "provenance_index" in container
    if nested:
        index = container["provenance_index"]
        if not isinstance(index, dict):
            raise DepositError("provenance_index is not an object")
    else:
        index = container
    for key, kind in (
        ("artefacts", list),
        ("redactions", list),
        ("spiffe_placeholders", dict),
    ):
        if nested:
            index.setdefault(key, kind())
        if not isinstance(index.get(key), kind):
            raise DepositError(f"index {key} is not a {kind.__name__}")
    placeholders = index["spiffe_placeholders"]
    numbered: list[int] = []
    for placeholder, digest in placeholders.items():
        match = re.fullmatch(r"SPIFFE-AGENT-([0-9]+)", placeholder)
        if match is None:
            raise DepositError(f"index has an unknown SPIFFE placeholder: {placeholder!r}")
        _digest(digest, "index SPIFFE placeholder digest")
        numbered.append(int(match.group(1)))
    if numbered and sorted(numbered) != list(range(1, len(numbered) + 1)):
        raise DepositError("index SPIFFE placeholders are not numbered from 1 without gaps")
    for entry in index["artefacts"]:
        if not isinstance(entry, dict):
            raise DepositError("index artefact entry is not an object")
        _text(entry.get("repository_path"), "artefact repository_path")
        _digest(entry.get("deposited_sha256"), "artefact deposited_sha256")
    digests = container.get("artifact_digests")
    if digests is not None:
        if not isinstance(digests, dict):
            raise DepositError("record artifact_digests is not an object")
        for digest_path, digest in digests.items():
            _text(digest_path, "artifact_digests path")
            _digest(digest, "artifact_digests digest")
    for entry in index["redactions"]:
        validate_registry_entry(entry)
    return container, index


def validate_registry_entry(entry: Any) -> None:
    """A registry entry names a known class, a file, positions and a count."""
    if not isinstance(entry, dict) or set(entry) != {"class", "count", "file", "positions"}:
        raise DepositError("a redaction registry entry has unexpected keys")
    if entry["class"] not in CLASSES:
        raise DepositError(f"a redaction registry entry names a forbidden class: {entry['class']!r}")
    _text(entry["file"], "registry file")
    if type(entry["count"]) is not int or entry["count"] <= 0:
        raise DepositError("a redaction registry count is not a positive integer")
    positions = entry["positions"]
    if not isinstance(positions, list) or len(positions) != entry["count"]:
        raise DepositError("a redaction registry entry has no position per substitution")
    for position in positions:
        text = _text(position, "registry position")
        if not re.fullmatch(r"line:[0-9]+", text):
            raise DepositError(f"a registry position is malformed: {text!r}")
        if occurrences(text, hostname="x" * 8):
            raise DepositError("a registry position carries a forbidden value")


def _tool_sha256(commit: str) -> str:
    if not COMMIT.fullmatch(commit):
        raise DepositError("execution commit is not a full lowercase commit")
    try:
        blob = subprocess.run(
            ["git", "--no-replace-objects", "show", f"{commit}:{TOOL}"],
            capture_output=True,
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise DepositError(f"cannot read the tool at {commit}: {error}") from error
    if blob.returncode:
        raise DepositError(f"the tool is absent at {commit}")
    return hashlib.sha256(blob.stdout).hexdigest()


def _origin(path: Path, home: Path) -> str:
    text = str(path)
    prefix = str(home)
    if text == prefix or text.startswith(prefix + os.sep):
        return "~" + text[len(prefix) :]
    return text


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".deposit-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _canonical(data: object) -> bytes:
    return (
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode()


def deposit(
    *,
    source: Path,
    repository_path: str,
    index_path: Path,
    execution_commit: str,
    hostname: str,
    home: Path,
    originals: Path | None,
) -> dict[str, Any]:
    """Scan, redact, write and index one artefact; return the command result."""
    if not repository_path.startswith("reports/"):
        raise DepositError("the repository path is not under reports/")
    if Path(repository_path).is_absolute() or ".." in Path(repository_path).parts:
        raise DepositError("the repository path is not a relative repository path")
    if source.name != Path(repository_path).name:
        raise DepositError("the source name and the repository path name differ")
    if not source.is_file():
        raise DepositError(f"the source is missing: {source}")
    original = source.read_bytes()
    text = decode(original)
    container, index = _load_index(index_path)
    scan_result = scan(
        text,
        hostname=hostname,
        file=repository_path,
        known_spiffe=index["spiffe_placeholders"],
    )
    deposited = scan_result.text.encode()
    entry = {
        "deposited_sha256": hashlib.sha256(deposited).hexdigest(),
        "origin_path": _origin(source, home),
        "original_sha256": hashlib.sha256(original).hexdigest(),
        "redacted": bool(scan_result.counts),
        "redactions": scan_result.counts,
        "repository_path": repository_path,
        "scan": {
            "classes": list(CLASSES),
            "result": "PASS",
            "tool": TOOL,
            "tool_sha256": _tool_sha256(execution_commit),
        },
    }
    if entry["redacted"] != bool(scan_result.registry):
        raise DepositError("redacted is true without a registry entry")
    comparison = _originals(entry, original, deposited, originals)
    existing = [item for item in index["artefacts"] if item.get("repository_path") == repository_path]
    if existing:
        if existing[0].get("deposited_sha256") != entry["deposited_sha256"]:
            raise DepositError(f"the artefact is already deposited with other bytes: {repository_path}")
        if container is not index:
            digests = container.setdefault("artifact_digests", {})
            if not isinstance(digests, dict):
                raise DepositError("record artifact_digests is not an object")
            digests[repository_path] = entry["deposited_sha256"]
            _write(index_path, _canonical(container))
        return {"artefact": existing[0], "originals_comparison": comparison, "status": "PASS"}
    _write(Path(repository_path), deposited)
    index["artefacts"] = sorted(
        [*index["artefacts"], entry], key=lambda item: str(item.get("repository_path"))
    )
    index["redactions"] = [
        item for item in index["redactions"] if item.get("file") != repository_path
    ] + scan_result.registry
    index["spiffe_placeholders"] = scan_result.spiffe
    if container is not index:
        digests = container.setdefault("artifact_digests", {})
        if not isinstance(digests, dict):
            raise DepositError("record artifact_digests is not an object")
        digests[repository_path] = entry["deposited_sha256"]
    _write(index_path, _canonical(container))
    return {
        "artefact": entry,
        "originals_comparison": comparison,
        "status": "PASS",
    }


def _originals(
    entry: dict[str, Any], original: bytes, deposited: bytes, originals: Path | None
) -> str:
    """Compare retained originals when a directory is given; never claim a pass blindly."""
    if originals is None:
        return "NOT_EXECUTED"
    candidate = originals / Path(str(entry["repository_path"])).name
    if not candidate.is_file():
        raise DepositError(f"the original is missing: {candidate}")
    retained = candidate.read_bytes()
    if hashlib.sha256(retained).hexdigest() != entry["original_sha256"]:
        raise DepositError(f"the original digest differs: {candidate}")
    if retained != original:
        raise DepositError(f"the original bytes differ: {candidate}")
    if deposited != original and not entry["redacted"]:
        raise DepositError("the deposited bytes differ without a recorded redaction")
    return "PASS"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--repository-path", required=True)
    parser.add_argument("--index", required=True)
    parser.add_argument("--execution-commit", required=True)
    parser.add_argument("--hostname", default=None)
    parser.add_argument("--home", default=None)
    parser.add_argument("--originals", default=None)
    arguments = parser.parse_args(argv)
    try:
        result = deposit(
            source=Path(arguments.source),
            repository_path=arguments.repository_path,
            index_path=Path(arguments.index),
            execution_commit=arguments.execution_commit,
            hostname=arguments.hostname or socket.gethostname(),
            home=Path(arguments.home) if arguments.home else Path.home(),
            originals=Path(arguments.originals) if arguments.originals else None,
        )
        output = _canonical(result)
    except DepositError as error:
        print(f"deposit refused: {error}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
