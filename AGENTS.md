# Start here (for AI agents and new contributors)

## The hair: a low wavy ponytail

**It is one folder: [`web/hair/`](web/hair/). Its [README](web/hair/README.md) is all you need to put the hair on a character.**

See it: https://matthewcodergamer.github.io/playback/hair/example.html (on a character) and https://matthewcodergamer.github.io/playback/lab/hair.html (to play with)

```js
import { addPonytail } from './hair/three.js';
const hair = await addPonytail(renderer, { head: headBone, chest: chestBone, center, width, forward, light });   // once
renderer.render(scene, camera); hair.render(camera, dt);                                                           // every frame
```

Plain WebGL 2 without three.js: `web/hair/ponytail.js`, same idea.

| What | Where |
|---|---|
| The hair, ready to use | `web/hair/` |
| The smallest complete example | `web/hair/example.html` |
| The page with the buttons, on a mannequin | `web/lab/hair.html`, `web/lab/hairlab.js` |
| The script that grows the hair: length, width, waves, tie, loose curls | `pipeline/hair/ponytail.py` |
| The movement read off the recording, and the tool that fits ours to it | `pipeline/hair/hallway.json`, `pipeline/hair/fit.py`, `pipeline/hair/fit.c` |

### Change it

| To change | Do this |
|---|---|
| Length, width, waves | `LEN`, `RX`, `lam` and `am` in `ponytail.py`, then `python3 pipeline/hair/ponytail.py` (10 seconds) |
| How it swings | `DEFAULTS` in `web/hair/hairsim.js`; check with `python3 pipeline/hair/fit.py` |
| Colour | `hair.S.dye`, or `DYES` in `hairlab.js` |

### Rules

- The recording decides. Measure it, then match it; do not invent a movement or a shape.
- The hair and the mannequin are made from numbers in this repository. Keep models, hair or textures taken from a game out of it.
- The car models and vehicles are Matthew's own. Keep them in this repository, alongside the hair and mannequin models, and do not add any taken from a game.
- `hairsim.js` and `fit.c` hold the same physics. Change both or neither.
- Look at the page after every change, from behind and from the side, standing and walking.

## The rest

- What the project is: [README.md](README.md). What does not work yet: [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).
- The 3D cell: `web/lab/window3d.html`, `web/lab/window3d.js`, built by `pipeline/recon3d/`.
- Publishing: a push to `main` puts `web/` on the website by itself. Keep `claude/playback-engine` on the same commit.
- Tests: `python -m pytest -q tests/unit`, `node --test web/tests/engine.test.mjs`, `python -m pytest -q tests/e2e`.
