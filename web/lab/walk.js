// How Lucia stands, walks and turns, and how the camera stays with her. MOVE only ever moves her, LOOK only ever goes round her.
// The numbers of her stride were measured in the recordings (pipeline/recon3d/v3/gait.py): rhythm, sway, rise and fall, tilt of the shoulders, swing of the arms.
// The feet come first: each is put down on one spot of the floor and stays there; hips and knees are solved from where the feet are.
const D2R = Math.PI / 180, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, { sin, cos, hypot, atan2, acos, PI } = Math;
export const wrap = (a) => ((a + 540) % 360 + 360) % 360 - 180;
export const PSI = 16, AX = [-.93, 0, 5.24];               // how far her back is turned from the room's axis while she looks out, and the line she turns about
const PACE = 9, STRIDE = .875, STAND = .62, REL = [-18, 38], HOME = [-14, 38];   // 0.8 m a second (1 unit is 9 cm); strides a second; share of a stride a foot is on the ground; how far round her the camera may be before she turns with it
const FL = -16.39, HIP = [.86, -7.9, 0], L1 = 3.7013, L2 = 3.9051, LEG = 7.54, ANKLE = .89, HEEL = .75, BALL = -.95;
const foot = () => ({ x: 0, z: 0, yaw: 0, up: false, w: 0, dur: .4, from: [0, 0, 0, 0, 0], a: [0, 0, 0], pitch: 0 });
export const who = {};
export function rest() {
  Object.assign(who, { x: 0, z: 0, h: 0, v: 0, amp: 0, room: 0, far: 0, ref: null, ang: 0, idle: 9, steps: 0, landed: 0, on: false, phase: 0, lift: 0, F: [foot(), foot()], leg: new Float32Array(6), leg2: new Float32Array(4), arm: new Float32Array(4), gait: new Float32Array(4), roll: new Float32Array(2), hair: new Float32Array(18), hem: new Float32Array(4), feet: [[0, 0, 0], [0, 0, 0]], sim: null, pv: null, last: undefined, lean: 0, leanV: 0 });
  settle();
}
export function settle() { who.sim = null; who.pv = null; who.on = false; who.F = [foot(), foot()]; who.F.forEach((f, i) => { const p = place(i, .95); f.x = p[0]; f.z = p[1]; f.yaw = who.h + PSI + (i ? -5 : 5); f.a = ankle(f.x, f.z, f.yaw, 0); }); }   // both feet under her, wherever she is
// room <-> her axes: r to her right, k behind her
const at = (r, k, h = who.h) => { const b = (h + PSI) * D2R, c = cos(b), s = sin(b); return [AX[0] + who.x + r * c + k * s, AX[2] + who.z - r * s + k * c]; };
const own = (x, z) => { const b = (who.h + PSI) * D2R, c = cos(b), s = sin(b), dx = x - AX[0] - who.x, dz = z - AX[2] - who.z; return [dx * c - dz * s, dx * s + dz * c]; };
const place = (i, wide, h) => at(i ? wide : -wide, .05, h);

