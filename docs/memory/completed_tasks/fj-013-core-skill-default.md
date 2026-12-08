---
task_id: fj-013
title: install defaults to the six-skill core and update keeps installed skills plus core
goal: A fresh install gets the core profile (five skills plus grill-me) and update refreshes the skills a project already has plus the core
status: DONE
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
branch: feature/fj-013-core-skill-default
base: develop
execution_skill: executing-plans
roadmap_idea: I46
epic: fj-E02
depends_on: [fj-012]
created_at: 2026-12-07
updated_at: 2026-12-08
completed_at: 2026-12-08
related_learnings: []
---

# fj-013-core-skill-default

## Discovery notes

Discovery held with the pilot on 2026-12-07 during `/spine-epic I46`; promoted to `DEC 2026-12-07-vendor-default-install` item 6. Origin: fj-012's planner found that `update` has no `--skills` flag and installs `all` (`Options.skills = "all"`), so a vendored project installed with `--core` would get the whole 53-skill catalog in its first update diff. The pilot widened the fix: feedback from an external AI-team assessment says most catalog skills go unused.

- `install` installs the `core` profile by default instead of `all`. `--skills=all` and explicit lists stay available; `--core` keeps working.
- `core` grows to six skills: the five in `CORE_SKILLS` (`scripts/spine_cli/constants.py`) plus `grill-me`, which the pilot uses in nearly every plan. `grill-me` leaves trial status: the skills policy (`templates/docs/governance/skills-policy.md`, `docs/governance/` if present), README's core list and AGENTS.md ("Core skills", "Trial skill (opt-in): grill-me", the dogfooding `--add-skill=grill-me` line) change accordingly.
- `update` (and `install --update`) keeps the skill set the project already has, read from `.agents/skills/`, plus the six core skills, and refreshes their content; it adds no other catalog skill. The pilot's principle: each project is free to add skills (`install --add-skill=<name>`); nothing outside the core arrives unasked. Assumption (not discussed): the same rule applies to symlink projects, for one behaviour across modes.
- Pilot's answer (2026-12-08): an existing project installed with the old five-skill core gets `grill-me` on its next `update` (installed set ∪ core), instead of having to run `install --add-skill=grill-me`. Consequence: the core is mandatory, as the skills policy's "Core obrigatório" heading already says; a core skill removed with `--remove-skill` comes back on the next `update` or re-run. Only an explicit selection (`install --update --skills=…`) installs a set without it.
- A project installed with `all` keeps all its skills on update; trimming stays manual (`install --remove-skill`). The `/spine-*` workflow skill bundles are always published and are not part of the catalog selection.
- A project whose `.agents/skills/` is missing or holds no catalog skill gets exactly `core` on update (the union with an empty set).
- Builds on fj-012 (the vendor `update` path). Out of scope: removing `--copy` / `--rsync` (fj-E02 task 4); trimming skills from the catalog itself.

## Objective

Implement decision item 6 of `DEC 2026-12-07-vendor-default-install`: a new project gets the six-skill `core` profile, and no install or update brings a catalog skill the project did not ask for. Runs after fj-011 (vendor default, `install_layout`, `run_vendor` calls `_finish_optional_setup`) and fj-012 (`update` on a vendor project calls `run_vendor(replace(options, update_mode=True, …))`; the symlink path calls `run_install` with `update_mode=True, force=True`).

**Core grows to six.** `CORE_SKILLS` in `scripts/spine_cli/constants.py` appends `"grill-me"` after the five. `resolve_skills("core")` and `list_skills` follow the constant; nothing else hard-codes the list.

**"No flag" becomes its own value.** Today `_options_from` (`scripts/spine.py`) turns a missing `--skills` into `"all"`, so an explicit `--skills=all` cannot be told apart from the default. `Options.skills` defaults to `""` (no selection given), and `_options_from` maps `--skills=X` → `X`, else `--core` → `"core"`, else `""`. `update` has no `--skills` flag, so it always carries `""`. `resolve_skills(spine, "")` returns the core list (was `all`), so an empty selection can never mean the whole catalog again.

**One selection rule** — new public `select_skills(project, content, skills_arg) -> list[str]` in `scripts/spine_cli/skills.py`, used by `run_install` and `run_vendor` in place of their `resolve_skills` calls:

