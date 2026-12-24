"""The Drive mode (web/drive/), played from outside: the picture is drawn, the on-screen controller drives the car, a wall breaks it,
repair mends it, the character gets out and back in, and nobody can fall off the edge of the map. Uses the page's own built-in cars."""
import base64
import cv2, numpy as np, pytest
from test_gameplay import server, browser  # noqa: F401

GPU = "--use-angle=swiftshader"


@pytest.fixture(scope="module")
def page(server, browser):
    ctx = browser.new_context(viewport={"width": 812, "height": 375}, has_touch=True, is_mobile=True)
    p = ctx.new_page(); p.set_default_timeout(180000); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(f"{server}/drive/index.html?film&traffic&q=low&w=480&h=270"); p.wait_for_function("document.body.dataset.ready === '1'")
    yield p
    assert not errs, errs; ctx.close()


def play(page, seconds, **inputs):
    """Step the game with these inputs held; nothing is drawn, so it runs faster than real time."""
    return page.evaluate("""([t, i]) => { const g = __drive.game; Object.assign(g.input, { gas: 0, brake: 0, steer: 0, hand: 0 }, i); for (let k = 0; k < t * 60; k++) g.step(1 / 60);
      const c = g.me, v = c.v; return { kmh: v.speed * 3.6, health: v.health, x: v.pos.x, y: v.pos.y, z: v.pos.z, up: v.grounded, walking: !!g.walk, loose: Object.values(c.parts).filter(p => p.state).length }; }""", [seconds, inputs])


def test_the_scene_is_drawn(page):
    s = page.evaluate("() => { const g = __drive.game; g.step(1 / 60); g.render(1 / 60); return g.renderer.domElement.toDataURL('image/jpeg', .9); }")
    im = cv2.imdecode(np.frombuffer(base64.b64decode(s.split(",")[1]), np.uint8), 1); assert im.std() > 25 and 40 < im.mean() < 200
    assert len(np.unique(im.reshape(-1, 3) // 16, axis=0)) > 150, "a real picture, not a flat colour"


def test_the_on_screen_controller_reaches_the_car(page):
    """The same touch buttons as the rest of the game: RT is the gas and the left stick steers."""
    page.evaluate("() => { document.querySelector('#panel').hidden = true; __drive.input.enabled.gameplay = true; __drive.touch.apply(); document.querySelector('#touch').hidden = false; __drive.touch.fit(); }")
    at = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('#touch .tc')].map(e => { const r = (e.querySelector('.ring') || e).getBoundingClientRect(); return [e.dataset.id, [r.x + r.width / 2, r.y + r.height / 2]]; }))")
    c = page.context.new_cdp_session(page); gas = dict(x=at["rt"][0], y=at["rt"][1], id=1); st = dict(x=at["ls"][0], y=at["ls"][1], id=2)
    c.send("Input.dispatchTouchEvent", dict(type="touchStart", touchPoints=[gas])); c.send("Input.dispatchTouchEvent", dict(type="touchStart", touchPoints=[gas, st])); c.send("Input.dispatchTouchEvent", dict(type="touchMove", touchPoints=[gas, {**st, "x": st["x"] + 40}]))
    page.wait_for_timeout(200); held = page.evaluate("() => { for (let k = 0; k < 30; k++) __drive.read(); return { ...__drive.game.input }; }"); assert held["gas"] == 1 and held["steer"] > .5, held
    c.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[])); page.wait_for_timeout(200); free = page.evaluate("() => { for (let k = 0; k < 30; k++) __drive.read(); return { ...__drive.game.input }; }"); assert free["gas"] == 0 and abs(free["steer"]) < .05, free


