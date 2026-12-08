---
task_id: fj-012
title: update refreshes a vendor project from the Spine clone
goal: spine.py update --project-root=<project>, run from the Spine clone, refreshes a vendor project without committing and refuses a dirty tree or a branch other than develop
status: DONE
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-012-vendor-update-from-clone
base: develop
execution_skill: executing-plans
roadmap_idea: I46
epic: fj-E02
depends_on: [fj-011]
created_at: 2026-12-07
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings: []
---

# fj-012-vendor-update-from-clone

## Discovery notes

Discovery held with the pilot on 2026-12-07 (`/spine-plan I46`, then `/spine-epic I46`); promoted to `DEC 2026-12-07-vendor-default-install`. This task covers decision item 3:

- Updates run **from the Spine clone**: `python3 <clone>/scripts/spine.py update --project-root=<project>` on a vendor project (`.spine-vendor` present) pulls the clone (`git pull --ff-only`, skipped with `--no-pull` as today), refreshes `.spine/` and the IDE trees as `vendor --update` does, and rewrites `.spine-vendor`. Today `update` refuses vendor projects (`scripts/spine_cli/update.py`, "Vendor mode detected").
- The source is the clone running the command; `--spine-dir=PATH` still overrides. No re-exec from a vendored `.spine` (pilot's choice: simpler, and I47 loops over this same primitive).
- Run from inside a vendored `.spine` (`python3 .spine/scripts/spine.py update`): stop (exit 1, nothing written) and print the exact command to run from the clone, using `source=` from `.spine-vendor` when that path exists on this machine, else a `<path-to-spine-clone>` placeholder.
- Never commits. Ends with a short `git status` summary and the line `git add … && git commit -m "chore: update vendored Spine"` so the pilot reviews the diff.
- Refusals (exit 1, nothing written, checked before any write): modified tracked files in the project (untracked files do not block, as in `task start`), or a current branch other than `develop`. These apply to the vendor path only; the symlink `update` keeps today's behaviour with no check, so the dogfooding repo can update on a feature branch with changes (pilot's decision during `/spine-epic`).
- Planner's call, not discussed: a vendor project that is not a git work tree.
- Builds on fj-011 (vendor is the default install; `update` does not add a missing pre-commit hook). `vendor --update --spine-dir=PATH` stays accepted as an alias.
- Added at the epic gate (pilot, 2026-12-07): `install --update` on a vendor project applies the same two refusals (dirty tracked files, branch other than `develop`; exit 1, nothing written). It still does not pull. Symlink `install --update` is unchanged.
- Skill selection is not this task's concern: `update` keeping the installed skill set and `core` (six skills, `grill-me` added) as the default profile belong to fj-E02 task 3.
- Out of scope: registry and `update --all` (I47); removing `--copy` / `--rsync` and converting those layouts (fj-E02 task 4, which will reuse this path and its refusals).

## Objective

Give `spine.py update` a vendor path (decision item 3 of `DEC 2026-12-07-vendor-default-install`), so the layout fj-011 makes default can be upgraded from the Spine clone as a diff the pilot reviews and commits. Builds on fj-011: `run_vendor` already calls `_finish_optional_setup` (MkDocs on `--with-mkdocs` or the prompt; no hook added in update mode unless `--with-pre-commit`), and `vendor` already accepts `--no-pre-commit`.

**Flow of `run_update` on a vendor project** (`.spine-vendor` present). The symlink and rsync paths of `run_update` stay byte-for-byte as they are, with no new check. A new `_update_vendor(project, options, log)` in `scripts/spine_cli/update.py` replaces the "Vendor mode detected" refusal and runs, in this order:

