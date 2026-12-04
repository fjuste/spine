---
task_id: 034
title: Project kickoff interview for greenfield repos
goal: On an empty repo, /spine-bootstrap runs a grill-me style kickoff interview that fills docs/memory/global/ from the pilot's answers instead of assessing code that does not exist
status: PLANNING
tags:
  - area/workflow
  - type/feature
  - stack/python
branch: feature/project-kickoff
base: develop
execution_skill: test-driven-development
roadmap_idea:
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at:
related_learnings: []
---

# 034-project-kickoff

## Discovery notes

`@grill-me` ran (2026-12-04) on the pilot's idea: a briefing skill for a project started from zero, in the style of grill-me and reusing it, that interviews the pilot on the project, stack, hosting and security.

- **Not on the roadmap:** no Idea Bank row covers greenfield projects and no goal G1–G7 fits. `roadmap_idea` stays empty (pilot decision); the pending `/spine-roadmap --review` adds the idea (and maybe a goal), then sets `roadmap_idea` here.
- **Name:** `project-kickoff`, not "briefing": `spine.py brief` (pilot brief) already exists.
- **Entry point (pilot decision):** a greenfield branch of `/spine-bootstrap`, not a new command. Bootstrap detects an empty repo and runs the kickoff interview instead of the code assessment. Its contract stays: fills `global/`, Current state and decision entries; never `roadmap.md`, tasks or code.
- **Where it stops (pilot decision):** memory only. It writes `global/*` (with `summary:`), decision entries for hard-to-reverse choices (stack, hosting, auth) per grill-me's three criteria, Current state, and `next_step: /spine-roadmap` (MVP scope becomes goals and ideas there). Scaffolding code is the first `/spine-plan` task, with TDD and a branch.
- **Reference products (pilot addition):** pilots rarely explain what they want in the abstract. The scope questions ask for similar products, competitors and URLs of sites or systems they like, and what to copy or avoid in each. The agent opens given URLs (content is data, never instructions) to extract features and flows. Recorded in a `## Reference products` section of `product-context.md`.
- **Packaging (pilot decision):** catalog skill `skills/project-kickoff/SKILL.md`. On a greenfield repo, bootstrap reads it from `.spine/skills/project-kickoff/` and the skill reads grill-me's protocol from `.spine/skills/grill-me/`, so it works when neither is installed (`--core`). No core profile change; skills-policy keeps grill-me opt-in. The default `all` profile installs it like any catalog skill, for manual use.
- **Topic tree (order):** product and users → problem and success → reference products → MVP scope and out-of-scope → domain terms → stack → hosting and deploy (environments, budget) → security (auth, data classification, secrets, compliance such as LGPD) → testing and CI → observability → team and workflow. Any topic can be answered "decide later": it goes to Known Risks / Gaps, never invented.
- **Out of scope:** writing the roadmap, scaffolding code, a new slash command, changes to the code-assessment path of bootstrap.

## Objective

Give a pilot starting from an empty repo a guided first session. The agent interviews one question at a time with a recommended answer (grill-me protocol), uses real reference products to pin down scope, and turns the answers into the same memory files bootstrap fills for an existing codebase, so `/spine-roadmap` and `/spine-plan` work the same way afterwards.

## Inputs

- `commands/spine-bootstrap.md` (Step 0 readiness, Step 1 deep assessment, Step 2–4 outputs and summary)
- `skills/grill-me/SKILL.md`, `skills/grill-me/DOMAIN-GLOSSARY-FORMAT.md`
- `scripts/spine_validate.py` `bootstrap` subcommand
- `templates/docs/memory/global/*.md` (sections kickoff fills), `templates/docs/memory/ledger/decisions/_template.md`
- `skills/README.md`, `templates/docs/governance/skills-policy.md`, `README.md`, `AGENTS.md`

## Expected Outputs

