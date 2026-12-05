// InputManager: merges keyboard, physical gamepads and the touch controller into one normalised state,
// then derives *semantic* actions. Left stick = character, right stick = camera: separate dimensions.
import { bus } from '../core/bus.js';
import { settings } from '../core/settings.js';
import { BTN, LAYOUTS } from './glyphs.js';

const DIRS8 = ['FORWARD', 'FORWARD_RIGHT', 'RIGHT', 'BACKWARD_RIGHT', 'BACKWARD', 'BACKWARD_LEFT', 'LEFT', 'FORWARD_LEFT'];
const CAM8 = ['UP', 'UP_RIGHT', 'RIGHT', 'DOWN_RIGHT', 'DOWN', 'DOWN_LEFT', 'LEFT', 'UP_LEFT'];

export function radial(x, y, dz, curve = 1) {
  const m = Math.hypot(x, y);
  if (m < dz) return { x: 0, y: 0, m: 0 };
  const k = Math.min(1, (m - dz) / (1 - dz)) ** curve / m;
  return { x: x * k, y: y * k, m: Math.min(1, (m - dz) / (1 - dz)) };
}
export function dir8(x, y, names) {          // y up = negative screen y, so invert
  const a = (Math.atan2(x, -y) * 180 / Math.PI + 360 + 22.5) % 360;
  return names[Math.floor(a / 45)];
}

