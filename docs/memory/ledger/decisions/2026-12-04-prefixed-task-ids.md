---
id: 2026-12-04-prefixed-task-ids
date: 2026-12-04
title: Task IDs are <prefix>-NNN from git identity
summary: Task IDs are <prefix>-NNN with a per-prefix sequence; prefix from git config spine.prefix, else name initials; legacy NNN stays valid.
tags:
  - area/memory
  - area/workflow
  - type/feature
task: 033-unique-task-ids
superseded_by:
---

**Context:** A global `NNN` counter made two developers planning on different branches pick the same number, so task files, branches and deliveries collided at merge.

**Decision:** New tasks use `<prefix>-NNN` (`fj-001`), allocated offline by `spine.py task next-id`. The prefix is `git config spine.prefix` (2-4 lowercase letters), else the initials of `git config user.name` (single word: first two letters). The sequence is max + 1 per prefix over `active_tasks/` and `completed_tasks/`. Legacy `NNN` files stay valid with no migration; branches are `feature/<task_id>-<name>`.

**Why:** The ID ends up in file names, branch names, delivery entries and `task:` links, so it is expensive to change later. The format is readable, orders by prefix and number, and needs no network at plan time.

**Alternatives considered:** Short random IDs (unreadable, unordered). A number reserved by push (needs the network at plan time and couples this to ownership and claim, I24). Migrating legacy `NNN` files (churn in history for no collision benefit).

**Consequences:** One developer planning on two branches at once can still collide on their own prefix, and two developers with the same initials must set `spine.prefix`; neither is detected until I24 adds an `owner`. Contexts without a git identity (CI, agent sandboxes) must set `spine.prefix`.
