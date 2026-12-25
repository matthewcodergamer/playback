# Drive

Page: `web/drive/index.html` (main menu entry "Drive"). Everything runs in the browser from the files in that folder.

## Cars

- The page has two cars of its own, made from numbers in `kit.js`, so it works for everyone.
- "Add my cars" loads a **car pack**: one zip with `.glb` cars and, if wanted, a `sounds` folder. It is kept in that browser (IndexedDB) and never uploaded.
- Car packs are not part of this repository. Models and sounds taken from a game stay out of it (see `AGENTS.md`).
- A car file needs separate parts named `door_lf`, `door_rf`, `door_lr`, `door_rr`, `hood`, `trunk`, `bumper_f`, `bumper_r`, `mirror_l`, `mirror_r`, `steer`, `glass_*`, `wheel_lf` and so on. Whatever is missing simply does not come off.

## How it drives (`vehicle.js`, 120 steps a second)

- Each wheel is a ray down to the road with a spring, a damper and an anti-roll bar, so the body dives, squats and leans.
- Tyres grip by slip: spinning or locking the back wheels takes their sideways grip away, and that is the drift. The handbrake cuts it most.
- Steering narrows with speed. A little counter-steer is added so a slide can be held with a thumb.
- Dirt, grass, sand and wet patches each have their own grip.

## Damage (`car.js`, `game.js`)

- A hit pushes a small lattice of points inside the body, and the body, its collision shape and its loose parts follow it.
- Contacts draw scratches into a mask on the paint: clear coat first, then primer, then bare metal.
- Doors, hood, trunk, bumpers, mirrors and wheels have a strength. They hang first, then come off as real objects. Glass cracks, then breaks.
- A hurt engine steams, then smokes, and loses power.
- Paint is clean to begin with. Dust builds up only on dirt, mud only in wet dirt, and water washes both off.

## Controls

| | On-screen / pad | Keys |
|---|---|---|
| Gas, brake and reverse | Gas and brake pedals on a phone; RT, LT on a pad | W, S |
| Steer | Left stick | A, D |
| Handbrake | RB or A | Space |
| Look round | Right stick | Arrows |
| Get in or out | Y | F |
| Horn | X | H |
| Camera (behind, far, hood, inside) | View | V |
| Repair and flip back | B | Backspace |
| Headlights | D-pad up | |
| Pause | Menu | Esc |

## Graphics

Settings > Video Quality > Drive Graphics, or the menu on the page itself.

| | Low | Medium | High | Maximum |
|---|---|---|---|---|
| Meant for | older phones | iPhone 11 | computers | strong graphics cards |
| Shadow map | 1536 | 2048 | 4096 | 8192 |
| Live reflections on the paint | no | no | 128 px, one side a frame | 256 px, two sides a frame |
| Contact shadows | no | no | yes | yes |
| Edge smoothing | 2x | 4x | 4x | 8x |
| Traffic | 3 | 4 | 6 | 8 |

On Automatic the picture gets smaller when frames come late; the physics never changes.

## Not measured

- Speed on a real iPhone 11 has not been measured. Medium was chosen for it by its settings only.
- The recorded engine loops in a car pack were picked from their frequency charts, not by ear.

## Tests

`node --test web/tests/engine.test.mjs` (includes `drive.test.mjs`, the physics on its own) and `python -m pytest tests/e2e/test_drive.py` (the page, played through the on-screen controller).

Libraries in `web/drive/vendor/`: three.js r170 (MIT) and Rapier (Apache 2.0), licences alongside.
