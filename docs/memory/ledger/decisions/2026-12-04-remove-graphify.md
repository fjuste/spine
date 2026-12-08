---
id: 2026-12-04-remove-graphify
date: 2026-12-04
title: Remove Graphify from Spine
summary: Graphify leaves Spine entirely: rules, commands, installer, validator, templates and tests; no migration layer. Agents use the memory bank, grep and file reads.
tags:
  - area/workflow
  - type/refactor
task: fj-001-remove-graphify
superseded_by:
---

**Context:** Graphify was adopted as an optional code-structure layer (see `2026-04-30-adotar-graphify-como-camada-opcional-para-projetos`) to cut exploration tokens and show how modules communicate. A grill-me session reviewed it against the largest consumer project (onboarding-hub), reading its recorded agent sessions and running the graph CLI against its code.

**Decision:** Remove Graphify from Spine completely: the Discovery Protocol in rule 02 and its mentions in rule 01, `agents/ask.md` and the commands (plan, epic, execute, bootstrap, harvest step 3.5, update); the installer and validator support (`--with-graphify`, `--graphify-init`, `--graphify-uninstall`, `spine_validate.py graphify`); the templates and README sections; and the tests that cover it. No migration layer: the old decision stays as history and gets `superseded_by`.

**Why:**
- **Little use.** Agents rarely ran a graph query. They kept using grep and file reads; what ran was the ritual (read the report, refresh the graph after changes).
- **Context cost.** The generated report is far larger than the Core SYNC budget; most of it is unnamed community lists and knowledge-gap lists, while the useful part (god nodes) is a few lines. The graph also indexes docs, tests and vendored JS, so the god nodes mix them with real code.
- **Unreliable where it matters.** Structure edges (class has method) are extracted from the AST, but communication edges (calls, uses) are mostly inferred. A direct instantiation came back marked as inferred, and a shortest-path query linked two classes through a shared data model instead of the real call chain. A plausible wrong answer is worse than grep's exact one.
- **Maintenance ceremony.** Keeping the graph fresh produced a commit per task and a large tracked JSON in history.
- **Not an IDE index.** The initial expectation was IDE-like find-references. The graph is a hypothesis generator, not a symbol table.

**Alternatives considered:** Keep it opt-in with an on-demand trigger and no report read (still carries the installer, validator and test surface for a tool with little measured use). Replace it with LSP-based references and call hierarchy (exact, but a new integration; revisit only if a real need appears). Measure first, then decide (the existing sessions already gave the evidence).

**Consequences:** Code discovery falls back to the memory bank, grep and targeted reads. Projects that installed Graphify keep their own artifacts (`graphify-out/`, the `CLAUDE.md` section, hooks, the OpenCode plugin) and clean them by hand; the only consumer today is the maintainer's. Rule 02 and the Core SYNC shrink. Removal is a separate task.
