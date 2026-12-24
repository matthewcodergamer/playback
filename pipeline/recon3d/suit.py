# The inmate suit, cut after the 4K clips: a loose orange twill top (V neck with a stitched facing, set-in short sleeves, a plain back, a chest pocket,
# side vents), a white long-sleeved tee with a narrow collar under it, and straight orange trousers gathered at the ankle.
# Each garment is first a soft shape round the body (how far a place is from the cloth), then a mesh of even triangles, cut along its edges and seams. The page hangs the
# top and the trousers from the body as real cloth (cloth.js); seams, stitches and weave are drawn from the places of the pattern kept with every corner (suit.js).
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import ConvexHull, cKDTree

SHOULDER, ELBOW, HAND = np.array([.1572, .3760, -.0151]), np.array([.3608, .1980, .0130]), np.array([.5161, .0457, .1613])
ALONG = (ELBOW - SHOULDER) / np.linalg.norm(ELBOW - SHOULDER); DOWN = np.array([ALONG[1], -ALONG[0], 0]) / np.hypot(*ALONG[:2])    # down the arm; from the shoulder towards the armpit
HEM, SLEEVE = -.195, .226                    # the bottom edge of the top; how far down the arm its sleeve ends
VENT = .075                                  # height of the slits at the sides


def sleeve(p):                               # > 0: on the sleeve, 0 on the armhole seam. The seam runs from the point of the shoulder inwards and then down to the armpit
    q = np.c_[np.abs(p[:, 0]), p[:, 1:]] - SHOULDER; l, s = q @ ALONG, q @ DOWN; return l - .044 - 3.6 * np.maximum(s, 0) ** 2 - 40 * np.maximum(s - .115, 0) ** 2


def neckline(p):                             # > 0: open. Behind, a shallow scoop; in front, a V
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; back = np.minimum(y - .36, .0845 - np.hypot(x * .96, (z + .020) * 1.0)); front = (y - (.284 + 1.62 * x)) / 1.904; k = np.clip((z + .010) / .03, 0, 1); k = k * k * (3 - 2 * k); return back * (1 - k) + front * k


def outline(P, take, ys, thick):             # the body as cloth feels it: at every height the width in 96 directions
    th = np.arange(96) / 96 * 2 * np.pi; D = np.c_[np.sin(th), np.cos(th)]; H = np.full((len(ys), 96), np.nan)
    for i, y in enumerate(ys):
        q = P[take & (np.abs(P[:, 1] - y) < thick)]
        if len(q) > 6: H[i] = (q[:, [0, 2]] @ D.T).max(0)
    for k in range(96): ok = np.isfinite(H[:, k]); H[:, k] = np.interp(ys, ys[ok], H[ok, k])
    return H, D


def even(V, F, size, rounds=14):             # the same surface in even triangles
    from gpytoolbox import remesh_botsch
    V, F = remesh_botsch(V.astype(np.float64), F.astype(np.int32), rounds, size, True); return V, F.astype(int)


def skin_of(field, lo, step):                # the surface where a field on a grid is nought
    from skimage.measure import marching_cubes
    V, F, _, _ = marching_cubes(field, 0, spacing=(step,) * 3); V = V + lo; c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vol = (V[F[:, 0]] * c).sum() / 6; return V, (F if vol > 0 else F[:, ::-1])


def clean(V, F): used, F = np.unique(F, return_inverse=True); return V[used], F.reshape(-1, 3), used


def cut(V, F, fn, size, keep=-1):            # cuts along fn = 0: corners near the line are moved onto it, then the triangles beyond it go. keep=0 keeps both sides
    f = fn(V); e = 1e-4; g = np.stack([(fn(V + e * np.eye(3)[k]) - f) / e for k in range(3)], 1); g2 = np.maximum((g * g).sum(1), 1e-6); d = f / np.sqrt(g2); n = normals(V, F); g -= (g * n).sum(1, keepdims=True) * n; g2 = np.maximum((g * g).sum(1), .02)
    near = np.abs(d) < size * .46; V = V.copy(); V[near] -= (f / g2)[near, None] * g[near]; f = fn(V); f[near] = 0
    if keep == 0: return V, F, f
    return clean(V, F[(f[F].min(1) < -1e-6) & (f[F].mean(1) < size * .06)])


