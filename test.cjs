/* PENTO DINOS — everything the app promises, checked without a browser.
 *
 *   node test.cjs
 *
 * 150 species · 465 boards · at most 15 pieces · 7 environments · 12 languages ·
 * a completely free plan · original art on disk · the park map and 150 spots.
 */
const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');

const root = __dirname;
const context = vm.createContext({ console, window: {}, module });
for (const file of ['config.js', 'data.js', 'engine.js', 'pure.js', 'locales.js', 'progression.js', 'photo-credits.js']) {
  vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), context);
}

let failures = [];
const expect = (label, ok, detail = '') => { if (!ok) failures.push(label + (detail ? ' — ' + detail : '')); };

/* ---------- 1. 150 species, 7 environments, complete records ---------- */
const species = vm.runInContext(`DINOS.map(v=>({id:v.id,cat:v.category,ja:v.ja,en:v.en,len:v.length,kg:v.weight,
  pj:v.periodJa,pe:v.periodEn,dj:v.dietJa,de:v.dietEn,hj:v.habitatJa,he:v.habitatEn,shape:v.shape}))`, context);
expect('150 species', species.length === 150, `${species.length}`);
expect('unique ids', new Set(species.map(s => s.id)).size === species.length);
const ENVS = ['森', '草原', '水辺', '砂漠', '火山', '海', '夜'];
const byEnv = {};
for (const s of species) {
  expect('environment ' + s.id, ENVS.includes(s.cat), s.cat);
  byEnv[s.cat] = (byEnv[s.cat] || 0) + 1;
  for (const key of ['ja', 'en', 'pj', 'pe', 'dj', 'de', 'hj', 'he']) {
    expect(`record ${s.id}.${key}`, typeof s[key] === 'string' && s[key].trim().length > 0);
  }
  expect('length ' + s.id, Number.isFinite(s.len) && s.len > 0);
  expect('weight ' + s.id, Number.isFinite(s.kg) && s.kg >= 0);
  expect('shape ' + s.id, typeof s.shape === 'string' && s.shape.split('/').length >= 6);
}
expect('all seven environments used', ENVS.every(e => byEnv[e] >= 8), JSON.stringify(byEnv));

/* ---------- 2. every board: 465 of them, each one solvable and fair ---------- */
const boardReport = vm.runInContext(`(() => {
  let report = [], errors = [], ids = new Set();
  const bands = [[3,5],[6,10],[11,15]];
  const fail = (what, id) => errors.push(what + ' ' + id);
  for (const v of DINOS) {
    for (let l = 0; l < 3; l++) {
      const s = makeStage(v, l);
      if (ids.has(s.id)) fail('duplicate id', s.id);
      ids.add(s.id);
      const area = s.mask.size, n = s.parts.length, avg = area / n;
      if (!connected(new Set(s.mask.keys()))) fail('mask not connected', s.id);
      if (area < 7) fail('board under 7 cells', s.id);
      if (n < bands[l][0] || n > bands[l][1]) fail('piece count ' + n, s.id);
      if (n > 15) fail('over 15 pieces', s.id);
      for (const p of s.parts) {
        if (!connected(new Set(p.cells.map(c => K(...c))))) fail('piece not connected', s.id);
        if (p.cells.length < 3) fail('piece under 3 cells', s.id);
        if (p.cells.length > avg * 2.0001) fail('piece over 2x average', s.id);
        if (p.cells.some(([x, y]) => x < 0 || y < 0)) fail('piece off board', s.id);
      }
      const pieces = s.parts.map(p => ({ cells: p.cells, at: p.at }));
      if (!solved(s, pieces)) fail('reference placement', s.id);
      if (solved(s, startPieces(s))) fail('start state already solved', s.id);
      const partial = pieces.map((p, i) => ({ ...p, at: i === 0 ? null : p.at }));
      if (solved(s, partial)) fail('partial counts as solved', s.id);
      if (!valid(s, partial, 0, pieces[0].at)) fail('valid placement rejected', s.id);
      const covered = new Set();
      for (const p of s.parts) for (const [x, y] of p.cells) covered.add(K(x + p.at[0], y + p.at[1]));
      if (covered.size !== area) fail('solution does not cover the board', s.id);
      report.push([s.id, area, n]);
    }
  }
  for (const v of PURE_STAGES) {
    const s = makePureStage(v);
    if (ids.has(s.id)) fail('duplicate id', s.id);
    ids.add(s.id);
    if (s.mask.size !== 60) fail('pure board is not 60 cells', s.id);
    if (s.parts.length !== 12) fail('pure board is not 12 pieces', s.id);
    const names = s.parts.map(p => p.name).sort().join('');
    if (names !== 'FILNPTUVWXYZ') fail('pure board pieces', s.id);
    if (!solved(s, s.parts.map(p => ({ cells: p.cells, at: p.at })))) fail('pure reference', s.id);
    report.push([s.id, s.mask.size, s.parts.length]);
  }
  return { report, errors, total: report.length, ids: ids.size };
})()`, context);
expect('465 boards', boardReport.total === 465, `${boardReport.total}`);
expect('no board defects', boardReport.errors.length === 0, boardReport.errors.slice(0, 6).join('; '));
expect('15 pure pentomino boards', boardReport.report.filter(r => r[0].startsWith('pentomino-')).length === 15);

