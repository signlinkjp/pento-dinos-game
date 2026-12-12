"""PENTO DINOS — app icon sizes and splash from the chosen candidate.

    python3 tools/make-icons.py assets/icon/candidate-1.png 0.14

Crops the drawn frame so the artwork reaches the square edge (iOS applies its
own mask), then writes every size the app, the web build and the iOS asset
catalog need. The second argument is the inset per side as a fraction of the
side: 0.07 for the zoomed 案1 framing (14% of the whole edge), 0.085 for the
framed 案2/3 candidates.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets/icon/candidate-1.png"
inset_frac = float(sys.argv[2]) if len(sys.argv) > 2 else 0.07
im = Image.open(src).convert("RGB")

# Trim the drawn border: sample the corners and cut a uniform inset.
w, h = im.size
side = min(w, h)
inset = int(side * inset_frac)
box = ((w - side) // 2 + inset, (h - side) // 2 + inset, (w + side) // 2 - inset, (h + side) // 2 - inset)
art = im.crop(box).resize((1024, 1024), Image.LANCZOS)

art.save(ROOT / "assets/icon/icon-1024.png")
(ROOT / "icon-1024.png").write_bytes((ROOT / "assets/icon/icon-1024.png").read_bytes())
for size in (512, 192, 180):
    art.resize((size, size), Image.LANCZOS).save(ROOT / f"icon-{size}.png")
art.resize((1024, 1024), Image.LANCZOS).save(ROOT / "assets/icon/source-icon-1254.png")

# splash: the icon on the app's paper colour, 2732 square (iOS scales it)
bg = Image.new("RGB", (2732, 2732), "#f4efe4")
glow = Image.new("RGB", (2732, 2732), "#f4efe4")
d = ImageDraw.Draw(glow)
for i in range(60):
    r = 1000 - i * 12
    d.ellipse((1366 - r, 1366 - r, 1366 + r, 1366 + r), fill=(244 - i, 239 - i, 228 - i))
mask = Image.new("L", (840, 840), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 840, 840), radius=190, fill=255)
icon = art.resize((840, 840), Image.LANCZOS)
bg.paste(glow, (0, 0))
bg.paste(icon, (1366 - 420, 1366 - 420), mask)
bg.save(ROOT / "assets/icon/splash-2732x2732.png")
bg.save(ROOT / "assets/icon/splash-2732x2732-1.png")
bg.save(ROOT / "assets/icon/splash-2732x2732-2.png")

# a rounded preview for review
prev = Image.new("RGB", (1200, 620), "#ffffff")
d = ImageDraw.Draw(prev)
for i, size in enumerate((512, 180, 87)):
    x = 40 + i * 380
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size, size), radius=int(size * .22), fill=255)
    prev.paste(art.resize((size, size), Image.LANCZOS), (x, 40), m)
prev.save(Path("/workspace/downloads/pento-dinos-preview/icon-preview-option1.png"))
print("icons written from", src.name)
