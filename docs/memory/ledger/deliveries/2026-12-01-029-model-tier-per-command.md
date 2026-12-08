---
id: 2026-12-01-029-model-tier-per-command
date: 2026-12-01
title: Model tier per command
summary: Commands declare model-tier; Claude Code skills get model opus/sonnet, OpenCode gets spine-deep/spine-standard agents, Cursor a manual reminder.
why: Plan on a stronger model and execute on a cheaper one without per-IDE command files.
tags:
  - area/workflow
  - area/config
  - type/feature
task: 029-model-tier-per-command
---

**Branch:** feature/model-tier-per-command

**Description:** All 8 commands carry `model-tier`, `agent: spine-*`, `subagent: false` and a Cursor reminder. `workflow_skills.py` writes `model:` into generated `SKILL.md`; the template defines the two agents and `merge-opencode.py` adds missing ones idempotently. README and AGENTS.md document tiers per IDE. Tests: `python3 -m pytest tests -q`, 457 passed. Pending: manual IDE check (Claude Code `/spine-plan` on Opus from a Sonnet session; OpenCode `agent: spine-deep` with and without `model`), not run in the execution session.
