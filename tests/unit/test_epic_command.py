"""Contract assertions for the /spine-epic command (plans every task of the epic) and /spine-plan."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("scripts")))
from spine_cli.workflow_skills import command_model_tier, workflow_names  # noqa: E402

EPIC_COMMAND = Path("commands/spine-epic.md")
PLAN_COMMAND = Path("commands/spine-plan.md")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _step(text: str, number: int) -> str:
    """Return the text of numbered step ``number`` (up to the next numbered step)."""
    start = text.index(f"\n{number}. **")
    following = text.find(f"\n{number + 1}. **", start)
    return text[start : following if following != -1 else len(text)]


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
    assert "one call per task" in text.lower()


def test_epic_command_stops_and_suggests_update_when_task_new_is_missing() -> None:
    text = _read(EPIC_COMMAND)
    step = text[text.index("spine.py task new") :]
    assert "python3 .spine/scripts/spine.py update" in step


def test_epic_command_writes_linked_stubs() -> None:
    text = _read(EPIC_COMMAND)
    for needle in ("--epic <epic_id>", "--depends-on", "roadmap_idea", "PLANNING", "_epic-template.md"):
        assert needle in text, needle
    assert "dependency order" in text.lower()


def test_epic_command_runs_the_plan_procedure_per_task() -> None:
    step = _step(_read(EPIC_COMMAND), 5)
    assert "spine.py task new" in step
    assert "/spine-plan" in step and "procedure" in step.lower()
    lowered = step.lower()
    for element in ("@grill-me", "@writing-plans", "execution skill", "test strategy", "scope check", "spine_validate.py task"):
        assert element in lowered, element
    # the epic owns what the single-task procedure would repeat
    for skipped in ("preflight", "Idea Bank", "approval gate"):
        assert skipped in step.split("skips", 1)[1], skipped
    # the verb creates the file before the procedure fills it
    assert step.index("spine.py task new") < step.index("@writing-plans")


def test_epic_command_has_no_stub_note() -> None:
    text = _read(EPIC_COMMAND)
    assert "Stub written by" not in text
    assert "stub for `/spine-plan`" not in text
    assert "`/spine-plan` then refines" not in text
    assert "Write stubs only" not in text
    assert "Leave `## Implementation Plan` out" not in text


def test_epic_command_finishes_each_task_before_the_next() -> None:
    step = _step(_read(EPIC_COMMAND), 5).lower()
    assert "dependency order" in step
    assert "finish" in step and "before the next" in step
    assert "later plans" in step  # a task can name the inputs and outputs of the earlier ones


def test_epic_command_allows_discovery_per_task_and_one_gate() -> None:
    text = _read(EPIC_COMMAND)
    step = _step(text, 5)
    assert "@grill-me" in step
    for opt_out in ("skip discovery", "no grill", "direct plan"):
        assert opt_out in step, opt_out
    assert "every task" in step
    assert text.count("Approval gate") == 1
    assert "per-task approval" in step.lower() or "no approval gate per task" in step.lower()


def test_epic_command_writes_each_plan_in_a_fresh_subagent() -> None:
    step = _step(_read(EPIC_COMMAND), 5)
    lowered = step.lower()
    assert "fresh subagent" in lowered
    writing = step[step.index("@writing-plans") - 400 :]
    assert "subagent" in writing.lower()
    # the brief hands paths, not conversation: the subagent reads the earlier plans from disk
    for needle in ("epic file", "task file", "earlier task", "from disk"):
        assert needle in lowered, needle
    assert "10 lines" in step
    assert "never asks the pilot" in lowered
    assert "wait" in lowered and "before the next task" in lowered


def test_epic_command_keeps_discovery_in_the_main_session() -> None:
    step = _step(_read(EPIC_COMMAND), 5)
    discovery = step.index("@grill-me")
    subagent = step.lower().index("fresh subagent")
    assert "main session" in step[: subagent + 1].lower()
    assert discovery < step.index("@writing-plans")
    assert "## Discovery notes" in step  # the answers reach the subagent through the task file
    failure = step[step.lower().index("scope check") :].lower()
    assert "main session" in failure


def test_epic_command_has_inline_planning_fallback() -> None:
    step = _step(_read(EPIC_COMMAND), 5).lower()
    assert "without subagents" in step
    assert "inline" in step


def test_epic_command_scope_failure_returns_to_decomposition() -> None:
    step = _step(_read(EPIC_COMMAND), 5)
    failure = step[step.lower().index("scope check") :]
    assert "7 acceptance criteria" in failure
    assert "step 4" in failure and "decompos" in failure.lower()
    assert "pilot" in failure.lower()


def test_epic_command_validates_every_task_and_the_graph() -> None:
    text = _read(EPIC_COMMAND)
    step = _step(text, 6)
    assert "spine_validate.py task" in step
    assert "spine_validate.py epic" in step
    assert "spine.py epic status" in step
    assert "Unplanned (0)" in step


def test_epic_gate_lists_tasks_waves_and_next_step() -> None:
    text = _read(EPIC_COMMAND)
    gate = _step(text, 7)
    for element in ("depends_on", "criteria", "waves", "ready"):
        assert element in gate.lower(), element
    after = gate[gate.index("Approved") :]
    assert "In Progress" in after and "Review Log" in after
    assert "next_step" in after and "next_command" in after
    assert "/spine-plan @" not in after  # every task is planned: the next step is execution


def test_epic_gate_points_next_step_at_epic_execute() -> None:
    after = _step(_read(EPIC_COMMAND), 7)
    after = after[after.index("Approved") :]
    assert "/spine-execute @docs/memory/epics/<epic_id>-<name>.md" in after
    assert "first ready id" not in after  # the epic runs whole; no first-task command
    assert "next_alternatives" in after


def test_epic_command_accepts_epic_id_and_plans_only_unplanned_tasks() -> None:
    step = _step(_read(EPIC_COMMAND), 1)
    assert "<prefix>-E<NN>" in step or "epic ID" in step
    assert "spine.py epic status" in step
    assert "Unplanned" in step
    assert "dependency order" in step.lower()
    assert "untouched" in step
    assert "not found" in step.lower() or "unknown epic" in step.lower()
    assert "stop" not in step.split("already carries", 1)[1].split("\n")[0].lower()  # no longer stops at "epic exists"


def test_epic_command_with_nothing_unplanned_points_at_execute() -> None:
    step = _step(_read(EPIC_COMMAND), 1)
    assert "nothing is unplanned" in step.lower()
    assert "/spine-execute" in step


def test_epic_command_stays_out_of_scope() -> None:
    text = _read(EPIC_COMMAND).lower()
    assert "never create a branch" in text or "do not create a branch" in text
    assert "never commit" in text
    assert "orchestrat" in text  # execution of the epic belongs to /spine-execute (fj-008)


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


def test_plan_command_points_whole_epics_at_spine_epic() -> None:
    text = _read(PLAN_COMMAND)
    assert "single task" in text
    assert "/spine-epic <epic_id>" in text
