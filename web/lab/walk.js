// How she stands, walks and turns, and how the camera stays with her. MOVE only ever moves her, LOOK only ever goes round her.
// Her stride is a real person's, from the CMU motion capture database (pipeline/recon3d/hero/move.py); body.js turns it into bones.
import * as body from './body.js';
// The feet come first: each is put down on one spot of the floor and stays there; hips and knees are solved from where the feet are.
const D2R = Math.PI / 180, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, { sin, cos, hypot, atan2, acos, PI } = Math;
export const wrap = (a) => ((a + 540) % 360 + 360) % 360 - 180;
export const PSI = 16, AX = [-.93, 0, 5.24];               // how far her back is turned from the room's axis while she looks out, and the line she turns about
const PACE = 9.5, STRIDE = .826, STAND = .62, HOME = [-14, 38];   // 0.9 m a second (1 unit is 9 cm); strides a second; share of a stride a foot is on the ground; how far round her the camera keeps the full distance at the window
const FL = -16.39, REST = body.REST, HEEL = REST.heel, BALL = REST.ball;
const REACH = 3.2, foot = () => ({ x: 0, z: 0, yaw: 0, up: false, w: 0, dur: .4, from: [0, 0, 0, 0, 0], a: [0, 0, 0], pitch: 0 });
export const who = {};
export function rest() {
  Object.assign(who, { x: 0, z: 0, h: 0, v: 0, amp: 0, room: 0, far: 0, ref: null, ang: 0, idle: 9, steps: 0, landed: 0, on: false, phase: 0, lift: 0, hurry: 0, F: [foot(), foot()], feet: [[0, 0, 0], [0, 0, 0]], pv: null, last: undefined, lean: 0, leanV: 0, spin: 0, ph: null });
  settle();
}
export function settle() { body.reset(); who.pv = null; who.ph = null; who.on = false; who.F = [foot(), foot()]; who.F.forEach((f, i) => { const p = place(i, .95); f.x = p[0]; f.z = p[1]; f.yaw = who.h + PSI + (i ? -5 : 5); f.a = ankle(f.x, f.z, f.yaw, 0); }); }   // both feet under her, wherever she is
// room <-> her axes: r to her right, k behind her
const at = (r, k, h = who.h) => { const b = (h + PSI) * D2R, c = cos(b), s = sin(b); return [AX[0] + who.x + r * c + k * s, AX[2] + who.z - r * s + k * c]; };
const own = (x, z) => { const b = (who.h + PSI) * D2R, c = cos(b), s = sin(b), dx = x - AX[0] - who.x, dz = z - AX[2] - who.z; return [dx * c - dz * s, dx * s + dz * c]; };
const place = (i, wide, h) => at(i ? wide : -wide, .05, h);

