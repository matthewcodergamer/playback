"""Screenshot proof on the reported phone size (iPhone 11 landscape with Safari's toolbar, 896x350), under
emulated iPhone media rules: where the ads sit (menu, loading, pause) and that every basic control answers at
the window: stay (the world keeps moving), look left/right/up/down, walk, stop.
Google's ad server is unreachable from the test machine, so the ad places are drawn as outlined boxes holding
the real <ins> unit the live site sends to Google.  ->  docs/playtest/proof_*.jpg"""
import functools, http.server, json, socketserver, sys, threading, time, shutil
from pathlib import Path
import cv2, numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "docs" / "playtest"
sys.path.insert(0, str(ROOT / "tests" / "e2e"))
from test_touch import Touch  # noqa: E402
from test_gameplay import library_stamp  # noqa: E402
from test_ios_media import WEBKIT_RULES  # noqa: E402

MARK = """.ad-box ins.adsbygoogle { min-height: 96px; outline: 2px dashed #ffd24a; background: rgba(255,210,74,.12); position: relative; }
.ad-box ins.adsbygoogle::after { content: 'AD  (Google fills this unit live: slot ' attr(data-ad-slot) ')'; position: absolute; inset: 0; display: grid;
  place-items: center; color: #ffd24a; font: 600 12px system-ui; text-align: center; padding: 4px; }"""


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def grab(page, cap):
    img = cv2.imdecode(np.frombuffer(page.screenshot(type="jpeg", quality=80), np.uint8), cv2.IMREAD_COLOR)
    bar = np.zeros((64, img.shape[1], 3), np.uint8); cv2.putText(bar, cap, (14, 46), cv2.FONT_HERSHEY_SIMPLEX, 1.25, (255, 255, 255), 2)
    return np.vstack([bar, img])


def main():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT / "web")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{httpd.server_address[1]}"
    ads_shots, play_shots, log = [], [], []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), args=["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx.add_init_script(WEBKIT_RULES); ctx.add_init_script("window.__adsPreview = true;")
        ctx.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp()}') }} catch (e) {{}}")
        page = ctx.new_page()
        page.goto(url + "/index.html"); page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
        page.add_style_tag(content=MARK)
        page.evaluate("() => __playback.settings.set('calibrated', true)"); page.keyboard.press("Enter")
        page.wait_for_selector(".screen.main.in", timeout=10000); time.sleep(1.2)
        ads_shots.append(grab(page, "MAIN MENU - ad place (top right)"))
        page.click(".screen.main [data-id='window']"); time.sleep(0.6)
        ads_shots.append(grab(page, "LOADING - ad place (right) while game data downloads"))
        page.wait_for_selector(".ld-start:not([hidden])", timeout=120000); page.click(".ld-start")
        page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
        t = Touch(page)
        def ring(sid):
            b_ = page.locator(f"#touch .tc[data-id={sid}] .ring").bounding_box(); return (b_["x"] + b_["width"] / 2, b_["y"] + b_["height"] / 2), b_["width"] / 2
        (look, rr), (move, rl) = ring("rs"), ring("ls")      # the fixed on-screen sticks

        def st():
            return page.evaluate("() => { const e = __playback.engine; return { edge: e.state.playback.edge, cam: e.state.camera.pos, beat: e.state.scene.beat, comp: e.state.playback.composite, h: e.state.scene.history.length }; }")

        def drag(pt, dx, dy, hold):
            t.down(1, *pt)
            for k in range(1, 7): t.move(1, pt[0] + dx * k / 6, pt[1] + dy * k / 6); time.sleep(0.016)
            time.sleep(hold); t.up(1)

        time.sleep(3)
        s = st(); play_shots.append(grab(page, "STAY AT THE WINDOW, no input (t = 0 s)"))
        time.sleep(1.6); play_shots.append(grab(page, "STAY AT THE WINDOW, no input (t = 1.6 s)"))
        k = 0.75
        for name, pt, dx, dy in [("RS stick LEFT = look left", look, -rr * k, 0), ("RS stick RIGHT = look right", look, rr * k, 0), ("RS stick UP = look up", look, 0, -rr * k), ("RS stick DOWN = look down", look, 0, rr * k)]:
            s0 = st(); drag(pt, dx, dy, 0.25)
            try: page.wait_for_function("h => __playback.engine.state.scene.history.length > h", arg=s0["h"], timeout=4000); ok = True
            except Exception: ok = False
            time.sleep(0.9); s1 = st()
            log.append({"input": name, "answered": ok, "from": s0["cam"], "to": s1["cam"], "edge": s1["edge"]})
            play_shots.append(grab(page, f"{name}: {'MOVED' if ok else 'NO ANSWER'} ({s0['cam']} -> {s1['cam']})"))
            page.wait_for_function("() => { const e = __playback.engine, v = __playback.stage.cur && __playback.stage.cur.v; return !e.busy && (!v || v.ended || v.paused || (e.currentEdge && e.currentEdge.kind === 'idle') || e.state.playback.composite); }", timeout=15000)
        # walk: turn from the window, then forward, then let go (stop)
        s0 = st(); drag(move, 0, rl * k, 0.3); page.wait_for_function("() => __playback.engine.state.scene.beat === 'turned'", timeout=20000)
        time.sleep(1.0); play_shots.append(grab(page, "LS stick DOWN = walk back: Lucia turns from the window"))
        page.wait_for_function("() => { const e = __playback.engine; return !e.busy && e.state.scene.beat === 'turned' && (!__playback.stage.cur.v || __playback.stage.cur.v.ended || __playback.stage.cur.v.paused); }", timeout=20000)
        s0 = st(); drag(move, 0, -rl * k, 0.4)
        page.wait_for_function("h => __playback.engine.state.scene.history.length > h", arg=s0["h"], timeout=6000)
        time.sleep(1.2); play_shots.append(grab(page, "LS stick UP = walk forward"))
        page.wait_for_function("() => { const e = __playback.engine; return !e.busy && e.state.scene.beat !== 'turned'; }", timeout=30000)
        time.sleep(2.0); play_shots.append(grab(page, f"thumb off the stick = STOP (at {st()['beat']})"))
        log.append({"input": "walk + stop", "beat_after": st()["beat"]})
        # pause menu with its ad place
        t.down(3, *(lambda b_: (b_["x"] + b_["width"] / 2, b_["y"] + b_["height"] / 2))(page.locator("#touch .tc[data-id=menu]").bounding_box())); time.sleep(0.1); t.up(3)
        page.wait_for_selector(".screen.pause.in", timeout=5000); time.sleep(0.6)
        ads_shots.append(grab(page, "PAUSE MENU - ad place (right)"))
        units = page.evaluate("() => [...document.querySelectorAll('.ad-box ins.adsbygoogle')].map(i => ({ slot: i.dataset.adSlot, client: i.dataset.adClient, format: i.dataset.adFormat, w: i.offsetWidth, h: i.offsetHeight, place: i.parentElement.dataset.ad }))")
        log.append({"ad_units_built": units}); print(json.dumps(log, indent=1))
        b.close()
    def sheet(shots, path, cols=2):
        shots = [cv2.resize(x, (896, int(x.shape[0] * 896 / x.shape[1]))) for x in shots]
        while len(shots) % cols: shots.append(np.zeros_like(shots[0]))
        rows = [np.hstack(shots[i:i + cols]) for i in range(0, len(shots), cols)]
        img = np.vstack(rows); img = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    sheet(ads_shots, OUT / "proof_ads.jpg", 1); sheet(play_shots, OUT / "proof_controls.jpg", 2)
    (OUT / "proof.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
