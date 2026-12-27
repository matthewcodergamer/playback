// Her movements, and taking her about the cell. This file decides where she is and how her bones stand; window3d.js draws her and holds the camera.
//
// Everything she does is one of the animations that came with her. The animation tree, read from the leaves up:
//   stand   her two quiet idles, one melting into the other; for a few seconds after a run her alert one instead
//   pace    slow walk, walk, fast walk, jog, run and sprint, mixed by how fast she really goes. They run in step: the same foot lands at the same moment in each
//   ground  stand <-> pace, by how much she is walking
//   move    any one movement picked from the list, faded over `ground`
//   weight  over the finished mixture, nothing but her own weight: she tips into a start and back a little into a stop, leans into a bend, and her head turns first, then the shoulders, then the rest
//   feet    last of all, inverse kinematics: a shoe that stands is held on its spot of the floor, no shoe goes through it, hips and knees follow
// Bones are mixed as turns of each bone against the one that carries it, so that limbs keep their length in every mixture.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, soft = (t) => t * t * (3 - 2 * t), ease = (dt, k) => 1 - Math.exp(-dt * k);
export const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const STAND = [0, 1], PACE = [2, 3, 4, 5, 6, 7], MELT = .9, FADE = .3, ALERT = 18, WARY = 1.7;       // clip numbers; seconds one idle melts into the next, and a picked movement in or out; the alert idle, and for how long after a run
// metres a standing shoe may be off from the animation, and out from under the hip, before she takes an extra step; metres and radians after which it is set anew (standing: at once, and after a moment); seconds a small step takes
const SPEED = [[.75, 1.05, 1.75], 3.4, 6];                               // metres a second: the stick barely tilted, half way, all the way; one click of the stick; two
const REACH = .16, FAR = .46, NEAR = [.09, .03], TWIST = [.55, .2], STEP = .3;

