---
task_id: fj-009
title: OpenCode reads the Spine rules from the local .spine clone
goal: opencode.json loads the three Spine rules from .spine/rules/ instead of GitHub URLs, and an update migrates existing consumers without listing a rule twice.
status: DONE
tags:
  - area/infra
  - type/bug
  - stack/python
branch: feature/fj-009-opencode-local-rules
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-07
updated_at: 2026-12-07
completed_at: 2026-12-07
related_learnings: []
---

# fj-009-opencode-local-rules

## Discovery notes

Pilot request on 2026-12-07 after the `AGENTS.md` discussion (`docs/documentation/evolucao/novas-ideias.md`, local): read the rules from the local Spine, not from GitHub. No `@grill-me` (small, scope clear).

- Path: `.spine/rules/0X-*.md`, the same style as the `ask` agent prompt `{file:.spine/agents/ask.md}`. `.spine` exists in every install mode (symlink, `--copy`, vendor); `.agents/rules` does not hold real files in symlink mode.
- Why: OpenCode fetched the rules from `master` while commands and scripts come from the local clone, so an older `.spine` got rules naming scripts it lacks (e.g. `task start`).
- Explicit list of the three files, no glob: the core rule set stays exactly three.

## Objective

`templates/opencode.json` lists `.spine/rules/01-core-protocol.md`, `.spine/rules/02-memory-bank.md` and `.spine/rules/03-code-quality.md`. `merge-opencode.py` (run by `install`/`update`) removes Spine's own GitHub rule URLs (`https://raw.githubusercontent.com/fjuste/spine/<ref>/rules/<file>.md`, any ref) from an existing project before adding the local paths, so a consumer ends with each rule once and keeps every other instruction. README and `AGENTS.md` describe local instructions; URL version pinning goes away (the version is the `.spine` clone).

## Inputs

- `templates/opencode.json`, `scripts/merge-opencode.py`
- Tests: `tests/unit/test_opencode_template.py`, `tests/unit/test_model_tier.py` (runs the merge script)
- Docs: `README.md` (OpenCode setup § lines ~134–192, ~426), `AGENTS.md` § OpenCode configuration (consumer)

## Expected Outputs

- Modified: `templates/opencode.json`, `scripts/merge-opencode.py`, `README.md`, `AGENTS.md`, `tests/unit/test_opencode_template.py`
- New tests in `tests/unit/test_opencode_template.py` for the merge migration

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] **Template reads local rules.** `instructions` is exactly the three `.spine/rules/` paths, in order 01, 02, 03; no `http` entry.
  - Test: `test_opencode_template_reads_rules_from_local_spine`
- [ ] **Merge migrates an existing project.** A project `opencode.json` holding the three Spine GitHub URLs (any ref, e.g. `refs/heads/master` or `refs/tags/v1.0.0`) plus its own instruction ends with its own instruction and the three local paths, each once; an unrelated URL is kept; a second merge changes nothing.
  - Test: `test_merge_replaces_spine_rule_urls_with_local_paths`, `test_merge_keeps_foreign_instructions`, `test_merge_is_idempotent`
- [ ] **Docs describe local rules.** README and `AGENTS.md` no longer show `raw.githubusercontent.com` rule URLs or URL version pinning; they name `.spine/rules/` and say `update` migrates old URL entries.
  - Test: `test_docs_describe_local_rule_instructions` (parametrized over both files)

## Test Strategy

- Positive: template paths; migration from master and tag URLs.
- Negative: foreign instructions (local files and other URLs) survive; no duplicate after two merges.
- Regression: `pytest tests/` green; `test_model_tier.py` merge tests stay green.
- Command: `pytest tests/`, then `python3 scripts/spine_validate.py memory`.

## Execution notes

- 2026-12-07 — decision — The migration matches only Spine's own rule URLs (`https://raw.githubusercontent.com/fjuste/spine/<any ref>/rules/0[1-3]-*.md`); any other instruction, including other GitHub URLs, is kept. A fork that changed the owner in its URLs keeps them and gets the local paths added (rules loaded twice until removed by hand). → no promotion
- 2026-12-07 — out-of-scope — The Spine repository's own root `opencode.json` (local dev config, gitignored) still has the URLs; the next `spine.py install --core --project-root=.` or `update` migrates it. → no promotion

## Execution evidence

**Tests executed:**
- `python3 -m pytest tests/unit/test_opencode_template.py` (7 new tests failed first, then passed)
- `python3 -m pytest tests/`

**Test results:** 862 passed (855 before, 7 new).

**Manual / external evidence:** Claude (executing agent), 2026-12-07, branch `feature/fj-009-opencode-local-rules`: ran `python3 scripts/merge-opencode.py templates/opencode.json <scratch>/opencode.json` on a config with `AGENTS.md`, the three `refs/heads/master` rule URLs and an `ask` agent. Result: `['AGENTS.md', '.spine/rules/01-core-protocol.md', '.spine/rules/02-memory-bank.md', '.spine/rules/03-code-quality.md']`, agents `ask`, `spine-deep`, `spine-standard`. Raw output: terminal session; scratch file in the session scratchpad.

## Delivery summary

OpenCode now reads the Spine rules from the local `.spine/rules/`, so rules always match the installed clone; `update`/`install` migrate the old GitHub rule URLs without duplicating a rule. Delivery entry: `ledger/deliveries/2026-12-07-fj-009-opencode-local-rules.md`.

- **Evidence (from `## Execution evidence`):** `pytest tests/` 862 passed (7 new); merge CLI run on a scratch legacy config gave the three local paths after the project's own `AGENTS.md` entry.
- **Notes promoted:** both notes → no promotion.
- **Learnings and decisions:** none.
- **Idea Bank:** no roadmap_idea
