"""REM-0019-KIND-TEARDOWN-OBSERVATION (PO 2026-10-12, option 1): deterministic proofs.

Local observation handling only. Docker and /proc are simulated; no mock qualifies
an OCOR backend or a runtime case. A removal is accepted only when bound to the kind
delete process of the running pytest group, the same node UUID and its Docker
destroy event inside the declared bounded window. Crash, OOM, restart, PID change,
live node without intent, expired window and missing event stay fatal.

Invariance guard (NORMATIVE-CONFORMANCE-PLAN (2026-10-30) point 9,
REM-0038-GUARD-BASELINE-CONSOLIDATION option 1, OCOR-DEV-REM-0045): every workflow and the
campaign supervisor must be byte-identical to the single baseline 82b71d0. The normalisation
chain against 9b4d3be and 7cd5f7a is frozen history: it runs only on the content of 82b71d0.
REM-0066-GUARD-ADMISSION (2026-11-15) option 1 normalises the three route workflows back to
that baseline. The classify step is option 2 of OCOR-DEV-REM-0066-WORKFLOW-PREPARATION
(2026-12-08). When REM0066_PROBE_BRANCH names a probe branch, its trigger line is removed
first (OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06), option F1).
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import run_qualifying_campaign as original
import observe_kind_teardown as adapter

ID = 'c' * 64
PGID = 4242
T0 = 1_800_000_000.0  # simulated wall clock, seconds
NODE = dict(Id=ID, Name='/ocor-poc-control-plane', State=dict(Running=True, OOMKilled=False, Status='running'),
            RestartCount=0, Config=dict(Labels={'io.x-k8s.kind.cluster': 'ocor-poc'}),
            NetworkSettings=dict(Networks={'ocor-bootstrap_ocor-bootstrap': {}}))
REMOVER = dict(pid=777, pgid=PGID, start_ticks=99, command=['/x/kind', 'delete', 'cluster', '--name', 'ocor-poc'])
FATAL = (subprocess.CalledProcessError, original.CampaignError)


class Clock:
    def __init__(self):
        self.t = T0

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


class Docker:
    """Pending states seen by the adapter after the failed exec, then absence."""

    def __init__(self, clock, pending, events=('destroy',), event_id=ID, cluster='ocor-poc', inspect_error=None):
        self.clock = clock
        self.pending = list(pending)  # node states returned before absence; None means absent
        self.events = events
        self.event_id = event_id
        self.cluster = cluster
        self.inspect_error = inspect_error
        self.first = True
        self.destroy_at = None

    def run(self, cmd, **kwargs):
        code, out, err = 0, '', ''
        if cmd[:2] == ['docker', 'ps']:
            out = '' if self.destroy_at is not None else ID + '\n'
        elif cmd[:2] == ['docker', 'inspect'] and self.first:
            self.first = False
            out = json.dumps([NODE])
        elif cmd[:2] == ['docker', 'inspect']:
            state = self.pending.pop(0) if self.pending else None
            if state is None:
                if self.destroy_at is None:
                    self.destroy_at = self.clock.now() - 0.1
                code, out, err = 1, '[]', self.inspect_error or 'Error: No such object: ' + ID
            else:
                out = json.dumps([state])
        elif cmd[:2] == ['docker', 'exec']:
            code, err = 1, 'Error response from daemon: container is not running'
        elif cmd[:2] == ['docker', 'events']:
            stamp = int(((self.destroy_at or self.clock.now()) * 1e9))
            out = ''.join(json.dumps(dict(Type='container', Action=action, timeNano=stamp,
                                          Actor=dict(ID=self.event_id, Attributes={
                                              'name': 'ocor-poc-control-plane',
                                              'io.x-k8s.kind.cluster': self.cluster}))) + '\n'
                          for action in self.events)
        else:
            raise AssertionError('unexpected command ' + repr(cmd))
        result = subprocess.CompletedProcess(cmd, code, out, err)
        if code and kwargs.get('check'):
            raise subprocess.CalledProcessError(code, cmd, output=out, stderr=err)
        return result


def state(running, oom=False, restarts=0, node_id=ID, name='/ocor-poc-control-plane'):
    return {**NODE, 'Id': node_id, 'Name': name, 'RestartCount': restarts,
            'State': dict(Running=running, OOMKilled=oom, Status='running' if running else 'exited')}


class TeardownObservation(unittest.TestCase):
    def inspect(self, pending, removers=(), **docker):
        clock = Clock()
        scenario = Docker(clock, pending, **docker)
        observations = [dict(r, first_seen=T0 + a, last_seen=T0 + b) for r, a, b in removers]
        with patch.object(subprocess, 'run', scenario.run), \
                patch.object(adapter, 'PYTEST_PGID', PGID, create=True), \
                patch.object(adapter, 'REMOVER_OBSERVATIONS', observations, create=True), \
                patch.object(adapter, 'REJECTIONS', [], create=True) as rejections, \
                patch.object(adapter, 'REMOVALS', []) as removals, \
                patch.object(adapter, '_now', clock.now, create=True), \
                patch.object(adapter, '_sleep', clock.sleep, create=True), \
                patch.object(adapter, 'owned_remover', return_value=dict(REMOVER) if removers else None), \
                patch.object(adapter, 'removal_wait', lambda: clock.sleep(2), create=True):
            try:
                return adapter.inspect_kubernetes_runtimes(original.inspect_kubernetes_runtimes_raw), removals, rejections
            except FATAL:
                self.last_rejections = list(rejections)
                raise

    # ---- positive: intended owned removal is recognised -------------------------------

    def test_removal_in_progress_running_then_stopped_then_absent(self):
        # The order-collection attempt-1 shape: exec fails while docker rm -f is
        # killing the node, inspect still reports Running before the die event.
        current, removals, rejections = self.inspect(
            [state(True), state(False)], removers=[(REMOVER, -1.0, 0.6)])
        self.assertEqual(current, {})
        self.assertEqual(len(removals), 1)
        self.assertEqual(removals[0]['node_id'], ID)
        self.assertEqual(removals[0]['owned_remover']['pid'], 777)
        self.assertEqual(rejections, [])

    def test_already_absent_with_bound_remover(self):
        current, removals, _ = self.inspect([None], removers=[(REMOVER, -0.8, -0.05)])
        self.assertEqual(current, {})
        self.assertEqual(removals[0]['status'], 'OWNED_KIND_TEARDOWN_OBSERVED')

    def test_docker29_absence_message_is_recognised(self):
        # Real Docker CLI 29.x output observed on this host: "error: no such object: <id>".
        current, removals, _ = self.inspect([state(False), None], removers=[(REMOVER, -1, 0.3)],
                                            inspect_error='error: no such object: ' + ID)
        self.assertEqual(current, {})
        self.assertEqual(len(removals), 1)

    # ---- negative: everything else stays fail-closed ----------------------------------

    def test_crash_node_present_without_intent_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(False)] * 200)
        self.assertEqual(self.last_rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')

    def test_live_node_without_intent_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(True)] * 200)

    def test_destroy_without_bound_remover_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(False), None])
        self.assertEqual(self.last_rejections[-1]['reason'], 'NO_OWNED_REMOVER_IN_PYTEST_GROUP')

    def test_oom_state_or_event_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(False, oom=True), None], removers=[(REMOVER, -1, 1)])
        with self.assertRaises(FATAL):
            self.inspect([state(False), None], removers=[(REMOVER, -1, 1)], events=('oom', 'destroy'))

    def test_restart_state_or_event_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(True, restarts=1), None], removers=[(REMOVER, -1, 1)])
        with self.assertRaises(FATAL):
            self.inspect([state(False), None], removers=[(REMOVER, -1, 1)], events=('restart', 'destroy'))

    def test_window_expired_with_intent_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([state(False)] * 200, removers=[(REMOVER, -1, 100)])
        self.assertEqual(self.last_rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')

    def test_missing_foreign_or_unowned_destroy_event_is_fatal(self):
        for docker in (dict(events=()), dict(event_id='d' * 64), dict(cluster='other')):
            with self.subTest(**docker), self.assertRaises(FATAL):
                self.inspect([state(False), None], removers=[(REMOVER, -1, 1)], **docker)

    def test_remover_outside_window_or_after_destroy_is_fatal(self):
        stale = (REMOVER, -400, -300)       # seen long before the failure: not this teardown
        late = (REMOVER, 5, 6)              # first seen after the destroy event
        foreign_group = (dict(REMOVER, pgid=PGID + 1), -1, 1)
        for remover in (stale, late, foreign_group):
            with self.subTest(remover=remover[1:]), self.assertRaises(FATAL):
                self.inspect([state(False), None], removers=[remover])

    def test_daemon_unavailable_or_identity_mismatch_is_fatal(self):
        with self.assertRaises(FATAL):
            self.inspect([None], removers=[(REMOVER, -1, 1)], inspect_error='Cannot connect to the Docker daemon')
        for pending in ([state(False, node_id='e' * 64)], [state(False, name='/foreign')]):
            with self.subTest(pending=pending[0]['Name']), self.assertRaises(FATAL):
                self.inspect(pending, removers=[(REMOVER, -1, 1)])

    def test_pid_change_and_failed_service_remain_fatal(self):
        history = {}
        healthy = {ID + ':containerd': dict(restarts=0, active='active', pid=111, admitted=True)}
        original.check_kubernetes_runtimes(history, healthy)
        with self.assertRaises(original.CampaignError):
            original.check_kubernetes_runtimes(history, {ID + ':containerd': dict(restarts=0, active='active', pid=222,
                                                                                   admitted=True)})
        with self.assertRaises(original.CampaignError):
            original.check_kubernetes_runtimes({}, {ID + ':containerd': dict(restarts=1, active='active', pid=111,
                                                                              admitted=True)})

    def test_sampler_requires_exact_group_binary_and_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pid = root / '42'
            pid.mkdir()
            binary = root / 'kind'
            binary.write_text('fixture')
            (pid / 'exe').symlink_to(binary)
            (pid / 'stat').write_text('42 (kind) ' + ' '.join(['S'] + ['0'] * 18 + ['123']))
            (pid / 'cmdline').write_bytes((str(binary) + '\0delete\0cluster\0--name\0ocor-poc\0').encode())
            with patch.object(adapter, 'PROC', root), patch.object(adapter, 'KIND_BINARY', binary.resolve()), \
                    patch.object(adapter, 'PYTEST_PGID', 43), patch.object(os, 'getpgid', return_value=43):
                self.assertEqual(adapter.owned_remover()['pid'], 42)
                with patch.object(os, 'getpgid', return_value=44):
                    self.assertIsNone(adapter.owned_remover())
                (pid / 'cmdline').write_bytes((str(binary) + '\0delete\0cluster\0--name\0foreign\0').encode())
                self.assertIsNone(adapter.owned_remover())
                (pid / 'cmdline').write_bytes((str(binary) + '\0delete\0cluster\0--name\0ocor-poc\0').encode())
                with patch.object(adapter, 'KIND_BINARY', root / 'foreign-kind'):
                    self.assertIsNone(adapter.owned_remover())


class ProbeTimeoutObservation(unittest.TestCase):
    """PO REM-0017-CI-KIND-INSPECT-TIMEOUT: the probe is not the window."""

    def exercise(self, pending, *, failed_command=None, events=('destroy',), removers=True):
        clock = Clock()
        command = failed_command or ['docker', 'inspect', ID]
        scenario = Docker(clock, [], events=events)
        scenario.first = False
        responses = iter(pending)
        calls = []

        def run(argv, **kwargs):
            calls.append((argv, kwargs))
            if argv[:2] == ['docker', 'inspect']:
                row = next(responses, 'TIMEOUT')
                if row == 'TIMEOUT':
                    clock.sleep(10)
                    raise subprocess.TimeoutExpired(argv, 10)
                if row is not None:
                    return subprocess.CompletedProcess(argv, 0, json.dumps([row]), '')
            return scenario.run(argv, **kwargs)

        first = True

        def inspector():
            nonlocal first
            if first:
                first = False
                clock.sleep(10)
                raise subprocess.TimeoutExpired(command, 10)
            return {}

        samples = [dict(REMOVER, first_seen=T0, last_seen=T0 + 20)] if removers else []
        with patch.object(subprocess, 'run', run), patch.object(adapter, '_now', clock.now), \
                patch.object(adapter, '_sleep', clock.sleep), patch.object(adapter, 'PYTEST_PGID', PGID), \
                patch.object(adapter, 'REMOVER_OBSERVATIONS', samples), \
                patch.object(adapter, 'PROBE_OBSERVATIONS', [], create=True) as probes, \
                patch.object(adapter, 'REMOVALS', []) as removals, \
                patch.object(adapter, 'REJECTIONS', []) as rejections:
            try:
                result = adapter.inspect_kubernetes_runtimes(inspector)
                return result, list(removals), list(probes), calls
            finally:
                self.rejections = list(rejections)
                self.elapsed = clock.now() - T0

    def test_inspect_and_exec_timeout_then_proven_absence_accepted(self):
        for command in (['docker', 'inspect', ID], ['docker', 'exec', ID, 'systemctl', 'show', 'containerd']):
            with self.subTest(command=command):
                result, removals, probes, calls = self.exercise(['TIMEOUT', None], failed_command=command)
                self.assertEqual(result, {})
                self.assertEqual(removals[0]['status'], 'OWNED_KIND_TEARDOWN_OBSERVED')
                self.assertEqual(removals[0]['failed_probe'], command)
                self.assertTrue(probes)
                self.assertTrue(all('duration_seconds' in p and 'started_at' in p and 'finished_at' in p for p in probes))
                self.assertTrue(all(options['timeout'] == 10 for _, options in calls))

    def test_timeout_node_present_at_window_expiry_rejected(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.exercise([state(True)] * 100)
        self.assertEqual(self.rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')
        self.assertIn('observed_at', self.rejections[-1])

    def test_daemon_timeout_expires_without_removal_proof(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.exercise(['TIMEOUT'] * 4)
        self.assertEqual(self.rejections[-1]['reason'], 'WINDOW_EXPIRED_DAEMON_UNAVAILABLE')
        self.assertLessEqual(self.elapsed, adapter.WINDOW_SECONDS + 10)

    def test_timeout_absence_without_destroy_or_remover_rejected(self):
        for kwargs, reason in ((dict(events=()), 'OWNED_DESTROY_EVENT_MISSING'),
                               (dict(removers=False), 'NO_OWNED_REMOVER_IN_PYTEST_GROUP')):
            with self.subTest(reason=reason), self.assertRaises(subprocess.TimeoutExpired):
                self.exercise([None], **kwargs)
            self.assertEqual(self.rejections[-1]['reason'], reason)

    def test_timeout_oom_or_restart_state_and_event_rejected(self):
        for row in (state(False, oom=True), state(True, restarts=1)):
            with self.subTest(row=row), self.assertRaises(subprocess.TimeoutExpired):
                self.exercise([row, None])
            self.assertEqual(self.rejections[-1]['reason'], 'OOM_OR_RESTART_STATE')
        for action in ('oom', 'restart'):
            with self.subTest(action=action), self.assertRaises(subprocess.TimeoutExpired):
                self.exercise([None], events=(action, 'destroy'))
            self.assertEqual(self.rejections[-1]['reason'], 'OOM_OR_RESTART_EVENT')

    def test_foreign_timeout_is_not_suppressed(self):
        for command in (['docker', 'ps'], ['docker', 'inspect', 'unowned-name'], ['other', 'exec', ID]):
            with self.subTest(command=command), self.assertRaises(subprocess.TimeoutExpired):
                self.exercise([None], failed_command=command)
            self.assertEqual(self.rejections, [])

    def test_confirm_missing_node_timeout_enters_same_proof_path(self):
        clock = Clock()
        scenario = Docker(clock, [None])
        scenario.first = False
        original_run = scenario.run
        first = True

        def run(command, **kwargs):
            nonlocal first
            if first:
                first = False
                clock.sleep(10)
                raise subprocess.TimeoutExpired(command, 10)
            return original_run(command, **kwargs)

        with patch.object(subprocess, 'run', run), patch.object(adapter, '_now', clock.now), \
                patch.object(adapter, 'PYTEST_PGID', PGID), patch.object(adapter, 'REMOVALS', []) as removals, \
                patch.object(adapter, 'REMOVER_OBSERVATIONS', [dict(REMOVER, first_seen=T0, last_seen=T0 + 9)]):
            adapter.confirm_missing_node(ID)
            self.assertEqual(removals[0]['node_id'], ID)


BOOT_STDERR = 'System has not been booted with systemd as init system (PID 1). Can\'t operate.\n'


def booting(*, pid=4242, running=True, oom=False, restarts=0, admitted=False):
    networks = {'ocor-bootstrap_ocor-bootstrap': {}} if admitted else {'kind': {}}
    return {**NODE, 'RestartCount': restarts, 'NetworkSettings': dict(Networks=networks),
            'State': dict(Running=running, OOMKilled=oom, Status='running' if running else 'exited', Pid=pid)}


class BootstrapExecProbe(unittest.TestCase):
    """PO CI-0049-KIND-BOOTSTRAP-EXEC-PROBE (2026-10-15, option 1): the failed bootstrap
    `systemctl show` of a present owned node is repeated at each poll inside the same
    30 s window; accepted only when the same probe returns 0 with ActiveState=active
    (and zero NRestarts if the node was admitted). Docker is simulated; nothing here
    qualifies an OCOR backend or a runtime case."""

    def exercise(self, nodes, probes, *, kubelet='ActiveState=active\nMainPID=7\nNRestarts=0\n', env_file=None, disappear_after_recovery=False):
        """nodes: docker inspect <ID> rows during the window (last repeats);
        probes: containerd results in order, (code, stdout, stderr) or 'TIMEOUT' (last repeats)."""
        clock = Clock()
        nodes, probes = list(nodes), list(probes)
        calls = []
        snapshots = 0

        def run(argv, **kwargs):
            nonlocal snapshots
            calls.append((list(argv), dict(kwargs)))
            code, out, err = 0, '', ''
            if argv[:2] == ['docker', 'ps']:
                snapshots += 1
                out = '' if disappear_after_recovery and snapshots > 1 else ID + '\n'
            elif argv[:2] == ['docker', 'inspect']:
                row = nodes.pop(0) if len(nodes) > 1 else nodes[0]
                if row is None:
                    code, out, err = 1, '[]', 'Error: No such object: ' + ID
                else:
                    out = json.dumps([row])
            elif argv[:2] == ['docker', 'exec'] and argv[5] == 'containerd':
                outcome = probes.pop(0) if len(probes) > 1 else probes[0]
                if outcome == 'TIMEOUT':
                    clock.sleep(10)
                    raise subprocess.TimeoutExpired(argv, 10)
                clock.sleep(0.04)
                code, out, err = outcome
            elif argv[:2] == ['docker', 'exec'] and argv[5] == 'kubelet':
                out = kubelet
            elif argv[:2] == ['docker', 'events']:
                out = ''
            else:
                raise AssertionError('unexpected command ' + repr(argv))
            if code and kwargs.get('check'):
                raise subprocess.CalledProcessError(code, argv, output=out, stderr=err)
            return subprocess.CompletedProcess(argv, code, out, err)

        patches = [patch.object(subprocess, 'run', run), patch.object(adapter, '_now', clock.now),
                   patch.object(adapter, '_sleep', clock.sleep), patch.object(adapter, 'PYTEST_PGID', PGID),
                   patch.object(adapter, 'REMOVER_OBSERVATIONS', []), patch.object(adapter, 'REMOVALS', []),
                   patch.object(adapter, 'REJECTIONS', []), patch.object(adapter, 'PROBE_OBSERVATIONS', [])]
        if hasattr(adapter, 'BOOTSTRAP_RECOVERIES'):
            patches.append(patch.object(adapter, 'BOOTSTRAP_RECOVERIES', []))
        if env_file is not None:
            patches.append(patch.object(adapter, 'ENV_FILE', env_file, create=True))
        for p in patches:
            p.start()
        try:
            return adapter.inspect_kubernetes_runtimes(original.inspect_kubernetes_runtimes_raw)
        finally:
            self.rejections = list(adapter.REJECTIONS)
            self.removals = list(adapter.REMOVALS)
            self.probes = list(adapter.PROBE_OBSERVATIONS)
            self.recoveries = list(getattr(adapter, 'BOOTSTRAP_RECOVERIES', []))
            self.elapsed = clock.now() - T0
            self.calls = calls
            for p in reversed(patches):
                p.stop()

    FAIL = (1, '', BOOT_STDERR)
    ACTIVE = (0, 'ActiveState=active\nMainPID=118\nNRestarts=0\n', '')

    # ---- positive -------------------------------------------------------------------------

    def test_failed_bootstrap_probe_then_success_inside_window_is_accepted(self):
        current = self.exercise([booting()], [self.FAIL, self.FAIL, self.FAIL, self.ACTIVE])
        self.assertEqual(current[ID + ':containerd'], dict(restarts=0, active='active', pid=118, admitted=False))
        self.assertEqual(current[ID + ':kubelet']['active'], 'active')
        self.assertEqual(self.rejections, [])
        self.assertEqual(self.removals, [])
        self.assertEqual(len(self.recoveries), 1)
        recovery = self.recoveries[0]
        self.assertEqual(recovery['status'], 'BOOTSTRAP_EXEC_PROBE_RECOVERED')
        self.assertEqual((recovery['node_id'], recovery['service']), (ID, 'containerd'))
        self.assertEqual(recovery['initial_failure']['returncode'], 1)
        self.assertIn('not been booted with systemd', recovery['initial_failure']['stderr'])
        self.assertLessEqual(self.elapsed, adapter.WINDOW_SECONDS)
        # Probe identity unchanged: same argv, ten-second timeout, one retry per poll.
        retried = [c for c in self.calls if c[0][:2] == ['docker', 'exec'] and c[0][5] == 'containerd']
        self.assertTrue(all(c[0] == retried[0][0] and c[1]['timeout'] == 10 for c in retried))
        self.assertEqual(len(retried), 5)  # failed original + 3 retries, then the fresh snapshot

    def test_admitted_node_with_zero_restarts_is_accepted(self):
        current = self.exercise([booting(admitted=True)], [self.FAIL, self.ACTIVE])
        self.assertTrue(current[ID + ':containerd']['admitted'])
        self.assertEqual(self.recoveries[0]['admitted'], True)

    def test_probe_timeout_then_success_inside_window_is_accepted(self):
        self.exercise([booting()], [self.FAIL, 'TIMEOUT', self.ACTIVE])
        self.assertEqual(len(self.recoveries), 1)
        self.assertEqual(self.rejections, [])

    def test_failed_probe_then_intended_removal_keeps_v2_proof_path(self):
        # A node that disappears during the retries still needs destroy + remover proof.
        with self.assertRaises(subprocess.CalledProcessError):
            self.exercise([booting(), None], [self.FAIL])
        self.assertEqual(self.rejections[-1]['reason'], 'OWNED_DESTROY_EVENT_MISSING')
        self.assertEqual(self.recoveries, [])

    # ---- negative -------------------------------------------------------------------------

    def test_disappearance_after_recovery_with_empty_history_is_rejected(self):
        # VF-001: the UUID was seen during recovery, then fresh docker ps is empty.
        # No previous campaign snapshot exists to call confirm_missing_node for it.
        with self.assertRaises(adapter.TeardownObservationError):
            self.exercise([booting()], [self.FAIL, self.ACTIVE], disappear_after_recovery=True)
        self.assertEqual(self.rejections[-1]['reason'], 'RECOVERED_NODE_MISSING_FROM_SNAPSHOT')
        self.assertEqual(self.rejections[-1]['node_id'], ID)
        self.assertEqual(len(self.recoveries), 1)
        self.assertEqual(self.removals, [])
        self.assertLess(self.elapsed, adapter.WINDOW_SECONDS)

    def test_probe_failing_until_window_expiry_is_rejected(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.exercise([booting()], [self.FAIL])
        self.assertEqual(self.rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')
        self.assertEqual(self.recoveries, [])
        self.assertLessEqual(self.elapsed, adapter.WINDOW_SECONDS + 1)

    def test_probe_never_active_until_window_expiry_is_rejected(self):
        for state_text in ('ActiveState=activating\nMainPID=0\nNRestarts=0\n',
                           'ActiveState=failed\nMainPID=0\nNRestarts=0\n', 'garbage'):
            with self.subTest(state=state_text), self.assertRaises(subprocess.CalledProcessError):
                self.exercise([booting()], [self.FAIL, (0, state_text, '')])
            self.assertEqual(self.rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')
            self.assertEqual(self.recoveries, [])

    def test_oom_restart_or_pid_change_during_window_is_rejected(self):
        for rows, reason in (([booting(), booting(), booting(oom=True)], 'OOM_OR_RESTART_STATE'),
                             ([booting(), booting(), booting(restarts=1)], 'OOM_OR_RESTART_STATE'),
                             ([booting(pid=4242), booting(pid=4242), booting(pid=4343)], 'CONTAINER_PID_CHANGED')):
            with self.subTest(reason=reason, row=rows[-1]['State']), self.assertRaises(subprocess.CalledProcessError):
                self.exercise(rows, [self.FAIL, self.FAIL, self.ACTIVE])
            self.assertEqual(self.rejections[-1]['reason'], reason)
            self.assertEqual(self.recoveries, [])

    def test_admitted_node_with_service_restarts_is_rejected(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.exercise([booting(admitted=True)], [self.FAIL, (0, 'ActiveState=active\nMainPID=118\nNRestarts=1\n', '')])
        self.assertEqual(self.rejections[-1]['reason'], 'ADMITTED_NODE_SERVICE_RESTARTED')
        self.assertEqual(self.recoveries, [])

    def test_unadmitted_recovered_restart_still_fails_original_checks(self):
        current = self.exercise([booting()], [self.FAIL, (0, 'ActiveState=active\nMainPID=118\nNRestarts=2\n', '')])
        with self.assertRaises(original.CampaignError):
            original.check_kubernetes_runtimes({}, current)

    def test_identity_mismatch_during_window_is_rejected(self):
        for row in (dict(booting(), Id='e' * 64), dict(booting(), Name='/foreign')):
            with self.subTest(row=row['Name']), self.assertRaises(subprocess.CalledProcessError):
                self.exercise([booting(), row], [self.FAIL, self.FAIL, self.ACTIVE])
            self.assertEqual(self.rejections[-1]['reason'], 'NODE_IDENTITY_MISMATCH')

    def test_other_exec_commands_are_not_retried(self):
        # Only the exact runtime probe shape is repeated; any other exec keeps the v2 path.
        for command in (['docker', 'exec', ID, 'systemctl', 'show', 'containerd'],
                        ['docker', 'exec', ID, 'systemctl', 'show', 'sshd', '--property=ActiveState,MainPID,NRestarts'],
                        ['docker', 'exec', ID, 'journalctl', '-u', 'containerd', '--no-pager']):
            first = True

            def inspector():
                nonlocal first
                if first:
                    first = False
                    raise subprocess.CalledProcessError(1, command, output='', stderr=BOOT_STDERR)
                return {}
            clock = Clock()
            with self.subTest(command=command), \
                    patch.object(subprocess, 'run', lambda argv, **k: subprocess.CompletedProcess(argv, 0, json.dumps([booting()]), '')), \
                    patch.object(adapter, '_now', clock.now), patch.object(adapter, '_sleep', clock.sleep), \
                    patch.object(adapter, 'REJECTIONS', []) as rejections, patch.object(adapter, 'PROBE_OBSERVATIONS', []), \
                    self.assertRaises(subprocess.CalledProcessError):
                adapter.inspect_kubernetes_runtimes(inspector)
            self.assertEqual(rejections[-1]['reason'], 'WINDOW_EXPIRED_NODE_PRESENT')

    # ---- diagnostics ----------------------------------------------------------------------

    def test_failed_exec_records_bounded_redacted_stderr_and_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / 'bootstrap.env'
            env.write_text('OCOR_LOCAL_POSTGRES_PASSWORD=s3cr3t-generated\nSPIRE_JOIN_TOKEN=join-abc-123\nOTHER=visible\n')
            noisy = ('x' * 2000 + ' password s3cr3t-generated token join-abc-123 '
                     'OPENBAO_TOKEN=hvs.literal visible\n')
            self.exercise([booting()], [(1, '', noisy), self.ACTIVE], env_file=env)
        failed = [p for p in self.probes if p['command'][:2] == ['docker', 'exec'] and p.get('returncode') == 1]
        self.assertTrue(failed)
        for row in failed:
            self.assertEqual(row['returncode'], 1)
            self.assertLessEqual(len(row['stderr']), 500)
            self.assertNotIn('s3cr3t-generated', row['stderr'])
            self.assertNotIn('join-abc-123', row['stderr'])
            self.assertNotIn('hvs.literal', row['stderr'])
            self.assertIn('[REDACTED]', row['stderr'])
            self.assertIn('visible', row['stderr'])
        dumped = json.dumps(self.recoveries)
        self.assertNotIn('s3cr3t-generated', dumped)
        self.assertNotIn('join-abc-123', dumped)

    def test_successful_probes_carry_no_stderr_field(self):
        self.exercise([booting()], [self.FAIL, self.ACTIVE])
        self.assertTrue(all('stderr' not in p for p in self.probes if p.get('returncode') == 0))


SCOPE_STEP = '      - name: Reject immutable-path and task-ledger regressions\n'
SCOPE_ANCHOR = '      - name: Acquire official checksum-pinned Kubernetes qualification tools\n'


def move_scope_gate_before_provisioning(text):
    """The 0049 integration CI repair: the aggregator's scope step, byte for byte, moves before
    the first worktree writer (qualification tools, SDK build, stack provisioning)."""
    start = text.index(SCOPE_STEP)
    end = text.index('      - name: Validate language policy (DEC-212)\n', start)
    block, rest = text[start:end], text[:start] + text[end:]
    anchors = [i for i in range(len(rest)) if rest.startswith(SCOPE_ANCHOR, i)]
    assert len(anchors) == 2, 'aggregator anchor not unique'
    return rest[:anchors[1]] + block + rest[anchors[1]:]


def normalize_rem0034_secret_scanner(path, before, after):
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


def retire_integrated_0049_pin(text):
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


def normalize_rem0038_campaign(text):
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


def normalize_rem0042_campaign(text):
    """PO LOCAL-FULL-SUITE-CAP-90 (2026-10-26) as amended by LOCAL-FULL-SUITE-CAP-90-AMENDMENT
    (2026-10-26), point 3, under REM-0038-CAMPAIGN-GUARD-ADMISSION condition a: exact delta of
    OCOR-DEV-REM-0042. Only FULL_SUITE_LIMIT_SECONDS (5400) and the module docstring (90-minute)
    return to the baseline 4500 and 75-minute; each fragment must occur exactly once."""
    for old, new in (REM0042_DOCSTRING, REM0042_LIMIT):
        assert text.count(old) == 1, 'Unexpected REM-0042 source: ' + old[:90]
        text = text.replace(old, new, 1)
    return text


def normalize_rem0038_workflow(path, after):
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


def normalize_rem0037_workflow(path, after):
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


def assert_governed_workflow(path, before, after):
    """Accept only the PO's exact pin lifecycle/N update and scope-gate reorder."""
    if path == '.github/workflows/ocor-delivery-activation.yml':
        before = move_scope_gate_before_provisioning(before)
    if path == '.github/workflows/ocor-validation-closure.yml':
        prefix, suffix = before.split('  conditional-infrastructure-0049-part:', 1)
        assert suffix.count('a0ee43d4e502f3589cd857cfec4238eab13fe8e7') == 4
        suffix = suffix.replace('a0ee43d4e502f3589cd857cfec4238eab13fe8e7',
                                'beab1b4cc16d0678ce5554fcebd6495b328f5342')
        suffix = suffix.replace('matrix.part }}/4', 'matrix.part }}/5')
        suffix = suffix.replace('part: [1, 2, 3, 4]', 'part: [1, 2, 3, 4, 5]')
        suffix = suffix.replace('--shard-count 4', '--shard-count 5')
        before = prefix + '  conditional-infrastructure-0049-part:' + suffix
        before = retire_integrated_0049_pin(before)
    after = normalize_rem0034_secret_scanner(path, before, normalize_rem0038_workflow(path, normalize_rem0037_workflow(path, after)))
    assert before == after, 'Workflow drift: ' + path


