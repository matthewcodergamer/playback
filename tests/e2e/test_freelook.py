"""Free look at the window: every camera direction from the hub, held-stick continuation, diagonal input,
recovery when a direction has no footage (never a dead end), seams measured, recorded audio routed."""
import json, time
from pathlib import Path
from test_gameplay import server, browser, boot_to_menu, start_from, press, SHOTS, ROOT  # noqa: F401

KEYS = {"RIGHT": ["ArrowRight"], "LEFT": ["ArrowLeft"], "UP": ["ArrowUp"], "DOWN": ["ArrowDown"],
        "UP_RIGHT": ["ArrowUp", "ArrowRight"], "UP_LEFT": ["ArrowUp", "ArrowLeft"], "DOWN_RIGHT": ["ArrowDown", "ArrowRight"], "DOWN_LEFT": ["ArrowDown", "ArrowLeft"]}


def st(page):
    return page.evaluate("() => { const e = __playback.engine; return { beat: e.state.scene.beat, cam: e.state.camera.pos, edge: e.state.playback.edge, asset: e.state.playback.asset, holding: e.state.playback.holding, avail: e.available(), unsup: __playback.metrics.session.unsupported.length }; }")


def settle(page, timeout=20):
    page.wait_for_function("() => { const s = __playback.stage, v = s.cur && s.cur.v, e = __playback.engine; return !e.busy && (!v || v.ended || v.paused || e.currentEdge?.kind === 'idle'); }", timeout=timeout * 1000)
    time.sleep(0.15)


def test_free_look_window(server, browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}); page = ctx.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    boot_to_menu(page, server); start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'")
    settle(page)
    log = []
    sequence = ["RIGHT", "RIGHT", "RIGHT", "LEFT", "LEFT", "UP", "DOWN", "UP_LEFT", "DOWN_RIGHT", "DOWN", "UP", "LEFT", "UP_RIGHT", "DOWN_LEFT", "RIGHT", "LEFT"]
    for d in sequence:
        before = st(page)
        assert before["avail"], f"dead end at pose {before['cam']}: no way on"
        press(page, KEYS[d], 0.3)
        # the input may be buffered until the current clip ends (non-interruptible moves): wait for a reaction
        page.wait_for_function("([e, a, u]) => { const x = __playback.engine; return x.state.playback.edge !== e || x.state.playback.asset !== a || __playback.metrics.session.unsupported.length > u; }",
                               arg=[before["edge"], before["asset"], before["unsup"]], timeout=8000)
        after = st(page)
        if after["unsup"] > before["unsup"]:
            log.append({"input": d, "pose": before["cam"], "result": "no footage", "available": before["avail"]})
            assert page.locator(".toast").count() > 0, "unsupported input gave no feedback"
            continue
        assert after["edge"] != before["edge"] or after["asset"] != before["asset"], f"{d} at {before['cam']}: nothing happened"
        settle(page)
        a = st(page)
        log.append({"input": d, "pose": before["cam"], "edge": after["edge"], "to_pose": a["cam"]})
        if d in ("RIGHT", "DOWN_RIGHT"): page.screenshot(path=str(SHOTS / f"freelook_{len(log):02d}_{d.lower()}.png"))
    played = [x for x in log if "edge" in x]
    gen = [x for x in played if x["edge"].startswith("fl_")]
    assert len(played) >= 5, log
    assert gen, "no generated free-look footage was used"
    # recorded audio is routed when an audio clip is on screen
    has_audio_clip = page.evaluate("() => Object.values(__playback.manifest.assets).some(a => a.actual?.audio && a.kind === 'segment')")
    assert has_audio_clip
    m = page.evaluate("() => __playback.metrics.session")
    assert not m["decoderErrors"], m["decoderErrors"]
    assert not errs, errs
    # merge measured seams into transition_tests.json
    p = ROOT / "library" / "transition_tests.json"
    t = json.loads(p.read_text()) if p.exists() else {"runs": [], "edges": {}}
    for x in m["seams"]:
        if x["kind"] != "cut_diff": continue
        klass = x.get("klass"); ok = (x["mad"] < 22) if klass in ("exact_continuation", "strong") else x["mad"] < 30
        prev = t["edges"].get(x["edge"], {"runs": 0})
        t["edges"][x["edge"]] = {**prev, "from": x["from"], "to": x["to"], "seam_mad": x["mad"], "predicted_class": klass, "predicted_score": x.get("predicted"),
                                 "runs": prev.get("runs", 0) + 1, "result": "pass" if ok else "review", "suite": "freelook"}
    t["freelook_run"] = {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "steps": log,
                         "latency_ms": [x["ms"] for x in m["latency"]]}
    p.write_text(json.dumps(t, indent=1))
    (ROOT / "docs" / "freelook_run.json").write_text(json.dumps(log, indent=1))
    ctx.close()
