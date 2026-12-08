---
last_updated: 2026-12-08
last_reviewed: 2026-12-05
review_cadence: monthly
goals_active: 6
ideas_total: 47
ice_method: "Impact × Confidence × Ease (1–10 each). See templates/docs/governance/ice-scoring-guide.md."
sources:
  - docs/documentation/evolucao/feedback-261111.txt
  - docs/documentation/evolucao/hooks-and-summaries.md
  - docs/documentation/evolucao/files/RFC-001-spine-evolution.md
  - docs/documentation/evolucao/files/RFC-001-tasks.md
  - docs/documentation/evolucao/files/RFC-002-supabase-memory-backend.md
  - docs/documentation/evolucao/spine-framework-improvement-proposal.md
  - docs/documentation/evolucao/spine-cloud-vision.md
---

# Roadmap

> Consolidates the evolution documents in `docs/documentation/evolucao/`.
> Latest shipped release: **v2.2.0** (cross-platform installer + execution record).
> RFC-001 release numbers are shifted by one (its "v2.2" is now v2.4, etc.) because v2.2.0 shipped with different scope.
> `spine-cloud-vision.md` (2026-07-29) is **superseded by RFC-001** (2026-10-28): same repo, git owns execution, Supabase owns coordination, metadata-only projection, no bidirectional sync.
> **RFC-002** (2026-12-07, DEC 2026-12-07-supabase-memory-backend) supersedes RFC-001 principle 1 for opted-in projects: project memory can live in a central Supabase as the single source, written by the agent (CLI) and the dashboard; files stay the default backend; rules stay in git. G6 and I28, I30, I31 await rescoping at the next review (I43, I44 added).

## Completed milestones

| Completed on | Type | ID | Title | Tasks |
|---|---|---|---|---|
| 2026-12-08 | Idea | I46 | Vendor as the default install mode on Linux/macOS (Windows already is): a teammate's `git clone` works without a Spine clone, upgrades arrive as a reviewable diff, consumers stop following the branch checked out in the maintainer's clone; symlink stays behind a flag for dogfooding; needs a decision entry and a path for existing symlink consumers | fj-011, fj-012, fj-013, fj-014 |
| 2026-12-07 | Idea | I45 | Pilot language: `git config spine.language <tag>` (`--global` per person, local override per repo, same mechanism as `spine.prefix`); the digest prints `Pilot language: <tag>` and rule 01 tells the agent to talk to the pilot in it. Chat only: memory files, generated content and script labels stay English | fj-010 |
| 2026-12-05 | Idea | I39 | Lifecycle scripts: `spine.py task new/start/close/ship` run the mechanical steps of `/spine-plan`, `/spine-execute` and `/spine-harvest` (task file, branch and `ff-only` sync, status and dates, `git mv`, delivery skeleton with `[Fill in]` markers, Idea Bank row, indexes, validation, commit, local merge, cleanup); idempotent and resumable, no prose fallback, agent hooks retired (DEC 2026-12-04-lifecycle-scripts-replace-agent-hooks) | fj-002, fj-003, fj-004, fj-005, fj-006, fj-007, fj-008 |
| 2026-12-04 | Idea | I16 | Harvest cleanup: remove redundancy; split docs closure vs git closure (AgentHub A.1) | 032 |
| 2026-12-04 | Idea | I23 | Unique task IDs (RFC SPN-22-01) | 033 |
| 2026-12-04 | Idea | I27 | Epic model + `/spine-epic` (DAG, derived status); hierarchy Goal → Epic → Task → Subtask (RFC SPN-23-01/02 + feedback) | 035 |
| 2026-12-04 | Idea | I40 | Greenfield project kickoff: `spine_validate.py bootstrap` prints `greenfield: yes\|no` and `/spine-bootstrap` runs the `project-kickoff` interview on an empty repo — registered after delivery (task 034) | 034 |
| 2026-12-04 | Idea | I41 | Remove Graphify from Spine (rules, `ask` agent, commands, installer, validator, templates, docs) with a guard test — registered after delivery (task fj-001, DEC 2026-12-04-remove-graphify) | fj-001 |
| 2026-12-01 | Idea | I10 | Preflight script (fetch, ahead/behind, branch vs task) + prompt hook on `/spine-*` (H3, RFC SPN-22-04) | 031 |
| 2026-11-17 | Idea | I8 | git `pre-commit` memory validation (agent-neutral) | 026 |
| 2026-11-16 | Idea | I15 | Pilot brief: `spine.py brief` prints where the project is, recent deliveries with a one-line `why:`, what waits on the human and the recommended next command, with links to the files; `/spine-harvest` and `/spine-plan` write a structured next step in `progress.md`; agents show it verbatim when the pilot asks (replaces the chat-only summary block of RFC SPN-23-04) | 025 |
| 2026-11-16 | Idea | I34 | Digest open-task list: full `NNN \| STATUS \| title — goal` lines for IN_PROGRESS/REVIEW only; PLANNING tasks as `NNN title` (no goal) | 023 |
| 2026-11-16 | Idea | I35 | `spine_validate.py memory` warns on stale open tasks: no frontmatter status (pre-v2.1 files) and REVIEW tasks whose `updated_at` is older than N days; names files + fix (harvest or move); human closes | 024 |
| 2026-11-14 | Idea | I4 | Memory budgets in `spine_validate.py memory` + harvest compaction step | 020 |
| 2026-11-14 | Idea | I25 | One-entry-per-file ledgers; `progress`/`learnings` become generated views reusing the I3 generator (RFC SPN-22-02) — shipped as `ledger/{decisions,learnings,deliveries}/` + generated `INDEX.md` (merge=union) + `memory migrate` | 021, 022 |
| 2026-11-12 | Idea | I1 | Measure baseline: chars/tokens of Core SYNC and of each growing file on AgentHub (prerequisite for budgets) — shipped as `spine.py memory stats` in 018 | — |
| 2026-11-12 | Idea | I3 | Generated `docs/memory/digest.md` (`spine.py memory digest`); Core SYNC reads digest first | 018 |

