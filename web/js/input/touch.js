// On-screen controller (Xbox or PS5 artwork) feeding the same InputManager as physical pads.
import { input } from './input.js';
import { settings } from '../core/settings.js';
import { bus } from '../core/bus.js';
import { BTN, LAYOUTS, glyph } from './glyphs.js';

const PIECES = [
  { id: 'lb', btn: BTN.LB, cls: 'shoulder', pos: { left: '5%', top: '7%' } },
  { id: 'lt', btn: BTN.LT, cls: 'shoulder trig', pos: { left: '4.6%', top: '19%' } },
  { id: 'rb', btn: BTN.RB, cls: 'shoulder', pos: { right: '5%', top: '7%' } },
  { id: 'rt', btn: BTN.RT, cls: 'shoulder trig', pos: { right: '4.6%', top: '19%' } },
  { id: 'dpad', cls: 'dpad', pos: { left: '5.2%', top: '42%' } },
  { id: 'face', cls: 'face', pos: { right: '2%', top: '42%' } },
  { id: 'ls', stick: 'ls', cls: 'stick', pos: { left: '4.6%', bottom: '4%' } },
  { id: 'rs', stick: 'rs', cls: 'stick', pos: { right: '1.4%', bottom: '4%' } },
  { id: 'view', btn: BTN.VIEW, cls: 'mini view', pos: { left: 'calc(5% + min(11vw, 23vh) + 18px)', bottom: '4%' } },
  { id: 'menu', btn: BTN.MENU, cls: 'mini menu', pos: { right: 'calc(2% + min(11vw, 23vh) + 18px)', bottom: '4%' } },
];

