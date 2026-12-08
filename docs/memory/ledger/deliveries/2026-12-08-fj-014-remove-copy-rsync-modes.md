---
id: 2026-12-08-fj-014-remove-copy-rsync-modes
date: 2026-12-08
title: remove the --copy and --rsync install modes
summary: install --copy and --rsync removed (exit 1); update and install convert a project still in either layout to vendor on a clean develop, no commit
why: One install layout fewer to support; old hybrid and rsync projects move to vendor with one reviewable update.
tags:
  - area/infra
  - area/workflow
  - type/refactor
  - stack/python
task: fj-014-remove-copy-rsync-modes
---

**Branch:** feature/fj-014-remove-copy-rsync-modes

**Description:** `install --copy` / `--rsync` are hidden parser flags that exit 1 on every OS (`REMOVED_LAYOUT_MESSAGE`, `Options.removed_layout_flag`; `copy_mode` / `rsync_mode` gone). New `legacy_layout` in `scripts/spine_cli/install.py` reads the disk (rsync: real `.spine` without `.spine-vendor`; hybrid: `.spine` symlink with real files where symlink wiring links; self-install, plain symlink, vendor and fresh projects are never converted). `run_update` sends a legacy project into `_update_vendor(…, convert_from=…)` (header `Mode: vendor (converting <layout> layout)`, fj-012 refusals before any write and before the pull, forced `run_vendor`, review summary, no commit); run from the project's own `.spine` copy it prints the `<path-to-spine-clone>` command. `install_layout` returns `"convert"` for plain `install` and `install --update`, which apply `vendor_update_blocker` and run a forced `run_vendor`. Deleted: the rsync update branch and `_canonical`, `_populate_rsync`, `copy_rsync_tree`, the canonical-source helpers, `RSYNC_SKIP_ROOT`, `CANONICAL_SOURCE_FILE`, `COPY_GITIGNORE_*`, `tests/unit/test_rsync_mode.py`. README, AGENTS.md and `commands/spine-update.md` document the removal and conversion; their MkDocs lines give the clone form for vendor projects (fj-012/fj-013 follow-up). Evidence: `pytest tests` 950 passed (932 before; 23 behaviour tests in `test_spine_cli.py`, guard `test_no_copy_rsync_modes.py`, 3 doc tests in `test_install_vendor.py`); manual scratch-repo rsync conversion by `update` and `install --copy` refusal (agent, 2026-12-08). Open point: the legacy `.spine-canonical-source` is not read for the run-from-copy hint. Idea I46 is Done; epic fj-E02 is complete.
