---
id: 2026-12-07-fj-009-opencode-local-rules
date: 2026-12-07
title: OpenCode reads the Spine rules from the local .spine clone
summary: OpenCode loads the three Spine rules from .spine/rules/ instead of GitHub URLs; update migrates old URL entries without loading a rule twice.
why: Rules now match the installed Spine, so an older clone never gets rules naming scripts it lacks.
tags:
  - area/infra
  - type/bug
  - stack/python
task: fj-009-opencode-local-rules
---

**Branch:** feature/fj-009-opencode-local-rules

**Description:** `templates/opencode.json` lists `.spine/rules/0X-*.md` (same style as the `ask` prompt `{file:.spine/agents/ask.md}`); `scripts/merge-opencode.py` drops Spine's own `raw.githubusercontent.com/fjuste/spine/<ref>/rules/` URLs before adding the local paths and keeps every other instruction; README and `AGENTS.md` describe local rules and drop URL version pinning. Evidence: 7 new tests in `test_opencode_template.py` (template paths, migration from master and tag URLs, foreign instructions kept, idempotent, docs), `pytest tests/` 862 passed; a scratch run of the merge CLI migrated a legacy config. Follow-up: this repo's own gitignored `opencode.json` migrates on the next `install`/`update`.
