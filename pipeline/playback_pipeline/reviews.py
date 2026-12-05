"""Human review decisions. Auto-analysis never writes here. The asset browser exports a JSON file that
`python -m playback_pipeline review import <file>` merges (newest decision wins, history kept)."""
import json, time
from . import config, db

STATUSES = {"approved", "rejected", "unusable", "needs_fix", "auto_pending_review"}


def load():
    if config.REVIEWS.exists():
        r = json.loads(config.REVIEWS.read_text()); r.setdefault("candidates", {}); return r
    return {"assets": {}, "transitions": {}, "candidates": {}, "history": []}


def save(r):
    config.REVIEWS.parent.mkdir(parents=True, exist_ok=True)
    config.REVIEWS.write_text(json.dumps(r, indent=1, sort_keys=True))


def import_file(path):
    inc = json.loads(open(path).read())
    r = load()
    for kind in ("assets", "transitions", "candidates"):
        for k, v in inc.get(kind, {}).items():
            if v.get("status") not in STATUSES: continue
            old = r[kind].get(k)
            if old is None or v.get("ts", 0) >= old.get("ts", 0):
                r[kind][k] = v
                r["history"].append({"kind": kind, "key": k, "decision": v, "imported": time.time()})
    save(r); apply(r)
    print("imported", sum(len(inc.get(k, {})) for k in ("assets", "transitions", "candidates")), "decisions")


def promote():
    """Cut every approved discovered candidate into a playable segment asset (timeline-aware, audio verified)."""
    from .segment import extract, extract_timeline
    con = db.connect(); r = load(); made = []
    for cid, v in r["candidates"].items():
        if v.get("status") != "approved" or v.get("promoted"): continue
        rec, rng = cid.split("@"); t0, t1 = map(float, rng.split("-"))
        tl = con.execute("SELECT 1 FROM analysis WHERE asset_id=? AND kind='timeline'", (rec,)).fetchone()
        aid = extract_timeline(rec, t0, t1, label=v.get("label") or v.get("action", "")) if tl else extract(rec, t0, t1, label=v.get("action", ""))[0]
        v["promoted"] = aid; made.append(aid)
    save(r); print("promoted", made); return made


def apply(r=None):
    r = r or load()
    con = db.connect()
    with db.tx(con):
        for aid, v in r["assets"].items():
            con.execute("UPDATE assets SET review_status=? WHERE asset_id=?", (v["status"], aid))
