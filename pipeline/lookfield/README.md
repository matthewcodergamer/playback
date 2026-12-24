# Look field: how the window's free camera and the walk are built

Offline steps, in order. They share one work folder (`/tmp/f`; RIFE code and weights in `/tmp/rife`), written into the
scripts as fixed paths. The browser side is `web/js/media/lookfield.js`; its data is `web/look/*.bin` and `web/data/lookfield.json`.

Input: one unbroken take, `pb_ea42f7e807`, decoded at constant 30 fps to `ea540.rgb` (960x540) and `ea900.rgb` (1600x900):
`ffmpeg -c:v libdav1d -i <original> -fps_mode cfr -r 30 -vf scale=W:H -f rawvideo -pix_fmt rgb24 ...`
Both must use the same frame-rate flags or their frame numbers drift apart.

| step | what it does |
|---|---|
| `masks.py` | masks Lucia out, so her movement does not disturb the camera solve |
| `sfm.py`, `poses.py`, `geo.py`, `warp.py`, `wall.py` | camera position and yaw/pitch of every frame (pycolmap; 0.61 px reprojection error) |
| `hud4.py` | removes the recorded "Move the camera" help box from the frames that show it |
| `views.py` | picks the views: recorded frames where the take has them, RIFE 4.26 in-betweens where it does not |
| `mesh.py`, `prune.py` | triangles over yaw/pitch, a motion field per edge, removal of ghosted views |
| `lmask.py`, `dwell.py`, `life.py` | masks for Lucia and the yard; her idle motion and the yard's movement, measured from recordings of standing still |
| `idles.py`, `stills.py`, `rail2.py` | the standing spots on the walk (see below) and the walk's last part |
| `rail.py` | the walk, frames 736-1138 of the take, doubled to 60 fps with RIFE, plus a 16-frame bridge from the free camera |
| `pack.py` | writes the browser files |
| `rtest.py` | rebuilds recorded frames that were left out and compares them with the real ones |

## What is recorded and what is computed
- 214 views: 92 recorded frames, the others computed between recorded frames. Every frame drawn between views is a blend.
- Walk: every second frame is recorded, the ones between are computed; the first 16 frames are a computed bridge.
- Window idle: Lucia's motion comes from 5 s of recorded standing still, scaled to the strength measured with a fixed camera;
  the yard's movement comes from two recordings (centre, far left) and is turned to the current angle. The recorded yard is quiet.
- `table` and `zoey` spots: the recorded standing-still stretch itself, played at a wandering slower pace.
- `step1`-`step3` spots: one recorded frame, Lucia moved by her recorded idle motion, inmates moved by the frames around it.

## Limits
- Covered: yaw about -24 to +53 degrees, pitch about -23 to 0, up to +6 only at the far left. The recording never looks up
  between yaw -20 and -3, so the camera slides along that edge.
- Left-out frames rebuilt at 1.3-3.3 mean difference (0-255) in most places, 9 near the far-left lower corner.

## The cell (`pipeline/lookfield/cell/`)
The rest of the prison scene is joined from four uploaded playthroughs: the window take, playthrough 01 (`pb_503a965bcd`, Zoey,
Yolanda, bunks), playthrough 02 (`pb_be4f92d133`, the walk to the door, all recorded voices) and the 60 fps copy (`pb_577038a0cd`, the table).

| step | what it does |
|---|---|
| `takes.py`, `src.py` | decoded frames; takes out the recorded PlayStation prompts (the corner text is replaced from a clean moment, letters elsewhere are filled in) |
| `yaw.py`, `paths.py` | the two look-around strips (table, Yolanda) with motion fields and people masks |
| `cell.py` | every way as one 60 fps film; joins between playthroughs are 8-18 computed frames |
| `idles2.py` | the standing pictures |
| `subs.py`, `build.py` | lines the voices up by subtitle timing, writes the map, sound and `web/data/lookfield.json` |

The Zoey talk and "Alright, come on." have their recorded sound since 2026-12-23. No recording has sound for "Mars" and "Come to the door!": those play with subtitles only. Walking sound on the
Zoey/bunk side comes from the same walk in playthrough 02.
