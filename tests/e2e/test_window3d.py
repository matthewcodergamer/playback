"""The 3D window scene (web/lab/window3d.html), inspected from outside: is it a real space?
Objects must move against each other exactly as their distance says, no hole may open anywhere a player can stand, the picture must
stay close to what was recorded from the same spots, and the sticks must behave: no input, no camera movement, but a living scene."""
import base64, json, os, re, time
import cv2, numpy as np, pytest
from test_gameplay import server, browser  # noqa: F401
from test_touch import Touch
REF = os.path.join(os.path.dirname(__file__), "ref3d")
HER = os.path.join(os.path.dirname(__file__), "..", "..", "web", "lab", "w3d")
SETTLE = "async (j) => { const L = __lab; L.her.fixed = j.turn ?? 0; Object.assign(L.on, { detail: true, cell: true, figure: true, yard: true, sun: true, clay: false, probe: false }, j.on || {}); if (j.follow) L.follow(...j.follow); L.still({ ...(j.view || {}), time: j.time || 0 }); await new Promise(r => setTimeout(r, 450)); L.still({ time: j.time || 0 }); await new Promise(r => setTimeout(r, 150)); L.still({ time: j.time || 0 }); return document.querySelector('#view').toDataURL('image/png'); }"


def shot(page, **job):
    return cv2.imdecode(np.frombuffer(base64.b64decode(page.evaluate(SETTLE, job).split(",")[1]), np.uint8), 1)[..., :3]


@pytest.fixture()
def lab(request, server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 504}); page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"{server}/lab/window3d.html?shot" + ("" if any(k in request.node.name for k in ("hair", "recorded")) else "&hair=0") + ("&life" if "scene" in request.node.name else ""), timeout=90000, wait_until="commit"); page.wait_for_selector("body[data-ready]", timeout=240000); yield page; assert not errs, errs
    page.evaluate("() => document.querySelector('#view').toDataURL('image/jpeg').length")      # let the pictures that are still queued be drawn here, or the next test waits for them while its page loads
    ctx.close()


def test_things_move_by_their_distance(lab):
    """Camera moved sideways by about 30 cm: things all over the cell are found again where their measured place in the room predicts."""
    pts = {"poster": [67.8, 1.8, 60.0], "cup": [34.25, -6.9, 47.42], "partition": [2.3, 2.6, 44.2], "stool": [30.2, -11.6, 51.63], "drain": [18.5, -16.35, 40.6]}; on = dict(figure=False, yard=False)
    A, B = dict(c=[-14.0, 2.0, 34.0], yaw=101, pitch=-10), dict(c=[-12.6, 2.0, 37.0], yaw=101, pitch=-10); a = shot(lab, view=A, on=on); pa = {k: lab.evaluate("p => __lab.project(p, 896, 504)", v) for k, v in pts.items()}; b = shot(lab, view=B, on=on); pb = {k: lab.evaluate("p => __lab.project(p, 896, 504)", v) for k, v in pts.items()}
    seen = {}
    for k in pts:
        (x, y, _), (u, v, _) = pa[k], pb[k]
        if not (30 < x < 866 and 30 < y < 474 and 50 < u < 846 and 50 < v < 454): continue
        t = a[int(y) - 14:int(y) + 14, int(x) - 14:int(x) + 14]; s = b[int(v) - 40:int(v) + 40, int(u) - 40:int(u) + 40]; r = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED); _, m, _, (mx, my) = cv2.minMaxLoc(r); seen[k] = (u - x, mx + 14 - 40 + int(u) - int(x), m)
    print("shift predicted / measured / match:", {k: tuple(round(float(q), 2) for q in v) for k, v in seen.items()}); assert len(seen) >= 3
    for k, (want, got, m) in seen.items(): assert abs(want - got) < 9, k
    w = [v[0] for v in seen.values()]; assert max(w) - min(w) > 18, "near and far must move differently"


def test_no_hole_anywhere_a_player_can_stand(lab):
    rng = np.random.default_rng(3); worst = 0
    for _ in range(40):
        c = lab.evaluate("p => __lab.stand([-3, 2, 20], p)", [float(v) for v in (rng.uniform(-15, 66), rng.uniform(-6, 6), rng.uniform(4, 62))]); im = shot(lab, view=dict(c=c, yaw=float(rng.uniform(-180, 180)), pitch=float(rng.uniform(-35, 25))), on=dict(probe=True, sun=False)); hole = ((im[..., 0] > 190) & (im[..., 2] > 190) & (im[..., 1] < 60)).mean(); worst = max(worst, hole)
    print("largest hole", worst); assert worst < .0005


