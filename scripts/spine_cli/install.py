"""Install orchestration: vendor (default) and symlink layouts.

``install`` vendors Spine into the project on every OS unless ``--symlink`` is
given, the project is the Spine clone itself, or an existing symlink project is
updated (it keeps its wiring and gets a HINT). ``--copy`` and ``--rsync`` were
removed: they exit 1, and a project still in either layout is converted to
vendor.
"""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

from spine_cli import docs as docs_seed
from spine_cli import mkdocs_setup, precommit
from spine_cli.constants import CORE_RULES, LEDGER_GITATTRIBUTES_LINE, VENDOR_MARKER
from spine_cli.gitignore import adjust_install_gitignore, ensure_gitattributes_line
from spine_cli.log import Log, SpineExit, die
from spine_cli.opencode_merge import merge_project_opencode
from spine_cli.options import Options
from spine_cli.paths import (
    is_spine_root,
    resolve_project_root,
    resolve_spine_dir,
    same_path,
)
from spine_cli.skills import select_skills
from spine_cli.wiring import (
    add_one_skill,
    cleanup_dangling,
    install_selected_targets,
    install_skills,
    list_skills,
    parse_targets,
    publish_workflow_skills,
    remove_one_skill,
)


REMOVED_LAYOUT_MESSAGE = (
    "{flag} was removed: install uses vendor mode by default "
    "(use --symlink for symlink wiring).\n"
    "       A project still in the --copy or --rsync layout is converted to vendor by: "
    "python3 /path/to/spine/scripts/spine.py update --project-root=<project>"
)


def _reject_removed_flags(options: Options) -> None:
    if options.global_mode or options.project_mode:
        die(
            "--global and --project were removed in v1.3.0.\n"
            "       Install is project-only. "
            "Run: python3 /path/to/spine/scripts/spine.py install"
        )
    if options.removed_layout_flag:
        die(REMOVED_LAYOUT_MESSAGE.format(flag=options.removed_layout_flag))


SYMLINK_HINT = (
    "HINT: symlink wiring kept; vendor mode is the default. "
    "Convert with: python3 {spine}/scripts/spine.py install --force --project-root={project}"
)


def install_layout(project: Path, spine: Path, options: Options) -> str:
    """Choose the layout a full ``install`` writes.

    First match wins: ``--symlink``; Windows (always vendor); self-install; an
    existing vendor project; a project in the removed ``--copy`` or ``--rsync``
    layout (converted to vendor); a symlink project (converted only by an
    explicit ``install --force``, never in update mode); a fresh project.

    Args:
        project: Consumer project root.
        spine: Spine clone used as the install source.
        options: Parsed install flags.

    Returns:
        ``"vendor"``, ``"symlink"`` or ``"convert"``.

    Raises:
        SpineExit: ``--symlink`` on Windows or on a vendored project.
    """
    if options.symlink_mode:
        if sys.platform == "win32":
            die("--symlink is not supported on Windows; install uses vendor mode.")
        if (project / VENDOR_MARKER).is_file():
            die(
                "--symlink cannot convert a vendored project (.spine-vendor).\n"
                "       Run spine.py uninstall first."
            )
        return "symlink"
    if sys.platform == "win32":
        return "vendor"
    if same_path(project, spine):
        return "symlink"
    if (project / VENDOR_MARKER).is_file():
        return "vendor"
    if legacy_layout(project):
        return "convert"
    if _symlink_mode_detected(project):
        converting = options.force and not options.update_mode
        return "vendor" if converting else "symlink"
    return "vendor"


def _prompt_yes(question: str) -> bool:
    while True:
        try:
            response = input(question).strip().lower()
        except EOFError:
            return False
        if response in {"y", "yes", ""}:
            return True
        if response in {"n", "no"}:
            return False
        print("Please answer y or n.")