## Goals

### G1: Lean context

- **Outcome:** Context loaded at session start stays small and flat as a consumer project grows.
- **Impact metric:** Characters read by Core SYNC per session (baseline to measure on AgentHub — I1).
- **Outcome metric:** Core SYNC ≤ 8,000 chars and growth < 10% between task 20 and task 50.
- **Horizon:** Short
- **Status:** Active

### G2: Deterministic automation

- **Outcome:** Mechanical steps (validation, preflight, indexing, guard rails) run as scripts/hooks instead of prompt prose.
- **Impact metric:** Number of command steps executed by a script; memory-format errors found at harvest.
- **Outcome metric:** Zero frontmatter/tag errors reaching harvest; preflight and validation scripted in all Spine commands.
- **Horizon:** Short / Medium
- **Status:** Active

### G3: Trustworthy delivery closure

- **Outcome:** A DONE task always carries structured evidence and no orphan operational follow-up.
- **Impact metric:** % DONE tasks with complete evidence; open follow-ups without owner/ETA.
- **Outcome metric:** 100% evidence; zero follow-ups without owner/ETA (AgentHub proposal success criteria).
- **Horizon:** Short
- **Status:** Active (partially delivered by v2.2.0 execution record)

### G4: Team-ready (multi-dev)

- **Outcome:** Several developers work on the same project without structural conflicts.
- **Impact metric:** Merge conflicts in memory files; duplicated task IDs.
- **Outcome metric:** Two devs, one week, same project, zero structural conflicts (RFC-001 P4).
- **Horizon:** Medium
- **Status:** Active

### G5: Lower review load

- **Outcome:** Human review effort is proportional to risk; work is grouped in epics.
- **Impact metric:** Average human review time per task; % tasks linked to an epic.
- **Outcome metric:** Low-risk tasks closed without a plan gate; 100% of large initiatives under an epic (RFC-001 P1, P2).
- **Horizon:** Medium
- **Status:** Active

### G6: Central coordination

- **Outcome:** Requests born outside the repo become tasks in one command; cross-project visibility.
- **Impact metric:** Manual copy steps from ticket to task.
- **Outcome metric:** Request → task in one command (RFC-001 P5).
- **Horizon:** Long
- **Status:** Active (after G4/G5)

### G7: Parallel execution

- **Outcome:** Independent tasks of an epic run in parallel with independent verification.
- **Impact metric:** Tasks executed concurrently without merge conflict.
- **Outcome metric:** Two independent tasks executed, verified and merged in parallel (RFC-001 P3).
- **Horizon:** Long
- **Status:** Paused until G5 is stable

## Idea Bank

**Status lifecycle:** `/spine-plan` sets `In Progress` when a task links `roadmap_idea`; `/spine-harvest` sets `Done` when no other open linked tasks remain; `/spine-roadmap --review` sets `Dropped` when a recorded decision retires an idea (scores stay as they were; no date).

