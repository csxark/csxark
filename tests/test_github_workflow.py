"""Tests for GitHub Actions workflow configuration."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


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
