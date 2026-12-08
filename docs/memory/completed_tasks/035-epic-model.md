---
task_id: 035
title: Epic model and /spine-epic
goal: /spine-epic turns one roadmap idea into an epic file plus PLANNING task stubs linked by epic and depends_on, and spine.py epic status shows which tasks are ready to run
status: DONE
tags:
  - area/memory
  - area/workflow
  - type/feature
  - stack/python
branch: feature/epic-model
base: develop
execution_skill: test-driven-development
roadmap_idea: I27
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at: 2026-12-04
related_learnings: []
---

# 035-epic-model

## Discovery notes

`@grill-me` ran (2026-12-04) on the pilot's idea: epics that generate several tasks, so one session with an orchestrating agent can hand tasks to other agents that run in parallel in git worktrees. Sources: roadmap I27 (G5) and I32 (G7, paused until G5 is stable); RFC-001 SPN-23-01/02 and SPN-25-01..04 (local).

- **Slice (pilot decision):** this task is I27 only: epic model, `/spine-epic`, DAG validation, derived status with a ready list. The orchestrator, worktree per task, `touches` and the independent verifier (I32) are the follow-up, planned after one real epic has run. The ready list is the orchestrator's future input.
- **Task depth (pilot decision):** `/spine-epic` writes stubs, not full plans: frontmatter, `## Objective` and draft acceptance criteria, `status: PLANNING`, passing `spine_validate.py task`. `/spine-plan` refines each stub just before it runs. The human approves scope once, at the epic gate.
- **Origin in frontmatter (pilot request):** every generated task carries `epic: <epic_id>` naming the epic that created it, and `depends_on: [<task_id>, …]`.
- **Single owner per field (RFC principle 3):** dependencies live only in task frontmatter; the epic file holds goal, acceptance criteria and decomposition rationale, never a task list to keep in sync. Epic status is derived by script, never stored.
- **Roadmap closure without harvest changes:** stubs inherit the epic's `roadmap_idea`, so the existing harvest rule ("Done when no other open linked task remains") closes the idea when the last epic task is harvested.
- **Depends on task 033:** epic IDs reuse the developer prefix, `<prefix>-E<NN>` (e.g. `fj-E01-team-ready.md`), and stubs get IDs from `spine.py task next-id`. Execute 033 first.
- **Out of scope:** orchestrator, worktrees, `touches`, verifier (I32); `risk` and proportional gates (I26); epic lines in digest and brief (follow-up); subtasks.

## Objective

Introduce the Goal → Epic → Task hierarchy. An epic is a file in `docs/memory/epics/` created by `/spine-epic` from an Idea Bank item. The command breaks it into task stubs that point back to the epic and declare their dependencies. Scripts validate the dependency graph and derive the epic's status and its ready tasks, so a human, or later an orchestrator, knows what can start now and what can run in parallel.

## Inputs

- Task 033 (`scripts/spine_cli/task_ids.py`, prefix and next-id)
- `rules/02-memory-bank.md` (structure, task frontmatter table), `templates/docs/memory/active_tasks/_task-template.md`
- `scripts/spine_validate.py` (`task` subcommand), `scripts/spine_cli/constants.py` (`DOCS_SEED_PATHS`)
- `scripts/spine_cli/workflow_skills.py` (command → skill bundles, model tier)
- `commands/spine-plan.md`, `commands/spine-harvest.md` (roadmap_idea closure rule)
- RFC-001 SPN-23-01/02 (local)

## Expected Outputs

- `templates/docs/memory/epics/_epic-template.md`, seeded by install
- `scripts/spine_cli/epics.py`: graph load, validation, derived status, ready list, epic next-id
- `spine_validate.py epic` and `spine.py epic status|next-id`
- `commands/spine-epic.md` (`model-tier: deep`)
- `/spine-plan` refines an existing stub; rule 02, README, AGENTS.md document epics
- `tests/unit/test_epics.py`

## Acceptance Criteria (verifiable, TDD-ready)

