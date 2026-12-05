---
task_id: fj-004
title: spine.py task close closes the task and writes the delivery skeleton
goal: One call applies the Completion Gate, marks the task DONE, moves it and writes the delivery skeleton and the Idea Bank update, and the harvest docs part stops describing those steps in prose.
status: PLANNING
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-004-task-close
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: [fj-002]
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at:
related_learnings: []
---

# fj-004-task-close

> Stub written by `/spine-epic` for epic fj-E01. `/spine-plan` refines it (Implementation Plan, Test Strategy, final criteria) before `/spine-execute` runs it.

## Objective

Add `spine.py task close <file>`, the mechanical half of `/spine-harvest` Part A: the Completion Gate, `status: DONE` with `completed_at` and `updated_at`, `git mv` to `completed_tasks/`, a delivery entry skeleton with `[Fill in …]` markers, the Idea Bank row and Review Log line, `roadmap dates --apply`, `memory index` and `spine_validate.py memory`. The model then fills the markers, writes learnings and decisions, and routes the execution notes. The harvest procedure calls the verb in place of those steps.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The Completion Gate stops with code 1 and names what is missing unless the task is `REVIEW` with at least one dated execution note (or `No deviations from plan.`) and an execution evidence block that has `Tests executed` and `Test results`.
- [ ] It sets `status: DONE`, `completed_at` and `updated_at`, then moves the file with `git mv`; running it again on the moved file changes nothing and exits 0.
- [ ] It writes `ledger/deliveries/<date>-<task>.md` with `id`, `date`, `title`, `task`, `tags` and `**Branch:**` copied from the task, and `[Fill in …]` markers for `summary`, `why` and the description; an existing entry is never overwritten.
- [ ] With `roadmap_idea` set it updates the Idea Bank row to `Done` or leaves `In Progress` according to the other open linked tasks, updates `last_updated` and appends one Review Log line, then runs `roadmap dates --apply`; it never edits ICE, Confidence, Impact or Goals.
- [ ] It runs `memory index` and `spine_validate.py memory`, and writes no learning or decision entry.
- [ ] The report is short, `--dry-run` changes nothing, and `/spine-harvest` Part A calls `task close` and drops the prose for those steps; with the script missing it stops and suggests `spine.py update`.
