# corner.py: the corner at her window as the recordings show it, on the new room. The new bricks and boards are clean but came out much darker there than in the clips, and the window's
# edge had blocks in it. The first page (commit 3ba6647) has the right light there: its colours go onto the window's own boards, and its brightness and red glow, seen from the same
# places on both pages, go onto the new walls in broad strokes, so that their clean bricks stay.
#   python3 corner.py        reads and writes web/lab/w3d/sheet0.webp and sheet1.webp; run once after pack4.py; needs Playwright
import base64, io, json, os, socket, subprocess, sys, tempfile, time
import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '../../..'); W3D = os.path.join(REPO, 'web/lab/w3d'); OLD = '3ba6647'; rng = np.random.default_rng(1)
new = lambda f: open(os.path.join(W3D, f), 'rb').read()
old = lambda f, rev=OLD: subprocess.run(['git', '-C', REPO, 'show', '%s:web/lab/w3d/%s' % (rev, f)], capture_output=True, check=True).stdout


def mesh(raw, C, size):
    n = C['verts']; v = np.frombuffer(raw, np.uint8, n * 16).reshape(-1, 16); q = v[:, :8].copy().view('<u2') / 65535.; I = np.frombuffer(raw, '<u4', C['index'], n * 16).reshape(-1, 3); lo, hi = np.array(C['lo']), np.array(C['hi'])
    return (lo + q[:, :3] * (hi - lo))[I], np.rint(q[:, 3] * 32).astype(int)[I[:, 0]], (v[:, 8:11].copy().view('i1') / 127.)[I[:, 0]], (v[:, 12:16].copy().view('<u2') / 65535. * size)[I]


def undo(c):                                                       # what the page's last pass does to a colour, backwards, and its 1.25
    m = c.copy()
    for _ in range(40):
        y = np.maximum(m @ [.3, .59, .11], 1e-3)[..., None]; m = np.maximum(m + .8 * (c - (.4 * m * (1.09 - .035 * (1 - np.exp(-y / .04)) / y) + .6 * (1.09 * m - .035 * (1 - np.exp(-m / .04))))), 0)
    return m / 1.25


def save(i, a): Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)).save(W3D + '/sheet%d.webp' % i, quality=92, method=4)


def see(web, cams, w=960, h=540):                                  # the page without her, from these places (x, y, z, yaw, pitch): picture, camera axes, place, opening
    from playwright.sync_api import sync_playwright
    out = []; q = socket.socket(); q.bind(('', 0)); port = q.getsockname()[1]; q.close(); srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '-d', web], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = b.new_page(viewport=dict(width=w, height=h)); pg.goto('http://127.0.0.1:%d/lab/window3d.html?shot&hair=0' % port); pg.wait_for_selector('body[data-ready]', timeout=150000)
            for x, y, z, yaw, pitch in cams:
                u = pg.evaluate("""async([x,y,z,yaw,pitch])=>{const L=__lab,o={time:0,free:true,c:[x,y,z],yaw,pitch};L.on.figure=false;for(let i=0;i<3;i++){L.still(o);await new Promise(r=>setTimeout(r,300));}L.still(o);return document.querySelector('#view').toDataURL('image/png')}""", [x, y, z, yaw, pitch]); im = np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')) / 255.
                a, e = np.radians(yaw), np.radians(pitch); F = np.array([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)]); r = np.array([np.cos(a), 0, np.sin(a)]); f = 1 / np.tan(np.radians(24.5)); out.append((im, np.stack([r, np.cross(r, F), F]), np.array([x, y, z]), (f / (w / h), f)))
            b.close()
    finally: srv.kill()
    return out


