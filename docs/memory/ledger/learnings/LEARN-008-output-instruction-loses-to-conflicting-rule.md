---
id: LEARN-008
date: 2026-11-26
title: An instruction in command output loses to a conflicting loaded rule
summary: The digest asked agents to edit global/, but rule 02 required approval for global/; agents followed the rule and skipped SETUP. Make the rule authorize it.
tags:
  - area/memory
  - type/incident
task: 028-setup-preapproved-summaries
---

**Symptoms:** First consumer session after the digest release ran the digest, received the SETUP block and went straight to the user's read-only request; no `summary:` was written.

**Root cause:** The order to write came from command output, while loaded rules said `global/` needs explicit approval and edits stay within the task. Nothing linked the SETUP request to an authorization, so the agent took the safer reading.

**Detect early:** A spec step that asks the agent to write a file outside the task, without naming the rule that allows it; a digest that keeps the same SETUP block across sessions.

**Prevention:** When script output asks an agent to write, the loaded rule must state the exception explicitly and the output must cite that rule and its limits. Check new rule text against the Access Rules table.

**Regression test:** `test_setup_block_states_preapproval_and_limits`, `test_rule_02_access_rules_exempt_setup_summaries` in `tests/unit/test_memory_digest.py`.

**Recurrences:**
