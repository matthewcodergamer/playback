# Hair

`ponytail.py` grows the hair and the plain mannequin it is shown on. Everything is made here from numbers: no model, scan or texture is taken from anywhere. Where to find every part, and how to put the hair on a character: [web/hair/README.md](../../web/hair/README.md).

    python3 pipeline/hair/ponytail.py        # needs numpy, scipy, scikit-image; about 10 seconds

| File it writes | What it is |
|---|---|
| `web/hair/hair.bin`, `web/hair/hair.json` | 7,800 hairs of 34 points, 53 guides (one for the combed part, one for each of 52 locks), a distance grid of head and shoulders for collisions |
| `web/lab/w3d/stand.bin` | the mannequin |

Page: `web/lab/hair.html`. Take hold of the tail to pull it, drag beside it to turn the head. **Hallway walk** and **Window turn** play her measured head and shoulder movement; the hair itself is simulated live each time.

## What the recording shows

- **Shape at rest** (six moments, in widths of her head): the tail ends 1.58 below the tie, is 0.83 wide at most, narrow at the tie, rounded at the end.
- **Curls:** thin ribbons with their own S-waves, about one loose wave every 12 cm, starting just under the tie. Single curls float round the outside. From about halfway down the tail thins out: most strands end on the way, the rest hang as separate wisps with bigger curls, and the shirt shows between them.
- **Turn from the window:** the shoulders follow the head after about a tenth of a second. The tail swings out to 30 degrees and spreads to 1.1 head-widths, then settles at 20 degrees against her back.
- **Hallway walk:** while she looks left the tail lies over her right shoulder. When she looks ahead again the outer locks stay there for about half a second, so the tail opens like a fan, then they slide off and the whole tail swings across.

- **The knot:** small and thin, 0.18 head-widths wide, just under the ear lobes and tucked into the hollow of the neck: 1.02 to 1.09 head-widths below the top of the head.
- **Strands:** about a hundred thick, soft clumps that read as painted strokes, not single hairs; only ten or so reach the end, each with its own point.
- **Hair type:** dark brunette, loose waves that turn into curls towards the ends, a smooth combed-back top, fine baby hairs along the hairline, round the ears and at the nape.

## The movement

`web/hair/hairsim.js`. Every lock is a chain of 16 joints with weight, springiness and air drag. Neighbours keep apart, cling a little and rub. Hair grips on top of the shoulders and glides down her back. Each lock has its own drag, so they drift apart when they swing. A lock that moves broadside catches the air: it billows, its end lifts and it sinks back slowly. The fine hairs round the face have their own quick springs: they stay behind when the head goes, fly up and flutter back.

No force may hold a joint completely or fling it. With full grip on the shoulder a lock stuck, was pulled tight and snapped off, up to 30 mm in one picture; now at most 72% of the sliding is held back per step (`creep`), a joint's speed can change only so fast (`fling`), and the worst jump in a slow look round is about 5 mm.

One lesson worth keeping: every push between two joints needs its counter-push. An earlier version left it out, and the lower half of the tail folded up at every quick turn.

`python3 pipeline/hair/fit.py` compares it with the recording:

| Turn from the window, seconds | .27 | .37 | .47 | .57 | .67 | .87 | 1.27 |
|---|---|---|---|---|---|---|---|
| How far the tail swings out, recorded | 17° | 25° | 30° | 28° | 25° | 22° | 20° |
| Ours | 18° | 26° | 32° | 33° | 32° | 29° | 29° |
| How wide it spreads, recorded (units of 9 cm) | 1.90 | 1.72 | 1.27 | 1.05 | 1.00 | .95 | .90 |
| Ours | 1.42 | 1.41 | 1.35 | 1.09 | .94 | .76 | .78 |

| Hanging still: depth below the tie, in head-widths | .15 | .27 | .40 | .55 | .80 | 1.05 | 1.25 | 1.40 |
|---|---|---|---|---|---|---|---|---|
| Width, recorded | .45 | .68 | .76 | .79 | .83 | .83 | .75 | .57 |
| Ours | .44 | .58 | .70 | .76 | .70 | .59 | .45 | loose wisps |

On the hallway walk the outline is 0.26 units (2.3 cm) off on average. The recorded numbers were read off the pictures, so they are good to a few hundredths and a few degrees.

What still differs: at the start of the turn the tail opens to about three quarters of her width, it hangs about 9 degrees further from her back once it has settled, and fewer locks stay on the shoulder at 2.8 to 3.4 seconds of the walk.

Not measured: the frame rate on a real iPhone. The page draws fewer hairs, then fewer pixels, when it falls under 45 pictures a second.
