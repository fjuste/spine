"""``spine.py task ship``: the mechanical half of ``/spine-harvest`` Part B.

One call takes a closed task (``task close`` ran, the model filled the delivery
markers) from the task branch into ``develop``: regenerate the ledger indexes,
gate the delivery, commit the whole tree, sync ``develop`` with ``origin``
(fast-forward only), merge the branch and delete it. Every precondition is
checked before the first write. A stop leaves a clean tree, and a re-run resumes
(on the branch with or without the delivery commit, or on ``develop``). The verb
only reads from the remote and never moves a ref there, rewrites history, skips
a hook or deletes an unmerged branch. Standard library only, Python 3.9+.
"""

from __future__ import annotations

import contextlib
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from spine_cli import memory
from spine_cli.lifecycle import (
    BASE_BRANCH,
    COMPLETED_FOLDER,
    ERROR_PREFIX,
    MAX_VALIDATION_ERRORS_SHOWN,
    Report,
    _validation_errors,
    check_gitflow,
    resolve_task_path,
)
from spine_cli.memory import LEDGER_DIR, LEDGER_FOLDERS, MEMORY_DIR, read_frontmatter, read_text
from spine_cli.paths import resolve_project_root
from spine_cli.preflight import REMOTE, _ahead_behind, _fetch, _git
from spine_cli.task_close import (
    DELIVERIES_FOLDER,
    DELIVERY_SUMMARY_HEADING,
    FILL_IN_MARKER,
    STATUS_DONE,
    find_delivery_entry,
)
from spine_cli.task_start import (
    REMOTE_BASE,
    _checkout,
    _first_line,
    _git_step,
    _has_ref,
    _is_work_tree,
    _named,
    _toplevel_relative,
    _tracked_changes,
    _Tree,
)

MAX_HOOK_LINES_SHOWN = 4
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
H2_PREFIX = "## "
STATUS_FLAGS_WIDTH = 3


@dataclass
class _Ship:
    """What ``ship_task`` works on: the closed task and where the work tree stands.

    ``at_tip`` marks a resume on ``develop`` before the merge: the closed task and
    its delivery entry then live only on the branch tip, and ``path`` is the
    stale ``active_tasks/`` copy.
    """

    root: Path
    path: Path
    stem: str
    branch: str
    entry: Path | None
    current: str
    merged: bool = False
    at_tip: bool = False

    @property
    def on_branch(self) -> bool:
        """True when the task branch is checked out (the full run)."""
        return self.current == self.branch


# --- marker detection --------------------------------------------------------


def _prose_lines(text: str) -> Iterator[tuple[str, bool]]:
    """Yield each line outside fenced code blocks, with ``True`` when it opens a section outside a fence."""
    fence = ""
    for line in text.splitlines():
        found = FENCE_RE.match(line)
        if found:
            if not fence:
                fence = found.group(1)[0]
            elif found.group(1)[0] == fence:
                fence = ""
            continue
        if not fence:
            yield line, line.startswith(H2_PREFIX)


def _has_marker(lines: Iterator[str] | list[str]) -> bool:
    return any(FILL_IN_MARKER in CODE_SPAN_RE.sub("", line) for line in lines)


def entry_has_marker(text: str) -> bool:
    """True when a delivery entry (frontmatter included) still holds a bare ``[Fill in`` marker.

    Markers inside fenced blocks and inline code spans are quoted, not unfilled.

    Args:
        text: The entry file content.

    Returns:
        Whether an unfilled marker remains.
    """
    return _has_marker([line for line, _ in _prose_lines(text)])


def summary_has_marker(text: str) -> bool:
    """True when the task's ``## Delivery summary`` section holds a bare ``[Fill in`` marker.

    Only that section counts; markers elsewhere in the task, in fenced blocks
    or in inline code spans do not.

    Args:
        text: The task file content.

    Returns:
        Whether an unfilled marker remains in the section.
    """
    inside = False
    section: list[str] = []
    for line, is_heading in _prose_lines(text):
        if is_heading:
            inside = line.rstrip() == DELIVERY_SUMMARY_HEADING
        elif inside:
            section.append(line)
    return _has_marker(section)


