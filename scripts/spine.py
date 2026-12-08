#!/usr/bin/env python3
"""Spine installer (cross-platform, standard library only).

Usage (from a consumer project, or pass ``--project-root``)::

    python3 /path/to/spine/scripts/spine.py install
    python3 /path/to/spine/scripts/spine.py vendor --project-root=.
    python3 .spine/scripts/spine.py update
    python3 /path/to/spine/scripts/spine.py update --project-root=<vendor project>
    python3 .spine/scripts/spine.py uninstall
    python3 .spine/scripts/spine.py memory digest
    python3 .spine/scripts/spine.py memory stats
    python3 .spine/scripts/spine.py memory index
    python3 .spine/scripts/spine.py memory migrate [--apply]
    python3 .spine/scripts/spine.py roadmap dates [--apply]
    python3 .spine/scripts/spine.py brief
    python3 .spine/scripts/spine.py task next-id
    python3 .spine/scripts/spine.py task new <name> --title T --goal G --tags a,b [--idea I<n> | --epic E [--depends-on ids]] [--dry-run]
    python3 .spine/scripts/spine.py task start <task-file> [--dry-run]
    python3 .spine/scripts/spine.py task review <task-file> [--dry-run]
    python3 .spine/scripts/spine.py task close <task-file> [--dry-run]
    python3 .spine/scripts/spine.py task ship <task-file> [-m MESSAGE] [--dry-run]
    python3 .spine/scripts/spine.py epic status <epic_id>
    python3 .spine/scripts/spine.py epic next-id

``install`` vendors Spine into the project (real files, ``.spine-vendor``) on
every OS and installs the git pre-commit memory check; ``--no-pre-commit``
skips the hook. ``install --symlink`` keeps the symlink wiring (not on
Windows); installing into the Spine clone itself always uses it. An existing
symlink project keeps its wiring on ``update`` / ``install --update`` (with a
``HINT:``) and converts only on an explicit ``install --force``. ``vendor`` is
an alias of the default ``install``.
``update`` pulls the Spine clone and then reconciles wiring. On a vendor
project, run it from the Spine clone (``update --project-root=<project>``): it
needs a clean ``develop`` in a git work tree, pulls with ``--ff-only``,
refreshes ``.spine/`` and the IDE trees and prints the commit line instead of
committing; run from a vendored ``.spine`` it prints the command to use.
``install --update`` only reconciles wiring; it does not run ``git pull`` (on a
vendor project it applies the same refusals). ``vendor --update`` is an alias
of ``update``. ``install --copy`` and ``install --rsync`` were removed: they exit
1, and ``update`` / ``install`` convert a project still in either layout to
vendor (clean ``develop``, no commit).

Use ``py -3`` or ``python`` when ``python3`` is not on PATH. Python 3.9+.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import NoReturn

from spine_cli.brief import run_brief
from spine_cli.constants import DEFAULT_TARGETS
from spine_cli.epics import run_epic
from spine_cli.install import run_install, run_vendor
from spine_cli.memory import DEFAULT_SETUP_BUDGET_CHARS, run_memory
from spine_cli.roadmap_dates import run_roadmap
from spine_cli.migrate import run_migrate
from spine_cli.options import Options
from spine_cli.preflight import run_preflight
from spine_cli.task_ids import run_task_next_id
from spine_cli.task_close import run_task_close
from spine_cli.task_new import run_task_new
from spine_cli.task_review import run_task_review
from spine_cli.task_ship import run_task_ship
from spine_cli.task_start import run_task_start
from spine_cli.uninstall import run_uninstall
from spine_cli.update import run_update


class _Parser(argparse.ArgumentParser):
    """Argument parser that exits 1 on usage errors, matching the old shell scripts."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        print(f"ERROR: {message}", file=sys.stderr)
        raise SystemExit(1)


def _add_project_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project-root", default=None, help="Consumer project root")
    parser.add_argument("--spine-dir", default=None, help="Spine repository root")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")


