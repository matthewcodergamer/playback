"""Produce browser playback variants and stills for assets that do not have them yet (incremental).

* v1080: every clip, H.264. 2160p sources are honestly *downscaled* (recorded in transform history).
* v2160: only when the source really is 2160p. Never upscaled.
* p540:  long recordings get a 540p proxy for the asset browser; playable segments are cut separately.
"""
import json, subprocess, time
from pathlib import Path
from . import config, db, media


def _rel(p):
    return str(Path(p).relative_to(config.WEB))


def _add_variant(con, aid, label, path, transform):
    info = media.probe(path)
    v = info["video"]
    con.execute("INSERT OR REPLACE INTO variants VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (aid, label, _rel(path), v["width"], v["height"], v["fps"], info["duration"], "h264",
                 info["bytes"], media.sha256(path), json.dumps(transform)))


def stills(src, aid, duration):
    out = {}
    for tag, args in (("first", ["-ss", "0"]), ("mid", ["-ss", f"{duration/2:.3f}"]), ("last", ["-sseof", "-0.12"])):
        dst = config.WEB_THUMBS / f"{aid}_{tag}.jpg"
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([media.FFMPEG, "-nostdin", "-v", "error", "-y", *args, "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=480:-2", "-q:v", "4", str(dst)], check=True)
        out[tag] = _rel(dst)
    return out


def build(only=None, force=False):
    from .grade import load as load_grades
    grades = load_grades()
    con = db.connect()
    rows = con.execute("SELECT a.asset_id,a.kind,a.src_start,a.src_end,a.parent_asset,s.stored_path,s.probe FROM assets a "
                       "JOIN sources s ON s.sha256=a.source_sha").fetchall()
    done = []
    for r in rows:
        aid = r["asset_id"]
        if only and aid not in only: continue
        have = {x[0] for x in con.execute("SELECT label FROM variants WHERE asset_id=?", (aid,))}
        info = json.loads(r["probe"])
        src = config.ROOT / r["stored_path"]
        seg = r["parent_asset"] is not None
        ss, to = (r["src_start"], r["src_end"]) if seg else (None, None)
        grade = (grades.get(r["parent_asset"]) or grades.get(aid) or {}).get("filter")
        with db.tx(con):
            if r["kind"] == "recording" and not seg:
                tl = con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='timeline'", (aid,)).fetchone()
                if tl and max(json.loads(tl[0])["parts"], key=lambda p: (p["video_fps"], -p["offset"]))["asset"] != aid and "p540" not in have:
                    print("variants", aid, "skipped: secondary part of", json.loads(tl[0])["id"], flush=True); continue
                if force or "p540" not in have:
                    dst = config.WEB_MEDIA / "p540" / f"{aid}.mp4"
                    t = media.transcode(src, dst, info, height=540, crf=30, preset="veryfast", gop_seconds=1.0, grade=grade)
                    _add_variant(con, aid, "p540", dst, t)
                base = config.WEB_MEDIA / "p540" / f"{aid}.mp4"
            else:
                if force or "v1080" not in have:
                    dst = config.WEB_MEDIA / "v1080" / f"{aid}.mp4"
                    t = media.transcode(src, dst, info, height=1080, crf=(24 if seg and (to - ss) > 20 else 20), preset="medium", ss=ss, to=to, grade=grade)
                    _add_variant(con, aid, "v1080", dst, t)
                if info["video"]["height"] >= 2160 and (force or "v2160" not in have):
                    dst = config.WEB_MEDIA / "v2160" / f"{aid}.mp4"
                    t = media.transcode(src, dst, info, height=2160, crf=23, preset="fast", ss=ss, to=to)
                    _add_variant(con, aid, "v2160", dst, t)
                base = config.WEB_MEDIA / "v1080" / f"{aid}.mp4"
            dur = media.probe(base)["duration"]
            st = stills(base, aid, dur)
            con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (aid, "stills", "1", json.dumps(st), time.time()))
            hist = json.loads(con.execute("SELECT history FROM assets WHERE asset_id=?", (aid,)).fetchone()[0] or "[]")
            hist.append({"ts": time.time(), "op": "variants"})
            con.execute("UPDATE assets SET history=? WHERE asset_id=?", (json.dumps(hist), aid))
        done.append(aid)
        print("variants", aid, flush=True)
    return done