def test_close_to_the_recorded_picture(lab):
    for r in json.load(open(os.path.join(REF, "views.json"))):                    # four places at the window, four along the walk through the cell; people are masked out
        want = cv2.imread(os.path.join(REF, r["image"])).astype(np.float32); m = cv2.imread(os.path.join(REF, r["mask"]), 0) > 0; got = cv2.resize(shot(lab, view=r["view"], on=dict(figure=r["her"])), (want.shape[1], want.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)
        d = np.abs(cv2.GaussianBlur(want, (0, 0), 1.5) - cv2.GaussianBlur(got, (0, 0), 1.5))[m].mean(); print(r["image"], "mean difference %.1f of 255" % d); assert d < 20


def her_mesh():
    """Her file as the page reads it: 32 bytes a vertex (position, normal and material, texture place, four bones, four weights)."""
    H = json.load(open(os.path.join(HER, "her.json"))); v = np.frombuffer(open(os.path.join(HER, "her.bin"), "rb").read(), np.uint8, H["verts"] * 32).reshape(-1, 32)
    return H, v[:, :12].copy().view(np.float32), v[:, 15], v[:, 20:28].copy().view(np.uint16), v[:, 28:32] / 255.0


def test_she_moves_without_a_jump(lab):
    """She is a skinned figure playing two idles in turn: she is never frozen, one idle crosses into the other and the loop closes without a jump."""
    m = np.array(lab.evaluate("() => { const P = __lab.her.clips.slice(0, 2).reduce((a, c) => a + c.frames / c.fps - .9, 0), N = Math.round(P * 30); return Array.from({ length: N + 1 }, (_, i) => Array.from(__lab.poseAt(P + i * P / N))); }"))
    H, p, _, j, w = her_mesh(); p, j, w = p[::7], j[::7], w[::7]; q = np.c_[p, np.ones(len(p))]; m = m.reshape(len(m), H["joints"], 3, 4)
    at = np.array([np.einsum("vb,vbij,vj->vi", w, f[j], q) for f in m]); step = np.linalg.norm(np.diff(at, axis=0), axis=2).max(1) * 100; wide = np.linalg.norm(at - at[0], axis=2).max() * 100
    print("fastest point per frame: typical %.2f cm, most %.2f cm, seam %.2f cm; widest movement %.1f cm" % (np.median(step), step.max(), np.linalg.norm(at[0] - at[-1], axis=1).max() * 100, wide))
    assert np.linalg.norm(at[0] - at[-1], axis=1).max() < .005; assert step.max() < 5; assert wide > 2


def test_every_movement_plays(lab):
    """Each of her movements loads, keeps a shoe on the floor and goes round without a jump at the end."""
    H, p, kind, j, w = her_mesh(); sole = kind == 4; q = np.c_[p[sole], np.ones(sole.sum())]; js, ws = j[sole], w[sole]
    for i, c in enumerate(H["clips"]):
        n = 60; P = c["frames"] / c["fps"] - c["blend"]; got = np.array(lab.evaluate("async ([i, P, n]) => { const h = __lab.her; h.reset(); await h.play(i); __lab.go(0, 0, .6); const o = []; for (let k = 0; k <= n; k++) { h.fixed = P + P * k / n; o.push(Array.from(h.pose(0)), h.ground); } const e = 1 / 120; h.fixed = 2 * P - e; o.push(Array.from(h.pose(0))); h.fixed = 2 * P + e; o.push(Array.from(h.pose(0))); h.fixed = null; return [o.filter(Array.isArray), h.ground]; }", [i, P, n]), dtype=object)
        m = np.array(got[0], float).reshape(-1, H["joints"], 3, 4); at = np.array([np.einsum("vb,vbij,vj->vi", ws, f[js], q) for f in m]); low = (at[:-2, :, 1].min(1) - got[1]) * 100
        seam = np.linalg.norm(at[-1] - at[-2], axis=1).max() * 60 / 100 * 100; print("%-11s lowest shoe %.1f to %.1f cm, speed over the join %.1f m/s" % (c["name"], low.min(), low.max(), seam / 1)); assert low.min() > -1.5, c["name"]; assert seam < 16, c["name"]


def test_she_walks_where_there_is_room(lab):
    """MOVE takes her round the cell: she turns the way she is sent, her feet keep still on the floor, nothing solid is walked through, and the camera stays outside things and near her."""
    lab.evaluate("() => { __lab.her.reset(); }"); a = np.array(lab.evaluate("() => __lab.go(0, -.6, 2, true).map((v) => v.map(Number))"), dtype=float); assert a[-1, 1] > 20, "pulled towards the camera she comes into the room"; assert a[-1, 3] == 1, "at this push she walks"
    v = np.hypot(*np.diff(a[:, :2], axis=0)[-20:].T).mean() * 30 / 11; print("walking %.2f metres a second" % v); assert .9 < v < 1.6
    fast = np.array(lab.evaluate("() => { const L = __lab; L.her.x = 23.3; L.her.z = 28; L.want.az = L.view.az = 180; L.go(0, 0, .5); return L.go(0, 1, 1.1, true, 1).map((v) => v.map(Number)); }"), dtype=float); assert fast[-1, 3] >= 2, "one click of the stick and she runs"; assert np.hypot(*np.diff(fast[:, :2], axis=0)[-8:].T).mean() * 30 / 11 > 1.8
    still = lab.evaluate("() => { __lab.go(0, 0, 1); const h = __lab.her, x = h.x; __lab.go(0, 0, 1); return [h.state, h.x - x]; }"); assert still == ["idle", 0], "let go, she stands"
    r = lab.evaluate("""() => { let s = 7, bad = 0, cam = 0, close = 0, n = 0, jump = 0, quick = 0, seen = new Set(), last = null; const R = () => (s = s * 16807 % 2147483647) / 2147483647;
      for (let k = 0; k < 260; k++) { const a = R() * 6.283, m = .3 + R() * .75; for (const q of __lab.go(Math.cos(a) * m, Math.sin(a) * m, .5 + R() * 1.6, true)) { n++; if (!__lab.room(q[0], q[1])) bad++; if (__lab.within(q[4], q[5], q[6])) cam++; if (q[7] < 7) close++; if (last) { const d = Math.hypot(q[4] - last[4], q[5] - last[5], q[6] - last[6]); jump = Math.max(jump, d); if (d > 3.5) quick++; } last = q; seen.add(Math.round(q[0] / 8) + ',' + Math.round(q[1] / 8)); } } return { n, bad, cam: cam / n, close: close / n, jump, quick: quick / n, places: seen.size }; }""")
    print(r); assert r["bad"] == 0; assert r["cam"] < .01; assert r["close"] < .12; assert r["jump"] < 8 and r["quick"] < .006, "the camera draws in, it does not snap"; assert r["places"] > 25


def test_her_feet_hold_the_floor(lab):
    """The tree's last step: whichever shoe stands stays on its spot while she starts, walks, turns, runs and stops, and no shoe goes through the floor."""
    lab.evaluate("() => { __lab.her.reset(); }"); a = np.array(lab.evaluate("() => { const o = []; for (const [x, y, t] of [[0, -.5, 2], [0, 0, 1], [0, -.8, 1.2], [.6, .1, 1], [-.6, -.2, 1.4], [0, 0, 1], [0, 1, 1.2], [.7, .7, 1], [0, 0, 1.2], [0, .55, 2], [0, 0, 1]]) o.push(...__lab.go(x, y, t, true)); return o.map((v) => v.map(Number)); }"), dtype=float)
    f = a[:, 8:16].reshape(-1, 2, 4); held = (f[1:, :, 3] > 0) & (f[:-1, :, 3] > 0); slip = np.linalg.norm(np.diff(f[:, :, :2], axis=0), axis=2)[held] * 100
    print("standing shoes, per frame: half move less than %.2f cm, 90%% less than %.2f cm; lowest point %.2f cm" % (np.median(slip), np.percentile(slip, 90), f[:, :, 2].min() * 100)); assert np.median(slip) < .1 and np.percentile(slip, 90) < .6; assert f[:, :, 2].min() > -.004


def test_shirt_keeps_its_shade_in_the_sun(lab):
    """Seen from the sunny side her orange top is lit, not burnt out, and clearly brighter than from the dark side."""
    see = lambda c, yaw, p: (lambda im, q: im[int(q[1]) - 20:int(q[1]) + 20, int(q[0]) - 20:int(q[0]) + 20])(shot(lab, view=dict(c=c, yaw=yaw, pitch=0), on=dict(cell=False, yard=False, detail=False)), lab.evaluate("(p) => __lab.project(p, 896, 504)", p))
    a, b = see([-1.3, -2, -11], 180, [-1.32, -1.6, 3.2]), see([-1.3, -2, 20], 0, [-1.32, -1.6, 6.2]); print("sunny side", a.mean((0, 1)).round(), "dark side", b.mean((0, 1)).round())
    assert a[..., 2].mean() > b[..., 2].mean() * 1.25 and (a.min(-1) >= 250).mean() < .01; assert all(p[..., 2].mean() > 1.8 * p[..., 0].mean() for p in (a, b)), "orange from both sides"


def suit():
    """The orange top and trousers as the page reads them: 28 bytes a corner (place, direction and part, four bones, four weights, point of cloth, how far off the skin, how far it may stray)."""
    H = json.load(open(os.path.join(HER, "her.json"))); S = H["suit"]; raw = open(os.path.join(HER, "her_suit.bin"), "rb").read(); assert len(raw) == S["corners"] * 28 + S["index"] * 2
    v = np.frombuffer(raw, np.uint8, S["corners"] * 28).reshape(-1, 28); return H, v[:, :12].copy().view(np.float32), v[:, 15], v[:, 16:20], np.frombuffer(raw, np.uint16, S["index"], S["corners"] * 28).reshape(-1, 3)


def test_she_is_dressed():
    """Only her face, neck and hands are bare: her own mesh holds no skin between the collar and the ankles, and the suit covers all of it."""
    H, p, kind, _, _ = her_mesh(); trunk = (np.abs(p[:, 0]) < .30) & (p[:, 1] < .36) & (p[:, 1] > H["clips"][0]["ground"] + .1); assert not (kind[trunk] == 2).any(), "no bare skin under the clothes"
    _, q, part, bones, tri = suit(); assert set(np.unique(part)) == {0, 1, 2} and bones.max() < H["joints"] and tri.max() < len(q); c = q[tri].mean(1)
    for lo, hi in ((-.9, -.5), (-.5, -.2), (-.19, .1), (.1, .3)):
        for side in (1, -1): s = (c[:, 1] > lo) & (c[:, 1] < hi) & (np.sign(c[:, 2] + .01) == side); assert s.sum() > 150, "cloth in front and behind at every height"


def test_the_suit_is_cloth_that_stays_on_her(lab):
    """While she walks, runs, turns and stops, the cloth moves by itself, never leaves her, never blows up, and keeps to the length of its threads; held still, the same moment gives the same folds."""
    r = lab.evaluate("""() => { const L = __lab, C = L.G.her.cloth, out = [], S = Object.assign((h) => ({ free: true, c: [h.x, 0, h.z + 14], yaw: 0, pitch: -10 }), { yaw: 180 }); L.her.reset(); Object.assign(L.on, { cell: false, yard: false, detail: false });
      const far = () => { let a = 0, b = 0, bad = 0; for (let i = 0; i < C.x.length; i += 3) { const d = Math.hypot(C.x[i] - C.base[i], C.x[i + 1] - C.base[i + 1], C.x[i + 2] - C.base[i + 2]); a = Math.max(a, d - C.far[i / 3]); b = Math.max(b, d); if (!isFinite(d)) bad++; } return [a, b, bad]; };
      for (const [x, y, n, gear] of [[0, 0, 4, 0], [0, .7, 14, 0], [0, 1, 14, 1], [1, 0, 8, 1], [0, 0, 8, 0]]) { L.film(x, y, n, gear, S); out.push(far()); } const o = { c: [0, 0, 18], yaw: 0, pitch: -5, free: true }; L.still({ ...o }); const a = Array.from(C.data.slice(0, 900)); L.still({ ...o, c: [2, 0, 18] }); const b = Array.from(C.data.slice(0, 900)); Object.assign(L.on, { cell: true, yard: true, detail: true }); L.her.reset(); return [out, Math.max(...a.map((v, i) => Math.abs(v - b[i])))]; }""")
    m = np.array(r[0]); print("further than allowed %.4f m, moves on its own up to %.1f cm" % (m[:, 0].max(), m[:, 1].max() * 100)); assert m[:, 2].max() == 0 and m[:, 0].max() < 1e-3 and .02 < m[:, 1].max() < .12; assert r[1] < 1e-4, "the same folds to a tenth of a millimetre"


def test_her_brows_and_lashes_sit_on_her_face():
    H, p, kind, j, w = her_mesh(); A = H["hair"]; raw = open(os.path.join(HER, "her_hair.bin"), "rb").read(); assert len(raw) == A["verts"] * 20 + A["index"] * 2
    v = np.frombuffer(raw, np.uint8, A["verts"] * 20).reshape(-1, 20); q = v[:, :12].copy().view("<f4").astype(float); part, along = v[:, 19], v[:, 18]; face = p[kind == 0]
    assert set(j[kind == 0][w[kind == 0] > 0]) >= {A["joint"]}                                      # they ride the bone the face rides
    for k, least in ((0, 1000), (1, 200)):                                                            # over a thousand brow hairs, a few hundred lashes, each starting on the skin
        roots = q[(part == k) & (along == 0)]; assert len(roots) > least and max(np.linalg.norm(face - r, axis=1).min() for r in roots[::9]) < .0035
    assert abs(q[:, 0].max() + q[:, 0].min()) < 1e-6 and np.ptp(q[:, 1]) < .04                       # both sides, round the eyes only


def test_going_round_her_is_smooth(lab):
    """Walk round her in one-degree steps, across several of the recorded angles: no step may stand out, or she would seem to snap or flicker."""
    her = (slice(60, 500), slice(60, 460)); pics = [cv2.resize(shot(lab, follow=[a, -6], turn=0, on=dict(yard=False))[her], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32) for a in np.arange(8, 40, 1.0)]
    d = np.array([np.abs(a - b).mean() for a, b in zip(pics, pics[1:])]); near = np.array([np.median(np.r_[d[max(0, i - 3):i], d[i + 1:i + 4]]) for i in range(len(d))]); print("change per degree", np.round(d, 1)); assert (d / near).max() < 1.45


def test_towels_have_a_pile(lab):
    """The towelling is built up in layers: it must change the towel and its edge, and nothing else in the picture."""
    v = dict(c=[23, 3, 38], yaw=50, pitch=-14); a, b = shot(lab, view=v, on=dict(fuzz=True)).astype(int), shot(lab, view=v, on=dict(fuzz=False)).astype(int); lab.evaluate("() => { __lab.on.fuzz = true; }"); d = np.abs(a - b).max(-1) > 6
    p = [lab.evaluate("() => __lab.project([35.5, -1.5, 25.4], 896, 504)"), (780, 380)]; at = lambda q, r=22: d[int(q[1]) - r:int(q[1]) + r, int(q[0]) - r:int(q[0]) + r].mean(); print("changed: towel %.2f, wall %.3f, whole picture %.3f" % (at(p[0]), at(p[1]), d.mean())); assert at(p[0]) > .1 and at(p[1]) < .02   # the cloth under the pile has its own grain now, so fewer pixels change


def test_the_camera_stands_where_the_recorded_one_did(lab):
    """Away from the window: a good metre behind her head, her head left of the middle and above it, as measured in the recorded walk (her head 19 to 26 % of the picture high, which is 11.5 to 15 units; 27 to 33 % across, 37 to 41 % down)."""
    d, (x, y, _), tall = lab.evaluate("() => { const L = __lab; L.her.reset(); L.go(0, -.7, 3); L.her.x = 23; L.her.z = 36; L.her.h = 0; L.want.az = L.view.az = 0; L.want.el = L.view.el = 4.5; L.go(0, 0, 3); const h = [L.her.x, 1.3, L.her.z], c = L.view.c; const v = (q) => L.project([h[0], q, h[2]], 896, 504)[1]; return [Math.hypot(c[0] - h[0], c[1] - h[1], c[2] - h[2]), L.project(h, 896, 504), (v(-.5) - v(2.15)) / 504]; }")
    print("distance %.1f units, her head %.0f %% of the height, at %.0f %% across, %.0f %% down" % (d, tall * 100, x / 8.96, y / 5.04)); assert 11.5 < d < 15 and .19 < tall < .26 and .26 < x / 896 < .35 and .34 < y / 504 < .43


def test_only_two_controls_and_a_way_back(server, browser):
    """While playing the screen holds MOVE, LOOK, a small arrow back and the settings. Tilting the stick walks her slowly, all the way at a walk; a tap and she runs, two and she sprints."""
    ctx = browser.new_context(viewport={"width": 640, "height": 300}, is_mobile=True, has_touch=True, device_scale_factor=.6); page = ctx.new_page(); page.goto(f"{server}/lab/window3d.html?hair=0"); page.wait_for_function("() => window.__lab", timeout=90000); time.sleep(1)
    seen = page.evaluate("() => [...document.querySelectorAll('#hud *')].filter((e) => e.offsetParent !== null || getComputedStyle(e).position === 'fixed').filter((e) => e.getClientRects().length && (e.id || e.tagName === 'BUTTON')).map((e) => e.id)"); assert sorted(seen) == ["back", "gear", "look", "move"], seen
    x, y = page.evaluate("() => { const b = document.querySelector('#move').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }"); put = "() => { const h = __lab.her; h.x = 23.3; h.z = 28; h.away = true; __lab.want.az = __lab.view.az = 180; for (const k of ['cell', 'detail', 'yard']) __lab.on[k] = false; }"; top = {}      # the speeds are counted against the clock, so only she is drawn: without a graphics chip the room takes too long
    for name, taps, push in (("tilt", 0, 22), ("walk", 0, 52), ("run", 1, 52), ("sprint", 2, 52)):
        page.evaluate(put); time.sleep(.5)
        # the taps are timed inside the page: this machine needs half a second to pass on one touch, no thumb does; and there is time enough to reach the speed on a machine that draws only a few pictures a second. A run that is held for 1.3 s of the game's own time becomes a sprint, so it is measured before that
        top[name] = round(page.evaluate("""async ([taps, x, y, push]) => { const el = document.querySelector('#move'), hit = (n, q) => el.dispatchEvent(new PointerEvent(n, { pointerId: 77, clientX: x, clientY: q, bubbles: true })), wait = (ms) => { const s = performance.now(); while (performance.now() - s < ms); };
            for (let i = 0; i < taps; i++) { hit('pointerdown', y); wait(90); hit('pointerup', y); wait(130); } hit('pointerdown', y); hit('pointermove', y - push); let peak = 0; const s = performance.now(); while (performance.now() - s < 3200 && !(taps === 1 && __lab.click.since > 1.2)) { await new Promise(requestAnimationFrame); peak = Math.max(peak, __lab.her.v / 11); } hit('pointerup', y - push); return peak; }""", [taps, x, y, push]), 2); time.sleep(.7)
    print("top speeds, metres a second", top); assert .7 < top["tilt"] < 1.15 and 1.4 < top["walk"] < 1.9 and 2.6 < top["run"] < 3.6 and top["sprint"] > 3.8; ctx.close()


def test_sticks_and_stillness(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 414}, is_mobile=True, has_touch=True, device_scale_factor=1); page = ctx.new_page(); page.goto(f"{server}/lab/window3d.html?tools&hair=0"); page.wait_for_function("() => window.__lab", timeout=90000); time.sleep(1.5)
    q = lambda: page.evaluate("() => { const v = __lab.view; return [v.az, v.el, v.yaw, ...v.c]; }"); pic = lambda: cv2.imdecode(np.frombuffer(page.screenshot(), np.uint8), 1).astype(int)
    assert abs(q()[0] - 23.6) < .5, 'starts behind her, as the recording does'; a, p0 = q(), pic(); time.sleep(1.2); b, p1 = q(), pic(); assert abs(a[0] - b[0]) < .01 and abs(a[3] - b[3]) < .01; assert (np.abs(p0 - p1)[60:300, 260:600].max(-1) > 4).mean() > .01, "the scene must live while nobody touches it"
    t = Touch(page); r = page.evaluate("() => { const b = document.querySelector('#look').getBoundingClientRect(), m = document.querySelector('#move').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, m.x + m.width / 2, m.y + m.height / 2]; }")
    t.down(1, r[0], r[1]); t.move(1, r[0] + 40, r[1]); time.sleep(1.2); t.up(1); time.sleep(.6); c = q(); assert c[0] < b[0] - 8, "LOOK right turns the view to the right"
    page.click("#mode"); d = q(); t.down(2, r[2], r[3]); t.move(2, r[2], r[3] + 40); time.sleep(3); t.up(2); e = q(); assert np.hypot(e[3] - d[3], e[5] - d[5]) > 1.5, "MOVE walks in the free camera"; time.sleep(.4); f = q(); assert abs(f[3] - e[3]) < .3 and abs(f[5] - e[5]) < .3, "letting go stops"
    page.click("#reset"); time.sleep(.3); at = lambda: page.evaluate("() => [__lab.her.x, __lab.her.z, String(__lab.her.state)]"); g = at(); t.down(3, r[2], r[3]); t.move(3, r[2], r[3] + 24); t.down(4, r[0], r[1]); t.move(4, r[0] + 30, r[1]); az = q()[0]
    page.wait_for_function("([z, az]) => __lab.her.z > z + 4 && __lab.her.state === 'walk' && __lab.view.az < az - 8", arg=[g[1], az], timeout=30000)      # MOVE walks her while LOOK works with the other thumb, however slowly this machine draws
    t.up(3); t.up(4); page.wait_for_function("() => __lab.her.state === 'idle'", timeout=30000)
    page.click("#moves"); page.click("#movelist button:has-text('Dance 2')"); page.wait_for_function("() => __lab.her.move === 12", timeout=20000); assert page.get_attribute("#movelist button:has-text('Dance 2')", "aria-pressed") == "true"
    words = page.evaluate("() => document.body.innerText.toLowerCase()"); assert not any(w in words for w in ("video", "footage", "clip")); ctx.close()