def normals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = np.zeros_like(V)
    for k in range(3): np.add.at(n, F[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def edges(F): return np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)


def rim(F): e, c = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0, return_counts=True); return e[c == 1]


def tidy_rim(V, F, rounds=6):                # the cut edges as even lines
    e = rim(F); on = np.unique(e); nb = np.zeros((len(V), 3)); 
    for _ in range(rounds): nb[:] = 0; c = np.bincount(e.ravel(), minlength=len(V))[:, None]; np.add.at(nb, e[:, 0], V[e[:, 1]]); np.add.at(nb, e[:, 1], V[e[:, 0]]); V = V.copy(); two = on[c[on, 0] == 2]; V[two] = V[two] * .5 + nb[two] / 2 * .5
    return V


def relax(V, F, rounds, hold=None):
    e = edges(F); deg = np.bincount(e.ravel(), minlength=len(V))[:, None]
    for i in range(rounds * 2):
        s = np.zeros_like(V); np.add.at(s, e[:, 0], V[e[:, 1]]); np.add.at(s, e[:, 1], V[e[:, 0]]); m = (s / deg - V) * (.5 if i % 2 == 0 else -.52)
        if hold is not None: m[hold] = 0
        V = V + m
    return V


def soft_min(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def top(P, arm, size=.0155, step=.006):
    ys = np.arange(HEM - .04, .50, step); H, D = outline(P, arm < .5, ys, .014); H = gaussian_filter(H, (2.5, 2), mode=('nearest', 'wrap'))
    for i in range(len(ys) - 2, -1, -1): H[i] = np.maximum(H[i], H[i + 1] - .20 * step)      # hangs from the widest place above, hardly closing in below it
    ease = np.interp(ys, [HEM, -.05, .08, .20, .30, .37, .42], [.022, .020, .019, .014, .011, .010, .009]); H = gaussian_filter(H, (4, 2), mode=('nearest', 'wrap')) + ease[:, None]
    lo = np.array([-.46, ys[0], -.21]); X, Y, Z = np.arange(-.46, .461, step), ys, np.arange(-.21, .26, step); p = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1)
    body = np.full(p.shape[:3], -9.)
    for k in range(96): body = np.maximum(body, X[:, None, None] * D[k, 0] + Z[None, None] * D[k, 1] - H[None, :, k, None])
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1) - SHOULDER; l = q @ ALONG; r = np.linalg.norm(q - l[..., None] * ALONG, axis=-1); wide = np.interp(l, [-.03, .02, .08, .15, SLEEVE, .27], [.050, .062, .069, .076, .083, .086]); arm_ = np.maximum(r - wide, -.045 - l)
    f = gaussian_filter(soft_min(body, arm_, .035), 1.4); f = np.maximum(f, np.maximum(lo[1] + .012 - Y, Y - Y[-3])[None, :, None]); V, F = skin_of(np.pad(f, 1, constant_values=.05), lo - step, step)
    V, F = even(V, F, size); V = relax(V, F, 3); side = lambda V: V[:, 1] - HEM
    V, F, _ = cut(V, F, lambda V: -side(V), size); V, F, _ = cut(V, F, neckline, size); V, F, _ = cut(V, F, lambda V: (np.c_[np.abs(V[:, 0]), V[:, 1:]] - SHOULDER) @ ALONG - SLEEVE - 9 * (sleeve(V) < 0), size)
    n = np.zeros(len(V), int); parts = pieces(len(V), F); big = np.bincount(parts).argmax(); V, F, _ = clean(V, F[(parts[F] == big).all(1)])
    V = tidy_rim(V, F); V, F, a = cut(V, F, sleeve, size, 0); part = a[F].mean(1) > 0
    # the slits: the cloth parts along the side seam up to VENT above the hem
    s = np.abs(V[:, 0]) > .10; near = s & (V[:, 1] < HEM + VENT + .012) & (np.abs(V[:, 2] - .004) < size * .5); V[near, 2] = .004; slit = near & (V[:, 1] < HEM + VENT); back = V[F].mean(1)[:, 2] < .004
    twin = np.full(len(V), -1); twin[slit] = len(V) + np.arange(slit.sum()); V = np.vstack([V, V[slit]]); F = F.copy(); m = back[:, None] & (twin[F] >= 0); F[m] = twin[F][m]
    return clean_all(V, F, part)


