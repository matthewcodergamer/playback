"""Unit tests for the offline pipeline (run: pytest tests/unit)."""
import json, os, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))


def make_video(path, seconds=1.0, size="320x180", rate=30, color="testsrc"):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"{color}=size={size}:rate={rate}:duration={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def test_labels_parse_claims():
    from playback_pipeline import labels
    c = labels.parse("lucia_window_char_stationary_cam_look_right_4k_60fps_2.mp4")
    assert c["resolution"] == 2160 and c["fps"] == 60 and "CAM_CENTER_TO_RIGHT" in c["cam_actions"] and c["duplicate_suffix"]
    c = labels.parse("lucia_after_turn_left_again_press_x_interact_talk_to_zoey_1080p_60fps.mp4")
    assert "INTERACT" in c["char_actions"] and c["interaction_target"] == "zoey"
    assert labels.parse("lucia_window_idle_extended_overlay_1080p_60fps.mp4")["overlay"] is True


def test_safe_extract_rejects_traversal_and_skips_non_media(tmp_path):
    from playback_pipeline.ingest import safe_extract
    vid = tmp_path / "a.mp4"; make_video(vid, 0.2)
    z = tmp_path / "x.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(vid, "clips/a.mp4"); zf.writestr("../../evil.mp4", b"x"); zf.writestr("notes.txt", "hi"); zf.writestr("__MACOSX/._a.mp4", b"x")
    out = safe_extract(z, tmp_path / "out")
    names = [p.name for p, _, _ in out]
    assert names == ["a.mp4"]
    assert not (tmp_path.parent / "evil.mp4").exists()


def test_editlist_window_on_plain_file(tmp_path):
    from playback_pipeline import mp4edit, media
    v = tmp_path / "p.mp4"; make_video(v, 1.0)
    w = mp4edit.presented_window(v)
    assert w is None or abs(w[0]) < 0.1
    vf, _ = media.window_filter(v, 30, ss=0.5, to=1.0)
    assert "gte(n,15)" in vf[0] and "lt(n,30)" in vf[0]


def run_pipeline(root, *args):
    env = dict(os.environ, PLAYBACK_ROOT=str(root), PLAYBACK_DB=str(root / "assets/cache/t.db"))
    return subprocess.run([sys.executable, "-m", "playback_pipeline", *args], cwd=ROOT / "pipeline", env=env, capture_output=True, text=True, check=True).stdout


def test_ingest_is_incremental_and_dedupes(tmp_path):
    root = tmp_path / "repo"; (root / "config/scenes").mkdir(parents=True); (root / "config/requirements").mkdir(parents=True)
    a = tmp_path / "lucia_window_idle_continuous_1080p_60fps.mp4"; make_video(a, 0.5)
    b = tmp_path / "copy_of_same.mp4"; b.write_bytes(a.read_bytes())
    out = json.loads(run_pipeline(root, "ingest", str(a)))
    assert out["version"] == 1 and len(out["added"]) == 1
    out2 = json.loads(run_pipeline(root, "ingest", str(b)))
    assert out2["version"] == 2 and out2["added"] == [] and len(out2["duplicates"]) == 1
    stored = list((root / "assets/originals").rglob("*.mp4"))
    assert len(stored) == 1 and (stored[0].stat().st_mode & 0o222) == 0    # immutable original (read-only bits)
    out3 = json.loads(run_pipeline(root, "ingest", str(a)))
    assert out3["added"] == []


def test_transition_classes_from_descriptors():
    from playback_pipeline import transitions
    from playback_pipeline.analyze import descriptors
    img = (np.random.default_rng(0).random((180, 320, 3)) * 255).astype(np.uint8)
    other = np.roll(img, 120, axis=1) // 3
    d_same, d_other = descriptors.frame_desc(img), descriptors.frame_desc(other)
    mk = lambda first, last, align=None: {"boundary": {"first": first, "last": last, "first_cam_velocity": [0, 0], "last_cam_velocity": [0, 0]}, "alignment": align or {}}
    s, k, m, c = transitions.score(mk(d_same, d_same, {"r": {"status": "matched", "start": 0, "end": 2}}), mk(d_same, d_same, {"r": {"status": "matched", "start": 2, "end": 3}}))
    assert k == "exact_continuation" and c["gap_s"] == 0
    s2, k2, *_ = transitions.score(mk(d_same, d_same), mk(d_other, d_other))
    assert k2 in ("incompatible", "conditional") and s2 < s


def test_camera_estimator_detects_pan_direction():
    from playback_pipeline.analyze import camera
    rng = np.random.default_rng(1); base = (rng.random((180, 600)) * 255).astype(np.uint8)
    import cv2
    base = cv2.GaussianBlur(base, (5, 5), 0)
    frames = np.stack([base[:, 100 + 4 * i: 420 + 4 * i] for i in range(30)])   # content slides left => camera turns right
    m = camera.estimate(frames); s = camera.summarize(m, 30)
    assert s["total_yaw"] > 0.2 and s["label"] == "CAM_LOOK_RIGHT"


def test_coverage_counts_each_requirement_once(tmp_path, monkeypatch):
    from playback_pipeline import config, coverage, db
    monkeypatch.setattr(config, "CONFIG", tmp_path / "config"); monkeypatch.setattr(config, "WEB_DATA", tmp_path / "web")
    monkeypatch.setattr(config, "LIBRARY", tmp_path / "lib"); monkeypatch.setattr(config, "REVIEWS", tmp_path / "lib/reviews.json")
    (tmp_path / "config/scenes").mkdir(parents=True); (tmp_path / "config/requirements").mkdir(parents=True)
    (tmp_path / "config/scenes/s.json").write_text(json.dumps({"id": "s", "edges": [
        {"id": "e1", "from": "w", "action": "CAM_LOOK_RIGHT", "assets": ["a1", "a2"]}, {"id": "e2", "from": "w", "action": "CAM_LOOK_RIGHT", "assets": ["a3"]}]}))
    (tmp_path / "config/requirements/r.json").write_text(json.dumps({"scene": "s", "requirements": [
        {"id": "r1", "category": "cam", "label": "right", "actions": ["CAM_LOOK_RIGHT"]}, {"id": "r2", "category": "cam", "label": "left", "actions": ["CAM_LOOK_LEFT"]}]}))
    con = db.connect(tmp_path / "c.db")
    for a in ("a1", "a2", "a3"):
        con.execute("INSERT INTO assets(asset_id, kind) VALUES(?, 'clip')", (a,))
    con.commit(); monkeypatch.setattr(db, "connect", lambda *x, **k: con)
    out = coverage.run()
    assert out["summary"]["totals"] == {"total": 2, "footage": 1, "analysed": 0, "approved": 0, "engine_tested": 0, "verified": 0}
    assert out["summary"]["percent"]["verified"] == 0.0 and out["summary"]["unsupported"] == ["r2"]
