#!/usr/bin/env python3
"""Builds every card on this profile (assets/*.svg) in the look of
theyashsawarkar.dev: true black, soft light, graphite glass, very round
corners, Instrument Serif + Inter + JetBrains Mono, colour only for meaning.

GitHub shows SVGs as images: no scripts, no web fonts, no CSS from the README.
So each card is a self-contained SVG: the fonts are embedded as subsets holding
only the characters that card uses, measured with fontTools so text wraps and
pills fit exactly, and the only motion is a one-time slow-in slow-out rise.

    pip install fonttools brotli
    tools/build.py          # writes assets/
"""
import base64
import html
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "fonts" / "src"
ART = ROOT / "tools" / "art"
OUT = ROOT / "assets"

# The portfolio's tokens (src/styles.css on theyashsawarkar.dev).
INK, INK2, INK3, INK4 = "#f4f4f2", "rgba(244,244,242,.72)", "rgba(244,244,242,.50)", "rgba(244,244,242,.22)"
GLASS, GLASS2 = "rgba(40,42,48,.42)", "rgba(58,60,68,.50)"
RIM = "rgba(255,255,255,.09)"
GREEN, BLUE, PEACH, TEAL, YELLOW = "#8ee2a6", "#93c4ff", "#f7b07d", "#82ddd5", "#f3d47f"
EASE = "cubic-bezier(.65,0,.35,1)"

FACES = {  # key: (file, css family, weight, style)
    "serif": ("instrument-serif.woff2", "YS Serif", 400, "normal"),
    "serif-i": ("instrument-serif-italic.woff2", "YS Serif", 400, "italic"),
    "sans": ("inter-400.woff2", "YS Sans", 400, "normal"),
    "sans-m": ("inter-500.woff2", "YS Sans", 500, "normal"),
    "sans-b": ("inter-600.woff2", "YS Sans", 600, "normal"),
    "mono": ("jetbrains-mono-500.woff2", "YS Mono", 500, "normal"),
}
_fonts = {k: TTFont(SRC / f) for k, (f, *_) in FACES.items()}


def width(text, face, px):
    """Advance width of text in px (no kerning: close enough for layout)."""
    f = _fonts[face]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[ord("?")])][0] for c in text) * px / upm


def wrap(text, face, px, maxw):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, face, px) > maxw:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


