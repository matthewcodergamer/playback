// Her skeleton: from the recorded walk, the planted feet and what hangs on her to the place of every bone.
// Everything here is in her own axes: x to her right, y up, z out of her back; walk.js puts her into the room.
const { sin, cos, hypot, sqrt, acos, PI, min, max, exp, abs } = Math, clamp = (v, a, b) => min(b, max(a, v)), mix = (a, b, t) => a + (b - a) * t, D2R = PI / 180;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a) => mul(a, 1 / (hypot(...a) || 1));
const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const qrot = (q, v) => { const u = [q[0], q[1], q[2]], t = mul(cross(u, v), 2); return add(add(v, mul(t, q[3])), cross(u, t)); }, turn = (ax, a) => { const s = sin(a / 2); return [ax[0] * s, ax[1] * s, ax[2] * s, cos(a / 2)]; }, X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1];
const blend = (a, b, t) => { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1, q = a.map((v, i) => v * (1 - t) + b[i] * t * s), l = hypot(...q) || 1; return q.map((v) => v / l); };
const between = (a, b) => { const c = cross(a, b), q = [c[0], c[1], c[2], 1 + dot(a, b)], l = hypot(...q) || 1; return q.map((v) => v / l); };
const fromAxes = (x, y, z) => { const t = x[0] + y[1] + z[2]; let q; if (t > 0) { const s = sqrt(t + 1) * 2; q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4]; } else if (x[0] > y[1] && x[0] > z[2]) { const s = sqrt(1 + x[0] - y[1] - z[2]) * 2; q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s]; } else if (y[1] > z[2]) { const s = sqrt(1 + y[1] - x[0] - z[2]) * 2; q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s]; } else { const s = sqrt(1 + z[2] - x[0] - y[1]) * 2; q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s]; } return q; };
const conj = (q) => [-q[0], -q[1], -q[2], q[3]];

export const SOLE = .23, REST = { hip: [1.09, -6.26], leg: 9.05, ankle: 1.03, heel: .62, ball: -1.44 };       // her bare standing pose has the soles this much below the room's floor
export let M = null; export const bones = new Float32Array(33 * 12), out = { phase: 0, amp: 0, head: [0, 0, 0] };
let K, J, L1, L2, LEGS, rope = null, hem = null, look = { yaw: 0, pitch: 0, eye: 0, v: 0 }, blink = 2.2, toe = [0, 0];
export function rig(m) {
  const dec = (s) => { const b = Uint8Array.from(atob(s), (c) => c.charCodeAt(0)); return new Int16Array(b.buffer); }; M = m; M.w = dec(m.walk); M.i = dec(m.idle); K = Object.fromEntries(m.bones.map((b, i) => [b, i])); J = m.joints; L1 = hypot(...sub(J.shinR, J.thighR)); L2 = hypot(...sub(J.footR, J.shinR));
  REST.hip = [J.thighR[0], J.thighR[1] + SOLE]; REST.leg = L1 + L2 - .012; REST.ankle = J.footR[1] + SOLE + 16.39; M.size = (REST.hip[1] + 16.39) * .94; M.land0 = m.ground[0];
  LEGS = ['L', 'R'].map((s) => [['thigh', 'shin'], ['shin', 'foot']].map(([a, b]) => { const d = unit(sub(J[b + s], J[a + s])), y = mul(d, -1), x = unit(sub(X, mul(y, dot(X, y)))); return conj(fromAxes(x, y, cross(x, y))); }));
}
const quat = (d, i, k) => { const o = (i * 13 + k) * 4; return [d[o] / 32000, d[o + 1] / 32000, d[o + 2] / 32000, d[o + 3] / 32000]; };
const track = (d, n, x, k) => { x = ((x % n) + n) % n; const i = Math.floor(x); return blend(quat(d, i, k), quat(d, (i + 1) % n, k), x - i); };
export const curve = (y, p) => { const x = clamp(p, 0, 1) * (y.length - 1), i = min(Math.floor(x), y.length - 2); return mix(y[i], y[i + 1], x - i); };
const ring = (y, p, k) => { const n = y.length, x = (((p % 1) + 1) % 1) * n, i = Math.floor(x) % n, f = x - Math.floor(x); return mix(y[i][k], y[(i + 1) % n][k], f); };
export const hips = (p, t, a) => [mix(ring(M.sway, t * M.fps / M.sway.length, 0) * .9, ring(M.hip, p, 0), a) * M.size, ring(M.hip, p, 1) * a * M.size, mix(ring(M.sway, t * M.fps / M.sway.length, 1) * .6, 0, a) * M.size];
export function reset() { rope = null; hem = null; look = { yaw: 0, pitch: 0, eye: 0, v: 0 }; toe = [0, 0]; }

