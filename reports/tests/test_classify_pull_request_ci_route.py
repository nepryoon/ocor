"""Contract tests for the CI route and the decision-request option bytes."""

import ast
import functools
import hashlib
import importlib.util
import inspect
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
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


# Decision-request bytes. The format CLI on a pull-request diff is below.
FORMAT = Path(__file__).resolve().parents[2] / "scripts/validate_decision_request_format.py"
_GREP_ARGUMENT = r"^[A-Z]?[0-9]{1,2}\. \*\*"
_PLAIN_HEADING = b"## Opzioni"
_QUESTION_HEADING = b"### Opzioni del quesito "
_OPTION_PREFIX = re.compile(br"^([A-Z]?)([0-9]{1,2})\. \*\*")
_HEADINGS = {
    "plain": b"## Opzioni",
    "question": b"### Opzioni del quesito A",
    "spaced": b"## Opzioni ",
}
_PREFIXES = {"1": b"1. **A**", "A1": b"A1. **A**", "100": b"100. **A**"}
_CONTEXTS = {
    "immediate": b"\n",
    "fence": b"\n```\n",
    "other": b"\n# Altro\n",
    "prose": b"\nTesto.\n",
}
_ENDINGS = {"lf": b"\n", "eof": b""}
_ADMITTED = {
    ("plain", "1", "immediate"),
    ("plain", "1", "fence"),
    ("plain", "1", "prose"),
    ("question", "A1", "immediate"),
    ("question", "A1", "fence"),
    ("question", "A1", "prose"),
}
_CELLS = tuple(
    (heading, prefix, context, ending)
    for heading in _HEADINGS
    for prefix in _PREFIXES
    for context in _CONTEXTS
    for ending in _ENDINGS
)
_SHAPES = {
    "one": (b"1",),
    "two": (b"1", b"2"),
    "dup": (b"1", b"1"),
    "hole": (b"1", b"3"),
    "start": (b"2",),
    "zero": (b"0",),
    "double_zero": (b"00",),
    "pad": (b"01",),
    "pad_dup": (b"1", b"01"),
    "nine": (b"9",),
    "ten": tuple(str(number).encode() for number in range(1, 11)),
    "jump": (b"1", b"10"),
    "ninety_nine": (b"99",),
    "hundred_ignored": (b"1", b"100", b"2"),
    "only_hundred": (b"100",),
}
_OPTION_LINE = {"plain": b"1. **A**", "letter": b"A1. **A**"}
_TITLES = (
    ("exact_plain", b"## Opzioni", "plain", None),
    ("cr", b"## Opzioni\r", "plain", "outside_heading"),
    ("indent", b" ## Opzioni", "plain", "outside_heading"),
    ("trailing_space", b"## Opzioni ", "plain", "outside_heading"),
    ("foreign", b"## Options", "plain", "outside_heading"),
    ("one_hash", b"# Opzioni", "plain", "outside_heading"),
    ("three_hash", b"### Opzioni", "plain", "outside_heading"),
    ("exact_question", b"### Opzioni del quesito A", "letter", None),
    ("question_cr", b"### Opzioni del quesito A\r", "letter", "outside_heading"),
    ("question_space", b"### Opzioni del quesito A ", "letter", "outside_heading"),
    ("question_two_letters", b"### Opzioni del quesito AB", "letter", "outside_heading"),
    ("question_lower", b"### Opzioni del quesito a", "letter", "outside_heading"),
    ("question_empty", b"### Opzioni del quesito ", "letter", "outside_heading"),
    ("question_punct", b"### Opzioni del quesito A.", "letter", "outside_heading"),
    ("question_other_letter", b"### Opzioni del quesito B", "letter", "outside_heading"),
    ("plain_rejects_letter", b"## Opzioni", "letter", "outside_heading"),
    ("question_rejects_plain", b"### Opzioni del quesito A", "plain", "outside_heading"),
)
_BYTES = (
    ("closed_fence", b"## Opzioni\n```\n1. **A**\n```\n", None),
    ("crlf_title", b"## Opzioni\r\n1. **A**\n", "outside_heading"),
    ("cr_on_option", b"## Opzioni\n1. **A**\r\n", None),
    ("before_heading", b"1. **A**\n## Opzioni\n", "outside_heading"),
    ("prose_then_heading", b"Testo.\n## Opzioni\n1. **A**\n", None),
    ("hash_stops", b"## Opzioni\n1. **A**\n# nota\n2. **B**\n", "outside_heading"),
    ("reopen_after_hash", b"## Opzioni\n1. **A**\n# nota\n## Opzioni\n2. **B**\n", None),
    ("continue_heading", b"## Opzioni\n1. **A**\n## Opzioni\n2. **B**\n", None),
    ("restart_heading", b"## Opzioni\n1. **A**\n## Opzioni\n1. **B**\n", "numbering"),
    ("mixed", b"## Opzioni\n1. **A**\n### Opzioni del quesito A\nA1. **B**\n", "mixed_family"),
    ("letter_under_plain", b"## Opzioni\n1. **A**\nA1. **B**\n", "outside_heading"),
    ("three_digit_beside", b"## Opzioni\n100. **Z**\n1. **A**\n", None),
    ("only_three_digit", b"## Opzioni\n100. **Z**\n", "no_counted_line"),
    ("empty", b"", "no_counted_line"),
    ("heading_only", b"## Opzioni\n", "no_counted_line"),
    ("uncounted_text", b"## Opzioni\nnota\n- 1. **A**\n1) **A**\n1. **A**\n", None),
    ("nul_split_option", b"## Opzioni\n\x001. **A**\n", None),
    ("nul_two_without_heading", b"1. **A**\x00\x002. **B**\n", "outside_heading"),
    ("nul_two_under_heading", b"## Opzioni\n1. **A**\x002. **B**\n", None),
    ("question_switch", b"### Opzioni del quesito A\nA1. **A**\n### Opzioni del quesito B\nB1. **B**\n### Opzioni del quesito A\nA2. **C**\n", None),
    ("question_repeat_number", b"### Opzioni del quesito A\nA1. **A**\n### Opzioni del quesito A\nA1. **B**\n", "numbering"),
    ("question_hole_other_letter", b"### Opzioni del quesito A\nA1. **A**\n### Opzioni del quesito B\nB2. **B**\n", "numbering"),
    ("letters_independent_order", b"### Opzioni del quesito B\nB1. **A**\n### Opzioni del quesito A\nA1. **B**\n", None),
    ("body_empty", b"## Opzioni\n1. **\n", None),
    ("body_punct", b"## Opzioni\n1. **...\n", None),
    ("body_opaque", b"## Opzioni\n1. **\xff**\n", None),
    ("tail_text", b"## Opzioni\n1. **A** resto\n", None),
    ("option_then_prose", b"## Opzioni\n1. **A**\nfine\n", None),
    ("first_is_two", b"## Opzioni\n2. **A**\n", "numbering"),
    ("leading_zeros", b"## Opzioni\n01. **A**\n02. **B**\n", None),
    ("zero_value", b"## Opzioni\n0. **A**\n", "numbering"),
)


def cell_bytes(heading, prefix, context, ending):
    return _HEADINGS[heading] + _CONTEXTS[context] + _PREFIXES[prefix] + _ENDINGS[ending]


def cell_reason(heading, prefix, context):
    if (heading, prefix, context) in _ADMITTED:
        return None
    if prefix == "100":
        return "no_counted_line"
    return "outside_heading"


def sequence_bytes(family, labels, ending):
    heading = b"## Opzioni\n" if family == "plain" else b"### Opzioni del quesito A\n"
    rows = []
    for label in labels:
        token = label if family == "plain" else b"A" + label
        rows.append(token + b". **A**")
    blob = heading + b"\n".join(rows)
    if rows and ending == "lf":
        blob += b"\n"
    return blob


def sequence_reason(labels):
    numbers = [int(label) for label in labels if re.fullmatch(rb"[0-9]{1,2}", label)]
    if not numbers:
        return "no_counted_line"
    if numbers != list(range(1, len(numbers) + 1)):
        return "numbering"
    return None


def po_grep(data):
    """The PO count command, on the same bytes the product receives."""
    with tempfile.NamedTemporaryFile() as handle:
        handle.write(data)
        handle.flush()
        result = subprocess.run(
            ["grep", "-cE", _GREP_ARGUMENT, handle.name],
            capture_output=True,
            env={**os.environ, "LC_ALL": "C"},
            timeout=15,
        )
    assert result.returncode in (0, 1), result.stderr
    body = result.stdout[:-1]
    assert result.stdout.endswith(b"\n") and body.isdigit()
    assert len(body) == 1 or not body.startswith(b"0")
    count = int(body)
    assert (result.returncode == 0) is (count > 0)
    return count, result.stdout


def lf_only_count(data):
    """A line split that GNU grep does not use when a NUL is present."""
    parts = data.split(b"\n")
    if parts[-1:] == [b""]:
        parts = parts[:-1]
    pattern = re.compile(br"^[A-Z]?[0-9]{1,2}\. \*\*")
    return sum(pattern.match(part) is not None for part in parts)


def _records(data):
    found = []
    start = 0
    for index, byte in enumerate(data):
        if byte in (0x0A, 0x00):
            found.append((start, data[start:index]))
            start = index + 1
    if start < len(data) or not data:
        found.append((start, data[start:]))
    return found


def _heading_name(record):
    if record == _PLAIN_HEADING:
        return "plain"
    if len(record) == len(_QUESTION_HEADING) + 1 and record.startswith(_QUESTION_HEADING):
        letter = record[-1:]
        if b"A" <= letter <= b"Z":
            return letter.decode("ascii")
    return None


def oracle(data):
    """Labels, positions and the decision, without the product parser."""
    count, _stdout = po_grep(data)
    section = None
    lines = []
    for index, (offset, record) in enumerate(_records(data)):
        heading = _heading_name(record)
        if heading is not None:
            section = heading
            continue
        if record.startswith(b"#"):
            section = None
            continue
        matched = _OPTION_PREFIX.match(record)
        if matched is None:
            continue
        letter = matched.group(1).decode("ascii") or None
        lines.append(
            (
                offset,
                index,
                (matched.group(1) + matched.group(2)).decode("ascii"),
                int(matched.group(2)),
                letter,
                section if _line_in_section(letter, section) else None,
            )
        )
    assert len(lines) == count
    return _decision(lines), count, lines


def _line_in_section(letter, section):
    if section == "plain":
        return letter is None
    return letter is not None and letter == section


def _decision(lines):
    if not lines:
        return "no_counted_line"
    if any(line[5] is None for line in lines):
        return "outside_heading"
    letters = {line[4] for line in lines}
    if None in letters and len(letters) > 1:
        return "mixed_family"
    grouped = {}
    for line in lines:
        grouped.setdefault(line[4], []).append(line[3])
    for numbers in grouped.values():
        if numbers != list(range(1, len(numbers) + 1)):
            return "numbering"
    return None


