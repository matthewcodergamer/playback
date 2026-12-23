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
    """Camera moved sideways by about 30 cm: things all over the cell are found again where their measured place in the room predicts."""
    pts = {"poster": [67.8, 1.8, 60.0], "cup": [34.25, -6.9, 47.42], "partition": [2.3, 2.6, 44.2], "stool": [30.2, -11.6, 51.63], "drain": [18.5, -16.35, 40.6], "beach": [51.2, .7, 64.2]}; on = dict(figure=False, yard=False)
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
    import json
    for r in json.load(open(os.path.join(REF, "views.json"))):                    # four places at the window, four along the walk through the cell; people are masked out
        want = cv2.imread(os.path.join(REF, r["image"])).astype(np.float32); m = cv2.imread(os.path.join(REF, r["mask"]), 0) > 0; got = cv2.resize(shot(lab, view=r["view"], on=dict(figure=r["her"])), (want.shape[1], want.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32)
        d = np.abs(cv2.GaussianBlur(want, (0, 0), 1.5) - cv2.GaussianBlur(got, (0, 0), 1.5))[m].mean(); print(r["image"], "mean difference %.1f of 255" % d); assert d < 20


def test_she_sways_as_recorded_and_turns_her_head_alone(lab):
    v = np.array(lab.evaluate("() => Array.from({ length: 153 }, (_, i) => [...__lab.swayAt(i / 15)])")).reshape(153, 36, 28, 2); step = np.abs(np.diff(v, axis=0)).max((1, 2, 3))
    print("largest step between frames %.3f, over the seam %.3f, widest swing %.2f" % (step[:-1].max(), step[-1], np.ptp(v[..., 0], axis=0).max())); assert np.abs(v[0] - v[152]).max() < .02 and step[-1] <= step.max() + 1e-6, "the movement closes on itself without a jump"; assert .3 < np.ptp(v[..., 0], axis=0).max() < 1.5
    a, b, c = (shot(lab, follow=[23, -6], turn=t).astype(int) for t in (0, 14, -14)); h, w = a.shape[:2]; p = lab.evaluate("() => [__lab.project([-1.32, 1.3, 4.81], 896, 504), __lab.project([-.4, -2.7, 5.1], 896, 504)]"); box = lambda q, r: (slice(int(q[1]) - r, int(q[1]) + r), slice(int(q[0]) - r, int(q[0]) + r))
    head = [np.abs(a - o)[box(p[0], 45)].mean() for o in (b, c)]; shirt = [np.abs(a - o)[box(p[1], 22)].mean() for o in (b, c)]; print("change in head", np.round(head, 1), "shirt", np.round(shirt, 1)); assert min(head) > 5 and max(shirt) < .3 * min(head)


def test_going_round_her_is_smooth(lab):
    """Walk round her in one-degree steps, across several of the recorded angles: no step may stand out, or she would seem to snap or flicker."""
    her = (slice(60, 500), slice(60, 460)); pics = [cv2.resize(shot(lab, follow=[a, -6], turn=0, on=dict(yard=False))[her], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32) for a in np.arange(8, 40, 1.0)]
    d = np.array([np.abs(a - b).mean() for a, b in zip(pics, pics[1:])]); near = np.array([np.median(np.r_[d[max(0, i - 3):i], d[i + 1:i + 4]]) for i in range(len(d))]); print("change per degree", np.round(d, 1)); assert (d / near).max() < 1.45


def test_towels_have_a_pile(lab):
    """The towelling is built up in layers: it must change the towel and its edge, and nothing else in the picture."""
    v = dict(c=[23, 3, 38], yaw=50, pitch=-14); a, b = shot(lab, view=v, on=dict(fuzz=True)).astype(int), shot(lab, view=v, on=dict(fuzz=False)).astype(int); lab.evaluate("() => { __lab.on.fuzz = true; }"); d = np.abs(a - b).max(-1) > 6
    p = [lab.evaluate("() => __lab.project([35.5, -1.5, 25.4], 896, 504)"), (780, 380)]; at = lambda q, r=22: d[int(q[1]) - r:int(q[1]) + r, int(q[0]) - r:int(q[0]) + r].mean(); print("changed: towel %.2f, wall %.3f, whole picture %.3f" % (at(p[0]), at(p[1]), d.mean())); assert at(p[0]) > .3 and at(p[1]) < .02


def test_sticks_and_stillness(server, browser):
    ctx = browser.new_context(viewport={"width": 896, "height": 414}, is_mobile=True, has_touch=True, device_scale_factor=1); page = ctx.new_page(); page.goto(f"{server}/lab/window3d.html"); page.wait_for_function("() => window.__lab", timeout=90000); time.sleep(1.5)
    q = lambda: page.evaluate("() => { const v = __lab.view; return [v.az, v.el, v.yaw, ...v.c]; }"); pic = lambda: cv2.imdecode(np.frombuffer(page.screenshot(), np.uint8), 1).astype(int)
    assert abs(q()[0] - 23.6) < .5, 'starts behind her, as the recording does'; a, p0 = q(), pic(); time.sleep(1.2); b, p1 = q(), pic(); assert abs(a[0] - b[0]) < .01 and abs(a[3] - b[3]) < .01; assert (np.abs(p0 - p1)[60:300, 260:600].max(-1) > 4).mean() > .01, "the scene must live while nobody touches it"
    t = Touch(page); r = page.evaluate("() => { const b = document.querySelector('#look').getBoundingClientRect(), m = document.querySelector('#move').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, m.x + m.width / 2, m.y + m.height / 2]; }")
    t.down(1, r[0], r[1]); t.move(1, r[0] + 40, r[1]); time.sleep(1.2); t.up(1); time.sleep(.6); c = q(); assert c[0] < b[0] - 8, "LOOK right turns the view to the right"
    page.click("#mode"); d = q(); t.down(2, r[2], r[3]); t.move(2, r[2], r[3] + 40); time.sleep(1.2); t.up(2); e = q(); assert np.hypot(e[3] - d[3], e[5] - d[5]) > 1.5, "MOVE walks in the free camera"; time.sleep(.4); f = q(); assert abs(f[3] - e[3]) < .3 and abs(f[5] - e[5]) < .3, "letting go stops"
    words = page.evaluate("() => document.body.innerText.toLowerCase()"); assert not any(w in words for w in ("video", "footage", "clip")); ctx.close()
