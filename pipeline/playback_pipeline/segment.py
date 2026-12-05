"""Candidate discovery inside long recordings: shot boundaries + camera/subject motion phases become
timestamped *candidate segments* (pending review). Segments reference the recording's 540p proxy for
preview; full-quality variants are cut only when a segment is approved or referenced by a scene."""
import json, time
import numpy as np
from . import config, db, media
from .analyze import scenes as scn_mod, camera

STEP_FPS = 6  # analysis rate for long recordings


def run():
    con = db.connect()
    recs = con.execute("SELECT a.asset_id, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha "
                       "WHERE a.kind='recording' AND a.parent_asset IS NULL").fetchall()
    for rec in recs:
        have = con.execute("SELECT 1 FROM analysis WHERE asset_id=? AND kind='segments'", (rec["asset_id"],)).fetchone()
        if have: continue
        path = config.ROOT / rec["stored_path"]
        rgb = media.read_frames(path, 160, 90, fps=STEP_FPS)
        gray = rgb.mean(axis=3).astype(np.uint8)
        s = scn_mod.detect(rgb, STEP_FPS, threshold=0.35)
        mot = camera.estimate(gray)
        yaw = -mot[:, 0] * STEP_FPS; pitch = mot[:, 1] * STEP_FPS; zoom = mot[:, 3]
        cuts = [0] + [c["frame"] for c in s["cuts"]] + [len(rgb)]
        shots = []
        for a, b in zip(cuts[:-1], cuts[1:]):
            if b - a < STEP_FPS * 0.5: continue
            sl = slice(a, b)
            shots.append({"t0": round(a / STEP_FPS, 2), "t1": round(b / STEP_FPS, 2),
                          "mean_luma": round(float(rgb[sl].mean()), 1),
                          "yaw": round(float(np.sum(yaw[sl]) / STEP_FPS), 3), "pitch": round(float(np.sum(pitch[sl]) / STEP_FPS), 3),
                          "push": round(float(np.prod(zoom[sl])), 3),
                          "camera_activity": round(float(np.mean(np.hypot(yaw[sl], pitch[sl]))), 3)})
        data = {"step_fps": STEP_FPS, "duration": round(len(rgb) / STEP_FPS, 2), "shots": shots, "cut_count": len(s["cuts"]),
                "black_ranges": s["black_ranges"], "method": "hsv_hist_cut + sparse_flow", "review": "candidates_pending_review"}
        with db.tx(con):
            con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (rec["asset_id"], "segments", "1", json.dumps(data), time.time()))
        print("segments", rec["asset_id"], len(shots), "shots")


def extract(recording_id, start, end, label="", chunk=None, note=""):
    """Create segment assets cut frame-exactly from a recording (pending review), optionally split into
    chunks at detected shot boundaries so each file stays small enough for static hosting."""
    from .ingest import asset_id_for
    from . import variants
    con = db.connect()
    rec = con.execute("SELECT a.*, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (recording_id,)).fetchone()
    if not rec: raise SystemExit(f"unknown recording {recording_id}")
    info = json.loads(rec["probe"]); fps = info["video"]["fps"]
    snap = lambda t: round(round(t * fps) / fps, 4)
    cuts = [start]
    if chunk:
        segs = json.loads((con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='segments'", (recording_id,)).fetchone() or ["{}"])[0])
        bounds = sorted({s["t0"] for s in segs.get("shots", [])} | {s["t1"] for s in segs.get("shots", [])})
        t = start
        while end - t > chunk * 1.5:
            target = t + chunk
            near = [b for b in bounds if t + chunk * 0.6 < b < min(end - chunk * 0.4, t + chunk * 1.4)]
            t = min(near, key=lambda b: abs(b - target)) if near else target
            cuts.append(t)
    cuts.append(end)
    ids = []
    with db.tx(con):
        version = con.execute("SELECT MAX(version) FROM library_versions").fetchone()[0] or 1
        for i, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
            a, b = snap(a), snap(b)
            aid = asset_id_for(rec["source_sha"], a, b)
            ids.append(aid)
            if con.execute("SELECT 1 FROM assets WHERE asset_id=?", (aid,)).fetchone(): continue
            claim = {"raw": f"{label} [{a:.3f}-{b:.3f}s of {recording_id}]", "label": label, "part": i + 1, "parts": len(cuts) - 1,
                     "char_actions": [], "cam_actions": [], "characters": ["lucia"], "scene": "prologue_prison", "overlay": False}
            actual = {"width": info["video"]["width"], "height": info["video"]["height"], "fps": fps, "duration": round(b - a, 4),
                      "codec": info["video"]["codec"], "audio": info["audio"]}
            con.execute("INSERT INTO assets(asset_id,source_sha,parent_asset,src_start,src_end,scene_id,character_id,claimed,actual,"
                        "discrepancies,kind,created,library_version,history) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (aid, rec["source_sha"], recording_id, a, b, "prologue_prison", "lucia", json.dumps([claim]), json.dumps(actual),
                         json.dumps([] if info["audio"] else [{"field": "audio", "claimed": "expected", "actual": "no audio stream"}]),
                         "segment", time.time(), version,
                         json.dumps([{"ts": time.time(), "op": "extract_from_recording", "recording": recording_id, "start": a, "end": b, "note": note}])))
            db.log(con, "extract", asset=aid, recording=recording_id, start=a, end=b)
    variants.build(only=ids)
    print("segments:", ", ".join(ids))
    return ids
