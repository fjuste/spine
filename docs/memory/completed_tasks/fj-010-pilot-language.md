---
task_id: fj-010
title: Pilot language from git config
goal: The agent talks to the pilot in the language set by git config spine.language, while memory files, generated content and script output stay English
status: DONE
tags:
  - area/memory
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-010-pilot-language
base: develop
execution_skill: executing-plans
roadmap_idea: I45
epic:
depends_on: []
created_at: 2026-12-07
updated_at: 2026-12-07
completed_at: 2026-12-07
related_learnings: []
---

# fj-010-pilot-language

## Discovery notes

`@grill-me` skipped: the Idea Bank row fixes the mechanism (git config key, digest line, rule 01) and the scope (chat only). Open points are surfaced as assumptions at the approval gate:

- Digest line sits before `## Current state` and cites rule 01 with its limits, because an instruction in command output loses to a conflicting loaded rule (LEARN-008): the rule must carry the instruction, the digest only the value.
- Unset key: no line, so behaviour stays as today. Invalid value (not a language tag): a one-line warning naming the fix; the agent does not switch.
- Global and local levels come from `git config --get` natively (local overrides global); no new file, no install prompt.
- `spine.py brief` stays as is: it is the human view and its labels stay English.

## Objective

Let a pilot who prefers another language talk to the agent in it, without changing what Spine writes. The pilot sets `git config --global spine.language pt-BR` once (or a local value per repo, which wins). `spine.py memory digest` reads the key, the same way `spine.prefix` is read in `scripts/spine_cli/task_ids.py`, and prints `Pilot language: <tag>` near the top. Rule 01 tells the agent: when the digest shows a pilot language, write chat replies, questions, approval gates and summaries to the pilot in it; memory files, task files, ledger entries, code, comments, commit messages, generated content and script labels stay English. The bootstrap "English for all generated content" rule is untouched.

## Inputs

- `docs/memory/ledger/roadmap.md` row I45 and its 2026-12-07 Review Log line
- `scripts/spine_cli/task_ids.py` (`_git_config`, `PREFIX_CONFIG_KEY` pattern)
- `scripts/spine_cli/memory.py` (`build_digest`)
- `rules/01-core-protocol.md` § 1 step 1, `rules/02-memory-bank.md` § Tiered SYNC Core
- `README.md` (Memory digest paragraph, Task IDs paragraph), `AGENTS.md` (Memory digest paragraph)
- `docs/memory/ledger/learnings/LEARN-008-*.md`
- `tests/unit/test_memory_digest.py`, `tests/unit/test_task_ids.py` (`isolated_git_config` fixture)

## Expected Outputs

- `scripts/spine_cli/task_ids.py`: the private `_git_config` becomes public `git_config` (two call sites) so the digest reuses it
- `scripts/spine_cli/memory.py`: `LANGUAGE_CONFIG_KEY = "spine.language"`, a `pilot_language_line(root)` helper and the line in `build_digest`
- `rules/01-core-protocol.md`: pilot-language instruction in § 1 step 1 (with the `git config --get spine.language` fallback when the digest fails)
- `rules/02-memory-bank.md`: Core SYNC digest description names the line
- `README.md`, `AGENTS.md`: setup line (`git config --global spine.language pt-BR`) and digest description
- `tests/unit/test_pilot_language.py`: new tests

## Acceptance Criteria (verifiable, TDD-ready)

- [x] With `spine.language` set, the digest prints `Pilot language: <tag>` before `## Current state`, followed by the rule 01 reference and what stays English; a repo-local value overrides the global one.
  - Test: `test_digest_prints_pilot_language_before_current_state`, `test_local_language_overrides_global` (tmp git repo; `GIT_CONFIG_GLOBAL` pointed at a tmp file, `GIT_CONFIG_NOSYSTEM=1`)
- [x] With the key unset, or outside a git work tree, the digest has no `Pilot language` line and does not fail.
  - Test: `test_digest_without_language_has_no_line`, `test_digest_outside_git_has_no_line`
- [x] A value that is not a language tag (`^[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*$`, e.g. `Portuguese please`) prints one warning line naming `git config spine.language <tag>`, and no `Pilot language: <tag>` line.
  - Test: `test_invalid_language_prints_fix_hint`
