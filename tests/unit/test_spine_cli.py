"""Behavioral tests for the Python Spine installer."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402
from spine_cli.constants import CORE_SKILLS, DOCS_SEED_PATHS  # noqa: E402
from spine_cli.skills import resolve_skills  # noqa: E402
from spine_cli.workflow_skills import workflow_names  # noqa: E402

REMOVED_SHELL = (
    "install.sh",
    "install.ps1",
    "scripts/install-vendor.sh",
    "scripts/update.sh",
    "scripts/link-spine.sh",
    "scripts/spine-init.sh",
    "scripts/install-mkdocs.sh",
    "scripts/validate-task.sh",
    "scripts/validate-bootstrap-ready.sh",
    "scripts/validate-mkdocs-integration.sh",
)


def _spine_fixture(path: Path) -> None:
    """Minimal Spine clone with one skill and the files install reads."""
    (path / "rules").mkdir(parents=True)
    (path / "skills" / "writing-plans").mkdir(parents=True)
    (path / "commands").mkdir()
    (path / "agents").mkdir()
    docs = path / "templates" / "docs"
    (docs / "memory" / "global").mkdir(parents=True)
    (docs / "memory" / "ledger").mkdir(parents=True)
    (docs / "memory" / "active_tasks").mkdir(parents=True)
    (docs / "governance").mkdir()
    (docs / "quality").mkdir()
    (docs / "workflow").mkdir()
    (path / "templates" / "opencode.json").write_text(
        '{"$schema": "https://opencode.ai/config.json", "instructions": ["spine"]}\n',
        encoding="utf-8",
    )
    for name in ("01-core-protocol.md", "02-memory-bank.md", "03-code-quality.md"):
        (path / "rules" / name).write_text(f"# {name}\n", encoding="utf-8")
    (path / "skills" / "writing-plans" / "SKILL.md").write_text("# skill\n", encoding="utf-8")
    (path / "commands" / "spine-plan.md").write_text("# plan\n", encoding="utf-8")
    (path / "agents" / "ask.md").write_text("# ask\n", encoding="utf-8")
    for relative in DOCS_SEED_PATHS:
        dest = docs / relative.removeprefix("docs/")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"template {relative}\n", encoding="utf-8")
    (path / ".git").mkdir()
    (path / ".git" / "HEAD").write_text("ref: refs/heads/master\n", encoding="utf-8")


def _install(project: Path, spine_dir: Path, *extra: str) -> int:
    return spine.main(
        [
            "install",
            "--project-root",
            str(project),
            "--spine-dir",
            str(spine_dir),
            "--skills=writing-plans",
            "--targets=cursor,opencode",
            "--no-mkdocs-prompt",
            *extra,
        ]
    )


def test_windows_install_uses_vendor_without_extra_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source) == 0
    spine_dir = project / ".spine"
    assert spine_dir.is_dir()
    assert not spine_dir.is_symlink()
    assert (project / ".spine-vendor").is_file()
    skill = project / ".agents" / "skills" / "writing-plans"
    assert skill.is_dir()
    assert not skill.is_symlink()
    assert (project / "docs" / "memory" / "global" / "project-brief.md").is_file()
    assert (project / "opencode.json").is_file()


def test_install_creates_spine_symlink_and_skill_hub(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    link = project / ".spine"
    assert link.is_symlink()
    assert link.resolve() == source.resolve()
    skill = project / ".agents" / "skills" / "writing-plans"
    assert skill.is_symlink()
    assert skill.readlink() == Path("../../.spine/skills/writing-plans")
    gitignore = (project / ".gitignore").read_text(encoding="utf-8")
    assert ".spine" in gitignore
    assert ".agents/" in gitignore
    assert (project / "opencode.json").is_file()
    assert (project / ".opencode" / "agents" / "ask.md").is_symlink()
    assert not (project / ".agents" / "skills" / "spine-plan").exists()
    assert not (project / ".agents" / "workflows").exists()
    assert not (project / ".claude" / "rules").exists()


def test_install_does_not_overwrite_docs_or_seed_sample_task(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    brief = project / "docs" / "memory" / "global" / "project-brief.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("KEEP\n", encoding="utf-8")
    assert _install(project, source) == 0
    assert brief.read_text(encoding="utf-8") == "KEEP\n"
    assert not (project / "docs" / "memory" / "active_tasks" / "003-fix-quote-item.md").exists()
    assert "003-fix-quote-item" not in (REPO_ROOT / "scripts" / "spine_cli" / "docs.py").read_text(
        encoding="utf-8"
    )


def test_add_remove_and_list_skills(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    capsys.readouterr()
    assert spine.main(["install", "--project-root", str(project), "--spine-dir", str(source), "--list-skills"]) == 0
    listed = capsys.readouterr().out
    assert "writing-plans" in listed
    assert spine.main(
        ["install", "--project-root", str(project), "--remove-skill=writing-plans"]
    ) == 0
    assert not (project / ".agents" / "skills" / "writing-plans").exists()
    assert spine.main(
        [
            "install",
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--add-skill=writing-plans",
            "--no-mkdocs-prompt",
        ]
    ) == 0
    assert (project / ".agents" / "skills" / "writing-plans").is_symlink()


def test_vendor_refuses_symlink_then_force_converts(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    (project / ".spine").symlink_to(source)
    refused = spine.main(
        ["vendor", "--project-root", str(project), "--spine-dir", str(source), "--skills=writing-plans"]
    )
    assert refused == 3
    assert (project / ".spine").is_symlink()
    converted = spine.main(
        [
            "vendor",
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--skills=writing-plans",
            "--targets=cursor",
            "--force",
        ]
    )
    assert converted == 0
    assert (project / ".spine-vendor").is_file()
    assert (project / ".spine").is_dir()
    assert not (project / ".spine").is_symlink()
    assert not (project / ".spine" / ".git").exists()


def test_uninstall_preserves_docs_and_opencode(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    symlink_project = tmp_path / "link"
    vendor_project = tmp_path / "vendor"
    _spine_fixture(source)
    symlink_project.mkdir()
    vendor_project.mkdir()
    assert _install(symlink_project, source, "--symlink") == 0
    assert spine.main(
        [
            "vendor",
            "--project-root",
            str(vendor_project),
            "--spine-dir",
            str(source),
            "--skills=writing-plans",
            "--targets=cursor",
        ]
    ) == 0
    for project, keep_spine in ((symlink_project, True), (vendor_project, False)):
        brief = project / "docs" / "memory" / "global" / "project-brief.md"
        opencode = project / "opencode.json"
        assert brief.is_file()
        assert opencode.is_file()
        assert spine.main(["uninstall", "--project-root", str(project)]) == 0
        assert brief.is_file()
        assert opencode.is_file()
        assert (project / ".spine").exists() is keep_spine
        assert not (project / ".spine-vendor").exists()


def test_update_no_pull_does_not_call_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    calls: list[list[str]] = []

    def fake_run(args: list[str], **_kwargs: object) -> object:
        calls.append(list(args))

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr("spine_cli.update.subprocess.run", fake_run)
    code = spine.main(
        [
            "update",
            "--project-root",
            str(project),
            "--no-pull",
            "--no-mkdocs-prompt",
        ]
    )
    assert code == 0
    assert calls == []


def test_update_pulls_via_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    calls: list[list[str]] = []

    def fake_run(args: list[str], **_kwargs: object) -> object:
        calls.append(list(args))

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr("spine_cli.update.subprocess.run", fake_run)
    code = spine.main(
        [
            "update",
            "--project-root",
            str(project),
            "--no-mkdocs-prompt",
        ]
    )
    assert code == 0
    assert ["git", "-C", str((project / ".spine").resolve()), "pull"] in calls


def test_core_skills_match_constant() -> None:
    assert CORE_SKILLS == (
        "writing-plans",
        "executing-plans",
        "test-driven-development",
        "systematic-debugging",
        "verification-before-completion",
        "grill-me",
    )
    assert "docs/memory/ledger/learnings/INDEX.md" in DOCS_SEED_PATHS


def test_core_skills_exist_in_catalog() -> None:
    for name in CORE_SKILLS:
        assert (REPO_ROOT / "skills" / name / "SKILL.md").is_file(), name


def test_resolve_skills_empty_selection_is_core(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)
    assert resolve_skills(source, "") == list(CORE_SKILLS)
    assert resolve_skills(source, "core") == list(CORE_SKILLS)


def test_operational_shell_scripts_are_gone() -> None:
    for relative in REMOVED_SHELL:
        assert not (REPO_ROOT / relative).exists(), relative


def test_global_flag_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    code = spine.main(["install", "--project-root", str(project), "--global"])
    assert code == 1


def _install_default(project: Path, source: Path, *extra: str) -> int:
    return spine.main(
        [
            "install",
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--no-mkdocs-prompt",
            *extra,
        ]
    )


def test_default_install_wires_slash_commands_on_four_tools(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    (source / "commands" / "spine-plan.md").write_text(
        "---\ndescription: Plan a task\nagent: spine-deep\nmodel-tier: deep\n---\n# plan\n",
        encoding="utf-8",
    )
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=writing-plans") == 0

    skill = project / ".agents" / "skills" / "spine-plan" / "SKILL.md"
    text = skill.read_text(encoding="utf-8")
    assert "name: spine-plan" in text
    assert 'description: "Plan a task"' in text
    assert "disable-model-invocation: true" in text
    assert "\nmodel: opus\n" in text
    procedure = project / ".agents" / "skills" / "spine-plan" / "procedure.md"
    assert procedure.is_symlink()
    assert procedure.resolve() == (source / "commands" / "spine-plan.md").resolve()
    assert (project / ".cursor" / "commands" / "spine-plan.md").is_symlink()
    assert (project / ".opencode" / "commands" / "spine-plan.md").is_symlink()
    claude_skill = project / ".claude" / "skills" / "spine-plan" / "SKILL.md"
    assert claude_skill.is_file()
    assert claude_skill.read_text(encoding="utf-8") == text
    rule = project / ".claude" / "rules" / "02-memory-bank.md"
    assert rule.is_symlink()
    assert rule.resolve() == (source / "rules" / "02-memory-bank.md").resolve()
    assert "02-memory-bank.md" in rule.read_text(encoding="utf-8")
    assert not (project / ".agents" / "workflows" / "spine-plan.md").exists()


def test_vendor_install_materializes_workflow_procedure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    command = "---\ndescription: Plan a task\n---\n# plan\n"
    (source / "commands" / "spine-plan.md").write_text(command, encoding="utf-8")
    project.mkdir()
    assert _install_default(project, source, "--skills=writing-plans") == 0
    procedure = project / ".agents" / "skills" / "spine-plan" / "procedure.md"
    assert procedure.is_file()
    assert not procedure.is_symlink()
    assert procedure.read_text(encoding="utf-8") == command
    claude_skill = project / ".claude" / "skills" / "spine-plan" / "SKILL.md"
    assert claude_skill.is_file()
    assert not (project / ".claude" / "skills").is_symlink()
    copied_rule = project / ".claude" / "rules" / "02-memory-bank.md"
    assert copied_rule.is_file()
    assert not copied_rule.is_symlink()
    assert copied_rule.read_text(encoding="utf-8") == (
        source / "rules" / "02-memory-bank.md"
    ).read_text(encoding="utf-8")


def test_update_keeps_workflow_skill_and_removes_legacy_workflow(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    extra = source / "skills" / "extra-skill"
    extra.mkdir()
    (extra / "SKILL.md").write_text("# extra\n", encoding="utf-8")
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=all") == 0
    assert (project / ".agents" / "skills" / "extra-skill").is_symlink()
    assert (project / ".agents" / "skills" / "spine-plan" / "SKILL.md").is_file()

    legacy = project / ".agents" / "workflows" / "spine-plan.md"
    legacy.parent.mkdir()
    legacy.symlink_to("../../../.spine/commands/spine-plan.md")

    assert _install_default(project, source, "--update", "--skills=writing-plans") == 0
    assert (project / ".agents" / "skills" / "spine-plan" / "SKILL.md").is_file()
    assert (project / ".agents" / "skills" / "writing-plans").exists()
    assert not (project / ".agents" / "skills" / "extra-skill").exists()
    assert not legacy.exists()



# =============================================================================
# Self-install (Spine repository installed into itself)
# =============================================================================

IDE_TREE_IGNORES = (".cursor/", ".claude/", ".opencode/")
SELF_INSTALL_LOCAL_ONLY = (".spine", ".agents/", ".cursor/", ".claude/", ".opencode/")


def _gitignore_lines(project: Path) -> list[str]:
    return (project / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_self_install_keeps_ide_tree_ignores(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)
    original = ["/docs/", *IDE_TREE_IGNORES, ".agents/", "/opencode.json", ".spine", "__pycache__/"]
    (source / ".gitignore").write_text("\n".join(original) + "\n", encoding="utf-8")

    assert _install(source, source) == 0
    lines = _gitignore_lines(source)
    for entry in original:
        assert entry in lines, f"self-install removed {entry!r}"


def test_self_install_adds_missing_local_only_entries(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)
    (source / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")

    assert _install(source, source) == 0
    lines = _gitignore_lines(source)
    for entry in SELF_INSTALL_LOCAL_ONLY:
        assert entry in lines
    assert "self-install" in capsys.readouterr().out


def test_self_install_without_gitignore_creates_local_only_entries(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)

    assert _install(source, source) == 0
    lines = _gitignore_lines(source)
    for entry in SELF_INSTALL_LOCAL_ONLY:
        assert entry in lines


def test_self_install_wires_ide_trees(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)

    assert _install(source, source, "--targets=cursor,opencode,claude") == 0
    assert (source / ".claude" / "rules" / "01-core-protocol.md").is_file()
    assert (source / ".cursor" / "commands" / "spine-plan.md").is_file()
    assert (source / ".agents" / "skills" / "writing-plans" / "SKILL.md").is_file()
    assert (source / ".spine").resolve() == source.resolve()


def test_consumer_install_still_strips_ide_tree_ignores(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    (project / ".gitignore").write_text("\n".join(IDE_TREE_IGNORES) + "\n", encoding="utf-8")

    assert _install(project, source) == 0
    lines = _gitignore_lines(project)
    for entry in IDE_TREE_IGNORES:
        assert entry not in lines


def test_agents_md_documents_self_install() -> None:
    text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "python3 scripts/spine.py install --core --project-root=." in text
    section = text.split("python3 scripts/spine.py install --core --project-root=.", 1)[1][:1500]
    assert "ignored" in section
    assert "branch" in section


GITATTRIBUTES_UNION = "docs/memory/ledger/*/INDEX.md merge=union"


def _gitattributes_lines(project: Path) -> list[str]:
    return (project / ".gitattributes").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("extra", [["--symlink"], []], ids=["symlink", "vendor"])
def test_install_adds_gitattributes_union_once(
    tmp_path: Path, isolated_git_config: None, extra: list[str]
) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    _git(project, "init", "-q")
    (project / ".gitattributes").write_text("*.png binary\n", encoding="utf-8")

    assert _install(project, source, *extra) == 0
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "install")
    assert _install(project, source, *extra, "--update") == 0

    lines = _gitattributes_lines(project)
    assert lines.count(GITATTRIBUTES_UNION) == 1
    assert "*.png binary" in lines


def test_vendor_adds_gitattributes_union(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()

    assert spine.main(
        ["vendor", "--project-root", str(project), "--spine-dir", str(source), "--skills=writing-plans", "--targets=cursor"]
    ) == 0

    assert _gitattributes_lines(project) == [GITATTRIBUTES_UNION]


def test_update_adds_gitattributes_union(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    (project / ".gitattributes").unlink()

    assert spine.main(["update", "--project-root", str(project), "--no-pull", "--no-mkdocs-prompt"]) == 0

    assert GITATTRIBUTES_UNION in _gitattributes_lines(project)


def test_self_install_skips_gitattributes(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)

    assert _install(source, source) == 0

    assert not (source / ".gitattributes").exists()


def _update_output(project: Path, capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    assert spine.main(["update", "--project-root", str(project), "--no-pull", "--no-mkdocs-prompt"]) == 0
    return capsys.readouterr().out


def test_update_hints_migrate_when_legacy_files_exist(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    legacy = project / "docs" / "memory" / "global" / "decision-log.md"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text("# Decision Log\n\n### 2026-01-01 - Old decision\n\nBody.\n", encoding="utf-8")

    assert "spine.py memory migrate" in _update_output(project, capsys)

    legacy.unlink()
    progress = project / "docs" / "memory" / "ledger" / "progress.md"
    progress.write_text("# Progress\n\n## Current state\n- x\n\n## Delivery log (newest first)\n", encoding="utf-8")
    assert "spine.py memory migrate" in _update_output(project, capsys)


def test_update_no_hint_without_legacy_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0

    assert "memory migrate" not in _update_output(project, capsys)


# =============================================================================
# Vendor default (install vendors on every OS; --symlink opts into symlink wiring)
# =============================================================================


def _hint_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.startswith("HINT:")]


def _symlinks_under(project: Path) -> list[Path]:
    found: list[Path] = []
    for relative in (".agents/skills", ".cursor/skills", ".claude/skills"):
        root = project / relative
        if root.is_symlink():
            found.append(root)
        elif root.is_dir():
            found.extend(child for child in root.iterdir() if child.is_symlink())
    return found


def test_install_defaults_to_vendor_on_linux(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()

    assert _install(project, source) == 0

    vendored = project / ".spine"
    assert vendored.is_dir() and not vendored.is_symlink()
    assert not (vendored / ".git").exists()
    assert (project / ".spine-vendor").is_file()
    skill = project / ".agents" / "skills" / "writing-plans"
    assert skill.is_dir() and not skill.is_symlink()
    ignores = (project / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".spine" not in ignores and ".agents/" not in ignores
    assert GITATTRIBUTES_UNION in _gitattributes_lines(project)


def test_add_skill_in_vendor_project_copies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    extra = source / "skills" / "extra-skill"
    extra.mkdir()
    (extra / "SKILL.md").write_text("# extra\n", encoding="utf-8")
    project.mkdir()
    assert _install(project, source) == 0

    assert spine.main(
        ["install", "--project-root", str(project), "--spine-dir", str(source), "--add-skill=extra-skill"]
    ) == 0

    added = project / ".agents" / "skills" / "extra-skill"
    assert added.is_dir() and not added.is_symlink()
    assert (added / "SKILL.md").is_file()


def test_install_symlink_flag_keeps_symlink_layout(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()

    assert _install(project, source, "--symlink") == 0

    assert (project / ".spine").is_symlink()
    assert not (project / ".spine-vendor").exists()
    assert (project / ".agents" / "skills" / "writing-plans").is_symlink()


def test_self_install_stays_symlink_without_flag(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _spine_fixture(source)

    assert _install(source, source) == 0

    assert not (source / ".spine-vendor").exists()
    assert (source / ".agents" / "skills" / "writing-plans").is_symlink()


def test_windows_install_refuses_symlink_flag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()

    assert _install(project, source, "--symlink") == 1
    assert list(project.iterdir()) == []


def test_symlink_flag_refused_on_vendor_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source) == 0

    assert _install(project, source, "--symlink") == 1
    assert (project / ".spine").is_dir() and not (project / ".spine").is_symlink()
    assert not _symlinks_under(project)


def test_update_keeps_symlink_project_and_prints_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0

    out = _update_output(project, capsys)

    assert (project / ".spine").is_symlink()
    hints = _hint_lines(out)
    assert len(hints) == 1 and "install --force" in hints[0]


def test_install_update_keeps_symlink_project_and_prints_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    capsys.readouterr()

    assert _install(project, source, "--update") == 0

    assert (project / ".spine").is_symlink()
    assert not (project / ".spine-vendor").exists()
    hints = _hint_lines(capsys.readouterr().out)
    assert len(hints) == 1 and "install --force" in hints[0]


def test_symlink_flag_and_self_install_print_no_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    capsys.readouterr()

    assert _install(project, source, "--symlink") == 0
    assert _install(project, source, "--symlink", "--update") == 0
    assert _install(source, source) == 0

    assert _hint_lines(capsys.readouterr().out) == []


def test_install_force_converts_symlink_project_to_vendor(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _install(project, source, "--symlink") == 0
    assert (project / ".spine").is_symlink()

    assert _install(project, source, "--force") == 0

    vendored = project / ".spine"
    assert vendored.is_dir() and not vendored.is_symlink()
    assert (project / ".spine-vendor").is_file()
    assert not _symlinks_under(project)


def _add_mkdocs_template(source: Path) -> None:
    mkdocs = source / "templates" / "docs" / "mkdocs"
    mkdocs.mkdir(parents=True)
    (mkdocs / "mkdocs.yml").write_text("site_name: PROJECT_NAME_PLACEHOLDER\n", encoding="utf-8")


@pytest.mark.parametrize("command", ["install", "vendor"])
def test_vendor_install_with_mkdocs_seeds_templates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("spine_cli.mkdocs_setup._runner", lambda _project: None)
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_mkdocs_template(source)
    project.mkdir()

    code = spine.main(
        [
            command,
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--skills=writing-plans",
            "--targets=cursor",
            "--with-mkdocs",
            "--no-pre-commit",
        ]
    )

    assert code == 0
    assert (project / ".spine-vendor").is_file()
    assert (project / "docs" / "mkdocs" / "mkdocs.yml").read_text(encoding="utf-8") == "site_name: proj\n"
    assert "docs/mkdocs/site/" in _gitignore_lines(project)


def test_vendor_install_without_mkdocs_flag_skips_mkdocs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("spine_cli.mkdocs_setup._runner", lambda _project: None)
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_mkdocs_template(source)
    project.mkdir()

    assert _install(project, source) == 0

    assert not (project / "docs" / "mkdocs").exists()


# =============================================================================
# Vendor update (update --project-root run from the Spine clone)
# =============================================================================

VENDOR_COMMIT_LINE = 'git commit -m "chore: update vendored Spine"'


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "init.defaultBranch=develop", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _vendor_install(project: Path, source: Path) -> int:
    return spine.main(
        [
            "vendor",
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--skills=writing-plans",
            "--targets=cursor,opencode",
            "--no-mkdocs-prompt",
            "--no-pre-commit",
        ]
    )


def _vendor_update(project: Path, *extra: str) -> int:
    return spine.main(["update", "--project-root", str(project), "--no-mkdocs-prompt", *extra])


def _vendored_state(project: Path) -> tuple[list[str], bytes]:
    vendored = project / ".spine"
    files = sorted(str(path.relative_to(vendored)) for path in vendored.rglob("*"))
    return files, (project / ".spine-vendor").read_bytes()


def _change_upstream(source: Path) -> None:
    (source / "rules" / "04-new.md").write_text("# new\n", encoding="utf-8")
    (source / "rules" / "old.md").unlink()
    (source / "skills" / "writing-plans" / "SKILL.md").write_text("# skill v2\n", encoding="utf-8")


@pytest.fixture
def isolated_git_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Fixed identity, no signing, no developer config."""
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n\tname = Test\n\temail = test@example.com\n[commit]\n\tgpgsign = false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def vendor_repo(
    tmp_path: Path, isolated_git_config: None, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path]:
    """Vendor project committed on a clean ``develop``; ``.spine-vendor`` names a stale source."""
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    (source / "rules" / "old.md").write_text("# old\n", encoding="utf-8")
    project.mkdir()
    _git(project, "init", "-q")
    assert _vendor_install(project, source) == 0
    (project / ".spine-vendor").write_text(
        "mode=vendor\nupdated_at=2026-01-01T00:00:00Z\nsource=/stale/path\n", encoding="utf-8"
    )
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "vendor spine")
    return source, project


