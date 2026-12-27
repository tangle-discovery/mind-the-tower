#!/usr/bin/env python
"""Bolted ring flanges by hand: strength (Petersen modes as printed in IEC 61400-6), and bolt fatigue against flange gaps by two methods on two fatigue lines.
  now    Seidel's polynomial, IEC 61400-6 AMD1 final draft (2025) G.2, with stud bending; line: category 50, size factor of the draft, knee at 2e6, no cut-off, factor 1.1
  2005   Schmidt and Neuper's three lines, no stud bending; line of EN 1993-1-9:2005 with factor 1.15, and the German 36* line (40 at 2e6, knee at 1e7) that this older method must be used with
Sources with pages: rules.json items 2, 4, 5, 6, 10. Writes results.json[flange], flange_checks.csv, gap_fatigue.csv. Forces in N, lengths in mm unless named.
A first version of scurve() had the two levers swapped; the mistake and what it hid are told in faults.md. test_levers() below stops it coming back."""
import csv
from common import *
from demand import Demand
from buckling import fy
from fatigue import tower_weld
E = 205e3; ARCS = (30, 60, 90, 120); GAPS = (0, .25, .5, .75, 1, 1.5, 2, 3)
# ---- one bolt's slice. to_shell: bolt axis to the middle of the shell. to_edge: bolt axis to the free inner edge, about which the flange pries. (The books call the second one a and the first one b.)
def seg(f):
    lo, b = f['lo'], f['lo']['bolt']; t = min(f['lo']['t'], (f['hi'] or f['lo'])['t']) * 1000; rm = lo['od'] / 2 * 1000 - t / 2; tf = lo['tf'] * 1000; g = stud_len(f)['grip']; Ad = math.pi / 4 * b['d'] ** 2; ds = math.sqrt(4 * b['As'] / math.pi); I = lambda d: math.pi / 64 * d ** 4
    q = dict(d=b['d'], As=b['As'], Fp=b['Fp'], t=t, to_shell=rm - lo['r_bc'] * 1000, to_edge=(lo['r_bc'] - lo['r_in']) * 1000, tf=tf, c=2 * math.pi * rm / f['n'], cb=2 * math.pi * lo['r_bc'] * 1000 / f['n'], dh=b['dh'], wod=b['wod'], wt=b['wt'], m=b['m'], grip=g, rm=rm, ro=lo['od'] * 500, n=f['n'])
    assert (q['to_shell'] + q['to_edge']) / tf <= 3, 'flange too slender for the hand curves (rules.json 4.4)'
    q['Cs'] = E / (.5 * g / Ad + .5 * g / b['As'] + .8 * b['d'] / Ad); De = b['wod'] + .1 * g; q['Cd'] = E * math.pi / 4 * (De ** 2 - b['dh'] ** 2) / g; q['p'] = q['Cs'] / (q['Cs'] + q['Cd'])  # VDI 2230 style: stud threaded over half the grip, plates as a sleeve
    d3 = b['d'] - 1.227 * b['P']; q['bend'] = (.5 * g / I(b['d']) + .5 * g / I(d3) + 1.0 * b['d'] / I(d3) + .8 * b['d'] / I(b['d'])) / E  # VDI 2230 sum: shank, free thread, half a diameter engaged in each nut, the nuts (rules.json 16.1)
    q['Wb'] = math.pi / 32 * ds ** 3; q['edge_eff'] = edge_eff(q); return q
def held(q):  # preload the design may count on: IEC final draft 6.7.5.1 (rules.json 16.4). Tensioner scatter 5%, 25 um of settlement: at most 98 um of paint under each washer, and a second tightening after 240 hours. Without the second tightening the settlement doubles
    return .95 * ((1 - .736 * .05) * q['Fp'] - .025 / (1 / q['Cs'] + 1 / q['Cd']))
