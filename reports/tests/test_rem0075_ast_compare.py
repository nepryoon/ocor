"""OCOR-DEV-REM-0075. Golden CLI output for the historical AST profiles."""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "scripts/evidence_tools/ast_compare.py"
MODULE = "tests/example module.py"
FIRST = """@pytest.mark.parametrize("x", [1])
@other
def test_alpha(x):
    assert x
    with pytest.raises(ValueError):
        assert check(x)
"""
SECOND = """def test_beta():
    assert ready()
"""
# The module must never be imported. Only the worktree profile includes testExtra.
PREFIX = """raise RuntimeError('imported')
async def test_async():
    assert ignored()
class Tests:
    def test_method(self):
        assert ignored()
def testExtra():
    assert extra()
"""
BASE = PREFIX + FIRST + SECOND
COUNTS = "asserts base 3 head 3; pytest.raises base 1 head 1\n"
ALPHA = "== test_alpha\n"
CHANGED = "['test_alpha']"


def git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@users.noreply.github.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
        timeout=10,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    module = tmp_path / MODULE
    module.parent.mkdir()
    module.write_text(BASE)
    (tmp_path / "empty.py").write_text("# No tests\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "base")
    return tmp_path


def run(
    root: Path, worktree: bool, base: str, *paths: str
) -> subprocess.CompletedProcess[bytes]:
    args = ["--worktree", base] if worktree else [base, "HEAD"]
    return subprocess.run(
        [sys.executable, str(TOOL), *args, *paths],
        cwd=root,
        capture_output=True,
        timeout=10,
    )


@pytest.mark.parametrize("worktree", [False, True], ids=["refs", "worktree"])
@pytest.mark.parametrize(
    "after,detail,changed,same,counts,size",
    [
        (BASE, "", "none", True, COUNTS, 2),
        (
            BASE.replace("assert x", "assert ( x )  # formatting"),
            "",
            "none",
            True,
            COUNTS,
            2,
        ),
        (
            BASE.replace("assert x", "assert x, 'why'"),
            ALPHA + "  -assert: assert x\n  +assert: assert x, 'why'\n",
            CHANGED,
            True,
            COUNTS,
            2,
        ),
        (
            BASE.replace("ValueError", "TypeError"),
            ALPHA
            + "  -raises: pytest.raises(ValueError)\n  +raises: pytest.raises(TypeError)\n",
            CHANGED,
            True,
            COUNTS,
            2,
        ),
        (
            BASE.replace("[1]", "[2]"),
            ALPHA
            + """  params - ["pytest.mark.parametrize('x', [1])"]
  params + ["pytest.mark.parametrize('x', [2])"]
""",
            CHANGED,
            True,
            COUNTS,
            2,
        ),
        (BASE.replace("@other", "@different"), "", CHANGED, True, COUNTS, 2),
        (BASE.replace("extra()", "other()"), "", "['testExtra']", True, COUNTS, 2),
        (PREFIX + SECOND + FIRST, "", "none", False, COUNTS, 2),
        (
            BASE.replace("assert x\n    with", "with").replace(
                "assert check(x)", "assert check(x)\n    assert x"
            ),
            ALPHA + "  -assert: assert x\n  +assert: assert x\n",
            "none",
            True,
            COUNTS,
            2,
        ),
        (
            BASE.replace("assert x\n", "assert x\n    assert x\n"),
            ALPHA + "  +assert: assert x\n",
            CHANGED,
            True,
            COUNTS.replace("3 head 3", "3 head 4"),
            2,
        ),
        (
            PREFIX + FIRST,
            "== test_beta: MISSING IN HEAD\n",
            "['test_beta']",
            False,
            COUNTS.replace("3 head 3", "3 head 2"),
            1,
        ),
        (BASE + "def test_added(): pass\n", "", "['test_added']", False, COUNTS, 3),
    ],
    ids=[
        "identical",
        "format",
        "assert",
        "raises",
        "parametrize",
        "other-decorator",
        "prefix",
        "function-order",
        "statement-order",
        "duplicate",
        "missing",
        "new",
    ],
)
def test_profiles(
    repo: Path,
    worktree: bool,
    after: str,
    detail: str,
    changed: str,
    same: bool,
    counts: str,
    size: int,
) -> None:
    module = repo / MODULE
    module.write_text(after)
    if worktree:
        base = "HEAD"
        expected = (
            f"{MODULE}: test functions 3 -> {size + 1}; same names: {size == 2}; "
            f"functions with changed asserts/raises/parametrizations: {changed}\n"
            "empty.py: test functions 0 -> 0; same names: True; "
            "functions with changed asserts/raises/parametrizations: none\n"
        )
    else:
        git(repo, "commit", "--allow-empty", "-qam", "second")
        module.write_text("invalid syntax !")
        base = "HEAD^"
        expected = (
            f"### {MODULE}\nfunctions base 2 head {size} same names {same}\n{counts}{detail}\n"
            "### empty.py\nfunctions base 0 head 0 same names True\n"
            "asserts base 0 head 0; pytest.raises base 0 head 0\n\n"
        )
    result = run(repo, worktree, base, MODULE, "empty.py")
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert result.stdout == expected.encode()


@pytest.mark.parametrize("worktree", [False, True], ids=["refs", "worktree"])
@pytest.mark.parametrize("fault", ["absent-ref", "absent-path", "syntax"])
def test_invalid_input(repo: Path, worktree: bool, fault: str) -> None:
    if fault == "syntax":
        (repo / MODULE).write_text("def broken(")
        if not worktree:
            git(repo, "commit", "-qam", "broken")
    base = {"absent-ref": "unknown-ref", "syntax": "HEAD" if worktree else "HEAD^"}.get(
        fault, "HEAD"
    )
    result = run(
        repo, worktree, base, "missing.py" if fault == "absent-path" else MODULE
    )
    assert result.returncode == 1
    assert result.stderr
    if fault == "syntax":
        assert b"SyntaxError" in result.stderr
    else:
        assert b"git" in result.stderr
    assert not result.stdout


@pytest.mark.parametrize("worktree", [False, True], ids=["refs", "worktree"])
@pytest.mark.parametrize("path", ["../outside.py", "/outside.py"])
def test_only_repository_paths(repo: Path, worktree: bool, path: str) -> None:
    result = run(repo, worktree, "HEAD", path)
    assert result.returncode == 1
    assert b"repository-relative path" in result.stderr
    assert not result.stdout


@pytest.mark.parametrize("kind", ["deleted", "directory", "external-link"])
def test_worktree_requires_local_module(repo: Path, kind: str) -> None:
    module = repo / MODULE
    module.unlink()
    if kind == "directory":
        module.mkdir()
    elif kind == "external-link":
        module.symlink_to(Path(__file__).resolve())
    result = run(repo, True, "HEAD", MODULE)
    assert result.returncode == 1
    assert b"regular file in this repository" in result.stderr
    assert not result.stdout


def test_head_is_never_inferred_from_a_path(repo: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(TOOL), "HEAD", MODULE],
        cwd=repo,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 2
    assert b"expected a module path after HEAD" in result.stderr
    assert not result.stdout


EQUIVALENCE = TOOL.with_name("guard_equivalence.py")
EXECUTION = "reports/tests/test_check_execution_commit_inputs.py"
DETAIL_PATHS = (
    "ocor-runtime/tests/mission_thread/test_first_governed_slice.py",
    "ocor-runtime/tests/schemas/test_schema_integrity.py",
)
RENAME_PATHS = tuple(
    "ocor-runtime/tests/tasks/" + name + ".py"
    for name in (
        "test_ocor_dev_0048",
        "test_ocor_dev_rem_0053",
        "test_ocor_dev_0030",
        "c6_action_fixture",
    )
)


def history(root: Path, revision: str, *paths: str) -> None:
    # Private index, read-only access to the repository's full history.
    objects = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-path", "objects"],
        cwd=TOOL.parent,
        timeout=10,
    )
    git(root, "init", "-q")
    (root / ".git/objects/info/alternates").write_bytes(objects)
    git(root, "update-ref", "--no-deref", "HEAD", revision)
    git(root, "restore", "--source=HEAD", "--worktree", "--", *paths)


