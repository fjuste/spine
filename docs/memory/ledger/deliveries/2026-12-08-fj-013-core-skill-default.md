---
id: 2026-12-08-fj-013-core-skill-default
date: 2026-12-08
title: install defaults to the six-skill core and update keeps installed skills plus core
summary: install defaults to the six-skill core (grill-me joins); update and re-runs keep installed catalog skills plus core and add nothing else
why: Projects no longer receive the whole skill catalog unasked; grill-me arrives everywhere on the next update.
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
task: fj-013-core-skill-default
---

**Branch:** feature/fj-013-core-skill-default

**Description:** `CORE_SKILLS` (`scripts/spine_cli/constants.py`) gains `grill-me`. New `installed_catalog_skills` and `select_skills` in `scripts/spine_cli/skills.py`: an explicit `--skills=…` / `--core` resolves as before; no flag selects the core plus the installed catalog skills, so a fresh project gets exactly the core and an existing one keeps its set and gains missing core skills. `run_install` and `run_vendor` call it (in `run_vendor` before `_drop_symlink_hubs`, so the `install --force` conversion keeps the set); `Options.skills` defaults to `""`, `_options_from` maps no flag to `""`, `resolve_skills` reads `""` as `core`. Help text and the `--list-skills` header follow. README, AGENTS.md, `templates/docs/governance/skills-policy.md` (`grill-me` moves to Core obrigatório), `docs/governance/skills-policy.md` and `commands/spine-update.md` describe the core default. Evidence: `pytest tests` 932 passed (912 before), 20 new tests in `test_spine_cli.py` (section "Core skill default" plus constant, catalog and doc tests); manual scratch-repo install and vendor update (agent, 2026-12-08): six core skills, then seven kept after `--add-skill`, nothing else added. Follow-ups: MkDocs doc lines still suggest `.spine/scripts/spine.py install --update` on vendor projects (fj-014); update mode still removes project-local non-catalog skill directories (open point). Idea I46 stays In Progress.
