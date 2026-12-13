#!/usr/bin/env python3
"""Contact sheets of the candidate photographs, for choosing by eye.

    python3 tools/photos_preview.py out.png id1,id2,... [--per-sheet 6]
"""
import io
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools/photos"
UA = "PentoDinos/1.0 (photo sourcing)"


def thumb(url: str, w: int = 320) -> Image.Image | None:
    small = url.replace("/1400px-", f"/{w}px-").replace("/1200px-", f"/{w}px-")
    try:
        req = urllib.request.Request(small, headers={"User-Agent": UA})
        raw = urllib.request.urlopen(req, timeout=40).read()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((320, 240))
        return im
    except Exception:
        return None


def main() -> None:
    out = sys.argv[1]
    ids = sys.argv[2].split(",")
    cw, ch, cols = 330, 265, 5
    sheet = Image.new("RGB", (cols * cw, len(ids) * ch), "white")
    d = ImageDraw.Draw(sheet)
    for r, sid in enumerate(ids):
        path = CACHE / "candidates" / f"{sid}.json"
        rows = json.loads(path.read_text()) if path.exists() else []
        for c in range(cols):
            x, y = c * cw, r * ch
            d.rectangle([x, y, x + cw - 1, y + ch - 1], outline="#bbb")
            if c >= len(rows):
                continue
            row = rows[c]
            im = thumb(row["url"])
            if im:
                sheet.paste(im, (x + 2, y + 18))
            d.text((x + 4, y + 4), f"{sid[:18]} #{c} {row['license']} {row['score']:+d}", fill="black")
            d.text((x + 4, y + 240), row["title"][5:70], fill="#333")
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
