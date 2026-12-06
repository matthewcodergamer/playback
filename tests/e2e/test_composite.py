"""Living-world idle (hybrid compositing) in Chrome: the engine switches to the composite at the window hub,
both layers advance on their own clocks, the GPU output matches the offline reference math pixel for pixel
(within codec tolerance) for a pair of desynchronised frames, an input leaves the composite into real footage,
and the setting turns it off (full-video fallback)."""
import base64, json, time
import numpy as np
import pytest
from test_gameplay import server, browser, boot_to_menu, start_from, press, SHOTS, ROOT  # noqa: F401

cv2 = pytest.importorskip("cv2")
DEFS = json.loads((ROOT / "web" / "data" / "composites.json").read_text()) if (ROOT / "web" / "data" / "composites.json").exists() else {}
LIVE = {k: d for k, d in DEFS.items() if d.get("method") == "zone" and d.get("quality", {}).get("auto_ok")}
pytestmark = pytest.mark.skipif(not LIVE, reason="no composite passed its offline quality gate")


def decode(path, idx):
    cap = cv2.VideoCapture(str(path)); out = None
    for i in range(idx + 1):
        ok, f = cap.read()
        if not ok: break
        out = f
    cap.release(); return out[..., ::-1].astype(np.float32)


def reference(d, t, k):
    """The shader's math in numpy, on the decoded published files."""
    W, H = d["size"]; web = ROOT / "web"
    e = decode(web / d["env"]["url"], t); c = decode(web / d["char"]["url"], k)
    z = cv2.imread(str(web / d["char"]["zone"]), 0).astype(np.float32) / 255
    x0, y0, cw, ch = d["char"]["px"]
    full_c = np.zeros((H, W, 3), np.float32); full_z = np.zeros((H, W), np.float32)
    full_c[y0:y0 + ch, x0:x0 + cw] = c; full_z[y0:y0 + ch, x0:x0 + cw] = z
    Mi = np.linalg.inv(np.array(d["env"]["to_ref"][t]).reshape(3, 3))
    cc = cv2.warpPerspective(full_c, Mi, (W, H), flags=cv2.INTER_LINEAR)
    zz = cv2.warpPerspective(full_z, Mi, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    o = e * (1 - zz) + cc * zz
    top, bot = d["env"].get("letterbox") or [0, H]; o[:top] = e[:top]; o[bot:] = e[bot:]
    return o, zz[..., 0]


def canvas_rgb(page):
    url = page.evaluate("() => __playback.compositor.canvas.toDataURL('image/png')")
    a = np.frombuffer(base64.b64decode(url.split(",")[1]), np.uint8)
    return cv2.imdecode(a, cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32)


def test_living_world_idle(server, browser):
    d = next(iter(LIVE.values()))
    ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1); page = ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server)
    page.evaluate("() => __playback.settings.set('lockIdleCamera', false)")   # the pixel check below uses the world camera math
    start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.playback.composite", timeout=60000)
    assert page.evaluate("() => __playback.compositor.active && __playback.compositor.canvas.style.opacity") == "1"
    # both clocks run, frames are drawn
    a = page.evaluate("() => __playback.compositor.times()"); time.sleep(1.5); b = page.evaluate("() => __playback.compositor.times()")
    # headless Chrome renders WebGL in software (SwiftShader), so only require that frames keep coming
    print("draw rate in headless software GL: %.1f fps" % ((b["frames"] - a["frames"]) / 1.5))
    assert b["frames"] - a["frames"] >= 3, (a, b)
    assert b["env"] != a["env"] and b["char"] != a["char"], (a, b)
    page.screenshot(path=str(SHOTS / "composite_live.png"))
    # pixel check against the offline math for a desynchronised pair (world frame t, Lucia frame k)
    t, k = d["env"]["frames"] // 2, max(0, d["char"]["frames"] // 2 - 30)
    shown = page.evaluate("""async ([t, k, fps]) => { const c = __playback.compositor; c.pause(); c.envClock = true;
        // wait until the seeked frame is actually presented (requestVideoFrameCallback), not just 'seeked'
        const seek = (v, f) => new Promise(r => { let done = false; const fin = x => { if (!done) { done = true; r(x); } };
          v.addEventListener('seeked', () => { v.requestVideoFrameCallback((_, md) => fin(md.mediaTime)); setTimeout(() => fin(v.currentTime), 1500); }, { once: true });
          v.currentTime = (f + 0.5) / fps; });
        const got = await Promise.all([seek(c.env, t), seek(c.char, k)]); await new Promise(r => setTimeout(r, 200)); c.draw(); return got; }""", [t, k, d["fps"]])
    got = canvas_rgb(page)
    print("presented media times", shown)
    # browsers may present the neighbouring frame for a seek target: match the closest decoded frames, then
    # demand that the composite math agrees pixel for pixel
    def search(fix_t, fix_k, vary):
        out = []
        for o in range(-15, 16):
            tt, kk = (t + o, k) if vary == "t" else (fix_t, k + o)
            if not (0 <= tt < d["env"]["frames"] and 0 <= kk < d["char"]["frames"]): continue
            ref, zz = reference(d, tt, kk)
            region = (zz < 0.02) if vary == "t" else (zz > 0.98)
            out.append((float(np.abs(got - ref).mean(-1)[region].mean()), o))
        return min(out)[1]
    dt = search(None, None, "t"); dk = search(t + dt, None, "k")
    ref, zz = reference(d, t + dt, k + dk)
    print("seek landed on world %+d, Lucia %+d frames" % (dt, dk))
    err = np.abs(got - ref).mean(-1)
    inside = zz > 0.5
    print("GPU vs reference MAD: all %.2f, zone %.2f, p99 %.1f" % (err.mean(), err[inside].mean(), np.percentile(err, 99)))
    cv2.imwrite(str(SHOTS / "composite_gpu_vs_reference.jpg"), np.hstack([got, ref, np.abs(got - ref) * 4])[::2, ::2, ::-1].clip(0, 255).astype(np.uint8))
    assert err.mean() < 3.0 and err[inside].mean() < 4.0 and np.percentile(err, 99) < 30
    # resume, then an input leaves the composite into real footage
    page.evaluate("() => { __playback.compositor.envClock = false; __playback.compositor.resume(); }")
    press(page, ["ArrowRight"], 0.3)
    page.wait_for_function("() => !__playback.engine.state.playback.composite && !__playback.compositor.active", timeout=8000)
    assert page.evaluate("() => __playback.engine.state.playback.edge") != "window_idle"
    m = page.evaluate("() => __playback.metrics.session")
    assert any(x.get("kind") == "composite_exit" for x in m["transitions"])
    assert not m["decoderErrors"], m["decoderErrors"]
    assert not errs, errs
    ctx.close()


def test_setting_off_uses_recorded_idle(server, browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}); page = ctx.new_page()
    boot_to_menu(page, server)
    page.evaluate("() => __playback.settings.set('compositeIdle', false)")
    start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
    time.sleep(8)
    assert not page.evaluate("() => __playback.engine.state.playback.composite")
    assert not page.evaluate("() => __playback.compositor && __playback.compositor.active")
    page.evaluate("() => __playback.settings.set('compositeIdle', true)")
    ctx.close()
