"""Automatic discovery of gameplay actions inside long recordings.

The recording is scanned at 10 fps (320x180 grey) in 60 s chunks. Per frame we take the dominant background
motion (camera estimator); per 0.5 s window we label:
  CAM_LOOK_LEFT/RIGHT/UP/DOWN (+diagonals)  apparent camera rotation
  MOVE_FORWARD / MOVE_BACKWARD              background expansion / contraction with little rotation
  MOVE_LATERAL                              horizontal translation with strong parallax (non-uniform flow)
  IDLE                                      little motion
  CUT                                       hard cut (histogram jump)
Consecutive equal windows merge into candidates >= 1 s. Labels are measurements of apparent motion, not
claims about what the player pressed; every candidate starts 'pending review'."""
import json, time
import cv2
import numpy as np
from .. import config, db, media
from . import camera

FPS = 10.0
WIN = 5            # frames per 0.5 s window
CHUNK = 60.0


def parallax(prev, cur):
    """Spread of horizontal flow across the frame (0 = uniform rotation, high = translation past near/far objects)."""
    flow = cv2.calcOpticalFlowFarneback(prev, cur, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    fx = flow[..., 0]
    cols = [np.median(fx[:, i:i + 40]) for i in range(0, fx.shape[1] - 40, 40)]
    return float(np.std(cols) / (abs(np.mean(cols)) + 0.3))


def scan(path, duration, t0=0.0, t1=None):
    t1 = min(duration, t1 or duration)
    rows = []
    t = t0
    while t < t1 - 0.2:
        span = min(CHUNK, t1 - t)
        g = media.read_frames(path, 320, 180, gray=True, fps=FPS, ss=t, t=span)
        if len(g) < 2: break
        m = camera.estimate(g)
        hist = [cv2.calcHist([f], [0], None, [32], [0, 256]) for f in g]
        for i in range(1, len(g)):
            d = cv2.compareHist(cv2.normalize(hist[i - 1], None), cv2.normalize(hist[i], None), cv2.HISTCMP_BHATTACHARYYA)
            px = parallax(g[i - 1], g[i]) if i % 2 == 0 else (rows[-1][7] if rows else 0)
            rows.append([t + i / FPS, -m[i, 0] * FPS, m[i, 1] * FPS, float(np.log(max(1e-3, m[i, 3]))) * FPS, m[i, 4], float(d), float(g[i].mean()), px])
        t += span
    return np.array(rows)


def label_windows(R):
    out = []
    for k in range(0, len(R) - WIN + 1, WIN):
        w = R[k:k + WIN]
        t, yaw, pitch, zoom, inl, cut, luma, px = w[:, 0].min(), w[:, 1].mean(), w[:, 2].mean(), w[:, 3].mean(), w[:, 4].mean(), w[:, 5].max(), w[:, 6].mean(), w[:, 7].mean()
        if cut > 0.5: lab = "CUT"
        elif luma < 12: lab = "BLACK"
        elif abs(yaw) > 0.06 or abs(pitch) > 0.035:
            parts = []
            if abs(pitch) > 0.035 and abs(pitch) * 2.2 > abs(yaw) * 0.35: parts.append("UP" if pitch > 0 else "DOWN")
            if abs(yaw) > 0.06 and abs(yaw) > abs(pitch) * 2.2 * 0.35: parts.append("RIGHT" if yaw > 0 else "LEFT")
            lab = "CAM_LOOK_" + "_".join(parts)
            if px > 1.2 and abs(zoom) < 0.04 and not abs(pitch) > 0.035: lab = "MOVE_LATERAL"
        elif zoom > 0.03: lab = "MOVE_FORWARD"
        elif zoom < -0.03: lab = "MOVE_BACKWARD"
        else: lab = "IDLE"
        out.append({"t": round(float(t), 2), "label": lab, "yaw": round(float(yaw), 4), "pitch": round(float(pitch), 4), "zoom": round(float(zoom), 4),
                    "parallax": round(float(px), 3), "conf": round(float(inl), 3)})
    return out


def merge(wins, min_len=1.0):
    cands, cur = [], None
    for w in wins:
        if cur and w["label"] == cur["action"]:
            cur["t1"] = w["t"] + WIN / FPS; cur["w"].append(w)
        else:
            if cur: cands.append(cur)
            cur = {"action": w["label"], "t0": w["t"], "t1": w["t"] + WIN / FPS, "w": [w]}
    if cur: cands.append(cur)
    out = []
    for c in cands:
        if c["action"] in ("CUT", "BLACK") or c["t1"] - c["t0"] < min_len: continue
        ws = c.pop("w")
        c.update({k: round(float(np.mean([x[k] for x in ws])), 4) for k in ("yaw", "pitch", "zoom", "parallax", "conf")})
        c["t0"], c["t1"] = round(c["t0"], 2), round(c["t1"], 2)
        out.append(c)
    return out


def run(only=None):
    con = db.connect()
    recs = con.execute("SELECT a.asset_id, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha "
                       "WHERE a.kind='recording' AND a.parent_asset IS NULL").fetchall()
    for r in recs:
        aid = r["asset_id"]
        if only and aid not in only: continue
        if con.execute("SELECT 1 FROM analysis WHERE asset_id=? AND kind='discovered'", (aid,)).fetchone(): continue
        tl = con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='timeline'", (aid,)).fetchone()
        if tl:                       # scan each timeline once, through its highest-fps part
            t = json.loads(tl[0]); best = max(t["parts"], key=lambda p: (p["video_fps"], -p["offset"]))
            if best["asset"] != aid: continue
        info = json.loads(r["probe"])
        R = scan(config.ROOT / r["stored_path"], info["duration"])
        wins = label_windows(R); cands = merge(wins)
        for c in cands: c["id"] = f"{aid}@{c['t0']:.2f}-{c['t1']:.2f}"
        data = {"fps": FPS, "windows": wins, "candidates": cands, "method": "camera flow + parallax + histogram cuts", "review": "pending"}
        with db.tx(con):
            con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (aid, "discovered", "1", json.dumps(data), time.time()))
        counts = {}
        for c in cands: counts[c["action"]] = counts.get(c["action"], 0) + 1
        print("discovered", aid, len(cands), counts, flush=True)
