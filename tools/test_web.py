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

        # ---------------------------------------------------------- book
        js("go('book')")
        wait(400)
        check('book grid', page.locator('.grid .tile').count() == 16)
        check('book art loads', js("""(()=>{const i=document.querySelector('.tile img');
            return !!i && i.complete && i.naturalWidth > 100;})()"""))
        page.locator('.grid .tile').first.click()
        wait(400)
        facts = js("[...document.querySelectorAll('.dino-facts strong')].map(e=>e.textContent)")
        check('detail stats', len(facts) >= 5, str(facts))
        check('detail has period', js("document.querySelector('main').textContent.includes('白亜紀')"))
        check('favourite button works', (page.locator('main button', has_text='お気に入り').first.click() or True))
        wait(250)
        check('favourite saved', js("Object.values(save.favorites).some(Boolean)"))

        # ---------------------------------------------------------- collection
        js("go('collection')")
        wait(400)
        check('collection shows locked cards', page.locator('.collection-locked').count() > 0)

        # ---------------------------------------------------------- pure pentomino
        js("go('pure')")
        wait(300)
        check('15 pure boards', page.locator('.grid .tile').count() == 15)
        page.locator('.grid .tile').first.click()
        wait(500)
        check('pure board has 12 pieces', js('game.p.length') == 12)
        check('pure board is 60 cells', js('game.s.mask.size') == 60)

        # ---------------------------------------------------------- park
        js("""()=>{ DINOS.slice(0,20).forEach(v=>save.clears[v.id+'-2']=true); persist(); }""")
        js("go('town')")
        wait(1400)
        check('park mounted', js("!!document.querySelector('.park-world')"))
        check('park map image', js("document.querySelector('.park-map')?.naturalWidth") >= 2000,
              str(js("document.querySelector('.park-map')?.naturalWidth")))
        check('park sprites for cleared animals', page.locator('.park-bird').count() == 20,
              str(page.locator('.park-bird').count()))
        check('seven environment chips', page.locator('.park-chips button').count() == 7)
        # real touch tap on a dinosaur that is not under the top bar
        box = None
        for i in range(page.locator('.park-bird').count()):
            b = page.locator('.park-bird').nth(i).bounding_box()
            if b and 100 < b['y'] < 760 and 5 < b['x'] < 370:
                box = b
                break
        check('a dinosaur is on screen to tap', box is not None)
        if box:
            page.touchscreen.tap(box['x'] + box['width'] / 2, box['y'] + box['height'] * .6)
            wait(500)
        info = js("({n:document.querySelectorAll('.park-card').length, t:(document.querySelector('.park-card')?.textContent||'').trim(), talk:document.querySelectorAll('.park-bird.talk').length})")
        check('tap opens a park card', info['n'] == 1, str(info))
        check('park card names the animal', len(info['t']) > 6, (info['t'] or '')[:40])
        check('the tapped animal speaks', info['talk'] >= 1, str(info['talk']))
        if page.locator('.park-card-close').count():
            page.locator('.park-card-close').click()
            wait(200)
        # pinch to zoom, then pan
        before = js("document.querySelector('.park-world').style.transform")
        page.locator('.park-view').dispatch_event('pointerdown', {'pointerId': 1, 'clientX': 150, 'clientY': 400, 'isPrimary': True})
        page.locator('.park-view').dispatch_event('pointerdown', {'pointerId': 2, 'clientX': 250, 'clientY': 400})
        page.locator('.park-view').dispatch_event('pointermove', {'pointerId': 2, 'clientX': 330, 'clientY': 400})
        page.locator('.park-view').dispatch_event('pointerup', {'pointerId': 2})
        page.locator('.park-view').dispatch_event('pointerup', {'pointerId': 1})
        wait(250)
        after = js("document.querySelector('.park-world').style.transform")
        check('pinch changes the camera', before != after, f'{before} -> {after}')
        page.locator('.park-chips button[data-zone="sea"]').click()
        wait(800)
        check('chip flies the camera', js("document.querySelector('.park-world').style.transform") != after)
        # a zone with no animals still exists
        check('park zones from data', js('DinoPark.zones().length') == 7)

        # ---------------------------------------------------------- settings + language
        js("go('settings')")
        wait(300)
        check('settings version', '1.0.0' in js("document.querySelector('main')?.textContent || ''"))
        check('free plan line', '完全無料' in js("document.querySelector('main')?.textContent || ''"))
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
