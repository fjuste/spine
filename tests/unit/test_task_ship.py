"""Tests for spine_cli.task_ship and ``spine.py task ship``."""

from __future__ import annotations

import ast
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli import task_ship  # noqa: E402
from spine_cli.lifecycle import MAX_REPORT_LINES  # noqa: E402
from spine_cli.memory import write_indexes  # noqa: E402
from spine_cli.task_ship import (  # noqa: E402
    entry_has_marker,
    run_task_ship,
    ship_task,
    summary_has_marker,
    would_stage,
)

CLI = REPO_ROOT / "scripts" / "spine_cli"
STEM = "fj-005-demo"
BRANCH = f"feature/{STEM}"
ACTIVE = Path("docs/memory/active_tasks")
COMPLETED = Path("docs/memory/completed_tasks")
LEDGER = Path("docs/memory/ledger")
ACTIVE_REL = (ACTIVE / f"{STEM}.md").as_posix()
COMPLETED_REL = (COMPLETED / f"{STEM}.md").as_posix()
ENTRY_REL = (LEDGER / "deliveries" / f"2026-12-05-{STEM}.md").as_posix()
MESSAGE = "feat: ship the demo"
MARKER = task_ship.FILL_IN_MARKER

TASK_TEXT = """---
task_id: fj-005
title: Demo ship
goal: Demo goal
status: {status}
tags:
  - area/workflow
  - type/feature
branch: {branch}
base: {base}
created_at: 2026-12-01
updated_at: 2026-12-02
completed_at:{completed}
related_learnings: []
---

# fj-005-demo

## Objective

{objective}

## Acceptance Criteria

- [ ] Demo

## Execution notes

No deviations from plan.

## Execution evidence

**Tests executed:** `pytest tests/`
**Test results:** 3 passed
{summary}"""
SUMMARY = """
## Delivery summary

{body}

- **Idea Bank:** no roadmap_idea
"""
ENTRY_TEXT = """---
id: 2026-12-05-fj-005-demo
date: 2026-12-05
title: Demo ship
summary: {summary}
why: Proves ship works.
tags:
  - area/workflow
task: fj-005-demo
---

**Branch:** feature/fj-005-demo

**Description:** {description}
"""
LEARNING_TEXT = """---
id: LEARN-001
date: 2026-12-05
title: Demo learning
summary: A learning written after task close.
tags:
  - area/workflow
task: fj-005-demo
---

**Recurrences:**
"""
ROADMAP_TEXT = """---
last_updated: 2026-12-01
---

# Roadmap

## Completed milestones

| Completed on | Type | ID | Title | Tasks |
|---|---|---|---|---|

## Idea Bank

| ID | Idea | Goal | ICE | Confidence | Impact | Status | Completed on |
|----|------|------|-----|------------|--------|--------|--------------|
| I39 | Demo idea | G1 | 30 | 7 | 9 | Done | {completed} |

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
"""


class Project(NamedTuple):
    """The fixture: a bare origin and the clone the task ships from."""

    origin: Path
    repo: Path


def git(cwd: Path, *args: str) -> str:
    """Run git in ``cwd`` and return stdout."""
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def task_text(status: str = "DONE", branch: str = BRANCH, base: str = "develop", objective: str = "Demo.", body: str | None = "Delivered the demo.") -> str:
    """Render the task file of the fixture."""
    summary = SUMMARY.format(body=body) if body is not None else ""
    completed = " 2026-12-05" if status == "DONE" else ""
    return TASK_TEXT.format(status=status, branch=branch, base=base, completed=completed, objective=objective, summary=summary)


