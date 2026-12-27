#!/usr/bin/env python
"""May the wall take the small tapped holes for the oil unit? Reads their places from machine/parts/bedplate.py (STANDS, COOLER) and the stress at the skin round each from the solved solid model (fe.py --foot own, folder of unit.npz as argument or /tmp/bedfe/h300own).
  python analysis/nacelle/bedplate/hole_spots.py [folder]      Writes hole_spots.json.
Two notches, both assumed; a strain gauge or a fine model of one place settles them: 2.5 for a hole tapped straight into the wall, 1.5 for the foot of a cast boss that keeps the thread out of the wall."""
import sys, json, re, ast
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path[:0] = [str(HERE), str(ROOT / 'cad/nacelle')]
from bed import D; import common as K
src = (ROOT / 'machine/parts/bedplate.py').read_text(); get = lambda n: ast.literal_eval(re.search(rf'^{n} = (\[.*?\])(?:;|$)', src, re.M).group(1))
F = np.load(Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/bedfe/h300own') / 'unit.npz'); X, S5 = F['X'].astype(float), list(F['S'].astype(float)); used = np.abs(S5[0]).sum(1) > 0; combos = K.combos(D); rows = []
for name, P in [(f'pipe stand {i + 1}, M12', p[0]) for i, p in enumerate(get('STANDS'))] + [(f'cooler foot {i + 1}, M16', p) for i, p in enumerate(get('COOLER'))]:
    d = np.linalg.norm(X - P, axis=1); d[~used] = 1e9; on = np.zeros(len(X), bool); on[np.argsort(d)[:8]] = True      # the eight nearest corners of the net
    gust = max(float(K.vm(sum(a * b[on] for a, b in zip(c, S5))).max()) for k, c in combos.items() if k.startswith('gust')); rows.append(dict(hole=name, at_mm=[round(x) for x in P], nearest_mm=round(float(d.min())), farthest_mm=round(float(d[on].max())), gust_MPa=round(gust, 1), **{k: float(f"{K.fatigue([n * s for s in S5], on, 'GJS', 120.).max():.2g}") for k, n in (('damage_tapped_into_the_wall', 2.5), ('damage_at_the_foot_of_a_boss', 1.5))}))
(HERE / 'hole_spots.json').write_text(json.dumps(dict(source='analysis/nacelle/bedplate/hole_spots.py', kind='computed, solid model h 300, own foot; damage of 25 years, 1 is the end; notches 2.5 and 1.5 assumed', built='pipe stands on bosses 30 mm proud with the thread 26 deep, cooler tapped into the bulkhead', rows=rows), indent=1))
for r in rows: print(r)
