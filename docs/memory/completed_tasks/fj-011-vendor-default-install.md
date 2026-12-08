---
task_id: fj-011
title: install vendors by default on every OS
goal: spine.py install writes a vendored layout with the pre-commit hook on every OS, symlink only with --symlink, and symlink consumers get a conversion hint
status: DONE
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-011-vendor-default-install
base: develop
execution_skill: executing-plans
roadmap_idea: I46
epic: fj-E02
depends_on: []
created_at: 2026-12-07
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings: []
---

# fj-011-vendor-default-install

## Discovery notes

Discovery held with the pilot on 2026-12-07 (`/spine-plan I46`, then `/spine-epic I46`); promoted to `DEC 2026-12-07-vendor-default-install`. This task covers decision items 1, 2 and 4:

- `install` uses vendor mode on every OS (the Windows path in `windows_install_uses_vendor` / `_run_windows_vendor_install` becomes the default). Symlink wiring only with a new `install --symlink` flag. Installing into the Spine clone itself (self-install, `same_path(project, spine)`) stays symlink with no flag. The `vendor` subcommand stays as an alias.
- `install --symlink` on Windows: refuse with a clear message (no symlink privilege) — planner's call, not discussed.
- Symlink consumers keep their mode: the mode is read from disk. `update` / `install --update` on a symlink project keeps symlink wiring and prints one `HINT:` line naming `install --force` as the conversion to vendor. Never converted automatically.
- Constraint found in code: `update` runs an internal `install --update --force` wiring pass (`scripts/spine_cli/update.py`, `force=True`). The conversion must fire only on an explicit `install --force` (not in update mode), or the HINT would be a lie and every symlink update would convert.
- The vendor path today refuses a symlink project without `--force` (`_symlink_mode_detected`, exit 3) and converts with `_drop_symlink_hubs`; reuse that path for `install --force`.
- Pre-commit memory check: installed by default by `install` (vendor and symlink), skipped with a new `--no-pre-commit` flag. `--with-pre-commit` stays accepted (no-op default). Assumption (not discussed, confirm at the gate): `update` / `install --update` does not add the hook to an existing project that lacks it, because an earlier "no" cannot be told apart from an older install; `update --with-pre-commit` stays the way to add it.
- MkDocs stays opt-in (interactive prompt or `--with-mkdocs`), now also in vendor mode on every OS. Today `run_vendor` sets up neither MkDocs nor the hook.
- Out of scope here: the vendor `update` path (fj-E02 task 2), removing `--copy` / `--rsync` (task 3), registry / `update --all` (I47).

## Objective

Make vendor mode the default `install` on every OS (decision items 1, 2 and 4 of `DEC 2026-12-07-vendor-default-install`), so a consumer installed with `spine.py install` is self-contained and carries the pre-commit memory check.

**Layout choice.** `run_install` (`scripts/spine_cli/install.py`) stops special-casing Windows (`windows_install_uses_vendor` and `_run_windows_vendor_install` are replaced). After the side commands (`--list-skills`, `--add-skill`, `--remove-skill`, `--mkdocs-uninstall`, `--pre-commit-uninstall`), which keep their current paths, a new public `install_layout(project, spine, options) -> str` returns `"vendor"` or `"symlink"`, first match wins:

