#!/usr/bin/env python3
"""Second method for the erosion life: written apart from erosion.mjs. No lognormal, no Weibull in rain: it sums over
the measured joint table of hub wind and hourly rain at Nantucket, with fine drop and azimuth steps.
Also: Springer's 1976 formula with the reference's own gelcoat properties, to see whether it can be used at all."""
import json, math, os
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(here, 'rain_nantucket.json')))['joint']
ref = json.load(open(os.path.join(here, '../../../reference/iea15.json')))
P = np.array(ref['performance']['rows']); Vt, tip, ct = P[:, 0], P[:, 6], P[:, 8]

def life(nd=400, nt=48, law='softsign', H100=24.4, m=9.58):
    d = (np.arange(nd) + 0.5) * 7.0 / nd
    vf = np.maximum(0.05, 9.65 - 10.3 * np.exp(-0.6 * d))
    if law == 'softsign':
        ss = lambda x, a, b: a * x / (1 + abs(x)) + b
        H, M = ss(d - 2.3, -17.1, 21.7), ss(d - 2.1, -3.1, 8.9)
    else:
        H, M = np.full(nd, H100), np.full(nd, m)
    c = np.cos(2 * np.pi * (np.arange(nt) + 0.5) / nt)[:, None]
    we = J['wind_edges']; hrs, mm = np.array(J['hours_per_year']), np.array(J['mm_per_year']); D = 0
    for a in range(len(we) - 1):
        V = (we[a] + we[a + 1]) / 2
        if V < 3 or V > 25: continue
        u = np.interp(V, Vt, tip); ax = V * (1 - 0.5 * (1 - math.sqrt(1 - min(0.96, np.interp(V, Vt, ct)))))
        for b in range(hrs.shape[1]):
            if hrs[a, b] == 0: continue
            I = mm[a, b] / hrs[a, b]
            q = 1.3 * I ** 0.232
            f = 2.25 / q * (d / q) ** 1.25 * np.exp(-(d / q) ** 2.25); f /= f.sum()
            lwc = I / 3.6e6 / (f * vf).sum()
            v = np.sqrt((u + c * vf) ** 2 + ax ** 2)
            D += hrs[a, b] * 3600 * lwc * (f * v / (H * (100 / v) ** M)).sum(1).mean()
    return 1 / D

out = {'tip_years_softsign': round(life(), 3), 'tip_years_softsign_coarser': round(life(100, 12), 3), 'tip_years_one_law': round(life(law='one'), 3), 'tip_years_2.38mm_law': round(life(law='one', H100=16.4, m=7.78), 3)}
g = ref['materials']['Gelcoat']; E, nu, su, rho = g['Young Modulus E_1 [MPa]'] * 1e6, g['Poisson ratio nu_12'], g['Tensile failure Xt_1 [MPa]'] * 1e6, g['Density [kg/m^3]']
Zc, Zw = math.sqrt(E * rho), 1000 * 1480; Pw = Zw * 95 / (1 + Zw / Zc)
for b in (8, 12, 20.9):
    S = 4 * su * (b - 1) / (1 - 2 * nu); n = 7e-6 * (S / Pw) ** 5.7   # impacts per projected drop area to the end of incubation
    out[f'springer_gelcoat_H95_m_b{b}'] = round(n * 0.002 / 1.5, 1)
out['springer_note'] = 'metres of collected water at 95 m/s, 2 mm drops. The rig sample was worn through after about 0.7 m at 123 m/s. Springer from handbook strength is wrong by two to five powers of ten for gelcoat, so it is not used.'
json.dump(out, open(os.path.join(here, 'check.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
