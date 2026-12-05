# Coverage report (library v4, generated 2026-12-05 06:53 UTC)

Definition: verified = human-approved footage AND passed the in-browser seam test. Coverage % = verified / total requirements × 100.

| measure | count | % |
|---|---|---|
| footage | 26/39 | 66.7 |
| analysed | 26/39 | 66.7 |
| approved | 0/39 | 0.0 |
| engine_tested | 22/39 | 56.4 |
| verified | 0/39 | 0.0 |

## By category

| category | total | footage | analysed | approved | engine-tested | verified |
|---|---|---|---|---|---|---|
| mission_transitions | 3 | 3 | 3 | 0 | 2 | 0 |
| idle | 6 | 2 | 2 | 0 | 2 | 0 |
| camera_directions | 7 | 6 | 6 | 0 | 4 | 0 |
| camera_diagonals | 5 | 4 | 4 | 0 | 3 | 0 |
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

* 50 uploaded clips, 6 recording, 72 segments recovered from the recording
* duplicate uploads detected: 7
* filename resolution claims contradicted by measurement: 0; fps claims contradicted: 25
* clips with an audio track: 67
* transition classes: {'acceptable': 1849, 'conditional': 2566, 'exact_continuation': 46, 'incompatible': 7228, 'strong': 1421}
* resolution-equivalent groups: 21

## Last in-browser gameplay test

2026-12-05T06:50:47Z · Chrome 158.0.8127.88 · library v4

* edges played: 28 — pass 26, review 2, fail 0
* input → first new frame: p50 45 ms, max 172 ms over 14 inputs (headless Chrome, local files)
* decoder errors: 0, buffering events: 7, page errors: 0

| edge | from → to | predicted | seam MAD | switch ms | result |
|---|---|---|---|---|---|
| after_zoey_walk_to_yolanda | pb_503a965b_0610000_0618000 → pb_503a965b_0618000_0621500 | exact_continuation 0.9 | 2.1 | 42 | pass |
| bunks_stop_at_zoey | pb_c7782d93c5 → pb_5235399553 | exact_continuation 0.9 | 7.7 | 28 | pass |
| curtain_stop_cam_left | pb_503a965b_0598000_0599000 → pb_0a60817cfd | exact_continuation 0.9 | 19.8 | 42 | pass |
| fl_53e70325_0023600_0024800 | pb_ea42f7e8_0021666_0022766 → pb_53e70325_0023600_0024800 | conditional 0.5844 | 38.4 | 53 | pass |
| fl_53e70325_0032400_0032800 | pb_14507d0ecc → pb_53e70325_0032400_0032800 | —  | 38.9 | — | review |
| fl_d4895557_0009816_0010916 | pb_68f78a8f62 → pb_d4895557_0009816_0010916 | strong 0.8086 | 14.9 | — | pass |
| fl_d4895557_0010916_0012016 | pb_d4895557_0009816_0010916 → pb_d4895557_0010916_0012016 | strong 0.9069 | 7.3 | — | pass |
| fl_ea42f7e8_0014666_0015866 | pb_53e70325_0032400_0032800 → pb_ea42f7e8_0014666_0015866 | acceptable 0.7267 | 20.5 | — | pass |
| fl_ea42f7e8_0017066_0017866 | pb_d4895557_0010916_0012016 → pb_ea42f7e8_0017066_0017866 | strong 0.8818 | 16.6 | — | pass |
| fl_ea42f7e8_0017866_0018666 | pb_daa794d5fc → pb_ea42f7e8_0017866_0018666 | strong 0.9968 | 8.3 | 19 | pass |
| fl_ea42f7e8_0021666_0022766 | pb_4331ad1768 → pb_ea42f7e8_0021666_0022766 | strong 0.9554 | 6.6 | 40 | pass |
| leave_table | pb_503a965b_0621500_0664500 → pb_503a965b_0664500_0672833 | exact_continuation 0.9 | 2 | 18 | pass |
| lockers_walk_forward_stop | pb_0a60817cfd → pb_7928687d9d | exact_continuation 0.9 | 16.7 | 41 | pass |
| opening_part_1 | — → pb_503a965b_0172166_0230666 | —  | — | — | pass |
| table_walk_turn_left | pb_7928687d9d → pb_c7782d93c5 | exact_continuation 0.9881 | 1.7 | 26 | pass |
| turned_walk_forward | pb_f474d2cd2f → pb_5ea62b63d1 | exact_continuation 0.9209 | 2.4 | 28 | pass |
| walk_gap_stop | pb_5ea62b63d1 → pb_503a965b_0598000_0599000 | exact_continuation 0.9 | 11.4 | 18 | pass |
| window_center_to_left | pb_14507d0ecc → pb_465019f25b | —  | 39.2 | — | review |
| window_center_to_up | pb_465019f25b → pb_daa794d5fc | exact_continuation 0.9503 | 2.5 | 26 | pass |
| window_center_to_up_right | pb_ea42f7e8_0017866_0018666 → pb_4331ad1768 | strong 0.8803 | 14.6 | 26 | pass |
| window_idle_static | pb_503a965b_0172166_0230666 → pb_68cd6df6aa | —  | 48.8 | 36 | pass |
| window_look_right | pb_68cd6df6aa → pb_68f78a8f62 | strong 0.9748 | 6.3 | 45 | pass |
| window_right_to_center | pb_68f78a8f62 → pb_cfa7eb9983 | exact_continuation 0.9522 | 2 | 26 | pass |
| window_turn_mission_trigger | pb_53e70325_0023600_0024800 → pb_f474d2cd2f | —  | 40.1 | 45 | pass |
| window_up_to_center | pb_4331ad1768 → pb_14507d0ecc | —  | 18.9 | 40 | pass |
| yolanda_press_x | pb_503a965b_0618000_0621500 → pb_503a965b_0621500_0664500 | exact_continuation 0.9 | 14.2 | 34 | pass |
| zoey_conversation | pb_791f494859 → pb_503a965b_0610000_0618000 | exact_continuation 0.9884 | 1.6 | 35 | pass |
| zoey_press_x | pb_5235399553 → pb_791f494859 | exact_continuation 0.9542 | 5.5 | 42 | pass |
