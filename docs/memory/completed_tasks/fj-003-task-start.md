---
task_id: fj-003
title: spine.py task start prepares the branch and opens execution
goal: One call syncs develop with the remote, prepares the task branch and switches the task to IN_PROGRESS, task review gates and moves it to REVIEW, and /spine-execute stops describing those steps in prose.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-003-task-start
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-002]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: []
---

# fj-003-task-start

## Discovery notes

`@grill-me` with the pilot on 2026-12-05 (`/spine-epic fj-E01` re-run). The decision `2026-12-04-lifecycle-scripts-replace-agent-hooks` and the epic already fix the sync policy, exit codes, `--dry-run` and the never-push rules; only the gaps below were asked.

1. **`task review` belongs to this task.** The end of `/spine-execute` (Completion Gate, then `status: REVIEW` and `updated_at`) was still model prose and no verb owned it. This task adds `spine.py task review <file>`: it runs the Completion Gate (at least one dated `## Execution notes` entry or `No deviations from plan.`, and `## Execution evidence` with `Tests executed` and `Test results`), blocks with code 1 naming what is missing, otherwise sets `status: REVIEW` and `updated_at`; idempotent on a `REVIEW` task. The gate is a shared function: `task close` (fj-004) reuses it. The lifecycle now has five verbs (`new`, `start`, `review`, `close`, `ship`); fj-006 updates the docs.
2. **`task start` replaces the preflight step of `/spine-execute`.** It fetches and checks ahead/behind itself, so step 0 becomes `task start` with the same exit codes. Offline (fetch fails): `WARN`, exit 2, continue on the local `develop`. Not being on the task branch is not a warning: `start` switches branches itself. This also keeps fj-008's unattended epic loop free of per-task questions.
3. **Dirty tree is branch-aware.** Already on the task branch (resume after an interruption: execution never commits, `task ship` does): tracked changes are allowed; skip the sync, warn (exit 2, uncommitted work, `develop` not synced) and only ensure the status and the execution sections. On any other branch: a tracked change blocks with code 1, naming the files and suggesting `/spine-commit` (e.g. plan files left uncommitted after `/spine-epic`). Untracked files never block (checkout carries them).
4. **Existing branch behind `develop`: merge, abort on conflict.** `git merge develop` into the feature branch (a merge commit on the feature branch only, as `/spine-execute` does today). On a conflict, `git merge --abort` restores the tree and the verb exits 1 printing the merge command for the pilot; a conflicted tree is never left behind.

## Objective

Add two lifecycle verbs on the fj-002 foundation (`lifecycle.Report`, `frontmatter.set_field`, the `preflight` exit codes):

- `spine.py task start <file> [--dry-run] [--project-root]`: preconditions first, then `git fetch origin`, `git pull --ff-only origin develop` (stop on divergence), branch creation from `develop` or switch plus `git merge develop` (abort on conflict), `status: IN_PROGRESS` with `updated_at`, and the `## Execution notes` and `## Execution evidence` headings when missing. Branch-aware dirty tree per discovery note 3.
- `spine.py task review <file> [--dry-run] [--project-root]`: the Completion Gate as a public function `completion_gate(text) -> list[str]` (missing items, empty when it passes) that fj-004's `task close` imports, then `status: REVIEW` with `updated_at`.

`/spine-execute` step 0 (preflight) becomes `task start`, the Branch Setup step and the IN_PROGRESS/REVIEW status prose leave the command, and the Completion Gate step runs `task review`. With the script missing the command stops and suggests `python3 .spine/scripts/spine.py update` (no prose fallback, per the DEC).

**Planner choices (confirm at the approval gate):**