- [x] Rule 01 § 1 tells the agent to talk to the pilot in the digest's pilot language, lists what stays English (memory files, generated content, code, commit messages, script output) and gives the `git config --get spine.language` fallback.
  - Test: `test_rule_01_states_pilot_language_scope` (reads `rules/01-core-protocol.md`)
- [x] `rules/02-memory-bank.md`, `README.md` and `AGENTS.md` mention `spine.language` and the digest line; the bootstrap English row in `commands/spine-bootstrap.md` is unchanged.
  - Test: `test_docs_mention_spine_language`, `test_bootstrap_english_rule_unchanged`
- [x] The whole suite passes.
  - Test: `pytest tests/`

## Test Strategy

- Positive: language set globally, set locally over a global value; digest line position and wording.
- Negative: unset key, non-git directory, invalid value.
- Regression: existing `test_memory_digest.py` and `test_task_ids.py` (rename of `_git_config`) stay green; digest tests that build a bank in `tmp_path` must not pick up the developer's real global config (autouse isolation fixture in the new test file; check `test_memory_digest.py` does not break when a developer has `spine.language` set globally, and add the same fixture there if it does).
- Command: `pytest tests/unit/test_pilot_language.py -v` then `pytest tests/`

## Implementation Plan

### Task 1: Digest line

**Files:**
- Modify: `scripts/spine_cli/task_ids.py` (`_git_config` → `git_config`, docstring)
- Modify: `scripts/spine_cli/memory.py` (constant, helper, `build_digest`)
- Test: `tests/unit/test_pilot_language.py`

**Step 1:** Write the failing tests for AC 1–3 (tmp git repo, isolated global config).

**Step 2:** Rename `_git_config` to `git_config`; add `pilot_language_line(root) -> str | None` (returns the line, the warning, or `None`); insert it after the header sentence in `build_digest`. Run the tests to green.

### Task 2: Rule and docs

**Files:**
- Modify: `rules/01-core-protocol.md`, `rules/02-memory-bank.md`, `README.md`, `AGENTS.md`
- Test: `tests/unit/test_pilot_language.py`

**Step 1:** Write the failing tests for AC 4–5.

**Step 2:** Add one sentence to rule 01 § 1 step 1; name the line in rule 02 Core SYNC; add the setup line next to the `spine.prefix` paragraph in README and the digest descriptions in README and AGENTS.md. Run `pytest tests/` to green.

## Execution notes

- 2026-12-07 — deviation — `task start` was blocked by the uncommitted planning files on `develop`; committed them (3beac34) with `/spine-commit`, then re-ran `task start`. No change to the plan. → no promotion
- 2026-12-07 — decision — `pilot_language_line` catches `OSError` around `git_config` so a missing `git` binary yields no line instead of a traceback; the digest worked without git before this task. `resolve_prefix` keeps its old behaviour. → no promotion (not hard to reverse)
- 2026-12-07 — environment — `git config --get` run from a non-repo directory still reads the global config, so a global `spine.language` applies to every project, as intended. Full suite also passes with a global `spine.language = pt-BR`, so `test_memory_digest.py` needed no isolation fixture (the Test Strategy contingency did not trigger). → no promotion

## Execution evidence

**Tests executed:**

- `python3 -m pytest tests/unit/test_pilot_language.py -v`
- `python3 -m pytest tests -q` (also with `GIT_CONFIG_GLOBAL` pointing at a config with `spine.language = pt-BR`)
- `python3 .spine/scripts/spine_validate.py memory`

**Test results:**

- New file: 11 passed (red first for the digest line and the docs tests, then green).
- Full suite: 873 passed, with and without a global `spine.language`.
- `spine_validate.py memory`: OK, within budget.
- Real digest with the global value set prints `Pilot language: pt-BR — …` before `## Current state`.

## Delivery summary

`git config spine.language <tag>` now sets the language the agent uses with the pilot: the digest prints `Pilot language: <tag>` (invalid value: one-line warning), rule 01 scopes it to chat and lists what stays English, and rule 02, README and AGENTS.md describe it. Delivery entry: `ledger/deliveries/2026-12-07-fj-010-pilot-language.md`.

- **Evidence (from `## Execution evidence`):** `test_pilot_language.py` 11 passed (red first); full suite 873 passed, also with a global `spine.language = pt-BR`; `spine_validate.py memory` clean. No manual or external runs.
- **Notes promoted:** all three notes (deviation, decision, environment) → no promotion.
- **Learnings and decisions:** none.
- **Idea Bank:** I45 → Done
