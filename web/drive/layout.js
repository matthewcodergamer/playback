// What stands where. Everything is made from numbers with a fixed seed, so the picture, the physics and the tests all see the same place.
import { ring, ringD, height, RING, ROAD, STREET, HX, HZ, CR, LOT, dirtK, RAMPS } from './map.js';
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, pick = (a) => a[Math.floor(rnd() * a.length)], span = (a, b) => a + (b - a) * rnd();
export const N0 = 130, C = Math.PI / 2 * CR, SIDE = { north: [-N0, N0], ne: [N0, N0 + C], east: [N0 + C, N0 + C + 120], se: [N0 + C + 120, N0 + 2 * C + 120], south: [N0 + 2 * C + 120, N0 + 2 * C + 380], sw: [N0 + 2 * C + 380, N0 + 3 * C + 380], west: [N0 + 3 * C + 380, N0 + 3 * C + 500], nw: [N0 + 3 * C + 500, RING - N0] };
const y = (x, z) => height(x, z), at = (s, off, o = {}) => { const p = ring(s, off); return { x: p.x, z: p.z, y: y(p.x, p.z), yaw: Math.atan2(-p.tx, -p.tz), s, ...o }; }, near = (x, z, list, r) => list.some((o) => Math.hypot(o.x - x, o.z - z) < r);
const jct = (x) => Math.abs(x) < STREET + 5;     // where the street meets the ring road

