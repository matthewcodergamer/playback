# Hybrid 3D reconstruction: inspection report

Written before any 3D code. Numbers marked *measured* were measured in this repository or on the development machine
(2 CPU cores, 7 GB memory, no graphics card). Everything else is an estimate and says so.

## 1. Existing rendering architecture

| Layer | File | What it does |
|---|---|---|
| Scene logic | `web/js/engine/engine.js` | beats, actions, choosing what plays, fallbacks |
| Video playback | `web/js/media/player.js` | pool of video elements, clean switches |
| Two-layer idle | `web/js/media/compositor.js` | WebGL2: Lucia's zone and the world on separate clocks |
| Free camera and walkable cell | `web/js/media/lookfield.js` | WebGL2: recorded views placed by measured camera angle, moved along motion fields and blended; places and ways for walking |
| Offline build | `pipeline/playback_pipeline`, `pipeline/lookfield` | cutting, scoring, camera solve, masks, in-between frames |

Everything runs in one WebGL2 canvas over video elements, with plain JavaScript modules and no framework. The current
free camera is **image based**: it can only show angles near recorded ones, and it has no geometry. It has no depth, so
nothing can be placed behind or in front of anything else.

Fallback chain today: free camera -> two-layer idle -> plain video. A 3D mode can be added in front of it without
touching the others.

## 2. Recordings and coverage

| Recording | Length | Useful for 3D |
|---|---|---|
| `pb_ea42f7e807` | 37 s, 1080p30 | **best**: one unbroken take, 80 deg left-right, 30 deg up-down around Lucia; camera already solved |
| `pb_53e703256e`, `pb_7aab55a907`, `pb_d489555736`, `pb_755243360d` | 25-134 s, 1080p60 | more window angles; different colour treatment, black bars in one |
| `pb_3b5f166c75` | 61 s | carries another channel's watermark: not used |
| `pb_503a965bcd`, `pb_be4f92d133`, `pb_577038a0cd` | about 14 min each | the rest of the cell from walking height, four different routes |

*Measured* on `pb_ea42f7e807`: 115 of 115 frames solved, 0.61 px error, 10,305 points. The camera moves 9.9 units while
the window wall is about 11.5 units away, so there is real parallax. Half of the points are seen from less than 6.3 deg
apart, a third from more than 10 deg apart. That is enough for walls, window, bunk and shelves; it is thin for small things.

**Never recorded:** the ceiling and floor at the window, the wall behind the camera, Lucia from the front at the window.
Nothing can be reconstructed there.

Moving parts: Lucia (sways all the time), her hair, the yard behind wavy glass, inmates on the bunks. Static: wall,
window frame, bunk frames, shelf, posters.

## 3. Best technologies for this footage

| Method | Verdict |
|---|---|
| Camera pose estimation (COLMAP) | works today, on the CPU |
| Monocular depth (Depth Anything V2 Small, Apache-2.0) | *measured* 1.1 s a frame on the CPU, clean result on these pictures; relative depth, needs fitting to the solved points |
| 3D Gaussian splatting | **chosen for the room**: photographic look, small files, plain WebGL2 can draw it. Normal trainers need an NVIDIA card. OpenSplat has a CPU mode but does not build here, and does not mask people; a small CPU trainer of our own fits better |
| Classic photogrammetry mesh | weak: flat painted walls and glass give few matches; result would look like a low-quality scan |
| NeRF-type methods | too slow to train on the CPU and to draw on a phone |
| Generative fill of unseen areas | possible, but it would be invented picture; not used unless you ask for it |
| Segmentation | u2net people masks already work here |
| Full 3D Lucia | not possible from this footage: only her back is seen, and she moves. A cut-out layer with depth is realistic |

## 4. Expected quality and limits

- Inside the recorded range: recognisably the same room, softer than the video. Posters and shelf items will blur.
- 5-10 deg or a short step outside it: usable. Further: holes and smears.
- Yard: a flat picture far away behind the window. The wavy glass cannot be rebuilt.
- Lucia: correct in place and size, turning into a flat card when seen from an angle she was not filmed at.
- It will **not** beat the video-based camera for picture quality. What it adds is real depth: free camera position, things
  passing in front of each other, and the option to place new objects.

## 5. Performance and storage

| | Free camera (live today) | 3D window (target) |
|---|---|---|
| Download | 30.6 MB *measured* | under 5 MB |
| Graphics memory | about 180 MB | under 40 MB |
| Work per frame | a few texture reads per pixel | sort and draw 60-150 thousand splats |

Phone budgets published for splat viewers are 1 million and more; this stays near a tenth of that. Reconstruction runs
offline (estimate: under an hour on this machine) and never on the player's device. No cloud GPU and no online AI is
needed to build or to play.

## Plan

1. Fitted depth for every solved frame; people removed.
2. CPU splat trainer with people masked out, tested on frames it has never seen.
3. Lucia as her own layer, yard as its own layer.
4. Viewer on its own page (`web/lab/window3d.html`) with free movement, layer switches and a side-by-side with the video.
5. Only after that is judged good: an optional mode in the game, with today's modes as fallback.