def tee(P, arm, size=.013, step=.005):         # what shows of the white tee at the neck: a close layer over chest and shoulders with a ribbed collar standing a little up the neck
    ys = np.arange(.19, .47, step); H, D = outline(P, arm < .5, ys, .010); H = gaussian_filter(H, (1.6, 2), mode=('nearest', 'wrap')); X, Z = np.arange(-.20, .201, step), np.arange(-.17, .20, step); lo = np.array([X[0], ys[0], Z[0]]); f = np.full((len(X), len(ys), len(Z)), -9.)
    for k in range(96): f = np.maximum(f, X[:, None, None] * D[k, 0] + Z[None, None] * D[k, 1] - H[None, :, k, None] - .0045)
    f = np.maximum(gaussian_filter(f, 1.2), np.maximum(ys[2] - ys, ys - ys[-3])[None, :, None]); V, F = skin_of(np.pad(f, 1, constant_values=.05), lo - step, step); V, F = even(V, F, size); V = relax(V, F, 2)
    for fn in (lambda V: .215 - V[:, 1], collar, lambda V: np.abs(V[:, 0]) - .15): V, F, _ = cut(V, F, fn, size)
    V, F, _ = cut(V, F, lambda V: -.034 - neckline(V), size)          # what the orange top covers is left out, all but a hand's width under its edge: nothing there can poke through
    V = tidy_rim(V, F); n = normals(V, F); far = away(V, F, collar); band = np.clip((.0215 - far) / .004, 0, 1); tuck = np.clip((far - .045) / .05, 0, 1); return V + n * (band * .0018 - .011 * tuck)[:, None], F, far     # under the orange top it lies deeper, so that it cannot show through


def away(V, F, fn):                          # how far every corner lies from the edge that fn cut, measured along the cloth
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
    e = edges(F); l = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); edge = np.unique(rim(F)); edge = edge[np.abs(fn(V[edge])) < .006]; d = dijkstra(coo_matrix((l, (e[:, 0], e[:, 1])), shape=(len(V), len(V))), directed=False, indices=edge, min_only=True)
    return np.minimum(d * .955, .2)              # along the edges of triangles the way is a little too long


def collar(p): return np.minimum(.0665 - np.hypot(p[:, 0], (p[:, 2] + .022) * 1.02), p[:, 1] - .35)               # > 0: the round opening for the neck


def sleeves(P, T, N, arm):                   # the long white sleeves: the arm's own surface, a little further out and smoother, to a hand's breadth above the hand
    F = ELBOW - SHOULDER; G = HAND - ELBOW; q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; up, low = (q - SHOULDER) @ F / (F @ F), (q - ELBOW) @ G / (G @ G); c = P[T].mean(1); m = (arm[T].mean(1) > .5) & (up[T].mean(1) > .60) & (low[T].mean(1) < .90)
    V, F, ids = clean(P + N * (.0050 + .0035 * np.exp(-((low - .1) / .35) ** 2))[:, None], T[m]); V = relax(V, F, 5); return tidy_rim(V, F), F, ids


