"""``spine.py task close``: the mechanical half of ``/spine-harvest`` Part A.

One local call (no network) checks the task branch and the Completion Gate,
marks the task ``DONE``, moves it to ``completed_tasks/`` with ``git mv``, writes
the delivery entry and ``## Delivery summary`` skeletons (``[Fill in …]``
markers the model completes), updates the Idea Bank row and Review Log, fills
``Completed on`` and regenerates the ledger indexes. Every precondition is
checked before the first write. Idempotent: a re-run with the original or the
moved path finishes any step still missing and never overwrites an entry.
Standard library only, Python 3.9+.
"""

from __future__ import annotations

from pathlib import Path

from spine_cli import roadmap_dates
from spine_cli.frontmatter import set_field
from spine_cli.lifecycle import (
    ACTIVE_FOLDER,
    Report,
    _resolve_task_path,
    _validation_errors,
    check_gitflow,
    load_active_task,
)
from spine_cli.memory import (
    LEDGER_DIR,
    MEMORY_DIR,
    TASK_FILE_RE,
    read_frontmatter,
    read_frontmatter_list,
    read_text,
    write_indexes,
)
from spine_cli.paths import resolve_project_root
from spine_cli.preflight import _git
from spine_cli.roadmap_dates import (
    REVIEW_LOG_RE,
    IdeaRow,
    find_idea_row,
    is_done_status,
    set_table_cell,
    table_cells,
    table_end,
)
from spine_cli.task_review import STATUS_REVIEW, completion_gate

COMPLETED_FOLDER = Path("docs/memory/completed_tasks")
DELIVERIES_FOLDER = MEMORY_DIR / LEDGER_DIR / "deliveries"
ROADMAP_FILE = MEMORY_DIR / LEDGER_DIR / "roadmap.md"
STATUS_DONE = "DONE"
FILL_IN_MARKER = "[Fill in"
DELIVERY_SUMMARY_HEADING = "## Delivery summary"
IDEA_DONE = "Done"
IDEA_OPEN = "In Progress"
HARVEST_PREFIX = "Harvested task "
UPDATE_HINT = "python3 .spine/scripts/spine.py update"
VALIDATE_HINT = "python3 .spine/scripts/spine_validate.py memory"
MIN_LOG_CELLS = 3

_SUMMARY_MARKER = f"{FILL_IN_MARKER}: one line, at most 160 chars, shown in INDEX.md]"
_WHY_MARKER = f"{FILL_IN_MARKER}: one line, at most 120 chars, why the delivery mattered to the pilot]"
_DESCRIPTION_MARKER = f"{FILL_IN_MARKER}: what was delivered, citing the execution evidence and any follow-ups.]"


def _is_work_tree(root: Path) -> bool:
    result = _git(root, "rev-parse", "--is-inside-work-tree")
    return result.returncode == 0 and result.stdout.strip() == "true"


def _current_branch(root: Path) -> str:
    return _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def _is_tracked(root: Path, relative: str) -> bool:
    return _git(root, "ls-files", "--error-unmatch", "--", relative).returncode == 0


def find_delivery_entry(root: Path, task_stem: str) -> Path | None:
    """Find the delivery entry written for a task.

    The entry's identity is its ``task:`` frontmatter, not its date, so a re-run
    on a later day finds the existing entry.

    Args:
        root: Project root.
        task_stem: Task file stem, such as ``fj-004-task-close``.

    Returns:
        The entry path, or ``None`` when the task has none yet.
    """
    folder = root / DELIVERIES_FOLDER
    for path in sorted(folder.glob("*.md")):
        if path.name.startswith("_") or path.name == "INDEX.md":
            continue
        if read_frontmatter(read_text(path)).get("task", "").strip() == task_stem:
            return path
    return None


def _locate(root: Path, file: str, report: Report) -> tuple[Path, dict[str, str], bool] | None:
    """Return the task path, its fields and whether it already sits in ``completed_tasks/``."""
    given = _resolve_task_path(root, file)
    closed_dir = (root / COMPLETED_FOLDER).resolve()
    moved = root / COMPLETED_FOLDER / given.name
    if given.is_file() and given.resolve().parent == closed_dir:
        path = given
    elif not given.is_file() and moved.is_file():
        path = moved
    else:
        loaded = load_active_task(root, file, report)
        return None if loaded is None else (loaded[0], loaded[1], False)
    errors = _validation_errors(path)
    if errors:
        report.block(f"{path.name} fails spine_validate.py task: {'; '.join(errors[:3])}")
        return None
    fields = read_frontmatter(read_text(path))
    check_gitflow(fields, report)
    return None if report.blocked else (path, fields, True)


