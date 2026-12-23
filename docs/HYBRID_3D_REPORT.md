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

# Result of the first experiment: the prison window (2026-12-23)

Page: `web/lab/window3d.html` (menu entry "Explore the Cell"). Build tools: `pipeline/recon3d/`.

## What was tested, and how it came out

| question | result |
|---|---|
| Can the scene be rendered on its own? | Yes. The page draws it from any position in the cell; no recorded picture is shown as a whole. |
| Is it real depth? | Yes. With the camera moved 3 units to the side, objects shift as their distance predicts: bunk post 55.8 px predicted, 55 measured; wall photo 35.8 / 38; drawing 30.2 / 29; bottle -43.8 / -44 (`test_things_move_by_their_distance`). |
| Holes? | None in 86 random positions and directions inside the cell (`test_no_hole_anywhere_a_player_can_stand`). |
| Close to the recording? | From four recorded camera positions the average difference is 8.7 to 11.5 of 255 (`test_close_to_the_recorded_picture`). |
| Captured room, frames kept out of the training | 34.5 dB on average (14 frames, her and the window left out). |
| Depth | 0.9 % median error on solved points that were not used for the fit in the first run. |
| Download | about 6 MB. |

## Honest limits

* **The phone is not measured.** Tests run in Chrome with software rendering. The page lowers its picture size by itself when the frame rate drops.
* **Light.** The sun direction (42 degrees to the right, 19 up) was chosen from the lit strip on the frame and the light on her hair; a free search was not decisive (it gave a broad range). The three-light model explains only a small part of the pattern on the walls (average error 0.060 against 0.064 with plain material colours), so visible surfaces take their light from the recording and the model only fills the rest.
* **Lucia** exists from behind only, over about 80 degrees. From the side or the front she fades out. Splats of her were tried and rejected: she moves, and hair and shoulders came out ragged (21.7 dB). Her lower body is a plain stand-in.
* **Invented parts:** back wall, side walls, ceiling, door, lamps, the far sides of the bunks, and the place of the table. The recordings used here never show them.
* **The other inmate** at the edge of the bunk is part of the captured room and does not move.
* The yard is a relief, not a place to walk into.
