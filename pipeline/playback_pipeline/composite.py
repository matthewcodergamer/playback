"""Hybrid compositing, offline stage (proof of concept): living-world idle.

From one static-camera recording stretch:
  1. Character masks: u2net_human_seg (rembg, ONNX) per frame -> temporally stabilised (weighted mean of
     neighbouring probabilities) -> edge-refined with a guided filter on the full-resolution frame (hair).
  2. Clean environment plate: each frame keeps its own pixels outside a dilated character mask; inside, pixels
     come from a background estimate built from frames where that pixel was uncovered (temporal median), and
     only where it was never uncovered, from spatial inpainting. Seams are feathered.
  3. Character layer: a natural loop [a, b] chosen where Lucia's end pose best matches her start pose; packed
     as one H.264 video (top = colour, bottom = alpha) cropped to her bounding box, so any browser decodes it.
  4. Exit table: for every loop frame, distance of Lucia's region to the first frame of each clip that can
     follow at this pose, so the engine leaves the composite at the best-matching moment.
  5. Quality: mask stability, how much of the rebuilt area is real vs invented, hold-out reconstruction error
     (Lucia(t) over plate(t) vs original(t)) and the visible rebuilt area when Lucia(k) sits on plate(t).
All results are cached; the runtime only composites two decoded videos on the GPU."""
import json, subprocess, time
from pathlib import Path
import cv2
import numpy as np
from . import config, db, media

FPS = 30


def frames(path, t0, t1, w=1920, h=1080):
    return media.read_frames(path, w, h, fps=FPS, ss=t0, t=t1 - t0)


def guided(I, p, r=8, eps=1e-3):
    I = I.astype(np.float32); p = p.astype(np.float32); k = (2 * r + 1, 2 * r + 1)
    mI, mp = cv2.boxFilter(I, -1, k), cv2.boxFilter(p, -1, k)
    a = (cv2.boxFilter(I * p, -1, k) - mI * mp) / (cv2.boxFilter(I * I, -1, k) - mI * mI + eps)
    b = mp - a * mI
    return np.clip(cv2.boxFilter(a, -1, k) * I + cv2.boxFilter(b, -1, k), 0, 1)


def masks_for(rgb, cache):
    from rembg import new_session, remove
    from PIL import Image
    cache.mkdir(parents=True, exist_ok=True)
    sess = None; raw = []
    for i, f in enumerate(rgb):
        p = cache / f"raw_{i:05d}.png"
        if not p.exists():
            sess = sess or new_session("u2net_human_seg")
            cv2.imwrite(str(p), np.array(remove(Image.fromarray(f), session=sess, only_mask=True, post_process_mask=False)))
        raw.append(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE))
        if i % 30 == 0: print("  mask", i, "/", len(rgb), flush=True)
    raw = np.stack(raw)                       # uint8: memory matters at 1080p
    # temporal stabilisation (static camera, slow idle motion): weighted mean of neighbouring probabilities,
    # then guided-filter edge refinement against the full-resolution frame; alpha kept as uint8
    w = np.array([1, 2, 4, 2, 1], np.float32); w /= w.sum(); n = len(raw)
    alpha = np.empty_like(raw)
    for i in range(n):
        st = sum(w[j] * raw[min(n - 1, max(0, i + j - 2))].astype(np.float32) for j in range(5)) / 255
        alpha[i] = (guided(cv2.cvtColor(rgb[i], cv2.COLOR_RGB2GRAY) / 255.0, st) * 255).astype(np.uint8)
    return raw, alpha


def stability(alpha):
    b = alpha > 127
    area = b.reshape(len(b), -1).mean(1)
    iou = [float((b[i] & b[i + 1]).sum() / max(1, (b[i] | b[i + 1]).sum())) for i in range(len(b) - 1)]
    return {"area_mean": round(float(area.mean()), 4), "area_cv": round(float(area.std() / max(1e-6, area.mean())), 4),
            "consecutive_iou_mean": round(float(np.mean(iou)), 4), "consecutive_iou_min": round(float(np.min(iou)), 4)}


