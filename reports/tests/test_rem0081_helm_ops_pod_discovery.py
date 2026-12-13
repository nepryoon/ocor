"""REM-0081 diagnostic counterexamples. Live discovery runs separately on kind."""

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

MODULE = Path(__file__).resolve().parents[2] / "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
NS = "ocor-poc-discovery"
SELECT = ["-n", NS, "get", "pod", "-l", "app.kubernetes.io/component=ops", "-o"]


def listing(*names):
    return json.dumps({"items": [{"metadata": {"name": name}} for name in names]})


@pytest.fixture
def discovery(monkeypatch):
    spec = importlib.util.spec_from_file_location("helm0049", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    calls, pauses = [], []

    def run(*responses):
        remaining = iter(responses)

        def command(argv, **kwargs):
            calls.append(argv)
            assert argv[1:-1] == ["--context", "kind-ocor-poc", *SELECT]
            assert kwargs["timeout"] == 180
            code, data = next(remaining)
            if argv[-1] == "jsonpath={.items[0].metadata.name}" and data == listing():
                return subprocess.CompletedProcess(argv, 1, "", "array index out of bounds: index 0, length 0")
            assert argv[-1] == "json"
            return subprocess.CompletedProcess(argv, code, data, "command failed" if code else "")

        monkeypatch.setattr(module, "subprocess", SimpleNamespace(run=command))
        return module

    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=lambda: sum(pauses), sleep=pauses.append))
    monkeypatch.setattr(module, "tool", lambda name: name)
    monkeypatch.setattr(module, "helm_profile", lambda: {})
    return run, calls, pauses


def initial(module):
    """Stop immediately after the original first wait, before any readiness work."""
    class Found(Exception):
        pass

    wait = module.wait_for

    def observe(predicate, timeout, interval, message):
        assert (timeout, interval, message) == (120, 2, "ops pod scheduled")
        raise Found(wait(predicate, timeout, interval, message))

    module.wait_for = observe
    with pytest.raises(Found) as result:
        module.test_helm_profile_on_kubernetes_backs_up_restores_and_gates_readiness(
            {"namespace": NS, "vault": None}, None
        )
    return result.value.args[0]


def test_empty_then_present(discovery):
    run, calls, pauses = discovery
    assert initial(run((0, listing()), (0, listing("ops-7")))) == "ops-7"
    assert len(calls) == 2 and pauses == [2]


def test_still_empty_at_deadline(discovery):
    run, calls, pauses = discovery
    with pytest.raises(pytest.fail.Exception, match="timed out after 120s: ops pod scheduled"):
        initial(run(*[(0, listing())] * 60))
    assert len(calls) == 60 and pauses == [2] * 60


def test_empty_is_fatal_by_default(discovery):
    run, calls, pauses = discovery
    with pytest.raises(AssertionError, match="empty"):
        run((0, listing())).pod_name(NS, "ops")
    assert len(calls) == 1 and not pauses


@pytest.mark.parametrize("names", [("ops-2",), ("ops-z", "ops-a")])
@pytest.mark.parametrize("waiting", [True, False])
def test_first_name_in_api_order(discovery, names, waiting):
    run, calls, pauses = discovery
    module = run((0, listing(*names)))
    name = initial(module) if waiting else module.pod_name(NS, "ops")
    assert name == names[0]
    assert len(calls) == 1 and not pauses


@pytest.mark.parametrize("waiting", [True, False])
@pytest.mark.parametrize(("exit_code", "data", "error"), [
    (1, listing(), "command failed"),
    (1, listing("ops"), "command failed"),
    (0, "{", "property name"),
    (0, '{"items":[],"items":[]}', "duplicate"),
    (0, '{"items":[],"other":NaN}', "constant"),
    *[(0, data, "items") for data in ("null", "[]", "{}", '{"items":{}}', '{"items":null}', '{"items":""}')],
    *[(0, data, "first pod") for data in (
        '{"items":[null]}', '{"items":[{}]}', '{"items":[{"metadata":[]}]}',
        '{"items":[{"metadata":{}}]}',
        *(listing(name, "ops-valid") for name in (None, False, 1, [], "", " ", "a b", "-bad", "x.", "a"*254)),
    )],
])
def test_errors_never_retry(discovery, waiting, exit_code, data, error):
    run, calls, pauses = discovery
    module = run((exit_code, data))
    with pytest.raises((AssertionError, ValueError), match=error):
        if waiting:
            initial(module)
        else:
            module.pod_name(NS, "ops")
    assert len(calls) == 1 and not pauses


@pytest.mark.parametrize("waiting", [False, True])
@pytest.mark.parametrize("fragment", [
    r'{"\ud800":null}', r'{"x":[{"key":"\udfff"}]}',
    r'[{"nested":{"\udfff":false}}]', r'["\ud800"]',
    '1e9999', '-1e9999', '[Infinity]', '{"x":-Infinity}', '[NaN]',
])
def test_bad_json_in_unselected_fields_is_fatal(discovery, waiting, fragment):
    run, calls, pauses = discovery
    data = '{"items":[{"metadata":{"name":"ops"}}],"extra":' + fragment + '}'
    module = run((0, data), (0, listing("later")))
    with pytest.raises(ValueError):
        if waiting:
            initial(module)
        else:
            module.pod_name(NS, "ops")
    assert len(calls) == 1 and not pauses


def test_valid_surrogate_pair_in_pod_list(discovery):
    run, calls, pauses = discovery
    data = r'{"items":[{"metadata":{"name":"ops"}}],"extra":[{"\ud83d\ude00":"\ud83d\ude00"}]}'
    assert initial(run((0, data))) == "ops"
    assert len(calls) == 1 and not pauses


@pytest.mark.parametrize("waiting", [False, True])
def test_first_name_matches_independent_dns_oracle(discovery, waiting):
    """Compare the first item with a character-based oracle, irrespective of later names."""
    from itertools import product
    from string import ascii_lowercase, digits

    def valid(name):
        alnum = ascii_lowercase + digits
        return 0 < len(name) <= 253 and all(
            part and part[0] in alnum and part[-1] in alnum and all(c in alnum + "-" for c in part)
            for part in name.split(".")
        )

    run, calls, pauses = discovery
    alphabet = "a0-.Aé"
    names = ["".join(chars) for n in range(4) for chars in product(alphabet, repeat=n)]
    names.extend(["a" * 253, "a" * 254, "ops-1.ns", "x\n"])
    for name in names:
        module = run((0, listing(name, "later")))
        if valid(name):
            assert module.pod_name(NS, "ops", allow_empty=waiting) == name
        else:
            with pytest.raises(AssertionError, match="invalid first pod name"):
                module.pod_name(NS, "ops", allow_empty=waiting)
    assert len(calls) == len(names) == 263 and not pauses
