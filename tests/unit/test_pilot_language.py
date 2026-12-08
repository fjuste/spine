"""Tests for the pilot language: ``git config spine.language`` in the digest and the rules."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from spine_cli import memory  # noqa: E402

LANGUAGE_KEY = "spine.language"
LANGUAGE_PREFIX = "Pilot language:"
CURRENT_STATE_HEADING = "## Current state"
FIX_HINT = "git config spine.language <tag>"


@pytest.fixture(autouse=True)
def global_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Point git at an empty global config, and return its path, for every test."""
    global_config = tmp_path / "global-gitconfig"
    global_config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(global_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return global_config


def run_git(cwd: Path, *args: str) -> None:
    """Run git in ``cwd`` and fail the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def make_project(tmp_path: Path, *, git_repo: bool = True) -> Path:
    """Create a project with a minimal memory bank, optionally a git work tree."""
    root = tmp_path / "project"
    (root / "docs" / "memory" / "ledger").mkdir(parents=True)
    (root / "docs" / "memory" / "ledger" / "progress.md").write_text(
        "## Current state\n- In flight: nothing\n", encoding="utf-8"
    )
    if git_repo:
        run_git(root, "init", "-q")
    return root


def language_lines(digest: str) -> list[str]:
    """Return the digest lines about the pilot language (line or warning)."""
    return [line for line in digest.splitlines() if LANGUAGE_PREFIX in line or LANGUAGE_KEY in line]


# =============================================================================
# Task 1: digest line
# =============================================================================


def test_digest_prints_pilot_language_before_current_state(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    run_git(root, "config", LANGUAGE_KEY, "pt-BR")
    digest = memory.build_digest(root)
    assert f"{LANGUAGE_PREFIX} pt-BR" in digest
    assert digest.index(LANGUAGE_PREFIX) < digest.index(CURRENT_STATE_HEADING)
    [line] = language_lines(digest)
    assert "rule 01" in line
    assert "English" in line


def test_local_language_overrides_global(tmp_path: Path, global_git_config: Path) -> None:
    root = make_project(tmp_path)
    run_git(root, "config", "--file", str(global_git_config), LANGUAGE_KEY, "es")
    assert f"{LANGUAGE_PREFIX} es" in memory.build_digest(root)
    run_git(root, "config", LANGUAGE_KEY, "pt-BR")
    digest = memory.build_digest(root)
    assert f"{LANGUAGE_PREFIX} pt-BR" in digest
    assert f"{LANGUAGE_PREFIX} es" not in digest


def test_digest_without_language_has_no_line(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    assert language_lines(memory.build_digest(root)) == []


def test_digest_outside_git_has_no_line(tmp_path: Path) -> None:
    root = make_project(tmp_path, git_repo=False)
    digest = memory.build_digest(root)
    assert CURRENT_STATE_HEADING in digest
    assert language_lines(digest) == []


def test_invalid_language_prints_fix_hint(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    run_git(root, "config", LANGUAGE_KEY, "Portuguese please")
    digest = memory.build_digest(root)
    [line] = language_lines(digest)
    assert FIX_HINT in line
    assert LANGUAGE_PREFIX not in digest


# =============================================================================
# Task 2: rule and docs
# =============================================================================


def read_repo_file(relative: str) -> str:
    """Return the text of a file in the Spine repository."""
    return (REPO_ROOT / relative).read_text(encoding="utf-8")


def test_rule_01_states_pilot_language_scope() -> None:
    text = read_repo_file("rules/01-core-protocol.md")
    assert "Pilot language" in text
    assert "git config --get spine.language" in text
    for stays_english in ("memory files", "generated content", "code", "commit messages", "script output"):
        assert stays_english in text


@pytest.mark.parametrize("relative", ["rules/02-memory-bank.md", "README.md", "AGENTS.md"])
def test_docs_mention_spine_language(relative: str) -> None:
    text = read_repo_file(relative)
    assert "spine.language" in text
    assert "Pilot language" in text


def test_readme_shows_the_setup_line() -> None:
    assert "git config --global spine.language pt-BR" in read_repo_file("README.md")


def test_bootstrap_english_rule_unchanged() -> None:
    text = read_repo_file("commands/spine-bootstrap.md")
    assert "| English | All generated content |" in text
    assert "- [ ] All generated content in English" in text
