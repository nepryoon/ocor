"""Reproduce the REM-0038 guard comparison in a historical worktree.

Usage: guard_equivalence.py ROOT BASE. Requires full repository history.
Only the pinned normalisers and proofs run, never the campaign or its imports.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from types import ModuleType

GUARD = "reports/tests/test_kind_teardown_observation.py"
REVISION = "e92bdef52e6cc1b0b46f581557adbcba76cde78f"
GUARD_SHA256 = "e8b9eb37bdb25bd7e50c23265559bd19e85cbd43595b98c6fc09c7b481caeaa2"
MAIN = "9b4d3be8ec5bd785b02072a99037dd801b53d9a5"
OBSERVATION = "7cd5f7a30e04d1671fe122eff58dfb5f54fb58b0"
CAMPAIGN = "scripts/run_qualifying_campaign.py"
OBSERVER = "scripts/observe_kind_teardown.py"
TOOLING = ".github/workflows/ocor-tooling-bootstrap.yml"
CLOSURE = ".github/workflows/ocor-validation-closure.yml"
RCCAD = ".github/workflows/ocor-rccad.yml"


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args], cwd=root, timeout=30
    )


class ProofGit:
    """Bound the pinned guard's git show calls and ignore local replacement refs."""

    @staticmethod
    def check_output(cmd: list[str], *, text: bool) -> str:
        if cmd[:2] != ["git", "-C"] or cmd[3] != "show" or not text:
            raise ValueError("unexpected historical proof command")
        return git(Path(cmd[2]), "cat-file", "blob", cmd[4]).decode()


def pinned_proofs(root: Path) -> ModuleType:
    # Read the library from this tool's own history. Verify all bytes before
    # compiling only the two audited ranges, without importing worktree code.
    data = git(
        Path(__file__).resolve().parent, "cat-file", "blob", f"{REVISION}:{GUARD}"
    )
    if hashlib.sha256(data).hexdigest() != GUARD_SHA256:
        raise ValueError("historical guard digest mismatch")
    lines = data.splitlines(keepends=True)
    library = b"".join(lines[559:810] + lines[895:940])
    guard = ModuleType("historical_proofs")
    guard.__dict__.update(
        __file__=str(root / GUARD),
        ast=ast,
        hashlib=hashlib,
        Path=Path,
        subprocess=ProofGit,
    )
    exec(compile(library, GUARD, "exec", optimize=0), guard.__dict__)
    return guard