def entry_text(summary: str = "Shipped the demo task.", description: str = "Delivered the demo.") -> str:
    """Render the delivery entry of the fixture."""
    return ENTRY_TEXT.format(summary=summary, description=description)


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Fixed identity, no signing, no developer config or hooks."""
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = Test\n\temail = test@example.com\n[commit]\n\tgpgsign = false\n[protocol \"file\"]\n\tallow = always\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def make_project(
    tmp_path: Path,
    *,
    closed: bool = True,
    committed: bool = False,
    entry: str | None = None,
    task: str | None = None,
    branch_field: str = BRANCH,
    base: str = "develop",
) -> Project:
    """Origin plus a clone on the task branch.

    The clone seeds ``develop`` with the REVIEW task and pushes it; the task
    branch then holds the closed task (the ``git mv`` staged, the delivery entry
    written, the indexes stale), committed when ``committed`` is true.
    """
    tmp_path.mkdir(parents=True, exist_ok=True)
    origin = tmp_path / "origin.git"
    origin.mkdir()
    git(origin, "init", "-q", "--bare", "-b", "develop")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "develop")
    for folder in (ACTIVE, COMPLETED, LEDGER / "deliveries", LEDGER / "learnings", LEDGER / "decisions"):
        (repo / folder).mkdir(parents=True, exist_ok=True)
        (repo / folder / ".gitkeep").write_text("", encoding="utf-8")
    for folder in ("deliveries", "learnings", "decisions"):
        (repo / LEDGER / folder / "_template.md").write_text("---\nid: x\n---\n", encoding="utf-8")
    review = task_text("REVIEW", branch=branch_field, base=base, body=None)
    (repo / ACTIVE_REL).write_text(review, encoding="utf-8")
    write_indexes(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "seed")
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "-u", "origin", "develop")
    git(repo, "checkout", "-q", "-b", BRANCH)
    if closed:
        git(repo, "mv", ACTIVE_REL, COMPLETED_REL)
        (repo / COMPLETED_REL).write_text(task if task is not None else task_text(branch=branch_field, base=base), encoding="utf-8")
    (repo / ENTRY_REL).write_text(entry if entry is not None else entry_text(), encoding="utf-8")
    if committed:
        write_indexes(repo)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "docs: delivery")
    return Project(origin, repo)


def ship(repo: Path, file: str = ACTIVE_REL, *, message: str | None = MESSAGE, dry_run: bool = False):
    """Run ``ship_task`` on the fixture task."""
    return ship_task(repo, file, message=message, dry_run=dry_run)


def snapshot(repo: Path) -> tuple[dict[str, bytes], str, str, str]:
    """Every file outside ``.git``, ``git status --porcelain``, ``HEAD`` and the current branch."""
    files = {
        str(path.relative_to(repo)): path.read_bytes()
        for path in sorted(repo.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(repo).parts
    }
    return files, git(repo, "status", "--porcelain"), git(repo, "rev-parse", "HEAD"), git(repo, "branch", "--show-current")


def refs(repo: Path) -> str:
    """Every ref and the commit it points at."""
    return git(repo, "for-each-ref", "--format=%(refname) %(objectname)")


def assert_blocked_without_changes(repo: Path, report, *needles: str) -> None:
    before = snapshot(repo)
    refs_before = refs(repo)
    again = ship(repo)
    assert snapshot(repo) == before
    assert refs(repo) == refs_before
    assert report.exit_code() == 1
    assert again.exit_code() == 1
    text = report.render()
    for needle in needles:
        assert needle in text, needle


def commit_count(repo: Path, ref: str) -> int:
    return int(git(repo, "rev-list", "--count", ref).strip())


def push_from_other_clone(project: Project, tmp_path: Path, name: str = "other.txt") -> None:
    """A second clone pushes a new commit to origin's ``develop``."""
    other = tmp_path / "other"
    if not other.exists():
        git(tmp_path, "clone", "-q", str(project.origin), str(other))
    git(other, "checkout", "-q", "develop")
    (other / name).write_text("from the other clone\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", f"chore: {name}")
    git(other, "push", "-q", "origin", "develop")


def install_hook(repo: Path, name: str, script: str) -> Path:
    hook = repo / ".git" / "hooks" / name
    hook.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    return hook


