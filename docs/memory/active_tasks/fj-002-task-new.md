---
task_id: fj-002
title: spine.py task new creates the task file and links the idea
goal: One call creates a valid PLANNING task file (ID, branch, dates, roadmap link) and /spine-plan stops hand-writing that skeleton.
status: PLANNING
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-002-task-new
base: develop
execution_skill: executing-plans
roadmap_idea: I39
epic: fj-E01
depends_on: []
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at:
related_learnings: []
---

# fj-002-task-new

> Stub written by `/spine-epic` for epic fj-E01. `/spine-plan` refines it (Implementation Plan, Test Strategy, final criteria) before `/spine-execute` runs it.

## Objective

Add `spine.py task new` and the shared lifecycle pieces every later verb reuses: a frontmatter field writer that preserves the rest of the file (comments, order, body), the short report format, the `preflight` exit codes, idempotency checks and `--dry-run`. `/spine-plan` calls the verb instead of describing the task skeleton, the branch name, the dates and the Idea Bank linkage in prose.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `task new` writes `active_tasks/<id>-<slug>.md` from the template with the ID from `task next-id`, `branch: feature/<id>-<slug>`, today's dates and `status: PLANNING`, and the file passes `spine_validate.py task`.
- [ ] With an idea ID it sets `roadmap_idea`, sets the Idea Bank row to `In Progress`, updates roadmap `last_updated` and appends the Review Log line; with an epic it sets `epic` and `depends_on`.
- [ ] Re-running with the same slug creates no second file and no duplicate log line, and exits 0 reporting that the task exists.
- [ ] The report has at most 10 lines, `--dry-run` writes nothing, and exit codes are 0 ok, 1 blocked, 2 warn.
- [ ] The frontmatter field writer changes one field and leaves every other line, comment and the body byte-identical.
- [ ] `/spine-plan` calls `task new` for the skeleton and drops that prose; with the script missing it stops and suggests `spine.py update`.
