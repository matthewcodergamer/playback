"""Copy the evidence that lives in docs/ (compositing renders, test screenshots, playtest sheets) into
web/results/ and list it in web/results/index.json, so the published site can show it on results.html.
Run by the Pages workflow before upload; web/results/ is not committed (the files stay in docs/)."""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "results"
DIRS = {"compositing": ROOT / "docs" / "compositing", "screenshots": ROOT / "docs" / "screenshots", "playtest": ROOT / "docs" / "playtest"}
KEEP = {".jpg", ".jpeg", ".png", ".mp4", ".json"}


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    index = {}
    for name, src in DIRS.items():
        files = sorted(p for p in src.glob("*") if p.suffix.lower() in KEEP) if src.exists() else []
        (OUT / name).mkdir(parents=True, exist_ok=True)
        for p in files: shutil.copy2(p, OUT / name / p.name)
        index[name] = [p.name for p in files]
    (OUT / "index.json").write_text(json.dumps(index, indent=1))
    print({k: len(v) for k, v in index.items()}, "->", OUT)


if __name__ == "__main__":
    main()
