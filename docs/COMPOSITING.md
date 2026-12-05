# Hybrid compositing: the living-world idle

While Lucia stands at the cell window, the room and the yard outside keep running on their own recorded loop
and Lucia idles on hers, so the idle no longer repeats as one block. It is pre-rendered offline for this one
stop scene and composited on the GPU at runtime. Full-video playback stays the engine; this replaces only the
idle at the window's centre framing, and only while the setting **Living-World Idle** is on.

## What failed first (kept for the record)

| Attempt | Result |
| --- | --- |
| v1: cut Lucia out per pixel, lay her over a rebuilt clean plate | Not convincing: she slid against the background (camera drift), the mask was semi-transparent, and the plate behind her was smeared |
| v2/v3: track the camera, re-project her, plate in a reference camera | Sliding fixed, but `u2net_human_seg` drops her torso on 25–45% of idle frames, and the room behind her torso is never revealed in the footage, so the plate had to be invented (16% of the frame) |
| Bigger matting models (BiRefNet, SAM) | Ran out of memory on this machine |

## The method that ships (v4, "zone")

1. **Camera track.** ORB features on the background (Lucia masked out), chained RANSAC homographies.
   The window idle clip drifts at most 13.7 px in the stretch used.
2. **Lucia zone.** Every position she takes, from the masks, filled down to the frame edge and grown by 36 px.
   It is fixed in one reference camera. Masks only shape this zone; no pixel of Lucia is ever matted, so torso
   dropouts don't matter.
3. **Two loops.**
   - The world loop is the original frames, closed by a 15-frame crossfade with the camera interpolated.
   - Lucia's loop is her original frames inside the zone (her and the real room behind her at that moment),
     also closed by a crossfade.
4. **Runtime** (`web/js/media/compositor.js`, WebGL2, one pass):
   - a pixel inside the zone comes from Lucia's frame, re-projected into the world frame's camera with that
     frame's homography;
   - a pixel outside the zone comes from the world frame;
   - a 28 px feather joins the two, and it only crosses background;
   - subtitles and letterbox rows always come from the world frame.
5. **Fallback.** If WebGL2, decoding or the download fails, the engine plays the plain recorded idle clip. The
   setting forces that too.

Nothing is invented: every pixel is a recorded pixel, moved by at most the measured camera drift.

## Measured (cmp_window_idle_01, source `pb_c8ab169df2`, the hub idle clip)

| Check | Value |
| --- | --- |
| Lucia pixels outside the zone, any frame | 0 |
| Invented pixels | 0 |
| Hold-out (same moment on both clocks) vs original, zone area | MAD 0.54 / 255 |
| Background mismatch across the feather (k ≠ t) | mean 3.9, worst p95 22 |
| World loop seam (reference camera) | MAD 5.2, crossfaded |
| Lucia loop crossfade, worst frame difference | MAD 10.6 |
| Chrome GPU output vs the offline math, same frames (e2e test) | MAD 2.7, p99 6.3 |
| Download | 3.0 MB world + 2.0 MB Lucia + matte |

Loops: world 3.23 s, Lucia 2.53 s. These lengths (97 and 76 frames) share no common factor, so the combined picture
repeats only every ~246 s.

## Second stop scene tried: pose fl20 (window take with pauses, upload 5)

Built from `pb_7aab55a907` 16.8–22.0 s (colour-graded like its browser copies). It **fails** the gate and the game
does not use it. The camera drifts 60 px even in the stillest 3.2 s, and Lucia's loop can't close cleanly:
the crossfade difference is 24 against a limit of 12, so a ghost would show at the wrap. The world-loop seam
scores 10.8 against a limit of 10. It is still shown on the results page as a failed attempt.

## Honest limits

- **Region on Lucia's clock.** About 30% of the picture runs on her clock: her, the wall behind her and the
  left part of the window. Yard figures there loop with her. Figures that cross the feather can look soft at the
  join.
- **Coverage.** This covers one framing (centre_wide at the window). Other stop scenes need their own stretch
  where the camera drift is under 30 px for at least 4 s.
- **Testing.** Headless Chrome renders WebGL in software (about 5 fps), so the e2e test checks correctness, not
  smoothness. Real GPUs upload two 1080p-class textures per frame, which mid-range phones handle.
- **Review.** Status is `auto_pending_review` until a human approves it.

Evidence:
- [compositing/cmp_window_idle_01_evidence.jpg](compositing/cmp_window_idle_01_evidence.jpg)
- [compositing/cmp_window_idle_01_preview.mp4](compositing/cmp_window_idle_01_preview.mp4) (14 s, both loops running)
- [screenshots/composite_gpu_vs_reference.jpg](screenshots/composite_gpu_vs_reference.jpg)

Rebuild with:

```
cd pipeline
PYTHONPATH=. python3 -c "from playback_pipeline import composite; composite.build('pb_c8ab169df2', 0.0, 6.0, 'cmp_window_idle_01', 'center_wide', {'window_look_right': 'pb_803b93c607'})"
```