@functools.lru_cache(maxsize=1)
def load_format():
    spec = importlib.util.spec_from_file_location("decision_request_format", FORMAT)
    if spec is None or spec.loader is None:
        raise AssertionError(f"missing format module: {FORMAT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _published(result):
    return tuple(
        (line.offset, line.index, line.label, line.number, line.letter, line.section)
        for line in result.lines
    )


def assert_format(data, reason):
    expected, count, lines = oracle(data)
    assert expected == reason
    result = load_format().assess_bytes(data)
    assert result.count == count
    assert result.ok is (reason is None)
    assert result.reason == reason
    assert _published(result) == tuple(lines)
    return result


@pytest.mark.parametrize(("heading", "prefix", "context", "ending"), _CELLS)
def test_heading_prefix_context_and_ending(heading, prefix, context, ending):
    assert_format(cell_bytes(heading, prefix, context, ending), cell_reason(heading, prefix, context))


@pytest.mark.parametrize("family", ("plain", "letter"))
@pytest.mark.parametrize("ending", ("lf", "eof"))
@pytest.mark.parametrize(("shape", "labels"), tuple(_SHAPES.items()))
def test_family_counters_and_numeric_values(family, ending, shape, labels):
    assert_format(sequence_bytes(family, labels, ending), sequence_reason(labels))


@pytest.mark.parametrize(("name", "title", "family", "reason"), _TITLES)
def test_exact_heading_bytes(name, title, family, reason):
    assert_format(title + b"\n" + _OPTION_LINE[family] + b"\n", reason)


@pytest.mark.parametrize(("name", "data", "reason"), _BYTES, ids=[case[0] for case in _BYTES])
def test_format_bytes_path_and_cli(name, data, reason, tmp_path):
    result = assert_format(data, reason)
    if name == "closed_fence":
        assert _published(result) == ((15, 2, "1", 1, None, "plain"),)
    if name == "leading_zeros":
        assert [(line.label, line.number) for line in result.lines] == [("01", 1), ("02", 2)]
    if name == "zero_value":
        assert result.count == 1
        assert (result.lines[0].label, result.lines[0].number) == ("0", 0)
    if name == "three_digit_beside":
        assert [line.label for line in result.lines] == ["1"]
    if name == "question_switch":
        assert [(line.letter, line.number, line.section) for line in result.lines] == [
            ("A", 1, "A"),
            ("B", 1, "B"),
            ("A", 2, "A"),
        ]
    if name.startswith("nul_"):
        assert lf_only_count(data) != result.count
    path = tmp_path / "request.md"
    path.write_bytes(data)
    module = load_format()
    via_path = module.assess_path(path)
    assert (via_path.ok, via_path.reason, via_path.count, _published(via_path)) == (
        result.ok,
        result.reason,
        result.count,
        _published(result),
    )
    completed = subprocess.run(
        [sys.executable, str(FORMAT), "--path", str(path)],
        capture_output=True,
        timeout=20,
    )
    assert completed.returncode == (0 if result.ok else 1)
    payload = json.loads(completed.stdout)
    assert payload["ok"] is result.ok
    assert payload["reason"] == result.reason
    assert payload["count"] == result.count
    assert payload["lines"] == [
        {
            "index": line.index,
            "label": line.label,
            "letter": line.letter,
            "number": line.number,
            "offset": line.offset,
            "section": line.section,
        }
        for line in result.lines
    ]


def test_missing_path_is_a_read_error(tmp_path):
    missing = tmp_path / "missing.md"
    result = load_format().assess_path(missing)
    assert result.ok is False
    assert result.reason == "read_error"
    assert result.count is None
    assert result.lines == ()
    completed = subprocess.run(
        [sys.executable, str(FORMAT), "--path", str(missing)],
        capture_output=True,
        timeout=20,
    )
    assert completed.returncode == 1
    payload = json.loads(completed.stdout)
    assert payload["reason"] == "read_error"
    assert payload["count"] is None
    assert payload["lines"] == []


def test_directory_path_is_a_read_error(tmp_path):
    result = load_format().assess_path(tmp_path)
    assert result.ok is False
    assert result.reason == "read_error"
    assert result.count is None


# Format CLI on a pull-request range. An empty selection is success. A Git or
# blob failure is a reason, and it still names the files already selected.
VALID_REQUEST = b"## Opzioni\n1. **A**\n"
INVALID_REQUEST = b"## Opzioni\n2. **A**\n"
NUL_REQUEST = b"## Opzioni\n1. **A**\x002. **B**\n"
FORMAT_BASE, FORMAT_HEAD, FORMAT_ANCESTOR = ("1" * 40, "2" * 40, "3" * 40)
EMPTY_DIFF = {"files": [], "ok": True, "path": "", "reason": None, "results": []}
GIT_ERROR = {"files": [], "ok": False, "path": "", "reason": "git_error", "results": []}
USAGE = {"files": [], "ok": False, "path": "", "reason": "usage", "results": []}


def run_format(*args):
    return subprocess.run(
        [sys.executable, str(FORMAT), *args],
        capture_output=True,
        timeout=30,
    )


def format_range(repo, base, head):
    completed = run_format("--root", str(repo), "--base", base, "--head", head)
    payload = json.loads(completed.stdout)
    assert set(payload) == {"files", "ok", "path", "reason", "results"}
    return completed.returncode, payload


def file_result(path, data):
    """The diff row for one blob, from the byte oracle rather than the CLI."""
    result = load_format().assess_bytes(data)
    return {
        "count": result.count,
        "lines": [
            {
                "index": line.index,
                "label": line.label,
                "letter": line.letter,
                "number": line.number,
                "offset": line.offset,
                "section": line.section,
            }
            for line in result.lines
        ],
        "ok": result.ok,
        "path": path,
        "reason": result.reason,
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def format_name_status(*records):
    blob = b""
    for record in records:
        for part in record:
            blob += (part.encode() if isinstance(part, str) else part) + b"\0"
    return blob


def resolved_format_answers(diff=b"", blobs=None):
    answers = {
        "base": (FORMAT_BASE + "\n").encode(),
        "head": (FORMAT_HEAD + "\n").encode(),
        "ancestor": (FORMAT_ANCESTOR + "\n").encode(),
        "diff": diff,
    }
    for path, blob in (blobs or {}).items():
        answers[("blob", path)] = blob
    return answers


@pytest.fixture
def format_git(monkeypatch, capsys, tmp_path):
    """Call the format CLI. Substitute only its Git process boundary."""
    module = load_format()
    real_run = subprocess.run
    root = tmp_path / "repo"
    root.mkdir()

    def check(answers, *, base="base", head="head"):
        calls = []
        forwarded = []

        def respond(cmd, *, timeout, **kwargs):
            if cmd[0] != "git":
                forwarded.append(list(cmd))
                return real_run(cmd, timeout=timeout, **kwargs)
            assert timeout == 120, timeout
            assert cmd[1:3] == ["-C", str(root)]
            spec = tuple(cmd[3:])
            calls.append(spec)
            if spec[0] == "rev-parse":
                assert spec[1:3] == ("--verify", "--end-of-options")
                key = {"base^{commit}": "base", "head^{commit}": "head"}[spec[3]]
            elif spec[0] == "merge-base":
                assert spec == (
                    "merge-base", "--all", "--end-of-options", FORMAT_BASE, FORMAT_HEAD,
                )
                key = "ancestor"
            elif spec[0] == "diff":
                assert spec == (
                    "diff", "--no-ext-diff", "--no-textconv", "-M", "--name-status", "-z",
                    "--end-of-options", FORMAT_ANCESTOR, FORMAT_HEAD,
                )
                key = "diff"
            else:
                assert spec[:3] == ("cat-file", "blob", "--end-of-options"), spec
                prefix = FORMAT_HEAD + ":"
                assert spec[3].startswith(prefix)
                key = ("blob", spec[3][len(prefix):])
            reply = answers[key]
            if isinstance(reply, BaseException):
                raise reply
            if reply is None:
                return subprocess.CompletedProcess(cmd, 1, stdout=b"", stderr=b"fail")
            return subprocess.CompletedProcess(cmd, 0, stdout=reply, stderr=b"")

        monkeypatch.setattr(module.subprocess, "run", respond)
        code = module.main(["--root", str(root), "--base", base, "--head", head])
        payload = json.loads(capsys.readouterr().out)
        return code, payload, calls, forwarded

    return check


@pytest.mark.parametrize("args", (
    [],
    ["--base", "x"],
    ["--head", "x"],
    ["--root", "."],
    ["--path", "a", "--base", "x"],
    ["--path", "a", "--head", "x"],
    ["--path", "a", "--base", "x", "--head", "y"],
    ["--base", "x", "--head", "y", "--path", "a"],
))
def test_format_cli_usage_is_json(args):
    completed = run_format(*args)
    assert completed.returncode == 1
    assert json.loads(completed.stdout) == USAGE


def test_format_cli_refuses_a_real_path_mixed_with_a_range(tmp_path):
    path = tmp_path / "request.md"
    path.write_bytes(VALID_REQUEST)
    completed = run_format("--path", str(path), "--base", "base", "--head", "head")
    assert completed.returncode == 1
    assert json.loads(completed.stdout) == USAGE


def test_format_diff_empty_range_is_success(repo):
    base = commit(repo, "empty")
    assert format_range(repo, base, base) == (0, EMPTY_DIFF)


def test_format_diff_missing_object_is_git_error(repo):
    head = commit(repo, "head")
    assert format_range(repo, "0" * 40, head) == (1, GIT_ERROR)
    assert format_range(repo, head, "missing-ref") == (1, GIT_ERROR)


@pytest.mark.parametrize("base,head", ((" ", "head"), ("base", "\t"), ("", "head"), ("base", "")))
def test_format_diff_blank_ref_is_git_error(repo, base, head):
    commit(repo, "head")
    assert format_range(repo, base, head) == (1, GIT_ERROR)


@pytest.mark.parametrize("path", (
    DR + "nested/A.md",
    DR + "A.MD",
    DR + "A.txt",
    DR + ".md",
    DR + "A.md.bak",
    "scripts/note.py",
    "reports/development/EXECUTION_STATE.json",
))
def test_format_diff_ignores_unselected_additions(repo, path):
    base = commit(repo, "base")
    write_file(repo, path, INVALID_REQUEST)
    git(repo, "add", "-A")
    assert format_range(repo, base, commit(repo, "head")) == (0, EMPTY_DIFF)


def test_format_diff_ignores_delete_and_rename(repo):
    source = DR + "A.md"
    destination = DR + "B.md"
    write_file(repo, source, INVALID_REQUEST)
    git(repo, "add", "-A")
    base = commit(repo, "base")
    (repo / source).unlink()
    git(repo, "add", "-A")
    assert format_range(repo, base, commit(repo, "delete")) == (0, EMPTY_DIFF)

    write_file(repo, source, INVALID_REQUEST)
    git(repo, "add", "-A")
    renamed_from = commit(repo, "restore")
    git(repo, "mv", source, destination)
    renamed = commit(repo, "rename")
    status = subprocess.run(
        ["git", "-C", str(repo), "diff", "-M", "--name-status", renamed_from, renamed],
        check=True, capture_output=True, text=True, timeout=15,
    ).stdout
    assert status.split("\t", 1)[0].startswith("R")
    assert format_range(repo, renamed_from, renamed) == (0, EMPTY_DIFF)


def test_format_diff_reads_the_head_blob_not_the_base_or_worktree(repo):
    path = DR + "A.md"
    base_blob = b"## Opzioni\n1. **BASE**\n"
    head_blob = b"## Opzioni\n1. **HEAD**\n"
    dirty = b"## Opzioni\n2. **DIRTY**\n"
    write_file(repo, path, base_blob)
    git(repo, "add", "-A")
    base = commit(repo, "base")
    write_file(repo, path, head_blob)
    git(repo, "add", "-A")
    head = commit(repo, "head")
    write_file(repo, path, dirty)
    write_file(repo, DR + "UNTRACKED.md", INVALID_REQUEST)
    git(repo, "update-ref", "refs/heads/base-side", base)
    git(repo, "update-ref", "refs/heads/pr-side", head)
    code, payload = format_range(repo, "base-side", "pr-side")
    shown = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "blob", f"{head}:{path}"],
        check=True, capture_output=True, timeout=15,
    ).stdout
    assert shown == head_blob
    assert code == 0
    assert payload["files"] == [path]
    assert payload["path"] == ""
    assert payload["reason"] is None
    assert payload["results"] == [file_result(path, head_blob)]
    digest = payload["results"][0]["sha256"]
    assert digest == hashlib.sha256(shown).hexdigest()
    assert digest != hashlib.sha256(base_blob).hexdigest()
    assert digest != hashlib.sha256(dirty).hexdigest()
    assert (repo / path).read_bytes() == dirty