// who: where she stands and how she moves; p: right foot's stride, 0 as its heel comes down; root: where the hips have gone; ankles: [x, y, z, yaw, pitch, in the air] in her axes; room: from her axes into the room
export function update(who, dt, t, p, root, ankles, toRoom, gaze) {
  if (!M) return; const a = who.amp, G = {}, P = {}, up = M.up; out.phase = p; out.amp = a;
  for (let k = 0; k < 13; k++) G[up[k]] = blend(track(M.i, M.ni, t * M.fps, k), track(M.w, 32, p * 32, k), a);
  const lean = turn(X, -who.lean), bank = turn(Z, clamp(who.spin * .00055 * who.v, -.09, .09)), breath = sin(t * 1.55) * (1 - .4 * a); for (const b of up) G[b] = qmul(bank, qmul(lean, G[b]));
  G.chest = qmul(turn(X, .010 * breath), G.chest); for (const s of [-1, 1]) { const b = 'clav' + (s < 0 ? 'L' : 'R'); G[b] = qmul(turn(Z, s * .012 * breath), G[b]); }
  // where she looks: eyes first, then head and neck, a little of the shoulders
  const aim = clamp(gaze[0] + who.spin * .10, -62, 62), pit = gaze[1]; look.v += ((aim - look.yaw) * 46 - look.v * 12.5) * min(dt, .03); look.yaw += look.v * min(dt, .03); look.pitch += (pit - look.pitch) * (1 - exp(-dt * 4)); look.eye += (clamp((aim - look.yaw) * .9 + 3 * sin(Math.floor(t * .8) * 2.4), -24, 24) - look.eye) * (1 - exp(-dt * 22));
  const yaw = (k) => turn(Y, -look.yaw * D2R * k), nod = turn(X, look.pitch * D2R); G.chest = qmul(yaw(.12), G.chest); for (const b of ['clavL', 'clavR', 'armL', 'armR', 'foreL', 'foreR', 'handL', 'handR']) G[b] = qmul(yaw(.12), G[b]); G.neck = qmul(yaw(.5), G.neck); G.head = qmul(yaw(1), qmul(nod, G.head));
  blink -= dt; if (blink < -.16) blink = 1.8 + 3.8 * abs(sin(t * 7.31)); const shut = blink < 0 ? sin(PI * clamp(-blink / .16, 0, 1)) : 0; for (const s of ['L', 'R']) { G['eye' + s] = qmul(G.head, turn(Y, -look.eye * D2R)); G['lid' + s] = qmul(G.head, turn(X, -.62 * shut)); }
  const joint = (b, pa) => { P[b] = add(P[pa], qrot(G[pa], sub(J[b], J[pa]))); }; P.hips = [J.hips[0] + root[0], J.hips[1] + SOLE + root[1], J.hips[2] + root[2]]; joint('spine', 'hips'); joint('chest', 'spine'); joint('neck', 'chest'); joint('head', 'neck');
  for (const s of ['L', 'R']) { joint('clav' + s, 'chest'); joint('arm' + s, 'clav' + s); joint('fore' + s, 'arm' + s); joint('hand' + s, 'fore' + s); joint('eye' + s, 'head'); joint('lid' + s, 'head'); joint('thigh' + s, 'hips'); }
  out.miss = 0; ankles.forEach((f, i) => {              // legs: from the hip to where the foot stands
    const s = i ? 'R' : 'L', H = P['thigh' + s], A = [f[0], f[1], f[2]], d = sub(A, H), len = clamp(hypot(...d), 2, L1 + L2 - .004), u = unit(d), ky = f[3] * .55, fw = [-sin(ky), 0, -cos(ky)], pf = unit(sub(fw, mul(u, dot(fw, u)))), c1 = clamp((L1 * L1 + len * len - L2 * L2) / (2 * L1 * len), -1, 1), s1 = sqrt(1 - c1 * c1), k = add(H, add(mul(u, L1 * c1), mul(pf, L1 * s1))), end = add(H, mul(u, len)), ax = cross(u, pf);
    out.miss = max(out.miss, hypot(...sub(end, A))); const seg = (a, b, n) => { const y = unit(sub(a, b)); return qmul(fromAxes(ax, y, cross(ax, y)), LEGS[i][n]); }; G['thigh' + s] = seg(H, k, 0); G['shin' + s] = seg(k, end, 1); P['shin' + s] = k; P['foot' + s] = end;
    const w = f[4] > 0 ? 1 : f[5] ? .72 : 0; toe[i] += (w - toe[i]) * (1 - exp(-dt * 22)); G['foot' + s] = qmul(turn(Y, f[3]), turn(X, f[4])); G['toe' + s] = qmul(turn(Y, f[3]), turn(X, f[4] * toe[i])); joint('toe' + s, 'foot' + s);
  });
  braid(dt, G, P, toRoom, who); hang(dt, G, P, toRoom, who); out.head = P.head;
  for (const b of M.bones) { const q = G[b], j = J[b], o = K[b] * 12, r = [qrot(q, X), qrot(q, Y), qrot(q, Z)], t0 = P[b]; for (let n = 0; n < 3; n++) { bones[o + n * 4] = r[0][n]; bones[o + n * 4 + 1] = r[1][n]; bones[o + n * 4 + 2] = r[2][n]; bones[o + n * 4 + 3] = t0[n] - (r[0][n] * j[0] + r[1][n] * j[1] + r[2][n] * j[2]); } }
}
// the braid: eight points on a string with weight. The first is woven into her hair, the rest hang, swing, and lie against her back but never go into it
function braid(dt, G, P, to, who) {
  const N = 8, R = []; for (let i = 0; i < 7; i++) R.push(J['braid' + i]); R.push(add(J.braid6, mul(sub(J.braid6, J.braid5), .95))); const head = (v) => add(P.head, qrot(G.head, sub(v, J.head))), chest = (v) => add(P.chest, qrot(G.chest, sub(v, J.chest))), own = to.back;
  const root = to.room(head(R[0])), root1 = to.room(head(R[1])); if (!rope || hypot(...sub(rope.p[0], root)) > 4) rope = { p: R.map((v, i) => to.room(i < 2 ? head(v) : chest(v))), left: 0, r: root, r1: root1 }, rope.q = rope.p.map((v) => [...v]);
  const h = 1 / 120; rope.left = min(rope.left + dt, .1); const n = Math.floor(rope.left / h); rope.left -= n * h; const a0 = rope.r, a1 = rope.r1, len = R.map((v, i) => (i ? hypot(...sub(v, R[i - 1])) : 0)), back = R.map(chest);
  for (let s = 1; s <= n; s++) {
    const k = s / n, r = a0.map((v, i) => mix(v, root[i], k)), r1 = a1.map((v, i) => mix(v, root1[i], k)), p = rope.p, q = rope.q, damp = exp(-h * 2.6);
    for (let i = 1; i < N; i++) for (let c = 0; c < 3; c++) { const v = (p[i][c] - q[i][c]) * damp; q[i][c] = p[i][c]; p[i][c] += v - (c === 1 ? 109 * h * h : 0); }
    for (let it = 0; it < 6; it++) {
      p[0] = [...r]; for (let c = 0; c < 3; c++) p[1][c] += (r1[c] - p[1][c]) * .30;
      for (let i = 1; i < N; i++) { const d = sub(p[i], p[i - 1]), l = hypot(...d) || 1, e = (l - len[i]) / l, w = i === 1 ? 0 : .5; for (let c = 0; c < 3; c++) { p[i][c] -= d[c] * e * (1 - w); p[i - 1][c] += d[c] * e * w; } }
      for (let i = 1; i < N; i++) { const b = own(p[i]); let m = 0; while (m < N - 2 && back[m + 1][1] > b[1]) m++; const f = clamp((back[m][1] - b[1]) / max(back[m][1] - back[m + 1][1], .01), 0, 1), z = mix(back[m][2], back[m + 1][2], f) - .05 - .16 * min(b[0] * b[0], 2.2); let hit = false; if (b[2] < z) { b[2] = z; hit = true; } if (abs(b[0]) > 1.25) { b[0] = clamp(b[0], -1.25, 1.25); hit = true; } if (hit) { const w = to.room(b); if (it === 5) for (let c = 0; c < 3; c++) q[i][c] += (w[c] - p[i][c]) * .8 + (p[i][c] - q[i][c]) * .10; p[i] = w; } }
    }
  }
  if (n) { rope.r = root; rope.r1 = root1; }
  const B = rope.p.map(own); for (let i = 0; i < 7; i++) { const b = 'braid' + i, g = blend(G.head, G.chest, clamp((i - .5) / 4, 0, 1)), d0 = qrot(g, unit(sub(R[i + 1], R[i]))), d1 = unit(sub(B[i + 1], B[i])); G[b] = qmul(between(d0, d1), g); P[b] = i ? B[i] : head(R[0]); }
  out.rope = B;
}
// the shirt's hem hangs free below the waist: it stays behind when the hips move off, swings after them and settles
function hang(dt, G, P, to, who) {
  const p = to.room(P.hips), d = min(dt, .03); if (!hem || hypot(...sub(p, hem.p)) > 4) hem = { p, v: [0, 0, 0], x: [0, 0, 0], u: [0, 0, 0] }; const v = mul(sub(p, hem.p), 1 / max(dt, .004)), acc = sub(v, hem.v).map((q) => clamp(q / max(dt, .004), -140, 140)); hem.p = p; hem.v = v;
  for (const c of [0, 1, 2]) { hem.u[c] += (-hem.x[c] * (c === 1 ? 420 : 105) - hem.u[c] * (c === 1 ? 14 : 7.5) - acc[c] * (c === 1 ? .30 : .55) - (c === 1 ? 0 : v[c] * .5)) * d; hem.x[c] = clamp(hem.x[c] + hem.u[c] * d, c === 1 ? -.08 : -.42, c === 1 ? .08 : .42); }
  const o = sub(to.back(add(p, hem.x)), P.hips); G.hem = G.hips; P.hem = add(add(P.hips, qrot(G.hips, sub(J.hem, J.hips))), o);
}
