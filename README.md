# Playback

Playback is a browser game engine driven by recorded gameplay footage. Player input becomes a semantic action
(look left, walk forward, interact…). The engine finds footage that exists for the current scene, camera angle
and character state, picks the clip with the best measured join, preloads it, and switches without a black frame.
It only shows situations that were actually recorded, and it tells you when something has no footage.

First playable section: **GTA VI prologue — Lucia in the prison cell.** Unofficial fan project using footage supplied
by the project owner; not affiliated with Rockstar Games.

| | |
|---|---|
| Play | `web/index.html` — GitHub Pages once enabled (*Settings → Pages → Source: GitHub Actions*) |
| Asset browser, segments, coverage, reviews | `web/browser.html` |
| Offline pipeline | `pipeline/` — `python -m playback_pipeline run <zip/mp4/mkv/dir>` |
| The ponytail (3D hair) | [web/hair/](web/hair/README.md): one folder, ready to put on any character; for AI agents see [AGENTS.md](AGENTS.md) |
| What works and what doesn't | [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) |

## Library v5 (current)

| | |
|---|---|
| Assets | 171: 50 uploaded clips, 7 long recordings, 114 cut segments |
| Unique uploads | 49 originals (byte-identical duplicates stored once; files over 95 MB kept as verified 90 MB parts) |
| Browser video | ~750 MB of H.264 (1080p, true-4K only where the source was 4K) |
| Recorded game audio | 72 segments (from the playthrough-02 MKV and the window camera-control takes) |
| Free camera at the window | default: 214 views (92 recorded, 122 computed in-betweens) blended by angle, then one unbroken walk to Zoey; see `pipeline/lookfield/README.md` |
| Window look pieces (fallback) | 98 camera/idle pieces from six takes, 23 camera angles; 30 of them are **synthetic** reversed pans (labelled, no sound, can be turned off) |
| Coverage | footage exists for 71.8 % of defined actions, 56.4 % passed the in-browser seam test, **0 % verified** until a person approves footage in the asset browser |

### What changed across v1 → v5
* **v1** – 6 ZIPs of window/cell clips plus a full playthrough. Every clip on the Zoey path was located frame-exactly in
  the playthrough, missing pieces were recovered from it (opening cinematic, a 1 s gap, both conversations), and the
  prologue plays from the title card to the end of the Yolanda conversation.
* **v2** – playthrough 02 arrived as a 60 fps silent MP4 and a 30 fps MKV with real sound: detected as the same take and
  joined into one timeline (video from one file, sync-verified audio from the other). A YouCut export is a third take.
  Discovery marks walking, looking and idle sections inside every long recording for review.
* **v3–v4** – four camera-control takes at the window, segmented automatically into free-look moves and idles and
  merged into the existing window graph. Mobile controls rebuilt from root causes (D-pad class clash, lost quick taps,
  phantom gamepad axes, accidental cinematic skips, multi-finger tracking).
* **v5** – a take with long pauses (more idle variety). It was captured washed-out, so one recorded colour correction
  is applied to its playback copies (the original is untouched). Hands-on playtesting led to: reversed pans so you
  are never stuck at a one-way camera angle, twitches no longer counted as "looks", turning away from the window from
  any angle, one notice at a time.

### New: living-world idle (hybrid compositing)
At the window, the room and yard now keep running on their own recorded loop while Lucia idles on hers. Pixels
inside a conservative "Lucia zone" come from her recorded frame, re-projected through the tracked camera, and
everything else comes from the world frame. No per-pixel cut-out and no invented background, so there are no
mask edges or smeared plates.
- Measured: 0 Lucia pixels outside the zone, a hold-out error of 0.54/255, and the Chrome GPU output matches the
  offline math (MAD 2.7).
- Settings → Video Quality → **Living-World Idle** turns it off. Any failure falls back to the plain recorded idle.
- Earlier cut-out attempts failed and are documented. Details, numbers and limits are in
  [docs/COMPOSITING.md](docs/COMPOSITING.md).

### Updates install fresh
When a new library version is published, the game wipes every cached video and the old app shell once, then
installs the whole library at your device's quality. Each file is checked against its SHA-256 and pinned, so
every move works and nothing from an older version is left behind. You can start playing at once ("Play now");
the install carries on with a badge at the top. Video files are fetched by content hash, so a file replaced in a
new version can never come back stale from the browser's cache.

## Drive
Main menu > **Drive**: take a car around a small town. Drift, crash, lose parts, get dusty on the dirt and wash it off, get
out and walk. Bring your own cars with a car pack that stays in your browser. How it works, controls and graphics settings:
[docs/DRIVE.md](docs/DRIVE.md).

## Play controls
Left stick / WASD / D-pad: move · Right stick / arrow keys: look · X (Xbox) / Cross (PS5) / E: interact ·
Menu / Esc: pause · View / F3: diagnostics. Xbox and PS5 on-screen controllers on touch devices. See
[docs/CONTROLS.md](docs/CONTROLS.md).

## Quick start
```bash
cd web && python3 -m http.server 8000                         # play at http://localhost:8000
python3 scripts/originals.py restore                           # rebuild >95 MB originals from their parts
cd pipeline && python3 -m playback_pipeline run new_take.mkv --note "what it is"   # add footage (incremental)
python3 -m pytest tests/unit && node --test web/tests/engine.test.mjs && python3 -m pytest tests/e2e
python3 tests/playtest/playtest.py                             # hands-on playtest, captioned frames in docs/playtest/
python3 scripts/validate.py --sha
```

## Documentation
[ARCHITECTURE](docs/ARCHITECTURE.md) · [ASSET_PIPELINE](docs/ASSET_PIPELINE.md) · [FREELOOK](docs/FREELOOK.md) ·
[SCENE_TIMELINE](docs/SCENE_TIMELINE.md) · [TRANSITIONS](docs/TRANSITIONS.md) · [MOTION_TRACKING](docs/MOTION_TRACKING.md) ·
[CONTROLS](docs/CONTROLS.md) · [PERFORMANCE](docs/PERFORMANCE.md) · [GITHUB_ACTIONS](docs/GITHUB_ACTIONS.md) ·
[DRIVE](docs/DRIVE.md) · [ASSET_NAMING](docs/ASSET_NAMING.md) · [COVERAGE_REPORT](docs/COVERAGE_REPORT.md) · [KNOWN_LIMITATIONS](docs/KNOWN_LIMITATIONS.md)