1. **Status gate of `start`:** `PLANNING` and `IN_PROGRESS` proceed; `REVIEW` and `DONE` block with code 1 (a `REVIEW` task is harvested, or reopened by hand with `status: IN_PROGRESS`), so the epic loop can never silently move a reviewed task back.
2. **The task file's own changes do not count as uncommitted work on the task branch.** `start` writes the task file and execution appends notes to it, so a re-run right after `start` sees only that file changed: it skips the sync with a plain status line and exits 0. Any other tracked change on the task branch is the discovery-note-3 warning (exit 2). Off the task branch the task file counts like any other file (uncommitted plan files block).
3. **`--dry-run` never fetches:** no fetch, checkout, merge or write; it reports against the last fetched refs.
4. **Re-run does not bump `updated_at`:** an `IN_PROGRESS` task keeps its date, so a re-run writes nothing.
5. **Gate placeholders:** template placeholder lines (`` `[command]` ``, `[passed/failed …]`) and the template's own mention of `` `No deviations from plan.` `` do not satisfy the gate; only a whole `No deviations from plan.` line or a `- YYYY-MM-DD` entry with real digits does.
6. **Divergence check before any change:** `preflight._ahead_behind` gains an optional `left` ref (default `HEAD`, preflight unchanged) so `develop...origin/develop` is compared without a checkout.

## Inputs

- `scripts/spine_cli/lifecycle.py` (`Report`, `MAX_REPORT_LINES`), `scripts/spine_cli/frontmatter.py` (`set_field`), `scripts/spine_cli/task_new.py` (structure and CLI handler pattern)
- `scripts/spine_cli/preflight.py` (`_git`, `_fetch`, `_ahead_behind`, `REMOTE`, `EXIT_*`)
- `scripts/spine_cli/memory.py` (`read_frontmatter`, `read_text`), `scripts/spine_cli/task_ids.py` (`TASK_FILE_RE`), `scripts/spine_cli/paths.py` (`resolve_project_root`)
- `scripts/spine_validate.py` (`validate_task`, imported lazily as `mkdocs_setup.py` does)
- `scripts/spine.py` (`task` sub-subcommands, `_cmd_task`)
- `commands/spine-execute.md`
- `templates/docs/memory/active_tasks/_task-template.md` (execution section headings and placeholders)
- Fixture patterns: `tests/unit/test_preflight.py` (`clones`: bare origin and two clones on `develop`), `tests/unit/test_task_new.py` (isolated `GIT_CONFIG_GLOBAL`, injected `today`)
- Tests to keep green: `test_preflight.py`, `test_execution_notes.py`, `test_task_contract_alignment.py`, `test_model_tier.py`, `test_task_new.py`

## Expected Outputs

- New: `scripts/spine_cli/task_start.py` (`start_task`, `run_task_start`), `scripts/spine_cli/task_review.py` (`completion_gate`, `review_task`, `run_task_review`)
- New tests: `tests/unit/test_task_start.py`, `tests/unit/test_task_review.py`
- Modified: `scripts/spine.py` (`task start`, `task review`), `scripts/spine_cli/lifecycle.py` (`load_active_task`: the shared task-file precondition), `scripts/spine_cli/preflight.py` (`_ahead_behind` optional `left`), `commands/spine-execute.md`, `tests/unit/test_preflight.py` (`spine-execute` leaves `PREFLIGHT_COMMANDS`), `tests/unit/test_task_contract_alignment.py` (execute contract tests)
- Consumed later: fj-004 imports `completion_gate` from `spine_cli.task_review` and `load_active_task` from `spine_cli.lifecycle`; fj-008's epic loop calls `task start` and `task review` per task through `/spine-execute`.
- No change to `README.md`, `AGENTS.md` or `rules/`: fj-006 documents the five verbs.

## Acceptance Criteria (verifiable, TDD-ready)

- [x] **Preconditions before any change.** `task start` stops with code 1, naming the reason and changing nothing (branch, refs of `develop`, file bytes), when: the file is not a task file under `docs/memory/active_tasks/`, `spine_validate.py task` reports errors, `base` is not `develop` or `branch` is not `feature/…`, `status` is `REVIEW` or `DONE`, the project is not a git work tree, or a tracked change exists while the current branch is not the task branch (the files are named, `/spine-commit` is suggested). Untracked files never block. On the task branch, tracked changes other than the task file skip the sync with `WARN:` (uncommitted work, `develop` not synced), exit 2, and only status and sections are ensured.
  - Test: `test_task_start_blocks_on_invalid_task_file`, `test_task_start_blocks_on_non_gitflow_branch_or_base`, `test_task_start_blocks_on_review_or_done_status`, `test_task_start_blocks_tracked_changes_off_the_task_branch`, `test_task_start_ignores_untracked_files`, `test_task_start_on_task_branch_with_uncommitted_work_warns_and_skips_sync`.
