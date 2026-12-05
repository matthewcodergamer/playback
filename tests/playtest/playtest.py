"""Hands-on playtest: drives the real game in Chrome like a player (keyboard on desktop, real multi-touch on a
phone viewport), captures what the screen shows before and after every input, and builds captioned contact
sheets plus a JSON log. Not an assertion suite: it records what actually happens so a person can judge it.

  python tests/playtest/playtest.py            -> docs/playtest/*.jpg, docs/playtest/playtest.json"""
import functools, http.server, json, socketserver, sys, threading, time
from pathlib import Path
import cv2, numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "docs" / "playtest"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "tests" / "e2e"))
from test_touch import Touch, center, frames  # noqa: E402
from test_gameplay import library_stamp  # noqa: E402

KEYS = {"look right": ["ArrowRight"], "look left": ["ArrowLeft"], "look up": ["ArrowUp"], "look down": ["ArrowDown"],
        "look up-right": ["ArrowUp", "ArrowRight"], "look down-left": ["ArrowDown", "ArrowLeft"], "look up-left": ["ArrowUp", "ArrowLeft"],
        "look down-right": ["ArrowDown", "ArrowRight"], "walk forward": ["KeyW"], "walk back": ["KeyS"], "walk left": ["KeyA"], "walk right": ["KeyD"], "interact": ["KeyE"]}


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def shot(page):
    return cv2.imdecode(np.frombuffer(page.screenshot(type="jpeg", quality=70), np.uint8), cv2.IMREAD_COLOR)


def state(page):
    return page.evaluate("() => { const e = __playback.engine; return { beat: e.state.scene.beat, cam: e.state.camera.pos, edge: e.state.playback.edge, asset: e.state.playback.asset, holding: e.state.playback.holding, unsup: __playback.metrics.session.unsupported.length, avail: e.available(), hint: document.querySelector('.hud-hint')?.hidden ? '' : document.querySelector('.hud-hint')?.textContent, toast: [...document.querySelectorAll('.toast')].map(t => t.textContent).pop() || '' }; }")


def settle(page, t=20):
    try:
        page.wait_for_function("() => { const s = __playback.stage, v = s.cur && s.cur.v, e = __playback.engine; return !e.busy && (!v || v.ended || v.paused || e.currentEdge?.kind === 'idle'); }", timeout=t * 1000)
    except Exception: pass
    time.sleep(0.2)


def act(page, name, do, rows, hold=0.35):
    s0 = state(page); before = shot(page)
    do(hold)
    try:
        page.wait_for_function("([e, a, u]) => { const x = __playback.engine; return x.state.playback.edge !== e || x.state.playback.asset !== a || __playback.metrics.session.unsupported.length > u; }", arg=[s0["edge"], s0["asset"], s0["unsup"]], timeout=6000)
        reacted = True
    except Exception: reacted = False
    time.sleep(0.45); during = shot(page)
    s1 = state(page); settle(page); after = shot(page); s2 = state(page)
    seam = page.evaluate("() => __playback.metrics.session.seams.filter(s => s.kind === 'cut_diff').slice(-1)[0] || null")
    lat = page.evaluate("() => __playback.metrics.session.latency.slice(-1)[0] || null")
    if s1["unsup"] > s0["unsup"]: result = "no footage: " + (s1["toast"] or "")
    elif not reacted: result = "NO REACTION"
    else: result = f"played {s1['edge']}  pose {s0['cam']} -> {s2['cam']}"
    rec = {"input": name, "pose_before": s0["cam"], "beat": s0["beat"], "result": result, "edge": s1["edge"] if reacted else None,
           "pose_after": s2["cam"], "seam_mad": seam["mad"] if seam and reacted and s1["unsup"] == s0["unsup"] else None,
           "latency_ms": lat["ms"] if lat and reacted else None, "available_after": s2["avail"]}
    rows.append((rec, before, during, after)); print(json.dumps(rec)); return rec


