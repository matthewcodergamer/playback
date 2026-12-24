# The person standing in the 3D cell (web/lab/window3d.html): turns a rigged .glb into a dressed, compact character for the page.
# Usage: python3 pipeline/recon3d/character.py model.glb
# Only the head, neck and forearms keep skin. Everything else is replaced by clothing built here (tee, straight trousers, shoes),
# so the files that are published hold no bare body. The source model is not copied into the repository.
import collections, io, json, os, struct, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import ConvexHull

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../web/lab/w3d')
CLIPS = ['gameplay@locomotion@female_character@lucia@normal@standing@idle', 'lucia_anxious_idle']   # quiet standing only
FPS = 12
FACE, EYE, SKIN, TOP, TROUSERS, SHOE = range(6)

raw = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n]); BIN = raw[28 + n:]
names = [q.get('name', '') for q in J['nodes']]; parent = {c: i for i, q in enumerate(J['nodes']) for c in q.get('children', [])}


def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
    dt = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    x = np.frombuffer(BIN, dt, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], w)
    return x.astype(np.float64) / np.iinfo(x.dtype).max if a.get('normalized') else x


def mesh(name):
    p = [m for m in J['meshes'] if m['name'] == name][0]['primitives'][0]; a = p['attributes']
    return dict(pos=acc(a['POSITION']).astype(float), uv=acc(a['TEXCOORD_0']).astype(float), jt=acc(a['JOINTS_0']).astype(int),
                wt=acc(a['WEIGHTS_0']).astype(float), tri=acc(p['indices']).reshape(-1, 3).astype(int))


skin = J['skins'][0]; joints = skin['joints']; IBM = acc(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
bind = {names[j]: np.linalg.inv(IBM[i])[:3, 3] for i, j in enumerate(joints)}


def under(*roots):                          # which joints hang below these bones
    out = np.zeros(len(joints), bool)
    for i, k in enumerate(joints):
        while k is not None:
            if names[k] in roots: out[i] = True; break
            k = parent.get(k)
    return out


# ---------------------------------------------------------------- the body as one welded surface (the separate genital mesh is never read)
parts = [mesh('upper_0'), mesh('lower_0')]
P = np.vstack([m['pos'] for m in parts]); JT = np.vstack([m['jt'] for m in parts]); WT = np.vstack([m['wt'] for m in parts])
T = np.vstack([parts[0]['tri'], parts[1]['tri'] + len(parts[0]['pos'])])
_, first, inv = np.unique(np.round(P, 4), axis=0, return_index=True, return_inverse=True)
T = inv.ravel()[T]; P, JT, WT = P[first], JT[first], WT[first]
T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]