1. **Source.** `source = resolve_spine_dir(options.spine_dir or None)`: the clone that contains the running `spine.py` (`package_spine_root()`), or `--spine-dir`.
2. **Run from a vendored copy → stop.** When `is_vendored_copy(source)` (new in `scripts/spine_cli/vendor_copy.py`: `source.name == ".spine"` and `source.parent / VENDOR_MARKER` is a file), `die` (exit 1, nothing written) with the command to run instead, from `vendor_update_command(project)`: `python3 <clone>/scripts/spine.py update --project-root=<project>`, where `<clone>` is the `source=` value of the project's `.spine-vendor` (new `read_vendor_source(project) -> str` next to `write_vendor_marker`) when that path is a directory on this machine, else the `CLONE_PLACEHOLDER` constant `<path-to-spine-clone>`.
3. **Refusals** — new public `vendor_update_blocker(project) -> str | None`, so fj-E02 task 3 reuses it for the copy/rsync conversion. It reuses the `task start` helpers rather than duplicating them: `_is_work_tree`, `_tracked_changes` and `_named` from `scripts/spine_cli/task_start.py`, `_git` from `scripts/spine_cli/preflight.py`, `BASE_BRANCH` from `scripts/spine_cli/lifecycle.py` (task_start already imports private preflight helpers the same way). First match wins; each `die`s with exit 1 before any write and before the pull:
   - not a git work tree → `<project> is not inside a git work tree: a vendored Spine update lands as a diff to review and commit. Run git init and commit the project first.` **Planner's call:** refuse, not warn. Without git there is no diff to review and no way back, which is the point of the decision; `task start` refuses a non-git tree the same way. `install --update` on a vendor project applies the same refusals (pilot, epic gate), so there is no unreviewed side door.
   - modified tracked files (staged or unstaged; untracked files do not block) → `uncommitted changes in tracked files (<up to 3 names> (+N more)): commit or stash them first, then re-run update`.
   - current branch is not `develop` (a detached HEAD counts as not `develop`) → `on <branch|detached HEAD>, not develop: run git checkout develop, then re-run update`.
4. **Pull** (skipped with `--no-pull`): `_git_pull(source, log, ff_only=True)` runs `git -C <source> pull --ff-only`. `_git_pull` gains the keyword-only `ff_only: bool = False`; the symlink path keeps calling it without the flag (plain `git pull`, as `test_update_pulls_via_git` asserts).
5. **Refresh:** snapshot the untracked entries (`git status --porcelain=v1`, `??` lines), then `run_vendor(replace(options, project_root=project, spine_dir=source, update_mode=True, force=False, copy_mode=False, rsync_mode=False))`: it copies `.spine/` with `delete=True`, reinstalls the IDE trees, merges `opencode.json` and rewrites `.spine-vendor` (`source=<source>`). A non-zero code is returned as is.
6. **opencode.json and memory bank:** the existing step 3 (merge, or replace with `--replace-opencode`, template root `source`) and step 4 (legacy-log `memory migrate` hint) blocks are extracted into `_sync_opencode(template_root, project, options, log)` and `_memory_bank_notes(project)` and called by both paths, unchanged in output.
7. **Review summary, never a commit:** `_review_lines(project, untracked_before) -> list[str]` reads `git status --porcelain=v1` again, drops entries that were already untracked before the update, groups the rest by top-level path and prints `Changed: <n> path(s) in <top-level list>`, then `Review the diff, then commit: git add <top-level list> && git commit -m "chore: update vendored Spine"` (`VENDOR_COMMIT_MESSAGE` constant). With no change it prints `No changes: the vendored Spine is already up to date.`; with `--dry-run` it prints `Dry run: nothing written.` and skips git status.

Output header: `Spine Project Updater` / `Project:` / `Mode:    vendor` / `Spine:   <source>`, then steps `1/5` pull, `2/5` refresh, `3/5` opencode.json, `4/5` memory bank, `5/5` review.

