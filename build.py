"""PENTO DINOS — one self-contained HTML (for the game box and quick review).

    python3 build.py      ->  PENTO-DINOS-v1.0.0.html

The encyclopedia cards, park cut-outs, park map, fonts and BGM are inlined as
data URLs, so the single file runs offline with no server and no asset folder.
"""
from pathlib import Path
import base64
import json

p = Path(__file__).parent
OUT = 'PENTO-DINOS-v1.0.0.html'


def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


s = (p / 'index.html').read_text().replace(
    '<link rel="stylesheet" href="style.css">', '<style>' + (p / 'style.css').read_text() + '</style>')

cards = {f.stem: 'data:image/webp;base64,' + b64(f) for f in (p / 'assets/dinos').glob('*.webp')}
cuts = {f.stem: 'data:image/webp;base64,' + b64(f) for f in (p / 'assets/cutouts').glob('*.webp')}
park = 'data:image/webp;base64,' + b64(p / 'assets/park/dino-park.webp')

s = s.replace('<script src="park2d.js"></script>',
              '<script>window.DINO_ART=' + json.dumps(cards) + ';</script>'
              '<script>window.CUTOUT_DATA=' + json.dumps(cuts) + ';</script>'
              '<script>DINO_PARK.art=' + json.dumps(park) + ';</script>'
              '<script src="park2d.js"></script>')
for f in (p / 'assets/fonts').glob('*.woff2'):
    s = s.replace(f"url('assets/fonts/{f.name}')", "url(data:font/woff2;base64," + b64(f) + ")")
for n in ('config.js', 'data.js', 'engine.js', 'pure.js', 'locales.js', 'progression.js', 'park-data.js', 'park2d.js', 'app.js'):
    s = s.replace(f'<script src="{n}"></script>', '<script>' + (p / n).read_text() + '</script>')
# the park theme is inlined too, so the single file carries its own BGM
for f in (p / 'assets/audio').glob('*.mp3'):
    s = s.replace(f'assets/audio/{f.name}', 'data:audio/mpeg;base64,' + b64(f))
s = s.replace('<script>if("serviceWorker"', '<script>if(false && "serviceWorker"')
(p / OUT).write_text(s)
print('wrote', OUT, len(s), 'chars')
