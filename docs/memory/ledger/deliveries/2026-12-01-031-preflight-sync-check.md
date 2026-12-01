---
id: 2026-12-01-031-preflight-sync-check
date: 2026-12-01
title: Preflight sync check
summary: spine.py preflight fetches origin and checks the branch against its upstream and the task base; plan, execute and harvest run it as step 0.
why: No Spine command works on a stale base any more, and a script, not prompt prose, does the check.
tags:
  - area/workflow
  - area/tooling
  - type/feature
task: 031-preflight-sync-check
---

**Branch:** feature/preflight-sync-check

**Description:** `spine.py preflight [--task PATH] [--no-fetch]` fetches `origin` (20 s timeout) and reports ahead/behind of the current branch against its upstream and `origin/<base>`; exit 0 clean, 1 behind (prints the pull or merge instruction), 2 warn (offline, no `origin`, branch mismatch, not git). `/spine-plan`, `/spine-execute` and `/spine-harvest` run it as step 0 and obey the exit code; `/spine-execute` lost its duplicated fetch prose. Evidence: `pytest tests/` 470 passed (13 new in `tests/unit/test_preflight.py`, temporary repos with a local bare origin); manual runs on the Spine repo online (exit 0), `--no-fetch` (exit 0) and fetch forced to fail (exit 2). Follow-up: the prompt hook named in I10 waits for the hook runtime (I12); it will only call `spine.py preflight`.
