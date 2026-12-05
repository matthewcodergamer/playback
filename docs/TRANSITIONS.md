# Transitions

## Offline scoring (`transitions.py`)
For every ordered pair of clips (1,806 pairs in v1 before segments), the end of A is compared with the start of B:

| component | weight | measure |
|---|---|---|
| visual | 0.50 | SSIM of 64×36 boundary frames (0.6), HS-histogram correlation (0.25), dHash similarity (0.15) |
| luma | 0.08 | brightness continuity |
| camera | 0.17 | apparent camera velocity at A's end vs B's start |
| subject | 0.15 | player screen position / size / body yaw (only when tracked at both ends) |
| temporal | 0.10 | when both clips are located in the same recording: B.start − A.end |

Classes: `exact_continuation` (consecutive in the source, gap ≤ 70 ms, SSIM > 0.6), `strong`, `acceptable`,
`conditional`, `incompatible`. The recommended method is a hard cut for exact/strong, a frame-matched cut for acceptable,
and a short blend only for conditional pairs whose camera motion matches. Blends are never used to hide incompatible
footage; `Settings → Video Quality → Clip Transitions → Hard Cuts Only` disables them entirely.

## Runtime
The selector ranks the candidates of the chosen scene edge by the score from the clip on screen and avoids immediate
repeats of idles. Resolution-equivalent sources (same footage uploaded at 1080p and 4K: boundary SSIM ≥ 0.97, equal
duration) are grouped and play as one logical clip.

## Verification in the browser
At every switch the engine samples the outgoing frame and the first presented incoming frame (64×36) and records the
mean absolute difference (`seams` metric), plus switch time and input-to-frame latency. The Chrome gameplay test plays
the whole sequence and writes `library/transition_tests.json`; an edge is `pass` when the clip presented frames without
errors and, for edges predicted exact/strong, the seam difference is below 22/255. Larger differences are marked
`review` (a visible cut that a person should judge). Only `pass` counts toward "engine-tested" coverage, and only
engine-tested **and** human-approved counts as verified. Nothing is called seamless without this measurement.
