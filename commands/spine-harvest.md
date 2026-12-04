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

## Part A — Docs closure (steps 0 to 5.1)

0. **Preflight (mandatory):** From the project root run `python3 .spine/scripts/spine.py preflight --task <plan_file_path>` and obey its exit code before anything else.
   - `0`: continue. `1` (behind its upstream or `origin/<base>`): **STOP**, show the printed instruction and run it only with the user's go-ahead, then run preflight again.
   - `2` (offline, no `origin`, or not on the task branch): show the `WARN:` lines and ask whether to continue.
   - Command missing (older `.spine`): suggest `python3 .spine/scripts/spine.py update` and continue once the user confirms.
1. **Plan File Selection:** use the `<plan_file_path>` argument.
   - The file must exist, be `.md` and sit under `docs/memory/active_tasks/` (open tasks only).
2. **GitFlow Compliance Check (mandatory):** read `branch` and `base` from the task frontmatter (fallback: legacy `## Branch:` / `## Base:`). The branch must match `feature/<descriptive-name>` and the base must be `develop`; otherwise stop and request correction before any consolidation step.

3. **Final Verification:** Run the full test suite to ensure there are no regressions.

3.5. **Graphify refresh (only when Graphify is in use):** proceed only if `graphify-out/graph.json` exists. If the `graphify` CLI is available, run `graphify update .` from the project root; if it is missing or fails, note it in the summary and do not block harvest or Git consolidation.

3.6. **MkDocs refresh (only when MkDocs is in use):**
    - Proceed only if `docs/mkdocs/mkdocs.yml` exists. Do **not** rely on bare `mkdocs` on PATH. From the project root run the first command that works:
      1. `uv run --extra docs mkdocs build -f docs/mkdocs/mkdocs.yml --strict` (preferred when `uv` + a `docs` extra / `requirements-docs.txt` exist)
      2. `.venv/bin/mkdocs build -f docs/mkdocs/mkdocs.yml --strict`
      3. `mkdocs build -f docs/mkdocs/mkdocs.yml --strict` (only if `command -v mkdocs` succeeds)
    - If none work, install docs deps (`uv sync --extra docs` or `uv pip install -r requirements-docs.txt`) and retry; if it still fails, report the errors (do not block harvest).

3.7. **Execution record (primary source):**
    - Read `## Execution notes` and `## Execution evidence` from the task file: the primary source of what happened, since this may be a new session with no memory of `/spine-execute`; do not rely on conversation history.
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
   - Create `docs/memory/ledger/deliveries/YYYY-MM-DD-NNN-task-slug.md`:
     - `id:` the file stem; `date:` today; `title:` and `task:` (`NNN-slug`) from the task; `tags:` copied from the task frontmatter (per `docs/governance/memory-tags-policy.md`)
     - `summary:` one line: what was delivered; `why:` optional, at most 120 chars: why it mattered to the pilot (`spine.py brief` shows it)
     - Body: `**Branch:**` from frontmatter; `**Description:**` — concise summary citing `## Execution evidence`: tests executed and results, plus manual/external runs (who, when, where the raw output lives)
   - Refresh **Current state** in `docs/memory/ledger/progress.md` (short bullet list) and replace the `progress.md` frontmatter next step: `next_step` (one line, the single action you recommend), `next_command` (exactly what the pilot types, e.g. `/spine-plan I8`) and `next_alternatives` (YAML list, at most 3, may be `[]`). `spine.py brief` and the digest show them.

   **4b. Learning entries** (when `incident` / `rework` notes were routed in step 3.7, or the task recorded a root cause, incident or rework elsewhere)
   - Before a new `LEARN-NNN`, search `docs/memory/ledger/learnings/INDEX.md` by **tags** + symptoms per `memory-tags-policy.md` (and a legacy `ledger/learnings.md` if the project still has one).
   - On a match, append `- YYYY-MM-DD — task NNN-slug (brief)` under **Recurrences** in that entry. Otherwise create `docs/memory/ledger/learnings/LEARN-NNN-short-slug.md` with the next free number; new entries carry the task's tags.

    **4c. Decision entries and global files (apply the routing decided in step 3.7):**
    - Architectural decisions only: create `docs/memory/ledger/decisions/YYYY-MM-DD-short-slug.md` (Context, Decision, Why, Alternatives considered, Consequences). If it replaces an earlier one, set `superseded_by:` on that entry to the new `id` (search `ledger/decisions/INDEX.md`).
    - `docs/memory/global/domain-glossary.md` — canonical terms promoted during discovery or delivery.
    - `docs/memory/global/system-patterns.md` — new patterns established.
    - The task's `## Implementation Plan` is not copied to the delivery entry.

    **4c.1 Ledger index and memory budgets** (see `02-memory-bank.md` § Ledger entries and § Memory budgets)
    - Run `python3 .spine/scripts/spine.py memory index` from the project root to regenerate the `INDEX.md` files; never edit them by hand.
    - Run `python3 .spine/scripts/spine_validate.py memory`. Warnings never block harvest (exit 0); an `ERROR:` means `docs/memory/` is missing.
    - **Entry warnings** (missing or over-160-char `summary:`, stale `INDEX.md`) on entries written here: fix them and re-run both commands.
    - **Current state over budget:** rewrite that block of `progress.md` to fit (keep In flight / Blocked / Next; drop detail the delivery entries hold), then re-run the validator.
    - **Every other warning** (digest total, legacy log files, narrative files, older entries, open tasks): do not fix it here; list it in the step 7 summary as a follow-up (legacy log files → `spine.py memory migrate`, dry run then `--apply`; narrative files → the human). Open-task warnings name tasks without a valid `status:`, REVIEW tasks not updated in over 14 days and DONE tasks never moved to `completed_tasks/`; the human closes them. A stale-REVIEW warning naming the task being harvested is expected and clears at step 5 — do not report it.
    - Never edit `global/` to meet a budget without showing the diff to the human and getting approval first.

     **4d. Roadmap lifecycle update (when `roadmap_idea` is set):**
     - Find the Idea Bank row in `docs/memory/ledger/roadmap.md` matching frontmatter `roadmap_idea` (exact ID, e.g. `I3` — never fuzzy title match). If the row is missing, note it in the summary; do not invent one.
     - Grep `docs/memory/active_tasks/` and `docs/memory/completed_tasks/` for other tasks with the same `roadmap_idea`.
       - Any **non-DONE** linked task remains (other than this one): keep Status `In Progress`; Review Log: `YYYY-MM-DD | I<n> | Harvested task NNN-… — still In Progress (open tasks remain)`.
       - No other open linked work: set Status to `Done`; Review Log: `YYYY-MM-DD | I<n> | Harvested task NNN-… → Done`.
       - Update roadmap frontmatter `last_updated` (today); leave `last_reviewed` alone.
     - Do **not** write `Completed on` here (the task is still in `active_tasks/`); step 5.1 fills it.
     - **Forbidden:** changing ICE, Confidence or Impact; editing Goals (only the step 5.1 script fills `Completed on`); inventing ideas.

     **4e. MkDocs documentation (when `docs/mkdocs/mkdocs.yml` exists):**
    - Load the `documentation-driven-development` skill. If the task introduced public APIs, architectural patterns or user-facing features, update the relevant `docs/mkdocs/*.md` files and include them in the step 6 commit with the `docs:` prefix.
    - Verify the build with the commands of step 3.6.
    - If the task does not warrant documentation updates, note the decision in the delivery summary.

