---
task_id: fj-007
title: /spine-epic plans every task of the epic and a re-run completes the unplanned ones
goal: Calling /spine-epic leaves the whole epic planned (each task with a complete plan, discovery included), behind one final approval gate, and a re-run plans only the tasks still unplanned.
status: DONE
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-007-epic-planning
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-002]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: [LEARN-010]
---

# fj-007-epic-planning

## Discovery notes

Grill-me skipped: the pilot's feedback on the first `/spine-epic` run fixes the scope. Stubs forced one `/spine-plan` per task before anything could run. Decisions taken with the pilot on 2026-12-04:

1. **Planning is the interactive half, execution the unattended half.** `/spine-epic` runs the `/spine-plan` procedure once per task, behind the scenes, including `@grill-me` sessions with the pilot. Many questions during planning are fine; the result is a fully planned epic that `/spine-execute <epic>` (fj-008) runs as a batch without questions.
2. **One final approval gate.** The pilot answers the discovery questions task by task and approves the planned epic once, not each plan.
3. **Split from the execution loop.** Planning depends only on `task new` (fj-002), so the remaining tasks of fj-E01 can be planned with it. The execution loop (fj-008) depends on `task start`, `task close` and `task ship`.
4. **A re-run completes an existing epic.** `epic status` reports `Unplanned (n)`; `/spine-epic <epic_id>` plans exactly those tasks. This covers epics created with stubs, and a planning session that stopped midway (state lives in the task files).

## Objective

- **`/spine-epic`**, per task in dependency order: `task new --epic <id> --depends-on …` creates the file (fj-002); then the `/spine-plan` procedure fills it: conditional `@grill-me` with the same triggers (`skip discovery` skips it for all tasks), `@writing-plans` to the task contract, execution skill, the scope check (≤ 7 criteria, ≤ 2 skills, one domain), test strategy and contract validation. It skips what the epic already owns: preflight, the Idea Bank update and the per-task approval gate. Each task file is complete before the next task starts, so later plans can name the inputs and outputs of earlier ones.
- **Scope check failure** returns to the decomposition step: splitting or merging a task changes the epic, so the pilot decides.
- **`spine.py epic status`** prints `Unplanned (n): <ids>` for open tasks that still hold the stub note or lack `## Test Strategy`.
- **Re-run:** `/spine-epic <epic_id>` (or an `I<n>` whose epic exists) no longer stops at "epic exists"; it plans the unplanned tasks in dependency order and leaves planned ones untouched.
- **Final gate** shows the epic, a table of tasks (ID, title, `depends_on`, criteria count), the waves and the ready list. On approval `progress.md` points at `/spine-execute @…` for the first ready task (fj-008 switches it to the epic).

`/spine-plan` stays for a single task outside an epic.

## Inputs

- `commands/spine-epic.md` and `commands/spine-plan.md` as left by fj-002 (`task new` in step 5).
- `scripts/spine_cli/epics.py` (`derive_status`, `format_status`, `load_tasks`) and `tests/unit/test_epics.py`, `tests/unit/test_epic_command.py`.
- `rules/02-memory-bank.md` § Epics and the `/spine-epic` paragraph of `AGENTS.md` (read only: fj-006 rewrites the docs).

## Expected Outputs

- Modified: `scripts/spine_cli/epics.py`, `commands/spine-epic.md`, one sentence in `commands/spine-plan.md` (remains for single tasks).
- Modified tests: `tests/unit/test_epics.py`, `tests/unit/test_epic_command.py`.
- No change to `README.md`, `AGENTS.md` or the rules: fj-006 owns them.

## Acceptance Criteria (verifiable, TDD-ready)

- [x] `/spine-epic` creates each task with `task new --epic … --depends-on …` and then runs the `/spine-plan` procedure on it (discovery per its triggers, `@writing-plans`, execution skill, scope check, test strategy, contract validation), in dependency order, finishing one task file before starting the next; the stub note and the "`/spine-plan` refines it" wording are gone.
  - Test: `test_epic_command_runs_the_plan_procedure_per_task`, `test_epic_command_has_no_stub_note`, `test_epic_command_finishes_each_task_before_the_next`.
