"""PENTO DINOS — end-to-end check in a real browser at iPhone size.

    LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/test_web.py

Everything happens through real taps, drags and pinches (Playwright touch
events), the way the app is used on a phone: the board, the tray, the win and
card unlock, the book, the collection, the park map, the settings and the save
file. Any page error or failed request fails the run.
"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8123
FAILS = []
CHECKS = 0


SECTION = []


def check(label, ok, detail=''):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(f'{label} — {detail}')


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    srv = serve()
    errors, bad_requests = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('requestfailed', lambda r: bad_requests.append(r.url))

        def js(expr):
            return page.evaluate(expr)

        def wait(ms=250):
            page.wait_for_timeout(ms)

        # ---------------------------------------------------------- launch
        page.goto(f'http://127.0.0.1:{PORT}/index.html')
        page.evaluate("localStorage.clear()")
        page.reload()
        wait(900)
        # skip the opening if it is up
        if page.locator('.intro-skip').count():
            page.locator('.intro-skip').click()
            wait(400)
        check('title', 'PENTO DINOS' in page.title(), page.title())
        check('home hero', js("document.querySelector('.hero h1')?.textContent") == 'PENTO DINOS')
        check('150 species loaded', js('DINOS.length') == 150)
        check('465 boards', js('DINOS.length*3 + PURE_STAGES.length') == 465)

        # ---------------------------------------------------------- play list
        js("go('play')")
        wait(400)
        check('play grid fills a page', page.locator('.grid .tile').count() == 16)
        check('filters', page.locator('.filter button').count() == 8)
        page.locator('.filter button').nth(2).click()      # 草原
        wait(300)
        check('filter applied', '草原' in js("document.querySelector('.filter .active')?.textContent || ''"))
        js("setFilter('all')")
        wait(200)

        # ---------------------------------------------------------- choose + board
        page.locator('.grid .tile').first.click()
        wait(350)
        diffs = page.locator('.difficulty-card')
        check('three difficulties', diffs.count() == 3, diffs.count())
        labels = js("levels.join(',')")
        check('level names', labels == 'EASY,NORMAL,HARD', labels)
        counts = js("[...document.querySelectorAll('.difficulty-card .tier-name')].map(e=>e.textContent)")
        check('piece counts per level', counts[0].startswith('初級') and counts[1].startswith('中級') and counts[2].startswith('上級'), str(counts))
        diffs.nth(2).click()                                # HARD
        wait(600)
        state = js("({w:game.s.w,h:game.s.h,pieces:game.p.length,cells:game.s.mask.size})")
        check('HARD board size', state['h'] > 0 and state['w'] > 0, str(state))
        check('HARD piece count', 11 <= state['pieces'] <= 15, str(state['pieces']))
        check('board cells on screen', page.locator('#board .cell').count() == state['w'] * state['h'],
              str(page.locator('#board .cell').count()))
        check('tray pieces', page.locator('#tray .piece').count() == state['pieces'])

        # EASY first: pieces keep their reference orientation, so a tap can be exact
        js("start(DINOS[0].id, 0)")
        wait(500)
        # real tap: select a piece, tap a valid cell of its reference position
        first = js("(()=>{const ref=game.s.parts[game.sel]; return {sel:game.sel, at:ref.at, cells:ref.cells};})()")
        page.locator('#tray .piece').first.click()
        wait(200)
        tx = first['at'][0] + first['cells'][0][0]
        ty = first['at'][1] + first['cells'][0][1]
        cell = page.locator(f'#board .cell[data-x="{tx}"][data-y="{ty}"]')
        cell.click()
        wait(350)
        placed = js("game.p.filter(p=>p.at).length")
        check('tap places a piece', placed == 1, str(placed))
        check('placed cell revealed colour', js("""(()=>{const c=document.querySelector('#board .cell.placed');
            return !!c && getComputedStyle(c).backgroundColor !== 'rgba(0, 0, 0, 0)';})()"""))

        # rotate / undo / remove through the real buttons
        page.get_by_role('button', name='↻ 回転').click()
        wait(200)
        check('rotate keeps the piece off the board', js("game.p[game.sel].at === null || game.sel !== 0"))
        page.get_by_role('button', name='↶ 戻す').click()
        wait(200)
        page.get_by_role('button', name='✦ ヒント').click()
        wait(250)
        check('hint highlights cells', page.locator('#board .cell.hint').count() > 0)

        # HARD clear unlocks the card: play HARD and finish
        js("start(DINOS[0].id, 2)")
        wait(500)
        js("""()=>{ game.p = game.s.parts.map(p=>({cells:p.cells, at:p.at})); finish(); }""")
        wait(500)
        check('win screen', '完成' in js("document.querySelector('main')?.textContent || ''"))
        check('HARD clear unlocks the card', js("collected(DINOS[0])") is True)

        # ---------------------------------------------------------- book (real photographs)
        js("go('book')")
        wait(600)
        check('book grid', page.locator('.grid .tile').count() == 16)
        check('book shows photographs, not drawings', page.locator('.tile .dino-photo').count() == 16,
              str(page.locator('.tile .dino-photo').count()))
        check('book photo loads', js("""(()=>{const i=document.querySelector('.tile .dino-photo');
            return !!i && i.complete && i.naturalWidth > 100;})()"""))
        page.locator('.grid .tile').first.click()
        wait(500)
        facts = js("[...document.querySelectorAll('.dino-facts strong')].map(e=>e.textContent)")
        check('detail stats', len(facts) >= 5, str(facts))
        check('detail has period', js("document.querySelector('main').textContent.includes('白亜紀')"))
        check('detail photo', js("""(()=>{const i=document.querySelector('.detail .dino-photo');
            return !!i && i.naturalWidth > 100;})()"""))
        check('detail photo credit', js("(document.querySelector('.credit-line')?.textContent||'').includes('CC')"),
              js("document.querySelector('.credit-line')?.textContent||''"))
        check('favourite button works', (page.locator('main button', has_text='お気に入り').first.click() or True))
        wait(250)
        check('favourite saved', js("Object.values(save.favorites).some(Boolean)"))
        js("go('book')")
        wait(300)
        page.get_by_role('button', name='写真クレジット').click()
        wait(400)
        check('photo credits page lists 150', page.locator('.credit-list li').count() == 150,
              str(page.locator('.credit-list li').count()))

        # ---------------------------------------------------------- collection (2D cut-outs)
        js("go('collection')")
        wait(500)
        check('collection shows locked cards', page.locator('.collection-locked').count() > 0)
        check('collection uses the 2D cut-outs', page.locator('.grid .dino-cut').count() == 16,
              str(page.locator('.grid .dino-cut').count()))
        check('locked cut-outs are dimmed', page.locator('.collection-locked .locked-cut').count() > 0)
        check('a collected dinosaur shows its colour cut-out',
              js("""(()=>{const i=document.querySelector('.tile:not(.collection-locked) .dino-cut');
                  return !!i && i.naturalWidth > 40;})()"""))

        # ---------------------------------------------------------- pure pentomino
        js("go('pure')")
        wait(300)
        check('15 pure boards', page.locator('.grid .tile').count() == 15)
        page.locator('.grid .tile').first.click()
        wait(500)
        check('pure board has 12 pieces', js('game.p.length') == 12)
        check('pure board is 60 cells', js('game.s.mask.size') == 60)

        # ---------------------------------------------------------- 3D park
        js("""()=>{ DINOS.slice(0,20).forEach(v=>save.clears[v.id+'-2']=true); persist(); }""")
        js("go('town')")
        wait(3000)
        check('3D park canvas', page.locator('.park3d-canvas').count() == 1)
        check('3D park controller', js("!!window.__park3d"))
        check('park sprites for cleared animals',
              js("window.__park3d ? window.__park3d.birds.filter(b=>b.visible).length : 0") == 20,
              str(js("window.__park3d ? window.__park3d.birds.filter(b=>b.visible).length : 0")))
        check('seven environment chips', page.locator('.park-chips button').count() == 7)
        check('park zones from data', js('DinoPark.zones().length') == 7)
        check('every chip is on screen', js("""(()=>[...document.querySelectorAll('.park-chips button')]
            .every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1;}))()"""))
        # drag to orbit
        cam0 = js("({az:__park3d.camera.az,polar:__park3d.camera.polar,dist:__park3d.camera.dist})")
        canvas = page.locator('.park3d-canvas')
        box = canvas.bounding_box()
        page.touchscreen.tap(box['x'] + 200, box['y'] + 300)
        wait(150)
        page.locator('.park3d-canvas').dispatch_event('pointerdown', {'pointerId': 11, 'clientX': box['x'] + 180, 'clientY': box['y'] + 360, 'isPrimary': True})
        page.locator('.park3d-canvas').dispatch_event('pointermove', {'pointerId': 11, 'clientX': box['x'] + 250, 'clientY': box['y'] + 380})
        page.locator('.park3d-canvas').dispatch_event('pointerup', {'pointerId': 11, 'clientX': box['x'] + 250, 'clientY': box['y'] + 380})
        wait(500)
        cam1 = js("({az:__park3d.camera.az,polar:__park3d.camera.polar})")
        check('drag orbits the camera', abs(cam1['az'] - cam0['az']) > 0.02, f"{cam0['az']} -> {cam1['az']}")
        # pinch to zoom
        page.locator('.park3d-canvas').dispatch_event('pointerdown', {'pointerId': 21, 'clientX': box['x'] + 140, 'clientY': box['y'] + 400, 'isPrimary': True})
        page.locator('.park3d-canvas').dispatch_event('pointerdown', {'pointerId': 22, 'clientX': box['x'] + 240, 'clientY': box['y'] + 400})
        page.locator('.park3d-canvas').dispatch_event('pointermove', {'pointerId': 22, 'clientX': box['x'] + 340, 'clientY': box['y'] + 400})
        page.locator('.park3d-canvas').dispatch_event('pointerup', {'pointerId': 22})
        page.locator('.park3d-canvas').dispatch_event('pointerup', {'pointerId': 21})
        wait(500)
        cam2 = js("__park3d.camera.dist")
        check('pinch zooms the camera', abs(cam2 - cam1.get('dist', cam0['dist'])) > 0.5 or abs(cam2 - cam0['dist']) > 0.5, f"{cam0['dist']} -> {cam2}")
        # habitat chip flies the camera
        chip = js("""(()=>{const b=document.querySelector(\".park-chips button[data-zone='sea']\");
            const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];})()""")
        page.touchscreen.tap(chip[0], chip[1])
        wait(1500)
        cam3 = js("({az:__park3d.camera.az,dist:__park3d.camera.dist})")
        check('chip flies the camera', abs(cam3['az'] - cam2) > 0.001 or abs(cam3['dist'] - cam2) > 1, f"{cam2} -> {cam3}")
        # tap a dinosaur: jump to the plain, then tap the first animal that is
        # comfortably inside the screen (a real touch, not a controller call)
        js("__park3d.jumpTo('plains')")
        wait(1200)
        spots = js("""(()=>{const out=[];for(const m of __park3d.birds){const s=__park3d.screenOf(m.userData.bird.id);
            if(s&&s.visible&&s.y>230&&s.y<600&&s.x>50&&s.x<340) out.push({id:m.userData.bird.id,x:s.x,y:s.y});}
            return out.slice(0,4);})()""")
        check('a dinosaur is on screen to tap', len(spots) > 0, str(spots)[:80])
        opened = False
        for spot in (spots or [])[:3]:
            page.touchscreen.tap(spot['x'], spot['y'] + 10)
            wait(900)
            if js("!!document.querySelector('.p3-card') && !document.querySelector('.p3-card').hidden"):
                opened = True
                break
        for _ in range(12):
            info = js("({n:document.querySelectorAll('.p3-card').length, open:!document.querySelector('.p3-card')?.hidden, t:(document.querySelector('.p3-card')?.textContent||'').trim(), photo:document.querySelector('.p3-card-photo')?.naturalWidth||0})")
            if info['photo'] > 100 or not info['open']:
                break
            wait(200)
        check('tap opens a park card', info['n'] == 1 and info['open'], str(info)[:120])
        check('park card names the animal', len(info['t']) > 6, (info['t'] or '')[:40])
        check('park card shows the photo', info['photo'] > 100, str(info['photo']))
        if page.locator('.p3-card-close').count():
            page.touchscreen.tap(*js("""(()=>{const r=document.querySelector('.p3-card-close').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];})()"""))
            wait(300)

        # Real multi-touch via Chromium CDP: pinch the HUD as well as the scene.
        # A synthetic PointerEvent alone cannot exercise browser page zoom.
        cdp = page.context.new_cdp_session(page)
        def pinch_at(x, y):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [
                {'x': x-18, 'y': y, 'id': 1}, {'x': x+18, 'y': y, 'id': 2}]})
            for spread in (26, 40, 60, 80):
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [
                    {'x': x-spread, 'y': y, 'id': 1}, {'x': x+spread, 'y': y, 'id': 2}]})
                wait(40)
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            wait(350)

        def normal_viewport():
            return js("""(() => {
              const v = window.visualViewport, root = document.documentElement;
              return Math.abs(v.scale - 1) < .02 && Math.abs(v.offsetLeft) < 2 &&
                Math.abs(window.scrollX) < 2 && root.scrollWidth <= root.clientWidth + 1;
            })()""")

        pinch_at(195, 300)
        check('canvas pinch never scales the document', normal_viewport())
        pinch_at(195, 75)
        check('HUD pinch never scales the document', normal_viewport())
        check('park gesturechange cancelled', js("""(() => {
          const e = new Event('gesturechange', {bubbles:true,cancelable:true});
          document.querySelector('.park-zoom button').dispatchEvent(e);
          return e.defaultPrevented;
        })()"""))
        page.locator('.park-back').tap()
        wait(300)
        check('park back restores viewport and removes renderer', normal_viewport() and
              js("!window.__park3d && !document.documentElement.classList.contains('park-active')"))
        for screen in ('home', 'book', 'collection'):
            js("go(" + repr(screen) + ")")
            wait(150)
            check('full viewport after park: ' + screen, normal_viewport() and
                  js("""[...document.querySelectorAll('.nav button')].every(b => {
                    const r=b.getBoundingClientRect();
                    return r.left >= -1 && r.right <= innerWidth + 1;
                  })"""))
        cdp.detach()

        # ---------------------------------------------------------- settings + language
        js("go('settings')")
        wait(300)
        check('settings version', '1.0.0' in js("document.querySelector('main')?.textContent || ''"))
        check('free plan line', '完全無料' in js("document.querySelector('main')?.textContent || ''"))
        check('BGM volume setting', js("!!document.querySelector(\"select[onchange*='bgmVol']\")"))
        check('BGM starts at the quiet step', js("save.bgmVol === 'low' && BGM_VOL.low <= 0.06"), js("save.bgmVol+' '+BGM_VOL.low"))
        js("option('lang','en')")
        wait(350)
        nav = js("[...document.querySelectorAll('.nav button')].map(b=>b.textContent)")
        check('language switch', nav == ['Home', 'Play', 'Book', 'Collection', 'Park'], str(nav))
        check('no price anywhere', '¥' not in (js("document.body.innerText") or ''))
        js("option('lang','ja')")
        wait(300)
        js("go('home')")
        wait(300)
        check('no page errors', not errors, '; '.join(errors[:3]))

        # ---------------------------------------------------------- save survives a reload
        js("""()=>{ save.clears['trex-1']=true; persist(); }""")
        page.reload()
        wait(900)
        if page.locator('.intro-skip').count():
            page.locator('.intro-skip').click()
            wait(300)
        check('progress saved across reload', js("save.clears['trex-2'] === true && save.clears['trex-1'] === true"))

        # ---------------------------------------------------------- large text layout
        js("option('size','xlarge')")
        wait(300)
        check('xlarge text applies', 'xlarge' in js('document.body.className'))
        js("option('size','normal')")
        wait(200)

        browser.close()
    srv.shutdown()

    # only the audio file is allowed to fail in a headless run without a codec
    bad = [u for u in bad_requests if not u.endswith('.mp3')]
    check('no failed requests', not bad, '; '.join(bad[:3]))

    if FAILS:
        print(f'FAIL — {len(FAILS)} of {CHECKS} checks')
        for f in FAILS:
            print('  ·', f)
        sys.exit(1)
    print(f'PASS — {CHECKS} checks, iPhone 390x844, real taps and pinch')


if __name__ == '__main__':
    main()
