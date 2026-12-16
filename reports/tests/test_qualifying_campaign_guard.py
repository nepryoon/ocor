"""Fail-closed regression controls for the real-stack campaign supervisor."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
SPEC = importlib.util.spec_from_file_location('ocor_campaign_guard', Path(__file__).resolve().parents[2] / 'scripts/run_qualifying_campaign.py')
assert SPEC is not None and SPEC.loader is not None
GUARD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GUARD
SPEC.loader.exec_module(GUARD)


def state(*, running=True, oom=False, restarts=0, identity='abc'):
    return {'Id': identity, 'RestartCount': restarts, 'State': {'Running': running, 'OOMKilled': oom}}


def health_event(name='ocor-poc-tested-123-ocor-relay-fuseki-1', action='health_status: unhealthy'):
    return {'Type': 'container', 'Action': action, 'Actor': {'ID': 'a' * 64,
            'Attributes': {'name': name, 'com.docker.compose.service': 'ocor-relay-fuseki'}}}


def test_health_observer_records_event_before_container_can_be_destroyed(tmp_path, monkeypatch):
    import json
    calls = []
    writer = GUARD.HealthJournal(tmp_path, ['generated-secret'])

    def command(argv):
        # Snapshot the journal before any potentially racing Docker read.
        calls.append((argv, writer.path.read_text()))
        return {'command': argv, 'exit_code': 0, 'output': 'Health.Log generated-secret', 'truncated': False}

    monkeypatch.setattr(GUARD, 'health_command', command)
    GUARD.observe_health_event(health_event(), writer)
    records = [json.loads(line) for line in writer.path.read_text().splitlines()]
    assert records[0]['kind'] == 'unhealthy_event'
    assert all('unhealthy_event' in contents for _, contents in calls)
    assert calls[0][0][:2] == ['docker', 'inspect']
    assert any(c[:2] == ['docker', 'logs'] and c[-1] == 'a' * 64 for c, _ in calls)
    assert any(c[:2] == ['docker', 'logs'] and c[-1] == 'ocor-bootstrap-fuseki-1' for c, _ in calls)
    assert any(c[:2] == ['docker', 'stats'] for c, _ in calls)
    assert 'generated-secret' not in writer.path.read_text()
    assert '[REDACTED]' in writer.path.read_text()


@pytest.mark.parametrize('name,http,reason,classification', [
    ('ocor-poc-tested-123-ocor-ops-1', 503, 'RESTORE_UNTESTED', 'EXPECTED_READINESS_GATE'),
    ('ocor-poc-tested-123-ocor-relay-fuseki-1', 503, 'RESTORE_UNTESTED', 'UNCLASSIFIED'),
    ('ocor-poc-tested-123-ocor-ops-1', 500, 'RESTORE_UNTESTED', 'UNCLASSIFIED'),
    ('ocor-poc-tested-123-ocor-ops-1', 503, 'POLICY_UNAVAILABLE', 'UNCLASSIFIED'),
    ('ocor-poc-tested-123-ocor-ops-1', 503, None, 'UNCLASSIFIED'),
])
def test_readiness_classification_is_diagnostic_and_requires_restore_gate(tmp_path, monkeypatch, name, http, reason, classification):
    import json
    writer = GUARD.HealthJournal(tmp_path, [])

    def command(argv):
        if argv[:2] == ['docker', 'inspect']:
            state = {'Health': {'Log': [{'ExitCode': 1, 'Output': f'HTTP Error {http}: Service Unavailable'}]}}
            output = json.dumps(state) + ' 0'
        elif argv[:2] == ['docker', 'logs']:
            output = json.dumps({'operation': 'span', 'span': {'operation': 'readiness_scan',
                               'reason_code': reason, 'ready_reasons': [reason], 'status': 'DENY'}})
        else:
            output = ''
        return {'command': argv, 'exit_code': 0, 'output': output, 'truncated': False}

    monkeypatch.setattr(GUARD, 'health_command', command)
    GUARD.observe_health_event(health_event(name), writer)
    rows = [json.loads(line) for line in writer.path.read_text().splitlines()]
    classified = [r for r in rows if r['kind'] == 'unhealthy_classification']
    assert len(classified) == 1
    assert classified[0]['classification'] == classification
    assert classified[0]['affects_test_outcome'] is False
    GUARD.check_stack({'service': state()}, {'service': state()})


@pytest.mark.parametrize('event', [health_event('open-webui'), health_event(action='die'),
                                  {'Type': 'network'}, health_event(name='ocor-poc-fake;other')])
def test_health_observer_ignores_unrelated_or_malformed_events(tmp_path, monkeypatch, event):
    writer = GUARD.HealthJournal(tmp_path, [])
    monkeypatch.setattr(GUARD, 'health_command', lambda _: pytest.fail('unrelated Docker read'))
    GUARD.observe_health_event(event, writer)
    assert not writer.path.exists()


def test_health_observer_records_missing_container_and_upstream_without_changing_gate(tmp_path, monkeypatch):
    writer = GUARD.HealthJournal(tmp_path, [])
    monkeypatch.setattr(GUARD, 'health_command', lambda argv: {
        'command': argv, 'exit_code': 1, 'output': 'No such container', 'truncated': False})
    GUARD.observe_health_event(health_event(), writer)
    assert 'No such container' in writer.path.read_text()
    GUARD.check_stack({'service': state()}, {'service': state()})
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_stack({'service': state()}, {})


@pytest.mark.parametrize('service', ['terminusdb', 'typedb', 'fuseki', 'opa', 'keycloak',
                                   'openbao', 'postgresql', 'kafka', 'qdrant', 'spire-server'])
def test_health_observer_captures_every_actual_poc_relay_upstream(tmp_path, monkeypatch, service):
    writer = GUARD.HealthJournal(tmp_path, [])
    calls = []
    def command(argv):
        calls.append(argv)
        return {'command': argv, 'exit_code': 0, 'output': '', 'truncated': False}
    monkeypatch.setattr(GUARD, 'health_command', command)
    event = health_event()
    event['Actor']['Attributes']['com.docker.compose.service'] = 'ocor-relay-' + service
    GUARD.observe_health_event(event, writer)
    assert ['docker', 'logs', '--timestamps', '--tail', '200', 'ocor-bootstrap-' + service + '-1'] in calls


def test_health_observer_has_a_total_byte_budget(tmp_path):
    writer = GUARD.HealthJournal(tmp_path, [], max_bytes=1000)
    for _ in range(100):
        writer.write({'kind': 'runner_sample', 'data': 'x' * 200})
    assert writer.path.stat().st_size <= 1000
    assert writer.truncated


def test_health_command_times_out_and_limits_untrusted_output():
    result = GUARD.health_command([sys.executable, '-c', 'import time; time.sleep(5)'], timeout=0.1)
    assert result['error'] == 'TIMEOUT'
    result = GUARD.health_command([sys.executable, '-c', "print('x' * 100000)"], max_bytes=1000)
    assert len(result['output'].encode()) <= 1000
    assert result['truncated']


def test_health_observer_start_failure_is_diagnostic_only(tmp_path, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError('observer unavailable')
    monkeypatch.setattr(GUARD.subprocess, 'Popen', unavailable)
    assert GUARD.start_health_observer(tmp_path, 2700) is None
    assert 'observer unavailable' in (tmp_path / 'health-observer-status.json').read_text()


def test_health_observer_runner_sample_includes_cpu_load_and_memory():
    sample = GUARD.runner_health_sample()
    assert sample['sample_interval_seconds'] == 5
    assert len(sample['load_average']) == 3
    assert len(sample['cpu_ticks']) >= 4
    assert sample['memory_kib']['MemTotal'] > 0
    assert sample['memory_kib']['MemAvailable'] >= 0


def test_health_observer_artifact_manifest_binds_raw_digest(tmp_path):
    import hashlib
    import json
    writer = GUARD.HealthJournal(tmp_path, [])
    writer.write({'kind': 'unhealthy_event', 'identity': 'a' * 64})
    GUARD.finish_health_observer(None, tmp_path)
    manifest = json.loads((tmp_path / 'health-observer-manifest.json').read_text())
    assert manifest['artifacts'][writer.path.name] == hashlib.sha256(writer.path.read_bytes()).hexdigest()


def test_failed_health_observer_does_not_change_successful_pytest(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=1)
    class FailedObserver:
        returncode = 2
        def poll(self):
            return 2
        def wait(self, **kwargs):
            return 2
    monkeypatch.setattr(GUARD, 'start_health_observer', lambda *args: FailedObserver())
    assert GUARD.main() == 0
    assert json.loads((output / 'campaign_result.json').read_text())['status'] == 'PASS'
    assert json.loads((output / 'health-observer-manifest.json').read_text())['observer_exit_code'] == 2


def test_kind_diagnostics_export_remover_probe_latency_and_rejection_times(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=1)
    monkeypatch.setattr(GUARD.kind_observer, 'start_sampler', lambda *args: object())
    monkeypatch.setattr(GUARD.kind_observer, 'stop_sampler', lambda *args: None)
    monkeypatch.setattr(GUARD.kind_observer, 'REMOVER_OBSERVATIONS', [{'pid': 41, 'pgid': 42, 'first_seen': 100}])
    monkeypatch.setattr(GUARD.kind_observer, 'PROBE_OBSERVATIONS', [{'duration_seconds': 10, 'started_at': 'start', 'finished_at': 'end'}])
    monkeypatch.setattr(GUARD.kind_observer, 'REJECTIONS', [{'reason': 'EVENTS_UNAVAILABLE', 'observed_at': 'rejection'}])
    assert GUARD.main() == 0
    report = json.loads((output / 'kind-teardown-observations.json').read_text())
    assert report['remover_observations'][0]['pid'] == 41
    assert report['probe_observations'][0]['duration_seconds'] == 10
    assert report['rejections'][0]['observed_at'] == 'rejection'


def test_running_same_incarnation_is_accepted():
    GUARD.check_stack({'service': state()}, {'service': state()})


@pytest.mark.parametrize('current', [{}, {'service': state(running=False)}, {'service': state(oom=True)}, {'service': state(restarts=1)}, {'service': state(identity='other')}])
def test_loss_oom_restart_or_replacement_is_rejected(current):
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_stack({'service': state()}, current)


def test_empty_stack_is_not_qualifying():
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_stack({}, {})


def test_zero_skip_junit_is_accepted(tmp_path):
    path = tmp_path / 'run.xml'
    path.write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="positive"/></testsuite></testsuites>')
    assert GUARD.check_junit(path)['skipped'] == 0


@pytest.mark.parametrize('xml', ['<testsuites/>', '<testsuite tests="1" failures="1"/>', '<testsuite tests="1" skipped="1"/>', '<testsuite tests="1"><testcase><skipped/></testcase></testsuite>', 'invalid'])
def test_nonqualifying_junit_is_rejected(tmp_path, xml):
    path = tmp_path / 'run.xml'
    path.write_text(xml)
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_junit(path)


def test_missing_junit_is_rejected(tmp_path):
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_junit(tmp_path / 'missing.xml')


def test_manual_restart_is_rejected_even_without_restart_counter_change():
    before = state()
    before['State']['StartedAt'] = '2026-10-07T02:00:00Z'
    after = state()
    after['State']['StartedAt'] = '2026-10-07T02:00:05Z'
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_stack({'service': before}, {'service': after})


def test_credential_redaction_preserves_failure_and_counts():
    from bootstrap_ci_environment import redact
    assert redact('FAIL: secret-token; 1 failed, 0 skipped', ['secret-token']) == 'FAIL: [REDACTED]; 1 failed, 0 skipped'


def test_pem_redaction_removes_key_material():
    from bootstrap_ci_environment import redact
    begin = '-'.join(['-----BEGIN PRIVATE KEY', '----'])
    end = '-'.join(['-----END PRIVATE KEY', '----'])
    assert 'private-data' not in redact(begin + '\nprivate-data\n' + end, [])


def test_required_guard_is_executed(tmp_path):
    path = tmp_path / 'run.xml'
    path.write_text('<testsuite tests="1"><testcase classname="tests.tasks.test_ocor_dev_0049" name="live"/></testsuite>')
    assert GUARD.check_junit(path, required_modules=['test_ocor_dev_0049'])['tests'] == 1


def test_missing_guard_cannot_be_hidden_by_other_passing_tests(tmp_path):
    path = tmp_path / 'run.xml'
    path.write_text('<testsuite tests="1"><testcase classname="tests.tasks.test_ocor_dev_0048" name="live"/></testsuite>')
    with pytest.raises(GUARD.CampaignError, match='required guard'):
        GUARD.check_junit(path, required_modules=['test_ocor_dev_0049'])


def test_candidate_head_is_bound_before_execution(tmp_path):
    import subprocess
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '--allow-empty', '-qm', 'test'], check=True)
    head = subprocess.check_output(['git', '-C', str(tmp_path), 'rev-parse', 'HEAD'], text=True).strip()
    GUARD.verify_revision(tmp_path, head)
    with pytest.raises(GUARD.CampaignError, match='HEAD'):
        GUARD.verify_revision(tmp_path, '0' * 40)


def test_candidate_tracked_changes_are_rejected(tmp_path):
    import subprocess
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    file = tmp_path / 'file'
    file.write_text('original')
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'file'], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'test'], check=True)
    head = subprocess.check_output(['git', '-C', str(tmp_path), 'rev-parse', 'HEAD'], text=True).strip()
    file.write_text('changed')
    with pytest.raises(GUARD.CampaignError, match='tracked'):
        GUARD.verify_revision(tmp_path, head)


def test_download_digest_matches_and_mismatch_fails_closed():
    import hashlib
    from provision_qualification_tools import checked_digest
    data = b'qualification-tool'
    checked_digest(data, hashlib.sha256(data).hexdigest())
    with pytest.raises(ValueError, match='checksum mismatch'):
        checked_digest(data + b'tampered', hashlib.sha256(data).hexdigest())


def test_qualification_lock_checks_are_non_mutating_and_fail_closed(tmp_path):
    import json
    from copy import deepcopy
    from provision_qualification_tools import load_lock
    lock = json.loads((Path(__file__).resolve().parents[2] / 'infra/qualification_tools.lock.json').read_text())
    (tmp_path / 'infra').mkdir()
    path = tmp_path / 'infra/qualification_tools.lock.json'
    path.write_text(json.dumps(lock))
    assert len(load_lock(tmp_path)) == 3
    assert not (tmp_path / '.ocor').exists()
    for field, value in [('source_sha256', 'wrong'), ('source', 'http://untrusted.invalid/tool'), ('archive_member', '../helm')]:
        damaged = deepcopy(lock)
        damaged['tools'][0][field] = value
        path.write_text(json.dumps(damaged))
        with pytest.raises(ValueError):
            load_lock(tmp_path)
    path.unlink()
    with pytest.raises(OSError):
        load_lock(tmp_path)


def test_fuseki_resource_validation_uses_java_not_init():
    from bootstrap_ci_environment import running_jvm_args
    assert running_jvm_args('PID COMMAND\n1 /sbin/docker-init -- /opt/fuseki/fuseki-server\n41 /opt/java/bin/java -Xms128m -Xmx1G -jar server.jar\n')[:3] == ['/opt/java/bin/java', '-Xms128m', '-Xmx1G']


@pytest.mark.parametrize('processes', [
    'COMMAND\n/sbin/docker-init -- server\n',
    'COMMAND\njava -Xms128m -Xmx4G -jar server.jar\n',
    'COMMAND\njava -Xms128m -Xmx1G -Xmx4G -jar server.jar\n',
    'COMMAND\njava -Xms128m -Xmx1G -XX:MaxHeapSize=4G -jar server.jar\n',
    'COMMAND\njava -Xms128m -Xmx1G\njava -Xms128m -Xmx1G\n',
])
def test_fuseki_unbounded_absent_or_ambiguous_jvm_fails_closed(processes):
    from bootstrap_ci_environment import running_jvm_args
    from ocor_bootstrap_lib import BootstrapError
    with pytest.raises(BootstrapError):
        running_jvm_args(processes)


@pytest.mark.parametrize("resource_kind", ["containers", "volumes", "networks"])
def test_ci_teardown_missing_credentials_with_resources_fails_closed(tmp_path, monkeypatch, resource_kind):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    resources = {kind: [] for kind in ("containers", "volumes", "networks")}
    resources[resource_kind] = ["owned-resource"]
    monkeypatch.setattr(ci, "owned_resources", lambda repository: resources, raising=False)
    monkeypatch.setattr(ci, "execute", lambda *args: pytest.fail("must not mutate without credentials"))
    with pytest.raises(BootstrapError, match="credentials absent.*resources remain"):
        ci.teardown(tmp_path)


def test_ci_teardown_absent_credentials_and_no_resources_is_verified_noop(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    monkeypatch.setattr(ci, "owned_resources", lambda repository: {
        "containers": [], "volumes": [], "networks": []
    }, raising=False)
    monkeypatch.setattr(ci, "execute", lambda *args: pytest.fail("empty stack must not call Compose"))
    assert ci.teardown(tmp_path) == {"status": "PASS", "operation": "teardown", "result": "ALREADY_REMOVED",
                                    "residual": {"containers": [], "volumes": [], "networks": []}}


def test_ci_teardown_inventory_failure_is_not_an_empty_stack(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    def fail(*args):
        raise BootstrapError("docker inventory failed")
    monkeypatch.setattr(ci, "execute", fail)
    with pytest.raises(BootstrapError, match="docker inventory failed"):
        ci.teardown(tmp_path)


def test_ci_teardown_existing_credentials_runs_governed_reset_and_checks_residue(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    (tmp_path / ".ocor").mkdir()
    (tmp_path / ".ocor/bootstrap.env").touch()
    calls = []
    monkeypatch.setattr(ci, "execute", lambda *args: calls.append(args) or "")
    monkeypatch.setattr(ci, "owned_resources", lambda repository: {
        "containers": [], "volumes": [], "networks": []
    }, raising=False)
    assert ci.teardown(tmp_path)["result"] == "REMOVED"
    assert calls[0][1] == [sys.executable, "scripts/reset_test_environment.py", "--execute"]
    assert calls[0][3] == 180


def test_ci_teardown_residual_resources_are_a_failure(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / ".ocor").mkdir()
    (tmp_path / ".ocor/bootstrap.env").touch()
    monkeypatch.setattr(ci, "execute", lambda *args: "")
    monkeypatch.setattr(ci, "owned_resources", lambda repository: {
        "containers": [], "volumes": ["residue"], "networks": []
    }, raising=False)
    with pytest.raises(BootstrapError, match="resources remain after teardown"):
        ci.teardown(tmp_path)


@pytest.mark.parametrize("exit_code", [0, 4])
def test_build_log_survives_success_and_nonzero_exit(tmp_path, exit_code):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / "reports/tests").mkdir(parents=True)
    command = [sys.executable, "-c", f"import sys; print('locked recipe step', flush=True); sys.exit({exit_code})"]
    if exit_code:
        with pytest.raises(BootstrapError, match="build failed"):
            ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    else:
        ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    assert (tmp_path / "reports/tests/ci_fuseki_build.log").read_text() == "locked recipe step\n"


def test_build_timeout_retains_last_step_and_fails_closed(tmp_path):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / "reports/tests").mkdir(parents=True)
    command = [sys.executable, "-c", "import time; print('downloading pinned archive', flush=True); time.sleep(10)"]
    with pytest.raises(BootstrapError, match="timeout after 1s.*build"):
        ci.execute_logged(tmp_path, command, "build", 1, "ci_fuseki_build.log")
    assert "downloading pinned archive" in (tmp_path / "reports/tests/ci_fuseki_build.log").read_text()


def _retained_build_logs(capsys):
    import json
    rows = []
    for line in capsys.readouterr().out.splitlines():
        if line.startswith("{"):
            rows.append(json.loads(line))
    return [row["retained_log"] for row in rows if "retained_log" in row]


@pytest.mark.parametrize("exit_code", [0, 4])
def test_recipe_build_stdout_keeps_the_complete_log_after_the_file_is_removed(tmp_path, capsys, exit_code):
    """Lane teardown deletes the repository, which is the only on-disk copy."""
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / "reports/tests").mkdir(parents=True)
    command = [sys.executable, "-c", f"import sys; print('locked recipe step', flush=True); sys.exit({exit_code})"]
    log = tmp_path / "reports/tests/ci_fuseki_build.log"
    if exit_code:
        with pytest.raises(BootstrapError, match="build failed"):
            ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    else:
        ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    original = log.read_text()
    log.unlink()
    assert _retained_build_logs(capsys) == [original]
    assert original == "locked recipe step\n"


def test_recipe_build_timeout_stdout_keeps_the_partial_log(tmp_path, capsys):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / "reports/tests").mkdir(parents=True)
    command = [sys.executable, "-c", "import time; print('downloading pinned archive', flush=True); time.sleep(10)"]
    with pytest.raises(BootstrapError, match="timeout after 1s.*build"):
        ci.execute_logged(tmp_path, command, "build", 1, "ci_fuseki_build.log")
    assert "downloading pinned archive" in _retained_build_logs(capsys)[-1]


def test_recipe_build_refuses_a_symlink_log_and_does_not_read_its_target(tmp_path, capsys):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    target = tmp_path / "secret-target"
    target.write_text("secret-bytes\n")
    log = tmp_path / "reports/tests/ci_fuseki_build.log"
    log.parent.mkdir(parents=True)
    log.symlink_to(target)
    command = [sys.executable, "-c", "print('must-not-run')"]
    with pytest.raises(BootstrapError, match="symlink"):
        ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    assert "secret-bytes" not in capsys.readouterr().out
    assert "must-not-run" not in target.read_text()
    assert target.read_text() == "secret-bytes\n"


def test_full_suite_budget_is_90_minutes_and_60_minutes_requires_decision():
    assert GUARD.check_deadline(3599) is False
    assert GUARD.check_deadline(3601) is True
    assert GUARD.check_deadline(5399) is True
    with pytest.raises(GUARD.CampaignError, match="90-minute"):
        GUARD.check_deadline(5400)


def test_teardown_exports_exact_residue_even_when_reset_fails(tmp_path, monkeypatch, capsys):
    import json
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / ".ocor").mkdir()
    (tmp_path / ".ocor/bootstrap.env").touch()
    residue = {"containers": [], "volumes": ["owned-volume"], "networks": ["owned-network"]}
    monkeypatch.setattr(ci, "owned_resources", lambda repository: residue)
    def fail(*args):
        raise BootstrapError("governed reset failed")
    monkeypatch.setattr(ci, "execute", fail)
    with pytest.raises(BootstrapError):
        ci.teardown(tmp_path)
    records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert records[-1]["residual"] == residue
    assert records[-1]["status"] == "FAIL"


def test_session_volume_attribution_does_not_depend_on_event_order():
    import bootstrap_ci_environment as ci
    events = [
        {"Type": "volume", "Action": "mount", "Actor": {"ID": "owned-volume", "Attributes": {"container": "test-id"}}},
        {"Type": "volume", "Action": "mount", "Actor": {"ID": "foreign-volume", "Attributes": {"container": "foreign-id"}}},
        {"Type": "container", "Action": "create", "Actor": {"ID": "test-id", "Attributes": {"name": "ocor-spike-0023-session"}}},
        {"Type": "container", "Action": "create", "Actor": {"ID": "foreign-id", "Attributes": {"name": "open-webui"}}},
    ]
    assert ci.session_resources(events) == {"containers": {"test-id": "ocor-spike-0023-session"}, "volumes": ["owned-volume"], "networks": {}}
    assert ci.session_resources(list(reversed(events))) == ci.session_resources(events)


def test_preexisting_volume_is_not_deleted_by_session_cleanup(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    (tmp_path / ".ocor").mkdir()
    import json
    record = {"repository": str(tmp_path.resolve()), "before_volumes": ["preexisting"],
              "resources": {"containers": {}, "volumes": ["preexisting", "created"]}}
    (tmp_path / ".ocor/campaign-resources.json").write_text(json.dumps(record))
    calls = []
    monkeypatch.setattr(ci, "execute", lambda repo, cmd, label, timeout: calls.append(cmd) or "")
    monkeypatch.setattr(ci, "session_inventory", lambda repository: {"containers": {}, "volumes": ["preexisting", "created"]} if not calls else {"containers": {}, "volumes": ["preexisting"]})
    ci.cleanup_session_resources(tmp_path)
    assert calls == [["docker", "volume", "rm", "created"]]


def test_failed_session_volume_removal_preserves_error(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    from ocor_bootstrap_lib import BootstrapError
    import json
    (tmp_path / ".ocor").mkdir()
    (tmp_path / ".ocor/campaign-resources.json").write_text(json.dumps({
        "repository": str(tmp_path.resolve()), "before_volumes": [],
        "resources": {"containers": {}, "volumes": ["created"]}}))
    monkeypatch.setattr(ci, "session_inventory", lambda repository: {"containers": {}, "volumes": ["created"]})
    monkeypatch.setattr(ci, "execute", lambda *args: "")
    with pytest.raises(BootstrapError, match="session resources remain"):
        ci.cleanup_session_resources(tmp_path)


def stub_completed_campaign(tmp_path, monkeypatch, *, seconds, recorder_error=False):
    import json
    import bootstrap_ci_environment as ci
    (tmp_path / "scripts").mkdir()
    (tmp_path / ".ocor").mkdir()
    env_file = tmp_path / ".ocor/bootstrap.env"
    values = {key: f"synthetic-case-{index}-end"
              for index, key in enumerate((*ci.GENERATED_SECRET_KEYS, "OCOR_SPIRE_JOIN_TOKEN"))}
    values["OCOR_LOCAL_POSTGRES_PASSWORD"] = "unit-private-value"
    values["OCOR_SPIRE_BOOTSTRAP_DIR"] = str(tmp_path / ".ocor/spire")
    env_file.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    env_file.chmod(0o600)
    monkeypatch.setenv("OCOR_BOOTSTRAP_ENV", str(env_file))
    monkeypatch.setenv("OCOR_LIVE_POSTGRES_DSN", "postgresql:" + "//ocor:" +
                       values["OCOR_LOCAL_POSTGRES_PASSWORD"] + "@127.0.0.1:55433/ocor")
    output = tmp_path / "run"
    monkeypatch.setattr(GUARD, "__file__", str(tmp_path / "scripts/campaign.py"))
    monkeypatch.setattr(sys, "argv", ["campaign.py", "--execute", "--output-dir", str(output)])
    snapshot = {str(n): state() for n in range(GUARD.MANDATORY_CONTAINERS)}
    monkeypatch.setattr(GUARD, "inspect_stack", lambda: snapshot)
    monkeypatch.setattr(GUARD, "inspect_kubernetes_runtimes", lambda: {})
    monkeypatch.setattr(GUARD, "collect_kubernetes_diagnostics", lambda path: path.write_text("no nodes\n"))
    ticks = iter([0, seconds, seconds, seconds])
    monkeypatch.setattr(GUARD.time, "monotonic", lambda: next(ticks))
    class Recorder:
        def __init__(self, repository):
            pass
        def finish(self):
            if recorder_error:
                raise ci.BootstrapError("event capture failed")
    monkeypatch.setattr(GUARD.kind_observer, "start_sampler", lambda *args: None)
    # Separate diagnostic port; existing supervisor assertions stay identical.
    monkeypatch.setattr(GUARD, "start_health_observer", lambda *args: None)
    class Process:
        pid = 99999
        returncode = 0
        def poll(self):
            return 0
    def launch(*args, stdout, **kwargs):
        stdout.write("unit-private-value; 1 passed\n")
        (Path(stdout.name).parent / "runtime_junit_post_approval.xml").write_text('<testsuite tests="1"><testcase classname="tests.tasks.test_ocor_dev_0048"/></testsuite>')
        return Process()
    monkeypatch.setattr(GUARD, "SessionRecorder", Recorder)
    monkeypatch.setattr(GUARD.subprocess, "Popen", launch)
    monkeypatch.setattr(GUARD, "collect_stack_diagnostics", lambda *args: None)
    return output, json


def test_completed_process_after_deadline_is_still_rejected(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=5401)
    assert GUARD.main() == 1
    assert "90-minute" in json.loads((output / "campaign_result.json").read_text())["error"]


def test_event_capture_failure_is_fail_closed_and_logs_are_still_redacted(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=1, recorder_error=True)
    assert GUARD.main() == 1
    assert json.loads((output / "campaign_result.json").read_text())["status"] == "FAIL"
    assert "unit-private-value" not in (output / "post_remediation_runtime.log").read_text()


@pytest.mark.parametrize("event", [
    {"Type": "container", "Action": "create", "Actor": None},
    {"Type": "container", "Action": "create", "Actor": {"ID": "id", "Attributes": {"name": None}}},
    {"Type": "volume", "Action": "mount", "Actor": {"ID": "volume", "Attributes": {}}},
])
def test_malformed_ownership_event_cannot_silently_lose_attribution(event):
    import json
    from types import SimpleNamespace
    import bootstrap_ci_environment as ci
    recorder = ci.SessionRecorder.__new__(ci.SessionRecorder)
    recorder.process = SimpleNamespace(stdout=iter([json.dumps(event) + "\n"]))
    recorder.events = []
    recorder.errors = []
    recorder.observe()
    assert recorder.errors


def test_kubernetes_runtime_initial_start_and_proven_shutdown_are_allowed(monkeypatch):
    history = {}
    GUARD.check_kubernetes_runtimes(history, {'node:containerd': {'restarts': 0, 'active': 'activating', 'pid': 0}})
    GUARD.check_kubernetes_runtimes(history, {'node:containerd': {'restarts': 0, 'active': 'active', 'pid': 111}})
    GUARD.check_kubernetes_runtimes(history, {'node:containerd': {'restarts': 0, 'active': 'active', 'pid': 111}})
    seen = []
    monkeypatch.setattr(GUARD.kind_observer, 'confirm_missing_node', seen.append)
    GUARD.check_kubernetes_runtimes(history, {})
    assert seen == ['node'] and history == {}


@pytest.mark.parametrize('current', [
    {'restarts': 1, 'active': 'active', 'pid': 6825},
    {'restarts': 0, 'active': 'active', 'pid': 6825},
    {'restarts': 0, 'active': 'failed', 'pid': 0},
    {'restarts': 0, 'active': 'inactive', 'pid': 0},
])
def test_kubernetes_internal_restart_or_failure_cannot_qualify(current):
    history = {}
    GUARD.check_kubernetes_runtimes(history, {'node:containerd': {'restarts': 0, 'active': 'active', 'pid': 111}})
    with pytest.raises(GUARD.CampaignError, match='Kubernetes service'):
        GUARD.check_kubernetes_runtimes(history, {'node:containerd': current})


def test_kubernetes_first_observation_already_restarted_fails_closed():
    with pytest.raises(GUARD.CampaignError, match='Kubernetes service'):
        GUARD.check_kubernetes_runtimes({}, {'node:kubelet': {'restarts': 1, 'active': 'active', 'pid': 50}})


def test_kubernetes_runtime_inventory_is_confined_to_owned_cluster(monkeypatch):
    from types import SimpleNamespace
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        if command[:2] == ['docker', 'ps']:
            return SimpleNamespace(returncode=0, stdout='aaaaaaaaaaaa\n')
        if command[:2] == ['docker', 'inspect']:
            return SimpleNamespace(returncode=0, stdout='[{"Id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","Name":"/ocor-poc-control-plane","State":{"Running":true,"OOMKilled":false},"RestartCount":0,"NetworkSettings":{"Networks":{"ocor-bootstrap_ocor-bootstrap":{}}},"Config":{"Labels":{"io.x-k8s.kind.cluster":"ocor-poc"}}}]')
        return SimpleNamespace(returncode=0, stdout='ActiveState=active\nMainPID=111\nNRestarts=0\n')
    monkeypatch.setattr(GUARD.subprocess, 'run', run)
    assert len(GUARD.inspect_kubernetes_runtimes()) == 2
    assert calls[0][-1] == 'label=io.x-k8s.kind.cluster=ocor-poc'
    assert all(c[2] == 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' for c in calls if c[:2] == ['docker', 'exec'])


def test_kubernetes_runtime_inventory_rejects_foreign_name(monkeypatch):
    from types import SimpleNamespace
    def run(command, **kwargs):
        if command[:2] == ['docker', 'ps']:
            return SimpleNamespace(returncode=0, stdout='bbbbbbbbbbbb\n')
        if command[:2] == ['docker', 'inspect']:
            return SimpleNamespace(returncode=0, stdout='[{"Id":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","Name":"/open-webui","State":{"Running":true,"OOMKilled":false},"RestartCount":0,"NetworkSettings":{"Networks":{"ocor-bootstrap_ocor-bootstrap":{}}},"Config":{"Labels":{"io.x-k8s.kind.cluster":"ocor-poc"}}}]')
        pytest.fail('foreign container must never be entered')
    monkeypatch.setattr(GUARD.subprocess, 'run', run)
    with pytest.raises(GUARD.CampaignError, match='scope'):
        GUARD.inspect_kubernetes_runtimes()


def test_full_campaign_rejects_an_internal_runtime_restart(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=10)
    monkeypatch.setattr(GUARD, 'inspect_kubernetes_runtimes', lambda: {
        'owned-node:containerd': {'restarts': 1, 'active': 'active', 'pid': 6825}})
    assert GUARD.main() == 1
    result = json.loads((output / 'campaign_result.json').read_text())
    assert result['status'] == 'FAIL'
    assert 'Kubernetes service restarted' in result['error']
    assert (output / 'kubernetes-diagnostics.log').exists()


def test_kubelet_bootstrap_pid_change_before_admission_is_allowed():
    history = {}
    for pid in (241, 749):
        GUARD.check_kubernetes_runtimes(history, {'node:kubelet': {
            'restarts': 0, 'active': 'active', 'pid': pid, 'admitted': False}})
    GUARD.check_kubernetes_runtimes(history, {'node:kubelet': {
        'restarts': 0, 'active': 'active', 'pid': 749, 'admitted': True}})
    assert history['node:kubelet']['pid'] == 749
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_kubernetes_runtimes(history, {'node:kubelet': {
            'restarts': 0, 'active': 'active', 'pid': 800, 'admitted': True}})


@pytest.mark.parametrize('service', ['containerd', 'kubelet'])
def test_genuine_auto_restart_is_rejected_even_during_node_bootstrap(service):
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_kubernetes_runtimes({}, {'node:' + service: {
            'restarts': 1, 'active': 'active', 'pid': 800, 'admitted': False}})


def test_stop_interrupts_the_owned_suspended_process_group():
    import os
    import signal
    import subprocess
    process = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        os.killpg(process.pid, signal.SIGSTOP)
        GUARD.stop(process, resume=True)
        assert process.poll() is not None
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGCONT)
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)


@pytest.mark.parametrize('active,pid', [('inactive', 0), ('activating', 0), ('active', 0)])
def test_admitted_node_must_have_running_kubelet_on_first_observation(active, pid):
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_kubernetes_runtimes({}, {'node:kubelet': {
            'restarts': 0, 'active': active, 'pid': pid, 'admitted': True}})


# --- Parallel CI parts (PO decision REM-0017-CI-CAMPAIGN-DURATION, 2026-10-09) ---

HELM = 'tests/tasks/test_ocor_dev_0049.py::test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness'
NODEIDS = [HELM] + [f'tests/tasks/test_ocor_dev_00{n:02d}.py::test_case[{k}]' for n in range(10, 20) for k in range(7)] + [
    'tests/runtime/test_surface.py::TestSandbox::test_rejects[sum(*[1, 2])]',
    'tests/tasks/test_ocor_dev_0048.py::test_repair4_svid_bounds_identity_and_secret',
    'tests/tasks/test_ocor_dev_0049.py::test_restore_replay_is_deterministic',
    'tests/tasks/test_ocor_dev_0049.py::test_custodian_signed_receipt_time_branches[future]',
]


def module_of(node):
    return node.split('::', 1)[0]


def test_modules_are_never_split_except_qualified_0049():
    # PO 2026-10-10 supersedes the indivisible 0049 constraint after REM19 GO.
    for count in (2, 3, 4):
        parts = GUARD.partition(NODEIDS, count)
        owner = {}
        for index, part in enumerate(parts):
            for node in part:
                if module_of(node) == "tests/tasks/test_ocor_dev_0049.py":
                    continue
                assert owner.setdefault(module_of(node), index) == index, node
        assert next(part for part in parts if HELM in part) == [HELM]


def test_qualified_0049_cases_split_and_helm_has_its_own_part():
    nodes = [HELM] + [f"tests/tasks/test_ocor_dev_0049.py::test_case[{k}]" for k in range(389)]
    parts = GUARD.partition(nodes, 4)
    assert next(part for part in parts if HELM in part) == [HELM]
    assert sorted(node for part in parts for node in part) == sorted(nodes)
    assert sum(bool(part) for part in parts) == 4
    assert max(len(part) for part in parts if HELM not in part) == 130


def test_helm_is_reserved_even_if_other_tests_are_heavier(monkeypatch):
    monkeypatch.setattr(GUARD, "node_weight", lambda node, profile: 1 if node == HELM else 10000)
    nodes = [HELM, "one.py::test_one", "two.py::test_two", "three.py::test_three"]
    parts = GUARD.partition(nodes, 3)
    assert next(part for part in parts if HELM in part) == [HELM]
    assert sorted(node for part in parts for node in part) == sorted(nodes)


def test_partition_requires_more_units_than_parts():
    with pytest.raises(GUARD.CampaignError, match='units'):
        GUARD.partition(['a.py::t1', 'a.py::t2', 'a.py::t3'], 2)


def test_partition_is_deterministic_complete_disjoint_and_balanced():
    parts = GUARD.partition(NODEIDS, 3)
    assert parts == GUARD.partition(list(NODEIDS), 3)
    assert GUARD.partition_digest(parts) == GUARD.partition_digest(GUARD.partition(NODEIDS, 3))
    assert len(parts) == 3 and all(parts)
    flat = [node for part in parts for node in part]
    assert sorted(flat) == sorted(NODEIDS) and len(flat) == len(set(flat))
    order = {node: index for index, node in enumerate(NODEIDS)}
    assert all(part == sorted(part, key=order.__getitem__) for part in parts)
    loads = [sum(GUARD.node_weight(node) for node in part) for part in parts]
    units = GUARD.partition_units(NODEIDS)
    assert max(loads) - min(loads) <= max(sum(GUARD.node_weight(node) for node in unit) for unit in units)
    assert GUARD.node_weight(HELM) > GUARD.DEFAULT_TEST_WEIGHT


@pytest.mark.parametrize('count', [0, 1])
def test_partition_requires_at_least_two_parts(count):
    with pytest.raises(GUARD.CampaignError, match='at least 2'):
        GUARD.partition(NODEIDS, count)


@pytest.mark.parametrize('nodeids', [[], ['a.py::t', 'a.py::t'], ['a.py::t'], ['a.py::t', 'a.py::u']])
def test_partition_rejects_empty_duplicate_or_too_small_collections(nodeids):
    with pytest.raises(GUARD.CampaignError):
        GUARD.partition(nodeids, 2)


def test_junit_identity_matches_real_pytest_junit(tmp_path):
    import subprocess
    import xml.etree.ElementTree as ET
    package = tmp_path / 'tests/tasks'
    package.mkdir(parents=True)
    (package / 'test_sample.py').write_text(
        'import pytest\n'
        'def test_plain():\n    pass\n'
        'class TestGroup:\n    @pytest.mark.parametrize("v", ["sum(*[1, 2])", "a::b", "x/y"])\n'
        '    def test_param(self, v):\n        pass\n')
    junit = tmp_path / 'run.xml'
    collected = GUARD.collect_nodeids(tmp_path, ['tests/'])
    assert len(collected) == 4
    subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', f'--junitxml={junit}', *collected],
                   cwd=tmp_path, check=True, capture_output=True)
    reported = sorted((case.get('classname'), case.get('name')) for case in ET.parse(junit).getroot().iter('testcase'))
    assert reported == sorted(GUARD.junit_identity(node) for node in collected)


def test_collection_failure_is_not_an_empty_selection(tmp_path):
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests/test_broken.py').write_text('raise RuntimeError("import failure")\n')
    with pytest.raises(GUARD.CampaignError, match='collection'):
        GUARD.collect_nodeids(tmp_path, ['tests/'])


@pytest.mark.parametrize('selection', [['tests/'], ['tests/test_imports.py::test_repository_imports']])
def test_collection_and_execution_resolve_the_selected_repository(tmp_path, monkeypatch, selection):
    """Explicit parts must import root packages without another module's side effects."""
    import subprocess
    repository = tmp_path / 'candidate'
    suite = repository / 'ocor-runtime'
    (suite / 'tests').mkdir(parents=True)
    (suite / 'src').mkdir()
    (repository / 'spikes').mkdir()
    (repository / 'spikes/__init__.py').write_text('SOURCE = "candidate"\n')
    (suite / 'src/local_runtime.py').write_text('SOURCE = "candidate-runtime"\n')
    (suite / 'tests/test_imports.py').write_text(
        'import spikes\nimport local_runtime\n'
        'def test_repository_imports():\n'
        '    assert spikes.SOURCE == "candidate"\n'
        '    assert local_runtime.SOURCE == "candidate-runtime"\n')
    # Model an inherited implementer checkout; the candidate must take precedence.
    inherited = tmp_path / 'implementer'
    (inherited / 'spikes').mkdir(parents=True)
    (inherited / 'spikes/__init__.py').write_text('raise RuntimeError("foreign checkout")\n')
    monkeypatch.setenv('PYTHONPATH', str(inherited))
    collected = GUARD.collect_nodeids(suite, selection)
    assert collected == ['tests/test_imports.py::test_repository_imports']
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', *collected],
        cwd=suite, env=GUARD.pytest_environment(suite), capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert '1 passed' in result.stdout


