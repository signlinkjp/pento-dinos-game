"""PENTO DINOS — original prehistoric-creature art, generated from code.

Every creature is drawn here from primitives (no third-party image), so the
rights are unambiguous, and the puzzle silhouette is rasterised from the very
same drawing: a board is exactly the creature's shape.

    python3 tools/dinos_art.py --ids trex,stegosaurus      # preview a few
    python3 tools/dinos_art.py --all                       # every species
    python3 tools/dinos_art.py --all --sheet out.png       # + contact sheet

Outputs
    assets/dinos/{id}.webp        encyclopedia card, 640x480, environment behind
    assets/cutouts/{id}.webp      transparent park sprite, tight crop
    tools/dino_shapes.json        rasterised silhouettes for data.js
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ------------------------------------------------------------------ palette
PALETTE = {
    "k": "#2f3040", "w": "#f7f1e4", "r": "#d9534a", "o": "#e8862e",
    "y": "#f2c33f", "g": "#4f9d58", "c": "#2aa39b", "b": "#3d7cc9",
    "p": "#e87fa2", "v": "#8a6cbb", "n": "#8b5e3c", "u": "#8e99a6",
    "s": "#bfe3ef", "d": "#225f4a", "t": "#d9c49b", "x": "#a83a32",
    "i": "#cfe4ae", "m": "#5f4677",
}
OUT = "#2a2430"
GROUND = 268
LW = 6.0          # outline thickness (half stays visible)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    ra, ga, ba = hex_rgb(a)
    rb, gb, bb = hex_rgb(b)
    return "#%02x%02x%02x" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def lighten(h, amount):
    return mix(h, "#ffffff", amount)


def darken(h, amount):
    return mix(h, "#000000", amount)


def col(letter):
    return PALETTE.get(letter, "#8e99a6")


# ------------------------------------------------------------------ geometry
def catmull(pts, steps=14):
    if len(pts) == 1:
        return [pts[0]]
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    out.append(pts[-1])
    return out


def resample_widths(pts, widths, n):
    if len(widths) == 1:
        return [widths[0]] * n
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.dist(pts[i - 1], pts[i]))
    total = lens[-1] or 1.0
    out = []
    for k in range(n):
        d = total * k / (n - 1)
        i = 0
        while i < len(lens) - 2 and lens[i + 1] < d:
            i += 1
        seg = (lens[i + 1] - lens[i]) or 1.0
        t = min(1.0, max(0.0, (d - lens[i]) / seg))
        out.append(widths[i] + (widths[i + 1] - widths[i]) * t)
    return out


def tube(pts, widths, steps=14):
    curve = catmull(pts, steps)
    ws = resample_widths(pts, widths, len(curve))
    left, right = [], []
    for i, (x, y) in enumerate(curve):
        if i == 0:
            dx, dy = curve[1][0] - x, curve[1][1] - y
        elif i == len(curve) - 1:
            dx, dy = x - curve[i - 1][0], y - curve[i - 1][1]
        else:
            dx, dy = curve[i + 1][0] - curve[i - 1][0], curve[i + 1][1] - curve[i - 1][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = ws[i] / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    ring = left + right[::-1]
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in ring) + " Z", ring


def tube_path(pts, widths, **kw):
    return tube(pts, widths, **kw)[0]


def leaf_d(x1, y1, x2, y2, width, bend=0.0):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    nx, ny = -dy, dx
    ln = math.hypot(nx, ny) or 1
    nx, ny = nx / ln, ny / ln
    c1 = (mx + nx * width / 2 + bend * dx, my + ny * width / 2 + bend * dy)
    c2 = (mx - nx * width / 2 + bend * dx, my - ny * width / 2 + bend * dy)
    return (f"M{x1:.1f},{y1:.1f} Q{c1[0]:.1f},{c1[1]:.1f} {x2:.1f},{y2:.1f} "
            f"Q{c2[0]:.1f},{c2[1]:.1f} {x1:.1f},{y1:.1f} Z")


def ellipse_d(cx, cy, rx, ry, rot=0):
    a = math.radians(rot)
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def poly_d(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def smooth_d(pts, steps=8):
    """Closed smooth curve through the control points (Catmull-Rom)."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in out) + " Z"


# ------------------------------------------------------------------ creature
class Draw:
    """Collects silhouette parts, fills and detail strokes in paint order."""

    def __init__(self, spec):
        self.spec = spec
        self.parts = []      # (d, fill, layer)  layer: 0 far, 1 normal, 2 top
        self.details = []    # raw svg on top of the fills

    def part(self, d, fill, layer=1):
        self.parts.append((d, fill, layer))

    def detail(self, s):
        self.details.append(s)

    def render(self):
        spec, gid = self.spec, self.spec["id"]
        p = spec["palette"]
        body_c = col(p["body"])
        sil = [d for d, _, _ in self.parts]
        def draw_layer(layer):
            out = "".join(f'<path d="{d}" fill="{OUT}" stroke="{OUT}" stroke-width="{LW}" stroke-linejoin="round"/>'
                          for d, _, lay in self.parts if lay == layer)
            out += "".join(f'<path d="{d}" fill="{fill}"/>' for d, fill, lay in self.parts if lay == layer)
            return out
        fills = draw_layer(0) + draw_layer(1) + draw_layer(2)
        clip = f'<clipPath id="cl{gid}">' + "".join(f'<path d="{d}"/>' for d in sil) + "</clipPath>"
        tex = ""
        if spec.get("texture", "scales") == "scales":
            tex += f'<rect x="0" y="0" width="400" height="300" fill="url(#sc{gid})"/>'
        pat = spec.get("pattern", "none")
        if pat == "stripes":
            tex += f'<rect x="0" y="0" width="400" height="300" fill="url(#st{gid})"/>'
        elif pat == "spots":
            tex += f'<rect x="0" y="0" width="400" height="300" fill="url(#sp{gid})"/>'
        elif pat == "bands":
            tex += f'<rect x="0" y="0" width="400" height="300" fill="url(#sb{gid})"/>'
        body_c2 = body_c
        return (
            f'<defs>'
            f'<linearGradient id="bd{gid}" x1=".1" y1="0" x2=".2" y2="1">'
            f'<stop offset="0" stop-color="{lighten(body_c2, .32)}"/>'
            f'<stop offset=".52" stop-color="{body_c2}"/>'
            f'<stop offset="1" stop-color="{darken(body_c2, .22)}"/></linearGradient>'
            f'<linearGradient id="bl{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{lighten(col(p.get("belly", "t")), .30)}"/>'
            f'<stop offset="1" stop-color="{col(p.get("belly", "t"))}"/></linearGradient>'
            f'<linearGradient id="ac{gid}" x1=".1" y1="0" x2=".2" y2="1">'
            f'<stop offset="0" stop-color="{lighten(col(p.get("accent", p["body"])), .24)}"/>'
            f'<stop offset="1" stop-color="{darken(col(p.get("accent", p["body"])), .14)}"/></linearGradient>'
            f'<pattern id="sc{gid}" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(16)">'
            f'<path d="M0 5 a5 5 0 0 0 10 0" fill="none" stroke="{darken(body_c2, .30)}" stroke-width="1.5" opacity=".22"/></pattern>'
            f'<pattern id="st{gid}" width="27" height="26" patternUnits="userSpaceOnUse" patternTransform="rotate(-7)">'
            f'<rect width="12" height="26" fill="{darken(body_c2, .38)}" opacity=".22"/></pattern>'
            f'<pattern id="sb{gid}" width="30" height="14" patternUnits="userSpaceOnUse">'
            f'<rect width="30" height="6" fill="{darken(body_c2, .42)}" opacity=".18"/></pattern>'
            f'<pattern id="sp{gid}" width="20" height="20" patternUnits="userSpaceOnUse">'
            f'<circle cx="10" cy="10" r="5.2" fill="{darken(col(p.get("accent", p["body"])), .28)}" opacity=".38"/></pattern>'
            f'</defs>'
            + clip + fills +
            f'<g clip-path="url(#cl{gid})">{tex}'
            f'<ellipse cx="{spec["body"][0]-spec["body"][2]*.22:.0f}" cy="{spec["body"][1]-spec["body"][3]*.62:.0f}" rx="{spec["body"][2]*.55:.0f}" ry="{spec["body"][3]*.36:.0f}" fill="#ffffff" opacity=".12"/></g>'
            + "".join(self.details)
        )