/* ---------- 3. completely free, and the paid tier stays a switch ---------- */
const plan = vm.runInContext(`(() => ({
  plan: PENTO_CONFIG.plan, free: isFree(), unlocked: levelUnlocked(),
  cardBefore: cardUnlocked({}, 'trex'),
  cardEasy: cardUnlocked({'trex-0':true}, 'trex'),
  cardNormal: cardUnlocked({'trex-1':true}, 'trex'),
  cardHard: cardUnlocked({'trex-2':true}, 'trex'),
  perAnimal: LEVELS_PER_ANIMAL, cardLevel: CARD_LEVEL,
}))()`, context);
expect('plan is free', plan.plan === 'free' && plan.free === true);
expect('every board open', plan.unlocked === true);
expect('cards need HARD', plan.cardBefore === false && plan.cardEasy === false && plan.cardNormal === false && plan.cardHard === true);
expect('three levels per animal', plan.perAnimal === 3);
const app = fs.readFileSync(path.join(root, 'app.js'), 'utf8');
const htmlSrc = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
expect('no price shown', !/¥|\bPentoPro\b|pro\.js|priceFallback/.test(app) && !/¥/.test(htmlSrc), 'found a price or PRO gate');
expect('no PRO screen', !/PROプラン|PENTO DINOS PRO/.test(app));
expect('no bird leftovers', !/PENTO BIRDS|birds?_|bird\b|鳥/i.test(app), (app.match(/PENTO BIRDS|bird\b|鳥/gi) || []).join(','));
expect('brand', app.includes('PENTO DINOS'));

