---
task_id: fj-014
title: remove the --copy and --rsync install modes
goal: --copy, --rsync, spine-init.sh and .spine-canonical-source are gone, and update converts a hybrid or rsync project on a clean develop to vendor without committing
status: DONE
tags:
  - area/infra
  - area/workflow
  - type/refactor
  - stack/python
branch: feature/fj-014-remove-copy-rsync-modes
base: develop
execution_skill: executing-plans
roadmap_idea: I46
epic: fj-E02
depends_on: [fj-013]
created_at: 2026-12-07
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings: []
---

# fj-014-remove-copy-rsync-modes

## Discovery notes

Discovery held with the pilot on 2026-12-07 (`/spine-plan I46`, then `/spine-epic I46`); promoted to `DEC 2026-12-07-vendor-default-install` item 5.

- Both modes leave Spine in this task: the `--copy` (hybrid: `.spine` symlink, IDE trees as real files) and `--rsync` (`.spine` real directory synced from a canonical clone, not versioned) flags, `scripts/spine-init.sh`, the `.spine-canonical-source` file and its code, their README / AGENTS.md sections and their tests. The pilot chose removal over keeping them as out-of-scope.
- Passing `--copy` or `--rsync` after removal: planner's call (an error naming vendor as the default is the expected shape).
- Existing projects in either layout are **converted to vendor automatically** by their next `update` (and `install --update`), the pilot's choice over refusing with a conversion hint. The conversion goes through the vendor path of fj-012: run from the clone, the same refusals (modified tracked files, branch other than `develop`; exit 1, nothing written), no commit, the review summary and `git add … && git commit` line. It also strips the Spine ignores (`adjust_vendor_gitignore`) and writes `.spine-vendor`.
- Skills during conversion follow fj-013 (`select_skills`: the project keeps the catalog skills it has).
- Layout detection reads the disk: rsync = `.spine` is a real directory without `.spine-vendor`; hybrid = `.spine` is a symlink while the IDE trees (`.agents/skills`, `.claude/skills`, `.cursor/…`) hold real files. Plain symlink mode (links everywhere) is not converted: it keeps fj-011's `HINT`. The Spine repository's own self-install stays symlink.
- Builds on fj-011 (vendor default, `install --force` conversion), fj-012 (vendor update path and refusals) and fj-013 (skill selection). Out of scope: registry and `update --all` (I47).

## Objective

Implement decision item 5 of `DEC 2026-12-07-vendor-default-install`: the `--copy` (hybrid) and `--rsync` install modes and the rsync canonical-source machinery leave Spine, and a project still in either layout is converted to vendor through fj-012's vendor update path (same refusals, no commit, same review summary) with fj-013's skill selection. Runs after fj-011 (`install_layout`, `SYMLINK_HINT`, `install --force` conversion), fj-012 (`_update_vendor`, `vendor_update_blocker`, `vendor_update_command`, `read_vendor_source`, `is_vendored_copy`, the `isolated_git_config` / `vendor_repo` fixtures) and fj-013 (`select_skills`, called in `run_vendor` before `_drop_symlink_hubs`).

`scripts/spine-init.sh` is already absent (it is listed in `REMOVED_SHELL` and asserted by `test_operational_shell_scripts_are_gone` in `tests/unit/test_spine_cli.py`); this task deletes no shell script.

