---
task_id: 033
title: Unique task IDs per developer
goal: New tasks get a collision-free <prefix>-NNN ID from a script, so two developers planning on different branches never pick the same task number
status: DONE
tags:
  - area/memory
  - area/workflow
  - type/feature
  - stack/python
branch: feature/unique-task-ids
base: develop
execution_skill: test-driven-development
roadmap_idea: I23
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at: 2026-12-04
related_learnings: []
---

# 033-unique-task-ids

## Discovery notes

`@grill-me` ran (2026-12-04) on the pilot's idea "Spine works for teams, not only solo". Source: roadmap G4 and RFC-001 SPN-22-01 (local, `docs/documentation/evolucao/files/RFC-001-tasks.md`; open question 1: ID format).

- **Scope (pilot decision):** the first team task is I23 (unique task IDs). It is the base for I24 (owner + claim), for epics that generate several tasks (task 035) and for parallel worktrees (I32). I24, I38 and the PR-first team flow stay out.
- **ID format (pilot decision):** `<prefix>-<NNN>`, e.g. `fj-001-unique-task-ids.md`. Prefix from `git config spine.prefix`, else the initials of `git config user.name` (first letter of the first and last word, ASCII-folded, lowercase: "Fernando Juste" → `fj`). Sequence is per prefix, max + 1 over `active_tasks/` and `completed_tasks/`, three digits, starting at `001`. Rejected: short random IDs (unreadable, unordered) and NNN reserved by push (needs network at plan time, couples I23 to I24).
- **Rollout (pilot decision):** default for every new task, Spine included (its next task after this plan is `fj-001`). Legacy `NNN` files stay valid everywhere; no migration.
- **Branch:** new tasks use `feature/<task_id>-<descriptive-name>` (e.g. `feature/fj-001-unique-task-ids`), confirmed by the pilot at the approval gate: two devs who pick the same descriptive name still get different branches.
- **Solo Lean wording rides along:** framing only (rule 01 title and description, README intro and "Solo Developer Daily Routine", Spine's own `project-brief.md`). The `global/` diff is shown to the pilot before it is written.
- **Known limit:** the same dev planning on two branches at once can still collide on their own prefix; two devs with the same initials must set `spine.prefix`. Both are documented, not solved here.
- **Out of scope:** `owner`/`claimed_at` and claim by push (I24); `AGENTS.md` template (I38); `/spine-commit` "Solo workflow" PR default (behavior change, later team idea); duplicate-prefix detection (needs I24's `owner`).

## Objective

Replace "scan for max NNN" with a deterministic ID allocator. `python3 .spine/scripts/spine.py task next-id` prints the next `<prefix>-NNN` for the current git identity; `/spine-plan` uses it. Every script that reads task files (digest, brief, memory and staged validators, preflight `--task`) accepts both the legacy `NNN-` and the new `<prefix>-NNN-` names. The "Solo Lean" framing goes away so Spine presents itself as a workflow for one or more developers.

## Inputs

- `scripts/spine_cli/memory.py:31` (`TASK_FILE_RE = ^\d{3}-.+\.md$`), `:298` and `:322` (numeric sort, `stem[:3]` fallback)
- `scripts/spine_cli/brief.py:82`, `:140` (same assumptions)
- `scripts/spine_validate.py` `task`, `memory` and `staged` subcommands (task_id / filename checks, open-task scan)
- `scripts/spine_cli/preflight.py` (`--task PATH`)
- `commands/spine-plan.md` step 4 (sequential numbering), `commands/spine-harvest.md` (delivery file name `YYYY-MM-DD-NNN-slug`)
- `rules/01-core-protocol.md`, `rules/02-memory-bank.md` (task template table, file naming), `templates/docs/memory/active_tasks/_task-template.md`
- `README.md`, `AGENTS.md`, `docs/memory/global/project-brief.md`

## Expected Outputs

- `scripts/spine_cli/task_ids.py` (prefix resolution, ID parsing, next-id) and a `task next-id` subcommand in `scripts/spine.py`
- Task-file recognition shared from one place and used by memory, brief, validators and preflight
- Updated `/spine-plan` step 4, rule 02, task template, README, AGENTS.md
- "Solo Lean" framing removed from rule 01, README and Spine's `project-brief.md`
- `tests/unit/test_task_ids.py` plus regression updates in the digest, brief and validator tests

## Acceptance Criteria (verifiable, TDD-ready)

- [x] `spine.py task next-id` prints `<prefix>-<NNN>`: prefix from `git config spine.prefix`, else the initials of `user.name`; NNN is max + 1 for that prefix over active and completed tasks (legacy `NNN` files ignored); exit 1 with a `git config spine.prefix <xx>` instruction when neither is set or the prefix is invalid.
  - Test: `test_task_ids.py` with temp git repos: `spine.prefix` wins over the name, "Fernando Juste" → `fj`, accented names fold to ASCII, `fj-001` + `fj-002` existing → `fj-003`, `ab-007` does not change `fj`'s sequence, no identity → exit 1 and message.
- [x] Two clones with different identities planning in parallel never produce the same ID.
  - Test: two temp clones of one origin, each allocates and commits a task on its own branch; both branches merge into develop with no file-name or `task_id` collision.
- [x] `spine_validate.py task` accepts `task_id: 007` with `007-x.md` and `task_id: fj-001` with `fj-001-x.md`; rejects a `task_id` that does not match the file name and malformed IDs (`FJ-1`, `f-001`, `fj-01`).
  - Test: parametrized cases in `test_spine_validate.py`.
- [x] Digest, brief, `spine_validate.py memory` (open tasks), `staged` and `preflight --task` recognize prefixed task files next to legacy ones; legacy output is unchanged; ordering is stable (legacy by number, then prefixed by prefix and number).
  - Test: fixtures with `031-a.md`, `fj-001-b.md`, `ab-002-c.md` in `test_memory_digest.py`, `test_pilot_brief.py`, `test_memory_open_tasks.py`, `test_precommit_staged.py`, `test_preflight.py`.
- [x] `/spine-plan` step 4 calls `spine.py task next-id` (fallback text for an old `.spine`: legacy scan) and sets `branch: feature/<task_id>-<name>`; rule 02, the task template, README and AGENTS.md describe the format, the prefix setting and the known limits.
  - Test: `test_task_contract_alignment.py` asserts `/spine-plan` names `task next-id` and no longer says "scan … for max NNN"; rule 02 and template mention `<prefix>-NNN`.
- [x] No "Solo Lean" / solo-only framing remains in `rules/`, README intro and Spine's `project-brief.md` (the `global/` diff shown to the pilot before writing); `/spine-commit`'s solo PR default is left untouched and listed as a follow-up.
  - Test: `grep -rn -i "solo lean\|solo-lean" rules/ README.md` returns nothing (asserted in `test_task_contract_alignment.py`).
- [x] Full suite green.
  - Test: `pytest tests/`

## Test Strategy

- Positive: allocation per prefix, mixed legacy and prefixed banks in every reader, validator acceptance of both formats.
- Negative: no git identity, invalid prefix, mismatched `task_id`, malformed IDs.
- Regression: existing digest, brief, validator and preflight tests stay green unchanged on legacy-only fixtures.
- Command: `pytest tests/`

## Implementation Plan

### Task 1: ID module and CLI

**Files:**
- Create: `scripts/spine_cli/task_ids.py`, `tests/unit/test_task_ids.py`
- Modify: `scripts/spine.py` (dispatch `task next-id`)

**Step 1:** Failing tests for prefix resolution (config, initials, folding, invalid) and next-id sequencing.

**Step 2:** Implement `resolve_prefix`, `parse_task_stem` (legacy or prefixed → id), `next_task_id`; wire the subcommand.

**Step 3:** Two-clone parallel test; commit.

### Task 2: Readers accept both formats

**Files:**
- Modify: `scripts/spine_cli/memory.py`, `scripts/spine_cli/brief.py`, `scripts/spine_validate.py`, `scripts/spine_cli/preflight.py`
- Test: the regression test files listed above

**Step 1:** Add mixed-bank fixtures; watch them fail.

**Step 2:** Replace `TASK_FILE_RE`, `stem[:3]` and `int(task_id)` sorts with `task_ids` helpers; validator task_id ↔ filename check for both formats.

**Step 3:** Run the full suite; commit.

### Task 3: Commands, rules, docs, framing

**Files:**
- Modify: `commands/spine-plan.md`, `rules/01-core-protocol.md`, `rules/02-memory-bank.md`, `templates/docs/memory/active_tasks/_task-template.md`, `README.md`, `AGENTS.md`, `docs/memory/global/project-brief.md` (diff to pilot first; update `summary:`)
- Test: `tests/unit/test_task_contract_alignment.py`

**Step 1:** Contract tests for the new wording; watch them fail.

**Step 2:** Edit docs; show the `project-brief.md` diff to the pilot before writing it.

**Step 3:** Full suite; commit.

## Execution notes

- 2026-12-04 — decision — A single-word `user.name` ("Madonna") gives its first two letters (`ma`) instead of failing; a name with fewer than two ASCII letters still exits 1 with the `spine.prefix` hint. Prefix pattern is 2-4 lowercase letters so `spine.prefix` can disambiguate same initials (`fjs`). → DEC 2026-12-04-prefixed-task-ids
- 2026-12-04 — deviation — `TASK_FILE_RE` now lives in `task_ids.py` and `memory.py` imports it, so every reader shares one definition (plan said "shared from one place"; no behavior change for legacy names). → no promotion
- 2026-12-04 — decision — `spine_validate.py task` checks `task_id` format always, and the `task_id` ↔ file name match only when the file name is a task name; fixtures named `task.md` keep validating. → no promotion
- 2026-12-04 — environment — `spine_validate.py task` already fails on pre-existing legacy completed tasks without frontmatter (008-012 and others); unrelated to this task, not touched. → no promotion
- 2026-12-04 — out-of-scope — `commands/spine-commit.md` "Solo workflow" PR default (lines 74-90), `templates/docs/workflow/gitflow-operacional.md` ("Solo Dev" title) and `tech-context.md` `WORKFLOW_MODE | solo-gitflow` still carry solo framing; behavior or wording change for a later team idea. → Known Opportunities
- 2026-12-04 — out-of-scope — `commands/spine-execute.md` and `/spine-plan` checklist still say `feature/<descriptive-name>`; `feature/fj-001-x` already matches, so left unchanged. → no promotion

## Execution evidence

**Tests executed:** `pytest tests/unit/test_task_ids.py`, `pytest tests/` (full suite), `python3 scripts/spine_validate.py memory`
**Test results:** `pytest tests/`: 545 passed. `test_task_ids.py`: 41 passed, including the two-clone parallel test (identities `Fernando Juste` and `Ana Borges` → `fj-001` / `ab-001`, both branches merge into develop with distinct files). `spine_validate.py memory`: OK (3 open tasks, within budget).
**Manual / external evidence:** `docs/memory/global/project-brief.md` diff approved by the pilot in-session on 2026-12-04 before it was written.

## Delivery summary

Delivered on `feature/unique-task-ids`. Evidence: `pytest tests/` 545 passed (41 new in `test_task_ids.py`, including the two-clone parallel test); `spine_validate.py memory` OK; `project-brief.md` diff approved by the pilot.

Execution notes routed: single-word prefix rule and prefix pattern → `DEC 2026-12-04-prefixed-task-ids`; shared `TASK_FILE_RE`, validator filename check, legacy-task validator failures, `feature/<descriptive-name>` wording → no promotion; solo wording left in `/spine-commit`, the gitflow template and `tech-context.md` → Known Opportunities. No learnings (no incident or rework). Follow-up suggested to the pilot, not recorded as an idea: `SPINE_PREFIX` env override for CI and agent sandboxes without a git identity.