- [x] Per-task discovery may ask the pilot questions (`@grill-me`), `skip discovery` / `no grill` / `direct plan` skips it for every task, and no per-task approval gate exists: the only gate is the final one on the epic; a failed scope check sends the run back to the decomposition step.
  - Test: `test_epic_command_allows_discovery_per_task_and_one_gate`, `test_epic_command_scope_failure_returns_to_decomposition`.
- [x] The final gate lists the epic, a table (ID, title, `depends_on`, criteria count), the waves and the ready list, and on approval the next step in `progress.md` is `/spine-execute @docs/memory/active_tasks/<first ready id>-<name>.md`.
  - Test: `test_epic_gate_lists_tasks_waves_and_next_step`.
- [x] `spine.py epic status <id>` prints `Unplanned (n): <ids>` (`-` when none) for open tasks with the `Stub written by` note or without `## Test Strategy`; `DONE` tasks are never listed and the other lines keep their format.
  - Test: `test_epic_status_lists_unplanned_tasks`, `test_epic_status_unplanned_empty_for_planned_tasks`, `test_epic_status_never_lists_done_tasks_as_unplanned`.
- [x] `/spine-epic <epic_id>`, or an `I<n>` whose epic exists, plans exactly the tasks listed `Unplanned` in dependency order and leaves planned tasks untouched; with none unplanned it says so and points at execution; an unknown epic ID stops with the message.
  - Test: `test_epic_command_accepts_epic_id_and_plans_only_unplanned_tasks`, `test_epic_command_with_nothing_unplanned_points_at_execute`.
- [x] Discovery runs in the main session with the pilot; each plan is then written by a fresh subagent that reads the epic, its task file and the earlier task files from disk, never asks the pilot anything and returns a report of at most 10 lines; the main session waits for it before the next task, takes a failed scope check back to the pilot, and runs the same steps inline on a host without subagents.
  - Test: `test_epic_command_writes_each_plan_in_a_fresh_subagent`, `test_epic_command_keeps_discovery_in_the_main_session`, `test_epic_command_has_inline_planning_fallback`.

## Test Strategy

- Positive: command text carries every element in order (select or resume, decomposition, `task new` then plan procedure per task, validation, one gate, next step); `epic status` prints the `Unplanned` line correctly.
- Negative: a stub task (note, or no `## Test Strategy`) is unplanned; the command has no per-task approval gate and no stub wording.
- Regression: `epic status` header, Ready, Blocked and Done lines unchanged (`test_epics.py`); `/spine-epic` keeps the explicit Idea Bank rules, no code, no branch, no commit; model tiers unchanged (`test_model_tier.py`).
- Fixtures: tmp project with an epic file and tasks in `active_tasks/` and `completed_tasks/` (pattern of `test_epics.py`); command tests read the markdown like `test_epic_command.py`.
- Command: `pytest tests/`.
- Manual check after the tests: run `/spine-epic <epic_id>` on an epic with stubs and confirm the tasks end planned behind one gate (recorded in `## Execution evidence`).

## Implementation Plan

### Task 1: Unplanned detection in `epic status`

**Files:**
- Modify: `scripts/spine_cli/epics.py`
- Test: `tests/unit/test_epics.py`

**Step 1:** Write the three failing `epic status` tests.
**Step 2:** Add `unplanned: list[str]` to `EpicStatus`; in `derive_status` fill it for non-`DONE` members from the task file body (marker `Stub written by`, or no `## Test Strategy` heading); print `Unplanned (n): …` after the Blocked line in `format_status`. Run `pytest tests/unit/test_epics.py`.

### Task 2: `/spine-epic` plans every task

**Files:**
- Modify: `commands/spine-epic.md` (steps 1, 4, 5, 7 and the restrictions), `commands/spine-plan.md` (one sentence)
- Test: `tests/unit/test_epic_command.py`

**Step 1:** Replace the stub tests with the plan-procedure, discovery, gate and re-run tests; see them fail.
**Step 2:** Rewrite step 5 as `task new` then the `/spine-plan` procedure per task (list what it skips), step 1 so an existing epic means "plan its unplanned tasks", and step 7 for the final gate and next step. Keep the rejection cleanup. Run the tests.

