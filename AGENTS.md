# Start here (for AI agents and new contributors)

## The hair: a low wavy ponytail

**See it:** https://matthewcodergamer.github.io/playback/lab/hair.html
**Read next:** [pipeline/hair/README.md](pipeline/hair/README.md)

| What | Where |
|---|---|
| The hair itself: 9,816 hairs, 52 locks, collision shape of head and shoulders | `web/lab/w3d/hair.bin`, `web/lab/w3d/hair.json` |
| The plain mannequin it is shown on | `web/lab/w3d/stand.bin` |
| Drawing it (WebGL 2) | `web/lab/strands.js` |
| Its movement: weight, swing, lying on the shoulders. Settings: `DEFAULTS` | `web/lab/hairsim.js` |
| The page with the buttons | `web/lab/hair.html`, `web/lab/hairlab.js` |
| The script that grows it: length, width, waves, tie, loose curls | `pipeline/hair/ponytail.py` |
| The movement read off the recording, and the tool that fits ours to it | `pipeline/hair/hallway.json`, `pipeline/hair/fit.py`, `pipeline/hair/fit.c` |

### Put it on a character

```js
import { loadHair } from './strands.js';
const hair = await loadHair({ gl, prog, CAM, get });   // gl: WebGL 2; prog, CAM and get as in hairlab.js
// every frame
hair.H.r = headRotation;  hair.H.o = headOffset;       // head bone: rotation as three rows, then where it is
hair.B.r = chestRotation; hair.B.o = chestOffset;      // chest bone: this is what the tail lies on
hair.move(dt);                                         // seconds since the last picture
hair.shadow(lightDirection, drawBodyIntoShadow);       // then draw the body, then hair.draw(...): see draw() in hairlab.js
```

- One unit is 9 cm. The head looks towards -z, y is up. Skull centre (0, 1.60, -0.42), tie (0, 0.52, 0.70).
- After a cut or a jump call `hair.settle()`, or the tail whips across the picture.
- Another head or other shoulders: change `head()` and `bust()` in `ponytail.py` to its shape and run the script again. The tail then lies on the new shoulders.

### Change it

| To change | Do this |
|---|---|
| Length, width, waves | `LEN`, `RX`, `lam` and `am` in `ponytail.py`, then `python3 pipeline/hair/ponytail.py` (10 seconds) |
| How it swings | `DEFAULTS` in `hairsim.js`; check with `python3 pipeline/hair/fit.py` |
| Colour | `hair.S.dye`, or `DYES` in `hairlab.js` |

### Rules

- The recording decides. Measure it, then match it; do not invent a movement or a shape.
- The hair and the mannequin are made from numbers in this repository. Keep models, hair or textures taken from a game out of it.
- `hairsim.js` and `fit.c` hold the same physics. Change both or neither.
- Look at the page after every change, from behind and from the side, standing and walking.

## The rest

- What the project is: [README.md](README.md). What does not work yet: [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).
- The 3D cell: `web/lab/window3d.html`, `web/lab/window3d.js`, built by `pipeline/recon3d/`.
- Publishing: a push to `main` puts `web/` on the website by itself. Keep `claude/playback-engine` on the same commit.
- Tests: `python -m pytest -q tests/unit`, `node --test web/tests/engine.test.mjs`, `python -m pytest -q tests/e2e`.
