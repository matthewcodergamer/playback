# The window scene as a real 3D place

Builds `web/lab/w3d/` for the page `web/lab/window3d.html`. The main game does not use any of it; it only has a menu entry that opens the page.
Everything runs on a normal computer without a graphics card. Nothing is computed for players at run time and no outside service is used.

| layer | what it is | file |
|---|---|---|
| Modelled room | 303 parts built in Blender at positions measured in the recordings; textures pulled from the solved frames, the rest from matched materials and fitted light | `cell.bin`, `atlas.webp`, `share.webp` |
| Captured room | 39,720 3D splats trained from the recordings with her masked out: the bunk, blanket, pillows, shelf and tray beside the window | `detail.bin` |
| Lucia at the window | 22 cut-outs with soft hair edges over an 80 degree sweep, each on a relief with measured depth, with the window's light on them | `f00..f21.webp`, `figure.bin` |
| Lucia in the room | the same head and hair without the window's light, on a clothed body: her shirt print, seams and folds from the recordings, weave, white undershirt, trousers, shoes; jointed and lit by the room | `g00..g21.webp`, `legs.bin`, `shirt.webp`, `weave.png`, `scene.json` (`rig`, `light`) |
| Movement | her walk as measured in the recordings, feet first | `web/lab/walk.js` |
| Sound | steps, two exchanges with subtitles, room tone, all cut from the cleanest recording | `sound.m4a`, `room.m4a`, `web/lab/sound.js` |
| Yard | living 3.2 s loop joined from three stretches, on a relief 9 to 170 units behind the glass | `yard.mp4`, `yard.bin` |
| Sun and air | one sun direction for shafts, dust and light share | in the page |

## Order
Work folder `/tmp/h/w`; the scripts keep their absolute work paths. Input: camera solve (`/tmp/f/sfm/out/0`), frames (`ea540.rgb`, `ea900.rgb`), people masks (`lucia.npz`).

1. `prep.py`, `window.py`, `mask3d.py`: depth for every frame fitted to the solved points, the window measured from several views, her mask closed.
2. `data.py`, `splat.cpp`: training data and the CPU splat trainer (`splat train` / `splat render`).
3. `frame3d.py`, `elev.py`, `pick.py`: room axes, front and top elevations, measuring single points.
4. `blender/cell.py` (pip package `bpy`), `blender/preview.py`, `blender/bake.py`: the model, a check from the recorded cameras, light in four parts.
5. `mkatlas.py`, `atlas.cpp`, `fit.py`: textures from the frames, light fitted, sheet finished.
6. `yard.py`, `ymos.py`, `yliv.py`, `yrel.py`: distance of the yard, its picture, the living loop, brightness.
7. `cut.py`: cut-outs. 8. `packw.py`: files for the browser.

## The whole cell (`room/`)
The first version only covered the window corner. `room/` holds the scripts that extended it to the whole cell, from the recording that walks through it. Work folder `/tmp/c`; it reads the results of the steps above.

1. `sfm2.py`: camera solve of 129 frames along the walk (all placed, 0.54 px). `align.py`, `align3.py`, `axes3.py`, `remap.py`: joins it to the window solve and turns both onto the true walls of the room.
2. `prep2.py`, `expo.py`: depth, people and subtitle masks, brightness per frame.
3. `data2.py`, `splat2.cpp`: captured layer of the walk (tried, not packed: the model looked better). `ref.py`, `see.py`, `ov.py`: side by side with the recording.
4. `meas.py`, `meas2.py`, `meas3.py`, `pk.py`, `plan.py`: positions of furniture, measured from the solved points.
5. `blender/cell.py` with `blender/kit.py`, `blender/bake.py`: the model and its light.
6. `mkatlas2.py`, `atlas.cpp`, `fuse.py`, `patch.py`, `fix1.py`, `fit2.py`: textures and light. `pack2.py`: files for the browser.

## Lucia in the room (`v3/`)
1. `track.py`, `gait.py`, `sil.py`: her joints in the walking take, then stride, sway, tilt, arm swing and outline.
2. `body4.py`, `pack5.py`: her clothed body. `shirt1.py`, `shirt2.py`: the print and seams. `folds.py`: the folds, lifted from one 4K frame. `her4.py`: head and hair without the window's light.
3. `inroom.py`, `fitroom.py`: where she stands in 263 recorded frames whose camera is known, and how wide and tall she is in all of them. `render_ours.py`, `ours_joints.py` measure our Lucia the same way.
4. `all.py`, `light.py`, `gain.py`, `solve.py`, `putlight.py`: the light on her. 94,000 points on her clothes in 142 frames, solved for light from six sides on an 11 by 9 grid over the room; one frame in five is kept out to check it.
5. `beside.py`: recorded and ours side by side. `game.py`, `cell3d.py`: the sounds.

Axes: x to the right along the window wall, y up, z from the glass into the room. 1 unit is about 9 cm.