def _options_from(args: argparse.Namespace) -> Options:
    skills = getattr(args, "skills", None) or ("core" if getattr(args, "core", False) else "")
    return Options(
        project_root=Path(args.project_root) if getattr(args, "project_root", None) else None,
        spine_dir=Path(args.spine_dir) if getattr(args, "spine_dir", None) else None,
        symlink_mode=bool(getattr(args, "symlink", False)),
        removed_layout_flag=getattr(args, "removed_layout_flag", "") or "",
        force=bool(args.force),
        dry_run=bool(args.dry_run),
        update_mode=bool(getattr(args, "update", False)),
        skills=skills,
        add_skill=getattr(args, "add_skill", "") or "",
        remove_skill=getattr(args, "remove_skill", "") or "",
        list_skills=bool(getattr(args, "list_skills", False)),
        targets=getattr(args, "targets", None) or DEFAULT_TARGETS,
        with_mkdocs=bool(getattr(args, "with_mkdocs", False)),
        mkdocs_uninstall=bool(getattr(args, "mkdocs_uninstall", False)),
        purge_mkdocs=bool(getattr(args, "purge_mkdocs", False)),
        no_mkdocs_prompt=bool(getattr(args, "no_mkdocs_prompt", False)),
        with_pre_commit=bool(getattr(args, "with_pre_commit", False)),
        no_pre_commit=bool(getattr(args, "no_pre_commit", False)),
        pre_commit_uninstall=bool(getattr(args, "pre_commit_uninstall", False)),
        no_pull=bool(getattr(args, "no_pull", False)),
        replace_opencode=bool(getattr(args, "replace_opencode", False)),
        global_mode=bool(getattr(args, "global_mode", False)),
        project_mode=bool(getattr(args, "project_mode", False)),
    )


def _cmd_install(args: argparse.Namespace) -> int:
    options = _options_from(args)
    if args.uninstall:
        return run_uninstall(options)
    return run_install(options)


def _cmd_vendor(args: argparse.Namespace) -> int:
    options = _options_from(args)
    if args.uninstall:
        return run_uninstall(options, vendor_only=True)
    if args.update:
        return run_update(options)
    return run_vendor(options)


def _cmd_update(args: argparse.Namespace) -> int:
    return run_update(_options_from(args))


def _cmd_uninstall(args: argparse.Namespace) -> int:
    return run_uninstall(_options_from(args))


def _cmd_memory(args: argparse.Namespace) -> int:
    if args.action == "migrate":
        return run_migrate(args.project_root, args.apply)
    return run_memory(args.action, args.project_root, args.budget)


def _cmd_brief(args: argparse.Namespace) -> int:
    return run_brief(args.project_root)


def _cmd_preflight(args: argparse.Namespace) -> int:
    return run_preflight(args.project_root, args.task, not args.no_fetch)


def _cmd_task(args: argparse.Namespace) -> int:
    if args.task_action == "new":
        return run_task_new(
            args.project_root,
            args.name,
            args.title,
            args.goal,
            args.tags,
            args.idea,
            args.epic,
            args.depends_on,
            args.dry_run,
            date.today().isoformat(),
        )
    if args.task_action == "start":
        return run_task_start(args.project_root, args.file, args.dry_run, date.today().isoformat())
    if args.task_action == "review":
        return run_task_review(args.project_root, args.file, args.dry_run, date.today().isoformat())
    if args.task_action == "close":
        return run_task_close(args.project_root, args.file, args.dry_run, date.today().isoformat())
    if args.task_action == "ship":
        return run_task_ship(args.project_root, args.file, args.message, args.dry_run)
    return run_task_next_id(args.project_root)


def _cmd_epic(args: argparse.Namespace) -> int:
    return run_epic(args.action, args.epic_id, args.project_root)


def _cmd_roadmap(args: argparse.Namespace) -> int:
    return run_roadmap(args.project_root, args.apply)


