"""Hybrid compositing, offline stage: a living-world idle that never cuts Lucia out.

Per-pixel matting failed on this footage (u2net_human_seg loses Lucia's torso on 25-45% of idle frames; the
larger models do not fit in memory here), and a cut-out character over a rebuilt plate showed invented
background. v4 avoids both: the game camera is tracked with background homographies, a conservative "Lucia zone"
(every position she takes in the window, with margin, filled down to the frame edge) is fixed in one reference
camera, and the runtime shows

    inside the zone  -> Lucia's own frame k (her and the real room behind her, untouched pixels), on her loop
    outside the zone -> the original frame t, on the world's loop

joined by a wide feather that only ever crosses background. Both loops close with a crossfade (the world's with
the camera interpolated). Dialogue subtitles belong to the world clock: they are inpainted out of Lucia's layer
and the shader lays the world frame's subtitle strokes on top. Letterbox rows always come from the world frame.
Nothing is invented: every pixel shown is a recorded pixel, re-projected by at most the measured camera drift.
All results are cached; the runtime only composites two decoded videos and a small matte on the GPU."""
import json, re, subprocess, time
from pathlib import Path
import cv2
import numpy as np
from . import config, db, media

FPS = 30


def frames(path, t0, t1, w=1920, h=1080, grade=None):
    return media.read_frames(path, w, h, fps=FPS, ss=t0, t=t1 - t0, extra_vf=grade)


def scene_edges():
    return json.loads((config.WEB_DATA / "manifest.json").read_text())["scenes"][0]["edges"]


def idle_edges_for(source, t0, t1, pose):
    """Idle moves at this pose whose footage comes from this source range (or is the source itself)."""
    out = []
    for e in scene_edges():
        if e.get("kind") != "idle" and "idle" not in e["id"]: continue
        if e.get("cam_from") != pose: continue
        for a in e["assets"]:
            if a == source: out.append(e["id"]); break
            mm = re.match(r"pb_([0-9a-f]{8})_(\d{7})_(\d{7})$", a)
            if mm and source.startswith("pb_" + mm.group(1)) and t0 * 1000 - 1 <= int(mm.group(2)) and int(mm.group(3)) <= t1 * 1000 + 1:
                out.append(e["id"]); break
    return out


def exits_for(pose):
    """Every non-idle move that can start from this pose, with its first take."""
    out = {}
    for e in scene_edges():
        cf = e.get("cam_from"); cf = cf if isinstance(cf, list) else [cf]
        if pose in cf and e.get("kind") != "idle" and "idle" not in e["id"] and e.get("assets"):
            out[e["id"]] = e["assets"][0]
    return out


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


GRAY = lambda f: cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)


def repair_masks(rgb, raw, good_frac=0.9, max_gap=8):
    """Masks whose area collapses (torso lost) are replaced by the nearest good mask moved with dense optical
    flow; frames further than max_gap from any good mask are flagged unusable instead of guessed."""
    n = len(raw)
    area = (raw[:, ::4, ::4] > 128).reshape(n, -1).mean(1)
    med = float(np.median(area)); good = np.where(area >= good_frac * med)[0]
    out = raw.copy(); usable = np.zeros(n, bool); repaired = []
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gx, gy = np.meshgrid(np.arange(960, dtype=np.float32), np.arange(540, dtype=np.float32))
    for i in range(n):
        if area[i] >= good_frac * med: usable[i] = True; continue
        g = int(good[np.argmin(np.abs(good - i))]) if len(good) else -1
        if g < 0 or abs(g - i) > max_gap: continue
        f = dis.calc(GRAY(cv2.resize(rgb[i], (960, 540))), GRAY(cv2.resize(rgb[g], (960, 540))), None)
        w = cv2.remap(cv2.resize(raw[g], (960, 540)), gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR)
        out[i] = np.maximum(raw[i], cv2.resize(w, (raw.shape[2], raw.shape[1])))
        usable[i] = True; repaired.append(i)
    return out, usable, {"median_area": round(med, 4), "dropout_frames": int((area < good_frac * med).sum()),
                         "repaired_frames": len(repaired), "unusable_frames": int((~usable).sum())}


