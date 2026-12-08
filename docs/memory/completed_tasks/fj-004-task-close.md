---
task_id: fj-004
title: spine.py task close closes the task and writes the delivery skeleton
goal: One local call checks the branch and the Completion Gate, marks the task DONE, moves it, writes the delivery skeleton, the Idea Bank update and the indexes, and /spine-harvest Part A stops describing those steps in prose.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-004-task-close
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-002, fj-003]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: [LEARN-010]
---

# fj-004-task-close

## Discovery notes

`@grill-me` with the pilot on 2026-12-05 (`/spine-epic fj-E01` re-run). The decision `2026-12-04-lifecycle-scripts-replace-agent-hooks`, the epic and fj-003's discovery already fix the rest; only the gaps below were asked.

1. **`task close` is local; harvest Part A drops its preflight.** `close` makes no network call. It checks that the current branch is the task's `branch` and that `branch`/`base` follow GitFlow (code 1 otherwise), which replaces `/spine-harvest` steps 0 and 2. Every remote check moves to `task ship` (fj-005), so harvest asks the pilot nothing before Part B, which fj-008's unattended loop needs.
2. **The Completion Gate is shared.** `close` imports `completion_gate` from `scripts/spine_cli/task_review.py` (fj-003) and additionally requires `status: REVIEW` (set by `task review`); it never re-implements the gate.
3. **Idea Bank table helpers become public.** `close` is the third caller of `_cells`, `_idea_table`, `_set_cell` and `_is_done` (resolves fj-002's `out-of-scope` note). Rename them to public names inside `roadmap_dates.py` (no new module) and switch `task_new.py` and `close` to them.
4. **Assumed from fj-005's criteria (not asked):** besides the delivery entry, `close` appends a `## Delivery summary` skeleton with `[Fill in …]` markers to the task body, because `task ship` refuses while a marker remains in the delivery entry or the task. Current state and the `progress.md` next step stay model-written.

## Objective

Add `spine.py task close <file> [--dry-run] [--project-root]`, the mechanical half of `/spine-harvest` Part A, on the fj-002 foundation (`lifecycle.Report`, `frontmatter.set_field`, the `preflight` exit codes) and fj-003's `completion_gate` and `load_active_task`. In order, with every precondition checked before the first write:

1. Preconditions: task file and GitFlow fields (`load_active_task`), current branch equals the task's `branch`, `status: REVIEW`, `completion_gate(text)` empty, the task file tracked by git. No network call.
2. `status: DONE`, `completed_at` and `updated_at` (today), then `git mv` to `docs/memory/completed_tasks/`.
3. The delivery entry skeleton `docs/memory/ledger/deliveries/<today>-<task stem>.md` and a `## Delivery summary` skeleton at the end of the task body, both with `[Fill in …]` markers.
4. With `roadmap_idea` set: the Idea Bank row (`Done`, or left as is while other linked tasks are open), `last_updated`, one Review Log line, then the `roadmap dates --apply` sync.
5. `memory index`, then `spine_validate.py memory`; the report states the outcome.

The model keeps the rest of Part A: the test run, routing the execution notes, filling the markers, learnings, decisions, global files, Current state and the next step. `/spine-harvest` Part A calls the verb once, after the test run. Regenerating the indexes after the model's writes belongs to `task ship` (fj-005: `memory index` first, then its marker and validator gate). With the script missing the command stops and suggests `python3 .spine/scripts/spine.py update` (no prose fallback, per the DEC).

**Planner choices (confirm at the approval gate):**

1. **One call per harvest (pilot decision).** Harvest calls `task close` once. `close` still runs `memory index` and the validator for its own writes, and stays idempotent when re-run by hand, but no harvest step re-runs it. The learning and decision entries and the filled delivery `summary:` the model writes afterwards leave `INDEX.md` stale until `task ship` (fj-005) runs `memory index` before its gate; harvest 4c.1 describes no `memory index` run.
2. **Closed mode.** The verb accepts the original `active_tasks/` path or the moved `completed_tasks/` path. When the file sits in `completed_tasks/` (or only there) with `status: DONE`, it runs the idempotent steps 3–5 after the GitFlow and current-branch checks; a `DONE` task still in `active_tasks/` (interrupted run) resumes at the `git mv`.
3. **Untracked task file blocks** (code 1, prints `git add <file>`) before any change, because `git mv` cannot move it.
4. **Delivery entry identity** is its `task:` frontmatter, not its date: a re-run on a later day finds the existing entry (`find_delivery_entry`) and never writes a second one.
5. **Script-filled lines:** the delivery `**Branch:**`, the task summary's delivery entry path and its `**Idea Bank:**` line (`I<n> → Done`, `I<n> stays In Progress (open tasks remain)` or `no roadmap_idea`) are written by the verb; frontmatter markers are quoted (`summary: "[Fill in: …]"`), as in the seeded templates.
6. **Validator outcome:** `spine_validate.py memory` runs quietly; an error count becomes a `WARN:` line (exit 2; `task ship` refuses on errors), a warning count is a plain line pointing at `spine_validate.py memory` for the details harvest 4c.1 handles.
7. **Public names** in `roadmap_dates.py`: `table_cells`, `idea_table`, `set_table_cell`, `is_done_status`, plus `table_end` (moved from `task_new.py`) and `find_idea_row` (the row lookup `task_new` and `close` share). `table_cells` avoids shadowing the many local `cells` variables.
8. **`/spine-harvest` layout:** steps 0, 2, 5 and 5.1 leave; the verb is new step 3.5 (after the test run, so a red suite stops before anything moves); 4d shrinks to one line so step 7's reference still holds; Part B (step 6) is not edited even where it names "the `git mv` of step 5" (fj-005 rewrites Part B).
9. **Dependency on fj-003 (pilot decision):** discovery note 2 makes fj-004 need fj-003's `task_review.py` and `load_active_task`, so `depends_on` is `[fj-002, fj-003]`.

## Inputs

- fj-003 (declared dependency): `scripts/spine_cli/task_review.py` (`completion_gate`), `scripts/spine_cli/lifecycle.py` (`load_active_task`, `Report`, `MAX_REPORT_LINES`)
- `scripts/spine_cli/frontmatter.py` (`set_field`), `scripts/spine_cli/task_new.py` (`_link_idea`, `_table_end`, CLI handler pattern)
- `scripts/spine_cli/roadmap_dates.py` (`_cells`, `_idea_table`, `_set_cell`, `_is_done`, `sync`, `HARVEST_DONE_MARK`)
- `scripts/spine_cli/memory.py` (`write_indexes`, `read_frontmatter`, `read_frontmatter_list`, `read_text`, `collect_entries`)
- `scripts/spine_validate.py` (`validate_memory`, `Report(quiet=True)`; lazy import as `mkdocs_setup.py` does)
- `scripts/spine_cli/task_ids.py` (`TASK_FILE_RE`, `task_id_from_stem`), `scripts/spine_cli/paths.py` (`resolve_project_root`)
- `scripts/spine.py` (`task` sub-parsers, `_cmd_task`, usage lines)
- `commands/spine-harvest.md` (Part A, steps 0–5.1)
- `docs/memory/ledger/deliveries/_template.md` and `2026-12-04-fj-002-task-new.md` (entry shape); `completed_tasks/fj-002-task-new.md` § Delivery summary (summary shape)
- Fixture patterns: `tests/unit/test_task_new.py` (isolated `GIT_CONFIG_GLOBAL`, minimal roadmap, injected `today`), `tests/unit/test_roadmap_dates.py`, fj-003's `tests/unit/test_task_start.py`
- Tests pinning the harvest text: `test_harvest_split.py`, `test_roadmap_dates.py` (harvest test), `test_memory_open_tasks.py` (`test_harvest_explains_own_task_review_warning`), `test_ledger_entries.py` (`test_harvest_writes_ledger_entries`), `test_memory_budgets.py`, `test_preflight.py` (`PREFLIGHT_COMMANDS`), `test_execution_notes.py`, `test_task_contract_alignment.py`, `test_memory_bank_v21.py`, `test_pilot_brief.py`, `test_memory_migrate.py`, `test_mkdocs_consumer_adoption.py`

## Expected Outputs

- New: `scripts/spine_cli/task_close.py` (`close_task`, `run_task_close`, public `find_delivery_entry(root, task_stem) -> Path | None`, constants `FILL_IN_MARKER = "[Fill in"` and `DELIVERY_SUMMARY_HEADING = "## Delivery summary"`)
- New test: `tests/unit/test_task_close.py`
- Modified: `scripts/spine_cli/roadmap_dates.py` (public table helpers, `table_end`, `find_idea_row`), `scripts/spine_cli/task_new.py` (uses them; no private import left), `scripts/spine_cli/lifecycle.py` (GitFlow field check split out of `load_active_task` as `check_gitflow` for closed mode), `scripts/spine.py` (`task close`), `commands/spine-harvest.md` (Part A only)
- Modified tests: the harvest-pinning tests listed in Inputs, updated to the new Part A; `test_preflight.py` drops `spine-harvest` from `PREFLIGHT_COMMANDS`
- Consumed later: fj-005 (`task ship`) imports `FILL_IN_MARKER` and `find_delivery_entry` from `spine_cli.task_close`, scans the delivery entry and the task in `completed_tasks/` (its `## Delivery summary` included) for the marker, and rewrites Part B (including its "`git mv` of step 5" reference); fj-008's loop calls `task close` through `/spine-harvest` and reads `## Delivery summary` of dependencies.
- No change to `README.md`, `AGENTS.md` or `rules/`: fj-006 documents the verbs.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] **Preconditions before any change, no network.** `task close` stops with code 1, names the reason and changes nothing (file bytes, git index, `HEAD`) when: `load_active_task` rejects the file or its `branch`/`base`, the current branch is not the task's `branch`, `status` is not `REVIEW` (a `DONE` task resumes, see next criterion), `completion_gate(text)` returns items (each named), the task file is untracked (`git add <file>` printed), or the project is not a git work tree. It imports the gate from `spine_cli.task_review` and makes no `fetch`, `pull` or `push`.
  - Test: `test_task_close_blocks_on_invalid_task_or_gitflow_fields`, `test_task_close_blocks_off_the_task_branch`, `test_task_close_requires_review_status`, `test_task_close_blocks_until_completion_gate_passes`, `test_task_close_blocks_untracked_task_file`, `test_task_close_reuses_the_shared_completion_gate`.
