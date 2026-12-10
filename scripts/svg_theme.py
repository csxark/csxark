#!/usr/bin/env python3
"""Shared Cosmic Orbit design tokens and reusable SVG primitives.

All generated SVGs adhere to strict GitHub README compatibility:
- Valid standalone XML with responsive viewBox
- Zero JavaScript, zero <foreignObject>, zero external asset dependencies
- System font stacks and CSS/SMIL animations honoring prefers-reduced-motion
"""
from __future__ import annotations

import html
import random
from typing import Iterable

PALETTE: dict[str, str] = {
    "bg": "#000000",
    "bg2": "#090A0F",
    "ink": "#F0F2FA",
    "mute": "#969DB8",
    "cyan": "#22D3EE",
    "violet": "#8B6CFF",
    "gold": "#FFD98A",
    "rose": "#FF7A90",
    "emerald": "#6EE7B7",
    "line": "#1D202B",
    "border": "#2A2E3D",
}

PLANET_PALETTE: list[str] = [
    PALETTE["cyan"],
    PALETTE["violet"],
    PALETTE["gold"],
    PALETTE["rose"],
    PALETTE["emerald"],
    "#7AA2FF",
]

LANG_COLORS: dict[str, str] = {
    "TypeScript": "#3178C6",
    "Python": "#3572A5",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#7B5EC4",
    "PLpgSQL": "#336791",
    "C++": "#F34B7D",
    "C": "#8E96B0",
    "Java": "#B07219",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89E051",
    "Dockerfile": "#6C8EA0",
    "MDX": "#FCB32C",
    "Cypher": "#3498DB",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
}


def esc(value: object) -> str:
    """Escape text for safe XML/SVG attribute and element content."""
    return html.escape(str(value), quote=True)