def observation_only_proof(overrides=None):
    """Reproducible AST comparison to the last unqualified CI source.

    Normalisation removes only the three newly exported diagnostic fields and
    unwraps the latency recorder back to subprocess.run; every call argument
    remains in the AST, including the ten-second timeout and check flag.
    Frozen history (OCOR-DEV-REM-0045): the compared content is that of the
    guard baseline 82b71d0, never the working tree; ``overrides`` replaces it.
    """
    root = Path(__file__).resolve().parents[2]
    baseline = '7cd5f7a30e04d1671fe122eff58dfb5f54fb58b0'

    def source(path, old=False):
        if old:
            return subprocess.check_output(['git', '-C', str(root), 'show', baseline + ':' + path], text=True)
        if overrides and path in overrides:
            return restore_rem0076_pins(path, overrides[path])
        return baseline_text(path)

    class DiagnosticsOnly(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if ast.unparse(node.func) == 'kind_observer.run_probe':
                node.func = ast.parse('subprocess.run', mode='eval').body
            return node

        def visit_Dict(self, node):
            self.generic_visit(node)
            if any(isinstance(k, ast.Constant) and k.value == 'removals' for k in node.keys):
                retained = [(k, v) for k, v in zip(node.keys, node.values, strict=True)
                            if not (isinstance(k, ast.Constant) and k.value in {'remover_observations', 'probe_observations', 'bootstrap_recoveries'})]
                node.keys = [k for k, _ in retained]
                node.values = [v for _, v in retained]
            return node

    path = 'scripts/run_qualifying_campaign.py'
    before, after = ast.parse(source(path, True)), ast.parse(normalize_rem0038_campaign(normalize_rem0042_campaign(source(path))))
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
    def assignments(tree):
        return ast.dump(ast.Module(body=[n for n in tree.body if isinstance(n, ast.Assign)], type_ignores=[]), include_attributes=False)
    assert assignments(before) == assignments(after), 'Campaign constants drift'
    for variable in ('WINDOW_SECONDS', 'POLL_SECONDS', 'SAMPLE_SECONDS'):
        def value(old):
            tree = ast.parse(source('scripts/observe_kind_teardown.py', old))
            return next(ast.dump(n.value) for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == variable for t in n.targets))
        assert value(True) == value(False), variable + ' drift'
    workflows = {}
    for relative in baseline_workflows():
        assert_governed_workflow(relative, source(relative, True), source(relative))
        workflows[relative] = hashlib.sha256(source(relative).encode()).hexdigest()
    return {'baseline': baseline, 'functions': results, 'workflows_unchanged': workflows,
            'campaign_constants_identical': True, 'window_poll_sample_identical': True,
            'normalisation': 'Only latency wrapper and two diagnostic export fields removed from AST. Workflows require the exact PO-authorised 0049 pin and N=5 delta; all other bytes, timers and gates identical.',
            'authorised_workflow_delta': 'REM-0017-CI-0049-RELAY-PROBE-REMEDIATION (2026-10-14): beab1b4 pin, five deterministic parts; 0049 integration CI repair: delivery-activation scope gate moved byte-identically before the first worktree writer; REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26): two tooling Compose-rendering placeholders; LOCAL-SUITE-SPLIT-REACTIVATION (2026-10-26) point 6: the REM-0037 lane guard module in the validation-closure guard command',
            'authorised_campaign_delta': 'REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26): MANDATORY_CONTAINERS = 15 and its two uses normalised back to 11'}


class ExecutionInvariants(unittest.TestCase):
    def test_integrated_0049_is_qualified_at_the_current_revision(self):
        """PO CANDIDATE-INTEGRATION-STATE-FREEZE: retire the pin, retain the guard."""
        import yaml
        root = Path(__file__).resolve().parents[2]
        text = (root / '.github/workflows/ocor-validation-closure.yml').read_text()
        jobs = yaml.safe_load(text)['jobs']
        for job_id in ('conditional-infrastructure-0049-part', 'conditional-infrastructure-0049'):
            steps = jobs[job_id]['steps']
            checkouts = [s for s in steps if s.get('uses', '').startswith('actions/checkout@')]
            self.assertEqual(len(checkouts), 1, 'An integrated task must use the checked-out PR revision')
            self.assertNotIn('ref', checkouts[0]['with'])
            self.assertNotIn('path', checkouts[0]['with'])
            command = next(s['run'] for s in steps if 'scripts/run_qualifying_campaign.py' in s.get('run', ''))
            self.assertIn('ocor-runtime/.venv/bin/python scripts/run_qualifying_campaign.py', command)
            self.assertIn('--repository . --expected-head "${{ github.sha }}"', command)
            self.assertNotIn('.ocor/candidate-0049', command)
            self.assertIn(f'--shard-count {REM0063_MEASURED_PART_COUNT} ', command)
        self.assertEqual(jobs['conditional-infrastructure-0049-part']['strategy']['matrix']['part'],
                         list(range(1, REM0063_MEASURED_PART_COUNT + 1)))
        self.assertEqual(jobs['conditional-infrastructure-0049']['needs'],
                         ['classify-ci-route', 'conditional-infrastructure-0049-part'])
        self.assertIn('conditional-infrastructure-0049', jobs['validation-closure']['needs'])

    def test_workflow_invariant_rejects_every_unapproved_change(self):
        """Frozen history on the content of 82b71d0; every change also fails the current proof."""
        root = Path(__file__).resolve().parents[2]
        path = '.github/workflows/ocor-validation-closure.yml'
        before = subprocess.check_output(['git', '-C', str(root), 'show',
                  '7cd5f7a30e04d1671fe122eff58dfb5f54fb58b0:' + path], text=True)
        current = baseline_text(path)
        assert_governed_workflow(path, before, current)
        for old, new in [
            ('--expected-head "${{ github.sha }}"', '--expected-head beab1b4cc16d0678ce5554fcebd6495b328f5342'),
            ('--repository . --expected-head', '--repository .ocor/candidate-0049 --expected-head'),
            ('working-directory: ocor-runtime/sdk/typescript', 'working-directory: .ocor/candidate-0049/ocor-runtime/sdk/typescript'),
            ('--shard-count 5', '--shard-count 4'),
            ('part: [1, 2, 3, 4, 5]', 'part: [1, 2, 3, 4]'),
            ('timeout-minutes: 75', 'timeout-minutes: 76'),
            ('--timeout 600', '--timeout 601'),
            ('--aggregate reports/tests/candidate-0049-parts', '--aggregate reports/tests/wrong-parts'),
            ('needs: conditional-infrastructure-0049-part', 'needs: []'),
            ('if: always()', 'if: success()'),
        ]:
            with self.subTest(change=old):
                self.assertIn(old, current)
                with self.assertRaisesRegex(AssertionError, 'Workflow drift'):
                    assert_governed_workflow(path, before, current.replace(old, new, 1))
                self.assertEqual(current_guard_failures({path: current.replace(old, new, 1)}), {CURRENT_PROOF})
        # The scope-gate reorder is the only accepted delivery-activation delta.
        path = '.github/workflows/ocor-delivery-activation.yml'
        before = subprocess.check_output(['git', '-C', str(root), 'show',
                  '7cd5f7a30e04d1671fe122eff58dfb5f54fb58b0:' + path], text=True)
        current = baseline_text(path)
        assert_governed_workflow(path, before, current)
        block_start = current.index(SCOPE_STEP)
        block_end = current.index('\n\n', block_start) + 2
        block = current[block_start:block_end]
        unmoved = current[:block_start] + current[block_end:]
        writer = unmoved.index('      - name: Save verified Fuseki archive in this repository cache\n')
        for label, changed in [
            ('scope gate back after provisioning', unmoved[:writer] + block + unmoved[writer:]),
            ('scope gate removed', unmoved),
            ('scope gate base changed', current.replace("github.event.before || 'origin/main'", "'origin/main'", 1)),
            ('timeout changed', current.replace('timeout-minutes: 110', 'timeout-minutes: 111', 1)),
        ]:
            with self.subTest(change=label):
                self.assertNotEqual(changed, current)
                with self.assertRaisesRegex(AssertionError, 'Workflow drift'):
                    assert_governed_workflow(path, before, changed)
                self.assertEqual(current_guard_failures({path: changed}), {CURRENT_PROOF})
        # No pin/N exception in any other workflow.
        with self.assertRaisesRegex(AssertionError, 'Workflow drift'):
            assert_governed_workflow('.github/workflows/ocor-rccad.yml', 'unchanged', 'changed')

    def test_bootstrap_probe_change_is_observation_only_against_main(self):
        """CI-0049-KIND-BOOTSTRAP-EXEC-PROBE: against the last qualified main (9b4d3be) the
        campaign supervisor differs only by one exported diagnostic key; the observer keeps
        its window, cadence, sampler and ten-second probe timeouts."""
        bootstrap_probe_proof(self)

    def test_execution_ast_and_workflows_are_identical(self):
        proof = observation_only_proof()
        self.assertTrue(proof['functions']['main']['identical'])
        self.assertTrue(proof['functions']['partition']['identical'])
        self.assertTrue(proof['functions']['check_kubernetes_runtimes']['identical'])


def bootstrap_probe_proof(case, overrides=None):
    """Body of the CI-0049-KIND-BOOTSTRAP-EXEC-PROBE proof; ``overrides`` replaces file text
    so that the negative cases of REM-0038-CAMPAIGN-GUARD-ADMISSION run the same checks.
    Frozen history (OCOR-DEV-REM-0045): the compared content is that of the guard baseline
    82b71d0, never the working tree."""
    root = Path(__file__).resolve().parents[2]

    def read(path):
        return (overrides or {}).get(path, baseline_text(path))

    baseline = '9b4d3be8ec5bd785b02072a99037dd801b53d9a5'

    def old(path):
        return subprocess.check_output(['git', '-C', str(root), 'show', baseline + ':' + path], text=True)

    class DropExport(ast.NodeTransformer):
        def visit_Dict(self, node):
            self.generic_visit(node)
            keep = [(k, v) for k, v in zip(node.keys, node.values, strict=True)
                    if not (isinstance(k, ast.Constant) and k.value == 'bootstrap_recoveries')]
            node.keys, node.values = [k for k, _ in keep], [v for _, v in keep]
            return node

    path = 'scripts/run_qualifying_campaign.py'
    before = ast.dump(ast.parse(old(path)), include_attributes=False)
    after = ast.dump(DropExport().visit(ast.parse(normalize_rem0038_campaign(normalize_rem0042_campaign(read(path))))), include_attributes=False)
    case.assertEqual(before, after)
    case.assertNotEqual(old(path), read(path))

    def constants(text):
        tree = ast.parse(text)
        return {t.id: ast.dump(n.value) for n in tree.body if isinstance(n, ast.Assign)
                for t in n.targets if isinstance(t, ast.Name)
                and t.id in {'WINDOW_SECONDS', 'POLL_SECONDS', 'SAMPLE_SECONDS', 'KIND_BINARY'}}
    observer = 'scripts/observe_kind_teardown.py'
    case.assertEqual(constants(old(observer)), constants(read(observer)))
    timeouts = {ast.unparse(k.value) for n in ast.walk(ast.parse(read(observer)))
                if isinstance(n, ast.Call) and ast.unparse(n.func) == 'run_probe'
                for k in n.keywords if k.arg == 'timeout'}
    case.assertEqual(timeouts, {'10'})
    for path in baseline_workflows():
        before = old(path)
        if path == '.github/workflows/ocor-validation-closure.yml':
            before = retire_integrated_0049_pin(before)
        after = normalize_rem0034_secret_scanner(path, before, normalize_rem0038_workflow(path, normalize_rem0037_workflow(path, read(path))))
        case.assertEqual(before, after, Path(path).name)



