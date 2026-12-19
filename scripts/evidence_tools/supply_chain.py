"""Reproduce the REM-0075 supply scanner profile from the workflow checkout.

Run in the checkout containing the trusted REM-0034 registry. Set OCOR_SCAN_ROOT
to the source tree, OCOR_SCAN_OUTPUT to a dedicated report directory and
OCOR_SCANNER_VERSION to the version recorded by the caller.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any, TypedDict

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


Finding = dict[str, object]
Span = tuple[str, int, int]
REGISTRY = "reports/assurance/OCOR-DEV-REM-0034-RCCAD/synthetic-secret-occurrences.json"
# SHA-256 of json.dumps(approved_registry, sort_keys=True) in scanner 1.1.0.
# This binds all three entries including provenance, field types and order.
REGISTRY_SHA256 = "49be7cbfa028625a62d181a097359c22c0ae6928bc269cfeae4fd81d97ea4621"
MAX_BYTES = 2_000_000


class ScanError(ValueError):
    """Typed failure of the scanner's own inputs or configuration."""


class Entry(TypedDict):
    decision: str
    element: int
    field: str
    file_sha256: str
    id: str
    index: int
    path: str
    rule_id: str
    string_sha256: str


EXCLUDED = {".git", ".ocor", ".venv", "__pycache__"}
TEXT_SUFFIXES = {
    ".json",
    ".md",
    ".proto",
    ".py",
    ".toml",
    ".ttl",
    ".txt",
    ".yaml",
    ".yml",
}

SECRET_PATTERNS = {
    "AWS_ACCESS_KEY": re.compile(r"AKIA[0-9A-Z]{16}"),
    "GITHUB_TOKEN": re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    "PRIVATE_KEY": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def candidates(
    root: Path, output: Path, suffixes: set[str]
) -> Iterator[tuple[Path, str]]:
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        relative = path.relative_to(root)
        if EXCLUDED & set(relative.parts) or output == path or output in path.parents:
            continue
        if path.stat().st_size <= MAX_BYTES:
            yield path, relative.as_posix()


def dump(path: Path, payload: dict[str, object]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write(
    output: Path,
    version: str,
    name: str,
    findings: list[Finding],
    suspended: list[Finding] | None = None,
) -> None:
    payload: dict[str, object] = {
        "blocking_findings": len(findings),
        "findings": sorted(
            findings, key=lambda item: (str(item["path"]), str(item["rule_id"]))
        ),
        "result": "FAIL" if findings else "PASS",
        "scanner": f"ocor-{name}-scanner",
        "scanner_version": version,
    }
    if suspended is not None:
        payload["suspended_findings"] = suspended
    dump(output / f"{name}.json", payload)


def scan_python(root: Path, output: Path) -> list[Finding]:
    static_findings: list[Finding] = []
    for path, relative in candidates(root, output, {".py"}):
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            static_findings.append(
                {
                    "detail": f"invalid UTF-8 at byte {exc.start}",
                    "line": 0,
                    "path": relative,
                    "rule_id": "PYTHON_ENCODING_ERROR",
                    "severity": "HIGH",
                }
            )
            continue
        except OSError as exc:
            static_findings.append(
                {
                    "detail": str(exc),
                    "line": 0,
                    "path": relative,
                    "rule_id": "FILE_UNREADABLE",
                    "severity": "CRITICAL",
                }
            )
            continue
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            static_findings.append(
                {
                    "line": exc.lineno or 0,
                    "path": relative,
                    "rule_id": "PYTHON_SYNTAX_ERROR",
                    "severity": "CRITICAL",
                }
            )
            continue
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {"eval", "exec"}
            ):
                static_findings.append(
                    {
                        "line": node.lineno,
                        "path": relative,
                        "rule_id": "DYNAMIC_CODE_EXECUTION",
                        "severity": "HIGH",
                    }
                )
            if isinstance(node, ast.Call) and any(
                keyword.arg == "shell"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in node.keywords
            ):
                static_findings.append(
                    {
                        "line": node.lineno,
                        "path": relative,
                        "rule_id": "SUBPROCESS_SHELL_TRUE",
                        "severity": "CRITICAL",
                    }
                )
    return static_findings


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def registry_entries() -> list[Entry]:
    cwd = Path.cwd()
    checkout = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)
    registry = _loads(
        (checkout / REGISTRY).read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
    )
    canonical = json.dumps(registry, sort_keys=True).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest() != REGISTRY_SHA256:
        raise ValueError("registry differs from the three PO-authorized entries")
    entries: list[Entry] = registry["entries"]
    return entries


