---
epic_id: fj-E01
title: Lifecycle scripts take the mechanical steps out of plan, execute and harvest
goal: The mechanical steps of /spine-plan, /spine-execute and /spine-harvest run as four idempotent scripts the commands call, and the model only writes the text.
roadmap_idea: I39
tags:
  - area/workflow
  - type/feature
  - stack/python
created_at: 2026-12-04
updated_at: 2026-12-04
---

# fj-E01-lifecycle-scripts

## Goal

Implement `DEC 2026-12-04-lifecycle-scripts-replace-agent-hooks`: four coarse scripts, one per lifecycle moment, replace the mechanical prose of the three delivery commands.

- `task new`: task file from the template, ID, branch, dates, Idea Bank linkage.
- `task start`: branch setup with `ff-only` remote sync, `IN_PROGRESS`, execution sections.
- `task close`: Completion Gate, `DONE`, `git mv`, delivery skeleton with `[Fill in]` markers, Idea Bank row, indexes, validation.
- `task ship`: marker and validator gate, commit, local merge into `develop`, branch cleanup.

The model keeps what only it can do: the plan, the delivery text, learnings, decisions and the commit message. `spine_validate.py` judges the result.

## Acceptance Criteria

- [ ] A full cycle (plan, execute, harvest) on a scratch project runs through `task new`, `task start`, `task close` and `task ship`, and no step of those commands still describes `git mv`, status or date edits, branch setup, the Idea Bank row or the merge in prose.
- [ ] Every verb is idempotent and resumable: re-running after an interruption continues and never duplicates a file, a log line or a commit.
- [ ] Every verb prints a short report, accepts `--dry-run` and uses the `preflight` exit codes (0 ok, 1 blocked, 2 warn).
- [ ] No verb ever pushes, forces, bypasses a hook, deletes an unmerged branch or resolves a conflict; remote sync is `--ff-only` and stops on divergence.
- [ ] `task ship` refuses while a `[Fill in` marker or a `spine_validate.py memory` error remains.
- [ ] A command whose script is missing stops and suggests `spine.py update`; the three commands, the rules, the README and `AGENTS.md` describe the four verbs consistently.
- [ ] `/spine-epic` leaves every task of the epic fully planned (discovery per task included) behind one final approval gate, and a re-run plans only the unplanned ones.
- [ ] `/spine-execute <epic>` runs the ready tasks in dependency order, one fresh subagent each, harvesting and merging every task into `develop` without questions mid-run; a stop leaves the task `IN_PROGRESS` and a re-run resumes.
- [ ] `pytest tests/` passes with tests written first for each verb.

## Decomposition rationale

The split is vertical: each task delivers one verb together with the command text that stops describing it in prose, so every harvested task removes steps from the model at once and the verb is exercised by the next cycle.

- The first task also carries the shared pieces every verb reuses (a frontmatter field writer that preserves the rest of the file, the report format, the exit codes, the idempotency checks, `--dry-run`), because a foundation task alone would deliver nothing the pilot can see.
- `task start` and `task close` need only that foundation, so they can run in parallel.
- `task ship` needs `task close`: it validates the skeleton and the markers that `close` writes.
- Epic planning and epic execution were added after the first `/spine-epic` run showed that stubs force one `/spine-plan` per task. Planning is the interactive half and execution the unattended half, so they are two tasks. Epic planning (`/spine-epic` runs the `/spine-plan` procedure per task, `@grill-me` included, behind one final gate; a re-run plans the unplanned tasks) needs only `task new`, so it follows the first task and can plan the remaining tasks of this epic. Epic execution (`/spine-execute <epic>`: sequential waves, one fresh subagent per task, a refresh check against the dependencies' deliveries) needs `task start`, `task close` and `task ship`, because the loop calls them per task.
- The last task is the consistency pass over rules, README, `AGENTS.md` and the commands, once all verbs and the epic orchestration exist.

## Out of scope

- `/spine-commit` and `/spine-promote` (a `commit-context` helper and PR-based promotion are separate ideas).
- Agent hooks and the `spine.py hook` runtime (dropped by the decision).
- A prose fallback for an older `.spine`.
- Parallel execution, worktrees and the independent verifier (I32); the sequential epic loop is in scope.
- Cleaning consumer projects.