def test_format_diff_added_nul_blob_matches_cat_file(repo):
    path = DR + "A.md"
    base = commit(repo, "base")
    write_file(repo, path, NUL_REQUEST)
    git(repo, "add", "-A")
    head = commit(repo, "add")
    write_file(repo, path, b"worktree is not the blob")
    code, payload = format_range(repo, base, head)
    assert code == 0
    assert payload["results"] == [file_result(path, NUL_REQUEST)]


def test_format_diff_modify_to_invalid_reports_the_head(repo):
    path = DR + "A.md"
    write_file(repo, path, VALID_REQUEST)
    git(repo, "add", "-A")
    base = commit(repo, "base")
    write_file(repo, path, INVALID_REQUEST)
    git(repo, "add", "-A")
    head = commit(repo, "head")
    code, payload = format_range(repo, base, head)
    assert code == 1
    assert payload["files"] == [path]
    assert payload["path"] == path
    assert payload["reason"] == "numbering"
    assert payload["results"] == [file_result(path, INVALID_REQUEST)]


def test_format_diff_reports_every_file_and_the_first_failure(repo):
    blobs = {
        DR + "A.md": VALID_REQUEST,
        DR + "B.md": INVALID_REQUEST,
        DR + "C.md": NUL_REQUEST,
    }
    base = commit(repo, "base")
    for path, data in blobs.items():
        write_file(repo, path, data)
    git(repo, "add", "-A")
    code, payload = format_range(repo, base, commit(repo, "head"))
    ordered = sorted(blobs)
    assert code == 1
    assert payload["ok"] is False
    assert payload["files"] == ordered
    assert payload["path"] == DR + "B.md"
    assert payload["reason"] == "numbering"
    assert payload["results"] == [file_result(path, blobs[path]) for path in ordered]


def test_format_diff_skips_unchanged_history_and_untracked_files(repo):
    old = DR + "OLD.md"
    new = DR + "NEW.md"
    write_file(repo, old, INVALID_REQUEST)
    git(repo, "add", "-A")
    base = commit(repo, "history")
    write_file(repo, new, VALID_REQUEST)
    git(repo, "add", "-A")
    head = commit(repo, "add")
    write_file(repo, old, b"dirty historical bytes\n")
    write_file(repo, DR + "UNTRACKED.md", INVALID_REQUEST)
    code, payload = format_range(repo, base, head)
    assert code == 0
    assert payload["files"] == [new]
    assert payload["path"] == ""
    assert payload["results"] == [file_result(new, VALID_REQUEST)]


def test_format_diff_unicode_name(repo):
    path = DR + "décision.md"
    base = commit(repo, "base")
    write_file(repo, path, VALID_REQUEST)
    git(repo, "add", "-A")
    code, payload = format_range(repo, base, commit(repo, "head"))
    assert code == 0
    assert payload["files"] == [path]
    assert payload["results"] == [file_result(path, VALID_REQUEST)]


def test_format_diff_uses_the_unique_merge_base(repo):
    path = DR + "A.md"
    write_file(repo, path, VALID_REQUEST)
    git(repo, "add", "-A")
    ancestor = commit(repo, "ancestor")
    write_file(repo, path, INVALID_REQUEST)
    git(repo, "add", "-A")
    base_tree = git(repo, "write-tree")
    write_file(repo, path, VALID_REQUEST)
    git(repo, "add", "-A")
    head_tree = git(repo, "write-tree")
    base = tree_commit(repo, base_tree, "base", ancestor)
    head = tree_commit(repo, head_tree, "head", ancestor)
    assert format_range(repo, base, head) == (0, EMPTY_DIFF)


def test_format_diff_diverged_history_reads_the_added_head_blob(repo):
    ancestor = commit(repo, "ancestor")
    write_file(repo, "base-only.py", b"base side\n")
    git(repo, "add", "-A")
    base_tree = git(repo, "write-tree")
    (repo / "base-only.py").unlink()
    path = DR + "A.md"
    write_file(repo, path, VALID_REQUEST)
    git(repo, "add", "-A")
    head_tree = git(repo, "write-tree")
    base = tree_commit(repo, base_tree, "base", ancestor)
    head = tree_commit(repo, head_tree, "topic", ancestor)
    code, payload = format_range(repo, base, head)
    assert code == 0
    assert payload["files"] == [path]
    assert payload["results"] == [file_result(path, VALID_REQUEST)]


@pytest.mark.parametrize("topology", ("disjoint", "criss-cross"))
def test_format_diff_ambiguous_ancestry_is_git_error(repo, topology):
    ancestor = commit(repo, "ancestor")
    base_only = write_file(repo, "base-only.py", b"on the base branch\n")
    git(repo, "add", "-A")
    base_tree = git(repo, "write-tree")
    base_only.unlink()
    write_file(repo, DR + "A.md", VALID_REQUEST)
    git(repo, "add", "-A")
    head_tree = git(repo, "write-tree")
    base = tree_commit(repo, base_tree, "base", ancestor)
    head = tree_commit(repo, head_tree, "topic", ancestor)
    if topology == "disjoint":
        head = tree_commit(repo, head_tree, "independent root")
        failed = subprocess.run(
            ["git", "-C", str(repo), "merge-base", "--all", base, head],
            capture_output=True, timeout=15,
        )
        assert failed.returncode != 0
    else:
        left, right = base, head
        base = tree_commit(repo, base_tree, "first merge", left, right)
        head = tree_commit(repo, head_tree, "second merge", right, left)
        assert len(set(git(repo, "merge-base", "--all", base, head).splitlines())) == 2
    assert format_range(repo, base, head) == (1, GIT_ERROR)


def test_format_diff_commands_read_only_the_selected_head_blob(format_git):
    path = DR + "A.md"
    code, payload, calls, forwarded = format_git(resolved_format_answers(
        format_name_status(("A", path)), {path: VALID_REQUEST},
    ))
    assert code == 0
    assert calls == [
        ("rev-parse", "--verify", "--end-of-options", "base^{commit}"),
        ("rev-parse", "--verify", "--end-of-options", "head^{commit}"),
        ("merge-base", "--all", "--end-of-options", FORMAT_BASE, FORMAT_HEAD),
        (
            "diff", "--no-ext-diff", "--no-textconv", "-M", "--name-status", "-z",
            "--end-of-options", FORMAT_ANCESTOR, FORMAT_HEAD,
        ),
        ("cat-file", "blob", "--end-of-options", f"{FORMAT_HEAD}:{path}"),
    ]
    assert forwarded
    assert all(cmd[:2] == ["grep", "-cE"] for cmd in forwarded)
    assert all("decision_requests" not in cmd[-1] for cmd in forwarded)
    assert payload["path"] == ""
    assert payload["results"] == [file_result(path, VALID_REQUEST)]


def test_format_diff_empty_selection_does_not_read_blobs(format_git):
    code, payload, calls, forwarded = format_git(resolved_format_answers(b""))
    assert (code, payload) == (0, EMPTY_DIFF)
    assert calls[-1][0] == "diff"
    assert all(call[0] != "cat-file" for call in calls)
    assert forwarded == []


@pytest.mark.parametrize("record", (
    ("A", "scripts/a.py"),
    ("M", "README.md"),
    ("D", DR + "A.md"),
    ("T", DR + "A.md"),
    ("U", DR + "A.md"),
    ("X", DR + "A.md"),
    ("B", DR + "A.md"),
    ("R100", DR + "A.md", DR + "B.md"),
    ("C75", DR + "A.md", DR + "B.md"),
    ("A", DR + "nested/A.md"),
    ("A", DR + "A.MD"),
    ("A", DR + "A.txt"),
    ("A", DR + ".md"),
    ("A", DR + "../decision_requests/A.md"),
    ("A", "/tmp/A.md"),
    ("M", DR + "A.md/extra.md"),
))
def test_format_diff_well_formed_non_targets_are_empty(format_git, record):
    code, payload, calls, forwarded = format_git(resolved_format_answers(format_name_status(record)))
    assert (code, payload) == (0, EMPTY_DIFF)
    assert all(call[0] != "cat-file" for call in calls)
    assert forwarded == []


@pytest.mark.parametrize("diff", (
    b"A\0file",
    b"A\0file\0\0",
    b"?\0file\0",
    b"\0",
    b"A\0\0",
    b"A\0\xff\0",
    b"MM\0file\0",
    b"R100\0old\0",
    b"R\0old\0new\0",
    b"A\0src/a.py\0A\0src/a.py\0",
    b"M\0" + (DR + "A.md").encode() + b"\0A\0" + (DR + "A.md").encode() + b"\0",
    b" \0file\0",
    b"A\n\0file\0",
))
def test_format_diff_malformed_record_is_git_error(format_git, diff):
    code, payload, calls, forwarded = format_git(resolved_format_answers(diff))
    assert (code, payload) == (1, GIT_ERROR)
    assert all(call[0] != "cat-file" for call in calls)
    assert forwarded == []


def test_format_diff_malformed_tail_is_not_a_pass(format_git):
    path = DR + "A.md"
    diff = format_name_status(("A", path)) + b"\0"
    code, payload, calls, _forwarded = format_git(resolved_format_answers(diff, {path: VALID_REQUEST}))
    assert (code, payload) == (1, GIT_ERROR)
    assert all(call[0] != "cat-file" for call in calls)


@pytest.mark.parametrize("stage", ("base", "head", "ancestor", "diff"))
@pytest.mark.parametrize("fault", ("exit", "launch", "timeout"))
def test_format_diff_git_fault_is_not_an_empty_pass(format_git, stage, fault):
    path = DR + "A.md"
    answers = resolved_format_answers(format_name_status(("A", path)), {path: VALID_REQUEST})
    answers[stage] = {
        "exit": None,
        "launch": FileNotFoundError("git"),
        "timeout": subprocess.TimeoutExpired(["git"], 120),
    }[fault]
    code, payload, calls, forwarded = format_git(answers)
    assert (code, payload) == (1, GIT_ERROR)
    assert all(call[0] != "cat-file" for call in calls)
    assert forwarded == []
    if stage in {"base", "head"}:
        assert all(call[0] not in {"merge-base", "diff"} for call in calls)
    if stage == "ancestor":
        assert all(call[0] != "diff" for call in calls)


