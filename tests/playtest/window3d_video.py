"""Films the 3D cell by playing it: the sticks below go in, every picture is drawn by the page itself, and the sounds are mixed from the page's own files at the moments the page would start them.
   python tests/playtest/window3d_video.py out.mp4 [fps] [seconds between stills: only a contact sheet]"""
import base64, functools, http.server, json, os, subprocess, sys, threading
import cv2, numpy as np
from playwright.sync_api import sync_playwright
OUT, FPS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 30; EVERY = float(sys.argv[3]) if len(sys.argv) > 3 else 0; WEB = os.path.join(os.path.dirname(__file__), "..", "..", "web")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
S = http.server.ThreadingHTTPServer(("127.0.0.1", 8797), functools.partial(H, directory=WEB)); threading.Thread(target=S.serve_forever, daemon=True).start()
# seconds, MOVE x y (up = away from you), LOOK x y
PLAY = [(2.4, 0, 0, 0, 0), (1.5, 0, 0, .55, 0), (.6, 0, 0, 0, 0), (2.6, 0, 0, -.62, .12), (.5, 0, 0, 0, 0), (1.3, 0, 0, .35, -.15), (.8, 0, 0, 0, 0),   # looking round her while the bunk calls over
        (3.1, 0, -1, 0, 0), (.5, 0, 0, 0, 0), (1.5, -.55, .85, 0, 0), (1.6, 0, 1, 0, 0), (1.0, 0, 0, 0, 0), (2.6, 0, 0, -.7, .1), (.5, 0, 0, 0, 0),    # out into the room, stop, look round her
        (1.2, 0, 1, .4, 0), (2.6, 0, 1, 0, 0), (1.2, .5, .85, 0, 0), (1.6, 0, 1, 0, 0), (1.6, 0, 0, 0, 0)]
DUR = sum(p[0] for p in PLAY)
def stick(t):
    for d, *v in PLAY:
        if t < d: k = min(1, t / .15, (d - t) / .1 + .3); return [x * k for x in v]
        t -= d
    return [0, 0, 0, 0]
FRAME = """async (j) => { const L = __lab; L.still({ tick: [...j.s, 1 / 60, j.n], time: j.time, quiet: 1 }); const y = L.G.yard.m; y.pause(); const at = j.time % Math.max(.1, y.duration - .05); if (j.pic && Math.abs(y.currentTime - at) > .02) { y.currentTime = at; await new Promise(r => { y.onseeked = r; setTimeout(r, 200); }); }
  if (j.pic) { L.still({ time: j.time }); if (L.G.detail.busy) for (let i = 0; i < 60 && L.G.detail.busy; i++) await new Promise(r => setTimeout(r, 5)); if (j.late) L.still({ time: j.time }); } const w = L.who; return [j.pic ? document.querySelector('#view').toDataURL('image/jpeg', .93) : '', w.steps, w.landed, Math.hypot(w.x, w.z), w.v]; }"""
J = json.load(open(os.path.join(WEB, "lab/w3d/scene.json")))["sound"]; ev, pics = [], []; W, HT = 1280, 592
pcm = lambda f: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(WEB, "lab/w3d", f), "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
ff = None if EVERY else subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{HT}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", OUT + ".v.mp4"], stdin=subprocess.PIPE)
def caption(im, t):
    for e, at, *_ in ev:
        for a, b, words in J["say"].get(e, []):
            if a <= t - at < b:
                (w, h), _ = cv2.getTextSize(words, cv2.FONT_HERSHEY_DUPLEX, .72, 1); m = np.zeros(im.shape[:2], np.uint8); cv2.putText(m, words, (W // 2 - w // 2, HT - 40), cv2.FONT_HERSHEY_DUPLEX, .72, 255, 1, cv2.LINE_AA); o = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3))), (0, 0), 1.6); im = (im * (1 - np.minimum(o[..., None] / 255. * 1.5, .85))).astype(np.uint8); im = np.maximum(im, m[..., None])
    return im
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"]); pg = b.new_page(viewport=dict(width=W, height=HT)); pg.goto("http://127.0.0.1:8797/lab/window3d.html?shot"); pg.wait_for_selector("body[data-ready]", timeout=90000); pg.evaluate("() => { __lab.her.fixed = undefined; __lab.still({ play: [[0, 0, .02]] }); }"); was = 0; said = set(); last = -9
    for n in range(int(DUR * FPS)):
        t = (n + 1) / FPS; pic = not EVERY or t - last >= EVERY; url, steps, landed, away, v = pg.evaluate(FRAME, dict(s=stick(t), n=round(60 / FPS), time=t, pic=pic))
        if steps != was: was = steps; ev.append((f"step{(steps * 5) % 8}", t, .30 + .5 * min(1, v / 9)))
        if t > 1.6 and away < 1 and "window" not in said: said.add("window"); ev.append(("window", t, 1.15))
        if away > 3 and "toilet" not in said: said |= {"window", "toilet"}; ev.append(("toilet", t, 1.35))
        if not pic: continue
        last = t; im = caption(cv2.imdecode(np.frombuffer(base64.b64decode(url.split(",")[1]), np.uint8), 1), t)
        if EVERY: cv2.putText(im, "%.1f" % t, (12, 34), 0, 1, (255, 255, 255), 2); pics.append(cv2.resize(im, (480, 222), interpolation=cv2.INTER_AREA))
        else: ff.stdin.write(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).tobytes())
    b.close()
if EVERY:
    while len(pics) % 5: pics.append(pics[0] * 0)
    cv2.imwrite(OUT, np.vstack([np.hstack(pics[i:i + 5]) for i in range(0, len(pics), 5)])); print(len(pics), "stills", [(e, round(t, 1)) for e, t, _ in ev]); sys.exit()
ff.stdin.close(); ff.wait(); a, room = pcm("sound.m4a"), pcm("room.m4a"); N = int(DUR * 48000); mix = np.zeros((N, 2), np.float32); l0, l1 = (int(v * 48000) for v in J["loop"]); idx = l0 + np.arange(N) % (l1 - l0); mix += room[idx.clip(0, len(room) - 1)] * .55 * np.minimum(1, np.arange(N) / 48000)[:, None]
for e, t, g in ev:
    s, d = J["at"][e]; q = a[int(s * 48000):int((s + d) * 48000)] * g * (.8 if e.startswith("step") else .75); i = int(t * 48000); q = q[:max(0, N - i)]; mix[i:i + len(q)] += q
mix = np.tanh(mix * 1.1) / 1.1; r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", OUT + ".v.mp4", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "-", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", OUT], input=mix.tobytes()); os.remove(OUT + ".v.mp4"); print("done", OUT, [(e, round(t, 1)) for e, t, _ in ev])
