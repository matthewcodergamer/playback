"""Character motion tracking: CharacterDetector + PoseEstimator (MediaPipe BlazePose ONNX via OpenCV DNN,
models from OpenCV Zoo, Apache-2.0), SkeletonTracker (IoU association), CharacterReIdentifier (torso
colour signature), Body/Head orientation estimators and a walking-cycle detector.

All outputs are screen-space estimates from a single view. No world-space coordinates are claimed."""
import os
import urllib.request
from pathlib import Path
import cv2
import numpy as np
from .. import config

ZOO = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
MODELS = {"det": "person_detection_mediapipe/person_detection_mediapipe_2023mar.onnx",
          "pose": "pose_estimation_mediapipe/pose_estimation_mediapipe_2023mar.onnx"}
# BlazePose landmark indices
NOSE, L_EYE, R_EYE, L_EAR, R_EAR = 0, 2, 5, 7, 8
L_SH, R_SH, L_EL, R_EL, L_WR, R_WR = 11, 12, 13, 14, 15, 16
L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN = 23, 24, 25, 26, 27, 28
JOINTS = {"nose": NOSE, "l_shoulder": L_SH, "r_shoulder": R_SH, "l_elbow": L_EL, "r_elbow": R_EL, "l_wrist": L_WR,
          "r_wrist": R_WR, "l_hip": L_HIP, "r_hip": R_HIP, "l_knee": L_KN, "r_knee": R_KN, "l_ankle": L_AN, "r_ankle": R_AN}


def model_path(key):
    d = Path(os.environ.get("PLAYBACK_MODELS", config.CACHE / "models"))
    p = d / Path(MODELS[key]).name
    if not p.exists():
        d.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(ZOO + MODELS[key], p)
    return p


class OrtNet:
    """Minimal cv.dnn.Net-compatible adapter over onnxruntime (OpenCV 5's new DNN engine reorders
    multi-output results for these models). Outputs are returned sorted by name, like classic cv.dnn."""
    def __init__(self, path):
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = max(1, (os.cpu_count() or 2))
        self.s = ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])
        self.inp = self.s.get_inputs()[0]
        self.names = sorted(o.name for o in self.s.get_outputs())
        self.x = None
    def setPreferableBackend(self, *_): pass
    def setPreferableTarget(self, *_): pass
    def getUnconnectedOutLayersNames(self): return self.names
    def setInput(self, x):
        x = np.asarray(x, np.float32)
        want = self.inp.shape  # NHWC models get transposed input
        if len(want) == 4 and want[3] == 3 and x.shape[1] == 3: x = x.transpose(0, 2, 3, 1)
        if len(want) == 4 and want[1] == 3 and x.shape[3] == 3: x = x.transpose(0, 3, 1, 2)
        self.x = x
    def forward(self, names=None):
        return self.s.run(self.names, {self.inp.name: self.x})


class Tracker:
    def __init__(self):
        from .vendor.mp_persondet import MPPersonDet
        from .vendor.mp_pose import MPPose
        self.det = MPPersonDet.__new__(MPPersonDet)
        self.det.__dict__.update(model_path=str(model_path("det")), nms_threshold=0.3, score_threshold=0.5, topK=50,
                                 backend_id=0, target_id=0, input_size=np.array([224, 224]))
        self.det.model = OrtNet(model_path("det")); self.det.anchors = self.det._load_anchors()
        self.pose = MPPose.__new__(MPPose)
        self.pose.__dict__.update(model_path=str(model_path("pose")), conf_threshold=0.6, backend_id=0, target_id=0,
                                  input_size=np.array([256, 256]), PERSON_BOX_PRE_ENLARGE_FACTOR=1, PERSON_BOX_ENLARGE_FACTOR=1.25)
        self.pose.model = OrtNet(model_path("pose"))

    def frame(self, bgr):
        h, w = bgr.shape[:2]
        people = []
        for p in self.det.infer(bgr)[:4]:
            r = self.pose.infer(bgr, p)
            if r is None:
                continue
            bbox, lm, lm_world, _, _, conf = r
            lm = np.asarray(lm).reshape(-1, 5)  # x, y, z, visibility, presence (pixels)
            xs, ys = lm[:, 0], lm[:, 1]
            vis = lm[:, 3] > 0.5
            if vis.sum() < 6:
                continue
            box = np.array([xs[vis].min() / w, ys[vis].min() / h, xs[vis].max() / w, ys[vis].max() / h]).clip(0, 1)
            people.append({"box": box, "lm": lm, "world": np.asarray(lm_world).reshape(-1, 3), "conf": float(conf),
                           "sig": torso_signature(bgr, lm)})
        return people


def torso_signature(bgr, lm):
    h, w = bgr.shape[:2]
    pts = lm[[L_SH, R_SH, R_HIP, L_HIP], :2].astype(np.int32)
    mask = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(mask, pts, 255)
    if mask.sum() < 255 * 50:
        return None
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], mask, [12, 6], [0, 180, 0, 256])
    return cv2.normalize(hist, hist).flatten()


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1]); x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0


def body_orientation(world):
    """Yaw of the torso relative to the camera from BlazePose world landmarks (metres, hip-centred).
    0 = facing away from camera (typical third-person), +/-180 = facing camera, +90 = facing screen-right."""
    sh = world[R_SH] - world[L_SH]
    hip = world[R_HIP] - world[L_HIP]
    v = sh + hip
    yaw = np.degrees(np.arctan2(v[2], v[0]))  # rotation of the left->right axis about vertical
    lean = np.degrees(np.arctan2(((world[L_SH] + world[R_SH]) / 2 - (world[L_HIP] + world[R_HIP]) / 2)[2],
                                 -((world[L_SH] + world[R_SH]) / 2 - (world[L_HIP] + world[R_HIP]) / 2)[1] + 1e-6))
    return float(yaw), float(lean)


