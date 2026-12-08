---
id: 2026-12-07-supabase-memory-backend
date: 2026-12-07
title: Project memory can live in a central Supabase as its single source, with agent and dashboard as writers
summary: Opt-in Supabase backend holds project memory as the single source; agent (CLI) and dashboard both write; files stay default; rules stay in git.
tags:
  - area/memory
  - area/data
task:
superseded_by:
---

**Context:** The pilot wants one place with a macro view of every project (tasks, plans, deliveries, learnings, decisions, roadmap, usage cost) and wants it two-way: changes made from a dashboard must reach the agents. RFC-001 kept git as the source of truth for execution and planned only a metadata projection to Supabase; the earlier cloud vision proposed a file ↔ database sync with last-write-wins.

**Decision:**
1. For projects that opt in, project memory (tasks, epics, ledger, progress, roadmap, narrative files) lives in the database as the **single source of truth**. The agent writes through the `spine` CLI and the pilot through the dashboard. There is no file ↔ database synchronization.
2. The storage backend is an **option**: Markdown files stay the default; Supabase is opt-in per project.
3. One **central** database serves all projects, isolated by RLS per project.
4. Rules, commands, skills and templates stay in git.
5. The internet dependency is accepted; offline is a clear failure, never a silent fallback.

Detailed design, phases and open questions: local RFC-002 (`docs/documentation/evolucao/files/`, not versioned).

**Why:** Two synchronized sources need conflict resolution, and last-write-wins silently overwrites plans; one source with two writers gives a two-way view without sync. The agents already reach memory through `spine.py` verbs, so a storage layer behind them changes little in the rules. A central database is what makes cross-project queries possible. The "agent works offline" argument does not hold: the model needs the network anyway.

**Alternatives considered:**
- Keep git as the only source and project metadata to Supabase (RFC-001): no two-way view, and plans stay outside the macro view.
- File ↔ database sync (cloud vision): conflict resolution is the costliest part to build and maintain.
- Supabase required for every project: Spine is public and used by teams without Supabase.
- Separate fork (Spine Cloud): duplicates maintenance; the backend option keeps one repo.
- One database per client: splits the macro view.

**Consequences:**
- Every memory operation needs two implementations (files and Supabase); a storage layer inside `spine.py` comes first, with parity tests.
- In database mode memory no longer follows the branch: an abandoned branch or a revert does not change it. History moves to a versions table; a Markdown export covers clones without database access.
- The git-conflict machinery (prefixed IDs, per-entry files, `merge=union`, pre-commit check) is only needed in files mode.
- A central database holds client data: RLS, per-developer auth, backups, an owner and a contract check per client project come before the first client project moves.
- Writes from the two writers need optimistic locking; a stale write is rejected, never merged silently.
- Supersedes RFC-001 design principle 1 and its metadata-only projection for opted-in projects; G6 and ideas I28, I30, I31 are rescoped at the next roadmap review.