class Card:
    """One SVG: records the characters each face uses, then embeds subsets."""

    def __init__(self, w, h, title, light=(0.80, 0.15), rx=40):
        self.w, self.h, self.title, self.rx = w, h, title, rx
        self.light = light
        self.used = {}
        self.body = []
        self.defs = []
        self.n = 0

    def text(self, x, y, s, face, px, fill=INK, anchor="start", extra="", spacing=None, cls="in", delay=0.0):
        self.used.setdefault(face, set()).update(s)
        fam, wt, st = FACES[face][1:]
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.body.append(
            f'<text x="{x:.1f}" y="{y:.1f}"{a}{ls} class="{cls}" style="animation-delay:{delay:.2f}s" '
            f'font-family="{fam}" font-weight="{wt}" font-style="{st}" font-size="{px}" fill="{fill}"{extra}>'
            f'{html.escape(s, quote=False)}</text>')

    def runs(self, x, y, parts, px, anchor="start", delay=0.0):
        """One line of mixed faces: parts = [(text, face, fill), ...]."""
        spans = []
        for s, face, fill in parts:
            self.used.setdefault(face, set()).update(s)
            fam, wt, st = FACES[face][1:]
            spans.append(f'<tspan font-family="{fam}" font-weight="{wt}" font-style="{st}" fill="{fill}">'
                         f'{html.escape(s, quote=False)}</tspan>')
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.body.append(f'<text x="{x:.1f}" y="{y:.1f}"{a} font-size="{px}" class="in" '
                         f'style="animation-delay:{delay:.2f}s">{"".join(spans)}</text>')

    def raw(self, s):
        self.body.append(s)

    def uid(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def glass(self, x, y, w, h, rx=28, fill=GLASS, delay=0.0):
        g = self.uid("rim")
        self.defs.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1">'
                         f'<stop offset="0" stop-color="#fff" stop-opacity=".20"/>'
                         f'<stop offset=".35" stop-color="#fff" stop-opacity=".09"/>'
                         f'<stop offset="1" stop-color="#fff" stop-opacity=".07"/></linearGradient>')
        self.body.append(f'<rect class="in" style="animation-delay:{delay:.2f}s" x="{x + .5:.1f}" y="{y + .5:.1f}" '
                         f'width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" fill="{fill}" stroke="url(#{g})"/>')

    def pill(self, x, y, label, face="mono", px=15, h=34, fill="rgba(255,255,255,.04)", ink=INK2,
             dashed=False, dot=None, delay=0.0, pad=15):
        w = width(label, face, px) + 2 * pad + (16 if dot else 0)
        dash = ' stroke-dasharray="4 4"' if dashed else ""
        self.body.append(f'<rect class="in" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" '
                         f'height="{h}" rx="{h / 2}" fill="{fill}" stroke="#fff" stroke-opacity=".13"{dash}/>')
        tx = x + pad
        if dot:
            self.body.append(f'<circle class="in" style="animation-delay:{delay:.2f}s" cx="{x + pad + 4:.1f}" '
                             f'cy="{y + h / 2:.1f}" r="4" fill="{dot}"/>')
            tx += 16
        self.text(tx, y + h / 2 + px * 0.36, label, face, px, ink, delay=delay)
        return w

    def svg(self):
        faces = []
        for face, chars in sorted(self.used.items()):
            file, fam, wt, st = FACES[face]
            f = TTFont(SRC / file)
            sub = subset.Subsetter(subset.Options(flavor="woff2", layout_features=["kern", "liga"]))
            sub.populate(text="".join(sorted(chars)))
            sub.subset(f)
            f.flavor = "woff2"
            buf = io.BytesIO()
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            faces.append(f'@font-face {{ font-family: "{fam}"; font-weight: {wt}; font-style: {st}; '
                         f'src: url(data:font/woff2;base64,{b64}) format("woff2"); }}')
        lx, ly = self.light
        w, h, rx = self.w, self.h, self.rx
        return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{html.escape(self.title)}">
  <title>{html.escape(self.title)}</title>
  <!-- Generated by tools/build.py; edit that, not this. -->
  <defs>
    <style>
      {chr(10).join("      " + f for f in faces).strip()}
      .in {{ animation: in 1s {EASE} backwards; }}
      @keyframes in {{ from {{ opacity: 0; transform: translateY(10px); }} }}
      @media (prefers-reduced-motion: reduce) {{ .in {{ animation: none; }} }}
    </style>
    <radialGradient id="l1" cx="{lx}" cy="{ly}" r=".6"><stop offset="0" stop-color="#5c6e96" stop-opacity=".30"/><stop offset="1" stop-color="#5c6e96" stop-opacity="0"/></radialGradient>
    <radialGradient id="l2" cx="{1.02 - lx * .2:.2f}" cy="1" r=".5"><stop offset="0" stop-color="#50827a" stop-opacity=".18"/><stop offset="1" stop-color="#50827a" stop-opacity="0"/></radialGradient>
    <radialGradient id="l3" cx=".2" cy="1.2" r=".6"><stop offset="0" stop-color="#6e5a8c" stop-opacity=".16"/><stop offset="1" stop-color="#6e5a8c" stop-opacity="0"/></radialGradient>
    <clipPath id="card"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
    {"".join(self.defs)}
  </defs>
  <g clip-path="url(#card)">
    <rect width="{w}" height="{h}" fill="#000"/>
    <rect width="{w}" height="{h}" fill="url(#l1)"/><rect width="{w}" height="{h}" fill="url(#l2)"/><rect width="{w}" height="{h}" fill="url(#l3)"/>
  </g>
  <rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx - .5}" fill="none" stroke="#fff" stroke-opacity=".10"/>
  {chr(10).join("  " + b for b in self.body).strip()}
