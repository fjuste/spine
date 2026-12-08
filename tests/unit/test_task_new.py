"""Tests for spine_cli.task_new and ``spine.py task new``."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli.lifecycle import MAX_REPORT_LINES, Report  # noqa: E402
from spine_cli.memory import read_frontmatter, read_frontmatter_list  # noqa: E402
from spine_cli.task_new import create_task  # noqa: E402
from spine_validate import validate_task  # noqa: E402

TODAY = "2026-12-04"
ACTIVE = Path("docs/memory/active_tasks")
COMPLETED = Path("docs/memory/completed_tasks")
EPICS = Path("docs/memory/epics")
ROADMAP = Path("docs/memory/ledger/roadmap.md")

ROADMAP_TEXT = """---
last_updated: 2026-01-01
last_reviewed: 2026-01-01
---

# Roadmap

## Idea Bank

| ID | Idea | Goal | ICE | Confidence | Status | Completed on |
|----|------|------|-----|------------|--------|--------------|
| I1 | First idea | G1 | 10 | 5 | Candidate |  |
| I2 | Done idea | G1 | 20 | 6 | Done | 2026-01-02 |
| I3 | Active idea | G1 | 30 | 7 | In Progress |  |

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
| 2026-01-01 | I1 | Added |
"""

EPIC_TEXT = """---
epic_id: fj-E01
title: Demo epic
goal: Demo goal
roadmap_idea: I1
tags:
  - type/feature
created_at: 2026-01-01
updated_at: 2026-01-01
---

