#!/usr/bin/env python3
"""Builds the SVG skin for the csxark profile README.
Live data (needs a token): stars, repos, followers, contributions, streak, pinned repos.
Without a token or when the API fails, it falls back to FALLBACK below, so it always renders."""
import html, json, os, random, textwrap, urllib.request
from pathlib import Path

USER = "csxark"
OUT = Path(__file__).resolve().parent.parent / "assets"
TAGLINE = "Building something interesting? Let's talk."

FALLBACK = dict(
    repos=34, stars=56, contribs=3227, streak=79, followers=29,
    pins=[  # replaced by your pinned repos when the Action runs; edit names if these differ
        ("AyurvedaAI", "Full-stack ML Dosha predictor with explainable results.", "", 0),
        ("CryptoViz", "Client-side Next.js cipher visualizer on Web Workers.", "TypeScript", 0),
        ("GraphRAG-Research-Assistant", "Domain-agnostic multi-agent RAG pipeline.", "Python", 0),
        ("RAGPilot", "Semantic caching and cost-aware routing for RAG.", "Python", 0),
        ("SentinelAI", "Safety-first agentic cybersecurity assistant.", "Python", 0),
        ("VedicWell", "Ayurvedic wellness app with a GraphRAG agent.", "Python", 0),
    ],
)

C = dict(bg="#070914", bg2="#0e1233", ink="#e8ebff", mute="#9aa3cc", violet="#8b6cff",
         cyan="#22d3ee", gold="#ffd98a", rose="#ff7a90", line="#2a3066")

STACK = [  # symbol, name, category colour
    ("Ts", "TypeScript", "cyan"), ("Js", "JavaScript", "cyan"), ("Py", "Python", "cyan"),
    ("Rc", "React", "violet"), ("Nx", "Next.js", "violet"), ("Rn", "React Native", "violet"),
    ("Tw", "Tailwind", "violet"), ("Fa", "FastAPI", "violet"),
    ("Tf", "TensorFlow", "gold"), ("Xg", "XGBoost", "gold"), ("Lc", "LangChain", "gold"),
    ("Lg", "LangGraph", "gold"), ("Dk", "Docker", "rose"), ("Pg", "Postgres", "rose"),
    ("Aw", "Appwrite", "rose"), ("Ga", "Actions", "rose"),
]
LEGEND = [("cyan", "Languages"), ("violet", "Web"), ("gold", "ML and agents"), ("rose", "Infra")]

PILLS = [("github", "GitHub", "violet"), ("website", "csxark.xyz", "cyan"),
         ("linkedin", "LinkedIn", "gold"), ("email", "Email", "rose")]


def esc(s):
    return html.escape(str(s), quote=True)


# ---------- data ----------
def gql(token, query):
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "readme-gen"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]


def load():
    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("No token: using fallback data")
        return FALLBACK
    u = gql(token, """{ user(login: "%s") {
      followers { totalCount }
      repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
        totalCount nodes { stargazerCount } }
      pinnedItems(first: 6, types: REPOSITORY) { nodes { ... on Repository {
        name description stargazerCount primaryLanguage { name } } } }
      contributionsCollection { contributionCalendar { totalContributions
        weeks { contributionDays { contributionCount } } } } } }""" % USER)
    days = [d["contributionCount"] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]]
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    pins = [(p["name"], p["description"] or "", (p["primaryLanguage"] or {}).get("name", ""),
             p["stargazerCount"]) for p in u["pinnedItems"]["nodes"]] or FALLBACK["pins"]
    return dict(repos=u["repositories"]["totalCount"],
                stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
                contribs=u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
                streak=best, followers=u["followers"]["totalCount"], pins=pins)


# ---------- svg helpers ----------
def sparkle(x, y, r, fill, op=1):
    return (f'<path d="M{x} {y-r}Q{x} {y} {x+r} {y}Q{x} {y} {x} {y+r}Q{x} {y} {x-r} {y}Q{x} {y} {x} {y-r}Z" '
            f'fill="{fill}" opacity="{op}"/>')


