"""Roadmap completion dates (``spine.py roadmap dates``).

Done ideas and Achieved goals in ``docs/memory/ledger/roadmap.md`` carry an ISO
``Completed on`` date, and a derived ``## Completed milestones`` table lists them
newest first. An idea's date is the largest ``completed_at`` among its linked
tasks (the date of the last task delivered). Standard library only, Python 3.9+.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from spine_cli.log import SpineExit
from spine_cli.memory import COMPLETED_DIR, LEDGER_DIR, MEMORY_DIR, TASK_FILE_RE, read_frontmatter, read_text
from spine_cli.paths import resolve_project_root
from spine_cli.task_ids import task_id_from_stem

ROADMAP_FILE = "roadmap.md"
DATE_COLUMN = "Completed on"
MILESTONES_HEADING = "## Completed milestones"
MILESTONE_COLUMNS = (DATE_COLUMN, "Type", "ID", "Title", "Tasks")
NO_TASKS = "—"
DONE_STATUS = "done"
OPEN_TASKS_DIR = "active_tasks"

IDEA_BANK_RE = re.compile(r"^## Idea Bank\b")
REVIEW_LOG_RE = re.compile(r"^## Review Log\b")
_TABLE_SEPARATOR_RE = re.compile(r"^\|[\s:|-]+\|?$")
_UNESCAPED_PIPE_RE = re.compile(r"(?<!\\)\|")
_H2_RE = re.compile(r"^## ")
_GOAL_RE = re.compile(r"^###[ \t]+(G\d+):[ \t]*(.+?)[ \t]*$")
_GOAL_FIELD_RE = re.compile(r"^-[ \t]+\*\*(Status|Completed on):\*\*[ \t]*(.*?)[ \t]*$")
_ID_SPLIT_RE = re.compile(r"[,\s/&]+")
ACHIEVED_STATUS = "achieved"
HARVEST_DONE_MARK = "→ Done"
GOAL_DATE_LABEL = "Completed on"
DATE_LABEL = DATE_COLUMN
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_iso_date(value: str) -> bool:
    """Return True when ``value`` is a real calendar date written ``YYYY-MM-DD``."""
    if not _ISO_DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


@dataclass(frozen=True)
class TaskRef:
    """A task file linked to an idea through ``roadmap_idea``.

    Args:
        number: Task ID (``018`` or ``fj-001``).
        idea: Idea Bank ID the task links to.
        completed_at: ISO completion date; empty for open tasks.
        done: True when the task lives in ``completed_tasks/``.
    """

    number: str
    idea: str
    completed_at: str
    done: bool


@dataclass
class SyncResult:
    """Outcome of a roadmap dates sync.

    Args:
        text: Roadmap content after the sync.
        filled: One ``ID → date`` line per date written.
        ambiguous: One ``ID: reason`` line per item left for a human.
    """

    text: str
    filled: list[str] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Milestone:
    """One row of the Completed milestones table."""

    completed_on: str
    kind: str
    ident: str
    title: str
    tasks: str


def table_cells(line: str) -> list[str]:
    """Split a Markdown table row into stripped cells (escaped ``\\|`` stays inside a cell)."""
    return [cell.strip() for cell in _UNESCAPED_PIPE_RE.split(line.strip().strip("|"))]


def _id_order(ident: str) -> tuple[str, int]:
    digits = re.sub(r"\D", "", ident)
    return (ident[:1], int(digits) if digits else 0)


def load_tasks(memory_dir: Path) -> list[TaskRef]:
    """Read every task that links to a roadmap idea.

    Args:
        memory_dir: ``docs/memory`` directory.

    Returns:
        Task references from ``active_tasks/`` (open) and ``completed_tasks/`` (done).
    """
    refs: list[TaskRef] = []
    for folder, done in ((OPEN_TASKS_DIR, False), (COMPLETED_DIR, True)):
        for path in sorted((memory_dir / folder).glob("*.md")):
            if not TASK_FILE_RE.match(path.name):
                continue
            fields = read_frontmatter(read_text(path))
            idea = fields.get("roadmap_idea", "").strip()
            if idea:
                refs.append(TaskRef(task_id_from_stem(path.stem), idea, fields.get("completed_at", "").strip(), done))
    return refs


def _table_after(lines: list[str], heading: re.Pattern[str]) -> tuple[int, int] | None:
    """Return the ``[first, end)`` line range of the table that follows ``heading``, header included."""
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        return None
    first = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("|")), None)
    if first is None:
        return None
    end = first
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    return first, end


def idea_table(lines: list[str]) -> tuple[int, int] | None:
    """Return the ``[start, end)`` line range of the Idea Bank table, header included."""
    return _table_after(lines, IDEA_BANK_RE)


def table_end(lines: list[str], heading: re.Pattern[str]) -> int | None:
    """Return the index just after the table that follows ``heading``, or ``None`` when absent."""
    table = _table_after(lines, heading)
    return None if table is None else table[1]


@dataclass(frozen=True)
class IdeaRow:
    """An Idea Bank row located by ID.

    Attributes:
        index: Line index of the row.
        cells: The row's cells (may be shorter than ``width``).
        status_col: Index of the Status column.
        width: Number of header columns.
    """

    index: int
    cells: list[str]
    status_col: int
    width: int


def find_idea_row(lines: list[str], idea: str) -> IdeaRow | str:
    """Locate the Idea Bank row of ``idea``.

    Args:
        lines: Roadmap lines.
        idea: Idea Bank ID such as ``I39``.

    Returns:
        The row, or the reason it cannot be found (a message for a ``WARN:`` line).
    """
    table = idea_table(lines)
    header = [cell.lower() for cell in table_cells(lines[table[0]])] if table else []
    if table is None or "id" not in header or "status" not in header:
        return f"no Idea Bank table with ID and Status columns: {idea} not linked"
    id_col, status_col = header.index("id"), header.index("status")
    row = next(
        (i for i in range(table[0] + 2, table[1]) if table_cells(lines[i])[id_col:id_col + 1] == [idea]),
        None,
    )
    if row is None:
        return f"no Idea Bank row for {idea}: roadmap left unchanged"
    return IdeaRow(row, table_cells(lines[row]), status_col, len(header))


def is_done_status(status: str) -> bool:
    """Return True when an Idea Bank Status cell reads ``Done``."""
    return re.match(rf"^{DONE_STATUS}\b", status.strip(), re.IGNORECASE) is not None


def _latest_completion(refs: list[TaskRef]) -> str:
    return max(ref.completed_at for ref in refs)


def _derive_idea_date(refs: list[TaskRef], review_dates: list[str]) -> tuple[str, str]:
    """Return ``(date, reason)``; ``date`` is empty when the idea cannot be dated safely."""
    open_refs = [ref for ref in refs if not ref.done or not is_iso_date(ref.completed_at)]
    if open_refs:
        return "", f"linked task {open_refs[0].number} is not completed"
    if not refs:
        if len(set(review_dates)) == 1:
            return review_dates[0], ""
        return "", "no linked task in completed_tasks/ and no single Review Log harvest date"
    latest = _latest_completion(refs)
    if review_dates and max(review_dates) != latest:
        return "", f"last task completed_at {latest} differs from Review Log harvest date {max(review_dates)}"
    return latest, ""


def _review_rows(lines: list[str]) -> list[tuple[str, set[str], str]]:
    """Parse the Review Log table into ``(date, ids, change)`` rows."""
    start = next((i for i, line in enumerate(lines) if re.match(r"^## Review Log\b", line)), None)
    if start is None:
        return []
    rows: list[tuple[str, set[str], str]] = []
    for line in lines[start + 1 :]:
        if _H2_RE.match(line):
            break
        if not line.lstrip().startswith("|") or _TABLE_SEPARATOR_RE.match(line.strip()):
            continue
        cells = table_cells(line)
        if len(cells) >= 3 and is_iso_date(cells[0]):
            rows.append((cells[0], {part for part in _ID_SPLIT_RE.split(cells[1]) if part}, " | ".join(cells[2:])))
    return rows


@dataclass(frozen=True)
class DoneItem:
    """A Done idea or Achieved goal with the date as written (possibly empty or malformed)."""

    kind: str
    ident: str
    title: str
    completed_on: str


def done_items(lines: list[str]) -> list[DoneItem]:
    """List the Done ideas and Achieved goals of a roadmap with their ``Completed on`` value."""
    items: list[DoneItem] = []
    for index, line in enumerate(lines):
        match = _GOAL_RE.match(line)
        if not match:
            continue
        stop = next((i for i in range(index + 1, len(lines)) if lines[i].startswith("#")), len(lines))
        fields = {m.group(1): m.group(2) for entry in lines[index + 1 : stop] if (m := _GOAL_FIELD_RE.match(entry))}
        if fields.get("Status", "").lower().startswith(ACHIEVED_STATUS):
            items.append(DoneItem("Goal", match.group(1), match.group(2), fields.get(GOAL_DATE_LABEL, "")))
    table = idea_table(lines)
    if table is None:
        return items
    header = [cell.lower() for cell in table_cells(lines[table[0]])]
    if "id" not in header or "status" not in header or "idea" not in header:
        return items
    id_col, idea_col, status_col = header.index("id"), header.index("idea"), header.index("status")
    date_col = header.index(DATE_COLUMN.lower()) if DATE_COLUMN.lower() in header else None
    for line in lines[table[0] + 1 : table[1]]:
        if _TABLE_SEPARATOR_RE.match(line.strip()):
            continue
        cells = table_cells(line) + [""] * len(header)
        if is_done_status(cells[status_col]):
            items.append(DoneItem("Idea", cells[id_col], cells[idea_col], cells[date_col] if date_col is not None else ""))
    return items


def _milestone(item: DoneItem, tasks: list[TaskRef]) -> Milestone:
    numbers = NO_TASKS
    if item.kind == "Idea":
        numbers = ", ".join(sorted({ref.number for ref in tasks if ref.idea == item.ident and ref.done})) or NO_TASKS
    return Milestone(item.completed_on, item.kind, item.ident, item.title, numbers)


def _sync_goals(lines: list[str], reviews: list[tuple[str, set[str], str]], result: SyncResult) -> list[str]:
    out: list[str] = []
    index = 0
    while index < len(lines):
        match = _GOAL_RE.match(lines[index])
        if not match:
            out.append(lines[index])
            index += 1
            continue
        stop = next((i for i in range(index + 1, len(lines)) if lines[i].startswith("#")), len(lines))
        block = lines[index:stop]
        ident = match.group(1)
        fields = {m.group(1): (n, m.group(2)) for n, line in enumerate(block) if (m := _GOAL_FIELD_RE.match(line))}
        achieved = "Status" in fields and fields["Status"][1].lower().startswith(ACHIEVED_STATUS)
        current = fields.get(GOAL_DATE_LABEL, (0, ""))[1]
        if achieved and not current:
            dates = {d for d, ids, change in reviews if ident in ids and ACHIEVED_STATUS in change.lower()}
            if len(dates) == 1:
                current = next(iter(dates))
                result.filled.append(f"{ident} → {current}")
                line = f"- **{GOAL_DATE_LABEL}:** {current}"
                if GOAL_DATE_LABEL in fields:
                    block[fields[GOAL_DATE_LABEL][0]] = line
                else:
                    block.insert(fields["Status"][0] + 1, line)
            else:
                result.ambiguous.append(f"{ident}: {len(dates)} Review Log rows mention Achieved (need exactly one)")
        out.extend(block)
        index = stop
    return out


def _sync_ideas(
    lines: list[str], tasks: list[TaskRef], reviews: list[tuple[str, set[str], str]], result: SyncResult
) -> None:
    table = idea_table(lines)
    if table is None:
        return
    first, end = table
    header = [cell.lower() for cell in table_cells(lines[first])]
    if "id" not in header or "status" not in header:
        return
    id_col, status_col = header.index("id"), header.index("status")
    date_col = header.index(DATE_COLUMN.lower()) if DATE_COLUMN.lower() in header else None
    if date_col is None:
        date_col = len(header)
        lines[first] = lines[first].rstrip() + f" {DATE_COLUMN} |"
    for index in range(first + 1, end):
        if _TABLE_SEPARATOR_RE.match(lines[index].strip()):
            if date_col == len(header):
                lines[index] = lines[index].rstrip() + "-" * (len(DATE_COLUMN) + 2) + "|"
            continue
        cells = table_cells(lines[index])
        cells += [""] * (len(header) - len(cells))
        ident, status = cells[id_col], cells[status_col]
        current = cells[date_col] if date_col < len(cells) else ""
        refs = [ref for ref in tasks if ref.idea == ident]
        if is_done_status(status) and not current:
            harvested = [d for d, ids, change in reviews if ident in ids and HARVEST_DONE_MARK in change]
            derived, reason = _derive_idea_date(refs, harvested)
            if derived:
                current = derived
                result.filled.append(f"{ident} → {derived}")
            else:
                result.ambiguous.append(f"{ident}: {reason}")
        set_table_cell(lines, index, cells, date_col, len(header), current)


def set_table_cell(lines: list[str], index: int, cells: list[str], column: int, width: int, value: str) -> None:
    """Write ``value`` into ``column`` of row ``index``; untouched rows keep their text.

    Args:
        lines: Roadmap lines, edited in place.
        index: Line index of the row.
        cells: The row's cells from :func:`table_cells`.
        column: Column to write; ``>= width`` appends a new cell.
        width: Number of header columns.
        value: New cell text.
    """
    if column >= width:  # column added in this run: append the cell
        lines[index] = lines[index].rstrip() + f" {value} |"
        return
    if cells[column] == value:
        return
    cells[column] = value
    lines[index] = "| " + " | ".join(cells) + " |"


def _render_milestones(milestones: list[Milestone]) -> list[str]:
    ordered = sorted(milestones, key=lambda item: _id_order(item.ident))
    ordered = sorted(ordered, key=lambda item: item.completed_on, reverse=True)
    block = [
        MILESTONES_HEADING,
        "",
        "| " + " | ".join(MILESTONE_COLUMNS) + " |",
        "|" + "|".join("---" for _ in MILESTONE_COLUMNS) + "|",
    ]
    block += [
        f"| {m.completed_on} | {m.kind} | {m.ident} | {m.title} | {m.tasks} |" for m in ordered
    ]
    return block + [""]


def _place_milestones(lines: list[str], block: list[str]) -> list[str]:
    existing = next((i for i, line in enumerate(lines) if line.strip() == MILESTONES_HEADING), None)
    if existing is not None:
        stop = next((i for i in range(existing + 1, len(lines)) if _H2_RE.match(lines[i])), len(lines))
        return lines[:existing] + block + lines[stop:]
    anchor = next((i for i, line in enumerate(lines) if re.match(r"^## Goals\b", line)), None)
    if anchor is None:
        anchor = next((i for i, line in enumerate(lines) if re.match(r"^## Idea Bank\b", line)), len(lines))
    return lines[:anchor] + block + lines[anchor:]


def sync_text(text: str, tasks: list[TaskRef]) -> SyncResult:
    """Fill missing completion dates and regenerate the milestones table.

    Args:
        text: ``roadmap.md`` content.
        tasks: Linked tasks from :func:`load_tasks`.

    Returns:
        The new text plus the dates written and the items left ambiguous.
    """
    result = SyncResult(text=text)
    lines = text.split("\n")
    reviews = _review_rows(lines)
    lines = _sync_goals(lines, reviews, result)
    _sync_ideas(lines, tasks, reviews, result)
    dated = [item for item in done_items(lines) if is_iso_date(item.completed_on)]
    lines = _place_milestones(lines, _render_milestones([_milestone(item, tasks) for item in dated]))
    result.text = "\n".join(lines)
    return result


def sync(root: Path, apply: bool) -> SyncResult:
    """Run :func:`sync_text` on a project's roadmap and optionally write it.

    Args:
        root: Project root.
        apply: When True, write the roadmap; otherwise only report.

    Returns:
        The sync result.

    Raises:
        FileNotFoundError: When ``docs/memory/ledger/roadmap.md`` does not exist.
    """
    memory_dir = root / MEMORY_DIR
    path = memory_dir / LEDGER_DIR / ROADMAP_FILE
    result = sync_text(read_text(path), load_tasks(memory_dir))
    if apply and result.text != read_text(path):
        path.write_text(result.text, encoding="utf-8")
    return result


def run_roadmap(project_root: str | None, apply: bool) -> int:
    """Run ``spine.py roadmap dates``.

    Args:
        project_root: ``--project-root`` value, or None for the git toplevel.
        apply: Write the roadmap; otherwise print what would change.

    Returns:
        Process exit code: 0, or 1 when the root or the roadmap is missing.
    """
    try:
        root = resolve_project_root(project_root)
    except SpineExit as exc:
        return exc.code
    relative = (MEMORY_DIR / LEDGER_DIR / ROADMAP_FILE).as_posix()
    if not (root / relative).is_file():
        sys.stderr.write(f"ERROR: missing {relative} (run python3 .spine/scripts/spine.py install)\n")
        return 1
    result = sync(root, apply)
    if not apply:
        sys.stdout.write(f"[DRY-RUN] Nothing written; re-run with --apply to update {relative}\n")
    sys.stdout.write(f"Dates filled ({len(result.filled)}):\n")
    sys.stdout.writelines(f"  {item}\n" for item in result.filled)
    sys.stdout.write(f"Needs a human ({len(result.ambiguous)}):\n")
    sys.stdout.writelines(f"  {item}\n" for item in result.ambiguous)
    return 0


SYNC_HINT = "python3 .spine/scripts/spine.py roadmap dates --apply"


@dataclass(frozen=True)
class Finding:
    """One roadmap date problem; ``error`` False means a warning."""

    error: bool
    message: str


def _milestone_section(lines: list[str]) -> list[str]:
    start = next((i for i, line in enumerate(lines) if line.strip() == MILESTONES_HEADING), None)
    if start is None:
        return []
    stop = next((i for i in range(start + 1, len(lines)) if _H2_RE.match(lines[i])), len(lines))
    return [line.strip() for line in lines[start:stop] if line.strip()]


def check_text(text: str, tasks: list[TaskRef]) -> list[Finding]:
    """Check completion dates on a roadmap.

    A roadmap is *migrated* once it has the Completed milestones heading. A migrated
    roadmap fails on a Done idea or Achieved goal without an ISO date; a legacy one
    gets a single warning so it keeps validating until it is backfilled.

    Args:
        text: ``roadmap.md`` content.
        tasks: Linked tasks from :func:`load_tasks`.

    Returns:
        Errors and warnings, errors first.
    """
    lines = text.split("\n")
    items = done_items(lines)
    migrated = any(line.strip() == MILESTONES_HEADING for line in lines)
    missing = [item for item in items if not item.completed_on]
    malformed = [item for item in items if item.completed_on and not is_iso_date(item.completed_on)]
    errors: list[Finding] = []
    warnings: list[Finding] = []
    if migrated:
        errors += [Finding(True, f"{i.ident}: {i.kind} is Done/Achieved but has no {DATE_LABEL} date ({SYNC_HINT})") for i in missing]
        errors += [Finding(True, f"{i.ident}: {DATE_LABEL} '{i.completed_on}' is not an ISO date (YYYY-MM-DD)") for i in malformed]
    elif missing or malformed:
        count = len(missing) + len(malformed)
        warnings.append(Finding(False, f"roadmap: {count} Done/Achieved item(s) have no valid {DATE_LABEL} date; run {SYNC_HINT}"))
    for item in items:
        refs = [ref for ref in tasks if ref.idea == item.ident]
        if item.kind != "Idea" or not is_iso_date(item.completed_on) or not refs:
            continue
        if all(ref.done and is_iso_date(ref.completed_at) for ref in refs) and _latest_completion(refs) != item.completed_on:
            warnings.append(
                Finding(False, f"{item.ident}: {DATE_LABEL} {item.completed_on} differs from the last linked task completed_at {_latest_completion(refs)}")
            )
    if migrated:
        dated = [_milestone(item, tasks) for item in items if is_iso_date(item.completed_on)]
        expected = [line for line in _render_milestones(dated) if line]
        if _milestone_section(lines) != expected:
            warnings.append(Finding(False, f"roadmap: {MILESTONES_HEADING[3:]} does not match the Idea Bank and Goals; run {SYNC_HINT}"))
    return errors + warnings


def check_roadmap(root: Path) -> list[Finding] | None:
    """Run :func:`check_text` on a project's roadmap; None when there is no roadmap."""
    memory_dir = root / MEMORY_DIR
    path = memory_dir / LEDGER_DIR / ROADMAP_FILE
    if not path.is_file():
        return None
    return check_text(read_text(path), load_tasks(memory_dir))