def test_explicit_collection_imports_root_without_inherited_pythonpath(tmp_path, monkeypatch):
    suite = tmp_path / 'ocor-runtime'
    (suite / 'tests').mkdir(parents=True)
    (tmp_path / 'root_module.py').write_text('VALUE = 42\n')
    (suite / 'tests/test_root.py').write_text(
        'from root_module import VALUE\ndef test_value():\n    assert VALUE == 42\n')
    monkeypatch.delenv('PYTHONPATH', raising=False)
    assert GUARD.collect_nodeids(suite, ['tests/test_root.py::test_value']) == [
        'tests/test_root.py::test_value']


def test_repository_path_does_not_mask_a_real_collection_failure(tmp_path, monkeypatch):
    suite = tmp_path / 'ocor-runtime'
    (suite / 'tests').mkdir(parents=True)
    (tmp_path / 'root_module.py').write_text('raise RuntimeError("real root import failure")\n')
    (suite / 'tests/test_root.py').write_text('import root_module\ndef test_value():\n    pass\n')
    monkeypatch.delenv('PYTHONPATH', raising=False)
    with pytest.raises(GUARD.CampaignError, match='real root import failure'):
        GUARD.collect_nodeids(suite, ['tests/test_root.py::test_value'])


def test_part_budget_is_45_minutes_and_30_minutes_requires_rebalancing():
    assert GUARD.check_deadline(1799, limit=GUARD.PART_LIMIT_SECONDS, threshold=GUARD.PART_REBALANCE_SECONDS) is False
    assert GUARD.check_deadline(1801, limit=GUARD.PART_LIMIT_SECONDS, threshold=GUARD.PART_REBALANCE_SECONDS) is True
    with pytest.raises(GUARD.CampaignError, match='45-minute'):
        GUARD.check_deadline(2700, limit=GUARD.PART_LIMIT_SECONDS, threshold=GUARD.PART_REBALANCE_SECONDS)


def junit_xml(nodes, *, outcome=None):
    cases = []
    for node in nodes:
        classname, name = GUARD.junit_identity(node)
        body = f'<{outcome} message="x"/>' if outcome else ''
        cases.append(f'<testcase classname="{classname}" name="{name}" time="1.0">{body}</testcase>')
    counts = {key: (len(nodes) if outcome == key[:-1] or (outcome == 'skipped' and key == 'skipped') else 0) for key in ('failures', 'errors', 'skipped')}
    attrs = ' '.join(f'{key}="{value}"' for key, value in counts.items())
    return f'<testsuites><testsuite name="pytest" tests="{len(nodes)}" {attrs}>{"".join(cases)}</testsuite></testsuites>'


def write_parts(root, nodeids, count, *, mutate=None):
    import hashlib
    import json
    import math
    from xml.sax.saxutils import quoteattr
    parts = GUARD.partition(nodeids, count)
    profile = GUARD.load_weights()
    collected = GUARD.collection_digest(nodeids)
    for index, selected in enumerate(parts, start=1):
        part = root / f'ocor-full-part-{index}-sha' / f'part-{index}'
        part.mkdir(parents=True)
        executed = list(selected)
        meta = {'collected_count': len(nodeids), 'collected_sha256': collected, 'partition_sha256': GUARD.partition_digest(parts),
                'selected_weight_seconds': math.fsum(GUARD.node_weight(n, profile) for n in selected),
                'weights_sha256': hashlib.sha256(GUARD.WEIGHTS_PATH.read_bytes()).hexdigest(),
                'selected': selected, 'shard_count': count, 'shard_index': index}
        result = {'status': 'PASS', 'duration_seconds': 600.0 + index, 'shard_index': index, 'shard_count': count}
        outcome = None
        if mutate:
            executed, meta, result, outcome = mutate(index, executed, meta, result)
        (part / 'partition.json').write_text(json.dumps(meta))
        (part / 'campaign_result.json').write_text(json.dumps(result))
        (part / 'runtime_junit_post_approval.xml').write_text(junit_xml(executed, outcome=outcome).replace('name="test_rejects[sum(*[1, 2])]"', 'name=' + quoteattr('test_rejects[sum(*[1, 2])]')))
        (part / 'runtime_coverage.data').write_text('coverage')
    return parts


def stub_aggregation(tmp_path, monkeypatch):
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda directory, selection: list(NODEIDS))
    monkeypatch.setattr(GUARD, 'combine_coverage', lambda suite, files, output: (output / 'runtime_coverage_post_approval.json').write_text('{"totals": {}}'))
    return tmp_path / 'parts', tmp_path / 'aggregate'


def test_aggregate_accepts_exact_union_and_merges_junit(tmp_path, monkeypatch):
    import json
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3)
    result = GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=['test_ocor_dev_0048', 'test_ocor_dev_0049'])
    assert result['status'] == 'PASS'
    assert result['union'] == {'collected': len(NODEIDS), 'executed': len(NODEIDS), 'missing': [], 'duplicated': [], 'unexpected': []}
    assert [part['shard_index'] for part in result['parts']] == [1, 2, 3]
    assert GUARD.check_junit(output / 'runtime_junit_post_approval.xml')['tests'] == len(NODEIDS)
    assert json.loads((output / 'campaign_result.json').read_text())['status'] == 'PASS'


def drop_first(index, executed, meta, result):
    # Parts 1 and 2 hold one heavy case each; drop from the part with many cases.
    return (executed[1:] if index == 3 else executed), meta, result, None


def duplicate_into_two(index, executed, meta, result):
    return (executed + [HELM] if HELM not in executed else executed), meta, result, None


def add_unexpected(index, executed, meta, result):
    return (executed + ['tests/tasks/test_extra.py::test_unknown'] if index == 2 else executed), meta, result, None


def skipped_part(index, executed, meta, result):
    return executed, meta, result, ('skipped' if index == 3 else None)


def failed_part(index, executed, meta, result):
    return executed, meta, result, ('failure' if index == 1 else None)


def foreign_collection(index, executed, meta, result):
    return executed, {**meta, 'collected_sha256': '0' * 64} if index == 2 else meta, result, None


def changed_selection(index, executed, meta, result):
    return executed, {**meta, 'selected': meta['selected'][1:]} if index == 1 else meta, result, None


def failed_campaign(index, executed, meta, result):
    return executed, meta, ({**result, 'status': 'FAIL'} if index == 2 else result), None


def overlong_part(index, executed, meta, result):
    return executed, meta, ({**result, 'duration_seconds': 2700.0} if index == 3 else result), None


def wrong_count(index, executed, meta, result):
    return executed, {**meta, 'shard_count': 2} if index == 1 else meta, result, None


@pytest.mark.parametrize('mutate,reason', [
    (drop_first, 'missing'), (duplicate_into_two, 'duplicated'), (add_unexpected, 'unexpected'),
    (skipped_part, 'nonqualifying JUnit'), (failed_part, 'nonqualifying JUnit'), (foreign_collection, 'collection'),
    (changed_selection, 'partition'), (failed_campaign, 'not PASS'), (overlong_part, '45-minute'), (wrong_count, 'shard'),
])
def test_aggregate_rejects_every_nonqualifying_union(tmp_path, monkeypatch, mutate, reason):
    import json
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3, mutate=mutate)
    with pytest.raises(GUARD.CampaignError, match=reason):
        GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=['test_ocor_dev_0048'])
    assert json.loads((output / 'campaign_result.json').read_text())['status'] == 'FAIL'


def test_aggregate_rejects_a_missing_part(tmp_path, monkeypatch):
    import shutil
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3)
    shutil.rmtree(parts_dir / 'ocor-full-part-2-sha')
    with pytest.raises(GUARD.CampaignError, match='parts'):
        GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=[])


def test_aggregate_rejects_missing_required_module(tmp_path, monkeypatch):
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3)
    with pytest.raises(GUARD.CampaignError, match='required guard'):
        GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=['test_ocor_dev_0099'])


def test_aggregate_rejects_missing_coverage_data(tmp_path, monkeypatch):
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3)
    (parts_dir / 'ocor-full-part-1-sha/part-1/runtime_coverage.data').unlink()
    with pytest.raises(GUARD.CampaignError, match='coverage'):
        GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=[])


def test_aggregate_flags_rebalancing_above_30_minutes(tmp_path, monkeypatch):
    parts_dir, output = stub_aggregation(tmp_path, monkeypatch)
    write_parts(parts_dir, NODEIDS, 3, mutate=lambda i, e, m, r: (e, m, {**r, 'duration_seconds': 1900.0} if i == 1 else r, None))
    assert GUARD.aggregate(parts_dir, tmp_path, 3, output, required_modules=[])['rebalance_required'] is True


def test_part_runs_only_its_verified_selection(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=10)
    monkeypatch.setattr(sys, 'argv', ['campaign.py', '--execute', '--output-dir', str(output), '--shard-index', '2', '--shard-count', '3'])
    selected = GUARD.partition(NODEIDS, 3)[1]
    calls = []
    def collect(directory, selection):
        calls.append(list(selection))
        return list(NODEIDS) if selection == ['tests/'] else list(selection)
    monkeypatch.setattr(GUARD, 'collect_nodeids', collect)
    launched = []
    def launch(command, *, stdout, **kwargs):
        launched.append(command)
        assert kwargs['env'] == GUARD.pytest_environment(Path(kwargs['cwd']))
        stdout.write('ok\n')
        (Path(stdout.name).parent / 'runtime_junit_post_approval.xml').write_text(junit_xml(selected))
        (Path(kwargs['cwd']) / '.coverage').write_text('data')
        class Process:
            pid = 99999
            returncode = 0
            def poll(self):
                return 0
        return Process()
    monkeypatch.setattr(GUARD.subprocess, 'Popen', launch)
    (tmp_path / 'ocor-runtime').mkdir()
    assert GUARD.main() == 0
    assert calls == [['tests/'], selected]
    assert launched[0][-len(selected):] == selected and 'tests/' not in launched[0]
    meta = json.loads((output / 'partition.json').read_text())
    import hashlib
    assert meta['weights_sha256'] == hashlib.sha256(GUARD.WEIGHTS_PATH.read_bytes()).hexdigest()
    assert meta['shard_index'] == 2 and meta['selected'] == selected
    result = json.loads((output / 'campaign_result.json').read_text())
    assert result['status'] == 'PASS' and result['shard_index'] == 2 and result['counts']['tests'] == len(selected)
    assert (output / 'runtime_coverage.data').read_text() == 'data'


def test_part_whose_selection_collects_differently_fails_before_execution(tmp_path, monkeypatch):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=10)
    monkeypatch.setattr(sys, 'argv', ['campaign.py', '--execute', '--output-dir', str(output), '--shard-index', '1', '--shard-count', '3'])
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda directory, selection: list(NODEIDS) if selection == ['tests/'] else list(selection)[1:])
    monkeypatch.setattr(GUARD.subprocess, 'Popen', lambda *a, **k: pytest.fail('a divergent selection must never execute'))
    (tmp_path / 'ocor-runtime').mkdir()
    assert GUARD.main() == 1
    assert 'selection' in json.loads((output / 'campaign_result.json').read_text())['error']


def _argv_probe(tmp_path, monkeypatch):
    """A pytest module that records the argv it actually receives and exits."""
    import os
    probe = tmp_path / 'probe'
    probe.mkdir(parents=True)
    observed = tmp_path / 'observed.json'
    marker = tmp_path / 'pytest-ran'
    (probe / 'pytest.py').write_text(
        'import json, os\n'
        'from pathlib import Path\n'
        'Path(os.environ["ARGV_OBSERVED"]).write_text(json.dumps(__import__("sys").argv), encoding="utf-8")\n'
        'Path(os.environ["ARGV_PYTEST_MARKER"]).write_text("ran", encoding="utf-8")\n'
        'if "--collect-only" in __import__("sys").argv:\n'
        '    for item in __import__("sys").argv:\n'
        '        if "::" in item:\n'
        '            print(item)\n',
        encoding='utf-8')
    monkeypatch.setenv('ARGV_OBSERVED', str(observed))
    monkeypatch.setenv('ARGV_PYTEST_MARKER', str(marker))
    inherited = os.environ.get('PYTHONPATH')
    monkeypatch.setenv('PYTHONPATH', os.pathsep.join([str(probe)] + ([inherited] if inherited else [])))
    return observed, marker


def _selection_past_arg_max(tmp_path, env, suite, marker):
    """A node-id list whose direct pytest and collection commands execve rejects with E2BIG."""
    import errno
    import subprocess
    output = tmp_path / 'probe-output'
    output.mkdir()
    count = 1024
    while count <= 400000:
        selection = [f'tests/tasks/test_overflow.py::test_{index:06d}_{"n" * 8192}' for index in range(count)]
        commands = [
            [sys.executable, '-m', 'pytest', '-v', '--cov=src', '--cov-report=term-missing',
             f'--cov-report=json:{output / "runtime_coverage_post_approval.json"}',
             f'--junitxml={output / "runtime_junit_post_approval.xml"}', *selection],
            [sys.executable, '-m', 'pytest', '--collect-only', '-q', '-p', 'no:cacheprovider', *selection],
        ]
        rejected = True
        for command in commands:
            try:
                subprocess.run(command, cwd=suite, env=env, capture_output=True, text=True, timeout=180, check=False)
            except OSError as exc:
                if exc.errno != errno.E2BIG:
                    raise
            else:
                rejected = False
                assert marker.read_text(encoding='utf-8') == 'ran'
                marker.unlink()
        if rejected:
            return selection
        count *= 2
    raise AssertionError('selection still fits in ARG_MAX')


def _direct_pytest_command(output, selection, raw=None):
    return [sys.executable, '-m', 'pytest', '-v', '--cov=src', '--cov-report=term-missing',
            f'--cov-report=json:{output / "runtime_coverage_post_approval.json"}',
            f'--junitxml={(raw or output) / "runtime_junit_post_approval.xml"}', *selection]


def test_selection_past_arg_max_is_collected_and_executed_with_the_same_identifiers(tmp_path, monkeypatch):
    """A part selection that fits keeps the direct command. One past ARG_MAX is collected and
    executed with the same identifiers through a short process command."""
    import json
    import subprocess
    real_popen = subprocess.Popen
    root = Path(__file__).resolve().parents[2]
    lane = root / 'scripts/run_local_lane_campaign.py'
    # The seal commit keeps the lane argv fix. This alignment does not rewrite that file.
    recorded = subprocess.check_output(['git', '-C', str(root), 'show', '7b0b90ee79bdae51b22365faca2a54159502a44f:scripts/run_local_lane_campaign.py'])
    assert lane.read_bytes() == recorded

    output, _json = stub_completed_campaign(tmp_path, monkeypatch, seconds=10)
    monkeypatch.setattr(sys, 'argv', ['campaign.py', '--execute', '--output-dir', str(output), '--shard-index', '2', '--shard-count', '3'])
    selected = GUARD.partition(NODEIDS, 3)[1]
    calls = []

    def collect(directory, selection):
        calls.append(list(selection))
        return list(NODEIDS) if selection == ['tests/'] else list(selection)

    monkeypatch.setattr(GUARD, 'collect_nodeids', collect)
    raw_dirs = []
    launched = []

    def launch(command, *, stdout, **kwargs):
        raw_dirs.append(Path(stdout.name).parent)
        launched.append(command)
        assert kwargs['env'] == GUARD.pytest_environment(Path(kwargs['cwd']))
        stdout.write('ok\n')
        (Path(stdout.name).parent / 'runtime_junit_post_approval.xml').write_text(junit_xml(selected))
        (Path(kwargs['cwd']) / '.coverage').write_text('data')

        class Process:
            pid = 99999
            returncode = 0

            def poll(self):
                return 0

        return Process()

    monkeypatch.setattr(GUARD.subprocess, 'Popen', launch)
    suite = tmp_path / 'ocor-runtime'
    suite.mkdir()
    assert GUARD.main() == 0
    assert calls == [['tests/'], selected]
    assert launched[0] == _direct_pytest_command(output, selected, raw_dirs[0])
    assert launched[0][1] == '-m'

    monkeypatch.setattr(GUARD.subprocess, 'Popen', real_popen)
    observed, marker = _argv_probe(tmp_path / 'argv', monkeypatch)
    long_output = tmp_path / 'long-run'
    suite_env = GUARD.pytest_environment(suite)
    huge = _selection_past_arg_max(tmp_path / 'argv', suite_env, suite, marker)
    collected = [HELM, 'tests/tasks/test_anchor_a.py::test_one', 'tests/tasks/test_anchor_b.py::test_one', *huge]
    parts = GUARD.partition(collected, 3)
    shard = next(index for index, part in enumerate(parts, start=1) if any(node.startswith('tests/tasks/test_overflow.py::') for node in part))
    chosen = parts[shard - 1]
    assert any(node.startswith('tests/tasks/test_overflow.py::') for node in chosen)
    collect_command = [sys.executable, '-m', 'pytest', '--collect-only', '-q', '-p', 'no:cacheprovider', *chosen]
    assert GUARD.command_vector_fits(_direct_pytest_command(long_output, chosen), suite_env) is False
    assert GUARD.command_vector_fits(collect_command, suite_env) is False
    monkeypatch.setattr(sys, 'argv', ['campaign.py', '--execute', '--output-dir', str(long_output), '--shard-index', str(shard), '--shard-count', '3'])
    calls.clear()
    launched.clear()

    def collect_initial(directory, selection):
        calls.append(list(selection))
        if selection == ['tests/']:
            return list(collected)
        raise OSError(7, 'Argument list too long')

    monkeypatch.setattr(GUARD, 'collect_nodeids', collect_initial)

    def launch_long(command, **kwargs):
        stdout = kwargs.get('stdout')
        if not hasattr(stdout, 'write'):
            return real_popen(command, **kwargs)
        raw_dirs.append(Path(stdout.name).parent)
        launched.append(list(command))
        stdout.write('ok\n')
        (Path(stdout.name).parent / 'runtime_junit_post_approval.xml').write_text(junit_xml(chosen))
        (Path(kwargs['cwd']) / '.coverage').write_text('data')

        class Process:
            pid = 99999
            returncode = 0

            def poll(self):
                return 0

        return Process()

    monkeypatch.setattr(GUARD.subprocess, 'Popen', launch_long)
    clock = {'n': 0}

    def monotonic():
        clock['n'] += 1
        return 0 if clock['n'] == 1 else 10

    monkeypatch.setattr(GUARD.time, 'monotonic', monotonic)
    assert GUARD.main() == 0, (long_output / 'campaign_result.json').read_text() if (long_output / 'campaign_result.json').exists() else 'no result'
    assert calls == [['tests/']]
    command = launched[0]
    assert command[0] == sys.executable and command[1] == '-c'
    assert len(command) == 5
    assert all('test_overflow' not in item for item in command)
    spec = json.loads(Path(command[3]).read_text(encoding='utf-8'))
    assert spec['selection'] == chosen
    marker.unlink(missing_ok=True)
    observed.unlink(missing_ok=True)
    monkeypatch.setattr(GUARD.subprocess, 'Popen', real_popen)
    completed = subprocess.run(command, cwd=suite, env=GUARD.pytest_environment(suite), capture_output=True, text=True, timeout=180, check=False)
    assert completed.returncode == 0, completed.stderr
    direct = _direct_pytest_command(long_output, chosen, raw_dirs[1])
    # ``python -m pytest`` consumes ``-m`` and ``pytest``. The overflow launcher
    # must hand pytest that same tail. Leaving ``-m`` in sys.argv is a marker
    # expression and deselects the part.
    observed_argv = json.loads(observed.read_text(encoding='utf-8'))
    assert observed_argv == ['pytest', *direct[3:]]
    assert '-m' not in observed_argv
    assert marker.read_text(encoding='utf-8') == 'ran'


