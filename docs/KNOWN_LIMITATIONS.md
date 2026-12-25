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
| Recorded game audio | Partial | Real audio arrived in v2–v3 (playthrough-02 MKV, the four control takes). Segments carry it (AAC), sync re-verified per segment, played through a 'Game Audio' layer with 12 ms anti-click ramps. Clips from silent sources (playthrough 01, YouCut) stay silent, so sound drops out when they play. No speech/music/footstep classification yet (single mixed track, no stems) |
| Reversed camera moves | Experimental (synthetic, labelled) | 30 time-reversed pans fill opposite directions; no audio; background runs backwards; toggle in Settings; never counted as coverage |
| Colour-grade correction | Implemented (recorded transform) | one take captured washed-out is curve-matched for playback only |
| The 3D cell as a scene (`web/lab/window3d.html`) | Implemented + tested | cellmates, officer, curtain, tap, door, corridor and gate; ends at the gate. Lines are text only, no voices. Sounds are built in the page, not cut from the recordings. Tested in emulated mobile Chrome, not on a real phone |
| Free look at the window | Implemented (pending review) | 50 generated segments, 22 poses; 15/16 stick inputs answered in the test; 4/16 seams flagged for review. See FREELOOK.md |
| Multipart / overlapping uploads | Implemented | frame-matched timelines; piecewise offsets; audio from the part that has it |
| Discovery in long recordings | Implemented (measurements, pending review) | 520 detected segments across 4 recordings; approve/reject in Asset browser → Segments; `review promote` cuts approved ones |
| Mobile controls | Implemented + tested | root causes fixed: D-pad 'down' class clash, sub-frame taps lost, phantom non-standard gamepad axes, tap-anywhere skip, per-control multi-pointer tracking, unbound buttons now give feedback; 11 real multi-touch tests at 6 screen sizes |
| Walking backward / sideways at the window, in the cell | Blocked by footage | the uploads contain forward walking and camera moves only; discovery found 'backward' only as camera pull-back |
| Hosting size | Watch | web/media is ~680 MB; GitHub Pages allows 1 GB. The next large upload needs external media storage (e.g. Cloudflare R2) |
| Idle at some window poses | Blocked by footage | engine holds the last frame and lists available moves |
| Camera left → centre at the window, look down from centre, up-left, down-right | Blocked by footage | reported as unsupported |
| Backward / strafing / running inside the cell | Blocked by footage | |
| Yolanda take 2 | Blocked by footage | needs a bridge clip from the main take |
| Trailer-style intro (flag / bird imagery) | Blocked by footage | not in the uploads; the real opening cinematic from the playthrough is used instead |
| Frame interpolation | Planned | setting present, Off, not implemented (see PERFORMANCE.md) |
| 60 fps presentation | n/a | most footage is 30 fps at source |
| GoFile retrieval | Dropped | per instruction; uploads used directly. `ingest.yml` accepts direct URLs |
| Database | Implemented (SQLite + JSON dump) | the DB lives in the pipeline environment; the committed `library/registry.json` is the durable copy |