export function makeHer(H, fetchClip, TALL, spawn, free) {
  const J = H.joints, up = H.up, at = H.at, B = H.bones, now = new Float32Array(J * 12), q = new Float32Array(J * 7);
  const clips = H.clips.map((c) => ({ ...c, keys: null, wait: null, stride: c.beats.length ? c.frames / c.beats.length / c.fps : 0 }));
  const load = (i) => clips[i].wait ||= fetchClip(clips[i].file).then((b) => { clips[i].keys = new Int16Array(b); }, (e) => { clips[i].wait = null; throw e; });
  const below = (root, but = -1) => { const o = []; for (let b = 0; b < J; b++) for (let k = b; k >= 0; k = up[k]) { if (k === but) break; if (k === root) { o.push(b); break; } } return o; };
  const LEG = ['L', 'R'].map((s, i) => ({ hip: B['thigh' + s], knee: B['calf' + s], foot: B['foot' + s], toe: B['toe' + s], thigh: below(B['thigh' + s], B['calf' + s]), calf: below(B['calf' + s], B['foot' + s]), end: below(B['foot' + s]), sole: H.soles[i] }));

  // ---------------------------------------------------------------- mixing: leaves are [clip, frame, weight]
  let leaves = [];
  const leaf = (i, sec, w) => { if (w > .001) leaves.push([i, sec * clips[i].fps, w]); };
  const loop = (i, t, w) => { const c = clips[i], len = c.frames / c.fps, period = len - c.blend, u = ((t % period) + period) % period; if (c.blend && u < c.blend && t >= c.blend) { const s = soft(u / c.blend); leaf(i, len - c.blend + u, w * (1 - s)); leaf(i, u, w * s); } else leaf(i, u, w); };
  const stand = (t, w) => { const len = STAND.map((i) => clips[i].frames / clips[i].fps), period = len.reduce((a, b) => a + b - MELT, 0); let u = ((t % period) + period) % period, c = 0; while (u >= len[c] - MELT) u -= len[c++] - MELT;
    if (u < MELT && t >= MELT) { const p = (c + STAND.length - 1) % STAND.length, s = soft(u / MELT); leaf(STAND[p], len[p] - MELT + u, w * (1 - s)); leaf(STAND[c], u, w * s); } else leaf(STAND[c], u, w); };
  const shares = (v) => { const o = PACE.map(() => 0); let k = 0; while (k < PACE.length - 2 && v > clips[PACE[k + 1]].pace) k++; const a = clips[PACE[k]].pace, b = clips[PACE[k + 1]].pace, x = clamp((v - a) / (b - a), 0, 1); o[k] = 1 - x; o[k + 1] = x; return o; };
  const inStep = (i, phi) => { const b = clips[i].beats, n = b.length, c = ((Math.floor(phi) % n) + n) % n, end = c + 1 < n ? b[c + 1] : b[0] + clips[i].frames; return (b[c] + (end - b[c]) * (phi - Math.floor(phi))) / clips[i].fps; };
  const blend = () => { // all leaves into one pose, then into matrices
    q.fill(0); let g = 0, sum = 0;
    for (const [i, frame, w] of leaves) { const c = clips[i], n = c.frames, f = ((frame % n) + n) % n, a = Math.floor(f), x = f - a, k = c.keys, S = J * 7; g += c.ground * w; sum += w;
      for (const [o, y] of [[a * S, w * (1 - x)], [((a + 1) % n) * S, w * x]]) for (let b = 0; b < S; b += 7) { const s = q[b] * k[o + b] + q[b + 1] * k[o + b + 1] + q[b + 2] * k[o + b + 2] + q[b + 3] * k[o + b + 3] < 0 ? -y / 32767 : y / 32767; for (let e = 0; e < 4; e++) q[b + e] += s * k[o + b + e]; for (let e = 4; e < 7; e++) q[b + e] += y * k[o + b + e] / 65536; } }
    for (let b = 0; b < J; b++) {
      const o = b * 7, l = 1 / Math.hypot(q[o], q[o + 1], q[o + 2], q[o + 3]), x = q[o] * l, y = q[o + 1] * l, z = q[o + 2] * l, w = q[o + 3] * l, X = at[b * 3], Y = at[b * 3 + 1], Z = at[b * 3 + 2], m = b * 12;
      const r = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)];
      const t = [X + q[o + 4] - r[0] * X - r[1] * Y - r[2] * Z, Y + q[o + 5] - r[3] * X - r[4] * Y - r[5] * Z, Z + q[o + 6] - r[6] * X - r[7] * Y - r[8] * Z];
      if (up[b] < 0) for (let k = 0; k < 3; k++) { now[m + k * 4] = r[k * 3]; now[m + k * 4 + 1] = r[k * 3 + 1]; now[m + k * 4 + 2] = r[k * 3 + 2]; now[m + k * 4 + 3] = t[k]; }
      else { const p = up[b] * 12; for (let k = 0; k < 3; k++) { const A = now[p + k * 4], C = now[p + k * 4 + 1], D = now[p + k * 4 + 2]; for (let e = 0; e < 3; e++) now[m + k * 4 + e] = A * r[e] + C * r[3 + e] + D * r[6 + e]; now[m + k * 4 + 3] = A * t[0] + C * t[1] + D * t[2] + now[p + k * 4 + 3]; } }
    }
    return g / sum; };

  // ---------------------------------------------------------------- small matrix tools: a bone's point in her own space (metres, y up, she faces -z), and turning a set of bones about a point
  const spot = (b, p) => { const m = b * 12; return [0, 4, 8].map((k) => now[m + k] * p[0] + now[m + k + 1] * p[1] + now[m + k + 2] * p[2] + now[m + k + 3]); }, joint = (b) => spot(b, [at[b * 3], at[b * 3 + 1], at[b * 3 + 2]]);
  const carry = (set, R, from, to) => { for (const b of set) { const m = b * 12, o = now.slice(m, m + 12); for (let k = 0; k < 3; k++) { for (let e = 0; e < 4; e++) now[m + k * 4 + e] = R[k * 3] * o[e] + R[k * 3 + 1] * o[4 + e] + R[k * 3 + 2] * o[8 + e]; now[m + k * 4 + 3] += to[k] - R[k * 3] * from[0] - R[k * 3 + 1] * from[1] - R[k * 3 + 2] * from[2]; } } };
  const turnY = (a) => { const c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 1, 0, s, 0, c]; };                          // the same way round as her heading
  const times = (A, C) => { const o = []; for (let k = 0; k < 3; k++) for (let e = 0; e < 3; e++) o.push(A[k * 3] * C[e] + A[k * 3 + 1] * C[3 + e] + A[k * 3 + 2] * C[6 + e]); return o; }, apply = (R, v) => [0, 3, 6].map((k) => R[k] * v[0] + R[k + 1] * v[1] + R[k + 2] * v[2]);
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(a[0], a[1], a[2]);
  const between = (a, b) => { const l = len(a) * len(b), c = dot(a, b) / l, v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]].map((x) => x / l), k = 1 / (1 + Math.max(c, -.999)); return [c + v[0] * v[0] * k, v[0] * v[1] * k - v[2], v[0] * v[2] * k + v[1], v[0] * v[1] * k + v[2], c + v[1] * v[1] * k, v[1] * v[2] * k - v[0], v[0] * v[2] * k - v[1], v[1] * v[2] * k + v[0], c + v[2] * v[2] * k]; };

  // ---------------------------------------------------------------- state
  const foot = () => ({ on: false, x: 0, z: 0, h: 0, ox: 0, oz: 0, oh: 0, y: 0, step: -1, quick: STEP, high: 0, from: null, lift: 0, roll: 0, ball: [0, 0], low: 0 }), feet = [foot(), foot()];
  let clock = 0, phi = 0, walking = 0, real = 0, still = 0, drop = 0, wary = 0, alert = 0, live = false, ground = clips[0].ground, picked = [];

  // one leg, so that its ankle comes to `to`; hip and hinge stay as they are
  const reach = (L, to) => { const h = joint(L.hip), k = joint(L.knee), a = joint(L.foot), l1 = len(sub(k, h)), l2 = len(sub(a, k)); let d = sub(to, h), far = len(d); const most = (l1 + l2) * .9995; if (far > most) { d = d.map((v) => v * most / far); to = h.map((v, e) => v + d[e]); far = most; }
    if (len(sub(to, a)) > 1e-5) {
      const n = d.map((v) => v / far), bend = sub(k, h), front = joint(L.toe).map((v, e) => v - a[e]), pole = bend.map((v, e) => v + front[e] * .02), along = dot(pole, n), side = pole.map((v, e) => v - n[e] * along), sl = len(side) || 1, cos = clamp((l1 * l1 + far * far - l2 * l2) / (2 * l1 * far), -1, 1), sin = Math.sqrt(1 - cos * cos), K = h.map((v, e) => v + n[e] * l1 * cos + side[e] / sl * l1 * sin);
      const R1 = between(bend, sub(K, h)), R2 = times(between(apply(R1, sub(a, k)), sub(to, K)), R1); carry(L.thigh, R1, h, h); carry(L.calf, R2, k, K);
    } return [a, to]; };
  // her weight: how far she tips (forward, to her right) and how far head and shoulders are ahead of the rest in a turn. The movement itself stays that of the clips
  const path = (from, to) => { const o = []; for (let b = from; b >= 0 && b !== to; b = up[b]) o.unshift(b); return o; }, NECK = path(B.head, up[B.neck]).map((b) => [b, below(b)]), SPINE = path(up[B.neck], B.pelvis).map((b) => [b, below(b)]), body = below(B.pelvis), tip = { f: 0, r: 0, head: 0, chest: 0, v: 0 };
  const weight = (dt, turn, push, spin) => {
    const a = (her.v - tip.v) / TALL / dt, v = her.v / TALL, to = { f: clamp(a * (a > 0 ? .034 : .026), -.10, .22), r: clamp(v * spin * .020, -.15, .15), head: push ? clamp(turn * .75, -1.05, 1.05) : 0, chest: push ? clamp(turn * .34, -.42, .42) : 0 }; tip.v = her.v; if (!(dt > 0)) return;
    tip.f += (to.f - tip.f) * ease(dt, Math.abs(to.f) > Math.abs(tip.f) ? 13 : 6); tip.r += (to.r - tip.r) * ease(dt, 7); tip.head += (to.head - tip.head) * ease(dt, 15); tip.chest += (to.chest - tip.chest) * ease(dt, 9);
    if (Math.abs(tip.chest) > .002) for (const [b, set] of SPINE) { const p = joint(b); carry(set, turnY(tip.chest / SPINE.length), p, p); } const more = tip.head - tip.chest; if (Math.abs(more) > .002) for (const [b, set] of NECK) { const p = joint(b); carry(set, turnY(more / NECK.length), p, p); }
    const l = Math.hypot(tip.f, tip.r); if (l < .002) return; const keep = LEG.map((L) => [joint(L.foot), L.end.map((b) => now.slice(b * 12, b * 12 + 12))]), g = [joint(B.pelvis)[0], ground, joint(B.pelvis)[2]], R = between([0, 1, 0], [Math.sin(l) * tip.r / l, Math.cos(l), -Math.sin(l) * tip.f / l]); carry(body, R, g, g);
    LEG.forEach((L, i) => { reach(L, keep[i][0]); L.end.forEach((b, n) => now.set(keep[i][1][n], b * 12)); });
  };

  const stands = (i) => { let s = 0; for (const [c, frame, w] of leaves) { const n = clips[c].frames, bits = +clips[c].down[((Math.round(frame) % n) + n) % n]; if (bits >> i & 1) s += w; } return s > .5; };
  const legs = (dt, hold) => { // two-bone inverse kinematics for both legs
    const c = Math.cos(her.h), s = Math.sin(her.h), X = her.x / TALL, Z = her.z / TALL, room = (p) => [X + c * p[0] - s * p[2], Z + s * p[0] + c * p[2]], own = (x, z) => [c * x + s * z, c * z - s * x], calm = walking < .35, wait = clamp(still / .5, 0, 1), goal = [];
    LEG.forEach((L, i) => {
      const f = feet[i], other = feet[1 - i], heel = spot(L.foot, L.sole[0]), ball = spot(L.foot, L.sole[1]), toe = spot(L.toe, L.sole[2]), w = room(ball), down = stands(i); f.lift = 0;
      if (!hold) { f.on = false; f.step = -1; const k = 1 - ease(dt, 9); f.ox *= k; f.oz *= k; f.oh *= k; }
      else if (f.step >= 0) { f.step += dt / f.quick; const k = 1 - soft(Math.min(1, f.step)); f.ox = f.from[0] * k; f.oz = f.from[1] * k; f.oh = f.from[2] * k; f.lift = f.high * Math.sin(Math.PI * Math.min(1, f.step)); if (f.step >= 1) { f.step = -1; f.on = false; } }
      else if (down) {
        if (f.on && Math.hypot(f.x - w[0], f.z - w[1]) > 1) Object.assign(f, { on: false, ox: 0, oz: 0, oh: 0 });      // she was put somewhere else
        if (!f.on) { f.on = true; f.x = w[0] + f.ox; f.z = w[1] + f.oz; f.h = her.h + f.oh; }
        f.ox = f.x - w[0]; f.oz = f.z - w[1]; f.oh = wrap(f.h - her.h); const off = Math.hypot(f.ox, f.oz), hp = joint(L.hip), sp = own(f.ox, f.oz), over = off > REACH && Math.hypot(ball[0] + sp[0] - hp[0], ball[2] + sp[1] - hp[2]) > FAR;
        if (calm) { if ((off > mix(NEAR[0], NEAR[1], wait) || Math.abs(f.oh) > mix(TWIST[0], TWIST[1], wait)) && other.step < 0 && (off > .25 || off + Math.abs(f.oh) * .15 >= Math.hypot(other.ox, other.oz) + Math.abs(other.oh) * .15)) { f.step = 0; f.quick = STEP; f.high = .05; f.from = [f.ox, f.oz, f.oh]; } }
        else if (over && other.on && other.down) { f.step = 0; f.quick = .2; f.high = .035; f.from = [f.ox, f.oz, f.oh]; }      // a sharp turn or start took it too far: a quick extra step, not a slide
        else if (over) { const k = Math.max(REACH, off - 1.3 * dt) / off; f.ox *= k; f.oz *= k; f.x = w[0] + f.ox; f.z = w[1] + f.oz; }
        if (Math.abs(f.oh) > .9) { f.oh = clamp(f.oh, -.9, .9); f.h = her.h + f.oh; }
      } else { f.on = false; const k = 1 - ease(dt, 13); f.ox *= k; f.oz *= k; f.oh *= k; }
      const low = Math.min(heel[1], ball[1], toe[1], spot(L.toe, L.sole[3])[1]) - ground, to = down && f.step < 0 ? -low : Math.max(0, -low); f.y = Math.max(-low, dt ? f.y + (to - f.y) * ease(dt, 22) : to);
      let R = turnY(f.oh); const A = joint(L.foot), o = own(f.ox, f.oz), arm = apply(R, sub(A, ball)), to3 = [ball[0] + arm[0] + o[0], ball[1] + arm[1] + f.y + f.lift, ball[2] + arm[2] + o[1]]; let to2 = to3;
      // a standing leg that is getting too short lifts its heel and rolls over the tip of the shoe, as people do, before the hips have to come down
      const tipArm = apply(R, sub(toe, A)), tipAt = to3.map((v, e) => v + tipArm[e]), fl = Math.hypot(tipArm[0], tipArm[2]) || 1, fx = tipArm[0] / fl, fz = tipArm[2] / fl, heelUp = (a) => { const c2 = Math.cos(a), s2 = Math.sin(a), b = fl * c2 + tipArm[1] * s2; return [tipAt[0] - fx * b, tipAt[1] - tipArm[1] * c2 + fl * s2, tipAt[2] - fz * b]; }; let best = 0;
      if (down && f.step < 0) { const h = joint(L.hip), k = joint(L.knee), most = (len(sub(k, h)) + len(sub(A, k))) * .997; while (best < .8 && len(sub(heelUp(best), h)) > most) best += .04; }
      f.roll += (best - f.roll) * (dt ? ease(dt, best > f.roll ? 30 : 14) : 1); if (f.roll > .001) { to2 = heelUp(f.roll); R = times(between([0, 1, 0], [Math.sin(f.roll) * fx, Math.cos(f.roll), Math.sin(f.roll) * fz]), R); }
      goal[i] = { R, A, to: to2 };
      f.ball = [w[0] + f.ox, w[1] + f.oz]; f.low = low + f.y + f.lift; f.down = down && f.step < 0;
    });
    // the hips come down as far as the lower of the two legs needs to reach its shoe
    let need = 0; LEG.forEach((L, i) => { const h = joint(L.hip), k = joint(L.knee), g = goal[i], r = (len(sub(k, h)) + len(sub(g.A, k))) * .9985, flat = Math.hypot(g.to[0] - h[0], g.to[2] - h[2]); need = Math.min(need, g.to[1] + Math.sqrt(Math.max(.05, r * r - flat * flat)) - h[1]); });
    need = Math.max(need, -.22); drop = dt ? drop + (need - drop) * ease(dt, need < drop ? 26 : 9) : need; for (let b = 0; b < J; b++) now[b * 12 + 7] += drop;
    LEG.forEach((L, i) => {
      const g = goal[i], [a, to] = reach(L, g.to);
      carry(L.end, g.R, a, to);
    });
  };
  // something solid ahead: she turns along it, by as little as it takes, instead of pushing sideways against it; straight into it, she stops
  let bend = 0;
  const way = (to, dt) => { const open = (a) => [.5, 1.3, 2.2].every((q) => free(her.x + Math.sin(a) * q, her.z - Math.cos(a) * q)); let best = null, cost = 9; for (let k = -13; k <= 13; k++) { const a = k * .105, c = Math.abs(a) + (bend * a < 0 ? .5 : 0); if (c < cost && open(to + a)) { cost = c; best = a; } }
    if (best === null) { bend *= 1 - ease(dt, 6); return null; } bend += (best - bend) * ease(dt, 14); return to + bend; };
  const tree = () => { // which leaves count how much, at this moment
    leaves = []; let m = 0; for (const p of picked) m += p.w; const k = m > 1 ? 1 / m : 1, rest = 1 - Math.min(1, m), w = soft(walking);
    const y = clips[ALERT].keys ? .5 * soft(alert) : 0; stand(clock, rest * (1 - w) * (1 - y)); if (y > .001) loop(ALERT, clock, rest * (1 - w) * y); if (w > .001) { const v = shares(real / TALL); PACE.forEach((i, n) => { if (v[n]) leaf(i, inStep(i, phi), rest * w * v[n]); }); } for (const p of picked) loop(p.i, p.t, p.w * k); };

  const her = {
    rig: { now, J, up, at, joint, carry, below, between, apply, turnY, LEG, B },                                  // for people.js, which seats and lays the others down
    fixed: null, x: spawn[0], z: spawn[1], h: 0, v: 0, move: null, away: false, ik: true, clips, load, feet,   // h: which way she faces, 0 is out of the window; move: a movement picked in the list; away: she has left her place at the window
    get state() { return her.move !== null ? her.move : walking < .3 ? 'idle' : real / TALL > 4.4 ? 'sprint' : real / TALL > 2.2 ? 'run' : 'walk'; }, get ground() { return ground; },
    get weights() { const o = {}; for (const [i, , w] of leaves) o[clips[i].name] = (o[clips[i].name] || 0) + w; return o; },
    poseAt(t) { leaves = []; stand(t, 1); ground = blend(); return now; },
    pose(time) { // the bones to draw; held still (`fixed`, or no step taken yet) the same moment always gives the same picture
      if (her.fixed === null && live) return now; const t = her.fixed ?? time; leaves = []; if (her.move === null) stand(t, 1); else loop(her.move, t, 1); ground = blend(); if (her.ik) { const keep = feet.map((f) => ({ ...f })), d = drop; for (const f of feet) Object.assign(f, foot()); legs(0, false); feet.forEach((f, i) => Object.assign(f, keep[i])); drop = d; } return now; },
    play(i) { return load(i).then(() => { her.move = i; her.away = true; her.v = 0; let p = picked.find((e) => e.i === i); if (!p) picked.push(p = { i, t: 0, w: 0 }); }); },
    stop() { her.move = null; },
    reset() { Object.assign(her, { x: spawn[0], z: spawn[1], h: 0, v: 0, move: null, away: false }); picked = []; bend = walking = real = still = drop = clock = wary = alert = 0; Object.assign(tip, { f: 0, r: 0, head: 0, chest: 0, v: 0 }); live = false; for (const f of feet) Object.assign(f, foot()); },
    step(dt, right, ahead, yaw, gear = 0) { // right, ahead: the stick, as seen from the camera; yaw: which way the camera looks; gear: how often the stick was clicked
      const push = Math.min(1, Math.hypot(right, ahead)), y = yaw * Math.PI / 180, h0 = her.h; let top = 0, d = 0, aim;
      if (push > .15) {
        her.move = null; const dx = Math.sin(y) * ahead + Math.cos(y) * right, dz = -Math.cos(y) * ahead + Math.sin(y) * right; aim = way(Math.atan2(dx, -dz), dt); d = wrap((aim ?? Math.atan2(dx, -dz)) - her.h); const quick = mix(5.5, 8, walking);
        her.h = wrap(her.h + clamp(d * Math.min(1, dt * 9), -quick * dt, quick * dt)); top = aim === null ? 0 : (gear ? SPEED[Math.min(gear, 2)] : push < .55 ? mix(SPEED[0][0], SPEED[0][1], (push - .15) / .4) : mix(SPEED[0][1], SPEED[0][2], soft((push - .55) / .45))) * TALL * Math.max(.12, Math.cos(clamp(d, -1.5, 1.5))) * mix(1, .6, Math.min(1, Math.abs(bend) / 1.3));
      } else bend = 0;
      her.v += clamp(top - her.v, -(gear ? 60 : 80) * dt, (gear ? 66 : 40) * dt); if (!top && her.v < .4) her.v = 0;
      const s = her.v * dt, x0 = her.x, z0 = her.z, x = x0 + Math.sin(her.h) * s, z = z0 - Math.cos(her.h) * s;
      if (s) { if (free(x, z)) { her.x = x; her.z = z; } else if (free(x, z0)) her.x = x; else if (free(x0, z)) her.z = z; }
      const gone = Math.hypot(her.x - x0, her.z - z0); real += (gone / dt - real) * ease(dt, 14); if (gone > .001) her.away = true; still = real > .5 ? 0 : still + dt;
      // the tree's own movement: weights glide, the stride goes exactly as fast as the floor
      const v = real / TALL, on = clamp((v - .12) / .45, 0, 1), was = walking; walking += clamp(on - walking, -dt / .32, dt / .2); if (was < .02 && walking >= .02) phi = Math.floor(phi) + (feet[0].oz <= feet[1].oz ? .62 : .12);
      const share = shares(v); let stride = 0; PACE.forEach((i, n) => { stride += share[n] * clips[i].pace * clips[i].stride; }); phi += v / stride * dt; clock += dt;
      for (const p of picked) { p.t += dt; p.w = clamp(p.w + (p.i === her.move ? dt : -dt) / FADE, 0, 1); } picked = picked.filter((p) => p.w > 0 || p.i === her.move);
      wary = real / TALL > 2.6 ? WARY : Math.max(0, wary - (walking < .3 ? dt : 0)); alert = clamp(alert + (wary > 0 ? dt / .35 : -dt / 1.1), 0, 1); if (wary > 0 && !clips[ALERT].wait) load(ALERT).catch(() => {});       // fetched the first time she runs
      tree(); ground = blend(); if (her.ik && her.move === null) weight(dt, d, push > .15, wrap(her.h - h0) / dt); live = true; if (her.ik) legs(dt, her.move === null || !clips[her.move].pace);
    },
  };
  return her;
}
