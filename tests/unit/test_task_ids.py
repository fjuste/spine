"""Tests for spine_cli.task_ids and ``spine.py task next-id``."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli import task_ids  # noqa: E402

GIT_BASE = ["-c", "commit.gpgsign=false", "-c", "init.defaultBranch=develop"]
ACTIVE = Path("docs/memory/active_tasks")
COMPLETED = Path("docs/memory/completed_tasks")


def git(cwd: Path, *args: str, name: str | None = None, prefix: str | None = None) -> str:
    """Run git in ``cwd`` with an optional identity and return stdout."""
    cmd = ["git", *GIT_BASE]
    if name is not None:
        cmd += ["-c", f"user.name={name}", "-c", "user.email=dev@example.com"]
    if prefix is not None:
        cmd += ["-c", f"spine.prefix={prefix}"]
    result = subprocess.run([*cmd, *args], cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout


def make_repo(tmp_path: Path, name: str | None = "Fernando Juste", prefix: str | None = None) -> Path:
    """Create a repo whose local git config carries ``name`` and ``prefix``."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    if name is not None:
        git(repo, "config", "user.name", name)
    if prefix is not None:
        git(repo, "config", "spine.prefix", prefix)
    (repo / ACTIVE).mkdir(parents=True)
    (repo / COMPLETED).mkdir(parents=True)
    return repo


def touch(repo: Path, folder: Path, name: str) -> None:
    """Create an empty task file."""
    (repo / folder / name).write_text("", encoding="utf-8")


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Hide the developer's global git identity and spine.prefix from every test."""
    empty = tmp_path / "empty-gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


# =============================================================================
# prefix resolution
# =============================================================================


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Fernando Juste", "fj"),
        ("fernando de Souza juste", "fj"),
        ("Álvaro Çelik", "ac"),
        ("José Müller", "jm"),
        ("Madonna", "ma"),
    ],
)
def test_initials_from_user_name(name: str, expected: str) -> None:
    assert task_ids.initials_from_name(name) == expected


@pytest.mark.parametrize("name", ["", "   ", "123 456", "X"])
def test_initials_unusable_name_returns_none(name: str) -> None:
    assert task_ids.initials_from_name(name) is None


def test_spine_prefix_wins_over_user_name(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, name="Fernando Juste", prefix="fjs")
    assert task_ids.resolve_prefix(repo) == "fjs"


def test_prefix_falls_back_to_initials(tmp_path: Path) -> None:
    assert task_ids.resolve_prefix(make_repo(tmp_path)) == "fj"


def test_no_identity_raises(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, name=None)
    with pytest.raises(task_ids.PrefixError, match="git config spine.prefix"):
        task_ids.resolve_prefix(repo)


@pytest.mark.parametrize("prefix", ["F", "FJ", "f-j", "toolong", "f1"])
def test_invalid_spine_prefix_raises(tmp_path: Path, prefix: str) -> None:
    repo = make_repo(tmp_path, prefix=prefix)
    with pytest.raises(task_ids.PrefixError, match="git config spine.prefix"):
        task_ids.resolve_prefix(repo)


# =============================================================================
# parsing
# =============================================================================


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("007-x.md", "007"),
        ("fj-001-unique-task-ids.md", "fj-001"),
        ("abcd-120-x.md", "abcd-120"),
        ("_task-template.md", None),
        ("fj-01-x.md", None),
        ("FJ-001-x.md", None),
        ("f-001-x.md", None),
        ("007.md", None),
        ("fj-001.md", None),
        ("notes.md", None),
    ],
)
def test_task_id_from_filename(name: str, expected: str | None) -> None:
    assert task_ids.task_id_from_filename(name) == expected
    assert task_ids.is_task_filename(name) is (expected is not None)


@pytest.mark.parametrize(
    ("task_id", "valid"),
    [("007", True), ("fj-001", True), ("FJ-1", False), ("f-001", False), ("fj-01", False), ("", False), ("7", False)],
)
def test_is_valid_task_id(task_id: str, valid: bool) -> None:
    assert task_ids.is_valid_task_id(task_id) is valid


def test_sort_key_orders_legacy_by_number_then_prefixed_by_prefix_and_number() -> None:
    ids = ["fj-002", "ab-009", "031", "fj-001", "007", "garbage"]
    ordered = sorted(ids, key=task_ids.task_sort_key)
    assert ordered == ["garbage", "007", "031", "ab-009", "fj-001", "fj-002"]


# =============================================================================
# next-id
# =============================================================================


def test_first_id_is_001(tmp_path: Path) -> None:
    assert task_ids.next_task_id(make_repo(tmp_path)) == "fj-001"


def test_next_id_is_max_plus_one_over_active_and_completed(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    touch(repo, ACTIVE, "fj-001-a.md")
    touch(repo, COMPLETED, "fj-004-b.md")
    touch(repo, ACTIVE, "fj-002-c.md")
    assert task_ids.next_task_id(repo) == "fj-005"


def test_other_prefix_and_legacy_do_not_change_the_sequence(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    touch(repo, ACTIVE, "ab-007-x.md")
    touch(repo, COMPLETED, "033-legacy.md")
    touch(repo, ACTIVE, "_task-template.md")
    assert task_ids.next_task_id(repo) == "fj-001"


def test_cli_prints_next_id(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    touch(repo, ACTIVE, "fj-001-a.md")
    code = spine.main(["task", "next-id", f"--project-root={repo}"])
    assert code == 0
    assert capsys.readouterr().out.strip() == "fj-002"


def test_cli_without_identity_exits_1_with_instruction(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo(tmp_path, name=None)
    code = spine.main(["task", "next-id", f"--project-root={repo}"])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "git config spine.prefix <xx>" in captured.err


# =============================================================================
# parallel developers
# =============================================================================


def test_two_clones_with_different_identities_never_collide(tmp_path: Path) -> None:
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "--bare")
    seed = tmp_path / "seed"
    seed.mkdir()
    git(seed, "init")
    (seed / ACTIVE).mkdir(parents=True)
    (seed / ACTIVE / ".gitkeep").write_text("", encoding="utf-8")
    git(seed, "add", ".")
    git(seed, "-c", "user.name=Seed", "-c", "user.email=s@example.com", "commit", "-m", "seed")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "origin", "develop")

    branches = {}
    for name in ("Fernando Juste", "Ana Borges"):
        clone = tmp_path / name.split()[0].lower()
        git(tmp_path, "clone", str(origin), str(clone))
        git(clone, "config", "user.name", name)
        git(clone, "config", "user.email", "dev@example.com")
        task_id = task_ids.next_task_id(clone)
        branch = f"feature/{task_id}-same-name"
        git(clone, "checkout", "-b", branch)
        (clone / ACTIVE / f"{task_id}-same-name.md").write_text(f"task_id: {task_id}\n", encoding="utf-8")
        git(clone, "add", ".")
        git(clone, "commit", "-m", f"plan {task_id}")
        git(clone, "push", "origin", branch)
        branches[task_id] = branch

    assert sorted(branches) == ["ab-001", "fj-001"]
    merger = tmp_path / "merger"
    git(tmp_path, "clone", str(origin), str(merger), "--branch", "develop")
    for branch in branches.values():
        git(merger, "-c", "user.name=M", "-c", "user.email=m@example.com", "merge", "--no-ff", f"origin/{branch}", "-m", "m")
    assert sorted(p.name for p in (merger / ACTIVE).glob("*.md")) == [
        "ab-001-same-name.md",
        "fj-001-same-name.md",
    ]