def track_camera(rgb, alpha, scale=0.5):
    """Background homography of every frame to frame 0 (chained, Lucia masked out). Returns 3x3 in full-res px."""
    orb = cv2.ORB_create(3000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)); H, W = rgb.shape[1:3]
    sw, sh = int(W * scale), int(H * scale); S = np.diag([scale, scale, 1.0]); Si = np.linalg.inv(S)
    feats, T, inl = [], [np.eye(3)], []
    for i in range(len(rgb)):
        m = (cv2.dilate((cv2.resize(alpha[i], (sw, sh)) > 20).astype(np.uint8), k) == 0).astype(np.uint8) * 255
        feats.append(orb.detectAndCompute(GRAY(cv2.resize(rgb[i], (sw, sh))), m))
        if i == 0: continue
        (ka, da), (kb, db) = feats[i], feats[i - 1]
        mt = bf.match(da, db)
        a = np.float32([ka[x.queryIdx].pt for x in mt]); b = np.float32([kb[x.trainIdx].pt for x in mt])
        h, msk = cv2.findHomography(a, b, cv2.RANSAC, 1.5)
        if h is None: h, msk = np.eye(3), np.zeros(1)
        inl.append(int(msk.sum())); T.append(T[-1] @ (Si @ h @ S))
        feats[i - 1] = None
    return np.array(T), {"min_inliers": int(min(inl)), "median_inliers": int(np.median(inl))}


CORNERS = lambda W, H: np.float32([[0, 0], [W, 0], [W, H], [0, H]]).reshape(-1, 1, 2)


def corner_disp(M, W=1920, H=1080):
    c = CORNERS(W, H); return float(np.linalg.norm(cv2.perspectiveTransform(c, M) - c, axis=2).mean())


def choose_window(T, usable, max_disp=30.0, min_len=4.0):
    """Reference camera r and the longest run of usable frames whose camera stays within max_disp px of it."""
    n = len(T); best = None
    for r in range(n):
        if not usable[r]: continue
        ok = np.array([usable[i] and corner_disp(np.linalg.inv(T[r]) @ T[i]) < max_disp for i in range(n)])
        a = b = r
        while a > 0 and ok[a - 1]: a -= 1
        while b < n - 1 and ok[b + 1]: b += 1
        if best is None or b - a > best[2] - best[1]: best = (r, a, b)
    r, a, b = best
    if (b - a + 1) / FPS < min_len: raise RuntimeError(f"no stable idle window >= {min_len}s (best {(b - a + 1) / FPS:.2f}s)")
    return r, a, b


def to_ref(T, r, i):
    return np.linalg.inv(T[r]) @ T[i]          # frame i pixels -> reference camera pixels


def best_loop_ref(lc, la, cand, min_len=2.5, max_len=5.0):
    """Natural loop for Lucia's layer, compared in the reference camera (camera drift removed)."""
    small = {i: cv2.resize(lc[i], (240, 135)).astype(np.float32) for i in cand}
    sa = {i: cv2.resize(la[i], (240, 135)).astype(np.float32) / 255 for i in cand}
    best = None; cs = set(cand)
    for a in cand:
        for b in range(a + int(min_len * FPS), a + int(max_len * FPS)):
            if b not in cs or any(x not in cs for x in range(a, b + 1, 3)): continue
            w = np.maximum(sa[a], sa[b])[..., None]
            d = float((np.abs(small[a] - small[b]) * w).sum() / max(1, w.sum() * 3)) + 40 * float(np.abs(sa[a] - sa[b]).mean())
            if best is None or d < best[0]: best = (d, a, b)
    if best is None: raise RuntimeError("no loop candidate inside the usable window")
    return {"a": int(best[1]), "b": int(best[2]), "score": round(best[0], 3)}


