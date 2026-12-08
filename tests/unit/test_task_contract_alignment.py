"""Cross-file invariants for Memory Bank task contract alignment."""

import re
from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_task_template_has_implementation_plan_section() -> None:
    text = _read("templates/docs/memory/active_tasks/_task-template.md")
    assert "## Implementation Plan" in text
    assert "do not use inline" in text.lower() or "metadata lives in frontmatter" in text.lower()


def test_no_sample_numbered_task_in_templates() -> None:
    active = Path("templates/docs/memory/active_tasks")
    numbered = [
        p.name
        for p in active.glob("*.md")
        if p.name != "_task-template.md" and p.name[:3].isdigit()
    ]
    assert numbered == [], f"unexpected sample tasks: {numbered}"


def test_writing_plans_aligns_with_template() -> None:
    text = _read("skills/writing-plans/SKILL.md").lower()
    assert "_task-template" in text
    assert "implementation plan" in text
    assert "superpowers:executing-plans" not in text
    assert "docs/memory/active_tasks/" in text


def test_executing_plans_reads_frontmatter_and_impl_plan() -> None:
    text = _read("skills/executing-plans/SKILL.md").lower()
    assert "frontmatter" in text
    assert "implementation plan" in text
    assert "docs/memory/active_tasks/" in text
    super_lines = [
        line for line in text.splitlines() if "superpowers:" in line
    ]
    assert super_lines, "expected explicit rejection of superpowers handoff"
    assert all("do not" in line for line in super_lines)


def test_spine_plan_lists_implementation_plan() -> None:
    text = _read("commands/spine-plan.md")
    assert "## Implementation Plan" in text
    assert "Plan contract checklist" in text
    assert "spine_validate.py" in text
    assert "Contract validation" in text
    assert "python3 .spine/scripts/spine_validate.py task" in text
    assert "py -3" in text
    assert "bridge mode" in text.lower()
    assert "gitignored" in text.lower()


def test_spine_execute_reads_implementation_plan() -> None:
    text = _read("commands/spine-execute.md")
    assert "## Implementation Plan" in text


def _execute_steps() -> list[tuple[str, str, str]]:
    """Return (number, title, body) for each numbered step of the execute command."""
    text = _read("commands/spine-execute.md")
    parts = re.split(r"^(\d+(?:\.\d+)?)\.\s+\*\*(.+?)\*\*", text, flags=re.MULTILINE)
    return [(parts[i], parts[i + 1], parts[i + 2]) for i in range(1, len(parts) - 2, 3)]


def test_spine_execute_starts_with_task_start() -> None:
    number, title, body = _execute_steps()[0]
    assert number == "0"
    assert title.lower().startswith("start")
    assert "spine.py task start <plan_file_path>" in body
    assert "exit" in body.lower()
    assert "BLOCKED:" in body and "WARN:" in body
    assert "preflight" not in body.lower()


def test_spine_execute_drops_branch_setup_and_status_prose() -> None:
    text = _read("commands/spine-execute.md")
    assert "Branch Setup" not in text
    for prose in ("git checkout", "git pull", "git merge", "Execution Status", "add both headings"):
        assert prose not in text, prose
    assert "Update frontmatter at start and end" not in text
    assert "At beginning" not in text and "When complete:" not in text


def test_spine_execute_completion_gate_runs_task_review() -> None:
    gate = next(body for _, title, body in _execute_steps() if title.startswith("Completion Gate"))
    assert "spine.py task review <plan_file_path>" in gate
    for named in ("## Execution notes", "No deviations from plan.", "## Execution evidence", "Tests executed", "Test results"):
        assert named in gate, named


def test_spine_execute_stops_and_suggests_update_without_the_script() -> None:
    text = _read("commands/spine-execute.md")
    assert text.count("python3 .spine/scripts/spine.py update") >= 1
    start = _execute_steps()[0][2].lower()
    assert "spine.py task start" in start
    assert "missing" in start and "stop" in start
    gate = next(body for _, title, body in _execute_steps() if title.startswith("Completion Gate")).lower()
    assert "missing" in gate and "stop" in gate and "spine.py update" in gate


def test_spine_harvest_and_execute_share_frontmatter_fields() -> None:
    execute = _read("commands/spine-execute.md").lower()
    harvest = _read("commands/spine-harvest.md").lower()
    for field in ("frontmatter", "branch", "base", "tags"):
        assert field in execute, f"spine-execute missing {field}"
        assert field in harvest, f"spine-harvest missing {field}"