def _maybe_prompt_mkdocs(options: Options) -> None:
    if options.no_mkdocs_prompt or options.with_mkdocs or options.dry_run:
        return
    if options.list_skills or options.add_skill or options.remove_skill:
        return
    if not sys.stdin.isatty():
        return
    print("\n===========================================\n  Optional: MkDocs\n===========================================\n")
    print("MkDocs is the public-facing layer. The memory bank remains the source of truth.\n")
    if _prompt_yes("Enable MkDocs for this project? [Y/n]: "):
        options.with_mkdocs = True
        print("\nMkDocs: enabled (template seed + initial build)")
    else:
        print("\nMkDocs: skipped. Re-run with --with-mkdocs")


def _wants_pre_commit(options: Options) -> bool:
    """Return True when the install should add the git pre-commit memory check.

    The hook is on by default for ``install`` and ``vendor``; ``--no-pre-commit``
    opts out, and update passes never add a missing hook (``--with-pre-commit``
    still does).

    Args:
        options: Parsed flags.

    Returns:
        True when the hook should be installed.
    """
    if options.with_pre_commit:
        return True
    return not (options.no_pre_commit or options.update_mode)


def _finish_optional_setup(project: Path, spine: Path, options: Options, log: Log) -> None:
    """Run the MkDocs and pre-commit steps shared by the vendor and symlink paths.

    Args:
        project: Consumer project root.
        spine: Spine clone (template source).
        options: Parsed flags.
        log: Installer log.
    """
    _maybe_prompt_mkdocs(options)
    if options.with_mkdocs:
        mkdocs_setup.setup_mkdocs(project, spine, log)
    if not _wants_pre_commit(options):
        return
    if not options.with_pre_commit and precommit.hook_path(project) is None:
        log.skip("pre-commit memory check: not a git work tree")
        return
    precommit.install_hook(project, log)


def _link_spine(project: Path, spine: Path, log: Log, *, force: bool) -> None:
    link = project / ".spine"
    if link.is_symlink():
        current = os.readlink(link)
        resolved = (link.parent / current).resolve() if not current.startswith("/") else Path(current).resolve()
        if same_path(resolved, spine):
            log.skip(f".spine symlink (already linked to {spine})")
            return
        if not force:
            die(f".spine points to {current}, expected {spine}. Use --force to replace.", code=2)
        if log.dry_run:
            log.dry(f"Would replace .spine symlink: {current} -> {spine}")
            return
        link.unlink()
    elif link.is_dir():
        return
    elif link.exists():
        die(f"{link} exists and is not a symlink. Remove it and re-run.", code=3)
    else:
        if log.dry_run:
            log.dry(f"Would link: {link} -> {spine}")
            return
        try:
            link.symlink_to(spine)
        except OSError as exc:
            die(f"Cannot create symlink {link} ({exc}). Use: python3 scripts/spine.py vendor")
        log.plus(f".spine -> {spine}")
        return

    if not log.dry_run:
        try:
            link.symlink_to(spine)
        except OSError as exc:
            die(f"Cannot create symlink {link} ({exc}). Use: python3 scripts/spine.py vendor")
        log.plus(f".spine (replaced) -> {spine}")


def ensure_layout(project: Path, spine: Path, options: Options, log: Log) -> Path:
    """Create ``.spine`` when missing and return the tree wiring should read.

    Args:
        project: Consumer project root.
        spine: Spine clone that contains this installer.
        options: Install flags.
        log: Progress logger.

    Returns:
        Directory whose ``rules/``, ``skills/``, and ``commands/`` are wired.
    """
    link = project / ".spine"
    if not link.exists() and not link.is_symlink():
        _link_spine(project, spine, log, force=options.force)
    elif link.is_symlink():
        _link_spine(project, spine, log, force=options.force)
    elif link.is_dir():
        log.skip(".spine (real directory) OK")

    content = link if link.is_dir() else spine
    if not log.dry_run and link.exists() and not is_spine_root(content):
        die(".spine is missing rules/, skills/, or commands/")
    return content