- [x] **Remote sync is `ff-only`.** It runs `git fetch origin`; a `develop` only behind `origin/develop` is fast-forwarded with `git pull --ff-only origin develop`; a `develop` that diverged stops with code 1 before any checkout and prints `git merge origin/develop`, creating no merge commit; a failed fetch prints `WARN:` (offline), exits 2 and continues on the local `develop`.
  - Test: `test_task_start_fast_forwards_develop_from_origin`, `test_task_start_blocks_when_develop_diverged_from_origin`, `test_task_start_offline_warns_and_uses_local_develop`.
- [x] **Branch setup.** A missing branch is created from the updated `develop` and checked out; an existing branch is checked out and, when behind `develop`, receives `git merge --no-edit develop` (merge commit on the feature branch only); a conflict runs `git merge --abort`, exits 1 and prints `git merge develop`, leaving a clean tree on the feature branch with no merge in progress.
  - Test: `test_task_start_creates_branch_from_updated_develop`, `test_task_start_switches_to_existing_branch_and_merges_develop`, `test_task_start_aborts_merge_on_conflict`.
- [x] **Status and execution sections, idempotent.** It sets `status: IN_PROGRESS` and `updated_at` (from a `PLANNING` task) and appends `## Execution notes` and `## Execution evidence` headings only when missing, leaving every other byte of the file unchanged; a re-run on the task branch where only the task file changed writes nothing, skips the sync with a status line and exits 0.
  - Test: `test_task_start_sets_in_progress_and_adds_execution_sections`, `test_task_start_keeps_existing_execution_sections`, `test_task_start_is_idempotent`.
- [x] **Safety, report, dry run, CLI.** No run ever pushes, forces or deletes a branch (origin refs unchanged; the module source holds no `push`, `--force`, `-D` or `branch -d`); the report has at most 10 lines; `--dry-run` fetches, checks out, merges and writes nothing and says what it would do; `spine.py task start` and `spine.py task review` return 0 ok, 1 blocked, 2 warn.
  - Test: `test_task_start_never_pushes_forces_or_deletes`, `test_task_start_dry_run_changes_nothing`, `test_task_start_report_is_short`, `test_cli_task_start_and_review_exit_codes`.
- [x] **`task review` and the shared Completion Gate.** `completion_gate(text)` returns the missing items: no dated `## Execution notes` entry (`- YYYY-MM-DD …` with real digits) and no whole `No deviations from plan.` line; `## Execution evidence` without real content after `Tests executed` or after `Test results` (template placeholders do not count). `task review` on an `IN_PROGRESS` task blocks with code 1 naming each missing item, else sets `status: REVIEW` and `updated_at`; on a `REVIEW` task it writes nothing and exits 0; on `PLANNING` or `DONE` it blocks with code 1. The same preconditions helper as `start` validates the file.
  - Test: `test_completion_gate_names_missing_notes_and_evidence`, `test_completion_gate_ignores_template_placeholders`, `test_completion_gate_accepts_no_deviations_line`, `test_task_review_sets_review_and_updated_at`, `test_task_review_blocks_until_gate_passes`, `test_task_review_is_idempotent_on_review_task`, `test_task_review_blocks_planning_or_done_task`.
