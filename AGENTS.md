# AGENTS.md — Spine Agent Operating Guide

This file provides instructions for agentic coding agents working **on the Spine repository** or maintaining the Spine framework.

**Scope:**
- **This file** — operating guide for the Spine repo and framework maintenance.
- **Consumer projects** — use `docs/memory/` plus the 3 Spine rules listed in `opencode.json` (`.spine/rules/` paths). Do **not** copy this file into consumer repos.
- **Public setup guide** — [`README.md`](README.md).

Spine is a workflow framework (agent OS) composed primarily of Markdown rules, Bash scripts, and Python test scaffolding.

---

## 1. Repository Layout

```
spine/
├── templates/              # Setup templates seeded by spine.py install; filled via /spine-bootstrap
│   ├── opencode.json       # Canonical consumer OpenCode config
│   └── docs/
│       ├── memory/
│       │   ├── global/     # project-brief, product-context, domain-glossary, etc.
│       │   ├── ledger/
│       │   ├── epics/      # Epic template (/spine-epic)
│       │   ├── active_tasks/
│       │   └── completed_tasks/
│       ├── governance/     # Skills policy (allowlist, trial criteria), ICE scoring guide
│       ├── quality/        # Guardrails documentation
│       └── workflow/       # GitFlow and delivery cycle guides
├── docs/                   # Spine's own memory bank (versioned, public)
├── commands/               # Slash-command templates (/spine-plan, /spine-bootstrap, etc.)
├── rules/                  # Source-of-truth rules in .md (Cursor, Claude Code, OpenCode)
├── skills/                 # Curated AI skill definitions (each has a SKILL.md)
├── scripts/                # spine.py, spine_validate.py, spine_cli/
├── agents/                 # OpenCode agent definitions (e.g. ask.md)
└── tests/                  # pytest scaffold (conftest.py + unit/ + integration/)
```

**Important:**
- `templates/` contains setup files for new consumer projects (versioned)
- `docs/` is Spine's own memory bank: versioned and public (except `docs/documentation/` and `docs/discovery/`, which stay local)
- `.gitignore` excludes: `docs/documentation/`, `docs/discovery/`, `.cursor/`, `CLAUDE.md`, local `opencode.json`
- `AGENTS.md` is versioned in this repository

---

## 2. Build / Lint / Test Commands

Spine has no compiled artifact. Run tests from the Spine repo root:

```bash
pytest tests/
pytest -v tests/
pytest -v -x tests/unit/test_<module>.py::test_<function_name>
pytest --asyncio-mode=auto tests/
```

### Linting and Formatting (expected in consumer projects)

```bash
isort .
black .    # or: ruff format .
mypy src/
```

No `pyproject.toml`, `Makefile`, or `tox.ini` exists at the Spine root; configure these in consumer projects.

---

## 3. Code Style Guidelines

### Language and Encoding
- All code, comments, docstrings, commit messages, and generated file content must be in **English**.
  _(Cursor rule: `.cursor/rules/english.mdc`)_
- Exception: preserve user-provided literals (translations, UI copy) exactly as given.

### Imports
Order enforced by **isort**:
1. Standard library
2. Third-party packages
3. Local application imports

Never mix groups; use a blank line between each group.

### Type Annotations
- **Strict by default**: annotate all function parameters and return types.
- Avoid bare `Any`, `object`, or unparameterized `dict`; justify exceptions in a comment.
- Prefer `dict[str, int]` over `Dict[str, int]` (Python 3.10+ built-in generics).
- Local variables may rely on inference; public API boundaries must be explicit.
- Use Pydantic v2 for external input validation (request bodies, env config, etc.).

### Naming Conventions
- Functions / methods: `snake_case`
- Variables: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Test functions: behavior sentence (e.g., `test_create_task_returns_201_with_valid_data`)

### Docstrings
- Google style, mandatory on all **public** functions, methods, and classes.
- Include `Args:`, `Returns:`, and `Raises:` sections where applicable.

### Formatting
- Prefer short, cohesive functions; one logical concern per function.
- No magic numbers — define named constants.
- Line length: follow configured formatter (black/ruff default = 88).

---

## 4. Architecture Rules

_These rules apply to consumer **application** repositories, not Spine itself (Markdown/Bash/Python scaffold)._

