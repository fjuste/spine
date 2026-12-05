"""``spine.py task new``: create a PLANNING task file and link it to its idea or epic.

One call allocates the ID, writes ``active_tasks/<id>-<name>.md`` from the Spine
package template (so the output always matches this version of the validator),
sets the branch, the dates and the links, and updates the Idea Bank when the
task comes from an idea. The model only writes the body. Idempotent: a re-run
finds the task by name, never overwrites it and finishes any roadmap step still
missing. Standard library only, Python 3.9+.
"""

from __future__ import annotations

import re
from pathlib import Path

from spine_cli.epics import epic_files, is_valid_epic_id
from spine_cli.frontmatter import set_field
from spine_cli.lifecycle import Report
from spine_cli.memory import read_frontmatter, read_text
from spine_cli.paths import package_spine_root, resolve_project_root
from spine_cli.roadmap_dates import _cells, _idea_table, _is_done, _set_cell
from spine_cli.task_ids import PrefixError, is_valid_task_id, next_task_id, task_id_from_filename

ACTIVE_FOLDER = Path("docs/memory/active_tasks")
ROADMAP_FILE = Path("docs/memory/ledger/roadmap.md")
TEMPLATE_FILE = Path("templates/docs/memory/active_tasks/_task-template.md")
BASE_BRANCH = "develop"
STATUS_PLANNING = "PLANNING"
IDEA_STATUS = "In Progress"
MIN_TAGS = 1
MAX_TAGS = 5

_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_IDEA_RE = re.compile(r"^I\d+$")
_TEMPLATE_NOTE_RE = re.compile(r"^# <task_id>-descriptive-name\n(?:\n?>[^\n]*\n)+", re.MULTILINE)
_REVIEW_LOG_RE = re.compile(r"^## Review Log\b")
SETUP_HINT = "python3 .spine/scripts/spine.py update"


def _find_existing(root: Path, name: str) -> Path | None:
    """Return the open task file named ``<any id>-<name>.md``, if there is one."""
    for path in sorted((root / ACTIVE_FOLDER).glob("*.md")):
        task_id = task_id_from_filename(path.name)
        if task_id is not None and path.name == f"{task_id}-{name}.md":
            return path
    return None


def _validate(
    root: Path,
    name: str,
    title: str,
    goal: str,
    tags: list[str],
    idea: str | None,
    epic: str | None,
    depends_on: list[str],
    report: Report,
) -> str:
    """Record every reason the call must stop; return the roadmap idea the epic carries."""
    if not _NAME_RE.match(name):
        report.block(f"name {name!r} must be lowercase words joined by '-' (e.g. social-login)")
    if not title.strip():
        report.block("--title is required")
    if not goal.strip():
        report.block("--goal is required")
    if not MIN_TAGS <= len(tags) <= MAX_TAGS:
        report.block(f"give {MIN_TAGS}-{MAX_TAGS} tags with --tags a,b (got {len(tags)})")
    if idea and epic:
        report.block("--idea and --epic are mutually exclusive: an epic carries its own idea")
    if idea and not _IDEA_RE.match(idea):
        report.block(f"idea {idea!r} is not an Idea Bank ID (e.g. I39)")
    if depends_on and not epic:
        report.block("--depends-on needs --epic")
    for dependency in depends_on:
        if not is_valid_task_id(dependency):
            report.block(f"dependency {dependency!r} is not NNN or <prefix>-NNN (e.g. fj-001)")
    if not epic:
        return ""
    if not is_valid_epic_id(epic):
        report.block(f"epic {epic!r} is not <prefix>-E<NN> (e.g. fj-E01)")
        return ""
    known = epic_files(root)
    if epic not in known:
        report.block(f"epic {epic} not found in docs/memory/epics/")
        return ""
    return read_frontmatter(read_text(known[epic])).get("roadmap_idea", "").strip()


def _render_task(
    task_id: str,
    name: str,
    title: str,
    goal: str,
    tags: list[str],
    roadmap_idea: str,
    epic: str,
    depends_on: list[str],
    today: str,
) -> str:
    """Fill the package template; drop its comments and reference note."""
    template = (package_spine_root() / TEMPLATE_FILE).read_text(encoding="utf-8")
    _, frontmatter, body = template.split("---\n", 2)
    kept = "".join(line for line in frontmatter.splitlines(keepends=True) if not line.lstrip().startswith("#"))
    body = _TEMPLATE_NOTE_RE.sub("# <task_id>-descriptive-name\n", body, count=1)
    text = f"---\n{kept}---\n{body.replace('# <task_id>-descriptive-name', f'# {task_id}-{name}', 1)}"
    fields: list[tuple[str, str | list[str], bool]] = [
        ("task_id", task_id, False),
        ("title", title.strip(), False),
        ("goal", goal.strip(), False),
        ("status", STATUS_PLANNING, False),
        ("tags", tags, False),
        ("branch", f"feature/{task_id}-{name}", False),
        ("base", BASE_BRANCH, False),
        ("roadmap_idea", roadmap_idea, False),
        ("epic", epic, False),
        ("depends_on", depends_on, True),
        ("created_at", today, False),
        ("updated_at", today, False),
    ]
    for key, value, flow in fields:
        text = set_field(text, key, value, flow=flow)
    return text


def _table_end(lines: list[str], heading: re.Pattern[str]) -> int | None:
    """Return the index just after the table that follows ``heading``."""
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        return None
    first = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("|")), None)
    if first is None:
        return None
    end = first
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    return end


