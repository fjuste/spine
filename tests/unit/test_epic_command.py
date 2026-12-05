"""Contract assertions for the /spine-epic command and the /spine-plan stub refinement."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("scripts")))
from spine_cli.workflow_skills import command_model_tier, workflow_names  # noqa: E402

EPIC_COMMAND = Path("commands/spine-epic.md")
PLAN_COMMAND = Path("commands/spine-plan.md")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_epic_command_is_a_deep_tier_command_generated_for_every_target() -> None:
    assert EPIC_COMMAND.is_file()
    assert "spine-epic" in workflow_names(Path("."))
    assert command_model_tier(EPIC_COMMAND) == "deep"


def test_epic_command_runs_preflight_first() -> None:
    text = _read(EPIC_COMMAND)
    step_zero = text.index("0. **Preflight")
    assert "spine.py preflight" in text[step_zero:]
    assert step_zero < text.index("@grill-me")


def test_epic_command_allocates_the_epic_id_with_the_cli() -> None:
    text = _read(EPIC_COMMAND)
    assert "spine.py epic next-id" in text
    assert "task next-id" not in text  # `task new` allocates each stub's ID


def test_epic_command_creates_stubs_with_task_new() -> None:
    text = _read(EPIC_COMMAND)
    assert "spine.py task new" in text
    for flag in ("--epic <epic_id>", "--depends-on", "--title", "--goal", "--tags"):
        assert flag in text, flag
    assert "--idea" not in text  # an epic carries its own idea; the gate updates the Idea Bank
    # one call per stub, each finished before the next, so IDs never collide
    assert "one call per stub" in text.lower()


def test_epic_command_stops_and_suggests_update_when_task_new_is_missing() -> None:
    text = _read(EPIC_COMMAND)
    step = text[text.index("spine.py task new") :]
    assert "python3 .spine/scripts/spine.py update" in step


def test_epic_command_writes_linked_stubs() -> None:
    text = _read(EPIC_COMMAND)
    for needle in ("--epic <epic_id>", "--depends-on", "roadmap_idea", "PLANNING", "_epic-template.md"):
        assert needle in text, needle
    assert "dependency order" in text.lower()


def test_epic_command_validates_every_stub_and_the_graph() -> None:
    text = _read(EPIC_COMMAND)
    assert "spine_validate.py task" in text
    assert "spine_validate.py epic" in text
    assert "spine.py epic status" in text


def test_epic_command_has_one_approval_gate_and_then_updates_roadmap_and_next_step() -> None:
    text = _read(EPIC_COMMAND)
    gate = text.index("Approval gate")
    after_gate = text[gate:]
    assert "In Progress" in after_gate
    assert "next_step" in after_gate and "/spine-plan" in after_gate
    assert "Review Log" in after_gate
    assert text.count("Approval gate") == 1


def test_epic_command_stays_out_of_scope() -> None:
    text = _read(EPIC_COMMAND).lower()
    assert "stub" in text
    assert "never create a branch" in text or "do not create a branch" in text
    assert "/spine-plan" in text


def test_plan_command_refines_an_existing_stub_in_place() -> None:
    text = _read(PLAN_COMMAND)
    assert "stub" in text.lower()
    assert "same `task_id`" in text
    for key in ("`epic`", "`depends_on`", "`roadmap_idea`"):
        assert key in text, key
    assert "spine.py epic status" in text


def test_plan_command_warns_when_a_stub_depends_on_unfinished_tasks() -> None:
    text = _read(PLAN_COMMAND)
    assert "blocked" in text.lower()
    assert "not `DONE`" in text or "not DONE" in text