- **Business logic lives exclusively in `services/`**. Routes and endpoints are thin dispatchers only.
- Layer order: `models/` → `schemas/` → `services/` → `api/`
- Repository pattern is optional — apply only when data-access complexity warrants it.
- No new abstraction without at least **two real use cases**.
- Prefer the simplest compliant solution; avoid speculative generality.

---

## 5. Error Handling

_Applies to consumer application code._

- Use **specific exception types** — never `except Exception:` as a bare catch-all.
- Define domain-specific exceptions in a dedicated `exceptions.py` module.
- Raise in the service layer; catch and transform at the API/handler layer.
- Error responses must include: programmatic code, human-readable message, field-level detail when applicable.
- Structured logging at critical boundaries: API entry, DB failures, external calls.

---

## 6. Development vs Consumer Installation

### Development (this repository)

- `docs/` is Spine's own memory bank, versioned in this **public** repository. Never write confidential content into it: client or employer names, private project names, local paths outside this repo, metrics from private projects, secrets. Refer to consumer projects generically ("a consumer project", "onboarding-hub").
- `docs/documentation/` (personal notes) and `docs/discovery/` (third-party research clones) stay local (ignored by git)
- `.cursor/`, `CLAUDE.md`, and root `opencode.json` are local dev configs (ignored by git)
- Version changes in `templates/`, `commands/`, `skills/`, `rules/`, `AGENTS.md`
- Use `docs/memory/` to track Spine's own development progress
- `templates/opencode.json` is the canonical template for consumer projects