| ID  | Idea | Goal | ICE | Confidence | Status | Completed on |
|-----|------|------|-----|------------|--------|--------------|
| I1  | Measure baseline: chars/tokens of Core SYNC and of each growing file on AgentHub (prerequisite for budgets) — shipped as `spine.py memory stats` in 018 | G1 | 432 (6×9×8) | 9 | Done | 2026-11-12 |
| I2  | Summary-first frontmatter (`summary`, `entries`, `last_entry`, `budget_chars`) on growing files + task `summary` — narrative `summary:` shipped in 018; `entries`/`last_entry` made obsolete by I25 `INDEX.md`; remaining: task `summary` | G1 | 105 (3×5×7) | 5 | Candidate |  |
| I3  | Generated `docs/memory/digest.md` (`spine.py memory digest`); Core SYNC reads digest first | G1 | 432 (8×9×6) | 9 | Done | 2026-11-12 |
| I4  | Memory budgets in `spine_validate.py memory` + harvest compaction step | G1 | 336 (6×8×7) | 8 | Done | 2026-11-14 |
| I5  | Generated indexes: `completed_tasks/INDEX.md`, `ledger/learnings-index.md` — learnings index shipped in I25; remaining: `completed_tasks/INDEX.md` (on-demand tier) | G1 | 147 (3×7×7) | 7 | Candidate |  |
| I6  | Rolling window + archive (`progress`, `decision-log`, roadmap Review Log) via `spine.py memory compact`; agent writes period summary — log archive replaced by I25 entries; remaining: roadmap Review Log, pre-v2.1 `progress.md` sections | G1 | 90 (3×5×6) | 5 | Candidate |  |
| I7  | Generated short `AGENTS.md` entry file (summary + pointers, ≤ 4k chars, never rule copies) + `CLAUDE.md` `@AGENTS.md`; optional per-directory | G1 | 210 (6×5×7) | 5 | Candidate |  |
| I8  | git `pre-commit` memory validation (agent-neutral) | G2 | 320 (5×8×8) | 8 | Done | 2026-11-17 |
| I9  | Hook: validate-on-edit for `docs/memory/**` (H2) | G2 | 294 (6×7×7) | 7 | Dropped |  |
| I10 | Preflight script (fetch, ahead/behind, branch vs task) + prompt hook on `/spine-*` (H3, RFC SPN-22-04) | G2 | 294 (6×7×7) | 7 | Done | 2026-12-01 |
| I11 | Hook: inject digest at session start and before compaction (H1) — needs I3, I12 | G2 | 252 (7×6×6) | 6 | Dropped |  |
| I12 | Hook runtime `spine.py hook <event>` with per-agent adapters + `install --with-hooks` + `spine_validate.py hooks` | G2 | 210 (7×6×5) | 6 | Dropped |  |
| I13 | Hook guard rails: protected branches, `completed_tasks/`, `.env` (H4) | G2 | 180 (5×6×6) | 6 | Dropped |  |
| I14 | Command/prompt lint: repeated instructions, contradictions, actions without precondition | G2 | 144 (4×6×6) | 6 | Candidate |  |
| I15 | Pilot brief: `spine.py brief` prints where the project is, recent deliveries with a one-line `why:`, what waits on the human and the recommended next command, with links to the files; `/spine-harvest` and `/spine-plan` write a structured next step in `progress.md`; agents show it verbatim when the pilot asks (replaces the chat-only summary block of RFC SPN-23-04) | G5 | 216 (6×6×6) | 6 | Done | 2026-11-16 |
| I16 | Harvest cleanup: remove redundancy; split docs closure vs git closure (AgentHub A.1) | G3 | 240 (5×8×6) | 8 | Done | 2026-12-04 |
| I17 | Formal quality gates in harvest → "partial harvest" with listed blockers (AgentHub A.2) | G3 | 252 (6×6×7) | 6 | Candidate |  |
| I18 | Operational follow-ups with owner/ETA/closing criterion in execution evidence (AgentHub B.1/B.3 delta over v2.2.0) | G3 | 210 (5×6×7) | 6 | Candidate |  |
| I19 | PR template mirrors execution evidence (AgentHub F) | G3 | 192 (4×6×8) | 6 | Candidate |  |
| I20 | Hook: execution-record nudge at end of turn while `IN_PROGRESS` (H5) | G3 | 150 (5×5×6) | 5 | Dropped |  |
| I21 | `/spine-memory-audit` (AgentHub A.3) | G3 | 125 (5×5×5) | 5 | Candidate |  |
| I22 | Skill usage record + scorecard + contextual recommendation (AgentHub C.1–C.3) | G3 | 80 (4×4×5) | 4 | Candidate |  |
| I23 | Unique task IDs (RFC SPN-22-01) | G4 | 280 (7×8×5) | 8 | Done | 2026-12-04 |
| I24 | Ownership + claim via push (RFC SPN-22-03) | G4 | 216 (6×6×6) | 6 | Candidate |  |
| I25 | One-entry-per-file ledgers; `progress`/`learnings` become generated views reusing the I3 generator (RFC SPN-22-02) — shipped as `ledger/{decisions,learnings,deliveries}/` + generated `INDEX.md` (merge=union) + `memory migrate` | G4 | 224 (7×8×4) | 8 | Done | 2026-11-14 |
| I26 | `risk: low\|medium\|high` + proportional human gate; absorbs lite/full templates (RFC SPN-23-03, AgentHub B.2) | G5 | 252 (7×6×6) | 6 | Candidate |  |
| I27 | Epic model + `/spine-epic` (DAG, derived status); hierarchy Goal → Epic → Task → Subtask (RFC SPN-23-01/02 + feedback) | G5 | 196 (7×7×4) | 7 | Done | 2026-12-04 |
| I28 | Supabase schema + RLS + `spine` CLI + git → Supabase projection (RFC SPN-24-01..03) | G6 | 90 (6×5×3) | 5 | Candidate |  |
| I29 | `/spine-inbox` requests → PLANNING tasks with `origin` (RFC SPN-24-04) | G6 | 120 (6×5×4) | 5 | Candidate |  |
| I30 | Read-only decision-oriented dashboard (RFC SPN-24-05) | G6 | 100 (5×5×4) | 5 | Candidate |  |
| I31 | Cross-project tasks and portable learnings (cloud vision §3; RFC open question 5) | G6 | 30 (5×3×2) | 3 | Candidate |  |
| I32 | Parallelism: `touches`, worktree per task, orchestrator, independent verifier (RFC SPN-25-01..04) | G7 | 56 (7×4×2) | 4 | Candidate |  |
| I33 | Spine Cloud as separate commercial product (fork) | G6 | 6 (3×2×1) | 2 | Candidate — parked |  |
| I34 | Digest open-task list: full `NNN \| STATUS \| title — goal` lines for IN_PROGRESS/REVIEW only; PLANNING tasks as `NNN title` (no goal) | G1 | 432 (6×9×8) | 9 | Done | 2026-11-16 |
| I35 | `spine_validate.py memory` warns on stale open tasks: no frontmatter status (pre-v2.1 files) and REVIEW tasks whose `updated_at` is older than N days; names files + fix (harvest or move); human closes | G1 | 196 (4×7×7) | 7 | Done | 2026-11-16 |
| I36 | Narrative body budget 3,000 → 12,000 chars so the warning flags only outlier files worth splitting (`NARRATIVE_BODY_BUDGET_CHARS`, rule 02 table, README) | G1 | 168 (3×7×8) | 7 | Candidate |  |
| I37 | Experiment: use a structured-decision model (e.g. TypeSafe Jev, early-access API, vendor claims only) behind an optional flag to triage the idea inbox into goals, suggest tags and detect learning recurrence with calibrated confidence; evaluate on public Spine data (ideas, deliveries) against current goals and tags before any decision. Concerns: external API vs stdlib/offline Spine, privacy of consumer memory, no independent benchmark | G2 | 48 (4×3×4) | 3 | Candidate — parked |  |
| I38 | Consumer `AGENTS.md` template: `templates/AGENTS.md` (≤ 25 lines: what the project is, test/run commands, pointer to `docs/memory/` and `.spine/rules/01-03`, `spine.py install` fallback) seeded at root by `spine.py install` (never overwrite) and filled by `/spine-bootstrap`; `CLAUDE.md` with `@AGENTS.md`. Static template, not the generated file of I7. Covers clean clones where `.spine` symlinks dangle and tools that read `AGENTS.md` but not Spine rules | G4 | 72 (3×4×6) | 4 | Candidate |  |
| I39 | Lifecycle scripts: `spine.py task new/start/close/ship` run the mechanical steps of `/spine-plan`, `/spine-execute` and `/spine-harvest` (task file, branch and `ff-only` sync, status and dates, `git mv`, delivery skeleton with `[Fill in]` markers, Idea Bank row, indexes, validation, commit, local merge, cleanup); idempotent and resumable, no prose fallback, agent hooks retired (DEC 2026-12-04-lifecycle-scripts-replace-agent-hooks) | G2 | 196 (7×7×4) | 7 | Done | 2026-12-05 |
| I40 | Greenfield project kickoff: `spine_validate.py bootstrap` prints `greenfield: yes\|no` and `/spine-bootstrap` runs the `project-kickoff` interview on an empty repo — registered after delivery (task 034) | — | 75 (3×5×5) | 5 | Done | 2026-12-04 |
| I41 | Remove Graphify from Spine (rules, `ask` agent, commands, installer, validator, templates, docs) with a guard test — registered after delivery (task fj-001, DEC 2026-12-04-remove-graphify) | G1 | 245 (5×7×7) | 7 | Done | 2026-12-04 |
| I42 | PR-based promotion: replace `/spine-promote`'s direct merge and push with a pull-request flow from `develop` to staging, production and master, while the feature flow keeps its local merge into `develop`; open: batch versus per-task review, who reviews, a shared `develop` | G4 | 45 (3×3×5) | 3 | Candidate |  |
| I43 | Memory storage backend option: a storage layer in `spine.py` (files default, parity tests), then an opt-in central Supabase as the single source of project memory (tasks, epics, ledger, progress, roadmap, narrative) with RLS, per-developer auth, optimistic locking, `task_versions`, `memory import/export`; dashboard reads, then writes (RFC-002 P0–P4, DEC 2026-12-07-supabase-memory-backend) | G6 | 64 (8×4×2) | 4 | Candidate |  |
| I44 | Usage collector: `spine.py usage collect` reads agent session stores read-only (OpenCode SQLite first), links sessions to tasks via slash command and task path, sends numbers only (model, cost, tokens, duration, lines changed) to `session_usage`; check the existing consumption-tracking plugins first (RFC-002 § 7, P5) | G6 | 100 (5×5×4) | 5 | Candidate |  |
| I45 | Pilot language: `git config spine.language <tag>` (`--global` per person, local override per repo, same mechanism as `spine.prefix`); the digest prints `Pilot language: <tag>` and rule 01 tells the agent to talk to the pilot in it. Chat only: memory files, generated content and script labels stay English | — | 192 (4×6×8) | 6 | Done | 2026-12-07 |
| I46 | Vendor as the default install mode on Linux/macOS (Windows already is): a teammate's `git clone` works without a Spine clone, upgrades arrive as a reviewable diff, consumers stop following the branch checked out in the maintainer's clone; symlink stays behind a flag for dogfooding; needs a decision entry and a path for existing symlink consumers | G4 | 125 (5×5×5) | 5 | Done | 2026-12-08 |
| I47 | Consumer registry + `spine.py update --all`: `install` records each project in a global registry (storage decided at plan: `git config --global --add spine.project` or a JSON file); `update --all` updates every registered project, with no per-project opt-out; it skips and names projects that are missing, have a dirty tree or are off `develop`, and never commits. Depends on I46 | G4 | 80 (4×4×5) | 4 | Candidate |  |