def _pull_recorder(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Path, bool]]:
    calls: list[tuple[Path, bool]] = []

    def record(repo: Path, _log: object, *, ff_only: bool = False) -> None:
        calls.append((repo, ff_only))

    monkeypatch.setattr("spine_cli.update._git_pull", record)
    return calls


def test_vendor_update_refreshes_tree_without_commit(
    vendor_repo: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    source, project = vendor_repo
    head = _git(project, "rev-parse", "HEAD")
    _change_upstream(source)
    capsys.readouterr()

    code = _vendor_update(project, "--spine-dir", str(source), "--no-pull")

    out = capsys.readouterr().out
    assert code == 0
    assert (project / ".spine" / "rules" / "04-new.md").is_file()
    assert not (project / ".spine" / "rules" / "old.md").exists()
    skill = project / ".agents" / "skills" / "writing-plans" / "SKILL.md"
    assert skill.read_text(encoding="utf-8") == "# skill v2\n"
    assert f"source={source}\n" in (project / ".spine-vendor").read_text(encoding="utf-8")
    assert _git(project, "rev-parse", "HEAD") == head
    assert "Changed: " in out
    assert "git add " in out and VENDOR_COMMIT_LINE in out


def test_vendor_update_ignores_untracked_files(
    vendor_repo: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    source, project = vendor_repo
    _change_upstream(source)
    (project / "notes.txt").write_text("scratch\n", encoding="utf-8")
    capsys.readouterr()

    code = _vendor_update(project, "--spine-dir", str(source), "--no-pull")

    out = capsys.readouterr().out
    assert code == 0
    add_line = next(line for line in out.splitlines() if VENDOR_COMMIT_LINE in line)
    assert "notes.txt" not in add_line
    assert ".spine" in add_line


def test_vendor_update_pulls_running_clone_ff_only(
    vendor_repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    source, project = vendor_repo
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: source)
    calls = _pull_recorder(monkeypatch)

    assert _vendor_update(project, "--no-pull") == 0
    assert calls == []
    assert f"source={source}\n" in (project / ".spine-vendor").read_text(encoding="utf-8")

    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "update")
    assert _vendor_update(project) == 0
    assert calls == [(source, True)]


def test_git_pull_ff_only_runs_ff_only_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spine_cli import update
    from spine_cli.log import Log

    calls: list[list[str]] = []

    def fake_run(args: list[str], **_kwargs: object) -> object:
        calls.append(list(args))

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr("spine_cli.update.subprocess.run", fake_run)
    update._git_pull(tmp_path, Log(), ff_only=True)

    assert calls == [["git", "-C", str(tmp_path), "pull", "--ff-only"]]


def test_vendor_update_dry_run_writes_nothing(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, project = vendor_repo
    _change_upstream(source)
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: source)
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project, "--dry-run")

    out = capsys.readouterr().out
    assert code == 0
    assert "pull --ff-only" in out
    assert "Would copy" in out
    assert "Dry run: nothing written." in out
    assert _vendored_state(project) == before
    assert _git(project, "status", "--porcelain") == ""


