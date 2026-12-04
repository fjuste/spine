"""Tests for ``spine.py preflight`` (spine_cli.preflight) and its command wiring."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli import preflight  # noqa: E402

EXIT_OK = 0
EXIT_BLOCKED = 1
EXIT_WARN = 2
GIT_ENV = [
    "-c", "user.name=Test",
    "-c", "user.email=test@example.com",
    "-c", "commit.gpgsign=false",
    "-c", "init.defaultBranch=develop",
]
COMMANDS_DIR = REPO_ROOT / "commands"
PREFLIGHT_COMMANDS = ("spine-plan", "spine-execute", "spine-harvest")
TASK_TEXT = """---
task_id: 001
title: Demo
goal: Demo goal
status: IN_PROGRESS
tags:
  - type/feature
branch: {branch}
base: {base}
---

# 001-demo
"""


def git(cwd: Path, *args: str) -> str:
    """Run git in ``cwd`` with a fixed identity and return stdout."""
    result = subprocess.run(
        ["git", *GIT_ENV, *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout


def commit(repo: Path, name: str) -> None:
    """Add and commit one file in ``repo``."""
    (repo / name).write_text(name, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-m", f"add {name}")


@pytest.fixture
def clones(tmp_path: Path) -> tuple[Path, Path]:
    """A bare origin with two clones, both on ``develop`` with one commit pushed."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--bare", str(origin))
    first = tmp_path / "first"
    git(tmp_path, "clone", str(origin), str(first))
    commit(first, "seed.txt")
    git(first, "push", "-u", "origin", "develop")
    second = tmp_path / "second"
    git(tmp_path, "clone", str(origin), str(second))
    return first, second


def run(repo: Path, capsys: pytest.CaptureFixture[str], *extra: str) -> tuple[int, str]:
    """Run ``spine.py preflight`` against ``repo`` and return (exit code, stdout)."""
    code = spine.main(["preflight", "--project-root", str(repo), *extra])
    return code, capsys.readouterr().out


def write_task(repo: Path, branch: str, base: str) -> Path:
    """Write a task fixture outside the work tree's tracked files."""
    path = repo.parent / "031-demo.md"
    path.write_text(TASK_TEXT.format(branch=branch, base=base), encoding="utf-8")
    return path


def test_preflight_level_branch_exits_0_and_reports_zero_divergence(clones, capsys):
    first, _ = clones
    code, out = run(first, capsys)
    assert code == EXIT_OK
    assert "develop" in out
    assert out.count("0 ahead / 0 behind") == 2


def test_preflight_behind_origin_exits_1_with_pull_instruction(clones, capsys):
    first, second = clones
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    code, out = run(first, capsys)
    assert code == EXIT_BLOCKED
    assert "git pull --ff-only" in out


def test_preflight_feature_behind_base_exits_1_with_merge_instruction(clones, capsys):
    first, second = clones
    git(first, "checkout", "-b", "feature/x")
    commit(second, "later.txt")
    git(second, "push", "origin", "develop")
    code, out = run(first, capsys)
    assert code == EXIT_BLOCKED
    assert "git merge origin/develop" in out


def test_preflight_without_origin_exits_2_with_offline_warning(tmp_path, capsys):
    repo = tmp_path / "solo"
    git(tmp_path, "init", str(repo))
    commit(repo, "a.txt")
    code, out = run(repo, capsys)
    assert code == EXIT_WARN
    assert "offline" in out.lower()


def test_preflight_unreachable_origin_exits_2_and_still_compares_local_refs(clones, capsys):
    first, _ = clones
    git(first, "remote", "set-url", "origin", str(first.parent / "missing.git"))
    code, out = run(first, capsys)
    assert code == EXIT_WARN
    assert "offline" in out.lower()
    assert "0 ahead / 0 behind" in out


def test_preflight_task_base_changes_the_comparison_ref(clones, capsys):
    first, _ = clones
    git(first, "push", "origin", "develop:release/x")
    git(first, "fetch", "origin")
    task = write_task(first, "feature/demo", "release/x")
    git(first, "checkout", "-b", "feature/demo")
    commit(first, "own.txt")
    code, out = run(first, capsys, "--task", str(task))
    assert "origin/release/x" in out
    assert "1 ahead / 0 behind" in out
    assert code == EXIT_OK


def test_preflight_task_branch_mismatch_exits_2_naming_both_branches(clones, capsys):
    first, _ = clones
    git(first, "checkout", "-b", "other")
    task = write_task(first, "feature/demo", "develop")
    code, out = run(first, capsys, "--task", str(task))
    assert code == EXIT_WARN
    assert "other" in out and "feature/demo" in out


def test_preflight_on_base_with_task_branch_not_created_is_ok(clones, capsys):
    first, _ = clones
    task = write_task(first, "feature/demo", "develop")
    code, out = run(first, capsys, "--task", str(task))
    assert code == EXIT_OK
    assert "feature/demo" in out


def test_preflight_no_fetch_skips_the_network_call(clones, capsys, monkeypatch):
    first, _ = clones
    calls: list[list[str]] = []
    real_run = subprocess.run

    def spy(cmd, *args, **kwargs):
        calls.append(list(cmd))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(preflight.subprocess, "run", spy)
    code, _ = run(first, capsys, "--no-fetch")
    assert code == EXIT_OK
    assert not any("fetch" in cmd for cmd in calls)


def test_preflight_outside_git_exits_2_with_one_line(tmp_path, capsys):
    plain = tmp_path / "plain"
    plain.mkdir()
    code, out = run(plain, capsys)
    assert code == EXIT_WARN
    assert "git" in out.lower()
    assert "Traceback" not in out
    assert len(out.strip().splitlines()) == 1


@pytest.mark.parametrize("name", PREFLIGHT_COMMANDS)
def test_command_runs_preflight_before_its_first_other_step(name):
    text = (COMMANDS_DIR / f"{name}.md").read_text(encoding="utf-8")
    steps = re.findall(r"^(\d+)\.\s+\*\*(.+?)\*\*", text, flags=re.MULTILINE)
    assert steps, f"{name}: no numbered steps"
    assert steps[0][1].lower().startswith("preflight")
    first_step_block = text.split(steps[0][1], 1)[1].split("\n2.", 1)[0]
    assert "spine.py preflight" in first_step_block
    assert "exit" in first_step_block.lower()


def test_preflight_accepts_a_prefixed_task_file_with_a_prefixed_branch(clones, capsys):
    first, _ = clones
    path = first.parent / "fj-001-demo.md"
    path.write_text(
        TASK_TEXT.format(branch="feature/fj-001-demo", base="develop").replace("task_id: 001", "task_id: fj-001"),
        encoding="utf-8",
    )
    code, out = run(first, capsys, "--task", str(path))
    assert code == EXIT_OK
    assert "feature/fj-001-demo" in out
