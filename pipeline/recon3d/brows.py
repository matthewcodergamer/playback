# Her eyes, matched to close-up pictures: the colour and size of the iris, and eyebrows and eyelashes hair by hair (the model comes without any). Her lids stay as they came.
# Everything is placed from the model's own lid line, in eye widths, so that it keeps the pictures' proportions on her face.
# Every hair is a ribbon of a few points that the page turns to the camera (her_hair.bin): place, direction and side, half width in thousandths of a millimetre, how
# solid, how far along the hair, kind.
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

S = 16000                                    # picture dots a metre in the straight-on view that the lid line and the skin are read from
BOX = (.004, .068, .584, .642)
BROW, LASH, WET, LINER, FAIR = range(5)
HAIRS = 700                                  # in each brow
IRIS = .84                                   # the iris against the model's own, to the pictures' proportion of iris to eye
# The brow's outline: how far out from the inner corner of the eye, the height of the middle of the brow above that corner, and half its thickness, all in eye widths.
# The close-ups show a glare, with the brows pulled down on the eyes. Hers is a resting face, so they sit on the model's own brow bone (.78 to .87 up, where the forehead
# bulges most), parallel to the eye as in the picture of her standing in the yard, with a thickness between that picture and the two close-ups at the counter: blunt at the nose, a slow rise, a thin tail.
MAP = [(-.41, .655, .066), (-.31, .667, .104), (-.16, .690, .120), (.07, .730, .119), (.30, .780, .111), (.52, .825, .101), (.74, .858, .088), (.95, .866, .071), (1.13, .843, .051), (1.30, .788, .029), (1.43, .728, .008)]      # inner ends .37 of the distance between the eyes apart, as in every straight view of her


