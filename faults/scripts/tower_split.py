#!/usr/bin/env python
"""What makes our tower heavier than the published one? One reason at a time, on the published widths: the wall each can needs, and the plate that adds up to.
Uses the support designer's own checks (analysis/support). Prints a table. Nothing is written.
usage: python faults/scripts/tower_split.py"""
import os, sys, pathlib, math
R = pathlib.Path(__file__).resolve().parents[2]; os.environ.update(SUPPORT_DESIGN='reference', TOP_MASS=os.environ.get('TOP_MASS', 'reference')); sys.path[:0] = [str(R / 'cad/support'), str(R / 'analysis/support')]
from common import *
import layout as Y, buckling as BK, fatigue as FT
from demand import Demand
D, G = Y.load(); L = Y.layout(design='reference'); W = top_mass(D); Dm = Demand(L, W, 0); ks = [c for c, _, _ in BK.cans(L)]
C = [(c, q) for c, k, q in BK.cans(L) if k == 'tower']; mass = lambda t: sum(math.pi * ((c['od0'] + c['od1']) / 2 - x) * x * (c['z1'] - c['z0']) * RHO / 1e3 for (c, _), x in zip(C, t))
def need(f, lo=.008):
    out = []
    for c, q in C:
        t = lo
        while f(c, q, t) > 1 and t < .15: t += .0005
        out.append(t)
    return out
def shell(M, T=0, V=0, fN=1.1): return lambda c, q, t: BK.use(c['od0'], c['od1'], t, BK.free_length(L, 'tower', q), c['z0'], M(c['z0']), fN * Dm.N(c['z0'], ks), T, V)['u']
tb, tt = L['tb'], L['tt']; line = lambda b, t: (lambda z: t + (b - t) * (tt - z) / (tt - tb))
print('tower top', round(W['mass_kg'] / 1e3), 't; design moments MNm foot', round(Dm.base / 1e6), 'top', round(Dm.top / 1e6), 'twist', round(Dm.T / 1e6))
rows = {'published walls': [c['t'] for c, _ in C]}
hub = D['geometry']['hub_height_m']; F, over = 2.5e6, 947.785e3 * G9 * 7.32   # steady push at rated wind, N, and the pull of the weight ahead of the tower, which works against it
ENV = ([15, 28, 41, 54, 67, 80, 93, 106, 119, 132, 144.4], [461, 397, 366, 336, 305, 274, 244, 214, 185, 158, 136])   # MNm, tower_ring_trace.mjs, top and foot of the same second; the foot from OpenFAST
env = lambda z: float(np.interp(z, *ENV)) * 1e6; pub = [c['t'] for c, _ in C]
rows['steady push at rated wind, weight against it, 1.2 x 1.3 x 1.1 = 1.72 as in the published input'] = need(shell(lambda z: 1.716 / 1.1 * abs(F * (hub - z) - over), fN=1.716 / 1.1))
rows['the gust that turns, loads of the same second, bending only, no load factor, no material factor'] = need(shell(lambda z: env(z) / 1.1, fN=1 / 1.1))
rows['the same, x 1.35 and 1.1'] = need(shell(lambda z: 1.35 * env(z)))
rows['the same with its twist and side push'] = need(shell(lambda z: 1.35 * env(z), Dm.T, Dm.V))
rows['as our designer took it: a straight line between the two peaks, with twist and side push'] = need(shell(line(Dm.base_op, Dm.top), Dm.T, Dm.V))
rows['ring welds for 25 years, worse of the two fatigue loads'] = need(lambda c, q, t: FT.tower_weld(c['od0'], t, t, Dm, c['z0']) / .9999)
for k, t in rows.items(): print(f"{mass(t):6.0f} t  wall at 15 m {t[0] * 1e3:.1f}, 67 m {next(x for (c, _), x in zip(C, t) if c['z0'] > 67) * 1e3:.1f}, 119 m {next(x for (c, _), x in zip(C, t) if c['z0'] > 118.9) * 1e3:.1f} mm   {k}; published walls thickened only where this asks: + {mass([max(a, b) for a, b in zip(t, pub)]) - mass(pub):.0f} t")
b = [max(a) for a in zip(*list(rows.values()))]; print(f'{mass(b):6.0f} t  all together, each can by its worst reason')
