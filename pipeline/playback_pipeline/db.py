"""SQLite asset registry with forward-only migrations and a deterministic JSON dump for backup/restore.

The JSON dump (library/registry.json) is committed to git; the SQLite file is a working copy that can
always be rebuilt with `python -m playback_pipeline db restore`.
"""
import json, sqlite3, time
from contextlib import contextmanager
from . import config

MIGRATIONS = [
    # v1
    """
    CREATE TABLE sources(
      sha256 TEXT PRIMARY KEY, original_name TEXT, all_names TEXT, imported_from TEXT,
      stored_path TEXT, bytes INTEGER, probe TEXT, kind TEXT, first_seen REAL, library_version INTEGER);
    CREATE TABLE assets(
      asset_id TEXT PRIMARY KEY, source_sha TEXT REFERENCES sources(sha256), parent_asset TEXT,
      src_start REAL, src_end REAL, canonical_name TEXT, scene_id TEXT, character_id TEXT,
      claimed TEXT, actual TEXT, discrepancies TEXT, kind TEXT,
      review_status TEXT DEFAULT 'auto_pending_review', created REAL, library_version INTEGER,
      history TEXT);
    CREATE TABLE variants(
      asset_id TEXT, label TEXT, path TEXT, width INTEGER, height INTEGER, fps REAL, duration REAL,
      codec TEXT, bytes INTEGER, sha256 TEXT, transform TEXT, PRIMARY KEY(asset_id,label));
    CREATE TABLE analysis(
      asset_id TEXT, kind TEXT, version TEXT, data TEXT, created REAL, PRIMARY KEY(asset_id,kind));
    CREATE TABLE transitions(
      from_asset TEXT, to_asset TEXT, score REAL, klass TEXT, components TEXT, method TEXT,
      tested TEXT DEFAULT 'untested', created REAL, PRIMARY KEY(from_asset,to_asset));
    CREATE TABLE library_versions(
      version INTEGER PRIMARY KEY, created REAL, note TEXT, added TEXT, duplicates TEXT);
    CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, data TEXT);
    """,
]


def connect(path=None):
    path = path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    migrate(con)
    return con


def migrate(con):
    con.execute("CREATE TABLE IF NOT EXISTS schema_version(v INTEGER)")
    row = con.execute("SELECT v FROM schema_version").fetchone()
    v = row[0] if row else 0
    for i, sql in enumerate(MIGRATIONS[v:], start=v + 1):
        con.executescript(sql)
        con.execute("DELETE FROM schema_version")
        con.execute("INSERT INTO schema_version VALUES(?)", (i,))
    con.commit()


@contextmanager
def tx(con):
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise


def log(con, kind, **data):
    con.execute("INSERT INTO events(ts,kind,data) VALUES(?,?,?)", (time.time(), kind, json.dumps(data)))


TABLES = ["sources", "assets", "variants", "analysis", "transitions", "library_versions"]


def dump(con, path=None):
    """Deterministic JSON backup of every table (events excluded: they are an operational log)."""
    path = path or config.REGISTRY_DUMP
    out = {"schema_version": len(MIGRATIONS)}
    for t in TABLES:
        rows = [dict(r) for r in con.execute(f"SELECT * FROM {t}")]
        keys = list(rows[0].keys()) if rows else []
        rows.sort(key=lambda r: json.dumps([r[k] for k in keys[:2]], default=str))
        out[t] = rows
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, sort_keys=True))
    return path


def restore(path=None, db_path=None):
    path = path or config.REGISTRY_DUMP
    db_path = db_path or config.DB_PATH
    if db_path.exists():
        db_path.rename(db_path.with_suffix(f".bak.{int(time.time())}"))
    con = connect(db_path)
    data = json.loads(path.read_text())
    with tx(con):
        for t in TABLES:
            for r in data.get(t, []):
                cols = ",".join(r.keys())
                con.execute(f"INSERT INTO {t}({cols}) VALUES({','.join('?'*len(r))})", list(r.values()))
    return con