def test_known_node_disappearance_cannot_qualify_without_removal_proof(monkeypatch):
    history = {"node:containerd": {"restarts": 0, "active": "active", "pid": 111}}
    def reject(node):
        raise GUARD.kind_observer.TeardownObservationError("no removal proof")
    monkeypatch.setattr(GUARD.kind_observer, "confirm_missing_node", reject)
    with pytest.raises(GUARD.kind_observer.TeardownObservationError, match="proof"):
        GUARD.check_kubernetes_runtimes(history, {})
    assert "node:containerd" in history


# REM-0019 cycle 3, VF-001 of OCOR-DEV-REM-0019-712fc2b79977-2: the verifier ran the
# campaign from a worktree whose .ocor/tools/bin/kind is a symlink to the official
# binary. The 0049 fixture launched `kind delete` through that link, so argv[0] never
# equalled the resolved KIND_BINARY and the v2 sampler saw no remover. Real kind
# binary, real /proc, real sampler and the real 0049 tool() lookup; kind is held alive
# by a fake `docker` on its own PATH only, so no Docker object is touched.
KIND_TAIL = ['delete', 'cluster', '--name', 'ocor-poc']
LEADER = '''import json, subprocess, sys
argv, path, new_session = json.loads(sys.argv[1])
subprocess.run(argv, env={"PATH": path}, capture_output=True, start_new_session=new_session)
'''


def official_kind():
    binary = GUARD.qualification_kind_binary(Path(__file__).resolve().parents[2])
    if not binary.is_file():
        pytest.fail('official kind binary unavailable (DEC-211 provisioning required); not a skip')
    return binary


def verifier_layout(tmp_path, target):
    """The verifier worktree: no checkout tools, only a symlinked .ocor/tools/bin/kind."""
    worktree = tmp_path / 'wt'
    tools = worktree / '.ocor/tools/bin'
    tools.mkdir(parents=True)
    (tools / 'kind').symlink_to(target)
    return worktree


def fixture_kind(monkeypatch, worktree):
    """argv[0] exactly as test_ocor_dev_0049.tool('kind') returns it for this worktree."""
    path = Path(__file__).resolve().parents[2] / 'ocor-runtime/tests/tasks/test_ocor_dev_0049.py'
    spec = importlib.util.spec_from_file_location('ocor_rem0019_fixture_0049', path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, 'ROOT', worktree)
    return module.tool('kind')


def observe_remover(tmp_path, kind_binary, argv, *, path='', new_session=False):
    """Run a pytest-like session leader that launches argv; return sampler rows and liveness."""
    import json
    import os
    import subprocess
    import time
    fakebin = tmp_path / 'fakebin'
    fakebin.mkdir(exist_ok=True)
    (fakebin / 'docker').write_text('#!/bin/sh\nsleep 2\nexit 1\n')
    (fakebin / 'docker').chmod(0o755)
    observer = GUARD.kind_observer
    leader = subprocess.Popen([sys.executable, '-I', '-c', LEADER,
                               json.dumps([argv, ':'.join(filter(None, [path, str(fakebin), '/usr/bin:/bin'])),
                                           new_session])], start_new_session=True)
    thread = observer.start_sampler(leader.pid, kind_binary)
    alive = 0
    try:
        while leader.poll() is None:
            for entry in Path('/proc').iterdir():
                try:
                    if (entry.name.isdecimal() and int(entry.name) != leader.pid
                            and (entry / 'cmdline').read_bytes().split(b'\0')[1:4] == [b'delete', b'cluster', b'--name']):
                        alive += 1
                except (OSError, IndexError):
                    continue
            time.sleep(observer.SAMPLE_SECONDS)
    finally:
        observer.stop_sampler(thread)
        if leader.poll() is None:
            os.killpg(leader.pid, 9)
    # The remover really lived for many sampling periods: a rejection is never a missed sample.
    assert alive >= 5, alive
    return [dict(row) for row in observer.REMOVER_OBSERVATIONS], leader.pid


def test_remover_launched_through_verifier_symlink_is_observed_in_the_pytest_group(tmp_path, monkeypatch):
    official = official_kind()
    worktree = verifier_layout(tmp_path, official)
    kind_binary = GUARD.qualification_kind_binary(worktree)
    assert kind_binary == official
    rows, leader = observe_remover(tmp_path, kind_binary, [fixture_kind(monkeypatch, worktree), *KIND_TAIL])
    assert len(rows) == 1, rows
    assert rows[0]['pgid'] == leader and rows[0]['command'][1:] == KIND_TAIL
    assert Path(rows[0]['command'][0]).resolve() == kind_binary


def test_remover_launched_through_the_checkout_binary_is_observed_in_the_pytest_group(tmp_path):
    """Control: the local layout (argv[0] is the real file) is observed by the same instrument."""
    official = official_kind()
    rows, leader = observe_remover(tmp_path, official, [str(official), *KIND_TAIL])
    assert len(rows) == 1, rows
    assert rows[0]['pgid'] == leader and rows[0]['command'] == [str(official), *KIND_TAIL]


def test_symlink_to_a_different_binary_is_never_the_owned_remover(tmp_path, monkeypatch):
    import shutil
    official = official_kind()
    foreign = tmp_path / 'foreign' / 'kind'
    foreign.parent.mkdir()
    shutil.copy2(official, foreign)
    worktree = verifier_layout(tmp_path, foreign)
    rows, _ = observe_remover(tmp_path, official, [fixture_kind(monkeypatch, worktree), *KIND_TAIL])
    assert rows == []


def test_relative_argv0_is_never_the_owned_remover(tmp_path):
    official = official_kind()
    rows, _ = observe_remover(tmp_path, official, ['kind', *KIND_TAIL], path=str(official.parent))
    assert rows == []


def test_remover_of_a_different_cluster_is_never_the_owned_remover(tmp_path, monkeypatch):
    official = official_kind()
    worktree = verifier_layout(tmp_path, official)
    argv = [fixture_kind(monkeypatch, worktree), *KIND_TAIL[:-1], 'foreign']
    rows, _ = observe_remover(tmp_path, official, argv)
    assert rows == []


def test_remover_outside_the_pytest_process_group_is_never_the_owned_remover(tmp_path, monkeypatch):
    official = official_kind()
    worktree = verifier_layout(tmp_path, official)
    rows, _ = observe_remover(tmp_path, official, [fixture_kind(monkeypatch, worktree), *KIND_TAIL],
                              new_session=True)
    assert rows == []


# Non-weakening proofs for the cycle 3 observer change (PO, 2026-10-20, variant B).
CYCLE3_BASE = '712fc2b799774281321c04209bfb6910b91f0941'
OBSERVER = 'scripts/observe_kind_teardown.py'


def observer_at_base(tmp_path):
    import subprocess
    root = Path(__file__).resolve().parents[2]
    source = tmp_path / 'observe_kind_teardown_base.py'
    source.write_text(subprocess.check_output(['git', '-C', str(root), 'show', f'{CYCLE3_BASE}:{OBSERVER}'], text=True))
    spec = importlib.util.spec_from_file_location('ocor_observer_cycle3_base', source)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_new_remover_predicate_accepts_a_superset_only_by_absolute_alias_of_the_same_binary(tmp_path, monkeypatch):
    import itertools
    import os
    old, new = observer_at_base(tmp_path), GUARD.kind_observer
    kind = tmp_path / 'bin/kind'
    foreign = tmp_path / 'other/kind'
    for binary in (kind, foreign):
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_text('binary')
    alias = tmp_path / 'wt/.ocor/tools/bin/kind'
    alias.parent.mkdir(parents=True)
    alias.symlink_to(kind)
    foreign_alias = tmp_path / 'wt/foreign-kind'
    foreign_alias.symlink_to(foreign)
    kind_binary = kind.resolve()
    # Relative names would resolve to the official file from this cwd: they must still be refused.
    monkeypatch.chdir(tmp_path)
    argv0s = [str(kind), str(alias), str(tmp_path / 'bin/../bin/kind'), str(foreign), str(foreign_alias),
              str(tmp_path / 'missing/kind'), 'kind', 'bin/kind', './kind', '']
    tails = [KIND_TAIL, KIND_TAIL[:-1], [*KIND_TAIL, '--verbosity', '1'], [*KIND_TAIL[:-1], 'foreign'],
             ['delete', 'cluster', '--name=ocor-poc'], ['create', 'cluster', '--name', 'ocor-poc'], []]
    exes = {'official': kind, 'alias': alias, 'foreign': foreign}
    proc = tmp_path / 'proc'
    differences, compared = [], 0
    for (exe_name, exe), argv0, tail, pgid in itertools.product(exes.items(), argv0s, tails, (43, 44)):
        pid_dir = proc / '42'
        if pid_dir.exists():
            for child in pid_dir.iterdir():
                child.unlink()
        pid_dir.mkdir(parents=True, exist_ok=True)
        (pid_dir / 'exe').symlink_to(exe)
        (pid_dir / 'stat').write_text('42 (kind) ' + ' '.join(['S'] + ['0'] * 18 + ['123']))
        (pid_dir / 'cmdline').write_bytes(('\0'.join([argv0, *tail]) + '\0').encode())
        verdicts = []
        for module in (old, new):
            monkeypatch.setattr(module, 'PROC', proc)
            monkeypatch.setattr(module, 'KIND_BINARY', kind_binary)
            monkeypatch.setattr(module, 'PYTEST_PGID', 43)
            monkeypatch.setattr(os, 'getpgid', lambda pid, pgid=pgid: pgid)
            verdicts.append(module.owned_remover() is not None)
        compared += 1
        assert not (verdicts[0] and not verdicts[1]), ('accepted before, rejected now', exe_name, argv0, tail, pgid)
        if verdicts[1] and not verdicts[0]:
            differences.append((exe_name, argv0, tuple(tail), pgid))
    assert compared == 3 * len(argv0s) * len(tails) * 2
    # The only admitted difference: same pgid, exact tail, exe of the official file and an
    # absolute argv[0] other than the literal resolved path whose realpath is that file.
    assert differences and all(
        pgid == 43 and list(tail) == KIND_TAIL and Path(exes[exe_name]).resolve() == kind_binary
        and os.path.isabs(argv0) and argv0 != str(kind_binary) and Path(os.path.realpath(argv0)) == kind_binary
        for exe_name, argv0, tail, pgid in differences), differences
    assert {argv0 for _, argv0, _, _ in differences} == {str(alias), str(tmp_path / 'bin/../bin/kind')} - {str(kind_binary)}


def test_observer_change_is_limited_to_the_argv_comparison_after_the_unchanged_exe_check():
    import difflib
    import subprocess
    root = Path(__file__).resolve().parents[2]
    before = subprocess.check_output(['git', '-C', str(root), 'show', f'{CYCLE3_BASE}:{OBSERVER}'], text=True).splitlines()
    after = (root / OBSERVER).read_text().splitlines()
    removed = [line[1:] for line in difflib.unified_diff(before, after, lineterm='', n=0)
               if line.startswith('-') and not line.startswith('---')]
    added = [line[1:] for line in difflib.unified_diff(before, after, lineterm='', n=0)
             if line.startswith('+') and not line.startswith('+++')]
    assert removed == ["            if args != [str(KIND_BINARY), 'delete', 'cluster', '--name', 'ocor-poc']:"]
    assert added == [
        "            # Identity is /proc/<pid>/exe above; argv[0] is caller-chosen. Accept only an",
        "            # absolute alias of the same file (verifier symlink), never a relative name.",
        "            if (args[1:] != ['delete', 'cluster', '--name', 'ocor-poc'] or not os.path.isabs(args[0])",
        "                    or Path(os.path.realpath(args[0])) != KIND_BINARY):",
    ]
    exe_check = ("            if os.getpgid(pid) != PYTEST_PGID or (folder / 'exe').resolve(strict=True) != KIND_BINARY:")
    assert before.count(exe_check) == after.count(exe_check) == 1
    assert after.index(exe_check) < after.index(added[2])
    assert before[:before.index(exe_check) + 1] == after[:after.index(exe_check) + 1]


def test_kind_binary_compared_by_the_sampler_is_always_a_resolved_path(tmp_path):
    import os
    official = official_kind()
    assert official == Path(os.path.realpath(official))
    worktree = verifier_layout(tmp_path, official)
    assert GUARD.qualification_kind_binary(worktree) == Path(os.path.realpath(official))
    thread = GUARD.kind_observer.start_sampler(os.getpid(), worktree / '.ocor/tools/bin/kind')
    try:
        assert GUARD.kind_observer.KIND_BINARY == Path(os.path.realpath(official))
    finally:
        GUARD.kind_observer.stop_sampler(thread)


# REM-0073. Exercise the same archive boundary as the initial Actions import.
def timing_xml(rows):
    import xml.etree.ElementTree as ET

    suite = ET.Element('testsuite', name='pytest', tests=str(len(rows)), time='2.0',
                       errors='0', failures='0', skipped='0')
    for name, seconds in rows:
        ET.SubElement(suite, 'testcase', classname='tests.example', name=name, time=seconds)
    return ET.tostring(suite)


def measured_sources(tmp_path, defect=None):
    import hashlib
    import json
    import zipfile
    import xml.etree.ElementTree as ET

    metadata, archives = [], []
    for index, group in enumerate(('rccad-full', 'activation-full', 'validation-closure', 'conditional-0049'), 1):
        issue = defect if index == 4 else None
        rows = [('test_a[p]', '0.001'), ('test_a[q]', '0.003'), ('test_b', str(index))]
        if issue == 'duplicate':
            rows[1] = rows[0]
        if issue == 'different':
            rows[1] = ('test_other', '1')
        if issue in ('NaN', 'Infinity', '-1', '1e9999', '', '0.0000000001'):
            rows[0] = (rows[0][0], issue)
        xml = ET.Element('testsuites')
        parts = []
        for n in range(1, 12):
            values = rows if n == 1 else [(f'test_c[{n}]', '0')]
            suite = ET.fromstring(timing_xml(values))
            suite.set('name', f'pytest-part-{n}')
            if issue == 'spurious-suite-child':
                ET.SubElement(suite, 'testcas')
            if issue == 'totals':
                suite.set('tests', '12')
            if issue in ('skipped', 'failure', 'error'):
                ET.SubElement(suite[0], issue)
            xml.append(suite)
            parts.append(dict(shard_index=n, tests=len(values), duration_seconds=10.0, selected_sha256='e'*64))
        result = dict(status='FAIL' if issue == 'failed' else 'PASS', mode='AGGREGATE',
                      collected_sha256=('0' if issue == 'collection' else 'a')*64,
                      partition_sha256=('0' if issue == 'partition' else 'b')*64,
                      counts=dict(tests=13, skipped=0, failures=0, errors=0),
                      union=dict(collected=13, executed=13, missing=[], unexpected=[], duplicated=[]),
                      parts=parts, shard_count=11, longest_part_seconds=10.0)
        if issue == 'union':
            result['union']['missing'].append('missing')
        if issue == 'duration':
            parts[0]['duration_seconds'] = -1
        if issue == 'malformed-parts':
            result['parts'] = 'abcdefghijk'
        if issue == 'boolean':
            result['counts']['errors'] = False
        path = tmp_path / f'{index}.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('suite/campaign_result.json', json.dumps(result))
            if issue != 'missing-xml':
                archive.writestr('suite/runtime_junit_post_approval.xml',
                                 b'<' if issue == 'xml' else ET.tostring(xml))
        archives.append(path)
        if issue == 'group':
            group = 'rccad-full'
        run = dict(repository_id=1351356740, head_repository_id=1351356740,
                   head_sha=('f' if issue == 'head' else 'a')*40, id=index+10)
        entry = dict(id=index, name=f'ocor-{group}-'+'d'*40, workflow_run=run,
                     digest='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest())
        if issue == 'hash':
            entry['digest'] = 'sha256:'+'1'*64
        if issue == 'provenance':
            del entry['workflow_run']
        if issue == 'float-repository':
            run['repository_id'] = float(run['repository_id'])
        if issue == 'repository':
            run['head_repository_id'] = 1
        meta = tmp_path / f'{index+10}.json'
        meta.write_text('{"artifacts":[],"artifacts":[]}' if issue == 'json' else json.dumps({'artifacts':[entry]}))
        metadata.append(meta)
    return metadata, archives


def test_campaign_weights_generator_permutation_and_median(tmp_path):
    import generate_campaign_weights as weights
    import itertools
    import json
    import hashlib

    metadata, archives = measured_sources(tmp_path)
    raw, deposits = weights.generate(metadata, archives)
    for order in itertools.permutations(archives):
        assert weights.generate(metadata[::-1], order) == (raw, deposits)
    data = json.loads(raw)
    assert data['unmeasured_seconds'] == 1.0 and data['head'] == 'a'*40
    assert len(deposits) == len(data['groups']) == 4
    for group in data['groups'].values():
        projection = deposits[group['projection_sha256']]
        assert hashlib.sha256(projection).hexdigest() == group['projection_sha256']
        assert b'[p]' not in projection and b'[p]' not in raw
        assert json.loads(projection)['functions']['tests.example::test_a']['sum_ns'] == 4000000
    assert data['functions']['tests.example::test_a'] == dict(count=8, mean=0.002, maximum=0.003)
    assert data['functions']['tests.example::test_b'] == dict(count=4, mean=2.5, maximum=4)
    local = tmp_path / 'local.xml'
    local.write_bytes(timing_xml([('test_a','0.001'), ('test_b','0.625'), ('test_new','2')]))
    calibrated = json.loads(weights.generate(metadata, archives, local)[0])
    assert calibrated['local']['scale'] == 3
    assert calibrated['local']['junit_sha256'] == hashlib.sha256(local.read_bytes()).hexdigest()
    added = calibrated['functions'].pop('tests.example::test_new')
    assert added == dict(count=1, mean=6, maximum=6)
    assert calibrated['functions'] == data['functions']


@pytest.mark.parametrize('defect', (
    'missing', 'missing-xml', 'xml', 'json', 'duplicate', 'different', 'NaN', 'Infinity',
    '-1', '1e9999', '', '0.0000000001', 'totals', 'skipped', 'failure', 'error', 'failed',
    'collection', 'partition', 'union', 'duration', 'boolean', 'group', 'head', 'hash',
    'provenance', 'repository', 'no-overlap', 'zero-local', 'size',
    'float-repository', 'spurious-suite-child', 'malformed-parts',
))
def test_campaign_weights_generator_rejects_bad_source(tmp_path, defect, monkeypatch):
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path, defect)
    local = None
    if defect == 'missing':
        archives.pop()
    if defect == 'size':
        monkeypatch.setattr(weights, 'MAX_DEPOSIT', 1)
    if defect in ('no-overlap', 'zero-local'):
        local = tmp_path / 'local.xml'
        local.write_bytes(timing_xml([('test_new', '2')] if defect == 'no-overlap' else [('test_a','0')]))
    with pytest.raises(ValueError):
        weights.generate(metadata, archives, local)


def _weight_fixture(tmp_path, monkeypatch, change=None):
    import json
    path = tmp_path / 'weights.json'
    profile = json.loads((Path(GUARD.__file__).parent / 'campaign_test_weights.json').read_bytes())
    profile['functions'] = {'a::test_a': {'count': 4, 'mean': 0.02, 'maximum': 0.08},
                            'b::test_b': {'count': 4, 'mean': 2, 'maximum': 4}}
    if change:
        change(profile)
    path.write_text(json.dumps(profile))
    monkeypatch.setattr(GUARD, 'WEIGHTS_PATH', path, raising=False)
    return path


@pytest.mark.parametrize('entry', ['partition', 'budget', 'aggregate'])
@pytest.mark.parametrize('defect', ['missing', 'json', 'utf8', 'duplicate', 'negative', 'nan', 'inf',
                                    'boolean', 'count', 'maximum', 'provenance', 'version', 'run',
                                    'source', 'group', 'digest', 'empty', 'default', 'calibration'])
def test_measured_consumers_reject_invalid_profile(tmp_path, monkeypatch, entry, defect):
    import json
    root, output = stub_aggregation(tmp_path, monkeypatch)
    if entry == 'aggregate':
        write_parts(root, NODEIDS, 3)
    path = _weight_fixture(tmp_path, monkeypatch)
    profile = json.loads(path.read_bytes())
    stats = profile['functions']['a::test_a']
    group = profile['groups']['rccad-full']
    if defect == 'missing':
        path.unlink()
    elif defect == 'json':
        path.write_text('[]')
    elif defect == 'utf8':
        path.write_bytes(b'\xff')
    elif defect == 'duplicate':
        path.write_bytes(b'{"head":"x",' + path.read_bytes()[1:])
    else:
        {
            'negative': lambda: stats.update(mean=-1),
            'nan': lambda: stats.update(mean=float('nan')),
            'inf': lambda: stats.update(maximum=float('inf')),
            'boolean': lambda: stats.update(mean=False),
            'count': lambda: stats.update(count=0),
            'maximum': lambda: stats.update(maximum=0),
            'provenance': lambda: profile.pop('groups'),
            'version': lambda: profile.update(generator_version=True),
            'run': lambda: group.update(run_id=1.5),
            'source': lambda: group.update(head='a' * 40),
            'group': lambda: group.update(group='activation-full'),
            'digest': lambda: group.update(junit_sha256=''),
            'empty': lambda: profile.update(functions={}),
            'default': lambda: profile.update(unmeasured_seconds=0),
            'calibration': lambda: profile.update(local={'scale': -1}),
        }[defect]()
        path.write_text(json.dumps(profile))
    with pytest.raises(GUARD.CampaignError, match='weights profile'):
        if entry == 'aggregate':
            GUARD.aggregate(root, tmp_path, 3, output, required_modules=[])
        elif entry == 'partition':
            GUARD.partition(NODEIDS, 3)
        else:
            GUARD.check_partition_budget(NODEIDS, 3)


@pytest.mark.parametrize('entry', ['partition', 'budget', 'aggregate'])
@pytest.mark.parametrize('scenario', ['measured', 'unseen', 'floor', 'helm', 'new_module', 'over_budget'])
def test_measured_consumer_matrix(tmp_path, monkeypatch, entry, scenario):
    import hashlib
    root, output = stub_aggregation(tmp_path, monkeypatch)
    path = _weight_fixture(tmp_path, monkeypatch)
    nodes = [HELM, 'a.py::test_a[x]', 'b.py::test_b', 'c.py::new']
    if scenario in ('new_module', 'over_budget'):
        nodes.extend(f'new.py::test_new[{i}]' for i in range(1152))
    if scenario == 'over_budget':
        nodes.extend(f'other.py::test_other[{i}]' for i in range(950))
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda *args: nodes)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if entry == 'partition':
        parts = GUARD.partition(nodes, 2)
        assert parts == [[HELM], nodes[1:]]
        assert [GUARD.node_weight(n) for n in nodes[:4]] == [1200, 0.1, 2, 1]
        return
    if entry == 'aggregate':
        write_parts(root, nodes, 2)

    def evaluate():
        if entry == 'aggregate':
            return GUARD.aggregate(root, tmp_path, 2, output, required_modules=[])
        return GUARD.check_partition_budget(nodes, 2)

    if scenario == 'over_budget':
        with pytest.raises(GUARD.CampaignError, match='2430.*minimum_parts=3.*unmeasured'):
            evaluate()
    else:
        result = evaluate()
        assert result['weights_sha256'] == digest
        assert result['unmeasured_fraction'] == (len(nodes) - 2) / len(nodes)
        expected = [1200, 3.1 + (1152 if scenario == 'new_module' else 0)]
        if entry == 'aggregate':
            assert result['weights_refresh_required'] is True
            assert [p['predicted_seconds'] for p in result['parts']] == expected
            assert result['union']['executed'] == len(nodes)
        else:
            assert result['predicted_seconds'] == expected


@pytest.mark.parametrize('index', [1, 2, 3])
def test_even_light_parts_refuse_before_selection(tmp_path, monkeypatch, index):
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=10)
    nodes = [HELM] + [f'{m}.py::test_new[{i}]' for m in 'abc' for i in range(1152)]
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda *args: nodes)
    monkeypatch.setattr(GUARD, 'collect_part_selection', lambda *args: pytest.fail('selection started'))
    monkeypatch.setattr(sys, 'argv', ['campaign.py', '--execute', '--output-dir', str(output),
                                      '--shard-index', str(index), '--shard-count', '3'])
    assert GUARD.main() == 1
    error = json.loads((output / 'campaign_result.json').read_bytes())['error']
    assert 'minimum_parts=4' in error and 'unmeasured' in error and '3225.6' in error


def test_only_two_ci_modules_split_by_whole_function():
    for suffix in ('', '_part_2', '_part_3', '_part_20'):
        module = f'tests/tasks/test_ocor_dev_rem_0063{suffix}.py'
        nodes = [f'{module}::T::test_{f}[{i}::[]]' for i in range(4) for f in 'ab']
        assert GUARD.partition_units(nodes) == [nodes]
        if suffix in ('', '_part_2'):
            assert GUARD.partition(nodes, 2) == [nodes[::2], nodes[1::2]]
        else:
            with pytest.raises(GUARD.CampaignError, match='units'):
                GUARD.partition(nodes, 2)


def test_no_minimum_with_unsplittable_module():
    nodes = [HELM] + [f'huge.py::test_new[{i}]' for i in range(1736)]
    with pytest.raises(GUARD.CampaignError, match='minimum_parts=None.*unmeasured.*huge.py'):
        GUARD.check_partition_budget(nodes, 2)


@pytest.mark.parametrize('delta,accepted', [(-0.001, True), (0, True), (0.001, False)])
def test_budget_margin(delta, accepted):
    assert GUARD.within_budget((2430 + delta) / 1.4) is accepted


@pytest.mark.parametrize('duration,unknown,refresh', [(13.99, 0, False), (14, 1, False), (14.01, 1, True), (14, 2, True)])
def test_refresh_signal_thresholds(tmp_path, monkeypatch, duration, unknown, refresh):
    root, output = stub_aggregation(tmp_path, monkeypatch)
    nodes = [f'm{i}.py::t' for i in range(20)]
    _weight_fixture(tmp_path, monkeypatch, lambda p: p.update(functions={
        f'm{i}::t': dict(count=4, maximum=1, mean=1) for i in range(unknown, 20)}))
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda *args: nodes)
    write_parts(root, nodes, 2, mutate=lambda i, e, m, r: (e, m, dict(r, duration_seconds=duration), None))
    result = GUARD.aggregate(root, tmp_path, 2, output, required_modules=[])
    assert result['weights_refresh_required'] is refresh
    assert result['unmeasured_fraction'] == unknown / 20


@pytest.mark.parametrize('defect', ['absent', 'wrong', 'stale', 'nan', 'negative', 'bool'])
def test_aggregate_binds_profile_and_finite_duration(tmp_path, monkeypatch, defect):
    import json
    root, output = stub_aggregation(tmp_path, monkeypatch)
    path = _weight_fixture(tmp_path, monkeypatch)

    def mutate(i, e, m, r):
        if i == 2:
            if defect == 'absent':
                m.pop('weights_sha256', None)
            elif defect == 'wrong':
                m['weights_sha256'] = '0' * 64
            elif defect != 'stale':
                r['duration_seconds'] = {'nan': float('nan'), 'negative': -1, 'bool': True}[defect]
        return e, m, r, None

    write_parts(root, NODEIDS, 3, mutate=mutate)
    if defect == 'stale':
        path.write_text(json.dumps(json.loads(path.read_bytes()), indent=2))
    with pytest.raises(GUARD.CampaignError, match='weights|duration|range'):
        GUARD.aggregate(root, tmp_path, 3, output, required_modules=[])


def test_measured_aggregate_exact_decimal_boundary(tmp_path, monkeypatch):
    nodes = ['a.py::test_a', 'b.py::test_b']
    root, output = stub_aggregation(tmp_path, monkeypatch)
    _weight_fixture(tmp_path, monkeypatch, lambda p: p['functions']['b::test_b'].update(mean=3))
    monkeypatch.setattr(GUARD, 'collect_nodeids', lambda *args: nodes)
    write_parts(root, nodes, 2, mutate=lambda i, e, m, r: (
        e, m, dict(r, duration_seconds=4.2 if i == 1 else 0.14), None))
    result = GUARD.aggregate(root, tmp_path, 2, output, required_modules=[])
    assert result['weights_refresh_required'] is False


@pytest.mark.parametrize('bad', ['duration', 'weight', 'shard', 'overflow'])
def test_measured_invalid_numeric_inputs(tmp_path, monkeypatch, bad):
    root, output = stub_aggregation(tmp_path, monkeypatch)
    _weight_fixture(tmp_path, monkeypatch)
    if bad == 'overflow':
        _weight_fixture(tmp_path, monkeypatch, lambda p: p['functions']['b::test_b'].update(
            mean=1e308, maximum=1e308))
        with pytest.raises(GUARD.CampaignError, match='overflow'):
            GUARD.check_partition_budget([HELM, 'b.py::test_b[0]', 'b.py::test_b[1]'], 2)
        return

    def mutate(i, e, m, r):
        if i == 1:
            if bad == 'weight':
                m['selected_weight_seconds'] = 1.0
            elif bad == 'shard':
                r['shard_index'] = True
            else:
                r['duration_seconds'] = 10 ** 400
        return e, m, r, None

    write_parts(root, NODEIDS, 3, mutate=mutate)
    with pytest.raises(GUARD.CampaignError, match='duration|weight|shard'):
        GUARD.aggregate(root, tmp_path, 3, output, required_modules=[])