**`vendor --update` alias.** `_cmd_vendor` in `scripts/spine.py` sends `vendor --update` to `run_update(options)`, so the alias gets the same source, refusals, pull and summary (`--spine-dir` still overrides the source; `vendor` gains `--no-pull` for parity with `update`). `run_vendor`'s `--update requires --spine-dir=PATH` check becomes unreachable and is removed; the clone-vs-vendored-copy guard (`--spine-dir points at the project's vendored .spine`) stays for plain `vendor`.

**Docs** for the vendor update path only: README § 5 Updating and the vendor section's Update / Windows / Notes parts (headings as fj-011 leaves them), AGENTS.md § 6 ("Update an existing consumer project" and the vendor mode block), `commands/spine-update.md` (preconditions: a vendor project is updated from the clone; refusals; the summary reports the printed `git add … && git commit` line and leaves the commit to the pilot), and the module docstrings of `scripts/spine.py` and `scripts/spine_cli/update.py`. Copy/rsync wording is left to task 3.

## Inputs

- `docs/memory/epics/fj-E02-vendor-default-install.md`, `docs/memory/ledger/decisions/2026-12-07-vendor-default-install.md`, `docs/memory/active_tasks/fj-011-vendor-default-install.md` (its `install_layout`, `_finish_optional_setup`, `--no-pre-commit` and test renames are the starting point)
- `scripts/spine_cli/update.py` (`run_update`, `_git_pull`, the "Vendor mode detected" refusal, the internal `install --update --force` pass)
- `scripts/spine_cli/install.py` (`run_vendor`, its `--update requires --spine-dir` check and vendored-copy guard)
- `scripts/spine_cli/vendor_copy.py` (`copy_vendor_tree`, `write_vendor_marker` and its `source=` line)
- `scripts/spine_cli/paths.py` (`package_spine_root`, `resolve_spine_dir`, `is_spine_root`), `scripts/spine_cli/constants.py` (`VENDOR_MARKER`)
- `scripts/spine_cli/task_start.py` (`_is_work_tree`, `_tracked_changes`, `_named`), `scripts/spine_cli/preflight.py` (`_git`), `scripts/spine_cli/lifecycle.py` (`BASE_BRANCH`)
- `scripts/spine.py` (`_cmd_vendor`, `vendor` and `update` parsers, module docstring)
- Tests: `tests/unit/test_spine_cli.py` (`_spine_fixture`, update and vendor tests), `tests/unit/test_install_vendor.py`, `tests/unit/test_task_start.py` (`isolated_git_config` and `git` helper pattern)
- Docs: `README.md`, `AGENTS.md`, `commands/spine-update.md`

## Expected Outputs

- `scripts/spine_cli/update.py`: `_update_vendor`, `vendor_update_blocker`, `vendor_update_command`, `_sync_opencode`, `_memory_bank_notes`, `_untracked_entries`, `_review_lines`, constants `VENDOR_COMMIT_MESSAGE` and `CLONE_PLACEHOLDER`; `_git_pull(..., ff_only=False)`; "Vendor mode detected" refusal removed; module docstring covers the vendor path
- `scripts/spine_cli/vendor_copy.py`: `read_vendor_source(project) -> str`, `is_vendored_copy(path) -> bool`
- `scripts/spine_cli/install.py`: `run_vendor` drops the unreachable `--update requires --spine-dir` check (docstring updated)
- `scripts/spine.py`: `vendor --update` routes to `run_update`; `vendor --no-pull`; docstring lines for `update --project-root` on vendor projects
- `tests/unit/test_spine_cli.py`: new "Vendor update" section (fixtures `isolated_git_config`, `vendor_repo`; tests listed in the acceptance criteria); `test_update_refuses_vendor_mode` and `test_vendor_update_requires_spine_dir` replaced
- `tests/unit/test_install_vendor.py`: static `test_vendor_update_requires_spine_dir` replaced by the doc tests of AC 7
- `README.md`, `AGENTS.md`, `commands/spine-update.md`: vendor update from the clone, refusals, no commit, the run-from-`.spine` stop

## Acceptance Criteria (verifiable, TDD-ready)

- [x] On a vendor project that is a git repo on a clean `develop`, `update --project-root=<project> --spine-dir=<clone> --no-pull` exits 0, adds a file new upstream to `.spine/`, prunes a file removed upstream, refreshes `.agents/skills/writing-plans/SKILL.md`, rewrites `.spine-vendor` with `source=<clone>`, creates no commit (HEAD unchanged) and prints the `Changed:` summary and `git add … && git commit -m "chore: update vendored Spine"`; an untracked file present before neither blocks nor appears in the `git add` line.
  - Test: `test_vendor_update_refreshes_tree_without_commit`, `test_vendor_update_ignores_untracked_files` (`tests/unit/test_spine_cli.py`)
- [x] Without `--spine-dir` the source is the clone running `spine.py` and the pull is `git -C <clone> pull --ff-only`; `--no-pull` skips it; `--dry-run` passes the checks, prints the pull and copy previews and writes nothing.
  - Test: `test_vendor_update_pulls_running_clone_ff_only` (monkeypatch `spine_cli.paths.package_spine_root`, which `resolve_spine_dir` reads at call time, and `spine_cli.update._git_pull` with a recorder), `test_git_pull_ff_only_runs_ff_only_command` (fake `subprocess.run`), `test_vendor_update_dry_run_writes_nothing`
- [x] A modified tracked file, or a current branch other than `develop` (a feature branch or a detached HEAD), makes the vendor update exit 1 before any write: no pull, `.spine/` file list and `.spine-vendor` bytes unchanged, stderr names the fix. `install --update` on a vendor project applies the same two refusals (no pull); symlink `install --update` is unchanged.
  - Test: `test_vendor_update_refuses_tracked_changes`, `test_vendor_update_refuses_branch_other_than_develop[feature|detached]`, `test_install_update_on_vendor_project_applies_refusals[dirty|feature]`
- [x] A vendor project that is not a git work tree is refused (exit 1, nothing written, message names `git init`).
  - Test: `test_vendor_update_refuses_outside_git_work_tree` (replaces `test_update_refuses_vendor_mode`)
- [x] Run with a vendored `.spine` as source (the running clone is `<project>/.spine`), `update` exits 1, writes nothing and prints `python3 <clone>/scripts/spine.py update --project-root=<project>` with the `.spine-vendor` `source=` path when it is a directory, else `<path-to-spine-clone>`.
  - Test: `test_update_from_vendored_spine_prints_clone_command`, `test_update_from_vendored_spine_uses_placeholder_when_source_missing`
- [x] `vendor --update --spine-dir=<clone>` runs the same path (refused on a dirty tree, refreshes without a commit on a clean `develop`); a symlink project in a git repo on a feature branch with a modified tracked file still updates (`update --no-pull` exits 0, `.spine` stays a symlink).
  - Test: `test_vendor_update_alias_runs_update_path` (replaces `test_vendor_update_requires_spine_dir`), `test_symlink_update_skips_vendor_checks`
- [x] README, AGENTS.md and `commands/spine-update.md` document `spine.py update --project-root=<project>` run from the clone for vendor projects, the clean-`develop` refusal, that nothing is committed (`chore: update vendored Spine`) and the stop when run from `.spine`; README no longer says `update` refuses a vendored tree; the full suite passes.
  - Test: `test_readme_documents_vendor_update_from_clone`, `test_agents_md_documents_vendor_update`, `test_spine_update_documents_vendor_path` (`tests/unit/test_install_vendor.py`); `python3 -m pytest tests -q`

## Test Strategy

- Fixtures (new, in the "Vendor update" section of `tests/unit/test_spine_cli.py`): `isolated_git_config` writes a tmp gitconfig with a fixed identity and `commit.gpgsign = false` and sets `GIT_CONFIG_GLOBAL` to it and `GIT_CONFIG_NOSYSTEM=1` (as `tests/unit/test_task_start.py`); `vendor_repo` builds `_spine_fixture(source)` plus `rules/old.md`, runs `git -c init.defaultBranch=develop init -q` in the project, `spine.main(["vendor", …, "--skills=writing-plans", "--targets=cursor,opencode", "--no-mkdocs-prompt", "--no-pre-commit"])`, overwrites `.spine-vendor` with `source=/stale/path`, then `git add -A` and commits; it returns `(source, project)`. Tests change the source afterwards (add `rules/04-new.md`, delete `rules/old.md`, edit `skills/writing-plans/SKILL.md`). Every update call passes `--no-pull` except the pull tests, which replace `_git_pull` (the fixture clone has a fake `.git`).
- Positive: refresh without commit and review summary; untracked file ignored; source defaults to the running clone with `pull --ff-only`; `--no-pull`; dry run; `vendor --update` alias refresh.
- Negative: tracked change, feature branch, detached HEAD, non-git project, running from a vendored `.spine` (both hint variants); "nothing written" is asserted by comparing a sorted file list of `.spine/` and the `.spine-vendor` bytes before and after, and by the `_git_pull` recorder staying empty.
- Regression: symlink update keeps no checks (`test_symlink_update_skips_vendor_checks`) and its plain `git pull` (`test_update_pulls_via_git`, `test_update_no_pull_does_not_call_git` unchanged); rsync tests (`tests/unit/test_rsync_mode.py`, `test_rsync_install_writes_canonical_source_without_nested_git`); plain `vendor` tests (`test_vendor_refuses_symlink_then_force_converts`, `test_vendor_adds_gitattributes_union`, `test_uninstall_preserves_docs_and_opencode`); fj-011 tests stay green. Replaced: `test_update_refuses_vendor_mode`, `tests/unit/test_spine_cli.py::test_vendor_update_requires_spine_dir`, `tests/unit/test_install_vendor.py::test_vendor_update_requires_spine_dir`.
- Command: `python3 -m pytest tests/unit/test_spine_cli.py tests/unit/test_install_vendor.py -v`, then `python3 -m pytest tests -q`

## Implementation Plan

### Task 1: Vendor refresh from the clone

**Files:**
- Modify: `scripts/spine_cli/update.py` (`_update_vendor`, `_git_pull` `ff_only`, `_sync_opencode`, `_memory_bank_notes`, `_untracked_entries`, `_review_lines`, constants; remove the "Vendor mode detected" refusal)
- Modify: `scripts/spine_cli/vendor_copy.py` (`read_vendor_source`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Add the `isolated_git_config` and `vendor_repo` fixtures and write the failing tests for AC 1 and AC 2: `test_vendor_update_refreshes_tree_without_commit`, `test_vendor_update_ignores_untracked_files`, `test_vendor_update_pulls_running_clone_ff_only`, `test_git_pull_ff_only_runs_ff_only_command`, `test_vendor_update_dry_run_writes_nothing`. Run them: FAIL (`update` refuses vendor projects).

**Step 2:** Extract `_sync_opencode` and `_memory_bank_notes` from `run_update` without changing their output; run the existing update tests: still green.

**Step 3:** Implement `_git_pull(..., ff_only=False)`, `_update_vendor` steps 1, 4–7 of the Objective (source, pull, refresh through `run_vendor`, shared steps, review summary) and call it from `run_update` when `.spine-vendor` exists. Run the AC 1–2 tests and the whole file: PASS.

### Task 2: Refusals

**Files:**
- Modify: `scripts/spine_cli/update.py` (`vendor_update_blocker`, called before the pull)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write `test_vendor_update_refuses_tracked_changes`, `test_vendor_update_refuses_branch_other_than_develop` (parametrized `feature`: `git checkout -qb feature/x`; `detached`: `git checkout -q --detach`) and replace `test_update_refuses_vendor_mode` with `test_vendor_update_refuses_outside_git_work_tree` (vendor install in a plain tmp dir). Also write `test_install_update_on_vendor_project_applies_refusals` (parametrized `dirty`, `feature`: `install --update` on the vendor fixture → exit 1, `.spine-vendor` bytes unchanged). Run: the tracked-change, branch and `install --update` tests FAIL.

**Step 2:** Implement `vendor_update_blocker` with the `task_start` / `preflight` / `lifecycle` helpers and the three messages of the Objective; `_update_vendor` `die`s on a returned message before the pull; `run_install` with `update_mode` on a project with `.spine-vendor` calls the same `vendor_update_blocker` before writing. Run: PASS.

### Task 3: Stop when run from a vendored `.spine`

**Files:**
- Modify: `scripts/spine_cli/vendor_copy.py` (`is_vendored_copy`), `scripts/spine_cli/update.py` (`vendor_update_command`, check right after the source is resolved)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write `test_update_from_vendored_spine_prints_clone_command` (monkeypatch `spine_cli.paths.package_spine_root`, which `resolve_spine_dir` reads at call time, to return `project / ".spine"`, no `--spine-dir`; restore a real `source=` line pointing at the fixture clone; assert exit 1, stderr contains `python3 <clone>/scripts/spine.py update --project-root=<project>`, nothing written) and `test_update_from_vendored_spine_uses_placeholder_when_source_missing` (keep the fixture's `source=/stale/path`; stderr contains `<path-to-spine-clone>`). Run: FAIL.

**Step 2:** Implement `is_vendored_copy` and `vendor_update_command`; `_update_vendor` `die`s with the command before the refusals. Run: PASS.

### Task 4: `vendor --update` alias and symlink regression

**Files:**
- Modify: `scripts/spine.py` (`_cmd_vendor`: `if args.update: return run_update(options)`; `vendor.add_argument("--no-pull", …)`)
- Modify: `scripts/spine_cli/install.py` (`run_vendor`: remove the `--update requires --spine-dir` check)
- Test: `tests/unit/test_spine_cli.py`, `tests/unit/test_install_vendor.py`

**Step 1:** Replace `test_vendor_update_requires_spine_dir` (test_spine_cli.py) with `test_vendor_update_alias_runs_update_path` (dirty tree → exit 1; clean `develop` with `--spine-dir --no-pull` → exit 0, HEAD unchanged, new upstream file present); write `test_symlink_update_skips_vendor_checks` (symlink install with `--symlink` in a git repo, commit, `git checkout -qb feature/x`, modify a tracked file, `update --no-pull` → exit 0). Delete the static `test_vendor_update_requires_spine_dir` from `test_install_vendor.py` (its doc-test replacement comes in Task 5). Run: the alias test FAILS.

**Step 2:** Route `vendor --update` to `run_update`, add `--no-pull`, drop the unreachable check. Run both files: PASS.

### Task 5: Docs

**Files:**
- Modify: `README.md` (§ 5 Updating: vendor projects run `python3 /path/to/spine/scripts/spine.py update --project-root=/path/to/project` from the clone, refusals, review-and-commit line, the stop from `.spine`; drop "It refuses a vendored tree"; vendor section Update / Windows / Notes follow it, `vendor --update --spine-dir` named as an alias; § Version Unreleased bullet)
- Modify: `AGENTS.md` § 6 ("Update an existing consumer project" gains the vendor command; vendor mode block's update line)
- Modify: `commands/spine-update.md` (§ 1 Preconditions: vendor project → run from the clone, clean `develop`; § 2 flow for vendor; § 4 summary reports the refusal or the printed commit line, commit left to the pilot)
- Modify: `scripts/spine.py` and `scripts/spine_cli/update.py` module docstrings
- Test: `tests/unit/test_install_vendor.py`

**Step 1:** Write `test_readme_documents_vendor_update_from_clone` (README contains `spine.py update --project-root=`, `chore: update vendored Spine`, `develop`; lacks `It refuses a vendored tree`), `test_agents_md_documents_vendor_update` (AGENTS.md contains `scripts/spine.py update --project-root=`), `test_spine_update_documents_vendor_path` (`commands/spine-update.md` contains `update --project-root=`, `develop` and `chore: update vendored Spine`). Run: FAIL.

**Step 2:** Edit the docs and docstrings. Run the doc tests: PASS.

**Step 3:** Run `python3 -m pytest tests -q` and `python3 .spine/scripts/spine_validate.py memory`: green. Manual smoke under the session scratchpad: vendor-install a scratch git repo on `develop`, commit, run `python3 scripts/spine.py update --project-root=<scratch> --no-pull` (exit 0, diff not committed), then the same with a modified tracked file (exit 1); record both in Execution evidence.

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

- 2026-12-08 — deviation — Refresh check against fj-011 (delivery summary and notes): the plan's Inputs, Expected Outputs and steps still match the code (`run_vendor` keeps the `--update requires --spine-dir` check, `_finish_optional_setup` and `vendor --no-pre-commit` exist, `install_layout` routes a vendor project's `install --update` to `run_vendor`). Small addition: fj-011's out-of-scope note says `install --update` run from the project's vendored `.spine` dies in `run_vendor` with the `--spine-dir points at the project's vendored .spine` message; `run_install` will print the same clone command as `update` (`vendor_update_command`) in that case, after the refusals. Same exit code, nothing written; no scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — deviation — `test_install_adds_gitattributes_union_once[vendor]` ran `install --update` on a vendor project outside git, which the planned refusal (`vendor_update_blocker` in `install --update`, Task 2 Step 2) now rejects. The test now runs every parameter in a committed git repo on `develop` (`isolated_git_config`); its assertion (one union line, existing line kept) is unchanged. → no promotion (stays in the task)
- 2026-12-08 — out-of-scope — `update` has no `--skills` flag, so a vendor update (like the symlink path) runs with `skills=all`: in the smoke run a `--core` project got every catalog skill added to `.agents/skills/` (1,625 changed paths). Keeping the installed skill set on update is fj-E02 task 3 (fj-013); the review summary makes the effect visible before any commit. → no promotion (fj-013 scope)
- 2026-12-08 — out-of-scope — README § MkDocs ("Existing project already using Spine") and `commands/spine-update.md` § Adopt MkDocs still suggest `python3 .spine/scripts/spine.py install --update`; on a vendor project that now stops with the clone command (before this task it died on the `--spine-dir points at the project's vendored .spine` guard). Those MkDocs lines need the clone form; left for fj-E02 task 3 or 4 docs. → suggested task

