"""Reproduce the REM-0038 guard comparison in a historical worktree.

Usage: guard_equivalence.py ROOT BASE. Requires full repository history.
Only the pinned normalisers and proofs run, never the campaign or its imports.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess as _subprocess
import sys
import unittest
from collections.abc import Callable
from pathlib import Path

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
    return _subprocess.check_output(
        ["git", "--no-replace-objects", *args], cwd=root, timeout=30
    )


class ProofGit:
    """Bound the pinned guard's git show calls and ignore local replacement refs."""

    @staticmethod
    def check_output(cmd: list[str], *, text: bool) -> str:
        if cmd[:2] != ["git", "-C"] or cmd[3] != "show" or not text:
            raise ValueError("unexpected historical proof command")
        return git(Path(cmd[2]), "cat-file", "blob", cmd[4]).decode()


# The copied historical proofs resolve `subprocess` as a module global.
subprocess = ProofGit


AUDITED_LINES = ((559, 810), (896, 940))  # 1-based, inclusive: the two audited ranges


def historical_statements(data: bytes) -> list[ast.stmt]:
    lines = data.splitlines(keepends=True)
    fragment = b"".join(
        line for start, end in AUDITED_LINES for line in lines[start - 1 : end]
    )
    return ast.parse(fragment).body


def statement_key(node: ast.stmt) -> str:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return node.name
    if (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    ):
        return node.targets[0].id
    raise ValueError(f"unexpected historical statement: {type(node).__name__}")


def copied_statements(names: set[str]) -> dict[str, ast.stmt]:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    return {
        statement_key(node): node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Assign))
        and statement_key(node) in names
    }



SCOPE_STEP = '      - name: Reject immutable-path and task-ledger regressions\n'
SCOPE_ANCHOR = '      - name: Acquire official checksum-pinned Kubernetes qualification tools\n'


def move_scope_gate_before_provisioning(text):  # type: ignore[no-untyped-def]
    """The 0049 integration CI repair: the aggregator's scope step, byte for byte, moves before
    the first worktree writer (qualification tools, SDK build, stack provisioning)."""
    start = text.index(SCOPE_STEP)
    end = text.index('      - name: Validate language policy (DEC-212)\n', start)
    block, rest = text[start:end], text[:start] + text[end:]
    anchors = [i for i in range(len(rest)) if rest.startswith(SCOPE_ANCHOR, i)]
    assert len(anchors) == 2, 'aggregator anchor not unique'
    return rest[:anchors[1]] + block + rest[anchors[1]:]


def normalize_rem0034_secret_scanner(path, before, after):  # type: ignore[no-untyped-def]
    """PO 2026-10-15: recognise only the exact REM-0034 secret-scanner delta.

    Preserve the historical invariant for every other byte. The complete added
    block (including the three authority entries and every fail-closed check) is
    digest-bound; arbitrary secret-scanner edits still fail this guard.
    """
    if path != '.github/workflows/ocor-supply-chain.yml' or before == after:
        return after
    marker = '          # This append-only authority'
    if marker not in after:
        return after
    start, end = after.index(marker), after.index('          lock_path =')
    delta = after[start:end]
    assert hashlib.sha256(delta.encode()).hexdigest() == '73da96ea208ca68a1d39d7b7a421b1776b046dea0ce56d7481d970c5a3d39fed'
    old_start, old_end = before.index('          secret_findings: list'), before.index('          lock_path =')
    normalized = after[:start] + before[old_start:old_end] + after[end:]
    summary = '          if suspended_findings:\n              summary["suspended_findings"] = suspended_findings\n'
    assert normalized.count(summary) == 1
    assert normalized.count('      OCOR_SCANNER_VERSION: 1.1.0\n') == 1
    return normalized.replace(summary, '').replace('      OCOR_SCANNER_VERSION: 1.1.0\n', '      OCOR_SCANNER_VERSION: 1.0.0\n')


