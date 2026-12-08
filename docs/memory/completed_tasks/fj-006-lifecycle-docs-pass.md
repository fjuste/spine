---
task_id: fj-006
title: Rules, commands and docs describe the five lifecycle verbs consistently
goal: The delivery commands, the core skills, the rules, the README and AGENTS.md describe task new, start, review, close and ship the same way, and a guard test keeps the mechanical prose from coming back.
status: DONE
tags:
  - area/workflow
  - type/docs
  - stack/python
branch: feature/fj-006-lifecycle-docs-pass
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-003, fj-005, fj-007, fj-008]
created_at: 2026-12-04
updated_at: 2026-12-05
completed_at: 2026-12-05
related_learnings: []
---

# fj-006-lifecycle-docs-pass

## Discovery notes

`@grill-me` with the pilot on 2026-12-05 (`/spine-epic fj-E01` re-run).

1. **Five verbs, not four.** fj-003's discovery added `spine.py task review` (Completion Gate, `REVIEW`); the docs describe `task new`, `task start`, `task review`, `task close` and `task ship`. `task start` replaces the `/spine-execute` preflight step and `task close` the `/spine-harvest` Part A preflight and GitFlow check (fj-003, fj-004), so the preflight descriptions in the docs must match.
2. **Minimum `.spine`: Unreleased notes, no version number.** The five verbs join the README's `Unreleased` notes; README and `AGENTS.md` say the delivery commands need a `.spine` that has `spine.py task start|review|close|ship` and to run `spine.py update` otherwise. The number is set when `/spine-promote` cuts the release.
3. **Guard test caution (not asked):** LEARN-010 (a text-marker detector matches the prose that quotes the marker). The guard must not fire on text that names a verb's effect (e.g. "`task close` moves the file with `git mv`"); check it with a positive control (LEARN-009).

## Objective

Once the five verbs exist (fj-002 `task new`, fj-003 `task start` and `task review`, fj-004 `task close`, fj-005 `task ship`) and the epic commands use them (fj-007 `/spine-epic` plans every task, fj-008 `/spine-execute <epic>`), make the surrounding text agree. Each of those tasks changed its own command and left the README, `AGENTS.md`, the rules and the shared wording to this task.

- **Rule 01** (flow and Definition of Done) names the verb for each mechanical step and keeps the text steps (plan, delivery text, learnings, decisions, commit message) with the model.
- **Rule 02** says who writes what: the Access Rules table, the File semantics `roadmap.md` row, § Epics (no stubs: `/spine-epic` plans every task) and the Template sections that describe `status`, dates, `completed_at` and the move to `completed_tasks/`.
- **README and `AGENTS.md`**: one `**Lifecycle verbs:**` paragraph (five verbs, what each writes, `--dry-run`, the shared exit codes 0 ok / 1 blocked / 2 warn, idempotent re-runs, never pushes) and the minimum-`.spine` sentence of discovery note 2, the same text in both files; the preflight paragraph tells the new story (`/spine-plan` and `/spine-epic` run `preflight`; `task start` replaces it in `/spine-execute`; `task close` is local; `task ship` fetches before the merge); the Epics, Harvest, Slash Commands, Daily Routine and `Unreleased` texts follow. This repository dogfoods its own wiring, so `AGENTS.md` mirrors the README for consumers and the two must not drift.
- **Commands** (`/spine-plan`, `/spine-execute`, `/spine-harvest`, `/spine-epic`): one identical missing-script sentence, and no leftover prose for a step a verb owns.
- **Core skills and templates** that still describe the replaced steps: `skills/executing-plans/SKILL.md` (manual `status: REVIEW`), `skills/writing-plans/SKILL.md` (scans for the next `NNN`), `skills/handoff-protocol/SKILL.md` (manual `status: DONE` and `git mv`), `templates/docs/workflow/ciclo-de-entrega.md` (manual `git mv`).
- **Guard test**: a line detector over the delivery command procedures and the three skills that fails on `git mv`, a manual `status:`/`updated_at`/`completed_at` edit, branch setup (`git checkout`, `git switch`, `git branch <name>`/`-d`, `git pull`) or a merge (`git merge`) written as prose, and stays silent on a line that names a verb, `preflight` or a printed command (LEARN-010), proven by a positive control built from the old command lines verbatim (LEARN-009).

