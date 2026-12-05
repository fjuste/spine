"""Shared report and exit codes of the lifecycle verbs (``spine.py task new|start|close|ship``).

Every verb prints a short report and exits with the ``preflight`` codes: ``0``
ok, ``1`` blocked (nothing changed, the reason is printed), ``2`` warn (the work
was done, something needs a look). ``--dry-run`` prints what would happen and
writes nothing. Standard library only, Python 3.9+.
"""

from __future__ import annotations

import contextlib
import io
from dataclasses import dataclass, field
from pathlib import Path

from spine_cli.memory import read_frontmatter, read_text
from spine_cli.preflight import EXIT_BLOCKED, EXIT_OK, EXIT_WARN
from spine_cli.task_ids import TASK_FILE_RE

ACTIVE_FOLDER = Path("docs/memory/active_tasks")
COMPLETED_FOLDER = Path("docs/memory/completed_tasks")
BASE_BRANCH = "develop"
FEATURE_PREFIX = "feature/"
MAX_REPORT_LINES = 10
MAX_VALIDATION_ERRORS_SHOWN = 3
ERROR_PREFIX = "ERROR: "
DRY_RUN_HEADER = "[DRY-RUN] nothing is written"
BLOCKED_PREFIX = "BLOCKED: "
WARN_PREFIX = "WARN: "


@dataclass
class Report:
    """What a lifecycle verb did, said and could not do.

    Attributes:
        lines: Plain status lines, in the order they happened.
        blocked: Reasons the verb stopped; any entry makes the exit code ``1``.
        warnings: Things that need a look; they make the exit code ``2``.
        dry_run: True when the verb only describes what it would do.
    """

    lines: list[str] = field(default_factory=list)
    blocked: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dry_run: bool = False

    def say(self, line: str) -> None:
        """Add a status line."""
        self.lines.append(line)

    def block(self, reason: str) -> None:
        """Record a reason the verb must stop."""
        self.blocked.append(reason)

    def warn(self, message: str) -> None:
        """Record something that needs a look but does not stop the verb."""
        self.warnings.append(message)

    def exit_code(self) -> int:
        """Return ``1`` when blocked, ``2`` when only warnings were recorded, else ``0``."""
        if self.blocked:
            return EXIT_BLOCKED
        if self.warnings:
            return EXIT_WARN
        return EXIT_OK

    def render(self) -> str:
        """Render at most ``MAX_REPORT_LINES`` lines.

        Problem lines (``BLOCKED:``, ``WARN:``) always survive; plain status
        lines are dropped from the end when the cap is reached.

        Returns:
            The report text without a trailing newline.
        """
        head = [DRY_RUN_HEADER] if self.dry_run else []
        problems = [f"{BLOCKED_PREFIX}{item}" for item in self.blocked]
        problems += [f"{WARN_PREFIX}{item}" for item in self.warnings]
        room = max(MAX_REPORT_LINES - len(head) - len(problems), 0)
        return "\n".join((head + self.lines[:room] + problems)[:MAX_REPORT_LINES])


def _resolve_task_path(root: Path, file: str) -> Path:
    """Resolve ``file`` against ``root`` first, then the current directory."""
    given = Path(file)
    if given.is_absolute():
        return given
    return root / given if (root / given).exists() else given


def resolve_task_path(root: Path, file: str) -> tuple[Path, bool]:
    """Resolve a task file, mapping an ``active_tasks/`` path to its closed copy.

    ``/spine-harvest`` keeps passing the original ``active_tasks/`` path after
    ``task close`` moved the file, so the verbs that act on a closed task accept
    both paths.

    Args:
        root: Project root.
        file: Task file path, absolute or relative to ``root``.

    Returns:
        The path to read and whether it sits in ``completed_tasks/``: the given
        file when it is already there, the ``completed_tasks/`` copy when the
        given file no longer exists, else the given path with ``False``.
    """
    given = _resolve_task_path(root, file)
    closed_dir = (root / COMPLETED_FOLDER).resolve()
    moved = root / COMPLETED_FOLDER / given.name
    if given.is_file() and given.resolve().parent == closed_dir:
        return given, True
    if not given.is_file() and moved.is_file():
        return moved, True
    return given, False


def _validation_errors(path: Path) -> list[str]:
    """Return the messages ``spine_validate.py task`` reports as errors for ``path``."""
    import spine_validate

    captured = io.StringIO()
    with contextlib.redirect_stderr(captured):
        spine_validate.validate_task(path)
    return [
        line[len(ERROR_PREFIX):]
        for line in captured.getvalue().splitlines()
        if line.startswith(ERROR_PREFIX)
    ]


def check_gitflow(fields: dict[str, str], report: Report) -> None:
    """Block when a task's ``base`` or ``branch`` break the GitFlow convention.

    Args:
        fields: Task frontmatter fields.
        report: Report that receives the blocking reasons.
    """
    base, branch = fields.get("base", "").strip(), fields.get("branch", "").strip()
    if base != BASE_BRANCH:
        report.block(f"base is {base!r}: GitFlow requires {BASE_BRANCH!r}; fix the plan")
    if not branch.startswith(FEATURE_PREFIX) or branch == FEATURE_PREFIX:
        report.block(f"branch is {branch!r}: GitFlow requires {FEATURE_PREFIX}<task_id>-<name>; fix the plan")


def load_active_task(root: Path, file: str, report: Report) -> tuple[Path, dict[str, str]] | None:
    """Check ``file`` is a valid open task and return its path and frontmatter.

    Shared precondition of the lifecycle verbs that act on an existing task
    (``task start``, ``task review``, ``task close``). Every reason it fails is
    recorded on ``report`` as a blocking reason; nothing is written.

    Args:
        root: Project root.
        file: Task file path, absolute or relative to ``root``.
        report: Report that receives the blocking reasons.

    Returns:
        The resolved path and the frontmatter fields, or ``None`` when blocked.
    """
    path = _resolve_task_path(root, file)
    if not path.is_file():
        report.block(f"task file not found: {file}")
        return None
    active = (root / ACTIVE_FOLDER).resolve()
    if path.resolve().parent != active or not TASK_FILE_RE.match(path.name):
        report.block(f"{file} is not a task file under {ACTIVE_FOLDER.as_posix()}/")
        return None
    errors = _validation_errors(path)
    if errors:
        shown = errors[:MAX_VALIDATION_ERRORS_SHOWN]
        more = len(errors) - len(shown)
        suffix = f" (+{more} more)" if more else ""
        report.block(f"{path.name} fails spine_validate.py task: {'; '.join(shown)}{suffix}")
        return None
    fields = read_frontmatter(read_text(path))
    check_gitflow(fields, report)
    return None if report.blocked else (path, fields)