def test_measured_isolation_can_raise_the_minimum():
    nodes = [f'tests/tasks/test_ocor_dev_rem_0063_part_{i}.py::t' for i in (4, 5, 7, 8)]
    with pytest.raises(GUARD.CampaignError, match='isolation.*minimum_parts=4'):
        GUARD.check_partition_budget(nodes, 3)
    assert GUARD.check_partition_budget(nodes, 4)['parts'] == [[n] for n in nodes]


def rewrite_weight_archive(meta, archive, member, transform):
    """Keep provenance valid so faults reach the selected decoder."""
    import hashlib
    import json
    import zipfile

    if member is None:
        archive.write_bytes(transform(archive.read_bytes()))
    else:
        with zipfile.ZipFile(archive) as source:
            files = {path: source.read(path) for path in source.namelist()}
        key = 'suite/' + member
        files[key] = transform(files[key])
        with zipfile.ZipFile(archive, 'w') as destination:
            for path, data in files.items():
                destination.writestr(path, data)
    listing = json.loads(meta.read_bytes())
    listing['artifacts'][0]['digest'] = 'sha256:' + hashlib.sha256(archive.read_bytes()).hexdigest()
    meta.write_text(json.dumps(listing), encoding='utf-8')


@pytest.mark.parametrize('prefix', [
    b'', b'\xef\xbb\xbf', b'<?xml version="1.0" encoding="UTF-8"?>',
    b"\xef\xbb\xbf<?xml version='1.0' encoding = 'utf-8'?>",
])
def test_weight_utf8_identity_and_original_digests(tmp_path, prefix):
    import hashlib
    import json
    import zipfile
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path)
    local = tmp_path / 'local.xml'
    local.write_bytes(prefix + timing_xml([('test_a', '1'), ('test_local', '2')]).replace(
        b'test_local', 'test_local_café'.encode()))
    member = 'runtime_junit_post_approval.xml'
    expected = {}
    for meta, archive in zip(metadata, archives, strict=True):
        rewrite_weight_archive(meta, archive, member,
                               lambda raw: prefix + raw.replace(b'test_b', 'test_café'.encode()))
        with zipfile.ZipFile(archive) as source:
            expected[int(archive.stem)] = hashlib.sha256(source.read('suite/' + member)).hexdigest()
    raw, deposits = weights.generate(metadata, archives, local)
    data = json.loads(raw)
    assert data['local']['junit_sha256'] == hashlib.sha256(local.read_bytes()).hexdigest()
    assert {'tests.example::test_café', 'tests.example::test_local_café'} <= data['functions'].keys()
    for group in data['groups'].values():
        assert group['junit_sha256'] == expected[group['artifact_id']]
        assert json.loads(deposits[group['projection_sha256']])['source']['junit_sha256'] == group['junit_sha256']


@pytest.mark.parametrize(('channel', 'fault'), [
    *((channel, fault) for channel in ('local', 'junit') for fault in (
        'latin', 'unknown', 'utf16', 'nul', 'invalid', 'broken', 'double-bom')),
    *((channel, fault) for channel in ('listing', 'result') for fault in (
        'invalid', 'broken', 'recursive')),
    ('archive', 'broken'), ('archive', 'compression'), ('archive', 'deflate'),
])
def test_weight_input_rejection_is_atomic(tmp_path, channel, fault):
    import json
    import subprocess
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path)
    local = tmp_path / 'local.xml'
    local.write_bytes(timing_xml([('test_a', '1')]))

    def corrupt(raw):
        if fault == 'latin':
            return b'<?xml version="1.0" encoding = "ISO-8859-1"?>' + raw
        if fault == 'unknown':
            return b"<?xml version='1.0' encoding='no-such-codec'?>" + raw
        if fault in ('utf16', 'nul'):
            return raw.decode().encode('utf-16' if fault == 'utf16' else 'utf-16-le')
        if fault == 'double-bom':
            return b'\xef\xbb\xbf' * 2 + raw
        if fault == 'invalid':
            return raw + b'\xff'
        if fault == 'recursive':
            return b'[' * 5000 + b']' * 5000
        if fault in ('compression', 'deflate'):
            # Change only the compression method of the first stored member.
            data = bytearray(raw)
            for offset in (8, raw.index(b'PK\x01\x02') + 10):
                data[offset] = 99 if fault == 'compression' else 8
            return bytes(data)
        assert fault == 'broken'
        return raw[:1]

    if channel in ('local', 'listing'):
        path = local if channel == 'local' else metadata[-1]
        path.write_bytes(corrupt(path.read_bytes()))
    else:
        member = {'result': 'campaign_result.json', 'junit': 'runtime_junit_post_approval.xml',
                  'archive': None}[channel]
        rewrite_weight_archive(metadata[-1], archives[-1], member, corrupt)

    # Exercise --execute only in a disposable tree, including the output paths.
    script = tmp_path / 'scripts/generate_campaign_weights.py'
    script.parent.mkdir()
    script.write_bytes(Path(weights.__file__).read_bytes())
    target = script.with_name('campaign_test_weights.json')
    target.write_bytes(b'original')
    before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    result = subprocess.run([sys.executable, script, '--metadata', *metadata, '--archives',
                             *archives, '--local-junit', local, '--execute'],
                            capture_output=True, timeout=15, check=False)
    assert result.returncode == 1
    assert result.stderr == b''
    assert json.loads(result.stdout)['status'] == 'FAIL'
    assert {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before
    with pytest.raises(ValueError):
        weights.generate(metadata, archives, local)


# REM-0073-SUPERVISOR-INPUTS. Use the actual CLI and readers. Only collection
# and coverage are fixtures, as in the original shard transfer tests.
def supervisor_parts(tmp_path, monkeypatch):
    parts, output = stub_aggregation(tmp_path, monkeypatch)
    selections = write_parts(parts, NODEIDS, 3)
    files = sorted(parts.rglob('runtime_junit_post_approval.xml'))
    monkeypatch.setattr(sys, 'argv', ['campaign', '--execute', '--aggregate', str(parts),
                                     '--shard-count', '3', '--output-dir', str(output)])
    return files, selections, output


def supervisor_failure(output, capsys):
    import json
    assert GUARD.main() == 1
    result = json.loads((output / 'campaign_result.json').read_bytes())
    assert result['status'] == 'FAIL' and result['mode'] == 'AGGREGATE' and result['error']
    assert json.loads(capsys.readouterr().out)['status'] == 'FAIL'
    assert not (output / 'runtime_junit_post_approval.xml').exists()
    assert not (output / 'runtime_coverage_post_approval.json').exists()
    return result['error']


@pytest.mark.parametrize('order', [(0, 1, 2), (0, 2, 1), (1, 0, 2),
                                   (1, 2, 0), (2, 0, 1), (2, 1, 0)])
def test_supervisor_per_part_identities(tmp_path, monkeypatch, capsys, order):
    import json
    import xml.etree.ElementTree as ET
    files, selections, output = supervisor_parts(tmp_path, monkeypatch)
    payloads = [f.read_bytes() for f in files]
    for path, index in zip(files, order, strict=True):
        path.write_bytes(payloads[index])

    def identity(node):
        path, *classes, name = node.split('::')
        return ('.'.join([path.removesuffix('.py').replace('/', '.'), *classes]), name)

    expected = [sorted(map(identity, group)) for group in selections]
    assert expected[0] == [identity(HELM)]
    assert sorted(item for group in expected for item in group) == sorted(map(identity, NODEIDS))
    if [expected[i] for i in order] != expected:
        assert 'part' in supervisor_failure(output, capsys)
        return
    assert GUARD.main() == 0
    suites = list(ET.parse(output / files[0].name).getroot())
    actual = [sorted((c.attrib['classname'], c.attrib['name']) for c in suite) for suite in suites]
    assert actual == expected
    result = json.loads((output / 'campaign_result.json').read_bytes())
    assert [int(s.attrib['tests']) for s in suites] == [len(group) for group in expected]
    assert [p['tests'] for p in result['parts']] == [len(group) for group in expected]
    assert result['counts'] == dict(tests=len(NODEIDS), failures=0, errors=0, skipped=0)


@pytest.mark.parametrize('bom', [b'', b'\xef\xbb\xbf'])
def test_supervisor_single_snapshot(tmp_path, monkeypatch, bom):
    import xml.etree.ElementTree as ET
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    for path in files:
        path.write_bytes(bom + b'<?xml version="1.0" encoding="UTF-8"?>' +
                         path.read_bytes().replace(b'name="pytest"', 'name="città"'.encode()))
    # Alter the backing file just after acquisition. A second parse would
    # either fail or merge a different suite from the one just checked.
    read = Path.read_bytes
    acquired = []
    def acquire(path):
        data = read(path)
        if path in files:
            acquired.append(path)
            path.write_bytes(b'<broken')
        return data
    monkeypatch.setattr(Path, 'read_bytes', acquire)
    assert GUARD.main() == 0
    assert acquired == files
    assert [s.get('name') for s in ET.parse(output / files[0].name).getroot()] == [
        f'città-part-{i}' for i in range(1, 4)]


@pytest.mark.parametrize('fault', [
    'utf16', 'nul', 'latin1', 'unknown', 'double-bom', 'invalid', 'broken',
    'negative', 'total', 'wrapper', 'suite-time', 'case-time', 'missing-time',
    'missing-tests', 'missing-errors', 'missing-skipped', 'missing-failures',
    'error', 'failure', 'skipped', 'hidden', 'duplicate', 'extra-suite', 'blank',
])
def test_supervisor_invalid_shard_xml(tmp_path, monkeypatch, capsys, fault):
    import xml.etree.ElementTree as ET
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    path = files[0]
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    suite = root[0]
    case = suite[0]
    if fault in ('utf16', 'nul'):
        raw = raw.decode().encode('utf-16' if fault == 'utf16' else 'utf-16le')
    elif fault in ('latin1', 'unknown'):
        codec = 'iso-8859-1' if fault == 'latin1' else 'no-such-codec'
        raw = f'<?xml version="1.0" encoding="{codec}"?>'.encode() + raw
    elif fault == 'double-bom':
        raw = b'\xef\xbb\xbf' * 2 + raw
    elif fault == 'invalid':
        raw = raw.replace(b'pytest', b'caf\xe9')
    elif fault == 'broken':
        raw = raw[:-2]
    else:
        if fault.startswith('missing-'):
            key = fault.removeprefix('missing-')
            del (case if key == 'time' else suite).attrib[key]
        elif fault in ('negative', 'total'):
            suite.set('tests', '-1' if fault == 'negative' else '99')
        elif fault == 'wrapper':
            root.set('tests', '0')
        elif fault in ('suite-time', 'case-time'):
            (case if fault == 'case-time' else suite).set('time', 'NaN')
        elif fault in ('error', 'failure', 'skipped'):
            ET.SubElement(case, fault)
        elif fault == 'hidden':
            ET.SubElement(ET.SubElement(case, 'properties'), 'failure')
        elif fault == 'duplicate':
            suite.append(case)
            suite.set('tests', '2')
        elif fault == 'extra-suite':
            ET.SubElement(root, 'testsuite', tests='0')
        else:
            case.set('classname', ' ')
        raw = ET.tostring(root)
    path.write_bytes(raw)
    supervisor_failure(output, capsys)


@pytest.mark.parametrize('name', ['partition.json', 'campaign_result.json'])
@pytest.mark.parametrize('bad', [
    b'\xff', b'{', b'[]', b'{"a":1,"a":2}', b'{"extra":1e999}',
    b'{"extra":"\\ud800"}', b'{"extra":' + b'[' * 20000 + b']' * 20000 + b'}',
], ids=['bytes', 'syntax', 'array', 'duplicate', 'infinite', 'surrogate', 'depth'])
def test_supervisor_invalid_json(tmp_path, monkeypatch, capsys, name, bad):
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    path = files[0].with_name(name)
    if bad.startswith(b'{"'):
        bad = path.read_bytes()[:-1] + b',' + bad[1:]
    path.write_bytes(bad)
    supervisor_failure(output, capsys)


@pytest.mark.parametrize('name', ['partition.json', 'campaign_result.json', 'runtime_junit_post_approval.xml'])
def test_supervisor_unreadable(tmp_path, monkeypatch, capsys, name):
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    original = Path.read_bytes
    def read(path):
        if path == files[0].with_name(name):
            raise OSError('injected read failure')
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', read)
    assert 'injected read failure' in supervisor_failure(output, capsys)


@pytest.mark.parametrize('duration', [True, float('inf'), -1])
def test_supervisor_invalid_duration(tmp_path, monkeypatch, capsys, duration):
    import json
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    path = files[0].with_name('campaign_result.json')
    path.write_text(json.dumps({**json.loads(path.read_bytes()), 'duration_seconds': duration}))
    supervisor_failure(output, capsys)


@pytest.mark.parametrize('reader', [GUARD.check_junit, GUARD.junit_cases])
def test_supervisor_local_readers(tmp_path, reader):
    path = tmp_path / 'local.xml'
    raw = b'<testsuite tests="1"><testcase classname="a" name="b"/></testsuite>'
    path.write_bytes(raw)
    assert reader(path)
    for fault in [raw.decode().encode('utf-16'), raw.replace(b'"1"', b'"99"'),
                  raw.replace(b'/>', b'><error/></testcase>'), raw + b'!']:
        path.write_bytes(fault)
        with pytest.raises(GUARD.CampaignError):
            reader(path)


# OCOR-DEV-REM-0073-GUARD-SUBTESTS. Exercise the installed pytest XML
# producer in a disposable checkout, independently of the outer session.
@pytest.fixture
def guard_producer(tmp_path, monkeypatch):
    import shutil
    import subprocess

    directory = tmp_path / 'reports/tests'
    directory.mkdir(parents=True)
    (tmp_path / '.ocor').mkdir()
    shutil.copyfile(Path(__file__).with_name('conftest.py'), directory / 'conftest.py')
    monkeypatch.setattr(GUARD, '__file__', str(tmp_path / 'scripts/run_qualifying_campaign.py'))
    xml = directory / 'guards_junit.xml'
    proof = tmp_path / '.ocor/guards_junit.proof.json'

    def produce(body, status=0, output=xml, count=3):
        (directory / 'test_sample.py').write_text(
            'import pytest\nimport unittest\n'
            'def test_one(): pass\n'
            'class Sample(unittest.TestCase):\n'
            '    def test_many(self):\n'
            f'        for i in range({count}):\n'
            '            with self.subTest(i=i):\n'
            f'                {body}\n', encoding='utf-8')
        result = subprocess.run(
            [sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
             '--junitxml=' + str(output.relative_to(tmp_path)), 'reports/tests/test_sample.py'],
            cwd=tmp_path, capture_output=True, text=True, timeout=30, check=False)
        assert result.returncode == status, result.stdout + result.stderr

    return xml, proof, produce


@pytest.mark.parametrize('many', [False, True])
def test_guard_producer_exact_totals(guard_producer, many):
    import json
    import xml.etree.ElementTree as ET

    xml, proof, produce = guard_producer
    if not many:
        # Keep both identities, but do not enter a subtest.
        produce('pass', output=xml.with_name('other.xml'))
        assert not proof.exists()
    produce('self.assertLess(i, 3)' if many else 'pass', count=3 if many else 0)
    assert ET.parse(xml).getroot()[0].get('tests') == ('5' if many else '2')
    assert GUARD.check_junit(xml) == dict(tests=2, errors=0, failures=0, skipped=0)
    rows = json.loads(proof.read_bytes())['cases']
    assert [(r['name'], r['calls'], r['subtests']) for r in rows] == [
        ('test_one', 1, 0), ('test_many', 1, 3 if many else 0)]
    if many:
        for reader in (GUARD.junit_cases, lambda p: GUARD._junit_snapshot(p, part=True)):
            with pytest.raises(GUARD.CampaignError):
                reader(xml)
        other = xml.with_name('runtime_junit_post_approval.xml')
        other.write_bytes(xml.read_bytes())
        with pytest.raises(GUARD.CampaignError):
            GUARD.check_junit(other)
    proof.unlink()
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_junit(xml)


@pytest.mark.parametrize(('body', 'status'), [
    ('self.fail("broken")', 1), ('self.skipTest("missing")', 0),
    ('raise KeyboardInterrupt()', 2),
])
def test_guard_producer_invalidates_stale_proof(guard_producer, body, status):
    xml, proof, produce = guard_producer
    proof.write_bytes(b'stale')
    produce(body, status)
    assert not proof.exists()
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_junit(xml)


def test_guard_producer_rejects_tampering(guard_producer):
    import hashlib
    import json
    import os

    xml, proof, produce = guard_producer
    produce('pass')
    raw, receipt = xml.read_bytes(), proof.read_bytes()

    def encode(data):
        return json.dumps(data, sort_keys=True, separators=(',', ':')).encode()

    def reject(data, xml_bytes=raw):
        xml.write_bytes(xml_bytes)
        proof.write_bytes(data)
        with pytest.raises(GUARD.CampaignError):
            GUARD.check_junit(xml)

    reject(receipt, raw + b'\n')
    reject(b'{')
    reject(receipt + b' ')
    reject(b'{"cases":[],' + receipt[1:])
    reject(receipt.replace(b'"subtests":3', b'"subtests":2'))
    for fault in ('total', 'foreign', 'name', 'duplicate', 'missing', 'order', 'calls',
                  'boolean', 'negative', 'float', 'field', 'extra', 'wrong-digest', 'overflow'):
        data = json.loads(receipt)
        del data['checksum']
        rows = data['cases']
        content = raw
        if fault == 'total':
            content = raw.replace(b'tests="5"', b'tests="99"')
            assert content != raw
            data['junit_sha256'] = hashlib.sha256(content).hexdigest()
        elif fault == 'foreign':
            rows[0]['classname'] += '.foreign'
        elif fault == 'name':
            rows[0]['name'] = 'another'
        elif fault == 'duplicate':
            rows[1] = rows[0]
        elif fault == 'missing':
            rows.pop()
        elif fault == 'order':
            rows.reverse()
        elif fault == 'calls':
            rows[0]['calls'] = True
        elif fault == 'boolean':
            rows[0]['subtests'] = False
        elif fault == 'negative':
            rows[0]['subtests'], rows[1]['subtests'] = -1, 4
        elif fault == 'float':
            rows[1]['subtests'] = 3.0
        elif fault == 'field':
            del rows[0]['calls']
        elif fault == 'extra':
            data['other'] = True
        elif fault == 'wrong-digest':
            data['junit_sha256'] = '0' * 64
        else:
            rows[0]['subtests'] = 10**100
        data['checksum'] = hashlib.sha256(encode(data)).hexdigest()
        reject(encode(data), content)
    xml.write_bytes(raw)
    proof.write_bytes(receipt)
    for path in (xml, proof):
        moved = path.with_suffix('.original')
        path.rename(moved)
        for link in (os.symlink, os.link):
            link(moved, path)
            with pytest.raises(GUARD.CampaignError):
                GUARD.check_junit(xml)
            path.unlink()
        moved.rename(path)
    assert GUARD.check_junit(xml)['tests'] == 2


# INPUT-PARITY. Mutations are made after creating a passing tree. Recompute
# the Actions digest so an archive rejection cannot be a provenance error.
PARITY_FAULTS = (
    'tests', 'errors', 'failures', 'skipped', 'time', 'suite-time', 'case-time',
    'testsuites', 'testsuite', 'testcase', 'failure', 'error', 'hidden-skip',
    'class-bracket', 'class-separator', 'function-separator', 'blank-function',
)


def parity_tree(raw, fault):
    import xml.etree.ElementTree as ET

    root = ET.fromstring(raw)
    if root.tag == 'testsuite':
        wrapper = ET.Element('testsuites')
        wrapper.append(root)
        root = wrapper
    suite = root[0]
    case = suite.findall('testcase')[-1]
    root.attrib.update(tests=str(len(list(root.iter('testcase')))), errors='0',
                       failures='0', skipped='0', time='0.000000001')
    if fault in ('tests', 'errors', 'failures', 'skipped'):
        root.set(fault, '997')
    elif fault in ('time', 'suite-time', 'case-time'):
        {'time': root, 'suite-time': suite, 'case-time': case}[fault].set('time', '-0.1')
    elif fault in ('testsuites', 'testsuite', 'testcase', 'failure', 'error', 'hidden-skip'):
        ET.SubElement(ET.SubElement(case, 'properties'), 'skipped' if fault == 'hidden-skip' else fault)
    elif fault in ('class-bracket', 'class-separator'):
        case.set('classname', 'bad[' if fault == 'class-bracket' else 'bad::class')
    elif fault in ('function-separator', 'blank-function'):
        case.set('name', 'bad::function' if fault == 'function-separator' else ' [parameter]')
    else:
        assert fault is None
    return ET.tostring(root)


@pytest.mark.parametrize('fault', [None, *PARITY_FAULTS])
def test_parity_weights_and_readers(tmp_path, fault):
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path)
    local = tmp_path / 'local.xml'
    local.write_bytes(parity_tree(timing_xml([('test_a', '1'), ('test_é[a::b]', '0')]), fault))
    for reader in (GUARD.check_junit, GUARD.junit_cases, lambda p: GUARD._junit_snapshot(p, part=True)):
        if fault is None:
            assert reader(local)
        else:
            with pytest.raises(GUARD.CampaignError):
                reader(local)
    if fault is None:
        raw, _ = weights.generate(metadata, archives, local)
        assert GUARD.WeightProfile(raw).means['tests.example::test_é'] == 0.1
    else:
        with pytest.raises(ValueError):
            weights.generate(metadata, archives, local)
    for meta, archive in zip(metadata, archives, strict=True):
        rewrite_weight_archive(meta, archive, 'runtime_junit_post_approval.xml',
                               lambda raw: parity_tree(raw, fault))
    if fault is None:
        assert GUARD.WeightProfile(weights.generate(metadata, archives)[0]).means
    else:
        with pytest.raises(ValueError):
            weights.generate(metadata, archives)


@pytest.mark.parametrize('fault', PARITY_FAULTS)
def test_parity_aggregate(tmp_path, monkeypatch, capsys, fault):
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    files[0].write_bytes(parity_tree(files[0].read_bytes(), fault))
    supervisor_failure(output, capsys)


@pytest.mark.parametrize('token', ['0e-9999', '-0.00e-500', '1e-323', '5e-324',
                                   '1e-324', '-1e-9999', '1.2e9999', '0.001e-321'])
def test_parity_binary64(tmp_path, monkeypatch, token):
    from decimal import Decimal
    import generate_campaign_weights as weights

    exact = Decimal(token)
    converted = float(exact)
    valid = abs(converted) <= sys.float_info.max and exact.is_zero() == (converted == 0)
    profile = _weight_fixture(tmp_path, monkeypatch)
    raw = profile.read_bytes().replace(b'"mean": 0.02', b'"mean": ' + token.encode())
    assert raw != profile.read_bytes()
    profile.write_bytes(raw)
    if valid:
        assert weights.document(raw)['functions']['a::test_a']['mean'] == converted
        assert GUARD.load_weights().means['a::test_a'] == 0.1
        assert GUARD._part_document(profile)
    else:
        with pytest.raises(ValueError):
            weights.document(raw)
        for reader in (GUARD.load_weights, lambda: GUARD._part_document(profile)):
            with pytest.raises(GUARD.CampaignError):
                reader()


@pytest.mark.parametrize('fragment', [
    br'"\ud800":1', br'"extra":["\udfff"]', br'"x":{"\udfff":0}',
    b'"x":-1e-9999', b'"x":1e-9999', b'"x":1e9999',
])
def test_parity_json_channels(tmp_path, monkeypatch, capsys, fragment):
    import generate_campaign_weights as weights

    def corrupt(raw):
        return b'{' + fragment + b',' + raw[1:]

    assert weights.document(br'{"\ud83d\ude00":"\ud83d\ude00"}') == {'😀': '😀'}
    metadata, archives = measured_sources(tmp_path)
    original = metadata[0].read_bytes()
    metadata[0].write_bytes(corrupt(original))
    with pytest.raises(ValueError):
        weights.generate(metadata, archives)
    metadata[0].write_bytes(original)
    rewrite_weight_archive(metadata[0], archives[0], 'campaign_result.json', corrupt)
    with pytest.raises(ValueError):
        weights.generate(metadata, archives)
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    path = files[0].with_name('campaign_result.json')
    path.write_bytes(corrupt(path.read_bytes()))
    supervisor_failure(output, capsys)


@pytest.mark.parametrize('channel', ['xml', 'proof'])
def test_parity_guard_link_loop(guard_producer, channel):
    xml, proof, produce = guard_producer
    produce('pass')
    assert GUARD.check_junit(xml)['tests'] == 2
    path = xml if channel == 'xml' else proof
    path.unlink()
    path.symlink_to(path.name)
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_junit(xml)


@pytest.mark.parametrize('fault', ['tests', 'testsuite', 'class-bracket', 'unreadable'])
def test_parity_generator_cli(tmp_path, capsys, monkeypatch, fault):
    import json
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path)
    local = tmp_path / 'local.xml'
    if fault == 'unreadable':
        local.symlink_to(local.name)
    else:
        local.write_bytes(parity_tree(timing_xml([('test_a', '1'), ('test_new', '2')]), fault))
    script = tmp_path / 'scripts/generate_campaign_weights.py'
    script.parent.mkdir()
    monkeypatch.setattr(weights, '__file__', str(script))
    monkeypatch.setattr(sys, 'argv', [str(script), '--metadata', *map(str, metadata),
                                     '--archives', *map(str, archives), '--local-junit', str(local), '--execute'])
    assert weights.main() == 1
    assert json.loads(capsys.readouterr().out)['status'] == 'FAIL'
    assert not list(script.parent.iterdir()) and not (tmp_path / 'reports').exists()


@pytest.mark.parametrize('bad', [br'a::test_\ud800', br'\udfff::test_b', b'a:::test_b',
                                 b'a[::test_b', b'a::test_b[p]'])
def test_parity_profile_key(tmp_path, monkeypatch, capsys, bad):
    files, _, output = supervisor_parts(tmp_path, monkeypatch)
    profile = _weight_fixture(tmp_path, monkeypatch)
    raw = profile.read_bytes().replace(b'a::test_a', bad)
    assert raw != profile.read_bytes() and files
    profile.write_bytes(raw)
    with pytest.raises(ValueError):
        GUARD.WeightProfile(raw)
    with pytest.raises(GUARD.CampaignError):
        GUARD.load_weights()
    assert 'weights profile' in supervisor_failure(output, capsys)


def test_parity_guard_tree_with_matching_receipt(guard_producer):
    import hashlib
    import json

    xml, proof, produce = guard_producer
    produce('pass')
    raw, receipt = xml.read_bytes(), json.loads(proof.read_bytes())
    for fault in ('tests', 'errors', 'time', 'testsuites', 'testsuite', 'failure'):
        data = parity_tree(raw, fault)
        xml.write_bytes(data)
        receipt.pop('checksum')
        receipt['junit_sha256'] = hashlib.sha256(data).hexdigest()
        payload = json.dumps(receipt, sort_keys=True, separators=(',', ':')).encode()
        receipt['checksum'] = hashlib.sha256(payload).hexdigest()
        proof.write_bytes(json.dumps(receipt, sort_keys=True, separators=(',', ':')).encode())
        with pytest.raises(GUARD.CampaignError):
            GUARD.check_junit(xml)


# INPUT-PARITY. Local faults only, with live inventory checked separately.
@pytest.mark.parametrize('bad', [
    None, [], {}, dict(state(), State=[]), state(running='false'), state(running=1),
    state(oom=None), state(oom=0), state(restarts=False), state(restarts=0.0),
    state(restarts=-1), state(identity=''), dict(state(), State={'Running': True}),
    dict(state(), State={**state()['State'], 'StartedAt': 7}),
])
def test_observation_snapshot_shape(bad):
    for before, after in ((bad, bad), (state(), bad), (bad, state())):
        with pytest.raises(GUARD.CampaignError):
            GUARD.check_stack({'svc': before}, {'svc': after})


def observation_row(kind):
    project = 'ocor-poc' if kind else 'ocor-bootstrap'
    label = 'io.x-k8s.kind.cluster' if kind else 'com.docker.compose.project'
    return dict(state(identity='a' * 64), Name='/' + project + '-service-1',
                State={**state()['State'], 'StartedAt': '2026-12-14T01:02:03.123Z'},
                Config={'Labels': {label: project}}, NetworkSettings={'Networks': {'kind': {}}})


def observation_read(monkeypatch, kind, listing, raw, properties=None):
    from types import SimpleNamespace
    replies = [listing, raw, properties, properties]

    def read(*args, **kwargs):
        return SimpleNamespace(stdout=replies.pop(0), returncode=0)
    monkeypatch.setattr(GUARD.subprocess, 'run', read)
    return GUARD.inspect_kubernetes_runtimes_raw() if kind else GUARD.inspect_stack()


@pytest.mark.parametrize('kind', [True, False])
@pytest.mark.parametrize('fault', [
    'good', 'duplicate-id', 'duplicate-name', 'duplicate-listing', 'duplicate-key',
    'wrong-id', 'wrong-name', 'missing', 'extra', 'non-list', 'wrong-label',
    'bad-state', 'bad-count', 'invalid-utf8', 'nonfinite', 'surrogate', 'underflow',
])
def test_observation_docker(monkeypatch, kind, fault):
    import json
    row = observation_row(kind)
    listing = row['Id'][:12] + '\n'
    rows = [row]
    if fault == 'duplicate-listing':
        listing *= 2
    if fault == 'duplicate-id':
        rows.append(dict(row, Name=row['Name'] + '2'))
    if fault in ('duplicate-name', 'extra'):
        rows.append(dict(row, Id='b' * 64))
        if fault == 'duplicate-name':
            listing += 'b' * 12 + '\n'
    if fault == 'missing':
        rows.clear()
    if fault == 'wrong-id':
        row['Id'] = 'b' * 64
    if fault == 'wrong-name':
        row['Name'] = '/external'
    if fault == 'wrong-label':
        row['Config']['Labels'] = []
    if fault == 'bad-state':
        row['State']['Running'] = 'false'
    if fault == 'bad-count':
        row['RestartCount'] = False
    raw = json.dumps(row if fault == 'non-list' else rows)
    extras = {'duplicate-key': '"RestartCount":0', 'nonfinite': '"x":NaN',
              'surrogate': r'"x":"\udfff"', 'underflow': '"x":1e-500'}
    if fault in extras:
        raw = raw.replace('{', '{' + extras[fault] + ',', 1)
    if fault == 'invalid-utf8':
        raw = b'\xff'
    props = 'ActiveState=active\nNRestarts=0\nMainPID=1\n'
    if fault == 'good':
        assert len(observation_read(monkeypatch, kind, listing, raw, props)) == (2 if kind else 1)
    else:
        with pytest.raises(GUARD.CampaignError):
            observation_read(monkeypatch, kind, listing, raw, props)