- [x] `install` seeds `docs/memory/epics/_epic-template.md` (never overwrites); rule 02 documents `epics/`, the epic frontmatter (`epic_id`, `title`, `goal`, `roadmap_idea`, `tags`, dates) and the optional task fields `epic` and `depends_on`.
  - Test: `test_install_seed.py` seeds and preserves the template; `test_task_contract_alignment.py` checks rule 02 and the task template.
- [x] `spine_validate.py task` accepts optional `epic` and `depends_on`; `spine_validate.py epic [PATH]` exits 1 on a dependency cycle, a `depends_on` naming an unknown task, a task whose `epic` names a missing epic file, and a malformed epic frontmatter; exit 0 on a valid graph.
  - Test: `test_epics.py` fixtures for each failure and one valid DAG (legacy `NNN` and prefixed IDs mixed).
- [x] `spine.py epic status <epic_id>` prints derived status (`PLANNING` when every task is PLANNING, `DONE` when every task is DONE, else `IN_PROGRESS`) and lists ready (not DONE, all deps DONE), blocked (with the missing deps) and done tasks, reading active and completed tasks.
  - Test: fixture with fj-002 DONE, fj-003 and fj-004 depending on it, fj-005 on both → ready fj-003, fj-004; blocked fj-005.
- [x] `spine.py epic next-id` prints `<prefix>-E<NN>`, per prefix, reusing task 033's prefix resolution.
  - Test: existing `fj-E01` → `fj-E02`; another prefix unaffected.
- [x] `commands/spine-epic.md`: preflight step 0; `@grill-me` discovery; writes the epic file and stubs (`epic:`, `depends_on:`, inherited `roadmap_idea`, IDs from `task next-id`); runs `spine_validate.py task` per stub and `spine_validate.py epic`; one approval gate on the epic; sets Idea Bank `In Progress` and `next_step` to `/spine-plan` on the first ready stub. Declares `model-tier: deep`; generated for every target.
  - Test: contract assertions on the command; `test_model_tier.py` and workflow-skill tests include `spine-epic`.
- [x] `/spine-plan` given an existing stub refines it in place (same ID, keeps `epic`, `depends_on`, `roadmap_idea`) instead of allocating a new ID; it warns when a stub's deps are not DONE.
  - Test: contract assertion on `commands/spine-plan.md`.
- [ ] One `/spine-epic` run on a scratch bank breaks a sample idea into at least 3 stubs that pass both validators and show a correct ready list; full suite green.
  - Test: manual run recorded in Execution evidence; `pytest tests/`

## Test Strategy

- Positive: valid DAG, derived status transitions, ready list, epic next-id, seeding.
- Negative: cycles, unknown deps, missing epic file, malformed frontmatter.
- Regression: tasks without `epic`/`depends_on` validate as before; harvest's roadmap closure unchanged.
- Manual: one `/spine-epic` session on a scratch bank (agent-in-the-loop).
- Command: `pytest tests/`

## Implementation Plan

### Task 1: Epic graph module

**Files:**
- Create: `scripts/spine_cli/epics.py`, `tests/unit/test_epics.py`

**Step 1:** Failing tests: load tasks (active + completed), cycles, unknown deps, derived status, ready list, epic next-id.

**Step 2:** Implement with stdlib only (reuse the frontmatter reader in `memory.py` and `task_ids` helpers).

**Step 3:** Commit.

### Task 2: CLI, validator, seed

**Files:**
- Modify: `scripts/spine.py`, `scripts/spine_validate.py`, `scripts/spine_cli/constants.py`
- Create: `templates/docs/memory/epics/_epic-template.md`
- Test: `test_spine_validate.py`, `test_install_seed.py`

**Step 1:** Failing tests for `epic status`, `epic next-id`, `spine_validate.py epic`, task field acceptance, seeding.

**Step 2:** Wire subcommands and seed path.

**Step 3:** Commit.

### Task 3: Commands and docs

**Files:**
- Create: `commands/spine-epic.md`
- Modify: `commands/spine-plan.md`, `rules/02-memory-bank.md`, `templates/docs/memory/active_tasks/_task-template.md`, `README.md`, `AGENTS.md`

