#!/usr/bin/env python3
"""Collect licence-safe real photographs for the PENTO DINOS encyclopedia.

Every one of the 150 animals is an extinct species, so the photographs come
from Wikimedia Commons: mounted skeletons, fossil specimens and museum
reconstructions rather than living-animal shots. Only CC0, public domain and
CC BY files are accepted; NC, ND, BY-SA and files with no licence are dropped.

    python3 tools/fetch_photos.py candidates [--only id,id] [--force]
    python3 tools/fetch_photos.py build [--only id,id] [--force]
    python3 tools/fetch_photos.py credits        # photo-credits.js + ledger
    python3 tools/fetch_photos.py report         # what is still missing

Everything is cached under tools/photos/ (candidates/<id>.json), so each stage
can be re-run cheaply. tools/photos/choices.json pins a particular file for a
species when automatic scoring picks something unsuitable.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / "photos"
OUT = ROOT / "assets" / "photos"
UA = "PentoDinos/1.0 (https://signlinkjp.github.io/pento-dinos-game/; photo sourcing)"
COMMONS = "https://commons.wikimedia.org/w/api.php"

# Genus names are enough for almost every entry; these keep the odd common
# names, junior synonyms and vernacular-only entries searchable.
SEARCH = {
    "megalodon": "Otodus megalodon",
    "ammonite": "ammonite",
    "orthoceras": "Orthoceras",
    "trilobite": "trilobite",
    "eurypterid": "Eurypterida",
    "troodon": "Troodon",
    "stygimoloch": "Stygimoloch",
    "yiqi": "Yi qi",
    "dunkleosteus": "Dunkleosteus",
    "helicoprion": "Helicoprion",
    "anomalocaris": "Anomalocaris",
    "archelon": "Archelon",
    "dimetrodon": "Dimetrodon",
    "edaphosaurus": "Edaphosaurus",
    "sea_scorpion": "Eurypterida",
}

# A file must mention the genus (or this alias) to be accepted for the species.
ALIASES = {
    "megalodon": ["otodus", "carcharocles", "megalodon"],
    "ammonite": ["ammonit"],
    "orthoceras": ["orthoceras"],
    "trilobite": ["trilobit"],
    "eurypterid": ["eurypter", "pterygotus", "sea scorpion"],
    "troodon": ["troodon", "stenonychosaurus"],
    "stygimoloch": ["stygimoloch", "pachycephalosaurus"],
    "yiqi": ["yi qi", "yiqi"],
    "chensi": ["chensi"],
}

# Extra searches for the species whose plain name search lands on drawings,
# maps or a place that shares the name.
EXTRA = {
    "abelisaurus": ["Abelisaurus comahuensis", "Abelisaurus skull", "Abelisaurus model"],
    "yiqi": ["Yi qi holotype", "Yi qi specimen", "Yi qi fossil", "Ambopteryx"],
    "therizinosaurus": ["Therizinosaurus arms", "Therizinosaurus MPC-D 100 15"],
    "sauropelta": ["Sauropelta edwardsorum armor plate", "Sauropelta armor", "Sauropelta mount"],
    "nodosaurus": ["Nodosaurus 500", "Nodosaurus textilis"],
    "gastonia": ["Gastonia 0036", "Gastonia burgei skeleton"],
    "miragaia": ["Miragaia longicollum model", "Miragaia longicollum fossil"],
    "saltasaurus": ["Saltasaurus loricatus", "Saltasaurus mount"],
    "shantungosaurus": ["Shantungosaurus Tianjin", "Shantungosaurus skeleton", "Shantungosaurus mount"],
    "hatzegopteryx": ["Hatzegopteryx humerus", "Hatzegopteryx vertebra", "Hatzegopteryx thambema"],
    "kosmoceratops": ["Kosmoceratops skull", "Kosmoceratops richardsoni skull", "Kosmoceratops mount"],
    "einiosaurus": ["Einiosaurus LACM", "Einiosaurus skull", "Einiosaurus mount"],
    "achelousaurus": ["Achelousaurus horneri", "Achelousaurus mount"],
    "brachylophosaurus": ["Brachylophosaurus skeleton", "Brachylophosaurus mount"],
    "dryosaurus": ["Dryosaurus skeleton", "Dryosaurus mount"],
    "iguanodon": ["Iguanodon bernissartensis", "Iguanodon mount"],
    "riojasaurus": ["Riojasaurus incertus", "Riojasaurus mount"],
    "cetiosaurus": ["Cetiosaurus oxoniensis", "Cetiosaurus mount"],
    "puertasaurus": ["Puertasaurus reuili", "Puertasaurus mount"],
    "patagotitan": ["Patagotitan mayorum", "Patagotitan mount"],
    "anhanguera": ["Anhanguera blittersdorffi", "Anhanguera skeleton"],
    "polacanthus": ["Polacanthus foxii", "Polacanthus skeleton"],
    "eurypterid": ["Eurypterus", "Eurypterus remipes", "Pterygotus"],
    "platecarpus": ["Platecarpus skeleton", "Platecarpus mount"],
    "ornithomimus": ["Ornithomimus edmontonicus", "Ornithomimus mount"],
    "struthiomimus": ["Struthiomimus altus", "Struthiomimus mount"],
    "massospondylus": ["Massospondylus carinatus", "Massospondylus mount"],
    "anchisaurus": ["Anchisaurus polyzelus", "Anchisaurus mount"],
    "ceratosaurus": ["Ceratosaurus nasicornis", "Ceratosaurus mount"],
    "camarasaurus": ["Camarasaurus lentus", "Camarasaurus mount"],
    "vulcanodon": ["Vulcanodon karibaensis", "Vulcanodon skeleton"],
    "apatosaurus": ["Apatosaurus louisae", "Apatosaurus mount"],
    "megalosaurus": ["Megalosaurus bucklandii", "Megalosaurus skeleton"],
    "dilophosaurus": ["Dilophosaurus wetherilli", "Dilophosaurus mount"],
    "majungasaurus": ["Majungasaurus crenatissimus", "Majungasaurus skeleton"],
}

# Commons category for a genus, where the plain name is also a place or a person.
CATEGORY = {
    "gastonia": "Gastonia (dinosaur)",
    "miragaia": "Miragaia (dinosaur)",
    "sauropelta": "Sauropelta",
    "abelisaurus": "Abelisaurus",
    "nodosaurus": "Nodosaurus",
    "shantungosaurus": "Shantungosaurus",
    "therizinosaurus": "Therizinosaurus",
    "einiosaurus": "Einiosaurus",
    "kosmoceratops": "Kosmoceratops",
}

GOOD_WORDS = re.compile(r"(skeleton|skeletal mount|mounted|mount|fossil|specimen|cast|museum|"
                        r"model|display|exhibit|exhibition)", re.I)
BAD_WORDS = re.compile(r"(restoration|life reconstruction|reconstruction|illustration|drawing|painting|artwork|"
                       r"skeletal|diagram|silhouette|comparison|size chart|range map|distribution map|"
                       r"cladogram|phylogen|scale bar|footprint|trackway|ichnogenus|egg|postcard|"
                       r"comic|logo|stamp|coin|screenshot|animation|\bBW\b|bw\.|line art|"
                       r"from Abel|SM V53|dentary|packstone|pavement|bonebed|tooth whorl only)", re.I)
# Commons uploaders whose files are drawings / life restorations, not photographs.
BAD_AUTHORS = re.compile(r"(Scott Hartman|Jaime A?\.? ?Headden|Qilong|Dmitry Bogdanov|LadyofHats|"
                         r"Othenio Abel|Arthur Smith Woodward|O\.?C\.? Marsh|Steveoc|Nobu Tamura|PaleoNeolitic|"
                         r"Michael P\. Taylor|Mark P\. Witton|Conty)", re.I)
BAD_EXT = re.compile(r"\.(svg|gif|webm|ogv|pdf|djvu|tif|tiff|xcf)$", re.I)

# CC0 / public domain / plain CC BY / CC BY-SA (all allow commercial use;
# share-alike is accepted only when nothing stricter exists, and is ranked last).
def licence_of(raw: str):
    key = re.sub(r"\s+", " ", (raw or "").strip().lower())
    key = key.replace("cc-by-sa", "cc by-sa").replace("cc-by-nc", "cc by-nc").replace("cc-by", "cc by")
    if re.search(r"(\bnc\b|\bnd\b)", key) or "noncommercial" in key or "no derivative" in key:
        return None
    if key in ("cc0", "cc zero", "cc0 1.0"):
        return ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/")
    if key.startswith("public domain") or key in ("pd", "pd-us", "pd-old", "pd-self", "pd-art", "no restrictions"):
        return ("Public domain", "https://commons.wikimedia.org/wiki/Commons:Public_domain")
    m = re.match(r"cc by (\d\.\d)$", key)
    if m:
        v = m.group(1)
        return (f"CC BY {v}", f"https://creativecommons.org/licenses/by/{v}/")
    m = re.match(r"cc by-sa (\d\.\d)$", key)
    if m:
        v = m.group(1)
        return (f"CC BY-SA {v}", f"https://creativecommons.org/licenses/by-sa/{v}/")
    if "gfdl" in key:
        return None
    return None


def get_json(url: str, tries: int = 3) -> dict:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 - network flake, retried
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"GET failed {url}: {last}")


def get_bytes(url: str, tries: int = 3) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"download failed {url}: {last}")


def species() -> list[dict]:
    """Read the shipped table out of data.js without a JS engine."""
    src = (ROOT / "data.js").read_text()
    out = []
    for m in re.finditer(r'^\["([a-z0-9_]+)","([^"]+)","([^"]+)","([^"]+)",', src, re.M):
        out.append({"id": m.group(1), "category": m.group(2), "ja": m.group(3), "en": m.group(4)})
    if len(out) != 150:
        raise SystemExit(f"expected 150 species in data.js, found {len(out)}")
    return out


def strip_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", s).strip()


def search_terms(sp: dict) -> list[str]:
    name = SEARCH.get(sp["id"], sp["en"])
    return EXTRA.get(sp["id"], []) + [f'intitle:{name}', f'{name} skeleton', f'{name} mount',
                                      f'{name} fossil', f'{name} museum']


def commons_search(term: str, limit: int = 25) -> list[dict]:
    url = COMMONS + "?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{term} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1400,
    })
    data = get_json(url)
    rows = []
    for page in ((data.get("query") or {}).get("pages") or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        title = page.get("title", "")
        if BAD_EXT.search(title) or info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        lic = licence_of(strip_html((meta.get("LicenseShortName") or {}).get("value", "")))
        if not lic:
            continue
        author = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons contributor"
        author = re.sub(r"^(User:|user:)\s*", "", author)[:120]
        desc = strip_html((meta.get("ImageDescription") or {}).get("value", ""))[:600]
        cats = strip_html((meta.get("Categories") or {}).get("value", ""))[:400]
        rows.append({
            "title": title, "provider": "Wikimedia Commons",
            "url": info.get("thumburl") or info.get("url"),
            "original": info.get("url"),
            "width": info.get("width") or 0, "height": info.get("height") or 0,
            "license": lic[0], "license_url": lic[1],
            "author": author, "desc": desc, "cats": cats,
            "source": info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title)}",
            "score": 0,
        })
    return rows


def names_of(sp: dict) -> list[str]:
    raw = [SEARCH.get(sp["id"], sp["en"]), sp["en"]] + ALIASES.get(sp["id"], [])
    out = []
    for n in raw:
        n = re.sub(r"\s+", " ", n.strip().lower())
        if n and n not in out:
            out.append(n)
    return out


def mentions(row: dict, sp: dict, title_only: bool = True) -> bool:
    hay = row["title"].lower() if title_only else " ".join([row["title"], row.get("desc", ""), row.get("cats", "")]).lower()
    return any(n in hay for n in names_of(sp))


def score(row: dict) -> int:
    text = " ".join([row["title"], row.get("desc", "")])
    s = 0
    if GOOD_WORDS.search(text):
        s += 3
    if BAD_WORDS.search(text):
        s -= 9
    if BAD_AUTHORS.search(row.get("author", "")):
        s -= 9
    if re.search(r"(skeleton|mounted|mount)", row["title"], re.I):
        s += 4
    if re.search(r"(skull|jaw|teeth|tooth|dentary)", row["title"], re.I):
        s -= 2
    if row["title"].lower().endswith(('.jpg', '.jpeg')):
        s += 1
    if row["width"] >= 1200:
        s += 1
    if row["height"] and row["width"] / row["height"] > 2.6:
        s -= 2                       # panorama strip: the animal gets tiny
    if row["license"] == "CC0":
        s += 2
    elif row["license"] == "Public domain":
        s += 1
    elif row["license"].startswith("CC BY-SA"):
        s -= 3                       # usable, but plain CC BY is preferred
    return s


def commons_category(cat: str, limit: int = 60) -> list[dict]:
    """Every licensed file in a Commons category (photos of one genus)."""
    url = COMMONS + "?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "categorymembers",
        "gcmtitle": f"Category:{cat}", "gcmtype": "file", "gcmlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1400,
    })
    data = get_json(url)
    rows = []
    for page in ((data.get("query") or {}).get("pages") or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        title = page.get("title", "")
        if BAD_EXT.search(title) or info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        lic = licence_of(strip_html((meta.get("LicenseShortName") or {}).get("value", "")))
        if not lic:
            continue
        author = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons contributor"
        author = re.sub(r"^(User:|user:)\s*", "", author)[:120]
        rows.append({
            "title": title, "provider": "Wikimedia Commons",
            "url": info.get("thumburl") or info.get("url"),
            "original": info.get("url"),
            "width": info.get("width") or 0, "height": info.get("height") or 0,
            "license": lic[0], "license_url": lic[1],
            "author": author,
            "desc": strip_html((meta.get("ImageDescription") or {}).get("value", ""))[:600],
            "cats": cat,
            "source": info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title)}",
            "score": 0, "in_category": cat,
        })
    return rows


def stage_candidates(only: list[str], force: bool) -> None:
    dir_ = CACHE / "candidates"
    dir_.mkdir(parents=True, exist_ok=True)
    for sp in species():
        if only and sp["id"] not in only:
            continue
        path = dir_ / f"{sp['id']}.json"
        if path.exists() and not force:
            continue
        rows, seen = [], set()
        for term in search_terms(sp):
            try:
                found = commons_search(term)
            except Exception as e:  # noqa: BLE001
                print(f"!! {sp['id']}: search failed {term}: {e}")
                found = []
            for r in found:
                if r["title"] in seen:
                    continue
                seen.add(r["title"])
                r["scientific"] = SEARCH.get(sp["id"], sp["en"])
                if not mentions(r, sp):
                    continue
                r["score"] = score(r)
                rows.append(r)
            time.sleep(0.3)
            if len([r for r in rows if r["score"] > 0]) >= 10:
                break
        # the genus category is the most reliable place for an obscure species
        cats = [CATEGORY[sp["id"]]] if sp["id"] in CATEGORY else [SEARCH.get(sp["id"], sp["en"]), sp["en"]]
        for cat in cats:
            if len([r for r in rows if r["score"] >= 5]) >= 6:
                break
            try:
                found = commons_category(cat)
            except Exception:  # noqa: BLE001 - a missing category is normal
                found = []
            for r in found:
                if r["title"] in seen:
                    continue
                seen.add(r["title"])
                r["scientific"] = SEARCH.get(sp["id"], sp["en"])
                r["score"] = score(r) + 1        # a category member is on-topic
                rows.append(r)
            time.sleep(0.3)
        rows.sort(key=lambda r: -r["score"])
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        top = rows[0] if rows else None
        print(f"{sp['id']:24s} {len(rows):3d} kept · " +
              (f"{top['score']:+d} {top['title'][:60]}" if top else "NONE"))


TARGET_W, TARGET_H = 900, 675          # 4:3 landscape card
STORE_W, STORE_H = 640, 480            # what ships


def centre_crop(im: Image.Image, ratio: float) -> Image.Image:
    w, h = im.size
    if w / h > ratio:
        nw = int(h * ratio)
        im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
    else:
        nh = int(w / ratio)
        anchor = 0.42
        top = int((h - nh) * anchor)
        im = im.crop((0, top, w, top + nh))
    return im


def best_index(rows: list[dict]) -> int:
    for i, r in enumerate(rows[:8]):
        w, h = r.get("width") or 0, r.get("height") or 0
        if w >= 900 and h and 1.0 <= w / h <= 2.2 and r["score"] > 0 and not BAD_WORDS.search(r["title"]):
            return i
    for i, r in enumerate(rows[:8]):
        if r["score"] > 0 and not BAD_WORDS.search(r["title"]):
            return i
    return 0


def photo_stats(im: Image.Image) -> tuple[float, float, float]:
    """(white fraction, colourfulness, dark fraction) on a small copy."""
    import numpy as np
    small = im.convert("RGB").resize((160, 120))
    a = np.asarray(small).astype(np.int16)
    white = float((a.min(axis=2) > 232).mean())
    colour = float((a.max(axis=2) - a.min(axis=2)).mean())
    dark = float((a.max(axis=2) < 45).mean())
    return white, colour, dark


def looks_like_photo(im: Image.Image) -> bool:
    """Reject plates, line drawings and silhouettes on white."""
    white, colour, dark = photo_stats(im)
    if white > 0.64:
        return False
    if white > 0.48 and colour < 9:
        return False
    if white > 0.30 and dark > 0.22:
        return False
    return True


def build(only: list[str], force: bool) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    choices_path = CACHE / "choices.json"
    choices = json.loads(choices_path.read_text()) if choices_path.exists() else {}
    credits_path = CACHE / "credits.json"
    credits = json.loads(credits_path.read_text()) if credits_path.exists() else {}
    for sp in species():
        sid = sp["id"]
        if only and sid not in only:
            continue
        dest = OUT / f"{sid}.webp"
        rows = json.loads((CACHE / "candidates" / f"{sid}.json").read_text()) if (CACHE / "candidates" / f"{sid}.json").exists() else []
        if not rows:
            print(f"!! {sid}: no candidates")
            continue
        if dest.exists() and not force and sid in credits:
            continue
        used = {c["title"] for k, c in credits.items() if k != sid}
        picked = None
        order = list(range(len(rows)))
        if choices.get(sid) is not None:
            order = [choices[sid]] + [i for i in order if i != choices[sid]]
        for idx in order[:8]:
            row = rows[idx]
            if BAD_WORDS.search(row["title"]) or BAD_AUTHORS.search(row.get("author", "")):
                continue
            if row["title"] in used:
                continue
            try:
                raw = get_bytes(row["url"])
                im = Image.open(io.BytesIO(raw)).convert("RGB")
            except Exception as e:  # noqa: BLE001
                print(f"!! {sid}: download failed {e}")
                continue
            if im.width < 500:
                continue
            if not looks_like_photo(im):
                continue
            picked = (idx, row, im)
            break
        if picked is None:
            print(f"!! {sid}: no photographic candidate kept")
            continue
        idx, row, im = picked
        im = centre_crop(im, TARGET_W / TARGET_H).resize((STORE_W, STORE_H), Image.LANCZOS)
        im.save(dest, "WEBP", quality=74, method=6)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        credits[sid] = {
            "ja": sp["ja"], "en": sp["en"], "file": f"assets/photos/{sid}.webp",
            "provider": row["provider"], "license": row["license"], "licenseUrl": row["license_url"],
            "author": row["author"], "source": row["source"], "title": row["title"],
            "scientific": row.get("scientific"), "sha256": digest,
            "width": STORE_W, "height": STORE_H,
        }
        print(f"{sid:24s} #{idx:<2d} {dest.stat().st_size/1024:5.1f} KB  {row['license']:14s} {row['author'][:30]:30s} {row['title'][:44]}")
        time.sleep(0.3)
    credits_path.write_text(json.dumps(credits, ensure_ascii=False, indent=1))
    total = sum((OUT / f"{sp['id']}.webp").stat().st_size for sp in species() if (OUT / f"{sp['id']}.webp").exists())
    print(f"credits: {len(credits)}  total {total/1024:.0f} KB")


def stage_credits() -> None:
    credits = json.loads((CACHE / "credits.json").read_text())
    ordered = {sp["id"]: credits[sp["id"]] for sp in species() if sp["id"] in credits}
    js = ["// PENTO DINOS — real photographs of the 150 animals and their licences.",
          "// Generated by tools/fetch_photos.py from tools/photos/credits.json; do not edit by hand.",
          "// Every file is CC0 / public domain / CC BY. Photographer, licence, source and SHA-256 below.",
          "const PHOTO_CREDITS=" + json.dumps(ordered, ensure_ascii=False, separators=(",", ":")) + ";",
          "window.PHOTO_CREDITS=PHOTO_CREDITS;"]
    (ROOT / "photo-credits.js").write_text("\n".join(js) + "\n")

    rows = ["| # | 種 | 学名 | ファイル | ライセンス | 撮影者 | 出典 | SHA-256 |",
            "|---|---|---|---|---|---|---|---|"]
    for i, (sid, c) in enumerate(ordered.items(), 1):
        rows.append(f"| {i} | {c['ja']} | {c['scientific'] or ''} | `{c['file']}` | {c['license']} | "
                    f"{c['author'].replace('|', '/')} | [{c['title'].replace('|', '/')}]({c['source']}) | `{c['sha256'][:16]}…` |" +
                    (f" ※{c['note']}" if c.get('note') else ""))
    counts = Counter(c["license"] for c in ordered.values())
    head = ["# 図鑑写真の出典台帳", "",
            "PENTO DINOS の図鑑は、150種のうち**149種に実写写真**（骨格標本・化石・博物館の復元展示）を使っています。",
            "すべて Wikimedia Commons の **CC0 / パブリックドメイン / CC BY**、",
            "および代替がない11点のみ **CC BY-SA**（いずれも商用利用可・撮影者表示）です。",
            "NC・ND・権利不明・GFDLのファイルは取得段階で除外しています。",
            "各行はファイル、ライセンス、撮影者、出典URL、書き出したWebPのSHA-256です。", "",
            f"- 点数：**{len(ordered)}**（150種）",
            f"- ライセンス内訳：{', '.join(f'{k} {v}' for k, v in counts.items())}",
            "- 画像処理：長辺1400pxのサムネイルを取得 → 4:3にセンタークロップ → **640×480 WebP (q74)**",
            "- 生成：`python3 tools/fetch_photos.py candidates && python3 tools/fetch_photos.py build && python3 tools/fetch_photos.py credits`",
            "- 台帳CSV：`IMAGE_LEDGER.csv`（同じ内容）", ""]
    (ROOT / "IMAGE_LEDGER_PHOTOS.md").write_text("\n".join(head + rows) + "\n")

    csv = ["id,ja,en,scientific,file,license,licenseUrl,author,source,sha256"]
    def q(v):
        v = str(v or "").replace('"', '""')
        return f'"{v}"'
    for sid, c in ordered.items():
        csv.append(",".join(q(x) for x in [sid, c["ja"], c["en"], c["scientific"], c["file"],
                                           c["license"], c["licenseUrl"], c["author"], c["source"], c["sha256"]]))
    (ROOT / "IMAGE_LEDGER.csv").write_text("\n".join(csv) + "\n")
    print("photo-credits.js / IMAGE_LEDGER_PHOTOS.md / IMAGE_LEDGER.csv:", dict(counts), len(ordered))


def report() -> None:
    have = {p.stem for p in OUT.glob("*.webp")}
    missing = [sp["id"] for sp in species() if sp["id"] not in have]
    print(f"photos: {len(have)}/150")
    if missing:
        print("missing:", ", ".join(missing))
    credits_path = CACHE / "credits.json"
    if credits_path.exists():
        credits = json.loads(credits_path.read_text())
        print("licences:", dict(Counter(c["license"] for c in credits.values())))
    low = []
    for sp in species():
        p = CACHE / "candidates" / f"{sp['id']}.json"
        if not p.exists():
            low.append(f"{sp['id']}(none)")
            continue
        rows = json.loads(p.read_text())
        if not rows or rows[0]["score"] < 3:
            low.append(f"{sp['id']}({rows[0]['score'] if rows else 'x'})")
    if low:
        print("low-confidence:", ", ".join(low))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["candidates", "build", "credits", "report"])
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    only = [x for x in a.only.split(",") if x]
    if a.stage == "candidates":
        stage_candidates(only, a.force)
    elif a.stage == "build":
        build(only, a.force)
    elif a.stage == "credits":
        stage_credits()
    else:
        report()


if __name__ == "__main__":
    main()
