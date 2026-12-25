// Puts the place into the physics engine: ground, walls, rails and everything that can be knocked over.
import { height, AREA, ring, ringD } from './map.js';
import { G, groups } from './vehicle.js';
const Y = (a) => ({ x: 0, y: Math.sin(a / 2), z: 0, w: Math.cos(a / 2) });
export function pavement(w) {        // one pavement strip as triangles: top, kerb faces. Also used to draw it.
  const [a, b, i, o] = w, n = Math.ceil((b - a) / 3), P = [], U = [], I = [];
  for (let k = 0; k <= n; k++) { const s = a + (b - a) * k / n, q = [i, i, o, o].map((off, j) => { const p = ring(s, off + (j === 1 ? .06 * Math.sign(o - i) : 0)); return [p.x, height(p.x, p.z) + (j === 0 || j === 3 ? -.35 : .16), p.z]; }); q[2][1] += .02; for (const [j, p] of q.entries()) { P.push(...p); U.push(s, j === 2 ? Math.abs(o - i) / 3.3 + 1 : j === 3 ? Math.abs(o - i) / 3.3 + 1.2 : j); } if (k < n) for (let j = 0; j < 3; j++) { const v = k * 4 + j; I.push(v, v + 1, v + 4, v + 1, v + 5, v + 4); } }
  return { pos: new Float32Array(P), uv: new Float32Array(U), index: new Uint32Array(I) };
}
export function buildPhysics(R, L) {
  const world = new R.World({ x: 0, y: -9.81, z: 0 }); world.timestep = 1 / 120; const { x0, x1, z0, z1, step } = AREA, nc = (x1 - x0) / step, nr = (z1 - z0) / step, H = new Float32Array((nr + 1) * (nc + 1));
  for (let i = 0; i <= nc; i++) for (let j = 0; j <= nr; j++) H[i * (nr + 1) + j] = height(x0 + i * step, z0 + j * step);
  const still = (d, x, y, z, yaw, tag, fr = .6, g = groups(G.GROUND, 15)) => { const c = world.createCollider(d.setTranslation(x, y, z).setRotation(Y(yaw || 0)).setFriction(fr).setCollisionGroups(g)); tags.set(c.handle, tag); return c; }, tags = new Map(), C = R.ColliderDesc, solid = groups(G.PROP, 15);
  still(C.heightfield(nr, nc, H, { x: x1 - x0, y: 1, z: z1 - z0 }), (x0 + x1) / 2, 0, (z0 + z1) / 2, 0, { kind: 'ground' });
  for (const w of L.walks) { const m = pavement(w); still(C.trimesh(m.pos, m.index), 0, 0, 0, 0, { kind: 'ground' }); }
  for (const r of L.ramps) { const { w, l, h } = r, p = []; for (const s of [-1, 1]) p.push(s * w / 2, -.6, l / 2, s * w / 2, 0, l / 2, s * w / 2, h, -l / 2, s * w / 2, -.6, -l / 2); still(C.convexHull(new Float32Array(p)), r.x, r.y - .03, r.z, r.yaw, { kind: 'ground' }, .7); }
  for (const b of L.buildings) still(C.cuboid(b.w / 2, b.h / 2 + 2, b.d / 2), b.x, b.h / 2, b.z, 0, { kind: 'wall', hard: 1 }, .5, solid);
  for (const p of L.parapet) still(C.cuboid(.17, .55, 2.05), p.x, p.y + .5, p.z, p.yaw, { kind: 'rail', hard: 1 }, .28, solid);
  for (const p of L.rails) still(C.cuboid(.1, .45, 2.05), p.x, p.y + .45, p.z, p.yaw, { kind: 'rail', hard: .8 }, .25, solid);
  for (const p of L.jersey) still(C.convexHull(new Float32Array([-1, 1].flatMap((s) => [-1, 1].flatMap((e) => [s * .3, -.1, e * 1.5, s * .28, .1, e * 1.5, s * .1, .86, e * 1.5])))), p.x, p.y, p.z, p.yaw, { kind: 'wall', hard: 1 }, .35, solid);
  for (const p of L.palms) still(C.cylinder(2, .19), p.x, p.y + 1.9, p.z, 0, { kind: 'tree', hard: .9 }, .5, solid); for (const p of L.trees) still(C.cylinder(1.6, .24 * p.k), p.x, p.y + 1.4, p.z, 0, { kind: 'tree', hard: .9 }, .5, solid);
  for (const p of L.poles) still(C.cylinder(4, .17), p.x, p.y + 4, p.z, 0, { kind: 'tree', hard: .9 }, .5, solid); for (const b of L.boards) still(C.cylinder(3, .35), b.x, b.y + 3, b.z, 0, { kind: 'wall', hard: 1 }, .5, solid); for (const g of L.gantry) for (const s of [-1, 1]) { const p = ring(g.s, s * 11); still(C.cylinder(3, .25), p.x, p.y ?? height(p.x, p.z) + 3, p.z, 0, { kind: 'wall', hard: 1 }, .5, solid); }
  // things that stand until something hits them hard enough: `hold` is the push they take, in newton seconds
  const breakables = [], stand = (list, name, desc, up, hold, mass) => list.forEach((p, i) => { const c = still(desc(), p.x, p.y + up, p.z, p.yaw, null, .5, solid), b = { name, i, p, up, hold, mass, desc, c, body: null }; tags.set(c.handle, { kind: 'post', hard: .5, b }); breakables.push(b); });
  stand(L.lamps, 'lamp', () => C.cylinder(3.6, .10), 3.6, 2600, 190); stand(L.signs, 'sign', () => C.cylinder(1.25, .05), 1.25, 500, 22); stand(L.hydrants, 'hydrant', () => C.cylinder(.42, .16), .42, 1500, 70); stand(L.signals, 'signal', () => C.cylinder(3, .16), 3, 9000, 420);
  // loose things
  const loose = [], drop = (list, name, desc, up, mass) => list.forEach((p, i) => { const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(p.x, p.y + up + .02, p.z).setRotation(Y(p.yaw || 0)).setAngularDamping(.6).setLinearDamping(.08)), c = world.createCollider(desc().setMass(mass).setFriction(.6).setRestitution(.25).setCollisionGroups(groups(G.PROP, 15)), b); tags.set(c.handle, { kind: 'loose', hard: .25, name }); b.sleep(); loose.push({ name, i, b, home: { x: p.x, y: p.y + up + .02, z: p.z, yaw: p.yaw || 0 } }); });
  drop(L.cones, 'cone', () => C.cone(.34, .17), .34, 3.2); drop(L.drums, 'drum', () => C.cylinder(.48, .28), .48, 14); drop(L.crates, 'crate', () => C.cuboid(.55, .55, .55), .55, 34); drop(L.bins, 'bin', () => C.cylinder(.5, .3), .5, 28); drop(L.benches, 'bench', () => C.cuboid(.28, .4, .85), .4, 48);
  const snap = (b, dir) => { // it gives way: from now on it is a loose body
    const { c, p } = b; tags.delete(c.handle); world.removeCollider(c, false); const body = b.body = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(p.x, p.y + b.up, p.z).setRotation(Y(p.yaw || 0)).setLinvel(dir.x, 1.2, dir.z).setAngvel({ x: dir.z * .35, y: 0, z: -dir.x * .35 }).setAngularDamping(.5)), k = b.c = world.createCollider(b.desc().setMass(b.mass).setFriction(.6).setRestitution(.2).setCollisionGroups(groups(G.PROP, 15)), body); tags.set(k.handle, { kind: 'loose', hard: .4, name: b.name }); return body; };
  const mend = () => { for (const b of breakables) if (b.body) { tags.delete(b.c.handle); world.removeRigidBody(b.body); b.body = null; const c = b.c = still(b.desc(), b.p.x, b.p.y + b.up, b.p.z, b.p.yaw, null, .5, solid); tags.set(c.handle, { kind: 'post', hard: .5, b }); } for (const l of loose) { l.b.setTranslation(l.home, false); l.b.setRotation(Y(l.home.yaw), false); l.b.setLinvel({ x: 0, y: 0, z: 0 }, false); l.b.setAngvel({ x: 0, y: 0, z: 0 }, false); l.b.sleep(); } };
  return { world, tags, breakables, loose, snap, mend };
}
