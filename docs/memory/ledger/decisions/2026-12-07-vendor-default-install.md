---
id: 2026-12-07-vendor-default-install
date: 2026-12-07
title: Vendor is the default install on every OS; copy and rsync modes are removed
summary: install vendors on every OS (--symlink opt-in) with the 6-skill core; update runs from the clone, keeps installed skills + core; copy/rsync removed.
tags:
  - area/infra
  - area/workflow
  - type/feature
task:
superseded_by:
---

**Context:** On Linux and macOS `install` links `.spine` to a per-machine Spine clone. A teammate's `git clone` of a consumer gets no working Spine until they clone Spine and run `install`, and every consumer follows whatever branch is checked out in the maintainer's clone. Windows already installs in vendor mode, but vendor was the weaker path elsewhere: `update` refused it, and it never set up MkDocs or the pre-commit check. The installer also carried two more modes, `--copy` (hybrid) and `--rsync`. Roadmap I46; discovery held with the pilot on 2026-12-07 during `/spine-plan I46`.

**Decision:**
1. `install` uses vendor mode on every OS. Symlink wiring stays available behind `install --symlink`. The Spine repository itself (self-install, dogfooding) stays on symlinks automatically. The `vendor` subcommand stays as an alias.
2. Existing symlink consumers keep their mode: the mode is read from disk, not from the default. `update` prints a one-line `HINT` naming `install --force`, which converts a project to vendor; it never converts a symlink project on its own.
3. Updates run from the Spine clone: `spine.py update --project-root=<project>` updates a vendor project (pull the clone, copy `.spine` and the IDE trees, rewrite `.spine-vendor`) and never commits; the pilot reviews and commits the diff. Run from inside a vendored `.spine`, `update` stops and prints the command to run from the clone (path from `.spine-vendor` `source=`). `update` refuses (exit 1, nothing written) a project with a dirty tree or not on `develop`, so the update diff never mixes with work in progress. `install --update` on a vendor project applies the same refusals (it still does not pull), so there is no side door.
4. The pre-commit memory check is installed by default (`--no-pre-commit` skips it); MkDocs stays opt-in (prompt or `--with-mkdocs`). Both apply to the vendor install on every OS.
5. `--copy` and `--rsync` are removed: `spine-init.sh`, `.spine-canonical-source`, the flags, their docs and tests. `update` converts a project still in either layout to vendor automatically (clean `develop` only, no commit).
6. `install` installs the `core` profile by default instead of `all`; `core` grows to six skills (`grill-me` joins the five, leaving trial). `--skills=all` stays available. `update` keeps the skills a project has installed, adds any core skill it lacks (an existing five-skill project gains `grill-me` once) and refreshes their content; any other skill arrives only on request (`install --add-skill=<name>`). The core is mandatory: a core skill removed with `--remove-skill` returns on the next `update`.
7. The registry of installed projects and `update --all` stay in I47, built on decision 3.

**Why:** Vendor makes a consumer self-contained: a clone works without a Spine clone, the Spine version is pinned in the consumer's history, and an upgrade is a reviewable diff instead of a moving branch. Running updates from the clone avoids a vendored script overwriting itself and gives I47 a single primitive to loop over. Keeping symlink projects as they are, rather than converting them, avoids an unrequested commit of thousands of lines; the removed modes have no supported layout left, so they migrate automatically. The pre-commit check is cheap and only guards `docs/memory/`; MkDocs adds a docs site, an external CLI and harvest work, which is a per-project product choice. The catalog holds 53 skills and most go unused (feedback from an external AI-team assessment); with vendored trees every installed skill is versioned and shows in each update diff, so the default must be the skills the `/spine-*` flow actually uses, and `grill-me` runs in nearly every plan.

**Alternatives considered:**
- Keep symlink as default and only prompt for vendor: a teammate's clone stays broken whenever the default is accepted.
- Convert symlink projects on the next `update`: a routine update would become a huge commit nobody asked for.
- Update from inside the vendored `.spine` with a re-exec into the clone: more moving parts than running from the clone, which I47 needs anyway.
- Keep vendor without MkDocs and pre-commit: vendor would stay the lesser path the decision makes default.
- Keep `--copy` and `--rsync`, or refuse them with a conversion hint: three overlapping copy modes to maintain; the pilot chose removal with automatic conversion.
- Keep `all` as the default skill profile, or have `update` keep `all`: most skills go unused, and a `--core` project would receive the whole catalog in its first vendored update diff.
- Have `update` keep only the installed set and document `install --add-skill=grill-me`: existing projects would miss the skill the pilot uses in nearly every plan.

**Consequences:**
- Consumer repos version `.spine/` and the IDE trees; repositories grow by a copy of Spine each.
- `spine.py update` gains a vendor path and two refusals (dirty tree, not on `develop`); the README install, update and vendor sections are rewritten.
- The pre-commit hook still lives in `.git/hooks`: a teammate who only clones does not get it until they run `install --with-pre-commit` (unchanged limitation).
- Projects in `--copy` or `--rsync` layout change layout on their next clean `update`.
- New projects get six skills; a project needing a domain skill adds it per project. `grill-me` is no longer a trial skill; the skills policy and the README core list change.
- Supersedes the v1.3 "symlink is the default on Linux and macOS" install behaviour described in README and AGENTS.md.