def front(m):                                # a mesh seen straight from the front: depth and texture place for every dot
    x0, x1, y0, y1 = BOX; W, H = round((x1 - x0) * S), round((y1 - y0) * S); Z = np.full((H, W), -9.0); UV = np.zeros((H, W, 2)); P = m['pos']; px, py = (P[:, 0] - x0) * S, (y1 - P[:, 1]) * S
    for t in m['tri']:
        X, Y = px[t], py[t]; a, b, c, d = int(max(np.floor(X.min()), 0)), int(min(np.ceil(X.max()), W - 1)), int(max(np.floor(Y.min()), 0)), int(min(np.ceil(Y.max()), H - 1)); D = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
        if a > b or c > d or P[t, 2].max() < .03 or abs(D) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(a, b + 1), np.arange(c, d + 1)); u = ((gx - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (gy - Y[0])) / D; v = ((X[1] - X[0]) * (gy - Y[0]) - (gx - X[0]) * (Y[1] - Y[0])) / D
        z = P[t[0], 2] + u * (P[t[1], 2] - P[t[0], 2]) + v * (P[t[2], 2] - P[t[0], 2]); ok = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (z > Z[c:d + 1, a:b + 1]); q = m['uv'][t]
        Z[c:d + 1, a:b + 1][ok] = z[ok]; UV[c:d + 1, a:b + 1][ok] = (q[0] + u[..., None] * (q[1] - q[0]) + v[..., None] * (q[2] - q[0]))[ok]
    return Z, UV


def lid_line(head, eyes):                    # where the eye is open, seen from the front: the two lids, corner to corner
    x0, x1, y0, y1 = BOX; Z, UV = front(head); Ze, _ = front(eyes); opening = Ze > Z
    cols = np.flatnonzero(opening.any(0)); ex = x0 + cols / S; top = y1 - np.array([np.flatnonzero(opening[:, c])[0] for c in cols]) / S; low = y1 - np.array([np.flatnonzero(opening[:, c])[-1] for c in cols]) / S
    return Z, UV, Ze, ex, gaussian_filter(top, 8, mode='nearest'), gaussian_filter(low, 8, mode='nearest')


def ball(eyes):                              # centre of the right-hand eyeball
    L = eyes['pos'][eyes['pos'][:, 0] > 0]; return np.linalg.lstsq(np.c_[2 * L, np.ones(len(L))], (L ** 2).sum(1), rcond=None)[0][:3]


def welded_normals(pos, nor):                # the model's normals disagree where pieces of its texture meet, and some pieces are inside out (the page turns those
    _, inv = np.unique(np.round(pos, 5), axis=0, return_inverse=True); inv = inv.ravel(); out = nor.copy(); order = np.argsort(inv, kind='stable'); cuts = np.flatnonzero(np.diff(inv[order])) + 1
    for g in np.split(order, cuts):
        if len(g) > 1: d = nor[g] @ nor[g].T; out[g] = (np.sign(d) * (np.abs(d) > .35)) @ nor[g]   # round when it sees them): one normal a place, each piece keeping its way
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def iris(img):                               # a smaller, dark brown iris with a black pupil, a darker ring and fine crossing threads, some of them amber; the white of the eye greyer, with thin veins
    img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS); T = np.asarray(img).astype(float); h, w = T.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; dx, dy = xx - (w - 1) / 2, yy - (h - 1) / 2; r = np.hypot(dx, dy); R = .202 * w; far = .37 * w
    src = np.where(r < R * IRIS, r / IRIS, np.where(r < far, R + (r - R * IRIS) * (far - R) / (far - R * IRIS), r)); k = src / np.maximum(r, 1e-6)
    i, j = np.clip((h - 1) / 2 + dy * k, 0, h - 1.001), np.clip((w - 1) / 2 + dx * k, 0, w - 1.001); a, b = i.astype(int), j.astype(int); fi, fj = (i - a)[..., None], (j - b)[..., None]
    T = (T[a, b] * (1 - fi) * (1 - fj) + T[a + 1, b] * fi * (1 - fj) + T[a, b + 1] * (1 - fi) * fj + T[a + 1, b + 1] * fi * fj)
    q = r / (R * IRIS); inside = np.clip((1.05 - q) / .10, 0, 1)[..., None]; lum = T @ [.3, .59, .11]; mean = lum[(q > .45) & (q < .85)].mean(); own = np.clip(lum / mean, 0, 1.9)
    # threads run outwards from the pupil, wander, split and cross: ridges of noise that is stretched along the radius
    g = np.random.default_rng(31); turn = np.arctan2(dy, dx) / (2 * np.pi); thread = 0
    for n, m, power, bend in ((46, 3, 1.0, .05), (78, 5, .8, -.06), (120, 8, .5, .04)):
        grid = g.uniform(-1, 1, (m + 2, n)); u, v = (turn + bend * (q - .6)) % 1 * n, np.clip(q, 0, 1) * m; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - u0, v - v0; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        z = (grid[v0, u0 % n] * (1 - fu) + grid[v0, (u0 + 1) % n] * fu) * (1 - fv) + (grid[v0 + 1, u0 % n] * (1 - fu) + grid[v0 + 1, (u0 + 1) % n] * fu) * fv; thread = thread + power * np.clip(1 - np.abs(z) / .22, 0, 1) ** 1.6
    body = (.50 + .50 * own ** 1.5) * (.80 + .16 * thread); brown = body[..., None] * np.array([49., 28., 20.])
    amber = np.clip(own - 1.02, 0, .8) * 1.5 + .42 * thread * np.exp(-.5 * ((q - .58) / .17) ** 2); brown += amber[..., None] * np.array([46., 27., 12.])               # lighter threads in a ring round the pupil
    brown *= 1 - .74 * np.clip((q - .74) / .26, 0, 1)[..., None] ** 1.2; brown *= np.clip((q - .33) / .07, 0, 1)[..., None] * .97 + .03                          # the dark rim; the pupil, wide as in low light
    grey = T.mean(-1, keepdims=True); white = (grey + (T - grey) * 1.12) * np.array([.94, .935, .965])
    return Image.fromarray(np.clip(brown * inside + white * (1 - inside), 0, 255).astype(np.uint8))