def test_her_hair_sits_on_her_and_swings_with_her(lab):
    """The ponytail hangs from her own head: tied at the nape, clear of neck, collar and back while she stands, walks and runs, and it moves on after she stops."""
    H = json.load(open(os.path.join(HER, "her.json"))); f = H["fit"]; J = json.load(open(os.path.join(HER, "../../hair/hair.json"))); g = J["grid"]; n = f["n"]; D = np.fromfile(os.path.join(HER, "her_fit.bin"), "<i2").reshape(n) * f["k"]
    lo, hi = np.array(g["lo"]), np.array(g["hi"]); m = np.array(n) - 1
    def near(p):                                                                  # how far from her body, read between the eight nearest points of the grid
        q = np.clip((p - lo) / (hi - lo) * m, 0, m); i = np.minimum(q.astype(int), m - 1); w = q - i; return sum(D[tuple((i + c).T)] * np.prod(np.where(np.array(c), w, 1 - w), 1) for c in np.ndindex(2, 2, 2))
    look = """([push, gear, steps]) => { const L = __lab, h = L.G.her.tail.hair; L.film(0, push, steps, gear); return [Array.from(h.guides), h.H.r, h.H.o, h.B.r, h.B.o]; }"""
    lab.evaluate("() => { const L = __lab; for (const k of ['cell', 'detail', 'yard', 'fuzz']) L.on[k] = false; L.her.x = 20; L.her.z = 34; L.film(0, 0, 3, 0); }"); swing = []
    for name, push, gear, steps in (("stands", 0, 0, 10), ("walks", .9, 0, 20), ("runs", 1, 1, 14), ("stops", 0, 0, 3), ("stands again", 0, 0, 40)):
        p, hr, ho, br, bo = (np.array(v, float) for v in lab.evaluate(look, [push, gear, steps])); p = p.reshape(J["guides"], J["joints"], 3)[1:]; assert np.isfinite(p).all(); head, body = (p - ho) @ hr.reshape(3, 3), (p - bo) @ br.reshape(3, 3)
        tie = np.linalg.norm(head[:, 0] - J["tie"], axis=1).max(); long = np.linalg.norm(np.diff(p, axis=1), axis=2).sum(1).max(); low = body[body[..., 1] < -.1]; deep = near(low).min() * f["size"] * 100; tip = head[:, -1].mean(0); swing.append(tip)
        print("%-12s knot within %.1f cm, longest lock %.0f cm, nearest to her back %.1f cm" % (name, tie * f["size"] * 100, long * f["size"] * 100, deep)); assert tie * f["size"] < .035; assert long * f["size"] < .40; assert deep > -1.0
    assert max(np.linalg.norm(s - swing[0]) for s in swing) * f["size"] > .02, "the tail swings"


