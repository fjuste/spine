---
description: Consolidate final delivery, update memory-bank, and close the active task with learnings
agent: spine-standard
subagent: false
model-tier: standard
variant: high
---

> Model tier: `standard` (Sonnet-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-harvest <plan_file_path>
Act as a Tech Lead and Knowledge Manager.

## Part A — Docs closure (steps 1 to 5)

1. **Plan File Selection:** use the `<plan_file_path>` argument.
   - The file must exist, be `.md` and sit under `docs/memory/active_tasks/` (open tasks only).

3. **Final Verification:** Run the full test suite to ensure there are no regressions. A red suite stops here: nothing has moved yet.

3.5. **Close (mandatory, once):** From the project root run `python3 .spine/scripts/spine.py task close <plan_file_path>` after the tests pass and obey its exit code. It works locally (no network): it checks the task `branch`, `base` and Completion Gate, sets `status: DONE` with `completed_at`, moves the task to `completed_tasks/` with `git mv`, writes the delivery entry and `## Delivery summary` skeletons with `[Fill in …]` markers, updates the Idea Bank row, Review Log line and `Completed on`, and refreshes the indexes and the memory validator for its own writes. Run it once; no later step re-runs it. From here the task file is `docs/memory/completed_tasks/<same name>`.
   - `0`: continue.
   - `1` (blocked): **STOP**. Show the `BLOCKED:` lines and fix what they name (a Completion Gate item, the wrong branch, `git add <file>`); nothing was written. Run it again after the fix.
   - `2` (warn): show the `WARN:` lines and continue without asking.
   - If the script is missing (older `.spine`), **STOP** and suggest `python3 .spine/scripts/spine.py update`; do not replace it with manual steps.

3.6. **MkDocs refresh (only when MkDocs is in use):**
    - Proceed only if `docs/mkdocs/mkdocs.yml` exists. Do **not** rely on bare `mkdocs` on PATH. From the project root run the first command that works:
      1. `uv run --extra docs mkdocs build -f docs/mkdocs/mkdocs.yml --strict` (preferred when `uv` + a `docs` extra / `requirements-docs.txt` exist)
      2. `.venv/bin/mkdocs build -f docs/mkdocs/mkdocs.yml --strict`
      3. `mkdocs build -f docs/mkdocs/mkdocs.yml --strict` (only if `command -v mkdocs` succeeds)
    - If none work, install docs deps (`uv sync --extra docs` or `uv pip install -r requirements-docs.txt`) and retry; if it still fails, report the errors (do not block harvest).

3.7. **Execution record (primary source):**
    - Read `## Execution notes` and `## Execution evidence` from the task file (now in `completed_tasks/`): the primary source of what happened, since this may be a new session with no memory of `/spine-execute`; do not rely on conversation history.
    - For each note, decide its destination and apply it in step 4:

      | Note type | Destination |
      |---|---|
      | `incident`, `rework` | `docs/memory/ledger/learnings/` (step 4b) — search `ledger/learnings/INDEX.md` by **tags** + symptoms first; append to **Recurrences** of the matching entry, otherwise create a new `LEARN-NNN` entry |
      | `decision` | New entry in `docs/memory/ledger/decisions/` (step 4c) only when **all three** `@grill-me` criteria hold (hard to reverse, surprising without context, result of a real trade-off); otherwise no promotion |
      | `environment` | `docs/memory/global/tech-context.md` § **Known Risks** when it is a risk; otherwise no promotion |
      | `out-of-scope` | `docs/memory/global/product-context.md` § **Known Opportunities (unplanned)**, or a new task suggested to the human (do not create it) |
      | `deviation` | Stays in the task; summarize in the delivery summary. Promote to a `ledger/learnings/` entry only when it exposes a recurring planning gap |
      | `resume` | No promotion — temporary state, superseded once execution continued |
      | Any note that names a new canonical domain term | `docs/memory/global/domain-glossary.md` |
      | Any note that establishes a reusable pattern | `docs/memory/global/system-patterns.md` |

    - Append the destination to the end of the note: `→ LEARN-023`, `→ LEARN-007 recurrence`, `→ DEC 2026-11-11-short-slug`, `→ domain-glossary`, `→ system-patterns`, `→ tech-context Known Risks`, `→ Known Opportunities`, `→ suggested task`, `→ no promotion`. This marker is the only edit harvest makes to existing notes.
    - A note `No deviations from plan.` needs no routing.
    - **Legacy task** (no `## Execution notes` / `## Execution evidence`): proceed from the task body, git log and session, and state in the summary that the record was missing.

4. **Memory Bank Update:**

   Entries are one file each (`02-memory-bank.md` § Ledger entries): copy the folder's `_template.md` and fill the frontmatter (`summary:` one line, at most 160 chars). Never read or append to a legacy single file (`global/decision-log.md`, `ledger/learnings.md`, the legacy delivery log section of `progress.md`).

   **4a. Delivery entry and Current state**
   - Complete the delivery entry `task close` wrote (`docs/memory/ledger/deliveries/<date>-<task>.md`; `id`, `date`, `title`, `task`, `tags` and `**Branch:**` are set; `tags:` follow `docs/governance/memory-tags-policy.md`): replace every `[Fill in …]` marker.
     - `summary:` one line, at most 160 chars: what was delivered; `why:` at most 120 chars: why it mattered to the pilot (`spine.py brief` shows it), or delete the line
     - `**Description:**` concise, citing `## Execution evidence`: tests executed and results, plus manual/external runs (who, when, where the raw output lives)
   - Refresh **Current state** in `docs/memory/ledger/progress.md` (short bullet list) and replace the `progress.md` frontmatter next step: `next_step` (one line, the single action you recommend), `next_command` (exactly what the pilot types, e.g. `/spine-plan I8`) and `next_alternatives` (YAML list, at most 3, may be `[]`). `spine.py brief` and the digest show them.

   **4b. Learning entries** (when `incident` / `rework` notes were routed in step 3.7, or the task recorded a root cause, incident or rework elsewhere)
   - Before a new `LEARN-NNN`, search `docs/memory/ledger/learnings/INDEX.md` by **tags** + symptoms per `memory-tags-policy.md` (and a legacy `ledger/learnings.md` if the project still has one).
   - On a match, append `- YYYY-MM-DD — task NNN-slug (brief)` under **Recurrences** in that entry. Otherwise create `docs/memory/ledger/learnings/LEARN-NNN-short-slug.md` with the next free number; new entries carry the task's tags. Set `related_learnings:` in the task frontmatter to the `LEARN-NNN` entries it links.

    **4c. Decision entries and global files (apply the routing decided in step 3.7):**
    - Architectural decisions only: create `docs/memory/ledger/decisions/YYYY-MM-DD-short-slug.md` (Context, Decision, Why, Alternatives considered, Consequences). If it replaces an earlier one, set `superseded_by:` on that entry to the new `id` (search `ledger/decisions/INDEX.md`).
    - `docs/memory/global/domain-glossary.md` — canonical terms promoted during discovery or delivery.
    - `docs/memory/global/system-patterns.md` — new patterns established.
    - The task's `## Implementation Plan` is not copied to the delivery entry.

    **4c.1 Ledger index and memory budgets** (see `02-memory-bank.md` § Ledger entries and § Memory budgets)
    - Run `python3 .spine/scripts/spine_validate.py memory`. Warnings never block harvest (exit 0); an `ERROR:` means `docs/memory/` is missing. Do not run `spine.py memory index`: `task close` wrote the indexes for its own entry and `task ship` refreshes them after your writes, so a stale `INDEX.md` warning is expected until then.
    - **Entry warnings** (missing or over-160-char `summary:`) on entries written here: fix them and re-run the validator.
    - **Current state over budget:** rewrite that block of `progress.md` to fit (keep In flight / Blocked / Next; drop detail the delivery entries hold), then re-run the validator.
    - **Every other warning** (digest total, legacy log files, narrative files, older entries, open tasks): do not fix it here; list it in the step 7 summary as a follow-up (legacy log files → `spine.py memory migrate`, dry run then `--apply`; narrative files → the human). Open-task warnings name tasks without a valid `status:`, REVIEW tasks not updated in over 14 days and DONE tasks never moved to `completed_tasks/`; the human closes them.
    - Never edit `global/` to meet a budget without showing the diff to the human and getting approval first.

     **4d. Roadmap:** `task close` owns the Idea Bank row, the Review Log line and `Completed on`. Never edit ICE, Confidence, Impact or Goals, never type a date or a milestone row by hand, and never invent an idea.

     **4e. MkDocs documentation (when `docs/mkdocs/mkdocs.yml` exists):**
    - Load the `documentation-driven-development` skill. If the task introduced public APIs, architectural patterns or user-facing features, update the relevant `docs/mkdocs/*.md` files and include them in the step 6 commit with the `docs:` prefix.
    - Verify the build with the commands of step 3.6.
    - If the task does not warrant documentation updates, note the decision in the delivery summary.

5. **Delivery summary:** Fill the `## Delivery summary` markers `task close` appended to the task in `completed_tasks/`: what was delivered, **Evidence** (cite `## Execution evidence`: tests and manual runs), **Notes promoted** (where each execution note went) and **Learnings and decisions**. The delivery entry path and the **Idea Bank** line are already set.
   - With UI/E2E Playwright, also record the skill used (`playwright-cli` or `playwright-skill`), the reason for the choice and the evidence of benefit. With MkDocs active, record the files updated in `docs/mkdocs/` and the build status.

## Part B — Git closure (step 6)

6. **Git Consolidation (mandatory, GitFlow required):** start only when Part A is complete (steps 3 to 5 done, every `[Fill in …]` marker replaced); otherwise **stop** and report what is missing.
   - Write one Conventional Commits message (rule 01, `<type>: <subject>`) for the whole delivery.
   - From the project root run `python3 .spine/scripts/spine.py task ship <plan_file_path> -m "<type>: <subject>"` and obey its exit code. It checks the task is `status: DONE` in `completed_tasks/` on its `feature/<descriptive-name>` branch (base `develop`), the delivery is filled and `spine_validate.py memory` reports no error (the tests passed in step 3); it regenerates the ledger indexes, commits everything of this delivery (the `git mv` included), syncs `develop` with `origin` (fast-forward only), merges the branch into `develop` and deletes it.
     - `0`: continue to step 7.
     - `1` (blocked): **STOP**. Show the `BLOCKED:` lines. Fix the files a gate or the git `pre-commit` hook names, then run it again. Run a sync command it prints (for example a merge of `develop` into the branch) only with the user's go-ahead, then run it again.
     - `2` (warn): show the `WARN:` lines and report them in step 7.
     - If the script is missing (older `.spine`), **STOP** and suggest `python3 .spine/scripts/spine.py update`; do not replace it with manual git steps.
   - Never `git push`, `git push --force` or `--no-verify`: the pilot pushes, for example with `/spine-commit`.

7. **Summary:** Present a concise summary of what was learned and improved: MkDocs build status when step 3.6 ran; the execution record outcome of step 3.7 (notes promoted and where, or that a legacy task had no `## Execution notes` / `## Execution evidence`); the `task close` outcome of step 3.5 (its `roadmap` line: whether the Idea Bank row was set `Done` or stays `In Progress`, or is missing, and each `WARN:` line), and suggest `/spine-roadmap --review` for ICE re-score; the memory budget outcome of step 4c.1 (whether Current state was compacted; each remaining `WARNING:` as a follow-up with scope and suggested owner); and the final state from the `task ship` report of step 6: on `develop` with a clean tree, or each `WARN:` line.
