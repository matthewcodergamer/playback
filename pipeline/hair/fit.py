"""Fits the movement of the hair to the recording.

    python3 pipeline/hair/fit.py            how close the settings in use are now
    python3 pipeline/hair/fit.py 500        tries 500 variations (about 4 minutes) and prints the best, ready to paste

Needs numpy and gcc. The settings are DEFAULTS and GAIT in web/lab/hairsim.js. Always look at the page afterwards: a small number is not yet a good picture.
"""
import json, os, re, subprocess, sys, tempfile; import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(HERE, '../../web/lab/')
J = json.load(open(LAB + 'w3d/hair.json')); raw = open(LAB + 'w3d/hair.bin', 'rb').read(); R = json.load(open(os.path.join(HERE, 'hallway.json')))
NG, MG, n = J['guides'], J['joints'], J['grid']['n']; tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'in.bin'), 'wb') as f:
    f.write(np.array([NG, MG, *n, len(R['head']), len(R['body']), len(R['tail'])], '<i4').tobytes()); f.write(np.array(J['grid']['lo'] + J['grid']['hi'] + [J['grid']['k']], '<f4').tobytes()); f.write(raw[J['off'][3]:J['off'][3] + NG * MG * 12])
    f.write(np.array(R['head'], '<f4').tobytes() + np.array(R['body'], '<f4').tobytes() + np.array([[99 if v is None else v for v in r] for r in R['tail']], '<f4').tobytes()); f.write(raw[J['off'][4]:J['off'][4] + 2 * n[0] * n[1] * n[2]])
subprocess.run(['gcc', '-w', '-O3', '-march=native', '-ffast-math', '-fno-finite-math-only', '-o', os.path.join(tmp, 'fit'), os.path.join(HERE, 'fit.c'), '-lm'], check=True)
src = open(LAB + 'hairsim.js').read(); grab = lambda name: {k: float(v) for k, v in re.findall(r'(\w+): (-?[\d.]+)', re.search(name + r' = \{(.*?)\}', src).group(1))}
use, gait = grab('DEFAULTS'), grab('GAIT'); start = [f'{k}={v}' for k, v in use.items() if k != 'iters'] + [f"{'pz' if k == 'neck' else k}={v}" for k, v in gait.items()] + ['shz=0']
out = subprocess.run([os.path.join(tmp, 'fit'), sys.argv[1] if len(sys.argv) > 1 else '0', sys.argv[2] if len(sys.argv) > 2 else '5', *start], cwd=tmp, env={**os.environ, 'SHOW': '4'}, capture_output=True, text=True).stdout; print(out)
b = dict(x.split('=') for x in out.splitlines()[0].split()[2:]); print('DEFAULTS:', ', '.join(f'{k}: {b[k]}' for k in use if k in b)); print('GAIT:', ', '.join(f"{k}: {b['pz' if k == 'neck' else k]}" for k in gait))