// boxes she cannot walk through (bunks with their ladders, desk, partition, sink) and round things (table, its seats, the net bags on the bunk ends)
const BOX = [[4.4, 18.7, -9, 25.1], [27.6, 41.9, -9, 25], [50.8, 65.1, -9, 24.9], [-17.4, -10.6, 12.8, 31.6], [1.6, 2.8, 43, 64.4], [-10.6, -5.8, 56, 64.4], [-20, 70, -9, 1.2]], ROUND = [[37.89, 43.82, 7.5], [30.14, 36.13, 2], [30.2, 51.63, 2], [45.99, 51.59, 2], [45.99, 36.1, 2], [7.1, 25.7, 1.7], [17.3, 25.7, 1.5], [29.3, 25.6, 1.2], [38.8, 25.8, 1.5], [63, 25.8, 1.3]], R = 2.0, WALL = [-15.4, 65.9, 2.8, 62.4];
export const free = (x, z) => x > WALL[0] && x < WALL[1] && z > WALL[2] && z < WALL[3] && !BOX.some(([a, b, c, d]) => hypot(Math.max(a - x, 0, x - b), Math.max(c - z, 0, z - d)) < R - .25) && !ROUND.some(([a, b, r]) => hypot(x - a, z - b) < r + R - .35);
// what stops the camera on its way back from her: walls, ceiling, the bunks up to their top blankets, the desk, the partition
const SOLID = [...[4.9, 28.1, 51.3].flatMap((x) => [[x, x + 13.3, -16.4, 3.2, 0, 24.7]]), [-17.4, -10.9, -16.4, -2.2, 13, 31.4], [1.5, 2.9, -13, 5, 43, 64.4], [-10.6, -5.8, -16.4, -5, 56, 64.4], [4.9, 9.3, -12.4, -3, 24, 27.4], [15.6, 19, -7.5, -1.3, 24, 27.2], [28, 30.7, -5.7, -1, 24, 26.8], [37, 40.4, -7.1, -1.2, 24, 27.3], [61.5, 64.5, -10.5, -2.7, 24, 27.1]];
const inside = (p) => p[0] < -16.7 || p[0] > 67.2 || p[1] < -15.8 || p[1] > 13.6 || p[2] < .9 || p[2] > 63.7 || SOLID.some((s) => p[0] > s[0] - .45 && p[0] < s[1] + .45 && p[1] > s[2] - .35 && p[1] < s[3] + .35 && p[2] > s[4] - .45 && p[2] < s[5] + .45);

const rot = (h, x, z) => { const c = cos(h * D2R), s = sin(h * D2R); return [x * c + z * s, -x * s + z * c]; };
export const toRoom = (p) => { const [x, z] = rot(who.h, p[0] - AX[0], p[2] - AX[2]); return [AX[0] + who.x + x, p[1], AX[2] + who.z + z]; };
export const toHer = (p) => { const [x, z] = rot(-who.h, p[0] - AX[0] - who.x, p[2] - AX[2] - who.z); return [AX[0] + x, p[1], AX[2] + z]; };