## Execution evidence

**Tests executed:**

- `python3 -m pytest tests/unit/test_spine_cli.py tests/unit/test_install_vendor.py -q`
- `python3 -m pytest tests -q`
- `python3 scripts/spine_validate.py memory`

**Test results:**

- New tests failed first (15 of 16 in the vendor update section: `update` refused vendor projects, `vendor` lacked `--no-pull`; the 3 doc tests failed before the doc edits), then passed.
- Full suite: 912 passed (896 before). New: 16 in `test_spine_cli.py` (refresh without commit, untracked ignored, running clone with `--ff-only`, `_git_pull(ff_only=True)`, dry run, tracked-change and branch refusals [feature, detached], non-git refusal, `install --update` refusals [dirty, feature], `install --update` and `update` from a vendored `.spine` [clone command, placeholder], `vendor --update` alias, symlink update without checks), 3 doc tests in `test_install_vendor.py`; replaced `test_update_refuses_vendor_mode` and both `test_vendor_update_requires_spine_dir`; `test_install_adds_gitattributes_union_once` now runs in a committed git repo.
- `spine_validate.py memory`: OK, within budget.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-012-vendor-update-from-clone (uncommitted working tree)
  - Command: in a scratch git repo on `develop`: `spine.py install --core --no-mkdocs-prompt --project-root=.`, commit, then `python3 <clone>/scripts/spine.py update --project-root=. --no-pull --no-mkdocs-prompt`; then the same with a modified tracked file, on `feature/x`, and `python3 .spine/scripts/spine.py update`
  - Summary: clean update exit 0, steps 1/5–5/5, `Changed:` summary plus the `git add … && git commit -m "chore: update vendored Spine"` line, HEAD unchanged, an untracked `notes.txt` absent from the add line; dirty tree exit 1 (names the files), feature branch exit 1 (`git checkout develop`), run from `.spine` exit 1 with the clone command.
  - Raw output: session scratchpad (not kept)