def run_install(options: Options) -> int:
    """Install Spine into a consumer project.

    ``install --update`` reconciles wiring. It does not ``git pull``.

    Args:
        options: Parsed flags.

    Returns:
        Process exit code.
    """
    log = Log(dry_run=options.dry_run)
    try:
        _reject_removed_flags(options)
        project = resolve_project_root(
            str(options.project_root) if options.project_root else None
        )
        spine = resolve_spine_dir(str(options.spine_dir) if options.spine_dir else None)
        if options.list_skills:
            list_skills(project, spine)
            return 0
        if options.remove_skill:
            remove_one_skill(project, options.remove_skill, log)
            return 1 if log.warnings else 0
        if options.add_skill:
            existing = project / ".spine"
            if existing.is_dir():
                skill_source = existing
            else:
                skill_source = ensure_layout(project, spine, options, log)
            add_one_skill(
                project,
                skill_source,
                options.add_skill,
                log,
                copy_mode=(project / VENDOR_MARKER).is_file(),
                force=options.force,
            )
            return 0
        if options.mkdocs_uninstall:
            ensure_layout(project, spine, options, log)
            mkdocs_setup.uninstall_mkdocs(project, log, purge=options.purge_mkdocs)
            return 0
        if options.pre_commit_uninstall:
            precommit.uninstall_hook(project, log)
            return 0

        layout = install_layout(project, spine, options)
        if layout == "convert":
            return _convert_legacy_layout(project, spine, options)
        if layout == "vendor":
            if options.update_mode and (project / VENDOR_MARKER).is_file():
                _refuse_vendor_update(project, spine)
            options.spine_dir = spine
            return run_vendor(options)

        content = ensure_layout(project, spine, options, log)

        print("Spine Project Installer")
        print(f"Repository: {spine}")
        print(f"Project:    {project}")
        print(f"Targets:    {options.targets}")
        if options.force:
            print("Mode: force (will replace existing symlinks/copies)")
        if options.update_mode:
            print("Mode: update (install + cleanup dangling)")
        if options.dry_run:
            print("Mode: dry-run (preview only)")

        skill_names = select_skills(
            project, content if content.is_dir() else spine, options.skills
        )
        print("\nSkills to install:")
        for name in skill_names:
            print(f"  - {name}")

        install_skills(
            project,
            content,
            skill_names,
            log,
            copy_mode=False,
            force=options.force or options.update_mode,
            update_mode=options.update_mode,
        )
        publish_workflow_skills(
            project,
            content,
            parse_targets(options.targets),
            log,
            copy_mode=False,
            force=options.force or options.update_mode,
        )
        install_selected_targets(
            project,
            content,
            parse_targets(options.targets),
            log,
            copy_mode=False,
            force=options.force or options.update_mode,
        )
        docs_seed.seed_docs(project, content if (content / "templates").is_dir() else spine, log)
        merge_project_opencode(
            content if (content / "templates" / "opencode.json").is_file() else spine,
            project,
            log,
        )
        adjust_install_gitignore(project, log, self_install=same_path(project, spine))
        if not same_path(project, spine):
            ensure_gitattributes_line(project, LEDGER_GITATTRIBUTES_LINE, log)

        _finish_optional_setup(project, spine, options, log)

        if options.update_mode:
            cleanup_dangling(project, log)

        print("\n===========================================")
        print("  Spine Project Install Summary")
        print("===========================================")
        print(f"\n  Conflicts: {log.conflicts}")
        print(f"  Warnings : {log.warnings}")
        if log.conflicts:
            print(f"\n{log.conflicts} conflict(s) detected.")
            print("  Use --force to replace conflicting targets.")
        if options.dry_run:
            print("\nThis was a dry run. No changes were made.")
        if _wants_symlink_hint(project, spine, options):
            print("\n" + SYMLINK_HINT.format(spine=spine, project=project))
        print("\nNext step (IDE): /spine-bootstrap")
    except SpineExit as exc:
        return exc.code
    return 0


