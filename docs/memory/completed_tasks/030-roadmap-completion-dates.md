---
task_id: 030
title: Roadmap completion dates
goal: Every Done idea and Achieved goal in roadmap.md carries an ISO completion date, filled by Spine commands and listed in a derived Completed milestones table, with a validator rule and a backfill for existing roadmaps
status: DONE
tags:
  - area/memory
  - area/workflow
  - type/feature
branch: feature/roadmap-completion-dates
base: develop
execution_skill: test-driven-development
roadmap_idea:
created_at: 2026-12-01
updated_at: 2026-12-01
completed_at: 2026-12-01
related_learnings: []
---

# 030-roadmap-completion-dates

## Discovery notes

- 2026-12-01 — Source: `docs/documentation/evolucao/second-brain.md` (pilot prompt, written from a consumer project). Discovery done by reading the repo; `@grill-me` skipped because the pilot already settled the contradictions below.
- **Findings in Spine** (checked 2026-12-01):
  - Idea Bank header is `ID | Idea | Goal | ICE | Confidence | Status` (template and Spine's own roadmap). The prompt's `I | C | E` columns are the consumer's. The new column goes after `Status`, the last column, so `brief.idea_goals` (reads `id` and `goal` by header name) is unaffected.
  - Goals have `- **Status:** Active | Achieved | Paused`, sometimes with a suffix (`Active (partially delivered…)`). Match on the leading word.
  - Harvest step 4d sets Idea Bank `Status` and appends a Review Log row; nothing writes a date on the row. `completed_at` in task frontmatter is set at harvest step 5 (14 completed tasks, 8 with `roadmap_idea`).
  - `spine_validate.py memory` only errors when `docs/memory/` is missing; everything else warns (rule 02 § Memory budgets, AGENTS.md). A rule that **fails** is a deliberate change of that contract.
  - `spine_validate.py` imports from `spine_cli/` (e.g. `spine_cli.memory`), so a new `spine_cli/roadmap_dates.py` can serve both the validator and the CLI.
- **Pilot decisions (2026-12-01):**
  - Prompt item 6 (epic board column) is dropped: the board is a consumer-project improvisation, not a Spine pattern (no trace in templates, commands or rules).
  - The prompt's `decision-log.md` wording is the old format (the consumer has not updated Spine). Record the decision as a `ledger/decisions/` entry at harvest.
  - The date to record is the DONE date, i.e. the `completed_at` of the last task; that alone satisfies the requirement.
- **Design (proposed, confirm at the gate):**
  - **English names.** AGENTS.md requires generated file content in English, so: column `Completed on`, goal field `- **Completed on:** YYYY-MM-DD`, section `## Completed milestones` with columns `Completed on | Type | ID | Title | Tasks`. The prompt's Portuguese labels stay only in the source prompt.
  - **One deterministic entry point.** `python3 .spine/scripts/spine.py roadmap dates [--apply]` (dry run by default, same pattern as `memory migrate`): fills `Completed on` for Done ideas that lack it when the source is unambiguous, regenerates `## Completed milestones` from the Idea Bank and Goals, and lists ambiguous cases for a human. Harvest (step 4d) and `/spine-roadmap --review` call it with `--apply` instead of editing the table by hand, so the section is derived, never typed. The prompt's `--backfill-dates` is this command run on a legacy roadmap; no extra flags beyond `--apply`.
  - **Date sources for an idea:** max `completed_at` over linked tasks in `completed_tasks/` (by exact `roadmap_idea`). A Done idea with a linked task still open, no linked task, or a Review Log harvest date that disagrees → listed as ambiguous, never guessed. A Goal marked `Achieved` without a date: the single Review Log row of that goal that mentions `Achieved`; none or several → ambiguous. Goals are never given a date by the script when promoted (the review writes it, from the review date), only backfilled.
  - **Transition mode.** A roadmap is *migrated* once it has the `## Completed milestones` heading. Before that, missing dates are one `WARNING` pointing at `roadmap dates --apply`; after, they are `ERROR`s. Legacy roadmaps keep validating.
  - **Validator rule** lives in `validate_memory`: ERROR for Done idea / Achieved goal without a date or with a non-ISO date (migrated roadmaps only); WARNING when an idea's date differs from the max `completed_at` of its linked tasks, and when `Completed milestones` no longer matches what the Idea Bank and Goals derive.
- Out of scope: the epic board, ICE/Confidence/Impact changes, new Idea Bank rows (this work has no row yet; suggest `/spine-roadmap --add-ideas`), changing pre-commit `staged` checks.
- Scope check (plan step 6): 7 acceptance criteria, one execution skill, one domain (memory/workflow). Within the limits. If it grows, AC 5 (backfill listing) is the natural split.

## Objective

Make completion visible in `roadmap.md` without cross-reading sections. Idea Bank rows with `Status = Done` and Goals with `Status = Achieved` carry an ISO `Completed on` date. A derived `## Completed milestones` table at the top lists them newest first. `/spine-harvest` and `/spine-roadmap --review` fill the dates through one script. `spine_validate.py memory` fails on a missing or malformed date once a roadmap is migrated, and `spine.py roadmap dates` migrates legacy roadmaps and reports the ambiguous ones.

## Inputs

- `templates/docs/memory/ledger/roadmap.md`, `docs/memory/ledger/roadmap.md` (Spine's own, used as the dogfood backfill)
- `commands/spine-harvest.md` (step 4d), `commands/spine-roadmap.md` (`--review`)
- `rules/02-memory-bank.md`, `templates/docs/governance/ice-scoring-guide.md` (and its `docs/governance/` copy), `README.md`, `AGENTS.md`
- `scripts/spine.py`, `scripts/spine_cli/` (`brief.py` table helpers), `scripts/spine_validate.py` (`validate_memory`)
- `tests/unit/test_spine_validate.py`, `tests/unit/test_memory_budgets.py` (fixtures to mirror)

## Expected Outputs

- `scripts/spine_cli/roadmap_dates.py`: parse Idea Bank and Goals, derive dates, render milestones, find ambiguities
- `spine.py roadmap dates [--apply]` subcommand
- Template roadmap with the `Completed on` column, the goal field and the `## Completed milestones` section
- `validate_memory` roadmap-dates rule with transition mode
- Harvest step 4d and `/spine-roadmap --review` call the script; rule 02, ICE guide, README and AGENTS.md describe the field, the section, the command and the new failing rule
- `tests/unit/test_roadmap_dates.py`
- Decision entry at harvest (why a new column, why date = last task, why the validator now fails)

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] When every task linked to an idea is in `completed_tasks/` and the idea is `Done` with no date, `roadmap dates --apply` sets `Completed on` to the largest `completed_at` and adds the idea to `## Completed milestones`.
  - Test: `tests/unit/test_roadmap_dates.py::test_last_task_sets_idea_date_and_milestone_row`
- [ ] An idea still `In Progress` (one task done, another open) gets no date and no milestone row.
  - Test: `test_intermediate_task_leaves_idea_without_date`
- [ ] A goal promoted to `Achieved` carries `- **Completed on:** YYYY-MM-DD`; the review command text requires it, and `roadmap dates` lists `Achieved` goals without a date as ambiguous or fills them from a single Review Log row.
  - Test: `test_achieved_goal_without_date_is_backfilled_from_single_review_row`, `test_review_command_requires_goal_completion_date` (text contract on `commands/spine-roadmap.md` and `commands/spine-harvest.md`)
- [ ] `spine_validate.py memory` exits 1 for a migrated roadmap with a `Done` idea or `Achieved` goal lacking a date or with a non-ISO date, passes after the backfill, and only warns when the idea date differs from the tasks' largest `completed_at`.
  - Test: `test_validator_fails_on_done_idea_without_date`, `test_validator_fails_on_non_iso_date`, `test_validator_passes_after_backfill`, `test_validator_warns_when_idea_date_differs_from_tasks`
- [ ] Run on a sample legacy roadmap, `roadmap dates` (dry run) reports what it would fill and lists the ambiguous items (no linked task, open linked task, conflicting Review Log date, several `Achieved` rows); `--apply` fills only the unambiguous ones.
  - Test: `test_backfill_fills_unambiguous_and_lists_ambiguous`, `test_dry_run_writes_nothing`
- [ ] `## Completed milestones` is sorted newest first (ties by ID) and equals the set of `Done` ideas and `Achieved` goals; re-running the command changes nothing.
  - Test: `test_milestones_sorted_descending_and_match_idea_bank`, `test_apply_is_idempotent`
- [ ] A legacy roadmap with no new column, field or section validates with exit 0 and one warning naming `roadmap dates --apply`; the shipped template has the column, the field and the section.
  - Test: `test_legacy_roadmap_still_validates_with_warning`, `test_template_roadmap_has_completion_columns`

## Test Strategy

- New `tests/unit/test_roadmap_dates.py` builds roadmaps and task files in `tmp_path` (same style as `test_memory_budgets.py`) and calls the module functions and `spine_validate.validate_memory` directly; the CLI subcommand gets one subprocess-free test through `main([...])` like `test_spine_cli.py`.
- Run: `pytest -v tests/unit/test_roadmap_dates.py`, then the full `pytest tests/` (rule 02 and AGENTS.md text edits must not break `test_memory_bank_v21.py` or `test_task_contract_alignment.py`).
- Evidence for the delivery: before/after excerpt of Spine's own `roadmap.md` (Idea Bank + `Completed milestones`) from `spine.py roadmap dates --apply`, plus the validator output on it.
- LEARN-007 does not apply (no merge of consumer files); the roadmap edit is a rewrite of Spine-owned tables only, so keep the apply step to the Idea Bank `Completed on` cells, the goal field and the milestones section.

## Implementation Plan

### Task 1: Parser and derivation
**Files:** `scripts/spine_cli/roadmap_dates.py`, `tests/unit/test_roadmap_dates.py`
**Step 1:** Failing tests for AC 1, 2 and 6 (derive date from `completed_tasks/`, ordering, idempotence).
**Step 2:** Implement `parse_idea_bank`, `linked_completion_dates`, `render_milestones`, `apply_dates` as pure functions over text.

### Task 2: Backfill and ambiguities
**Files:** `scripts/spine_cli/roadmap_dates.py`, `scripts/spine.py`
**Step 1:** Failing tests for AC 3 (goals) and AC 5 (ambiguity listing, dry run).
**Step 2:** Review Log lookup, ambiguity report, `roadmap dates [--apply]` subcommand.

### Task 3: Validator
**Files:** `scripts/spine_validate.py`
**Step 1:** Failing tests for AC 4 and the legacy case in AC 7.
**Step 2:** Add the roadmap-dates check to `validate_memory` with the migrated/legacy switch.

### Task 4: Template, commands and docs
**Files:** `templates/docs/memory/ledger/roadmap.md`, `commands/spine-harvest.md`, `commands/spine-roadmap.md`, `rules/02-memory-bank.md`, ICE guide (template + `docs/governance/`), `README.md`, `AGENTS.md`
**Step 1:** Failing text-contract and template tests (AC 3 command text, AC 7 template).
**Step 2:** Edit template and commands (harvest 4d runs `roadmap dates --apply`; review fills goal date and warns on undated Done ideas); update the sentence "only a missing `docs/memory/` is an error" in rule 02 and AGENTS.md.

### Task 5: Dogfood and evidence
**Step 1:** Run `spine.py roadmap dates` on Spine's own `roadmap.md`, resolve the ambiguous items with the pilot, apply, run `spine_validate.py memory`.
**Step 2:** Fill `## Execution evidence` with the before/after excerpt and test results.

## Execution notes

- 2026-12-01 — deviation — The plan put the script call in harvest step 4d. At 4d the task is still in `active_tasks/` (`git mv` and `completed_at` happen at step 5), so the script cannot see the last task. Added harvest step 5.1, after the move; 4d only sets the Status. Does not contradict the acceptance criteria. → no promotion
- 2026-12-01 — decision — `Completed on` for I1 (Done, no linked task; shipped inside task 018 per the Review Log) set by hand to 2026-11-12 after the pilot chose it from the script's ambiguous list. → no promotion
- 2026-12-01 — decision — The prompt's `--backfill-dates` is the single subcommand `spine.py roadmap dates [--apply]`: it fills, rebuilds the milestones table and lists ambiguities in one deterministic pass, so harvest and review need no hand edits. → DEC 2026-12-01-roadmap-completion-dates
- 2026-12-01 — rework — My first `_milestone_rows` test helper dropped a data row (the separator line starts with `|-`, not `| `); fixed the helper, the module was correct. → no promotion
- 2026-12-01 — out-of-scope — `Completed milestones` Title repeats the full Idea text, so Spine's own long ideas make very wide rows. A short-title column or a cap would be a separate change. → Known Opportunities
- 2026-12-01 — out-of-scope — Pre-existing validator warning: 7 legacy tasks (008–014) without `status:`; left as is. → no promotion

## Execution evidence

**Tests executed:** `python3 -m pytest -q tests/unit/test_roadmap_dates.py`; `python3 -m pytest -q tests`; `python3 scripts/spine_validate.py memory`; `python3 scripts/spine.py roadmap dates` then `--apply` on Spine's own `roadmap.md`.
**Test results:** `test_roadmap_dates.py` 26 passed (written red first per task: import error, then 8 failures, then 7, then 4); full suite 447 passed. `spine_validate.py memory` on Spine: `roadmap.md: OK (completion dates valid)`, exit 0, one pre-existing warning (7 legacy tasks without `status:`).
**Manual / external evidence:** dogfood backfill run 2026-12-01 on the `feature/roadmap-completion-dates` branch (uncommitted diff of `docs/memory/ledger/roadmap.md`). Before: 8 `Done` ideas without dates, validator warning "8 Done/Achieved item(s) have no valid Completed on date". Dry run filled 7 (I3, I4, I8, I15, I25, I34, I35) and listed I1 as ambiguous; I1 set to 2026-11-12 by the pilot's choice. After, Idea Bank rows end with the new column and the section is derived:

```
before: | I3  | Generated `docs/memory/digest.md` … | G1 | 432 (8×9×6) | 9 | Done |
after:  | I3  | Generated `docs/memory/digest.md` … | G1 | 432 (8×9×6) | 9 | Done | 2026-11-12 |

## Completed milestones
| Completed on | Type | ID | Title | Tasks |
| 2026-11-17 | Idea | I8  | git `pre-commit` memory validation (agent-neutral) | 026 |
| 2026-11-16 | Idea | I15 | Pilot brief: … | … |
| 2026-11-12 | Idea | I3  | Generated `docs/memory/digest.md` … | 018 |
```

Not run: the `Completed on` goal field has no `Achieved` goal in Spine's roadmap yet, so goal promotion was exercised only by tests.

## Delivery summary

Delivered 2026-12-01 on `feature/roadmap-completion-dates`. Tests: `tests/unit/test_roadmap_dates.py` 26 passed, full suite 447 passed; Spine's own roadmap migrated and `spine_validate.py memory` reports completion dates valid (see Execution evidence). Note routing: harvest-order deviation, I1 decision and the test-helper rework → no promotion; `roadmap dates` decision → DEC 2026-12-01-roadmap-completion-dates; wide milestone titles → Known Opportunities; legacy-status warning → no promotion. No learning entry: nothing recurred or was an incident. No UI/E2E; Graphify and MkDocs not in use. Roadmap idea: none linked (`roadmap_idea` empty), so step 4d and 5.1 did not run.
