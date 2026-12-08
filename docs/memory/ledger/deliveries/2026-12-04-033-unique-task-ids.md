---
id: 2026-12-04-033-unique-task-ids
date: 2026-12-04
title: Unique task IDs per developer
summary: New tasks get a collision-free <prefix>-NNN ID from spine.py task next-id; every reader and validator accepts it next to legacy NNN; Solo Lean framing removed.
why: Two developers planning on different branches no longer pick the same task number, the base for teams.
tags:
  - area/memory
  - area/workflow
  - type/feature
  - stack/python
task: 033-unique-task-ids
---

**Branch:** feature/unique-task-ids

**Description:** `python3 .spine/scripts/spine.py task next-id` prints the next `<prefix>-NNN` (prefix from `git config spine.prefix`, else the initials of `user.name`; sequence per prefix over `active_tasks/` and `completed_tasks/`; exit 1 with a `spine.prefix` hint when no prefix resolves). `/spine-plan` step 4 uses it and sets `branch: feature/<task_id>-<name>`. The digest, brief, open-task check, staged check, roadmap dates and `spine_validate.py task` accept prefixed and legacy files (one shared `TASK_FILE_RE` in `scripts/spine_cli/task_ids.py`); the validator rejects malformed IDs and a `task_id` that disagrees with the file name. Rule 02, the task template, README and AGENTS.md describe the format and the known limits; "Solo Lean" framing is gone from rule 01, the README and `project-brief.md` (diff approved by the pilot). Evidence: `pytest tests/` 545 passed (41 new in `test_task_ids.py`, including a two-clone parallel test giving `fj-001` and `ab-001` that merge cleanly). Follow-ups: solo wording left in `/spine-commit`, the gitflow workflow template and `tech-context.md`; no env override for CI or agent sandboxes without a git identity; duplicate-prefix detection waits for I24.
