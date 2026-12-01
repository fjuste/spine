---
id: 2026-12-01-roadmap-completion-dates
date: 2026-12-01
title: Roadmap completion dates are a column, derived from the last task, and enforced by the validator
summary: Done ideas and Achieved goals carry an ISO Completed on date (last task's completed_at); one script writes it; the validator now fails on a missing date.
tags:
  - area/memory
  - area/workflow
  - type/feature
task: 030-roadmap-completion-dates
superseded_by:
---

**Context:** A reader of `roadmap.md` could not tell when an idea or goal finished: the Idea Bank showed only `Done`, Goal dates sat in free-text notes, and the Review Log had to be cross-read. A consumer project asked for explicit dates and a view a second brain can read.

**Decision:** Add a `Completed on` column to the Idea Bank (after `Status`), a `- **Completed on:**` field on Goals and a derived `## Completed milestones` table above `## Goals`. An idea's date is the largest `completed_at` among its linked tasks, i.e. the day the last task was delivered; a goal's date is the review date that promoted it. A single deterministic command, `spine.py roadmap dates [--apply]`, writes the dates and the table (harvest step 5.1 and `/spine-roadmap --review` call it, and it doubles as the migration for legacy roadmaps). `spine_validate.py memory` now fails (exit 1) on a Done idea or Achieved goal without an ISO date, but only once the roadmap has the `## Completed milestones` section; before that it warns once.

**Why:** A Done idea means all its tasks are delivered, so the last task's `completed_at` is the factual completion date and needs no new input. Deriving the table by script keeps it equal to the Idea Bank; hand edits drift. The validator was warn-only before; a missing date is a data loss that nothing else catches, so it earns a failure, and the section-as-switch keeps old roadmaps valid until migrated. Labels are English because generated Spine content must be (AGENTS.md); the source prompt's Portuguese labels were not used.

**Alternatives considered:** Date on the harvest Review Log row only (still needs cross-reading). A `--backfill-dates` flag next to a separate sync command (two entry points for one job). Failing always, including legacy roadmaps (breaks every consumer on update). The epic-board column from the prompt (a consumer-project improvisation, not a Spine pattern; dropped).

**Consequences:** `spine_validate.py memory` is no longer warn-only for roadmaps: a migrated roadmap with an undated Done item fails the check. Consumers migrate with `roadmap dates --apply`; the script lists items it cannot date unambiguously (no linked task, open linked task, conflicting Review Log date) for a human. Milestone titles repeat the full idea text, so long idea descriptions make wide rows.
