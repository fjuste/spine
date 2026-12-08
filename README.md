# SPINE

SPINE is the backbone framework on top of which agents operate.

It is a reusable instruction and workflow repository for local projects, designed for one developer or a small team, with predictable execution, low coupling, and pragmatic quality controls. It started as a personal operating system and is now shared with the community.

## Why SPINE Exists

This repository centralizes:
- delivery workflow (adapted GitFlow, one feature branch per task);
- skill governance (minimal allowlist and controlled trials);
- quality guardrails (test-first validation discipline);
- memory-bank structure for context, decisions, and continuous learning.

The goal is to avoid rebuilding process from scratch on every new repository.

## Core Principles

- Simplicity first: no overengineering.
- Minimal rules, but non-optional.
- Opt-in per project: Spine rules are only loaded when a project explicitly opts in.
- Every delivery leaves quality evidence (test + memory + decision).
- Lessons learned become operational standards.

## Repository Layout

```text
spine/
├── templates/
│   ├── opencode.json (canonical consumer OpenCode config)
│   └── docs/
│       ├── memory/ (empty templates for bootstrap)
│       ├── governance/
│       ├── quality/
│       └── workflow/
├── docs/ (Spine's own memory bank - versioned, public)
├── commands/
│   ... (execution command templates)
├── agents/
│   ... (OpenCode agent definitions, e.g. ask.md)
├── skills/
│   ... (curated skill repository)
├── rules/
│   ... (source-of-truth rules in .md)
├── scripts/
│   ... (spine.py, spine_validate.py)
└── tests/
```

## Setup

Spine installs **per project only**. On every OS, `install` vendors Spine into the project: `.spine/` is a real directory copied from a local Spine clone, and rules, commands, and skills are real files you commit. `install --symlink` keeps the older symlink wiring (Linux and macOS only), and installing into the Spine clone itself always uses it.

### 1. Clone Spine (machine-local)

Clone the Spine repository once on your machine (outside consumer project trees):

```bash
git clone https://github.com/fjuste/spine.git ~/Workspace/ide/spine
```

### 2. Install Spine (Python)

From the consumer project root. Python 3.9+ is required (`python3` on Linux/macOS; `py -3` or `python` on Windows).

```bash
cd /path/to/my-project
python3 ~/Workspace/ide/spine/scripts/spine.py install
python3 ~/Workspace/ide/spine/scripts/spine.py install --core
python3 ~/Workspace/ide/spine/scripts/spine.py install --symlink
python3 ~/Workspace/ide/spine/scripts/spine.py install --no-pre-commit
```

`install` copies Spine into `.spine/` (no nested `.git`), writes the IDE trees as real files, seeds `docs/`, merges `opencode.json`, writes the `.spine-vendor` marker and installs the git pre-commit memory check (see **Pre-commit memory check**). Use `--spine-dir=PATH` if the clone is not the repo that contains `spine.py`, `--no-pre-commit` to skip the hook, or `--dry-run` to preview. `vendor` is an alias of the default `install`.

A new project gets the six core skills (see **Skill Governance**); `--skills=all` installs the whole catalog and `install --add-skill=<name>` adds one later.

The other layout, Linux and macOS only: `--symlink` links `.spine` to the clone and wires the IDE trees with symlinks; it is refused on Windows (see **Windows** below). The `--copy` and `--rsync` layouts were removed: both flags exit 1, and a project still in either layout is converted to vendor by its next `update` (see **5. Updating**).

A project that already uses symlink wiring keeps it: `update` and `install --update` leave `.spine` a symlink and print one `HINT:` line. Convert it to the vendor layout only on purpose, with `install --force` (see **Vendor install (default)**).

> **Important:** Slash commands (`/spine-bootstrap`, `/spine-plan`, etc.) are **not** available until this step completes.

`spine.py install` is idempotent — existing `docs/` content is never overwritten. `install --update` reconciles wiring and does **not** `git pull`. Pulling is `spine.py update`.

**Symlink wiring (`install --symlink`, Linux and macOS)** creates:

```text
PROJECT_ROOT/
├── .spine              → Spine repository (gitignored symlink)
├── .agents/skills/     catalog symlinks plus /spine-* skill bundles (gitignored)
├── .agents/rules/      core rule symlinks (Antigravity)
├── .cursor/rules/      core rule symlinks (committable)
├── .cursor/commands/   command symlinks (committable)
├── .cursor/skills/     → .agents/skills/ (committable)
├── .opencode/commands/ command symlinks (committable)
├── .opencode/agents/   agent symlinks (committable)
├── .claude/rules/      core rule symlinks (committable)
├── .claude/skills/     → .agents/skills/ (committable)
├── opencode.json       created or merged (versioned)
└── docs/               memory bank templates (versioned)
```

The default `install` produces the vendor layout in **Vendor install (default)** (real files, committed, marked by `.spine-vendor`).

#### Platform wiring matrix

| Spine artifact | Cursor | OpenCode | Claude Code | Antigravity |
|---|---|---|---|---|
| `skills/` | `.cursor/skills` | (hub) | `.claude/skills` | `.agents/skills/` |
| `rules/` | `.cursor/rules` | `.spine/rules/` paths in `opencode.json` | `.claude/rules` | `.agents/rules/` |
| `commands/` (slash) | `.cursor/commands` | `.opencode/commands` | `.claude/skills/<name>/` via hub | `.agents/skills/<name>/` |

Claude Code and Antigravity invoke `/spine-*` as skills. The installer writes `.agents/skills/<name>/SKILL.md` for each file in `commands/`. Claude Code reads that bundle through `.claude/skills`, which points at the hub. Cursor and OpenCode keep the command files themselves.

### 3. Bootstrap (IDE, recommended)

Open (or reload) the project in your agent IDE, then run:

```
/spine-bootstrap
```

`/spine-bootstrap` performs a **deep assessment** of the codebase, then fills memory bank templates with **agent-optimized** detail: `global/*` (including project-specific alterations, known risks, and unplanned opportunities), and `progress.md` Current state. It does **not** fill `roadmap.md`, create active tasks, or produce delivery plans — use `/spine-plan` next.

