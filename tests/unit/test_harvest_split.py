"""Tests for the /spine-harvest restructure into Part A (docs) and Part B (git)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HARVEST = REPO_ROOT / "commands" / "spine-harvest.md"
MAX_HARVEST_CHARS = 13_300
PART_A = "Part A"
PART_B = "Part B"
PINNED_ANCHORS = (
    "**Execution record",
    "**Memory Bank Update:**",
    "**4c.",
    "**4c.1 Ledger index and memory budgets",
    "**4d.",
    "7. **Summary:**",
    "git mv",
    "delivery log",
    "learnings.md",
    "memory-tags-policy",
)
PRECONDITIONS = (
    "status: DONE",
    "completed_tasks/",
    "tests",
    "spine_validate.py memory",
    "feature/<descriptive-name>",
)


def _harvest() -> str:
    return HARVEST.read_text(encoding="utf-8")


def _part_b() -> str:
    text = _harvest()
    return text[text.index(PART_B) :].split("7. **Summary:**", 1)[0]


def _step(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def test_harvest_has_part_a_then_part_b_without_renumbering() -> None:
    text = _harvest()
    assert text.index(PART_A) < text.index(PART_B)
    assert text.index(PART_A) < text.index("**Execution record")
    assert text.index(PART_B) < text.index("\n6. **Git Consolidation")
    assert text.index("5. **Delivery summary:**") < text.index(PART_B)
    assert text.index("3.5. **Close") < text.index("**Execution record")
    for anchor in PINNED_ANCHORS:
        assert anchor in text, anchor


def test_part_b_states_preconditions_and_stops_when_one_fails() -> None:
    part_b = _part_b()
    for precondition in PRECONDITIONS:
        assert precondition in part_b, precondition
    assert "stop" in part_b.lower()


def test_part_b_orders_commit_merge_branch_delete() -> None:
    step = _part_b().split("spine.py task ship", 1)[1]
    commit, merge, delete = step.index("commits"), step.index("merges"), step.index("deletes")
    assert commit < merge < delete


@pytest.mark.parametrize("forbidden", ["git push --force", "--no-verify", "git push"])
def test_part_b_forbids(forbidden: str) -> None:
    part_b = _part_b()
    assert forbidden in part_b
    assert re.search(rf"(never|do not|no)[^\n]*{re.escape(forbidden)}", part_b, re.IGNORECASE)


def test_part_b_keeps_the_pre_commit_fix_and_recommit_rule() -> None:
    part_b = _part_b().lower()
    assert "pre-commit" in part_b
    assert "fix the files" in part_b
    assert "run it again" in part_b


def test_part_b_ends_on_a_verified_clean_develop() -> None:
    summary = _harvest().split("7. **Summary:**", 1)[1]
    assert "develop" in summary and "clean" in summary.lower()
    assert "task ship" in summary


def test_harvest_drops_the_redundant_instructions() -> None:
    text = _harvest()
    assert "root cause + prevention + regression test" not in text
    assert "Mirror one-line pointer" not in text
    assert text.count("/spine-roadmap --review") == 1
    step_5 = _step(text, "5. **Delivery summary:**", PART_B)
    assert "final commit" not in step_5.lower()
    step_4e = _step(text, "**4e. MkDocs documentation", "5. **Delivery summary:**")
    assert "mkdocs build -f" not in step_4e
    assert "3.6" in step_4e
    assert text.count("uv run --extra docs mkdocs build") == 1


def test_harvest_stays_within_the_size_ceiling() -> None:
    assert len(_harvest()) <= MAX_HARVEST_CHARS


def test_agents_md_describes_harvest_as_docs_then_merge_into_develop() -> None:
    text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    line = next(row for row in text.splitlines() if row.startswith("- `/spine-harvest`"))
    assert "develop" in line


def test_readme_daily_routine_says_harvest_merges_into_develop() -> None:
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    routine = text.split("## Developer Daily Routine", 1)[1]
    harvest_line = next(row for row in routine.splitlines() if "/spine-harvest" in row)
    assert "develop" in harvest_line


# --- fj-004: Part A calls `spine.py task close` --------------------------------
CLOSE_COMMAND = "python3 .spine/scripts/spine.py task close <plan_file_path>"


def _part_a() -> str:
    text = _harvest()
    return text[text.index(PART_A) : text.index(PART_B)]


def test_spine_harvest_part_a_runs_task_close_after_tests() -> None:
    part_a = _part_a()
    assert part_a.count(CLOSE_COMMAND) == 1
    assert part_a.index("3. **Final Verification:**") < part_a.index("3.5. **Close") < part_a.index("3.6.")
    step = _step(part_a, "3.5. **Close", "3.6.")
    assert "`0`: continue" in step
    assert "`1` (blocked)" in step and "`BLOCKED:`" in step and "**STOP**" in step
    assert "`2` (warn)" in step and "`WARN:`" in step
    assert "Run it once" in step
    assert "spine.py task close" not in part_a.replace(CLOSE_COMMAND, "").replace("`task close`", "")


def test_spine_harvest_drops_close_step_prose() -> None:
    part_a = _part_a()
    for gone in (
        "Preflight (mandatory)",
        "spine.py preflight",
        "GitFlow Compliance Check",
        "Active Task Closure",
        "Roadmap completion date",
        "roadmap dates",
        "python3 .spine/scripts/spine.py memory index",
        "Do **not** write `Completed on`",
        "YYYY-MM-DD-NNN-task-slug",
    ):
        assert gone not in part_a, gone
    assert "Do not run `spine.py memory index`" in part_a


def test_spine_harvest_model_fills_markers_and_routes_notes() -> None:
    part_a = _part_a()
    assert part_a.count("[Fill in") >= 1
    step_4a = _step(part_a, "**4a.", "**4b.")
    assert "summary:" in step_4a and "at most 160" in step_4a and "at most 120" in step_4a
    assert "Current state" in step_4a and "next_step" in step_4a and "next_command" in step_4a
    assert "**Delivery summary:**" in part_a and "## Delivery summary" in part_a
    assert "→ LEARN-" in part_a and "→ no promotion" in part_a
    assert "learnings" in part_a and "decisions" in part_a and "domain-glossary" in part_a
    assert "Never edit ICE, Confidence, Impact or Goals" in part_a
    assert "now in `completed_tasks/`" in part_a


def test_spine_harvest_stops_and_suggests_update_without_the_script() -> None:
    step = _step(_part_a(), "3.5. **Close", "3.6.")
    assert "Script missing (older `.spine`)" in step  # shared sentence, fj-006
    assert "python3 .spine/scripts/spine.py update" in step
    assert "**stop**" in step.split("Script missing", 1)[1]


# --- fj-005: Part B calls `spine.py task ship` ---------------------------------
SHIP_COMMAND = 'python3 .spine/scripts/spine.py task ship <plan_file_path> -m "<type>: <subject>"'


def test_spine_harvest_part_b_runs_task_ship() -> None:
    part_b = _part_b()
    assert part_b.count(SHIP_COMMAND) == 1
    assert "Part A is complete" in part_b and "stop" in part_b.lower().split("part a is complete", 1)[1]
    assert "Conventional Commits" in part_b
    step = part_b.split(SHIP_COMMAND, 1)[1]
    assert "`0`: continue" in step
    assert "`1` (blocked)" in step and "`BLOCKED:`" in step and "**STOP**" in step
    assert "go-ahead" in step and "run it again" in step
    assert "`2` (warn)" in step and "`WARN:`" in step and "step 7" in step


def test_spine_harvest_part_b_drops_commit_merge_cleanup_prose() -> None:
    part_b = _part_b()
    for gone in (
        "git checkout develop",
        "git merge <branch>",
        "git branch -d",
        "git branch --show-current",
        "git status --short",
        "Preconditions:",
        "one semantic commit",
    ):
        assert gone not in part_b, gone


def test_spine_harvest_part_b_stops_and_suggests_update_without_the_script() -> None:
    part_b = _part_b()
    assert "Script missing (older `.spine`)" in part_b  # shared sentence, fj-006
    assert "python3 .spine/scripts/spine.py update" in part_b
    assert "**stop**" in part_b.split("Script missing", 1)[1]
