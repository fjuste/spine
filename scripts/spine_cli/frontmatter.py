"""Write one field of a YAML frontmatter block without touching the rest of the file.

The lifecycle verbs (``task new``, ``task start``, ``task close``) edit task and
roadmap files that humans also edit. ``set_field`` therefore replaces or inserts
exactly one top-level field and leaves every other byte alone: comments, field
order, line endings and the body. Standard library only, Python 3.9+.
"""

from __future__ import annotations

import re

_LINE_RE = re.compile(r"[^\n]*\n|[^\n]+")
_MARKER = "---"
_QUOTE_START = "\"'[]{}&*!|>%@`#,?"
_QUOTE_INSIDE = (": ", " #")
INDENT = "  "
NO_FRONTMATTER = "text has no closed YAML frontmatter block"


def _bare(line: str) -> str:
    return line.rstrip("\r\n")


def _is_marker(line: str) -> bool:
    return _bare(line).rstrip() == _MARKER


def _is_continuation(line: str) -> bool:
    bare = _bare(line)
    return bool(bare) and (bare[0] in " \t" or bare == "-" or bare.startswith("- "))


def _scalar(value: str) -> str:
    """Render a scalar, double-quoted only when YAML would misread it."""
    if "\n" in value or "\r" in value:
        raise ValueError("a frontmatter value cannot contain a newline")
    needs_quote = (
        value != value.strip()
        or value[:1] in _QUOTE_START
        or value.startswith("- ")
        or value.endswith(":")
        or any(token in value for token in _QUOTE_INSIDE)
    )
    if not needs_quote or not value:
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _render(key: str, value: str | list[str], flow: bool, eol: str) -> list[str]:
    if isinstance(value, str):
        text = _scalar(value)
        return [f"{key}: {text}{eol}" if text else f"{key}:{eol}"]
    items = [_scalar(item) for item in value]
    if not items:
        return [f"{key}: []{eol}"]
    if flow:
        return [f"{key}: [{', '.join(items)}]{eol}"]
    return [f"{key}:{eol}", *[f"{INDENT}- {item}{eol}" for item in items]]


def _field_end(lines: list[str], start: int, close: int) -> int:
    """Return the index after the field starting at ``start`` and its continuation lines."""
    end = start + 1
    pending = end
    while pending < close:
        line = lines[pending]
        if not _bare(line).strip():
            pending += 1
            continue
        if not _is_continuation(line):
            break
        pending += 1
        end = pending
    return end


def set_field(text: str, key: str, value: str | list[str], *, flow: bool = False) -> str:
    """Replace or insert one top-level frontmatter field.

    A replaced field loses its own inline comment; every other line, comment,
    blank line, line ending and the whole body stay byte-identical. A missing
    field is inserted just before the closing ``---``.

    Args:
        text: Full file content.
        key: Top-level field name, such as ``status`` or ``tags``.
        value: A scalar string (``""`` writes ``key:``) or a list of strings.
        flow: Render a non-empty list as ``[a, b]`` instead of a block list.

    Returns:
        The updated file content.

    Raises:
        ValueError: When ``text`` has no closed frontmatter block, or a scalar
            contains a newline.
    """
    lines = _LINE_RE.findall(text)
    if not lines or not _is_marker(lines[0]):
        raise ValueError(NO_FRONTMATTER)
    close = next((i for i in range(1, len(lines)) if _is_marker(lines[i])), None)
    if close is None:
        raise ValueError(NO_FRONTMATTER)
    eol = "\r\n" if lines[0].endswith("\r\n") else "\n"
    new_lines = _render(key, value, flow, eol)

    key_re = re.compile(rf"^{re.escape(key)}:(?:[ \t]|$)")
    start = next((i for i in range(1, close) if key_re.match(_bare(lines[i]))), None)
    if start is None:
        lines[close:close] = new_lines
    else:
        lines[start:_field_end(lines, start, close)] = new_lines
    return "".join(lines)