def sheet(rows, path, title):
    tiles = []
    for rec, b, d, a in rows:
        imgs = [cv2.resize(x, (320, 180)) for x in (b, d, a)]
        bar = np.full((44, 960, 3), 24, np.uint8)
        cv2.putText(bar, f"{rec['input'].upper()}   [{rec['pose_before']}]", (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (140, 200, 255), 1)
        txt = rec["result"][:110] + (f"   seam {rec['seam_mad']}" if rec["seam_mad"] is not None else "") + (f"   {rec['latency_ms']}ms" if rec["latency_ms"] else "")
        cv2.putText(bar, txt, (6, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (230, 230, 230) if "played" in rec["result"] else (90, 170, 255), 1)
        tiles.append(np.vstack([bar, np.hstack(imgs)]))
    head = np.full((34, 960, 3), 12, np.uint8); cv2.putText(head, title + "   (before | 0.45 s after input | settled)", (6, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    cv2.imwrite(str(path), np.vstack([head] + tiles), [cv2.IMWRITE_JPEG_QUALITY, 72])


def boot(page, url, menu="window"):
    page.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp()}') }} catch (e) {{}}")
    page.goto(url + "/index.html"); page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
    page.evaluate("() => { __playback.settings.set('calibrated', true); __playback.settings.set('devUnsupportedToasts', true); }")
    page.keyboard.press("Enter"); page.wait_for_selector(".screen.main.in")
    page.click(f".screen.main [data-id='{menu}']"); page.wait_for_selector(".ld-start:not([hidden])", timeout=120000); page.click(".ld-start")
    page.wait_for_function("() => (__playback.stage.cur || __playback.engine.state.playback.composite) && __playback.input.enabled.gameplay", timeout=30000); time.sleep(1.2)


def main():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT / "web"))); httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{httpd.server_address[1]}"
    log = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        # ---- desktop, keyboard: free look tour, then movement ----
        page = b.new_context(viewport={"width": 1280, "height": 720}).new_page(); boot(page, url)
        rows = []
        kb = lambda k: (lambda h: [page.keyboard.down(x) for x in k] and None or time.sleep(h) or [page.keyboard.up(x) for x in k])
        def keys(k):
            def f(h):
                for x in k: page.keyboard.down(x)
                time.sleep(h)
                for x in k: page.keyboard.up(x)
            return f
        tour = ["look right", "look right", "look left", "look left", "look left", "look up", "look down", "look up-left", "look down-right",
                "look down", "look up", "look up-right", "look down-left", "look left", "look right", "walk forward", "walk left", "walk right", "walk back"]
        for n in tour: act(page, n, keys(KEYS[n]), rows)
        # hold the stick: continuous look
        act(page, "HOLD look right 2.5 s", keys(KEYS["look right"]), rows, hold=2.5)
        # now in the cell: try moving and looking
        for n in ["walk forward", "look left", "walk forward", "look right", "walk back", "walk left", "walk forward", "interact"]:
            act(page, n, keys(KEYS[n]), rows)
        sheet(rows[:10], OUT / "desktop_1_window_look.jpg", "Desktop keyboard: window free look (1/3)")
        sheet(rows[10:20], OUT / "desktop_2_window_look_move.jpg", "Desktop keyboard: window look + move (2/3)")
        sheet(rows[20:], OUT / "desktop_3_cell.jpg", "Desktop keyboard: inside the cell (3/3)")
        log["desktop"] = [r[0] for r in rows]
        # ---- phone, real multi-touch on the on-screen controller ----
        ctx = b.new_context(viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True, device_scale_factor=2)
        page = ctx.new_page(); boot(page, url); t = Touch(page); rows = []
        def stick(which, dx, dy):
            def f(h):
                x, y = center(page, f".tc.stick[data-id='{which}'] .ring"); r = page.locator(f".tc.stick[data-id='{which}'] .ring").bounding_box()["width"] / 2
                t.down(9, x, y)
                for k in range(1, 5): t.move(9, x + dx * r * k / 5, y + dy * r * k / 5)
                time.sleep(h); t.up(9)
            return f
        def both(h):   # walk forward while looking right, two thumbs
            lx, ly = center(page, ".tc.stick[data-id='ls'] .ring"); rx, ry = center(page, ".tc.stick[data-id='rs'] .ring"); r = 40
            t.down(1, lx, ly); t.move(1, lx, ly - r); t.down(2, rx, ry); t.move(2, rx + r, ry); time.sleep(h); t.up(1); t.up(2)
        def button(sel):
            def f(h):
                x, y = center(page, sel); t.down(5, x, y); time.sleep(0.12); t.up(5)
            return f
        for name, fn in [("RS right (touch)", stick("rs", 0.85, 0)), ("RS left (touch)", stick("rs", -0.85, 0)), ("RS up (touch)", stick("rs", 0, -0.85)),
                         ("RS down (touch)", stick("rs", 0, 0.85)), ("RS up-left drag (touch)", stick("rs", -0.6, -0.6)), ("LT tap (touch)", button(".tc[data-id='lt']")),
                         ("LS forward + RS right together", both), ("D-pad down = walk back (touch)", button(".tc.dpad .dp.down")),
                         ("LS forward (touch)", stick("ls", 0, -0.85)), ("X / interact (touch)", button(".tc.face .fb.w"))]:
            act(page, name, fn, rows)
        sheet(rows, OUT / "phone_touch.jpg", "Phone 844x390, real multi-touch on the on-screen controller")
        log["phone"] = [r[0] for r in rows]
        b.close()
    (OUT / "playtest.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
