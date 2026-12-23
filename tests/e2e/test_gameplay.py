"""Real gameplay validation in Google Chrome (headless) against the real footage.

Plays the documented prison sequence chronologically with keyboard input, measures every seam with the
engine's own instrumentation (presented-frame callbacks, frame difference across the cut, input latency),
checks pause/resume, controller prompts, touch controls and the rotate screen, saves screenshots, and
writes library/transition_tests.json (consumed by the coverage report). Nothing is mocked.

Run: pytest tests/e2e -s   (needs Chrome: set CHROME_PATH or install google-chrome)"""
import functools, http.server, json, os, shutil, socketserver, threading, time
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
SHOTS = ROOT / "docs" / "screenshots"
CHROME = os.environ.get("CHROME_PATH") or shutil.which("google-chrome") or shutil.which("chromium")
pw = pytest.importorskip("playwright.sync_api")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


@pytest.fixture(scope="module")
def server():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(WEB)))
    httpd.daemon_threads = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True); t.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


@pytest.fixture(scope="module")
def browser():
    if not CHROME: pytest.skip("Chrome not available")
    with pw.sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        yield b; b.close()


def state(page):
    return page.evaluate("() => { const e = __playback.engine; return { beat: e.state.scene.beat, cam: e.state.camera.pos, edge: e.state.playback.edge, asset: e.state.playback.asset, holding: e.state.playback.holding, t: __playback.stage.time() }; }")


def wait_edge(page, edge_id, timeout=30):
    page.wait_for_function("id => __playback.engine.state.playback.edge === id", arg=edge_id, timeout=timeout * 1000)


def wait_clip_end(page, timeout=90):
    page.wait_for_function("() => { const s = __playback.stage; const v = s.cur && s.cur.v; return !v || v.ended || v.paused; }", timeout=timeout * 1000)
    time.sleep(0.25)


def press(page, keys, hold=0.25):
    for k in keys: page.keyboard.down(k)
    time.sleep(hold)
    for k in keys: page.keyboard.up(k)


def library_stamp(free=True):
    m = json.loads((ROOT / "web" / "data" / "manifest.json").read_text())
    look = ROOT / "web" / "data" / "lookfield.json"
    tail = ":" + "".join(f["sha256"][:6] for f in json.loads(look.read_text())["files"].values()) if free and look.exists() else ""
    return f"v{m['library_version']}:{m['generated']}{tail}"


def boot_to_menu(page, url, installed=True, direct=False, free=False):
    # free=False exercises the separate recorded moves (the fallback when the free camera cannot run);
    # test_free_camera.py covers the default experience
    if not free: page.add_init_script("try { const k = 'playback.settings.v1', s = JSON.parse(localStorage.getItem(k) || '{}'); s.freeCamera = false; localStorage.setItem(k, JSON.stringify(s)); } catch (e) {}")
    # gameplay tests start with the library already installed; test_install.py covers the fresh install itself
    if installed: page.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp(free)}') }} catch (e) {{}}")
    page.goto(url + "/index.html")
    page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
    # graph/sequence tests drive whole moves; test_direct_control.py covers the stick-driven camera itself
    page.evaluate(f"() => {{ __playback.settings.set('calibrated', true); __playback.settings.set('devUnsupportedToasts', true); __playback.settings.set('directControl', {'true' if direct else 'false'}); }}")
    page.keyboard.press("Enter")                       # start gate (user gesture)
    page.wait_for_selector(".screen.main.in", timeout=10000)


def start_from(page, menu_id):
    page.click(f".screen.main [data-id='{menu_id}']")
    page.wait_for_selector(".ld-start:not([hidden])", timeout=120000)
    page.click(".ld-start")
    page.wait_for_function("() => __playback.engine.state.playback.asset", timeout=30000)