# --- acceptance criterion 1: preconditions ------------------------------------

def test_task_ship_blocks_until_task_is_closed(tmp_path: Path) -> None:
    repo = make_project(tmp_path, closed=False).repo
    assert_blocked_without_changes(repo, ship(repo), "task close")
    assert ship(make_project(tmp_path / "ok").repo, dry_run=True).exit_code() == 0


def test_task_ship_blocks_on_non_gitflow_fields(tmp_path: Path) -> None:
    repo = make_project(tmp_path / "base", base="main").repo
    assert_blocked_without_changes(repo, ship(repo), "GitFlow")
    repo = make_project(tmp_path / "branch", branch_field="hotfix/demo").repo
    assert_blocked_without_changes(repo, ship(repo), "GitFlow")
    assert ship(make_project(tmp_path / "ok").repo, dry_run=True).exit_code() == 0


def test_task_ship_blocks_off_task_branch_and_develop(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "-b", "feature/other")
    assert_blocked_without_changes(repo, ship(repo), "feature/other", BRANCH)
    git(repo, "checkout", "-q", "--detach")
    assert_blocked_without_changes(repo, ship(repo), "detached")
    git(repo, "checkout", "-q", BRANCH)
    assert ship(repo, dry_run=True).exit_code() == 0


def test_task_ship_blocks_tracked_changes_on_develop(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "develop")
    (repo / LEDGER / "deliveries" / "_template.md").write_text("changed\n", encoding="utf-8")
    assert_blocked_without_changes(repo, ship(repo), "tracked", "_template.md")
    git(repo, "checkout", "--", ".")
    assert ship(repo, dry_run=True).exit_code() == 0


def test_task_ship_blocks_when_task_branch_is_gone_and_task_is_not_in_develop(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "develop")
    git(repo, "branch", "-D", BRANCH)
    assert_blocked_without_changes(repo, ship(repo), "not shipped")