- [x] **`/spine-execute` calls the verbs.** Step 0 runs `spine.py task start <plan_file_path>` (exit 0 continue; 1 stop, show the `BLOCKED:` lines and the printed command, run it only with the user's go-ahead, then re-run; 2 show the `WARN:` lines and continue without asking); the Branch Setup step, the `git checkout` / `git pull` / `git merge` prose, the "add both headings" bullet and the IN_PROGRESS/REVIEW status prose are gone; the Completion Gate step runs `spine.py task review <plan_file_path>` and still names the notes and evidence it checks; with the script missing the command stops and suggests `python3 .spine/scripts/spine.py update`. `spine-plan` and `spine-harvest` keep their preflight step.
  - Test: `test_spine_execute_starts_with_task_start`, `test_spine_execute_drops_branch_setup_and_status_prose`, `test_spine_execute_completion_gate_runs_task_review`, `test_spine_execute_stops_and_suggests_update_without_the_script` (in `test_task_contract_alignment.py`); `test_command_runs_preflight_before_its_first_other_step` runs for `spine-plan` and `spine-harvest` only; `test_execution_notes.py` stays green.

## Test Strategy

- Positive: branch created from a fast-forwarded `develop`; existing branch merged with `develop`; status, `updated_at` and sections written; gate passes with a dated note or `No deviations from plan.` plus real evidence; `REVIEW` set.
- Negative: invalid file, non-GitFlow fields, `REVIEW`/`DONE` status on `start`, `PLANNING`/`DONE` on `review`, tracked changes off the task branch, diverged `develop`, merge conflict (aborted, clean tree), gate failures named one by one, template placeholders rejected.
- Regression: idempotent re-runs of both verbs (file bytes and `git log` unchanged), dry run changes nothing, origin refs never move, `preflight` output and codes unchanged (`test_preflight.py` with the `left` default), `task new` and `next-id` unchanged, execution-notes contract tests green.
- Fixtures: bare origin with a clone on `develop` (pattern of `test_preflight.py`'s `clones`), the task file committed on `develop` from a minimal valid task text, `GIT_CONFIG_GLOBAL` pointing at a temp config with `user.name`, `user.email` and `commit.gpgsign=false` so the verb's merge commit works (pattern of `test_task_new.py`), offline simulated by `git remote set-url origin <missing path>`, `today` injected as a parameter of `start_task` and `review_task`.
- Command: `pytest tests/` (target: all green; baseline 660 passed after fj-002, more if fj-007 landed).
- Manual check after the tests: in a scratch clone (bare origin plus clone, Spine installed) run `spine.py task start <task> --dry-run`, then `task start` (branch created, `IN_PROGRESS`), a second `task start` (exit 0, nothing written), `task review` (blocked, names the gate items), fill notes and evidence, `task review` again (`REVIEW`). Record it in `## Execution evidence`.

## Implementation Plan

### Task 1: Shared task-file precondition

**Files:**
- Modify: `scripts/spine_cli/lifecycle.py`
- Test: `tests/unit/test_task_start.py`

**Step 1:** Write failing tests for an invalid file (outside `active_tasks/`, not a task file name, validator errors) and non-GitFlow `branch`/`base` through `start_task`.
**Step 2:** Add `load_active_task(root, file, report) -> tuple[Path, dict[str, str]] | None`: resolve the path (relative to `root` when not absolute), require `docs/memory/active_tasks/` and `TASK_FILE_RE`, run `spine_validate.validate_task` (lazy import) and block on its errors, require `base == develop` and `branch` starting with `feature/`, return the path and frontmatter. Run the tests.

### Task 2: Gate and dirty tree of `task start`

**Files:**
- Create: `scripts/spine_cli/task_start.py`
- Test: `tests/unit/test_task_start.py`

**Step 1:** Failing tests for `REVIEW`/`DONE` blocking, not a work tree, tracked changes off the task branch (files named, `/spine-commit` suggested), untracked files allowed, tracked changes on the task branch (warn, exit 2, sync skipped, status still set) and the task-file-only case (exit 0).
**Step 2:** `start_task(root, file, *, today, dry_run) -> Report`: `load_active_task`, status check, `git status --porcelain` split into tracked (non-`??`) paths, branch-aware decision. Run the tests.

### Task 3: Remote sync

**Files:**
- Modify: `scripts/spine_cli/preflight.py` (`_ahead_behind(root, ref, left="HEAD")`)
- Modify: `scripts/spine_cli/task_start.py`
- Test: `tests/unit/test_task_start.py`

**Step 1:** Failing tests: `develop` behind origin is fast-forwarded; diverged `develop` blocks before checkout with `git merge origin/develop` and no merge commit; unreachable origin warns, exits 2 and continues on local `develop`. Run `test_preflight.py` to confirm the default `left` changes nothing.
**Step 2:** Reuse `preflight._fetch`; compare `develop...origin/develop` with `left`; on behind only, `git checkout develop` and `git pull --ff-only origin develop`; on a failed pull block with its stderr summary. Run the tests.

### Task 4: Branch setup

**Files:**
- Modify: `scripts/spine_cli/task_start.py`
- Test: `tests/unit/test_task_start.py`

**Step 1:** Failing tests: new branch created from the updated `develop`; existing branch behind `develop` gets a merge commit; a conflicting existing branch is restored by `git merge --abort` (no `MERGE_HEAD`, clean tree), exit 1 and `git merge develop` printed.
**Step 2:** Branch exists when `refs/heads/<branch>` or `refs/remotes/origin/<branch>` resolves: `git checkout <branch>` (git creates the tracking branch for a remote-only one); else `git checkout -b <branch> develop`. When `develop` is ahead of the branch: `git merge --no-edit develop`, abort on failure. Run the tests.

### Task 5: Status, sections, report and dry run

**Files:**
- Modify: `scripts/spine_cli/task_start.py`
- Test: `tests/unit/test_task_start.py`

**Step 1:** Failing tests: `IN_PROGRESS` and `updated_at` set, headings appended only when missing, body otherwise byte-identical, idempotent re-run, dry run changes nothing (branch, refs, file bytes), report at most 10 lines, never pushes/forces/deletes (origin refs before and after, module source scan).
**Step 2:** `set_field` for `status` and `updated_at` only when status is `PLANNING`; append `\n## Execution notes\n` and `\n## Execution evidence\n` when the heading line is absent; dry run records `would …` lines and skips every git write and file write. Run the tests.

### Task 6: `task review` and the Completion Gate

**Files:**
- Create: `scripts/spine_cli/task_review.py`
- Test: `tests/unit/test_task_review.py`

**Step 1:** Failing tests for `completion_gate` (missing notes, missing evidence labels, placeholders rejected, `No deviations from plan.` accepted, a real dated entry accepted) and for `review_task` (sets `REVIEW`, blocks with every missing item, idempotent on `REVIEW`, blocks `PLANNING`/`DONE`).
**Step 2:** `completion_gate(text: str) -> list[str]` (public, documented for fj-004): read the two sections up to the next `## ` heading; notes pass on a line matching `^- \d{4}-\d{2}-\d{2}\b` or a stripped line equal to `No deviations from plan.`; evidence passes when `Tests executed` and `Test results` are each followed (same line or the lines up to the next `**` label or heading) by text that is not a bracketed template placeholder. `review_task(root, file, *, today, dry_run) -> Report` uses `load_active_task`. Run the tests.

### Task 7: CLI wiring

**Files:**
- Modify: `scripts/spine.py`
- Test: `tests/unit/test_task_start.py`, `tests/unit/test_task_review.py`

**Step 1:** Failing CLI tests through `spine.main([...])` for both verbs and their exit codes.
**Step 2:** Add `start` and `review` sub-parsers (positional `file`, `--dry-run`, `--project-root`), update the `task_action` metavar and usage lines, dispatch in `_cmd_task` with `date.today().isoformat()`; `run_task_start` / `run_task_review` print `report.render()` and return `exit_code()`. Run `test_task_new.py` and `test_task_ids.py` too.

### Task 8: `/spine-execute` calls the verbs

**Files:**
- Modify: `commands/spine-execute.md`
- Modify: `tests/unit/test_task_contract_alignment.py`, `tests/unit/test_preflight.py`

**Step 1:** Write the four execute contract tests and drop `spine-execute` from `PREFLIGHT_COMMANDS`; see the new tests fail.
**Step 2:** Rewrite step 0 as **Start (mandatory)** with the exit-code handling and the missing-script stop; fold the file checks of step 1 and the whole Branch Setup step into it; remove the legacy "add both headings" bullet from Context Reading; replace step 7's status prose with "fill `## Execution evidence`, then run `task review`"; make the Completion Gate step run `spine.py task review <plan_file_path>` (exit 1: fill what it names and re-run) while still naming `## Execution notes`, `No deviations from plan.`, `## Execution evidence`, `Tests executed` and `Test results`. Keep the words `frontmatter`, `branch`, `base`, `tags` and `## Implementation Plan`. Run `pytest tests/`.

### Task 9: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-003-task-start.md`, `python3 scripts/spine_validate.py memory`, the manual scratch-clone run from the Test Strategy.
**Step 2:** Fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-05 — decision — `task start` on the task branch with a fully clean tree still syncs (checkout `develop`, fast-forward, merge `develop` into the branch): that is the resume-after-`/spine-commit` case. Only "the task file is the single tracked change" skips the sync, which is what planner choice 2 and the idempotency criterion require. Covered by `test_task_start_resumes_a_committed_in_progress_task_and_syncs_develop`. → no promotion
- 2026-12-05 — decision — `load_active_task` imports `spine_validate` lazily and captures its stderr to name the validator errors in the `BLOCKED:` line (the validator only prints, it returns a count). → no promotion
- 2026-12-05 — rework — `test_task_start_switches_to_existing_branch_and_merges_develop` first expected a merge commit from a branch with no commits of its own; git fast-forwarded. The fixture now commits on the branch first. Code unchanged. → no promotion
- 2026-12-05 — decision — `/spine-execute` steps renumbered 0-7 (old 1, 2 and 7 folded into `task start` / the evidence step); the `out-of-scope` bullet now points at step 6. → no promotion
- 2026-12-05 — out-of-scope — `skills/executing-plans/SKILL.md` line 74 says "see `/spine-execute` step 6.5" (already wrong before this task: it was 5.5; now the notes step is 3.5), and `README.md` / `AGENTS.md` still say `/spine-execute` runs `preflight` as step 0. fj-006 rewrites the docs for the five verbs; fix the skill reference there. → suggested task (fj-006 already edits executing-plans, README and AGENTS)

## Execution evidence

**Tests executed:**

- `pytest tests/` (TDD: `tests/unit/test_task_start.py`, `tests/unit/test_task_review.py` and the four execute contract tests were written and seen failing before the code)
- `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-003-task-start.md`
- `python3 scripts/spine_validate.py memory`

**Test results:**

- 715 passed (660 baseline after fj-002 plus the new tests); task contract OK; memory bank within budget.
- `test_preflight.py` green with `_ahead_behind(left="HEAD")` default; `spine-plan` and `spine-harvest` keep their preflight step.

**Manual / external evidence:**

- Who ran it: Claude (agent) | When: 2026-12-05 | Commit/branch: feature/fj-003-task-start (uncommitted work tree)
  - Command: in a scratch clone (bare origin plus clone on `develop`, copy of this task file) `spine.py task start <task> --dry-run`, `task start`, `task start` again, `task review` (blocked), fill notes and evidence, `task review`
  - Summary: dry run wrote nothing (exit 0); `start` created the branch and set `IN_PROGRESS` (exit 0); second `start` skipped the sync and wrote nothing (exit 0); first `review` exit 1 naming the three missing gate items; second `review` exit 0 with `status: REVIEW`; origin branches unchanged (`develop` only). Also ran `task start` on this task itself: exit 2, `WARN: uncommitted work`, status set.
  - Raw output: not stored; reproduce with the commands above in a fresh scratch clone

## Delivery summary

Delivered `spine.py task start` and `task review` (shared `load_active_task`, public `completion_gate`); `/spine-execute` calls both. Delivery entry: `ledger/deliveries/2026-12-05-fj-003-task-start.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 715 passed (baseline 660, tests written first); task contract and `spine_validate.py memory` OK; scratch-clone run matched every exit code (dry run wrote nothing, second `start` wrote nothing, `review` blocked then passed); `task start` run on this task itself.
- **Notes promoted:** three `decision` notes and the `rework` note (test fixture) → no promotion; the `out-of-scope` note on the stale `executing-plans` step reference and README/AGENTS preflight wording → suggested task (fj-006 already edits those files).
- **Learnings and decisions:** none (no incident; no decision met the three `@grill-me` criteria).
- **Idea Bank:** I39 stays `In Progress` (fj-004, fj-005, fj-006, fj-008 are open).
- **MkDocs:** not in use in this repo.