/* ---------- 4. twelve languages carry every key the app asks for ---------- */
const askedKeys = [...new Set([...app.matchAll(/tr\('((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\)/g)].map(m => m[2]))];
const langCode = `(() => {
  const keys = new Set();
  for (const pair of UI_ROWS.split('\\n')) {
    const line = pair.trim();
    if (line) keys.add(line.split('|')[0]);
  }
  const asked = ${JSON.stringify(askedKeys)};
  const missing = asked.filter(k => !keys.has(k));
  const short = [];
  for (const l of LANGUAGE_KEYS.slice(2)) {
    for (const k of asked) if (!LOCALES[l][k]) short.push(l + ':' + k);
  }
  return { langs: LANGUAGE_KEYS.length, asked: asked.length, missing, short: short.slice(0, 8), shortCount: short.length };
})()`;
const lang = vm.runInContext(langCode, context);
expect('12 languages', lang.langs === 12);
expect('every asked key exists', lang.missing.length === 0, lang.missing.join(', '));
expect('every language translated', lang.shortCount === 0, lang.short.join(', '));

/* ---------- 5. photographs, cut-outs and the 3D park, on disk ---------- */
let photos = 0, cutouts = 0, missingArt = [];
const credits = vm.runInContext('PHOTO_CREDITS', context);
const allowed = /^(CC0|Public domain|CC BY \d\.\d( |$))/;
for (const s of species) {
  const photoPath = path.join(root, 'assets/photos', s.id + '.webp');
  if (fs.existsSync(photoPath)) photos++; else missingArt.push('photo:' + s.id);
  if (fs.existsSync(path.join(root, 'assets/cutouts', s.id + '.webp'))) cutouts++;
  else missingArt.push('cutout:' + s.id);
  const c = credits[s.id];
  expect('credit for ' + s.id, !!c, 'missing');
  if (c) {
    expect('licence allowed ' + s.id, !/\bNC\b|\bND\b/.test(c.license) && /^(CC0|Public domain|CC BY)/.test(c.license), c.license);
    expect('photographer ' + s.id, typeof c.author === 'string' && c.author.length > 1);
    expect('source url ' + s.id, /^https:\/\/(commons\.wikimedia\.org|www\.inaturalist\.org)\//.test(c.source || ''));
    expect('sha256 ' + s.id, /^[0-9a-f]{64}$/.test(c.sha256 || ''));
    if (fs.existsSync(photoPath)) {
      const digest = require('node:crypto').createHash('sha256').update(fs.readFileSync(photoPath)).digest('hex');
      expect('sha256 matches the file ' + s.id, digest === c.sha256);
      expect('photo is a webp ' + s.id, fs.readFileSync(photoPath).slice(8, 12).toString() === 'WEBP');
    }
  }
}
expect('150 encyclopedia photographs', photos === 150, `${photos}`);
expect('150 park cut-outs', cutouts === 150, `${cutouts}`);
expect('no missing media', missingArt.length === 0, missingArt.slice(0, 5).join(','));
const creditCount = Object.keys(credits).length;
expect('150 photo credits', creditCount === 150, `${creditCount}`);
const licences = {};
for (const c of Object.values(credits)) licences[c.license] = (licences[c.license] || 0) + 1;
expect('mostly plain licences', (Object.entries(licences).filter(([k]) => k.startsWith('CC BY-SA')).reduce((n, [, v]) => n + v, 0)) <= 20,
  JSON.stringify(licences));
const credJs = fs.readFileSync(path.join(root, 'photo-credits.js'), 'utf8');
expect('photo-credits.js is generated', credJs.includes('window.PHOTO_CREDITS'));

const park3dSrc = fs.readFileSync(path.join(root, 'park3d.js'), 'utf8');
const zoneKeys = [...park3dSrc.matchAll(/key: '([a-z]+)'/g)].map(m => m[1]);
for (const k of ['sea', 'wetland', 'forest', 'plains', 'desert', 'volcano', 'night']) {
  expect('3D park zone ' + k, zoneKeys.includes(k));
}
expect('3D park has the volcano lava', /lavaLight/.test(park3dSrc) && /crater/.test(park3dSrc));
expect('3D park is Three.js', /THREE/.test(park3dSrc) && fs.existsSync(path.join(root, 'assets/vendor/three.min.js')));
expect('3D park exports DinoPark', /window\.DinoPark\s*=\s*\{/.test(park3dSrc));
expect('3D park stands up the cut-outs', /CUTOUT_DATA/.test(park3dSrc));

/* ---------- 6. shipped pages and the service worker ---------- */
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
for (const f of ['config.js', 'data.js', 'engine.js', 'pure.js', 'locales.js', 'progression.js',
  'photo-credits.js', 'park3d.js', 'assets/vendor/three.min.js', 'app.js']) {
  expect('index loads ' + f, html.includes(f));
}
expect('no 2D park left in the page', !html.includes('park2d.js') && !html.includes('park-data.js'));
expect('book shows the photograph', /mode==='collection'\?cut\(v/.test(app) && /:photo\(v\)/.test(app));
expect('collection uses the 2D cut-out', /class="dino-cut/.test(app));
expect('credits page', /page==='photos'/.test(app));
const sw = fs.readFileSync(path.join(root, 'sw.js'), 'utf8');
for (const f of ['app.js', 'park3d.js', 'photo-credits.js', 'assets/vendor/three.min.js', 'assets/audio/park-theme.mp3']) {
  expect('sw caches ' + f, sw.includes(f));
}
expect('BGM starts quiet', /BGM_VOL=\{low:\.0[0-9]/.test(app) && !/volume=\.16/.test(app), 'default BGM volume is still high');
expect('BGM fades in', /fadeBgm\(bgmLevel\(\),1200\)/.test(app));
expect('bgm file', fs.existsSync(path.join(root, 'assets/audio/park-theme.mp3')));
expect('privacy page', fs.readFileSync(path.join(root, 'privacy.html'), 'utf8').includes('PENTO DINOS'));
expect('manifest', fs.readFileSync(path.join(root, 'manifest.webmanifest'), 'utf8').includes('PENTO DINOS'));

/* ---------- 7. trademark sanity on the names ---------- */
const protectedNames = ['Barney', 'Jurassic Park', 'Godzilla', 'Pokemon', 'Pokémon', 'Dino Run', 'Land Before'];
const text = JSON.stringify(species);
for (const name of protectedNames) expect('no protected name ' + name, !text.includes(name));

/* ---------- report ---------- */
if (failures.length) {
  console.error('FAIL — ' + failures.length + ' problem(s)');
  for (const f of failures.slice(0, 40)) console.error('  · ' + f);
  process.exit(1);
}
const perLevel = boardReport.report.filter(r => !r[0].startsWith('pentomino-'));
console.log('PASS — 150 species · 465 boards · 7 environments · 12 languages · free plan');
console.log('  boards: ' + boardReport.total + ' (450 animal + 15 pure)');
console.log('  cells per board: ' + Math.min(...perLevel.map(r => r[1])) + '–' + Math.max(...perLevel.map(r => r[1])));
console.log('  pieces per board: ' + Math.min(...perLevel.map(r => r[2])) + '–' + Math.max(...perLevel.map(r => r[2])));
console.log('  environments: ' + Object.entries(byEnv).map(([k, v]) => k + ' ' + v).join(' · '));
console.log('  media: ' + photos + ' photographs, ' + cutouts + ' cut-outs, 3D park with ' + zoneKeys.length + ' habitats');
console.log('  licences: ' + Object.entries(licences).map(([k, v]) => k + ' ' + v).join(' · '));
