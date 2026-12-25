# Her skin, after close-ups of the game: what the page needs to light it like skin.
#   her_face.webp    its colour, with the uneven red and brown under real skin, darker pores and a few faint freckles added to the model's own
#   her_relief.webp  four grey pictures in one: the model's bump map (left-right, up-down), how open to the room each place is (sockets, nostrils, under the jaw, every pore), how oily it is
#   her_pores.webp   a small repeating patch of pores and fine crossing lines, for when the camera is a hand's breadth away
import ctypes, os, subprocess, tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); SIZE, SKY = 2048, 1024
PORES = 1.0                                 # how much deeper than in the model's bump map: the game's close-ups show them from further off


def tools():
    so = os.path.join(tempfile.mkdtemp(), 'skin.so'); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', os.path.join(HERE, 'skin.c'), '-o', so, '-lm'], check=True); return ctypes.CDLL(so)


F, I = (lambda a: np.ascontiguousarray(a, np.float32)), (lambda a: np.ascontiguousarray(a, np.int32)); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def unwrap(C, head, nor, size):
    pos, n, full = np.zeros((size, size, 3), np.float32), np.zeros((size, size, 3), np.float32), np.zeros((size, size), np.uint8); P, N, U, T = F(head['pos']), F(nor), F(head['uv'] % 1), I(head['tri'])
    C.unwrap(ptr(P), ptr(N), ptr(U), ptr(T), len(T), size, ptr(pos), ptr(n), ptr(full)); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); return pos, n, full


def noise(p, cell, seed):                    # smooth noise in the space of the head, so that it runs on across the seams of the texture
    q = p / cell; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2]); k = i + o; h = (k[..., 0] * 73856093 ^ k[..., 1] * 19349663 ^ k[..., 2] * 83492791 ^ seed * 2654435) & 0xffffffff; h = (h ^ h >> 13) * 1274126177 & 0xffffffff; h = (h ^ h >> 16) & 0xffff
        out = out + np.prod(np.where(o, f, 1 - f), -1) * (h / 32767.5 - 1)
    return out


def spot(p, x, y, z, r, both=True):          # a soft round area on the head, on both sides of the face
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]) if both else q[..., 0]; return np.exp(-.5 * (((q - np.array([x, y, z], np.float32)) / np.array(r, np.float32)) ** 2).sum(-1))


def pores(size=512, mm=11.0):                # the repeating patch: round pits of uneven size and depth, joined by a net of fine lines
    g = np.random.default_rng(5); pts = []; tries = 0
    while len(pts) < 330 and tries < 60000:
        q = g.random(2); tries += 1
        if all(np.hypot(*((q - p + .5) % 1 - .5)) > .030 for p in pts): pts.append(q)
    pts = np.array(pts); deep = g.uniform(.35, 1, len(pts)); wide = g.uniform(.0050, .0088, len(pts)); tiled = np.vstack([pts + [a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)]); at = np.tile(np.arange(len(pts)), 9)
    yy, xx = np.mgrid[0:size, 0:size]; q = np.c_[(xx.ravel() + .5) / size, (yy.ravel() + .5) / size]; d, k = cKDTree(tiled).query(q, k=3); h = 0
    for j in range(2): h = h - deep[at[k[:, j]]] * np.exp(-.5 * (d[:, j] / wide[at[k[:, j]]]) ** 2)
    net = np.exp(-((d[:, 1] - d[:, 0]) / .0055) ** 2) * .17 + np.exp(-((d[:, 2] - d[:, 0]) / .006) ** 2) * .10; h = (h - net).reshape(size, size)
    grain = np.random.default_rng(6).normal(0, 1, (size, size)); h += .5 * gaussian_filter(grain, 1.6, mode='wrap') * .55 + gaussian_filter(grain, 6, mode='wrap') * 1.1; h = gaussian_filter(h, .7, mode='wrap')
    return np.clip(165 + h * 92, 0, 255).astype(np.uint8)