@pytest.mark.parametrize("blob", (
    b"",
    b"1" * 40,
    b"1" * 40 + b"\n\n",
    b" " + b"1" * 40 + b"\n",
    b"1" * 39 + b"\n",
    b"G" + b"1" * 39 + b"\n",
    (b"1" * 40 + b"\n") * 2,
    b"1" * 40 + b"\r\n",
    b"1" * 40 + b"\n\0",
))
def test_format_diff_commit_answer_is_never_trimmed(format_git, blob):
    answers = resolved_format_answers()
    answers["base"] = blob
    code, payload, calls, _forwarded = format_git(answers)
    assert (code, payload) == (1, GIT_ERROR)
    assert all(call[0] not in {"merge-base", "diff", "cat-file"} for call in calls)


@pytest.mark.parametrize("base,head", ((" ", "head"), ("base", "\t"), ("", "")))
def test_format_diff_blank_ref_does_not_call_git(format_git, base, head):
    code, payload, calls, forwarded = format_git({}, base=base, head=head)
    assert calls == []
    assert forwarded == []
    assert (code, payload) == (1, GIT_ERROR)


def test_format_diff_read_error_keeps_every_selected_file(format_git):
    first, second = DR + "A.md", DR + "B.md"
    answers = resolved_format_answers(
        format_name_status(("M", second), ("A", first)),
        {first: VALID_REQUEST, second: INVALID_REQUEST},
    )
    answers[("blob", first)] = None
    code, payload, calls, _forwarded = format_git(answers)
    assert code == 1
    assert payload["ok"] is False
    assert payload["files"] == [first, second]
    assert payload["path"] == first
    assert payload["reason"] == "read_error"
    assert payload["results"][0]["sha256"] is None
    assert payload["results"][0]["reason"] == "read_error"
    assert payload["results"][0]["count"] is None
    assert payload["results"][1] == file_result(second, INVALID_REQUEST)
    assert [call for call in calls if call[0] == "cat-file"] == [
        ("cat-file", "blob", "--end-of-options", f"{FORMAT_HEAD}:{first}"),
        ("cat-file", "blob", "--end-of-options", f"{FORMAT_HEAD}:{second}"),
    ]


def test_format_diff_blob_timeout_is_a_read_error(format_git):
    path = DR + "A.md"
    answers = resolved_format_answers(format_name_status(("A", path)), {path: VALID_REQUEST})
    answers[("blob", path)] = subprocess.TimeoutExpired(["git"], 120)
    code, payload, _calls, _forwarded = format_git(answers)
    assert code == 1
    assert payload["reason"] == "read_error"
    assert payload["files"] == [path]
    assert payload["results"][0]["sha256"] is None
    assert payload["results"][0]["ok"] is False


def test_format_diff_sorts_paths_and_keeps_both_results(format_git):
    first, second = DR + "A.md", DR + "B.md"
    code, payload, calls, _forwarded = format_git(resolved_format_answers(
        format_name_status(("A", second), ("M", first)),
        {first: VALID_REQUEST, second: NUL_REQUEST},
    ))
    assert code == 0
    assert payload["files"] == [first, second]
    assert payload["path"] == ""
    assert payload["reason"] is None
    assert payload["results"] == [
        file_result(first, VALID_REQUEST), file_result(second, NUL_REQUEST),
    ]
    assert [call for call in calls if call[0] == "cat-file"] == [
        ("cat-file", "blob", "--end-of-options", f"{FORMAT_HEAD}:{first}"),
        ("cat-file", "blob", "--end-of-options", f"{FORMAT_HEAD}:{second}"),
    ]


def test_format_diff_first_sorted_failure_is_the_reason(format_git):
    first, second = DR + "A.md", DR + "M.md"
    code, payload, _calls, _forwarded = format_git(resolved_format_answers(
        format_name_status(("A", second), ("A", first)),
        {first: INVALID_REQUEST, second: INVALID_REQUEST},
    ))
    assert code == 1
    assert payload["path"] == first
    assert payload["reason"] == "numbering"
    assert [item["ok"] for item in payload["results"]] == [False, False]
    assert [item["sha256"] for item in payload["results"]] == [
        hashlib.sha256(INVALID_REQUEST).hexdigest(),
        hashlib.sha256(INVALID_REQUEST).hexdigest(),
    ]


# The 7 December step. Fault H (missing work directory, or a directory named
# ci-route.env) leaves set -e before the only printf, so a writable Actions
# sink receives nothing. OCOR-DEV-REM-0066-WORKFLOW-PREPARATION (2026-12-08)
# option 2 is the adopted reading: the three workflow steps must publish one
# full line on that fault, and fail only when the sink itself cannot be written.
ORIGINAL_CLASSIFY_RUN = """\
set -euo pipefail
route_file="$RUNNER_TEMP/ci-route.env"
classifier="$RUNNER_TEMP/classify_pull_request_ci_route.py"
route=full
if [[ "$OCOR_CI_BASE_SHA" =~ ^[0123456789abcdef]{40}$ ]] \\
  && [[ "$OCOR_CI_HEAD_SHA" =~ ^[0123456789abcdef]{40}$ ]] \\
  && git cat-file -e "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py"; then
  git --no-pager show "${OCOR_CI_BASE_SHA}:scripts/classify_pull_request_ci_route.py" > "$classifier"
  rm -f "$route_file"
  set +e
  python3 "$classifier" \\
    --base "$OCOR_CI_BASE_SHA" \\
    --head "$OCOR_CI_HEAD_SHA" \\
    --github-output "$route_file"
  status=$?
  set -e
  if [ "$status" -eq 0 ] && printf 'route=state_only\\n' | cmp -s - "$route_file"; then
    route=state_only
  fi
fi
printf 'route=%s\\n' "$route" >> "$GITHUB_OUTPUT"
"""
CLASSIFY_STEP = "Classify pull request CI route"
CLASSIFY_WORKFLOWS = (
    ".github/workflows/ocor-delivery-activation.yml",
    ".github/workflows/ocor-rccad.yml",
    ".github/workflows/ocor-validation-closure.yml",
)
STATE_ONLY_LINE = b"route=state_only\n"
FULL_LINE = b"route=full\n"
ROUTE_ANSWER_COUNT = 129
COMMIT_ID_COUNT = 16
_ANSWERING = """\
#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--base", required=True)
parser.add_argument("--head", required=True)
parser.add_argument("--root", default=".")
parser.add_argument("--github-output", default=None)
args = parser.parse_args()
answer = {answer!r}
if answer is not None:
    Path(args.github_output).write_bytes(bytes.fromhex(answer))
sys.exit({status})
"""
_CHILD_SINK = """\
#!/usr/bin/env python3
import argparse
import os
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--base", required=True)
parser.add_argument("--head", required=True)
parser.add_argument("--root", default=".")
parser.add_argument("--github-output", default=None)
args = parser.parse_args()
sink = os.environ.get("GITHUB_OUTPUT")
if sink:
    Path(sink).write_text("child=1\\n", encoding="utf-8")
Path(args.github_output).write_bytes(b"route=state_only\\n")
sys.exit(0)
"""


def step_run_body(workflow, step_name):
    """Shell of one workflow step, without the ten-space YAML indentation."""
    marker = f"      - name: {step_name}\n"
    start = workflow.index(marker)
    rest = workflow[start:]
    run_at = rest.index("        run: |\n")
    body = rest[run_at + len("        run: |\n"):]
    lines = []
    for line in body.splitlines():
        if line.startswith("          "):
            lines.append(line[10:])
        elif line.strip() == "":
            lines.append("")
        else:
            break
    return "\n".join(lines).rstrip() + "\n"


def workflow_classify_bodies():
    """The real Classify step of each of the three workflows."""
    root = Path(__file__).resolve().parents[2]
    found = {}
    for path in CLASSIFY_WORKFLOWS:
        text = (root / path).read_text(encoding="utf-8")
        marker = f"      - name: {CLASSIFY_STEP}\n"
        if marker not in text:
            raise AssertionError(path + " has no step " + CLASSIFY_STEP)
        found[path] = step_run_body(text, CLASSIFY_STEP)
    return found


def route_answers():
    """The two lines a classifier writes, and one change away from each of them."""
    valid = {"state-only": STATE_ONLY_LINE, "full": FULL_LINE}
    answers = [("not-written", None), ("empty", b""), ("line-end-only", b"\n")]
    extras = {
        "full-line": b"route=full\n",
        "state-only-line": b"route=state_only\n",
        "other-field": b"extra=1\n",
        "empty-line": b"\n",
        "heredoc": b"route<<EOF\nstate_only\nEOF\n",
        "comment": b"# route=state_only\n",
    }
    marks = (
        ("space", b" "),
        ("tab", b"\t"),
        ("no-break-space", "\u00a0".encode()),
        ("line-separator", "\u2028".encode()),
        ("zero-width-space", "\u200b".encode()),
        ("nul", b"\x00"),
        ("byte-order-mark", b"\xef\xbb\xbf"),
        ("invalid-utf8", b"\xff"),
        ("form-feed", b"\x0c"),
        ("vertical-tab", b"\x0b"),
    )
    for name, answer in valid.items():
        answers.append((name, answer))
        body = answer[:-1]
        for label, extra in extras.items():
            answers.append((f"{name}-then-{label}", answer + extra))
            answers.append((f"{label}-then-{name}", extra + answer))
        answers.append((f"{name}-without-line-end", body))
        answers.append((f"{name}-carriage-return", body + b"\r\n"))
        answers.append((f"{name}-carriage-return-only", body + b"\r"))
        for label, mark in marks:
            answers.append((f"{name}-{label}-before", mark + answer))
            answers.append((f"{name}-{label}-after-value", body + mark + b"\n"))
            answers.append((f"{name}-{label}-after-line", answer + mark))
            answers.append((f"{name}-{label}-around-equals", body.replace(b"=", mark + b"=" + mark) + b"\n"))
        answers.append((f"{name}-upper-key", body.replace(b"route", b"ROUTE") + b"\n"))
        answers.append((f"{name}-upper-value", b"route=" + body[6:].upper() + b"\n"))
        answers.append((f"{name}-quoted", b'route="' + body[6:] + b'"\n'))
        answers.append((f"{name}-twice-on-one-line", body + body + b"\n"))
        answers.append((f"{name}-long", answer * 4096))
    answers.append(("state-only-dash", b"route=state-only\n"))
    answers.append(("state-only-prefix", b"route=state_only_and_more\n"))
    answers.append(("value-only", b"state_only\n"))
    answers.append(("json", b'{"route": "state_only"}\n'))
    return answers


def published_route(answer, status):
    """Rapid only for the one whole answer of a classifier that exited 0."""
    if status == 0 and answer == STATE_ONLY_LINE:
        return STATE_ONLY_LINE
    return FULL_LINE


def answering_script(answer, status):
    encoded = None if answer is None else answer.hex()
    return _ANSWERING.format(answer=encoded, status=status)


def new_classifier_repo(tmp):
    repo = tmp / "repo"
    repo.mkdir()
    git(repo, "init", "--quiet")
    git(repo, "config", "core.filemode", "true")
    return repo


