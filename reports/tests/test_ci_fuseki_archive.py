"""Criteri di acquisizione Fuseki del change set CI, senza ridurre i gate."""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ("ocor-rccad.yml", "ocor-delivery-activation.yml", "ocor-validation-closure.yml")
CACHE_SHA = "0057852bfaa89a56745cba8c7296529d2fc39830"


def test_dockerfile_consumes_local_archive_and_keeps_digest_check():
    text = (ROOT / "infra/fuseki/Dockerfile").read_text()
    assert "COPY apache-jena-fuseki.tar.gz /tmp/apache-jena-fuseki.tar.gz" in text
    assert "ADD " not in text
    assert "sha512sum -c -" in text


@pytest.mark.parametrize("name", WORKFLOWS)
def test_every_full_stack_job_restores_exact_key_before_verified_build(name):
    workflow = yaml.safe_load((ROOT / ".github/workflows" / name).read_text())
    builds = 0
    for job in workflow["jobs"].values():
        steps = job["steps"]
        matching = [s for s in steps if "bootstrap_ci_environment.py --execute" in s.get("run", "")]
        if not matching:
            continue
        assert len(matching) == 1
        builds += 1
        build = matching[0]
        assert "bootstrap_ci_environment.py --execute --timeout 600" in build["run"]
        restore = next(s for s in steps if s.get("id") == "fuseki-cache")
        save = next(s for s in steps if s.get("uses", "").startswith("actions/cache/save@"))
        assert restore["uses"] == "actions/cache/restore@" + CACHE_SHA
        assert save["uses"] == "actions/cache/save@" + CACHE_SHA
        assert restore["with"] == save["with"] == {
            "key": "${{ steps.fuseki-key.outputs.key }}", "path": "${{ steps.fuseki-key.outputs.path }}"}
        assert "restore-keys" not in restore["with"]
        assert steps.index(restore) < steps.index(build) < steps.index(save)
    assert builds == (3 if name == "ocor-validation-closure.yml" else 2)


def test_build_flag_without_execute_remains_read_only(tmp_path, monkeypatch, capsys):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import acquire_fuseki_archive as acquisition
    monkeypatch.setattr(sys, "argv", ["acquire_fuseki_archive.py", "--build-ci-image"])
    monkeypatch.setattr(acquisition, "root", lambda: tmp_path)
    monkeypatch.setattr(acquisition, "cache_info", lambda *args: {"sha512": "pinned"})
    monkeypatch.setattr(acquisition, "build_ci_image", lambda *a, **kw: pytest.fail("dry run mutated"))
    assert acquisition.main() == 0
    assert 'CHECK_ONLY' in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("exit_code", [0, 1])
def test_ci_build_checks_archive_and_removes_context(tmp_path, monkeypatch, exit_code):
    import sys
    import hashlib
    import json
    import subprocess
    sys.path.insert(0, str(ROOT / "scripts"))
    import acquire_fuseki_archive as acquisition
    from ocor_bootstrap_lib import BootstrapError
    (tmp_path / "infra/fuseki").mkdir(parents=True)
    data = b"verified archive"
    digest = hashlib.sha512(data).hexdigest()
    (tmp_path / "infra/services.lock.json").write_text(json.dumps({"services": [{
        "id": "fuseki", "version": "6.2.0", "source": acquisition.SOURCES[-1],
        "build": {"source_sha512": digest}}]}))
    (tmp_path / "infra/fuseki/Dockerfile").write_text("COPY apache-jena-fuseki.tar.gz /tmp/archive\n")
    cache = tmp_path / acquisition.cache_info(tmp_path)["path"]
    cache.mkdir(parents=True)
    (cache / "apache-jena-fuseki.tar.gz").write_bytes(data)
    calls = []
    def docker(command, *, cwd, timeout):
        context = Path(command[-1])
        assert (context / "apache-jena-fuseki.tar.gz").read_bytes() == data
        assert cwd == tmp_path and 0 < timeout <= 10
        calls.append(context)
        return subprocess.CompletedProcess(command, exit_code, "", "deterministic local build fault")
    monkeypatch.setattr(acquisition, "run", docker)
    if exit_code:
        with pytest.raises(BootstrapError, match="build failed"):
            acquisition.build_ci_image(tmp_path, timeout=10)
    else:
        assert acquisition.build_ci_image(tmp_path, timeout=10)["status"] == "PASS"
    assert len(calls) == 1 and not calls[0].exists()
    (cache / "apache-jena-fuseki.tar.gz").write_bytes(b"tampered")
    with pytest.raises(BootstrapError, match="SHA512"):
        acquisition.build_ci_image(tmp_path, timeout=10)
    assert len(calls) == 1


