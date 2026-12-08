"""``spine.py task review``: run the Completion Gate and move a task to REVIEW.

The Completion Gate is the end of ``/spine-execute``: ``## Execution notes``
holds a dated entry (or the line ``No deviations from plan.``) and
``## Execution evidence`` names the tests executed and their results.
``completion_gate`` is public because ``task close`` (harvest) reuses it.
Standard library only, Python 3.9+.
"""

from __future__ import annotations

import re
from pathlib import Path

from spine_cli.frontmatter import set_field
from spine_cli.lifecycle import Report, load_active_task
from spine_cli.paths import resolve_project_root

STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_REVIEW = "REVIEW"
NOTES_HEADING = "## Execution notes"
EVIDENCE_HEADING = "## Execution evidence"
NO_DEVIATIONS = "No deviations from plan."
EVIDENCE_LABELS = ("Tests executed", "Test results")

_DATED_ENTRY_RE = re.compile(r"^- \d{4}-\d{2}-\d{2}\b")
_LABEL_RE = r"^\*\*{label}:?\*\*:?"
_ANY_LABEL_RE = re.compile(r"^\*\*[^*\n]+\*\*")
_PLACEHOLDER_RE = re.compile(r"^\[.*\]$")


def _section(text: str, heading: str) -> list[str] | None:
    """Return the lines under ``heading`` up to the next ``## `` heading, or ``None`` when absent."""
    lines = text.replace("\r\n", "\n").split("\n")
    start = next((i for i, line in enumerate(lines) if line.rstrip() == heading), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start + 1:end]


def _is_real(line: str) -> bool:
    """True when ``line`` holds content that is not blank or a bracketed template placeholder."""
    content = line.strip()
    if content.startswith("- "):
        content = content[2:].strip()
    content = content.strip("`").strip()
    return bool(content) and not _PLACEHOLDER_RE.match(content)


def _label_has_content(lines: list[str], label: str) -> bool:
    """True when real text follows ``**label:**`` on its line or on the lines up to the next label."""
    label_re = re.compile(_LABEL_RE.format(label=re.escape(label)), re.IGNORECASE)
    for index, line in enumerate(lines):
        match = label_re.match(line)
        if not match:
            continue
        following = []
        for later in lines[index + 1:]:
            if _ANY_LABEL_RE.match(later):
                break
            following.append(later)
        return any(_is_real(item) for item in [line[match.end():], *following])
    return False


def completion_gate(text: str) -> list[str]:
    """Check the Completion Gate of a task file.

    Args:
        text: Full task file content.

    Returns:
        The missing items, one message each; empty when the gate passes.
        Template placeholders (``[command]``, ``[passed/failed …]``) and the
        template's own mention of ``No deviations from plan.`` do not count.
    """
    missing: list[str] = []
    notes = _section(text, NOTES_HEADING)
    if notes is None:
        missing.append(f"{NOTES_HEADING} section is missing")
    elif not any(_DATED_ENTRY_RE.match(line) or line.strip() == NO_DEVIATIONS for line in notes):
        missing.append(
            f"{NOTES_HEADING}: add a dated entry (- YYYY-MM-DD — type — …) or the line `{NO_DEVIATIONS}`"
        )
    evidence = _section(text, EVIDENCE_HEADING)
    if evidence is None:
        missing.append(f"{EVIDENCE_HEADING} section is missing")
        return missing
    for label in EVIDENCE_LABELS:
        if not _label_has_content(evidence, label):
            missing.append(f"{EVIDENCE_HEADING}: `{label}` has no content")
    return missing


def review_task(root: Path, file: str, *, today: str, dry_run: bool) -> Report:
    """Run the Completion Gate and set ``status: REVIEW`` with ``updated_at``.

    Args:
        root: Project root.
        file: Task file path, absolute or relative to ``root``.
        today: ISO date for ``updated_at``.
        dry_run: Describe what would happen and write nothing.

    Returns:
        The report; ``exit_code()`` is 0 ok (also for a task already in
        ``REVIEW``), 1 blocked (nothing written), 2 warn.
    """
    report = Report(dry_run=dry_run)
    loaded = load_active_task(root, file, report)
    if loaded is None:
        return report
    path, fields = loaded
    status = fields.get("status", "").strip()
    if status == STATUS_REVIEW:
        report.say(f"{path.name}: already {STATUS_REVIEW}, nothing written")
        return report
    if status != STATUS_IN_PROGRESS:
        report.block(f"status is {status or 'missing'}: only an {STATUS_IN_PROGRESS} task goes to {STATUS_REVIEW}")
        return report
    text = path.read_bytes().decode("utf-8")
    for item in completion_gate(text):
        report.block(item)
    if report.blocked:
        return report
    updated = set_field(set_field(text, "status", STATUS_REVIEW), "updated_at", today)
    if not dry_run:
        path.write_bytes(updated.encode("utf-8"))
    verb = "would set" if dry_run else "set"
    report.say(f"{path.name}: gate passed, {verb} status {STATUS_REVIEW}, updated_at {today}")
    return report


def run_task_review(project_root: str | None, file: str, dry_run: bool, today: str) -> int:
    """CLI handler for ``spine.py task review``.

    Args:
        project_root: ``--project-root`` value, or ``None`` for the git toplevel.
        file: Positional task file.
        dry_run: ``--dry-run`` flag.
        today: ISO date for ``updated_at``.

    Returns:
        The report's exit code: 0 ok, 1 blocked, 2 warn.
    """
    root = resolve_project_root(project_root)
    report = review_task(root, file, today=today, dry_run=dry_run)
    print(report.render())
    return report.exit_code()
