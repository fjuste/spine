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
    assert text.index("5.1.") < text.index(PART_B)
    for anchor in PINNED_ANCHORS:
        assert anchor in text, anchor


def test_part_b_states_preconditions_and_stops_when_one_fails() -> None:
    part_b = _part_b()
    for precondition in PRECONDITIONS:
        assert precondition in part_b, precondition
    assert "stop" in part_b.lower()


def test_part_b_orders_commit_merge_branch_delete() -> None:
    part_b = _part_b()
    commit = part_b.index("commit")
    merge = part_b.index("git merge")
    delete = part_b.index("git branch -d")
    assert commit < merge < delete


@pytest.mark.parametrize("forbidden", ["git push --force", "--no-verify", "git push"])
def test_part_b_forbids(forbidden: str) -> None:
    part_b = _part_b()
    assert forbidden in part_b
    assert re.search(rf"(never|do not|no)[^\n]*{re.escape(forbidden)}", part_b, re.IGNORECASE)


def test_part_b_keeps_the_pre_commit_fix_and_recommit_rule() -> None:
    part_b = _part_b().lower()
    assert "pre-commit" in part_b
    assert "git add" in part_b


def test_part_b_ends_on_a_verified_clean_develop() -> None:
    part_b = _part_b()
    assert "git branch --show-current" in part_b
    assert "git status --short" in part_b
    assert "next cycle" in part_b.lower()
    summary = _harvest().split("7. **Summary:**", 1)[1]
    assert "develop" in summary and "clean" in summary.lower()


def test_harvest_drops_the_redundant_instructions() -> None:
    text = _harvest()
    assert "root cause + prevention + regression test" not in text
    assert "Mirror one-line pointer" not in text
    assert text.count("/spine-roadmap --review") == 1
    step_5 = _step(text, "5. **Active Task Closure:**", "5.1.")
    assert "final commit" not in step_5.lower()
    step_4e = _step(text, "**4e. MkDocs documentation", "5. **Active Task Closure:**")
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
    routine = text.split("## Solo Developer Daily Routine", 1)[1]
    harvest_line = next(row for row in routine.splitlines() if "/spine-harvest" in row)
    assert "develop" in harvest_line