def test_ci_build_deadline_cannot_start_docker_after_acquisition(tmp_path, monkeypatch):
    import sys
    from contextlib import contextmanager
    sys.path.insert(0, str(ROOT / "scripts"))
    import acquire_fuseki_archive as acquisition
    from ocor_bootstrap_lib import BootstrapError
    ticks = iter([0, 601])
    monkeypatch.setattr(acquisition.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(acquisition, "acquire", lambda *a, **kw: (tmp_path, {}))
    @contextmanager
    def context(*args):
        yield tmp_path
    monkeypatch.setattr(acquisition, "build_context", context)
    monkeypatch.setattr(acquisition, "run", lambda *a, **kw: pytest.fail("expired build budget"))
    with pytest.raises(BootstrapError, match="budget"):
        acquisition.build_ci_image(tmp_path)


SCOPE_GATES = ("validate_ocor_change_scope.py", "validate_ocor_development_plan.py")
WORKTREE_WRITERS = ("tee reports/tests/", "> reports/tests/", "=reports/tests/", "--output-dir reports/tests/",
                    "--output reports/tests/", "bootstrap_ci_environment.py --execute",
                    "provision_qualification_tools.py --execute")


@pytest.mark.parametrize("path", sorted((ROOT / ".github/workflows").glob("*.yml")), ids=lambda p: p.name)
def test_scope_gates_run_before_any_step_writes_into_the_worktree(path):
    """The scope and plan gates count untracked files: they must see only the checked-out commit.

    A CI log written under reports/tests/ before the gate is an untracked path that the
    task-branch scope check reports as unowned, so the gate must run before any writer.
    """
    workflow = yaml.safe_load(path.read_text())
    for job_name, job in workflow["jobs"].items():
        runs = [step.get("run", "") or "" for step in job.get("steps", [])]
        gates = [i for i, run in enumerate(runs) if any(gate in run for gate in SCOPE_GATES)]
        writers = [i for i, run in enumerate(runs) if any(writer in run for writer in WORKTREE_WRITERS)]
        for gate in gates:
            assert not [w for w in writers if w < gate], f"{path.name}:{job_name}: scope gate after a worktree writer"


def test_scope_gate_order_check_rejects_a_writer_before_the_gate():
    """Negative control: the check above fails on the ordering that broke task PRs."""
    job = {"steps": [{"run": "x | tee reports/tests/ci_bootstrap.log"},
                     {"run": "python scripts/validate_ocor_change_scope.py --base b --head h --branch task/x"}]}
    runs = [s["run"] for s in job["steps"]]
    gates = [i for i, r in enumerate(runs) if any(g in r for g in SCOPE_GATES)]
    writers = [i for i, r in enumerate(runs) if any(w in r for w in WORKTREE_WRITERS)]
    assert any(w < g for g in gates for w in writers)


def test_ci_profile_replaces_only_the_fuseki_image_and_jvm_args(tmp_path):
    import json
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import bootstrap_ci_environment as ci

    (tmp_path / ".ocor").mkdir()
    profile_path = tmp_path / ".ocor/ci-resources.yaml"
    profile_path.write_text('{"services":{"fuseki":{"image":"stale:label"}}}\n')
    assert ci.ci_resources(tmp_path) == profile_path
    assert json.loads(profile_path.read_text()) == {
        "services": {"fuseki": {
            "environment": {"JVM_ARGS": "-Xms128m -Xmx1G"},
            "image": "ocor/jena-fuseki:ci-6.2.0",
        }},
    }
    compose = yaml.safe_load((ROOT / "deploy/bootstrap/compose.yaml").read_text())
    assert compose["services"]["fuseki"]["image"] == "ocor/jena-fuseki:6.2.0"


def test_typed_verifier_exposes_the_ci_label_option():
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "scripts/verify_external_services.py", "--help"],
        cwd=ROOT, capture_output=True, text=True, timeout=10, check=True,
    )
    assert "--expected-fuseki-image" in result.stdout


