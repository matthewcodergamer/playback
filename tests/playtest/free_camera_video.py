"""Records the free camera and the walk to Zoey on the phone layout (896x350, iPhone media rules), driven only by the
on-screen sticks, straight from the screen: xvfb-run -a -s "-screen 0 896x420x24" python tests/playtest/free_camera_video.py"""
import functools, os, shutil, socketserver, subprocess, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tests" / "e2e"))
from test_touch import Touch  # noqa: E402
from test_gameplay import library_stamp, start_from, Quiet  # noqa: E402
from test_ios_media import WEBKIT_RULES  # noqa: E402

httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "web"))); httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), headless=False, args=["--autoplay-policy=no-user-gesture-required", "--window-position=0,0", "--window-size=896,350", "--app=about:blank"])
    ctx = b.new_context(viewport={"width": 896, "height": 350}, is_mobile=True, has_touch=True, device_scale_factor=1); ctx.add_init_script(WEBKIT_RULES)
    ctx.add_init_script(f"try {{ localStorage.setItem('playback.library.installed', '{library_stamp()}') }} catch (e) {{}}")
    page = ctx.new_page(); page.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html"); page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
    page.evaluate("() => __playback.settings.set('calibrated', true)"); page.keyboard.press("Enter"); page.wait_for_selector(".screen.main.in"); start_from(page, "window")
    page.wait_for_function("() => __playback.look.active"); time.sleep(3); t = Touch(page)
    st = lambda: page.evaluate("() => { const l = __playback.look; return { ...l.stats, res: l.res || 1, now: performance.now() }; }")
    rec = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "x11grab", "-framerate", "30", "-video_size", "896x420", "-i", os.environ["DISPLAY"] + "+0,0", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "/tmp/free.mp4"], stdin=subprocess.PIPE)
    time.sleep(1); s0 = st()

    def stick(which, dx, dy, hold, rest):
        r = page.locator(f"#touch .tc[data-id={which}] .ring").bounding_box(); c = (r["x"] + r["width"] / 2, r["y"] + r["height"] / 2); t.down(1, *c)
        for k in range(1, 9): t.move(1, c[0] + dx * r["width"] * 0.42 * k / 8, c[1] + dy * r["width"] * 0.42 * k / 8); time.sleep(0.016)
        if callable(hold): hold()
        else: time.sleep(hold)
        t.up(1); time.sleep(rest)
    time.sleep(2)
    stick("rs", 1, 0, 0.8, 0.8); stick("rs", -1, 0, 1.2, 0.8); stick("rs", 0, -1, 0.5, 0.7); stick("rs", .7, .4, 0.5, 0.7); stick("rs", 0, 1, 0.6, 1.2); stick("rs", -.6, -.6, 0.5, 1.5)
    time.sleep(2); s1 = st(); place = lambda n: page.wait_for_function("n => __playback.look.place === n && __playback.look.mix >= 1", arg=n, timeout=60000); act = lambda: page.evaluate("() => __playback.bus.emit('action', { action: 'INTERACT' })")
    stick("ls", 0, -1, lambda: place("table"), 2); stick("rs", 1, 0, 0.8, 1); stick("rs", -1, 0, 1.1, 1); stick("ls", -1, 0, lambda: place("zoey"), 2.5); act(); place("zafter"); time.sleep(2)
    stick("ls", 0, -1, lambda: place("yolanda"), 2); act(); place("answers"); time.sleep(2); page.tap(".hud-ask [data-id=uranus]"); time.sleep(1); place("answers"); time.sleep(1.2); page.tap(".hud-ask [data-id=venus]"); time.sleep(1); place("yfree"); time.sleep(1.5)
    stick("rs", -1, 0, 0.6, 1); stick("rs", 1, 0, 1.3, 1); stick("ls", 0, -1, lambda: place("gdoor"), 2); stick("ls", 0, -1, 1.2, 9); s2 = st()
    rec.communicate(b"q", timeout=20); fps = lambda a, c: round((c["frames"] - a["frames"]) / (c["now"] - a["now"]) * 1000, 1)
    print("this machine (no graphics card): look", fps(s0, s1), "fps, walk", fps(s1, s2), "fps, drawn at scale", s2["res"], "| views still decoding when shown", s1["soft"] - s0["soft"], "frames")
    ctx.close(); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/free.mp4", "-vf", "crop=896:332:0:88", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(ROOT / "docs/playtest/free_camera_phone.mp4")], check=True)