def commit_classifier(repo, source):
    path = repo / "scripts/classify_pull_request_ci_route.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    git(repo, "add", "--", "scripts/classify_pull_request_ci_route.py")
    return commit(repo, "classifier")


def run_classify_body(body, repo, *, base, head, runner_temp, github_output, tool_path=None, drop_output=False):
    """Execute one extracted step. The oracle is the exit and the sink bytes."""
    env = os.environ.copy()
    env.update({"GIT_PAGER": "cat", "PAGER": "cat", "LC_ALL": "C"})
    env["OCOR_CI_BASE_SHA"] = base
    env["OCOR_CI_HEAD_SHA"] = head
    if runner_temp is None:
        env.pop("RUNNER_TEMP", None)
    else:
        env["RUNNER_TEMP"] = str(runner_temp)
    if drop_output:
        env.pop("GITHUB_OUTPUT", None)
    else:
        destination = Path(github_output)
        if destination.is_file():
            # The adopted shell appends. Each call measures one publication.
            destination.write_bytes(b"")
        env["GITHUB_OUTPUT"] = str(github_output)
    if tool_path is not None:
        env["PATH"] = tool_path
    proc = subprocess.run(
        ["bash", "-c", body], cwd=repo, env=env, capture_output=True, timeout=30, check=False,
    )
    if drop_output:
        output = b""
    else:
        destination = Path(github_output)
        output = destination.read_bytes() if destination.is_file() else b""
    return proc.returncode, output


def tools_without(directory, excluded):
    directory.mkdir()
    for name in ("bash", "git", "python3", "env", "rm", "cmp"):
        if name in excluded:
            continue
        source = shutil.which(name)
        assert source, name
        (directory / name).symlink_to(source)
    return str(directory)


def test_answer_catalogue_matches_the_december_decision():
    answers = route_answers()
    assert len(answers) == ROUTE_ANSWER_COUNT
    assert len({name for name, _answer in answers}) == ROUTE_ANSWER_COUNT
    rapid = [name for name, answer in answers if published_route(answer, 0) == STATE_ONLY_LINE]
    assert rapid == ["state-only"]


def test_december_body_publishes_the_exact_rapid_line(tmp_path):
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    temp = tmp_path / "runner"
    temp.mkdir()
    code, output = run_classify_body(
        ORIGINAL_CLASSIFY_RUN, repo, base=sha, head=sha, runner_temp=temp,
        github_output=tmp_path / "github-output",
    )
    assert (code, output) == (0, STATE_ONLY_LINE)


def test_december_body_publishes_full_for_an_unauthorised_byte(tmp_path):
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE + b"X", 0))
    temp = tmp_path / "runner"
    temp.mkdir()
    code, output = run_classify_body(
        ORIGINAL_CLASSIFY_RUN, repo, base=sha, head=sha, runner_temp=temp,
        github_output=tmp_path / "github-output",
    )
    assert (code, output) == (0, FULL_LINE)


def test_december_body_fault_h_exits_before_publishing(tmp_path):
    """Writable sink, preparation fault: the original step publishes zero bytes."""
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    present = tmp_path / "present"
    present.mkdir()
    (present / "ci-route.env").mkdir()
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    missing = tmp_path / "missing"
    try:
        cases = {
            "unset-temp": None,
            "absent-temp": missing,
            "answer-is-a-directory": present,
            "unwritable-temp": locked,
        }
        for label, runner in cases.items():
            code, output = run_classify_body(
                ORIGINAL_CLASSIFY_RUN, repo, base=sha, head=sha, runner_temp=runner,
                github_output=tmp_path / f"out-{label}",
            )
            assert code != 0, label
            assert output == b"", label
    finally:
        locked.chmod(0o755)


def test_three_workflows_share_the_adopted_classify_step():
    bodies = workflow_classify_bodies()
    assert len(set(bodies.values())) == 1
    body = next(iter(bodies.values()))
    assert body != ORIGINAL_CLASSIFY_RUN
    assert "env -u GITHUB_OUTPUT" in body
    assert "cmp -s" in body
    writes = [
        line.strip() for line in body.splitlines()
        if "GITHUB_OUTPUT" in line and ">>" in line
    ]
    assert writes == ["printf 'route=%s\\n' \"$route\" >> \"$GITHUB_OUTPUT\""]
    assigned = sorted(
        line.strip() for line in body.splitlines() if line.strip().startswith("route=")
    )
    assert assigned == ["route=full", "route=state_only"]
    assert "cat " not in body
    assert "grep" not in body


def test_fault_h_publishes_one_full_line_on_every_workflow(tmp_path):
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    present = tmp_path / "present"
    present.mkdir()
    (present / "ci-route.env").mkdir()
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    faults = {
        "unset-temp": None,
        "absent-temp": tmp_path / "missing",
        "answer-is-a-directory": present,
        "unwritable-temp": locked,
    }
    try:
        for path, body in workflow_classify_bodies().items():
            for label, runner in faults.items():
                code, output = run_classify_body(
                    body, repo, base=sha, head=sha, runner_temp=runner,
                    github_output=tmp_path / f"{label}.out",
                )
                assert (code, output) == (0, FULL_LINE), (path, label)
    finally:
        locked.chmod(0o755)


def test_an_unavailable_sink_fails_every_workflow_step(tmp_path):
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    temp = tmp_path / "runner"
    temp.mkdir()
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    for path, body in workflow_classify_bodies().items():
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp, github_output=blocked,
        )
        assert code != 0, path
        assert output != STATE_ONLY_LINE, path
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp,
            github_output=blocked, drop_output=True,
        )
        assert code != 0, path
        assert output == b"", path
        nested = tmp_path / "missing-parent" / "github-output"
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp, github_output=nested,
        )
        assert code != 0, path
        assert output != STATE_ONLY_LINE, path


def test_every_answer_and_status_is_published_by_every_workflow(tmp_path):
    bodies = workflow_classify_bodies()
    assert len(set(bodies.values())) == 1
    repo = new_classifier_repo(tmp_path)
    temp = tmp_path / "runner"
    temp.mkdir()
    rapid = 0
    for name, answer in route_answers():
        for status in (0, 1, 2):
            sha = commit_classifier(repo, answering_script(answer, status))
            expected = published_route(answer, status)
            for path, body in bodies.items():
                code, output = run_classify_body(
                    body, repo, base=sha, head=sha, runner_temp=temp,
                    github_output=tmp_path / "github-output",
                )
                assert (code, output) == (0, expected), (path, name, status)
                rapid += output == STATE_ONLY_LINE
    assert rapid == len(bodies)


def test_a_commit_id_is_the_whole_value_on_every_workflow(tmp_path):
    bodies = workflow_classify_bodies()
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    temp = tmp_path / "runner"
    temp.mkdir()
    values = (
        ("the-commit", sha),
        ("line-after", sha + "\nx"),
        ("line-before", "x\n" + sha),
        ("final-line-end", sha + "\n"),
        ("space-after", sha + " "),
        ("space-before", " " + sha),
        ("tab-after", sha + "\t"),
        ("no-break-space", sha + "\u00a0"),
        ("upper-case", sha.upper()),
        ("short", "a" * 39),
        ("long", "a" * 41),
        ("empty", ""),
        ("branch", "main"),
        ("option", "--all"),
        ("fullwidth-digits", "\uff11" * 40),
        ("abbreviated", sha[:12]),
    )
    assert len(values) == COMMIT_ID_COUNT
    for path, body in bodies.items():
        for label, value in values:
            for side in ("base", "head"):
                presented = {"base": sha, "head": sha, side: value}
                whole = len(presented[side]) == 40 and all(
                    character in "0123456789abcdef" for character in presented[side]
                )
                code, output = run_classify_body(
                    body, repo, base=presented["base"], head=presented["head"],
                    runner_temp=temp, github_output=tmp_path / "github-output",
                )
                expected = STATE_ONLY_LINE if whole else FULL_LINE
                assert (code, output) == (0, expected), (path, label, side)


def test_preparation_faults_publish_full_and_do_not_reuse_an_answer(tmp_path):
    repo = new_classifier_repo(tmp_path)
    good = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    git(repo, "rm", "-q", "--", "scripts/classify_pull_request_ci_route.py")
    empty = commit(repo, "no classifier")
    listed = git(repo, "ls-tree", "-r", "--name-only", empty)
    assert "scripts/classify_pull_request_ci_route.py" not in listed.splitlines()
    temp = tmp_path / "runner"
    temp.mkdir()
    (temp / "ci-route.env").write_bytes(STATE_ONLY_LINE)
    hidden = tools_without(tmp_path / "bin", {"cmp"})
    cases = {
        "missing-base": (good, "", good, temp, None),
        "missing-head": (good, good, "", temp, None),
        "missing-blob": (empty, empty, empty, temp, None),
        "missing-cmp": (good, good, good, temp, hidden),
    }
    for path, body in workflow_classify_bodies().items():
        for label, (tip, base, head, runner, tool_path) in cases.items():
            if label == "missing-blob":
                (temp / "ci-route.env").write_bytes(STATE_ONLY_LINE)
            code, output = run_classify_body(
                body, repo, base=base, head=head, runner_temp=runner,
                github_output=tmp_path / "github-output", tool_path=tool_path,
            )
            assert (code, output) == (0, FULL_LINE), (path, label, tip)


def test_a_leftover_file_is_not_the_classifier_answer(tmp_path):
    bodies = workflow_classify_bodies()
    repo = new_classifier_repo(tmp_path)
    temp = tmp_path / "runner"
    temp.mkdir()
    for path, body in bodies.items():
        sha = commit_classifier(repo, answering_script(None, 0))
        (temp / "ci-route.env").write_bytes(STATE_ONLY_LINE)
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp,
            github_output=tmp_path / "github-output",
        )
        assert (code, output) == (0, FULL_LINE), path
        sha = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
        (temp / "ci-route.env").write_bytes(FULL_LINE)
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp,
            github_output=tmp_path / "github-output",
        )
        assert (code, output) == (0, STATE_ONLY_LINE), path


def test_the_child_cannot_write_actions_output(tmp_path):
    repo = new_classifier_repo(tmp_path)
    sha = commit_classifier(repo, _CHILD_SINK)
    temp = tmp_path / "runner"
    temp.mkdir()
    for path, body in workflow_classify_bodies().items():
        assert "env -u GITHUB_OUTPUT" in body
        code, output = run_classify_body(
            body, repo, base=sha, head=sha, runner_temp=temp,
            github_output=tmp_path / "github-output",
        )
        assert (code, output) == (0, STATE_ONLY_LINE), path


def test_the_step_reads_the_classifier_of_the_base(tmp_path):
    repo = new_classifier_repo(tmp_path)
    base = commit_classifier(repo, answering_script(STATE_ONLY_LINE, 0))
    head = commit_classifier(repo, answering_script(b"route=full\n", 0))
    temp = tmp_path / "runner"
    temp.mkdir()
    for path, body in workflow_classify_bodies().items():
        code, output = run_classify_body(
            body, repo, base=base, head=head, runner_temp=temp,
            github_output=tmp_path / "github-output",
        )
        assert (code, output) == (0, STATE_ONLY_LINE), path