def test_her_hair_starts_over_without_an_end(lab):
    """Put anywhere in the cell, far corners too, the hair hangs still again at once; a bad number never makes it start over for ever."""
    for x, z in ((-12, 6), (64, 60), (20, 40)):
        assert lab.evaluate("([x, z]) => { const L = __lab, h = L.G.her.tail.hair; L.her.x = x; L.her.z = z; L.still({ c: [x, 0, z + 6], yaw: 0, pitch: 0, free: true, time: 0 }, 320, 180); return h.guides.every(Number.isFinite); }", [x, z])
    assert lab.evaluate("() => { const h = __lab.G.her.tail.hair; h.guides[60] = NaN; h.move(1 / 30); h.settle(); return h.guides.every(Number.isFinite); }")


def test_quality_levels(server, browser):
    """The settings offer Auto and four levels. Each really changes what is drawn, the choice is kept for the next visit, and Auto steps down on a slow device but never up and down for ever."""
    ctx = browser.new_context(viewport={"width": 640, "height": 300}, is_mobile=True, has_touch=True, device_scale_factor=1); page = ctx.new_page(); page.goto(f"{server}/lab/window3d.html?shot&q=auto"); page.wait_for_selector("body[data-ready]", timeout=150000)
    assert page.evaluate("() => [__lab.quality.choice, __lab.quality.level]") == ["auto", "medium"]         # a phone starts in the middle
    page.evaluate("() => document.querySelector('#gear').click()"); names = page.evaluate("() => [...document.querySelectorAll('#settings [role=radio] b')].map((b) => b.textContent)"); assert names == ["Auto", "Low", "Medium", "High", "Ultra"]; got = {}
    for n in ("low", "medium", "high", "ultra"):
        got[n] = page.evaluate("""(n) => { document.querySelector(`[data-q=${n}]`).click(); const L = __lab, h = L.G.her.tail.hair; L.quality.now; h.S.auto = true; h.now.drawn = 0; L.follow(23.6, -6.5); L.still({ time: 0 }, 320, 150); const e = document.querySelector('#view').getContext('webgl2').getError();
            return { shade: L.G.her.shade.size, hair: h.now.drawn, dots: L.quality.now.dots, error: e, kept: localStorage.getItem('cell-quality'), checked: document.querySelector('[aria-checked=true]').dataset.q }; }""", n)
    print(got); assert all(g["error"] == 0 and g["kept"] == n and g["checked"] == n for n, g in got.items()); order = [got[n] for n in ("low", "medium", "high", "ultra")]
    for k in ("shade", "hair", "dots"): assert all(a[k] <= b[k] for a, b in zip(order, order[1:])) and order[0][k] < order[-1][k], k
    # Auto on three devices. fps(level, size): what that device would show
    run = """(fps) => { const q = __lab.quality, f = new Function('level', 'size', 'return ' + fps), seen = []; q.choose('auto'); for (let i = 0; i < 300; i++) { q.pace(f(q.level, q.scale)); seen.push(q.level + (q.scale < 1 ? ' smaller' : '')); } return [seen.filter((l, i) => i && l !== seen[i - 1]), seen.at(-1), Math.min(...seen.map((l) => l.includes('smaller') ? .85 : 1))]; }"""
    capped = page.evaluate(run, "30"); print("shows 30 whatever is drawn:", capped); assert capped[0] == [], "a phone that saves its battery keeps its sharp picture"
    busy = page.evaluate(run, "20"); print("busy with something else:", busy); assert busy[1] == "medium" and busy[2] >= .85 and len(busy[0]) < 20, "what does not help is taken back"
    slow = page.evaluate(run, "({ low: 40, medium: 18, high: 9 })[level] / size"); print("slow:", slow); assert slow[1].startswith("low") and len(slow[0]) < 6
    nearly = page.evaluate(run, "({ low: 60, medium: 60, high: 38 })[level]"); print("smooth on Medium only:", nearly); assert nearly[1] == "medium" and nearly[0] == ["high", "medium"]
    quick = page.evaluate(run, "60"); print("quick:", quick); assert quick[1] == "high" and len(quick[0]) == 1; ctx.close()