**Step 1:** Contract tests; watch them fail.

**Step 2:** Write the command and doc changes.

**Step 3:** Full suite, manual scratch-bank run, commit.

## Execution notes

- 2026-12-04 — decision — A task in `completed_tasks/` counts as DONE whatever its frontmatter `status` says, so the ready list stays right if a harvest forgot to set it. → no promotion
- 2026-12-04 — decision — `spine_validate.py epic [PATH]` also takes `--project-root` (default: cwd) like `memory`; with PATH it checks that epic and its own tasks, a dependency may still point at any task. → no promotion
- 2026-12-04 — deviation — Plan steps "Commit" in Tasks 1-3 were not run: nothing was committed, all changes are uncommitted on `feature/epic-model` (commit rule: only when asked). Left for `/spine-harvest` Part B or `/spine-commit`. → no promotion
- 2026-12-04 — deviation — The scratch-bank run was driven by a script that follows the command's steps with the real CLIs (install seed, `epic next-id`, `task next-id` per stub written in dependency order, both validators, `epic status`), not by a live LLM `/spine-epic` session. `@grill-me` and the decomposition judgment are not exercised. See Manual / external evidence; the last acceptance criterion stays unchecked until a pilot runs the command once.
- 2026-12-04 — out-of-scope — `epic status` lists a task already `IN_PROGRESS` or `REVIEW` under Ready (AC: not DONE, all deps DONE). An orchestrator will need to tell "can start" from "already running"; add a started marker or filter when I32 is planned. → Known Opportunities
- 2026-12-04 — out-of-scope — `spine_validate.py staged` (pre-commit) does not check `docs/memory/epics/` files; only task and ledger entries. → Known Opportunities

## Execution evidence

**Tests executed:**

- `python3 -m pytest tests/unit/test_epics.py` (new: graph, validation, derived status, next-id, CLI, validator)
- `python3 -m pytest tests/unit/test_epic_command.py tests/unit/test_model_tier.py tests/unit/test_install_seed.py tests/unit/test_task_contract_alignment.py`
- `python3 -m pytest tests/`
- `python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/035-epic-model.md`; `python3 .spine/scripts/spine_validate.py memory`

**Test results:**

- `pytest tests/`: 596 passed. Each new test file was run red before its implementation (ImportError for `spine_cli.epics`, missing template, missing command).
- Task and memory validators: OK, memory bank within budget.

**Manual / external evidence:**

- Who ran it: agent (Claude Code) | When: 2026-12-04 | Commit/branch: `feature/epic-model`, uncommitted
  - Command: `spine.py install --core` into a scratch repo, then the `/spine-epic` steps by script: `epic next-id` → `fj-E01`; epic file from the seeded template; 4 stubs (schema; api and ui depend on schema; e2e on api and ui) with `task next-id` between writes → `fj-001..fj-004`; `spine_validate.py task` per stub, `spine_validate.py epic`, `epic status`.
  - Summary: seeded `docs/memory/epics/_epic-template.md`; all 4 stubs and the epic validate; ready list `fj-001`, then `fj-002, fj-003` after `fj-001` moved to `completed_tasks/`, `fj-004` blocked on both; a back-edge `fj-001 → fj-004` makes `spine_validate.py epic` exit 1 with two cycle errors. Not exercised: `@grill-me`, the approval gate, the roadmap and `next_step` writes (LLM steps).
  - Raw output: scratch repo `/tmp/claude-1000/s/969336480642/scratchpad/scratch` (temporary)

## Delivery summary

Delivered 2026-12-04. Evidence: `pytest tests/` 596 passed; task and memory validators OK; a scripted scratch-bank run (4 stubs, ready list `fj-001` then `fj-002, fj-003`, cycle rejected). Delivery entry: `2026-12-04-035-epic-model`. Not verified: a live `/spine-epic` session; the last acceptance criterion stays unchecked.

Note routing: both `decision` notes → no promotion; the commit-skipped and scripted-run `deviation` notes → no promotion; the two `out-of-scope` notes → product-context Known Opportunities.
