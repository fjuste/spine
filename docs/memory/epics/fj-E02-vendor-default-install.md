---
epic_id: fj-E02
title: Vendor is the default install on every OS
goal: A consumer installed with spine.py install is self-contained (vendored), updates from the Spine clone as a reviewable diff, and only one copy mode remains.
roadmap_idea: I46
tags:
  - area/infra
  - area/workflow
  - type/feature
  - stack/python
created_at: 2026-12-07
updated_at: 2026-12-07
---

# fj-E02-vendor-default-install

## Goal

Implement `DEC 2026-12-07-vendor-default-install`. A teammate's `git clone` of a consumer works without a Spine clone, the Spine version is pinned in the consumer's history, and an upgrade arrives as a diff the pilot reviews and commits.

- `install` vendors on every OS; symlink wiring only with `install --symlink`; the Spine repository itself (self-install) stays on symlinks; `vendor` stays an alias.
- The pre-commit memory check is installed by default (`--no-pre-commit` skips it); MkDocs stays opt-in; both work in vendor mode on every OS.
- Symlink consumers keep their mode; `update` prints a `HINT` naming `install --force`, which converts them.
- `spine.py update --project-root=<project>`, run from the Spine clone, updates a vendor project without committing.
- `install` installs the `core` profile (six skills, `grill-me` included) by default; `update` keeps the skills a project has installed plus the core.
- `--copy` and `--rsync` are gone; a project still in either layout is converted to vendor by its next `update`.

## Acceptance Criteria

- [ ] On Linux, `spine.py install` in a fresh project writes a vendored layout (`.spine/` real directory, `.spine-vendor`, real IDE trees, no Spine ignores) and the pre-commit hook; `install --symlink` writes today's symlink layout; installing into the Spine clone itself stays symlink.
- [ ] `install --no-pre-commit` skips the hook; `--with-mkdocs` (or the prompt) sets up MkDocs in vendor mode.
- [ ] `update` on a symlink consumer keeps symlink wiring and prints the `install --force` hint; `install --force` converts it to vendor.
- [ ] `spine.py update --project-root=<vendor project>` run from the clone pulls the clone, refreshes `.spine/`, the IDE trees and `.spine-vendor`, commits nothing, and refuses (exit 1, nothing written) a dirty tree or a branch other than `develop`; run from the vendored `.spine` it stops and prints the command to run from the clone.
- [ ] A fresh `install` installs exactly the six `core` skills; `update` on a project with extra skills keeps them, adds any missing core skill (`grill-me` for a five-skill project) and nothing else.
- [ ] `--copy`, `--rsync`, `scripts/spine-init.sh` and `.spine-canonical-source` are gone; `update` converts a hybrid or rsync project on a clean `develop` to vendor.
- [ ] README, AGENTS.md and `/spine-update` describe vendor as the default; `pytest tests/` passes.

## Decomposition rationale

Four tasks, strictly sequential, one installer concern each, each with its own docs and tests:

1. **Install default** — the `install` entry point, the `--symlink` flag, self-install, the pre-commit default and MkDocs in vendor mode, the symlink `HINT` and `install --force` conversion. Everything else builds on a vendor install being the norm.
2. **Vendor update from the clone** — the `update` vendor path and its refusals. Depends on 1: it updates the layout task 1 makes default, and the refusals reuse its conversion path's rules. I47 (`update --all`) builds on this primitive.
3. **Core skill default** — `core` gains `grill-me` and becomes the default profile; `update` keeps the installed skill set plus the core. Added during planning (pilot, 2026-12-07) after task 2's planner found that `update` installs `all`, which a vendored diff would expose. Depends on 2: it changes the skill selection of the vendor update path.
4. **Remove `--copy` and `--rsync`** — deletion plus automatic conversion on `update`. Depends on 3: conversion runs through the vendor update path, its clean-`develop` refusal and its skill selection.

Discovery choices (recorded in the decision entry):

- Mode is read from disk; only removed modes migrate automatically.
- The dirty-tree / `develop` refusal applies to the vendor update and the copy/rsync conversion only. Symlink `update` keeps today's behaviour, so the dogfooding repo can update on a feature branch with changes; "dirty" means modified tracked files, as in `task start`.
- Updates run from the clone; no re-exec from a vendored `.spine`.

## Out of scope

- Registry of installed projects and `update --all` (I47).
- Installing the pre-commit hook for teammates who only clone (`.git/hooks` is not versioned; unchanged limitation).
- MkDocs by default.
- Any change to the memory bank format or the delivery commands.
