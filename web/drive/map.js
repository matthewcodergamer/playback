// The place: one ring road, a street across it, a dirt lot, a car park and the bay. Pure numbers, shared by the picture, the physics and the traffic.
// Metres; x east, y up, z south.
export const HX = 190, HZ = 120, CR = 60, ROAD = 8.6, STREET = 6, SEA = -1.7;
export const AREA = { x0: -260, x1: 260, z0: -200, z1: 170, step: 2 };
export const LOT = { x0: 24, x1: 96, z0: -58, z1: 14 }, DIRT = { x0: -172, x1: -18, z0: -98, z1: 64 };
export const PUDDLES = [[-60, -122.6, 7, 2.6], [96, -115.5, 6, 2.2], [185.5, -20, 2.4, 8], [120, 116, 9, 2.4], [-40, 124, 7, 2.2], [-187, 30, 2.5, 7], [2.5, 40, 2.2, 6], [60, -8, 5, 3.5], [-120, 10, 7, 5], [-62, -44, 5, 4]];
export const RAMPS = [{ x: -110, z: -22, yaw: 0, w: 5, l: 8, h: 1.35, dirt: 1 }, { x: -70, z: -6, yaw: Math.PI / 2, w: 5, l: 7.5, h: 1.2, dirt: 1 }, { x: 60, z: 4, yaw: Math.PI / 2, w: 3.6, l: 6.5, h: 1.25, dirt: 0 }];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const ringD = (x, z) => { const qx = Math.abs(x) - (HX - CR), qz = Math.abs(z) - (HZ - CR); return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - CR; };
const A = 2 * (HX - CR), B = 2 * (HZ - CR), Q = Math.PI / 2 * CR; export const RING = 2 * A + 2 * B + 4 * Q;
// a point on the ring road: s metres clockwise from the middle of the north side, off metres outwards; t is the way ahead, n points outwards
export function ring(s, off = 0) {
  s = ((s + A / 2) % RING + RING) % RING; const leg = [[-HX + CR, -HZ, 1, 0, A], [HX, -HZ + CR, 0, 1, B], [HX - CR, HZ, -1, 0, A], [-HX, HZ - CR, 0, -1, B]], cs = [[HX - CR, -HZ + CR, -Math.PI / 2], [HX - CR, HZ - CR, 0], [-HX + CR, HZ - CR, Math.PI / 2], [-HX + CR, -HZ + CR, Math.PI]];
  for (let i = 0; i < 4; i++) {
    const [x, z, tx, tz, L] = leg[i]; if (s < L) return { x: x + tx * s + tz * off, z: z + tz * s - tx * off, tx, tz, nx: tz, nz: -tx }; s -= L;
    if (s < Q) { const a = cs[i][2] + s / CR, c = Math.cos(a), k = Math.sin(a); return { x: cs[i][0] + c * (CR + off), z: cs[i][1] + k * (CR + off), tx: -k, tz: c, nx: c, nz: k }; } s -= Q;
  }
}
export function ringS(x, z) {      // the nearest place on the ring, as metres along it
  const cx = clamp(x, -HX + CR, HX - CR), cz = clamp(z, -HZ + CR, HZ - CR), dx = x - cx, dz = z - cz;
  if (Math.abs(dx) < 1e-6 && Math.abs(dz) < 1e-6) { const e = [z + HZ, HX - x, HZ - z, x + HX], i = e.indexOf(Math.min(...e)); return i === 0 ? x : i === 1 ? A / 2 + Q + z + B / 2 : i === 2 ? A / 2 + Q + B + Q + (A / 2 - x) : RING - A / 2 - Q - (z + B / 2); }
  if (dx === 0 || Math.abs(dx) < 1e-6) return dz < 0 ? x : A / 2 + Q + B + Q + (A / 2 - x); if (Math.abs(dz) < 1e-6) return dx > 0 ? A / 2 + Q + z + B / 2 : RING - A / 2 - Q - (z + B / 2);
  const a = Math.atan2(dz, dx); if (dx > 0 && dz < 0) return A / 2 + (a + Math.PI / 2) * CR; if (dx > 0) return A / 2 + Q + B + a * CR; if (dz > 0) return A / 2 + 2 * Q + B + A + (a - Math.PI / 2) * CR; return RING - A / 2 - Q + (a + Math.PI) * CR;
}
const wob = (x, z) => Math.sin(x * .21 + 1.3) * Math.sin(z * .17 + .4) * 2.2 + Math.sin(x * .07 + z * .05) * 1.6;
export const dirtK = (x, z) => sm(0, 5, Math.min(x - DIRT.x0, DIRT.x1 - x, z - DIRT.z0, DIRT.z1 - z) + wob(x, z));
// height of the ground: long easy swells everywhere, real bumps in the dirt, a beach that runs under the water
export function height(x, z) {
  const d = ringD(x, z), swell = .55 * Math.sin(x / 47 + .6) * Math.cos(z / 58) + .32 * Math.sin((x * .8 + z) / 29) + .16 * Math.sin(x / 13.7) * Math.sin(z / 15.1 + 1);
  let h = swell, k = dirtK(x, z); if (k > 0) for (const r of RAMPS) k *= sm(6, 15, Math.hypot(x - r.x, z - r.z));  // level ground round the ramps
  if (k > 0) h += k * sm(-10, -20, d) * (.42 * Math.sin(x / 4.6 + Math.sin(z / 9)) * Math.sin(z / 5.2 + 1.1) + .55 * Math.sin(x / 11.3 + 2) * Math.cos(z / 12.7) + .10 * Math.sin(x / 1.9) * Math.sin(z / 2.3));
  if (z > 60) h -= sm(131, 146, z + 1.4 * Math.sin(x / 9) + (Math.abs(x) > 130 ? (Math.abs(x) - 130) * .0 : 0)) * 4.4 * sm(0, 6, d - ROAD);
  return h;
}
export const puddle = (x, z) => { let m = 0; for (const [a, b, r, q] of PUDDLES) { const u = (x - a) / r, v = (z - b) / q, w = 1 - Math.hypot(u, v) + .14 * Math.sin(x * 1.7 + a) * Math.sin(z * 1.9 + b); if (w > m) m = w; } return sm(.06, .3, m); };
export const KIND = { ROAD: 0, WET: 1, DIRT: 2, GRASS: 3, SAND: 4, CONCRETE: 5 };
export function surface(x, z) {
  const d = ringD(x, z), wet = puddle(x, z) > .4;
  if (Math.abs(d) < ROAD + .2 || (Math.abs(x) < STREET + .2 && d < 0) || (x > LOT.x0 && x < LOT.x1 && z > LOT.z0 && z < LOT.z1) || (x > 0 && x < LOT.x0 + 1 && Math.abs(z + 22) < 4)) return wet ? 1 : 0;
  if (dirtK(x, z) > .5) return wet ? 1 : 2; if (d > 0 && z > 124) return 4; return 3;
}
//            grip, roll drag, dust 0..1
export const GRIP = [[1, .012, .02], [.72, .03, 0], [.66, .055, 1], [.60, .07, .35], [.55, .11, .7], [.95, .012, .05]];