def _head(dr, spec, hx, hy, hl, hh, rot=0, jaw=1.0, teeth=True, mouth=True):
    """One merged head outline: brow, snout, jaw and throat, plus face details."""
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux

    def P(fwd, down):
        return (hx + ux * fwd + nx * down, hy + uy * fwd + ny * down)

    if spec.get("beak"):
        top = [P(-hh * .95, -hh * .45), P(-hh * .2, -hh * .9), P(hl * .45, -hh * .38), P(hl, -hh * .12)]
        low = [P(hl * .96, hh * .12), P(hl * .45, hh * .34), P(-hh * .4, hh * .5), P(-hh * .95, hh * .18)]
        dr.part(smooth_d(top + low), f"url(#bd{spec['id']})", 2)
        dr.part(smooth_d([P(-hh * .1, hh * .10), P(hl * .9, hh * .16), P(hl * .9, hh * .30), P(-hh * .1, hh * .34)]),
                f"url(#bl{spec['id']})", 2)
    else:
        top = [P(-hh * .95, -hh * .42), P(-hh * .35, -hh * .95), P(hl * .35, -hh * .52),
               P(hl * .82, -hh * .22), P(hl, -hh * .02)]
        low = [P(hl * .94, hh * .16), P(hl * .55, hh * .30), P(hl * .1, hh * .42),
               P(-hh * .45, hh * .46 * jaw), P(-hh * .95, hh * .20)]
        dr.part(smooth_d(top + low), f"url(#bd{spec['id']})", 2)
        # lower jaw slab
        dr.part(smooth_d([P(-hh * .2, hh * .16), P(hl * .55, hh * .26), P(hl * .92, hh * .18),
                        P(hl * .5, hh * .40 * jaw), P(-hh * .2, hh * .40 * jaw)]), f"url(#bl{spec['id']})", 2)
        if mouth:
            dr.detail(f'<path d="M{P(-hh*.1, hh*.17)[0]:.1f},{P(-hh*.1, hh*.17)[1]:.1f} Q{P(hl*.55, hh*.22)[0]:.1f},{P(hl*.55, hh*.22)[1]:.1f} {P(hl*.93, hh*.16)[0]:.1f},{P(hl*.93, hh*.16)[1]:.1f}" stroke="{OUT}" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
        if teeth:
            for i in range(5):
                f = hl * (.42 + i * .12)
                bx, by = P(f, hh * .20)
                dr.detail(f'<path d="M{bx:.1f},{by:.1f} l3.4,{hh*.19:.1f} l3.2,-{hh*.19:.1f} z" fill="#fffaf0" stroke="{OUT}" stroke-width=".9"/>')
    # nostril + eye + brow
    nx0, ny0 = P(hl * .74, -hh * .16)
    dr.detail(f'<ellipse cx="{nx0:.1f}" cy="{ny0:.1f}" rx="{hh*.08:.1f}" ry="{hh*.055:.1f}" fill="{OUT}" opacity=".65"/>')
    ex, ey = P(hl * .12, -hh * .18)
    eye_r = max(2.8, hh * .155)
    dr.detail(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{eye_r*1.55:.1f}" fill="#fdf6e6" stroke="{OUT}" stroke-width="1.4"/>')
    dr.detail(f'<circle cx="{ex+eye_r*.35:.1f}" cy="{ey:.1f}" r="{eye_r:.1f}" fill="#171622"/>')
    dr.detail(f'<circle cx="{ex+eye_r*.6:.1f}" cy="{ey-eye_r*.4:.1f}" r="{eye_r*.30:.1f}" fill="#ffffff"/>')
    dr.detail(f'<path d="M{ex-eye_r*1.9:.1f},{ey-eye_r*1.6:.1f} Q{ex:.1f},{ey-eye_r*2.6:.1f} {ex+eye_r*1.8:.1f},{ey-eye_r*1.3:.1f}" fill="none" stroke="{OUT}" stroke-width="{max(1.8,eye_r*.45):.1f}" stroke-linecap="round"/>')


def _foot(dr, spec, x, y, w=16, far=False):
    fill = darken(col(spec["palette"]["body"]), .22) if far else f"url(#bd{spec['id']})"
    dr.part(poly_d([(x - w * .55, y - 5), (x + w * .62, y - 5), (x + w * .70, y), (x - w * .62, y)]), fill, 0 if far else 1)
    for k in range(3):
        cx = x + w * (-.38 + .42 * k)
        dr.detail(f'<path d="M{cx:.1f},{y-2:.1f} l2.6,6.6 l2.6,-6.6 z" fill="{OUT}" opacity=".85"/>')


def _leg(dr, spec, hip, thigh, knee, ankle, w, far=False, foot=16, hoof=False):
    fill = darken(col(spec["palette"]["body"]), .22) if far else f"url(#bd{spec['id']})"
    layer = 0 if far else 1
    # thigh mass
    dr.part(ellipse_d(hip[0], hip[1], thigh[0], thigh[1], thigh[2]), fill, layer)
    dr.part(tube_path([hip, knee, ankle], [w * 1.15, w * .82, w * .62]), fill, layer)
    if hoof:
        dr.part(ellipse_d(ankle[0], ankle[1] + 4, w * .70, w * .48), fill, layer)
    else:
        _foot(dr, spec, ankle[0], ankle[1] + 2, foot, far)


# ------------------------------------------------------------------ builders
def biped(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    # far leg
    flg = spec["legs"][1] if len(spec["legs"]) > 1 else spec["legs"][0]
    _leg(dr, spec, (flg["hip"][0] + 12, flg["hip"][1] + 2), (18, 26, -8),
         (flg["hip"][0] + 14, flg["hip"][1] + 30), (flg["hip"][0] - 2, GROUND - 8), flg["thick"] * .78, far=True, foot=flg.get("foot", 16))
    # tail
    dr.part(tube_path([(x, y) for x, y, w in spec["tail"]], [w for x, y, w in spec["tail"]]), f"url(#bd{spec['id']})", 1)
    # body
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    dr.part(ellipse_d(bx + brx * .10, by + bry * .46, brx * .72, bry * .44, brot), f"url(#bl{spec['id']})", 1)
    # neck
    dr.part(tube_path([(x, y) for x, y, w in spec["neck"]], [w for x, y, w in spec["neck"]]), f"url(#bd{spec['id']})", 1)
    # arms
    for arm in spec.get("arms", []):
        ax, ay = arm["from"]
        dr.part(tube_path([(ax, ay), (ax + arm.get("dx", 20), ay + arm.get("dy", 16)),
                           (ax + arm.get("dx", 20) + 3, ay + arm.get("dy", 16) + 9)],
                          [arm.get("w", 10), arm.get("w", 10) * .72, 3.2]), f"url(#bd{spec['id']})", 2)
        dr.detail(f'<path d="M{ax+arm.get("dx",20)+1:.1f},{ay+arm.get("dy",16)+9:.1f} l6,7" stroke="{OUT}" stroke-width="2.4" stroke-linecap="round"/>')
    # head
    h = spec["head"]
    _head(dr, spec, h["x"], h["y"], h.get("len", 34), h.get("h", 20), h.get("rot", 0), h.get("jaw", 1.0), spec.get("teeth", True))
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])
    # near leg last so it reads in front of the body
    lg = spec["legs"][0]
    _leg(dr, spec, lg["hip"], (lg.get("tx", 20), lg.get("ty", 30), lg.get("tr", -8)),
         (lg["hip"][0] + lg.get("kx", 8), lg["hip"][1] + lg.get("ky", 34)),
         (lg["hip"][0] - 2, GROUND - 8), lg["thick"], foot=lg.get("foot", 16))


def quadruped(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    # far legs
    for lg in spec["legs"][:2]:
        x, y = lg["top"]
        _leg(dr, spec, (x + 8, y), (lg.get("w", 18) * .95, lg.get("len", 40) * .62, 0),
             (x + 10, y + lg["len"] * .52), (x + 12, lg.get("foot_y", GROUND) - 6), lg.get("w", 18) * .86, far=True,
             foot=lg.get("foot", 17), hoof=lg.get("hoof", False))
    # tail
    dr.part(tube_path([(x, y) for x, y, w in spec["tail"]], [w for x, y, w in spec["tail"]]), f"url(#bd{spec['id']})", 1)
    # body
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    dr.part(ellipse_d(bx + brx * .06, by + bry * .46, brx * .74, bry * .42, brot), f"url(#bl{spec['id']})", 1)
    # neck + head
    dr.part(tube_path([(x, y) for x, y, w in spec["neck"]], [w for x, y, w in spec["neck"]]), f"url(#bd{spec['id']})", 1)
    h = spec["head"]
    _head(dr, spec, h["x"], h["y"], h.get("len", 30), h.get("h", 18), h.get("rot", 0), h.get("jaw", 1.0), spec.get("teeth", False))
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])
    # near legs
    for lg in spec["legs"][2:]:
        x, y = lg["top"]
        _leg(dr, spec, (x, y), (lg.get("w", 18), lg.get("len", 40) * .66, 0),
             (x + 3, y + lg["len"] * .52), (x + 5, lg.get("foot_y", GROUND) - 6), lg.get("w", 18),
             foot=lg.get("foot", 17), hoof=lg.get("hoof", False))


