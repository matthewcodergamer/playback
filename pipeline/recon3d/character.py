# The person standing in the 3D cell (web/lab/window3d.html): turns a rigged .glb into a dressed, compact character for the page.
# Usage: python3 pipeline/recon3d/character.py model.glb
# Only the head, neck and forearms keep skin. Everything else is replaced by clothing built here (tee, straight trousers, shoes),
# so the files that are published hold no bare body. The source model is not copied into the repository.
import collections, io, json, os, struct, sys
import brows
from skin import finish as finish_skin
import suit
from letters import save as save_words
from hairfit import Wig
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import ConvexHull

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../web/lab/w3d')
# every movement in the model: the name's ending in the file -> what the page calls it, samples a second
CLIPS = [('normal@standing@idle', 'Idle', 12), ('lucia_anxious_idle', 'Anxious', 12), ('normal@standing@.003', 'Slow walk', 24), ('normal@standing@walk', 'Walk', 24),
         ('normal@standing@.002', 'Fast walk', 24), ('lucia_casual_run', 'Jog', 24), ('normal@standing@run@', 'Run', 24), ('normal@standing@spri', 'Sprint', 24),
         ('lucia_buddy_walk', 'Buddy walk', 24), ('lucia_sexy_walk', 'Strut', 24),
         ('normal@standing@run_', 'Easy run', 24), ('dance@rock@s', 'Dance', 24), ('dance@ro.001', 'Dance 2', 24),
         ('normal@standing@.001', 'Idle 2', 12), ('lucia_cautious_idle', 'Cautious', 12), ('lucia_excited_idle', 'Excited', 12), ('lucia_conversational_idle_var01', 'Chatting', 12),
         ('lucia_conversational_idle_var02', 'Chatting 2', 12), ('ready@standing@idle@', 'Ready', 12), ('ready@standing@i.001', 'Ready 2', 12), ('lucia_sexy_idle_var1', 'Pose', 12), ('lucia_sexy_idle_var2', 'Pose 2', 12)]
CORE = 8                                     # the two idles and the six paces the page blends between come with it; the rest are fetched when first played
FACE, EYE, SKIN, TEE, CLOG = range(5)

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
past = (np.c_[np.abs(c[:, 0]), c[:, 1:]] - suit.ELBOW) @ (suit.HAND - suit.ELBOW) / ((suit.HAND - suit.ELBOW) @ (suit.HAND - suit.ELBOW))
bare = (c_arm & (past > .80)) | ((~c_arm) & (from_neck < .095) & (c[:, 1] > .39))     # hands, and the neck down to the collar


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


