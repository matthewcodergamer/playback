// A car as a rigid body on four sprung wheels. Springs and dampers move the weight about, tyres push only as hard as their grip allows,
// the engine turns the driven wheels through a gearbox. No drawing in here: the same file runs in the game and in the tests.
import { surface, puddle, GRIP } from './map.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, mix = (a, b, t) => a + (b - a) * t, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z, cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k }), len = (a) => Math.hypot(a.x, a.y, a.z), unit = (a) => { const l = len(a) || 1; return { x: a.x / l, y: a.y / l, z: a.z / l }; };
export const rot = (q, v) => { const tx = 2 * (q.y * v.z - q.z * v.y), ty = 2 * (q.z * v.x - q.x * v.z), tz = 2 * (q.x * v.y - q.y * v.x); return { x: v.x + q.w * tx + q.y * tz - q.z * ty, y: v.y + q.w * ty + q.z * tx - q.x * tz, z: v.z + q.w * tz + q.x * ty - q.y * tx }; };
export const unrot = (q, v) => rot({ x: -q.x, y: -q.y, z: -q.z, w: q.w }, v);
// collision groups: what it is << 16 | what it touches
export const G = { GROUND: 1, CAR: 2, PROP: 4, BITS: 8 }, groups = (is, hits) => (is << 16) | hits;

export const SPECS = {
  //        old V8 pick-up: heavy nose, soft springs, back wheels only, few long gears
  pickup: { mass: 1620, com: [0, .52, -.18], k: [29500, 26500], c: [3000, 2700], arb: [8000, 3000], sag: .36, torque: 520, idle: 750, red: 4300, gears: [2.95, 1.95, 1.38, 1.0], final: 3.15, rear: 1, front: [1.12, .90], back: [.98, .72], brake: 5600, abs: false, drag: .58, inertia: [2650, 2850, 560], steer: 33, flywheel: .55 },
  //        sports saloon: stiffer, all wheels, most of the push at the back
  sedan: { mass: 1490, com: [0, .46, -.08], k: [35000, 34000], c: [3900, 3800], arb: [15000, 12500], sag: .32, torque: 490, idle: 850, red: 6700, gears: [3.4, 2.2, 1.55, 1.18, .94, .78], final: 3.75, rear: .68, front: [1.22, 1.0], back: [1.16, .84], brake: 7200, abs: true, drag: .42, inertia: [2050, 2250, 480], steer: 32, flywheel: .32 },
  traffic: { mass: 1380, com: [0, .48, -.05], k: [27000, 26000], c: [3100, 3000], arb: [9000, 7000], sag: .34, torque: 260, idle: 800, red: 5800, gears: [3.3, 2.0, 1.4, 1.05], final: 3.6, rear: 0, front: [1.0, .85], back: [.98, .82], brake: 5200, abs: true, drag: .5, inertia: [1900, 2050, 460], steer: 34, flywheel: .4 },
};
const grip = (s, peak, slide) => s < 1 ? peak * s * (1.9 - .9 * s) / 1.0 * (1 / (1.0)) * (s < 1 ? 1 : 1) : mix(peak, slide, sm(1, 4.2, s));

