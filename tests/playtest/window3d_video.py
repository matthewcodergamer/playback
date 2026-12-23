"""Films the 3D window scene by stepping its clock: round Lucia, the bare shape, then a walk through the cell. Every picture is drawn by the page itself.
   python tests/playtest/window3d_video.py out.mp4 [fps]"""
import base64, functools, http.server, os, subprocess, sys, threading
import numpy as np
from playwright.sync_api import sync_playwright
OUT, FPS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24; WEB = os.path.join(os.path.dirname(__file__), "..", "..", "web")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
S = http.server.ThreadingHTTPServer(("127.0.0.1", 8797), functools.partial(H, directory=WEB)); threading.Thread(target=S.serve_forever, daemon=True).start()
ease = lambda t: t * t * (3 - 2 * t)
def track(keys, t):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b: k = ease((t - a) / (b - a)); return [x + (y - x) * k for x, y in zip(p, q)]
    return list(keys[-1][1])
orbit = [(0, (19, -9)), (1.2, (19, -9)), (4.2, (-32, 0)), (5, (-32, 1)), (8.6, (44, 1)), (9.6, (41, -8)), (11, (19, 2))]           # azimuth, elevation
walk = [(13, (.96, 1.44, 12.73, .5, -12.6)), (15.5, (-4, 2.2, 23, 12, -8)), (17.5, (-12, 2.4, 20, 40, -10)), (20, (-3, 2.2, 27, 52, -10)), (22.5, (12, 2.2, 28, 30, -13)), (24.5, (22, 1.2, 24, 0, -8)), (26, (22.4, .6, 12, -6, -4))]
FRAME = "async (j) => { const L = __lab; Object.assign(L.on, { clay: !!j.clay, figure: true }); if (j.follow) L.follow(...j.follow); L.still({ ...(j.view || {}), time: j.time }); const y = L.G.yard.m; y.pause(); const at = j.time % Math.max(.1, y.duration - .05); if (Math.abs(y.currentTime - at) > .02) { y.currentTime = at; await new Promise(r => { y.onseeked = r; setTimeout(r, 200); }); } for (let i = 0; i < 60 && L.G.detail.busy; i++) await new Promise(r => setTimeout(r, 5)); L.still({ time: j.time }); return document.querySelector('#view').toDataURL('image/jpeg', .92); }"
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"]); pg = b.new_page(viewport=dict(width=1280, height=592)); pg.goto("http://127.0.0.1:8797/lab/window3d.html?shot"); pg.wait_for_selector("body[data-ready]", timeout=90000)
    for n in range(int(26 * FPS)):
        t = n / FPS; j = dict(time=t)
        if t < 11: j["follow"] = track(orbit, t)
        elif t < 13: j["follow"] = [19, 2]; j["clay"] = 11.4 < t < 12.7
        else: x, y, z, w, q = track(walk, t); j["view"] = dict(c=[x, y, z], yaw=w, pitch=q)
        ff.stdin.write(base64.b64decode(pg.evaluate(FRAME, j).split(",")[1]))
    b.close()
ff.stdin.close(); ff.wait(); print("done", OUT)