def test_vendor_update_refuses_tracked_changes(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, project = vendor_repo
    _change_upstream(source)
    (project / "opencode.json").write_text("{}\n", encoding="utf-8")
    calls = _pull_recorder(monkeypatch)
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project, "--spine-dir", str(source))

    err = capsys.readouterr().err
    assert code == 1
    assert calls == []
    assert _vendored_state(project) == before
    assert "opencode.json" in err and "commit or stash" in err


@pytest.mark.parametrize("checkout", [["-b", "feature/x"], ["--detach"]], ids=["feature", "detached"])
def test_vendor_update_refuses_branch_other_than_develop(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    checkout: list[str],
) -> None:
    source, project = vendor_repo
    _git(project, "checkout", "-q", *checkout)
    _change_upstream(source)
    calls = _pull_recorder(monkeypatch)
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project, "--spine-dir", str(source))

    err = capsys.readouterr().err
    assert code == 1
    assert calls == []
    assert _vendored_state(project) == before
    assert "not develop" in err and "git checkout develop" in err


def test_vendor_update_refuses_outside_git_work_tree(
    tmp_path: Path,
    isolated_git_config: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    assert _vendor_install(project, source) == 0
    (source / "skills" / "writing-plans" / "SKILL.md").write_text("# skill v2\n", encoding="utf-8")
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project, "--spine-dir", str(source), "--no-pull")

    assert code == 1
    assert _vendored_state(project) == before
    assert "git init" in capsys.readouterr().err