@pytest.mark.parametrize('fault', [
    'MainPID=1\nMainPID=1', 'MainPID=-1', 'MainPID=١', 'MainPID=+1', 'MainPID= 1',
    'MainPID=1\nOther=yes', 'MainPID=1\njunk', 'MainPID=1\nActiveState=active',
    'MainPID=1\nNRestarts=0', 'MainPID=1\n\n', '', 'MainPID=1_2',
])
def test_observation_systemctl(monkeypatch, fault):
    import json
    row = observation_row(True)
    with pytest.raises(GUARD.CampaignError):
        observation_read(monkeypatch, True, row['Id'], json.dumps([row]),
                         'ActiveState=active\nNRestarts=0\n' + fault + '\n')


@pytest.mark.parametrize('fault', [
    dict(restarts=False), dict(pid=True), dict(active=[]), dict(active='broken'),
    dict(admitted=1), dict(pid=-1), dict(restarts=float('nan')),
])
def test_observation_history_atomic(fault):
    history = {}
    good = dict(active='active', restarts=0, pid=1, admitted=True)
    with pytest.raises(GUARD.CampaignError):
        GUARD.check_kubernetes_runtimes(history, {'n:containerd': good, 'n:kubelet': dict(good, **fault)})
    assert history == {}


@pytest.mark.parametrize('bad', ['exit', 'restart', 'suffix', 'duplicate', 'log', 'error', 'code'])
def test_observation_readiness_untrusted(bad):
    def diagnostic(text):
        return dict(exit_code=0, truncated=False, output=text)

    snapshot = diagnostic('{"Health":{"Log":[{"ExitCode":1,"Output":"HTTP Error 503: x"}]}} 0')
    logs = diagnostic('{"span":{"operation":"readiness_scan","status":"DENY",'
                      '"reason_code":"RESTORE_UNTESTED","ready_reasons":["RESTORE_UNTESTED"]}}')
    name = 'ocor-poc-demo-ocor-ops-1'
    assert GUARD.classify_readiness_gate(name, snapshot, logs) == 'EXPECTED_READINESS_GATE'
    if bad == 'exit':
        snapshot['output'] = snapshot['output'].replace(':1,', ':true,')
    if bad == 'restart':
        snapshot['output'] = snapshot['output'][:-1] + 'false'
    if bad == 'suffix':
        snapshot['output'] += ' garbage'
    if bad == 'duplicate':
        logs['output'] = logs['output'].replace('"status"', '"status":false,"status"')
    if bad == 'log':
        logs['output'] += '\n{"span": NaN}'
    if bad == 'error':
        logs['error'] = 'read failed'
    if bad == 'code':
        logs['exit_code'] = False
    assert GUARD.classify_readiness_gate(name, snapshot, logs) == 'UNCLASSIFIED'


def test_observation_decode_and_redaction(tmp_path):
    result = GUARD.health_command([sys.executable, '-c', 'import os;os.write(1,bytes([255]))'])
    assert result.get('error') and result['output'] == ''
    journal = GUARD.HealthJournal(tmp_path, ['s"\\ecret'])
    journal.write({'text': 's"\\ecret'})
    assert 'ecret' not in journal.path.read_text()


@pytest.mark.parametrize('fault', ['read', 'wait', 'signal'])
def test_observation_diagnostic_cleanup(monkeypatch, fault):
    from unittest.mock import Mock
    child = Mock(returncode=-9)
    child.poll.return_value = None
    child.wait.side_effect = [OSError('wait'), -9] if fault == 'wait' else [-9]
    if fault == 'signal':
        child.kill.side_effect = ProcessLookupError()
    monkeypatch.setattr(GUARD.subprocess, 'Popen', lambda *args, **kwargs: child)
    monkeypatch.setattr(GUARD.select, 'select', lambda *args: ([child.stdout], [], []))
    monkeypatch.setattr(GUARD.os, 'read', Mock(side_effect=OSError('read')) if fault == 'read' else lambda *_: b'')
    result = GUARD.health_command(['diagnostic'])
    assert result.get('error') and child.wait.called and child.stdout.close.called


@pytest.mark.parametrize('fault', ['gone', 'denied', 'wait', 'timeout'])
def test_observation_stop(monkeypatch, fault):
    from unittest.mock import Mock
    child = Mock(pid=99999)
    child.poll.return_value = None
    signal = Mock()
    monkeypatch.setattr(GUARD.os, 'killpg', signal)
    if fault == 'gone':
        signal.side_effect = ProcessLookupError()
    if fault == 'denied':
        signal.side_effect = [PermissionError(), None, None]
    if fault == 'wait':
        child.wait.side_effect = [OSError(), -9]
    if fault == 'timeout':
        child.wait.side_effect = [GUARD.subprocess.TimeoutExpired('pytest', 60), -9]
    if fault in ('denied', 'wait'):
        with pytest.raises(GUARD.CampaignError):
            GUARD.stop(child, resume=True)
    else:
        GUARD.stop(child, resume=True)
    assert child.wait.called
    if fault in ('timeout', 'wait'):
        assert child.wait.call_count == 2
        assert signal.call_args.args[1] == GUARD.signal.SIGKILL


def test_observation_failure_stays_structured_during_cleanup(tmp_path, monkeypatch):
    from unittest.mock import Mock
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=5401)
    finish = Mock()
    monkeypatch.setattr(GUARD, 'finish_health_observer', finish)
    monkeypatch.setattr(GUARD, 'stop', Mock(side_effect=GUARD.CampaignError('stop failed')))
    monkeypatch.setattr(GUARD, 'collect_stack_diagnostics', Mock(side_effect=OSError('unavailable')))
    assert GUARD.main() == 1
    result = json.loads((output / 'campaign_result.json').read_text())
    assert result['status'] == 'FAIL' and '90-minute' in result['error']
    assert 'stop failed' in str(result) and 'OSError' in str(result)
    assert 'unit-private-value' not in (output / 'post_remediation_runtime.log').read_text()
    finish.assert_called_once()


@pytest.mark.parametrize('bad', [True, -1, float('inf'), float('nan')])
def test_observation_sample_invalid_load(monkeypatch, bad):
    monkeypatch.setattr(GUARD.os, 'getloadavg', lambda: (1.0, bad, 0.1))
    with pytest.raises(ValueError):
        GUARD.runner_health_sample()


def test_observation_observer_cleanup_after_failed_signal(tmp_path):
    import json
    from unittest.mock import Mock
    process = Mock(returncode=1)
    process.poll.return_value = None
    process.terminate.side_effect = ProcessLookupError()
    GUARD.finish_health_observer(process, tmp_path)
    assert process.wait.called
    manifest = json.loads((tmp_path / 'health-observer-manifest.json').read_text())
    assert manifest['status'] == 'DIAGNOSTIC_ONLY'
    assert manifest['cleanup_errors'] == ['ProcessLookupError']


@pytest.mark.parametrize('field,value', [('Actor', None), ('timeNano', False), ('timeNano', -1)])
def test_observation_bad_event(tmp_path, monkeypatch, field, value):
    import json
    event = health_event()
    event[field] = value
    monkeypatch.setattr(GUARD, 'health_command', lambda *_: pytest.fail('must not inspect'))
    journal = GUARD.HealthJournal(tmp_path, [])
    GUARD.observe_health_event(event, journal)
    assert json.loads(journal.path.read_text())['kind'] == 'observer_error'


# SUPERVISOR-BOUNDARIES. Observe the actual short command at the point
# where the parent hands it off, without executing any selected test.
@pytest.mark.parametrize('collect', [True, False])
@pytest.mark.parametrize('fault', [
    'ok', 'replace', 'reorder', 'space', 'truncated', 'missing', 'directory', 'loop',
    'encoding', 'duplicate-key', 'extra-key', 'empty', 'string', 'duplicate', 'blank',
    'number', 'null', 'bool', 'object', 'array', 'surrogate', 'nonfinite', 'nul',
])
def test_boundary_delivery(tmp_path, monkeypatch, collect, fault):
    import hashlib
    import json
    from types import SimpleNamespace
    launch = GUARD.subprocess.run
    observed, marker = _argv_probe(tmp_path, monkeypatch)
    (tmp_path / 'probe/sitecustomize.py').write_text(
        'import sys\n'
        'selection_path = sys.argv[1]\n'
        'def record(event, args):\n'
        '    if event == "open" and args[0] == selection_path:\n'
        '        print("selection open", file=sys.stderr)\n'
        'sys.addaudithook(record)\n'
    )
    with (tmp_path / 'probe/pytest.py').open('a') as probe:
        probe.write('assert __name__ == "__main__"\n')
    spec = tmp_path / 'selection.json'
    ids = ['a::test_a[é]', 'b::test_b[\\]']
    raw = (json.dumps({'selection': ids}) + '\n').encode()
    calls = []
    monkeypatch.setattr(GUARD, 'command_vector_fits', lambda *args: False)

    def capture(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(stdout='\n'.join(ids), returncode=0)

    monkeypatch.setattr(GUARD.subprocess, 'run', capture)
    if collect:
        assert GUARD.collect_part_selection(tmp_path, ids, spec) == ids
        command, = calls
        expected = ['pytest', '--collect-only', '-q', '-p', 'no:cacheprovider', *ids]
    else:
        command = GUARD.part_pytest_command(tmp_path, ids, env={}, spec_path=spec)
        expected = ['pytest', *_direct_pytest_command(tmp_path, ids)[3:]]
    assert command[:2] == [sys.executable, '-c']
    assert spec.read_bytes() == raw
    altered = {
        'replace': json.dumps({'selection': ['a::other']}).encode() + b'\n',
        'reorder': json.dumps({'selection': ids[::-1]}).encode() + b'\n',
        'space': raw + b' ', 'truncated': raw[:-3], 'encoding': b'\xff',
        'duplicate-key': b'{"selection":["x"],"selection":["y"]}\n',
        'extra-key': b'{"extra":1,"selection":["y"]}\n',
        'nonfinite': b'{"selection":[NaN]}\n',
    }
    for key, value in {'empty': [], 'string': 'ab', 'duplicate': ids * 2, 'blank': [''],
                       'number': [1], 'null': [None], 'bool': [True], 'object': [{}],
                       'array': [[]], 'surrogate': [chr(0xd800)], 'nul': ['a\0b']}.items():
        altered[key] = (json.dumps({'selection': value}) + '\n').encode()
    program = command[2]
    if fault in altered:
        spec.write_bytes(altered[fault])
        if fault not in {'replace', 'reorder', 'space'}:
            # Exercise strict decoding even if the invalid bytes have a matching digest.
            program = program.replace(hashlib.sha256(raw).hexdigest(),
                                      hashlib.sha256(altered[fault]).hexdigest())
    elif fault != 'ok':
        spec.unlink()
        if fault == 'directory':
            spec.mkdir()
        if fault == 'loop':
            spec.symlink_to(spec.name)
    assert command[2].count(hashlib.sha256(raw).hexdigest()) == 1
    result = launch([*command[:2], program, *command[3:]], cwd=tmp_path,
                    env=GUARD.pytest_environment(tmp_path), capture_output=True, timeout=10)
    assert result.stderr.splitlines().count(b'selection open') == 1
    if fault == 'ok':
        assert result.returncode == 0, result.stderr
        assert marker.read_text() == 'ran'
        assert json.loads(observed.read_bytes()) == expected
    else:
        assert result.returncode != 0
        assert b'invalid part selection' in result.stderr.splitlines()
        assert not marker.exists() and not observed.exists()


@pytest.mark.parametrize('stale', [True, False])
@pytest.mark.parametrize('fault', ['repository', 'aggregate', 'output', 'check', 'decode', 'launch', 'observer'])
def test_boundary_cli(tmp_path, monkeypatch, capsys, stale, fault):
    import json
    import subprocess
    loop = tmp_path / 'cycle'
    loop.symlink_to(loop.name)
    output = tmp_path / 'output'
    output.mkdir()
    target = output / 'campaign_result.json'
    old = b'{"status":"PASS","old":true}\n'
    if stale:
        target.write_bytes(old)
    argv = ['campaign', '--output-dir', str(loop if fault == 'output' else output)]
    if fault != 'check':
        argv.append('--execute')
    if fault == 'aggregate':
        argv.extend(['--aggregate', str(loop), '--shard-count', '11'])
    elif fault == 'observer':
        argv.append('--observe-health')

        def broken(*args):
            raise OSError('observer failed')
        monkeypatch.setattr(GUARD, 'run_health_observer', broken)
    elif fault != 'output':
        argv.extend(['--repository', str(loop if fault in ('check', 'repository') else tmp_path),
                     '--expected-head', 'a' * 40])
        if fault in ('decode', 'launch'):
            argv.extend(['--aggregate', str(tmp_path), '--shard-count', '11'])

            def failed(*args, **kwargs):
                if fault == 'decode':
                    b'\xff'.decode()
                raise subprocess.SubprocessError('launch failed')
            monkeypatch.setattr(GUARD.subprocess, 'run', failed)
    monkeypatch.setattr(sys, 'argv', argv)
    assert GUARD.main() != 0
    reply = json.loads(capsys.readouterr().out)
    assert reply['status'] == 'FAIL' and reply['error']
    if fault in ('check', 'output', 'observer'):
        assert (target.read_bytes() if target.exists() else None) == (old if stale else None)
    else:
        assert json.loads(target.read_bytes())['status'] == 'FAIL'


def test_boundary_check_only_success(tmp_path, monkeypatch, capsys):
    import json
    output = tmp_path / 'unused'
    monkeypatch.setattr(sys, 'argv', ['campaign', '--output-dir', str(output)])
    assert GUARD.main() == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply['status'] == 'PASS' and reply['mode'] == 'CHECK_ONLY'
    assert not output.exists()


@pytest.mark.parametrize('attached', [False, True])
@pytest.mark.parametrize('field, value', [
    ('valid', None), ('Name', '/open-webui'), ('Config.Labels', {}),
    ('prefix', 'b' * 12), ('Id', 'a' * 12), ('Id', 'A' * 64),
    ('RestartCount', 1), ('RestartCount', None), ('RestartCount', False),
    ('State.Running', False), ('State.Running', 1), ('State.Running', None),
    ('State.OOMKilled', True), ('State.OOMKilled', 0), ('State.OOMKilled', None),
    ('NetworkSettings', None), ('NetworkSettings.Networks', None),
    ('NetworkSettings.Networks', {}), ('NetworkSettings.Networks.kind', []),
    ('NetworkSettings.Networks. ', {}), ('NetworkSettings.Networks', {'unrelated': {}}),
])
def test_boundary_kind_admission(monkeypatch, attached, field, value):
    """No service probe may precede the Docker identity and state checks."""
    import json
    from types import SimpleNamespace

    row = observation_row(True)
    if attached:
        row['NetworkSettings']['Networks']['ocor-bootstrap_ocor-bootstrap'] = {}
    listed = 'a' * 12
    if field == 'prefix':
        listed = value
    elif field != 'valid':
        target = row
        *parents, key = field.split('.')
        for parent in parents:
            target = target[parent]
        if value is None:
            del target[key]
        else:
            target[key] = value
        if field == 'Id':
            listed = value

    probes = []

    def run(command, **kwargs):
        if command[:2] == ['docker', 'ps']:
            output = listed + '\n'
        elif command[:2] == ['docker', 'inspect']:
            assert command[2:] == [listed]
            output = json.dumps([row])
        else:
            assert command[:2] == ['docker', 'exec']
            probes.append(command[2:6])
            output = 'ActiveState=active\nNRestarts=0\nMainPID=1\n'
        return SimpleNamespace(returncode=0, stdout=output)

    monkeypatch.setattr(GUARD.subprocess, 'run', run)
    if field != 'valid':
        with pytest.raises(GUARD.CampaignError):
            GUARD.inspect_kubernetes_runtimes()
        assert probes == []
        return
    snapshot = GUARD.inspect_kubernetes_runtimes()
    services = ('containerd', 'kubelet')
    assert probes == [['a' * 64, 'systemctl', 'show', service] for service in services]
    assert set(snapshot) == {'a' * 64 + ':' + service for service in services}
    assert all(value['admitted'] is attached for value in snapshot.values())


@pytest.mark.parametrize('member', ['campaign_result.json', 'runtime_junit_post_approval.xml'])
def test_weight_archive_extractor_version(tmp_path, member):
    import json
    import subprocess
    import zipfile
    import generate_campaign_weights as weights

    metadata, archives = measured_sources(tmp_path)
    archive = archives[-1]
    with zipfile.ZipFile(archive) as source:
        entries = [(name, source.read(name)) for name in source.namelist()]
    script = tmp_path / 'scripts/generate_campaign_weights.py'
    script.parent.mkdir()
    script.write_bytes(Path(weights.__file__).read_bytes())
    target = script.with_name('campaign_test_weights.json')
    target.write_bytes(b'original')
    limit = zipfile.MAX_EXTRACT_VERSION
    for version in range(limit, 256):
        with zipfile.ZipFile(archive, 'w') as bundle:
            for name, data in entries:
                info = zipfile.ZipInfo(name)
                if name == 'suite/' + member:
                    info.extract_version = version
                bundle.writestr(info, data)
        rewrite_weight_archive(metadata[-1], archive, None, lambda raw: raw)
        if version == limit:
            with zipfile.ZipFile(archive) as bundle:
                assert bundle.getinfo('suite/' + member).extract_version == limit
            assert len(weights.generate(metadata, archives)[1]) == 4
        else:
            with pytest.raises(NotImplementedError):
                zipfile.ZipFile(archive)
            with pytest.raises(ValueError):
                weights.generate(metadata, archives)
        if version in (limit, limit + 1, 255):
            before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
            result = subprocess.run([sys.executable, script, '--metadata', *metadata, '--archives',
                                     *archives, *(['--execute'] if version > limit else [])],
                                    capture_output=True, timeout=15, check=False)
            assert result.returncode == int(version > limit)
            assert result.stderr == b''
            assert json.loads(result.stdout)['status'] == ('FAIL' if version > limit else 'PASS')
            assert {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before

    # Return to a supported archive. Check the real writer and reuse of
    # existing projections, including a previously corrupted deposit.
    with zipfile.ZipFile(archive, 'w') as bundle:
        for name, data in entries:
            bundle.writestr(name, data)
    rewrite_weight_archive(metadata[-1], archive, None, lambda raw: raw)
    expected, deposits = weights.generate(metadata, archives)
    directory = tmp_path / 'reports/assurance/OCOR-DEV-REM-0073-RCCAD/artefacts'
    command = [sys.executable, script, '--metadata', *metadata, '--archives', *archives, '--execute']
    for _ in range(2):
        result = subprocess.run(command, capture_output=True, timeout=15, check=True)
        assert json.loads(result.stdout)['written'] is True
        assert target.read_bytes() == expected
        assert {p.stem: p.read_bytes() for p in directory.iterdir()} == deposits
    target.write_bytes(b'previous')
    damaged = directory / (min(deposits) + '.json')
    damaged.write_bytes(b'corrupted')
    result = subprocess.run(command, capture_output=True, timeout=15, check=False)
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout)['status'] == 'FAIL'
    assert damaged.read_bytes() == b'corrupted'
    assert target.read_bytes() == b'previous'


@pytest.mark.parametrize('seconds', [1, 5401])
@pytest.mark.parametrize('fault', ['none', 'stop', 'sampler', 'export', 'recorder', 'log', 'xml', 'combined'])
def test_finalization_attempts_every_release_before_publication(tmp_path, monkeypatch, capsys, seconds, fault):
    from unittest.mock import Mock

    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=seconds)
    output.mkdir()
    target = output / 'campaign_result.json'
    target.write_text('{"status":"PASS","old":true}')
    events = []
    premature = []
    final_logs = {'post_remediation_runtime.log': 'log', 'runtime_junit_post_approval.xml': 'xml'}

    def attempt(stage):
        events.append(stage)
        if target.exists() and json.loads(target.read_text()).get('status') == 'PASS':
            premature.append(stage)
        if fault in (stage, 'combined'):
            if stage == 'stop':
                raise GUARD.CampaignError('could not reap pytest process')
            if stage == 'sampler':
                raise RuntimeError('join failed')
            raise OSError('fixture error')

    recorder = Mock()
    recorder.finish.side_effect = lambda: attempt('recorder')
    monkeypatch.setattr(GUARD, 'SessionRecorder', lambda *_: recorder)
    monkeypatch.setattr(GUARD, 'stop', lambda *args, **kwargs: attempt('stop'))
    monkeypatch.setattr(GUARD, 'finish_health_observer', lambda *_: events.append('health'))
    monkeypatch.setattr(GUARD.kind_observer, 'start_sampler', lambda *_: object())
    monkeypatch.setattr(GUARD.kind_observer, 'stop_sampler', lambda *_: attempt('sampler'))
    write = Path.write_text

    def publish(path, *args, **kwargs):
        if path.name == 'kind-teardown-observations.json':
            attempt('export')
        return write(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'write_text', publish)
    redact = GUARD.redact_campaign_log

    def scrub(repository, path):
        if path.name in final_logs:
            attempt(final_logs[path.name])
        redact(repository, path)

    monkeypatch.setattr(GUARD, 'redact_campaign_log', scrub)
    success = seconds == 1 and fault == 'none'
    assert GUARD.main() == (0 if success else 1)
    assert events == ['stop', 'health', 'sampler', 'export', 'recorder', 'log', 'xml']
    assert not premature
    result = json.loads(capsys.readouterr().out)
    assert result == json.loads(target.read_text())
    assert result['status'] == ('PASS' if success else 'FAIL')
    if seconds == 5401:
        assert '90-minute' in result['error']
    if fault != 'none':
        assert len(result['cleanup_errors']) == (6 if fault == 'combined' else 1)
    if fault not in ('log', 'combined'):
        assert 'unit-private-value' not in (output / 'post_remediation_runtime.log').read_text()


def _recorder_fixture(repository, monkeypatch, faults):
    import json
    import subprocess
    from unittest.mock import Mock
    import bootstrap_ci_environment as ci

    ledger = repository / ".ocor/campaign-resources.json"
    child, thread = Mock(), Mock()
    attempts = []
    observed = []

    def step(name, result=None):
        def call(*args, **kwargs):
            attempts.append(name)
            if name in ("inventory", "spawn", "start"):
                observed.append(ledger.with_suffix(".incomplete").is_file())
            if name in faults:
                if name == "wait":
                    raise subprocess.TimeoutExpired("synthetic", 10)
                raise OSError("private-marker")
            return result
        return call

    empty = {"containers": {}, "networks": {}, "volumes": []}
    monkeypatch.setattr(ci, "session_inventory", step("inventory", empty))
    monkeypatch.setattr(ci.subprocess, "Popen", step("spawn", child))
    monkeypatch.setattr(ci.threading, "Thread", step("thread", thread))
    thread.start.side_effect = step("start")
    thread.is_alive.side_effect = [True, "alive" in faults, False]
    thread.join.side_effect = step("join")
    child.poll.side_effect = step("poll", 1 if "exited" in faults else None)
    child.terminate.side_effect = step("terminate")
    child.wait.side_effect = step("wait", -15)
    child.kill.side_effect = step("kill")
    child.stdout.close.side_effect = step("stdout")
    child.stderr.close.side_effect = step("stderr")
    return ledger, attempts, observed, lambda: json.loads(ledger.read_bytes())


@pytest.mark.parametrize("faults", [
    (), ("inventory",), ("spawn",), ("thread",), ("start",),
    ("poll",), ("exited",), ("terminate",), ("wait",), ("join",),
    ("alive",), ("stdout",), ("stderr",), ("wait", "kill"),
    ("terminate", "wait", "kill", "join", "stdout", "stderr"),
    ("start", "terminate", "wait", "join", "stdout", "stderr"),
])
def test_recorder_release_matrix(tmp_path, monkeypatch, faults):
    import bootstrap_ci_environment as ci
    ledger, attempts, observed, read = _recorder_fixture(tmp_path, monkeypatch, faults)
    if faults:
        with pytest.raises(ci.BootstrapError, match="ownership"):
            ci.SessionRecorder(tmp_path).finish()
    else:
        ci.SessionRecorder(tmp_path).finish()
    assert observed and all(observed)
    record = read()
    assert record["repository"] == str(tmp_path.resolve())
    assert record["resources"] == {"containers": {}, "networks": {}, "volumes": []}
    assert bool(record["errors"]) == bool(faults)
    assert "private-marker" not in ledger.read_text()
    assert not ledger.with_suffix(".incomplete").exists()
    if "spawn" not in attempts or "spawn" in faults:
        assert record["capture"] == "NOT_STARTED"
        assert "wait" not in attempts
    else:
        assert record["capture"] == ("INTERRUPTED" if faults else "COMPLETE")
        assert {"wait", "stdout", "stderr"} <= set(attempts)
        if "thread" not in faults:
            assert "join" in attempts
        if "wait" in faults:
            assert "kill" in attempts and attempts.count("wait") == 2
        if "exited" in faults:
            assert "terminate" not in attempts
        if not faults:
            assert attempts.count("wait") == 1 and "kill" not in attempts
    if faults:
        assert len(record["errors"]) >= len(faults)