# The fast path collects reports/tests except five programmes that exit on import.
IMPORT_EXIT_IGNORES = (
    "reports/tests/test_schema_conformance.py",
    "reports/tests/test_v12_approval_readiness.py",
    "reports/tests/test_v12_candidate.py",
    "reports/tests/test_v12_release_gate.py",
    "reports/tests/test_v12_semantics.py",
)
_RELAY = "reports/tests/test_rem0032_relay_probe.py"
_TRANSIT = "reports/tests/test_rem0071_openbao_transit_initialization.py::"
LIVE_NODE_IDS = (
    _RELAY + "::test_dead_relay_after_start_period_turns_unhealthy_within_bound",
    _RELAY + "::test_red_task_stage_probe_turns_relays_unhealthy_under_cpu_limit",
    _RELAY + "::test_green_probe_keeps_every_relay_healthy_under_cpu_limit",
    # The Transit module was already live at the base and unregistered there.
    _TRANSIT + "test_concurrent_initialisers_confirm_real_mount_and_keys",
    _TRANSIT + "test_incompatible_existing_key_fails_closed[enc]",
    _TRANSIT + "test_incompatible_existing_key_fails_closed[sign]",
    _TRANSIT + "test_existing_non_transit_mount_is_rejected_before_key_creation",
    _TRANSIT + "test_http_400_with_mount_still_absent_is_rejected",
    _TRANSIT + "test_denied_mount_read_is_fatal",
    _TRANSIT + "test_existing_compatible_keys_are_unchanged",
    # REM-0075 adds the live SPIRE denial module.
    "reports/tests/test_rem0075_spire_live_denials.py::test_positive_profiles_register_and_fetch[once]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_positive_profiles_register_and_fetch[wait]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[once-zero_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[once-two_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[once-wrong_domain]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[wait-zero_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[wait-two_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_denied_states_stop_at_agent_list[wait-wrong_domain]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_entry_set_is_identical_before_and_after[zero_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_entry_set_is_identical_before_and_after[two_agents]",
    "reports/tests/test_rem0075_spire_live_denials.py::test_entry_set_is_identical_before_and_after[wrong_domain]",
)
# These IDs are independent of pytest's marker assignment, including parameter IDs.
TRANSIT_FAST_IDS = {
    _TRANSIT + "test_unavailable_openbao_is_fatal",
    _TRANSIT + "test_invalid_openbao_http_response_reports_typed_error[error0]",
    _TRANSIT + "test_invalid_openbao_http_response_reports_typed_error[error1]",
    _TRANSIT + "test_truncated_openbao_http_response_reports_typed_error_and_closes_response",
    _TRANSIT + "test_valid_utf8_and_surrogate_pair_are_accepted",
    *(
        _TRANSIT + f"test_malformed_openbao_response_is_a_typed_error[{case}]"
        for case in (
            r"\xff", "{", "null", "[]", '{"value":NaN}', '{"value":Infinity}',
            '{"value":-Infinity}', '{"value":1e999}', r'{"data":{"k":"\ud800"}}',
            r'{"data":{"\udfff":0}}', "json-nesting",
        )
    ),
}
MIXED_MODULE_REMAINS = _RELAY + "::test_everything_else_is_identical_to_the_0049_task_stage"


def _require_docker():
    return None


def _sample_live_call():
    _require_docker()


def _sample_plain():
    return 1


def _sample_sentence():
    return "the real stack is mandatory"


def _sentence_helper():
    return "the real stack is mandatory"


def _sample_indirect_sentence():
    return _sentence_helper()


class _CollectionItem:
    def __init__(self, obj):
        self.obj = obj
        self.markers = []

    def add_marker(self, marker):
        self.markers.append(marker)


def _marker_names(item):
    names = []
    for marker in item.markers:
        mark = getattr(marker, "mark", None)
        names.append(mark.name if mark is not None else marker.name)
    return names


def _load_reports_conftest():
    path = Path(__file__).resolve().parent / "conftest.py"
    spec = importlib.util.spec_from_file_location("rem0066_reports_conftest", path)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reports_collection(marker):
    root = Path(__file__).resolve().parents[2]
    command = [sys.executable, "-m", "pytest", "reports/tests"]
    if marker is not None:
        command.extend(["-m", marker])
    command.extend(f"--ignore={path}" for path in IMPORT_EXIT_IGNORES)
    command.extend(["--collect-only", "-q", "-p", "no:cacheprovider"])
    completed = subprocess.run(
        command, cwd=root, check=False, capture_output=True, text=True, timeout=120,
    )
    nodes = [
        line.strip() for line in completed.stdout.splitlines()
        if line.startswith("reports/tests/") and "::" in line
    ]
    return completed.returncode, nodes, command


def test_route_module_does_not_call_exec_or_eval():
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    calls = [
        (node.func.id, node.lineno)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in {"eval", "exec"}
    ]
    assert calls == []


def _function_without_readable_source():
    """Build a Python function whose source cannot be retrieved.

    ``inspect.getsource`` raises ``OSError`` for a code object whose file name
    has the form ``<...>``. The object is copied from a real function. This
    does not call ``exec`` or ``eval``.
    """

    def orphan():
        return 0

    return types.FunctionType(
        orphan.__code__.replace(co_filename="<unreadable>"),
        orphan.__globals__,
        orphan.__name__,
        orphan.__defaults__,
        orphan.__closure__,
    )


def test_unreadable_source_stays_unmarked_beside_a_marked_neighbour():
    module = _load_reports_conftest()
    function = _function_without_readable_source()
    with pytest.raises(OSError, match="could not get source code"):
        inspect.getsource(function)
    plain = _CollectionItem(_sample_plain)
    call = _CollectionItem(_sample_live_call)
    sentence = _CollectionItem(_sample_sentence)
    indirect = _CollectionItem(_sample_indirect_sentence)
    missing = _CollectionItem(None)
    builtin = _CollectionItem(len)
    orphan = _CollectionItem(function)
    module.pytest_collection_modifyitems(
        None, [plain, call, sentence, indirect, missing, builtin, orphan],
    )
    assert _marker_names(plain) == []
    assert _marker_names(call) == ["requires_live_stack"]
    assert _marker_names(sentence) == ["requires_live_stack"]
    assert _marker_names(indirect) == []
    assert _marker_names(missing) == []
    assert _marker_names(builtin) == []
    assert _marker_names(orphan) == []


def _assert_reports_partition(full, live, rest):
    assert tuple(live) == LIVE_NODE_IDS
    assert tuple(node for node in full if node in LIVE_NODE_IDS) == LIVE_NODE_IDS
    assert MIXED_MODULE_REMAINS in rest
    assert MIXED_MODULE_REMAINS not in live
    assert len(TRANSIT_FAST_IDS) == 16
    assert {node for node in rest if node.startswith(_TRANSIT)} == TRANSIT_FAST_IDS
    assert set(LIVE_NODE_IDS).isdisjoint(rest)
    assert set(live).isdisjoint(rest)
    assert set(live) | set(rest) == set(full)
    assert len(live) + len(rest) == len(full) == len(set(full))


def test_reports_partition_rejects_inventory_changes():
    live = list(LIVE_NODE_IDS)
    rest = [MIXED_MODULE_REMAINS, *sorted(TRANSIT_FAST_IDS)]
    _assert_reports_partition(live + rest, live, rest)
    for i, node in enumerate(live):
        missing = live[:i] + live[i + 1:]
        extra = live[:i] + ["reports/tests/other.py::test_new"] + live[i:]
        duplicate = live[:i] + [node] + live[i:]
        moved = missing + [node] if i == 0 else [node] + missing
        for changed in (missing, extra, duplicate, moved):
            with pytest.raises(AssertionError):
                _assert_reports_partition(changed + rest, changed, rest)
        with pytest.raises(AssertionError):
            _assert_reports_partition(live + rest, live, rest + [node])
    for node in rest:
        reduced = [other for other in rest if other != node]
        with pytest.raises(AssertionError):
            _assert_reports_partition(live + reduced, live, reduced)


def test_five_ignores_partition_live_stack_from_the_reports_collection():
    code, full, command = _reports_collection(None)
    live_code, live, live_command = _reports_collection("requires_live_stack")
    rest_code, rest, rest_command = _reports_collection("not requires_live_stack")
    for observed in (command, live_command, rest_command):
        ignores = tuple(
            arg.removeprefix("--ignore=") for arg in observed if arg.startswith("--ignore=")
        )
        assert ignores == IMPORT_EXIT_IGNORES
        assert observed[-3:] == ["-q", "-p", "no:cacheprovider"]
        quiet = observed.index("-q")
        assert all(
            observed.index(arg) < quiet
            for arg in observed
            if arg.startswith("--ignore=")
        )
    assert (code, live_code, rest_code) == (0, 0, 0)
    _assert_reports_partition(full, live, rest)
    root = Path(__file__).resolve().parents[2]
    for path in IMPORT_EXIT_IGNORES:
        assert (root / path).is_file()
        assert not any(node.startswith(path + "::") for node in full)


# Subproblem 14. The runner binds recorded repository gates to the pull-request
# head. The five import-exit programmes stay out of this command list. They run
# afterwards: the schema report is accepted as text, the JSON they rewrite is
# restored, and the schema script's historical failure is not a gate failure.
RUNNER = Path(__file__).resolve().parents[2] / "scripts/run_state_only_ci_path.py"
RUNNER_BRANCH = "governed/rem0066-runner"
SHA_A = "a" * 40
SHA_B = "b" * 40


