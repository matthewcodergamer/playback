"""Mobile feel playtest on the reported device size (iPhone 11 landscape with Safari's toolbar, 896x350) under
emulated iPhone media rules. Plays like a person with thumbs: flicks and holds on the floating look area, the
fixed sticks, walking, the menu button. Measures what makes it feel like a game or not:
  - input -> new picture latency, and whether every push answered
  - while a look is HELD: how long the camera sits still between pieces (a real camera never stops)
  - visible jumps at joins (seam MAD of the in-browser cut test)
Writes docs/playtest/mobile_feel.json and a captioned contact sheet."""
import functools, http.server, json, socketserver, sys, threading, time, shutil
from pathlib import Path
import cv2, numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "docs" / "playtest"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "tests" / "e2e"))
from test_touch import Touch, center  # noqa: E402
from test_gameplay import library_stamp  # noqa: E402
from test_ios_media import WEBKIT_RULES  # noqa: E402


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def shot(page):
    return cv2.imdecode(np.frombuffer(page.screenshot(type="jpeg", quality=70), np.uint8), cv2.IMREAD_COLOR)


def st(page):
    return page.evaluate("""() => { const e = __playback.engine, m = __playback.metrics.session;
      return { edge: e.state.playback.edge, cam: e.state.camera.pos, beat: e.state.scene.beat, comp: e.state.playback.composite,
               hist: e.state.scene.history.length, unsup: m.unsupported.length, lat: (m.latency.slice(-1)[0] || {}).ms ?? null,
               seam: (m.seams.filter(s => s.kind === 'cut_diff').slice(-1)[0] || {}).mad ?? null }; }""")


def drag(t, i, x0, y0, dx, dy, hold, steps=6):
    t.down(i, x0, y0)
    for k in range(1, steps + 1): t.move(i, x0 + dx * k / steps, y0 + dy * k / steps); time.sleep(0.016)
    time.sleep(hold); t.up(i)


def main():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT / "web")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{httpd.server_address[1]}"
    log, rows = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), args=["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx.add_init_script(WEBKIT_RULES)
        ctx.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp()}') }} catch (e) {{}}")
        page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url + "/index.html"); page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
        page.evaluate("() => __playback.settings.set('calibrated', true)")
        page.keyboard.press("Enter")
        page.wait_for_selector(".screen.main.in", timeout=10000)
        page.click(".screen.main [data-id='window']"); page.wait_for_selector(".ld-start:not([hidden])", timeout=120000); page.click(".ld-start")
        page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000); time.sleep(2.5)
        t = Touch(page)
        W, H = 896, 350
        look = (W * 0.62, H * 0.62); move = (W * 0.30, H * 0.62)

        def run(name, fn, wait=1.2):
            s0 = st(page); img0 = shot(page); t0 = time.time()
            ev = fn()
            reacted = False
            try:
                page.wait_for_function("h => __playback.engine.state.scene.history.length > h", arg=s0["hist"], timeout=4000); reacted = True
            except Exception: pass
            time.sleep(wait); s1 = st(page); img1 = shot(page)
            rec = {"input": name, "from": f"{s0['beat']}/{s0['cam']}", "to": f"{s1['beat']}/{s1['cam']}", "edge": s1["edge"], "answered": reacted,
                   "refused": s1["unsup"] - s0["unsup"], "latency_ms": s1["lat"] if reacted else None, "seam_mad": s1["seam"] if reacted else None}
            if ev: rec.update(ev)
            log.append(rec); rows.append((rec, img0, img1)); print(json.dumps(rec), flush=True)

        def held_look(dx, dy, secs):
            # hold a look for `secs`; sample which piece plays every 50 ms and how long the camera sat idle
            h0 = st(page)["hist"]; t.down(1, *look)
            for k in range(1, 7): t.move(1, look[0] + dx * k / 6, look[1] + dy * k / 6); time.sleep(0.016)
            idle, pieces, last, t_end = 0.0, [], None, time.time() + secs
            while time.time() < t_end:
                s = page.evaluate("() => { const e = __playback.engine, v = __playback.stage.cur && __playback.stage.cur.v; return [e.state.playback.edge, e.currentEdge && e.currentEdge.kind, !!(v && (v.paused || v.ended)), !!e.state.playback.composite]; }")
                if s[0] != last: pieces.append(s[0]); last = s[0]
                if s[1] == 'idle' or s[2] or s[3]: idle += 0.05
                time.sleep(0.05)
            t.up(1)
            return {"pieces": len(pieces), "edges": pieces[:8], "camera_still_s": round(idle, 2), "held_s": secs, "new_history": st(page)["hist"] - h0}

        run("flick look right (floating area)", lambda: drag(t, 1, *look, 90, 0, 0.12))
        run("flick look left", lambda: drag(t, 1, *look, -90, 0, 0.12))
        run("flick look up (no straight-up footage here: snaps)", lambda: drag(t, 1, *look, 10, -90, 0.12))
        run("flick look down", lambda: drag(t, 1, *look, -10, 90, 0.12))
        run("HOLD look left 4 s", lambda: held_look(-90, 0, 4.0), wait=0.4)
        run("HOLD look right 4 s", lambda: held_look(90, 0, 4.0), wait=0.4)
        run("fixed RS right", lambda: drag(t, 2, *center(page, "#touch .tc[data-id=rs] .ring"), 50, 0, 0.15))
        def tap_menu():
            t.down(3, *center(page, "#touch .tc[data-id=menu]")); time.sleep(0.1); t.up(3)
        run("menu button -> pause", tap_menu, wait=0.6)
        paused = page.evaluate("() => __playback.mode")
        page.click(".screen.pause [data-id='resume']"); time.sleep(1.0)
        log.append({"input": "pause menu resume", "mode_after_menu_button": paused, "mode_after_resume": page.evaluate("() => __playback.mode")})
        run("walk: drag left area back (turn from window)", lambda: drag(t, 4, *move, 0, 80, 0.3), wait=2.0)
        page.wait_for_function("() => { const e = __playback.engine; return !e.busy && e.state.scene.beat === 'turned'; }", timeout=20000)
        time.sleep(4)
        run("walk: drag left area forward", lambda: drag(t, 4, *move, 0, -80, 0.3), wait=2.0)
        m = page.evaluate("() => __playback.metrics.session")
        summary = {"errors": errs[:5], "decoder_errors": m["decoderErrors"][-5:], "refused_total": len(m["unsupported"]),
                   "latency_ms": [x for x in (r.get("latency_ms") for r in log) if x is not None]}
        log.append({"summary": summary}); print(json.dumps(summary))
        b.close()
    (OUT / "mobile_feel.json").write_text(json.dumps(log, indent=1))
    tiles = []
    for rec, a, c in rows:
        a = cv2.resize(a, (448, 175)); c = cv2.resize(c, (448, 175)); row = np.hstack([a, c])
        cap = np.zeros((26, row.shape[1], 3), np.uint8)
        txt = f"{rec['input']}  ->  {rec['edge']}  {'' if rec['answered'] else 'NO ANSWER'}  {('lat ' + str(rec['latency_ms']) + 'ms') if rec['latency_ms'] else ''}"
        cv2.putText(cap, txt[:110], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1); tiles.append(np.vstack([cap, row]))
    cv2.imwrite(str(OUT / "mobile_feel.jpg"), np.vstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == "__main__":
    main()
