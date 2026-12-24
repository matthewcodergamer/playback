// What hangs from the bunks: net bags on their cords and towels over the rails. They hang still, stir a little in the draught,
// and swing when she brushes past. Room axes as everywhere: x along the window wall, y up, z into the room; 1 unit is 9 cm.
const G = 109, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), { sin, hypot } = Math;
let H = [], S = [], left = 0; export let data = new Float32Array(4);
export function setup(list = []) { H = list; data = new Float32Array((H.length + 1) * 4); still(); }
export function still() { left = 0; S = H.map(() => ({ a: [0, 0], v: [0, 0], hit: 0 })); fill(); }
export const bags = () => H.map((h, i) => ({ ...h, a: S[i].a, v: S[i].v, hit: S[i].hit })).filter((h) => h.kind === 'bag');
const HER = 1.75, STEP = 1 / 120, MAX = .34;      // how wide she is where a bag meets her
function bag(h, s, k, t, who, v) {
  const L = h.top - h.at[1]; for (const c of [0, 1]) { const draught = .16 * sin(t * (.71 + .13 * k) + k * 2.1 + c * 1.7) + .10 * sin(t * (1.63 + .09 * k) + k + c); s.v[c] += (-(G / L) * s.a[c] - .85 * s.v[c] + draught * .55) * STEP; s.a[c] += s.v[c] * STEP; }
  s.hit = 0; if (!who) return; let dx = h.at[0] + s.a[0] * L - who[0], dz = h.at[2] + s.a[1] * L - who[1]; const need = h.r * .8 + HER; let d = hypot(dx, dz);
  if (d < need) {                                  // she leans it out of her way and drags it along a little as she goes by; behind it is the bunk
    if (d < .01) { dx = .01; d = .01; } s.hit = need - d; const push = 190 * s.hit / L * STEP, n = [dx / d, dz / d]; for (const c of [0, 1]) s.v[c] += n[c] * push + (v[c] * .55 / L - s.v[c]) * (1 - Math.exp(-STEP * 9));
  }
  for (const c of [0, 1]) if (Math.abs(s.a[c]) > MAX) { s.a[c] = clamp(s.a[c], -MAX, MAX); s.v[c] *= -.2; }
  if (s.a[1] < -.05) { s.a[1] = -.05; if (s.v[1] < 0) s.v[1] *= -.25; }     // it knocks against the bunk
}
function cloth(h, s, k, t, who, speed) {           // a towel is held along its whole width: only its lower edge lifts
  const near = who ? clamp(1 - (hypot(h.at[0] - who[0], h.at[2] - who[1]) - 3) / 4, 0, 1) * speed / 9 : 0, wind = .05 * sin(t * .83 + k * 1.9) + .035 * sin(t * 1.9 + k);
  s.v[1] += (-24 * s.a[1] - 3.1 * s.v[1] + wind + near * 1.5) * STEP; s.a[1] = clamp(s.a[1] + s.v[1] * STEP, -.03, .13); s.v[0] += (-24 * s.a[0] - 3.1 * s.v[0] + wind * .4) * STEP; s.a[0] += s.v[0] * STEP;
}
export function swing(dt, t, who, v = [0, 0]) {      // who: where she stands, or nothing when she is not there; v: how she moves
  left = Math.min(left + dt, .1); const n = Math.floor(left / STEP); left -= n * STEP; for (let i = 0; i < n; i++) H.forEach((h, k) => { if (h.kind === 'bag') bag(h, S[k], k, t, who, v); else if (h.kind === 'cloth') cloth(h, S[k], k, t, who, hypot(...v)); }); fill();
}
function fill() { H.forEach((h, k) => { const s = h.kind === 'tie' ? S[h.of] : S[k], q = h.kind === 'tie' ? h.scale : 1; data.set([s.a[0] * q, s.a[1] * q, h.top, h.kind === 'cloth' ? 1 / h.len : 0], (k + 1) * 4); }); }
