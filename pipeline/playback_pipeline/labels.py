"""Parse the descriptive filenames supplied with footage into *claimed* labels.

Claims are never trusted blindly: ingest compares them with measured metadata and analysis, and
records disagreements for review."""
import re

CHAR_TOKENS = {"lucia": "lucia", "zoey": "zoey", "yolanda": "yolanda", "jason": "jason"}
SCENES = [("prison", "prison"), ("window", "prison_window")]


def parse(name):
    n = name.lower()
    n = re.sub(r"\.mp4.*$", "", n)
    c = {"raw": name}
    m = re.search(r"(4k|2160p|1080p|720p)", n)
    c["resolution"] = {"4k": 2160, "2160p": 2160, "1080p": 1080, "720p": 720}[m.group(1)] if m else None
    m = re.search(r"(\d{2})fps|_(60|30)(?:_|$)", n)
    c["fps"] = int(m.group(1) or m.group(2)) if m else None
    c["characters"] = sorted({v for k, v in CHAR_TOKENS.items() if k in n})
    c["scene"] = "prologue_prison"
    c["location"] = "window" if "window" in n else ("yard_corridor" if "post_mission" in n or "after_" in n or "mission_triggered" in n else None)
    c["overlay"] = "overlay" in n
    c["duplicate_suffix"] = bool(re.search(r"_2$|_2_|\(\d\)", n))
    c["full_recording"] = "playthrough" in n or "part_1_prologue" in n
    c["intro"] = n.startswith("intro") or "part_1_prologue" in n

    char = []
    if "stationary" in n or "idle" in n or "cam_static" in n: char.append("CHAR_IDLE")
    if "idle_extension" in n or "idle_extended" in n: char.append("IDLE_EXTENSION")
    if "major_turn" in n or "mission_trigger_" in n and "major" in n: char.append("CHAR_TURN_AROUND")
    if "walk_forward" in n: char.append("CHAR_WALK_FORWARD")
    if "stop" in n: char.append("CHAR_STOP")
    if "turn_left" in n: char.append("CHAR_TURN_LEFT")
    if "press_x" in n or "interact" in n or "talk_to" in n: char.append("INTERACT")
    if "cutscene" in n: char.append("CUTSCENE")
    c["char_actions"] = char

    cam = []
    pairs = [("center_to_left", "CAM_CENTER_TO_LEFT"), ("right_to_center", "CAM_RIGHT_TO_CENTER"),
             ("center_to_upright", "CAM_CENTER_TO_UP_RIGHT"), ("center_to_up", "CAM_CENTER_TO_UP"),
             ("up_to_center", "CAM_UP_TO_CENTER"), ("lookdowntorcenter_topright", "CAM_UP_RIGHT_TO_CENTER"),
             ("look_right_after_center", "CAM_CENTER_TO_RIGHT"), ("look_right", "CAM_CENTER_TO_RIGHT"),
             ("cam_left", "CAM_HOLD_LEFT"), ("cam_static", "CAM_HOLD_CENTER")]
    for k, v in pairs:
        if k in n and not any(v2 == v for v2 in cam):
            if k == "center_to_up" and "center_to_upright" in n: continue
            cam.append(v)
            if k in ("look_right_after_center",): break
    c["cam_actions"] = cam
    c["interaction_target"] = next((x for x in ("zoey", "yolanda") if x in n), None)
    return c
