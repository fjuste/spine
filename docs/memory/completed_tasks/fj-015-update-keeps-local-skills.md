---
task_id: fj-015
title: Update removes only catalog skills
goal: An install or update never deletes a project-local skill under .agents/skills; it removes only Spine catalog skills that left the selection, and a dry run lists them.
status: DONE
tags:
  - area/infra
  - type/fix
  - stack/python
branch: feature/fj-015-update-keeps-local-skills
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-08
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings: []
---

# fj-015-update-keeps-local-skills

## Discovery notes

Found while updating a vendored consumer project to the fj-E02 release: `update` deleted a project-local skill (`.agents/skills/<name>/`, committed in the consumer, not in the Spine catalog) because `install_skills(update_mode=True)` removes every hub entry that is not selected and not a `/spine-*` workflow bundle. The dry run printed nothing about it: the removal loop is skipped when `log.dry_run` is set. The pilot asked that update only ever delete catalog skills.

## Objective

`install_skills` in update mode removes an entry from `.agents/skills/` only when its name is a skill of the Spine catalog (`<content>/skills/<name>/`) and it is not in the selection. Project-local skills, and anything else the consumer put there, stay untouched in every layout (vendor, symlink) and for every entry point (`update`, `install --update`, plain re-run, `install --force`, `vendor --update`). Because `.claude/skills` and `.cursor/skills` are copies of (or links to) the hub, the local skill survives there too. A dry run prints one `[DRY-RUN] Would remove skill (not in selection): <name>` line per catalog skill it would remove.

Known trade-off: a skill later deleted from the Spine catalog is no longer recognized as a catalog skill, so update leaves it in place; `--remove-skill=<name>` removes it.

## Inputs

- `scripts/spine_cli/wiring.py` — `install_skills` (update-mode removal loop)
- `scripts/spine_cli/skills.py` — `available_skills`
- `tests/unit/test_spine_cli.py` — skill selection tests from fj-013
- `commands/spine-update.md`, README § skills (update behaviour wording)

## Expected Outputs

- `install_skills` removes only selected-out catalog skills and reports removals in dry runs
- New tests in `tests/unit/test_spine_cli.py`
- Docs sentence in `commands/spine-update.md` and README saying update never removes project-local skills

## Acceptance Criteria (verifiable, TDD-ready)

- [x] A symlink update keeps a project-local skill directory (with its files) under `.agents/skills/`.
  - Test: `test_update_keeps_project_local_skill[update]` and `[install-update]`
- [x] A vendor update keeps a project-local skill in `.agents/skills/`, `.claude/skills/` and `.cursor/skills/`.
  - Test: `test_vendor_update_keeps_project_local_skill`
- [x] An explicit narrower selection (`install --update --core`) still removes catalog skills that left the selection, and still keeps the local skill.
  - Test: `test_core_trim_removes_catalog_skill_and_keeps_local_skill`
- [x] A dry-run update prints `Would remove skill` for each catalog skill it would remove, writes nothing, and never names the local skill.
  - Test: `test_dry_run_update_lists_catalog_skill_removals`
- [x] A vendor update never overwrites a project-local skill that already exists in `.claude/skills/` or `.cursor/skills/` (their content may differ from `.agents/skills/`), and still seeds a local skill that exists only in `.agents/skills/`.
  - Test: `test_vendor_update_keeps_local_skill_copies_in_ide_trees`
- [x] `commands/spine-update.md` and README state that update never removes project-local skills.
  - Test: `test_docs_state_update_keeps_local_skills`

## Test Strategy

- Positive: local skill survives every update path; catalog trim still works.
- Negative: dry run writes nothing.
- Regression: full suite (fj-013 skill selection tests).
- Command: `python3 -m pytest tests -q`

## Implementation Plan

### Task 1: Removal limited to catalog skills

**Files:**
- Modify: `scripts/spine_cli/wiring.py` (`install_skills`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write the failing tests for AC 1-4.

**Step 2:** In `install_skills`, compute `catalog = set(available_skills(content))` and remove an entry only when `name in catalog and name not in selected`; run the loop in dry runs too, printing `[DRY-RUN] Would remove skill (not in selection): <name>` instead of deleting.

**Step 3:** Run the suite until green.

### Task 2: Docs

**Files:**
- Modify: `commands/spine-update.md`, `README.md`
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Failing doc test for AC 5, then one sentence in each file.

## Execution notes

- 2026-12-08 — deviation — Scope extended with the pilot's request ("do not touch what belongs to consumer projects"): a scratch update of the consumer showed `.cursor/skills/<local>/SKILL.md` (newer content than `.agents/skills/`) overwritten, because vendor mode copies the whole hub over `.claude/skills` and `.cursor/skills`. Added AC 5: mirror only Spine-owned entries (catalog skills and `/spine-*` bundles); a local entry is copied only when missing. Does not contradict the plan; it completes the goal. → no promotion
- 2026-12-08 — out-of-scope — In vendor mode a catalog skill trimmed from `.agents/skills/` (explicit `--core`) stays in `.claude/skills/` and `.cursor/skills/`: the IDE-tree copy never removed entries before this task either. Where: `mirror_skill_hub` in `scripts/spine_cli/wiring.py`. Worth a follow-up so a trim reaches every tree. → progress.md follow-up

## Execution evidence

**Tests executed:**

- `python3 -m pytest tests -q`

**Test results:**

- 957 passed (950 before): 7 new tests in `tests/unit/test_spine_cli.py` (local skill kept on symlink update, install --update, vendor update, `--core` trim, dry-run removal list, IDE-tree copies, docs), each failing first.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-015-update-keeps-local-skills
  - Command: `git clone -b develop <consumer>` into the session scratchpad, then `python3 scripts/spine.py update --project-root=<clone> --no-pull --no-mkdocs-prompt`
  - Summary: exit 0; no `removed skill` line; the consumer's project-local skill is unchanged in `.agents/`, `.claude/` and `.cursor/` (its `.cursor` copy differs from `.agents` and kept its content); catalog skills refreshed in `.cursor/skills/`.
  - Raw output: session scratchpad (not kept)

## Delivery summary

Update removes only Spine catalog skills that left the selection and lists them in dry runs; vendor mode refreshes only Spine-owned entries in `.claude/skills/` and `.cursor/skills/`, so project-local skills are never deleted or overwritten. Delivery entry: `ledger/deliveries/2026-12-08-fj-015-update-keeps-local-skills.md`.

- **Evidence (from `## Execution evidence`):** `python3 -m pytest tests -q` 957 passed (7 new); scratch update of a consumer clone left its local skill unchanged in all three trees.
- **Notes promoted:** deviation (IDE-tree copies, AC 5) → no promotion; out-of-scope (trimmed catalog skill stays in IDE trees) → follow-up in progress.md Current state.
- **Learnings and decisions:** none.
- **Idea Bank:** no roadmap_idea
