"""One command for the whole incremental pipeline. Each stage skips work that is already done."""
from . import variants, transitions, segment, export
from .analyze import run as analyze_run, align


def run(paths=None, note=""):
    if paths:
        from .ingest import ingest
        r = ingest(paths, note)
        print(f"ingest: +{len(r['added'])} new, {len(r['duplicates'])} duplicates, library version {r['version']}")
    variants.build()
    analyze_run()
    align.run()
    segment.run()
    transitions.run()
    export.run()
