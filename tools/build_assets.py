"""Builds the SVG images used by README.md.

Usage:
    pip install fonttools
    python tools/build_assets.py --fonts <dir with ShipporiMincho-{Regular,Medium,SemiBold}.ttf>

Shippori Mincho is distributed under the SIL Open Font License. The glyphs are
written into the SVGs as outlines because GitHub serves README images without
web fonts, and the fallback serif differs on every OS.
"""

import argparse
import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent.parent / "assets"

RED = "#c63720"
GOLD = "#e5b871"
PAPER = "#f8f5ed"
INK = "#171814"
NIGHT = "#151716"

THEMES = {
    "light": {"fg": INK, "sub": "#5b5c54", "hair": "#22231b", "hair_op": 0.25},
    "dark": {"fg": "#f1eee6", "sub": "#a9a79f", "hair": "#f8f5ed", "hair_op": 0.22},
}

SANS = "Arial,Helvetica,sans-serif"


class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.cmap = self.font.getBestCmap()
        self.glyphs = self.font.getGlyphSet()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]
        self.vert = self._vertical_forms()

    def _vertical_forms(self):
        gsub = self.font["GSUB"].table
        forms = {}
        for record in gsub.FeatureList.FeatureRecord:
            if record.FeatureTag != "vert":
                continue
            for index in record.Feature.LookupListIndex:
                for sub in gsub.LookupList.Lookup[index].SubTable:
                    sub = getattr(sub, "ExtSubTable", sub)
                    forms.update(getattr(sub, "mapping", {}))
        return forms

    def _path(self, name):
        pen = SVGPathPen(self.glyphs)
        self.glyphs[name].draw(pen)
        return pen.getCommands()

    def line(self, text, x, y, size, fill, spacing=0.0, anchor="start", opacity=None):
        """Horizontal text as one <path>. spacing is in em."""
        scale = size / self.upm
        pen_x = 0.0
        parts = []
        for ch in text:
            name = self.cmap.get(ord(ch))
            if name is None:
                raise ValueError(f"no glyph for {ch!r}")
            d = self._path(name)
            if d:
                parts.append(f'<path transform="translate({pen_x:.1f} 0)" d="{d}"/>')
            pen_x += self.hmtx[name][0] + spacing * self.upm
        width = (pen_x - spacing * self.upm) * scale
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        op = f' opacity="{opacity}"' if opacity is not None else ""
        return (
            f'<g fill="{fill}"{op} transform="translate({x:.1f} {y:.1f}) scale({scale:.5f} {-scale:.5f})">'
            + "".join(parts)
            + "</g>"
        )

    def column(self, text, x, y, size, fill, pitch=1.08):
        """Vertical text. (x, y) is the top centre of the first cell."""
        scale = size / self.upm
        parts = []
        for i, ch in enumerate(text):
            name = self.cmap[ord(ch)]
            name = self.vert.get(name, name)
            d = self._path(name)
            if not d:
                continue
            top = i * pitch * self.upm
            # 全角の字は幅 1em の枠の中央に置く
            parts.append(f'<path transform="translate({-self.upm / 2:.0f} {-(top + self.upm * 0.88):.0f})" d="{d}"/>')
        return (
            f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({scale:.5f} {-scale:.5f})">'
            + "".join(parts)
            + "</g>"
        )


def sans(text, x, y, size, fill, weight=400, spacing=0, anchor="start", opacity=1, style=""):
    extra = f' font-style="{style}"' if style else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" font-weight="{weight}" '
        f'letter-spacing="{spacing}" text-anchor="{anchor}" fill="{fill}" opacity="{opacity}"{extra}>{text}</text>'
    )


def ridge(rng, width, base, amp, steps=140, jag=0.35):
    """One mountain silhouette as an SVG path closed at the bottom."""
    phases = [(rng.uniform(0.6, 1.6), rng.uniform(0, 6.28), 1.0), (rng.uniform(2.2, 4.2), rng.uniform(0, 6.28), 0.45),
              (rng.uniform(6, 11), rng.uniform(0, 6.28), 0.18)]
    pts = []
    walk = 0.0
    for i in range(steps + 1):
        t = i / steps
        walk += rng.uniform(-1, 1) * jag
        walk *= 0.9
        h = sum(a * math.sin(f * t * 6.28 + p) for f, p, a in phases)
        pts.append((t * width, base - amp * (0.55 + 0.45 * h) - amp * 0.12 * walk))
    d = f"M0 {pts[0][1]:.1f}" + "".join(f"L{x:.1f} {y:.1f}" for x, y in pts)
    return d