def retire_integrated_0049_pin(text):  # type: ignore[no-untyped-def]
    """Exact PO-authorised delta after 0049 integration; no gate is normalised away.

    CANDIDATE-INTEGRATION-STATE-FREEZE (2026-10-14): both runners qualify
    github.sha with the same harness, partitions, artifact paths and union gate.
    Each old fragment must occur exactly the declared number of times.
    """
    checkout = '''      - name: Checkout immutable TEST-INFRA-006 candidate (independent GO; integration pending)
        uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
        with:
          ref: beab1b4cc16d0678ce5554fcebd6495b328f5342
          path: .ocor/candidate-0049
          persist-credentials: false

'''
    candidate_sync = '''      - name: Synchronize complete candidate environment
        working-directory: .ocor/candidate-0049/ocor-runtime
        run: uv sync --frozen --extra test --extra lint

'''
    current_sync = candidate_sync.replace('complete candidate', 'locked runtime').replace('.ocor/candidate-0049/', '')
    changes = [
        (checkout, '', 2),
        (candidate_sync, '', 1),  # part already synchronises the current runtime
        (candidate_sync, current_sync, 1),  # stackless aggregator
        ('    # A passing run exercises the guard; it does not accept the candidate\'s integration.',
         '    # TEST-INFRA-006 remains mandatory; 0049 is integrated and qualified at github.sha.', 1),
        ('working-directory: .ocor/candidate-0049/ocor-runtime/sdk/typescript',
         'working-directory: ocor-runtime/sdk/typescript', 1),
        ('Run this part of the immutable candidate FULL suite with TEST-INFRA-005 and 006',
         'Run this part of the current FULL suite with TEST-INFRA-005 and 006', 1),
        ('.ocor/candidate-0049/ocor-runtime/.venv/bin/python scripts/run_qualifying_campaign.py',
         'ocor-runtime/.venv/bin/python scripts/run_qualifying_campaign.py', 2),
        ('--repository .ocor/candidate-0049 --expected-head beab1b4cc16d0678ce5554fcebd6495b328f5342',
         '--repository . --expected-head "${{ github.sha }}"', 2),
        ('Teardown candidate-owned resources and the disposable stack',
         'Teardown test-owned resources and the disposable stack', 1),
        ('Aggregate candidate parts and prove their union equals pytest --collect-only on the candidate',
         'Aggregate current-revision parts and prove their union equals pytest --collect-only on the same HEAD', 1),
        ('Upload candidate guard execution (not an evidence seal)',
         'Upload current-revision guard execution (not an evidence seal)', 1),
    ]
    for old, new, count in changes:
        # The first synchronization is redundant in the part, the second is
        # retained on the current revision in the stackless aggregator.
        expected = 2 if old == candidate_sync and new == '' else count
        assert text.count(old) == expected, 'Unexpected retirement source: ' + old[:90]
        text = text.replace(old, new, count)
    return text


REM0038_CONSTANT = (
    '# Every service of deploy/bootstrap/compose.yaml: the eleven original containers\n'
    '# plus Temporal, its PostgreSQL, its admin-tools and SeaweedFS (OCOR-DEV-REM-0038).\n'
    'MANDATORY_CONTAINERS = 15\n'
)
REM0038_PLACEHOLDERS = (
    '          OCOR_LOCAL_SEAWEEDFS_PASSWORD=x \\\n'
    '          OCOR_LOCAL_TEMPORAL_POSTGRES_PASSWORD=x \\\n'
)