def test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path):
    import json
    import math
    import os
    import subprocess
    import sys

    # No inherited credentials, Docker config, Compose overrides or implicit .env.
    spire = tmp_path / "spire"
    spire.mkdir()
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "COMPOSE_DISABLE_ENV_FILE": "1",
        "OCOR_LOCAL_TERMINUSDB_PASSWORD": "x",
        "OCOR_LOCAL_KEYCLOAK_PASSWORD": "x",
        "OCOR_LOCAL_OPENBAO_TOKEN": "x",
        "OCOR_LOCAL_POSTGRES_PASSWORD": "x",
        "OCOR_LOCAL_SEAWEEDFS_PASSWORD": "x",
        "OCOR_LOCAL_TEMPORAL_POSTGRES_PASSWORD": "x",
        "OCOR_SPIRE_BOOTSTRAP_DIR": str(spire),
        "OCOR_SPIRE_JOIN_TOKEN": "x",
    }

    def invoke(command, stage):
        try:
            result = subprocess.run(
                command, cwd=ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="strict", timeout=15, check=False,
            )
        except subprocess.TimeoutExpired:
            pytest.fail(f"{stage} timeout after 15s", pytrace=False)
        except subprocess.SubprocessError:
            pytest.fail(f"{stage} process-error", pytrace=False)
        except OSError:
            pytest.fail(f"{stage} unavailable", pytrace=False)
        except UnicodeError:
            pytest.fail(f"{stage} invalid encoding", pytrace=False)
        status = f"{stage} exit={result.returncode}"
        if result.returncode:
            # Never include raw stderr or a rendered configuration in a failure.
            cause = next((name for name in env if name.startswith("OCOR_")
                          and name in result.stderr), None)
            if not cause:
                cause = next((reason for reason in (
                    "unknown flag", "unknown command", "no such file or directory",
                    "permission denied", "invalid interpolation", "invalid compose project",
                    "validating", "yaml:", "required",
                ) if reason in result.stderr.lower()), "unclassified")
            pytest.fail(f"{status} cause={cause}", pytrace=False)
        return result.stdout

    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate key")
        return fields

    def finite(token):
        number = float(token)
        if not math.isfinite(number):
            raise ValueError("non-finite number")
        return number

    version = invoke(["docker", "compose", "version", "--short"], "Compose version").strip()
    if not _valid_compose_version(version):
        pytest.fail("Compose version exit=0 invalid version", pytrace=False)
    version = version[:48]

    sys.path.insert(0, str(ROOT / "scripts"))
    import bootstrap_ci_environment as ci

    (tmp_path / ".ocor").mkdir()
    profile = ci.ci_resources(tmp_path)
    compose = ["docker", "compose", "-f", "deploy/bootstrap/compose.yaml"]
    scenarios = [
        ([], "ocor/jena-fuseki:6.2.0"),
        (["-f", str(profile)], "ocor/jena-fuseki:ci-6.2.0"),
    ]
    for overlay, expected_image in scenarios:
        stage = f"Compose {version} {'CI' if overlay else 'base'}"
        rendered = invoke([*compose, *overlay, "config", "--format", "json"], stage)
        print(f"{stage} exit=0")
        try:
            document = json.loads(rendered, object_pairs_hook=unique_fields,
                                  parse_constant=finite, parse_float=finite)
            # Escaped lone surrogates survive loads(), even in nested keys.
            json.dumps(document, ensure_ascii=False).encode("utf-8")
            fuseki = document["services"]["fuseki"]
            if not isinstance(fuseki["image"], str) or not isinstance(fuseki["build"]["context"], str):
                raise ValueError("invalid Fuseki fields")
            # Pytest rewrites bare asserts to print both operands, including
            # arbitrary values from the rendered configuration.
            if fuseki["image"] != expected_image:
                raise AssertionError(f"{stage} image")
            if Path(fuseki["build"]["context"]) != ROOT / "infra/fuseki":
                raise AssertionError(f"{stage} context")
        except (ValueError, KeyError, TypeError, RecursionError):
            pytest.fail(f"{stage} exit=0 invalid-rendering", pytrace=False)