def flyer(dr, spec):
    """Pterosaur: arm bones along the leading edge, membrane hanging below."""
    b = spec["body"]
    bx, by, brx, bry, brot = b
    sh, el, wr, tp = spec["wings"]

    def membrane(pts, lift=0.0):
        a, t = pts[0], pts[3]
        edge = [((t[0] + (a[0] - t[0]) * k), (t[1] + (a[1] - t[1]) * k + (112 + lift) * math.sin(math.pi * k) ** .8))
                for k in (.18, .38, .58, .78, .94)]
        return poly_d(list(pts) + edge + [(a[0] - 8, a[1] + 26)]), edge

    # far wing, a little higher and darker
    fs = [(x + 16, y - 18) for x, y in (sh, el, wr, tp)]
    fmem, _ = membrane(fs, 6)
    dr.part(fmem, darken(col(spec["palette"].get("accent", "u")), .18), 0)
    dr.part(tube_path([fs[0], fs[1], fs[2], fs[3]], [10, 7, 5, 2.2]), darken(col(spec["palette"]["body"]), .3), 0)
    # tail, body
    dr.part(tube_path([(x, y) for x, y, w in spec["tail"]], [w for x, y, w in spec["tail"]]), f"url(#bd{spec['id']})", 1)
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    # near wing membrane, then its arm bones over the shoulder
    mem, edge = membrane([sh, el, wr, tp])
    dr.part(mem, f"url(#ac{spec['id']})", 1)
    dr.part(tube_path([sh, el, wr, tp], [12, 8, 6, 2.6]), f"url(#bd{spec['id']})", 2)
    for pt in edge:
        dr.detail(f'<path d="M{wr[0]:.1f},{wr[1]:.1f} L{pt[0]:.1f},{pt[1]:.1f}" stroke="{darken(col(spec["palette"].get("accent","u")),.35)}" stroke-width="1.5" opacity=".5" fill="none"/>')
    # neck + head, in front of the wing
    dr.part(tube_path([(x, y) for x, y, w in spec["neck"]], [w for x, y, w in spec["neck"]]), f"url(#bd{spec['id']})", 2)
    h = spec["head"]
    _head(dr, spec, h["x"], h["y"], h.get("len", 40), h.get("h", 14), h.get("rot", 0), 1.0, False)
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])