def _refuse_vendor_update(project: Path, spine: Path) -> None:
    """Apply the vendor update refusals to ``install --update`` before any write.

    Args:
        project: Vendor project root.
        spine: Spine source resolved for this run.

    Raises:
        SpineExit: A refusal from ``vendor_update_blocker``, or ``spine`` is the
            project's vendored ``.spine`` (prints the command to run from the clone).
    """
    from spine_cli.update import vendor_update_blocker, vendor_update_command
    from spine_cli.vendor_copy import is_vendored_copy

    blocker = vendor_update_blocker(project)
    if blocker:
        die(blocker)
    if is_vendored_copy(spine):
        die(
            f"install --update needs the Spine clone, not the vendored {spine}.\n"
            f"       Run: {vendor_update_command(project)}"
        )


def _convert_legacy_layout(project: Path, spine: Path, options: Options) -> int:
    """Convert a project in the removed ``--copy`` or ``--rsync`` layout to vendor.

    Applies the vendor update refusals before any write, then runs a forced
    vendor install from ``spine``. Nothing is pulled or committed.

    Args:
        project: Consumer project root.
        spine: Spine clone used as the install source.
        options: Parsed install flags.

    Returns:
        Process exit code.

    Raises:
        SpineExit: A refusal from ``vendor_update_blocker``.
    """
    from spine_cli.update import vendor_update_blocker

    blocker = vendor_update_blocker(project)
    if blocker:
        die(blocker)
    print(
        f"Converting {legacy_layout(project)} layout to vendor mode "
        "(--copy and --rsync were removed)."
    )
    return run_vendor(replace(options, spine_dir=spine, force=True))


def _wants_symlink_hint(project: Path, spine: Path, options: Options) -> bool:
    """Return True for a symlink consumer kept on symlink wiring by default."""
    if options.symlink_mode:
        return False
    if same_path(project, spine):
        return False
    return (project / ".spine").is_symlink()


def _holds_real_files(directory: Path, names: set[str]) -> bool:
    """Return True when ``directory`` holds a regular, non-symlink file in ``names``."""
    if not directory.is_dir() or directory.is_symlink():
        return False
    return any(
        child.name in names and child.is_file() and not child.is_symlink()
        for child in directory.iterdir()
    )


def _materialized_ide_tree(project: Path) -> bool:
    """Return True when a wired IDE tree holds real files where symlink wiring links."""
    for relative in (".cursor/skills", ".claude/skills"):
        path = project / relative
        if path.is_dir() and not path.is_symlink():
            return True
    rules = set(CORE_RULES)
    for relative in (".cursor/rules", ".claude/rules", ".agents/rules"):
        if _holds_real_files(project / relative, rules):
            return True
    for relative in (".cursor/commands", ".opencode/commands"):
        directory = project / relative
        if not directory.is_dir() or directory.is_symlink():
            continue
        commands = {child.name for child in directory.glob("spine-*.md")}
        if _holds_real_files(directory, commands):
            return True
    return False


def legacy_layout(project: Path) -> str | None:
    """Detect a project still in the removed ``--rsync`` or ``--copy`` layout.

    First match wins: ``.spine-vendor`` present (vendor); ``.spine`` links the
    project itself (Spine self-install); ``.spine`` is a real directory
    (``"rsync"``); ``.spine`` is a symlink and a wired IDE tree holds real files
    where symlink wiring puts links (``"hybrid"``). Project-local files such as
    a custom command or a local skill do not count.

    Args:
        project: Consumer project root.

    Returns:
        ``"rsync"``, ``"hybrid"``, or None for vendor, symlink, self-install and
        fresh projects.
    """
    spine = project / ".spine"
    if (project / VENDOR_MARKER).is_file():
        return None
    if spine.is_symlink():
        if same_path(spine, project):
            return None
        return "hybrid" if _materialized_ide_tree(project) else None
    if spine.is_dir():
        return "rsync"
    return None


def _symlink_mode_detected(project: Path) -> bool:
    spine = project / ".spine"
    if spine.is_symlink():
        return True
    if (project / ".spine-vendor").is_file():
        return False
    skills = project / ".agents" / "skills"
    if skills.is_dir() and any(child.is_symlink() for child in skills.iterdir()):
        return True
    return any(
        (project / relative).is_symlink()
        for relative in (".cursor/skills", ".claude/skills")
    )


