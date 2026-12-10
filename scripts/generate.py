#!/usr/bin/env python3
"""Cosmic Orbit profile asset generator.

Generates the complete family of SVG illustrations and telemetry visualizations
for Ark Tandon's GitHub profile README from live GitHub API data (or offline fixtures),
and synchronizes dynamic sections and cache-busting hashes in README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from github_client import DEFAULT_USER, atomic_write_text, load_profile_data
from svg_theme import (
    LANG_COLORS,
    PALETTE,
    PLANET_PALETTE,
    ensure_contrast,
    esc,
    glass_panel,
    mix_hex,
    sparkle,
    svg_footer,
    svg_header,
    truncate,
)

ROOT = SCRIPT_DIR.parent
ASSETS_DIR = ROOT / "assets"
STARS_DIR = ASSETS_DIR / "brightest-stars"
MISSIONS_DIR = ASSETS_DIR / "missions"
CONTACT_DIR = ASSETS_DIR / "contact"
CACHE_FILE = ASSETS_DIR / "data.json"

MAX_STARS = 6

# Verified flagship missions based on actual repositories and READMEs under github.com/csxark.
MISSIONS: list[dict[str, Any]] = [
    {
        "slug": "devblocks",
        "repo": "DevBlocks",
        "title": "DevBlocks",
        "accent": "violet",
        "what": "Open-source ecosystem for React profile blocks, deterministic SVGs, and CLI.",
        "problem": "Replaces fragile third-party stat cards with schema-validated local SVG builds.",
        "stack": ["TypeScript 5.8", "React", "Satori SVG", "Web Workers", "CLI"],
        "live_url": "",
    },
    {
        "slug": "cyber-detection-ai",
        "repo": "CyberDetectionAI",
        "title": "Cyber Detection AI",
        "accent": "cyan",
        "what": "SentinelAI: safety-first agentic AI platform for defensive security investigations.",
        "problem": "Enforces strict policy boundaries for log correlation, triage, and remediation.",
        "stack": ["Python 3.12", "FastAPI", "React 19", "TypeScript", "Mistral AI"],
        "live_url": "",
    },
]

ECOSYSTEM_GROUPS: list[dict[str, Any]] = [
    {
        "title": "FRONTEND",
        "accent": "cyan",
        "items": [
            ("Rc", "React"),
            ("Nx", "Next.js"),
            ("Ts", "TypeScript"),
            ("Tw", "Tailwind CSS"),
            ("Fm", "Framer Motion"),
            ("Rn", "React Native"),
        ],
    },
    {
        "title": "BACKEND",
        "accent": "violet",
        "items": [
            ("Fa", "FastAPI"),
            ("Nd", "Node.js"),
            ("Ex", "Express.js"),
            ("Dj", "Django"),
            ("Py", "Python 3.12"),
            ("Ss", "REST & SSE"),
        ],
    },
    {
        "title": "AI & MACHINE LEARNING",
        "accent": "gold",
        "items": [
            ("Xg", "XGBoost"),
            ("Pt", "PyTorch"),
            ("Lc", "LangChain"),
            ("Lg", "LangGraph"),
            ("Rg", "RAG Pipelines"),
            ("Sh", "SHAP / Scikit"),
        ],
    },
    {
        "title": "DATABASES",
        "accent": "emerald",
        "items": [
            ("Pg", "PostgreSQL"),
            ("Nn", "Neon Postgres"),
            ("Pv", "pgvector"),
            ("Sb", "Supabase"),
            ("Dz", "Drizzle ORM"),
            ("Aw", "Appwrite"),
        ],
    },
    {
        "title": "INFRASTRUCTURE",
        "accent": "rose",
        "items": [
            ("Dk", "Docker"),
            ("Ga", "GitHub Actions"),
            ("Vc", "Vercel"),
            ("Nx", "Nginx"),
            ("Lx", "Linux"),
        ],
    },
    {
        "title": "DEVELOPMENT TOOLS",
        "accent": "cyan",
        "items": [
            ("Gt", "Git & GitHub"),
            ("Vt", "Vite"),
            ("Py", "Pytest"),
            ("Ww", "Web Workers"),
            ("Cl", "CLI Tooling"),
        ],
    },
]

CONTACT_PILLS: list[tuple[str, str, str]] = [
    ("github", "GitHub", "violet"),
    ("portfolio", "csxark.xyz", "cyan"),
    ("linkedin", "LinkedIn", "gold"),
    ("email", "Email", "rose"),
]

EXPERIENCE_ITEMS: list[tuple[str, str, str, str, str]] = [
    (
        "Maximus Atlas",
        "Frontend Developer Intern",
        "May 2026 – Jul 2026",
        "Remote front-end engineering internship; completion certified by Maximus Atlas.",
        "cyan",
    ),
    (
        "Elite Coders Summer of Code (ECSoC) 2026",
        "Project Admin & Campus Lead",
        "2026",
        "Maintained CryptoViz (Next.js + Web Workers); built GitHub Actions triage & onboarding.",
        "violet",
    ),
    (
        "Elite Coders Winter of Code (ECWoC'26)",
        "Project Admin",
        "Jan 2026 – Mar 2026",
        "Reviewed 300+ PRs, mentored 50+ contributors, and introduced feedback templates.",
        "gold",
    ),
    (
        "LearnIT",
        "Senior Coordinator, Web Developer",
        "May 2025 – Apr 2026",
        "Coordinated technical initiatives and web engineering activities.",
        "emerald",
    ),
    (
        "GirlScript Summer of Code (GSSoC'25)",
        "Open Source Contributor",
        "Jul 2025 – Oct 2025",
        "Contributed features and bug fixes across open-source repositories.",
        "rose",
    ),
]

ACHIEVEMENT_ITEMS: list[tuple[str, str, str]] = [
    ("Top 5 Project Admin", "Elite Coders Summer of Code (ECSoC'26)", "cyan"),
    ("Top 6 Project Admin", "Elite Coders Winter of Code (ECWoC'26)", "violet"),
    ("Active Open-Source Contributor", "GSSoC'25 and ECWoC'26 programs", "emerald"),
    ("Mentored 50+ Contributors", "Git workflows, code standards & collaboration", "gold"),
    ("Reviewed 500+ PRs", "Across multiple open-source projects", "rose"),
    ("Organized 8+ Technical Events", "Engaging 200+ student participants", "cyan"),
]


def _fmt_metric(value: int | None, suffix: str = "") -> str:
    if value is None:
        return "—"
    return f"{value:,}{suffix}"


def generate_hero(data: dict[str, Any]) -> None:
    """Render Section 1: Hero — Enter My Universe (assets/hero.svg)."""
    W, H = 920, 520
    c = PALETTE
    parts = svg_header(
        W,
        H,
        "Ark Tandon — Cosmic Orbit developer universe hero with tilted solar system and live GitHub telemetry.",
        seed=7,
        star_count=135,
        shooting_stars=4,
    )

    # Left-side Observatory Identity Block
    parts.append(glass_panel(40, 34, 246, 26, rx=13, stroke=c["cyan"], fill_opacity=0.65, stroke_opacity=0.45))
    parts.append(f'<circle cx="56" cy="47" r="4" fill="{c["cyan"]}" class="tw"/>')
    parts.append(
        f'<text x="68" y="51" class="mono" font-size="11" letter-spacing="1.2" fill="{c["cyan"]}">'
        "COSMIC ORBIT // @CSXARK</text>"
    )

    parts.append(
        f'<text x="40" y="120" class="serif" font-size="52" font-weight="700" letter-spacing="1.5" '
        f'fill="{c["ink"]}">ARK TANDON</text>'
    )
    parts.append(
        f'<rect x="42" y="134" width="124" height="3" rx="1.5" fill="{c["cyan"]}" opacity="0.85"/>'
        f'<rect x="172" y="134" width="44" height="3" rx="1.5" fill="{c["violet"]}" opacity="0.75"/>'
    )
    parts.append(
        f'<text x="40" y="168" class="sans" font-size="17" font-weight="600" fill="{c["cyan"]}">'
        "Software Engineer · Full-Stack · AI &amp; GenAI</text>"
    )

    bio_lines = [
        "Building full-stack web platforms, LLM &amp; RAG",
        "pipelines, agentic systems, and interactive",
        "cryptography and open-source developer tools.",
    ]
    for idx, line in enumerate(bio_lines):
        parts.append(
            f'<text x="40" y="{204 + idx * 22}" class="sans" font-size="14" fill="{c["mute"]}">{line}</text>'
        )

    parts.append(
        f'<text x="40" y="286" class="mono" font-size="12" fill="{c["ink"]}" opacity="0.9">'
        f'github.com/csxark  <tspan fill="{c["mute"]}">·</tspan>  '
        f'csxark.xyz  <tspan fill="{c["mute"]}">·</tspan>  Jaipur, IN</text>'
    )

    focus_chips = [
        ("Full-Stack &amp; APIs", c["cyan"], 40, 124),
        ("LLMs · RAG · Agents", c["violet"], 172, 134),
        ("Crypto &amp; OSS", c["gold"], 314, 106),
    ]
    for label, col, fx, fw in focus_chips:
        parts.append(
            f'<rect x="{fx}" y="310" width="{fw}" height="26" rx="13" fill="{c["bg2"]}" '
            f'fill-opacity="0.8" stroke="{col}" stroke-opacity="0.5"/>'
            f'<text x="{fx + fw / 2:.1f}" y="327" text-anchor="middle" class="sans" '
            f'font-size="11.5" font-weight="600" fill="{col}">{label}</text>'
        )

    # Right-side 3D Perspective Rotating Solar System
    cx, cy = 648, 206
    tilt = math.radians(69)
    rot = math.radians(-16)
    persp = 740.0
    steps = 60

    def proj(radius: float, angle: float) -> tuple[float, float, float, float]:
        x_raw, y_raw = radius * math.cos(angle), radius * math.sin(angle)
        y1, z = y_raw * math.cos(tilt), y_raw * math.sin(tilt)
        scale = persp / (persp - z)
        x2 = x_raw * math.cos(rot) - y1 * math.sin(rot)
        y2 = x_raw * math.sin(rot) + y1 * math.cos(rot)
        return cx + x2 * scale, cy + y2 * scale, scale, z

    # 3D tilted ecliptic observatory ring & degree reticle
    outer_pts = [proj(196, 2 * math.pi * k / 120) for k in range(121)]
    outer_d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y, _, _ in outer_pts) + " Z"
    parts.append(f'<path d="{outer_d}" fill="none" stroke="{c["line"]}" stroke-width="1" stroke-dasharray="2 6" opacity="0.8"/>')
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x1, y1, _, _ = proj(190, rad)
        x2, y2, _, _ = proj(202, rad)
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{c["cyan"]}" stroke-opacity="0.45" stroke-width="1.1"/>'
        )

    top = data["top"][:MAX_STARS]
    max_stars = max((t["stars"] for t in top), default=1) or 1
    initial_phases = [0.42, 2.25, 5.45, 3.35, 1.38, 4.72]

    planet_defs: list[str] = []
    orbit_css: list[str] = []
    back_rings: list[str] = []
    front_rings: list[str] = []
    back_planets: list[str] = []
    front_planets: list[str] = []

    for idx, repo in enumerate(top):
        radius = 54 + idx * 25
        phase = initial_phases[idx % len(initial_phases)]
        col = PLANET_PALETTE[idx % len(PLANET_PALETTE)]
        pr = 5.5 + 8.5 * math.sqrt(repo["stars"] / max_stars)
        dur = 20.0 + idx * 7.5

        pts = [proj(radius, 2 * math.pi * k / 120) for k in range(121)]
        seg_path = lambda seg: "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y, _, _ in seg)
        # y_raw = R*sin(a); z >= 0 for a in [0, pi] (front), z < 0 for [pi, 2pi] (back)
        front_rings.append(
            f'<path d="{seg_path(pts[:61])}" fill="none" stroke="{col}" stroke-opacity="0.58" stroke-width="1.4"/>'
        )
        back_rings.append(
            f'<path d="{seg_path(pts[60:])}" fill="none" stroke="{col}" stroke-opacity="0.18" stroke-width="0.9"/>'
        )

        planet_defs.append(
            f'<radialGradient id="planet-g{idx}" cx=".32" cy=".26" r=".82">'
            f'<stop offset="0" stop-color="{mix_hex(col, "#FFFFFF", 0.65)}"/>'
            f'<stop offset=".48" stop-color="{col}"/>'
            f'<stop offset="1" stop-color="#050508"/></radialGradient>'
        )

        # Build 60-step 3D orbital rotation keyframes with Z-occlusion front/back visibility
        tr_frames: list[str] = []
        front_frames: list[str] = []
        back_frames: list[str] = []
        for step in range(steps + 1):
            px, py, pscale, pz = proj(radius, phase + 2 * math.pi * step / steps)
            pct = f"{step / steps * 100:.1f}%"
            depth = pz / (radius * math.sin(tilt))
            tr_frames.append(f"{pct}{{transform:translate({px:.1f}px,{py:.1f}px) scale({pscale:.3f})}}")
            if pz >= 0:
                front_frames.append(f"{pct}{{opacity:{0.88 + 0.12 * depth:.2f}}}")
                back_frames.append(f"{pct}{{opacity:0}}")
            else:
                front_frames.append(f"{pct}{{opacity:0}}")
                back_frames.append(f"{pct}{{opacity:{0.62 + 0.20 * depth:.2f}}}")

        orbit_css.append(
            f"@keyframes orb{idx}{{{''.join(tr_frames)}}}"
            f"@keyframes fvis{idx}{{{''.join(front_frames)}}}"
            f"@keyframes bvis{idx}{{{''.join(back_frames)}}}"
            f".pf{idx}{{animation:orb{idx} {dur:.1f}s linear infinite,fvis{idx} {dur:.1f}s step-end infinite}}"
            f".pb{idx}{{animation:orb{idx} {dur:.1f}s linear infinite,bvis{idx} {dur:.1f}s step-end infinite}}"
        )

        x0, y0, s0, z0 = proj(radius, phase)
        dep0 = z0 / (radius * math.sin(tilt))
        name_lbl = truncate(repo["name"], 16)
        full_lbl = f"{name_lbl} · {repo['stars']}★"

        ring_svg = ""
        if idx == 0:
            ring_svg = (
                f'<ellipse cx="0" cy="0" rx="{pr * 1.95:.1f}" ry="{pr * 0.56:.1f}" '
                f'transform="rotate(-18)" fill="none" stroke="{col}" stroke-opacity="0.72" stroke-width="1.2"/>'
            )

        body = (
            f'<circle r="{pr * 2.3:.1f}" fill="{col}" opacity="0.16"/>'
            f"{ring_svg}"
            f'<circle r="{pr:.1f}" fill="url(#planet-g{idx})" stroke="{col}" stroke-opacity="0.35" stroke-width="0.6"/>'
            f'<text x="{pr + 8:.1f}" y="4" class="sans" font-size="11" font-weight="600" '
            f'fill="{c["bg"]}" stroke="{c["bg"]}" stroke-width="4" stroke-linejoin="round">{esc(full_lbl)}</text>'
            f'<text x="{pr + 8:.1f}" y="4" class="sans" font-size="11" font-weight="600" '
            f'fill="{c["ink"]}">{esc(full_lbl)}</text>'
        )
        tf0 = f'transform="translate({x0:.1f} {y0:.1f}) scale({s0:.3f})"'
        f_op0 = f"{0.88 + 0.12 * dep0:.2f}" if z0 >= 0 else "0"
        b_op0 = "0" if z0 >= 0 else f"{0.62 + 0.20 * dep0:.2f}"
        front_planets.append(f'<g class="pl pf{idx}" {tf0} opacity="{f_op0}">{body}</g>')
        back_planets.append(f'<g class="pl pb{idx}" {tf0} opacity="{b_op0}">{body}</g>')

    parts.append("<defs>" + "".join(planet_defs) + "</defs>")
    parts.append(
        "<style>"
        + "".join(orbit_css)
        + "@media (prefers-reduced-motion:reduce){.pl{animation:none!important}}</style>"
    )
    parts.extend(back_rings)
    parts.extend(back_planets)
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="58" fill="url(#sun-core)" opacity="0.62" class="tw"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="22" fill="url(#sun-core)"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="11.5" fill="#FFF7DC" opacity="0.95"/>')
    parts.extend(front_rings)
    parts.extend(front_planets)

    parts.append(
        f'<text x="{cx}" y="380" text-anchor="middle" class="sans" font-size="11.5" fill="{c["mute"]}">'
        "Live 3D orbits &amp; planet scales reflect top-starred public repositories</text>"
    )

    # Bottom Glass Telemetry Dock
    dock_x, dock_y, dock_w, dock_h = 36, 412, 848, 82
    parts.append(glass_panel(dock_x, dock_y, dock_w, dock_h, rx=14, stroke=c["border"], fill_opacity=0.80))

    metrics = [
        (_fmt_metric(data.get("repos")), "PUBLIC REPOS"),
        (_fmt_metric(data.get("stars")), "STARS EARNED"),
        (_fmt_metric(data.get("contribs")), "YEAR CONTRIBUTIONS"),
        (_fmt_metric(data.get("streak"), "d"), "LONGEST STREAK"),
        (_fmt_metric(data.get("followers")), "FOLLOWERS"),
    ]
    cell_w = dock_w / len(metrics)
    for idx, (val, label) in enumerate(metrics):
        mx = dock_x + idx * cell_w + 24
        if idx > 0:
            div_x = dock_x + idx * cell_w
            parts.append(
                f'<line x1="{div_x:.1f}" y1="{dock_y + 16}" x2="{div_x:.1f}" y2="{dock_y + dock_h - 16}" '
                f'stroke="{c["line"]}" stroke-width="1"/>'
            )
        parts.append(
            f'<text x="{mx:.1f}" y="{dock_y + 42}" class="serif" font-size="28" font-weight="700" '
            f'fill="{c["gold"]}">{esc(val)}</text>'
            f'<text x="{mx:.1f}" y="{dock_y + 62}" class="mono" font-size="10.5" letter-spacing="0.8" '
            f'fill="{c["mute"]}">{esc(label)}</text>'
        )

    source_tag = "LIVE GRAPHQL" if data.get("data_source") == "graphql" else str(data.get("data_source", "rest")).upper().replace("_", " ")
    parts.append(
        f'<text x="{dock_x + dock_w - 14}" y="{dock_y + 16}" text-anchor="end" class="mono" '
        f'font-size="9.5" fill="{c["cyan"]}" opacity="0.8">TELEMETRY: {esc(source_tag)}</text>'
    )

    atomic_write_text(ASSETS_DIR / "hero.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_brightest_stars(data: dict[str, Any]) -> None:
    """Render Section 2: Brightest Stars individual clickable SVG cards."""
    STARS_DIR.mkdir(parents=True, exist_ok=True)
    for stale in STARS_DIR.glob("star-*.svg"):
        stale.unlink()

    c = PALETTE
    top = data["top"][:MAX_STARS]
    max_stars = max((t["stars"] for t in top), default=1) or 1

    for idx, repo in enumerate(top, 1):
        W, H = 920, 106
        accent = PLANET_PALETTE[(idx - 1) % len(PLANET_PALETTE)]
        parts = svg_header(
            W,
            H,
            f"Rank {idx}: {repo['name']} — {repo['stars']} stars",
            seed=100 + idx,
            star_count=22,
            extra_defs=[
                (
                    f'<radialGradient id="star-orb-{idx}" cx=".34" cy=".28" r=".8">'
                    f'<stop offset="0" stop-color="#FFF7DC"/>'
                    f'<stop offset=".45" stop-color="{accent}"/>'
                    f'<stop offset="1" stop-color="#050508"/></radialGradient>'
                )
            ],
        )
        parts.append(glass_panel(14, 10, W - 28, H - 20, rx=14, stroke=c["border"], fill_opacity=0.72))
        # Left orbital rank spine
        parts.append(f'<rect x="14" y="24" width="4" height="{H - 48}" rx="2" fill="{accent}"/>')

        # Orbital rank target node
        parts.append(
            f'<circle cx="48" cy="53" r="18" fill="none" stroke="{accent}" stroke-opacity="0.32" stroke-dasharray="2 3"/>'
            f'<circle cx="48" cy="53" r="13.5" fill="{c["bg"]}" stroke="{accent}" stroke-opacity="0.7" stroke-width="1.1"/>'
            f'<text x="48" y="57.5" text-anchor="middle" class="mono" font-size="12" font-weight="700" '
            f'fill="{accent}">{idx:02d}</text>'
        )

        # 3D Stellar Orb + diffraction flare scaled by relative stars
        sr = 8.5 + 8.5 * math.sqrt(repo["stars"] / max_stars)
        ox, oy = 100, 53
        parts.append(f'<circle cx="{ox}" cy="{oy}" r="{min(sr * 2.1, 28):.1f}" fill="{accent}" opacity="0.14"/>')
        if idx == 1:
            parts.append(
                f'<ellipse cx="{ox}" cy="{oy}" rx="{sr * 1.9:.1f}" ry="{sr * 0.55:.1f}" '
                f'transform="rotate(-18 {ox} {oy})" fill="none" stroke="{accent}" stroke-opacity="0.65" stroke-width="1.1"/>'
            )
        parts.append(f'<circle cx="{ox}" cy="{oy}" r="{sr:.1f}" fill="url(#star-orb-{idx})"/>')
        parts.append(sparkle(ox, oy, sr * 1.15, c["gold"], opacity=0.45))

        # Repository title + rank classification pill
        repo_title = truncate(repo["name"], 30)
        parts.append(
            f'<text x="142" y="39" class="serif" font-size="22" font-weight="700" fill="{c["ink"]}">'
            f'{esc(repo_title)}</text>'
        )
        if idx == 1:
            badge_x = 142 + len(repo_title) * 12.2 + 10
            if badge_x < 520:
                parts.append(glass_panel(badge_x, 22, 86, 20, rx=10, stroke=c["gold"], fill_opacity=0.75, stroke_opacity=0.6))
                parts.append(
                    f'<text x="{badge_x + 43:.1f}" y="35.5" text-anchor="middle" class="mono" font-size="9.5" '
                    f'font-weight="700" fill="{c["gold"]}">BRIGHTEST</text>'
                )

        desc = truncate(repo.get("desc") or "Public GitHub repository by @csxark.", 72)
        parts.append(f'<text x="142" y="60" class="sans" font-size="13" fill="{c["mute"]}">{esc(desc)}</text>')

        # Language & fork telemetry chips
        chip_x = 142.0
        lang = repo.get("lang") or ""
        if lang:
            lcol = ensure_contrast(LANG_COLORS.get(lang, c["cyan"]))
            lw = max(76, int(len(lang) * 7.2 + 28))
            parts.append(
                f'<rect x="{chip_x:.1f}" y="70" width="{lw}" height="19" rx="9.5" fill="{c["bg"]}" '
                f'stroke="{lcol}" stroke-opacity="0.48"/>'
                f'<circle cx="{chip_x + 11:.1f}" cy="79.5" r="4" fill="{lcol}"/>'
                f'<text x="{chip_x + 21:.1f}" y="83" class="mono" font-size="10.5" fill="{c["ink"]}">{esc(lang)}</text>'
            )
            chip_x += lw + 8
        forks = int(repo.get("forks") or 0)
        if forks > 0:
            flbl = f'{forks} {"fork" if forks == 1 else "forks"}'
            fw = max(62, int(len(flbl) * 7.0 + 18))
            parts.append(
                f'<rect x="{chip_x:.1f}" y="70" width="{fw}" height="19" rx="9.5" fill="{c["bg"]}" '
                f'stroke="{c["border"]}" stroke-opacity="0.75"/>'
                f'<text x="{chip_x + fw / 2:.1f}" y="83" text-anchor="middle" class="mono" '
                f'font-size="10.5" fill="{c["mute"]}">{esc(flbl)}</text>'
            )

        # Stepped 10-cell Stellar Luminosity Meter + star readout + clickable cue
        seg_x0, seg_y, seg_w, seg_h, seg_gap = 602, 49, 13, 10, 4
        ratio = repo["stars"] / max_stars
        lit_cells = max(1, round(ratio * 10)) if repo["stars"] > 0 else 0
        parts.append(
            f'<text x="{seg_x0}" y="39" class="mono" font-size="9.5" letter-spacing="0.9" fill="{c["mute"]}">'
            "LUMINOSITY INDEX</text>"
        )
        for seg_i in range(10):
            sx = seg_x0 + seg_i * (seg_w + seg_gap)
            active = seg_i < lit_cells
            fill_col = c["gold"] if active else c["line"]
            op = "0.95" if active else "0.55"
            parts.append(f'<rect x="{sx}" y="{seg_y}" width="{seg_w}" height="{seg_h}" rx="2.5" fill="{fill_col}" opacity="{op}"/>')
        parts.append(
            f'<text x="{seg_x0}" y="81" class="mono" font-size="10" fill="{accent}" opacity="0.9">'
            "OPEN REPOSITORY ↗</text>"
        )

        # Right vertical divider & star count
        parts.append(f'<line x1="792" y1="26" x2="792" y2="80" stroke="{c["line"]}" stroke-width="1"/>')
        parts.append(
            f'<text x="884" y="54" text-anchor="end" class="serif" font-size="31" font-weight="700" '
            f'fill="{c["gold"]}">{repo["stars"]}</text>'
            f'<text x="884" y="73" text-anchor="end" class="mono" font-size="10" letter-spacing="0.9" fill="{c["mute"]}">'
            f'{"STAR" if repo["stars"] == 1 else "STARS"}</text>'
        )

        atomic_write_text(STARS_DIR / f"star-{idx}.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_elements(data: dict[str, Any]) -> None:
    """Render Section 3: Technology Constellation (programming languages)."""
    W, H = 920, 326
    c = PALETTE
    is_bytes = data.get("lang_basis") == "code"
    basis_pill = "CODE BYTES · GRAPHQL" if is_bytes else "REPO COUNT ESTIMATE · REST"
    basis_col = c["emerald"] if is_bytes else c["gold"]
    basis_note = (
        "Measurement basis: exact language byte distribution across non-fork public repositories (GraphQL)."
        if is_bytes
        else "Measurement basis: estimated from primary repository language counts (REST fallback — not byte-weighted)."
    )

    parts = svg_header(W, H, "Technology Constellation — programming language distribution", seed=33, star_count=75, shooting_stars=2)

    # Header + basis pill
    parts.append(
        f'<text x="36" y="40" class="mono" font-size="12" letter-spacing="1.2" fill="{c["cyan"]}">'
        "SPECTRAL COMPOSITION // LANGUAGE TELEMETRY</text>"
    )
    pill_w = 216
    parts.append(glass_panel(W - 36 - pill_w, 22, pill_w, 24, rx=12, stroke=basis_col, fill_opacity=0.75, stroke_opacity=0.6))
    parts.append(
        f'<text x="{W - 36 - pill_w / 2:.1f}" y="38" text-anchor="middle" class="mono" '
        f'font-size="10.5" font-weight="700" fill="{basis_col}">{esc(basis_pill)}</text>'
    )

    langs = data.get("langs") or []
    # Top proportional spectrum bar
    spec_x, spec_y, spec_w, spec_h = 36, 58, 848, 12
    parts.append(f'<rect x="{spec_x}" y="{spec_y}" width="{spec_w}" height="{spec_h}" rx="6" fill="{c["line"]}"/>')
    total_pct = sum(float(item[1]) for item in langs) or 100.0
    cursor_x = float(spec_x)
    clip_id = "spectrum-clip"
    parts.append(f'<defs><clipPath id="{clip_id}"><rect x="{spec_x}" y="{spec_y}" width="{spec_w}" height="{spec_h}" rx="6"/></clipPath></defs>')
    parts.append(f'<g clip-path="url(#{clip_id})">')
    for idx, (name, pct, raw_col) in enumerate(langs):
        col = ensure_contrast(raw_col)
        seg_w = spec_w * (float(pct) / total_pct)
        if idx == len(langs) - 1:
            seg_w = max(0.0, spec_x + spec_w - cursor_x)
        parts.append(f'<rect x="{cursor_x:.2f}" y="{spec_y}" width="{seg_w:.2f}" height="{spec_h}" fill="{col}"/>')
        cursor_x += seg_w
    parts.append("</g>")

    # 2-column detailed rows
    for idx, (name, pct, raw_col) in enumerate(langs):
        col = ensure_contrast(raw_col)
        col_i, row_i = divmod(idx, 4)
        x0 = 36 + col_i * 440
        y0 = 104 + row_i * 48
        bw = 408
        fw = max(8.0, bw * min(100.0, float(pct)) / 100.0)
        parts.append(
            f'<circle cx="{x0 + 6}" cy="{y0 - 4}" r="5" fill="{col}"/>'
            f'<text x="{x0 + 20}" y="{y0 + 1}" class="sans" font-size="14.5" font-weight="600" fill="{c["ink"]}">{esc(name)}</text>'
            f'<text x="{x0 + bw}" y="{y0 + 1}" text-anchor="end" class="mono" font-size="13" fill="{c["mute"]}">{float(pct):.1f}%</text>'
            f'<rect x="{x0}" y="{y0 + 12}" width="{bw}" height="8" rx="4" fill="{c["line"]}"/>'
            f'<rect x="{x0}" y="{y0 + 9}" width="{fw:.1f}" height="14" rx="7" fill="{col}" opacity="0.18"/>'
            f'<rect x="{x0}" y="{y0 + 12}" width="{fw:.1f}" height="8" rx="4" fill="{col}"/>'
        )

    parts.append(
        f'<text x="36" y="{H - 18}" class="sans" font-size="12" fill="{c["mute"]}">{esc(basis_note)}</text>'
    )
    atomic_write_text(ASSETS_DIR / "elements.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_missions(data: dict[str, Any]) -> None:
    """Render Section 4: Selected Missions individual SVG mission cards."""
    MISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    for pattern in ("mission-*.svg", "btn-*.svg"):
        for stale in MISSIONS_DIR.glob(pattern):
            stale.unlink()

    c = PALETTE
    repo_index: dict[str, Any] = data.get("repo_index") or {}

    for idx, m in enumerate(MISSIONS, 1):
        W, H = 920, 156
        accent = c[m["accent"]]
        live_info = repo_index.get(m["repo"], {})
        stars = int(live_info.get("stars", 0))
        forks = int(live_info.get("forks", 0))
        has_live = bool(m.get("live_url"))

        parts = svg_header(
            W,
            H,
            f"Mission {idx}: {m['title']} — {m['what']}",
            seed=200 + idx,
            star_count=24,
        )
        parts.append(glass_panel(14, 10, W - 28, H - 20, rx=14, stroke=c["border"], fill_opacity=0.68))
        # Left accent spine
        parts.append(f'<rect x="14" y="24" width="4" height="{H - 48}" rx="2" fill="{accent}"/>')

        # Top row: Mission tag + title + status / repo stats on right
        parts.append(
            f'<text x="36" y="38" class="mono" font-size="11" letter-spacing="1.1" fill="{accent}">'
            f'MISSION {idx:02d} // {esc(m["repo"])}</text>'
        )
        parts.append(
            f'<text x="36" y="65" class="serif" font-size="24" font-weight="700" fill="{c["ink"]}">'
            f'{esc(m["title"])}</text>'
        )

        status_lbl = "LIVE DEMO VERIFIED" if has_live else "OPEN SOURCE"
        status_col = c["emerald"] if has_live else accent
        stat_text = f"{stars}★" + (f"  ·  {forks} forks" if forks > 0 else "")
        parts.append(
            f'<text x="884" y="38" text-anchor="end" class="mono" font-size="11.5" fill="{c["gold"]}">'
            f'{esc(stat_text)}</text>'
        )
        pill_w = 148 if has_live else 104
        parts.append(glass_panel(884 - pill_w, 46, pill_w, 22, rx=11, stroke=status_col, fill_opacity=0.75, stroke_opacity=0.6))
        parts.append(
            f'<text x="{884 - pill_w / 2:.1f}" y="61" text-anchor="middle" class="mono" font-size="10" '
            f'font-weight="700" fill="{status_col}">{status_lbl}</text>'
        )

        # What it does & Problem it solves
        parts.append(
            f'<text x="36" y="90" class="sans" font-size="13" fill="{c["ink"]}">'
            f'<tspan class="mono" font-size="11" fill="{c["mute"]}">SYSTEM: </tspan>{esc(truncate(m["what"], 94))}</text>'
        )
        parts.append(
            f'<text x="36" y="109" class="sans" font-size="12.5" fill="{c["mute"]}">'
            f'<tspan class="mono" font-size="11" fill="{c["mute"]}">IMPACT: </tspan>{esc(truncate(m["problem"], 96))}</text>'
        )

        # Bottom tech foundation chips with clean bottom margin
        chip_x = 36
        for tech in m["stack"]:
            cw = max(62, int(len(tech) * 7.2 + 20))
            if chip_x + cw > 888:
                break
            parts.append(
                f'<rect x="{chip_x}" y="119" width="{cw}" height="19" rx="9.5" fill="{c["bg"]}" '
                f'stroke="{accent}" stroke-opacity="0.45"/>'
                f'<text x="{chip_x + cw / 2:.1f}" y="132" text-anchor="middle" class="mono" '
                f'font-size="10" fill="{c["ink"]}">{esc(tech)}</text>'
            )
            chip_x += cw + 8

        atomic_write_text(MISSIONS_DIR / f"mission-{m['slug']}.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_ecosystem() -> None:
    """Render Section 5: Technical Ecosystem organized into 6 observatory modules."""
    W, H = 920, 388
    c = PALETTE
    parts = svg_header(
        W,
        H,
        "Technical Ecosystem across Frontend, Backend, AI/ML, Databases, Infrastructure, and Dev Tools",
        seed=55,
        star_count=85,
        shooting_stars=2,
    )

    parts.append(
        f'<text x="36" y="38" class="mono" font-size="12" letter-spacing="1.2" fill="{c["cyan"]}">'
        "ENGINEERING STACK // 6 OBSERVATORY MODULES</text>"
    )

    card_w, card_h, gap_x, gap_y = 272, 152, 16, 16
    start_x, start_y = 36, 54

    for idx, group in enumerate(ECOSYSTEM_GROUPS):
        col_i = idx % 3
        row_i = idx // 3
        gx = start_x + col_i * (card_w + gap_x)
        gy = start_y + row_i * (card_h + gap_y)
        accent = c[group["accent"]]

        parts.append(glass_panel(gx, gy, card_w, card_h, rx=14, stroke=c["border"], fill_opacity=0.72))
        parts.append(f'<rect x="{gx + 16}" y="{gy + 16}" width="26" height="3" rx="1.5" fill="{accent}"/>')
        parts.append(
            f'<text x="{gx + 50}" y="{gy + 21}" class="mono" font-size="11" font-weight="700" '
            f'letter-spacing="0.8" fill="{accent}">{esc(group["title"])}</text>'
        )

        for item_idx, (sym, name) in enumerate(group["items"]):
            ic, ir = item_idx % 2, item_idx // 2
            ix = gx + 14 + ic * 126
            iy = gy + 44 + ir * 34
            # Mini vector monogram badge + crisp label
            parts.append(
                f'<rect x="{ix}" y="{iy}" width="22" height="22" rx="6" fill="{c["bg"]}" '
                f'stroke="{accent}" stroke-opacity="0.6"/>'
                f'<text x="{ix + 11}" y="{iy + 15}" text-anchor="middle" class="mono" font-size="10" '
                f'font-weight="700" fill="{accent}">{esc(sym)}</text>'
                f'<text x="{ix + 28}" y="{iy + 15}" class="sans" font-size="11.8" fill="{c["ink"]}">{esc(name)}</text>'
            )

    atomic_write_text(ASSETS_DIR / "ecosystem.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_experience() -> None:
    """Render minimal Section 6a: Experience & Education SVG timeline."""
    W, H = 920, 404
    c = PALETTE
    parts = svg_header(
        W,
        H,
        "Experience and Education — verified engineering roles and B.Tech CSE at Manipal University Jaipur",
        seed=66,
        star_count=60,
        shooting_stars=2,
    )

    parts.append(
        f'<text x="36" y="36" class="mono" font-size="11.5" letter-spacing="1.2" fill="{c["cyan"]}">'
        "EXPERIENCE &amp; EDUCATION // VERIFIED TIMELINE</text>"
    )

    # Minimal vertical cosmic spine
    spine_x = 48
    parts.append(
        f'<line x1="{spine_x}" y1="68" x2="{spine_x}" y2="314" stroke="{c["line"]}" stroke-width="1.2"/>'
    )

    row_y0 = 54
    row_step = 56
    for idx, (org, role, dates, detail, accent_key) in enumerate(EXPERIENCE_ITEMS):
        ry = row_y0 + idx * row_step
        accent = c[accent_key]
        parts.append(
            f'<circle cx="{spine_x}" cy="{ry + 18}" r="4.5" fill="{c["bg"]}" stroke="{accent}" stroke-width="1.6"/>'
            + glass_panel(70, ry, 814, 46, rx=10, stroke=c["border"], fill_opacity=0.58, stroke_opacity=0.65)
            + f'<text x="86" y="{ry + 18}" class="sans" font-size="13.5" font-weight="700" fill="{c["ink"]}">'
            f'{esc(org)}  <tspan font-weight="400" fill="{accent}">·  {esc(role)}</tspan></text>'
            f'<text x="868" y="{ry + 18}" text-anchor="end" class="mono" font-size="10.5" fill="{c["mute"]}">'
            f'{esc(dates)}</text>'
            f'<text x="86" y="{ry + 36}" class="sans" font-size="12" fill="{c["mute"]}">{esc(detail)}</text>'
        )

    # Minimal Education footer strip
    parts.append(glass_panel(36, 342, 848, 42, rx=11, stroke=c["border"], fill_opacity=0.68, stroke_opacity=0.72))
    parts.append(
        f'<text x="54" y="367" class="mono" font-size="10.5" letter-spacing="1.0" fill="{c["gold"]}">EDUCATION</text>'
        f'<text x="144" y="367" class="sans" font-size="13" fill="{c["ink"]}">'
        'Manipal University Jaipur  <tspan fill="#969DB8">— B.Tech. in Computer Science &amp; Engineering</tspan></text>'
        f'<text x="866" y="367" text-anchor="end" class="mono" font-size="10.5" fill="{c["mute"]}">'
        "2024 – 2028 (expected)</text>"
    )

    atomic_write_text(ASSETS_DIR / "experience.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_achievements() -> None:
    """Render minimal Section 6b: Verified Achievements SVG grid."""
    W, H = 920, 232
    c = PALETTE
    parts = svg_header(
        W,
        H,
        "Verified Achievements across open-source leadership and community engineering",
        seed=68,
        star_count=45,
        shooting_stars=1,
    )

    parts.append(
        f'<text x="36" y="36" class="mono" font-size="11.5" letter-spacing="1.2" fill="{c["gold"]}">'
        "ACHIEVEMENTS // VERIFIED MILESTONES</text>"
    )

    card_w, card_h, gap_x, gap_y = 416, 48, 16, 12
    for idx, (title, sub, accent_key) in enumerate(ACHIEVEMENT_ITEMS):
        col_i, row_i = idx % 2, idx // 2
        ax = 36 + col_i * (card_w + gap_x)
        ay = 52 + row_i * (card_h + gap_y)
        accent = c[accent_key]
        parts.append(
            glass_panel(ax, ay, card_w, card_h, rx=10, stroke=c["border"], fill_opacity=0.62, stroke_opacity=0.68)
            + f'<circle cx="{ax + 18}" cy="{ay + 24}" r="3.5" fill="{accent}"/>'
            + f'<text x="{ax + 32}" y="{ay + 21}" class="sans" font-size="13.5" font-weight="700" fill="{c["ink"]}">{esc(title)}</text>'
            + f'<text x="{ax + 32}" y="{ay + 38}" class="sans" font-size="11.5" fill="{c["mute"]}">{esc(sub)}</text>'
        )

    atomic_write_text(ASSETS_DIR / "achievements.svg", "\n".join(parts) + "\n" + svg_footer(W, H))


def generate_transmission() -> None:
    """Render Section 7: Transmission Terminal banner and custom contact pills."""
    W, H, cx, cy = 920, 158, 102, 79
    c = PALETTE
    parts = svg_header(
        W,
        H,
        "Transmission Terminal — contact channels and closing message",
        seed=77,
        star_count=65,
        shooting_stars=2,
    )
    parts.append(glass_panel(18, 14, W - 36, H - 28, rx=16, stroke=c["border"], fill_opacity=0.68))

    for idx in range(3):
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{c["cyan"]}" stroke-width="1.5" opacity="0">'
            f'<animate attributeName="r" from="10" to="54" dur="4.2s" begin="{idx * 1.4:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" from="0.8" to="0" dur="4.2s" begin="{idx * 1.4:.2f}s" repeatCount="indefinite"/>'
            "</circle>"
        )

    parts.extend(
        [
            f'<circle cx="{cx}" cy="{cy}" r="9" fill="{c["cyan"]}"/>',
            f'<circle cx="{cx}" cy="{cy}" r="4" fill="#FFF7DC"/>',
            f'<line x1="158" y1="{cy}" x2="196" y2="{cy}" stroke="{c["line"]}" stroke-dasharray="3 6" stroke-width="1.5"/>',
            f'<text x="212" y="{cy - 26}" class="mono" font-size="11" letter-spacing="1.2" fill="{c["cyan"]}">'
            "TRANSMISSION TERMINAL // OPEN CHANNEL</text>",
            f'<text x="212" y="{cy + 4}" class="serif" font-size="27" font-weight="700" fill="{c["ink"]}">'
            "Building something ambitious? Let&apos;s connect.</text>",
            f'<text x="212" y="{cy + 31}" class="sans" font-size="14" fill="{c["mute"]}">'
            "Full-stack engineering, AI &amp; RAG systems, and open-source collaborations.</text>",
        ]
    )
    atomic_write_text(ASSETS_DIR / "transmission.svg", "\n".join(parts) + "\n" + svg_footer(W, H))

    CONTACT_DIR.mkdir(parents=True, exist_ok=True)
    for key, label, accent_key in CONTACT_PILLS:
        col = c[accent_key]
        pw, ph = 198, 52
        pill = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {pw} {ph}" width="{pw}" height="{ph}" '
            f'role="img" aria-label="{esc(label)}">\n'
            "<style>.sans{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}</style>\n"
            f'<rect x=".5" y=".5" width="{pw - 1}" height="{ph - 1}" rx="26" fill="{c["bg2"]}" '
            f'stroke="{col}" stroke-opacity="0.75"/>\n'
            + sparkle(32, 26, 9, col)
            + f'\n<circle cx="32" cy="26" r="2" fill="#FFF7DC"/>\n'
            f'<text x="56" y="32" class="sans" font-size="16" font-weight="600" fill="{c["ink"]}">{esc(label)}</text>\n'
            "</svg>\n"
        )
        atomic_write_text(CONTACT_DIR / f"pill-{key}.svg", pill)


def sync_readme(data: dict[str, Any]) -> None:
    """Update dynamic Brightest Stars rows, Selected Missions block, and SVG cache-busting hashes."""
    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        return
    txt = readme_path.read_text(encoding="utf-8")
    user = data.get("user") or DEFAULT_USER

    star_rows = "\n".join(
        f'<a href="https://github.com/{user}/{esc(repo["name"])}">'
        f'<img src="assets/brightest-stars/star-{idx}.svg" '
        f'alt="{idx}. {esc(repo["name"])} — {repo["stars"]} stars" width="100%"></a>'
        for idx, repo in enumerate(data["top"][:MAX_STARS], 1)
    )
    txt = re.sub(
        r"(<!--STARS-->).*?(<!--/STARS-->)",
        lambda m: f"{m.group(1)}\n{star_rows}\n{m.group(2)}",
        txt,
        flags=re.S,
    )

    def bust(match: re.Match[str]) -> str:
        rel_path = match.group(1)
        target = ROOT / rel_path
        if not target.exists():
            return match.group(0)
        digest = hashlib.md5(target.read_bytes()).hexdigest()[:8]
        return f"{rel_path}?v={digest}"

    txt = re.sub(r"(assets/(?:[\w-]+/)*[\w-]+\.svg)(?:\?v=\w+)?", bust, txt)
    atomic_write_text(readme_path, txt)


def generate_all(
    user: str = DEFAULT_USER,
    fixture_dir: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Run the full telemetry fetch + SVG generation + README sync pipeline."""
    data, used_cache = load_profile_data(user=user, cache_path=CACHE_FILE, fixture_dir=fixture_dir, strict=strict)
    generate_hero(data)
    generate_brightest_stars(data)
    generate_elements(data)
    generate_missions(data)
    generate_ecosystem()
    generate_experience()
    generate_achievements()
    generate_transmission()
    sync_readme(data)
    mode = "cached fallback" if used_cache else str(data.get("data_source", "live"))
    print(f"Generated Cosmic Orbit assets ({mode}): top={[r['name'] for r in data['top']]}")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Cosmic Orbit SVG assets and sync README.md")
    parser.add_argument("--user", default=DEFAULT_USER, help="GitHub username")
    parser.add_argument("--fixture-dir", type=Path, default=None, help="Offline JSON fixture directory")
    parser.add_argument("--strict", action="store_true", help="Fail non-zero if live API fetch fails")
    args = parser.parse_args()

    try:
        generate_all(user=args.user, fixture_dir=args.fixture_dir, strict=args.strict)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