def swimmer(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    # tail first (behind)
    dr.part(tube_path([(x, y) for x, y, w in spec["tail"]], [w for x, y, w in spec["tail"]]), f"url(#bd{spec['id']})", 1)
    # flippers
    for fl in spec.get("flippers", []):
        dr.part(leaf_d(fl[0], fl[1], fl[2], fl[3], fl[4], bend=fl[5] if len(fl) > 5 else 0), f"url(#ac{spec['id']})", 0)
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    dr.part(ellipse_d(bx, by + bry * .42, brx * .86, bry * .52, brot), f"url(#bl{spec['id']})", 1)
    if spec.get("dorsal"):
        dr.part(poly_d([(bx - brx * .18, by - bry * .92), (bx + brx * .02, by - bry * 1.75), (bx + brx * .34, by - bry * .9)]), f"url(#ac{spec['id']})", 1)
    # front flippers over the body
    for fl in spec.get("flippers", [])[:2]:
        dr.part(leaf_d(fl[0] + 24, fl[1] - 4, fl[2] + 24, fl[3] - 4, fl[4] * .9), f"url(#ac{spec['id']})", 2)
    dr.part(tube_path([(x, y) for x, y, w in spec["neck"]], [w for x, y, w in spec["neck"]]), f"url(#bd{spec['id']})", 1)
    h = spec["head"]
    _head(dr, spec, h["x"], h["y"], h.get("len", 34), h.get("h", 16), h.get("rot", 0), h.get("jaw", 1.0), spec.get("teeth", True))
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])


def fish(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    dr.part(tube_path([(x, y) for x, y, w in spec["tail"]], [w for x, y, w in spec["tail"]]), f"url(#bd{spec['id']})", 1)
    if spec.get("dorsal"):
        dr.part(poly_d([(bx - brx * .15, by - bry * .95), (bx - brx * .38, by - bry * 2.0), (bx + brx * .38, by - bry * .9)]), f"url(#ac{spec['id']})", 1)
    for fl in spec.get("flippers", []):
        dr.part(leaf_d(fl[0], fl[1], fl[2], fl[3], fl[4]), f"url(#ac{spec['id']})", 0)
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    dr.part(ellipse_d(bx, by + bry * .48, brx * .82, bry * .42, brot), f"url(#bl{spec['id']})", 1)
    h = spec["head"]
    dr.part(ellipse_d(h["x"], h["y"], h.get("len", 26) * .62, h.get("h", 20) * .85, h.get("rot", 0)), f"url(#bd{spec['id']})", 2)
    dr.detail(f'<path d="M{h["x"]+h.get("len",26)*.15:.1f},{h["y"]+h.get("h",20)*.05:.1f} q14,3 20,7 q-12,4 -20,4 z" fill="{OUT}"/>')
    eye_r = max(3, h.get("h", 20) * .16)
    ex, ey = h["x"] + h.get("len", 26) * .1, h["y"] - h.get("h", 20) * .28
    dr.detail(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{eye_r*1.5:.1f}" fill="#fdf6e6" stroke="{OUT}" stroke-width="1.4"/>')
    dr.detail(f'<circle cx="{ex+eye_r*.3:.1f}" cy="{ey:.1f}" r="{eye_r:.1f}" fill="#171622"/>')
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])


def turtle(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    for fl in spec.get("flippers", []):
        dr.part(leaf_d(fl[0], fl[1], fl[2], fl[3], fl[4]), f"url(#ac{spec['id']})", 0)
    dr.part(ellipse_d(bx, by + bry * .25, brx, bry * .72, brot), f"url(#bl{spec['id']})", 1)
    dr.part(tube_path([(x, y) for x, y, w in spec["neck"]], [w for x, y, w in spec["neck"]]), f"url(#bd{spec['id']})", 1)
    # shell dome
    dr.part(f"M{bx-brx:.1f},{by+bry*.35:.1f} Q{bx-brx*.9:.1f},{by-bry*1.05:.1f} {bx:.1f},{by-bry*1.02:.1f} Q{bx+brx*.9:.1f},{by-bry*1.05:.1f} {bx+brx:.1f},{by+bry*.35:.1f} Z", f"url(#ac{spec['id']})", 2)
    for i in range(4):
        t = -0.6 + i * 0.4
        dr.detail(f'<path d="M{bx+brx*t:.1f},{by+bry*.3:.1f} Q{bx+brx*t*.8:.1f},{by-bry*.85:.1f} {bx+brx*t*.35:.1f},{by-bry*.95:.1f}" stroke="{darken(col(spec["palette"].get("accent","d")),.35)}" stroke-width="2" fill="none" opacity=".65"/>')
    h = spec["head"]
    _head(dr, spec, h["x"], h["y"], h.get("len", 30), h.get("h", 16), h.get("rot", 0), 1.0, False)
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])


