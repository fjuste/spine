---
id: 2026-12-08-fj-015-update-keeps-local-skills
date: 2026-12-08
title: Update removes only catalog skills
summary: Update removes only Spine catalog skills and never overwrites a project-local skill in .claude/ or .cursor/ skills; dry run lists removals.
why: A consumer's own skills survive a Spine update; one was deleted and another overwritten before this fix.
tags:
  - area/infra
  - type/fix
  - stack/python
task: fj-015-update-keeps-local-skills
---

**Branch:** feature/fj-015-update-keeps-local-skills

**Description:** `install_skills` in update mode removes an entry of `.agents/skills/` only when it is a Spine catalog skill that left the selection; project-local skills stay, and a dry run prints `Would remove skill (not in selection): <name>` for each removal (the loop was skipped in dry runs before). In vendor mode the new `mirror_skill_hub` refreshes only Spine-owned entries (catalog skills and `/spine-*` bundles) in `.claude/skills/` and `.cursor/skills/`; a local entry is copied only when missing there, so a consumer's diverging copy keeps its content. Found updating a vendored consumer to the fj-E02 release: its project-local skill was deleted, and its `.cursor` copy (newer than `.agents`) was overwritten. Evidence: `python3 -m pytest tests -q` 957 passed (7 new tests); a scratch clone of the consumer updated with no change to its local skill in any tree. Docs: `commands/spine-update.md` and README. Follow-up: a catalog skill trimmed by an explicit `--core` stays in the IDE-tree copies in vendor mode (pre-existing).
