---
id: 2026-11-26-setup-summaries-pre-approved
date: 2026-11-26
title: SETUP summaries are pre-approved and run first, read-only tasks included
summary: The summary frontmatter a digest SETUP block lists is an exception to global/ approval; agents write it first in any session and list the files.
tags:
  - area/memory
task: 028-setup-preapproved-summaries
superseded_by:
---

**Context:** In a consumer project the first session after the digest release received a SETUP block and wrote nothing. Rule 02 also required explicit approval for any `global/` change, and rule 03 limits edits to task files, so the SETUP request had no authority behind it.

**Decision:** `summary:` frontmatter requested by a SETUP block is pre-approved. The agent writes it before the task, read-only tasks included, changes only that field and lists the files in its reply instead of asking first. The SETUP block cites rule 02.

**Why:** Summaries are low-risk metadata the digest depends on; asking each time stalls the one-time setup. Listing the files keeps the human informed without a gate.

**Alternatives considered:** Run SETUP only in sessions that already write files — rejected: projects with mostly read or ops sessions would never finish setup. Keep human approval — rejected: the setup would depend on the pilot noticing a prompt in command output.

**Consequences:** Read-only sessions may produce a small `global/` diff the pilot did not ask for; it appears in git status and in the agent's reply.
