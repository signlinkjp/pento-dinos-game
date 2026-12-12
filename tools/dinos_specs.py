"""PENTO DINOS — drawing templates per family.

A species entry names its family template and only the numbers that make it
itself (body size, neck, head, tail, colours, features). The template turns
those into the drawing recipe used by tools/dinos_art.py, so every animal in
the 150 shares one visual language and the puzzle silhouette comes from the
same drawing.

Stage: 400 x 300, ground at y = 268, every animal faces right.
"""

P_CRET = ("白亜紀後期", "Late Cretaceous")
P_EARLY_CRET = ("白亜紀前期", "Early Cretaceous")
P_JURA = ("ジュラ紀後期", "Late Jurassic")
P_MID_JURA = ("ジュラ紀中期", "Middle Jurassic")
P_EARLY_JURA = ("ジュラ紀前期", "Early Jurassic")
P_TRIAS = ("三畳紀後期", "Late Triassic")
P_MID_TRIAS = ("三畳紀中期", "Middle Triassic")
P_PERM = ("ペルム紀", "Permian")
P_DEVON = ("デボン紀", "Devonian")
P_ORDOV = ("オルドビス紀", "Ordovician")
P_CAMB = ("カンブリア紀", "Cambrian")

D_MEAT = ("肉食", "Meat")
D_PLANT = ("植物食", "Plants")
D_FISH = ("魚食", "Fish")
D_OMNI = ("雑食", "Omnivore")
D_INSECT = ("昆虫食", "Insects")
D_SHELL = ("貝・甲殻類", "Shellfish")
D_PLANKTON = ("プランクトン食", "Plankton")

STAGE_GROUND = 268


def _p(body, belly=None, accent=None, detail="k", limbs=None):
    return dict(body=body, belly=belly or body, accent=accent or body, detail=detail, limbs=limbs or body)


def _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, art):
    art = dict(art)
    art.update(id=id, cat=cat, ja=ja, en=en, desc_ja=dj, desc_en=de, length=m, weight=kg,
               period=period, diet=diet, habitat=habitat)
    return art


# ------------------------------------------------------------------ biped
def thero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
          body=(56, 36), head=(64, 31), neck=1.0, tail=1.0, crest=None,
          color="n", belly="t", accent="o", pattern="stripes", feathers=False,
          horns=None, sail=None, arms=True, jaw=1.0, teeth=True, snout_up=0.0, grid=17):
    bx, by = 176, 158
    brx, bry = body
    nl = neck
    neck_pts = [(bx + brx * .54, by - bry * .34, 33 * min(1.2, nl)),
                (bx + brx * .82 + 6 * (nl - 1), by - bry * .95 - 14 * (nl - 1), 25),
                (bx + brx * 1.02 + 10 * (nl - 1), by - bry * 1.62 - 18 * (nl - 1), 21)]
    hx = bx + brx * 1.12 + 12 * (nl - 1)
    hy = by - bry * 1.80 - 16 * (nl - 1) - snout_up
    tail_pts = [(bx - brx * .68, by + bry * .18, 31 * min(1.25, tail)),
                (bx - brx * 1.20 - 8 * (tail - 1), by + bry * .02 - 6 * (tail - 1), 25),
                (bx - brx * 1.62 - 16 * (tail - 1), by + bry * .16, 12),
                (bx - brx * 2.0 - 24 * (tail - 1), by + bry * .55, 3)]
    legs = [dict(hip=(bx - brx * .36, by + bry * .78), len=84, thick=max(16, min(28, brx * .44)),
                 kb=18, ab=16, foot=max(16, min(26, brx * .42)),
                 tx=brx * .46, ty=bry * 1.0, tr=-16, kx=16, ky=38),
            dict(hip=(bx - brx * .06, by + bry * .88), len=82, thick=max(15, min(26, brx * .40)),
                 kb=16, ab=14, foot=max(15, min(24, brx * .38)),
                 tx=brx * .42, ty=bry * .94, tr=-14, kx=14, ky=36)]
    addons = []
    if crest:
        addons.append(("crest", crest))
    if horns:
        addons.append(("horns", *horns))
    if sail:
        addons.append(("sail", sail))
    if feathers:
        addons.append(("feathers", "wings" if arms and feathers == "wings" else ()))
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="biped", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -5), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0] * 1.08, h=head[1] * .92, rot=-9, jaw=jaw),
        legs=legs,
        arms=[dict(**{"from": (bx + brx * .54, by + bry * .30)}, dx=18, dy=20, w=11)] if arms else [],
        addons=addons, pattern=pattern, texture="scales", grid=grid, teeth=teeth))