**Starting from an empty repo (kickoff):** when the readiness check prints `greenfield: yes` (only Spine wiring, `docs/`, README or LICENSE exist), there is no code to assess. `/spine-bootstrap` then runs the `project-kickoff` interview in place of the assessment: one question at a time with a recommended answer (the `@grill-me` protocol), covering product and users, problem and success, **reference products** (similar products, competitors and URLs of sites you like, and what to copy or avoid in each), MVP scope, domain terms, stack, hosting, security (auth, data, LGPD), testing, observability and team workflow. Any topic can be answered "decide later" and lands in Known Risks. A briefing passed after `/spine-bootstrap` pre-answers topics. The answers fill `global/*` and decision entries for hard-to-reverse choices; it still never writes `roadmap.md`, tasks or code. Next: `/spine-roadmap`, then `/spine-plan` for the scaffold.

Readiness check: `python3 .spine/scripts/spine_validate.py bootstrap`. Validators are cross-platform Python 3.9+; on Windows use `py -3` or `python` when `python3` is unavailable.

Requires install complete.

**Prerequisites for slash commands:** `python3 /path/to/spine/scripts/spine.py install` from the project root. If slash commands are missing in the IDE, run that command from the terminal, then reload the project.

#### Manual `opencode.json` (alternative)

Each Spine project opts in via `opencode.json` with `instructions` pointing to the rules of its local Spine clone:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "default_agent": "ask",
  "instructions": [
    ".spine/rules/01-core-protocol.md",
    ".spine/rules/02-memory-bank.md",
    ".spine/rules/03-code-quality.md"
  ],
  "compaction": { "auto": true, "prune": false, "tail_turns": 4, "preserve_recent_tokens": 32000, "reserved": 4000 },
  "agent": {
    "ask": {
      "mode": "primary",
      "prompt": "{file:.spine/agents/ask.md}",
      "permission": { "edit": "deny", "todowrite": "deny", "task": "deny" }
    }
  }
}
```

The template pins no model: OpenCode uses your configured default. Add `model` (and per-agent `model` / `variant`) in the project file if you want one.

Canonical full template (with the `permission` block and the full `ask` agent): [`templates/opencode.json`](templates/opencode.json). Ask loads its prompt from `.spine/agents/ask.md` via `{file:...}` (`.spine` may be a symlink or a vendored directory). `python3 .spine/scripts/spine.py install` also places the file in `.opencode/agents/` for OpenCode-native discovery: a real file in the default vendor mode, a symlink with `--symlink`.

> **Why local paths?** The rules come from the same `.spine` clone as the commands and scripts, so they always match the installed version: an older clone never receives rules that name scripts it lacks. The version is whatever `.spine` holds (pull, checkout a tag, or vendor it). `opencode.json` stays plain JSON, safe to commit. Like the other wiring, the paths resolve only where `.spine` exists (run `spine.py install` on a fresh clone).
>
> Projects created with the old GitHub URLs (`https://raw.githubusercontent.com/...`) migrate on the next `spine.py update` or `install`: the merge drops Spine's rule URLs and adds the `.spine/rules/` paths, keeping every other instruction.

> **Important:** Never add Spine `instructions` to global `~/.config/opencode/opencode.json`. Rules and agents are opt-in per project only (`opencode.json` + `.opencode/agents/`).

### 4. Non-Spine projects

Projects that do not follow Spine simply omit the Spine rules from their `opencode.json`. They do not need `.spine` or `spine.py`.

### 5. Updating

Vendor installs (the default, `.spine-vendor` present) update from the Spine clone on the machine:

```bash
python3 /path/to/spine/scripts/spine.py update --project-root=/path/to/project
```

It refuses (exit 1, nothing written) a project outside a git work tree, modified tracked files (untracked files do not block) and any branch other than `develop`. Then it pulls the clone (`git pull --ff-only`; `--no-pull` skips it), refreshes `.spine/` and the IDE trees, rewrites `.spine-vendor`, merges `opencode.json`, and **never commits**: it ends with a `Changed:` summary and the line `git add … && git commit -m "chore: update vendored Spine"`, so you review the diff first. `--spine-dir=PATH` picks another clone; `vendor --update --spine-dir=PATH` is an alias. Run from the project's vendored `.spine` (`python3 .spine/scripts/spine.py update`), it stops and prints the command to run from the clone (the `source=` path in `.spine-vendor`, or `<path-to-spine-clone>` when that path is not on this machine). `install --update` on a vendor project applies the same refusals and does not pull.

**Removed layouts.** A project still in the removed `--copy` (hybrid: `.spine` symlink, IDE trees as real files) or `--rsync` (real `.spine` without `.spine-vendor`) layout is converted to vendor by its next `update` (or `install --update`), run from the clone on a clean `develop`, as above. The same refusals apply, the installed skills are kept, the `.spine` and `.agents/` ignores leave `.gitignore`, `.spine-vendor` is written, and nothing is committed: review the diff and run the printed `git add … && git commit` line. Run from an rsync project's own `.spine`, `update` stops and prints the command with `<path-to-spine-clone>`.

Symlink installs, from the consumer repository:

```bash
python3 .spine/scripts/spine.py update
```

This pulls the Spine clone (`git pull` through the symlink), reconciles wiring (`install --update --force`), syncs `opencode.json`, and preserves `docs/memory/`, with no branch or clean-tree check. A symlink project stays on symlink wiring and `update` prints `HINT:` with the `install --force` command that converts it to vendor.

On Windows the vendor update is `py -3 C:\tools\spine\scripts\spine.py update --project-root=C:\dev\my-project`. `update` and `install --update` never add the pre-commit hook to a project that lacks it; `update --with-pre-commit` does.

- **Rules:** OpenCode reads them from `.spine/rules/`, so they change with the Spine clone; `update` also migrates old GitHub rule URLs to those paths.
- **Skills and commands:** symlink `update` reconciles links after the pull. Vendor update overwrites the copied trees from the clone that runs it.

Optional update modes:

```bash
python3 .spine/scripts/spine.py update --dry-run
python3 .spine/scripts/spine.py update --replace-opencode
```

## Vendor install (default)

