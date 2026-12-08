"""Publish Spine slash commands as Claude Code and Antigravity skills."""

from __future__ import annotations

from pathlib import Path

WORKFLOW_TARGETS: frozenset[str] = frozenset({"claude", "antigravity"})

_SKILL_TEMPLATE = """\
---
name: {name}
description: {description}
disable-model-invocation: true
{model_line}---

Follow the Spine workflow in [procedure.md](procedure.md). Arguments passed after the slash command are `$ARGUMENTS`.

When procedure.md names a Spine skill with `@name` (for example `@grill-me`, `@writing-plans`, or `@executing-plans`), load that installed skill and follow it. On Claude Code and Antigravity the slash form is `/name`.
"""


def workflow_names(content: Path) -> list[str]:
    """Return slash-command stems under ``commands/``.

    Args:
        content: Spine tree that holds ``commands/``.

    Returns:
        Sorted command names without the ``.md`` suffix.
    """
    commands = content / "commands"
    if not commands.is_dir():
        return []
    return sorted(path.stem for path in commands.glob("*.md") if path.is_file())


def command_description(path: Path) -> str:
    """Read a command description for skill frontmatter.

    Args:
        path: Command markdown file.

    Returns:
        Frontmatter ``description``, otherwise the first heading, otherwise
        a fallback that names the slash command.
    """
    text = path.read_text(encoding="utf-8")
    from_frontmatter = _frontmatter_description(text)
    if from_frontmatter:
        return from_frontmatter
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            if title:
                return title
    return f"Run the /{path.stem} Spine workflow."


MODEL_BY_TIER: dict[str, str] = {"deep": "opus", "standard": "sonnet"}


def command_model_tier(path: Path) -> str:
    """Read the IDE-neutral ``model-tier`` from a command's frontmatter.

    Args:
        path: Command markdown file.

    Returns:
        ``deep`` or ``standard``; empty string when absent or unknown.
    """
    value = _frontmatter_field(path.read_text(encoding="utf-8"), "model-tier")
    return value if value in MODEL_BY_TIER else ""


def render_skill_markdown(name: str, description: str, model_tier: str = "") -> str:
    """Build ``SKILL.md`` text for one Spine workflow.

    Args:
        name: Skill and slash-command name.
        description: When the workflow should run.
        model_tier: Optional ``deep`` or ``standard``; mapped to a Claude Code
            ``model:`` alias.

    Returns:
        Markdown with Claude Code and Agent Skills frontmatter.
    """
    model = MODEL_BY_TIER.get(model_tier)
    return _SKILL_TEMPLATE.format(
        name=name,
        description=_yaml_quote(description),
        model_line=f"model: {model}\n" if model else "",
    )


def _frontmatter_description(text: str) -> str:
    return _frontmatter_field(text, "description")


def _frontmatter_field(text: str, key: str) -> str:
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    if end == -1:
        return ""
    for line in text[3:end].splitlines():
        if not line.startswith(f"{key}:"):
            continue
        value = line.split(":", 1)[1].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        return value
    return ""


def _yaml_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
