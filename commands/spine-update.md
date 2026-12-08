---
description: Update an already-installed Spine consumer project while preserving memory docs
agent: spine-standard
subagent: false
model-tier: standard
---

> Model tier: `standard` (Sonnet-class). Cursor cannot switch models from a command: pick one by hand.

# Slash Command: /spine-update
Act as the project's Update Operator.

Goal: update an existing Spine-enabled consumer project safely, preserving `docs/memory/`.

---

## 1. Preconditions

- Project must be a git repository.
- `.spine` must exist in the project root (a symlink, or a vendored copy with `.spine-vendor`).
- **Removed layouts:** a project still in the removed `--copy` (hybrid) or `--rsync` (real `.spine` without `.spine-vendor`) layout is converted to vendor by `update` run from the Spine clone, with the vendor-project conditions below (clean `develop`, nothing committed). Report the printed `git add … && git commit` line; never commit for the user.
- **Vendor project** (`.spine-vendor` present, the default layout): the update runs **from the Spine clone**, on a clean `develop` (no modified tracked files; untracked files do not block). If the tree is dirty or the branch is not `develop`, stop and tell the user to commit or stash, or to `git checkout develop`; never do it for them.
- If `.spine` is missing, stop and ask the user to run `python3 /path/to/spine/scripts/spine.py install`, then `python3 .spine/scripts/spine.py install`.
- If slash commands are missing, stop and ask the user to run `python3 .spine/scripts/spine.py install` from the terminal (step 3 in README), reload the IDE, then retry `/spine-update` or use `python3 .spine/scripts/spine.py update` directly.

---

## 2. Default update flow

Run from project root:

```bash
python3 .spine/scripts/spine.py update
```

This performs:
1. update Spine source via `.spine` (`git pull`);
2. reconcile project symlinks (`install --update --force`);
3. sync `opencode.json` with current Spine template (merge mode);
4. preserve `docs/memory/` (non-destructive).

**Vendor project:** run from the Spine clone on the machine (the `source=` path in `.spine-vendor`, when it exists here):

```bash
python3 /path/to/spine/scripts/spine.py update --project-root=/path/to/project
```

It refuses (exit 1, nothing written) a project outside a git work tree, modified tracked files and any branch other than `develop`; then pulls the clone (`git pull --ff-only`; `--no-pull` skips), refreshes `.spine/` and the IDE trees, rewrites `.spine-vendor`, merges `opencode.json` and **never commits**. It ends with a `Changed:` summary and the line `git add … && git commit -m "chore: update vendored Spine"`: show both, and leave the review and the commit to the user. Run as `python3 .spine/scripts/spine.py update` (from the vendored copy), it stops and prints the exact command to run from the clone; relay it. `vendor --update --spine-dir=PATH` is an alias; `install --update` on a vendor project applies the same refusals and does not pull.

A symlink project keeps its symlink wiring: the run prints one `HINT:` line naming `python3 <spine>/scripts/spine.py install --force --project-root=<project>`, the explicit conversion to the default vendor layout. Show the hint to the user; never run the conversion without their go-ahead. `update` and `install --update` never add the git pre-commit hook to a project that lacks it (`update --with-pre-commit` does).

**Skills:** `update` refreshes the skills already in `.agents/skills/`, adds any missing core skill and nothing else; `install --add-skill=<name>` adds one. It never removes project-local skills (folders under `.agents/skills/` that are not in the Spine catalog); an explicit narrower selection removes only catalog skills, and `--dry-run` lists them.

**Memory Bank v2.1 migration (manual, after update):** If DONE tasks remain in `active_tasks/`, run `git mv docs/memory/active_tasks/<file>.md docs/memory/completed_tasks/`. Seed the missing `ledger/{decisions,learnings,deliveries}/` folders (templates + `INDEX.md`), `.gitattributes` and `memory-tags-policy.md` via `python3 .spine/scripts/spine.py install --update` on a symlink project, or the vendor update from the clone (`python3 /path/to/spine/scripts/spine.py update --project-root=.`) on a vendor project (idempotent). See Spine README § Memory Bank v2.1.

