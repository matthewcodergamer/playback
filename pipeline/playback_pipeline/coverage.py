"""Coverage = verified supported requirements / total defined requirements x 100.

A requirement is satisfied by scene-graph edges (config/scenes/*.json). For each requirement we report
the funnel: footage exists -> analysed -> approved (human) -> seam-tested in the engine -> verified.
Multiple recordings of the same action count once."""
import json
from pathlib import Path
from . import config, db, reviews


def load_scenes():
    """Base scenes plus any '<scene>.*.json' extension files (e.g. generated free-look edges) merged in."""
    files = sorted((config.CONFIG / "scenes").glob("*.json"))
    base = {}; ext = []
    for p in files:
        d = json.loads(p.read_text())
        if d.get("extends"): ext.append(d)
        else: base[d["id"]] = d
    for d in ext:
        b = base.get(d["extends"])
        if not b: continue
        known = {e["id"] for e in b["edges"]}
        b["edges"] += [e for e in d["edges"] if e["id"] not in known]
        b.setdefault("camera_positions", [])
        b["camera_positions"] += [p for p in d.get("poses", []) if p not in b["camera_positions"]]
        b.setdefault("extensions", []).append({"method": d.get("method"), "edges": len(d["edges"]), "review": d.get("review")})
    return list(base.values())


def load_requirements():
    reqs = []
    for p in sorted((config.CONFIG / "requirements").glob("*.json")):
        d = json.loads(p.read_text())
        for r in d["requirements"]:
            r.setdefault("scene", d["scene"]); reqs.append(r)
    return reqs


def load_tests():
    p = config.LIBRARY / "transition_tests.json"
    return json.loads(p.read_text()) if p.exists() else {"runs": [], "edges": {}}


def run():
    con = db.connect()
    analysed = {r[0] for r in con.execute("SELECT asset_id FROM analysis WHERE kind='auto_labels'")}
    existing = {r[0] for r in con.execute("SELECT asset_id FROM assets")}
    rv = reviews.load()
    tests = load_tests()["edges"]
    edges = []
    for sc in load_scenes():
        for e in sc["edges"]:
            if e.get("synthetic"): continue          # synthesised footage never counts as coverage
            edges.append(e | {"scene": sc["id"]})
    rows, cats = [], {}
    for req in load_requirements():
        def cam_ok(e):
            if not req.get("cams"): return True
            c = e.get("cam_from"); c = c if isinstance(c, list) else [c]
            return any(x in req["cams"] for x in c)
        m = [e for e in edges if e["scene"] == req["scene"] and (e.get("action") in req["actions"] or set(e.get("accepts", [])) & set(req["actions"]))
             and (not req.get("beats") or e.get("from") in req["beats"]) and cam_ok(e)]
        assets = sorted({a for e in m for a in e.get("assets", []) if a in existing})
        footage = bool(assets)
        an = footage and any(a in analysed for a in assets)
        appr = footage and any(rv["assets"].get(a, {}).get("status") == "approved" for a in assets)
        tested = any(tests.get(e["id"], {}).get("result") == "pass" for e in m)
        row = {"id": req["id"], "category": req["category"], "label": req["label"], "edges": [e["id"] for e in m],
               "assets": assets, "footage": footage, "analysed": an, "approved": appr, "engine_tested": tested,
               "verified": appr and tested}
        rows.append(row)
        c = cats.setdefault(req["category"], {"total": 0, "footage": 0, "analysed": 0, "approved": 0, "engine_tested": 0, "verified": 0})
        c["total"] += 1
        for k in ("footage", "analysed", "approved", "engine_tested", "verified"):
            c[k] += int(row[k])
    tot = {k: sum(c[k] for c in cats.values()) for k in ("total", "footage", "analysed", "approved", "engine_tested", "verified")}
    pct = lambda k, d: round(100 * d[k] / d["total"], 1) if d["total"] else 0.0
    summary = {"definition": "verified = human-approved footage AND passed the in-browser seam test",
               "totals": tot, "percent": {k: pct(k, tot) for k in ("footage", "analysed", "approved", "engine_tested", "verified")},
               "categories": {k: v | {"percent": {x: pct(x, v) for x in ("footage", "analysed", "approved", "engine_tested", "verified")}}
                              for k, v in cats.items()},
               "unsupported": [r["id"] for r in rows if not r["footage"]]}
    out = {"summary": summary, "requirements": rows}
    (config.WEB_DATA).mkdir(parents=True, exist_ok=True)
    (config.WEB_DATA / "coverage.json").write_text(json.dumps(out, indent=1))
    return out
