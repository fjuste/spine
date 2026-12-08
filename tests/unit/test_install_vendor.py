"""Vendor install is a spine.py subcommand, not a shell script."""

from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_install_vendor_script_removed() -> None:
    assert not Path("scripts/install-vendor.sh").exists()


def test_vendor_refuses_symlink_without_force() -> None:
    text = _read("scripts/spine_cli/install.py")
    assert "Symlink-mode Spine detected" in text
    assert "code=3" in text or "code: int = 3" in text or ", code=3" in text
    assert ".spine-vendor" in text


def test_vendor_copy_drops_nested_git() -> None:
    text = _read("scripts/spine_cli/vendor_copy.py")
    assert "removed nested .git" in text
    assert ".git" in text


def test_vendor_preserves_docs_memory_on_seed() -> None:
    text = _read("scripts/spine_cli/docs.py")
    assert "already exists, not overwriting" in text
    assert "DOCS_SEED_PATHS" in text


def test_readme_documents_vendor_install() -> None:
    text = _read("README.md")
    assert "## Vendor install (default)" in text
    assert "Optional: Vendor install" not in text
    assert "vendor --update --spine-dir" in text


def test_vendor_copy_skips_root_spine_self_link_and_tool_caches(tmp_path: Path) -> None:
    import sys

    sys.path.insert(0, str(Path("scripts").resolve()))
    from spine_cli.log import Log
    from spine_cli.vendor_copy import copy_vendor_tree

    source = tmp_path / "spine"
    (source / "rules").mkdir(parents=True)
    (source / "rules" / "01.md").write_text("rule", encoding="utf-8")
    (source / "docs").mkdir()
    (source / ".pytest_cache").mkdir()
    (source / ".spine").symlink_to(tmp_path / "elsewhere")
    dest = tmp_path / "project" / ".spine"

    copy_vendor_tree(source, dest, Log(dry_run=False), delete=False)

    assert (dest / "rules" / "01.md").is_file()
    assert not (dest / ".spine").exists() and not (dest / ".spine").is_symlink()
    assert not (dest / "docs").exists()
    assert not (dest / ".pytest_cache").exists()


def test_readme_documents_vendor_default() -> None:
    text = _read("README.md")
    assert "--symlink" in text
    assert "--no-pre-commit" in text
    assert "install --force" in text
    assert "symlink mode remains the default" not in text
    assert "Default on Linux and macOS (symlink wiring)" not in text


def test_agents_md_documents_vendor_default() -> None:
    text = _read("AGENTS.md")
    assert "Setup flow (default — vendor install on every OS)" in text
    assert "--symlink" in text
    assert "--no-pre-commit" in text
    assert "install --force" in text
    assert "symlink mode stays the default" not in text
    assert "Optional: Vendor install" not in text


def test_spine_update_documents_symlink_hint() -> None:
    text = _read("commands/spine-update.md")
    assert "HINT:" in text
    assert "install --force" in text


def test_readme_documents_vendor_update_from_clone() -> None:
    text = _read("README.md")
    assert "spine.py update --project-root=" in text
    assert "chore: update vendored Spine" in text
    assert "develop" in text
    assert "It refuses a vendored tree" not in text


def test_agents_md_documents_vendor_update() -> None:
    text = _read("AGENTS.md")
    assert "scripts/spine.py update --project-root=" in text


def test_spine_update_documents_vendor_path() -> None:
    text = _read("commands/spine-update.md")
    assert "update --project-root=" in text
    assert "develop" in text
    assert "chore: update vendored Spine" in text


def test_readme_documents_legacy_layout_conversion() -> None:
    text = _read("README.md")
    body, version = text.split("\n## Version", 1)
    for term in ("--copy", "--rsync", "removed", "update"):
        assert term in body, term
    assert "converted to vendor" in body
    assert "--copy" in version


def test_agents_md_documents_legacy_layout_conversion() -> None:
    text = _read("AGENTS.md")
    assert "symlink or hybrid" not in text
    assert "Differs from `--copy`" not in text
    assert "converted to vendor" in text


def test_spine_update_documents_legacy_layout_conversion() -> None:
    text = _read("commands/spine-update.md")
    assert "--rsync" in text
    assert "converted to vendor" in text
