---
id: 2026-12-01-030-roadmap-completion-dates
date: 2026-12-01
title: Roadmap completion dates
summary: Done ideas and Achieved goals carry an ISO Completed on date; derived Completed milestones table; spine.py roadmap dates; validator fails on missing dates.
why: Anyone reading roadmap.md, or a second brain, sees when each idea and goal finished without cross-reading.
tags:
  - area/memory
  - area/workflow
  - type/feature
task: 030-roadmap-completion-dates
---

**Branch:** feature/roadmap-completion-dates

**Description:** Added `Completed on` to the Idea Bank and Goals plus a derived `## Completed milestones` table (newest first). New `spine.py roadmap dates [--apply]` (`spine_cli/roadmap_dates.py`) fills dates from `completed_tasks/` or a single Review Log row, rebuilds the table and lists ambiguous cases; `/spine-harvest` (new step 5.1, after the task moves to `completed_tasks/`) and `/spine-roadmap --review` run it. `spine_validate.py memory` fails on a Done/Achieved item without an ISO date once the roadmap has the milestones section, and only warns on legacy roadmaps; it also warns when an idea date differs from its tasks' last `completed_at`. Template, rule 02, ICE guide, README and AGENTS.md updated. Evidence: `tests/unit/test_roadmap_dates.py` 26 passed (written red first), full suite 447 passed; dogfood run on Spine's own roadmap dated 7 ideas automatically and I1 by pilot decision (2026-11-12), `spine_validate.py memory` then reports completion dates valid. Not exercised outside tests: promoting a real Goal to Achieved. Prompt item 6 (epic board column) was dropped as consumer-specific. Decision: `2026-12-01-roadmap-completion-dates`.
