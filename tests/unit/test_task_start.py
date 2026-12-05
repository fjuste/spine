"""Tests for spine_cli.task_start and ``spine.py task start`` / ``task review`` exit codes."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli import task_start  # noqa: E402
from spine_cli.lifecycle import MAX_REPORT_LINES  # noqa: E402
from spine_cli.memory import read_frontmatter  # noqa: E402
from spine_cli.task_start import start_task  # noqa: E402

TODAY = "2026-12-05"
TASK_NAME = "fj-003-demo.md"
TASK_BRANCH = "feature/fj-003-demo"
TASK_REL = f"docs/memory/active_tasks/{TASK_NAME}"
GIT_ENV = ["-c", "init.defaultBranch=develop"]

TASK_TEXT = """---
task_id: fj-003
title: Demo
goal: Demo goal
status: {status}
tags:
  - type/feature
branch: {branch}
base: {base}
created_at: 2026-12-01
updated_at: 2026-12-01
---

# fj-003-demo

## Objective

Demo.

## Acceptance Criteria

- [ ] Demo
"""


def git(cwd: Path, *args: str) -> str:
    """Run git in ``cwd`` and return stdout."""
    result = subprocess.run(["git", *GIT_ENV, *args], cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout


def commit(repo: Path, name: str, content: str | None = None) -> None:
    """Write, add and commit one file in ``repo``."""
    target = repo / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content if content is not None else name, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", f"add {name}")


def task_text(status: str = "PLANNING", branch: str = TASK_BRANCH, base: str = "develop") -> str:
    """Render a minimal valid task file."""
    return TASK_TEXT.format(status=status, branch=branch, base=base)


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Fixed identity, no signing, no developer config: the verb's merge commit must work."""
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n\tname = Test\n\temail = test@example.com\n[commit]\n\tgpgsign = false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def clones(tmp_path: Path) -> tuple[Path, Path]:
    """Bare origin plus two clones on ``develop``; the PLANNING task is committed and pushed."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--bare", str(origin))
    first = tmp_path / "first"
    git(tmp_path, "clone", str(origin), str(first))
    commit(first, "seed.txt")
    commit(first, TASK_REL, task_text())
    git(first, "push", "-u", "origin", "develop")
    second = tmp_path / "second"
    git(tmp_path, "clone", str(origin), str(second))
    return first, second


def task_file(repo: Path) -> Path:
    """Path of the task file in ``repo``."""
    return repo / TASK_REL


def start(repo: Path, *, dry_run: bool = False):
    """Run ``start_task`` on the repo's task file."""
    return start_task(repo, TASK_REL, today=TODAY, dry_run=dry_run)


def branch_of(repo: Path) -> str:
    """Current branch name."""
    return git(repo, "branch", "--show-current").strip()


def refs(repo: Path) -> str:
    """Every ref and its sha, for before/after comparisons."""
    return git(repo, "for-each-ref", "--format=%(refname) %(objectname)")


def origin_refs(tmp_path: Path) -> str:
    """Refs of the bare origin."""
    return refs(tmp_path / "origin.git")


# --- preconditions -----------------------------------------------------------


def test_task_start_blocks_on_invalid_task_file(clones):
    repo, _ = clones
    before = refs(repo)
    outside = repo / "docs" / "notes.md"
    outside.write_text("x", encoding="utf-8")
    broken = repo / "docs/memory/active_tasks/fj-009-broken.md"
    broken.write_text("---\ntask_id: fj-009\n---\n", encoding="utf-8")
    for target in (outside.relative_to(repo).as_posix(), "docs/memory/active_tasks/missing.md", broken.relative_to(repo).as_posix()):
        report = start_task(repo, target, today=TODAY, dry_run=False)
        assert report.exit_code() == 1, target
        assert report.blocked
    assert branch_of(repo) == "develop"
    assert refs(repo) == before


def test_task_start_blocks_on_non_gitflow_branch_or_base(clones):
    repo, _ = clones
    for text in (task_text(branch="fix/x"), task_text(base="main")):
        task_file(repo).write_text(text, encoding="utf-8")
        git(repo, "commit", "-qam", "change")
        report = start(repo)
        assert report.exit_code() == 1
        assert branch_of(repo) == "develop"
        assert TASK_BRANCH not in git(repo, "branch", "--list")


@pytest.mark.parametrize("status", ["REVIEW", "DONE"])
def test_task_start_blocks_on_review_or_done_status(clones, status):
    repo, _ = clones
    task_file(repo).write_text(task_text(status), encoding="utf-8")
    git(repo, "commit", "-qam", "status")
    before = task_file(repo).read_bytes()
    report = start(repo)
    assert report.exit_code() == 1
    assert status in report.render()
    assert task_file(repo).read_bytes() == before
    assert branch_of(repo) == "develop"


