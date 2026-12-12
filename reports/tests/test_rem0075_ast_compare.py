"""OCOR-DEV-REM-0075. Golden CLI output for the two historical AST profiles."""

from __future__ import annotations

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
