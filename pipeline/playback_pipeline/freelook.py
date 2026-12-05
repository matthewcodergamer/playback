"""Free-look graph builder for a location (first: the prison window).

1. Each reviewed window range is scanned at 10 fps; apparent camera motion is labelled per 0.4 s
   (LOOK_LEFT/RIGHT/UP/DOWN/diagonals or STILL) with thresholds tuned for slow look-around.
2. Runs of one label become segments (long runs are split into <= max_piece_s pieces so a change of stick
   direction is answered quickly). Pieces of one take join each other frame-exactly.
3. Every segment boundary frame, plus the boundary frames of the existing window clips, is clustered into
   camera *poses* by normalised correlation of 64x36 frames. A pose that contains an existing clip's end
   takes that clip's name (center_wide, right, center, ...), so new footage plugs into the existing graph.
4. Scene edges are generated (STILL -> IDLE, moves -> CAM_LOOK_*), from pose of first frame to pose of last
   frame, into config/scenes/prologue_prison.freelook.json (generated, pending review)."""
import json, time
from pathlib import Path
import numpy as np
from . import config, db, media
from .analyze import camera
from .analyze.align import norm

FPS = 10.0
WIN = 4   # 0.4 s


def label(yaw, pitch):
    ay, ap = abs(yaw), abs(pitch)
    y_on, p_on = ay > 0.022, ap > 0.014
    if not (y_on or p_on): return "STILL"
    if y_on and p_on and min(ay, ap * 2.2) / max(ay, ap * 2.2) < 0.4:
        if ay > ap * 2.2: p_on = False
        else: y_on = False
    parts = ([("UP" if pitch > 0 else "DOWN")] if p_on else []) + ([("RIGHT" if yaw > 0 else "LEFT")] if y_on else [])
    return "CAM_LOOK_" + "_".join(parts)


def runs_for(path, t0, t1):
    g = media.read_frames(path, 320, 180, gray=True, fps=FPS, ss=t0, t=t1 - t0)
    m = camera.estimate(g)
    yaw = -m[:, 0] * FPS; pitch = m[:, 1] * FPS
    wins = []
    for k in range(0, len(g) - WIN + 1, WIN):
        wins.append((t0 + k / FPS, label(float(yaw[k + 1:k + WIN].mean()), float(pitch[k + 1:k + WIN].mean())),
                     float(yaw[k + 1:k + WIN].mean()), float(pitch[k + 1:k + WIN].mean())))
    runs = []
    for t, lab, y, p in wins:
        if runs and runs[-1]["label"] == lab: runs[-1]["t1"] = t + WIN / FPS; runs[-1]["yaw"].append(y); runs[-1]["pitch"].append(p)
        else: runs.append({"label": lab, "t0": t, "t1": t + WIN / FPS, "yaw": [y], "pitch": [p]})
    # absorb 0.4 s blips into their neighbours (noise), keep real direction changes
    out = []
    for r in runs:
        if out and r["t1"] - r["t0"] < 0.41 and len(runs) > 1 and r is not runs[-1]:
            out[-1]["t1"] = r["t1"]; continue
        out.append(r)
    out[-1]["t1"] = min(out[-1]["t1"], t1)
    for r in out:
        r["yaw"] = round(float(np.mean(r["yaw"])), 4); r["pitch"] = round(float(np.mean(r["pitch"])), 4)
    return out


def split(r, max_len):
    n = max(1, int(np.ceil((r["t1"] - r["t0"]) / max_len - 1e-6)))
    step = (r["t1"] - r["t0"]) / n
    return [dict(r, t0=round(r["t0"] + i * step, 3), t1=round(r["t0"] + (i + 1) * step, 3), part=i + 1, parts=n) for i in range(n)]


