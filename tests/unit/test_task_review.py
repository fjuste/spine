"""Tests for spine_cli.task_review: the shared Completion Gate and ``task review``."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from spine_cli.memory import read_frontmatter  # noqa: E402
from spine_cli.task_review import completion_gate, review_task  # noqa: E402

TODAY = "2026-12-05"
TASK_REL = "docs/memory/active_tasks/fj-003-demo.md"
TEMPLATE_PATH = REPO_ROOT / "templates/docs/memory/active_tasks/_task-template.md"

TASK_TEXT = """---
task_id: fj-003
title: Demo
goal: Demo goal
status: {status}
tags:
  - type/feature
branch: feature/fj-003-demo
base: develop
created_at: 2026-12-01
updated_at: 2026-12-01
---

# fj-003-demo

## Objective

Demo.

## Acceptance Criteria

- [ ] Demo

## Execution notes

{notes}

## Execution evidence

{evidence}
"""

GOOD_NOTES = "- 2026-12-05 — decision — picked A"
GOOD_EVIDENCE = "**Tests executed:**\n\n- `pytest tests/`\n\n**Test results:**\n\n- 12 passed"


def task_text(status: str = "IN_PROGRESS", notes: str = GOOD_NOTES, evidence: str = GOOD_EVIDENCE) -> str:
    """Render a task file with the given execution sections."""
    return TASK_TEXT.format(status=status, notes=notes, evidence=evidence)


def write_task(root: Path, text: str) -> Path:
    """Write the task file under ``docs/memory/active_tasks/``."""
    path = root / TASK_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def review(root: Path, *, dry_run: bool = False):
    """Run ``review_task`` on the fixture task."""
    return review_task(root, TASK_REL, today=TODAY, dry_run=dry_run)


def test_completion_gate_names_missing_notes_and_evidence():
    missing = completion_gate(task_text(notes="", evidence=""))
    joined = "\n".join(missing)
    assert "Execution notes" in joined
    assert "Tests executed" in joined
    assert "Test results" in joined
    assert len(missing) == 3


def test_completion_gate_names_a_missing_section():
    text = task_text().split("## Execution notes")[0]
    joined = "\n".join(completion_gate(text))
    assert "Execution notes" in joined and "Execution evidence" in joined


def test_completion_gate_ignores_template_placeholders():
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    missing = "\n".join(completion_gate(template))
    assert "Execution notes" in missing
    assert "Tests executed" in missing
    assert "Test results" in missing
    placeholders = task_text(
        notes="- YYYY-MM-DD — <type> — <what happened>",
        evidence="**Tests executed:**\n\n- `[command]`\n\n**Test results:**\n\n- [passed/failed counts]",
    )
    assert len(completion_gate(placeholders)) == 3


def test_completion_gate_accepts_no_deviations_line():
    text = task_text(notes="No deviations from plan.")
    assert completion_gate(text) == []


def test_completion_gate_accepts_a_real_dated_entry_and_inline_evidence():
    text = task_text(
        notes="- 2026-12-05 — incident — x",
        evidence="**Tests executed:** `pytest tests/`\n\n**Test results:** 5 passed",
    )
    assert completion_gate(text) == []


def test_completion_gate_reports_each_evidence_label_separately():
    only_command = task_text(evidence="**Tests executed:**\n\n- `pytest`\n\n**Test results:**\n")
    missing = completion_gate(only_command)
    assert len(missing) == 1
    assert "Test results" in missing[0]


def test_task_review_sets_review_and_updated_at(tmp_path):
    path = write_task(tmp_path, task_text())
    report = review(tmp_path)
    assert report.exit_code() == 0, report.render()
    fields = read_frontmatter(path.read_text(encoding="utf-8"))
    assert fields["status"] == "REVIEW"
    assert fields["updated_at"] == TODAY
    assert path.read_text(encoding="utf-8") == task_text().replace("status: IN_PROGRESS", "status: REVIEW").replace(
        "updated_at: 2026-12-01", f"updated_at: {TODAY}"
    )


def test_task_review_blocks_until_gate_passes(tmp_path):
    original = task_text(notes="", evidence="**Tests executed:**\n\n- `pytest`\n")
    path = write_task(tmp_path, original)
    report = review(tmp_path)
    assert report.exit_code() == 1
    out = report.render()
    assert "Execution notes" in out
    assert "Test results" in out
    assert path.read_text(encoding="utf-8") == original


def test_task_review_is_idempotent_on_review_task(tmp_path):
    text = task_text(status="REVIEW", notes="", evidence="")
    path = write_task(tmp_path, text)
    report = review(tmp_path)
    assert report.exit_code() == 0
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("status", ["PLANNING", "DONE"])
def test_task_review_blocks_planning_or_done_task(tmp_path, status):
    text = task_text(status=status)
    path = write_task(tmp_path, text)
    report = review(tmp_path)
    assert report.exit_code() == 1
    assert status in report.render()
    assert path.read_text(encoding="utf-8") == text


def test_task_review_blocks_an_invalid_task_file(tmp_path):
    path = write_task(tmp_path, "---\ntask_id: fj-003\n---\n")
    report = review(tmp_path)
    assert report.exit_code() == 1
    assert path.read_text(encoding="utf-8") == "---\ntask_id: fj-003\n---\n"


def test_task_review_dry_run_writes_nothing(tmp_path):
    path = write_task(tmp_path, task_text())
    report = review(tmp_path, dry_run=True)
    assert report.exit_code() == 0
    assert report.render().startswith("[DRY-RUN]")
    assert path.read_text(encoding="utf-8") == task_text()
