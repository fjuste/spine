---
description: Plan a task, create memory-bank artifact, and prepare test strategy
agent: spine-deep
subagent: false
model-tier: deep
variant: high
---

> Model tier: `deep` (Opus-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-plan

Act as a Senior Software Architect. Follow the instructions provided in $ARGUMENTS.

**Native Plan input:** If `$ARGUMENTS` contains a native Plan draft (from Cursor Plan mode or similar), treat it as input to normalize into the active task artifact. Native Plan = draft; `/spine-plan` = versioned contract in `docs/memory/active_tasks/`. Discovery and GitFlow rules below still apply.

**Precondition:** `.spine` symlink present and `python3 .spine/scripts/spine.py install` completed (same as `/spine-bootstrap`). The contract validator lives at `.spine/scripts/spine_validate.py` — **not** at `scripts/` in the consumer tree. It is cross-platform Python 3.9+ (on Windows, if `python3` is unavailable, use `py -3` or `python`); `python3 .spine/scripts/spine_validate.py task` remains a thin wrapper.

0. **Preflight (mandatory):** From the project root run `python3 .spine/scripts/spine.py preflight` and obey its exit code before anything else.
   - `0`: continue.
   - `1` (blocked: the branch is behind its upstream or `origin/<base>`): **STOP**, show the printed instruction (`git pull --ff-only` or `git merge origin/<base>`), run it only with the user's go-ahead, then run preflight again.
   - `2` (warn: offline, no `origin`, or the current branch is not the task branch): show the `WARN:` lines and ask the user whether to continue; do not continue without an answer.
   - If the command is missing (older `.spine`), suggest `python3 .spine/scripts/spine.py update` and continue after the user confirms.
1. **Discovery (conditional — `@grill-me`):**
   Run `@grill-me` **before** `@writing-plans` when **any** of the following applies. Otherwise skip discovery and proceed to step 2.

   **Trigger precedence (first match wins):**

   1. **Explicit opt-out:** if `$ARGUMENTS` contains (case-insensitive) `skip discovery`, `no grill`, or `direct plan`, skip `@grill-me` regardless of scope clarity.
   2. **Explicit opt-in:** if `$ARGUMENTS` contains (case-insensitive) `grill me`, `grill:`, `grill -`, `grill with docs`, `grill:docs`, `stress-test`, or `challenge this`, run `@grill-me` even when scope appears clear. Strip the trigger phrase; use the remainder as the task briefing. When `grill with docs` or `grill:docs` is used, expect inline updates to `domain-glossary.md` and new `ledger/decisions/` entries per the skill.
   3. **Implicit:** run `@grill-me` when scope is ambiguous, broad, multi-domain, or when major architectural/security/auth/schema/infrastructure decisions are unresolved.

   **When `@grill-me` is active:**

   - Use the `@grill-me` skill: one question at a time; provide a recommended answer; explore the codebase when the answer is discoverable there.
   - Read memory bank global files (`domain-glossary.md`, `product-context.md`, `system-patterns.md`) and `ledger/decisions/INDEX.md` (open only the decision entries that matter); promote canonical terms and architectural decisions per the skill's knowledge-promotion rules.
   - Do **not** write the full plan until discovery is complete.
   - Record outcomes in `## Discovery notes` on the task file (create the file early with frontmatter `status: PLANNING` if needed to capture notes incrementally). Note any updates made to `domain-glossary.md` or `ledger/decisions/`.

   **Retroactive opt-in:** if the user asks to be grilled mid-session before the plan is written, switch to `@grill-me` and resume planning after discovery completes.

   **Shared context rules (always apply):**

   - If `$ARGUMENTS` contains non-empty content, treat it as a project briefing and incorporate it into scope without contradicting facts already present in memory bank files.
   - If `graphify-out/graph.json` exists, follow `02-memory-bank.md` **Graphify Discovery Protocol** (`GRAPH_REPORT.md` → `graphify query` → targeted file reads). If graph is missing/stale, fallback to normal repository reading.

2. **Planning Skill (mandatory):**
   - Use the `@writing-plans` skill to structure content into the Memory Bank task contract (`templates/docs/memory/active_tasks/_task-template.md`).
   - `@writing-plans` **fills** template sections; it does not replace frontmatter or rename body headings.
   - Bite-sized Task/Step detail belongs under optional `## Implementation Plan` (omit when ≤3 acceptance criteria).
   - Run only after discovery is complete or skipped.
   - If there is a conflict between a skill and this command, **this command takes precedence** to preserve the project workflow.

**Native Plan normalization:** When `$ARGUMENTS` is a native Plan draft with `**Goal:**`, `**Architecture:**`, `**Tech Stack:**`, or root-level `### Task N:` blocks:
   - Map `goal` → frontmatter `goal`; expand architecture/stack in `## Objective`
   - Move root-level Task/Step blocks → `## Implementation Plan`
   - Generate full frontmatter + `tags` (1–5) before saving
   - Remove legacy inline Status/Branch/Goal headers and `superpowers:*` references

3. **Execution Skill Selection (contextual):**
   - Based on the task's domain and technology, select the most appropriate execution skill:
     - Default: `@executing-plans` (generic implementation workflow)
     - Domain-specific: choose based on the task nature and available skills in `docs/governance/skills-policy.md`
     - Examples: `@terraform-infrastructure` for IaC tasks, `@fastapi-pro` for API tasks, `@django-pro` for Django projects, `@ansible` for Ansible playbooks
   - For UI/E2E tasks with Playwright:
     - Default to `playwright-cli` for quick exploration, targeted debugging, and short actions
     - Escalate to `playwright-skill` only for multi-step flows, multiple validations, or re-runnable scripts
     - Anti-overengineering rule: when in doubt, start simple and escalate only if real complexity emerges
   - Record in frontmatter as `execution_skill: <skill-name>` (without `@` prefix).

4. **Task Plan in the Memory Bank:**
   - **GitFlow is mandatory (not optional):** every plan must follow GitFlow branch conventions.
   - **Mandatory branch policy:** `feature/<task_id>-<descriptive-name>` as execution branch (legacy `feature/<descriptive-name>` stays valid), `develop` as base. Never create the branch during planning.
   - Ensure `docs/memory/active_tasks/` exists.
   - **Epic stub (refine in place):** if `$ARGUMENTS` names an existing file in `docs/memory/active_tasks/` whose frontmatter has `epic:` and `status: PLANNING` (a stub written by `/spine-epic`), refine that file instead of creating one:
     - Keep the same `task_id`, file name and `branch`; do **not** run `task next-id`. Keep `epic`, `depends_on` and `roadmap_idea` exactly as they are; change `depends_on` only if the user asks.
     - Fill the template sections around the stub's `## Objective` and draft acceptance criteria (Inputs, Expected Outputs, Test Strategy, optional Implementation Plan), refine `goal` and `tags` if needed, and set `execution_skill`.
     - **Dependency check:** run `python3 .spine/scripts/spine.py epic status <epic_id>`. If the stub is listed under **blocked** (a `depends_on` task is not `DONE`), warn with the tasks it waits on and ask whether to plan it now anyway; planning does not need the dependencies done, executing does.
     - Skip the Idea Bank update in "Roadmap linkage": `/spine-epic` already set the row to `In Progress`.
   - **Task ID (collision-free):** (new task, not a stub) run `python3 .spine/scripts/spine.py task next-id` and use the printed `<prefix>-NNN` as `task_id` (e.g. `fj-001`). The prefix is `git config spine.prefix`, else the initials of `git config user.name`; the sequence is per prefix, so developers planning on different branches never pick the same ID. If it exits 1, show its message (`git config spine.prefix <xx>`) and stop until the pilot sets a prefix.
   - Fallback for an old `.spine` without `task next-id`: suggest `python3 .spine/scripts/spine.py update`; if the pilot declines, scan `active_tasks/` **and** `completed_tasks/` for the max legacy `NNN` (ignore `_task-template.md`) and use `NNN + 1`.
   - Legacy `NNN` task files stay valid everywhere; never rename them.
   - Create: `docs/memory/active_tasks/<task_id>-<descriptive-name>.md`
   - Example: `docs/memory/active_tasks/fj-001-social-login-adjustment.md` with `branch: feature/fj-001-social-login-adjustment`
   - Create the task file with **Obsidian-style YAML frontmatter** per `02-memory-bank.md` and `docs/governance/memory-tags-policy.md`:
     - `task_id`, `title`, `goal`, `status: PLANNING`
     - `tags:` YAML list (1–5 tags; search `ledger/learnings/INDEX.md` and `ledger/deliveries/INDEX.md` for related tags before inventing new ones)
     - `branch`, `base: develop`, `execution_skill`
     - `roadmap_idea:` — set when planning from the Idea Bank (see Roadmap linkage below); otherwise leave empty
     - `created_at`, `updated_at` (today, `YYYY-MM-DD`)
     - `completed_at:` (empty), `related_learnings: []`
   - **Roadmap linkage (Idea Bank):**
     - If `$ARGUMENTS` or attached context references a specific Idea Bank ID (`I\d+`) or clearly selects one idea from `docs/memory/ledger/roadmap.md`, set `roadmap_idea: I<n>` (never fuzzy-match by title alone).
     - If multiple idea IDs are mentioned, ask which ID to link before writing the task.
     - When `roadmap_idea` is set and `docs/memory/ledger/roadmap.md` has an Idea Bank row for that ID:
       - set that row’s `Status` to `In Progress` (if not already `Done`);
       - update roadmap frontmatter `last_updated` (today);
       - append one Review Log line: `YYYY-MM-DD | I<n> | Planned as task <task_id>-… (In Progress)`.
     - Do **not** change ICE, Confidence, Impact, Goals, or invent new idea rows. Strategic edits stay in `/spine-roadmap`.
   - Body sections (no inline `## Branch`, `## Base`, or `## Status`; no top-level `**Status:**` / `**Branch:**` blocks):
     - `## Discovery notes` (when `@grill-me` ran)
     - `## Objective`, `## Inputs`, `## Expected Outputs`, `## Acceptance Criteria (verifiable, TDD-ready)`, `## Test Strategy`
     - `## Implementation Plan` (optional — when scope needs bite-sized Task/Step execution detail)

5. **Plan contract checklist (before approval gate):**
   - [ ] Frontmatter complete (`task_id`, `title`, `goal`, `status`, `tags`, `branch`, `base`, dates)
   - [ ] `tags` present (1–5 per `memory-tags-policy.md`)
   - [ ] `branch` matches `feature/<descriptive-name>`, `base: develop`
   - [ ] `roadmap_idea` set when planning from a roadmap Idea Bank ID; otherwise empty
   - [ ] A refined epic stub kept its `task_id`, `epic`, `depends_on` and `roadmap_idea`
   - [ ] No legacy inline Status/Branch/Goal block; no `superpowers:*` headers
   - [ ] Task/Step blocks only under `## Implementation Plan` (if present)

6. **Scope Validation:** After writing the plan, evaluate whether it is well-scoped before presenting it for approval:
   - **More than 2 execution skills needed?** → Suggest splitting into separate plans, each with a single primary skill.
   - **More than 7 acceptance criteria?** → Suggest splitting into smaller plans with tighter scope.
   - **Domains mixed** (e.g., infrastructure + UI + backend in the same plan)? → Suggest splitting along domain boundaries.
   - Present your evaluation to the user: "This plan covers [X domains / Y acceptance criteria]. I recommend splitting into [N] smaller plans. Proceed as-is or split?"
    - If the user chooses to split: create the first plan immediately and note the remaining plans as suggestions in `docs/memory/ledger/roadmap.md`. If `docs/memory/ledger/roadmap.md` contains an `## Idea Bank` table with active ideas, link split suggestions to specific idea IDs (e.g., "Continue with I3 after this plan") instead of generic suggestions.

7. **Test Strategy:** Define which tests will be created/updated in `tests/` and the execution command.
   - If there is UI/E2E, record in the strategy which Playwright skill will be used and why.

8. **Contract validation (mandatory — structure only):**
   - **Always execute** the validator from project root — never skip because file search or Glob did not find the script (`.spine` is gitignored in consumer projects). Valid path: `.spine/scripts/spine_validate.py`.

     ```bash
     python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/<task_id>-<descriptive-name>.md
     ```

   - **On success:** proceed to the approval gate. Include any `WARNING:` lines in your summary (e.g. non-`feature/` branch) — user may accept or request fixes.
   - **On failure (contract errors):** fix the task file to match `_task-template.md` / Memory Bank v2.1, re-run until exit code 0. Do not open the approval gate while validation fails.
   - **On failure (script missing — bridge mode):**
     1. Stop planning; do not open the approval gate.
     2. Ask: "Spine setup is outdated or incomplete. Run `python3 .spine/scripts/spine.py update` from the project root (or refresh the `.spine` symlink), then retry `/spine-plan`?"
     3. If yes: user runs update in terminal, reload IDE, re-run validation on the task file.
     4. If no: list that `.spine/scripts/spine_validate.py` is missing and stop.
   - **On failure (Python missing):** ask the user to install Python 3.9+ (Windows: python.org installer or `winget install Python.Python.3.12`), then re-run the validator. Do not skip validation.
   - **What the script checks:** YAML frontmatter keys, tag count (1–5), required sections (`## Objective`, `## Acceptance Criteria`), legacy `**Status:**` / `**Branch:**` blocks, promotional `superpowers:` lines, Task/Step blocks only under `## Implementation Plan`.
   - **What it does not check:** scope quality, test design, or completeness of acceptance criteria — step 5 checklist and human review still apply.

9. **Approval Gate:** Stop and ask for confirmation:
   - "Plan created at docs/memory/active_tasks/<task_id>-<descriptive-name>.md. Can I execute?"
   - Once the user answers, record the next step in the `docs/memory/ledger/progress.md` frontmatter, replacing the previous values: on approval `next_step` = `Execute task <task_id> — <title>` and `next_command` = `/spine-execute @docs/memory/active_tasks/<task_id>-<name>.md`; when the plan waits on changes, `next_step` names what the pilot must decide and `next_command` what to type then. Set `next_alternatives` (YAML list, at most 3, may be `[]`).
