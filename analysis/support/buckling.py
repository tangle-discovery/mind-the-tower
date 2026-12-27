#!/usr/bin/env python
"""Shell buckling by hand, EN 1993-1-6:2007 stress design (Annex D): bending with weight, twist and side shear together, every can of the tower and the pile. Writes buckling.csv.
Numbers checked against open reprints: rules.json 1.1, 1.2, 1.4 (compression), 12, 13 (shear and how the two add). The 2023 draft of the next edition is 11 to 17% kinder in bending; not used here (rules.json 1.3)."""
import csv
from common import *
from demand import Demand
E = 210e3; G1 = 1.1; Q0 = 25; AT = {40: .75, 25: .65, 16: .50}
def fy(t): return 355 if t <= 16 else 345 if t <= 40 else 335 if t <= 63 else 325 if t <= 80 else 315 if t <= 100 else 295 if t <= 150 else 285  # S355 ML plate and NL rings, thickness steps of EN 10025; above 150 mm a dealer's table (rules.json 5.3)
def curve(lam, al, l0, be): lp = math.sqrt(al / (1 - be)); return 1 if lam <= l0 else 1 - be * (lam - l0) / (lp - l0) if lam < lp else al / lam ** 2
def chi(r, t, l, sN, sM, Q=Q0):  # along the tower. r, t, l in mm; Q 40 class A, 25 class B, 16 class C
    om = l / math.sqrt(r * t); f = fy(t)
    if om <= 1.7: Cx = 1.36 - 1.83 / om + 2.07 / om ** 2
    elif om <= .5 * r / t: Cx = 1.0
    else:
        CN = max(.6, 1 + .2 / 1 * (1 - 2 * om * t / r)); Cx = CN
        if r / t <= 150 and om <= 6 * r / t and 500 <= E / f <= 1000: Cx = (CN * sN + sM) / (sN + sM)
    cr = .605 * E * Cx * t / r; dw = math.sqrt(r / t) / Q; al = .62 / (1 + 1.91 * dw ** 1.44); lam = math.sqrt(f / cr); return curve(lam, al, .2, .6), cr, al, lam, f
def chi_t(r, t, l, Q=Q0):  # twist and side shear
    om = l / math.sqrt(r * t); f = fy(t); Ct = 1.0 if om <= 8.7 * r / t else math.sqrt(om * t / r) / 3; Ct = max(Ct, math.sqrt(1 + 42 / om ** 3)) if om < 10 else Ct
    cr = .75 * E * Ct * math.sqrt(1 / om) * t / r; lam = math.sqrt(f / math.sqrt(3) / cr); return curve(lam, AT[Q], .4, .6), cr, lam
def use(od0, od1, t, l, z, M, N, T, V, Q=Q0):
    """Share of strength of one can, all design values: M, T N m, N, V N, lengths m. The worse of the pressed edge (bending, weight, twist) and the side (weight, twist, full side shear)."""
    r = (min(od0, od1) - t) / 2; A, I = ring(od0, t); sN, sM = N / A / 1e6, M / (I / (od0 / 2)) / 1e6; tT, tV = T / (2 * math.pi * r * r * t) / 1e6, V / (math.pi * r * t) / 1e6
    x, cr, al, lam, f = chi(r * 1e3, t * 1e3, l * 1e3, sN, sM, Q); xt, crt, lt = chi_t(r * 1e3, t * 1e3, l * 1e3, Q); a, b0, b1 = (sN + sM) / (x * f / G1), tT / (xt * f / math.sqrt(3) / G1), (tT + tV) / (xt * f / math.sqrt(3) / G1); kx, kt = 1 + x * x, 1.5 + .5 * xt * xt
    def mix(p, q):  # how far all loads could grow together: find s with (p/s)^kx + (q/s)^kt = 1
        lo, hi = 1e-6, 10.0
        for _ in range(50): m = (lo + hi) / 2; lo, hi = (m, hi) if (p / m) ** kx + (q / m) ** kt > 1 else (lo, m)
        return hi
    u = max(mix(a, b0), mix(sN / (x * f / G1), b1)); return dict(u=u, bending_only=a, twist_only=b0, sN=sN, sM=sM, tT=tT, tV=tV, cr=cr, al=al, lam=lam, chi=x, chi_t=xt, fy=f, D_t=2 * r / t)
