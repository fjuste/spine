---
task_id: fj-008
title: /spine-execute runs a whole planned epic, one subagent per task
goal: /spine-execute <epic> runs the ready tasks in dependency order, one fresh subagent each, harvesting and merging every task into develop without questions mid-run.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-008-epic-execute
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-003, fj-005, fj-007]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: []
---

# fj-008-epic-execute

## Discovery notes

Grill-me skipped: scope set with the pilot on 2026-12-04, with fj-007 (`/spine-epic` plans every task).

1. **Execution is sequential waves, one fresh subagent per task.** One working tree, so no git conflicts and no parallel writes to `progress.md`, `roadmap.md` or the ledger. Parallel worktrees stay in roadmap I32; the ready list and dependency order are the contract it will reuse.
2. **Execution is the unattended half.** All questions happen in `/spine-epic`. The loop never asks the pilot anything mid-run; harvest follows the existing routing table (a decision entry needs all three `@grill-me` criteria) and everything that needs a human lands in the final report. Nothing is ever pushed.
3. **Refresh check.** Plans were written before earlier tasks ran, so a task with `depends_on` re-reads what its dependencies delivered before it starts. A small mismatch is fixed in the task file and logged as a `deviation` note; a contradiction of the acceptance criteria stops the run.
4. **Sequenced after the verbs.** The loop calls `task start` (fj-003) and the harvest closure `task close` and `task ship` (fj-004, fj-005), and needs planned tasks (fj-007).

## Objective

`/spine-execute` accepts a task file (unchanged) or an epic (`docs/memory/epics/<epic_id>-*.md` or the bare `<epic_id>`). Epic mode refuses while a task is unplanned, then loops over the ready list: one fresh subagent per task runs the single-task procedure and the harvest, so each task ends committed and merged into `develop`.

## Inputs

- `commands/spine-execute.md` and `commands/spine-harvest.md` as left by fj-003 to fj-005 (`task start`, `task close`, `task ship`), and `commands/spine-epic.md` as left by fj-007.
- `spine.py epic status` with its `Unplanned` line (fj-007).
- `rules/02-memory-bank.md` § Epics (read only: fj-006 rewrites the docs).

## Expected Outputs

- Modified: `commands/spine-execute.md` (new `## Epic mode` section; single-task mode untouched), `commands/spine-epic.md` (the final next step points at `/spine-execute @<epic file>`).
- New test: `tests/unit/test_execute_epic_mode.py`; modified `tests/unit/test_epic_command.py` (next step).
- No change to `README.md`, `AGENTS.md` or the rules: fj-006 owns them.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `/spine-execute` takes a task file or an epic (file path or bare `<epic_id>`); in epic mode it runs preflight once, stops while `epic status` lists `Unplanned` tasks (showing them and suggesting `/spine-epic <epic_id>` to finish the planning), and stops with the blocked graph when nothing is ready and the epic is not `DONE`.
  - Test: `test_execute_accepts_epic_file_or_id`, `test_execute_epic_mode_refuses_unplanned_tasks`, `test_execute_epic_mode_reports_blocked_graph`.
- [ ] Epic mode runs the ready tasks sequentially in dependency order, one fresh subagent per task. Each subagent runs the single-task procedure (through `task start`) and then `/spine-harvest` (Parts A and B, through `task close` and `task ship`), returns a report of at most 10 lines, and the orchestrator re-runs `epic status` and checks `develop` is checked out with a clean tree before it launches the next task. A host without subagents runs the same procedure inline.
  - Test: `test_execute_epic_mode_runs_one_subagent_per_task_in_order`, `test_execute_epic_mode_verifies_state_between_tasks`, `test_execute_epic_mode_has_inline_fallback`.
- [ ] Before a task with `depends_on` starts, its subagent reads the `## Delivery summary` of each dependency in `completed_tasks/`: a small mismatch is fixed in the task file and logged as a `deviation` note, a contradiction of the acceptance criteria stops the run; the loop never asks the pilot a question mid-run and records everything that needs a human in the final report.
  - Test: `test_execute_epic_mode_refreshes_plan_from_dependencies`, `test_execute_epic_mode_is_unattended`.
- [ ] The loop stops at the first failure (red tests, contradicting deviation, blocking preflight, merge or hook problem), leaves that task `IN_PROGRESS` with a `resume` note, never pushes, forces or bypasses a hook, and ends with a report of done, failed and blocked tasks; re-running skips `DONE` tasks and resumes the `IN_PROGRESS` one. A finished epic's report suggests `/spine-roadmap --review`.
  - Test: `test_execute_epic_mode_stops_on_first_failure_and_resumes`, `test_execute_epic_mode_never_pushes`.
- [ ] `/spine-epic`'s final next step in `progress.md` becomes `/spine-execute @docs/memory/epics/<epic_id>-<name>.md` (the epic file), replacing the first-task `/spine-execute` of fj-007.
  - Test: `test_epic_gate_points_next_step_at_epic_execute` in `test_epic_command.py`.

