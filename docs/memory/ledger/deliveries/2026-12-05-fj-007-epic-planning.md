---
id: 2026-12-05-fj-007-epic-planning
date: 2026-12-05
title: /spine-epic plans every task of the epic and a re-run plans the unplanned ones
summary: /spine-epic plans every task (discovery in the main session, plans in fresh subagents) behind one gate; epic status lists Unplanned tasks for the re-run.
why: One planning session leaves the whole epic ready to execute, instead of one /spine-plan per stub before anything can run.
tags:
  - area/workflow
  - type/feature
  - stack/python
task: fj-007-epic-planning
---

**Branch:** feature/fj-007-epic-planning

**Description:** `spine.py epic status <id>` now prints `Unplanned (n): <ids>` (`-` when none). A task counts as unplanned while it holds the `> Stub written by` note, has no `## Test Strategy`, or still carries the `task new` placeholder lines; `DONE` tasks are never listed. `/spine-epic` creates each task with `task new` and plans it in dependency order, one task finished before the next: discovery (`@grill-me`) stays in the main session and writes `## Discovery notes`, then a fresh subagent writes the plan from the epic and earlier task files on disk and returns a report of at most 10 lines; a failed scope check goes back to the pilot at the decomposition step, and a host without subagents runs the same steps inline. The only gate is the final one on the planned epic, which lists tasks, waves and the ready list and points `progress.md` at `/spine-execute`. `/spine-epic <epic_id>` (or an `I<n>` whose epic exists) re-runs only the unplanned tasks, and `/spine-plan` states that it plans a single task. Evidence: `pytest tests/` 677 passed (tests written first), task, epic and memory validators OK, `epic status fj-E01` lists exactly fj-003 to fj-006. Raw results are in the task's `## Execution evidence`. Deviations: the unplanned rule also checks the template placeholders (LEARN-010), and planning moved from inline to fresh subagents after the pilot's review. Follow-ups: the manual `/spine-epic fj-E01` run was not done (a live session with the pilot); fj-008 must point the epic's next step at `/spine-execute <epic>`; fj-006 decides whether to drop the stub wording.
