---
id: 2026-12-04-fj-001-remove-graphify
date: 2026-12-04
title: Remove Graphify from Spine
summary: Graphify is gone from rules, the ask agent, commands, installer, validator, templates and docs; a guard test keeps it out.
why: Agents load a smaller context and the installer and validator drop an integration that was rarely used.
tags:
  - area/workflow
  - type/refactor
task: fj-001-remove-graphify
---

**Branch:** feature/fj-001-remove-graphify

**Description:** Implements `DEC 2026-12-04-remove-graphify`. Removed the Discovery Protocol from rule 02 and the Graphify mentions from rule 01, `agents/ask.md` and the plan, epic, execute, bootstrap, harvest and update commands (harvest step 3.5 and `/spine-execute` step 5 gone, later steps renumbered). Removed `graphify_setup.py`, `merge-graphify-opencode.py`, the six install/update flags, the installer prompt, `spine_validate.py graphify` and the bootstrap graph note, `templates/dot.graphifyignore`, and the Graphify sections of the system-patterns template, README and `AGENTS.md`. New guard test `tests/unit/test_no_graphify.py` fails if the term returns to the tracked sources. Evidence: guard test red on the unmodified tree, then `pytest tests/` 600 passed (the two Graphify test files and the Graphify cases in other tests were removed); the four removed flags are rejected with `unrecognized arguments` next to a valid-flag control; `git grep -il graphify -- . ':!docs/memory'` lists only the guard test; memory validator within budget. No manual or external runs. Pending: the one existing consumer still carries its own Graphify artifacts (removed by hand by the maintainer).