def authorized_spans(
    path: Path, source: str, entries: list[Entry]
) -> dict[Span, Entry]:
    if not entries:
        return {}
    spans: dict[Span, Entry] = {}
    if hashlib.sha256(path.read_bytes()).hexdigest() != entries[0]["file_sha256"]:
        raise ValueError("sealed record digest differs")
    document = _loads(source, object_pairs_hook=unique_object)
    # The immutable file hash fixes its structure. Locate the unique raw JSON
    # string token whose decoded value equals the field/index/element value;
    # only pattern matches wholly inside that exact token can be suspended.
    tokens = [
        (m.start(), m.end(), _loads(m.group()))
        for m in re.finditer(r'"(?:[^"\\]|\\.)*"', source)
    ]
    for entry in entries:
        value = document[entry["field"]][entry["index"]][entry["element"]]
        if (
            not isinstance(value, str)
            or hashlib.sha256(value.encode("utf-8")).hexdigest()
            != entry["string_sha256"]
        ):
            raise ValueError("field/index/string binding differs")
        locations = [(start, end) for start, end, token in tokens if token == value]
        if len(locations) != 1:
            raise ValueError("ambiguous string location")
        start, end = locations[0]
        matches = list(SECRET_PATTERNS[entry["rule_id"]].finditer(source, start, end))
        if len(matches) != 1:
            raise ValueError("authorized occurrence is not unique")
        match = matches[0]
        spans[entry["rule_id"], match.start(), match.end()] = entry
    return spans


def invalid(path: str, rule: str = "SYNTHETIC_RECORD_BINDING_INVALID") -> Finding:
    return {"line": 0, "path": path, "rule_id": rule, "severity": "CRITICAL"}


def scan_secrets(root: Path, output: Path) -> tuple[list[Finding], list[Finding]]:
    findings: list[Finding] = []
    suspended: list[Finding] = []
    by_path: dict[str, list[Entry]] = {}
    try:
        for entry in registry_entries():
            by_path.setdefault(entry["path"], []).append(entry)
    except (OSError, ValueError, TypeError):
        findings.append(invalid(REGISTRY, "SYNTHETIC_REGISTRY_INVALID"))

    # Check registered bytes even when size or encoding prevents lexical scanning.
    # Preserve the second, independent binding check on eligible files.
    for relative, entries in sorted(by_path.items()):
        registered = root / relative
        if registered.is_file() and (
            registered.stat().st_size > MAX_BYTES
            or hashlib.sha256(registered.read_bytes()).hexdigest()
            != entries[0]["file_sha256"]
        ):
            findings.append(invalid(relative))
    for path, relative in candidates(root, output, TEXT_SUFFIXES):
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        try:
            spans = authorized_spans(path, source, by_path.get(relative, []))
        except (ValueError, KeyError, IndexError, TypeError):
            spans = {}
            findings.append(invalid(relative))
        for rule_id, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(source):
                finding: Finding = {
                    "line": source.count("\n", 0, match.start()) + 1,
                    "path": relative,
                    "rule_id": rule_id,
                    "severity": "CRITICAL",
                }
                binding = spans.get((rule_id, match.start(), match.end()))
                if binding is None:
                    findings.append(finding)
                else:
                    suspended.append(
                        finding
                        | {
                            "registry_entry_id": binding["id"],
                            "decision": binding["decision"],
                        }
                    )
    return findings, suspended


def _lock_malformed(findings: list[Finding]) -> None:
    findings.append(
        {
            "path": "ocor-runtime/uv.lock",
            "rule_id": "LOCK_MALFORMED",
            "severity": "CRITICAL",
        }
    )


def _optional_string(item: dict[str, object], key: str) -> bool:
    return key not in item or isinstance(item[key], str)


def _package_shape(package: dict[str, object]) -> bool:
    """The fields the scanner reads are of the type the lock schema gives them."""
    if not all(
        _optional_string(package, key) for key in ("name", "version", "license")
    ):
        return False
    if "source" in package and not isinstance(package["source"], dict):
        return False
    artifacts: list[dict[str, object]] = []
    if "sdist" in package:
        if not isinstance(package["sdist"], dict):
            return False
        artifacts.append(package["sdist"])
    if "wheels" in package:
        wheels = package["wheels"]
        if not isinstance(wheels, list) or not all(
            isinstance(item, dict) for item in wheels
        ):
            return False
        artifacts.extend(wheels)
    return all(_optional_string(item, "hash") for item in artifacts)


def _string(item: dict[str, object], key: str) -> str:
    value = item.get(key)
    return value if isinstance(value, str) else ""


def packages_of(lock: dict[str, object], findings: list[Finding]) -> list[dict[str, object]]:
    """The lock's package tables, or a typed finding when the shape is wrong."""
    packages = lock.get("package", [])
    if not isinstance(packages, list) or not all(
        isinstance(item, dict) for item in packages
    ):
        _lock_malformed(findings)
        return []
    tables = [item for item in packages if isinstance(item, dict)]
    if not all(_package_shape(item) for item in tables):
        _lock_malformed(findings)
        return []
    return tables


