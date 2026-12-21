"""README reads as a guide: overview first, every command and CLI subcommand listed."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
README = REPO_ROOT / "README.md"

GUIDE_SECTIONS = (
    "## How Spine works",
    "## Quick start",
    "## Pilot language and identity",
    "## Commands",
    "## Updating a consumer project",
)


def _readme() -> str:
    return README.read_text(encoding="utf-8")


def _subcommands(*args: str) -> list[str]:
    """Return the subcommand names argparse prints in ``{a,b,c}`` for a CLI call."""
    result = subprocess.run(
        [sys.executable, *args, "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    match = re.search(r"\{([a-z,-]+)\}", result.stdout)
    assert match, result.stdout
    return match.group(1).split(",")


def test_readme_guide_sections_come_in_order() -> None:
    readme = _readme()
    positions = [readme.find(f"\n{heading}\n") for heading in GUIDE_SECTIONS]
    assert all(position > 0 for position in positions), dict(zip(GUIDE_SECTIONS, positions))
    assert positions == sorted(positions)


def test_readme_lists_every_slash_command() -> None:
    table = _readme().split("## Commands", 1)[1]
    for command in sorted((REPO_ROOT / "commands").glob("spine-*.md")):
        assert f"| `/{command.stem}`" in table, command.stem


def test_readme_cli_reference_covers_every_subcommand() -> None:
    reference = _readme().split("## Commands", 1)[1]
    for name in _subcommands("scripts/spine.py"):
        assert f"`spine.py {name}" in reference, name
    for verb in _subcommands("scripts/spine.py", "task"):
        assert f"`spine.py task {verb}" in reference, verb
    for name in _subcommands("scripts/spine_validate.py"):
        assert f"`spine_validate.py {name}" in reference, name