class Rem0038GuardAdmission(unittest.TestCase):
    """PO REM-0038-CAMPAIGN-GUARD-ADMISSION (2026-10-26), option 1: the exact REM-0038 delta is
    admitted; every other difference still fails the invariance proofs. Since OCOR-DEV-REM-0045 the
    cases mutate the content of 82b71d0 and must also fail the current byte proof."""
    CAMPAIGN = 'scripts/run_qualifying_campaign.py'
    TOOLING = '.github/workflows/ocor-tooling-bootstrap.yml'

    def failing_proofs(self, overrides):
        failed = set(current_guard_failures(overrides))
        for name, proof in (('main-9b4d3be', lambda: bootstrap_probe_proof(self, overrides)),
                            ('ast-7cd5f7a', lambda: observation_only_proof(overrides))):
            try:
                proof()
            except AssertionError:
                failed.add(name)
        return failed

    def test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_literal(self):
        campaign = baseline_text(self.CAMPAIGN)
        self.assertEqual(campaign.count(REM0038_CONSTANT), 1)
        normalised = normalize_rem0038_campaign(normalize_rem0042_campaign(campaign))
        self.assertNotIn('MANDATORY_CONTAINERS', normalised)
        self.assertEqual(normalised.count('*ids[:11]])'), 1)
        self.assertEqual(normalised.count('if len(initial) != 11:'), 1)
        self.assertEqual(self.failing_proofs({}), set())

    def test_every_other_campaign_difference_still_fails(self):
        campaign = baseline_text(self.CAMPAIGN)
        both = {'main-9b4d3be', 'ast-7cd5f7a', CURRENT_PROOF}
        stack = '        raise CampaignError("mandatory stack disappeared")\n'
        for label, changed, expected in [
            ('MANDATORY_CONTAINERS 16', campaign.replace('MANDATORY_CONTAINERS = 15', 'MANDATORY_CONTAINERS = 16', 1), both),
            ('another constant', campaign.replace(REM0038_CONSTANT, REM0038_CONSTANT + 'EXTRA_CONTAINERS = 1\n', 1), both),
            ('limit constant', campaign.replace('FULL_SUITE_LIMIT_SECONDS = 5400', 'FULL_SUITE_LIMIT_SECONDS = 6000', 1), both),
            ('another function changed', campaign.replace(stack, stack.replace('disappeared', 'vanished'), 1), both),
            ('another function added', campaign + '\n\ndef extra_gate() -> None:\n    return None\n', {'main-9b4d3be', CURRENT_PROOF}),
            ('inventory check weakened', campaign.replace('if len(initial) != MANDATORY_CONTAINERS:', 'if len(initial) < MANDATORY_CONTAINERS:', 1), both),
            ('constant used elsewhere', campaign.replace('PART_LIMIT_SECONDS = 2700', 'PART_LIMIT_SECONDS = 180 * MANDATORY_CONTAINERS', 1), both),
            ('literal 11 kept in main', campaign.replace('if len(initial) != MANDATORY_CONTAINERS:', 'if len(initial) != 11:', 1), both),
        ]:
            with self.subTest(change=label):
                self.assertNotEqual(changed, campaign)
                self.assertEqual(self.failing_proofs({self.CAMPAIGN: changed}), expected)

    def test_every_other_workflow_difference_still_fails(self):
        tooling = baseline_text(self.TOOLING)
        self.assertEqual(tooling.count(REM0038_PLACEHOLDERS), 1)
        both = {'main-9b4d3be', 'ast-7cd5f7a', CURRENT_PROOF}
        extra = '          OCOR_LOCAL_EXTRA_PASSWORD=x \\\n'
        rccad = '.github/workflows/ocor-rccad.yml'
        for label, overrides in [
            ('one more placeholder line', {self.TOOLING: tooling.replace(REM0038_PLACEHOLDERS, REM0038_PLACEHOLDERS + extra, 1)}),
            ('placeholder missing', {self.TOOLING: tooling.replace(REM0038_PLACEHOLDERS, REM0038_PLACEHOLDERS.split('\n')[0] + '\n', 1)}),
            ('placeholder duplicated', {self.TOOLING: tooling.replace(REM0038_PLACEHOLDERS, REM0038_PLACEHOLDERS * 2, 1)}),
            ('placeholders in another workflow', {rccad: baseline_text(rccad) + REM0038_PLACEHOLDERS}),
            ('other tooling line', {self.TOOLING: tooling.replace('docker compose -f deploy/bootstrap/compose.yaml config --quiet',
                                                                  'docker compose -f deploy/bootstrap/compose.yaml config', 1)}),
        ]:
            with self.subTest(change=label):
                self.assertEqual(self.failing_proofs(overrides), both)


class Rem0042GuardAdmission(Rem0038GuardAdmission):
    """LOCAL-FULL-SUITE-CAP-90-AMENDMENT (2026-10-26), point 3: the exact REM-0042 delta (limit
    5400 and the 90-minute docstring) is admitted; every other difference still fails. The
    inherited workflow test proves that REM-0042 admits no workflow difference."""

    def test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_literal(self):
        campaign = baseline_text(self.CAMPAIGN)
        self.assertEqual(campaign.count(REM0042_LIMIT[0]), 1)
        self.assertEqual(campaign.count(REM0042_DOCSTRING[0]), 1)
        normalised = normalize_rem0042_campaign(campaign)
        self.assertEqual(normalised.count(REM0042_LIMIT[1]), 1)
        self.assertEqual(normalised.count(REM0042_DOCSTRING[1]), 1)
        self.assertNotIn('5400', normalised)
        self.assertNotIn('90-minute', normalised)
        self.assertEqual(self.failing_proofs({}), set())

    def test_every_other_campaign_difference_still_fails(self):
        campaign = baseline_text(self.CAMPAIGN)
        both = {'main-9b4d3be', 'ast-7cd5f7a', CURRENT_PROOF}
        limit, docstring = REM0042_LIMIT[0], REM0042_DOCSTRING[0]
        for label, changed, expected in [
            ('limit 5401', campaign.replace(limit, 'FULL_SUITE_LIMIT_SECONDS = 5401\n', 1), both),
            ('limit back to 4500 with the 90-minute docstring', campaign.replace(limit, REM0042_LIMIT[1], 1), both),
            ('90-minute docstring missing', campaign.replace(docstring, REM0042_DOCSTRING[1], 1), both),
            ('docstring wording changed', campaign.replace(docstring, docstring.replace('stopping on', 'halting on'), 1), both),
            ('limit duplicated', campaign.replace(limit, limit + limit, 1), both),
            ('limit as an expression', campaign.replace(limit, 'FULL_SUITE_LIMIT_SECONDS = 90 * 60\n', 1), both),
            ('notification threshold', campaign.replace('PO_DECISION_THRESHOLD_SECONDS = 3600', 'PO_DECISION_THRESHOLD_SECONDS = 4500', 1), both),
            ('part limit', campaign.replace('PART_LIMIT_SECONDS = 2700', 'PART_LIMIT_SECONDS = 3240', 1), both),
            ('part rebalance', campaign.replace('PART_REBALANCE_SECONDS = 1800', 'PART_REBALANCE_SECONDS = 2160', 1), both),
            ('observer timeout margin', campaign.replace('default=FULL_SUITE_LIMIT_SECONDS + 60', 'default=FULL_SUITE_LIMIT_SECONDS + 120', 1), both),
            ('deadline message', campaign.replace('f"{limit // 60}-minute campaign limit reached"', 'f"{limit // 60}-minute limit reached"', 1), both),
            ('another constant', campaign.replace(limit, limit + 'EXTRA_LIMIT_SECONDS = 5400\n', 1), both),
        ]:
            with self.subTest(change=label):
                self.assertNotEqual(changed, campaign)
                self.assertEqual(self.failing_proofs({self.CAMPAIGN: changed}), expected)


class Rem0037GuardAdmission(unittest.TestCase):
    """LOCAL-SUITE-SPLIT-REACTIVATION (2026-10-26), point 6, under REM-0038-CAMPAIGN-GUARD-ADMISSION
    condition a: the exact REM-0037 delta (reports/tests/test_local_lane_campaign.py appended to
    the validation-closure guard command) is admitted; every other difference still fails. The
    campaign tests of Rem0038GuardAdmission prove that REM-0037 admits no campaign difference. Since
    OCOR-DEV-REM-0045 the cases mutate the content of 82b71d0 and must also fail the current byte proof."""
    CLOSURE = '.github/workflows/ocor-validation-closure.yml'
    failing_proofs = Rem0038GuardAdmission.failing_proofs

    def test_the_lane_guard_module_runs_in_the_validation_closure_guard_step(self):
        import yaml
        root = Path(__file__).resolve().parents[2]
        steps = yaml.safe_load((root / self.CLOSURE).read_text())['jobs']['validation-closure']['steps']
        guard = [s for s in steps if s.get('name') == REM0037_GUARD_STEP.split('name: ', 1)[1].strip()]
        self.assertEqual(len(guard), 1)
        command = guard[0]['run'].splitlines()[1]
        self.assertIn('--junitxml=reports/tests/guards_junit.xml', command)
        self.assertEqual(command.split().count('reports/tests/test_local_lane_campaign.py'), 1)
        self.assertIn('check_junit', guard[0]['run'])

    def test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_command(self):
        closure = baseline_text(self.CLOSURE)
        added, baseline = REM0037_GUARD_COMMAND
        self.assertEqual(closure.count(added), 1)
        normalised = normalize_rem0037_workflow(self.CLOSURE, closure)
        self.assertNotIn('test_local_lane_campaign', normalised)
        self.assertEqual(normalised.count(baseline), 1)
        self.assertEqual(self.failing_proofs({}), set())

    def test_every_other_workflow_difference_still_fails(self):
        closure = baseline_text(self.CLOSURE)
        added, baseline = REM0037_GUARD_COMMAND
        both = {'main-9b4d3be', 'ast-7cd5f7a', CURRENT_PROOF}
        module = 'reports/tests/test_local_lane_campaign.py'
        rccad = '.github/workflows/ocor-rccad.yml'
        for label, overrides in [
            ('module missing', {self.CLOSURE: closure.replace(added, baseline, 1)}),
            ('module duplicated', {self.CLOSURE: closure.replace(added, added.replace(module, module + ' ' + module), 1)}),
            ('module first', {self.CLOSURE: closure.replace(added, added.replace('reports/tests/test_ci_fuseki_archive.py ' + module, module + ' reports/tests/test_ci_fuseki_archive.py'), 1)}),
            ('another module added', {self.CLOSURE: closure.replace(added, added.replace(module, module + ' reports/tests/test_extra.py'), 1)}),
            ('selection flag added', {self.CLOSURE: closure.replace(added, added.replace(module, module + ' -k not_slow'), 1)}),
            ('tee log changed', {self.CLOSURE: closure.replace(added, added.replace('ci_guards.log', 'ci_guards_lanes.log'), 1)}),
            ('junit path changed', {self.CLOSURE: closure.replace('--junitxml=reports/tests/guards_junit.xml', '--junitxml=reports/tests/lanes_junit.xml', 1)}),
            ('module run in a second step', {self.CLOSURE: closure.replace(REM0037_GUARD_STEP, '      - name: Lane guard\n        run: pytest ' + module + '\n\n' + REM0037_GUARD_STEP, 1)}),
            ('module in another workflow', {rccad: baseline_text(rccad) + '# ' + module + '\n'}),
        ]:
            with self.subTest(change=label):
                path, text = next(iter(overrides.items()))
                self.assertNotEqual(text, baseline_text(path))
                self.assertEqual(self.failing_proofs(overrides), both)


GUARD_BASELINE = '82b71d0db410bcdb8124e8ec8a8235631ecfa1fa'
CURRENT_PROOF = 'bytes-82b71d0'


WORKFLOW_DIR = '.github/workflows'
CAMPAIGN_PATH = 'scripts/run_qualifying_campaign.py'
OBSERVER_PATH = 'scripts/observe_kind_teardown.py'
OBSERVER_CONSTANTS = ('WINDOW_SECONDS', 'POLL_SECONDS', 'SAMPLE_SECONDS', 'KIND_BINARY')


def baseline_bytes(path, revision=GUARD_BASELINE):
    root = Path(__file__).resolve().parents[2]
    return subprocess.check_output(['git', '-C', str(root), 'show', revision + ':' + path])


def baseline_text(path, revision=GUARD_BASELINE):
    return baseline_bytes(path, revision).decode()


def baseline_workflows(revision=GUARD_BASELINE):
    root = Path(__file__).resolve().parents[2]
    listing = subprocess.check_output(['git', '-C', str(root), 'ls-tree', '-r', '--name-only', revision, '--', WORKFLOW_DIR], text=True)
    return sorted(listing.splitlines())


def observer_constants(text):
    tree = ast.parse(text)
    return {t.id: ast.dump(n.value) for n in tree.body if isinstance(n, ast.Assign)
            for t in n.targets if isinstance(t, ast.Name) and t.id in OBSERVER_CONSTANTS}


REM0068_TOOLING = '.github/workflows/ocor-tooling-bootstrap.yml'
REM0068_HEAD_COMMAND = (
    'ocor-runtime/.venv/bin/python scripts/validate_current_evidence_head.py --root .'
)
REM0068_DRIFT_BLOCK = (
    '        run: |\n'
    '          ocor-runtime/.venv/bin/python scripts/validate_evidence_input_drift.py --root .\n'
    '          ocor-runtime/.venv/bin/python scripts/validate_current_evidence_head.py --root .\n'
)
REM0068_DRIFT_LINE = (
    '        run: ocor-runtime/.venv/bin/python scripts/validate_evidence_input_drift.py --root .\n'
)


def normalize_rem0068_workflow(path, text):
    """OCOR-DEV-REM-0068-GUARD-ADMISSION (2026-11-27), option 1.

    Only the exact drift-step block in the tooling workflow returns to the single
    baseline line of 82b71d0. The block and the head-validation command each occur
    exactly once, and the command is absent after the replacement. A missing,
    duplicated or altered block is left unchanged, so the current byte proof fails.
    No other workflow, the supervisor or the observer is rewritten.
    """
    if path != REM0068_TOOLING:
        return text
    if text.count(REM0068_DRIFT_BLOCK) != 1 or text.count(REM0068_HEAD_COMMAND) != 1:
        return text
    replaced = text.replace(REM0068_DRIFT_BLOCK, REM0068_DRIFT_LINE, 1)
    if replaced.count(REM0068_HEAD_COMMAND) != 0:
        return text
    return replaced


REM0076_PATHS = (
    '.github/workflows/ocor-auto-merge.yml',
    '.github/workflows/ocor-lld-add-alignment.yml',
    '.github/workflows/ocor-poc-ci.yml',
    '.github/workflows/ocor-supply-chain.yml',
    '.github/workflows/ocor-tooling-bootstrap.yml',
)
REM0076_PINNED = {
    '.github/workflows/ocor-auto-merge.yml': '508229518e6a3589fcc5f931e6ed05ec36919f1506ff571399a4d0cb950247ed',
    '.github/workflows/ocor-lld-add-alignment.yml': 'e834348cb4be92e7908a18799775330da534d8a872d92eeb074d4498cafda7bd',
    '.github/workflows/ocor-poc-ci.yml': 'd976be5042156fe0647918b4186d5cd4bdc820b24188744d0442c3b719c3fca8',
    '.github/workflows/ocor-supply-chain.yml': '38d3c9790ec6566f75d3f756963aacd17d8c6a70898b2368be931439194ac46a',
    '.github/workflows/ocor-tooling-bootstrap.yml': '4d7544d62fd8c95d1956b08eb43217bd36b5543d7c8e68d108bd3b5d5aac34d9',
}
REM0076_ORIGINAL = {
    '.github/workflows/ocor-auto-merge.yml': 'c3d90ec2b956ce0e859ec8fec61e9d1cf0458b9c6d6977aefc741b2b36b20b06',
    '.github/workflows/ocor-lld-add-alignment.yml': 'c9adf5ac14aefb944e33c6948cf2238b1f6355d4fb744a1fc23ac26ade44e6dc',
    '.github/workflows/ocor-poc-ci.yml': '9b209460e757a91f809aa1f68064191a5dfa9f5f730a14b574076b64fd27e553',
    '.github/workflows/ocor-supply-chain.yml': 'aab635eafb71a3ad705329b8a44d3eba8c06da5688206bd83bb75d2bef34d30d',
    '.github/workflows/ocor-tooling-bootstrap.yml': '82569251c77873e58fe8e2aa7636ff66cad00e8923bcc15bf6bbf5d3edb5369c',
}
REM0076_SUBSTITUTIONS = {
    '.github/workflows/ocor-auto-merge.yml': [
        ('runs-on: ubuntu-24.04', 'runs-on: ubuntu-latest', 1),
    ],
    '.github/workflows/ocor-lld-add-alignment.yml': [
        ('runs-on: ubuntu-24.04', 'runs-on: ubuntu-latest', 1),
        ('uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262', 'uses: actions/checkout@v4', 1),
        ('uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02', 'uses: actions/upload-artifact@v4', 1),
    ],
    '.github/workflows/ocor-poc-ci.yml': [
        ('uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262', 'uses: actions/checkout@v4', 6),
        ('uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065', 'uses: actions/setup-python@v5', 6),
        ('uses: astral-sh/setup-uv@d0cc045d04ccac9d8b7881df0226f9e82c39688e', 'uses: astral-sh/setup-uv@v6', 6),
    ],
    '.github/workflows/ocor-supply-chain.yml': [
        ('uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262', 'uses: actions/checkout@v4', 1),
        ('uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065', 'uses: actions/setup-python@v5', 1),
        ('uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02', 'uses: actions/upload-artifact@v4', 1),
    ],
    '.github/workflows/ocor-tooling-bootstrap.yml': [
        ('uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020', 'uses: actions/setup-node@v4', 1),
    ],
}


def restore_rem0076_pins(path, text):
    """FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10) point 4 and
    OCOR-DEV-REM-0076-S05-GUARD-ADMISSION (2026-12-13) option 1: the exact REM-0076 pin delta.

    Only in memory, for the invariance proofs: the pinned working-tree file returns to its
    pre-pin bytes so that the existing chains still compare against 82b71d0, 9b4d3be, 7cd5f7a
    and 80a97ba. The two digests per path are the authority; value and count of every
    substitution are checked explicitly. Any mismatch fails closed and never returns text.
    """
    if path not in REM0076_PATHS:
        return text
    if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != REM0076_PINNED[path]:
        raise AssertionError('REM-0076 pin drift: ' + path)
    for new, old, count in REM0076_SUBSTITUTIONS[path]:
        if text.count(new) != count:
            raise AssertionError('REM-0076 pin drift: ' + path)
        text = text.replace(new, old)
    if hashlib.sha256(text.encode()).hexdigest() != REM0076_ORIGINAL[path]:
        raise AssertionError('REM-0076 pin drift: ' + path)
    return text


def current_baseline_proof(overrides=None):
    """NORMATIVE-CONFORMANCE-PLAN (2026-10-30) point 9, REM-0038-GUARD-BASELINE-CONSOLIDATION option 1.

    Every workflow and the campaign supervisor must be byte-identical to 82b71d0, and the set of
    workflow files must equal that of 82b71d0 (a workflow added, removed or renamed fails). The
    observer keeps the window, cadence, sampler and kind binary of 82b71d0 and ten-second probe
    timeouts. The working-tree normalisations are the exact deltas already authorised:
    normalize_rem0066_workflow for the OCOR-DEV-REM-0066 route (REM-0066-GUARD-ADMISSION,
    2026-11-15, option 1), whose classify step is option 2 of
    OCOR-DEV-REM-0066-WORKFLOW-PREPARATION (2026-12-08); the counted launcher fragments of the
    campaign supervisor (REM-0063-CI-ARGV-LAUNCHER, 2026-11-20, option 1), each present once and
    restored before this comparison; and the OCOR-DEV-REM-0068 tooling drift-step block
    (OCOR-DEV-REM-0068-GUARD-ADMISSION, 2026-11-27, option 1), and only when that block and the
    head-validation command each occur once. Restoring the 82b71d0 tooling workflow fails this
    proof. On the base of the route proofs, and only there, this guard names the probe branch
    and normalize_rem0066_workflow removes that trigger line first
    (OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06), option F1). Any other difference fails.
    ``overrides`` replaces file text (``None`` removes the file) for the negative cases.
    """
    root = Path(__file__).resolve().parents[2]
    overrides = overrides or {}

    def current(path):
        if path in overrides:
            return None if overrides[path] is None else overrides[path].encode()
        file = root / path
        return file.read_bytes() if file.is_file() else None

    expected = baseline_workflows()
    present = {str(p.relative_to(root)) for p in (root / WORKFLOW_DIR).rglob('*') if p.is_file()}
    present |= {p for p in overrides if p.startswith(WORKFLOW_DIR + '/')}
    present -= {p for p, text in overrides.items() if text is None}
    if sorted(present) != expected:
        raise AssertionError('Workflow set drift from 82b71d0: ' + repr(sorted(set(expected) ^ present)))
    digests = {}
    for path in expected + [CAMPAIGN_PATH]:
        data = current(path)
        if data is not None and path in REM0076_PATHS:
            data = restore_rem0076_pins(path, data.decode()).encode()
        if data is not None and path in REM0066_WORKFLOWS:
            data = normalize_rem0066_workflow(path, data.decode()).encode()
        if path == CAMPAIGN_PATH and data is not None:
            restored = normalize_rem0073_measured_partition(data.decode())
            data = normalize_rem0063_ci_argv_launcher(restored).encode()
        if path == REM0068_TOOLING and data is not None:
            text = data.decode()
            if text.count(REM0068_DRIFT_BLOCK) != 1 or text.count(REM0068_HEAD_COMMAND) != 1:
                raise AssertionError('REM-0068 tooling block is not the single authorised drift step: ' + path)
            data = normalize_rem0068_workflow(path, text).encode()
        if data != baseline_bytes(path):
            raise AssertionError('Byte drift from 82b71d0: ' + path)
        digests[path] = hashlib.sha256(data).hexdigest()
    observer = current(OBSERVER_PATH)
    if observer is None:
        raise AssertionError('Observer missing: ' + OBSERVER_PATH)
    observer = observer.decode()
    if observer_constants(observer) != observer_constants(baseline_text(OBSERVER_PATH)):
        raise AssertionError('Observer constants drift from 82b71d0')
    timeouts = {ast.unparse(k.value) for n in ast.walk(ast.parse(observer))
                if isinstance(n, ast.Call) and ast.unparse(n.func) == 'run_probe'
                for k in n.keywords if k.arg == 'timeout'}
    if timeouts != {'10'}:
        raise AssertionError('Probe timeout drift: ' + repr(sorted(timeouts)))
    return {'baseline': GUARD_BASELINE, 'byte_identical_sha256': digests,
            'observer_constants': sorted(observer_constants(observer)), 'probe_timeouts': sorted(timeouts)}


def current_guard_failures(overrides=None):
    """The single current proof as a set of failed proof names, for the negative cases."""
    try:
        current_baseline_proof(overrides)
    except AssertionError:
        return {CURRENT_PROOF}
    return set()


REM0076_BASE = 'a90ad387a584996df75580ea61c553d5817c790e'
REM0076_PLAN_PATHS = (
    '.github/workflows/ocor-lld-add-alignment.yml',
    'reports/assurance/OCOR-DEV-REM-0076-RCCAD/README.md',
)
REM0076_CLASSES = ('C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8')


def rem0076_pinned(path):
    return (Path(__file__).resolve().parents[2] / path).read_text()


