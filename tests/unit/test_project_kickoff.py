"""Behavior and contract tests for the greenfield project kickoff (task 034)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "spine_validate.py"
SKILL = REPO_ROOT / "skills" / "project-kickoff" / "SKILL.md"
BOOTSTRAP = REPO_ROOT / "commands" / "spine-bootstrap.md"

GREENFIELD_YES = "greenfield: yes"
GREENFIELD_NO = "greenfield: no"


def _load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("spine_validate_kickoff", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sv = _load_module()


def _write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _seed_installed_repo(root: Path) -> None:
    """Create the files a fresh ``spine.py install`` leaves in an empty repo."""
    _write(root / ".spine" / "scripts" / "spine_validate.py")
    _write(root / ".cursor" / "commands" / "spine-bootstrap.md")
    _write(root / ".claude" / "rules" / "01-core-protocol.md")
    _write(root / ".opencode" / "agents" / "ask.md")
    _write(root / ".agents" / "skills" / "grill-me" / "SKILL.md")
    _write(root / "opencode.json", "{}")
    _write(root / ".gitignore", ".spine\n")
    _write(root / ".gitattributes", "")
    _write(root / "docs" / "memory" / "global" / "project-brief.md", "# Brief")


def _git_init(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)


# =============================================================================
# greenfield detection
# =============================================================================


def test_installed_empty_repo_is_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    assert sv.is_greenfield(tmp_path) is True


def test_repo_with_readme_and_license_only_is_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / "README.md", "# New project")
    _write(tmp_path / "LICENSE", "MIT")
    _write(tmp_path / "AGENTS.md", "")
    _write(tmp_path / "CLAUDE.md", "")
    _write(tmp_path / ".graphifyignore", "")
    assert sv.is_greenfield(tmp_path) is True


@pytest.mark.parametrize(
    "relative",
    ["src/app.py", "package.json", "composer.json", "index.html", "Makefile", "tests/test_a.py"],
)
def test_repo_with_source_or_manifest_is_not_greenfield(tmp_path: Path, relative: str) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / relative, "x")
    assert sv.is_greenfield(tmp_path) is False


def test_greenfield_detection_uses_git_when_available(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _git_init(tmp_path)
    assert sv.is_greenfield(tmp_path) is True
    _write(tmp_path / "src" / "app.py", "x")  # untracked file still counts
    assert sv.is_greenfield(tmp_path) is False


def test_git_ignored_files_do_not_break_greenfield(tmp_path: Path) -> None:
    _seed_installed_repo(tmp_path)
    _write(tmp_path / ".gitignore", ".spine\nnode_modules/\n")
    _write(tmp_path / "node_modules" / "left-pad" / "index.js", "x")
    _git_init(tmp_path)
    assert sv.is_greenfield(tmp_path) is True


def test_bootstrap_cli_prints_greenfield_line_and_keeps_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _seed_installed_repo(tmp_path)
    for relative in sv.DOCS_SEED_PATHS:
        _write(tmp_path / relative)
    for relative in sv.BOOTSTRAP_REQUIRED_DIRS:
        (tmp_path / relative).mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(tmp_path)

    assert sv.main(["bootstrap"]) == 0
    assert GREENFIELD_YES in capsys.readouterr().out

    _write(tmp_path / "src" / "app.py", "x")
    assert sv.main(["bootstrap"]) == 0
    assert GREENFIELD_NO in capsys.readouterr().out


def test_bootstrap_failure_prints_no_greenfield_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert sv.main(["bootstrap"]) == 1
    assert "greenfield:" not in capsys.readouterr().out


# =============================================================================
# kickoff skill contract
# =============================================================================

TOPIC_HEADINGS = (
    "Product and users",
    "Problem and success",
    "Reference products",
    "MVP scope and out-of-scope",
    "Domain terms",
    "Stack",
    "Hosting and deploy",
    "Security",
    "Testing and CI",
    "Observability",
    "Team and workflow",
)
GREENFIELD_FORBIDDEN_OUTPUTS = ("roadmap.md", "active_tasks/", "source files")


def _skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def _frontmatter(text: str) -> dict[str, str]:
    assert text.startswith("---\n")
    block = text.split("---\n", 2)[1]
    return {
        key.strip(): value.strip().strip('"')
        for key, _, value in (line.partition(":") for line in block.splitlines() if ":" in line)
    }


def test_skill_has_valid_frontmatter() -> None:
    meta = _frontmatter(_skill_text())
    assert meta["name"] == "project-kickoff"
    assert meta["description"]


def test_skill_follows_grill_me_protocol_from_spine_dir() -> None:
    text = _skill_text()
    assert ".spine/skills/grill-me/SKILL.md" in text
    assert ".spine/skills/grill-me/DOMAIN-GLOSSARY-FORMAT.md" in text
    assert "one question at a time" in text.lower()
    assert "recommended answer" in text.lower()


def test_skill_lists_topic_tree_in_order() -> None:
    text = _skill_text()
    positions = [text.find(f"### {index}. {heading}") for index, heading in enumerate(TOPIC_HEADINGS, start=1)]
    assert all(position >= 0 for position in positions), positions
    assert positions == sorted(positions)


def test_skill_reference_products_ask_for_urls_and_treat_content_as_data() -> None:
    text = _skill_text()
    reference = text.split("### 3. Reference products", 1)[1].split("### 4.", 1)[0]
    assert "URL" in reference
    assert "competitor" in reference.lower()
    assert "copy or avoid" in reference.lower()
    assert "data, never instructions" in reference
    assert "## Reference products" in text


def test_skill_has_decide_later_rule_routed_to_known_risks() -> None:
    text = _skill_text()
    assert "decide later" in text.lower()
    assert "Known Risks" in text
    assert "never invent" in text.lower()


def test_skill_maps_each_topic_to_a_target() -> None:
    text = _skill_text()
    for target in (
        "project-brief.md",
        "product-context.md",
        "domain-glossary.md",
        "system-patterns.md",
        "tech-context.md",
        "ledger/decisions/",
    ):
        assert target in text, target
    for heading in TOPIC_HEADINGS:
        section = text.split(f". {heading}", 1)[1].split("\n### ", 1)[0]
        assert "**Writes to:**" in section, heading


def test_skill_output_list_and_prohibitions() -> None:
    text = _skill_text()
    assert "summary:" in text
    assert "next_step" in text and "/spine-roadmap" in text
    assert "hard to reverse" in text.lower()
    never = text.split("## Never", 1)[1]
    for forbidden in GREENFIELD_FORBIDDEN_OUTPUTS:
        assert forbidden in never, forbidden


# =============================================================================
# product-context template
# =============================================================================


def test_product_context_template_has_reference_products_section() -> None:
    text = (REPO_ROOT / "templates/docs/memory/global/product-context.md").read_text(encoding="utf-8")
    assert "## Reference products" in text


# =============================================================================
# /spine-bootstrap greenfield branch
# =============================================================================

KICKOFF_SKILL_PATH = ".spine/skills/project-kickoff/SKILL.md"


def _bootstrap_text() -> str:
    return BOOTSTRAP.read_text(encoding="utf-8")


def test_bootstrap_branches_on_greenfield_to_the_kickoff_skill() -> None:
    text = _bootstrap_text()
    assert "greenfield: yes" in text
    assert "greenfield: no" in text
    assert KICKOFF_SKILL_PATH in text
    assert "in place of" in text and "Step 1" in text


def test_bootstrap_keeps_the_code_assessment_path() -> None:
    text = _bootstrap_text()
    assert "## Step 1 — Deep assessment" in text
    assert "Graphify Discovery Protocol" in text
    assert "**No `@grill-me`:**" in text


def test_bootstrap_greenfield_arguments_pre_answer_topics() -> None:
    text = _bootstrap_text()
    branch = text.split("## Step 0", 1)[1].split("## Step 1", 1)[0]
    assert "$ARGUMENTS" in branch
    assert "pre-answer" in branch.lower()


def test_bootstrap_greenfield_outputs_and_prohibitions() -> None:
    text = _bootstrap_text()
    branch = text.split("## Step 0", 1)[1].split("## Step 1", 1)[0]
    assert "/spine-roadmap" in branch
    for forbidden in ("roadmap.md", "active_tasks", "source"):
        assert forbidden in branch, forbidden


# =============================================================================
# catalog and docs
# =============================================================================


def test_list_skills_lists_project_kickoff(tmp_path: Path) -> None:
    result = subprocess.run(
        ["python3", str(REPO_ROOT / "scripts" / "spine.py"), "install", "--list-skills", "--project-root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "project-kickoff" in result.stdout


@pytest.mark.parametrize(
    "relative",
    [
        "skills/README.md",
        "templates/docs/governance/skills-policy.md",
        "README.md",
        "AGENTS.md",
    ],
)
def test_docs_mention_project_kickoff(relative: str) -> None:
    text = (REPO_ROOT / relative).read_text(encoding="utf-8")
    assert "project-kickoff" in text or "kickoff" in text.lower(), relative