def build(cfg_path=None):
    from .segment import extract
    from .analyze import run as analyze_run
    cfg = json.loads(Path(cfg_path or config.CONFIG / "freelook" / "window.json").read_text())
    con = db.connect()
    made = []
    for src in cfg["sources"]:
        row = con.execute("SELECT s.stored_path FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (src["asset"],)).fetchone()
        rs = runs_for(config.ROOT / row["stored_path"], *src["range"])
        print(src["name"], [(r["label"], round(r["t0"], 2), round(r["t1"], 2)) for r in rs], flush=True)
        for r in rs:
            for p in split(r, cfg["max_piece_s"]):
                if p["t1"] - p["t0"] < 0.3: continue
                aid = extract(src["asset"], p["t0"], p["t1"], label=f"window free-look {p['label']} ({src['name']})",
                              note=f"freelook run {p['label']} part {p['part']}/{p['parts']} yaw {r['yaw']} pitch {r['pitch']}")[0]
                made.append({"asset": aid, "label": p["label"], "src": src["asset"], "t0": p["t0"], "t1": p["t1"], "yaw": r["yaw"], "pitch": r["pitch"]})
    analyze_run(only=[m["asset"] for m in made])
    return generate(cfg, made)


OPPOSITE = {"LEFT": "RIGHT", "RIGHT": "LEFT", "UP": "DOWN", "DOWN": "UP"}


def opposite(label):
    parts = label.replace("CAM_LOOK_", "").split("_")
    return "CAM_LOOK_" + "_".join(OPPOSITE[p] for p in parts)


def ensure_reversed(made):
    """Synthesised approximation, clearly labelled: each camera move played backwards becomes the opposite
    move between the same two poses (the takes only pan one way through many angles). Audio is dropped
    (reversed sound is wrong); background motion runs backwards, so these stay 'pending review' and can be
    switched off in Settings. They never count as footage coverage."""
    import subprocess
    from .variants import _add_variant, stills
    con = db.connect(); out = {}
    for m in made:
        if m["label"] == "STILL": continue
        rid = m["asset"] + "_r"
        out[m["asset"]] = rid
        if con.execute("SELECT 1 FROM assets WHERE asset_id=?", (rid,)).fetchone(): continue
        v = con.execute("SELECT path FROM variants WHERE asset_id=? AND label='v1080'", (m["asset"],)).fetchone()
        src = con.execute("SELECT * FROM assets WHERE asset_id=?", (m["asset"],)).fetchone()
        dst = config.WEB_MEDIA / "v1080" / f"{rid}.mp4"
        subprocess.run([media.FFMPEG, "-nostdin", "-v", "error", "-y", "-i", str(config.WEB / v[0]), "-vf", "reverse,format=yuv420p", "-an",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high", "-level", "4.2", "-g", "30", "-keyint_min", "30",
                        "-sc_threshold", "0", "-movflags", "+faststart", str(dst)], check=True)
        actual = json.loads(src["actual"]); actual["audio"] = None
        claim = {"raw": f"REVERSED (synthetic) {m['asset']}", "label": f"synthetic reverse of {m['asset']} ({opposite(m['label'])})", "synthetic": "reverse",
                 "char_actions": [], "cam_actions": [], "characters": ["lucia"], "scene": "prologue_prison", "overlay": False}
        with db.tx(con):
            con.execute("INSERT INTO assets(asset_id,source_sha,parent_asset,src_start,src_end,scene_id,character_id,claimed,actual,discrepancies,kind,created,library_version,history) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (rid, src["source_sha"], m["asset"], src["src_start"], src["src_end"], src["scene_id"], "lucia", json.dumps([claim]), json.dumps(actual),
                         json.dumps([{"field": "synthetic", "claimed": "recorded", "actual": "time-reversed copy of " + m["asset"]}]), "segment", time.time(),
                         src["library_version"], json.dumps([{"ts": time.time(), "op": "synthetic_reverse", "of": m["asset"]}])))
            _add_variant(con, rid, "v1080", dst, {"op": "synthetic_reverse", "of": m["asset"], "audio": "dropped"})
            con.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?)", (rid, "stills", "1", json.dumps(stills(dst, rid, media.probe(dst)["duration"])), time.time()))
        print("reversed", rid, flush=True)
    from .analyze import run as analyze_run
    analyze_run(only=list(out.values()))
    return out


