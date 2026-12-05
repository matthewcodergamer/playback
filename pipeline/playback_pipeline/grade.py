"""Colour-grade matching for takes captured with a different tone mapping (e.g. washed-out HDR->SDR captures).

One fixed per-channel curve is fitted for the whole take by histogram-matching a still frame of it against a
reference frame of the same camera pose from a correctly graded take. The curve is stored in
config/grades.json, applied when browser variants are made (recorded in each variant's transform), and never
applied to the original file. It changes colour only: no geometry, timing or content."""
import json
import numpy as np
from . import config, media, db

GRADES = config.CONFIG / "grades.json"


def load():
    return json.loads(GRADES.read_text()) if GRADES.exists() else {}


def frame(path, t):
    f = media.read_frames(path, 480, 270, ss=t, t=0.2)
    return f[0]


def fit(asset, at, ref_asset, ref_at, points=11):
    con = db.connect()
    p = lambda a: config.ROOT / con.execute("SELECT s.stored_path FROM assets x JOIN sources s ON s.sha256=x.source_sha WHERE x.asset_id=?", (a,)).fetchone()[0]
    src, ref = frame(p(asset), at), frame(p(ref_asset), ref_at)
    curves = {}
    for ci, ch in enumerate("rgb"):
        qs = np.linspace(0, 1, points)
        xin = np.quantile(src[..., ci], qs) / 255.0; yout = np.quantile(ref[..., ci], qs) / 255.0
        xin[0], yout[0], xin[-1], yout[-1] = 0, 0, 1, 1
        pts, last = [], -1
        for x, y in zip(xin, yout):
            if x > last + 0.01: pts.append(f"{x:.3f}/{min(1, max(0, y)):.3f}"); last = x
        curves[ch] = " ".join(pts)
    vf = "curves=r='{r}':g='{g}':b='{b}'".format(**curves)
    before = {"sat": float(np.std(src, axis=2).mean()), "contrast": float(src.std())}
    g = load(); g[asset] = {"filter": vf, "basis": f"histogram match of {asset}@{at}s to {ref_asset}@{ref_at}s (same pose)",
                           "source_stats": {k: round(v, 1) for k, v in before.items()},
                           "reference_stats": {"sat": round(float(np.std(ref, axis=2).mean()), 1), "contrast": round(float(ref.std()), 1)}}
    GRADES.write_text(json.dumps(g, indent=1))
    print("grade", asset, vf)
    return vf
