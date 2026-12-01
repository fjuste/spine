---
task_id: 031
title: Preflight sync check
goal: spine.py preflight fetches origin and reports ahead/behind of the current branch and the task base, and /spine-plan, /spine-execute and /spine-harvest run it first, so no command works on a stale base
status: DONE
tags:
  - area/workflow
  - area/tooling
  - type/feature
branch: feature/preflight-sync-check
base: develop
execution_skill: test-driven-development
roadmap_idea: I10
created_at: 2026-12-01
updated_at: 2026-12-01
completed_at: 2026-12-01
related_learnings: []
---

# 031-preflight-sync-check

## Discovery notes

- 2026-12-01 — Source: roadmap I10 (H3, RFC SPN-22-04). `@grill-me` skipped: the RFC already fixes the behaviour; the open points were settled by reading the repo. → no promotion
- **Scope cut (needs pilot approval at the gate):** I10 names a "prompt hook on `/spine-*`". The hook runtime is I12 (`spine.py hook <event>`), still a Candidate. This task ships the deterministic script and the command steps that call it. The hook becomes a thin wiring of `spine.py preflight` once I12 exists; no logic is duplicated.
- **Script language:** the RFC asked for `preflight.sh` plus PowerShell. Spine's scripts are stdlib-only Python (`spine.py`, `spine_validate.py`), so this is one subcommand, `spine.py preflight`, cross-platform by construction.
- **Already covered elsewhere:** the RFC's `.gitattributes merge=union` criterion shipped with the per-entry ledger (I25); it is out of scope here.
- **Overlap to remove:** `/spine-execute` step 2 spells out `git fetch` / `checkout develop` / `pull --ff-only` in prose. Preflight takes over the *check*; the checkout/pull/merge actions stay in the command because they change the tree.
- Reuse `read_git_state` and `_git` from `scripts/spine_cli/brief.py` (move to a shared module only if a third caller appears; otherwise import).

## Objective

Add `python3 .spine/scripts/spine.py preflight [--task PATH] [--project-root PATH] [--no-fetch]` (stdout only, writes nothing). It runs `git fetch origin` with a timeout, then reports:

- current branch and uncommitted change count;
- ahead/behind of the current branch against its upstream;
- ahead/behind of the current branch against `origin/<base>`, where `<base>` is the task `base` (default `develop`);
- when `--task` is given: the task `branch` against the current branch (on the task branch, on the base ready to create it, or elsewhere).

Exit codes: `0` clean, `1` blocked (the current branch is behind `origin/<base>` or its upstream: prints the `git pull --ff-only` instruction), `2` warn (no network or no `origin`, branch mismatch: the agent asks the pilot before continuing). `/spine-plan`, `/spine-execute` and `/spine-harvest` run it as their first step and obey the exit code.

## Inputs

- `scripts/spine.py`, `scripts/spine_cli/brief.py` (`read_git_state`, `_git`), `scripts/spine_cli/memory.py` (`read_frontmatter`).
- `commands/spine-plan.md`, `commands/spine-execute.md`, `commands/spine-harvest.md`.
- RFC SPN-22-04 (local, `docs/documentation/evolucao/files/RFC-001-tasks.md`).

## Expected Outputs

- `scripts/spine_cli/preflight.py` with `run_preflight(project_root, task, fetch)`; subcommand wired in `scripts/spine.py`.
- Step "Preflight" at the top of the three commands (exit-code contract; `/spine-execute` step 2 prose trimmed to the actions).
- `tests/unit/test_preflight.py` using temporary git repos with a local bare `origin`.
- README: one short section on `spine.py preflight`; AGENTS.md: one line in the command list.
- Roadmap: I10 `In Progress` at plan time, `Done` at harvest, with Review Log lines.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `preflight` on a branch level with `origin/develop` and its upstream exits 0 and prints branch, change count and `0 ahead / 0 behind` for both comparisons.
  - Test: temp repo + bare origin, no divergence → exit 0, output lines asserted.
- [ ] A current branch behind `origin/<base>` or its upstream exits 1 and prints `git pull --ff-only`.
  - Test: push a commit to origin from a second clone, run preflight in the first → exit 1, instruction present.
- [ ] A failed fetch (no `origin`, or an unreachable URL) exits 2 with an offline warning, and the local comparison still prints when `origin/*` refs exist.
  - Test: repo without remote → exit 2; repo with remote pointing to a missing path → exit 2.