export class TouchController {
  constructor(root) {
    this.root = root; this.editing = false;
    this.build();
    const refit = () => requestAnimationFrame(() => this.fit());
    addEventListener('resize', refit); addEventListener('orientationchange', refit); window.visualViewport?.addEventListener('resize', refit);
    if ('ResizeObserver' in window) new ResizeObserver(refit).observe(this.root);   // safe-area / toolbar changes resize the box itself
    bus.on('settings', ({ key }) => {
      if (['controllerLayout', 'touchOpacity', 'touchScale', 'touchVisible'].includes(key)) this.apply();
      if (key === 'controllerLayout') this.build();
    });
    bus.on('device', () => this.apply());
    addEventListener('touchstart', () => { if (input.device !== 'touch') input.setDevice('touch'); this.apply(); }, { passive: true });
  }
  layout() { const s = settings.get('controllerLayout'); return s === 'auto' ? (input.padFamily || 'xbox') : s; }
  visible() {
    const v = settings.get('touchVisible');
    if (v === 'on') return true; if (v === 'off') return false;
    return matchMedia('(pointer: coarse)').matches || input.device === 'touch';
  }
  apply() {
    this.root.hidden = !this.visible();
    this.root.style.setProperty('--tc-opacity', settings.get('touchOpacity'));
    this.root.style.setProperty('--tc-scale', settings.get('touchScale'));
    this.root.dataset.layout = this.layout();
    this.fit();
  }
  // Fit the controller to the space actually available (Safari's toolbar can take a fifth of a landscape
  // iPhone screen): two columns, top to bottom shoulder / trigger / d-pad or face / stick, scaled down
  // together until they fit with gaps, so no control ever overlaps another. Controls the player dragged
  // to their own spots (Settings > Edit layout) keep those spots.
  fit() {
    if (this.root.hidden || this.editing) return;
    const W = this.root.clientWidth, H = this.root.clientHeight; if (!W || !H) return;
    const saved = settings.get('touchPositions') || {}, el = id => this.root.querySelector(`.tc[data-id="${id}"]`);
    const size = id => { const e = el(id); const t = e.classList.contains('stick') ? e.querySelector('.ring') : e; return { w: t.offsetWidth, h: t.offsetHeight }; };
    const user = settings.get('touchScale') || 1, m = Math.max(8, H * 0.035), g = Math.max(6, H * 0.022), side = Math.max(10, W * 0.03);
    const col = ids => ids.map(size);
    const L = col(['lb', 'lt', 'dpad', 'ls']), R = col(['rb', 'rt', 'face', 'rs']);
    const need = c => c.reduce((a, x) => a + x.h, 0);
    const fH = Math.min((H - 2 * m - 3 * g) / (need(L) * user), (H - 2 * m - 3 * g) / (need(R) * user));
    const wide = c => Math.max(...c.map(x => x.w));
    const fW = (W * 0.30) / (Math.max(wide(L) + size('view').w, wide(R) + size('menu').w) * user + g);   // leave the centre for the picture and HUD
    const S = user * Math.min(1, fH, fW);
    this.root.style.setProperty('--tc-fit', (S / user).toFixed(4));
    const put = (id, x, y, right) => {
      if (saved[id]) return; const e = el(id);
      Object.assign(e.style, right ? { right: `${x}px`, left: 'auto' } : { left: `${x}px`, right: 'auto' }, { top: `${y}px`, bottom: 'auto' });
      e.style.transformOrigin = `${right ? 'right' : 'left'} top`; e.style.transform = `scale(${S})`;
    };
    for (const [ids, right, extra] of [[['lb', 'lt', 'dpad', 'ls'], false, 'view'], [['rb', 'rt', 'face', 'rs'], true, 'menu']]) {
      const [sh, tr, mid, st] = ids.map(size);
      const yTr = m + sh.h * S + g, trBottom = yTr + tr.h * S, yStick = H - m - st.h * S;
      const yMid = trBottom + Math.max(g, (yStick - trBottom - mid.h * S) / 2);
      const stickX = side, midX = side + Math.max(0, (st.w - mid.w) * S / 2);
      put(ids[0], side, m, right); put(ids[1], side, yTr, right);
      put(ids[2], midX, yMid, right); put(ids[3], stickX, yStick, right);
      const ex = size(extra); put(extra, side + st.w * S + g * 1.5, H - m - ex.h * S, right);
    }
  }
  build() {
    const L = this.layout(), lab = LAYOUTS[L].label, saved = settings.get('touchPositions') || {};
    this.root.innerHTML = '';
    for (const p of PIECES) {
      const el = document.createElement('div');
      el.className = `tc ${p.cls}`; el.dataset.id = p.id;
      const pos = saved[p.id] || p.pos; Object.assign(el.style, pos);
      el.style.transformOrigin = `${pos.right && pos.right !== 'auto' ? 'right' : 'left'} ${pos.bottom && pos.bottom !== 'auto' ? 'bottom' : 'top'}`;
      if (p.btn !== undefined) {
        el.dataset.btn = p.btn;
        el.innerHTML = p.cls.includes('view') ? '<svg viewBox="0 0 24 24"><rect x="4" y="5" width="11" height="9" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="9" y="10" width="11" height="9" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'
          : p.cls.includes('menu') ? '<svg viewBox="0 0 24 24"><path d="M5 7h14M5 12h14M5 17h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>' : `<span>${lab[p.btn]}</span>`;
        this.bindButton(el, p.btn);
      } else if (p.cls === 'dpad') {
        el.innerHTML = [['up', BTN.UP, '▲'], ['left', BTN.LEFT, '◀'], ['right', BTN.RIGHT, '▶'], ['down', BTN.DOWN, '▼']]
          .map(([c, b, s]) => `<div class="dp ${c}" data-btn="${b}">${s}</div>`).join('') + '<div class="dp mid"></div>';
        el.querySelectorAll('[data-btn]').forEach(d => this.bindButton(d, +d.dataset.btn));
      } else if (p.cls === 'face') {
        el.innerHTML = [['n', BTN.NORTH], ['w', BTN.WEST], ['e', BTN.EAST], ['s', BTN.SOUTH]]
          .map(([c, b]) => `<div class="fb ${c}" data-btn="${b}">${glyph(L, b, { size: 34 })}</div>`).join('');
        el.querySelectorAll('[data-btn]').forEach(d => this.bindButton(d, +d.dataset.btn));
      } else if (p.stick) {
        el.innerHTML = `<div class="ring"><i class="tick t"></i><i class="tick b"></i><i class="tick l"></i><i class="tick r"></i><div class="knob"><span>${p.stick === 'ls' ? lab[BTN.LS] : lab[BTN.RS]}</span></div></div>`;
        this.bindStick(el, p.stick);
      }
      this.root.appendChild(el);
    }
    // Floating sticks, like mobile action games: drag anywhere on the free left side to walk, anywhere on the
    // free right side to look. The drag start is the stick centre. They sit under the buttons, so a touch on
    // a button is always the button.
    for (const [cls, which] of [['move', 'ls'], ['look', 'rs']]) {
      const pad = document.createElement('div'); pad.className = `tpad ${cls}`; pad.innerHTML = '<i class="o"></i><i class="k"></i>';
      this.root.prepend(pad); this.bindPad(pad, which);
    }
    this.apply();
  }
  bindPad(pad, which) {
    const o = pad.querySelector('.o'), k = pad.querySelector('.k'); let id = null, ox = 0, oy = 0;
    const R = () => Math.max(44, Math.min(innerWidth, innerHeight) * 0.13);
    const set = (x, y) => { input.touch[which] = { x, y }; k.style.transform = `translate(${x * R()}px, ${y * R()}px)`; };
    pad.addEventListener('pointerdown', e => {
      if (this.editing || id !== null) return;
      e.preventDefault(); try { pad.setPointerCapture(e.pointerId); } catch { /* synthetic */ }
      id = e.pointerId; const b = pad.getBoundingClientRect(); ox = e.clientX; oy = e.clientY;
      for (const n of [o, k]) { n.style.left = `${ox - b.left}px`; n.style.top = `${oy - b.top}px`; }
      o.style.width = o.style.height = `${R() * 2}px`; pad.classList.add('on'); input.setDevice('touch'); set(0, 0);
    });
    pad.addEventListener('pointermove', e => {
      if (e.pointerId !== id) return;
      let x = (e.clientX - ox) / R(), y = (e.clientY - oy) / R(); const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; }
      set(x, y);
    });
    const end = e => { if (e.pointerId !== id) return; id = null; pad.classList.remove('on'); set(0, 0); };
    pad.addEventListener('pointerup', end); pad.addEventListener('pointercancel', end); pad.addEventListener('lostpointercapture', end);
  }
  press(btn, on, el) {
    const set = input.touch.buttons;
    // 'pressed' (not 'down'): the D-pad's down arrow already uses the class 'down' for its grid position,
    // so toggling 'down' used to break the D-pad layout after the first press of that arrow.
    if (on) { set.add(btn); input.touchTap(btn); el?.classList.add('pressed'); input.setDevice('touch'); try { navigator.vibrate?.(8); } catch { /* no activation yet */ } }
    else { set.delete(btn); el?.classList.remove('pressed'); }
  }
  bindButton(el, btn) {
    // Each control tracks only the pointers that started on it, so a second finger on another control
    // never releases or re-triggers this one.
    const ptrs = new Set();
    el.addEventListener('pointerdown', e => {
      if (this.editing) return this.dragStart(e, el.closest('.tc'));
      e.preventDefault(); e.stopPropagation();
      try { el.setPointerCapture(e.pointerId); } catch { /* synthetic pointer */ }
      ptrs.add(e.pointerId); if (ptrs.size === 1) this.press(btn, true, el);
    });
    const up = e => { if (!ptrs.delete(e.pointerId)) return; if (!ptrs.size) this.press(btn, false, el); };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('lostpointercapture', up);
    el.addEventListener('contextmenu', e => e.preventDefault());
  }
  bindStick(el, which) {
    const ring = el.querySelector('.ring'), knob = el.querySelector('.knob');
    let id = null, cx = 0, cy = 0, r = 1;
    const set = (x, y) => {
      input.touch[which] = { x, y };
      knob.style.transform = `translate(${x * r * 0.62}px, ${y * r * 0.62}px)`;
    };
    ring.addEventListener('pointerdown', e => {
      if (this.editing) return this.dragStart(e, el);
      if (id !== null) return;                     // a second finger on the same stick is ignored
      e.preventDefault(); e.stopPropagation(); try { ring.setPointerCapture(e.pointerId); } catch { /* synthetic */ } id = e.pointerId;
      const b = ring.getBoundingClientRect(); cx = b.left + b.width / 2; cy = b.top + b.height / 2; r = b.width / 2;
      input.setDevice('touch'); el.classList.add('pressed'); move(e);
    });
    const move = e => {
      if (e.pointerId !== id) return;
      let x = (e.clientX - cx) / (r * 0.8), y = (e.clientY - cy) / (r * 0.8); const m = Math.hypot(x, y);
      if (m > 1) { x /= m; y /= m; }
      set(x, y);
    };
    const end = e => { if (e.pointerId !== id) return; id = null; el.classList.remove('pressed'); set(0, 0); };
    ring.addEventListener('pointermove', move); ring.addEventListener('pointerup', end); ring.addEventListener('pointercancel', end);
  }
  // Layout editing: drag any control, saved as percentages.
  setEditing(on) { this.editing = on; this.root.classList.toggle('editing', on); if (on) this.root.hidden = false; else this.apply(); }
  dragStart(e, el) {
    e.preventDefault(); const pr = this.root.getBoundingClientRect(), b = el.getBoundingClientRect();
    const ox = e.clientX - b.left, oy = e.clientY - b.top;
    const mv = ev => { el.style.left = ((ev.clientX - ox - pr.left) / pr.width * 100).toFixed(2) + '%'; el.style.top = ((ev.clientY - oy - pr.top) / pr.height * 100).toFixed(2) + '%'; el.style.right = el.style.bottom = 'auto'; };
    const up = () => {
      removeEventListener('pointermove', mv); removeEventListener('pointerup', up);
      const pos = { ...(settings.get('touchPositions') || {}) };
      pos[el.dataset.id] = { left: el.style.left, top: el.style.top, right: 'auto', bottom: 'auto' };
      settings.set('touchPositions', pos);
    };
    addEventListener('pointermove', mv); addEventListener('pointerup', up);
  }
  resetLayout() { settings.set('touchPositions', {}); this.build(); }
}
