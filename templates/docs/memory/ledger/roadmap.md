---
last_updated: YYYY-MM-DD
last_reviewed: YYYY-MM-DD
review_cadence: monthly
goals_active: 0
ideas_total: 0
ice_method: "Impact × Confidence × Ease (1–10 each). See docs/governance/ice-scoring-guide.md."
---

# Roadmap

> Filled by `/spine-roadmap`. Bootstrap does not touch this file.
> ICE scoring guide: `docs/governance/ice-scoring-guide.md`.
> `## Completed milestones` is derived: refresh it with `python3 .spine/scripts/spine.py roadmap dates --apply`, never by hand.

## Completed milestones

| Completed on | Type | ID | Title | Tasks |
|---|---|---|---|---|

## Goals

Goal definitions are outcome-based, measured, and time-bound. Each goal has a unique ID (G1, G2, …). Goals are distinct from features/ideas — they describe the outcome to achieve, not the work to do.

### G1: [Goal Name]

- **Outcome:** [What measurable result this goal achieves]
- **Impact metric:** [How we measure progress — metric name and baseline]
- **Outcome metric:** [Success threshold — target value and current value]
- **Horizon:** [Short / Medium / Long]
- **Status:** [Active / Achieved / Paused]
- **Completed on:**

### G2: [Goal Name]

- **Outcome:** [What measurable result this goal achieves]
- **Impact metric:** [How we measure progress]
- **Outcome metric:** [Success threshold]
- **Horizon:** [Short / Medium / Long]
- **Status:** [Active / Achieved / Paused]
- **Completed on:**

## Idea Bank

Ideas are linked to goals via the `Goal` column. Each gets an ICE score (see `docs/governance/ice-scoring-guide.md`). Tasks can reference ideas via the optional `roadmap_idea` frontmatter field.

**Status lifecycle:** `/spine-plan` sets `In Progress` when a task links `roadmap_idea`; `/spine-harvest` sets `Done` when no other open linked tasks remain and then fills `Completed on` (the largest `completed_at` among the idea's tasks) with `spine.py roadmap dates --apply`. `Completed on` stays empty until `Done`. ICE/Confidence/Impact changes stay in `/spine-roadmap`.

| ID  | Idea | Goal | ICE | Confidence | Status    | Completed on |
|-----|------|------|-----|------------|-----------|--------------|
| I1  | [Idea description] | G1 | [I×C×E] | [1–10] | [Candidate / In Progress / Done] |  |
| I2  | [Idea description] | G2 | [I×C×E] | [1–10] | [Candidate / In Progress / Done] |  |

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
| YYYY-MM-DD | — | Template created |
