# Coverage report (library v5, generated 2026-12-05 07:23 UTC)

Definition: verified = human-approved footage AND passed the in-browser seam test. Coverage % = verified / total requirements × 100.

| measure | count | % |
|---|---|---|
| footage | 28/39 | 71.8 |
| analysed | 28/39 | 71.8 |
| approved | 0/39 | 0.0 |
| engine_tested | 22/39 | 56.4 |
| verified | 0/39 | 0.0 |

## By category

| category | total | footage | analysed | approved | engine-tested | verified |
|---|---|---|---|---|---|---|
| mission_transitions | 3 | 3 | 3 | 0 | 2 | 0 |
| idle | 6 | 4 | 4 | 0 | 2 | 0 |
| camera_directions | 7 | 6 | 6 | 0 | 4 | 0 |
| camera_diagonals | 5 | 4 | 4 | 0 | 3 | 0 |
| character_movement | 8 | 4 | 4 | 0 | 4 | 0 |
| character_turning | 3 | 2 | 2 | 0 | 2 | 0 |
| character_camera_combos | 4 | 2 | 2 | 0 | 2 | 0 |
| interactions | 3 | 3 | 3 | 0 | 3 | 0 |

## Unsupported (no footage)

* `idle_window_left` — Idle with camera held left
* `idle_cell` — Idle while stopped inside the cell
* `cam_return_from_left` — Camera left → centre
* `cam_diag_down_left` — Look down-left at window (from centre)
* `move_backward_cell` — Walk backward inside the cell
* `move_right_cell` — Walk right inside the cell
* `move_window_forward` — Push forward at the window (step toward glass)
* `run_forward` — Run forward
* `turn_right_cell` — Turn right inside the cell
* `combo_look_right_after_turn` — Camera right after mission trigger
* `combo_walk_cam_right` — Walk forward while camera held right

## Library

* 50 uploaded clips, 7 recording, 114 segments recovered from the recording
* duplicate uploads detected: 7
* filename resolution claims contradicted by measurement: 0; fps claims contradicted: 25
* clips with an audio track: 80
* transition classes: {'acceptable': 4315, 'conditional': 5648, 'exact_continuation': 46, 'incompatible': 12381, 'strong': 2102}
* resolution-equivalent groups: 23

## Last in-browser gameplay test

2026-12-05T07:22:39Z · Chrome 158.0.8127.88 · library v5

* edges played: 20 — pass 20, review 0, fail 0
* input → first new frame: p50 33 ms, max 746 ms over 13 inputs (headless Chrome, local files)
* decoder errors: 0, buffering events: 1, page errors: 0

| edge | from → to | predicted | seam MAD | switch ms | result |
|---|---|---|---|---|---|
| after_zoey_walk_to_yolanda | pb_503a965b_0610000_0618000 → pb_503a965b_0618000_0621500 | exact_continuation 0.9 | 2.1 | 27 | pass |
| bunks_stop_at_zoey | pb_c7782d93c5 → pb_5235399553 | exact_continuation 0.9 | 7.7 | 12 | pass |
| curtain_stop_cam_left | pb_503a965b_0598000_0599000 → pb_0a60817cfd | exact_continuation 0.9 | 19.8 | 28 | pass |
| fl_ea42f7e8_0001866_0003066 | pb_ea42f7e8_0012266_0013466 → pb_ea42f7e8_0001866_0003066 | conditional 0.5481 | 46.9 | 93 | pass |
| fl_ea42f7e8_0010266_0011466 | pb_ea42f7e8_0011466_0012266_r → pb_ea42f7e8_0010266_0011466 | strong 0.8167 | 11.9 | 31 | pass |
| fl_ea42f7e8_0011466_0012266 | pb_ea42f7e8_0010266_0011466 → pb_ea42f7e8_0011466_0012266 | strong 0.9307 | 10.4 | 30 | pass |
| fl_ea42f7e8_0012266_0013466 | pb_ea42f7e8_0011466_0012266 → pb_ea42f7e8_0012266_0013466 | strong 0.9342 | 4.6 | 25 | pass |
| flr_ea42f7e8_0011466_0012266 | pb_ea42f7e8_0011466_0012266 → pb_ea42f7e8_0011466_0012266_r | acceptable 0.7897 | 2.4 | 9 | pass |
| leave_table | pb_503a965b_0621500_0664500 → pb_503a965b_0664500_0672833 | exact_continuation 0.9 | 2.1 | 41 | pass |
| lockers_walk_forward_stop | pb_0a60817cfd → pb_7928687d9d | exact_continuation 0.9 | 16.7 | 28 | pass |
| opening_part_1 | — → pb_503a965b_0172166_0230666 | —  | — | — | pass |
| table_walk_turn_left | pb_7928687d9d → pb_c7782d93c5 | exact_continuation 0.9881 | 1.7 | 27 | pass |
| turned_walk_forward | pb_f474d2cd2f → pb_5ea62b63d1 | exact_continuation 0.9209 | 2.4 | 12 | pass |
| walk_gap_stop | pb_5ea62b63d1 → pb_503a965b_0598000_0599000 | exact_continuation 0.9 | 11.4 | 38 | pass |
| window_idle_static | pb_503a965b_0172166_0230666 → pb_68cd6df6aa | —  | 48.8 | 41 | pass |
| window_look_right | pb_68cd6df6aa → pb_68f78a8f62 | strong 0.9748 | 4.8 | 32 | pass |
| window_turn_mission_trigger | pb_ea42f7e8_0001866_0003066 → pb_f474d2cd2f | —  | 34.5 | 32 | pass |
| yolanda_press_x | pb_503a965b_0618000_0621500 → pb_503a965b_0621500_0664500 | exact_continuation 0.9 | 14.2 | 27 | pass |
| zoey_conversation | pb_791f494859 → pb_503a965b_0610000_0618000 | exact_continuation 0.9884 | 1.6 | 21 | pass |
| zoey_press_x | pb_5235399553 → pb_791f494859 | exact_continuation 0.9542 | 5.5 | 11 | pass |