def rem0076_variant(path, kind):
    """One representative of each non-conforming input class of the REM-0076 matrix."""
    text = rem0076_pinned(path)
    new, old, count = REM0076_SUBSTITUTIONS[path][0]
    if kind == 'C2':
        return text.replace(new, new[:-1] + ('0' if new[-1] != '0' else '1'), 1)
    if kind == 'C3':
        return text.replace(new, '', 1)
    if kind == 'C4':
        return text.replace(new, new + '\n' + new, 1)
    if kind == 'C5':
        line = new + '\n'
        assert line in text
        return text.replace(line, '', 1) + line
    if kind == 'C6':
        return None
    if kind == 'C7':
        for n, o, c in REM0076_SUBSTITUTIONS[path]:
            text = text.replace(n, o)
        return text
    if kind == 'C8':
        return text + '\n# unrelated byte\n'
    raise AssertionError(kind)


class Rem0076PinAdmission(unittest.TestCase):
    """FABLE52-ALIGNMENT-GUARD-ENFORCEMENT (2026-12-10) point 4 and
    OCOR-DEV-REM-0076-S05-GUARD-ADMISSION (2026-12-13) option 1: the acceptance matrix of the
    REM-0076 contract. Entry points E1-E4 x input classes C1-C8; E5 is the plan admission of
    the enumerated paths. Every REJECT is an AssertionError, never a PASS."""

    def test_e1_restore_matrix(self):
        for path in REM0076_PATHS:
            with self.subTest(path=path, change='C1'):
                self.assertEqual(hashlib.sha256(restore_rem0076_pins(path, rem0076_pinned(path)).encode()).hexdigest(),
                                 REM0076_ORIGINAL[path])
            for kind in REM0076_CLASSES:
                with self.subTest(path=path, change=kind):
                    with self.assertRaises(AssertionError):
                        restore_rem0076_pins(path, rem0076_variant(path, kind))
            with self.subTest(path=path, change='not admitted'):
                self.assertEqual(restore_rem0076_pins('scripts/run_qualifying_campaign.py', 'x'), 'x')

    def test_e2_current_proof_matrix(self):
        path = REM0076_PATHS[2]
        proof = current_baseline_proof({path: rem0076_pinned(path)})
        self.assertIn(path, proof['byte_identical_sha256'])
        for kind in REM0076_CLASSES:
            with self.subTest(change=kind):
                with self.assertRaises(AssertionError):
                    current_baseline_proof({path: rem0076_variant(path, kind)})

    def test_e3_frozen_history_matrix(self):
        path = REM0076_PATHS[0]
        proof = observation_only_proof({path: rem0076_pinned(path)})
        self.assertIn(path, proof['workflows_unchanged'])
        for kind in REM0076_CLASSES:
            with self.subTest(change=kind):
                with self.assertRaises(AssertionError):
                    observation_only_proof({path: rem0076_variant(path, kind)})

    def test_e5_plan_admission_matrix(self):
        tree = ast.parse((Path(__file__).resolve().parents[2] / 'scripts/validate_ocor_development_plan.py').read_text())
        admitted = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'extension_paths' for t in node.targets):
                admitted = set(ast.literal_eval(node.value))
        self.assertTrue(admitted)
        for path in REM0076_PLAN_PATHS:
            self.assertIn(path, admitted)
        self.assertNotIn('.github/workflows/ocor-lld-add-alignment.yml.mutant', admitted)
        self.assertNotIn('reports/assurance/OCOR-DEV-REM-0076-RCCAD/another.json', admitted)

    def test_the_pin_table_is_recomputed_from_the_base_blobs(self):
        root = Path(__file__).resolve().parents[2]
        for path in REM0076_PATHS:
            with self.subTest(path=path):
                text = subprocess.check_output(['git', '-C', str(root), 'show', REM0076_BASE + ':' + path], text=True)
                self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), REM0076_ORIGINAL[path])
                for new, old, count in REM0076_SUBSTITUTIONS[path]:
                    self.assertEqual(text.count(old), count)
                    text = text.replace(old, new)
                self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), REM0076_PINNED[path])