def dependencies(lock_path: Path) -> tuple[list[Finding], list[dict[str, object]]]:
    dependency_findings: list[Finding] = []
    components: list[dict[str, object]] = []
    denied_licenses = {
        "AGPL-3.0",
        "AGPL-3.0-only",
        "GPL-3.0",
        "GPL-3.0-only",
        "SSPL-1.0",
    }
    try:
        lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        dependency_findings.append(
            {
                "path": "ocor-runtime/uv.lock",
                "rule_id": "LOCK_UNREADABLE",
                "severity": "CRITICAL",
                "detail": str(exc),
            }
        )
        lock = {"package": []}
    for package in sorted(
        packages_of(lock, dependency_findings),
        key=lambda item: (_string(item, "name"), _string(item, "version")),
    ):
        name = _string(package, "name")
        package_version = _string(package, "version")
        license_name = _string(package, "license")
        if not name or not package_version:
            dependency_findings.append(
                {
                    "path": "ocor-runtime/uv.lock",
                    "rule_id": "UNVERSIONED_DEPENDENCY",
                    "severity": "CRITICAL",
                }
            )
            continue
        if license_name in denied_licenses:
            dependency_findings.append(
                {
                    "detail": str(license_name),
                    "path": f"pkg:pypi/{name}@{package_version}",
                    "rule_id": "DISALLOWED_LICENSE",
                    "severity": "HIGH",
                }
            )
        artifacts: list[dict[str, object]] = []
        sdist = package.get("sdist")
        if isinstance(sdist, dict):
            artifacts.append(sdist)
        wheels = package.get("wheels", [])
        if isinstance(wheels, list):
            artifacts.extend(item for item in wheels if isinstance(item, dict))
        source = package.get("source", {})
        registry_package = isinstance(source, dict) and "registry" in source
        hashes = sorted(
            {value for item in artifacts if (value := _string(item, "hash"))}
        )
        if registry_package and (
            not hashes
            or any(
                re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None for value in hashes
            )
        ):
            dependency_findings.append(
                {
                    "path": f"pkg:pypi/{name}@{package_version}",
                    "rule_id": "MISSING_OR_INVALID_ARTIFACT_HASH",
                    "severity": "CRITICAL",
                }
            )
        component: dict[str, object] = {
            "name": name,
            "purl": f"pkg:pypi/{name}@{package_version}",
            "type": "library",
            "version": package_version,
        }
        if hashes:
            component["hashes"] = [
                {"alg": "SHA-256", "content": value.removeprefix("sha256:")}
                for value in hashes
            ]
        if license_name:
            component["licenses"] = [{"license": {"id": license_name}}]
        components.append(component)
    return dependency_findings, components


def make_sbom(
    lock_path: Path, version: str, components: list[dict[str, object]]
) -> dict[str, object]:
    lock_digest = (
        hashlib.sha256(lock_path.read_bytes()).hexdigest()
        if lock_path.is_file()
        else ""
    )
    return {
        "bomFormat": "CycloneDX",
        "components": components,
        "metadata": {
            "component": {"name": "ocor-runtime", "type": "application"},
            "properties": [
                {"name": "ocor:lock:sha256", "value": lock_digest},
                {"name": "ocor:scanner:version", "value": version},
            ],
        },
        "serialNumber": f"urn:uuid:{lock_digest[:8]}-{lock_digest[8:12]}-{lock_digest[12:16]}-{lock_digest[16:20]}-{lock_digest[20:32]}",
        "specVersion": "1.5",
        "version": 1,
    }


def required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise ScanError(f"missing environment variable: {name}")
    return value


def main() -> int:
    try:
        root = Path(required("OCOR_SCAN_ROOT")).resolve()
        output = Path(required("OCOR_SCAN_OUTPUT")).resolve()
        version = required("OCOR_SCANNER_VERSION")
    except ScanError as exc:
        print(json.dumps({"error": str(exc), "result": "ERROR"}, sort_keys=True))
        return 2
    try:
        output.mkdir(parents=True, exist_ok=True)
        static_findings = scan_python(root, output)
        write(output, version, "static", static_findings)
        secret_findings, suspended_findings = scan_secrets(root, output)
        write(output, version, "secrets", secret_findings, suspended_findings)
        lock = root / "ocor-runtime/uv.lock"
        dependency_findings, components = dependencies(lock)
        write(output, version, "dependencies", dependency_findings)
        dump(output / "sbom.cdx.json", make_sbom(lock, version, components))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(
            json.dumps(
                {"error": f"{type(exc).__name__}: {exc}", "result": "ERROR"},
                sort_keys=True,
            )
        )
        return 2
    blockers = len(static_findings) + len(secret_findings) + len(dependency_findings)
    summary: dict[str, object] = {
        "blocking_findings": blockers,
        "result": "FAIL" if blockers else "PASS",
        "scanner": "ocor-supply-chain",
        "scanner_version": version,
    }
    if suspended_findings:
        summary["suspended_findings"] = suspended_findings
    dump(output / "summary.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 1 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
