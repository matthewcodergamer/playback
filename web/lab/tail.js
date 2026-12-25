// Her hair: the ponytail of web/hair/ on this character. hairfit.py measured where it sits on her skull ("fit" in her.json); here it follows her head and chest, is lit by the same
// sun, lamps, window and walls as her skin and her clothes, and throws its shadow on them. The hair itself, its strands and its swing live in web/hair/.
import { loadHair } from '../hair/strands.js';

// Her skull is not quite the mannequin's: every combed hair is moved out or in until it lies as far from her skin as it lay from his, and what the tail bumps into becomes her neck,
// collar and shoulders. `solid` is the distance to her own surface on a coarse grid (hairfit.py). The loose curls at her forehead hang in longer, calmer waves, as in the recordings
export function fitted(get, fit, solid) {
  let J, lo; const look = (D, n, k, g) => { const s = g.n.map((_, i) => (n[i] - 1) / (g.hi[i] - g.lo[i])), o = [0, 0, 0, 0]; return (x, y, z) => { const c = (v, i) => Math.min(n[i] - 1.001, Math.max(0, (v - g.lo[i]) * s[i])), u = c(x, 0), v = c(y, 1), w = c(z, 2), i = u | 0, j = v | 0, l = w | 0, f = u - i, h = v - j, e = w - l, a = (i * n[1] + j) * n[2] + l, b = a + n[2], p = a + n[1] * n[2], q = p + n[2], A = D[a] + (D[a + 1] - D[a]) * e, B = D[b] + (D[b + 1] - D[b]) * e, C = D[p] + (D[p + 1] - D[p]) * e, E = D[q] + (D[q + 1] - D[q]) * e, F = A + (B - A) * h, G = C + (E - C) * h; o[0] = (F + (G - F) * f) * k; o[1] = (G - F) * s[0]; o[2] = ((B - A) * (1 - f) + (E - C) * f) * s[1]; o[3] = (((D[a + 1] - D[a]) * (1 - h) + (D[b + 1] - D[b]) * h) * (1 - f) + ((D[p + 1] - D[p]) * (1 - h) + (D[q + 1] - D[q]) * h) * f) * s[2]; const m = Math.hypot(o[1], o[2], o[3]) || 1; o[1] /= m; o[2] /= m; o[3] /= m; return o; }; };
  return async (f, as) => {
    if (as === 'json') { J = await get(f, as); lo = J.lo; return { ...J, lo: J.lo.map((v) => v - .1), hi: J.hi.map((v) => v + .1) }; }
    const raw = (await get(f, as)).slice(0), { hairs: N, points: NP, off: O, grid: g, tie } = J, A = new Uint16Array(raw, O[0], N * NP * 4), T = new Int8Array(raw, O[1], N * NP * 2), I = new DataView(raw, O[2], N * 24), D = new Int16Array(raw, O[4], g.n[0] * g.n[1] * g.n[2]), was = look(D.slice(), g.n, g.k, g), now = look(new Int16Array(solid), fit.n, fit.k, g), r = J.hi.map((v, i) => (v - lo[i]) / 65535), ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }, P = new Float32Array(NP * 3), S = new Float32Array(NP * 3), even = (a, times) => { for (let t = 0; t < times; t++) { let b = a.slice(0, 3); for (let i = 1; i < NP - 1; i++) for (let c = 0; c < 3; c++) { const k = i * 3 + c, v = (b[c] + 2 * a[k] + a[k + 3]) / 4; b[c] = a[k]; a[k] = v; } } };
    // the knot lies close at her nape, not a finger's width off it: everything near it moves in with it, the guides of the tail too. Below the knot the tail opens out at once,
    // and its locks turn in the tighter waves of the recordings
    let near = tie[2]; while (near > -1.5 && now(0, tie[1], near)[0] > .150) near -= .005; const inn = Math.min(0, near - tie[2]), kindOf = (s) => I.getUint8(s * 24 + 23), NG = J.guides, MG = J.joints, Q = new Float32Array(raw, O[3], NG * MG * 3), mid = new Float32Array(3 * 64), many = new Float32Array(64), BIN = .05;
    const pull = (a, k) => { const r = Math.hypot(a[k] - tie[0], a[k + 1] - tie[1], a[k + 2] - tie[2]), w = 1 - ss(.22, 1.5, r); a[k + 1] -= .02 * w; a[k + 2] += inn * w; }, open = (l) => .95 + .27 * (1 - ss(.40, 1.1, l)) + .10 * ss(.10, .34, l) * (1 - ss(.45, 1.1, l)), hang = (a, k, l) => { const w = ss(.02, .55, l); a[k + 1] -= .20 * w; a[k + 2] -= .07 * w * (1 - .6 * ss(1.2, 2.6, l)); };
    const at = (l, o) => { const b = Math.min(62.999, Math.max(0, l / BIN - .5)), i = b | 0, f = b - i; for (let c = 0; c < 3; c++) o[c] = mid[i * 3 + c] * (1 - f) + mid[i * 3 + 3 + c] * f; return o; }, get3 = (s) => { const at = s * NP * 4; for (let i = 0; i < NP; i++) for (let c = 0; c < 3; c++) P[i * 3 + c] = lo[c] + A[at + i * 4 + c] * r[c]; };
    for (let s = 0; s < N; s++) if (kindOf(s) === 1) { get3(s); let l = 0; for (let i = 0; i < NP; i++) { if (i) l += Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 1] - P[i * 3 - 2], P[i * 3 + 2] - P[i * 3 - 1]); const b = Math.min(63, l / BIN | 0); many[b]++; for (let c = 0; c < 3; c++) mid[b * 3 + c] += P[i * 3 + c]; } }
    for (let b = 0; b < 64; b++) for (let c = 0; c < 3; c++) mid[b * 3 + c] = many[b] ? mid[b * 3 + c] / many[b] : mid[b * 3 - 3 + c];
    const o3 = [0, 0, 0], a3 = [0, 0, 0], b3 = [0, 0, 0];
    const wave = (a, k, l, lock, wisp, own) => {      // l: how far down the tail; lock, wisp: 0..1, which one this hair belongs to; own: 0..1, its own
      at(l, o3); at(l - .06, a3); at(l + .06, b3); const t = [0, 1, 2].map((c) => b3[c] - a3[c]), m = Math.hypot(...t) || 1; for (let c = 0; c < 3; c++) t[c] /= m; const u = [t[1], -t[0], 0], um = Math.hypot(...u) || 1; u[0] /= um; u[1] /= um; const v = [t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0]], g = open(l);
      const from = .04 + .30 * (lock * 13.3 % 1) + .10 * own, f = (lock * 7.13 % 1) * 6.283 + (wisp - .5) * 1.3 + (own - .5) * .55, len = (.66 + .30 * (lock * 3.71 % 1)) * (1 + .09 * (own - .5)), turn = lock * 11.7 % 1 < .5 ? 1 : -1, much = (.048 + .036 * (lock * 5.31 % 1)) * (.62 + .76 * (own * 7.7 % 1)) * ss(from, from + .55, l), x = f + 6.283 * l / len, p = much * Math.sin(x), q = turn * much * .8 * Math.cos(x);
      for (let c = 0; c < 3; c++) a[k + c] = o3[c] + (a[k + c] - o3[c]) * g + u[c] * p + v[c] * q; };
    for (let g = 1; g < NG; g++) { let l = 0; const raw3 = Q.slice(g * MG * 3, (g + 1) * MG * 3); for (let i = 0; i < MG; i++) { const k = (g * MG + i) * 3; if (i) l += Math.hypot(raw3[i * 3] - raw3[i * 3 - 3], raw3[i * 3 + 1] - raw3[i * 3 - 2], raw3[i * 3 + 2] - raw3[i * 3 - 1]); at(l, o3); const w = open(l); for (let c = 0; c < 3; c++) Q[k + c] = o3[c] + (Q[k + c] - o3[c]) * w; hang(Q, k, l); pull(Q, k); const n = now(Q[k], Q[k + 1], Q[k + 2]), d = Math.max(0, .07 - n[0]); if (i) for (let c = 0; c < 3; c++) Q[k + c] += n[c + 1] * d; } }
    // tied back with the fingers, hours ago. The hairs wander and cross instead of lying side by side like the teeth of a comb; it stands up from the forehead, slackens towards the knot and
    // sags there in small loops; some hairs have worked loose, short broken ones stand off everywhere, and over the forehead a few locks fall forward and curl
    const hs = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); }, { sin, cos, min, max, PI } = Math, TURN = 6.2832;
    const messy = (s, long, side) => {
      const lock = I.getUint8(s * 24 + 20) / 255, sub = I.getUint8(s * 24 + 21) / 255, own = hs(s), two = hs(s + .37), pick = hs(s * 1.7 + 5), much = min(1, long / 1.6), at = (u, c) => { const x = u * (NP - 1), i = min(NP - 2, x | 0), f = x - i; return S[i * 3 + c] * (1 - f) + S[i * 3 + 3 + c] * f; }; S.set(P);
      if (side < 44 && P[2] < -.62 && pick < .115) {  // wisps at the hairline, a few hairs each: out of the hair, over, and down to the side in a loose curl. Every hair of a wisp has its own length, and they part towards the ends
        const g = pick / .115 * 11 | 0, x0 = [-.60, -.47, -.36, -.22, -.10, .06, .17, .30, .41, .52, .63][g] + (own - .5) * .05, way = x0 > -.05 ? 1 : -1, rim = min(1, Math.abs(x0) / .55), L = (.26 + .34 * hs(g + 9) + .16 * rim) * (.55 + .45 * two), f = hs(g + 3) * TURN + (own - .5) * .7, curl = (.030 + .030 * hs(g + 5)) * (.7 + .6 * own), part = (own - .5) * .16;
        const y0 = P[1], z0 = P[2], r = [P[0] * .3 + x0 * .7, y0 + .02, z0 + .03]; { const n = now(...r); for (let c = 0; c < 3; c++) r[c] -= n[c + 1] * (n[0] - .012); }
        for (let i = 0; i < NP; i++) { const k = i * 3, u = i / (NP - 1), w = f + TURN * (.9 + .5 * hs(g + 31)) * u, q = [r[0] + way * L * (.22 * u + (.52 - .30 * rim) * u * u) + part * u * u + curl * cos(w) * u, r[1] + .15 * L * sin(2.6 * u) - L * (.62 + .30 * rim) * u * u + curl * .6 * sin(w) * u, r[2] - .06 * sin(PI * .8 * u) - curl * .7 * sin(w) * u], n = now(...q), d = .012 + (.030 + .055 * two) * sin(PI * .75 * u) + max(0, curl * sin(w + 1) * u) - n[0], h = d > 0 ? 1 : ss(.25, 0, u) * .8 + .35; for (let c = 0; c < 3; c++) P[k + c] = q[c] + n[c + 1] * d * h; }
        I.setUint8(s * 24 + 23, 2); I.setFloat32(s * 24 + 16, L, true); return true; }
      if (pick > .895) {                              // broken ones that stand off
        const a = .02 + .72 * own, l = .12 + .24 * two, up = .035 + .13 * hs(s + .71) ** 2, f = hs(s + .13) * TURN, w = .012 + .030 * hs(s + .29); for (let i = 0; i < NP; i++) { const k = i * 3, u = i / (NP - 1), v = min(.93, a + l * u), p = [at(v, 0), at(v, 1), at(v, 2)], n = now(...p), q = up * sin(PI * .78 * u) + .012; P[k] = p[0] + n[1] * q + w * u * cos(f + 9 * u); P[k + 1] = p[1] + n[2] * q + w * u * sin(f + 7 * u); P[k + 2] = p[2] + n[3] * q + w * u * sin(f + 11 * u); }
        I.setUint8(s * 24 + 23, 1); I.setFloat32(s * 24 + 16, long * l, true); return true; }   // they belong to the head: only the long loose ones swing by themselves
      const a = Math.atan2(P[0], (P[1] - tie[1]) * .68 + (P[2] - tie[2]) * .73), ridge = .5 * sin(a * 12 + 1.6 * sin(a * 5 + .7)) + .32 * sin(a * 25 + 2.1) + .18 * sin(a * 41 + .4), top = ss(1.1, 2.1, P[1]), front = ss(-.55, -1.15, P[2]) * ss(1.45, 1.95, P[1]), low = ss(1.75, 1.05, P[1]), stray = max(0, own - .84) / .16, slack = .03 + .16 * hs(lock * 61) ** 2 + .07 * two * two;
      const P0 = P[0], f1 = .5 + .6 * hs(lock * 91), p1 = hs(lock * 37), f2 = 1.1 + 1.2 * hs(sub * 53), p2 = hs(sub * 71), f3 = 2 + 3 * two;
      for (let i = 1; i < NP; i++) {
        const k = i * 3, u = i / (NP - 1), h = min(NP - 1, i + 1) * 3, g = k - 3, t = [S[h] - S[g], S[h + 1] - S[g + 1], S[h + 2] - S[g + 2]], m = Math.hypot(...t) || 1, n = now(S[k], S[k + 1], S[k + 2]), c = [(t[1] * n[3] - t[2] * n[2]) / m, (t[2] * n[1] - t[0] * n[3]) / m, (t[0] * n[2] - t[1] * n[1]) / m], e = sin(PI * u ** .72) * much, loose = ss(.45, .84, u) * (1 - ss(.90, 1, u));
        const across = e * (.085 * sin(TURN * (u * f1 + p1)) + .046 * sin(TURN * (u * f2 + p2)) + .020 * sin(TURN * (u * f3 + own)) + stray * .12 * sin(TURN * (u * (.7 + two) + own * 5)));
        const off = e * (.62 + .38 * ss(-.85, .10, S[k + 2])) * (.026 + .026 * top * (1 - u) + .026 * ridge * (.6 + .4 * sin(u * 7 + a * 3)) + .024 * sin(TURN * (u * f2 * .8 + p1)) + .020 * (lock - .5) + stray * (.02 + .11 * two)) + front * .045 * ss(.75, .25, Math.abs(P0)) * sin(PI * min(1, u * 2.1)) * (.65 + .7 * hs(lock * 17)) + loose * slack * (.35 + .5 * low) + e * .070 * ss(-.75, .10, S[k + 2]) * ss(.22, .55, u) * (1 - ss(.68, .96, u));
        P[k] += c[0] * across + n[1] * off; P[k + 1] += c[1] * across + n[2] * off - loose * slack * (.35 + .65 * low); P[k + 2] += c[2] * across + n[3] * off;
      }
      return true;
    };
    for (let s = 0; s < N; s++) {
      const at = s * NP * 4, sort = kindOf(s), tail = I.getUint16(s * 24, true) !== 0; get3(s); let turned = false;
      if (tail) { const lock = I.getUint8(s * 24 + 20) / 255, wisp = I.getUint8(s * 24 + 21) / 255, own = I.getUint8(s * 24 + 22) / 255; let l = 0; S.set(P); for (let i = 0; i < NP; i++) { const k = i * 3; if (i) l += Math.hypot(S[k] - S[k - 3], S[k + 1] - S[k - 2], S[k + 2] - S[k - 1]); wave(P, k, l, lock, wisp, own); hang(P, k, l); pull(P, k); const n = now(P[k], P[k + 1], P[k + 2]), d = Math.max(0, .02 - n[0]); if (i > 1) for (let c = 0; c < 3; c++) P[k + c] += n[c + 1] * d; } even(P, 1); turned = true; }
      else if (sort === 3) {           // the strand wound round the knot: snug, uneven, some of it lost among the others
        const thin = s * .6180339 % 1, ax = [0, -.90, .44]; for (let i = 0; i < NP; i++) { const k = i * 3, d = [P[k] - tie[0], P[k + 1] - tie[1], P[k + 2] - tie[2]], h = d[0] * ax[0] + d[1] * ax[1] + d[2] * ax[2], u = Math.atan2(d[0], d[1] * .44 + d[2] * .90); for (let c = 0; c < 3; c++) P[k + c] = tie[c] + ax[c] * (h * 1.9 + .020 * Math.sin(u * 2 + thin * 9)) + (d[c] - ax[c] * h) * (.80 + .09 * thin); pull(P, k); } turned = true; }
      if (I.getUint16(s * 24, true) === 0 && I.getUint8(s * 24 + 23) !== 3) {
        // loose hairs: the short ones become soft down along the hairline, none curl down over the forehead, the ones at the ears and the neck hang in long calm waves
        const kind = sort, side = Math.abs(Math.atan2(P[0], -(P[2] + .42))) * 57.3, line = side < 28 ? 2 : side < 42 ? 2 - (side - 28) * .0114 : 1.84 - (side - 42) * .0115; let long = 0; for (let k = 3; k < NP * 3; k++) long += k % 3 ? 0 : Math.hypot(P[k] - P[k - 3], P[k + 1] - P[k - 2], P[k + 2] - P[k - 1]);
        const calm = kind === 2; if (calm && side > 70 && long > .16 && (s * .6180339 % 1) > .55) { for (let i = 0; i < NP; i++) { P[i * 3] *= .7; P[i * 3 + 1] = 1.6; P[i * 3 + 2] = -.4; } }
        if (calm) { if (long > .2 && side < 62 && P[1] < line + .14) for (let i = 0; i < NP; i++) { P[i * 3] *= .7; P[i * 3 + 1] = 1.6; P[i * 3 + 2] = -.4; } else even(P, long < .2 ? 30 : 12); if (long <= .2 && side < 95) for (let i = 1; i < NP; i++) for (let c = 0; c < 3; c++) P[i * 3 + c] = 2 * P[c] - P[i * 3 + c]; }
        // the combed hairs stand thickest right at the hairline: those just behind it start further forward, and all leave the skin lying flat
        const high = P[1] - line, down = kind === 0 && high > 0 && high < .5 ? high - .5 * Math.pow(high / .5, 1.7) : 0, m = now(P[0], P[1], P[2]), q = [m[1] * m[2], m[2] * m[2] - 1, m[3] * m[2]], fall = down / Math.max(.35, -q[1]);
        for (let i = 0; i < NP; i++) { const k = i * 3, u = i / (NP - 1), a = was(P[k], P[k + 1], P[k + 2])[0] * (kind === 0 ? .15 + .85 * ss(0, .30, u) : 1), g = fall * (1 - ss(0, .5, u)); P[k] += q[0] * g; P[k + 1] += q[1] * g; P[k + 2] += q[2] * g; const x = P[k], y = P[k + 1], z = P[k + 2], n = now(x, y, z), d = Math.max(-.14, Math.min(.14, a - n[0])) * (1 - ss(.35, .9, a)) * ss(.12, .45, Math.hypot(x - tie[0], y - tie[1], z - tie[2])); for (let c = 0; c < 3; c++) S[k + c] = n[c + 1] * d; }
        even(S, 3); for (let k = 0; k < NP * 3; k++) P[k] += S[k];
        if (kind === 0) I.setFloat32(s * 24 + 16, long / (1 + 2.2 * ss(78, 100, side)), true);       // behind the ears and at the neck the hair begins thin and see-through
        if (kind === 0 && long > .5) turned = messy(s, long, side);
        for (let i = 0; i < NP; i++) { const k = i * 3; pull(P, k); const n = now(P[k], P[k + 1], P[k + 2]), d = Math.max(0, .018 - n[0]) * ss(.05, .3, i / NP); for (let c = 0; c < 3; c++) P[k + c] += n[c + 1] * d; }
        turned = true;
      }
      if (turned) for (let i = 0; i < NP; i++) { const a = Math.max(0, i - 1) * 3, b = Math.min(NP - 1, i + 1) * 3, t = [0, 1, 2].map((c) => P[b + c] - P[a + c]), l = Math.abs(t[0]) + Math.abs(t[1]) + Math.abs(t[2]) || 1; let u = t[0] / l, v = t[1] / l; if (t[2] < 0) [u, v] = [(1 - Math.abs(v)) * (u >= 0 ? 1 : -1), (1 - Math.abs(u)) * (v >= 0 ? 1 : -1)]; T[(s * NP + i) * 2] = Math.round(u * 127); T[(s * NP + i) * 2 + 1] = Math.round(v * 127); }
      if (I.getUint16(s * 24, true) === 0) { const k = I.getUint8(s * 24 + 23); if (k === 1 || k === 2) for (let i = 0; i < NP; i++) A[at + i * 4 + 3] = 54000 + 9000 * i / NP; }        // these lie on top of the others, in the open
      for (let i = 0; i < NP; i++) for (let c = 0; c < 3; c++) A[at + i * 4 + c] = Math.max(0, Math.min(65535, Math.round((P[i * 3 + c] - lo[c] + .1) / (J.hi[c] - lo[c] + .2) * 65535)));
    }
    let o = 0; const cell = g.n.map((n, i) => (g.hi[i] - g.lo[i]) / (n - 1)); for (let i = 0; i < g.n[0]; i++) for (let j = 0; j < g.n[1]; j++) for (let l = 0; l < g.n[2]; l++) D[o++] = Math.round(now(g.lo[0] + i * cell[0], g.lo[1] + j * cell[1], g.lo[2] + l * cell[2])[0] / g.k); return raw;
  };
}