def shell(dr, spec):
    b = spec["body"]
    bx, by, brx, bry, brot = b
    dr.part(ellipse_d(bx, by, brx, bry, brot), f"url(#bd{spec['id']})", 1)
    turns = 3.6
    pts = []
    for i in range(150):
        t = i / 149 * turns * 2 * math.pi
        r = brx * (1.02 - i / 165)
        pts.append((bx + math.cos(t) * r * .86, by + math.sin(t) * r * .86))
    dr.detail('<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) +
              f'" fill="none" stroke="{darken(col(spec["palette"].get("accent","t")),.30)}" stroke-width="4.5" opacity=".85"/>')
    for i in range(7):
        ang = -0.7 + i * 0.2
        ex, ey = bx + brx * 1.6, by + math.sin(ang) * bry * 1.25
        dr.part(tube_path([(bx + brx * .88, by + math.sin(ang) * bry * .3),
                           (bx + brx * 1.25, by + math.sin(ang) * bry * .9), (ex, ey)], [11, 7, 2.6]),
                f"url(#ac{spec['id']})", 2)
    for a in spec.get("addons", []):
        ADDONS[a[0]](dr, spec, a[1:])


BUILDERS = {"biped": biped, "quadruped": quadruped, "flyer": flyer,
            "swimmer": swimmer, "fish": fish, "turtle": turtle, "shell": shell}


def creature(spec):
    dr = Draw(spec)
    BUILDERS[spec["posture"]](dr, spec)
    return dr.render(), [d for d, _, _ in dr.parts]


