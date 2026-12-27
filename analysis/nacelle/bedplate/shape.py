#!/usr/bin/env python
"""Packs elbow.py runs into cad/nacelle/bedplate_shape.json, so that a page can bend the elbow with the live load.
  python analysis/nacelle/bedplate/shape.py            solves five elbows (about a minute) and writes the file"""
import json, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; T = Path('/tmp/shape'); T.mkdir(exist_ok=True); NS, NT = 30, 48
RUNS = {'ours': ['ours'], 'ours_x0.6': ['ours', '--scale', '.6'], 'ours_at_50_mm': ['ours', '--thin', '50'], 'published_50_mm': ['published'], 'published_with_three_rings': ['rings3']}
SAY = {'ours': 'our casting, drawn wall, without door, flanges and foot fillet', 'ours_x0.6': 'our casting with 0.6 of the wall', 'ours_at_50_mm': 'our casting pressed to 50 mm all over', 'published_50_mm': 'the bedplate of the reference, steel, 50 mm, its own shape and its own masses', 'published_with_three_rings': 'the same with three ring frames 350 mm deep and 50 mm thick inside, not in the reference, solved to show what rings do'}
def go(k): r = subprocess.run([sys.executable, HERE / 'elbow.py', '--case', *RUNS[k], '--ns', str(NS), '--nt', str(NT), '--grid', T / f'{k}.npz'], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')); assert r.returncode == 0, r.stderr[-800:]
if '--pack' not in sys.argv: list(ThreadPoolExecutor(3).map(go, RUNS))
f1 = lambda a, n=0: [int(round(x)) if n == 0 else round(float(x), n) for x in np.asarray(a).ravel()]; UNIT = ('weight', 'thrust', 'tilt', 'yaw', 'torque'); out = {}
for k in RUNS:
    z = np.load(T / f'{k}.npz'); st = slice(None, None, 2); th = slice(None, None, 2); rec = json.loads(str(z['rec'])); mv = z['move'][:, st, th]; e = dict(says=SAY[k], solved=True, mass_t=rec['tube_mass_t'] + rec['stiffener_mass_t'], hanging_mass_t=rec['hanging_mass_t'], peak_at_rest_MPa=rec['dead_peak_MPa'], beam_there_MPa=rec['beam_there_MPa'], stations=[dict(c=f1(a), out=f1(b, 4), r=round(float(r)), wall=round(float(w))) for a, b, r, w in zip(z['centre'][st][:, [0, 2]], z['out'][st][:, [0, 2]], z['radius'][st], z['wall'][st])], move={})
    for u, m in zip(UNIT, mv): s = float(np.abs(m).max()) / 999; e['move'][u] = dict(mm_per_step=float(f'{s:.4g}'), xyz=f1(m / s))
    e['von_mises_dead_MPa'] = f1(z['dead'][st, th]); e['von_mises_rated_MPa'] = f1(z['rated'][st, th]); out[k] = e
sys.path.insert(0, str(HERE)); import common as K; D = json.loads((ROOT / 'build/derived.json').read_text()); r = K.combos(D)['rated']
doc = dict(about='Bedplate elbow, middle of the wall, moved by five unit loads. All five elbows are solved in CalculiX (8 node shells, linear, 48 by 30 elements), none is interpolated; the grid is every second row of nodes. Script: analysis/nacelle/bedplate/shape.py; page: analysis/nacelle/bedplate_mass.md',
           frame='mm, tower top frame of the nacelle: x downwind, y to the left seen from upwind, z up. The published elbow has its foot centre at 0,0,0. Shaft of ours is tilted 6 degrees, the published one is level at its nose',
           grid='16 stations from foot (0) to nose (15), 13 angles from 0 to 180 degrees in steps of 15. Angle 0 is the outside of the bend, 90 is +y, 180 the inside. Point = (c[0], 0, c[1]) + r (cos a (out[0], 0, out[1]) + sin a (0, 1, 0)). Arrays run station by station, angle by angle',
           other_half='mirror: for angle 360 - a take y with the other sign. For weight, thrust and tilt the movement mirrors with it (x, z same, y opposite); for yaw and torque it is the opposite of that (x, z opposite, y same). Stress for rated on the other half differs by the torque, a few per cent; the file gives the half where y is positive',
           unit_loads=dict(weight='own weight of the elbow and of what hangs on it, at rest', thrust='1 MN downwind along the shaft at the nose flange', tilt='10 MNm, lifts the nose', yaw='10 MNm about the upright square to the shaft', torque='10 MNm about the shaft'),
           how_to_use='movement in mm = sum of factor x mm_per_step x xyz. At rest: weight 1, all others 0. Movements add; von Mises stresses do not, so the two stress fields stand for themselves',
           factors_rated=dict(zip(UNIT, [round(float(x), 3) for x in r[:5]])), between_walls='To show a wall between two solved ones interpolate log of movement on log of wall and say so on the page; stiffness does not follow the wall in a straight line', elbows=out)
q = ROOT / 'cad/nacelle/bedplate_shape.json'; q.write_text(json.dumps(doc, separators=(',', ':'), ensure_ascii=False)); print(q.stat().st_size, 'bytes', {k: (e['peak_at_rest_MPa'], max(e['von_mises_rated_MPa'])) for k, e in out.items()})