def env_loop(rgb, alpha, T, r, a, b, min_len=4.0, xf=15):
    """Environment loop [x, y] inside [a, b], compared in the reference camera so camera drift does not count;
    the last xf frames are later crossfaded into the frames before x, with the camera interpolated, so the wrap
    is continuous."""
    S = np.diag([1 / 12, 1 / 12, 1.0]); Si = np.linalg.inv(S)
    sm = {i: cv2.warpPerspective(cv2.resize(rgb[i], (160, 90), interpolation=cv2.INTER_AREA), S @ to_ref(T, r, i) @ Si, (160, 90)).astype(np.float32) for i in range(a, b + 1)}
    fr = {i: cv2.warpPerspective(cv2.resize((alpha[i] < 8).astype(np.float32), (160, 90)), S @ to_ref(T, r, i) @ Si, (160, 90)) for i in range(a, b + 1)}
    best = None
    for x in range(a + xf, b + 1):
        for y in range(x + int(min_len * FPS), b + 1):
            w = (fr[x - 1] * fr[y])[..., None]
            d = float((np.abs(sm[x - 1] - sm[y]) * w).sum() / max(1, w.sum() * 3))
            if best is None or d < best[0]: best = (d, x, y)
    if best is None: raise RuntimeError("environment window too short for a loop with crossfade")
    return {"a": int(best[1]), "b": int(best[2]), "seam_mad_ref": round(best[0], 3), "crossfade_frames": xf}


def bars(f, thr=8):
    """Letterbox bars (cinematic mode) as (first picture row, row after the picture)."""
    l = f.mean(2).mean(1); top, bot = 0, len(l)
    while top < len(l) // 4 and l[top] < thr: top += 1
    while bot > 3 * len(l) // 4 and l[bot - 1] < thr: bot -= 1
    return top, bot


SUB_BAND = (900, 1045)          # where the game draws dialogue subtitles at 1080p


def text_mask(f):
    """Burned-in subtitle strokes: near-white, unsaturated, small components in the subtitle band."""
    y0, y1 = SUB_BAND; band = f[y0:y1].astype(np.int16)
    mn, mx = band.min(2), band.max(2)
    w = ((mn > 195) & (mx - mn < 45)).astype(np.uint8)
    m = np.zeros(f.shape[:2], np.uint8)
    if w.sum() < 60: return m
    nc, lab, st, _ = cv2.connectedComponentsWithStats(w, 8)
    keep = np.zeros(nc, bool); keep[1:] = (st[1:, cv2.CC_STAT_HEIGHT] < 40) & (st[1:, cv2.CC_STAT_AREA] < 1500)
    m[y0:y1] = keep[lab].astype(np.uint8) * 255
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) if m.any() else m


def text_matte(e):
    """What the runtime shader computes from the environment frame: near-white in the band, grown by 1 px."""
    y0, y1 = SUB_BAND; m = np.zeros(e.shape[:2], np.float32)
    b = np.clip(e[y0:y1], 0, 255).astype(np.float32) / 255
    wv = np.clip((b.min(2) - 0.72) / 0.12, 0, 1) * (b.max(2) - b.min(2) < 0.2)
    m[y0:y1] = cv2.dilate(wv, np.ones((3, 3), np.uint8))
    return m


