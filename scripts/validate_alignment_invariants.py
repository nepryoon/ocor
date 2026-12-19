#!/usr/bin/env python3
"""Alignment invariants between documents, plan, state, evidence and CI.

Two families of checks, each with an identifier, a title and a PASS/FAIL outcome:

* snapshot checks (S01-S10) read one tree, either a directory (``--root``) or a
  git revision (``--repo`` with ``--head-ref``), and compare artefacts that must
  agree with each other;
* difference checks (D01-D07) compare ``--base-ref`` with ``--head-ref`` and
  reject changes that the project rules forbid whatever their purpose.

The tree under examination is read as data: nothing from it is imported or
executed, and git revisions are read through ``git cat-file`` without a checkout, so
that the validator of one revision can judge another revision.

A baseline (``--baseline`` or ``--baseline-ref``) names the findings already
registered and the mode of every check. ``BLOCKING`` checks fail the run on any
finding absent from the baseline; ``ADVISORY`` checks only report. Without a
baseline D01, D02 and D03 are blocking and every other check is advisory.

The validator never edits a file of the tree, never turns a finding into PASS
and makes no statement about requirements, gates or claims: it only compares.
"""

from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import math
import stat
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA = "ocor-alignment-invariants/1"
BASELINE_SCHEMA = "ocor-alignment-baseline/1"
BASELINE_PATH = "reports/development/ALIGNMENT_BASELINE.json"
BLOCKING, ADVISORY = "BLOCKING", "ADVISORY"
DEFAULT_BLOCKING = frozenset({"D01", "D02", "D03"})

BACKLOG = "docs/development_plan/OCOR_IMPLEMENTATION_BACKLOG.json"
PLAN_MD = "docs/development_plan/OCOR_AI_FIRST_DEVELOPMENT_PLAN.md"
TRACE_CSV = "docs/development_plan/OCOR_TRACEABILITY_PLAN.csv"
RUNNER_CONFIG = "docs/development_plan/OCOR_DELIVERY_RUNNER_CONFIG.json"
REGISTER = "ocor-runtime/docs/governance_dossier/registers/OCOR_Requirement_Register_v1.1_APPROVED.md"
MATRIX = "reports/traceability/OCOR_IRB_ADD_LLD_v1.1_Matrix.json"
STATE = "reports/development/EXECUTION_STATE.json"
NCR_REGISTER = "reports/development/NORMATIVE_CONFORMANCE_REGISTER.json"
TERMINAL_REPORT = "reports/development/TERMINAL_BLOCKED_REPORT.json"
METHOD_COMPLIANCE = "reports/development/METHOD_COMPLIANCE.json"
INFRASTRUCTURE_STATE = "reports/development/INFRASTRUCTURE_STATE.json"
SERVICES_LOCK = "infra/services.lock.json"
METHODOLOGY = "docs/development_methodology/methodology.json"
RUNTIME_PYPROJECT = "ocor-runtime/pyproject.toml"
RUNTIME_SOURCE = "ocor-runtime/src"
WORKFLOWS = ".github/workflows"
DOSSIER = "ocor-runtime/docs/governance_dossier/"
LINKED_DOCUMENTS = ("README.md", "AGENTS.md", "PLANS.md")
CLAIM_FILES = (STATE, NCR_REGISTER, TERMINAL_REPORT)
EXPECTED_CLAIMS: dict[str, object] = {
    "E1": 0,
    "E2": 0,
    "PoC_GO": "NO-GO",
    "Production_readiness": "NO-GO",
    "Verified": 0,
    "runtime_conformance": "NOT_ESTABLISHED",
}
CONTROL_SURFACES = (
    ".github/",
    ".githooks/",
    "scripts/validate_",
    "scripts/verify.py",
    "scripts/run_qualifying_campaign.py",
    BASELINE_PATH,
)

REQUIREMENT_ROW = re.compile(r"^\|\s*`?((?:BR|FR|NFR)-\d{3})`?\s*\|")
TASK_ID = re.compile(r"OCOR-DEV-\d{4}")
SHA40 = re.compile(r"[0-9a-f]{40}")
USES_LINE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)")
FLOATING_RUNNER = re.compile(r"^\s*runs-on:\s*[\"']?([A-Za-z0-9._-]*-latest)\b")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)\)")
REQUIREMENT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*")
OUT_OF_REPO_TOOL = re.compile(r"(?:~|/home/[A-Za-z0-9._-]+)/\.ocor-codex/[A-Za-z0-9._/-]+\.(?:py|sh)\b")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
EMAIL_EXEMPT = re.compile(r"(?i)^git@|noreply|@example\.|@users\.")
HOME_PATH = re.compile(r"/home/([A-Za-z_][A-Za-z0-9_-]*)/")
HOME_EXEMPT = frozenset({"runner", "user", "ocor", "app", "node", "nonroot"})
# Import name -> distribution name, where they differ.
DISTRIBUTIONS = {"yaml": "pyyaml", "confluent_kafka": "confluent-kafka", "grpc": "grpcio", "google": "protobuf"}