def drape(pos, take, y0, y1, fall, ease, soft=(1.6, 1.5), rim=.009, foot=0):   # cloth round the body at a set distance: bridged over hollows, detail smoothed away, never closing in faster than `fall`
    q = pos[take]; ys = np.arange(y0, y1 + .012, .012); na = 48
    zc = np.array([np.mean([q[s, 2].min(), q[s, 2].max()]) if (s := np.abs(q[:, 1] - y) < .02).any() else 0 for y in ys]); zc = gaussian_filter(zc, 3)
    ang = np.arctan2(q[:, 0], q[:, 2] - np.interp(q[:, 1], ys, zc)); r = np.hypot(q[:, 0], q[:, 2] - np.interp(q[:, 1], ys, zc))
    ai = ((ang + np.pi) / (2 * np.pi) * na).astype(int) % na; yi = np.clip(np.round((q[:, 1] - y0) / .012).astype(int), 0, len(ys) - 1)
    R = np.zeros((len(ys), na)); np.maximum.at(R, (yi, ai), r)
    for k in range(len(ys)):
        have = np.flatnonzero(R[k])
        if len(have) > 5: R[k] = np.interp(np.arange(na), have, R[k][have], period=na)
        else: R[k] = 0
    full = np.flatnonzero(R[:, 0])
    for i in range(na): R[:, i] = np.interp(np.arange(len(ys)), full, R[full, i])
    for k in range(len(ys) - 2, -1, -1): R[k] = np.maximum(R[k], R[k + 1] - fall * .012)
    th = (np.arange(na) + .5) / na * 2 * np.pi - np.pi
    for k in range(len(ys)):                # tight round the outline of the level, the way cloth bridges a hollow
        pts = np.c_[R[k] * np.sin(th), R[k] * np.cos(th)]; h = ConvexHull(pts)
        d = np.c_[np.sin(th), np.cos(th)] @ h.equations[:, :2].T
        R[k] = np.min(np.where(d > 1e-9, -h.equations[:, 2] / np.where(d > 1e-9, d, 1), np.inf), axis=1)
    R = gaussian_filter(R, soft, mode=('nearest', 'wrap')) + np.interp(ys, *ease)[:, None]
    fa = (ang + np.pi) / (2 * np.pi) * na - .5; a0 = np.floor(fa).astype(int); t = fa - a0; fy = np.clip((q[:, 1] - y0) / .012, 0, len(ys) - 1.001); k0 = fy.astype(int); u = fy - k0
    want = (R[k0, a0 % na] * (1 - t) + R[k0, (a0 + 1) % na] * t) * (1 - u) + (R[k0 + 1, a0 % na] * (1 - t) + R[k0 + 1, (a0 + 1) % na] * t) * u
    edge = np.clip((y1 - q[:, 1]) / .07, 0, 1); edge = edge * edge * (3 - 2 * edge); base = r + rim
    if foot: low = np.clip((q[:, 1] - y0) / foot, 0, 1); low = low * low * (3 - 2 * low); want = want * low + (r + .004) * (1 - low)
    nr = base * (1 - edge) + want * edge
    pos[take, 0] = np.sin(ang) * nr; pos[take, 2] = np.interp(q[:, 1], ys, zc) + np.cos(ang) * nr


jname = [names[j] for j in joints]; jindex = {n: i for i, n in enumerate(jname)}


def cloth_weights(ids, tri, rounds=10):     # which bones carry the cloth: the body's own, but none that only shape the bust, and evened out so that it bends without creases
    W = np.zeros((len(ids), len(joints))); np.add.at(W, (np.arange(len(ids))[:, None], JT[ids]), WT[ids])
    for i in np.flatnonzero(under('BM_L_Breast', 'BM_R_Breast', 'MH_Sternum') | np.isin(jname, ['BM_Cleavage'])):
        W[:, jindex['BM_Spine5']] += W[:, i] * .5; W[:, jindex['BM_RearSpine4']] += W[:, i] * .5; W[:, i] = 0
    e = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0); deg = np.bincount(e.ravel(), minlength=len(ids))[:, None]
    for _ in range(rounds): S = np.zeros_like(W); np.add.at(S, e[:, 0], W[e[:, 1]]); np.add.at(S, e[:, 1], W[e[:, 0]]); W = W * .5 + S / np.maximum(deg, 1) * .5
    top4 = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, top4, 1); return top4, w / w.sum(1, keepdims=True)


out = []                                    # (positions, normals, uv, joints, weights, material, triangles)

# the inmate suit (suit.py). The white tee and the clogs move with the bones alone; the orange top and trousers are hung by the page as cloth
WJ = np.zeros((len(P), len(joints))); np.add.at(WJ, (np.arange(len(P))[:, None], JT), WT)
for i in np.flatnonzero(under('BM_L_Breast', 'BM_R_Breast', 'MH_Sternum') | np.isin(jname, ['BM_Cleavage'])): WJ[:, jindex['BM_Spine5']] += WJ[:, i] * .5; WJ[:, jindex['BM_RearSpine4']] += WJ[:, i] * .5; WJ[:, i] = 0
PN = normals(P, T); q, tri, far = suit.tee(P, arm); out.append((q, normals(q, tri), np.c_[far * 4, np.full(len(q), .5)], *suit.ride(q, tri, P, PN, WJ, arm < .7, 8)[:2], TEE, tri))
q, tri, ids = suit.sleeves(P, T, PN, arm); out.append((q, normals(q, tri), np.full((len(q), 2), .9), JT[ids], WT[ids], TEE, tri))
q, tri = suit.clogs(P, arm); out.append((q, normals(q, tri), np.zeros((len(q), 2)), *suit.ride(q, tri, P, PN, WJ, P[:, 1] < -.90, 4)[:2], CLOG, tri))