// ------------------------------------------------------------------ feet
// where the ankle is when the foot stands at (x, z) and tips by `a`: over the heel when the toes are up, over the ball when the heel is up
const ankle = (x, z, yaw, a) => { const p = a > 0 ? HEEL : a < 0 ? BALL : 0, c = cos(a), s = sin(a), k = p + ANKLE * s - p * c, y = ANKLE * c + p * s, b = yaw * D2R; return [x + k * sin(b), FL + y, z + k * cos(b)]; };
const roll = (s, k) => (s < .14 ? .26 * k * (1 - s / .14) : s > .56 ? -.60 * k * ((s - .56) / .44) ** 1.6 : 0);
function lift(f) { f.up = true; f.w = 0; f.from = [...f.a, f.pitch, f.yaw]; }
function swing(f, i, to, yaw, k) {
  const w = f.w, e = ss(0, 1, w) * .75 + w * .25, end = ankle(to[0], to[1], yaw, .26 * k), arc = sin(PI * Math.min(1, w * 1.04)) ** 1.7 * (.36 + .56 * k); f.pitch = mix(f.from[3], .26 * k, ss(.05, .8, w)); f.yaw = f.from[4] + wrap(yaw - f.from[4]) * ss(0, .9, w);
  f.a = [mix(f.from[0], end[0], e), mix(f.from[1], end[1], ss(0, 1, w)) + arc, mix(f.from[2], end[2], e)]; f.to = to; f.toYaw = yaw;
}
function land(f, i) { f.up = false; f.x = f.to[0]; f.z = f.to[1]; f.yaw = f.toYaw; who.steps++; who.landed = i; }
function feet(dt) {
  const back = who.h + PSI, k = clamp(who.v / 8.5, 0, 1.1), out = (i) => back + (i ? -5 : 5), T = 1 / (STRIDE * clamp(who.v / 8.5, .3, 1.2) ** .42), b = back * D2R, vx = -sin(b) * who.v, vz = -cos(b) * who.v;
  if (who.v > .7) {
    if (!who.on) { who.on = true; const [a0, a1] = who.F.map((f) => own(f.x, f.z)[1]), air = who.F.findIndex((f) => f.up), lead = air >= 0 ? air : a0 > a1 ? 0 : 1; who.phase = (lead ? .5 : 0) + STAND + (air >= 0 ? who.F[air].w * (1 - STAND) : 0); }
    who.phase = (who.phase + dt / T) % 1;
    who.F.forEach((f, i) => {
      const p = (who.phase + i * .5) % 1;
      if (p < STAND) { if (f.up) land(f, i); f.pitch = roll(p / STAND, k); f.a = ankle(f.x, f.z, f.yaw, f.pitch); }
      else { if (!f.up) lift(f); f.w = (p - STAND) / (1 - STAND); const t = T * (1 - STAND) * (1 - f.w), h = place(i, .56), d = T * STAND * .5; swing(f, i, [h[0] + vx * (t + d), h[1] + vz * (t + d)], out(i), k); }
    });
  } else {
    who.on = false; const E = who.F.map((f, i) => { const h = place(i, .95); return hypot(f.x - h[0], f.z - h[1]) + Math.abs(wrap(f.yaw - out(i))) / 40; });
    who.F.forEach((f, i) => {
      if (f.up) { f.w = Math.min(1, f.w + dt / .40); swing(f, i, place(i, .95), out(i), .10); if (f.w >= 1) land(f, i); }
      else if (!who.F[1 - i].up && E[i] > .62 && E[i] >= E[1 - i]) { lift(f); swing(f, i, place(i, .95), out(i), .10); }
      if (!f.up) { f.pitch += -f.pitch * (1 - Math.exp(-dt * 12)); if (Math.abs(f.pitch) < .002) f.pitch = 0; f.a = ankle(f.x, f.z, f.yaw, f.pitch); }
    });
  }
}
// hip, knee and ankle from where the ankle has to be; q is the ankle in her axes before the hips turn and sway
const bendOf = (r) => PI - acos(clamp((L1 * L1 + L2 * L2 - r * r) / (2 * L1 * L2), -1, 1)), topOf = (r) => acos(clamp((L1 * L1 + r * r - L2 * L2) / (2 * L1 * r), -1, 1)), R0 = hypot(7.6, .1), K0 = bendOf(R0), H0 = atan2(-.1, 7.6) + topOf(R0);
const chain = (hip, knee, side, sd) => { let q = [sd * .98, -15.5, .1]; const X = (q, c, a) => { const C = cos(a), S = sin(a), y = q[1] - c[0], z = q[2] - c[1]; return [q[0], c[0] + y * C - z * S, c[1] + y * S + z * C]; }; q = X(q, [-11.6, -.1], knee); q = X(q, [-7.9, 0], hip); const C = cos(side), S = sin(side), x = q[0] - sd * .86, y = q[1] + 7.9; return [sd * .86 + x * C - y * S, -7.9 + x * S + y * C, q[2]]; };
function solve(i, f) {
  const g = who.gait, a = -g[0], [r0, k0] = own(f.a[0], f.a[2]), x0 = r0 - g[2], c = cos(a), s = sin(a), x = x0 * c + k0 * s, z = -x0 * s + k0 * c, sd = i ? 1 : -1, dx = x - sd * HIP[0], dy = f.a[1] - who.lift - HIP[1], side0 = atan2(dx, -dy) - sd * atan2(.12, 7.6), len = hypot(dx, dy), r = clamp(hypot(len, z), 1, L1 + L2 - .0005), knee = -(bendOf(r) - K0), hip0 = atan2(-z, len) + topOf(r) - H0; let hip = hip0, side = side0;
  for (let n = 0; n < 3; n++) { const e = chain(hip, knee, side, sd), hy = f.a[1] - who.lift; side += atan2(dx, -(hy + 7.9)) - atan2(e[0] - sd * .86, -(e[1] + 7.9)); hip += atan2(-z, hypot(dx, hy + 7.9)) - atan2(-e[2], hypot(e[0] - sd * .86, e[1] + 7.9)); }
  who.leg.set([hip, knee, f.pitch - hip - knee], i * 3); who.leg2.set([side, wrap(f.yaw - who.h - PSI) * D2R - g[0]], i * 2);
}