def test_the_pedals(server, browser):
    """On a phone two pedals sit under the right thumb: hold gas, slide to brake without lifting, let go. Nothing overlaps them."""
    ctx = browser.new_context(viewport={"width": 808, "height": 364}, has_touch=True, is_mobile=True); p = ctx.new_page(); p.set_default_timeout(180000)
    p.goto(f"{server}/drive/index.html?q=low"); p.wait_for_function("document.body.dataset.ready === '1'"); p.tap("#go"); p.wait_for_function("!document.querySelector('#pedals').hidden"); p.wait_for_timeout(500)
    box = p.evaluate("() => Object.fromEntries([...document.querySelectorAll('.pedal, #touch .tc')].filter(e => getComputedStyle(e).display !== 'none').map(e => { const r = e.getBoundingClientRect(); return [e.dataset.p || e.dataset.id, [r.left, r.top, r.right, r.bottom]]; }))")
    assert not {"rt", "lt", "rs"} & set(box), "the pedals take their place"; names = list(box)
    for i, a in enumerate(names):
        for b in names[i + 1:]: assert min(box[a][2], box[b][2]) - max(box[a][0], box[b][0]) < 2 or min(box[a][3], box[b][3]) - max(box[a][1], box[b][1]) < 2, (a, b)
    c = p.context.new_cdp_session(p); mid = lambda k: ((box[k][0] + box[k][2]) / 2, (box[k][1] + box[k][3]) / 2); g, b = mid("gas"), mid("brake")
    touch = lambda kind, *at: c.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=[dict(x=x, y=y, id=1) for x, y in at])); held = lambda: p.evaluate("() => { __drive.read(); const i = __drive.game.input; return [i.gas, i.brake]; }")
    touch("touchStart", g); p.wait_for_timeout(300); assert held() == [1, 0]
    for k in range(1, 7): touch("touchMove", (g[0] + (b[0] - g[0]) * k / 6, g[1])); p.wait_for_timeout(80)
    p.wait_for_timeout(300); assert held() == [0, 1]; touch("touchEnd"); p.wait_for_timeout(300); assert held() == [0, 0]
    ctx.close()


def test_it_pulls_away_stops_and_backs_up(page):
    page.evaluate("() => __drive.game.reset()"); play(page, 1); fast = play(page, 4, gas=1); assert fast["kmh"] > 35 and fast["health"] > .95, fast
    slow = play(page, 1.5, brake=1); assert slow["kmh"] < 15, slow
    play(page, 1.5, brake=1); assert page.evaluate("() => __drive.game.me.v.vf") < -2, "held on, the brake backs the car up"


def test_a_hard_crash_breaks_it_and_repair_mends_it(page):
    page.evaluate("""() => { const g = __drive.game, b = g.L.buildings.reduce((a, q) => Math.hypot(q.x, q.z + 150) < Math.hypot(a.x, a.z + 150) ? q : a), v = g.me.v; g.reset();
      const s = Math.sign(b.z) || -1, z = b.z - s * (b.d / 2 + 14); v.place(b.x, 1, z, s < 0 ? 0 : Math.PI); v.body.setLinvel({ x: 0, y: 0, z: s * 30 }, true); }""")
    hit = play(page, 3); assert hit["health"] < .75 and hit["loose"] >= 1, hit
    page.evaluate("() => __drive.game.recover()"); ok = play(page, 1); assert ok["health"] == 1 and ok["loose"] == 0 and ok["up"] == 4, ok


def test_get_out_and_back_in(page):
    page.evaluate("() => { __drive.game.reset(); }"); play(page, 1); page.evaluate("() => __drive.game.exit()"); assert play(page, 3)["walking"]
    page.evaluate("() => __drive.game.enter()"); back = play(page, 3); assert not back["walking"]; assert play(page, 2, gas=1)["kmh"] > 10


def test_no_way_off_the_map(page):
    for x, z in ((300, 0), (-300, 40), (0, -260), (20, 260)):
        page.evaluate("([x, z]) => { __drive.game.me.v.place(x, 3, z, 0); }", [x, z]); p = play(page, 3); assert abs(p["x"]) < 240 and abs(p["z"]) < 170 and p["y"] > -2, p


def test_the_main_menu_and_settings_lead_here(page, server):
    js = (server + "/js/app.js", server + "/js/ui/settings-def.js"); a, s = [page.evaluate("async u => (await fetch(u)).text()", u) for u in js]
    assert "drive/index.html" in a and "driveGraphics" in s and "Maximum" in s


def test_a_wrong_file_gets_a_plain_answer(page):
    page.set_input_files("#pick", {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"})
    page.wait_for_function("/No car found/.test(document.querySelector('#packNote').textContent)"); assert page.evaluate("__drive.list.length") == 2


def test_sound_never_clips(page):
    """A full-throttle scrape with a crash on top, rendered offline through the game's own sound: loud, but inside the limits."""
    peak, rms = page.evaluate("""async () => { const c = new OfflineAudioContext(1, 48000 * 3, 48000), s = new __drive.Sound(c, c.destination, null); s.engine('pickup');
      for (let t = 0; t < 3; t += 1 / 30) s.update({ rpm: 1000 + 1500 * t, load: 1, sp: 30, skid: 1, dirt: 0, scrape: 1, water: 0, rim: 0, horn: false, health: 1, inside: false, on: true }, t); for (const t of [1, 1.05, 1.1]) s.crash(12, t);
      const d = (await c.startRendering()).getChannelData(0); let p = 0, q = 0; for (const v of d) { p = Math.max(p, Math.abs(v)); q += v * v; } return [p, Math.sqrt(q / d.length)]; }"""); assert peak < 1 and rms > .05, (peak, rms)