ids, tri = piece(bare)
sk = P[ids].copy(); under_tee = (arm[ids] < .5)[:, None] * np.clip((np.hypot(sk[:, 0], sk[:, 2] + .008) - .078) / .015, 0, 1)[:, None]; sk -= normals(P, T)[ids] * under_tee * .014     # skin that the collar covers keeps well under it
neck = len(out); out.append((sk, normals(P, T)[ids], np.zeros((len(ids), 2)), JT[ids], WT[ids], SKIN, tri))
normals_of = lambda name: acc([p for p in J['meshes'] if p['name'] == name][0]['primitives'][0]['attributes']['NORMAL']).astype(float)
HEAD, EYES = mesh('head_0'), mesh('eyes_0')
head_normals = brows.welded_normals(HEAD['pos'], normals_of('head_0'))
# where the neck of the head meets the neck of the body, both take one direction, so that light runs over the join
from scipy.spatial import cKDTree
low = np.flatnonzero(HEAD['pos'][:, 1] < .47); q, nq, *rest = out[neck]; near, at_ = cKDTree(HEAD['pos'][low]).query(q, k=4); hn = head_normals[low].copy(); axis = HEAD['pos'][low] * [1, 0, 1] + [0, 0, .008]; hn *= np.sign((hn * axis).sum(1))[:, None]
w = 1 / (near + 1e-4); there = (hn[at_] * w[..., None]).sum(1); there /= np.linalg.norm(there, axis=1, keepdims=True); k = np.clip(1 - (near[:, 0] - .002) / .026, 0, 1)[:, None]; k = k * k * (3 - 2 * k); nq = nq * (1 - k) + there * k; out[neck] = (q, nq / np.linalg.norm(nq, axis=1, keepdims=True), *rest)
for m, nor, mat in ((HEAD, head_normals, FACE), (EYES, normals_of('eyes_0'), EYE)):
    out.append((m['pos'], nor, m['uv'], m['jt'], m['wt'], mat, m['tri']))

# ---------------------------------------------------------------- textures: only face and eyes; skin elsewhere is one colour taken at the neck