def _check_preconditions(
    root: Path, path: Path, fields: dict[str, str], closed: bool, report: Report
) -> None:
    """Record every reason the verb must stop; no write happens while any is recorded."""
    branch = fields.get("branch", "").strip()
    current = _current_branch(root)
    if current != branch:
        report.block(f"on branch {current or 'HEAD (detached)'}, the task branch is {branch}: git switch {branch}")
    status = fields.get("status", "").strip()
    if closed:
        if status != STATUS_DONE:
            report.block(f"status is {status or 'missing'} in completed_tasks/: expected {STATUS_DONE}")
        return
    if status not in (STATUS_REVIEW, STATUS_DONE):
        report.block(f"status is {status or 'missing'}: run `spine.py task review {path.name}` first")
    for item in completion_gate(path.read_bytes().decode("utf-8")):
        report.block(item)
    relative = path.relative_to(root).as_posix()
    if not _is_tracked(root, relative):
        report.block(f"{path.name} is not tracked by git: git add {relative}")


def _open_linked_tasks(root: Path, idea: str, stem: str) -> list[str]:
    """Task files in ``active_tasks/`` linked to ``idea`` that are not ``DONE`` (``stem`` excluded)."""
    open_tasks: list[str] = []
    for path in sorted((root / ACTIVE_FOLDER).glob("*.md")):
        if not TASK_FILE_RE.match(path.name) or path.stem == stem:
            continue
        fields = read_frontmatter(read_text(path))
        if fields.get("roadmap_idea", "").strip() == idea and fields.get("status", "").strip() != STATUS_DONE:
            open_tasks.append(path.stem)
    return open_tasks


def _log_line(today: str, idea: str, stem: str, done: bool) -> str:
    change = f"{HARVEST_PREFIX}{stem} → {IDEA_DONE}" if done else f"{HARVEST_PREFIX}{stem} — still {IDEA_OPEN} (open tasks remain)"
    return f"| {today} | {idea} | {change} |"


def _is_logged(lines: list[str], idea: str, stem: str) -> bool:
    prefix = f"{HARVEST_PREFIX}{stem}"
    for line in lines:
        if not line.lstrip().startswith("|"):
            continue
        cells = table_cells(line)
        if len(cells) >= MIN_LOG_CELLS and cells[1] == idea and cells[2].startswith(prefix):
            return True
    return False


def _update_roadmap(root: Path, idea: str, stem: str, today: str, dry_run: bool, report: Report) -> str:
    """Close the idea's roadmap row when no linked task is open; return the summary's Idea Bank line."""
    path = root / ROADMAP_FILE
    if not path.is_file():
        report.warn(f"{ROADMAP_FILE.as_posix()} not found: {idea} not updated")
        return f"{idea}: roadmap not found, not updated"
    lines = read_text(path).split("\n")
    found = find_idea_row(lines, idea)
    if not isinstance(found, IdeaRow):
        report.warn(found)
        return f"{idea}: not updated ({found})"
    done = not _open_linked_tasks(root, idea, stem)
    outcome = f"{idea} → {IDEA_DONE}" if done else f"{idea} stays {IDEA_OPEN} (open tasks remain)"
    log_end = table_end(lines, REVIEW_LOG_RE)
    if _is_logged(lines[: log_end or 0], idea, stem):
        report.say(f"roadmap: {idea} already recorded")
        return outcome
    cells = found.cells + [""] * (found.width - len(found.cells))
    if done and not is_done_status(cells[found.status_col]):
        set_table_cell(lines, found.index, cells, found.status_col, found.width, IDEA_DONE)
    if log_end is None:
        report.warn("no Review Log table: log line not added")
    else:
        lines.insert(log_end, _log_line(today, idea, stem, done))
    try:
        text = set_field("\n".join(lines), "last_updated", today)
    except ValueError:
        report.warn("roadmap has no frontmatter: last_updated not set")
        return outcome
    verb = "would set" if dry_run else "set"
    report.say(f"roadmap: {verb} {outcome}, Review Log line added")
    if not dry_run:
        path.write_text(text, encoding="utf-8")
        for item in roadmap_dates.sync(root, apply=True).ambiguous:
            if item.startswith(f"{idea}:"):
                report.warn(f"roadmap dates: {item}")
    return outcome


def _render_delivery(fields: dict[str, str], tags: list[str], stem: str, today: str) -> str:
    text = "---\n---\n\n"
    text += f"**Branch:** {fields.get('branch', '').strip()}\n\n**Description:** {_DESCRIPTION_MARKER}\n"
    entries: list[tuple[str, str | list[str]]] = [
        ("id", f"{today}-{stem}"),
        ("date", today),
        ("title", fields.get("title", "").strip()),
        ("summary", _SUMMARY_MARKER),
        ("why", _WHY_MARKER),
        ("tags", tags),
        ("task", stem),
    ]
    for key, value in entries:
        text = set_field(text, key, value)
    return text


def _has_heading(text: str, heading: str) -> bool:
    """True when ``heading`` stands alone on a line (prose and code spans that mention it do not count)."""
    return any(line.rstrip() == heading for line in text.splitlines())


