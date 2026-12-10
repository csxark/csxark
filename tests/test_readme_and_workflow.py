"""Tests for README links, GitHub compatibility, and GitHub Actions workflow configuration."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_readme_links_local_assets_and_has_required_sections() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # All required sections
    for heading in (
        "Brightest Stars",
        "Technology Constellation",
        "Selected Missions",
        "Technical Ecosystem",
        "Experience & Achievements",
        "Transmission Terminal",
    ):
        assert heading in readme, f"Missing README section: {heading}"

    # No third-party dynamic stat image services
    for forbidden in ("komarev.com", "github-readme-streak-stats", "github-readme-activity-graph", "capsule-render"):
        assert forbidden not in readme, f"Third-party stats service should not be embedded: {forbidden}"

    # Required identity/contact hyperlinks
    for link in (
        "https://github.com/csxark",
        "https://csxark.xyz/",
        "https://linkedin.com/in/csxark",
        "mailto:arktandoncs@gmail.com",
        "https://github.com/csxark/DevBlocks",
        "https://github.com/csxark/CyberDetectionAI",
    ):
        assert link in readme, f"Missing required hyperlink: {link}"

    # Verify only DevBlocks and Cyber Detection AI appear in Selected Missions
    assert "mission-devblocks.svg" in readme
    assert "mission-cyber-detection-ai.svg" in readme
    for removed in ("mission-cryptoviz", "mission-vedicwell", "mission-wealth-vault", "mission-algoviz", "mission-ragpilot"):
        assert removed not in readme
    assert "btn-repo.svg" not in readme and "btn-demo.svg" not in readme
    assert "assets/experience.svg" in readme and "assets/achievements.svg" in readme

    # Every referenced local asset file must exist on disk
    asset_refs = re.findall(r'src="(assets/[^"?]+)(?:\?v=[^"]+)?"', readme)
    assert len(asset_refs) >= 13
    for rel in asset_refs:
        assert (ROOT / rel).exists(), f"Broken local asset path in README.md: {rel}"


def test_github_actions_workflow_is_valid_and_hardened() -> None:
    wf_path = ROOT / ".github" / "workflows" / "update-profile.yml"
    assert wf_path.exists()
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    # PyYAML parses `on:` as boolean True if unquoted
    triggers = wf.get("on") if "on" in wf else wf.get(True)
    assert isinstance(triggers, dict)
    assert "schedule" in triggers and "workflow_dispatch" in triggers and "push" in triggers
    assert wf["permissions"]["contents"] == "write"
    assert "concurrency" in wf

    steps = wf["jobs"]["build"]["steps"]
    commands = "\n".join(s.get("run", "") for s in steps)
    assert "scripts/generate.py --strict" in commands
    assert "pytest tests" in commands
    assert "git diff --cached --quiet" in commands