**Legacy log files (after update):** when step 4 prints `Legacy log files remain`, run `python3 .spine/scripts/spine.py memory migrate` (dry run, writes nothing) and show the report to the user. If it lists unparsed lines or conflicts, stop: the user fixes them by hand in the legacy files. With a clean report and the user's go-ahead, run it again with `--apply`; it writes one ledger entry per legacy entry, removes the legacy `decision-log.md` and `learnings.md` and the `## Delivery log` section of `progress.md`, and regenerates `INDEX.md`. Review the diff and commit it.

---

## 3. Optional modes

- Dry run:

```bash
python3 .spine/scripts/spine.py update --dry-run
```

- Skip `.spine` pull:

```bash
python3 .spine/scripts/spine.py update --no-pull
```

- Replace `opencode.json` (instead of merge):

```bash
python3 .spine/scripts/spine.py update --replace-opencode
```

- Include MkDocs setup:

```bash
python3 .spine/scripts/spine.py update --with-mkdocs
```

### Adopt MkDocs on an existing project

When the consumer project already uses Spine but MkDocs is not yet enabled:

1. Install MkDocs CLI on the machine if needed: `pip install mkdocs` (or `pip install mkdocs-material` for Material theme).
2. **Primary (interactive):** from project root, run install or update — answer **yes** at the MkDocs prompt:

```bash
python3 /path/to/spine/scripts/spine.py update --project-root=.   # vendor project (the default)
# symlink project: python3 .spine/scripts/spine.py install --update
```

3. **Non-interactive:** `python3 /path/to/spine/scripts/spine.py update --project-root=. --with-mkdocs` on a vendor project, or `python3 .spine/scripts/spine.py update --with-mkdocs` on a symlink project (pulls Spine, refreshes the wiring, seeds templates).

This seeds `docs/mkdocs/mkdocs.yml`, `docs/mkdocs/index.md`, `docs/mkdocs/architecture.md`, runs `mkdocs build --strict`, and adds `docs/mkdocs/site/` to `.gitignore`. The memory bank (`docs/memory/`) is preserved untouched.

4. Verify:

```bash
python3 .spine/scripts/spine_validate.py mkdocs
```

Validators are cross-platform Python 3.9+ (on Windows, if `python3` is unavailable, use `py -3` or `python`).

5. Preview documentation: `mkdocs serve -f docs/mkdocs/mkdocs.yml`

Full guide: Spine repository README, section **Optional: MkDocs**.

---

## 4. Mandatory summary

Always report:

- Whether `.spine` pull was executed or skipped.
- Vendor project: the refusal message and its fix, or the `Changed:` summary and the printed `git add … && git commit -m "chore: update vendored Spine"` line (the commit is left to the user).
- Symlink reconciliation result, and the `HINT:` line when it was printed.
- `opencode.json` mode used (merge or replace).
- Confirmation that `docs/memory/` was preserved.
- Whether update printed the legacy log files hint, and the `spine.py memory migrate` result when it was run.
- MkDocs status when `--with-mkdocs` was used: `docs/mkdocs/mkdocs.yml`, `docs/mkdocs/index.md`, result of `spine_validate.py mkdocs`, and build command if build failed.
- Any blockers and exact command to recover.

---

## Acceptance criteria (command behavior)

- [ ] Fails fast with clear message if project is not Spine-enabled (`.spine` missing).
- [ ] Uses `spine.py update` as the single update entrypoint (`.spine/scripts/spine.py` for symlink projects, the Spine clone's `scripts/spine.py --project-root=…` for vendor projects and for projects still in the removed `--copy` / `--rsync` layouts, which it converts to vendor).
- [ ] Preserves `docs/memory/` and does not wipe project memory.
- [ ] Supports dry-run and replacement modes for `opencode.json`.
- [ ] Produces a clear operational summary for the user.
