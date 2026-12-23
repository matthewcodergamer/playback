"""Fresh install on a new library version: a browser that last ran an older library has every cached video
and the old app shell wiped, then the whole current library is downloaded, verified and pinned, with honest
progress and a working "Play now" that keeps installing in the background."""
import time
from test_gameplay import server, browser, library_stamp, SHOTS  # noqa: F401


def test_new_version_wipes_and_installs_everything(server, browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}); page = ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    stamp = library_stamp()
    # 1. first visit starts an install; then pretend this browser last ran library v4 and still holds its files
    page.goto(server + "/index.html"); page.wait_for_selector(".boot-install", timeout=30000)
    page.evaluate("""async () => {
      const c = await caches.open('playback-media-v1'); await c.put('media/old/v4_clip.mp4?sha=deadbeef', new Response('old video'));
      await (await caches.open('playback-shell-v1')).put('index.html', new Response('old shell'));
      localStorage.setItem('playback.cache.index', JSON.stringify({ deadbeef: { url: 'media/old/v4_clip.mp4', bytes: 9, used: 1, pinned: true } }));
      localStorage.setItem('playback.library.installed', 'v4:1700000000'); localStorage.removeItem('playback.library.installing'); }""")
    # 2. reload: the new version is detected (one file is held back, so a fast machine cannot finish before we look)
    held = []; hold = {"on": True}; page.route("**/look/window.views.bin*", lambda route: held.append(route) if hold["on"] else route.continue_())
    page.reload()
    page.wait_for_selector(".boot-install", timeout=20000)
    msg = page.text_content("#boot .msg")
    assert "Downloading game data" in msg, msg
    gone = page.evaluate("""async () => [!!(await (await caches.open('playback-media-v1')).match('media/old/v4_clip.mp4?sha=deadbeef')),
        (await caches.keys()).includes('playback-shell-v1'), JSON.parse(localStorage.getItem('playback.cache.index') || '{}').deadbeef || null,
        localStorage.getItem('playback.library.installing')]""")
    assert gone[0] is False and gone[2] is None, f"old v4 video survived: {gone}"
    assert gone[3] == stamp, gone
    time.sleep(3)
    page.screenshot(path=str(SHOTS / "install_progress.png"))
    sub = page.text_content(".boot-install .sub"); assert "MB" in sub, sub
    # 3. Play now: the game starts while the install continues in the background
    page.click(".boot-install button")
    page.wait_for_function("() => window.__playback && __playback.ready", timeout=30000)
    assert page.is_visible(".install-badge") or page.evaluate(f"() => localStorage.getItem('playback.library.installed') === '{stamp}'")
    assert held, "the held file was never requested"; hold["on"] = False
    for x in held: x.continue_()
    # 4. it finishes: every video of the current library is cached, verified and pinned
    page.wait_for_function(f"() => localStorage.getItem('playback.library.installed') === '{stamp}'", timeout=600000, polling=1000)
    res = page.evaluate("""async () => { const need = new Set(__playback.required);
        const idx = JSON.parse(localStorage.getItem('playback.cache.index') || '{}'); const c = await caches.open('playback-media-v1');
        let cached = 0, pinned = 0; for (const sha of need) { if (idx[sha]) { cached++; if (idx[sha].pinned) pinned++; } }
        const sample = [...need].slice(0, 3); let inStore = 0;
        for (const sha of sample) if (idx[sha] && await c.match(idx[sha].url + '?sha=' + sha)) inStore++;
        return { need: need.size, cached, pinned, sample: sample.length, inStore, limit: __playback.settings.get('cacheLimitMB') }; }""")
    print("install result", res); assert res["need"] > 20
    assert res["cached"] == res["need"] and res["pinned"] == res["need"] and res["inStore"] == res["sample"], res
    assert not errs, errs
    ctx.close()
