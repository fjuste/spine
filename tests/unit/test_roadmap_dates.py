"""Tests for roadmap completion dates (spine_cli.roadmap_dates, spine.py roadmap dates)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
import spine_validate  # noqa: E402
from spine_cli import roadmap_dates  # noqa: E402

MILESTONES_HEADING = "## Completed milestones"


def _write(root: Path, relative: str, text: str) -> None:
    path = root / "docs" / "memory" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _task(root: Path, folder: str, number: int, idea: str, completed_at: str = "") -> None:
    status = "DONE" if folder == "completed_tasks" else "IN_PROGRESS"
    _write(
        root,
        f"{folder}/{number:03d}-task.md",
        f"---\ntask_id: {number:03d}\ntitle: Task {number}\nstatus: {status}\n"
        f"roadmap_idea: {idea}\ncompleted_at: {completed_at}\n---\n",
    )


def _roadmap(
    ideas: list[str],
    goals: str = "",
    review: str = "",
    *,
    with_column: bool = True,
    milestones: str | None = None,
) -> str:
    """Build a roadmap.md. ``ideas`` are ``ID | Idea | Goal | Status | Date`` rows."""
    header = "| ID | Idea | Goal | ICE | Confidence | Status |"
    separator = "|----|------|------|-----|------------|--------|"
    if with_column:
        header += " Completed on |"
        separator += "--------------|"
    rows = []
    for idea in ideas:
        ident, title, goal, status, *rest = [cell.strip() for cell in idea.split("|")]
        row = f"| {ident} | {title} | {goal} | 100 | 7 | {status} |"
        if with_column:
            row += f" {rest[0] if rest else ''} |"
        rows.append(row)
    top = f"# Roadmap\n\n{milestones}\n" if milestones is not None else "# Roadmap\n\n"
    return (
        f"---\nlast_updated: 2026-11-01\n---\n\n{top}## Goals\n\n{goals}\n"
        f"## Idea Bank\n\n{header}\n{separator}\n" + "\n".join(rows) + "\n\n"
        f"## Review Log\n\n| Date | Goal/ID | Change |\n|------|---------|--------|\n{review}"
    )


def _roadmap_file(root: Path) -> str:
    return (root / "docs" / "memory" / "ledger" / "roadmap.md").read_text(encoding="utf-8")


def _milestone_rows(text: str) -> list[list[str]]:
    section = text.split(MILESTONES_HEADING, 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.split("\n") if line.startswith("| ")][1:]  # drop the header row
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


def _idea_cells(text: str, ident: str) -> list[str]:
    for line in text.split("\n"):
        if line.startswith(f"| {ident} "):
            return [cell.strip() for cell in line.strip().strip("|").split("|")]
    raise AssertionError(f"no Idea Bank row for {ident}")


# =============================================================================
# Task 1: derive the date and the milestones table
# =============================================================================


def test_last_task_sets_idea_date_and_milestone_row(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I3 | Memory digest | G1 | Done"], milestones=MILESTONES_HEADING + "\n"))
    _task(tmp_path, "completed_tasks", 18, "I3", "2026-11-10")
    _task(tmp_path, "completed_tasks", 19, "I3", "2026-11-12")

    result = roadmap_dates.sync(tmp_path, apply=True)

    text = _roadmap_file(tmp_path)
    assert _idea_cells(text, "I3")[-1] == "2026-11-12"
    assert _milestone_rows(text) == [["2026-11-12", "Idea", "I3", "Memory digest", "018, 019"]]
    assert result.filled == ["I3 → 2026-11-12"]
    assert result.ambiguous == []


def test_intermediate_task_leaves_idea_without_date(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "ledger/roadmap.md",
        _roadmap(["I4 | Budgets | G1 | In Progress", "I5 | Hook | G2 | Done"], milestones=MILESTONES_HEADING + "\n"),
    )
    _task(tmp_path, "completed_tasks", 20, "I4", "2026-11-14")
    _task(tmp_path, "active_tasks", 21, "I4")
    _task(tmp_path, "completed_tasks", 22, "I5", "2026-11-15")

    roadmap_dates.sync(tmp_path, apply=True)

    text = _roadmap_file(tmp_path)
    assert _idea_cells(text, "I4")[-1] == ""
    assert [row[2] for row in _milestone_rows(text)] == ["I5"]


def test_done_idea_with_an_open_linked_task_gets_no_date(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I4 | Budgets | G1 | Done"], milestones=MILESTONES_HEADING + "\n"))
    _task(tmp_path, "completed_tasks", 20, "I4", "2026-11-14")
    _task(tmp_path, "active_tasks", 21, "I4")

    result = roadmap_dates.sync(tmp_path, apply=True)

    assert _idea_cells(_roadmap_file(tmp_path), "I4")[-1] == ""
    assert [item.split(":")[0] for item in result.ambiguous] == ["I4"]


# =============================================================================
# Task 1: ordering, equality with the Idea Bank, idempotence
# =============================================================================


def test_milestones_sorted_descending_and_match_idea_bank(tmp_path: Path) -> None:
    ideas = [
        "I1 | Old | G1 | Done | 2026-11-01",
        "I2 | Newest | G1 | Done | 2026-11-20",
        "I3 | Middle B | G1 | Done | 2026-11-10",
        "I4 | Middle A | G1 | Done | 2026-11-10",
        "I5 | Open | G1 | In Progress",
    ]
    _write(tmp_path, "ledger/roadmap.md", _roadmap(ideas, milestones=MILESTONES_HEADING + "\n"))

    roadmap_dates.sync(tmp_path, apply=True)

    rows = _milestone_rows(_roadmap_file(tmp_path))
    assert [(row[0], row[2]) for row in rows] == [
        ("2026-11-20", "I2"),
        ("2026-11-10", "I3"),
        ("2026-11-10", "I4"),
        ("2026-11-01", "I1"),
    ]


def test_milestones_section_sits_above_goals(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I1 | One | G1 | Done | 2026-11-01"], milestones=MILESTONES_HEADING + "\n"))

    roadmap_dates.sync(tmp_path, apply=True)

    text = _roadmap_file(tmp_path)
    assert text.index(MILESTONES_HEADING) < text.index("## Goals")


def test_apply_is_idempotent(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I3 | Digest | G1 | Done"], milestones=MILESTONES_HEADING + "\n"))
    _task(tmp_path, "completed_tasks", 18, "I3", "2026-11-10")

    roadmap_dates.sync(tmp_path, apply=True)
    first = _roadmap_file(tmp_path)
    again = roadmap_dates.sync(tmp_path, apply=True)

    assert _roadmap_file(tmp_path) == first
    assert again.filled == []


# =============================================================================
# Task 2: goals, Review Log fallback, ambiguities, dry run, CLI
# =============================================================================

GOALS_WITHOUT_DATE = """### G1: Lean context