def compare(root: Path, *args: str, tool: Path = TOOL, status: int = 0) -> bytes:
    result = subprocess.run(
        [sys.executable, str(tool), *args], cwd=root, capture_output=True, timeout=120
    )
    assert result.returncode == status, result.stderr
    if status:
        assert result.stderr and not result.stdout
    else:
        assert not result.stderr
    return result.stdout


@pytest.mark.parametrize(
    "revision,digest",
    [
        (
            "20b7316c",
            "62d39318269af0817e435fce4e653d22e35e55153052c7728912f31f25fae0a3",
        ),
        (
            "0f862465",
            "dbade9fad8dba7a20c7695bdacaf64886309b24f1f6afd5823bfc5818f749c6e",
        ),
    ],
)
def test_detail_each_iteration(tmp_path: Path, revision: str, digest: str) -> None:
    history(tmp_path, revision, *DETAIL_PATHS)
    out = compare(tmp_path, "--detail", "913b43d", *DETAIL_PATHS)
    assert hashlib.sha256(out).hexdigest() == digest


def test_rename_exact_delta_and_kept_strings(tmp_path: Path) -> None:
    history(tmp_path, "a1f27509", *RENAME_PATHS)
    out = compare(tmp_path, "--rename", "HEAD^", *RENAME_PATHS)
    assert (
        hashlib.sha256(out).hexdigest()
        == "f1350cf9858ab836acbdea4cd9348f76c41ecf2f751c84305236d43d19c1da46"
    )
    assert out.endswith(b"RESULT ONLY_IDENTIFIER_SUBSTITUTIONS\n")