def trousers(P, arm, size=.0245, step=.008):
    ys = np.arange(-1.0, .05, step); X, Z = np.arange(-.30, .301, step), np.arange(-.21, .24, step); lo = np.array([X[0], ys[0], Z[0]]); q = np.abs(P[:, 0]); body = arm < .5
    H, D = outline(P, body & (P[:, 1] > -.24), ys, .016); hip = np.full((len(X), len(ys), len(Z)), -9.)
    for k in range(96): hip = np.maximum(hip, X[:, None, None] * D[k, 0] + Z[None, None] * D[k, 1] - gaussian_filter(H, (2, 2), mode=('nearest', 'wrap'))[None, :, k, None] - np.interp(ys, [-.24, -.19, -.15, .02], [.010, .004, -.008, -.012])[None, :, None])
    hip = np.maximum(hip, (-.135 - ys)[None, :, None]); half = np.c_[q, P[:, 1:]]; leg, _ = outline(half, body & (P[:, 1] < -.10) & (q > .012), ys, .02); mid = np.c_[np.interp(ys, [-.92, -.51, -.09], [.1485, .1212, .0916]), np.interp(ys, [-.92, -.51, -.09], [-.045, -.0094, .004])]
    leg = leg - mid @ D.T; top_ = np.searchsorted(ys, -.16); leg[top_:] = leg[top_]
    for i in range(top_, -1, -1): leg[i] = np.maximum(leg[i], leg[i + 1] - .055 * step)         # straight down from the thigh
    leg[ys < -.86] = leg[np.searchsorted(ys, -.86)]; leg = gaussian_filter(leg, (4, 2), mode=('nearest', 'wrap')) + np.interp(ys, [-.965, -.945, -.915, -.85, -.5, -.27, -.19], [-.022, -.008, .010, .008, .009, .007, -.003])[:, None]     # bagging over the gathered hem
    x = np.abs(X)[:, None, None] - mid[None, :, 0, None]; z = Z[None, None] - mid[None, :, 1, None]; one = np.full(hip.shape, -9.)
    for k in range(96): one = np.maximum(one, x * D[k, 0] + z * D[k, 1] - leg[None, :, k, None])
    f = gaussian_filter(soft_min(hip, np.maximum(one, (ys + .10)[None, :, None]), .02), 1.1); f = np.maximum(f, np.maximum(ys[3] - ys, ys - ys[-3])[None, :, None]); V, F = skin_of(np.pad(f, 1, constant_values=.05), lo - step, step); V, F = even(V, F, size); V = relax(V, F, 3)
    V, F, _ = cut(V, F, lambda V: -.962 - V[:, 1], size); V, F, _ = cut(V, F, lambda V: V[:, 1] + .085, size); return tidy_rim(V, F), F     # they end under the top


def clogs(P, arm, size=.0105, step=.004):      # white foam clogs: broad and round at the toes, low and open at the heel
    out = []
    for sx in (1, -1):
        q = P[(P[:, 1] < -.925) & (np.sign(P[:, 0]) == sx)]; hull = ConvexHull(q[:, [0, 2]]); lo, hi = q.min(0) - .03, q.max(0) + .03; X, Y, Z = (np.arange(a, b, step) for a, b in zip(lo, hi)); p = np.stack(np.meshgrid(X, Z, indexing='ij'), -1); flat = (p @ hull.equations[:, :2].T + hull.equations[:, 2]).max(-1)
        zs = (Z - q[:, 2].min()) / np.ptp(q[:, 2]); roof = np.interp(zs, [0, .30, .55, .80, 1.0, 1.1], [-.945, -.930, -.928, -.950, -.968, -.985]); y0 = q[:, 1].min()
        f = np.maximum(flat[:, None, :] - .0045, Y[None, :, None] - roof[None, None]); f = gaussian_filter(f, 2.6); spring = .017 * np.clip((zs - .66) / .36, 0, 1.2) ** 2 + .006 * np.clip((.16 - zs) / .16, 0, 1.2) ** 2; f = np.maximum(f, y0 + spring[None, None] - Y[None, :, None]); V, F = skin_of(np.pad(f, 1, constant_values=.03), np.array([X[0], Y[0], Z[0]]) - step, step); V, F = even(V, F, size); V = relax(V, F, 2)
        z1 = q[:, 2].min() + np.ptp(q[:, 2]) * .50; mid = q[:, 0].mean(); V, F, _ = cut(V, F, lambda V: np.minimum(V[:, 1] + .957, z1 + .010 - 6 * (V[:, 0] - mid) ** 2 - V[:, 2]), size); out.append((tidy_rim(V, F), F))
    return np.vstack([out[0][0], out[1][0]]), np.vstack([out[0][1], out[1][1] + len(out[0][0])])


def ride(V, F, P, N, weights, allowed, rounds=14):     # which bones carry the cloth: those of the nearest skin, evened out; and how far the skin lies behind it
    from scipy.sparse import coo_matrix
    ids = np.flatnonzero(allowed); d, i = cKDTree(P[ids]).query(V, k=8); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); W = (weights[ids[i]] * w[..., None]).sum(1); e = edges(F); n = len(V)
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); deg = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(rounds): W = W * .5 + (A @ W) / deg * .5
    t4 = np.argsort(-W, axis=1)[:, :4]; w4 = np.take_along_axis(W, t4, 1); return t4, w4 / w4.sum(1, keepdims=True), d[:, 0]


def clean_all(V, F, part): V, G, _ = clean(V, F); return V, G, part