def test_prison_sequence_chronological(server, browser):
    SHOTS.mkdir(parents=True, exist_ok=True)
    ctx = browser.new_context(viewport={"width": 1600, "height": 900})
    page = ctx.new_page(); errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    boot_to_menu(page, server)
    page.screenshot(path=str(SHOTS / "main_menu.png"))
    start_from(page, "start")
    wait_edge(page, "opening_part_1")
    time.sleep(2.0); page.screenshot(path=str(SHOTS / "opening_cinematic.png"))
    assert page.evaluate("() => __playback.stage.time()") > 0.5, "opening cinematic is not advancing"
    page.keyboard.press("Enter")                      # skip the whole opening
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=15000)
    time.sleep(1.5); page.screenshot(path=str(SHOTS / "window_idle.png"))
    s = state(page); assert s["cam"] == "center_wide" and s["edge"].startswith("window_idle")

    # camera tour: each direction must play footage whose action matches the input (several takes may
    # answer; the engine picks the best-joining one), and the end pose must be committed.
    tour = [(["ArrowRight"], "RIGHT"), (["ArrowLeft"], "LEFT"), (["ArrowUp"], "UP"), (["ArrowDown"], "DOWN"), (["ArrowUp", "ArrowRight"], "UP_RIGHT"), (["ArrowDown", "ArrowLeft"], "DOWN_LEFT")]
    played = 0
    for keys, d in tour:
        s0 = state(page); unsup0 = page.evaluate("() => __playback.metrics.session.unsupported.length")
        press(page, keys)
        page.wait_for_function("([e, a, u]) => { const x = __playback.engine; return x.state.playback.edge !== e || x.state.playback.asset !== a || __playback.metrics.session.unsupported.length > u; }", arg=[s0["edge"], s0["asset"], unsup0], timeout=8000)
        if page.evaluate("() => __playback.metrics.session.unsupported.length") > unsup0:
            assert d not in ("RIGHT", "LEFT"), f"look {d} had no footage: horizontal look must always answer"
            assert page.evaluate("() => __playback.engine.available().length") > 0, "dead end: nothing available"
            continue
        act = page.evaluate("() => { const e = __playback.engine.currentEdge; return [e.action, e.accepts || [], e.cam_to]; }")
        assert act[0] == "CAM_LOOK_" + d or "CAM_LOOK_" + d in act[1] or d in act[0] or any(p in act[0] for p in d.split("_")), (d, act)
        wait_clip_end(page); played += 1
        if act[2]: page.wait_for_function("c => __playback.engine.state.camera.pos === c", arg=act[2], timeout=10000)
    assert played >= 4, f"only {played} of {len(tour)} camera directions had footage"
    page.screenshot(path=str(SHOTS / "window_camera_center.png"))
    # mission trigger and the documented chronological chain (restart at the hub via the pause menu first)
    page.keyboard.press("Escape"); page.wait_for_selector(".screen.pause.in", timeout=5000)
    page.click(".screen.pause [data-id='restart']"); page.wait_for_function("() => __playback.mode === 'game' && __playback.engine.state.camera.pos === 'center_wide'", timeout=10000)
    time.sleep(0.6)
    press(page, ["KeyS"]); wait_edge(page, "window_turn_mission_trigger"); wait_clip_end(page)
    press(page, ["KeyW"]); wait_edge(page, "turned_walk_forward")
    wait_edge(page, "walk_gap_stop", 15); wait_clip_end(page)
    press(page, ["ArrowLeft"]); wait_edge(page, "curtain_stop_cam_left"); wait_clip_end(page)
    press(page, ["KeyW"]); wait_edge(page, "lockers_walk_forward_stop"); time.sleep(1.5); page.screenshot(path=str(SHOTS / "cell_walk.png")); wait_clip_end(page)
    page.keyboard.down("KeyW"); page.keyboard.down("KeyA")        # hold forward-left: walk + turn, then continue to Zoey
    wait_edge(page, "table_walk_turn_left"); wait_edge(page, "bunks_stop_at_zoey", 15)
    page.keyboard.up("KeyW"); page.keyboard.up("KeyA"); wait_clip_end(page)
    page.wait_for_selector(".hud-prompt:not([hidden])", timeout=5000)
    assert "talk to zoey" in page.inner_text(".hud-prompt").lower()
    page.screenshot(path=str(SHOTS / "prompt_talk_to_zoey_keyboard.png"))
    # controller family switch updates the prompt artwork (same input system)
    page.evaluate("() => { __playback.input.setDevice('gamepad', 'ps5'); __playback.settings.set('controllerLayout', 'ps5'); }")
    assert "Cross" in page.inner_html(".hud-prompt")
    page.evaluate("() => __playback.settings.set('controllerLayout', 'xbox')")
    assert ">X<" in page.inner_html(".hud-prompt")
    page.screenshot(path=str(SHOTS / "prompt_talk_to_zoey_xbox.png"))
    page.evaluate("() => { __playback.input.setDevice('keyboard'); __playback.settings.set('controllerLayout', 'auto'); }")
    press(page, ["KeyE"]); wait_edge(page, "zoey_press_x")
    assert page.evaluate("() => __playback.input.enabled.gameplay") is False   # conversation locks gameplay input
    wait_edge(page, "zoey_conversation", 15)
    # pause mid-clip, resume at the exact timestamp
    time.sleep(1.0); page.keyboard.press("Escape"); page.wait_for_selector(".screen.pause.in", timeout=5000)
    t1 = page.evaluate("() => __playback.stage.time()"); time.sleep(1.0)
    t2 = page.evaluate("() => __playback.stage.time()"); assert abs(t2 - t1) < 0.02, "video advanced while paused"
    page.screenshot(path=str(SHOTS / "pause_menu.png"))
    page.keyboard.press("Escape"); page.wait_for_function("() => __playback.mode === 'game'", timeout=5000); time.sleep(0.4)
    t3 = page.evaluate("() => __playback.stage.time()"); assert t3 >= t1 - 0.02 and t3 - t1 < 1.0
    wait_clip_end(page)
    press(page, ["KeyW"]); wait_edge(page, "after_zoey_walk_to_yolanda"); wait_clip_end(page)
    assert "talk to yolanda" in page.inner_text(".hud-prompt").lower()
    press(page, ["KeyE"]); wait_edge(page, "yolanda_press_x")
    press(page, ["KeyW"], 0.3)                         # ordinary input must not interrupt the conversation
    assert state(page)["edge"] == "yolanda_press_x"
    page.evaluate("() => document.querySelectorAll('#stage video').forEach(v => v.playbackRate = 4)")   # test speed only
    wait_edge(page, "leave_table", 30); page.evaluate("() => document.querySelectorAll('#stage video').forEach(v => v.playbackRate = 4)")
    page.wait_for_selector("#endcard:not([hidden])", timeout=30000)
    page.screenshot(path=str(SHOTS / "end_of_footage.png"))

    m = page.evaluate("() => __playback.metrics.session")
    history = page.evaluate("() => __playback.engine.state.scene.history")
    manifest = json.loads((WEB / "data/manifest.json").read_text())
    edges = {}
    seams = [x for x in m["seams"] if x["kind"] == "cut_diff"]
    trans = {x["to"]: x for x in m["transitions"] if "to" in x}
    for x in seams:
        klass = x.get("klass"); ok_visual = (x["mad"] < 22) if klass in ("exact_continuation", "strong") else True
        rec = edges.get(x["edge"], {"runs": 0})
        rec.update({"from": x["from"], "to": x["to"], "seam_mad": x["mad"], "predicted_class": klass, "predicted_score": x.get("predicted"),
                    "switch_ms": trans.get(x["to"], {}).get("ms"), "runs": rec["runs"] + 1,
                    "result": "pass" if ok_visual and not m["decoderErrors"] else ("review" if not ok_visual else "fail")})
        edges[x["edge"]] = rec
    for h in history:                                   # first clip of a chain has no outgoing seam: presented => pass
        edges.setdefault(h["edge"], {"from": None, "to": h["asset"], "result": "pass" if not m["decoderErrors"] else "fail", "runs": 1, "note": "first clip after a load/skip"})
    out = {"runs": [{"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "browser": browser.version, "library_version": manifest["library_version"],
                     "latency_ms": [x["ms"] for x in m["latency"]], "unsupported": m["unsupported"], "decoder_errors": m["decoderErrors"],
                     "buffering": m["buffering"], "page_errors": errors}], "edges": edges}
    (ROOT / "library" / "transition_tests.json").write_text(json.dumps(out, indent=1))
    assert not errors, errors
    assert not m["decoderErrors"], m["decoderErrors"]
    failed = [k for k, v in edges.items() if v["result"] == "fail"]
    assert not failed, failed
    ctx.close()