export function layout() {
  seed = 11; const L = { walks: [], buildings: [], lamps: [], palms: [], trees: [], bushes: [], poles: [], rails: [], parapet: [], jersey: [], signals: [], gantry: [], boards: [], signs: [], hydrants: [], cones: [], drums: [], crates: [], bins: [], benches: [], ramps: [], parked: [], skyline: [] };
  // pavements: [from s, to s, inner edge, outer edge]
  const E = ROAD, F = ROAD + 3.4; L.walks.push([SIDE.north[0] - C * .3, SIDE.east[1], E, F + 2.6], [SIDE.north[0], -STREET - 4, -F, -E], [STREET + 4, SIDE.east[1], -F, -E]);
  // houses. style 0 pastel hotel, 1 glass tower, 2 plain block, 3 warehouse
  const pastel = [[.80, .74, .62], [.78, .58, .52], [.58, .72, .70], [.82, .79, .74], [.70, .62, .50], [.60, .66, .74], [.80, .68, .48]], B = L.buildings;
  for (let x = -148; x < 150;) { const w = span(17, 29), h = pick([9, 12, 12.5, 16, 19]), d = span(15, 22); B.push({ x: x + w / 2, z: -HZ - F - 2.2 - d / 2, w, d, h, style: rnd() < .75 ? 0 : 2, c: pick(pastel) }); x += w + (rnd() < .3 ? span(6, 11) : 1.2); }
  for (let z = -78; z < 74;) { const w = span(18, 28), h = pick([11, 14, 18, 24]), d = span(15, 20); B.push({ x: HX + F + 2.2 + d / 2, z: z + w / 2, w: d, d: w, h, style: rnd() < .6 ? 0 : 2, c: pick(pastel) }); z += w + (rnd() < .4 ? span(6, 10) : 1.4); }
  for (const [x, z, w, d, h, st] of [[34, -88, 26, 17, 10, 0], [64, -89, 28, 16, 13, 0], [95, -88, 24, 17, 9, 2], [140, -70, 40, 34, 22, 2], [146, -22, 32, 30, 34, 1], [142, 34, 38, 26, 12, 0], [140, 74, 44, 26, 17, 2], [60, 62, 34, 24, 15, 2], [30, 78, 16, 22, 11, 0], [-222, -70, 26, 44, 9, 3], [-224, -10, 30, 40, 8, 3], [-222, 52, 26, 34, 10, 3], [-52, -84, 30, 15, 8, 3]]) B.push({ x, z, w, d, h, style: st, c: st === 3 ? pick([[.62, .60, .56], [.50, .55, .58], [.60, .48, .40]]) : pick(pastel) });
  for (const [x, z, w, h] of [[-90, -182, 28, 62], [-30, -186, 24, 84], [44, -184, 30, 70], [112, -188, 26, 96], [240, -60, 24, 74], [244, 24, 26, 88], [-150, -186, 26, 48]]) B.push({ x, z, w, d: w * .9, h, style: 1, c: pick([[.72, .74, .76], [.80, .78, .74], [.55, .62, .68]]) });
  for (let i = 0; i < 90; i++) { const a = rnd() * 6.283, r = span(430, 980), n = Math.sin(a) < -.15 || rnd() < .4, x = Math.cos(a) * r, z = Math.sin(a) * r + (Math.sin(a) > 0 ? 260 : 0); if (!n && z > 0 && z < 420) continue; L.skyline.push({ x, z, w: span(22, 48), d: span(22, 44), h: Math.pow(rnd(), 1.8) * 190 + 24, c: pick([[.60, .64, .70], [.70, .69, .68], [.52, .58, .66]]) }); }
  const free = (x, z, r = 1) => !B.some((b) => Math.abs(x - b.x) < b.w / 2 + r && Math.abs(z - b.z) < b.d / 2 + r) && Math.abs(ringD(x, z)) > ROAD + r && !(ringD(x, z) < 0 && Math.abs(x) < STREET + 1 + r) && !(x > LOT.x0 - r && x < LOT.x1 + r && z > LOT.z0 - r && z < LOT.z1 + r) && !(x > 0 && x < LOT.x0 + 1 && Math.abs(z + 22) < 4 + r);
  // lights, palms and the small things on the pavement
  for (let s = SIDE.north[0] + 8, k = 0; s < SIDE.east[1]; s += 17, k++) for (const side of [1, -1]) { const p = ring(s, side * (ROAD + 1.0)); if (side < 0 && jct(p.x) && p.z < 0) continue; if ((k + (side > 0 ? 0 : 1)) % 2 === 0) L.lamps.push(at(s, side * (ROAD + .8), { yaw: Math.atan2(-p.tx, -p.tz) + (side > 0 ? -Math.PI / 2 : Math.PI / 2) })); else L.palms.push(at(s + span(-2, 2), side * (ROAD + 1.3), { h: span(7, 11.5), lean: rnd() * 6.28, k: span(.85, 1.15) })); }
  for (let s = SIDE.south[0]; s < SIDE.south[1]; s += 32) L.lamps.push(at(s, -(ROAD + 1.3), { yaw: at(s, 0).yaw + Math.PI / 2 }));
  for (let s = SIDE.se[0]; s < SIDE.west[0]; s += 11) { const o = -(ROAD + span(3.4, 13)), p = ring(s, o); if (jct(p.x)) continue; if (free(p.x, p.z, 1) && rnd() < .85) L.palms.push(at(s + span(-3, 3), o, { h: span(6, 12), lean: rnd() * 6.28, k: span(.85, 1.2) })); }
  for (const x of [LOT.x0 - 2, LOT.x1 + 2.2]) for (let z = LOT.z0 + 4; z < LOT.z1; z += 13) if (Math.abs(z + 22) > 7 || x > 50) L.palms.push({ x, z, y: y(x, z), h: span(6, 9), lean: rnd() * 6.28, k: span(.8, 1.05) });
  for (let i = 0; i < 1500 && L.trees.length < 150; i++) { const x = span(-256, 200), z = span(-196, 124), d = ringD(x, z); if (d > -8 && d < 7 + ROAD) continue; if (dirtK(x, z) > .02 || (d < 0 && x > 0 && rnd() < .55) || (d > 0 && z > 118) || !free(x, z, 3.2) || near(x, z, L.trees, 5.4) || near(x, z, L.palms, 3)) continue; if (d > 0 && x > -170 && z > -170 && x < 235) continue; L.trees.push({ x, z, y: y(x, z), k: span(.75, 1.45), yaw: rnd() * 6.28, tint: rnd() }); }
  for (let i = 0; i < 1600 && L.bushes.length < 230; i++) { const x = span(-250, 190), z = span(-120, 124), d = ringD(x, z); if (Math.abs(d) < ROAD + 1.6 || dirtK(x, z) > .3 || !free(x, z, 1.4) || (d > 0 && x > -165)) continue; L.bushes.push({ x, z, y: y(x, z), k: span(.5, 1.25), yaw: rnd() * 6.28, tint: rnd() }); }
  for (let s = SIDE.sw[0] + 20; s < RING - N0 - 10; s += 36) L.poles.push(at(s, ROAD + 4.2));
  // edges of the road: the bridge rail along the bay, steel rails in the outer bends, concrete round the works
  for (let s = SIDE.se[1] - 26; s < SIDE.sw[0] + 26; s += 4) L.parapet.push(at(s + 2, ROAD + 1.0));
  for (const [a, b] of [[SIDE.se[0] - 6, SIDE.se[1] - 26], [SIDE.sw[0] + 26, SIDE.west[0] + 10], [SIDE.nw[0], RING - N0 - C * .3 - 4]]) for (let s = a; s < b; s += 4) L.rails.push(at(s + 2, ROAD + 1.1));
  for (let i = 0; i < 9; i++) L.jersey.push(at(SIDE.west[0] + 30 + i * 3.15, -(ROAD - 1.6 + i * .0)));
  for (let i = 0; i < 6; i++) { const x = -96 + i * 3.2, z = 30; L.jersey.push({ x, z, y: y(x, z), yaw: Math.PI / 2 }); }
  for (let i = 0; i < 8; i++) L.drums.push(at(SIDE.west[0] + 10 + i * 2.4, -(ROAD - 5.2 + i * .45)));
  for (let i = 0; i < 9; i++) L.cones.push({ x: 40 + i * 5.4, z: -36, y: y(40 + i * 5.4, -36) }); for (let i = 0; i < 7; i++) L.cones.push(at(SIDE.west[0] + 62 + i * 3, -(ROAD - 1.4 - i * .62)));
  for (const [x, z] of [[-40, 0], [-40, 1.25], [-38.8, .4], [-41, -30], [-132, -60], [-131, -58.8], [-88, 26]]) L.crates.push({ x, z, y: y(x, z), yaw: rnd() }); L.crates.push({ x: -39.4, z: .6, y: y(-39.4, .6) + 1.1, yaw: .4 });
  for (const r of RAMPS) { const c = Math.cos(r.yaw), s = Math.sin(r.yaw); L.ramps.push({ ...r, y: Math.min(y(r.x, r.z), y(r.x + s * r.l / 2, r.z + c * r.l / 2)) - .02 }); }
  for (let s = SIDE.north[0] + 22; s < SIDE.east[1]; s += 47) { L.hydrants.push(at(s, ROAD + .75)); L.bins.push(at(s + 9, ROAD + 2.7), at(s + 26, -(ROAD + 2.7))); L.benches.push(at(s + 15, ROAD + 2.6, { yaw: at(s + 15, 0).yaw + Math.PI / 2 })); }
  L.bins = L.bins.filter((b) => !jct(b.x)); L.signs.push(at(SIDE.ne[0] - 20, ROAD + .8, { text: 'curve' }), at(SIDE.west[0] - 40, -(ROAD + .9), { text: 'works' }), at(SIDE.west[0] - 12, -(ROAD + .9), { text: 'works' }), at(SIDE.south[0] - 18, -(ROAD + 1), { text: '45' }), at(SIDE.nw[1] - 6, -(ROAD + 1), { text: '35' }), { x: -STREET - 1.2, z: -HZ + ROAD + 2, text: 'stop', yaw: Math.PI }, { x: STREET + 1.2, z: HZ - ROAD - 2, text: 'stop', yaw: 0 }); for (const s of L.signs) s.y ??= y(s.x, s.z);
  L.signals.push({ x: -STREET - 3, z: -HZ - ROAD - 1.1, yaw: Math.PI, arm: 9.5 }, { x: STREET + 3.4, z: HZ - ROAD - 1.4, yaw: 0, arm: 9.5 }); for (const s of L.signals) s.y = y(s.x, s.z);
  L.gantry.push(at(SIDE.south[0] + 74, 0)); L.boards.push({ x: -206, z: 102, yaw: -.9, text: 0 }, { x: 104, z: 100, yaw: .5, text: 1 }, { x: -14, z: -101, yaw: 0, text: 2, h: 6 }); for (const b of L.boards) b.y = y(b.x, b.z);
  for (const [x, z, yw] of [[33, -52, 0], [39, -52, 0], [57, -52, Math.PI], [81, -52, 0], [87, 7, Math.PI], [75, 7, 0]]) L.parked.push({ x, z, yaw: yw, y: y(x, z) });
  return L;
}
