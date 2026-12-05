"""Tests for spine_cli.epics, ``spine.py epic`` and ``spine_validate.py epic``."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
import spine_validate  # noqa: E402
from spine_cli import epics  # noqa: E402

ACTIVE = Path("docs/memory/active_tasks")
COMPLETED = Path("docs/memory/completed_tasks")
EPICS = Path("docs/memory/epics")

EPIC_TEMPLATE = """---
epic_id: {epic_id}
title: Sample epic
goal: One-line outcome
roadmap_idea: I1
tags:
  - type/feature
created_at: 2026-12-04
updated_at: 2026-12-04
---

# {epic_id}
"""

TASK_TEMPLATE = """---
task_id: {task_id}
title: Sample task
goal: One-line outcome
status: {status}
tags:
  - type/feature
branch: feature/{task_id}-sample
base: develop
epic: {epic}
depends_on: {depends_on}
created_at: 2026-12-04
updated_at: 2026-12-04
---

# {task_id}-sample

## Objective
Do it.

## Acceptance Criteria
- [ ] Done
"""


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Hide the developer's global git identity and spine.prefix from every test."""
    empty = tmp_path / "empty-gitconfig"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def make_bank(tmp_path: Path, name: str | None = "Fernando Juste") -> Path:
    """Create a project root with the memory folders and a git identity."""
    root = tmp_path / "proj"
    for folder in (ACTIVE, COMPLETED, EPICS):
        (root / folder).mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    if name is not None:
        subprocess.run(["git", "-C", str(root), "config", "user.name", name], check=True)
    return root


def add_epic(root: Path, epic_id: str, slug: str = "sample") -> Path:
    """Write a valid epic file and return its path."""
    path = root / EPICS / f"{epic_id}-{slug}.md"
    path.write_text(EPIC_TEMPLATE.format(epic_id=epic_id), encoding="utf-8")
    return path


def add_task(
    root: Path,
    task_id: str,
    status: str = "PLANNING",
    epic: str = "fj-E01",
    depends_on: tuple[str, ...] = (),
    folder: Path = ACTIVE,
    body_suffix: str = "",
) -> Path:
    """Write a task file with epic and depends_on frontmatter."""
    path = root / folder / f"{task_id}-sample.md"
    path.write_text(
        TASK_TEMPLATE.format(task_id=task_id, status=status, epic=epic, depends_on=f"[{', '.join(depends_on)}]")
        + body_suffix,
        encoding="utf-8",
    )
    return path


PLANNED_BODY = "\n## Test Strategy\n\n- Command: `pytest tests/`\n"
STUB_BODY = "\n> Stub written by `/spine-epic` for epic fj-E01.\n" + PLANNED_BODY


def diamond(root: Path) -> None:
    """fj-002 DONE; fj-003 and fj-004 depend on it; fj-005 on both."""
    add_epic(root, "fj-E01")
    add_task(root, "fj-002", status="DONE", folder=COMPLETED)
    add_task(root, "fj-003", depends_on=("fj-002",))
    add_task(root, "fj-004", depends_on=("fj-002",))
    add_task(root, "fj-005", depends_on=("fj-003", "fj-004"))


# =============================================================================
# validation
# =============================================================================


def test_valid_graph_with_legacy_and_prefixed_ids_has_no_errors(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "007", status="DONE", folder=COMPLETED)
    add_task(root, "fj-001", depends_on=("007",))
    add_task(root, "fj-002", depends_on=("007", "fj-001"))
    assert epics.validate_epics(root) == []


