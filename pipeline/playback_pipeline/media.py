"""FFmpeg/ffprobe wrappers. AV1 sources are always decoded with libdav1d (the native decoder asserts on
YouTube stream-copied cuts that carry keyframe pre-roll behind an edit list)."""
import hashlib, json, subprocess, shutil
from fractions import Fraction
from pathlib import Path
import numpy as np

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def sha256(path, bufsize=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(bufsize):
            h.update(chunk)
    return h.hexdigest()


def probe(path):
    out = subprocess.check_output([FFPROBE, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    d = json.loads(out)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    info = {"duration": float(d["format"].get("duration", 0)), "bytes": int(d["format"].get("size", 0)),
            "container": d["format"].get("format_name"), "tags": d["format"].get("tags", {}), "video": None, "audio": None}
    if v:
        fr = Fraction(v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1")
        info["video"] = {"codec": v["codec_name"], "profile": v.get("profile"), "width": v["width"], "height": v["height"],
                         "fps": round(float(fr), 3) if fr else None, "fps_exact": str(fr), "pix_fmt": v.get("pix_fmt"),
                         "handler": v.get("tags", {}).get("handler_name")}
    if a:
        info["audio"] = {"codec": a["codec_name"], "sample_rate": int(a.get("sample_rate", 0)), "channels": a.get("channels"),
                         "duration": float(a.get("duration", 0) or 0)}
    return info


def decoder_args(info):
    return ["-c:v", "libdav1d"] if info.get("video") and info["video"]["codec"] == "av1" else []


def count_frames(path, info):
    out = subprocess.check_output([FFPROBE, "-v", "error", *([] ), "-select_streams", "v", "-count_packets",
                                   "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(path)])
    return int(out.strip() or 0)


def window_filter(src, fps, ss=None, to=None):
    """Frame-exact trim to the presented edit-list window (plus optional sub-range inside it)."""
    from .mp4edit import presented_window
    w = presented_window(src) if str(src).lower().endswith((".mp4", ".mov", ".m4v")) else None
    base, dur = (w if w else (0.0, None))
    if w:
        # Only *hidden pre-roll* needs trimming. A normal encoder delay also appears as an edit-list offset but
        # decoders already honour it, so measure: pre-roll frames = coded packets - presented frames.
        pk = int(subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                                          "stream=nb_read_packets", "-of", "csv=p=0", str(src)]).strip() or 0)
        pre = max(0, pk - int(round(dur * fps)))
        base = pre / fps
        w = (base, dur)
    a = base + (ss or 0.0)
    b = base + to if to is not None else (base + dur if dur else None)
    if a <= 1e-6 and b is None:
        return [], w
    # Select by decoded frame index: with libdav1d the discarded pre-roll frames are emitted with
    # restarted timestamps, so `t` is unreliable but the frame counter `n` is exact.
    n0 = int(round(a * fps)); expr = f"gte(n,{n0})"
    if b is not None: expr += f"*lt(n,{int(round(b * fps))})"
    return [f"select='{expr}'", "setpts=N/FRAME_RATE/TB"], w


def transcode(src, dst, info, height=None, crf=20, preset="medium", gop_seconds=0.5, ss=None, to=None):
    """Browser variant: H.264 High, yuv420p, faststart, short GOP for fast seek/start, source fps preserved.
    Returns the transform record stored in the registry."""
    dst = Path(dst); dst.parent.mkdir(parents=True, exist_ok=True)
    fps = info["video"]["fps"] or 30
    vf, editlist = window_filter(src, fps, ss, to)
    seek = []
    if ss is not None and (not editlist or abs(editlist[0]) < 1e-6):
        # recordings without hidden pre-roll: accurate input seek is exact and avoids decoding from 0
        vf = []; seek = ["-ss", f"{ss:.4f}"] + (["-t", f"{to - ss:.4f}"] if to is not None else [])
    if height and height != info["video"]["height"]:
        vf.append(f"scale=-2:{height}:flags=lanczos")
    vf.append("format=yuv420p")
    level = "5.1" if (height or info["video"]["height"]) > 1080 else "4.2"
    cmd = [FFMPEG, "-nostdin", "-v", "error", "-y", *decoder_args(info), *seek[:2], "-i", str(src), *seek[2:]]
    g = max(1, round(fps * gop_seconds))
    cmd += ["-vf", ",".join(vf), "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high",
            "-level", level, "-g", str(g), "-keyint_min", str(g), "-sc_threshold", "0", "-movflags", "+faststart",
            "-map_metadata", "-1"]
    cmd += ["-c:a", "aac", "-b:a", "160k"] if info.get("audio") else ["-an"]
    cmd += [str(dst)]
    subprocess.run(cmd, check=True)
    return {"op": "transcode", "codec": "h264", "crf": crf, "preset": preset, "gop_frames": g,
            "scale_to_height": height if height and height != info["video"]["height"] else None,
            "fps_changed": False, "speed_changed": False, "cropped": False, "trim": [ss, to] if ss is not None else None,
            "decoder": "libdav1d" if info["video"]["codec"] == "av1" else "default",
            "editlist_window": list(editlist) if editlist else None,
            "note": "trimmed to the source's presented edit-list window; hidden keyframe pre-roll discarded" if editlist else None}


def read_frames(path, w, h, gray=False, fps=None, ss=None, t=None):
    """Decode a whole clip (or a range) to a uint8 array (N,h,w[,3]). Decoding from the start avoids seek bugs."""
    info = probe(path)
    cmd = [FFMPEG, "-nostdin", "-v", "error", *decoder_args(info)]
    if ss is not None: cmd += ["-ss", f"{ss:.3f}"]
    cmd += ["-i", str(path)]
    if t is not None: cmd += ["-t", f"{t:.3f}"]
    vf = [f"scale={w}:{h}:flags=area"]
    if fps: vf.insert(0, f"fps={fps}")
    pix = "gray" if gray else "rgb24"
    cmd += ["-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", pix, "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    ch = 1 if gray else 3
    n = len(raw) // (w * h * ch)
    arr = np.frombuffer(raw[: n * w * h * ch], np.uint8)
    return arr.reshape((n, h, w) if gray else (n, h, w, 3))


def still(src, dst, t, width=480):
    """Single JPEG still taken by decoding forward (accurate, avoids AV1 seek assertion)."""
    info = probe(src)
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-y", *decoder_args(info), "-i", str(src),
                    "-vf", f"select='gte(t,{t:.3f})',scale={width}:-2", "-frames:v", "1", "-q:v", "4", str(dst)], check=True)