### Task 3: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-007-epic-planning.md`, `python3 scripts/spine_validate.py epic`, `python3 scripts/spine_validate.py memory`.
**Step 2:** The manual run of the Test Strategy; fill `## Execution notes` and `## Execution evidence`.

## Execution notes

- 2026-12-05 — deviation — The plan defined "unplanned" as the `Stub written by` note or no `## Test Strategy` heading. `task new` writes the full template, which already has that heading, so a fresh skeleton would count as planned. `epics.py` also treats the template placeholders (`[Criterion 1]`, `` `pytest ...` ``, `[Input files/data]`) as unplanned; the criterion's wording is unchanged and still satisfied (test `test_epic_status_lists_a_fresh_task_new_skeleton_as_unplanned`). Not a contradiction of the plan, so execution continues. → no promotion
- 2026-12-05 — incident — Running `epic status fj-E01` on the real epic listed fj-007 (fully planned) as unplanned. Root cause: the first detector matched the marker strings anywhere in the file, and this task's own criteria and notes quote them. Fix: match whole lines only (`> Stub written by`, `- [ ] [Criterion 1]`, ``- Command: `pytest ...` ``, `- [Input files/data]`); regression test `test_epic_status_ignores_marker_text_quoted_in_prose`. The test was written together with the fix, so it was not seen failing against the old detector; the real-epic run is the evidence of the old failure. → LEARN-010
- 2026-12-05 — out-of-scope — `commands/spine-epic.md` step 1 and the `/spine-plan` stub-refine paragraph (`commands/spine-plan.md` step 4) still describe stubs for epics written before this change; kept on purpose so old epics (fj-003..006) keep working. fj-006 (docs pass) should decide whether to drop the stub wording once no stubs remain. → suggested task (fj-006)
- 2026-12-05 — deviation — Pilot-approved change of approach (option 1 of three discussed): planning ran every task inline in one session, so context grew with each plan. Now discovery (`@grill-me`) stays in the main session, because a subagent cannot talk to the pilot, and each plan is written by a fresh subagent that reads the earlier task files from disk, mirroring the one-subagent-per-task execution of fj-008. Added criterion 6; the five original criteria are unchanged. The task went back to `IN_PROGRESS` for the change. → no promotion

## Execution evidence
**Tests executed:** `python3 -m pytest tests/` · `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-007-epic-planning.md` · `python3 scripts/spine_validate.py epic` · `python3 scripts/spine_validate.py memory` · `python3 scripts/spine.py epic status fj-E01`
**Test results:** `pytest tests/`: 677 passed (after the fresh-subagent change); the task, epic and memory validators exit 0; `epic status fj-E01` prints `Unplanned (4): fj-003, fj-004, fj-005, fj-006`.
**Manual / external evidence:** the manual `/spine-epic <epic_id>` run from the Test Strategy was **not** performed: it plans fj-003..006 interactively with the pilot (`@grill-me`) and cannot run unattended in the execution session. A first attempt on 2026-12-05 was stopped by the pilot before any file was written, which led to the fresh-subagent change; it should be re-run in a new session. What was checked instead: `epic status fj-E01` on the real epic lists exactly the four stub tasks and not fj-007 (branch `feature/fj-007-epic-planning`, 2026-12-05). The pilot should run `/spine-epic fj-E01` to close this check.

## Delivery summary

Delivered on `feature/fj-007-epic-planning`; delivery entry `2026-12-05-fj-007-epic-planning`. Evidence (see `## Execution evidence`): `pytest tests/` 677 passed, task, epic and memory validators exit 0, `epic status fj-E01` lists exactly fj-003 to fj-006. The manual `/spine-epic fj-E01` run was not performed; it is the next step.

Execution notes routed: placeholder-lines deviation → no promotion; false-positive incident → LEARN-010; stub-wording out-of-scope → suggested task (fj-006 docs pass); fresh-subagent planning deviation (pilot-approved) → no promotion.
