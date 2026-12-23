---
id: 2026-12-23-fj-017-legacy-opsscale-rule-urls
date: 2026-12-23
title: Drop legacy OpsScaleAI rule URLs on update
summary: update and install now drop the old OpsScaleAI/spine GitHub rule URLs from a consumer opencode.json.
why: Older consumer projects stop loading the Spine rules twice.
tags:
  - area/install
  - type/fix
task: fj-017-legacy-opsscale-rule-urls
---

**Branch:** feature/fj-017-legacy-opsscale-rule-urls

**Description:** `LEGACY_RULE_URL` in `scripts/merge-opencode.py` matches both repo owners and rules `01`-`06`; instructions from other repositories are kept. The new test failed before the fix; `pytest tests/` 961 passed. No manual or external run recorded.