def build_parser() -> argparse.ArgumentParser:
    """Build the spine.py argument parser.

    Returns:
        Configured parser.
    """
    parser = _Parser(prog="spine.py", description="Spine project installer")
    sub = parser.add_subparsers(dest="command", required=True)

    install = sub.add_parser("install", help="Vendor Spine into the project (default) and wire IDE trees")
    _add_project_flags(install)
    install.add_argument("--symlink", action="store_true", help="Symlink wiring instead of the vendor layout (not on Windows)")
    for removed in ("--copy", "--rsync"):
        install.add_argument(
            removed,
            dest="removed_layout_flag",
            action="store_const",
            const=removed,
            default="",
            help=argparse.SUPPRESS,
        )
    install.add_argument(
        "--core",
        action="store_true",
        help="Install the six core skills (the default for a new project)",
    )
    install.add_argument(
        "--skills",
        default=None,
        help="core (default for a new project), all, or a comma-separated list",
    )
    install.add_argument("--add-skill", default="", help="Install one skill and exit")
    install.add_argument("--remove-skill", default="", help="Remove one skill and exit")
    install.add_argument("--list-skills", action="store_true")
    install.add_argument("--targets", default=DEFAULT_TARGETS)
    install.add_argument("--update", action="store_true", help="Reconcile wiring; does not git pull")
    install.add_argument("--uninstall", action="store_true")
    install.add_argument("--with-mkdocs", action="store_true")
    install.add_argument("--mkdocs-uninstall", action="store_true")
    install.add_argument("--purge-mkdocs", action="store_true")
    install.add_argument("--no-mkdocs-prompt", action="store_true")
    install_hook = install.add_mutually_exclusive_group()
    install_hook.add_argument("--with-pre-commit", action="store_true", help="Install the git pre-commit memory check (default on install)")
    install_hook.add_argument("--no-pre-commit", action="store_true", help="Skip the git pre-commit memory check")
    install.add_argument("--pre-commit-uninstall", action="store_true", help="Remove the git pre-commit memory check")
    install.add_argument("--global", dest="global_mode", action="store_true", help=argparse.SUPPRESS)
    install.add_argument("--project", dest="project_mode", action="store_true", help=argparse.SUPPRESS)
    install.set_defaults(handler=_cmd_install)

    vendor = sub.add_parser("vendor", help="Copy Spine into the project as real files")
    _add_project_flags(vendor)
    vendor.add_argument("--core", action="store_true")
    vendor.add_argument("--skills", default=None)
    vendor.add_argument("--targets", default=DEFAULT_TARGETS)
    vendor.add_argument("--update", action="store_true", help="Alias of update for a vendor project")
    vendor.add_argument("--no-pull", action="store_true")
    vendor.add_argument("--uninstall", action="store_true")
    vendor.add_argument("--with-mkdocs", action="store_true")
    vendor.add_argument("--no-mkdocs-prompt", action="store_true")
    vendor_hook = vendor.add_mutually_exclusive_group()
    vendor_hook.add_argument("--with-pre-commit", action="store_true", help="Install the git pre-commit memory check (default)")
    vendor_hook.add_argument("--no-pre-commit", action="store_true", help="Skip the git pre-commit memory check")
    vendor.set_defaults(handler=_cmd_vendor)

    update = sub.add_parser("update", help="git pull, then reconcile wiring")
    _add_project_flags(update)
    update.add_argument("--no-pull", action="store_true")
    update.add_argument("--replace-opencode", action="store_true")
    update.add_argument("--with-mkdocs", action="store_true")
    update.add_argument("--no-mkdocs-prompt", action="store_true")
    update.add_argument("--with-pre-commit", action="store_true", help="Install the git pre-commit memory check")
    update.set_defaults(handler=_cmd_update)

    uninstall = sub.add_parser("uninstall", help="Remove Spine artefacts for the detected mode")
    _add_project_flags(uninstall)
    uninstall.set_defaults(handler=_cmd_uninstall)

    memory = sub.add_parser("memory", help="Memory bank digest, stats and ledger indexes")
    memory.add_argument(
        "action",
        choices=("stats", "digest", "index", "migrate"),
        help=(
            "stats: char counts; digest: Core SYNC view; index: regenerate ledger INDEX.md files; "
            "migrate: split legacy log files into ledger entries"
        ),
    )
    memory.add_argument("--project-root", default=None, help="Consumer project root")
    memory.add_argument(
        "--budget",
        type=int,
        default=DEFAULT_SETUP_BUDGET_CHARS,
        help="Source chars of missing summaries to request per session",
    )
    memory.add_argument(
        "--apply",
        action="store_true",
        help="With migrate: write entries and remove legacy files; default is a dry run",
    )
    memory.set_defaults(handler=_cmd_memory)

    roadmap = sub.add_parser("roadmap", help="Roadmap completion dates and Completed milestones")
    roadmap.add_argument("action", choices=["dates"], help="dates: fill missing Completed on dates, rebuild milestones")
    roadmap.add_argument("--project-root", default=None, help="Consumer project root")
    roadmap.add_argument("--apply", action="store_true", help="Write roadmap.md; default is a dry run")
    roadmap.set_defaults(handler=_cmd_roadmap)

    brief = sub.add_parser("brief", help="Pilot brief: where the project is and what to do next")
    brief.add_argument("--project-root", default=None, help="Consumer project root")
    brief.set_defaults(handler=_cmd_brief)

    preflight = sub.add_parser("preflight", help="Fetch origin and check the branch against its upstream and the task base")
    preflight.add_argument("--project-root", default=None, help="Consumer project root")
    preflight.add_argument("--task", default=None, help="Task file whose branch and base are checked")
    preflight.add_argument("--no-fetch", action="store_true", help="Skip git fetch (offline)")
    preflight.set_defaults(handler=_cmd_preflight)

    task = sub.add_parser("task", help="Task lifecycle verbs and helpers")
    task_sub = task.add_subparsers(dest="task_action", required=True, metavar="{next-id,new,start,review,close,ship}")

    next_id = task_sub.add_parser("next-id", help="Print the next collision-free <prefix>-NNN task ID")
    next_id.add_argument("--project-root", default=None, help="Consumer project root")
    next_id.set_defaults(handler=_cmd_task)

    task_new = task_sub.add_parser("new", help="Create a PLANNING task file and link its idea or epic")
    task_new.add_argument("name", help="Descriptive name: lowercase words joined by '-'")
    task_new.add_argument("--title", default=None, help="Human-readable title")
    task_new.add_argument("--goal", default=None, help="One-sentence outcome")
    task_new.add_argument("--tags", default=None, help="1-5 comma-separated tags")
    task_new.add_argument("--idea", default=None, help="Idea Bank ID to link (e.g. I39)")
    task_new.add_argument("--epic", default=None, help="Epic ID to link (e.g. fj-E01); the roadmap is not touched")
    task_new.add_argument("--depends-on", default=None, help="Comma-separated task IDs that must be DONE first (needs --epic)")
    task_new.add_argument("--dry-run", action="store_true", help="Print what would happen, write nothing")
    task_new.add_argument("--project-root", default=None, help="Consumer project root")
    task_new.set_defaults(handler=_cmd_task)

    task_start = task_sub.add_parser(
        "start", help="Sync develop, prepare the task branch and set the task IN_PROGRESS"
    )
    task_review = task_sub.add_parser("review", help="Run the Completion Gate and set the task REVIEW")
    task_close = task_sub.add_parser(
        "close", help="Mark the REVIEW task DONE, move it and write the delivery skeletons (local, no network)"
    )
    task_ship = task_sub.add_parser(
        "ship", help="Commit, sync develop (ff-only), merge the closed task's branch into develop and delete it"
    )
    task_ship.add_argument("-m", "--message", default=None, help="Conventional Commits message; needed only when a commit is needed")
    for verb in (task_start, task_review, task_close, task_ship):
        verb.add_argument("file", help="Task file under docs/memory/active_tasks/ (close and ship also take the moved completed_tasks/ path)")
        verb.add_argument("--dry-run", action="store_true", help="Print what would happen, write nothing")
        verb.add_argument("--project-root", default=None, help="Consumer project root")
        verb.set_defaults(handler=_cmd_task)

    epic = sub.add_parser("epic", help="Epic helpers: derived status with ready tasks, next epic ID")
    epic.add_argument(
        "action",
        choices=["status", "next-id"],
        help="status: derived status and ready/blocked/done tasks; next-id: print the next <prefix>-E<NN> epic ID",
    )
    epic.add_argument("epic_id", nargs="?", default=None, help="Epic ID for status, e.g. fj-E01")
    epic.add_argument("--project-root", default=None, help="Consumer project root")
    epic.set_defaults(handler=_cmd_epic)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the installer CLI.

    Args:
        argv: Arguments without the program name. Defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
