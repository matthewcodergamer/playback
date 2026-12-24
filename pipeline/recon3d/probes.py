# The light in the cell, taken from the modelled room itself: from a grid of places at two heights, how bright and what colour the walls, bunks, floor and sun patches are in
# each of six directions. The page lights her skin and clothes with it, so that she turns grey-green by the lockers, red by the window wall and bright in the middle.
#   web/lab/w3d/light.bin: x, z, height, direction (+x -x +y -y +z -z), colour; each a byte, the square root of the light. scene.json gets its size under "air".
import ctypes, json, os, subprocess, tempfile
import numpy as np
from PIL import Image

W3D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../web/lab/w3d'); SRC = r'''
#include <math.h>
// nearest triangle along many rays; triangles as corner + two edges
void shoot(const float *A, const float *E, const float *F, int nt, const float *O, const float *D, int nr, int *hit, float *U, float *V) {
#pragma omp parallel for schedule(dynamic, 64)
  for (int r = 0; r < nr; r++) { float best = 1e9; int h = -1; float bu = 0, bv = 0; const float ox = O[r*3], oy = O[r*3+1], oz = O[r*3+2], dx = D[r*3], dy = D[r*3+1], dz = D[r*3+2];
    for (int t = 0; t < nt; t++) { const float *a = A + t*3, *e = E + t*3, *f = F + t*3; float px = dy*f[2]-dz*f[1], py = dz*f[0]-dx*f[2], pz = dx*f[1]-dy*f[0], det = e[0]*px+e[1]*py+e[2]*pz; if (fabsf(det) < 1e-9f) continue; float i = 1/det, tx = ox-a[0], ty = oy-a[1], tz = oz-a[2], u = (tx*px+ty*py+tz*pz)*i; if (u < 0 || u > 1) continue;
      float qx = ty*e[2]-tz*e[1], qy = tz*e[0]-tx*e[2], qz = tx*e[1]-ty*e[0], v = (dx*qx+dy*qy+dz*qz)*i; if (v < 0 || u + v > 1) continue; float s = (f[0]*qx+f[1]*qy+f[2]*qz)*i; if (s > .02f && s < best) { best = s; h = t; bu = u; bv = v; } }
    hit[r] = h; U[r] = bu; V[r] = bv; } }
'''


def main(rays=640):
    J = json.load(open(W3D + '/scene.json')); C = J['cell']; raw = open(W3D + '/cell.bin', 'rb').read(); n = C['verts']; v = np.frombuffer(raw, np.uint8, n * 16).reshape(-1, 16)
    q = v[:, :8].copy().view('<u2') / 65535.; lo, hi = np.array(C['lo']), np.array(C['hi']); P = lo + q[:, :3] * (hi - lo); uv = v[:, 12:16].copy().view('<u2') / 65535.; I = np.frombuffer(raw, '<u4', C['index'], n * 16).reshape(-1, 3)
    T = P[I]; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); keep = area > .02; I, T = I[keep], T[keep]; print('triangles', len(I), 'of', len(keep))   # crumbs do not matter to the light
    code = np.rint(q[:, 3] * 32).astype(int)[I[:, 0]]; kind = code >> 1; sheet = code & 1                                                                                                                       # pack4.py: what a triangle is made of, and which sheet it is painted on
    A = np.stack([(np.asarray(Image.open(W3D + '/sheet%d.webp' % i).convert('RGB').resize((1024, 1024), Image.BOX)) / 255. * 1.25) ** 2.2 for i in (0, 1)])
    d = tempfile.mkdtemp(); open(d + '/s.c', 'w').write(SRC); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', d + '/s.c', '-o', d + '/s.so', '-lm'], check=True); lib = ctypes.CDLL(d + '/s.so')
    xs, zs, ys = np.linspace(-14, 64, 14), np.linspace(4, 61, 11), np.array([-9., 1.5]); G = np.stack(np.meshgrid(xs, zs, ys, indexing='ij'), -1).reshape(-1, 3)[:, [0, 2, 1]]                   # as x, y, z
    k = np.arange(rays) + .5; h = 1 - 2 * k / rays; f = k * 2.39996323; dirs = np.c_[np.sqrt(1 - h * h) * np.cos(f), h, np.sqrt(1 - h * h) * np.sin(f)]
    F = lambda a: np.ascontiguousarray(a, np.float32); O, D = F(np.repeat(G, rays, 0)), F(np.tile(dirs, (len(G), 1))); hit, U, V = np.zeros(len(O), np.int32), np.zeros(len(O), np.float32), np.zeros(len(O), np.float32); p = lambda a: a.ctypes.data_as(ctypes.c_void_p); a, e, g = F(T[:, 0]), F(T[:, 1] - T[:, 0]), F(T[:, 2] - T[:, 0])
    lib.shoot(p(a), p(e), p(g), len(I), p(O), p(D), len(O), p(hit), p(U), p(V)); ok = hit >= 0; w = I[hit]; at = uv[w[:, 0]] * (1 - U - V)[:, None] + uv[w[:, 1]] * U[:, None] + uv[w[:, 2]] * V[:, None]; px = np.clip((at * 1024).astype(int), 0, 1023); L = A[sheet[hit], px[:, 1], px[:, 0]]; L[np.isin(kind[hit], (7, 9))] = .12; L[kind[hit] == 11] = (.24, .25, .27); L[~ok | (kind[hit] == 8)] = 0; L = L.reshape(len(G), rays, 3)     # the windows and most of what the lamps give are lights of their own on the page
    axes = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]); c = np.maximum(dirs @ axes.T, 0); c /= c.sum(0); E = np.einsum('gri,ra->gai', L, c)
    near = np.array([np.sqrt(((G - x) ** 2).sum(1)) for x in G]); inside = (hit.reshape(len(G), rays) >= 0).mean(1); print('rays that meet a wall', inside.mean().round(3)); dark = E.mean((1, 2)); print('light: mean', dark.mean().round(4), 'least', dark.min().round(4), 'most', dark.max().round(4), 'seen', inside.min().round(2))
    np.round(np.sqrt(np.clip(E, 0, 1)) * 255).astype(np.uint8).reshape(len(xs), len(zs), len(ys), 6, 3).tofile(W3D + '/light.bin'); J['air'] = dict(size=[len(xs), len(zs), len(ys)], x=[xs[0], xs[-1]], z=[zs[0], zs[-1]], y=list(ys)); json.dump(J, open(W3D + '/scene.json', 'w'), separators=(',', ':'))
    B = E.reshape(len(xs), len(zs), len(ys), 6, 3)
    for name, x, z in (('window', -1.3, 4.8), ('aisle', 22, 32), ('table', 34, 45), ('lockers', -8, 45)): i, j = np.abs(xs - x).argmin(), np.abs(zs - z).argmin(); print(name, B[i, j, 1].round(3).tolist())


if __name__ == '__main__': main()