const own = (LIGHT) => ({
  // at every point of a hair: how much sun comes through the windows here, the shadow of the second light, the glow of the nearest window, and the light of the room
  vertex: LIGHT.replaceAll('uMid', 'uMids') + `uniform float uSize,uSun,uDeep;uniform int uFrom;out vec2 vB;out vec4 vQ;out vec3 vI;
void ownAt(vec3 W){vec3 w=W*uSize,c=uHr*uMid+uHo,V=normalize(uC-W),N=normalize(normalize(W-c)*.8+V*.3);vB.x=beam(w)*uSun;int s=1-uFrom;vec3 p=spot(s,0,w+N*.05);p.z-=.004;vB.y=texture(uDark,p);
  vec3 q=pane(w)-w;float d2=dot(q,q),l=sqrt(d2);vQ=vec4(q/l,67.*max(-q.z,0.)/l/(3.14*d2+67.)*uNight);vI=fill(N,w.y);}
`,
  fragment: LIGHT.replaceAll('uMid', 'uMids') + `uniform float uDeep,uA;uniform int uFrom;in vec2 vB;in vec4 vQ;in vec3 vI;
vec3 own(vec3 W,vec3 T,vec3 N,vec3 V,vec3 C,float rough,float sh,float ao){if(r1(gl_FragCoord.xy+7.)>uA)discard;vec3 lamp=vec3(uTo[1][2]),c=vec3(0);ao=.22+.78*ao;bool knot=C.g>.06;if(knot){C=vec3(.030,.0157,.0088);sh=max(sh,.40);ao=max(ao,.62);}
  vec3 from=W-(uHr*uMid+uHo);float off=length(from),skull=FALL(1.22,1.50,off);vec3 out_=from/off;float mine=dot(C,vec3(.3,.59,.11))*56.,nv=abs(dot(N,V));                                                 // which way is out, on the skull or in the tail; mine: 1, this lock lighter or darker than most
  // light does not stop at the first hair it meets: it is handed on from hair to hair, so the edge of the sun is wide and the hairs behind it are gold, not grey
  if(vB.x>.004){float a=uFrom==0?pow(sh,mix(1.05,.66,skull)):vB.y*ao,deep=.30+.70*ao;c+=vB.x*a*deep*(vec3(20.,8.6,2.6)*strand(T,V,uL,C,rough*1.2,a)*.62+vec3(30.,11.2,2.1)*many(T,V,uL,C*mix(.55,1.35,clamp(mine*.5,0.,1.)),a));}           // the sun, also straight through the thin ends
  float b=sqrt(uFrom==1?sh:mix(.10,1.,vB.y)*ao);c+=uLampK*(many(T,V,lamp,C,b)*.62+strand(T,V,lamp,C,rough*1.5,b)*.045)*b*(.35+.65*ao);                                                                       // the lamps
  vec3 q=vQ.xyz;float g=ao*ao*clamp(dot(N,q)*.62+.38,0.,1.),back=max(dot(-V,q),0.);c+=vec3(2.1,1.15,.55)*vQ.w*many(T,V,q,C,g)*g;                                                             // the glow of the window
  float edge=smoothstep(.50,1.,1.-nv)*back*FALL(1.02,1.30,off);c+=vec3(3.0,1.28,.42)*vQ.w*edge*edge*ao+vec3(.024,.0088,.0040)*vQ.w*back*back;               // against it the outline glows, and some light comes right through
  float deep=mix(.30,1.,ao);vec3 up=normalize(vec3(0.,1.,0.)+V*.6),sd=normalize(cross(vec3(0.,1.,0.),V)*.75+vec3(0.,.62,0.)+V*.25);float tb=dot(T,up),lie=pow(max(1.-tb*tb,0.),4.),ta=dot(T,sd),turn=mix(.80,1.16,1.-ta*ta);
  // the wide lamps lie on her crown as a broad dull sheen, strongest where the hair turns over, gone below the middle of her head; in the tail only the backs of the curls catch a little
  float top=smoothstep(-.22,.88,out_.y);c+=uLampK*mix(.55,1.,b)*(vec3(.215,.180,.126)*pow(top,1.8)*skull*mix(.72,1.12,1.-nv)*mix(.72,1.,lie)*mix(.70,1.,min(mine,1.6)*.8)*mix(.24,1.,FALL(-.15,.60,dot(out_,uHr*vec3(0,0,-1))))+vec3(.0200,.0150,.0105)*lie*lie*ao*(1.-skull));
  c+=vI*(C*vec3(1.16,.92,.68)*mix(1.6,2.1,uDeep)*deep*turn+vec3(.0036,.0028,.0019)*lie*ao*ao);                                                                                        // walls, floor and ceiling, and their dull shine where the hair turns over
  return show(c);}
`,
});
const CAM = 'uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;uniform float uUnit;vec4 proj(vec3 w){vec3 v=uR*(w-uC)*uUnit;const float n=.1,f=700.;float q=max(v.z-1.5,.12);return vec4(v.x*uP.x,v.y*uP.y,((f+n)/(f-n)-2.*f*n/(f-n)/q)*v.z,v.z);}\n';

