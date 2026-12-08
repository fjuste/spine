"""The rules, commands, skills, README and AGENTS.md describe the five lifecycle verbs alike.

The guard detector (``_mechanical_prose``) keeps the old mechanical prose (``git mv``, branch
setup, a manual ``status:`` edit, a merge) out of the delivery procedures. Its controls follow
LEARN-009 (a negative check needs a positive control) and LEARN-010 (a marker detector matches
the prose that quotes the marker).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
VERBS = ("new", "start", "review", "close", "ship")
MISSING_SCRIPT = (
    "Script missing (older `.spine`): **stop** and suggest "
    "`python3 .spine/scripts/spine.py update`; never do its steps by hand."
)
COMMANDS = ("spine-plan", "spine-execute", "spine-harvest", "spine-epic")
GUARDED_FILES = tuple(f"commands/{name}.md" for name in COMMANDS) + (
    "skills/executing-plans/SKILL.md",
    "skills/writing-plans/SKILL.md",
    "skills/handoff-protocol/SKILL.md",
)

_MARKERS = (
    re.compile(r"\bgit mv\b"),
    re.compile(r"\bgit (checkout|switch|merge|pull)\b"),
    re.compile(r"\bgit branch (?!--show-current)\S"),
    re.compile(
        r"(?i)\b(set|sets|update|updates|bump|bumps|change|changes|mark|marks|switch)\b[^.;]*"
        r"(status: (IN_PROGRESS|REVIEW|DONE)|updated_at|completed_at)"
    ),
)
_EXEMPT = re.compile(r"\btask (new|start|review|close|ship)\b|\bpreflight\b|\bprint")


def _read(path: str) -> str:
    return (REPO_ROOT / path).read_text(encoding="utf-8")


def _mechanical_prose(text: str) -> list[tuple[int, str]]:
    """Return ``(line number, line)`` for each line that does a verb's work as prose.

    A marker line is allowed when the same line names a lifecycle verb, ``preflight`` or a
    printed command; a bullet is one line in these files, so no sentence parsing is needed.
    """
    hits: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if _EXEMPT.search(line):
            continue
        if any(marker.search(line) for marker in _MARKERS):
            hits.append((number, line))
    return hits


def _section(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    return text[begin : text.index(end, begin)]


def _paragraph(text: str, lead: str) -> str:
    begin = text.index(lead)
    stop = text.find("\n\n", begin)
    return text[begin : stop if stop != -1 else len(text)]


# --- Guard detector: positive and negative controls ---------------------------------------

OLD_MECHANICAL_LINES = (
    "  - Merge: `git checkout develop`, then `git merge <branch>` (only a valid `feature/<descriptive-name>` branch).",
    "  - Clean up: `git branch -d <branch>` (local branch only).",
    "  - **`git mv`** `docs/memory/active_tasks/NNN-name.md` → `docs/memory/completed_tasks/NNN-name.md` (create dir if missing).",
    "  - At beginning: `status: IN_PROGRESS`, bump `updated_at`.",
    "  - Update frontmatter: `status: DONE`, `completed_at: YYYY-MM-DD`, `updated_at: YYYY-MM-DD`.",
    "  - If the specified `branch` does not exist yet: `git checkout -b <branch>` (from the updated `develop`).",
    "     2. `git pull --ff-only origin develop`",
    "1. Update frontmatter: `status: REVIEW`, bump `updated_at`",
)
VERB_OR_PRINTED_LINES = (
    "`task close` moves the file with `git mv`.",
    "`task ship` merges the branch into `develop` and deletes it with `git branch -d`.",
    "`task start` sets `status: IN_PROGRESS` and `updated_at`.",
    "  - `1` (blocked: the branch is behind its upstream or `origin/<base>`): **STOP**, show the printed instruction "
    "(`git pull --ff-only` or `git merge origin/<base>`), run it only with the user's go-ahead, then run preflight again.",
    "Keep `status: IN_PROGRESS`.",
    "`git branch --show-current` is `develop`",
)


@pytest.mark.parametrize("line", OLD_MECHANICAL_LINES)
def test_guard_flags_each_old_mechanical_line(line: str) -> None:
    assert _mechanical_prose(line), line


@pytest.mark.parametrize("line", VERB_OR_PRINTED_LINES)
def test_guard_ignores_lines_that_name_a_verb_or_a_printed_command(line: str) -> None:
    assert _mechanical_prose(line) == [], line


@pytest.mark.parametrize("path", GUARDED_FILES)
def test_delivery_procedures_hold_no_mechanical_prose(path: str) -> None:
    hits = _mechanical_prose(_read(path))
    assert hits == [], "\n".join(f"{path}:{number}: {line}" for number, line in hits)


# --- Rule 01 ------------------------------------------------------------------------------


def _rule_01_flow() -> str:
    text = _read("rules/01-core-protocol.md")
    return _section(text, "## 1. Mandatory minimum flow", "## 2. Definition of Done")


def test_rule_01_flow_names_the_five_verbs_in_order() -> None:
    flow = _rule_01_flow()
    positions = [flow.index(f"task {verb}") for verb in VERBS]
    assert positions == sorted(positions)
    assert 'task ship' in flow and "-m" in flow
    assert "never pushes" in flow
    assert "create or switch to `branch`" not in flow
    assert "via `git mv`" not in flow


def test_rule_01_keeps_text_steps_with_the_model() -> None:
    flow = _rule_01_flow()
    for needle in ("[Fill in", "learnings", "decisions", "Current state", "commit message"):
        assert needle in flow, needle
    assert "spine.py memory digest" in flow  # the Sync step still points to the digest


def test_rule_01_definition_of_done_names_the_verbs() -> None:
    done = _read("rules/01-core-protocol.md").split("## 2. Definition of Done")[1].split("## 3.")[0]
    for verb in ("task new", "task start", "task close", "task ship"):
        assert verb in done, verb
    branch_item = next(line for line in done.splitlines() if "Isolated branch" in line)
    assert "task start" in branch_item
    completed_item = next(line for line in done.splitlines() if "completed_tasks/" in line)
    assert "task close" in completed_item
    index_item = next(line for line in done.splitlines() if "INDEX.md" in line)
    assert "task ship" in index_item


# --- Rule 02 ------------------------------------------------------------------------------


def _rule_02() -> str:
    return _read("rules/02-memory-bank.md")


def _table_row(text: str, lead: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(lead))


def test_rule_02_access_rules_name_the_writing_verbs() -> None:
    access = _section(_rule_02(), "## Access Rules", "## Tiered SYNC")
    active = _table_row(access, "| `active_tasks/`")
    for verb in ("task new", "task start", "task review"):
        assert verb in active, verb
    completed = _table_row(access, "| `completed_tasks/`")
    assert "task close" in completed
    ledger = _table_row(access, "| `ledger/decisions/`")
    assert "task close" in ledger and "task ship" in ledger


def test_rule_02_template_fields_name_their_verbs() -> None:
    template = _rule_02().split("## Template: active_tasks/_task-template.md")[1]
    expectations = {
        "| `task_id`": ("task new",),
        "| `status`": ("task new", "task start", "task review", "task close"),
        "| `created_at`": ("task new",),
        "| `completed_at`": ("task close",),
        "| `epic`": ("task new",),
        "| `depends_on`": ("task new",),
    }
    for lead, verbs in expectations.items():
        row = _table_row(template, lead)
        for verb in verbs:
            assert verb in row, (lead, verb)
    completed = template.split("## Template: completed_tasks/")[1]
    assert "`task close` moves the file" in completed
    roadmap_row = _table_row(_rule_02(), "| `roadmap.md`")
    assert "task new --idea" in roadmap_row and "task close" in roadmap_row


def test_rule_02_epics_section_has_no_stubs() -> None:
    epics = _section(_rule_02(), "## Epics", "## Template: active_tasks")
    assert "stub" not in epics.lower()
    assert "`/spine-epic` plans every task" in epics
    assert "Unplanned" in epics


# --- README and AGENTS.md -----------------------------------------------------------------

DOCS = ("README.md", "AGENTS.md")
LIFECYCLE_LEAD = "**Lifecycle verbs:**"
MINIMUM_LEAD = "**Minimum `.spine`:**"


def test_lifecycle_paragraph_is_identical_in_readme_and_agents() -> None:
    readme, agents = (_paragraph(_read(path), LIFECYCLE_LEAD) for path in DOCS)
    assert readme == agents
    assert _paragraph(_read("README.md"), MINIMUM_LEAD) == _paragraph(_read("AGENTS.md"), MINIMUM_LEAD)


def test_lifecycle_paragraph_names_verbs_exit_codes_and_dry_run() -> None:
    paragraph = _paragraph(_read("README.md"), LIFECYCLE_LEAD)
    for verb in VERBS:
        assert f"`task {verb}`" in paragraph, verb
    for needle in (
        "`--dry-run`",
        "`0`",
        "`1`",
        "`2`",
        "blocked",
        "warn",
        "re-run",
        "never pushes",
        "`completed_tasks/`",
        "`develop`",
    ):
        assert needle in paragraph, needle


def test_documented_verbs_exist_in_the_cli() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/spine.py", "task", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    documented = set(re.findall(r"`task (\w+)`", _paragraph(_read("README.md"), LIFECYCLE_LEAD)))
    assert documented == set(VERBS)
    for verb in documented:
        assert re.search(rf"^\s+{verb}\s", result.stdout, re.MULTILINE), verb


@pytest.mark.parametrize("path", DOCS)
def test_docs_state_the_minimum_spine_without_a_version(path: str) -> None:
    sentence = _paragraph(_read(path), MINIMUM_LEAD)
    assert "spine.py task start|review|close|ship" in sentence
    assert "python3 .spine/scripts/spine.py update" in sentence
    assert not re.search(r"v?\d+\.\d+", sentence)


@pytest.mark.parametrize("path", DOCS)
def test_preflight_paragraph_tells_the_new_story(path: str) -> None:
    paragraph = _paragraph(_read(path), "**Preflight:**")
    for needle in (
        "`/spine-plan` and `/spine-epic` run it",
        "`task start` replaces it in `/spine-execute`",
        "`task close` makes no network call",
        "`task ship` fetches",
    ):
        assert needle in paragraph, needle
    assert "run it as step 0" not in paragraph


def test_readme_unreleased_lists_the_five_verbs() -> None:
    readme = _read("README.md")
    unreleased = readme.split("**Unreleased**")[1].split("**v2.2.0**")[0]
    for verb in VERBS:
        assert f"`task {verb}`" in unreleased, verb
    assert "spine-epic" in unreleased
    assert "spine-execute" in unreleased and "epic" in unreleased.split("spine-execute")[1]


def test_docs_describe_no_epic_stubs() -> None:
    for path in ("README.md", "AGENTS.md", "rules/02-memory-bank.md"):
        assert "stub" not in _read(path).lower(), path


# --- Commands -----------------------------------------------------------------------------


@pytest.mark.parametrize("name", COMMANDS)
def test_delivery_commands_share_the_missing_script_sentence(name: str) -> None:
    text = _read(f"commands/{name}.md")
    assert MISSING_SCRIPT in text
    for number, line in enumerate(text.splitlines(), start=1):
        if "older `.spine`" in line:
            assert MISSING_SCRIPT in line, f"{name}:{number}: {line}"


@pytest.mark.parametrize("name", COMMANDS)
def test_no_command_continues_without_the_script(name: str) -> None:
    text = _read(f"commands/{name}.md").lower()
    for phrase in ("continue after the user confirms", "continue once the user confirms"):
        assert phrase not in text, phrase


# --- Skills and templates -----------------------------------------------------------------


def test_executing_plans_skill_hands_review_to_the_verb() -> None:
    text = _read("skills/executing-plans/SKILL.md")
    step = text.split("## Step 5")[1].split("## When to stop")[0]
    assert "spine.py task review <plan_file_path>" in step
    assert "/spine-harvest" in step and "task close" in step and "task ship" in step


def test_writing_plans_skill_creates_the_file_with_task_new() -> None:
    text = _read("skills/writing-plans/SKILL.md")
    assert "spine.py task new" in text
    assert "scanning `active_tasks/`" not in text


def test_handoff_protocol_names_task_close() -> None:
    assert "task close" in _read("skills/handoff-protocol/SKILL.md")


def test_workflow_template_names_close_and_ship() -> None:
    text = _read("templates/docs/workflow/ciclo-de-entrega.md")
    assert "task close" in text and "task ship" in text
    assert "git mv active_tasks/" not in text
