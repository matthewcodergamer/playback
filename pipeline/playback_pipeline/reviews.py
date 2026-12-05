"""Human review decisions. Auto-analysis never writes here. The asset browser exports a JSON file that
`python -m playback_pipeline review import <file>` merges (newest decision wins, history kept)."""
import json, time
from . import config, db

STATUSES = {"approved", "rejected", "unusable", "needs_fix", "auto_pending_review"}


def load():
    if config.REVIEWS.exists():
        return json.loads(config.REVIEWS.read_text())
    return {"assets": {}, "transitions": {}, "history": []}


def save(r):
    config.REVIEWS.parent.mkdir(parents=True, exist_ok=True)
    config.REVIEWS.write_text(json.dumps(r, indent=1, sort_keys=True))


def import_file(path):
    inc = json.loads(open(path).read())
    r = load()
    for kind in ("assets", "transitions"):
        for k, v in inc.get(kind, {}).items():
            if v.get("status") not in STATUSES: continue
            old = r[kind].get(k)
            if old is None or v.get("ts", 0) >= old.get("ts", 0):
                r[kind][k] = v
                r["history"].append({"kind": kind, "key": k, "decision": v, "imported": time.time()})
    save(r); apply(r)
    print("imported", sum(len(inc.get(k, {})) for k in ("assets", "transitions")), "decisions")


def apply(r=None):
    r = r or load()
    con = db.connect()
    with db.tx(con):
        for aid, v in r["assets"].items():
            con.execute("UPDATE assets SET review_status=? WHERE asset_id=?", (v["status"], aid))
