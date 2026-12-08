"""Task IDs: parsing, ordering and collision-free allocation.

A task ID is either legacy ``NNN`` (``007``) or ``<prefix>-NNN`` (``fj-001``).
The prefix names the developer, so two developers planning on different
branches never pick the same ID. Legacy IDs stay valid; nothing is migrated.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

PREFIX_CONFIG_KEY = "spine.prefix"
NAME_CONFIG_KEY = "user.name"
SEQUENCE_DIGITS = 3
PREFIX_PATTERN = r"[a-z]{2,4}"
FIRST_SEQUENCE = 1

_NUMBER = rf"\d{{{SEQUENCE_DIGITS}}}"
_ID_PATTERN = rf"(?:{PREFIX_PATTERN}-)?{_NUMBER}"
_ID_RE = re.compile(rf"^{_ID_PATTERN}$")
_PREFIX_RE = re.compile(rf"^{PREFIX_PATTERN}$")
TASK_FILE_RE = re.compile(rf"^(?P<id>{_ID_PATTERN})-.+\.md$")
_PARTS_RE = re.compile(rf"^(?:(?P<prefix>{PREFIX_PATTERN})-)?(?P<number>{_NUMBER})$")

TASK_FOLDERS = (Path("docs/memory/active_tasks"), Path("docs/memory/completed_tasks"))
SET_PREFIX_HINT = "set one with: git config spine.prefix <xx> (2-4 lowercase letters)"

LEGACY_GROUP = 0
PREFIXED_GROUP = 1


class PrefixError(ValueError):
    """The developer prefix cannot be resolved or is invalid."""


def is_valid_task_id(task_id: str) -> bool:
    """Return whether ``task_id`` is legacy ``NNN`` or ``<prefix>-NNN``."""
    return bool(_ID_RE.match(task_id))


def task_id_from_filename(name: str) -> str | None:
    """Return the task ID a file name starts with, or ``None`` when it is not a task file.

    Args:
        name: File name such as ``007-x.md`` or ``fj-001-x.md``.

    Returns:
        ``007`` or ``fj-001``; ``None`` for ``_task-template.md`` and other names.
    """
    match = TASK_FILE_RE.match(name)
    return match.group("id") if match else None


def task_id_from_stem(stem: str) -> str:
    """Return the task ID a file stem starts with (``fj-001-x`` → ``fj-001``).

    Falls back to the first three characters, the legacy behaviour, when the
    stem is not a task file name.
    """
    return task_id_from_filename(f"{stem}.md") or stem[:SEQUENCE_DIGITS]


def is_task_filename(name: str) -> bool:
    """Return whether ``name`` is a task file name (legacy or prefixed)."""
    return task_id_from_filename(name) is not None


def task_sort_key(task_id: str) -> tuple[int, str, int]:
    """Order IDs: legacy by number, then prefixed by prefix and number.

    Args:
        task_id: A task ID; unparsable values sort first, as number 0.

    Returns:
        A comparable key.
    """
    match = _PARTS_RE.match(task_id)
    if match is None:
        return (LEGACY_GROUP, "", 0)
    prefix = match.group("prefix")
    if prefix is None:
        return (LEGACY_GROUP, "", int(match.group("number")))
    return (PREFIXED_GROUP, prefix, int(match.group("number")))


def initials_from_name(name: str) -> str | None:
    """Derive a prefix from a person's name.

    The first letters of the first and last word, ASCII-folded and lowercase
    (``Fernando Juste`` → ``fj``). A single word gives its first two letters.

    Args:
        name: Value of ``git config user.name``.

    Returns:
        A valid prefix, or ``None`` when the name holds fewer than two ASCII letters.
    """
    folded = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    words = [re.sub(r"[^a-z]", "", word) for word in folded.lower().split()]
    words = [word for word in words if word]
    if not words:
        return None
    if len(words) == 1:
        prefix = words[0][:2]
    else:
        prefix = words[0][0] + words[-1][0]
    return prefix if _PREFIX_RE.match(prefix) else None


def git_config(root: Path, key: str) -> str:
    """Return ``git config --get <key>`` as seen from ``root`` (local over global).

    Args:
        root: Any directory; outside a work tree only the global config applies.
        key: Config key such as ``spine.prefix``.

    Returns:
        The trimmed value, or ``""`` when the key is unset.
    """
    result = subprocess.run(
        ["git", "-C", str(root), "config", "--get", key], check=False, capture_output=True, text=True
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def resolve_prefix(root: Path) -> str:
    """Resolve the developer prefix: ``git config spine.prefix``, else name initials.

    Args:
        root: Project root (any directory inside the work tree).

    Returns:
        A prefix of 2-4 lowercase letters.

    Raises:
        PrefixError: When ``spine.prefix`` is invalid, or unset with no usable ``user.name``.
    """
    configured = git_config(root, PREFIX_CONFIG_KEY)
    if configured:
        if not _PREFIX_RE.match(configured):
            raise PrefixError(f"invalid spine.prefix {configured!r}: {SET_PREFIX_HINT}")
        return configured
    derived = initials_from_name(git_config(root, NAME_CONFIG_KEY))
    if derived is None:
        raise PrefixError(f"cannot derive a task prefix from git user.name: {SET_PREFIX_HINT}")
    return derived


def next_task_id(root: Path) -> str:
    """Allocate the next ``<prefix>-NNN`` for the current git identity.

    The sequence is max + 1 over ``active_tasks/`` and ``completed_tasks/`` for
    this prefix only; legacy and other developers' IDs are ignored.

    Args:
        root: Project root.

    Returns:
        The next free ID, starting at ``<prefix>-001``.

    Raises:
        PrefixError: When the prefix cannot be resolved.
    """
    prefix = resolve_prefix(root)
    highest = FIRST_SEQUENCE - 1
    for folder in TASK_FOLDERS:
        for path in (root / folder).glob("*.md"):
            match = _PARTS_RE.match(task_id_from_filename(path.name) or "")
            if match and match.group("prefix") == prefix:
                highest = max(highest, int(match.group("number")))
    return f"{prefix}-{highest + 1:0{SEQUENCE_DIGITS}d}"


def run_task_next_id(project_root: str | None) -> int:
    """CLI handler for ``spine.py task next-id``.

    Args:
        project_root: Optional project root; defaults to the current directory.

    Returns:
        ``0`` after printing the ID, ``1`` (message on stderr) when no prefix resolves.
    """
    root = Path(project_root).resolve() if project_root else Path.cwd()
    try:
        print(next_task_id(root))
    except PrefixError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0