def test_the_last_step_names_its_copy():
    """An iPhone's chip picks any of the smaller copies of the picture when it is read inside an `if` without saying which: that drew a dashed line in the picture's average colour round everything."""
    s = open(os.path.join(HER, "..", "window3d.js")).read(); step = s[s.index("  post: ["):s.index("// ------------------------------------------------------------------ loading")]
    assert not re.search(r"\btexture\(", step) and "textureLod(" in step and "texelFetch(" in step
    for name in ("people.js", "place.js"):                                     # the others, the corridor and the curtain: never without saying which
        assert not re.search(r"\btexture\(", open(os.path.join(HER, "..", name)).read()), name
    for name in ("suit.js", "skin.js"):                                       # the word on her back and the pores: only near, so inside an `if` as well
        t = open(os.path.join(HER, "..", name)).read(); assert not re.search(r"\btexture\((uWords|uPores)", t), name


def test_a_small_picture_is_enlarged_cleanly(lab):
    """Drawn at two thirds of the size and enlarged, the picture stays close to the one drawn in full, with no line of a strange colour in it."""
    grab = "([w, h]) => { const L = __lab; L.on.figure = false; L.still({ c: [-2.5, 2.2, 38.6], yaw: 80, pitch: -9, free: true, time: 0 }, w, h); L.still({ time: 0 }, w, h); return document.querySelector('#view').toDataURL('image/png'); }"
    full, small = (cv2.imdecode(np.frombuffer(base64.b64decode(lab.evaluate(grab, s).split(",")[1]), np.uint8), 1).astype(np.float32) for s in ([896, 504], [600, 338])); d = np.abs(full - small).max(-1); sharp = [cv2.Laplacian(i.mean(-1), cv2.CV_32F).std() for i in (full, small)]
    odd = np.abs(small[1:-1] - small[:-2]).min(-1) + np.abs(small[1:-1] - small[2:]).min(-1); print("mean difference %.1f, strange dots %.3f %%, sharpness %.1f of %.1f" % (d.mean(), (odd > 90).mean() * 100, sharp[1], sharp[0])); assert d.mean() < 8 and (odd > 90).mean() < .002 and sharp[1] > .45 * sharp[0]