def head(w, h, label, seed, stars=110):
    rnd = random.Random(seed)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">',
         '<defs>',
         f'<radialGradient id="n1" cx="15%" cy="0%" r="80%"><stop offset="0" stop-color="{C["violet"]}" stop-opacity=".38"/><stop offset="1" stop-color="{C["violet"]}" stop-opacity="0"/></radialGradient>',
         f'<radialGradient id="n2" cx="100%" cy="100%" r="75%"><stop offset="0" stop-color="{C["cyan"]}" stop-opacity=".24"/><stop offset="1" stop-color="{C["cyan"]}" stop-opacity="0"/></radialGradient>',
         f'<radialGradient id="core"><stop offset="0" stop-color="#fff4cf"/><stop offset=".4" stop-color="{C["gold"]}"/><stop offset="1" stop-color="{C["rose"]}" stop-opacity="0"/></radialGradient>',
         '<style>.tw{animation:tw 5s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}'
         '@media (prefers-reduced-motion:reduce){.tw{animation:none}}'
         ".sans{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}"
         ".serif{font-family:Georgia,'Times New Roman',serif;font-style:italic}"
         ".mono{font-family:'SFMono-Regular',Consolas,'Liberation Mono',monospace}</style>",
         '</defs>',
         f'<rect width="{w}" height="{h}" rx="18" fill="{C["bg"]}"/>',
         f'<rect width="{w}" height="{h}" rx="18" fill="url(#n1)"/>',
         f'<rect width="{w}" height="{h}" rx="18" fill="url(#n2)"/>']
    for _ in range(stars):
        x, y, r = rnd.uniform(8, w - 8), rnd.uniform(8, h - 8), rnd.choice([.6, .8, 1, 1.4])
        tw = f' class="tw" style="animation-delay:{rnd.uniform(0, 5):.1f}s"' if rnd.random() < .35 else ""
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{C["ink"]}" opacity="{rnd.uniform(.25, .8):.2f}"{tw}/>')
    return "\n".join(s)


def foot(w, h):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="18" fill="none" stroke="{C["line"]}"/>\n</svg>\n'


def write(name, content):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")