class Plate:
    """Environment plate without Lucia, produced one frame at a time (never all frames in memory)."""
    def __init__(self, rgb, alpha, dil=14):
        self.rgb, self.alpha = rgb, alpha
        self.k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dil + 1, 2 * dil + 1))
        n, H, W, _ = rgb.shape
        union = np.zeros((H, W), bool); cnt = np.zeros((H, W), np.int32)
        for i in range(n):
            c = self.cover(i); union |= c; cnt += ~c
        never = cnt == 0
        bg = np.zeros((H, W, 3), np.uint8)
        ys = np.where(union.any(1))[0]
        for y0 in range(ys.min(), ys.max() + 1, 40):          # temporal median of uncovered samples, inside the union only
            sl = slice(y0, min(H, y0 + 40))
            blk = rgb[:, sl].astype(np.float32)
            fm = np.stack([~self.cover(i)[sl] for i in range(n)])
            blk[~fm] = np.nan
            with np.errstate(all="ignore"):
                bg[sl] = np.clip(np.nan_to_num(np.nanmedian(blk, axis=0)), 0, 255).astype(np.uint8)
            del blk, fm
        if never.any():
            bg = cv2.inpaint(bg, never.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
        self.bg, self.union, self.never = bg, union, never
        self.q = {"rebuilt_area_frac": round(float(union.mean()), 4),
                  "from_real_frames_frac": round(float(1 - never[union].mean()) if union.any() else 1.0, 4),
                  "invented_area_frac": round(float(never.mean()), 4)}
    def cover(self, i):
        return cv2.dilate((self.alpha[i] > 8).astype(np.uint8), self.k).astype(bool)
    def frame(self, i):
        m = cv2.GaussianBlur(self.cover(i).astype(np.float32), (0, 0), 3)[..., None]
        return (self.rgb[i] * (1 - m) + self.bg * m).astype(np.uint8)


def best_loop(rgb, alpha, min_len=2.5, max_len=5.0):
    n = len(rgb); best = None
    small = [cv2.resize(f, (240, 135)).astype(np.float32) for f in rgb]; sa = [cv2.resize(a, (240, 135)).astype(np.float32) / 255 for a in alpha]
    for a in range(0, n - int(min_len * FPS)):
        for b in range(a + int(min_len * FPS), min(n, a + int(max_len * FPS))):
            w = np.maximum(sa[a], sa[b])[..., None]
            d = float((np.abs(small[a] - small[b]) * w).sum() / max(1, w.sum() * 3)) + 40 * float(np.abs(sa[a] - sa[b]).mean())
            if best is None or d < best[0]: best = (d, a, b)
    return {"a": best[1], "b": best[2], "score": round(best[0], 3)}


def lucia_dist(f1, a1, f2, a2):
    w = np.maximum(a1, a2)[..., None]
    return float((np.abs(f1.astype(np.float32) - f2.astype(np.float32)) * w).sum() / max(1, w.sum() * 3)) + 40 * float(np.abs(a1 - a2).mean())


def encode(frames_rgb, path, fps=FPS, crf=20, audio=None):
    it = iter(frames_rgb); first = next(it); h, w = first.shape[:2]
    cmd = [media.FFMPEG, "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    if audio: cmd += ["-ss", f"{audio[1]:.4f}", "-t", f"{audio[2]:.4f}", "-i", str(audio[0]), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k"]
    else: cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2",
            "-g", str(fps // 2), "-keyint_min", str(fps // 2), "-sc_threshold", "0", "-movflags", "+faststart", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p.stdin.write(np.ascontiguousarray(first).tobytes())
    for f in it: p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close(); p.wait()


def build(source, t0, t1, cid, pose, exit_edges):
    con = db.connect()
    row = con.execute("SELECT s.stored_path FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (source,)).fetchone()
    path = config.ROOT / row[0]
    cache = config.CACHE / "composite" / cid
    print("decode", source, t0, t1, flush=True)
    rgb = frames(path, t0, t1)
    raw, alpha = masks_for(rgb, cache / "masks")
    stab = stability(alpha)
    print("stability", stab, flush=True)
    P = Plate(rgb, alpha); plate_q = P.q
    print("plate", plate_q, flush=True)
    A = lambda i: alpha[i].astype(np.float32) / 255
    loop = best_loop(rgb, alpha); print("loop", loop, flush=True)
    a, b = loop["a"], loop["b"]
    # character layer crop
    ys, xs = np.where((alpha[a:b + 1] > 5).any(0))
    x0, y0 = max(0, xs.min() - 16) // 2 * 2, max(0, ys.min() - 16) // 2 * 2
    x1, y1 = min(1920, xs.max() + 17) // 2 * 2, min(1080, ys.max() + 17) // 2 * 2
    packed = []
    for i in range(a, b + 1):
        col = rgb[i][y0:y1, x0:x1]; al = alpha[i][y0:y1, x0:x1]
        packed.append(np.vstack([col, np.repeat(al[..., None], 3, 2)]))
    out = config.WEB_MEDIA / "composite"; out.mkdir(parents=True, exist_ok=True)
    env_url, char_url = out / f"{cid}_env.mp4", out / f"{cid}_lucia.mp4"
    info = media.probe(path)
    encode((P.frame(i) for i in range(len(rgb))), env_url, audio=(path, t0, t1 - t0) if info.get("audio") else None)
    encode(packed, char_url, crf=18)
    # quality: hold-out reconstruction (same time) and cross-time visible rebuilt area
    def comp(k, t):
        o = P.frame(t).astype(np.float32); al = A(k)[..., None]
        o = o * (1 - al) + rgb[k].astype(np.float32) * al
        return o
    hold = [float(np.abs(comp(t, t) - rgb[t]).mean()) for t in range(0, len(rgb), 15)]
    roi = (slice(y0, y1), slice(x0, x1))
    hold_roi = [float(np.abs(comp(t, t)[roi] - rgb[t][roi].astype(np.float32)).mean()) for t in range(0, len(rgb), 15)]
    vis = []
    for t in range(0, len(rgb), 20):
        for k in range(a, b + 1, 20):
            vis.append(float((P.cover(t) & (alpha[k] < 128)).mean()))
    # exit table: Lucia distance of each loop frame to the first frame of each follow-up clip
    exits = {}
    for eid, aid in exit_edges.items():
        v = con.execute("SELECT path FROM variants WHERE asset_id=? AND label='v1080'", (aid,)).fetchone()
        if not v: continue
        f0 = media.read_frames(config.WEB / v[0], 1920, 1080, t=0.05)[0]
        from rembg import new_session, remove
        from PIL import Image
        a0 = np.array(remove(Image.fromarray(f0), session=new_session("u2net_human_seg"), only_mask=True)).astype(np.float32) / 255
        sm = lambda x: cv2.resize(x, (480, 270))
        ds = [lucia_dist(sm(rgb[i]), sm(A(i)), sm(f0), sm(a0)) for i in range(a, b + 1)]
        exits[eid] = {"asset": aid, "dist": [round(d, 2) for d in ds], "best_frame": int(np.argmin(ds)), "best": round(float(min(ds)), 2)}
    q = {"mask_stability": stab, "plate": plate_q, "loop": loop,
         "holdout_mad_full": round(float(np.mean(hold)), 3), "holdout_mad_lucia_region": round(float(np.mean(hold_roi)), 3),
         "cross_time_visible_rebuilt_frac_mean": round(float(np.mean(vis)), 5), "cross_time_visible_rebuilt_frac_max": round(float(np.max(vis)), 5)}
    q["auto_ok"] = bool(stab["consecutive_iou_min"] > 0.9 and q["holdout_mad_lucia_region"] < 4 and q["cross_time_visible_rebuilt_frac_max"] < 0.01)
    rel = lambda p: str(p.relative_to(config.WEB))
    d = {"id": cid, "source": source, "range": [t0, t1], "pose": pose, "fps": FPS,
         "env": {"url": rel(env_url), "duration": round(len(rgb) / FPS, 3), "bytes": env_url.stat().st_size, "sha256": media.sha256(env_url), "audio": bool(info.get("audio"))},
         "char": {"url": rel(char_url), "rect": [x0 / 1920, y0 / 1080, (x1 - x0) / 1920, (y1 - y0) / 1080], "px": [x0, y0, x1 - x0, y1 - y0],
                  "loop_src": [round(t0 + a / FPS, 3), round(t0 + b / FPS, 3)], "duration": round((b - a + 1) / FPS, 3),
                  "bytes": char_url.stat().st_size, "sha256": media.sha256(char_url), "packing": "top=rgb bottom=alpha"},
         "exits": exits, "quality": q, "review": "auto_pending_review", "method": "u2net_human_seg + temporal smoothing + guided filter; temporal-median plate + Telea inpaint"}
    # evidence frames
    ev = config.ROOT / "docs" / "compositing"; ev.mkdir(parents=True, exist_ok=True)
    t_mid = len(rgb) // 2; k = a + (b - a) // 3
    def lab(img, s): img = cv2.resize(img[..., ::-1].astype(np.uint8), (640, 360)); cv2.putText(img, s, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2); return img
    rows = [np.hstack([lab(rgb[t_mid], f"original t={t_mid / FPS:.2f}s"), lab(P.frame(t_mid), "rebuilt environment plate"), lab((P.cover(t_mid)[..., None] * 255).astype(np.uint8).repeat(3, 2), "rebuilt region (dilated mask)")]),
            np.hstack([lab(alpha[k][..., None].repeat(3, 2), f"Lucia alpha (loop frame {k - a})"), lab(comp(k, t_mid), f"composite: Lucia@{k / FPS:.2f}s + world@{t_mid / FPS:.2f}s"),
                       lab(np.clip(np.abs(comp(k, t_mid) - rgb[t_mid]) * 4, 0, 255), "x4 difference vs original frame")])]
    cv2.imwrite(str(ev / f"{cid}_evidence.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])
    crop = (slice(max(0, y0), y0 + 500), slice(max(0, x0 - 40), x0 + 700))
    cv2.imwrite(str(ev / f"{cid}_edges_zoom.jpg"), np.hstack([rgb[t_mid][crop][..., ::-1], comp(k, t_mid)[crop][..., ::-1].astype(np.uint8)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    allc = config.WEB_DATA / "composites.json"
    cur = json.loads(allc.read_text()) if allc.exists() else {}
    cur[cid] = d; allc.write_text(json.dumps(cur, indent=1))
    (config.ANALYSIS / "composite").mkdir(parents=True, exist_ok=True)
    (config.ANALYSIS / "composite" / f"{cid}.json").write_text(json.dumps(d, indent=1))
    print("composite", cid, json.dumps(q), flush=True)
    return d