5. **Active Task Closure:**
   - Update frontmatter: `status: DONE`, `completed_at` and `updated_at` (today); set `related_learnings:` when linked to `LEARN-NNN` entries.
   - Add a final **Delivery summary** block in the task body: cite `## Execution evidence` (tests and manual runs) and list where each execution note was promoted.
   - With UI/E2E Playwright, also record the skill used (`playwright-cli` or `playwright-skill`), the reason for the choice and the evidence of benefit. With MkDocs active, record the files updated in `docs/mkdocs/` and the build status.
   - **`git mv`** `docs/memory/active_tasks/NNN-name.md` → `docs/memory/completed_tasks/NNN-name.md` (create the dir if missing).

5.1. **Roadmap completion date (when `roadmap_idea` is set and `docs/memory/ledger/roadmap.md` exists):**
   - After the `git mv`, run `python3 .spine/scripts/spine.py roadmap dates` (dry run), then `python3 .spine/scripts/spine.py roadmap dates --apply`.
   - For an idea set to `Done` in step 4d the script fills `Completed on` (the largest `completed_at` among its tasks) and adds it to `## Completed milestones`; an idea still `In Progress` gets no date and no row.
   - Never type the date or the row by hand. Report each `Needs a human` line in step 7.

## Part B — Git closure (step 6)

6. **Git Consolidation (GitFlow required):** start only when Part A is complete; otherwise **stop** and report what is missing.
   - Preconditions: task `status: DONE` and the file in `completed_tasks/`; tests passing (step 3); `python3 .spine/scripts/spine_validate.py memory` exits 0; the current branch matches `feature/<descriptive-name>` and its base is `develop`.
   - Commit: one semantic commit (Conventional Commits, rule 01) with everything from this delivery, the `git mv` of step 5 included. If the git `pre-commit` hook rejects it, fix the files it names, `git add` them and commit again. Never use `--no-verify`.
   - Merge: `git checkout develop`, then `git merge <branch>` (only a valid `feature/<descriptive-name>` branch).
   - Clean up: `git branch -d <branch>` (local branch only).
   - Never `git push` or `git push --force`: the pilot pushes, for example with `/spine-commit`.
   - Final state: `git branch --show-current` prints `develop` and `git status --short` prints nothing: ready for the next cycle. If not, report what is off in step 7.

7. **Summary:** Present a concise summary of what was learned and improved: Graphify refresh status when step 3.5 ran (or was skipped/failed) and whether `graphify query` was used; MkDocs build status when step 3.6 ran; the execution record outcome of step 3.7 (notes promoted and where, or that a legacy task had no `## Execution notes` / `## Execution evidence`); for step 4d, whether the Idea Bank row was updated and to which Status (`Done` / `In Progress` / missing), and suggest `/spine-roadmap --review` for ICE re-score; the memory budget outcome of step 4c.1 (whether Current state was compacted; each remaining `WARNING:` as a follow-up with scope and suggested owner); and the final state of step 6: current branch `develop` and a clean tree, or what is off.
