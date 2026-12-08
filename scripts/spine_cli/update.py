"""Update a Spine consumer: symlink, rsync or vendor layout.

Symlink and rsync projects pull their Spine clone and reconcile wiring. A
vendor project (``.spine-vendor``) is updated from the Spine clone that runs
the command (``--spine-dir`` overrides it): on a clean ``develop`` in a git
work tree it pulls the clone (``--ff-only``), refreshes ``.spine/`` and the IDE
trees, and prints the ``git add … && git commit`` line instead of committing.
Run from a project's vendored ``.spine``, it stops and prints the command to
run from the clone.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import replace
from pathlib import Path

from spine_cli.constants import CANONICAL_SOURCE_FILE, VENDOR_MARKER
from spine_cli.install import run_install, run_vendor
from spine_cli.lifecycle import BASE_BRANCH
from spine_cli.log import Log, SpineExit, die
from spine_cli.migrate import MIGRATE_CMD, has_legacy_logs
from spine_cli.opencode_merge import merge_project_opencode, replace_project_opencode
from spine_cli.options import Options
from spine_cli.paths import resolve_project_root, resolve_spine_dir
from spine_cli.preflight import _git
from spine_cli.task_start import _is_work_tree, _named, _tracked_changes
from spine_cli.vendor_copy import (
    copy_rsync_tree,
    is_vendored_copy,
    read_canonical_source,
    read_vendor_source,
    write_canonical_source,
)

VENDOR_COMMIT_MESSAGE = "chore: update vendored Spine"
CLONE_PLACEHOLDER = "<path-to-spine-clone>"


def _git_pull(repo: Path, log: Log, *, ff_only: bool = False) -> None:
    args = ["git", "-C", str(repo), "pull"]
    if ff_only:
        args.append("--ff-only")
    if log.dry_run:
        log.dry(f'Would run: git -C "{repo}" pull' + (" --ff-only" if ff_only else ""))
        return
    completed = subprocess.run(args, check=False)
    if completed.returncode != 0:
        die(f"git pull failed in {repo}")


def _canonical(spine_dir: Path) -> Path:
    recorded = read_canonical_source(spine_dir)
    env_path = os.environ.get("SPINE_CANONICAL_PATH", "").strip()
    raw = recorded or env_path
    if not raw:
        die(
            "Cannot resolve canonical Spine path for rsync mode.\n"
            "       Recorded in .spine/.spine-canonical-source or set SPINE_CANONICAL_PATH."
        )
    path = Path(os.path.expanduser(raw))
    if not path.is_dir():
        die(f"Canonical Spine path is not a directory: {path}")
    return path.resolve()


def vendor_update_command(project: Path) -> str:
    """Return the command that updates a vendor project from its Spine clone.

    Args:
        project: Vendor project root.

    Returns:
        ``python3 <clone>/scripts/spine.py update --project-root=<project>``, with
        the ``.spine-vendor`` ``source=`` path when it is a directory here, else
        ``CLONE_PLACEHOLDER``.
    """
    recorded = read_vendor_source(project)
    clone = recorded if recorded and Path(recorded).is_dir() else CLONE_PLACEHOLDER
    return f"python3 {clone}/scripts/spine.py update --project-root={project}"


def vendor_update_blocker(project: Path) -> str | None:
    """Return why a vendor update must not run in ``project``, or None.

    First match wins: not a git work tree, modified tracked files (untracked
    files do not block), current branch other than ``develop``.

    Args:
        project: Vendor project root.

    Returns:
        The refusal message, or None when the update may run.
    """
    if not _is_work_tree(project):
        return (
            f"{project} is not inside a git work tree: a vendored Spine update lands as a "
            "diff to review and commit. Run git init and commit the project first."
        )
    changes = _tracked_changes(project)
    if changes:
        return (
            f"uncommitted changes in tracked files ({_named(changes)}): "
            "commit or stash them first, then re-run update"
        )
    branch = _git(project, "symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
    if branch != BASE_BRANCH:
        return (
            f"on {branch or 'detached HEAD'}, not {BASE_BRANCH}: "
            f"run git checkout {BASE_BRANCH}, then re-run update"
        )
    return None


def _status_paths(project: Path, *, untracked_only: bool) -> list[str]:
    """Changed paths under ``project`` from ``git status``, relative to ``project``."""
    prefix = _git(project, "rev-parse", "--show-prefix").stdout.strip()
    entries = _git(project, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", ".")
    tokens = entries.stdout.split("\0")
    paths: list[str] = []
    index = 0
    while index < len(tokens):
        entry = tokens[index]
        index += 1
        if len(entry) < 4:
            continue
        if entry[0] in "RC" or entry[1] in "RC":
            index += 1
        if untracked_only and not entry.startswith("??"):
            continue
        paths.append(entry[3:].removeprefix(prefix))
    return paths


def _untracked_entries(project: Path) -> set[str]:
    """Untracked paths before the update; they stay out of the review summary."""
    return set(_status_paths(project, untracked_only=True))


def _review_lines(project: Path, untracked_before: set[str]) -> list[str]:
    """Summarize the update diff and print the commit line; never commit.

    Args:
        project: Vendor project root.
        untracked_before: Untracked paths recorded before the update.

    Returns:
        Lines for the review step.
    """
    changed = [
        path
        for path in _status_paths(project, untracked_only=False)
        if path not in untracked_before
    ]
    if not changed:
        return ["  No changes: the vendored Spine is already up to date."]
    tops = " ".join(sorted({path.split("/", 1)[0] for path in changed}))
    return [
        f"  Changed: {len(changed)} path(s) in {tops}",
        f'  Review the diff, then commit: git add {tops} && git commit -m "{VENDOR_COMMIT_MESSAGE}"',
    ]


def _sync_opencode(template_root: Path, project: Path, options: Options, log: Log) -> None:
    if options.replace_opencode:
        replace_project_opencode(template_root, project, log)
    else:
        merge_project_opencode(template_root, project, log)


def _memory_bank_notes(project: Path) -> None:
    if (project / "docs" / "memory").is_dir():
        print("  docs/memory/ present (install seeds missing templates without overwriting)")
        if has_legacy_logs(project / "docs" / "memory"):
            print(f"  Legacy log files remain — preview the split into ledger entries: {MIGRATE_CMD} (then --apply)")
    else:
        print("  Note: docs/memory/ still missing — run: python3 .spine/scripts/spine.py install --update")


def _update_vendor(project: Path, options: Options, log: Log) -> int:
    """Refresh a vendor project from the Spine clone, leaving the commit to the pilot.

    Args:
        project: Vendor project root.
        options: Parsed flags.
        log: Progress logger.

    Returns:
        Process exit code.

    Raises:
        SpineExit: Run from a vendored ``.spine``, a refusal, or a failed pull.
    """
    source = resolve_spine_dir(str(options.spine_dir) if options.spine_dir else None)
    if is_vendored_copy(source):
        die(
            f"update runs from the Spine clone, not from the vendored {source}.\n"
            f"       Run: {vendor_update_command(project)}"
        )
    blocker = vendor_update_blocker(project)
    if blocker:
        die(blocker)

    print("Spine Project Updater")
    print(f"Project: {project}")
    print("Mode:    vendor")
    print(f"Spine:   {source}")

    if options.no_pull:
        print("Step 1/5: Skipped Spine pull (--no-pull)")
    else:
        print("Step 1/5: Update Spine clone (git pull --ff-only)")
        _git_pull(source, log, ff_only=True)

    print("\nStep 2/5: Refresh vendored .spine/ and IDE trees")
    untracked_before = set() if log.dry_run else _untracked_entries(project)
    vendor_options = replace(
        options,
        project_root=project,
        spine_dir=source,
        update_mode=True,
        force=False,
        copy_mode=False,
        rsync_mode=False,
    )
    code = run_vendor(vendor_options)
    if code != 0:
        return code

    print("\nStep 3/5: Sync opencode.json")
    _sync_opencode(source, project, options, log)

    print("\nStep 4/5: Memory bank")
    _memory_bank_notes(project)

    print("\nStep 5/5: Review")
    if log.dry_run:
        print("  Dry run: nothing written.")
    else:
        for line in _review_lines(project, untracked_before):
            print(line)
    print("\nUpdate complete.")
    return 0


def run_update(options: Options) -> int:
    """Pull Spine and reconcile wiring, or refresh a vendor project.

    This is not ``install --update``. The pull happens here; wiring is an
    ``install --update --force`` pass afterwards (symlink and rsync), or a
    ``run_vendor`` refresh from the clone (vendor, never committed).

    Args:
        options: Parsed flags.

    Returns:
        Process exit code.
    """
    log = Log(dry_run=options.dry_run)
    try:
        project = resolve_project_root(
            str(options.project_root) if options.project_root else None
        )
        if (project / VENDOR_MARKER).is_file():
            return _update_vendor(project, options, log)
        spine_path = project / ".spine"
        if spine_path.is_symlink():
            mode = "symlink"
            spine_dir = spine_path.resolve()
            canonical: Path | None = None
        elif spine_path.is_dir():
            mode = "rsync"
            spine_dir = spine_path.resolve()
            canonical = _canonical(spine_dir)
        else:
            die(
                f".spine not found in project root: {project}\n"
                "       Run: python3 /path/to/spine/scripts/spine.py install"
            )

        print("Spine Project Updater")
        print(f"Project: {project}")
        print(f"Mode:    {mode}")
        print(f"Spine:   {spine_dir}")

        if not options.no_pull:
            if mode == "symlink":
                print("Step 1/4: Update Spine repository (git pull via symlink)")
                _git_pull(spine_dir, log)
            else:
                print("Step 1/4: Update canonical Spine + sync .spine/")
                assert canonical is not None
                _git_pull(canonical, log)
                copy_rsync_tree(canonical, spine_path, log, delete=True)
                write_canonical_source(spine_path, canonical, log)
                if (spine_path / CANONICAL_SOURCE_FILE).is_file() or log.dry_run:
                    print(f"  Canonical: {canonical}")
        else:
            print("Step 1/4: Skipped Spine pull (--no-pull)")

        print("\nStep 2/4: Reconcile project symlinks")
        install_options = replace(
            options,
            project_root=project,
            spine_dir=spine_dir,
            update_mode=True,
            force=True,
            rsync_mode=False,
            copy_mode=False,
            no_pull=True,
        )
        code = run_install(install_options)
        if code != 0:
            return code

        print("\nStep 3/4: Sync opencode.json")
        template_root = canonical if mode == "rsync" and canonical is not None else spine_dir
        _sync_opencode(template_root, project, options, log)

        print("\nStep 4/4: Memory bank")
        _memory_bank_notes(project)
        print("\nUpdate complete.")
    except SpineExit as exc:
        return exc.code
    return 0