</svg>
'''

    def save(self, name):
        OUT.mkdir(exist_ok=True)
        (OUT / name).write_text(self.svg())


def logo(name, x, y, size, uid, h=None):
    """A tool's logo nested in place, its ids made unique."""
    s = (ART / f"{name}.svg").read_text()
    s = re.sub(r"<\?xml[^>]*>|<!--.*?-->|<title>.*?</title>", "", s, flags=re.S)
    s = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{uid}{m.group(1)}"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{uid}{m.group(1)})', s)
    s = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{uid}{m.group(1)}"', s)
    s = re.sub(r"<svg\b([^>]*)>", lambda m: "<svg" + re.sub(r'\s(width|height|x|y|role|aria-label)="[^"]*"', "", m.group(1))
               + f' x="{x}" y="{y}" width="{size}" height="{h or size}">', s, count=1)
    return s


ICONS = {  # 24-unit stroke icons, as on the site's dock
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    "pen": '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
    "doc": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "in": '<rect x="3" y="3" width="18" height="18" rx="5"/><path d="M8 10v7M8 7v.01M12 17v-4a2 2 0 0 1 4 0v4M12 10v7"/>',
    "x": 'FILL<path d="M17.8 3h3.1l-6.8 7.7L22 21h-6.2l-4.9-6.4L5.3 21H2.2l7.2-8.3L1.8 3h6.4l4.4 5.8zM16.7 19.2h1.7L7.4 4.7H5.6z"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="4"/><path d="m4 7 8 6 8-6"/>',
    "arrow": '<path d="M7 17 17 7M9 7h8v8"/>',
}


def icon(name, x, y, size, colour):
    p = ICONS[name]
    if p.startswith("FILL"):
        return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="{colour}">{p[4:]}</svg>'
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{colour}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{p}</svg>')


# ---------------------------------------------------------------- the cards

def header():
    c = Card(1200, 400, "Yash Sawarkar: Full Stack Engineer", light=(0.80, 0.12))
    c.pill(72, 60, "Mumbai, India", px=14, h=32, dot=GREEN, delay=.05)
    c.text(1128, 82, "theyashsawarkar.dev", "mono", 15, INK3, anchor="end", delay=.9)
    c.runs(66, 196, [("Yash ", "serif", INK), ("Sawarkar", "serif-i", INK3)], 112, delay=.12)
    c.text(72, 246, "Full Stack Engineer (MERN + Next.js) · React Native & Flutter", "sans-m", 24, INK2, delay=.3)
    c.text(72, 280, "GenAI · DevOps · System Design", "sans-m", 24, INK2, delay=.4)
    x = 72
    for i, chip in enumerate(["TypeScript", "Node.js", "Next.js", "React Native", "Flutter", "AWS", "LangChain"]):
        x += c.pill(x, 318, chip, delay=.55 + i * .05) + 10
    c.save("header.svg")


DOCK = [  # (file, label, icon, primary)
    ("portfolio", "Portfolio", "globe", True),
    ("blog", "Blog", "pen", False),
    ("resume", "Resume", "doc", False),
    ("linkedin", "LinkedIn", "in", False),
    ("x", "X", "x", False),
    ("email", "Email", "mail", False),
]


def dock():
    """The site's floating dock, one pill per link (each its own image so each can link)."""
    for file, label, ic, primary in DOCK:
        px, h, pad, isz = 17, 52, 20, 20
        w = pad + isz + 10 + width(label, "sans-m", px) + pad
        c = Card(round(w), h, label, rx=h // 2, light=(0.5, -0.4))
        fill, ink = (INK, "#000") if primary else (GLASS2, INK)
        c.raw(f'<rect class="in" x="0" y="0" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}"/>')
        c.raw(f'<g class="in">{icon(ic, pad, (h - isz) / 2, isz, ink)}</g>')
        c.text(pad + isz + 10, h / 2 + px * .36, label, "sans-m", px, ink)
        c.save(f"dock-{file}.svg")


def section(file, kicker, plain, italic):
    """A section heading: text straight on the page, no card. GitHub's light
    theme has a white page, so it is drawn twice: light ink and dark ink."""
    for suffix, ink, ink3 in (("", INK, INK3), ("-light", "#1f2328", "rgba(31,35,40,.55)")):
        c = Card(1200, 150, f"{plain}{italic}", light=(0.1, -0.5), rx=40)
        c.text(4, 44, kicker.upper(), "mono", 14, ink3, spacing=".14em")
        c.runs(0, 116, [(plain, "serif", ink), (italic, "serif-i", ink3)], 68, delay=.08)
        svg = re.sub(r'<g clip-path="url\(#card\)">.*?</g>\s*<rect x="\.5"[^>]*/>', "", c.svg(), flags=re.S)
        (OUT / f"{file}{suffix}.svg").write_text(svg)


def about():
    c = Card(1200, 470, "About Yash Sawarkar", light=(0.15, 0.1))
    c.text(64, 92, "ABOUT", "mono", 14, INK3, spacing=".14em")
    lines = wrap("I take products from a client's idea to production.", "serif", 52, 1060)
    for i, ln in enumerate(lines):
        c.text(62, 156 + i * 56, ln, "serif", 52, INK, delay=.08)
    y = 156 + len(lines) * 56 - 10
    for i, ln in enumerate(wrap("Full Stack Engineer at Nimap Infotech LLP for 2 years: APIs and Payments, Web and Mobile "
                                "Apps, Cloud and CI/CD, and AI that earns its place.", "sans", 21, 1060)):
        c.text(64, y + i * 32, ln, "sans", 21, INK2, delay=.2)
    stats = [("77%", "Cloud Costs Cut", "moving production to ARM"),
             ("8", "Scoring Rubrics", "judged by Gemini, automated"),
             ("5 · 11", "Apps · Shared Packages", "one typed Monorepo"),
             ("84", "Issues Fixed", "before shipping, by review")]
    tw, gap, ty = (1200 - 128 - 3 * 16) / 4, 16, 290
    for i, (big, label, sub) in enumerate(stats):
        x = 64 + i * (tw + gap)
        d = .35 + i * .08
        c.glass(x, ty, tw, 132, delay=d)
        c.text(x + 24, ty + 62, big, "serif", 50, INK, delay=d)
        c.text(x + 24, ty + 92, label, "sans-b", 16, INK, delay=d)
        c.text(x + 24, ty + 114, sub, "sans", 14.5, INK3, delay=d)
    c.save("about.svg")


PRODUCTS = [
    ("vayu", "Vayu", "vayu.theyashsawarkar.dev", ("Open Source", BLUE), "since Jun 2026",
     ["A Keyboard-Driven Linux Desktop of 37 Open-Source Tools, each with its own repo, website and release.",
      "One command rebuilds it on any machine.",
      "MCP Servers let AI Agents read mail, drive a real browser and use the phone, asking before anything risky."]),
    ("sarathi", "Sārathi", "sarathi.theyashsawarkar.dev", ("Open Source", BLUE), "v0.3",
     ["An AI Life Planner: plans each day from goals, calendar and feedback, and re-plans every night.",
      "Chat and voice, an Android app with widgets, two-way Google Calendar sync.",
      "Money, training and habits; its AI falls back across models under a daily cost cap."]),
    ("sambandh", "Sambandh", "sambandh.app", ("Live", GREEN), "since Dec 2026",
     ["A Link-Building Service with its own software: finds the right sites, runs the outreach, keeps every link live.",
      "Serverless from day one: S3 and CloudFront, an API on Cloudflare Workers and D1."]),
]


def products():
    for key, name, site, (state, colour), meta, points in PRODUCTS:
        W = 1200
        tx, tw = 648, W - 648 - 56
        # lay the text out first: the card grows to fit it
        bl, y = [], 190
        for p in points:
            ls = wrap(p, "sans", 18, tw - 22)
            bl.append((y, ls))
            y += len(ls) * 27 + 12
        pill_y = y + 14
        H = max(440, pill_y + 44 + 48)
        c = Card(W, H, f"{name}: {points[0]}", light=(0.95, 0.1))
        # the site's screenshot as a floating window
        sx, sw = 40, 560
        sh = round(sw * 627 / 1200)
        top = (H - sh) / 2
        clip = c.uid("shot")
        c.defs.append(f'<clipPath id="{clip}"><rect x="{sx}" y="{top:.0f}" width="{sw}" height="{sh}" rx="22"/></clipPath>')
        img = base64.b64encode((ART / f"{key}-shot.jpg").read_bytes()).decode()
        c.raw(f'<g class="in"><image x="{sx}" y="{top:.0f}" width="{sw}" height="{sh}" clip-path="url(#{clip})" '
              f'preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{img}"/>'
              f'<rect x="{sx + .5}" y="{top + .5:.0f}" width="{sw - 1}" height="{sh - 1}" rx="21.5" fill="none" stroke="#fff" stroke-opacity=".16"/></g>')
        if key == "vayu":  # its logo is the wordmark itself
            c.raw(f'<g class="in" style="animation-delay:.1s">{logo(key, tx - 6, 40, 150, key, 60)}</g>')
        else:
            c.raw(f'<g class="in" style="animation-delay:.1s">{logo(key, tx, 46, 48, key)}</g>')
            c.text(tx + 62, 86, name, "serif", 50, INK, delay=.1)
        x = tx
        x += c.pill(x, 118, state, face="sans-m", px=14, h=30, dot=colour, pad=13, delay=.2) + 8
        c.pill(x, 118, meta, px=13, h=30, ink=INK3, pad=13, delay=.2)
        for i, (by, ls) in enumerate(bl):
            c.raw(f'<circle class="in" style="animation-delay:{.3 + i * .06:.2f}s" cx="{tx + 4}" cy="{by - 6}" r="3" fill="{INK3}"/>')
            for j, ln in enumerate(ls):
                c.text(tx + 20, by + j * 27, ln, "sans", 18, INK2, delay=.3 + i * .06)
        # the address, as the site's near-white pill
        aw = 20 + 18 + 10 + width(site, "mono", 15) + 12 + 16 + 18
        c.raw(f'<rect class="in" style="animation-delay:.5s" x="{tx}" y="{pill_y}" width="{aw:.1f}" height="44" rx="22" fill="{INK}"/>')
        c.raw(f'<g class="in" style="animation-delay:.5s">{icon("globe", tx + 18, pill_y + 13, 18, "#000")}'
              f'{icon("arrow", tx + aw - 34, pill_y + 13, 18, "#000")}</g>')
        c.text(tx + 46, pill_y + 27.5, site, "mono", 15, "#000", delay=.5)
        c.save(f"product-{key}.svg")


TOOLS = [
    ("sutradhar", "Browser · MCP", "Lets any AI Agent use your real browser through one extension. Payments and passwords stay yours."),
    ("dvarapala", "Root · Approvals", "Agents ask for root commands; only the ones you approve run, each with its reason."),
    ("ekatva", "Phone · Laptop", "Your phone and laptop as one device: pair by QR, near or far, end-to-end encrypted."),
    ("narada", "Mail · Chat · MCP", "Gmail, Google Chat and WhatsApp in the terminal; agents read, draft and send with your OK."),
    ("darshan", "Docs · Terminal", "PDFs, images and Markdown in the terminal, with a line back to the agent that opened them."),
    ("vishvakarma", "Skills · Agents", "Skills and tools for every AI Agent on your machine: Claude Code, Codex, opencode, Gemini CLI."),
]


def tools():
    for key, tag, desc in TOOLS:
        W, H = 590, 250
        c = Card(W, H, f"{key}: {desc}", light=(0.9, 0.0), rx=36)
        c.raw(f'<g class="in">{logo(key, 34, 34, 64, key)}</g>')
        c.text(116, 76, key, "serif", 40, INK, delay=.08)
        c.text(118, 102, tag.upper(), "mono", 12.5, INK3, spacing=".12em", delay=.12)
        for j, ln in enumerate(wrap(desc, "sans", 18, W - 68)):
            c.text(34, 150 + j * 27, ln, "sans", 18, INK2, delay=.2)
        c.raw(f'<g class="in" style="animation-delay:.3s">{icon("arrow", W - 54, 38, 20, INK3)}</g>')
        c.save(f"tool-{key}.svg")


STACK = [
    ("Languages", ["TypeScript", "JavaScript", "SQL", "Go", "Python", "C++", "Dart"]),
    ("Backend", ["Node.js", "Express", "REST APIs", "GraphQL", "gRPC", "tRPC"]),
    ("Frontend", ["React", "Next.js", "TanStack Router", "Tailwind CSS", "Sass/SCSS", "Vite"]),
    ("Mobile", ["React Native", "Expo", "Flutter"]),
    ("Databases", ["PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Cassandra", "BigQuery", "pgvector",
                   "Pinecone", "Supabase", "Neon", "Firebase"]),
    ("ORMs and ODMs", ["Prisma", "Sequelize", "Drizzle ORM", "Mongoose"]),
    ("Cloud and DevOps", ["AWS", "GCP", "Docker", "GitHub Actions", "Nginx", "Caddy", "Cloudflare"]),
    ("Observability", ["Sentry", "Prometheus", "Grafana", "SigNoz"]),
    ("AI", ["LangChain", "LangGraph", "LangSmith", "LangServe", "Gemini API", "Claude API", "OpenRouter",
            "Embeddings and RAG", "MCP Servers"]),
    ("Practices", ["TDD", "AI-Driven Development", "Event-Driven Design", "Security Reviews"]),
    ("Learning", ["Kubernetes", "Rust"]),
]


def stack():
    W, LX, CX, RW = 1200, 64, 300, 1200 - 300 - 56
    rows, y = [], 64
    for label, items in STACK:  # lay out first to know the height
        lines, x, line = [], 0, []
        for it in items:
            w = width(it, "mono", 15) + 30
            if line and x + w > RW:
                lines.append(line)
                line, x = [], 0
            line.append((x, it))
            x += w + 10
        lines.append(line)
        rows.append((label, lines, y))
        y += len(lines) * 44 + 18
    c = Card(W, y + 46, "Stack", light=(0.85, 0.05))
    for i, (label, lines, ry) in enumerate(rows):
        d = .05 + i * .04
        if i:
            c.raw(f'<line class="in" style="animation-delay:{d:.2f}s" x1="{LX}" x2="{W - 56}" y1="{ry - 9}" y2="{ry - 9}" stroke="#fff" stroke-opacity=".07"/>')
        c.text(LX, ry + 23, label, "sans-b", 16, INK if label != "Learning" else INK3, delay=d)
        for li, line in enumerate(lines):
            for x, it in line:
                c.pill(CX + x, ry + li * 44, it, dashed=label == "Learning",
                       ink=INK2 if label != "Learning" else INK3, delay=d)
    c.save("stack.svg")


BOOKS = [
    ("aws-understood", "AWS,", "Understood.", "A MENTAL MODEL", ("Finished", GREEN),
     "How the pieces fit together, in 45 diagrams, concept first."),
    ("kubernetes-hands-on", "Kubernetes,", "Hands-On.", "A LAB BOOK", ("In Progress", YELLOW),
     "From a ten-minute lab to a real app running in a cluster."),
]


def writing():
    for key, t1, t2, kicker, (state, colour), line in BOOKS:
        W, H = 590, 330
        c = Card(W, H, f"{t1} {t2} {line}", light=(0.9, 0.0), rx=36)
        # the real cover, as a book standing on the card: rounded, a lit edge, a soft shadow
        cw, ch, cx, cy = 172, 258, 34, 36
        clip = c.uid("cov")
        sh = c.uid("sh")
        c.defs.append(f'<clipPath id="{clip}"><rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="12"/></clipPath>'
                      f'<filter id="{sh}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="14"/></filter>')
        img = base64.b64encode((ART / f"{key}-cover.jpg").read_bytes()).decode()
        c.raw(f'<g class="in"><rect x="{cx + 8}" y="{cy + 18}" width="{cw - 16}" height="{ch - 10}" rx="12" fill="#000" opacity=".8" filter="url(#{sh})"/>'
              f'<image x="{cx}" y="{cy}" width="{cw}" height="{ch}" clip-path="url(#{clip})" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{img}"/>'
              f'<rect x="{cx + .5}" y="{cy + .5}" width="{cw - 1}" height="{ch - 1}" rx="11.5" fill="none" stroke="#fff" stroke-opacity=".16"/>'
              f'<rect x="{cx + 5}" y="{cy + 1}" width="1.5" height="{ch - 2}" fill="#fff" opacity=".10"/></g>')
        tx = cx + cw + 30
        c.text(tx, 66, kicker, "mono", 12.5, INK3, spacing=".14em", delay=.08)
        c.text(tx - 2, 116, t1, "serif", 44, INK, delay=.12)
        c.text(tx - 2, 160, t2, "serif-i", 44, INK3, delay=.16)
        for j, ln in enumerate(wrap(line, "sans", 16.5, W - tx - 34)):
            c.text(tx, 198 + j * 24, ln, "sans", 16.5, INK2, delay=.22)
        c.pill(tx, H - 70, state, face="sans-m", px=14, h=32, dot=colour, pad=13, delay=.3)
        c.raw(f'<g class="in" style="animation-delay:.3s">{icon("arrow", W - 54, 34, 20, INK3)}</g>')
        c.save(f"writing-{key}.svg")

    # the blog, in its own look: logo, its line, its address
    W, H = 1200, 260
    c = Card(W, H, "The blog: Things I built, and what broke. blogs.theyashsawarkar.dev", light=(0.85, 1.0))
    c.raw(f'<g class="in">{logo("vanmaya", 56, 54, 56, "vm")}</g>')
    c.text(128, 80, "BLOG", "mono", 13, INK3, spacing=".14em", delay=.05)
    c.text(128, 106, "Engineering notes", "sans-m", 17, INK2, delay=.05)
    c.runs(56, 196, [("Things I built, ", "serif", INK), ("and what broke.", "serif-i", INK3)], 64, delay=.12)
    site = "blogs.theyashsawarkar.dev"
    aw = 20 + 18 + 10 + width(site, "mono", 15) + 12 + 16 + 18
    x = W - 56 - aw
    c.raw(f'<rect class="in" style="animation-delay:.3s" x="{x:.1f}" y="164" width="{aw:.1f}" height="44" rx="22" fill="{INK}"/>')
    c.raw(f'<g class="in" style="animation-delay:.3s">{icon("pen", x + 18, 177, 18, "#000")}{icon("arrow", x + aw - 34, 177, 18, "#000")}</g>')
    c.text(x + 46, 191.5, site, "mono", 15, "#000", delay=.3)
    c.save("writing-blog.svg")


def hello():
    c = Card(1200, 260, "Say hello: theyashsawarkar@gmail.com", light=(0.5, 1.1))
    c.runs(600, 120, [("Have something to build? ", "serif", INK), ("Say hello.", "serif-i", INK3)], 54, anchor="middle", delay=.05)
    mail = "theyashsawarkar@gmail.com"
    w = 22 + 20 + 12 + width(mail, "mono", 17) + 24
    x = (1200 - w) / 2
    c.raw(f'<rect class="in" style="animation-delay:.25s" x="{x:.1f}" y="160" width="{w:.1f}" height="52" rx="26" fill="{INK}"/>')
    c.raw(f'<g class="in" style="animation-delay:.25s">{icon("mail", x + 22, 176, 20, "#000")}</g>')
    c.text(x + 54, 192, mail, "mono", 17, "#000", delay=.25)
    c.save("hello.svg")


if __name__ == "__main__":
    for old in OUT.glob("*.svg"):
        old.unlink()
    header()
    dock()
    section("h-products", "Products", "Things I ", "build and run")
    section("h-tools", "Tools for AI Agents", "Agents that ", "ask first")
    section("h-stack", "Stack", "What I ", "work with")
    section("h-writing", "Writing", "Books and ", "notes")
    about()
    products()
    tools()
    stack()
    writing()
    hello()
    for f in sorted(OUT.glob("*.svg")):
        print(f"{f.stat().st_size // 1024:4d} KB  {f.name}")