def raptor(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
           body=(44, 28), head=(46, 22), neck=1.1, tail=1.35, color="o", belly="y",
           accent="r", pattern="stripes", crest=None, feather_kind="plain", grid=17):
    art = thero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
                body=body, head=head, neck=neck, tail=tail, color=color, belly=belly,
                accent=accent, pattern=pattern, crest=crest, feathers=False, grid=grid)
    if feather_kind:
        art["addons"] = list(art["addons"]) + [("feathers", feather_kind)]
    return art


def sauropod(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
             body=(70, 48), head=(30, 14), neck=1.0, tail=1.0, color="u", belly="t",
             accent="c", pattern="spots", legs_w=24, crest=None, grid=17, teeth=False):
    bx, by = 176, 180
    brx, bry = body
    nl = neck
    neck_pts = [(bx + brx * .48, by - bry * .55, 42 * min(1.2, nl)),
                (bx + brx * .62 + 6 * (nl - 1), by - bry * 1.15 - 22 * (nl - 1), 32),
                (bx + brx * .78 + 16 * (nl - 1), by - bry * 1.70 - 52 * (nl - 1), 26),
                (bx + brx * .92 + 22 * (nl - 1), by - bry * 2.0 - 76 * (nl - 1), 20)]
    hx = bx + brx * .98 + 24 * (nl - 1)
    hy = by - bry * 2.10 - 80 * (nl - 1)
    tail_pts = [(bx - brx * .70, by + bry * .05, 38 * min(1.2, tail)),
                (bx - brx * 1.25 - 6 * (tail - 1), by + bry * .28, 24),
                (bx - brx * 1.72 - 18 * (tail - 1), by + bry * .42, 10),
                (bx - brx * 2.1 - 34 * (tail - 1), by + bry * .55, 3)]
    legs = [dict(top=(bx - brx * .58, by + bry * .55), len=58, w=legs_w, dx=0, hoof=True),
            dict(top=(bx + brx * .40, by + bry * .55), len=58, w=legs_w, dx=0, hoof=True),
            dict(top=(bx - brx * .44, by + bry * .62), len=60, w=legs_w + 2, dx=2, hoof=True),
            dict(top=(bx + brx * .54, by + bry * .62), len=60, w=legs_w + 2, dx=2, hoof=True)]
    addons = [("crest", crest)] if crest else []
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="quadruped", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -2), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=6),
        legs=legs, addons=addons, pattern=pattern, texture="scales", grid=grid, teeth=teeth))


def cerato(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
           body=(74, 44), head=(48, 28), frill=62, horn=40, color="g", belly="i",
           accent="d", pattern="spots", grid=17):
    bx, by = 188, 182
    brx, bry = body
    neck_pts = [(bx + brx * .55, by - bry * .22, 42), (bx + brx * .75, by - bry * .36, 38)]
    hx, hy = bx + brx * .86, by - bry * .46
    tail_pts = [(bx - brx * .72, by - bry * .05, 40), (bx - brx * 1.2, by + bry * .18, 24),
                (bx - brx * 1.55, by + bry * .40, 6)]
    legs = [dict(top=(bx - brx * .52, by + bry * .62), len=56, w=23, dx=0),
            dict(top=(bx + brx * .22, by + bry * .62), len=56, w=23, dx=0),
            dict(top=(bx - brx * .38, by + bry * .68), len=56, w=25, dx=2),
            dict(top=(bx + brx * .36, by + bry * .68), len=56, w=25, dx=2)]
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="quadruped", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, 0), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=-2),
        legs=legs, addons=[("horns", horn, "nose"), ("frill", frill)],
        pattern=pattern, texture="scales", grid=grid, teeth=False))


def stego(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
          body=(76, 46), head=(36, 18), plates=8, plate_size=34, tail_spikes=4,
          color="g", belly="y", accent="r", pattern="none", grid=17):
    bx, by = 186, 186
    brx, bry = body
    neck_pts = [(bx + brx * .62, by - bry * .28, 30), (bx + brx * .82, by - bry * .36, 26)]
    hx, hy = bx + brx * .92, by - bry * .40
    tail_pts = [(bx - brx * .70, by, 36), (bx - brx * 1.2, by + bry * .22, 22),
                (bx - brx * 1.6, by + bry * .48, 6)]
    legs = [dict(top=(bx - brx * .52, by + bry * .60), len=54, w=21, dx=0),
            dict(top=(bx + brx * .30, by + bry * .60), len=54, w=21, dx=0),
            dict(top=(bx - brx * .38, by + bry * .66), len=54, w=23, dx=2),
            dict(top=(bx + brx * .42, by + bry * .66), len=54, w=23, dx=2)]
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="quadruped", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -3), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=4),
        legs=legs, addons=[("plates", plates, plate_size), ("spikes", tail_spikes)],
        pattern=pattern, texture="scales", grid=grid, teeth=False))


