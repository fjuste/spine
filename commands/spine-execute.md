---
description: Execute the active task with implementation, validation, and status updates in the memory-bank
agent: spine-standard
subagent: false
model-tier: standard
---

> Model tier: `standard` (Sonnet-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-execute <plan_file_path>
Act as a Software Engineer focused on rigorous implementation.

0. **Start (mandatory):** From the project root run `python3 .spine/scripts/spine.py task start <plan_file_path>` and obey its exit code before anything else. It validates the task file (under `docs/memory/active_tasks/`, `spine_validate.py task` clean, `base` is `develop`, `branch` is `feature/<task_id>-<name>`, `status` is `PLANNING` or `IN_PROGRESS`), fetches `origin`, fast-forwards `develop`, creates or switches to the task `branch` (merging `develop` into an existing one), sets `status: IN_PROGRESS` with `updated_at` and adds the `## Execution notes` and `## Execution evidence` headings when missing. It never pushes.
   - `0`: continue.
   - `1` (blocked): **STOP**. Show the `BLOCKED:` lines and the command they print (a merge of `develop`, `/spine-commit`, a plan fix); run it only with the user's go-ahead, then run `task start` again.
   - `2` (warn: offline, or uncommitted work on the task branch): show the `WARN:` lines and continue without asking.
   - If the script is missing (older `.spine`), **STOP** and suggest `python3 .spine/scripts/spine.py update`; do not replace it with manual git steps.
1. **Context Reading:** Read the selected active task mandatorily:
   - YAML frontmatter (`goal`, `tags`, `execution_skill`, …)
   - `## Acceptance Criteria`, `## Test Strategy`
   - `## Implementation Plan` when present — use Task/Step blocks as the execution checklist (batch via `@executing-plans`)
   - If Implementation Plan is **missing** and there are **>3** acceptance criteria, stop and ask to extend the plan or proceed criterion-by-criterion
   - `## Execution notes` and `## Execution evidence` when present — when resuming, continue from the latest `resume` entry recorded there
2. **Execution Skill Selection:**
   - Use the skill specified in frontmatter `execution_skill` (fallback: legacy `Suggested execution skill` field).
   - If no skill is specified, default to `@executing-plans`.
   - Respect `docs/governance/skills-policy.md` to validate allowlist/trial and per-project skill limits.
   - For UI/E2E with Playwright, follow the decision defined in the active task:
     - keep `playwright-cli` for short/interactive tasks;
     - use `playwright-skill` only for multi-step flows, multiple validations, and re-runnable scripts.
   - Do not switch from `playwright-cli` to `playwright-skill` (or vice versa) without recording an objective justification in the active task.
3. **Atomic Implementation:** Implement the required code by following `docs/memory/global/system-patterns.md` and the active task guidelines.
3.5. **Execution Notes (continuous):** Append to `## Execution notes` in the task file when it happens — right after the fact, not in a batch at the end of execution. Entries are dated (`- YYYY-MM-DD — <type> — …`) and append-only: never rewrite or delete earlier entries.
   - `deviation` — what changed relative to the plan and why. If the change **contradicts** the plan (acceptance criteria, scope, or approach), record it and **STOP** for the human before continuing.
   - `incident` — symptom, root cause, fix.
   - `rework` — what was redone and why.
   - `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry; harvest decides).
   - `out-of-scope` — improvement found and not done (see step 6).
   - `environment` — fact discovered about infrastructure or an external service.
   - `resume` — resume point; see next bullet.
   - If execution stops midway (blocker, end of session, user interruption), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from. Keep `status: IN_PROGRESS`.
   - When execution finishes with nothing to record, the section holds a single line: `No deviations from plan.`
   - Never paste secrets, tokens, keys, or credentials in notes or evidence.
4. **Validation Cycle:**
   - Run the test command defined in the active task.
   - If it fails, analyze the error and fix the code (not the test, unless the test is logically wrong).
   - Repeat until all tests pass.
5. **Execution evidence:** Before the gate, fill `## Execution evidence`: **Tests executed** (commands) and **Test results** (summary). Add **Manual / external evidence** for any manual or external run: who ran it, when, commit/branch, command, short summary, and where the raw output lives (path or link — not pasted inline).
6. **Restriction:** Do not perform refactors outside the active task scope. If you find a necessary improvement, record it in `## Execution notes` as an `out-of-scope` entry (what, where, why it matters) and do not implement it.
7. **Completion Gate (mandatory):** Run `python3 .spine/scripts/spine.py task review <plan_file_path>` before sending the final execution response. It checks the gate and, only when it passes, sets `status: REVIEW` with `updated_at`.
   - The gate passes only if:
     - `## Execution notes` is filled — at least one dated entry, or the single line `No deviations from plan.`
     - `## Execution evidence` contains a `Tests executed` list and a `Test results` summary.
   - Exit `1` (blocked): it names what is missing. Fill the task file, run it again, and do not complete until it exits `0`.
   - If the script is missing, **STOP** and suggest `python3 .spine/scripts/spine.py update`.