// boxes she cannot walk through (bunks with their ladders, desk, partition, sink) and round things (table, its seats, the net bags on the bunk ends, which give way a good part: hang.js)
const BOX = [[4.4, 18.7, -9, 25.1], [27.6, 41.9, -9, 25], [50.8, 65.1, -9, 24.9], [-17.4, -10.6, 12.8, 31.6], [1.6, 2.8, 43, 64.4], [-10.6, -5.8, 56, 64.4], [-20, 70, -9, 1.2]], ROUND = [[37.89, 43.82, 7.5], [30.14, 36.13, 2], [30.2, 51.63, 2], [45.99, 51.59, 2], [45.99, 36.1, 2], [7.1, 25.9, .75], [17.3, 25.9, .6], [29.3, 25.8, .4], [38.8, 26, .6], [63, 26, .5]], R = 2.45, WALL = [-15.4, 65.9, 2.8, 62.4];
export const free = (x, z) => x > WALL[0] && x < WALL[1] && z > WALL[2] && z < WALL[3] && !BOX.some(([a, b, c, d]) => hypot(Math.max(a - x, 0, x - b), Math.max(c - z, 0, z - d)) < R - .25) && !ROUND.some(([a, b, r]) => hypot(x - a, z - b) < r + R - .35);
// what stops the camera on its way back from her: walls, ceiling, the bunks up to their top blankets, the desk, the partition
const SOLID = [...[4.9, 28.1, 51.3].flatMap((x) => [[x, x + 13.3, -16.4, 3.2, 0, 24.7]]), [-17.4, -10.9, -16.4, -2.2, 13, 31.4], [1.5, 2.9, -13, 5, 43, 64.4], [-10.6, -5.8, -16.4, -5, 56, 64.4], [4.9, 9.3, -12.4, -3, 24, 27.4], [15.6, 19, -7.5, -1.3, 24, 27.2], [28, 30.7, -5.7, -1, 24, 26.8], [37, 40.4, -7.1, -1.2, 24, 27.3], [61.5, 64.5, -10.5, -2.7, 24, 27.1]];
const inside = (p) => p[0] < -16.7 || p[0] > 67.2 || p[1] < -15.8 || p[1] > 13.6 || p[2] < .9 || p[2] > 63.7 || SOLID.some((s) => p[0] > s[0] - .45 && p[0] < s[1] + .45 && p[1] > s[2] - .35 && p[1] < s[3] + .35 && p[2] > s[4] - .45 && p[2] < s[5] + .45);

const rot = (h, x, z) => { const c = cos(h * D2R), s = sin(h * D2R); return [x * c + z * s, -x * s + z * c]; };
export const toRoom = (p) => { const [x, z] = rot(who.h, p[0] - AX[0], p[2] - AX[2]); return [AX[0] + who.x + x, p[1], AX[2] + who.z + z]; };
export const toHer = (p) => { const [x, z] = rot(-who.h, p[0] - AX[0] - who.x, p[2] - AX[2] - who.z); return [AX[0] + x, p[1], AX[2] + z]; };