def normalize_rem0038_campaign(text):  # type: ignore[no-untyped-def]
    """PO REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26), option 1: exact delta of REM-0038.

    OCOR-DEV-0060-BA-SELECTED-COMPONENTS (2026-10-26) adds Temporal, its PostgreSQL, its
    admin-tools and SeaweedFS to the bootstrap stack, so the campaign requires 15 mandatory
    containers. Only the constant and its two uses (the inventory check in main and the
    diagnostic stats in observe_health_event) return to the baseline literal 11; each
    fragment must occur exactly once and no other use of the constant may remain.
    """
    changes = [
        (REM0038_CONSTANT, ''),
        ('*ids[:MANDATORY_CONTAINERS]])', '*ids[:11]])'),
        ('        if len(initial) != MANDATORY_CONTAINERS:\n'
         '            raise CampaignError(f"expected {MANDATORY_CONTAINERS} mandatory containers, found {len(initial)}")\n',
         '        if len(initial) != 11:\n'
         '            raise CampaignError(f"expected 11 mandatory containers, found {len(initial)}")\n'),
    ]
    for old, new in changes:
        assert text.count(old) == 1, 'Unexpected REM-0038 source: ' + old[:90]
        text = text.replace(old, new, 1)
    assert 'MANDATORY_CONTAINERS' not in text, 'Unexpected REM-0038 source: MANDATORY_CONTAINERS'
    return text


REM0042_DOCSTRING = (
    '"""Run the complete runtime suite, stopping on stack failure or the governed 90-minute full-suite limit.\n',
    '"""Run the complete runtime suite, stopping on stack failure or the governed 75-minute full-suite limit.\n',
)
REM0042_LIMIT = ('FULL_SUITE_LIMIT_SECONDS = 5400\n', 'FULL_SUITE_LIMIT_SECONDS = 4500\n')


def normalize_rem0042_campaign(text):  # type: ignore[no-untyped-def]
    """PO LOCAL-FULL-SUITE-CAP-90 (2026-10-26) as amended by LOCAL-FULL-SUITE-CAP-90-AMENDMENT
    (2026-10-26), point 3, under REM-0038-CAMPAIGN-GUARD-ADMISSION condition a: exact delta of
    OCOR-DEV-REM-0042. Only FULL_SUITE_LIMIT_SECONDS (5400) and the module docstring (90-minute)
    return to the baseline 4500 and 75-minute; each fragment must occur exactly once."""
    for old, new in (REM0042_DOCSTRING, REM0042_LIMIT):
        assert text.count(old) == 1, 'Unexpected REM-0042 source: ' + old[:90]
        text = text.replace(old, new, 1)
    return text


def normalize_rem0038_workflow(path, after):  # type: ignore[no-untyped-def]
    """Same decision: only the two Compose-rendering placeholders of the tooling workflow."""
    if path != '.github/workflows/ocor-tooling-bootstrap.yml':
        return after
    assert after.count(REM0038_PLACEHOLDERS) == 1, 'Workflow drift: ' + path
    return after.replace(REM0038_PLACEHOLDERS, '', 1)


REM0037_GUARD_STEP = '      - name: Execute conditional report guards and campaign supervisor tests\n'
REM0037_GUARD_COMMAND = (
    'reports/tests/test_ci_fuseki_archive.py reports/tests/test_local_lane_campaign.py | tee reports/tests/ci_guards.log\n',
    'reports/tests/test_ci_fuseki_archive.py | tee reports/tests/ci_guards.log\n',
)


def normalize_rem0037_workflow(path, after):  # type: ignore[no-untyped-def]
    """LOCAL-SUITE-SPLIT-REACTIVATION (2026-10-26), point 6, under REM-0038-CAMPAIGN-GUARD-ADMISSION
    condition a: exact delta of OCOR-DEV-REM-0037. Only the lane guard module appended to the
    validation-closure guard command returns to the baseline command; the module must occur
    exactly once in that workflow and the command fragment exactly once."""
    if path != '.github/workflows/ocor-validation-closure.yml':
        return after
    added, baseline = REM0037_GUARD_COMMAND
    assert after.count(added) == 1, 'Workflow drift: ' + path
    assert after.count('test_local_lane_campaign') == 1, 'Workflow drift: ' + path
    return after.replace(added, baseline, 1)