**Removed flags (planner's call from Discovery notes).** `install --copy` and `install --rsync` stay as hidden parser arguments only to give a clear error, following the existing `--global` / `--project` pattern: both store their own name in one `Options.removed_layout_flag: str = ""` field (`action="store_const"`, `help=argparse.SUPPRESS`), and `_reject_removed_flags` in `scripts/spine_cli/install.py` dies (exit 1, nothing written, on every OS) with a `REMOVED_LAYOUT_MESSAGE` constant: `<flag> was removed: install uses vendor mode by default (use --symlink for symlink wiring). A project still in the --copy or --rsync layout is converted to vendor by: python3 /path/to/spine/scripts/spine.py update --project-root=<project>`. `Options.copy_mode` and `Options.rsync_mode` are deleted.

**Layout detection** — new public `legacy_layout(project: Path) -> str | None` in `scripts/spine_cli/install.py`, next to `_symlink_mode_detected`; first match wins:
1. `.spine-vendor` present → `None` (vendor).
2. `.spine` is a symlink that resolves to the project itself (Spine self-install) → `None`.
3. `.spine` is a real directory → `"rsync"`.
4. `.spine` is a symlink and a wired tree holds real files where symlink wiring puts links → `"hybrid"`: `.cursor/skills` or `.claude/skills` is a real (non-symlink) directory, or a regular file named after a `CORE_RULES` entry sits under `.cursor/rules`, `.claude/rules` or `.agents/rules`, or a regular `spine-*.md` file sits under `.cursor/commands` or `.opencode/commands`. Project-local files (a custom `.cursor/commands/deploy.md`, a real `.agents/skills/<local-skill>/`) do not count, so a plain symlink project is never misread as hybrid.
5. Otherwise → `None` (plain symlink keeps fj-011's `HINT`; fresh project).

**Conversion through `update`.** `run_update` (`scripts/spine_cli/update.py`) computes `layout = legacy_layout(project)` and calls `_update_vendor(project, options, log, convert_from=layout)` when `.spine-vendor` exists or `layout` is set. In `_update_vendor`:
- Header line `Mode:    vendor (converting <layout> layout)` when converting, else fj-012's `Mode:    vendor`.
- The "run from a copy" stop also fires when the source is the project's own `.spine` (`same_path(source, project / ".spine")`), which is what an rsync project gets from `python3 .spine/scripts/spine.py update`. `vendor_update_command(project)` then prints the `<path-to-spine-clone>` placeholder, because an rsync project has no `.spine-vendor` `source=` line. **Planner's call:** the legacy `.spine/.spine-canonical-source` is not read for the hint, so no code keeps that file name (open point for the pilot).
- Then fj-012's `vendor_update_blocker` (not a git work tree, modified tracked files, branch other than `develop`; exit 1 before any write and before the pull), the `pull --ff-only` (skipped with `--no-pull`) and the refresh: `run_vendor(replace(options, …, force=convert_from is not None))`. `force` makes `run_vendor` pass its `_symlink_mode_detected` check and run `_drop_symlink_hubs` (drops the hybrid `.spine` symlink and the rsync `.agents/skills/*` symlinks; fj-013's `select_skills` already read the installed set before that). `copy_vendor_tree(…, delete=True)` overwrites an rsync `.spine` and prunes its `.spine-canonical-source` once that name leaves the keep-set in `_copy_children`. `adjust_vendor_gitignore` strips `.spine` / `.agents/`; `write_vendor_marker` writes `.spine-vendor`.
- The review summary and `git add … && git commit -m "chore: update vendored Spine"` line are fj-012's, unchanged; nothing is committed.
- The rsync branch of `run_update` is deleted: `_canonical`, the `SPINE_CANONICAL_PATH` env lookup, the canonical pull and sync, `template_root = canonical`. The symlink path is the only non-vendor path; a missing `.spine` keeps today's `die`.

**Conversion through `install`.** fj-011's `install_layout` loses rule 3 (`--copy`/`--rsync` → symlink), rule 7 (real `.spine` without marker → symlink) and the Windows `--copy`/`--rsync` refusal (now `_reject_removed_flags`, every OS). A new rule after the `.spine-vendor` rule and before the `_symlink_mode_detected` rule returns `"convert"` when `legacy_layout(project)` is set. `run_install` on `"convert"`: `vendor_update_blocker(project)` (imported as fj-012 imports it into `install.py`; `die` exit 1 before any write), print `Converting <layout> layout to vendor mode (--copy and --rsync were removed).`, then `return run_vendor(replace(options, spine_dir=spine, force=True))`. **Planner's call:** this applies to plain `install` as well as `install --update` (the Discovery notes name `update` and `install --update`): vendor is the default, and a symlink-path re-run would hit conflicts on the hybrid real files. No pull (as fj-012). Run from an rsync copy, `run_vendor`'s existing guard (`--spine-dir points at the project's vendored .spine`) refuses with exit 1. fj-011's `HINT` condition drops its `--copy` / `--rsync` clauses.

**Symlink path cleanup** (`scripts/spine_cli/install.py`): delete `_populate_rsync`, the combined-flags check, the rsync branch and the `--copy requires .spine to be a symlink` guard in `ensure_layout`; its real-directory branch stays (side commands such as `--mkdocs-uninstall` on a vendor project reach it) with the skip label `.spine (real directory) OK`. `run_install` drops the `Mode: copy` / `Mode: rsync` lines; the symlink wiring calls pass `copy_mode=False`; `--add-skill` passes `copy_mode=(project / VENDOR_MARKER).is_file()`. `adjust_install_gitignore(project, log, *, self_install=False)` loses its `copy_mode` parameter (`scripts/spine_cli/gitignore.py`), and `COPY_GITIGNORE_ADD` / `COPY_GITIGNORE_REMOVE` leave `constants.py`. `update.py` drops `rsync_mode=False, copy_mode=False` from its `replace(...)` calls. `vendor_copy.py` loses `copy_rsync_tree`, `write_canonical_source`, `read_canonical_source` and the `CANONICAL_SOURCE_FILE` / `RSYNC_SKIP_ROOT` imports; `constants.py` loses `RSYNC_SKIP_ROOT` and `CANONICAL_SOURCE_FILE`, and the `COPY_SKIP_ANYWHERE` comment says "vendored copy". Imports orphaned by these deletions (for example `os` in `update.py` if nothing else uses it) are removed.

**Kept on purpose:** the `copy_mode` keyword of the `scripts/spine_cli/wiring.py` functions is the switch `run_vendor` and `--add-skill` use to write real files; it stays. Only its docstrings (`Hybrid or vendor materialize` → `Vendor mode: real files instead of links`) and the conflict hints `use --force or --copy` → `use --force` change. `scripts/spine_cli/uninstall.py` is unchanged: a real `.spine` without `.spine-vendor` is kept, as today.

**Docs** (this task owns the removal wording; vendor, update and skill wording are fj-011/fj-012/fj-013's, edited only where they still name the removed modes):
- `README.md`: § 2 Install drops the `install --copy` / `--copy --update` lines, the `--copy` / `--rsync` sentences, the Windows "refused there" clause and the "Hybrid (`--copy`)" paragraph; § 5 Updating drops the rsync wording (canonical clone, "symlink and `--rsync`") and gains one paragraph: a project still in the removed `--copy` or `--rsync` layout is converted to vendor by its next `update` (or `install --update`), run from the clone on a clean `develop`; nothing is committed; § Version gains one Unreleased bullet. The v2.2.0 history bullet stays.
- `AGENTS.md` § 6: drop the `# Hybrid` install block, the `install --copy --update` line, "(symlink or hybrid)", "Differs from `--copy`", the `--copy` column of the "What `spine.py install` creates" table (as fj-011 leaves it), the `install --copy --targets=…` skill-management line and "with `--copy`, also `.agents/`" in § Gitignore; add the same one-sentence conversion note.
- `commands/spine-update.md` § 1 Preconditions: a project in the removed `--copy` / `--rsync` layout is converted to vendor by `update` run from the clone (clean `develop`, no commit; report the printed `git add … && git commit` line).
- Refresh check (fj-012 / fj-013 follow-up): README § MkDocs (prompt sentence, "Existing project already using Spine") and `commands/spine-update.md` (§ Adopt MkDocs, Memory Bank v2.1 migration line) name the clone form `python3 /path/to/spine/scripts/spine.py update --project-root=.` for a vendor project instead of only `python3 .spine/scripts/spine.py install --update`, which stops on a vendor project.
- Module docstrings: `scripts/spine.py`, `scripts/spine_cli/install.py` ("Symlink and rsync install orchestration"), `scripts/spine_cli/update.py`, `scripts/spine_cli/gitignore.py` ("symlink, hybrid, and vendor"), `Options` docstring.

## Inputs

- `docs/memory/epics/fj-E02-vendor-default-install.md`, `docs/memory/ledger/decisions/2026-12-07-vendor-default-install.md` (item 5)
- `docs/memory/completed_tasks/fj-011-vendor-default-install.md`, `fj-012-vendor-update-from-clone.md`, `fj-013-core-skill-default.md` (functions, fixtures and test names this task builds on)
- `scripts/spine.py` (`build_parser` install flags, `_options_from`, module docstring)
- `scripts/spine_cli/install.py` (`_reject_removed_flags`, `install_layout`, `run_install`, `ensure_layout`, `_populate_rsync`, `_symlink_mode_detected`, `_drop_symlink_hubs`, `run_vendor`)
- `scripts/spine_cli/update.py` (`run_update`, `_canonical`, `_update_vendor`, `vendor_update_blocker`, `vendor_update_command`)
- `scripts/spine_cli/vendor_copy.py`, `scripts/spine_cli/options.py`, `scripts/spine_cli/gitignore.py`, `scripts/spine_cli/constants.py`, `scripts/spine_cli/wiring.py`, `scripts/spine_cli/paths.py` (`same_path`), `scripts/spine_cli/uninstall.py` (read only)
- Tests: `tests/unit/test_spine_cli.py`, `tests/unit/test_rsync_mode.py`, `tests/unit/test_install_vendor.py`, `tests/unit/test_no_graphify.py` (guard style), `tests/integration/test_execution_notes_install.py`
- Docs: `README.md`, `AGENTS.md`, `commands/spine-update.md`

## Expected Outputs

- Deleted: `tests/unit/test_rsync_mode.py` (static asserts that rsync code exists; `scripts/spine-init.sh` absence stays covered by `REMOVED_SHELL`)
- Created: `tests/unit/test_no_copy_rsync_modes.py` (guard tests of AC 6)
- `scripts/spine.py`: hidden `--copy` / `--rsync` → `removed_layout_flag`; `copy_mode` / `rsync_mode` mapping removed; docstring
- `scripts/spine_cli/options.py`: `copy_mode`, `rsync_mode` removed; `removed_layout_flag: str = ""`; docstring
- `scripts/spine_cli/install.py`: `legacy_layout`, `REMOVED_LAYOUT_MESSAGE`, `"convert"` layout in `install_layout` / `run_install`; `_populate_rsync` and the copy/rsync branches removed; module docstring
- `scripts/spine_cli/update.py`: legacy routing into `_update_vendor(…, convert_from=…)`, own-`.spine` stop; `_canonical` and the rsync branch removed; docstring
- `scripts/spine_cli/vendor_copy.py`: `copy_rsync_tree`, `write_canonical_source`, `read_canonical_source` removed; `.spine-canonical-source` no longer kept on delete
- `scripts/spine_cli/constants.py`: `RSYNC_SKIP_ROOT`, `CANONICAL_SOURCE_FILE`, `COPY_GITIGNORE_ADD`, `COPY_GITIGNORE_REMOVE` removed
- `scripts/spine_cli/gitignore.py`: `adjust_install_gitignore` without `copy_mode`; docstrings
- `scripts/spine_cli/wiring.py`: `copy_mode` docstrings and `--copy` conflict hints
- `tests/unit/test_spine_cli.py`: new section "Removed copy and rsync modes" (helpers `_legacy_repo`, `_to_rsync`, `_to_hybrid`; tests of AC 1–5); copy/rsync tests removed or rewritten (Test Strategy)
- `tests/unit/test_install_vendor.py`: doc tests of AC 7
- `tests/integration/test_execution_notes_install.py`: `("--copy",)` parameter removed
- `README.md`, `AGENTS.md`, `commands/spine-update.md`: removed modes and their automatic conversion

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `install --copy` and `install --rsync` exit 1 on Linux and on Windows, write nothing (no `.spine`, no `.spine-vendor`, no `.gitignore`) and print a message naming vendor as the default and `--symlink`; `install --help` lists neither flag.
  - Test: `test_removed_layout_flags_are_rejected[copy-linux|rsync-linux|copy-win32]` (replaces `test_windows_install_rejects_symlink_modes`), `test_install_help_hides_removed_layout_flags` (`tests/unit/test_spine_cli.py`)
- [ ] `legacy_layout` returns `"rsync"` for a real `.spine` without `.spine-vendor`, `"hybrid"` for a `.spine` symlink with materialized trees (full `_to_hybrid`, and OpenCode-only: one regular `.opencode/commands/spine-plan.md`), and `None` for a plain symlink project, a symlink project with a custom `.cursor/commands/deploy.md` and a real `.agents/skills/local-skill/`, a vendor project, a fresh directory and a Spine self-install.
  - Test: `test_legacy_layout_detection[rsync|hybrid|hybrid-opencode-only|symlink|symlink-with-local-files|vendor|fresh|self-install]`
- [ ] On an rsync or hybrid project in a git repo on a clean `develop`, `update --spine-dir=<clone> --no-pull`, `install --update` and plain `install` exit 0 and leave the vendor layout: `.spine` a real directory without `.git` or `.spine-canonical-source`, `.spine-vendor` with `source=<clone>`, no symlink under `.agents/skills`, `.cursor/skills`, `.claude/skills`, no `.spine` / `.agents/` line in `.gitignore`, the installed catalog skills unchanged (`{writing-plans, extra-skill}`), HEAD unchanged; `update` also prints the `git add` line naming `.spine` and `chore: update vendored Spine`.
  - Test: `test_legacy_layout_converts_to_vendor[rsync-update|rsync-install-update|rsync-install|hybrid-update|hybrid-install-update|hybrid-install]`
- [ ] A modified tracked file or a branch other than `develop` makes the conversion exit 1 before any write, through `update` and `install --update`: `.spine` keeps its kind (real directory or symlink), no `.spine-vendor`, `.gitignore` bytes unchanged, the `_git_pull` recorder stays empty.
  - Test: `test_legacy_layout_conversion_refused[rsync-update-dirty|hybrid-update-feature|rsync-install-update-feature|hybrid-install-update-dirty]`
- [ ] Run with the rsync project's own `.spine` as the running clone (no `--spine-dir`), `update` exits 1, writes nothing and prints `python3 <path-to-spine-clone>/scripts/spine.py update --project-root=<project>`; a plain symlink project still updates as symlink with fj-011's single `HINT:` line.
  - Test: `test_update_from_rsync_copy_prints_clone_command`, `test_update_keeps_symlink_project_and_prints_hint` (fj-011, unchanged, regression)
- [ ] `scripts/` holds none of `rsync_mode`, `options.copy_mode`, `copy_rsync_tree`, `_populate_rsync`, `RSYNC_SKIP_ROOT`, `COPY_GITIGNORE_`, `CANONICAL_SOURCE_FILE`, `canonical_source`, `.spine-canonical-source`, `SPINE_CANONICAL_PATH`, `spine-init`, `--force or --copy`; README (text before `## Version`), AGENTS.md, `commands/`, `rules/`, `agents/` and `templates/` hold no `spine.py install|update|vendor … --copy|--rsync` command, `.spine-canonical-source`, `SPINE_CANONICAL_PATH` or `spine-init`; `tests/unit/test_rsync_mode.py` is gone.
  - Test: `test_scripts_do_not_reference_removed_modes`, `test_docs_do_not_document_removed_modes`, `test_rsync_mode_tests_removed` (`tests/unit/test_no_copy_rsync_modes.py`)
- [ ] README, AGENTS.md and `commands/spine-update.md` say `--copy` and `--rsync` were removed and that `update` converts a project still in either layout to vendor on a clean `develop` without committing; README § Version has the Unreleased bullet; the full suite passes.
  - Test: `test_readme_documents_legacy_layout_conversion`, `test_agents_md_documents_legacy_layout_conversion`, `test_spine_update_documents_legacy_layout_conversion` (`tests/unit/test_install_vendor.py`); `python3 -m pytest tests -q`

## Test Strategy

- Helpers (new section "Removed copy and rsync modes" in `tests/unit/test_spine_cli.py`):
  - `_to_rsync(project, source)`: unlink the `.spine` symlink, `shutil.copytree(source, project / ".spine", symlinks=True, ignore=shutil.ignore_patterns(".git"))`, write `.spine/.spine-canonical-source` with the source path. The IDE trees keep their relative symlinks into `.spine`, as an rsync install left them.
  - `_to_hybrid(project)`: replace every symlink under `.agents`, `.cursor`, `.claude` and `.opencode`, outermost first, with a real copy of its target (`shutil.copytree` for directories, `shutil.copy2` for files); drop the `.agents/` line from `.gitignore` (a `--copy` install versioned `.agents/`). `.spine` stays a symlink.
  - `_legacy_repo(tmp_path, layout)`: `_catalog_fixture(source)` (fj-013) plus `extra-skill`; `git -c init.defaultBranch=develop init -q` in the project; `_install_default(project, source, "--symlink", "--no-pre-commit", "--skills=writing-plans,extra-skill")` (`--no-pre-commit`: the fixture clone has no `scripts/spine_validate.py`, so a hook would break the commit); apply `_to_rsync` or `_to_hybrid`; `git add -A` and commit. Returns `(source, project)`.
  - Every test that runs git takes fj-012's `isolated_git_config` fixture (`GIT_CONFIG_GLOBAL` pointed at a tmp gitconfig with a fixed identity and `commit.gpgsign = false`, `GIT_CONFIG_NOSYSTEM=1`). Update calls pass `--spine-dir=<source> --no-pull --no-mkdocs-prompt`; refusal tests replace `spine_cli.update._git_pull` with a recorder. Layout-flag tests use `monkeypatch.setattr(sys, "platform", …)`.
- Positive: conversion of both layouts through `update`, `install --update` and `install` (layout, marker, gitignore, kept skills, no commit, review line); detection of both layouts including the OpenCode-only hybrid.
- Negative: removed flags exit 1 and write nothing on Linux and Windows and are hidden from `--help`; dirty tree and feature branch refuse the conversion before any write and before the pull; running from an rsync copy stops with the placeholder command; a symlink project with local files is not detected as hybrid; plain symlink, vendor, fresh and self-install are never converted.
- Regression — tests changed by this task:
  - `tests/unit/test_spine_cli.py`: delete `test_install_copy_keeps_spine_symlink_and_writes_real_files` and `test_rsync_install_writes_canonical_source_without_nested_git` (layouts no longer produced; conversion covered by AC 3); replace `test_windows_install_rejects_symlink_modes` with AC 1; rewrite `test_copy_install_materializes_workflow_procedure` as `test_vendor_install_materializes_workflow_procedure` (no layout flag on Linux, same real-file assertions); drop the `["--copy"]` parameter of `test_self_install_keeps_ide_tree_ignores` and of `test_install_adds_gitattributes_union_once` (keeps fj-011's `symlink` and `vendor` ids).
  - `tests/integration/test_execution_notes_install.py`: drop the `("--copy",)` parameter (keeps `("--symlink",)` and `()`).
  - Delete `tests/unit/test_rsync_mode.py`.
  - Unchanged and expected green: `test_operational_shell_scripts_are_gone`, `test_global_flag_is_rejected`, `test_vendor_refuses_symlink_then_force_converts`, `test_uninstall_preserves_docs_and_opencode`, fj-011 (`test_install_force_converts_symlink_project_to_vendor`, HINT and self-install tests), fj-012 (`test_vendor_update_*`, `test_symlink_update_skips_vendor_checks`, `test_update_pulls_via_git`), fj-013 (`test_*_keeps_installed_skills`), `tests/unit/test_no_graphify.py`.
- Command: `python3 -m pytest tests/unit/test_spine_cli.py tests/unit/test_no_copy_rsync_modes.py tests/unit/test_install_vendor.py tests/integration/test_execution_notes_install.py -v`, then `python3 -m pytest tests -q`

## Implementation Plan

### Task 1: Reject the removed flags

**Files:**
- Modify: `scripts/spine.py` (`build_parser`: `--copy` / `--rsync` become `dest="removed_layout_flag", action="store_const", const="--copy"|"--rsync", help=argparse.SUPPRESS`; `_options_from`)
- Modify: `scripts/spine_cli/options.py` (`removed_layout_flag`; `copy_mode`, `rsync_mode` stay until Task 3 so the code still imports)
- Modify: `scripts/spine_cli/install.py` (`REMOVED_LAYOUT_MESSAGE`, `_reject_removed_flags`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write `test_removed_layout_flags_are_rejected` (parametrized flag × platform; assert exit 1, no `.spine`, `.spine-vendor` or `.gitignore`, stderr contains `vendor` and `--symlink`) and `test_install_help_hides_removed_layout_flags` (`spine.main(["install", "--help"])` raises `SystemExit`; `capsys` stdout lacks `--copy` and `--rsync`). Delete `test_windows_install_rejects_symlink_modes`. Run: FAIL (`--copy` still installs on Linux; help lists both).

**Step 2:** Implement the hidden flags, the field and the rejection. Run the two tests: PASS.

### Task 2: Detect the legacy layouts

**Files:**
- Modify: `scripts/spine_cli/install.py` (`legacy_layout`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Add `_to_rsync` and `_to_hybrid`; write `test_legacy_layout_detection` with the eight cases of AC 2 (symlink projects from `_install(project, source, "--symlink", "--no-pre-commit")`, vendor from the default install, self-install from `_install(source, source)`). Run: FAIL (`ImportError: legacy_layout`).

**Step 2:** Implement `legacy_layout` (rules in Objective, Google docstring). Run: PASS.

### Task 3: Convert through `update` and `install`; remove the copy/rsync code

**Files:**
- Modify: `scripts/spine_cli/update.py` (`run_update` routing, `_update_vendor(…, convert_from=None)`, own-`.spine` stop, `force` on conversion; delete `_canonical` and the rsync branch; drop `rsync_mode` / `copy_mode` from `replace`)
- Modify: `scripts/spine_cli/install.py` (`install_layout` rules, `"convert"` branch in `run_install`, `ensure_layout` cleanup, `_populate_rsync` deleted, `Mode:` lines, `copy_mode=False` / `--add-skill` marker check, HINT condition)
- Modify: `scripts/spine_cli/vendor_copy.py`, `scripts/spine_cli/constants.py`, `scripts/spine_cli/gitignore.py`, `scripts/spine_cli/options.py` (`copy_mode`, `rsync_mode` removed), `scripts/spine.py` (mapping removed)
- Test: `tests/unit/test_spine_cli.py`, `tests/integration/test_execution_notes_install.py`

**Step 1:** Add `_legacy_repo`; write `test_legacy_layout_converts_to_vendor` (six cases), `test_legacy_layout_conversion_refused` (four cases; capture the `.spine` kind and `.gitignore` bytes before) and `test_update_from_rsync_copy_prints_clone_command` (monkeypatch `spine_cli.paths.package_spine_root` to return `project / ".spine"`, no `--spine-dir`; assert exit 1, stderr contains `<path-to-spine-clone>` and `--project-root=`, `.spine/.spine-canonical-source` still present, no `.spine-vendor`). Run: FAIL (rsync update syncs from the canonical path; hybrid gets the symlink path).

**Step 2:** Implement the update routing and the install `"convert"` branch. Run the three new tests: PASS.

**Step 3:** Delete the copy/rsync code listed in Objective § Symlink path cleanup, and the tests in Test Strategy § Regression (`test_install_copy_keeps_spine_symlink_and_writes_real_files`, `test_rsync_install_writes_canonical_source_without_nested_git`, the `--copy` parameters); rewrite `test_copy_install_materializes_workflow_procedure` as `test_vendor_install_materializes_workflow_procedure`; `git rm tests/unit/test_rsync_mode.py`. Run `python3 -m pytest tests/unit/test_spine_cli.py tests/integration/test_execution_notes_install.py -q`: PASS.

### Task 4: Guard against the removed names

**Files:**
- Create: `tests/unit/test_no_copy_rsync_modes.py`
- Modify: `scripts/spine_cli/wiring.py` (docstrings, `use --force` hints)

**Step 1:** Write the guard in the style of `tests/unit/test_no_graphify.py`: `test_scripts_do_not_reference_removed_modes` (every file under `scripts/` except `__pycache__`, the literal terms of AC 6), `test_docs_do_not_document_removed_modes` (README cut at `\n## Version`, AGENTS.md, files under `commands/`, `rules/`, `agents/`, `templates/`; regex `spine\.py (install|update|vendor)[^\n`]*--(copy|rsync)\b` plus the literal terms), `test_rsync_mode_tests_removed`. Run: the scripts guard FAILS on `wiring.py`'s `--force or --copy`; the docs guard FAILS on README and AGENTS.md.

**Step 2:** Edit the `wiring.py` docstrings and hints. Run the scripts guard: PASS (the docs guard turns green in Task 5).

### Task 5: Docs

**Files:**
- Modify: `README.md`, `AGENTS.md`, `commands/spine-update.md` (edits in Objective § Docs); module docstrings of `scripts/spine.py`, `scripts/spine_cli/install.py`, `scripts/spine_cli/update.py`, `scripts/spine_cli/gitignore.py`
- Test: `tests/unit/test_install_vendor.py`

**Step 1:** Write `test_readme_documents_legacy_layout_conversion` (README before `## Version` names `--copy`, `--rsync`, `removed` and `update`; README § Version contains `--copy`), `test_agents_md_documents_legacy_layout_conversion` (AGENTS.md lacks `symlink or hybrid` and `Differs from \`--copy\``; contains `converted to vendor`), `test_spine_update_documents_legacy_layout_conversion` (`commands/spine-update.md` contains `--rsync` and `converted to vendor`). Run: FAIL.

**Step 2:** Edit the docs and docstrings. Run the doc tests and `tests/unit/test_no_copy_rsync_modes.py`: PASS.

**Step 3:** Run `python3 -m pytest tests -q` and `python3 .spine/scripts/spine_validate.py memory`: green. Manual smoke under the session scratchpad: a scratch git repo on `develop` installed with `--symlink --no-pre-commit`, turned into the rsync layout by hand (copy of the clone as `.spine` plus a `.spine-canonical-source`), committed; `python3 scripts/spine.py update --project-root=<scratch> --no-pull` converts it (`.spine-vendor` present, `git log` unchanged, `git add` line printed); `python3 scripts/spine.py install --copy --project-root=<scratch2>` exits 1. Record both in Execution evidence.

## Execution notes

(Written by `/spine-execute` at the moment each fact happens — not in a batch at the end. Append-only: add new entries, never rewrite or delete earlier ones. `/spine-harvest` reads this section as its primary source, possibly in a new session, and appends the destination to each entry, e.g. `→ LEARN-023`, `→ DEC 2026-11-11-short-slug`, `→ no promotion`.)

Entry format: `- YYYY-MM-DD — <type> — <what happened>`. Types:

- `deviation` — what changed relative to the plan and why. If the change contradicts the plan, record it and stop for the human before continuing.
- `incident` — symptom, root cause, fix.
- `rework` — what was redone and why.
- `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry).
- `out-of-scope` — improvement found and not done.
- `environment` — fact discovered about infrastructure or an external service.
- `resume` — resume point when execution stops midway (see below). Temporary state; harvest does not promote it.

If execution stops midway (blocker, end of session), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from.

When nothing deviated, keep a single line: `No deviations from plan.`

- 2026-12-08 — deviation — Refresh check against fj-011, fj-012 and fj-013 (delivery summaries and notes): `install_layout`, `_symlink_mode_detected`, `_drop_symlink_hubs`, `run_vendor` (with `select_skills` after the vendored-copy guard), `_update_vendor`, `vendor_update_blocker`, `vendor_update_command`, `is_vendored_copy`, the `isolated_git_config` / `vendor_repo` fixtures and `_catalog_fixture` match the plan. Small fixes: Inputs pointed at `active_tasks/fj-01{1,2,3}-…`, now in `completed_tasks/`; added to Objective § Docs the follow-up left by fj-012 and fj-013 (README § MkDocs and `commands/spine-update.md` still suggest `python3 .spine/scripts/spine.py install --update`, which stops on a vendor project): those lines gain the clone form. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — deviation — `_legacy_repo` builds the source with `_spine_fixture` plus `extra-skill` (as `test_install_force_conversion_keeps_installed_skills_plus_core` does), not `_catalog_fixture`: with every core skill in the catalog, fj-013's `select_skills` adds the missing core skills, so AC 3's exact `{writing-plans, extra-skill}` could not hold. The test still proves the conversion keeps the installed catalog skills. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — deviation — The own-`.spine` stop in `_update_vendor` (`_runs_from_project_copy`) also requires `.spine` to be a real directory: a hybrid project's `.spine` is a symlink to the clone, so a bare `same_path(source, project / ".spine")` would refuse every hybrid update run through `python3 .spine/scripts/spine.py update`. The stop message now says "the project's copy" instead of "the vendored" so it reads right for rsync too. The update refusal tests run without `--no-pull` so the empty `_git_pull` recorder proves the refusal comes before the pull. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — decision — Tasks 1–3 tests were written together and run red (23 failed: flags still accepted, `legacy_layout` missing, rsync update read the canonical path), then implemented in one pass; all 99 tests of `test_spine_cli.py` passed after it. → no promotion

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `python3 -m pytest tests/unit/test_spine_cli.py -q -k "removed_layout or help_hides or legacy_layout or rsync_copy"` (Tasks 1–3, red then green)
- `python3 -m pytest tests/unit/test_no_copy_rsync_modes.py -q` (Task 4)
- `python3 -m pytest tests/unit/test_install_vendor.py tests/unit/test_no_copy_rsync_modes.py tests/unit/test_mkdocs_consumer_adoption.py -q` (Task 5, red then green)
- `python3 -m pytest tests -q`
- `python3 scripts/spine_validate.py memory`

**Test results:**

- Tasks 1–3: the 23 new behaviour tests failed first (flags accepted and listed in help, `legacy_layout` missing, rsync update read the canonical path, hybrid took the symlink path), then passed; `test_spine_cli.py` 99 passed.
- Task 4: scripts guard passed (the `wiring.py` hints were already edited in Task 3); docs guard failed on README and AGENTS.md, then passed after Task 5.
- Task 5: the 3 doc tests failed first, then passed; `test_mkdocs_consumer_adoption.py` still green after the MkDocs line edits.
- Full suite: 950 passed (932 before; 29 new tests, `tests/unit/test_rsync_mode.py` deleted (5), 3 copy/rsync tests deleted or replaced, 3 `--copy` parameters dropped, one test rewritten as `test_vendor_install_materializes_workflow_procedure`).
- `spine_validate.py memory`: OK, within budget.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-014-remove-copy-rsync-modes (uncommitted working tree)
  - Command: in a scratch git repo on `develop`: `spine.py install --symlink --no-pre-commit --no-mkdocs-prompt --project-root=.`, then `.spine` replaced by a copy of the clone plus `.spine/.spine-canonical-source`, committed; `python3 <clone>/scripts/spine.py update --project-root=. --no-pull --no-mkdocs-prompt`; in an empty directory `python3 <clone>/scripts/spine.py install --copy --project-root=<dir>`
  - Summary: update exit 0 with `Mode:    vendor (converting rsync layout)`, `.spine-vendor` written, `.spine-canonical-source` gone, a `Changed:` summary and the `git add … && git commit -m "chore: update vendored Spine"` line, `git log` unchanged; `install --copy` exit 1 with the removal message, directory left empty.
  - Raw output: session scratchpad logs (not kept)

## Delivery summary

The `--copy` (hybrid) and `--rsync` install modes and the `.spine-canonical-source` machinery are gone: `install --copy` / `--rsync` exit 1 on every OS with a message naming vendor as the default and `--symlink`, and both flags are hidden from `--help`. New `legacy_layout` (`scripts/spine_cli/install.py`) detects a project still in either layout from the disk; `update` routes it into fj-012's vendor path (`_update_vendor(…, convert_from=…)`, same refusals, no commit, review summary) and `install` / `install --update` convert it through a forced `run_vendor` after `vendor_update_blocker`; fj-013's skill selection keeps the installed skills. Run from an rsync project's own `.spine`, `update` stops with the `<path-to-spine-clone>` command. The rsync update branch, `_populate_rsync`, `copy_rsync_tree`, the canonical-source helpers and the copy-mode gitignore constants were deleted. README, AGENTS.md and `/spine-update` document the removal and the conversion, and their MkDocs lines now give the clone form for vendor projects. Delivery entry: `ledger/deliveries/2026-12-08-fj-014-remove-copy-rsync-modes.md`.

- **Evidence (from `## Execution evidence`):** `python3 -m pytest tests -q` 950 passed (932 before; 29 new tests: 23 behaviour tests red first, 3 guard tests in `test_no_copy_rsync_modes.py`, 3 doc tests; `test_rsync_mode.py` deleted); `spine_validate.py memory` OK; manual scratch-repo run (agent, 2026-12-08): an rsync-layout project converted by `update` from the clone (marker written, canonical file gone, HEAD unchanged, commit line printed) and `install --copy` exited 1 leaving the directory empty (scratchpad logs, not kept).
- **Notes promoted:** three deviations (refresh check: Inputs paths and the MkDocs clone-form lines; `_legacy_repo` fixture without every core skill; own-`.spine` stop limited to a real directory) and one decision (tests of Tasks 1–3 written together) stay in the task, no promotion. No out-of-scope notes.
- **Learnings and decisions:** none; the behaviour is decision item 5 of `DEC 2026-12-07-vendor-default-install`. Open point for the pilot: the legacy `.spine/.spine-canonical-source` is not read for the run-from-copy hint, so it always prints `<path-to-spine-clone>`.
- **Idea Bank:** I46 → Done