def test_typed_verifier_rejects_an_unsanctioned_ci_label():
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "scripts/verify_external_services.py", "--typed",
         "--expected-fuseki-image", "ocor/jena-fuseki:6.2.0"],
        cwd=ROOT, capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("options", [(), ("--typed", "--manifest-only"), ("--manifest-only",)])
def test_ci_label_requires_typed_health_check(options):
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "scripts/verify_external_services.py", *options,
         "--expected-fuseki-image", "ocor/jena-fuseki:ci-6.2.0"],
        cwd=ROOT, capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 2
    assert "--expected-fuseki-image requires the typed health check" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("image", [
    "ocor/jena-fuseki:6.2.0",
    "ocor/jena-fuseki:preserve-f5a11814",
    "ocor/jena-fuseki:ci",
])
def test_ci_check_rejects_other_fuseki_images_before_ping(monkeypatch, image):
    """Isolate a wrong Config.Image from container and HTTP failures."""
    import json

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import verify_external_services as verifier

    def inspect(container):
        assert container == "ocor-bootstrap-fuseki-1"
        return {"State": {"Running": True, "Paused": False, "Health": {"Status": "healthy"}},
                "Config": {"Image": image}}

    monkeypatch.setattr(verifier, "docker_inspect", inspect)
    monkeypatch.setattr(verifier, "_http_get", lambda url: pytest.fail(f"unexpected ping to {url}"))
    services = json.loads((ROOT / "infra/services.lock.json").read_bytes())["services"]
    result = verifier.check_fuseki(ROOT, services, execute=True, ci_stack=True)
    assert result.status is verifier.ServiceStatus.DEGRADED
    assert result.detail == {"errors": [
        "fuseki running image differs from the CI image ocor/jena-fuseki:ci-6.2.0"
    ]}


def test_compose_invocation_is_isolated_and_interpolated(tmp_path, monkeypatch, capsys):
    import os
    import subprocess

    run = subprocess.run
    calls = []
    for key in ("COMPOSE_FILE", "COMPOSE_ENV_FILES", "DOCKER_CONFIG", "OCOR_SPIRE_JOIN_TOKEN"):
        monkeypatch.setenv(key, "parent-canary")

    def observe(command, **kwargs):
        env = kwargs["env"]
        assert kwargs["cwd"] == ROOT and kwargs["timeout"] == 15
        assert kwargs["capture_output"] is True
        assert kwargs["encoding"] == "utf-8" and kwargs["errors"] == "strict"
        assert env["COMPOSE_DISABLE_ENV_FILE"] == "1"
        assert env["PATH"] == os.environ["PATH"]
        assert env["HOME"] == str(tmp_path)
        spire = Path(env["OCOR_SPIRE_BOOTSTRAP_DIR"])
        assert spire.is_dir() and spire.parent == tmp_path
        assert set(env) == {
            "PATH", "HOME", "COMPOSE_DISABLE_ENV_FILE", "OCOR_SPIRE_BOOTSTRAP_DIR",
            "OCOR_LOCAL_TERMINUSDB_PASSWORD", "OCOR_LOCAL_KEYCLOAK_PASSWORD",
            "OCOR_LOCAL_OPENBAO_TOKEN", "OCOR_LOCAL_POSTGRES_PASSWORD",
            "OCOR_LOCAL_SEAWEEDFS_PASSWORD", "OCOR_LOCAL_TEMPORAL_POSTGRES_PASSWORD",
            "OCOR_SPIRE_JOIN_TOKEN",
        }
        assert all(value == "x" for key, value in env.items()
                   if key.startswith("OCOR_") and key != "OCOR_SPIRE_BOOTSTRAP_DIR")
        calls.append(command)
        return run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", observe)
    test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    base = ["docker", "compose", "-f", "deploy/bootstrap/compose.yaml"]
    render = ["config", "--format", "json"]
    assert calls == [
        ["docker", "compose", "version", "--short"],
        base + render,
        base + ["-f", str(tmp_path / ".ocor/ci-resources.yaml")] + render,
    ]
    output = capsys.readouterr().out
    assert output.count("exit=0") == 2 and "parent-canary" not in output
    assert os.environ["OCOR_SPIRE_JOIN_TOKEN"] == "parent-canary"