def edge_eff(q):  # beyond 1.25 the free edge no longer carries its share: Tobinaga and Ishihara 2018 eq. 5 (rules.json 5.2)
    a, b, t = q['to_edge'], q['to_shell'], q['tf']
    if a / b <= 1.25: return a
    al = t / (a + b); assert a / b <= 2.25 and al >= .55 - .12 * a / b, 'flange outside the range of the edge formula (rules.json 16.2)'; be = (a / b - 1.25) ** .32 + .45; return max(1.25 * b, a * (1 - (1 - al ** be) ** 5))
def strength(q):  # Petersen modes A, B, D, E, per bolt (rules.json 5.1); the shell hinge is weakened by the pull it carries
    a, b, dD = q['edge_eff'], q['to_shell'], (q['wod'] + q['dh']) / 4; Ft = min(.9 * 1000 * q['As'] / 1.25, 900 * q['As'] / 1.1); ff, fs = fy(q['tf']) / 1.1, fy(q['t']) / 1.1; M2, M2n, Mf = q['cb'] * q['tf'] ** 2 / 4 * ff, (q['cb'] - q['dh']) * q['tf'] ** 2 / 4 * ff, q['cb'] * q['tf'] ** 2 / 4 * ff; Npl = q['c'] * q['t'] * fs
    def modes(N): M3 = min(q['c'] * q['t'] ** 2 / 4 * fs * max(0, 1 - (N / Npl) ** 2), Mf); return dict(A=Ft, B=(Ft * a + M3) / (a + b), D=(M2n + Ft / 2 * dD + M3) / b, E=(M2 + M3) / (b - dD))
    N = .5 * Ft
    for _ in range(30): m = modes(N); N = .5 * N + .5 * min(m.values())
    k = min(m, key=m.get); return m[k], k, m
# ---- the pull that a gap leaves in the shell when the bolts have drawn it shut: IEC final draft G.40 to G.46 (rules.json 4.6)
def gap_stiff(q, arc): lg = 2 * q['ro'] * math.pi * arc / 360; G = E / 2.6; kf = max(1.8, 1.3 + (8e-4 - 1.6e-7 * q['ro']) * lg); w = q['to_edge'] + q['to_shell'] + q['t'] / 2; I, Ac = w * q['tf'] ** 3 / 12, w * q['tf']; kfl = 384 * E * I * G * Ac / (lg ** 2 * (G * Ac * lg ** 2 + 48 * E * I)); return min(2.5, 1 + 1.5 * arc / 90) * (E * q['t'] / (kf * lg) + kfl)
def gap_pull(q, gap, arc): return .5 * gap * gap_stiff(q, arc) * q['c']
def gap_design(D, u1, arc):  # height that 95 joints in 100 stay under, for a flatness of u1 mm per metre on each ring: formulas 32 to 40 (rules.json 10.2). D in m
    L_ = arc / 360 * math.pi * D; km = 6.5 / D * u1 / 1.4 * (.025 * L_ ** 2 + .12 * L_); cov = .35 + 200 * arc ** -1.6; s2 = math.log(cov ** 2 + 1); return math.exp(math.log(km) - .5 * s2 + 1.6449 * math.sqrt(s2))
# ---- bolt force and bending against shell pull
def scurve(q, FV, Z):  # Schmidt and Neuper: slope p, a straight bridge, then the lever balance about a point 0.7 of the way to the free edge. The 5% floor on ZI is ours
    a, b, p = q['to_edge'], q['to_shell'], q['p']; lam = (.7 * a + b) / (.7 * a); ZI = max((a - .5 * b) / (a + b) * FV, .05 * FV); ZII = FV / (lam * (1 - p)); Z = np.asarray(Z, float)
    F1 = FV + p * Z; FI = FV + p * ZI; F2 = FI + (lam * ZII - FI) * (Z - ZI) / (ZII - ZI); return np.where(Z <= ZI, F1, np.where(Z <= ZII, F2, lam * Z)), ZI, ZII