1. `--symlink`: on Windows exit 1 (`--symlink is not supported on Windows; install uses vendor mode`); on a project with `.spine-vendor` exit 1 (`run spine.py uninstall first`); else `symlink`.
2. Windows → `vendor` (today's behaviour; the existing `--copy` / `--rsync` refusal stays).
3. `--copy` or `--rsync` → `symlink` (today's hybrid and rsync paths, untouched until fj-E02 task 3).
4. Self-install (`same_path(project, spine)`) → `symlink`.
5. `.spine-vendor` present → `vendor`.
6. `_symlink_mode_detected(project)` → `vendor` only when `options.force and not options.update_mode` (an explicit `install --force`), else `symlink`. `update` runs its wiring pass with `update_mode=True, force=True`, so it never converts.
7. `.spine` is a real directory without the marker (rsync layout) → `symlink` (unchanged; task 3).
8. Otherwise (fresh project) → `vendor`.

`vendor` sets `options.spine_dir` to the resolved clone and returns `run_vendor(options)`, whose existing `--force` branch (`_drop_symlink_hubs`) does the conversion. `symlink` runs today's `ensure_layout` path.

**Symlink HINT.** At the end of the symlink path, when the project is a symlink consumer (`_symlink_mode_detected`), not a self-install and no layout flag was given (`--symlink`, `--copy`, `--rsync`), print one line from a `SYMLINK_HINT` constant: `HINT: symlink wiring kept; vendor mode is the default. Convert with: python3 <spine>/scripts/spine.py install --force --project-root=<project>`. `update` reaches it through its internal `run_install` call.

**Optional setup shared by both paths.** A helper `_finish_optional_setup(project, spine, options, log)` replaces the MkDocs and pre-commit block of `run_install` and is also called by `run_vendor` before `Vendor install complete`:
- MkDocs: unchanged prompt (`_maybe_prompt_mkdocs`) or `--with-mkdocs`, now also in vendor mode (`setup_mkdocs(project, source, log)`).
- Pre-commit: installed when `options.with_pre_commit or not (options.no_pre_commit or options.update_mode)`. The `_maybe_prompt_pre_commit` TTY prompt is removed (the default is yes; `--no-pre-commit` opts out). Outside a git work tree a defaulted hook logs a `skip` line instead of a warning; an explicit `--with-pre-commit` keeps today's warning. `install --update`, `vendor --update` and `update` never add a hook to a project that lacks one (assumption recorded in Discovery notes); `update --with-pre-commit` still does.

**Flags.** `Options` gains `symlink_mode` and `no_pre_commit`. `install` gains `--symlink` and `--no-pre-commit` (mutually exclusive with `--with-pre-commit`, which stays accepted). The `vendor` alias gains `--with-mkdocs`, `--no-mkdocs-prompt`, `--with-pre-commit` and `--no-pre-commit`, so it behaves like `install`.

**Skill side command in a vendor project.** `install --add-skill` passes `copy_mode=True` when `.spine-vendor` exists, so a vendored project gets a real skill directory, not a symlink into `.spine/skills/`.

**Docs.** README (Setup, Install, Updating, Vendor, Windows, MkDocs, pre-commit, Version), AGENTS.md § 6, `commands/spine-update.md` and the `scripts/spine.py` module docstring describe vendor as the default on every OS, `--symlink`, `--no-pre-commit`, the HINT and `install --force`. The vendor update path (task 2) and the removal of `--copy` / `--rsync` (task 3) are not documented or changed here: the existing `vendor --update --spine-dir` instructions stay as they are.

## Inputs

- `docs/memory/epics/fj-E02-vendor-default-install.md`, `docs/memory/ledger/decisions/2026-12-07-vendor-default-install.md`
- `scripts/spine.py` (`build_parser`, `_options_from`, module docstring)
- `scripts/spine_cli/install.py` (`run_install`, `windows_install_uses_vendor`, `_run_windows_vendor_install`, `ensure_layout`, `run_vendor`, `_symlink_mode_detected`, `_drop_symlink_hubs`, `_maybe_prompt_mkdocs`, `_maybe_prompt_pre_commit`)
- `scripts/spine_cli/options.py`, `scripts/spine_cli/update.py` (internal `install --update --force` pass; read only), `scripts/spine_cli/precommit.py` (`hook_path`, `install_hook`; read only), `scripts/spine_cli/mkdocs_setup.py` (`setup_mkdocs`, `_runner`; read only), `scripts/spine_cli/constants.py` (`VENDOR_MARKER`)
- Tests: `tests/unit/test_spine_cli.py`, `tests/unit/test_precommit_hook.py`, `tests/unit/test_install_vendor.py`, `tests/unit/test_install_ps1.py`, `tests/unit/test_mkdocs_consumer_adoption.py`, `tests/integration/test_execution_notes_install.py`
- Docs: `README.md`, `AGENTS.md`, `commands/spine-update.md`

## Expected Outputs

- `scripts/spine_cli/options.py`: `symlink_mode: bool = False`, `no_pre_commit: bool = False` (docstring updated)
- `scripts/spine.py`: `install --symlink`, `install --no-pre-commit` (exclusive with `--with-pre-commit`); `vendor --with-mkdocs --no-mkdocs-prompt --with-pre-commit --no-pre-commit`; `_options_from` maps them; module docstring says vendor is the default on every OS
- `scripts/spine_cli/install.py`: `install_layout`, `SYMLINK_HINT`, `_wants_pre_commit`, `_finish_optional_setup`; `run_install` and `run_vendor` call them; `windows_install_uses_vendor`, `_run_windows_vendor_install` and `_maybe_prompt_pre_commit` removed; module docstring updated
- `tests/unit/test_spine_cli.py`: new "Vendor default" section; existing symlink-asserting tests pass `--symlink`
- `tests/unit/test_precommit_hook.py`: default-on, opt-out and update tests; prompt test replaced
- `tests/integration/test_execution_notes_install.py`: symlink, copy and vendor parameters
- `tests/unit/test_install_vendor.py`, `tests/unit/test_install_ps1.py`: README assertions follow the new section names
- `README.md`, `AGENTS.md`, `commands/spine-update.md`: vendor default, `--symlink`, `--no-pre-commit`, HINT / `install --force`

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] On Linux, `install` in a fresh project (no layout flag) writes the vendor layout: `.spine/` real directory without `.git`, `.spine-vendor`, real (non-symlink) `.agents/skills/<skill>`, no `.spine` / `.agents/` ignore lines, the `.gitattributes` union line; a later `install --add-skill=<name>` in that project copies the skill as a real directory.
  - Test: `test_install_defaults_to_vendor_on_linux`, `test_add_skill_in_vendor_project_copies` (`tests/unit/test_spine_cli.py`, `monkeypatch.setattr(sys, "platform", "linux")`)
- [ ] `install --symlink` writes today's symlink layout; installing into the Spine clone itself with no flag stays symlink; `--symlink` exits 1 and writes nothing on Windows and on a project that has `.spine-vendor`.
  - Test: `test_install_symlink_flag_keeps_symlink_layout`, `test_self_install_stays_symlink_without_flag`, `test_windows_install_refuses_symlink_flag`, `test_symlink_flag_refused_on_vendor_project`
- [ ] On an existing symlink project, `install`, `install --update` and `update --no-pull` keep `.spine` a symlink and print exactly one `HINT:` line containing `install --force`; a self-install and an explicit `--symlink` install print no `HINT:`.
  - Test: `test_update_keeps_symlink_project_and_prints_hint`, `test_install_update_keeps_symlink_project_and_prints_hint`, `test_symlink_flag_and_self_install_print_no_hint`
- [ ] `install --force` (without `--update`) on a symlink project converts it to vendor: `.spine` real directory, `.spine-vendor`, no symlinks under `.agents/skills/`, `.cursor/skills`, `.claude/skills`.
  - Test: `test_install_force_converts_symlink_project_to_vendor`
- [ ] In a git repository, `install` installs the pre-commit hook in vendor and `--symlink` modes; `--no-pre-commit` skips it; `--no-pre-commit` with `--with-pre-commit` is a usage error (exit 1); `install --update` and `update --no-pull` do not add a missing hook; outside a git work tree a default install exits 0 with no warning for the hook.
  - Test: `test_install_installs_hook_by_default[vendor|symlink]`, `test_install_no_pre_commit_flag_skips_hook`, `test_no_pre_commit_conflicts_with_with_pre_commit`, `test_update_does_not_add_missing_hook`, `test_default_install_outside_git_skips_hook_quietly` (`tests/unit/test_precommit_hook.py`)
- [ ] MkDocs works in vendor mode: `install --with-mkdocs` (vendor default) and `vendor --with-mkdocs` seed `docs/mkdocs/mkdocs.yml` and add `docs/mkdocs/site/` to `.gitignore`; without the flag and without a TTY nothing under `docs/mkdocs/` is written.
  - Test: `test_vendor_install_with_mkdocs_seeds_templates[install|vendor]`, `test_vendor_install_without_mkdocs_flag_skips_mkdocs` (fixture adds `templates/docs/mkdocs/mkdocs.yml`; `spine_cli.mkdocs_setup._runner` monkeypatched to `None` so no build runs)
- [ ] README, AGENTS.md and `commands/spine-update.md` describe vendor as the default `install` on every OS, `--symlink`, `--no-pre-commit` and the `install --force` conversion of symlink projects; README no longer says symlink is the default on Linux and macOS; the full suite passes.
  - Test: `test_readme_documents_vendor_default`, `test_agents_md_documents_vendor_default`, `test_spine_update_documents_symlink_hint` (`tests/unit/test_install_vendor.py`), updated `test_readme_documents_vendor_install`, `test_readme_documents_windows_python_install`, `test_docs_describe_pre_commit_check`; `python3 -m pytest tests -q`

## Test Strategy

- Positive: fresh vendor install on Linux (layout, gitignore, gitattributes, `--add-skill` copies); `--symlink` install; self-install stays symlink; `install --force` converts a symlink project; hook installed by default in both layouts; `--with-mkdocs` in vendor mode through `install` and `vendor`.
- Negative: `--symlink` on Windows and on a vendored project (exit 1, nothing written); `--no-pre-commit` skips the hook; `--no-pre-commit --with-pre-commit` is a usage error; `install --update` and `update` never convert a symlink project and never add a missing hook; non-git project gets no hook warning; no MkDocs without the flag on a non-TTY.
- Regression — existing tests that assume symlink is the Linux default and get `--symlink` (or `"--symlink"` in their install helper call):
  - `tests/unit/test_spine_cli.py`: `test_install_creates_spine_symlink_and_skill_hub`, `test_add_remove_and_list_skills` (first install), `test_uninstall_preserves_docs_and_opencode` (symlink project), `test_update_no_pull_does_not_call_git`, `test_update_pulls_via_git`, `test_default_install_wires_slash_commands_on_four_tools`, `test_update_keeps_workflow_skill_and_removes_legacy_workflow` (first install), `test_update_adds_gitattributes_union`, `test_update_hints_migrate_when_legacy_files_exist`, `test_update_no_hint_without_legacy_files`, and `test_install_adds_gitattributes_union_once` (parameter `[]` id `symlink` becomes `["--symlink"]`; add `[]` with id `vendor`). `update` still refuses a vendor project until task 2, which is why every `update` test needs a symlink install.
  - `tests/unit/test_precommit_hook.py`: `_install` helper passes `--symlink` (keeps `test_install_flag_installs_and_side_command_uninstalls`, `test_spine_uninstall_removes_the_block`, `test_install_dry_run_flag_writes_nothing` fast and on their layout); `test_install_without_flag_does_not_touch_hook` is replaced by the default-on tests; `test_prompt_skipped_when_installed_or_not_tty` is replaced by `test_wants_pre_commit_default_and_opt_out` (unit test of `_wants_pre_commit`); `test_docs_describe_pre_commit_check` follows the renamed README section.
  - `tests/integration/test_execution_notes_install.py`: parameter `()` id `symlink` becomes `("--symlink",)`; add `()` with id `vendor`.
  - `tests/unit/test_install_vendor.py::test_readme_documents_vendor_install` and `tests/unit/test_install_ps1.py::test_readme_documents_windows_python_install`: assert the new README wording.
  - Unchanged and expected green: Windows tests (`test_windows_install_uses_vendor_without_extra_flags`, `test_windows_install_rejects_symlink_modes`), `--copy` / `--rsync` tests, self-install tests, `test_vendor_refuses_symlink_then_force_converts`, `test_install_does_not_overwrite_docs_or_seed_sample_task`, `test_consumer_install_still_strips_ide_tree_ignores` (vendor strips the same lines), `test_mkdocs_consumer_adoption.py` (prompt strings kept), `test_rsync_mode.py`.
- Isolation: hook tests keep the autouse `_isolated_git_config` fixture; MkDocs tests monkeypatch `_runner` so no external `mkdocs` runs; pytest's stdin is not a TTY, so no prompt fires.
- Command: `python3 -m pytest tests/unit/test_spine_cli.py tests/unit/test_precommit_hook.py tests/unit/test_install_vendor.py -v`, then `python3 -m pytest tests -q`

## Implementation Plan

### Task 1: Flags and options

**Files:**
- Modify: `scripts/spine_cli/options.py` (`Options`: `symlink_mode`, `no_pre_commit`)
- Modify: `scripts/spine.py` (`build_parser`: `install --symlink`, mutually exclusive group `--with-pre-commit` / `--no-pre-commit`; `vendor` gains `--with-mkdocs`, `--no-mkdocs-prompt`, `--with-pre-commit`, `--no-pre-commit`; `_options_from` maps `symlink` and `no_pre_commit` with `getattr` defaults)
- Test: `tests/unit/test_precommit_hook.py`

**Step 1:** Write `test_no_pre_commit_conflicts_with_with_pre_commit` (expects exit 1 from `spine.main`). Run it: FAIL (unknown flag also exits 1, so assert the `not allowed with argument` text on stderr via `capsys`).

**Step 2:** Add the fields and flags. Run the test: PASS.

### Task 2: Layout choice and vendor default

**Files:**
- Modify: `scripts/spine_cli/install.py` (`install_layout`, `run_install`; remove `windows_install_uses_vendor`, `_run_windows_vendor_install`; `--add-skill` copies when `.spine-vendor` exists)
- Test: `tests/unit/test_spine_cli.py` (new section "Vendor default")

**Step 1:** Add `--symlink` to the regression tests listed in Test Strategy (test_spine_cli.py) so they keep asserting the symlink layout. Run `python3 -m pytest tests/unit/test_spine_cli.py -q`: still green (flag accepted after Task 1, default unchanged yet).

**Step 2:** Write the failing tests for AC 1 and AC 2: `test_install_defaults_to_vendor_on_linux`, `test_add_skill_in_vendor_project_copies`, `test_install_symlink_flag_keeps_symlink_layout`, `test_self_install_stays_symlink_without_flag`, `test_windows_install_refuses_symlink_flag`, `test_symlink_flag_refused_on_vendor_project`. Run: the vendor-default, add-skill and refusal tests FAIL.

**Step 3:** Implement `install_layout` (order in Objective) and route `run_install`: side commands first, then `if install_layout(...) == "vendor": options.spine_dir = spine; return run_vendor(options)`. Keep the Windows `--copy` / `--rsync` refusal message inside the Windows branch. In the `--add-skill` branch pass `copy_mode=options.copy_mode or (project / VENDOR_MARKER).is_file()`. Run the new tests and the whole file: PASS.

### Task 3: Symlink HINT and `install --force` conversion

**Files:**
- Modify: `scripts/spine_cli/install.py` (`SYMLINK_HINT`, print at the end of the symlink path)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write `test_update_keeps_symlink_project_and_prints_hint`, `test_install_update_keeps_symlink_project_and_prints_hint`, `test_symlink_flag_and_self_install_print_no_hint` (count lines starting with `HINT:` in `capsys` output; assert `.spine` is still a symlink), and `test_install_force_converts_symlink_project_to_vendor`. Run: the HINT tests FAIL; the conversion test may already pass through `install_layout` rule 6.

**Step 2:** Add the constant and the print (condition in Objective). Run: PASS. Confirm `update` output shows the HINT once, not twice (only `run_install` prints it).

### Task 4: Pre-commit default and MkDocs in vendor mode

**Files:**
- Modify: `scripts/spine_cli/install.py` (`_wants_pre_commit`, `_finish_optional_setup`; call from `run_install` and `run_vendor`; remove `_maybe_prompt_pre_commit` and the Windows "not co-installed" message)
- Test: `tests/unit/test_precommit_hook.py`, `tests/unit/test_spine_cli.py`

**Step 1:** In `test_precommit_hook.py`, make `_install` pass `--symlink`; replace `test_install_without_flag_does_not_touch_hook` and `test_prompt_skipped_when_installed_or_not_tty` with `test_install_installs_hook_by_default` (parametrized `vendor` without `--symlink` using a small Spine fixture or `REPO_ROOT`, and `symlink`), `test_install_no_pre_commit_flag_skips_hook`, `test_update_does_not_add_missing_hook` (`install --no-pre-commit --symlink`, then `install --update` and `update --no-pull` with `spine_cli.update.subprocess.run` untouched since `--no-pull` skips git), `test_default_install_outside_git_skips_hook_quietly` (non-git dir; output has no `WARNING` about the hook), `test_wants_pre_commit_default_and_opt_out`. Run: FAIL.

**Step 2:** In `test_spine_cli.py`, write `test_vendor_install_with_mkdocs_seeds_templates` (parametrized `install` / `vendor` subcommand) and `test_vendor_install_without_mkdocs_flag_skips_mkdocs`; the fixture writes `templates/docs/mkdocs/mkdocs.yml` with `PROJECT_NAME_PLACEHOLDER`; monkeypatch `spine_cli.mkdocs_setup._runner` to return `None`. Run: FAIL.

**Step 3:** Implement `_wants_pre_commit(options) -> bool` and `_finish_optional_setup(project, spine, options, log)`; replace the MkDocs/pre-commit block in `run_install`; call the helper in `run_vendor` with `source` before the completion line. Run both files: PASS.

### Task 5: Docs and remaining regression

**Files:**
- Modify: `README.md` (§ Setup intro, § 2 Install Spine and its layout block, § 5 Updating (symlink HINT only), § Vendor install retitled e.g. `## Vendor install (default)` with the old `vendor --force` conversion replaced by `install --force`, § Windows, § MkDocs "Enable" paragraph (prompt now in every layout), § pre-commit retitled `## Pre-commit memory check` with default-on, `--no-pre-commit`, update does not add it; § Version: one Unreleased bullet)
- Modify: `AGENTS.md` § 6 (Consumer installation setup flow, "What `spine.py install` creates" tables, Vendor mode paragraph, Windows line, `--with-pre-commit` / pre-commit paragraph "opt-in" → default with `--no-pre-commit`, "Not installed by `vendor`" removed, skill-management list gains `--symlink`)
- Modify: `commands/spine-update.md` § 1 Preconditions / § 2: a symlink project keeps its wiring and prints a `HINT:` naming `install --force`; nothing about the vendor update path (task 2)
- Modify: `scripts/spine.py` module docstring, `scripts/spine_cli/install.py` module docstring
- Test: `tests/unit/test_install_vendor.py`, `tests/unit/test_install_ps1.py`, `tests/unit/test_precommit_hook.py`, `tests/integration/test_execution_notes_install.py`

**Step 1:** Write `test_readme_documents_vendor_default` (README has `--symlink`, `--no-pre-commit`, `install --force`; lacks `symlink mode remains the default` and `Default on Linux and macOS (symlink wiring)`), `test_agents_md_documents_vendor_default`, `test_spine_update_documents_symlink_hint`; update `test_readme_documents_vendor_install`, `test_readme_documents_windows_python_install`, `test_docs_describe_pre_commit_check` to the new headings; parametrize the integration test with `("--symlink",)`, `("--copy",)`, `()`. Run: doc tests FAIL.

**Step 2:** Edit README, AGENTS.md, `commands/spine-update.md` and the docstrings. Keep the `## Optional: MkDocs` heading and the MkDocs prompt wording (`test_mkdocs_consumer_adoption.py` asserts them). Run the doc tests: PASS.

**Step 3:** Run `python3 -m pytest tests -q` and `python3 .spine/scripts/spine_validate.py memory`; both green. Manual smoke in a scratch git repo under the session scratchpad: `python3 scripts/spine.py install --core --project-root=<scratch>` shows `.spine-vendor` and `.git/hooks/pre-commit`; record in Execution evidence.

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

- 2026-12-08 — decision — The symlink `HINT:` prints only when `.spine` is a symlink (`_wants_symlink_hint`), not for any `_symlink_mode_detected` project: an rsync project (real `.spine`, relative IDE symlinks) is not "symlink wiring" and `update` passes `rsync_mode=False`, so the plan's wording would have hinted a conversion that the hint text does not describe. → no promotion
- 2026-12-08 — decision — Removed `_install_side_command` and the `package_spine_root` import from `install.py`: both were used only by the replaced Windows path (orphans of this change). → no promotion
- 2026-12-08 — deviation — Minor: `install_layout` and the `--symlink` regression flags were implemented before their new tests (the existing suite was run red/green instead of writing each failing test first); every acceptance test was added and passes. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — out-of-scope — `install --update` on a vendored project run from the project's own vendored `.spine` now routes to `run_vendor`, which dies with "--spine-dir points at the project's vendored .spine"; the vendor update path is fj-E02 task 2. → no promotion
- 2026-12-08 — out-of-scope — `install --add-skill` on a project with no `.spine` yet still calls `ensure_layout` (symlink); a fresh project is not vendored by the side command. Only the vendored-project case was in scope. → no promotion

## Execution evidence

**Tests executed:**

- `python3 -m pytest tests/unit/test_spine_cli.py tests/unit/test_precommit_hook.py tests/unit/test_install_vendor.py -q`
- `python3 -m pytest tests -q`
- `python3 scripts/spine_validate.py memory`

**Test results:**

- Full suite: 896 passed (873 before the task). New tests: vendor default, `--symlink`, self-install, Windows and vendored refusals, HINT (update, install --update, no hint), `install --force` conversion, MkDocs in vendor mode (install and vendor), hook default-on, `--no-pre-commit`, flag conflict, update never adds a hook, non-git quiet skip, `_wants_pre_commit`, three doc tests; integration test gains the vendor parameter.
- `spine_validate.py memory`: OK, within budget.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-011-vendor-default-install
  - Command: `python3 scripts/spine.py install --core --no-mkdocs-prompt --project-root=<scratch git repo>`
  - Summary: wrote `.spine/` as a real directory without `.git`, `.spine-vendor`, `.git/hooks/pre-commit` (executable); no symlinks.
  - Raw output: session terminal (scratchpad project, not kept)

## Delivery summary

`spine.py install` now vendors Spine on every OS (real `.spine/`, `.spine-vendor`, real IDE trees) via a new `install_layout`; `--symlink` keeps symlink wiring (refused on Windows and on vendored projects), self-install stays symlink, symlink projects keep their wiring on `update` / `install --update` with one `HINT:` line and convert only on an explicit `install --force`. The git pre-commit memory check is installed by default (`--no-pre-commit` skips it, update never adds it), MkDocs works in vendor mode, `--add-skill` copies in vendored projects, and the `vendor` alias gained the same flags. README, AGENTS.md and `/spine-update` describe it. Delivery entry: `ledger/deliveries/2026-12-08-fj-011-vendor-default-install.md`.

- **Evidence (from `## Execution evidence`):** full suite `python3 -m pytest tests -q` 896 passed (873 before); `spine_validate.py memory` OK; manual scratch-repo `install --core` wrote the vendor layout and the hook (agent, 2026-12-08, terminal only).
- **Notes promoted:** two decisions (HINT only for a real `.spine` symlink; orphan removal) and one minor deviation (test order) stay in the task, no promotion; two `out-of-scope` notes (vendor update path from a vendored `.spine` is fj-E02 task 2; `--add-skill` on a fresh project still symlinks) need no new entry.
- **Learnings and decisions:** none; the decision is already recorded in `DEC 2026-12-07-vendor-default-install`.
- **Idea Bank:** I46 stays In Progress (open tasks remain)