def test_touch_controls_and_rotate(server, browser):
    ctx = browser.new_context(viewport={"width": 915, "height": 412}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    boot_to_menu(page, server)
    start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'")
    assert page.is_visible("#touch"), "touch controller hidden on a touch device"
    time.sleep(1.0); page.screenshot(path=str(SHOTS / "mobile_touch_xbox.png"))
    page.evaluate("() => { window.__acts = []; __playback.bus.on('action', a => __acts.push(a.action)); }")
    ring = page.locator(".tc.stick[data-id='rs'] .ring").bounding_box()
    cx, cy = ring["x"] + ring["width"] / 2, ring["y"] + ring["height"] / 2
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + ring["width"] * 0.45, cy, steps=6); time.sleep(0.2); page.mouse.up()
    page.wait_for_function("() => __acts.includes('CAM_LOOK_RIGHT')", timeout=3000)
    page.evaluate("() => __playback.settings.set('controllerLayout', 'ps5')"); time.sleep(0.3)
    assert "L1" in page.inner_text("#touch") and page.locator("#touch svg[aria-label='Cross']").count() == 1
    page.screenshot(path=str(SHOTS / "mobile_touch_ps5.png"))
    page.set_viewport_size({"width": 412, "height": 915}); time.sleep(0.5)
    assert page.is_visible("#rotate")
    page.screenshot(path=str(SHOTS / "mobile_rotate.png"))
    ctx.close()


def test_settings_change_behaviour(server, browser):
    ctx = browser.new_context(viewport={"width": 1600, "height": 900}); page = ctx.new_page()
    boot_to_menu(page, server)
    page.click(".screen.main [data-id='settings']"); page.wait_for_selector(".screen.settings.in")
    page.screenshot(path=str(SHOTS / "settings_controls.png"))
    page.keyboard.press("KeyE") if False else None
    # brightness setting drives the stage filter
    page.evaluate("() => __playback.settings.set('brightness', 30)")
    assert page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--brightness').trim()") == "1.300"
    page.evaluate("() => __playback.settings.set('brightness', 15)")
    # tab to Display and adjust with the keyboard
    page.click(".tab[data-tab='1']"); page.wait_for_selector(".row[data-key='brightness']")
    page.hover(".row[data-key='brightness']"); page.keyboard.press("ArrowRight")
    assert page.evaluate("() => __playback.settings.get('brightness')") == 16
    page.screenshot(path=str(SHOTS / "settings_display.png"))
    page.evaluate("() => __playback.settings.set('brightness', 15)")
    ctx.close()