def texture(name):
    i = [k for k, im in enumerate(J['images']) if im.get('name') == name][0]; v = J['bufferViews'][J['images'][i]['bufferView']]
    return Image.open(io.BytesIO(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')


face = texture('face_alb'); head = HEAD; low_neck = head['pos'][:, 1] < .445
px = np.clip((head['uv'][low_neck] % 1 * (face.width - 1)).astype(int), 0, face.width - 1)
tone = np.median(np.asarray(face)[px[:, 1], px[:, 0]], 0) / 255
face, hair_info = brows.grow(face, HEAD, EYES, OUT)                             # eyebrows, lashes and wet lid edges: the model has none
wig = Wig(HEAD)                                                                   # her hair is the ponytail of web/hair/: hairfit.py seats it
finish_skin(face, texture('face_nm'), HEAD, head_normals, EYES, OUT, wig.cover)              # its colour, bumps, shade and shine: skin.py
brows.iris(texture('iris_alb')).save(OUT + '/her_iris.webp', quality=90, method=6)

# ---------------------------------------------------------------- one vertex buffer; joints renumbered to the ones in use
vtx = np.zeros(sum(len(o[0]) for o in out), [('p', '<f4', 3), ('n', 'i1', 4), ('u', '<u2', 2), ('j', '<u2', 4), ('w', 'u1', 4)])
index = []; at = 0
for pos, nor, uv, jt, wt, mat, tri in out:
    v = vtx[at:at + len(pos)]; v['p'] = pos; v['n'][:, :3] = np.round(np.clip(nor, -1, 1) * 127); v['n'][:, 3] = mat
    v['u'] = np.round((uv % 1) * 65535); v['j'] = jt; w = np.round(wt / wt.sum(1, keepdims=True) * 255).astype(int)
    w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1); v['w'] = w; index.append(tri + at); at += len(pos)
index = np.concatenate(index).astype('<u4')
# ---------------------------------------------------------------- movement: the skinning matrix of every used joint, FPS times a second


def local(i, over):
    q = J['nodes'][i]; t = over.get((i, 'translation'), q.get('translation', [0, 0, 0])); r = np.array(over.get((i, 'rotation'), q.get('rotation', [0, 0, 0, 1])), float)
    s = over.get((i, 'scale'), q.get('scale', [1, 1, 1])); x, y, z, w = r / np.linalg.norm(r)
    M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(s); M[:3, 3] = t
    return M




def sample(ending):                          # one movement's skinning matrices: frame, joint, 3 rows, 4
    found = [x for x in J['animations'] if x['name'].endswith(ending[0])]; assert len(found) == 1, (ending, len(found)); a = found[0]
    ch = [(c['target']['node'], c['target']['path'], acc(a['samplers'][c['sampler']]['input'])[:, 0], acc(a['samplers'][c['sampler']]['output'])) for c in a['channels']]
    length = max(t[-1] for _, _, t, _ in ch); frames = []
    for f in range(int(length * ending[1])):
        now = f / ending[1]; over = {}
        for node, path, t, v in ch:
            if len(t) == 1: over[(node, path)] = v[0]; continue
            k = min(max(np.searchsorted(t, now) - 1, 0), len(t) - 2); u = np.clip((now - t[k]) / (t[k + 1] - t[k]), 0, 1); b = v[k + 1]
            if path == 'rotation' and v[k] @ b < 0: b = -b
            over[(node, path)] = v[k] * (1 - u) + b * u
        G = {}

        def world(i):
            if i not in G: G[i] = world(parent[i]) @ local(i, over) if i in parent else local(i, over)
            return G[i]
        frames.append(np.array([(world(k) @ IBM[j])[:3] for j, k in enumerate(joints)]))
    return np.array(frames)


moves = [sample((end, fps)) for end, _, fps in CLIPS]

# bones that never move apart (the face, which no movement animates, goes with the head) become one; a bone nothing hangs on is left out
every = np.concatenate(moves).transpose(1, 0, 2, 3).reshape(len(joints), -1); heads = []; group = np.zeros(len(joints), int)
for j in range(len(joints)):
    near = [i for i, k in enumerate(heads) if np.abs(every[k, ::7] - every[j, ::7]).max() < .002 and np.abs(every[k] - every[j]).max() < .002]
    group[j] = near[0] if near else len(heads)
    if not near: heads.append(j)
number = {k: i for i, k in enumerate(joints)}


def above(g):                               # the group that carries this one: the first ancestor of its topmost bone that is not in it
    k = parent.get(joints[heads[g]])
    while k is not None and (k not in number or group[number[k]] == g): k = parent.get(k)
    return -1 if k is None else group[number[k]]


depth = lambda j: 0 if joints[j] not in parent else 1 + (depth(number[parent[joints[j]]]) if parent[joints[j]] in number else 0)
for g in range(len(heads)): heads[g] = min(np.flatnonzero(group == g), key=depth)
CONTROL = dict(pelvis='SKEL_Pelvis', spine='SKEL_Spine2', chest='SKEL_Spine4', neck='SKEL_Neck0', head='SKEL_Head', thighL='SKEL_L_Thigh', calfL='SKEL_L_Calf', footL='SKEL_L_Foot', thighR='SKEL_R_Thigh', calfR='SKEL_R_Calf', footR='SKEL_R_Foot', toeL='BM_L_Toe', toeR='BM_R_Toe')
cloth, cloth_tri, spots, bone = suit.pack(P, T, PN, WJ, arm)
need = set(np.unique(group[vtx['j'][vtx['w'] > 0]])) | set(np.unique(group[bone[cloth['w'] > 0]])) | {group[jindex[n]] for n in CONTROL.values()}
for g in list(need):
    while (g := above(g)) >= 0: need.add(g)
order = sorted(need, key=lambda g: depth(heads[g])); place = {g: i for i, g in enumerate(order)}; heads_of = [heads[g] for g in order]
up = [place[above(g)] if above(g) >= 0 else -1 for g in order]; assert all(u < i for i, u in enumerate(up))
at_bind = np.array([bind[jname[j]] for j in heads_of]); slot = np.array([place.get(g, 0) for g in group])
bones = {k: int(slot[jindex[n]]) for k, n in CONTROL.items()}
hair_info['joint'] = int(slot[jindex['BM_Head']])                      # brows and lashes ride the head
vtx['j'] = slot[vtx['j']] * (vtx['w'] > 0); moves = [m[:, heads_of] for m in moves]
assert len(up) < 256; cloth['j'] = slot[bone] * (cloth['w'] > 0); open(OUT + '/her_suit.bin', 'wb').write(cloth.tobytes() + cloth_tri.tobytes()); suit_info = dict(corners=len(cloth), spots=spots, index=int(cloth_tri.size), words=[round(float(v), 4) for v in save_words(OUT)])
fit_info = dict(wig.solid([(P, T, .002), (cloth['p'], cloth_tri.reshape(-1, 3), .003)], OUT), head=bones['head'], chest=bones['chest'])
open(OUT + '/her.bin', 'wb').write(vtx.tobytes() + index.tobytes())


def turns(m):                               # each bone's turn against the one that carries it, as a quaternion, and how far its joint has left its place
    n = len(m); full = np.zeros((n, len(up), 4, 4)); full[:, :, :3] = m; full[:, :, 3, 3] = 1; q = np.zeros((n, len(up), 4)); d = np.zeros((n, len(up), 3))
    for b, u in enumerate(up):
        L = full[:, b] if u < 0 else np.linalg.inv(full[:, u]) @ full[:, b]; R = L[:, :3, :3]; d[:, b] = R @ at_bind[b] + L[:, :3, 3] - at_bind[b]
        K = np.stack([np.stack([R[:, 0, 0] - R[:, 1, 1] - R[:, 2, 2], R[:, 1, 0] + R[:, 0, 1], R[:, 2, 0] + R[:, 0, 2], R[:, 2, 1] - R[:, 1, 2]], 1), np.stack([R[:, 1, 0] + R[:, 0, 1], R[:, 1, 1] - R[:, 0, 0] - R[:, 2, 2], R[:, 2, 1] + R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0]], 1),
                      np.stack([R[:, 2, 0] + R[:, 0, 2], R[:, 2, 1] + R[:, 1, 2], R[:, 2, 2] - R[:, 0, 0] - R[:, 1, 1], R[:, 1, 0] - R[:, 0, 1]], 1), np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1], R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2]], 1)], 1)
        q[:, b] = np.linalg.eigh(K)[1][:, :, -1]
        for f in range(1, n):
            if q[f, b] @ q[f - 1, b] < 0: q[f, b] *= -1
    return q, d


