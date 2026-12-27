# Ponytail: ready-made 3D hair for any character

Real strands with real movement: up to 15,700 hairs, 52 locks that swing, open and lie on the shoulders. The hair type: thick dark brunette, wavy to curly, combed back to a small knot in the hollow of the neck, in thick soft clumps with thin see-through ends and fine loose hairs round the face, ears and nape that lift and flutter when the head moves. No build step and nothing to install. Copy this folder (`web/hair/`) into a project and use it.

**See it on a character:** https://matthewcodergamer.github.io/playback/hair/example.html (the whole code is in `example.html`)
**Play with it:** https://matthewcodergamer.github.io/playback/lab/hair.html

## In three.js

```js
import { addPonytail } from './hair/three.js';

// once, after the character has loaded, standing upright and looking ahead
const hair = await addPonytail(renderer, {
  head: model.getObjectByName('Head'),      // the head bone
  chest: model.getObjectByName('Spine2'),   // the bone the shoulders follow
  center: new THREE.Vector3(0, 1.68, .03),  // the middle of the skull, in world space
  width: .152,                              // the bare skull at its widest, without ears, in world units
  forward: new THREE.Vector3(0, 0, 1),      // where the face looks
  light: sun,                               // a DirectionalLight, or { direction, color }
  look: true,                               // optional: the soft glowing film look over the whole picture
});

// every frame, after the scene
renderer.render(scene, camera);
hair.render(camera, dt);                    // dt in seconds
```

Make the renderer with `antialias: true`. Behind an EffectComposer, draw the hair last, onto the canvas.

## In plain WebGL 2

```js
import { createPonytail } from './hair/ponytail.js';
const hair = await createPonytail(gl);
hair.bind({ head, chest, center, width, forward, up });   // once; head and chest are 4 x 4 world matrices, column by column
// every frame, after the character is drawn
hair.follow(head, chest);
hair.update(dt);
hair.draw({ view, projection, width, height, light: { direction, color, sky, ground } });
```

## The look: glow, haze, no flicker

`look.js` works over the finished picture, hair and everything else. It steadies thin hairs from one picture to the next so they do not shimmer, melts them a little into brush strokes, lets bright places glow, adds warm haze and grades it like film. In three.js pass `look: true`, or `look: { glow: .6, haze: .2, hazeColor: [.82, .62, .45] }`. In plain WebGL 2:

```js
import { createLook } from './hair/look.js';
const look = createLook(gl);
look.apply({ width, height, glow: .4, haze: .1 });   // last thing every frame
look.reset();                                        // after a cut
```

## Adjust it

| What | How |
|---|---|
| Colour | `hair.color = [r, g, b]` (linear). Dark brunette `[.034,.022,.0155]` (as it comes), brown `[.066,.032,.018]`, copper `[.180,.055,.018]`, honey `[.270,.150,.068]`, black `[.016,.013,.012]` |
| The scalp pokes through, or the hair floats | make `width` a little bigger or smaller, or move `center` |
| It sits crooked | `forward` and `up` must be right for the moment `bind` runs |
| After a cut or a teleport | `hair.settle()` |
| Wind | `hair.wind = [x, y, z]`, about 150 for a strong gust |
| Very different shoulders | `hair.shoulders([{ a:[0,-.36,.29], b:[1.55,-.92,.31], ra:.36, rb:.46 }, ...])`: capsules in hair units (skull middle 0, 1.62, -.45; bare skull 1.68 wide; the face looks towards -z). List both shoulders, the neck and the back |
| Weight and swing | `hair.settings`: every value is explained at the top of `hairsim.js` |
| Softer outline, thinner roots | `hair.settings.halo` (0 to .1: a loose, half see-through shell), `.fade` (`[part of the hair, length]` over which a root comes in), `.fine` (how thin the loose hairs are), `.blur` (edge of the light) |
| Lighter or richer | `hair.settings.top` (0 to 1: this share of the hairs that would be drawn), `.full` (`true`: all of them from any distance, four times over, finer and with rounder curls; for strong devices) |
| A page with its own light | `loadHair({ ..., own: { vertex, fragment } })` in `strands.js`, as `web/lab/tail.js` does for the cell |

## How it stays fast

It does all of this by itself:

- Only 53 guide strands have physics; the graphics chip hangs all other hairs on them.
- A smaller head on screen gets fewer, wider hairs with fewer points.
- When pictures take too long it draws less hair, samples the shadow less often and uses a smaller shadow map, step by step. When there is time again it goes back up. For a game locked to 30 pictures a second pass `fps: 30`.
- Collisions use one smooth shape for head and shoulders, never the character's triangles. Locks also keep clear of each other, and on the shoulder they slide off instead of sticking and snapping.
- Detail glides from one level to the next, so hairs do not pop in and out, and the shadow moves in whole steps, so it does not crawl.
- Every picture simulates exactly the time that has passed, so an uneven frame rate does not make the hair stutter.
- Hairs behind the head are left out. Out of the picture it costs almost nothing, and at rest the physics and the shadow stop.
- Shadows are worked out along each hair, not at every pixel.

`hair.stats` says what is drawn right now.

## Files

| File | What it is |
|---|---|
| `ponytail.js` | the way in for any WebGL 2 page |
| `three.js` | the way in for three.js |
| `strands.js` | drawing |
| `look.js` | the glowing film look, and the steadying against flicker |
| `hairsim.js` | movement |
| `hair.bin`, `hair.json` | the hairs (4.0 MB), written by `pipeline/hair/ponytail.py` |
| `example.html` | the smallest complete example |
