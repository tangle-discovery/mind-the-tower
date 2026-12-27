#!/usr/bin/env python
"""First sway frequency of tower, transition piece and pile: beam finite elements, two hand estimates, soil springs, scour curve.
Writes results.json[frequency], scour_curve.csv. Runs in seconds."""
import csv
from common import *
L = layout(); D = L['D']; E = 200e9  # Pa, reference report Table 4-1 (Eurocode steel is 210e9)
s = L['s']; W_ = top_mass(D); RNA, zcm, I_rna = W_['mass_kg'], W_['z_m'], W_['I_kgm2']  # tower top: published or as drawn (common.TOP). Inertia about its own centre, across the wind; side to side is taken the same
rho_ref, f_out = 7800.0, 1.07  # the reference's own density and 7% outfitting
P0 = 100e3 * s ** 3  # equipment on the transition piece
def sand(z, DR):  # z below mudline, m: effective vertical stress and small strain stiffness, PISA Dunkirk sand (Burd et al. 2020, eq. for G0)
    g = 10.09e3; sv = g * max(z, 0.05); p = sv * (1 + 2 * 0.4) / 3; e = 0.909 - 0.3733 * DR  # void ratio, line through the paper's Table 2
    return sv, 875 * 101.3e3 / (0.3 + 0.7 * e * e) * math.sqrt(p / 101.3e3)  # Hardin type law with B = 875, K0 = 0.4
def model(base='pisa', scour=0.0, DR=0.75, rna=True, zcut=None, water=True, ref_mass=True, E=E, dz=1.0, grav=True, ztop=None, plate=False, extra=None):
    tb, tt, zm, toe = L['tb'], ztop or L['tt'], L['zmud'] - scour, L['ztoe']; z0 = zcut if zcut is not None else (toe if base in ('pisa', 'api') else L['zmud'])
    z = sorted(set(np.round(np.concatenate([np.linspace(z0, tt, int((tt - z0) / dz) + 1), [q['z0'] for q in L['stations'] if z0 < q['z0'] < tt], [x for x in (zm, 0.0, tb) if z0 <= x <= tt]]), 3)))
    z = np.array([a for i, a in enumerate(z) if i == 0 or a - z[i - 1] > 0.05]); zc = (z[1:] + z[:-1]) / 2; EI, mu, GA, A_ = [], [], [], []
    for c in zc:
        od, t = L['od'](c), next(q['t'] if plate else q['t_ref'] for q in L['stations'] if q['z0'] - .02 <= c <= q['z1'] + .02); A, I = ring(od, t); m = A * rho_ref * f_out
        if water and zm < c < 0: m += RW * math.pi / 4 * od ** 2 + RW * math.pi / 4 * (od - 2 * t) ** 2  # added mass, and the water inside
        if water and c < zm: m += 2000 * math.pi / 4 * (od - 2 * t) ** 2  # soil plug and pore water move with the pile
        EI.append(E * I); mu.append(m); GA.append(E / 2.6 * A / 2); A_.append(A)
    W = (RNA if rna else 0) * G9; ms = [A * rho_ref * f_out * h for A, h in zip(A_, np.diff(z))]; ax = []
    for e in range(len(zc)): ax.append(W + G9 * (sum(ms[e + 1:]) + ms[e] / 2) + (P0 * G9 if zc[e] < tb else 0) if zc[e] > zm else 0)
    b = Beam(z, EI, mu, GA, ax if grav else None); n = len(z) - 1
    if rna: b.M[2 * n:, 2 * n:] += np.array([[RNA, RNA * zcm], [RNA * zcm, RNA * zcm ** 2 + I_rna]])
    if z0 < tb: b.M[2 * b.node(tb), 2 * b.node(tb)] += P0
    for (zz, m) in (extra or []): b.M[2 * b.node(zz), 2 * b.node(zz)] += m
    fixed = ()
    if base == 'fixed': fixed = (0, 1)
    elif base == 'report':  # Appendix B.2 of the report: rigid embedded footing in an elastic half space, lumped at mudline
        Gs, nu, r0, h = 140e6, 0.4, L['od'](L['zmud']) / 2, L['zmud'] - toe; ex = 1 + .55 * (2 - nu) * h / r0; ep = 1 + 1.2 * (1 - nu) * h / r0 + .2 * (2 - nu) * (h / r0) ** 3
        b.K[0, 0] += 32 * (1 - nu) * Gs * r0 / (7 - 8 * nu) * ex; b.K[1, 1] += 8 * Gs * r0 ** 3 / 3 / (1 - nu) * ep
    else:
        Dp = L['od'](toe)
        for e in range(n):
            if zc[e] > zm: continue
            zb = zm - zc[e]; h = z[e + 1] - z[e]; sv, G0 = sand(zb, DR)
            if base == 'pisa': kv = max(8.731 - .6982 * DR - .9178 * zb / Dp, 0.5) * G0; kr = 17.0 * 0  # moment term scales with p, zero at zero load
            else: kv = {.75: 40e6, .5: 22e6}.get(DR, 40e6) * zb  # API RP 2A initial modulus k z, dense sand below water
            for i in (2 * e, 2 * e + 2): b.K[i, i] += kv * h / 2
        sv, G0 = sand(zm - toe, DR)
        if base == 'pisa': b.K[0, 0] += (6.505 - 2.985 * DR + (-.007969 - .4299 * DR) * (zm - toe) / Dp) * G0 * Dp; b.K[1, 1] += .3515 * G0 * Dp ** 3
    f, V = b.modes(3, fixed); return f, b, V[:, 0]
