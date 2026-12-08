---
task_id: fj-002
title: spine.py task new creates the task file and links the idea
goal: One call creates a valid PLANNING task file (ID, branch, dates, roadmap or epic link) and /spine-plan and /spine-epic stop hand-writing that skeleton.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-002-task-new
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: []
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at: 2026-12-04
related_learnings: []
---

# fj-002-task-new

## Discovery notes

Grill-me skipped: the design comes from DEC 2026-12-04-lifecycle-scripts-replace-agent-hooks (four coarse verbs, idempotent, `--dry-run`, preflight exit codes, no prose fallback, `task new` keeps the blocking preflight of `/spine-plan`). Planner choices to confirm at the approval gate:

1. **CLI shape:** `spine.py task new <name> --title "…" --goal "…" [--tags a,b] [--idea I<n> | --epic <epic_id> [--depends-on id,id]] [--dry-run] [--project-root]`. `task` becomes a sub-subcommand group (`task next-id`, `task new`; later `start`, `close`, `ship`), so each verb owns its flags. `task next-id` keeps working unchanged.
2. **Template source:** the Spine package template (`.spine/templates/docs/memory/active_tasks/_task-template.md`), not the consumer's seeded copy, so the output always matches the script and validator version. The reference note under the title is dropped; every other template section stays for the model to fill.
3. **`--epic` reads `roadmap_idea` from the epic file and leaves the roadmap alone**: `/spine-epic` updates the Idea Bank once at its approval gate. `--idea` and `--epic` are mutually exclusive.
4. **`/spine-epic` calls `task new` for its stubs** (the only caller of `--epic` and `--depends-on`; without it those flags would be unused). This touches one command outside the DEC's round-1 trio; the alternative is to drop the two flags.
5. **Idempotency key:** a file `active_tasks/*-<name>.md` with any ID. A re-run reuses it (no overwrite), finishes any roadmap step still missing and exits 0. `completed_tasks/` is not checked: a new task may reuse the name of a done one.

## Objective

Add `spine.py task new` and the shared lifecycle pieces the later verbs (`start`, `close`, `ship`) reuse:

- `spine_cli/frontmatter.py`: a frontmatter field writer that replaces or inserts one field (scalar or list) and leaves every other byte of the file unchanged.
- `spine_cli/lifecycle.py`: the short report (at most 10 lines, `BLOCKED:` / `WARN:` lines like `preflight`), the exit codes 0 ok, 1 blocked, 2 warn (shared with `preflight`) and the dry-run prefix.
- `spine_cli/task_new.py`: allocation via `task_ids.next_task_id`, the task file from the template, the Idea Bank linkage (row `In Progress`, `last_updated`, one Review Log line) reusing the `roadmap_dates` table helpers, the epic linkage.

`/spine-plan` step 4 and `/spine-epic` step 5 call the verb instead of describing the skeleton, the ID, the branch name, the dates and the Idea Bank linkage in prose. With the script missing they stop and suggest `spine.py update`; the hand-written fallback (legacy `NNN` scan) leaves `/spine-plan`.

## Inputs

- `scripts/spine.py` (`task` parser, `_cmd_task`)
- `scripts/spine_cli/task_ids.py` (`next_task_id`, `PrefixError`, `TASK_FILE_RE`)
- `scripts/spine_cli/memory.py` (`read_frontmatter`, `read_frontmatter_list`, `read_text`)
- `scripts/spine_cli/roadmap_dates.py` (`_idea_table`, `_cells`, `_set_cell`)
- `scripts/spine_cli/preflight.py` (`EXIT_OK`, `EXIT_BLOCKED`, `EXIT_WARN`)
- `scripts/spine_cli/epics.py` (`epic_files`, `is_valid_epic_id`)
- `scripts/spine_cli/paths.py` (`package_spine_root`, `resolve_project_root`)
- `templates/docs/memory/active_tasks/_task-template.md`
- `commands/spine-plan.md`, `commands/spine-epic.md`
- Tests to keep green: `tests/unit/test_task_contract_alignment.py`, `test_epic_command.py`, `test_memory_bank_v21.py`, `test_task_ids.py`

