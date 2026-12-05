// Focus navigation shared by every menu: D-pad / left stick / arrows / mouse / touch all move the same
// focus, and confirm/back/restore map to the selected layout's buttons.
import { bus } from '../core/bus.js';
import { input } from '../input/input.js';
import { BTN } from '../input/glyphs.js';
import { sfx } from '../audio/ui-audio.js';

class Nav {
  constructor() {
    this.stack = []; this.stickDir = null; this.stickNext = 0;
    bus.on('button', ({ kind, button, keyboard }) => {
      if (keyboard) return;             // keyboard is handled by the keydown listener below (no double-processing)
      if (kind !== 'press' && kind !== 'repeat') return;
      const m = { [BTN.UP]: 'up', [BTN.DOWN]: 'down', [BTN.LEFT]: 'left', [BTN.RIGHT]: 'right' }[button];
      if (m) return this.move(m);
      if (kind !== 'press') return;
      if (button === BTN.SOUTH) this.confirm();
      else if (button === BTN.EAST) this.back();
      else if (button === BTN.WEST) this.top()?.onAlt?.(this.focused());
      else if (button === BTN.LB) this.top()?.onTab?.(-1);
      else if (button === BTN.RB) this.top()?.onTab?.(1);
    });
    addEventListener('keydown', e => {
      if (!this.top() || e.repeat && !e.code.startsWith('Arrow')) return;
      const m = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }[e.code];
      if (m) { e.preventDefault(); this.move(m); }
      else if (e.code === 'Enter' || e.code === 'Space') { if (document.activeElement?.tagName === 'INPUT' && document.activeElement.type === 'text') return; e.preventDefault(); this.confirm(); }
      else if (e.code === 'Escape' || e.code === 'Backspace') { e.preventDefault(); this.back(); }
      else if (e.code === 'KeyR') this.top()?.onAlt?.(this.focused());
    });
    bus.on('input-frame', s => {
      if (!this.top() || input.enabled.gameplay) return;
      const { x, y, m } = s.ls; const now = performance.now();
      const d = m > 0.6 ? (Math.abs(x) > Math.abs(y) ? (x > 0 ? 'right' : 'left') : (y > 0 ? 'down' : 'up')) : null;
      if (d !== this.stickDir) { this.stickDir = d; if (d) { this.move(d); this.stickNext = now + 360; } }
      else if (d && now > this.stickNext) { this.move(d); this.stickNext = now + 120; }
    });
  }
  top() { return this.stack[this.stack.length - 1]; }
  push(menu) { this.stack.push(menu); this.refresh(); }
  pop(menu) { const i = this.stack.lastIndexOf(menu); if (i >= 0) this.stack.splice(i, 1); this.refresh(); }
  items() { const t = this.top(); return t ? [...t.root.querySelectorAll('[data-nav]:not([disabled]):not([hidden])')].filter(e => e.offsetParent !== null) : []; }
  focused() { return this.top()?.root.querySelector('[data-nav].focus'); }
  refresh() { const f = this.focused() || this.items()[0]; if (f) this.focus(f, true); }
  focus(el, silent) {
    const t = this.top(); if (!t || !el) return;
    t.root.querySelectorAll('[data-nav].focus').forEach(e => e.classList.remove('focus'));
    el.classList.add('focus'); el.scrollIntoView?.({ block: 'nearest' });
    if (!silent) sfx('move');
    t.onFocus?.(el);
  }
  move(dir) {
    const t = this.top(); if (!t) return; const f = this.focused();
    if ((dir === 'left' || dir === 'right') && f?.dataset.adjust !== undefined) { t.onAdjust?.(f, dir === 'left' ? -1 : 1); return; }
    if ((dir === 'left' || dir === 'right') && t.onHorizontal?.(dir === 'left' ? -1 : 1, f)) return;
    const items = this.items(); if (!items.length) return;
    if (!f) return this.focus(items[0]);
    // spatial navigation: nearest item in the pressed direction
    const r = f.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let best = null, bd = Infinity;
    for (const el of items) {
      if (el === f) continue; const b = el.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2;
      const dx = x - cx, dy = y - cy;
      const ok = dir === 'up' ? dy < -4 : dir === 'down' ? dy > 4 : dir === 'left' ? dx < -4 : dx > 4;
      if (!ok) continue;
      const d = (dir === 'up' || dir === 'down') ? Math.abs(dy) + Math.abs(dx) * 2.2 : Math.abs(dx) + Math.abs(dy) * 2.2;
      if (d < bd) { bd = d; best = el; }
    }
    if (best) this.focus(best);
  }
  confirm() { const t = this.top(), f = this.focused(); if (!t || !f) return; sfx('select'); t.onSelect?.(f); }
  back() { const t = this.top(); if (!t?.onBack) return; sfx('back'); t.onBack(); }
  // pointer support
  bindPointer(menu) {
    menu.root.addEventListener('pointerover', e => { const el = e.target.closest('[data-nav]'); if (el && this.top() === menu && !el.classList.contains('focus')) this.focus(el); });
    menu.root.addEventListener('click', e => { const el = e.target.closest('[data-nav]'); if (el && this.top() === menu) { this.focus(el, true); if (!e.target.closest('input')) this.confirm(); } });
  }
}
export const nav = new Nav();