def test_dependency_cycle_is_an_error(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", depends_on=("fj-003",))
    add_task(root, "fj-002", depends_on=("fj-001",))
    add_task(root, "fj-003", depends_on=("fj-002",))
    errors = epics.validate_epics(root)
    assert any("cycle" in error and "fj-001" in error for error in errors)


def test_self_dependency_is_a_cycle(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", depends_on=("fj-001",))
    assert any("cycle" in error for error in epics.validate_epics(root))


def test_unknown_dependency_is_an_error(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", depends_on=("fj-099",))
    errors = epics.validate_epics(root)
    assert any("fj-099" in error and "fj-001" in error for error in errors)


def test_task_naming_a_missing_epic_file_is_an_error(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_task(root, "fj-001", epic="fj-E07")
    errors = epics.validate_epics(root)
    assert any("fj-E07" in error and "fj-001" in error for error in errors)


@pytest.mark.parametrize(
    ("old", "new", "needle"),
    [
        ("epic_id: fj-E01\n", "", "epic_id"),
        ("goal: One-line outcome\n", "", "goal"),
        ("epic_id: fj-E01", "epic_id: fj-E02", "does not match"),
        ("epic_id: fj-E01", "epic_id: E1", "epic_id"),
        ("tags:\n  - type/feature\n", "tags:\n", "tags"),
    ],
)
def test_malformed_epic_frontmatter_is_an_error(tmp_path: Path, old: str, new: str, needle: str) -> None:
    root = make_bank(tmp_path)
    path = add_epic(root, "fj-E01")
    path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    errors = epics.validate_epics(root)
    assert any(needle in error for error in errors), errors


def test_epic_without_frontmatter_is_an_error(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    (root / EPICS / "fj-E01-x.md").write_text("# no frontmatter\n", encoding="utf-8")
    assert any("frontmatter" in error for error in epics.validate_epics(root))


def test_validate_with_epic_file_ignores_other_epics(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    good = add_epic(root, "fj-E01")
    add_epic(root, "fj-E02")
    add_task(root, "fj-001", epic="fj-E01")
    add_task(root, "fj-002", epic="fj-E02", depends_on=("fj-099",))
    assert epics.validate_epics(root, good) == []
    assert epics.validate_epics(root) != []


def test_tasks_without_epic_or_depends_on_are_ignored(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    (root / ACTIVE / "007-legacy.md").write_text(
        "---\ntask_id: 007\nstatus: PLANNING\n---\n\n# 007\n", encoding="utf-8"
    )
    assert epics.validate_epics(root) == []


def test_template_files_are_not_epics(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    (root / EPICS / "_epic-template.md").write_text("---\nepic_id: xx-E00\n---\n", encoding="utf-8")
    assert epics.validate_epics(root) == []


# =============================================================================
# derived status and ready list
# =============================================================================


def test_ready_blocked_and_done_lists(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    result = epics.derive_status(root, "fj-E01")
    assert result.status == "IN_PROGRESS"
    assert result.ready == ["fj-003", "fj-004"]
    assert result.blocked == {"fj-005": ["fj-003", "fj-004"]}
    assert result.done == ["fj-002"]


def test_blocked_lists_only_the_deps_not_done(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    (root / ACTIVE / "fj-003-sample.md").unlink()
    add_task(root, "fj-003", status="DONE", folder=COMPLETED, depends_on=("fj-002",))
    result = epics.derive_status(root, "fj-E01")
    assert result.ready == ["fj-004"]
    assert result.blocked == {"fj-005": ["fj-004"]}


def test_status_is_planning_when_every_task_is_planning(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001")
    add_task(root, "fj-002", depends_on=("fj-001",))
    assert epics.derive_status(root, "fj-E01").status == "PLANNING"


def test_status_is_done_when_every_task_is_done(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", status="DONE", folder=COMPLETED)
    add_task(root, "fj-002", status="DONE", folder=COMPLETED, depends_on=("fj-001",))
    result = epics.derive_status(root, "fj-E01")
    assert result.status == "DONE"
    assert result.ready == []


def test_status_is_in_progress_when_one_task_started(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", status="IN_PROGRESS")
    add_task(root, "fj-002")
    assert epics.derive_status(root, "fj-E01").status == "IN_PROGRESS"


def test_tasks_of_other_epics_are_excluded(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001")
    add_task(root, "fj-002", epic="fj-E02")
    result = epics.derive_status(root, "fj-E01")
    assert result.ready == ["fj-001"]


def test_epic_status_lists_unplanned_tasks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", body_suffix=PLANNED_BODY)
    add_task(root, "fj-002")  # no Test Strategy
    add_task(root, "fj-003", body_suffix=STUB_BODY)  # stub note, even with a Test Strategy
    result = epics.derive_status(root, "fj-E01")
    assert result.unplanned == ["fj-002", "fj-003"]
    assert "Unplanned (2): fj-002, fj-003" in epics.format_status(result)
    code = spine.main(["epic", "status", "fj-E01", f"--project-root={root}"])
    assert code == 0
    assert "Unplanned (2): fj-002, fj-003" in capsys.readouterr().out


def test_epic_status_unplanned_empty_for_planned_tasks(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", body_suffix=PLANNED_BODY)
    add_task(root, "fj-002", depends_on=("fj-001",), body_suffix=PLANNED_BODY)
    result = epics.derive_status(root, "fj-E01")
    assert result.unplanned == []
    assert "Unplanned (0): -" in epics.format_status(result)


def test_epic_status_never_lists_done_tasks_as_unplanned(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", status="DONE", folder=COMPLETED)  # legacy: no Test Strategy
    add_task(root, "fj-002", status="DONE", body_suffix=STUB_BODY)  # DONE in active_tasks
    assert epics.derive_status(root, "fj-E01").unplanned == []


def test_epic_status_lists_a_fresh_task_new_skeleton_as_unplanned(tmp_path: Path) -> None:
    """The template already has a ``## Test Strategy`` heading, so the heading alone proves nothing."""
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    template = (REPO_ROOT / "templates/docs/memory/active_tasks/_task-template.md").read_text(encoding="utf-8")
    skeleton_body = template.split("---\n", 2)[2]
    add_task(root, "fj-001", body_suffix="\n" + skeleton_body)
    assert epics.derive_status(root, "fj-E01").unplanned == ["fj-001"]


def test_epic_status_ignores_marker_text_quoted_in_prose(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    prose = (
        "\n- [ ] Lists tasks with the `Stub written by` note or `[Criterion 1]` left over.\n"
        "  - Test: a task with `pytest ...` in the command line and `[Input files/data]` is unplanned.\n"
    )
    add_task(root, "fj-001", body_suffix=prose + PLANNED_BODY)
    assert epics.derive_status(root, "fj-E01").unplanned == []


def test_epic_status_keeps_the_other_lines(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    lines = epics.format_status(epics.derive_status(root, "fj-E01")).splitlines()
    assert lines[0].startswith("fj-E01 | IN_PROGRESS")
    assert lines[1] == "Ready (2): fj-003, fj-004"
    assert lines[2] == "Blocked (1): fj-005 (waiting on fj-003, fj-004)"
    assert lines[3].startswith("Unplanned (")
    assert lines[4] == "Done (1): fj-002"


def test_unknown_epic_raises(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    with pytest.raises(epics.EpicError, match="fj-E09"):
        epics.derive_status(root, "fj-E09")


# =============================================================================
# next-id
# =============================================================================


def test_first_epic_id_is_e01(tmp_path: Path) -> None:
    assert epics.next_epic_id(make_bank(tmp_path)) == "fj-E01"


def test_next_epic_id_is_max_plus_one_for_the_prefix(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_epic(root, "ab-E05")
    assert epics.next_epic_id(root) == "fj-E02"


def test_other_prefix_does_not_change_the_sequence(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "ab-E05")
    assert epics.next_epic_id(root) == "fj-E01"


# =============================================================================
# CLI
# =============================================================================


def test_cli_status_prints_derived_status_and_lists(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    code = spine.main(["epic", "status", "fj-E01", f"--project-root={root}"])
    out = capsys.readouterr().out
    assert code == 0
    assert "fj-E01" in out and "IN_PROGRESS" in out
    assert "ready" in out.lower() and "fj-003" in out and "fj-004" in out
    assert "blocked" in out.lower() and "fj-005" in out
    assert "done" in out.lower() and "fj-002" in out


def test_cli_status_unknown_epic_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    code = spine.main(["epic", "status", "fj-E09", f"--project-root={root}"])
    assert code == 1
    assert "fj-E09" in capsys.readouterr().err


def test_cli_status_requires_an_epic_id(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    assert spine.main(["epic", "status", f"--project-root={root}"]) == 1
    assert "epic id" in capsys.readouterr().err.lower()


def test_cli_next_id(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    assert spine.main(["epic", "next-id", f"--project-root={root}"]) == 0
    assert capsys.readouterr().out.strip() == "fj-E02"


def test_cli_next_id_without_identity_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path, name=None)
    assert spine.main(["epic", "next-id", f"--project-root={root}"]) == 1
    assert "git config spine.prefix <xx>" in capsys.readouterr().err


# =============================================================================
# spine_validate.py epic and task fields
# =============================================================================


def test_validate_epic_exits_0_on_a_valid_graph(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    assert spine_validate.main(["epic", f"--project-root={root}"]) == 0
    assert "OK" in capsys.readouterr().out


def test_validate_epic_exits_1_on_a_cycle(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    add_epic(root, "fj-E01")
    add_task(root, "fj-001", depends_on=("fj-002",))
    add_task(root, "fj-002", depends_on=("fj-001",))
    assert spine_validate.main(["epic", f"--project-root={root}"]) == 1
    assert "cycle" in capsys.readouterr().err


def test_validate_epic_accepts_one_epic_file(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    diamond(root)
    path = root / EPICS / "fj-E01-sample.md"
    assert spine_validate.main(["epic", str(path), f"--project-root={root}"]) == 0


def test_validate_epic_missing_file_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_bank(tmp_path)
    assert spine_validate.main(["epic", str(root / EPICS / "nope.md"), f"--project-root={root}"]) == 1
    assert "not found" in capsys.readouterr().err


def test_validate_task_accepts_epic_and_depends_on(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    task = add_task(root, "fj-001", depends_on=("fj-000",))
    report = spine_validate.validate_task(task)
    assert report.passed


@pytest.mark.parametrize(
    ("line", "needle"),
    [
        ("epic: not-an-epic-id", "epic"),
        ("depends_on: [fj-001, nope]", "depends_on"),
    ],
)
def test_validate_task_rejects_malformed_epic_fields(tmp_path: Path, line: str, needle: str) -> None:
    root = make_bank(tmp_path)
    task = add_task(root, "fj-001")
    text = task.read_text(encoding="utf-8")
    key = line.split(":", 1)[0]
    lines = [line if row.startswith(f"{key}:") else row for row in text.split("\n")]
    task.write_text("\n".join(lines), encoding="utf-8")
    report = spine_validate.Report(quiet=True)
    spine_validate.validate_task(task, report)
    assert not report.passed


def test_validate_task_without_epic_fields_still_passes(tmp_path: Path) -> None:
    root = make_bank(tmp_path)
    task = add_task(root, "fj-001")
    text = "\n".join(
        row for row in task.read_text(encoding="utf-8").split("\n") if not row.startswith(("epic:", "depends_on:"))
    )
    task.write_text(text, encoding="utf-8")
    assert spine_validate.validate_task(task, spine_validate.Report(quiet=True)).passed