1. `skills_arg` non-empty (`--skills=…` or `--core`) → `resolve_skills(content, skills_arg)`, as today. With `--update` an explicit selection still replaces the set (`install_skills` removes catalog skills outside it), so `install --update --core` remains the way to trim to core.
2. Otherwise → `list(CORE_SKILLS)` followed by the sorted names of `installed_catalog_skills(project, content)` (new: `installed_skills(project)` ∩ `available_skills(content)`) that are not already in it. A fresh project, or one whose `.agents/skills/` is missing or holds no catalog skill, gets exactly the core; an existing project keeps every catalog skill it has, gains any core skill it lacks (`grill-me` for a five-skill project, the pilot's answer) and has their content refreshed. `/spine-*` workflow bundles are not in `skills/`, so the intersection never counts them; `publish_workflow_skills` keeps publishing them as today. A core name missing from `content/skills/` is skipped with the existing `install_skills` warning, as `--core` does today.

**Planner's call (beyond the Discovery notes, which name `update` and `install --update`):** rule 2 applies to every run without a skill flag, not only update mode, because a plain `install` re-run and fj-011's `install --force` conversion of a symlink project pass through the same code. Otherwise a re-run and an update would select different sets, and the conversion would drop every non-core skill because `_drop_symlink_hubs` deletes the `.agents/skills/` symlinks before selection. Concretely, in `run_vendor` the selection moves above the `_symlink_mode_detected` / `_drop_symlink_hubs` block (right after `source` is resolved), with `content=source`; in `run_install` it replaces the `resolve_skills(content if content.is_dir() else spine, options.skills)` call in place.

**Unchanged and stated:** `install_skills` with `update_mode=True` still removes `.agents/skills/` entries that are neither selected nor workflow bundles. With rule 2 that removes only catalog skills deleted upstream (dangling in symlink mode) and project-local non-catalog directories, which the `all` default removed too. No behaviour change there; reported as an open point, not fixed.

**CLI text.** `install --core` help: `Install the six core skills (the default for a new project)`; `install --skills` help: `core (default for a new project), all, or a comma-separated list`; `list_skills` (`scripts/spine_cli/wiring.py`) header: `Core skills (default profile; --core):`. `Options` docstring for `skills` describes the empty value.

**Docs** (this task owns the skill-default wording; layout wording belongs to fj-011/fj-012, removal of `--copy`/`--rsync` to fj-E02 task 4):
- `README.md`: § 2 Install (one sentence: a new project gets the six core skills, `--skills=all` installs the catalog, `--add-skill=<name>` adds one), § Skill Governance (replace "installs the **full skill catalog** by default … minimal 5-skill profile" and "Add trial skills" with the core default, `update` keeping the installed skills plus the core, and `--add-skill`), migration table row `Core-only skill symlinks` (now: nothing to do, `update` keeps the installed skills and adds `grill-me`), any remaining `# minimal skills: add --core` comment removed, one Unreleased bullet in § Version. The v1.3.0 history bullet stays.
- `AGENTS.md` § 6: drop the dogfooding `install --add-skill=grill-me --project-root=.   # optional` line (keep `install --core --project-root=.`, asserted by `test_agents_md_documents_self_install`); skill-management block: `--add-skill=grill-me` example becomes `--add-skill=python-patterns`, `--skills=all` comment `# whole catalog`, `--skills=core` comment `# six-skill core (default for a new project)`; "**Core skills** (the `--core` profile)" becomes "the default profile, also `--core`" and lists `grill-me`; the "**Trial skill (opt-in):** `grill-me` …" paragraph is replaced by one sentence: `update` and `install --update` keep the installed skills, add any missing core skill and nothing else; add one with `install --add-skill=<name>`, remove a non-core one with `--remove-skill`.
- `templates/docs/governance/skills-policy.md`: § Instalação vs allowlist "Installed" bullet (core default, `--skills=all`, update keeps the set plus the core); § Modelo de Curadoria drops the "Skills Trial instaladas, como `grill-me`" example; § Core obrigatório lists `grill-me`; § Trial (Workflow — planejamento) loses the `grill-me` bullet and the "Promoção prevista" bullet (the `grill-me` description and the "Não substitui" bullet move under Core obrigatório), and the `project-kickoff` bullet's "the default `all` profile installs it for manual use" becomes "`install --add-skill=project-kickoff` (or `--skills=all`) installs it for manual use"; § Workflow e Qualidade drops the `grill-me` line; § Revisão drops the two `grill-me` trial sub-bullets (counting grill sessions, promotion criterion). Changed sentences are written in English, as the existing `project-kickoff` bullet is; untouched Portuguese text stays.
- `docs/governance/skills-policy.md` (Spine's own copy): § Core obrigatório lists `grill-me`.
- `commands/spine-update.md` § 2 (as fj-011/fj-012 leave it): one line saying `update` refreshes the skills already in `.agents/skills/`, adds any missing core skill and nothing else; `install --add-skill=<name>` adds one.

## Inputs

- `docs/memory/epics/fj-E02-vendor-default-install.md`, `docs/memory/ledger/decisions/2026-12-07-vendor-default-install.md` (item 6)
- `docs/memory/completed_tasks/fj-011-vendor-default-install.md`, `docs/memory/completed_tasks/fj-012-vendor-update-from-clone.md` (their `install_layout`, `run_vendor` order, `vendor_repo` / `isolated_git_config` fixtures and renamed tests are the starting point)
- `scripts/spine_cli/constants.py` (`CORE_SKILLS`), `scripts/spine_cli/skills.py` (`available_skills`, `installed_skills`, `resolve_skills`), `scripts/spine_cli/options.py` (`skills` default)
- `scripts/spine.py` (`_options_from`, `install --core`/`--skills` help, `vendor --core`/`--skills`)
- `scripts/spine_cli/install.py` (`run_install` selection call, `run_vendor` selection call and `_drop_symlink_hubs` order), `scripts/spine_cli/update.py` (read only: both paths reach the selection through `run_install` / `run_vendor`)
- `scripts/spine_cli/wiring.py` (`install_skills` update-mode removal loop, read only; `list_skills` header)
- Tests: `tests/unit/test_spine_cli.py` (`_spine_fixture`, `_install`, `_install_default`, `test_core_skills_match_constant`, `test_update_keeps_workflow_skill_and_removes_legacy_workflow`, `test_agents_md_documents_self_install`, fj-012's "Vendor update" fixtures), `tests/integration/test_execution_notes_install.py` (`--core` against the real catalog)
- Docs: `README.md`, `AGENTS.md`, `templates/docs/governance/skills-policy.md`, `docs/governance/skills-policy.md`, `commands/spine-update.md`

## Expected Outputs

- `scripts/spine_cli/constants.py`: `CORE_SKILLS` with six names (`grill-me` last)
- `scripts/spine_cli/skills.py`: `installed_catalog_skills(project, content)`, `select_skills(project, content, skills_arg)` (core plus installed catalog skills when no selection is given); `resolve_skills` treats `""` as `core` (docstring updated)
- `scripts/spine_cli/options.py`: `skills: str = ""`, docstring for the empty value
- `scripts/spine.py`: `_options_from` maps no flag to `""`; `--core` and `--skills` help text
- `scripts/spine_cli/install.py`: `run_install` and `run_vendor` call `select_skills`; in `run_vendor` the call sits before the symlink conversion
- `scripts/spine_cli/wiring.py`: `list_skills` header
- `tests/unit/test_spine_cli.py`: new section "Core skill default" (helpers `_catalog_fixture`, `_catalog_entries`; tests in the acceptance criteria); `test_core_skills_match_constant` lists six; `test_update_keeps_workflow_skill_and_removes_legacy_workflow` first install passes `--skills=all`
- `README.md`, `AGENTS.md`, `templates/docs/governance/skills-policy.md`, `docs/governance/skills-policy.md`, `commands/spine-update.md`: core default, `grill-me` in core, update keeps installed skills plus the core

## Acceptance Criteria (verifiable, TDD-ready)

- [x] `CORE_SKILLS` is the five skills plus `grill-me`, each present as `skills/<name>/SKILL.md` in this repository; `resolve_skills(spine, "core")` and `resolve_skills(spine, "")` both return those six.
  - Test: `test_core_skills_match_constant` (updated), `test_core_skills_exist_in_catalog`, `test_resolve_skills_empty_selection_is_core` (`tests/unit/test_spine_cli.py`)
- [x] With no skill flag, `install` in a fresh project installs exactly the six core skills under `.agents/skills/` (workflow bundles aside), in the vendor default and with `--symlink`; `--core` gives the same set; `--skills=all` installs every catalog skill of the fixture.
  - Test: `test_fresh_install_installs_exactly_core_skills[vendor|symlink]`, `test_core_flag_matches_default_selection`, `test_install_skills_all_installs_whole_catalog`
- [x] On a symlink project installed with `--skills=writing-plans,extra-skill`, after the catalog gains the core skills and a `new-upstream` skill, `update --no-pull` and `install --update` exit 0 and leave the catalog entries of `.agents/skills/` exactly `{writing-plans, extra-skill}` ∪ `CORE_SKILLS` (`new-upstream` absent). A project installed with the five pre-fj-013 core skills (`--skills=` the five names) gains `grill-me` on `update --no-pull` and nothing else.
  - Test: `test_symlink_update_keeps_installed_skills_plus_core[update|install-update]`, `test_update_adds_grill_me_to_five_skill_project`
- [x] On a vendor project (fj-012 `vendor_repo` fixture, clean `develop`), after the catalog gains the core skills and `skills/writing-plans/SKILL.md` changes, `update --spine-dir=<clone> --no-pull` exits 0, leaves the entries exactly `{writing-plans}` ∪ `CORE_SKILLS` and copies the new `SKILL.md` content.
  - Test: `test_vendor_update_keeps_installed_skills_plus_core`
- [x] Without a skill flag, a plain `install --symlink` re-run keeps the installed set plus the core, and `install --force` converting a symlink project to vendor does too (real directories for `writing-plans`, `extra-skill` and the core skills; `new-upstream` absent).
  - Test: `test_install_rerun_keeps_installed_skills_plus_core`, `test_install_force_conversion_keeps_installed_skills_plus_core`
- [x] A project whose `.agents/skills/` holds no catalog skill (only workflow bundles) gets exactly the six core skills on `update --no-pull`, and a core skill removed with `install --remove-skill=grill-me` is back after the next `update --no-pull`; an explicit selection on update still replaces the set: `install --update --core` trims a project to the six, `install --update --skills=writing-plans` removes other catalog skills and keeps the workflow bundles.
  - Test: `test_update_without_catalog_skills_installs_core`, `test_update_restores_removed_core_skill`, `test_install_update_core_flag_trims_to_core`, `test_update_keeps_workflow_skill_and_removes_legacy_workflow` (first install now `--skills=all`)
- [x] README, AGENTS.md, both skills policies and `commands/spine-update.md` describe the six-skill core as the default and `update` keeping installed skills plus the core: README lacks `full skill catalog` and `minimal 5-skill`; AGENTS.md lacks `Trial skill (opt-in)` and `add-skill=grill-me --project-root=.`; the `### Core obrigatório` section of both policies names every `CORE_SKILLS` entry; the full suite passes.
  - Test: `test_readme_documents_core_default`, `test_agents_md_documents_core_default`, `test_skills_policy_core_lists_core_skills[template|spine]`, `test_spine_update_documents_kept_skills`; `python3 -m pytest tests -q`

## Test Strategy

- Fixtures (new section "Core skill default" in `tests/unit/test_spine_cli.py`): `_catalog_fixture(source)` calls `_spine_fixture(source)` and writes `skills/<name>/SKILL.md` for every `CORE_SKILLS` name and for `extra-skill`; `_catalog_entries(project, source)` returns the names under `project/.agents/skills` minus `workflow_names(source)` (from `spine_cli.workflow_skills`). Symlink and fresh-install tests use `_install_default` (all four targets, so the `spine-plan` workflow bundle exists) with `--symlink` where the layout matters; tmp projects there are not git repos, so fj-011's default hook is skipped quietly and no git runs. The vendor-update test reuses fj-012's `vendor_repo` and `isolated_git_config` fixtures (`GIT_CONFIG_GLOBAL` pointed at a tmp file, `GIT_CONFIG_NOSYSTEM=1`); any new test that runs git takes `isolated_git_config` too.
- Positive: six-name constant present in the real catalog; fresh install = core in vendor and symlink; `--core` = default; `--skills=all` = whole fixture catalog; symlink `update` / `install --update`, vendor `update`, plain re-run and `install --force` conversion keep the installed set plus the core; a five-skill project gains `grill-me`; exactly core with no catalog skill; a removed core skill comes back.
- Negative: a non-core catalog skill added upstream (`new-upstream`) is never installed by update or re-run; explicit `--core` / `--skills=…` on update trims the set; workflow bundles never count as catalog skills and are never removed.
- Regression: `test_update_keeps_workflow_skill_and_removes_legacy_workflow` (first install gets `--skills=all`, otherwise its `extra-skill` assertion fails under the new default); every test that passes `--skills=writing-plans` through `_install` / `vendor_repo` is unchanged and stays green (an update now keeps `{writing-plans}`, which `all` over that one-skill fixture also gave); `tests/integration/test_execution_notes_install.py` (`--core` now installs six real skills including `grill-me`); `test_agents_md_documents_self_install` (`install --core --project-root=.` kept); fj-011 and fj-012 tests; `tests/unit/test_project_kickoff.py::test_docs_mention_project_kickoff` (the policy keeps the `project-kickoff` bullet).
- Command: `python3 -m pytest tests/unit/test_spine_cli.py -v -k "core or skills or update"`, then `python3 -m pytest tests -q`

## Implementation Plan

### Task 1: Six-skill core and the empty selection

**Files:**
- Modify: `scripts/spine_cli/constants.py` (`CORE_SKILLS`), `scripts/spine_cli/skills.py` (`resolve_skills`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Update `test_core_skills_match_constant` to six names; write `test_core_skills_exist_in_catalog` (`REPO_ROOT / "skills" / name / "SKILL.md"` is a file for each) and `test_resolve_skills_empty_selection_is_core` (`resolve_skills(source, "")` and `"core"` equal `list(CORE_SKILLS)`). Run them: the constant and empty-selection tests FAIL.

**Step 2:** Append `"grill-me"` to `CORE_SKILLS`; make `resolve_skills` default `""` to `"core"` and update its docstring. Run: PASS.

### Task 2: Selection rule wired into install and vendor

**Files:**
- Modify: `scripts/spine_cli/skills.py` (`installed_catalog_skills`, `select_skills`), `scripts/spine_cli/options.py` (`skills: str = ""`), `scripts/spine.py` (`_options_from`), `scripts/spine_cli/install.py` (`run_install`, `run_vendor`)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Add `_catalog_fixture` and `_catalog_entries`; write `test_fresh_install_installs_exactly_core_skills` (parametrized `vendor`: no layout flag, `monkeypatch.setattr(sys, "platform", "linux")`; `symlink`: `--symlink`), `test_core_flag_matches_default_selection`, `test_install_skills_all_installs_whole_catalog`. Change the first install of `test_update_keeps_workflow_skill_and_removes_legacy_workflow` to `_install_default(project, source, "--skills=all")`. Run: the fresh-install and `--core` tests FAIL (the default still installs `all`).

**Step 2:** Write `test_symlink_update_keeps_installed_skills_plus_core` (parametrized `update`: `spine.main(["update", "--project-root", …, "--no-pull", "--no-mkdocs-prompt"])`; `install-update`: `_install_default(project, source, "--symlink", "--update")`), `test_update_adds_grill_me_to_five_skill_project` (`_catalog_fixture`, `_install_default(…, "--symlink", "--skills=" + the first five `CORE_SKILLS`)`, then `update --no-pull`: entries == six), `test_vendor_update_keeps_installed_skills_plus_core` (fj-012 `vendor_repo`; add the core skills to the source and rewrite `skills/writing-plans/SKILL.md`; `update --project-root --spine-dir --no-pull`), `test_install_rerun_keeps_installed_skills_plus_core`, `test_install_force_conversion_keeps_installed_skills_plus_core` (symlink install with `--skills=writing-plans,extra-skill`, then `install --force` without `--update` or a skill flag: `.spine-vendor` exists, every entry is a real directory, set == `{writing-plans, extra-skill}` ∪ core), `test_update_without_catalog_skills_installs_core` (`_install_default(…, "--symlink", "--skills=writing-plans")`, `install --remove-skill=writing-plans`, then `update --no-pull`: entries == six), `test_update_restores_removed_core_skill` (default install, `install --remove-skill=grill-me`, `update --no-pull`: `grill-me` present), `test_install_update_core_flag_trims_to_core`. Run: FAIL.

**Step 3:** Implement `installed_catalog_skills` and `select_skills` (two rules of the Objective, Google docstrings); `Options.skills = ""`; `_options_from`: `skills = getattr(args, "skills", None) or ("core" if getattr(args, "core", False) else "")`. In `run_install` replace the `resolve_skills(...)` call with `select_skills(project, content if content.is_dir() else spine, options.skills)`; in `run_vendor` compute `skill_names = select_skills(project, source, options.skills)` right after `source` is resolved, before the symlink-mode block, and delete the later `resolve_skills` call. Drop the `resolve_skills` import from `install.py` if it becomes unused. Run the new tests and `python3 -m pytest tests/unit/test_spine_cli.py -q`: PASS.

### Task 3: CLI text and docs

**Files:**
- Modify: `scripts/spine.py` (`--core`, `--skills` help), `scripts/spine_cli/wiring.py` (`list_skills` header)
- Modify: `README.md`, `AGENTS.md`, `templates/docs/governance/skills-policy.md`, `docs/governance/skills-policy.md`, `commands/spine-update.md` (edits listed in the Objective)
- Test: `tests/unit/test_spine_cli.py`

**Step 1:** Write `test_readme_documents_core_default` (README contains `--skills=all` and `grill-me`; lacks `full skill catalog`, `minimal 5-skill`, `default is now \`all\``), `test_agents_md_documents_core_default` (AGENTS.md lacks `Trial skill (opt-in)` and `add-skill=grill-me --project-root=.`; its "Core skills" list contains every `CORE_SKILLS` name), `test_skills_policy_core_lists_core_skills` (parametrized `template`, `spine`: the text between `### Core obrigatório` and the next `### ` names every `CORE_SKILLS` entry; the template also lacks `install --add-skill=grill-me` and `full skill catalog by default`), `test_spine_update_documents_kept_skills` (`commands/spine-update.md` contains `install --add-skill=`). Run: FAIL.

**Step 2:** Edit the help strings, the `list_skills` header and the five documents. Keep the `project-kickoff` bullet in the template policy. Run the doc tests: PASS.

**Step 3:** Run `python3 -m pytest tests -q` and `python3 .spine/scripts/spine_validate.py memory`: green. Manual smoke under the session scratchpad: `python3 scripts/spine.py install --project-root=<scratch>` in a fresh git repo lists six skills under `.agents/skills/` besides the `spine-*` bundles; then `install --add-skill=python-patterns` and `update --project-root=<scratch> --no-pull` (after a commit, on `develop`) keep the seven. Record both in Execution evidence.

## Execution notes

(Written by `/spine-execute` at the moment each fact happens — not in a batch at the end. Append-only: add new entries, never rewrite or delete earlier ones. `/spine-harvest` reads this section as its primary source, possibly in a new session, and appends the destination to each entry, e.g. `→ LEARN-023`, `→ DEC 2026-11-11-short-slug`, `→ no promotion`.)

Entry format: `- YYYY-MM-DD — <type> — <what happened>`. Types:

- `deviation` — what changed relative to the plan and why. If the change contradicts the plan, record it and stop for the human before continuing.
- `incident` — symptom, root cause, fix.
- `rework` — what was redone and why.
- `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry).
- `out-of-scope` — improvement found and not done.
- `environment` — fact discovered about infrastructure or an external service.
- `resume` — resume point when execution stops midway (see below). Temporary state; harvest does not promote it.

If execution stops midway (blocker, end of session), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from.

When nothing deviated, keep a single line: `No deviations from plan.`

- 2026-12-08 — deviation — Refresh check against fj-011 and fj-012 (delivery summaries and notes): `_options_from`, `Options.skills = "all"`, `resolve_skills` and the `run_install` / `run_vendor` selection calls still match the plan; fj-012's out-of-scope note (vendor `update` installs every catalog skill) is exactly this task's fix. Small fix: Inputs pointed at `active_tasks/fj-011-…` and `active_tasks/fj-012-…`, now in `completed_tasks/`; paths corrected. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — out-of-scope — README § MkDocs (`python3 .spine/scripts/spine.py install --update` at the prompt sentence and the `# or:` line) and `commands/spine-update.md` (`# or: python3 .spine/scripts/spine.py install --update`, and the Memory Bank v2.1 migration line) still suggest `install --update` from `.spine`, which stops on a vendor project with the clone command. That is layout wording (fj-011/fj-012 own it per this plan), not skill-default wording; left for fj-014, which rewrites the layout docs when `--copy` / `--rsync` leave. → suggested task (fj-014 docs)
- 2026-12-08 — deviation — Minor: in `run_vendor` the `select_skills` call sits right after the `--spine-dir points at the project's vendored .spine` guard (still before the `_symlink_mode_detected` / `_drop_symlink_hubs` block), not immediately after `source` is resolved, so a refused run computes nothing. The `list_skills` header change landed with Task 2 instead of Task 3. No scope or approach change. → no promotion (stays in the task)
- 2026-12-08 — out-of-scope — Open point from the plan, unchanged: `install_skills` in update mode still removes project-local non-catalog directories under `.agents/skills/` (the old `all` default did too). Keeping them would need a rule for what counts as project-local; not done. → suggested task (open point for the pilot)

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `python3 -m pytest tests/unit/test_spine_cli.py -q -k "core_skills or empty_selection"` (Task 1, red then green)
- `python3 -m pytest tests/unit/test_spine_cli.py -q` (Task 2, red then green)
- `python3 -m pytest tests/unit/test_spine_cli.py -q -k "documents_core_default or policy_core or kept_skills"` (Task 3, red then green)
- `python3 -m pytest tests -q`
- `python3 scripts/spine_validate.py memory`

**Test results:**

- Task 1: `test_core_skills_match_constant` and `test_resolve_skills_empty_selection_is_core` failed first, then passed; `test_core_skills_exist_in_catalog` passed (the six skills exist in `skills/`).
- Task 2: 10 of 13 new behaviour tests failed first (default still `all`); `test_update_restores_removed_core_skill`, `test_install_skills_all_installs_whole_catalog` and `test_install_update_core_flag_trims_to_core` already passed under `all`; all pass after `select_skills`.
- Task 3: the 5 doc tests failed first, then passed after the doc edits.
- Full suite: 932 passed (912 before; 20 new tests, `test_core_skills_match_constant` and `test_update_keeps_workflow_skill_and_removes_legacy_workflow` updated).
- `spine_validate.py memory`: OK, within budget.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-08 | Commit/branch: feature/fj-013-core-skill-default (uncommitted working tree)
  - Command: in a fresh scratch git repo on `develop`: `python3 <clone>/scripts/spine.py install --project-root=<scratch> --no-mkdocs-prompt`; `python3 <scratch>/.spine/scripts/spine.py install --add-skill=python-patterns`; commit; `python3 <clone>/scripts/spine.py update --project-root=<scratch> --no-pull --no-mkdocs-prompt`
  - Summary: install exit 0 with exactly the six core skills under `.agents/skills/` besides the `spine-*` bundles; after `--add-skill` and `update` (exit 0) the seven skills remain and no other catalog skill was added; the only changed path was `.spine-vendor`.
  - Raw output: session scratchpad logs (not kept)

## Delivery summary

`install` now installs the six-skill core (the former five plus `grill-me`) by default instead of the whole catalog, and every run without a skill flag (`update`, `install --update`, a plain re-run, the `install --force` vendor conversion) keeps the catalog skills already in `.agents/skills/` plus the core, adding nothing else. New `select_skills` and `installed_catalog_skills` in `scripts/spine_cli/skills.py` back `run_install` and `run_vendor` (selection read before the symlink hubs are dropped); `Options.skills` defaults to `""`, which `resolve_skills` reads as `core`; `--skills=all` and explicit lists still replace the set. README, AGENTS.md, both skills policies (`grill-me` leaves trial for Core obrigatório) and `/spine-update` describe it. Delivery entry: `ledger/deliveries/2026-12-08-fj-013-core-skill-default.md`.

- **Evidence (from `## Execution evidence`):** `python3 -m pytest tests -q` 932 passed (912 before; 20 new tests, two updated), each task's new tests red first; `spine_validate.py memory` OK; manual scratch-repo vendor install gave exactly the six core skills, and after `--add-skill=python-patterns` an `update` from the clone kept the seven and added nothing else (agent, 2026-12-08, scratchpad logs not kept).
- **Notes promoted:** two minor deviations (refresh-check path fix; `select_skills` placed after the vendored-copy guard) stay in the task; out-of-scope MkDocs lines still suggesting `.spine/scripts/spine.py install --update` → suggested for fj-014 docs; out-of-scope `install_skills` update-mode removal of project-local skill directories → open point for the pilot.
- **Learnings and decisions:** none; the behaviour is decision item 6 of `DEC 2026-12-07-vendor-default-install`.
- **Idea Bank:** I46 stays In Progress (open tasks remain)
