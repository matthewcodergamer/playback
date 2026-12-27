// Earlier versions of the page, filmed as they were: the way the camera goes, second by second
(() => { const mix = (a, b, t) => a + (b - a) * t, soft = (t) => t * t * (3 - 2 * t), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), k = (t, a, b) => soft(clamp((t - a) / (b - a), 0, 1)), D = Math.PI / 180;
  // round her head at H: az degrees from straight behind, r away, looking at a point a little beside her
  const round = (az, r, y, side = 1.6, look = 1.0) => { const H = [-1.32, 1.0, 4.81], c = [H[0] + Math.sin(az * D) * r, y, H[2] + Math.cos(az * D) * r], at = [H[0] + side * Math.cos(az * D), look, H[2] - side * Math.sin(az * D)], d = at.map((v, i) => v - c[i]), l = Math.hypot(...d); return { c, yaw: Math.atan2(d[0], -d[2]) / D, pitch: Math.asin(d[1] / l) / D }; };
  return {
    flat: { old: '9534f27', len: 12, path: (t) => ({ ...round(mix(22, -58, k(t, 6.4, 8.8)), mix(9.2, 8.6, k(t, 0, 6)), 1.4, mix(1.7, .6, k(t, 6.4, 8.8))), lens: 1 }) },
    bald_back: { old: 'e79ae3a', len: 5, path: (t) => ({ ...round(20, mix(9.6, 7.4, k(t, 0, 5)), 1.3, 1.2), lens: 1.05 }) },
    bald_front: { old: 'e79ae3a', len: 5, path: (t) => ({ ...round(mix(-163, -150, k(t, 0, 5)), 3.55, 1.45, .1, 1.25), lens: .92 }) },
    bald_side: { old: 'e79ae3a', len: 4, path: (t) => ({ ...round(mix(-88, -98, k(t, 0, 4)), 7.0, 1.2, .4, .8), lens: 1.1 }) },
  }; })()
