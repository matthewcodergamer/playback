import argparse, json, sys
from . import config, db


def main(argv=None):
    ap = argparse.ArgumentParser(prog="playback_pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ingest"); p.add_argument("paths", nargs="+"); p.add_argument("--note", default="")
    p = sub.add_parser("variants"); p.add_argument("--force", action="store_true"); p.add_argument("--only", nargs="*")
    p = sub.add_parser("analyze"); p.add_argument("--force", action="store_true"); p.add_argument("--only", nargs="*")
    sub.add_parser("align")
    sub.add_parser("overlap")
    sub.add_parser("timeline")
    sub.add_parser("discover")
    sub.add_parser("freelook")
    p = sub.add_parser("extract-tl"); p.add_argument("asset"); p.add_argument("start", type=float); p.add_argument("end", type=float); p.add_argument("--label", default="")
    sub.add_parser("segment")
    p = sub.add_parser("extract", help="cut segment assets from a recording"); p.add_argument("recording"); p.add_argument("start", type=float); p.add_argument("end", type=float)
    p.add_argument("--label", default=""); p.add_argument("--chunk", type=float); p.add_argument("--note", default="")
    sub.add_parser("transitions")
    sub.add_parser("coverage")
    sub.add_parser("export")
    p = sub.add_parser("run", help="ingest (optional) + every incremental stage + export")
    p.add_argument("paths", nargs="*"); p.add_argument("--note", default="")
    p = sub.add_parser("db"); p.add_argument("action", choices=["dump", "restore", "status"])
    p = sub.add_parser("rollback"); p.add_argument("version", type=int)
    p = sub.add_parser("review"); p.add_argument("action", choices=["import", "promote"]); p.add_argument("file", nargs="?")
    a = ap.parse_args(argv)

    if a.cmd == "ingest":
        from .ingest import ingest
        print(json.dumps(ingest(a.paths, a.note), indent=1))
    elif a.cmd == "variants":
        from .variants import build; build(a.only, a.force)
    elif a.cmd == "analyze":
        from .analyze import run; run(a.only, a.force)
    elif a.cmd == "align":
        from .analyze.align import run; run()
    elif a.cmd == "overlap":
        from .analyze.overlap import run; run()
    elif a.cmd == "timeline":
        from .analyze.timeline import run; run()
    elif a.cmd == "freelook":
        from .freelook import build; build()
    elif a.cmd == "discover":
        from .analyze.discover import run; run()
    elif a.cmd == "extract-tl":
        from .segment import extract_timeline; extract_timeline(a.asset, a.start, a.end, a.label)
    elif a.cmd == "segment":
        from .segment import run; run()
    elif a.cmd == "extract":
        from .segment import extract; extract(a.recording, a.start, a.end, a.label, a.chunk, a.note)
    elif a.cmd == "transitions":
        from .transitions import run; run()
    elif a.cmd == "coverage":
        from .coverage import run; print(json.dumps(run()["summary"], indent=1))
    elif a.cmd == "export":
        from .export import run; run()
    elif a.cmd == "run":
        from . import pipeline_run; pipeline_run.run(a.paths, a.note)
    elif a.cmd == "db":
        con = db.connect()
        if a.action == "dump": print(db.dump(con))
        elif a.action == "restore": db.restore(); print("restored")
        else:
            for t in db.TABLES: print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    elif a.cmd == "rollback":
        from .export import rollback; rollback(a.version)
    elif a.cmd == "review":
        from .reviews import import_file, promote
        import_file(a.file) if a.action == "import" else promote()


if __name__ == "__main__":
    main()