def test_recorder_interrupted_deposit_blocks_stale_ledger(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    ledger, attempts, _, read = _recorder_fixture(tmp_path, monkeypatch, ())
    assert ci.cleanup_session_resources(tmp_path) == {"containers": [], "volumes": []}
    ledger.parent.mkdir()
    ledger.write_text('{"repository":"old"}')
    recorder = ci.SessionRecorder(tmp_path)
    assert read() == {"repository": "old"}
    with pytest.raises(ci.BootstrapError, match="incomplete"):
        ci.cleanup_session_resources(tmp_path)
    with pytest.raises(ci.BootstrapError, match="incomplete"):
        ci.SessionRecorder(tmp_path)
    assert attempts == ["inventory", "spawn", "thread", "start"]

    def reject(source, target):
        import json
        assert target == ledger and source.parent == ledger.parent
        assert json.loads(source.read_text())["capture"] == "COMPLETE"
        assert ledger.with_suffix(".incomplete").exists()
        raise OSError("replace")

    monkeypatch.setattr(Path, "replace", reject)
    with pytest.raises(ci.BootstrapError, match="ownership"):
        recorder.finish()
    assert read() == {"repository": "old"}
    assert set(ledger.parent.iterdir()) == {ledger, ledger.with_suffix(".incomplete")}
    ledger.unlink()
    with pytest.raises(ci.BootstrapError, match="incomplete"):
        ci.cleanup_session_resources(tmp_path)
    assert attempts.count("inventory") == 1


@pytest.mark.parametrize("fault", ["normal", "bad-event", "early-exit", "partial-start", "partial-line"])
def test_recorder_real_local_child(tmp_path, monkeypatch, fault):
    import json
    import subprocess
    import time
    import bootstrap_ci_environment as ci

    event = {"Type": "container", "Action": "create", "Actor": {
        "ID": "test-id", "Attributes": {"name": "ocor-spike-capture", "extra": "private-marker"}}}
    line = json.dumps(event) + "\n"
    if fault == "bad-event":
        line = "private-marker\n"
    if fault == "partial-line":
        line += '{"Type":'
    program = ("import sys,time;sys.stdout.write(" + repr(line) + ");sys.stdout.flush();"
               + ("sys.exit(1)" if fault == "early-exit" else "time.sleep(30)"))
    popen = subprocess.Popen
    children = []
    threads = []
    original = ci.threading.Thread.start

    def start(thread):
        threads.append(thread)
        original(thread)
        if fault == "partial-start":
            raise RuntimeError("private-marker")

    def launch(argv, **kwargs):
        assert argv[:3] == ["docker", "events", "--since"]
        children.append(popen([sys.executable, "-c", program], **kwargs))
        return children[-1]

    monkeypatch.setattr(ci, "session_inventory", lambda _: {"containers": {}, "volumes": [], "networks": {}})
    monkeypatch.setattr(ci.threading.Thread, "start", start)
    monkeypatch.setattr(ci.subprocess, "Popen", launch)
    try:
        if fault == "partial-start":
            with pytest.raises(ci.BootstrapError, match="ownership"):
                ci.SessionRecorder(tmp_path)
        else:
            recorder = ci.SessionRecorder(tmp_path)
            if fault == "early-exit":
                children[0].wait(timeout=5)
            limit = time.monotonic() + 5
            while not recorder.events and not recorder.errors and time.monotonic() < limit:
                time.sleep(0.01)
            assert recorder.events or recorder.errors
            if fault == "normal":
                recorder.finish()
            else:
                with pytest.raises(ci.BootstrapError, match="ownership"):
                    recorder.finish()
        assert children[0].poll() is not None and not threads[0].is_alive()
        assert children[0].stdout.closed and children[0].stderr.closed
        path = tmp_path / ".ocor/campaign-resources.json"
        record = json.loads(path.read_bytes())
        assert "private-marker" not in path.read_text()
        assert bool(record["errors"]) == (fault != "normal")
        if fault == "normal":
            assert record["resources"]["containers"] == {"test-id": "ocor-spike-capture"}
            assert ci.cleanup_session_resources(tmp_path) == {"containers": [], "volumes": [], "networks": []}
        else:
            with pytest.raises(ci.BootstrapError):
                ci.cleanup_session_resources(tmp_path)
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


def test_recorder_old_handle_cannot_finish_a_new_capture(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    ledger, attempts, _, _ = _recorder_fixture(tmp_path, monkeypatch, ())
    previous = ci.SessionRecorder(tmp_path)
    previous.finish()
    original = ledger.read_bytes()
    _recorder_fixture(tmp_path, monkeypatch, ())
    current = ci.SessionRecorder(tmp_path)
    with pytest.raises(ci.BootstrapError):
        previous.finish()
    assert attempts.count("wait") == 1
    assert ledger.read_bytes() == original and ledger.with_suffix(".incomplete").exists()
    current.finish()


@pytest.mark.parametrize("line", [
    b"\xff", b"[]", b"{}", b'{"Type":"network","Actor":{"ID":"n"},"Action":"create"}',
    b'{"Type":"volume","Action":"mount","Actor":{"ID":"v","Attributes":{"container":true}}}',
    b'{"Type":"container","Action":"create","Actor":{"ID":"c","Attributes":{"name":1}}}',
    b'{"Type":"volume","Action":"mount","Actor":{"ID":"a","ID":"b","Attributes":{"container":"c"}}}',
    b'{"Type":"container","Action":"create","Actor":{"ID":"c","Attributes":{"name":"ocor-poc-a","name":"ocor-poc-b"}}}',
])
def test_recorder_rejects_unusable_ownership_bytes(tmp_path, monkeypatch, line):
    import bootstrap_ci_environment as ci
    _, _, _, read = _recorder_fixture(tmp_path, monkeypatch, ())
    recorder = ci.SessionRecorder(tmp_path)
    recorder.observe([bytearray(line)])
    with pytest.raises(ci.BootstrapError, match="ownership"):
        recorder.finish()
    assert read()["capture"] == "INTERRUPTED"
    assert read()["resources"] == {"containers": {}, "networks": {}, "volumes": []}


def test_recorder_write_error_keeps_marker_and_blocks_teardown(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    ledger, attempts, _, _ = _recorder_fixture(tmp_path, monkeypatch, ())
    recorder = ci.SessionRecorder(tmp_path)

    def fail(*args, **kwargs):
        raise OSError("private-marker")

    monkeypatch.setattr(ci.json, "dumps", fail)
    with pytest.raises(ci.BootstrapError, match="ownership"):
        recorder.finish()
    assert set(ledger.parent.iterdir()) == {ledger.with_suffix(".incomplete")}
    with pytest.raises(ci.BootstrapError, match="incomplete"):
        ci.cleanup_session_resources(tmp_path)
    assert attempts.count("inventory") == 1


@pytest.mark.parametrize("status", [0, -15, 143, 1, 137])
def test_recorder_exit_after_requested_sigterm(tmp_path, monkeypatch, status):
    import bootstrap_ci_environment as ci
    _, attempts, _, read = _recorder_fixture(tmp_path, monkeypatch, ())
    recorder = ci.SessionRecorder(tmp_path)
    recorder.process.wait.side_effect = None
    recorder.process.wait.return_value = status
    if status in (0, -15, 143):
        recorder.finish()
        assert not read()["errors"]
    else:
        with pytest.raises(ci.BootstrapError):
            recorder.finish()
        assert read()["errors"]
    assert attempts.count("terminate") == 1


@pytest.mark.parametrize("fail_pytest", [False, True])
@pytest.mark.parametrize("fault", [
    "none", "env", "missing", "empty", "changed", "log", "xml", "rename", "late", "combined", "partial",
])
def test_publication_private_until_atomic_replace(tmp_path, monkeypatch, capsys, fail_pytest, fault):
    import os
    from unittest.mock import Mock

    token = "unit-private-value"
    output, json = stub_completed_campaign(tmp_path, monkeypatch, seconds=1)
    output.mkdir()
    xml = "runtime_junit_post_approval.xml"
    log = "post_remediation_runtime.log"
    kube = "kubernetes-diagnostics.log"
    docker = "docker-stats.log"
    destinations = {xml, log, kube, docker}
    for name in destinations:
        (output / name).write_text("stale")
    raw = []
    opened = []
    replaced = []
    violations = []

    def observe():
        for path in output.rglob("*"):
            if path.is_file() and (token.encode() in path.read_bytes() or path.read_bytes() == b"stale"):
                violations.append(path.name)

    def producer(path):
        raw.append(path)
        if path.is_relative_to(output) or path.parent.stat().st_mode & 0o077:
            violations.append("not private")
        observe()

    def diagnostic(path):
        path.write_text(token + " detail")
        producer(path)
        if fault == "partial":
            raise OSError(token)

    monkeypatch.setattr(GUARD, "collect_kubernetes_diagnostics", diagnostic)
    monkeypatch.setattr(GUARD, "collect_stack_diagnostics", lambda _, path: diagnostic(path))
    recorder = Mock()
    monkeypatch.setattr(GUARD, "SessionRecorder", lambda _: recorder)
    if fault == "combined":
        recorder.finish.side_effect = OSError(token)
        monkeypatch.setattr(GUARD, "stop", Mock(side_effect=GUARD.CampaignError(token)))

    def launch(argv, *, stdout, **kwargs):
        path = Path(next(arg.split("=", 1)[1] for arg in argv if arg.startswith("--junitxml=")))
        path.write_text('<testsuite tests="1"><testcase classname="tests.tasks.test_ocor_dev_0048">'
                        '<system-out>' + token + '</system-out></testcase></testsuite>')
        stdout.write(token)
        stdout.flush()
        for item in (Path(stdout.name), path):
            producer(item)
            if fault == "late":
                opened.append(item.open("a"))
        if fault == "env":
            (tmp_path / ".ocor/bootstrap.env").write_bytes(b"\xff")
        if fault == "missing":
            (tmp_path / ".ocor/bootstrap.env").unlink()
        if fault in {"empty", "changed"}:
            (tmp_path / ".ocor/bootstrap.env").write_text(
                "" if fault == "empty" else "OCOR_LOCAL_POSTGRES_PASSWORD=changed\n")
        return Mock(pid=99999, returncode=int(fail_pytest), poll=lambda: int(fail_pytest))

    monkeypatch.setattr(GUARD.subprocess, "Popen", launch)
    original_scrub = GUARD.redact_campaign_log

    def scrub(repository, path):
        observe()
        if fault == "combined" or (fault, path.name) in {("log", log), ("xml", xml)}:
            path.write_text("partial " + token)
            raise OSError(token)
        original_scrub(repository, path)

    monkeypatch.setattr(GUARD, "redact_campaign_log", scrub)
    replace = os.replace

    def publish(source, target, *args, **kwargs):
        target = Path(target)
        if target.parent == output and target.name in destinations:
            observe()
            assert token.encode() not in Path(source).read_bytes()
            assert not target.exists()
            if fault == "rename" and target.name == xml:
                raise OSError(token)
            replaced.append(target.name)
        return replace(source, target, *args, **kwargs)

    monkeypatch.setattr(os, "replace", publish)
    try:
        rc = GUARD.main()
        for stream in opened:
            stream.write(token)
    finally:
        for stream in opened:
            stream.close()
    observe()
    stdout, stderr = capsys.readouterr()
    assert not violations
    assert token not in stdout + stderr
    reply = json.loads(stdout)
    assert reply == json.loads((output / "campaign_result.json").read_bytes())
    success = not fail_pytest and fault in {"none", "late", "partial"}
    assert rc == int(not success)
    assert reply["status"] == ("PASS" if success else "FAIL")
    assert ("counts" in reply) == success
    recorder.finish.assert_called_once()
    assert all(not path.exists() for path in raw)
    expected = {xml, log}
    if fail_pytest and fault != "partial":
        expected |= {kube, docker}
    if fault in {"missing", "env", "empty", "changed", "combined"}:
        expected.clear()
    elif fault == "log":
        expected.remove(log)
    elif fault in {"xml", "rename"}:
        expected.remove(xml)
    assert sorted(replaced) == sorted(expected)
    assert {p.name for p in output.iterdir()} & destinations == expected
    for name in expected:
        assert "[REDACTED]" in (output / name).read_text()


@pytest.mark.parametrize("launcher", [False, True])
def test_publication_real_child_argv(tmp_path, monkeypatch, launcher):
    import subprocess
    import json

    output = tmp_path / "out"
    output.mkdir()
    raw = tmp_path / "private" / "runtime_junit_post_approval.xml"
    observed, marker = _argv_probe(tmp_path, monkeypatch)
    selection = ["tests/test_order.py::test_two", "tests/test_order.py::test_one"]
    monkeypatch.setattr(GUARD, "command_vector_fits", lambda *_: not launcher)
    command = GUARD.part_pytest_command(output, selection, env={}, spec_path=output / "selection.json",
                                       junit=raw)
    subprocess.run(command, cwd=tmp_path, env=GUARD.pytest_environment(tmp_path), timeout=15, check=True)
    assert marker.read_text() == "ran"
    assert json.loads(observed.read_bytes()) == [
        "pytest" if launcher else str(tmp_path / "probe/pytest.py"), "-v", "--cov=src", "--cov-report=term-missing",
        f"--cov-report=json:{output / 'runtime_coverage_post_approval.json'}",
        f"--junitxml={raw}", *selection,
    ]


def _ownership_input(root):
    return dict(repository=str(root.resolve()), capture="COMPLETE", errors=[],
                before_containers=[], before_volumes=[], before_networks=[],
                resources=dict(containers={"c": "ocor-poc-demo"}, volumes=["v"], networks={"n": "ocor-poc-net"}))


def _ownership_cleanup(root, monkeypatch, record, observations):
    import json
    import bootstrap_ci_environment as ci

    folder = root / ".ocor"
    folder.mkdir(exist_ok=True)
    (folder / "campaign-resources.json").write_bytes(record if isinstance(record, bytes) else json.dumps(record).encode())
    calls = []
    steps = iter(observations)

    def read(_):
        row = next(steps)
        if isinstance(row, Exception):
            raise row
        return row

    monkeypatch.setattr(ci, "session_inventory", read)
    monkeypatch.setattr(ci, "execute", lambda _, cmd, *args: calls.append(cmd) or "")
    return calls


@pytest.mark.parametrize("kind", ["containers", "networks"])
@pytest.mark.parametrize("bad", [
    "null", "false", "[]", "{}", "0", "1", "\n", '{"ID":"a"}', '{"ID":"a","NAME":false}',
    '{"ID":true,"NAME":"x"}', '{"ID":"","NAME":"x"}', '{"ID":"-f","NAME":"x"}',
    '{"ID":"a","NAME":" "}', '{"ID":"a","ID":"b","NAME":"x"}',
    '{"ID":"a","NAME":"x","info":{"a":1,"a":2}}', '{"ID":"a","NAME":"x","info":[NaN]}',
    '{"ID":"a","NAME":"x","info":[1e999]}', '{"ID":"a","NAME":"x","info":-Infinity}',
    '{"ID":"a","NAME":"x"}\n{"ID":"a","NAME":"y"}', '{"ID":"a","NAME":"x"}\n{"ID":"b","NAME":"x"}',
])
def test_ownership_inventory_rows(tmp_path, monkeypatch, kind, bad):
    import bootstrap_ci_environment as ci
    values = {"containers": "", "volumes": "", "networks": ""}
    values[kind] = bad.replace("NAME", "Names" if kind == "containers" else "Name")
    rows = iter(values.values())
    monkeypatch.setattr(ci, "execute", lambda *_: next(rows))
    with pytest.raises(ci.BootstrapError, match="inventory"):
        ci.session_inventory(tmp_path)


@pytest.mark.parametrize("volumes", ["v\nv\n", "a b", " --force", "\n", "v\n\n", "v/other"])
def test_ownership_inventory_volume_names(tmp_path, monkeypatch, volumes):
    import bootstrap_ci_environment as ci
    rows = iter(["", volumes, ""])
    monkeypatch.setattr(ci, "execute", lambda *_: next(rows))
    with pytest.raises(ci.BootstrapError):
        ci.session_inventory(tmp_path)


def test_ownership_inventory_extensions_and_command_failure(tmp_path, monkeypatch):
    import bootstrap_ci_environment as ci
    rows = iter(['{"ID":"c","Names":"example","Info":{"size":1.5}}\n', "v\n", '{"ID":"n","Name":"kind","Labels":null}'])
    monkeypatch.setattr(ci, "execute", lambda *_: next(rows))
    assert ci.session_inventory(tmp_path) == dict(containers={"c": "example"}, volumes=["v"], networks={"n": "kind"})

    def fault(*_):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "private-marker")

    monkeypatch.setattr(ci, "execute", fault)
    with pytest.raises(ci.BootstrapError) as raised:
        ci.session_inventory(tmp_path)
    assert "private-marker" not in str(raised.value)


@pytest.mark.parametrize("change", [
    "duplicate-before", "duplicate-capture", "duplicate-id", "invalid-bytes", "nonfinite",
    "wrong-root", "extra", "no-capture-partial", "short-with-container", "short-with-extra",
    "no-repository", "no-resources", "no-errors", "no-before_containers", "no-before_volumes",
    "no-before_networks", "unknown-state", "interrupted-clean", "not-started-owned", "complete-errors",
    "bad-errors", "empty-error", "object-error", "untyped-error", "before-string", "before-number",
    "before-repeat", "resources-list", "missing-networks", "extra-resources", "bad-containers",
    "bad-volumes", "repeat-volume", "volume-option", "bad-networks", "bad-name", "foreign", "unbound-kind",
    "network-mismatch", "container-mismatch", "empty-id", "bad-id", "empty-volume", "duplicate-name-current",
])
def test_ownership_invalid_before_any_removal(tmp_path, monkeypatch, change, capsys):
    import json
    import bootstrap_ci_environment as ci
    record = _ownership_input(tmp_path)
    resources = record["resources"]
    current = _ownership_input(tmp_path)["resources"]
    raw = json.dumps(record).encode()
    corrupt = {
        "duplicate-before": raw.replace(b'"before_containers":', b'"before_containers":["c"],"before_containers":'),
        "duplicate-capture": raw.replace(b'"capture":', b'"capture":"INTERRUPTED","capture":'),
        "duplicate-id": raw.replace(b'"c":', b'"c":"other","c":'),
        "invalid-bytes": raw + b"\xff",
        "nonfinite": raw.replace(b"[]", b"[1e999]", 1),
    }
    mutations = {
        "wrong-root": dict(repository="private-marker"), "extra": dict(extra=1),
        "unknown-state": dict(capture="done"), "interrupted-clean": dict(capture="INTERRUPTED"),
        "not-started-owned": dict(capture="NOT_STARTED", errors=["startup: OSError"]),
        "complete-errors": dict(errors=["event: ValueError"]), "bad-errors": dict(errors={}),
        "empty-error": dict(capture="INTERRUPTED", errors=[""]), "object-error": dict(errors=[{}]),
        "untyped-error": dict(capture="INTERRUPTED", errors=["private-marker"]),
        "before-string": dict(before_volumes="v"), "before-number": dict(before_networks=[True]),
        "before-repeat": dict(before_containers=["c", "c"]), "resources-list": dict(resources=[]),
    }
    if change in corrupt:
        record = corrupt[change]
    elif change in mutations:
        record.update(mutations[change])
    elif change == "no-capture-partial":
        del record["capture"], record["before_networks"]
    elif change.startswith("no-"):
        del record[change[3:]]
    elif change.startswith("short-"):
        record = dict(repository=str(tmp_path), before_volumes=[], resources=dict(containers={}, volumes=["v"]))
        if change == "short-with-container":
            record["resources"]["containers"]["c"] = "ocor-poc-demo"
        else:
            record["errors"] = []
    elif change == "missing-networks":
        del resources["networks"]
    elif change == "network-mismatch":
        current["networks"]["n"] = "other"
    elif change == "container-mismatch":
        current["containers"]["c"] = "other"
    elif change == "duplicate-name-current":
        current["containers"]["d"] = "ocor-poc-demo"
    else:
        resources.update({
            "extra-resources": dict(extra=[]), "bad-containers": dict(containers=[]),
            "bad-volumes": dict(volumes=None), "repeat-volume": dict(volumes=["v", "v"]),
            "volume-option": dict(volumes=["--force"]), "bad-networks": dict(networks=False),
            "bad-name": dict(networks={"n": True}), "foreign": dict(networks={"absent": "foreign"}),
            "unbound-kind": dict(networks={"absent": "kind"}), "empty-id": dict(networks={"": "ocor-poc-net"}),
            "bad-id": dict(networks={"-d": "ocor-poc-net"}), "empty-volume": dict(volumes=[""]),
        }[change])
    calls = _ownership_cleanup(tmp_path, monkeypatch, record, [current] * 4)
    with pytest.raises(ci.BootstrapError) as raised:
        ci.cleanup_session_resources(tmp_path)
    assert not calls
    assert "private-marker" not in capsys.readouterr().out + str(raised.value)


def _ownership_observations(root):
    rows = [_ownership_input(root)["resources"] for _ in range(4)]
    for index, key in enumerate(("containers", "volumes", "networks"), 1):
        for row in rows[index:]:
            row[key].clear()
    return rows


_OWNERSHIP_COMMANDS = [["docker", "rm", "--force", "c"], ["docker", "volume", "rm", "v"],
                       ["docker", "network", "rm", "n"]]


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("fault", ["shape", "io", "collision"])
def test_ownership_observation_stops_at_fault(tmp_path, monkeypatch, phase, fault, capsys):
    import bootstrap_ci_environment as ci
    rows = _ownership_observations(tmp_path)
    if fault == "shape":
        rows[phase]["volumes"] = None
    elif fault == "io":
        rows[phase] = OSError("private-marker")
    else:
        rows[phase]["networks"] = {"x": "net", "y": "net"}
    calls = _ownership_cleanup(tmp_path, monkeypatch, _ownership_input(tmp_path), rows)
    monkeypatch.setattr(ci, "owned_resources", lambda _: {})
    with pytest.raises(ci.BootstrapError) as raised:
        ci.teardown(tmp_path)
    assert calls == _OWNERSHIP_COMMANDS[:phase]
    out = capsys.readouterr().out
    assert "private-marker" not in out + str(raised.value)
    assert '"status": "FAIL"' in out and "inventory" in out


@pytest.mark.parametrize("mode", ["current", "historical", "interrupted", "not-started", "before", "absent",
                                  "late-network", "appeared", "residual", "foreign", "historical-error"])
def test_ownership_allowed_commands(tmp_path, monkeypatch, mode, capsys):
    import bootstrap_ci_environment as ci
    record = _ownership_input(tmp_path)
    rows = _ownership_observations(tmp_path)
    expected = _OWNERSHIP_COMMANDS
    if mode.startswith("historical"):
        del record["capture"]
        if mode == "historical-error":
            record["errors"] = ["private-marker"]
    elif mode == "interrupted":
        record.update(capture="INTERRUPTED", errors=["event: ValueError"])
    elif mode == "not-started":
        record.update(capture="NOT_STARTED", errors=["startup: OSError"], resources=rows[-1])
        expected = []
    elif mode in ("before", "absent", "foreign"):
        if mode == "before":
            record.update(before_containers=["c"], before_volumes=["v"], before_networks=["n"])
        if mode == "foreign":
            record["resources"] = rows[-1]
        rows = [rows[-1] if mode == "absent" else rows[0]] * 4
        expected = []
    elif mode == "late-network":
        rows[2]["networks"]["n"] = "ocor-poc-renamed"
        expected = expected[:2]
    elif mode == "appeared":
        rows[0]["volumes"] = []
        expected = expected[:1]
    elif mode == "residual":
        rows[-1]["containers"]["c"] = "ocor-poc-demo"
    calls = _ownership_cleanup(tmp_path, monkeypatch, record, rows)
    if mode in ("interrupted", "not-started", "late-network", "appeared", "residual", "historical-error"):
        with pytest.raises(ci.BootstrapError) as raised:
            ci.cleanup_session_resources(tmp_path)
        assert "private-marker" not in str(raised.value)
    else:
        assert not any(ci.cleanup_session_resources(tmp_path).values())
    assert calls == expected
    assert "private-marker" not in capsys.readouterr().out


@pytest.mark.parametrize("bad", [b'{"Type":"image","x":[1e999]}', b'{"Type":"image","x":NaN}',
                                 b'{"Type":"volume","Action":"mount","Actor":{"ID":"v","Attributes":{"container":" "}}}',
                                 b'{"Type":"container","Action":"create","Actor":{"ID":"--force","Attributes":{"name":"ocor-poc-demo"}}}'])
def test_ownership_event_rejected_before_deposit(tmp_path, monkeypatch, bad):
    import bootstrap_ci_environment as ci
    _, _, _, read = _recorder_fixture(tmp_path, monkeypatch, ())
    recorder = ci.SessionRecorder(tmp_path)
    recorder.observe([bytearray(bad)])
    with pytest.raises(ci.BootstrapError):
        recorder.finish()
    assert read()["capture"] == "INTERRUPTED"
    assert not any(read()["resources"].values())


@pytest.mark.parametrize("kind", ["container", "network"])
def test_ownership_event_binding(tmp_path, monkeypatch, kind):
    import json
    import bootstrap_ci_environment as ci
    _, _, _, read = _recorder_fixture(tmp_path, monkeypatch, ())
    recorder = ci.SessionRecorder(tmp_path)
    events = [
        dict(Type="volume", Action="mount", Actor=dict(ID="v", Attributes=dict(container="c"))),
        dict(Type="network", Action="create", Actor=dict(ID="n", Attributes=dict(name="kind"))),
        dict(Type="container", Action="start", Actor=dict(ID="c", Attributes=dict(name="ocor-poc-control-plane"))),
    ]
    expected = dict(containers={"c": "ocor-poc-control-plane"}, volumes=["v"], networks={"n": "kind"})
    assert ci.session_resources(events * 2) == expected
    recorder.observe([bytearray(json.dumps(e).encode()) for e in events + [
        dict(Type=kind, Action="create", Actor=dict(ID=kind[0], Attributes=dict(name="other")))]])
    with pytest.raises(ci.BootstrapError):
        recorder.finish()
    assert not any(read()["resources"].values())
    assert read()["capture"] == "INTERRUPTED"


@pytest.mark.parametrize("error", ["stream: ValueError", "Docker ownership observer ended unexpectedly"])
def test_ownership_unstarted_cannot_have_stream_errors(tmp_path, monkeypatch, error):
    import bootstrap_ci_environment as ci
    record = _ownership_input(tmp_path)
    rows = _ownership_observations(tmp_path)
    record.update(errors=[error], capture="NOT_STARTED", resources=rows[-1])
    calls = _ownership_cleanup(tmp_path, monkeypatch, record, rows)
    with pytest.raises(ci.BootstrapError, match="invalid ownership ledger"):
        ci.cleanup_session_resources(tmp_path)
    assert not calls


def test_ownership_combined_faults_retain_diagnosis(tmp_path, monkeypatch, capsys):
    import bootstrap_ci_environment as ci
    record = _ownership_input(tmp_path)
    record.update(capture="INTERRUPTED", errors=["event: ValueError"])
    rows = _ownership_observations(tmp_path)
    rows[1] = OSError("private-marker")
    calls = _ownership_cleanup(tmp_path, monkeypatch, record, rows)

    def fail(_, cmd, *args):
        calls.append(cmd)
        raise ci.BootstrapError("private-marker")

    monkeypatch.setattr(ci, "execute", fail)
    monkeypatch.setattr(ci, "owned_resources", lambda _: {})
    with pytest.raises(ci.BootstrapError) as raised:
        ci.teardown(tmp_path)
    assert calls == _OWNERSHIP_COMMANDS[:1]
    diagnostic = str(raised.value) + capsys.readouterr().out
    for reason in ("ownership capture failed", "owned test container teardown failed", "inventory"):
        assert reason in diagnostic
    assert "private-marker" not in diagnostic


@pytest.mark.parametrize("target", ["ledger", "marker", "directory"])
def test_ownership_rejects_nonregular_or_linked_inputs(tmp_path, monkeypatch, target):
    import bootstrap_ci_environment as ci
    calls = _ownership_cleanup(tmp_path, monkeypatch, _ownership_input(tmp_path), _ownership_observations(tmp_path))
    ledger = tmp_path / ".ocor/campaign-resources.json"
    if target == "marker":
        ledger.with_suffix(".incomplete").symlink_to(tmp_path / "absent")
    elif target == "ledger":
        ledger.symlink_to(ledger.rename(tmp_path / "other"))
    else:
        ledger.unlink()
        ledger.mkdir()
    with pytest.raises(ci.BootstrapError):
        ci.cleanup_session_resources(tmp_path)
    assert not calls


def test_ownership_permutation_and_duplicate_oracle():
    from itertools import permutations
    import bootstrap_ci_environment as ci

    events = [
        dict(Type="volume", Action="mount", Actor=dict(ID="v", Attributes=dict(container="c"))),
        dict(Type="volume", Action="mount", Actor=dict(ID="other", Attributes=dict(container="x"))),
        dict(Type="container", Action="create", Actor=dict(ID="x", Attributes=dict(name="foreign"))),
        dict(Type="container", Action="start", Actor=dict(ID="c", Attributes=dict(name="ocor-poc-control-plane"))),
        dict(Type="network", Action="create", Actor=dict(ID="n", Attributes=dict(name="kind"))),
    ]
    expected = dict(containers={"c": "ocor-poc-control-plane"}, volumes=["v"], networks={"n": "kind"})
    for order in permutations(events):
        assert ci.session_resources(list(order) * 2) == expected
        without_owner = [e for e in order if e["Actor"]["ID"] != "c"]
        assert ci.session_resources(without_owner) == dict(containers={}, volumes=[], networks={})


def test_ownership_removal_intersection_oracle(tmp_path, monkeypatch):
    from itertools import product
    import bootstrap_ci_environment as ci

    # The three bits specify initial presence, an event binding and
    # current presence. Only the pattern 011 grants removal.
    for states in product(range(8), repeat=3):
        record = _ownership_input(tmp_path)
        rows = [_ownership_input(tmp_path)["resources"] for _ in range(4)]
        expected = []
        for phase, (kind, key, bits) in enumerate(zip(("containers", "volumes", "networks"), "cvn", states)):
            if bits & 4:
                record["before_" + kind].append(key)
            if not bits & 2:
                record["resources"][kind].clear()
            if bits == 3:
                expected.append(_OWNERSHIP_COMMANDS[phase])
            for i, row in enumerate(rows):
                if not bits & 1 or (bits == 3 and i > phase):
                    row[kind].clear()
        with monkeypatch.context() as patch:
            calls = _ownership_cleanup(tmp_path, patch, record, rows)
            assert not any(ci.cleanup_session_resources(tmp_path).values()), states
            assert calls == expected, states


# REM-0073. Faults at the receiving boundary only, never service qualification.
_PROVISION_NAMES = (
    "terminusdb", "typedb", "fuseki", "opa-keycloak", "openbao", "spiffe-spire",
    "postgresql", "kafka", "qdrant", "temporal", "seaweedfs",
)
_PROVISION_AGENT = '{"agents":[{"id":{"trust_domain":"ocor.test","path":"/agent"},"extra":1}]}'
_PROVISION_SVID = '{"svids":[{"spiffe_id":"spiffe://ocor.test/ocor/control-plane","extra":{}}]}'


def _provision_report(names=_PROVISION_NAMES):
    return {"status": "PASS", "services": [
        {"service": name, "status": "READY", "detail": {"observations": [1.25]}} for name in names
    ]}


@pytest.fixture
def provision_probe(tmp_path, monkeypatch):
    import json
    import shutil
    import subprocess
    from contextlib import contextmanager
    from types import SimpleNamespace
    import bootstrap_ci_environment as ci
    from acquire_fuseki_archive import SOURCES, cache_info
    from bootstrap_development_environment import GENERATED_SECRET_KEYS

    source = Path(__file__).resolve().parents[2]
    for name in ("infra/services.lock.json", "infra/toolchain.lock.json", "infra/fuseki/Dockerfile"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, tmp_path / name)
    info = cache_info(tmp_path)
    archive = tmp_path / info["path"] / "apache-jena-fuseki.tar.gz"
    archive.parent.mkdir(parents=True)
    archive.touch()
    context = tmp_path / ".ocor/fuseki-build-test"
    context.mkdir()
    shutil.copyfile(tmp_path / "infra/fuseki/Dockerfile", context / "Dockerfile")
    acquisition = dict(cache="HIT", cache_key=info["key"], source=SOURCES[0], verified_sha512=info["sha512"])
    env = tmp_path / ".ocor/bootstrap.env"
    ca = tmp_path / ".ocor/spire"
    answers = {
        "image": "sha256:" + "a" * 64, "uid": "1000:1000", "token": "Token: synthetic-value\n",
        "top": "PID COMMAND\n41 java -Xms128m -Xmx1G\n", "flags": "size_t MaxHeapSize = 1073741824 {product}\n",
        "agent": _PROVISION_AGENT, "svid": _PROVISION_SVID, "health": json.dumps(_provision_report()),
    }
    answers["steps"] = json.dumps({"status": "PASS", "steps": [
        dict(step=name, result="ALREADY_INITIALIZED", detail={})
        for name in ("graph_databases", "openbao_paths", "opa_policy", "keycloak_realm", "spire_trust")
    ]})
    answers["fixtures"] = json.dumps({"status": "PASS", "fixtures": [
        dict(target=name, result="CREATED", operation_count=1, source_sha256="b"*64, verification_sha256="a"*64)
        for name in ("typedb", "terminusdb")
    ]})
    probe = SimpleNamespace(answers=answers, calls=[], stages=[], root=tmp_path, env=env, ca=ca,
                            acquisition=acquisition, context=context, fault=None, code={}, ci=ci)

    def invoke():
        return ci.provision(tmp_path, 600)

    def secrets(repository):
        ca.mkdir()
        for name in ("ca.key", "ca.crt"):
            (ca / name).write_text("synthetic-value\n")
        env.write_text("".join(f"{key}=synthetic-value\n" for key in GENERATED_SECRET_KEYS)
                       + f"OCOR_SPIRE_BOOTSTRAP_DIR={ca}\nOCOR_SPIRE_JOIN_TOKEN=bootstrap-pending\n")
        env.chmod(0o600)
        if probe.fault == "duplicate":
            env.write_text(env.read_text() + f"OCOR_SPIRE_BOOTSTRAP_DIR={ca}\n")
        if probe.fault == "link":
            (ca / "ca.key").unlink()
            (ca / "ca.key").symlink_to(ca / "ca.crt")
        return env

    @contextmanager
    def build(*args):
        yield context
        if probe.fault == "release":
            raise OSError("synthetic-value")

    def record(cmd, timeout):
        probe.calls.append(([arg.replace(str(tmp_path), "<repo>").replace(sys.executable, "<python>")
                             for arg in cmd], timeout))

    def command(cmd, *, cwd, timeout):
        record(cmd, timeout)
        stage = next((name for marker, name in (
            ("{{.Id}}", "image"), ("{{.Config.User}}", "uid"), ("generate", "token"),
            ("top", "top"), ("-XX:+PrintFlagsFinal", "flags"), ("list", "agent"),
            ("fetch", "svid"), ("--typed", "health"), ("pull", "pull"),
            ("deploy/bootstrap/init/initialize_services.py", "steps"),
            ("deploy/bootstrap/fixtures/load_fixtures.py", "fixtures"),
        ) if marker in cmd), "other")
        probe.stages.append(stage)
        if probe.fault == stage:
            raise OSError("synthetic-value")
        if probe.fault == "wait" and stage == "token":
            raise subprocess.TimeoutExpired(["synthetic-value"], 1)
        return subprocess.CompletedProcess(cmd, probe.code.get(stage, 0), answers.get(stage, ""), "")

    probe.invoke = invoke
    monkeypatch.setattr(ci, "run", command)
    monkeypatch.setattr(ci, "acquire", lambda *args, **kw: (archive, acquisition))
    monkeypatch.setattr(ci, "build_context", build)
    monkeypatch.setattr(ci, "execute_logged", lambda repo, cmd, label, timeout, log: record(cmd, timeout))
    monkeypatch.setattr(ci, "write_secret_file", secrets)
    monkeypatch.setattr(ci, "time", SimpleNamespace(monotonic=lambda: 0, sleep=lambda delay: None))
    return probe


def test_provision_response_parity(provision_probe):
    import hashlib
    import json
    p = provision_probe
    p.answers["health"] = json.dumps(_provision_report(reversed(_PROVISION_NAMES)))
    out = p.invoke()
    assert out["status"] == "PASS" and out["services"] == json.loads(p.answers["health"])
    assert out["fuseki_max_heap_bytes"] == 1073741824
    assert "OCOR_SPIRE_JOIN_TOKEN=synthetic-value\n" in p.env.read_text()
    # Ignore host-specific CA ownership changes. The remaining argv and deadlines
    # are from the unmodified provisioner with the same clock, paths and locks.
    calls = [call for call in p.calls if call[0][0] != "sudo"]
    assert hashlib.sha256(json.dumps(calls).encode()).hexdigest() == "219e4933b3ea93cfe2a953e992b50f03092796cb5bb70fa9781bf13aef162567"


@pytest.mark.parametrize("index", range(11))
@pytest.mark.parametrize("change", [*range(11), "omit", "extra", "DEGRADED", "UNREACHABLE", "NOT_PROVISIONED"])
def test_provision_response_matrix(provision_probe, index, change):
    import json
    p = provision_probe
    health = _provision_report()
    rows = health["services"]
    if isinstance(change, int):
        rows[index] = rows[change]
    elif change == "omit":
        del rows[index]
    elif change == "extra":
        rows.append(rows[index])
    else:
        rows[index]["status"] = change
    p.answers["health"] = json.dumps(health)
    if change == index:
        assert p.invoke()["services"] == health
    else:
        with pytest.raises(p.ci.BootstrapError):
            p.invoke()
    assert p.stages[-1] == "health"


@pytest.mark.parametrize("stage", ["agent", "svid", "health"])
@pytest.mark.parametrize("fragment", ["null", "[]", "false", "{}", '"x"', "{", '""', "1e999",
                                      "NaN", "Infinity", "-Infinity", '"\\ud800"', '{"x":1,"x":1}'])
def test_provision_response_json(provision_probe, stage, fragment):
    p = provision_probe
    if fragment in ("1e999", "NaN", "Infinity", "-Infinity", '"\\ud800"', '{"x":1,"x":1}'):
        p.answers[stage] = p.answers[stage].replace("{", '{"more":[' + fragment + '],', 1)
    else:
        p.answers[stage] = fragment
    with pytest.raises(p.ci.BootstrapError):
        p.invoke()
    assert p.stages[-1] == stage


@pytest.mark.parametrize("stage,value", [
    ("image", ""), ("image", "sha256:" + "a"*63), ("image", ("sha256:" + "a"*64 + "\n")*2),
    ("uid", "1000:1000\n1000:1000"), ("token", "Token:"), ("token", "Token:  \n"),
    ("token", "NotToken: x"), ("token", "Token: x\nToken: y"), ("token", "Token: x y"),
    ("flags", "MaxHeapSize = 1073741824.1"), ("flags", "MaxHeapSize = 1073741824\nMaxHeapSize = 1"),
    ("top", "java -Xms128m -Xmx1G\njava -Xms128m -Xmx1G"), ("agent", '{"agents":[null]}'),
    ("svid", '{"svids":[null]}'), ("svid", _PROVISION_SVID.replace("}]", "},null]")),
    ("svid", _PROVISION_SVID.replace("ocor.test", "wrong.test")),
    ("svid", _PROVISION_SVID.replace("}]", '},{"spiffe_id":false}]')),
    ("agent", _PROVISION_AGENT.replace("ocor.test", "other.test")),
    *(("agent", _PROVISION_AGENT.replace('"/agent"', val))
      for val in ("true", "1", '""', '"relative"', '"/../path"', '"/a//b"', '"/a%20b"', '"/a?"', '"/"')),
])
def test_provision_response_fields(provision_probe, stage, value):
    p = provision_probe
    p.answers[stage] = value
    with pytest.raises(p.ci.BootstrapError):
        p.invoke()
    assert p.stages[-1] == stage


@pytest.mark.parametrize("field,value", [
    ("status", "FAIL"), ("services", None), ("extra", True), ("row", False),
    ("row.detail", []), ("row.detail", None), ("row.service", "unexpected"),
    ("row.service", []), ("row.status", True), ("row.extra", "not-a-service-field"),
])
def test_provision_response_health_shape(provision_probe, field, value):
    import json
    p = provision_probe
    report = _provision_report()
    if field.startswith("row."):
        report["services"][-1][field[4:]] = value
    elif field == "row":
        report["services"][-1] = value
    else:
        report[field] = value
    p.answers["health"] = json.dumps(report)
    with pytest.raises(p.ci.BootstrapError):
        p.invoke()
    assert p.stages[-1] == "health"


@pytest.mark.parametrize("fault", ["image", "wait", "release", "duplicate", "link", "recipe", "copy",
                                   "digest", "profile", "lock", "bytes", "repeat", "nonzero", "boolean"])
def test_provision_response_faults(provision_probe, monkeypatch, fault):
    import json
    p = provision_probe
    p.fault = fault
    lock = p.root / "infra/services.lock.json"
    if fault == "recipe":
        target = p.root / "infra/fuseki/Dockerfile"
        target.write_text(target.read_text() + "\nFROM else\n")
    elif fault == "copy":
        (p.context / "Dockerfile").write_text("FROM else\n")
    elif fault == "digest":
        p.acquisition["verified_sha512"] = "0"*128
    elif fault == "profile":
        write = Path.write_text

        def truncate(path, text, *args, **kwargs):
            return write(path, text[:-4] if path.name == "ci-resources.yaml" else text, *args, **kwargs)

        monkeypatch.setattr(Path, "write_text", truncate)
    elif fault == "lock":
        data = json.loads(lock.read_text())
        data["services"].append(data["services"][0])
        lock.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    elif fault == "bytes":
        lock.write_bytes(b"\xff")
    elif fault == "repeat":
        p.code["svid"] = 1
    elif fault in ("nonzero", "boolean"):
        p.code["health"] = 1 if fault == "nonzero" else False
    with pytest.raises(p.ci.BootstrapError) as caught:
        p.invoke()
    assert "synthetic-value" not in str(caught.value)
    if fault == "repeat":
        assert p.stages.count("svid") == 5
    if fault not in ("nonzero", "boolean"):
        assert "health" not in p.stages


def test_provision_response_diagnostics(provision_probe, monkeypatch, capsys):
    import json
    p = provision_probe
    monkeypatch.setattr(p.ci, "root", lambda: p.root)
    monkeypatch.setattr(sys, "argv", ["bootstrap_ci_environment.py", "--execute"])
    p.code["health"] = 1
    assert p.ci.main() == 1
    first = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert first["status"] == "FAIL" and first["error"]
    p.env.unlink()
    import shutil
    shutil.rmtree(p.ca)

    def unavailable(*args):
        raise OSError("synthetic-value")

    monkeypatch.setattr(p.ci, "collect_stack_diagnostics", unavailable)
    assert p.ci.main() == 1
    capture = capsys.readouterr()
    assert "synthetic-value" not in capture.out + capture.err
    assert json.loads(capture.out.splitlines()[-1])["error"] == first["error"]


@pytest.mark.parametrize("stage,n", [("steps", 5), ("fixtures", 2)])
def test_provision_response_intermediate_oracle(provision_probe, tmp_path, stage, n):
    import json
    from copy import deepcopy
    p = provision_probe
    original = json.loads(p.answers[stage])
    assert len(original[stage]) == n
    for i in range(n):
        for j in range(n):
            doc = deepcopy(original)
            doc[stage][i] = doc[stage][j]
            p.answers[stage] = json.dumps(doc)
            if i == j:
                assert p.invoke()["status"] == "PASS"
            else:
                with pytest.raises(p.ci.BootstrapError):
                    p.invoke()
                assert p.stages[-1] == stage
            p.env.unlink()
            for item in p.ca.iterdir():
                item.unlink()
            p.ca.rmdir()


@pytest.mark.parametrize("stage,fault", [
    *((stage, fault) for stage in ("steps", "fixtures")
      for fault in ("duplicate", "FAIL", "DRIFT_DETECTED", "missing", "null", "wrong", "invalid")),
    ("fixtures", "count"), ("fixtures", "negative"), ("fixtures", "hash"), ("steps", "detail"),
])
def test_provision_response_intermediate(provision_probe, stage, fault):
    import json
    p = provision_probe
    result = json.loads(p.answers[stage])
    row = result[stage][-1]
    if fault == "FAIL":
        result["status"] = "FAIL"
    elif fault == "DRIFT_DETECTED":
        row["result"] = fault
    elif fault == "missing":
        result[stage].pop()
    elif fault == "null":
        result[stage][-1] = None
    elif fault == "wrong":
        row["step" if stage == "steps" else "target"] = []
    elif fault in ("count", "negative"):
        row["operation_count"] = False if fault == "count" else -1
    elif fault == "hash":
        row["verification_sha256"] = "x"*64
    elif fault == "detail":
        row["detail"] = []
    raw = json.dumps(result)
    if fault == "duplicate":
        raw = raw.replace("{", '{"status":"FAIL",', 1)
    if fault == "invalid":
        raw = raw[:-1]
    p.answers[stage] = raw
    with pytest.raises(p.ci.BootstrapError):
        p.invoke()
    assert p.stages[-1] == stage


@pytest.mark.parametrize("fault", ["ps", "stats", "logs", "bad-id", "duplicate", "control"])
def test_provision_response_diagnostic_reads(tmp_path, monkeypatch, fault):
    import subprocess
    import bootstrap_ci_environment as ci
    from bootstrap_development_environment import GENERATED_SECRET_KEYS

    (tmp_path / ".ocor").mkdir()
    env = tmp_path / ".ocor/bootstrap.env"
    env.write_text("".join(f"{key}=synthetic-value\n" for key in GENERATED_SECRET_KEYS)
                   + f"OCOR_SPIRE_BOOTSTRAP_DIR={tmp_path}/.ocor/spire\nOCOR_SPIRE_JOIN_TOKEN=bootstrap-pending\n")
    env.chmod(0o600)
    log = tmp_path / "output"
    calls = []

    def reply(cmd, **kwargs):
        calls.append(cmd[1])
        ids = {"bad-id": "not-an-id", "duplicate": "abc123abc123\nabc123abc123"}.get(fault, "abc123abc123")
        return subprocess.CompletedProcess(cmd, int(cmd[1] == fault),
                                           ids if cmd[1] == "ps" else "synthetic-value", "synthetic-value")

    monkeypatch.setattr(ci, "run", reply)
    if fault == "control":
        ci.collect_stack_diagnostics(tmp_path, log)
        assert calls == ["ps", "stats", "logs"]
        assert "[REDACTED]" in log.read_text()
    else:
        with pytest.raises(ci.BootstrapError):
            ci.collect_stack_diagnostics(tmp_path, log)
        assert calls[-1] == ("ps" if fault in ("bad-id", "duplicate") else fault)
    assert not log.exists() or "synthetic-value" not in log.read_text()


def test_provision_response_binary_recipe_roundtrip(tmp_path, capsys):
    import bootstrap_ci_environment as ci
    command = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes(range(256)))"]
    ci.execute_logged(tmp_path, command, "build", 5, "ci_fuseki_build.log")
    retained, = _retained_build_logs(capsys)
    assert retained.encode("utf-8", errors="surrogateescape") == bytes(range(256))


def test_redaction_inverse_fixture_ast():
    import ast
    import hashlib

    tree = ast.parse(Path(__file__).read_text())
    tree.body = tree.body[:238]
    fixture, = [n for n in tree.body if getattr(n, "name", "") == "stub_completed_campaign"]
    start = next(i for i, n in enumerate(fixture.body) if ast.unparse(n).startswith("env_file = "))
    end = next(i for i, n in enumerate(fixture.body) if ast.unparse(n).startswith("output = "))
    assert hashlib.sha256(ast.dump(ast.Module(body=fixture.body[start:end], type_ignores=[])).encode()).hexdigest() == (
        "46c5b957d0ffd703d6e8ec2189991c0d0a31bf76c151ed58e05dfddc557fb0db")
    fixture.body[start:end] = ast.parse(
        r'(tmp_path / ".ocor/bootstrap.env").write_text("OCOR_LOCAL_POSTGRES_PASSWORD=unit-private-value\n")'
    ).body
    assert sum(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "stub_completed_campaign"
               for n in ast.walk(tree)) == 12
    assert hashlib.sha256(ast.dump(tree).encode()).hexdigest() == (
        "49d721c517212909fe0e41d6e25c70c8153dc54bdff91f1ad6383f3122a696de")


def _redaction_setup(root, monkeypatch):
    output, json = stub_completed_campaign(root, monkeypatch, seconds=1)
    env = root / ".ocor/bootstrap.env"
    values = dict(line.split("=", 1) for line in env.read_text().splitlines())
    markers = [v for k, v in values.items() if k.endswith(("PASSWORD", "TOKEN"))]
    assert len(set(markers)) == 7
    return output, json, env, values, markers


def _redaction_bytes(output, capsys, markers):
    streams = capsys.readouterr()
    data = (streams.out + streams.err).encode() + b"".join(
        path.read_bytes() for path in output.rglob("*") if path.is_file())
    assert all(value.encode() not in data for value in markers)
    return streams.out


@pytest.mark.parametrize("fault", [*range(7), "valid", "no_exports", "empty", "extra", "duplicate",
                                   "missing", "utf8", "permission", "symlink", "hardlink", "directory",
                                   "read_error", "profile", "dsn", "spire", "parent_link"])
def test_redaction_entry(tmp_path, monkeypatch, capsys, fault):
    output, json, env, values, markers = _redaction_setup(tmp_path, monkeypatch)
    if isinstance(fault, int):
        del values[list(values)[fault]]
    elif fault == "empty":
        values[list(values)[0]] = ""
    elif fault == "extra":
        values["UNEXPECTED"] = markers[0]
    elif fault == "spire":
        values["OCOR_SPIRE_BOOTSTRAP_DIR"] += "-other"
    env.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
    if fault == "duplicate":
        env.write_text(env.read_text() + env.read_text().splitlines()[0] + "\n")
    elif fault == "missing":
        env.unlink()
    elif fault == "directory":
        env.unlink()
        env.mkdir()
    elif fault == "utf8":
        env.write_bytes(env.read_bytes() + b"\xff")
    elif fault == "permission":
        env.chmod(0o640)
    elif fault == "parent_link":
        env.parent.symlink_to(env.parent.rename(tmp_path / "elsewhere"), target_is_directory=True)
    elif fault in ("symlink", "hardlink"):
        target = env.rename(env.with_name("elsewhere"))
        (env.symlink_to if fault == "symlink" else env.hardlink_to)(target)
    elif fault == "read_error":
        original = Path.open

        def denied(path, *args, **kwargs):
            if path == env:
                raise PermissionError(markers[0])
            return original(path, *args, **kwargs)
        monkeypatch.setattr(Path, "open", denied)
    elif fault in ("profile", "dsn"):
        monkeypatch.setenv("OCOR_BOOTSTRAP_ENV" if fault == "profile" else "OCOR_LIVE_POSTGRES_DSN", markers[1])
    elif fault == "no_exports":
        monkeypatch.delenv("OCOR_BOOTSTRAP_ENV")
        monkeypatch.delenv("OCOR_LIVE_POSTGRES_DSN")
    launched = []
    launch = GUARD.subprocess.Popen

    def produce(*args, **kwargs):
        launched.append(True)
        kwargs["stdout"].write(" ".join(markers))
        return launch(*args, **kwargs)

    monkeypatch.setattr(GUARD.subprocess, "Popen", produce)
    ok = fault in ("valid", "no_exports")
    rc = GUARD.main()
    stdout = _redaction_bytes(output, capsys, markers)
    reply = json.loads(stdout)
    assert reply == json.loads((output / "campaign_result.json").read_bytes())
    assert launched == ([True] if ok else [])
    assert rc == int(not ok)
    assert reply["status"] == ("PASS" if ok else "FAIL")
    assert ("counts" in reply) == ok
    if ok:
        assert (output / "post_remediation_runtime.log").read_text().count("[REDACTED]") == 8


@pytest.mark.parametrize("fault", ["reorder", "swap", "replace", "combined", "during", "last"])
def test_redaction_snapshot(tmp_path, monkeypatch, capsys, fault):
    import os
    output, json, env, values, markers = _redaction_setup(tmp_path, monkeypatch)
    lines = env.read_text().splitlines()
    a, b = list(values)[:2]
    if fault == "reorder":
        lines.reverse()
    elif fault in ("swap", "combined"):
        # Identical sequence of values, different binding of the first two keys.
        lines[:2] = [b + "=" + values[a], a + "=" + values[b]]
    else:
        lines[0] += "-new"
    launch = GUARD.subprocess.Popen
    scrub = GUARD.redact_campaign_log
    replace = os.replace

    def change():
        env.write_text("\n".join(lines) + "\n")

    def producer(*args, **kwargs):
        process = launch(*args, **kwargs)
        kwargs["stdout"].write(" ".join(markers))
        if fault not in ("during", "last"):
            change()
        if fault == "combined":
            process.returncode = 1
        return process

    def cleanup(*args, **kwargs):
        if fault == "combined":
            raise OSError(markers[0])

    def redact_report(repo, path):
        scrub(repo, path)
        if fault == "during":
            change()

    def publish(source, target):
        replace(source, target)
        if fault == "last" and Path(target).name.endswith(".xml"):
            change()

    monkeypatch.setattr(GUARD.subprocess, "Popen", producer)
    monkeypatch.setattr(GUARD, "stop", cleanup)
    monkeypatch.setattr(GUARD, "redact_campaign_log", redact_report)
    monkeypatch.setattr(os, "replace", publish)
    rc = GUARD.main()
    reply = json.loads(_redaction_bytes(output, capsys, markers))
    ok = fault == "reorder"
    assert reply == json.loads((output / "campaign_result.json").read_bytes())
    assert rc == int(not ok)
    assert ("counts" in reply) == ok
    assert reply["status"] == ("PASS" if ok else "FAIL")


@pytest.mark.parametrize("fault", ["valid", "absent", "partial", "different", "no_binding", "launch"])
def test_redaction_observer(tmp_path, monkeypatch, capsys, fault):
    import hashlib
    import os
    from unittest.mock import Mock

    start = GUARD.start_health_observer
    output, json, env, values, markers = _redaction_setup(tmp_path, monkeypatch)
    output.mkdir()
    binding = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    before = dict(os.environ)
    new_env = {}

    def child(argv, **kwargs):
        assert all(value not in str(argv) for value in [*markers, binding])
        new_env.update(kwargs.get("env", {}))
        if fault == "launch":
            raise OSError(markers[0] + binding)
        return Mock()

    monkeypatch.setattr(GUARD.subprocess, "Popen", child)
    start(output, 2700)
    assert dict(os.environ) == before
    if fault != "launch":
        if fault == "absent":
            env.unlink()
        elif fault == "partial":
            env.write_text("\n".join(env.read_text().splitlines()[1:]) + "\n")
        elif fault == "different":
            a, b = list(values)[:2]
            values[a], values[b] = values[b], values[a]
            env.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
        for key in new_env.keys() - before.keys():
            if fault != "no_binding":
                monkeypatch.setenv(key, new_env[key])
        commands = []

        def docker(argv, **kwargs):
            assert binding not in os.environ.values()
            commands.append(argv[1])
            raise OSError(markers[0])

        monkeypatch.setattr(GUARD.subprocess, "Popen", docker)
        monkeypatch.setattr(GUARD.threading, "Thread", Mock())
        monkeypatch.setattr(GUARD.signal, "signal", Mock())
        assert GUARD.run_health_observer(output, 5, 1) == 0
        assert commands == (["events"] if fault == "valid" else [])
        if fault == "valid":
            assert "[REDACTED]" in (output / "health-observer.jsonl").read_text()
        else:
            assert not (output / "health-observer.jsonl").exists()
    _redaction_bytes(output, capsys, [*markers, binding])
    assert (output / "health-observer-status.json").is_file()


@pytest.mark.parametrize("stage", ["before", "during"])
def test_redaction_observer_change_after_start(tmp_path, monkeypatch, capsys, stage):
    import hashlib
    from unittest.mock import Mock

    output, json, env, values, markers = _redaction_setup(tmp_path, monkeypatch)
    binding = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    monkeypatch.setenv("OCOR_HEALTH_REDACTION_BINDING", binding)
    monkeypatch.setattr(GUARD.threading, "Thread", Mock())
    monkeypatch.setattr(GUARD.signal, "signal", Mock())
    original = GUARD.HealthJournal
    journals = []
    calls = []

    def journal(*args, **kwargs):
        journals.append(original(*args, **kwargs))
        return journals[0]

    def change():
        env.write_text(env.read_text().replace(markers[0], "synthetic-replacement"))

    def command(argv):
        if argv[1] == "logs":
            calls.append(argv[1])
            change()
        return dict(output="synthetic-replacement", exit_code=0, truncated=False) if argv[1] == "logs" else (
            dict(output="", exit_code=0, truncated=False))

    def event(*args, **kwargs):
        if stage == "before":
            change()
        GUARD.observe_health_event(health_event(), journals[0])
        raise OSError("end")

    monkeypatch.setattr(GUARD, "HealthJournal", journal)
    monkeypatch.setattr(GUARD, "health_command", command)
    monkeypatch.setattr(GUARD.subprocess, "Popen", event)
    assert GUARD.run_health_observer(output, 5, 1) == 0
    _redaction_bytes(output, capsys, [*markers, binding, "synthetic-replacement"])
    assert calls == ([] if stage == "before" else ["logs"])
    assert json.loads((output / "health-observer-status.json").read_bytes())["error"] == "observer unavailable"


def test_redaction_binding_oracle(tmp_path, monkeypatch):
    """Exhaust orderings, first-read subsets and transpositions of the CI map."""
    import hashlib
    import itertools
    import bootstrap_ci_environment as ci

    _, json, env, values, _ = _redaction_setup(tmp_path, monkeypatch)
    expected = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    for order in itertools.permutations(values.items()):
        assert GUARD._binding(dict(order)) == expected
    for a, b in itertools.combinations(values, 2):
        changed = dict(values)
        changed[a], changed[b] = changed[b], changed[a]
        assert GUARD._binding(changed) != expected
    for n in range(len(values) + 1):
        for subset in itertools.combinations(values, n):
            env.write_text("".join(f"{key}={values[key]}\n" for key in subset))
            if n == len(values):
                assert GUARD._redaction_inputs(tmp_path) == ci._credentials(tmp_path, env) == values
            else:
                with pytest.raises(ci.BootstrapError):
                    ci._credentials(tmp_path, env)
                with pytest.raises(RuntimeError):
                    GUARD._redaction_inputs(tmp_path)


_LOCK_TOOL_IDS = ("docker", "git", "github-cli", "java", "node", "python", "ruff", "typescript", "uv")
_LOCK_SERVICE_IDS = (
    "fuseki", "kafka", "keycloak", "opa", "openbao", "postgresql", "qdrant", "seaweedfs",
    "spire-agent", "spire-server", "temporal", "temporal-admin-tools", "terminusdb", "typedb",
)
_LOCK_REPRO_VARIANTS = (
    "original", "missing", "utf8", "syntax", "root", "empty", "id", "excess",
    "duplicate", "surrogate", "nan", "infinity", "negative-infinity",
)


def _lock_source_root():
    return Path(__file__).resolve().parents[2]


def _lock_canonical_bytes(doc):
    import json
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _lock_write_doc(path, doc):
    path.write_bytes(_lock_canonical_bytes(doc))


def _lock_load_docs(root):
    import json
    return {name: json.loads((root / f"infra/{name}.lock.json").read_text(encoding="utf-8"))
            for name in ("toolchain", "services")}


def _lock_snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes()
            for path in sorted((root / "infra").rglob("*")) if path.is_file()}


