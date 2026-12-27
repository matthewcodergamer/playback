// Her orange top and trousers as real cloth. Every point of the cloth is pulled down, keeps its distance to its neighbours, resists folding, lags behind when she sets off
// or turns, and stays outside her body. The body's bones say where each point would be if the cloth were painted on her; from there it may stray only so far (a little at
// the collar and shoulders, a hand's breadth at the hem), so it can never fly off or tangle, whatever she does.
// Lengths are metres in the space of the cell; the page asks once a frame.
const SUB = 1 / 90, CORNER = 28;

export function makeCloth(file, info) {
  const N = info.spots, nc = info.corners, dv = new DataView(file), rest = new Float32Array(N * 3), way = new Float32Array(N * 3), J = new Uint8Array(N * 4), W = new Float32Array(N * 4), gap = new Float32Array(N), far = new Float32Array(N), id = new Uint16Array(nc), kind = new Uint8Array(nc);
  for (let c = 0; c < nc; c++) {
    const o = c * CORNER, i = id[c] = dv.getUint16(o + 20 + 4, true); kind[c] = dv.getInt8(o + 15); gap[i] = dv.getUint8(o + 26) / 4000; far[i] = dv.getUint8(o + 27) / 2500;
    for (let k = 0; k < 3; k++) { rest[i * 3 + k] = dv.getFloat32(o + k * 4, true); way[i * 3 + k] = dv.getInt8(o + 12 + k) / 127; } for (let k = 0; k < 4; k++) { J[i * 4 + k] = dv.getUint8(o + 16 + k); W[i * 4 + k] = dv.getUint8(o + 20 + k) / 255; }
  }
  const tri = new Uint16Array(file, nc * CORNER, info.index), T = new Uint16Array(tri.length); for (let k = 0; k < tri.length; k++) T[k] = id[tri[k]];
  // threads along every edge, and struts across every pair of triangles, which keep the cloth from folding like paper
  const seen = new Map(), ea = [], eb = [], el = [], sa = [], sb = [], sl = [], len = (a, b) => Math.hypot(rest[a * 3] - rest[b * 3], rest[a * 3 + 1] - rest[b * 3 + 1], rest[a * 3 + 2] - rest[b * 3 + 2]);
  for (let t = 0; t < T.length; t += 3) for (let k = 0; k < 3; k++) { const a = T[t + k], b = T[t + (k + 1) % 3], c = T[t + (k + 2) % 3], key = a < b ? a * 65536 + b : b * 65536 + a, other = seen.get(key); if (other === undefined) { seen.set(key, c); ea.push(a); eb.push(b); el.push(len(a, b)); } else if (other !== c) { sa.push(other); sb.push(c); sl.push(len(other, c)); } }
  const mix = (n) => { const o = Array.from({ length: n }, (_, i) => i); let s = 1; for (let i = n - 1; i > 0; i--) { s = s * 48271 % 2147483647; const j = i - s % Math.min(i + 1, 900);[o[i], o[j]] = [o[j], o[i]]; } return o; };   // in no order, so that no side pulls first
  const pack = (a, b, l) => { const o = mix(a.length), A = new Uint16Array(o.length), B = new Uint16Array(o.length), L = new Float32Array(o.length); o.forEach((k, i) => { A[i] = a[k] * 1; B[i] = b[k] * 1; L[i] = l[k]; }); return [A, B, L]; };
  const [EA, EB, EL] = pack(ea, eb, el), [SA, SB, SL] = pack(sa, sb, sl), deg = new Float32Array(N); for (let i = 0; i < EA.length; i++) { deg[EA[i]]++; deg[EB[i]]++; }
  const x = new Float32Array(N * 3), was = new Float32Array(N * 3), base = new Float32Array(N * 3), prior = new Float32Array(N * 3), out = new Float32Array(N * 3), n = new Float32Array(N * 3), slack = new Float32Array(N);
  const D = new Float32Array(nc * 7); let ready = false, left = 0, cost = 0, fine = true;                                                                                  // for each corner: place, direction, how crumpled

  // where the bones carry the cloth, and which way is out there
  const follow = (M, at) => {
    prior.set(base); const c = Math.cos(at.h), s = Math.sin(at.h);
    for (let i = 0; i < N; i++) {
      const p = i * 3, X = rest[p], Y = rest[p + 1], Z = rest[p + 2], U = way[p], V = way[p + 1], Q = way[p + 2]; let a = 0, b = 0, d = 0, e = 0, f = 0, g = 0;
      for (let k = i * 4, z = k + 4; k < z; k++) { const w = W[k]; if (!w) continue; const m = J[k] * 12; a += w * (M[m] * X + M[m + 1] * Y + M[m + 2] * Z + M[m + 3]); b += w * (M[m + 4] * X + M[m + 5] * Y + M[m + 6] * Z + M[m + 7]); d += w * (M[m + 8] * X + M[m + 9] * Y + M[m + 10] * Z + M[m + 11]); e += w * (M[m] * U + M[m + 1] * V + M[m + 2] * Q); f += w * (M[m + 4] * U + M[m + 5] * V + M[m + 6] * Q); g += w * (M[m + 8] * U + M[m + 9] * V + M[m + 10] * Q); }
      base[p] = at.x + c * a - s * d; base[p + 1] = b - at.ground; base[p + 2] = at.z + s * a + c * d; const l = 1 / (Math.sqrt(e * e + f * f + g * g) || 1); out[p] = (c * e - s * g) * l; out[p + 1] = f * l; out[p + 2] = (s * e + c * g) * l;
    }
  };
  const threads = (A, B, L, squeeze, stretch) => { for (let i = 0; i < A.length; i++) { const a = A[i] * 3, b = B[i] * 3, X = x[b] - x[a], Y = x[b + 1] - x[a + 1], Z = x[b + 2] - x[a + 2], l = Math.sqrt(X * X + Y * Y + Z * Z) || 1e-6, o = l - L[i], k = (o > 0 ? stretch : squeeze) * .5 * o / l; x[a] += X * k; x[a + 1] += Y * k; x[a + 2] += Z * k; x[b] -= X * k; x[b + 1] -= Y * k; x[b + 2] -= Z * k; } };
  const body = (t) => { // t: how far this small step is on the way from the last pose to the new one
    for (let i = 0; i < N; i++) {
      const p = i * 3, X = prior[p] + (base[p] - prior[p]) * t, Y = prior[p + 1] + (base[p + 1] - prior[p + 1]) * t, Z = prior[p + 2] + (base[p + 2] - prior[p + 2]) * t; let a = x[p] - X, b = x[p + 1] - Y, c = x[p + 2] - Z; const U = out[p], V = out[p + 1], Q = out[p + 2], d = a * U + b * V + c * Q + gap[i];
      if (d < 0) { a -= U * d; b -= V * d; c -= Q * d; const g = .30; /* skin holds the cloth a little */ was[p] += (x[p] - was[p]) * g; was[p + 1] += (x[p + 1] - was[p + 1]) * g; was[p + 2] += (x[p + 2] - was[p + 2]) * g; }
      const l = Math.sqrt(a * a + b * b + c * c), m = far[i]; if (l > m) { const k = m / l; a *= k; b *= k; c *= k; } x[p] = X + a; x[p + 1] = Y + b; x[p + 2] = Z + c;
    }
  };
  const small = (t) => {
    const g = 9.8 * SUB * SUB, keep = .981; for (let p = 0; p < x.length; p += 3) { const a = (x[p] - was[p]) * keep, b = (x[p + 1] - was[p + 1]) * keep, c = (x[p + 2] - was[p + 2]) * keep; was[p] = x[p]; was[p + 1] = x[p + 1]; was[p + 2] = x[p + 2]; x[p] += a; x[p + 1] += b - g; x[p + 2] += c; }
    threads(SA, SB, SL, .30, .08); threads(EA, EB, EL, .55, .95); body(t); threads(EA, EB, EL, .5, .95); if (fine) threads(EA, EB, EL, .4, .95); body(t);
  };
  const look = () => { // directions, and how much every place is pushed together
    n.fill(0); for (let t = 0; t < T.length; t += 3) { const a = T[t] * 3, b = T[t + 1] * 3, c = T[t + 2] * 3, X = x[b] - x[a], Y = x[b + 1] - x[a + 1], Z = x[b + 2] - x[a + 2], U = x[c] - x[a], V = x[c + 1] - x[a + 1], Q = x[c + 2] - x[a + 2], e = Y * Q - Z * V, f = Z * U - X * Q, g = X * V - Y * U; n[a] += e; n[a + 1] += f; n[a + 2] += g; n[b] += e; n[b + 1] += f; n[b + 2] += g; n[c] += e; n[c + 1] += f; n[c + 2] += g; }
    slack.fill(0); for (let i = 0; i < EA.length; i++) { const a = EA[i] * 3, b = EB[i] * 3, X = x[b] - x[a], Y = x[b + 1] - x[a + 1], Z = x[b + 2] - x[a + 2], k = Math.max(0, 1 - Math.sqrt(X * X + Y * Y + Z * Z) / EL[i]); slack[EA[i]] += k; slack[EB[i]] += k; }
    for (let c = 0; c < nc; c++) { const i = id[c], p = i * 3, o = c * 7, l = 1 / (Math.sqrt(n[p] * n[p] + n[p + 1] * n[p + 1] + n[p + 2] * n[p + 2]) || 1); D[o] = x[p]; D[o + 1] = x[p + 1]; D[o + 2] = x[p + 2]; D[o + 3] = n[p] * l; D[o + 4] = n[p + 1] * l; D[o + 5] = n[p + 2] * l; D[o + 6] = slack[i] / deg[i]; }
  };
  return {
    data: D, tri, corners: nc, get cost() { return cost; }, x, base, far, gap,
    // M: the bones; at: where she stands (x, z, ground in metres, h which way she faces); dt: time gone by. A jump, or `fresh`, hangs the cloth anew
    hang(M, at, dt, fresh) {
      const t0 = performance.now(); follow(M, at); let jump = fresh || !ready; if (!jump) { let d = 0; for (let i = 0; i < N * 3; i += 303) d = Math.max(d, Math.abs(base[i] - prior[i])); jump = d > .35; }
      if (jump) { x.set(base); was.set(base); prior.set(base); ready = true; left = 0; for (let k = 0; k < 70; k++) small(1); for (let k = 0; k < x.length; k++) was[k] = x[k] - (x[k] - was[k]) * .2; }
      else { left = Math.min(left + dt, SUB * 5); const steps = Math.floor(left / SUB + 1e-6); left -= steps * SUB; for (let k = 1; k <= steps; k++) small(k / steps); if (!steps) body(1); }
      look(); if (!jump) { cost += ((performance.now() - t0) - cost) * .05; fine = cost < (fine ? 6 : 4); } return D;      // on a slow phone it makes do with less
    },
  };
}