**Test for success:** the page renders the scene from camera positions that were never recorded, and rebuilt pictures are
compared with real frames that were kept out of training. Anything less will not be called a reconstruction.


---

# Result: the prison cell (2026-12-23)

Page: `web/lab/window3d.html` (menu entry "Explore the Cell"). Build tools: `pipeline/recon3d/`.
The first version covered the window corner. This one covers the whole cell: three bunks, the desk, the partition, the sink corner, the table with its stools, shelves, posters, towels, bags and the end window.

## What was tested, and how it came out

| question | result |
|---|---|
| Can the scene be rendered on its own? | Yes. The page draws it from any position in the cell; no recorded picture is shown as a whole. |
| Is it real depth? | Yes. With the camera moved to the side, objects shift as their distance predicts (pixels, predicted / measured): poster -16.5 / -16, cup -28.1 / -28, partition -68 / -71, stool -27.8 / -28, beach poster -18.2 / -18 (`test_things_move_by_their_distance`). |
| Holes? | None in 40 random positions and directions in the test, nor in 60 more tried by hand. |
| Close to the recording? | From eight recorded camera positions the average difference is 9.1 to 18.7 of 255 (`test_close_to_the_recorded_picture`). |
| Captured layer, frames kept out of the training | 34.5 dB in the window corner (used). 27.4 dB along the walk (not used, see below). |
| Camera solve of the walk | 129 of 129 frames placed, 0.54 px. |
| Depth | 1.7 % median error on solved points. |
| Lucia | sways as recorded (about 4 cm at the head) and turns her head without the shirt moving: change 32 to 42 on the head, 0.3 to 0.4 on the shirt. |
| Download | about 7 MB. |

## Honest limits

* **The phone is not measured.** Tests run in Chrome with software rendering. The page lowers its picture size by itself when the frame rate drops.
* **Light.** The sun was solved from three lit patches on the wall and the windows they come through: 29.1 degrees to the right, about 3.5 up. The light model explains little of the pattern on the walls (average error 0.068 against 0.079 with plain material colours), so visible surfaces take their light from the recording and the model only fills the rest.
* **Lucia** exists from behind only, over about 80 degrees. From the side or the front she fades out. Splats of her were tried and rejected: she moves, and hair and shoulders came out ragged (21.7 dB). Her lower body is a plain stand-in. When she turns her head is a choice of ours; the sway is measured. With one camera, motion towards and away from it can not be measured.
* **Invented parts:** ceiling, undersides, storage boxes, and every side of the furniture that no recording shows.
* **The other inmates** were removed on purpose, because they move. A part of one is still visible next to the bunk at the window.
* **The captured layer of the walk was dropped.** On the recorded frames themselves it measured closer (7.2 to 17.4 against 9.1 to 18.7 of 255), but a step to the side it turned into smears. The modelled room is clean from everywhere, so it carries the cell; the captured layer stays only in the corner at the window.
* **Colours of the bunk frames, table, stools, blankets, towels and the cup** are read off one clear frame of the recording and lit by the model. They are not the recorded surface itself.
* The yard is a relief, not a place to walk into.


---

# Lucia in the cell (2026-12-23, evening)

She now walks through the cell. MOVE moves her, LOOK goes round her, nothing moves on its own except her breathing, hair, cloth and the yard.

| question | how it was checked | result |
|---|---|---|
| Is she the right size? | Joints found in 263 recorded frames with a known camera, one body fitted to all of them, ours measured the same way in 49 places | height 1.00 of the recorded; shoulders and hips were 6 % too narrow and were widened. Shirt width in five places afterwards: 0.95 to 1.04 (`test_she_matches_the_recording`) |
| Is her shirt the right colour in the right light? | 94,000 points on her clothes in 142 frames | average miss of the red channel 38 before, 26 after, the same on frames kept out of the solving. In the five test places the middle colour of the shirt is within 20 of 255 |
| Does she walk like her? | Joints followed in 9 s of walking | 0.875 strides a second, sway, rise, tilt and arm swing taken from the measurement |
| Do her feet slide? | 19,000 played frames | a foot on the floor moves 0.0 (`test_feet_hold_the_floor_and_the_camera_keeps_out_of_things`) |
| Does the camera run into things? | same frames | never inside furniture or walls |
| Is the change from window to room visible? | picture by picture | no flash and no double outline (`test_leaving_the_window_has_no_jump`) |

What is recorded and what is not:

* **From the recordings:** head, hair and skin; the INMATE print, seams, folds; the colour of the cloth; the light; the rhythm of her walk; all sounds.
* **Ours:** the body under the clothes is a plain clothed shape made to her measurements. Folds beyond the middle of her back, the weave, trousers and shoes are made to match, not copied. How hair and shirt swing is a spring model tuned by eye to the recording.
* **Her face is not modelled.** She is seen from behind and from the side; from the front she fades out.
* The light on her is one average over many frames. The game changes its exposure all the time, so a single frame can be lighter or darker than ours.
* **Not measured on a real iPhone.** The page is about 13 MB to load.
