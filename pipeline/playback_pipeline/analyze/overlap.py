"""Cross-recording timeline reconstruction.

For every pair of recordings (and multipart uploads) we map sampled frames of B onto A's timeline with the
same normalised-correlation matcher used for clips, then fit runs of consecutive matches into linear pieces
  t_A = offset + speed * t_B
Each piece tells us: identical content (speed 1, all frames match -> container/encode duplicate), overlap
between multipart uploads (shared range), retimed edits (speed != 1, e.g. a phone editor export), or no
relationship. Nothing is merged automatically; the result is recorded for the registry and the browser."""
import json, time
import numpy as np
from .. import config, db, media
from .align import norm, W, H

SAMPLE_FPS = 2.0


def index(sha, path, fps):
    cache = config.CACHE / "align" / f"{sha}_{W}x{H}_{fps}.npy"
    if cache.exists():
        return np.load(cache)
    fr = media.read_frames(path, W, H, gray=True, fps=fps)
    cache.parent.mkdir(parents=True, exist_ok=True); np.save(cache, fr)
    return fr


def map_onto(a_norm, a_fps, b_frames, b_fps):
    """For each sampled frame of B return (t_B, best t_A, correlation, margin over 2nd best outside +-1s)."""
    bn = norm(b_frames)
    out = []
    win = int(a_fps)
    for i in range(len(bn)):
        c = a_norm @ bn[i]
        j = int(np.argmax(c)); best = float(c[j])
        c2 = c.copy(); c2[max(0, j - win): j + win] = -1
        out.append((i / b_fps, j / a_fps, best, best - float(c2.max())))
    return out


def pieces(matches, min_corr=0.9, tol=0.25):
    """Greedy linear runs through confident matches."""
    pts = [(tb, ta) for tb, ta, c, m in matches if c >= min_corr and m > 0.02]
    runs, cur = [], []
    for p in pts:
        if len(cur) >= 2:
            (b0, a0), (b1, a1) = cur[0], cur[-1]
            speed = (a1 - a0) / (b1 - b0) if b1 > b0 else 1
            pred = a1 + speed * (p[0] - b1)
            if abs(pred - p[1]) > tol + 0.05 * (p[0] - b1):
                runs.append(cur); cur = []
        elif cur and (p[1] < cur[-1][1] - tol or p[1] - cur[-1][1] > 4 * (p[0] - cur[-1][0]) + tol):
            runs.append(cur); cur = []
        cur.append(p)
    if cur: runs.append(cur)
    out = []
    for r in runs:
        if len(r) < 3: continue
        b = np.array([x[0] for x in r]); a = np.array([x[1] for x in r])
        speed, off = np.polyfit(b, a, 1)
        out.append({"b0": round(float(b[0]), 2), "b1": round(float(b[-1]), 2), "a0": round(float(a[0]), 2), "a1": round(float(a[-1]), 2),
                    "speed": round(float(speed), 3), "offset": round(float(off), 3), "n": len(r)})
    return out


def solid(pcs, min_n=6, min_len=3.0):
    """Drop short / implausible runs (look-alike menus or static shots produce spurious 3-4 sample runs)."""
    return [p for p in pcs if p["n"] >= min_n and p["b1"] - p["b0"] >= min_len and 0.5 <= p["speed"] <= 2.5]


def classify(pcs, dur_a, dur_b, n_samples):
    pcs = solid(pcs)
    covered = sum(p["b1"] - p["b0"] for p in pcs)
    frac = covered / max(dur_b, 1e-6)
    if not pcs or frac < 0.05:
        return "unrelated"
    speeds = [p["speed"] for p in pcs]
    if len(pcs) == 1 and abs(speeds[0] - 1) < 0.01 and frac > 0.95 and abs(dur_a - dur_b) < 1.0:
        return "same_content"            # e.g. MKV vs MP4 export of one recording
    if all(abs(s - 1) < 0.02 for s in speeds) and len(pcs) == 1:
        return "overlap" if frac < 0.95 else "contained"
    if any(abs(s - 1) > 0.05 for s in speeds):
        return "retimed_edit"
    return "edited_subset"               # several speed-1 pieces = cuts/reordering


def run(only=None):
    con = db.connect()
    recs = con.execute("SELECT a.asset_id, s.sha256, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha "
                       "WHERE a.kind='recording' AND a.parent_asset IS NULL ORDER BY a.asset_id").fetchall()
    for A in recs:
        ia = json.loads(A["probe"]); fa = ia["video"]["fps"]
        a_norm = None
        for B in recs:
            if A["asset_id"] == B["asset_id"]: continue
            if only and A["asset_id"] not in only and B["asset_id"] not in only: continue
            ib = json.loads(B["probe"])
            old = con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='overlap'", (B["asset_id"],)).fetchone()
            data = json.loads(old[0]) if old else {}
            if A["asset_id"] in data: continue
            if a_norm is None:
                a_norm = norm(index(A["sha256"], config.ROOT / A["stored_path"], fa))
            if json.loads(B["probe"])["duration"] > ia["duration"] + 1 or (abs(json.loads(B["probe"])["duration"] - ia["duration"]) <= 1 and B["asset_id"] < A["asset_id"]):
                continue                     # map the shorter (or, if equal, later id) recording onto the other: one direction per pair
            cache = config.CACHE / "align" / f"{B['sha256']}_{W}x{H}_s{SAMPLE_FPS}.npy"
            if cache.exists(): bf = np.load(cache)
            else:
                bf = media.read_frames(config.ROOT / B["stored_path"], W, H, gray=True, fps=SAMPLE_FPS); np.save(cache, bf)
            m = map_onto(a_norm, fa, bf, SAMPLE_FPS)
            pcs = pieces(m)
            rel = classify(pcs, ia["duration"], ib["duration"], len(m))
            data[A["asset_id"]] = {"relation": rel, "pieces": solid(pcs), "weak_pieces": [p for p in pcs if p not in solid(pcs)], "samples": len(m),
                                   "matched_fraction": round(sum(1 for x in m if x[2] >= 0.9) / max(1, len(m)), 3)}
            with db.tx(con):
                con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (B["asset_id"], "overlap", "1", json.dumps(data), time.time()))
            print(f"overlap {B['asset_id']} onto {A['asset_id']}: {rel} pieces={len(pcs)} {pcs[:4]}", flush=True)
