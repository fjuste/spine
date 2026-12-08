---
task_id: 028
title: SETUP summaries are pre-approved
goal: Agents write the summary frontmatter a digest SETUP block lists, first, in every session, without asking for approval
status: DONE
tags:
  - area/memory
  - type/bug
branch: feature/setup-preapproved-summaries
base: develop
execution_skill: test-driven-development
roadmap_idea:
created_at: 2026-11-25
updated_at: 2026-11-26
completed_at: 2026-11-26
related_learnings:
  - LEARN-008
---

# 028-setup-preapproved-summaries

## Discovery notes

- 2026-11-25 — First session in a consumer project (vendor install) after updating to the digest release. The session ran `spine.py memory digest` first and received a `SETUP:` block listing 5 `global/` files, then went straight to the user's request (read a ticket) and wrote no `summary:`. The new rules 01–03 were loaded from `.claude/rules/` (transcript `instructions` attachment), so missing rules are not the cause. The agent's reasoning is redacted in the transcript; the causes below are inferred from the rule text.
- Cause 1 — conflicting rules: rule 02 Core step 3 says "first write `summary:`…", but the same rule's Access Rules table says `global/` changes need "Human or agent with explicit approval", § Memory budgets says "Never edit `global/` … without showing the diff to the human first", and rule 03 says "Touch only files directly related to the task". Nothing says a SETUP block is that approval, so a careful agent takes the safer reading.
- Cause 2 — the order to act comes from command output: the imperative ("Before the task, write `summary:`…") is in the digest output, mixed with other command output. Agents treat tool output as data, not instructions, unless a loaded rule backs it.
- Cause 3 — read-only request: writing 5 memory files during a "read this ticket" request looks out of scope.
- Decision (pending pilot approval at the gate): SETUP runs first in every session that runs the digest, read-only tasks included. It changes only the `summary:` field (body untouched), and the agent names the files it summarized in its reply instead of asking first. Alternative rejected: run SETUP only in sessions that already write files — consumer projects with mostly read/ops sessions would never finish setup.
- Out of scope: a consumer `AGENTS.md` (roadmap I7, reverses DEC 2026-04-29); injecting the digest by hook (I11/I12).

## Objective

Remove the contradiction that makes agents skip the digest `SETUP:` block:

1. Rule 02 states that `summary:` frontmatter requested by a SETUP block is pre-approved: an explicit exception in § Access Rules for `global/`, and Core step 3 says it applies to read-only tasks too, edits only the `summary:` field, and the agent lists the files it summarized in its reply.
2. The SETUP block printed by `spine.py memory digest` cites that rule and repeats the limits, so the instruction in command output points at its authorization in a loaded rule.
3. AGENTS.md and README describe the same behavior.

## Inputs

- `rules/02-memory-bank.md` (§ Access Rules, § Tiered SYNC › Core step 3, § Narrative summaries, § Memory budgets last paragraph)
- `rules/01-core-protocol.md` (§ 1 step 1, "do its `SETUP:` work when flagged")
- `scripts/spine_cli/memory.py` (`_render_setup`)
- `tests/unit/test_memory_digest.py` (SETUP tests)
- `AGENTS.md`, `README.md` (§ Memory digest paragraph)

## Expected Outputs

- `scripts/spine_cli/memory.py`: SETUP block text cites rule 02 § Narrative summaries, says pre-approved, read-only tasks included, `summary:` field only, report the files in the reply
- `rules/02-memory-bank.md`: Access Rules exception; Core step 3 and § Narrative summaries updated; § Memory budgets clarifies that a SETUP summary is not a budget edit
- `rules/01-core-protocol.md`: step 1 wording aligned (pre-approved), only if needed for consistency
- `AGENTS.md`, `README.md`: § Memory digest paragraph mentions pre-approval
- Tests in `tests/unit/test_memory_digest.py`

## Acceptance Criteria (verifiable, TDD-ready)

- [x] The digest SETUP block says the edit is pre-approved by rule 02 § Narrative summaries, applies to read-only tasks, changes only the `summary:` field, and asks the agent to list the summarized files in its reply
  - Test: `test_setup_block_states_preapproval_and_limits` — bank with a narrative file without summary → SETUP block contains `pre-approved`, `02-memory-bank.md`, `read-only`, `only the \`summary:\` field`, and `list` + `reply`