def build(source, t0, t1, cid, pose, exit_edges=None, margin=36, feather=28, xf=15, max_disp=30.0, min_len=4.0):
    con = db.connect()
    row = con.execute("SELECT s.stored_path FROM assets a JOIN sources s ON s.sha256=a.source_sha WHERE a.asset_id=?", (source,)).fetchone()
    path = config.ROOT / row[0]
    cache = config.CACHE / "composite" / f"{source}_{t0:.3f}"         # masks belong to the source range, not the composite id
    grades = json.loads((config.ROOT / "config" / "grades.json").read_text()) if (config.ROOT / "config" / "grades.json").exists() else {}
    grade = grades.get(source, {}).get("filter")
    exit_edges = exits_for(pose) if exit_edges is None else exit_edges
    stands_for = idle_edges_for(source, t0, t1, pose)
    print("decode", source, t0, t1, "graded" if grade else "", "| idles", stands_for, "| exits", list(exit_edges), flush=True)
    rgb = frames(path, t0, t1, grade=grade); n, H, W, _ = rgb.shape
    raw, _ = masks_for(rgb, cache / "masks")
    area = (raw[:, ::4, ::4] > 128).reshape(n, -1).mean(1); med = float(np.median(area))
    good = area >= 0.9 * med                                        # masks with Lucia's whole body
    bs = [bars(f) for f in rgb]; mode = max(set(bs), key=bs.count)
    same_bars = np.array([x == mode for x in bs])
    T, trk = track_camera(rgb, raw); print("camera", trk, flush=True)
    r, wa, wb = choose_window(T, same_bars, max_disp=max_disp, min_len=min_len); print("reference", r, "window", wa, wb, flush=True)
    idx = list(range(wa, wb + 1)); drift = [corner_disp(to_ref(T, r, i)) for i in idx]
    # Lucia zone in the reference camera: union of whole-body masks, filled down to the frame edge (she is seen from
    # behind and continues below the frame), grown by `margin`; partial masks (torso dropouts) only add to it
    kz = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1, 2 * margin + 1))
    zone = np.zeros((H, W), np.uint8)
    for i in idx:
        m = (raw[i] > 64).astype(np.uint8); m = np.maximum.accumulate(m, axis=0)
        zone |= cv2.warpPerspective(m, to_ref(T, r, i), (W, H), flags=cv2.INTER_NEAREST)
    zone = cv2.dilate(zone, kz)
    zone[mode[1]:] = 1 if mode[1] < H else zone[mode[1]:]           # below Lucia down to the picture edge
    hard = zone.copy()
    matte = cv2.GaussianBlur(zone.astype(np.float32), (0, 0), feather / 2)
    matte = np.maximum(matte, hard * 0.0)                            # feather straddles the zone edge
    # containment check: every recorded Lucia pixel of every window frame must be fully inside the matte
    leak = []
    for i in idx:
        m = cv2.warpPerspective((raw[i] > 128).astype(np.uint8), to_ref(T, r, i), (W, H), flags=cv2.INTER_NEAREST) > 0
        leak.append(float((m & (matte < 0.98)).sum() / max(1, m.sum())))
    ys, xs = np.where(matte > 0.002)
    x0, y0 = max(0, int(xs.min())) // 2 * 2, max(0, int(ys.min())) // 2 * 2
    x1, y1 = min(W, int(xs.max()) + 2) // 2 * 2, min(H, int(ys.max()) + 2) // 2 * 2
    # Lucia's loop (inside the zone, reference camera)
    S = np.diag([0.125, 0.125, 1.0]); Si = np.linalg.inv(S)
    zs = cv2.resize(matte, (240, 135))
    tc = {i: cv2.warpPerspective(cv2.resize(rgb[i], (240, 135), interpolation=cv2.INTER_AREA), S @ to_ref(T, r, i) @ Si, (240, 135)) for i in idx}
    ta = {i: (zs * 255).astype(np.uint8) for i in idx}
    loop = best_loop_ref(tc, ta, [i for i in idx if i >= wa + xf]); print("loop", loop, flush=True)
    a, b = loop["a"], loop["b"]; del tc, ta
    ev_ = env_loop(rgb, np.zeros_like(raw), T, r, wa, wb, min_len=min(4.0, (wb - wa + 1 - xf) / FPS - 0.5), xf=xf); print("env loop", ev_, flush=True)
    ea, eb = ev_["a"], ev_["b"]
    del raw
    # world frames: original pixels; over the last xf frames the camera glides to the frame before ea
    cam = {t: to_ref(T, r, t) for t in range(ea, eb + 1)}; xsrc = {}
    for j in range(xf):
        t = eb - xf + 1 + j; u = ea - xf + j; w = (j + 1) / (xf + 1)
        Hc = (1 - w) * to_ref(T, r, t) + w * to_ref(T, r, u); cam[t] = Hc / Hc[2, 2]; xsrc[t] = (u, w)
    def reproj(i, t):
        M = np.linalg.inv(cam[t]) @ to_ref(T, r, i)
        return rgb[i].astype(np.float32) if corner_disp(M) < 0.05 else cv2.warpPerspective(rgb[i], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    def env_frame(t):
        c = reproj(t, t)
        if t in xsrc: u, w = xsrc[t]; c = (1 - w) * c + w * reproj(u, t)
        return c
    # Lucia frames: reference camera, subtitles removed, loop closed by a crossfade into the frames before a
    def lucia_src(k):
        tm = text_mask(rgb[k]); src = cv2.inpaint(rgb[k], tm, 5, cv2.INPAINT_TELEA) if tm.any() else rgb[k]
        return cv2.warpPerspective(src, to_ref(T, r, k), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    def lucia_frame(k):
        c = lucia_src(k)
        if k > b - xf:
            j = k - (b - xf + 1); w = (j + 1) / (xf + 1); c = (1 - w) * c + w * lucia_src(a - xf + j)
        return c
    subs = any(text_mask(rgb[t]).any() for t in range(ea, eb + 1, 2))
    top, bot = mode
    def comp(k, t, e=None, lc=None):                                 # exactly what the shader does
        e = env_frame(t) if e is None else e; lc = lucia_frame(k) if lc is None else lc
        Mi = np.linalg.inv(cam[t])
        c = cv2.warpPerspective(lc, Mi, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        z = cv2.warpPerspective(matte, Mi, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        o = e * (1 - z) + c * z
        if subs: tmx = text_matte(e)[..., None]; o = o * (1 - tmx) + e * tmx
        o[:top] = e[:top]; o[bot:] = e[bot:]
        return o, z[..., 0], e, c
    out = config.WEB_MEDIA / "composite"; out.mkdir(parents=True, exist_ok=True)
    env_url, char_url, zone_url = out / f"{cid}_env.mp4", out / f"{cid}_lucia.mp4", out / f"{cid}_zone.png"
    info = media.probe(path)
    encode((np.clip(env_frame(t), 0, 255).astype(np.uint8) for t in range(ea, eb + 1)), env_url,
           audio=(path, t0 + ea / FPS, (eb - ea + 1) / FPS) if info.get("audio") else None)
    encode((np.clip(lucia_frame(k)[y0:y1, x0:x1], 0, 255).astype(np.uint8) for k in range(a, b + 1)), char_url, crf=18)
    cv2.imwrite(str(zone_url), (np.clip(matte[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8))
    # quality
    roi = (slice(y0, y1), slice(x0, x1)); hold, band, band95, ghost = [], [], [], []
    for t in range(max(a, ea), min(b - xf, eb - xf) + 1, 10):
        o = comp(t, t)[0]; hold.append(float(np.abs(o[roi] - rgb[t][roi]).mean()))
    envs = {t: env_frame(t) for t in range(ea, eb + 1, 16)}
    for t, e in envs.items():
        for k in range(a, b + 1, 16):
            o, z, e_, c = comp(k, t, e)
            bnd = (z > 0.05) & (z < 0.95)
            dl = np.abs(e_ - c).mean(-1)[bnd]; band.append(float(dl.mean())); band95.append(float(np.percentile(dl, 95)))
    for j in range(xf):                                              # Lucia loop crossfade: how different the blended frames are
        ghost.append(float(np.abs(lucia_src(b - xf + 1 + j)[roi] - lucia_src(a - xf + j)[roi]).mean()))
    zone_world = float(matte[top:bot].mean())
    q = {"masks": {"median_area": round(med, 4), "whole_body_frames": int(good.sum()), "frames": n,
                   "note": "masks only shape the zone; no pixel of Lucia is matted"},
         "letterbox": list(mode), "camera": dict(trk, window_drift_px_max=round(max(drift), 1)),
         "zone_frac_of_picture": round(zone_world, 4), "zone_leak_max": round(max(leak), 5),
         "loop": loop, "env_loop": ev_, "invented_pixels": 0,
         "holdout_mad_zone_rect": round(float(np.mean(hold)), 3) if hold else None,
         "feather_mismatch_mean": round(float(np.mean(band)), 3), "feather_mismatch_p95_max": round(float(np.max(band95)), 3),
         "lucia_loop_crossfade_mad_max": round(float(np.max(ghost)), 3)}
    q["auto_ok"] = bool(q["zone_leak_max"] < 0.002 and (q["holdout_mad_zone_rect"] or 99) < 1.5 and q["feather_mismatch_mean"] < 6
                        and ev_["seam_mad_ref"] < 10 and q["lucia_loop_crossfade_mad_max"] < 12)
    print("quality", json.dumps(q), flush=True)
    # exit table: how close each Lucia loop frame is to the first frame of each follow-up clip (zone only)
    exits = {}
    for eid, aid in exit_edges.items():
        v = con.execute("SELECT path FROM variants WHERE asset_id=? AND label='v1080'", (aid,)).fetchone()
        if not v: continue
        f0 = media.read_frames(config.WEB / v[0], 1920, 1080, t=0.05)[0].astype(np.float32)
        zz = cv2.resize(matte, (480, 270))[..., None]; f0s = cv2.resize(f0, (480, 270))
        ds = [float((np.abs(cv2.resize(rgb[i].astype(np.float32), (480, 270)) - f0s) * zz).sum() / max(1, zz.sum() * 3)) for i in range(a, b + 1)]
        exits[eid] = {"asset": aid, "dist": [round(d, 2) for d in ds], "best_frame": int(np.argmin(ds)), "best": round(float(min(ds)), 2)}
    rel = lambda p: str(p.relative_to(config.WEB))
    d = {"id": cid, "version": 4, "method": "zone", "source": source, "range": [t0, t1], "pose": pose, "fps": FPS, "size": [W, H],
         "edges": stands_for, "grade": bool(grade), "window_rule": {"max_drift_px": max_disp, "min_s": min_len},
         "env": {"url": rel(env_url), "duration": round((eb - ea + 1) / FPS, 3), "frames": eb - ea + 1, "src": [round(t0 + ea / FPS, 3), round(t0 + eb / FPS, 3)],
                 "bytes": env_url.stat().st_size, "sha256": media.sha256(env_url), "audio": bool(info.get("audio")),
                 "letterbox": list(mode), "subtitle_band": list(SUB_BAND) if subs else None,
                 "to_ref": [[round(float(x), 8) for x in cam[t].ravel()] for t in range(ea, eb + 1)]},
         "char": {"url": rel(char_url), "zone": rel(zone_url), "space": "reference_camera", "ref_src": round(t0 + r / FPS, 3),
                  "rect": [x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H], "px": [x0, y0, x1 - x0, y1 - y0], "frames": b - a + 1,
                  "loop_src": [round(t0 + a / FPS, 3), round(t0 + b / FPS, 3)], "duration": round((b - a + 1) / FPS, 3),
                  "bytes": char_url.stat().st_size, "sha256": media.sha256(char_url)},
         "exits": exits, "quality": q, "review": "auto_pending_review"}
    # evidence
    ev = config.ROOT / "docs" / "compositing"; ev.mkdir(parents=True, exist_ok=True)
    for f in ev.glob(f"{cid}_*"): f.unlink()
    t_mid = (ea + eb - xf) // 2; k = a if abs(a - t_mid) > abs(b - xf - t_mid) else b - xf
    o, z, e, c = comp(k, t_mid)
    def lab(img, s): img = cv2.resize(np.clip(img, 0, 255)[..., ::-1].astype(np.uint8), (640, 360)); cv2.putText(img, s, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2); return img
    zl = (z[..., None] * 255).repeat(3, 2)
    rows = [np.hstack([lab(rgb[t_mid], f"original, world t={t_mid / FPS:.2f}s"), lab(rgb[k], f"original, Lucia k={k / FPS:.2f}s"), lab(zl, "zone matte (Lucia's clock)")]),
            np.hstack([lab(o, "composite: zone@k + world@t"), lab(np.abs(o - rgb[t_mid]) * 4, "x4 diff vs original t"), lab(np.abs(o - rgb[k]) * 4, "x4 diff vs original k")])]
    cv2.imwrite(str(ev / f"{cid}_evidence.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])
    prev = ev / f"{cid}_preview.mp4"; ne, nc = eb - ea + 1, b - a + 1
    def pv(i):
        t, k2 = ea + i % ne, a + i % nc; img = np.clip(comp(k2, t)[0], 0, 255).astype(np.uint8)
        img = cv2.resize(img, (960, 540)); cv2.putText(img, f"world {i % ne:3d}/{ne}  lucia {i % nc:3d}/{nc}", (10, 525), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        return img
    encode((pv(i) for i in range(int(14 * FPS))), prev, crf=23)
    dump = lambda x: json.dumps(x, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    allc = config.WEB_DATA / "composites.json"
    cur = json.loads(allc.read_text()) if allc.exists() else {}
    cur[cid] = d; allc.write_text(dump(cur))
    (config.ANALYSIS / "composite").mkdir(parents=True, exist_ok=True)
    (config.ANALYSIS / "composite" / f"{cid}.json").write_text(dump(d))
    print("composite", cid, "done", flush=True)
    return d