def ankylo(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
           body=(74, 42), head=(34, 20), club=True, color="t", belly="y",
           accent="n", pattern="none", spikes=0, grid=17):
    bx, by = 186, 196
    brx, bry = body
    neck_pts = [(bx + brx * .62, by - bry * .18, 30), (bx + brx * .82, by - bry * .26, 26)]
    hx, hy = bx + brx * .92, by - bry * .28
    tail_pts = [(bx - brx * .70, by + bry * .10, 30), (bx - brx * 1.2, by + bry * .18, 20),
                (bx - brx * 1.55, by + bry * .24, 12)]
    legs = [dict(top=(bx - brx * .52, by + bry * .50), len=44, w=24, dx=0),
            dict(top=(bx + brx * .30, by + bry * .50), len=44, w=24, dx=0),
            dict(top=(bx - brx * .38, by + bry * .56), len=44, w=26, dx=2),
            dict(top=(bx + brx * .42, by + bry * .56), len=44, w=26, dx=2)]
    addons = [("armor",)]
    if club:
        addons.append(("club",))
    if spikes:
        addons.append(("spikes", spikes))
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="quadruped", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, 0), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=2),
        legs=legs, addons=addons, pattern=pattern, texture="scales", grid=grid, teeth=False))


def ornitho(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
            body=(58, 38), head=(44, 22), neck=1.05, tail=1.15, crest=None,
            color="o", belly="y", accent="r", pattern="stripes", biped=True, grid=17):
    art = thero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
                body=body, head=head, neck=neck, tail=tail, color=color, belly=belly,
                accent=accent, pattern=pattern, crest=crest, arms=False, teeth=False, grid=grid)
    if not biped:
        art["posture"] = "quadruped"
        bx, by, brx, bry, brot = art["body"]
        art["legs"] = [dict(top=(bx - brx * .52, by + bry * .60), len=52, w=20, dx=0),
                       dict(top=(bx + brx * .22, by + bry * .60), len=52, w=20, dx=0),
                       dict(top=(bx - brx * .38, by + bry * .66), len=52, w=22, dx=2),
                       dict(top=(bx + brx * .36, by + bry * .66), len=52, w=22, dx=2)]
    return art


def pachy(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
          body=(48, 34), head=(40, 24), color="n", belly="t", accent="o", grid=17):
    art = thero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
                body=body, head=head, color=color, belly=belly, accent=accent,
                pattern="spots", arms=True, teeth=False, grid=grid)
    bx, by, brx, bry, _ = art["body"]
    hx, hy = art["head"]["x"], art["head"]["y"]
    art["addons"] = list(art["addons"]) + [("hump", 16)]
    art["head"]["h"] = head[1]
    return art


def ptero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
          span=1.0, body=(27, 21), head=(70, 18), crest="longridge",
          color="u", belly="w", accent="o", pattern="none", tail=1.0, grid=17):
    bx, by = 178, 178
    brx, bry = body
    neck_pts = [(bx + brx * 1.05, by - bry * .40, 18), (bx + brx * 1.65, by - bry * .80, 14)]
    hx, hy = bx + brx * 1.85, by - bry * 0.95
    tail_pts = [(bx - brx * .9, by + bry * .20, 11 * min(1.2, tail)),
                (bx - brx * 1.7 - 14 * (tail - 1), by + bry * .55, 6),
                (bx - brx * 2.3 - 30 * (tail - 1), by + bry * .85, 3)]
    wings = [(bx + brx * .30, by - bry * .55),
             (bx + brx * 2.2 * span, by - bry * 1.8 * span),
             (bx + brx * 4.2 * span, by - bry * 2.7 * span),
             (bx + brx * 6.2 * span, by - bry * 3.5 * span)]
    addons = [("crest", crest)] if crest else []
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="flyer", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -4), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=-4),
        legs=[], wings=wings, addons=addons, pattern=pattern, texture="scales",
        grid=grid, beak=True, teeth=False))