def pieces(n, F):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = edges(F); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]


def pack(P, T, N, W, arm):                # top and trousers, for the page to hang: one file of corners and triangles, and what the page must know about them
    rec = np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('j', 'u1', 4), ('w', 'u1', 4), ('id', '<u2'), ('gap', 'u1'), ('far', 'u1')]); C, I, B, spots = [], [], [], 0
    for name, (V, F, part) in (('top', top(P, arm)), ('trousers', (*trousers(P, arm), None))):
        allowed = (P[:, 1] > -.30) & (P[:, 1] < .44) if name == 'top' else (arm < .5) & (P[:, 1] < .06); jt, wt, d = ride(V, F, P, N, W, allowed, 16 if name == 'top' else 10); y = V[:, 1]; n = normals(V, F)
        if name == 'top':
            l = (np.c_[np.abs(V[:, 0]), V[:, 1:]] - SHOULDER) @ ALONG; on = np.clip(.5 + sleeve(V) / .07, 0, 1); on = on * on * (3 - 2 * on); edge = np.clip(-neckline(V) / .045, 0, 1)
            far = np.interp(y, [HEM, -.08, .05, .18, .28, .36], [.085, .070, .045, .024, .014, .008]); far = (np.interp(l, [.02, .08, SLEEVE], [.014, .024, .045]) * on + far * (1 - on)) * (.15 + .85 * edge); gap = np.clip(d - (.0125 * on + np.interp(y, [-.10, .0, .2], [.017, .009, .007]) * (1 - on)), 0, .06)
            from scipy.sparse import coo_matrix; e = edges(F); A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr(); deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)     # over the seam between sleeve and body both change gently, or the cloth would lie in little steps along it
            for _ in range(10): far, gap = far * .5 + (A @ far) / deg * .5, gap * .5 + (A @ gap) / deg * .5
        else: far = np.interp(y, [-.962, -.93, -.86, -.5, -.2, -.13, -.08], [.004, .010, .030, .030, .016, .003, .002]); gap = np.clip(d - .006, 0, .05)
        kind = np.full(len(F), 2) if part is None else part.astype(int); key = F * 3 + kind[:, None]; u, k = np.unique(key, return_inverse=True); own = u // 3     # a corner on a seam belongs to both sides: twice in the picture, once in the cloth
        c = np.zeros(len(u), rec); c['p'] = V[own]; c['n'][:, :3] = np.round(n[own] * 127); c['n'][:, 3] = u % 3; w = np.round(wt[own] * 255).astype(int); w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1); c['w'] = w; c['id'] = own + spots; c['gap'] = np.round(gap[own] * 4000).clip(0, 255); c['far'] = np.round(far[own] * 2500).clip(0, 255)
        I.append(k.reshape(-1, 3) + sum(map(len, C))); C.append(c); B.append(jt[own]); spots += len(V)
    C, I = np.concatenate(C), np.concatenate(I).astype('<u2'); assert len(C) < 65536; print('suit: corners', len(C), 'points of cloth', spots, 'triangles', len(I), (C.nbytes + I.nbytes) // 1024, 'KB')
    return C, I, spots, np.concatenate(B)                                               # the bones still by the model's own numbers


if __name__ == '__main__':                   # a look at the shapes alone
    import sys; g = {'__file__': __file__.replace('suit.py', 'character.py')}; src = open(g['__file__']).read(); exec(src[:src.index("for loop in open_loops(T):")].replace('sys.argv[1]', repr(sys.argv[1])), g)
    arm = (g['WT'] * g['under']('SKEL_L_UpperArm', 'SKEL_R_UpperArm')[g['JT']]).sum(1); P = g['P']
    for name, made in (('top', top(P, arm)), ('tee', tee(P, arm)), ('trousers', trousers(P, arm)), ('clogs', clogs(P, arm))):
        V, F = made[:2]; e = edges(F); l = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); print(name, len(V), len(F), 'edges mm', np.percentile(l * 1000, [0, 5, 50, 95, 100]).round(1), 'pieces', pieces(len(V), F).max() + 1, V.min(0).round(3), V.max(0).round(3)); np.savez(f'{sys.argv[2]}/{name}.npz', V=V, F=F, part=made[2] if len(made) > 2 else np.zeros(len(F), bool))
