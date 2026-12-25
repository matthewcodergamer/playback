// The Drive mode's physics on its own: how the cars sit, pull, stop, turn and slide, and that the map has no holes.
import test from 'node:test';
import assert from 'node:assert/strict';
import R from '../drive/vendor/rapier.js';
import { Vehicle, G, groups } from '../drive/vehicle.js';
import { height, ring, ringS, ringD, RING, ROAD } from '../drive/map.js';

await R.init();
const SHAPE = {
  pickup: { kind: 'pickup', radius: .335, wheels: { lf: { x: -.758, y: .335, z: -1.65 }, rf: { x: .758, y: .335, z: -1.65 }, lr: { x: -.757, y: .335, z: 1.285 }, rr: { x: .757, y: .335, z: 1.285 } }, lo: [-.948, .177, -2.636], hi: [.948, 1.44, 2.636], cabin: [-.55, .55, 1.42, .98, .60] },
  sedan: { kind: 'sedan', radius: .33, wheels: { lf: { x: -.755, y: .33, z: -1.336 }, rf: { x: .755, y: .33, z: -1.336 }, lr: { x: -.755, y: .33, z: 1.28 }, rr: { x: .755, y: .33, z: 1.28 } }, lo: [-.914, .164, -2.233], hi: [.915, 1.416, 2.233], cabin: [-.5, 1.1, 1.40, .97, .58] },
};
const make = (kind) => {
  const w = new R.World({ x: 0, y: -9.81, z: 0 }); w.timestep = 1 / 120;
  w.createCollider(R.ColliderDesc.cuboid(2000, 1, 2000).setTranslation(0, -1, 0).setFriction(.6).setCollisionGroups(groups(G.GROUND, 15)));
  const c = new Vehicle(R, w, SHAPE[kind], { x: 0, y: .02, z: 0, yaw: 0 }); for (const q of c.w) q.ground = 0; return { w, c };
};
const run = ({ w, c }, t, f = () => {}) => { for (let i = 0; i < t * 120; i++) { f(c, i / 120); c.step(1 / 120); w.step(); } };
const moving = (s, v) => { run(s, 1.5); s.c.body.setLinvel({ x: 0, y: 0, z: -v }, true); for (const w of s.c.w) w.w = v / s.c.r; };

for (const kind of ['pickup', 'sedan']) {
  test(`${kind}: stands still on its four springs`, () => {
    const s = make(kind); run(s, 3);
    assert.ok(s.c.speed < .05, `creeps at ${s.c.speed}`); assert.equal(s.c.grounded, 4);
  });
  test(`${kind}: pulls away, then stops from 100 km/h`, () => {
    const s = make(kind); run(s, 1); let t100 = 0; run(s, 14, (c, t) => { c.u.gas = 1; if (!t100 && c.vf > 27.8) t100 = t; });
    const [lo, hi] = kind === 'pickup' ? [6, 9.5] : [3.2, 5.5]; assert.ok(t100 > lo && t100 < hi, `0 to 100 in ${t100}`);
    const b = make(kind); moving(b, 27.8); const z = b.c.pos.z; run(b, 6, (c) => { c.u.brake = c.vf > 1 ? 1 : 0; });
    const far = Math.abs(b.c.pos.z - z); assert.ok(b.c.speed < 2 && far > 28 && far < 62, `stopped in ${far} m`);
  });
  test(`${kind}: the handbrake swings the back out and the car can be caught`, () => {
    const s = make(kind); moving(s, 19); let most = 0;
    run(s, 1, (c) => { c.u.steer = 1; c.u.hand = 1; c.u.gas = .3; most = Math.max(most, Math.abs(c.beta || 0)); });
    run(s, 3, (c) => { c.u.hand = 0; c.u.steer = 0; c.u.gas = .4; most = Math.max(most, Math.abs(c.beta || 0)); });
    assert.ok(most > .25, `slid ${most} rad`); assert.ok(Math.abs(s.c.beta || 0) < .35, 'comes back into line');
    const q = s.c.q; assert.ok(1 - 2 * (q.x * q.x + q.z * q.z) > .9, 'stays on its wheels');
  });
}
test('map: solid everywhere and level across the road', () => {
  for (let x = -250; x <= 250; x += 7) for (let z = -180; z <= 180; z += 7) assert.ok(Number.isFinite(height(x, z)));
  for (let s = 0; s < RING; s += 9) { const p = ring(s, 0); assert.ok(Math.abs(ringD(p.x, p.z)) < .05); const back = ringS(p.x, p.z), d = Math.abs(back - (((s % RING) + RING) % RING)); assert.ok(Math.min(d, RING - d) < .5, `${s} came back as ${back}`); const a = ring(s, ROAD * .6), b = ring(s, -ROAD * .6); assert.ok(Math.abs(height(a.x, a.z) - height(b.x, b.z)) < .25); }
});
