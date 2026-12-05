// Original synthesised interface sounds (no third-party samples). Each sound has one purpose, voices are
// limited and rate-limited so rapid navigation never stacks into noise.
import { mixer } from './mixer.js';

const LAST = {}; let voices = 0;
function tone(ctx, out, { f = 880, f2 = null, d = 0.06, type = 'sine', g = 0.18, at = 0, q = null }) {
  const t = ctx.currentTime + at, o = ctx.createOscillator(), a = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d);
  a.gain.setValueAtTime(0.0001, t); a.gain.exponentialRampToValueAtTime(g, t + 0.006); a.gain.exponentialRampToValueAtTime(0.0001, t + d);
  let node = o;
  if (q) { const bq = ctx.createBiquadFilter(); bq.type = 'lowpass'; bq.frequency.value = q; o.connect(bq); node = bq; }
  node.connect(a); a.connect(out); o.start(t); o.stop(t + d + 0.02); voices++; o.onended = () => voices--;
}
const SOUNDS = {
  move: (c, o) => tone(c, o, { f: 1250, d: 0.035, type: 'triangle', g: 0.07, q: 4000 }),
  select: (c, o) => tone(c, o, { f: 900, f2: 1300, d: 0.07, type: 'triangle', g: 0.12 }),
  confirm: (c, o) => { tone(c, o, { f: 660, d: 0.07, type: 'triangle', g: 0.13 }); tone(c, o, { f: 990, d: 0.11, type: 'triangle', g: 0.12, at: 0.06 }); },
  back: (c, o) => tone(c, o, { f: 700, f2: 420, d: 0.09, type: 'triangle', g: 0.12 }),
  open: (c, o) => tone(c, o, { f: 320, f2: 760, d: 0.16, type: 'sine', g: 0.14, q: 2400 }),
  close: (c, o) => tone(c, o, { f: 760, f2: 300, d: 0.16, type: 'sine', g: 0.13, q: 2400 }),
  adjust: (c, o) => tone(c, o, { f: 1500, d: 0.025, type: 'square', g: 0.03, q: 3000 }),
  notify: (c, o) => { tone(c, o, { f: 1046, d: 0.12, g: 0.1 }); tone(c, o, { f: 1568, d: 0.18, g: 0.08, at: 0.09 }); },
  error: (c, o) => tone(c, o, { f: 220, d: 0.16, type: 'sawtooth', g: 0.06, q: 900 }),
  load: (c, o) => tone(c, o, { f: 180, f2: 520, d: 0.5, type: 'sine', g: 0.08, q: 1200 }),
  controller: (c, o) => tone(c, o, { f: 520, d: 0.03, type: 'triangle', g: 0.05 }),
};
export function sfx(name) {
  const ctx = mixer.ctx; if (!ctx || ctx.state !== 'running' || !SOUNDS[name]) return;
  const now = performance.now(); if (now - (LAST[name] || 0) < 45 || voices > 6) return;
  LAST[name] = now; SOUNDS[name](ctx, mixer.gains.ui);
}