def cans(L): return [(c, 'tower', q) for q in L['sections'] for c in q['cans']] + [(c, 'tp', None) for c in L['tp_cans']] + [(c, 'pile', None) for c in L['pile_cans'] if c['z1'] > L['zmud'] - 1.5 * L['od'](0)]
def free_length(L, kind, sec): return sec['z1'] - sec['z0'] if sec else L['tb'] - L['zmp'] if kind == 'tp' else L['zmp'] - L['zmud']  # flange to flange; for the pile, flange to sea bed
def check(L, Dm, Q=Q0, twist=True, share=None):
    """Every can. share: the older way, base moment with a fixed share left at the top, for comparison with the first draft."""
    C = cans(L); ks = [k for k, _, _ in C]; out = []
    for c, kind, sec in C:
        z = max(c['z0'], L['zmud']); M = Dm.M(c['z0']) if share is None or z < L['tb'] else 1.35 * 415e6 * Dm.k ** 3 * (1 - (1 - share) * (z - L['tb']) / (L['tt'] - L['tb'])); u = use(c['od0'], c['od1'], c['t'], free_length(L, kind, sec), z, M, 1.1 * Dm.N(z, ks), Dm.T if twist else 0, Dm.V if twist else 0, Q); out.append((c, kind, M, u))
    return out
if __name__ == '__main__':
    L = layout(); wv = results('waves') or {}; Dm = Demand(L, M_wave50=wv.get('M50_wave_MNm', 0) * 1e6); out = {}; rows = []
    for tag, kw in (('class_B', {}), ('class_C', dict(Q=16)), ('class_B_no_twist', dict(twist=False)), ('class_B_top4', dict(twist=False, share=.04)), ('class_B_top25', dict(twist=False, share=.25))):
        res = check(L, Dm, **kw)
        for k in ('tower', 'tp', 'pile'):
            c, _, M, u = max((r for r in res if r[1] == k), key=lambda r: r[3]['u']); out[f'{k}_{tag}'] = dict(can=c['id'], z=c['z0'], t_mm=c['t'] * 1e3, D_t=u['D_t'], M_MNm=M / 1.35e6, chi=u['chi'], utilisation=u['u'], bending_only=u['bending_only'], twist_only=u['twist_only']); print(f"{k:6s}{tag:18s} can {c['id']} z {c['z0']:6.1f} t {c['t'] * 1e3:5.1f} D/t {u['D_t']:.0f}: {100 * u['u']:.0f}% (bending {100 * u['bending_only']:.0f}, twist {100 * u['twist_only']:.0f})")
        rows += [[tag, c['id'], k, round(c['z0'], 2), round(c['od0'], 3), round(c['t'] * 1e3, 1), round(u['D_t'], 1), round(M / 1.35e6, 1)] + [round(u[q], 3) for q in ('sN', 'sM', 'tT', 'cr', 'al', 'lam', 'chi', 'chi_t', 'fy', 'bending_only', 'twist_only', 'u')] for c, k, M, u in res]
    with open(csv_path('buckling'), 'w', newline='') as fh: w = csv.writer(fh); w.writerow('case,can,part,z_m,od_m,t_mm,D_over_t,M_over_1p35_MNm,s_weight_MPa,s_bending_MPa,tau_twist_MPa,s_cr_MPa,alpha_x,lambda,chi_x,chi_tau,fy_MPa,use_bending,use_twist,utilisation'.split(',')); w.writerows(rows)
    pt = L['pile'][0]['t'] * 1000; De = L['od'](L['ztoe']) * 1000; out['pile_D_over_t'] = De / pt; out['wall_for_D_over_t_120_mm'] = De / 120; out['wall_API_driving_mm'] = 6.35 + De / 100
    out['loads'] = dict(base_MNm=Dm.base / 1.35e6, top_MNm=Dm.top / 1.35e6, torsion_MNm=Dm.T / 1.35e6, governs=Dm.governs, note='characteristic, load factor 1.35 taken off again'); print(out['loads'], round(pt, 1), 'mm pile wall, D/t', round(De / pt)); save('buckling', out)