export class Vehicle {
  // shape: { kind, wheels: { lf:{x,y,z}, rf, lr, rr }, radius, lo, hi, cabin:[z0,z1,y,halfwidth] } in car space (y up from the ground, nose towards -z)
  constructor(R, world, shape, at, spec = SPECS[shape.kind] || SPECS.sedan) {
    this.R = R; this.world = world; this.shape = shape; this.s = spec; this.r = shape.radius; const m = spec.mass;
    const d = R.RigidBodyDesc.dynamic().setTranslation(at.x, at.y, at.z).setRotation({ x: 0, y: Math.sin((at.yaw || 0) / 2), z: 0, w: Math.cos((at.yaw || 0) / 2) }).setCcdEnabled(true).setCanSleep(false).setAngularDamping(.12)
      .setAdditionalMassProperties(m, { x: spec.com[0], y: spec.com[1], z: spec.com[2] }, { x: spec.inertia[0], y: spec.inertia[1], z: spec.inertia[2] }, { x: 0, y: 0, z: 0, w: 1 });
    this.body = world.createRigidBody(d); this.colliders = []; this.bend = null; this.hull();
    this.u = { gas: 0, brake: 0, steer: 0, hand: 0 }; this.gear = 1; this.rpm = spec.idle; this.shift = 0; this.steer = 0; this.health = 1; this.engineOn = true; this.air = 0; this.load = 0; this.boost = 0;
    this.w = ['lf', 'rf', 'lr', 'rr'].map((n, i) => { const p = shape.wheels[n], F = i < 2, k = spec.k[F ? 0 : 1], share = (F ? (shape.wheels.lr.z - spec.com[2]) : (spec.com[2] - shape.wheels.lf.z)) / (shape.wheels.lr.z - shape.wheels.lf.z);
      const L0 = spec.sag, rest = L0 + m * 9.81 * share / 2 / k; return { n, F, x: p.x, y: p.y, z: p.z, top: p.y + L0, L0, rest, L: L0, pL: L0, w: 0, a: 0, load: m * 9.81 * share / 2, on: true, flat: false, off: false, bent: 0, camber: 0, slip: 0, slide: 0, kind: 0, hit: null, wet: 0, spin: 0, I: 1.35 }; });
    this.contacts = []; this.vf = this.vs = this.beta = 0; this.grounded = 4;
  }
  // the outside shape for collisions: a tapered lower body and a cabin, both convex; after a crash they follow the bent metal
  hull() {
    const { R, world, shape } = this, { lo, hi, cabin } = shape, y0 = Math.max(lo[1], .20), y1 = cabin[3], x = hi[0], f = this.bend || ((p) => p), A = [], B = [];
    for (const s of [-1, 1]) { for (const [px, py, pz] of [[x * .80, y0 + .10, lo[2] + .05], [x * .82, y1 * .78, lo[2]], [x * .97, y0 + .06, lo[2] + .42], [x, y1 * .80, lo[2] + .5], [x * .93, y1 * .97, lo[2] + .75], [x, y0 + .02, 0], [x, y1 * .8, 0], [x * .92, y1 + .02, .2], [x, y1 * .8, hi[2] - .5], [x * .97, y0 + .08, hi[2] - .42], [x * .84, y0 + .14, hi[2] - .03], [x * .86, y1 * .9, hi[2]], [x * .9, y1, hi[2] - .35]]) A.push(...f([s * px, py, pz])); const [z0, z1, top, , hw] = cabin; for (const [px, py, pz] of [[x * .9, y1 - .03, z0 - .42], [x * .9, y1 - .03, z1 + .38], [hw, top, z0 + .12], [hw, top, z1 - .1]]) B.push(...f([s * px, py, pz])); }
    for (const c of this.colliders) world.removeCollider(c, false);
    this.colliders = [A, B].map((p) => world.createCollider(R.ColliderDesc.convexHull(new Float32Array(p)).setDensity(0).setFriction(.32).setRestitution(.10).setCollisionGroups(groups(G.CAR, 15)), this.body));
  }
  get pos() { return this.body.translation(); } get q() { return this.body.rotation(); } get vel() { return this.body.linvel(); }
  get speed() { return len(this.vel); }
  toWorld(p) { return add(this.pos, rot(this.q, p)); } toLocal(p) { return unrot(this.q, add(p, this.pos, -1)); }
  place(x, y, z, yaw) { const b = this.body, o = { x: 0, y: 0, z: 0 }; b.setTranslation({ x, y, z }, true); b.setRotation({ x: 0, y: Math.sin(yaw / 2), z: 0, w: Math.cos(yaw / 2) }, true); b.setLinvel(o, true); b.setAngvel(o, true); for (const w of this.w) { w.w = 0; w.L = w.pL = w.L0; } this.gear = 1; this.rpm = this.s.idle; this.steer = 0; }