@pytest.mark.parametrize("missing", [
    "OCOR_LOCAL_TERMINUSDB_PASSWORD", "OCOR_LOCAL_KEYCLOAK_PASSWORD",
    "OCOR_LOCAL_OPENBAO_TOKEN", "OCOR_LOCAL_POSTGRES_PASSWORD",
    "OCOR_LOCAL_SEAWEEDFS_PASSWORD", "OCOR_LOCAL_TEMPORAL_POSTGRES_PASSWORD",
    "OCOR_SPIRE_JOIN_TOKEN", "OCOR_SPIRE_BOOTSTRAP_DIR",
])
def test_compose_rejects_missing_required_setting(tmp_path, monkeypatch, missing):
    import subprocess

    run = subprocess.run
    monkeypatch.setenv(missing, "must-not-satisfy-interpolation")
    (tmp_path / ".env").write_text(f"{missing}=also-forbidden\n")

    def omit(command, **kwargs):
        if "config" in command:
            kwargs["env"] = kwargs["env"].copy()
            del kwargs["env"][missing]
        return run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", omit)
    with pytest.raises(pytest.fail.Exception, match=rf"exit=[1-9]\d* .*{missing}"):
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)


@pytest.mark.parametrize("overlay", [False, True])
@pytest.mark.parametrize("field", ["image", "context"])
def test_compose_rejects_wrong_rendered_selection(tmp_path, monkeypatch, field, overlay):
    import json
    import subprocess

    run = subprocess.run

    def change_one_field(command, **kwargs):
        result = run(command, **kwargs)
        if "config" in command and command.count("-f") == 1 + overlay:
            document = json.loads(result.stdout)
            fuseki = document["services"]["fuseki"]
            if field == "image":
                fuseki["image"] = ("ocor/jena-fuseki:6.2.0" if overlay
                                   else "ocor/jena-fuseki:ci-6.2.0")
            else:
                fuseki["build"]["context"] = str(tmp_path / "infra/fuseki")
            result.stdout = json.dumps(document)
        return result

    monkeypatch.setattr(subprocess, "run", change_one_field)
    with pytest.raises(AssertionError, match="image" if field == "image" else "context"):
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)


@pytest.mark.parametrize("fault", ["exit=42", "timeout", "unavailable", "invalid-rendering", "process-error"])
def test_compose_failure_is_bounded_and_redacted(tmp_path, monkeypatch, capsys, fault):
    import subprocess

    run = subprocess.run
    canary = "private-canary" * 100
    renderings = []

    def fail_render(command, **kwargs):
        if "config" not in command:
            return run(command, **kwargs)
        renderings.append(command)
        if fault == "timeout":
            raise subprocess.TimeoutExpired(command, 15, output=canary, stderr=canary)
        if fault == "process-error":
            raise subprocess.SubprocessError(canary)
        if fault == "unavailable":
            raise OSError(canary)
        return subprocess.CompletedProcess(command, 42 if fault == "exit=42" else 0,
                                           canary, canary)

    monkeypatch.setattr(subprocess, "run", fail_render)
    with pytest.raises(pytest.fail.Exception) as caught:
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    message = str(caught.value)
    assert len(renderings) == 1 and len(message) < 200
    assert fault in message and "Compose " in message and "base" in message
    output = capsys.readouterr()
    assert "private-canary" not in message + output.out + output.err


