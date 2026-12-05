# Asset naming

* **Asset id** (stable): `pb_<sha256[:10]>` for uploaded files; `pb_<sha256[:8]>_<startms>_<endms>` for segments cut
  from a recording. Ids never change when files are renamed; the same bytes always get the same id.
* **Uploaded filename** is kept verbatim (plus every alias it was uploaded under) and parsed into *claims*
  (`character_scene_action_details_resolution_fps.mp4`, e.g. `lucia_window_look_left_1080p_60fps.mp4`).
* **Measured values win for behaviour**: the variant labels (`v1080`, `v2160`, `p540`) come from the real pixel size.
  A file named `_4k_` that is 1080p gets no 4K variant; the disagreement is recorded.
* Idle classes in scene edges: `CONTINUOUS_IDLE`, `IDLE_EXTENSION`, `IDLE_VARIATION`.
* Camera actions are named by start and end position (`window_center_to_left`) in scene edges; semantic triggers use
  `CAM_LOOK_*`. Character actions use `MOVE_*`, `INTERACT`; cinematics use `AUTO`.