def test_looking_behind(lab):
    """A tap and a hold on LOOK (or the right stick pressed in) shows what is behind her for as long as it is held; she keeps walking her own way."""
    a, b, c = lab.evaluate("() => { const L = __lab, at = () => [Math.atan2(L.view.c[0] - L.her.x, L.view.c[2] - L.her.z), L.her.h]; L.her.reset(); L.her.x = 23.3; L.her.z = 30; L.her.away = true; L.want.az = L.view.az = 180; L.go(0, 1, 2); const a = at(); L.look(true); L.go(0, 1, .8); const b = at(); L.look(false); L.go(0, 1, 1); return [a, b, at()]; }")
    turn = lambda p, q: abs(np.degrees(np.arctan2(np.sin(p - q), np.cos(p - q)))); print("camera went round by %.0f and back to %.0f degrees, she by %.0f" % (turn(a[0], b[0]), turn(a[0], c[0]), turn(a[1], b[1]))); assert turn(a[0], b[0]) > 150 and turn(a[0], c[0]) < 20 and turn(a[1], b[1]) < 12


def test_hair_is_loose(lab):
    """Not slicked back: hairs beside each other run different ways, some stand well off her head, a few locks hang over the forehead, and none goes into it."""
    got = lab.evaluate("""() => { const T = __lab.G.her.tail, J = T.hair.J, raw = T.data(), N = J.hairs, NP = J.points, O = J.off, A = new Uint16Array(raw, O[0], N * NP * 4), I = new DataView(raw, O[2], N * 24), D = new Int16Array(raw, O[4]), g = J.grid, at = (s, i) => [0, 1, 2].map((c) => J.lo[c] + A[(s * NP + i) * 4 + c] / 65535 * (J.hi[c] - J.lo[c]));
        const far = (p) => { const k = p.map((v, i) => Math.round((v - g.lo[i]) / (g.hi[i] - g.lo[i]) * (g.n[i] - 1))); return D[(k[0] * g.n[1] + k[1]) * g.n[2] + k[2]] * g.k; }, mid = NP >> 1, H = []; let front = 0, inside = 0, all = 0, stand = 0;
        for (let s = 0; s < N; s++) { if (I.getUint16(s * 24, true)) continue; const kind = I.getUint8(s * 24 + 23), p = at(s, mid), q = at(s, mid + 1); if (p[1] < 1.61 && p[1] > 1.59 && Math.abs(p[2] + .4) < .05) continue;      // left out of the picture
          const d = far(p); all++; if (d < -.02) inside++; if (kind === 0) { const t = q.map((v, c) => v - p[c]), l = Math.hypot(...t); H.push([p, t.map((v) => v / l), d]); } else { stand++; const e = at(s, NP - 1); if (kind === 2 && e[2] < -1.05 && e[1] > 1.3) front++; } }
        let sum = 0, n = 0; for (let i = 0; i < H.length; i += 11) { const [p, t] = H[i], near = H.map((h, j) => [j === i ? 9 : Math.hypot(h[0][0] - p[0], h[0][1] - p[1], h[0][2] - p[2]), h[1]]).sort((a, b) => a[0] - b[0]).slice(0, 5); for (const [, u] of near) { sum += Math.acos(Math.min(1, Math.abs(t[0] * u[0] + t[1] * u[1] + t[2] * u[2]))) * 57.3; n++; } }
        const off = H.map((h) => h[2]).sort((a, b) => a - b); return { combed: H.length, crossing: sum / n, off: off[off.length >> 1], spread: off[off.length * .95 | 0] - off[off.length * .05 | 0], front, broken: stand, inside: inside / all }; }"""); print(got)
    assert got["crossing"] > 8 and got["spread"] > .12 and got["front"] > 40 and got["broken"] > 350 and got["inside"] < .01


# walking her about as a thumb would: the stick is pushed to where the camera makes it lead there; what is said and heard on the way is kept
PLAY = """() => { const L = __lab, o = L.life, w = window; w.said = []; w.heard = {}; let last = ''; const play = L.sound.play; L.sound.play = (n, q) => { heard[n] = (heard[n] || 0) + 1; play(n, q); };
  w.tick = (x, y, s) => { for (let i = 0; i < Math.round(s * 30); i++) { L.go(x, y, 1 / 30); const l = o.line; if (l && l !== last) { last = l; said.push(l); } } };
  w.to = (X, Z, most = 16) => { let n = 0; while (Math.hypot(X - L.her.x, Z - L.her.z) > 2 && n++ < most * 30) { const a = Math.atan2(X - L.her.x, -(Z - L.her.z)) - L.view.yaw * Math.PI / 180; tick(Math.sin(a), Math.cos(a), 1 / 30); } return Math.hypot(X - L.her.x, Z - L.her.z) <= 2; };
  w.until = (f, most = 45) => { let n = 0; while (!f() && n++ < most * 30) tick(0, 0, 1 / 30); return !!f(); }; }"""


def test_scene_plays_through(lab):
    """From the window to the gate with nothing but the stick and the one button: she helps Yolanda, the officer comes, unlocks and opens the door, walks ahead of her, and the gate opens. Then it can be played again."""
    lab.evaluate(PLAY); go = lab.evaluate
    assert go("() => { tick(0, 0, 1); return to(0, 14) && to(0, 33) && to(23, 30) && to(46, 29); }"), "the way to the table is free"
    assert go("() => { if (__lab.life.target !== 'Talk to Yolanda') to(47, 31, 3); document.querySelector('#act').click(); return until(() => document.querySelectorAll('#pick button').length === 3); }"), "Yolanda asks"
    assert go("() => { document.querySelectorAll('#pick button')[1].click(); return until(() => document.querySelectorAll('#pick button').length === 3); }"), "a wrong word may be tried again"
    assert go("() => { document.querySelectorAll('#pick button')[0].click(); return until(() => __lab.life.talk.solved); }"); assert not go("() => __lab.room(21, 66)"), "shut until it is opened"
    assert go("() => { until(() => __lab.life.stage === 'coming'); to(48, 32); to(27, 31); to(21, 44); return until(() => __lab.G.place.open); }"), "the officer opens the door"
    assert go("() => { tick(0, 0, 3); return to(21.5, 58) && to(21.5, 70) && to(32, 73); }"), "out through the door"; assert not go("() => __lab.room(126, 74)"), "the gate is shut"
    ahead = go("() => { const g = __lab.G.people.list.guard.fig, o = []; for (let x = 40; x <= 100; x += 10) { to(x, 73); o.push(g.x - __lab.her.x); } return o; }"); print("the officer walks ahead by (0.09 m)", [round(v, 1) for v in ahead]); assert min(ahead) > 1.5 and max(ahead) < 16
    assert go("() => { to(110, 73); return until(() => __lab.life.stage === 'through'); }") and go("() => { to(121, 75); return to(134, 75) || __lab.her.x > 130; }"); go("() => tick(0, 0, .5)"); lab.wait_for_function("() => document.querySelector('#end').classList.contains('on')", timeout=60000)      # it fades in with the page's next picture
    said, heard = go("() => [said, heard]"); print(len(said), "lines;", heard); assert len(said) >= 14 and all(heard.get(k) for k in ("step", "keys", "lock", "creak", "buzz", "roll", "slam")) and heard["step"] > 60
    assert go("() => { document.querySelector('[data-again]').click(); tick(0, 0, 1); const L = __lab; return [L.life.stage, L.her.away, L.G.place.door, L.G.place.gate, L.G.people.list.guard.here, document.querySelector('#end').hidden]; }") == ["morning", False, 0, 0, False, True]