def mutations(
    g: ModuleType, current: dict[str, str]
) -> tuple[list[tuple[str, dict[str, str]]], list[tuple[str, dict[str, str]]]]:
    campaign, tooling, closure, rccad = (
        current[p] for p in (CAMPAIGN, TOOLING, CLOSURE, RCCAD)
    )
    constant, placeholders = g.REM0038_CONSTANT, g.REM0038_PLACEHOLDERS
    limit, doc = g.REM0042_LIMIT[0], g.REM0042_DOCSTRING[0]
    added, base = g.REM0037_GUARD_COMMAND
    stack = '        raise CampaignError("mandatory stack disappeared")\n'
    extra = "          OCOR_LOCAL_EXTRA_PASSWORD=x \\\n"
    module = "reports/tests/test_local_lane_campaign.py"
    negative = [  # the 34 negative cases of the current module, reproduced verbatim
        (
            "REM-0038 campaign: MANDATORY_CONTAINERS 16",
            {
                CAMPAIGN: campaign.replace(
                    "MANDATORY_CONTAINERS = 15", "MANDATORY_CONTAINERS = 16", 1
                )
            },
        ),
        (
            "REM-0038 campaign: another constant",
            {
                CAMPAIGN: campaign.replace(
                    constant, constant + "EXTRA_CONTAINERS = 1\n", 1
                )
            },
        ),
        (
            "REM-0038 campaign: limit constant",
            {
                CAMPAIGN: campaign.replace(
                    "FULL_SUITE_LIMIT_SECONDS = 5400",
                    "FULL_SUITE_LIMIT_SECONDS = 6000",
                    1,
                )
            },
        ),
        (
            "REM-0038 campaign: another function changed",
            {
                CAMPAIGN: campaign.replace(
                    stack, stack.replace("disappeared", "vanished"), 1
                )
            },
        ),
        (
            "REM-0038 campaign: another function added",
            {CAMPAIGN: campaign + "\n\ndef extra_gate() -> None:\n    return None\n"},
        ),
        (
            "REM-0038 campaign: inventory check weakened",
            {
                CAMPAIGN: campaign.replace(
                    "if len(initial) != MANDATORY_CONTAINERS:",
                    "if len(initial) < MANDATORY_CONTAINERS:",
                    1,
                )
            },
        ),
        (
            "REM-0038 campaign: constant used elsewhere",
            {
                CAMPAIGN: campaign.replace(
                    "PART_LIMIT_SECONDS = 2700",
                    "PART_LIMIT_SECONDS = 180 * MANDATORY_CONTAINERS",
                    1,
                )
            },
        ),
        (
            "REM-0038 campaign: literal 11 kept in main",
            {
                CAMPAIGN: campaign.replace(
                    "if len(initial) != MANDATORY_CONTAINERS:",
                    "if len(initial) != 11:",
                    1,
                )
            },
        ),
        (
            "REM-0038 workflow: one more placeholder line",
            {TOOLING: tooling.replace(placeholders, placeholders + extra, 1)},
        ),
        (
            "REM-0038 workflow: placeholder missing",
            {
                TOOLING: tooling.replace(
                    placeholders, placeholders.split("\n")[0] + "\n", 1
                )
            },
        ),
        (
            "REM-0038 workflow: placeholder duplicated",
            {TOOLING: tooling.replace(placeholders, placeholders * 2, 1)},
        ),
        (
            "REM-0038 workflow: placeholders in another workflow",
            {RCCAD: rccad + placeholders},
        ),
        (
            "REM-0038 workflow: other tooling line",
            {
                TOOLING: tooling.replace(
                    "docker compose -f deploy/bootstrap/compose.yaml config --quiet",
                    "docker compose -f deploy/bootstrap/compose.yaml config",
                    1,
                )
            },
        ),
        (
            "REM-0042: limit 5401",
            {CAMPAIGN: campaign.replace(limit, "FULL_SUITE_LIMIT_SECONDS = 5401\n", 1)},
        ),
        (
            "REM-0042: limit back to 4500 with the 90-minute docstring",
            {CAMPAIGN: campaign.replace(limit, g.REM0042_LIMIT[1], 1)},
        ),
        (
            "REM-0042: 90-minute docstring missing",
            {CAMPAIGN: campaign.replace(doc, g.REM0042_DOCSTRING[1], 1)},
        ),
        (
            "REM-0042: docstring wording changed",
            {
                CAMPAIGN: campaign.replace(
                    doc, doc.replace("stopping on", "halting on"), 1
                )
            },
        ),
        (
            "REM-0042: limit duplicated",
            {CAMPAIGN: campaign.replace(limit, limit + limit, 1)},
        ),
        (
            "REM-0042: limit as an expression",
            {
                CAMPAIGN: campaign.replace(
                    limit, "FULL_SUITE_LIMIT_SECONDS = 90 * 60\n", 1
                )
            },
        ),
        (
            "REM-0042: notification threshold",
            {
                CAMPAIGN: campaign.replace(
                    "PO_DECISION_THRESHOLD_SECONDS = 3600",
                    "PO_DECISION_THRESHOLD_SECONDS = 4500",
                    1,
                )
            },
        ),
        (
            "REM-0042: part limit",
            {
                CAMPAIGN: campaign.replace(
                    "PART_LIMIT_SECONDS = 2700", "PART_LIMIT_SECONDS = 3240", 1
                )
            },
        ),
        (
            "REM-0042: part rebalance",
            {
                CAMPAIGN: campaign.replace(
                    "PART_REBALANCE_SECONDS = 1800", "PART_REBALANCE_SECONDS = 2160", 1
                )
            },
        ),
        (
            "REM-0042: observer timeout margin",
            {
                CAMPAIGN: campaign.replace(
                    "default=FULL_SUITE_LIMIT_SECONDS + 60",
                    "default=FULL_SUITE_LIMIT_SECONDS + 120",
                    1,
                )
            },
        ),
        (
            "REM-0042: deadline message",
            {
                CAMPAIGN: campaign.replace(
                    'f"{limit // 60}-minute campaign limit reached"',
                    'f"{limit // 60}-minute limit reached"',
                    1,
                )
            },
        ),
        (
            "REM-0042: another constant",
            {
                CAMPAIGN: campaign.replace(
                    limit, limit + "EXTRA_LIMIT_SECONDS = 5400\n", 1
                )
            },
        ),
        ("REM-0037: module missing", {CLOSURE: closure.replace(added, base, 1)}),
        (
            "REM-0037: module duplicated",
            {
                CLOSURE: closure.replace(
                    added, added.replace(module, module + " " + module), 1
                )
            },
        ),
        (
            "REM-0037: module first",
            {
                CLOSURE: closure.replace(
                    added,
                    added.replace(
                        "reports/tests/test_ci_fuseki_archive.py " + module,
                        module + " reports/tests/test_ci_fuseki_archive.py",
                    ),
                    1,
                )
            },
        ),
        (
            "REM-0037: another module added",
            {
                CLOSURE: closure.replace(
                    added,
                    added.replace(module, module + " reports/tests/test_extra.py"),
                    1,
                )
            },
        ),
        (
            "REM-0037: selection flag added",
            {
                CLOSURE: closure.replace(
                    added, added.replace(module, module + " -k not_slow"), 1
                )
            },
        ),
        (
            "REM-0037: tee log changed",
            {
                CLOSURE: closure.replace(
                    added, added.replace("ci_guards.log", "ci_guards_lanes.log"), 1
                )
            },
        ),
        (
            "REM-0037: junit path changed",
            {
                CLOSURE: closure.replace(
                    "--junitxml=reports/tests/guards_junit.xml",
                    "--junitxml=reports/tests/lanes_junit.xml",
                    1,
                )
            },
        ),
        (
            "REM-0037: module run in a second step",
            {
                CLOSURE: closure.replace(
                    g.REM0037_GUARD_STEP,
                    "      - name: Lane guard\n        run: pytest "
                    + module
                    + "\n\n"
                    + g.REM0037_GUARD_STEP,
                    1,
                )
            },
        ),
        ("REM-0037: module in another workflow", {RCCAD: rccad + "# " + module + "\n"}),
    ]
    # Divergence probes: cases where G_old and the candidates differ by construction.
    moved_tooling = tooling.replace(placeholders, "", 1)
    probes = [
        (
            "relocation: REM-0038 constant moved to the end of the module",
            {CAMPAIGN: campaign.replace(constant, "", 1) + "\n" + constant},
        ),
        (
            "relocation: REM-0038 placeholders moved after the rendering command",
            {
                TOOLING: moved_tooling.replace(
                    "docker compose -f deploy/bootstrap/compose.yaml config --quiet\n",
                    "docker compose -f deploy/bootstrap/compose.yaml config --quiet\n"
                    + placeholders,
                    1,
                )
            },
        ),
        (
            "comment only: REM-0038 constant comment reworded",
            {
                CAMPAIGN: campaign.replace(
                    "# plus Temporal, its PostgreSQL",
                    "# plus Temporal, the PostgreSQL",
                    1,
                )
            },
        ),
        (
            "comment only: a comment appended to the campaign module",
            {CAMPAIGN: campaign + "# note\n"},
        ),
    ]
    return negative, probes