def seidel(q, FV, Zdw, gap, arc):  # returns F(Z), M(Z) for the total pull Z on one slice, weight included (Zdw is negative)
    a, b, C, c = q['edge_eff'], q['to_shell'], q['Cs'], q['c']; Itg = c * q['tf'] ** 3 / 12; Ft = min(.9 * 1000 * q['As'], 900 * q['As']); F0 = max(Ft, 1.25 * FV); Z0 = F0 * a / (a + b); dZ = max(gap_pull(q, gap, arc), 1e-3 * FV); u = (Z0 * b * b / (3 * E * Itg) + (F0 - FV) / (2 * C * a)) * (a + b); ks = Z0 / (u * c); ak = min((ks + gap_stiff(q, arc)) / ks, 4 * 60 / arc)
    Z1, Z2, Z3 = Zdw, min(max(Z0 - dZ, .2 * Z0) * ak, Z0), .05 * ak * Z0; x = min(q['p'] * dZ / (.5 * FV), (F0 - FV) / (Z2 - Z1)); F3 = FV + x * (Z3 - Zdw); D0 = (Z2 ** 2 - Z1 ** 2) * (Z3 - Z1) - (Z3 ** 2 - Z1 ** 2) * (Z2 - Z1); a2 = ((F0 - FV) * (Z3 - Z1) - (F3 - FV) * (Z2 - Z1)) / D0; a1 = ((Z2 ** 2 - Z1 ** 2) * (F3 - FV) - (Z3 ** 2 - Z1 ** 2) * (F0 - FV)) / D0; a0 = FV - a2 * Z1 ** 2 - a1 * Z1
    zc = Zdw - dZ; xt = a1 + 2 * a2 * Zdw; low = lambda v0, k, Z: v0 + k * (np.maximum(Z, zc) - Zdw) + k / (2 * dZ) * (np.maximum(Z, zc) - Zdw) ** 2; as_ = max(.4 * a, (q['tf'] / (a + b)) ** 2 * a)
    F = lambda Z: np.where(Z >= Zdw, a0 + a1 * Z + a2 * Z * Z, low(FV, xt, Z)); Mu = lambda Z: 2 / q['bend'] * (Z * b * as_ / (ak * 3 * E * Itg) + (a0 + a1 * Z + a2 * Z * Z - FV) / (as_ * 2 * C)); km = (Mu(Zdw + 1e3) - Mu(Zdw)) / 1e3; M = lambda Z: np.where(Z >= Zdw, Mu(Z), low(Mu(Zdw), km, Z)); return F, M
# ---- fatigue lines: damage of one cycle of range S
def line(kind, d):
    if kind == 'now': c = 50 * (30 / d) ** .1 * min(1, 72 / d) ** .25 / 1.1; return lambda S: np.where(S > c, (S / c) ** 3, (S / c) ** 5) / 2e6
    if kind == '36*': c = 40 * (30 / d) ** .25 / 1.15; k = c * .2 ** (1 / 3); return lambda S: np.where(S > k, (S / k) ** 3, (S / k) ** 5) / 1e7
    c = 50 * (30 / d) ** .25 / 1.15; k = c * .4 ** (1 / 3); e = k * .05 ** .2; return lambda S: np.where(S > k, (S / k) ** 3, np.where(S > e, (S / k) ** 5, 0)) / 5e6
def kappa(d): return .5 + .5 * (1 - math.log(d / 36) / math.log(150 / 36))  # share of stud bending that counts, formula 43
def damage(stress, one, Zm_w, dZ, n):  # stress(Z) MPa; Zm_w: mean pull and share of time, weight included; dZ ranges of the pull, n how many of each in the life
    return float(sum(w * np.sum(n * one(np.maximum(np.abs(stress(Zm + dZ / 2) - stress(Zm - dZ / 2)), 1e-6))) for Zm, w in Zm_w))