# --- preconditions -----------------------------------------------------------


def _is_ancestor(root: Path, ref: str, of: str) -> bool:
    return _git(root, "merge-base", "--is-ancestor", ref, of).returncode == 0


def _pending(root: Path) -> list[str]:
    """Paths ``git add -A`` would stage: tracked changes and untracked files, renames as their new path."""
    entries = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout.split("\0")
    paths: list[str] = []
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < STATUS_FLAGS_WIDTH + 1:
            continue
        paths.append(entry[STATUS_FLAGS_WIDTH:])
        if entry[0] in "RC" or entry[1] in "RC":
            index += 1
    return paths


def would_stage(root: Path) -> list[str]:
    """List the files ``git add -A`` would stage right now (the dry run's payload).

    Args:
        root: Project root.

    Returns:
        Paths relative to the git toplevel, empty outside a work tree.
    """
    return _pending(root)


def _closed_fields(path: Path, report: Report) -> dict[str, str] | None:
    """Validate a ``completed_tasks/`` task and return its fields; ``None`` when blocked."""
    errors = _validation_errors(path)
    if errors:
        report.block(f"{path.name} fails spine_validate.py task: {'; '.join(errors[:MAX_VALIDATION_ERRORS_SHOWN])}")
        return None
    fields = read_frontmatter(read_text(path))
    status = fields.get("status", "").strip()
    if status != STATUS_DONE:
        report.block(f"status is {status or 'missing'} in completed_tasks/: expected {STATUS_DONE}")
    return fields


def _check_preconditions(root: Path, file: str, report: Report) -> _Ship | None:
    """Record every reason the verb must stop; no write happens while any is recorded."""
    if not _is_work_tree(root):
        report.block(f"{root} is not inside a git work tree")
        return None
    path, closed = resolve_task_path(root, file)
    current = _git(root, "branch", "--show-current").stdout.strip()
    at_tip = not closed and path.is_file() and current == BASE_BRANCH
    if at_tip:
        fields: dict[str, str] | None = read_frontmatter(read_text(path))
    elif closed:
        fields = _closed_fields(path, report)
    else:
        report.block(f"{path.name} is not closed: run `spine.py task close {file}` first" if path.is_file() else f"task file not found: {file}")
        return None
    if fields is None:
        return None
    check_gitflow(fields, report)
    if report.blocked:
        return None
    ship = _Ship(root, path, path.stem, fields["branch"].strip(), None, current, at_tip=at_tip)
    if not at_tip:
        ship.entry = find_delivery_entry(root, path.stem)
        if ship.entry is None:
            report.block(f"no delivery entry for {path.stem} in ledger/deliveries/: run `spine.py task close` first")
    if current not in (ship.branch, BASE_BRANCH):
        report.block(f"on branch {current or 'HEAD (detached)'}: switch to {ship.branch} (or {BASE_BRANCH} to resume a stopped ship)")
    elif current == BASE_BRANCH:
        _check_resume_state(ship, report)
    return None if report.blocked else ship


def _check_tip(ship: _Ship, report: Report) -> None:
    """Resume on ``develop``: the closed task and its delivery entry must be at the branch tip."""
    root, branch = ship.root, ship.branch
    relative = f"{COMPLETED_FOLDER.as_posix()}/{ship.path.name}"
    shown = _git(root, "show", f"{branch}:{relative}")
    if shown.returncode != 0:
        report.block(f"{branch} holds no {relative}: run `spine.py task close` on it first")
        return
    status = read_frontmatter(shown.stdout).get("status", "").strip()
    if status != STATUS_DONE:
        report.block(f"status is {status or 'missing'} in {relative} on {branch}: expected {STATUS_DONE}")
    folder = DELIVERIES_FOLDER.as_posix()
    names = _git(root, "ls-tree", "--name-only", branch, f"{folder}/").stdout.split()
    for name in names:
        if name.endswith("INDEX.md") or Path(name).name.startswith("_") or not name.endswith(".md"):
            continue
        if read_frontmatter(_git(root, "show", f"{branch}:{name}").stdout).get("task", "").strip() == ship.stem:
            return
    report.block(f"no delivery entry for {ship.stem} on {branch}: run `spine.py task close` first")


