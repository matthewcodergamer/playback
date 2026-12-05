"""Heuristic on-screen UI detector (help boxes, prompts, subtitles, mission text).

Game UI is high-contrast, near-white/flat-coloured and spatially static while the world moves. We
measure, per region, the fraction of pixels that are bright, low-saturation and temporally stable.
This is a heuristic; results are stored with low confidence and require human review."""
import cv2
import numpy as np

REGIONS = {"top_left_help": (0.0, 0.0, 0.35, 0.3), "bottom_center_subtitle": (0.2, 0.78, 0.8, 0.97),
           "bottom_right_prompt": (0.65, 0.7, 1.0, 1.0), "center_title": (0.2, 0.35, 0.8, 0.65),
           "top_right": (0.7, 0.0, 1.0, 0.25)}


def detect(frames_rgb, fps):
    n, h, w, _ = frames_rgb.shape
    step = max(1, int(fps // 5))
    fr = frames_rgb[::step].astype(np.int16)
    hsv = np.stack([cv2.cvtColor(f.astype(np.uint8), cv2.COLOR_RGB2HSV) for f in fr])
    bright = (hsv[..., 2] > 215) & (hsv[..., 1] < 50)
    stable = np.zeros_like(bright)
    if len(fr) > 2:
        diff = np.abs(np.diff(fr.mean(axis=3), axis=0))
        stable[1:] = diff < 6
    out = {}
    for name, (x1, y1, x2, y2) in REGIONS.items():
        sl = (slice(None), slice(int(y1 * h), int(y2 * h)), slice(int(x1 * w), int(x2 * w)))
        b = bright[sl]; s = stable[sl]
        score = (b & s).mean(axis=(1, 2))
        present = score > 0.012
        out[name] = {"fraction_of_time": round(float(present.mean()), 3), "peak": round(float(score.max()), 4),
                     "first_t": round(float(np.argmax(present) * step / fps), 2) if present.any() else None}
    any_ui = max(v["fraction_of_time"] for v in out.values())
    return {"regions": out, "ui_present_fraction": round(any_ui, 3), "method": "heuristic_bright_static", "confidence": 0.4}
