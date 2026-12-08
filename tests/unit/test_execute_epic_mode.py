"""Contract assertions for the epic mode of the /spine-execute command."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path("scripts")))
from spine_cli.workflow_skills import command_model_tier  # noqa: E402

EXECUTE_COMMAND = Path("commands/spine-execute.md")
EPIC_MODE_HEADING = "## Epic mode"


def _read() -> str:
    return EXECUTE_COMMAND.read_text(encoding="utf-8")


def _epic_mode() -> str:
    """Return the ``## Epic mode`` section (up to the next ``## `` heading)."""
    text = _read()
    start = text.index(EPIC_MODE_HEADING)
    following = text.find("\n## ", start + 1)
    return text[start : following if following != -1 else len(text)]


def _step(section: str, number: int) -> str:
    """Return numbered step ``number`` of the epic-mode section."""
    start = section.index(f"\n{number}. **")
    following = section.find(f"\n{number + 1}. **", start)
    return section[start : following if following != -1 else len(section)]


def test_execute_accepts_epic_file_or_id() -> None:
    text = _read()
    assert text.count(EPIC_MODE_HEADING) == 1
    header = text[: text.index("0. **Start")]
    assert "<epic_id>" in header or "epic" in header.lower()
    step = _step(_epic_mode(), 1).lower()
    assert "docs/memory/epics/<epic_id>-" in step
    assert "bare" in step and "<prefix>-e<nn>" in step
    assert "single-task mode" in text.lower()
    assert "task file" in step


def test_execute_epic_mode_runs_preflight_once_before_the_gates() -> None:
    section = _epic_mode()
    preflight = section.index("spine.py preflight")
    assert section.count("spine.py preflight") == 1
    assert "once" in _step(section, 2).lower()
    assert preflight < section.index("Unplanned")
    assert "blocked" in _step(section, 2).lower() or "exit code" in _step(section, 2).lower()


def test_execute_epic_mode_refuses_unplanned_tasks() -> None:
    step = _step(_epic_mode(), 3)
    assert "spine.py epic status <epic_id>" in step
    assert "Unplanned" in step
    assert "/spine-epic <epic_id>" in step
    assert "stop" in step.lower()


def test_execute_epic_mode_reports_blocked_graph() -> None:
    step = _step(_epic_mode(), 3).lower()
    assert "nothing is ready" in step
    assert "blocked" in step
    assert "not `done`" in step


def test_execute_epic_mode_runs_one_subagent_per_task_in_order() -> None:
    step = _step(_epic_mode(), 4)
    lowered = step.lower()
    assert "ready" in lowered and "dependency order" in lowered
    assert "sequential" in lowered
    assert "fresh subagent" in lowered
    assert "one fresh subagent per task" in lowered
    # the brief hands paths and procedures, not conversation
    assert "task start" in lowered
    assert "/spine-harvest" in step
    assert "parts a and b" in lowered
    assert "task close" in lowered and "task ship" in lowered
    assert "10 lines" in step


def test_execute_epic_mode_verifies_state_between_tasks() -> None:
    step = _step(_epic_mode(), 5)
    lowered = step.lower()
    assert "spine.py epic status <epic_id>" in step
    assert "`develop`" in step and "checked out" in lowered
    assert "clean" in lowered and "git status" in lowered
    assert "before" in lowered and "next task" in lowered


def test_execute_epic_mode_has_inline_fallback() -> None:
    section = _epic_mode().lower()
    assert "host without subagents" in section
    assert "inline" in section


def test_execute_epic_mode_refreshes_plan_from_dependencies() -> None:
    step = _step(_epic_mode(), 6)
    lowered = step.lower()
    assert "depends_on" in step
    assert "## Delivery summary" in step
    assert "completed_tasks/" in step
    assert "deviation" in lowered
    assert "contradict" in lowered and "acceptance criteria" in lowered
    assert "stop" in lowered
    # the refresh runs before the task starts its work, inside the subagent
    brief = _step(_epic_mode(), 4)
    assert "refresh check" in brief.lower() or "step 6" in brief


def test_execute_epic_mode_is_unattended() -> None:
    section = _epic_mode()
    lowered = section.lower()
    assert "never asks the pilot" in lowered
    assert "final report" in lowered
    assert "needs a human" in lowered
    # no question to the pilot inside the loop: only the stops before and after it ask
    loop = _step(section, 4) + _step(section, 5) + _step(section, 6)
    for question in ("ask the user", "ask the pilot", "ask whether", "with the user's go-ahead"):
        assert question not in loop.lower(), question


def test_execute_epic_mode_stops_on_first_failure_and_resumes() -> None:
    section = _epic_mode()
    step = _step(section, 7)
    lowered = step.lower()
    assert "first failure" in lowered
    for failure in ("red tests", "contradict", "preflight", "merge", "hook"):
        assert failure in lowered, failure
    assert "`in_progress`" in lowered and "`resume`" in lowered
    assert "re-running" in lowered or "re-run" in lowered
    assert "`done`" in lowered and "skip" in lowered


def test_execute_epic_mode_ends_with_a_final_report() -> None:
    step = _step(_epic_mode(), 8)
    lowered = step.lower()
    for element in ("done", "failed", "blocked"):
        assert element in lowered, element
    assert "/spine-roadmap --review" in step
    assert "needs a human" in lowered


def test_execute_epic_mode_never_pushes() -> None:
    section = _epic_mode()
    assert "git push" not in section.replace("never `git push`", "")
    lowered = section.lower()
    assert "never pushes" in lowered or "never push" in lowered
    assert "--no-verify" in section
    assert "force" in lowered


def test_single_task_mode_is_untouched() -> None:
    text = _read()
    single = text[: text.index(EPIC_MODE_HEADING)]
    assert "0. **Start (mandatory):**" in single
    assert "spine.py task start <plan_file_path>" in single
    assert "7. **Completion Gate (mandatory):**" in single
    assert "spine.py task review <plan_file_path>" in single


def test_execute_command_keeps_its_model_tier() -> None:
    assert command_model_tier(EXECUTE_COMMAND) == "standard"