def grow(face, head, eyes, out):
    rng = np.random.default_rng(11); x0, x1, y0, y1 = BOX; Z, UV, Ze, ex, top, low = lid_line(head, eyes); H, W = Z.shape
    skin = np.where(Z > 0, Z, 0); w = (Z > 0).astype(float); smooth = gaussian_filter(skin, 7) / np.maximum(gaussian_filter(w, 7), 1e-6)
    def at(Q, x, y): i, j = np.clip((y1 - np.asarray(y)) * S, 0, H - 1).astype(int), np.clip((np.asarray(x) - x0) * S, 0, W - 1).astype(int); return Q[i, j]
    def surface(x, y): z, s = at(Z, x, y), at(smooth, x, y); return max(z, s) if z > .05 else s
    centre = ball(eyes); inner, outer = ex[0], ex[-1]; wide, iy = outer - inner, (top[0] + low[0]) / 2
    corner = np.array([outer + .0030, (top[-1] + low[-1]) / 2 + .0013]); hairs = []

    # ---- brows: hairs stand up and outwards at the nose, then lie along the brow, the upper ones coming down to meet the lower; they grow in small groups
    line = np.array([[inner + u * wide, iy + v * wide, h * wide] for u, v, h in MAP]); s0 = (line[:, 0] - line[0, 0]) / (line[-1, 0] - line[0, 0]); mid = lambda s: np.array([np.interp(s, s0, line[:, k]) for k in range(3)])
    n = 0
    while n < HAIRS:
        s, v = rng.random() ** .90, rng.normal(0, .46); stray = rng.random() < .045; v = v * 1.9 if stray else v          # densest along its middle, thinning to both edges, with a few hairs outside the line
        if abs(v) > (1.45 if stray else 1.02) or rng.random() < .26 * (.5 + .5 * np.sin(s * 31 + 2 * np.sin(s * 13))) or (s < .09 and abs(v) > np.sqrt(1 - (1 - s / .09) ** 2) * .8 + .2): continue   # a rounded start
        cx, cy, half = mid(s); run = np.degrees(np.arctan2(*(mid(min(1, s + .03)) - mid(max(0, s - .03)))[1::-1]))
        lean = np.interp(s, [0, .10, .28, .60, 1], [58, 40, 24, 13, 2]) - v * np.interp(s, [0, .2, .6, 1], [4, 14, 18, 8]) + rng.normal(0, 7)
        size = np.interp(s, [0, .12, .5, .8, 1], [.0022, .0036, .0052, .0050, .0038]) * rng.uniform(.70, 1.25)
        ang, bend = np.radians(run + lean), np.radians(-lean * .5 + rng.normal(0, 4)); q = np.array([cx + rng.normal(0, .00035), cy + v * half * .95])
        q = q - np.array([np.cos(ang), np.sin(ang)]) * size * .34                            # the named place is the middle of the hair, not its root
        edge = np.interp(s, [0, .14], [1, 0]); kind = FAIR if rng.random() < .10 + .12 * edge else BROW; pts = []   # finer and fainter where it starts
        for k in range(6): t = k / 5; pts.append([q[0], q[1], surface(*q) + .00008 + .0006 * np.sin(np.pi * min(1, t * .8 + .05)) * rng.uniform(.6, 1.3)]); q = q + np.array([np.cos(ang + bend * t), np.sin(ang + bend * t)]) * size / 5
        hairs.append((np.array(pts), rng.uniform(40, 66) * (1 - .22 * edge), rng.uniform(.50, .95) * (1 - .40 * edge) * (.7 if stray else 1), kind, None)); n += 1

    # ---- lashes, strand by strand: each leaves the lid towards the viewer and curves away from the eye, fanning out from the middle; neighbours lean together in small
    # groups, their tips meeting or crossing. The upper ones are longest near the outer corner, the lower ones long, fine and well apart
    def lid_y(x, edge, off): return np.interp(x, ex, edge) + off if x < outer else np.interp(x, [outer, corner[0]], [edge[-1] + off, corner[1]])
    def strands(count, edge, off, s_from, s_to, reach, up, widths, solid, seed):
        g = np.random.default_rng(seed); steps = 9; i = 0
        while i < count:
            group = int(g.integers(2, 5)); pull, tall = g.normal(0, .10 if up > 0 else .20), g.uniform(.86, 1.10) if up > 0 else g.uniform(.72, 1.12)
            for j in range(group):
                if i >= count: break
                s = s_from + (s_to - s_from) * ((i + g.uniform(.15, .85)) / count) ** .88; i += 1; x = inner + s * (outer - inner); q = np.array([x, lid_y(x, edge, off + g.normal(0, .00007)), 0]); q[2] = surface(q[0], q[1]) + .00005
                size = np.interp(s, *reach) / 1000 * tall * g.uniform(.72, 1.10); o = q - centre; o /= np.linalg.norm(o); meet = ((group - 1) / 2 - j) * g.uniform(.05, .30); side = (s - .42) * 1.30 + pull
                if up > 0: lift = np.interp(s, [0, .45, .75, 1], [.20, .30, .58, .50]); first = o * .9 + np.array([side * .40, -.08, .20]); last = o * .30 + np.array([side * 1.10 + meet, lift, .16])
                else: first = o * .60 + np.array([side * .10, -.55, .12]); last = o * .10 + np.array([side * 1.70 + meet * 1.6, -.60 + .35 * max(0, s - .5), .02])
                first /= np.linalg.norm(first); last /= np.linalg.norm(last); pts = [q]
                for k in range(1, steps): t = ((k - .5) / (steps - 1)) ** .8; d = first * (1 - t) + last * t; q = q + d / np.linalg.norm(d) * size / (steps - 1); pts.append(q)
                pts = np.array(pts); pts[1:, 2] = np.maximum(pts[1:, 2], [surface(*p[:2]) + .00020 for p in pts[1:]]); hairs.append((pts, g.uniform(*widths), g.uniform(*solid), LASH, None))
    strands(96, top, .00030, .06, 1.06, ([0, .2, .5, .82, 1], [1.9, 2.9, 4.2, 7.0, 6.8]), 1, (66, 96), (.88, 1), 3)
    strands(54, low, -.00078, .10, 1.03, ([0, .25, .55, .85, 1], [2.2, 3.6, 4.5, 5.2, 4.8]), -1, (42, 66), (.66, .90), 4)

    # ---- the solid dark line that the upper lashes make together, with its small upward tip, and a soft one under the eye
    def liner(x_from, x_to, edge, off, widths, solid, lift=0, half=250):
        xs = np.linspace(x_from, x_to, 26); u = np.linspace(0, 1, 26); pts = []
        for x, k in zip(xs, u): y = lid_y(x, edge, off) + lift * k; pts.append([x, y, max(surface(x, y), at(Ze, x, y)) + .00045])
        hairs.append((np.array(pts), half, solid, LINER, np.interp(u, *widths)))
    thick = ([0, .2, .6, .85, 1], [.35, .9, 1, 1, .12])
    liner(inner + .0016, corner[0] + .0008, top, .00018, thick, 1, half=320); liner(inner + .0028, corner[0] + .0012, top, .00056, ([0, .25, .8, 1], [.3, .9, 1, .1]), 1, half=330)
    liner(inner + .0085, corner[0] + .0016, top, .00096, ([0, .5, .8, 1], [.12, .7, 1, .08]), .95); liner(inner + .0150, corner[0] + .0022, top, .00135, ([0, .6, .85, 1], [.08, .5, .65, .05]), .8, .0004)
    liner(inner + .0040, outer + .0010, low, -.00082, ([0, .4, .8, 1], [.1, .5, .8, .2]), .62); liner(inner + .0060, outer + .0014, low, -.00122, ([0, .5, .8, 1], [.1, .7, 1, .2]), .26)

    # ---- the wet edge where the lids meet the eye, with a few points that catch the light
    for edge, d, half, solid in ((low, -.00016, 170, .62), (top, .00008, 90, .5)):
        k = np.linspace(4, len(ex) - 5, 26).astype(int); pts = np.c_[ex[k], edge[k] + d, np.maximum(at(Z, ex[k], edge[k] + d * 3), at(Ze, ex[k], edge[k] - d * 4)) + .00028]
        hairs.append((pts, half, solid, WET, np.interp(np.linspace(0, 1, 26), [0, .15, .3, .55, .66, .8, 1], [.3, .9, .6, 1, .55, .9, .3])))

    # ---- one buffer, both sides of the face
    rec = np.dtype([('p', '<f4', 3), ('d', 'i1', 4), ('k', 'u1', 4)]); V, I, base = [], [], 0
    for sign in (1, -1):
        for pts, half, solid, kind, profile in hairs:
            q = pts * [sign, 1, 1]; m = len(q); d = np.gradient(q, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); t = np.linspace(0, 1, m); thin = np.interp(t, [0, .25, .7, 1], [.9, 1, .66, .10]) if profile is None else profile; r = np.zeros(m * 2, rec)
            for e, si in enumerate((-1, 1)): r['p'][e::2] = q; r['d'][e::2, :3] = np.round(d * 127); r['d'][e::2, 3] = si * 127; r['k'][e::2] = np.c_[np.round(half * thin), np.full(m, round(solid * 255)), np.round(t * 255), np.full(m, kind)]
            V.append(r); f = base + np.arange(m - 1)[:, None] * 2; I.append((f + [[0, 1, 2, 2, 1, 3]]).ravel()); base += m * 2
    V, I = np.concatenate(V), np.concatenate(I); assert base < 65536; open(out + '/her_hair.bin', 'wb').write(V.tobytes() + I.astype('<u2').tobytes())

    # ---- on the skin itself: the shade that hair roots give, a darker lash line and lid, a moist pink corner
    face = face.resize((face.width * 2, face.height * 2), Image.LANCZOS)
    yy, xx = np.mgrid[0:H, 0:W]; X, Y = x0 + xx / S, y1 - yy / S; f = np.interp(X, line[:, 0], s0); cy, half = np.interp(f, s0, line[:, 1]), np.interp(f, s0, line[:, 2]); inside = np.clip((X - line[0, 0] + .0006) / .0025, 0, 1) * np.clip((line[-1, 0] + .001 - X) / .006, 0, 1)
    brow = np.exp(-np.abs((Y - cy) / (half * .86)) ** 2.4) * inside * np.interp(f, [0, .16, .7, 1], [.45, 1, .95, .5])
    run = np.clip((X - inner) / wide, 0, 1.2); margin = np.interp(X, [*ex, corner[0] + .0012], [*top, corner[1] + .0006]); within = (X > inner + .001) * np.clip((corner[0] + .0014 - X) / .0012, 0, 1)
    lash = 1.1 * np.exp(-.5 * ((Y - margin - .0004) / (.0003 + .0004 * run)) ** 2) * within + .7 * np.exp(-.5 * ((Y - np.interp(X, ex, low) + .0010) / .0009) ** 2) * (X > inner + .004) * (X < outer)
    lid = np.exp(-.5 * ((Y - margin - .0030) / .0022) ** 2) * np.clip((X - inner + .002) / .004, 0, 1) * np.clip((corner[0] + .002 - X) / .004, 0, 1)
    under = np.exp(-.5 * ((Y - np.interp(X, ex, low) + .0028) / .0019) ** 2) * np.clip((X - inner + .002) / .004, 0, 1) * np.clip((corner[0] + .001 - X) / .004, 0, 1)
    duct = np.exp(-.5 * (((X - inner + .0004) / .0015) ** 2 + ((Y - iy + .0002) / .0010) ** 2)); T = np.asarray(face).astype(float); th, tw = T.shape[:2]
    other, UV2 = front(dict(head, pos=head['pos'] * [-1, 1, 1]))                         # the same view of the other side of her face, which lies elsewhere in the texture
    def lay(mask, Q, uv): a, b = np.zeros((th, tw)), np.zeros((th, tw)); ok = Q > 0; ix = (uv[ok] % 1 * [tw - 1, th - 1]).round().astype(int); np.add.at(a, (ix[:, 1], ix[:, 0]), mask[ok]); np.add.at(b, (ix[:, 1], ix[:, 0]), 1); a, b = gaussian_filter(a, 1.4), gaussian_filter(b, 1.4); return a / np.maximum(b, 1e-6) * (b > .03)
    def both(m): return np.clip(np.maximum(lay(m, Z, UV), lay(m, other, UV2)), 0, 1)[..., None]
    T *= 1 - both(brow) * np.array([.27, .33, .36]); T *= 1 - both(lid) * np.array([.16, .27, .27]); T *= 1 - both(under) * np.array([.08, .12, .11]); T *= 1 - both(np.clip(lash, 0, 1)) * np.array([.72, .77, .79]); k = both(duct) * .6; T = T * (1 - k) + np.array([168, 98, 94]) * k
    print('brow hairs', HAIRS * 2, 'strands in all', len(hairs) * 2, 'points', len(V), 'file', (V.nbytes + I.size * 2) // 1024, 'KB')
    fit = np.polyfit(ex, top, 2)                                                        # where the upper lid runs, for its shade on the eye
    return Image.fromarray(np.clip(T, 0, 255).astype(np.uint8)), dict(verts=len(V), index=int(I.size), eye=[round(float(v), 4) for v in centre], lid=[round(float(v), 4) for v in fit], low=[round(float(v), 4) for v in np.polyfit(ex, low, 2)])
