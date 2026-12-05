#!/usr/bin/env python3
"""GitHub rejects files over 100 MB, so large originals are stored as byte-exact 90 MB parts next to a
small JSON descriptor. `split` writes parts for any original over 95 MB; `restore` reassembles them and
verifies the SHA-256 (the filename) before the pipeline uses them. The full files are git-ignored."""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "assets" / "originals"
PART = 90 * 1024 * 1024
LIMIT = 95 * 1024 * 1024


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()


def split():
    for f in sorted(ORIG.rglob("*")):
        if not f.is_file() or ".part" in f.name or f.suffix == ".json" or f.stat().st_size <= LIMIT: continue
        desc = f.with_name(f.name + ".parts.json")
        if desc.exists(): continue
        parts = []
        with open(f, "rb") as src:
            i = 0
            while chunk := src.read(PART):
                p = f.with_name(f"{f.name}.part{i:03d}"); p.write_bytes(chunk); parts.append({"name": p.name, "bytes": len(chunk), "sha256": hashlib.sha256(chunk).hexdigest()}); i += 1
        desc.write_text(json.dumps({"file": f.name, "bytes": f.stat().st_size, "sha256": sha(f), "parts": parts}, indent=1))
        print("split", f.relative_to(ROOT), len(parts), "parts")


def restore():
    ok = True
    for d in sorted(ORIG.rglob("*.parts.json")):
        meta = json.loads(d.read_text()); out = d.with_name(meta["file"])
        if out.exists() and out.stat().st_size == meta["bytes"]: continue
        with open(out, "wb") as dst:
            for p in meta["parts"]: dst.write((d.parent / p["name"]).read_bytes())
        good = sha(out) == meta["sha256"]; ok &= good
        print("restored" if good else "SHA MISMATCH", out.relative_to(ROOT))
        out.chmod(0o444)
    return ok


if __name__ == "__main__":
    {"split": split, "restore": lambda: sys.exit(0 if restore() else 1)}[sys.argv[1]]()
