#!/usr/bin/env python3
"""Validate the exported manifest, scene graphs and media files (used by CI). Exit 1 on any error.

  python scripts/validate.py            # structure + file existence + sizes
  python scripts/validate.py --sha      # also verify SHA-256 of every browser variant
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
errors, warnings = [], []
err = errors.append; warn = warnings.append


def main(verify_sha=False):
    m = json.loads((WEB / "data/manifest.json").read_text())
    assets = m["assets"]
    for k in ("assets", "transitions", "scenes", "versions", "groups"):
        if k not in m: err(f"manifest missing '{k}'")
    for aid, a in assets.items():
        if a["kind"] in ("clip", "segment") and "v1080" not in a["variants"]: err(f"{aid}: no v1080 variant")
        for label, v in a["variants"].items():
            p = WEB / v["url"]
            if not p.exists(): err(f"{aid}/{label}: missing file {v['url']}"); continue
            if p.stat().st_size != v["bytes"]: err(f"{aid}/{label}: size mismatch")
            if p.stat().st_size > 95 * 1024 * 1024: err(f"{aid}/{label}: {p.stat().st_size} bytes exceeds GitHub's per-file limit margin")
            if label == "v2160" and a["actual"]["height"] < 2160: err(f"{aid}: 2160 variant from a {a['actual']['height']}p source (upscaling)")
            if verify_sha and hashlib.sha256(p.read_bytes()).hexdigest() != v["sha256"]: err(f"{aid}/{label}: sha256 mismatch")
        for s in ("first", "mid", "last"):
            if a.get("stills") and not (WEB / a["stills"][s]).exists(): err(f"{aid}: missing still {s}")
    for src, lst in m["transitions"].items():
        for t in lst:
            if t["to"] not in assets: err(f"transition {src}->{t['to']}: unknown target")
    for sc in m["scenes"]:
        beats = {b["id"] for b in sc["beats"]}
        if sc["start"] not in beats: err(f"{sc['id']}: start beat '{sc['start']}' undefined")
        ids = [e["id"] for e in sc["edges"]]
        if len(ids) != len(set(ids)): err(f"{sc['id']}: duplicate edge ids")
        excluded = set(sc.get("excluded_assets", {}))
        for e in sc["edges"]:
            if e["from"] not in beats: err(f"{sc['id']}:{e['id']}: from-beat '{e['from']}' undefined")
            if e.get("to") and e["to"] not in beats: err(f"{sc['id']}:{e['id']}: to-beat '{e['to']}' undefined")
            if not e.get("assets"): err(f"{sc['id']}:{e['id']}: no assets")
            for aid in e.get("assets", []):
                if aid not in assets: err(f"{sc['id']}:{e['id']}: unknown asset {aid}")
                elif aid in excluded: err(f"{sc['id']}:{e['id']}: uses excluded asset {aid}")
                elif assets[aid]["review"] in ("rejected", "unusable"): err(f"{sc['id']}:{e['id']}: uses {assets[aid]['review']} asset {aid}")
        # AUTO chains must terminate (no infinite cutscene loops)
        auto = {e["from"]: e.get("to") for e in sc["edges"] if e["action"] == "AUTO"}
        for b in auto:
            seen, cur = set(), b
            while cur in auto:
                if cur in seen: err(f"{sc['id']}: AUTO cycle through '{cur}'"); break
                seen.add(cur); cur = auto[cur]
        # every interactive beat reachable from start
        reach, todo = {sc["start"]}, [sc["start"]]
        while todo:
            b = todo.pop()
            for e in sc["edges"]:
                if e["from"] == b and e.get("to") and e["to"] not in reach: reach.add(e["to"]); todo.append(e["to"])
        for b in sc["beats"]:
            if b["id"] not in reach and b["id"] != sc.get("hub"): warn(f"{sc['id']}: beat '{b['id']}' unreachable from start")
    for p in m.get("problems", []): err("export problem: " + p)
    cov = json.loads((WEB / "data/coverage.json").read_text())["summary"]
    print(f"manifest v{m['library_version']}: {len(assets)} assets, {sum(len(x) for x in m['transitions'].values())} transitions, "
          f"{sum(len(s['edges']) for s in m['scenes'])} scene edges; coverage footage {cov['percent']['footage']}% verified {cov['percent']['verified']}%")
    for w in warnings: print("warning:", w)
    for e in errors: print("ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main("--sha" in sys.argv))
