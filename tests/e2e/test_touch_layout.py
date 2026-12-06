"""Touch layout on real iPhone landscape sizes, with their safe-area insets: no two controls overlap, no HUD
element (prompt, hint, skip, toasts) sits on a control, nothing is under the notch or off screen, and pressing
the sticks lights only the round ring (no square box behind it)."""
import time
import pytest
from test_gameplay import server, browser, boot_to_menu, start_from, SHOTS  # noqa: F401

# (name, css width, css height, left/right inset, bottom inset) in landscape
IPHONES = [("iPhone SE", 667, 375, 0, 0), ("iPhone 11", 896, 414, 48, 21), ("iPhone 13 mini", 812, 375, 50, 21),
           ("iPhone 14 Pro", 852, 393, 59, 21), ("iPhone 15 Pro Max", 932, 430, 59, 21), ("iPad mini", 1133, 744, 0, 20),
           # Safari's toolbar showing in landscape (the reported iPhone 11 case: ~350 px of page height)
           ("iPhone 11 Safari bar", 896, 350, 48, 21), ("iPhone 14 Pro Safari bar", 852, 330, 59, 21), ("iPhone SE Safari bar", 667, 300, 0, 0)]

SHAPES = """() => {
  const R = e => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
  const out = [];
  for (const tc of document.querySelectorAll('#touch .tc')) {
    const id = tc.dataset.id;
    if (tc.classList.contains('stick')) out.push({ id, ...R(tc.querySelector('.ring')) });
    else if (tc.classList.contains('face')) tc.querySelectorAll('.fb .glyph').forEach((g, i) => out.push({ id: id + ':' + i, group: id, ...R(g) }));
    else if (tc.classList.contains('dpad')) tc.querySelectorAll('.dp:not(.mid)').forEach((d, i) => out.push({ id: id + ':' + i, group: id, ...R(d), touching: true }));
    else out.push({ id, ...R(tc) });
  }
  const hud = [];
  for (const s of ['.hud-prompt', '.hud-hint', '.hud-skip', '.hud-toasts > *']) for (const e of document.querySelectorAll('#hud ' + s)) if (!e.hidden && e.offsetWidth) hud.push({ id: s, ...R(e) });
  return { out, hud, vw: innerWidth, vh: innerHeight };
}"""


def overlap(a, b, pad=2):
    return a["x"] < b["x"] + b["w"] - pad and b["x"] < a["x"] + a["w"] - pad and a["y"] < b["y"] + b["h"] - pad and b["y"] < a["y"] + a["h"] - pad


@pytest.mark.parametrize("name,w,h,side,bottom", IPHONES)
def test_no_overlap(server, browser, name, w, h, side, bottom):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    boot_to_menu(page, server)
    page.evaluate(f"() => {{ const s = document.documentElement.style; s.setProperty('--safe-l', '{side}px'); s.setProperty('--safe-r', '{side}px'); s.setProperty('--safe-b', '{bottom}px'); }}")
    start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
    # worst case: every HUD element showing long text at once
    page.evaluate("""() => { const h = __playback.hud;
      h.hint('Look: ← → ↑  ·  Move: ← →  ·  Interact: A  ·  Hold RT to look closer at the yard');
      h.toast('LB has no action here. Look: ← → ↑ · Move: ← →'); h.skipHint?.(true);
      const p = document.querySelector('#hud .hud-prompt'); p.hidden = false; p.textContent = 'A  Look out of the window'; }""")
    time.sleep(0.4)
    d = page.evaluate(SHAPES)
    page.screenshot(path=str(SHOTS / f"touch_layout_{name.replace(' ', '_')}.png"))
    bad = []
    o = d["out"]
    for i, a in enumerate(o):
        if a["x"] < side - 1 or a["x"] + a["w"] > d["vw"] - side + 1 or a["y"] < 0 or a["y"] + a["h"] > d["vh"] - bottom + 1:
            bad.append(f"{a['id']} outside the safe area")
        for b in o[i + 1:]:
            if a.get("group") and a.get("group") == b.get("group"): continue   # the d-pad arms meet by design
            if overlap(a, b): bad.append(f"{a['id']} overlaps {b['id']}")
    for hu in d["hud"]:
        for a in o:
            if overlap(hu, a): bad.append(f"HUD {hu['id']} covers {a['id']}")
    assert not bad, f"{name}: " + "; ".join(sorted(set(bad)))
    ctx.close()


def test_stick_press_lights_only_the_ring(server, browser):
    ctx = browser.new_context(viewport={"width": 852, "height": 393}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page(); boot_to_menu(page, server); start_from(page, "window")
    page.wait_for_function("() => __playback.engine.state.scene.beat === 'window'", timeout=60000)
    for sid in ("ls", "rs"):
        page.evaluate(f"() => document.querySelector('#touch .tc[data-id={sid}]').classList.add('pressed')")
        bg = page.evaluate(f"""() => {{ const tc = document.querySelector('#touch .tc[data-id={sid}]');
            return [getComputedStyle(tc).backgroundColor, getComputedStyle(tc.querySelector('.ring')).backgroundColor, getComputedStyle(tc).outlineStyle]; }}""")
        assert bg[0] in ("rgba(0, 0, 0, 0)", "transparent"), f"{sid} square box lit: {bg}"
        assert bg[1] != "rgba(0, 0, 0, 0)" and bg[2] in ("none", ""), bg
        page.evaluate(f"() => document.querySelector('#touch .tc[data-id={sid}]').classList.remove('pressed')")
    ctx.close()