// ------------------------------------------------------------------ feet
// where the ankle is when the foot stands at (x, z) and tips by `a`: over the heel when the toes are up, over the ball when the heel is up
const ankle = (x, z, yaw, a) => { const p = a > 0 ? HEEL : a < 0 ? BALL : 0, c = cos(a), s = sin(a), k = p + REST.ankle * s - p * c, y = REST.ankle * c + p * s, b = yaw * D2R; return [x + k * sin(b), FL + y, z + k * cos(b)]; };
const roll = (s, k) => (body.M ? body.curve(body.M.ground, s) : 0) * k;
function lift(f) { f.up = true; f.w = 0; f.from = [...f.a, f.pitch, f.yaw]; }
function swing(f, i, to, yaw, k) {      // through the air as the recorded foot goes: heel first off the ground, low under her, toes up before it lands
  const w = f.w, M = body.M, e = M ? body.curve(M.prog, w) : w, end = ankle(to[0], to[1], yaw, (M ? M.land0 : .2) * k); f.pitch = mix(f.from[3] * (1 - ss(0, .5, w)), (M ? body.curve(M.air, w) : 0), k); f.yaw = f.from[4] + wrap(yaw - f.from[4]) * ss(0, .9, w);
  f.a = [mix(f.from[0], end[0], e), mix(f.from[1], end[1], e) + (M ? body.curve(M.rise, w) * M.size : 0) * mix(.30, 1, k) + (1 - k) * .30 * sin(PI * w), mix(f.from[2], end[2], e)]; f.to = to; f.toYaw = yaw;
}
function land(f, i) { f.up = false; f.x = f.to[0]; f.z = f.to[1]; f.yaw = f.toYaw; who.steps++; who.landed = i; }
function feet(dt) {
  const back = who.h + PSI, k = clamp(who.v / 9.4, 0, 1), out = (i) => back + (i ? -5 : 5), T = 1 / (STRIDE * clamp(who.v / PACE, .3, 1.2) ** .42), b = back * D2R, vx = -sin(b) * who.v, vz = -cos(b) * who.v;
  if (who.v > .7) {
    if (!who.on) { who.on = true; const [a0, a1] = who.F.map((f) => own(f.x, f.z)[1]), air = who.F.findIndex((f) => f.up), lead = air >= 0 ? air : a0 > a1 ? 0 : 1; who.phase = (lead ? .5 : 0) + STAND + (air >= 0 ? who.F[air].w * (1 - STAND) : 0); }
    // on a sharp turn the foot on the ground is soon out of reach: she takes the next step earlier instead of stretching after it
    let far = 0; who.F.forEach((f, i) => { if (f.up) return; const [r, z] = own(f.x, f.z); far = Math.max(far, hypot(r - (i ? 1 : -1) * REST.hip[0], z)); }); who.hurry += (ss(REACH, REACH + .7, far) - who.hurry) * (1 - Math.exp(-dt * 30));
    who.phase = (who.phase + dt / T * (1 + 1.7 * who.hurry)) % 1;
    who.F.forEach((f, i) => {
      const p = (who.phase + i * .5) % 1;
      if (p < STAND) { if (f.up) land(f, i); f.pitch += (roll(p / STAND, k) - f.pitch) * (1 - Math.exp(-dt * 40)); f.a = ankle(f.x, f.z, f.yaw, f.pitch); }
      else { if (!f.up) lift(f); f.w = (p - STAND) / (1 - STAND); const t = T * (1 - STAND) * (1 - f.w), h = place(i, .62), d = T * STAND * .43; swing(f, i, [h[0] + vx * (t + d), h[1] + vz * (t + d)], out(i), k); }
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
const LINK = { room: (q) => { const [x, z] = at(q[0], q[2]); return [x, q[1], z]; }, back: (q) => { const [r, k] = own(q[0], q[2]); return [r, q[1], k]; } };
// hips: where the recorded ones go, but never further from a foot on the ground than her leg is long
export function pose(dt, t, gaze = [0, 0]) {
  const a = who.amp, p = (who.phase + .5) % 1, h = body.M ? body.hips(p, t, a) : [0, 0, 0], T = Math.min(dt, .03);
  who.leanV += ((clamp((who.v - (who.pv ?? who.v)) / Math.max(dt, .004), -30, 30) * .0042 - who.lean) * 90 - who.leanV * 13) * T; who.pv = who.v; who.lean += who.leanV * T;
  const s = who.ph === null ? 0 : wrap(who.h - who.ph) / Math.max(dt, .004); who.ph = who.h; who.spin += (clamp(s, -260, 260) - who.spin) * (1 - Math.exp(-dt * 6));
  let up = h[1] - .27 * a - .03;
  who.F.forEach((f, i) => { if (f.up && f.w <= .5) return; const [r, k] = own(f.a[0], f.a[2]), hd = hypot(r - h[0] - (i ? 1 : -1) * REST.hip[0], k - h[2]); up = Math.min(up, f.a[1] - REST.hip[1] + Math.sqrt(Math.max(1, REST.leg * REST.leg - hd * hd)) + (f.up ? .9 * (1 - ss(.5, .86, f.w)) : 0)); });
  who.lift += (up - who.lift) * (1 - Math.exp(-dt * (up < who.lift ? 34 : 18)));
  const A = who.F.map((f) => { const [r, k] = own(f.a[0], f.a[2]); return [r, f.a[1], k, wrap(f.yaw - who.h - PSI) * D2R, f.pitch, f.up]; }); who.feet = who.F.map((f) => [f.a[0], f.a[2], Math.max(0, f.a[1] - FL - REST.ankle)]);
  body.update(who, dt, t, p, [h[0], who.lift, h[2]], A, LINK, gaze);
}

export function walk(dt, t, mx, my, looked, view, want, gaze) {
  const m = Math.min(1, hypot(mx, my)); who.idle = looked ? 0 : who.idle + dt; let goal = null, sp = 0;
  if (m > .12) {
    const ang = atan2(mx, my) / D2R; if (who.ref === null || Math.abs(wrap(ang - who.ang)) > 28 || Math.abs(ang) < 40) { who.ref = view.yaw; who.ang = ang; }
    if (who.last !== undefined && looked) who.ref += wrap(view.yaw - who.last); goal = -(who.ref + ang) - PSI; sp = PACE * (.42 + .58 * m);
  } else {
    who.ref = null;
    if (hypot(who.x, who.z) < 2.4 && Math.abs(wrap(who.h)) < 34 && who.v < .5 && (who.x || who.z || who.h)) { const e = 1 - Math.exp(-dt * 2.6); who.x -= who.x * e; who.z -= who.z * e; who.h -= wrap(who.h) * e; if (hypot(who.x, who.z) < .01 && Math.abs(who.h) < .1) who.x = who.z = who.h = 0; }   // back at her window
  }
  who.last = view.yaw;
  if (goal !== null) { const d = wrap(goal - who.h), r = (sp ? 185 : 115) * dt; who.h = wrap(who.h + clamp(d * Math.min(1, dt * (sp ? 6.5 : 4)), -r, r)); sp *= Math.max(.12, cos(clamp(d, -85, 85) * D2R)); }
  who.v = Math.max(0, who.v + clamp(sp - who.v, -26 * dt, 17 * dt)); if (!sp && who.v < .25) who.v = 0;
  if (who.v > .05) {
    const b = (who.h + PSI) * D2R, X = AX[0] + who.x, Z = AX[2] + who.z, nx = X - sin(b) * who.v * dt, nz = Z - cos(b) * who.v * dt, was = free(X, Z); let x = X, z = Z;
    if (free(nx, nz) || !was) { x = nx; z = nz; } else if (free(nx, Z)) x = nx; else if (free(X, nz)) z = nz; const gone = hypot(x - X, z - Z); who.x += x - X; who.z += z - Z; if (gone < who.v * dt * .3) who.v = Math.max(.6, who.v - 60 * dt);
  }
  who.amp += (clamp(who.v / 9.4, 0, 1) - who.amp) * (1 - Math.exp(-dt * 7));
  const away = hypot(who.x, who.z), room = Math.max(ss(.7, 2.6, away), ss(8, 28, Math.abs(who.h))); who.room += clamp(room - who.room, -dt * 2.2, dt * 2.2); who.far += (ss(1, 9, away + Math.abs(who.h) * .05) - who.far) * (1 - Math.exp(-dt * 2.2));
  feet(dt); pose(dt, t, gaze);
  // camera: she may lead it, it never leaves her
  if (sp && who.idle > .45) { want.az += wrap(who.h + PSI + 5 - want.az) * (1 - Math.exp(-dt * 1.5)); want.el += (mix(-6.5, 7, who.far) - want.el) * (1 - Math.exp(-dt * 1.2)); }
}
let boom = 8.5, rise = 0;
const aim = (az, el) => { const a = az * D2R, e = el * D2R; return [sin(a) * cos(e), sin(e), cos(a) * cos(e)]; };
const reachTo = (H, dir, full) => { for (let s = .9; s <= full + .3; s += .3) if (inside(H.map((v, i) => v + dir[i] * s))) return s - .5; return full; };
// how far back it may go this way, already giving way before something comes round the corner, so it never has to jump
const ahead = (H, az, el, full) => { let d = full; for (let o = -80; o <= 80; o += 10) { const m = reachTo(H, aim(az + o, el), full) + Math.abs(o) * .13; if (m < d) d = m; } return Math.min(d, reachTo(H, aim(az, el - 7), full) + 1.2, reachTo(H, aim(az, el + 7), full) + 1.2); };
export function camera(view, near, head, dt) {
  const f = who.far, H = toRoom(head), full = mix(near, 14, f), g = Math.max(ss(0, .02, f), ss(0, 10, Math.abs(who.h)), ss(0, 6, wrap(view.az) - HOME[1]), ss(0, 6, HOME[0] - wrap(view.az))); let d = full, want = 0;      // g: 0 while she looks out, where the camera only goes where the recorded one went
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
