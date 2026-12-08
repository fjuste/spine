"""Regression guard: the --copy and --rsync install modes were removed (fj-014)."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIPPED_PARTS = {"__pycache__"}
SCRIPT_TERMS = (
    "rsync_mode",
    "options.copy_mode",
    "copy_rsync_tree",
    "_populate_rsync",
    "RSYNC_SKIP_ROOT",
    "COPY_GITIGNORE_",
    "CANONICAL_SOURCE_FILE",
    "canonical_source",
    ".spine-canonical-source",
    "SPINE_CANONICAL_PATH",
    "spine-init",
    "--force or --copy",
)
DOC_TERMS = (".spine-canonical-source", "SPINE_CANONICAL_PATH", "spine-init")
DOC_DIRS = ("commands", "rules", "agents", "templates")
REMOVED_COMMAND = re.compile(r"spine\.py (install|update|vendor)[^\n`]*--(copy|rsync)\b")


def _files_under(directory: str) -> list[Path]:
    return [
        path
        for path in (REPO_ROOT / directory).rglob("*")
        if path.is_file() and not SKIPPED_PARTS.intersection(path.parts)
    ]


def _text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def _doc_texts() -> dict[str, str]:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    texts = {
        "README.md": readme.split("\n## Version", 1)[0],
        "AGENTS.md": (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8"),
    }
    for directory in DOC_DIRS:
        for path in _files_under(directory):
            text = _text(path)
            if text is not None:
                texts[str(path.relative_to(REPO_ROOT))] = text
    return texts


def test_scripts_do_not_reference_removed_modes() -> None:
    offenders = []
    for path in _files_under("scripts"):
        text = _text(path)
        if text is None:
            continue
        for term in SCRIPT_TERMS:
            if term in text:
                offenders.append(f"{path.relative_to(REPO_ROOT)}: {term}")
    assert not offenders, offenders


def test_docs_do_not_document_removed_modes() -> None:
    offenders = []
    for name, text in _doc_texts().items():
        for match in REMOVED_COMMAND.finditer(text):
            offenders.append(f"{name}: {match.group(0)}")
        for term in DOC_TERMS:
            if term in text:
                offenders.append(f"{name}: {term}")
    assert not offenders, offenders


def test_rsync_mode_tests_removed() -> None:
    assert not (REPO_ROOT / "tests" / "unit" / "test_rsync_mode.py").exists()
