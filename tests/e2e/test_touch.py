"""Mobile controller validation with real multi-touch (Chrome DevTools Input.dispatchTouchEvent), not mouse
emulation. Every control is pressed individually, held, tapped faster than one frame, and combined with
other fingers; layout regions are checked for overlap at several landscape phone sizes."""
import time
import pytest
from test_gameplay import server, browser, boot_to_menu, start_from, SHOTS  # noqa: F401  (fixtures)

BTN = {"lb": 4, "lt": 6, "rb": 5, "rt": 7, "view": 8, "menu": 9}
FACE = {"n": 3, "w": 2, "e": 1, "s": 0}
DPAD = {"up": 12, "down": 13, "left": 14, "right": 15}
SIZES = [(640, 360), (740, 360), (844, 390), (915, 412), (1024, 600), (1280, 720)]


class Touch:
    def __init__(self, page):
        self.cdp = page.context.new_cdp_session(page); self.pts = {}
    def _send(self, kind):
        self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 6, "radiusY": 6, "force": 1} for i, (x, y) in self.pts.items()]})
    def down(self, i, x, y): self.pts[i] = (x, y); self._send("touchStart")
    def move(self, i, x, y): self.pts[i] = (x, y); self._send("touchMove")
    def up(self, i):   # CDP touchEnd lists the points that END (verified by tracing pointer events)
        x, y = self.pts.pop(i); self.cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": [{"x": x, "y": y, "id": i}]})


def center(page, sel):
    b = page.locator(sel).bounding_box(); return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def frames(page, n=3):
    page.evaluate(f"() => new Promise(r => {{ let k = {n}; const f = () => (--k ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }})")


def held(page):
    return page.evaluate("() => [...__playback.input.state.buttons]")


@pytest.fixture()
def mobile(server, browser):
    ctx = browser.new_context(viewport={"width": 915, "height": 412}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server); start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window' && (__playback.stage.cur || __playback.engine.state.playback.composite) && __playback.input.enabled.gameplay")
    time.sleep(1.0)   # let fullscreen/orientation and layout settle before measuring control positions
    page.evaluate("() => { window.__presses = []; __playback.bus.on('button', b => b.kind === 'press' && __presses.push(b.button)); __playback.settings.set('devUnsupportedToasts', true); }")
    yield page, Touch(page), errs
    ctx.close()


def test_every_button_individually(mobile):
    page, t, errs = mobile
    targets = [(f".tc[data-id='{k}']", v) for k, v in BTN.items() if k not in ("menu", "view")]
    targets += [(f".tc.face .fb.{k}", v) for k, v in FACE.items()] + [(f".tc.dpad .dp.{k}", v) for k, v in DPAD.items()]
    for sel, code in targets:
        x, y = center(page, sel)
        t.down(1, x, y); frames(page)
        assert code in held(page), f"{sel} not registered while held"
        assert page.locator(sel).evaluate("e => e.classList.contains('pressed') || !!e.closest('.pressed')"), f"{sel} no visual feedback"
        t.up(1); frames(page)
        assert code not in held(page), f"{sel} stuck after release"
        # D-pad down keeps its layout after being pressed (old bug: 'down' class removed on release)
        if sel.endswith(".dp.down"):
            assert page.locator(sel).evaluate("e => getComputedStyle(e).gridRowStart") == "3"
    assert not errs, errs


def test_sub_frame_tap_registers(mobile):
    page, t, _ = mobile
    for sel, code in [(".tc.face .fb.w", 2), (".tc[data-id='rb']", 5)]:
        page.evaluate("() => __presses.length = 0")
        page.locator(sel).evaluate("""el => { const o = { bubbles: true, pointerId: 77, pointerType: 'touch', isPrimary: true };
            el.dispatchEvent(new PointerEvent('pointerdown', o)); el.dispatchEvent(new PointerEvent('pointerup', o)); }""")
        frames(page)
        assert code in page.evaluate("() => __presses"), f"tap on {sel} lost"


