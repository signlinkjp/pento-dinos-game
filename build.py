"""PENTO DINOS — one self-contained HTML (for the game box and quick review).

    python3 build.py      ->  PENTO-DINOS-v1.0.0.html

The 150 encyclopedia photographs, the park cut-outs, fonts, BGM and Three.js
are inlined as data URLs, so the single file runs offline with no server and
no asset folder.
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

photos = {f.stem: 'data:image/webp;base64,' + b64(f) for f in sorted((p / 'assets/photos').glob('*.webp'))}
cuts = {f.stem: 'data:image/webp;base64,' + b64(f) for f in (p / 'assets/cutouts').glob('*.webp')}

s = s.replace('<script src="photo-credits.js"></script>',
              '<script>window.PHOTO_DATA=' + json.dumps(photos) + ';</script>'
              '<script>window.CUTOUT_DATA=' + json.dumps(cuts) + ';</script>'
              '<script>' + (p / 'photo-credits.js').read_text() + '</script>')
s = s.replace('<script src="assets/vendor/three.min.js"></script>',
              '<script>' + (p / 'assets/vendor/three.min.js').read_text() + '</script>')
for f in (p / 'assets/fonts').glob('*.woff2'):
    s = s.replace(f"url('assets/fonts/{f.name}')", "url(data:font/woff2;base64," + b64(f) + ")")
for n in ('config.js', 'data.js', 'engine.js', 'pure.js', 'locales.js', 'progression.js', 'park3d.js', 'app.js'):
    s = s.replace(f'<script src="{n}"></script>', '<script>' + (p / n).read_text() + '</script>')
# the park theme is inlined too, so the single file carries its own BGM
for f in (p / 'assets/audio').glob('*.mp3'):
    s = s.replace(f'assets/audio/{f.name}', 'data:audio/mpeg;base64,' + b64(f))
s = s.replace('<script>if("serviceWorker"', '<script>if(false && "serviceWorker"')
(p / OUT).write_text(s)
print('wrote', OUT, len(s), 'chars', f'{len(s)/1024/1024:.1f} MB')
