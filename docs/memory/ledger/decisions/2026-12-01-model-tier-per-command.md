---
id: 2026-12-01-model-tier-per-command
date: 2026-12-01
title: Commands declare an IDE-neutral model-tier; each IDE maps it to its own model
summary: model-tier deep|standard in commands; Claude Code maps to opus/sonnet, OpenCode to spine-* agents without a model, Cursor is manual.
tags:
  - area/workflow
  - area/config
task: 029-model-tier-per-command
superseded_by:
---

**Context:** The pilot wanted a stronger model for planning and a cheaper one for execution, from one `commands/*.md` file shared by Claude Code, OpenCode and Cursor. A plain `model:` key breaks OpenCode, which needs a provider-specific ID.

**Decision:** Each command sets `model-tier: deep|standard`. The skill generator maps it to `model: opus|sonnet` for Claude Code. OpenCode commands run on the `spine-deep` / `spine-standard` agents (`subagent: false`), defined without a `model` in the template and added to existing configs by `merge-opencode.py` without overwriting consumer entries. Cursor gets a manual reminder.

**Why:** Public Spine cannot ship provider IDs; an agent indirection lets each consumer set its own model while the default inherits the session model.

**Alternatives considered:** A plain `model:` in the command (invalid ID on OpenCode). A Spine config file to override the Claude aliases (nobody asked).

**Consequences:** On Claude Code the model applies only to the turn where the command is typed, so multi-turn planning needs `/model opus`. The Claude aliases are fixed in Spine code.