def _link_idea(root: Path, idea: str, reference: str, today: str, dry_run: bool, report: Report) -> None:
    """Set the idea's row to ``In Progress`` (a ``Done`` row stays), log it, bump ``last_updated``."""
    path = root / ROADMAP_FILE
    if not path.is_file():
        report.warn(f"{ROADMAP_FILE.as_posix()} not found: {idea} not linked")
        return
    lines = read_text(path).split("\n")
    table = _idea_table(lines)
    header = [cell.lower() for cell in _cells(lines[table[0]])] if table else []
    if table is None or "id" not in header or "status" not in header:
        report.warn(f"no Idea Bank table with ID and Status columns: {idea} not linked")
        return
    id_col, status_col = header.index("id"), header.index("status")
    row = next(
        (i for i in range(table[0] + 2, table[1]) if _cells(lines[i])[id_col:id_col + 1] == [idea]),
        None,
    )
    if row is None:
        report.warn(f"no Idea Bank row for {idea}: roadmap left unchanged")
        return

    changed = False
    cells = _cells(lines[row])
    status = cells[status_col] if status_col < len(cells) else ""
    if not _is_done(status) and status.strip().lower() != IDEA_STATUS.lower():
        _set_cell(lines, row, cells, status_col, len(header), IDEA_STATUS)
        changed = True
    log_end = _table_end(lines, _REVIEW_LOG_RE)
    if log_end is None:
        report.warn("no Review Log table: log line not added")
    else:
        prefix = f"Planned as task {reference}"
        logged = any(
            len(parts := _cells(line)) > 2 and parts[1] == idea and parts[2].startswith(prefix)
            for line in lines[:log_end]
            if line.lstrip().startswith("|")
        )
        if not logged:
            lines.insert(log_end, f"| {today} | {idea} | {prefix} ({IDEA_STATUS}) |")
            changed = True
    if not changed:
        report.say(f"roadmap: {idea} already linked")
        return
    try:
        text = set_field("\n".join(lines), "last_updated", today)
    except ValueError:
        report.warn("roadmap has no frontmatter: last_updated not set")
        return
    if not dry_run:
        path.write_text(text, encoding="utf-8")
    report.say(f"roadmap: {idea} {IDEA_STATUS}, Review Log line added")


def create_task(
    root: Path,
    name: str,
    *,
    title: str,
    goal: str,
    tags: list[str],
    idea: str | None,
    epic: str | None,
    depends_on: list[str],
    today: str,
    dry_run: bool,
) -> Report:
    """Create (or find) a PLANNING task file and link it to its idea or epic.

    Args:
        root: Project root.
        name: Descriptive name, lowercase words joined by ``-``.
        title: Human-readable title.
        goal: One-sentence outcome.
        tags: 1-5 tags per ``memory-tags-policy.md``.
        idea: Idea Bank ID to link (row set to ``In Progress``), or ``None``.
        epic: Epic ID to link (``roadmap.md`` is not touched), or ``None``.
        depends_on: Task IDs that must be ``DONE`` first; needs ``epic``.
        today: ISO date for ``created_at`` and ``updated_at``.
        dry_run: Describe what would happen and write nothing.

    Returns:
        The report; ``exit_code()`` is 0 ok, 1 blocked (nothing written), 2 warn.
    """
    report = Report(dry_run=dry_run)
    epic_idea = _validate(root, name, title, goal, tags, idea, epic, depends_on, report)
    if report.blocked:
        return report

    existing = _find_existing(root, name)
    if existing is not None:
        task_id = task_id_from_filename(existing.name) or ""
        path, created = existing, False
    else:
        try:
            task_id = next_task_id(root)
        except PrefixError as error:
            report.block(str(error))
            return report
        path, created = root / ACTIVE_FOLDER / f"{task_id}-{name}.md", True
    relative = path.relative_to(root).as_posix()
    report.say(f"task: {relative} ({'new' if created else 'exists'})")

    if created:
        text = _render_task(task_id, name, title, goal, tags, idea or epic_idea, epic or "", depends_on, today)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        report.say(f"branch: feature/{task_id}-{name} (base {BASE_BRANCH})")
        if epic:
            report.say(f"epic: {epic}, depends_on: {', '.join(depends_on) or '-'}")
    if idea:
        linked = read_frontmatter(read_text(path)).get("roadmap_idea", "").strip() if path.is_file() else idea
        if linked != idea:
            report.warn(f"{path.name} links {linked or 'no idea'}, not {idea}: roadmap left unchanged")
        else:
            _link_idea(root, idea, f"{task_id}-{name}", today, dry_run, report)
    if created:
        report.say(f"next: fill the body, then spine_validate.py task {relative}")
    return report


def run_task_new(
    project_root: str | None,
    name: str,
    title: str | None,
    goal: str | None,
    tags: str | None,
    idea: str | None,
    epic: str | None,
    depends_on: str | None,
    dry_run: bool,
    today: str,
) -> int:
    """CLI handler for ``spine.py task new``.

    Args:
        project_root: ``--project-root`` value, or ``None`` for the git toplevel.
        name: Positional task name.
        title: ``--title`` value.
        goal: ``--goal`` value.
        tags: Comma-separated ``--tags`` value.
        idea: ``--idea`` value.
        epic: ``--epic`` value.
        depends_on: Comma-separated ``--depends-on`` value.
        dry_run: ``--dry-run`` flag.
        today: ISO date used for the file and the roadmap.

    Returns:
        The report's exit code: 0 ok, 1 blocked, 2 warn.
    """
    root = resolve_project_root(project_root)
    report = create_task(
        root,
        name,
        title=title or "",
        goal=goal or "",
        tags=_split(tags),
        idea=idea,
        epic=epic,
        depends_on=_split(depends_on),
        today=today,
        dry_run=dry_run,
    )
    print(report.render())
    return report.exit_code()


def _split(raw: str | None) -> list[str]:
    return [item.strip() for item in (raw or "").split(",") if item.strip()]
