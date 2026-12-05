---
description: Turn one roadmap Idea Bank item into an epic file plus linked PLANNING task stubs
agent: spine-deep
subagent: false
model-tier: deep
variant: high
---

> Model tier: `deep` (Opus-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-epic <I-id> [briefing]

Act as a Senior Software Architect. Break **one** Idea Bank item into an epic and its task stubs. The human approves the scope once, at the epic gate; `/spine-plan` then refines each stub just before it runs.

**Precondition:** `.spine` symlink present and `python3 .spine/scripts/spine.py install` completed. Validators and the epic CLI live at `.spine/scripts/` (Python 3.9+; on Windows use `py -3` or `python` when `python3` is unavailable).

**Model:** Goal → Epic → Task. The epic file holds the goal, acceptance criteria and decomposition rationale. It never lists tasks and never stores a status. Each stub names its epic (`epic:`) and its dependencies (`depends_on:`) in its own frontmatter; `spine.py epic status` derives status and the ready list. Spec: `02-memory-bank.md` § Epics.

0. **Preflight (mandatory):** From the project root run `python3 .spine/scripts/spine.py preflight` and obey its exit code before anything else.
   - `0`: continue.
   - `1` (blocked: the branch is behind its upstream or `origin/<base>`): **STOP**, show the printed instruction (`git pull --ff-only` or `git merge origin/<base>`), run it only with the user's go-ahead, then run preflight again.
   - `2` (warn: offline, no `origin`, or the current branch is not the base branch): show the `WARN:` lines and ask the user whether to continue; do not continue without an answer.
   - If the command is missing (older `.spine`), suggest `python3 .spine/scripts/spine.py update` and continue after the user confirms.
1. **Select the idea:** `$ARGUMENTS` must name one Idea Bank ID (`I\d+`) present in `docs/memory/ledger/roadmap.md`. Never fuzzy-match by title.
   - No ID, or several: ask which one; do not guess.
   - The row is `Done`: stop and say so.
   - An epic file in `docs/memory/epics/` already carries `roadmap_idea: I<n>`: stop, show `python3 .spine/scripts/spine.py epic status <epic_id>` and ask whether to continue that epic instead.
2. **Discovery (`@grill-me`):** Run `@grill-me` unless `$ARGUMENTS` contains `skip discovery`, `no grill` or `direct plan`. Aim it at the decomposition: what the idea must deliver, the smallest deliverable slices, which slices can run in parallel, what forces an order, what is out of scope. One question at a time, with a recommended answer; explore the code before asking what the code can answer.
   - Read the Core SYNC digest, `domain-glossary.md`, `system-patterns.md` and `ledger/decisions/INDEX.md`; promote terms and decisions per the skill.
   - Do not write any file until discovery is complete or skipped.
3. **Epic file:** Run `python3 .spine/scripts/spine.py epic next-id` and use the printed `<prefix>-E<NN>` as `epic_id` (e.g. `fj-E01`). If it exits 1, show its message (`git config spine.prefix <xx>`) and stop. Copy `docs/memory/epics/_epic-template.md` to `docs/memory/epics/<epic_id>-<descriptive-name>.md` and fill it:
   - Frontmatter: `epic_id`, `title`, `goal`, `roadmap_idea: I<n>`, `tags` (1–5 per `docs/governance/memory-tags-policy.md`), `created_at`, `updated_at` (today).
   - Body: `## Goal`, `## Acceptance Criteria` (observable results that prove the epic done), `## Decomposition rationale`, `## Out of scope`. No task list and no status.
4. **Decompose:** Choose 3–7 tasks. Each is one deliverable small enough for a single `/spine-plan` (≤ 7 acceptance criteria, at most 2 execution skills, one domain). Declare a dependency only when the task needs another task's output; leave independent tasks without `depends_on` so they can run in parallel. Fewer than 3 or more than 7 tasks: say so and propose merging or splitting the epic.
5. **Write the stubs, in dependency order** (a task before the tasks that depend on it), so every `depends_on` names an ID that already exists. For each stub:
   - **Create it with the verb:** one call per stub, each finished before the next so IDs never collide:

     ```bash
     python3 .spine/scripts/spine.py task new <descriptive-name> --title "<title>" --goal "<one-sentence outcome>" --tags <tag1,tag2> --epic <epic_id> [--depends-on <task_id>,<task_id>]
     ```

     The verb allocates the ID (`<prefix>-NNN`) and writes `docs/memory/active_tasks/<task_id>-<descriptive-name>.md` from the template: `status: PLANNING`, `branch: feature/<task_id>-<descriptive-name>`, `base: develop`, `epic`, `depends_on` (`[]` when none), the epic's `roadmap_idea` (so `/spine-harvest` marks the idea `Done` when the last open linked task is harvested) and today's dates. It never touches `roadmap.md`: the approval gate below updates the Idea Bank once. Re-running with the same name reuses the file.
     - `--tags`: 1–5 per `docs/governance/memory-tags-policy.md`. `--depends-on`: only task IDs already created in this run.
     - Exit `0`: continue. Exit `1` (blocked, nothing written): show the `BLOCKED:` line and stop until it is fixed. Exit `2`: show the `WARN:` lines and continue.
     - Script missing (older `.spine` without `task new`): **stop** and suggest `python3 .spine/scripts/spine.py update`; never hand-write the skeleton or the ID.
   - **Then fill the stub:** set `execution_skill`, and write `## Objective` and `## Acceptance Criteria (verifiable, TDD-ready)` with draft criteria. Add a one-line note under the title saying the file is a stub for `/spine-plan` to refine. Leave `## Implementation Plan` out: that is `/spine-plan`'s job.
6. **Validate (mandatory):** From the project root, always execute the validators; never skip them because file search did not find the script (`.spine` is gitignored in consumer projects).

   ```bash
   python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/<task_id>-<name>.md   # every stub
   python3 .spine/scripts/spine_validate.py epic docs/memory/epics/<epic_id>-<name>.md
   python3 .spine/scripts/spine.py epic status <epic_id>
   ```

   - On any failure (contract error, dependency cycle, unknown `depends_on`), fix the files and re-run until all exit 0. Do not open the approval gate while validation fails.
   - If a script is missing, stop and ask the user to run `python3 .spine/scripts/spine.py update`, then retry.
7. **Approval gate (once, on the epic):** Present the epic goal and acceptance criteria, then a table of the stubs (ID, title, `depends_on`), the groups that can run in parallel, and the **ready** list from `epic status`. Include any `WARNING:` lines. Stop and ask: "Epic <epic_id> created with N task stubs. Approve the scope?"
   - Changes requested: edit the files, re-run step 6, ask again.
   - Rejected: remove the epic file and the stubs this run created, and leave the Idea Bank untouched.
   - Approved: do the following, in order.
     1. Set the Idea Bank row's `Status` to `In Progress` (unless already `Done`), update roadmap frontmatter `last_updated` (today) and append one Review Log line: `YYYY-MM-DD | I<n> | Epic <epic_id> created with N tasks (In Progress)`. Do **not** change ICE, Confidence, Impact or Goals, and invent no idea rows.
     2. In the `docs/memory/ledger/progress.md` frontmatter replace `next_step` with `Plan task <first ready id> — <title>`, `next_command` with `/spine-plan @docs/memory/active_tasks/<first ready id>-<name>.md`, and `next_alternatives` with the other ready stubs as `/spine-plan @…` lines (YAML list, at most 3, may be `[]`).
8. **Restrictions:**
   - Write stubs only. Never write a full plan, an `## Implementation Plan`, or code; never create a branch (`/spine-execute` creates it); never commit (suggest `/spine-commit`).
   - Orchestrating agents, worktrees and parallel execution are out of scope: this command produces the graph and the ready list that they will read.
   - Record decisions taken during discovery in the epic's `## Decomposition rationale`; promote a lasting architectural decision to `ledger/decisions/` only when the user asks.