def test_memory_bank_rule_documents_implementation_plan() -> None:
    text = _read("rules/02-memory-bank.md")
    assert "## Implementation Plan" in text
    assert "Anti-patterns" in text


def test_bootstrap_precondition_is_python_install() -> None:
    text = _read("commands/spine-bootstrap.md")
    assert "python3 .spine/scripts/spine.py install" in text
    assert "/spine-install" not in text


def test_validate_task_script_is_python() -> None:
    assert not Path("scripts/validate-task.sh").exists()
    text = _read("scripts/spine_validate.py")
    assert "Implementation Plan" in text
    assert "superpowers:" in text
    assert "python3 .spine/scripts/spine_validate.py task" in text


def test_validate_bootstrap_ready_checks_validator_script() -> None:
    text = _read("scripts/spine_validate.py")
    assert '"scripts" / "spine_validate.py"' in text


def test_spine_plan_creates_tasks_with_task_new() -> None:
    text = _read("commands/spine-plan.md")
    assert "spine.py task new" in text
    assert "--idea" in text and "--tags" in text
    assert "feature/<task_id>-<descriptive-name>" in text  # branch policy stays: the verb writes it


def test_spine_plan_no_longer_describes_the_task_skeleton_in_prose() -> None:
    text = _read("commands/spine-plan.md")
    for gone in (
        "task next-id",  # the verb allocates the ID
        "NNN + 1",  # legacy fallback scan
        "Fallback for an old `.spine`",
        "Planned as task",  # Review Log line the verb appends
        "`last_updated`",  # roadmap frontmatter the verb sets
        "Create the task file with **Obsidian-style YAML frontmatter**",
    ):
        assert gone not in text, gone


def test_spine_plan_stops_and_suggests_update_when_task_new_is_missing() -> None:
    text = _read("commands/spine-plan.md")
    new_step = text[text.index("spine.py task new") :]
    assert "python3 .spine/scripts/spine.py update" in new_step
    assert "stop" in new_step.lower()


def test_rule_and_template_describe_prefixed_task_ids() -> None:
    for path in ("rules/02-memory-bank.md", "templates/docs/memory/active_tasks/_task-template.md"):
        assert "<prefix>-NNN" in _read(path), path
    rule = _read("rules/02-memory-bank.md")
    assert "spine.prefix" in rule
    assert "task next-id" in rule


def test_readme_and_agents_describe_task_ids_and_known_limits() -> None:
    for path in ("README.md", "AGENTS.md"):
        text = _read(path)
        assert "<prefix>-NNN" in text, path
        assert "spine.prefix" in text, path
        assert "task next-id" in text, path
    assert "same initials" in _read("README.md")


def test_no_solo_lean_framing_in_rules_and_readme() -> None:
    for path in sorted(Path("rules").glob("*.md")) + [Path("README.md")]:
        text = path.read_text(encoding="utf-8").lower()
        assert "solo lean" not in text and "solo-lean" not in text, path
    readme = _read("README.md")
    assert "designed for solo development" not in readme
    assert "## Solo Developer Daily Routine" not in readme


def test_rule_documents_epics_and_task_epic_fields() -> None:
    rule = _read("rules/02-memory-bank.md")
    assert "epics/" in rule
    for key in ("epic_id", "roadmap_idea", "`epic`", "`depends_on`", "<prefix>-E<NN>"):
        assert key in rule, key
    assert "spine.py epic status" in rule
    assert "derived" in rule.lower()


def test_task_template_carries_epic_and_depends_on() -> None:
    text = _read("templates/docs/memory/active_tasks/_task-template.md")
    assert "epic:" in text
    assert "depends_on:" in text


def test_epic_template_is_an_epic_contract_reference() -> None:
    text = _read("templates/docs/memory/epics/_epic-template.md")
    assert text.startswith("---\n")
    assert "Acceptance Criteria" in text
    assert "no task list" in text.lower() or "never lists tasks" in text.lower()


def test_readme_and_agents_describe_epics() -> None:
    for path in ("README.md", "AGENTS.md"):
        text = _read(path)
        assert "/spine-epic" in text, path
        assert "spine.py epic status" in text, path
        assert "<prefix>-E<NN>" in text, path
