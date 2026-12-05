"""Epics: the dependency graph over task files, its validation and derived status.

An epic is a file ``docs/memory/epics/<prefix>-E<NN>-<slug>.md`` (``fj-E01-x.md``).
Tasks join an epic through their own frontmatter: ``epic: <epic_id>`` and
``depends_on: [<task_id>, ...]``. Dependencies have a single owner, the task
file; the epic file never lists tasks. Epic status is derived here, never stored.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from spine_cli.memory import read_frontmatter, read_frontmatter_list
from spine_cli.task_ids import (
    PREFIX_PATTERN,
    TASK_FOLDERS,
    PrefixError,
    is_valid_task_id,
    resolve_prefix,
    task_id_from_filename,
    task_sort_key,
)

EPIC_FOLDER = Path("docs/memory/epics")
EPIC_SEQUENCE_DIGITS = 2
FIRST_EPIC_SEQUENCE = 1

EPIC_REQUIRED_KEYS = ("epic_id", "title", "goal", "roadmap_idea", "created_at", "updated_at")
STATUS_PLANNING = "PLANNING"
STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_DONE = "DONE"

_EPIC_ID_PATTERN = rf"{PREFIX_PATTERN}-E\d{{{EPIC_SEQUENCE_DIGITS},}}"
_EPIC_ID_RE = re.compile(rf"^{_EPIC_ID_PATTERN}$")
_EPIC_FILE_RE = re.compile(rf"^(?P<id>{_EPIC_ID_PATTERN})-.+\.md$")
_EPIC_NUMBER_RE = re.compile(rf"^(?P<prefix>{PREFIX_PATTERN})-E(?P<number>\d+)$")
_FRONTMATTER_START = "---\n"
# Whole lines only: prose that quotes these strings (as this feature's own task does) must not match.
_STUB_NOTE_RE = re.compile(r"^>\s*Stub written by\b", re.MULTILINE)
_SKELETON_RE = re.compile(
    r"^(?:- \[ \] \[Criterion 1\]|- Command: `pytest \.\.\.`|- \[Input files/data\])\s*$",
    re.MULTILINE,
)
_TEST_STRATEGY_RE = re.compile(r"^## Test Strategy\b", re.MULTILINE)
_COMPLETED_FOLDER = TASK_FOLDERS[1]


class EpicError(ValueError):
    """An epic cannot be found or read."""


@dataclass(frozen=True)
class EpicTask:
    """A task file reduced to what the epic graph needs."""

    task_id: str
    status: str
    epic: str
    depends_on: tuple[str, ...]
    path: Path
    unplanned: bool = False


@dataclass
class EpicStatus:
    """Derived state of one epic."""

    epic_id: str
    title: str
    status: str
    ready: list[str] = field(default_factory=list)
    blocked: dict[str, list[str]] = field(default_factory=dict)
    done: list[str] = field(default_factory=list)
    unplanned: list[str] = field(default_factory=list)


def is_valid_epic_id(epic_id: str) -> bool:
    """Return whether ``epic_id`` is ``<prefix>-E<NN>`` (``fj-E01``)."""
    return bool(_EPIC_ID_RE.match(epic_id))


def epic_id_from_filename(name: str) -> str | None:
    """Return the epic ID a file name starts with, or ``None`` for other names.

    Args:
        name: File name such as ``fj-E01-team-ready.md``.

    Returns:
        ``fj-E01``; ``None`` for ``_epic-template.md`` and other names.
    """
    match = _EPIC_FILE_RE.match(name)
    return match.group("id") if match else None


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def epic_files(root: Path) -> dict[str, Path]:
    """Map epic ID to its file for every epic in ``docs/memory/epics/``.

    Args:
        root: Project root.

    Returns:
        Epic ID to path; templates and other names are skipped.
    """
    found: dict[str, Path] = {}
    for path in sorted((root / EPIC_FOLDER).glob("*.md")):
        epic_id = epic_id_from_filename(path.name)
        if epic_id is not None:
            found[epic_id] = path
    return found


def _is_unplanned(text: str) -> bool:
    """Return whether a task body is still unplanned.

    That is the case with the stub note, without a ``## Test Strategy`` section,
    or while the section texts of the ``task new`` skeleton are still in place.
    """
    if _STUB_NOTE_RE.search(text) or not _TEST_STRATEGY_RE.search(text):
        return True
    return bool(_SKELETON_RE.search(text))


def load_tasks(root: Path) -> dict[str, EpicTask]:
    """Load every task in ``active_tasks/`` and ``completed_tasks/``.

    A task in ``completed_tasks/`` counts as DONE whatever its frontmatter says.

    Args:
        root: Project root.

    Returns:
        Task ID to task. The ID is the frontmatter ``task_id``, else the file name's.
    """
    tasks: dict[str, EpicTask] = {}
    for folder in TASK_FOLDERS:
        for path in sorted((root / folder).glob("*.md")):
            name_id = task_id_from_filename(path.name)
            if name_id is None:
                continue
            text = _read(path)
            fields = read_frontmatter(text)
            task_id = fields.get("task_id", "").strip() or name_id
            status = STATUS_DONE if folder == _COMPLETED_FOLDER else fields.get("status", "").strip()
            tasks[task_id] = EpicTask(
                task_id=task_id,
                status=status,
                epic=fields.get("epic", "").strip(),
                depends_on=tuple(read_frontmatter_list(text, "depends_on")),
                path=path,
                unplanned=_is_unplanned(text),
            )
    return tasks


def _check_epic_file(path: Path) -> list[str]:
    name = path.name
    fields = read_frontmatter(_read(path))
    if not fields:
        return [f"{name}: missing YAML frontmatter (file must start with ---)"]
    errors = [f"{name}: frontmatter missing key: {key}" for key in EPIC_REQUIRED_KEYS if key not in fields]
    epic_id = fields.get("epic_id", "").strip()
    if epic_id:
        if not is_valid_epic_id(epic_id):
            errors.append(f"{name}: epic_id {epic_id!r} is not <prefix>-E<NN> (e.g. fj-E01)")
        elif epic_id_from_filename(name) not in (None, epic_id):
            errors.append(f"{name}: epic_id {epic_id} does not match the file name")
    if not read_frontmatter_list(_read(path), "tags"):
        errors.append(f"{name}: tags list empty")
    return errors


def _find_cycles(graph: dict[str, tuple[str, ...]]) -> list[list[str]]:
    """Return one path per dependency cycle, each closing on its first node."""
    cycles: list[list[str]] = []
    seen_cycles: set[frozenset[str]] = set()
    finished: set[str] = set()

    def visit(node: str, trail: list[str]) -> None:
        if node in trail:
            cycle = trail[trail.index(node):]
            key = frozenset(cycle)
            if key not in seen_cycles:
                seen_cycles.add(key)
                cycles.append([*cycle, node])
            return
        if node in finished:
            return
        for dependency in graph.get(node, ()):
            if dependency in graph:
                visit(dependency, [*trail, node])
        finished.add(node)

    for start in sorted(graph, key=task_sort_key):
        visit(start, [])
    return cycles


def _check_graph(tasks: dict[str, EpicTask], known_epics: set[str], all_ids: set[str]) -> list[str]:
    errors: list[str] = []
    for task in sorted(tasks.values(), key=lambda item: task_sort_key(item.task_id)):
        if task.epic and task.epic not in known_epics:
            errors.append(f"task {task.task_id}: epic {task.epic} has no file in {EPIC_FOLDER.as_posix()}/")
        for dependency in task.depends_on:
            if dependency not in all_ids:
                errors.append(f"task {task.task_id}: depends_on names unknown task {dependency}")
    graph = {task.task_id: task.depends_on for task in tasks.values()}
    for cycle in _find_cycles(graph):
        errors.append(f"dependency cycle: {' -> '.join(cycle)}")
    return errors


def validate_epics(root: Path, epic_file: Path | None = None) -> list[str]:
    """Validate epic files and the task dependency graph.

    Without ``epic_file``, every epic file and every task carrying ``epic`` or
    ``depends_on`` is checked. With it, only that epic and its own tasks.

    Args:
        root: Project root.
        epic_file: Optional single epic file.

    Returns:
        One message per problem; empty when the graph is valid.
    """
    known = epic_files(root)
    all_tasks = load_tasks(root)
    all_ids = set(all_tasks)
    if epic_file is None:
        errors = [message for path in known.values() for message in _check_epic_file(path)]
        scoped = {key: task for key, task in all_tasks.items() if task.epic or task.depends_on}
        return errors + _check_graph(scoped, set(known), all_ids)

    errors = _check_epic_file(epic_file)
    epic_id = epic_id_from_filename(epic_file.name)
    if epic_id is None:
        return [*errors, f"{epic_file.name}: file name is not <prefix>-E<NN>-<slug>.md"]
    scoped = {key: task for key, task in all_tasks.items() if task.epic == epic_id}
    return errors + _check_graph(scoped, {epic_id}, all_ids)


def derive_status(root: Path, epic_id: str) -> EpicStatus:
    """Derive an epic's status and its ready, blocked and done tasks.

    The epic is ``DONE`` when every task is, ``PLANNING`` when every task is
    (or there is none), else ``IN_PROGRESS``. A task is ready when it is not
    DONE and all its dependencies are; a dependency that is unknown or not
    DONE blocks it. A task that is not DONE is unplanned while its file holds
    the ``Stub written by`` note, lacks a ``## Test Strategy`` section or still
    holds the placeholder text of the ``task new`` skeleton.

    Args:
        root: Project root.
        epic_id: Epic ID such as ``fj-E01``.

    Returns:
        The derived status.

    Raises:
        EpicError: When no epic file has this ID.
    """
    known = epic_files(root)
    if epic_id not in known:
        raise EpicError(f"epic {epic_id} not found in {EPIC_FOLDER.as_posix()}/")
    title = read_frontmatter(_read(known[epic_id])).get("title", "")
    all_tasks = load_tasks(root)
    members = sorted((task for task in all_tasks.values() if task.epic == epic_id), key=lambda t: task_sort_key(t.task_id))

    result = EpicStatus(epic_id=epic_id, title=title, status=STATUS_PLANNING)
    for task in members:
        if task.status == STATUS_DONE:
            result.done.append(task.task_id)
            continue
        if task.unplanned:
            result.unplanned.append(task.task_id)
        waiting = [
            dep for dep in task.depends_on if dep not in all_tasks or all_tasks[dep].status != STATUS_DONE
        ]
        if waiting:
            result.blocked[task.task_id] = waiting
        else:
            result.ready.append(task.task_id)

    statuses = {task.status for task in members}
    if members and statuses == {STATUS_DONE}:
        result.status = STATUS_DONE
    elif statuses - {STATUS_PLANNING}:
        result.status = STATUS_IN_PROGRESS
    return result


def next_epic_id(root: Path) -> str:
    """Allocate the next ``<prefix>-E<NN>`` for the current git identity.

    Args:
        root: Project root.

    Returns:
        The next free epic ID, starting at ``<prefix>-E01``.

    Raises:
        PrefixError: When the prefix cannot be resolved.
    """
    prefix = resolve_prefix(root)
    highest = FIRST_EPIC_SEQUENCE - 1
    for epic_id in epic_files(root):
        match = _EPIC_NUMBER_RE.match(epic_id)
        if match and match.group("prefix") == prefix:
            highest = max(highest, int(match.group("number")))
    return f"{prefix}-E{highest + 1:0{EPIC_SEQUENCE_DIGITS}d}"


def format_status(result: EpicStatus) -> str:
    """Render a derived status for the terminal.

    Args:
        result: Output of :func:`derive_status`.

    Returns:
        Multi-line text: header, then ready, blocked, unplanned and done lists.
    """
    header = f"{result.epic_id} | {result.status}" + (f" | {result.title}" if result.title else "")
    blocked = "; ".join(f"{task} (waiting on {', '.join(deps)})" for task, deps in result.blocked.items())
    lines = [
        header,
        f"Ready ({len(result.ready)}): {', '.join(result.ready) or '-'}",
        f"Blocked ({len(result.blocked)}): {blocked or '-'}",
        f"Unplanned ({len(result.unplanned)}): {', '.join(result.unplanned) or '-'}",
        f"Done ({len(result.done)}): {', '.join(result.done) or '-'}",
    ]
    return "\n".join(lines)


def run_epic(action: str, epic_id: str | None, project_root: str | None) -> int:
    """CLI handler for ``spine.py epic``.

    Args:
        action: ``status`` or ``next-id``.
        epic_id: Epic ID, required by ``status``.
        project_root: Optional project root; defaults to the current directory.

    Returns:
        ``0`` after printing; ``1`` (message on stderr) on a missing argument,
        an unknown epic or an unresolvable prefix.
    """
    root = Path(project_root).resolve() if project_root else Path.cwd()
    try:
        if action == "next-id":
            print(next_epic_id(root))
            return 0
        if not epic_id:
            print("ERROR: epic id required, e.g. spine.py epic status fj-E01", file=sys.stderr)
            return 1
        print(format_status(derive_status(root, epic_id)))
    except (EpicError, PrefixError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0
