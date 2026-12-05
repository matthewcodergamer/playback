# Scene timeline — Prologue, prison (`config/scenes/prologue_prison.json`)

Source times refer to the full playthrough `pb_503a965bcd` (857 s, 1080p30, no audio). Every uploaded clip on the
main path was located in it by frame matching (score ≥ 0.95), which fixed the true order and showed where pieces were missing.

| source time | beat / edge | footage | notes |
|---|---|---|---|
| 0 – 170 s | — | game's own setup menus | reference only, not used |
| 172.2 – 560.0 s | `opening_1..7` (AUTO, skippable) | segments recovered from the playthrough | title card → opening scenes → credits → flashback |
| 560.0 – 573.0 s | `intro` → `window` | `pb_426d3bbbeb` (2160p) / `pb_fbfa0a6f29` (1080p) | PROLOGUE title over Lucia at the window |
| 571 – 577 s | window idle (`center_wide`) | static 4 s, extension 6 s | subtitle baked into the source |
| 575/576 – 581 s | `CAM_LOOK_RIGHT` center_wide → right | two takes of the look-right | measured: right with slight downward tilt |
| 580 – 585 s | `CAM_LOOK_LEFT` right → center | right-to-center | control framing; in-game help prompt appears |
| 585 – 586 s | `CAM_LOOK_LEFT` center → left | slight center-to-left | |
| 586 – 589 s | `CAM_LOOK_UP` (left/center) → up | look up | exact continuation of the previous clip |
| 589 – 590 s | `CAM_LOOK_DOWN` up → center | look down | |
| 590 – 592 s | `CAM_LOOK_UP_RIGHT` center → up_right | | |
| 592 – 593 s | `CAM_LOOK_DOWN_LEFT` up_right → center | 2160p only | |
| 593 – 595 s | `MOVE_BACKWARD` window → turned | major turn / mission trigger | "Uhh, sorry about that." |
| 595 – 598 s | `MOVE_FORWARD` turned → walk_gap | walk forward | contains a camera cut (window → cell) |
| 598 – 599 s | `AUTO` walk_gap → curtain | **recovered** | was missing between two uploaded clips |
| 599 – 600 s | `CAM_LOOK_LEFT` curtain → lockers | stop, camera center → left | |
| 600 – 604 s | `MOVE_FORWARD` lockers → table_area | walk forward and stop (camera left) | |
| 604 – 606 s | `MOVE_FORWARD_LEFT` table_area → bunks | walk forward, turn left | 2160p only (the "1080p" upload is the same bytes) |
| 606 – 608 s | `MOVE_FORWARD` bunks → zoey | stop at Zoey, turn | |
| 608 – 610 s | `INTERACT` zoey → zoey_talk | press X, talk to Zoey | locks input |
| 610 – 618 s | `AUTO` | **recovered** Zoey conversation | |
| 618 – 621.5 s | `MOVE_FORWARD` after_zoey → yolanda | **recovered** walk to the table | ends on the in-game TALK prompt |
| 621.5 – 664.5 s | `INTERACT` yolanda → leave_table | **recovered** Yolanda conversation | uninterrupted; input suspended |
| 664.5 – 672.8 s | `AUTO` → end_of_footage | **recovered** leaving the table | end card follows |

Not linked: the second Yolanda take (`pb_bd9278ad32`, `pb_d51ef9f783`, `pb_7c894b22a2`, `pb_0c0215ae0c`, `pb_e3e8deb371`,
`pb_6cf28e8073`) — a different recording; best join from the main take scores incompatible (0.30). Excluded from play:
four idle clips with third-party video overlays (timestamps, PS5 logo, captions).

The documented order in the brief (mission triggered → walk → stop → camera centre to left → walk again → stop → walk
and turn left → stop at person → X with Zoey) matches the footage. One correction: "stop" after the first walk is a
separate 1 s of footage (598–599 s) that was not in the uploads; it is now recovered.
