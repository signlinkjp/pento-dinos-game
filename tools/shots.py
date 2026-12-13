"""Serve the app locally and take the review screenshots with Playwright.

    python3 tools/shots.py            # all screens, 390x844 @2x
"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/workspace/downloads/pento-dinos-preview")
PORT = 8099


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = serve()
    shots = []
    errors = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
        pg.on("console", lambda m: errors.append(("console:" + m.type, m.text)) if m.type in ("error",) else None)
        pg.on("pageerror", lambda e: errors.append(("pageerror", str(e))))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html")
        pg.wait_for_timeout(900)
        if pg.locator('.dino-intro').count():
            pg.screenshot(path=str(OUT / 'dino-intro.png'), full_page=False)
            shots.append('dino-intro.png')
            pg.locator('.intro-skip').click()
            pg.wait_for_timeout(300)
        # feed the save file: a few species cleared at HARD so the collection and
        # the park have animals, and one board in progress for "continue".
        clears = {}
        ids = pg.evaluate("DINOS.slice(0, 45).map(v=>v.id)")
        for i, v in enumerate(ids):
            clears[v + "-2"] = True
        for v in ids[:22]:
            clears[v + "-0"] = True
            clears[v + "-1"] = True
        pg.evaluate("""(clears)=>{const s=JSON.parse(localStorage.getItem('pento-dinos-v1')||'{}');
            s.clears=Object.assign({},s.clears,clears); s.lang='ja'; s.reduceMotion=true; s.lastIntro='trex';
            localStorage.setItem('pento-dinos-v1',JSON.stringify(s));}""", clears)
        pg.reload()
        pg.wait_for_timeout(1200)

        def shot(name, full=True):
            path = OUT / f"dino-{name}.png"
            pg.screenshot(path=str(path), full_page=full)
            shots.append(path.name)

        shot("home")
        # play list
        pg.evaluate("go('play')")
        pg.wait_for_timeout(400)
        shot("play")
        # choose + a real puzzle board
        pg.click(".grid .tile")
        pg.wait_for_timeout(400)
        shot("choose")
        pg.click(".difficulty-card")
        pg.wait_for_timeout(700)
        shot("game")
        # place a piece by tapping it and a cell (shows colour reveal)
        pg.evaluate("""()=>{const p=document.querySelector('.piece'); if(p) p.click();}""")
        pg.wait_for_timeout(200)
        # book + detail
        pg.evaluate("go('book')")
        pg.wait_for_timeout(500)
        shot("book")
        pg.click(".grid .tile")
        pg.wait_for_timeout(500)
        shot("detail")
        # collection
        pg.evaluate("go('collection')")
        pg.wait_for_timeout(600)
        shot("collection")
        pg.evaluate("go('book'); ")
        pg.wait_for_timeout(300)
        pg.evaluate("go('photos')")
        pg.wait_for_timeout(500)
        shot("credits", full=False)
        # park (for the preview, the whole park is populated)
        pg.evaluate("""()=>{const s=JSON.parse(localStorage.getItem('pento-dinos-v1')||'{}');
            s.clears=s.clears||{};DINOS.forEach(v=>{s.clears[v.id+'-2']=true});
            localStorage.setItem('pento-dinos-v1',JSON.stringify(s));}""")
        pg.evaluate("Object.assign(save.clears, Object.fromEntries(DINOS.map(v=>[v.id+'-2',true])))")
        pg.evaluate("go('town')")
        pg.wait_for_timeout(2600)
        shot("park", full=False)
        for zone in ("forest", "volcano", "desert", "night"):
            try:
                r = pg.evaluate("(z)=>{const b=document.querySelector(`.park-chips button[data-zone='${z}']`).getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2];}", zone)
                pg.touchscreen.tap(r[0], r[1])
                pg.wait_for_timeout(1600)
                shot("park-" + zone, full=False)
            except Exception as exc:
                errors.append(("park-zone", str(exc)[:120]))
        # park: open one dinosaur's card through the 3D controller
        try:
            pg.evaluate("window.__park3d && window.__park3d.selectById('trex')")
            pg.wait_for_timeout(800)
            shot("park-card", full=False)
        except Exception as exc:
            errors.append(("park-tap", str(exc)[:160]))
        # settings
        pg.evaluate("go('settings')")
        pg.wait_for_timeout(500)
        shot("settings", full=True)
        # a finished board (win)
        pg.evaluate("start(DINOS[0].id,0)")
        pg.wait_for_timeout(600)
        pg.evaluate("""()=>{ const s=game.s, p=s.parts.map(x=>({cells:x.cells,at:x.at}));
            game.p=p; finish(); }""")
        pg.wait_for_timeout(600)
        shot("win", full=False)

        state = pg.evaluate("""()=>({boards:DINOS.length*3+PURE_STAGES.length,
            species:DINOS.length,
            park:(window.__park3d?__park3d.birds.filter(x=>x.visible).length:0),
            parkCanvas:document.querySelectorAll('.park3d-canvas').length,
            cards:document.querySelectorAll('.tile').length,
            bodyClass:document.body.className})""")
        b.close()
    srv.shutdown()
    print(json.dumps({"shots": shots, "state": state, "errors": errors}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