def finish(face, bump, head, nor, eyes, out, cover):
    C = tools(); pos, n, full = unwrap(C, head, nor, SKY); dots = SKY * SKY; sky = np.zeros(dots, np.float32)
    Q = F(np.vstack([head['pos'], eyes['pos']])); T = I(np.vstack([head['tri'], eyes['tri'] + len(head['pos'])])); C.open_sky(ptr(Q), ptr(T), len(T), len(Q), ptr(pos), ptr(n), ptr(full), dots, 320, 640, ptr(sky)); sky = sky.reshape(SKY, SKY)
    w = (full > 0).astype(float); soft = lambda a, s: gaussian_filter(a * w, s) / np.maximum(gaussian_filter(w, s), 1e-4); sky = np.where(full > 0, soft(sky, 1.6), soft(sky, 6))
    # the bump map: its fine part made deeper, and the height it stands for, whose pits are the pores and folds
    b = np.asarray(bump.resize((SKY, SKY), Image.LANCZOS)).astype(float)[..., :2] - 127.5; low = np.stack([gaussian_filter(b[..., k], 5) for k in (0, 1)], -1); b = low + (b - low) * PORES
    fy, fx = np.meshgrid(np.fft.fftfreq(SKY), np.fft.fftfreq(SKY), indexing='ij'); k2 = (fx ** 2 + fy ** 2); k2[0, 0] = 1; gx, gy = np.fft.fft2(-b[..., 0] / 127.5), np.fft.fft2(b[..., 1] / 127.5); height = np.real(np.fft.ifft2((gx * fx + gy * fy) / (2j * np.pi * k2)))
    pit = np.tanh(-(height - gaussian_filter(height, 5)) / .9); pit *= 1 - .65 * np.clip((.505 - pos[..., 1]) / .02, 0, 1); cavity = np.clip(1 - .55 * np.maximum(pit, 0), .3, 1)   # calmer on the neck
    # where skin is oily: nose, middle of the forehead, eyelids, the tops of the cheeks, lips, and wet at the inner corners of the eyes
    lips = np.zeros((SKY, SKY)); a = np.asarray(face.resize((SKY, SKY), Image.BOX)).astype(float); red = (a[..., 0] - a[..., 1]) - (a[..., 1] - a[..., 2]) * .55; around = spot(pos, 0, .525, .115, (.030, .013, .03), False); lips = np.clip((red - 32) / 12, 0, 1) * (around > .12); lips = gaussian_filter(lips, 1.5)
    oil = .30 + .34 * spot(pos, 0, .565, .135, (.013, .022, .03), False) + .16 * spot(pos, 0, .645, .115, (.028, .020, .03), False) + .15 * spot(pos, .043, .578, .095, (.014, .009, .03)) + .03 * spot(pos, .031, .612, .100, (.014, .006, .02)) + .10 * spot(pos, 0, .487, .110, (.013, .008, .02), False) + .16 * lips + .55 * spot(pos, .0185, .5995, .095, (.0022, .0018, .02)); oil += .05 * noise(pos, .006, 3) + .05 * noise(pos, .0025, 4)
    grey = lambda v: np.clip(v, 0, 255).astype(np.uint8); Image.fromarray(np.vstack([np.hstack([grey(b[..., 0] + 127.5), grey(b[..., 1] + 127.5)]), np.hstack([grey(sky * cavity * 255), grey(oil * 255)])])).convert('RGB').save(out + '/her_relief.webp', quality=88, method=6)
    # the colour: blood and pigment are uneven, in patches from a few millimetres to a few centimetres; pores and folds are darker and redder
    pos2, _, _ = unwrap(C, head, nor, SIZE); T = np.asarray(face.resize((SIZE, SIZE), Image.LANCZOS)).astype(float); big = lambda v: np.asarray(Image.fromarray(v.astype(np.float32)).resize((SIZE, SIZE), Image.BICUBIC))
    flush = .85 * spot(pos2, .047, .562, .085, (.017, .015, .04)) + .55 * spot(pos2, 0, .562, .135, (.014, .012, .03), False) + .35 * spot(pos2, .016, .553, .115, (.006, .008, .02)) + .75 * spot(pos2, .078, .575, .0, (.012, .032, .03)) + .30 * spot(pos2, 0, .483, .11, (.014, .010, .03), False) + .20 * spot(pos2, 0, .640, .11, (.03, .015, .03), False)
    blood = flush * (.8 + .45 * noise(pos2, .005, 7)) + .24 * noise(pos2, .011, 8) + .18 * noise(pos2, .0042, 9) + .16 * noise(pos2, .0017, 10); pigment = .5 * noise(pos2, .017, 11) + .20 * noise(pos2, .006, 12) + .18 * noise(pos2, .0013, 13); keep = (1 - big(lips) * .7)[..., None]
    # the model's own colour drifts to green round the mouth and to pink on the cheeks: over patches wider than a thumb it is brought most of the way back to one skin tone
    on_ = (big(w.astype(float)) > .5) * (big(lips) < .15); lum = lambda a: a @ np.array([.3, .59, .11]); wide = np.stack([gaussian_filter(T[..., k] * on_, 34) for k in range(3)], -1) / np.maximum(gaussian_filter(on_.astype(float), 34), 1e-3)[..., None]
    here = on_ & (pos2[..., 1] > .48) & (pos2[..., 2] > .02); tone = np.median(T[here], 0); even = tone / lum(tone) * lum(wide)[..., None] / np.maximum(wide, 1); T *= 1 + (even - 1) * .72 * keep * on_[..., None]
    T *= 1 + keep * (blood[..., None] * np.array([.030, -.082, -.066]) + pigment[..., None] * np.array([-.044, -.062, -.078]))
    # the hollow round the eyes: plum brown on the lid up to the brow, a little violet under the inner corner, soft at its edge, as in every close-up of her
    lid = spot(pos2, .0315, .6095, .095, (.0150, .0085, .03)); bag = spot(pos2, .0225, .5905, .100, (.0095, .0050, .03)); T *= 1 - on_[..., None] * (np.clip(lid * 1.15, 0, 1)[..., None] * np.array([.17, .27, .23]) + bag[..., None] * np.array([.10, .16, .10]))
    L_ = np.clip(big(lips), 0, 1)[..., None]; T *= 1 - L_ * np.array([.10, .27, .24])                    # fuller blood in the lips than in the model's own colour, as in every picture of her
    p2 = big(np.maximum(pit, 0))[..., None]; T *= 1 - p2 * np.array([.15, .24, .26])
    g = np.random.default_rng(21); on = np.argwhere((spot(pos2, .036, .572, .10, (.020, .010, .03)) + spot(pos2, 0, .575, .13, (.012, .010, .03), False)) > .35); marks = np.zeros((SIZE, SIZE))
    for y, x in on[g.choice(len(on), 46, replace=False)]: r = g.uniform(.9, 2.0); yy, xx = np.mgrid[-8:9, -8:9]; s = marks[y - 8:y + 9, x - 8:x + 9]; np.maximum(s, g.uniform(.15, .5) * np.exp(-.5 * (xx ** 2 + yy ** 2) / r ** 2), out=s)
    T *= 1 - marks[..., None] * np.array([.17, .25, .28]); scalp = cover(pos2); scalp = np.clip(scalp + scalp * (1 - scalp) * 1.6 * noise(pos2, .0009, 31), 0, 1); T += (np.array([46., 33., 26.]) - T) * np.clip(scalp, 0, 1)[..., None] * .90        # under the hair: the dark of its roots
    Image.fromarray(np.clip(T, 0, 255).astype(np.uint8)).save(out + '/her_face.webp', quality=88, method=6)
    Image.fromarray(pores()).convert('RGB').save(out + '/her_pores.webp', quality=84, method=6); print('skin: sky', sky[full > 0].mean().round(2), 'pit', np.abs(pit).mean().round(3), 'lips', lips.mean().round(4), {f: os.path.getsize(f'{out}/{f}') // 1024 for f in ('her_face.webp', 'her_relief.webp', 'her_pores.webp')}, 'KB')