def load_runner():
    spec = importlib.util.spec_from_file_location("state_only_ci_path", RUNNER)
    if spec is None or spec.loader is None:
        raise AssertionError(f"missing runner module: {RUNNER}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except FileNotFoundError as error:
        raise AssertionError(f"missing runner module: {RUNNER}") from error
    return module


def mentions(command, name):
    """Whether one argv token contains name.

    Membership on the command list misses ``scripts/<name>``.
    """
    return any(name in token for token in command)


def recorded_gate_commands():
    state = json.loads((Path(__file__).resolve().parents[2] / "reports/development/EXECUTION_STATE.json").read_bytes())
    return [list(entry["command"]) for entry in state["state_sync_local_gates"]["commands"]]


def repository_script(command):
    script = None
    outside = False
    for token in command:
        if token.startswith("scripts/") and token.endswith(".py"):
            script = token
        elif token.startswith("/") and token.endswith(".py"):
            outside = True
    if outside and script is None:
        return "OUTSIDE"
    return script


def expected_runner_commands(python, base, head, branch, recorded):
    """Oracle for the fast-path argv, built from the recorded gates.

    Interpreter, base and branch may change. The scope path list becomes the
    pull-request diff. A programme outside the repository is dropped. The
    format check is inserted before the plan and names the pull-request head.
    """
    by_script = {}
    tools = []
    outside = []
    for command in recorded:
        kind = repository_script(command)
        if kind == "OUTSIDE":
            outside.append(command)
            continue
        if kind is None:
            tools.append(command)
            continue
        by_script.setdefault(kind, []).append(command)
    assert len(outside) == 1

    def adapted(script):
        command = by_script[script].pop(0)
        if script == "scripts/validate_ocor_change_scope.py":
            assert "--path" in command
            return [python, script, "--base", base, "--head", head, "--branch", branch]
        expected = [python]
        index = 1
        while index < len(command):
            token = command[index]
            if token == "--base-ref" and command[index + 1] == "origin/main":
                expected.extend(["--base-ref", base])
                index += 2
                continue
            expected.append(token)
            index += 1
        return expected

    def tool(name):
        for command in tools:
            if name == "sha256sum" and command[0] == "sha256sum":
                return list(command)
            if name == "ruff" and Path(command[0]).name == "ruff":
                return ["ruff", *command[1:]]
            if name == "mypy" and command[1:3] == ["-m", "mypy"]:
                return [python, "-m", "mypy"]
        raise AssertionError(name)

    commands = [
        adapted("scripts/validate_evidence_input_drift.py"),
        adapted("scripts/validate_current_evidence_head.py"),
        adapted("scripts/verify.py"),
        tool("sha256sum"),
        adapted("scripts/validate_language_policy.py"),
        tool("mypy"),
        [python, "scripts/validate_decision_request_format.py", "--base", base, "--head", head],
        adapted("scripts/validate_ocor_development_plan.py"),
        adapted("scripts/validate_rccad.py"),
        tool("ruff"),
        adapted("scripts/validate_ocor_change_scope.py"),
        *[
            adapted("scripts/validate_runtime_evidence.py")
            for _ in range(5)
        ],
    ]
    # adapted() pops one runtime command per call, in recorded order.
    commands.append(
        [
            python, "-m", "pytest", "reports/tests", "-m", "not requires_live_stack",
            *[f"--ignore={path}" for path in IMPORT_EXIT_IGNORES], "-q",
        ]
    )
    assert by_script == {script: [] for script in by_script}
    return commands, outside[0]


def test_recorded_gates_keep_their_flags_and_the_pr_head():
    module = load_runner()
    recorded = recorded_gate_commands()
    expected, outside = expected_runner_commands("/opt/venv/bin/python", SHA_A, SHA_B, RUNNER_BRANCH, recorded)
    commands = module.gate_commands("/opt/venv/bin/python", SHA_A, RUNNER_BRANCH, SHA_B)
    assert commands == expected
    assert len(commands) == len({tuple(command) for command in commands})
    format_at = next(index for index, command in enumerate(commands) if mentions(command, "validate_decision_request_format.py"))
    plan_at = next(index for index, command in enumerate(commands) if mentions(command, "validate_ocor_development_plan.py"))
    assert format_at < plan_at
    assert all("HEAD" not in command for command in commands)
    assert all(token != "HEAD" for command in commands for token in command)
    outside_path = next(token for token in outside if token.startswith("/") and token.endswith(".py"))
    assert all(outside_path not in command for command in commands)
    for path in IMPORT_EXIT_IGNORES:
        assert [command for command in commands if path in command] == []
        assert sum(token == f"--ignore={path}" for command in commands for token in command) == 1


def test_gate_commands_do_not_read_execution_state(monkeypatch):
    module = load_runner()

    def boom(*_args, **_kwargs):
        raise AssertionError("the runner read a file to build its command list")

    monkeypatch.setattr(Path, "read_bytes", boom)
    monkeypatch.setattr(Path, "read_text", boom)
    commands = module.gate_commands("/opt/venv/bin/python", SHA_A, RUNNER_BRANCH, SHA_B)
    assert any(mentions(command, "validate_decision_request_format.py") for command in commands)


def test_execute_commands_stops_at_the_first_failure():
    module = load_runner()
    seen = []

    def runner(command):
        seen.append(list(command))
        return 7 if len(seen) == 2 else 0

    assert module.execute_commands([["one"], ["two"], ["three"]], runner) == 7
    assert seen == [["one"], ["two"]]


def repo_with_format(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "--quiet")
    git(root, "config", "core.filemode", "true")
    source = Path(__file__).resolve().parents[2] / "scripts/validate_decision_request_format.py"
    write_file(root, "scripts/validate_decision_request_format.py", source.read_bytes())
    git(root, "add", "-A")
    base = commit(root, "base")
    return root, base


def invoke_runner(monkeypatch, repo, args, run):
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.chdir(repo)
    return load_runner().main(args)


def patched_run(real_format=False, plan_code=None, start_error=False, schema_stdout=None):
    real = subprocess.run
    seen = []

    def run(command, **kwargs):
        argv = [str(part) for part in command]
        if argv and argv[0] == "git":
            return real(command, **kwargs)
        seen.append(argv)
        if start_error:
            raise FileNotFoundError(argv[0] if argv else "command")
        if real_format and "scripts/validate_decision_request_format.py" in argv:
            return real(command, **kwargs)
        if plan_code is not None and "scripts/validate_ocor_development_plan.py" in argv:
            return subprocess.CompletedProcess(command, plan_code)
        script = next((path for path in IMPORT_EXIT_IGNORES if path in argv), None)
        if script is not None and schema_stdout is not None:
            if script == IMPORT_EXIT_IGNORES[0]:
                return subprocess.CompletedProcess(command, 1, stdout=schema_stdout)
            return subprocess.CompletedProcess(command, 0, stdout=b"")
        return subprocess.CompletedProcess(command, 0)

    return seen, run


def test_a_missing_pr_head_runs_nothing(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    seen, run = patched_run()
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--branch", RUNNER_BRANCH, "--python", sys.executable],
        run,
    )
    assert code == 1
    assert seen == []


def test_head_literal_is_not_a_commit(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    seen, run = patched_run()
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", "HEAD", "--branch", RUNNER_BRANCH],
        run,
    )
    assert code == 1
    assert seen == []


def test_main_rejects_an_unusable_branch(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    seen, run = patched_run()
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", base, "--branch", "main"],
        run,
    )
    assert code == 1
    assert seen == []


def test_event_head_disagreement_runs_nothing(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"base": {"sha": base}, "head": {"sha": base}}}), encoding="utf-8")
    seen, run = patched_run()
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", SHA_B, "--branch", RUNNER_BRANCH, "--event", str(event)],
        run,
    )
    assert code == 1
    assert seen == []


def test_unrelated_checkout_is_not_the_pr_head(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    write_file(repo, "reports/development/decision_requests/NEW.md", b"## Opzioni\n1. **Kept**\n")
    git(repo, "add", "-A")
    head = commit(repo, "head")
    git(repo, "checkout", "--detach", "--quiet", base)
    write_file(repo, "other.txt", b"other\n")
    git(repo, "add", "-A")
    commit(repo, "other")
    seen, run = patched_run()
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", head, "--branch", RUNNER_BRANCH],
        run,
    )
    assert code == 1
    assert git(repo, "rev-parse", "HEAD") != head
    assert seen == []


def test_format_on_the_pr_head_rejects_what_the_checkout_hides(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    write_file(repo, "reports/development/decision_requests/NEW.md", b"## Opzioni\n2. **Late**\n")
    git(repo, "add", "-A")
    head = commit(repo, "head")
    merge = git(repo, "commit-tree", f"{base}^{{tree}}", "-p", base, "-p", head, "-m", "merge")
    git(repo, "checkout", "--detach", "--quiet", merge)
    assert git(repo, "rev-parse", "HEAD") == merge
    assert merge != head
    hidden = subprocess.run(
        [sys.executable, "scripts/validate_decision_request_format.py", "--base", base, "--head", merge],
        cwd=repo, capture_output=True, timeout=30,
    )
    revealed = subprocess.run(
        [sys.executable, "scripts/validate_decision_request_format.py", "--base", base, "--head", head],
        cwd=repo, capture_output=True, timeout=30,
    )
    assert hidden.returncode == 0
    assert revealed.returncode != 0
    seen, run = patched_run(real_format=True)
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", head, "--branch", RUNNER_BRANCH, "--python", sys.executable],
        run,
    )
    assert code == revealed.returncode
    assert seen[-1][1:] == [
        "scripts/validate_decision_request_format.py", "--base", base, "--head", head,
    ]
    assert all(not mentions(command, "validate_ocor_development_plan.py") for command in seen)


def test_a_plan_rejection_remains_blocking_after_format(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    seen, run = patched_run(real_format=True, plan_code=4)
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", base, "--branch", RUNNER_BRANCH, "--python", sys.executable],
        run,
    )
    assert code == 4
    format_at = next(index for index, command in enumerate(seen) if mentions(command, "validate_decision_request_format.py"))
    plan_at = next(index for index, command in enumerate(seen) if mentions(command, "validate_ocor_development_plan.py"))
    assert format_at < plan_at
    assert seen[plan_at][seen[plan_at].index("--base-ref") + 1] == base
    assert seen[plan_at + 1:] == []


def test_a_command_that_does_not_start_is_a_failed_gate(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    seen, run = patched_run(start_error=True)
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", base, "--branch", RUNNER_BRANCH],
        run,
    )
    assert code == 1
    assert len(seen) == 1


def test_event_file_supplies_the_pr_head(tmp_path, monkeypatch):
    repo, base = repo_with_format(tmp_path)
    payloads = plant_tracked_json(repo)
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"base": {"sha": base}, "head": {"sha": base}}}), encoding="utf-8")
    seen, run = patched_run(
        real_format=True, plan_code=0, schema_stdout=canonical_schema_report(),
    )
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--branch", RUNNER_BRANCH, "--event", str(event), "--python", sys.executable],
        run,
    )
    assert code == 0
    format_command = next(command for command in seen if mentions(command, "validate_decision_request_format.py"))
    assert format_command[format_command.index("--head") + 1] == base
    assert "HEAD" not in format_command
    assert [command[1] for command in script_commands(seen)] == list(IMPORT_EXIT_IGNORES)
    assert tracked_bytes(repo) == payloads


# Subproblem 15. The five import-exit programmes run after the recorded gates.
# The schema report is the measured text, not its totals. JSON written by those
# programmes is restored after success and after every failure.
TRACKED_JSON = (
    "reports/tests/conformance_results.json",
    "reports/tests/v12_approval_readiness_results.json",
    "reports/tests/v12_conformance_results.json",
    "reports/tests/v12_release_gate_results.json",
    "reports/tests/v12_semantic_results.json",
)
CANONICAL_SCHEMA_SHA256 = (
    "cadf3a414a3833681f45f7bd9007a9be05dc252de470af7e1de1a484e7c5a936"
)
SCHEMA_TOTAL = "TOTAL 98 PASS 97 FAIL 1"


@functools.lru_cache(maxsize=1)
def canonical_schema_report():
    """Stdout of the real schema programme, restored so the tree stays clean."""
    root = Path(__file__).resolve().parents[2]
    target = root / TRACKED_JSON[0]
    original = target.read_bytes()
    try:
        completed = subprocess.run(
            [sys.executable, "reports/tests/test_schema_conformance.py"],
            cwd=root,
            check=False,
            capture_output=True,
            timeout=60,
        )
    finally:
        target.write_bytes(original)
    assert completed.returncode == 1
    assert completed.stderr == b""
    digest = hashlib.sha256(completed.stdout).hexdigest()
    assert digest == CANONICAL_SCHEMA_SHA256
    assert completed.stdout.endswith(b"\n")
    return completed.stdout


