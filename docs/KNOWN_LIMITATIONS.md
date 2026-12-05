# Status and known limitations

Legend: **Implemented** (built and exercised by tests) · **Partial** · **Experimental** · **Planned** · **Blocked by footage** · **Needs manual review**

| area | status | detail |
|---|---|---|
| Ingest (zip/mp4/dir, safe extraction, sha256, dedupe, probe, immutable originals, versions) | Implemented | unit-tested |
| Hidden pre-roll trimming (edit lists) | Implemented | found in every uploaded clip |
| Browser variants (H.264 1080p, true-2160p only, 540p proxies) | Implemented | |
| Camera motion analysis | Implemented | apparent motion, not 3D pose |
| Character detection / pose | Partial | Lucia is often truncated in close over-shoulder shots; state `unknown` for most clips rather than guessed |
| Identity (Lucia / Zoey / Yolanda) | Needs manual review | colour signatures stored, names not assigned automatically |
| UI/subtitle detection in footage | Experimental | heuristic, confidence 0.4 |
| Clip location inside recordings | Implemented | 37 clips located; take-2 not found (different recording) |
| Discovery of unextracted footage | Implemented | opening cinematic, 598 s gap, Zoey & Yolanda conversations recovered |
| Transition graph + scoring | Implemented | seams measured in-browser by the gameplay test |
| Engine (separate state dimensions, buffering, fallbacks, preloading) | Implemented | unit + e2e tested |
| On-screen Xbox / PS5 controllers, gamepads, keyboard | Implemented | touch drag tested in emulated mobile Chrome; real-device testing still needed |
| Settings, pause (exact resume), loading (real bytes), downloads, rotate screen | Implemented | |
| Streaming / scene download / full library | Implemented | Cache Storage; browsers may evict it |
| Asset browser, compare, timeline, coverage dashboard, reviews, versions | Implemented | static site: reviews export as JSON for `review import` |
| Human approvals | Needs manual review | none yet, so **verified coverage is 0 %** by definition |
| Audio pipeline | Blocked by footage | **no uploaded file has an audio track** (ffprobe). Mixer layers, autoplay unlock and persistent ambience exist; UI sounds are synthesised. Footage audio extraction/classification code is not written yet because there is nothing to test it on |
| Idle footage at the control framing, camera left/right/up holds | Blocked by footage | engine holds the last frame |
| Camera left → centre at the window, look down from centre, up-left, down-right | Blocked by footage | reported as unsupported |
| Backward / strafing / running inside the cell | Blocked by footage | |
| Yolanda take 2 | Blocked by footage | needs a bridge clip from the main take |
| Trailer-style intro (flag / bird imagery) | Blocked by footage | not in the uploads; the real opening cinematic from the playthrough is used instead |
| Frame interpolation | Planned | setting present, Off, not implemented (see PERFORMANCE.md) |
| 60 fps presentation | n/a | most footage is 30 fps at source |
| GoFile retrieval | Dropped | per instruction; uploads used directly. `ingest.yml` accepts direct URLs |
| Database | Implemented (SQLite + JSON dump) | the DB lives in the pipeline environment; the committed `library/registry.json` is the durable copy |
