"""CameraMotionEstimator: dominant (background) image motion per frame via sparse optical flow + RANSAC
similarity fit. Camera motion is kept separate from character motion: the character region (if known)
is masked out and RANSAC rejects remaining foreground outliers.

Sign conventions (screen space, analysis resolution normalised to frame width):
  yaw_rate  > 0  camera turning right (scene content slides left)
  pitch_rate> 0  camera tilting up    (scene content slides down)
  zoom      > 1  content expanding: dolly forward / zoom in
These are *apparent* rotations; no 3D camera pose is claimed."""
import cv2
import numpy as np

LK = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))


def estimate(gray_frames, fg_boxes=None):
    n, h, w = gray_frames.shape
    out = np.zeros((n, 5), np.float32)  # dx, dy, rot(rad), scale, inlier_ratio
    out[:, 3] = 1.0
    prev = gray_frames[0]
    for i in range(1, n):
        cur = gray_frames[i]
        mask = np.full((h, w), 255, np.uint8)
        if fg_boxes is not None and fg_boxes[i] is not None:
            x1, y1, x2, y2 = (fg_boxes[i] * [w, h, w, h]).astype(int)
            mask[max(0, y1):y2, max(0, x1):x2] = 0
        pts = cv2.goodFeaturesToTrack(prev, maxCorners=400, qualityLevel=0.01, minDistance=6, mask=mask)
        if pts is None or len(pts) < 12:
            out[i, 4] = 0; prev = cur; continue
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, **LK)
        good = st.reshape(-1) == 1
        if good.sum() < 10:
            prev = cur; continue
        M, inl = cv2.estimateAffinePartial2D(pts[good], nxt[good], method=cv2.RANSAC, ransacReprojThreshold=1.5)
        if M is None:
            prev = cur; continue
        s = float(np.hypot(M[0, 0], M[1, 0])); r = float(np.arctan2(M[1, 0], M[0, 0]))
        # translation of the frame centre
        c = np.array([w / 2, h / 2]); tc = M[:, :2] @ c + M[:, 2] - c
        out[i] = [tc[0] / w, tc[1] / w, r, s, float(inl.mean()) if inl is not None else 0]
        prev = cur
    return out


def summarize(motion, fps):
    dx, dy, rot, sc, inl = motion.T
    yaw = -dx; pitch = dy
    cum_yaw = np.cumsum(yaw); cum_pitch = np.cumsum(pitch); cum_zoom = np.cumprod(sc)
    k = max(1, int(round(fps / 6)))
    smooth = lambda a: np.convolve(a, np.ones(k) / k, mode="same")
    yr, pr = smooth(yaw) * fps, smooth(pitch) * fps  # frame-widths per second
    def label(total_yaw, total_pitch, zoom):
        # Vertical camera rotation produces less screen translation than horizontal at the same angle,
        # so the pitch threshold is lower; a diagonal needs both axes to be substantial.
        parts = []
        ay, ap = abs(total_yaw), abs(total_pitch)
        yaw_on, pitch_on = ay > 0.06, ap > 0.025
        if yaw_on and pitch_on and min(ay, ap * 2.2) / max(ay, ap * 2.2) < 0.35:
            if ay > ap * 2.2: pitch_on = False
            else: yaw_on = False
        if yaw_on: parts.append("RIGHT" if total_yaw > 0 else "LEFT")
        if pitch_on: parts.insert(0, "UP" if total_pitch > 0 else "DOWN")
        if not parts:
            return "CAM_HOLD" if zoom < 1.08 and zoom > 0.93 else ("CAM_PUSH_IN" if zoom >= 1.08 else "CAM_PULL_OUT")
        return "CAM_LOOK_" + "_".join(parts)
    # segment into motion phases (moving vs still) for intermediate positions
    speed = np.hypot(yr, pr)
    moving = speed > 0.06
    phases, start = [], 0
    for i in range(1, len(moving) + 1):
        if i == len(moving) or moving[i] != moving[start]:
            seg = slice(start, i)
            phases.append({"t0": round(start / fps, 3), "t1": round(i / fps, 3), "moving": bool(moving[start]),
                           "yaw": round(float(yaw[seg].sum()), 4), "pitch": round(float(pitch[seg].sum()), 4)})
            start = i
    phases = [p for p in phases if p["t1"] - p["t0"] >= 0.1] or phases
    total_yaw, total_pitch, total_zoom = float(cum_yaw[-1]), float(cum_pitch[-1]), float(cum_zoom[-1])
    return {
        "label": label(total_yaw, total_pitch, total_zoom),
        "total_yaw": round(total_yaw, 4), "total_pitch": round(total_pitch, 4), "total_zoom": round(total_zoom, 4),
        "peak_speed": round(float(speed.max()), 4), "mean_inlier_ratio": round(float(inl[1:].mean()), 3) if len(inl) > 1 else 0,
        "start_velocity": [round(float(yr[: k * 2].mean()), 4), round(float(pr[: k * 2].mean()), 4)],
        "end_velocity": [round(float(yr[-k * 2:].mean()), 4), round(float(pr[-k * 2:].mean()), 4)],
        "phases": phases,
        "curve": {"yaw": [round(float(x), 4) for x in cum_yaw[::max(1, int(fps // 10))]],
                  "pitch": [round(float(x), 4) for x in cum_pitch[::max(1, int(fps // 10))]],
                  "zoom": [round(float(x), 4) for x in cum_zoom[::max(1, int(fps // 10))]], "step_s": round(max(1, int(fps // 10)) / fps, 4)},
        "confidence": round(float(np.clip(inl[1:].mean() * 1.2, 0, 1)), 3) if len(inl) > 1 else 0,
    }