def marine(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
           body=(84, 32), head=(42, 18), neck=0.55, tail=1.0, flippers=1.0,
           dorsal=False, color="c", belly="i", accent="d", pattern="stripes",
           long_neck=False, teeth=True, grid=17):
    bx, by = 188, 176
    brx, bry = body
    if long_neck:
        neck_pts = [(bx + brx * .55, by - bry * .30, 26),
                    (bx + brx * .70, by - bry * .95, 20),
                    (bx + brx * .84, by - bry * 1.55, 15),
                    (bx + brx * .95, by - bry * 2.05, 12)]
        hx, hy = bx + brx * 1.0, by - bry * 2.25
        head = (max(18, head[0] * .55), max(9, head[1] * .55))
    else:
        neck_pts = [(bx + brx * .58, by - bry * .18, 26),
                    (bx + brx * .78, by - bry * .28, 20)]
        hx, hy = bx + brx * .86, by - bry * .34
    tail_pts = [(bx - brx * .80, by + bry * .05, 34 * min(1.2, tail)),
                (bx - brx * 1.25, by + bry * .28, 22),
                (bx - brx * 1.62, by + bry * .42, 13),
                (bx - brx * 1.95, by + bry * .52, 6)]
    fl = [(bx + brx * .26, by + bry * .55, bx + brx * .55, by + bry * 1.55, 26 * flippers, .02),
          (bx - brx * .18, by + bry * .55, bx - brx * .45, by + bry * 1.55, 24 * flippers, .02),
          (bx + brx * .46, by + bry * .45, bx + brx * .80, by + bry * 1.30, 20 * flippers, .02),
          (bx - brx * .36, by + bry * .45, bx - brx * .66, by + bry * 1.30, 19 * flippers, .02)]
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="swimmer", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -3), neck=neck_pts, tail=tail_pts,
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=-4),
        legs=[], flippers=fl, dorsal=dorsal, pattern=pattern, texture="scales",
        grid=grid, teeth=teeth))


def turtle(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
           body=(66, 40), head=(30, 16), color="d", belly="y", accent="g", grid=17):
    bx, by = 190, 196
    brx, bry = body
    neck_pts = [(bx + brx * .62, by - bry * .10, 26), (bx + brx * .86, by - bry * .22, 22)]
    hx, hy = bx + brx * .95, by - bry * .26
    fl = [(bx + brx * .55, by + bry * .15, bx + brx * 1.25, by + bry * .85, 26, .02),
          (bx - brx * .55, by + bry * .15, bx - brx * 1.20, by + bry * .85, 26, .02)]
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="turtle", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, 0), neck=neck_pts, tail=[(bx - brx, by, 14), (bx - brx * 1.2, by + 6, 6)],
        head=dict(x=hx, y=hy, len=head[0], h=head[1], rot=2),
        legs=[], flippers=fl, pattern="none", texture="scales", grid=grid, teeth=False))


def fish(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
         body=(80, 40), head=(34, 26), tail=1.0, dorsal=False, color="b",
         belly="w", accent="c", pattern="none", teeth=True, grid=17):
    bx, by = 180, 176
    brx, bry = body
    tail_pts = [(bx - brx * .92, by + 2, 34), (bx - brx * 1.25, by - 30 * tail, 26),
                (bx - brx * 1.45, by - 44 * tail, 6)]
    fl = [(bx + brx * .15, by + bry * .55, bx + brx * .35, by + bry * 1.30, 20, .02),
          (bx - brx * .30, by + bry * .55, bx - brx * .50, by + bry * 1.25, 18, .02)]
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="fish", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -2), neck=[(bx + brx * .6, by, 26)],
        tail=tail_pts, head=dict(x=bx + brx * .78, y=by - 2, len=head[0], h=head[1], rot=0),
        legs=[], flippers=fl, dorsal=dorsal, pattern=pattern, texture="scales",
        grid=grid, teeth=teeth))


def shell(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
          body=(46, 44), color="t", belly="y", accent="n", grid=17):
    bx, by = 190, 186
    brx, bry = body
    return _base(id, cat, ja, en, dj, de, m, kg, period, diet, habitat, dict(
        posture="shell", palette=_p(color, belly, accent),
        body=(bx, by, brx, bry, -8), neck=[(bx + brx, by, 20)], tail=[],
        head=dict(x=bx + brx * 1.1, y=by, len=20, h=12, rot=0),
        legs=[], pattern="none", texture="scales", grid=grid, teeth=False))


def sailback(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
             body=(64, 38), head=(46, 24), sail=64, color="d", belly="i",
             accent="x", pattern="stripes", grid=17):
    art = thero(id, cat, ja, en, dj, de, m, kg, period, diet, habitat,
                body=body, head=head, color=color, belly=belly, accent=accent,
                pattern=pattern, sail=sail, arms=False, grid=grid)
    art["posture"] = "quadruped"
    bx, by, brx, bry, _ = art["body"]
    art["legs"] = [dict(top=(bx - brx * .52, by + bry * .55), len=52, w=20, dx=0),
                   dict(top=(bx + brx * .24, by + bry * .55), len=52, w=20, dx=0),
                   dict(top=(bx - brx * .40, by + bry * .60), len=52, w=22, dx=2),
                   dict(top=(bx + brx * .38, by + bry * .60), len=52, w=22, dx=2)]
    return art