def assert_governed_workflow(path, before, after):  # type: ignore[no-untyped-def]
    """Accept only the PO's exact pin lifecycle/N update and scope-gate reorder."""
    if path == '.github/workflows/ocor-delivery-activation.yml':
        before = move_scope_gate_before_provisioning(before)  # type: ignore[no-untyped-call]
    if path == '.github/workflows/ocor-validation-closure.yml':
        prefix, suffix = before.split('  conditional-infrastructure-0049-part:', 1)
        assert suffix.count('a0ee43d4e502f3589cd857cfec4238eab13fe8e7') == 4
        suffix = suffix.replace('a0ee43d4e502f3589cd857cfec4238eab13fe8e7',
                                'beab1b4cc16d0678ce5554fcebd6495b328f5342')
        suffix = suffix.replace('matrix.part }}/4', 'matrix.part }}/5')
        suffix = suffix.replace('part: [1, 2, 3, 4]', 'part: [1, 2, 3, 4, 5]')
        suffix = suffix.replace('--shard-count 4', '--shard-count 5')
        before = prefix + '  conditional-infrastructure-0049-part:' + suffix
        before = retire_integrated_0049_pin(before)  # type: ignore[no-untyped-call]
    after = normalize_rem0034_secret_scanner(path, before, normalize_rem0038_workflow(path, normalize_rem0037_workflow(path, after)))  # type: ignore[no-untyped-call]
    assert before == after, 'Workflow drift: ' + path


def observation_only_proof(overrides=None):  # type: ignore[no-untyped-def]
    """Reproducible AST comparison to the last unqualified CI source.

    Normalisation removes only the three newly exported diagnostic fields and
    unwraps the latency recorder back to subprocess.run; every call argument
    remains in the AST, including the ten-second timeout and check flag.
    """
    root = Path(__file__).resolve().parents[2]
    baseline = '7cd5f7a30e04d1671fe122eff58dfb5f54fb58b0'

    def source(path, old=False):  # type: ignore[no-untyped-def]
        if old:
            return subprocess.check_output(['git', '-C', str(root), 'show', baseline + ':' + path], text=True)
        return (overrides or {}).get(path, (root / path).read_text())

    class DiagnosticsOnly(ast.NodeTransformer):
        def visit_Call(self, node):  # type: ignore[no-untyped-def]
            self.generic_visit(node)
            if ast.unparse(node.func) == 'kind_observer.run_probe':
                node.func = ast.parse('subprocess.run', mode='eval').body
            return node

        def visit_Dict(self, node):  # type: ignore[no-untyped-def]
            self.generic_visit(node)
            if any(isinstance(k, ast.Constant) and k.value == 'removals' for k in node.keys):
                retained = [(k, v) for k, v in zip(node.keys, node.values, strict=True)
                            if not (isinstance(k, ast.Constant) and k.value in {'remover_observations', 'probe_observations', 'bootstrap_recoveries'})]
                node.keys = [k for k, _ in retained]
                node.values = [v for _, v in retained]
            return node

    path = 'scripts/run_qualifying_campaign.py'
    before, after = ast.parse(source(path, True)), ast.parse(normalize_rem0038_campaign(normalize_rem0042_campaign(source(path))))  # type: ignore[no-untyped-call]
    before_functions = {n.name: n for n in before.body if isinstance(n, ast.FunctionDef)}
    after_functions = {n.name: n for n in after.body if isinstance(n, ast.FunctionDef)}
    results = {}
    for name, node in before_functions.items():
        if name == 'observe_health_event':
            continue  # diagnostic child only, never consumed by gates
        previous = ast.dump(node, include_attributes=False)
        current = ast.dump(DiagnosticsOnly().visit(after_functions[name]), include_attributes=False)
        assert previous == current, 'Execution-affecting AST drift: ' + name
        results[name] = {'before_sha256': hashlib.sha256(previous.encode()).hexdigest(),
                         'after_sha256': hashlib.sha256(current.encode()).hexdigest(), 'identical': True}
    def assignments(tree):  # type: ignore[no-untyped-def]
        return ast.dump(ast.Module(body=[n for n in tree.body if isinstance(n, ast.Assign)], type_ignores=[]), include_attributes=False)
    assert assignments(before) == assignments(after), 'Campaign constants drift'  # type: ignore[no-untyped-call]
    for variable in ('WINDOW_SECONDS', 'POLL_SECONDS', 'SAMPLE_SECONDS'):
        def value(old):  # type: ignore[no-untyped-def]
            tree = ast.parse(source('scripts/observe_kind_teardown.py', old))  # type: ignore[no-untyped-call]
            return next(ast.dump(n.value) for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == variable for t in n.targets))
        assert value(True) == value(False), variable + ' drift'  # type: ignore[no-untyped-call]
    workflows = {}
    for p in sorted((root / '.github/workflows').glob('*.yml')):
        relative = str(p.relative_to(root))
        assert_governed_workflow(relative, source(relative, True), source(relative))  # type: ignore[no-untyped-call]
        workflows[relative] = hashlib.sha256(p.read_bytes()).hexdigest()
    return {'baseline': baseline, 'functions': results, 'workflows_unchanged': workflows,
            'campaign_constants_identical': True, 'window_poll_sample_identical': True,
            'normalisation': 'Only latency wrapper and two diagnostic export fields removed from AST. Workflows require the exact PO-authorised 0049 pin and N=5 delta; all other bytes, timers and gates identical.',
            'authorised_workflow_delta': 'REM-0017-CI-0049-RELAY-PROBE-REMEDIATION (2026-10-14): beab1b4 pin, five deterministic parts; 0049 integration CI repair: delivery-activation scope gate moved byte-identically before the first worktree writer; REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26): two tooling Compose-rendering placeholders; LOCAL-SUITE-SPLIT-REACTIVATION (2026-10-26) point 6: the REM-0037 lane guard module in the validation-closure guard command',
            'authorised_campaign_delta': 'REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26): MANDATORY_CONTAINERS = 15 and its two uses normalised back to 11'}
