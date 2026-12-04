"""Model tier per command: frontmatter, skill rendering, template, merge, docs."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path("scripts")))
from spine_cli.workflow_skills import render_skill_markdown  # noqa: E402

EXPECTED_TIERS: dict[str, str] = {
    "spine-plan": "deep",
    "spine-roadmap": "deep",
    "spine-bootstrap": "deep",
    "spine-epic": "deep",
    "spine-execute": "standard",
    "spine-harvest": "standard",
    "spine-commit": "standard",
    "spine-promote": "standard",
    "spine-update": "standard",
}
TIER_AGENTS = ("spine-deep", "spine-standard")


def _frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---", 3)
    fields: dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def _merge(template: Path, project: Path) -> None:
    subprocess.run(
        [sys.executable, "scripts/merge-opencode.py", str(template), str(project)],
        check=True,
        capture_output=True,
    )


def test_every_command_declares_the_expected_model_tier() -> None:
    names = {p.stem for p in Path("commands").glob("*.md")}
    assert names == set(EXPECTED_TIERS)
    for name, tier in EXPECTED_TIERS.items():
        assert _frontmatter(Path("commands") / f"{name}.md")["model-tier"] == tier


def test_every_command_runs_on_the_agent_of_its_tier() -> None:
    for name, tier in EXPECTED_TIERS.items():
        fields = _frontmatter(Path("commands") / f"{name}.md")
        assert fields["agent"] == f"spine-{tier}"
        assert fields["subagent"] == "false"


def test_skill_markdown_maps_deep_to_opus_and_standard_to_sonnet() -> None:
    assert "\nmodel: opus\n" in render_skill_markdown("x", "d", "deep")
    assert "\nmodel: sonnet\n" in render_skill_markdown("x", "d", "standard")


def test_skill_markdown_omits_model_without_tier() -> None:
    assert "model:" not in render_skill_markdown("x", "d")


def test_opencode_template_registers_spine_tier_agents() -> None:
    cfg = json.loads(Path("templates/opencode.json").read_text(encoding="utf-8"))
    for name in TIER_AGENTS:
        agent = cfg["agent"][name]
        assert agent["mode"] == "subagent"
        assert agent["description"]
        assert "model" not in agent


def test_merge_adds_missing_tier_agents(tmp_path: Path) -> None:
    project = tmp_path / "opencode.json"
    project.write_text(json.dumps({"agent": {"mine": {"mode": "primary"}}}))
    _merge(Path("templates/opencode.json"), project)
    agents = json.loads(project.read_text())["agent"]
    assert "mine" in agents
    for name in TIER_AGENTS:
        assert name in agents


def test_merge_keeps_consumer_tier_agent_model(tmp_path: Path) -> None:
    project = tmp_path / "opencode.json"
    custom = {"mode": "subagent", "model": "provider/big-model"}
    project.write_text(json.dumps({"agent": {"spine-deep": custom}}))
    _merge(Path("templates/opencode.json"), project)
    assert json.loads(project.read_text())["agent"]["spine-deep"] == custom


def test_merge_is_idempotent(tmp_path: Path) -> None:
    project = tmp_path / "opencode.json"
    project.write_text(json.dumps({"instructions": []}))
    _merge(Path("templates/opencode.json"), project)
    first = project.read_text()
    _merge(Path("templates/opencode.json"), project)
    assert project.read_text() == first


@pytest.mark.parametrize("doc", ["README.md", "AGENTS.md"])
def test_docs_describe_model_tiers_per_ide(doc: str) -> None:
    text = Path(doc).read_text(encoding="utf-8")
    for term in ("model-tier", "spine-deep", "spine-standard"):
        assert term in text