def constants(source: str, *, dump: bool = False) -> dict[str, str]:
    return {
        target.id: ast.dump(node.value) if dump else ast.unparse(node.value)
        for node in ast.parse(source).body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
        and target.id
        in {"WINDOW_SECONDS", "POLL_SECONDS", "SAMPLE_SECONDS", "KIND_BINARY"}
    }


def observer_ok(before: str, current: str) -> bool:
    timeouts = {
        ast.unparse(k.value)
        for node in ast.walk(ast.parse(current))
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "run_probe"
        for k in node.keywords
        if k.arg == "timeout"
    }
    return constants(before, dump=True) == constants(
        current, dump=True
    ) and timeouts == {"10"}


def failures(guard: ModuleType, overrides: dict[str, str]) -> list[str]:
    failed = []
    try:
        guard.bootstrap_probe_proof(unittest.TestCase(), overrides)
    except AssertionError:
        failed.append("main-9b4d3be")
    try:
        guard.observation_only_proof(overrides)
    except AssertionError:
        failed.append("ast-7cd5f7a")
    return sorted(failed)


def report(root: Path, ref: str) -> dict[str, object]:
    if (root / GUARD).resolve() != root / GUARD:
        raise ValueError("unexpected historical guard path")
    guard = pinned_proofs(root)
    baseline = (
        git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        .decode()
        .strip()
    )
    workflows = sorted(
        str(p.relative_to(root)) for p in (root / ".github/workflows").glob("*.yml")
    )
    paths = [*workflows, CAMPAIGN, OBSERVER]
    expected = (
        git(root, "ls-tree", "-z", "--name-only", "-r", baseline, ".github/workflows")
        .decode()
        .split("\0")
    )
    if (
        sorted(p for p in expected if p.endswith(".yml") and p.count("/") == 2)
        != workflows
    ):
        raise ValueError("workflow inventory differs from baseline")
    if not {TOOLING, CLOSURE, RCCAD} <= set(workflows):
        raise ValueError("missing historical workflow")
    for path in paths:
        local = root / path
        if not local.is_file() or local.resolve() != local:
            raise ValueError(f"expected regular file: {path}")
    current = {p: (root / p).read_text(encoding="utf-8") for p in paths}
    base = {p: git(root, "cat-file", "blob", f"{baseline}:{p}").decode() for p in paths}
    negative, probes = mutations(guard, current)
    for label, overrides in negative + probes:
        if any(current[p] == text for p, text in overrides.items()):
            raise ValueError(f"ineffective mutation: {label}")

    same_observer = observer_ok(base[OBSERVER], current[OBSERVER])
    original_tree = ast.dump(ast.parse(base[CAMPAIGN]))

    def candidates(files: dict[str, str]) -> tuple[bool, bool]:
        if not same_observer or any(files[p] != base[p] for p in workflows):
            return False, False
        return files[CAMPAIGN] == base[CAMPAIGN], ast.dump(
            ast.parse(files[CAMPAIGN])
        ) == original_tree

    byte_ok, tree_ok = candidates(current)
    rows: list[dict[str, object]] = []
    for label, overrides in negative + probes:
        failed = failures(guard, overrides)
        same_bytes, same_tree = candidates(current | overrides)
        rows.append(
            {
                "case": label,
                "G_old_failed_proofs": failed,
                "G_old_rejects": bool(failed),
                "G_bytes_rejects": not same_bytes,
                "G_ast_rejects": not same_tree,
            }
        )
    n = len(negative)
    return {
        "repository_head": git(root, "rev-parse", "HEAD").decode().strip(),
        "new_baseline": baseline,
        "guarded_paths_identical_head_vs_B": {
            p: hashlib.sha256(current[p].encode()).hexdigest()
            for p in paths
            if current[p] == base[p]
        },
        "guarded_paths_differing_head_vs_B": sorted(
            p for p in paths if current[p] != base[p]
        ),
        "G_old_on_B_contents": failures(guard, base) or "PASS",
        "G_bytes_on_head": byte_ok,
        "G_ast_on_head": tree_ok,
        "observer_constants": {
            rev: constants(git(root, "cat-file", "blob", f"{rev}:{OBSERVER}").decode())
            for rev in (MAIN, OBSERVATION, ref)
        },
        "cases": rows,
        "summary": {
            "negative_cases": n,
            **{
                f"rejected_by_G_{kind}": sum(
                    bool(r[f"G_{kind}_rejects"]) for r in rows[:n]
                )
                for kind in ("old", "bytes", "ast")
            },
            "divergence_probes": [
                {k: v for k, v in row.items() if k != "G_old_failed_proofs"}
                for row in rows[n:]
            ],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("base")
    args = parser.parse_args()
    try:
        print(
            json.dumps(report(args.root.resolve(), args.base), indent=2, sort_keys=True)
        )
    except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