**Planner choices (confirm at the approval gate):**

1. **Canonical missing-script sentence:** `` Script missing (older `.spine`): **stop** and suggest `python3 .spine/scripts/spine.py update`; never do its steps by hand. `` It replaces every per-verb variant (`never hand-write the skeleton or the ID`, fj-003..fj-005 wordings) in the four commands.
2. **Preflight missing → stop.** The `preflight` steps of `/spine-plan` and `/spine-epic` still say "suggest `update` and continue after the user confirms". A `.spine` without `preflight` cannot have `task new` either, so that line also becomes the canonical sentence (no prose fallback, per the DEC). The validator bridge mode of `/spine-plan` (`spine_validate.py` missing) and `/spine-epic` step 6 are not lifecycle verbs and stay as they are.
3. **Stub wording (fj-007 out-of-scope note):** README, `AGENTS.md` and rule 02 stop describing stubs: `/spine-epic` plans every task and a re-run plans the ones `epic status` lists as `Unplanned`. `/spine-plan` step 4 keeps its in-place path, retitled "existing epic task (re-plan in place)", and still accepts a stub left by an older `/spine-epic` (epics before fj-007 were never released, but old stubs cost nothing to accept); `/spine-epic` step 1's re-run sentence and the `epics.py` stub detector stay.
4. **Guard scope:** the four commands plus `executing-plans`, `writing-plans` and `handoff-protocol` (`executing-plans` is the default `execution_skill` and still sets `status: REVIEW` by hand). Rules, README and `AGENTS.md` are checked by their own needle tests, not the guard: rule 02 legitimately tells a human to "set `status: IN_PROGRESS` if work resumed".
5. **Attribution is per line:** a marker line is allowed when the same line names `task new|start|review|close|ship`, `preflight`, or a printed command (`print`). A bullet is one line in these files, so this matches "names a verb's effect" without sentence parsing; `git branch --show-current` (a read) is never a marker.
6. **Validator hint stays:** `spine_validate.py memory` still prints "git mv to completed_tasks/" for a `DONE` task left in `active_tasks/`, and rule 02's open-tasks paragraph keeps describing that output. Changing the validator is code, outside this docs pass.
7. **Portuguese template:** `templates/docs/workflow/ciclo-de-entrega.md` is written in Portuguese; its harvest lines are rewritten in Portuguese to match the file (surgical change, rule 03). Spine's own `docs/workflow/` copy is an older text without the replaced steps and is not touched.
8. **CLI drift check:** the README test also runs `python3 scripts/spine.py task --help` and requires every verb the `**Lifecycle verbs:**` paragraph names to be a real sub-command.

## Inputs