@pytest.mark.parametrize(
    "source,reason",
    [
        (
            FIRST.replace("assert x", "assert x.other") + SECOND,
            b"tree equal after bijective mapping False",
        ),
        (
            FIRST.replace(
                '@pytest.mark.parametrize("x", [1])\n@other',
                '@other\n@pytest.mark.parametrize("x", [1])',
            )
            + SECOND,
            b"OTHER_DIFFERENCES",
        ),
        (FIRST + SECOND + "# another line\n", b"NON-1:1 HUNK"),
    ],
)
def test_other_differences_exit_zero(repo: Path, source: str, reason: bytes) -> None:
    (repo / MODULE).write_text(PREFIX + source)
    out = compare(repo, "--rename", "HEAD", MODULE)
    assert reason in out
    assert out.endswith(b"RESULT OTHER_DIFFERENCES\n")


@pytest.mark.parametrize(
    "after",
    [
        PREFIX + SECOND + FIRST,
        BASE.replace(
            '@pytest.mark.parametrize("x", [1])\n@other',
            '@other\n@pytest.mark.parametrize("x", [1])',
        ),
        BASE.replace("assert x", "assert x, 'message'"),
    ],
)
def test_detail_ignores_order_and_assert_messages(repo: Path, after: str) -> None:
    (repo / MODULE).write_text(after)
    (row,) = json.loads(compare(repo, "--detail", "HEAD", MODULE))
    assert row == {
        "path": MODULE,
        "functions": [5, 5],
        "same_names": True,
        "differences": [],
    }