## Expected Outputs

- New: `scripts/spine_cli/frontmatter.py`, `scripts/spine_cli/lifecycle.py`, `scripts/spine_cli/task_new.py`
- New tests: `tests/unit/test_frontmatter_writer.py`, `tests/unit/test_task_new.py`
- Modified: `scripts/spine.py` (task sub-subcommands), `commands/spine-plan.md` (step 4), `commands/spine-epic.md` (step 5), `tests/unit/test_task_contract_alignment.py` and `tests/unit/test_epic_command.py` (contract assertions)

## Acceptance Criteria (verifiable, TDD-ready)

- [x] `task new <name> --title … --goal …` writes `active_tasks/<id>-<name>.md` from the package template with the ID from `next_task_id`, `branch: feature/<id>-<name>`, `base: develop`, today's `created_at`/`updated_at`, `status: PLANNING`, the given tags, and the file passes `spine_validate.py task`.
  - Test: `test_task_new_writes_valid_planning_task` (tmp git repo, prefix `fj`; asserts fields and `validate_task(...).errors == []`); `test_task_new_rejects_invalid_name_with_code_1`.
- [x] With `--idea I<n>` it sets `roadmap_idea`, sets the Idea Bank row `Status` to `In Progress` (a `Done` row stays `Done`), sets roadmap `last_updated` to today and appends `YYYY-MM-DD | I<n> | Planned as task <id>-<name> (In Progress)` to the Review Log; ICE, Confidence, Impact and Goals cells stay unchanged. An idea without a row exits 2 with a `WARN:` line and the task still written.
  - Test: `test_task_new_links_idea_bank_row`, `test_task_new_keeps_done_idea_done`, `test_task_new_warns_when_idea_row_missing`.
- [x] With `--epic <epic_id> [--depends-on a,b]` it sets `epic`, `depends_on` and the epic's `roadmap_idea` and leaves `roadmap.md` byte-identical; an unknown epic or a malformed dependency ID exits 1 and writes nothing.
  - Test: `test_task_new_links_epic_without_touching_roadmap`, `test_task_new_rejects_unknown_epic`.
- [x] Re-running with the same name creates no second file, adds no second Review Log line, exits 0 and reports that the task exists; a run interrupted before the roadmap step completes it on re-run.
  - Test: `test_task_new_is_idempotent`, `test_task_new_rerun_finishes_missing_roadmap_step`.
- [x] The report has at most 10 lines, `--dry-run` writes nothing (file tree and roadmap unchanged) and prints what it would do, and exit codes are 0 ok, 1 blocked (invalid name, prefix error, unknown epic), 2 warn.
  - Test: `test_task_new_dry_run_writes_nothing`, `test_task_new_report_is_short`, `test_task_new_prefix_error_exits_1`.
- [x] `frontmatter.set_field` replaces one scalar or list field, or inserts a missing one before the closing `---`, and leaves every other line, comment and the body byte-identical (a body holding `---` or `key:` lines included).
  - Test: `tests/unit/test_frontmatter_writer.py` (scalar, block list, empty list as `[]`, insert, body untouched, no frontmatter → `ValueError`).
- [x] `/spine-plan` creates new tasks with `spine.py task new` and `/spine-epic` creates its stubs with `task new --epic … --depends-on …`; the skeleton, ID, branch, dates and Idea Bank prose and the legacy `NNN` fallback leave `/spine-plan`; with the script missing both stop and suggest `python3 .spine/scripts/spine.py update`.
  - Test: contract tests in `test_task_contract_alignment.py` and `test_epic_command.py` (verb present, fallback text absent, update hint present).

## Test Strategy