- Decision `docs/memory/ledger/decisions/2026-12-04-lifecycle-scripts-replace-agent-hooks.md` (verbs, failure policy, remote sync, no prose fallback) and epic `docs/memory/epics/fj-E01-lifecycle-scripts.md`
- Final command shapes: `docs/memory/completed_tasks/fj-002-task-new.md`, `fj-007-epic-planning.md`, and fj-003, fj-004, fj-005, fj-008 (in `completed_tasks/` once harvested): their `## Delivery summary` and `## Execution notes` (fj-007's `out-of-scope` note on stub wording)
- `scripts/spine.py` and `scripts/spine_cli/task_*.py` (real flags and reports, read only)
- Docs to change: `rules/01-core-protocol.md`, `rules/02-memory-bank.md`, `README.md` (Memory Bank v2.1, Slash Commands, Operational Workflow, Developer Daily Routine, Version `Unreleased`), `AGENTS.md` (§ 6: Memory Bank notes, Preflight, Harvest outcomes, Slash commands list), `commands/spine-plan.md`, `commands/spine-execute.md`, `commands/spine-harvest.md`, `commands/spine-epic.md`, `skills/executing-plans/SKILL.md`, `skills/writing-plans/SKILL.md`, `skills/handoff-protocol/SKILL.md`, `templates/docs/workflow/ciclo-de-entrega.md`
- Stale-text search: `grep -rnE 'git mv|status: IN_PROGRESS|status: REVIEW|status: DONE|preflight|git merge|git branch -d|stub' rules/ commands/ skills/ templates/ README.md AGENTS.md`
- Test style: `tests/unit/test_epic_command.py` (`_read`, `_step`), `tests/unit/test_preflight.py` (`PREFLIGHT_COMMANDS`), `tests/unit/test_model_tier.py` (README/AGENTS parametrization); learnings `LEARN-009-negative-check-needs-positive-control.md`, `LEARN-010-marker-detector-matches-its-own-prose.md`
- Tests that pin the touched text (keep green, update a pin only where the text changed on purpose): `test_harvest_split.py`, `test_memory_bank_v21.py`, `test_execution_notes.py`, `test_epic_command.py`, `test_task_contract_alignment.py`, `test_roadmap_dates.py` (`test_docs_describe_completion_dates`), `test_memory_open_tasks.py`, `test_memory_budgets.py`, `test_memory_digest.py`, `test_bootstrap_refinement.py`, `test_ask_agent.py`, `test_model_tier.py`, `test_no_graphify.py`, `test_preflight.py`

## Expected Outputs

- New test: `tests/unit/test_lifecycle_docs.py` (guard detector `_mechanical_prose(text) -> list[tuple[int, str]]`, `GUARDED_FILES`, `MISSING_SCRIPT` constant, rule/README/AGENTS needle tests)
- Modified docs: `rules/01-core-protocol.md`, `rules/02-memory-bank.md`, `README.md`, `AGENTS.md`, `commands/spine-plan.md`, `commands/spine-execute.md`, `commands/spine-harvest.md`, `commands/spine-epic.md`, `skills/executing-plans/SKILL.md`, `skills/writing-plans/SKILL.md`, `skills/handoff-protocol/SKILL.md`, `templates/docs/workflow/ciclo-de-entrega.md`
- Modified tests: only pins in the Inputs list whose text changed on purpose (each named in `## Execution notes`)
- No change to `scripts/`, `templates/docs/memory/`, `docs/workflow/` or the ledger history

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] **Rule 01.** The flow names the verb of each mechanical step: Plan → `spine.py task new` (the model writes the plan), Branch → `task start` (`--ff-only` sync, branch, `IN_PROGRESS`), Execute ends with `task review` (Completion Gate, `REVIEW`), Harvest → `task close` (`DONE`, `git mv`, delivery skeleton, Idea Bank, indexes) then the model fills the `[Fill in …]` markers, learnings, decisions and Current state, then `task ship -m` (indexes, gate, commit, merge into `develop`, branch cleanup, never pushes). The Definition of Done names the verb behind the branch, `completed_tasks/` and `INDEX.md` items; "create or switch to `branch`" and "move task to `completed_tasks/` via `git mv`" as model steps are gone; the Sync step still points to the digest.
  - Test: `test_rule_01_flow_names_the_five_verbs_in_order`, `test_rule_01_keeps_text_steps_with_the_model`, `test_rule_01_definition_of_done_names_the_verbs`; `test_core_protocol_sync_step_points_to_digest` stays green.
- [ ] **Rule 02.** The Access Rules rows for `active_tasks/`, `completed_tasks/` and the ledger folders, and the Template rows for `status`, `completed_at` and `epic`/`depends_on`, name the verb that writes each field or move (`task new`, `task start`, `task review`, `task close`, `task ship`); § Template `completed_tasks/` says `task close` moves the file; § Epics has no "stub", says `/spine-epic` plans every task and names the `Unplanned` line; the File semantics `roadmap.md` row names `task new --idea` and `task close`.
  - Test: `test_rule_02_access_rules_name_the_writing_verbs`, `test_rule_02_template_fields_name_their_verbs`, `test_rule_02_epics_section_has_no_stubs`; `test_memory_bank_rule_documents_execution_sections_and_authors`, `test_docs_describe_completion_dates`, `test_docs_list_open_task_warnings` stay green.