def _check_resume_state(ship: _Ship, report: Report) -> None:
    """On ``develop``: block on tracked changes; with the branch gone, block unless the ship already finished."""
    root = ship.root
    tracked = _tracked_changes(root)
    if tracked:
        report.block(f"uncommitted tracked changes on {BASE_BRANCH} ({_named(tracked)}): commit or stash them first")
        return
    has_branch = _has_ref(root, f"refs/heads/{ship.branch}")
    if ship.at_tip:
        if has_branch:
            _check_tip(ship, report)
        else:
            report.block(f"branch {ship.branch} is gone and {ship.stem} is not closed in {BASE_BRANCH}: not shipped, restore the branch")
        return
    if has_branch:
        ship.merged = _is_ancestor(root, ship.branch, BASE_BRANCH)
        return
    in_head = _git(root, "cat-file", "-e", f"HEAD:{_toplevel_relative(root, ship.path)}").returncode == 0
    left = _pending(root)
    if not in_head:
        report.block(f"branch {ship.branch} is gone and {ship.path.name} is not in {BASE_BRANCH}: not shipped, restore the branch")
    elif left:
        report.block(f"{ship.path.name} is already in {BASE_BRANCH} but the work tree is not clean ({_named(left)})")


# --- index and gate ----------------------------------------------------------


def _stale_indexes(root: Path) -> list[str]:
    memory_dir = root / MEMORY_DIR
    stale: list[str] = []
    for folder in LEDGER_FOLDERS:
        path = memory.index_path(memory_dir, folder)
        if not path.parent.is_dir():
            continue
        content = memory.render_index(folder, memory.collect_entries(memory_dir, folder))
        if not path.is_file() or read_text(path) != content:
            stale.append(f"{LEDGER_DIR}/{folder}")
    return stale


def _validator_errors(root: Path) -> list[str]:
    """Return the ``ERROR:`` messages ``spine_validate.py memory`` prints; warnings never block."""
    import spine_validate

    captured = io.StringIO()
    with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
        spine_validate.validate_memory(root, spine_validate.Report())
    return [
        line[len(ERROR_PREFIX):]
        for line in captured.getvalue().splitlines()
        if line.startswith(ERROR_PREFIX)
    ]


def _gate(ship: _Ship, report: Report) -> bool:
    """Block on unfilled markers and memory validator errors; return False when blocked."""
    root = ship.root
    if ship.entry is not None and entry_has_marker(read_text(ship.entry)):
        report.block(f"{ship.entry.relative_to(root).as_posix()} still has {FILL_IN_MARKER} markers: fill them in")
    if summary_has_marker(read_text(ship.path)):
        report.block(
            f"{ship.path.relative_to(root).as_posix()} {DELIVERY_SUMMARY_HEADING} "
            f"still has {FILL_IN_MARKER} markers: fill them in"
        )
    errors = _validator_errors(root)
    shown = errors[:MAX_VALIDATION_ERRORS_SHOWN]
    for message in shown:
        report.block(f"spine_validate.py memory: {message}")
    if len(errors) > len(shown):
        report.block(f"spine_validate.py memory: +{len(errors) - len(shown)} more error(s)")
    if report.blocked:
        return False
    report.say("gate: delivery filled, memory validator has no errors")
    return True


def _needs_message(ship: _Ship, message: str | None, report: Report) -> bool:
    """Block before any write when a commit is certain (pending files or stale indexes) and ``-m`` is missing."""
    if message:
        return False
    pending = _pending(ship.root)
    if not pending and not _stale_indexes(ship.root):
        return False
    count = f"{len(pending)} file(s)" if pending else "regenerated indexes"
    report.block(f"{count} to commit but no message: pass -m \"<type>: <subject>\"")
    return True


