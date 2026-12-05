# Free look and multipart recordings (library v2–v3)

## What the new uploads turned out to be (measured)
| upload | what it is |
|---|---|
| `gta6_prologue_prison_full_playthrough_02.mp4` (840 s, AV1 **60 fps**, no audio) | second playthrough (Yolanda route) |
| `…playthrough_02.mkv` (840 s, AV1 29.97 fps, **real Opus audio**) | the **same take**, starting 143 s later and running 143 s past the MP4's end (frame-matched; small offset steps from dropped frames) |
| `YouCut_20261204_235128038.mp4` (111 s, H.264 30 fps) | a **third** take (flashback → window → Yolanda → corridor). Its AAC track is **silent** (phone-editor export) |
| 4 short clips (60 fps) | window / mission-trigger moments from playthrough 02 |
| `gamecontrols` 1–3, `gamedirections` (25–61 s, real audio) | separate takes that start at the window and swing the camera around before turning |
| `moregamedircetionscontrols_2.mkv` (134 s, 60 fps, quiet real audio; v4) | another full take: window 22.4–32.9 s (8 s still, then a look down and right), then the cell, Yolanda, corridor, rec room |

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
   frame-exactly. v4: **60 segments** (31 idle, 29 camera moves) from five takes, all with recorded audio.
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
Latest run (v4): 16 stick inputs, 10 answered with footage, the rest reported with the available moves listed. Seams: 9 passed, 2 marked **review** (visible jumps between takes). Since v4 the fallback only uses exact/strong joins, so fewer inputs are answered but jumps are rarer. See `docs/COVERAGE_REPORT.md`.

## v5 additions (videoofmoregamedirections.mkv)
* **Washed-out capture**: saturation 67 vs ~122 and contrast 41 vs 65 compared with the other takes. One fixed per-channel
  curve (histogram match of a still window frame to the same pose in a correctly graded take) is applied to this take's
  browser variants only; it is stored in `config/grades.json` and in every variant's transform. The original is untouched.
* Window section 10.0–22.9 s: 11 idle pieces (the pauses) and a look left.
* **Twitches are not looks**: a measured move whose start and end land on the same camera pose is used as an idle
  variation. The playtest showed one such 0.4 s twitch answering look up/down/diagonals with no real change.
* **Reversed camera moves (synthetic)**: each recorded pan, played backwards, becomes the opposite look between the same
  two poses. Audio is dropped, background motion runs backwards; they are labelled `synthetic`, pending review, excluded
  from coverage, and can be turned off in Settings → Video Quality → Reversed Camera Moves. Reason: every take pans one
  way through most angles, so without them the playtest got stuck at angles where only one direction existed.
* Turning away from the window is allowed from every window angle (a camera cut from off-centre angles, measured ~35/255).

## Hands-on playtest (`tests/playtest/playtest.py` → `docs/playtest/`)
Drives the game like a player (keyboard on desktop, real multi-touch on a phone viewport) and saves before / just-after /
settled frames for every input with the result, seam difference and latency. Latest run: every left/right look input
answered, up/down only where up/down footage exists, walking at the window has no footage (only the turn), notices show
the moves available from the current angle.