def test_task_ship_blocks_without_delivery_entry(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    (repo / ENTRY_REL).unlink()
    assert_blocked_without_changes(repo, ship(repo), "delivery entry")
    (repo / ENTRY_REL).write_text(entry_text(), encoding="utf-8")
    assert ship(repo, dry_run=True).exit_code() == 0


def test_task_ship_blocks_outside_a_git_work_tree(tmp_path: Path) -> None:
    report = ship(tmp_path)
    assert report.exit_code() == 1
    assert "git work tree" in report.render()


def test_task_ship_accepts_active_or_completed_path(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    assert ship(repo, ACTIVE_REL, dry_run=True).exit_code() == 0
    assert ship(repo, COMPLETED_REL, dry_run=True).exit_code() == 0
    assert ship(repo, str(repo / COMPLETED_REL), dry_run=True).exit_code() == 0


# --- acceptance criterion 2: index first, then the gate ------------------------

def test_task_ship_regenerates_indexes_before_gate(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    (repo / LEDGER / "learnings" / "LEARN-001-demo.md").write_text(LEARNING_TEXT, encoding="utf-8")
    assert "LEARN-001" not in (repo / LEDGER / "learnings" / "INDEX.md").read_text(encoding="utf-8")
    report = ship(repo)
    assert report.exit_code() == 0, report.render()
    index = git(repo, "show", "develop:" + (LEDGER / "learnings" / "INDEX.md").as_posix())
    assert "LEARN-001" in index
    assert "Demo ship" in git(repo, "show", "develop:" + (LEDGER / "deliveries" / "INDEX.md").as_posix())


@pytest.mark.parametrize("where", ["frontmatter", "body"])
def test_task_ship_blocks_on_marker_in_delivery_entry(tmp_path: Path, where: str) -> None:
    bad = entry_text(summary=f"{MARKER}: one line]") if where == "frontmatter" else entry_text(description=f"{MARKER}: what was delivered.]")
    repo = make_project(tmp_path, entry=bad).repo
    head, count = git(repo, "rev-parse", "HEAD"), commit_count(repo, "HEAD")
    report = ship(repo)
    assert report.exit_code() == 1
    assert ENTRY_REL in report.render()
    assert git(repo, "rev-parse", "HEAD") == head and commit_count(repo, "HEAD") == count
    (repo / ENTRY_REL).write_text(entry_text(), encoding="utf-8")
    assert ship(repo).exit_code() == 0


def test_task_ship_blocks_on_marker_in_delivery_summary(tmp_path: Path) -> None:
    repo = make_project(tmp_path, task=task_text(body=f"{MARKER}: one paragraph on what was delivered.]")).repo
    head = git(repo, "rev-parse", "HEAD")
    report = ship(repo)
    assert report.exit_code() == 1
    assert COMPLETED_REL in report.render()
    assert git(repo, "rev-parse", "HEAD") == head
    (repo / COMPLETED_REL).write_text(task_text(), encoding="utf-8")
    assert ship(repo).exit_code() == 0


def test_task_ship_gate_ignores_marker_quoted_in_code_or_outside_summary(tmp_path: Path) -> None:
    quoted = f"Quoted `{MARKER}` and\n\n```\n{MARKER}: in a fence]\n```\n"
    repo = make_project(
        tmp_path / "quoted",
        entry=entry_text(description=f"The gate looks for `{MARKER}` markers."),
        task=task_text(objective=f"{MARKER}: outside the summary]", body=quoted),
    ).repo
    assert ship(repo).exit_code() == 0
    bare = make_project(tmp_path / "bare", entry=entry_text(description=f"The gate looks for `{MARKER}` markers."), task=task_text(body=f"{quoted}\n{MARKER}: bare]")).repo
    assert ship(bare).exit_code() == 1


def test_marker_detectors_handle_spans_fences_and_sections() -> None:
    assert entry_has_marker(f"---\nsummary: {MARKER}: x]\n---\n")
    assert not entry_has_marker(f"a `{MARKER}` b ``{MARKER} `x` y`` c")
    assert not entry_has_marker(f"~~~\n{MARKER}\n~~~\n")
    assert entry_has_marker(f"```\nx\n```\n{MARKER}: after the fence]")
    assert summary_has_marker(f"## Delivery summary\n\n{MARKER}: x]\n\n## Other\n")
    assert not summary_has_marker(f"## Objective\n{MARKER}: x]\n\n## Delivery summary\n\nfilled\n\n## Other\n{MARKER}: y]\n")
    assert not summary_has_marker(f"```\n## Delivery summary\n{MARKER}\n```\n")
    assert not summary_has_marker("no summary section")


def test_task_ship_blocks_on_memory_validator_error_naming_it(tmp_path: Path) -> None:
    project = make_project(tmp_path)
    repo = project.repo
    roadmap = repo / LEDGER / "roadmap.md"
    roadmap.write_text(ROADMAP_TEXT.format(completed=""), encoding="utf-8")
    report = ship(repo)
    assert report.exit_code() == 1
    assert "Completed on" in report.render()
    roadmap.write_text(ROADMAP_TEXT.format(completed="2026-12-05"), encoding="utf-8")
    assert ship(repo).exit_code() == 0


def test_task_ship_gate_finds_no_marker_in_this_repos_harvested_files() -> None:
    entries = sorted((REPO_ROOT / LEDGER / "deliveries").glob("*.md"))
    tasks = sorted((REPO_ROOT / COMPLETED).glob("*.md"))
    assert entries and tasks
    for path in entries:
        assert not entry_has_marker(path.read_text(encoding="utf-8")), path.name
    for path in tasks:
        assert not summary_has_marker(path.read_text(encoding="utf-8")), path.name


# --- acceptance criterion 3: commit through the hook, resumable ---------------

def test_task_ship_stages_all_and_commits_with_message(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    (repo / "scratch.txt").write_text("untracked work\n", encoding="utf-8")
    (repo / LEDGER / "deliveries" / "_template.md").write_text("---\nid: changed\n---\n", encoding="utf-8")
    report = ship(repo)
    assert report.exit_code() == 0, report.render()
    assert git(repo, "log", "-1", "--format=%s", "develop").strip() == MESSAGE
    files = git(repo, "show", "--name-only", "--format=", "develop").split()
    for name in ("scratch.txt", COMPLETED_REL, ENTRY_REL, (LEDGER / "deliveries" / "_template.md").as_posix()):
        assert name in files, name
    staged = re.search(r"(\d+) file", report.render())
    assert staged and int(staged.group(1)) == len(files)
    assert git(repo, "status", "--porcelain") == ""


def test_task_ship_requires_message_only_when_committing(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    before = snapshot(repo)
    report = ship(repo, message=None)
    assert report.exit_code() == 1
    assert "-m" in report.render()
    assert snapshot(repo) == before
    committed = make_project(tmp_path / "committed", committed=True).repo
    assert ship(committed, message=None).exit_code() == 0


def test_task_ship_hook_rejection_blocks_and_rerun_commits_once(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    flag = tmp_path / "flag"
    install_hook(repo, "pre-commit", f'[ -f "{flag}" ] || {{ echo "ERROR: {ENTRY_REL}: summary missing" >&2; exit 1; }}')
    head = git(repo, "rev-parse", "HEAD")
    report = ship(repo)
    assert report.exit_code() == 1
    assert f"ERROR: {ENTRY_REL}" in report.render()
    assert git(repo, "branch", "--show-current").strip() == BRANCH
    assert git(repo, "rev-parse", "HEAD") == head
    flag.write_text("", encoding="utf-8")
    before = commit_count(repo, BRANCH)
    assert ship(repo).exit_code() == 0
    assert commit_count(repo, "develop") == before + 1


def test_task_ship_rerun_with_nothing_to_commit_continues_at_merge(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    count = commit_count(repo, BRANCH)
    report = ship(repo, message=None)
    assert report.exit_code() == 0, report.render()
    assert commit_count(repo, "develop") == count
    assert BRANCH not in git(repo, "branch", "--list")


# --- acceptance criterion 4: remote sync ---------------------------------------

def test_task_ship_fast_forwards_develop_before_merge(tmp_path: Path) -> None:
    project = make_project(tmp_path, committed=True)
    repo = project.repo
    push_from_other_clone(project, tmp_path)
    git(repo, "fetch", "-q", "origin")
    git(repo, "merge", "-q", "--no-edit", "origin/develop")
    assert "other.txt" not in git(repo, "ls-tree", "-r", "--name-only", "develop")
    origin_refs = git(project.origin, "for-each-ref")
    report = ship(repo, message=None)
    assert report.exit_code() == 0, report.render()
    assert "other.txt" in git(repo, "ls-tree", "-r", "--name-only", "develop")
    assert git(project.origin, "for-each-ref") == origin_refs


def test_task_ship_blocks_when_develop_diverged(tmp_path: Path) -> None:
    project = make_project(tmp_path, committed=True)
    repo = project.repo
    git(repo, "checkout", "-q", "develop")
    (repo / "local.txt").write_text("local\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "chore: local develop commit")
    git(repo, "checkout", "-q", BRANCH)
    push_from_other_clone(project, tmp_path)
    develop = git(repo, "rev-parse", "develop")
    report = ship(repo, message=None)
    assert report.exit_code() == 1
    assert "git merge origin/develop" in report.render()
    assert git(repo, "branch", "--show-current").strip() == BRANCH
    assert git(repo, "rev-parse", "develop") == develop
    assert git(repo, "log", "--merges", "--format=%H", "develop") == ""


@pytest.mark.parametrize("ref", ["origin/develop", "develop"])
def test_task_ship_blocks_when_branch_behind_develop(tmp_path: Path, ref: str) -> None:
    project = make_project(tmp_path, committed=True)
    repo = project.repo
    if ref == "origin/develop":
        push_from_other_clone(project, tmp_path)
    else:
        git(repo, "checkout", "-q", "develop")
        (repo / "local.txt").write_text("local\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "chore: local develop commit")
        git(repo, "checkout", "-q", BRANCH)
    report = ship(repo, message=None)
    text = report.render()
    assert report.exit_code() == 1
    assert f"git merge {ref}" in text and "re-run the tests" in text
    assert git(repo, "branch", "--show-current").strip() == BRANCH
    assert git(repo, "status", "--porcelain") == ""
    assert BRANCH in git(repo, "branch", "--list")


def test_task_ship_offline_warns_and_merges_locally(tmp_path: Path) -> None:
    project = make_project(tmp_path, committed=True)
    repo = project.repo
    git(repo, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    report = ship(repo, message=None)
    assert report.exit_code() == 2
    assert "WARN:" in report.render() and "offline" in report.render()
    assert git(repo, "branch", "--show-current").strip() == "develop"
    assert BRANCH not in git(repo, "branch", "--list")


# --- acceptance criterion 5: merge, cleanup and final state --------------------

def test_task_ship_merges_deletes_branch_and_ends_on_clean_develop(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    report = ship(repo)
    assert report.exit_code() == 0, report.render()
    assert git(repo, "branch", "--show-current").strip() == "develop"
    assert git(repo, "status", "--porcelain") == ""
    assert BRANCH not in git(repo, "branch", "--list")
    assert COMPLETED_REL in git(repo, "ls-tree", "-r", "--name-only", "develop")
    assert ACTIVE_REL not in git(repo, "ls-tree", "-r", "--name-only", "develop")


def test_task_ship_failed_merge_aborts_and_blocks(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "develop")
    collision = repo / COMPLETED_REL
    collision.write_text("untracked and in the way\n", encoding="utf-8")
    report = ship(repo, message=None)
    assert report.exit_code() == 1
    assert "git merge" in report.render()
    assert not (repo / ".git" / "MERGE_HEAD").exists()
    assert git(repo, "branch", "--show-current").strip() == "develop"
    assert BRANCH in git(repo, "branch", "--list")
    collision.unlink()
    assert ship(repo, message=None).exit_code() == 0


def test_task_ship_aborts_a_merge_left_in_progress(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = make_project(tmp_path, committed=True).repo
    real = task_ship._git
    calls: list[tuple[str, ...]] = []

    def fake(root: Path, *args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        if args[:2] == ("merge", "--no-edit"):
            return subprocess.CompletedProcess(args, 1, "CONFLICT (content): demo", "")
        if args[:3] == ("rev-parse", "-q", "--verify") and args[3] == "MERGE_HEAD":
            return subprocess.CompletedProcess(args, 0, "abc\n", "")
        return real(root, *args, **kwargs)

    monkeypatch.setattr(task_ship, "_git", fake)
    report = ship(repo, message=None)
    assert report.exit_code() == 1
    assert ("merge", "--abort") in calls


def test_task_ship_resumes_on_develop_with_branch_merged(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "develop")
    git(repo, "merge", "-q", "--no-edit", BRANCH)
    assert BRANCH in git(repo, "branch", "--list")
    report = ship(repo, message=None)
    assert report.exit_code() == 0, report.render()
    assert BRANCH not in git(repo, "branch", "--list")


def test_task_ship_resumes_on_develop_with_branch_not_merged(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    git(repo, "checkout", "-q", "develop")
    report = ship(repo, message=None)
    assert report.exit_code() == 0, report.render()
    assert BRANCH not in git(repo, "branch", "--list")
    assert COMPLETED_REL in git(repo, "ls-tree", "-r", "--name-only", "develop")


def test_task_ship_rerun_after_finished_ship_is_a_noop(tmp_path: Path) -> None:
    repo = make_project(tmp_path).repo
    assert ship(repo).exit_code() == 0
    before, refs_before, log = snapshot(repo), refs(repo), git(repo, "log", "--oneline")
    report = ship(repo)
    assert report.exit_code() == 0, report.render()
    assert snapshot(repo) == before and refs(repo) == refs_before and git(repo, "log", "--oneline") == log
    (repo / "stray.txt").write_text("x\n", encoding="utf-8")
    assert ship(repo).exit_code() == 1


def test_task_ship_warns_when_final_state_is_off(tmp_path: Path) -> None:
    repo = make_project(tmp_path, committed=True).repo
    install_hook(repo, "post-merge", "echo stray > stray.txt")
    report = ship(repo, message=None)
    assert report.exit_code() == 2
    assert "stray.txt" in report.render() or "uncommitted" in report.render()
    assert git(repo, "branch", "--show-current").strip() == "develop"


# --- acceptance criterion 6: safety, report, dry run, CLI ----------------------

def test_task_ship_never_pushes_forces_or_bypasses_hooks(tmp_path: Path) -> None:
    project = make_project(tmp_path)
    before = git(project.origin, "for-each-ref")
    assert ship(project.repo).exit_code() == 0
    assert git(project.origin, "for-each-ref") == before
    tree = ast.parse((CLI / "task_ship.py").read_text(encoding="utf-8"))
    literals = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert not literals & {"push", "--force", "--no-verify", "-D", "-f"}


def test_task_ship_dry_run_changes_nothing_and_lists_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    project = make_project(tmp_path, entry=entry_text(summary=f"{MARKER}: one line]"))
    repo = project.repo
    (repo / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    push_from_other_clone(project, tmp_path)
    before, refs_before = snapshot(repo), refs(repo)
    index_before = git(repo, "diff", "--cached")
    report = ship(repo, dry_run=True)
    assert snapshot(repo) == before and refs(repo) == refs_before
    assert git(repo, "diff", "--cached") == index_before
    assert "[DRY-RUN]" in report.render()
    assert report.exit_code() == 1 and ENTRY_REL in report.render()
    files = would_stage(repo)
    assert "scratch.txt" in files and ENTRY_REL in files and COMPLETED_REL in files
    fixed = make_project(tmp_path / "ok").repo
    code = run_task_ship(str(fixed), ACTIVE_REL, MESSAGE, True)
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out[0].startswith("[DRY-RUN]")
    assert ENTRY_REL in out and COMPLETED_REL in out
    assert git(fixed, "branch", "--show-current").strip() == BRANCH


def test_task_ship_report_is_short(tmp_path: Path) -> None:
    repo = make_project(tmp_path / "a").repo
    assert len(ship(repo, dry_run=True).render().splitlines()) <= MAX_REPORT_LINES
    assert len(ship(repo).render().splitlines()) <= MAX_REPORT_LINES
    offline = make_project(tmp_path / "b", committed=True).repo
    git(offline, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    assert len(ship(offline, message=None).render().splitlines()) <= MAX_REPORT_LINES


def test_cli_task_ship_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_project(tmp_path, committed=True).repo
    missing = spine.main(["task", "ship", "docs/memory/active_tasks/fj-999-none.md", "--project-root", str(repo)])
    assert missing == 1
    assert "BLOCKED:" in capsys.readouterr().out
    git(repo, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    assert spine.main(["task", "ship", ACTIVE_REL, "--project-root", str(repo), "-m", MESSAGE]) == 2
    assert "WARN:" in capsys.readouterr().out
    assert spine.main(["task", "ship", ACTIVE_REL, "--project-root", str(repo)]) == 0
    ok = make_project(tmp_path / "ok", committed=True).repo
    assert spine.main(["task", "ship", ACTIVE_REL, "--project-root", str(ok), "--message", MESSAGE]) == 0


def test_cli_usage_lists_task_ship() -> None:
    assert "task ship <task-file>" in (REPO_ROOT / "scripts" / "spine.py").read_text(encoding="utf-8")