def _index_and_gate(ship: _Ship, report: Report) -> bool:
    if report.dry_run:
        stale = _stale_indexes(ship.root)
        report.say(f"indexes: {len(stale)} stale, would regenerate" if stale else "indexes: up to date")
    else:
        report.say(f"indexes: {len(memory.write_indexes(ship.root))} regenerated")
    return _gate(ship, report)


# --- commit ------------------------------------------------------------------


def _commit(ship: _Ship, message: str | None, report: Report) -> bool:
    """Stage everything and commit through the hooks; nothing to commit is not an error."""
    root = ship.root
    pending = _pending(root)
    if not pending:
        report.say("commit: nothing to commit, continuing")
        return True
    if not message:
        report.block(f"{len(pending)} file(s) to commit but no message: pass -m \"<type>: <subject>\"")
        return False
    if report.dry_run:
        report.say(f"commit: would stage {len(pending)} file(s) and commit")
        return True
    _git(root, "add", "-A")
    staged = len(_git(root, "diff", "--cached", "--name-only").stdout.split())
    result = _git(root, "commit", "-m", message)
    if result.returncode != 0:
        lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
        report.block("git commit was rejected (pre-commit hook?): fix the files below, then run task ship again")
        for line in lines[:MAX_HOOK_LINES_SHOWN]:
            report.block(line.strip())
        return False
    report.say(f"commit: {staged} file(s) staged and committed")
    return True


# --- sync --------------------------------------------------------------------


def _behind_refs(ship: _Ship, remote_known: bool) -> list[str]:
    refs = [BASE_BRANCH]
    if remote_known and _has_ref(ship.root, f"refs/remotes/{REMOTE}/{BASE_BRANCH}"):
        refs.append(REMOTE_BASE)
    return refs


def _sync(ship: _Ship, tree: _Tree, report: Report) -> bool:
    """Fetch, stop on a diverged ``develop`` or a branch behind it, then fast-forward ``develop``."""
    root, branch = ship.root, ship.branch
    fetched = False
    if report.dry_run:
        report.say("fetch: skipped (dry run), comparing with the last fetched refs")
    elif _fetch(root):
        fetched = True
        report.say(f"fetch: {REMOTE} ok")
    else:
        report.warn(f"offline or no `{REMOTE}`: shipping against the local {BASE_BRANCH}")
    remote_known = fetched or report.dry_run
    counts = _ahead_behind(root, REMOTE_BASE, left=BASE_BRANCH) if remote_known else None
    if counts and counts[0] and counts[1]:
        report.block(
            f"{BASE_BRANCH} diverged from {REMOTE_BASE} ({counts[0]} ahead, {counts[1]} behind): "
            f"reconcile it first with `git merge {REMOTE_BASE}` on {BASE_BRANCH}, then run task ship again"
        )
        return False
    if not ship.merged:
        for ref in _behind_refs(ship, remote_known):
            behind = _ahead_behind(root, ref, left=branch)
            if behind and behind[1]:
                report.block(
                    f"{branch} is behind {ref} by {behind[1]}: `git merge {ref}` on {branch}, "
                    "re-run the tests, then run task ship again"
                )
                return False
    behind_remote = counts[1] if counts else 0
    if report.dry_run:
        report.say(f"{BASE_BRANCH}: would fast-forward by {behind_remote} commit(s)" if behind_remote else f"{BASE_BRANCH}: no fast-forward needed")
        return True
    if tree.current != BASE_BRANCH and not _checkout(tree, report, BASE_BRANCH):
        return False
    if behind_remote:
        if not _git_step(tree, report, "git pull --ff-only", "pull", "--ff-only", REMOTE, BASE_BRANCH):
            return False
        report.say(f"{BASE_BRANCH}: fast-forwarded {behind_remote} commit(s)")
    return True