def mutate_schema_report(report, kind):
    """A report that is not the known text. Totals stay where the kind allows."""
    if kind == "crlf":
        mutated = report.replace(b"\n", b"\r\n")
        assert b"TOTAL 98 PASS 97 FAIL 1\r\n" in mutated
        return mutated
    if kind == "missing_lf":
        assert report.endswith(b"\n")
        return report[:-1]
    lines = report.decode("utf-8")[:-1].split("\n")
    assert lines.count(SCHEMA_TOTAL) == 1
    if kind == "repeated":
        indexes = [i for i, line in enumerate(lines) if line.startswith("PASS ")]
        lines[indexes[1]] = lines[indexes[0]]
    elif kind == "substituted":
        indexes = [i for i, line in enumerate(lines) if line.startswith("PASS ")]
        lines[indexes[0]] = "PASS substituted identity [ACCEPT]"
    elif kind == "fail":
        indexes = [i for i, line in enumerate(lines) if line.startswith("FAIL")]
        assert len(indexes) == 1
        lines[indexes[0]] = lines[indexes[0]].replace("[ACCEPT]", "[REJECT]")
    else:
        raise AssertionError(kind)
    assert lines.count(SCHEMA_TOTAL) == 1
    assert sum(line.startswith("PASS ") for line in lines) == 97
    mutated = ("\n".join(lines) + "\n").encode("utf-8")
    assert mutated != report
    return mutated


def plant_tracked_json(repo):
    payloads = {}
    for index, relative in enumerate(TRACKED_JSON):
        payload = f"original-{index}\n".encode()
        write_file(repo, relative, payload)
        payloads[relative] = payload
    return payloads


def tracked_bytes(repo):
    return {relative: (repo / relative).read_bytes() for relative in TRACKED_JSON}


def import_exit_run(seen, *, schema_stdout, schema_code=1, codes=None, fail_at=None, mutate=False, on_script=None):
    """Gate commands succeed. Import-exit programmes do what the test asks."""
    real = subprocess.run
    v12_codes = {path: 0 for path in IMPORT_EXIT_IGNORES[1:]}
    if codes:
        v12_codes.update(codes)

    def run(command, **kwargs):
        argv = [str(part) for part in command]
        if argv[:1] == ["git"]:
            return real(command, **kwargs)
        seen.append(argv)
        script = next((path for path in IMPORT_EXIT_IGNORES if path in argv), None)
        if script is None:
            return subprocess.CompletedProcess(command, 0, stdout=b"")
        if fail_at == script:
            raise FileNotFoundError(script)
        if mutate:
            for relative in TRACKED_JSON:
                path = Path(relative)
                if path.is_file():
                    path.write_bytes(b"changed\n")
        if on_script is not None:
            on_script(script)
        if script == IMPORT_EXIT_IGNORES[0]:
            return subprocess.CompletedProcess(command, schema_code, stdout=schema_stdout)
        return subprocess.CompletedProcess(command, v12_codes[script], stdout=b"")

    return run


def assert_gates_ran(seen):
    assert any(mentions(command, "validate_evidence_input_drift.py") for command in seen)


def script_commands(seen):
    return [
        command for command in seen
        if any(path in command for path in IMPORT_EXIT_IGNORES)
    ]


def run_planted(monkeypatch, tmp_path, run):
    repo, base = repo_with_format(tmp_path)
    payloads = plant_tracked_json(repo)
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", base, "--branch", RUNNER_BRANCH, "--python", sys.executable],
        run,
    )
    return repo, code, payloads


@pytest.mark.parametrize("kind", ["repeated", "substituted", "fail", "missing_lf", "crlf"])
def test_import_exit_same_totals_do_not_accept_another_report(kind, tmp_path, monkeypatch):
    report = mutate_schema_report(canonical_schema_report(), kind)
    if kind in {"repeated", "substituted", "fail"}:
        assert SCHEMA_TOTAL.encode() + b"\n" in report
    seen = []
    _repo, code, payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(seen, schema_stdout=report, mutate=True),
    )
    assert_gates_ran(seen)
    assert [command[1] for command in script_commands(seen)] == [IMPORT_EXIT_IGNORES[0]]
    assert code != 0
    assert tracked_bytes(_repo) == payloads


def test_import_exit_startup_exception_restores_json(tmp_path, monkeypatch):
    seen = []
    writes = []
    armed = {"on": False}
    original_write = Path.write_bytes

    def recording_write(self, data):
        if armed["on"] and self.name.endswith("results.json"):
            writes.append((self.name, bytes(data)))
        return original_write(self, data)

    monkeypatch.setattr(Path, "write_bytes", recording_write)
    repo, base = repo_with_format(tmp_path)
    payloads = plant_tracked_json(repo)
    armed["on"] = True
    code = invoke_runner(
        monkeypatch, repo,
        ["--base-ref", base, "--head", base, "--branch", RUNNER_BRANCH, "--python", sys.executable],
        import_exit_run(seen, schema_stdout=b"", fail_at=IMPORT_EXIT_IGNORES[0]),
    )
    assert_gates_ran(seen)
    assert [command[1] for command in script_commands(seen)] == [IMPORT_EXIT_IGNORES[0]]
    assert code == 1
    assert tracked_bytes(repo) == payloads
    assert writes == [(Path(relative).name, payloads[relative]) for relative in TRACKED_JSON]


def test_import_exit_failed_restore_exits_nonzero(tmp_path, monkeypatch):
    seen = []
    attempts = []
    phase = {"restore": False}
    original_write = Path.write_bytes

    def failing_restore(self, data):
        if phase["restore"] and self.name.endswith("results.json"):
            attempts.append(self.name)
            raise OSError("restore failed")
        return original_write(self, data)

    def arm_restore(script):
        if script == IMPORT_EXIT_IGNORES[-1]:
            phase["restore"] = True

    monkeypatch.setattr(Path, "write_bytes", failing_restore)
    _repo, code, _payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(
            seen,
            schema_stdout=canonical_schema_report(),
            mutate=True,
            on_script=arm_restore,
        ),
    )
    assert_gates_ran(seen)
    assert [command[1] for command in script_commands(seen)] == list(IMPORT_EXIT_IGNORES)
    assert attempts
    assert code != 0


def test_import_exit_exact_outcomes_restore_json(tmp_path, monkeypatch):
    seen = []
    repo, code, payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(seen, schema_stdout=canonical_schema_report(), schema_code=1, mutate=True),
    )
    assert_gates_ran(seen)
    assert [command[1] for command in script_commands(seen)] == list(IMPORT_EXIT_IGNORES)
    assert code == 0
    assert tracked_bytes(repo) == payloads


def test_import_exit_last_script_failure_restores_json(tmp_path, monkeypatch):
    seen = []
    repo, code, payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(
            seen,
            schema_stdout=canonical_schema_report(),
            codes={IMPORT_EXIT_IGNORES[-1]: 4},
            mutate=True,
        ),
    )
    assert_gates_ran(seen)
    assert [command[1] for command in script_commands(seen)] == list(IMPORT_EXIT_IGNORES)
    assert code == 4
    assert tracked_bytes(repo) == payloads


def _completed(command, code, stdout):
    return subprocess.CompletedProcess(command, code, stdout=stdout, stderr=b"")


@pytest.mark.parametrize(("stdout", "code"), (
    (None, 0),
    ("1\n", 0),
    (bytearray(b"1\n"), 0),
    (b"1\n", False),
    (b"1\n", 0.0),
    (b"\xff\n", 0),
))
def test_prescribed_grep_rejects_a_mistyped_answer(stdout, code, monkeypatch):
    module = load_format()

    def run(command, **kwargs):
        return _completed(command, code, stdout)

    monkeypatch.setattr(module.subprocess, "run", run)
    result = module.assess_bytes(b"## Opzioni\n1. **A**\n")
    assert (result.ok, result.reason, result.count, result.lines) == (False, "grep_error", None, ())


@pytest.mark.parametrize(("stdout", "code"), (
    (b"1" * 40 + b"\n", False),
    ("1" * 40 + "\n", 0),
    (bytearray(b"1" * 40 + b"\n"), 0),
    (b"1" * 40 + b"\n", 0.0),
))
def test_classifier_git_bytes_reject_a_mistyped_answer(stdout, code, classifier, monkeypatch, tmp_path):
    def run(command, **kwargs):
        return _completed(command, code, stdout)

    monkeypatch.setattr(classifier.subprocess, "run", run)
    assert classifier._git_bytes(tmp_path, ["rev-parse", "--verify", "HEAD"]) is None


@pytest.mark.parametrize(("stdout", "code"), (
    (b"1" * 40 + b"\n", False),
    ("1" * 40 + "\n", 0),
    (bytearray(b"1" * 40 + b"\n"), 0),
    (b"1" * 40 + b"\n", 0.0),
))
def test_format_git_bytes_reject_a_mistyped_answer(stdout, code, monkeypatch, tmp_path):
    module = load_format()

    def run(command, **kwargs):
        return _completed(command, code, stdout)

    monkeypatch.setattr(module.subprocess, "run", run)
    assert module._git_bytes(tmp_path, ["rev-parse", "--verify", "HEAD"]) is None


@pytest.mark.parametrize("code", (False, 0.0))
def test_runner_boolean_status_is_a_failed_gate(code, monkeypatch):
    module = load_runner()

    def run(command, **kwargs):
        return _completed(command, code, None)

    monkeypatch.setattr(module.subprocess, "run", run)
    assert module._subprocess_runner(["ruff", "check", "."]) == 1


@pytest.mark.parametrize(("stdout", "code"), (
    (b"1" * 40 + b"\n", False),
    ("1" * 40 + "\n", 0),
    (bytearray(b"1" * 40 + b"\n"), 0),
    (b"1" * 40 + b"\n", 0.0),
))
def test_runner_git_result_rejects_a_mistyped_answer(stdout, code, monkeypatch):
    module = load_runner()

    def run(command, **kwargs):
        return _completed(command, code, stdout)

    monkeypatch.setattr(module.subprocess, "run", run)
    assert module._git_result(["rev-parse", "--verify", "HEAD"]) is None


def test_import_exit_boolean_status_is_not_success(tmp_path, monkeypatch):
    seen = []
    repo, code, payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(
            seen,
            schema_stdout=canonical_schema_report(),
            codes={IMPORT_EXIT_IGNORES[1]: False},
            mutate=True,
        ),
    )
    assert_gates_ran(seen)
    assert code != 0
    assert tracked_bytes(repo) == payloads


@pytest.mark.parametrize("fault", (
    subprocess.TimeoutExpired(["grep"], 30),
    FileNotFoundError("grep"),
    OSError("grep"),
))
def test_prescribed_grep_fault_is_grep_error(fault, monkeypatch):
    module = load_format()

    def run(command, **kwargs):
        raise fault

    monkeypatch.setattr(module.subprocess, "run", run)
    result = module.assess_bytes(b"## Opzioni\n1. **A**\n")
    assert (result.ok, result.reason, result.count, result.lines) == (False, "grep_error", None, ())


@pytest.mark.parametrize("stdout", (b"\xff", bytearray(b"\xff"), None, True))
def test_import_exit_unreadable_stdout_restores_json(stdout, tmp_path, monkeypatch):
    seen = []
    repo, code, payloads = run_planted(
        monkeypatch, tmp_path,
        import_exit_run(seen, schema_stdout=stdout, mutate=True),
    )
    assert_gates_ran(seen)
    assert code != 0
    assert tracked_bytes(repo) == payloads
