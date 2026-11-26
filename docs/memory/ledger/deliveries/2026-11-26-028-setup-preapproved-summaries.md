---
id: 2026-11-26-028-setup-preapproved-summaries
date: 2026-11-26
title: SETUP summaries are pre-approved
summary: Rule 02 pre-approves the summary frontmatter a digest SETUP block lists, read-only tasks included; the SETUP block cites the rule.
why: Agents skipped SETUP and summaries never got written; now the first session of any kind writes them.
tags:
  - area/memory
  - type/bug
task: 028-setup-preapproved-summaries
---

**Branch:** feature/setup-preapproved-summaries

**Description:** Rule 02 § Access Rules adds the SETUP `summary:` exception to the `global/` approval requirement; Core step 3, § Narrative summaries and § Memory budgets say SETUP runs first even on read-only tasks, changes only `summary:` and is reported in the reply. `spine.py memory digest` ends the SETUP block with a line citing rule 02 and these limits. AGENTS.md and README describe it. Tests: `pytest tests/` → 421 passed (5 new in `tests/unit/test_memory_digest.py`, red first). Manual: a pilot session in a consumer project wrote the 5 listed summaries before answering a read-only request and listed them in its reply (2026-11-25; raw transcript stays local in that project). Follow-up: `opencode.json` merge rewrites non-ASCII characters as `\u` escapes on every vendor update.
