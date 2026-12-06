"""Records a real play session on the phone size (896x350, iPhone media rules) driven ONLY by the fixed on-screen
sticks, then measures smoothness from the recording itself:
  - every frame-to-frame jump, compared with the footage's own natural motion (median frame difference)
  - a filmstrip of a held camera turn (one frame every 120 ms) so the motion can be judged by eye
Outputs docs/playtest/session.mp4, session_filmstrip.jpg, session.json."""
import functools, http.server, json, socketserver, subprocess, sys, threading, time, shutil
from pathlib import Path
import cv2, numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "docs" / "playtest"; TMP = Path("/tmp/session_rec")
sys.path.insert(0, str(ROOT / "tests" / "e2e"))
from test_touch import Touch  # noqa: E402
from test_gameplay import library_stamp  # noqa: E402
from test_ios_media import WEBKIT_RULES  # noqa: E402


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def main():
    shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(parents=True)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(ROOT / "web")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{httpd.server_address[1]}"
    marks = []
    with sync_playwright() as p:
        import os
        headed = bool(os.environ.get("DISPLAY"))          # under xvfb-run: a real window, recorded from the screen itself
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), headless=not headed,
                              args=["--autoplay-policy=no-user-gesture-required", "--window-position=0,0", "--window-size=896,350", "--app=about:blank"] if headed else ["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=1,
                            record_video_dir=str(TMP), record_video_size={"width": 896, "height": 350})
        ctx.add_init_script(WEBKIT_RULES)
        ctx.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp()}') }} catch (e) {{}}")
        page = ctx.new_page(); t0 = time.time()
        grab = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "x11grab", "-framerate", "25", "-video_size", "896x420", "-i", os.environ["DISPLAY"] + "+0,0",
                                 "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", str(TMP / "screen.mp4")], stdin=subprocess.PIPE) if headed else None
        page.goto(url + "/index.html"); page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
        page.evaluate("() => __playback.settings.set('calibrated', true)"); page.keyboard.press("Enter")
        page.wait_for_selector(".screen.main.in", timeout=10000)
        page.click(".screen.main [data-id='window']"); page.wait_for_selector(".ld-start:not([hidden])", timeout=120000); page.click(".ld-start")
        page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
        t = Touch(page)

        def ring(sid):
            r = page.locator(f"#touch .tc[data-id={sid}] .ring").bounding_box(); return (r["x"] + r["width"] / 2, r["y"] + r["height"] / 2), r["width"] / 2
        (rs, rr), (ls, rl) = ring("rs"), ring("ls")

        def mark(label): marks.append({"t": round(time.time() - t0, 2), "label": label}); print(marks[-1], flush=True)

        def stick(c, rad, dx, dy, hold, label):
            mark(label); t.down(1, *c)
            for k in range(1, 6): t.move(1, c[0] + dx * rad * 0.75 * k / 5, c[1] + dy * rad * 0.75 * k / 5); time.sleep(0.016)
            time.sleep(hold); t.up(1)

        def idle_wait(limit=15):
            try: page.wait_for_function("() => { const e = __playback.engine, v = __playback.stage.cur && __playback.stage.cur.v; return !e.busy && (!v || v.ended || v.paused || (e.currentEdge && e.currentEdge.kind === 'idle') || e.state.playback.composite); }", timeout=limit * 1000)
            except Exception: pass

        mark("stay at the window (no input)"); time.sleep(3.0)
        stick(rs, rr, -1, 0, 0.9, "LOOK held LEFT: camera turns left"); mark("let go: camera stops on that frame"); time.sleep(0.9)
        stick(rs, rr, 1, 0, 0.5, "LOOK RIGHT: turns back from the same frame"); mark("let go again"); time.sleep(0.4)
        mark("hands off: camera stays exactly where you left it"); time.sleep(2.5)
        stick(rs, rr, 1, 0, 1.6, "LOOK held RIGHT"); mark("let go"); time.sleep(0.6)
        mark("hands off: stays put"); time.sleep(2.0)
        stick(rs, rr, 0, -1, 0.9, "LOOK UP"); time.sleep(2.6)
        stick(rs, rr, 0, 1, 0.9, "LOOK DOWN"); time.sleep(2.6)
        mark("stay (no input): world keeps moving"); time.sleep(2.5)
        stick(ls, rl, 0, 1, 2.6, "MOVE held DOWN: Lucia turns from the window (only while held)")
        page.wait_for_function("() => __playback.engine.state.scene.beat === 'turned'", timeout=20000); idle_wait(20); time.sleep(0.5)
        stick(ls, rl, 0, -1, 1.2, "MOVE held UP: walk"); mark("let go: she stops"); time.sleep(1.0)
        stick(ls, rl, 0, -1, 2.5, "MOVE held UP: walk on")
        mark("thumb off"); time.sleep(3.0)
        m = page.evaluate("() => ({ lat: __playback.metrics.session.latency.map(x => x.ms), unsup: __playback.metrics.session.unsupported.length, dec: __playback.metrics.session.decoderErrors.length })")
        vid = page.video.path()
        if grab: grab.communicate(b"q", timeout=20); vid = TMP / "screen.mp4"
        ctx.close(); b.close()
    mp4 = OUT / "session.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    # smoothness from the recording
    cap = cv2.VideoCapture(str(mp4)); fps = cap.get(cv2.CAP_PROP_FPS) or 25; prev = None; diffs = []; frames = []; lum = []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (224, 88)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        lum.append(float(g[10:78, 50:174].mean()))                   # picture area (between the control columns)
        diffs.append(float(np.abs(g - prev).mean()) if prev is not None else 0.0); prev = g; frames.append(f)
    d = np.array(diffs); start = next((i for i, x in enumerate(d) if x > 0), 0)
    play = d[int(fps * 12):]                                       # after menus and loading
    med = float(np.median(play[play > 0.05])) if (play > 0.05).any() else 0
    jumps = [(round(i / fps, 2), round(float(x), 1)) for i, x in enumerate(d) if i > fps * 12 and x > max(12, med * 6)]
    black = [round(i / fps, 2) for i, x in enumerate(lum) if i > fps * 12 and x < 10]
    res = {"marks": marks, "fps": fps, "frames": len(d), "median_frame_change": round(med, 2), "hard_jumps": jumps, "black_frames_s": black,
           "latency_ms": m["lat"], "refused_inputs": m["unsup"], "decoder_errors": m["dec"]}
    (OUT / "session.json").write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != "marks"}))
    # filmstrip of the held left turn
    tl = next(x["t"] for x in marks if x["label"].startswith("LOOK held LEFT"))
    idx = [int((tl + 0.1 + k * 0.12) * fps) for k in range(16)]
    tiles = [cv2.resize(frames[min(i, len(frames) - 1)], (448, 175)) for i in idx]
    for k, im in enumerate(tiles): cv2.putText(im, f"+{k * 120} ms", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    rows = [np.hstack(tiles[i:i + 4]) for i in range(0, 16, 4)]
    cv2.imwrite(str(OUT / "session_filmstrip.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])


if __name__ == "__main__":
    main()
