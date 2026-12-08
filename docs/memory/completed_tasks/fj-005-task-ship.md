---
task_id: fj-005
title: spine.py task ship gates, commits and merges the closed task
goal: One call refreshes the indexes, refuses unfilled or invalid deliveries, commits, syncs develop ff-only, merges the branch into develop and deletes it, and /spine-harvest Part B stops describing those steps in prose.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-005-task-ship
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-004]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: []
---

# fj-005-task-ship

## Discovery notes

`@grill-me` with the pilot on 2026-12-05 (`/spine-epic fj-E01` re-run). The decision `2026-12-04-lifecycle-scripts-replace-agent-hooks` fixes the sync policy (fetch, `--ff-only`, stop on a branch behind `origin/develop` or a diverged `develop`), the never-push/force/`--no-verify` rules, the exit codes and `--dry-run`; only the gaps below were asked.

1. **Stage everything: `git add -A`.** Execution never commits, so the tree holds the task's code and the harvest docs; `ship` stages the whole tree (`.gitignore` applies) for the one delivery commit, as harvest does today. The report gives the staged file count; `--dry-run` lists the files. The pre-commit hook stays the safety net.
2. **`ship` runs `memory index` first.** The model writes learning and decision entries after `task close` (fj-004), which leaves ledger `INDEX.md` files stale; the hook rejects that. `ship` regenerates the indexes before its marker and validator gate, so the model never runs the index by hand.
3. **Assumed (not asked):** `ship` blocks unless the task is `DONE` in `completed_tasks/` (so `task close` ran); with nothing left to commit and the branch not yet merged, a re-run skips the commit and continues with the merge; a branch already merged and deleted, with `develop` checked out and a clean tree, is a finished ship (exit 0).

## Objective

