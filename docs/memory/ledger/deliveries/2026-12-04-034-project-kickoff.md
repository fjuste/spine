---
id: 2026-12-04-034-project-kickoff
date: 2026-12-04
title: Project kickoff interview for greenfield repos
summary: spine_validate bootstrap prints greenfield yes/no; /spine-bootstrap runs the project-kickoff interview on an empty repo and fills global/.
why: A pilot starting from zero gets a guided first session instead of an empty memory bank.
tags:
  - area/workflow
  - type/feature
  - stack/python
task: 034-project-kickoff
---

**Branch:** feature/project-kickoff

**Description:** `spine_validate.py bootstrap` prints `greenfield: yes|no` (allowlist scan over `git ls-files`, filesystem fallback outside git). New catalog skill `skills/project-kickoff/SKILL.md` (grill-me protocol read from `.spine`, 11-topic tree with reference products and URLs, decide-later rule routed to Known Risks, output mapping, `## Never` list) and a `## Reference products` section in the `product-context.md` template. `/spine-bootstrap` Step 0 branches on `greenfield: yes` to the skill in place of the deep assessment; the code path is unchanged. Catalog and docs updated (`skills/README.md`, `skills-policy.md`, `README.md`, `AGENTS.md`). Evidence: `pytest tests/` 625 passed (29 in `test_project_kickoff.py`, written test-first). Manual run: simulated kickoff with a fictional briefing on a scratch repo; `spine_validate.py bootstrap` and `memory` exit 0, digest without `SETUP:`; raw output was terminal only. Pending: a live interview with a pilot on a real new project, and the roadmap idea (`roadmap_idea` is empty until `/spine-roadmap --review` adds it).
