"""Tests for spine_cli.task_close and ``spine.py task close``."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
import spine_validate  # noqa: E402
from spine_cli import task_close  # noqa: E402
from spine_cli.frontmatter import set_field  # noqa: E402
from spine_cli.lifecycle import MAX_REPORT_LINES  # noqa: E402
from spine_cli.memory import read_frontmatter, read_frontmatter_list  # noqa: E402
from spine_cli.task_close import (  # noqa: E402
    DELIVERY_SUMMARY_HEADING,
    FILL_IN_MARKER,
    close_task,
    find_delivery_entry,
)

CLI = REPO_ROOT / "scripts" / "spine_cli"
TODAY = "2026-12-05"
STEM = "fj-004-demo"
BRANCH = f"feature/{STEM}"
ACTIVE = Path("docs/memory/active_tasks")
COMPLETED = Path("docs/memory/completed_tasks")
DELIVERIES = Path("docs/memory/ledger/deliveries")
ROADMAP = Path("docs/memory/ledger/roadmap.md")
TASK_REL = (ACTIVE / f"{STEM}.md").as_posix()
MOVED_REL = (COMPLETED / f"{STEM}.md").as_posix()
PRIVATE_ROADMAP_IMPORT_RE = re.compile(r"from spine_cli\.roadmap_dates import[^\n]*\b_\w+")

TASK_TEXT = """---
task_id: fj-004
title: Demo close
goal: Demo goal
status: {status}
tags:
  - area/workflow
  - type/feature
branch: {branch}
base: {base}
roadmap_idea: I39
epic: fj-E01
created_at: 2026-12-01
updated_at: 2026-12-02
completed_at:
related_learnings: []
---

# fj-004-demo

## Objective

Demo.

## Acceptance Criteria

- [ ] Demo

## Execution notes

{notes}

## Execution evidence

{evidence}
"""
NOTES = "- 2026-12-02 — decision — chose the simple path"
EVIDENCE = "**Tests executed:** `pytest tests/`\n**Test results:** 3 passed"
OTHER_TASK = """---
task_id: fj-005
title: Other
goal: Other goal
status: {status}
tags:
  - type/feature
branch: feature/fj-005-other
base: develop
roadmap_idea: I39
created_at: 2026-12-01
updated_at: 2026-12-01
---

# fj-005-other
"""
ROADMAP_TEXT = """---
last_updated: 2026-12-01
last_reviewed: 2026-12-01
---

# Roadmap

## Goals

### G1: Demo goal

- **Status:** Active

## Completed milestones

| Completed on | Type | ID | Title | Tasks |
|---|---|---|---|---|

## Idea Bank

| ID | Idea | Goal | ICE | Confidence | Impact | Status | Completed on |
|----|------|------|-----|------------|--------|--------|--------------|
| I38 | Earlier idea | G1 | 10 | 5 | 8 | Candidate |  |
| I39 | Demo idea | G1 | 30 | 7 | 9 | In Progress |  |

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
| 2026-12-01 | I39 | Planned as task fj-004-demo (In Progress) |
"""
TEMPLATE = "---\nid: x\n---\n"


def git(cwd: Path, *args: str) -> str:
    """Run git in ``cwd`` and return stdout."""
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def task_text(status: str = "REVIEW", branch: str = BRANCH, base: str = "develop", notes: str = NOTES, evidence: str = EVIDENCE) -> str:
    """Render the task file of the fixture."""
    return TASK_TEXT.format(status=status, branch=branch, base=base, notes=notes, evidence=evidence)


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Fixed identity, no signing, no developer config."""
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = Test\n\temail = test@example.com\n[commit]\n\tgpgsign = false\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def make_repo(tmp_path: Path, *, task: str | None = None, others: str | None = None, branch: str = BRANCH, track: bool = True) -> Path:
    """Repo on ``develop`` with a REVIEW task committed, then the task branch checked out."""
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "develop")
    for folder in (ACTIVE, COMPLETED, DELIVERIES, DELIVERIES.parent / "learnings", DELIVERIES.parent / "decisions"):
        (repo / folder).mkdir(parents=True, exist_ok=True)
        (repo / folder / ".gitkeep").write_text("", encoding="utf-8")
    for folder in ("deliveries", "learnings", "decisions"):
        (repo / DELIVERIES.parent / folder / "_template.md").write_text(TEMPLATE, encoding="utf-8")
    (repo / ROADMAP).write_text(ROADMAP_TEXT, encoding="utf-8")
    (repo / ACTIVE / f"{STEM}.md").write_text(task if task is not None else task_text(), encoding="utf-8")
    if others is not None:
        (repo / ACTIVE / "fj-005-other.md").write_text(OTHER_TASK.format(status=others), encoding="utf-8")
    git(repo, "add", "-A")
    if not track:
        git(repo, "rm", "-q", "--cached", TASK_REL)
    git(repo, "commit", "-q", "-m", "seed")
    if branch != "develop":
        git(repo, "checkout", "-q", "-b", branch)
    return repo