def test_detail_changed_helpers(repo: Path) -> None:
    after = BASE.replace("assert ignored()", "assert modified()", 1)
    after = (
        after.replace("assert extra()", "pass")
        .replace("ValueError", "TypeError")
        .replace("@other", "@new")
    )
    (repo / MODULE).write_text(after)
    (row,) = json.loads(compare(repo, "--detail", "HEAD", MODULE))
    assert row["differences"] == [
        {
            "function": "testExtra",
            "asserts": [1, 0],
            "changed_assert_lines_at_head": [],
            "raises_same": True,
            "decorators_same": True,
        },
        {
            "function": "test_alpha",
            "asserts": [2, 2],
            "changed_assert_lines_at_head": [],
            "raises_same": False,
            "decorators_same": False,
        },
        {
            "function": "test_async",
            "asserts": [1, 1],
            "changed_assert_lines_at_head": [3],
            "raises_same": True,
            "decorators_same": True,
        },
    ]


def test_execution_preserves_class_and_decorator_order(tmp_path: Path) -> None:
    history(tmp_path, "43fdba6d", EXECUTION)
    cmd = ("--execution", str(tmp_path))
    actual = compare(tmp_path, *cmd)
    assert (
        hashlib.sha256(actual).hexdigest()
        == "dde3a13c07f67c6e5556c26870904a9be963b7b5c578cc20d6ed2902a0604728"
    )
    module = tmp_path / EXECUTION
    text = module.read_text()
    start = text.index("def _sha256")
    mid = text.index("def _git(")
    end = text.index("def _init_repo")
    module.write_text(text[:start] + text[mid:end] + text[start:mid] + text[end:])
    reordered = compare(tmp_path, *cmd)
    assert reordered != actual
    assert reordered.splitlines()[4:] == actual.splitlines()[4:]
    module.write_text(
        text.replace("def _git(", "@b\n@a\ndef _git(").replace(
            "def _record(", "def renamed("
        )
        + "\nclass Other:\n    async def _git(self):\n        pass\n"
    )
    out = compare(tmp_path, *cmd)
    for line in (
        b"CHANGED _git",
        b"ADDED Other._git",
        b"ADDED renamed",
        b"REMOVED _record",
    ):
        assert line in out.splitlines()
    module.write_text("invalid !")
    compare(tmp_path, *cmd, status=1)


def test_execution_decorator_swap_only(tmp_path: Path) -> None:
    history(tmp_path, "7e9c16b4", EXECUTION)
    module = tmp_path / EXECUTION
    module.write_text(module.read_text().replace("def _git(", "@a\n@b\ndef _git("))
    cmd = ("--execution", str(tmp_path))
    before = compare(tmp_path, *cmd)
    module.write_text(module.read_text().replace("@a\n@b", "@b\n@a"))
    after = compare(tmp_path, *cmd)
    assert before != after
    assert b"CHANGED _git" in before and b"CHANGED _git" in after


@pytest.mark.parametrize("profile", ["--rename", "--detail"])
@pytest.mark.parametrize("bad", ["missing.py", "../outside.py", "broken.py"])
def test_profile_invalid_input(repo: Path, profile: str, bad: str) -> None:
    (repo / "broken.py").write_text("!")
    git(repo, "add", "broken.py")
    git(repo, "commit", "-qm", "broken")
    compare(repo, profile, "HEAD", bad, status=1)


def test_guard_equivalence_never_executes_code_read_at_runtime() -> None:
    tree = ast.parse(EQUIVALENCE.read_text(encoding="utf-8"))
    dynamic = sorted(
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in {"eval", "exec"}
    )
    assert dynamic == []


