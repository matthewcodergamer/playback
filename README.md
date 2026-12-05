# Playback

Playback is a footage-driven interactive engine that runs in the browser. It turns recorded gameplay clips into a
controllable experience: input becomes a semantic action, the engine finds footage that exists for the current
scene, character and camera state, picks the clip with the best measured transition, preloads it and switches
without a black frame. It is honest about its limits: it can only show situations that were recorded.

First playable section: **GTA VI prologue, Lucia's prison cell** (footage supplied by the project owner;
unofficial fan project, not affiliated with Rockstar Games).

| | |
|---|---|
| Play | `web/index.html` (GitHub Pages: enable *Settings → Pages → Source: GitHub Actions*) |
| Asset browser, coverage dashboard, reviews | `web/browser.html` |
| Offline pipeline | `pipeline/` — `python -m playback_pipeline run <zip|mp4|dir>` |
| Status of every subsystem | [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) |

## What is in the current library (v1)
* 6 uploaded ZIPs → 51 files → **44 unique sources** (7 byte-identical duplicates detected), all AV1 from a YouTube
  source, **no audio tracks**. Several filenames claim 4K/60 fps but are 1080p and/or 30 fps; the registry records
  the measured values and the disagreement.
* The full 857 s playthrough was analysed: **every Zoey-path clip was located in it frame-exactly**
  (559.97 s – 610 s), which proves the clips are a contiguous chain and lets the engine join them as exact
  continuations. Footage nobody cut by hand was recovered from it: the opening cinematic (172–560 s, 7 parts), a 1 s
  gap at 598 s, the Zoey conversation, the walk to Yolanda and the Yolanda conversation.
* The second Yolanda take (6 clips) comes from a different recording and has no compatible join into the main take,
  so it is kept in the library but not linked (linking it would teleport Lucia).

## Library v3 (uploads 2 and 3)
* Playthrough 02 arrived as an MP4 (60 fps, silent) and an MKV (30 fps, real audio) of **the same take**, offset by 143 s;
  they are joined into one timeline. A YouCut export is a third take with a silent track.
* The four `gamecontrols`/`gamedirections` takes were segmented automatically into **50 free-look pieces with sound**
  and linked into the window as extra camera moves and idles (see [FREELOOK](docs/FREELOOK.md)).
* Mobile controls: root causes found and fixed, with real multi-touch tests.

## Quick start
```bash
# play locally
cd web && python3 -m http.server 8000   # open http://localhost:8000
# add footage (incremental; only new bytes are processed)
cd pipeline && python3 -m playback_pipeline run /path/to/new_upload.zip --note "what it is"
# tests
python3 -m pytest tests/unit && node --test web/tests/engine.test.mjs && python3 -m pytest -s tests/e2e
python3 scripts/validate.py --sha
```

Documentation: [ARCHITECTURE](docs/ARCHITECTURE.md) · [ASSET_PIPELINE](docs/ASSET_PIPELINE.md) ·
[MOTION_TRACKING](docs/MOTION_TRACKING.md) · [TRANSITIONS](docs/TRANSITIONS.md) · [CONTROLS](docs/CONTROLS.md) ·
[PERFORMANCE](docs/PERFORMANCE.md) · [GITHUB_ACTIONS](docs/GITHUB_ACTIONS.md) · [ASSET_NAMING](docs/ASSET_NAMING.md) ·
[SCENE_TIMELINE](docs/SCENE_TIMELINE.md) · [FREELOOK](docs/FREELOOK.md) · [COVERAGE_REPORT](docs/COVERAGE_REPORT.md) · [KNOWN_LIMITATIONS](docs/KNOWN_LIMITATIONS.md)