- Positive: task file fields and validator pass; Idea Bank row, `last_updated` and Review Log line; epic fields; dry-run report.
- Negative: invalid name, prefix error, unknown epic, malformed `--depends-on`, idea without a row, `--idea` with `--epic` (argparse error, exit 1).
- Regression: idempotent re-run, resume of the roadmap step, `Done` row untouched, roadmap byte-identical for `--epic`, `task next-id` unchanged (`test_task_ids.py`), field writer byte-identity.
- Fixtures: tmp git repo with `GIT_CONFIG_GLOBAL` isolated (pattern of `test_task_ids.py`), a minimal `roadmap.md` with Idea Bank and Review Log tables, a minimal epic file; `today` injected as a parameter of `create_task` so dates are deterministic.
- Command: `pytest tests/` (target: all green; baseline 600 passed).

## Implementation Plan

### Task 1: Frontmatter field writer

**Files:**
- Create: `scripts/spine_cli/frontmatter.py`
- Test: `tests/unit/test_frontmatter_writer.py`

**Step 1:** Write failing tests for `set_field(text, key, value)` (scalar replace, block list replace, `[]` for an empty list, insert before closing `---`, body byte-identical, `ValueError` without frontmatter).
**Step 2:** Implement: locate the frontmatter block, find the key line and its indented continuation lines, replace them with the rendered value (`key: value`, or `key:` + `  - item` lines, or `key: []`); insert when absent. Run the tests.

### Task 2: Lifecycle report and exit codes

**Files:**
- Create: `scripts/spine_cli/lifecycle.py`

**Step 1:** `Report` dataclass (`lines`, `blocked`, `warnings`, `dry_run`) with `exit_code()` (1 if blocked, 2 if warnings, else 0, using the `preflight` constants) and `render()` (dry-run prefix, `BLOCKED:` / `WARN:` lines, capped at `MAX_REPORT_LINES = 10`). Covered through the `task new` tests.

### Task 3: Task file creation

**Files:**
- Create: `scripts/spine_cli/task_new.py`
- Test: `tests/unit/test_task_new.py`

**Step 1:** Failing tests for the file fields, validator pass, invalid name, prefix error, dry-run.
**Step 2:** `create_task(root, name, title, goal, tags, idea, epic, depends_on, today, dry_run) -> Report`: validate the name (`^[a-z0-9]+(-[a-z0-9]+)*$`), reuse an existing `active_tasks/*-<name>.md`, else allocate the ID, render the package template (title line and reference note replaced) and set the fields with `set_field`.

### Task 4: Idea Bank linkage

**Step 1:** Failing tests for the row, `Done` kept, `last_updated`, Review Log line, missing row (exit 2), no duplicate line on re-run, resume.
**Step 2:** Find the row with the `roadmap_dates` table helpers and the `Status` header column; set it with `_set_cell`; set `last_updated` with `set_field`; append the Review Log line after the last row of the `## Review Log` table unless the same line exists.

### Task 5: Epic linkage

**Step 1:** Failing tests for epic fields, roadmap byte-identical, unknown epic, malformed dependency.
**Step 2:** Resolve the epic with `epics.epic_files`, copy its `roadmap_idea`, write `epic` and `depends_on`; validate IDs with `is_valid_task_id` before writing anything.

### Task 6: CLI wiring

**Files:**
- Modify: `scripts/spine.py`

**Step 1:** Turn `task` into sub-subcommands: `next-id` (unchanged behaviour, `--project-root`) and `new` (positional name, `--title`, `--goal` required; `--tags`; mutually exclusive `--idea` / `--epic`; `--depends-on`; `--dry-run`; `--project-root`). Run `test_task_ids.py` and the new CLI tests through `spine.main([...])`.

### Task 7: Command procedures

**Files:**
- Modify: `commands/spine-plan.md` (step 4), `commands/spine-epic.md` (step 5)
- Modify: `tests/unit/test_task_contract_alignment.py`, `tests/unit/test_epic_command.py`

**Step 1:** Update the contract tests first (verb present, legacy fallback absent, update hint present); see them fail.
**Step 2:** Rewrite the two steps: one `task new` call, then the model fills the body; exit 1 → show the message and stop; exit 2 → show `WARN:` lines; script missing → stop and suggest `python3 .spine/scripts/spine.py update`. Keep the Idea Bank selection rules (explicit ID only, ask when several) and the no-strategic-edits rule.