def _lock_reset_copy(root):
    import shutil
    source = _lock_source_root()
    for name in ("infra/toolchain.lock.json", "infra/services.lock.json", "infra/fuseki/Dockerfile"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, root / name)


@pytest.fixture
def lock_probe(tmp_path, monkeypatch):
    import shutil
    import subprocess
    from types import SimpleNamespace
    import bootstrap_ci_environment as ci
    source = _lock_source_root()
    for name in ("infra/toolchain.lock.json", "infra/services.lock.json", "infra/fuseki/Dockerfile"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, tmp_path / name)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, timeout=10)
    monkeypatch.setattr(ci, "root", lambda: tmp_path)
    return SimpleNamespace(root=tmp_path, ci=ci, docs=_lock_load_docs(tmp_path),
                           toolchain=tmp_path / "infra/toolchain.lock.json",
                           services=tmp_path / "infra/services.lock.json",
                           recipe=tmp_path / "infra/fuseki/Dockerfile")


def _lock_prepare_reproduction(root, name, variant):
    import copy
    import json
    source = _lock_source_root()
    for lock_name in ("toolchain", "services"):
        (root / f"infra/{lock_name}.lock.json").write_bytes(
            (source / f"infra/{lock_name}.lock.json").read_bytes())
    (root / "infra/fuseki/Dockerfile").write_bytes((source / "infra/fuseki/Dockerfile").read_bytes())
    path = root / f"infra/{name}.lock.json"
    original = (source / f"infra/{name}.lock.json").read_bytes()
    key = "tools" if name == "toolchain" else "services"
    data = json.loads(original)
    if variant == "empty":
        data[key] = []
    elif variant == "id":
        data[key][0]["id"] = 42
    elif variant == "excess":
        data["extra"] = 1
    elif variant == "duplicate":
        data[key].append(copy.deepcopy(data[key][0]))
    elif variant == "surrogate":
        data[key][0]["license"] = "\ud800"
    elif variant in ("nan", "infinity", "negative-infinity"):
        target = data[key][0]
        if name == "services":
            target = target["build"]
            field = "output_image"
        else:
            field = "version_pattern"
        target[field] = float(variant.replace("negative-", "-"))
    if variant == "original":
        assert _lock_canonical_bytes(data) == original
        path.write_bytes(original)
    elif variant == "missing":
        path.unlink()
    elif variant == "utf8":
        path.write_bytes(b"\xff")
    elif variant == "syntax":
        path.write_bytes(b"{")
    elif variant == "root":
        path.write_bytes(b"[]\n")
    else:
        path.write_bytes(_lock_canonical_bytes(data))
    return path


def _lock_check_only(probe, monkeypatch, capsys):
    import json
    import sys as _sys
    monkeypatch.setattr(_sys, "argv", ["bootstrap_ci_environment.py"])
    code = probe.ci.main()
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    return code, json.loads(lines[-1]), captured


@pytest.mark.parametrize("lock", ("toolchain", "services"))
@pytest.mark.parametrize("variant", _LOCK_REPRO_VARIANTS)
def test_lock_cli_entry_matrix(lock_probe, monkeypatch, capsys, lock, variant):
    path = _lock_prepare_reproduction(lock_probe.root, lock, variant)
    before = _lock_snapshot(lock_probe.root)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert _lock_snapshot(lock_probe.root) == before
    if variant == "original":
        assert code == 0 and reply == {"mode": "CHECK_ONLY", "status": "PASS", "errors": []}
    else:
        assert code == 1 and reply["status"] == "FAIL" and reply["mode"] == "CHECK_ONLY"
        assert reply["errors"] and all(isinstance(item, str) and item for item in reply["errors"])
        assert "ud800" not in captured.out + captured.err
    if path.exists():
        assert path.is_file()


def test_lock_reproduction_digest(lock_probe):
    import hashlib
    import subprocess
    import sys
    script = _lock_source_root() / "scripts/bootstrap_ci_environment.py"
    outputs = []
    for _ in range(2):
        lines = []
        for name in ("toolchain", "services"):
            for variant in _LOCK_REPRO_VARIANTS:
                _lock_prepare_reproduction(lock_probe.root, name, variant)
                result = subprocess.run([sys.executable, str(script)], cwd=lock_probe.root,
                                        capture_output=True, timeout=20)
                assert b"Traceback" not in result.stderr
                assert result.stdout, f"{name} {variant} produced no JSON"
                import json
                status = json.loads(result.stdout)["status"]
                marker = "TRACEBACK" if b"Traceback" in result.stderr else "-"
                lines.append(f"{name} {variant} {result.returncode} {status} {marker}")
        outputs.append("\n".join(lines).encode() + b"\n")
    assert outputs[0] == outputs[1]
    text = outputs[0].decode()
    assert text.count(" 0 PASS -") == 2
    assert text.count(" 1 FAIL -") == 24
    assert "NO_JSON" not in text and "TRACEBACK" not in text
    unsigned = hashlib.sha256(outputs[0]).hexdigest()
    assert len(unsigned) == 64


