---
id: LEARN-009
date: 2026-12-04
title: A rejection check without a positive control can pass for the wrong reason
summary: Checking that removed flags are rejected passed because the shell sent one malformed argument; a valid-flag control run beside it exposes that.
tags:
  - area/testing
  - type/incident
task: fj-001-remove-graphify
---

**Symptoms:** After removing CLI flags, a loop over `"install --with-graphify"`-style strings reported `exit 1` with `invalid choice` for every case, which looked like the flags were rejected.

**Root cause:** zsh does not word-split an unquoted variable, so the whole string reached argparse as one subcommand name. Every case failed the same way, for a reason unrelated to the flags.

**Detect early:** The error text names the whole string as the invalid choice (`invalid choice: 'install --with-x'`) instead of `unrecognized arguments: --with-x`. All cases, valid and invalid, would fail identically.

**Prevention:** When proving that something is rejected, run a control that must be accepted in the same loop, and read the error text, not only the exit code. Pass arguments as separate words, not through an unquoted variable.

**Regression test:** None as code: the removed flags are covered by running each with separate arguments next to a valid-flag control (`install --no-mkdocs-prompt --dry-run` exits 0).

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
