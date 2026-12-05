---
id: LEARN-010
date: 2026-12-05
title: A text-marker detector matches the prose that quotes the marker
summary: epic status flagged a planned task as unplanned because its text quoted the marker strings; match whole lines, and run new detectors on the real files.
tags:
  - area/memory
  - type/incident
  - stack/python
task: fj-007-epic-planning
---

**Symptoms:** `spine.py epic status` listed `Unplanned` tasks by looking for the `Stub written by` note and placeholder text. On the real epic it also listed fj-007, a fully planned task, because its acceptance criteria and notes describe those very strings. A first design (no `## Test Strategy` heading) would also have called a fresh `task new` skeleton planned, since the template already carries that heading.

**Root cause:** The detector used `string in text` over the whole file, and a task about the detector quotes its own markers. A heading or label that the template seeds says nothing about whether a human or the model filled the section.

**Detect early:** Tests built from tidy fixtures pass. A run on the repo's real files, which include tasks that talk about the feature, shows the false positive at once.

**Prevention:** Anchor marker patterns to whole lines (`^> Stub written by`, a full placeholder line). Base "filled in" on text the template does not seed. Run any new detector on the real files before calling it done.

**Regression test:** `test_epic_status_ignores_marker_text_quoted_in_prose` and `test_epic_status_lists_a_fresh_task_new_skeleton_as_unplanned` in `tests/unit/test_epics.py`.

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
- 2026-12-05 — task fj-004-task-close (`task close` skipped the `## Delivery summary` skeleton because the task's own notes quoted that heading; fixed by matching a whole line, found at harvest because the scratch-project run had no such prose)
