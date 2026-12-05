---
description: Turn one roadmap Idea Bank item into an epic file and plan every task of it behind one approval gate; a re-run plans the tasks still unplanned
agent: spine-deep
subagent: false
model-tier: deep
variant: high
---

> Model tier: `deep` (Opus-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-epic <I-id | epic_id> [briefing]

Act as a Senior Software Architect. Break **one** Idea Bank item into an epic and **plan every task of it**. Planning is the interactive half: expect discovery questions task by task. The pilot approves the whole planned epic once, at the final gate; execution is the unattended half and runs afterwards without questions.

**Precondition:** `.spine` symlink present and `python3 .spine/scripts/spine.py install` completed. Validators and the epic CLI live at `.spine/scripts/` (Python 3.9+; on Windows use `py -3` or `python` when `python3` is unavailable).

**Model:** Goal → Epic → Task. The epic file holds the goal, acceptance criteria and decomposition rationale. It never lists tasks and never stores a status. Each task names its epic (`epic:`) and its dependencies (`depends_on:`) in its own frontmatter; `spine.py epic status` derives status, the ready list and the `Unplanned` tasks (the state lives in the task files, so an interrupted run resumes by running the command again). Spec: `02-memory-bank.md` § Epics.

0. **Preflight (mandatory):** From the project root run `python3 .spine/scripts/spine.py preflight` and obey its exit code before anything else.
   - `0`: continue.
   - `1` (blocked: the branch is behind its upstream or `origin/<base>`): **STOP**, show the printed instruction (`git pull --ff-only` or `git merge origin/<base>`), run it only with the user's go-ahead, then run preflight again.
   - `2` (warn: offline, no `origin`, or the current branch is not the base branch): show the `WARN:` lines and ask the user whether to continue; do not continue without an answer.
   - If the command is missing (older `.spine`), suggest `python3 .spine/scripts/spine.py update` and continue after the user confirms.
1. **Select the epic or the idea:** `$ARGUMENTS` must name one Idea Bank ID (`I\d+`) present in `docs/memory/ledger/roadmap.md`, or one epic ID (`<prefix>-E<NN>`, e.g. `fj-E01`). Never fuzzy-match by title.
   - No ID, or several: ask which one; do not guess.
   - An epic ID with no file in `docs/memory/epics/`: stop with the message `epic <epic_id> not found` (an unknown epic).
   - The row is `Done`: stop and say so.
   - An epic file in `docs/memory/epics/` already carries `roadmap_idea: I<n>` (or the epic ID was given): this is a **re-run**. Do not create anything new for the epic. Run `python3 .spine/scripts/spine.py epic status <epic_id>` and read its `Unplanned (n): <ids>` line.
     - `Unplanned` lists tasks: skip steps 2–4 and go to step 5 for **exactly those tasks**, in dependency order. Tasks that are already planned stay untouched. This covers an epic written with stubs and a planning session that stopped midway.
     - Nothing is unplanned (`Unplanned (0): -`): say so, show the `epic status` output and point at execution (`/spine-execute`); change nothing.
2. **Discovery (`@grill-me`):** Run `@grill-me` unless `$ARGUMENTS` contains `skip discovery`, `no grill` or `direct plan`. Aim it at the decomposition: what the idea must deliver, the smallest deliverable slices, which slices can run in parallel, what forces an order, what is out of scope. One question at a time, with a recommended answer; explore the code before asking what the code can answer.
   - Read the Core SYNC digest, `domain-glossary.md`, `system-patterns.md` and `ledger/decisions/INDEX.md`; promote terms and decisions per the skill.
   - Do not write any file until discovery is complete or skipped.
3. **Epic file:** Run `python3 .spine/scripts/spine.py epic next-id` and use the printed `<prefix>-E<NN>` as `epic_id` (e.g. `fj-E01`). If it exits 1, show its message (`git config spine.prefix <xx>`) and stop. Copy `docs/memory/epics/_epic-template.md` to `docs/memory/epics/<epic_id>-<descriptive-name>.md` and fill it:
   - Frontmatter: `epic_id`, `title`, `goal`, `roadmap_idea: I<n>`, `tags` (1–5 per `docs/governance/memory-tags-policy.md`), `created_at`, `updated_at` (today).
   - Body: `## Goal`, `## Acceptance Criteria` (observable results that prove the epic done), `## Decomposition rationale`, `## Out of scope`. No task list and no status.
4. **Decompose:** Choose 3–7 tasks. Each is one deliverable small enough for a single plan (≤ 7 acceptance criteria, at most 2 execution skills, one domain). Declare a dependency only when the task needs another task's output; leave independent tasks without `depends_on` so they can run in parallel. Fewer than 3 or more than 7 tasks: say so and propose merging or splitting the epic.
5. **Create and plan every task, in dependency order** (a task before the tasks that depend on it, so every `depends_on` names an ID that already exists). Finish one task file completely before starting the next, so later plans can name the inputs and outputs of earlier ones. For each task:
   - **Create it with the verb** (new epic only; a re-run skips this, the file exists): one call per task, each finished before the next so IDs never collide:

     ```bash
     python3 .spine/scripts/spine.py task new <descriptive-name> --title "<title>" --goal "<one-sentence outcome>" --tags <tag1,tag2> --epic <epic_id> [--depends-on <task_id>,<task_id>]
     ```

     The verb allocates the ID (`<prefix>-NNN`) and writes `docs/memory/active_tasks/<task_id>-<descriptive-name>.md` from the template: `status: PLANNING`, `branch: feature/<task_id>-<descriptive-name>`, `base: develop`, `epic`, `depends_on` (`[]` when none), the epic's `roadmap_idea` (so `/spine-harvest` marks the idea `Done` when the last open linked task is harvested) and today's dates. It never touches `roadmap.md`: the approval gate below updates the Idea Bank once. Re-running with the same name reuses the file.
     - `--tags`: 1–5 per `docs/governance/memory-tags-policy.md`. `--depends-on`: only task IDs already created in this run or existing in the epic.
     - Exit `0`: continue. Exit `1` (blocked, nothing written): show the `BLOCKED:` line and stop until it is fixed. Exit `2`: show the `WARN:` lines and continue.
     - Script missing (older `.spine` without `task new`): **stop** and suggest `python3 .spine/scripts/spine.py update`; never hand-write the skeleton or the ID.
   - **Then run the `/spine-plan` procedure on the file** (read `commands/spine-plan.md`: steps 1–3 and 5–8) until the task is complete. The epic already did what that command repeats per task, so this run **skips** its preflight (step 0, done above), its task-file creation and Idea Bank update (the verb and the final gate own them) and its approval gate (step 9: no approval gate per task; the only gate is the final one on the epic). The work is split in two halves, so the main session stays small however many tasks the epic has:
     1. **Discovery, in the main session (`@grill-me`)**, with the triggers of `/spine-plan` step 1. Only the main session talks to the pilot: it may ask questions, one at a time with a recommended answer, and writes the outcome to the task's `## Discovery notes` before the plan is written, so the answers reach the subagent through the task file. `skip discovery`, `no grill` or `direct plan` in `$ARGUMENTS` skips it for every task of the epic. A question the epic's own discovery or the code already answers is not asked again.
     2. **Plan writing, in a fresh subagent per task.** Launch one fresh subagent (no conversation history) with a brief that gives paths, not conversation: the epic file, this task file, the files of the earlier tasks of the epic (its `depends_on` and the tasks planned before it in this run). The subagent reads them from disk and runs on this task file only:
        - **`@writing-plans`** fills the template sections (`## Objective`, `## Inputs`, `## Expected Outputs`, `## Acceptance Criteria (verifiable, TDD-ready)`, `## Test Strategy`, and `## Implementation Plan` when the task has more than 3 acceptance criteria), naming the files and artifacts earlier tasks produce when this one consumes them, so later plans build on what the earlier ones wrote.
        - **Execution skill** (`/spine-plan` step 3): set `execution_skill` in the frontmatter; refine `goal` and `tags` when planning changed them. Keep `task_id`, `epic`, `depends_on` and `roadmap_idea` as they are.
        - **Scope check** (`/spine-plan` step 6), then the **Test Strategy** with its command and **contract validation**: `python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/<task_id>-<name>.md` until it exits 0.
        - It never asks the pilot anything, writes no file but this task file (never `roadmap.md`, `progress.md`, the epic or another task) and returns a report of at most 10 lines: task ID, number of acceptance criteria, execution skill, validator result, scope check result and any open point for the pilot.
     3. **Wait for the subagent to finish before the next task**, then check its report: the validator exited 0 and `python3 .spine/scripts/spine.py epic status <epic_id>` no longer lists the task as `Unplanned`; otherwise launch a fresh subagent for the same task with what is missing. Open points from the report go to the pilot now, from the main session.
     4. **Scope check failure:** more than 7 acceptance criteria, more than 2 execution skills or more than one domain means the task is too large for one plan. The subagent reports it and does not split anything. Splitting or merging a task changes the epic, so the main session **returns to step 4 (decomposition)**, presents the finding to the pilot, and lets the pilot decide the new decomposition before planning goes on. Rerun from there for the tasks the change touches.
     - **Host without subagents:** run the same steps inline, in the same order, one task at a time.
6. **Validate (mandatory):** From the project root, always execute the validators; never skip them because file search did not find the script (`.spine` is gitignored in consumer projects).

   ```bash
   python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/<task_id>-<name>.md   # every task of the epic
   python3 .spine/scripts/spine_validate.py epic docs/memory/epics/<epic_id>-<name>.md
   python3 .spine/scripts/spine.py epic status <epic_id>
   ```

   - On any failure (contract error, dependency cycle, unknown `depends_on`), fix the files and re-run until all exit 0. Do not open the approval gate while validation fails.
   - `epic status` must end with `Unplanned (0): -`. A task still listed means its plan is incomplete: go back to step 5 for it.
   - If a script is missing, stop and ask the user to run `python3 .spine/scripts/spine.py update`, then retry.
7. **Approval gate (once, on the planned epic):** Present the epic goal and acceptance criteria, then a table of every task (ID, title, `depends_on`, number of acceptance criteria), the waves (the groups of tasks that can run in parallel, each wave unblocked by the one before) and the **ready** list from `epic status`. Include any `WARNING:` lines. Stop and ask: "Epic <epic_id> planned with N tasks. Approve the plans?"
   - Changes requested: edit the files, re-run step 6, ask again.
   - Rejected on a new epic: remove the epic file and the task files this run created, and leave the Idea Bank untouched. Rejected on a re-run: keep the files and ask what to change.
   - Approved: do the following, in order.
     1. Set the Idea Bank row's `Status` to `In Progress` (unless already `In Progress` or `Done`), update roadmap frontmatter `last_updated` (today) and append one Review Log line when the row changed: `YYYY-MM-DD | I<n> | Epic <epic_id> planned with N tasks (In Progress)`. Do **not** change ICE, Confidence, Impact or Goals, and invent no idea rows.
     2. In the `docs/memory/ledger/progress.md` frontmatter replace `next_step` with `Execute epic <epic_id> — <title>` (every task is planned: `/spine-execute` runs the whole epic), `next_command` with `/spine-execute @docs/memory/epics/<epic_id>-<name>.md` (the epic file), and `next_alternatives` with single ready tasks as `/spine-execute @docs/memory/active_tasks/<ready id>-<name>.md` lines (YAML list, at most 3, may be `[]`).
8. **Restrictions:**
   - Write epic and task files only. Never write code; never create a branch (`/spine-execute` creates it); never commit (suggest `/spine-commit`).
   - Orchestrating agents, worktrees and parallel execution are out of scope: this command produces the planned graph and the ready list that `/spine-execute` will read.
   - A planned task is never rewritten by a re-run; to change one, edit it or run `/spine-plan` on that file.
   - Record decisions taken during discovery in the epic's `## Decomposition rationale` (epic level) or the task's `## Discovery notes`; promote a lasting architectural decision to `ledger/decisions/` only when the user asks.