- [ ] **README and `AGENTS.md`.** Both carry the same `**Lifecycle verbs:**` paragraph (five verbs, what each writes, `--dry-run`, exit codes 0 ok / 1 blocked / 2 warn, idempotent re-run, never pushes) and the same minimum-`.spine` sentence naming `spine.py task start|review|close|ship` and `spine.py update` with no version number; every verb named is a sub-command of `spine.py task --help`. The preflight paragraph says `/spine-plan` and `/spine-epic` run `preflight`, `task start` replaces it in `/spine-execute`, `task close` makes no network call and `task ship` fetches before the merge (the old "`/spine-plan`, `/spine-execute` and `/spine-harvest` run it as step 0" is gone). README `Unreleased` lists the five verbs, epic planning and epic execution; the Epics, Harvest, Slash Commands and Daily Routine texts and the `AGENTS.md` Harvest outcomes and command list no longer describe stubs or the moved steps as model work.
  - Test: `test_lifecycle_paragraph_is_identical_in_readme_and_agents`, `test_lifecycle_paragraph_names_verbs_exit_codes_and_dry_run`, `test_documented_verbs_exist_in_the_cli`, `test_docs_state_the_minimum_spine_without_a_version`, `test_preflight_paragraph_tells_the_new_story` (parametrized over both files), `test_readme_unreleased_lists_the_five_verbs`, `test_docs_describe_no_epic_stubs`; `test_harvest_split.py` README/AGENTS tests stay green.
- [ ] **Commands share one missing-script sentence.** `/spine-plan`, `/spine-execute`, `/spine-harvest` and `/spine-epic` each contain `MISSING_SCRIPT` at least once; every line that mentions an older `.spine` contains it; no command says "continue after the user confirms" or "continue once the user confirms" for a missing script. `/spine-plan` step 4 re-plans an existing epic task in place (stubs from an older `/spine-epic` included) with the same keys and the `epic status` dependency check.
  - Test: `test_delivery_commands_share_the_missing_script_sentence` (parametrized over the four commands), `test_no_command_continues_without_the_script`; `test_plan_command_refines_an_existing_stub_in_place` and `test_plan_command_warns_when_a_stub_depends_on_unfinished_tasks` stay green.
- [ ] **Skills and templates follow the verbs.** `executing-plans` Step 5 runs `spine.py task review <plan_file_path>` instead of editing `status: REVIEW`/`updated_at`, and harvest is described as `/spine-harvest` (`task close`, `task ship`); `writing-plans` says `/spine-plan` creates the file with `spine.py task new` (ID, branch, dates) instead of scanning for the next `NNN`; `handoff-protocol` rule 4 names `task close`; the harvest step of `templates/docs/workflow/ciclo-de-entrega.md` names `task close` and `task ship` (Portuguese, matching the file).
  - Test: `test_executing_plans_skill_hands_review_to_the_verb`, `test_writing_plans_skill_creates_the_file_with_task_new`, `test_workflow_template_names_close_and_ship`; `test_executing_plans_skill_records_into_task_sections` stays green.