def _summary_block(entry: Path, outcome: str) -> str:
    return (
        f"\n{DELIVERY_SUMMARY_HEADING}\n\n"
        f"{FILL_IN_MARKER}: one paragraph on what was delivered.] "
        f"Delivery entry: `{entry.relative_to(entry.parents[2]).as_posix()}`.\n\n"
        f"- **Evidence (from `## Execution evidence`):** {FILL_IN_MARKER}: tests executed and results, manual or external runs.]\n"
        f"- **Notes promoted:** {FILL_IN_MARKER}: where each `## Execution notes` entry went, or no promotion.]\n"
        f"- **Learnings and decisions:** {FILL_IN_MARKER}: entries written, or none.]\n"
        f"- **Idea Bank:** {outcome}\n"
    )


def _validator_line(root: Path, report: Report) -> None:
    import spine_validate

    result = spine_validate.validate_memory(root, spine_validate.Report(quiet=True))
    if result.errors:
        report.warn(f"spine_validate.py memory: {result.errors} error(s); run `{VALIDATE_HINT}`")
    elif result.warnings:
        report.say(f"memory: {result.warnings} warning(s), see `{VALIDATE_HINT}`")
    else:
        report.say("memory: validator clean")


def close_task(root: Path, file: str, *, today: str, dry_run: bool) -> Report:
    """Close a ``REVIEW`` task: ``DONE``, move, delivery skeletons, roadmap, indexes.

    Args:
        root: Project root.
        file: Task file path (``active_tasks/`` or the moved ``completed_tasks/``
            path), absolute or relative to ``root``.
        today: ISO date for ``completed_at``, ``updated_at``, the entry and the roadmap.
        dry_run: Describe what would happen and write nothing.

    Returns:
        The report; ``exit_code()`` is 0 ok (also for a re-run), 1 blocked
        (nothing written), 2 warn.
    """
    report = Report(dry_run=dry_run)
    if not _is_work_tree(root):
        report.block(f"{root} is not inside a git work tree")
        return report
    located = _locate(root, file, report)
    if located is None:
        return report
    path, fields, closed = located
    _check_preconditions(root, path, fields, closed, report)
    if report.blocked:
        return report

    stem = path.stem
    destination = root / COMPLETED_FOLDER / path.name
    verb = "would " if dry_run else ""
    if not closed:
        status = fields.get("status", "").strip()
        report.say(f"task: {verb}{'set DONE, ' if status == STATUS_REVIEW else ''}move to {COMPLETED_FOLDER.as_posix()}/")
        if not dry_run and not _move(root, path, destination, status == STATUS_REVIEW, today, report):
            return report
        if not dry_run:
            path = destination
    text = read_text(path)

    entry = find_delivery_entry(root, stem)
    if entry is None:
        entry = root / DELIVERIES_FOLDER / f"{today}-{stem}.md"
        report.say(f"delivery: {verb}write {entry.relative_to(root).as_posix()}")
        if not dry_run:
            entry.parent.mkdir(parents=True, exist_ok=True)
            entry.write_text(_render_delivery(fields, read_frontmatter_list(text, "tags"), stem, today), encoding="utf-8")
    else:
        report.say(f"delivery: {entry.relative_to(root).as_posix()} exists")

    idea = fields.get("roadmap_idea", "").strip()
    outcome = _update_roadmap(root, idea, stem, today, dry_run, report) if idea else "no roadmap_idea"
    if not _has_heading(text, DELIVERY_SUMMARY_HEADING) and not dry_run:
        separator = "" if text.endswith("\n") else "\n"
        path.write_bytes((text + separator + _summary_block(entry, outcome)).encode("utf-8"))
        report.say(f"task: {DELIVERY_SUMMARY_HEADING} skeleton added")
    if not dry_run:
        changed = write_indexes(root)
        report.say(f"indexes: {len(changed)} regenerated")
        _validator_line(root, report)
    return report


def _move(root: Path, source: Path, destination: Path, mark_done: bool, today: str, report: Report) -> bool:
    """``git mv`` the task, then set ``DONE`` and the dates when it was ``REVIEW``; False when blocked."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = _git(root, "mv", source.relative_to(root).as_posix(), destination.relative_to(root).as_posix())
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        report.block(f"git mv failed: {detail[0] if detail else 'no output from git'}")
        return False
    if mark_done:
        updated = read_text(destination)
        for key, value in (("status", STATUS_DONE), ("completed_at", today), ("updated_at", today)):
            updated = set_field(updated, key, value)
        destination.write_bytes(updated.encode("utf-8"))
    return True


def run_task_close(project_root: str | None, file: str, dry_run: bool, today: str) -> int:
    """CLI handler for ``spine.py task close``.

    Args:
        project_root: ``--project-root`` value, or ``None`` for the git toplevel.
        file: Positional task file.
        dry_run: ``--dry-run`` flag.
        today: ISO date for the task, the entry and the roadmap.

    Returns:
        The report's exit code: 0 ok, 1 blocked, 2 warn.
    """
    root = resolve_project_root(project_root)
    report = close_task(root, file, today=today, dry_run=dry_run)
    print(report.render())
    return report.exit_code()