@pytest.mark.parametrize("stage", ["version", "CI"])
@pytest.mark.parametrize("fault", ["nonzero", "invalid", "encoding"])
def test_compose_stops_at_failing_stage(tmp_path, monkeypatch, capsys, stage, fault):
    import subprocess

    run = subprocess.run
    attempted = []
    private = "private-canary"

    def interrupt(command, **kwargs):
        current = ("version" if "version" in command else
                   "CI" if command.count("-f") == 2 else "base")
        attempted.append(current)
        if current != stage:
            return run(command, **kwargs)
        if fault == "encoding":
            raise UnicodeError(private)
        return subprocess.CompletedProcess(
            command, 7 if fault == "nonzero" else 0, private, f"unknown flag: {private}",
        )

    monkeypatch.setattr(subprocess, "run", interrupt)
    with pytest.raises(pytest.fail.Exception) as caught:
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    assert attempted == (["version"] if stage == "version" else ["version", "base", "CI"])
    message = str(caught.value)
    assert stage in message and len(message) < 200
    assert {"nonzero": "exit=7 cause=unknown flag", "invalid": "exit=0 invalid",
            "encoding": "invalid encoding"}[fault] in message
    output = capsys.readouterr()
    assert private not in message + output.out + output.err


@pytest.mark.parametrize("invalid", [
    '"services": {},', '"extra": NaN,', '"extra": Infinity,', '"extra": -Infinity,',
    '"extra": 1e500,', '"extra": ' + '[' * 10000 + ']' * 10000 + ',',
], ids=["duplicate", "nan", "infinity", "negative-infinity", "overflow", "depth"])
def test_compose_rejects_malformed_document_even_with_valid_fuseki(tmp_path, monkeypatch, invalid):
    import subprocess

    run = subprocess.run

    def corrupt(command, **kwargs):
        result = run(command, **kwargs)
        if "config" in command:
            result.stdout = result.stdout.replace("{", "{" + invalid, 1)
        return result

    monkeypatch.setattr(subprocess, "run", corrupt)
    with pytest.raises(pytest.fail.Exception, match="base exit=0 invalid-rendering"):
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)


@pytest.mark.parametrize("escape", [r"\ud800", r"\udfff", r"\ud83d\ude00"])
@pytest.mark.parametrize("member", ['"{0}":0', '"nested":[{{"{0}":0}}]', '"nested":[["{0}"]]'])
def test_compose_checks_escaped_unicode(tmp_path, monkeypatch, escape, member):
    import json
    import subprocess

    run = subprocess.run

    def add_member(command, **kwargs):
        result = run(command, **kwargs)
        if "config" in command:
            result.stdout = result.stdout.replace("{", "{" + member.format(escape) + ",", 1)
        return result

    monkeypatch.setattr(subprocess, "run", add_member)
    scalar = json.loads(f'"{escape}"')
    if scalar == "😀":
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    else:
        with pytest.raises(UnicodeEncodeError):
            scalar.encode("utf-8")
        with pytest.raises(pytest.fail.Exception, match="base exit=0 invalid-rendering"):
            test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)


@pytest.mark.parametrize("version", ["", "５.8.1", "5.8.1 unexpected"])
def test_compose_rejects_malformed_version(tmp_path, monkeypatch, version):
    import subprocess

    def report(command, **kwargs):
        assert command == ["docker", "compose", "version", "--short"]
        return subprocess.CompletedProcess(command, 0, version, "")

    monkeypatch.setattr(subprocess, "run", report)
    with pytest.raises(pytest.fail.Exception, match="invalid version"):
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)


