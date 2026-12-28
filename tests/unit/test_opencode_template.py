"""OpenCode consumer template contract tests."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

LOCAL_RULES = [
    ".spine/rules/01-core-protocol.md",
    ".spine/rules/02-memory-bank.md",
    ".spine/rules/03-code-quality.md",
]


def _load_template() -> dict:
    return json.loads(Path("templates/opencode.json").read_text(encoding="utf-8"))


def test_opencode_template_has_model_and_default_agent() -> None:
    cfg = _load_template()
    assert cfg["$schema"] == "https://opencode.ai/config.json"
    assert cfg["default_agent"] == "ask"
    assert cfg["permission"]
    assert cfg["permission"]["bash"] == "allow"
    assert cfg["permission"]["websearch"] == "allow"
    assert cfg["permission"]["webfetch"] == "allow"


def test_opencode_template_registers_ask_agent() -> None:
    cfg = _load_template()
    ask = cfg["agent"]["ask"]
    assert ask["mode"] == "primary"
    assert "model" not in ask
    assert ask["temperature"] == 0.3
    assert ask["description"]
    assert ask["prompt"] == "{file:.spine/agents/ask.md}"
    assert ask["permission"]["edit"] == "deny"
    assert ask["permission"]["bash"] == "allow"


def test_opencode_template_has_spine_instructions_and_compaction() -> None:
    cfg = _load_template()
    assert len(cfg["instructions"]) == 3
    assert "02-memory-bank.md" in cfg["instructions"][1]
    assert cfg["compaction"]["auto"] is True
    assert cfg["compaction"]["prune"] is False
    assert cfg["compaction"]["tail_turns"] == 4


def _merge_module() -> ModuleType:
    """Load ``scripts/merge-opencode.py`` (hyphenated name, not importable)."""
    spec = importlib.util.spec_from_file_location("merge_opencode", Path("scripts/merge-opencode.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _merge(tmp_path: Path, instructions: list[str]) -> list[str]:
    project = tmp_path / "opencode.json"
    project.write_text(json.dumps({"instructions": instructions}), encoding="utf-8")
    _merge_module().merge_opencode(Path("templates/opencode.json"), project)
    return json.loads(project.read_text(encoding="utf-8"))["instructions"]


def _spine_urls(ref: str) -> list[str]:
    return [
        f"https://raw.githubusercontent.com/fjuste/spine/{ref}/rules/{name}"
        for name in ("01-core-protocol.md", "02-memory-bank.md", "03-code-quality.md")
    ]


def test_opencode_template_reads_rules_from_local_spine() -> None:
    assert _load_template()["instructions"] == LOCAL_RULES


@pytest.mark.parametrize("ref", ["refs/heads/master", "refs/tags/v1.0.0"])
def test_merge_replaces_spine_rule_urls_with_local_paths(tmp_path: Path, ref: str) -> None:
    merged = _merge(tmp_path, ["CONTRIBUTING.md", *_spine_urls(ref)])
    assert merged == ["CONTRIBUTING.md", *LOCAL_RULES]


def test_merge_keeps_foreign_instructions(tmp_path: Path) -> None:
    foreign = ["docs/guide.md", "https://raw.githubusercontent.com/acme/rules/main/style.md"]
    assert _merge(tmp_path, foreign) == [*foreign, *LOCAL_RULES]


def test_merge_is_idempotent(tmp_path: Path) -> None:
    first = _merge(tmp_path, _spine_urls("refs/heads/master"))
    project = tmp_path / "opencode.json"
    _merge_module().merge_opencode(Path("templates/opencode.json"), project)
    assert json.loads(project.read_text(encoding="utf-8"))["instructions"] == first == LOCAL_RULES


@pytest.mark.parametrize("path", ["README.md", "AGENTS.md"])
def test_docs_describe_local_rule_instructions(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8")
    assert "raw.githubusercontent.com/fjuste/spine" not in text
    assert "refs/tags/v" not in text
    assert ".spine/rules/" in text


def test_merge_drops_opsscale_rule_urls(tmp_path: Path) -> None:
    base = "https://raw.githubusercontent.com/OpsScaleAI/spine/refs/heads/master/rules/"
    names = (
        "01-core-protocol.md",
        "02-memory-bank.md",
        "03-code-quality.md",
        "03-handoff-protocol.md",
        "04-code-quality.md",
        "05-testing.md",
        "06-gitflow.md",
    )
    merged = _merge(tmp_path, ["CONTRIBUTING.md", *(base + name for name in names)])
    assert merged == ["CONTRIBUTING.md", *LOCAL_RULES]