class Joint:
    """Everything one ring joint is asked, in one place, for the sizing and for the report."""
    def __init__(s, L, f, Dm):
        s.f, s.q, s.Dm = f, seg(f), Dm; q, z = s.q, f['z']; D = L['D']; A, I = ring(f['lo']['od'], q['t'] / 1000); s.W = I / (f['lo']['od'] / 2); ks = [c for S_ in L['sections'] for c in S_['cans']] + L['tp_cans']; s.N = Dm.N(z, ks); s.Zdw = -s.N / f['n']; s.FV = held(q)
        s.Zd = Dm.M(z) / s.W / 1e6 * q['t'] * q['c'] - .9 * s.N / f['n']; s.R, s.mode, s.modes = strength(q); s.util = s.Zd / s.R; ref = json.loads((ROOT / 'reference/iea15.json').read_text())['performance']['rows']; k = D['site']; U = np.arange(3.5, 25.5, 1.0); w = np.exp(-((U - .5) / k['weibull_A_m_s']) ** k['weibull_k']) - np.exp(-((U + .5) / k['weibull_A_m_s']) ** k['weibull_k']); T = np.interp(U, [r[0] for r in ref], [r[7] for r in ref]) * 1e6 * L['s'] ** 2
        over = Dm.mass['overhang_Nm']  # wind bends the tower one way, the nacelle's forward weight the other; near the top the weight wins and the lee side is the pulled one, so both sides are run
        s.sides = [[(g * (t * (Dm.hub - z) - over) / s.W / 1e6 * q['t'] * q['c'] + s.Zdw, w_) for t, w_ in zip(T, w)] for g in (1, -1)]; s.dZ = [(R / s.W / 1e6 * q['t'] * q['c'], n) for R, n in Dm.cycles(z).values()]  # both loads, the worse one counts
    def both(s, stress, kind): one = line(kind, s.q['d']); return max(damage(stress, one, Zm, *d) for Zm in s.sides for d in s.dZ)
    def now(s, gap=0, arc=30): F, M = seidel(s.q, s.FV, s.Zdw, gap, arc); k = kappa(s.q['d']); return s.both(lambda Z: F(Z) / s.q['As'] + k * M(Z) / s.q['Wb'], 'now')
    def old(s, gap=0, arc=30, kind='2005'): g = gap_pull(s.q, gap, arc); return s.both(lambda Z: scurve(s.q, s.FV, Z + g)[0] / s.q['As'], kind)
    def solver(s, cv, gap=0, arc=30, kind='now'):  # curve from segment_fe: pull, bolt force, stud bending
        Z, F, M = cv; g = gap_pull(s.q, gap, arc); k = kappa(s.q['d']) if kind == 'now' else 1; S = F / s.q['As'] + k * np.abs(M) / s.q['Wb']; end = (S[-1] - S[-2]) / (Z[-1] - Z[-2]); return s.both(lambda v: np.where(v + g > Z[-1], S[-1] + end * (v + g - Z[-1]), np.interp(v + g, Z, S)), kind)
    def worst(s, u1): return max((s.now(gap_design(s.f['lo']['od'], u1, a), a), a) for a in ARCS)  # at the gaps that the flatness on the drawing lets through
    def limit(s, fn, arc):  # gap that uses up exactly one life; 0 when even a flat joint does not live
        if fn(0, arc) >= 1: return 0.0
        lo, hi = 0.0, 8.0
        for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if fn(m, arc) < 1 else (lo, m)
        return hi
def keeps(j, Dm):  # does the extreme gust stretch bolt or flange for good and leave the joint slack: IEC final draft formulas 29 to 31, unfactored load; both must stay under 1
    q = j.q; Z = Dm.M(j.f['z']) / 1.35 / j.W / 1e6 * q['t'] * q['c'] + j.Zdw; F, _ = seidel(q, q['Fp'], j.Zdw, 0, 30); return float(F(np.array(Z))) / (.85 * 900 * q['As']), 1.2 * Z / j.modes['D']
def fe_curve(n, q, tag=None):  # solver curve, only if it was run for this very joint
    p = HERE / f"segment_fe/curve_{tag or 'F1_tower_base'}_{DESIGN}_{n}.csv"
    if not p.exists(): return None
    r = list(csv.DictReader(l for l in open(p) if not l.startswith('#'))); k = json.loads(open(p).readline()[1:]); same = all(abs(k[x] - q[x]) < .02 * max(1, abs(q[x])) for x in ('d', 't', 'to_shell', 'to_edge', 'tf', 'c')); return tuple(np.array([float(x[c]) for x in r]) * m for c, m in (('shell_pull_kN', 1e3), ('bolt_fe_kN', 1e3), ('stud_bending_fe_kNm', 1e6))) if same else None