`spine.py install` vendors Spine on every OS, so the consumer repo carries Spine as **real files** (share via `git clone` with no per-machine Spine clone for day-to-day use). The `vendor` subcommand is an alias of the same install; pass `--symlink` (Linux and macOS) for symlink wiring instead.

Vendor mode copies Spine into `.spine/` (no nested `.git`) and materializes `.agents/`, `.cursor/`, `.opencode/`, and `.claude/` as real files. Those trees are intended to be **committed**.

### Install (maintainer)

```bash
cd /path/to/consumer-project
python3 /path/to/spine/scripts/spine.py install
# no pre-commit hook: add --no-pre-commit
```

On Windows, see **Windows** below.

If the project already has symlink-mode Spine, `install --update` and `update` keep it. Convert it on purpose with an explicit `--force` (without `--update`):

```bash
python3 .spine/scripts/spine.py install --force
```

Then commit:

```bash
git add .spine .agents .cursor .opencode .claude .spine-vendor docs opencode.json .gitignore
git commit -m "chore: vendor Spine into project"
```

Teammates only need `git pull` — no symlink privilege and no local Spine clone for IDE use.

### Update (maintainer)

Run `update` from the upstream Spine clone, on a clean `develop` (never from the project's own `.spine`, which stops with the command to run instead):

```bash
python3 /path/to/spine/scripts/spine.py update --project-root=/path/to/project
# review the diff, then run the line it prints, e.g.:
git add .agents .claude .cursor .opencode .spine .spine-vendor
git commit -m "chore: update vendored Spine"
git push
```

`vendor --update --spine-dir=/path/to/spine --project-root=.` is an alias of the same update.

`docs/memory/` content is never overwritten; `opencode.json` is merged non-destructively.

### Notes

- Marker file: `.spine-vendor` (signals vendor mode).
- Do **not** ignore `.spine`, `.agents/`, `.cursor/`, `.claude/`, or `.opencode/` in vendor mode (the script strips those ignores when present).
- MkDocs stays opt-in: the interactive prompt (terminal only) and `--with-mkdocs` work in vendor mode on every OS, including through `vendor`.
- The git pre-commit memory check is installed by default; `--no-pre-commit` skips it.
- Uninstall vendor trees (leaves `docs/` and `opencode.json`): `python3 .spine/scripts/spine.py uninstall`

### Windows

The same Python CLI is the Windows installer. [Python 3.9+](https://www.python.org/downloads/windows/) is required (`winget install Python.Python.3.12`). Use `py -3` or `python` when `python3` is not on PATH. On Windows, `install` uses vendor mode (real files, `.spine-vendor` marker), the same as every other OS. `--symlink` is refused there; `--copy` and `--rsync` were removed on every OS.

```powershell
py -3 C:\tools\spine\scripts\spine.py install --project-root=C:\dev\my-project
py -3 C:\tools\spine\scripts\spine.py update --project-root=C:\dev\my-project
py -3 C:\dev\my-project\.spine\scripts\spine.py uninstall --project-root=C:\dev\my-project
```

Then commit the trees exactly as in **Install (maintainer)** above. Run `update` from the upstream Spine clone on a clean `develop`, not from the project's vendored `.spine`; it never commits.

Limitations:

- `install --symlink` is refused on Windows (no symlink privilege).

## Optional: MkDocs

MkDocs is an optional **public-facing documentation** layer for consumer projects. **Spine** owns operational context (`docs/memory/`); **MkDocs** generates a static documentation site from `docs/mkdocs/`.

When active, agents follow the `documentation-driven-development` skill: update `docs/mkdocs/*.md` alongside code changes, and verify the build passes at harvest.

### Install CLI (once per machine)

```bash
pip install mkdocs
# or for Material theme:
pip install mkdocs-material
```

### Enable MkDocs (primary: interactive prompt)

During `python3 /path/to/spine/scripts/spine.py install` in a terminal (on an existing vendor project, `python3 /path/to/spine/scripts/spine.py update --project-root=.`; on a symlink project, `python3 .spine/scripts/spine.py install --update`), answer **yes** at the MkDocs prompt. No extra flags are required. The prompt runs in every layout and on every OS.

This seeds `docs/mkdocs/mkdocs.yml`, `docs/mkdocs/index.md`, `docs/mkdocs/architecture.md`, and runs `mkdocs build --strict` to verify.

**Non-interactive / CI only:**

```bash
python3 .spine/scripts/spine.py install --with-mkdocs              # full setup, no prompt
python3 .spine/scripts/spine.py install --no-mkdocs-prompt          # skip prompt (also skipped when not a TTY)
```

### Existing project already using Spine

Re-run the update and answer yes at the prompt (also offered when integration is incomplete):

```bash
cd /path/to/existing-project
python3 /path/to/spine/scripts/spine.py update --project-root=.   # vendor project (the default)
# symlink project: python3 .spine/scripts/spine.py install --update
```

**Non-interactive:** `python3 /path/to/spine/scripts/spine.py update --project-root=. --with-mkdocs` (vendor) or `python3 .spine/scripts/spine.py update --with-mkdocs` (symlink)

### Verify activation

```bash
python3 .spine/scripts/spine_validate.py mkdocs
```

Reports config, CLI, build status, and gitignore check.

Quick check:

```bash
test -f docs/mkdocs/mkdocs.yml && echo "MkDocs configured"
mkdocs build -f docs/mkdocs/mkdocs.yml --strict && echo "Build passes"
```

### Preview documentation

```bash
mkdocs serve -f docs/mkdocs/mkdocs.yml
# or:
cd docs/mkdocs && mkdocs serve
```

### Refresh build

After updating documentation files:

```bash
mkdocs build -f docs/mkdocs/mkdocs.yml
```

### Git policy

- `docs/mkdocs/site/` is machine-generated; add to project `.gitignore`.
- `docs/mkdocs/mkdocs.yml` and `docs/mkdocs/*.md` source files are safe to commit.
- `spine.py install --with-mkdocs` automatically adds `docs/mkdocs/site/` to `.gitignore`.

### Remove MkDocs

Remove templates and config only: `python3 .spine/scripts/spine.py install --mkdocs-uninstall`

### Troubleshooting

| Symptom | Fix |
|---|---|
| `mkdocs: command not found` | Install CLI: `pip install mkdocs` |
| Build fails with broken links | Check `docs/mkdocs/*.md` for valid relative links |
| `site/` appears in git status | Add `docs/mkdocs/site/` to `.gitignore` and re-run install |
| Documentation not updating at harvest | Ensure `docs/mkdocs/mkdocs.yml` exists; run harvest step 4e manually |

## Pre-commit memory check

A git `pre-commit` hook, installed by `spine.py install` by default, runs `python3 .spine/scripts/spine_validate.py staged` before every commit. It is agent-neutral: it stops memory-format errors whether Claude Code, Cursor, OpenCode, another agent or a human made them, at `git commit` instead of at harvest.

### What it checks

It reads the **staged snapshot** of `docs/memory/` (the index, not the working tree), so a fix that was never `git add`ed still blocks. A commit that stages nothing under `docs/memory/` is not checked and prints nothing.

| Blocks the commit (`ERROR:`, exit 1) | Prints only (`WARNING:`) |
|---|---|
| A staged task file in `active_tasks/` or `completed_tasks/` that breaks the task contract (same rules as `spine_validate.py task`) | Memory budgets (digest, Current state, narrative files) |
| A changed ledger entry with a missing or over-160-char `summary:` | Open tasks a human should close (no valid `status:`, stale REVIEW, DONE left in `active_tasks/`) |
| A missing or stale `INDEX.md` in a ledger folder the commit touches | |

Only files whose content changed are checked. A pure rename (`git mv` with no edit) is skipped, so a legacy task without frontmatter can be moved to `completed_tasks/` to close it; untouched older entries never block.

When it blocks: fix the files it names (`python3 .spine/scripts/spine.py memory index` for a stale `INDEX.md`), `git add` them, and commit again. Do not bypass it with `git commit --no-verify`.

### Enable

`python3 .spine/scripts/spine.py install` installs the hook by default, in vendor and `--symlink` layouts; there is no prompt. Skip it with `--no-pre-commit` (outside a git work tree the hook is skipped with a note). `--with-pre-commit` stays accepted and is what adds the hook to an existing project: `install --update` and `update` never add a missing hook, because an earlier opt-out cannot be told apart from an older install.

```bash
python3 .spine/scripts/spine.py install --no-pre-commit
python3 .spine/scripts/spine.py update --with-pre-commit
```

The installer writes a marked block (`# >>> spine pre-commit >>>` … `# <<< spine pre-commit <<<`) into the hook file git uses (`git rev-parse --git-path hooks`, so `core.hooksPath` and worktrees are honoured):

- no hook yet → a new `#!/bin/sh` hook, executable;
- an existing `sh`/`bash`/`zsh` hook → the block goes right after its shebang, the rest is kept;
- block already present → replaced in place (re-running install changes nothing);
- any other hook (no shebang, another interpreter, hook managers such as husky, lefthook or the `pre-commit` framework) → left untouched; the installer prints the line to add yourself: `python3 .spine/scripts/spine_validate.py staged || exit 1`.

The hook is machine-local (`.git/hooks` is not versioned): each clone enables it. When `.spine` or Python is missing, the hook prints a skip note and lets the commit through.

### Remove

```bash
python3 .spine/scripts/spine.py install --pre-commit-uninstall
```

Removes only the block; the hook file is deleted when nothing else remains. `python3 .spine/scripts/spine.py uninstall` removes it too.

## Migration from v1.2 and earlier

| Old setup | Action |
|-----------|--------|
| Ran `bash install.sh` (global mode, removed in v1.3) | Remove Spine symlinks under `~/.cursor/`, `~/.config/opencode/`, `~/.claude/` if no longer wanted |
| Ask agent in `~/.config/opencode/agents/` | Remove global symlink: `rm ~/.config/opencode/agents/ask.md`; use per-project `.opencode/agents/` via `python3 .spine/scripts/spine.py install` |
| Consumer without `.spine` | Run `python3 /path/to/spine/scripts/spine.py install` once from the project root. That creates `.spine` and wires the IDE trees. |
| Core-only skill symlinks | Nothing to do: `update` keeps the installed skills and adds `grill-me`, the sixth core skill |

### Migrating opencode.json (6 rules → 3)

If your consumer project still loads 6 Spine rules or an `AGENTS.md` in the system prompt, migrate to the token-optimized layout:

**What changed:**
- 6 rules in `opencode.json` → **3 core rules** (~79% smaller system prompt)
- `compaction` block added (current values in [`templates/opencode.json`](templates/opencode.json))
- Consumer projects no longer use `AGENTS.md` in the system prompt — context lives in `docs/memory/`

**Steps:**

1. Update the Spine clone: `git -C .spine pull origin master`
2. Update `opencode.json` — use [`templates/opencode.json`](templates/opencode.json) as the canonical source (3 `.spine/rules/` instructions + `compaction` block)
3. Or run `python3 .spine/scripts/spine.py update` (merge mode syncs `opencode.json` non-destructively); use `/spine-update` in the IDE only if slash commands are already installed (setup step 2)
4. Refresh Cursor rules: `python3 .spine/scripts/spine.py install --update --targets=cursor`
5. Remove consumer-root `AGENTS.md` if present (optional)
6. Restart the agent session

**3 core rules:**

| Rule | Responsibility |
|---|---|
| `01-core-protocol.md` | Execution cycle, definition of done, commits, guard rails |
| `02-memory-bank.md` | Structure and reading of `docs/memory/` |
| `03-code-quality.md` | Style, architecture, error handling, security |

Removed rules (`handoff-protocol`, `testing`, `gitflow`) remain available as on-demand skills or `docs/` workflow files.

## Cursor Setup

> **Cursor users:** Spine rules are installed per project in `.cursor/rules/` (supports `.md` and `.mdc`). No global Spine installer is provided.

## Compatibility (Claude Code and Other Tools)

SPINE works with Cursor, OpenCode, Claude Code and Antigravity via per-project wiring (`.cursor/`, `.opencode/`, `.claude/`, `.agents/`; see **Platform wiring matrix**). Pick targets with `--targets=cursor,opencode,claude,antigravity`. For other tools, adapt paths or file names to match the expected format.

## Memory Bank v2.1

Operational source of truth: `docs/memory/` (Markdown in git). Tag policy: `docs/governance/memory-tags-policy.md`.

```text
docs/memory/
  global/              # Stable narrative (brief, product, glossary, patterns, tech context)
  ledger/
    roadmap.md        # GIST-informed: Goals + Idea Bank with ICE scoring (optional; filled by /spine-roadmap)
    progress.md        # Current state only
    decisions/         # One file per decision + generated INDEX.md
    learnings/         # One file per LEARN-NNN + generated INDEX.md
    deliveries/        # One file per harvested delivery + generated INDEX.md
  epics/               # One file per epic (<prefix>-E<NN>-<slug>.md), created by /spine-epic
  active_tasks/        # Open work (PLANNING | IN_PROGRESS | REVIEW)
  completed_tasks/     # DONE tasks (moved by `task close` at harvest)
```

**Task IDs** are `<prefix>-NNN` (`fj-001`) so developers planning on different branches never collide: `python3 .spine/scripts/spine.py task next-id` prints the next one. The prefix is `git config spine.prefix`, else the initials of `git config user.name` ("Fernando Juste" → `fj`); the sequence is per prefix. Legacy `NNN` task files stay valid. Known limits: one developer planning on two branches at once can still collide on their own prefix, and two developers with the same initials must set `spine.prefix` (`git config spine.prefix fjs`).

**Pilot language** is how the agent talks to you, set once per person: `git config --global spine.language pt-BR` (a repo-local `git config spine.language <tag>` wins). The digest prints `Pilot language: <tag>` and rule 01 tells the agent to write chat replies, questions, approval gates and summaries in it. Memory files, task files, ledger entries, code, commit messages, generated content and script output stay English.

**Epics** group the tasks that deliver one Idea Bank item (Goal → Epic → Task). `/spine-epic I<n>` runs `@grill-me` on the idea, writes an epic file (`epics/fj-E01-<slug>.md`: goal, acceptance criteria, decomposition rationale; never a task list or a status) and one task file per task (`task new --epic`), plans every task (discovery in the main session, plan writing in a fresh subagent per task), then asks for approval once; a re-run plans only the tasks `epic status` lists as `Unplanned`. Each task names its epic and its dependencies in its own frontmatter (`epic: fj-E01`, `depends_on: [fj-002]`) and inherits the epic's `roadmap_idea`, so harvesting the last task closes the idea. `/spine-plan` re-plans one task in place. `/spine-execute <epic>` runs the ready tasks one after another, one fresh subagent each (`task start` to `task ship` per task), stops at the first failure and never pushes. `python3 .spine/scripts/spine.py epic status <epic_id>` derives the epic status (`PLANNING`, `IN_PROGRESS`, `DONE`) and lists the **ready** tasks (not done, every dependency done), the **blocked** ones and the done ones; `spine.py epic next-id` prints the next `<prefix>-E<NN>`; `python3 .spine/scripts/spine_validate.py epic [PATH]` fails on a dependency cycle, an unknown dependency, a task whose epic has no file and a malformed epic. Running tasks in parallel (orchestrator, git worktrees) is a later step; the ready list is its input.

**Task files** use Obsidian-style YAML frontmatter (`tags`, `status`, `goal`, `branch`, `base`, …). Reference template: `templates/docs/memory/active_tasks/_task-template.md`. Optional `## Implementation Plan` holds bite-sized Task/Step detail for `/spine-execute`. Two sections follow it: `## Execution notes` (dated, typed, append-only entries written by `/spine-execute` when each deviation, incident, rework, decision, out-of-scope finding, or environment fact happens, plus a `resume` entry when execution stops midway — or `No deviations from plan.`) and `## Execution evidence` (tests executed, results, manual/external runs; never secrets). `/spine-harvest` reads both as its primary source, so it can run in a new session, and marks each note with its destination (`→ LEARN-NNN`, `→ DEC YYYY-MM-DD-slug`, `→ no promotion`).

Validate a task file manually: `python3 .spine/scripts/spine_validate.py task docs/memory/active_tasks/<task_id>-name.md`. `/spine-plan` runs this automatically before the approval gate (structure only, not plan quality).

**Tiered SYNC** (see `rules/02-memory-bank.md`):

| Tier | When | Read |
|------|------|------|
| Core | Every session | `spine.py memory digest` (fallback: global 1–6, progress Current state, open `active_tasks/`) |
| Extended | Plan, harvest, ambiguous scope | `roadmap.md`, `ledger/deliveries/INDEX.md` |
| On demand | Debugging, recurrence | `ledger/learnings/INDEX.md`, `ledger/decisions/INDEX.md`, `completed_tasks/` |

**Ledger entries:** decisions, learnings and deliveries are one Markdown file per entry under `docs/memory/ledger/{decisions,learnings,deliveries}/`, each with frontmatter (`id`, `date`, `title`, a one-line `summary:` of at most 160 chars, `tags`, `task`; `superseded_by` for decisions). `python3 .spine/scripts/spine.py memory index` regenerates each folder's committed `INDEX.md`; the installer adds `docs/memory/ledger/*/INDEX.md merge=union` to `.gitattributes` so parallel harvests merge cleanly. Agents read the index and open only the entries they need. Projects created earlier keep their legacy single files (`global/decision-log.md`, `ledger/learnings.md`, the legacy delivery log in `progress.md`) frozen until `python3 .spine/scripts/spine.py memory migrate` splits them into entries (bodies verbatim, `summary:` = title). It is a dry run by default and writes nothing; review the report, fix any unparsed lines or ID conflicts by hand, then add `--apply` to write the entries, remove the legacy files and the Delivery log section, and regenerate `INDEX.md`. `spine.py update` prints a hint while legacy files remain. Spec: `rules/02-memory-bank.md` § Ledger entries.

**Memory digest** (Core SYNC): `python3 .spine/scripts/spine.py memory digest` prints a compact view of `docs/memory/` — Current state, one line per open task (`NNN | STATUS | title — goal` for IN_PROGRESS/REVIEW, `NNN title` under a Planning label for PLANNING), each narrative file's `summary:` frontmatter (outline when missing), ledger entry counts with the newest 5 titles, Extended-tier pointers, and a `Pilot language: <tag>` line first when `git config spine.language` is set (an invalid value prints a one-line warning instead). Output goes to stdout only; nothing is written. When summaries are missing, a closing `SETUP:` block asks the agent to write them for a few files per session (largest first, `--budget` source chars, default 60,000), so existing projects set up over their next sessions without a migration step. The edit is pre-approved, read-only tasks included: the agent changes only the `summary:` field and lists the files in its reply. `python3 .spine/scripts/spine.py memory stats` prints chars per memory file, the legacy Core SYNC total and the digest size. Both accept `--project-root=PATH`.

**Pilot brief:** `python3 .spine/scripts/spine.py brief` shows the human pilot where the project is and what to do next, at zero tokens: a header (project, branch, clean tree or uncommitted change count, date), WHERE WE ARE (active roadmap goal from the newest task's `roadmap_idea`, IN_PROGRESS tasks), RECENT STORY (newest 5 deliveries, each with its optional one-line `why:` from the delivery entry), WAITING ON YOU (REVIEW tasks to harvest, open-task warnings) and NEXT STEP (the `next_step`, `next_command` and `next_alternatives` fields that `/spine-harvest` and `/spine-plan` write in `progress.md` frontmatter; the digest shows the step first in Current state). Items link to their files: OSC 8 hyperlinks in a terminal, plain relative paths otherwise. Nothing is written; `--project-root=PATH` is accepted. Rule 01 tells agents to run it and show the output verbatim when the pilot asks where the project stands or what is next.

**Preflight:** `python3 .spine/scripts/spine.py preflight [--task PATH] [--no-fetch]` runs `git fetch origin` and compares the current branch with its upstream and with `origin/<base>` (the task's `base`, default `develop`). Exit `0` clean, `1` blocked (behind: it prints `git pull --ff-only` or `git merge origin/<base>`), `2` warn (offline, no `origin`, not on the task branch, not a git work tree). With `--task` it also checks the task `branch`. Nothing is written. `/spine-plan` and `/spine-epic` run it first and obey the exit code; `task start` replaces it in `/spine-execute` for a task (epic mode runs it once before the loop); `task close` makes no network call; `task ship` fetches before the merge.

**Lifecycle verbs:** the mechanical steps of the delivery cycle are five `spine.py task` verbs; the model keeps the text work (the plan, the delivery text, learnings, decisions, the commit message). `task new` creates the `PLANNING` task file (ID, branch, dates) and links its Idea Bank row (`--idea`) or its epic (`--epic`, `--depends-on`). `task start` fast-forwards `develop`, creates or switches to the task branch and sets `IN_PROGRESS`. `task review` runs the Completion Gate and sets `REVIEW`. `task close` sets `DONE` with `completed_at`, moves the file to `completed_tasks/`, writes the delivery skeletons, updates the Idea Bank and the indexes, and makes no network call. `task ship` regenerates the indexes, commits the delivery (`-m` takes the Conventional Commits message), syncs `develop` with `origin` (fast-forward only), merges the branch into `develop` and deletes it. Every verb accepts `--dry-run` (prints what it would do, writes nothing) and exits `0` ok, `1` blocked (nothing written; the message names the fix) or `2` warn (done, needs a look); a re-run after an interruption finishes what is missing; a verb never pushes.

**Minimum `.spine`:** the delivery commands need a `.spine` that has `spine.py task start|review|close|ship`; on an older clone run `python3 .spine/scripts/spine.py update`.

**Memory budgets:** `python3 .spine/scripts/spine_validate.py memory` warns (exit 0) when the digest exceeds 8,000 chars, Current state 1,500, a narrative file body 3,000 or a ledger entry `summary:` 160, when an `INDEX.md` is stale, and when a legacy `decision-log.md` (5,000) or `progress.md`/`learnings.md` (6,000) grows past its budget. It also names open tasks a human should close: tasks without a valid `status:`, REVIEW tasks not updated in over 14 days, and DONE tasks never moved to `completed_tasks/`. `/spine-harvest` compacts Current state and reports the other warnings as follow-ups. Limits: `rules/02-memory-bank.md` § Memory budgets.

**Harvest** (`/spine-harvest`): Part A starts with `task close` (`status: DONE`, move to `completed_tasks/`, delivery skeleton, Idea Bank row, indexes); the model then routes `## Execution notes` to learning or decision entries, glossary, patterns, Known Risks, or Known Opportunities, fills the delivery entry in `ledger/deliveries/` (with tags, citing `## Execution evidence`) and refreshes Current state; Part B is `task ship` (commit, merge into `develop`, branch deleted). When the task has `roadmap_idea`, `task close` updates that Idea Bank row to `Done` (or keeps `In Progress` if other open linked tasks remain); suggest `/spine-roadmap --review` for ICE re-score. `task close` also runs the equivalent of `python3 .spine/scripts/spine.py roadmap dates --apply`: a `Done` idea gets `Completed on` (the largest `completed_at` among its tasks, so the last task delivered) and a row in the derived `## Completed milestones` table; an idea still `In Progress` gets no date. `/spine-roadmap --review` writes `Completed on` on a Goal promoted to `Achieved`. `spine_validate.py memory` fails on a `Done`/`Achieved` item without an ISO date once the roadmap has the `Completed milestones` section; a legacy roadmap only warns until `roadmap dates --apply` migrates it (add `--apply` after reading the dry run; it lists ambiguous items for a human instead of guessing).

**Migration from v2.0:** Run `python3 .spine/scripts/spine.py update` (or `/spine-update` if slash commands exist), seed missing templates via `python3 .spine/scripts/spine.py install --update`, manually move DONE files from `active_tasks/` to `completed_tasks/`, optionally restructure `progress.md` (preserve legacy content under a heading).

## Slash Commands

Slash commands are wired by `python3 .spine/scripts/spine.py install` (real files by default, symlinks with `--symlink`). Cursor reads `.cursor/commands/`, OpenCode reads `.opencode/commands/`, and Claude Code and Antigravity read a skill bundle at `.agents/skills/<name>/SKILL.md` (Claude Code through `.claude/skills`). They are unavailable until that step completes. Deterministic setup (`docs/` seed, `opencode.json`, IDE trees) is handled by `spine.py` — not by a slash command.

Available command templates in `commands/`:
- `/spine-update` to refresh an already-installed consumer project safely.
- `/spine-bootstrap` for deep assessment and agent-optimized memory bank fill (not planning; not roadmap).
- `/spine-epic` to break one roadmap Idea Bank item into an epic and plan every one of its tasks (one approval gate).
- `/spine-plan` to create the active task plan in memory-bank (`task new`), or to re-plan one epic task in place.
- `/spine-execute` to implement one task (`task start` to `task review`) or, given an epic, every ready task of it.
- `/spine-harvest` to consolidate delivery learnings and close the task (Part A: `task close`; Part B: `task ship`, which merges into `develop`).
- `/spine-roadmap` to fill or update the roadmap with GIST-informed Goals and ICE-scored Idea Bank.
- `/spine-commit` to create a high-quality commit with branch safety checks.

`/spine-update` wraps `python3 .spine/scripts/spine.py update` and is the recommended maintenance path for existing consumer projects.

## Model Tiers per Command

Each `/spine-*` command declares an IDE-neutral `model-tier`: `deep` for `/spine-plan`, `/spine-epic`, `/spine-roadmap` and `/spine-bootstrap`; `standard` for the rest. Each IDE turns the tier into its own model choice:

- **Claude Code:** automatic. The installer writes `model: opus` (`deep`) or `model: sonnet` (`standard`) into each generated `SKILL.md`. The model applies only to the turn where you type the command; follow-up turns (for example `@grill-me` questions) run on the session model, so start a discovery-heavy planning session with `/model opus`.
- **OpenCode:** each command runs in the current session through the `spine-deep` or `spine-standard` agent from `opencode.json`. Both ship without a `model` and inherit the session model; set `agent.spine-deep.model` and `agent.spine-standard.model` to your provider's IDs. `install` and `update` add missing `spine-*` agents and never change entries you already defined.
- **Cursor:** commands cannot choose a model. Each procedure carries a one-line reminder; pick the model by hand.

## OpenCode Agents

Spine ships agent definitions in `agents/`. `spine.py install` deploys them **per project only** to `.opencode/agents/` (real files in the default vendor mode, per-file symlinks with `--symlink`). Do not symlink Spine agents into global `~/.config/opencode/agents/` — OpenCode loads project agents from `.opencode/agents/` when working in that repository.

Available agents:

- **ask** (`ask.md`) — Read-only thinking partner. Loads memory bank context (tiered SYNC). Explore ideas, validate approaches, and discuss architecture without modifying the codebase. Read-only bash diagnostics are allowed; state-changing operations are blocked. Switch to the **Build** agent and run `/spine-plan` when ready to implement (paste native Plan draft into arguments if needed).

## Skill Governance

- `spine.py install` installs the six **core skills** by default (copies in the default vendor mode, symlinks with `--symlink`): `writing-plans`, `executing-plans`, `test-driven-development`, `systematic-debugging`, `verification-before-completion` and `grill-me`. `--core` selects the same set; `--skills=all` installs the whole catalog.
- `update` and `install --update` keep the skills already in `.agents/skills/`, add any missing core skill and nothing else. An explicit `install --update --skills=...` (or `--core`) replaces the set. Update never removes project-local skills: a folder under `.agents/skills/` that is not in the Spine catalog stays, in `.claude/skills/` and `.cursor/skills/` too; `--dry-run` lists the catalog skills it would remove.
- **Active allowlist** (5–8 skills in workflow) is governed by `docs/governance/skills-policy.md`.
- Add a skill with `python3 .spine/scripts/spine.py install --add-skill=NAME`; remove a non-core one with `--remove-skill=NAME` (a removed core skill comes back on the next `update`).

## Operational Workflow

Detailed sources:
- `docs/workflow/gitflow-operacional.md`
- `docs/workflow/ciclo-de-entrega.md`
- `docs/quality/guardrails.md`

High-level flow:

```mermaid
flowchart TD
    intake[IntakeTask] --> plan[QuickPlanAndTestPlan]
    plan --> feature[ImplementInFeatureBranch]
    feature --> validate[ValidatePositiveNegativeRegression]
    validate --> memory[UpdateMemoryBankAndLedgerEntries]
    memory --> merge[MergeFeatureIntoDevelop]
    merge --> staging[PromoteDevelopToStaging]
    staging --> releaseCheck[RunReleaseChecklist]
    releaseCheck --> production[PromoteStagingToProduction]
    production --> mainSync[SyncProductionWithMain]
    mainSync --> harvest[RunHarvestToConsolidateDocs]
    harvest --> memory
    harvest --> intake
```

## Developer Daily Routine

- Before starting:
  - run `python3 .spine/scripts/spine.py brief` to see where the project is and the next command;
  - read `docs/workflow/ciclo-de-entrega.md`;
  - confirm acceptance criteria;
  - define a compact test plan.
- During implementation:
  - avoid new abstractions without at least two real use cases;
  - record relevant technical decisions.
- Before closing the task (`/spine-harvest`: Part A runs `task close` and fills the docs, Part B runs `task ship`, which commits, merges the feature branch into `develop`, deletes it and ends on `develop`; it never pushes):
  - complete the delivery entry `task close` wrote in `docs/memory/ledger/deliveries/` and refresh Current state in `docs/memory/ledger/progress.md`;
  - add or update `docs/memory/ledger/learnings/` entries when applicable;
  - record decisions as `docs/memory/ledger/decisions/` entries;
  - the move to `docs/memory/completed_tasks/` and the `INDEX.md` files belong to `task close` and `task ship`.

## Monthly Maintenance

1. Review active skill allowlists and remove low-value entries.
2. Update roadmap and progress ledgers.
3. Convert recurring lessons into explicit operating rules.

## Author

- Fernando Juste - juste@opsscale.ai

## Version

**Unreleased** (on `develop` since v2.2.0) — Digest-first memory bank.

- Removed the optional code-structure graph integration (rules, `ask` agent, commands, installer flags, a validator subcommand, templates): agents use the memory bank, grep and file reads. Rationale: the 2026-12-04 decision under `docs/memory/ledger/decisions/`
- Lifecycle verbs (`spine.py task`): `task new`, `task start`, `task review`, `task close` and `task ship` take the mechanical steps out of plan, execute and harvest (IDs, branches, `status`, the move to `completed_tasks/`, delivery skeletons, indexes, the merge into `develop`; `--dry-run`, exit codes `0`/`1`/`2`, never pushes); the commands keep the text work. Delivery commands need a `.spine` that has them: run `spine.py update` otherwise
- Epic planning: `/spine-epic` creates the epic and plans every one of its tasks behind one approval gate (`@grill-me` discovery in the main session, plan writing in a fresh subagent per task)
- OpenCode reads the Spine rules from `.spine/rules/` instead of GitHub URLs, so rules and scripts come from the same clone; `update` migrates the old URL entries
- Epic execution: `/spine-execute <epic>` runs the ready tasks one at a time, one fresh subagent each, from `task start` to `task ship`, and stops at the first failure
- Per-entry ledger: one file per decision, learning and delivery under `ledger/{decisions,learnings,deliveries}/`, with generated `INDEX.md` (`spine.py memory index`, `merge=union` in `.gitattributes`)
- `spine.py memory migrate` splits legacy `decision-log.md`, `learnings.md` and the `progress.md` delivery log into entries (dry run by default, `--apply` to write)
- `spine.py memory digest` is the Core SYNC: narrative files carry `summary:` frontmatter, PLANNING tasks print as one compact line, and a pre-approved `SETUP:` block paces missing summaries across sessions; `spine.py memory stats` measures the load
- `spine_validate.py memory` warns on memory budgets and on open tasks a human should close (no valid `status:`, stale REVIEW, DONE left in `active_tasks/`)
- `spine.py brief`: zero-token pilot brief with recent deliveries (`why:`) and the next step from `progress.md` frontmatter (`next_step`, `next_command`, `next_alternatives`)
- Git pre-commit memory check (`spine_validate.py staged`), installed by default by `install`; `--no-pre-commit` skips it
- Vendor is the default `install` on every OS: `.spine/` is a real directory and the IDE trees are real files. `install --symlink` keeps symlink wiring (not on Windows); symlink projects keep it on `update` with a `HINT:` and convert only with `install --force`. MkDocs works in vendor mode
- Vendor update from the clone: `spine.py update --project-root=<project>` refreshes a vendor project (clean `develop` in a git work tree required, `git pull --ff-only` of the clone), never commits and prints the `chore: update vendored Spine` commit line; run from a vendored `.spine` it prints the command to run from the clone. `vendor --update` is an alias
- Core skill default: `install` installs the six core skills (the former five plus `grill-me`) instead of the whole catalog; `update` keeps the installed skills, adds any missing core skill and nothing else; `--skills=all` installs the catalog
- Removed the `--copy` (hybrid) and `--rsync` install modes and the `.spine-canonical-source` machinery: both flags exit 1; `update` (or `install --update`) run from the clone converts a project still in either layout to vendor on a clean `develop`, keeping its skills and never committing
- `update` removes only Spine catalog skills that left the selection: project-local skills under `.agents/skills/` are never touched, and `--dry-run` lists the removals
- Self-install: the Spine repository dogfoods its own wiring without versioning it; Spine's memory bank in `docs/` is now public

**v2.2.0** — Cross-platform installer and execution record.

- Cross-platform Python CLI: `scripts/spine.py` (`install`, `update`, `vendor`, `uninstall`) and `scripts/spine_validate.py` replace the shell installers and validators
- Install modes: symlink (default), hybrid `--copy`, `--rsync`, and `vendor` (copy Spine into the project, commit trees, overwrite update). On Windows, `install` uses vendor mode automatically.
- Slash commands published as Claude Code and Antigravity skills (`.agents/skills/<name>/procedure.md`); Antigravity rules; Spine rules loaded in Claude Code at session start
- `/spine-roadmap` (GIST-informed Goals, ICE-scored Idea Bank); deeper `/spine-bootstrap` assessment; optional MkDocs co-install
- Task `## Execution notes` (dated, typed, append-only) and `## Execution evidence`: `/spine-execute` records them as facts happen, `/spine-harvest` reads them as its primary source so it can run in a new session

<details>
<summary>Version history</summary>

**v2.1.0** — Memory Bank v2.1.

- `completed_tasks/`, `ledger/learnings.md` and a structured delivery log in `progress.md` (now the legacy layout)
- Obsidian-style task frontmatter and `memory-tags-policy.md`
- Tiered SYNC; OpenCode `ask` agent in template; native Plan input via `/spine-plan`

**v1.3.0** — Project-only installation.

- Removed global installation mode from `install.sh`
- Added `python3 /path/to/spine/scripts/spine.py install` to create the `.spine` symlink in consumer projects
- `install.sh` is project-only; default skills = all; `--core` for minimal profile
- `--global` and `--project` flags removed

**v1.2.0** — ASK agent and OpenCode agents deployment.

- Added `agents/ask.md` — read-only Ask agent for OpenCode (explore ideas, memory bank context)

**v1.1.0** — Per-project installation via URL.

- Rules loaded via remote URLs in project-level `opencode.json` (opt-in)
- `install.sh` creates `opencode.json` with Spine rule URLs automatically

**v1.0.0** — First stable release.

- `install.sh` creates symlinks for Cursor, OpenCode, and Claude Code
- Rules in universal `.md` format (compatible with all agents)
- 34 curated skills, 6 slash commands, 3 framework rules

</details>

## References and Credits

This project was inspired by practical community work, especially:

- [antigravity-awesome-skills](https://github.com/sickn33/antigravity-awesome-skills)
- [Cursor Memory Bank (gist)](https://gist.github.com/ipenywis/1bdb541c3a612dbac4a14e1e3f4341ab)

There are additional references that influenced SPINE over time and may be added as they are recovered and verified.

---

SPINE is intentionally pragmatic: low ceremony, high clarity, and consistent execution.