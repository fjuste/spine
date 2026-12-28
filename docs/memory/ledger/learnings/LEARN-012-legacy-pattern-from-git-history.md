---
id: LEARN-012
date: 2026-12-23
title: A legacy-cleanup pattern built from the current values misses older ones
summary: update kept OpsScaleAI rule URLs because the pattern knew only today's repo owner and rule files; list legacy values from git history.
tags:
  - area/install
  - type/incident
task: fj-017-legacy-opsscale-rule-urls
---

**Symptoms:** After `update`, a consumer `opencode.json` kept the `OpsScaleAI/spine` GitHub rule URLs beside the local `.spine/rules/` paths.

**Root cause:** `LEGACY_RULE_URL` matched only `fjuste/spine` and rules `01`-`03`; earlier templates shipped another owner and rules `01`-`06`.

**Detect early:** A migration pattern whose values all come from the current tree.

**Prevention:** Build legacy matchers from the history of the file that shipped the values (`git log -p templates/opencode.json`) and test each variant.

**Regression test:** `tests/unit/test_opencode_template.py::test_merge_drops_opsscale_rule_urls`

**Recurrences:**
