---
id: 2026-12-05-fj-006-lifecycle-docs-pass
date: 2026-12-05
title: Rules, commands and docs describe the five lifecycle verbs consistently
summary: Rules, commands, skills, README and AGENTS.md describe the five task verbs alike; a guard test keeps mechanical git and status prose out of the procedures.
why: The docs now match the scripts, so agents stop hand-doing steps the five verbs own.
tags:
  - area/workflow
  - type/docs
  - stack/python
task: fj-006-lifecycle-docs-pass
---

**Branch:** feature/fj-006-lifecycle-docs-pass

**Description:** Docs pass closing epic fj-E01. Rule 01 and rule 02 name the verb behind each mechanical step and field; the four delivery commands share one missing-script sentence; `executing-plans`, `writing-plans`, `handoff-protocol` and the Portuguese workflow template follow the verbs; README and `AGENTS.md` carry an identical `**Lifecycle verbs:**` paragraph and minimum-`.spine` sentence (no version number), the new preflight story, no epic stubs, and README `Unreleased` lists the verbs, epic planning and epic execution. New `tests/unit/test_lifecycle_docs.py` (48 tests) holds the guard detector with a positive control built from the old command lines (LEARN-009), a negative control for verb and printed-command lines (LEARN-010), needle tests and a `spine.py task --help` drift check. Evidence: `pytest tests/` 855 passed (807 before), `spine_validate.py memory` and `task` exit 0, stale-text grep read through. Two `test_harvest_split.py` pins were updated for the new missing-script wording. Follow-ups: legacy manual `git mv` text in `commands/spine-update.md` and README "Migration from v2.0"; `/spine-roadmap --review` for I39.
