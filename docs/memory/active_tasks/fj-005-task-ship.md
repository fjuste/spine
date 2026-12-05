---
task_id: fj-005
title: spine.py task ship gates, commits and merges the closed task
goal: One call refuses incomplete deliveries, commits, merges the branch into develop and cleans up, and the harvest git part stops describing those steps in prose.
status: PLANNING
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-005-task-ship
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-004]
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at:
related_learnings: []
---

# fj-005-task-ship

> Stub written by `/spine-epic` for epic fj-E01. `/spine-plan` refines it (Implementation Plan, Test Strategy, final criteria) before `/spine-execute` runs it.

## Objective

Add `spine.py task ship <file> -m <message>`, the mechanical half of `/spine-harvest` Part B. It gates on the markers and the validator that `task close` leaves behind, syncs with the remote under the `ff-only` policy, commits (the pre-commit hook runs), merges into `develop`, deletes the merged branch and checks the final state. `/spine-harvest` Part B calls it in place of the commit, merge and cleanup prose.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] It stops with code 1 and names the files while a `[Fill in` marker remains in the delivery entry or the task, or while `spine_validate.py memory` reports an error.
- [ ] It fetches before merging: a `develop` that is only behind is fast-forwarded with `--ff-only`; a feature branch behind `origin/develop` stops with code 1 (merge `develop` into the branch and run the tests again); a diverged `develop` stops with code 1 and prints `git merge origin/develop`.
- [ ] It commits with the given message, never with `--no-verify`; a pre-commit rejection stops with code 1 naming the files, and re-running after the fix commits without repeating earlier steps.
- [ ] It merges the branch into `develop`, deletes it only when merged (`git branch -d`), and ends on `develop` with a clean tree, reporting what is off otherwise.
- [ ] It never pushes, forces or resolves a conflict; the report is short, `--dry-run` changes nothing, and exit codes are 0, 1 and 2.
- [ ] `/spine-harvest` Part B calls `task ship` and drops the commit, merge and cleanup prose; with the script missing it stops and suggests `spine.py update`.
