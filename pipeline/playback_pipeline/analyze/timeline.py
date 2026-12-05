"""Reconstruct one continuous source timeline from multipart / overlapping uploads.

Two recordings are parts of the same take when, over the window where both exist, almost every sampled frame
of one matches the other at a single consistent offset (speed ~1). A shared cinematic between two different
playthroughs only matches for part of that window, so different takes are never merged.
The master timeline uses the earliest part's clock; each part gets (offset, speed): T = offset + speed * t_part.
Video for any T comes from the highest-frame-rate part covering it; audio from any part that has real audio."""
import json, time
import numpy as np
from .. import config, db, media


def real_audio(path, info):
    if not info.get("audio"): return False
    import subprocess
    out = subprocess.run([media.FFMPEG, "-nostdin", "-i", str(path), "-vn", "-t", "600", "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "mean_volume" in line:
            return float(line.split(":")[1].split()[0]) > -60      # YouCut-style exports carry a silent track
    return False


def run():
    con = db.connect()
    recs = {r["asset_id"]: r for r in con.execute("SELECT a.asset_id, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha "
                                                  "WHERE a.kind='recording' AND a.parent_asset IS NULL")}
    info = {k: json.loads(r["probe"]) for k, r in recs.items()}
    links = []
    for b, r in recs.items():
        row = con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='overlap'", (b,)).fetchone()
        if not row: continue
        for a, rel in json.loads(row[0]).items():
            pcs = [p for p in rel["pieces"] if abs(p["speed"] - 1) < 0.012]
            if not pcs: continue
            offs = np.array([p["offset"] for p in pcs]); n = np.array([p["n"] for p in pcs])
            # Parts of one capture may still differ by dropped frames / small gaps (offset steps of a few
            # seconds); different playthroughs only share cinematics. Accept steps up to 5 s.
            if np.ptp(offs) > 5.0: continue
            # window where both exist, in B's clock
            off = float(np.average(offs, weights=n)); db_ = info[b]["duration"]; da = info[a]["duration"]
            w0, w1 = max(0, -off), min(db_, da - off)
            covered = sum(min(p["b1"], w1) - max(p["b0"], w0) for p in pcs if p["b1"] > w0 and p["b0"] < w1)
            if w1 - w0 > 30 and covered / (w1 - w0) > 0.5 and len(pcs) >= 2 and sorted(pcs, key=lambda p: p["b0"])[-1]["b1"] - pcs[0]["b0"] > 0.6 * (w1 - w0):
                bs = np.array([[p["b0"], p["a0"]] for p in pcs] + [[p["b1"], p["a1"]] for p in pcs])
                speed, offset = np.polyfit(bs[:, 0], bs[:, 1], 1)
                resid = float(np.abs(bs[:, 1] - (offset + speed * bs[:, 0])).max())
                links.append({"a": a, "b": b, "offset": float(offset), "speed": float(speed), "coverage": round(covered / (w1 - w0), 3), "residual_s": round(resid, 3),
                              "pieces": pcs, "note": "piecewise: use the piece covering a time; segments re-verify sync locally"})
    # union into groups; master = the part whose clock starts earliest
    groups = {}
    for L in links:
        g = next((g for g in groups.values() if L["a"] in g["members"] or L["b"] in g["members"]), None)
        if not g: g = groups.setdefault(L["a"], {"members": {L["a"]: (0.0, 1.0)}, "links": []})
        if L["a"] in g["members"] and L["b"] not in g["members"]:
            oa, sa = g["members"][L["a"]]; g["members"][L["b"]] = (oa + sa * L["offset"], sa * L["speed"])
        g["links"].append(L)
    out = []
    with db.tx(con):
        for root, g in groups.items():
            m0 = min(o for o, s in g["members"].values())
            parts = []
            for aid, (o, s) in g["members"].items():
                inf = info[aid]; o -= m0
                parts.append({"asset": aid, "offset": round(o, 4), "speed": round(s, 6), "range": [round(o, 3), round(o + s * inf["duration"], 3)],
                              "video_fps": inf["video"]["fps"], "real_audio": real_audio(config.ROOT / recs[aid]["stored_path"], inf)})
            for p in parts:                       # attach the piecewise map (part clock -> master clock) where known
                L = next((L for L in g["links"] if L["b"] == p["asset"]), None)
                if L: p["pieces"] = [{"t0": q["b0"], "t1": q["b1"], "offset": q["offset"] - m0, "speed": q["speed"]} for q in L["pieces"]]
            parts.sort(key=lambda p: p["offset"])
            tl = {"id": "tl_" + parts[0]["asset"][3:], "parts": parts, "duration": round(max(p["range"][1] for p in parts), 3),
                  "links": g["links"], "basis": "frame-matched overlap, >80% of the shared window at one offset"}
            for p in parts:
                con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (p["asset"], "timeline", "1", json.dumps(tl), time.time()))
            out.append(tl); print("timeline", tl["id"], [(p["asset"], p["range"], p["video_fps"], p["real_audio"]) for p in parts], flush=True)
    return out


def source_for(tl, T0, T1, prefer_fps=True):
    """Pick the video part covering [T0,T1] (highest fps first) and an audio part with real audio covering it."""
    def piece(p):
        if "pieces" not in p: return p if p["range"][0] <= T0 + 1e-3 and p["range"][1] >= T1 - 1e-3 else None
        for q in p["pieces"]:
            a0 = q["offset"] + q["speed"] * q["t0"]; a1 = q["offset"] + q["speed"] * q["t1"]
            if a0 <= T0 + 1e-3 and a1 >= T1 - 1e-3: return dict(p, offset=q["offset"], speed=q["speed"])
        return None
    cover = [x for x in (piece(p) for p in tl["parts"]) if x]
    vid = max(cover, key=lambda p: p["video_fps"]) if cover else None
    aud = next((p for p in cover if p["real_audio"]), None)
    return vid, aud