def _drop_symlink_hubs(project: Path, log: Log) -> None:
    spine = project / ".spine"
    if spine.is_symlink() and not log.dry_run:
        spine.unlink()
        log.plus("removed symlink: .spine")
    for relative in (".cursor/skills", ".claude/skills"):
        path = project / relative
        if path.is_symlink() and not log.dry_run:
            path.unlink()
            log.plus(f"removed symlink: {relative}")
    skills = project / ".agents" / "skills"
    if skills.is_dir():
        for child in list(skills.iterdir()):
            if child.is_symlink() and not log.dry_run:
                child.unlink()


def run_vendor(options: Options) -> int:
    """Copy Spine into the project and materialize IDE trees as real files.

    Args:
        options: Parsed flags. ``--update`` refreshes from ``spine_dir`` (set by
            ``spine.py update``, which owns the vendor update checks).

    Returns:
        Process exit code. ``3`` when symlink mode is refused without ``--force``.
    """
    from spine_cli.uninstall import run_uninstall
    from spine_cli.gitignore import adjust_vendor_gitignore
    from spine_cli.vendor_copy import copy_vendor_tree, write_vendor_marker

    log = Log(dry_run=options.dry_run)
    try:
        project = resolve_project_root(
            str(options.project_root) if options.project_root else None
        )
        source = (
            resolve_spine_dir(str(options.spine_dir))
            if options.spine_dir is not None
            else None
        )
        dest = project / ".spine"
        if source is None and dest.is_symlink():
            raw = os.readlink(dest)
            guessed = Path(raw) if raw.startswith("/") else (dest.parent / raw).resolve()
            if is_spine_root(guessed):
                source = guessed
                log.info(f"Using symlink target as --spine-dir: {source}")
        if source is None:
            source = resolve_spine_dir(None)

        if dest.is_dir() and not dest.is_symlink() and same_path(dest, source):
            die(
                f"--spine-dir points at the project's vendored .spine ({dest}).\n"
                "       Pass the upstream Spine clone path."
            )
        skill_names = select_skills(project, source, options.skills)
        if _symlink_mode_detected(project):
            if not options.force:
                die(
                    f"Symlink-mode Spine detected in {project}\n"
                    "       .spine is a symlink or IDE paths contain symlinks.\n"
                    "       Vendor install refuses to mix modes.\n"
                    "       Re-run with --force to convert to vendor mode.",
                    code=3,
                )
            _drop_symlink_hubs(project, log)

        print("Spine Vendor Installer")
        print(f"Source:  {source}")
        print(f"Project: {project}")
        delete = options.update_mode or (dest.exists() and not dest.is_symlink())
        copy_vendor_tree(source, dest, log, delete=delete)
        content = source if log.dry_run or not dest.is_dir() else dest
        install_skills(
            project,
            content,
            skill_names,
            log,
            copy_mode=True,
            force=True,
            update_mode=options.update_mode,
        )
        publish_workflow_skills(
            project,
            content,
            parse_targets(options.targets),
            log,
            copy_mode=True,
            force=True,
        )
        install_selected_targets(
            project,
            content,
            parse_targets(options.targets),
            log,
            copy_mode=True,
            force=True,
        )
        docs_seed.seed_docs(project, source, log)
        merge_project_opencode(source, project, log)
        adjust_vendor_gitignore(project, log)
        ensure_gitattributes_line(project, LEDGER_GITATTRIBUTES_LINE, log)
        write_vendor_marker(project, source, log)
        _finish_optional_setup(project, source, options, log)
        print("\nVendor install complete. .spine-vendor written.")
    except SpineExit as exc:
        return exc.code
    return 0


def run_install_uninstall(options: Options) -> int:
    """Remove applied artefacts and keep ``.spine`` unless vendor mode is active.

    Args:
        options: Parsed flags.

    Returns:
        Process exit code.
    """
    from spine_cli.uninstall import run_uninstall

    return run_uninstall(options)