def test_multitouch_sticks_and_buttons(mobile):
    page, t, _ = mobile
    lx, ly = center(page, ".tc.stick[data-id='ls'] .ring"); rx, ry = center(page, ".tc.stick[data-id='rs'] .ring")
    r = page.locator(".tc.stick[data-id='rs'] .ring").bounding_box()["width"] / 2
    t.down(1, lx, ly); t.move(1, lx, ly - r * 0.8)                       # left thumb: forward
    t.down(2, rx, ry); [t.move(2, rx + r * k / 5, ry) for k in range(1, 5)]   # right thumb: continuous drag right
    frames(page)
    s = page.evaluate("() => __playback.input.state")
    assert s["ls"]["y"] < -0.5 and s["rs"]["x"] > 0.5, s
    assert held(page) == [], "stick touches pressed a button"
    fx, fy = center(page, ".tc.face .fb.n"); t.down(3, fx, fy); frames(page)  # third finger on a face button
    assert 3 in held(page)
    s = page.evaluate("() => __playback.input.state"); assert s["ls"]["y"] < -0.5 and s["rs"]["x"] > 0.5
    t.up(1); frames(page)                                                  # lifting one finger leaves the others alone
    s = page.evaluate("() => __playback.input.state")
    assert s["ls"]["m"] == 0 and s["rs"]["x"] > 0.5 and 3 in held(page)
    t.move(2, rx, ry + r * 0.8); frames(page)                              # drag continues downward
    assert page.evaluate("() => __playback.input.state.rs.y") > 0.5
    t.up(3); t.up(2); frames(page)
    s = page.evaluate("() => __playback.input.state"); assert s["rs"]["m"] == 0 and held(page) == []


def test_unbound_button_gives_feedback_not_silence(mobile):
    page, t, _ = mobile
    n = page.evaluate("() => __playback.metrics.session.unsupported.length")
    x, y = center(page, ".tc[data-id='lt']"); t.down(1, x, y); frames(page); t.up(1); frames(page)
    assert page.evaluate("() => __playback.metrics.session.unsupported.length") == n + 1
    page.wait_for_selector(".toast", timeout=2000)


def test_dpad_moves_lucia(mobile):
    page, t, _ = mobile
    page.evaluate("() => { window.__acts = []; __playback.bus.on('action', a => __acts.push(a.action)); }")
    x, y = center(page, ".tc.dpad .dp.down"); t.down(1, x, y); frames(page, 4)
    assert "MOVE_BACKWARD" in page.evaluate("() => __acts")
    page.wait_for_function("() => __playback.engine.state.playback.edge === 'window_turn_mission_trigger'", timeout=5000)
    t.up(1)


@pytest.mark.parametrize("w,h", SIZES)
def test_layout_regions_distinct(server, browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True)
    page = ctx.new_page(); boot_to_menu(page, server); start_from(page, "window")
    for layout in ("xbox", "ps5"):
        page.evaluate(f"() => __playback.settings.set('controllerLayout', '{layout}')"); frames(page)
        rects = page.evaluate("""() => [...document.querySelectorAll('#touch .tc.shoulder, #touch .tc.mini, #touch .dp:not(.mid), #touch .fb, #touch .stick .ring')]
            .map(e => { const b = e.getBoundingClientRect(); return { id: (e.closest('.tc').dataset.id) + ':' + e.className, x1: b.left, y1: b.top, x2: b.right, y2: b.bottom }; })""")
        for i, a in enumerate(rects):
            assert a["x1"] >= -1 and a["y1"] >= -1 and a["x2"] <= w + 1 and a["y2"] <= h + 1, f"{a['id']} off-screen at {w}x{h}"
            for b in rects[i + 1:]:
                ov = min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]), min(a["y2"], b["y2"]) - max(a["y1"], b["y1"])
                assert ov[0] <= 0.5 or ov[1] <= 0.5, f"{a['id']} overlaps {b['id']} at {w}x{h} ({layout})"
            # keep the centre of the frame (where Lucia is) clear
            cx = (min(a["x2"], 0.68 * w) - max(a["x1"], 0.32 * w)); cy = (min(a["y2"], 0.85 * h) - max(a["y1"], 0.1 * h))
            assert cx <= 0 or cy <= 0, f"{a['id']} covers the centre at {w}x{h}"
    if (w, h) == (844, 390): page.screenshot(path=str(SHOTS / "mobile_layout_844x390.png"))
    ctx.close()
