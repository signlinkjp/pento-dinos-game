/* PENTO DINOS — the illustrated dinosaur park.
 *
 * One painted map (assets/park/dino-park.webp, 2400 x 1400) holds all seven
 * environments. Animals only appear once their HARD board is cleared, and each
 * one stands at its own resting place in its own environment (park-data.js).
 *
 *   one finger   pan
 *   two fingers  pinch to zoom (and pan)
 *   tap          a bubble, a card and a little movement
 *   chips        fly the camera to an environment
 *
 * The module owns its DOM and its frame loop, and unmount() releases both.
 */
window.DinoPark = (() => {
  const data = typeof DINO_PARK !== 'undefined' ? DINO_PARK : { w: 2400, h: 1400, zones: [], spots: {} };
  let host = null, view = null, world = null, api = null;
  let animals = [], opts = null, selected = null, card = null;
  const state = { x: 0, y: 0, k: 1, min: .4, max: 2.6 };
  let fitK = 1, pointers = new Map(), drag = null, pinch = null, moved = false, downAt = 0;

  function tr(a, b) { return opts && opts.tr ? opts.tr(a, b) : a; }

  function apply() {
    world.style.transform = `translate3d(${state.x}px,${state.y}px,0) scale(${state.k})`;
  }

  function clamp() {
    const vw = view.clientWidth, vh = view.clientHeight;
    const w = data.w * state.k, h = data.h * state.k;
    // the map always covers the view, so no empty band can show at an edge
    const mx = Math.max(0, (w - vw) / 2) * 0;
    const my = Math.max(0, (h - vh) / 2) * 0;
    state.x = Math.min(mx, Math.max(vw - w + mx, state.x));
    state.y = Math.min(my, Math.max(vh - h + my, state.y));
  }

  function fit() {
    const vw = view.clientWidth, vh = view.clientHeight;
    fitK = Math.max(vw / data.w, vh / data.h) * 1.18;
    state.k = fitK;
    state.min = fitK * .92;
    state.max = fitK * 3.2;
    state.x = (vw - data.w * state.k) / 2;
    state.y = (vh - data.h * state.k) / 2;
    // start over the animals that are actually in the park (their centroid),
    // falling back to the middle of the map when the park is still empty
    let cx = data.w / 2, cy = data.h / 2, n = 0, sx = 0, sy = 0;
    for (const a of animals) {
      const spot = data.spots[a.id];
      if (!spot) continue;
      sx += spot[0]; sy += spot[1]; n++;
    }
    if (n) { cx = sx / n; cy = sy / n; }
    state.x = vw / 2 - cx * state.k;
    state.y = vh * .5 - cy * state.k;
    clamp();
    apply();
  }

  function flyTo(key) {
    const z = data.zones.find(z => z.key === key);
    if (!z) return;
    const members = animals.filter(a => a.key === key && data.spots[a.id]);
    let cx = z.x + z.w / 2, cy = z.y + z.h / 2;
    if (members.length) {
      cx = members.reduce((n, a) => n + data.spots[a.id][0], 0) / members.length;
      cy = members.reduce((n, a) => n + data.spots[a.id][1], 0) / members.length;
    }
    const vw = view.clientWidth, vh = view.clientHeight;
    state.k = Math.min(state.max, Math.max(state.min, fitK * 2.1));
    state.x = vw / 2 - cx * state.k;
    state.y = vh * .52 - cy * state.k;
    clamp();
    world.style.transition = 'transform .55s cubic-bezier(.22,.7,.28,1)';
    apply();
    setTimeout(() => { if (world) world.style.transition = ''; }, 580);
  }

  function resetView() {
    world.style.transition = 'transform .45s cubic-bezier(.22,.7,.28,1)';
    fit();
    setTimeout(() => { if (world) world.style.transition = ''; }, 480);
  }

  function zoom(factor) {
    const vw = view.clientWidth, vh = view.clientHeight;
    const cx = vw / 2, cy = vh / 2;
    const k = Math.min(state.max, Math.max(state.min, state.k * factor));
    state.x = cx - (cx - state.x) * (k / state.k);
    state.y = cy - (cy - state.y) * (k / state.k);
    state.k = k;
    clamp();
    apply();
  }

  function hideCard() {
    if (card) { card.remove(); card = null; }
    document.querySelectorAll('.park-bird.talk').forEach(b => b.classList.remove('talk'));
    selected = null;
  }

  function showCard(id) {
    const a = animals.find(x => x.id === id);
    if (!a) return;
    if (card) card.remove();
    card = document.createElement('div');
    card.className = 'park-card';
    card.innerHTML = `<button class="park-card-close" aria-label="${tr('閉じる', 'Close')}">×</button>
      <img src="assets/cutouts/${a.id}.webp" alt="${a.name}">
      <div><strong>${a.name}</strong><span>${a.job}</span><small>${a.habitat}</small></div>
      <button class="park-card-book">${tr('図鑑で見る', 'View in book')}</button>`;
    card.querySelector('.park-card-close').onclick = e => { e.stopPropagation(); hideCard(); };
    card.querySelector('.park-card-book').onclick = e => { e.stopPropagation(); opts.onOpenBook && opts.onOpenBook(id); };
    host.append(card);
    const b = world.querySelector(`.park-bird[data-id="${id}"]`);
    if (b) b.classList.add('talk');
  }

  function act(btn) {
    const id = btn.dataset.id;
    selected = id;
    document.querySelectorAll('.park-bird.talk').forEach(b => { if (b !== btn) b.classList.remove('talk'); });
    btn.classList.remove('doing');
    void btn.offsetWidth;
    btn.classList.add('doing', 'talk');
    setTimeout(() => btn.classList.remove('doing'), 2600);
    showCard(id);
    if (opts.onSelect) opts.onSelect(animals.find(a => a.id === id));
  }

  function buildAnimals() {
    const frag = document.createDocumentFragment();
    animals.forEach((a, i) => {
      const spot = data.spots[a.id];
      if (!spot) return;
      const [x, y, scale] = spot;
      const b = document.createElement('button');
      b.className = 'park-bird';
      b.dataset.id = a.id;
      b.style.left = x + 'px';
      b.style.top = y + 'px';
      b.style.setProperty('--w', Math.round(96 * scale) + 'px');
      b.style.setProperty('--delay', (-(i % 9) * .8).toFixed(1) + 's');
      b.setAttribute('aria-label', a.name);
      b.style.zIndex = String(20 + Math.round(y / 10));
      b.innerHTML = `<span class="park-shadow"></span>
        <img src="assets/cutouts/${a.id}.webp" alt="" draggable="false">
        <span class="park-bubble"><b>${a.name}</b><em>${a.job}</em></span>`;
      b.addEventListener('click', e => { e.stopPropagation(); if (!moved) act(b); });
      frag.append(b);
    });
    world.append(frag);
  }

  function onDown(e) {
    if (e.target.closest('.park-card')) return;
    try { view.setPointerCapture?.(e.pointerId); } catch {}
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    moved = false;
    downAt = performance.now();
    if (pointers.size === 1) drag = { x: e.clientX, y: e.clientY, sx: state.x, sy: state.y };
    else if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), k: state.k, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, sx: state.x, sy: state.y };
      drag = null;
    }
  }

  function onMove(e) {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 2 && pinch) {
      const [a, b] = [...pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      const k = Math.min(state.max, Math.max(state.min, pinch.k * d / (pinch.d || 1)));
      // keep the world point under the fingers' midpoint fixed while scaling
      const wx = (pinch.mx - pinch.sx) / pinch.k, wy = (pinch.my - pinch.sy) / pinch.k;
      state.x = mx - wx * k;
      state.y = my - wy * k;
      state.k = k;
      clamp(); apply();
      moved = true;
      e.preventDefault();
      return;
    }
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.hypot(dx, dy) > 6) moved = true;
      state.x = drag.sx + dx;
      state.y = drag.sy + dy;
      clamp(); apply();
      e.preventDefault();
    }
  }

  function onUp(e) {
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinch = null;
    if (pointers.size === 0) drag = null;
    if (pointers.size === 1) {
      const [p] = [...pointers.values()];
      drag = { x: p.x, y: p.y, sx: state.x, sy: state.y };
    }
  }

  function onWheel(e) {
    e.preventDefault();
    zoom(e.deltaY < 0 ? 1.1 : 1 / 1.1);
  }

  function mount(el, options) {
    unmount();
    host = el; opts = options || {}; animals = (opts.animals || []).slice();
    el.innerHTML = '';
    view = document.createElement('div');
    view.className = 'park-view';
    world = document.createElement('div');
    world.className = 'park-world';
    world.style.width = data.w + 'px';
    world.style.height = data.h + 'px';
    world.innerHTML = `<img class="park-map" src="${data.art || 'assets/park/dino-park.webp'}" alt="" draggable="false">`;
    view.append(world);
    el.append(view);
    buildAnimals();
    view.addEventListener('pointerdown', onDown);
    view.addEventListener('pointermove', onMove, { passive: false });
    view.addEventListener('pointerup', onUp);
    view.addEventListener('pointercancel', onUp);
    view.addEventListener('wheel', onWheel, { passive: false });
    view.addEventListener('click', e => { if (!e.target.closest('.park-bird') && !e.target.closest('.park-card')) hideCard(); });
    requestAnimationFrame(fit);
    api = {
      zones: () => data.zones.map(z => ({ key: z.key, ja: z.ja, en: z.en })),
      flyTo, resetView, zoom, unmount,
      dbg: () => ({ state: { ...state }, fitK, vw: view.clientWidth, vh: view.clientHeight, animals: animals.length }),
    };
    return api;
  }

  function unmount() {
    if (view) {
      view.removeEventListener('pointerdown', onDown);
      view.removeEventListener('pointermove', onMove);
      view.removeEventListener('pointerup', onUp);
      view.removeEventListener('pointercancel', onUp);
      view.removeEventListener('wheel', onWheel);
    }
    if (host) host.innerHTML = '';
    host = view = world = card = null;
    pointers = new Map(); drag = pinch = null; animals = []; api = null;
  }

  return {
    zones: () => data.zones.map(z => ({ key: z.key, ja: z.ja, en: z.en })),
    mount,
    unmount: () => unmount(),
  };
})();
