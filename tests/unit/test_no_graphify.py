"""Regression guard: Graphify was removed from Spine (DEC 2026-12-04-remove-graphify)."""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCANNED_DIRS = ("rules", "agents", "commands", "skills", "scripts", "templates", "tests")
SCANNED_FILES = ("README.md", "AGENTS.md")
SKIPPED_PARTS = {"__pycache__"}
TERM = "graphify"


def _scanned_files() -> list[Path]:
    files = [REPO_ROOT / name for name in SCANNED_FILES]
    for directory in SCANNED_DIRS:
        files.extend(path for path in (REPO_ROOT / directory).rglob("*") if path.is_file())
    return [
        path
        for path in files
        if not SKIPPED_PARTS.intersection(path.parts) and path != Path(__file__).resolve()
    ]


def test_no_tracked_source_mentions_graphify() -> None:
    offenders = []
    for path in _scanned_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if TERM in text.lower() or TERM in path.name.lower():
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert not offenders, f"Graphify references remain in: {sorted(offenders)}"