// ------------------------------------------------------------------ body
// ponytail: six points from the tie to the tip. Each hangs on the one above it by a spring that gets softer downwards, so a movement of the head runs down the hair and the tip arrives last
const HAIR = [[-.17, .05, .79], [-.12, -.53, 1.15], [-.24, -1.15, 1.36], [-.28, -1.78, 1.42], [-.31, -2.40, 1.44], [-.33, -3.05, 1.45]], STIFF = [900, 300, 165, 110, 82, 66], DAMP = [40, 11, 8, 6.6, 5.8, 5.2], LINK = HAIR.map((p, i) => (i ? hypot(...p.map((v, a) => v - HAIR[i - 1][a])) : 0));
const bodyToRoom = (q) => { const [x, z] = at(q[0] + who.gait[2], q[2] - who.gait[3] * (q[1] + 8)); return [x, q[1] + who.lift, z]; };
function hairAndCloth(dt) {
  const n = Math.max(1, Math.min(12, Math.ceil(dt / .009))), h = dt / n, W = HAIR.map(bodyToRoom); let S = who.sim; if (!S || hypot(S.p[0][0] - W[0][0], S.p[0][2] - W[0][2]) > 4) S = who.sim = { p: W.map((w) => [...w]), v: W.map(() => [0, 0, 0]), w: W, hem: [0, 0], hv: [0, 0], soft: 0, sv: 0, pel: null };
  const b = (who.h + PSI) * D2R, c = cos(b), s = sin(b), pel = bodyToRoom([0, -7, 0]);
  for (let j = 1; j <= n; j++) {
    const t = j / n; let ox = 0, oy = 0, oz = 0;
    for (let i = 0; i < 6; i++) {
      const p = S.p[i], v = S.v[i], T = [0, 1, 2].map((a) => mix(S.w[i][a], W[i][a], t)), Tv = [0, 1, 2].map((a) => (W[i][a] - S.w[i][a]) / dt); T[0] += ox * .92; T[1] += oy * .92; T[2] += oz * .92;
      for (let a = 0; a < 3; a++) { v[a] += ((T[a] - p[a]) * STIFF[i] - (v[a] - Tv[a] * .25) * DAMP[i]) * h; p[a] += v[a] * h; }
      if (i) { const q = S.p[i - 1], e = p.map((v, a) => v - q[a]), l = hypot(...e) || 1; { const f = hypot(e[0], e[2]), most = .5 * l; if (f > most) { e[0] *= most / f; e[2] *= most / f; } e[1] = -Math.sqrt(Math.max(l * l - Math.min(f, most) ** 2, 0)); } const m = LINK[i] / (hypot(...e) || 1); for (let a = 0; a < 3; a++) { const to = q[a] + e[a] * m, d = to - p[a]; p[a] = to; v[a] += d / h * .55; } }   // hair neither stretches nor stands up
      ox = p[0] - mix(S.w[i][0], W[i][0], t); oy = p[1] - mix(S.w[i][1], W[i][1], t); oz = p[2] - mix(S.w[i][2], W[i][2], t);
      const k = ox * s + oz * c; if (k < -.10 && i) { const d = -.10 - k; p[0] += d * s; p[2] += d * c; ox += d * s; oz += d * c; const u = v[0] * s + v[2] * c; if (u < 0) { v[0] -= u * s; v[2] -= u * c; } }   // it rests on her back, never in it
    }
  }
  for (let i = 0; i < 6; i++) { const x = S.p[i][0] - W[i][0], z = S.p[i][2] - W[i][2]; who.hair.set([clamp(x * c - z * s, -2.2, 2.2), clamp(S.p[i][1] - W[i][1], -.4, 1.4), clamp(x * s + z * c, -.12, 2.2)], i * 3); }
  S.w = W;
  // the shirt hangs free below the waist: it stays behind when the hips move and swings after them
  const vel = S.pel ? pel.map((v, i) => (v - S.pel[i]) / dt) : [0, 0, 0], acc = S.vel ? vel.map((v, i) => clamp((v - S.vel[i]) / dt, -120, 120)) : [0, 0, 0]; S.pel = pel; S.vel = vel; const d = Math.min(dt, .03);
  for (const [i, a] of [[0, 0], [1, 2]]) { S.hv[i] += (-S.hem[i] * 95 - S.hv[i] * 8 - acc[a] * .42 - vel[a] * .55) * d; S.hem[i] = clamp(S.hem[i] + S.hv[i] * d, -.34, .34); }
  S.sv += (-S.soft * 420 - S.sv * 15 - acc[1] * .5) * d; S.soft = clamp(S.soft + S.sv * d, -.07, .07); who.hem.set([S.hem[0] * c - S.hem[1] * s, S.hem[0] * s + S.hem[1] * c, S.soft]);
}
export function pose(dt, t) {
  const a = who.amp, q = 2 * PI * ((who.phase + .5) % 1), g = who.gait, idle = 1 - a;                     // q: her right foot's stride, 0 = its heel touches down
  g[0] = a * .115 * cos(q + .1); g[1] = -a * .05 * cos(q - .3); g[2] = a * .18 * cos(q - 2.478) + idle * who.room * (.13 * sin(t * .43) + .05 * sin(t * .97 + 1));
  who.leanV += ((clamp((who.v - (who.pv ?? who.v)) / Math.max(dt, .004), -30, 30) * .0035 + a * .035 - who.lean) * 90 - who.leanV * 13) * Math.min(dt, .03); who.pv = who.v; who.lean += who.leanV * Math.min(dt, .03); g[3] = who.lean;
  who.roll.set([a * .013 * cos(q - 1.536), a * .032 * cos(q - 1.03) - idle * who.room * .012 * sin(t * .43)]);
  let up = -a * (.20 + .114 * cos(2 * q - 1.152)) - .015 + .012 * sin(t * 1.5) * who.room * idle;
  for (const f of who.F) if (!f.up || f.w > .5) { const [r, k] = own(f.a[0], f.a[2]), x = r - g[2], sd = f === who.F[1] ? 1 : -1, hd = hypot(x - sd * HIP[0], k); up = Math.min(up, f.a[1] - HIP[1] + Math.sqrt(Math.max(1, LEG * LEG - hd * hd)) + (f.up ? .9 * (1 - ss(.5, .86, f.w)) : 0)); }
  who.lift += (up - who.lift) * (1 - Math.exp(-dt * (up < who.lift ? 34 : 18)));
  who.F.forEach((f, i) => solve(i, f)); who.feet = who.F.map((f) => [f.a[0], f.a[2], Math.max(0, f.a[1] - FL - ANKLE)]);
  for (let i = 0; i < 2; i++) { const s = (i ? -1 : 1) * cos(q - .419); who.arm.set([a * .20 * s + .012 * sin(t * 1.1 + i * 2) - who.lean * .6, .06 * who.room + a * (.30 + .11 * s) + .015 * sin(t * .9 + i)], i * 2); }
  hairAndCloth(dt); who.hem[3] = who.room * (.5 + .5 * sin(t * 1.5));                                       // breath
}

