"""TransitionMatcher: weighted compatibility between the end of clip A and the start of clip B.

Components (each 0..1):
  visual   SSIM of 64x36 boundary frames, HS-histogram correlation, dHash similarity
  luma     brightness continuity
  camera   continuity of apparent camera velocity across the seam
  subject  player screen position / size / body yaw continuity (when tracked at both ends)
  temporal both clips located in the same recording: gap between A.end and B.start
Relationship classes: exact_continuation, strong, acceptable, conditional, incompatible.
Nothing is called seamless until the browser seam test has measured it (`tested` column)."""
import json, time
import itertools
import cv2
import numpy as np
from . import config, db
from .analyze.descriptors import decode_tiny
from .analyze import ssim_tiny

WEIGHTS = {"visual": 0.5, "luma": 0.08, "camera": 0.17, "subject": 0.15, "temporal": 0.10}


def load(con):
    data = {}
    for r in con.execute("SELECT asset_id, kind, data FROM analysis WHERE kind IN ('boundary','camera','alignment','character','auto_labels')"):
        data.setdefault(r["asset_id"], {})[r["kind"]] = json.loads(r["data"])
    return {k: v for k, v in data.items() if "boundary" in v}


def hamming_sim(a, b):
    return 1 - sum(x != y for x, y in zip(a, b)) / len(a)


def score(A, B):
    a, b = A["boundary"]["last"], B["boundary"]["first"]
    ta, tb = decode_tiny(a["tiny64x36"]), decode_tiny(b["tiny64x36"])
    ssim = max(0.0, ssim_tiny(ta, tb))
    hc = float(cv2.compareHist(np.float32(a["hist_hs"]), np.float32(b["hist_hs"]), cv2.HISTCMP_CORREL))
    hd = hamming_sim(a["dhash"], b["dhash"])
    visual = 0.6 * ssim + 0.25 * max(0, hc) + 0.15 * hd
    luma = float(np.exp(-abs(a["luma"] - b["luma"]) / 12))
    va = np.array(A["boundary"]["last_cam_velocity"]); vb = np.array(B["boundary"]["first_cam_velocity"])
    camera = float(np.exp(-np.linalg.norm(va - vb) / 0.08))
    pa = (A.get("character") or {}).get("player") or {}; pb = (B.get("character") or {}).get("player") or {}
    subject = None
    if pa.get("screen_x") and pb.get("screen_x") and pa.get("coverage", 0) > 0.3 and pb.get("coverage", 0) > 0.3:
        d = abs(pa["screen_x"][1] - pb["screen_x"][0]) + abs(pa["height"][1] - pb["height"][0])
        dy = abs(((pa["body_yaw"][1] - pb["body_yaw"][0]) + 180) % 360 - 180) / 180
        subject = float(np.exp(-d / 0.12) * (1 - 0.5 * dy))
    temporal, gap = None, None
    for rec, ra in (A.get("alignment") or {}).items():
        rb = (B.get("alignment") or {}).get(rec)
        if ra.get("status") == "matched" and rb and rb.get("status") == "matched":
            gap = round(rb["start"] - ra["end"], 3)
            temporal = 1.0 if abs(gap) <= 0.07 else float(np.exp(-abs(gap) / 1.5)) if gap > 0 else float(np.exp(-abs(gap) / 0.5)) * 0.5
    comps = {"visual": visual, "luma": luma, "camera": camera, "subject": subject, "temporal": temporal,
             "ssim": ssim, "hist": hc, "dhash": hd, "gap_s": gap}
    w = {k: v for k, v in WEIGHTS.items() if comps[k] is not None}
    total = sum(comps[k] * v for k, v in w.items()) / sum(w.values())
    if gap is not None and abs(gap) <= 0.07:
        # consecutive frames of the same recording: playing B after A reproduces the source exactly; a low
        # boundary SSIM here means the source itself cuts at this frame (an original edit), not a mismatch
        klass, method = "exact_continuation", "cut"
        comps["source_cut"] = ssim < 0.6
        total = max(total, 0.9)
    elif total >= 0.8 and ssim >= 0.75:
        klass, method = "strong", "cut"
    elif total >= 0.65 and ssim >= 0.55:
        klass, method = "acceptable", "frame_matched_cut"
    elif total >= 0.5:
        klass, method = "conditional", "short_crossfade" if camera > 0.6 else "cut_on_motion"
    else:
        klass, method = "incompatible", None
    return round(total, 4), klass, method, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in comps.items()}


def run():
    con = db.connect()
    data = load(con)
    tested = {(r[0], r[1]): r[2] for r in con.execute("SELECT from_asset,to_asset,tested FROM transitions")}
    n = 0
    with db.tx(con):
        for a, b in itertools.permutations(sorted(data), 2):
            s, k, m, c = score(data[a], data[b])
            con.execute("INSERT OR REPLACE INTO transitions VALUES(?,?,?,?,?,?,?,?)",
                        (a, b, s, k, json.dumps(c), m, tested.get((a, b), "untested"), time.time()))
            n += 1
        for aid in data:  # self-loop = loopability
            pass
    print("transitions scored", n)
