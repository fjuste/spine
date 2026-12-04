---
task_id: 032
title: Harvest docs closure and git closure
goal: /spine-harvest is organised in two parts, docs closure then git closure, drops its redundant steps, and ends on a clean develop ready for the next cycle
status: DONE
tags:
  - area/workflow
  - type/feature
branch: feature/harvest-docs-git-split
base: develop
execution_skill: test-driven-development
roadmap_idea: I16
created_at: 2026-12-01
updated_at: 2026-12-04
completed_at: 2026-12-04
related_learnings: []
---

# 032-harvest-docs-git-split

## Discovery notes

`@grill-me` ran (2026-12-01). Source: roadmap I16 and proposal A.1 (local, `docs/documentation/evolucao/spine-framework-improvement-proposal.md`: split into `/spine-harvest-docs` and `/spine-harvest-git`).

- **Split shape (pilot decision):** one command, two parts. `/spine-harvest` keeps its name, so rule 01, the brief, `next_command`, the skill generator and about a dozen tests stay valid. The two-command split of A.1 is rejected.
- **Part B keeps its behaviour (pilot decision, corrected twice):** harvest still makes the local commit, merges the feature branch into `develop`, deletes the local branch and ends on `develop` ready for a new cycle. It never pushes (it does not today). A first draft handed git to `/spine-commit` and was rejected; so was a variant where harvest commits only the memory closure. `/spine-commit` does not change.
- **What I16 changes in Part B:** the behaviour stays, the text becomes explicit. Preconditions (Part A done, tests green, memory validator exit 0, branch `feature/*`), the order (commit, merge, delete branch), the final state (on `develop`, clean tree) and the rules from rule 01 (Conventional Commits, no `--no-verify`, fix and re-commit when the pre-commit hook rejects, no force push). Today step 6 says only "commit, merge, remove the local branch" and does not state the final state.
- **Known divergence, not fixed here:** `/spine-commit` asks before any merge; harvest merges without asking. The pilot chose to keep harvest as is.
- **Pinned anchors (existing tests):** `**Execution record`, `**Memory Bank Update:**`, `**4c.`, `**4c.1 Ledger index and memory budgets`, `**4d.`, `7. **Summary:**`, "step 5", the strings `delivery log`, `learnings.md`, `git mv`, `memory-tags-policy`. The restructure keeps step numbers and these anchors; it adds Part headings and does not renumber.
- **Redundancy found by reading `commands/spine-harvest.md`:**
  1. Step 5 "Record learning: root cause + prevention + regression test" repeats 3.7 and 4b.
  2. 4b "Mirror one-line pointer in task Delivery summary body" repeats step 5's delivery summary, which already lists where each note went.
  3. The MkDocs build command and its three fallbacks appear in 3.6 and again in 4e; 4e points to 3.6.
  4. "Suggest `/spine-roadmap --review`" appears in 4d and in step 7; keep it in step 7.
  5. Step 5 "Include the move in the final commit before merge to `develop`" overlaps step 6; keep it in step 6 only.
  6. Step 2's GitFlow check restates what `/spine-execute` and the preflight already enforce; keep one short line.

## Objective

Restructure `commands/spine-harvest.md` into **Part A — Docs closure** (steps 0 to 5.1: preflight, verification, execution record, memory bank, roadmap, task closure) and **Part B — Git closure** (step 6: commit, merge into `develop`, delete the local branch, end on a clean `develop`), with explicit preconditions and final state. Remove the redundancies listed above. Update README and AGENTS.md wording. No behaviour change.

## Inputs

- `commands/spine-harvest.md`; `rules/01-core-protocol.md` § Guard rails and § Commits.
- Tests pinning harvest text: `test_execution_notes.py`, `test_memory_budgets.py`, `test_memory_open_tasks.py`, `test_ledger_entries.py`, `test_memory_bank_v21.py`, `test_task_contract_alignment.py`, `test_mkdocs_consumer_adoption.py`, `test_graphify_consumer_adoption.py`, `test_preflight.py`, `test_model_tier.py`.
- README (daily routine and flow diagram), AGENTS.md command list.

## Expected Outputs

- `commands/spine-harvest.md`: Part A / Part B headings, step numbers and pinned anchors kept, redundancies removed, at least 10% fewer characters (from 14,854 to 13,300 or less).
- `tests/unit/test_harvest_split.py`.
- README and AGENTS.md: harvest closes docs, then commits, merges into `develop` and returns to it.
- Roadmap: I16 `In Progress` at plan time, `Done` at harvest.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `spine-harvest.md` has a "Part A" and a "Part B" heading in that order, Part B holding step 6 and Part A everything before it; steps are not renumbered and every anchor in the pinned list above is still present.
  - Test: parse the file for the two headings and the anchors; existing tests keep passing untouched.
- [ ] Part B states its preconditions (Part A done: `status: DONE`, file in `completed_tasks/`; tests green; `spine_validate.py memory` exit 0; branch matches `feature/<descriptive-name>`) and stops when one fails.
  - Test: slice Part B, assert each precondition and the stop instruction.