class ValidatorError(RuntimeError):
    """The validator could not read what it needs: the run is NOT_EXECUTED."""


@dataclass(frozen=True)
class Finding:
    key: str
    detail: str


@dataclass
class Check:
    id: str
    title: str
    findings: list[Finding] = field(default_factory=list)
    not_executed: str = ""

    def add(self, key: str, detail: str) -> None:
        self.findings.append(Finding(f"{self.id}:{key}", detail))


def _object(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidatorError("expected an object")
    return value


def _array(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ValidatorError("expected an array")
    return value


def _string(value: Any) -> str:
    if not isinstance(value, str):
        raise ValidatorError("expected a string")
    return value


def _strings(value: Any) -> list[str]:
    return [_string(item) for item in _array(value)]


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidatorError("duplicate JSON key")
        result[key] = value
    return result


def _finite(text: str) -> float:
    number = float(text)
    if not math.isfinite(number):
        raise ValidatorError("non-finite number")
    return number


def _document(text: str, source: str) -> dict[str, Any]:
    try:
        data = json.loads(text, object_pairs_hook=_unique, parse_float=_finite, parse_constant=_finite)
        # Escaped, unpaired surrogates survive even a strict UTF-8 decode.
        if "\\u" in text:
            json.dumps(data, ensure_ascii=False).encode("utf-8")
        return _object(data)
    except (ValueError, RecursionError, ValidatorError) as exc:
        raise ValidatorError(f"{source}: {exc}") from exc


class Tree:
    """Read-only view of one revision of the repository."""

    def read(self, path: str) -> str | None:
        raise NotImplementedError

    def exists(self, path: str) -> bool:
        raise NotImplementedError

    def files(self, prefix: str, suffix: str) -> list[str]:
        raise NotImplementedError

    def require(self, path: str) -> str:
        text = self.read(path)
        if text is None:
            raise ValidatorError(f"{path} is absent")
        return text

    def json(self, path: str) -> dict[str, Any]:
        return _document(self.require(path), path)


class DirectoryTree(Tree):
    def __init__(self, root: Path) -> None:
        try:
            self.root = root.resolve(strict=True)
            if not stat.S_ISDIR(self.root.stat().st_mode):
                raise ValidatorError(f"{root} is not a directory")
        except (OSError, RuntimeError) as exc:
            raise ValidatorError(f"cannot open {root}: {exc}") from exc

    def _mode(self, path: str) -> int | None:
        target = self.root
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValidatorError(f"path outside tree: {path}")
        try:
            mode = self.root.stat().st_mode
            for part in relative.parts:
                target /= part
                try:
                    mode = target.lstat().st_mode
                except FileNotFoundError:
                    return None
                if stat.S_ISLNK(mode):
                    raise ValidatorError(f"unexpected link at {target}")
            return mode
        except (OSError, ValueError) as exc:
            raise ValidatorError(f"cannot inspect {path}: {exc}") from exc

    def read(self, path: str) -> str | None:
        mode = self._mode(path)
        if mode is None:
            return None
        if not stat.S_ISREG(mode):
            raise ValidatorError(f"{path} is not a regular file")
        try:
            return (self.root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise ValidatorError(f"cannot read {path}: {exc}") from exc

    def exists(self, path: str) -> bool:
        return self._mode(path) is not None

    def files(self, prefix: str, suffix: str) -> list[str]:
        mode = self._mode(prefix)
        if mode is None:
            return []
        if not stat.S_ISDIR(mode):
            raise ValidatorError(f"{prefix} is not a directory")
        # glob suppresses traversal errors. Never turn a partial scan into success.
        pending = [self.root / prefix]
        found = []
        try:
            while pending:
                for path in pending.pop().iterdir():
                    kind = path.lstat().st_mode
                    name = path.relative_to(self.root).as_posix()
                    name.encode("utf-8")
                    if stat.S_ISDIR(kind):
                        pending.append(path)
                    elif not stat.S_ISREG(kind):
                        raise ValidatorError(f"unexpected entry in {prefix}")
                    elif name.endswith(suffix):
                        found.append(name)
        except (OSError, UnicodeError) as exc:
            raise ValidatorError(f"cannot enumerate {prefix}: {exc}") from exc
        return sorted(found)


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "--literal-pathspecs", *args],
            capture_output=True, check=True, timeout=60,
        )
        # Git -z fields are literal names. Universal newline translation
        # would conflate distinct paths before both listing and diffing.
        return subprocess.CompletedProcess(
            result.args, result.returncode, result.stdout.decode("utf-8"), result.stderr.decode("utf-8")
        )
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ValidatorError(f"git {args[0]} failed: {exc}") from exc


def _git(repo: Path, *args: str) -> str:
    result = run_git(repo, *args)
    if (not isinstance(result, subprocess.CompletedProcess) or type(result.returncode) is not int
            or not isinstance(result.stdout, str) or not isinstance(result.stderr, str)):
        raise ValidatorError("invalid Git process response")
    if result.returncode:
        raise ValidatorError(f"git {args[0]} failed ({result.returncode})")
    return result.stdout


def _oid(output: str) -> str:
    if not SHA40.fullmatch(output.removesuffix("\n")):
        raise ValidatorError("invalid Git object identifier")
    return output.removesuffix("\n")


def _fields(output: str) -> list[str]:
    if not output:
        return []
    if not output.endswith("\0"):
        raise ValidatorError("unterminated Git listing")
    fields = output[:-1].split("\0")
    if not all(fields):
        raise ValidatorError("empty Git field")
    return fields


class GitTree(Tree):
    def __init__(self, repo: Path, ref: str) -> None:
        self.repo = repo
        self.ref = _oid(_git(repo, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"))

    def _entries(self, pathspec: str, *, recursive: bool = False) -> dict[str, tuple[str, str]]:
        entries = self._listing(pathspec, recursive=recursive)
        if not entries and not recursive:
            # ls-tree also returns an empty listing below a blob. Only a
            # missing path beneath a real directory is optional absence.
            for parent in Path(pathspec).parents:
                if not parent.parts:
                    break
                name = parent.as_posix()
                ancestor = self._listing(name, recursive=False)
                if ancestor:
                    if ancestor[name][0] != "040000 tree":
                        raise ValidatorError(f"{name} is not a directory")
                    break
        return entries

    def _listing(self, pathspec: str, *, recursive: bool) -> dict[str, tuple[str, str]]:
        # Reject links and gitlinks before testing existence or filtering
        # by suffix, just as DirectoryTree does during traversal.
        entries: dict[str, tuple[str, str]] = {}
        options = ["-r"] if recursive else []
        listing = _git(self.repo, "ls-tree", *options, "-z", "--full-tree", self.ref, "--", pathspec)
        for row in _fields(listing):
            header, _, path = row.partition("\t")
            match = re.fullmatch(r"(040000 tree|100(?:644|755) blob) ([a-f0-9]{40})", header)
            expected = path.startswith(pathspec + "/") if recursive else path == pathspec
            if not match or not expected or path in entries:
                raise ValidatorError("invalid Git tree listing")
            entries[path] = (match[1], match[2])
        return entries

    def read(self, path: str) -> str | None:
        entry = self._entries(path).get(path)
        if entry is None:
            return None
        mode, oid = entry
        if not mode.startswith("100"):
            raise ValidatorError(f"{path} is not a regular file")
        return _git(self.repo, "cat-file", "blob", oid)

    def exists(self, path: str) -> bool:
        return bool(self._entries(path.rstrip("/")))

    def files(self, prefix: str, suffix: str) -> list[str]:
        name = prefix.rstrip("/")
        parent = self._entries(name)
        if not parent:
            return []
        if parent[name][0] != "040000 tree":
            raise ValidatorError(f"{prefix} is not a directory")
        return sorted(path for path in self._entries(name, recursive=True) if path.endswith(suffix))


# --------------------------------------------------------------------------- snapshot checks


def check_plan_parity(tree: Tree) -> Check:
    check = Check("S01", "development plan text agrees with the backlog")
    backlog = tree.json(BACKLOG)
    plan = tree.read(PLAN_MD)
    if plan is None:
        raise ValidatorError(f"{PLAN_MD} is absent")
    tasks = _array(backlog["tasks"])
    for task in tasks:
        _object(task)
    stated = re.search(r"(\d+)-task backlog", plan)
    if stated is None or int(stated.group(1)) != len(tasks):
        check.add("task-count", f"plan states {stated.group(1) if stated else 'no'} tasks, backlog has {len(tasks)}")
    waves = re.search(r"machine DAG has (\d+) waves", plan)
    actual_waves = _object(backlog["graph_analysis"])["parallel_waves"]
    if type(actual_waves) is not int:
        raise ValidatorError("parallel_waves must be an integer")
    if waves is None or int(waves.group(1)) != actual_waves:
        check.add("waves", f"plan states {waves.group(1) if waves else 'no'} waves, backlog has {actual_waves}")
    for line in plan.splitlines():
        row = re.match(r"^\|\s*(G[0-7])\s*\|([^|]*)\|", line)
        if row is None:
            continue
        gate = row.group(1)
        listed = set(TASK_ID.findall(row.group(2)))
        required = set(_strings(_object(_object(backlog["gates"])[gate])["required_tasks"]))
        if listed != required:
            check.add(f"gate:{gate}", f"plan lists {len(listed)} tasks for {gate}, backlog requires {len(required)}")
    return check


def register_requirements(tree: Tree) -> set[str]:
    text = tree.read(REGISTER)
    if text is None:
        raise ValidatorError(f"{REGISTER} is absent")
    return {match.group(1) for line in text.splitlines() if (match := REQUIREMENT_ROW.match(line))}


def check_requirement_universe(tree: Tree) -> Check:
    check = Check("S02", "register, matrix, traceability plan and backlog name the same requirements")
    register = register_requirements(tree)
    matrix = {_string(_object(row)["requirement_id"]) for row in _array(tree.json(MATRIX)["rows"])}
    trace_text = tree.read(TRACE_CSV)
    if trace_text is None:
        raise ValidatorError(f"{TRACE_CSV} is absent")
    reader = csv.DictReader(io.StringIO(trace_text), strict=True)
    names = reader.fieldnames or []
    if len(set(names)) != len(names) or "requirement_id" not in names:
        raise ValidatorError("invalid traceability columns")
    trace = set()
    for row in reader:
        if None in row or None in row.values():
            raise ValidatorError("invalid traceability row")
        trace.add(row["requirement_id"])
    backlog = {item for task in _array(tree.json(BACKLOG)["tasks"]) for item in _strings(_object(task)["requirement_ids"])}
    for name, other in (("matrix", matrix), ("traceability-plan", trace), ("backlog", backlog)):
        if other != register:
            missing, extra = sorted(register - other), sorted(other - register)
            check.add(name, f"missing {missing[:5]} ({len(missing)}), not in the register {extra[:5]} ({len(extra)})")
    return check


def check_state_satellites(tree: Tree) -> Check:
    check = Check("S03", "satellite state files agree with the execution state and the locks")
    state = tree.json(STATE)
    locked = {_string(_object(item)["id"]) for item in _array(tree.json(SERVICES_LOCK)["services"])}
    ready = set(_strings(tree.json(INFRASTRUCTURE_STATE).get("services_ready", [])))
    if ready != locked:
        check.add(
            "infrastructure-services",
            f"INFRASTRUCTURE_STATE lists {sorted(ready - locked)} not in the lock and lacks {sorted(locked - ready)}",
        )
    remediation = {key.replace("_", "-"): value for key, value in _object(state.get("remediation_status", {})).items()}
    for deviation in _array(tree.json(METHOD_COMPLIANCE).get("deviations", [])):
        identifier = _string(_object(deviation).get("id", ""))
        status = _string(deviation.get("status", ""))
        closed = _string(_object(remediation.get(identifier, {})).get("status", ""))
        if status.startswith("OPEN") and re.search(r"RESOLVED|CLOSED", closed):
            check.add(f"method-compliance:{identifier}", f"deviation is {status}, execution state records {closed}")
    return check


def check_runner_config(tree: Tree) -> Check:
    check = Check("S04", "delivery runner configuration agrees with the recorded server-side protection")
    config = tree.json(RUNNER_CONFIG)
    state = tree.json(STATE)
    required = set(_strings(_object(state.get("latest_ci_evidence", {})).get("required_checks", [])))
    declared = set(_strings(config.get("mandatory_check_contexts", [])))
    if required and declared != required:
        check.add("mandatory-check-contexts", f"runner declares {len(declared)} contexts, state records {len(required)}")
    protection = _string(_object(config.get("compensating_protection", {})).get("status", ""))
    server_side = False
    for item in _array(state.get("blockers", [])):
        identifier = _string(_object(item).get("id", ""))
        status = _string(item.get("status", ""))
        if identifier == "GITHUB-BRANCH-PROTECTION-001" and status.startswith("RESOLVED"):
            server_side = True
    if server_side and protection == "EXTERNAL_CONTROL_PENDING":
        check.add("compensating-protection", "runner says EXTERNAL_CONTROL_PENDING, state records the ruleset as resolved")
    return check


def workflow_findings(path: str, lines: Iterable[str]) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for line in lines:
        uses = USES_LINE.match(line)
        if uses is not None:
            reference = uses.group(1).strip("\"'")
            if not reference.startswith("./") and not reference.startswith("docker://"):
                revision = reference.rsplit("@", 1)[1] if "@" in reference else ""
                if SHA40.fullmatch(revision) is None:
                    found.append((f"{path}:{reference}", "action is not pinned to a full commit SHA"))
        runner = FLOATING_RUNNER.match(line)
        if runner is not None:
            found.append((f"{path}:runs-on:{runner.group(1)}", "runner label floats with the hosted image"))
    return found


def check_workflow_pins(tree: Tree) -> Check:
    check = Check("S05", "workflows pin actions to commit SHAs and runners to fixed images")
    for path in tree.files(WORKFLOWS, ".yml") + tree.files(WORKFLOWS, ".yaml"):
        text = tree.require(path)
        for key, detail in dict(workflow_findings(path, text.splitlines())).items():
            check.add(key, detail)
    return check


def runtime_requirements(tree: Tree) -> tuple[list[str], list[str]]:
    text = tree.read(RUNTIME_PYPROJECT)
    if text is None:
        raise ValidatorError(f"{RUNTIME_PYPROJECT} is absent")
    try:
        document = tomllib.loads(text, parse_float=_finite)
    except (ValueError, RecursionError, ValidatorError) as exc:
        raise ValidatorError(f"{RUNTIME_PYPROJECT}: {exc}") from exc
    project = _object(document.get("project", {}))
    runtime = _strings(project.get("dependencies", []))
    other = _strings(_object(document.get("build-system", {})).get("requires", []))
    for group in _object(project.get("optional-dependencies", {})).values():
        other.extend(_strings(group))
    return runtime, other


def requirement_name(requirement: str) -> str:
    match = REQUIREMENT_NAME.match(requirement.strip())
    return (match.group(0) if match else requirement).lower().replace("_", "-")


def check_dependency_pins(tree: Tree) -> Check:
    check = Check("S06", "runtime project pins every dependency to an exact version")
    runtime, other = runtime_requirements(tree)
    for requirement in runtime + other:
        if "==" not in requirement:
            check.add(requirement_name(requirement), f"constraint is not exact: {requirement}")
    return check


def check_runtime_imports(tree: Tree) -> Check:
    check = Check("S07", "third-party imports of the runtime are declared runtime dependencies")
    runtime, _ = runtime_requirements(tree)
    declared = {requirement_name(item) for item in runtime}
    sources = tree.files(RUNTIME_SOURCE, ".py")
    first_party = {Path(path).relative_to(RUNTIME_SOURCE).parts[0].removesuffix(".py") for path in sources}
    imported: dict[str, str] = {}
    for path in sources:
        try:
            module = ast.parse(tree.require(path))
        except SyntaxError as exc:
            raise ValidatorError(f"{path} does not parse: {exc}") from exc
        for node in ast.walk(module):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            for name in names:
                imported.setdefault(name.split(".")[0], path)
    for name, path in sorted(imported.items()):
        if name in sys.stdlib_module_names or name in first_party:
            continue
        distribution = DISTRIBUTIONS.get(name, name.lower().replace("_", "-"))
        if distribution not in declared:
            check.add(name, f"imported in {path}, absent from [project].dependencies")
    return check


def check_document_links(tree: Tree) -> Check:
    check = Check("S08", "orientation documents link to paths that exist")
    for document in LINKED_DOCUMENTS:
        text = tree.read(document)
        if text is None:
            continue
        for target in sorted(set(MARKDOWN_LINK.findall(text))):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0].removeprefix("./")
            relative = Path(path)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValidatorError(f"path outside tree: {path}")
            # Both readers address the same repository root. Keep the
            # original spelling in the finding key for baseline parity.
            if relative.parts and not tree.exists(relative.as_posix()):
                check.add(f"{document}:{path}", "link target is absent")
    return check


def _claims(document: dict[str, Any], field_name: str) -> dict[str, object]:
    claims = _object(document.get(field_name))
    # Execution state omits Verified. The register and terminal report
    # carry it. Methodology has its own closed two-member schema.
    required = {"E1", "E2"} if field_name == "evidence_fence" else EXPECTED_CLAIMS.keys() - {"Verified"}
    allowed = required if field_name == "evidence_fence" else set(EXPECTED_CLAIMS)
    if not required <= claims.keys() <= allowed:
        raise ValidatorError(f"missing or unknown fields in {field_name}")
    for name, value in claims.items():
        if type(value) is not type(EXPECTED_CLAIMS[name]):
            raise ValidatorError(f"invalid type for {field_name}.{name}")
    return claims


def claims_of(tree: Tree, path: str) -> dict[str, object]:
    text = tree.read(path)
    return {} if text is None else _claims(_document(text, path), "claims")


def _fence(tree: Tree) -> dict[str, object] | None:
    text = tree.read(METHODOLOGY)
    if text is None:
        return None
    document = _document(text, METHODOLOGY)
    return _claims(document, "evidence_fence")


def check_fence_parity(tree: Tree) -> Check:
    check = Check("S09", "every state file carries the same fenced claims")
    for path in CLAIM_FILES:
        for name, value in claims_of(tree, path).items():
            if name in EXPECTED_CLAIMS and value != EXPECTED_CLAIMS[name]:
                check.add(f"{path}:{name}", f"value {value!r} differs from the fenced value {EXPECTED_CLAIMS[name]!r}")
    fence = _claims(tree.json(METHODOLOGY), "evidence_fence")
    for name in ("E1", "E2"):
        if fence.get(name) != 0:
            check.add(f"{METHODOLOGY}:{name}", f"value {fence.get(name)!r} differs from the fenced value 0")
    return check


def check_register_status(tree: Tree) -> Check:
    check = Check("S10", "conformance register statuses follow the remediation units of the execution state")
    units: dict[str, str] = {}
    for key, value in _object(tree.json(STATE).get("remediation_status", {})).items():
        unit_status = _string(_object(value).get("status", ""))
        number = re.match(r"REM[_-]([0-9]{4})", key)
        if number is not None:
            units[f"OCOR-DEV-REM-{number.group(1)}"] = unit_status
    lagging = []
    for entry in _array(tree.json(NCR_REGISTER).get("entries", [])):
        status = _string(_object(entry).get("status"))
        identifier = _string(entry.get("id"))
        unit = _string(entry.get("remediation_unit"))
        if not identifier.strip() or not status.strip() or (status == "IN_REMEDIATION" and not unit.strip()):
            raise ValidatorError("incomplete register entry")
        if status == "IN_REMEDIATION" and "MERGED" in units.get(unit, ""):
            lagging.append(identifier)
    lagging.sort()
    if lagging:
        check.add("in-remediation-with-merged-unit", f"{len(lagging)} entries, first {lagging[0]}, last {lagging[-1]}")
    return check


SNAPSHOT_CHECKS: tuple[tuple[str, Callable[[Tree], Check]], ...] = (
    ("S01", check_plan_parity),
    ("S02", check_requirement_universe),
    ("S03", check_state_satellites),
    ("S04", check_runner_config),
    ("S05", check_workflow_pins),
    ("S06", check_dependency_pins),
    ("S07", check_runtime_imports),
    ("S08", check_document_links),
    ("S09", check_fence_parity),
    ("S10", check_register_status),
)

# --------------------------------------------------------------------------- difference checks


@dataclass(frozen=True)
class Difference:
    repo: Path
    base: GitTree
    head: GitTree
    changes: tuple[tuple[str, str], ...]

    def added_lines(self, *paths: str) -> list[tuple[str, str]]:
        lines: list[tuple[str, str]] = []
        for status, path in self.changes:
            if status == "D" or (paths and not any(path == p or path.startswith(p + "/") for p in paths)):
                continue
            # The NUL-delimited name-status listing owns the path. Do not
            # infer it from quoted headers or from a line beginning with ++.
            patch = _git(self.repo, "diff", "--no-renames", "--no-ext-diff", "--no-textconv",
                         "--no-color", "--unified=0", self.base.ref, self.head.ref, "--", path)
            in_hunk = False
            for line in patch.split("\n"):
                if line.startswith("@@ "):
                    in_hunk = True
                elif in_hunk and line.startswith("+"):
                    lines.append((path, line[1:]))
        return lines


def difference(repo: Path, base_ref: str, head_ref: str) -> Difference:
    head = GitTree(repo, head_ref)
    base_tip = GitTree(repo, base_ref)
    base = GitTree(repo, _oid(_git(repo, "merge-base", base_tip.ref, head.ref)))
    fields = _fields(_git(repo, "diff", "--no-renames", "--name-status", "-z", base.ref, head.ref))
    if len(fields) % 2 or any(status not in {"A", "D", "M", "T"} for status in fields[::2]):
        raise ValidatorError("invalid Git diff listing")
    return Difference(repo, base, head, tuple(zip(fields[::2], fields[1::2], strict=True)))


def check_immutable_surfaces(diff: Difference) -> Check:
    check = Check("D01", "immutable inputs and approved baselines are untouched")
    for status, path in diff.changes:
        if path.startswith("inputs/"):
            check.add(path, f"change ({status}) under inputs/")
        elif status != "A" and (path.startswith(DOSSIER) or path == "docs/OCOR_LLD_v1.1.md"):
            check.add(path, f"approved baseline file changed ({status})")
    return check


def check_claims_unchanged(diff: Difference) -> Check:
    check = Check("D02", "fenced claims are the same at base and head")
    for path in CLAIM_FILES:
        before, after = claims_of(diff.base, path), claims_of(diff.head, path)
        for name in sorted(set(before) | set(after)):
            if name in before and name in after:
                changed = before[name] != after[name]
            else:
                # A claim that only appears or disappears keeps the fence if its value is the fenced one.
                present = after[name] if name in after else before[name]
                changed = present != EXPECTED_CLAIMS[name]
            if changed:
                check.add(f"{path}:{name}", f"{before.get(name)!r} at base, {after.get(name)!r} at head")
    before_fence, after_fence = _fence(diff.base), _fence(diff.head)
    if before_fence != after_fence:
        check.add(f"{METHODOLOGY}:evidence_fence", f"{before_fence!r} at base, {after_fence!r} at head")
    return check


def sealed_at_base(diff: Difference, path: str) -> bool:
    record_path = path if path.endswith(".json") else str(Path(path).with_suffix(".json"))
    text = diff.base.read(record_path)
    if text is None:
        return False
    record = _document(text, record_path)
    return _string(record.get("status", "")).startswith("SEALED")


def manifest_entries(tree: Tree, path: str) -> set[tuple[str, str, str]]:
    artifacts = _array(tree.json(path).get("artifacts"))
    entries = set()
    for item in artifacts:
        entry = _object(item)
        identity = (_string(entry.get("path")), _string(entry.get("sha256")), _string(entry.get("task_id")))
        if not all(part.strip() for part in identity):
            raise ValidatorError(f"{path}: empty manifest field")
        entries.add(identity)
    return entries


def check_sealed_evidence(diff: Difference) -> Check:
    check = Check("D03", "sealed evidence is append-only")
    for status, path in diff.changes:
        evidence, assurance = path.startswith("reports/evidence/"), path.startswith("reports/assurance/")
        if not (evidence or assurance) or status == "A":
            continue
        if path.endswith("/MANIFEST.json") and status != "D":
            lost = manifest_entries(diff.base, path) - manifest_entries(diff.head, path)
            for entry in sorted(lost)[:20]:
                check.add(f"{path}:{entry[0]}", "manifest entry present at base is absent or altered at head")
        elif status == "D":
            check.add(path, "evidence or assurance file deleted")
        elif sealed_at_base(diff, path):
            check.add(path, f"record sealed at base changed ({status})")
    return check


def check_out_of_repo_tools(diff: Difference) -> Check:
    check = Check("D04", "new evidence cites only tools versioned in the repository")
    for path, line in diff.added_lines("reports/evidence", "reports/assurance"):
        if not path.endswith(".json"):
            continue
        for tool in sorted(set(OUT_OF_REPO_TOOL.findall(line))):
            check.add(f"{path}:{tool}", "command or tool outside the repository")
    return check


def check_personal_data(diff: Difference) -> Check:
    check = Check("D05", "added lines carry no e-mail address and no personal home path")
    seen: set[str] = set()
    for path, line in diff.added_lines():
        kinds = []
        if any(EMAIL_EXEMPT.search(match) is None for match in EMAIL.findall(line)):
            kinds.append("e-mail address")
        if any(user not in HOME_EXEMPT for user in HOME_PATH.findall(line)):
            kinds.append("home path")
        for kind in kinds:
            key = f"{path}:{kind}"
            if key not in seen:
                seen.add(key)
                check.add(key, f"added line contains a personal {kind}")
    return check


def check_workflow_changes(diff: Difference) -> Check:
    check = Check("D06", "workflow lines added by the change keep the pinning rules")
    by_path: dict[str, list[str]] = {}
    for path, line in diff.added_lines(WORKFLOWS):
        by_path.setdefault(path, []).append(line)
    for path, lines in sorted(by_path.items()):
        for key, detail in dict(workflow_findings(path, lines)).items():
            check.add(key, detail)
    return check


def check_control_surfaces(diff: Difference) -> Check:
    check = Check("D07", "changes to control surfaces are listed")
    for status, path in diff.changes:
        if any(path.startswith(prefix) for prefix in CONTROL_SURFACES):
            check.add(path, f"control surface changed ({status})")
    return check


DIFFERENCE_CHECKS: tuple[tuple[str, Callable[[Difference], Check]], ...] = (
    ("D01", check_immutable_surfaces),
    ("D02", check_claims_unchanged),
    ("D03", check_sealed_evidence),
    ("D04", check_out_of_repo_tools),
    ("D05", check_personal_data),
    ("D06", check_workflow_changes),
    ("D07", check_control_surfaces),
)

# --------------------------------------------------------------------------- run and report


def execute(identifier: str, check_function: Callable[[Any], Check], subject: Any) -> Check:
    """Run one check; what it cannot read makes it NOT_EXECUTED, never PASS."""
    try:
        return check_function(subject)
    except (ValidatorError, KeyError, TypeError, ValueError, AttributeError, OSError,
            subprocess.SubprocessError, csv.Error, RecursionError, OverflowError) as exc:
        failed = Check(identifier, check_function.__name__.removeprefix("check_").replace("_", " "))
        failed.not_executed = f"{type(exc).__name__}: {exc}"
        return failed


def load_baseline(text: str | None) -> tuple[dict[str, str], dict[str, str]]:
    if text is None:
        return {}, {}
    document = _document(text, "baseline")
    if document.get("schema") != BASELINE_SCHEMA:
        raise ValidatorError("baseline has an unknown schema")
    if document.keys() - {"schema", "note", "analysed_commit", "modes", "accepted_findings"}:
        raise ValidatorError("unknown baseline fields")
    if "note" in document:
        _string(document["note"])
    if "analysed_commit" in document and not re.fullmatch(r"[a-f0-9]{40}", _string(document["analysed_commit"])):
        raise ValidatorError("invalid baseline commit")
    modes = {key: _string(value) for key, value in _object(document.get("modes", {})).items()}
    accepted = {key: _string(value) for key, value in _object(document.get("accepted_findings", {})).items()}
    identifiers = {key for key, _ in SNAPSHOT_CHECKS + DIFFERENCE_CHECKS}
    if modes.keys() - identifiers:
        raise ValidatorError("unknown baseline check")
    for key, reference in accepted.items():
        identifier, _, detail = key.partition(":")
        if identifier not in identifiers or not detail.strip() or not reference.strip():
            raise ValidatorError("invalid baseline finding or reference")
    if any(value not in (BLOCKING, ADVISORY) for value in modes.values()):
        raise ValidatorError("baseline modes must be BLOCKING or ADVISORY")
    return modes, accepted


def report(checks: Sequence[Check], modes: dict[str, str], accepted: dict[str, str], context: dict[str, str]) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    blocking_new = advisory_new = baselined = not_executed = 0
    for check in checks:
        mode = modes.get(check.id, BLOCKING if check.id in DEFAULT_BLOCKING else ADVISORY)
        findings = [
            {"baselined": item.key in accepted, "detail": item.detail, "key": item.key, "reference": accepted.get(item.key, "")}
            for item in check.findings
        ]
        new = sum(1 for item in findings if not item["baselined"])
        baselined += len(findings) - new
        if check.not_executed:
            status = "NOT_EXECUTED"
            not_executed += 1
        elif new:
            status = "FAIL"
            blocking_new += new if mode == BLOCKING else 0
            advisory_new += new if mode == ADVISORY else 0
        else:
            status = "BASELINED" if findings else "PASS"
        entries.append(
            {
                "findings": findings,
                "id": check.id,
                "mode": mode,
                "not_executed": check.not_executed,
                "status": status,
                "title": check.title,
            }
        )
    blocked = blocking_new > 0 or any(
        entry["status"] == "NOT_EXECUTED" and entry["mode"] == BLOCKING for entry in entries
    )
    return {
        "checks": entries,
        "context": context,
        "schema": SCHEMA,
        "status": "FAIL" if blocked else "PASS",
        "summary": {
            "advisory_new_findings": advisory_new,
            "baselined_findings": baselined,
            "blocking_new_findings": blocking_new,
            "checks": len(entries),
            "not_executed": not_executed,
        },
    }


def baseline_document(checks: Sequence[Check], commit: str, reference: str) -> dict[str, Any]:
    modes = {check.id: BLOCKING if check.id in DEFAULT_BLOCKING else ADVISORY for check in checks}
    for identifier in ("D01", "D02", "D03", "D04", "D05", "D06", "D07"):
        modes.setdefault(identifier, BLOCKING if identifier in DEFAULT_BLOCKING else ADVISORY)
    return {
        "accepted_findings": {item.key: reference for check in checks for item in check.findings},
        "analysed_commit": commit,
        "modes": dict(sorted(modes.items())),
        "note": (
            "Findings listed here were observed at analysed_commit and are registered, not accepted as correct: "
            "an entry leaves this file when its cause is removed. A mode changes only by a recorded decision."
        ),
        "schema": BASELINE_SCHEMA,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    baseline = parser.add_mutually_exclusive_group()
    source.add_argument("--root", type=Path, help="directory to read for the snapshot checks")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="git repository for revision reads (default: cwd)")
    source.add_argument("--head-ref", help="revision to examine; snapshot checks read it without a checkout")
    parser.add_argument("--base-ref", help="revision to compare with; enables the difference checks")
    baseline.add_argument("--baseline", type=Path, help="baseline file")
    baseline.add_argument("--baseline-ref", help=f"revision whose {BASELINE_PATH} is the baseline")
    baseline.add_argument("--write-baseline", type=Path, help="write a baseline with the current findings and exit")
    parser.add_argument("--reference", default="UNREGISTERED", help="reference recorded by --write-baseline")
    args = parser.parse_args(argv)
    try:
        if any(ref == "" for ref in (args.head_ref, args.base_ref, args.baseline_ref)):
            parser.error("revision cannot be empty")
        if args.base_ref and not args.head_ref:
            parser.error("--base-ref needs --head-ref")
        tree: Tree = GitTree(args.repo, args.head_ref) if args.head_ref else DirectoryTree(args.root)
        checks = [execute(identifier, function, tree) for identifier, function in SNAPSHOT_CHECKS]
        context = {"head": tree.ref if isinstance(tree, GitTree) else str(args.root)}
        if args.base_ref:
            diff = difference(args.repo, args.base_ref, args.head_ref)
            context["base"] = diff.base.ref
            checks.extend(execute(identifier, function, diff) for identifier, function in DIFFERENCE_CHECKS)
        if args.write_baseline is not None:
            if any(check.not_executed for check in checks):
                raise ValidatorError("cannot baseline incomplete checks")
            document = baseline_document(checks, context["head"], args.reference)
            if not isinstance(tree, GitTree):
                # A directory name is not an object ID.
                del document["analysed_commit"]
            load_baseline(json.dumps(document))
            args.write_baseline.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"baseline written: {len(document['accepted_findings'])} finding(s)")
            return 0
        baseline_text: str | None = None
        if args.baseline is not None:
            path = args.baseline.absolute()
            baseline_text = DirectoryTree(Path(path.anchor)).require(path.relative_to(path.anchor).as_posix())
        elif args.baseline_ref:
            baseline_text = GitTree(args.repo, args.baseline_ref).require(BASELINE_PATH)
        modes, accepted = load_baseline(baseline_text)
        result = report(checks, modes, accepted, context)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if result["status"] == "FAIL" else 0
    except (ValidatorError, OSError, UnicodeError) as exc:
        print(json.dumps({"error": str(exc), "schema": SCHEMA, "status": "NOT_EXECUTED"}, indent=2, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
