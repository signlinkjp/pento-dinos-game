"""Write data.js from tools/dinos_all.py + tools/dino_shapes.json.

The shape strings are rasterised from the very drawings the cards use, so a
puzzle board is exactly the animal's silhouette.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dinos_art import PALETTE          # noqa: E402
from dinos_all import SPECS            # noqa: E402

shapes = json.loads((ROOT / "tools" / "dino_shapes.json").read_text())


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


rows = []
for s in SPECS:
    shape = shapes.get(s["id"])
    if not shape:
        raise SystemExit("missing shape for " + s["id"])
    rows.append(
        "[%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s]" % (
            q(s["id"]), q(s["cat"]), q(s["ja"]), q(s["en"]),
            q(s["desc_ja"]), q(s["desc_en"]),
            ("%g" % s["length"]), ("%g" % s["weight"]),
            q(s["period"][0]), q(s["period"][1]),
            q(s["diet"][0]), q(s["diet"][1]),
            q(s["habitat"][0]), q(s["habitat"][1]),
            q(shape),
        )
    )

colors = ",".join(f'{k}:"{v}"' for k, v in PALETTE.items())

body = """// PENTO DINOS — 150 prehistoric animals and 465 boards.
// Every silhouette is original work generated from tools/dinos_all.py and
// tools/dinos_art.py, so each shape string is rasterised straight from the
// same drawing the encyclopedia card uses: a board is exactly the animal.
const RAW=[
%s
];
const COLORS={%s};
const DINOS=RAW.map(([id,category,ja,en,descJa,descEn,length,weight,periodJa,periodEn,dietJa,dietEn,habitatJa,habitatEn,shape])=>({id,category,ja,en,descJa,descEn,length,weight,periodJa,periodEn,dietJa,dietEn,habitatJa,habitatEn,shape}));
""" % (",\n".join(rows), colors)

(ROOT / "data.js").write_text(body)
print("data.js:", len(SPECS), "species,", len(body), "bytes")