def open_loops(tri):
    edges = collections.Counter((a, b) for t in tri for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
    nxt = {a: b for (a, b) in edges if (b, a) not in edges}; loops = []
    while nxt:
        a, b = nxt.popitem(); loop = [a, b]
        while b in nxt: b = nxt.pop(b); loop.append(b)
        if loop[0] == loop[-1]: loops.append(loop[:-1])
    return loops


for loop in open_loops(T):                  # close the small holes (the neck stays open)
    if len(loop) <= 12: T = np.vstack([T] + [[loop[0], loop[i + 1], loop[i]] for i in range(1, len(loop) - 1)])

arm = (WT * under('SKEL_L_UpperArm', 'SKEL_R_UpperArm')[JT]).sum(1)
side = np.where(P[:, 0] >= 0, 1.0, -1.0)
S, E = bind['SKEL_L_UpperArm'], bind['SKEL_L_Forearm']
along = ((np.c_[np.abs(P[:, 0]), P[:, 1:]] - S) @ (E - S)) / ((E - S) @ (E - S))     # 0 at the shoulder, 1 at the elbow
c = P[T].mean(1); c_arm = arm[T].mean(1) > .5; c_along = along[T].mean(1)
from_neck = np.hypot(c[:, 0], c[:, 2] + .008)
neckline = np.where(c[:, 2] > 0, .418, .436)
is_neck = (~c_arm) & (from_neck < .085) & (c[:, 1] > neckline)
sleeve = c_arm & (c_along < .66)
top = sleeve | ((~c_arm) & (c[:, 1] > -.04) & ~is_neck)
trousers = (~c_arm) & (c[:, 1] < .035) & (c[:, 1] > -.935)
bare = (c_arm & (c_along > .5)) | ((~c_arm) & (from_neck < .095) & (c[:, 1] > .39))


def normals(pos, tri):
    fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]); vn = np.zeros_like(pos)
    for k in range(3): np.add.at(vn, tri[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def piece(mask):                            # the chosen triangles with their own vertices
    ids, tri = np.unique(T[mask], return_inverse=True)
    return ids, tri.reshape(-1, 3)


def smooth(pos, tri, rounds):               # takes the shape of the body out of the cloth without shrinking it; hems become even lines
    edges = collections.Counter(tuple(sorted(e)) for t in tri for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
    hem = {v for e, k in edges.items() if k == 1 for v in e}
    pairs = [(a, b) for (a, b), k in edges.items() if (a in hem) == (b in hem) and (a not in hem or k == 1)]
    pairs += [(a, b) for (a, b), k in edges.items() if k > 1 and (a in hem) != (b in hem)]
    src, dst = [], []
    for a, b in pairs:
        if not (a in hem and b not in hem): src.append(a); dst.append(b)     # a hem point follows only the hem
        if not (b in hem and a not in hem): src.append(b); dst.append(a)
    src, dst = np.array(src), np.array(dst); count = np.maximum(np.bincount(src, minlength=len(pos)), 1)[:, None]
    for i in range(rounds * 2):
        mean = np.zeros_like(pos); np.add.at(mean, src, pos[dst]); mean /= count
        move = np.where(np.bincount(src, minlength=len(pos))[:, None] > 0, mean - pos, 0)
        pos = pos + (.55 if i % 2 == 0 else -.57) * move
    return pos


def drape(pos, take, y0, y1, fall):         # cloth is stretched round each level and hangs from the widest part above: no hollows, no detail
    q = pos[take]; ys = np.arange(y0, y1 + .012, .012); na = 48
    zc = np.array([np.mean([q[s, 2].min(), q[s, 2].max()]) if (s := np.abs(q[:, 1] - y) < .02).any() else 0 for y in ys]); zc = gaussian_filter(zc, 3)
    ang = np.arctan2(q[:, 0], q[:, 2] - np.interp(q[:, 1], ys, zc)); r = np.hypot(q[:, 0], q[:, 2] - np.interp(q[:, 1], ys, zc))
    ai = ((ang + np.pi) / (2 * np.pi) * na).astype(int) % na; yi = np.clip(np.round((q[:, 1] - y0) / .012).astype(int), 0, len(ys) - 1)
    R = np.zeros((len(ys), na)); np.maximum.at(R, (yi, ai), r)
    for k in range(len(ys)):
        have = np.flatnonzero(R[k])
        if len(have): R[k] = np.interp(np.arange(na), have, R[k][have], period=na)
    full = np.flatnonzero(R[:, 0])
    for i in range(na): R[:, i] = np.interp(np.arange(len(ys)), full, R[full, i])
    for k in range(len(ys) - 2, -1, -1): R[k] = np.maximum(R[k], R[k + 1] - fall * .012)
    th = (np.arange(na) + .5) / na * 2 * np.pi - np.pi
    for k in range(len(ys)):                # tight round the outline of the level, the way cloth bridges a hollow
        pts = np.c_[R[k] * np.sin(th), R[k] * np.cos(th)]; h = ConvexHull(pts)
        d = np.c_[np.sin(th), np.cos(th)] @ h.equations[:, :2].T
        R[k] = np.min(np.where(d > 1e-9, -h.equations[:, 2] / np.where(d > 1e-9, d, 1), np.inf), axis=1)
    R = gaussian_filter(maximum_filter(R, (3, 3), mode='wrap'), (1.8, 1.6), mode=('nearest', 'wrap'))
    fa = (ang + np.pi) / (2 * np.pi) * na - .5; a0 = np.floor(fa).astype(int); t = fa - a0; fy = np.clip((q[:, 1] - y0) / .012, 0, len(ys) - 1.001); k0 = fy.astype(int); u = fy - k0
    want = (R[k0, a0 % na] * (1 - t) + R[k0, (a0 + 1) % na] * t) * (1 - u) + (R[k0 + 1, a0 % na] * (1 - t) + R[k0 + 1, (a0 + 1) % na] * t) * u
    edge = np.clip((y1 - q[:, 1]) / .05, 0, 1); nr = r * (1 - edge) + want * edge; pos[take, 0] = np.sin(ang) * nr; pos[take, 2] = np.interp(q[:, 1], ys, zc) + np.cos(ang) * nr


out = []                                    # (positions, normals, uv, joints, weights, material, triangles)

ids, tri = piece(top)
q = smooth(P[ids].copy(), tri, 30); torso = arm[ids] < .35
drape(q, torso & (q[:, 1] < .37), -.05, .37, .07)
q = smooth(q, tri, 14); nq = normals(q, tri)
q += nq * np.where(torso, .011 + .006 * np.clip((.1 - q[:, 1]) / .12, 0, 1), .009)[:, None]
nq = normals(q, tri)
# the front of the tee is then laid on one smooth curved sheet, with the sheet's own normals, so nothing under it can show
x, y = q[:, 0] / .15, (q[:, 1] - .24) / .12; front = torso & (q[:, 2] > .04) & (np.abs(x) < 1.1) & (np.abs(y) < 1.2)
terms = [(i, j) for i in range(5) for j in range(5 - i)]; A = np.stack([x ** i * y ** j for i, j in terms], 1); coef = np.linalg.lstsq(A[front], q[front, 2], rcond=None)[0]
dx = sum(c * i * x ** max(i - 1, 0) * y ** j for c, (i, j) in zip(coef, terms)) / .15; dy = sum(c * j * x ** i * y ** max(j - 1, 0) for c, (i, j) in zip(coef, terms)) / .12
w = np.clip((1.1 - np.abs(x)) / .3, 0, 1) * np.clip((1.2 - np.abs(y)) / .35, 0, 1) * front
q[:, 2] = q[:, 2] * (1 - w) + (A @ coef) * w; sheet = np.c_[-dx, -dy, np.ones(len(q))]; sheet /= np.linalg.norm(sheet, axis=1, keepdims=True)
nq = normals(q, tri) * (1 - w[:, None]) + sheet * w[:, None]; nq /= np.linalg.norm(nq, axis=1, keepdims=True)
out.append((q, nq, np.zeros((len(q), 2)), JT[ids], WT[ids], TOP, tri))

ids, tri = piece(trousers)
q = smooth(P[ids].copy(), tri, 30)
drape(q, q[:, 1] > -.15, -.15, .05, .05)
legs = q[:, 1] <= -.15
for sx in (-1, 1):                          # straight legs: never tighter than a set width round the bone
    pts = np.array([bind[f'SKEL_{"L" if sx > 0 else "R"}_{b}'] for b in ('Foot', 'Calf', 'Thigh')]); take = legs & (np.sign(q[:, 0]) == sx)
    cx = np.interp(q[take, 1], pts[:, 1], pts[:, 0]); cz = np.interp(q[take, 1], pts[:, 1], pts[:, 2])
    dx, dz = q[take, 0] - cx, q[take, 2] - cz; r = np.maximum(np.hypot(dx, dz), 1e-6)
    least = np.interp(q[take, 1], [-.93, -.75, -.5, -.3, -.14], [.064, .067, .071, .083, .06]); k = np.maximum(r, least) / r
    q[take, 0] = cx + dx * k; q[take, 2] = cz + dz * k
q = smooth(q, tri, 8); q += normals(q, tri) * .007
out.append((q, normals(q, tri), np.zeros((len(q), 2)), JT[ids], WT[ids], TROUSERS, tri))

low = mesh('lower_0')
for sx in (-1, 1):                          # shoes: the outline round each foot, so no toes
    ids = np.flatnonzero((low['pos'][:, 1] < -.9) & (np.sign(low['pos'][:, 0]) == sx)); pts = low['pos'][ids]; hull = ConvexHull(pts)
    used, tri = np.unique(hull.simplices, return_inverse=True); tri = tri.reshape(-1, 3); q = pts[used].copy(); mid = q.mean(0)
    for i, t in enumerate(tri):
        if np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]) @ hull.equations[i, :3] < 0: tri[i] = t[::-1]
    q += (q - mid) / np.linalg.norm(q - mid, axis=1, keepdims=True) * .008; q[:, 1] = np.maximum(q[:, 1], pts[:, 1].min())
    out.append((q, normals(q, tri), np.zeros((len(q), 2)), low['jt'][ids][used], low['wt'][ids][used], SHOE, tri))

ids, tri = piece(bare)
out.append((P[ids], normals(P, T)[ids], np.zeros((len(ids), 2)), JT[ids], WT[ids], SKIN, tri))
for name, mat in (('head_0', FACE), ('eyes_0', EYE)):
    m = mesh(name); src = [p for p in J['meshes'] if p['name'] == name][0]['primitives'][0]['attributes']['NORMAL']
    out.append((m['pos'], acc(src).astype(float), m['uv'], m['jt'], m['wt'], mat, m['tri']))

# ---------------------------------------------------------------- textures: only face and eyes; skin elsewhere is one colour taken at the neck


def texture(name):
    i = [k for k, im in enumerate(J['images']) if im.get('name') == name][0]; v = J['bufferViews'][J['images'][i]['bufferView']]
    return Image.open(io.BytesIO(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')


face = texture('face_alb'); head = mesh('head_0'); low_neck = head['pos'][:, 1] < .445
px = np.clip((head['uv'][low_neck] % 1 * (face.width - 1)).astype(int), 0, face.width - 1)
tone = np.median(np.asarray(face)[px[:, 1], px[:, 0]], 0) / 255
face.resize((1024, 1024), Image.LANCZOS).save(OUT + '/her_face.webp', quality=88, method=6)
texture('iris_alb').resize((256, 256), Image.LANCZOS).save(OUT + '/her_iris.webp', quality=90, method=6)

# ---------------------------------------------------------------- one vertex buffer; joints renumbered to the ones in use
used = np.unique(np.concatenate([o[3][o[4] > 0] for o in out])); remap = np.zeros(len(joints), int); remap[used] = np.arange(len(used))
vtx = np.zeros(sum(len(o[0]) for o in out), [('p', '<f4', 3), ('n', 'i1', 4), ('u', '<u2', 2), ('j', '<u2', 4), ('w', 'u1', 4)])
index = []; at = 0
for pos, nor, uv, jt, wt, mat, tri in out:
    v = vtx[at:at + len(pos)]; v['p'] = pos; v['n'][:, :3] = np.round(np.clip(nor, -1, 1) * 127); v['n'][:, 3] = mat
    v['u'] = np.round((uv % 1) * 65535); v['j'] = remap[jt] * (wt > 0); w = np.round(wt / wt.sum(1, keepdims=True) * 255).astype(int)
    w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1); v['w'] = w; index.append(tri + at); at += len(pos)
index = np.concatenate(index).astype('<u4')
open(OUT + '/her.bin', 'wb').write(vtx.tobytes() + index.tobytes())

# ---------------------------------------------------------------- movement: the skinning matrix of every used joint, FPS times a second


def local(i, over):
    q = J['nodes'][i]; t = over.get((i, 'translation'), q.get('translation', [0, 0, 0])); r = np.array(over.get((i, 'rotation'), q.get('rotation', [0, 0, 0, 1])), float)
    s = over.get((i, 'scale'), q.get('scale', [1, 1, 1])); x, y, z, w = r / np.linalg.norm(r)
    M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(s); M[:3, 3] = t
    return M


clips = []; frames = []
for clip in CLIPS:
    a = [x for x in J['animations'] if x['name'] == clip[:len(x['name'])] and clip.startswith(x['name'])][0]
    ch = [(c['target']['node'], c['target']['path'], acc(a['samplers'][c['sampler']]['input'])[:, 0], acc(a['samplers'][c['sampler']]['output'])) for c in a['channels']]
    length = max(t[-1] for _, _, t, _ in ch); count = int(length * FPS)
    for f in range(count):
        now = f / FPS; over = {}
        for node, path, t, v in ch:
            k = min(max(np.searchsorted(t, now) - 1, 0), len(t) - 2); u = np.clip((now - t[k]) / (t[k + 1] - t[k]), 0, 1); b = v[k + 1]
            if path == 'rotation' and v[k] @ b < 0: b = -b
            over[(node, path)] = v[k] * (1 - u) + b * u
        G = {}

        def world(i):
            if i not in G: G[i] = world(parent[i]) @ local(i, over) if i in parent else local(i, over)
            return G[i]
        frames.append(np.array([(world(joints[j]) @ IBM[j])[:3] for j in used]))
    clips.append(count)
frames = np.array(frames)                  # frame, joint, 3 rows, 4
packed = frames.copy(); packed[..., :3] *= 16384; packed[..., 3] *= 8192; assert np.abs(packed).max() < 32767
np.round(packed).astype('<i2').tofile(OUT + '/her_pose.bin')

# where the lowest point of the shoes is in the first frame: that is put on the floor
sh = vtx['n'][:, 3] == SHOE; M = frames[0][vtx['j'][sh]]; hom = np.c_[vtx['p'][sh], np.ones(sh.sum())]
ground = float((np.einsum('nkij,nj->nki', M, hom) * (vtx['w'][sh] / 255)[..., None]).sum(1)[:, 1].min())
json.dump(dict(verts=len(vtx), index=int(index.size), joints=len(used), fps=FPS, clips=clips, ground=round(ground, 4), skin=[round(float(x), 3) for x in tone]),
          open(OUT + '/her.json', 'w'), separators=(',', ':'))
print('verts', len(vtx), 'triangles', len(index), 'joints', len(used), 'frames', clips, 'ground', round(ground, 3))
for f in ('her.bin', 'her_pose.bin', 'her_face.webp', 'her_iris.webp'): print(f, os.path.getsize(f'{OUT}/{f}') // 1024, 'KB')
