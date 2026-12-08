"""Tests for spine_cli.frontmatter.set_field."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from spine_cli.frontmatter import set_field  # noqa: E402
from spine_cli.memory import read_frontmatter, read_frontmatter_list  # noqa: E402

DOC = """---
task_id: xx-000  # keep the comment rule
title: Old title
# a comment between fields
status: PLANNING
tags:
  - area/workflow
  - type/feature
depends_on: []
epic:
---

# Body

---
status: not frontmatter
tags:
  - body list
"""


def _lines(text: str) -> list[str]:
    return text.split("\n")


def test_set_field_replaces_scalar_and_keeps_every_other_line() -> None:
    result = set_field(DOC, "status", "IN_PROGRESS")
    expected = DOC.replace("status: PLANNING\n", "status: IN_PROGRESS\n", 1)
    assert result == expected


def test_set_field_replaces_block_list_with_block_list() -> None:
    result = set_field(DOC, "tags", ["area/memory", "type/docs", "stack/python"])
    assert read_frontmatter_list(result, "tags") == ["area/memory", "type/docs", "stack/python"]
    assert "  - area/workflow" not in result.split("# Body")[0]
    assert result.split("# Body", 1)[1] == DOC.split("# Body", 1)[1]


def test_set_field_renders_empty_list_as_brackets() -> None:
    result = set_field(DOC, "tags", [])
    assert "\ntags: []\n" in result
    assert "  - area/workflow" not in result.split("# Body")[0]
    assert read_frontmatter_list(result, "tags") == []


def test_set_field_replaces_empty_flow_list_with_items() -> None:
    result = set_field(DOC, "depends_on", ["fj-001", "007"])
    assert read_frontmatter_list(result, "depends_on") == ["fj-001", "007"]


def test_set_field_can_render_a_flow_list() -> None:
    result = set_field(DOC, "depends_on", ["fj-001", "007"], flow=True)
    assert "\ndepends_on: [fj-001, 007]\n" in result
    assert read_frontmatter_list(result, "depends_on") == ["fj-001", "007"]


def test_set_field_fills_an_empty_scalar() -> None:
    result = set_field(DOC, "epic", "fj-E01")
    assert "\nepic: fj-E01\n" in result
    assert read_frontmatter(result)["epic"] == "fj-E01"


def test_set_field_drops_inline_comment_of_the_replaced_line_only() -> None:
    result = set_field(DOC, "task_id", "fj-002")
    assert "task_id: fj-002\n" in result
    assert "keep the comment rule" not in result
    assert "# a comment between fields" in result


def test_set_field_inserts_missing_field_before_closing_marker() -> None:
    result = set_field(DOC, "roadmap_idea", "I39")
    head, body = result.split("# Body", 1)
    assert head.endswith("epic:\nroadmap_idea: I39\n---\n\n")
    assert body == DOC.split("# Body", 1)[1]


def test_set_field_never_touches_body_lines_that_look_like_fields() -> None:
    result = set_field(DOC, "status", "REVIEW")
    assert result.endswith("---\nstatus: not frontmatter\ntags:\n  - body list\n")
    assert read_frontmatter(result)["status"] == "REVIEW"


def test_set_field_quotes_values_yaml_would_misread() -> None:
    result = set_field(DOC, "title", "Fix: the parser # now")
    assert '\ntitle: "Fix: the parser # now"\n' in result
    assert read_frontmatter(result)["title"] == "Fix: the parser # now"


def test_set_field_preserves_crlf_line_endings() -> None:
    crlf = DOC.replace("\n", "\r\n")
    result = set_field(crlf, "status", "DONE")
    assert result == crlf.replace("status: PLANNING\r\n", "status: DONE\r\n", 1)
    inserted = set_field(crlf, "roadmap_idea", "I1")
    assert "epic:\r\nroadmap_idea: I1\r\n---\r\n" in inserted


def test_set_field_without_frontmatter_raises_value_error() -> None:
    with pytest.raises(ValueError, match="frontmatter"):
        set_field("# no frontmatter\nstatus: x\n", "status", "DONE")


def test_set_field_with_unclosed_frontmatter_raises_value_error() -> None:
    with pytest.raises(ValueError, match="frontmatter"):
        set_field("---\nstatus: x\n", "status", "DONE")


def test_set_field_rejects_multiline_scalar() -> None:
    with pytest.raises(ValueError, match="newline"):
        set_field(DOC, "title", "two\nlines")


def test_set_field_is_idempotent() -> None:
    once = set_field(DOC, "status", "IN_PROGRESS")
    assert set_field(once, "status", "IN_PROGRESS") == once