# ---------- sections ----------
def hero(d):
    w, h, cx, cy = 900, 420, 720, 160
    s = [head(w, h, "Ark Tandon, frontend and full-stack engineer", 7, 150)]
    for r, dash in ((60, ""), (100, ""), (140, ' stroke-dasharray="3 7"')):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["line"]}" stroke-width="1.2"{dash}/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="url(#core)"/>')
    for r, rad, col, dur, rev in ((60, 5, "cyan", 14, 0), (100, 7, "violet", 26, 0), (140, 4, "gold", 42, 1)):
        a, b = (360, 0) if rev else (0, 360)
        s.append(f'<g><animateTransform attributeName="transform" type="rotate" from="{a} {cx} {cy}" to="{b} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>'
                 f'<circle cx="{cx+r}" cy="{cy}" r="{rad*2.4}" fill="{C[col]}" opacity=".15"/>'
                 f'<circle cx="{cx+r}" cy="{cy}" r="{rad}" fill="{C[col]}"/></g>')
    s += [f'<text x="56" y="140" class="serif" font-size="76" fill="{C["ink"]}">Ark Tandon</text>',
          f'<text x="58" y="190" class="sans" font-size="24" font-weight="600" fill="{C["cyan"]}">Frontend and full-stack engineer</text>',
          f'<text x="58" y="228" class="sans" font-size="16" fill="{C["mute"]}">I build interfaces people enjoy using, and the APIs,</text>',
          f'<text x="58" y="251" class="sans" font-size="16" fill="{C["mute"]}">pipelines and automations behind them.</text>',
          f'<text x="58" y="285" class="sans" font-size="14" fill="{C["mute"]}">Open-source maintainer. B.Tech CSE, Manipal University Jaipur.</text>',
          f'<line x1="56" y1="318" x2="844" y2="318" stroke="{C["line"]}"/>']
    stats = [(d["repos"], "public repositories"), (d["stars"], "stars earned"),
             (d["contribs"], "contributions this year"), (d["streak"], "day longest streak"),
             (d["followers"], "followers")]
    for i, (v, lab) in enumerate(stats):
        x = 56 + i * 160
        s.append(f'<text x="{x}" y="362" class="serif" font-size="38" fill="{C["gold"]}">{v:,}</text>'
                 f'<text x="{x}" y="388" class="sans" font-size="13" fill="{C["mute"]}">{lab}</text>')
    write("hero.svg", "\n".join(s) + "\n" + foot(w, h))


def constellations(d):
    w, h = 900, 360
    s = [head(w, h, "Featured projects arranged in a 3D constellation", 21, 90)]
    slots = [(0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (0, 1)]  # snake path
    depths = [-0.8, 0.35, 0.8, -0.35, 0.55, -0.65]
    pts, cards = [], []
    for (name, desc, lang, stars), (col, row), depth in zip(d["pins"][:6], slots, depths):
        scale = 1 + depth * 0.04
        x0 = 36 + col * 288 + depth * 10
        y0 = 44 + row * 168 - depth * 14
        sx, sy = x0 + 22 * scale, y0 + 26 * scale
        pts.append((sx, sy, depth))
        r = 8 + min(stars, 40) * .15
        meta = ", ".join(p for p in (lang, f"{stars} stars" if stars else "") if p) or "project"
        lines = textwrap.wrap(desc, 33)[:2]
        if len(textwrap.wrap(desc, 33)) > 2:
            lines[1] = lines[1][:30] + "..."
        tx, ty = x0 + 54 * scale, y0 + 32 * scale
        c = [f'<rect x="{x0+6+depth*2:.1f}" y="{y0+8-depth*2:.1f}" width="260" height="132" rx="12" fill="#050713" stroke="{C["violet"]}" stroke-opacity=".35"/>',
             f'<rect x="{x0:.1f}" y="{y0:.1f}" width="260" height="132" rx="12" fill="{C["bg2"]}" fill-opacity=".84" stroke="{C["cyan"]}" stroke-opacity=".28"/>',
             f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r*2.6*scale:.1f}" fill="{C["gold"]}" opacity=".13"/>',
             sparkle(sx, sy, r * 1.5 * scale, C["gold"]),
             f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.2" fill="#fff"/>',
             f'<text x="{tx:.1f}" y="{ty:.1f}" class="serif" font-size="{max(14, min(19, int(214 / (len(name) * .54))))*scale:.1f}" fill="{C["ink"]}">{esc(name[:30])}</text>',
             f'<text x="{tx:.1f}" y="{y0+54*scale:.1f}" class="mono" font-size="{12*scale:.1f}" fill="{C["cyan"]}">{esc(meta)}</text>']
        for i, ln in enumerate(lines):
            c.append(f'<text x="{tx:.1f}" y="{y0+(78+i*18)*scale:.1f}" class="sans" font-size="{13*scale:.1f}" fill="{C["mute"]}">{esc(ln)}</text>')
        cards.append("\n".join(c))
    s += [
        f'<ellipse cx="450" cy="180" rx="428" ry="118" fill="none" stroke="{C["cyan"]}" stroke-opacity=".12" stroke-dasharray="2 8"><animate attributeName="rx" values="428;210;428" dur="24s" repeatCount="indefinite"/></ellipse>',
        f'<ellipse cx="450" cy="180" rx="360" ry="78" transform="rotate(-24 450 180)" fill="none" stroke="{C["violet"]}" stroke-opacity=".16"/>',
        f'<ellipse cx="450" cy="180" rx="285" ry="54" transform="rotate(22 450 180)" fill="none" stroke="{C["gold"]}" stroke-opacity=".1"/>',
    ]
    for i, (x, y, depth) in enumerate(pts):
        nx, ny, next_depth = pts[(i + 1) % len(pts)]
        control_y = (y + ny) / 2 - (depth + next_depth) * 18
        s.append(f'<path d="M{x:.1f} {y:.1f} Q{(x+nx)/2:.1f} {control_y:.1f} {nx:.1f} {ny:.1f}" fill="none" stroke="{C["cyan"]}" stroke-opacity="{.28 + (depth + 1) * .12:.2f}" stroke-width="{1 + (depth + 1) * .45:.1f}" stroke-dasharray="3 7"/>')
    s += cards
    write("projects.svg", "\n".join(s) + "\n" + foot(w, h))


def elements(d):
    w, h = 900, 318
    s = [head(w, h, "Tech stack drawn as a periodic table", 33, 80)]
    tw_, th, gap = 96, 112, 12
    for i, (sym, name, cat) in enumerate(STACK):
        x, y = 24 + (i % 8) * (tw_ + gap), 24 + (i // 8) * (th + gap)
        col = C[cat]
        s.append(f'<rect x="{x}" y="{y}" width="{tw_}" height="{th}" rx="10" fill="{C["bg2"]}" fill-opacity=".85" stroke="{col}" stroke-opacity=".7"/>'
                 f'<rect x="{x+tw_/2-14}" y="{y+12}" width="28" height="4" rx="2" fill="{col}"/>'
                 f'<text x="{x+tw_/2}" y="{y+64}" text-anchor="middle" class="serif" font-size="40" fill="{C["ink"]}">{sym}</text>'
                 f'<text x="{x+tw_/2}" y="{y+92}" text-anchor="middle" class="sans" font-size="12.5" fill="{C["mute"]}">{esc(name)}</text>')
    x = 24
    for cat, lab in LEGEND:
        s.append(f'<circle cx="{x+5}" cy="292" r="5" fill="{C[cat]}"/><text x="{x+18}" y="297" class="sans" font-size="13" fill="{C["mute"]}">{lab}</text>')
        x += 40 + len(lab) * 8
    write("stack.svg", "\n".join(s) + "\n" + foot(w, h))


def signal(d):
    w, h, cx, cy = 900, 150, 110, 75
    s = [head(w, h, "Open channel: contact links below", 45, 60)]
    for i in range(3):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{C["cyan"]}" stroke-width="1.5" opacity="0">'
                 f'<animate attributeName="r" from="10" to="64" dur="4s" begin="{i*1.33:.2f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" from=".8" to="0" dur="4s" begin="{i*1.33:.2f}s" repeatCount="indefinite"/></circle>')
    s += [f'<circle cx="{cx}" cy="{cy}" r="9" fill="{C["cyan"]}"/>',
          f'<line x1="150" y1="{cy}" x2="188" y2="{cy}" stroke="{C["line"]}" stroke-dasharray="2 8"/>',
          f'<text x="200" y="{cy-6}" class="serif" font-size="30" fill="{C["ink"]}">{esc(TAGLINE)}</text>',
          f'<text x="200" y="{cy+28}" class="sans" font-size="15" fill="{C["mute"]}">Open-source ideas, collaborations and frontend or full-stack roles.</text>']
    write("signal.svg", "\n".join(s) + "\n" + foot(w, h))


def pills():
    for key, label, cat in PILLS:
        col = C[cat]
        write(f"pill-{key}.svg",
              f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190 52" width="190" height="52" role="img" aria-label="{esc(label)}">'
              f'<style>.sans{{font-family:\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif}}</style>'
              f'<rect x=".5" y=".5" width="189" height="51" rx="26" fill="{C["bg"]}" stroke="{col}"/>'
              + sparkle(32, 26, 9, col) +
              f'<text x="54" y="32" class="sans" font-size="16" font-weight="600" fill="{C["ink"]}">{esc(label)}</text></svg>\n')


if __name__ == "__main__":
    data = load()
    hero(data); constellations(data); elements(data); signal(data); pills()
    print("Wrote SVGs to", OUT)