**Dogfooding: install Spine into this repo.** This repository is also a Spine consumer (its local `docs/memory/` tracks Spine's own work). Wire it so sessions load the three rules, the `/spine-*` commands and the core skills:

```bash
python3 scripts/spine.py install --core --project-root=.
python3 scripts/spine.py install --add-skill=grill-me --project-root=.   # optional
```

The installer detects the self-install (project root is the Spine clone) and keeps `.spine`, `.agents/`, `.cursor/`, `.claude/` and `.opencode/` ignored, so the framework repo never versions its own wiring. The wired rules and commands are links into the working tree: agents follow whatever branch is checked out, including unfinished rule edits on a feature branch.

### Consumer installation (v1.3 — project-only)

Spine installs **per project only**. There is no global installer (`--global` and `--project` flags were removed in v1.3.0).

**Setup flow (default — vendor install on every OS):**

```bash
# 1. Clone Spine once on the machine (outside consumer trees)
git clone https://github.com/fjuste/spine.git ~/Workspace/ide/spine

# 2. From consumer project root — copies Spine into .spine/, writes the IDE trees as real
#    files and installs the git pre-commit memory check (--no-pre-commit skips it)
python3 ~/Workspace/ide/spine/scripts/spine.py install
python3 ~/Workspace/ide/spine/scripts/spine.py install --core

# Symlink wiring instead (Linux and macOS only): .spine links the clone, .agents/ ignored
python3 ~/Workspace/ide/spine/scripts/spine.py install --symlink

# Hybrid: physical copies of applied trees; .spine stays symlink (gitignored)
python3 .spine/scripts/spine.py install --copy
python3 .spine/scripts/spine.py install --copy --update

# 4. In the agent IDE (slash commands exist only after step 3)
/spine-bootstrap  # deep assessment; fill docs/memory/ global + progress (agent-optimized context)
/spine-plan       # first delivery task and plan
```

**Bootstrap vs plan:** `/spine-bootstrap` builds agent context (code assessment, alterations, risks, opportunities in `global/`). It does not modify `roadmap.md` or create `active_tasks/`. `/spine-plan` owns delivery planning.

Readiness: `python3 .spine/scripts/spine_validate.py bootstrap`

**Validators** live in `scripts/spine_validate.py` (cross-platform, stdlib-only Python 3.9+; subcommands `task`, `bootstrap`, `mkdocs`, `memory`). Change installer and validator behavior only in `scripts/spine.py` (package `scripts/spine_cli/`) and `scripts/spine_validate.py`. On Windows use `py -3` or `python` when `python3` is unavailable.

After step 2, only `python3 .spine/scripts/spine.py install` works from the terminal — `/spine-*` commands are not available until step 3 creates IDE command/workflow trees.

**Update an existing consumer project (symlink or hybrid; the vendor update is below):**

```bash
python3 .spine/scripts/spine.py update
# or explicitly:
python3 .spine/scripts/spine.py install --update
python3 .spine/scripts/spine.py install --copy --update
```

A symlink project keeps its wiring on `update` and `install --update` and the run prints one `HINT:` line naming `install --force`; it is never converted automatically. Self-install (project root is the Spine clone) always stays symlink.

**Update a vendor project (`.spine-vendor`) from the Spine clone:**

```bash
python3 ~/Workspace/ide/spine/scripts/spine.py update --project-root=/path/to/project
```

It refuses (exit 1, nothing written) a project outside a git work tree, modified tracked files (untracked files do not block) and a branch other than `develop`; then pulls the clone (`--ff-only`, `--no-pull` skips), refreshes `.spine/` and the IDE trees, rewrites `.spine-vendor` and **never commits**: it prints a `Changed:` summary and `git add … && git commit -m "chore: update vendored Spine"` for the pilot. `--spine-dir=PATH` overrides the source. Run from a vendored `.spine`, it stops and prints the command to run from the clone. `install --update` on a vendor project applies the same refusals (no pull). Logic: `scripts/spine_cli/update.py`.

**Vendor mode (the default `install`; copy files including `.spine/` directory, commit into the consumer repo):** Spine itself is versioned inside the consumer (no per-machine clone). Differs from `--copy`: vendor materializes `.spine/` as a real directory + `.spine-vendor` marker. The `vendor` subcommand is an alias of the default `install`.

```bash
# Install (maintainer) — copies .spine + materializes IDE trees as real files
python3 ~/Workspace/ide/spine/scripts/spine.py install
# Convert an existing symlink project (explicit --force, without --update):
python3 .spine/scripts/spine.py install --force

# Commit vendored trees, then teammates use git clone / pull only
# Update from the upstream clone (clean develop; review, then commit):
python3 ~/Workspace/ide/spine/scripts/spine.py update --project-root=.
# alias: spine.py vendor --update --spine-dir=~/Workspace/ide/spine --project-root=.
```

**Windows:** the same `install` vendors. `py -3 C:\tools\spine\scripts\spine.py install --project-root=C:\dev\my-project`. Python 3.9+ is required. `--symlink`, `--copy` and `--rsync` are refused there.

Full notes: README § **Vendor install (default)** (incl. **Windows**).

#### What `spine.py install` creates

Layouts other than the default (`--symlink`, `--copy`):

| File | Source | Versioned? (`--symlink`) | Versioned? (`--copy`) |
|---|---|---|---|
| `docs/` | `templates/docs/` | Yes | Yes |
| `opencode.json` | template merge | Yes | Yes |
| `.cursor/`, `.claude/`, `.opencode/` | wiring | Yes (rel. symlinks) | Yes (real files) |
| `.agents/skills|rules` | wiring | No (`.agents/` ignored) | Yes (real files) |
| `.spine` | `spine.py install` | No (symlink) | No (symlink) |

#### What the default `spine.py install` (vendor) creates

| File | Source | Versioned in consumer project? |
|---|---|---|
| `docs/` | `templates/docs/` (seed only; never overwrite existing) | Yes |
| `opencode.json` | merge from template | Yes |
| `.spine/`, `.agents/`, `.cursor/`, `.opencode/`, `.claude/`, `.spine-vendor` | Real file copies | Yes (vendor mode) |

#### Consumer project structure (symlink wiring)

```
PROJECT_ROOT/
├── .spine                  → Spine repository (symlink)
├── .agents/skills/         catalog symlinks plus /spine-* skill bundles
├── .agents/rules/          core rules (Antigravity)
├── .cursor/rules/          core rule symlinks
├── .cursor/commands/       → .spine/commands/
├── .cursor/skills/         → .agents/skills/
├── .opencode/commands/     → .spine/commands/
├── .opencode/agents/       per-file symlinks to .spine/agents/
├── .claude/rules/          core rule symlinks
├── .claude/skills/         → .agents/skills/
├── opencode.json           (3 .spine/rules paths + compaction)
├── docs/memory/...         (memory bank)
└── docs/mkdocs/...         (optional — MkDocs public-facing docs)
```

**Skill management:**

```bash
python3 .spine/scripts/spine.py install --list-skills
python3 .spine/scripts/spine.py install --add-skill=grill-me
python3 .spine/scripts/spine.py install --remove-skill=astro
python3 .spine/scripts/spine.py install --skills=python-patterns,fastapi-pro
python3 .spine/scripts/spine.py install --skills=all             # explicit all (default)
python3 .spine/scripts/spine.py install --skills=core            # minimal 5-skill profile
python3 .spine/scripts/spine.py install --update
python3 .spine/scripts/spine.py install --uninstall
python3 .spine/scripts/spine.py install --targets=cursor,opencode,claude,antigravity
python3 .spine/scripts/spine.py install --symlink --targets=cursor,opencode,claude,antigravity
python3 .spine/scripts/spine.py install --copy --targets=cursor,opencode,claude,antigravity
python3 .spine/scripts/spine.py install --with-mkdocs     # non-interactive MkDocs (prompt: answer yes during install)
python3 .spine/scripts/spine.py install --no-pre-commit   # skip the git pre-commit memory check (installed by default)
python3 .spine/scripts/spine.py update --with-pre-commit  # add the hook to an existing project that lacks it
python3 .spine/scripts/spine.py install --pre-commit-uninstall
```

**Core skills** (the `--core` profile):

- `writing-plans`
- `executing-plans`
- `test-driven-development`
- `systematic-debugging`
- `verification-before-completion`

**Trial skill (opt-in):** `grill-me` — conditional discovery before `/spine-plan`; sharpens domain language and promotes terms to `domain-glossary.md`. Install with `--add-skill=grill-me`.

**Greenfield kickoff:** `spine_validate.py bootstrap` prints `greenfield: yes|no` (no code outside Spine wiring, `docs/`, README/LICENSE; logic `is_greenfield` in `scripts/spine_validate.py`). On `yes`, `/spine-bootstrap` reads `.spine/skills/project-kickoff/SKILL.md` and interviews the pilot (grill-me protocol, reference products with URLs, stack, hosting, security) in place of the code assessment, filling `global/*` and decision entries. It reads the skill from `.spine`, so it works without installing it or grill-me; it never writes `roadmap.md`, tasks or code.

### Memory Bank v2.1 (consumer)

Operational source of truth: `docs/memory/`. Canonical spec: `rules/02-memory-bank.md`. Tags: `docs/governance/memory-tags-policy.md`.

```
docs/memory/
  global/           # Stable narrative
  ledger/
    roadmap.md
    progress.md     # Current state only
    decisions/      # One file per decision + generated INDEX.md
    learnings/      # One file per LEARN-NNN + generated INDEX.md
    deliveries/     # One file per delivery + generated INDEX.md
  epics/            # One file per epic (<prefix>-E<NN>-<slug>.md), created by /spine-epic
  active_tasks/     # Open work only
  completed_tasks/  # DONE (moved by `task close` at harvest)
```

**Task IDs:** `<prefix>-NNN` (`fj-001`), allocated by `python3 .spine/scripts/spine.py task next-id`: prefix from `git config spine.prefix`, else the initials of `git config user.name`; sequence per prefix over `active_tasks/` and `completed_tasks/`. Legacy `NNN` files stay valid (no migration); new branches are `feature/<task_id>-<name>`. Known limits: one developer on two branches can still collide on their own prefix; two developers with the same initials must set `spine.prefix`. Logic: `scripts/spine_cli/task_ids.py`.

**Epics:** Goal → Epic → Task. `/spine-epic I<n>` turns one Idea Bank item into `epics/<prefix>-E<NN>-<slug>.md` (goal, acceptance criteria, decomposition rationale; never a task list or a stored status) plus one task file per task (`task new --epic`) carrying `epic: <epic_id>`, `depends_on: [<task_id>, …]` and the inherited `roadmap_idea`; it plans every task behind one approval gate, and a re-run plans the tasks `epic status` lists as `Unplanned`. Dependencies live only in task frontmatter. `python3 .spine/scripts/spine.py epic status <epic_id>` derives the status and lists ready, blocked and done tasks; `epic next-id` allocates `<prefix>-E<NN>` (prefix as for task IDs); `python3 .spine/scripts/spine_validate.py epic [PATH]` checks cycles, unknown dependencies, missing epic files and epic frontmatter. `/spine-plan` re-plans one task in place and warns when its dependencies are not done. `/spine-execute <epic>` runs the ready tasks one at a time, one fresh subagent each, and stops at the first failure. Parallel runs (worktrees) and a verifier are a follow-up (roadmap I32). Logic: `scripts/spine_cli/epics.py`; spec: `rules/02-memory-bank.md` § Epics.

**Task files:** Obsidian-style YAML frontmatter (`task_id`, `title`, `goal`, `status`, `tags`, `branch`, `base`, `roadmap_idea`, `created_at`, `updated_at`, …). Template: `templates/docs/memory/active_tasks/_task-template.md`.

**Tiered SYNC:**

| Tier | When | Read |
|------|------|------|
| Core | Every session | `spine.py memory digest` (fallback: global 1–6, progress Current state, open `active_tasks/`) |
| Extended | Plan, harvest, ambiguous scope | `roadmap.md`, `ledger/deliveries/INDEX.md` |
| On demand | Debugging, recurrence | `ledger/learnings/INDEX.md`, `ledger/decisions/INDEX.md`, `completed_tasks/` |

**Ledger entries:** one file per decision, learning and delivery under `ledger/{decisions,learnings,deliveries}/` with frontmatter (one-line `summary:` ≤ 160 chars, `tags`, `task`, `superseded_by` for decisions). `python3 .spine/scripts/spine.py memory index` regenerates each committed `INDEX.md`; `.gitattributes` gets `docs/memory/ledger/*/INDEX.md merge=union`. Legacy single files (`global/decision-log.md`, `ledger/learnings.md`, the legacy delivery log in `progress.md`) stay frozen until `python3 .spine/scripts/spine.py memory migrate` splits them: a dry run by default (entries to create, placeholders, dropped preamble, unparsed lines, ID conflicts); `--apply` writes the entries, removes the legacy files and the Delivery log section, runs `memory index`, and refuses while unparsed lines or conflicts remain. Spec: `rules/02-memory-bank.md` § Ledger entries.

**Memory digest** (Core SYNC): `python3 .spine/scripts/spine.py memory digest` prints a compact view of `docs/memory/` — Current state, one line per open task (`NNN | STATUS | title — goal` for IN_PROGRESS/REVIEW, `NNN title` under a Planning label for PLANNING), each narrative file's `summary:` frontmatter (outline when missing), ledger entry counts with the newest 5 titles, Extended-tier pointers, and a `Pilot language: <tag>` line first when `git config spine.language` is set (an invalid value prints a one-line warning instead). Output goes to stdout only; nothing is written. When summaries are missing, a closing `SETUP:` block asks the agent to write them for a few files per session (largest first, `--budget` source chars, default 60,000), so existing projects set up over their next sessions without a migration step. The edit is pre-approved, read-only tasks included: the agent changes only the `summary:` field and lists the files in its reply. `python3 .spine/scripts/spine.py memory stats` prints chars per memory file, the legacy Core SYNC total and the digest size. Both accept `--project-root=PATH`.

**Pilot brief:** `python3 .spine/scripts/spine.py brief` shows the human pilot where the project is and what to do next, at zero tokens: a header (project, branch, clean tree or uncommitted change count, date), WHERE WE ARE (active roadmap goal from the newest task's `roadmap_idea`, IN_PROGRESS tasks), RECENT STORY (newest 5 deliveries, each with its optional one-line `why:` from the delivery entry), WAITING ON YOU (REVIEW tasks to harvest, open-task warnings) and NEXT STEP (the `next_step`, `next_command` and `next_alternatives` fields that `/spine-harvest` and `/spine-plan` write in `progress.md` frontmatter; the digest shows the step first in Current state). Items link to their files: OSC 8 hyperlinks in a terminal, plain relative paths otherwise. Nothing is written; `--project-root=PATH` is accepted. Rule 01 tells agents to run it and show the output verbatim when the pilot asks where the project stands or what is next.

**Preflight:** `python3 .spine/scripts/spine.py preflight [--task PATH] [--no-fetch]` fetches `origin` and compares the branch with its upstream and `origin/<base>`; exit `0` clean, `1` behind (blocked), `2` warn (offline, branch mismatch, not git). `/spine-plan` and `/spine-epic` run it first; `task start` replaces it in `/spine-execute` for a task (epic mode runs it once before the loop); `task close` makes no network call; `task ship` fetches before the merge. Logic lives in `scripts/spine_cli/preflight.py`.

**Lifecycle verbs:** the mechanical steps of the delivery cycle are five `spine.py task` verbs; the model keeps the text work (the plan, the delivery text, learnings, decisions, the commit message). `task new` creates the `PLANNING` task file (ID, branch, dates) and links its Idea Bank row (`--idea`) or its epic (`--epic`, `--depends-on`). `task start` fast-forwards `develop`, creates or switches to the task branch and sets `IN_PROGRESS`. `task review` runs the Completion Gate and sets `REVIEW`. `task close` sets `DONE` with `completed_at`, moves the file to `completed_tasks/`, writes the delivery skeletons, updates the Idea Bank and the indexes, and makes no network call. `task ship` regenerates the indexes, commits the delivery (`-m` takes the Conventional Commits message), syncs `develop` with `origin` (fast-forward only), merges the branch into `develop` and deletes it. Every verb accepts `--dry-run` (prints what it would do, writes nothing) and exits `0` ok, `1` blocked (nothing written; the message names the fix) or `2` warn (done, needs a look); a re-run after an interruption finishes what is missing; a verb never pushes.

**Minimum `.spine`:** the delivery commands need a `.spine` that has `spine.py task start|review|close|ship`; on an older clone run `python3 .spine/scripts/spine.py update`.

**Roadmap completion dates:** every `Done` idea and `Achieved` goal in `roadmap.md` carries an ISO `Completed on` date, and a derived `## Completed milestones` table lists them newest first. `python3 .spine/scripts/spine.py roadmap dates [--apply]` (dry run by default) fills missing dates from `completed_tasks/` (an idea's date is the largest `completed_at` among its tasks) or a single Review Log row, rebuilds the table and lists ambiguous cases for a human; `/spine-harvest` (step 5.1) and `/spine-roadmap --review` run it. `spine_validate.py memory` fails on a `Done`/`Achieved` item without an ISO date once the roadmap has the section; legacy roadmaps only warn until migrated.

**Memory budgets:** `python3 .spine/scripts/spine_validate.py memory` warns (exit 0) when the digest, Current state or an on-demand memory file exceeds its budget (`rules/02-memory-bank.md` § Memory budgets). It also names open tasks a human should close: no valid `status:`, REVIEW not updated in over 14 days, DONE never moved to `completed_tasks/`. `/spine-harvest` compacts Current state and reports the rest as follow-ups.

**Pre-commit memory check (default on `install`):** a git `pre-commit` hook runs `python3 .spine/scripts/spine_validate.py staged` on the staged snapshot of `docs/memory/`. It blocks staged task files that break the task contract, changed ledger entries with a missing or over-160-char `summary:` and a stale or missing `INDEX.md` in a ledger folder the commit touches; budget and open-task problems only warn. Pure renames and untouched files are not checked. `install` (vendor and `--symlink`) installs it by default and `--no-pre-commit` skips it; `install --update` and `update` never add a missing hook, `update --with-pre-commit` does; remove with `install --pre-commit-uninstall` or `spine.py uninstall`. Agents never bypass it with `--no-verify`: fix, `git add`, commit again. Full guide: README § **Pre-commit memory check**.

**Harvest outcomes:** `task close` sets `status: DONE`, moves the task to `completed_tasks/`, writes the delivery skeleton and regenerates the indexes; the model fills the delivery entry and adds learning and decision entries when applicable; `task ship` commits and merges. When `roadmap_idea` is set, `task close` updates the Idea Bank Status (`Done` / still `In Progress`); suggest `/spine-roadmap --review` for ICE re-score.

### OpenCode configuration (consumer)

Canonical template: `templates/opencode.json`

- **3 instructions** (local `.spine/rules/` paths, opt-in per project):
  - `01-core-protocol.md`
  - `02-memory-bank.md`
  - `03-code-quality.md`
- **No pinned model:** the template sets no `model` or `small_model`; the consumer's OpenCode default applies
- **default_agent:** `ask` (read-only exploration first; switch to `build` for implementation)
- **agent.ask** — read-only primary; `prompt: "{file:.spine/agents/ask.md}"`; deny `edit`, `todowrite` and `task`
- **permission:** allows `websearch`, `webfetch`, `bash`, `question`, `todowrite`, `skill`
- **compaction:** `auto: true`, `prune: false`, `tail_turns: 4`, `preserve_recent_tokens: 32000`, `reserved: 4000`
- **Never** add Spine `instructions` to global `~/.config/opencode/opencode.json`
- Rules match the installed `.spine` clone (no remote fetch); `update` drops the legacy GitHub rule URLs and adds the local paths (`scripts/merge-opencode.py`)
- Set `model` / `variant` per project if needed, per [OpenCode models](https://opencode.ai/docs/models/) (`opencode models` CLI)

**Model tiers:** every command in `commands/` sets `model-tier: deep|standard`, `agent: spine-deep|spine-standard` and `subagent: false`. `scripts/spine_cli/workflow_skills.py` maps the tier to the Claude Code `model:` alias (`deep` → `opus`, `standard` → `sonnet`) in the generated `SKILL.md`. `templates/opencode.json` defines `spine-deep` and `spine-standard` without a `model`; `scripts/merge-opencode.py` adds missing ones to existing configs without overwriting consumer entries. Cursor cannot switch models: procedures carry a manual reminder. Details: README § **Model Tiers per Command**.

### Optional tooling

**MkDocs** (public-facing documentation layer — optional):

- Install CLI: `pip install mkdocs` (or `pip install mkdocs-material` for Material theme)
- Co-install: answer **yes** at MkDocs prompt during `python3 .spine/scripts/spine.py install` (or `--update` when integration incomplete); non-interactive: `--with-mkdocs` or `python3 .spine/scripts/spine.py update --with-mkdocs`
- Verify: `python3 .spine/scripts/spine_validate.py mkdocs`
- Uninstall: `python3 .spine/scripts/spine.py install --mkdocs-uninstall`
- Preview: `mkdocs serve -f docs/mkdocs/mkdocs.yml`
- Full guide: README § **Optional: MkDocs**

**Spine vs MkDocs:** memory bank (`docs/memory/`) is source of truth for scope and delivery; MkDocs generates public-facing documentation from `docs/mkdocs/` source files. Agents follow the `documentation-driven-development` skill when MkDocs is active. Harvest verifies the build (step 3.6) without blocking delivery.

## headroom (Context Compression)

Token budget is a constrained resource. Use Headroom MCP tools proactively to manage it.

Rules:
- Before reasoning over any tool output, file content, or search result larger than ~2000 tokens, call `headroom_compress` to shrink it and keep only the compressed form plus its hash
- When you need the original details later, call `headroom_retrieve` with the hash (optionally filtered by `query`)
- Prefer compressing large `read`, `grep`, `glob`, `bash`, and web fetch results rather than keeping the full text in context
- Do NOT compress small outputs (< ~2000 tokens) or content you will reference immediately in the next turn — the compression overhead is not worth it
- Never paste full large JSON artifacts into context — compress first or query targeted slices

### Slash commands

Available in `commands/`:

- `scripts/spine.py` — deterministic setup: symlinks, `docs/` seed, `opencode.json`, MkDocs opt-in and the pre-commit hook (`install` vendors by default, `--symlink`, `--no-pre-commit`; `update`, `vendor`, `uninstall`)
- `/spine-update` — safe refresh via `python3 .spine/scripts/spine.py update`
- `/spine-bootstrap` — initial assessment and memory bank fill
- `/spine-epic` — break one Idea Bank item into an epic and plan every one of its tasks (`deep`; one approval gate)
- `/spine-plan` — task plan in memory bank via `task new` (native Plan draft as input; conditional `@grill-me` discovery); re-plans one epic task in place
- `/spine-execute` — implement one task (`task start` to `task review`) or, given an epic, every ready task of it
- `/spine-harvest` — consolidate learnings and close the task with `task close` (Part A, docs), then `task ship` commits, merges into `develop` and returns to it (Part B, git; never pushes)
- `/spine-roadmap` — fill or update roadmap with GIST-informed Goals and ICE-scored Idea Bank
- `/spine-commit` — commit with branch safety checks
- `/spine-promote` — GitFlow branch promotion

### Gitignore in consumer projects

**Versioned:** `opencode.json`, `docs/`
- `docs/mkdocs/mkdocs.yml` and `docs/mkdocs/*.md` source files (versioned); `docs/mkdocs/site/` (gitignored)

**Machine-specific (gitignored, `--symlink` installs only):** `.spine` (symlink to local Spine clone) and `.agents/`.

**Committable IDE trees:** `.cursor/`, `.claude/`, `.opencode/` — and with `--copy`, also `.agents/` (skills and rules as real files). `spine.py install --update` strips obsolete ignores for those paths.

**Vendor mode (the default):** also commits `.spine/` as a real directory plus `.spine-vendor` (not gitignored).

**Non-Spine projects** omit the Spine rules from `opencode.json` and do not run the install script. They remain free of Spine rules.