def mix_hex(hex_a: str, hex_b: str, t: float) -> str:
    """Linearly interpolate between two #RRGGBB colors by factor t in [0, 1]."""
    t = max(0.0, min(1.0, t))
    pa = [int(hex_a[i : i + 2], 16) for i in (1, 3, 5)]
    pb = [int(hex_b[i : i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(pa, pb))


def ensure_contrast(hex_color: str, min_luma: float = 88.0) -> str:
    """Lighten dark language/accent colors so they remain legible on #000000."""
    if not (isinstance(hex_color, str) and len(hex_color) == 7 and hex_color.startswith("#")):
        return PALETTE["cyan"]
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    if luma >= min_luma:
        return hex_color
    return mix_hex(hex_color, PALETTE["ink"], 0.45)


def truncate(text: str, max_len: int) -> str:
    """Truncate text cleanly with a single Unicode ellipsis when exceeding max_len."""
    clean = " ".join(str(text or "").split())
    if len(clean) <= max_len:
        return clean
    if max_len <= 1:
        return "…"
    return clean[: max_len - 1].rstrip() + "…"


def sparkle(x: float, y: float, r: float, fill: str, opacity: float = 1.0) -> str:
    """Draw a four-point stellar sparkle path centered at (x, y)."""
    return (
        f'<path d="M{x:.1f} {y - r:.1f} Q{x:.1f} {y:.1f} {x + r:.1f} {y:.1f} '
        f'Q{x:.1f} {y:.1f} {x:.1f} {y + r:.1f} Q{x:.1f} {y:.1f} {x - r:.1f} {y:.1f} '
        f'Q{x:.1f} {y:.1f} {x:.1f} {y - r:.1f}Z" fill="{fill}" opacity="{opacity:.2f}"/>'
    )


def svg_header(
    width: int,
    height: int,
    label: str,
    seed: int,
    star_count: int = 90,
    shooting_stars: int = 0,
    extra_defs: Iterable[str] = (),
    extra_styles: str = "",
) -> list[str]:
    """Emit the standard Cosmic Orbit SVG root, nebula gradients, styles, and starfield."""
    rnd = random.Random(seed)
    c = PALETTE
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{esc(label)}">',
        "<defs>",
        (
            f'<radialGradient id="neb-violet" cx="10%" cy="4%" r="60%">'
            f'<stop offset="0" stop-color="{c["violet"]}" stop-opacity=".10"/>'
            f'<stop offset="1" stop-color="{c["violet"]}" stop-opacity="0"/></radialGradient>'
        ),
        (
            f'<radialGradient id="neb-cyan" cx="94%" cy="96%" r="55%">'
            f'<stop offset="0" stop-color="{c["cyan"]}" stop-opacity=".08"/>'
            f'<stop offset="1" stop-color="{c["cyan"]}" stop-opacity="0"/></radialGradient>'
        ),
        (
            f'<radialGradient id="neb-gold" cx="70%" cy="38%" r="42%">'
            f'<stop offset="0" stop-color="{c["gold"]}" stop-opacity=".06"/>'
            f'<stop offset="1" stop-color="{c["gold"]}" stop-opacity="0"/></radialGradient>'
        ),
        (
            f'<radialGradient id="sun-core">'
            f'<stop offset="0" stop-color="#FFF7DC"/>'
            f'<stop offset=".38" stop-color="{c["gold"]}"/>'
            f'<stop offset=".78" stop-color="{c["rose"]}" stop-opacity=".42"/>'
            f'<stop offset="1" stop-color="{c["rose"]}" stop-opacity="0"/></radialGradient>'
        ),
        (
            '<linearGradient id="meteor-grad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#FFFFFF" stop-opacity=".95"/>'
            f'<stop offset="35%" stop-color="{c["cyan"]}" stop-opacity=".55"/>'
            '<stop offset="100%" stop-color="#000000" stop-opacity="0"/></linearGradient>'
        ),
        *extra_defs,
        "<style>",
        (
            ".tw{animation:tw 5.5s ease-in-out infinite}"
            "@keyframes tw{0%,100%{opacity:.22}50%{opacity:.95}}"
            "@keyframes shoot{0%{opacity:0;transform:translate(0,0)}"
            "3%{opacity:.9}14%{opacity:0;transform:translate(-150px,86px)}"
            "100%{opacity:0;transform:translate(-150px,86px)}}"
            ".sh{opacity:0;animation:shoot 9s ease-out infinite}"
            "@media (prefers-reduced-motion:reduce){.tw,.sh{animation:none}}"
            ".sans{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}"
            ".serif{font-family:Georgia,'Times New Roman',serif}"
            ".mono{font-family:'SFMono-Regular',Consolas,'Liberation Mono',monospace}"
            + extra_styles
        ),
        "</style>",
        "</defs>",
        f'<rect width="{width}" height="{height}" rx="18" fill="{c["bg"]}"/>',
        f'<rect width="{width}" height="{height}" rx="18" fill="url(#neb-violet)"/>',
        f'<rect width="{width}" height="{height}" rx="18" fill="url(#neb-cyan)"/>',
        f'<rect width="{width}" height="{height}" rx="18" fill="url(#neb-gold)"/>',
    ]

    for _ in range(star_count):
        x = rnd.uniform(10, width - 10)
        y = rnd.uniform(10, height - 10)
        r = rnd.choice((0.55, 0.75, 0.95, 1.25))
        op = rnd.uniform(0.20, 0.75)
        col = rnd.choice((c["ink"], c["ink"], c["ink"], c["cyan"], c["gold"]))
        tw = f' class="tw" style="animation-delay:{rnd.uniform(0, 5.5):.1f}s"' if rnd.random() < 0.30 else ""
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" opacity="{op:.2f}"{tw}/>')

    for idx in range(shooting_stars):
        sx = rnd.uniform(width * 0.25, width - 40)
        sy = rnd.uniform(16, max(28, height * 0.55))
        length = rnd.uniform(44, 68)
        dur = rnd.uniform(7.5, 12.5)
        delay = idx * 2.4 + rnd.uniform(0.2, 1.6)
        parts.append(
            f'<g class="sh" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<g transform="translate({sx:.1f} {sy:.1f}) rotate(-30)">'
            f'<rect x="0" y="-0.75" width="{length:.1f}" height="1.5" rx="0.75" fill="url(#meteor-grad)"/>'
            f'<circle cx="0" cy="0" r="1.4" fill="#FFFFFF"/>'
            "</g></g>"
        )

    return parts


def svg_footer(width: int, height: int) -> str:
    """Close the Cosmic Orbit SVG frame with a crisp observatory border."""
    return (
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="18" '
        f'fill="none" stroke="{PALETTE["border"]}" stroke-opacity=".85"/>\n</svg>\n'
    )


def glass_panel(
    x: float,
    y: float,
    w: float,
    h: float,
    rx: float = 12,
    stroke: str | None = None,
    fill_opacity: float = 0.72,
    stroke_opacity: float = 0.65,
) -> str:
    """Return an observatory glass-style rounded panel rect."""
    c = PALETTE
    st = stroke or c["border"]
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" '
        f'fill="{c["bg2"]}" fill-opacity="{fill_opacity:.2f}" '
        f'stroke="{st}" stroke-opacity="{stroke_opacity:.2f}" stroke-width="1"/>'
    )