@pytest.mark.parametrize("state", ["dirty", "feature"])
def test_install_update_on_vendor_project_applies_refusals(
    vendor_repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    source, project = vendor_repo
    if state == "dirty":
        (project / "opencode.json").write_text("{}\n", encoding="utf-8")
    else:
        _git(project, "checkout", "-q", "-b", "feature/x")
    _change_upstream(source)
    calls = _pull_recorder(monkeypatch)
    before = _vendored_state(project)

    code = spine.main(
        [
            "install",
            "--update",
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--skills=writing-plans",
            "--targets=cursor,opencode",
            "--no-mkdocs-prompt",
        ]
    )

    assert code == 1
    assert calls == []
    assert _vendored_state(project) == before


def test_install_update_from_vendored_spine_prints_clone_command(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, project = vendor_repo
    (project / ".spine-vendor").write_text(f"mode=vendor\nsource={source}\n", encoding="utf-8")
    _git(project, "commit", "-q", "-am", "real source")
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: project / ".spine")
    before = _vendored_state(project)
    capsys.readouterr()

    code = spine.main(["install", "--update", "--project-root", str(project), "--no-mkdocs-prompt"])

    assert code == 1
    assert _vendored_state(project) == before
    expected = f"python3 {source}/scripts/spine.py update --project-root={project}"
    assert expected in capsys.readouterr().err


def test_update_from_vendored_spine_prints_clone_command(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, project = vendor_repo
    (project / ".spine-vendor").write_text(f"mode=vendor\nsource={source}\n", encoding="utf-8")
    _git(project, "commit", "-q", "-am", "real source")
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: project / ".spine")
    calls = _pull_recorder(monkeypatch)
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project)

    assert code == 1
    assert calls == []
    assert _vendored_state(project) == before
    expected = f"python3 {source}/scripts/spine.py update --project-root={project}"
    assert expected in capsys.readouterr().err


