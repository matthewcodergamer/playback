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


def extract_timeline(tl_asset, T0, T1, label="", note=""):
    """Cut a segment from a reconstructed multipart timeline: best video part + real audio part, exact times."""
    from .ingest import asset_id_for
    from .analyze.timeline import source_for
    from .variants import _add_variant, stills
    con = db.connect()
    tl = json.loads(con.execute("SELECT data FROM analysis WHERE asset_id=? AND kind='timeline'", (tl_asset,)).fetchone()[0])
    vp, ap = source_for(tl, T0, T1)
    if not vp: raise SystemExit(f"no single part covers {T0}-{T1}")
    vrow = con.execute("SELECT a.source_sha, s.stored_path, s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (vp["asset"],)).fetchone()
    vinfo = json.loads(vrow["probe"]); fps = vinfo["video"]["fps"]
    vss = (T0 - vp["offset"]) / vp["speed"]; vss = round(round(vss * fps) / fps, 4); vto = vss + (T1 - T0) / vp["speed"]
    asrc = ass = None; aspeed = 1.0
    if ap:
        arow = con.execute("SELECT s.stored_path FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (ap["asset"],)).fetchone()
        asrc = config.ROOT / arow["stored_path"]; ass = (T0 - ap["offset"]) / ap["speed"]; aspeed = 1 / ap["speed"] * vp["speed"]
    sync = None
    if asrc is not None:   # verify audio sync locally: re-match the audio part's frames against the video part
        from .analyze.align import norm
        vf = media.read_frames(config.ROOT / vrow["stored_path"], 64, 36, gray=True, fps=10, ss=vss, t=vto - vss)
        arow_info = json.loads(con.execute("SELECT s.probe FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (ap["asset"],)).fetchone()[0])
        afps = arow_info["video"]["fps"]; pad = 3.0
        af = norm(media.read_frames(asrc, 64, 36, gray=True, fps=afps, ss=max(0, ass - pad), t=(vto - vss) * aspeed + 2 * pad))
        def locate(fr):
            c = af @ norm(fr[None])[0]; j = int(np.argmax(c)); return max(0, ass - pad) + j / afps, float(c[j])
        (s0, c0), (s1, c1) = locate(vf[0]), locate(vf[-1])
        exp = (len(vf) - 1) / 10.0
        drift = (s1 - s0) - exp * aspeed
        if min(c0, c1) > 0.9 and abs(drift) < 0.06:
            ass, sync = s0, {"start_corr": round(c0, 3), "end_corr": round(c1, 3), "drift_s": round(drift, 4), "status": "verified_by_frame_match"}
        else:
            sync = {"start_corr": round(c0, 3), "end_corr": round(c1, 3), "drift_s": round(drift, 4), "status": "rejected: could not verify sync"}
            asrc = ass = None; ap = None
    aid = asset_id_for(vrow["source_sha"], vss, vto)
    if con.execute("SELECT 1 FROM assets WHERE asset_id=?", (aid,)).fetchone():
        return aid
    dst = config.WEB_MEDIA / "v1080" / f"{aid}.mp4"
    tr = media.transcode_av(config.ROOT / vrow["stored_path"], vinfo, vss, vto, dst, asrc, ass, aspeed)
    tr["timeline"] = tl["id"]; tr["timeline_range"] = [T0, T1]; tr["audio_sync"] = sync
    pinfo = media.probe(dst)
    with db.tx(con):
        version = con.execute("SELECT MAX(version) FROM library_versions").fetchone()[0] or 1
        claim = {"raw": f"{label} [{T0:.3f}-{T1:.3f}s of {tl['id']}]", "label": label, "char_actions": [], "cam_actions": [], "characters": ["lucia"],
                 "scene": "prologue_prison", "overlay": False}
        actual = {"width": vinfo["video"]["width"], "height": vinfo["video"]["height"], "fps": fps, "duration": round(vto - vss, 4),
                  "codec": vinfo["video"]["codec"], "audio": pinfo["audio"], "audio_source": ap["asset"] if ap else None}
        con.execute("INSERT INTO assets(asset_id,source_sha,parent_asset,src_start,src_end,scene_id,character_id,claimed,actual,discrepancies,kind,created,library_version,history) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (aid, vrow["source_sha"], vp["asset"], vss, vto, "prologue_prison", "lucia", json.dumps([claim]), json.dumps(actual),
                     json.dumps([] if ap else [{"field": "audio", "claimed": "expected", "actual": "no real audio in any part covering this range"}]),
                     "segment", time.time(), version, json.dumps([{"ts": time.time(), "op": "extract_from_timeline", "timeline": tl["id"], "T": [T0, T1], "note": note}])))
        _add_variant(con, aid, "v1080", dst, tr)
        con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (aid, "stills", "1", json.dumps(stills(dst, aid, pinfo["duration"])), time.time()))
        con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (aid, "alignment", "1", json.dumps(
            {vp["asset"]: {"start": vss, "end": vto, "score": 1.0, "status": "matched", "method": "extracted"},
             tl["id"]: {"start": T0, "end": T1, "score": 1.0, "status": "matched", "method": "extracted"}}), time.time()))
    print("segment", aid, f"T={T0}-{T1}", "audio" if ap else "silent", flush=True)
    return aid
