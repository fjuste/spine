---
task_id: fj-017
title: Drop legacy OpsScaleAI rule URLs on update
goal: update removes the OpsScaleAI/spine GitHub rule URLs from a consumer opencode.json so rules are not loaded twice
status: DONE
tags:
  - area/install
  - type/fix
branch: feature/fj-017-legacy-opsscale-rule-urls
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-23
updated_at: 2026-12-23
completed_at: 2026-12-23
related_learnings: [LEARN-012]
---

# fj-017-legacy-opsscale-rule-urls

## Objective

`update` / `install` drop every Spine rule URL a consumer `opencode.json` still loads from GitHub, including the `OpsScaleAI/spine` ones, so no rule loads twice and no obsolete rule stays loaded.

## Inputs

- `scripts/merge-opencode.py` (`LEGACY_RULE_URL`)
- Historical URLs in `templates/opencode.json`: `OpsScaleAI/spine` with `01`-`06` rule files

## Expected Outputs

- Updated `LEGACY_RULE_URL` and its tests

## Acceptance Criteria (verifiable, TDD-ready)

- [x] OpsScaleAI rule URLs (`01`-`06`) are replaced by the local `.spine/rules/` paths
  - Test: `test_merge_drops_opsscale_rule_urls`
- [x] Instructions from other repositories are kept
  - Test: `test_merge_keeps_foreign_instructions`

## Test Strategy

- Positive: OpsScaleAI URLs dropped; fjuste URLs still dropped
- Negative: foreign URLs kept
- Command: `pytest tests/`

## Execution notes

- 2026-12-23 — incident — `update` on a consumer project left the `OpsScaleAI/spine` rule URLs beside the local paths; `LEGACY_RULE_URL` only matched `fjuste/spine` and rules `01`-`03`. → LEARN-012

## Execution evidence

**Tests executed:**

- `pytest tests/unit/test_opencode_template.py` (new test failed before the fix)
- `pytest tests/`

**Test results:**

- 961 passed in 15.62s

## Delivery summary

`update` / `install` now replace the `OpsScaleAI/spine` GitHub rule URLs (rules `01`-`06`), not only the `fjuste/spine` ones, with the local `.spine/rules/` paths. Delivery entry: `ledger/deliveries/2026-12-23-fj-017-legacy-opsscale-rule-urls.md`.

- **Evidence (from `## Execution evidence`):** the new test failed before the fix; `pytest tests/` 961 passed, re-run at harvest. No manual or external run recorded.
- **Notes promoted:** the incident went to LEARN-012.
- **Learnings and decisions:** LEARN-012; no decision.
- **Idea Bank:** no roadmap_idea
