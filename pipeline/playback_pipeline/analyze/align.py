"""Temporal alignment: find where each clip sits inside long recordings (exact source timestamps).

Recordings and clips are decoded to 64x36 grey at the recording's frame rate; every frame is normalised
(zero mean / unit variance) so exposure differences matter less. For each clip, a handful of frames are
correlated against every recording offset; a match must be consistent across all sampled frames."""
import json, time
import numpy as np
from .. import config, db, media

W, H = 64, 36


def norm(frames):
    f = frames.reshape(len(frames), -1).astype(np.float32)
    f -= f.mean(1, keepdims=True)
    f /= f.std(1, keepdims=True) + 1e-3
    return f / np.sqrt(f.shape[1])


def recording_index(con, sha, path, fps):
    cache = config.CACHE / "align" / f"{sha}_{W}x{H}_{fps}.npy"
    if cache.exists():
        return np.load(cache)
    fr = media.read_frames(path, W, H, gray=True, fps=fps)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, fr)
    return fr


def match(rec_n, clip_frames, fps, k=7):
    m = len(clip_frames)
    idx = np.linspace(0, m - 1, min(k, m)).astype(int)
    c = norm(clip_frames[idx])
    n = len(rec_n) - (m - 1)
    if n <= 0:
        return None
    score = np.zeros(n, np.float32)
    per = []
    for j, ci in enumerate(idx):
        corr = rec_n[ci: ci + n] @ c[j]
        per.append(corr); score += corr
    score /= len(idx)
    o = int(np.argmax(score))
    worst = float(min(p[o] for p in per))
    second = float(np.max(np.concatenate([score[: max(0, o - int(fps))], score[o + int(fps):]]))) if n > 2 * fps else 0
    return {"offset_frame": o, "start": round(o / fps, 3), "end": round((o + m) / fps, 3), "score": round(float(score[o]), 4),
            "worst_frame": round(worst, 4), "runner_up": round(second, 4)}


def segments_known(con):
    """Segments cut from a recording have exact, known source times (no matching needed)."""
    with db.tx(con):
        for r in con.execute("SELECT asset_id, parent_asset, src_start, src_end FROM assets WHERE kind='segment'").fetchall():
            data = {r["parent_asset"]: {"start": r["src_start"], "end": r["src_end"], "score": 1.0, "status": "matched", "method": "extracted",
                                        "recording": r["parent_asset"]}}
            con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (r["asset_id"], "alignment", "1", json.dumps(data), time.time()))


def run():
    con = db.connect()
    segments_known(con)
    recs = con.execute("SELECT a.asset_id, s.sha256, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha "
                       "WHERE a.kind='recording' AND a.parent_asset IS NULL").fetchall()
    clips = con.execute("SELECT a.asset_id, v.path FROM assets a JOIN variants v ON v.asset_id=a.asset_id AND v.label='v1080' "
                        "WHERE a.kind='clip'").fetchall()
    for rec in recs:
        info = json.loads(rec["probe"]); fps = info["video"]["fps"]
        rec_n = norm(recording_index(con, rec["sha256"], config.ROOT / rec["stored_path"], fps))
        for c in clips:
            cf = media.read_frames(config.WEB / c["path"], W, H, gray=True, fps=fps)
            r = match(rec_n, cf, fps)
            if not r: continue
            r["recording"] = rec["asset_id"]
            r["status"] = ("matched" if r["score"] > 0.9 and r["worst_frame"] > 0.8 and r["score"] - r["runner_up"] > 0.03
                           else "weak" if r["score"] > 0.75 else "not_found")
            with db.tx(con):
                old = con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='alignment'", (c["asset_id"],)).fetchone()
                data = json.loads(old[0]) if old else {}
                data[rec["asset_id"]] = r
                con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (c["asset_id"], "alignment", "1", json.dumps(data), time.time()))
            print("align", c["asset_id"], r["status"], r["start"], r["end"], r["score"], flush=True)