class GuardBaselineConsolidation(unittest.TestCase):
    """NORMATIVE-CONFORMANCE-PLAN (2026-10-30) point 9, REM-0038-GUARD-BASELINE-CONSOLIDATION option 1:
    one baseline (82b71d0) with byte identity. The probes of fact 6 of the decision request, accepted
    by the normalisation chain, must be rejected."""
    CAMPAIGN = 'scripts/run_qualifying_campaign.py'
    TOOLING = '.github/workflows/ocor-tooling-bootstrap.yml'

    def test_the_working_tree_passes_the_current_proof(self):
        self.assertEqual(current_guard_failures({}), set())

    def test_relocations_of_admitted_fragments_are_rejected(self):
        campaign, tooling = baseline_text(self.CAMPAIGN), baseline_text(self.TOOLING)
        rendering = 'docker compose -f deploy/bootstrap/compose.yaml config --quiet\n'
        self.assertEqual(campaign.count(REM0038_CONSTANT), 1)
        self.assertEqual(tooling.count(REM0038_PLACEHOLDERS), 1)
        self.assertEqual(tooling.count(rendering), 1)
        moved = tooling.replace(REM0038_PLACEHOLDERS, '', 1)
        for label, overrides in [
            ('REM-0038 constant moved to the end of the module',
             {self.CAMPAIGN: campaign.replace(REM0038_CONSTANT, '', 1) + '\n' + REM0038_CONSTANT}),
            ('REM-0038 placeholders moved after the rendering command',
             {self.TOOLING: moved.replace(rendering, rendering + REM0038_PLACEHOLDERS, 1)}),
        ]:
            with self.subTest(change=label):
                path, text = next(iter(overrides.items()))
                self.assertNotEqual(text, baseline_text(path))
                self.assertEqual(current_guard_failures(overrides), {CURRENT_PROOF})

    def test_comment_only_edits_are_rejected(self):
        campaign = baseline_text(self.CAMPAIGN)
        for label, changed in [
            ('REM-0038 constant comment reworded', campaign.replace('# plus Temporal, its PostgreSQL', '# plus Temporal, the PostgreSQL', 1)),
            ('comment appended to the campaign module', campaign + '# note\n'),
        ]:
            with self.subTest(change=label):
                self.assertNotEqual(changed, campaign)
                self.assertEqual(current_guard_failures({self.CAMPAIGN: changed}), {CURRENT_PROOF})

    def test_a_workflow_absent_at_the_baseline_is_rejected(self):
        rccad = baseline_text('.github/workflows/ocor-rccad.yml')
        self.assertEqual(current_guard_failures({'.github/workflows/ocor-extra.yml': rccad}), {CURRENT_PROOF})

    def test_the_baseline_is_the_rem0041_integration_merge_and_an_ancestor(self):
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(GUARD_BASELINE, '82b71d0db410bcdb8124e8ec8a8235631ecfa1fa')
        subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', GUARD_BASELINE, 'HEAD'], check=True)

    def test_the_current_proof_covers_every_workflow_and_the_supervisor(self):
        proof = current_baseline_proof()
        self.assertEqual(sorted(proof['byte_identical_sha256']), sorted(baseline_workflows() + [self.CAMPAIGN]))
        self.assertEqual(len(baseline_workflows()), 8)
        self.assertEqual(proof['observer_constants'], sorted(OBSERVER_CONSTANTS))
        self.assertEqual(proof['probe_timeouts'], ['10'])

    def test_the_frozen_chain_reduces_the_baseline_to_9b4d3be_and_7cd5f7a(self):
        bootstrap_probe_proof(self)
        proof = observation_only_proof()
        self.assertEqual(sorted(proof['workflows_unchanged']), baseline_workflows())
        self.assertEqual(proof['workflows_unchanged'], {p: hashlib.sha256(baseline_bytes(p)).hexdigest() for p in baseline_workflows()})

    def test_a_workflow_removed_or_renamed_is_rejected(self):
        tooling = baseline_text(self.TOOLING)
        for label, overrides in [
            ('removed', {self.TOOLING: None}),
            ('renamed', {self.TOOLING: None, '.github/workflows/ocor-tooling.yml': tooling}),
            ('extension changed', {self.TOOLING: None, '.github/workflows/ocor-tooling-bootstrap.yaml': tooling}),
        ]:
            with self.subTest(change=label):
                self.assertEqual(current_guard_failures(overrides), {CURRENT_PROOF})

    def test_observer_drift_is_rejected(self):
        observer = baseline_text(OBSERVER_PATH)
        for label, old, new in [
            ('window', 'WINDOW_SECONDS = 30.0', 'WINDOW_SECONDS = 31.0'),
            ('poll', 'POLL_SECONDS = 0.5', 'POLL_SECONDS = 1.0'),
            ('sample', 'SAMPLE_SECONDS = 0.2', 'SAMPLE_SECONDS = 0.3'),
            ('probe timeout', 'timeout=10', 'timeout=11'),
        ]:
            with self.subTest(change=label):
                self.assertGreaterEqual(observer.count(old), 1)
                self.assertEqual(current_guard_failures({OBSERVER_PATH: observer.replace(old, new, 1)}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({OBSERVER_PATH: None}), {CURRENT_PROOF})

REM0063_ARGV_FRAGMENTS = (
    ('import signal\nimport struct\nimport subprocess\n',
     'import signal\nimport subprocess\n'),
    ('from collections import Counter\nfrom collections.abc import Mapping\nfrom pathlib import Path\n',
     'from collections import Counter\nfrom pathlib import Path\n'),
    ('raise CampaignError(f"pytest collection failed (exit {result.returncode}): {result.stdout[-2000:]}{result.stderr[-2000:]}")\n    return nodeids\n\n\ndef command_vector_fits(argv: list[str], env: Mapping[str, str]) -> bool:\n    """True when this host can execve ``argv`` with ``env``.\n\n    The kernel counts each string\'s bytes, its NUL and one pointer, plus a\n    second copy of the executable path, and rejects one string of 32 pages\n    or more. ``SC_ARG_MAX`` already includes the environment.\n    """\n    if not argv:\n        return False\n    page = os.sysconf("SC_PAGE_SIZE")\n    limit = os.sysconf("SC_ARG_MAX")\n    pointer = struct.calcsize("P")\n    encoded = [os.fsencode(item) for item in argv]\n    encoded.extend(os.fsencode(f"{key}={value}") for key, value in env.items())\n    if any(len(item) >= 32 * page for item in encoded):\n        return False\n    return sum(len(item) + 1 + pointer for item in encoded) + len(encoded[0]) + 1 <= limit\n\n\n# Same delivery as the lane launchers. The lane module imports this supervisor,\n# so the programs are copied here and that module stays byte-identical.\n# A short process assigns the argv pytest would see after ``python -m pytest``.\n# The interpreter consumes ``-m`` and ``pytest``; copying that execve vector\n# into sys.argv makes ``-m`` a marker expression and deselects the part.\n_PART_PYTEST_LAUNCHER = """\\\nimport json, runpy, sys\nfrom pathlib import Path\nspec_path, output = Path(sys.argv[1]), Path(sys.argv[2])\nselection = json.loads(spec_path.read_text(encoding="utf-8"))["selection"]\nsys.argv = ["pytest", "-v", "--cov=src", "--cov-report=term-missing",\n            "--cov-report=json:" + str(output / "runtime_coverage_post_approval.json"),\n            "--junitxml=" + str(output / "runtime_junit_post_approval.xml"), *selection]\nrunpy.run_module("pytest", run_name="__main__")\n"""\n\n_PART_COLLECT_LAUNCHER = """\\\nimport json, runpy, sys\nfrom pathlib import Path\nselection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["selection"]\nsys.argv = ["pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection]\nrunpy.run_module("pytest", run_name="__main__")\n"""\n\n\ndef _write_selection_spec(spec_path: Path, selection: list[str]) -> None:\n    spec_path.parent.mkdir(parents=True, exist_ok=True)\n    spec_path.write_text(json.dumps({"selection": selection}, sort_keys=True) + "\\n", encoding="utf-8")\n\n\ndef collect_part_selection(directory: Path, selection: list[str], spec_path: Path) -> list[str]:\n    """Direct collection, or the same collection from the selection spec when argv does not fit."""\n    env = pytest_environment(directory)\n    direct = [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection]\n    if command_vector_fits(direct, env):\n        return collect_nodeids(directory, selection)\n    _write_selection_spec(spec_path, selection)\n    completed = subprocess.run(\n        [sys.executable, "-c", _PART_COLLECT_LAUNCHER, str(spec_path)],\n        cwd=directory, env=env, capture_output=True, text=True, timeout=600, check=False)\n    nodeids = [line for line in completed.stdout.splitlines() if "::" in line and not line.startswith(" ")]\n    if completed.returncode or not nodeids or len(nodeids) != len(set(nodeids)):\n        raise CampaignError(f"pytest collection failed (exit {completed.returncode}): {completed.stdout[-2000:]}{completed.stderr[-2000:]}")\n    return nodeids\n\n\ndef part_pytest_command(output: Path, selection: list[str], *, env: Mapping[str, str], spec_path: Path) -> list[str]:\n    """The direct pytest command, or a short launcher when that command does not fit."""\n    direct = [sys.executable, "-m", "pytest", "-v", "--cov=src", "--cov-report=term-missing",\n              f"--cov-report=json:{output / \'runtime_coverage_post_approval.json\'}",\n              f"--junitxml={output / \'runtime_junit_post_approval.xml\'}", *selection]\n    if command_vector_fits(direct, env):\n        return direct\n    _write_selection_spec(spec_path, selection)\n    return [sys.executable, "-c", _PART_PYTEST_LAUNCHER, str(spec_path), str(output)]\n\n\ndef partition_units(nodeids: list[str]) -> list[list[str]]:\n',
     'raise CampaignError(f"pytest collection failed (exit {result.returncode}): {result.stdout[-2000:]}{result.stderr[-2000:]}")\n    return nodeids\n\n\ndef partition_units(nodeids: list[str]) -> list[list[str]]:\n'),
    ('            selection = parts[args.shard_index - 1]\n            if collect_part_selection(suite_repository / "ocor-runtime", selection, output / "part-selection.json") != selection:\n                raise CampaignError("part selection does not collect exactly its node IDs")\n            (output / "partition.json").write_text(json.dumps({\n                "collected_count": len(collected), "collected_sha256": collection_digest(collected),\n                "partition_sha256": partition_digest(parts), "selected": selection,\n                "selected_weight_seconds": sum(node_weight(node) for node in selection),\n                "shard_count": args.shard_count, "shard_index": args.shard_index}, indent=2, sort_keys=True) + "\\n")\n            required_modules = []\n            command = part_pytest_command(output, selection, env=pytest_environment(suite_repository / "ocor-runtime"), spec_path=output / "part-selection.json")\n        else:\n            command.extend(selection)\n        initial = inspect_stack()\n',
     '            selection = parts[args.shard_index - 1]\n            if collect_nodeids(suite_repository / "ocor-runtime", selection) != selection:\n                raise CampaignError("part selection does not collect exactly its node IDs")\n            (output / "partition.json").write_text(json.dumps({\n                "collected_count": len(collected), "collected_sha256": collection_digest(collected),\n                "partition_sha256": partition_digest(parts), "selected": selection,\n                "selected_weight_seconds": sum(node_weight(node) for node in selection),\n                "shard_count": args.shard_count, "shard_index": args.shard_index}, indent=2, sort_keys=True) + "\\n")\n            required_modules = []\n        command.extend(selection)\n        initial = inspect_stack()\n'),
)


# INPUT-PARITY. Restore exactly the stack spans from d1a97178
# before applying any historical normalization.
STACK_SPANS = (
    (2142, 2652, '85d1df815b43be2160c19a10bc88b644fd195e5a1221c2c8697718bce131127d',
     '    def write(self, record: dict[str, Any]) -> None:\n        text = (json.dumps({"observed_unix_ns": time.time_ns(), **record}, sort_keys=True) + "\\n")\n        data = redact(text, self.secrets).encode()\n        with self.lock:\n'),
    (2855, 4266, '6414f7f7d942a20f7f995f859bb1fca641b5e4886ba7719687ea2f277255c185',
     '            self.bytes_written += len(data)\n\n'),
    (5648, 6145, '87328bebb41cb23835bdbf62a62640660a283a2d344349dbcb376d1223c2b001',
     '        if process is not None:\n            if process.poll() is None:\n                process.kill()\n            process.wait(timeout=1)\n            result["exit_code"] = process.returncode\n            if process.stdout is not None:\n                process.stdout.close()\n    result["output"] = data.decode(errors="replace")\n    return result\n'),
    (6147, 7053, 'a8673be1fb78be15adc2ef6a35e5c8f03111a144eab39585c51739701ee901eb',
     'def observe_health_event(event: dict[str, Any], journal: HealthJournal) -> None:\n    actor = event.get("Actor", {})\n    attributes = actor.get("Attributes", {})\n    name, identity = attributes.get("name", ""), actor.get("ID", "")\n    if (event.get("Type") != "container" or event.get("Action") != "health_status: unhealthy"\n            or not isinstance(name, str) or not re.fullmatch(r"ocor-poc-[A-Za-z0-9_.-]+", name)\n            or not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{64}", identity)):\n'),
    (8410, 8923, 'dc99888df79c451a3144288add9457623e5bfaacb37ce99fd502679038a3ee1b',
     '    ids = stack["output"].split()\n    if stack["exit_code"] == 0 and ids and all(re.fullmatch(r"[0-9a-f]{12,64}", value) for value in ids):\n        commands.append(["docker", "stats", "--no-stream", "--format", "{{json .}}", identity, *ids[:MANDATORY_CONTAINERS]])\n    else:\n        journal.write({"kind": "stack_inventory", **stack})\n        commands.append(["docker", "stats", "--no-stream", "--format", "{{json .}}", identity])\n'),
    (9505, 9895, '6bc12bed9d45c572e9faabe97f0d1d1699cc7b75057a21c92de37bc5bc644ec5',
     '\ndef classify_readiness_gate(name: str, state: dict[str, Any], logs: dict[str, Any]) -> str:\n'),
    (10276, 11395, '43a57fb654ddedd828e81f82297201c8c7f59cdd4fc9cb40ab5635dd319be86b',
     '    """\n    if (not re.fullmatch(r"ocor-poc-.+-ocor-ops-[A-Za-z0-9_.-]+", name)\n            or state.get("exit_code") != 0 or logs.get("exit_code") != 0\n            or state.get("truncated") or logs.get("truncated")):\n        return "UNCLASSIFIED"\n    try:\n        health, _ = json.JSONDecoder().raw_decode(state["output"])\n        entries = health["Health"]["Log"]\n        # Only the most recent failed health observation may identify this event.\n        latest = entries[-1]\n        if latest["ExitCode"] == 0 or "HTTP Error 503:" not in latest["Output"]:\n            return "UNCLASSIFIED"\n        for line in reversed(logs["output"].splitlines()):\n            # Docker --timestamps prefixes an RFC3339 timestamp; keep plain JSON\n            # usable for local deterministic diagnostic tests as well.\n            payload = line[line.find("{"):]\n            try:\n                entry = json.loads(payload)\n            except ValueError:\n                continue\n            trace = entry.get("span", {})\n'),
    (11689, 11830, '320687bc72afc7d3a9bb1d09f1c36c3f2268070585b968ae51dd303e3dc61e17',
     '                return "UNCLASSIFIED"\n    except (ValueError, KeyError, IndexError, TypeError, AttributeError):\n        pass\n'),
    (12024, 12921, 'a45eecde0ddace2e1d15114f3db8ed9a1570aa729490ca9c471993920c9e7c2a',
     '        if key in {"MemTotal", "MemAvailable", "MemFree", "SwapTotal", "SwapFree"}:\n            memory[key] = int(value.split()[0])\n    return {"kind": "runner_sample", "sample_interval_seconds": HEALTH_SAMPLE_SECONDS,\n            "load_average": list(os.getloadavg()), "cpu_count": os.cpu_count(),\n            "cpu_ticks": [int(value) for value in Path("/proc/stat").read_text().splitlines()[0].split()[1:]],\n            "memory_kib": memory}\n'),
    (13761, 13979, '6aefeecea29df4f9910477784b41960f9979c86ced7d42df851d3f64ec590094',
     '                journal.write(runner_health_sample())\n            except (OSError, ValueError) as exc:\n                journal.write({"kind": "observer_error", "error": str(exc)})\n'),
    (15088, 15567, '2ced3ec4aa9c4082c933f984785b4e7a1fd20de8aceb0320cd3f3a78978f78b7',
     '                    try:\n                        event = json.loads(line)\n                        if not isinstance(event, dict):\n                            raise ValueError("Docker event must be an object")\n                        observe_health_event(event, journal)\n                    except (ValueError, TypeError, AttributeError) as exc:\n                        journal.write({"kind": "observer_error", "error": str(exc)})\n'),
    (16032, 16312, '6510503214cf4c652a7a06b798ff2fa1ab35bd432d482a528d30bbcc3e37e644',
     '        if events is not None:\n            if events.poll() is None:\n                events.kill()\n            events.wait(timeout=1)\n            if events.stdout is not None:\n                events.stdout.close()\n        (output / "health-observer-status.json").write_text(json.dumps({\n'),
    (17794, 17973, 'b5fd6fd840e1c7b4268c9a0222d18fd33734510dd411ff6bb170944ac44005c3',
     '    try:\n        if process is not None:\n            if process.poll() is None:\n                process.terminate()\n            try:\n                process.wait(timeout=2)\n            except subprocess.TimeoutExpired:\n                os.killpg(process.pid, signal.SIGKILL)\n                process.wait(timeout=1)\n        artifacts = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()\n'),
    (18181, 18478, 'c3c36bb7e908e757c17a4620633610c43740e00321150f9c73d869b762037c50',
     '            "status": "DIAGNOSTIC_ONLY", "observer_exit_code": process.returncode if process is not None else None,\n            "artifacts": artifacts, "interpretation": "REM-0017-CI-0049-RELAY-HEALTH (2026-10-14), option 1",\n        }, indent=2, sort_keys=True) + "\\n")\n'),
    (48128, 49714, '41e1c91462f24e4efacc120b5286ac0558136fd54f25c61ef9221b0bf41be8d3',
     '\ndef check_stack(initial: dict[str, Any], current: dict[str, Any]) -> None:\n    if not initial or initial.keys() != current.keys():\n        raise CampaignError("mandatory stack disappeared")\n    for name, before in initial.items():\n        after = current[name]\n        if (after["Id"] != before["Id"] or after["RestartCount"] != before["RestartCount"]\n                or after["State"].get("StartedAt") != before["State"].get("StartedAt")\n                or not after["State"]["Running"] or after["State"].get("OOMKilled")):\n            raise CampaignError(f"service restarted, stopped or OOM killed: {name}")\n'),
    (50438, 55332, '13b61e8728689153fac7c36a9067224094f47e315eb083cefa829ed14cc8539b',
     '\ndef inspect_stack() -> dict[str, Any]:\n    ids = subprocess.run(["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=ocor-bootstrap"], capture_output=True, text=True, timeout=10, check=True).stdout.split()\n    if not ids:\n        return {}\n    raw = subprocess.run(["docker", "inspect", *ids], capture_output=True, text=True, timeout=10, check=True).stdout\n    return {entry["Name"]: entry for entry in json.loads(raw)}\n\n'),
    (55333, 56606, '1a5c59549eb68281ebad89cebe03d33a875f65fd0af672800186799a4d94e50a',
     'def inspect_kubernetes_runtimes_raw() -> dict[str, dict[str, Any]]:\n    """Observe systemd inside only the disposable OCOR kind nodes.\n\n    A containerd restart does not change Docker\'s container RestartCount.\n    Nodes may appear and disappear as the Kubernetes fixture starts and tears down.\n    """\n    ids = kind_observer.run_probe(["docker", "ps", "-q", "--filter", "label=io.x-k8s.kind.cluster=ocor-poc"],\n                         capture_output=True, text=True, timeout=10, check=True).stdout.split()\n    if not ids:\n        return {}\n    raw = kind_observer.run_probe(["docker", "inspect", *ids], capture_output=True, text=True, timeout=10, check=True).stdout\n    current = {}\n    for node in json.loads(raw):\n        if (not node["Name"].startswith("/ocor-poc-")\n                or node["Config"]["Labels"].get("io.x-k8s.kind.cluster") != "ocor-poc"):\n            raise CampaignError("Kubernetes node outside owned scope")\n        for service in ("containerd", "kubelet"):\n            result = kind_observer.run_probe(["docker", "exec", node["Id"], "systemctl", "show", service,\n                                     "--property=ActiveState,MainPID,NRestarts"],\n                                    capture_output=True, text=True, timeout=10, check=True)\n            values = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)\n            current[node["Id"] + ":" + service] = {\n                "restarts": int(values["NRestarts"]), "active": values["ActiveState"], "pid": int(values["MainPID"]),\n                # The immutable fixture connects this network only after\n                # kind create --wait succeeds, before any workload dispatch.\n                "admitted": "ocor-bootstrap_ocor-bootstrap" in node.get("NetworkSettings", {}).get("Networks", {})}\n    return current\n'),
    (57180, 57605, '4214a71c0f7f3bdbecc0bd52e3b4a7b5eef2a36c2482c322abc783f48b7343e0',
     'def check_kubernetes_runtimes(history: dict[str, dict[str, Any]], current: dict[str, dict[str, Any]]) -> None:\n    for identity, after in current.items():\n'),
    (58127, 58256, '2d075ed8d2d7da4fca7f45cfaaa6081ef2b92f97188411de897dd65dc219bc30',
     '        if not initializing_kubelet and after["active"] == "active" and after["pid"] > 0:\n            history[identity] = after\n\n'),
    (58600, 58659, 'c692154be0061216e24149da7531d007a50e1d10ff5827ce4340e924dad53c7e',
     '        del history[identity]\n\n'),
    (59591, 60803, '8dc8cbc9137e78ae8293173267bb5eb7c313e8bf05598fc679f52ca981fabebf',
     'def stop(process: subprocess.Popen[Any], *, resume: bool = False) -> None:\n    if process.poll() is not None:\n        return\n    os.killpg(process.pid, signal.SIGINT)\n    if resume:\n        os.killpg(process.pid, signal.SIGCONT)\n    try:\n        process.wait(timeout=60)\n    except subprocess.TimeoutExpired:\n        os.killpg(process.pid, signal.SIGKILL)\n        process.wait(timeout=10)\n\n'),
    (65138, 65208, '5125e40e204d0883570025fec0278b0d54c9604f53c54a6765f0353a831d960e',
     '    decision_required = False\n    try:\n'),
    (69895, 70275, '3d1561b3040cd232627e2306b3bfe5930f1e3404318ed2efad3d475715ae336d',
     '        frozen = False\n        if process is not None and process.poll() is None:\n            try:\n                os.killpg(process.pid, signal.SIGSTOP)\n                frozen = True\n            except ProcessLookupError:\n                pass\n        try:\n'),
    (70419, 71522, 'd769b562f8799c03caa27dcfc2aeb4fd5e66a4475663cce856a768ec888ec18a',
     '                redact_campaign_log(repository, output / "kubernetes-diagnostics.log")\n        finally:\n            if process is not None:\n                stop(process, resume=frozen)\n        collect_stack_diagnostics(repository, output / "docker-stats.log")\n        result = {"status": "FAIL", "error": str(exc), "po_decision_required": decision_required}\n        (output / "campaign_result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\\n")\n'),
    (71573, 71809, 'd4d8d4ddfee03c2575f4e71299e3edc3157bf4700318bf0aacd1dd745b0607ee',
     '    finally:\n        if process is not None:\n            stop(process)\n        finish_health_observer(health_observer, output)\n        if observer_thread is not None:\n'),
)
STACK_PREIMAGE = '100c2c573340c336580ab12316a1566a4b7c7dc1ea2c4742fecc8e1a42a01f6d'


# SUPERVISOR-BOUNDARIES. Restore exactly the selection, node and CLI spans from 1cc72bbe
# before applying any historical normalization.
BOUNDARY_SPANS = (
    (26651, 28047, '59c6bd4204e5120ad127e94804f8bfc62954cc6958b0b7b0703b6ada3dbdc4b3',
     '# into sys.argv makes ``-m`` a marker expression and deselects the part.\n_PART_PYTEST_LAUNCHER = """\\\nimport json, runpy, sys\nfrom pathlib import Path\nspec_path, output = Path(sys.argv[1]), Path(sys.argv[2])\nselection = json.loads(spec_path.read_text(encoding="utf-8"))["selection"]\nsys.argv = ["pytest", "-v", "--cov=src", "--cov-report=term-missing",\n'),
    (28276, 28411, 'f148bab40f52d2ab7787326e782e6e0334b0a3eae8767d7680af49d142e0a14a',
     '\n_PART_COLLECT_LAUNCHER = """\\\nimport json, runpy, sys\nfrom pathlib import Path\nselection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["selection"]\nsys.argv = ["pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selection]\n'),
    (28464, 28777, '40dfd4f8efb118574f8dcac807a52dfe79339425c61f65d84ea409d1fe55079e',
     '\ndef _write_selection_spec(spec_path: Path, selection: list[str]) -> None:\n    spec_path.parent.mkdir(parents=True, exist_ok=True)\n    spec_path.write_text(json.dumps({"selection": selection}, sort_keys=True) + "\\n", encoding="utf-8")\n\n'),
    (29164, 29503, 'c18fd76482068b78d81c1fb2933664388bd00367fce1ed1e8dd5fa7ab4648961',
     '        return collect_nodeids(directory, selection)\n    _write_selection_spec(spec_path, selection)\n    completed = subprocess.run(\n        [sys.executable, "-c", _PART_COLLECT_LAUNCHER, str(spec_path)],\n        cwd=directory, env=env, capture_output=True, text=True, timeout=600, check=False)\n'),
    (30367, 30568, 'f15336770a5b97c5d1979a7ed9f22c4569c9f967d1db73ce103fef2693db549e',
     '        return direct\n    _write_selection_spec(spec_path, selection)\n    return [sys.executable, "-c", _PART_PYTEST_LAUNCHER, str(spec_path), str(output)]\n\n'),
    (49305, 49420, '0605e7c5d9d5e5d9692e6254083ce5a46a53855df5d54e567a1a02e373e7a04c',
     '\ndef _running(entry: Any, *, kind: bool = False) -> None:\n    if not isinstance(entry, dict) or not isinstance(entry.get("State"), dict):\n'),
    (49530, 49891, '797a9feda5be36d09a368b9b767cd5cef691b22b85aad2159b25b2103763f72e',
     '    if (not isinstance(identity, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", identity)\n            or not _counter(entry.get("RestartCount", 0 if kind else None))\n            or state.get("Running") is not True or state.get("OOMKilled", False if kind else None) is not False\n            or ("StartedAt" in state and (not isinstance(state["StartedAt"], str) or not state["StartedAt"].strip()))):\n'),
    (53405, 53545, '7f794c564f3e310f6ccfc8b185a0782098c9aee7f615a7fa6b8a11ef04ede094',
     '    for requested, entry in zip(ids, entries, strict=True):\n        # Only a running-only kind summary may omit the counters. A full\n        # network snapshot must carry both before bootstrap grace is possible.\n        _running(entry, kind=kind and isinstance(entry, dict) and "NetworkSettings" not in entry)\n        identity, name = entry["Id"], entry.get("Name")\n'),
    (54083, 55224, '56e488e099029af596688e9b965e5b60807dcd19c90c5e8e11abd19a55c1e19d',
     '            raise CampaignError("Docker identity mismatch or outside owned scope")\n        if not kind and (not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\\.[0-9]+)?Z",\n'),
    (57233, 57412, '9ae2ede505a5a787d193abe0ea96fa5b7e4e9653eb3d6c3b83877ed4e8658a95',
     '    for node in _inventory(kind=True):\n        settings = node.get("NetworkSettings")\n        # No bootstrap grace without explicit evidence of network membership.\n        admitted = True\n        if "NetworkSettings" in node:\n            if not isinstance(settings, dict) or not isinstance(settings.get("Networks"), dict):\n                raise CampaignError("invalid kind network inventory")\n            networks = settings["Networks"]\n            if any(not name or not isinstance(net, dict) for name, net in networks.items()):\n                raise CampaignError("invalid kind network")\n            admitted = "ocor-bootstrap_ocor-bootstrap" in networks\n        for service in ("containerd", "kubelet"):\n'),
    (63235, 63381, '3223cccbeb418da89c1a7919c526fcbef52d68785d10b4a1aa0374d85281d1ca',
     '            parser.error("health observation requires --execute and a bounded timeout")\n        return run_health_observer(args.output_dir.resolve(), args.observer_timeout, args.observer_since or int(time.time()))\n    if bool(args.repository) != bool(args.expected_head):\n'),
    (64039, 65403, 'd03e933a22f64cfaa811e2c9d1741881e8b9d95107990acc3808c8266d6502b4',
     '        parser.error("--shard-count requires --shard-index or --aggregate")\n    repository = Path(__file__).resolve().parents[1]\n'),
    (65996, 66398, 'f04c5e97bca14d4851844f353143e74f4e2cc043a6320ca3c2f1342903b82251',
     '        return 0\n    output = args.output_dir.resolve()\n    output.mkdir(parents=True, exist_ok=True)\n    if args.aggregate:\n        try:\n            if args.expected_head:\n                verify_revision(suite_repository, args.expected_head)\n            summary = aggregate(args.aggregate.resolve(), suite_repository, args.shard_count, output, required_modules=required_modules)\n            if args.expected_head:\n                verify_revision(suite_repository, args.expected_head)\n        except (CampaignError, OSError, subprocess.SubprocessError) as exc:\n            (output / "campaign_result.json").write_text(json.dumps({"status": "FAIL", "mode": "AGGREGATE", "error": str(exc)}, indent=2, sort_keys=True) + "\\n")\n            print(json.dumps({"status": "FAIL", "error": str(exc)}))\n            return 1\n        print(json.dumps(summary))\n'),
)
BOUNDARY_PREIMAGE = 'dc35b05f17fbb2bb4bf83dcfc33cb3303d5d9beccbed2b6ecb7505ba069c31ad'


# INPUT-PARITY. Reverse only the finalisation changes before all previous proofs.
FINALIZATION_SPANS = (
    (67048, 67283, 'cee1d3e2031d0e2cb5a2f083d33aa049537e5b19c75ebc044f5b4eb376808c3b',
     '    shutdown_attempted = False\n    try:\n'),
    (71301, 71836, '541bf97eb6f815f70cfc053afb37c9823cb4135509a212b197d94ac3bf28d1e4',
     '            result.update({"shard_index": args.shard_index, "shard_count": args.shard_count, "limit_seconds": limit,\n                           "rebalance_required": decision_required, "po_decision_required": False})\n        (output / "campaign_result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\\n")\n        print(json.dumps(result))\n        return 0\n    except (CampaignError, kind_observer.TeardownObservationError, OSError, subprocess.SubprocessError, KeyError, ValueError) as exc:\n        # Suspend the owned pytest process group immediately. Preserve the node\n        # for diagnostics, then deliver SIGINT before resuming fixture teardown.\n        frozen = False\n        cleanup_errors = []\n'),
    (73127, 75786, '32e49ad89bec3ff0648cdea36f09e804251f2f3fa705aa9e453c8f1f93849bd2',
     '        result = {"status": "FAIL", "error": str(exc), "po_decision_required": decision_required}\n        if cleanup_errors:\n            result["cleanup_errors"] = cleanup_errors\n        (output / "campaign_result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\\n")\n        print(json.dumps(result))\n        return 1\n    finally:\n        try:\n            if process is not None and not shutdown_attempted:\n                stop(process)\n        finally:\n            finish_health_observer(health_observer, output)\n        if observer_thread is not None:\n            kind_observer.stop_sampler(observer_thread)\n            (output / "kind-teardown-observations.json").write_text(json.dumps({\n                "removals": kind_observer.REMOVALS, "rejections": kind_observer.REJECTIONS,\n                "window_seconds": kind_observer.WINDOW_SECONDS,\n                "remover_observations": kind_observer.REMOVER_OBSERVATIONS,\n                "probe_observations": kind_observer.PROBE_OBSERVATIONS,\n                "bootstrap_recoveries": kind_observer.BOOTSTRAP_RECOVERIES,\n            }, indent=2, sort_keys=True) + "\\n")\n        recorder_error = None\n        if recorder is not None:\n            try:\n                recorder.finish()\n            except (OSError, ValueError, subprocess.SubprocessError, RuntimeError, KeyError, TypeError, AttributeError) as exc:\n                recorder_error = str(exc)\n                (output / "campaign_result.json").write_text(json.dumps({"status": "FAIL", "error": recorder_error}, indent=2, sort_keys=True) + "\\n")\n        if process is not None:\n            redact_campaign_log(repository, output / "post_remediation_runtime.log")\n            if junit.exists():\n                redact_campaign_log(repository, junit)\n        if recorder_error is not None:\n            print(json.dumps({"status": "FAIL", "error": recorder_error}))\n            return 1\n'),
)
FINALIZATION_PREIMAGE = '2e48e2fdf6eb61895a05dbe37126d30397ba2f2143b0e0afce40db726f482fdd'


# Reverse only the private publication delta before the historical checks.
PUBLICATION_SPANS = (
    (607, 651, '29c440a60fa66eb7c7fd41f0c9fa3c12b406a0c395d033d329973cde1ffeb58b',
     'import sys\nimport threading\n'),
    (27917, 28265, 'e70278b0ee8db9d7726193bb9a15880eac8977c16ba3ae4fada7803d890d165b',
     '_PART_PYTEST_LAUNCHER = _SELECTION_READER + """\\\noutput = Path(sys.argv[2])\nsys.argv = ["pytest", "-v", "--cov=src", "--cov-report=term-missing",\n            "--cov-report=json:" + str(output / "runtime_coverage_post_approval.json"),\n            "--junitxml=" + str(output / "runtime_junit_post_approval.xml"), *selection]\nrunpy.run_module("pytest", run_name="__main__")\n'),
    (29846, 30438, 'ab4afafd570a7d31071905801f11b4f6501b1658104e47312eaf72453c56467c',
     '\ndef part_pytest_command(output: Path, selection: list[str], *, env: Mapping[str, str], spec_path: Path) -> list[str]:\n    """The direct pytest command, or a short launcher when that command does not fit."""\n    direct = [sys.executable, "-m", "pytest", "-v", "--cov=src", "--cov-report=term-missing",\n              f"--cov-report=json:{output / \'runtime_coverage_post_approval.json\'}",\n              f"--junitxml={output / \'runtime_junit_post_approval.xml\'}", *selection]\n    if command_vector_fits(direct, env):\n'),
    (30460, 30677, 'b477797d3c55830009bc9ef096057b9e34cbfeb4a4f2353d84eae1ce78e88780',
     '    digest = _write_selection_spec(spec_path, selection)\n    return [sys.executable, "-c", _PART_PYTEST_LAUNCHER.replace("EXPECTED_SHA256", digest), str(spec_path), str(output)]\n\n'),
    (64766, 65087, 'cc59b0fc42c2754023897fb8517a2230a5fa3680e45c3e87a7d65cf43193aa24',
     '                else "AGGREGATE" if args.aggregate else "SHARD" if args.shard_index else "FULL")\n        failure = {"status": "FAIL", "mode": mode, "error": str(exc) or type(exc).__name__,\n                   "error_type": type(exc).__name__}\n'),
    (66586, 68955, 'ee2a9956c59062024c55ef52726e19f307444432e48f86c270f761543559f11e',
     '        return 0\n    junit = output / "runtime_junit_post_approval.xml"\n    sharded = args.shard_index is not None\n'),
    (69521, 69672, '95c595ad119264254a648d613b281bc71a6fb50ab7426f9d128e079202f875a6',
     '    cleanup_errors: list[str] = []\n    target = output / "campaign_result.json"\n    try:\n        # A previous invocation must not appear successful during this run.\n        target.unlink(missing_ok=True)\n        if args.expected_head:\n'),
    (70881, 71104, '765ababa481e21a7d2645194b06edca172f1950520172b2f02df6c786f326db8',
     '            required_modules = []\n            command = part_pytest_command(output, selection, env=pytest_environment(suite_repository / "ocor-runtime"), spec_path=output / "part-selection.json")\n        else:\n'),
    (71543, 71737, 'ce1ea077a48cc592e5573ef5ea7bf722cefc5862ef154c0bc70a12f7c715dd50',
     '        start = time.monotonic()\n        with (output / "post_remediation_runtime.log").open("w") as log:\n            process = subprocess.Popen(command, cwd=suite_repository / "ocor-runtime",\n'),
    (72148, 72370, '72f5ac2bafb3960c78329c8c865e0eb53eab3272614fd69ebba4119f904a18bc',
     '                current = inspect_kubernetes_runtimes()\n                with (output / "kubernetes-runtime.log").open("a") as runtime_log:\n                    runtime_log.write(json.dumps(current, sort_keys=True) + "\\n")\n'),
    (74525, 74829, '824f770a7930776b045cfe03d4d72c942815b6fe4bc1568fe2741f3a8900a86a',
     '        try:\n            collect_kubernetes_diagnostics(output / "kubernetes-diagnostics.log")\n            if (repository / ".ocor/bootstrap.env").exists():\n                redact_campaign_log(repository, output / "kubernetes-diagnostics.log")\n        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as diagnostic_error:\n'),
    (75211, 75524, '2ecd2aedc9ce1e99ba688bf31be39db78524925d30ccd58dd349ec67fb11f7fb',
     '        try:\n            collect_stack_diagnostics(repository, output / "docker-stats.log")\n        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as stack_error:\n'),
    (76388, 76629, 'bd3542d58384ce61968245f511b3966bb983695dbc80153db0045211f61c1b17',
     '            try:\n                (output / "kind-teardown-observations.json").write_text(json.dumps({\n                    "removals": kind_observer.REMOVALS, "rejections": kind_observer.REJECTIONS,\n'),
    (76933, 77231, 'e9fd7c72d395c785316b72bff5c1c174fafd20ace3b1e39594ec11f1348c4d74',
     '                }, indent=2, sort_keys=True, allow_nan=False) + "\\n")\n            except (OSError, TypeError, ValueError, RecursionError) as exc:\n                cleanup_errors.append(f"sampler export: {type(exc).__name__}")\n'),
    (77516, 77935, '725fec72cd44ffa13603602eeff130fb923c41df8ba97890e9ae649b5ef88b0a',
     '        if process is not None:\n            for path in (output / "post_remediation_runtime.log", junit):\n                try:\n                    if path != junit or junit.exists():\n                        redact_campaign_log(repository, path)\n                except (OSError, ValueError, RuntimeError) as exc:\n'),
    (78229, 78960, '72a41cbef274352f0e7f376589bed5c36c39df3fa8daee3b77b4982b2b235f5a',
     '        result["cleanup_errors"] = cleanup_errors\n    target.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\\n")\n    print(json.dumps(result, allow_nan=False))\n    return 0 if result["status"] == "PASS" else 1\n\n'),
)
PUBLICATION_PREIMAGE = '1c86f58e332029c8af9d72e10bfc20b64026ddbca640789d9b23eb8c58e416bb'


# Reverse only the redaction input changes before the publication proof.
REDACTION_SPANS = (
    (843, 981, '480b150c2fff98f7e2eda0a5cafcc7fa210b35db7989bc080055ef70ce013adf',
     'import generate_campaign_weights as weights\nimport observe_kind_teardown as kind_observer\n'),
    (1889, 2108, '15bcf86f9329c64b558d02d51b3730f4721df7f148cc23669dd9cf1c7b8da7af',
     '\n    def __init__(self, output: Path, secrets: list[str], *, max_bytes: int = HEALTH_DATA_LIMIT):\n        self.path = output / "health-observer.jsonl"\n'),
    (2236, 2983, 'aa385f77bd145dfd9bc42ffc271b884e63d4f0735024da38c5b8ef9691928f73',
     '        self.lock = threading.Lock()\n\n    def write(self, record: dict[str, Any]) -> None:\n        # Redact before JSON escaping can split a credential across escape sequences.\n'),
    (8010, 8154, '888cf6bcde81e456d87fd42f1f1c9a3e43c22a16247b5e3863783859378d2659',
     '                   "docker_time_ns": event.get("timeNano")})\n    health_state = health_command([\n'),
    (8931, 9206, '45bad232111028bd040014d6f6b7dd832590ad3c34c729a82c1ccdd1ebddcc8a',
     '            commands.append(["docker", "logs", "--timestamps", "--tail", "200", f"ocor-bootstrap-{upstream}-1"])\n    stack = health_command(["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=ocor-bootstrap"])\n'),
    (9813, 9942, '0b3f526a4baaece098e22b8412935d7a33b45854880794429ecdf021305fa11c',
     '    for command in commands:\n        diagnostic = health_command(command)\n'),
    (13973, 14566, '00bfabb0058e7a59cd8293480767eb55da6e16a647e854db56cffa0a8191cee7',
     '    repository = Path(__file__).resolve().parents[1]\n    secrets = []\n    env_file = repository / ".ocor/bootstrap.env"\n    if env_file.is_file():\n        secrets = [line.split("=", 1)[1] for line in env_file.read_text().splitlines()\n                   if "=" in line and line.split("=", 1)[0].endswith(("TOKEN", "PASSWORD"))]\n    journal = HealthJournal(output, secrets)\n    finished = threading.Event()\n'),
    (17174, 17604, '00b46e1652b7dba2099582bc940e97d609e06d9b811ffec32a727a61118e1f97',
     '                journal.write({"kind": "observer_error", "error": "EVENT_CLEANUP", "failures": errors})\n        (output / "health-observer-status.json").write_text(json.dumps({\n            "status": "DIAGNOSTIC_ONLY", "bytes_written": journal.bytes_written,\n            "truncated": journal.truncated, "max_bytes": HEALTH_DATA_LIMIT,\n'),
    (17838, 18969, '6220287bb096c8a58e5a2e5fb2552c6e5d676913a12bd3adda9b9451fa2d3c35',
     '\ndef start_health_observer(output: Path, limit: int) -> subprocess.Popen[Any] | None:\n    try:\n        return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--execute", "--observe-health",\n'),
    (19070, 19440, 'c7a296558bf47b9418bc46df01b9d31310994a9d10a8fbfe4d4c1bdd54c12a8f',
     '                                 "--observer-since", str(int(time.time()))],\n                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)\n    except (OSError, subprocess.SubprocessError) as exc:\n        try:\n            (output / "health-observer-status.json").write_text(json.dumps({\n                "status": "OBSERVER_START_FAILED_DIAGNOSTIC_ONLY", "error": str(exc)}, indent=2, sort_keys=True) + "\\n")\n        except OSError:\n            print(json.dumps({"health_observer_error": str(exc), "status": "DIAGNOSTIC_ONLY"}), file=sys.stderr)\n        return None\n'),
    (20351, 20554, '7a869cac44df8fe70e92f0a62394a4b1972b9c029654c7f7139e8e979c5e8b44',
     '        # Even inability to write diagnostic output cannot change pytest\'s result.\n        print(json.dumps({"health_observer_error": str(exc), "status": "DIAGNOSTIC_ONLY"}), file=sys.stderr)\n\n'),
    (69322, 69913, '4f9692eee1fea08f6ef377e981d0b322ff1372272b2fdd36b6db3d9397338836',
     '\ndef _campaign_secrets(repository: Path) -> list[str]:\n    lines = (repository / ".ocor/bootstrap.env").read_text(encoding="utf-8").splitlines()\n    values = [line.split("=", 1)[1] for line in lines\n              if "=" in line and line.split("=", 1)[0].endswith(("TOKEN", "PASSWORD"))]\n    if not values or not all(values):\n        raise CampaignError("missing redaction credentials")\n    return values\n'),
    (69914, 70521, '4f6c855c64da0fd67495045bd5c6262fa5d91626729d2f1f72d3183492a12401',
     "\ndef _publish_report(repository: Path, source: Path, output: Path, secrets: list[str]) -> None:\n    # Never rename the producer's inode. A descendant could still hold an\n"),
    (70844, 71050, '0d73195957e7eb3a9d861f8407d424c2f14be8b6b4b6ce77483a90b2e7f9a804',
     '        safe = snapshot.read_text()\n        if not secrets or _campaign_secrets(repository) != secrets or redact(safe, secrets) != safe:\n            raise CampaignError("redaction inputs changed or output incomplete")\n'),
    (71943, 72196, 'd7cc5be3be56817e871ec7039204e95a12600dd57dbae0705feccc1911fa5ee6',
     '    cleanup_errors: list[str] = []\n    secrets: list[str] = []\n    try:\n        secrets = _campaign_secrets(repository)\n        if args.expected_head:\n'),
    (73898, 74080, '4c1cc560433d3cdb6a79304fd11a22d3368063dea0ba44d30844b717c8e49bda',
     '        recorder = SessionRecorder(repository)\n        health_observer = start_health_observer(output, limit)\n        kubernetes_history: dict[str, dict[str, Any]] = {}\n'),
    (77140, 77370, '983c76fba6fbe37e8032b58e1860baca497c7da56fa1ad414446fa9caadf7727',
     '            collect_kubernetes_diagnostics(diagnostics)\n            _publish_report(repository, diagnostics, output, secrets)\n        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as diagnostic_error:\n'),
    (77871, 78069, '62627268b8bdd3892b2fab5b95b9306cc218a8364e1cc14b35359272904f6e84',
     '            if stats.exists():\n                _publish_report(repository, stats, output, secrets)\n        except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as stack_error:\n'),
    (79478, 79701, '3d48a5b8efd95403142648288dd38ad36c5800cc3d6e6e4545f06f44b89a547a',
     '                }, indent=2, sort_keys=True, allow_nan=False) + "\\n")\n                _publish_report(repository, observations, output, secrets)\n            except (OSError, TypeError, ValueError, RuntimeError) as exc:\n'),
    (80313, 80488, '857d47a34470a5cbccc3775d9bec808a12e1eebb51a4a5a6d75a97f6a3dbaf8c',
     '                        continue\n                    _publish_report(repository, path, output, secrets)\n                except (OSError, ValueError, RuntimeError) as exc:\n'),
    (80782, 81384, 'b62ce46531804a8642fe2f81b1ef577058508ec84f18e7c3d5346413315f787c',
     '        result["cleanup_errors"] = cleanup_errors\n    if result["status"] == "FAIL":\n        # Collection errors and exceptions from cleanup can include tool output.\n        try:\n            if not secrets or _campaign_secrets(repository) != secrets:\n                raise CampaignError("redaction inputs changed")\n            result["error"] = redact(result["error"], secrets)\n            if cleanup_errors:\n                result["cleanup_errors"] = [redact(message, secrets) for message in cleanup_errors]\n        except (OSError, ValueError, RuntimeError):\n            return {"status": "FAIL", "error": "campaign diagnostics redaction failed",\n                    "po_decision_required": decision_required}\n    return result\n'),
)
REDACTION_PREIMAGE = '482910bd80be00f2dd73c6a1e32fa17498341cac992c89acb551b659a0cb2311'
REDACTION_POSTIMAGE = 'ff6c80e1a30cf73f955c986340babd26aa5367da57930e9ec18ebb3843bfc6f3'

def normalize_redaction(text):
    restored = text
    for start, stop, digest, previous in reversed(REDACTION_SPANS):
        block = text[start:stop]
        if hashlib.sha256(block.encode()).hexdigest() != digest or text.count(block) != 1:
            raise AssertionError(f'Unexpected redaction span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if (hashlib.sha256(text.encode()).hexdigest() != REDACTION_POSTIMAGE
            or hashlib.sha256(restored.encode()).hexdigest() != REDACTION_PREIMAGE):
        raise AssertionError('Supervisor drift outside redaction spans')
    return restored


def normalize_publication(text):
    text = normalize_redaction(text)
    restored = text
    for start, stop, digest, previous in reversed(PUBLICATION_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected publication span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != PUBLICATION_PREIMAGE:
        raise AssertionError('Supervisor drift outside publication spans')
    return restored


def normalize_finalization(text):
    text = normalize_publication(text)
    restored = text
    for start, stop, digest, previous in reversed(FINALIZATION_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected finalization span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != FINALIZATION_PREIMAGE:
        raise AssertionError('Supervisor drift outside finalization spans')
    return restored


def normalize_boundaries(text):
    text = normalize_finalization(text)
    restored = text
    for start, stop, digest, previous in reversed(BOUNDARY_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected boundary span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != BOUNDARY_PREIMAGE:
        raise AssertionError('Supervisor drift outside boundary spans')
    return restored


def normalize_stack_observation(text):
    text = normalize_boundaries(text)
    restored = text
    for start, stop, digest, previous in reversed(STACK_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected stack span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != STACK_PREIMAGE:
        raise AssertionError('Supervisor drift outside stack spans')
    return restored


# INPUT-PARITY. Restore exactly the data-reader spans from 167c5935
# before applying any historical normalization.
PARITY_SPANS = (
    (18654, 18941, '1c6707b22e2129b154b4e96f146e0d043ff3f5f4ae08695eaed9c3823d676746',
     '        for key, stats in functions.items():\n            require(key.count("::") == 1 and all(field.strip() for field in key.split("::"))\n                    and "[" not in key, "invalid function key")\n            require(isinstance(stats, dict) and set(stats) == {"count", "mean", "maximum"}\n'),
    (31737, 31869, '5413ceeffa4d6b657351df0094745bf4fd91c0d49612eba25070625b18d59293',
     '    try:\n        data = weights.document(path.read_bytes())\n        # Escaped unpaired surrogates survive json.loads and ASCII serialisation.\n        json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")\n        return data\n    except (OSError, ValueError, RecursionError, OverflowError) as exc:\n'),
    (31994, 32225, '2b87df701bdfff0e5d9795fbda6b26a29983ccb918e5a8c75f534ca5acd57a80',
     '\n    if path.resolve() != path or not path.is_file():\n        raise ValueError("invalid guard file")\n'),
    (34009, 34302, 'b75265981e4223f341b79b5ee6cd08513c773ad862cbcf65ca70194bff32a609',
     '    try:\n        checkout = Path(__file__).resolve().parents[1]\n        measured = guard and not part and path.absolute() == checkout / "reports/tests/guards_junit.xml"\n'),
    (36221, 36664, 'b7ce484338a7706c6b5233a5cd8d14c7c78592c4b1d27f91c4cdbd51b473c800',
     '                    raise CampaignError("nonqualifying JUnit case: " + "::".join(identity))\n                cases.append(identity)\n        counts = {"tests": len(cases), "failures": 0, "errors": 0, "skipped": 0}\n        if root.tag == "testsuites" and any(root.get(k, str(n)) != str(n) for k, n in counts.items()):\n            raise CampaignError("nonqualifying JUnit: incorrect wrapper totals")\n        if len(list(root.iter("testcase"))) != len(cases) or len(list(root.iter("testsuite"))) != len(suites):\n            raise CampaignError("nonqualifying JUnit: nested suite or case")\n        for node in root.iter():\n            if node.tag in {"failure", "error", "skipped"}:\n                raise CampaignError("nonqualifying JUnit: non-passing result")\n            if node.tag in {"testsuites", "testsuite", "testcase"} and "time" in node.attrib:\n                weights.nanoseconds(node.attrib["time"])\n        if len(set(cases)) != len(cases):\n'),
)
PARITY_PREIMAGE = '78207e7439e221a423fc45e84309c900e2d46631263fd0dc82c42fbb57fd644a'


def normalize_campaign_data(text):
    text = normalize_stack_observation(text)
    restored = text
    for start, stop, digest, previous in reversed(PARITY_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected campaign data span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != PARITY_PREIMAGE:
        raise AssertionError('Supervisor drift outside campaign data spans')
    return restored


# REM-0073-GUARD-SUBTESTS. New spans include one context line on
# either side. Each preimage below comes from 6a30cd4d.
GUARD_REPORT_SPANS = (
    (32124, 33981, '85562ee3913a951be647978c87a7cb1131b84c29281a9a267bc509e5601e2a9e',
     '\ndef _junit_snapshot(\n    path: Path, *, part: bool = False, required_modules: list[str] | None = None,\n) -> tuple[ET.Element, dict[str, int], list[tuple[str, str]]]:\n'),
    (34065, 34408, '8f636c59152610a124352b356c681b6bf5ea3b11c100da9c81677fc3af0f83b9',
     '    try:\n        text = path.read_bytes().decode("utf-8-sig")\n        if "\\x00" in text or text.startswith("\\ufeff"):\n'),
    (34802, 35012, 'a98786d132235a7b7eecec243cd4351077e2e1ca7aaebba3e69cb7ec1d0cec2f',
     '        suites = list(root) if root.tag == "testsuites" else [root]\n        if not suites or (part and len(suites) != 1):\n            raise CampaignError("nonqualifying JUnit: wrong suite count")\n'),
    (35144, 35680, '4d220942958ccbfede61101fb578569864ccb4bae7ac70a38ac8b6c73cb5636c',
     '            children = suite.findall("testcase")\n            if (suite.tag != "testsuite" or not children\n                    or any(child.tag not in allowed | {"testcase"} for child in suite)\n                    or suite.get("tests") != str(len(children))\n                    or any(suite.get(key, "" if part else "0") != "0"\n                           for key in ("errors", "failures", "skipped"))):\n'),
    (35800, 36085, 'd447bca2e2285cbdb3d94e2e2d5b797d840522d5672f08a2731b3922bdb3a712',
     '                identity = (case.get("classname", ""), case.get("name", ""))\n                if part and (not all(field.strip() for field in identity) or "time" not in case.attrib):\n                    raise CampaignError("nonqualifying JUnit: missing identity or time")\n'),
    (46131, 46308, 'c94f7843887a8567ed817abf4c2bcd81dbe186afa8c7d625a1b7af295e4bda8c',
     'def check_junit(path: Path, *, required_modules: list[str] | None = None) -> dict[str, int]:\n    return _junit_snapshot(path, required_modules=required_modules)[1]\n\n'),
)
GUARD_REPORT_PREIMAGE = '314043f5e6479b94aba31369e396bde827c95032025411e5e51aae799f90e849'


def normalize_guard_report(text):
    text = normalize_campaign_data(text)
    restored = text
    for start, stop, digest, previous in reversed(GUARD_REPORT_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected guard report span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != GUARD_REPORT_PREIMAGE:
        raise AssertionError('Supervisor drift outside guard report spans')
    return restored


class GuardReportAdmission(unittest.TestCase):
    def test_exact_input_spans_and_unchanged_surroundings(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_guard_report(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), GUARD_REPORT_PREIMAGE)
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: text}), set())
        for start, stop, *_ in GUARD_REPORT_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block,
                            text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


# REM-0073-SUPERVISOR-INPUTS. New spans include one context line on
# either side. Each preimage below comes from b04ef371.
SUPERVISOR_SPANS = (
    (31692, 35720, 'f31c9bbf527495de89f7b91de5e45c44338d0306c93446a8e40ac2b71475bf05',
     '\ndef junit_cases(path: Path) -> list[tuple[str, str]]:\n    """Every executed case; a case with failure, error or skip is nonqualifying."""\n    check_junit(path)\n    cases = []\n    for case in ET.parse(path).getroot().iter("testcase"):\n        if any(child.tag in ("failure", "error", "skipped") for child in case):\n            raise CampaignError(f"nonqualifying JUnit case: {case.get(\'classname\')}::{case.get(\'name\')}")\n        cases.append((case.get("classname", ""), case.get("name", "")))\n    return cases\n\n'),
    (37090, 37247, '7fc115c2aec48da37c65be05f6b25beaf02d8a9fe70b2e0b26394374e342f4f6',
     '        for meta_path in sorted(parts_dir.rglob("partition.json")):\n            meta = weights.document(meta_path.read_bytes())\n            index = meta.get("shard_index")\n'),
    (37800, 37901, 'b71cdb0f9871ef7e40032dc58f6e51790a9e7ee1af865c0442cfb5d905e7b1c6',
     '        durations: list[float] = []\n        cases_by_part = []\n        for index in range(1, count + 1):\n'),
    (38900, 39169, '3cf1eb54527acbb02a65d21950b60287d6ae896a4d97364b9ed46964b5e0190f',
     '                raise CampaignError(f"part {index} selection differs from the deterministic partition")\n            result = weights.document((directory / "campaign_result.json").read_bytes())\n            if (result.get("status") != "PASS" or type(result.get("shard_index")) is not int\n'),
    (39482, 39761, '2f05589afcecf5c12810b953de8ab9c52a3cdd4ab067ab3dee78f11d226c372c',
     '            check_deadline(duration, limit=PART_LIMIT_SECONDS, threshold=PART_REBALANCE_SECONDS)\n            cases = junit_cases(directory / "runtime_junit_post_approval.xml")\n            cases_by_part.append(directory / "runtime_junit_post_approval.xml")\n            executed.extend(cases)\n'),
    (41065, 41745, '7265cd132d022eec1ff78bb562ecea02ed47f0c4665344e81923bc226399dd33',
     '        merged = ET.Element("testsuites")\n        for index, path in enumerate(cases_by_part, start=1):\n            root = ET.parse(path).getroot()\n            for suite_element in ([root] if root.tag == "testsuite" else list(root.iter("testsuite"))):\n                suite_element.set("name", f"{suite_element.get(\'name\', \'pytest\')}-part-{index}")\n                merged.append(suite_element)\n        ET.ElementTree(merged).write(output / "runtime_junit_post_approval.xml", encoding="utf-8", xml_declaration=True)\n'),
    (43015, 43332, 'f6c82005f59e7963d6dd3450cee0d3f43db0fb2d80dcc75f19ad54f192376c5a',
     '        return summary\n    except (CampaignError, OSError, ValueError, KeyError, TypeError, ET.ParseError, subprocess.SubprocessError) as exc:\n        (output / "campaign_result.json").write_text(json.dumps({"status": "FAIL", "mode": "AGGREGATE", "error": str(exc)}, indent=2, sort_keys=True) + "\\n")\n'),
    (44054, 44219, 'f82334c05a8f05db7517f1f567067b1cd3a5cd53167a0be733299ea84f708a59',
     'def check_junit(path: Path, *, required_modules: list[str] | None = None) -> dict[str, int]:\n    try:\n        tree = ET.parse(path).getroot()\n        suites = [tree] if tree.tag == "testsuite" else list(tree.iter("testsuite"))\n        counts = {key: sum(int(suite.get(key, "0")) for suite in suites) for key in ("tests", "failures", "errors", "skipped")}\n        if not counts["tests"] or any(counts[key] for key in ("failures", "errors", "skipped")) or list(tree.iter("skipped")):\n            raise CampaignError(f"nonqualifying JUnit: {counts}")\n        modules = {part for case in tree.iter("testcase") for part in case.get("classname", "").split(".")}\n        if missing := set(required_modules or []) - modules:\n            raise CampaignError(f"required guard not executed: {sorted(missing)}")\n        return counts\n    except (OSError, ET.ParseError, ValueError) as exc:\n        raise CampaignError("JUnit absent or invalid") from exc\n\n'),
    (57818, 58383, 'c40ac457d8935fe92c188c2418e6493aedb66cdfbfa1cba2cd1ff593ee3f361b',
     '            verify_revision(suite_repository, args.expected_head)\n        result = {"status": "PASS", "counts": check_junit(junit, required_modules=required_modules), "duration_seconds": time.monotonic() - start, "candidate_head": args.expected_head, "required_modules": required_modules, "po_decision_required": decision_required}\n        if sharded:\n            if sorted(junit_cases(junit)) != sorted(junit_identity(node) for node in selection):\n                raise CampaignError("part JUnit differs from its selection")\n'),
)
SUPERVISOR_PREIMAGE = '36c316f033c67fb607d69c94ccef74bdc7bdd4c4168777eeda44223e2dc5eb6f'


def normalize_supervisor_inputs(text):
    text = normalize_guard_report(text)
    restored = text
    for start, stop, digest, previous in reversed(SUPERVISOR_SPANS):
        fragment = text[start:stop]
        if text.count(fragment) != 1 or hashlib.sha256(fragment.encode()).hexdigest() != digest:
            raise AssertionError(f'Unexpected supervisor input span at {start}')
        restored = restored[:start] + previous + restored[stop:]
    if hashlib.sha256(restored.encode()).hexdigest() != SUPERVISOR_PREIMAGE:
        raise AssertionError('Supervisor drift outside input spans')
    return restored


class SupervisorInputsAdmission(unittest.TestCase):
    def test_exact_input_spans_and_unchanged_surroundings(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_supervisor_inputs(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), SUPERVISOR_PREIMAGE)
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: text}), set())
        for start, stop, *_ in SUPERVISOR_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block,
                            text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


# REM-0073 option 1. Offsets in the new and restored supervisor, then the
# SHA-256 of the entire replacement including its immediate context.
REM0073_FRAGMENTS = (
    (489, 527, 489, 515, 'dabfff0c6bbace5dcb8153ba2eb7f08f61dd58b632a560c8778eff89f367c621'),
    (714, 803, 702, 763, '66d5db9cb8f9bdcba443c25bdea960ae65a8f80eccfedfd893d217d82b185417'),
    (826, 917, 786, 833, '8c48da9225663828894448c1a4472ae9d2a6867f0c3dcbe0eb296d6e7ddaa088'),
    (15679, 15933, 15595, 16277, '1817c9671da833050efc87195dfe92dcf174dc823f22f3d3e9caadccc35fedcb'),
    (16004, 19915, 16348, 23200, '8eb241ef7bf4832782ffc34cd4bdacdd497b770462a36141ce21168b60131ae1'),
    (20671, 21065, 23956, 24136, '06a1c8f12096a879758fa19b51102951492c0ecfb3e39777c66fc0bde9f37fcf'),
    (26799, 31692, 29870, 31550, 'f2d0711d9011c1deae53876814285393d0ae37294f334e6e3de57f823c94c117'),
    (33344, 34127, 33202, 33816, '556cce74399943834c77ffb8629e29f24e89868a6f5f14d0263458722c74ec26'),
    (34543, 35280, 34232, 34631, 'c859c3f63773a2887438e8c92f80c1ec183af76938cb6d3446a03e8a80e6e0b6'),
    (35402, 36098, 34753, 35305, '0e5a4919e8b0977bbfaf2718b861e555c942aca05b48eea9dd136cf611326b94'),
    (36331, 36631, 35538, 35753, 'db8a3aacbbd5a39dd3e558abc99a47fe000381b8ecc3f6a779aad5c75b370597'),
    (38325, 38992, 37447, 37689, '1d482339fb8a0a110cb3e86b4dedc1f789bcf37a98bcdbd9593406aa71a6542b'),
    (51858, 52102, 50555, 50753, '75f9a0a6b184daf252f89bacffeb808ec3df58bb468d060505a534e1c0953ccf'),
    (52489, 52840, 51140, 51430, '0eebade05725bcd8d0b4df7a89c2305157e9c3ff2f9af719b2827631cf7446b7'),
)


def normalize_rem0073_measured_partition(text):
    """Invert only the approved ranges. Reconstruct their preimages from
    the existing 82b71d0 baseline plus the four frozen launcher changes."""
    text = normalize_supervisor_inputs(text)
    previous = baseline_text(CAMPAIGN_PATH)
    for added, baseline in REM0063_ARGV_FRAGMENTS:
        assert previous.count(baseline) == 1
        previous = previous.replace(baseline, added, 1)
    expected = '14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c'
    assert hashlib.sha256(previous.encode()).hexdigest() == expected
    restored = text
    for start, stop, old_start, old_stop, digest in reversed(REM0073_FRAGMENTS):
        fragment = text[start:stop]
        assert hashlib.sha256(fragment.encode()).hexdigest() == digest, f'Unexpected REM-0073 fragment at {start}'
        assert text.count(fragment) == 1
        restored = restored[:start] + previous[old_start:old_stop] + restored[stop:]
    assert hashlib.sha256(restored.encode()).hexdigest() == expected
    return restored


def normalize_rem0063_ci_argv_launcher(text):
    """REM-0063-CI-ARGV-LAUNCHER (2026-11-20) option 1: only the counted launcher
    fragments, each present once, return to the bytes of 82b71d0."""
    for added, baseline in REM0063_ARGV_FRAGMENTS:
        assert text.count(added) == 1, 'Unexpected REM-0063 source: ' + added[:90]
        text = text.replace(added, baseline, 1)
    return text


class Rem0063CiArgvLauncherGuardAdmission(unittest.TestCase):
    """REM-0063-CI-ARGV-LAUNCHER (2026-11-20) option 1: the exact counted launcher delta
    normalises to the 82b71d0 literal. A comment, a moved fragment, a limit, timeout,
    partition or gate change, and any workflow still fail current_baseline_proof."""

    CAMPAIGN = CAMPAIGN_PATH

    def _working_campaign(self):
        return (Path(__file__).resolve().parents[2] / self.CAMPAIGN).read_text(encoding='utf-8')

    def test_the_exact_delta_normalises_to_the_baseline_literal(self):
        campaign = normalize_rem0073_measured_partition(self._working_campaign())
        self.assertEqual(GUARD_BASELINE, '82b71d0db410bcdb8124e8ec8a8235631ecfa1fa')
        self.assertEqual(CURRENT_PROOF, 'bytes-82b71d0')
        for added, baseline in REM0063_ARGV_FRAGMENTS:
            self.assertEqual(campaign.count(added), 1)
            self.assertNotEqual(added, baseline)
        normalised = normalize_rem0063_ci_argv_launcher(campaign)
        self.assertEqual(normalised, baseline_text(self.CAMPAIGN))
        self.assertEqual(current_guard_failures({}), set())
        self.assertEqual(Rem0038GuardAdmission.failing_proofs(self, {}), set())

    def test_every_other_difference_still_fails(self):
        campaign = self._working_campaign()
        historical = REM0063_ARGV_FRAGMENTS[2][0]
        self.assertEqual(normalize_boundaries(campaign).count(historical), 1)
        self.assertEqual(campaign.count('import struct\n'), 1)
        lines = historical.splitlines(keepends=True)
        first, last = lines[0], lines[-1]
        self.assertEqual(campaign.count(first), 1)
        self.assertEqual(campaign.count(last), 1)
        current_campaign = campaign
        campaign = normalize_publication(current_campaign)
        start = campaign.index(first)
        stop = campaign.index(last) + len(last)
        self.assertEqual((start, stop), (25392, 30629))
        function_block = campaign[start:stop]
        self.assertEqual(hashlib.sha256(function_block.encode()).hexdigest(),
                         '808ee7ccd47ee99c3ff9fba8d16980d504a58ee2e776115db835f9dd453fb21f')
        self.assertEqual(campaign.count(function_block), 1)
        # Exercise the mutations against the live launcher, including the new paths.
        campaign = current_campaign
        function_block = campaign[campaign.index(first):campaign.index(last) + len(last)]
        self.assertEqual(campaign.count(function_block), 1)
        self.assertEqual(current_guard_failures({self.CAMPAIGN: campaign}), set())
        closure = baseline_text('.github/workflows/ocor-validation-closure.yml')
        cases = [
            ('comment appended', {self.CAMPAIGN: campaign + '# note\n'}),
            ('import struct moved to the end of the module',
             {self.CAMPAIGN: campaign.replace('import struct\n', '', 1) + 'import struct\n'}),
            ('launcher block moved to the end of the module',
             {self.CAMPAIGN: campaign.replace(function_block, '', 1) + function_block}),
            ('full suite limit',
             {self.CAMPAIGN: campaign.replace('FULL_SUITE_LIMIT_SECONDS = 5400\n', 'FULL_SUITE_LIMIT_SECONDS = 5401\n', 1)}),
            ('part limit',
             {self.CAMPAIGN: campaign.replace('PART_LIMIT_SECONDS = 2700\n', 'PART_LIMIT_SECONDS = 2701\n', 1)}),
            ('observer timeout margin',
             {self.CAMPAIGN: campaign.replace('default=FULL_SUITE_LIMIT_SECONDS + 60', 'default=FULL_SUITE_LIMIT_SECONDS + 61', 1)}),
            ('partition minimum',
             {self.CAMPAIGN: campaign.replace('if count < 2:\n', 'if count < 3:\n', 1)}),
            ('part selection gate',
             {self.CAMPAIGN: campaign.replace(
                 'part selection does not collect exactly its node IDs',
                 'part selection does not match', 1)}),
            ('workflow added', {'.github/workflows/ocor-extra.yml': 'name: extra\n'}),
            ('workflow timeout',
             {'.github/workflows/ocor-validation-closure.yml': closure.replace('timeout-minutes: 75', 'timeout-minutes: 76', 1)}),
        ]
        for label, overrides in cases:
            with self.subTest(change=label):
                path, changed = next(iter(overrides.items()))
                if path == self.CAMPAIGN:
                    original = campaign
                elif (Path(__file__).resolve().parents[2] / path).is_file():
                    original = baseline_text(path)
                else:
                    original = None
                self.assertNotEqual(changed, original)
                self.assertEqual(current_guard_failures(overrides), {CURRENT_PROOF})



REM0066_STATE_ONLY_STEPS = r"""      - name: Set up Python for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5
        with:
          python-version: "3.12.11"

      - name: Install uv for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        uses: astral-sh/setup-uv@d0cc045d04ccac9d8b7881df0226f9e82c39688e # v6
        with:
          version: "0.12.5"
          enable-cache: true

      - name: Install and verify pinned ruff executable for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        run: |
          set -euo pipefail
          uv tool install ruff==0.13.1
          tool_bin="$(uv tool dir --bin)"
          echo "$tool_bin" >> "$GITHUB_PATH"
          "$tool_bin/ruff" --version
          python - "$tool_bin/ruff" <<'PYTHON'
          import hashlib
          import json
          import sys
          from pathlib import Path
          lock = json.loads(Path('infra/toolchain.lock.json').read_text())
          entry = next(tool for tool in lock['tools'] if tool['id'] == 'ruff')
          actual = hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
          if actual != entry['integrity']:
              raise SystemExit('Installed ruff digest differs from the governed lock')
          print(f"ruff {entry['version']}: SHA-256 matches governed lock")
          PYTHON

      - name: Synchronize locked runtime environment for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        working-directory: ocor-runtime
        run: |
          set -euo pipefail
          uv sync --frozen --extra test --extra lint
          .venv/bin/python --version

      - name: Set up pinned Node oracle for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020 # v4
        with:
          node-version: "20.20.2"

      - name: Build pinned TypeScript SDK and oracle for the state-only path
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        working-directory: ocor-runtime/sdk/typescript
        run: |
          set -euo pipefail
          npm ci
          npm run build
          echo "$(pwd)/node_modules/.bin" >> "$GITHUB_PATH"

      - name: Run state-only local gates and non-stack tests
        if: success() && needs.classify-ci-route.outputs.route == 'state_only'
        env:
          OCOR_CI_BASE_REF: ${{ github.event.pull_request.base.sha || 'origin/main' }}
          OCOR_CI_BRANCH: ${{ github.head_ref || github.ref_name }}
        run: |
          set -euo pipefail
          ocor-runtime/.venv/bin/python scripts/run_state_only_ci_path.py \
            --base-ref "$OCOR_CI_BASE_REF" \
            --branch "$OCOR_CI_BRANCH"
"""
REM0066_STATE_ONLY_AT_EOF = "\n" + REM0066_STATE_ONLY_STEPS
REM0066_CLASSIFY_JOB = r"""  classify-ci-route:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    outputs:
      route: ${{ steps.classify.outputs.route }}
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
        with:
          fetch-depth: 0
      - name: Classify pull request CI route
        id: classify
        env:
          OCOR_CI_BASE_SHA: ${{ github.event.pull_request.base.sha }}
          OCOR_CI_HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: |
          set -euo pipefail
          route=full
          if env -u GITHUB_OUTPUT bash --noprofile --norc -s <<'CHECK_ROUTE'
          set -uo pipefail
          base=${OCOR_CI_BASE_SHA:-}
          head=${OCOR_CI_HEAD_SHA:-}
          temp=${RUNNER_TEMP:-}
          oid='^[0123456789abcdef]{40}$'
          [[ $base =~ $oid && $head =~ $oid && -d $temp ]] || exit 1
          source_blob="$base:scripts/classify_pull_request_ci_route.py"
          classifier="$temp/classify_pull_request_ci_route.py"
          answer="$temp/ci-route.env"
          git cat-file -e "$source_blob" || exit 1
          git --no-pager show "$source_blob" > "$classifier" || exit 1
          rm -f -- "$answer" || exit 1
          python3 "$classifier" --base "$base" --head "$head" --github-output "$answer" || exit 1
          printf 'route=state_only\n' | cmp -s - "$answer" || exit 1
          CHECK_ROUTE
          then
            route=state_only
          fi
          printf 'route=%s\n' "$route" >> "$GITHUB_OUTPUT"

"""
REM0066_PART_PREAMBLE = "    needs: classify-ci-route\n    if: always() && needs.classify-ci-route.outputs.route != 'state_only'\n"
REM0066_FULL_STEP_IF = "        if: success() && needs.classify-ci-route.outputs.route != 'state_only'\n"
REM0066_CACHE_IF = "        if: success() && needs.classify-ci-route.outputs.route != 'state_only' && steps.fuseki-cache.outputs.cache-hit != 'true'\n"
REM0066_CACHE_IF_BASELINE = "        if: success() && steps.fuseki-cache.outputs.cache-hit != 'true'\n"
REM0066_ALWAYS_IF = "        if: always() && needs.classify-ci-route.outputs.route != 'state_only'\n"
REM0066_ALWAYS_IF_BASELINE = '        if: always()\n'
REM0066_SUBSTITUTIONS = {
    '.github/workflows/ocor-delivery-activation.yml': [
        (REM0066_STATE_ONLY_AT_EOF, "", 1),
        (REM0066_CLASSIFY_JOB, "", 1),
        (REM0066_PART_PREAMBLE, "", 1),
        (REM0066_CACHE_IF, REM0066_CACHE_IF_BASELINE, 1),
        (REM0066_ALWAYS_IF, REM0066_ALWAYS_IF_BASELINE, 2),
        (REM0066_FULL_STEP_IF, "", 20),
        ("    needs: [classify-ci-route, delivery-activation-part]\n", "    needs: delivery-activation-part\n", 1),
    ],
    '.github/workflows/ocor-rccad.yml': [
        (REM0066_STATE_ONLY_AT_EOF, "", 1),
        (REM0066_CLASSIFY_JOB, "", 1),
        (REM0066_PART_PREAMBLE, "", 1),
        (REM0066_CACHE_IF, REM0066_CACHE_IF_BASELINE, 1),
        (REM0066_ALWAYS_IF, REM0066_ALWAYS_IF_BASELINE, 2),
        (REM0066_FULL_STEP_IF, "", 21),
        ("    needs: [classify-ci-route, rccad-methodology-part]\n", "    needs: rccad-methodology-part\n", 1),
    ],
    '.github/workflows/ocor-validation-closure.yml': [
        (REM0066_STATE_ONLY_STEPS, "", 1),
        (REM0066_CLASSIFY_JOB, "", 1),
        (REM0066_PART_PREAMBLE, "", 2),
        (REM0066_CACHE_IF, REM0066_CACHE_IF_BASELINE, 1),
        (REM0066_ALWAYS_IF, REM0066_ALWAYS_IF_BASELINE, 3),
        (REM0066_FULL_STEP_IF, "", 25),
        (
            "    needs: [classify-ci-route, validation-closure-part, conditional-infrastructure-0049]\n",
            "    needs: [validation-closure-part, conditional-infrastructure-0049]\n",
            1,
        ),
        (
            "    needs: [classify-ci-route, conditional-infrastructure-0049-part]\n"
            "    if: always() && needs.classify-ci-route.outputs.route != 'state_only'\n",
            "    needs: conditional-infrastructure-0049-part\n    if: always()\n",
            1,
        ),
    ],
}

REM0066_WORKFLOWS = (
    '.github/workflows/ocor-delivery-activation.yml',
    '.github/workflows/ocor-rccad.yml',
    '.github/workflows/ocor-validation-closure.yml',
)

# The base of the route proofs of OCOR-DEV-REM-0066 is the qualifying commit plus one commit
# that adds the probe branch to the pull_request triggers of the three workflows and the
# matching line of this guard. The next line is that line: None here, the name of the probe
# branch on the probe base. No other line of this file changes there.
REM0066_PROBE_BRANCH = None
REM0066_PROBE_NAME = re.compile(r'governed/rem0066-ci-probe-[0-9a-z-]+')
REM0066_PULL_REQUEST_TRIGGER = '  pull_request:\n    branches:\n      - main\n'


def rem0066_without_probe_trigger(path, text):
    """The workflow without the trigger line of the probe branch this guard names.

    With no name the text is returned as it is, so a trigger line of any branch stays a
    difference of bytes. A name is a probe branch of the unit and nothing else. With a name
    the line of that branch stands once in the workflow, right after the line of main in the
    pull_request triggers. It is removed before the place of the admitted delta is checked:
    the offsets of REM0066_OFFSETS are those of the qualifying commit on the probe base too.
    """
    branch = REM0066_PROBE_BRANCH
    if branch is None:
        return text
    if not isinstance(branch, str) or REM0066_PROBE_NAME.fullmatch(branch) is None:
        raise AssertionError('REM-0066 probe branch is not a probe branch of the unit: ' + repr(branch))
    line = '      - ' + branch + '\n'
    if text.count(REM0066_PULL_REQUEST_TRIGGER) != 1 or text.count(line) != 1:
        raise AssertionError('REM-0066 probe trigger count in ' + path)
    place = text.index(REM0066_PULL_REQUEST_TRIGGER) + len(REM0066_PULL_REQUEST_TRIGGER)
    if not text.startswith(line, place):
        raise AssertionError('REM-0066 probe trigger moved in ' + path)
    return text[:place] + text[place + len(line):]


# The place of every admitted fragment: the character offsets at which it
# stands in the workflow, one tuple for each substitution, in the order of
# REM0066_SUBSTITUTIONS. The exact delta is its bytes and its position.
REM0066_OFFSETS = {
    '.github/workflows/ocor-delivery-activation.yml': [
        (17446,),
        (147,),
        (1677,),
        (13745,),
        (16531, 17055),
        (8284, 8507, 8758, 8990, 9276, 10219, 10772, 11225, 11539, 11889, 12101, 12355, 12721, 14126, 14456, 14886, 15189, 15579, 15895, 16145),
        (7887,),
    ],
    '.github/workflows/ocor-rccad.yml': [
        (18052,),
        (142,),
        (1670,),
        (13198,),
        (17147, 17671),
        (8178, 8399, 8650, 8882, 9168, 10111, 10678, 10992, 11342, 11554, 11808, 12174, 13599, 14291, 14597, 14820, 15143, 15471, 16229, 16609, 16916),
        (7822,),
    ],
    '.github/workflows/ocor-validation-closure.yml': [
        (19812,),
        (212,),
        (1741, 22832),
        (13099,),
        (18108, 18618, 32232),
        (8338, 8639, 8890, 9122, 9408, 10351, 10893, 11243, 11455, 11709, 12075, 13490, 13896, 14797, 15117, 15494, 16511, 17450, 17715, 30300, 30535, 30771, 31054, 31295, 31711),
        (7806,),
        (29734,),
    ],
}


def fragment_offsets(text, fragment):
    """Offsets of the occurrences of a fragment, counted as str.count counts them."""
    found = []
    start = text.find(fragment)
    while start >= 0:
        found.append(start)
        start = text.find(fragment, start + len(fragment))
    return tuple(found)


REM0063_PART_COUNT_WORKFLOWS = (
    '.github/workflows/ocor-rccad.yml',
    '.github/workflows/ocor-delivery-activation.yml',
    '.github/workflows/ocor-validation-closure.yml',
)
REM0063_0049_JOB = '  conditional-infrastructure-0049-part:'
REM0063_MEASURED_PART_COUNT = 11


def _reverse_measured_part_job(text, baseline_count):
    """Reverse the displayed count, matrix, shard and aggregator in one job pair."""
    count = REM0063_MEASURED_PART_COUNT
    for old, new, expected in (
        (f'matrix.part }}}}/{count}\n', f'matrix.part }}}}/{baseline_count}\n', 1),
        (f'part: {list(range(1, count + 1))}\n', f'part: {list(range(1, baseline_count + 1))}\n', 1),
        (f'--shard-count {count} ', f'--shard-count {baseline_count} ', 2),
    ):
        if text.count(old) != expected:
            raise AssertionError(f'REM-0063 measured part marker count differs for {old.strip()}')
        text = text.replace(old, new)
    return text


def normalize_rem0063_part_count(path, text):
    """Remove only the four measured deltas before checking the REM-0066 route offsets."""
    if path not in REM0063_PART_COUNT_WORKFLOWS:
        return text
    if path != '.github/workflows/ocor-validation-closure.yml':
        return _reverse_measured_part_job(text, 4)
    if text.count(REM0063_0049_JOB) != 1:
        raise AssertionError('REM-0063 requires the single 0049 part job')
    prefix, suffix = text.split(REM0063_0049_JOB, 1)
    return (_reverse_measured_part_job(prefix, 4) + REM0063_0049_JOB
            + _reverse_measured_part_job(suffix, 5))


def normalize_rem0066_workflow(path, text):
    """REM-0066-GUARD-ADMISSION (2026-11-15), option 1: exact delta of OCOR-DEV-REM-0066.

    Only these three workflows are normalised, and only back to 82b71d0. The
    substitutions remove the classify-ci-route job, the if conditions that select
    the state_only route or keep the full route, and the classify-ci-route entry in
    needs of conditional-infrastructure-0049 together with the same job edge on the
    part and aggregator jobs that wire it. Each fragment must occur the declared
    number of times, at its declared offsets. Any other byte still fails the
    current proof, and so does a fragment that moved. Baselines do not move and
    no other normalisation is added. The classify job is option 2 of
    OCOR-DEV-REM-0066-WORKFLOW-PREPARATION (2026-12-08): every offset after the
    job start is fourteen bytes past the reference at f8147f1ae584c7377d69c3f456d92be7167c9ac4.
    On the base of the route proofs this guard
    names the probe branch, and the trigger line of that branch is removed first.
    """
    substitutions = REM0066_SUBSTITUTIONS.get(path)
    if substitutions is None:
        return text
    text = normalize_rem0063_part_count(path, text)
    text = rem0066_without_probe_trigger(path, text)
    for old, _new, count in substitutions:
        found = text.count(old)
        if found != count:
            raise AssertionError(
                "REM-0066 substitution count %s != %s in %s" % (found, count, path))
    # A fragment that moved leaves the count and the normalised bytes as they
    # were. Its place is part of the admitted delta, so it is checked here.
    for (old, _new, _count), places in zip(substitutions, REM0066_OFFSETS[path], strict=True):
        if fragment_offsets(text, old) != places:
            raise AssertionError("REM-0066 fragment moved in " + path)
    for old, new, count in substitutions:
        text = text.replace(old, new, count)
    if "classify-ci-route" in text or "state_only" in text:
        raise AssertionError("REM-0066 residue in " + path)
    return text


class Rem0063PartCountGuardAdmission(unittest.TestCase):
    """The measured counts are admitted at the same four locations, before route proof."""

    def test_exact_delta_normalises_to_the_baseline_literal(self):
        root = Path(__file__).resolve().parents[2]
        for path in REM0063_PART_COUNT_WORKFLOWS:
            current = (root / path).read_text()
            without_counts = normalize_rem0063_part_count(path, current)
            self.assertEqual(normalize_rem0066_workflow(path, current), baseline_text(path))
            self.assertNotEqual(current, without_counts)
            with self.assertRaisesRegex(AssertionError, 'measured part marker'):
                normalize_rem0063_part_count(path, baseline_text(path))
        self.assertEqual(current_guard_failures({}), set())

    def test_every_other_difference_still_fails(self):
        root = Path(__file__).resolve().parents[2]
        measured = 'part: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]'
        for path in REM0063_PART_COUNT_WORKFLOWS:
            current = (root / path).read_text()
            for index in range(current.count(measured)):
                start = fragment_offsets(current, measured)[index]
                for label, replacement in (
                    ('old five', 'part: [1, 2, 3, 4, 5]'),
                    ('old seven', 'part: [1, 2, 3, 4, 5, 6, 7]'),
                    ('missing', 'part: [1, 2, 4, 5, 6, 7, 8, 9, 10, 11]'),
                    ('duplicate', 'part: [1, 2, 4, 4, 5, 6, 7, 8, 9, 10, 11]'),
                    ('reordered', 'part: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]'),
                    ('extra', 'part: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]'),
                ):
                    with self.subTest(path=path, matrix=index, change=label):
                        mutated = current[:start] + replacement + current[start + len(measured):]
                        self.assertEqual(current_guard_failures({path: mutated}), {CURRENT_PROOF})
            for label, old, new in (
                ('shard marker duplicated', '--shard-count 11 ', '--shard-count 11 # --shard-count 11 '),
                ('timeout changed', 'timeout-minutes: 75', 'timeout-minutes: 76'),
                ('aggregate path changed', '--aggregate ', '--aggregate unexpected/'),
            ):
                with self.subTest(path=path, change=label):
                    mutated = current.replace(old, new, 1)
                    self.assertNotEqual(current, mutated)
                    self.assertEqual(current_guard_failures({path: mutated}), {CURRENT_PROOF})


class Rem0066GuardAdmission(unittest.TestCase):
    """REM-0066-GUARD-ADMISSION (2026-11-15), option 1: the exact route delta is admitted.

    The three workflow files stay the OCOR-DEV-REM-0066 text. Normalisation returns them
    to the bytes of 82b71d0. Every other byte, on these files, on every other workflow and
    on the campaign supervisor, still fails. The baseline revision does not move.
    """

    def test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_bytes(self):
        root = Path(__file__).resolve().parents[2]
        for path, substitutions in REM0066_SUBSTITUTIONS.items():
            current = (root / path).read_text()
            for old, _new, count in substitutions:
                self.assertEqual(current.count(old), count, path)
            normalised = normalize_rem0066_workflow(path, current)
            self.assertEqual(normalised, baseline_text(path))
            self.assertNotIn("classify-ci-route", normalised)
            self.assertNotIn("state_only", normalised)
        self.assertEqual(current_guard_failures({}), set())
        self.assertEqual(GUARD_BASELINE, "82b71d0db410bcdb8124e8ec8a8235631ecfa1fa")
        for path in baseline_workflows():
            self.assertNotIn("classify-ci-route", baseline_text(path))

    def test_every_other_byte_difference_still_fails(self):
        root = Path(__file__).resolve().parents[2]
        delivery = (root / ".github/workflows/ocor-delivery-activation.yml").read_text()
        rccad = (root / ".github/workflows/ocor-rccad.yml").read_text()
        closure = (root / ".github/workflows/ocor-validation-closure.yml").read_text()
        tooling = ".github/workflows/ocor-tooling-bootstrap.yml"
        cases = [
            ("delivery aggregator timer",
             {".github/workflows/ocor-delivery-activation.yml": delivery.replace("timeout-minutes: 110", "timeout-minutes: 111", 1)}),
            ("classify job timeout",
             {".github/workflows/ocor-delivery-activation.yml": delivery.replace("timeout-minutes: 5\n", "timeout-minutes: 6\n", 1)}),
            ("one full-route if altered",
             {".github/workflows/ocor-rccad.yml": rccad.replace(REM0066_FULL_STEP_IF, REM0066_FULL_STEP_IF.replace("!=", "=="), 1)}),
            ("0049 needs gains another job",
             {".github/workflows/ocor-validation-closure.yml": closure.replace(
                 "needs: [classify-ci-route, conditional-infrastructure-0049-part]",
                 "needs: [classify-ci-route, other-job, conditional-infrastructure-0049-part]", 1)}),
            ("state-only steps duplicated",
             {".github/workflows/ocor-delivery-activation.yml": delivery.replace(REM0066_STATE_ONLY_STEPS, REM0066_STATE_ONLY_STEPS + REM0066_STATE_ONLY_STEPS, 1)}),
            ("classify job duplicated",
             {".github/workflows/ocor-rccad.yml": rccad.replace(REM0066_CLASSIFY_JOB, REM0066_CLASSIFY_JOB + REM0066_CLASSIFY_JOB, 1)}),
            ("comment on another workflow",
             {tooling: baseline_text(tooling) + "# note\n"}),
            ("comment on the campaign supervisor",
             {CAMPAIGN_PATH: baseline_text(CAMPAIGN_PATH) + "# note\n"}),
            ("closure shard count",
             {".github/workflows/ocor-validation-closure.yml": closure.replace("--shard-count 11 ", "--shard-count 4 ", 1)}),
            ("delivery comment outside the delta",
             {".github/workflows/ocor-delivery-activation.yml": delivery.replace(
                 "ruleset 23412233 is unchanged.", "ruleset 23412233 is unchanged. ", 1)}),
        ]
        for label, overrides in cases:
            with self.subTest(change=label):
                path, text = next(iter(overrides.items()))
                self.assertNotEqual(text, (root / path).read_text() if (root / path).is_file() else baseline_text(path))
                self.assertEqual(current_guard_failures(overrides), {CURRENT_PROOF})


def _count_only_normalisation(path, text):
    """The normalisation by counts alone. A moved fragment does not change its result."""
    text = normalize_rem0063_part_count(path, text)
    text = rem0066_without_probe_trigger(path, text)
    for old, _new, count in REM0066_SUBSTITUTIONS[path]:
        assert text.count(old) == count, path
    for old, new, count in REM0066_SUBSTITUTIONS[path]:
        text = text.replace(old, new, count)
    return text


def _line_starts(text, excluded):
    """Offsets of the line starts that lie in none of the excluded spans."""
    starts = [0] + [index + 1 for index, character in enumerate(text) if character == '\n']
    return [start for start in starts if start < len(text) and all(not first <= start < last for first, last in excluded)]


def rem0066_relocations(path, text):
    """Every admitted fragment moved elsewhere, with the bytes of the baseline unchanged.

    An inserted fragment is cut and put back at another line start. A rewritten
    line is exchanged with a line that still has the baseline text. Each result
    normalises by counts to the bytes of the baseline: only its place differs.
    """
    spans = []
    for old, _new, _count in REM0066_SUBSTITUTIONS[path]:
        start = text.find(old)
        while start >= 0:
            spans.append((start, start + len(old)))
            start = text.find(old, start + len(old))
    moved = []
    for index, (old, new, _count) in enumerate(REM0066_SUBSTITUTIONS[path]):
        for number, first in enumerate(fragment_offsets(text, old)):
            label = 'fragment %d occurrence %d' % (index, number)
            if new == '':
                without = text[:first] + text[first + len(old):]
                shift = len(old)
                free = [(a - shift if a > first else a, b - shift if b > first else b) for a, b in spans if a != first]
                candidates = [start for start in _line_starts(without, free) if start != first]
                targets = [('to the end', candidates[-1])] + ([('to the start', candidates[1])] if number == 0 else [])
                # The shortest move: one line down, where no other fragment changes place.
                targets += [('one line down', start) for start in candidates if start > first][:1]
                for where, target in targets:
                    moved.append((label + ' ' + where, without[:target] + old + without[target:]))
                continue
            # The nearest line that still has the baseline text.
            others = []
            other = text.find(new)
            while other >= 0:
                if not any(a <= other < b or a < other + len(new) <= b for a, b in spans):
                    others.append(other)
                other = text.find(new, other + 1)
            if not others:
                continue
            other = min(others, key=lambda offset: abs(offset - first))
            low, high = sorted(((first, old, new), (other, new, old)))
            moved.append((label + ' exchanged', text[:low[0]] + low[2] + text[low[0] + len(low[1]):high[0]] + high[2] + text[high[0] + len(high[1]):]))
    return moved


class Rem0066GuardPosition(unittest.TestCase):
    """REM-0066-GUARD-ADMISSION (2026-11-15), option 1: every other difference of bytes fails.

    A fragment of the admitted delta that moves inside its workflow changes the
    bytes of the file. The counts stay the same and the normalised text is still
    the baseline, so the place of each fragment is part of the proof.
    """

    def test_every_fragment_stands_at_its_declared_offsets(self):
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(sorted(REM0066_OFFSETS), sorted(REM0066_SUBSTITUTIONS))
        total = 0
        for path, substitutions in REM0066_SUBSTITUTIONS.items():
            # The offsets are those of the qualifying commit: without the trigger line of a named probe branch.
            text = normalize_rem0063_part_count(path, (root / path).read_text())
            text = rem0066_without_probe_trigger(path, text)
            self.assertEqual(len(substitutions), len(REM0066_OFFSETS[path]), path)
            for (old, _new, count), places in zip(substitutions, REM0066_OFFSETS[path], strict=True):
                self.assertEqual(count, len(places), path)
                self.assertEqual(places, fragment_offsets(text, old), path)
                self.assertEqual(sorted(set(places)), list(places), path)
                total += len(places)
        self.assertEqual(27 + 28 + 35, total)

    def test_a_moved_fragment_fails_the_guard(self):
        root = Path(__file__).resolve().parents[2]
        cases = 0
        for path in REM0066_WORKFLOWS:
            text = (root / path).read_text()
            relocations = rem0066_relocations(path, text)
            self.assertGreaterEqual(len(relocations), 52, path)
            for label, moved in relocations:
                with self.subTest(path=path, change=label):
                    cases += 1
                    self.assertNotEqual(moved, text)
                    self.assertEqual(len(moved), len(text))
                    # The counts and the normalised bytes do not see the move.
                    self.assertEqual(baseline_text(path), _count_only_normalisation(path, moved))
                    self.assertEqual(current_guard_failures({path: moved}), {CURRENT_PROOF})
        self.assertEqual(REM0066_RELOCATIONS, cases)

    def test_the_classify_job_moved_before_the_aggregator_fails_the_guard(self):
        root = Path(__file__).resolve().parents[2]
        for path, job in (
            ('.github/workflows/ocor-rccad.yml', '  rccad-methodology:\n'),
            ('.github/workflows/ocor-delivery-activation.yml', '  delivery-activation:\n'),
            ('.github/workflows/ocor-validation-closure.yml', '  validation-closure:\n'),
        ):
            with self.subTest(path=path):
                text = (root / path).read_text()
                self.assertEqual(1, text.count(job), path)
                moved = text.replace(REM0066_CLASSIFY_JOB, '', 1).replace(job, REM0066_CLASSIFY_JOB + job, 1)
                self.assertNotEqual(moved, text)
                self.assertEqual(baseline_text(path), _count_only_normalisation(path, moved))
                self.assertEqual(current_guard_failures({path: moved}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({}), set())


REM0066_RELOCATIONS = 172


REM0066_PROBE_EXAMPLE = 'governed/rem0066-ci-probe-example'
REM0066_MAIN_TRIGGER = '  pull_request:\n    branches:\n      - main\n'


# The branch this file names when it is loaded, before any test names another one.
REM0066_NAMED_HERE = globals().get('REM0066_PROBE_BRANCH')


def _rem0066_candidate(path):
    """The workflow of the qualifying commit: the file without the trigger line of the probe branch named here."""
    root = Path(__file__).resolve().parents[2]
    text = (root / path).read_text()
    branch = REM0066_NAMED_HERE
    if branch is not None:
        text = text.replace('      - ' + branch + '\n', '', 1)
    return text


def _rem0066_probed(path, branch=REM0066_PROBE_EXAMPLE):
    """The candidate workflow with the trigger line of a probe branch after the line of main."""
    text = _rem0066_candidate(path)
    assert text.count(REM0066_MAIN_TRIGGER) == 1, path
    return text.replace(REM0066_MAIN_TRIGGER, REM0066_MAIN_TRIGGER + '      - ' + str(branch) + '\n', 1)


class Rem0066ProbeBranch(unittest.TestCase):
    """OCOR-DEV-REM-0066-QUALIFYING-PROTOCOL (2026-12-06), option F1: the base of the route proofs.

    The probe base is the qualifying commit plus one commit that adds the probe branch to the
    pull_request triggers of the three workflows and the matching line of this guard. That line
    is REM0066_PROBE_BRANCH. With a name the guard removes the trigger line of that branch before
    it checks the place of the admitted delta, so no offset and no count of this file changes.
    Without a name, and for any other line, the workflows still fail the current proof.
    """

    def _named(self, branch):
        return patch.object(sys.modules[__name__], 'REM0066_PROBE_BRANCH', branch, create=True)

    def test_one_line_of_this_guard_admits_the_probe_base(self):
        candidate = {path: _rem0066_candidate(path) for path in REM0066_WORKFLOWS}
        probed = {path: _rem0066_probed(path) for path in REM0066_WORKFLOWS}
        for path in REM0066_WORKFLOWS:
            self.assertEqual(len(candidate[path]) + len('      - ' + REM0066_PROBE_EXAMPLE + '\n'), len(probed[path]))
        with self._named(None):
            self.assertEqual(current_guard_failures(candidate), set())
            self.assertEqual(current_guard_failures(probed), {CURRENT_PROOF})
            for path in REM0066_WORKFLOWS:
                with self.subTest(no_name_and_a_trigger_line_in=path):
                    self.assertEqual(current_guard_failures({**candidate, path: probed[path]}), {CURRENT_PROOF})
        with self._named(REM0066_PROBE_EXAMPLE):
            self.assertEqual(current_guard_failures(probed), set())
            self.assertEqual(current_guard_failures(candidate), {CURRENT_PROOF})
            for path in REM0066_WORKFLOWS:
                with self.subTest(name_and_no_trigger_line_in=path):
                    self.assertEqual(normalize_rem0066_workflow(path, probed[path]), baseline_text(path))
                    self.assertEqual(current_guard_failures({**probed, path: candidate[path]}), {CURRENT_PROOF})
        for name in ('governed/rem0066-ci-probe-base', 'governed/rem0066-ci-probe-0b02f285386d', 'governed/rem0066-ci-probe-a-1'):
            with self.subTest(name=name), self._named(name):
                self.assertEqual(current_guard_failures({path: _rem0066_probed(path, name) for path in REM0066_WORKFLOWS}), set())

    def test_the_trigger_line_stands_only_after_the_line_of_main(self):
        line = '      - ' + REM0066_PROBE_EXAMPLE + '\n'
        cases = 0
        with self._named(REM0066_PROBE_EXAMPLE):
            others = {path: _rem0066_probed(path) for path in REM0066_WORKFLOWS}
            self.assertEqual(current_guard_failures(others), set())
            for path in REM0066_WORKFLOWS:
                candidate = _rem0066_candidate(path)
                good = others[path]
                places = {
                    'twice': good.replace(line, line + line, 1),
                    'before the line of main': candidate.replace('      - main\n', line + '      - main\n', 1),
                    'at the end of the file': candidate + line,
                    'at the start of the file': line + candidate,
                    'after workflow_dispatch': candidate.replace('  workflow_dispatch:\n', '  workflow_dispatch:\n' + line, 1),
                    'after the line of main and at the end': good + line,
                    'with another indentation': good.replace(line, '        - ' + REM0066_PROBE_EXAMPLE + '\n', 1),
                    'of another probe branch': good.replace(line, '      - governed/rem0066-ci-probe-other\n', 1),
                    'with the line of another branch too': good.replace(line, line + '      - governed/rem0066-ci-probe-other\n', 1),
                    'in place of the line of main': good.replace('      - main\n' + line, line, 1),
                    'with a comment on the line': good.replace(line, line[:-1] + ' # probe\n', 1),
                }
                for label, text in places.items():
                    with self.subTest(path=path, line=label):
                        cases += 1
                        self.assertNotEqual(text, good)
                        self.assertEqual(current_guard_failures({**others, path: text}), {CURRENT_PROOF})
        self.assertEqual(33, cases)

    def test_only_a_probe_branch_of_the_unit_can_be_named(self):
        refused = ('main', '**', '', 'governed/other', 'governed/rem0066-ci-probe-', 'governed/rem0066-ci-probe-A',
                   'governed/rem0066-ci-probe-a b', 'governed/rem0066-ci-probe-a\n', 'refs/heads/governed/rem0066-ci-probe-a',
                   'governed/rem0066-ci-probe-a/b', 'governed/rem0066-ci-probe-\u00e8', ' governed/rem0066-ci-probe-a',
                   7, True, ('governed/rem0066-ci-probe-a',), b'governed/rem0066-ci-probe-a')
        for name in refused:
            written = name.decode() if isinstance(name, bytes) else name
            probed = {path: _rem0066_probed(path, written) for path in REM0066_WORKFLOWS}
            with self.subTest(name=repr(name)), self._named(name):
                self.assertEqual(current_guard_failures(probed), {CURRENT_PROOF})

    def test_a_moved_fragment_still_fails_on_the_probe_base(self):
        cases = 0
        with self._named(REM0066_PROBE_EXAMPLE):
            others = {path: _rem0066_probed(path) for path in REM0066_WORKFLOWS}
            for path in REM0066_WORKFLOWS:
                relocations = rem0066_relocations(path, others[path])
                self.assertGreaterEqual(len(relocations), 52, path)
                for label, moved in relocations:
                    with self.subTest(path=path, change=label):
                        cases += 1
                        self.assertNotEqual(moved, others[path])
                        self.assertEqual(len(moved), len(others[path]))
                        # The counts and the normalised bytes do not see the move, on the probe base either.
                        self.assertEqual(baseline_text(path), _count_only_normalisation(path, moved))
                        self.assertEqual(current_guard_failures({**others, path: moved}), {CURRENT_PROOF})
            self.assertEqual(current_guard_failures(others), set())
        self.assertEqual(REM0066_RELOCATIONS, cases)

    def test_the_workflows_carry_the_trigger_line_exactly_when_this_guard_names_a_branch(self):
        root = Path(__file__).resolve().parents[2]
        branch = REM0066_NAMED_HERE
        self.assertIs(branch, REM0066_PROBE_BRANCH)
        for path in REM0066_WORKFLOWS:
            text = (root / path).read_text()
            self.assertEqual(0 if branch is None else 1, text.count('rem0066-ci-probe'), path)
            self.assertEqual(1, text.count(REM0066_MAIN_TRIGGER), path)
        self.assertEqual(current_guard_failures({}), set())


class Rem0068GuardAdmission(unittest.TestCase):
    """OCOR-DEV-REM-0068-GUARD-ADMISSION (2026-11-27), option 1: the exact tooling drift-step
    block is admitted in the current proof and normalised to the single baseline line. The
    head-validation command occurs once. Every other difference still fails."""

    TOOLING = REM0068_TOOLING

    def test_the_exact_delta_is_admitted_and_normalised_to_the_baseline_line(self):
        root = Path(__file__).resolve().parents[2]
        tooling = restore_rem0076_pins(self.TOOLING, (root / self.TOOLING).read_text())
        self.assertEqual(tooling.count(REM0068_DRIFT_BLOCK), 1)
        self.assertEqual(tooling.count(REM0068_HEAD_COMMAND), 1)
        normalised = normalize_rem0068_workflow(self.TOOLING, tooling)
        self.assertEqual(normalised.count(REM0068_HEAD_COMMAND), 0)
        self.assertEqual(normalised.count(REM0068_DRIFT_LINE), 1)
        self.assertEqual(normalised.encode(), baseline_bytes(self.TOOLING))
        self.assertEqual(normalize_rem0068_workflow(CAMPAIGN_PATH, baseline_text(CAMPAIGN_PATH)), baseline_text(CAMPAIGN_PATH))
        self.assertEqual(normalize_rem0068_workflow(OBSERVER_PATH, baseline_text(OBSERVER_PATH)), baseline_text(OBSERVER_PATH))
        self.assertEqual(current_guard_failures({}), set())

    def test_every_other_difference_of_the_real_workflow_still_fails(self):
        root = Path(__file__).resolve().parents[2]
        tooling = (root / self.TOOLING).read_text()
        command_line = '          ' + REM0068_HEAD_COMMAND + '\n'
        self.assertEqual(tooling.count(command_line), 1)
        other = '.github/workflows/ocor-rccad.yml'
        absent = tooling.replace(command_line, '', 1)
        duplicated = tooling.replace(command_line, command_line + command_line, 1)
        rewritten = tooling.replace(REM0068_HEAD_COMMAND, REM0068_HEAD_COMMAND + ' --extra', 1)
        moved = tooling.replace(command_line, '', 1).replace(
            '      - name: Validate language policy (DEC-212)\n',
            '      - name: Validate language policy (DEC-212)\n' + command_line,
            1,
        )
        other_byte = tooling.replace(
            'Validate evidence input drift against HEAD (R3)',
            'Validate evidence input drift against HEAD (R4)',
            1,
        )
        for label, overrides in [
            ('command absent', {self.TOOLING: absent}),
            ('command duplicated', {self.TOOLING: duplicated}),
            ('command rewritten', {self.TOOLING: rewritten}),
            ('command moved', {self.TOOLING: moved}),
            ('any other byte', {self.TOOLING: other_byte}),
            ('command in another workflow', {other: baseline_text(other) + command_line}),
        ]:
            with self.subTest(change=label):
                path, text = next(iter(overrides.items()))
                self.assertNotEqual(text, baseline_text(path))
                self.assertNotEqual(normalize_rem0068_workflow(path, text).encode(), baseline_bytes(path))
                self.assertEqual(current_guard_failures(overrides), {CURRENT_PROOF})

    def test_restoring_the_baseline_workflow_fails_the_current_proof(self):
        restored = baseline_text(self.TOOLING)
        self.assertEqual(restored.count(REM0068_DRIFT_BLOCK), 0)
        self.assertEqual(restored.count(REM0068_HEAD_COMMAND), 0)
        self.assertEqual(current_guard_failures({self.TOOLING: restored}), {CURRENT_PROOF})

class CampaignDataAdmission(unittest.TestCase):
    def test_exact_input_parity_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_campaign_data(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), PARITY_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in PARITY_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


class StackObservationAdmission(unittest.TestCase):
    def test_exact_stack_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_stack_observation(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), STACK_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in STACK_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


class FinalizationAdmission(unittest.TestCase):
    def test_exact_finalization_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_finalization(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), FINALIZATION_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in FINALIZATION_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


class BoundaryAdmission(unittest.TestCase):
    def test_exact_boundary_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_boundaries(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), BOUNDARY_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in BOUNDARY_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


class Rem0073MeasuredPartitionAdmission(unittest.TestCase):
    def test_only_exact_measured_partition_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_text()
        restored = normalize_rem0073_measured_partition(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(),
                         '14c1b60569eb1ff7d8c121d798130940ecade43df0e1fc92d196644dc8af854c')
        self.assertEqual(normalize_rem0063_ci_argv_launcher(restored), baseline_text(CAMPAIGN_PATH))
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in REM0073_FRAGMENTS:
            fragment = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + fragment, text + fragment, text[:start] + '# note\n' + text[start:]):
                self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        for before, replacement in [
            ('DEFAULT_TEST_WEIGHT = 0.1', 'DEFAULT_TEST_WEIGHT = 0.01'),
            ('PART_LIMIT_SECONDS = 2700', 'PART_LIMIT_SECONDS = 2701'),
            ('"-m", "pytest", "-v"', '"-m", "pytest", "-q"'),
            ('if missing_files :=', 'if False and (missing_files :='),
            ('2430', '2431'),
        ]:
            self.assertIn(before, text)
            self.assertEqual(current_guard_failures({CAMPAIGN_PATH: text.replace(before, replacement, 1)}),
                             {CURRENT_PROOF})
        path = '.github/workflows/ocor-validation-closure.yml'
        self.assertEqual(current_guard_failures({path: (Path(__file__).resolve().parents[2] / path).read_text() + '# note\n'}),
                         {CURRENT_PROOF})


class PublicationAdmission(unittest.TestCase):
    def test_exact_publication_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        restored = normalize_publication(text)
        self.assertEqual(hashlib.sha256(restored.encode()).hexdigest(), PUBLICATION_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in PUBLICATION_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertNotEqual(text, changed)
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


class RedactionAdmission(unittest.TestCase):
    def test_exact_redaction_delta(self):
        text = (Path(__file__).resolve().parents[2] / CAMPAIGN_PATH).read_bytes().decode()
        self.assertEqual(hashlib.sha256(normalize_redaction(text).encode()).hexdigest(), REDACTION_PREIMAGE)
        self.assertEqual(current_guard_failures({}), set())
        for start, stop, *_ in REDACTION_SPANS:
            block = text[start:stop]
            missing = text[:start] + text[stop:]
            for changed in (missing, missing + block, text + block, text[:start] + '!' + text[start + 1:]):
                with self.subTest(offset=start, size=len(changed)):
                    self.assertNotEqual(text, changed)
                    self.assertEqual(current_guard_failures({CAMPAIGN_PATH: changed}), {CURRENT_PROOF})
        self.assertEqual(current_guard_failures({CAMPAIGN_PATH: '!' + text[1:]}), {CURRENT_PROOF})


if __name__ == '__main__':
    unittest.main()