def close(repo: Path, file: str = TASK_REL, *, dry_run: bool = False, today: str = TODAY):
    """Run ``close_task`` on the fixture task."""
    return close_task(repo, file, today=today, dry_run=dry_run)


def snapshot(repo: Path) -> tuple[dict[str, bytes], str, str]:
    """Every file outside ``.git``, ``git status --porcelain`` and ``HEAD``."""
    files = {
        str(path.relative_to(repo)): path.read_bytes()
        for path in sorted(repo.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(repo).parts
    }
    return files, git(repo, "status", "--porcelain"), git(repo, "rev-parse", "HEAD")


def assert_blocked_without_changes(repo: Path, report, *needles: str, file: str = TASK_REL) -> None:
    before = snapshot(repo)
    again = close(repo, file)
    assert snapshot(repo) == before
    assert report.exit_code() == 1
    assert again.exit_code() == 1
    text = report.render()
    for needle in needles:
        assert needle in text


def roadmap_text(repo: Path) -> str:
    return (repo / ROADMAP).read_text(encoding="utf-8")


def idea_row(repo: Path, idea: str) -> str:
    return next(line for line in roadmap_text(repo).splitlines() if line.startswith(f"| {idea} "))


def delivery_files(repo: Path) -> list[Path]:
    return sorted(path for path in (repo / DELIVERIES).glob("*.md") if not path.name.startswith("_") and path.name != "INDEX.md")


# --- acceptance criterion 1: preconditions ---------------------------------
def test_task_close_blocks_on_invalid_task_or_gitflow_fields(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, task=task_text(base="main"))
    report = close(repo)
    assert_blocked_without_changes(repo, report, "base is 'main'")
    missing = close(repo, "docs/memory/active_tasks/fj-999-none.md")
    assert missing.exit_code() == 1 and "not found" in missing.render()
    outside = repo / "notes.md"
    outside.write_text("x", encoding="utf-8")
    assert close(repo, "notes.md").exit_code() == 1


def test_task_close_blocks_on_non_gitflow_branch_field(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, task=task_text(branch="fix/demo"), branch="fix/demo")
    assert_blocked_without_changes(repo, close(repo), "GitFlow requires feature/")


def test_task_close_blocks_off_the_task_branch(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, branch="develop")
    assert_blocked_without_changes(repo, close(repo), "develop", BRANCH)


@pytest.mark.parametrize("status", ["PLANNING", "IN_PROGRESS"])
def test_task_close_requires_review_status(tmp_path: Path, status: str) -> None:
    repo = make_repo(tmp_path, task=task_text(status=status))
    assert_blocked_without_changes(repo, close(repo), f"status is {status}", "task review")


def test_task_close_blocks_until_completion_gate_passes(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, task=task_text(notes="", evidence="**Tests executed:**\n**Test results:** [passed/failed]"))
    report = close(repo)
    assert_blocked_without_changes(repo, report, "Execution notes", "Tests executed", "Test results")
    assert len(report.blocked) == 3


def test_task_close_blocks_untracked_task_file(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, track=False)
    assert_blocked_without_changes(repo, close(repo), "git add docs/memory/active_tasks/fj-004-demo.md")


def test_task_close_blocks_outside_a_git_work_tree(tmp_path: Path) -> None:
    repo = tmp_path / "plain"
    (repo / ACTIVE).mkdir(parents=True)
    (repo / ACTIVE / f"{STEM}.md").write_text(task_text(), encoding="utf-8")
    report = close(repo)
    assert report.exit_code() == 1 and "git work tree" in report.render()


def test_task_close_reuses_the_shared_completion_gate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = (CLI / "task_close.py").read_text(encoding="utf-8")
    assert re.search(r"from spine_cli\.task_review import[^\n]*\bcompletion_gate\b", source)
    assert "def completion_gate" not in source
    monkeypatch.setattr(task_close, "completion_gate", lambda text: ["shared gate says no"])
    repo = make_repo(tmp_path)
    assert_blocked_without_changes(repo, close(repo), "shared gate says no")


# --- acceptance criterion 2: DONE and move ---------------------------------
def test_task_close_marks_done_and_moves_with_git_mv(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    original = (repo / TASK_REL).read_text(encoding="utf-8")
    report = close(repo)
    assert report.exit_code() == 0, report.render()
    assert not (repo / TASK_REL).exists()
    moved = (repo / MOVED_REL).read_text(encoding="utf-8")
    expected = set_field(set_field(set_field(original, "status", "DONE"), "completed_at", TODAY), "updated_at", TODAY)
    assert moved.split(DELIVERY_SUMMARY_HEADING)[0].rstrip("\n") == expected.rstrip("\n")
    assert "R" in git(repo, "diff", "--cached", "--name-status").split("\t")[0]
    assert MOVED_REL in git(repo, "diff", "--cached", "--name-status")


def test_task_close_creates_completed_tasks_folder_when_missing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / COMPLETED / ".gitkeep").unlink()
    git(repo, "rm", "-q", "--cached", (COMPLETED / ".gitkeep").as_posix())
    (repo / COMPLETED).rmdir()
    assert close(repo).exit_code() == 0
    assert (repo / MOVED_REL).is_file()


def test_task_close_rerun_on_moved_file_changes_nothing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    assert close(repo).exit_code() == 0
    after_first = snapshot(repo)
    for path in (MOVED_REL, TASK_REL):
        report = close(repo, path, today="2026-12-09")
        assert report.exit_code() == 0, report.render()
        assert snapshot(repo) == after_first


def test_task_close_resumes_a_done_task_left_in_active_tasks(tmp_path: Path) -> None:
    done = set_field(set_field(task_text(status="DONE"), "completed_at", TODAY), "updated_at", TODAY)
    repo = make_repo(tmp_path, task=done)
    report = close(repo)
    assert report.exit_code() == 0, report.render()
    assert (repo / MOVED_REL).is_file() and not (repo / TASK_REL).exists()
    assert read_frontmatter((repo / MOVED_REL).read_text(encoding="utf-8"))["completed_at"] == TODAY
    assert len(delivery_files(repo)) == 1


# --- acceptance criterion 3: skeletons ---------------------------------------
def test_task_close_writes_delivery_entry_skeleton(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    close(repo)
    files = delivery_files(repo)
    assert [path.name for path in files] == [f"{TODAY}-{STEM}.md"]
    text = files[0].read_text(encoding="utf-8")
    fields = read_frontmatter(text)
    assert fields["id"] == f"{TODAY}-{STEM}" and fields["date"] == TODAY
    assert fields["title"] == "Demo close" and fields["task"] == STEM
    assert read_frontmatter_list(text, "tags") == ["area/workflow", "type/feature"]
    assert f'summary: "{FILL_IN_MARKER}' in text and f'why: "{FILL_IN_MARKER}' in text
    assert f"**Branch:** {BRANCH}" in text
    assert f"**Description:** {FILL_IN_MARKER}" in text
    assert find_delivery_entry(repo, STEM) == files[0]
    assert find_delivery_entry(repo, "fj-999-none") is None


def test_task_close_never_overwrites_existing_delivery_entry(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    existing = repo / DELIVERIES / f"2026-12-03-{STEM}.md"
    existing.write_text(f"---\nid: 2026-12-03-{STEM}\ndate: 2026-12-03\ntitle: Written by the model\nsummary: Done\ntask: {STEM}\n---\n\nbody\n", encoding="utf-8")
    before = existing.read_bytes()
    close(repo)
    assert existing.read_bytes() == before
    assert delivery_files(repo) == [existing]
    assert find_delivery_entry(repo, STEM) == existing


def test_task_close_appends_delivery_summary_skeleton_once(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    close(repo)
    text = (repo / MOVED_REL).read_text(encoding="utf-8")
    assert text.count(DELIVERY_SUMMARY_HEADING) == 1
    summary = text.split(DELIVERY_SUMMARY_HEADING)[1]
    assert summary.count(FILL_IN_MARKER) >= 4
    assert f"ledger/deliveries/{TODAY}-{STEM}.md" in summary
    for label in ("**Evidence", "**Notes promoted", "**Learnings and decisions"):
        assert label in summary
    assert "**Idea Bank:** I39 → Done" in summary
    close(repo, MOVED_REL)
    assert (repo / MOVED_REL).read_text(encoding="utf-8").count(DELIVERY_SUMMARY_HEADING) == 1


def test_task_close_ignores_a_heading_mentioned_in_prose(tmp_path: Path) -> None:
    prose = task_text().replace("Demo.\n", f"Demo. A later step appends `{DELIVERY_SUMMARY_HEADING}` to the task.\n", 1)
    repo = make_repo(tmp_path, task=prose)
    close(repo)
    text = (repo / MOVED_REL).read_text(encoding="utf-8")
    assert f"\n{DELIVERY_SUMMARY_HEADING}\n" in text
    assert text.count(f"\n{DELIVERY_SUMMARY_HEADING}\n") == 1


def test_task_close_keeps_an_existing_delivery_summary(tmp_path: Path) -> None:
    text = task_text(status="DONE") + f"\n{DELIVERY_SUMMARY_HEADING}\n\nWritten by hand.\n"
    repo = make_repo(tmp_path, task=text)
    close(repo)
    assert (repo / MOVED_REL).read_text(encoding="utf-8").count(DELIVERY_SUMMARY_HEADING) == 1
    assert "Written by hand." in (repo / MOVED_REL).read_text(encoding="utf-8")


# --- acceptance criterion 4: Idea Bank and dates ------------------------------
def test_task_close_sets_idea_done_when_no_open_linked_task(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, others="DONE")
    close(repo)
    assert "| Done |" in idea_row(repo, "I39")
    assert f"| {TODAY} | I39 | Harvested task {STEM} → Done |" in roadmap_text(repo)
    assert "last_updated: " + TODAY in roadmap_text(repo)


def test_task_close_keeps_idea_status_with_open_linked_tasks(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, others="PLANNING")
    close(repo)
    assert "| In Progress |" in idea_row(repo, "I39")
    assert f"| {TODAY} | I39 | Harvested task {STEM} — still In Progress (open tasks remain) |" in roadmap_text(repo)
    assert "stays `In Progress`" in (repo / MOVED_REL).read_text(encoding="utf-8") or "stays In Progress" in (repo / MOVED_REL).read_text(encoding="utf-8")


def test_task_close_never_logs_the_harvest_twice(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    close(repo)
    once = roadmap_text(repo)
    close(repo, MOVED_REL)
    assert roadmap_text(repo) == once
    assert once.count(f"Harvested task {STEM}") == 1


def test_task_close_fills_completed_on_via_roadmap_dates(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    close(repo)
    assert idea_row(repo, "I39").rstrip().endswith(f"| Done | {TODAY} |")
    assert f"| {TODAY} | Idea | I39 | Demo idea | fj-004 |" in roadmap_text(repo)


def test_task_close_never_touches_ice_confidence_impact_or_goals(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, others="PLANNING")
    close(repo)
    after = roadmap_text(repo)
    assert "| I38 | Earlier idea | G1 | 10 | 5 | 8 | Candidate |  |" in after
    assert "| I39 | Demo idea | G1 | 30 | 7 | 9 | In Progress |" in after
    assert "### G1: Demo goal\n\n- **Status:** Active" in after


def test_task_close_warns_when_idea_row_missing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    text = roadmap_text(repo).replace("| I39 | Demo idea | G1 | 30 | 7 | 9 | In Progress |  |\n", "")
    (repo / ROADMAP).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    report = close(repo)
    assert report.exit_code() == 2
    assert "no Idea Bank row for I39" in report.render()
    assert roadmap_text(repo) == text
    assert (repo / MOVED_REL).is_file()


def test_task_close_warns_when_roadmap_missing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / ROADMAP).unlink()
    report = close(repo)
    assert report.exit_code() == 2
    assert not (repo / ROADMAP).exists()
    assert "roadmap" in report.render()


def test_task_close_without_roadmap_idea_skips_the_roadmap(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, task=task_text().replace("roadmap_idea: I39\n", "roadmap_idea:\n"))
    before = roadmap_text(repo)
    report = close(repo)
    assert report.exit_code() == 0, report.render()
    assert roadmap_text(repo) == before
    assert "**Idea Bank:** no roadmap_idea" in (repo / MOVED_REL).read_text(encoding="utf-8")


def test_lifecycle_modules_import_only_public_roadmap_helpers() -> None:
    for name in ("task_new.py", "task_close.py"):
        path = CLI / name
        assert path.is_file()
        assert not PRIVATE_ROADMAP_IMPORT_RE.search(path.read_text(encoding="utf-8")), f"{name} imports a private roadmap_dates helper"


# --- acceptance criterion 5: indexes and validator ---------------------------
def test_task_close_regenerates_ledger_indexes(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    close(repo)
    index = (repo / DELIVERIES / "INDEX.md").read_text(encoding="utf-8")
    assert f"{TODAY}-{STEM}" in index or "Demo close" in index


def test_task_close_reports_memory_validator_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = make_repo(tmp_path)

    def failing(root: Path, report: spine_validate.Report | None = None) -> spine_validate.Report:
        result = report or spine_validate.Report(quiet=True)
        result.errors, result.warnings = 2, 1
        return result

    monkeypatch.setattr(spine_validate, "validate_memory", failing)
    report = close(repo)
    assert report.exit_code() == 2
    assert any("2 error" in warning for warning in report.warnings)

    clean = make_repo(tmp_path / "second")

    def warnings_only(root: Path, report: spine_validate.Report | None = None) -> spine_validate.Report:
        result = report or spine_validate.Report(quiet=True)
        result.warnings = 3
        return result

    monkeypatch.setattr(spine_validate, "validate_memory", warnings_only)
    plain = close(clean)
    assert plain.exit_code() == 0
    assert any("3 warning" in line and "spine_validate.py memory" in line for line in plain.lines)


def test_task_close_writes_no_learning_decision_or_progress_change(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    progress = repo / "docs/memory/ledger/progress.md"
    progress.write_text("---\nnext_step: x\n---\n## Current state\n- Next: y\n", encoding="utf-8")
    git(repo, "add", "-A")
    before = progress.read_bytes()
    close(repo)
    assert progress.read_bytes() == before
    for folder in ("learnings", "decisions"):
        names = sorted(path.name for path in (repo / DELIVERIES.parent / folder).glob("*.md"))
        assert names in (["_template.md"], ["INDEX.md", "_template.md"])


# --- acceptance criterion 6: report, dry run, CLI -----------------------------
def test_task_close_dry_run_changes_nothing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    before = snapshot(repo)
    report = close(repo, dry_run=True)
    assert snapshot(repo) == before
    assert report.exit_code() == 0, report.render()
    rendered = report.render()
    assert rendered.startswith("[DRY-RUN]") and "would" in rendered


def test_task_close_report_is_short(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, others="PLANNING")
    assert len(close(repo).render().splitlines()) <= MAX_REPORT_LINES
    assert len(close(repo, dry_run=True).render().splitlines()) <= MAX_REPORT_LINES


def test_task_close_never_commits_or_touches_the_network(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    head = git(repo, "rev-parse", "HEAD")
    close(repo)
    assert git(repo, "rev-parse", "HEAD") == head
    source = (CLI / "task_close.py").read_text(encoding="utf-8")
    for word in ("fetch", "push", "commit", "--force", "pull"):
        assert word not in source, word


def test_cli_task_close_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    off_branch = spine.main(["task", "close", TASK_REL, "--project-root", str(repo), "--dry-run"])
    assert off_branch == 0
    assert (repo / TASK_REL).is_file()
    assert spine.main(["task", "close", "docs/memory/active_tasks/fj-999-none.md", "--project-root", str(repo)]) == 1
    assert "BLOCKED:" in capsys.readouterr().out
    (repo / ROADMAP).unlink()
    assert spine.main(["task", "close", TASK_REL, "--project-root", str(repo)]) == 2
    assert "WARN:" in capsys.readouterr().out
    assert spine.main(["task", "close", MOVED_REL, "--project-root", str(repo)]) == 2