def generate(cfg, made):
    rev = ensure_reversed(made)
    from .analyze.descriptors import decode_tiny
    con = db.connect()
    base = json.loads((config.CONFIG / "scenes" / f"{cfg['scene']}.json").read_text())
    anchors = [e for e in base["edges"] if e["id"] in cfg["anchor_edges"]]
    bd = {r[0]: json.loads(r[1]) for r in con.execute("SELECT asset_id, data FROM analysis WHERE kind='boundary'")}
    nodes = []   # (key, vector, name_hint)
    for m in made:
        if m["asset"] not in bd: continue
        nodes.append((("s", m["asset"]), decode_tiny(bd[m["asset"]]["first"]["tiny64x36"]), None))
        nodes.append((("e", m["asset"]), decode_tiny(bd[m["asset"]]["last"]["tiny64x36"]), None))
    for e in anchors:
        for aid in e["assets"]:
            if aid not in bd: continue
            cf = e.get("cam_from"); cf = cf[0] if isinstance(cf, list) else cf
            if cf: nodes.append((("s", aid), decode_tiny(bd[aid]["first"]["tiny64x36"]), cf))
            if e.get("cam_to"): nodes.append((("e", aid), decode_tiny(bd[aid]["last"]["tiny64x36"]), e["cam_to"]))
    V = norm(np.stack([n[1] for n in nodes]))
    C = V @ V.T
    parent = list(range(len(nodes)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    # consecutive pieces of one take are the same instant: always join end(k) with start(k+1)
    by_src = {}
    for m in made: by_src.setdefault(m["src"], []).append(m)
    idx = {n[0]: i for i, n in enumerate(nodes)}
    for lst in by_src.values():
        lst.sort(key=lambda m: m["t0"])
        for a, b in zip(lst, lst[1:]):
            if abs(a["t1"] - b["t0"]) < 0.02 and ("e", a["asset"]) in idx and ("s", b["asset"]) in idx:
                parent[find(idx[("e", a["asset"])])] = find(idx[("s", b["asset"])])
    # Average linkage (not single linkage, which chains dissimilar views together) and named anchor poses
    # never merge with a differently named pose: 'center', 'left' and 'up' stay distinct even if similar.
    members = {}
    for i in range(len(nodes)): members.setdefault(find(i), []).append(i)
    def cname(ms): return {nodes[i][2] for i in ms if nodes[i][2]}
    order = np.dstack(np.unravel_index(np.argsort(-C, axis=None), C.shape))[0]
    for i, j in order:
        if C[i, j] < cfg["pose_corr"]: break
        ri, rj = find(i), find(j)
        if i >= j or ri == rj: continue
        A, B = members[ri], members[rj]
        na, nb = cname(A), cname(B)
        if na and nb and na != nb: continue
        if C[np.ix_(A, B)].mean() < cfg["pose_corr"] - 0.01: continue
        parent[ri] = rj; members[rj] = A + B; del members[ri]
    clusters = {}
    for i in range(len(nodes)): clusters.setdefault(find(i), []).append(i)
    names = {}
    k = 0
    for root, mem in sorted(clusters.items(), key=lambda kv: -len(kv[1])):
        hints = [nodes[i][2] for i in mem if nodes[i][2]]
        if hints:
            nm = max(set(hints), key=hints.count)
        else:
            k += 1; nm = f"fl{k}"
        for i in mem: names[i] = nm
    # Dead ends: a pose that is only ever *arrived at* would leave Lucia frozen with no way on. Join such a
    # pose to the most similar pose that has outgoing footage, if the frames are still close (>= 0.85);
    # these joins are recorded so the browser/tests can flag them as conditional.
    # a pose counts as "has a way on" only if some camera MOVE (not just an idle) starts there
    starts = {names[idx[("s", m["asset"])]] for m in made if ("s", m["asset"]) in idx and m["label"] != "STILL"}
    starts |= {nodes[i][2] for i in range(len(nodes)) if nodes[i][0][0] == "s" and nodes[i][2] and nodes[i][2] not in ("center_wide",) or (nodes[i][0][0] == "s" and nodes[i][2] == "center_wide")}
    for e in anchors:   # existing edges may start from several named positions
        cf = e.get("cam_from"); starts |= set(cf if isinstance(cf, list) else [cf]) - {None}
    joins = []
    for nm in sorted(set(names.values()) - starts):
        mem = [i for i in names if names[i] == nm]
        cand = [(C[i, j], names[j]) for i in mem for j in names if names[j] in starts and nodes[j][0][0] == "s"]
        if cand:
            c, tgt = max(cand)
            if c >= 0.85:
                for i in mem: names[i] = tgt
                joins.append({"pose": nm, "joined_to": tgt, "corr": round(float(c), 3)})
    pose = lambda key: names.get(idx.get(key))
    edges = []
    for m in made:
        a, b = pose(("s", m["asset"])), pose(("e", m["asset"]))
        if not a or not b: continue
        still = m["label"] == "STILL" or a == b   # a "move" that ends where it began is a twitch, not a look: idle variation
        e = {"id": f"fl_{m['asset'][3:]}", "from": cfg["beat"], "kind": "idle" if still else "camera",
             "action": "IDLE" if still else m["label"], "cam_from": a, "cam_to": b if not still else a, "assets": [m["asset"]],
             "generated": True, "source": {"asset": m["src"], "t0": m["t0"], "t1": m["t1"]}}
        if still and m["label"] != "STILL": e["note"] = f"measured {m['label']} but returns to the same pose: used as idle"
        if still:
            e["idle_class"] = "IDLE_VARIATION"
        else:
            parts = m["label"].replace("CAM_LOOK_", "").split("_")
            if len(parts) == 2: e["accepts"] = ["CAM_LOOK_" + (parts[1] if abs(m["yaw"]) > abs(m["pitch"]) * 2.2 else parts[0])]
            e["interruptible"] = False
        edges.append(e)
    for m in made:   # reversed twins: opposite action, from the original's end pose back to its start pose
        if m["asset"] not in rev: continue
        a, b = pose(("s", m["asset"])), pose(("e", m["asset"]))
        if not a or not b or a == b: continue
        e = {"id": f"flr_{m['asset'][3:]}", "from": cfg["beat"], "kind": "camera", "action": opposite(m["label"]), "cam_from": b, "cam_to": a,
             "assets": [rev[m["asset"]]], "generated": True, "synthetic": "reverse", "interruptible": False,
             "source": {"asset": m["src"], "t0": m["t0"], "t1": m["t1"], "reversed": True}}
        parts = e["action"].replace("CAM_LOOK_", "").split("_")
        if len(parts) == 2: e["accepts"] = ["CAM_LOOK_" + (parts[1] if abs(m["yaw"]) > abs(m["pitch"]) * 2.2 else parts[0])]
        edges.append(e)
    out = {"extends": cfg["scene"], "generated": True, "generated_at": int(time.time()), "review": "auto_pending_review",
           "method": "freelook.py: camera-motion runs + pose clustering (corr >= %.2f)" % cfg["pose_corr"],
           "poses": sorted(set(names.values())), "conditional_joins": joins, "edges": edges}
    (config.CONFIG / "scenes" / f"{cfg['scene']}.freelook.json").write_text(json.dumps(out, indent=1))
    cnt = {}
    for e in edges: cnt[e["action"]] = cnt.get(e["action"], 0) + 1
    print("dead-end joins:", joins)
    print("freelook edges:", len(edges), cnt, "poses:", len(out["poses"]), out["poses"][:20])
    return out
