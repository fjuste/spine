---
task_id: fj-001
title: Remove Graphify from Spine
goal: No tracked Spine file outside the memory bank mentions Graphify, and the installer, validator and rules work without it.
status: DONE
tags:
  - area/workflow
  - type/refactor
branch: feature/fj-001-remove-graphify
base: develop
execution_skill: executing-plans
roadmap_idea: I41
epic:
depends_on: []
created_at: 2026-12-04
updated_at: 2026-12-04
completed_at: 2026-12-04
related_learnings: [LEARN-009]
---

# fj-001-remove-graphify

## Discovery notes

Outcome of the grill-me session on Graphify (2026-12-04), recorded in `docs/memory/ledger/decisions/2026-12-04-remove-graphify.md`:

- **Decision:** Graphify leaves Spine entirely. It is rarely queried, its report inflates context, and its communication edges are mostly inferred (a direct instantiation came back inferred; a shortest-path query linked two classes through a shared data model instead of the real call chain).
- **No migration layer:** the only consumer today is the maintainer's, so `update` does not clean consumer artifacts and `--graphify-uninstall` goes too. Leftovers in a consumer (`graphify-out/`, the `CLAUDE.md` section, hooks, the OpenCode plugin) are removed by hand.
- **History stays:** completed tasks 011 and 014 and the 2026-04-30 decision are not edited; that decision already carries `superseded_by`.
- **Out of scope:** LSP-based references (revisit only on a real need); the three other open ideas (scripts grill-me, config file, `AGENTS.md` adoption); cleaning any consumer project.

Surface to remove (31 tracked files outside `docs/memory/`, about 430 lines):

