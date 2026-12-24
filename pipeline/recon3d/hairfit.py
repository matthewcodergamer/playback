# Puts the ponytail of web/hair/ on her head. The hair was grown on a plain mannequin; this measures her real skull, ears, neck and dressed shoulders against it and writes
#   her_fit.bin, "fit" in her.json   how big the hair is on her and where it sits, and the distance to her own surface on a coarse grid. The page (tail.js) presses every combed hair
#                                    on to her skull with it, and the swinging tail bumps into her neck, collar and shoulders instead of the mannequin's
# and returns how much hair stands on every place of her head, so that skin.py can darken the scalp between the hairs, along the same hairline.
import json, os
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HAIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../web/hair/'); TURN = np.array([-1, 1, -1.])      # the hair looks towards -z, she towards +z
STEP, K = (43, 44, 36), .004                                                                                        # the coarse grid, and what one count of it stands for (hair units; one is 9.5 cm)
LINE = ([0, 14, 28, 42, 54, 64, 74, 84, 92, 100, 108, 118, 135, 155, 180], [1.98, 2.03, 2.0, 1.84, 1.66, 1.60, 1.46, 1.42, 1.58, 1.44, 1.02, .90, .68, .46, .33])    # the hairline: degrees from the middle of the forehead, height (TH and HL there)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Hair:
    def __init__(self):
        J = self.J = json.load(open(HAIR + 'hair.json')); raw = open(HAIR + 'hair.bin', 'rb').read(); O, n, g = J['off'], J['hairs'], J['grid']; self.lo, self.hi, self.n = np.array(g['lo']), np.array(g['hi']), np.array(g['n'])
        q = np.frombuffer(raw, np.uint16, n * J['points'] * 4, O[0]).reshape(n, J['points'], 4)[..., :3] / 65535; self.X = np.array(J['lo']) + q * (np.array(J['hi']) - np.array(J['lo']))
        A = np.frombuffer(raw, np.uint8, n * 24, O[2]).reshape(n, 24); self.guide = A[:, :2].copy().view(np.uint16)[:, 0]; self.kind = A[:, 23]; self.D = np.frombuffer(raw, np.int16, int(np.prod(self.n)), O[4]).reshape(self.n) * g['k']

    def sd(self, p): return map_coordinates(self.D, ((p - self.lo) / ((self.hi - self.lo) / (self.n - 1))).T, order=1, mode='nearest')


def seat(hair, P):                          # size and place: her bare scalp on the scalp of the mannequin, to about 2 mm all over
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; bare = P[(y > .60) & ((z < .03) | (y > .685)) & (x < .0765) & ~((x > .066) & (z > -.035) & (z < .03) & (y < .63))]; f = lambda v: hair.sd(bare * TURN / v[0] + [0, v[1], v[2]])
    r = least_squares(f, [.0898, -5.4, -.25], x_scale=[.01, .5, .5], loss='soft_l1', f_scale=.03); size, ty, tz = r.x; print('hair: one unit is %.2f cm; her skull lies %.1f mm (typical) and %.1f mm (at most) from the mannequin\'s' % (size * 100, np.sqrt((r.fun ** 2).mean()) * size * 1000, np.abs(f(r.x)).max() * size * 1000))
    return size, np.array([0, ty, tz])


class Wig:
    def __init__(self, HEAD):
        self.hair, self.head = Hair(), HEAD; self.size, self.t = seat(self.hair, HEAD['pos'].astype(float)); self.back = lambda q: (q - self.t) * self.size * TURN
        X = self.hair.X[(self.hair.kind == 0) & (self.hair.guide == 0)]; self.roots = cKDTree(self.back(X[:, 0]))

    def cover(self, p):                      # p: places on her head. 0 bare skin, 1 thick hair: above the hairline of pipeline/hair/ponytail.py, on the scalp only, never on the ears
        q = p.reshape(-1, 3).astype(float); c = np.zeros(len(q)); up = np.flatnonzero(q[:, 1] > .49); h = q[up] * TURN / self.size + self.t; th = np.arctan2(h[:, 0], -(h[:, 2] + .42)); near = self.roots.query(q[up], k=3)[0].mean(1)
        line = np.interp(np.degrees(np.abs(th)), LINE[0], LINE[1]) + .030 * np.sin(th * 7.3 + 1) + .022 * np.sin(th * 17.1 + 2) + .015 * np.sin(th * 41)
        c[up] = ss(-.03, .13, h[:, 1] - line) * (1 - ss(.012, .020, near)) * (1 - ss(.0765, .0800, np.abs(q[up, 0]))); return c.reshape(p.shape[:-1])

    def solid(self, parts, OUT):             # parts: (corners, triangles, how much thicker) of what the tail can touch besides her head
        import gpytoolbox as gp
        h = self.hair; ax = [np.linspace(h.lo[i], h.hi[i], STEP[i]) for i in range(3)]; Q = self.back(np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)); d = np.full(len(Q), 9.)
        for V, F, thick in [(self.head['pos'], self.head['tri'], 0.)] + parts: d = np.minimum(d, (gp.signed_distance(Q, np.asarray(V, float), np.asarray(F, np.int32))[0] - thick) / self.size)
        open(OUT + '/her_fit.bin', 'wb').write(np.clip(np.round(d / K), -300, 300).astype('<i2').tobytes())
        return dict(size=round(float(self.size), 6), at=[round(float(v), 5) for v in self.back(np.zeros(3))], turn=[-1, 0, 0, 0, 1, 0, 0, 0, -1], n=list(STEP), k=K)
