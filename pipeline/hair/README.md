# Hair

`ponytail.py` grows the hair and the plain mannequin it is shown on. Everything is made here from numbers: no model, scan or texture is taken from anywhere.

    python3 pipeline/hair/ponytail.py        # needs numpy, scipy, scikit-image; about 10 seconds

| File it writes (`web/lab/w3d/`) | What it is |
|---|---|
| `hair.bin`, `hair.json` | about 9,900 hairs of 34 points, 49 guide hairs, a distance grid of head and shoulders for collisions |
| `stand.bin` | the mannequin |

- Page: `web/lab/hair.html` (`hairlab.js`). Take hold of the tail to pull it, drag beside it to turn the head; Turn, Look over shoulder, Walk, Shake head, Wind, Light and five colours.
- Movement and drawing: `web/lab/strands.js`. `loadHair()` gives an object with `H` (the head's place: rotation as three rows, and an offset), `B` (the shoulders'), `move(dt)`, `shadow()` and `draw()`. To put the hair on a character, set `H` and `B` from its head and chest bones every frame.
- To fit another head: replace the shapes in part 1 of `ponytail.py` (`head`, `bust`) and the tie's place `K`.

## Movement, checked against a recording

The tail's lean behind the tie, in degrees, during one turn of the head from the window. The recorded column was read off the pictures by eye, so it is good to a few degrees.

| Seconds into the turn | .07 | .27 | .40 | .47 | .60 | .67 | .87 | 1.07 | 1.27 | 1.6 |
|---|---|---|---|---|---|---|---|---|---|---|
| Recorded | 0 | 17 | 24 | 27 | 26 | 26.5 | 22 | 20.5 | 22 | 20 |
| Ours | -1 | 14 | 22 | 22 | 19 | 19 | 20 | 20 | 20 | 20 |

It lags and settles like the recording, but swings about 5 degrees less far at the peak and comes back a little sooner.

Not measured: the frame rate on a real iPhone. The page draws fewer hairs, then fewer pixels, when it falls under 45 pictures a second.