  step(dt) {
    const { s, body, u, world, R } = this, q = this.q, P = this.pos, v = this.vel, av = body.angvel(); body.resetForces(false); body.resetTorques(false);
    const up = rot(q, { x: 0, y: 1, z: 0 }), fwd = rot(q, { x: 0, y: 0, z: -1 }), right = rot(q, { x: 1, y: 0, z: 0 }), C = add(P, rot(q, { x: s.com[0], y: s.com[1], z: s.com[2] }));
    const vf = dot(v, fwd), vs = dot(v, right), sp = Math.hypot(vf, vs), yaw = dot(av, up); this.vf = vf; this.vs = vs; this.beta = sp > 1.5 ? Math.atan2(vs, Math.abs(vf)) : 0;
    // steering: quick and wide when slow, small and calm when fast; it leans into a slide by itself, the way a driver's hands would
    const lim = mix(s.steer, 10.5, sm(3, 32, sp)) * Math.PI / 180, slideIn = clamp(this.beta, -.6, .6) * sm(4, 10, sp) * (vf > 0 ? .8 : 0), want = clamp(u.steer * lim + slideIn + clamp(-yaw * -.05, -.08, .08) * sm(5, 14, sp), -.62, .62);
    this.steer += clamp(want - this.steer, -dt * (3.6 + 2 * Math.abs(this.beta)), dt * (3.6 + 2 * Math.abs(this.beta)));

    // ---- engine and gears
    const on = this.w.filter((w) => !w.off), Rr = this.r, driven = (w) => !w.off && (w.F ? 1 - s.rear : s.rear) / 2; let ws = 0, wn = 0; for (const w of this.w) { const k = driven(w); ws += Math.abs(w.w) * k; wn += k; } ws = wn ? ws / wn : 0;
    let gas = this.engineOn ? u.gas : 0, brake = u.brake, rev = this.gear < 0; if (vf < 1.2 && brake > .05 && gas < .05) { if (vf < .8) this.gear = -1; } if (gas > .05 && (rev && vf > -1.5)) { this.gear = 1; } rev = this.gear < 0;
    if (rev) { const t = gas; gas = this.engineOn ? brake : 0; brake = t; }
    const ratio = (g) => (g < 0 ? 3.1 : s.gears[g - 1]) * s.final, over = ws * ratio(this.gear) * 9.549; this.shift = Math.max(0, this.shift - dt);
    const target = Math.max(s.idle, over, gas > .02 ? mix(s.idle, s.red * .52, gas) * (1 - sm(1, 7, sp)) : 0), free = s.idle + gas * (s.red - s.idle); // the clutch slips when pulling away
    this.rpm += ((this.shift > 0 ? Math.min(this.rpm, over) : on.some((w) => driven(w) && w.on) ? target : Math.max(target, free * .9)) - this.rpm) * Math.min(1, dt * (this.shift > 0 ? 9 : 14)); if (!this.engineOn) this.rpm += (0 - this.rpm) * dt * 3;
    if (this.shift <= 0 && !rev) { const n = s.gears.length, lazy = mix(.52, .93, Math.pow(u.gas, .8)), road = Math.hypot(vf, vs * .7) / Rr * 9.549; if (road * ratio(this.gear) > s.red * lazy && this.gear < n) { this.gear++; this.shift = .24; this.popped = true; } else if (this.gear > 1 && road * ratio(this.gear - 1) < s.red * mix(.36, .74, u.gas)) { this.gear--; this.shift = .14; } }
    const x = clamp(this.rpm / s.red, 0, 1.05), curve = clamp(.62 + 1.05 * x - .82 * x * x - Math.max(0, x - .93) * 5, 0, 1), sick = mix(.35, 1, clamp(this.health * 1.6, 0, 1)) * (this.health < .35 && Math.sin(this.rpm * .013 + P.x) > .55 ? .1 : 1);
    this.boost += (gas * x - this.boost) * Math.min(1, dt * 3); this.load += (gas - this.load) * Math.min(1, dt * 12);
    let drive = this.shift > 0 ? 0 : (gas * s.torque * curve * sick - (1 - gas) * sm(1.05, 1.8, this.rpm / s.idle) * s.torque * .09) * ratio(this.gear) * .9 * (rev ? -1 : 1); if (this.rpm > s.red) drive *= .1; this.drive = drive;

    // ---- springs: three feelers along each tyre, so that a curb lifts it round and not in one step
    const F = [0, 0, 0, 0]; let grounded = 0;
    for (const [i, w] of this.w.entries()) {
      w.on = false; if (w.off) { w.slip = w.slide = 0; continue; } const r = w.flat ? Rr * .74 : Rr, top = add(add(add(P, right, w.x), up, w.top), fwd, -w.z), dn = { x: -up.x, y: -up.y, z: -up.z }; let L = w.rest + .02, nrm = null;
      for (const o of [0, .55, -.55]) { const h = world.castRayAndGetNormal(new R.Ray(add(top, fwd, o * r), dn), w.rest + r + .05, true, undefined, groups(G.CAR, G.GROUND), undefined, body); if (!h) continue; const l = h.timeOfImpact - r * Math.sqrt(1 - o * o); if (l < L) { L = l; if (!nrm || o === 0) nrm = h.normal; } }
      w.pL = w.L; if (!nrm || L > w.rest) { w.L = Math.min(w.rest, w.L + dt * 2.2); w.load = 0; continue; }
      L = Math.max(L, w.rest - .30); w.L = L; w.on = true; w.nrm = dot(nrm, up) > .2 ? nrm : up; grounded++; const xs = w.rest - L, vs_ = clamp((w.pL - L) / dt, -4, 4), k = s.k[w.F ? 0 : 1], c = s.c[w.F ? 0 : 1]; F[i] = Math.max(0, k * xs + c * (vs_ > 0 ? .8 : 1.15) * vs_ + Math.max(0, xs - (w.rest - w.L0) - .11) * k * 5);
    }
    this.air = grounded ? 0 : this.air + dt; this.grounded = grounded;
    for (const [a, b, k] of [[0, 1, s.arb[0]], [2, 3, s.arb[1]]]) { const A = this.w[a], B = this.w[b]; if (A.off || B.off) continue; const f = k * (B.L - A.L); if (A.on) F[a] = Math.max(0, F[a] + f); if (B.on) F[b] = Math.max(0, F[b] - f); }

    // ---- tyres
    for (const [i, w] of this.w.entries()) {
      if (w.off) continue; const r = w.flat ? Rr * .74 : Rr, hub = add(add(add(P, right, w.x), up, w.top - w.L), fwd, -w.z), p = add(hub, up, -r); w.hub = hub;
      const toe = w.bent * (w.x > 0 ? 1 : -1), a = (w.F ? this.steer : 0) + toe, ca = Math.cos(a), sa = Math.sin(a), dirF = { x: fwd.x * ca + right.x * sa, y: fwd.y * ca + right.y * sa, z: fwd.z * ca + right.z * sa };
      const hb = u.hand && !w.F ? 1 : 0, Tb = (brake * s.brake * (w.F ? .62 : .38) + (hb ? 4200 : 0)) * .5 * (w.flat ? .8 : 1), Td = this.shift > 0 ? 0 : drive * driven(w) * mix(1, .5, sm(1.6, 5, w.S || 0));
      if (!w.on) { w.w += (Td / w.I) * dt * .35; const b = (Tb + 6) / w.I * dt; w.w = Math.abs(w.w) < b ? 0 : w.w - Math.sign(w.w) * b; w.w = clamp(w.w, -160, 160); w.a += w.w * dt; w.slip = w.slide = 0; w.hit = null; w.kind = -1; continue; }
      const n = w.nrm, sd = unit(cross(dirF, n)), f = unit(cross(n, sd)), rp = add(p, C, -1), vp = add(v, cross(av, rp)), vl = dot(vp, f), vt = dot(vp, sd), N = w.load = F[i];
      const kind = w.kind = w.ground ?? surface(p.x, p.z), g = GRIP[kind], wet = w.wet = kind === 1 ? puddle(p.x, p.z) : 0; let [mu, muS] = w.F ? s.front : s.back; mu *= g[0]; muS *= g[0] * (kind === 2 || kind === 3 ? 1.12 : 1); if (w.flat) { mu *= .62; muS *= .62; } mu *= 1 - .00001 * Math.max(0, N - 4000);
      if (!w.F) { const k = u.gas * .18 * sm(.06, .25, Math.abs(this.beta)); mu -= k * g[0]; muS -= k * .4 * g[0]; }
      let muY = hb ? .74 : 1; const base = Math.max(Math.abs(vl), 2.2), ty = vt / (Math.abs(vl) + 1.2) / .15, meff = s.mass / 4; let fl = 0, ft = 0, S = 0; const h = dt / 4;
      for (let j = 0; j < 4; j++) {            // the wheel's own spin moves faster than the car, so it gets smaller steps
        const sr = (w.w * r - vl) / base / .11; S = Math.hypot(sr, ty); const m = grip(S, mu, muS) * N / (S || 1); fl = sr * m; ft = -ty * m * muY;
        const cap = Math.abs(w.w * r - vl) * w.I / (r * r) / h * .9 + Math.abs(Td) / r; if (Math.abs(fl) > cap && S < 1.4) fl = Math.sign(fl) * cap;
        w.w += (Td - fl * r - g[1] * N * r * Math.sign(w.w) * sm(0, 1, Math.abs(w.w))) / w.I * h; let b = Tb / w.I * h; if (s.abs && !hb && Math.abs(vl) > 4 && Math.abs(w.w * r) < Math.abs(vl) * .84) b *= .12; w.w = Math.abs(w.w) < b ? 0 : w.w - Math.sign(w.w) * b;
      }
      if (Math.abs(vl) < .6 && Tb > 0) fl = clamp(-vl * meff / dt * .5, -mu * N, mu * N); const lat = Math.abs(vt) * meff / dt * .55; ft = clamp(ft, -lat, lat);
      w.a += w.w * dt; w.slip = w.w * r - vl; w.slide = vt; w.S = S; w.hit = p; w.vl = vl; w.skid = sm(1.05, 2.6, S) * sm(1.2, 3.5, Math.hypot(w.slip, vt)) * (N > 300 ? 1 : 0); w.fl = fl; w.ft = ft;
      const roll = add(p, up, .05);   // side force a little above the ground keeps the lean without tipping it over
      body.addForceAtPoint({ x: n.x * N + f.x * fl, y: n.y * N + f.y * fl, z: n.z * N + f.z * fl }, p, true); body.addForceAtPoint({ x: sd.x * ft, y: sd.y * ft, z: sd.z * ft }, roll, true);
    }
    // ---- air, and a little help against spinning round once the slide goes too far
    const D = s.drag * sp + 6; body.addForce({ x: -v.x * D, y: -v.y * D * .3, z: -v.z * D }, true); if (grounded > 2) body.addForce({ x: 0, y: -.9 * sp * sp, z: 0 }, true);
    if (grounded > 1 && sp > 4) { // yaw > 0 turns left; beta > 0 slides right, nose pointing left of the way it is going
      const deep = sm(.38, .8, Math.abs(this.beta)) * sm(4, 9, sp), more = yaw * this.beta > 0, T = -yaw * (more ? 5200 : 900) * deep - this.beta * 2600 * sm(.55, 1.1, Math.abs(this.beta)) * sm(4, 9, sp); body.addTorque({ x: up.x * T, y: up.y * T, z: up.z * T }, true);
    }
    if (this.air > .25 && up.y > .3) { const T = 900; body.addTorque({ x: right.x * T * (u.brake - u.gas) * -.4 - av.x * 350, y: -av.y * 200, z: right.z * T * (u.brake - u.gas) * -.4 - av.z * 350 }, true); }
    if (up.y < .35 && sp < 3 && (u.steer || u.gas)) { const T = -u.steer * 7000; body.addTorque({ x: fwd.x * T, y: fwd.y * T, z: fwd.z * T }, true); }   // on its side or roof: rock it back
  }
  // after world.step: where the metal touched something, how hard, and how fast it rubbed
  touch(dt) {
    const out = this.contacts; out.length = 0; const w = this.world;
    for (const c of this.colliders) w.contactPairsWith(c, (o) => w.contactPair(c, o, (m, flip) => {
      const n = m.numSolverContacts(); if (!n) return; let J = 0; for (let i = 0; i < m.numContacts(); i++) J += m.contactImpulse(i); if (J < 1) return;
      const nn = m.normal(), k = flip ? 1 : -1, p = { x: 0, y: 0, z: 0 }; for (let i = 0; i < n; i++) { const q = m.solverContactPoint(i); p.x += q.x / n; p.y += q.y / n; p.z += q.z / n; }
      const N = { x: nn.x * k, y: nn.y * k, z: nn.z * k }, ob = o.parent(), mine = this.body.velocityAtPoint(p), his = ob && ob.isDynamic() ? ob.velocityAtPoint(p) : { x: 0, y: 0, z: 0 }, rel = add(mine, his, -1), vn = dot(rel, N), t = add(rel, N, -vn);
      out.push({ p, n: N, J, dv: J / this.s.mass, vn, t, slide: len(t), other: o, body: ob });      // n points into this car
    }));
    return out;
  }
}