def test_update_from_vendored_spine_uses_placeholder_when_source_missing(
    vendor_repo: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _source, project = vendor_repo
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: project / ".spine")
    before = _vendored_state(project)
    capsys.readouterr()

    code = _vendor_update(project)

    assert code == 1
    assert _vendored_state(project) == before
    expected = f"python3 <path-to-spine-clone>/scripts/spine.py update --project-root={project}"
    assert expected in capsys.readouterr().err


def test_vendor_update_alias_runs_update_path(vendor_repo: tuple[Path, Path]) -> None:
    source, project = vendor_repo
    head = _git(project, "rev-parse", "HEAD")
    _change_upstream(source)
    alias = ["vendor", "--update", "--project-root", str(project), "--spine-dir", str(source), "--no-pull"]

    (project / "opencode.json").write_text("{}\n", encoding="utf-8")
    assert spine.main([*alias, "--no-mkdocs-prompt"]) == 1
    assert not (project / ".spine" / "rules" / "04-new.md").exists()

    _git(project, "checkout", "-q", "--", "opencode.json")
    assert spine.main([*alias, "--no-mkdocs-prompt"]) == 0
    assert (project / ".spine" / "rules" / "04-new.md").is_file()
    assert _git(project, "rev-parse", "HEAD") == head


def test_symlink_update_skips_vendor_checks(tmp_path: Path, isolated_git_config: None) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    _git(project, "init", "-q")
    assert _install(project, source, "--symlink") == 0
    (project / "README.md").write_text("v1\n", encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "symlink spine")
    _git(project, "checkout", "-q", "-b", "feature/x")
    (project / "README.md").write_text("v2\n", encoding="utf-8")

    assert _vendor_update(project, "--no-pull") == 0
    assert (project / ".spine").is_symlink()


