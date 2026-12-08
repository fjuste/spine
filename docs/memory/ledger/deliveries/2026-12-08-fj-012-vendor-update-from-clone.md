---
id: 2026-12-08-fj-012-vendor-update-from-clone
date: 2026-12-08
title: update refreshes a vendor project from the Spine clone
summary: update --project-root, run from the Spine clone, refreshes a vendor project on a clean develop, never commits; vendor --update is an alias
why: Vendored projects now upgrade from the clone as a reviewable diff instead of a refusal.
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
task: fj-012-vendor-update-from-clone
---

**Branch:** feature/fj-012-vendor-update-from-clone

**Description:** `scripts/spine_cli/update.py` gains a vendor path (`_update_vendor`) in place of the "Vendor mode detected" refusal: the source is the clone running `spine.py` (`--spine-dir` overrides); run from a vendored `.spine` (`is_vendored_copy`) it exits 1 with `vendor_update_command` (the `.spine-vendor` `source=` path, or `<path-to-spine-clone>`); `vendor_update_blocker` refuses a non-git project, modified tracked files and any branch but `develop` before any write; then `git pull --ff-only`, a `run_vendor` refresh, the shared `_sync_opencode` / `_memory_bank_notes`, and a `Changed:` summary with the `git add … && git commit -m "chore: update vendored Spine"` line, never a commit. `install --update` on a vendor project applies the same refusals and, from a vendored `.spine`, prints the clone command; `vendor --update` routes to `run_update` (new `vendor --no-pull`); `run_vendor` drops the `--update requires --spine-dir` check. Symlink and rsync `update` are unchanged. README, AGENTS.md, `commands/spine-update.md` and the module docstrings follow. Evidence: `pytest tests` 912 passed (896 before), 16 new tests in `test_spine_cli.py` and 3 doc tests in `test_install_vendor.py`; manual scratch-repo runs (agent, 2026-12-08, terminal): clean update exit 0 with HEAD unchanged, dirty tree, feature branch and run-from-`.spine` each exit 1. Follow-ups: `update` still installs every skill (fj-013); the MkDocs sections still suggest `.spine/scripts/spine.py install --update` for vendor projects. Idea I46 stays In Progress.