- [ ] **DONE and move, idempotent.** It sets `status: DONE`, `completed_at` and `updated_at` to today (every other byte unchanged) and moves the file with `git mv` (rename staged, `completed_tasks/` created when missing). A re-run with the original or the moved path changes no byte and exits 0; a `DONE` task left in `active_tasks/` resumes at the `git mv`.
  - Test: `test_task_close_marks_done_and_moves_with_git_mv`, `test_task_close_rerun_on_moved_file_changes_nothing`, `test_task_close_resumes_a_done_task_left_in_active_tasks`.
- [ ] **Skeletons with markers, never overwritten.** It writes `ledger/deliveries/<today>-<task stem>.md` with `id`, `date`, `title`, `task` and `tags` copied from the task, quoted `"[Fill in: …]"` values for `summary` and `why`, `**Branch:** <branch>` and a `**Description:** [Fill in: …]` line; an entry whose `task:` matches already exists → it is kept byte-identical and no second one is written. It appends `## Delivery summary` (marker paragraph, delivery entry path, `**Evidence**`, `**Notes promoted**`, `**Learnings and decisions**` markers, script-filled `**Idea Bank:**` line) to the task only when the heading is absent.
  - Test: `test_task_close_writes_delivery_entry_skeleton`, `test_task_close_never_overwrites_existing_delivery_entry`, `test_task_close_appends_delivery_summary_skeleton_once`.