export async function makeTail({ gl, prog, LIGHT, get, fit, solid, TALL, still }) {
  let data; const load = fitted(get, fit, solid), hair = await loadHair({ gl, prog, CAM, own: own(LIGHT), get: async (f, as) => { const r = await load(f, as); if (as !== 'json') data = r; return r; } }), { H, B, S, J, RANGE } = hair, unit = fit.size * TALL; S.auto = !still; S.dye = [.030, .0157, .0099]; S.fade = [.03, .17]; S.halo = .085; S.fine = .32; S.blur = .024;
  // from the hair's own space (it looks towards -z) to her model, on to the pose of a bone, and into the room
  const put = (T, M, b, at) => {
    const o = b * 12, c = Math.cos(at.h), s = Math.sin(at.h), P = [0, 1, 2].map((i) => [M[o + i * 4], M[o + i * 4 + 1], M[o + i * 4 + 2], M[o + i * 4 + 3]]), t = fit.at, z = fit.size, p = P.map((r) => r[0] * t[0] + r[1] * t[1] + r[2] * t[2] + r[3]);
    const k = fit.turn, R = P.map((r) => [0, 1, 2].map((j) => r[0] * k[j] + r[1] * k[3 + j] + r[2] * k[6 + j])), W = [R[0].map((v, j) => c * v - s * R[2][j]), R[1], R[0].map((v, j) => s * v + c * R[2][j])];
    for (let j = 0; j < 3; j++) { const l = Math.hypot(W[0][j], W[1][j], W[2][j]); for (let i = 0; i < 3; i++) T.r[i * 3 + j] = W[i][j] / l; } T.o = [(at.x + c * p[0] - s * p[2]) / z, (at.floor + p[1] - at.ground) / z, (at.z + s * p[0] + c * p[2]) / z];
  };
  let ms = null; const targets = (w, h) => { if (ms && ms.w === w && ms.h === h) return; if (ms) { gl.deleteRenderbuffer(ms.c); gl.deleteRenderbuffer(ms.z); gl.deleteFramebuffer(ms.f); } const f = gl.createFramebuffer(), rb = (fmt, at) => { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, fmt, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, r); return r; }; gl.bindFramebuffer(gl.FRAMEBUFFER, f); ms = { w, h, f, c: rb(gl.RGBA8, gl.COLOR_ATTACHMENT0), z: rb(gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT) }; };
  const lay = prog('void main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0,1);}', 'uniform sampler2D uC,uZ;out vec4 o;void main(){ivec2 p=ivec2(gl_FragCoord.xy);o=texelFetch(uC,p,0);gl_FragDepth=texelFetch(uZ,p,0).r;}', 'under the hair');
  const plain = gl.createSampler(); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.samplerParameteri(plain, k, gl.NEAREST);       // a new picture has no smaller copies yet, and without this it would read as black for one moment
  const middle = () => { const m = J.middle; return [0, 1, 2].map((c) => (H.r[c * 3] * m[0] + H.r[c * 3 + 1] * (m[1] - .5) + H.r[c * 3 + 2] * m[2] + H.o[c]) * unit); };
  return {
    hair, unit, middle, data: () => data,
    // M: her pose, at: where she stands (metres). The hair swings on from the last picture, or starts hanging still
    hang(M, at, dt, fresh) { put(H, M, fit.head, at); put(B, M, fit.chest, at); if (fresh || (still && dt === 0)) hair.settle(); else if (dt > 0) hair.move(dt); },
    // into the shadow pictures that skin and clothes look at: V holds across, up and towards the light, row by row
    cast(mid, V, rad, much) { const k = unit / rad, row = (i, s) => [V[i] * s, V[i + 1] * s, V[i + 2] * s]; gl.disable(gl.CULL_FACE); hair.cast({ x: row(0, k), y: row(3, k), l: row(6, -k * .5), o: mid.map((v) => v / unit) }, much); },
    // the hair's own shadow picture for the light that matters most; body(mid, rad, V) draws her and her clothes into it, a centimetre further from the light, or the hair that lies on her skull would be in her own shadow
    shade(L, C, px, body) { hair.shadow(L.map((v) => -v), (l) => body(l.o.map((v, i) => v * unit - l.l[i] * .012 * TALL), RANGE * unit, [...l.x, ...l.y, ...l.l.map((v) => -2 * v)]), C.map((v) => v / unit), px); },
    // over the finished figure, with four samples a dot, so that single hairs keep soft edges. Where the page itself draws with one (a slow phone), picture and depth go under it and
    // back again, only the part of the picture where the hair is
    draw({ rt, R, C, P, px, from, lights, A }) {
      const { w, h } = rt, m = middle(), d = m.map((v, i) => v - C[i]), v = [0, 1, 2].map((i) => R[i] * d[0] + R[3 + i] * d[1] + R[6 + i] * d[2]), r = 3.1 * unit; if (v[2] < -r) return false; const z = Math.max(v[2], .4), n = Math.max(v[2] - r, .3), box = (c, p, size) => { const a = [c - r, c + r].flatMap((q) => [q / z, q / n, q / (z + r)]).map((q) => (q * p * .5 + .5) * size); return v[2] < r * 1.2 ? [0, size] : [Math.max(0, Math.floor(Math.min(...a)) - 2), Math.min(size, Math.ceil(Math.max(...a)) + 2)]; }, [x0, x1] = box(v[0], P[0], w), [y0, y1] = box(v[1], P[1], h); if (x1 <= x0 || y1 <= y0) return false;
      if (!rt.ms) { targets(w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, ms.f); gl.viewport(0, 0, w, h); gl.enable(gl.SCISSOR_TEST); gl.scissor(x0, y0, x1 - x0, y1 - y0); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.ALWAYS); gl.useProgram(lay.p); for (const [i, t, k] of [[0, rt.c, 'uC'], [1, rt.z, 'uZ']]) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.bindSampler(i, plain); gl.uniform1i(lay.u[k], i); } gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindSampler(0, null); gl.bindSampler(1, null); gl.depthFunc(gl.LEQUAL); }
      else { gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); }
      hair.draw((p) => { gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C.map((q) => q / unit)); gl.uniform4fv(p.u.uP, P); gl.uniform1f(p.u.uUnit, unit); }, C.map((q) => q / unit), px, true, (u) => { gl.uniform1f(u.uSize, unit); gl.uniform1i(u.uFrom, from); gl.uniform1f(u.uA, A); lights({ u: { ...u, uMid: u.uMids } }); });
      if (!rt.ms) { gl.disable(gl.SCISSOR_TEST); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, ms.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, rt.f); gl.blitFramebuffer(x0, y0, x1, y1, x0, y0, x1, y1, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.blitFramebuffer(x0, y0, x1, y1, x0, y0, x1, y1, gl.DEPTH_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, rt.f); } return true;
    },
  };
}