### Task 8: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py memory`, a manual `--dry-run` of `task new` in this repo.
**Step 2:** Fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-04 — deviation — `frontmatter.set_field` gained a `flow=True` option that renders `[a, b]`. The plan listed only block and empty lists, but `depends_on` in the epic stubs and `read_frontmatter_list` use the flow form, so `task new` writes `depends_on: [fj-001, 007]` to stay consistent. No criterion changes. → no promotion
- 2026-12-04 — deviation — the plan's test note `validate_task(...).errors == []` is wrong: `Report.errors` is a count. Tests assert `.errors == 0`. → no promotion
- 2026-12-04 — decision — `--title`, `--goal` and `--tags` are not argparse-required. A missing value is a `BLOCKED:` line with exit 1, so every refusal uses the verb's report (the repo's `_Parser` already maps usage errors to exit 1). At least one tag is required instead of a silent default tag that could be wrong. → no promotion
- 2026-12-04 — decision — `--idea` with `--epic`, and `--depends-on` without `--epic`, are blocked by the verb (exit 1, nothing written). A `Done` idea still gets its `Planned as task` Review Log line, as `/spine-plan` did before. → no promotion
- 2026-12-04 — deviation — removing the legacy ID fallback from `/spine-plan` also removed its only `completed_tasks/` mention, which `test_spine_plan_v21_contract` asserts. The verb's ID rule now says the sequence is max + 1 over `active_tasks/` and `completed_tasks/`, so the test stays as it was. → no promotion
- 2026-12-04 — out-of-scope — `task_new.py` imports four private helpers (`_cells`, `_idea_table`, `_set_cell`, `_is_done`) from `roadmap_dates.py`, as the plan said. A public table API there would be cleaner once `task close` (fj-004) is the third caller. → suggested task

## Execution evidence

**Tests executed:** `python3 -m pytest tests/` (written first for each unit: `tests/unit/test_frontmatter_writer.py`, `tests/unit/test_task_new.py`, contract changes in `test_task_contract_alignment.py` and `test_epic_command.py`); `python3 scripts/spine_validate.py memory`; `python3 scripts/spine_validate.py task` on a file generated by `task new`.
**Test results:** 660 passed (baseline 600: 15 frontmatter writer, 41 `task new` and report, 4 net contract tests). `spine_validate.py memory`: OK, within budget. Each new test file failed first with `ModuleNotFoundError` and the contract tests failed before the command text changed.
**Manual / external evidence:** on 2026-12-04 on branch `feature/fj-002-task-new`: `spine.py task new demo-check … --epic fj-E01 --depends-on fj-002,fj-007 --dry-run` in this repo printed the 4-line report, exit 0, and `git status` showed no new task file; `--idea I39 --epic fj-E01` and `Bad_Name` both exited 1 with a `BLOCKED:` line; in a scratch git project (prefix `fj`, copy of the fj-E01 epic) `task new social-login … --epic fj-E01 --depends-on fj-001` wrote a file whose frontmatter has no template comments, `depends_on: [fj-001]` and `roadmap_idea: I39`, and `spine_validate.py task` printed `OK`.

## Delivery summary

Delivered `spine.py task new` with the shared frontmatter writer, report and exit codes; `/spine-plan` and `/spine-epic` call it. Delivery entry: `ledger/deliveries/2026-12-04-fj-002-task-new.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 660 passed (baseline 600, tests written first); `spine_validate.py memory` OK; manual dry run in this repo wrote nothing; a task generated in a scratch project passes `spine_validate.py task`.
- **Notes promoted:** five notes (two `deviation` on the writer's `flow` option and the validator's error count, one `deviation` on the kept `completed_tasks/` mention, two `decision` on argparse and blocked option combinations) stay in the task → no promotion; the `out-of-scope` note on private `roadmap_dates` helpers → suggested task (decide in fj-004, the third caller).
- **Learnings and decisions:** none (no incident or rework; no decision met the three `@grill-me` criteria).
- **Idea Bank:** I39 stays `In Progress` (fj-003 to fj-008 are open).
- **MkDocs:** not in use in this repo.