def test_task_start_blocks_when_not_a_git_work_tree(tmp_path):
    repo = tmp_path / "plain"
    path = repo / TASK_REL
    path.parent.mkdir(parents=True)
    path.write_text(task_text(), encoding="utf-8")
    report = start(repo)
    assert report.exit_code() == 1
    assert "git" in report.render().lower()
    assert path.read_text(encoding="utf-8") == task_text()


def test_task_start_blocks_tracked_changes_off_the_task_branch(clones):
    repo, _ = clones
    (repo / "seed.txt").write_text("changed", encoding="utf-8")
    before = refs(repo)
    report = start(repo)
    assert report.exit_code() == 1
    out = report.render()
    assert "seed.txt" in out
    assert "/spine-commit" in out
    assert branch_of(repo) == "develop"
    assert refs(repo) == before
    assert read_frontmatter(task_file(repo).read_text(encoding="utf-8"))["status"] == "PLANNING"


def test_task_start_ignores_untracked_files(clones):
    repo, _ = clones
    (repo / "scratch.txt").write_text("untracked", encoding="utf-8")
    report = start(repo)
    assert report.exit_code() == 0, report.render()
    assert branch_of(repo) == TASK_BRANCH
    assert (repo / "scratch.txt").read_text(encoding="utf-8") == "untracked"


def test_task_start_on_task_branch_with_uncommitted_work_warns_and_skips_sync(clones):
    first, second = clones
    assert start(first).exit_code() == 0
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    (first / "seed.txt").write_text("work in progress", encoding="utf-8")
    develop_before = git(first, "rev-parse", "develop").strip()
    report = start(first)
    assert report.exit_code() == 2
    out = report.render()
    assert "WARN:" in out and "uncommitted" in out
    assert branch_of(first) == TASK_BRANCH
    assert git(first, "rev-parse", "develop").strip() == develop_before
    assert (first / "seed.txt").read_text(encoding="utf-8") == "work in progress"
    assert read_frontmatter(task_file(first).read_text(encoding="utf-8"))["status"] == "IN_PROGRESS"


# --- remote sync --------------------------------------------------------------


def test_task_start_fast_forwards_develop_from_origin(clones):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    report = start(first)
    assert report.exit_code() == 0, report.render()
    assert git(first, "rev-parse", "develop").strip() == git(first, "rev-parse", "origin/develop").strip()
    assert (first / "later.txt").is_file()
    assert branch_of(first) == TASK_BRANCH


def test_task_start_blocks_when_develop_diverged_from_origin(clones):
    first, second = clones
    commit(second, "remote.txt")
    git(second, "push", "origin", "develop")
    commit(first, "local.txt")
    head_before = git(first, "rev-parse", "develop").strip()
    report = start(first)
    assert report.exit_code() == 1
    assert "git merge origin/develop" in report.render()
    assert branch_of(first) == "develop"
    assert git(first, "rev-parse", "develop").strip() == head_before
    assert git(first, "rev-list", "--merges", "--count", "develop").strip() == "0"
    assert TASK_BRANCH not in git(first, "branch", "--list")


def test_task_start_offline_warns_and_uses_local_develop(clones):
    first, _ = clones
    git(first, "remote", "set-url", "origin", str(first.parent / "missing.git"))
    report = start(first)
    assert report.exit_code() == 2
    assert "offline" in report.render().lower()
    assert branch_of(first) == TASK_BRANCH
    assert read_frontmatter(task_file(first).read_text(encoding="utf-8"))["status"] == "IN_PROGRESS"


# --- branch setup -------------------------------------------------------------


def test_task_start_creates_branch_from_updated_develop(clones):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    assert start(first).exit_code() == 0
    assert git(first, "rev-parse", "HEAD").strip() == git(first, "rev-parse", "origin/develop").strip()
    assert branch_of(first) == TASK_BRANCH


def test_task_start_switches_to_existing_branch_and_merges_develop(clones):
    first, _ = clones
    git(first, "checkout", "-q", "-b", TASK_BRANCH)
    commit(first, "on-branch.txt")
    git(first, "checkout", "-q", "develop")
    commit(first, "on-develop.txt")
    report = start(first)
    assert report.exit_code() == 0, report.render()
    assert branch_of(first) == TASK_BRANCH
    assert (first / "on-develop.txt").is_file()
    assert git(first, "rev-list", "--merges", "--count", TASK_BRANCH).strip() == "1"
    assert git(first, "rev-list", "--merges", "--count", "develop").strip() == "0"


def test_task_start_aborts_merge_on_conflict(clones):
    first, _ = clones
    git(first, "checkout", "-q", "-b", TASK_BRANCH)
    commit(first, "seed.txt", "feature side")
    git(first, "checkout", "-q", "develop")
    commit(first, "seed.txt", "develop side")
    branch_head = git(first, "rev-parse", TASK_BRANCH).strip()
    report = start(first)
    assert report.exit_code() == 1
    assert "git merge develop" in report.render()
    assert branch_of(first) == TASK_BRANCH
    assert not (first / ".git" / "MERGE_HEAD").exists()
    assert git(first, "status", "--porcelain", "--untracked-files=no").strip() == ""
    assert git(first, "rev-parse", TASK_BRANCH).strip() == branch_head
    assert (first / "seed.txt").read_text(encoding="utf-8") == "feature side"