- **Rules and instructions:** `rules/01-core-protocol.md`, `rules/02-memory-bank.md` (Discovery Protocol, Tiered SYNC paragraph), `agents/ask.md`, `commands/spine-{plan,epic,execute,bootstrap,harvest,update}.md` (harvest step 3.5 and its summary line; update's "Adopt Graphify" section).
- **Installer:** `scripts/spine_cli/graphify_setup.py`, `scripts/merge-graphify-opencode.py`, the Graphify functions in `scripts/spine_cli/opencode_merge.py`, `options.py` fields, `constants.py` (`MIN_GRAPHIFY_VERSION`, `graphify-out` skip), `install.py` (prompt, setup, uninstall, vendor notice) and the `--with-graphify`, `--graphify-init`, `--graphify-hooks`, `--graphify-uninstall`, `--purge-graphify`, `--no-graphify-prompt` flags in `scripts/spine.py`.
- **Validator:** `validate_graphify`, `run_graphify`, the `graphify` subcommand and `GRAPHIFY_*` constants in `scripts/spine_validate.py`; the bootstrap `NOTE` about a graph; `.graphifyignore` in the greenfield allow-list.
- **Templates and docs:** `templates/dot.graphifyignore`, the Graphify section of `templates/docs/memory/global/system-patterns.md`, the mention in `templates/docs/governance/skills-policy.md`, README (§ Optional: Graphify and the other mentions), `AGENTS.md`.
- **Tests:** delete `test_graphify_consumer_adoption.py` and `test_merge_graphify_opencode.py`; update `test_spine_cli.py`, `test_spine_validate.py`, `test_project_kickoff.py`, `test_ask_agent.py`, `test_bootstrap_refinement.py`, `test_precommit_hook.py`, `test_execution_notes_install.py`.

## Objective

Remove every trace of Graphify from the framework so agents load a smaller context and the installer and validator carry no dead integration. Behavior of everything else (digest, brief, preflight, epics, MkDocs, pre-commit check) must not change. After this task `git grep -i graphify` finds matches only under `docs/memory/` (history) and in the guard test itself.

## Inputs

- `docs/memory/ledger/decisions/2026-12-04-remove-graphify.md` (the decision and its reasons)
- The surface list above (`git grep -il graphify -- . ':!docs/memory'`)
- Existing tests under `tests/unit/` and `tests/integration/`

## Expected Outputs

- Deleted: `scripts/spine_cli/graphify_setup.py`, `scripts/merge-graphify-opencode.py`, `templates/dot.graphifyignore`, `tests/unit/test_graphify_consumer_adoption.py`, `tests/unit/test_merge_graphify_opencode.py`
- Edited: the rules, agent, commands, installer, validator, templates, README, `AGENTS.md` and tests listed in Discovery notes
- New: `tests/unit/test_no_graphify.py` (regression guard)

## Acceptance Criteria (verifiable, TDD-ready)

- [x] A guard test fails while any tracked source file mentions Graphify and passes once the removal is complete.
  - Test: `tests/unit/test_no_graphify.py` walks `rules/`, `agents/`, `commands/`, `skills/`, `scripts/`, `templates/`, `tests/`, `README.md` and `AGENTS.md` (skipping `__pycache__` and itself) and asserts no file contains `graphify` (case-insensitive). Written first; fails on the current tree.
- [x] Rules, the `ask` agent and the commands carry no Graphify content, and the remaining numbering and cross-references stay coherent.
  - Test: the guard test covers `rules/`, `agents/`, `commands/`; `git grep -n "3\.5" commands/spine-harvest.md` shows no dangling reference to the removed step; `tests/unit/test_ask_agent.py` and `tests/unit/test_bootstrap_refinement.py` pass with their Graphify assertions removed.
- [x] The installer and `update` have no Graphify option, prompt or setup code.
  - Test: `spine.py install --with-graphify` and `spine.py install --no-graphify-prompt` are rejected with `unrecognized arguments` (the CLI exits 1, not argparse's 2); `spine.py install --help` and `update --help` list no `graphify`; install and update tests pass without `--no-graphify-prompt`; `graphify_setup.py` and `merge-graphify-opencode.py` no longer exist and nothing imports them.
- [x] The validator has no `graphify` subcommand and bootstrap readiness no longer mentions a graph.
  - Test: `spine_validate.py graphify` is rejected as an invalid subcommand (exit 1); `spine_validate.py bootstrap` output has no graph `NOTE`; the greenfield tests in `tests/unit/test_project_kickoff.py` pass with `.graphifyignore` out of the allow-list.
- [x] Templates, README and `AGENTS.md` describe Spine without Graphify.
  - Test: the guard test covers `templates/`, `README.md` and `AGENTS.md`; `templates/dot.graphifyignore` is gone; the README table of contents and anchors still resolve (no link to `#optional-graphify`).
- [x] The whole suite passes and nothing else changed behavior.
  - Test: `pytest tests/` exits 0; `python3 scripts/spine_validate.py memory` still passes.
- [x] The memory bank stays valid (the decision entry already carries `task: fj-001-remove-graphify`).
  - Test: `python3 scripts/spine.py memory index` leaves no diff; `python3 scripts/spine_validate.py memory` passes.

## Test Strategy

- **Order (TDD):** write `tests/unit/test_no_graphify.py` first and watch it fail, then remove by group (instructions, validator, installer, templates and docs); the guard test turns green at the end. Update the tests that reference removed code in the same commit as the code they cover.
- **Commands:** `pytest -v -x tests/unit/test_no_graphify.py` during the work; `pytest tests/` before `REVIEW`.
- **Manual checks:** `python3 scripts/spine.py install --help`, `python3 scripts/spine.py update --help`, `python3 scripts/spine_validate.py graphify` (expect exit 2), and `git grep -il graphify -- . ':!docs/memory'` (expect only the guard test).
- **Not tested:** cleaning an installed consumer (out of scope; done by hand on the one existing consumer).

## Implementation Plan

### Task 1: Guard test
**Files:** `tests/unit/test_no_graphify.py`
**Step 1:** Write the test described in the first criterion; run it and confirm it fails on the current tree.
**Commit:** `test: guard against Graphify references in tracked sources`

### Task 2: Instructions
**Files:** `rules/01-core-protocol.md`, `rules/02-memory-bank.md`, `agents/ask.md`, `commands/spine-{plan,epic,execute,bootstrap,harvest,update}.md`, `tests/unit/test_ask_agent.py`, `tests/unit/test_bootstrap_refinement.py`
**Step 1:** Remove the Discovery Protocol and the "If `graphify-out/graph.json` exists" paragraph from rule 02, and the `/graphify` guard and Graphify clause in rule 01's sync step.
**Step 2:** Remove the Graphify bullets from the commands; delete harvest step 3.5 and its summary clause, renumbering only if a later step references it; delete update's "Adopt Graphify" section and the `--with-graphify` examples.
**Step 3:** Drop the Graphify assertions in the two tests.
**Commit:** `refactor: remove Graphify from rules, agents and commands`

### Task 3: Validator
**Files:** `scripts/spine_validate.py`, `tests/unit/test_spine_validate.py`, `tests/unit/test_project_kickoff.py`
**Step 1:** Remove `validate_graphify`, `run_graphify`, the subparser, `GRAPHIFY_*`, `MIN_GRAPHIFY_VERSION`, the bootstrap `NOTE` and `.graphifyignore` from the greenfield allow-list; drop the helpers only they used.
**Step 2:** Delete the Graphify tests and the `.graphifyignore` fixture line.
**Commit:** `refactor: remove the Graphify validator`

### Task 4: Installer
**Files:** `scripts/spine.py`, `scripts/spine_cli/{install,options,constants,opencode_merge}.py`, `scripts/spine_cli/graphify_setup.py`, `scripts/merge-graphify-opencode.py`, `tests/unit/test_spine_cli.py`, `tests/unit/test_precommit_hook.py`, `tests/integration/test_execution_notes_install.py`, `tests/unit/test_graphify_consumer_adoption.py`, `tests/unit/test_merge_graphify_opencode.py`
**Step 1:** Delete the two modules and the two test files; remove the flags, `Options` fields, the prompt, the setup and uninstall calls, the vendor notice and `graphify-out` from `COPY_SKIP_ANYWHERE`; keep the MkDocs and pre-commit paths intact.
**Step 2:** Drop `--no-graphify-prompt` from the remaining tests and delete `test_graphify_flag_invokes_cli_and_validator`.
**Commit:** `refactor: remove the Graphify installer`

### Task 5: Templates and docs
**Files:** `templates/dot.graphifyignore`, `templates/docs/memory/global/system-patterns.md`, `templates/docs/governance/skills-policy.md`, `README.md`, `AGENTS.md`
**Step 1:** Delete the template and the template sections; remove the README section and every other mention; add a changelog line if the README keeps one for the next version.
**Step 2:** Remove the Graphify blocks and rows from `AGENTS.md` (layout tree, install flags, Optional tooling, headroom line, slash-command line, gitignore notes).
**Step 3:** Run the guard test and the full suite.
**Commit:** `docs: remove Graphify from templates, README and AGENTS.md`

## Execution notes
- 2026-12-04 — deviation — Plan expected argparse status 2 for removed flags and for `spine_validate.py graphify`; both CLIs wrap argparse errors and exit 1. Same behavior (rejected), criteria text adjusted; no change of scope. → no promotion
- 2026-12-04 — decision — `_command_output` is shared with the MkDocs validator, so it stayed and moved under the mkdocs section of `scripts/spine_validate.py`; the `_fake_run` test helper moved the same way. `parse_semver`, `_file_contains`, `_exists` and `SEMVER_RE` were Graphify-only and went away. → no promotion
- 2026-12-04 — deviation — Removing `/spine-execute` step 5 and the first bootstrap discovery item left numbering gaps, so later steps were renumbered (execute 6→5 … 10→9, with the `see step 9` reference fixed; bootstrap list 3→2, 4→3). Harvest keeps 3.6/3.7 (no later step references 3.5). → no promotion
- 2026-12-04 — deviation — The guard scans README too, so the v2.2.0 history line lost "Graphify" and the new Unreleased bullet names the removal without the term, pointing at the decision by date. → no promotion
- 2026-12-04 — environment — `spine_validate.py bootstrap` run in this repo reports a missing `docs/memory/epics/_epic-template.md` seed (this repo has no `docs/memory/epics/`); unrelated to this task. → no promotion (follow-up in the harvest summary)
- 2026-12-04 — incident — A first check of the removed flags passed `"install --with-graphify"` as one shell word (zsh does not split), so it proved nothing; redone with separate arguments plus a valid-flag control. → LEARN-009
- 2026-12-04 — out-of-scope — Consumer artifacts of the removed integration (`graphify-out/`, the `CLAUDE.md` section, hooks, OpenCode plugin) still exist in the one existing consumer; to be removed by hand → no promotion.

## Execution evidence
**Tests executed:** `python3 -m pytest -q tests/unit/test_no_graphify.py` (red before the removal), then `python3 -m pytest -q tests` (full suite) after each group and at the end; `python3 scripts/spine_validate.py memory`; `python3 scripts/spine.py memory index`.
**Test results:** guard test failed on the unmodified tree, then 600 passed (full suite) with no failures; memory bank within budget and `INDEX.md` files up to date. Manual: `install --with-graphify`, `install --no-graphify-prompt`, `update --graphify-init` and `install --graphify-uninstall` each exit 1 with `unrecognized arguments`, while the valid control `install --no-mkdocs-prompt --dry-run` exits 0; `install --help` and `update --help` list no Graphify option; `spine_validate.py graphify` is an invalid choice; `spine_validate.py mkdocs` still runs; `git grep -il graphify -- . ':!docs/memory'` lists only `tests/unit/test_no_graphify.py`.
**Manual / external evidence:** none; no consumer project was touched. Commits on `feature/fj-001-remove-graphify`: plan record, guard test, instructions, validator, installer, templates and docs.

## Delivery summary

Graphify is removed from Spine (rules, `ask` agent, commands, installer, validator, templates, README, `AGENTS.md`) and `tests/unit/test_no_graphify.py` guards against its return. Evidence: guard test red before the change, then `pytest tests/` 600 passed; removed flags rejected with `unrecognized arguments` beside a valid-flag control; `git grep` outside `docs/memory/` finds only the guard test; no manual or external runs. Execution notes: four `deviation`/`decision` notes and one `out-of-scope` note stay in the task (no promotion); the `environment` note is reported as a follow-up; the `incident` note became `LEARN-009`. Delivery entry: `2026-12-04-fj-001-remove-graphify`.
