"""The default experience at the window: a free camera on the LOOK stick and one unbroken walk to Zoey, driven
with the real on-screen sticks at iPhone size under iPhone media rules. Checks what a player would notice:
every direction answers, letting go stops the camera, nothing moves without input, the world keeps living,
walking happens only while MOVE is held, and there is no visible jump anywhere on the way."""
import io, time
import cv2, numpy as np, pytest
from test_gameplay import server, browser, boot_to_menu, start_from, SHOTS, WEB  # noqa: F401
from test_touch import Touch
from test_ios_media import WEBKIT_RULES

INFO = "() => { const l = __playback.look; return { active: l.active, mode: l.mode, yaw: l.yaw, pitch: l.pitch, t: l.video.currentTime, done: l.done, beat: __playback.engine.state.scene.beat, errors: __playback.metrics.session.decoderErrors.length }; }"


def grab(page):
    """The game canvas itself (no HUD, no page), 320 px wide."""
    b = page.evaluate("""() => { const c = __playback.look.canvas, d = document.createElement('canvas'), s = Math.min(c.width / 16, c.height / 9), w = 16 * s, h = 9 * s; d.width = 320; d.height = 180;
        d.getContext('2d').drawImage(c, (c.width - w) / 2, (c.height - h) / 2, w, h, 0, 0, 320, 180); return [...d.getContext('2d').getImageData(0, 0, 320, 180).data]; }""")
    return np.array(b, np.uint8).reshape(180, 320, 4)[..., :3].astype(np.int16)


@pytest.fixture()
def game(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=1)
    ctx.add_init_script(WEBKIT_RULES); page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server, direct=True, free=True); start_from(page, "window")
    page.wait_for_function("() => __playback.look && __playback.look.active", timeout=30000); time.sleep(0.6)
    yield page, Touch(page); assert not errs, errs; ctx.close()