def test_scene_things_can_be_used(lab):
    """The curtain draws and pulls back, and the camera does not stay behind it; the tap runs; whoever is spoken to is seen beside her; knocking twice brings the officer."""
    lab.evaluate(PLAY); go = lab.evaluate; spot = "(x, z, h) => { const H = __lab.her; H.away = true; H.x = x; H.z = z; H.h = h; H.v = 0; tick(0, 0, .2); }"
    assert go(f"() => {{ ({spot})(-7, 38, 3.1); return __lab.life.target; }}") == "Draw the curtain"; assert go("() => { document.querySelector('#act').click(); tick(0, 0, 1.6); return [__lab.G.place.width > 18, __lab.life.target]; }") == [True, "Open the curtain"]
    gap = go("() => { let worst = 9; for (const az of [0, 40, -40]) { __lab.want.az = az; tick(0, 0, 1.2); const c = __lab.view.c; if (c[0] < 2 && c[1] < 6) worst = Math.min(worst, 42.85 - c[2]); } return worst; }"); print("camera in front of the curtain by at least", round(gap, 2)); assert gap > 0
    assert go("() => { __lab.life.use(); tick(0, 0, 1.6); return __lab.G.place.width < 5; }")
    assert go(f"() => {{ ({spot})(-3.5, 56, -1.6); const n = __lab.life.target; __lab.life.use(); tick(0, 0, .6); return [n, __lab.G.place.water > .9]; }}") == ["Run the tap", True]
    for who, x, z in (("zoey", 23.5, 21), ("yolanda", 44.5, 30.5)):
        px = go(f"() => {{ const P = __lab.G.people.list.{who}; ({spot})({x}, {z}, Math.atan2(P.fig.x - {x}, -(P.fig.z - {z}))); __lab.life.use(); tick(0, 0, 3); __lab.still({{}}); const a = __lab.project(P.head, 896, 504), b = __lab.project([__lab.her.x, 1.2, __lab.her.z], 896, 504); return [a[0], a[1], b[0], __lab.life.partner && __lab.life.partner.id]; }}"); print(who, [round(v) if isinstance(v, (int, float)) else v for v in px]); assert px[3] == who and 0 < px[0] < 896 and 0 < px[1] < 504 and abs(px[0] - px[2]) > 40, "both are in the picture, side by side"
        go("() => { while (document.querySelector('#pick button')) document.querySelector('#pick button').click(); until(() => !__lab.life.partner, 30); }")
    assert go(f"() => {{ __lab.life.reset(true); ({spot})(21, 58, 3.1); const a = __lab.life.target; __lab.life.use(); until(() => !__lab.life.line, 8); __lab.life.use(); return [a, until(() => __lab.life.stage === 'open', 40)]; }}") == ["Knock on the door", True]


def test_scene_everyone_is_there(lab):
    """Five cellmates and the officer: each one is really drawn, stands or sits on something, looks round when she comes near, and she cannot walk through them."""
    lab.evaluate(PLAY); go = lab.evaluate
    go("() => { const L = __lab; L.G.place.doorTo = 1; for (let i = 0; i < 90; i++) L.G.place.step(1 / 30, [0, 0], 0); const g = L.G.people.list.guard; g.here = true; g.fig.x = 21.2; g.fig.z = 69; g.fig.h = 0; L.her.away = true; L.her.x = 60; L.her.z = 58; }")
    for who in ("yolanda", "zoey", "dee", "rosa", "kim", "guard"):
        grab = """([who, here]) => { const L = __lab, p = L.G.people.list[who], q = p.head || [p.fig.x, 0, p.fig.z]; p.here = true; const from = { rosa: [27, 9, 30], kim: [60, 9, 32], zoey: [22, 0, 29], guard: [21, 1, 57] }[who] || [p.fig.x - 8, 2, p.fig.z + 8], see = (t) => { const d = [t[0] - from[0], t[1] - from[1], t[2] - from[2]]; L.still({ c: from, yaw: Math.atan2(d[0], -d[2]) * 180 / Math.PI, pitch: Math.asin(d[1] / Math.hypot(...d)) * 180 / Math.PI, free: true, time: 3 }); }; see(q); see(p.head); const px = L.project(p.head, 896, 504); p.here = here; L.still({ time: 3 }); p.here = true; return [document.querySelector('#view').toDataURL('image/png'), px]; }"""
        (a, px), (b, _) = go(grab, [who, True]), go(grab, [who, False]); a, b = (cv2.imdecode(np.frombuffer(base64.b64decode(i.split(",")[1]), np.uint8), 1).astype(int) for i in (a, b)); e = np.abs(a - b).max(-1); d = e > 14; x, y = int(px[0]), int(px[1]); near = (e[max(0, y - 12):y + 12, max(0, x - 12):x + 12] > 4).mean(); print(who, "covers %.1f %% of the picture, %.0f %% round the head" % (d.mean() * 100, near * 100)); assert d.mean() > .01 and near > .6
    print(go("() => { const P = __lab.G.people.list; return Object.values(P).filter((p) => p.pose === 'sit').map((p) => p.soles.map((v) => Math.round(v * 10) / 10)); }")); near = go("() => { const L = __lab, P = L.G.people.list.yolanda.fig; L.setFree(false); L.her.x = 46; L.her.z = 28; L.her.v = 0; let least = 99; for (let i = 0; i < 90; i++) { const a = Math.atan2(P.x - L.her.x, -(P.z - L.her.z)) - L.view.yaw * Math.PI / 180; tick(Math.sin(a), Math.cos(a), 1 / 30); least = Math.min(least, Math.hypot(P.x - L.her.x, P.z - L.her.z)); } return least; }"); print("closest to Yolanda (0.09 m)", round(near, 2)); assert near > 2


