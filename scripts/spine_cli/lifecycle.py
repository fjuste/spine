"""Shared report and exit codes of the lifecycle verbs (``spine.py task new|start|close|ship``).

Every verb prints a short report and exits with the ``preflight`` codes: ``0``
ok, ``1`` blocked (nothing changed, the reason is printed), ``2`` warn (the work
was done, something needs a look). ``--dry-run`` prints what would happen and
writes nothing. Standard library only, Python 3.9+.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from spine_cli.preflight import EXIT_BLOCKED, EXIT_OK, EXIT_WARN

MAX_REPORT_LINES = 10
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
