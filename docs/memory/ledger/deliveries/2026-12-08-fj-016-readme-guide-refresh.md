---
id: 2026-12-08-fj-016-readme-guide-refresh
date: 2026-12-08
title: README explains how Spine works and how to install and update a consumer
summary: README is a guide to the current Spine: how it works, quick start, pilot language, command and CLI reference, updating a consumer; guard tests added.
why: The README now explains Spine to a new team member and matches the post-November version.
tags:
  - area/docs
  - type/docs
task: fj-016-readme-guide-refresh
---

**Branch:** feature/fj-016-readme-guide-refresh

**Description:** `README.md` was reorganized from a setup reference into a guide: How Spine works (parts, delivery cycle, daily routine), Quick start, Pilot language and identity, Commands (9 slash commands, every `spine.py` and `spine_validate.py` subcommand, `install` flags), Updating a consumer project (vendor, symlink, removed layouts, what update keeps) and the reference sections after them. `tests/unit/test_readme_guide.py` fails when a section moves out of order or a command or subcommand disappears from the README. Evidence: the three guard tests failed before the rewrite and passed after; full suite 960 passed; quick start steps run in a scratch repo. Follow-up: a teammate on a fresh clone of a vendor project cannot enable the pre-commit hook through the vendored `.spine` (`install --with-pre-commit` refuses); the README documents the manual hook line.