export function walk(dt, t, mx, my, looked, view, want) {
  const m = Math.min(1, hypot(mx, my)); who.idle = looked ? 0 : who.idle + dt; let goal = null, sp = 0;
  if (m > .12) {
    const ang = atan2(mx, my) / D2R; if (who.ref === null || Math.abs(wrap(ang - who.ang)) > 28 || Math.abs(ang) < 40) { who.ref = view.yaw; who.ang = ang; }
    if (who.last !== undefined && looked) who.ref += wrap(view.yaw - who.last); goal = -(who.ref + ang) - PSI; sp = PACE * (.42 + .58 * m);
  } else {
    who.ref = null; const rel = wrap(view.az - who.h), home = !who.x && !who.z && !who.h; if (home) want.az = clamp(wrap(want.az), HOME[0], HOME[1]);      // at the window the view goes as far round her as she can be seen well
    if (home) goal = null; else if (rel > REL[1]) goal = view.az - REL[1] + 12; else if (rel < REL[0]) goal = view.az - REL[0] - 12;
    else if (hypot(who.x, who.z) < 2.4 && Math.abs(wrap(who.h)) < 34 && who.v < .5 && (who.x || who.z || who.h)) { const e = 1 - Math.exp(-dt * 2.6); who.x -= who.x * e; who.z -= who.z * e; who.h -= wrap(who.h) * e; if (hypot(who.x, who.z) < .01 && Math.abs(who.h) < .1) who.x = who.z = who.h = 0; }   // back at her window
  }
  who.last = view.yaw;
  if (goal !== null) { const d = wrap(goal - who.h), r = (sp ? 185 : 115) * dt; who.h = wrap(who.h + clamp(d * Math.min(1, dt * (sp ? 6.5 : 4)), -r, r)); sp *= Math.max(.12, cos(clamp(d, -85, 85) * D2R)); }
  who.v = Math.max(0, who.v + clamp(sp - who.v, -26 * dt, 17 * dt)); if (!sp && who.v < .25) who.v = 0;
  if (who.v > .05) {
    const b = (who.h + PSI) * D2R, X = AX[0] + who.x, Z = AX[2] + who.z, nx = X - sin(b) * who.v * dt, nz = Z - cos(b) * who.v * dt, was = free(X, Z); let x = X, z = Z;
    if (free(nx, nz) || !was) { x = nx; z = nz; } else if (free(nx, Z)) x = nx; else if (free(X, nz)) z = nz; const gone = hypot(x - X, z - Z); who.x += x - X; who.z += z - Z; if (gone < who.v * dt * .3) who.v = Math.max(.6, who.v - 60 * dt);
  }
  who.amp += (clamp(who.v / 8.5, 0, 1) - who.amp) * (1 - Math.exp(-dt * 7));
  const away = hypot(who.x, who.z), room = Math.max(ss(.7, 2.6, away), ss(8, 28, Math.abs(who.h))); who.room += clamp(room - who.room, -dt * 2.2, dt * 2.2); who.far += (ss(1, 9, away + Math.abs(who.h) * .05) - who.far) * (1 - Math.exp(-dt * 2.2));
  feet(dt); pose(dt, t);
  // camera: she may lead it, it never leaves her
  const rel = wrap(want.az - who.h); if (sp && (rel > REL[1] || rel < REL[0])) want.az = who.h + clamp(rel, REL[0], REL[1]);
  if (sp && who.idle > .45) { want.az += wrap(who.h + PSI + 5 - want.az) * (1 - Math.exp(-dt * 1.5)); want.el += (mix(-6.5, 7, who.far) - want.el) * (1 - Math.exp(-dt * 1.2)); }
}
let boom = 8.5, rise = 0;
const aim = (az, el) => { const a = az * D2R, e = el * D2R; return [sin(a) * cos(e), sin(e), cos(a) * cos(e)]; };
const reachTo = (H, dir, full) => { for (let s = .9; s <= full + .3; s += .3) if (inside(H.map((v, i) => v + dir[i] * s))) return s - .5; return full; };
// how far back it may go this way, already giving way before something comes round the corner, so it never has to jump
const ahead = (H, az, el, full) => { let d = full; for (let o = -80; o <= 80; o += 10) { const m = reachTo(H, aim(az + o, el), full) + Math.abs(o) * .13; if (m < d) d = m; } return Math.min(d, reachTo(H, aim(az, el - 7), full) + 1.2, reachTo(H, aim(az, el + 7), full) + 1.2); };
export function camera(view, near, head, dt) {
  const f = who.far, H = toRoom(head), full = mix(near, 14, f), g = Math.max(ss(0, .02, f), ss(0, 10, Math.abs(who.h))); let d = full, want = 0;      // g: 0 while she looks out, where the camera only goes where the recorded one went
  if (g > 0) {
    d = mix(full, ahead(H, view.az, view.el + rise, full), g); const need = Math.min(full, 6.5);
    if (ahead(H, view.az, view.el, full) < need) { let best = -1; for (let r = 0; r <= 42; r += 6) { const m = Math.min(need, ahead(H, view.az, view.el + r, full)) - r * .02; if (m > best + .05) { best = m; want = r; } } }   // beside a bunk it looks over the top instead of pressing into her hair
  }
  rise = mix(rise, want, 1 - Math.exp(-dt * 5)); if (!g) rise = 0; const e = view.el + rise, dir = aim(view.az, e), hard = Math.max(1.6, reachTo(H, dir, full));
  boom = d < boom ? mix(boom, d, 1 - Math.exp(-dt * 9)) : mix(boom, d, 1 - Math.exp(-dt * 2.6)); if (!g) boom = full; boom = Math.min(boom, hard, full); const b = Math.max(1.6, boom);
  return { c: H.map((v, i) => v + dir[i] * b), yaw: mix(19.6, 11, f) * clamp(b / 8, .3, 1) - view.az, pitch: clamp(mix(-10.8, -9, f) - e * 1.05, -60, 14) };
}
export { inside };
rest();