# --- merge and cleanup -------------------------------------------------------


def _merge(ship: _Ship, report: Report) -> bool:
    root, branch = ship.root, ship.branch
    if ship.merged:
        report.say(f"merge: {branch} already in {BASE_BRANCH}")
        return True
    if report.dry_run:
        report.say(f"merge: would merge {branch} into {BASE_BRANCH}")
        return True
    result = _git(root, "merge", "--no-edit", branch)
    if result.returncode == 0:
        report.say(f"merge: {branch} merged into {BASE_BRANCH}")
        return True
    detail = _first_line(result.stderr or result.stdout)
    if _git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0:
        _git(root, "merge", "--abort")
    report.block(f"git merge {branch} failed, tree restored: {detail}")
    return False


def _delete_branch(ship: _Ship, report: Report) -> None:
    root, branch = ship.root, ship.branch
    if report.dry_run:
        report.say(f"branch: would delete {branch}")
    elif not _is_ancestor(root, branch, BASE_BRANCH):
        report.warn(f"{branch} is not merged into {BASE_BRANCH}: kept")
    elif _git(root, "branch", "-d", branch).returncode == 0:
        report.say(f"branch: {branch} deleted")
    else:
        report.warn(f"git branch -d {branch} failed: kept")


def _final_state(root: Path, report: Report) -> None:
    current = _git(root, "branch", "--show-current").stdout.strip()
    left = _pending(root)
    if current != BASE_BRANCH:
        report.warn(f"ended on {current or 'a detached HEAD'}, not {BASE_BRANCH}")
    if left:
        report.warn(f"work tree not clean after the merge: {_named(left)}")
    if current == BASE_BRANCH and not left:
        report.say(f"final: on {BASE_BRANCH}, work tree clean")


def ship_task(root: Path, file: str, *, message: str | None, dry_run: bool) -> Report:
    """Commit, sync and merge a closed task into ``develop``, then delete its branch.

    Args:
        root: Project root.
        file: Task file path (``active_tasks/`` or ``completed_tasks/``), absolute
            or relative to ``root``.
        message: Conventional Commits message; required only when a commit is needed.
        dry_run: Describe what would happen; no fetch, write, stage, commit,
            checkout, merge or delete.

    Returns:
        The report; ``exit_code()`` is 0 shipped (also a re-run of a finished
        ship), 1 blocked (resumable by a re-run), 2 shipped with a warning.
    """
    report = Report(dry_run=dry_run)
    ship = _check_preconditions(root, file, report)
    if ship is None:
        return report
    if not ship.on_branch and not _has_ref(root, f"refs/heads/{ship.branch}"):
        report.say(f"{ship.path.name} is already in {BASE_BRANCH}: nothing to ship")
        return report
    report.say(f"ship: {ship.branch} → {BASE_BRANCH}")
    if ship.on_branch and (
        _needs_message(ship, message, report)
        or not (_index_and_gate(ship, report) and _commit(ship, message, report))
    ):
        return report
    tree = _Tree(root, ship.current)
    if (ship.on_branch or not ship.merged) and not _sync(ship, tree, report):
        return report
    if not _merge(ship, report):
        return report
    _delete_branch(ship, report)
    if not dry_run:
        _final_state(root, report)
    return report


def run_task_ship(project_root: str | None, file: str, message: str | None, dry_run: bool) -> int:
    """CLI handler for ``spine.py task ship``.

    Args:
        project_root: ``--project-root`` value, or ``None`` for the git toplevel.
        file: Positional task file.
        message: ``-m`` commit message, or ``None``.
        dry_run: ``--dry-run`` flag; also lists the files ``git add -A`` would stage.

    Returns:
        The report's exit code: 0 ok, 1 blocked, 2 warn.
    """
    root = resolve_project_root(project_root)
    report = ship_task(root, file, message=message, dry_run=dry_run)
    print(report.render())
    if dry_run:
        for path in would_stage(root):
            print(path)
    return report.exit_code()
