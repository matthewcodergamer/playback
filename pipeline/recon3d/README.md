# The window scene as a real 3D place

Builds `web/lab/w3d/` for the page `web/lab/window3d.html`. The main game does not use any of it; it only has a menu entry that opens the page.
Everything runs on a normal computer without a graphics card. Nothing is computed for players at run time and no outside service is used.

| layer | what it is | file |
|---|---|---|
| Modelled room | 303 parts built in Blender at positions measured in the recordings; textures and shapes now come from `v4/` | `cell.bin`, `sheet0.webp`, `sheet1.webp`, `view.webp` |
| Captured room | 39,720 3D splats trained from the recordings with her masked out: the bunk, blanket, pillows, shelf and tray beside the window | `detail.bin` |
| Her | a skinned, animated model of our own, dressed by `character.py`. The model has no brows or lashes: `brows.py` grows them hair by hair, matched to close-up pictures of the eyes but set on her own brow bone for a resting face, makes the iris smaller and dark brown, and evens out the face's shading across its texture seams. Her lids stay as they came. `skin.py` (with `skin.c`) makes her skin: colour with uneven red and brown, the model's bump map, how open every place is to the room, how oily it is, and a fine patch of pores. `suit.py` cuts the inmate suit after the clips and `letters.py` draws its stencilled words; `web/lab/cloth.js` hangs it as real cloth, `web/lab/suit.js` draws weave, seams and stitches from the pattern, `web/lab/skin.js` holds the light and shadow that skin, eyes and cloth share. `probes.py` bakes the light of the room itself (`light.bin`). All 22 of its movements are kept as they came; `web/lab/her.js` mixes them (idles, then slow walk to jog by speed, then any one movement picked by name) and holds her standing foot on the floor | `her.bin`, `her.json`, `her_00.bin` to `her_21.bin`, `her_face.webp`, `her_relief.webp`, `her_pores.webp`, `her_iris.webp`, `her_hair.bin`, `her_suit.bin`, `her_words.webp`, `light.bin` |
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

`character.py model.glb` builds her from a rigged model (the model file itself is not kept here). The `f??.webp`, `figure.bin`
and `legs.bin` cut-outs from steps 7 and 8 are no longer loaded by the page.

Playing: left control (or left stick of a controller) moves her: a little is a slow walk, all the way a walk, one tap (or stick click) and push a run,
two a sprint. Right control looks. The camera's place behind her was measured in the recorded walk: 11 to 12.5 units back, her head 27 to 33 % across the
picture and 37 to 41 % down. The page with `?tools` in its address also shows the free camera, the list of all her movements, the layers and the animation mix.

Her hair is the ponytail of `web/hair/`. `hairfit.py` seats it on her skull and writes `her_fit.bin` (the distance to her own head, neck and dressed shoulders); `web/lab/tail.js` presses the
combed hairs on to her with it, tucks the knot in at her nape with a strand of her own hair wound round it, gives the tail the tighter curls of the clips, loosens the rest (`messy`: hairs that wander and cross, slack towards the knot, broken ones that stand off, a few locks over the forehead), and lights the hair with the same sun, lamps, window and walls as her skin and suit; each throws its shadow on the other, and all of her on the room. `?hair=0` leaves it out.

Her movement uses her own clips only, no others are made. `web/lab/her.js` mixes them by speed, and lays her weight over the mixture: she tips into a start, back a little into a stop, leans into a
bend, and her head turns first, then the shoulders, then the rest. After a run her alert idle comes in for a moment.

## The whole cell (`room/`)
The first version only covered the window corner. `room/` holds the scripts that extended it to the whole cell, from the recording that walks through it. Work folder `/tmp/c`; it reads the results of the steps above.

1. `sfm2.py`: camera solve of 129 frames along the walk (all placed, 0.54 px). `align.py`, `align3.py`, `axes3.py`, `remap.py`: joins it to the window solve and turns both onto the true walls of the room.
2. `prep2.py`, `expo.py`: depth, people and subtitle masks, brightness per frame.
3. `data2.py`, `splat2.cpp`: captured layer of the walk (tried, not packed: the model looked better). `ref.py`, `see.py`, `ov.py`: side by side with the recording.
4. `meas.py`, `meas2.py`, `meas3.py`, `pk.py`, `plan.py`: positions of furniture, measured from the solved points.
5. `blender/cell.py` with `blender/kit.py`, `blender/bake.py`: the model and its light.
6. `mkatlas2.py`, `atlas.cpp`, `fuse.py`, `patch.py`, `fix1.py`, `fit2.py`: textures and light. `pack2.py`: files for the browser.

Axes: x to the right along the window wall, y up, z from the glass into the room. 1 unit is about 9 cm.

The page's last pass deepens the darks of the room (`post` in `window3d.js`); her colours are measured from the clips as they appear on screen, so `show()` in `web/lab/skin.js` takes that pass out of them beforehand.
If the pass changes, `before()` there and `undo()` in `v4/corner.py` must follow it.

Quality: `web/lab/quality.js` holds four levels and Auto (the button at the top right; `?q=low|medium|high|ultra` in the address forces one). Ultra draws everything: full resolution, all hairs four times over, 2048-dot shadow
pictures whose edges are sharp where things touch, pores and beads of sweat from further away. Tests and pictures (`?shot`) use High unless told otherwise.

Colours of skin, hair and suit by the window follow stills of the recording: warm sun against neutral, slightly cool shade. Pictures from a phone are often in Display P3; convert them to sRGB before measuring.
Her sweat rises within seconds of a run and dries slowly (`sweat` in `window3d.js`, `beads` and `sweats` in `skin.js`).
