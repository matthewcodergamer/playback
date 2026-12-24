// The weight of the hair. No drawing in here, so it also runs in node (pipeline/hair/fit.c is the same movement in C; fit.py fits the numbers to a recording with it).
// Every lock of the tail has one guide: a chain of joints with real weight, some springiness, and grip where it lies on neck, shoulders and back.
// Units: 1 is 9 cm. H is the head's place, B the shoulders': a rotation as three rows, and an offset.
const { min, max, exp, abs, sqrt, floor, hypot, sin } = Math, clamp = (v, a, b) => min(b, max(a, v)), G = 109;
// hold: how much the start of the tail keeps its groomed place; bend, tip, root: springiness, what is left of it at the end, how soon it fades
// air: how fast swinging dies down; calm: how much of the shape-keeping push is not turned into speed
// body: room the locks take up; bond, tear: how they cling, and how far apart (in their own distance) they let go; mate: rubbing between neighbours
// loose: in the lower half the locks let go of each other, so every wisp moves by itself
// grip, slide, up: friction where hair lies on top of something (up: how steep still counts as on top); down her back it glides
// weight: 1 is a heavy wet rope, less floats; vary: how differently the locks swing, so they drift apart; flutter, puff: moving hair trembles and opens up
// spring: the curls themselves: a tug draws them out straighter and slimmer, then they coil back and bounce a little; every lock at its own pace
export const DEFAULTS = { hold: 0.038, bend: 0.348, tip: 0.283, root: 2.87, air: 0.448, calm: 0.00832, body: 1.04, bond: 0.0152, tear: 3.23, mate: 0.0263, grip: 0.795, slide: 1.15, up: 0.132, weight: 0.451, vary: 0.987, flutter: 1.56, puff: 0.8, spring: .16, iters: 3, wind: [0, 0, 0] };
// her walk, fitted together with the hair: side to side, steps a second, start, up and down, twist and lean in degrees; neck: how far back the head turns about
export const GAIT = { amp: 0.184, freq: 0.932, phase: -3.2, bob: 0.149, twist: 3.46, roll: -0.815, neck: 0.0896 };
export function createSim(J, raw, set = {}) {
  const NG = J.guides, MG = J.joints, n3 = NG * MG * 3, S = { ...DEFAULTS, ...set }, G0 = new Float32Array(raw, J.off[3], n3), p = new Float32Array(n3), q = new Float32Array(n3), pre = new Float32Array(n3), seg = new Float32Array(n3), len = new Float32Array(NG * MG), Qt = new Float32Array(NG * MG * 4);
  for (let k = 0; k < NG * MG; k++) if (k % MG) { for (let c = 0; c < 3; c++) seg[k * 3 + c] = G0[k * 3 + c] - G0[k * 3 - 3 + c]; len[k] = hypot(seg[k * 3], seg[k * 3 + 1], seg[k * 3 + 2]); }
  const two = new Float32Array(NG * MG); for (let k = 0; k < NG * MG; k++) if (k % MG > 1) two[k] = min(hypot(G0[k * 3] - G0[k * 3 - 6], G0[k * 3 + 1] - G0[k * 3 - 5], G0[k * 3 + 2] - G0[k * 3 - 4]), (len[k] + len[k - 1]) * .975);
  // which locks lie next to each other, and how far apart at every joint: they cannot be in the same place, and they cling a little, so the tail opens like a fan and closes again
  const pairs = []; { const at = (s, i, c) => G0[(s * MG + i) * 3 + c], gap = (a, b, i) => hypot(at(a, i, 0) - at(b, i, 0), at(a, i, 1) - at(b, i, 1), at(a, i, 2) - at(b, i, 2)), seen = new Set(); for (let s = 1; s < NG; s++) { const d = []; for (let o = 1; o < NG; o++) if (o !== s) d.push([gap(s, o, 7), o]); d.sort((a, b) => a[0] - b[0]); for (const [, o] of d.slice(0, 8)) { const id = min(s, o) * 1000 + max(s, o); if (!seen.has(id)) { seen.add(id); pairs.push({ a: min(s, o) * MG, b: max(s, o) * MG, d: Float32Array.from({ length: MG }, (_, i) => gap(s, o, i)) }); } } } }
  const g = J.grid, [nx, ny, nz] = g.n, D = new Int16Array(raw, J.off[4], nx * ny * nz), cell = g.n.map((n, i) => (g.hi[i] - g.lo[i]) / (n - 1));
  const I = () => ({ r: [1, 0, 0, 0, 1, 0, 0, 0, 1], o: [0, 0, 0] }), H = I(), B = I(), wasH = I(), wasB = I(), cur = I(), body = I(), bodyWas = I(), copy = (a, b) => { a.r = [...b.r]; a.o = [...b.o]; }; let left = 0, clock = 0, fresh = true, held = null;
  const toQ = (r) => { const [a, b, c, d, e, f, g_, h, i] = r, t = a + e + i; let x, y, z, w; if (t > 0) { const s = sqrt(t + 1) * 2; w = s / 4; x = (h - f) / s; y = (c - g_) / s; z = (d - b) / s; } else if (a > e && a > i) { const s = sqrt(1 + a - e - i) * 2; w = (h - f) / s; x = s / 4; y = (b + d) / s; z = (c + g_) / s; } else if (e > i) { const s = sqrt(1 + e - a - i) * 2; w = (c - g_) / s; x = (b + d) / s; y = s / 4; z = (f + h) / s; } else { const s = sqrt(1 + i - a - e) * 2; w = (d - b) / s; x = (c + g_) / s; y = (f + h) / s; z = s / 4; } return [x, y, z, w]; };
  // how deep a joint sits in the head (or the body) and which way is out; 0 when it is clear
  const N_ = [0, 0, 0];
  function deep(k, F, y0, y1, m) {
    const r = F.r, x = p[k] - F.o[0], y = p[k + 1] - F.o[1], z = p[k + 2] - F.o[2], b = r[1] * x + r[4] * y + r[7] * z; if (y0 < y1 ? b < y0 : b > y0) return 0; const a = r[0] * x + r[3] * y + r[6] * z, c = r[2] * x + r[5] * y + r[8] * z;
    const u = (a - g.lo[0]) / cell[0], v = (b - g.lo[1]) / cell[1], w = (c - g.lo[2]) / cell[2]; if (u < 0 || v < 0 || w < 0 || u >= nx - 1 || v >= ny - 1 || w >= nz - 1) return 0; const i = floor(u), j = floor(v), l = floor(w), f = u - i, h = v - j, e = w - l, n0 = (i * ny + j) * nz + l, n1 = n0 + nz, n2 = n0 + ny * nz, n4 = n2 + nz;
    const a0 = D[n0], a1 = D[n0 + 1], b0 = D[n1], b1 = D[n1 + 1], c0 = D[n2], c1 = D[n2 + 1], d0 = D[n4], d1 = D[n4 + 1], z00 = a0 + (a1 - a0) * e, z01 = b0 + (b1 - b0) * e, z10 = c0 + (c1 - c0) * e, z11 = d0 + (d1 - d0) * e, y0_ = z00 + (z01 - z00) * h, y1_ = z10 + (z11 - z10) * h, d = (y0_ + (y1_ - y0_) * f) * g.k; if (d >= m) return 0;
    const gx = (y1_ - y0_) / cell[0], gy = ((z01 - z00) * (1 - f) + (z11 - z10) * f) / cell[1], gz = (((a1 - a0) * (1 - h) + (b1 - b0) * h) * (1 - f) + ((c1 - c0) * (1 - h) + (d1 - d0) * h) * f) / cell[2], n = hypot(gx, gy, gz) || 1; N_[0] = (r[0] * gx + r[1] * gy + r[2] * gz) / n; N_[1] = (r[3] * gx + r[4] * gy + r[5] * gz) / n; N_[2] = (r[6] * gx + r[7] * gy + r[8] * gz) / n; return (m - d) * min(1, abs(b - y0) / abs(y1 - y0));
  }
  const push = (k, d) => { p[k] += N_[0] * d; p[k + 1] += N_[1] * d; p[k + 2] += N_[2] * d; };
  // lying on something: the push itself gives no speed; a slow lock is held where it lies, a faster one is braked. What it lies on may move and takes it along
  function rest(k, d, F, P) {
    push(k, d); for (let c = 0; c < 3; c++) q[k + c] += N_[c] * d; let mx = 0, my = 0, mz = 0; if (P) { const x = p[k] - F.o[0], y = p[k + 1] - F.o[1], z = p[k + 2] - F.o[2], r = F.r, a = r[0] * x + r[3] * y + r[6] * z, b = r[1] * x + r[4] * y + r[7] * z, c = r[2] * x + r[5] * y + r[8] * z, s = P.r; mx = p[k] - (s[0] * a + s[1] * b + s[2] * c + P.o[0]); my = p[k + 1] - (s[3] * a + s[4] * b + s[5] * c + P.o[1]); mz = p[k + 2] - (s[6] * a + s[7] * b + s[8] * c + P.o[2]); }
    let vx = p[k] - q[k] - mx, vy = p[k + 1] - q[k + 1] - my, vz = p[k + 2] - q[k + 2] - mz; const vn = vx * N_[0] + vy * N_[1] + vz * N_[2]; vx -= N_[0] * vn; vy -= N_[1] * vn; vz -= N_[2] * vn; const v = hypot(vx, vy, vz), e = clamp((N_[1] - S.up) / .5, 0, 1), u = d * (.08 + .92 * e * e * (3 - 2 * e)), f = v < 1e-9 ? 0 : v < S.grip * u ? 1 : min(1, S.slide * u / v); p[k] -= vx * f; p[k + 1] -= vy * f; p[k + 2] -= vz * f;
  }
  const h = 1 / 120, KL = new Float32Array(MG), loose = Float32Array.from({ length: MG }, (_, i) => { const z = clamp((i / (MG - 1) - .35) / .5, 0, 1); return 1 - .85 * z * z * (3 - 2 * z); }), own = Float32Array.from({ length: NG }, (_, s) => { const r = sin(s * 12.9898) * 43758.5453; return 2 * (r - floor(r)) - 1; }); let pace = 0; const coil = new Float32Array(NG), coilV = new Float32Array(NG), was = new Float32Array(NG);
  function step() {
    clock += h; for (let i = 0; i < MG; i++) KL[i] = S.bend * (S.tip + (1 - S.tip) * max(1 - i / (MG - 1), 1e-3) ** S.root); let sum = 0; const q0 = toQ(cur.r), r = cur.r, o = cur.o, [wx, wy, wz] = S.wind, wl = hypot(wx, wy, wz);
    for (let s = 0; s < NG; s++) {
      const base = s * MG * 3, lag = exp(S.vary * own[s]); for (let i = 0; i < MG; i++) {
        const k = base + i * 3, gx = G0[k], g1 = G0[k + 1], g2 = G0[k + 2], tx = r[0] * gx + r[1] * g1 + r[2] * g2 + o[0], ty = r[3] * gx + r[4] * g1 + r[5] * g2 + o[1], tz = r[6] * gx + r[7] * g1 + r[8] * g2 + o[2]; if (!s || i < 2) { p[k] = q[k] = tx; p[k + 1] = q[k + 1] = ty; p[k + 2] = q[k + 2] = tz; if (!s) Qt.set(q0, i * 4); continue; }      // guide 0 is the combed part; the first joints are in the tie
        const t = i / (MG - 1), damp = exp(-h * S.air * (1 + t) * lag), vx = (p[k] - q[k]) * damp, vy = (p[k + 1] - q[k + 1]) * damp, vz = (p[k + 2] - q[k + 2]) * damp; q[k] = p[k]; q[k + 1] = p[k + 1]; q[k + 2] = p[k + 2];
        const sp = hypot(vx, vy, vz), w_ = S.flutter * sp / h * t; sum += sp; let fx = w_ * (sin(clock * 7.3 + s * 2.399 + i * .55) + .6 * sin(clock * 12.1 + s * 4.1 + i * .9)), fy = -G * S.weight + w_ * .5 * sin(clock * 8.7 + s * 1.7 + i * .7), fz = w_ * (sin(clock * 6.1 + s * 3.3 + i * .6) + .6 * sin(clock * 10.7 + s * 5.2 + i * .8)); if (wl > .01) { const e = (.5 + .5 * sin(clock * 2.3 + tx * .9 + tz * 1.3) + .35 * sin(clock * 5.7 + ty * 2.1 + s) + .2 * sin(clock * 11 + s * 2.4 + i * .5)) * t; fx += wx * e; fy += wy * e + wl * .12 * sin(clock * 7 + s) * t; fz += wz * e; }
        const kg = S.hold * (1 - t) ** 4 * (held ? .3 : 1); p[k] += vx + fx * h * h + (tx - p[k]) * kg; p[k + 1] += vy + fy * h * h + (ty - p[k + 1]) * kg; p[k + 2] += vz + fz * h * h + (tz - p[k + 2]) * kg;
        const w = held && held.w[s * MG + i]; if (w) for (let c = 0; c < 3; c++) p[k + c] += (held.to[c] + held.d[k + c] - p[k + c]) * w * .22;
      }
    }
    pace += (sum / (NG * MG) / h - pace) * .06; const room = S.body * (1 + S.puff * min(1, max(0, pace - 1.6) / 2.5)); pre.set(p);
    for (const { a, b, d } of pairs) for (let i = 2; i < MG; i++) { const k = (a + i) * 3, m = (b + i) * 3, x = p[m] - p[k], y = p[m + 1] - p[k + 1], z = p[m + 2] - p[k + 2], l = hypot(x, y, z) || 1e-6, want = d[i] * room; let e = 0; if (l < want) e = (l - want) * .30; else if (l > want * 1.25) e = (l - want * 1.25) * S.bond * loose[i] * max(0, 1 - (l / want - 1.25) / S.tear); if (S.mate && l < want * 1.7) for (let c = 0; c < 3; c++) { const dv = ((p[m + c] - q[m + c]) - (p[k + c] - q[k + c])) * S.mate * loose[i] * .5; q[k + c] -= dv; q[m + c] += dv; } if (!e) continue; const w = e / l * .5; p[k] += x * w; p[k + 1] += y * w; p[k + 2] += z * w; p[m] -= x * w; p[m + 1] -= y * w; p[m + 2] -= z * w; }
    for (let s = 1; s < NG; s++) {
      const base = s * MG * 3;
      for (let it = 0; it < S.iters; it++) {
        let x = q0[0], y = q0[1], z = q0[2], w = q0[3]; for (let i = 1; i < MG; i++) {        // each piece leans back towards its groomed bend against the piece before it, and keeps its length
          const k = base + i * 3, m = s * MG + i, L = len[m], sx = seg[k], sy = seg[k + 1], sz = seg[k + 2], cx = 2 * (y * sz - z * sy), cy = 2 * (z * sx - x * sz), cz = 2 * (x * sy - y * sx), ex = sx + w * cx + y * cz - z * cy, ey = sy + w * cy + z * cx - x * cz, ez = sz + w * cz + x * cy - y * cx;
          if (i > 1) {
            // springing back, length and no folding: whatever pushes a joint pushes the one above it the other way, or the lock would drive itself
            const free = i > 2, up = free ? .5 : 0, dn = 1 - up; let kl = KL[i], ax = (p[k - 3] + ex - p[k]) * kl, ay = (p[k - 2] + ey - p[k + 1]) * kl, az = (p[k - 1] + ez - p[k + 2]) * kl; p[k] += ax * dn; p[k + 1] += ay * dn; p[k + 2] += az * dn; p[k - 3] -= ax * up; p[k - 2] -= ay * up; p[k - 1] -= az * up;
            if (free) { const fx = p[k] - p[k - 6], fy = p[k + 1] - p[k - 5], fz = p[k + 2] - p[k - 4], l = hypot(fx, fy, fz) || 1; if (l < two[m]) { const c = (two[m] - l) / l, a = i > 3 ? .5 : 1; p[k] += fx * c * a; p[k + 1] += fy * c * a; p[k + 2] += fz * c * a; if (i > 3) { p[k - 6] -= fx * c * .5; p[k - 5] -= fy * c * .5; p[k - 4] -= fz * c * .5; } } }
            let dx = p[k] - p[k - 3], dy = p[k + 1] - p[k - 2], dz = p[k + 2] - p[k - 1]; const l = hypot(dx, dy, dz) || 1, c = (l - L) / l; dx *= c; dy *= c; dz *= c; p[k] -= dx * dn; p[k + 1] -= dy * dn; p[k + 2] -= dz * dn; p[k - 3] += dx * up; p[k - 2] += dy * up; p[k - 1] += dz * up;
            let d = deep(k, cur, .0, .30, .05); if (d) push(k, d); d = deep(k, body, .30, .0, .075); if (d) push(k, d);
          }
          const dx = p[k] - p[k - 3], dy = p[k + 1] - p[k - 2], dz = p[k + 2] - p[k - 1], l2 = hypot(dx, dy, dz) || 1, le = hypot(ex, ey, ez) || 1; let ax = (ey * dz - ez * dy) / (l2 * le), ay = (ez * dx - ex * dz) / (l2 * le), az = (ex * dy - ey * dx) / (l2 * le), aw = 1 + (ex * dx + ey * dy + ez * dz) / (l2 * le); const n = 1 / (hypot(ax, ay, az, aw) || 1); ax *= n; ay *= n; az *= n; aw *= n;
          const X = aw * x + ax * w + ay * z - az * y, Y = aw * y - ax * z + ay * w + az * x, Zz = aw * z + ax * y - ay * x + az * w, Ww = aw * w - ax * x - ay * y - az * z; x = X; y = Y; z = Zz; w = Ww; if (it === S.iters - 1) { const e = m * 4; Qt[e] = x; Qt[e + 1] = y; Qt[e + 2] = z; Qt[e + 3] = w; if (i === 1) { Qt[e - 4] = q0[0]; Qt[e - 3] = q0[1]; Qt[e - 2] = q0[2]; Qt[e - 1] = q0[3]; } }
        }
      }
      for (let k = base + 6; k < base + MG * 3; k++) q[k] += (p[k] - pre[k]) * S.calm;       // a little of the push is lost, as in real hair
      // hair does not stretch: what is still too long is drawn in from the tie down, and each joint feels the pull of the one below it (Mueller et al. 2012)
      for (let i = 2; i < MG; i++) { const k = base + i * 3, dx = p[k] - p[k - 3], dy = p[k + 1] - p[k - 2], dz = p[k + 2] - p[k - 1], l = hypot(dx, dy, dz) || 1, L = len[s * MG + i]; if (l > L) { const c = L / l - 1; p[k] += dx * c; p[k + 1] += dy * c; p[k + 2] += dz * c; if (i > 2) { q[k - 3] += dx * c * .9; q[k - 2] += dy * c * .9; q[k - 1] += dz * c * .9; } } }
      for (let i = 2; i < MG; i++) { const k = base + i * 3; let d = deep(k, body, .30, .0, .083); if (d) rest(k, d, body, bodyWas); d = deep(k, cur, .0, .30, .055); if (d) rest(k, d, cur, null); }
    }
    for (let s = 1; s < NG; s++) { const k = (s * MG + 9) * 3, v = hypot(p[k] - q[k], p[k + 1] - q[k + 1], p[k + 2] - q[k + 2]) / h, up_ = (p[k + 1] - q[k + 1]) / h, a = clamp((up_ - was[s]) / h / G, -2, 2), w = 13 * (1 + .25 * own[s]), to = -S.spring * (min(1, v / 9) + .55 * a); was[s] = up_; coilV[s] += (w * w * (to - coil[s]) - 2 * .16 * w * coilV[s]) * h; coil[s] = clamp(coil[s] + coilV[s] * h, -.30, .22); }
    for (let k = 0; k < n3; k++) if (!(abs(p[k]) < 60)) { settle(); return; }
  }
  const lerpR = (a, b, t) => { const v = a.map((x, i) => x + (b[i] - x) * t); let l = hypot(v[0], v[3], v[6]); v[0] /= l; v[3] /= l; v[6] /= l; const d = v[0] * v[1] + v[3] * v[4] + v[6] * v[7]; v[1] -= v[0] * d; v[4] -= v[3] * d; v[7] -= v[6] * d; l = hypot(v[1], v[4], v[7]); v[1] /= l; v[4] /= l; v[7] /= l; v[2] = v[3] * v[7] - v[6] * v[4]; v[5] = v[6] * v[1] - v[0] * v[7]; v[8] = v[0] * v[4] - v[3] * v[1]; return v; }, lerp = (F, a, b, t) => { F.r = lerpR(a.r, b.r, t); F.o = a.o.map((v, c) => v + (b.o[c] - v) * t); };
  function settle(time = 1.5) { for (const F of [cur, wasH]) copy(F, H); for (const F of [body, bodyWas, wasB]) copy(F, B); const r = H.r, o = H.o; for (let k = 0; k < n3; k += 3) for (let c = 0; c < 3; c++) p[k + c] = q[k + c] = r[c * 3] * G0[k] + r[c * 3 + 1] * G0[k + 1] + r[c * 3 + 2] * G0[k + 2] + o[c]; left = 0; fresh = false; const air = S.air; S.air = 6; for (let i = 0; i < time / h; i++) step(); S.air = air; q.set(p); coil.fill(0); coilV.fill(0); was.fill(0); }
  // the head goes from where it was to where it is now in small even steps, so a quick turn never tears the hair
  let quiet = 0; const same = (a, b) => { for (let i = 0; i < 9; i++) if (abs(a.r[i] - b.r[i]) > 1e-5) return false; return abs(a.o[0] - b.o[0]) + abs(a.o[1] - b.o[1]) + abs(a.o[2] - b.o[2]) < 1e-5; };
  function move(dt) { if (fresh) { settle(); return true; } quiet = pace < .06 && !held && hypot(...S.wind) < .01 && same(H, wasH) && same(B, wasB) ? quiet + dt : 0; if (quiet > .7) return false; left += min(dt, .1);      // hanging still: rest until something moves
    const n = floor(left / h); left -= n * h; for (let i = 1; i <= n; i++) { copy(bodyWas, body); lerp(cur, wasH, H, i / n); lerp(body, wasB, B, i / n); step(); } if (n) { copy(wasH, H); copy(wasB, B); } return n > 0; }
  // take hold of the tail at a point, pull it about, let go
  const grab = (at) => { const w = new Float32Array(NG * MG), d = new Float32Array(n3); let any = 0; for (let m = MG; m < NG * MG; m++) if (m % MG > 2) { const k = m * 3, x = p[k] - at[0], y = p[k + 1] - at[1], z = p[k + 2] - at[2], l = hypot(x, y, z); if (l < .75) { w[m] = (1 - l / .75) ** .6; d[k] = x * .8; d[k + 1] = y * .8; d[k + 2] = z * .8; any++; } } held = any ? { w, d, to: [...at] } : null; return !!any; };
  const pull = (to) => { if (!held) return; const o = MG * 3, t = [p[o], p[o + 1], p[o + 2]], v = to.map((x, c) => x - t[c]), l = hypot(...v), r = 2.6; held.to = l > r ? t.map((x, c) => x + v[c] / l * r) : to; }, letGo = () => { held = null; };
  return { S, H, B, p, Qt, G0, coil, move, settle, grab, pull, letGo, guides: NG, joints: MG, isHeld: () => !!held };
}