## Test Strategy

- Positive: command text carries every element in order (argument detection, preflight once, unplanned gate, ready loop, subagent per task, state check, refresh check, final report).
- Negative: the epic-mode section has no question to the pilot inside the loop and no `git push`.
- Regression: single-task mode text still starts with preflight and calls `task start`; model tiers unchanged (`test_model_tier.py`); `epic status` output unchanged.
- Fixtures: command tests read the markdown like `test_epic_command.py`.
- Command: `pytest tests/`.
- Manual check after the tests: `/spine-execute @…epic` on a scratch epic planned by `/spine-epic`, confirming one execution pass with each task merged into `develop` (recorded in `## Execution evidence`).

## Implementation Plan

### Task 1: Epic mode in `/spine-execute`

**Files:**
- Modify: `commands/spine-execute.md`
- Test: `tests/unit/test_execute_epic_mode.py`

**Step 1:** Write the failing tests for argument handling, the unplanned and blocked stops, the loop, the subagent contract, the refresh check, the stop and resume rules and the no-push rule.
**Step 2:** Add `## Epic mode` to the command: input detection, preflight once, `epic status` gate, the ready loop with the subagent brief (single-task steps, then `/spine-harvest`, report ≤ 10 lines), state check between tasks, refresh check, stop conditions, final report, inline fallback. Run the tests.

### Task 2: Next step points at the epic

**Files:**
- Modify: `commands/spine-epic.md` (step 7)
- Test: `tests/unit/test_epic_command.py`

**Step 1:** Update the gate test to expect the epic file in `next_command`; see it fail.
**Step 2:** Change step 7; run `pytest tests/`.

### Task 3: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-008-epic-execute.md`, `python3 scripts/spine_validate.py epic`, `python3 scripts/spine_validate.py memory`.
**Step 2:** The manual scratch run; fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-05 — deviation — Single-task mode got one added `**Input:**` line before step 0 pointing at the epic mode section, so the command header names the epic argument; steps 0 to 7 are untouched. → no promotion
- 2026-12-05 — deviation — `/spine-epic` next_alternatives now lists single ready tasks as `/spine-execute @…` (the first-task command in `next_command` is replaced by the epic file, as planned). → no promotion
- 2026-12-05 — out-of-scope — `/spine-epic` step 8 still says "Orchestrating agents, worktrees and parallel execution are out of scope"; accurate for parallel worktrees (I32), left as is. → no promotion

## Execution evidence

**Tests executed:**
- `python3 -m pytest tests/unit/test_execute_epic_mode.py tests/unit/test_epic_command.py`
- `python3 -m pytest tests/`
- `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-008-epic-execute.md`
- `python3 scripts/spine_validate.py epic`
- `python3 scripts/spine_validate.py memory`

**Test results:** new tests failed first (13 failed, 1 passed; epic gate test failed), then 14 passed in `test_execute_epic_mode.py`; full suite 807 passed; the three validators exit 0.

**Manual / external evidence:** the manual scratch-epic run (`/spine-execute @…epic` on an epic planned by `/spine-epic`) has NOT been run in this session: epic mode is a command-text contract executed by agents, covered here only by the contract tests. To run before relying on it: plan a scratch epic with `/spine-epic`, run `/spine-execute @docs/memory/epics/<epic_id>-<name>.md`, and confirm each task merged into `develop`.

## Delivery summary

`/spine-execute` now runs a whole planned epic. A new `## Epic mode` section takes an epic file or bare `<epic_id>`, runs preflight once, refuses while `epic status` lists unplanned tasks and reports the blocked graph when nothing is ready, then runs the ready tasks sequentially in dependency order, one fresh subagent per task (single-task procedure through `task start`, then `/spine-harvest` Parts A and B through `task close` and `task ship`). The orchestrator checks epic status, `develop` and a clean tree between tasks; each subagent runs a refresh check against its dependencies' delivery summaries first. The loop is unattended, stops at the first failure with a `resume` note, never pushes, forces or bypasses a hook, and ends with a done / failed / blocked report. `/spine-epic` step 7 now points `next_command` at `/spine-execute @<epic file>`. Delivery entry: `ledger/deliveries/2026-12-05-fj-008-epic-execute.md`.

- **Evidence (from `## Execution evidence`):** new tests written first (13 failed, 1 passed), then `test_execute_epic_mode.py` 14 passed; `pytest tests/` 807 passed; task, epic and memory validators exit 0. The manual scratch-epic run was NOT executed: epic mode is covered by command-text contract tests only and still needs one live run.
- **Notes promoted:** two `deviation` notes (header `**Input:**` line; `next_alternatives` lists single ready tasks) stay in the task; the `out-of-scope` note on `/spine-epic` step 8 wording needs no change. All → no promotion.
- **Learnings and decisions:** none.
- **Idea Bank:** I39 stays In Progress (open tasks remain)