# =============================================================================
# Core skill default (new projects get the core; update keeps installed + core)
# =============================================================================

FIVE_CORE_SKILLS = CORE_SKILLS[:5]


def _add_skills(source: Path, *names: str) -> None:
    for name in names:
        skill = source / "skills" / name
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(f"# {name}\n", encoding="utf-8")


def _catalog_fixture(source: Path) -> None:
    """Spine fixture whose catalog holds every core skill plus ``extra-skill``."""
    _spine_fixture(source)
    _add_skills(source, *CORE_SKILLS, "extra-skill")


def _catalog_entries(project: Path, source: Path) -> set[str]:
    """Names under ``.agents/skills`` that are not ``/spine-*`` workflow bundles."""
    hub = project / ".agents" / "skills"
    return {child.name for child in hub.iterdir()} - set(workflow_names(source))


def _symlink_update(project: Path) -> int:
    return spine.main(
        ["update", "--project-root", str(project), "--no-pull", "--no-mkdocs-prompt"]
    )


@pytest.mark.parametrize("layout", ["vendor", "symlink"])
def test_fresh_install_installs_exactly_core_skills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, layout: str
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    extra = ("--symlink",) if layout == "symlink" else ()

    assert _install_default(project, source, *extra) == 0

    assert _catalog_entries(project, source) == set(CORE_SKILLS)
    assert (project / ".agents" / "skills" / "spine-plan" / "SKILL.md").is_file()