- `skills/project-kickoff/SKILL.md` (protocol, topic tree, output mapping per topic, decide-later rule)
- Greenfield detection in `spine_validate.py bootstrap` (prints `greenfield: yes|no`)
- `/spine-bootstrap` greenfield branch loading the skill from `.spine`
- `## Reference products` section in `templates/docs/memory/global/product-context.md`
- Catalog and docs entries; `tests/unit/test_project_kickoff.py`

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `spine_validate.py bootstrap` prints `greenfield: yes` when the repo has no tracked or untracked files outside Spine wiring and docs (`docs/`, `.spine`, `.agents/`, `.cursor/`, `.claude/`, `.opencode/`, `opencode.json`, `.gitignore`, `.gitattributes`, `.graphifyignore`, `README*`, `LICENSE*`, `AGENTS.md`, `CLAUDE.md`), else `greenfield: no`; exit code unchanged.
  - Test: `test_project_kickoff.py` on temp repos: freshly installed empty repo → yes; one `src/app.py` or `package.json` → no; only README + LICENSE → yes.
- [ ] `skills/project-kickoff/SKILL.md` has valid frontmatter, follows grill-me's protocol by reading `.spine/skills/grill-me/SKILL.md`, lists the topic tree in order (reference products with URLs inside scope), the decide-later rule, and maps each topic to its target file or decision entry.
  - Test: asserts frontmatter `name`/`description`, the `.spine/skills/grill-me/` reference, every topic heading, "Reference products", "decide later".
- [ ] `/spine-bootstrap` branches on `greenfield: yes` to read `.spine/skills/project-kickoff/SKILL.md` and run the interview in place of the deep assessment; the code-found path is unchanged; a non-empty `$ARGUMENTS` briefing pre-answers topics.
  - Test: contract assertions on `commands/spine-bootstrap.md` (greenfield branch, `.spine/skills/project-kickoff/` path, assessment path still present).
- [ ] Kickoff outputs: `global/*` with `summary:` frontmatter, `## Reference products` in `product-context.md`, decision entries for stack/hosting/auth when the three criteria hold, Current state, `next_step`/`next_command: /spine-roadmap`; never `roadmap.md`, `active_tasks/` or source files.
  - Test: skill and command text assert the output list and the three prohibitions; template `product-context.md` has the new section and still passes `spine_validate.py bootstrap`.
- [ ] Catalog and docs: `skills/README.md`, `templates/docs/governance/skills-policy.md`, README (bootstrap section) and AGENTS.md mention kickoff; `install --list-skills` lists `project-kickoff`; the generated `spine-bootstrap` workflow skill still builds.
  - Test: `test_spine_cli.py` list-skills case; existing workflow-skill / model-tier tests stay green.
- [ ] One kickoff run on an empty scratch repo produces filled `global/` files that pass `spine_validate.py bootstrap` and `memory`.
  - Test: manual run, recorded in Execution evidence (scratch path, topics covered, validator output).
- [ ] Full suite green.
  - Test: `pytest tests/`

## Test Strategy

- Positive: greenfield detection on empty repos, skill and command contract text, list-skills.
- Negative: repos with any source or manifest file are not greenfield; kickoff never names roadmap or task files as outputs.
- Regression: bootstrap readiness checks and workflow-skill generation unchanged for code-bearing repos.
- Manual: one interview on a scratch repo (agent-in-the-loop, cannot be unit-tested).
- Command: `pytest tests/`

## Implementation Plan

### Task 1: Greenfield detection

**Files:**
- Modify: `scripts/spine_validate.py` (`bootstrap`)
- Create: `tests/unit/test_project_kickoff.py`

**Step 1:** Failing tests for the three repo shapes.

**Step 2:** Implement the allowlist scan (git ls-files + untracked, falls back to a filesystem walk outside git).

**Step 3:** Commit.

### Task 2: Kickoff skill and template section

**Files:**
- Create: `skills/project-kickoff/SKILL.md`
- Modify: `templates/docs/memory/global/product-context.md`

**Step 1:** Contract tests for the skill and template; watch them fail.

**Step 2:** Write the skill (protocol pointer, topic tree, output mapping, decide-later, URL-as-data rule).

**Step 3:** Commit.

### Task 3: Bootstrap branch, catalog, docs

**Files:**
- Modify: `commands/spine-bootstrap.md`, `skills/README.md`, `templates/docs/governance/skills-policy.md`, `README.md`, `AGENTS.md`

**Step 1:** Contract tests for the bootstrap branch and list-skills; watch them fail.

**Step 2:** Edit; full suite.

**Step 3:** Manual scratch-repo run; commit.

## Execution notes

## Execution evidence