- [x] The SETUP block stays the last block of the digest and keeps its budget pacing
  - Test: existing `test_setup_block_respects_budget_largest_first`, `test_setup_lists_largest_file_alone_when_it_exceeds_budget`, `test_no_setup_block_when_all_summaries_present` pass unchanged
- [x] Rule 02 § Access Rules names SETUP `summary:` frontmatter as an exception to the `global/` approval requirement
  - Test: `test_rule_02_access_rules_exempt_setup_summaries` — the Access Rules section of `rules/02-memory-bank.md` mentions `SETUP` and `summary:` and `pre-approved`
- [x] Rule 02 Core step 3 says SETUP runs first even on read-only tasks, touches only `summary:`, and the agent reports the files; § Memory budgets says a SETUP summary is not a budget edit
  - Test: `test_rule_02_core_step_setup_covers_read_only_tasks` — Core step 3 text contains `read-only` and `summary:` and `reply`; § Memory budgets paragraph mentions `SETUP`
- [x] AGENTS.md and README § Memory digest describe SETUP as pre-approved
  - Test: `test_docs_describe_setup_as_preapproved` — both files' Memory digest paragraph contain `pre-approved`
- [x] A fresh agent session in a consumer project, given a read-only request, writes the listed summaries before the task
  - Test: manual — vendor-update a consumer project with missing summaries, start a new Claude Code session with a read-only prompt, confirm the `summary:` fields are written first and the reply lists them; record in `## Execution evidence`

## Test Strategy

- Unit tests in `tests/unit/test_memory_digest.py`: SETUP block text (AC 1), existing pacing tests unchanged (AC 2), rule and doc text checks reading `rules/02-memory-bank.md`, `AGENTS.md`, `README.md` from `REPO_ROOT` (AC 3–5), following the style of `test_delivery_template_documents_why`.
- Command: `pytest -v tests/unit/test_memory_digest.py`, then `pytest tests/`.
- Manual (AC 6): one consumer session after a vendor update; evidence names the project generically ("a consumer project"), never the client name.
- Budget check: the digest of Spine's own memory bank stays under 8,000 chars (`python3 scripts/spine_validate.py memory`); the longer SETUP text only appears while summaries are missing.

## Execution notes
- 2026-11-25 — decision — Rule 01 step 1 ("do its `SETUP:` work when flagged") left unchanged: it already defers to rule 02, which now carries the pre-approval; no consistency gap. → no promotion
- 2026-11-25 — resume — AC 1–5 done and green. AC 6 (fresh consumer session, read-only prompt) still needs a manual run by the pilot; the task stays IN_PROGRESS until that evidence is recorded. → no promotion

## Execution evidence
**Tests executed:** `pytest -v tests/unit/test_memory_digest.py` (red first: 5 failed, 56 passed), then `pytest tests/`
**Test results:** 421 passed. `spine_validate.py memory`: digest within budget; 1 pre-existing warning (legacy tasks 008–014 without `status:`).
**Manual / external evidence:** AC 6 — pilot session in a consumer project (vendor-updated from this branch's working tree on 2026-11-25), Claude Code, 2026-11-25 20:56 UTC, read-only prompt ("what is the suggested next step?"). The agent ran `spine.py memory digest`, said it would do the pre-approved SETUP first, wrote `summary:` in the 5 listed `global/` files, then ran `spine.py brief`, and its reply listed the 5 files. `git diff` of the 4 files without prior pilot edits shows only the added frontmatter. The session was resumed (started before the update), so its loaded rules were the old ones: the pre-approval line in the digest output alone was enough. Raw evidence: the consumer project's Claude Code transcript (local, not copied here).

## Delivery summary
Agents now write the digest SETUP summaries first, in every session, without asking: rule 02 makes the `summary:` frontmatter a SETUP block lists a pre-approved exception to the `global/` approval rule, and the SETUP block cites that rule. Evidence: 421 tests passed (5 new, red first); manual consumer session wrote the 5 summaries before a read-only request and listed them. Notes promoted: both execution notes → no promotion; the discovery root cause → LEARN-008; the pre-approval choice → DEC 2026-11-26-setup-summaries-pre-approved.

**Learning (LEARN-008):** root cause — a command-output instruction conflicted with a loaded access rule and nothing linked them; prevention — when output asks an agent to write, the rule that authorizes the write must say so and the output must cite it; regression test — `test_setup_block_states_preapproval_and_limits`, `test_rule_02_access_rules_exempt_setup_summaries`.