def bootstrap_probe_proof(case, overrides=None):  # type: ignore[no-untyped-def]
    """Body of the CI-0049-KIND-BOOTSTRAP-EXEC-PROBE proof; ``overrides`` replaces file text
    so that the negative cases of REM-0038-CAMPAIGN-GUARD-ADMISSION run the same checks."""
    root = Path(__file__).resolve().parents[2]

    def read(path):  # type: ignore[no-untyped-def]
        return (overrides or {}).get(path, (root / path).read_text())

    baseline = '9b4d3be8ec5bd785b02072a99037dd801b53d9a5'

    def old(path):  # type: ignore[no-untyped-def]
        return subprocess.check_output(['git', '-C', str(root), 'show', baseline + ':' + path], text=True)

    class DropExport(ast.NodeTransformer):
        def visit_Dict(self, node):  # type: ignore[no-untyped-def]
            self.generic_visit(node)
            keep = [(k, v) for k, v in zip(node.keys, node.values, strict=True)
                    if not (isinstance(k, ast.Constant) and k.value == 'bootstrap_recoveries')]
            node.keys, node.values = [k for k, _ in keep], [v for _, v in keep]
            return node

    path = 'scripts/run_qualifying_campaign.py'
    before = ast.dump(ast.parse(old(path)), include_attributes=False)  # type: ignore[no-untyped-call]
    after = ast.dump(DropExport().visit(ast.parse(normalize_rem0038_campaign(normalize_rem0042_campaign(read(path))))), include_attributes=False)  # type: ignore[no-untyped-call]
    case.assertEqual(before, after)
    case.assertNotEqual(old(path), read(path))  # type: ignore[no-untyped-call]

    def constants(text):  # type: ignore[no-untyped-def]
        tree = ast.parse(text)
        return {t.id: ast.dump(n.value) for n in tree.body if isinstance(n, ast.Assign)
                for t in n.targets if isinstance(t, ast.Name)
                and t.id in {'WINDOW_SECONDS', 'POLL_SECONDS', 'SAMPLE_SECONDS', 'KIND_BINARY'}}
    observer = 'scripts/observe_kind_teardown.py'
    case.assertEqual(constants(old(observer)), constants((root / observer).read_text()))  # type: ignore[no-untyped-call]
    timeouts = {ast.unparse(k.value) for n in ast.walk(ast.parse((root / observer).read_text()))
                if isinstance(n, ast.Call) and ast.unparse(n.func) == 'run_probe'
                for k in n.keywords if k.arg == 'timeout'}
    case.assertEqual(timeouts, {'10'})
    for workflow in sorted((root / '.github/workflows').glob('*.yml')):
        path = str(workflow.relative_to(root))
        before = old(path)  # type: ignore[no-untyped-call]
        if path == '.github/workflows/ocor-validation-closure.yml':
            before = retire_integrated_0049_pin(before)  # type: ignore[no-untyped-call]
        after = normalize_rem0034_secret_scanner(path, before, normalize_rem0038_workflow(path, normalize_rem0037_workflow(path, read(path))))  # type: ignore[no-untyped-call]
        case.assertEqual(before, after, workflow.name)


