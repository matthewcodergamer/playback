# Coverage report (library v3, generated 2026-12-05 06:16 UTC)

Definition: verified = human-approved footage AND passed the in-browser seam test. Coverage % = verified / total requirements × 100.

| measure | count | % |
|---|---|---|
| footage | 26/39 | 66.7 |
| analysed | 26/39 | 66.7 |
| approved | 0/39 | 0.0 |
| engine_tested | 21/39 | 53.8 |
| verified | 0/39 | 0.0 |

## By category

| category | total | footage | analysed | approved | engine-tested | verified |
|---|---|---|---|---|---|---|
| mission_transitions | 3 | 3 | 3 | 0 | 2 | 0 |
| idle | 6 | 2 | 2 | 0 | 2 | 0 |
| camera_directions | 7 | 6 | 6 | 0 | 4 | 0 |
| camera_diagonals | 5 | 4 | 4 | 0 | 2 | 0 |
| character_movement | 8 | 4 | 4 | 0 | 4 | 0 |
| character_turning | 3 | 2 | 2 | 0 | 2 | 0 |
| character_camera_combos | 4 | 2 | 2 | 0 | 2 | 0 |
| interactions | 3 | 3 | 3 | 0 | 3 | 0 |

## Unsupported (no footage)

* `idle_window_control` — Idle at window (control framing, centre)
* `idle_window_left` — Idle with camera held left
* `idle_window_right` — Idle with camera held right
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

* 50 uploaded clips, 5 recording, 62 segments recovered from the recording
* duplicate uploads detected: 7
* filename resolution claims contradicted by measurement: 0; fps claims contradicted: 25
* clips with an audio track: 56
* transition classes: {'acceptable': 1355, 'conditional': 2081, 'exact_continuation': 46, 'incompatible': 6466, 'strong': 972}
* resolution-equivalent groups: 20

## Last in-browser gameplay test

2026-12-05T06:14:34Z · Chrome 158.0.8127.88 · library v3

* edges played: 22 — pass 22, review 0, fail 0
* input → first new frame: p50 33 ms, max 161 ms over 14 inputs (headless Chrome, local files)
* decoder errors: 0, buffering events: 4, page errors: 0

| edge | from → to | predicted | seam MAD | switch ms | result |
|---|---|---|---|---|---|
| after_zoey_walk_to_yolanda | pb_503a965b_0610000_0618000 → pb_503a965b_0618000_0621500 | exact_continuation 0.9 | 2.1 | 10 | pass |
| bunks_stop_at_zoey | pb_c7782d93c5 → pb_5235399553 | exact_continuation 0.9 | 7.7 | 33 | pass |
| curtain_stop_cam_left | pb_503a965b_0598000_0599000 → pb_0a60817cfd | exact_continuation 0.9 | 19.8 | 26 | pass |
| fl_ea42f7e8_0001866_0003066 | pb_884b3d6ea5 → pb_ea42f7e8_0001866_0003066 | conditional 0.6873 | 35.5 | 12 | pass |
| fl_ea42f7e8_0017866_0018666 | pb_daa794d5fc → pb_ea42f7e8_0017866_0018666 | strong 0.9968 | 8.3 | 17 | pass |
| leave_table | pb_503a965b_0621500_0664500 → pb_503a965b_0664500_0672833 | exact_continuation 0.9 | 1.9 | 11 | pass |
| lockers_walk_forward_stop | pb_0a60817cfd → pb_7928687d9d | exact_continuation 0.9 | 16.7 | 10 | pass |
| opening_part_1 | — → pb_503a965b_0172166_0230666 | —  | — | — | pass |
| table_walk_turn_left | pb_7928687d9d → pb_c7782d93c5 | exact_continuation 0.9881 | 1.7 | 26 | pass |
| turned_walk_forward | pb_f474d2cd2f → pb_5ea62b63d1 | exact_continuation 0.9209 | 2.4 | 11 | pass |
| walk_gap_stop | pb_5ea62b63d1 → pb_503a965b_0598000_0599000 | exact_continuation 0.9 | 11.4 | 39 | pass |
| window_center_to_up | pb_cfa7eb9983 → pb_daa794d5fc | acceptable 0.7369 | 25.4 | 25 | pass |
| window_center_to_up_right | pb_14507d0ecc → pb_4331ad1768 | strong 0.9742 | 2.8 | 27 | pass |
| window_idle_static | pb_503a965b_0172166_0230666 → pb_68cd6df6aa | —  | 48.6 | 56 | pass |
| window_look_right | pb_68cd6df6aa → pb_68f78a8f62 | strong 0.9748 | 4.9 | 16 | pass |
| window_right_to_center | pb_68f78a8f62 → pb_cfa7eb9983 | exact_continuation 0.9522 | 2 | 27 | pass |
| window_turn_mission_trigger | pb_ea42f7e8_0001866_0003066 → pb_f474d2cd2f | —  | 34.5 | 44 | pass |
| window_up_right_to_center | pb_4331ad1768 → pb_884b3d6ea5 | exact_continuation 0.9 | 9 | 10 | pass |
| window_up_to_center | pb_ea42f7e8_0017866_0018666 → pb_14507d0ecc | strong 0.9889 | 4.4 | 37 | pass |
| yolanda_press_x | pb_503a965b_0618000_0621500 → pb_503a965b_0621500_0664500 | exact_continuation 0.9 | 14.2 | 28 | pass |
| zoey_conversation | pb_791f494859 → pb_503a965b_0610000_0618000 | exact_continuation 0.9884 | 1.6 | 39 | pass |
| zoey_press_x | pb_5235399553 → pb_791f494859 | exact_continuation 0.9542 | 5.5 | 27 | pass |