def head_orientation(lm):
    """Screen-space head yaw proxy from nose position between ears (-1 left .. +1 right), visibility-aware."""
    le, re, nose = lm[L_EAR], lm[R_EAR], lm[NOSE]
    span = re[0] - le[0]
    if abs(span) < 1:
        return None, float(min(le[3], re[3]))
    return float(np.clip(2 * (nose[0] - le[0]) / span - 1, -1.5, 1.5)), float(min(le[3], re[3], nose[3]))


def analyse(frames_bgr, fps, cam_motion=None):
    """frames_bgr sampled at `fps`. Returns per-frame tracks for the player character + others."""
    trk = Tracker()
    tracks = []  # each: {"id", "frames": {i: person}}
    for i, f in enumerate(frames_bgr):
        people = trk.frame(f)
        used = set()
        for t in tracks:
            last_i = max(t["frames"])
            if i - last_i > int(fps):  # lost for >1s
                continue
            last = t["frames"][last_i]
            best, bi = 0.2, None
            for j, p in enumerate(people):
                if j in used: continue
                s = iou(last["box"], p["box"])
                if s > best: best, bi = s, j
            if bi is not None:
                t["frames"][i] = people[bi]; used.add(bi)
        for j, p in enumerate(people):
            if j not in used:
                tracks.append({"id": len(tracks), "frames": {i: p}})
    n = len(frames_bgr)
    # The player character in third-person footage: present most often, near horizontal centre, largest.
    def player_score(t):
        fr = list(t["frames"].values())
        cx = np.mean([(p["box"][0] + p["box"][2]) / 2 for p in fr])
        area = np.mean([(p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]) for p in fr])
        return len(fr) / max(1, n) * 2 + area * 3 - abs(cx - 0.5)
    tracks.sort(key=player_score, reverse=True)
    result = {"sample_fps": fps, "frames_analysed": n, "tracks": []}
    for rank, t in enumerate(tracks[:4]):
        fr = t["frames"]
        idx = sorted(fr)
        rows = []
        for i in idx:
            p = fr[i]; lm = p["lm"]; h, w = frames_bgr[i].shape[:2]
            yaw, lean = body_orientation(p["world"])
            hy, hconf = head_orientation(lm)
            rows.append({"i": i, "t": round(i / fps, 3), "box": [round(float(x), 4) for x in p["box"]],
                         "conf": round(p["conf"], 3), "body_yaw": round(yaw, 1), "lean": round(lean, 1),
                         "head_yaw": None if hy is None else round(hy, 3), "head_conf": round(hconf, 3),
                         "joints": {k: [round(float(lm[j, 0] / w), 4), round(float(lm[j, 1] / h), 4), round(float(lm[j, 3]), 2)]
                                    for k, j in JOINTS.items()}})
        sigs = [p["sig"] for p in fr.values() if p["sig"] is not None]
        result["tracks"].append({"track": t["id"], "role": "player_candidate" if rank == 0 else "other_person",
                                 "coverage": round(len(idx) / max(1, n), 3), "frames": rows,
                                 "signature": [round(float(x), 4) for x in np.mean(sigs, axis=0)] if sigs else None})
    result["player"] = summarise_player(result["tracks"][0], fps, cam_motion) if result["tracks"] else None
    return result


def summarise_player(track, fps, cam_motion):
    rows = track["frames"]
    if len(rows) < 2:
        return {"state": "unknown", "confidence": 0.1, "coverage": track["coverage"]}
    cx = np.array([(r["box"][0] + r["box"][2]) / 2 for r in rows]); cy = np.array([r["box"][3] for r in rows])
    hgt = np.array([r["box"][3] - r["box"][1] for r in rows]); t = np.array([r["t"] for r in rows])
    yaw = np.unwrap(np.radians([r["body_yaw"] for r in rows])); yaw = np.degrees(yaw)
    ank = np.array([r["joints"]["l_ankle"][1] - r["joints"]["r_ankle"][1] for r in rows])
    # walking cycle: alternating ankle height difference -> zero crossings
    zc = int(np.sum(np.diff(np.sign(ank - np.median(ank))) != 0))
    dur = max(1e-3, t[-1] - t[0])
    stride_hz = zc / 2 / dur
    yaw_change = float(yaw[-1] - yaw[0]); yaw_range = float(np.ptp(yaw))
    walking = stride_hz > 0.8 and track["coverage"] > 0.4
    turning = abs(yaw_change) > 50 or yaw_range > 80
    state = "turning" if turning and not walking else ("walking" if walking else "idle")
    if walking and turning: state = "walking_turning"
    if track["coverage"] < 0.4:
        state = "unknown"  # player not reliably tracked; never guess
    k = max(1, min(3, len(rows) // 3))
    return {"state": state, "stride_hz": round(stride_hz, 2), "yaw_change_deg": round(yaw_change, 1),
            "yaw_range_deg": round(yaw_range, 1), "screen_x": [round(float(cx[:k].mean()), 3), round(float(cx[-k:].mean()), 3)],
            "screen_foot_y": [round(float(cy[:k].mean()), 3), round(float(cy[-k:].mean()), 3)],
            "height": [round(float(hgt[:k].mean()), 3), round(float(hgt[-k:].mean()), 3)],
            "body_yaw": [round(float(yaw[:k].mean()), 1), round(float(yaw[-k:].mean()), 1)],
            "coverage": track["coverage"],
            "confidence": round(float(min(1.0, track["coverage"]) * np.mean([r["conf"] for r in rows])), 3)}
