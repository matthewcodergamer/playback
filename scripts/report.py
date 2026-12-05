#!/usr/bin/env python3
"""Generate docs/COVERAGE_REPORT.md from the exported data (no hand-written numbers)."""
import json, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
m = json.loads((ROOT / "web/data/manifest.json").read_text())
cov = json.loads((ROOT / "web/data/coverage.json").read_text())
tp = ROOT / "library/transition_tests.json"
tests = json.loads(tp.read_text()) if tp.exists() else None
S = cov["summary"]; A = m["assets"]
L = [f"# Coverage report (library v{m['library_version']}, generated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})", "",
     f"Definition: {S['definition']}. Coverage % = verified / total requirements × 100.", "",
     "| measure | count | % |", "|---|---|---|"]
for k in ("footage", "analysed", "approved", "engine_tested", "verified"):
    L.append(f"| {k} | {S['totals'][k]}/{S['totals']['total']} | {S['percent'][k]} |")
L += ["", "## By category", "", "| category | total | footage | analysed | approved | engine-tested | verified |", "|---|---|---|---|---|---|---|"]
for c, x in S["categories"].items():
    L.append(f"| {c} | {x['total']} | {x['footage']} | {x['analysed']} | {x['approved']} | {x['engine_tested']} | {x['verified']} |")
L += ["", "## Unsupported (no footage)", ""] + [f"* `{r['id']}` — {r['label']}" for r in cov["requirements"] if not r["footage"]]
clips = [a for a in A.values() if a["kind"] == "clip"]; segs = [a for a in A.values() if a["kind"] == "segment"]
mis_res = [a["id"] for a in clips if any(d["field"] == "resolution" for d in a["discrepancies"])]
mis_fps = [a["id"] for a in clips if any(d["field"] == "fps" for d in a["discrepancies"])]
L += ["", "## Library", "", f"* {len(clips)} uploaded clips, {len([a for a in A.values() if a['kind']=='recording'])} recording, {len(segs)} segments recovered from the recording",
      f"* duplicate uploads detected: {sum(len(v['duplicates']) for v in m['versions'])}",
      f"* filename resolution claims contradicted by measurement: {len(mis_res)}; fps claims contradicted: {len(mis_fps)}",
      f"* clips with an audio track: {sum(1 for a in A.values() if a['actual'].get('audio'))}",
      f"* transition classes: {m['transition_classes']}", f"* resolution-equivalent groups: {len(m['groups'])}"]
if tests:
    e = tests["edges"]; r = tests["runs"][-1]; lat = sorted(r["latency_ms"])
    L += ["", "## Last in-browser gameplay test", "", f"{r['date']} · Chrome {r['browser']} · library v{r['library_version']}", "",
          f"* edges played: {len(e)} — pass {sum(v['result']=='pass' for v in e.values())}, review {sum(v['result']=='review' for v in e.values())}, fail {sum(v['result']=='fail' for v in e.values())}",
          f"* input → first new frame: p50 {lat[len(lat)//2] if lat else '-'} ms, max {lat[-1] if lat else '-'} ms over {len(lat)} inputs (headless Chrome, local files)",
          f"* decoder errors: {len(r['decoder_errors'])}, buffering events: {len(r['buffering'])}, page errors: {len(r['page_errors'])}", "",
          "| edge | from → to | predicted | seam MAD | switch ms | result |", "|---|---|---|---|---|---|"]
    for k, v in sorted(e.items()):
        L.append(f"| {k} | {v.get('from') or '—'} → {v['to']} | {v.get('predicted_class') or '—'} {v.get('predicted_score') or ''} | {v.get('seam_mad', '—')} | {v.get('switch_ms', '—')} | {v['result']} |")
(ROOT / "docs/COVERAGE_REPORT.md").write_text("\n".join(L) + "\n")
print("wrote docs/COVERAGE_REPORT.md")
