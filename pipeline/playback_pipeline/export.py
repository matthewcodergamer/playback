"""Export the browser manifest (web/data/manifest.json), registry dump and a library version snapshot."""
import json, shutil, time
from . import config, db, coverage, reviews

TOP_TRANSITIONS = 40


def equivalence_groups(con, assets):
    """Same footage at different resolutions/uploads: first AND last boundary frames match (SSIM >= .97)
    and durations agree within 50 ms. Such sources stay separate records but play as one logical clip."""
    from .analyze.descriptors import decode_tiny
    from .analyze import ssim_tiny
    bd = {r["asset_id"]: json.loads(r["data"]) for r in con.execute("SELECT asset_id, data FROM analysis WHERE kind='boundary'")}
    ids = sorted(i for i in bd if i in assets and assets[i]["kind"] in ("clip", "segment"))
    parent = {i: i for i in ids}
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if abs(assets[a]["actual"]["duration"] - assets[b]["actual"]["duration"]) > 0.05: continue
            s1 = ssim_tiny(decode_tiny(bd[a]["first"]["tiny64x36"]), decode_tiny(bd[b]["first"]["tiny64x36"]))
            s2 = ssim_tiny(decode_tiny(bd[a]["last"]["tiny64x36"]), decode_tiny(bd[b]["last"]["tiny64x36"]))
            if s1 >= 0.97 and s2 >= 0.97: parent[find(b)] = find(a)
    groups = {}
    for i in ids: groups.setdefault(find(i), []).append(i)
    out = []
    for root, mem in groups.items():
        if len(mem) < 2: continue
        mem.sort(key=lambda m: -assets[m]["actual"]["height"])
        out.append({"id": "g_" + root[3:], "members": mem, "basis": "boundary-frame SSIM >= 0.97 and equal duration"})
    return out


def build(con):
    rv = reviews.load()
    an = {}
    for r in con.execute("SELECT asset_id, kind, data FROM analysis"):
        an.setdefault(r["asset_id"], {})[r["kind"]] = json.loads(r["data"])
    assets = {}
    for a in con.execute("SELECT a.*, s.original_name, s.all_names, s.stored_path, s.bytes AS src_bytes, s.probe FROM assets a "
                         "JOIN sources s ON s.sha256=a.source_sha"):
        aid = a["asset_id"]; x = an.get(aid, {})
        vs = {v["label"]: {"url": v["path"], "w": v["width"], "h": v["height"], "fps": v["fps"], "duration": round(v["duration"], 3),
                           "bytes": v["bytes"], "sha256": v["sha256"]}
              for v in con.execute("SELECT * FROM variants WHERE asset_id=?", (aid,))}
        cam = x.get("camera", {})
        assets[aid] = {
            "id": aid, "kind": a["kind"], "original_name": a["original_name"], "aliases": json.loads(a["all_names"]),
            "source_sha256": a["source_sha"], "source_path": a["stored_path"], "source_bytes": a["src_bytes"],
            "src_start": a["src_start"], "src_end": a["src_end"], "parent": a["parent_asset"],
            "actual": json.loads(a["actual"]), "claimed": json.loads(a["claimed"]), "discrepancies": json.loads(a["discrepancies"]),
            "review": rv["assets"].get(aid, {}).get("status", a["review_status"]),
            "candidate_reviews": {k: v for k, v in rv.get("candidates", {}).items() if k.startswith(aid + "@")} or None, "library_version": a["library_version"],
            "variants": vs, "stills": x.get("stills"), "sheet": (x.get("contact_sheet") or {}).get("path"),
            "auto": x.get("auto_labels"), "camera": {k: cam.get(k) for k in ("label", "total_yaw", "total_pitch", "total_zoom", "phases", "confidence", "start_velocity", "end_velocity")} if cam else None,
            "player": (x.get("character") or {}).get("player"), "people": [
                {"role": t["role"], "coverage": t["coverage"]} for t in (x.get("character") or {}).get("tracks", [])],
            "scenes": x.get("scenes"), "overlay": (x.get("overlay") or {}).get("regions"),
            "loop_ssim": (x.get("boundary") or {}).get("loop_ssim"), "alignment": x.get("alignment"),
            "segments": x.get("segments"), "history": json.loads(a["history"] or "[]"),
            "synthetic": next((c.get("synthetic") for c in json.loads(a["claimed"]) if isinstance(c, dict) and c.get("synthetic")), None),
            "timeline": x.get("timeline"), "overlap": x.get("overlap"),
            "discovered": ({"candidates": x["discovered"]["candidates"], "windows": x["discovered"]["windows"], "fps": x["discovered"]["fps"]} if x.get("discovered") else None),
        }
    trans = {}
    for r in con.execute("SELECT * FROM transitions WHERE klass!='incompatible' ORDER BY score DESC"):
        lst = trans.setdefault(r["from_asset"], [])
        if len(lst) < TOP_TRANSITIONS:
            lst.append({"to": r["to_asset"], "score": r["score"], "class": r["klass"], "method": r["method"], "tested": r["tested"],
                        "c": json.loads(r["components"])})
    classes = {k: v for k, v in con.execute("SELECT klass, COUNT(*) FROM transitions GROUP BY klass")}
    versions = [dict(r) | {"added": json.loads(r["added"]), "duplicates": json.loads(r["duplicates"])}
                for r in con.execute("SELECT * FROM library_versions ORDER BY version")]
    scenes = coverage.load_scenes()
    problems = []
    for sc in scenes:
        for e in sc["edges"]:
            for aid in e.get("assets", []):
                if aid not in assets: problems.append(f"{sc['id']}:{e['id']} references unknown asset {aid}")
    groups = equivalence_groups(con, assets)
    return {"project": "Playback", "schema": 1, "groups": groups, "generated": int(time.time()),
            "library_version": versions[-1]["version"] if versions else 0, "assets": assets, "transitions": trans,
            "transition_classes": classes, "scenes": scenes, "versions": versions, "problems": problems}


def run():
    con = db.connect()
    reviews.apply()
    cov = coverage.run()
    m = build(con)
    m["coverage_summary"] = cov["summary"]
    config.WEB_DATA.mkdir(parents=True, exist_ok=True)
    (config.WEB_DATA / "manifest.json").write_text(json.dumps(m, separators=(",", ":")))
    db.dump(con)
    config.VERSIONS.mkdir(parents=True, exist_ok=True)
    snap = config.VERSIONS / f"v{m['library_version']:04d}.manifest.json"
    snap.write_text(json.dumps(m, separators=(",", ":")))
    print("exported manifest:", len(m["assets"]), "assets;", sum(len(v) for v in m["transitions"].values()), "edges; problems:", len(m["problems"]))
    for p in m["problems"]: print("  !", p)
    return m


def rollback(version):
    snap = config.VERSIONS / f"v{version:04d}.manifest.json"
    if not snap.exists():
        raise SystemExit(f"no snapshot for version {version}")
    shutil.copy(snap, config.WEB_DATA / "manifest.json")
    print("web manifest rolled back to library version", version)