# the soles: heel, ball, tip and outermost end of each shoe, carried by the foot (left, right)
sh = vtx['n'][:, 3] == CLOG; hom = np.c_[vtx['p'][sh], np.ones(sh.sum())]; weight = (vtx['w'][sh] / 255)[..., None]
skinned = lambda frame: (np.einsum('nkij,nj->nki', frame[vtx['j'][sh]], hom) * weight).sum(1)


def sole(sign):                              # four points under a shoe
    v = vtx['p'][sh]; v = v[np.sign(v[:, 0]) == sign]; low = v[v[:, 1] < v[:, 1].min() + .02]; back, front = low[:, 2].min(), low[:, 2].max(); mid = bind['BM_L_Toe'][2]
    nose = lambda a: v[(v @ [0, -np.cos(a), np.sin(a)]).argmax()]; tip, end = nose(.75), nose(1.25)      # the nose turns up: where the shoe rolls off the floor, and where it stands when the heel is highest
    return [[round(float(low[np.abs(low[:, 2] - z) < .03, 0].mean()), 4), round(float(y), 4), round(float(z), 4)] for z, y in ((back + .012, v[:, 1].min()), ((mid + front) / 2, v[:, 1].min()), (tip[2], tip[1]))] + [[round(float(c), 4) for c in end]]


