"""The default experience at the window: a free camera on the LOOK stick and one unbroken walk to Zoey, driven
with the real on-screen sticks at iPhone size under iPhone media rules. Checks what a player would notice:
every direction answers, letting go stops the camera, nothing moves without input, the world keeps living,
walking happens only while MOVE is held, and there is no visible jump anywhere on the way."""
import io, time
import cv2, numpy as np, pytest
from test_gameplay import server, browser, boot_to_menu, start_from, SHOTS, WEB  # noqa: F401
from test_touch import Touch
from test_ios_media import WEBKIT_RULES

INFO = "() => { const l = __playback.look; return { active: l.active, mode: l.mode, yaw: l.yaw, pitch: l.pitch, t: l.video.currentTime, place: l.place, x: l.strip ? l.strip.x : 0, beat: __playback.engine.state.scene.beat, errors: __playback.metrics.session.decoderErrors.length }; }"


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


def at(page, place, timeout=60):
    page.wait_for_function("n => __playback.look.place === n && __playback.look.mix >= 1", arg=place, timeout=timeout * 1000)


def go(page, t, dx, dy, until):
    """Hold MOVE until she stands at `until`."""
    stick(page, t, "ls", dx, dy); page.wait_for_function("n => __playback.look.place === n", arg=until, timeout=60000); t.up(1); at(page, until)


def test_cell_to_the_bunks(game):
    """Window -> table (look around) -> Zoey (talk) -> Yolanda (talk, wrong answer, right answer) -> bunks -> guard, all by touch.
    The world has to keep moving at every place, and she may never walk on by herself."""
    page, t = game; info = lambda: page.evaluate(INFO); w = alive(page); print(f"window: change {w:.2f}"); assert w > 0.8
    stick(page, t, "rs", -1, 0); time.sleep(0.9); t.up(1); time.sleep(0.3)      # start from the far left: the camera has to find its way

    def lively(name, least=0.35):
        a = info(); w = alive(page); b = info(); print(f"{name}: change {w:.2f}"); assert b["place"] == name and abs(a["t"] - b["t"]) < 0.02, (a, b); assert w > least, "the world stood still"
    go(page, t, 0, -1, "table"); lively("table")
    for name, dx, sign in (("right", 1, 1), ("left", -1, -1)):
        x0 = info()["x"]; stick(page, t, "rs", dx, 0); time.sleep(0.6); t.up(1); time.sleep(0.5); x1 = info()["x"]; time.sleep(0.4); print(f"look {name} at the table: {x0:.0f} -> {x1:.0f}")
        assert (x1 - x0) * sign > 8 and abs(info()["x"] - x1) < 0.05
    page.screenshot(path=str(SHOTS / "cell_look_table.png"))
    go(page, t, -1, 0, "zoey"); lively("zoey"); assert page.is_visible(".hud-prompt")
    act = lambda: page.evaluate("() => __playback.bus.emit('action', { action: 'INTERACT' })"); act(); at(page, "zafter"); lively("zafter")
    go(page, t, 0, -1, "yolanda"); lively("yolanda"); act(); at(page, "answers"); lively("answers"); assert page.locator(".hud-ask button").count() == 3
    page.screenshot(path=str(SHOTS / "cell_answers.png")); page.tap(".hud-ask [data-id=uranus]"); page.wait_for_function("() => !__playback.look.place"); at(page, "answers"); assert page.locator(".hud-ask button").count() == 2
    page.tap(".hud-ask [data-id=venus]"); at(page, "yfree"); lively("yfree")
    stick(page, t, "ls", -1, 0); page.wait_for_function("() => __playback.look.seg === 'bunk'", timeout=10000); t.up(1); at(page, "bunk12"); lively("bunk12", 0.12)
    go(page, t, 0, -1, "guard"); lively("guard", 0.1); c = info(); assert c["errors"] == 0, c


def test_cell_straight_to_the_door_and_out(game):
    """The other way round: straight to Yolanda, no talk, camera to the door, out with the guard, end card."""
    page, t = game; go(page, t, 0, -1, "table"); go(page, t, 0, -1, "yolanda"); assert page.evaluate("() => __playback.look.seg") == "d"
    stick(page, t, "rs", 1, 0); time.sleep(1.0); t.up(1); time.sleep(0.3); x = page.evaluate(INFO)["x"]; print("camera turned to the door:", round(x)); assert x > 30
    page.screenshot(path=str(SHOTS / "cell_door.png")); go(page, t, 0, -1, "gdoor")
    stick(page, t, "ls", 0, -1); time.sleep(1.0); t.up(1); page.wait_for_function("() => !document.querySelector('#endcard').hidden", timeout=40000); assert page.evaluate(INFO)["errors"] == 0


def test_joins_between_playthroughs_have_no_jump():
    """Every way starts on (nearly) the picture the place before it shows, and the spoken lines sit inside their ways."""
    import json
    D = json.loads((WEB / "data" / "lookfield.json").read_text()); C = D["cell"]; f = lambda k: cv2.VideoCapture(str(WEB / D["files"][k]["url"]))
    v = f("cell")

    def frame(c, t):
        c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, im = c.read(); assert ok, t; return cv2.GaussianBlur(cv2.resize(im, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1)
    still = {n: frame(f("idle_" + n), 0) for n in C["nodes"]}; worst = 0
    for w in C["ways"].values():
        for s in w["stops"]:
            if s.get("node"): d = np.abs(frame(v, s["t"] - 0.01) - still[s["node"]]).mean(); print(f"arriving at {s['node']}: {d:.1f}"); worst = max(worst, d)
    for n, N in C["nodes"].items():
        for e in N.get("exits", []):
            if e.get("seg") and not e.get("x") and not N.get("alt"): d = np.abs(frame(v, C["ways"][e["seg"]]["from"] + 0.01) - still[n]).mean(); print(f"{n} -> {e['seg']}: {d:.1f}"); worst = max(worst, d)
    assert worst < 14


def test_opening_hands_over_to_free_camera(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 350}); page = ctx.new_page(); boot_to_menu(page, server, direct=True, free=True); start_from(page, "window")
    page.wait_for_function("() => __playback.look.active", timeout=30000)
    page.evaluate("() => { const e = __playback.engine, x = e.scene.edges.find(k => k.id === 'intro_cinematic'); e.look.stop(0); e.state.scene.beat = 'intro'; return e.play(x, {}); }"); time.sleep(0.5)
    page.evaluate("() => { const v = __playback.stage.cur.v; v.currentTime = v.duration - 0.6; }"); page.wait_for_function("() => __playback.look.active", timeout=15000); time.sleep(2.2)
    s = page.evaluate(INFO); start = page.evaluate("() => __playback.look.def.start"); assert abs(s["pitch"] - start[1]) < 0.1, s; assert page.evaluate("() => __playback.look.canvas.style.opacity") == "0.996"; ctx.close()
