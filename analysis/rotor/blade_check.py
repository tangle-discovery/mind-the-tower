"""Outside check on the blade part: add up my own layers, webs and bond lines and compare mass and stiffness along the span with the published beam (ElastoDyn blade file, 6x6 matrix).
Nothing here was tuned: thicknesses come from the published layup, the shape from the published airfoils, the feet, bonds and bevels are mine."""
import sys, json, math, csv
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np
from blade import *
M = REF['materials']; g_ = lambda m, k: [v for q, v in M[m].items() if q.startswith(k)][0]
OF = {'gelcoat': 'Gelcoat', 'triax_outer': 'glass_triax', 'triax_inner': 'glass_triax', 'cap': 'CarbonUD', 'foam': 'medium_density_foam', 'glass': 'glass_uni', 'web_core': 'medium_density_foam', 'web_skin': 'glass_biax', 'web_foot': 'glass_biax', 'bond': 'adhesive', 'le_lip': 'glass_biax'}
RHO = {k: g_(v, 'Density') for k, v in OF.items()}; E1 = {k: (g_(v, 'Young Modulus E_1') if any(q.startswith('Young Modulus E_1') for q in M[v]) else g_(v, 'Young Modulus E')) for k, v in OF.items()}
def bands(x):
    q = section(x); C = q['C']; out = [('gelcoat', C[0], C[1]), ('triax_outer', C[1], C[2]), ('triax_inner', C[3], C[4])]
    for k in ORDER:
        ix = np.where(q['own'] == k)[0]
        if q['t'][k] > .05: out.append(('cap' if k.startswith('cap') else 'foam' if k.startswith('foam') else 'glass', C[2][ix], C[3][ix]))
    if .09 < x < .95:
        out += [(n, a, b) for w in ('web0', 'web1') for n, _, a, b in web(x, w)] + [(n, a, b) for n, _, a, b in te_bond(x) + le_joint(x)]
    return out
def props(x):
    m = 0; by = {}; e = np.zeros(6)
    for n, a, b in bands(x):
        q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); c = q.mean(1); d1, d2 = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]; A = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
        dm = A.sum() * RHO[n] * 1e-6; m += dm; by[n] = by.get(n, 0) + dm; EA = A * E1[n]; X, Y = c.T; e += [EA.sum(), (EA * X).sum(), (EA * Y).sum(), (EA * X * X).sum(), (EA * Y * Y).sum(), (EA * X * Y).sum()]
    x0, y0 = e[1] / e[0], e[2] / e[0]; Ix, Iy, Ixy = e[3] - e[0] * x0 ** 2, e[4] - e[0] * y0 ** 2, e[5] - e[0] * x0 * y0; w = np.linalg.eigvalsh([[Ix, Ixy], [Ixy, Iy]]) * 1e-6
    return m, by, e[0], w[0], w[1]
xs = np.r_[0, .02, .05, .1, .15, .2, .25, .3, .4, .5, .6, .7, .8, .9, .97]; rows = []; tot = {}
for x in xs: m, by, EA, f, e = props(x); rows.append((x, m, at('mass_kg_m', x), EA, at('EA', x), f, at('EI_flap', x), e, at('EI_edge', x)))
fine = np.linspace(0, .995, 60); W = [props(x)[:2] for x in fine]; Lm = Lb / 1000; mass = np.trapezoid([w[0] for w in W], fine) * Lm / .995; names = sorted({k for w in W for k in w[1]}); split = {k: float(np.trapezoid([w[1].get(k, 0) for w in W], fine) * Lm / .995) for k in names}
if __name__ == '__main__':
    print('span   mass kg/m mine/published   EA ratio   EI flap ratio   EI edge ratio')
    for r in rows: print('%.2f  %7.0f %7.0f  %.3f     %.3f       %.3f          %.3f' % (r[0], r[1], r[2], r[1] / r[2], r[3] / r[4], r[5] / r[6], r[7] / r[8]))
    print('blade mass %.1f t against published beam %.1f t (%.1f%%)' % (mass / 1e3, B['mass_kg'] / 1e3, 100 * (mass / B['mass_kg'] - 1))); print({k: round(v) for k, v in split.items()})
    with open(Path(__file__).with_name('blade_check.csv'), 'w', newline='') as f: w = csv.writer(f); w.writerow('span,mass_kg_m,mass_ref,EA_N,EA_ref,EI_flap_Nm2,EI_flap_ref,EI_edge_Nm2,EI_edge_ref'.split(',')); [w.writerow([f'{v:.5g}' for v in r]) for r in rows]
    json.dump(dict(blade_mass_kg=mass, reference_beam_kg=B['mass_kg'], split_kg=split), open(Path(__file__).with_name('blade_check.json'), 'w'), indent=1)