def test_guard_equality_and_divergence(tmp_path: Path) -> None:
    history(
        tmp_path,
        "e92bdef5",
        "scripts/run_qualifying_campaign.py",
        "scripts/observe_kind_teardown.py",
        ".github/workflows",
    )
    args = (str(tmp_path), "82b71d0")
    out = compare(tmp_path, *args, tool=EQUIVALENCE)
    assert (
        hashlib.sha256(out).hexdigest()
        == "ea005446ad600a79091b54d39cf7d80c265b4b93e23aabdad7a208af96f4d153"
    )
    cases = json.loads(out)["cases"]
    assert len(cases) == 38
    assert all(
        c["G_old_rejects"] and c["G_ast_rejects"] and c["G_bytes_rejects"]
        for c in cases[:34]
    )
    assert [
        (c["G_old_rejects"], c["G_ast_rejects"], c["G_bytes_rejects"])
        for c in cases[34:]
    ] == [
        (False, True, True),
        (False, True, True),
        (True, False, True),
        (False, False, True),
    ]
    campaign = tmp_path / "scripts/run_qualifying_campaign.py"
    campaign.write_text(
        campaign.read_text().replace(
            "MANDATORY_CONTAINERS = 15", "MANDATORY_CONTAINERS = 16"
        )
    )
    compare(tmp_path, *args, tool=EQUIVALENCE, status=1)
    campaign.unlink()
    compare(tmp_path, *args, tool=EQUIVALENCE, status=1)


def test_guard_missing_unmutated_workflow(tmp_path: Path) -> None:
    history(
        tmp_path,
        "e92bdef5",
        "scripts/run_qualifying_campaign.py",
        "scripts/observe_kind_teardown.py",
        ".github/workflows",
    )
    (tmp_path / ".github/workflows/ocor-poc-ci.yml").unlink()
    compare(tmp_path, str(tmp_path), "82b71d0", tool=EQUIVALENCE, status=1)


def test_comparison_properties(repo: Path) -> None:
    """Independent enumeration: expression membership vs whole decorated nodes."""
    import itertools
    import runpy

    definitions = runpy.run_path(str(TOOL))["definitions"]
    for first, second in itertools.permutations(("a", "b", "c"), 2):
        fn = f"@{first}\n@{second}\nasync def method():\n    pass\n"
        source = fn + "def helper():\n    pass\n"
        assert definitions(source.encode()) == definitions(
            (source[len(fn) :] + fn).encode()
        )
        assert (
            definitions(source.encode())["method"]
            != definitions(
                fn.replace(f"@{first}\n@{second}", f"@{second}\n@{first}").encode()
            )["method"]
        )

    for i, (name, _mapped) in enumerate(
        [
            ("R0_INFORMATIONAL", "R0_READ"),
            ("R1_LOW", "R1_ANALYZE"),
            ("R1_DERIVE", "R1_ANALYZE"),
            ("R2_MUTATE", "R2_CONTROLLED"),
        ]
    ):
        for j, template in enumerate(["x.{}", "'{}'", "'keep_{}'", "{}"]):
            (repo / f"case{i}{j}.py").write_text(template.format(name) + "\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "all identifiers")
    paths = sorted(p.name for p in repo.glob("case*.py"))
    for i, target in enumerate(
        ["R0_READ", "R1_ANALYZE", "R1_ANALYZE", "R2_CONTROLLED"]
    ):
        (repo / f"case{i}0.py").write_text(f"x.{target}\n")
        (repo / f"case{i}1.py").write_text(f"'{target}'\n")
    mapped_output = compare(repo, "--rename", "HEAD", *paths)
    assert mapped_output.count(b"substitutions in tree 1;") == 8
    assert mapped_output.count(b"substitutions in tree 0;") == 8
    assert mapped_output.endswith(b"RESULT ONLY_IDENTIFIER_SUBSTITUTIONS\n")

    for expression, error, deco in itertools.product(
        ("ready()", "changed()"), ("ValueError", "OSError"), ("other", "new")
    ):
        (repo / MODULE).write_text(
            BASE.replace("ready()", expression)
            .replace("ValueError", error)
            .replace("@other", "@" + deco)
        )
        (row,) = json.loads(compare(repo, "--detail", "HEAD", MODULE))
        differences = {d["function"]: d for d in row["differences"]}
        assert ("test_beta" in differences) == (expression != "ready()")
        assert ("test_alpha" in differences) == (
            error != "ValueError" or deco != "other"
        )
        if "test_alpha" in differences:
            assert differences["test_alpha"]["raises_same"] == (error == "ValueError")
            assert differences["test_alpha"]["decorators_same"] == (deco == "other")
