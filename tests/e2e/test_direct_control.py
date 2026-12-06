"""Stick-driven camera on the phone (iPhone media rules, fixed on-screen right stick): letting go stops the
camera on the frame it is on; pushing back reverses from that same frame (mirrored time of the reversed
footage); left alone it recentres onto the living window idle; the room bed keeps sounding throughout."""
import time
from test_gameplay import server, browser, boot_to_menu, start_from  # noqa: F401
from test_ios_media import WEBKIT_RULES
from test_touch import Touch

STATE = """() => { const e = __playback.engine, v = __playback.stage.cur && __playback.stage.cur.v;
  return { edge: e.state.playback.edge, pos: e.state.camera.pos, comp: !!e.state.playback.composite, paused: v ? v.paused : null,
           t: v ? v.currentTime : null, dur: v ? v.duration : null }; }"""


def test_stick_drives_camera(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True); ctx.add_init_script(WEBKIT_RULES)
    page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server, direct=True); start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.playback.composite", timeout=60000); time.sleep(1.5)
    t = Touch(page); r = page.locator("#touch .tc[data-id=rs] .ring").bounding_box()
    c = (r["x"] + r["width"] / 2, r["y"] + r["height"] / 2); R = r["width"] / 2 * 0.75

    def push(dx):
        t.down(1, *c)
        for k in range(1, 6): t.move(1, c[0] + dx * R * k / 5, c[1]); time.sleep(0.016)

    push(-1); page.wait_for_function("() => !__playback.engine.state.playback.composite", timeout=3000); time.sleep(0.2); moving = page.evaluate(STATE)
    assert not moving["comp"] and "idle" not in moving["edge"], moving              # the push took over the camera
    t.up(1); time.sleep(0.5); a = page.evaluate(STATE); time.sleep(0.5); b = page.evaluate(STATE)
    assert a["paused"] and abs(a["t"] - b["t"]) < 0.01 and a["edge"] == b["edge"], (a, b)          # stopped where it was
    push(1)
    if a["edge"].startswith(("fl_", "flr_")):
        page.wait_for_function("() => __playback.engine.state.scene.history.slice(-1)[0].reason === 'reverse'", timeout=3000)
        first = page.evaluate("() => __playback.engine.state.scene.history.slice(-1)[0]")
        assert first["reason"] == "reverse", first
        assert abs((first["at"] / 1000) - (a["dur"] - a["t"])) < 0.1, (first, a)                  # same frame, mirrored time
    t.up(1); time.sleep(0.4); x = page.evaluate(STATE); time.sleep(2.5); y = page.evaluate(STATE)
    assert x["edge"] == y["edge"] and abs(x["t"] - y["t"]) < 0.01, (x, y)      # hands off: nothing moves on its own
    page.evaluate("() => __playback.settings.set('autoRecenter', true)")        # opt-in recentre still works
    page.wait_for_function("() => __playback.engine.state.playback.composite", timeout=8000)
    assert page.evaluate("() => !!(__playback.mixer && __playback.mixer.bed)"), "room bed not playing"
    m = page.evaluate("() => __playback.metrics.session")
    assert any(x.get("kind", "").startswith("recenter") for x in m["transitions"]), m["transitions"][-5:]
    assert not m["decoderErrors"] and not errs, (m["decoderErrors"], errs)
    ctx.close()
