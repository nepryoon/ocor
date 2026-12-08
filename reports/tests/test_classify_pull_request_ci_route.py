"""Contract tests for the CI route, from known Git trees to both CLI outputs."""

import importlib.util
import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest

CLASSIFIER = Path(__file__).resolve().parents[2] / "scripts/classify_pull_request_ci_route.py"
STATE = tuple(
    "reports/development/" + name
    for name in ("EXECUTION_STATE.json", "MODEL_HANDOFF.json", "ITERATION_LOG.md", "TERMINAL_BLOCKED_REPORT.json")
)
DR = "reports/development/decision_requests/"
REQUESTS = (DR + "A.md", DR + "B.md")
# Each path family carries its answer independently of the product classifier.
PATH_FAMILIES = (
    *((path, "state_files") for path in STATE),
    (REQUESTS[0], "single_decision_request"),
    (DR + "décision.md", "single_decision_request"),
    (DR + "nested/A.md", "decision_request_not_direct"),
    (DR + "A.MD", "decision_request_not_markdown"),
    (DR + ".md", "decision_request_not_markdown"),
    (DR + "A.txt", "decision_request_not_markdown"),
    (STATE[0] + ".bak", "outside_closed_list"),
    (STATE[0].replace("STATE", "STΑTE"), "outside_closed_list"),
    ("scripts/classify_pull_request_ci_route.py", "outside_closed_list"),
    ("scripts/run_state_only_ci_path.py", "outside_closed_list"),
    ("scripts/validate_decision_request_format.py", "outside_closed_list"),
    ("reports/tests/test_classify_pull_request_ci_route.py", "outside_closed_list"),
    (".github/workflows/ocor-rccad.yml", "outside_closed_list"),
    ("reports/evidence/G0/record.json", "outside_closed_list"),
)
RAPID_REASONS = {"state_files", "single_decision_request"}


def git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=OCOR Test", "-c", "user.email=test@example.invalid",
         "-c", "commit.gpgSign=false", "-C", str(repo), *args],
        check=True, capture_output=True, timeout=15,
    ).stdout.decode().strip()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "--quiet")
    git(root, "config", "core.filemode", "true")
    return root


def commit(repo, message):
    git(repo, "commit", "--allow-empty", "--quiet", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def write_file(repo, name, data):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def assert_route(repo, base, head, reason):
    answer = repo.parent / "answer"
    answer.write_bytes(b"old answer\n")
    result = subprocess.run(
        [sys.executable, str(CLASSIFIER), "--root", str(repo), "--base", base, "--head", head,
         "--github-output", str(answer)],
        capture_output=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    route = "state_only" if reason in RAPID_REASONS else "full"
    assert json.loads(result.stdout) == {
        "base": base, "head": head, "base_sha": base, "head_sha": head, "merge_base": base,
        "reason": reason, "route": route,
    }
    assert answer.read_bytes() == f"route={route}\n".encode()


def check_text_changes(repo, names, changes, reason):
    for name, change in zip(names, changes, strict=True):
        if change == "M":
            write_file(repo, name, b"before\n")
    git(repo, "add", "-A")
    base = commit(repo, "base")
    for name, change in zip(names, changes, strict=True):
        if change != "-":
            write_file(repo, name, b"after\n")
    git(repo, "add", "-A")
    assert_route(repo, base, commit(repo, "head"), reason)


@pytest.mark.parametrize("changes", tuple(itertools.product("-AM", repeat=4)), ids="".join)
def test_all_state_subsets_at_cli(repo, changes):
    reason = "empty_diff" if changes == ("-",) * 4 else "state_files"
    check_text_changes(repo, STATE, changes, reason)


@pytest.mark.parametrize("changes", tuple(itertools.product("-AM", repeat=3)), ids="".join)
def test_state_and_request_mixtures_at_cli(repo, changes):
    state, *requests = changes
    count = sum(status != "-" for status in requests)
    if state != "-":
        reason = "mixed_state_and_decision_request" if count else "state_files"
    else:
        reason = ("empty_diff", "single_decision_request", "multiple_decision_requests")[count]
    check_text_changes(repo, (STATE[0], *REQUESTS), changes, reason)


@pytest.mark.parametrize(("name", "path_reason"), PATH_FAMILIES)
@pytest.mark.parametrize("operation", (
    "add", "edit", "add_executable", "edit_executable", "chmod", "delete", "rename",
    "binary_add", "binary_edit", "add_link", "replace_with_link", "add_gitlink",
))
def test_file_changes_at_cli(repo, name, path_reason, operation):
    path = repo / name
    if operation in {"edit", "edit_executable", "chmod", "delete", "rename", "binary_edit", "replace_with_link"}:
        write_file(repo, name, b"before\n")
        if operation == "edit_executable":
            path.chmod(0o755)
    git(repo, "add", "-A")
    base = commit(repo, "base")

    reason = path_reason
    if operation in {"add", "edit", "add_executable", "edit_executable"}:
        write_file(repo, name, b"after\n")
        if operation.endswith("_executable"):
            path.chmod(0o755)
    elif operation == "chmod":
        path.chmod(0o755)
        reason = "mode_change"
    elif operation == "delete":
        path.unlink()
        reason = "deletion"
    elif operation == "rename":
        path.rename(path.with_name("renamed.md"))
        reason = "rename"
    elif operation.startswith("binary_"):
        write_file(repo, name, b"bin\x00ary")
        reason = "binary"
    elif operation in {"add_link", "replace_with_link"}:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        path.symlink_to("destination")
        reason = "symlink"
    else:
        assert operation == "add_gitlink"
        reason = "submodule"
    git(repo, "add", "-A")
    if operation == "add_gitlink":
        git(repo, "update-index", "--add", "--cacheinfo", f"160000,{base},{name}")
    assert_route(repo, base, commit(repo, "head"), reason)


def test_order_and_exclusion_from_path_sets():
    spec = importlib.util.spec_from_file_location("ci_route", CLASSIFIER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Impossible paths and statuses in a two-tree checkout are tested at the
    # parsed-entry boundary. Normal additions/modifications also have CLI cases.
    excluded = [
        module.DiffEntry("A", "/absolute"),
        module.DiffEntry("M", DR + "../decision_requests/A.md"),
        module.DiffEntry("U", STATE[0]),
        module.DiffEntry("C100", REQUESTS[1], old_path=REQUESTS[0]),
        module.DiffEntry("T", STATE[0]),
        module.DiffEntry("X", STATE[0]),
        module.DiffEntry("A", "other.md"),
    ]
    for changes in itertools.product("-AM", repeat=6):
        present = [module.DiffEntry(status, name) for name, status in zip((*STATE, *REQUESTS), changes, strict=True)
                   if status != "-"]
        has_state = any(status != "-" for status in changes[:4])
        requests = sum(status != "-" for status in changes[4:])
        rapid = (has_state and not requests) or (not has_state and requests == 1)
        for order in itertools.permutations(present):
            assert module.classify_entries(order)[0] == ("state_only" if rapid else "full"), changes
        for extra in excluded:
            assert module.classify_entries([*present, extra])[0] == "full", changes
            assert module.classify_entries([extra, *present])[0] == "full", changes