## Delivery summary

`spine.py update --project-root=<project>`, run from the Spine clone, now refreshes a vendor project: it stops when run from a vendored `.spine` (printing the clone command), refuses a non-git project, modified tracked files and any branch other than `develop` before any write, pulls the clone with `--ff-only` (`--no-pull` skips), refreshes `.spine/` and the IDE trees through `run_vendor`, and prints a `Changed:` summary plus `git add … && git commit -m "chore: update vendored Spine"` without committing. `install --update` on a vendor project applies the same refusals; `vendor --update` is an alias (with `--no-pull`); symlink and rsync updates are unchanged. README, AGENTS.md and `/spine-update` document it. Delivery entry: `ledger/deliveries/2026-12-08-fj-012-vendor-update-from-clone.md`.

- **Evidence (from `## Execution evidence`):** `python3 -m pytest tests -q` 912 passed (896 before; 16 new behaviour tests, 3 doc tests, 3 replaced); `spine_validate.py memory` OK; manual scratch-repo runs of clean, dirty, feature-branch and run-from-`.spine` updates (agent, 2026-12-08, terminal only).
- **Notes promoted:** two deviations (refresh check adds the clone command to `install --update` from a vendored `.spine`; gitattributes regression test moved into a git repo) stay in the task; out-of-scope `update` installing every skill belongs to fj-013; out-of-scope MkDocs doc lines suggesting `.spine/scripts/spine.py install --update` → suggested follow-up for fj-013/fj-014 docs.
- **Learnings and decisions:** none; the behaviour is decision item 3 of `DEC 2026-12-07-vendor-default-install`.
- **Idea Bank:** I46 stays In Progress (open tasks remain)
