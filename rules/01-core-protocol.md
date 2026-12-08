---
description: "Core protocol: focus on delivery, testing, and memory, for one or more developers."
globs: 
alwaysApply: true
---

# CORE PROTOCOL

## 1. Mandatory minimum flow
1. **Sync & clarify:** Follow `02-memory-bank.md` — tiered SYNC, Core tier via `python3 .spine/scripts/spine.py memory digest` (do its `SETUP:` work when flagged; legacy file list only if the command fails), then post-SYNC assumptions, ambiguities, and simplest approach. **Pilot language:** when the digest prints `Pilot language: <tag>` (from `git config spine.language`; if the digest fails, run `git config --get spine.language`), write chat replies, questions, approval gates and summaries to the pilot in that language. Memory files, task files, ledger entries, code, comments, commit messages, generated content and script output stay English. When the key is unset, nothing changes.
2. **Plan:** run `python3 .spine/scripts/spine.py task new <descriptive-name> --title … --goal … --tags …` (`--idea I<n>` or `--epic <epic_id>` to link it): it allocates the `<prefix>-NNN` ID, writes `docs/memory/active_tasks/<task_id>-<descriptive-name>.md` from `_task-template.md` (`status: PLANNING`) and sets the Idea Bank row. The model then writes the plan into the file (Obsidian frontmatter + body sections; optional `## Implementation Plan` for bite-sized steps). Planning never creates the branch.
3. **Branch:** at execution time run `python3 .spine/scripts/spine.py task start <task file>`: it syncs `develop` (`--ff-only`), creates or switches to the task `branch` and sets `status: IN_PROGRESS`.
4. **Test (TDD):**
   a. Write a failing test for the first acceptance criterion.
   b. Implement the minimum code to make it pass.
   c. Refactor if needed while keeping tests green.
   d. Repeat for each acceptance criterion.
5. **Execute:** implement atomically and validate all tests pass, then run `python3 .spine/scripts/spine.py task review <task file>`: it runs the Completion Gate and sets `status: REVIEW`.
6. **Harvest:** run `python3 .spine/scripts/spine.py task close <task file>`: it sets `DONE`, moves the file to `completed_tasks/`, writes the delivery skeleton with `[Fill in …]` markers, updates the Idea Bank and regenerates the indexes. The model then fills the markers, adds or updates `ledger/learnings/` and `ledger/decisions/` entries and `domain-glossary.md` when applicable and refreshes `progress.md` Current state. Last, write the commit message and run `python3 .spine/scripts/spine.py task ship <task file> -m "<type>: <subject>"`: it regenerates the indexes, runs the gate, commits, merges the branch into `develop` and deletes it. It never pushes.

## 2. Definition of Done
- [ ] Isolated branch created from `develop` (`task start`)
- [ ] `docs/memory/active_tasks/<task_id>-<descriptive-name>.md` (`task new`) with frontmatter, scope, and acceptance criteria
- [ ] Tests executed and passing
- [ ] Task `## Execution notes` (or `No deviations from plan.`) and `## Execution evidence` filled before `REVIEW`
- [ ] `docs/memory/ledger/progress.md` Current state updated and a delivery entry in `docs/memory/ledger/deliveries/`
- [ ] Entry in `docs/memory/ledger/learnings/` added or updated (if incident, root cause, or rework recorded)
- [ ] Task file in `docs/memory/completed_tasks/` with `status: DONE` (`task close`)
- [ ] Entry in `docs/memory/ledger/decisions/` added (if there was an architectural decision)
- [ ] Ledger `INDEX.md` files regenerated (`task close` and `task ship` run `spine.py memory index`)
- [ ] `docs/memory/global/domain-glossary.md` updated (if canonical domain terms were promoted during discovery)

## 3. Guard rails
- **Pilot brief:** when the pilot asks where the project stands or what is next, or resumes after a break, run `python3 .spine/scripts/spine.py brief` and show its output verbatim in a code block, then add at most two lines of your own. Do not rebuild that answer from memory files. If the command fails, use the digest's Current state and suggest `python3 .spine/scripts/spine.py update`.
- Never use `git push --force`.
- Never bypass git hooks with `git commit --no-verify`. When the pre-commit memory check (`spine_validate.py staged`) rejects a commit, fix the files it names, `git add` them, and commit again.
- Never assume an ambiguous requirement without confirmation. Surface assumptions and tradeoffs first.
- No silent decisions: architectural decisions require a recorded "why".
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If an implementation exceeds 3x the minimum viable lines, justify why.

## 4. Commits
Prefer Conventional Commits:
- `feat:`
- `fix:`
- `refactor:`
- `test:`
- `docs:`
- `chore:`
