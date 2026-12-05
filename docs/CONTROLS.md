# Controls

One input system; layouts only change names, artwork and default bindings.

| action | Xbox | PlayStation 5 | keyboard | touch |
|---|---|---|---|---|
| move Lucia | left stick | left stick | W A S D | LS |
| camera | right stick | right stick | arrow keys / I J K L | RS |
| interact | **X** | **Cross** | E / F | X / Cross button |
| confirm (menus) / skip cinematic | A | Cross | Enter / Space | tap |
| back / cancel | B | Circle | Esc / Backspace | B / Circle |
| restore default (menus) | X | Square | R | — |
| settings category | LB / RB | L1 / R1 | — | tabs |
| re-centre camera request | RS click | R3 | C | — |
| pause menu (any time, also during clips) | Menu | Options | Esc | ☰ |
| diagnostics overlay | View | Create | ` or F3 | ⧉ |

* Deadzones (radial, per stick), camera sensitivity, invert Y and vibration are in Settings → Controls.
* Buttons support press, hold (450 ms) and repeat; menus repeat on held D-pad/stick.
* Inputs arriving during a non-interruptible clip are buffered and applied when it ends (or if the stick is still held).
* Physical controllers are detected through the Gamepad API (standard mapping); DualSense/DualShock are recognised by
  vendor id/name and switch prompts to PlayStation artwork when Layout = Automatic. Disconnecting pauses gameplay.
* The on-screen controller (Xbox or PS5 artwork, drawn in-house) appears on touch devices. Opacity, size and positions are
  adjustable (Settings → Controls → Edit On-Screen Layout: drag, Back to finish).
* The default "X = interact" binding follows the brief. On Xbox that is the west button; on PlayStation it is Cross.