- [ ] **Idea Bank and dates.** With `roadmap_idea` set and no other non-`DONE` task in `active_tasks/` linked to the idea, the row Status becomes `Done` and the Review Log gets `| <today> | I<n> | Harvested task <stem> → Done |`; otherwise the Status cell is left as is and the line reads `Harvested task <stem> — still In Progress (open tasks remain)`. `last_updated` becomes today, the line is never added twice, and `roadmap_dates.sync(root, apply=True)` then fills `Completed on` and the Completed milestones row of a `Done` idea. ICE, Confidence, Impact and Goals stay byte-identical; a missing row or roadmap is a `WARN:` (exit 2), never an invented row; no `roadmap_idea` skips the step. `task_new.py` and `task_close.py` use only the public helpers.
  - Test: `test_task_close_sets_idea_done_when_no_open_linked_task`, `test_task_close_keeps_idea_status_with_open_linked_tasks`, `test_task_close_fills_completed_on_via_roadmap_dates`, `test_task_close_never_touches_ice_confidence_impact_or_goals`, `test_task_close_warns_when_idea_row_missing`, `test_lifecycle_modules_import_only_public_roadmap_helpers`; `test_task_new.py` and `test_roadmap_dates.py` stay green.
- [ ] **Indexes and validator, no other entries.** It regenerates the ledger `INDEX.md` files with `memory.write_indexes` (the new delivery row appears) and runs `spine_validate.validate_memory` quietly: errors become a `WARN:` line with the count (exit 2), warnings a plain line pointing at `spine_validate.py memory`. It never creates a file in `ledger/learnings/` or `ledger/decisions/`, and never edits `progress.md`.
  - Test: `test_task_close_regenerates_ledger_indexes`, `test_task_close_reports_memory_validator_result`, `test_task_close_writes_no_learning_decision_or_progress_change`.