def test_core_flag_matches_default_selection(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    _catalog_fixture(source)
    default_project = tmp_path / "default"
    core_project = tmp_path / "core"
    default_project.mkdir()
    core_project.mkdir()

    assert _install_default(default_project, source, "--symlink") == 0
    assert _install_default(core_project, source, "--symlink", "--core") == 0

    assert _catalog_entries(core_project, source) == set(CORE_SKILLS)
    assert _catalog_entries(core_project, source) == _catalog_entries(default_project, source)


def test_install_skills_all_installs_whole_catalog(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()

    assert _install_default(project, source, "--symlink", "--skills=all") == 0

    assert _catalog_entries(project, source) == set(CORE_SKILLS) | {"extra-skill"}


@pytest.mark.parametrize("command", ["update", "install-update"])
def test_symlink_update_keeps_installed_skills_plus_core(tmp_path: Path, command: str) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_skills(source, "extra-skill")
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=writing-plans,extra-skill") == 0
    _add_skills(source, *CORE_SKILLS, "new-upstream")

    if command == "update":
        code = _symlink_update(project)
    else:
        code = _install_default(project, source, "--symlink", "--update")

    assert code == 0
    assert _catalog_entries(project, source) == {"writing-plans", "extra-skill"} | set(CORE_SKILLS)


def test_update_adds_grill_me_to_five_skill_project(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=" + ",".join(FIVE_CORE_SKILLS)) == 0
    assert _catalog_entries(project, source) == set(FIVE_CORE_SKILLS)

    assert _symlink_update(project) == 0

    assert _catalog_entries(project, source) == set(CORE_SKILLS)


def test_vendor_update_keeps_installed_skills_plus_core(vendor_repo: tuple[Path, Path]) -> None:
    source, project = vendor_repo
    _add_skills(source, *CORE_SKILLS, "new-upstream")
    (source / "skills" / "writing-plans" / "SKILL.md").write_text("# skill v2\n", encoding="utf-8")

    assert _vendor_update(project, "--spine-dir", str(source), "--no-pull") == 0

    assert _catalog_entries(project, source) == {"writing-plans"} | set(CORE_SKILLS)
    skill = project / ".agents" / "skills" / "writing-plans" / "SKILL.md"
    assert skill.read_text(encoding="utf-8") == "# skill v2\n"


def test_install_rerun_keeps_installed_skills_plus_core(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_skills(source, "extra-skill")
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=writing-plans,extra-skill") == 0
    _add_skills(source, *CORE_SKILLS, "new-upstream")

    assert _install_default(project, source, "--symlink") == 0

    assert _catalog_entries(project, source) == {"writing-plans", "extra-skill"} | set(CORE_SKILLS)


def test_install_force_conversion_keeps_installed_skills_plus_core(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_skills(source, "extra-skill")
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=writing-plans,extra-skill") == 0
    _add_skills(source, *CORE_SKILLS, "new-upstream")

    assert _install_default(project, source, "--force") == 0

    assert (project / ".spine-vendor").is_file()
    entries = _catalog_entries(project, source)
    assert entries == {"writing-plans", "extra-skill"} | set(CORE_SKILLS)
    for name in entries:
        entry = project / ".agents" / "skills" / name
        assert entry.is_dir() and not entry.is_symlink(), name


def test_update_without_catalog_skills_installs_core(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=writing-plans") == 0
    assert _install_default(project, source, "--remove-skill=writing-plans") == 0
    assert _catalog_entries(project, source) == set()

    assert _symlink_update(project) == 0

    assert _catalog_entries(project, source) == set(CORE_SKILLS)


def test_update_restores_removed_core_skill(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink") == 0
    assert _install_default(project, source, "--remove-skill=grill-me") == 0
    assert not (project / ".agents" / "skills" / "grill-me").exists()

    assert _symlink_update(project) == 0

    assert (project / ".agents" / "skills" / "grill-me").exists()


def test_install_update_core_flag_trims_to_core(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=all") == 0
    assert "extra-skill" in _catalog_entries(project, source)

    assert _install_default(project, source, "--symlink", "--update", "--core") == 0

    assert _catalog_entries(project, source) == set(CORE_SKILLS)


LOCAL_SKILL = "project-local-skill"


def _add_local_skill(project: Path, *trees: str) -> None:
    """Write a project-local skill (not in the Spine catalog) under each skill tree."""
    for tree in trees:
        skill = project / tree / LOCAL_SKILL
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text("# local\n", encoding="utf-8")


def _has_local_skill(project: Path, tree: str) -> bool:
    return (project / tree / LOCAL_SKILL / "SKILL.md").is_file()


@pytest.mark.parametrize("command", ["update", "install-update"])
def test_update_keeps_project_local_skill(tmp_path: Path, command: str) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink") == 0
    _add_local_skill(project, ".agents/skills")

    if command == "update":
        code = _symlink_update(project)
    else:
        code = _install_default(project, source, "--symlink", "--update")

    assert code == 0
    assert _has_local_skill(project, ".agents/skills")


def test_vendor_update_keeps_project_local_skill(vendor_repo: tuple[Path, Path]) -> None:
    source, project = vendor_repo
    trees = (".agents/skills", ".claude/skills", ".cursor/skills")
    _add_local_skill(project, *trees)
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "local skill")

    assert _vendor_update(project, "--spine-dir", str(source), "--no-pull") == 0

    for tree in trees:
        assert _has_local_skill(project, tree), tree


def test_vendor_update_keeps_local_skill_copies_in_ide_trees(
    vendor_repo: tuple[Path, Path],
) -> None:
    source, project = vendor_repo
    _add_local_skill(project, ".agents/skills", ".claude/skills", ".cursor/skills")
    for tree in (".claude/skills", ".cursor/skills"):
        (project / tree / LOCAL_SKILL / "SKILL.md").write_text("# newer\n", encoding="utf-8")
    seed_only = project / ".agents" / "skills" / "hub-only-skill"
    seed_only.mkdir()
    (seed_only / "SKILL.md").write_text("# hub only\n", encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "local skills")
    (source / "skills" / "writing-plans" / "SKILL.md").write_text("# skill v2\n", encoding="utf-8")

    assert _vendor_update(project, "--spine-dir", str(source), "--no-pull") == 0

    for tree in (".claude/skills", ".cursor/skills"):
        local = project / tree / LOCAL_SKILL / "SKILL.md"
        assert local.read_text(encoding="utf-8") == "# newer\n", tree
        seeded = project / tree / "hub-only-skill" / "SKILL.md"
        assert seeded.read_text(encoding="utf-8") == "# hub only\n", tree
        catalog = project / tree / "writing-plans" / "SKILL.md"
        assert catalog.read_text(encoding="utf-8") == "# skill v2\n", tree


def test_core_trim_removes_catalog_skill_and_keeps_local_skill(tmp_path: Path) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=all") == 0
    _add_local_skill(project, ".agents/skills")

    assert _install_default(project, source, "--symlink", "--update", "--core") == 0

    assert not (project / ".agents" / "skills" / "extra-skill").exists()
    assert _has_local_skill(project, ".agents/skills")


def test_dry_run_update_lists_catalog_skill_removals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _catalog_fixture(source)
    project.mkdir()
    assert _install_default(project, source, "--symlink", "--skills=all") == 0
    _add_local_skill(project, ".agents/skills")
    capsys.readouterr()

    code = _install_default(project, source, "--symlink", "--update", "--core", "--dry-run")

    out = capsys.readouterr().out
    assert code == 0
    assert "Would remove skill (not in selection): extra-skill" in out
    assert LOCAL_SKILL not in out
    assert (project / ".agents" / "skills" / "extra-skill").exists()


def test_docs_state_update_keeps_local_skills() -> None:
    for relative in ("commands/spine-update.md", "README.md"):
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        assert "never removes project-local skills" in text, relative


def test_readme_documents_core_default() -> None:
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "--skills=all" in text
    assert "grill-me" in text
    for stale in ("full skill catalog", "minimal 5-skill", "default is now `all`"):
        assert stale not in text, stale


def test_agents_md_documents_core_default() -> None:
    text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "Trial skill (opt-in)" not in text
    assert "add-skill=grill-me --project-root=." not in text
    core_section = text.split("**Core skills**", 1)[1].split("\n\n", 2)[1]
    for name in CORE_SKILLS:
        assert f"`{name}`" in core_section, name


def _policy_core_section(text: str) -> str:
    return text.split("### Core obrigatório", 1)[1].split("\n### ", 1)[0]


@pytest.mark.parametrize(
    "relative",
    ["templates/docs/governance/skills-policy.md", "docs/governance/skills-policy.md"],
    ids=["template", "spine"],
)
def test_skills_policy_core_lists_core_skills(relative: str) -> None:
    text = (REPO_ROOT / relative).read_text(encoding="utf-8")
    core = _policy_core_section(text)
    for name in CORE_SKILLS:
        assert name in core, name
    if relative.startswith("templates/"):
        assert "install --add-skill=grill-me" not in text
        assert "full skill catalog by default" not in text


def test_spine_update_documents_kept_skills() -> None:
    text = (REPO_ROOT / "commands" / "spine-update.md").read_text(encoding="utf-8")
    assert "install --add-skill=" in text


# =============================================================================
# Removed copy and rsync modes (legacy layouts convert to vendor)
# =============================================================================


@pytest.mark.parametrize(
    ("flag", "platform"),
    [("--copy", "linux"), ("--rsync", "linux"), ("--copy", "win32")],
    ids=["copy-linux", "rsync-linux", "copy-win32"],
)
def test_removed_layout_flags_are_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flag: str,
    platform: str,
) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    capsys.readouterr()

    assert _install(project, source, flag) == 1

    assert not (project / ".spine").exists() and not (project / ".spine").is_symlink()
    assert not (project / ".spine-vendor").exists()
    assert not (project / ".gitignore").exists()
    err = capsys.readouterr().err
    assert flag in err and "vendor" in err and "--symlink" in err


def test_install_help_hides_removed_layout_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        spine.main(["install", "--help"])

    out = capsys.readouterr().out
    assert "--copy" not in out
    assert "--rsync" not in out


def _to_rsync(project: Path, source: Path) -> None:
    """Turn a symlink install into the removed rsync layout (real ``.spine``)."""
    spine_dir = project / ".spine"
    spine_dir.unlink()
    shutil.copytree(source, spine_dir, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    (spine_dir / ".spine-canonical-source").write_text(f"{source}\n", encoding="utf-8")


def _materialize(path: Path) -> None:
    """Replace every symlink under ``path``, outermost first, with a real copy."""
    if path.is_symlink():
        target = path.resolve()
        path.unlink()
        if target.is_dir():
            shutil.copytree(target, path)
        else:
            shutil.copy2(target, path)
        return
    if path.is_dir():
        for child in list(path.iterdir()):
            _materialize(child)


def _to_hybrid(project: Path) -> None:
    """Turn a symlink install into the removed ``--copy`` layout (real IDE trees)."""
    for top in (".agents", ".cursor", ".claude", ".opencode"):
        _materialize(project / top)
    gitignore = project / ".gitignore"
    kept = [line for line in _gitignore_lines(project) if line != ".agents/"]
    gitignore.write_text("\n".join(kept) + "\n", encoding="utf-8")


@pytest.mark.parametrize(
    "case",
    [
        "rsync",
        "hybrid",
        "hybrid-opencode-only",
        "symlink",
        "symlink-with-local-files",
        "vendor",
        "fresh",
        "self-install",
    ],
)
def test_legacy_layout_detection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    from spine_cli.install import legacy_layout

    monkeypatch.setattr(sys, "platform", "linux")
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    project.mkdir()
    if case == "self-install":
        assert _install(source, source) == 0
        assert legacy_layout(source) is None
        return
    if case == "vendor":
        assert _install(project, source) == 0
    elif case != "fresh":
        assert _install(project, source, "--symlink", "--no-pre-commit") == 0

    expected: str | None = None
    if case == "rsync":
        _to_rsync(project, source)
        expected = "rsync"
    elif case == "hybrid":
        _to_hybrid(project)
        expected = "hybrid"
    elif case == "hybrid-opencode-only":
        command = project / ".opencode" / "commands" / "spine-plan.md"
        command.unlink()
        shutil.copy2(source / "commands" / "spine-plan.md", command)
        expected = "hybrid"
    elif case == "symlink-with-local-files":
        (project / ".cursor" / "commands" / "deploy.md").write_text("# deploy\n", encoding="utf-8")
        local = project / ".agents" / "skills" / "local-skill"
        local.mkdir()
        (local / "SKILL.md").write_text("# local\n", encoding="utf-8")

    assert legacy_layout(project) == expected


def _legacy_repo(tmp_path: Path, layout: str) -> tuple[Path, Path]:
    """Committed project on ``develop`` in the removed rsync or hybrid layout."""
    source = tmp_path / "spine"
    project = tmp_path / "proj"
    _spine_fixture(source)
    _add_skills(source, "extra-skill")
    project.mkdir()
    _git(project, "init", "-q")
    assert _install_default(
        project, source, "--symlink", "--no-pre-commit", "--skills=writing-plans,extra-skill"
    ) == 0
    if layout == "rsync":
        _to_rsync(project, source)
    else:
        _to_hybrid(project)
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", f"{layout} spine")
    return source, project


def _run_conversion(project: Path, source: Path, command: str, *update_extra: str) -> int:
    if command == "update":
        return _vendor_update(project, "--spine-dir", str(source), *update_extra)
    if command == "install-update":
        return _install_default(project, source, "--update")
    return _install_default(project, source)


@pytest.mark.parametrize(
    ("layout", "command"),
    [
        ("rsync", "update"),
        ("rsync", "install-update"),
        ("rsync", "install"),
        ("hybrid", "update"),
        ("hybrid", "install-update"),
        ("hybrid", "install"),
    ],
    ids=[
        "rsync-update",
        "rsync-install-update",
        "rsync-install",
        "hybrid-update",
        "hybrid-install-update",
        "hybrid-install",
    ],
)
def test_legacy_layout_converts_to_vendor(
    tmp_path: Path,
    isolated_git_config: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    layout: str,
    command: str,
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source, project = _legacy_repo(tmp_path, layout)
    head = _git(project, "rev-parse", "HEAD")
    capsys.readouterr()

    code = _run_conversion(project, source, command, "--no-pull")

    out = capsys.readouterr().out
    assert code == 0
    vendored = project / ".spine"
    assert vendored.is_dir() and not vendored.is_symlink()
    assert not (vendored / ".git").exists()
    assert not (vendored / ".spine-canonical-source").exists()
    assert f"source={source.resolve()}" in (project / ".spine-vendor").read_text(encoding="utf-8")
    assert not _symlinks_under(project)
    ignores = _gitignore_lines(project)
    assert ".spine" not in ignores and ".agents/" not in ignores
    assert _catalog_entries(project, source) == {"writing-plans", "extra-skill"}
    assert _git(project, "rev-parse", "HEAD") == head
    if command == "update":
        add_line = next(line for line in out.splitlines() if "git add" in line)
        assert ".spine" in add_line.split("git add", 1)[1].split()
        assert VENDOR_COMMIT_LINE in add_line


@pytest.mark.parametrize(
    ("layout", "command", "state"),
    [
        ("rsync", "update", "dirty"),
        ("hybrid", "update", "feature"),
        ("rsync", "install-update", "feature"),
        ("hybrid", "install-update", "dirty"),
    ],
    ids=[
        "rsync-update-dirty",
        "hybrid-update-feature",
        "rsync-install-update-feature",
        "hybrid-install-update-dirty",
    ],
)
def test_legacy_layout_conversion_refused(
    tmp_path: Path,
    isolated_git_config: None,
    monkeypatch: pytest.MonkeyPatch,
    layout: str,
    command: str,
    state: str,
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    source, project = _legacy_repo(tmp_path, layout)
    if state == "dirty":
        (project / "opencode.json").write_text("{}\n", encoding="utf-8")
    else:
        _git(project, "checkout", "-q", "-b", "feature/x")
    calls = _pull_recorder(monkeypatch)
    spine_dir = project / ".spine"
    was_symlink = spine_dir.is_symlink()
    gitignore = (project / ".gitignore").read_bytes()

    assert _run_conversion(project, source, command) == 1

    assert spine_dir.is_symlink() is was_symlink and spine_dir.is_dir()
    assert not (project / ".spine-vendor").exists()
    assert (project / ".gitignore").read_bytes() == gitignore
    assert calls == []


def test_update_from_rsync_copy_prints_clone_command(
    tmp_path: Path,
    isolated_git_config: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    _source, project = _legacy_repo(tmp_path, "rsync")
    monkeypatch.setattr("spine_cli.paths.package_spine_root", lambda: project / ".spine")
    calls = _pull_recorder(monkeypatch)
    capsys.readouterr()

    code = _vendor_update(project)

    assert code == 1
    err = capsys.readouterr().err
    assert f"python3 <path-to-spine-clone>/scripts/spine.py update --project-root={project}" in err
    assert (project / ".spine" / ".spine-canonical-source").is_file()
    assert not (project / ".spine-vendor").exists()
    assert calls == []