def test_levers():
    """Pull hard enough and the joint is open: then the bolt must carry exactly what the lever balance about the pry point says, worked here from the drawing and not from scurve()."""
    q = dict(to_shell=140.0, to_edge=130.0, p=.15); FV = 2.5e6; _, _, ZII = scurve(q, FV, 0.0); Z = 1.5 * ZII; pry = .7 * 130.0  # pry point: 91 mm from the bolt, on the far side from the shell
    balance = Z * (pry + 140.0) / pry; got = float(scurve(q, FV, Z)[0]); assert abs(got / balance - 1) < 1e-9, f'levers swapped again: bolt force {got:.0f} N, lever balance {balance:.0f} N'
    wide = float(scurve(dict(q, to_edge=200.0), FV, Z)[0]); assert wide < got, 'a wider inner edge must ease the bolt'
    F, _ = seidel(dict(q, As=4344, Cs=2.3e6, tf=200., c=190., edge_eff=130., bend=1e-9, t=40., ro=5000.), FV, -3e5, .5, 30); assert abs(float(F(np.array(-3e5))) / FV - 1) < 1e-9 and float(F(np.array(1.5e6))) > float(F(np.array(9e5))) > 1.02 * FV  # starts at the preload under dead weight and climbs. The printed curve dips by under 1% near zero; that is its shape, not ours