class InputManager {
  constructor() {
    this.keys = new Set(); this.tapped = new Set();   // tapped: pressed since last poll (sub-frame taps still count)
    this.touch = { ls: { x: 0, y: 0 }, rs: { x: 0, y: 0 }, buttons: new Set() };
    this.touchTapped = new Set();   // touch presses since last poll: a tap shorter than one frame still registers
    this.rest = {};                 // per-gamepad resting axis values (calibrated on first sight)
    this.prevButtons = new Set();
    this.state = { ls: { x: 0, y: 0, m: 0 }, rs: { x: 0, y: 0, m: 0 }, buttons: new Set() };
    this.enabled = { gameplay: false, menu: true };
    this.device = 'keyboard'; this.padFamily = null; this.pads = {};
    this.held = new Map(); this.repeatAt = new Map();
    this.lastMove = null; this.lastCam = null;
    addEventListener('keydown', e => { if (e.repeat) return; this.keys.add(e.code); this.tapped.add(e.code); this.setDevice('keyboard'); if (this.keyBlocks(e)) e.preventDefault(); });
    addEventListener('keyup', e => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
    addEventListener('gamepadconnected', e => { this.pads[e.gamepad.index] = e.gamepad.id; bus.emit('pad', { connected: true, id: e.gamepad.id }); });
    addEventListener('gamepaddisconnected', e => { delete this.pads[e.gamepad.index]; delete this.rest[e.gamepad.index]; bus.emit('pad', { connected: false, id: e.gamepad.id }); });
    const loop = () => { this.poll(); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }
  keyBlocks(e) { return ['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code) && this.enabled.gameplay; }
  setDevice(d, family) {
    if (d === this.device && family === this.padFamily) return;
    this.device = d; if (family) this.padFamily = family;
    bus.emit('device', { device: d, family: this.layoutKey() });
  }
  layoutKey() {
    const s = settings.get('controllerLayout');
    if (s !== 'auto') return s;
    return this.device === 'gamepad' && this.padFamily ? this.padFamily : (this.device === 'touch' ? 'xbox' : 'xbox');
  }
  binding(sem) { return (settings.get('bindings')?.[this.layoutKey()]?.[sem]) ?? LAYOUTS[this.layoutKey()].bind[sem]; }

  readKeyboard() {
    const has = c => this.keys.has(c) || this.tapped.has(c);
    const k = c => has(c) ? 1 : 0;
    const ls = { x: k('KeyD') - k('KeyA'), y: k('KeyS') - k('KeyW') };
    const rs = { x: k('ArrowRight') - k('ArrowLeft') + k('KeyL') - k('KeyJ'), y: k('ArrowDown') - k('ArrowUp') + k('KeyK') - k('KeyI') };
    const b = new Set();
    const L = this.layoutKey();
    if (has('KeyE') || has('KeyF')) b.add(this.binding('INTERACT'));
    if (has('Enter') || has('Space')) b.add(BTN.SOUTH);
    if (has('Escape')) b.add(BTN.MENU);
    if (has('Backspace')) b.add(BTN.EAST);
    if (has('KeyQ')) b.add(BTN.WEST);
    if (has('KeyR')) b.add(BTN.NORTH);
    if (has('KeyC')) b.add(BTN.RS);
    if (has('Backquote') || has('F3')) b.add(BTN.VIEW);
    if (has('ShiftLeft')) b.add(BTN.LB);
    this.tapped.clear();
    void L;
    return { ls, rs, b };
  }
  touchTap(b) { this.touchTapped.add(b); }
  readPads() {
    const out = { ls: { x: 0, y: 0 }, rs: { x: 0, y: 0 }, b: new Set(), active: false };
    for (const gp of navigator.getGamepads?.() || []) {
      // Only standard-mapped pads: non-standard devices (some phones expose sensors/remotes as gamepads)
      // can report triggers on axes 2/3 resting at -1, which used to hold the camera stick permanently.
      if (!gp || gp.mapping !== 'standard') continue;
      const r = this.rest[gp.index] ||= gp.axes.map(v => (Math.abs(v) > 0.5 ? v : 0));
      const ax = gp.axes.map((v, i) => v - (r[i] || 0));
      const any = gp.buttons.some(b => b.pressed) || ax.some(a => Math.abs(a) > 0.35);
      if (any) {
        out.active = true;
        const fam = /054c|playstation|dualsense|dualshock|wireless controller/i.test(gp.id) ? 'ps5' : 'xbox';
        this.setDevice('gamepad', fam);
      }
      out.ls.x += ax[0] || 0; out.ls.y += ax[1] || 0; out.rs.x += ax[2] || 0; out.rs.y += ax[3] || 0;
      gp.buttons.forEach((b, i) => { if (b.pressed || b.value > 0.5) out.b.add(i); });
    }
    return out;
  }
  poll() {
    const kb = this.readKeyboard(), gp = this.readPads(), t = this.touch;
    const clamp = v => Math.max(-1, Math.min(1, v));
    const pre = new Set([...gp.b, ...t.buttons]); const dpx = this.enabled.gameplay ? (pre.has(BTN.RIGHT) ? 1 : 0) - (pre.has(BTN.LEFT) ? 1 : 0) : 0;
    const dpy = this.enabled.gameplay ? (pre.has(BTN.DOWN) ? 1 : 0) - (pre.has(BTN.UP) ? 1 : 0) : 0;   // D-pad doubles as digital movement in gameplay
    const lsRaw = { x: clamp(kb.ls.x + gp.ls.x + t.ls.x + dpx), y: clamp(kb.ls.y + gp.ls.y + t.ls.y + dpy) };
    const rsRaw = { x: clamp(kb.rs.x + gp.rs.x + t.rs.x), y: clamp(kb.rs.y + gp.rs.y + t.rs.y) };
    const ls = radial(lsRaw.x, lsRaw.y, settings.get('deadzoneL'));
    const rsr = radial(rsRaw.x, rsRaw.y, settings.get('deadzoneR'));
    const sens = settings.get('sensitivityR');
    const rs = { x: clamp(rsr.x * sens), y: clamp(rsr.y * sens * (settings.get('invertY') ? -1 : 1)), m: Math.min(1, rsr.m * sens) };
    const buttons = new Set([...kb.b, ...gp.b, ...t.buttons, ...this.touchTapped]); this.touchTapped.clear();
    this.kbOnly = new Set([...kb.b].filter(b => !gp.b.has(b) && !t.buttons.has(b)));
    this.state = { ls, rs, buttons, raw: { ls: lsRaw, rs: rsRaw } };
    const now = performance.now();
    for (const b of buttons) if (!this.prevButtons.has(b)) { this.held.set(b, now); this.repeatAt.set(b, now + 380); this.emitButton('press', b); }
    for (const b of this.prevButtons) if (!buttons.has(b)) { const d = now - (this.held.get(b) || now); this.held.delete(b); this.emitButton('release', b, d); }
    for (const b of buttons) {
      const h = this.held.get(b);
      if (h && now - h > 450 && !this._holdSent?.has(b)) { (this._holdSent ||= new Set()).add(b); this.emitButton('hold', b); }
      if (this.repeatAt.get(b) <= now) { this.repeatAt.set(b, now + 110); this.emitButton('repeat', b); }
    }
    for (const b of [...(this._holdSent || [])]) if (!buttons.has(b)) this._holdSent.delete(b);
    this.prevButtons = buttons;
    // semantic stick actions (edge-triggered on direction change, plus continuous 'held' state)
    const mv = ls.m > 0.5 ? 'MOVE_' + dir8(ls.x, ls.y, DIRS8) : null;
    const cam = rs.m > 0.45 ? 'CAM_LOOK_' + dir8(rs.x, rs.y, CAM8) : null;
    if (mv !== this.lastMove) { this.lastMove = mv; this.semantic(mv || 'MOVE_RELEASE', { magnitude: ls.m, x: ls.x, y: ls.y }); }
    if (cam !== this.lastCam) { this.lastCam = cam; this.semantic(cam || 'CAM_RELEASE', { magnitude: rs.m, x: rs.x, y: rs.y }); }
    bus.emit('input-frame', this.state);
  }
  emitButton(kind, b, dur) {
    bus.emit('button', { kind, button: b, duration: dur, keyboard: this.kbOnly?.has(b) });
    if (kind !== 'press') return;
    const kb = this.kbOnly?.has(b);
    if (b === this.binding('PAUSE')) bus.emit('ui-pause', { keyboard: kb });
    if (b === this.binding('DIAG')) bus.emit('ui-diag', { keyboard: kb });
    if (!this.enabled.gameplay) return;
    if (b === this.binding('INTERACT')) this.semantic('INTERACT');
    else if (b === this.binding('SECONDARY')) this.semantic('SECONDARY');
    else if (b === this.binding('RESET_CAM')) this.semantic('CAM_RETURN_TO_CENTER');
    else if (b === this.binding('CANCEL')) this.semantic('CANCEL');
    else if (![BTN.UP, BTN.DOWN, BTN.LEFT, BTN.RIGHT, this.binding('PAUSE'), this.binding('DIAG')].includes(b)) this.semantic('BUTTON_' + (LAYOUTS[this.layoutKey()].label[b] || b));
  }
  semantic(action, detail = {}) {
    if (!this.enabled.gameplay) return;
    bus.emit('action', { action, ...detail, t: performance.now(), device: this.device });
  }
  rumble(ms = 60, strong = 0.4) {
    if (!settings.get('vibration')) return;
    for (const gp of navigator.getGamepads?.() || []) gp?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: strong, weakMagnitude: strong / 2 }).catch(() => {});
    if (this.device === 'touch') navigator.vibrate?.(Math.min(ms, 30));
  }
}
export const input = new InputManager();
