"""``spine.py task start``: sync ``develop``, prepare the task branch, open execution.

One call replaces the Branch Setup of ``/spine-execute``: preconditions first,
then ``git fetch origin``, a fast-forward-only update of ``develop``, the task
branch (created from ``develop``, or switched to and merged with ``develop``,
the merge aborted on a conflict), ``status: IN_PROGRESS`` and the execution
section headings. It never stages, commits, force-moves or deletes anything.
Standard library only, Python 3.9+.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from spine_cli.frontmatter import set_field
from spine_cli.lifecycle import BASE_BRANCH, Report, load_active_task
from spine_cli.paths import resolve_project_root
from spine_cli.preflight import REMOTE, _ahead_behind, _fetch, _git
from spine_cli.task_review import EVIDENCE_HEADING, NOTES_HEADING

STATUS_PLANNING = "PLANNING"
STATUS_IN_PROGRESS = "IN_PROGRESS"
MAX_FILES_NAMED = 3
COMMIT_HINT = "commit or stash them first (/spine-commit)"
REMOTE_BASE = f"{REMOTE}/{BASE_BRANCH}"


@dataclass
class _Tree:
    """Where the work tree stands: the checked out branch (empty when detached)."""

    root: Path
    current: str


def _is_work_tree(root: Path) -> bool:
    result = _git(root, "rev-parse", "--is-inside-work-tree")
    return result.returncode == 0 and result.stdout.strip() == "true"


def _has_ref(root: Path, ref: str) -> bool:
    return _git(root, "rev-parse", "--verify", "--quiet", ref).returncode == 0


def _tracked_changes(root: Path) -> list[str]:
    """Paths (relative to the git toplevel) of tracked files with staged or unstaged changes."""
    result = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=no")
    entries = result.stdout.split("\0")
    paths: list[str] = []
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        if entry[0] in "RC" or entry[1] in "RC":
            index += 1
    return paths


def _toplevel_relative(root: Path, path: Path) -> str:
    """Return ``path`` relative to the git toplevel, in the form ``git status`` prints it."""
    top = Path(_git(root, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
    return path.resolve().relative_to(top).as_posix()


def _named(files: list[str]) -> str:
    shown = ", ".join(files[:MAX_FILES_NAMED])
    more = len(files) - MAX_FILES_NAMED
    return f"{shown} (+{more} more)" if more > 0 else shown


def _first_line(text: str) -> str:
    return next((line.strip() for line in text.splitlines() if line.strip()), "no output from git")


def _git_step(tree: _Tree, report: Report, what: str, *args: str) -> bool:
    """Run a git command that changes the tree; block with its first error line on failure."""
    result = _git(tree.root, *args)
    if result.returncode != 0:
        report.block(f"{what} failed: {_first_line(result.stderr or result.stdout)}")
        return False
    return True


def _checkout(tree: _Tree, report: Report, branch: str, *extra: str) -> bool:
    if not _git_step(tree, report, f"git checkout {branch}", "checkout", "-q", *extra, branch):
        return False
    tree.current = branch
    return True


def _sync_develop(tree: _Tree, report: Report) -> bool:
    """Fetch and fast-forward ``develop``; return False when the verb must stop."""
    root = tree.root
    if not _has_ref(root, f"refs/heads/{BASE_BRANCH}"):
        report.block(f"no local {BASE_BRANCH} branch: create it from {REMOTE_BASE} first")
        return False
    fetched = False
    if report.dry_run:
        report.say("fetch: skipped (dry run), comparing with the last fetched refs")
    elif _fetch(root):
        fetched = True
        report.say(f"fetch: {REMOTE} ok")
    else:
        report.warn(f"offline or no `{REMOTE}`: continuing on the local {BASE_BRANCH}")
    if not (fetched or report.dry_run):
        return True
    counts = _ahead_behind(root, REMOTE_BASE, left=BASE_BRANCH)
    if counts is None:
        report.say(f"{BASE_BRANCH}: {REMOTE_BASE} not found, nothing to sync")
        return True
    ahead, behind = counts
    if ahead and behind:
        report.block(
            f"{BASE_BRANCH} diverged from {REMOTE_BASE} ({ahead} ahead, {behind} behind): "
            f"reconcile it first, e.g. `git merge {REMOTE_BASE}`"
        )
        return False
    if not behind:
        report.say(f"{BASE_BRANCH}: up to date with {REMOTE_BASE}")
        return True
    if report.dry_run:
        report.say(f"would fast-forward {BASE_BRANCH} by {behind} commit(s)")
        return True
    if tree.current != BASE_BRANCH and not _checkout(tree, report, BASE_BRANCH):
        return False
    if not _git_step(tree, report, "git pull --ff-only", "pull", "--ff-only", REMOTE, BASE_BRANCH):
        return False
    report.say(f"{BASE_BRANCH}: fast-forwarded {behind} commit(s)")
    return True


def _setup_branch(tree: _Tree, report: Report, branch: str) -> bool:
    """Create the task branch from ``develop``, or switch to it and merge ``develop``."""
    root = tree.root
    local = _has_ref(root, f"refs/heads/{branch}")
    if not local and not _has_ref(root, f"refs/remotes/{REMOTE}/{branch}"):
        if report.dry_run:
            report.say(f"would create {branch} from {BASE_BRANCH}")
            return True
        if not _git_step(tree, report, f"git checkout -b {branch}", "checkout", "-q", "-b", branch, BASE_BRANCH):
            return False
        tree.current = branch
        report.say(f"branch: {branch} created from {BASE_BRANCH}")
        return True
    if tree.current != branch:
        if report.dry_run:
            report.say(f"would switch to {branch}")
        elif not _checkout(tree, report, branch):
            return False
    ref = branch if (local or not report.dry_run) else f"{REMOTE}/{branch}"
    count = _git(root, "rev-list", "--count", f"{ref}..{BASE_BRANCH}").stdout.strip()
    behind = int(count) if count.isdigit() else 0
    if not behind:
        report.say(f"branch: {branch} already contains {BASE_BRANCH}")
        return True
    if report.dry_run:
        report.say(f"would merge {BASE_BRANCH} into {branch} ({behind} commit(s))")
        return True
    merged = _git(root, "merge", "--no-edit", BASE_BRANCH)
    if merged.returncode != 0:
        _git(root, "merge", "--abort")
        report.block(
            f"conflict merging {BASE_BRANCH} into {branch}, tree restored: "
            f"resolve it with `git merge {BASE_BRANCH}`"
        )
        return False
    report.say(f"branch: {branch} merged {BASE_BRANCH} ({behind} commit(s))")
    return True


def _has_heading(text: str, heading: str) -> bool:
    return bool(re.search(rf"^{re.escape(heading)}[ \t]*\r?$", text, flags=re.MULTILINE))


def _open_execution(path: Path, status: str, today: str, report: Report) -> None:
    """Set ``IN_PROGRESS`` (from ``PLANNING``) and add the missing execution headings."""
    text = path.read_bytes().decode("utf-8")
    updated = text
    if status == STATUS_PLANNING:
        updated = set_field(set_field(updated, "status", STATUS_IN_PROGRESS), "updated_at", today)
    eol = "\r\n" if "\r\n" in text else "\n"
    for heading in (NOTES_HEADING, EVIDENCE_HEADING):
        if not _has_heading(updated, heading):
            if not updated.endswith("\n"):
                updated += eol
            updated += f"{eol}{heading}{eol}"
    if updated == text:
        report.say(f"{path.name}: already {STATUS_IN_PROGRESS} with execution sections")
        return
    if not report.dry_run:
        path.write_bytes(updated.encode("utf-8"))
    verb = "would set" if report.dry_run else "set"
    report.say(f"{path.name}: {verb} status {STATUS_IN_PROGRESS}, execution sections ready")


def start_task(root: Path, file: str, *, today: str, dry_run: bool) -> Report:
    """Prepare the task branch and open execution of an open task.

    Args:
        root: Project root.
        file: Task file path, absolute or relative to ``root``.
        today: ISO date for ``updated_at`` when the task leaves ``PLANNING``.
        dry_run: Describe what would happen; no fetch, checkout, merge or write.

    Returns:
        The report; ``exit_code()`` is 0 ok, 1 blocked (nothing changed),
        2 warn (offline, or uncommitted work on the task branch).
    """
    report = Report(dry_run=dry_run)
    loaded = load_active_task(root, file, report)
    if loaded is None:
        return report
    path, fields = loaded
    status, branch = fields.get("status", "").strip(), fields["branch"].strip()
    if status not in (STATUS_PLANNING, STATUS_IN_PROGRESS):
        report.block(
            f"status is {status or 'missing'}: a REVIEW task is harvested "
            f"(or reopened by hand with status: {STATUS_IN_PROGRESS}), a DONE task is closed"
        )
        return report
    if not _is_work_tree(root):
        report.block(f"{root} is not inside a git work tree")
        return report

    tree = _Tree(root, _git(root, "branch", "--show-current").stdout.strip())
    tracked = _tracked_changes(root)
    task_file = _toplevel_relative(root, path)
    others = [name for name in tracked if name != task_file]
    on_branch = tree.current == branch
    if not on_branch and tracked:
        report.block(f"uncommitted changes in tracked files ({_named(tracked)}): {COMMIT_HINT}")
        return report

    if on_branch and others:
        report.warn(
            f"uncommitted work on {branch} ({_named(others)}): {BASE_BRANCH} not synced, "
            "status and sections ensured"
        )
    elif on_branch and tracked:
        report.say(f"on {branch}, sync skipped (only the task file changed)")
    elif not (_sync_develop(tree, report) and _setup_branch(tree, report, branch)):
        return report
    _open_execution(path, status, today, report)
    return report


def run_task_start(project_root: str | None, file: str, dry_run: bool, today: str) -> int:
    """CLI handler for ``spine.py task start``.

    Args:
        project_root: ``--project-root`` value, or ``None`` for the git toplevel.
        file: Positional task file.
        dry_run: ``--dry-run`` flag.
        today: ISO date for ``updated_at``.

    Returns:
        The report's exit code: 0 ok, 1 blocked, 2 warn.
    """
    root = resolve_project_root(project_root)
    report = start_task(root, file, today=today, dry_run=dry_run)
    print(report.render())
    return report.exit_code()