def test_every_sound_is_heard_over_the_room(server, browser):
    """Each sound worked out by the page's own code into memory and measured. A step stands well over the quiet room, darker than it is bright, as in the recordings; nothing overdrives."""
    ctx = browser.new_context(); page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e))); page.goto(f"{server}/lab/window3d.css"); rate = 44100
    run = """async ([name, at, boots]) => { const len = 4, sr = 44100; let O; window.AudioContext = function () { O = new OfflineAudioContext(2, sr * len, sr); Object.defineProperty(O, 'state', { get: () => 'running' }); O.resume = () => Promise.resolve(); return O; };
      const m = (await import('/lab/sound.js?' + Math.random())).makeSound('/none.m4a'), out = at && at[2] > 65; m.set(true); m.start(); m.door = out; m.step(0, { ear: out ? [at[0], 1, 74] : [20, 1, 40], ahead: [0, 0, -1], water: 0, curtain: 0, v: 0, tired: 0, phase: 0 }); if (name) m.play(name, { at, hard: .35, boots }); const b = await O.startRendering(), a = new Float32Array(b.length); for (const c of [0, 1]) b.getChannelData(c).forEach((v, i) => { a[i] += v / 2; }); let s = ''; const u = new Uint8Array(a.buffer); for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); }"""
    def get(name, at=(24, -4, 50), boots=False): a = np.frombuffer(base64.b64decode(page.evaluate(run, [name, list(at), boots])), np.float32); n = 176; e = np.sqrt(np.convolve(a * a, np.ones(n) / n, "same"))[::88]; return a, 20 * np.log10(e + 1e-7)
    quiet = np.percentile(get(None)[1], 90); top = {}
    for name in ("keys", "lock", "creak", "slam", "knock", "rattle", "buzz", "roll", "page", "pencil", "bed", "flush", "snore"): a, d = get(name); top[name] = round(float(d.max() - quiet)); assert np.abs(a).max() < .9, name
    a, d = get("step", (20, -16, 36)); step = d.max() - quiet; f = np.abs(np.fft.rfft(a[:2205])) ** 2; hz = np.fft.rfftfreq(2205, 1 / rate); low = f[(hz > 40) & (hz < 1500)].sum() / f.sum(); print("over the quiet room, dB:", top, "a step %.0f, %.0f %% of it under 1500 Hz" % (step, low * 100)); assert min(top.values()) >= 4 and min(top[k] for k in ("lock", "slam", "knock", "buzz", "rattle", "flush")) > 15 and 12 < step < 30 and low > .6
    assert not errs, errs; ctx.close()


def test_scene_as_a_film(lab):
    """Every shot of the film: people where they belong, the camera outside walls and people, whoever speaks in the picture, and the film lens draws (sharp where it looks, soft elsewhere). A tap ends it and gives the game back."""
    go = lab.evaluate; shots = go("() => __lab.cinema.list.map((s) => [s.id, s.len, (s.say || []).map((l) => l[1])])"); print(len(shots), "shots,", round(sum(s[1] for s in shots)), "s"); assert len(shots) >= 20 and 90 < sum(s[1] for s in shots) < 150
    wrong = []
    for name, length, who in shots:
        r = go("""(n) => { const L = __lab, c = L.cinema, P = L.G.people.list, out = { near: 99, jump: 0, seen: {}, focus: [] }; c.ready(c.list.findIndex((s) => s.id === n)); let last = [...L.view.c];
          while (c.time < c.shot.len - 1e-6) { L.time += 1 / 30; c.step(1 / 30); const v = L.view; out.jump = Math.max(out.jump, Math.hypot(...v.c.map((q, i) => q - last[i]))); last = [...v.c]; for (const p of [{ fig: L.her }, ...Object.values(P)]) if (p.here !== false && p.pose !== 'lie' && v.c[1] < 3) out.near = Math.min(out.near, Math.hypot(v.c[0] - p.fig.x, v.c[2] - p.fig.z));
            const l = c.line; if (l) { const who = l[0] === 'Lucia' ? [L.her.x, 1.2, L.her.z] : ((p) => p.pose === 'stand' ? [p.fig.x, 1, p.fig.z] : [p.fig.x, -3, p.fig.z])(Object.values(P).find((p) => p.name === l[0])); if (who) { const q = L.project(who, 1920, 1080); if (q[2] > 0 && q[0] > 0 && q[0] < 1920 && q[1] > 0 && q[1] < 1080) out.seen[l[0]] = 1; } } out.focus.push(v.film.focus); if (!v.c.every(isFinite) || !isFinite(v.yaw)) out.bad = 1; } return out; }""", name)
        if r.get("bad") or r["near"] < 1.6 or r["jump"] > 1.6 or min(r["focus"]) <= 1 or (who and name != "through" and not r["seen"]): wrong.append((name, round(r["near"], 2), round(r["jump"], 2), r["seen"]))
    assert not wrong, wrong
    grab = "() => document.querySelector('#view').toDataURL('image/png')"; pic = lambda: cv2.imdecode(np.frombuffer(base64.b64decode(go(grab).split(",")[1]), np.uint8), 0)
    go("() => { const L = __lab, c = L.cinema; c.ready(c.list.findIndex((s) => s.id === 'mars')); for (let i = 0; i < 40; i++) c.step(1 / 30); L.view.film.cut = true; L.shoot(); }"); a = go("() => { __lab.shoot(); const q = __lab.project([__lab.her.x, 1.2, __lab.her.z], innerWidth, innerHeight); return [document.querySelector('#view').toDataURL('image/png'), q]; }"); px = a[1]; a = cv2.imdecode(np.frombuffer(base64.b64decode(a[0].split(",")[1]), np.uint8), 0)
    b = go("() => { const f = __lab.view.film; __lab.view.film = null; __lab.shoot(); __lab.view.film = f; return document.querySelector('#view').toDataURL('image/png'); }"); b = cv2.imdecode(np.frombuffer(base64.b64decode(b.split(",")[1]), np.uint8), 0)
    x, y = int(px[0]), int(px[1]); fine = lambda im, X, Y, r: np.percentile(np.abs(cv2.Laplacian(cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.2), cv2.CV_32F))[max(0, Y - r):Y + r, max(0, X - r):X + r], 97); face, wall = fine(a, x, y, 40) / fine(b, x, y, 40), fine(a, 110, 210, 110) / fine(b, 110, 210, 110); print("detail left: her face %.2f, the room behind %.2f" % (face, wall)); assert face > .55 and wall < face * .8
    assert go("() => { __lab.watch(true); return [document.body.classList.contains('film'), getComputedStyle(document.querySelector('#move')).display, __lab.cinema.on]; }") == [True, "none", True]
    assert go("() => { document.querySelector('#view').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); return [document.body.classList.contains('film'), __lab.cinema.on, __lab.view.film, __lab.view.free, __lab.view.lens, __lab.life.stage, __lab.her.away]; }") == [False, False, None, False, 1, "morning", False]


def test_everyone_in_the_scene_answers(lab):
    """Whoever the button offers to talk to says something, and it stays long enough to be read: also those who lie on a top bunk and are spoken to from its foot."""
    for name, x, z, h in (("Rosa", 31, 30.4, .6), ("Kim", 51, 24, 0), ("Zoey", 23.2, 23, .7), ("Yolanda", 47.4, 32.4, 3.2)):
        said = lab.evaluate("""([name, x, z, h]) => { const L = __lab, act = document.querySelector('#act'), say = document.querySelector('#say'); L.life.reset(false); L.her.away = true; Object.assign(L.her, { x, z, h }); for (let i = 0; i < 6; i++) L.tick(1 / 30);
            if (act.textContent.trim() !== 'Talk to ' + name) return ['no button', act.textContent]; L.life.use(); for (let i = 0; i < 40; i++) L.tick(1 / 30); return [say.hidden ? '' : say.textContent]; }""", [name, x, z, h])
        assert said[0].startswith(name), (name, said)