def pivot(frames, i):                        # the point near the front of a shoe that stays put while she stands on it, frame by frame
    return np.einsum('fij,j->fi', frames[:, bones['foot' + 'LR'[i]]], np.r_[SOLES[i][1], 1])


def pace(frames, fps):                       # how fast the floor goes by under her, in metres a second: the pivot of whichever shoe is flat on it
    left = vtx['p'][sh][:, 0] > 0; at = np.array([skinned(f) for f in frames]); found = []
    for i, foot in enumerate((left, ~left)):
        low = at[:, foot, 1].min(1); v = np.roll(pivot(frames, i), -1, 0) - pivot(frames, i); v = v[:, 2] * fps; ball = pivot(frames, i)[:, 1]; found += list(v[(low < np.percentile(low, 12) + .025) & (ball < np.percentile(ball, 12) + .02)][:])
    return float(np.median(found)) if found else 0.0


def ground_contact(frames, fps, speed):      # when each shoe stands: low for that shoe, and going with the floor
    left = vtx['p'][sh][:, 0] > 0; at = np.array([skinned(f) for f in frames]); said = np.zeros((2, len(frames)), bool)
    for i, foot in enumerate((left, ~left)):
        low = at[:, foot, 1].min(1); v = np.gradient(pivot(frames, i), axis=0) * fps
        said[i] = (low < np.percentile(low, 12) + .028) & (np.hypot(v[:, 0], v[:, 2] - speed) < max(.30, .45 * speed))
        for f in range(1, len(frames) - 1): said[i, f] = said[i, f] if said[i, f - 1] == said[i, f] or said[i, f + 1] == said[i, f] else said[i, f - 1]
    return said


SOLES = [sole(1), sole(-1)]
GOING = ('Walk', 'Jog', 'Slow walk', 'Fast walk', 'Buddy walk', 'Strut', 'Easy run', 'Run', 'Sprint'); table = []
for n, ((end, label, fps), m) in enumerate(zip(CLIPS, moves)):
    q, d = turns(m); name = f'her_{n:02d}.bin'; np.round(np.concatenate([q * 32767, np.clip(d * 65536, -32767, 32767)], 2)).astype('<i2').tofile(f'{OUT}/{name}')
    step = np.abs(np.diff(m, axis=0)).max((1, 2, 3)); seam = np.abs(m[0] - m[-1]).max()     # a movement that does not come round to where it began is melted over
    speed = pace(m, fps) if label in GOING else 0; down = ground_contact(m, fps, speed)
    lands = [f for f in range(len(m)) if down[0, f] and not down[0, f - 1]]                  # each landing of the left foot: one full stride to the next
    table.append(dict(name=label, file=name, frames=len(m), fps=fps, blend=.35 if seam > 1.5 * np.percentile(step, 95) else 0,
                      ground=round(float(np.percentile([skinned(f)[:, 1].min() for f in m], 20)), 4), pace=round(speed, 3), beats=lands if label in ('Slow walk', 'Walk', 'Fast walk', 'Jog', 'Run', 'Sprint') else [], down=''.join(str(int(a) + 2 * int(b)) for a, b in down.T)))
json.dump(dict(verts=len(vtx), index=int(index.size), joints=len(up), up=up, at=[round(float(v), 4) for v in at_bind.ravel()], bones=bones, soles=SOLES, hair=hair_info, suit=suit_info, fit=fit_info, core=CORE, clips=table, skin=[round(float(x), 3) for x in tone]),
          open(OUT + '/her.json', 'w'), separators=(',', ':'))
print('verts', len(vtx), 'triangles', len(index), 'bones', len(joints), '->', len(up), 'furthest a joint leaves its place %.3f m' % max(np.abs(turns(m)[1][:, 1:]).max() for m in moves[:4]))
for t in table: print(f"{t['name']:11s} frames {t['frames']:4d} @{t['fps']}  blend {t['blend']}  pace {t['pace']:.2f} m/s  beats {t['beats']}  down L {sum(c in '13' for c in t['down']) / len(t['down']):.0%} R {sum(c in '23' for c in t['down']) / len(t['down']):.0%}  {os.path.getsize(OUT + '/' + t['file']) // 1024} KB")
