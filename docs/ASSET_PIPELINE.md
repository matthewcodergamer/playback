# Asset pipeline

```
python -m playback_pipeline ingest <zip|mp4|dir> --note "..."   # verify, sha256, dedupe, probe, store original
python -m playback_pipeline variants                             # browser variants + stills (incremental)
python -m playback_pipeline analyze                              # camera/character/scene/overlay/boundary analysis
python -m playback_pipeline align                                # find clips inside long recordings
python -m playback_pipeline segment                              # shot list for recordings (candidates)
python -m playback_pipeline extract <recording> <start> <end> [--chunk 55] --label "..."
python -m playback_pipeline transitions                          # pairwise compatibility graph
python -m playback_pipeline export                               # manifest, coverage, registry dump, version snapshot
python -m playback_pipeline overlap / timeline                   # relate recordings, join multipart takes
python -m playback_pipeline discover                             # measured actions inside long recordings
python -m playback_pipeline extract-tl <part> <T0> <T1>          # cut from a timeline (best video + verified audio)
python -m playback_pipeline freelook                             # build the window free-look graph
python -m playback_pipeline review promote                       # cut approved discovered segments
python -m playback_pipeline run <paths...>                       # all of the above, incremental
python -m playback_pipeline db dump|restore|status · rollback <version> · review import <file>
```

## Storage layout
| path | content | in git |
|---|---|---|
| `assets/originals/<sha[:2]>/<sha>.<ext>` | immutable originals (read-only, content-addressed) | yes (plain git; LFS upload host was unreachable from the build environment) |
| `web/media/v1080/<id>.mp4` | H.264 1080p browser variant (2160p sources honestly downscaled) | yes |
| `web/media/v2160/<id>.mp4` | H.264 2160p, only when the source really is 2160p | yes |
| `web/media/p540/<id>.mp4` | 540p proxy of long recordings for the asset browser | yes |
| `web/thumbs/` | first/mid/last stills, contact sheets | yes |
| `web/data/manifest.json`, `coverage.json`, `analysis/<id>.json` | engine + browser data | yes |
| `assets/analysis/motion_tracking/<id>.json` | full per-frame tracking | yes |
| `library/registry.json` | full registry dump (backup / restore) | yes |
| `library/versions/vNNNN.manifest.json` | manifest snapshot per library version (rollback) | yes |
| `library/reviews.json` | human review decisions | yes |
| `library/transition_tests.json` | in-browser seam measurements | yes |
| `assets/cache/` | SQLite working DB, decode caches, models | no |

## Ingest rules
* ZIP extraction rejects path traversal, symlinks, oversize members and compression bombs; only video/audio is kept.
* Identical bytes are recorded once; later uploads under another name only add an alias (this caught 7 duplicates in v1,
  including files labelled `_4k` that are byte-identical to the `_1080p` file).
* Filenames become *claims*; measured metadata becomes *actual*. Disagreements (resolution, fps, missing audio) are stored
  and shown in the browser. Nothing is auto-approved.
* Every ingest that adds anything creates a library version; old versions and approvals are untouched.

## The hidden pre-roll problem (found in v1)
The uploaded clips were stream-copied from a YouTube AV1 download. Each file still contains the whole GOP before the
cut point, hidden behind an MP4 edit list (e.g. a "1 s" file holds 6 s of frames). Browsers honour the edit list, but
ffmpeg's AV1 path emitted every frame. `mp4edit.py` + `media.window_filter` measure the hidden frames
(coded packets − presented frames) and trim frame-exactly to the presented window, so processed clips show exactly
what the source file presents. The native ffmpeg AV1 decoder also asserts on these files; libdav1d is used.

## Processing history
Every variant stores its transform (codec, CRF, GOP, scaling, trim window, decoder) and every asset an operation
history. No speed changes, crops or frame-rate changes are made.

## Large originals
Files over 95 MB are stored as byte-exact 90 MB parts (`<sha>.<ext>.partNNN` + `.parts.json`); `python scripts/originals.py restore` reassembles and verifies them. GitHub refuses single files over 100 MB.