@pytest.mark.parametrize("overlay", [False, True])
@pytest.mark.parametrize("path", [
    "", "services", "services.fuseki", "services.fuseki.image",
    "services.fuseki.build", "services.fuseki.build.context",
])
@pytest.mark.parametrize("fault", ["absent", "null", "array", "object", "bool", "number", "text"])
def test_compose_rejects_invalid_shape(tmp_path, monkeypatch, capsys, overlay, path, fault):
    import json
    import subprocess

    run = subprocess.run
    stages = []
    private = "private-canary"

    def malformed(command, **kwargs):
        result = run(command, **kwargs)
        if "config" not in command:
            return result
        stages.append("CI" if command.count("-f") == 2 else "base")
        if len(stages) != 1 + overlay:
            return result
        assert result.returncode == 0
        # A wrapper makes deleting the root equivalent to an empty response.
        wrapper = {"": json.loads(result.stdout)}
        parent = wrapper
        keys = [""] + (path.split(".") if path else [])
        for key in keys[:-1]:
            parent = parent[key]
        if fault == "absent":
            del parent[keys[-1]]
        else:
            parent[keys[-1]] = {
                "null": None, "array": [], "object": {}, "bool": True,
                "number": 123, "text": private,
            }[fault]
        result.stdout = json.dumps(wrapper[""]) if wrapper else ""
        return result

    monkeypatch.setattr(subprocess, "run", malformed)
    stage = "CI" if overlay else "base"
    if fault == "text" and path.endswith((".image", ".context")):
        # Valid strings of the wrong value reach the original exact comparisons.
        with pytest.raises(AssertionError, match=f"{stage} {path.split('.')[-1]}") as caught:
            test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    else:
        with pytest.raises(pytest.fail.Exception) as caught:
            test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
        assert str(caught.value).endswith(f" {stage} exit=0 invalid-rendering")
    assert private not in str(caught.value)
    assert stages == (["base", "CI"] if overlay else ["base"])
    output = capsys.readouterr()
    assert private not in output.out + output.err


@pytest.mark.parametrize("stage", ["version", "base", "CI"])
@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_compose_rejects_non_utf8_process_bytes(tmp_path, monkeypatch, capsys, stage, stream):
    import subprocess
    import sys

    run = subprocess.run
    stages = []

    def emit_bytes(command, **kwargs):
        current = ("version" if "version" in command else
                   "CI" if command.count("-f") == 2 else "base")
        stages.append(current)
        if current == stage:
            child = f"import sys; sys.{stream}.buffer.write(b'private-canary\\xff')"
            return run([sys.executable, "-c", child], **kwargs)
        return run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", emit_bytes)
    with pytest.raises(pytest.fail.Exception) as caught:
        test_compose_uses_the_ci_image_only_when_the_profile_is_selected(tmp_path)
    order = ["version", "base", "CI"]
    assert stages == order[:order.index(stage) + 1]
    assert str(caught.value).endswith(f" {stage} invalid encoding")
    output = capsys.readouterr()
    assert "private-canary" not in str(caught.value) + output.out + output.err


def test_compose_version_grammar():
    import itertools
    import string

    def recognises(token):
        # Consume components from the left, independently of the expression.
        rest = token.removeprefix("v")
        for index in range(3):
            digits = rest[:len(rest) - len(rest.lstrip(string.digits))]
            if not digits:
                return False
            rest = rest[len(digits):]
            if index < 2:
                if not rest.startswith("."):
                    return False
                rest = rest[1:]
        allowed = string.ascii_letters + string.digits + ".+-"
        return not rest or (len(rest) > 1 and rest[0] in "+-" and
                            all(char in allowed for char in rest[1:]))

    cases = set()
    for prefix, components, suffix in itertools.product(
        ("", "v", "V", "vv"), itertools.product(("", "0", "12", "５"), repeat=3),
        ("", "-", "+", "-rc.1+build", "+a-b", "-a_b"),
    ):
        cases.add(prefix + ".".join(components) + suffix)
    for token in ("v5.8.1-rc+2", "0.12.3+build"):
        for i in range(len(token)):
            for char in (*map(chr, range(128)), "５", "é", "😀", ""):
                cases.add(token[:i] + char + token[i + 1:])
    for version in sorted(cases):
        assert _valid_compose_version(version) is recognises(version), repr(version)
    print(f"Version grammar cases={len(cases)}")


def _valid_compose_version(version: str) -> bool:
    """Display token grammar specified in the REM-0082 contract."""
    import re

    return re.fullmatch(r"v?[0-9]+[.][0-9]+[.][0-9]+(?:[-+][A-Za-z0-9.+-]+)?", version) is not None
