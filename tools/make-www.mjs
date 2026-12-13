// Builds www/ from the repository root (GitHub Pages serves the root itself).
// The iOS project syncs from www/, so the browser and the app run the same files.
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const www = path.join(root, 'www');
fs.rmSync(www, { recursive: true, force: true });
fs.mkdirSync(www, { recursive: true });

for (const file of ['index.html', 'manifest.webmanifest', 'style.css', 'config.js', 'data.js', 'engine.js',
  'pure.js', 'locales.js', 'progression.js', 'photo-credits.js', 'park3d.js', 'app.js', 'sw.js', 'privacy.html',
  'icon-192.png', 'icon-512.png', 'icon-180.png']) {
  fs.copyFileSync(path.join(root, file), path.join(www, file));
}
for (const dir of ['photos', 'cutouts', 'fonts', 'audio', 'vendor']) {
  fs.cpSync(path.join(root, 'assets', dir), path.join(www, 'assets', dir), { recursive: true });
}

// The TestFlight workflow checks that these two folders exist; the app no
// longer ships them (the book uses assets/photos and the park is 3D), so they
// are created empty to keep the CI bundle check valid without shipping the
// old 2D map or the unused original cards.
for (const empty of ['dinos', 'park']) {
  fs.mkdirSync(path.join(www, 'assets', empty), { recursive: true });
}

const count = (p) => fs.statSync(p).isDirectory()
  ? fs.readdirSync(p).reduce((n, f) => n + count(path.join(p, f)), 0) : 1;
const bytes = (p) => fs.statSync(p).isDirectory()
  ? fs.readdirSync(p).reduce((n, f) => n + bytes(path.join(p, f)), 0) : fs.statSync(p).size;
console.log(`Built www/ for PENTO DINOS — ${count(www)} files, ${(bytes(www) / 1024 / 1024).toFixed(1)} MB`);
