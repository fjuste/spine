"""Behavior and contract tests for the greenfield project kickoff (task 034)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "spine_validate.py"
SKILL = REPO_ROOT / "skills" / "project-kickoff" / "SKILL.md"
BOOTSTRAP = REPO_ROOT / "commands" / "spine-bootstrap.md"

GREENFIELD_YES = "greenfield: yes"
GREENFIELD_NO = "greenfield: no"


def _load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("spine_validate_kickoff", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sv = _load_module()


def _write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _seed_installed_repo(root: Path) -> None:
    """Create the files a fresh ``spine.py install`` leaves in an empty repo."""
    _write(root / ".spine" / "scripts" / "spine_validate.py")
    _write(root / ".cursor" / "commands" / "spine-bootstrap.md")
    _write(root / ".claude" / "rules" / "01-core-protocol.md")
    _write(root / ".opencode" / "agents" / "ask.md")
    _write(root / ".agents" / "skills" / "grill-me" / "SKILL.md")
    _write(root / "opencode.json", "{}")
    _write(root / ".gitignore", ".spine\n")
    _write(root / ".gitattributes", "")
    _write(root / "docs" / "memory" / "global" / "project-brief.md", "# Brief")


def _git_init(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)


# =============================================================================
# greenfield detection
# =============================================================================


def test_installed_empty_repo_is_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    assert sv.is_greenfield(tmp_path) is True


def test_repo_with_readme_and_license_only_is_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / "README.md", "# New project")
    _write(tmp_path / "LICENSE", "MIT")
    _write(tmp_path / "AGENTS.md", "")
    _write(tmp_path / "CLAUDE.md", "")
    _write(tmp_path / ".graphifyignore", "")
    assert sv.is_greenfield(tmp_path) is True


@pytest.mark.parametrize(
    "relative",
    ["src/app.py", "package.json", "composer.json", "index.html", "Makefile", "tests/test_a.py"],
)
def test_repo_with_source_or_manifest_is_not_greenfield(tmp_path: Path, relative: str) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / relative, "x")
    assert sv.is_greenfield(tmp_path) is False


def test_greenfield_detection_uses_git_when_available(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _git_init(tmp_path)
    assert sv.is_greenfield(tmp_path) is True
    _write(tmp_path / "src" / "app.py", "x")  # untracked file still counts
    assert sv.is_greenfield(tmp_path) is False


def test_git_ignored_files_do_not_break_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / ".gitignore", ".spine\nnode_modules/\n")
    _write(tmp_path / "node_modules" / "left-pad" / "index.js", "x")
    _git_init(tmp_path)
    assert sv.is_greenfield(tmp_path) is True


def test_bootstrap_cli_prints_greenfield_line_and_keeps_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _seed_installed_repo(tmp_path)
    for relative in sv.DOCS_SEED_PATHS:
        _write(tmp_path / relative)
    for relative in sv.BOOTSTRAP_REQUIRED_DIRS:
        (tmp_path / relative).mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(tmp_path)

    assert sv.main(["bootstrap"]) == 0
    assert GREENFIELD_YES in capsys.readouterr().out

    _write(tmp_path / "src" / "app.py", "x")
    assert sv.main(["bootstrap"]) == 0
    assert GREENFIELD_NO in capsys.readouterr().out


def test_bootstrap_failure_prints_no_greenfield_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert sv.main(["bootstrap"]) == 1
    assert "greenfield:" not in capsys.readouterr().out
