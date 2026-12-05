# Performance

## What the engine does
* Bounded Cache Storage (default 400 MB, LRU; offline downloads pinned), SHA-256 verified, version-aware purge.
* Streaming mode loads only the clips reachable from the starting beat; scene/full-library downloads show size and
  available storage first.
* 4-element video pool; likely next clips are decoded to their first frame before input arrives; switches happen on
  the first presented frame. Short GOP (0.5 s) H.264 for fast start.
* Variant choice uses `navigator.mediaCapabilities.decodingInfo`, display pixels, device memory and connection type.
  4K is offered only for clips recorded in 4K. Adaptive quality drops 2160p→1080p once if dropped frames exceed 12 %;
  it never oscillates.
* Precomputed analysis only: no inference runs in the browser.

## Measured (where and how)
Every session records input→first-new-frame latency, switch time, buffering events, presented fps (rVFC), dropped
frames, decoder errors, unsupported inputs. See the diagnostics overlay (View / F3) and the asset browser's
Diagnostics tab. CI numbers come from headless Chrome on a shared runner and are not device benchmarks.

## Source frame rates (measured)
Most uploaded clips are **30 fps** (filenames say 60). A few are 60 fps (intro, idle extension, take-2 clips).
The engine plays them at their native rate; it does not claim 60 fps for 30 fps footage.

## Frame interpolation
Not implemented. The setting exists but stays Off. A credible implementation needs a GPU optical-flow path (WebGPU)
benchmarked per device for latency, power and artefacts around the character and cuts; without that, blending
frames would only ghost the character. This is listed as Planned in KNOWN_LIMITATIONS.md.
