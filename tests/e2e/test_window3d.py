"""The 3D window scene (web/lab/window3d.html), inspected from outside: is it a real space?
Objects must move against each other exactly as their distance says, no hole may open anywhere a player can stand, the picture must
stay close to what was recorded from the same spots, and the sticks must behave: no input, no camera movement, but a living scene."""
import base64, os, time
import cv2, numpy as np, pytest
from test_gameplay import server, browser  # noqa: F401
from test_touch import Touch
REF = os.path.join(os.path.dirname(__file__), "ref3d")
SETTLE = "async (j) => { const L = __lab; L.her.fixed = j.turn ?? 0; Object.assign(L.on, { detail: true, cell: true, figure: true, yard: true, sun: true, clay: false, probe: false }, j.on || {}); if (j.follow) L.follow(...j.follow); L.still({ ...(j.view || {}), time: j.time || 0 }); await new Promise(r => setTimeout(r, 450)); L.still({ time: j.time || 0 }); await new Promise(r => setTimeout(r, 150)); L.still({ time: j.time || 0 }); return document.querySelector('#view').toDataURL('image/png'); }"


def shot(page, **job):
    return cv2.imdecode(np.frombuffer(base64.b64decode(page.evaluate(SETTLE, job).split(",")[1]), np.uint8), 1)[..., :3]


@pytest.fixture()
def lab(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 504}); page = ctx.new_page(); errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"{server}/lab/window3d.html?shot"); page.wait_for_selector("body[data-ready]", timeout=90000); yield page; assert not errs, errs; ctx.close()


def test_things_move_by_their_distance(lab):
    """Camera moved sideways by 25 cm and more: pieces of the wall and of the bunk are found again where their measured place in the room predicts."""
    pts = {"photo": [7.0, 3.1, 1.44], "drawing": [7.55, -2.6, 1.44], "post": [4.93, 1.2, 2.0], "bottle": [20.2, -6.6, 3.8]}; on = dict(figure=False, yard=False, sun=False)
    A, B = dict(c=[-1.2, 1.0, 12.2], yaw=33, pitch=-9), dict(c=[-4.2, 1.0, 11.6], yaw=40, pitch=-9); a = shot(lab, view=A, on=on); pa = {k: lab.evaluate("p => __lab.project(p, 896, 504)", v) for k, v in pts.items()}; b = shot(lab, view=B, on=on); pb = {k: lab.evaluate("p => __lab.project(p, 896, 504)", v) for k, v in pts.items()}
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
    for _ in range(26):
        c = lab.evaluate("p => __lab.stand([-3, 2, 20], p)", [float(v) for v in (rng.uniform(-19, 26), rng.uniform(-4, 5), rng.uniform(4, 33))]); im = shot(lab, view=dict(c=c, yaw=float(rng.uniform(-180, 180)), pitch=float(rng.uniform(-35, 25))), on=dict(probe=True, sun=False)); hole = ((im[..., 0] > 190) & (im[..., 2] > 190) & (im[..., 1] < 60)).mean(); worst = max(worst, hole)
    print("largest hole", worst); assert worst < .0005


def test_close_to_the_recorded_picture(lab):
    import json
    for r in json.load(open(os.path.join(REF, "views.json"))):
        want = cv2.imread(os.path.join(REF, r["image"])).astype(np.float32); got = cv2.resize(shot(lab, view=r["view"]), (want.shape[1], want.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32); m = np.ones(want.shape[:2], bool); m[:8] = m[-8:] = False
        if r.get("box"): x0, y0, x1, y1 = r["box"]; m[y0:y1, x0:x1] = False
        d = np.abs(cv2.GaussianBlur(want, (0, 0), 1.5) - cv2.GaussianBlur(got, (0, 0), 1.5))[m].mean(); print(r["image"], "mean difference %.1f of 255" % d); assert d < 17


def test_she_sways_as_recorded_and_turns_her_head_alone(lab):
    v = np.array(lab.evaluate("() => Array.from({ length: 82 }, (_, i) => [...__lab.swayAt(i / 15)])")); assert np.abs(v[0] - v[81]).max() < .06, "the movement closes on itself"; assert .3 < np.ptp(v[:, 0]) < .6 and np.ptp(v[:, 6]) > np.ptp(v[:, 2]), "head sways about 4 cm, the ponytail swings further than the shoulders"
    a, b, c = (shot(lab, follow=[19, -7], turn=t).astype(int) for t in (0, 14, -14)); h, w = a.shape[:2]; p = lab.evaluate("() => [__lab.project([-1.8, 1.1, 4.7], 896, 504), __lab.project([-.9, -2.9, 4.9], 896, 504)]"); box = lambda q, r: (slice(int(q[1]) - r, int(q[1]) + r), slice(int(q[0]) - r, int(q[0]) + r))
    head = [np.abs(a - o)[box(p[0], 45)].mean() for o in (b, c)]; shirt = [np.abs(a - o)[box(p[1], 22)].mean() for o in (b, c)]; print("change in head", np.round(head, 1), "shirt", np.round(shirt, 1)); assert min(head) > 5 and max(shirt) < .3 * min(head)


def test_sticks_and_stillness(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 414}, is_mobile=True, has_touch=True, device_scale_factor=1); page = ctx.new_page(); page.goto(f"{server}/lab/window3d.html"); page.wait_for_function("() => window.__lab", timeout=90000); time.sleep(1.5)
    q = lambda: page.evaluate("() => { const v = __lab.view; return [v.az, v.el, v.yaw, ...v.c]; }"); pic = lambda: cv2.imdecode(np.frombuffer(page.screenshot(), np.uint8), 1).astype(int)
    assert abs(q()[0] - 19) < .5, 'starts behind her, as the recording does'; a, p0 = q(), pic(); time.sleep(1.2); b, p1 = q(), pic(); assert abs(a[0] - b[0]) < .01 and abs(a[3] - b[3]) < .01; assert (np.abs(p0 - p1)[60:300, 260:600].max(-1) > 4).mean() > .01, "the scene must live while nobody touches it"
    t = Touch(page); r = page.evaluate("() => { const b = document.querySelector('#look').getBoundingClientRect(), m = document.querySelector('#move').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, m.x + m.width / 2, m.y + m.height / 2]; }")
    t.down(1, r[0], r[1]); t.move(1, r[0] + 40, r[1]); time.sleep(1.2); t.up(1); time.sleep(.6); c = q(); assert c[0] < b[0] - 8, "LOOK right turns the view to the right"
    page.click("#mode"); d = q(); t.down(2, r[2], r[3]); t.move(2, r[2], r[3] + 40); time.sleep(1.2); t.up(2); e = q(); assert np.hypot(e[3] - d[3], e[5] - d[5]) > 1.5, "MOVE walks in the free camera"; time.sleep(.4); f = q(); assert abs(f[3] - e[3]) < .3 and abs(f[5] - e[5]) < .3, "letting go stops"
    words = page.evaluate("() => document.body.innerText.toLowerCase()"); assert not any(w in words for w in ("video", "footage", "clip")); ctx.close()