- [ ] Part B lists the order commit, merge into `develop`, delete the local branch (`git branch -d`), and forbids push, force push and `--no-verify`, with the fix-and-recommit rule for a pre-commit rejection.
  - Test: assert the three commands appear in that order and the prohibitions are present.
- [ ] Part B ends by verifying the final state: current branch is `develop` and the working tree is clean; step 7 reports it, and a failure is reported instead of hidden.
  - Test: assert `git branch --show-current`, `git status --short` and the "ready for the next cycle" wording in Part B, and the final-state report in step 7.
- [ ] The six redundancies are gone: no "root cause + prevention + regression test" line; no "Mirror one-line pointer" line; the `mkdocs build` command appears once in the file; "/spine-roadmap --review" appears once; no "final commit" wording in step 5; harvest is 13,300 characters or fewer.
  - Test: string and count assertions plus the size ceiling.
- [ ] README and AGENTS.md describe harvest as closing docs, then committing, merging into `develop` and returning to it; neither says harvest stops before git.
  - Test: AGENTS.md harvest line and README daily routine mention the merge into `develop`.
- [ ] `pytest tests/` passes and `spine_validate.py task` accepts this file; any existing test that pinned removed text is updated and listed in the execution notes.

## Test Strategy

- New: `tests/unit/test_harvest_split.py` (text assertions over `commands/` and docs, same style as `test_execution_notes.py`; write it first and watch it fail).
- Run: `pytest -v tests/unit/test_harvest_split.py`, then `pytest tests/`.
- Manual: read the resulting harvest top to bottom once; run `/spine-harvest` on the next delivery and confirm it ends on a clean `develop`.
- No UI/E2E, no Playwright.

## Implementation Plan

### Task 1: Failing tests (criteria 1–6)
**Files:** `tests/unit/test_harvest_split.py`
**Step 1:** Write the assertions for the Parts, Part B content, final state, redundancy removals, size ceiling and docs wording. Run: all fail.

### Task 2: Restructure and trim harvest (criteria 1–5)
**Files:** `commands/spine-harvest.md`
**Step 1:** Add the Part headings without moving steps.
**Step 2:** Rewrite step 6 as Part B with preconditions, order, prohibitions and final-state check; add the final-state line to step 7.
**Step 3:** Remove the redundancies; point 4e to 3.6; keep the roadmap-review suggestion only in step 7. Run the pinned-anchor tests.

### Task 3: Docs (criterion 6–7)
**Files:** `README.md`, `AGENTS.md`
**Step 1:** README daily routine and AGENTS.md line.
**Step 2:** Full suite; update tests that pinned removed text and record each one in `## Execution notes`.

## Execution notes

- 2026-12-03 — environment — The plan was committed outside this session (`9ef2d3b`), which also added roadmap idea I38; execution started from that commit with a clean tree. → no promotion
- 2026-12-03 — rework — The first order-of-parts test used `text.index("6. **")`, which matches `3.6. **MkDocs`; it now anchors on `"\n6. **Git Consolidation"`. → no promotion
- 2026-12-03 — rework — Trimming harvest text to the 13,300-character ceiling removed two phrases other tests pin (`roadmap dates --apply` and `no date` in step 5.1); `test_roadmap_dates.py` caught both and the phrases were restored in a shorter form. The ceiling was met at 13,292. → no promotion
- 2026-12-03 — decision — Step numbers and every pinned anchor were kept, so no existing test needed editing; only the new `test_harvest_split.py` was added. → no promotion
- 2026-12-03 — out-of-scope — The divergence stays: `/spine-commit` asks before any merge, harvest merges without asking (pilot chose to keep harvest as is). → no promotion

## Execution evidence

**Tests executed:** `pytest -v tests/unit/test_harvest_split.py`; `pytest tests/`; `python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/032-harvest-docs-git-split.md`
**Test results:** 12 new tests pass (Parts and anchors, Part B preconditions, order, prohibitions, pre-commit rule, final state, redundancies, size ceiling, AGENTS.md and README wording); full suite 482 passed. `commands/spine-harvest.md` went from 14,854 to 13,292 characters.
**Manual / external evidence:** 2026-12-03, branch `feature/harvest-docs-git-split`: read the final `commands/spine-harvest.md` top to bottom (Part A steps 0 to 5.1, Part B step 6, step 7). The real run (`/spine-harvest` ending on a clean `develop`) happens when this task is harvested.

## Delivery summary

Harvested 2026-12-04. Evidence: 12 new tests plus the full suite (482 passed), harvest 14,854 to 13,292 characters; manual read of the final file. All five execution notes were routed as `no promotion` (environment, two rework slips caught by tests, a kept decision, and the known `/spine-commit` divergence the pilot accepted). No Graphify or MkDocs in this repo. Delivery entry: `ledger/deliveries/2026-12-04-032-harvest-docs-git-split.md`. I16 set to Done.
