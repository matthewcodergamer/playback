# The window scene as a real 3D place

Builds `web/lab/w3d/` for the page `web/lab/window3d.html`. The main game does not use any of it; it only has a menu entry that opens the page.
Everything runs on a normal computer without a graphics card. Nothing is computed for players at run time and no outside service is used.

| layer | what it is | file |
|---|---|---|
| Modelled room | 176 parts built in Blender at positions measured in the recordings; textures pulled from the solved frames, the rest from matched materials and fitted light | `cell.bin`, `atlas.webp`, `share.webp` |
| Captured room | about 60,000 3D splats trained from the recordings with her masked out: bunk, blanket, pillows, shelf, tray | `detail.bin` |
| Lucia | 22 cut-outs with soft hair edges over an 80 degree sweep, each on a relief with measured depth; plain hem, trousers and arms below for views from further back | `f00..f21.webp`, `figure.bin`, `legs.bin` |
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

1 unit is about 10 cm: the window is 7.5 x 8.9 units.
