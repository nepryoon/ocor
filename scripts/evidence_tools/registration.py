"""Prepare or check an evidence record and its UTF-8 raw output on stdin.

Run from the repository. Only the tool blobs at record.commit are read.
'check' validates published bytes. 'compare' also needs the private source
to prove the declared tools, redaction counts and content were preserved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from typing import Any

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


HOME = re.compile(r"/home/[\w.-]+")
LOCAL = r"[\w.!#$%&'*+?^~{|}\x60-]"
EMAIL = re.compile(rf"(?<!{LOCAL}){LOCAL}+@[\w-]+(?:\.[\w-]+)+")
EXTERNAL = re.compile(
    r"""(?:\.ocor-codex/|(?<![\w./-])(?:~?/|\.\./))[^\s"'<>]*\.(?:py|sh)\b"""
)
CITATION = re.compile(r"scripts/evidence_tools/[\w./-]+\.(?:py|sh)\b")
TOOL = re.compile(r"(?:[\w-][\w.-]*/)*[\w-][\w.-]*\.(?:py|sh)", re.ASCII)
FIELDS = {"evidence_tools", "raw_output_sha256", "raw_output_redactions"}


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def encode(data: object) -> bytes:
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, allow_nan=False
    ).encode()


def git(*args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "--literal-pathspecs", *args],
        stderr=subprocess.DEVNULL,
        timeout=15,
    )


def tool_hashes(commit: object, paths: object) -> dict[str, str]:
    if not isinstance(commit, str) or not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError
    if (
        not isinstance(paths, list)
        or not paths
        or git("cat-file", "-t", commit) != b"commit\n"
    ):
        raise ValueError
    hashes: dict[str, str] = {}
    for path in paths:
        if not isinstance(path, str) or not TOOL.fullmatch(path) or path in hashes:
            raise ValueError
        entry = git("ls-tree", "--full-tree", "-z", commit, "--", path)
        meta, name = entry.split(b"\t")
        mode, kind, oid = meta.split()
        if (
            mode not in (b"100644", b"100755")
            or kind != b"blob"
            or name != path.encode() + b"\0"
        ):
            raise ValueError
        content = git("cat-file", "blob", oid.decode("ascii"))
        hashes[path] = hashlib.sha256(content).hexdigest()
    return hashes


class Redactor:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.citations: set[str] = set()

    def replace(self, match: re.Match[str]) -> str:
        value = match.group()
        if value.startswith("/home/"):
            kind, replacement = "home", "~"
        else:
            local, domain = value.lower().split("@")
            if local == "noreply" or domain == "users.noreply.github.com":
                return value
            kind, replacement = "email", "[redacted-email]"
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return replacement

    def text(self, data: str) -> str:
        if EXTERNAL.search(data):
            raise ValueError
        self.citations.update(CITATION.findall(data))
        return EMAIL.sub(self.replace, HOME.sub(self.replace, data))

    def visit(self, value: Any) -> Any:
        if isinstance(value, dict):
            return unique([(self.text(k), self.visit(v)) for k, v in value.items()])
        if isinstance(value, list):
            return [self.visit(item) for item in value]
        if isinstance(value, str):
            return self.text(value)
        return value


def unpack(data: object, *, source: bool) -> tuple[dict[str, Any], str]:
    expected = {"record", "raw_output"}
    if source:
        expected.add("tools")
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError
    record, raw = data["record"], data["raw_output"]
    if not isinstance(record, dict) or not isinstance(raw, str):
        raise ValueError
    return record, raw


def prepare(data: dict[str, Any]) -> dict[str, Any]:
    record, raw = unpack(data, source=True)
    if FIELDS.intersection(record):
        raise ValueError
    redactor = Redactor()
    clean = redactor.visit(record)
    text = redactor.text(raw)
    clean["evidence_tools"] = tool_hashes(record["commit"], data["tools"])
    clean["raw_output_redactions"] = redactor.counts
    clean["raw_output_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    return {"record": clean, "raw_output": text}


def check(data: object) -> None:
    record, raw = unpack(data, source=False)
    counts, tools = record["raw_output_redactions"], record["evidence_tools"]
    if not isinstance(counts, dict) or not isinstance(tools, dict):
        raise ValueError
    if any(
        k not in {"home", "email"} or type(v) is not int or v <= 0
        for k, v in counts.items()
    ):
        raise ValueError
    redactor = Redactor()
    redactor.visit(record)
    redactor.text(raw)
    if (
        redactor.counts
        or record["raw_output_sha256"] != hashlib.sha256(raw.encode()).hexdigest()
    ):
        raise ValueError
    if not redactor.citations.issubset(tools):
        raise ValueError
    if tools != tool_hashes(record["commit"], list(tools)):
        raise ValueError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "compare"))
    mode = parser.parse_args().mode
    try:
        data = _loads(sys.stdin.buffer.read().decode(), object_pairs_hook=unique)
        if not isinstance(data, dict):
            raise ValueError
        encode(data)  # Reject non-finite numbers and unpaired surrogate escapes.
        if mode == "prepare":
            result = prepare(data)
            check(result)
        else:
            if mode == "compare":
                if set(data) != {"source", "published"}:
                    raise ValueError
                if encode(prepare(data["source"])) != encode(data["published"]):
                    raise ValueError
                data = data["published"]
            check(data)
            result = {"status": "PASS"}
        output = encode(result)
    except (ValueError, KeyError, OSError, RecursionError, subprocess.SubprocessError):
        print("Invalid evidence registration", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(output + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
