---
task_id: fj-003
title: spine.py task start prepares the branch and opens execution
goal: One call syncs develop with the remote, prepares the task branch and switches the task to IN_PROGRESS, and /spine-execute stops describing those steps in prose.
status: PLANNING
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-003-task-start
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

# fj-003-task-start

> Stub written by `/spine-epic` for epic fj-E01. `/spine-plan` refines it (Implementation Plan, Test Strategy, final criteria) before `/spine-execute` runs it.

## Objective

Add `spine.py task start <file>`: remote sync with `ff-only`, branch creation or switch, `status: IN_PROGRESS` with `updated_at`, and the empty `## Execution notes` and `## Execution evidence` sections when missing. `/spine-execute` calls it in place of its branch-setup and status steps.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] Preconditions are checked before any change: the task file is valid, `branch` and `base` follow GitFlow, and a dirty tree stops with code 1 and the reason.
- [ ] It fetches and runs `git pull --ff-only origin develop`; a `develop` that diverged from `origin/develop` stops with code 1 and prints `git merge origin/develop`, creating no merge commit.
- [ ] A new branch is created from the updated `develop`; an existing branch is switched to and receives `origin/develop`, and a conflict stops with code 1 without resolving it.
- [ ] It sets `status: IN_PROGRESS` and `updated_at` and adds the two execution sections when they are missing; re-running changes nothing and exits 0.
- [ ] It never pushes, forces or deletes a branch; the report is short, `--dry-run` changes nothing, and exit codes are 0, 1 and 2.
- [ ] `/spine-execute` calls `task start` and drops the branch-setup and status prose; with the script missing it stops and suggests `spine.py update`.
