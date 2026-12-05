"""Offline analysis of every clip asset (incremental). Results go to the registry `analysis` table, to
assets/analysis/motion_tracking/<id>.json (full) and web/data/analysis/<id>.json (compact, for the browser)."""
import json, time, subprocess
from pathlib import Path
import cv2
import numpy as np
from .. import config, db, media
from . import camera, scenes, descriptors, overlay

VERSION = "1.0"


def ssim_tiny(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64)
    c1, c2 = 6.5025, 58.5225
    ma, mb = a.mean(), b.mean(); va, vb = a.var(), b.var(); cov = ((a - ma) * (b - mb)).mean()
    return float(((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def contact_sheet(path, aid, duration, n=8):
    dst = config.WEB_THUMBS / "sheets" / f"{aid}.jpg"
    dst.parent.mkdir(parents=True, exist_ok=True)
    fps = n / max(duration, 0.1)
    subprocess.run([media.FFMPEG, "-nostdin", "-v", "error", "-y", "-i", str(path), "-vf",
                    f"fps={fps:.5f},scale=240:-2,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=14:fontcolor=white:box=1:boxcolor=black@0.5,tile=4x2",
                    "-frames:v", "1", "-q:v", "5", str(dst)], check=False)
    if not dst.exists():
        subprocess.run([media.FFMPEG, "-nostdin", "-v", "error", "-y", "-i", str(path), "-vf",
                        f"fps={fps:.5f},scale=240:-2,tile=4x2", "-frames:v", "1", "-q:v", "5", str(dst)], check=True)
    return str(dst.relative_to(config.WEB))


def auto_labels(cam, char, scn, ovl, duration):
    lab = {"camera": cam["label"], "character": (char.get("player") or {}).get("state", "unknown"), "notes": []}
    others = [t for t in char.get("tracks", [])[1:] if t["coverage"] > 0.25]
    lab["other_people_visible"] = len(others)
    if scn["cuts"]: lab["notes"].append(f"{len(scn['cuts'])} hard cut(s): cutscene/edit boundary inside clip")
    if scn["black_frames"]: lab["notes"].append(f"{scn['black_frames']} black frame(s)")
    if ovl["ui_present_fraction"] > 0.3: lab["notes"].append("on-screen UI/text likely present")
    p = char.get("player") or {}
    if p and p.get("coverage", 0) < 0.3:
        lab["notes"].append("player character rarely detected (close over-shoulder framing truncates the body)")
    lab["confidence"] = round(min(cam.get("confidence", 0), 0.9), 2)
    return lab


CAM_EQUIV = {"CAM_CENTER_TO_LEFT": ["CAM_LOOK_LEFT"], "CAM_RIGHT_TO_CENTER": ["CAM_LOOK_LEFT"],
             "CAM_CENTER_TO_RIGHT": ["CAM_LOOK_RIGHT"], "CAM_CENTER_TO_UP": ["CAM_LOOK_UP"],
             "CAM_UP_TO_CENTER": ["CAM_LOOK_DOWN"], "CAM_CENTER_TO_UP_RIGHT": ["CAM_LOOK_UP_RIGHT", "CAM_LOOK_UP", "CAM_LOOK_RIGHT"],
             "CAM_UP_RIGHT_TO_CENTER": ["CAM_LOOK_DOWN_LEFT", "CAM_LOOK_DOWN", "CAM_LOOK_LEFT"],
             "CAM_HOLD_CENTER": ["CAM_HOLD"], "CAM_HOLD_LEFT": ["CAM_HOLD", "CAM_LOOK_LEFT"]}


def compare_claims(claims, lab):
    out = []
    for c in claims:
        for ca in c.get("cam_actions", []):
            eq = CAM_EQUIV.get(ca, [ca])
            exact = lab["camera"] == eq[0]
            partial = not exact and (lab["camera"] in eq or any(ax in lab["camera"] for ax in eq[0].replace("CAM_LOOK_", "").split("_") if ax))
            out.append({"claim": ca, "measured": lab["camera"], "agrees": exact or partial, "match": "exact" if exact else "partial" if partial else "disagrees"})
    return out


def analyse_asset(con, aid, path, fps, duration):
    gray = media.read_frames(path, config.ANALYSIS_W, config.ANALYSIS_H, gray=True)
    rgb = media.read_frames(path, config.ANALYSIS_W, config.ANALYSIS_H, fps=min(fps, 30))
    sfps = min(fps, 30)
    cam_m = camera.estimate(gray)
    cam = camera.summarize(cam_m, fps)
    scn = scenes.detect(rgb, sfps)
    ovl = overlay.detect(rgb, sfps)
    try:
        from . import character
        bgr = media.read_frames(path, 640, 360, fps=10)[..., ::-1].copy()
        char = character.analyse(bgr, 10)
    except Exception as e:  # model unavailable: keep going, record why
        char = {"error": repr(e), "tracks": [], "player": None}
    first, last = rgb[0], rgb[-1]
    bd = {"first": descriptors.frame_desc(first), "last": descriptors.frame_desc(last)}
    g0 = cv2.cvtColor(first, cv2.COLOR_RGB2GRAY); g1 = cv2.cvtColor(last, cv2.COLOR_RGB2GRAY)
    bd["loop_ssim"] = round(ssim_tiny(cv2.resize(g0, (64, 36)), cv2.resize(g1, (64, 36))), 4)
    bd["first_cam_velocity"] = cam["start_velocity"]; bd["last_cam_velocity"] = cam["end_velocity"]
    lab = auto_labels(cam, char, scn, ovl, duration)
    claims = json.loads(con.execute("SELECT claimed FROM assets WHERE asset_id=?", (aid,)).fetchone()[0])
    lab["claim_check"] = compare_claims(claims, lab)
    sheet = contact_sheet(path, aid, duration)
    now = time.time()
    for kind, data in (("camera", cam), ("character", {k: v for k, v in char.items() if k != "tracks"} | {
            "tracks": [{k: v for k, v in t.items() if k != "frames"} | {"frames_n": len(t["frames"])} for t in char.get("tracks", [])]}),
                       ("scenes", scn), ("overlay", ovl), ("boundary", bd), ("auto_labels", lab), ("contact_sheet", {"path": sheet})):
        con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (aid, kind, VERSION, json.dumps(data), now))
    full = {"asset_id": aid, "version": VERSION, "fps": fps, "camera": cam, "character": char, "scenes": scn, "overlay": ovl,
            "boundary": bd, "auto_labels": lab}
    p = config.ANALYSIS / "motion_tracking" / f"{aid}.json"; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(full))
    # compact browser copy: per-frame boxes + key joints of top tracks, camera curve
    compact = {"asset_id": aid, "camera": cam, "scenes": scn, "overlay": ovl, "auto_labels": lab,
               "tracks": [{"role": t["role"], "coverage": t["coverage"],
                           "frames": [{"t": f["t"], "box": f["box"], "body_yaw": f["body_yaw"], "head_yaw": f["head_yaw"],
                                       "j": f["joints"]} for f in t["frames"]]} for t in char.get("tracks", [])[:3]],
               "player": char.get("player"), "loop_ssim": bd["loop_ssim"]}
    w = config.WEB_DATA / "analysis" / f"{aid}.json"; w.parent.mkdir(parents=True, exist_ok=True)
    w.write_text(json.dumps(compact, separators=(",", ":")))
    return lab


def run(only=None, force=False):
    con = db.connect()
    rows = con.execute("SELECT a.asset_id, v.path, v.fps, v.duration FROM assets a JOIN variants v ON v.asset_id=a.asset_id "
                       "AND v.label='v1080' WHERE a.kind IN ('clip','segment')").fetchall()
    for r in rows:
        aid = r["asset_id"]
        if only and aid not in only: continue
        have = con.execute("SELECT version FROM analysis WHERE asset_id=? AND kind='auto_labels'", (aid,)).fetchone()
        if have and have[0] == VERSION and not force: continue
        with db.tx(con):
            lab = analyse_asset(con, aid, config.WEB / r["path"], r["fps"], r["duration"])
        print("analysed", aid, lab["camera"], lab["character"], flush=True)
