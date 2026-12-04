---
summary: "[Fill in: up to 5 lines on what this file holds and when to open it; /spine-bootstrap writes it]"
---

# System Patterns

## Optional Complementary Tooling

- **MkDocs** is an optional public-facing documentation layer for consumer projects. When active (`docs/mkdocs/mkdocs.yml`), agents maintain `docs/mkdocs/*.md` alongside code changes, following the `documentation-driven-development` skill.
- MkDocs is **not a dependency** of Spine. `docs/memory/` remains the operational source of truth.
- Enable by answering yes at the MkDocs prompt during `python3 .spine/scripts/spine.py install` (non-interactive: `--with-mkdocs`).
- Verify: `python3 .spine/scripts/spine_validate.py mkdocs`
- Full guide: [Spine README — Optional: MkDocs](https://github.com/fjuste/spine#optional-mkdocs).

## Architecture
[Fill in]

## Design Patterns
[Fill in]

## Dependencies
[Fill in]

## Project-Specific Alterations

Deviations from platform/framework/vendor defaults. Agents must not revert these to "standard" behavior without explicit approval.

| Area | Platform/default expectation | What this project does | Code paths | Decision ref |
|------|------------------------------|------------------------|------------|--------------|
| [area] | [default] | [custom behavior] | `path/to/code` | DEC YYYY-MM-DD-short-slug |