@pytest.mark.parametrize("lock", ("toolchain", "services"))
@pytest.mark.parametrize("variant", [v for v in _LOCK_REPRO_VARIANTS if v != "original"])
def test_lock_execute_rejects_before_any_command(lock_probe, monkeypatch, lock, variant):
    calls = []
    _lock_prepare_reproduction(lock_probe.root, lock, variant)

    def docker(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Docker must not run before lock admission")

    monkeypatch.setattr(lock_probe.ci, "run", docker)
    with pytest.raises(lock_probe.ci.BootstrapError) as caught:
        lock_probe.ci.provision(lock_probe.root, 600)
    assert "lock" in str(caught.value).lower()
    assert calls == []


def _lock_mutate_doc(docs, lock, case):
    import copy
    toolchain = docs["toolchain"]
    services = docs["services"]
    tools = toolchain["tools"]
    servs = services["services"]
    if lock == "toolchain":
        if case == "schema_version_type":
            toolchain["schema_version"] = 1
        elif case == "schema_version_value":
            toolchain["schema_version"] = "2.0"
        elif case == "architecture_type":
            toolchain["architecture"] = 0
        elif case == "architecture_value":
            toolchain["architecture"] = "aarch64"
        elif case == "acquired_at_type":
            toolchain["acquired_at"] = 123
        elif case == "acquired_at_value":
            toolchain["acquired_at"] = "not-a-time"
        elif case == "root_missing_tools":
            toolchain.pop("tools")
        elif case == "root_extra":
            toolchain["extra"] = 1
        elif case == "tools_not_list":
            toolchain["tools"] = {}
        elif case == "tools_empty":
            toolchain["tools"] = []
        elif case == "tool_not_object":
            tools[0] = None
        elif case == "tool_missing_integrity":
            tools[0].pop("integrity")
        elif case == "tool_extra_field":
            tools[0]["extra"] = "x"
        elif case == "tool_id_type":
            tools[0]["id"] = 42
        elif case == "tool_id_pattern":
            tools[0]["id"] = "Bad_Id"
        elif case == "tool_duplicate_id":
            tools[1]["id"] = "docker"
        elif case == "tool_duplicate_entry":
            tools.append(copy.deepcopy(tools[0]))
        elif case == "tool_version_type":
            tools[0]["version"] = 2
        elif case == "tool_version_empty":
            tools[0]["version"] = ""
        elif case == "tool_license_type":
            tools[0]["license"] = None
        elif case == "tool_license_empty":
            tools[0]["license"] = ""
        elif case == "tool_official_source_int":
            tools[0]["official_source"] = 1
        elif case == "tool_official_source_false":
            tools[0]["official_source"] = False
        elif case == "tool_official_source_str":
            tools[0]["official_source"] = "true"
        elif case == "tool_source_file":
            tools[0]["source"] = "file:///tmp/tool"
        elif case == "tool_source_type":
            tools[0]["source"] = 5
        elif case == "tool_integrity_type":
            tools[0]["integrity"] = 123
        elif case == "tool_integrity_short":
            tools[0]["integrity"] = "a" * 63
        elif case == "tool_integrity_upper":
            tools[0]["integrity"] = "A" * 64
        elif case == "tool_provider_unknown":
            tools[0]["provider"] = "cloud"
        elif case == "tool_provider_type":
            tools[0]["provider"] = 1
        elif case == "tool_provider_missing":
            tools[0].pop("provider")
        elif case == "container_image_mismatch":
            tools[3]["container_image"] = "other/image@sha256:" + "b" * 64
        elif case == "container_image_type":
            tools[3]["container_image"] = 5
        elif case == "container_image_format":
            tools[3]["container_image"] = "eclipse-temurin:21"
        elif case == "container_version_env_type":
            tools[3]["version_env"] = 5
        elif case == "container_version_env_pattern":
            tools[3]["version_env"] = "java_version"
        elif case == "host_command_type":
            tools[0]["command"] = 5
        elif case == "host_command_pattern":
            tools[0]["command"] = "has space"
        elif case == "host_version_args_type":
            tools[0]["version_args"] = "--version"
        elif case == "host_version_args_empty":
            tools[0]["version_args"] = []
        elif case == "host_version_args_item_type":
            tools[0]["version_args"] = [1]
        elif case == "host_version_args_item_bool":
            tools[0]["version_args"] = [True]
        elif case == "host_version_pattern_type":
            tools[0]["version_pattern"] = 1
        elif case == "host_version_pattern_empty":
            tools[0]["version_pattern"] = ""
        elif case == "host_version_pattern_invalid":
            tools[0]["version_pattern"] = "("
        elif case == "container_extra_command":
            tools[3]["command"] = "java"
        elif case == "host_extra_image":
            tools[0]["container_image"] = "x@sha256:" + "a" * 64
        elif case == "tool_version_args_nan":
            tools[0]["version_args"] = [float("nan")]
        elif case == "tool_version_pattern_nan":
            tools[0]["version_pattern"] = float("inf")
        else:
            raise AssertionError(case)
    else:
        if case == "schema_version_type":
            services["schema_version"] = 1
        elif case == "schema_version_value":
            services["schema_version"] = "2.0"
        elif case == "architecture_type":
            services["architecture"] = 0
        elif case == "architecture_value":
            services["architecture"] = "aarch64"
        elif case == "acquired_at_type":
            services["acquired_at"] = 123
        elif case == "acquired_at_value":
            services["acquired_at"] = "not-a-time"
        elif case == "root_missing_services":
            services.pop("services")
        elif case == "root_extra":
            services["extra"] = 1
        elif case == "services_not_list":
            services["services"] = {}
        elif case == "services_empty":
            services["services"] = []
        elif case == "service_not_object":
            servs[0] = None
        elif case == "service_missing_license":
            servs[0].pop("license")
        elif case == "service_extra_field":
            servs[0]["extra"] = "x"
        elif case == "service_id_type":
            servs[0]["id"] = 42
        elif case == "service_id_pattern":
            servs[0]["id"] = "Bad_Id"
        elif case == "service_duplicate_id":
            servs[1]["id"] = "fuseki"
        elif case == "service_duplicate_entry":
            servs.append(copy.deepcopy(servs[0]))
        elif case == "service_version_type":
            servs[0]["version"] = 2
        elif case == "service_version_empty":
            servs[0]["version"] = ""
        elif case == "service_license_type":
            servs[0]["license"] = None
        elif case == "service_license_empty":
            servs[0]["license"] = ""
        elif case == "service_official_source_int":
            servs[0]["official_source"] = 1
        elif case == "service_official_source_false":
            servs[0]["official_source"] = False
        elif case == "service_source_file":
            servs[0]["source"] = "file:///tmp/service"
        elif case == "service_source_type":
            servs[0]["source"] = 5
        elif case == "service_image_type":
            servs[1]["image"] = 5
        elif case == "service_image_format":
            servs[1]["image"] = "postgres:16"
        elif case == "service_both_image_build":
            servs[1]["build"] = copy.deepcopy(servs[0]["build"])
        elif case == "service_neither_image_build":
            servs[1].pop("image")
        elif case == "service_build_not_object":
            servs[0]["build"] = "x"
        elif case == "build_missing_field":
            servs[0]["build"].pop("source_sha512")
        elif case == "build_extra_field":
            servs[0]["build"]["extra"] = 1
        elif case == "build_base_image_type":
            servs[0]["build"]["base_image"] = 5
        elif case == "build_base_image_format":
            servs[0]["build"]["base_image"] = "eclipse-temurin:21"
        elif case == "build_dockerfile_type":
            servs[0]["build"]["dockerfile"] = 5
        elif case == "build_dockerfile_format":
            servs[0]["build"]["dockerfile"] = "../Dockerfile"
        elif case == "build_output_image_type":
            servs[0]["build"]["output_image"] = 5
        elif case == "build_output_image_format":
            servs[0]["build"]["output_image"] = "UPPER/image:tag"
        elif case == "build_output_sha256_type":
            servs[0]["build"]["output_sha256"] = 5
        elif case == "build_output_sha256_short":
            servs[0]["build"]["output_sha256"] = "a" * 63
        elif case == "build_output_sha256_upper":
            servs[0]["build"]["output_sha256"] = "A" * 64
        elif case == "build_source_sha512_type":
            servs[0]["build"]["source_sha512"] = 5
        elif case == "build_source_sha512_short":
            servs[0]["build"]["source_sha512"] = "a" * 127
        elif case == "build_source_sha512_upper":
            servs[0]["build"]["source_sha512"] = "A" * 128
        elif case == "build_output_image_nan":
            servs[0]["build"]["output_image"] = float("nan")
        elif case == "build_extra_nested":
            servs[0]["build"]["output_image"] = ["x"]
        else:
            raise AssertionError(case)

_LOCK_STRICT_CASES = tuple(
    ("toolchain", name) for name in (
        "schema_version_type", "schema_version_value", "architecture_type", "architecture_value",
        "acquired_at_type", "acquired_at_value", "root_missing_tools", "root_extra",
        "tools_not_list", "tools_empty", "tool_not_object", "tool_missing_integrity",
        "tool_extra_field", "tool_id_type", "tool_id_pattern", "tool_duplicate_id",
        "tool_duplicate_entry", "tool_version_type", "tool_version_empty", "tool_license_type",
        "tool_license_empty", "tool_official_source_int", "tool_official_source_false",
        "tool_official_source_str", "tool_source_file", "tool_source_type",
        "tool_integrity_type", "tool_integrity_short", "tool_integrity_upper",
        "tool_provider_unknown", "tool_provider_type", "tool_provider_missing",
        "container_image_mismatch", "container_image_type", "container_image_format",
        "container_version_env_type", "container_version_env_pattern", "host_command_type",
        "host_command_pattern", "host_version_args_type", "host_version_args_empty",
        "host_version_args_item_type", "host_version_args_item_bool", "host_version_pattern_type",
        "host_version_pattern_empty", "host_version_pattern_invalid", "container_extra_command",
        "host_extra_image", "tool_version_args_nan", "tool_version_pattern_nan",
    )
) + tuple(
    ("services", name) for name in (
        "schema_version_type", "schema_version_value", "architecture_type", "architecture_value",
        "acquired_at_type", "acquired_at_value", "root_missing_services", "root_extra",
        "services_not_list", "services_empty", "service_not_object", "service_missing_license",
        "service_extra_field", "service_id_type", "service_id_pattern", "service_duplicate_id",
        "service_duplicate_entry", "service_version_type", "service_version_empty",
        "service_license_type", "service_license_empty", "service_official_source_int",
        "service_official_source_false", "service_source_file", "service_source_type",
        "service_image_type", "service_image_format", "service_both_image_build",
        "service_neither_image_build", "service_build_not_object", "build_missing_field",
        "build_extra_field", "build_base_image_type", "build_base_image_format",
        "build_dockerfile_type", "build_dockerfile_format", "build_output_image_type",
        "build_output_image_format", "build_output_sha256_type", "build_output_sha256_short",
        "build_output_sha256_upper", "build_source_sha512_type", "build_source_sha512_short",
        "build_source_sha512_upper", "build_output_image_nan", "build_extra_nested",
    )
)


@pytest.mark.parametrize("lock,case", _LOCK_STRICT_CASES)
def test_lock_strict_document_mutations(lock_probe, monkeypatch, capsys, lock, case):
    import copy
    docs = copy.deepcopy(lock_probe.docs)
    _lock_mutate_doc(docs, lock, case)
    _lock_write_doc(lock_probe.toolchain, docs["toolchain"])
    _lock_write_doc(lock_probe.services, docs["services"])
    before = _lock_snapshot(lock_probe.root)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert code == 1 and reply["mode"] == "CHECK_ONLY" and reply["status"] == "FAIL"
    assert reply["errors"] and all(isinstance(item, str) and item for item in reply["errors"])
    assert _lock_snapshot(lock_probe.root) == before


_LOCK_RAW_CASES = (
    "indent4", "compact", "no_trailing_newline", "extra_trailing_newline",
    "unsorted_keys", "bom", "duplicate_root_key", "duplicate_nested_key",
    "nan_literal", "infinity_literal", "lone_surrogate", "control_char",
    "trailing_document", "nested_bad_type",
)


def _lock_raw_bytes(root, lock, case):
    import json
    source = _lock_source_root()
    original = (source / f"infra/{lock}.lock.json").read_bytes()
    doc = json.loads(original)
    canonical = _lock_canonical_bytes(doc)
    if case == "indent4":
        return (json.dumps(doc, indent=4, sort_keys=True) + "\n").encode()
    if case == "compact":
        return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    if case == "no_trailing_newline":
        return canonical[:-1]
    if case == "extra_trailing_newline":
        return canonical + b"\n"
    if case == "unsorted_keys":
        return json.dumps({k: doc[k] for k in reversed(list(doc))}, indent=2).encode() + b"\n"
    if case == "bom":
        return b"\xef\xbb\xbf" + canonical
    if case == "duplicate_root_key":
        return canonical.replace(b'{\n  "acquired_at"', b'{\n  "schema_version": "1.0",\n  "acquired_at"', 1)
    if case == "duplicate_nested_key":
        if lock == "toolchain":
            return canonical.replace(b'"id": "docker"', b'"id": "docker",\n      "id": "docker"', 1)
        return canonical.replace(b'"id": "fuseki"', b'"id": "fuseki",\n      "id": "fuseki"', 1)
    if case == "nan_literal":
        if lock == "toolchain":
            return canonical.replace(b'"version": "29.7.2"', b'"version": NaN', 1)
        return canonical.replace(b'"version": "6.2.0"', b'"version": NaN', 1)
    if case == "infinity_literal":
        if lock == "toolchain":
            return canonical.replace(b'"version": "29.7.2"', b'"version": Infinity', 1)
        return canonical.replace(b'"version": "6.2.0"', b'"version": Infinity', 1)
    if case == "lone_surrogate":
        return canonical.replace(b'"license": "Apache-2.0"',
                                 b'"license": "Apache-2.0\\ud800"', 1)
    if case == "control_char":
        return canonical.replace(b'"license": "Apache-2.0"',
                                 b'"license": "Apache-2.0\nX"', 1)
    if case == "trailing_document":
        return canonical + b"{}\n"
    if case == "nested_bad_type":
        if lock == "toolchain":
            return canonical.replace(b'"--version"', b'{"x": 1}', 1)
        return canonical.replace(b'"output_image": "ocor/jena-fuseki:6.2.0"',
                                 b'"output_image": ["ocor/jena-fuseki:6.2.0"]', 1)
    raise AssertionError(case)


@pytest.mark.parametrize("lock", ("toolchain", "services"))
@pytest.mark.parametrize("case", _LOCK_RAW_CASES)
def test_lock_nested_json_and_canonical_failures(lock_probe, monkeypatch, capsys, lock, case):
    _lock_prepare_reproduction(lock_probe.root, lock, "original")
    path = lock_probe.root / f"infra/{lock}.lock.json"
    path.write_bytes(_lock_raw_bytes(lock_probe.root, lock, case))
    before = _lock_snapshot(lock_probe.root)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert code == 1 and reply["status"] == "FAIL" and reply["mode"] == "CHECK_ONLY"
    assert "ud800" not in captured.out + captured.err
    assert _lock_snapshot(lock_probe.root) == before


@pytest.mark.parametrize("lock", ("toolchain", "services"))
def test_lock_accepts_valid_unicode_scalar(lock_probe, monkeypatch, capsys, lock):
    _lock_prepare_reproduction(lock_probe.root, lock, "original")
    source = _lock_source_root()
    canonical = (source / f"infra/{lock}.lock.json").read_bytes()
    if lock == "toolchain":
        raw = canonical.replace(b'"license": "Apache-2.0"',
                                b'"license": "Apache-2.0\\ud83d\\ude00"', 1)
    else:
        raw = canonical.replace(b'"license": "Apache-2.0"',
                                b'"license": "Apache-2.0\\ud83d\\ude00"', 1)
    (lock_probe.root / f"infra/{lock}.lock.json").write_bytes(raw)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert code == 0 and reply["status"] == "PASS" and reply["errors"] == []


def test_lock_identity_oracle(lock_probe, monkeypatch, capsys):
    import copy
    import random
    base = {lock: _lock_load_docs(lock_probe.root)[lock] for lock in ("toolchain", "services")}
    assert tuple(item["id"] for item in base["toolchain"]["tools"]) == _LOCK_TOOL_IDS
    assert tuple(item["id"] for item in base["services"]["services"]) == _LOCK_SERVICE_IDS

    def verdict(docs):
        _lock_write_doc(lock_probe.toolchain, docs["toolchain"])
        _lock_write_doc(lock_probe.services, docs["services"])
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert "Traceback" not in captured.out + captured.err
        return code, reply

    def fresh():
        return copy.deepcopy(base)

    rng = random.Random(20261216)
    for lock, key, ids in (("toolchain", "tools", _LOCK_TOOL_IDS),
                           ("services", "services", _LOCK_SERVICE_IDS)):
        for order in (list(reversed(ids)),
                      ids[1:] + ids[:1],
                      ids[len(ids) // 2:] + ids[:len(ids) // 2],
                      *[rng.sample(ids, len(ids)) for _ in range(4)]):
            docs = fresh()
            by_id = {item["id"]: item for item in docs[lock][key]}
            docs[lock][key] = [copy.deepcopy(by_id[name]) for name in order]
            code, reply = verdict(docs)
            assert code == 0 and reply["status"] == "PASS" and reply["errors"] == []
    for lock, key, ids in (("toolchain", "tools", _LOCK_TOOL_IDS),
                           ("services", "services", _LOCK_SERVICE_IDS)):
        for position in range(len(ids)):
            docs = fresh()
            docs[lock][key].pop(position)
            code, reply = verdict(docs)
            assert code == 1 and reply["status"] == "FAIL"
            docs = fresh()
            docs[lock][key][position]["id"] = "synthetic-replacement"
            code, reply = verdict(docs)
            assert code == 1 and reply["status"] == "FAIL"
            docs = fresh()
            replacement = "kafka" if lock == "toolchain" else "docker"
            docs[lock][key][position]["id"] = replacement
            code, reply = verdict(docs)
            assert code == 1 and reply["status"] == "FAIL"
        docs = fresh()
        docs[lock][key].append(copy.deepcopy(docs[lock][key][0]))
        code, reply = verdict(docs)
        assert code == 1 and reply["status"] == "FAIL"


@pytest.mark.parametrize("stage", (
    "validate_valid_change", "validate_invalid_change",
    "admission_then_services_change", "admission_then_recipe_change",
    "direct_recipe_mismatch", "provision_reread_change",
    "provision_after_recipe_change",
))
def test_lock_variation_between_reads(lock_probe, monkeypatch, capsys, stage):
    ci = lock_probe.ci
    if stage == "validate_valid_change":
        original = ci.validate_locks
        def changed(repository):
            docs = _lock_load_docs(lock_probe.root)
            docs["services"]["services"].reverse()
            _lock_write_doc(lock_probe.services, docs["services"])
            errors = original(repository)
            assert errors == []
            return errors
        monkeypatch.setattr(ci, "validate_locks", changed)
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert "Traceback" not in captured.out + captured.err
        assert code == 1 and reply["status"] == "FAIL"
    elif stage == "validate_invalid_change":
        original = ci.validate_locks
        def corrupt(repository):
            lock_probe.toolchain.write_bytes(b"{")
            return original(repository)
        monkeypatch.setattr(ci, "validate_locks", corrupt)
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert "Traceback" not in captured.out + captured.err
        assert code == 1 and reply["status"] == "FAIL"
    elif stage == "admission_then_services_change":
        original = ci._admit_locks
        def change(repository):
            admitted = original(repository)
            docs = _lock_load_docs(lock_probe.root)
            docs["services"]["services"].reverse()
            _lock_write_doc(lock_probe.services, docs["services"])
            return admitted
        monkeypatch.setattr(ci, "_admit_locks", change)
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert "Traceback" not in captured.out + captured.err
        assert code == 1 and reply["status"] == "FAIL"
    elif stage == "admission_then_recipe_change":
        original = ci._admit_locks
        def change(repository):
            admitted = original(repository)
            lock_probe.recipe.write_text("FROM scratch\n", encoding="utf-8")
            return admitted
        monkeypatch.setattr(ci, "_admit_locks", change)
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert "Traceback" not in captured.out + captured.err
        assert code == 1 and reply["status"] == "FAIL"
    elif stage == "direct_recipe_mismatch":
        docs = _lock_load_docs(lock_probe.root)
        docs["services"]["services"].reverse()
        wrong = _lock_canonical_bytes(docs["services"])
        with pytest.raises(ci.BootstrapError):
            ci._recipe(lock_probe.root, wrong)
    elif stage in ("provision_reread_change", "provision_after_recipe_change"):
        original = ci._admit_locks
        calls = []
        def change(repository):
            admitted = original(repository)
            docs = _lock_load_docs(lock_probe.root)
            docs["services"]["services"].reverse()
            _lock_write_doc(lock_probe.services, docs["services"])
            return admitted
        monkeypatch.setattr(ci, "_admit_locks", change)
        if stage == "provision_after_recipe_change":
            original_recipe = ci._admit_recipe
            def recipe_change(repository, admitted):
                result = original_recipe(repository, admitted)
                docs = _lock_load_docs(lock_probe.root)
                docs["services"]["services"].reverse()
                _lock_write_doc(lock_probe.services, docs["services"])
                return result
            monkeypatch.setattr(ci, "_admit_recipe", recipe_change)
        monkeypatch.setattr(ci, "run", lambda *a, **kw: calls.append((a, kw)))
        with pytest.raises(ci.BootstrapError) as caught:
            ci.provision(lock_probe.root, 600)
        assert "lock" in str(caught.value).lower()
        assert calls == []


@pytest.mark.parametrize("fault", (
    "missing_toolchain", "missing_services", "missing_recipe", "directory_toolchain",
    "directory_recipe", "symlink_toolchain", "symlink_services", "hardlink_toolchain",
    "oserror_read",
))
def test_lock_unavailable_inputs(lock_probe, monkeypatch, capsys, fault):
    ci = lock_probe.ci
    if fault == "missing_toolchain":
        lock_probe.toolchain.unlink()
    elif fault == "missing_services":
        lock_probe.services.unlink()
    elif fault == "missing_recipe":
        lock_probe.recipe.unlink()
    elif fault == "directory_toolchain":
        lock_probe.toolchain.unlink()
        lock_probe.toolchain.mkdir()
    elif fault == "directory_recipe":
        lock_probe.recipe.unlink()
        lock_probe.recipe.mkdir()
    elif fault in ("symlink_toolchain", "symlink_services"):
        target = lock_probe.root / "infra/copy.lock.json"
        path = lock_probe.toolchain if fault == "symlink_toolchain" else lock_probe.services
        target.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(target)
    elif fault == "hardlink_toolchain":
        target = lock_probe.root / "infra/hard.lock.json"
        target.hardlink_to(lock_probe.toolchain)
    elif fault == "oserror_read":
        original = ci._regular
        def fail(path):
            if path == lock_probe.toolchain:
                raise OSError("synthetic-secret-lock-content")
            return original(path)
        monkeypatch.setattr(ci, "_regular", fail)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert "synthetic-secret-lock-content" not in captured.out + captured.err
    assert code == 1 and reply["status"] == "FAIL" and reply["mode"] == "CHECK_ONLY"


@pytest.mark.parametrize("fault", (
    "missing_toolchain_and_bad_services", "bad_toolchain_and_missing_recipe",
    "surrogate_and_duplicate", "execute_invalid_lock_and_missing_env",
    "execute_recipe_mismatch_and_missing_env",
))
def test_lock_combined_faults(lock_probe, monkeypatch, capsys, fault):
    import copy
    import json
    import sys as _sys
    ci = lock_probe.ci
    calls = []
    diagnostics = []
    monkeypatch.setattr(ci, "run", lambda *a, **kw: calls.append((a, kw)))
    monkeypatch.setattr(ci, "collect_stack_diagnostics",
                        lambda *a, **kw: diagnostics.append((a, kw)))
    if fault == "missing_toolchain_and_bad_services":
        lock_probe.toolchain.unlink()
        lock_probe.services.write_bytes(b"\xff")
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert code == 1 and reply["status"] == "FAIL"
    elif fault == "bad_toolchain_and_missing_recipe":
        lock_probe.toolchain.write_bytes(b"{")
        lock_probe.recipe.unlink()
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert code == 1 and reply["status"] == "FAIL"
    elif fault == "surrogate_and_duplicate":
        docs = copy.deepcopy(lock_probe.docs)
        docs["toolchain"]["tools"][0]["license"] = "\ud800"
        docs["services"]["services"].append(copy.deepcopy(docs["services"]["services"][0]))
        _lock_write_doc(lock_probe.toolchain, docs["toolchain"])
        _lock_write_doc(lock_probe.services, docs["services"])
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
        assert code == 1 and reply["status"] == "FAIL"
    elif fault == "execute_invalid_lock_and_missing_env":
        _lock_prepare_reproduction(lock_probe.root, "toolchain", "id")
        monkeypatch.setattr(_sys, "argv", ["bootstrap_ci_environment.py", "--execute"])
        code = ci.main()
        captured = capsys.readouterr()
        reply = json.loads(captured.out.splitlines()[-1])
        assert code == 1 and reply["status"] == "FAIL"
        assert "lock" in reply["error"].lower()
    else:
        lock_probe.recipe.write_text("FROM scratch\n", encoding="utf-8")
        monkeypatch.setattr(_sys, "argv", ["bootstrap_ci_environment.py", "--execute"])
        code = ci.main()
        captured = capsys.readouterr()
        reply = json.loads(captured.out.splitlines()[-1])
        assert code == 1 and reply["status"] == "FAIL"
        assert "recipe" in reply["error"].lower() or "lock" in reply["error"].lower()
    assert "Traceback" not in captured.out + captured.err
    assert calls == [] and diagnostics == []


@pytest.mark.parametrize("mode", ("CHECK_ONLY", "EXECUTE"))
@pytest.mark.parametrize("change", (
    "wrong_from", "wrong_arg", "duplicate_from", "missing_arg",
    "invalid_utf8", "symlink", "directory", "missing",
))
def test_lock_recipe_consistency_both_modes(lock_probe, monkeypatch, capsys, mode, change):
    import json
    import sys as _sys
    source = _lock_source_root()
    recipe = (source / "infra/fuseki/Dockerfile").read_bytes()
    base_image = "eclipse-temurin@sha256:db1689535962d757a5adabf57387584ed543d38c0b9d1fe870123ea362ad73b0"
    base_sha = "ba65f5867d2d4741b2ed9e2af5a0d4fbb447909894ab2a0c6bc4dac8997f4fe339c87b13c48d45d054977769f0f8bf763ea346b1f7792d5cdc458041bd43a132"
    if change == "wrong_from":
        lock_probe.recipe.write_bytes(recipe.replace(base_image.encode(), b"other@sha256:" + b"0" * 64))
    elif change == "wrong_arg":
        lock_probe.recipe.write_bytes(recipe.replace(base_sha.encode(), b"0" * 128))
    elif change == "duplicate_from":
        lock_probe.recipe.write_bytes(recipe + b"\nFROM " + base_image.encode() + b"\n")
    elif change == "missing_arg":
        lock_probe.recipe.write_bytes(b"\n".join(line for line in recipe.splitlines()
                                                 if not line.startswith(b"ARG ")) + b"\n")
    elif change == "invalid_utf8":
        lock_probe.recipe.write_bytes(b"\xff")
    elif change == "symlink":
        other = lock_probe.root / "infra/fuseki/other"
        other.write_bytes(recipe)
        lock_probe.recipe.unlink()
        lock_probe.recipe.symlink_to(other)
    elif change == "directory":
        lock_probe.recipe.unlink()
        lock_probe.recipe.mkdir()
    elif change == "missing":
        lock_probe.recipe.unlink()
    calls = []
    diagnostics = []
    ci = lock_probe.ci
    monkeypatch.setattr(ci, "run", lambda *a, **kw: calls.append((a, kw)))
    monkeypatch.setattr(ci, "collect_stack_diagnostics",
                        lambda *a, **kw: diagnostics.append((a, kw)))
    if mode == "CHECK_ONLY":
        code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    else:
        monkeypatch.setattr(_sys, "argv", ["bootstrap_ci_environment.py", "--execute"])
        code = ci.main()
        captured = capsys.readouterr()
        reply = json.loads(captured.out.splitlines()[-1])
    assert "Traceback" not in captured.out + captured.err
    assert code == 1 and reply["status"] == "FAIL"
    if mode == "CHECK_ONLY":
        assert reply["mode"] == "CHECK_ONLY" and reply["errors"]
    assert "ud800" not in captured.out + captured.err
    assert calls == [] and diagnostics == []


@pytest.mark.parametrize("newline", (b"\n", b"\r\n"))
def test_lock_recipe_consistency_valid_check_only(lock_probe, monkeypatch, capsys, newline):
    source = _lock_source_root()
    recipe = (source / "infra/fuseki/Dockerfile").read_bytes()
    if newline != b"\n":
        recipe = recipe.replace(b"\n", newline)
    lock_probe.recipe.write_bytes(recipe)
    code, reply, captured = _lock_check_only(lock_probe, monkeypatch, capsys)
    assert "Traceback" not in captured.out + captured.err
    assert code == 0 and reply == {"mode": "CHECK_ONLY", "status": "PASS", "errors": []}


def test_lock_cli_repository_unavailable(lock_probe, monkeypatch, capsys):
    import json
    import sys as _sys
    def fail():
        raise lock_probe.ci.BootstrapError("synthetic-secret-repository")
    monkeypatch.setattr(lock_probe.ci, "root", fail)
    monkeypatch.setattr(_sys, "argv", ["bootstrap_ci_environment.py"])
    code = lock_probe.ci.main()
    captured = capsys.readouterr()
    reply = json.loads(captured.out.splitlines()[-1])
    assert code == 1 and reply["status"] == "FAIL"
    assert "synthetic-secret-repository" not in captured.out + captured.err
    assert "Traceback" not in captured.out + captured.err