Add `spine.py task ship <file> [-m <message>] [--dry-run] [--project-root]`, the mechanical half of `/spine-harvest` Part B, on the fj-002 foundation (`lifecycle.Report`, the `preflight` exit codes), fj-003's sync helpers (`preflight._fetch`, `_ahead_behind` with its optional `left` ref) and fj-004's close outputs (`FILL_IN_MARKER`, `find_delivery_entry`, `check_gitflow`, the delivery entry and the task's `## Delivery summary`). In order, every precondition checked before the first write:

1. **Preconditions (no write):** git work tree; the task is `DONE` in `docs/memory/completed_tasks/` (the original `active_tasks/` path is accepted and mapped to it, as harvest passes it); `branch`/`base` follow GitFlow (`check_gitflow`); the current branch is the task's `branch`, or `develop` (resume after an interrupted merge, see choice 3); a delivery entry exists (`find_delivery_entry`).
2. **Index, then gate:** `memory.write_indexes` (on the task branch only), then the gate: a `[Fill in` marker in the delivery entry or the task's `## Delivery summary`, or a `spine_validate.py memory` error → code 1 naming the files.
3. **Commit:** `git add -A`, report the staged count, `git commit -m <message>` (the pre-commit hook runs; never `--no-verify`); nothing staged → skip and continue.
4. **Sync (decision § 3):** `git fetch origin` (offline → `WARN:`, exit 2, continue locally); diverged `develop` → code 1 printing `git merge origin/develop`; feature branch behind `origin/develop` (or the local `develop`) → code 1 (merge `develop` into the branch, re-run the tests, re-run `ship`); `develop` only behind → `git checkout develop`, `git pull --ff-only origin develop`.
5. **Merge and cleanup:** `git merge --no-edit <branch>` on `develop` (a failure runs `git merge --abort` when a merge is in progress, code 1); `git branch -d <branch>` only when `git merge-base --is-ancestor <branch> develop` holds; final check: `develop` checked out and `git status --porcelain` empty, else `WARN:` naming what is off.

`/spine-harvest` step 6 (Part B) calls the verb with the model-written Conventional Commits message and drops the commit, merge, cleanup and final-state prose; the model keeps writing the message and reporting the outcome in step 7. With the script missing the command stops and suggests `python3 .spine/scripts/spine.py update` (no prose fallback, per the DEC).

**Planner choices (confirm at the approval gate):**

1. **Commit before the remote sync.** The delivery commit lands on the feature branch first, so every sync stop leaves a clean tree with the delivery committed: the pilot's `git merge develop` on the branch works, and a re-run skips the commit (discovery note 3) and continues at the sync. Checking the remote first would leave the pilot merging into a dirty tree.
2. **"Behind" is checked against `origin/develop` and the local `develop`.** The epic loop (fj-008) merges tasks into `develop` without pushing, so the local `develop` can be ahead of `origin/develop`; a branch behind either one stops with code 1 and prints `git merge <that ref>`. After this check the merge into `develop` is a fast-forward, which keeps `git merge` as harvest does today (no `--no-ff`).
3. **Resume states.** On the task branch: full run. On `develop` with the task branch present and not merged (stop after the checkout): skip index and commit, block on tracked changes, continue at the sync. On `develop` with the branch merged: delete it. On `develop` with the branch gone: exit 0 when the task file is in `develop`'s `HEAD` and the tree is clean (finished ship, discovery note 3), else code 1. Any other branch: code 1.
4. **Marker scope (LEARN-010).** The gate scans the whole delivery entry (frontmatter included) and only the `## Delivery summary` section of the task, and ignores text inside inline code spans and fenced blocks, so a task about markers that quotes `` `[Fill in` `` does not block; the detector is also run on this repo's harvested files.
5. **Validator errors are named.** `spine_validate.validate_memory` (lazy import, as `mkdocs_setup.py` does) runs with its output captured (`contextlib.redirect_stderr`); its `ERROR:` lines become `BLOCKED:` lines, so the files are named. Warnings never block.
6. **`-m` is required only when a commit is needed.** A resume with nothing to commit needs no message; a needed commit without `-m` is a `BLOCKED:` line, exit 1 (fj-002's pattern for missing values). No Conventional Commits check: the model writes the message, rule 01 governs it.
7. **`--dry-run` never fetches** (fj-003's choice): no fetch, index write, `git add`, commit, checkout, merge or delete; it prints the 10-line report against the last fetched refs (stale indexes and gate result included), then the files `git add -A` would stage, one per line below the report (the list is the dry run's payload, not part of the capped report).
8. **The closed-task path resolver is shared.** `close` (fj-004) and `ship` both map an `active_tasks/` path to its `completed_tasks/` copy; when fj-004 leaves that logic private in `task_close.py`, move it to `lifecycle.py` as `resolve_task_path` and use it from both.

## Inputs

- fj-004 (declared dependency): `scripts/spine_cli/task_close.py` (`FILL_IN_MARKER`, `DELIVERY_SUMMARY_HEADING`, `find_delivery_entry`, its active-or-completed path resolution), `scripts/spine_cli/lifecycle.py` (`check_gitflow`, `Report`, `MAX_REPORT_LINES`)
- fj-003: `scripts/spine_cli/preflight.py` (`_git`, `_fetch`, `_ahead_behind(root, ref, left=…)`, `REMOTE`, `EXIT_*`), `scripts/spine_cli/task_start.py` (merge-abort pattern, CLI handler pattern)
- `scripts/spine_cli/memory.py` (`write_indexes`, `render_index`, `collect_entries`, `index_path`, `read_frontmatter`, `read_text`, `MEMORY_DIR`)
- `scripts/spine_validate.py` (`validate_memory`, `Report`; the `staged` check the pre-commit hook runs), `scripts/spine_cli/precommit.py` (`BLOCK`, `hook_path`: what the hook runs, for the fixtures)
- `scripts/spine.py` (`task` sub-parsers, `_cmd_task`, usage lines)
- `commands/spine-harvest.md` (Part B, step 6, and step 7's final-state clause)
- Decision `docs/memory/ledger/decisions/2026-12-04-lifecycle-scripts-replace-agent-hooks.md` § 3; learnings LEARN-003 (`git add -A` stages untracked work), LEARN-009, LEARN-010
- Fixture patterns: `tests/unit/test_preflight.py` (`clones`: bare origin and clones on `develop`), `tests/unit/test_task_new.py` (isolated `GIT_CONFIG_GLOBAL`, injected `today`), fj-003's `test_task_start.py`, fj-004's `test_task_close.py` (closed task and delivery entry fixtures)
- Tests pinning Part B: `tests/unit/test_harvest_split.py` (`test_part_b_states_preconditions_and_stops_when_one_fails`, `test_part_b_orders_commit_merge_branch_delete`, `test_part_b_forbids`, `test_part_b_keeps_the_pre_commit_fix_and_recommit_rule`, `test_part_b_ends_on_a_verified_clean_develop`, `test_harvest_stays_within_the_size_ceiling`)

## Expected Outputs

- New: `scripts/spine_cli/task_ship.py` (`ship_task`, `run_task_ship`, private gate helpers)
- New test: `tests/unit/test_task_ship.py`
- Modified: `scripts/spine.py` (`task ship`), `scripts/spine_cli/lifecycle.py` (`resolve_task_path` when moved per choice 8), `scripts/spine_cli/task_close.py` (only to use the moved resolver), `commands/spine-harvest.md` (Part B and step 7's final-state clause only; Part A untouched), `tests/unit/test_harvest_split.py` (Part B pins)
- Consumed later: fj-008's epic loop calls `task ship` through `/spine-harvest` step 6 and relies on its contract: exit `0` means the task is committed, merged into `develop`, its branch deleted, `develop` checked out with a clean tree; exit `1` means stopped with `BLOCKED:` lines, nothing pushed, resumable by a re-run (on the feature branch with or without the delivery commit, or on a clean `develop`); exit `2` means shipped with a `WARN:` (offline, or a final state that is off) that goes to the loop's final report. The loop checks `develop` and a clean tree itself before the next task.
- No change to `README.md`, `AGENTS.md` or `rules/`: fj-006 documents the verbs.

## Acceptance Criteria (verifiable, TDD-ready)

- [x] **Preconditions before any change.** `task ship` stops with code 1, names the reason and changes nothing (file bytes, git index, `HEAD`, current branch) when: the project is not a git work tree; the task is not `DONE` in `completed_tasks/` (an active task prints "run `task close` first"); `branch`/`base` fail `check_gitflow`; the current branch is neither the task's `branch` nor `develop`; on `develop` a tracked change exists; on `develop` the task branch is gone and the task file is not in `HEAD`; no delivery entry matches the task (`find_delivery_entry`). The `active_tasks/` and `completed_tasks/` paths of a closed task are both accepted.
  - Test: `test_task_ship_blocks_until_task_is_closed`, `test_task_ship_blocks_on_non_gitflow_fields`, `test_task_ship_blocks_off_task_branch_and_develop`, `test_task_ship_blocks_tracked_changes_on_develop`, `test_task_ship_blocks_without_delivery_entry`, `test_task_ship_accepts_active_or_completed_path` (positive control: a valid closed task on its branch passes the preconditions).
- [x] **Index first, then the gate.** On the task branch it regenerates the ledger indexes (`memory.write_indexes`) before the gate, so a learning entry written after `task close` gets its `INDEX.md` row. The gate stops with code 1 and commits nothing while a `[Fill in` marker remains in the delivery entry (frontmatter or body) or in the task's `## Delivery summary`, naming each file, or while `spine_validate.validate_memory` records an error, printing its `ERROR:` lines. A marker inside an inline code span or fenced block, or outside `## Delivery summary` in the task, does not block; the same fixture with a bare marker does (positive and negative control side by side, LEARN-009, LEARN-010).
  - Test: `test_task_ship_regenerates_indexes_before_gate`, `test_task_ship_blocks_on_marker_in_delivery_entry`, `test_task_ship_blocks_on_marker_in_delivery_summary`, `test_task_ship_gate_ignores_marker_quoted_in_code_or_outside_summary`, `test_task_ship_blocks_on_memory_validator_error_naming_it`, `test_task_ship_gate_finds_no_marker_in_this_repos_harvested_files`.
- [x] **Commit through the hook, resumable.** It runs `git add -A`, reports the staged file count and commits with the given message, never with `--no-verify`. Nothing staged → no commit, a status line, and the run continues at the sync. A needed commit without `-m` stops with code 1. A pre-commit rejection stops with code 1 printing the hook's output lines (the files it names) and leaves the branch as is; re-running after the fix commits exactly once.
  - Test: `test_task_ship_stages_all_and_commits_with_message`, `test_task_ship_requires_message_only_when_committing`, `test_task_ship_hook_rejection_blocks_and_rerun_commits_once` (fixture hook that fails until a flag file exists), `test_task_ship_rerun_with_nothing_to_commit_continues_at_merge`.
- [x] **Remote sync per the decision.** After the commit it runs `git fetch origin`. A `develop` that diverged from `origin/develop` stops with code 1 before any checkout and prints `git merge origin/develop` (no merge commit created). A feature branch behind `origin/develop` or the local `develop` stops with code 1, stays on the feature branch with a clean tree and prints the merge command and "re-run the tests". A `develop` only behind is fast-forwarded with `git pull --ff-only origin develop`. A failed fetch prints `WARN:` (offline), continues with the local `develop` and the run ends with exit 2.
  - Test: `test_task_ship_fast_forwards_develop_before_merge`, `test_task_ship_blocks_when_develop_diverged`, `test_task_ship_blocks_when_branch_behind_develop`, `test_task_ship_offline_warns_and_merges_locally`.
- [x] **Merge, cleanup and final state, idempotent.** It checks out `develop`, runs `git merge --no-edit <branch>`, deletes the branch with `git branch -d` only after `git merge-base --is-ancestor <branch> develop` holds, and ends on `develop` with an empty `git status --porcelain`; otherwise a `WARN:` names what is off (exit 2). A failed merge runs `git merge --abort` when a merge is in progress and stops with code 1, leaving no `MERGE_HEAD`. A re-run on `develop` with the branch merged but present deletes it; a re-run after a finished ship (branch gone, task file in `HEAD`, clean `develop`) changes nothing and exits 0.
  - Test: `test_task_ship_merges_deletes_branch_and_ends_on_clean_develop`, `test_task_ship_failed_merge_aborts_and_blocks` (untracked-file collision on `develop` in resume state, or a stubbed `_git`), `test_task_ship_resumes_on_develop_with_branch_merged`, `test_task_ship_rerun_after_finished_ship_is_a_noop`, `test_task_ship_warns_when_final_state_is_off`.
- [x] **Safety, report, dry run, CLI.** No run pushes, forces, bypasses a hook or deletes an unmerged branch: origin refs are unchanged after a full ship, and the module source holds no `"push"`, `"--force"`, `"--no-verify"` or `"-D"` string literal. The report has at most 10 lines. `--dry-run` fetches, writes indexes, stages, commits, checks out, merges and deletes nothing (file bytes, git index, refs and branch unchanged), reports the gate result and the steps it would take, and lists below the report the files `git add -A` would stage. `spine.py task ship` returns 0 ok, 1 blocked, 2 warn.
  - Test: `test_task_ship_never_pushes_forces_or_bypasses_hooks`, `test_task_ship_dry_run_changes_nothing_and_lists_files`, `test_task_ship_report_is_short`, `test_cli_task_ship_exit_codes`.
- [x] **`/spine-harvest` Part B calls the verb.** Step 6 starts only when Part A is complete and runs `python3 .spine/scripts/spine.py task ship <plan_file_path> -m "<type>: <subject>"` with a Conventional Commits message the model writes (exit 0 → step 7; 1 → stop and show the `BLOCKED:` lines: fix the files a gate or hook names and re-run, run a printed sync command only with the user's go-ahead and re-run; 2 → show the `WARN:` lines and report them in step 7). The `git checkout develop`, `git merge <branch>`, `git branch -d`, `git branch --show-current` / `git status --short` prose and the precondition list leave Part B; the never-push, never-`git push --force`, never-`--no-verify` sentence stays; with the script missing it stops and suggests `python3 .spine/scripts/spine.py update`. Step 7 reports the final state from the ship report. Part A is byte-identical.
  - Test: `test_spine_harvest_part_b_runs_task_ship`, `test_spine_harvest_part_b_drops_commit_merge_cleanup_prose`, `test_spine_harvest_part_b_stops_and_suggests_update_without_the_script` (in `test_harvest_split.py`); updated pins `test_part_b_states_preconditions_and_stops_when_one_fails`, `test_part_b_orders_commit_merge_branch_delete` (rewritten to the verb), `test_part_b_keeps_the_pre_commit_fix_and_recommit_rule`, `test_part_b_ends_on_a_verified_clean_develop`; `test_part_b_forbids`, `test_harvest_has_part_a_then_part_b_without_renumbering` and `test_harvest_stays_within_the_size_ceiling` stay green; `git diff develop -- commands/spine-harvest.md` shows no hunk before `## Part B` (recorded in the evidence).

## Test Strategy

- Positive: closed task on its branch with filled markers → indexes regenerated, all files staged and committed with the message, `develop` fast-forwarded from origin, branch merged into `develop` and deleted, clean `develop`, exit 0; offline run ships locally with exit 2.
- Negative: not a work tree, task not closed, non-GitFlow fields, wrong branch, tracked changes on `develop`, no delivery entry, markers in the entry or the summary, validator error, missing `-m`, hook rejection, diverged `develop`, branch behind `origin/develop` or local `develop`, failed merge (aborted, no `MERGE_HEAD`). Every rejection test has a passing control in the same fixture (LEARN-009).
- Regression: re-run with nothing to commit continues at the merge; re-run on `develop` with the branch merged deletes it; re-run after a finished ship is a no-op (bytes, `git log`, refs unchanged); origin refs never move; dry run changes nothing; markers quoted in code spans or outside `## Delivery summary` do not block, and the gate run on this repo's `completed_tasks/` and `ledger/deliveries/` finds nothing (LEARN-010); `test_task_close.py`, `test_task_start.py`, `test_task_new.py`, `test_preflight.py` stay green.
- Fixtures: bare origin with a clone on `develop` (pattern of `test_preflight.py`'s `clones`), isolated `GIT_CONFIG_GLOBAL` with `user.name`, `user.email`, `commit.gpgsign=false`; a closed task built by running fj-004's `close_task` on a REVIEW task (or written directly: `DONE` file staged as a rename into `completed_tasks/`, delivery entry and `## Delivery summary` with markers filled), ledger folders with `_template.md` and `INDEX.md`; a fixture pre-commit hook script under `.git/hooks/` that fails with an `ERROR: docs/memory/…` line until a flag file exists; a second clone pushing to origin to make `develop` behind or diverged; offline by `git remote set-url origin <missing path>`; `today` injected into `ship_task`.
- Command: `pytest tests/` (target: all green; baseline is the suite count after fj-004 lands).
- Manual check after the tests: in a scratch git project with a bare `origin` and Spine installed with `--with-pre-commit`, take a task through `task close`, leave one `[Fill in` marker and run `task ship <task> -m "feat: demo" --dry-run` (nothing changes, files listed), then `task ship` (blocked, names the marker), fill it, push a commit to origin's `develop` from a second clone, run `task ship` again (develop fast-forwarded, merged, branch deleted, clean `develop`, exit 0), run it once more (exit 0, nothing changes) and confirm `git ls-remote origin` is unchanged by the verb. Record it in `## Execution evidence`.

## Implementation Plan

### Task 1: Closed-task resolution and preconditions

**Files:**
- Create: `scripts/spine_cli/task_ship.py`
- Modify: `scripts/spine_cli/lifecycle.py`, `scripts/spine_cli/task_close.py` (only if fj-004 left the path resolution private; choice 8)
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Write failing tests for each precondition of the first criterion; each asserts file bytes, `git status --porcelain`, `HEAD` and the current branch unchanged, next to the positive control.
**Step 2:** `ship_task(root, file, *, message, today, dry_run) -> Report`: resolve the closed path (`resolve_task_path`), require `status: DONE` under `completed_tasks/`, `check_gitflow`, `git rev-parse --abbrev-ref HEAD` and the resume state of choice 3 (`git rev-parse --verify refs/heads/<branch>`, `git cat-file -e HEAD:<task path>`, tracked changes from `git status --porcelain` lines not starting with `??`), `find_delivery_entry`. Run the tests and `test_task_close.py`.

### Task 2: Index refresh and gate

**Files:**
- Modify: `scripts/spine_cli/task_ship.py`
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Failing tests: a learning entry added after close gets its `INDEX.md` row before the gate; markers in the entry frontmatter, the entry body and the task's `## Delivery summary` block (files named) and commit nothing; markers inside code spans, fenced blocks or another task section pass; a roadmap `Done` idea without `Completed on` (a `validate_memory` error) blocks with its `ERROR:` text; the gate over this repo's `docs/memory/completed_tasks/` and `ledger/deliveries/` finds no marker.
**Step 2:** `memory.write_indexes(root)` on the task branch (dry run: compare `render_index` with each `INDEX.md` and report the stale ones); `_unquoted_text(text)` strips fenced blocks and inline code spans; `_section(text, DELIVERY_SUMMARY_HEADING)` up to the next `## ` heading; `FILL_IN_MARKER in …`; lazy `import spine_validate`, `validate_memory(root, spine_validate.Report())` under `contextlib.redirect_stdout`/`redirect_stderr` into `io.StringIO`, keep `ERROR:` lines. Run the tests.

### Task 3: Commit

**Files:**
- Modify: `scripts/spine_cli/task_ship.py`
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Failing tests: all changes (tracked, untracked, the staged rename) in one commit with the message, count in the report; nothing staged → no new commit, run continues; missing `-m` with something to commit → code 1; fixture hook rejection → code 1 with the hook output, re-run after creating the flag file → exactly one new commit.
**Step 2:** On the task branch: `git add -A`, `git diff --cached --name-only` for the count, skip when empty, else `git commit -m <message>`; on failure block with the hook's stdout/stderr lines (capped by the report). Run the tests.

### Task 4: Remote sync

**Files:**
- Modify: `scripts/spine_cli/task_ship.py`
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Failing tests: `develop` behind origin fast-forwarded before the merge; diverged `develop` blocks before checkout with `git merge origin/develop` and no new commit on `develop`; branch behind `origin/develop` or local `develop` blocks on the feature branch with the merge command and "re-run the tests"; unreachable origin warns, merges locally, exit 2.
**Step 2:** `preflight._fetch`; `_ahead_behind(root, "origin/develop", left="develop")` for divergence; `_ahead_behind(root, ref, left=<branch>)` for `origin/develop` and `develop`; then `git checkout develop` and, when only behind, `git pull --ff-only origin develop` (failure blocks with its stderr summary). Run the tests.

### Task 5: Merge, cleanup and final state

**Files:**
- Modify: `scripts/spine_cli/task_ship.py`
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Failing tests: merged, branch deleted, clean `develop`, exit 0; failed merge aborted (no `MERGE_HEAD`), code 1; resume on `develop` with the branch merged deletes it; finished ship re-run is a no-op; an untracked file left on `develop` after the merge (e.g. created by a fixture hook) gives a `WARN:` and exit 2.
**Step 2:** `git merge --no-edit <branch>`; on failure `git merge --abort` when `git rev-parse -q --verify MERGE_HEAD` succeeds, then block; `git merge-base --is-ancestor <branch> develop` before `git branch -d <branch>`; final `git branch --show-current` and `git status --porcelain`. Run the tests.

### Task 6: Report, dry run, safety and CLI

**Files:**
- Modify: `scripts/spine_cli/task_ship.py`, `scripts/spine.py`
- Test: `tests/unit/test_task_ship.py`

**Step 1:** Failing tests: report at most 10 lines; dry run leaves bytes, index, refs and branch unchanged and prints the would-stage list below the report (`git status --porcelain --untracked-files=all`); origin refs unchanged after a full ship and the source scan for `"push"`, `"--force"`, `"--no-verify"`, `"-D"`; `test_cli_task_ship_exit_codes` through `spine.main([...])` (0, 1, 2).
**Step 2:** Dry run records `would …` lines and skips every git write and file write; add the `ship` sub-parser (positional `file`, `-m/--message`, `--dry-run`, `--project-root`), extend the `task_action` metavar and the usage lines, dispatch in `_cmd_task` with `date.today().isoformat()`; `run_task_ship` prints `report.render()`, then the dry-run file list, and returns `exit_code()`. Run `test_task_new.py`, `test_task_ids.py` and the other lifecycle tests too.

### Task 7: `/spine-harvest` Part B calls the verb

**Files:**
- Modify: `commands/spine-harvest.md` (step 6 and step 7's final-state clause)
- Modify: `tests/unit/test_harvest_split.py`

**Step 1:** Write the three Part B contract tests and rewrite the pins (preconditions now named as what the verb checks: `status: DONE`, `completed_tasks/`, tests from step 3, `spine_validate.py memory`, `feature/<descriptive-name>`; order `task ship` instead of commit/merge/delete; pre-commit fix-and-re-run rule; final state taken from the ship report, step 7 still names `develop` and a clean tree); see the new tests fail.
**Step 2:** Rewrite step 6 as **Ship (mandatory)**: start only when Part A is complete, else stop and report what is missing; write one Conventional Commits message for the whole delivery; run the verb with the exit-code handling of the last criterion; keep "Never `git push`, `git push --force` or `--no-verify`: the pilot pushes, for example with `/spine-commit`"; missing script → stop and suggest `python3 .spine/scripts/spine.py update`. Step 7 cites the ship report for the final state. Leave Part A untouched. Run `pytest tests/`.

### Task 8: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-005-task-ship.md`, `python3 scripts/spine_validate.py memory`, `git diff develop -- commands/spine-harvest.md` (no hunk before `## Part B`), the manual scratch-project run from the Test Strategy.
**Step 2:** Fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-05 — deviation — `ship_task(root, file, *, message, dry_run)` has no `today` parameter (Task 1 step 2 lists one): the verb writes no date, so it would be unused. No acceptance criterion depends on it. → no promotion
- 2026-12-05 — decision — Resume on `develop` with the branch not merged reads the closed task and its delivery entry from the branch tip (`git show <branch>:…`, `_Ship.at_tip`): on `develop` the work tree still holds the `REVIEW` copy in `active_tasks/`, so the path-based checks cannot see the closed one. Found when the resume tests failed with "not closed"; plan choice 3 assumed the closed file was in the work tree. → no promotion
- 2026-12-05 — decision — A missing `-m` is checked before the index write (a commit is certain when files are pending or indexes are stale), so a blocked run changes nothing; `_commit` keeps its own check as the last guard. → no promotion
- 2026-12-05 — decision — `lifecycle.resolve_task_path(root, file)` returns `(path, closed)` rather than a bare path (choice 8): `close` needs the flag for its own flow. `COMPLETED_FOLDER` moved to `lifecycle.py` with it; `task_close.py` imports it, behaviour unchanged (`test_task_close.py` green). → no promotion
- 2026-12-05 — environment — `ruff` is not installed on this machine, so no lint run; imports checked by hand. → no promotion

## Execution evidence

**Tests executed:** `python3 -m pytest tests/` (includes `tests/unit/test_task_ship.py`, `tests/unit/test_harvest_split.py`, `test_task_close.py`, `test_task_start.py`, `test_task_new.py`, `test_preflight.py`); `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-005-task-ship.md`; `python3 scripts/spine_validate.py memory`.
**Test results:** 792 passed; task contract OK; memory bank within budget, indexes up to date. `test_task_ship_gate_finds_no_marker_in_this_repos_harvested_files` passes on this repo's `completed_tasks/` and `ledger/deliveries/`.
**Part A untouched:** the SHA-256 of `commands/spine-harvest.md` before `## Part B` is `4664beb0…a2a20` before and after the edit; `git diff develop -U0 -- commands/spine-harvest.md` shows one hunk at line 92, after `## Part B` (line 90). The step 7 clause change sits below Part B.
**Manual / external evidence:** scratch project (Spine installed `--core --with-pre-commit`, bare `origin`, a second clone pushing to `develop`), run by Claude on 2026-12-05 on branch `feature/fj-005-task-ship` with `/tmp/claude-1000/s/600411737243/scratchpad/manual_ship.sh` (output in the session, project under `…/scratchpad/manual/`). `task new` → `start` → `review` → `close`; `ship --dry-run` with markers left: exit 1, both files named, HEAD and status unchanged, files listed; `ship`: exit 1 on the markers; after filling them and a push from the second clone, `ship`: committed through the hook, then exit 1 "behind origin/develop by 1" with the merge command; after `git merge origin/develop` on the branch, `ship`: exit 0 (develop fast-forwarded, merged, branch deleted, clean `develop`); a second `ship`: exit 0, "nothing to ship", HEAD unchanged; `git ls-remote origin` identical before and after the verb.

## Delivery summary

`spine.py task ship <file> [-m MSG] [--dry-run]` is the mechanical half of `/spine-harvest` Part B: it checks every precondition before writing, regenerates the ledger indexes, gates the delivery (bare `[Fill in` markers, memory validator errors), commits with `git add -A` through the hook, syncs `develop` ff-only (stopping on a diverged `develop` or a branch behind it), merges the branch and deletes it only when merged, with a clean-`develop` final check and resumable re-runs. `/spine-harvest` step 6 now calls it with the exit-code handling; Part A is byte-identical. Follow-up for fj-008: the epic loop relies on the verb's contract (exit 0 = committed, merged, branch deleted, clean `develop`; 1 = resumable stop; 2 = shipped with a `WARN:`). Delivery entry: `ledger/deliveries/2026-12-05-fj-005-task-ship.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 792 passed (new `test_task_ship.py`, Part B pins in `test_harvest_split.py`); task contract and memory validator clean; manual scratch-project run (dry run, marker block, behind-origin block, ship, no-op re-run, origin refs unchanged) recorded in `## Execution evidence`.
- **Notes promoted:** all five entries (the dropped `today` parameter, the branch-tip read on resume, the early `-m` check, `resolve_task_path` returning `(path, closed)`, `ruff` missing) are marked `→ no promotion`.
- **Learnings and decisions:** none.
- **Idea Bank:** I39 stays In Progress (open tasks remain)