# fj-E01-demo
"""


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Hide the developer's global git identity and spine.prefix from every test."""
    empty = tmp_path / "empty-gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def make_repo(tmp_path: Path, prefix: str | None = "fj") -> Path:
    """Create a repo with the memory folders, a roadmap and an epic."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    if prefix is not None:
        subprocess.run(["git", "config", "spine.prefix", prefix], cwd=repo, check=True)
    for folder in (ACTIVE, COMPLETED, EPICS, ROADMAP.parent):
        (repo / folder).mkdir(parents=True)
    (repo / ROADMAP).write_text(ROADMAP_TEXT, encoding="utf-8")
    (repo / EPICS / "fj-E01-demo.md").write_text(EPIC_TEXT, encoding="utf-8")
    return repo


def run(repo: Path, name: str = "demo-task", **overrides: object) -> Report:
    """Call ``create_task`` with defaults that need no roadmap link."""
    options: dict[str, object] = {
        "title": "Demo task",
        "goal": "One demo outcome.",
        "tags": ["area/workflow", "type/feature"],
        "idea": None,
        "epic": None,
        "depends_on": [],
        "today": TODAY,
        "dry_run": False,
    }
    options.update(overrides)
    return create_task(repo, name, **options)  # type: ignore[arg-type]


def tree(repo: Path) -> dict[str, bytes]:
    """Snapshot every file outside ``.git``."""
    return {
        str(path.relative_to(repo)): path.read_bytes()
        for path in sorted(repo.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(repo).parts
    }


def task_files(repo: Path) -> list[Path]:
    return sorted((repo / ACTIVE).glob("*.md"))


def review_log_rows(repo: Path) -> list[str]:
    text = (repo / ROADMAP).read_text(encoding="utf-8")
    return [line for line in text.split("## Review Log")[1].splitlines() if line.startswith("| 2")]


# --- acceptance criterion 1: the task file ---------------------------------


def test_task_new_writes_valid_planning_task(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    report = run(repo)
    assert report.exit_code() == 0
    path = repo / ACTIVE / "fj-001-demo-task.md"
    text = path.read_text(encoding="utf-8")
    fields = read_frontmatter(text)
    assert fields["task_id"] == "fj-001"
    assert fields["title"] == "Demo task"
    assert fields["goal"] == "One demo outcome."
    assert fields["status"] == "PLANNING"
    assert fields["branch"] == "feature/fj-001-demo-task"
    assert fields["base"] == "develop"
    assert fields["created_at"] == TODAY and fields["updated_at"] == TODAY
    assert read_frontmatter_list(text, "tags") == ["area/workflow", "type/feature"]
    assert validate_task(path).errors == 0


def test_task_new_drops_template_noise_and_keeps_sections(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo)
    text = (repo / ACTIVE / "fj-001-demo-task.md").read_text(encoding="utf-8")
    frontmatter = text.split("---")[1]
    assert not any(line.lstrip().startswith("#") for line in frontmatter.splitlines())
    assert "Reference template only" not in text
    assert "\n# fj-001-demo-task\n" in text
    for heading in ("## Objective", "## Acceptance Criteria", "## Test Strategy", "## Execution notes"):
        assert heading in text


@pytest.mark.parametrize("bad", ["Bad Name", "-x", "x-", "a--b", "x_y", "", "A"])
def test_task_new_rejects_invalid_name_with_code_1(tmp_path: Path, bad: str) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    report = run(repo, name=bad)
    assert report.exit_code() == 1
    assert tree(repo) == before


@pytest.mark.parametrize(
    "overrides",
    [{"title": ""}, {"goal": " "}, {"tags": []}, {"tags": ["a/1", "a/2", "a/3", "a/4", "a/5", "a/6"]}],
)
def test_task_new_requires_title_goal_and_one_to_five_tags(tmp_path: Path, overrides: dict[str, object]) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    assert run(repo, **overrides).exit_code() == 1
    assert tree(repo) == before


def test_task_new_prefix_error_exits_1(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, prefix=None)  # no spine.prefix and no user.name
    before = tree(repo)
    report = run(repo)
    assert report.exit_code() == 1
    assert "spine.prefix" in report.render()
    assert tree(repo) == before


def test_task_new_allocates_after_completed_tasks_and_keeps_similar_names_apart(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / COMPLETED / "fj-001-demo-task.md").write_text("done", encoding="utf-8")
    (repo / ACTIVE / "fj-002-task-new.md").write_text("other", encoding="utf-8")
    run(repo, name="new")
    assert (repo / ACTIVE / "fj-003-new.md").is_file()
    assert (repo / ACTIVE / "fj-002-task-new.md").read_text(encoding="utf-8") == "other"


# --- acceptance criterion 2: the Idea Bank ---------------------------------


def test_task_new_links_idea_bank_row(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    report = run(repo, idea="I1")
    assert report.exit_code() == 0
    text = (repo / ACTIVE / "fj-001-demo-task.md").read_text(encoding="utf-8")
    assert read_frontmatter(text)["roadmap_idea"] == "I1"
    roadmap = (repo / ROADMAP).read_text(encoding="utf-8")
    assert "| I1 | First idea | G1 | 10 | 5 | In Progress |  |" in roadmap
    assert "last_updated: 2026-12-04" in roadmap
    assert "last_reviewed: 2026-01-01" in roadmap
    assert review_log_rows(repo)[-1] == "| 2026-12-04 | I1 | Planned as task fj-001-demo-task (In Progress) |"
    assert "| I2 | Done idea | G1 | 20 | 6 | Done | 2026-01-02 |" in roadmap


def test_task_new_keeps_done_idea_done(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, idea="I2")
    roadmap = (repo / ROADMAP).read_text(encoding="utf-8")
    assert "| I2 | Done idea | G1 | 20 | 6 | Done | 2026-01-02 |" in roadmap
    assert len(review_log_rows(repo)) == 2


def test_task_new_keeps_in_progress_idea_as_it_is(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, idea="I3")
    assert "| I3 | Active idea | G1 | 30 | 7 | In Progress |  |" in (repo / ROADMAP).read_text(encoding="utf-8")


def test_task_new_warns_when_idea_row_missing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    roadmap_before = (repo / ROADMAP).read_bytes()
    report = run(repo, idea="I9")
    assert report.exit_code() == 2
    assert "WARN:" in report.render() and "I9" in report.render()
    text = (repo / ACTIVE / "fj-001-demo-task.md").read_text(encoding="utf-8")
    assert read_frontmatter(text)["roadmap_idea"] == "I9"
    assert (repo / ROADMAP).read_bytes() == roadmap_before


def test_task_new_rejects_malformed_idea(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    assert run(repo, idea="idea-1").exit_code() == 1
    assert tree(repo) == before


# --- acceptance criterion 3: the epic --------------------------------------


def test_task_new_links_epic_without_touching_roadmap(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    roadmap_before = (repo / ROADMAP).read_bytes()
    report = run(repo, epic="fj-E01", depends_on=["fj-001", "007"])
    assert report.exit_code() == 0
    text = (repo / ACTIVE / "fj-001-demo-task.md").read_text(encoding="utf-8")
    fields = read_frontmatter(text)
    assert fields["epic"] == "fj-E01"
    assert fields["roadmap_idea"] == "I1"
    assert "depends_on: [fj-001, 007]" in text
    assert read_frontmatter_list(text, "depends_on") == ["fj-001", "007"]
    assert validate_task(repo / ACTIVE / "fj-001-demo-task.md").errors == 0
    assert (repo / ROADMAP).read_bytes() == roadmap_before


def test_task_new_epic_without_dependencies_writes_empty_list(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, epic="fj-E01")
    assert "\ndepends_on: []\n" in (repo / ACTIVE / "fj-001-demo-task.md").read_text(encoding="utf-8")


def test_task_new_rejects_unknown_epic(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    report = run(repo, epic="fj-E09")
    assert report.exit_code() == 1 and "fj-E09" in report.render()
    assert tree(repo) == before


@pytest.mark.parametrize("dependency", ["abc", "fj-1", "FJ-001", "fj-001-x"])
def test_task_new_rejects_malformed_dependency(tmp_path: Path, dependency: str) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    assert run(repo, epic="fj-E01", depends_on=[dependency]).exit_code() == 1
    assert tree(repo) == before


def test_task_new_rejects_dependencies_without_epic_and_idea_with_epic(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    assert run(repo, depends_on=["fj-001"]).exit_code() == 1
    assert run(repo, idea="I1", epic="fj-E01").exit_code() == 1
    assert tree(repo) == before


# --- acceptance criterion 4: idempotency -----------------------------------


def test_task_new_is_idempotent(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, idea="I1")
    after_first = tree(repo)
    report = run(repo, idea="I1")
    assert report.exit_code() == 0
    assert "exists" in report.render()
    assert tree(repo) == after_first
    assert len(task_files(repo)) == 1
    assert len(review_log_rows(repo)) == 2


def test_task_new_rerun_finishes_missing_roadmap_step(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, idea="I1")
    (repo / ROADMAP).write_text(ROADMAP_TEXT, encoding="utf-8")  # as if the run stopped before the roadmap step
    report = run(repo, idea="I1")
    assert report.exit_code() == 0
    assert len(task_files(repo)) == 1
    assert "| I1 | First idea | G1 | 10 | 5 | In Progress |  |" in (repo / ROADMAP).read_text(encoding="utf-8")
    assert len(review_log_rows(repo)) == 2


def test_task_new_reuses_an_existing_task_with_a_legacy_id(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / ACTIVE / "007-demo-task.md").write_text("---\nroadmap_idea:\n---\n", encoding="utf-8")
    report = run(repo)
    assert report.exit_code() == 0
    assert [path.name for path in task_files(repo)] == ["007-demo-task.md"]


def test_task_new_rerun_with_another_idea_warns_and_leaves_the_roadmap(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    run(repo, idea="I1")
    after_first = (repo / ROADMAP).read_bytes()
    report = run(repo, idea="I3")
    assert report.exit_code() == 2
    assert (repo / ROADMAP).read_bytes() == after_first


# --- acceptance criterion 5: report, dry-run, exit codes -------------------


def test_task_new_dry_run_writes_nothing(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    before = tree(repo)
    report = run(repo, idea="I1", dry_run=True)
    assert tree(repo) == before
    assert report.exit_code() == 0
    rendered = report.render()
    assert rendered.startswith("[DRY-RUN]")
    assert "fj-001-demo-task" in rendered


def test_task_new_report_is_short(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    for report in (run(repo, idea="I1"), run(repo, idea="I1"), run(repo, name="second", epic="fj-E01", depends_on=["fj-001"])):
        assert len(report.render().splitlines()) <= MAX_REPORT_LINES


def test_report_keeps_problem_lines_when_the_cap_is_reached() -> None:
    report = Report(lines=[f"line {n}" for n in range(30)], dry_run=True)
    report.block("stop")
    report.warn("look")
    lines = report.render().splitlines()
    assert len(lines) == MAX_REPORT_LINES
    assert lines[0].startswith("[DRY-RUN]")
    assert lines[-2:] == ["BLOCKED: stop", "WARN: look"]


def test_report_exit_codes() -> None:
    assert Report().exit_code() == 0
    assert Report(warnings=["w"]).exit_code() == 2
    assert Report(warnings=["w"], blocked=["b"]).exit_code() == 1


# --- CLI -------------------------------------------------------------------


def test_cli_task_new_creates_the_file_and_prints_the_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    code = spine.main(
        ["task", "new", "demo-task", "--title", "Demo", "--goal", "Goal.", "--tags", "area/workflow,type/feature",
         "--idea", "I1", f"--project-root={repo}"]
    )
    assert code == 0
    assert (repo / ACTIVE / next(p.name for p in task_files(repo))).is_file()
    assert "fj-001-demo-task" in capsys.readouterr().out


def test_cli_task_new_without_title_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    code = spine.main(["task", "new", "demo-task", "--goal", "G", "--tags", "type/feature", f"--project-root={repo}"])
    assert code == 1
    assert task_files(repo) == []
    assert "BLOCKED:" in capsys.readouterr().out


def test_cli_task_new_idea_with_epic_exits_1(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    code = spine.main(
        ["task", "new", "x", "--title", "T", "--goal", "G", "--tags", "type/feature", "--idea", "I1",
         "--epic", "fj-E01", f"--project-root={repo}"]
    )
    assert code == 1


def test_cli_task_new_dry_run_flag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    code = spine.main(
        ["task", "new", "x", "--title", "T", "--goal", "G", "--tags", "type/feature", "--dry-run", f"--project-root={repo}"]
    )
    assert code == 0 and task_files(repo) == []
    assert "[DRY-RUN]" in capsys.readouterr().out


def test_cli_task_next_id_still_works(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path)
    (repo / ACTIVE / "fj-004-x.md").write_text("", encoding="utf-8")
    assert spine.main(["task", "next-id", f"--project-root={repo}"]) == 0
    assert capsys.readouterr().out.strip() == "fj-005"
