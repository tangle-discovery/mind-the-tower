#!/usr/bin/env python
"""Where in the bulkhead may a screw be tapped? Reads the solved solid model (fe.py --foot own, folder in WORK or /tmp/bedfe) and lists the skin of the bulkhead by ring and by clock: stress in the worst gust, damage in 25 years smooth, and with a tapped hole.
  python analysis/nacelle/bedplate/web_spots.py [folder]      A tapped hole is taken as 2.5 times the stress (assumed, small deep hole with a thread in ductile iron; a strain gauge or a fine model of one hole settles it). Writes web_spots.json."""
import sys, json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'cad/nacelle')); from bed import *
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import common as K
F = np.load(Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/bedfe/h300own') / 'unit.npz'); X, S5 = F['X'].astype(float), [s for s in F['S'].astype(float)]
pl = plane_at(v('bed_web')[2]); p0, g0 = np.array(tuple(pl.origin)), np.array(tuple(pl.z_dir)); g0 = g0 * (1 if g0[0] < 0 or g0[2] > 0 else -1); nrm = np.array([g0[2], 0, -g0[0]]); shift = np.array([0, 0, 0.]); P = X - shift; d = P - p0; al = d @ g0; u, y = d @ nrm, d[:, 1]; r = np.hypot(u, y); clock = np.degrees(np.arctan2(y, u))      # clock 0 = outer bend, 90 = left, 180 = inner bend
used = np.abs(S5[0]).sum(1) > 0; on = used & (abs(al) < 100) & (r < 1500) & (r > 430); print('nodes on the bulkhead', on.sum(), 'z of its middle', p0.round())
combos = K.combos(D); G = {k: sum(a * b for a, b in zip(c, S5)) for k, c in combos.items()}; gust = np.max([K.vm(s[on]) for k, s in G.items() if k.startswith('gust')], 0)
smooth = K.fatigue(S5, on, 'GJS', 120.); notch = K.fatigue([2.5 * s for s in S5], on, 'GJS', 120.); rows = []
for a, b in ((430, 480), (480, 620), (620, 800), (800, 1000), (1000, 1200), (1200, 1500)):
    for c0 in range(-180, 180, 45):
        c = (clock[on] - c0 + 180 + 22.5) % 360 - 180; m = (r[on] >= a) & (r[on] < b) & (c > -0.) & (c <= 45)
        for face, q_ in (('upper', al[on] > 20), ('lower', al[on] < -20)):
            k = m & q_
            if k.sum() > 1: rows.append(dict(face=face, ring_mm=[a, b], clock_deg=c0, nodes=int(k.sum()), gust_MPa=round(float(gust[k].max()), 1), damage_smooth=float(f'{smooth[k].max():.2g}'), damage_with_a_tapped_hole=float(f'{notch[k].max():.2g}')))
(HERE / 'web_spots.json').write_text(json.dumps(dict(source='analysis/nacelle/bedplate/web_spots.py', kind='computed, solid model h 300, own foot; notch 2.5 assumed', clock='0 at the outer bend, 90 at +y, 180 at the inner bend', rows=rows), indent=0))
for x in sorted(rows, key=lambda x: (x['face'], x['ring_mm'], x['clock_deg'])): print(x['face'], x['ring_mm'], f"{x['clock_deg']:5} n {x['nodes']:3} gust {x['gust_MPa']:6} damage {x['damage_smooth']:8} tapped {x['damage_with_a_tapped_hole']}")