# ------------------------------------------------------------------ add-ons
def add_plates(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    n = args[0] if args else 7
    size = args[1] if len(args) > 1 else 30
    for i in range(n):
        t = i / (n - 1)
        x = bx - brx * .82 + brx * 1.64 * t
        y = by - bry * .80 - math.sin(t * math.pi) * 14
        h = size * (.55 + .7 * math.sin(t * math.pi))
        w = h * .58
        dr.part(poly_d([(x - w, y + 5), (x - w * .5, y - h * .55), (x, y - h),
                        (x + w * .5, y - h * .5), (x + w, y + 5)]), f"url(#ac{spec['id']})", 2)
        dr.detail(f'<path d="M{x-w*.5:.1f},{y-h*.1:.1f} L{x:.1f},{y-h*.85:.1f} L{x+w*.45:.1f},{y-h*.1:.1f}" stroke="{OUT}" stroke-width="1.2" opacity=".35" fill="none"/>')


def add_sail(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    h = args[0] if args else 70
    pts = []
    n = 11
    for i in range(n):
        t = i / (n - 1)
        pts.append((bx - brx * .92 + brx * 1.84 * t, by - bry * .6 - math.sin(t * math.pi) ** .65 * h))
    dr.part(poly_d([(bx - brx * .92, by - bry * .75)] + pts + [(bx + brx * .92, by - bry * .75)]), f"url(#ac{spec['id']})", 1)
    for i in range(1, n - 1):
        dr.detail(f'<path d="M{pts[i][0]:.1f},{pts[i][1]:.1f} L{pts[i][0]:.1f},{by-bry*.55:.1f}" stroke="{darken(col(spec["palette"].get("accent","n")),.35)}" stroke-width="1.4" opacity=".55" fill="none"/>')


def add_frill(dr, spec, args):
    h = spec["head"]
    hx, hy, hl, hh = h["x"], h["y"], h.get("len", 30), h.get("h", 18)
    r = args[0] if args else 46
    n = 11
    pts = []
    for i in range(n):
        a = math.radians(-124 + i * (244 / (n - 1)))
        rr = r * (1 + .07 * (i % 2))
        pts.append((hx - hh * .4 + math.cos(a) * rr * .8, hy + math.sin(a) * rr))
    dr.part(poly_d([(hx - hh * .2, hy + hh * .35)] + pts), f"url(#ac{spec['id']})", 1)
    for i in range(1, n, 2):
        dr.detail(f'<circle cx="{pts[i][0]:.1f}" cy="{pts[i][1]:.1f}" r="{r*.09:.1f}" fill="{lighten(col(spec["palette"].get("accent","g")),.4)}" stroke="{OUT}" stroke-width="1.1"/>')


def add_horns(dr, spec, args):
    h = spec["head"]
    hx, hy, hl, hh = h["x"], h["y"], h.get("len", 30), h.get("h", 18)
    length = args[0] if args else 30
    for k, (bx, by, ang) in enumerate([(hx + hh * .55, hy - hh * .55, -0.85), (hx - hh * .55, hy - hh * .70, -1.25)]):
        ex, ey = bx + math.cos(ang) * length, by + math.sin(ang) * length
        dr.part(tube_path([(bx, by), ((bx + ex) / 2, (by + ey) / 2 - 3), (ex, ey)], [hh * .55, hh * .34, 2.2]),
                f"url(#bl{spec['id']})", 2)
    if len(args) > 1 and args[1] == "nose":
        ex, ey = hx + hl * .72, hy - hh * .70
        dr.part(tube_path([(hx + hl * .58, hy - hh * .15), (ex, ey)], [hh * .38, 2.2]), f"url(#bl{spec['id']})", 2)


def add_crest(dr, spec, args):
    h = spec["head"]
    hx, hy, hl, hh = h["x"], h["y"], h.get("len", 30), h.get("h", 18)
    kind = args[0] if args else "ridge"
    if kind == "ridge":
        dr.part(poly_d([(hx - hl * .45, hy - hh * .45), (hx - hl * .25, hy - hh * 2.1), (hx + hl * .35, hy - hh * .55)]),
                f"url(#ac{spec['id']})", 2)
    elif kind == "longridge":
        dr.part(poly_d([(hx - hl * .1, hy - hh * .55), (hx - hl * 1.28, hy - hh * 1.15), (hx - hl * .12, hy - hh * .05)]),
                f"url(#ac{spec['id']})", 2)
    elif kind == "tube":
        dr.part(tube_path([(hx - hl * .25, hy - hh * .45), (hx - hl * 1.1, hy - hh * 2.3), (hx - hl * 1.7, hy - hh * 2.2)],
                          [hh * .85, hh * .62, hh * .30]), f"url(#ac{spec['id']})", 2)
    elif kind == "fan":
        for i in range(7):
            a = math.radians(-104 + i * 13)
            dr.part(leaf_d(hx - hl * .12, hy - hh * .4, hx - hl * .12 + math.cos(a) * hh * 2.2,
                           hy - hh * .4 + math.sin(a) * hh * 2.0, hh * .5), f"url(#ac{spec['id']})", 2)


def add_spikes(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    n = args[0] if args else 6
    for i in range(n):
        t = i / (n - 1)
        x = bx - brx * .82 + brx * 1.64 * t
        y = by - bry * .84
        dr.part(poly_d([(x - 6, y + 3), (x, y - 17), (x + 6, y + 3)]), f"url(#bl{spec['id']})", 2)


def add_club(dr, spec, args):
    tx, ty, tw = spec["tail"][-1]
    dr.part(ellipse_d(tx, ty, 19, 16), f"url(#ac{spec['id']})", 2)
    for k in range(3):
        dr.detail(f'<circle cx="{tx-8+k*8:.1f}" cy="{ty-10:.1f}" r="3.4" fill="{lighten(col(spec["palette"].get("accent","t")),.45)}" stroke="{OUT}" stroke-width="1.1"/>')


def add_armor(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    for row in range(2):
        for i in range(5):
            x = bx - brx * .66 + brx * (1.32 / 4) * i + row * 5
            y = by - bry * .52 + row * bry * .44
            dr.detail(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="10" ry="7" fill="{lighten(col(spec["palette"].get("accent","t")),.18)}" stroke="{OUT}" stroke-width="1.3"/>')


def add_feathers(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    for i in range(5):
        t = i / 4
        x = bx - brx * .55 - brx * .35 * t
        y = by - bry * .58 - 9 * math.sin(t * 3)
        dr.part(f"M{x:.1f},{y:.1f} q11,-19 22,-5 q-9,12 -22,5 z", f"url(#ac{spec['id']})", 2)
    if args and args[0] == "wings":
        for side in (0, 1):
            yy = side * 12
            dr.part(tube_path([(bx + brx * .52, by - bry * .32), (bx + brx * .95, by - bry * .72 - yy),
                               (bx + brx * 1.55, by - bry * .50 - yy)], [11, 8, 3.4]), f"url(#ac{spec['id']})", 2)
            for k in range(4):
                fx = bx + brx * (1.0 + .13 * k)
                dr.part(f"M{fx:.1f},{by-bry*.60-yy:.1f} q-6,20 2,30 q10,-9 5,-30 z",
                        f"url(#bl{spec['id']})", 2)


def add_tusk(dr, spec, args):
    h = spec["head"]
    hx, hy, hl, hh = h["x"], h["y"], h.get("len", 30), h.get("h", 18)
    for k in (0, 1):
        bx = hx + hl * (.66 + .05 * k)
        dr.part(tube_path([(bx, hy + hh * .22), (bx - 3, hy + hh * .85), (bx - 11, hy + hh * (1.15 + .12 * k))],
                          [8, 5.5, 2.2]), f"url(#bl{spec['id']})", 2)


def add_neckfrill(dr, spec, args):
    """Neck frill / dewlap for small display species."""
    bx, by, brx, bry, brot = spec["body"]
    dr.part(leaf_d(bx + brx * .5, by - bry * .3, bx + brx * .75, by + bry * .55, 26), f"url(#ac{spec['id']})", 2)


def add_hump(dr, spec, args):
    bx, by, brx, bry, brot = spec["body"]
    h = args[0] if args else 24
    dr.part(ellipse_d(bx - brx * .15, by - bry * .72, brx * .55, h), f"url(#ac{spec['id']})", 1)


ADDONS = {"plates": add_plates, "sail": add_sail, "frill": add_frill, "horns": add_horns,
          "crest": add_crest, "spikes": add_spikes, "club": add_club, "armor": add_armor,
          "feathers": add_feathers, "tusk": add_tusk, "neckfrill": add_neckfrill, "hump": add_hump}


# ------------------------------------------------------------------ background
ENV = {
    "森": dict(sky=("#d8efc9", "#7cbf8c"), ground=("#4a8a4d", "#2f6238"), accent="#356f3e"),
    "草原": dict(sky=("#f9e7b4", "#efc46a"), ground=("#cbab52", "#9c7f36"), accent="#8d7a2f"),
    "水辺": dict(sky=("#d5ecf3", "#8fc7cf"), ground=("#7fb3a8", "#4f8b86"), accent="#3f7f7a"),
    "砂漠": dict(sky=("#ffe3ab", "#f4b266"), ground=("#e6c584", "#c0954f"), accent="#b98a4c"),
    "火山": dict(sky=("#5e3a40", "#b9553c"), ground=("#4a3a3a", "#2a2020"), accent="#7d3327"),
    "海": dict(sky=("#93d5e9", "#1f7593"), ground=("#1d5f78", "#12384a"), accent="#1b6f86"),
    "夜": dict(sky=("#2f3d69", "#0e1730"), ground=("#243b3b", "#101c22"), accent="#1d2f3a"),
}


def background(spec, w=400, h=300):
    env = ENV[spec["cat"]]
    sky1, sky2 = env["sky"]
    g1, g2 = env["ground"]
    acc = env["accent"]
    s = []
    s.append(f'<defs><linearGradient id="sky" x1="0" y1="0" x2=".1" y2="1"><stop offset="0" stop-color="{sky1}"/><stop offset="1" stop-color="{sky2}"/></linearGradient>'
             f'<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fffbe6" stop-opacity=".75"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'
             f'<radialGradient id="vig" cx=".5" cy=".48" r=".78"><stop offset=".5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".26"/></radialGradient></defs>')
    s.append(f'<rect width="{w}" height="{h}" fill="url(#sky)"/>')
    # light source
    if spec["cat"] == "夜":
        s.append(f'<circle cx="{w*.78}" cy="{h*.20}" r="58" fill="url(#glow)"/>')
        s.append(f'<circle cx="{w*.78}" cy="{h*.20}" r="34" fill="#f6f1d2"/><circle cx="{w*.78-11}" cy="{h*.195}" r="31" fill="{sky2}" opacity=".82"/>')
        for i in range(30):
            x, y = (i * 131) % w, (i * 71) % int(h * .5)
            s.append(f'<circle cx="{x}" cy="{y}" r="{1.5 if i%4 else 2.6}" fill="#fff" opacity="{.3+.5*((i%5)/5):.2f}"/>')
    elif spec["cat"] == "火山":
        s.append(f'<circle cx="{w*.18}" cy="{h*.26}" r="150" fill="#ff7a2a" opacity=".30"/><circle cx="{w*.18}" cy="{h*.26}" r="70" fill="url(#glow)"/>')
    else:
        s.append(f'<circle cx="{w*.79}" cy="{h*.18}" r="120" fill="url(#glow)"/>')
        s.append(f'<circle cx="{w*.79}" cy="{h*.18}" r="28" fill="#fffbe0" opacity=".95"/>')
    # clouds
    for i in range(4):
        x = (i * 179 + 50) % w
        y = h * (.08 + .055 * (i % 3))
        s.append(f'<ellipse cx="{x}" cy="{y}" rx="{58+20*i}" ry="{13+4*i}" fill="#fff" opacity="{.26 if spec["cat"] not in ("火山","夜") else .10:.2f}"/>')
    # far ridges
    s.append(f'<path d="M0,{h*.60} Q{w*.14},{h*.44} {w*.32},{h*.60} T{w*.64},{h*.57} T{w},{h*.60} V{h} H0 Z" fill="{acc}" opacity=".34"/>')
    s.append(f'<path d="M0,{h*.70} Q{w*.22},{h*.55} {w*.46},{h*.70} T{w*.78},{h*.65} T{w},{h*.70} V{h} H0 Z" fill="{darken(acc,.2)}" opacity=".55"/>')
    # active volcano cone
    if spec["cat"] == "火山":
        vx, vy = w * .70, h * .74
        s.append(f'<path d="M{vx-96},{vy} L{vx-16},{vy-150} L{vx+26},{vy} z" fill="#33262a"/>')
        s.append(f'<path d="M{vx-26},{vy-150} q20,32 -2,64 q-18,-28 2,-64 z" fill="#ff8a2e" opacity=".9"/>')
        for i in range(4):
            s.append(f'<circle cx="{vx}" cy="{vy-160-i*14}" r="{9+i*6}" fill="#6a5858" opacity="{.28-i*.05:.2f}"/>')
    # ground
    s.append(f'<path d="M0,{h*.76} Q{w*.3},{h*.72} {w*.62},{h*.77} T{w},{h*.75} V{h} H0 Z" fill="{g1}"/>')
    s.append(f'<path d="M0,{h*.88} Q{w*.4},{h*.84} {w},{h*.89} V{h} H0 Z" fill="{g2}"/>')
    # props per environment
    if spec["cat"] == "森":
        for x, sc in [(46, 1.0), (108, .72), (548, .9), (606, 1.2)]:
            s.append(f'<path d="M{x},{h*.80} l-{26*sc:.0f},0 l{26*sc:.0f},{-72*sc:.0f} l{26*sc:.0f},{72*sc:.0f} z" fill="{darken(g1,.38)}" opacity=".85"/>')
            s.append(f'<rect x="{x-5}" y="{h*.78}" width="10" height="{h*.11}" fill="{darken(g1,.55)}" opacity=".85"/>')
        for i in range(10):
            x = 26 + i * 62
            s.append(f'<path d="M{x},{h*.87} q-20,-28 -2,-46 q8,22 2,46 z" fill="{darken(g1,.30)}" opacity=".75"/>')
    elif spec["cat"] == "草原":
        for i in range(30):
            x = (i * 41) % w
            s.append(f'<path d="M{x},{h*.87} q4,-24 11,-33 q-2,20 2,33 z" fill="{darken(g1,.26)}" opacity=".6"/>')
    elif spec["cat"] == "水辺":
        s.append(f'<path d="M0,{h*.80} Q{w*.25},{h*.76} {w*.5},{h*.80} T{w},{h*.79} V{h} H0 Z" fill="#8fd0d8" opacity=".7"/>')
        for i in range(8):
            y = h * (.815 + .019 * i)
            s.append(f'<path d="M{w*.04},{y} q{w*.16},-5 {w*.3},0" stroke="#fff" stroke-width="2" fill="none" opacity=".45"/>')
        for i in range(6):
            x = 34 + i * 108
            s.append(f'<path d="M{x},{h*.85} q-7,-44 5,-62" stroke="{darken(g1,.4)}" stroke-width="4.5" fill="none"/>')
    elif spec["cat"] == "砂漠":
        s.append(f'<path d="M0,{h*.90} Q{w*.35},{h*.84} {w},{h*.91} V{h} H0 Z" fill="{g2}"/>')
        s.append(f'<path d="M{w*.55},{h*.82} q34,-16 70,0" stroke="{darken(g1,.22)}" stroke-width="3" fill="none" opacity=".6"/>')
        s.append(f'<path d="M{w*.72},{h*.86} q30,-12 62,2" stroke="{darken(g1,.22)}" stroke-width="3" fill="none" opacity=".5"/>')
    elif spec["cat"] == "火山":
        s.append(f'<path d="M0,{h*.85} q90,-14 180,4" stroke="#ff6a2a" stroke-width="5" fill="none" opacity=".55"/>')
    elif spec["cat"] == "海":
        for i in range(5):
            x = w * (.08 + .21 * i)
            s.append(f'<path d="M{x},0 l46,{h} l-104,0 z" fill="#fff" opacity=".09"/>')
        for i in range(14):
            x, y = (i * 61) % w, (i * 91) % h
            s.append(f'<circle cx="{x}" cy="{y}" r="{3+i%4}" fill="#fff" opacity=".26"/>')
        s.append(f'<path d="M0,{h*.88} q70,-20 146,-4 q-46,22 -146,4 z" fill="{darken(g1,.3)}" opacity=".85"/>')
        for i in range(6):
            x = 44 + i * 104
            s.append(f'<path d="M{x},{h*.91} q-12,-44 6,-56 q11,-15 0,-30" stroke="#2f7f5f" stroke-width="7" fill="none" opacity=".65"/>')
    elif spec["cat"] == "夜":
        for i in range(4):
            x = 36 + i * 172
            s.append(f'<path d="M{x},{h*.83} l-28,0 l28,-64 l28,64 z" fill="#16232a" opacity=".92"/>')
            s.append(f'<rect x="{x-4}" y="{h*.81}" width="8" height="{h*.1}" fill="#0d1519"/>')
    s.append(f'<rect width="{w}" height="{h}" fill="url(#vig)"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            + "".join(s) + "</svg>")


def card_svg(spec):
    body, _ = creature(spec)
    bx = spec["body"][0]
    shadow_w = max(56, spec["body"][2] * 1.2)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="640" height="480">'
            + background(spec)
            + f'<ellipse cx="{bx}" cy="{GROUND+5}" rx="{shadow_w:.0f}" ry="9" fill="#000" opacity=".24"/>'
            + body
            + "</svg>")


def sprite_svg(spec):
    body, _ = creature(spec)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="400" height="300">'
            + body + "</svg>")


# ------------------------------------------------------------------ raster
def render_svgs(svgs, cell=640, cols=5, transparent=True):
    from playwright.sync_api import sync_playwright
    rows = (len(svgs) + cols - 1) // cols
    items = "".join(f'<div class="cell">{s}</div>' for s in svgs.values())
    html = ("<!doctype html><meta charset='utf-8'>"
            f"<style>html,body{{margin:0;background:transparent}}.cell{{width:{cell}px;height:{cell}px;float:left}}"
            f".cell svg{{display:block;width:{cell}px;height:{cell}px}}</style>{items}")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": cols * cell, "height": rows * cell}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        shot = pg.screenshot(omit_background=transparent, full_page=True)
        b.close()
    sheet = Image.open(io.BytesIO(shot))
    return {k: sheet.crop(((i % cols) * cell, (i // cols) * cell, (i % cols) * cell + cell, (i // cols) * cell + cell))
            for i, k in enumerate(svgs)}


def trim(im, margin=.04):
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        return im
    im = im.crop(bbox)
    pad = int(max(im.size) * margin)
    canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(im, (pad, pad))
    return canvas


def grid_from_png(im, spec):
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox)
    w, h = im.size
    long_side = spec.get("grid", 17)
    if w >= h:
        cols_n, rows_n = long_side, max(7, min(15, round(long_side * h / w)))
    else:
        rows_n, cols_n = long_side, max(7, min(15, round(long_side * w / h)))
    alpha = im.getchannel("A").resize((cols_n, rows_n), Image.BOX)
    rgb = im.convert("RGB").resize((cols_n, rows_n), Image.BOX)
    cand = {}
    for key in ("body", "belly", "accent", "detail", "limbs", "head"):
        v = spec["palette"].get(key)
        if isinstance(v, str) and v in PALETTE:
            cand.setdefault(v, PALETTE[v])
    cand.setdefault("k", PALETTE["k"])
    cand.setdefault("u", PALETTE["u"])
    cand_rgb = {k: hex_rgb(v) for k, v in cand.items()}
    ap, pp = alpha.load(), rgb.load()
    rows = []
    for ry in range(rows_n):
        line = ""
        for rx in range(cols_n):
            if ap[rx, ry] / 255 < 0.42:
                line += "."
                continue
            avg = pp[rx, ry]
            best = min(cand_rgb, key=lambda k: sum((avg[i] - cand_rgb[k][i]) ** 2 for i in range(3)))
            line += best
        rows.append(line)
    while rows and set(rows[0]) == {"."}:
        rows.pop(0)
    while rows and set(rows[-1]) == {"."}:
        rows.pop()
    if not rows:
        return rows, 0, 0
    min_left = min((len(r) - len(r.lstrip(".")) for r in rows if set(r) != {"."}), default=0)
    rows = [r[min_left:] for r in rows]
    width = max(len(r.rstrip(".")) for r in rows)
    rows = [r[:width].ljust(width, ".") for r in rows]
    return rows, width, len(rows)


def contact_sheet(items, path: Path, cols=8, cell=170, label_h=18):
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label_h) + 10), "#eef3f6")
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/workspace/work/pento-birds-game/assets/fonts/NotoSansJP-Bold.otf", 13)
    except Exception:
        font = ImageFont.load_default()
    for i, (bid, im) in enumerate(items):
        cx, cy = (i % cols) * cell, (i // cols) * (cell + label_h)
        im = im.copy()
        im.thumbnail((cell - 6, cell - 6))
        sheet.paste(im, (cx + (cell - im.width) // 2, cy + (cell - im.height) // 2), im)
        d.text((cx + 6, cy + cell + 1), bid, fill="#33414d", font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print("contact sheet:", path)


def main():
    from dinos_all import SPECS
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--sheet", default="/workspace/downloads/pento-dinos-preview/dino-contact.png")
    ap.add_argument("--cards", action="store_true", help="write encyclopedia cards too")
    args = ap.parse_args()
    chosen = SPECS if args.all else [s for s in SPECS if s["id"] in args.ids.split(",")]
    if not chosen:
        print("no species selected")
        return

    sprites = {s["id"]: sprite_svg(s) for s in chosen}
    sprite_imgs = {}
    chunk = 40
    for i in range(0, len(chosen), chunk):
        part = {s["id"]: sprites[s["id"]] for s in chosen[i:i + chunk]}
        sprite_imgs.update(render_svgs(part, cell=480, cols=5, transparent=True))

    (ROOT / "assets/dinos").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets/cutouts").mkdir(parents=True, exist_ok=True)
    items, shapes = [], {}
    for s in chosen:
        raw = sprite_imgs[s["id"]].convert("RGBA")
        art = trim(raw)
        art.thumbnail((520, 520), Image.LANCZOS)
        art.save(ROOT / "assets/cutouts" / f"{s['id']}.webp", "WEBP", quality=88, method=6)
        rows, w, h = grid_from_png(raw, s)
        shapes[s["id"]] = "/".join(r.ljust(w, ".") for r in rows)
        items.append((s["id"], art))
    if args.cards:
        cards = {s["id"]: card_svg(s) for s in chosen}
        card_imgs = {}
        for i in range(0, len(chosen), 12):
            part = {s["id"]: cards[s["id"]] for s in chosen[i:i + 12]}
            card_imgs.update(render_svgs(part, cell=640, cols=3, transparent=False))
        for s in chosen:
            card_imgs[s["id"]].convert("RGB").resize((640, 480), Image.LANCZOS).save(
                ROOT / "assets/dinos" / f"{s['id']}.webp", "WEBP", quality=86, method=6)
    shape_file = ROOT / "tools" / "dino_shapes.json"
    merged = json.loads(shape_file.read_text()) if shape_file.exists() else {}
    merged.update(shapes)
    shape_file.write_text(json.dumps(merged, ensure_ascii=False, indent=0))
    contact_sheet(items, Path(args.sheet))
    for s in chosen:
        rows = shapes[s["id"]].split("/")
        filled = sum(1 for r in rows for c in r if c != ".")
        print(f"{s['id']:22s} {len(rows[0])}x{len(rows)}  cells={filled}")


if __name__ == "__main__":
    main()
