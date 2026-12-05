"""Paths and tunables. Everything is relative to the repository root so the pipeline is portable."""
from pathlib import Path
import os

ROOT = Path(os.environ.get("PLAYBACK_ROOT", Path(__file__).resolve().parents[2]))
ASSETS = ROOT / "assets"
ORIGINALS = ASSETS / "originals"          # immutable source files, content-addressed (Git LFS)
ANALYSIS = ASSETS / "analysis"            # contact sheets, tracking json, reports
CACHE = ASSETS / "cache"                  # disposable (gitignored)
LIBRARY = ROOT / "library"                # registry dump + version snapshots (git tracked)
DB_PATH = Path(os.environ.get("PLAYBACK_DB", CACHE / "playback.db"))
REGISTRY_DUMP = LIBRARY / "registry.json"
VERSIONS = LIBRARY / "versions"
REVIEWS = LIBRARY / "reviews.json"        # human decisions; never written by auto-analysis
WEB = ROOT / "web"
WEB_MEDIA = WEB / "media"                 # browser playback variants (H.264, faststart)
WEB_THUMBS = WEB / "thumbs"
WEB_DATA = WEB / "data"
CONFIG = ROOT / "config"

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
MAX_ZIP_MEMBER_BYTES = 8 * 1024**3        # refuse single members larger than 8 GiB
MAX_ZIP_TOTAL_BYTES = 64 * 1024**3
MAX_ZIP_RATIO = 200                       # zip-bomb guard

# Analysis sampling resolution (frames are decoded once at this size).
ANALYSIS_W, ANALYSIS_H = 320, 180
# Clips longer than this are treated as "recordings" and segmented instead of used directly.
RECORDING_MIN_SECONDS = 60.0
