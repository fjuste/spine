---
id: 2026-12-07-fj-010-pilot-language
date: 2026-12-07
title: Pilot language from git config
summary: "git config spine.language sets the language the agent uses with the pilot: digest prints Pilot language, rule 01 scopes it to chat; memory stays English."
why: "A pilot can talk to the agent in their own language without changing what Spine writes."
tags:
  - area/memory
  - area/workflow
  - type/feature
  - stack/python
task: fj-010-pilot-language
---

**Branch:** feature/fj-010-pilot-language

**Description:** `spine.py memory digest` reads `git config spine.language` (local over global, same mechanism as `spine.prefix`) and prints `Pilot language: <tag>` before Current state; an invalid value prints a one-line warning with the fix, an unset key or missing git prints nothing. Rule 01 step 1 tells the agent to talk to the pilot in that language and lists what stays English (memory files, generated content, code, commit messages, script output), with a `git config --get spine.language` fallback. Rule 02, README (with the `--global` setup line) and AGENTS.md describe the line; the bootstrap English rule is unchanged. Evidence: new `test_pilot_language.py` (11 tests, red first), full suite 873 passed with and without a global `spine.language`, `spine_validate.py memory` within budget. Follow-up: none.
