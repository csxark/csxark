"""Tests for SVG asset XML validity, GitHub compatibility, and data rendering accuracy."""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate as gen

ASSETS = ROOT / "assets"


def _assert_valid_github_svg(path: Path) -> ET.Element:
    raw = path.read_text(encoding="utf-8")
    assert "<script" not in raw.lower(), f"Disallowed <script> in {path}"
    assert "javascript:" not in raw.lower(), f"Disallowed javascript: URI in {path}"
    assert "<foreignobject" not in raw.lower(), f"Disallowed <foreignObject> in {path}"
    root = ET.fromstring(raw)
    assert root.tag.endswith("svg")
    assert root.attrib.get("viewBox"), f"Missing viewBox in {path}"
    assert root.attrib.get("width") and root.attrib.get("height"), f"Missing dimensions in {path}"
    assert root.attrib.get("role") == "img", f"Missing role='img' in {path}"
    assert root.attrib.get("aria-label"), f"Missing aria-label in {path}"
    return root


def test_all_generated_svgs_are_valid_and_compatible() -> None:
    expected = [
        ASSETS / "hero.svg",
        ASSETS / "elements.svg",
        ASSETS / "ecosystem.svg",
        ASSETS / "experience.svg",
        ASSETS / "achievements.svg",
        ASSETS / "transmission.svg",
        ASSETS / "contact" / "pill-github.svg",
        ASSETS / "contact" / "pill-portfolio.svg",
        ASSETS / "contact" / "pill-linkedin.svg",
        ASSETS / "contact" / "pill-email.svg",
        *[ASSETS / "brightest-stars" / f"star-{i}.svg" for i in range(1, 7)],
        *[ASSETS / "missions" / f"mission-{m['slug']}.svg" for m in gen.MISSIONS],
    ]
    assert len(gen.MISSIONS) == 2
    for removed in ("cryptoviz", "vedicwell", "wealth-vault", "algoviz", "ragpilot"):
        assert not (ASSETS / "missions" / f"mission-{removed}.svg").exists()
    assert not (ASSETS / "missions" / "btn-repo.svg").exists()
    assert not (ASSETS / "missions" / "btn-demo.svg").exists()
    for svg_path in expected:
        assert svg_path.exists(), f"Missing generated SVG: {svg_path}"
        _assert_valid_github_svg(svg_path)


def test_hero_distinguishes_unavailable_from_zero(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(gen, "ASSETS_DIR", tmp_path)
    sample = {
        "user": "csxark",
        "repos": 0,
        "stars": 0,
        "followers": 5,
        "contribs": None,
        "streak": None,
        "data_source": "rest",
        "top": [{"name": "TestRepo", "stars": 0, "forks": 0, "lang": "Python", "desc": ""}],
        "langs": [["Python", 100.0, "#3572A5"]],
        "lang_basis": "repos",
        "repo_index": {},
    }
    gen.generate_hero(sample)
    hero_txt = (tmp_path / "hero.svg").read_text(encoding="utf-8")
    assert "ARK TANDON" in hero_txt
    assert 'fill="#000000"' in hero_txt
    assert "@keyframes orb0" in hero_txt
    assert "@keyframes shoot" in hero_txt
    assert ">0<" in hero_txt
    assert ">—<" in hero_txt
    assert "—d" not in hero_txt


def test_elements_distinguishes_code_bytes_vs_repo_counts(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(gen, "ASSETS_DIR", tmp_path)
    base = {
        "langs": [["TypeScript", 60.0, "#3178c6"], ["Python", 40.0, "#3572A5"]],
    }
    gen.generate_elements(dict(base, lang_basis="code"))
    code_svg = (tmp_path / "elements.svg").read_text(encoding="utf-8")
    assert "CODE BYTES" in code_svg

    gen.generate_elements(dict(base, lang_basis="repos"))
    repo_svg = (tmp_path / "elements.svg").read_text(encoding="utf-8")
    assert "REPO COUNT ESTIMATE" in repo_svg