def main():
    J = json.loads(new('scene.json')); T, code, N, U = mesh(new('cell.bin'), J['cell'], 4096); O, _, ON, OU = mesh(old('cell.bin'), json.loads(old('scene.json'))['cell'], 4096); A = np.asarray(Image.open(io.BytesIO(old('atlas.webp'))).convert('RGB')) / 255.
    sheet = [np.asarray(Image.open(io.BytesIO(old('sheet%d.webp' % i, 'c80a17e'))).convert('RGB')).astype(np.float32) / 255. for i in (0, 1)]
    box = lambda P, a, b: ((P > np.array(a)) & (P < np.array(b))).all(-1)
    # a cloud of coloured points over the first model near the window
    near = (O.min(1) < [6, 15, 13]).all(-1) & (O.max(1) > [-17.4, -16.5, -1.3]).all(-1); To, No, Uo = O[near], ON[near], OU[near]; area = np.linalg.norm(np.cross(To[:, 1] - To[:, 0], To[:, 2] - To[:, 0]), axis=1) / 2; k = rng.choice(len(To), 1600000, p=area / area.sum()); a, b = rng.random((2, len(k), 1)); f = a + b > 1; a, b = np.where(f, 1 - a, a), np.where(f, 1 - b, b); at = lambda V: V[k, 0] + (V[k, 1] - V[k, 0]) * a + (V[k, 2] - V[k, 0]) * b
    P, Q, uv = at(To), No[k], np.clip(at(Uo), 0, 4095).astype(int); col = undo(A[uv[:, 1], uv[:, 0]])
    # 1. the boards round the window: every dot takes the colour of the nearest place on the first model that faces the same way
    tree = cKDTree(np.c_[P, Q * 1.1]); mid = T.mean(1); mine = np.flatnonzero(box(mid, (-4.95, -5.7, -1), (4.9, 5.6, 1.7)) & np.isin(code >> 1, (0, 3))); print('boards: %d triangles' % len(mine)); xyz = [np.zeros((4096, 4096, 3), np.float32) for _ in sheet]; nor = [np.zeros((4096, 4096, 3), np.float32) for _ in sheet]; hit = [np.zeros((4096, 4096), bool) for _ in sheet]
    for t in mine:
        s, e = code[t] & 1, U[t] - .5; x0, y0 = np.maximum(np.floor(e.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(e.max(0)).astype(int) + 2, 4096); Y, X = np.mgrid[y0:y1, x0:x1]; d = (e[1, 0] - e[0, 0]) * (e[2, 1] - e[0, 1]) - (e[2, 0] - e[0, 0]) * (e[1, 1] - e[0, 1])
        if abs(d) < 1e-6: continue
        b = ((X - e[0, 0]) * (e[2, 1] - e[0, 1]) - (e[2, 0] - e[0, 0]) * (Y - e[0, 1])) / d; c = ((e[1, 0] - e[0, 0]) * (Y - e[0, 1]) - (X - e[0, 0]) * (e[1, 1] - e[0, 1])) / d; r = 1.5 * max(np.ptp(e[:, 0]) + np.ptp(e[:, 1]), 1) / abs(d); ok = (b > -r) & (c > -r) & (b + c < 1 + r); w = np.stack([1 - b - c, b, c], -1)[ok]; xyz[s][Y[ok], X[ok]] = w @ T[t]; nor[s][Y[ok], X[ok]] = N[t]; hit[s][Y[ok], X[ok]] = True
    for s in (0, 1):
        yx = np.argwhere(hit[s]); p, n = xyz[s][hit[s]], nor[s][hit[s]]; d, i = tree.query(np.c_[p, n * 1.1], k=6, workers=2); w = 1 / (d + .02) ** 2; c = (col[i] * w[..., None]).sum(1) / w.sum(1)[:, None]; sheet[s][yx[:, 0], yx[:, 1]] = c; print('sheet', s, 'dots', len(yx), 'how far', np.median(d[:, 0]).round(3), np.percentile(d[:, 0], 95).round(3))
        save(s, sheet[s])

    # 2. the walls: what the first page shows against what this one shows, from the same places
    d = tempfile.mkdtemp(); subprocess.run(['git', '-C', REPO, 'worktree', 'add', '-f', '-q', '--detach', d, OLD], check=True)
    ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    front = [(-11.5, 0, 12, 0, 0), (-8.5, -3, 12, 0, -4), (-12, -8, 12, 0, -8), (-3, -9, 11, 0, -8), (-1, -10, 12, 0, -8)]; side = [(-7, 0, 8, -90, 0), (-7, -7, 9, -90, -6), (-6, 1, 5, -80, 0)]
    try:
        for step in range(2):
            A, B = see(os.path.join(d, 'web'), front + side), see(os.path.join(REPO, 'web'), front + side)
            for n, look, ulo, uhi, vlo, vhi, fade in ((4, range(0, 5), -17.2, 5.6, -16.2, 14.4, lambda u, v: 1 - ss(2.6, 4.4, u)), (0, range(5, 8), .4, 14., -16.2, 14.4, lambda u, v: 1 - ss(8., 13., u))):
                h = .4; us, vs = np.arange(ulo, uhi, h), np.arange(vlo, vhi, h); num, den = np.zeros((len(vs), len(us), 3), np.float32), np.zeros((len(vs), len(us)), np.float32); U_, V_ = np.meshgrid(us, vs); ok = (V_ < 4.4) & ((U_ < -5.9) | (V_ < -6.6)) & (U_ < 3) & ((U_ > -16.6) if n else (U_ > 1.) & (U_ < 11.5))
                for k in look:
                    (ia, R, c, P0), (ib, *_) = A[k], B[k]; W = np.stack([U_, V_, np.full(U_.shape, .4)] if n else [np.full(U_.shape, -17.25), V_, U_], -1) - c; q = W @ R.T; z = np.maximum(q[..., 2], .1); x, y = (q[..., 0] / z * P0[0] * .5 + .5) * ia.shape[1], (.5 - q[..., 1] / z * P0[1] * .5) * ia.shape[0]; r = np.hypot(x / ia.shape[1] * 2 - 1, y / ia.shape[0] * 2 - 1); w = np.where(ok & (q[..., 2] > 1) & (r < .95), 1.05 - r, 0).astype(np.float32)
                    f = [cv2.remap(cv2.GaussianBlur(undo(i).astype(np.float32), (0, 0), 7), x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR) for i in (ia, ib)]; num += np.log(np.maximum(f[0], .012) / np.maximum(f[1], .012)) * w[..., None]; den += w
                w = (den > 0).astype(np.float32); g = num / np.maximum(den, 1e-4)[..., None]; near, far = [(cv2.GaussianBlur(g * w[..., None], (0, 0), s / h), cv2.GaussianBlur(w, (0, 0), s / h)) for s in (.7, 4.)]; t = np.clip(near[1] / .3, 0, 1)[..., None]; g = near[0] / np.maximum(near[1], 1e-3)[..., None] * t + far[0] / np.maximum(far[1], 1e-3)[..., None] * (1 - t)
                u0, v1, S, ox, oy = J['walls'][n]; x0, x1, y0, y1 = [int(round(q)) for q in (ox + (ulo - u0) * S, ox + (uhi - u0) * S, oy + (v1 - vhi) * S, oy + (v1 - vlo) * S)]; H, L = y1 - y0, x1 - x0; g = np.exp(cv2.resize(g[::-1], (L, H), interpolation=cv2.INTER_CUBIC)); Y, X = np.mgrid[0:H, 0:L]; vv, uu = vhi - (Y + .5) / S, ulo + (X + .5) / S
                k = (fade(uu, vv) * (1 - .55 * ss(5., 13., vv)))[..., None]; p = sheet[1][y0:y1, x0:x1]; print('wall', n, 'x', np.round(g.mean((0, 1)), 2), 'left', np.round(np.abs(np.log(g)).mean(), 3)); sheet[1][y0:y1, x0:x1] = np.clip(p * g ** k, 0, 1)
            save(1, sheet[1])
    finally: subprocess.run(['git', '-C', REPO, 'worktree', 'remove', '--force', d])


if __name__ == '__main__': main()
