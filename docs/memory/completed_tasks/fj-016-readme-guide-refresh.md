---
task_id: fj-016
title: README explains how Spine works and how to install and update a consumer
goal: "README reads as a guide for the current Spine: how it works, every command, pilot language, consumer install and update"
status: DONE
tags:
  - area/docs
  - type/docs
branch: feature/fj-016-readme-guide-refresh
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-08
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings:
  - LEARN-011
---

# fj-016-readme-guide-refresh

## Discovery notes

- The pilot asked for a README aligned with the current Spine: explain how it works, list the commands, the pilot language, how to install and how to update a consumer project.
- The current README is accurate but reads as a reference dump: setup details first, no overview of how the parts fit, `/spine-promote` missing from the command list, CLI verbs scattered across paragraphs.
- The README is public: no client, employer or private project names.

## Objective

Reorganize `README.md` into a guide: what Spine is, how it works (rules, memory bank, commands and scripts, the delivery cycle), a quick start for a consumer project, the pilot language and identity settings, a command reference (slash commands and the `spine.py` / `spine_validate.py` CLI), install layouts and updating a consumer project, then the reference sections (memory bank, pre-commit check, model tiers, skills, OpenCode, MkDocs, migration, maintaining Spine, version history).

## Inputs

- `README.md`, `AGENTS.md`, `rules/01-03`, `commands/*.md`
- `python3 scripts/spine.py --help` and `python3 scripts/spine_validate.py --help`
- Existing README assertions in `tests/unit/`

## Expected Outputs

- `README.md` restructured (English)
- `tests/unit/test_readme_guide.py`

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The README opens with the guide sections in order: How Spine works, Quick start, Pilot language and identity, Commands, Updating a consumer project
  - Test: `test_readme_guide_sections_come_in_order`
- [ ] Every slash command in `commands/` has a row in the README command table
  - Test: `test_readme_lists_every_slash_command`
- [ ] Every `spine.py` subcommand, `spine.py task` verb and `spine_validate.py` subcommand appears in the CLI reference
  - Test: `test_readme_cli_reference_covers_every_subcommand`
- [ ] Existing README contracts still hold (lifecycle and minimum `.spine` paragraphs identical to AGENTS.md, pre-commit section, pilot language command, vendor and removed-layout notes)
  - Test: full `pytest tests/`

## Test Strategy

- Positive: the three new tests above read README.md and derive commands from `commands/` and the CLI help.
- Negative: removing a command row or a subcommand from the README fails the matching test.
- Regression: `pytest tests/` (existing README assertions in 20 test modules).
- Command: `pytest -q tests/unit/test_readme_guide.py && pytest -q tests/`

## Implementation Plan

### Task 1: Guard tests

**Files:**
- Create: `tests/unit/test_readme_guide.py`

**Step 1:** Write the three tests; run them and see the section-order and `/spine-promote` checks fail.

### Task 2: README rewrite

**Files:**
- Modify: `README.md`

**Step 1:** Write the overview and quick start; move setup detail under install layouts and updating.

**Step 2:** Add the slash command table and the CLI reference tables.

**Step 3:** Keep the lifecycle and minimum `.spine` paragraphs verbatim; run `pytest tests/` until green.

## Execution notes

- 2026-12-08 — incident — Comparing test counts, `git checkout` of a commit older than 1b85e7e restored the then-tracked `.spine` symlink; switching back to `develop` deleted it, and the local self-install `.spine` was gone. Fix: recreated the symlink to the clone. Root cause: a tracked-then-untracked path is removed when leaving the old commit; use `git worktree add` for historical checks. → LEARN-011
- 2026-12-08 — decision — Two existing tests pinned old README headings (`## Developer Daily Routine`, `## OpenCode Agents`); updated them to `### Daily routine` and `### OpenCode agents`, keeping what they assert (harvest line names `develop`, project-only agents). → no promotion
- 2026-12-08 — out-of-scope — A teammate on a fresh clone of a vendor project cannot add the pre-commit hook from the vendored `.spine`: `install --with-pre-commit` stops with "--spine-dir points at the project's vendored .spine". README documents the manual hook line; a vendored `install --with-pre-commit` (or a `spine.py hook install`) is a candidate idea. → suggested task

## Execution evidence

**Tests executed:**

- `python3 -m pytest -q tests/unit/test_readme_guide.py` (before the rewrite)
- `python3 -m pytest -q tests`

**Test results:**

- New guard tests: 3 failed before the README rewrite (section order, `/spine-promote` row, CLI reference), 3 passed after.
- Full suite: 960 passed.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-016-readme-guide-refresh
  - Command: Quick start steps 3-4 in a scratch git repo (`git init -b develop`, `spine.py install --no-mkdocs-prompt`, the README `git add` line), then a fresh clone running the vendored `install --with-pre-commit`
  - Summary: install created every path in the README `git add` line and the add succeeded; the vendored install refused, which the README now documents
  - Raw output: session scratchpad, not kept

## Delivery summary

The README is now a guide to the current Spine (how it works, quick start, pilot language, commands, updating a consumer) with three guard tests. Delivery entry: `ledger/deliveries/2026-12-08-fj-016-readme-guide-refresh.md`.

- **Evidence (from `## Execution evidence`):** `pytest -q tests` 960 passed; new guard tests failed before the rewrite and passed after; quick start steps run in a scratch git repo (agent, 2026-12-08, raw output not kept).
- **Notes promoted:** incident (`.spine` symlink removed) → LEARN-011; decision (two test headings) → no promotion; out-of-scope (vendored pre-commit install) → suggested task.
- **Learnings and decisions:** LEARN-011; no decision entries.
- **Idea Bank:** no roadmap_idea
