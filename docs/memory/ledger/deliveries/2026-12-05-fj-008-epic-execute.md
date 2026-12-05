---
id: 2026-12-05-fj-008-epic-execute
date: 2026-12-05
title: /spine-execute runs a whole planned epic, one subagent per task
summary: /spine-execute runs a planned epic unattended, one fresh subagent per task, each harvested and merged into develop; /spine-epic points at it.
why: One command now executes a whole planned epic after a single approval, with no questions mid-run.
tags:
  - area/workflow
  - type/feature
  - stack/python
task: fj-008-epic-execute
---

**Branch:** feature/fj-008-epic-execute

**Description:** Added the `## Epic mode` section to `commands/spine-execute.md` (input detection, preflight once, unplanned and blocked gates, sequential ready loop with one fresh subagent per task, state check between tasks, dependency refresh check, stop-at-first-failure with resume, final report, inline fallback) and pointed `/spine-epic` step 7 at `/spine-execute @<epic file>`. Evidence: 14 new contract tests plus the updated epic gate test; `pytest tests/` 807 passed; task, epic and memory validators exit 0. Follow-up: the manual scratch-epic run was not executed and should be done before relying on epic mode; fj-006 (docs pass) is now unblocked.