- [ ] **Report, dry run, CLI.** The report has at most 10 lines; `--dry-run` writes, moves and indexes nothing (file tree bytes and `git status` unchanged) and lists what it would do; `spine.py task close` returns 0 ok, 1 blocked, 2 warn; no run commits (`HEAD` unchanged) and the module source holds no `fetch`, `push`, `commit` or `--force`.
  - Test: `test_task_close_dry_run_changes_nothing`, `test_task_close_report_is_short`, `test_task_close_never_commits_or_touches_the_network`, `test_cli_task_close_exit_codes`.
- [ ] **`/spine-harvest` Part A calls the verb.** Part A runs `python3 .spine/scripts/spine.py task close <plan_file_path>` after the test run (exit 0 continue; 1 stop and show the `BLOCKED:` lines; 2 show the `WARN:` lines and continue) once; no other step re-runs it. The prose for steps 0 (preflight), 2 (GitFlow check), 5 (status, dates, `git mv`) and 5.1 (`roadmap dates`), the delivery-entry frontmatter list, the Idea Bank row and Review Log rules and the `memory index` run is gone (step 4c.1 names no `memory index` run: `task ship` owns the index refresh after the model's writes); the model still runs the tests, routes the execution notes (in the moved file), fills every `[Fill in …]` marker, writes learnings, decisions, global files, Current state and the next step, and never edits ICE, Confidence, Impact or Goals. With the script missing it stops and suggests `python3 .spine/scripts/spine.py update`. Part B (step 6) is byte-identical.
  - Test: `test_spine_harvest_part_a_runs_task_close_after_tests`, `test_spine_harvest_drops_close_step_prose`, `test_spine_harvest_model_fills_markers_and_routes_notes`, `test_spine_harvest_stops_and_suggests_update_without_the_script` (in `test_harvest_split.py`); the existing Part B tests of `test_harvest_split.py` stay green unchanged and `git diff develop -- commands/spine-harvest.md` shows no hunk after `## Part B` (recorded in the evidence); updated pins in `test_harvest_split.py`, `test_roadmap_dates.py`, `test_memory_open_tasks.py`, `test_ledger_entries.py`, `test_preflight.py`; `test_execution_notes.py`, `test_memory_budgets.py` and `test_harvest_stays_within_the_size_ceiling` stay green.

## Test Strategy

- Positive: REVIEW task on its branch with notes and evidence → `DONE`, dates, staged rename, delivery entry and summary skeletons with markers, Idea Bank `Done` or unchanged, Review Log line, `Completed on` filled, `INDEX.md` row, validator line.
- Negative: invalid file, non-GitFlow fields, wrong current branch, `PLANNING`/`IN_PROGRESS` status, gate items missing (named one by one), untracked task file, not a git work tree, missing Idea Bank row or roadmap (warn).
- Regression: re-run with either path changes no byte; interrupted run (`DONE` in `active_tasks/`) resumes; existing delivery entry kept; Review Log line not duplicated; ICE/Confidence/Impact/Goals untouched; dry run changes nothing; `HEAD` never moves; `task new` behaviour unchanged after the helper rename (`test_task_new.py`, `test_roadmap_dates.py`); fj-003's gate tests green.
- Fixtures: tmp git repo with isolated `GIT_CONFIG_GLOBAL` (`user.name`, `user.email`, `commit.gpgsign=false`), `develop` plus the feature branch checked out, a REVIEW task committed with a dated note and real evidence, a second linked task (open or done) to switch the Idea Bank outcome, a minimal `roadmap.md` (frontmatter `last_updated`, Idea Bank with ICE/Confidence/Impact/Status/Completed on, Review Log, Completed milestones, one Goal), ledger folders with `_template.md` and `INDEX.md`; `today` injected as a parameter of `close_task`.
- Command: `pytest tests/` (target: all green; baseline is the suite count after fj-003 lands).
- Manual check after the tests: in a scratch git project with Spine installed and a REVIEW task on its branch, run `spine.py task close <task> --dry-run` (nothing changes), `task close` (rename staged, skeletons written, roadmap row updated), `task close` again with the moved path (exit 0, `git status` identical). Record it in `## Execution evidence`.

## Implementation Plan

### Task 1: Public Idea Bank table helpers

**Files:**
- Modify: `scripts/spine_cli/roadmap_dates.py`, `scripts/spine_cli/task_new.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Write `test_lifecycle_modules_import_only_public_roadmap_helpers` (source scan of `task_new.py` and `task_close.py`: no `from spine_cli.roadmap_dates import _…`; skip `task_close.py` while it does not exist); see it fail.
**Step 2:** Rename `_cells` → `table_cells`, `_idea_table` → `idea_table`, `_set_cell` → `set_table_cell`, `_is_done` → `is_done_status` across `roadmap_dates.py` (docstrings added); move `_table_end` from `task_new.py` as `table_end(lines, heading)` with `REVIEW_LOG_RE`; extract the row lookup of `_link_idea` as `find_idea_row(lines, idea)` returning the row index, its cells, the Status column and the header width (or `None` with the reason). Switch `task_new.py`. Run `test_task_new.py`, `test_roadmap_dates.py` and the new test.

### Task 2: Preconditions and the shared gate

**Files:**
- Create: `scripts/spine_cli/task_close.py`
- Modify: `scripts/spine_cli/lifecycle.py` (`check_gitflow(fields, report)` split out of `load_active_task`)
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing tests for invalid file and GitFlow fields, wrong current branch, `PLANNING`/`IN_PROGRESS` status, gate items named, untracked file, not a work tree; each asserts file bytes, `git status --porcelain` and `HEAD` unchanged.
**Step 2:** `close_task(root, file, *, today, dry_run) -> Report`: resolve the path (active, or the same name in `completed_tasks/`), `load_active_task` for an active path or `check_gitflow` for a closed one, `git rev-parse --abbrev-ref HEAD`, status check, `completion_gate`, `git ls-files --error-unmatch`. Run the tests and fj-003's `test_task_start.py`.

### Task 3: DONE, dates and `git mv`

**Files:**
- Modify: `scripts/spine_cli/task_close.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing tests: fields set with the body byte-identical, rename staged (`git diff --cached --name-status` shows `R`), re-run with either path writes nothing, `DONE` in `active_tasks/` resumes at the move.
**Step 2:** `set_field` for `status`, `completed_at`, `updated_at` only when status is `REVIEW`; `mkdir` of `completed_tasks/`; `git mv`. Run the tests.

### Task 4: Delivery entry and summary skeletons

**Files:**
- Modify: `scripts/spine_cli/task_close.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing tests: entry fields, tags copied, quoted markers, `**Branch:**`, existing entry (other date, same `task:`) kept and not duplicated, `## Delivery summary` appended once with the entry path and the Idea Bank line.
**Step 2:** `find_delivery_entry(root, task_stem)` over `ledger/deliveries/*.md` (template and `INDEX.md` skipped) by `task:`; render the entry; append the summary block when its heading is absent (the Idea Bank line comes from Task 5's outcome, so write the summary after the roadmap step). Run the tests.

### Task 5: Idea Bank row, Review Log and dates

**Files:**
- Modify: `scripts/spine_cli/task_close.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing tests: `Done` with no open linked task, Status untouched with one, Review Log line format and no duplicate, `last_updated`, `Completed on` and milestone row filled through `roadmap_dates.sync`, ICE/Confidence/Impact/Goals byte-identical, missing row or roadmap warns, no `roadmap_idea` skips.
**Step 2:** Scan `active_tasks/` with `read_frontmatter` for other non-`DONE` tasks with the same `roadmap_idea`; `find_idea_row`, `set_table_cell` (Status `Done` only), `table_end` + insert the Review Log line unless `Harvested task <stem>` is already logged, `set_field(last_updated)`, write, then `roadmap_dates.sync(root, apply=True)` and turn each `ambiguous` item into a `WARN:` line. Run the tests.

### Task 6: Indexes, validator, report and dry run

**Files:**
- Modify: `scripts/spine_cli/task_close.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing tests: delivery `INDEX.md` row present, validator error → `WARN:` and exit 2, warnings → plain line, no learning/decision file or `progress.md` change, dry run changes nothing, report at most 10 lines, `HEAD` unchanged and the source scan for `fetch`/`push`/`commit`/`--force`.
**Step 2:** `memory.write_indexes(root)`; lazy `spine_validate` import, `validate_memory(root, Report(quiet=True))`; dry run records `would …` lines and skips every write, `git mv`, index and sync. Run the tests.

### Task 7: CLI wiring

**Files:**
- Modify: `scripts/spine.py`
- Test: `tests/unit/test_task_close.py`

**Step 1:** Failing `test_cli_task_close_exit_codes` through `spine.main([...])` (0, 1, 2).
**Step 2:** Add the `close` sub-parser (positional `file`, `--dry-run`, `--project-root`), extend the `task_action` metavar and the usage lines, dispatch in `_cmd_task` with `date.today().isoformat()`; `run_task_close` prints `report.render()` and returns `exit_code()`. Run `test_task_new.py` and `test_task_ids.py` too.

### Task 8: `/spine-harvest` Part A calls the verb

**Files:**
- Modify: `commands/spine-harvest.md` (Part A only)
- Modify: `tests/unit/test_harvest_split.py`, `test_roadmap_dates.py`, `test_memory_open_tasks.py`, `test_ledger_entries.py`, `test_preflight.py`

**Step 1:** Write the five harvest contract tests, update the pins (anchors on steps 0, 2, 5 and 5.1 and on the stale-REVIEW sentence; `spine.py memory index` → `task close`; `spine-harvest` out of `PREFLIGHT_COMMANDS`); see the new tests fail.
**Step 2:** Rewrite Part A: heading `(steps 1 to 5)`; drop steps 0 and 2; new **3.5. Close (mandatory)** with the exit-code handling and the missing-script stop; 3.7 reads the notes in the moved file; 4a fills the markers of the delivery entry `task close` wrote (keeping `summary:` at most 160 chars, `why:` at most 120 or the line deleted, the evidence citation) plus Current state and the next step; 4b sets `related_learnings:` when linked; 4c.1 drops the `memory index` run (`task ship` refreshes the indexes after the model's writes; a stale-`INDEX.md` warning is expected until then) and keeps `spine_validate.py memory` with the warning handling (Current state compaction, `global/` diff rule, follow-ups) without the stale-REVIEW sentence; 4d becomes one line (`task close` owns the Idea Bank row, Review Log and `Completed on`; never edit ICE, Confidence, Impact or Goals); step 5 becomes **Delivery summary** (fill the task's `## Delivery summary` markers, Playwright and MkDocs lines); step 5.1 leaves. Keep the words `frontmatter`, `branch`, `base`, `tags`, `git mv`, `completed_tasks/`, `delivery log`, `learnings.md`, `memory-tags-policy`, `memory migrate` and the next-step field names. Leave step 6 untouched. Run `pytest tests/`.

### Task 9: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-004-task-close.md`, `python3 scripts/spine_validate.py memory`, the manual scratch-project run from the Test Strategy.
**Step 2:** Fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-05 — deviation — `find_idea_row` returns an `IdeaRow` dataclass (index, cells, status column, width) or the warning text, not a bare tuple; `task_new._link_idea` and `task_close._update_roadmap` both unpack it. → no promotion
- 2026-12-05 — deviation — Kept the harvest heading `**4c.1 Ledger index and memory budgets**` although the step no longer runs `memory index`: `test_memory_budgets` pins it and the plan lists that test as staying green; the step text says `task ship` owns the index refresh. → no promotion
- 2026-12-05 — decision — `task close` roadmap step does nothing when `Harvested task <stem>` is already in the Review Log, so a re-run never flips an idea's Status after a later harvest changed the open-task picture; the summary's Idea Bank line is recomputed from the current open tasks. → no promotion
- 2026-12-05 — decision — The `roadmap dates` ambiguity lines are filtered to the idea being closed, otherwise an old unrelated ambiguous item would make every close exit 2. → no promotion
- 2026-12-05 — out-of-scope — `lifecycle.py`/`task_start.py`/`task_close.py` import private helpers across modules (`_resolve_task_path`, `_validation_errors`, `preflight._git`, `_fetch`, `_ahead_behind`). Making them public belongs in a cleanup task; fj-005 (`task ship`) is the next caller. → suggested task
- 2026-12-05 — incident — Harvest: the first `task close` wrote no `## Delivery summary` skeleton. Root cause: `_summary` checked `DELIVERY_SUMMARY_HEADING in text` and this task's own Discovery notes quote the heading. Fix: match the heading as a whole line (`_has_heading`), regression test `test_task_close_ignores_a_heading_mentioned_in_prose`; the re-run on the moved path appended the skeleton. → LEARN-010 recurrence

## Execution evidence

**Tests executed:** `pytest tests/`; `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-004-task-close.md`; `python3 scripts/spine_validate.py memory`; manual scratch-project run of `spine.py task close` (dry run, close, re-run with the moved path).
**Test results:** `pytest tests/` 751 passed (baseline 715 after fj-003; `tests/unit/test_task_close.py` written first and failing on import before the module existed); task and memory validators OK. `git show develop:commands/spine-harvest.md` and the working copy hold an identical Part B (step 6 up to step 7), checked with a script.
**Manual / external evidence:** 2026-12-05, branch `feature/fj-004-task-close`, scratch project in the session scratchpad with Spine installed (`install --core`), task created by `task new`, set to REVIEW with a note and evidence. `task close --dry-run` listed the steps and `git status` stayed empty; `task close` exited 0 (rename staged, delivery entry and `## Delivery summary` written, `INDEX.md` regenerated, validator clean); `task close <moved path>` exited 0 and left `git status` and the file checksum unchanged. The Idea Bank path (`roadmap_idea`) is covered by the unit tests, not by this run. Raw output is in the session transcript.

## Delivery summary

Delivered `spine.py task close`: local, idempotent, preconditions before any write; marks the task `DONE`, moves it, writes the delivery skeletons, updates the Idea Bank and indexes. `/spine-harvest` Part A calls it once and keeps only the model-written parts. Public Idea Bank helpers now live in `roadmap_dates.py`. Delivery entry: `ledger/deliveries/2026-12-05-fj-004-task-close.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 752 passed (baseline 715; tests written first); task and memory validators OK; manual scratch-project run of dry run, close and re-run on the moved path (exit 0, no change on re-run). The Idea Bank path is covered by unit tests only.
- **Notes promoted:** six notes (two `deviation`, two `decision`) stay in the task → no promotion; the `out-of-scope` note on private cross-module helper imports → suggested task; the `incident` note → LEARN-010 recurrence.
- **Learnings and decisions:** LEARN-010 recurrence (marker detector matched prose that quotes the marker); no decision met the three `@grill-me` criteria.
- **Idea Bank:** I39 stays `In Progress` (fj-005, fj-006, fj-008 are open).
- **MkDocs:** not in use in this repo.
