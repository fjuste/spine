---
id: 2026-12-04-lifecycle-scripts-replace-agent-hooks
date: 2026-12-04
title: Lifecycle scripts called by the commands replace agent hooks
summary: Mechanical plan/execute/harvest steps become four coarse scripts (task new/start/close/ship) the commands call; agent hooks are retired, git pre-commit stays.
tags:
  - area/workflow
  - type/feature
task:
superseded_by:
---

**Context:** Goal G2 (deterministic automation) asked for mechanical steps to run as scripts or hooks instead of prompt prose. Several steps of `/spine-plan`, `/spine-execute` and `/spine-harvest` are still done by the model: creating the task file, switching status and dates, preparing the branch, the delivery skeleton, `git mv`, the Idea Bank row, and the commit, merge and cleanup of the harvest. A grill-me session reviewed them against the real sessions of the largest consumer project and against the hook proposals (H1-H5, roadmap I9, I11, I12, I13, I20).

**Decision:**
1. **Four coarse scripts, one per lifecycle moment:** `spine.py task new` (task file from the template, slug, branch, dates, Idea Bank linkage), `task start` (branch setup, `IN_PROGRESS`, execution sections), `task close` (Completion Gate, `DONE`, `completed_at`, `git mv`, delivery skeleton, Idea Bank row, indexes, validation) and `task ship` (commit, local merge into `develop`, branch cleanup). The model only fills semantic fields: the plan, the delivery text, learnings, decisions, the commit message.
2. **Mechanical first in harvest:** `task close` writes the skeleton at its final place with `[Fill in …]` markers (the existing placeholder convention), the model fills them, and `task ship` refuses while a marker or a validator error remains. Learning and decision entries stay model-written from the folder templates.
3. **Failure policy:** each verb checks preconditions first, is idempotent and resumable (re-running continues), has no rollback (git is the rollback), prints a short report, accepts `--dry-run` and uses the `preflight` exit codes (0 ok, 1 blocked, 2 warn). Never: push, `--force`, `--no-verify`, delete an unmerged branch, resolve conflicts. **Remote sync:** `task start` absorbs the pull of `/spine-execute` (`git fetch`, then `git pull --ff-only origin develop`, then the branch); `task ship` fetches again before the merge. A `develop` that is only behind is fast-forwarded; a feature branch behind `origin/develop` stops with code 1 (merge `develop` into the branch and re-run the tests); a `develop` that diverged from `origin/develop` stops with code 1 and prints `git merge origin/develop` for the pilot to choose merge or rebase. Pulls are always `--ff-only`, so no merge commit is created behind the pilot's back; `task new` keeps the blocking preflight.
4. **Commands trigger the scripts, not agent hooks.** The git `pre-commit` check stays as the agent-neutral safety net. Roadmap ideas I9, I11, I12, I13 and I20 are retired.
5. **No prose fallback:** a command whose script is missing (older `.spine`) stops and suggests `spine.py update`; the mechanical prose leaves the procedures, which also shrinks them.
6. **Round 1 scope:** only `/spine-plan`, `/spine-execute` and `/spine-harvest`. `/spine-commit` and `/spine-promote` stay as they are. `ship` keeps the local merge into `develop` after the cycle closes; PR-based review belongs to the later promotion from `develop` (a separate idea).

**Why:**
- The mechanical bookkeeping is a small share of text volume but a noticeable share of tool calls, so the gain is fewer round trips, which favors coarse scripts over many fine helpers.
- The real pain is both turns and consistency: forgotten dates, status out of sync, wrong roadmap rows. Scripts make those deterministic, and `spine_validate.py` is the judge of the result.
- Agent hooks need adapters for four agents with different schemas and reported reliability gaps, to save about one call per session; the commands already reach the same scripts agent-neutrally.
- Keeping prose as a fallback would duplicate every step in two forms that can drift apart.

**Alternatives considered:** Fine-grained helpers called step by step (same number of calls). Agent hooks with a `spine.py hook` runtime (maintenance for four agents; hooks never gate anyway). Transactional scripts with automatic undo (git resets destroy work and clash with the no-force rule). Keeping the prose as a fallback for older `.spine` (two versions of every step). Including `/spine-commit` and `/spine-promote` now (low volume; a cascade push is the operation where a human should stay in the loop).

**Consequences:** A divergence with `origin/develop` costs one manual step, which is the moment to see what arrived. Commands need a minimum `.spine` version, so consumers must `update` before using the new commands. The model must still call the script; the `pre-commit` check and the `ship` gate catch what it leaves out. The `/spine-plan`, `/spine-execute` and `/spine-harvest` procedures shrink. PR-based promotion, a `commit-context` helper and the team flow after `develop` remain open as separate ideas.
