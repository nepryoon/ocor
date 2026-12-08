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


def assert_route(repo, base, head, reason, *, resolved=None):
    answer = repo.parent / "answer"
    answer.write_bytes(b"old answer\n")
    result = subprocess.run(
        [sys.executable, str(CLASSIFIER), "--root", str(repo), "--base", base, "--head", head,
         "--github-output", str(answer)],
        capture_output=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    assert_answer(result.stdout, answer, base, head, reason, resolved or (base, head, base))


def assert_answer(stdout, answer, base, head, reason, resolved):
    base_sha, head_sha, merge_base = resolved
    route = "state_only" if reason in RAPID_REASONS else "full"
    assert json.loads(stdout) == {
        "base": base, "head": head, "base_sha": base_sha, "head_sha": head_sha, "merge_base": merge_base,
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


@pytest.fixture(scope="module")
def classifier():
    spec = importlib.util.spec_from_file_location("ci_route", CLASSIFIER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_order_and_exclusion_from_path_sets(classifier):
    module = classifier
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


def tree_commit(repo, tree, message, *parents):
    parent_args = [arg for parent in parents for arg in ("-p", parent)]
    return git(repo, "commit-tree", tree, "-m", message, *parent_args)


@pytest.mark.parametrize("topology", ("linear", "diverged", "disjoint", "criss-cross"))
@pytest.mark.parametrize("path,reason", (
    (STATE[1], "state_files"), (REQUESTS[1], "single_decision_request"),
    ("source.py", "outside_closed_list"), (None, "empty_diff"),
))
@pytest.mark.parametrize("named_base,named_head", tuple(itertools.product((False, True), repeat=2)))
def test_acquisition_from_known_histories(repo, topology, path, reason, named_base, named_head):
    ancestor = commit(repo, "ancestor")
    # The base side adds unrelated code. An endpoint diff on a diverged PR
    # would see its deletion and send an otherwise eligible PR to full CI.
    base_only = write_file(repo, "base-only.py", b"on the base branch\n")
    git(repo, "add", "-A")
    base_tree = git(repo, "write-tree")
    base_only.unlink()
    if path:
        write_file(repo, path, b"on the PR branch\n")
    git(repo, "add", "-A")
    head_tree = git(repo, "write-tree")
    base = ancestor
    head = tree_commit(repo, head_tree, "topic", ancestor)
    if topology != "linear":
        base = tree_commit(repo, base_tree, "base", ancestor)
    if topology == "disjoint":
        head = tree_commit(repo, head_tree, "independent root")
    elif topology == "criss-cross":
        left, right = base, head
        base = tree_commit(repo, base_tree, "first merge", left, right)
        head = tree_commit(repo, head_tree, "second merge", right, left)
        assert set(git(repo, "merge-base", "--all", base, head).splitlines()) == {left, right}

    git(repo, "update-ref", "refs/heads/base-side", base)
    git(repo, "update-ref", "refs/heads/pr-side", head)
    resolved = (base, head, ancestor)
    if topology in {"disjoint", "criss-cross"}:
        resolved = ("", "", "")
        reason = "git_error"
    assert_route(repo, "base-side" if named_base else base, "pr-side" if named_head else head,
                 reason, resolved=resolved)


@pytest.mark.parametrize("which", ("base", "head", "both"))
@pytest.mark.parametrize("invalid", ("", " \t", "missing-ref", "0" * 40))
def test_unresolved_range(repo, which, invalid):
    valid = commit(repo, "base")
    base = invalid if which in {"base", "both"} else valid
    head = invalid if which in {"head", "both"} else valid
    reason = "git_error" if invalid.strip() else "missing_base_or_head"
    assert_route(repo, base, head, reason, resolved=("", "", ""))


# Responses model a unique ancestor and two regular modified files. Record
# boundaries are explicit, so the oracle never has to parse a production view.
BASE_ID, HEAD_ID, ANCESTOR_ID = ("1" * 40, "2" * 40, "3" * 40)
RESOLVED = (BASE_ID, HEAD_ID, ANCESTOR_ID)
UNRESOLVED = ("", "", "")
ID_STAGES = ("base", "head", "ancestor")
VIEWS = ("--raw", "--numstat", "--name-status")


def modified_records(path):
    name = path.encode() + b"\0"
    meta = b":100644 100644 " + b"a" * 40 + b" " + b"b" * 40
    return {"--raw": meta + b" M\0" + name, "--numstat": b"1\t1\t" + name,
            "--name-status": b"M\0" + name}


def git_responses():
    first, second = map(modified_records, STATE[:2])
    answers = {stage: (oid + "\n").encode() for stage, oid in zip(ID_STAGES, RESOLVED, strict=True)}
    answers.update({view: first[view] + second[view] for view in VIEWS})
    return answers


@pytest.fixture
def check_responses(classifier, monkeypatch, tmp_path, capsys):
    """Call the CLI's actual main; substitute only the local Git process boundary."""
    def check(answers, reason, resolved):
        calls = []

        def respond(cmd, *, timeout, **kwargs):
            assert cmd[:3] == ["git", "-C", str(tmp_path)] and timeout == 120
            args = cmd[3:]
            if args[0] == "rev-parse":
                assert args[1:3] == ["--verify", "--end-of-options"]
                stage = {"base^{commit}": "base", "head^{commit}": "head"}[args[3]]
            elif args[0] == "merge-base":
                assert args[1:] == ["--all", "--end-of-options", BASE_ID, HEAD_ID]
                stage = "ancestor"
            else:
                assert args[0] == "diff" and args[-3:] == ["--end-of-options", ANCESTOR_ID, HEAD_ID]
                stage, = (flag for flag in VIEWS if flag in args)
                assert {"--no-ext-diff", "--no-textconv", "-M", "-z"} <= set(args)
                if stage == "--raw":
                    assert "--no-abbrev" in args
            calls.append(stage)
            reply = answers[stage]
            if isinstance(reply, Exception):
                raise reply
            if reply is None:
                return subprocess.CompletedProcess(cmd, 1, stdout=b"", stderr=b"git failed")
            return subprocess.CompletedProcess(cmd, 0, stdout=reply, stderr=b"")

        monkeypatch.setattr(classifier.subprocess, "run", respond)
        answer = tmp_path / "answer"
        answer.write_bytes(b"stale\n")
        assert classifier.main(["--root", str(tmp_path), "--base", "base", "--head", "head",
                                "--github-output", str(answer)]) == 0
        assert_answer(capsys.readouterr().out, answer, "base", "head", reason, resolved)
        if resolved == UNRESOLVED:
            assert not set(VIEWS).intersection(calls)
        else:
            assert set(calls) == {*ID_STAGES, *VIEWS}
        return calls
    return check


@pytest.mark.parametrize("stage", (*ID_STAGES, *VIEWS))
@pytest.mark.parametrize("fault", ("ok", "exit", "launch", "timeout"))
def test_git_command_outcomes(check_responses, stage, fault):
    answers = git_responses()
    replacements = {
        "ok": answers[stage], "exit": None, "launch": FileNotFoundError("git"),
        "timeout": subprocess.TimeoutExpired(["git"], 120),
    }
    answers[stage] = replacements[fault]
    unresolved = stage in ID_STAGES and fault != "ok"
    calls = check_responses(answers, "state_files" if fault == "ok" else "git_error",
                            UNRESOLVED if unresolved else RESOLVED)
    assert stage in calls
    if fault != "ok" and stage in ("base", "head"):
        assert "ancestor" not in calls


@pytest.mark.parametrize("stage", ID_STAGES)
def test_git_single_object_answer(check_responses, stage):
    answers = git_responses()
    line = answers[stage]
    for malformed in (b"", line[:-1], line[1:], b" " + line, line + b" ", line + line,
                      line[:-1] + b"\r\n", line + b"\0", b"A" + line[1:], b"g" + line[1:],
                      b"\xff" + line[1:], line[:20] + b"\n" + line[20:]):
        check_responses({**answers, stage: malformed}, "git_error", UNRESOLVED)


@pytest.mark.parametrize("view", VIEWS)
@pytest.mark.parametrize("shape", ("ok", "empty", "no_final_nul", "extra_field", "missing_record",
                                   "repeated_record", "reordered", "different_path", "unreadable"))
def test_alignment_of_three_git_views(check_responses, view, shape):
    answers = git_responses()
    first, second = (modified_records(path)[view] for path in STATE[:2])
    choices = {"ok": first + second, "empty": b"", "no_final_nul": (first + second)[:-1],
               "extra_field": first + second + b"\0", "missing_record": second,
               "repeated_record": first + first, "reordered": second + first,
               "different_path": first + modified_records(STATE[2])[view],
               "unreadable": second.replace(STATE[1].encode(), b"\xff") + first}
    answers[view] = choices[shape]
    check_responses(answers, "state_files" if shape == "ok" else "git_error", RESOLVED)


@pytest.mark.parametrize("path", (STATE[0], REQUESTS[0]))
@pytest.mark.parametrize("first_status,second_status", tuple(itertools.product(("A", "M"), repeat=2)))
def test_repeated_destination_in_all_three_views(check_responses, path, first_status, second_status):
    answers = git_responses()
    modified = modified_records(path)
    name = path.encode() + b"\0"
    added = {"--raw": b":000000 100644 " + b"0" * 40 + b" " + b"b" * 40 + b" A\0" + name,
             "--numstat": b"1\t0\t" + name, "--name-status": b"A\0" + name}
    by_status = {"M": modified, "A": added}
    for single in (added, modified):
        check_responses({**answers, **single}, "state_files" if path in STATE else "single_decision_request", RESOLVED)
    for view in VIEWS:
        answers[view] = by_status[first_status][view] + by_status[second_status][view]
    # A two-tree diff has a single destination for each added or modified file.
    check_responses(answers, "git_error", RESOLVED)


@pytest.mark.parametrize("left,right", tuple(itertools.product(
    (b"0", b"17", b"-", b"", b"+1", b"x", b"1\n", b"\xb2"), repeat=2)))
def test_numstat_counter_pair_at_cli(check_responses, left, right):
    answers = git_responses()
    second = modified_records(STATE[1])
    answers["--numstat"] = left + b"\t" + right + b"\t" + STATE[0].encode() + b"\0" + second["--numstat"]
    if left.isdigit() and right.isdigit():
        reason = "state_files"
    elif left == right == b"-":
        reason = "binary"
    else:
        reason = "git_error"
    check_responses(answers, reason, RESOLVED)


@pytest.mark.parametrize("old_mode,new_mode", tuple(itertools.product(
    ("000000", "100644", "100755", "120000", "160000", "100666"), repeat=2)))
@pytest.mark.parametrize("status", ("A", "M"))
def test_raw_mode_and_object_pairs(check_responses, status, old_mode, new_mode):
    answers = git_responses()
    path = STATE[0].encode() + b"\0"
    answers["--name-status"] = status.encode() + b"\0" + path
    answers["--numstat"] = b"1\t0\t" + path
    null = "0" * 40
    ids = (null, "a" * 40, "b" * 40, "0" * 39, "C" * 40)
    for old_oid, new_oid in itertools.product(ids, repeat=2):
        meta = f":{old_mode} {new_mode} {old_oid} {new_oid} {status}"
        answers["--raw"] = meta.encode() + b"\0" + path
        valid = "100666" not in (old_mode, new_mode) and {old_oid, new_oid} <= set(ids[:3])
        if status == "A":
            valid = valid and (old_mode, old_oid) == ("000000", null) and new_mode != "000000" and new_oid != null
        else:
            valid = (valid and "000000" not in (old_mode, new_mode) and null not in (old_oid, new_oid)
                     and (old_mode, old_oid) != (new_mode, new_oid))
        if not valid:
            reason = "git_error"
        elif "160000" in (old_mode, new_mode):
            reason = "submodule"
        elif "120000" in (old_mode, new_mode):
            reason = "symlink"
        elif status == "M" and old_mode != new_mode:
            reason = "mode_change"
        else:
            reason = "state_files"
        check_responses(answers, reason, RESOLVED)


@pytest.mark.parametrize("view", ("--raw", "--name-status", "both"))
@pytest.mark.parametrize("token", (b"M", b"A", b"MM", b"M1", b"?", b"", b"M\n", b"\xff"))
def test_complete_status_and_agreement(check_responses, view, token):
    answers = git_responses()
    record = modified_records(STATE[0])
    answers.update(record)
    if view in ("both", "--raw"):
        answers["--raw"] = record["--raw"].replace(b" M\0", b" " + token + b"\0")
    if view in ("both", "--name-status"):
        answers["--name-status"] = token + record["--name-status"][1:]
    # The fixture contains two non-null sides. Only a complete, matching M is valid.
    check_responses(answers, "state_files" if token == b"M" else "git_error", RESOLVED)


@pytest.mark.parametrize("status,reason", ((b"R100", "rename"), (b"C75", "copy")))
@pytest.mark.parametrize("view", VIEWS)
@pytest.mark.parametrize("shape", ("ok", "other_source", "other_destination", "truncated"))
def test_two_path_records_match_in_every_view(check_responses, status, reason, view, shape):
    answers = git_responses()
    source, dest = (s.encode() + b"\0" for s in STATE[:2])
    names = source + dest
    answers.update({
        "--raw": b":100644 100644 " + b"a" * 40 + b" " + b"b" * 40 + b" " + status + b"\0" + names,
        "--name-status": status + b"\0" + names, "--numstat": b"0\t0\t\0" + names,
    })
    replacement = {"ok": names, "other_source": b"elsewhere\0" + dest,
                   "other_destination": source + b"elsewhere\0", "truncated": source}
    answers[view] = answers[view].removesuffix(names) + replacement[shape]
    check_responses(answers, reason if shape == "ok" else "git_error", RESOLVED)