# --- status and sections -------------------------------------------------------


def test_task_start_sets_in_progress_and_adds_execution_sections(clones):
    repo, _ = clones
    original = task_file(repo).read_text(encoding="utf-8")
    report = start(repo)
    assert report.exit_code() == 0, report.render()
    text = task_file(repo).read_text(encoding="utf-8")
    fields = read_frontmatter(text)
    assert fields["status"] == "IN_PROGRESS"
    assert fields["updated_at"] == TODAY
    assert text.index("## Execution notes") < text.index("## Execution evidence")
    expected = original.replace("status: PLANNING", "status: IN_PROGRESS").replace(
        "updated_at: 2026-12-01", f"updated_at: {TODAY}"
    )
    assert text.startswith(expected)


def test_task_start_keeps_existing_execution_sections(clones):
    repo, _ = clones
    body = task_text() + "\n## Execution notes\n\n- 2026-12-02 — decision — kept\n\n## Execution evidence\n\n**Tests executed:** `x`\n"
    task_file(repo).write_text(body, encoding="utf-8")
    git(repo, "commit", "-qam", "sections")
    assert start(repo).exit_code() == 0
    text = task_file(repo).read_text(encoding="utf-8")
    assert text.count("## Execution notes") == 1
    assert text.count("## Execution evidence") == 1
    assert text.endswith(body.split("---\n", 2)[2])


def test_task_start_is_idempotent(clones):
    repo, _ = clones
    assert start(repo).exit_code() == 0
    after_first = task_file(repo).read_bytes()
    head = git(repo, "rev-parse", "HEAD").strip()
    report = start(repo)
    assert report.exit_code() == 0
    assert task_file(repo).read_bytes() == after_first
    assert git(repo, "rev-parse", "HEAD").strip() == head
    assert "sync skipped" in report.render()


def test_task_start_resumes_a_committed_in_progress_task_and_syncs_develop(clones):
    first, second = clones
    assert start(first).exit_code() == 0
    git(first, "commit", "-qam", "start task")
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    report = start(first)
    assert report.exit_code() == 0, report.render()
    assert (first / "later.txt").is_file()
    assert branch_of(first) == TASK_BRANCH


# --- safety, report, dry run, CLI ---------------------------------------------


def test_task_start_never_pushes_forces_or_deletes(clones, tmp_path):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    before = origin_refs(tmp_path)
    start(first)
    start(first)
    assert origin_refs(tmp_path) == before
    source = Path(task_start.__file__).read_text(encoding="utf-8")
    for forbidden in ('"push"', "--force", '"-D"', '"-d"', "branch -d", "branch -D"):
        assert forbidden not in source, forbidden


def test_task_start_dry_run_changes_nothing(clones):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    refs_before, bytes_before = refs(first), task_file(first).read_bytes()
    report = start(first, dry_run=True)
    assert report.exit_code() == 0, report.render()
    out = report.render()
    assert out.startswith("[DRY-RUN]")
    assert "would" in out
    assert refs(first) == refs_before
    assert task_file(first).read_bytes() == bytes_before
    assert branch_of(first) == "develop"
    assert git(first, "status", "--porcelain").strip() == ""


def test_task_start_report_is_short(clones):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    out = start(first).render()
    assert 0 < len(out.splitlines()) <= MAX_REPORT_LINES


def test_cli_task_start_and_review_exit_codes(clones, capsys):
    repo, _ = clones
    root = ["--project-root", str(repo)]
    assert spine.main(["task", "start", TASK_REL, "--dry-run", *root]) == 0
    assert branch_of(repo) == "develop"
    assert spine.main(["task", "start", TASK_REL, *root]) == 0
    assert branch_of(repo) == TASK_BRANCH
    assert spine.main(["task", "review", TASK_REL, *root]) == 1
    assert "Execution" in capsys.readouterr().out
    assert spine.main(["task", "start", "docs/memory/active_tasks/missing.md", *root]) == 1
    (repo / "seed.txt").write_text("wip", encoding="utf-8")
    assert spine.main(["task", "start", TASK_REL, *root]) == 2
    text = task_file(repo).read_text(encoding="utf-8")
    task_file(repo).write_text(
        text.replace("## Execution notes\n", "## Execution notes\n\nNo deviations from plan.\n").replace(
            "## Execution evidence\n", "## Execution evidence\n\n**Tests executed:** `pytest`\n\n**Test results:** 1 passed\n"
        ),
        encoding="utf-8",
    )
    assert spine.main(["task", "review", TASK_REL, *root]) == 0
    assert re.search(r"^status: REVIEW$", task_file(repo).read_text(encoding="utf-8"), re.MULTILINE)
