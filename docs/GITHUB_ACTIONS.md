# GitHub Actions

| workflow | trigger | what it does |
|---|---|---|
| `ci.yml` | every push / PR | JS syntax, Python compile, pipeline unit tests, engine unit tests; manifest + scene graph + media validation with SHA-256; real gameplay test in Chrome against the real footage (uploads screenshots and `transition_tests.json`); coverage table in the job summary |
| `pages.yml` | push to `main` | deploys `web/` to GitHub Pages (enable *Settings → Pages → Source: GitHub Actions* once) |
| `ingest.yml` | manual | downloads a direct URL (resumable, retried, optional SHA-256, optional auth header from the `MEDIA_AUTH_HEADER` secret), restores the registry, runs the incremental pipeline on CPU, validates and commits the new library version |

Code CI checks out without LFS, so it never downloads originals. Media processing is separate (ingest) and incremental:
existing assets are skipped by checksum. Hosted runners have no GPU; everything is CPU-based. For multi-hour
recordings, run the pipeline locally or on a self-hosted runner — the commands are identical.
