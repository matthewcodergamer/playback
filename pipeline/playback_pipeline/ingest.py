"""Incremental ingestion: zip/dir/file -> checksum -> dedupe -> probe -> immutable original store -> registry.

Originals are copied to assets/originals/<sha[:2]>/<sha><ext> and never modified. Re-importing the same
bytes under another name only records the alias. Every run that adds anything creates a library version."""
import json, shutil, stat, time, zipfile
from pathlib import Path, PurePosixPath
from . import config, db, labels, media


class UnsafeArchive(Exception):
    pass


def safe_extract(zip_path, dest):
    """Extract only supported media, rejecting traversal, symlinks, absurd sizes and compression bombs."""
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    out, total = [], 0
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            p = PurePosixPath(info.filename)
            if p.is_absolute() or ".." in p.parts or "__MACOSX" in p.parts or p.name.startswith("._"):
                continue
            if stat.S_ISLNK(info.external_attr >> 16):
                raise UnsafeArchive(f"symlink member {info.filename}")
            ext = p.suffix.lower()
            if ext not in config.VIDEO_EXT | config.AUDIO_EXT:
                continue
            if info.file_size > config.MAX_ZIP_MEMBER_BYTES:
                raise UnsafeArchive(f"member too large {info.filename}")
            if info.compress_size and info.file_size / info.compress_size > config.MAX_ZIP_RATIO:
                raise UnsafeArchive(f"suspicious compression ratio {info.filename}")
            total += info.file_size
            if total > config.MAX_ZIP_TOTAL_BYTES:
                raise UnsafeArchive("archive exceeds total size limit")
            target = (dest / p.name)
            i = 1
            while target.exists():
                target = dest / f"{p.stem}__{i}{p.suffix}"; i += 1
            with z.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            out.append((target, f"{Path(zip_path).name}:{info.filename}", p.name))
    return out


def gather(paths, tmp):
    items = []
    for p in map(Path, paths):
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.suffix.lower() == ".zip":
                    items += safe_extract(f, Path(tmp) / f.stem)
                elif f.suffix.lower() in config.VIDEO_EXT | config.AUDIO_EXT:
                    items.append((f, str(f), f.name))
        elif p.suffix.lower() == ".zip":
            items += safe_extract(p, Path(tmp) / p.stem)
        elif p.suffix.lower() in config.VIDEO_EXT | config.AUDIO_EXT:
            items.append((p, str(p), p.name))
    return items


def next_version(con):
    r = con.execute("SELECT MAX(version) FROM library_versions").fetchone()[0]
    return (r or 0) + 1


def discrepancies(claim, info):
    d = []
    v = info.get("video") or {}
    if claim.get("resolution") and v.get("height") and claim["resolution"] != v["height"]:
        d.append({"field": "resolution", "claimed": claim["resolution"], "actual": v["height"]})
    if claim.get("fps") and v.get("fps") and abs(claim["fps"] - v["fps"]) > 1:
        d.append({"field": "fps", "claimed": claim["fps"], "actual": v["fps"]})
    if info.get("audio") is None:
        d.append({"field": "audio", "claimed": "expected", "actual": "no audio stream"})
    return d


def asset_id_for(sha, start=None, end=None):
    return f"pb_{sha[:10]}" if start is None else f"pb_{sha[:8]}_{int(start*1000):07d}_{int(end*1000):07d}"


def ingest(paths, note="", tmp=None):
    con = db.connect()
    tmp = Path(tmp or config.CACHE / "extract" / str(int(time.time())))
    items = gather(paths, tmp)
    version = next_version(con)
    added, dups = [], []
    with db.tx(con):
        for path, origin, name in items:
            sha = media.sha256(path)
            row = con.execute("SELECT all_names FROM sources WHERE sha256=?", (sha,)).fetchone()
            if row:
                names = json.loads(row["all_names"])
                if name not in names:
                    names.append(name)
                    con.execute("UPDATE sources SET all_names=? WHERE sha256=?", (json.dumps(names), sha))
                dups.append({"name": name, "sha256": sha, "origin": origin})
                continue
            info = media.probe(path)
            store = config.ORIGINALS / sha[:2] / f"{sha}{path.suffix.lower()}"
            store.parent.mkdir(parents=True, exist_ok=True)
            if not store.exists():
                shutil.copy2(path, store)
                store.chmod(0o444)
            kind = "audio" if not info.get("video") else ("recording" if info["duration"] >= config.RECORDING_MIN_SECONDS else "clip")
            con.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (sha, name, json.dumps([name]), origin, str(store.relative_to(config.ROOT)), info["bytes"],
                         json.dumps(info), kind, time.time(), version))
            added.append({"sha256": sha, "name": name, "kind": kind})
            db.log(con, "ingest", sha=sha, name=name, origin=origin)
        # names collected across duplicates are used when building assets
        for a in added:
            src = con.execute("SELECT * FROM sources WHERE sha256=?", (a["sha256"],)).fetchone()
            info = json.loads(src["probe"])
            names = json.loads(src["all_names"])
            claims = [labels.parse(n) for n in names]
            claim = claims[0]
            aid = asset_id_for(a["sha256"])
            actual = {"width": info["video"]["width"] if info["video"] else None,
                      "height": info["video"]["height"] if info["video"] else None,
                      "fps": info["video"]["fps"] if info["video"] else None, "duration": info["duration"],
                      "codec": info["video"]["codec"] if info["video"] else None, "audio": info["audio"]}
            con.execute("INSERT INTO assets(asset_id,source_sha,src_start,src_end,scene_id,character_id,claimed,actual,"
                        "discrepancies,kind,created,library_version,history) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (aid, a["sha256"], 0.0, info["duration"], claim["scene"], (claim["characters"] or [None])[0],
                         json.dumps(claims), json.dumps(actual), json.dumps(discrepancies(claim, info)), a["kind"],
                         time.time(), version, json.dumps([{"ts": time.time(), "op": "ingest", "version": version}])))
        if added or dups:
            con.execute("INSERT INTO library_versions VALUES(?,?,?,?,?)",
                        (version, time.time(), note, json.dumps(added), json.dumps(dups)))
    # refresh all_names-derived claims for pre-existing assets that gained aliases
    with db.tx(con):
        for d in dups:
            names = json.loads(con.execute("SELECT all_names FROM sources WHERE sha256=?", (d["sha256"],)).fetchone()[0])
            con.execute("UPDATE assets SET claimed=? WHERE source_sha=? AND parent_asset IS NULL",
                        (json.dumps([labels.parse(n) for n in names]), d["sha256"]))
    shutil.rmtree(tmp, ignore_errors=True)
    return {"version": version if (added or dups) else None, "added": added, "duplicates": dups}
