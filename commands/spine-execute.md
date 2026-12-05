---
description: Execute the active task with implementation, validation, and status updates in the memory-bank
agent: spine-standard
subagent: false
model-tier: standard
---

> Model tier: `standard` (Sonnet-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-execute <plan_file_path>
Act as a Software Engineer focused on rigorous implementation.

**Input:** a task file runs the steps below (single-task mode); an epic (`docs/memory/epics/<epic_id>-<name>.md` or the bare `<epic_id>`) runs the loop in the Epic mode section at the end of this file.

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

## Epic mode

`/spine-execute <plan_file_path | epic>` runs in **single-task mode** (steps 0 to 7 above, unchanged) when the argument is a task file, and in **epic mode** when it names an epic. Epic mode is the unattended half of the epic flow: every question was asked in `/spine-epic`, so the loop never asks the pilot anything. It runs the ready tasks one after another, one fresh subagent each, and every task ends committed and merged into `develop`. Anything that needs a human goes into the final report.

1. **Detect the input:** an argument under `docs/memory/epics/<epic_id>-<name>.md`, or a bare epic ID (`<prefix>-E<NN>`, e.g. `fj-E01`, resolved to its file in `docs/memory/epics/`), is epic mode. An argument under `docs/memory/active_tasks/` is a task file: use single-task mode. An epic ID with no file stops with `epic <epic_id> not found`. Never fuzzy-match by title.
2. **Preflight (once):** From the project root run `python3 .spine/scripts/spine.py preflight` and obey its exit code before anything else; the loop does not run it again.
   - `0`: continue. `2` (warn: offline, no `origin`, or the current branch is not `develop`): show the `WARN:` lines and continue.
   - `1` (blocked: behind its upstream or `origin/develop`): **STOP** and show the printed instruction.
3. **Gate on the epic status:** run `python3 .spine/scripts/spine.py epic status <epic_id>`.
   - `Unplanned (n)` lists tasks (n > 0): **STOP**, show them and suggest `/spine-epic <epic_id>` to finish the planning. An epic with an unplanned task never starts.
   - The status is `DONE`: say so and stop; there is nothing to run.
   - Nothing is ready and the epic is not `DONE`: **STOP** and show the blocked graph, each blocked task with the dependencies it waits on, and the `IN_PROGRESS` task to resume, if any.
4. **Loop over the ready list:** take the ready tasks in dependency order (the order `epic status` prints them), sequentially: one task at a time, never two in parallel, because there is one working tree and `progress.md`, `roadmap.md` and the ledger have one writer at a time. Launch **one fresh subagent per task** (no conversation history). The brief gives paths and procedures, not conversation: the epic file, the task file, and this command and `commands/spine-harvest.md`. The subagent:
   1. runs the refresh check (step 6) when the task has `depends_on`;
   2. runs the single-task procedure above on the task file, through `task start` (step 0), the implementation, the validation cycle and the completion gate (`task review`);
   3. then runs `/spine-harvest` on the task file, Parts A and B, through `task close` and `task ship`, so the task is committed and merged into `develop`;
   4. returns a report of at most 10 lines: task ID, outcome (`DONE` or failed), tests run and result, the delivery entry path, notes and anything that needs a human.
   - **Host without subagents:** run the same procedure inline, one task at a time, in the same order.
5. **Check the state between tasks:** wait for the subagent, then, before the next task, run `python3 .spine/scripts/spine.py epic status <epic_id>` and `git status --short`. Continue only when the task shows as done, `develop` is checked out and the tree is clean; otherwise treat it as a failure (step 7). Then take the next ready task, because finishing one can unblock others.
6. **Refresh check (tasks with `depends_on`):** plans were written before the earlier tasks ran. Before a task starts, its subagent reads the `## Delivery summary` of each dependency in `docs/memory/completed_tasks/` and compares it with the task's `## Inputs`, `## Expected Outputs` and `## Implementation Plan`.
   - A small mismatch (a file renamed, a function name, a path): fix it in the task file and append a `deviation` note.
   - A change that would contradict the acceptance criteria, the scope or the approach: append the `deviation` note, record why the plan no longer holds and **stop the run** (step 7).
7. **Stop at the first failure:** red tests after the validation cycle, a contradicting deviation, a blocking preflight, a failed `task start`, `task close` or `task ship`, a merge problem, or a git hook rejection. The loop stops there and:
   - leaves the failing task `IN_PROGRESS` with a `resume` note (last completed step, next step, the blocker);
   - never pushes (never `git push`), never forces anything and never bypasses a hook (`--no-verify`): fix the cause and commit again, or leave it for the pilot;
   - starts no further task.
   - Re-running `/spine-execute` on the same epic skips the tasks that are `DONE` and resumes the `IN_PROGRESS` one from its `resume` note.
8. **Final report:** show the epic status, then three lists: **done** (task ID, title, delivery entry), **failed** (the failing task and the blocker, with the resume point) and **blocked** (tasks still waiting on dependencies). Add everything that needs a human: open points from the subagent reports, `deviation` notes, decisions not promoted, `WARN:` lines. When the epic is `DONE`, suggest `/spine-roadmap --review` for the ICE re-score; the push to `origin` stays with the pilot.
