# Architecture

```
PLAYER INPUT (touch controller | Gamepad API | keyboard)
  → InputManager (web/js/input/input.js): deadzones, sensitivity, 8-way directions, press/hold/release/repeat
  → semantic actions: MOVE_* (left stick)  CAM_LOOK_* (right stick)  INTERACT / CANCEL / SECONDARY / CAM_RETURN_TO_CENTER
  → Engine (web/js/engine/engine.js) — transition coordinator over separate state dimensions:
       scene {beat, history} · character {state} · camera {pos, moving} · interaction {available} · playback {asset, edge, next, buffering, holding}
  → scene graph lookup (config/scenes/*.json): edges from the current beat whose cam_from matches the camera position
  → Selector (engine/selector.js): candidate footage for the edge, ranked by the offline transition score from the clip on screen
  → AssetLoader (media/loader.js) → VideoStage (media/player.js) double-buffered <video> pool
  → end state of the edge is committed when the clip ends → next idle / auto / buffered action
```

## Why a scene graph instead of one huge state machine
Beats are chronological gates (window → mission trigger → walk → stop → …). Within a beat, edges are labelled
with the semantic action that triggers them, the camera position they start from (`cam_from`) and the state they
end in (`cam_to`, `char_to`, `to`). Camera and character are independent dimensions: a right-stick action can only
match camera edges, a left-stick action only movement edges. Adding footage means adding an edge or another asset
to an existing edge — the engine code does not change.

Edge flags: `interruptible` (default true: idles can be cut into), `lock_input` (conversations/cutscenes),
`skippable` + `skip_to`, `accepts` (input aliases), `prompt` (context prompt), `method` (override transition).

## Playback
* Clips are fetched as bytes (progress, SHA-256 check, retries) into Cache Storage and played from blob URLs, so a
  switch never waits on the network.
* The stage keeps 4 `<video>` elements. Likely next clips (auto chain, then whatever the player is holding, then idle)
  are decoded to their first frame ahead of time. A switch only swaps visibility after the new element has
  presented a frame (`requestVideoFrameCallback`), so there is no black flash.
* Unsupported input never breaks playback: the action is logged (asset browser → Missing), a notice is shown if
  enabled, and the current clip keeps playing. If a state has no idle footage, the last frame is held.

## Interface
`web/js/ui/*`: start gate (needed for audio/fullscreen user activation), brightness calibration, controller-layout
chooser, main menu over live footage, settings (6 categories, all functional), pause (exact-timestamp resume),
loading (real byte progress), downloads/storage, HUD prompts with per-controller glyphs, diagnostics overlay,
rotate-to-landscape screen. The UI is DOM over the video; nothing is baked into footage. Visual direction is
original (fonts: Barlow Condensed + Kumbh Sans, OFL), inspired by — not copied from — the reference site.

## Offline pipeline (`pipeline/playback_pipeline`)
ingest → variants → analyze (camera, character pose, scenes, UI overlay, boundary descriptors) → align (locate clips
in recordings) → segment (shots in recordings) / extract (cut new segments) → transitions → coverage → export.
SQLite registry with migrations; `library/registry.json` is the committed, restorable backup.
