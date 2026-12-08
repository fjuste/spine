---
id: 2026-12-04-032-harvest-docs-git-split
date: 2026-12-04
title: Harvest docs closure and git closure
summary: Harvest is split into Part A (docs) and Part B (git, ends on a clean develop) with explicit preconditions; six redundancies removed.
why: Harvest says exactly when it commits, merges and ends on a clean develop, and is 10% shorter.
tags:
  - area/workflow
  - type/feature
task: 032-harvest-docs-git-split
---

**Branch:** feature/harvest-docs-git-split

**Description:** `commands/spine-harvest.md` now has Part A (steps 0 to 5.1, docs) and Part B (step 6, git) without renumbering and with every test-pinned anchor kept. Part B states its preconditions (Part A done, tests green, `spine_validate.py memory` exit 0, `feature/*` branch), the order commit, merge into `develop`, `git branch -d`, the prohibitions (no push, no force push, no `--no-verify`, fix and re-commit on a pre-commit rejection) and the final state check (`develop`, clean tree); step 7 reports it. Behaviour is unchanged: harvest still commits, merges and never pushes. Six redundancies removed; the file went from 14,854 to 13,292 characters. README and AGENTS.md updated. Evidence: `pytest tests/` 482 passed (12 new in `tests/unit/test_harvest_split.py`). Two rework notes: a test anchor matching `3.6.` and two phrases pinned by `test_roadmap_dates.py` restored after trimming. This delivery was the first real run of the new Part B.
