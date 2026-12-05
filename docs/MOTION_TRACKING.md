# Motion tracking (offline, `pipeline/playback_pipeline/analyze`)

All expensive analysis runs offline once per asset; the browser only reads the stored results.

| component | implementation | status |
|---|---|---|
| CameraMotionEstimator / OpticalFlowAnalyzer | Shi-Tomasi features + pyramidal Lucas-Kanade on 320×180 grey, RANSAC similarity fit per frame (`camera.py`) | implemented, measured on every clip |
| CharacterDetector | MediaPipe person detector (ONNX, OpenCV Zoo, Apache-2.0) via onnxruntime | implemented |
| PoseEstimator / SkeletonTracker | MediaPipe BlazePose (33 landmarks, ONNX) per detected person; IoU track association | implemented |
| BodyOrientationTracker | torso yaw/lean from BlazePose world landmarks | implemented (low confidence) |
| HeadOrientationTracker | nose position between ears, visibility-weighted | implemented (low confidence) |
| CharacterReIdentifier | HS colour signature of the torso polygon, stored per track | partial: signatures stored, no automatic name assignment |
| MotionAnalyzer | walking cycle from alternating ankle height, turning from yaw change | partial (see limits) |
| SceneBoundaryDetector | HSV histogram Bhattacharyya distance + black-frame detection | implemented |
| UI/overlay detector | bright, low-saturation, temporally static pixels per screen region | heuristic, confidence 0.4 |
| Temporal alignment | 64×36 normalised-correlation search of clips inside recordings (`align.py`) | implemented; v1 located 37 clips |
| MotionContinuityValidator / TransitionMatcher | see TRANSITIONS.md | implemented |

## What is measured vs claimed
* Camera: apparent yaw/pitch/zoom in frame-widths, cumulative curves, motion phases, start/end velocities, confidence
  (RANSAC inlier ratio). Labels such as `CAM_LOOK_RIGHT` are derived and compared with the filename claim
  (exact / partial / disagrees). No 3D camera pose is claimed.
* Character: per sampled frame (10 fps) bounding box, 13 key joints (screen space, with visibility), body yaw, head yaw;
  per clip a player summary (state, stride frequency, yaw change, screen position, height). The player track is the
  person present most often, nearest the horizontal centre and largest.

## Known weaknesses (measured, not hidden)
* Lucia is usually framed from behind at close range; the body is truncated and the detector often misses her or locks
  onto another inmate. When the player track covers < 40 % of frames the state is reported as `unknown` instead of guessed.
  In v1 most clips report `unknown` character state. Better: a detector fine-tuned on third-person back views, or
  segmentation-based tracking.
* Identity (Lucia vs Zoey vs Yolanda) is not assigned automatically. Other people are reported as `other_person` with
  colour signatures for review.
* World-space movement is not estimated (single view, no depth).
