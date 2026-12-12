"""PENTO DINOS — the illustrated dinosaur park.

Draws one high-resolution painted map (2400 x 1400) with seven environments,
places all 150 animals inside their own environment, and writes the park data
the app reads (assets/park/dino-park.webp, dino-park-mini.webp, park-data.js).

    python3 tools/make-park.py
"""
from __future__ import annotations

import io
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dinos_all import SPECS          # noqa: E402

W, H = 2400, 1400

# key, ja, en, x, y, w, h
ZONES = [
    ("sea", "海", "Sea", 0, 0, 470, 1400),
    ("wetland", "水辺", "Waterside", 470, 880, 470, 520),
    ("forest", "森", "Forest", 470, 0, 760, 880),
    ("plains", "草原", "Plains", 1230, 0, 620, 700),
    ("desert", "砂漠", "Desert", 1850, 0, 550, 560),
    ("volcano", "火山", "Volcano", 1850, 560, 550, 840),
    ("night", "夜", "Night", 940, 700, 910, 700),
]
CAT_ZONE = {"海": "sea", "水辺": "wetland", "森": "forest", "草原": "plains",
            "砂漠": "desert", "火山": "volcano", "夜": "night"}


def rnd(seed):
    return random.Random(seed)


def blob(cx, cy, rx, ry, seed, points=14, jitter=.12):
    r = rnd(seed)
    pts = []
    for i in range(points):
        a = 2 * math.pi * i / points
        k = 1 + r.uniform(-jitter, jitter)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts) + " Z"


def tree(x, y, s, dark, mid, light):
    return (f'<path d="M{x},{y} l{-16*s:.0f},0 l{16*s:.0f},{-30*s:.0f} l{16*s:.0f},{30*s:.0f} z" fill="{mid}"/>'
            f'<path d="M{x},{y-14*s} l{-11*s:.0f},0 l{11*s:.0f},{-21*s:.0f} l{11*s:.0f},{21*s:.0f} z" fill="{light}"/>'
            f'<rect x="{x-2.5*s:.0f}" y="{y-2*s:.0f}" width="{5*s:.0f}" height="{14*s:.0f}" fill="{dark}"/>')


def fern(x, y, s, colour):
    out = []
    for k in range(5):
        a = -2.6 + k * .38
        out.append(f'<path d="M{x},{y} q{math.cos(a)*14*s:.0f},{math.sin(a)*20*s:.0f} {math.cos(a)*20*s:.0f},{math.sin(a)*30*s:.0f}" '
                   f'stroke="{colour}" stroke-width="{3.4*s:.1f}" fill="none" stroke-linecap="round"/>')
    return "".join(out)