## Release sequence (proposed)

| Release | Theme | Ideas | Notes |
|---------|-------|-------|-------|
| **v2.3** | Lean context + deterministic basics | I1 → I2 → I3 → I4 → I5, I8, I9, I10, I15, I16 | Highest ICE, solo value, no format break. I1 first to set budgets from data. |
| **v2.4** | Hooks across agents + closure quality | I12, I11, I13, I17, I18, I6, I7, I19 | Claude Code first, then Cursor/OpenCode, Antigravity last. Commands keep working without hooks. |
| **v2.5** | Multi-dev (RFC "v2.2") | I23, I24 (I25 shipped early, non-breaking) | Format changes migrate through explicit commands with a dry run (`spine.py memory migrate`); `update` only hints (DEC 2026-11-14-memory-migrate-explicit-all-or-nothing). Pin tags. |
| **v2.6** | Epics + risk review (RFC "v2.3") | I26, I27, I20, I21 | Subtasks added to the epic model. |
| **v2.7** | Supabase coordination (RFC "v2.4") | I28, I29, I30 | Metadata only; RLS from day one. Under review: RFC-002 replaces the metadata-only projection with an opt-in memory backend (I43, I44). |
| **v2.8** | Parallelism (RFC "v2.5") | I32 | Requires v2.6 stable. |
| Parked | — | I14, I22, I31, I33 | Revisit at monthly review. |

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
| 2026-11-11 | — | Replaced legacy milestone list (Base Operacional, Memory-Bank Operacional, Ciclo Piloto) with GIST roadmap consolidating `docs/documentation/evolucao/`. Legacy milestones considered delivered or obsolete (pilot cycle covered by AgentHub). |
| 2026-11-11 | — | RFC-001 releases renumbered +1 (v2.2.0 already shipped). `spine-cloud-vision.md` marked superseded by RFC-001. |
| 2026-11-11 | I18 | Scoped as delta over v2.2.0 execution evidence (owner/ETA/closing criterion only). |
| 2026-11-11 | I3 | Planned as task 018-memory-digest (In Progress); folds in I1 baseline and I2 summary frontmatter |
| 2026-11-12 | I3 | Harvested task 018-memory-digest → Done. Digest goes to stdout (no committed `digest.md`); I1 baseline shipped as `memory stats`, I2 shipped as narrative `summary:` only (no `entries`/`last_entry`/`budget_chars`, no task `summary`) |
| 2026-11-13 | I4 | Planned as task 020-memory-budgets (In Progress); digest-first budgets, harvest compacts Current state only, archive stays in I6 |
| 2026-11-14 | I4 | Harvested task 020-memory-budgets → Done. `spine_validate.py memory` + harvest step 4a.1; log-file budgets warn on all three real projects (input for the per-entry ledger plan that replaces I6's archive) |
| 2026-11-14 | I25 | Planned as task 021-per-entry-ledger (In Progress); ledger/{decisions,learnings,deliveries}/ + generated INDEX.md (merge=union); migrate is a follow-up task |
| 2026-11-14 | I25 | Harvested task 021-per-entry-ledger — still In Progress: `spine.py memory migrate` (split legacy files) is the remaining I25 work, not yet planned |
| 2026-11-14 | I25 | Planned as task 022-memory-migrate (In Progress); dry run by default, `--apply` writes entries and removes legacy files, title-capped summaries, `update` hints only |
| 2026-11-14 | I25 | Harvested task 022-memory-migrate → Done. `spine.py memory migrate [--apply]` shipped; 395 entries migrated on 4 scratch banks, Spine's own bank migrated (24 entries) |
| 2026-11-14 | — | Review (--review). Evidence from 7 real banks: digest 4.3k–13.7k chars vs legacy Core SYNC 56k–414k (−92% to −98%). Still over 8,000: onboarding-hub 13.7k, agenthub 10.6k, ansible 8.0k. The excess is Current state (5.4k/6.6k vs 1,500) and open tasks (4.7k on onboarding-hub), not logs: migrating barely changes digest size (−86 to −516). goals_active recounted 7 → 6 (G7 Paused). |
| 2026-11-14 | I1, I3, I4 | Confidence raised from delivery evidence: I1 8→9 and Done (baseline measured with `memory stats` in 018; Status corrected), I3 7→9 (−92..98% on 7 banks), I4 7→8 (validator names the real overrun causes). |
| 2026-11-14 | I25 | Confidence 7→8: real-git union-merge test, plus 395 entries migrated on 4 banks and 24 on Spine. G4's two-dev week is still untested. |
| 2026-11-14 | I2, I5, I6 | Impact lowered after I3/I25 shipped most of their scope: I2 343→105 (remaining: task `summary`), I5 245→147 (remaining: `completed_tasks/INDEX.md`), I6 216→90 (remaining: Review Log and pre-v2.1 progress sections). |
| 2026-11-14 | v2.5 | Release note corrected: migration is an explicit command (`memory migrate`), not part of `update`; I25 shipped ahead of v2.5. |
| 2026-11-14 | G1 | Stays Active: 3 of 7 banks over 8,000; growth between task 20 and task 50 not yet measurable. Gaps not covered by any idea (use `--add-ideas`): stale open-task lists in the digest, Current state compaction for banks that skip harvest, and the 3,000-char narrative budget (real narrative files run 4k–26k, so it warns on most files of every consumer bank). |
| 2026-11-14 | I34–I36 | Added via --add-ideas (G1). I34: onboarding-hub's 18 PLANNING lines take 4.7k chars; `NNN title` takes about 1.3k, so the digest drops from 13.7k to about 10.3k, and to about 6.4k after the next harvest compacts Current state. I35: Spine has 7 open pre-v2.1 tasks with no status and ansible 3 unharvested REVIEW tasks; impact depends on a human closing them. I36: about 25 of 32 real narrative files are over 3,000 chars, 7 over 12,000. Current state overruns get no idea: agenthub (symlink) and onboarding-hub (after `spine.py update`) compact at their next harvest. |
| 2026-11-15 | I34 | Planned as task 023-digest-compact-planning-tasks (In Progress) |
| 2026-11-16 | I34 | Harvested task 023-digest-compact-planning-tasks → Done |
| 2026-11-16 | I15 | Rescoped after a discovery session with the pilot: a chat summary at plan/harvest is lost when the session closes, so I15 becomes a persistent pilot brief (terminal script, zero tokens; delivery `why:` field; structured next step written by harvest/plan; Claude Code `SessionStart` hook only in v1, Cursor/OpenCode later). Re-scored 336 → 216: Impact 6 (removes the "where are we?" round at every session start, but G5's metric is review time, not orientation), Confidence 6 (one recurring pilot request; data already in memory), Ease 6 (script, two fields, two commands, installer hook). Overlaps I11/I12: the brief hook is Claude-only and does not inject the digest; I11 stays open for that. Brief labels stay English; communication language waits for the config-file idea. |
| 2026-11-16 | I15 | Planned as task 025-pilot-brief (In Progress) |
| 2026-11-16 | I15 | Session-start hook dropped from 025 before execution: a rule tells agents to run the brief and show it verbatim on request (works in every agent; hook display to the user unconfirmed). Hooks stay with I11/I12. |
| 2026-11-16 | I15 | Harvested task 025-pilot-brief → Done |
| 2026-11-16 | — | Review (--review). Only I34 delivered since 2026-11-14. Measured old vs new digest code on 11 local consumer banks (onboarding-hub and agenthub are not on this machine). |
| 2026-11-16 | I34 | Confidence 8→9 (ICE 384→432): ansible (5 PLANNING tasks) Open tasks 1,916→1,006 chars, digest 8,042→7,132, now under the 8,000 budget; synthetic 18 PLANNING tasks 5,278→524 (−90%, better than the −72% estimate). Impact stays 6: the other 10 banks have no PLANNING tasks and are unchanged. |
| 2026-11-16 | G1 | Stays Active: ansible now under 8,000; onboarding-hub (13.7k, about 9.5k after I34 by the same ratio) and agenthub (10.6k) not re-measured. After I34, open-task bulk on local banks is pre-v2.1 tasks with no status (a personal billing bank: 20 UNKNOWN lines, about 1.0k chars; Spine: 7) and unharvested REVIEW tasks (ansible: 3): evidence for I35, not re-scored here. |
| 2026-11-16 | I35 | Planned as task 024-validator-stale-open-tasks (In Progress); 14-day REVIEW threshold; also flags DONE tasks left in `active_tasks/` |
| 2026-11-16 | I35 | Harvested task 024-validator-stale-open-tasks → Done |
| 2026-11-17 | — | Review (--review). Delivered since 2026-11-16: I35 (024) and I15 (025). No new goals or ideas. Counts unchanged: 36 ideas, 6 active goals (G7 Paused). |
| 2026-11-17 | I35 | Confidence 6→7 (ICE 168→196): the check fired on 8 of 9 local consumer banks (no status: 2, REVIEW idle over 14 days: 5, DONE left in `active_tasks/`: 3) and on Spine (7 legacy tasks), so stale open tasks are common. Impact stays 4: the digest shrinks only after a human closes them, and none is closed yet (Spine's 008–014 still open). `spine.py brief` now repeats the warnings under WAITING ON YOU. |
| 2026-11-17 | I15 | Score unchanged at 216 (6×6×6). Delivery confirmed the data was already in memory (brief runs on Spine and a consumer bank) but there is no usage evidence yet: the fresh-session check of rule 01 is pending, and a bank whose deliveries are still in the legacy log shows an empty story until `memory migrate` (Known Opportunity). Re-score after a few sessions of real use. |
| 2026-11-17 | G1, G5 | Both stay Active. G1: Spine digest 4.6k chars (under 8,000); onboarding-hub and agenthub not re-measured. G5: I15 helps the pilot get oriented but does not move G5's outcome metric (low-risk tasks closed without a plan gate, epics); I26 and I27 still carry that metric. Top Candidates: I8 320, I9 294, I10 294, I23 280. |
| 2026-11-17 | I8 | Planned as task 026-pre-commit-memory-validation (In Progress); opt-in hook, staged snapshot, blocks format errors only (task contract, changed entry summaries, stale INDEX.md in touched folders) |
| 2026-11-17 | I8 | Harvested task 026-pre-commit-memory-validation → Done |
| 2026-11-30 | I37 | Added from a pilot discussion on just-in-time classification: keep tags written at harvest; a structured-decision model could suggest tags and triage the inbox. Parked until a grill-me session on scripts; first step is a small evaluation on public data. |
| 2026-12-01 | I10 | Planned as task 031-preflight-sync-check (In Progress); script and command steps now, prompt hook deferred to I12 |
| 2026-12-01 | I10 | Harvested task 031-preflight-sync-check → Done (script and command steps; the prompt hook part is left to I12) |
| 2026-12-01 | I16 | Planned as task 032-harvest-docs-git-split (In Progress); one command in two parts; git closure stays in harvest, made explicit (ends on a clean develop) |
| 2026-12-04 | I16 | Harvested task 032-harvest-docs-git-split → Done |
| 2026-12-01 | I38 | Added via --add-ideas (G4). A consumer team recommended `AGENTS.md`/`CLAUDE.md` as the standard entry file. Scoped as a static seeded template, distinct from I7 (generated entry file, G1); decide at planning whether to merge the two. Impact 3: does not move G4's conflict metric, it helps teammates on a clean clone (`.spine` is gitignored, so `.claude/rules` and `.cursor/rules` symlinks dangle) and other agent tools. Confidence 4: one team recommendation plus the dangling-symlink analysis, no usage data. Ease 6: one template, an installer seed step, one bootstrap fill step. |
| 2026-12-04 | I23 | Planned as task 033-unique-task-ids (In Progress); `<prefix>-NNN` IDs from `spine.py task next-id`, default for all new tasks, legacy NNN stays valid; Solo Lean framing removed |
| 2026-12-04 | I27 | Planned as task 035-epic-model (In Progress); epic file + PLANNING stubs with `epic`/`depends_on`, derived status and ready list; orchestrator and worktrees (I32) left for a follow-up; depends on 033 |
| 2026-12-04 | I23 | Harvested task 033-unique-task-ids → Done |
| 2026-12-04 | I27 | Harvested task 035-epic-model → Done |
| 2026-12-04 | — | Review (--review). Delivered since 2026-11-17: I10 (031), I16 (032), I23 (033), I27 (035); tasks 029, 030, 034 and fj-001 carry no `roadmap_idea`. No new goals or ideas (`--add-ideas` is next: lifecycle scripts, project kickoff, Graphify removal, PR-based promotion). Counts unchanged: 38 ideas, 6 active goals (G7 Paused). |
| 2026-12-04 | I9, I11, I12, I13, I20 | Dropped by DEC 2026-12-04-lifecycle-scripts-replace-agent-hooks: mechanical steps run as scripts that the commands call, the git `pre-commit` check (I8) stays as the agent-neutral net, and agent hooks need adapters for four agents to save about one call per session. I9 and I20 are covered by the `task close` gate and the pre-commit check; I13 conflicts with harvest committing docs on `develop`. Scores left as they were. |
| 2026-12-04 | I10 | Score unchanged at 294 (6×7×7). Delivery confirmed the check works (preflight ran clean at plan, execute and harvest of one cycle), but no real "behind" case has been caught yet, so Confidence stays 7. The prompt-hook part named in the idea is dropped with I12; the script and the command steps remain the delivery. |
| 2026-12-04 | I16 | Impact 6→5, Confidence 7→8 (ICE 252→240). Confidence: a full harvest ran Part A and Part B end to end (fj-001) and ended on a clean `develop`. Impact: the file is 10% shorter and its behavior is unchanged, which does not move G3's evidence-completeness metric; the lever stays in I17 and I18. |
| 2026-12-04 | I23, I27 | Scores unchanged (280 and 168). I23: `fj-001` was allocated live by `task next-id`, but the collision it prevents (two developers) is untested and its known limits remain until I24. I27: no live `/spine-epic` session yet (pending in progress.md), so Confidence stays 6. |
| 2026-12-04 | I37 | Still parked. Its trigger (a grill-me session on scripts) took place on 2026-12-04, but the session did not cover structured-decision triage; decide separately whether to evaluate it. |
| 2026-12-04 | G2 | Stays Active. I8 and I10 are Done and the lifecycle scripts are decided, so the metric (command steps run by a script) should move once they ship. The Outcome wording still says "scripts/hooks": after the drop it means scripts plus the git hook; reword it at the next goal edit, not in review mode. |
| 2026-12-04 | I39–I42 | Added via --add-ideas (G2, —, G1, G4). I39 (G2): the decision of the 2026-12-04 grill-me session on scripts. Impact 7: it moves G2's metric (command steps run by a script) across three commands. Confidence 6: sampled agent sessions of the largest consumer show a noticeable share of calls going to memory and git bookkeeping, but the numbers are heuristic, from an older Spine, and no prototype exists; preflight, digest and brief worked as scripts. Ease 4: four verbs with git operations, idempotency and tests, plus rewriting three commands; a natural epic. |
| 2026-12-04 | I40 | Registered after delivery (task 034, `roadmap_idea` set retroactively). Goal is `—` on purpose: no active goal has an outcome metric that new-project onboarding moves. Gap: consider a goal for first-session quality of a new project in a future fill session. Impact 3 is scored against no metric; Confidence 5: only a simulated interview so far, no live run with a pilot; Ease 5: one task. |
| 2026-12-04 | I41 | Registered after delivery (task fj-001, `roadmap_idea` set retroactively). G1: the graph report was the largest single context read seen in the biggest consumer, and rule 02 plus the commands lose their Graphify steps. Impact 5, Confidence 7: guard test and 600 tests pass, but no consumer has updated yet, so the saving is not measured. Ease 7: one task. |
| 2026-12-04 | I42 | Added from the pilot's view: keep the feature flow as is (branch, close the cycle, local merge into `develop`) and adopt PRs from the promotion onward. G4: Impact 3, because PRs on promotion do not reduce G4's conflict and duplicate-ID metrics directly. Confidence 3: an opinion with no evidence yet. Ease 5. ICE 45 (won't-do now) until a team uses the workflow. |
| 2026-12-04 | I39 | Epic fj-E01 created with 5 tasks (In Progress) |
| 2026-12-04 | I39 | Harvested task fj-002-task-new — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-007-epic-planning — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-003-task-start — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-004-task-close — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-005-task-ship — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-008-epic-execute — still In Progress (open tasks remain) |
| 2026-12-05 | I39 | Harvested task fj-006-lifecycle-docs-pass → Done |
| 2026-12-05 | — | Review (--review). Delivered since 2026-12-04: I39 through epic fj-E01 (fj-002, fj-003, fj-004, fj-005, fj-006, fj-007, fj-008), the first epic run end to end. No new goals or ideas. Counts unchanged: 42 ideas, 6 active goals (G7 Paused). |
| 2026-12-05 | I39 | Confidence 6→7 (ICE 168→196). Evidence: the verbs ran on their own deliveries. fj-006 went `task start` → `task review` → `task close` → `task ship` with exit 0 and ended on a clean `develop`. `test_lifecycle_docs.py` finds no mechanical git or status prose in the four delivery commands and three core skills, and the suite grew to 855 tests. The live runs caught two self-quoting marker bugs (fj-004 `task close`, fj-007 `epic status`, LEARN-010), which the fixes then cleared. Not higher: no consumer project has run the verbs yet, and the tool-call saving that motivated the idea has not been re-measured. Impact stays 7: plan, execute and harvest now leave every mechanical step to a script. Ease was 4 and the work took 7 tasks over two days, close to that estimate. |
| 2026-12-05 | I27 | Confidence 6→7 (ICE 168→196). The pending live run happened: fj-E01 was decomposed, re-run with `@grill-me` on 2026-12-05 to plan every open task, and `epic status` drove the ready list until the epic was `DONE`. Not higher: `/spine-execute <epic>` (fj-008) has not run unattended on a real epic yet, and only one epic exists. Impact stays 7. |
| 2026-12-05 | G2, G5 | Both stay Active. G2: the delivery commands now leave every mechanical step to a script, but "zero frontmatter/tag errors reaching harvest" is not measured, and `/spine-bootstrap`, `/spine-roadmap`, `/spine-commit` and `/spine-promote` still describe their git steps in prose; the "scripts/hooks" wording still waits for a goal edit. G5: I39 was the first large initiative delivered under an epic, but no other initiative has been run that way yet, and the review-load lever (I26, risk-proportional gate) is still a Candidate. Top Candidates: I17 252, I26 252, I24 216, I7 210, I18 210. |
| 2026-12-05 | v2.6 | Release table not edited in review mode: I27 and I39 are Done on `develop` and listed under README `Unreleased`; assigning them a release number is left to `/spine-promote`. |
| 2026-12-07 | G6, I43, I44 | Design session on central management (RFC-002, DEC 2026-12-07-supabase-memory-backend): single source in the database, agent and dashboard as writers, files stay the default backend, one central database. Added I43 (memory backend option) and I44 (usage collector) with provisional ICE; I43 Ease 2 because every memory operation gets a second implementation, Confidence 4 because plan-writing UX and migration are still open. I28, I30 and I31 are not re-scored yet: rescope them at the next `/spine-roadmap --review`. No implementation planned now. |
| 2026-12-07 | I45, I46, I47 | Added via --add-ideas after a discussion of the config-file idea (`docs/documentation/evolucao/novas-ideias.md`). Split into three ideas with different costs. I45: the language is how the agent talks to the pilot, not the memory language, so the bootstrap "English for all generated content" rule is untouched; `git config` gives global and local levels with no new file format; no goal fits, Impact 4 (every session, one person). I46 (G4): independent of any config file; Confidence 5 because Windows already runs vendor mode but no team has tried it on Linux/macOS. I47 (G4): only pays off once projects hold their own copy, so it depends on I46; the pilot decided a registered project cannot refuse `update --all` (safety skips for a dirty tree or another branch stay). Memory language in another language was not added. |
| 2026-12-07 | I45 | Planned as task fj-010-pilot-language (In Progress) |
| 2026-12-07 | I45 | Harvested task fj-010-pilot-language → Done |
| 2026-12-08 | I46 | Epic fj-E02 planned with 4 tasks (In Progress) |
| 2026-12-08 | I46 | Harvested task fj-011-vendor-default-install — still In Progress (open tasks remain) |
| 2026-12-08 | I46 | Harvested task fj-012-vendor-update-from-clone — still In Progress (open tasks remain) |
| 2026-12-08 | I46 | Harvested task fj-013-core-skill-default — still In Progress (open tasks remain) |
| 2026-12-08 | I46 | Harvested task fj-014-remove-copy-rsync-modes → Done |