def pinned_proofs(root: Path) -> tuple[Callable[..., None], Callable[..., None]]:
    # Read the pinned historical guard from this tool's own history, verify every
    # byte, and check that the definitions copied below are identical to it before
    # running them. Nothing is executed from the blob: the code that runs is the
    # source reviewed in this file.
    data = git(
        Path(__file__).resolve().parent, "cat-file", "blob", f"{REVISION}:{GUARD}"
    )
    if hashlib.sha256(data).hexdigest() != GUARD_SHA256:
        raise ValueError("historical guard digest mismatch")
    expected = {statement_key(node): node for node in historical_statements(data)}
    copied = copied_statements(set(expected))
    if set(copied) != set(expected):
        raise ValueError("historical statement inventory mismatch")
    for name, node in expected.items():
        if ast.dump(node, include_attributes=False) != ast.dump(
            copied[name], include_attributes=False
        ):
            raise ValueError(f"historical statement differs: {name}")
    # The copied proofs derive the repository root from __file__.
    globals()["__file__"] = str(root / GUARD)
    return bootstrap_probe_proof, observation_only_proof




def mutations(
    current: dict[str, str],
) -> tuple[list[tuple[str, dict[str, str]]], list[tuple[str, dict[str, str]]]]:
    campaign, tooling, closure, rccad = (
        current[p] for p in (CAMPAIGN, TOOLING, CLOSURE, RCCAD)
    )
    constant, placeholders = REM0038_CONSTANT, REM0038_PLACEHOLDERS
    limit, doc = REM0042_LIMIT[0], REM0042_DOCSTRING[0]
    added, base = REM0037_GUARD_COMMAND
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
            {CAMPAIGN: campaign.replace(limit, REM0042_LIMIT[1], 1)},
        ),
        (
            "REM-0042: 90-minute docstring missing",
            {CAMPAIGN: campaign.replace(doc, REM0042_DOCSTRING[1], 1)},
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
                    REM0037_GUARD_STEP,
                    "      - name: Lane guard\n        run: pytest "
                    + module
                    + "\n\n"
                    + REM0037_GUARD_STEP,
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


def failures(
    proofs: tuple[Callable[..., None], Callable[..., None]], overrides: dict[str, str]
) -> list[str]:
    bootstrap_probe_proof, observation_only_proof = proofs
    failed = []
    try:
        bootstrap_probe_proof(unittest.TestCase(), overrides)
    except AssertionError:
        failed.append("main-9b4d3be")
    try:
        observation_only_proof(overrides)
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
    negative, probes = mutations(current)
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
    except (OSError, ValueError, SyntaxError, _subprocess.SubprocessError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
