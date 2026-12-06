"""iPhone media rules, emulated in Chrome: WebKit refuses play() with sound on any element that was never
started inside a user gesture, and an interrupted audio session refuses sound too. The picture must still
play (muted if need be) and the engine must keep answering controls; it used to go black and stall."""
import time
from test_gameplay import server, browser, boot_to_menu, start_from, press, SHOTS  # noqa: F401

WEBKIT_RULES = """
(() => {
  const blessed = new WeakSet(), play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    if (navigator.userActivation && navigator.userActivation.isActive) blessed.add(this);
    if (!this.muted && !blessed.has(this)) { window.__refused = (window.__refused || 0) + 1;
      return Promise.reject(new DOMException('The request is not allowed by the user agent', 'NotAllowedError')); }
    return play.call(this);
  };
})();
"""


def test_picture_never_blacks_out_under_webkit_rules(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=2)
    ctx.add_init_script(WEBKIT_RULES)
    page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server)
    page.evaluate("() => __playback.settings.set('compositeIdle', false)")       # stage path; composite has its own test
    start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
    seen = set()
    for keys in (["ArrowRight"], ["ArrowLeft"], ["ArrowLeft"], ["ArrowRight"]):
        before = page.evaluate("() => __playback.engine.state.scene.history.length")
        press(page, keys, 0.25)
        page.wait_for_function(f"() => __playback.engine.state.scene.history.length > {before}", timeout=8000)
        time.sleep(1.2)
        st = page.evaluate("""() => { const s = __playback.stage, v = s.cur && s.cur.v;
            return { key: s.currentKey(), playing: !!v && !v.paused, t: v ? v.currentTime : 0, w: v ? v.videoWidth : 0, edge: __playback.engine.state.playback.edge }; }""")
        assert st["key"] and st["w"] > 0, st
        seen.add(st["edge"])
        # the picture is real: sample the current video into a canvas and check it is not black
        lum = page.evaluate("""() => { const v = __playback.stage.cur.v, c = document.createElement('canvas'); c.width = 64; c.height = 36;
            const x = c.getContext('2d'); x.drawImage(v, 0, 0, 64, 36); const d = x.getImageData(0, 0, 64, 36).data; let s = 0;
            for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4) / 3; }""")
        assert lum > 15, f"black frame (mean {lum:.1f}) on {st}"
    page.screenshot(path=str(SHOTS / "ios_rules_gameplay.png"))
    m = page.evaluate("() => __playback.metrics.session")
    holds = [x for x in m["decoderErrors"] if x.get("kind") in ("engine", "play")]
    print("edges played", seen, "| refusals emulated", page.evaluate("() => window.__refused || 0"))
    assert len(seen) >= 2 and not holds, holds
    assert not errs, errs
    ctx.close()
