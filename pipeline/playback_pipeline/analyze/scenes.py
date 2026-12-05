"""Scene boundary + black-frame detection on analysis-resolution frames (HSV histogram distance)."""
import cv2
import numpy as np


def hist(frame_rgb):
    hsv = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [16, 4, 4], [0, 180, 0, 256, 0, 256])
    return cv2.normalize(h, h).flatten()


def detect(frames_rgb, fps, threshold=0.45):
    hs = [hist(f) for f in frames_rgb]
    d = np.array([0.0] + [cv2.compareHist(hs[i - 1], hs[i], cv2.HISTCMP_BHATTACHARYYA) for i in range(1, len(hs))])
    luma = frames_rgb.mean(axis=(1, 2, 3))
    med = np.median(d[1:]) if len(d) > 1 else 0
    cuts = [i for i in range(1, len(d)) if d[i] > max(threshold, med * 6)]
    black = [i for i in range(len(luma)) if luma[i] < 12]
    return {"cuts": [{"frame": int(i), "t": round(i / fps, 3), "distance": round(float(d[i]), 3)} for i in cuts],
            "black_frames": len(black), "black_ranges": _ranges(black, fps),
            "mean_luma": round(float(luma.mean()), 2), "luma_start": round(float(luma[0]), 2), "luma_end": round(float(luma[-1]), 2)}


def _ranges(idx, fps):
    out = []
    for i in idx:
        if out and i == out[-1][1] + 1: out[-1][1] = i
        else: out.append([i, i])
    return [[round(a / fps, 3), round(b / fps, 3)] for a, b in out]