def arany(KL, KLR, KR):  # closed form, Arany et al. 2017 (reference 40 of the report)
    tb, tt = L['tb'], L['tt']; Lt = tt - tb; Db, Dt = L['od'](tb), L['od'](tt); q = Db / Dt; fq = (1 / 3) * 2 * q * q * (q - 1) ** 3 / (2 * q * q * math.log(q) - 3 * q * q + 4 * q - 1); tavg = np.mean([x['t_ref'] for x in L['tower']])
    It = math.pi / 8 * (Dt - tavg) ** 3 * tavg; EIe = E * It * fq; mt = sum(ring((x['od0'] + x['od1']) / 2, x['t_ref'])[0] * (x['z1'] - x['z0']) for x in L['tower']) * rho_ref * f_out
    ffb = math.sqrt(3 * EIe / Lt ** 3 / (RNA + 33 / 140 * mt)) / 2 / math.pi; eL, eLR, eR = KL * Lt ** 3 / EIe, KLR * Lt ** 2 / EIe, KR * Lt / EIe
    CR = 1 - 1 / (1 + .6 * (eR - eLR ** 2 / eL)); CL = 1 - 1 / (1 + .5 * (eL - eLR ** 2 / eR)); Ls = tb - L['zmud']; Ip = ring(L['od'](0), np.mean([x['t_ref'] for x in L['pile'][1:]]))[1]; chi = E * It * fq / (E * Ip); psi = Ls / Lt
    return ffb * CR * CL * math.sqrt(1 / (1 + (1 + psi) ** 3 * chi - chi)), ffb, CR, CL
def rayleigh():  # one line energy estimate on the clamped model: static shape under a unit push at the top, no matrix solver
    tb, tt, zm = L['tb'], L['tt'], L['zmud']; z = np.linspace(zm, tt + zcm, 2001); dz = z[1] - z[0]; EI = np.array([E * ring(L['od'](min(c, tt)), next(q['t_ref'] for q in L['stations'] if q['z0'] - .02 <= min(c, tt) <= q['z1'] + .02))[1] for c in z]); EI[z > tt] *= 1e3
    kap = (z[-1] - z) / EI; th = np.cumsum(kap) * dz; y = np.cumsum(th) * dz; mu = np.array([ring(L['od'](min(c, tt)), next(q['t_ref'] for q in L['stations'] if q['z0'] - .02 <= min(c, tt) <= q['z1'] + .02))[0] * rho_ref * f_out * (c <= tt) + (2 * RW * math.pi / 4 * 98 * s * s if c < 0 else 0) for c in z])
    return math.sqrt(y[-1] / (np.sum(mu * y * y) * dz + RNA * y[-1] ** 2 + I_rna * th[-1] ** 2 + P0 * y[np.argmin(abs(z - tb))] ** 2)) / 2 / math.pi
def hang(b, m, zd, f, zeta):  # a pendulum of mass m under height zd, tuned to f: one more degree of freedom; returns stiffness, mass and the damping it brings
    i = 2 * b.node(zd); n = len(b.K); K, M, C = (np.pad(a, ((0, 1), (0, 1))) for a in (b.K, b.M, np.zeros((n, n)))); k = m * (2 * math.pi * f) ** 2; c = 2 * zeta * m * 2 * math.pi * f
    for A, v in ((K, k), (C, c)): A[i, i] += v; A[n, n] += v; A[i, n] -= v; A[n, i] -= v
    M[n, n] = m; return K, M, C
