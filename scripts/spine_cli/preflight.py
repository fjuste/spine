"""Preflight sync check (``spine.py preflight``).

Fetches ``origin`` and reports whether the current branch is behind its upstream
or the task base, so ``/spine-*`` commands never work on a stale base. Nothing is
written. Standard library only, Python 3.9+.

Exit codes: ``0`` clean, ``1`` blocked (behind), ``2`` warn (offline, branch
mismatch, not a git work tree).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from spine_cli.brief import read_git_state
from spine_cli.log import SpineExit
from spine_cli.memory import read_frontmatter, read_text
from spine_cli.paths import resolve_project_root

EXIT_OK = 0
EXIT_BLOCKED = 1
EXIT_WARN = 2
FETCH_TIMEOUT_SECONDS = 20
DEFAULT_BASE = "develop"
REMOTE = "origin"


def _git(root: Path, *args: str, timeout: int | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _fetch(root: Path) -> bool:
    """Run ``git fetch origin``; return False when it fails or times out."""
    try:
        return _git(root, "fetch", REMOTE, timeout=FETCH_TIMEOUT_SECONDS).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def _ahead_behind(root: Path, ref: str, left: str = "HEAD") -> tuple[int, int] | None:
    """Commits ``left`` (default HEAD) is ahead of and behind ``ref``, or None when a ref is unknown."""
    result = _git(root, "rev-list", "--left-right", "--count", f"{left}...{ref}")
    if result.returncode != 0:
        return None
    ahead, behind = result.stdout.split()
    return int(ahead), int(behind)


def _upstream(root: Path) -> str | None:
    result = _git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    return result.stdout.strip() if result.returncode == 0 else None


def _task_fields(root: Path, task: str) -> dict[str, str] | None:
    path = Path(task)
    if not path.is_absolute() and not path.is_file():
        path = root / task
    if not path.is_file():
        return None
    return read_frontmatter(read_text(path))


def _divergence_line(label: str, ref: str, counts: tuple[int, int] | None) -> str:
    if counts is None:
        return f"{label}: {ref} not found locally"
    return f"{label}: {counts[0]} ahead / {counts[1]} behind ({ref})"


def run_preflight(project_root: str | None, task: str | None, fetch: bool) -> int:
    """Run ``spine.py preflight``.

    Args:
        project_root: ``--project-root`` value, or None for the git toplevel.
        task: Optional task file path whose ``branch`` and ``base`` frontmatter is checked.
        fetch: When False, skip ``git fetch`` (``--no-fetch``).

    Returns:
        ``0`` clean, ``1`` blocked, ``2`` warn.
    """
    try:
        root = resolve_project_root(project_root)
    except SpineExit as exc:
        return exc.code
    state = read_git_state(root)
    if state is None:
        print(f"WARN: {root} is not inside a git work tree; preflight skipped.")
        return EXIT_WARN

    fields: dict[str, str] = {}
    if task:
        loaded = _task_fields(root, task)
        if loaded is None:
            print(f"WARN: task file not found: {task}")
            return EXIT_WARN
        fields = loaded
    base = fields.get("base") or DEFAULT_BASE
    task_branch = fields.get("branch", "")
    branch = state.branch or "detached HEAD"

    blocked: list[str] = []
    warnings: list[str] = []
    lines = [f"branch: {branch} · {state.changes} uncommitted change{'' if state.changes == 1 else 's'}"]

    if not fetch:
        lines.append("fetch: skipped (--no-fetch)")
    elif _fetch(root):
        lines.append(f"fetch: {REMOTE} ok")
    else:
        lines.append("fetch: failed")
        warnings.append(f"offline or no `{REMOTE}`: comparisons use the last fetched refs")

    upstream = _upstream(root)
    if upstream:
        counts = _ahead_behind(root, upstream)
        lines.append(_divergence_line("upstream", upstream, counts))
        if counts and counts[1]:
            blocked.append(f"behind {upstream} by {counts[1]}: run `git pull --ff-only`")
    else:
        lines.append("upstream: none")

    base_ref = f"{REMOTE}/{base}"
    base_counts = _ahead_behind(root, base_ref)
    lines.append(_divergence_line("base", base_ref, base_counts))
    if base_counts and base_counts[1]:
        if state.branch == base:
            blocked.append(f"behind {base_ref} by {base_counts[1]}: run `git pull --ff-only {REMOTE} {base}`")
        else:
            blocked.append(f"behind {base_ref} by {base_counts[1]}: run `git merge {base_ref}`")

    if task_branch:
        if state.branch == task_branch:
            lines.append(f"task: on task branch {task_branch}")
        elif state.branch == base:
            lines.append(f"task: on {base}, branch {task_branch} not checked out yet")
        else:
            warnings.append(f"on {branch}, but the task branch is {task_branch} (base {base})")

    for line in lines:
        print(line)
    for message in blocked:
        print(f"BLOCKED: {message}")
    for message in warnings:
        print(f"WARN: {message}")
    if blocked:
        return EXIT_BLOCKED
    return EXIT_WARN if warnings else EXIT_OK
