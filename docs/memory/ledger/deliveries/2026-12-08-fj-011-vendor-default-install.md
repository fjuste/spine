---
id: 2026-12-08-fj-011-vendor-default-install
date: 2026-12-08
title: install vendors by default on every OS
summary: install vendors Spine on every OS; --symlink opts out; hook on by default; symlink projects keep wiring with a HINT and convert via install --force
why: A plain install now gives a self-contained, hook-protected project on every OS.
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
task: fj-011-vendor-default-install
---

**Branch:** feature/fj-011-vendor-default-install

**Description:** New `install_layout` in `scripts/spine_cli/install.py` picks the layout (first match: `--symlink`, Windows, `--copy`/`--rsync`, self-install, vendored project, symlink project converted only by `install --force` outside update mode, real `.spine`, fresh project) and replaces the Windows special case; `install --symlink` is refused on Windows and on a `.spine-vendor` project. Symlink consumers keep their wiring on `update` and `install --update` and get one `SYMLINK_HINT` line naming `install --force`. `_finish_optional_setup` runs MkDocs (now in vendor mode) and the pre-commit hook (default on, `--no-pre-commit` opts out, update never adds it, quiet skip outside git) for both layouts; the TTY pre-commit prompt is gone. `--add-skill` copies in a vendored project; `vendor` gained `--with-mkdocs`, `--no-mkdocs-prompt`, `--with-pre-commit`, `--no-pre-commit`. README, AGENTS.md, `commands/spine-update.md` and the module docstrings follow. Evidence: `pytest tests` 896 passed (873 before), 23 new tests across `test_spine_cli.py`, `test_precommit_hook.py`, `test_install_vendor.py`, an extra vendor parameter in the install integration test; manual `install --core` in a scratch git repo wrote the vendor layout and an executable hook (agent, 2026-12-08, terminal). Follow-ups: vendor update path (fj-012), core skills default (fj-013), removal of `--copy`/`--rsync` (fj-014); Known Opportunities item about a `--no-pre-commit-prompt` flag is obsolete and needs a human edit of `global/product-context.md`. Idea I46 stays In Progress.
