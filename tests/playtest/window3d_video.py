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
orbit = [(0, (23.6, -6.5)), (1.2, (23.6, -6.5)), (4.2, (-27, 1)), (5, (-27, 2)), (8.6, (48, 3)), (9.6, (45, -6)), (11, (23.6, -6.5))]           # azimuth, elevation
walk = [(13, (1.8, .3, 12.7, -4, -4)), (16, (-5, 1.8, 30, 42, -8)), (18.5, (-5, 2, 37, 90, -9)), (19.3, (-5, 2, 37, 90, -9)), (22, (14, 2.6, 35.5, 66, -9)), (24.3, (25, 3, 34.5, -25, -11)), (27.2, (23, 1.6, 14, -2, -3)), (28, (23, 1.6, 14, -2, -3))]
FRAME = "async (j) => { const L = __lab; Object.assign(L.on, { clay: !!j.clay, figure: true }); if (j.follow) L.follow(...j.follow); L.still({ ...(j.view || {}), time: j.time }); const y = L.G.yard.m; y.pause(); const at = j.time % Math.max(.1, y.duration - .05); if (Math.abs(y.currentTime - at) > .02) { y.currentTime = at; await new Promise(r => { y.onseeked = r; setTimeout(r, 200); }); } for (let i = 0; i < 60 && L.G.detail.busy; i++) await new Promise(r => setTimeout(r, 5)); L.still({ time: j.time }); return document.querySelector('#view').toDataURL('image/jpeg', .92); }"
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"]); pg = b.new_page(viewport=dict(width=1280, height=592)); pg.goto("http://127.0.0.1:8797/lab/window3d.html?shot"); pg.wait_for_selector("body[data-ready]", timeout=90000)
    for n in range(int(28 * FPS)):
        t = n / FPS; j = dict(time=t)
        if t < 11: j["follow"] = track(orbit, t)
        elif t < 13: j["follow"] = [23.6, -6.5]; j["clay"] = 11.4 < t < 12.7
        else: x, y, z, w, q = track(walk, t); j["view"] = dict(c=[x, y, z], yaw=w, pitch=q)
        ff.stdin.write(base64.b64decode(pg.evaluate(FRAME, j).split(",")[1]))
    b.close()
ff.stdin.close(); ff.wait(); print("done", OUT)
