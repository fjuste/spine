---
task_id: fj-006
title: Rules, commands and docs describe the four lifecycle verbs consistently
goal: The three delivery commands, the rules, the README and AGENTS.md describe the four verbs the same way, and a guard test keeps the mechanical prose from coming back.
status: PLANNING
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
updated_at: 2026-12-04
completed_at:
related_learnings: []
---

# fj-006-lifecycle-docs-pass

> Stub written by `/spine-epic` for epic fj-E01. `/spine-plan` refines it (Implementation Plan, Test Strategy, final criteria) before `/spine-execute` runs it.

## Objective

Once the four verbs exist, make the surrounding text agree: rule 01 (flow and Definition of Done), rule 02 where it names who writes what, the README (commands, version notes), `AGENTS.md` (script list and the minimum `.spine` version), and the three command procedures. Add a guard test so mechanical steps (`git mv`, status and date edits, branch setup, merge) cannot return to those procedures as prose.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] Rule 01's flow and Definition of Done name the verbs for the mechanical steps and keep the text steps (plan, delivery text, learnings, decisions) with the model.
- [ ] README and `AGENTS.md` list `task new`, `task start`, `task close` and `task ship`, the shared exit codes and `--dry-run`, and state that the commands need an up-to-date `.spine` (stop and `spine.py update` otherwise).
- [ ] `/spine-plan`, `/spine-execute` and `/spine-harvest` use the same sentence for the missing-script case and share no leftover prose for steps a verb now owns.
- [ ] A guard test fails when a delivery command procedure describes `git mv`, a manual `status:` or `updated_at` edit, branch setup or the merge into `develop` in prose, and passes on the final tree.
- [ ] `pytest tests/` and `spine_validate.py memory` pass.