- **Outcome:** Small context.
- **Status:** Achieved

### G2: Automation

- **Outcome:** Scripts.
- **Status:** Active
"""


def test_achieved_goal_without_date_is_backfilled_from_single_review_row(tmp_path: Path) -> None:
    review = "| 2026-11-17 | G1 | Promoted to Achieved: Core SYNC under 8,000 chars |\n"
    _write(tmp_path, "ledger/roadmap.md", _roadmap([], GOALS_WITHOUT_DATE, review, milestones=MILESTONES_HEADING + "\n"))

    result = roadmap_dates.sync(tmp_path, apply=True)

    text = _roadmap_file(tmp_path)
    assert "- **Status:** Achieved\n- **Completed on:** 2026-11-17\n" in text
    assert "Completed on:** " not in text.split("### G2")[1]
    assert _milestone_rows(text) == [["2026-11-17", "Goal", "G1", "Lean context", "—"]]
    assert result.filled == ["G1 → 2026-11-17"]


def test_achieved_goal_with_several_review_rows_is_ambiguous(tmp_path: Path) -> None:
    review = (
        "| 2026-11-10 | G1 | Achieved (metric met on one project) |\n"
        "| 2026-11-17 | G1 | Achieved again after re-measuring |\n"
    )
    _write(tmp_path, "ledger/roadmap.md", _roadmap([], GOALS_WITHOUT_DATE, review, milestones=MILESTONES_HEADING + "\n"))

    result = roadmap_dates.sync(tmp_path, apply=True)

    assert "Completed on:**" not in _roadmap_file(tmp_path)
    assert [item.split(":")[0] for item in result.ambiguous] == ["G1"]


def test_goal_status_with_suffix_counts_as_achieved(tmp_path: Path) -> None:
    goals = "### G1: Lean\n\n- **Status:** Achieved (all projects)\n- **Completed on:** 2026-11-17\n"
    _write(tmp_path, "ledger/roadmap.md", _roadmap([], goals, milestones=MILESTONES_HEADING + "\n"))

    roadmap_dates.sync(tmp_path, apply=True)

    assert [row[2] for row in _milestone_rows(_roadmap_file(tmp_path))] == ["G1"]


def test_done_idea_without_linked_tasks_uses_single_review_harvest_row(tmp_path: Path) -> None:
    review = "| 2026-11-12 | I3 | Harvested task 018-memory-digest → Done |\n"
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I3 | Digest | G1 | Done"], "", review, milestones=MILESTONES_HEADING + "\n"))

    result = roadmap_dates.sync(tmp_path, apply=True)

    assert _idea_cells(_roadmap_file(tmp_path), "I3")[-1] == "2026-11-12"
    assert result.filled == ["I3 → 2026-11-12"]


def test_review_row_conflicting_with_task_date_is_ambiguous(tmp_path: Path) -> None:
    review = "| 2026-11-13 | I3 | Harvested task 018-memory-digest → Done |\n"
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I3 | Digest | G1 | Done"], "", review, milestones=MILESTONES_HEADING + "\n"))
    _task(tmp_path, "completed_tasks", 18, "I3", "2026-11-12")

    result = roadmap_dates.sync(tmp_path, apply=True)

    assert _idea_cells(_roadmap_file(tmp_path), "I3")[-1] == ""
    assert [item.split(":")[0] for item in result.ambiguous] == ["I3"]


def _legacy_roadmap() -> str:
    review = "| 2026-11-17 | G1 | Promoted to Achieved |\n"
    return _roadmap(
        ["I1 | Clear | G1 | Done", "I2 | Orphan | G1 | Done", "I3 | Still going | G1 | In Progress"],
        GOALS_WITHOUT_DATE,
        review,
        with_column=False,
    )


def test_backfill_fills_unambiguous_and_lists_ambiguous(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _legacy_roadmap())
    _task(tmp_path, "completed_tasks", 1, "I1", "2026-11-05")

    result = roadmap_dates.sync(tmp_path, apply=True)

    text = _roadmap_file(tmp_path)
    assert "| Status | Completed on |" in text.replace("  ", " ")
    assert _idea_cells(text, "I1")[-1] == "2026-11-05"
    assert _idea_cells(text, "I2")[-1] == ""
    assert _idea_cells(text, "I3")[-1] == ""
    assert sorted(result.filled) == ["G1 → 2026-11-17", "I1 → 2026-11-05"]
    assert [item.split(":")[0] for item in result.ambiguous] == ["I2"]
    assert [row[2] for row in _milestone_rows(text)] == ["G1", "I1"]


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    _write(tmp_path, "ledger/roadmap.md", _legacy_roadmap())
    _task(tmp_path, "completed_tasks", 1, "I1", "2026-11-05")
    before = _roadmap_file(tmp_path)

    result = roadmap_dates.sync(tmp_path, apply=False)

    assert _roadmap_file(tmp_path) == before
    assert result.filled and result.text != before


def test_cli_dry_run_reports_and_apply_writes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _legacy_roadmap())
    _task(tmp_path, "completed_tasks", 1, "I1", "2026-11-05")
    before = _roadmap_file(tmp_path)

    assert spine.main(["roadmap", "dates", f"--project-root={tmp_path}"]) == 0
    dry = capsys.readouterr().out
    assert "[DRY-RUN]" in dry and "I1 → 2026-11-05" in dry and "I2:" in dry
    assert _roadmap_file(tmp_path) == before

    assert spine.main(["roadmap", "dates", "--apply", f"--project-root={tmp_path}"]) == 0
    assert _idea_cells(_roadmap_file(tmp_path), "I1")[-1] == "2026-11-05"


def test_cli_fails_without_a_roadmap(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "docs" / "memory").mkdir(parents=True)

    assert spine.main(["roadmap", "dates", f"--project-root={tmp_path}"]) == 1
    assert "roadmap.md" in capsys.readouterr().err


# =============================================================================
# Task 3: validator rule and transition mode
# =============================================================================

MIGRATED = MILESTONES_HEADING + "\n"


def _validate(root: Path, capsys: pytest.CaptureFixture[str]) -> tuple[spine_validate.Report, str]:
    capsys.readouterr()
    report = spine_validate.validate_memory(root)
    return report, capsys.readouterr().err


def test_validator_fails_on_done_idea_without_date(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I3 | Digest | G1 | Done"], milestones=MIGRATED))

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 1
    assert "ERROR: I3" in err and "Completed on" in err


def test_validator_fails_on_achieved_goal_without_date(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap([], GOALS_WITHOUT_DATE, milestones=MIGRATED))

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 1
    assert "ERROR: G1" in err


def test_validator_fails_on_non_iso_date(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ideas = ["I1 | One | G1 | Done | 12/11/2026", "I2 | Two | G1 | Done | 2026-13-45"]
    _write(tmp_path, "ledger/roadmap.md", _roadmap(ideas, milestones=MIGRATED))

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 2
    assert "ISO" in err


def test_validator_passes_after_backfill(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    review = "| 2026-11-17 | G1 | Promoted to Achieved |\n"
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I1 | One | G1 | Done"], GOALS_WITHOUT_DATE, review, milestones=MIGRATED))
    _task(tmp_path, "completed_tasks", 1, "I1", "2026-11-05")
    assert _validate(tmp_path, capsys)[0].errors == 2

    roadmap_dates.sync(tmp_path, apply=True)
    report, err = _validate(tmp_path, capsys)

    assert report.errors == 0
    assert "roadmap" not in err


def test_validator_warns_when_idea_date_differs_from_tasks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I1 | One | G1 | Done | 2026-11-01"], milestones=MIGRATED))
    _task(tmp_path, "completed_tasks", 1, "I1", "2026-11-05")
    roadmap_dates.sync(tmp_path, apply=True)

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 0
    assert "WARNING: I1" in err and "2026-11-05" in err


def test_validator_warns_when_milestones_drift_from_the_idea_bank(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _roadmap(["I1 | One | G1 | Done | 2026-11-01"], milestones=MIGRATED))
    roadmap_dates.sync(tmp_path, apply=True)
    path = tmp_path / "docs" / "memory" / "ledger" / "roadmap.md"
    path.write_text(path.read_text(encoding="utf-8").replace("| 2026-11-01 | Idea | I1 | One | — |\n", ""), encoding="utf-8")

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 0
    assert "WARNING" in err and "Completed milestones" in err


def test_legacy_roadmap_still_validates_with_warning(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "ledger/roadmap.md", _legacy_roadmap())

    report, err = _validate(tmp_path, capsys)

    assert report.errors == 0
    roadmap_warnings = [line for line in err.split("\n") if "roadmap dates --apply" in line]
    assert len(roadmap_warnings) == 1
    assert spine_validate.run_memory(spine_validate.build_parser().parse_args(["memory", f"--project-root={tmp_path}"])) == 0


# =============================================================================
# Task 4: template, commands and docs
# =============================================================================

TEMPLATE_ROADMAP = REPO_ROOT / "templates" / "docs" / "memory" / "ledger" / "roadmap.md"
HARVEST_COMMAND = REPO_ROOT / "commands" / "spine-harvest.md"
ROADMAP_COMMAND = REPO_ROOT / "commands" / "spine-roadmap.md"
SYNC_COMMAND = "roadmap dates --apply"


def test_template_roadmap_has_completion_columns(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = TEMPLATE_ROADMAP.read_text(encoding="utf-8")

    header = next(line for line in text.split("\n") if line.startswith("| ID"))
    assert header.rstrip().endswith("| Status    | Completed on |")
    assert "- **Completed on:**" in text
    assert text.index(MILESTONES_HEADING) < text.index("## Goals")
    _write(tmp_path, "ledger/roadmap.md", text)
    report, err = _validate(tmp_path, capsys)
    assert report.errors == 0
    assert "roadmap" not in err


def test_harvest_runs_the_roadmap_dates_script_after_the_task_is_completed() -> None:
    text = HARVEST_COMMAND.read_text(encoding="utf-8")

    assert SYNC_COMMAND in text
    assert text.index("5. **Active Task Closure") < text.index(SYNC_COMMAND)
    assert "still `In Progress`" in text and "no date" in text.lower()


def test_review_command_requires_goal_completion_date() -> None:
    text = ROADMAP_COMMAND.read_text(encoding="utf-8")

    assert "- **Completed on:** YYYY-MM-DD" in text
    assert SYNC_COMMAND in text


def test_docs_describe_completion_dates() -> None:
    for name in ("README.md", "AGENTS.md", "rules/02-memory-bank.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "roadmap dates" in text, name
        assert "Completed milestones" in text, name