- [ ] **Guard test.** `_mechanical_prose(text)` returns every line with `git mv`, `git checkout`, `git switch`, `git branch <name>` or `-d` (not `--show-current`), `git merge`, `git pull`, or an edit verb (set, update, bump, change, mark, switch) before `` `status: IN_PROGRESS|REVIEW|DONE` ``, `` `updated_at` `` or `` `completed_at` ``, unless the line names `task new|start|review|close|ship`, `preflight` or a printed command. Positive control: the old command lines (harvest merge, `git branch -d` cleanup, `**`git mv`**`, "At beginning: `status: IN_PROGRESS`, bump `updated_at`", "Update frontmatter: `status: DONE`, …", `git checkout -b <branch>`, `git pull --ff-only origin develop`, executing-plans' `status: REVIEW`) are each flagged; negative control: "`task close` moves the file with `git mv`", "`task ship` merges … and deletes it with `git branch -d`", "`task start` sets `status: IN_PROGRESS` and `updated_at`", the printed-instruction line of `preflight`, "Keep `status: IN_PROGRESS`." and "`git branch --show-current` is `develop`" are not. Run on every file of `GUARDED_FILES` (four commands, three skills) it returns no line.
  - Test: `test_guard_flags_each_old_mechanical_line` (parametrized, positive control), `test_guard_ignores_lines_that_name_a_verb_or_a_printed_command` (parametrized), `test_delivery_procedures_hold_no_mechanical_prose` (parametrized over `GUARDED_FILES`, failure message lists file, line number and text).
- [ ] **Suite and memory green.** `pytest tests/` passes; `python3 scripts/spine_validate.py memory` exits 0; `python3 scripts/spine_validate.py task` on this file exits 0.
  - Test: `pytest tests/`, `python3 scripts/spine_validate.py memory`, recorded in `## Execution evidence`.

## Test Strategy

- Positive: each doc names the verbs and the facts its criterion lists; the lifecycle paragraph and the minimum-`.spine` sentence are byte-identical in README and `AGENTS.md`; the four commands carry `MISSING_SCRIPT`; the guard flags every old mechanical line (positive control, LEARN-009).
- Negative: the guard stays silent on lines that name a verb, `preflight` or a printed command and on `git branch --show-current` (negative control, LEARN-010), and on the real guarded files; no command keeps a "continue after the user confirms" fallback; no README/AGENTS/rule 02 text describes epic stubs or the old three-command preflight.
- Regression: every existing doc-pinning test in Inputs stays green (pins edited only where the text changed on purpose, each noted); `test_harvest_stays_within_the_size_ceiling`; `test_preflight.py` `PREFLIGHT_COMMANDS` unchanged by this task; `spine.py task --help` lists every documented verb.
- Fixtures: none beyond the repository files; command and doc tests read the Markdown like `test_epic_command.py`; the CLI check runs `python3 scripts/spine.py task --help` with `subprocess` from the repo root.
- Command: `pytest tests/` (target: all green; baseline is the suite count after fj-008 lands), then `python3 scripts/spine_validate.py memory` and `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-006-lifecycle-docs-pass.md`.
- Manual check after the tests: a read-through of the five-verb story end to end (rule 01 → rule 02 → README → `AGENTS.md` → `/spine-plan` → `/spine-execute` → `/spine-harvest` → `/spine-epic` → `executing-plans`), confirming each verb is described with the same effects, flags and exit codes as `spine.py task <verb> --help` and the sibling deliveries, and re-running the stale-text grep from Inputs (every remaining hit names a verb, `preflight`, a printed command, the validator hint of choice 6, or legacy history). Record both in `## Execution evidence`.

## Implementation Plan

### Task 1: Guard detector with its controls

**Files:**
- Create: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write `test_guard_flags_each_old_mechanical_line` with the old lines copied verbatim from the pre-fj-003 commands and `executing-plans` (Acceptance Criterion 6), and `test_guard_ignores_lines_that_name_a_verb_or_a_printed_command`; run them against an empty `_mechanical_prose` stub and see the positive control fail.
**Step 2:** Implement `_mechanical_prose(text)`: per line, the marker regexes (`\bgit mv\b`, `\bgit (checkout|switch|merge|pull)\b`, `\bgit branch (?!--show-current)\S`, and `(?i)\b(set|sets|update|updates|bump|bumps|change|changes|mark|marks|switch)\b[^.;]*`(status: (IN_PROGRESS|REVIEW|DONE)|updated_at|completed_at)``), exempt when the line matches `\btask (new|start|review|close|ship)\b`, `\bpreflight\b` or `\bprint`. Run both control tests until green.
**Step 3:** Add `GUARDED_FILES` and `test_delivery_procedures_hold_no_mechanical_prose`; run it and list the hits (the work of Tasks 4–5). Do not weaken a regex to silence a real hit.

### Task 2: Rule 01

**Files:**
- Modify: `rules/01-core-protocol.md`
- Test: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write the three rule 01 tests; see them fail.
**Step 2:** Rewrite flow steps 2, 3, 5 and 6 and the three Definition of Done items per Acceptance Criterion 1; keep step 1, step 4 (TDD), § 3 and § 4 untouched. Run the tests and `test_memory_digest.py`, `test_ask_agent.py`.

### Task 3: Rule 02

**Files:**
- Modify: `rules/02-memory-bank.md`
- Test: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write the three rule 02 tests; see them fail.
**Step 2:** Edit the Structure comment for `completed_tasks/`, the File semantics `roadmap.md` row, the Access Rules rows, § Epics (intro, task-fields bullet, derived-status bullet with `Unplanned`), the Template table rows (`task_id`, `status`, `created_at`/`updated_at`, `completed_at`, `epic`, `depends_on`) and § Template `completed_tasks/`. Leave the open-tasks remedy text (choice 6). Run the tests and `test_execution_notes.py`, `test_roadmap_dates.py`, `test_memory_open_tasks.py`, `test_memory_budgets.py`, `test_memory_digest.py`.

### Task 4: Commands

**Files:**
- Modify: `commands/spine-plan.md`, `commands/spine-execute.md`, `commands/spine-harvest.md`, `commands/spine-epic.md`
- Test: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write `test_delivery_commands_share_the_missing_script_sentence` and `test_no_command_continues_without_the_script`; see them fail.
**Step 2:** Replace every missing-script variant and the two preflight-missing lines with `MISSING_SCRIPT` (choices 1–2); retitle `/spine-plan` step 4's stub paragraph per choice 3; remove any leftover mechanical line the guard listed in Task 1 Step 3. Run the four command test files (`test_epic_command.py`, `test_task_contract_alignment.py`, `test_harvest_split.py`, `test_preflight.py`), `test_model_tier.py` and the guard test for the four commands.

### Task 5: Skills and template

**Files:**
- Modify: `skills/executing-plans/SKILL.md`, `skills/writing-plans/SKILL.md`, `skills/handoff-protocol/SKILL.md`, `templates/docs/workflow/ciclo-de-entrega.md`
- Test: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write the three skill/template tests; see them fail.
**Step 2:** Edit per Acceptance Criterion 5 (Portuguese in the workflow template, choice 7). Run the tests, `test_execution_notes.py`, `test_install_seed.py` and the guard test for the three skills (now green for all `GUARDED_FILES`).

### Task 6: README and AGENTS.md

**Files:**
- Modify: `README.md`, `AGENTS.md`
- Test: `tests/unit/test_lifecycle_docs.py`

**Step 1:** Write the seven README/AGENTS tests (paragraph identity, verbs/exit codes/`--dry-run`, CLI drift check via `spine.py task --help`, minimum `.spine` without a version, preflight story, `Unreleased`, no stubs); see them fail.
**Step 2:** Add the `**Lifecycle verbs:**` paragraph and the minimum-`.spine` sentence after **Preflight** in both files (identical text); rewrite the **Preflight**, **Epics**, **Harvest** / **Harvest outcomes** paragraphs, the Memory Bank tree comment, the Slash Commands lists (`/spine-epic` plans every task, `/spine-plan` re-plans one, `/spine-execute` takes a task or an epic, `/spine-harvest` Part A `task close`, Part B `task ship`), the Daily Routine harvest bullets (README) and add the `Unreleased` bullets (five verbs, epic planning, epic execution, minimum `.spine`). Run the tests and every README/AGENTS pin in Inputs (`test_harvest_split.py`, `test_model_tier.py`, `test_no_graphify.py`, `test_memory_digest.py`, `test_bootstrap_refinement.py`, `test_mkdocs_consumer_adoption.py`, `test_install_ps1.py`, `test_install_vendor.py`, `test_memory_migrate.py`).

### Task 7: Verification

**Step 1:** `pytest tests/`, `python3 scripts/spine_validate.py memory`, `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-006-lifecycle-docs-pass.md`, then the manual read-through and the stale-text grep from the Test Strategy.
**Step 2:** Fill `## Execution notes` and `## Execution evidence`, then run `spine.py task review` on this file.

## Execution notes

- 2026-12-05 — deviation — `tests/unit/test_harvest_split.py` pinned the old harvest wording (`script is missing`, `**STOP**`) in two tests; updated both to the canonical `Script missing (older `.spine`)` / `**stop**` sentence (the text changed on purpose, plan choice 1) → no promotion
- 2026-12-05 — decision — README and `AGENTS.md` Preflight paragraphs say "run it first" instead of "run it as step 0", so the needle test can keep forbidding the old three-command sentence; epic mode is named as the one place `/spine-execute` still runs `preflight` (once, before the loop) → no promotion
- 2026-12-05 — environment — `task close` calls `roadmap_dates.sync(apply=True)` (`scripts/spine_cli/task_close.py`), so the README Harvest paragraph now says `task close` runs the equivalent of `roadmap dates --apply` instead of "harvest runs" it → no promotion
- 2026-12-05 — out-of-scope — `commands/spine-update.md` (v2.1 migration: manual `git mv` of DONE tasks) and README "Migration from v2.0" still tell a human to move files by hand; they are legacy-migration text, outside the guard scope (plan choice 4) and the five verbs → suggested task
- 2026-12-05 — out-of-scope — `commands/spine-epic.md` step 1 still says "an epic written with stubs" (kept on purpose, plan choice 3: old stubs are still accepted) → no promotion

## Execution evidence

**Tests executed:**
- `python3 -m pytest tests/` (baseline before the task: 807 passed)
- `python3 scripts/spine_validate.py memory`
- `python3 scripts/spine_validate.py task docs/memory/active_tasks/fj-006-lifecycle-docs-pass.md`
- `python3 -m pytest tests/unit/test_lifecycle_docs.py` (guard controls, rule/README/AGENTS needle tests, CLI drift check via `spine.py task --help`)

**Test results:** 855 passed (48 new tests in `test_lifecycle_docs.py`); `spine_validate.py memory` exit 0 (digest 4,529 / 8,000 chars); the guard returns no line on the four commands and the three skills.

**Manual / external evidence:** Claude (executing agent), 2026-12-05, branch `feature/fj-006-lifecycle-docs-pass`: re-ran the stale-text grep from Test Strategy (`git mv|status: …|git merge|git branch -d|stub|run it as step 0|never hand-write`) over rules, the four commands, the three skills, the workflow template, README and AGENTS.md. Every remaining hit names a verb, `preflight`, a printed command, the validator hint of plan choice 6 (rule 02 open-tasks paragraph), the pre-commit rename note in README, or the kept `/spine-epic` re-run sentence about older stubs. Read-through of rule 01 → rule 02 → README → AGENTS.md → the four commands → `executing-plans` found each verb described with the same effects and exit codes as `spine.py task <verb> --help`. Raw output: the terminal session; nothing stored.

## Delivery summary

Docs pass that closes epic fj-E01: rules 01 and 02, the four delivery commands, three skills, the workflow template, README and `AGENTS.md` now describe `task new`, `start`, `review`, `close` and `ship` the same way, and `test_lifecycle_docs.py` keeps mechanical prose from coming back. Delivery entry: `ledger/deliveries/2026-12-05-fj-006-lifecycle-docs-pass.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 855 passed (807 before, 48 new); `spine_validate.py memory` and `task` exit 0; guard returns no line on the seven guarded files; stale-text grep and read-through done by the executing agent on 2026-12-05 (nothing stored).
- **Notes promoted:** the `spine-update`/README v2.0 migration note → suggested task (manual `git mv` text left as legacy); every other note → no promotion.
- **Learnings and decisions:** none. LEARN-009 and LEARN-010 were applied (controls), not repeated, so no recurrence entry; no decision met the `@grill-me` criteria.
- **Idea Bank:** I39 → Done
