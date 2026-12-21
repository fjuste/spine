---
id: LEARN-011
date: 2026-12-08
title: Checking out an old commit deletes a path that was tracked there and is now untracked
summary: Leaving an old commit that tracked .spine deleted the local symlink; use git worktree for historical checks so the working tree stays untouched.
tags:
  - type/incident
  - area/infra
task: fj-016-readme-guide-refresh
---

**Symptoms:** After `git checkout <old commit>` and `git checkout develop` to compare test counts, `.spine` was gone and every `python3 .spine/scripts/spine.py` call failed with "No such file or directory".

**Root cause:** The old commit tracked the `.spine` symlink; a later commit stopped tracking it (the local self-install link is ignored). Switching to the old commit and back made git remove the path when leaving it, and it did not restore it on return.

**Detect early:** Before checking out an old commit, run `git status --short --ignored` and note ignored local wiring (`.spine`, `.agents/`, `.claude/`).

**Prevention:** Inspect history with `git worktree add <dir> <commit>` (then remove it) or `git show <commit>:<path>`; never move the main working tree. If it happens, recreate the link: `ln -s <spine clone> .spine`.

**Regression test:** none (process).

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
