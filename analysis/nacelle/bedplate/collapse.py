#!/usr/bin/env python
"""Does the published elbow give way, or does it only yield on the surface? Shells with yielding steel and large movement, load raised in steps.
  python analysis/nacelle/bedplate/collapse.py [--yield_ 485] [--what rest|gust] [--top 4]
Takes the mesh of elbow.py (run it first with the same --nt --ns), gives the steel a flat yield that rises by a tenth at the far end, three layers through the wall with two points each. The last load that still finds balance is the lower bound of the collapse load."""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ap = argparse.ArgumentParser(); ap.add_argument('--yield_', type=float, default=485.); ap.add_argument('--what', default='rest'); ap.add_argument('--top', type=float, default=4.); ap.add_argument('--nt', type=int, default=32); ap.add_argument('--ns', type=int, default=18); ap.add_argument('--save', action='store_true'); A = ap.parse_args()
SRC = Path(f'/tmp/elbow/published_{A.nt}_{A.ns}_50_0.1_1_0'); W = Path(f'/tmp/elbow/collapse_{A.what}_{A.yield_:g}_{A.nt}'); W.mkdir(parents=True, exist_ok=True)
(SRC / 'b.inp').exists() or subprocess.run([sys.executable, HERE / 'elbow.py', '--case', 'published', '--nt', str(A.nt), '--ns', str(A.ns)], check=True, capture_output=True); s = (SRC / 'b.inp').read_text(); head, *steps = s.split('*STEP\n')
sy = A.yield_; layers = 3; head = head.replace('*ELASTIC\n205000.0,0.3', f'*ELASTIC\n205000.0,0.3\n*PLASTIC\n{sy},0\n{sy * 1.1:.1f},{sy * .1 / 205:.4f}')
head = re.sub(r'\*SHELL SECTION, ELSET=(\S+), MATERIAL=(\S+)\n(\S+)\n', lambda m_: f'*SHELL SECTION, ELSET={m_[1]}, COMPOSITE\n' + ''.join(f'{float(m_[3]) / layers:.5g},,{m_[2]}\n' for _ in range(layers)), head)
def loads(k): c = steps[k].split('*CLOAD, OP=NEW\n')[1].split('*NODE FILE')[0].strip().splitlines(); return {tuple(map(int, l.split(',')[:2])): float(l.split(',')[2]) for l in c}
sys.path.insert(0, str(HERE)); import common as K; ROOT = HERE.parents[2]; D = json.loads((ROOT / 'build/derived.json').read_text()); co = K.combos(D); fac = co['dead'] if A.what == 'rest' else co['gust 25 m/s, nose down']
tot = {}
for k in range(5):
    if fac[k]:
        for a, b in loads(k).items(): tot[a] = tot.get(a, 0) + fac[k] * b
els = re.findall(r'\*ELEMENT, TYPE=S8R, ELSET=(\S+)', head); cl = [l for l in re.findall(r'\*ELEMENT, TYPE=S8R, ELSET=F1\n([\s\S]*?)\*SHELL', head)]; tip = sorted({a[0] for a in tot})
(W / 'b.inp').write_text(head + '*NSET, NSET=TIP\n' + ''.join(f'{i}\n' for i in tip) + '*STEP, NLGEOM, INC=60\n*STATIC\n0.1,1.,0.005,0.1\n*DLOAD\n' + ''.join(f'{e},GRAV,{9810 * fac[0] * A.top},0,0,-1\n' for e in els) + '*CLOAD\n' + ''.join(f'{a},{b},{v * A.top:.6g}\n' for (a, b), v in tot.items()) + '*NODE PRINT, NSET=TIP\nU\n*END STEP\n')
t0 = time.time()
try: r = subprocess.run(['ccx', 'b'], cwd=W, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'), capture_output=True, text=True, timeout=900).stdout
except subprocess.TimeoutExpired as e: r = 'stopped after 900 s'
pts = []; cur = None
for l in (W / 'b.dat').read_text().splitlines():
    if 'time' in l: cur = float(l.split()[-1]); pts.append([cur * A.top, []])
    elif cur is not None and len(l.split()) == 4 and l.split()[0].isdigit(): pts[-1][1].append(float(l.split()[3]))
curve = [(round(a, 3), round(-float(np.mean(z)), 1)) for a, z in pts if z]; k0 = curve[0][1] / curve[0][0]; twice = next((a for a, d in curve if d > 2 * k0 * a), None)
rec = dict(what=A.what, yield_MPa=sy, layers=layers, nt=A.nt, ns=A.ns, load_factor_and_flange_drop_mm=curve, last_load_factor_that_held=curve[-1][0], drop_twice_the_elastic_at=twice, reached_top=abs(curve[-1][0] - A.top) < 1e-6, s=round(time.time() - t0)); print(json.dumps(rec)); [f.unlink() for f in W.glob('b.*') if f.suffix not in ('.inp', '.dat', '.sta')]
if A.save: (HERE / 'collapse_runs.jsonl').open('a').write(json.dumps(rec) + '\n')
