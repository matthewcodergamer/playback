# Free look and multipart recordings (library v2–v3)

## What the new uploads turned out to be (measured)
| upload | what it is |
|---|---|
| `gta6_prologue_prison_full_playthrough_02.mp4` (840 s, AV1 **60 fps**, no audio) | second playthrough (Yolanda route) |
| `…playthrough_02.mkv` (840 s, AV1 29.97 fps, **real Opus audio**) | the **same take**, starting 143 s later and running 143 s past the MP4's end (frame-matched; small offset steps from dropped frames) |
| `YouCut_20261204_235128038.mp4` (111 s, H.264 30 fps) | a **third** take (flashback → window → Yolanda → corridor). Its AAC track is **silent** (phone-editor export) |
| 4 short clips (60 fps) | window / mission-trigger moments from playthrough 02 |
| `gamecontrols` 1–3, `gamedirections` (25–61 s, real audio) | separate takes that start at the window and swing the camera around before turning |

`analyze/overlap.py` maps every recording onto every other with the frame matcher; `analyze/timeline.py` joins parts
of one take into a master timeline (`tl_577038a0cd`: MP4 0–840 s @60 fps + MKV 143–984 s with audio). Different
playthroughs share the opening cinematic but are never merged (their gameplay does not match).
`extract-tl` cuts from the timeline: video from the highest-frame-rate part, audio from the part with real sound,
and **re-verifies sync per segment** by frame-matching the audio part's own video (start/end drift must be < 60 ms,
otherwise the audio is dropped and the segment is marked silent).

## Free-look graph (`freelook.py`, config `config/freelook/window.json`)
1. The window part of each control take is scanned at 10 fps; apparent camera motion is labelled per 0.4 s
   (LOOK_LEFT/RIGHT/UP/DOWN, diagonals, STILL).
2. Runs become segments (≤ 1.2 s pieces so a change of stick direction is answered quickly); pieces of one take join
   frame-exactly. v3: **50 segments** (23 idle, 27 camera moves), all with recorded audio.
3. Boundary frames of new pieces and of the existing window clips are clustered into camera poses (average linkage,
   corr ≥ 0.93; named poses never merge with each other). New footage attached itself to the existing `center_wide`,
   `right`, `center`, `left`, `up`, `up_right` poses, plus 16 intermediate poses.
4. Poses with no way on are joined to their closest pose that has outgoing moves (corr ≥ 0.85, recorded as
   conditional joins) so Lucia never ends up frozen with nothing to do.
5. Edges are written to `config/scenes/prologue_prison.freelook.json` (generated, pending review) and merged into the
   scene at export.

At runtime, if no edge starts at the exact current pose, the engine may use any clip with the requested action whose
**measured** join from the clip on screen is exact or strong (motion-matching fallback). It never uses weaker joins
to fake a response; instead the HUD lists what is available from here.

## Measured (Chrome gameplay test, `tests/e2e/test_freelook.py`)
16 stick inputs from the hub: 15 answered with footage, 1 had none (feedback shown, available moves listed); input→first
new frame 16–145 ms. Seams: 12 of 16 passed, 4 marked **review** (frame difference 31–39/255 — visible jumps between
takes). See `docs/COVERAGE_REPORT.md`.