if __name__ == '__main__':
    out = {'published_Hz': 0.17, 'rna_t': RNA / 1e3, 'tower_top_from': W_['source']}; row = lambda k, f: (out.__setitem__(k, float(f)), print(f'{k:34s} {f:.4f} Hz  {100 * (f / .17 - 1):+.1f}% of 0.17'))
    for k, kw in dict(fixed_no_water='fixed', fixed='fixed', report_soil='report', pisa_dense='pisa', api_dense='api').items(): row(k, model(kw, water=k != 'fixed_no_water')[0][0])
    row('pisa_dense_steel_210GPa_plate', model('pisa', E=210e9, plate=True)[0][0]); row('pisa_medium_DR50', model('pisa', DR=.5)[0][0]); row('fixed_no_gravity', model('fixed', grav=False)[0][0])
    for dz in (4, 2, 1, .5): out[f'mesh_{dz}'] = float(model('pisa', dz=dz)[0][0])
    print('mesh', {k: round(v, 5) for k, v in out.items() if k.startswith('mesh')})
    row('rayleigh_fixed', rayleigh())
    f, b, _ = model('pisa'); im = b.node(L['zmud']); n = 2 * im + 2; Kb = Beam.__new__(Beam); K = np.array(model('pisa', rna=False, grav=False)[1].K)
    zb = b.z; soil = K[:n, :n].copy()  # lumped foundation stiffness seen at mudline: condense the embedded part
    from numpy.linalg import inv
    e = im; od = L['od'](zb[e] + .1); A, I = ring(od, next(q for q in L['stations'] if q['z1'] > L['zmud'] + .1)['t_ref']); h = zb[e + 1] - zb[e]; ph = 12 * E * I / (E / 2.6 * A / 2 * h * h); k = E * I / h ** 3 / (1 + ph); soil[-2:, -2:] -= k * np.array([[12, 6 * h], [6 * h, (4 + ph) * h * h]])
    C = inv(soil)[-2:, -2:]; KK = inv(C); out['mudline_K'] = dict(KL_GN_m=KK[0, 0] / 1e9, KLR_GN=KK[0, 1] / 1e9, KR_GNm_rad=KK[1, 1] / 1e9); fa, ffb, CR, CL = arany(KK[0, 0], KK[0, 1], KK[1, 1]); row('arany_closed_form', fa); print('  arany parts', round(ffb, 4), round(CR, 4), round(CL, 4), out['mudline_K'])
    Dp = L['od'](L['ztoe'])
    with open(csv_path('scour_curve'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['scour_m', 'scour_over_D', 'f_pisa_dense_Hz', 'f_pisa_medium_Hz', 'f_api_dense_Hz']); T = []
        for q in np.arange(0, 2.01, .25): T.append([q * Dp, q] + [float(model(b_, scour=q * Dp, DR=d)[0][0]) for b_, d in (('pisa', .75), ('pisa', .5), ('api', .75))]); w.writerow([round(v, 5) for v in T[-1]]); print('scour', [round(v, 4) for v in T[-1]])
    at = lambda x: float(np.interp(x, [t[1] for t in T], [t[2] for t in T])); out['scour_1p3D_Hz'], out['scour_2D_Hz'] = at(1.3), at(2.0); out['scour_1p3D_drop_pct'] = float(100 * (1 - np.interp(1.3, [t[1] for t in T], [t[2] for t in T]) / T[0][2])); out['f3P_low_Hz'] = 3 * D['rating']['min_omega_rad_s'] / 2 / math.pi; out['f1P_high_Hz'] = D['rating']['rated_omega_rad_s'] / 2 / math.pi
    row('pisa_dense_reference_top', (lambda: (globals().update(dict(zip(('RNA', 'zcm', 'I_rna'), (lambda w: (w['mass_kg'], w['z_m'], w['I_kgm2']))(top_mass(D, 'reference'))))), model('pisa')[0][0], globals().update(RNA=W_['mass_kg'], zcm=W_['z_m'], I_rna=W_['I_kgm2'])))()[1])
    if L['damper']: q = L['damper']; b_ = model('pisa', extra=[(q['z_m'], q['mass_kg'])])[0]; row('pisa_dense_damper_locked', b_[0])
    row('bare_tower_no_rna_on_pile', model('pisa', rna=False)[0][0]); f2 = model('pisa')[0]; out['mode2_Hz'] = float(f2[1]); print('mode 2', f2[1]); save('frequency', out)