def svg():
    s = []
    s.append(f'<defs>'
             f'<linearGradient id="ocean" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f8fa8"/><stop offset="1" stop-color="#14536b"/></linearGradient>'
             f'<linearGradient id="grass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb063"/><stop offset="1" stop-color="#4f8a4a"/></linearGradient>'
             f'<linearGradient id="plain" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8bd6a"/><stop offset="1" stop-color="#b29545"/></linearGradient>'
             f'<linearGradient id="sand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0d79b"/><stop offset="1" stop-color="#d8b06a"/></linearGradient>'
             f'<linearGradient id="rock" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b4a44"/><stop offset="1" stop-color="#33262a"/></linearGradient>'
             f'<linearGradient id="nite" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b4a52"/><stop offset="1" stop-color="#122528"/></linearGradient>'
             f'<radialGradient id="glow"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".55"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient>'
             f'<radialGradient id="vig" cx=".5" cy=".5" r=".72"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#06222b" stop-opacity=".42"/></radialGradient>'
             f'<filter id="soft"><feGaussianBlur stdDeviation="7"/></filter>'
             f'</defs>')
    s.append(f'<rect width="{W}" height="{H}" fill="#1c6d84"/>')
    # ------------------------------------------------------------ sea
    s.append(f'<path d="{blob(180, 700, 520, 760, 3, 18, .05)}" fill="url(#ocean)"/>')
    for i in range(26):
        x, y = 30 + (i * 97) % 420, 40 + (i * 173) % 1320
        s.append(f'<path d="M{x},{y} q22,-9 44,0" stroke="#bfe9f2" stroke-width="3" fill="none" opacity=".35"/>')
    # islands
    for (x, y, r) in [(120, 240, 70), (330, 1120, 54), (240, 640, 40)]:
        s.append(f'<path d="{blob(x, y, r, r*.7, x, 9, .2)}" fill="#d8c48a" opacity=".9"/>')
        s.append(tree(x, y - 6, .8, "#4a3a22", "#3f6b3c", "#5d8f4e"))
    # ------------------------------------------------------------ forest
    s.append(f'<path d="{blob(850, 430, 460, 470, 7, 18, .06)}" fill="url(#grass)"/>')
    s.append(f'<path d="{blob(760, 520, 300, 240, 11, 14, .1)}" fill="#3f7040" opacity=".5"/>')
    r = rnd(21)
    for i in range(120):
        x, y = r.randint(500, 1200), r.randint(70, 830)
        s.append(tree(x, y, r.uniform(.9, 1.9), "#3b2c1c", "#2f6238", "#4f8f45"))
    for i in range(40):
        x, y = r.randint(500, 1200), r.randint(80, 840)
        s.append(fern(x, y, r.uniform(.8, 1.5), "#6aa84f"))
    # ------------------------------------------------------------ plains
    s.append(f'<path d="{blob(1540, 330, 380, 380, 13, 16, .06)}" fill="url(#plain)"/>')
    for i in range(150):
        x, y = r.randint(1250, 1830), r.randint(40, 660)
        s.append(f'<path d="M{x},{y} q4,-22 10,-30 q-2,18 2,30 z" fill="#8e7a2f" opacity=".5"/>')
    # river through the plains into the wetland
    s.append('<path d="M1770,40 C1690,240 1600,380 1520,520 C1440,660 1380,760 1330,880" stroke="#57b4c8" stroke-width="46" fill="none" stroke-linecap="round" opacity=".9"/>')
    s.append('<path d="M1770,40 C1690,240 1600,380 1520,520 C1440,660 1380,760 1330,880" stroke="#a8e2ec" stroke-width="14" fill="none" stroke-linecap="round" opacity=".55"/>')
    # ------------------------------------------------------------ desert
    s.append(f'<path d="{blob(2130, 270, 320, 300, 17, 16, .07)}" fill="url(#sand)"/>')
    for i in range(9):
        x, y = r.randint(1880, 2360), r.randint(60, 500)
        s.append(f'<path d="M{x},{y} q60,-30 120,0" stroke="#c49b58" stroke-width="6" fill="none" opacity=".55"/>')
    for i in range(12):
        x, y = r.randint(1880, 2360), r.randint(80, 520)
        s.append(f'<path d="M{x},{y} l-10,0 l10,-18 l10,18 z" fill="#b08a52" opacity=".8"/>')
    # ------------------------------------------------------------ volcano
    s.append(f'<path d="{blob(2130, 980, 330, 420, 19, 16, .05)}" fill="url(#rock)"/>')
    s.append(f'<path d="M2000,1180 L2130,900 L2260,1180 z" fill="#4a3630"/>')
    s.append(f'<path d="M2120,905 q16,34 -4,66 q-14,-30 4,-66 z" fill="#ff8a2e"/>')
    s.append('<path d="M2100,970 C2060,1050 2030,1120 2000,1180" stroke="#ff6a2a" stroke-width="10" fill="none" opacity=".8"/>')
    for i in range(7):
        s.append(f'<circle cx="{2130+r.randint(-30,30)}" cy="{860-i*26}" r="{12+i*8}" fill="#6b5858" opacity="{.30-i*.03:.2f}"/>')
    for i in range(26):
        x, y = r.randint(1880, 2360), r.randint(600, 1360)
        s.append(f'<path d="M{x},{y} l-8,0 l8,-14 l8,14 z" fill="#241a1c" opacity=".8"/>')
    # ------------------------------------------------------------ wetland
    s.append(f'<path d="{blob(700, 1150, 260, 240, 23, 16, .08)}" fill="#4f9fae"/>')
    s.append(f'<path d="{blob(700, 1150, 210, 190, 29, 16, .1)}" fill="#6fc0cd" opacity=".75"/>')
    for i in range(18):
        x, y = r.randint(500, 900), r.randint(960, 1340)
        s.append(f'<path d="M{x},{y} q-6,-34 4,-48" stroke="#2f6f52" stroke-width="4" fill="none" opacity=".8"/>')
    for i in range(30):
        x, y = r.randint(500, 900), r.randint(940, 1360)
        s.append(f'<path d="M{x},{y} q30,-8 60,0" stroke="#cdf1f5" stroke-width="3" fill="none" opacity=".5"/>')
    # ------------------------------------------------------------ night forest
    s.append(f'<path d="{blob(1400, 1060, 470, 340, 31, 16, .06)}" fill="url(#nite)"/>')
    s.append(f'<circle cx="1700" cy="880" r="240" fill="url(#glow)"/>')
    s.append(f'<circle cx="1700" cy="880" r="46" fill="#f7f1cf" opacity=".95"/>')
    for i in range(70):
        x, y = r.randint(960, 1820), r.randint(740, 1370)
        s.append(tree(x, y, r.uniform(1.0, 2.0), "#0c1a1e", "#16302f", "#1f4240"))
    for i in range(50):
        x, y = r.randint(980, 1800), r.randint(760, 1360)
        s.append(f'<circle cx="{x}" cy="{y}" r="{r.uniform(1.6, 3.4):.1f}" fill="#ffe9a8" opacity="{r.uniform(.25, .8):.2f}"/>')
    # ------------------------------------------------------------ paths and bones
    s.append('<path d="M520,700 C700,640 900,660 1050,760 C1200,860 1260,900 1330,880" stroke="#c8ab74" stroke-width="26" fill="none" opacity=".5" stroke-dasharray="3 26" stroke-linecap="round"/>')
    s.append('<path d="M1330,300 C1450,360 1600,420 1830,430" stroke="#c8ab74" stroke-width="26" fill="none" opacity=".45" stroke-dasharray="3 26" stroke-linecap="round"/>')
    for (x, y, rot) in [(1030, 620, 18), (1720, 520, -14), (760, 1290, 8)]:
        s.append(f'<g transform="rotate({rot} {x} {y})" opacity=".7"><path d="M{x-40},{y} h80" stroke="#efe6d0" stroke-width="7"/>'
                 f'<circle cx="{x-46}" cy="{y-6}" r="8" fill="#efe6d0"/><circle cx="{x+46}" cy="{y-6}" r="8" fill="#efe6d0"/>'
                 f'<path d="M{x-30},{y} l-8,16 M{x+30},{y} l8,16" stroke="#efe6d0" stroke-width="6"/></g>')
    # border
    s.append(f'<rect width="{W}" height="{H}" fill="url(#vig)"/>')
    s.append(f'<rect x="6" y="6" width="{W-12}" height="{H-12}" fill="none" stroke="#0c2b34" stroke-width="12" opacity=".5" rx="26"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + "".join(s) + "</svg>")


def spots():
    """One resting place per animal, inside its own environment, spread out."""
    out = {}
    for i, (key, ja, en, x, y, w, h) in enumerate(ZONES):
        members = [s for s in SPECS if CAT_ZONE[s["cat"]] == key]
        r = rnd(1000 + i)
        cols = max(2, round(math.sqrt(len(members) * w / h)))
        rows = math.ceil(len(members) / cols)
        for n, s in enumerate(members):
            cx = n % cols
            cy = n // cols
            px = x + w * (cx + .5) / cols + r.uniform(-w / cols * .18, w / cols * .18)
            py = y + h * (.22 + .62 * (cy + .5) / rows) + r.uniform(-h / rows * .12, h / rows * .12)
            # keep sprites off the extreme edges of the map
            px = min(W - 50, max(50, px))
            py = min(H - 40, max(60, py))
            scale = 0.62 + min(0.55, math.log10(max(1, s["length"])) * 0.28)
            out[s["id"]] = [round(px), round(py), round(scale, 2)]
    return out


def main():
    from playwright.sync_api import sync_playwright
    (ROOT / "assets/park").mkdir(parents=True, exist_ok=True)
    html = ("<!doctype html><meta charset='utf-8'><style>html,body{margin:0}</style>" + svg())
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        shot = pg.screenshot(full_page=True)
        b.close()
    im = Image.open(io.BytesIO(shot)).convert("RGB")
    im = im.resize((W, H), Image.LANCZOS)
    im.save(ROOT / "assets/park/dino-park.webp", "WEBP", quality=84, method=6)
    im.resize((600, 350), Image.LANCZOS).save(ROOT / "assets/park/dino-park-mini.webp", "WEBP", quality=80, method=6)
    data = {"w": W, "h": H,
            "zones": [{"key": k, "ja": ja, "en": en, "x": x, "y": y, "w": w, "h": h} for k, ja, en, x, y, w, h in ZONES],
            "spots": spots()}
    (ROOT / "park-data.js").write_text("const DINO_PARK=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("park map:", im.size, "spots:", len(data["spots"]))
    per = {}
    for s in SPECS:
        per[s["cat"]] = per.get(s["cat"], 0) + 1
    print("species per environment:", per)


if __name__ == "__main__":
    main()