if __name__ == '__main__':
    test_levers(); print('levers: right way round'); L = layout(); Dm = Demand(L); s = L['s']; u1 = L['G']['flange_flatness_mm_per_m']; out, rows, gaps = {}, [], []; J = {f['id']: Joint(L, f, Dm) for f in L['flanges']}
    for id, j in J.items():
        q = j.q; w, arc = j.worst(u1); fz = .025 / (1 / q['Cs'] + 1 / q['Cd']); press = 1.05 * q['Fp'] * 1.1 / (math.pi / 4 * (q['wod'] ** 2 - q['dh'] ** 2))
        kb, kf = keeps(j, Dm)
        row = dict(id=id, z=j.f['z'], bolt=f"M{q['d']}", n=q['n'], Mk_MNm=Dm.M(j.f['z']) / 1.35e6, Zd_kN=j.Zd / 1e3, R_kN=j.R / 1e3, mode=j.mode, util=j.util, preload_kN=q['Fp'] / 1e3, embedding_loss_kN=fz / 1e3, load_factor=q['p'], to_shell_mm=q['to_shell'], to_edge_mm=q['to_edge'], washer_pressure_MPa=press, damage_no_gap=j.now(), damage_at_drawing_flatness=w, worst_gap_arc_deg=arc, damage_2005_no_gap=j.old(), damage_36star_no_gap=j.old(kind='36*'), damage_old_curve_new_line=j.old(kind='now'), gap_limit_30_mm=j.limit(j.now, 30), preload_kept_bolt=kb, preload_kept_flange=kf)
        rows.append(row); print(f"{id:14s} {row['bolt']} x {q['n']}: strength {100 * j.util:.0f}% (mode {j.mode}), fatigue flat {row['damage_no_gap']:.3f}, at {u1} mm/m {w:.3f} (arc {arc}); preload kept: bolt {100 * kb:.0f}%, flange {100 * kf:.0f}%; older method: 2005 line {row['damage_2005_no_gap']:.2f}, 36* {row['damage_36star_no_gap']:.2f}")
        for a in ARCS: gaps += [[id, f"M{q['d']}", a, g, round(gap_pull(q, g, a) / 1e3, 1), f'{j.now(g, a):.4g}', f'{j.old(g, a):.4g}'] for g in GAPS]
    b = J['F1_tower_base']; out['base_gap_limit_hand_mm'] = {str(a): b.limit(b.now, a) for a in ARCS}; out['base_gap_limit_2005_mm'] = {str(a): b.limit(b.old, a) for a in ARCS}; out['drawing_gap_mm'] = {str(a): gap_design(b.f['lo']['od'], u1, a) for a in ARCS}; out['gap_pull_kN_per_mm'] = {str(a): gap_pull(b.q, 1, a) / 1e3 for a in ARCS}
    for id in ('F0_pile_tp', 'F1_tower_base'):
        for n_ in (4, 6):
            cv = fe_curve(n_, J[id].q, id)
            if cv is None: continue
            j = J[id]; sv = lambda g, a: j.solver(cv, g, a); Z = np.linspace(0, cv[0][-1], 6); F, M = seidel(j.q, j.FV, 0.0, 0, 30); fe = dict(limit_mm={str(a): j.limit(sv, a) for a in ARCS}, damage={str(a): {str(g): sv(g, a) for g in GAPS} for a in ARCS}, damage_at_drawing_flatness=max(sv(gap_design(j.f['lo']['od'], u1, a), a) for a in ARCS), side_by_side=[dict(pull_kN=z / 1e3, extra_solver_kN=(np.interp(z, cv[0], cv[1]) - cv[1][0]) / 1e3, extra_now_kN=float(F(z) - F(0.0)) / 1e3, extra_2005_kN=float(scurve(j.q, j.FV, z)[0]) / 1e3 - j.FV / 1e3, bending_solver_kNm=float(np.interp(z, cv[0], cv[2])) / 1e6, bending_now_kNm=float(M(z)) / 1e6) for z in Z]); out[f"{id}_solver_mesh{n_}"] = fe
            print(f'  {id} solver, mesh {n_}: gap limits', {k: round(v, 2) for k, v in fe['limit_mm'].items()}, 'flat', round(fe['damage']['30']['0'], 3), 'at drawing flatness', round(fe['damage_at_drawing_flatness'], 3)); [print('   ', {k: round(v, 2) for k, v in r.items()}) for r in fe['side_by_side']]
    best = out.get('F1_tower_base_solver_mesh6') or out.get('F1_tower_base_solver_mesh4'); out['base_gap_limit_mm'] = best['limit_mm'] if best else out['base_gap_limit_hand_mm']; out['base_gap_limit_from'] = 'solver curve' if best else 'hand curve (Seidel)'; print('base gap limits by', out['base_gap_limit_from'], {k: round(v, 2) for k, v in out['base_gap_limit_mm'].items()}, 'hand', {k: round(v, 2) for k, v in out['base_gap_limit_hand_mm'].items()}, 'allowed by the drawing', {k: round(v, 2) for k, v in out['drawing_gap_mm'].items()})
    q = b.q; t_ = L['sections'][0]['cans'][0]['t']; out['base_butt_weld'] = dict(range_MPa=Dm.DEL(L['tb']) / b.W / 1e6, category=90 * (25 / q['t']) ** .2, damage=tower_weld(L['od'](L['tb']), t_, t_, Dm, L['tb']), note='category 90, slope 3 then 5, no cut-off, factor 1.15'); print('  shell weld at the base:', out['base_butt_weld'])
    with open(csv_path('flange_checks'), 'w', newline='') as fh: w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows([{k_: round(v, 4) if isinstance(v, float) else v for k_, v in r.items()} for r in rows])
    with open(csv_path('gap_fatigue'), 'w', newline='') as fh: w = csv.writer(fh); w.writerow('flange,bolt,gap_arc_deg,gap_mm,shell_pull_left_kN_per_bolt,damage_25_years,damage_25_years_2005_method'.split(',')); w.writerows(gaps)
    out['shim_above_mm'] = {str(a): math.floor(10 * min(out[k][str(a)] for k in ('base_gap_limit_hand_mm', 'base_gap_limit_2005_mm', 'base_gap_limit_mm'))) / 10 for a in ARCS}  # the lowest of the three readings: solver, Seidel, and the older curve on the harsh 2005 line
    print('shim the base joint above', out['shim_above_mm'], 'mm')
    out['DEL_tower_base_MNm'] = Dm.DEL(L['tb']) / 1e6; out['joints'] = {r['id']: r for r in rows}; save('flange', out)