def stick(page, t, which, dx, dy):
    b = page.locator(f"#touch .tc[data-id={which}] .ring").bounding_box(); c = (b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    t.down(1, *c)
    for k in (1, 2, 3): t.move(1, c[0] + dx * b["width"] * 0.45 * k / 3, c[1] + dy * b["width"] * 0.45 * k / 3)


def test_look_stick_turns_every_way_and_stops(game):
    page, t = game; info = lambda: page.evaluate(INFO)
    a = info(); time.sleep(1.2); b = info()
    assert (a["yaw"], a["pitch"]) == (b["yaw"], b["pitch"]), "camera moved without input"
    for name, dx, dy, key, sign in (("right", 1, 0, "yaw", 1), ("left", -1, 0, "yaw", -1), ("up", 0, -1, "pitch", 1), ("down", 0, 1, "pitch", -1)):
        a = info(); stick(page, t, "rs", dx, dy); time.sleep(0.35); m = info(); t.up(1); time.sleep(0.7); e = info(); time.sleep(0.5); f = info()
        print(f"look {name}: {key} {a[key]:.1f} -> {m[key]:.1f} held, {e[key]:.1f} after letting go")
        assert (e[key] - a[key]) * sign > 3, name
        assert abs(e["yaw"] - f["yaw"]) < 0.05 and abs(e["pitch"] - f["pitch"]) < 0.05, "camera kept moving after release"
    page.screenshot(path=str(SHOTS / "free_camera_phone.png"))
    # the world keeps living while nothing is touched
    x = [grab(page) for _ in range(6) if not time.sleep(0.25)]; d = max(np.abs(x[0] - y).max() for y in x[1:]); print("largest pixel change at rest", d); assert d > 8
    assert x[0].mean() > 15


def test_no_jump_while_turning(game):
    """Steps the camera in 0.5 degree steps along paths over the covered area: each step must change the picture about as
    much as its neighbours do. A hard join would stand out."""
    page, _ = game
    page.evaluate("() => { const l = __playback.look; cancelAnimationFrame(l.raf); l.life = 0; l.leaving = true; }")
    worst = 0
    for name, pts in (("across", [(-20 + .5 * i, -10.7) for i in range(140)]), ("upper", [(1 + .5 * i, -3.5 - .055 * i) for i in range(90)]), ("low to high", [(8, -22 + .5 * i) for i in range(40)]), ("far left column", [(-21.8, -9 + .5 * i) for i in range(29)])):
        prev, D = None, []
        for y, p in pts:
            page.evaluate("""async ([y, p]) => { const l = __playback.look; [l.yaw, l.pitch] = l.hold(y, p); l.vy = l.vp = 0;
                for (let k = 0; k < 60; k++) { l.drawLook(performance.now(), 0.05); if (l.at.v.every((v, i) => l.at.w[i] < 0.011 || (l.slot.get(v) && l.slot.get(v).a >= 1))) break; await new Promise(r => setTimeout(r, 8)); } l.drawLook(performance.now(), 0.05); }""", [y, p])
            g = cv2.GaussianBlur(grab(page).astype(np.float32), (0, 0), 1.0); D.append(np.abs(g - prev).mean() if prev is not None else None); prev = g
        D = np.array(D[1:]); med = np.array([np.median(D[max(0, i - 6):i + 7]) for i in range(len(D))]); r = D / np.maximum(med, 0.4); k = int(r.argmax())
        print(f"{name}: step change median {np.median(D):.2f}, largest {D.max():.2f}, worst against its neighbours x{r.max():.2f} at {pts[k + 1]}"); worst = max(worst, r.max())
    assert worst < 2.6


def alive(page, n=6):
    """Smallest picture change over 0.3 s while nobody touches the controls."""
    g = [grab(page) for _ in range(n) if not time.sleep(0.3)]; return min(float(np.abs(a - b).mean()) for a, b in zip(g, g[1:]))


def test_world_never_pauses_on_the_way_to_zoey(game):
    page, t = game; info = lambda: page.evaluate(INFO); standing = "() => __playback.look.idling && __playback.look.mix >= 1"
    w = alive(page); print(f"at the window: change {w:.2f}"); assert w > 0.8
    stick(page, t, "rs", -1, 0); time.sleep(0.9); t.up(1); time.sleep(0.3)      # start from the far left: the camera has to find its way
    stick(page, t, "ls", 0, -1); page.wait_for_function("() => __playback.look.mode === 'walk'", timeout=15000); time.sleep(0.5); t.up(1)
    for k in range(5):
        page.wait_for_function(standing, timeout=60000); a = info(); w = alive(page); b = info(); sid = page.evaluate("() => __playback.look.def.walk.stops[__playback.look.next].id")
        print(f"standing at {sid}: walk stays at {a['t']:.2f} s, change {w:.2f}"); assert abs(a["t"] - b["t"]) < 0.02, "she walked on without MOVE"; assert w > 0.8, "the world stood still"
        if k < 4: stick(page, t, "ls", 0, -1); page.wait_for_function("() => !__playback.look.idling", timeout=5000); time.sleep(0.1); t.up(1)
    c = info(); assert c["beat"] == "zoey" and c["done"] and c["errors"] == 0, c
    assert page.is_visible(".hud-prompt"); page.screenshot(path=str(SHOTS / "free_camera_zoey.png")); last = grab(page)
    page.evaluate("() => __playback.bus.emit('action', { action: 'INTERACT' })"); page.wait_for_function("() => __playback.engine.state.playback.edge === 'zoey_press_x' && !__playback.look.active", timeout=10000)
    at = page.evaluate("() => __playback.look.lastHandover"); cap = cv2.VideoCapture(str(WEB / page.evaluate("() => __playback.engine.state.playback.variant"))); cap.set(cv2.CAP_PROP_POS_FRAMES, round(at * 30)); _, first = cap.read()
    d = np.abs(cv2.resize(first, (320, 180), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.int16) - last).mean(); print(f"talk starts {at:.2f} s in; difference to the picture before it {d:.2f}"); assert d < 12


def test_holding_move_walks_straight_through(game):
    page, t = game; page.evaluate("() => { window.__stands = []; __playback.bus.on('look-stand', x => __stands.push(x.id)); }")
    stick(page, t, "ls", 0, -1); page.wait_for_function("() => __playback.look.done", timeout=60000); t.up(1); assert page.evaluate("() => __stands") == ["zoey"]


def test_opening_hands_over_to_free_camera(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 350}); page = ctx.new_page(); boot_to_menu(page, server, direct=True, free=True); start_from(page, "window")
    page.wait_for_function("() => __playback.look.active", timeout=30000)
    page.evaluate("() => { const e = __playback.engine, x = e.scene.edges.find(k => k.id === 'intro_cinematic'); e.look.stop(0); e.state.scene.beat = 'intro'; return e.play(x, {}); }"); time.sleep(0.5)
    page.evaluate("() => { const v = __playback.stage.cur.v; v.currentTime = v.duration - 0.6; }"); page.wait_for_function("() => __playback.look.active", timeout=15000); time.sleep(2.2)
    s = page.evaluate(INFO); start = page.evaluate("() => __playback.look.def.start"); assert abs(s["pitch"] - start[1]) < 0.1, s; assert page.evaluate("() => __playback.look.canvas.style.opacity") == "0.996"; ctx.close()