def hero(faces, theme):
    w, h = 1200, 600
    dark = theme == "dark"
    bg = NIGHT if dark else PAPER
    fg = THEMES[theme]["fg"]
    sub = THEMES[theme]["sub"]
    ink = "#b9c2c4" if dark else INK
    rng = random.Random(11)

    layers = []
    for base, amp, top_op, blur in ((470, 120, 0.16, 2.2), (520, 150, 0.42, 1.0), (585, 150, 0.9, 0)):
        d = ridge(rng, w * 0.8, base, amp)
        op = top_op * (0.42 if dark else 1.0)
        layers.append((d, op, blur, base))

    birds = []
    for bx, by, s in ((610, 118, 1.0), (636, 104, 0.8), (662, 124, 0.9), (690, 96, 0.7), (704, 132, 0.75), (586, 150, 0.6)):
        birds.append(
            f'<path d="M{bx - 9 * s:.1f} {by:.1f}q{4.5 * s:.1f} {-6 * s:.1f} {9 * s:.1f} 0q{4.5 * s:.1f} {-6 * s:.1f} {9 * s:.1f} 0" '
            f'fill="none" stroke="{fg}" stroke-width="{1.6 * s:.2f}" stroke-linecap="round"/>'
        )

    splatter = []
    for _ in range(46):
        a = rng.uniform(2.4, 4.2)
        r = rng.uniform(170, 330)
        cx, cy = 400 + r * math.cos(a), 300 + r * math.sin(a) * 0.9
        if cx < 20 or cy > 430:
            continue
        splatter.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rng.uniform(0.6, 3.2):.1f}"/>')

    med, semi = faces["Medium"], faces["SemiBold"]
    mountain_svg = ""
    for i, (d, op, blur, base) in enumerate(layers):
        f = f' filter="url(#blur{i})"' if blur else ' filter="url(#rough)"'
        mountain_svg += f'<path d="{d}L{w * 0.8:.0f} {h}L0 {h}Z" fill="url(#wash{i})"{f}/>'

    defs = "".join(
        f'<linearGradient id="wash{i}" gradientUnits="userSpaceOnUse" x1="0" y1="{base - 200}" x2="0" y2="{h}">'
        f'<stop offset="0" stop-color="{ink}" stop-opacity="{op}"/><stop offset=".55" stop-color="{ink}" stop-opacity="{op * 0.55:.2f}"/>'
        f'<stop offset="1" stop-color="{ink}" stop-opacity="0"/></linearGradient>'
        + (f'<filter id="blur{i}"><feGaussianBlur stdDeviation="{blur}"/></filter>' if blur else "")
        for i, (d, op, blur, base) in enumerate(layers)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Kaito Kobayashi — Software Engineer, CS undergrad at Waseda University">
<defs>
{defs}
<filter id="rough" x="-2%" y="-10%" width="104%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.035 0.09" numOctaves="3" seed="7"/><feDisplacementMap in="SourceGraphic" scale="14"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 {0.95 if dark else 0.1}  0 0 0 0 {0.95 if dark else 0.1}  0 0 0 0 {0.9 if dark else 0.08}  0 0 0 {0.05 if dark else 0.09} 0"/></filter>
<filter id="sunGrain" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="9" result="n"/><feColorMatrix in="n" values="0 0 0 0 0.35  0 0 0 0 0.05  0 0 0 0 0.02  0 0 0 0.35 0" result="g"/><feComposite in="g" in2="SourceGraphic" operator="in" result="gi"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="gi"/></feMerge></filter>
<radialGradient id="sun" cx=".4" cy=".35" r=".75"><stop offset="0" stop-color="#e2452a"/><stop offset="1" stop-color="{RED}"/></radialGradient>
<linearGradient id="hazeFade" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0"><stop offset=".5" stop-color="#fff"/><stop offset=".74" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="haze" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#hazeFade)"/></mask>
<clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="{bg}"/>
<circle cx="430" cy="270" r="168" fill="url(#sun)" filter="url(#sunGrain)"><animate attributeName="cy" values="290;270" dur="2.4s" fill="freeze" calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/></circle>
<g>{"".join(birds)}<animateTransform attributeName="transform" type="translate" values="0 0;26 -10;0 0" dur="16s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" keyTimes="0;.5;1"/></g>
<g fill="{fg}" opacity=".5">{"".join(splatter)}</g>
<g mask="url(#haze)">{mountain_svg}</g>
<rect width="{w}" height="{h}" filter="url(#grain)"/>
{med.line("Kaito Kobayashi", 84, 86, 30, fg, spacing=0.02)}
{sans("SOFTWARE ENGINEER", 84, 116, 11, sub, 700, 3)}
{sans("Fig. 00", 84, 566, 13, sub, 400, 1, style="italic").replace(SANS, "Georgia,'Times New Roman',serif")}
{semi.column("鍵盤を、", 1052, 92, 78, fg)}
{semi.column("二つ弾く。", 950, 176, 78, fg)}
<g transform="translate(1126 96) rotate(90)">{sans("CODE &amp; PIANO  —  WASEDA UNIVERSITY, TOKYO", 0, 4, 11, sub, 700, 3)}</g>
<g transform="translate(1034 452)"><rect width="38" height="38" rx="5" fill="{RED}" filter="url(#sunGrain)"/><path d="M11 9v20M11 20l9-11M14.5 17l7 12M24 9v20M24 20l6-11M26.3 17l5 12" stroke="{PAPER}" stroke-width="2.2" fill="none" stroke-linecap="square"/></g>
{sans("SCROLL", 1116, 566, 10, sub, 700, 3, anchor="end")}
<line x1="1128" y1="520" x2="1128" y2="570" stroke="{RED}" stroke-width="1.2"><animate attributeName="y2" values="520;570;570" keyTimes="0;.6;1" dur="2.6s" repeatCount="indefinite"/></line>
</g>
</svg>
'''


# Arial Bold の大文字の送り幅（1000 分率）。見出しの英字の右に続く字の位置を決めるのに使う
ARIAL_BOLD_CAPS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ ", (
    722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944,
    667, 667, 611, 278)))


def label(faces, theme, en, ja, index):
    w, h = 1200, 92
    t = THEMES[theme]
    size, spacing = 19, 3.4
    en_w = sum(ARIAL_BOLD_CAPS[c] * size / 1000 + spacing for c in en)
    x = 34 + en_w + 14
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{en}">
<circle cx="9" cy="40" r="8" fill="{RED}"/>
{sans(en, 34, 47, size, t["fg"], 700, spacing)}
{sans("/", x, 48, 21, t["sub"], 400, 0)}
{faces["Medium"].line(ja, x + 26, 48, 23, t["fg"], spacing=0.12)}
{sans(index, w, 46, 15, t["sub"], 700, 3, anchor="end")}
<line x1="0" y1="90" x2="{w}" y2="90" stroke="{t["hair"]}" stroke-opacity="{t["hair_op"]}" stroke-width="1.4"/>
</svg>
'''


EXPERIENCE = [
    ("2025.01 –", "Nagase (Toshin)", "Software Engineer → Technical Lead → Co-Head of Engineering (2026.04 –)"),
    ("2026.08 – 2026.10", "Mercari (Merpay)", "Software Engineer Intern — Payment Platform, Balance Team"),
    ("2026.06", "CyberAgent", "CA Tech Job — ABEMA Monetize Platform"),
    ("2026.03", "Sansan", "Software Engineer Intern — Sansan Data Hub"),
    ("2025.06 – 2025.10", "Euxir", "Freelance Software Engineer (Go / MySQL)"),
]


def experience(faces, theme):
    w, row = 1200, 128
    h = row * len(EXPERIENCE)
    t = THEMES[theme]
    med = faces["Medium"]
    out = []
    for i, (when, where, what) in enumerate(EXPERIENCE):
        y = i * row
        out.append(sans(when, 0, y + 54, 16, t["fg"], 700, 2.6))
        out.append(med.line(where, 330, y + 58, 34, t["fg"], spacing=0.02))
        out.append(sans(what.replace("&", "&amp;"), 330, y + 94, 18, t["sub"], 400, 0.4))
        if i < len(EXPERIENCE) - 1:
            out.append(f'<line x1="330" y1="{y + row}" x2="{w}" y2="{y + row}" stroke="{t["hair"]}" stroke-opacity="{t["hair_op"]}" stroke-width="1.4"/>')
    body = "\n".join(out)
    alt = "; ".join(f"{a} {b}" for a, b, _ in EXPERIENCE)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{alt}">\n{body}\n</svg>\n'


STACK = [
    ("LANGUAGES", "Go · Ruby · TypeScript"),
    ("FRAMEWORKS", "Rails · React · Next.js"),
    ("DATA", "PostgreSQL · MySQL · Spanner"),
    ("CLOUD", "AWS · Google Cloud · Azure"),
    ("PLATFORM", "Terraform · Docker · Git · GitHub"),
    ("OBSERVABILITY", "Grafana · OpenTelemetry · k6"),
]


def stack(faces):
    w, h = 1200, 500
    rng = random.Random(5)
    med = faces["Medium"]
    cx, cy, r = 300, 250, 178
    dots = []
    n = 900
    tilt = 0.5
    for i in range(n):
        # フィボナッチ格子で球面に点を並べ、手前ほど大きく明るくする
        z = 1 - 2 * (i + 0.5) / n
        rad = math.sqrt(1 - z * z)
        th = i * 2.399963
        x3, y3, z3 = rad * math.cos(th), z, rad * math.sin(th)
        y2 = y3 * math.cos(tilt) - z3 * math.sin(tilt)
        z2 = y3 * math.sin(tilt) + z3 * math.cos(tilt)
        depth = (z2 + 1) / 2
        if depth < 0.12:
            continue
        size = 0.5 + 1.9 * depth * rng.uniform(0.6, 1.2)
        color = GOLD if rng.random() < 0.82 else "#f8f5ed"
        tw = ""
        if rng.random() < 0.08:
            tw = f'<animate attributeName="opacity" values="{0.25 + 0.7 * depth:.2f};.1;{0.25 + 0.7 * depth:.2f}" dur="{rng.uniform(2.5, 6):.1f}s" begin="{rng.uniform(0, 4):.1f}s" repeatCount="indefinite"/>'
        dots.append(
            f'<circle cx="{cx + x3 * r:.1f}" cy="{cy + y2 * r:.1f}" r="{size:.2f}" fill="{color}" opacity="{0.25 + 0.7 * depth:.2f}">{tw}</circle>'
            if tw
            else f'<circle cx="{cx + x3 * r:.1f}" cy="{cy + y2 * r:.1f}" r="{size:.2f}" fill="{color}" opacity="{0.25 + 0.7 * depth:.2f}"/>'
        )
    rows = []
    for i, (k, v) in enumerate(STACK):
        y = 100 + i * 62
        rows.append(sans(k, 580, y, 11, GOLD, 700, 2.8))
        rows.append(med.line(v, 760, y + 6, 22, "#f1eee6", spacing=0.02))
        if i < len(STACK) - 1:
            rows.append(f'<line x1="580" y1="{y + 30}" x2="1128" y2="{y + 30}" stroke="#f8f5ed" stroke-opacity=".16"/>')
    alt = "; ".join(f"{k.title()}: {v}" for k, v in STACK)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{alt}">
<rect width="{w}" height="{h}" rx="14" fill="{NIGHT}"/>
<g>{"".join(dots)}</g>
<text x="72" y="456" font-family="Georgia,'Times New Roman',serif" font-style="italic" font-size="14" letter-spacing="1" fill="{GOLD}">Fig. 01</text>
{"".join(rows)}
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fonts", required=True)
    args = parser.parse_args()
    faces = {w: Face(f"{args.fonts}/ShipporiMincho-{w}.ttf") for w in ("Regular", "Medium", "SemiBold")}

    OUT.mkdir(exist_ok=True)
    sections = [("about", "ABOUT", "自己紹介"), ("experience", "EXPERIENCE", "経歴"), ("writing", "WRITING", "執筆"),
                ("stack", "TECH STACK", "技術"), ("places", "PLACES", "旅"), ("contact", "CONTACT", "連絡先")]
    for theme in THEMES:
        (OUT / f"hero-{theme}.svg").write_text(hero(faces, theme))
        (OUT / f"experience-{theme}.svg").write_text(experience(faces, theme))
        for i, (slug, en, ja) in enumerate(sections, 1):
            (OUT / f"label-{slug}-{theme}.svg").write_text(label(faces, theme, en, ja, f"{i:02d} / {len(sections):02d}"))
    (OUT / "stack.svg").write_text(stack(faces))


if __name__ == "__main__":
    main()