- [ ] `--task PATH` reads `branch` and `base` from the frontmatter: another base changes the comparison ref; a current branch that differs from the task branch warns (exit 2) unless it is the base.
  - Test: task fixture with `base: release/x`; current branch `other` → exit 2 naming both branches.
- [ ] `--no-fetch` skips the network call (used by tests and offline pilots) and a non-git directory exits 2 with one clear line, never a traceback.
  - Test: monkeypatched `subprocess.run` records no `fetch`; plain tmp dir → exit 2.
- [ ] The three commands start with a Preflight step that runs the script and states the exit-code contract; a test asserts each file names `spine.py preflight` before its first other numbered step.
  - Test: parse `commands/spine-{plan,execute,harvest}.md`.
- [ ] `pytest tests/` passes and `spine_validate.py task` accepts this file.

## Test Strategy

- New: `tests/unit/test_preflight.py` (git fixtures built with `git init --bare` and two clones; no network). Command-contract test in the same file or `test_task_contract_alignment.py` style, whichever matches existing conventions.
- Run: `pytest -v tests/unit/test_preflight.py`, then `pytest tests/`.
- No UI/E2E, no Playwright.
- Manual: run `spine.py preflight --task docs/memory/active_tasks/031-preflight-sync-check.md` on the Spine repo, online and with the network off.

## Implementation Plan

### Task 1: Core checks (criteria 1–3, 5)
**Files:** `scripts/spine_cli/preflight.py`, `scripts/spine.py`, `tests/unit/test_preflight.py`
**Step 1:** Write the failing tests for clean, behind and offline cases.
**Step 2:** Implement fetch (timeout constant), ahead/behind via `git rev-list --left-right --count`, exit-code mapping.
**Step 3:** Wire the subcommand; `--no-fetch`; non-git handling.

### Task 2: Task awareness (criterion 4)
**Files:** `scripts/spine_cli/preflight.py`, `tests/unit/test_preflight.py`
**Step 1:** Failing test for `--task` base and branch mismatch.
**Step 2:** Read frontmatter with `read_frontmatter`; compare.

### Task 3: Command wiring and docs (criteria 6–7)
**Files:** `commands/spine-plan.md`, `commands/spine-execute.md`, `commands/spine-harvest.md`, `README.md`, `AGENTS.md`
**Step 1:** Failing contract test over the three commands.
**Step 2:** Add the Preflight step; trim the duplicated fetch prose in `/spine-execute`.
**Step 3:** README section, AGENTS.md line; run the full suite.

## Execution notes

- 2026-12-01 — decision — Preflight is added as step `0.` in the three commands instead of renumbering: other text refers to steps by number (`step 5.1`, `step 3.6`, `step 5 checklist`). → no promotion
- 2026-12-01 — decision — A feature branch behind `origin/<base>` exits 1 with `git merge origin/<base>` (the RFC says a branch behind the base aborts); on the base branch the instruction is `git pull --ff-only origin <base>`. → no promotion
- 2026-12-01 — environment — Local `develop` is 14 commits ahead of `origin/develop` (unpushed), so the real-repo run reports `14 ahead / 0 behind`; not related to this task. → no promotion
- 2026-12-01 — out-of-scope — `brief.py` keeps its private `_git` helper; `preflight.py` has its own `_git` (needs a timeout and the full result). Merging them waits for a third caller. → Known Opportunities

## Execution evidence

**Tests executed:** `pytest -v tests/unit/test_preflight.py`; `pytest tests/`; `python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/031-preflight-sync-check.md`
**Test results:** 13 new tests pass (10 preflight behaviours, 3 command-wiring checks); full suite 470 passed.
**Manual / external evidence:** 2026-12-01, branch `feature/preflight-sync-check`, `python3 scripts/spine.py preflight --task <this task>` on the Spine repo: online exit 0 (fetch ok); `--no-fetch` exit 0; `GIT_SSH_COMMAND=false` (fetch fails) exit 2 with the offline warning. Raw output stayed in the terminal.

## Delivery summary

`spine.py preflight` delivered with the exit-code contract (0 clean, 1 behind, 2 warn) and step 0 in `/spine-plan`, `/spine-execute` and `/spine-harvest`. Evidence: `pytest tests/` 470 passed (13 new tests); manual runs online, with `--no-fetch` and with a failed fetch on the Spine repo. Notes promoted: two `decision` notes and the `environment` note → no promotion; the `out-of-scope` note → product-context Known Opportunities. No learning or decision entry. The prompt hook of I10 is left to I12.
