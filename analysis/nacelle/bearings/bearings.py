#!/usr/bin/env python3
"""Main bearing choice for the rebuilt 15 MW direct drive turbine.

  python loads.py       writes loads.json (load spectrum at the hub; swap it for OpenFAST results when they exist)
  python bearings.py    writes results.json (what the CAD reads), tables.json (all options, all sweeps) and three SVG plots

Hand calculation first (statics and ISO 281), then the lamina model of slice_model.py. Everything scales with build/derived.json.
"""
import json, os, sys
import numpy as np
from slice_model import *
import loads as LD
HERE = os.path.dirname(os.path.abspath(__file__)); G = 9.80665; H_YEAR = 8766.0
D = json.load(open(os.path.join(HERE, '../../../build/derived.json'))); S = D['scale']; YEARS = D['life_years']
DES = json.load(open(os.path.join(HERE, 'design.json'))); CADF = os.path.join(HERE, '../../../cad/nacelle/design.json'); CAD = json.load(open(CADF)) if os.path.exists(CADF) else {}
dv = lambda k: CAD[k]['value'] if k in ('nose_wall', 'shaft_wall') and k in CAD else DES[k]['value']
TILT = np.radians(D['geometry']['tilt_deg']); HUB = -D['geometry']['overhang_m'] * 1e3; FLANGE = HUB + D['geometry']['hub_radius_m'] * 1e3
GEN, BASE = -6550 * S, -5030 * S; REF1, REF2 = FLANGE + D['shaft']['hub_to_mb_m'] * 1e3, FLANGE + (D['shaft']['hub_to_mb_m'] + D['shaft']['mb_to_mb_m']) * 1e3
ATH = 12e-6; WARN = []


def warn(t): WARN.append(t); print('\n' + '!' * 100 + f'\n!!! {t}\n' + '!' * 100 + '\n')


# ---------------------------------------------------------------- load cases
def spectrum(o):
    """each wind bin becomes 27 cases: thrust, tilt and yaw moment at minus, zero and plus 1.73 standard deviations (Gauss weights 1/6, 2/3, 1/6)"""
    k, p = np.array([-3**.5, 0, 3**.5]), np.array([1, 4, 1]) / 6; T, M, w, n = [], [], [], []
    for b in o['bins']:
        for i in range(3):
            for j in range(3):
                for l in range(3):
                    T.append(b['T_mean_N'] + k[i] * b['T_std_N']); M.append((b['Mtilt_mean_Nm'] + k[j] * b['Mtilt_std_Nm'], b['Myaw_mean_Nm'] + k[l] * b['Myaw_std_Nm']))
                    w.append(b['fraction_of_time'] * p[i] * p[j] * p[l]); n.append(b['rpm'])
    return np.array(T), np.array(M) * 1e3, np.array(w), np.array(n)


def extremes(o): e = o['extreme']; return np.array([x['T_N'] for x in e]), np.array([(x['Mtilt_Nm'], x['Myaw_Nm']) for x in e]) * 1e3


def load_vector(d, o, T, M, wf=1.0):
    z = np.zeros(len(T)); f = d.loadvec(np.c_[T, z, z], M, HUB)
    for m in o['masses']:
        W = m['kg'] * G * wf; f = f + d.loadvec(np.array([[W * np.sin(TILT), 0, -W * np.cos(TILT)]]), np.zeros((1, 2)), m['station_m'] * 1e3)
    return f


# ---------------------------------------------------------------- hand calculation
def hand(o, T, M, x1, x2, wf=1.0):
    """two supports at stations x1 and x2 (pressure centres): radial forces on each, and the axial push along the shaft"""
    W = np.array([m['kg'] for m in o['masses']]) * G * wf; xm = np.array([m['station_m'] for m in o['masses']]) * 1e3
    R1 = ((W * np.cos(TILT) * (x2 - xm)).sum() - M[:, 0]) / (x2 - x1); R2 = W.sum() * np.cos(TILT) - R1; Y = M[:, 1] / (x2 - x1)
    return np.hypot(R1, Y), np.hypot(R2, Y), T + W.sum() * np.sin(TILT)


def P_taper(Fr, Fa, a): e = 1.5 * np.tan(a); return np.where(Fa > e * Fr, 0.4 * Fr + 0.4 / np.tan(a) * Fa, Fr)
def P_double(Fr, Fa, a):
    if a == 0: return Fr
    e = 1.5 * np.tan(a); return np.where(Fa > e * Fr, 0.67 * Fr + 0.67 / np.tan(a) * Fa, Fr + 0.45 / np.tan(a) * Fa)
def L10y(C, P, w, n): return 1 / (w * n * 60 * H_YEAR * (P / C)**(10 / 3) / 1e6).sum()
def pair(Fr1, Fr2, K, a):
    """axial load in each row of an O arrangement without preload; the weather and the weight push the outer rings downwind, onto row 2"""
    s1, s2 = Fr1 * np.tan(a) / 0.8, Fr2 * np.tan(a) / 0.8; Fa1 = np.maximum(s1, s2 - K); return Fa1, Fa1 + K


def hand_option(opt, o):
    T, M, w, n = spectrum(o); out = []
    if opt['hand'] == 'pair':
        r1, r2 = opt['rows']; a = r1['alpha']; x1, x2 = r1['x'] - r1['Dp'] / 2 * np.tan(a), r2['x'] + r2['Dp'] / 2 * np.tan(a); F1, F2, K = hand(o, T, M, x1, x2); A1, A2 = pair(F1, F2, K, a)
        for r, F, A in ((r1, F1, A1), (r2, F2, A2)):
            q = 4.08 * F / (r['Z'] * np.cos(a)) / r['Lwe']; pk = np.sqrt(q.max() * E / (1 - NU**2) / (np.pi * r['Dw'] * (1 - r['gm'])))
            out.append(dict(C_MN=r['C'] / 1e6, C0_MN=r['C0'] / 1e6, Fr_mean_MN=(w @ F) / w.sum() / 1e6, Fr_max_MN=F.max() / 1e6, Fa_mean_MN=(w @ A) / w.sum() / 1e6, L10_years=L10y(r['C'], P_taper(F, A, a), w, n), peak_MPa=pk, Fa_over_Fr_mean=(w @ (A / F)) / w.sum()))
        return out, (x2 - x1)
    xa, xb = (np.mean([r['x'] for r in grp]) for grp in opt['groups']); F1, F2, K = hand(o, T, M, xa, xb)
    for rows, F, A in ((opt['groups'][0], F1, K if opt['locating'] == 0 else 0 * K), (opt['groups'][1], F2, K if opt['locating'] == 1 else 0 * K)):
        r = rows[0]; C = rating_C(opt['bm'][rows is opt['groups'][1]], len(rows), r['Lwe'], r['Dw'], r['Z'], r['alpha'], r['Dp']); ratio = A / F
        out.append(dict(C_MN=C / 1e6, C0_MN=len(rows) * r['C0'] / 1e6, Fr_mean_MN=(w @ F) / w.sum() / 1e6, Fr_max_MN=F.max() / 1e6, Fa_mean_MN=(w @ A) / w.sum() / 1e6, L10_years=L10y(C, P_double(F, A, r['alpha']), w, n),
                        Fa_over_Fr_mean=(w @ ratio) / w.sum(), Fa_over_Fr_above_0p35_share_of_time=float(w[ratio > 0.35].sum() / w.sum())))
    return out, xb - xa


# ---------------------------------------------------------------- lamina model
def drive(opt, kring=None):
    d = Drive(opt['rows'], FLANGE, GEN, BASE, opt['shaft'], opt['nose'], kring)
    if opt['preload']: d.set_preload(opt['preload'])
    return d


def lamina(opt, o, dT=0.0, kring=None, detail=False, d=None, lean=0.0):
    """dT = nose minus shaft (K): grows the inner rings radially and moves them apart along the shaft; lean = tilt error of the upwind inner seat, rad"""
    d = d or drive(opt, kring); base = list(d.pre); rows = opt['rows']; T, M, w, n = spectrum(o); mid = sum(r['x'] for r in rows) / len(rows)
    d.pre = [p + ATH * dT * (r['Dp'] / 2 * np.cos(r['alpha']) - r['big'] * (r['x'] - mid) * np.sin(r['alpha'])) for r, p in zip(rows, base)]
    if lean: d.pre[0] = d.pre[0] + (rows[0]['B'][:, 3] * lean).reshape(rows[0]['Z'], rows[0]['ns'])
    q = d.solve(load_vector(d, o, T, M)); W = d.lamina_loads(q); res = []
    Te, Me = extremes(o); We = d.lamina_loads(d.solve(load_vector(d, o, Te, Me, o['extreme'][0]['weight_factor'])))
    for i, r in enumerate(rows):
        L, p = life_and_stress(r, W[i]); Q = W[i].sum(2); Qe = We[i].sum(2); pe = life_and_stress(r, We[i])[1]
        res.append(dict(L10r_years=1 / (w * n * 60 * H_YEAR / (L * 1e6)).sum(), peak_MPa=p.max(), peak_extreme_MPa=pe.max(), loaded_share=(w @ (Q > 0).mean(1)) / w.sum(), roller_peak_kN=Q.max() / 1e3, roller_peak_extreme_kN=Qe.max() / 1e3,
                        all_loaded_share_of_time=w[(Q > 0).all(1)].sum() / w.sum(), axial_max_MN=Q.sum(1).max() * np.sin(r['alpha']) / 1e6, axial_extreme_MN=Qe.sum(1).max() * np.sin(r['alpha']) / 1e6,
                        axial_mean_MN=(w @ Q.sum(1)) / w.sum() * np.sin(r['alpha']) / 1e6, ring_tilt_mrad=1e3 * np.abs(np.hypot(*(q[:, r['ia'][3:]] - q[:, r['ib'][3:]]).T)).max()))
    d.pre = base
    if detail: return res, d, q, W, (T, M, w, n)
    return res


def together(rs, key='L10r_years'): return sum(x[key]**(-9 / 8) for x in rs)**(-8 / 9)


# ---------------------------------------------------------------- the four options
# clamp ring at scale 1: stud circle, where the push lands on the nose end and on the inner ring (drive_check.py)
R_STUD, R_HEEL, R_TOE = 1367, 1258, 1456
CLAMP_LEVER = 1 + (R_TOE - R_STUD) / (R_STUD - R_HEEL)
def stations(g, front=160.0, rear=260.0):
    """roller middles as far apart as the space allows: the rings end 160 mm behind the hub face and 260 mm before the nose flange (150 mm thick, ends at the bedplate face), as design.json says"""
    end = max(g['xi'][1], g['xo'][1]); back = -5000 * S / np.cos(TILT) - 150 * S; return FLANGE + front * S + end, back - rear * S - end


def sized(Dp, Dw, Lw, Z, o):
    """one size of option C at its own stations: ring, mass, life by hand and by the lamina model"""
    g = taper(Dp * S, Dw * S, Lw * S, dv('contact_angle'), 14 * S, 40 * S, 18 * S, 50 * S, 50 * S, Z); a, b = stations(g); op = option_C(Dp=Dp, Dw=Dw, Lw=Lw, x1=a / S, x2=b / S, Z=g['Z']); h, l = hand_option(op, o)[0], lamina(op, o)
    return dict(life_hand=together(h, 'L10_years'), life_lamina=together(l), hand=[x['L10_years'] for x in h], lamina=[x['L10r_years'] for x in l], od=g['od'], bore=g['bore'], width=g['T'], Z=g['Z'], mass_each_kg=g['mass'], pair_kg=2 * g['mass'], C_MN=op['rows'][0]['C'] / 1e6, stations=[a, b])


def option_C(a=None, x1=None, x2=None, Dp=None, Dw=None, Lw=None, F0=None, ns=10, Z=None):
    a = a or dv('contact_angle'); g = taper((Dp or dv('pitch_diameter')) * S, (Dw or dv('roller_diameter')) * S, (Lw or dv('roller_length')) * S, a, 14 * S, 40 * S, 18 * S, 50 * S, 50 * S, Z or (None if Dp or Dw or Lw else dv('roller_count')))
    rows = [make_row(g, (x1 or dv('station_mb1')) * S, -1, 1.1, ns), make_row(g, (x2 or dv('station_mb2')) * S, 1, 1.1, ns)]
    return dict(name='C two single row tapered, O', rows=rows, groups=[[rows[0]], [rows[1]]], hand='pair', shaft=(g['od'] + 2 * dv('shaft_wall') * S, dv('shaft_wall') * S), nose=(g['bore'], dv('nose_wall') * S), preload=dv('preload') * S**2 if F0 is None else F0 * S**2, geo=g, mass=2 * g['mass'])


def option_D(Dw=160, Lw=400, Dp=4400, x=-7520, ns=10, F0=None):
    g = taper(Dp * S, Dw * S, Lw * S, 45, 12 * S, 30 * S, 15 * S, 45 * S, 45 * S); h = g['Lw'] / 2 * np.cos(g['beta']) + g['Dw'] * .35 + 15 * S
    rows = [make_row(g, x * S - h, -1, 1.1, ns), make_row(g, x * S + h, 1, 1.1, ns)]
    return dict(name='D one double row tapered moment bearing', rows=rows, groups=[rows], hand='pair', shaft=(g['od'] + 200 * S, 100 * S), nose=(g['bore'], 100 * S), preload=(dv('preload') if F0 is None else F0) * S**2, geo=g, mass=2 * g['mass'])


def option_A(ns=14):
    g = taper(2350 * S, 65 * S, 115 * S, 25, 8 * S, 20 * S, 12 * S, 25 * S, 25 * S); b = simple('barrel', 2500 * S, 135 * S, 165 * S, 10, 10 * S)
    r = [make_row(g, REF1 - 70 * S, -1, 1.1, ns), make_row(g, REF1 + 70 * S, 1, 1.1, ns), make_row(b, REF2 - 95 * S, -1, 1.15, ns), make_row(b, REF2 + 95 * S, 1, 1.15, ns)]
    return dict(name='A report: double tapered + spherical', rows=r, groups=[r[:2], r[2:]], hand='two', locating=0, bm=(1.1, 1.15), shaft=(3000 * S, 100 * S), nose=(2200 * S, 100 * S), preload=2e5 * S**2, mass=(2230 + 5664) * S**3)


def option_B(ns=14):
    c = simple('toroid', 2500 * S, 135 * S, 480 * S, 0, 10 * S); b = simple('barrel', 2500 * S, 135 * S, 100 * S, 10, 10 * S)
    r = [make_row(c, REF1, -1, 1.15, ns), make_row(b, REF2 - 60 * S, -1, 1.15, ns), make_row(b, REF2 + 60 * S, 1, 1.15, ns)]
    return dict(name='B YAML: CARB + spherical', rows=r, groups=[r[:1], r[1:]], hand='two', locating=1, bm=(1.15, 1.15), shaft=(3000 * S, 100 * S), nose=(2200 * S, 100 * S), preload=0, mass=(48092 + 13479.3) * S**3)


def option_E(ns=14):
    """the self aligning types given the same stations and the same ring space as C; no maker lists them (largest listed bores 1700 and 1800 mm)"""
    c = simple('toroid', 3415 * S, 215 * S, 370 * S, 0, 10 * S); b = simple('barrel', 3415 * S, 215 * S, 178 * S, 10, 10 * S); x1, x2 = dv('station_mb1') * S, dv('station_mb2') * S
    r = [make_row(b, x1 - 105 * S, -1, 1.15, ns), make_row(b, x1 + 105 * S, 1, 1.15, ns), make_row(c, x2, -1, 1.15, ns)]
    return dict(name='E spherical + CARB in the space of C', rows=r, groups=[r[:2], r[2:]], hand='two', locating=0, bm=(1.15, 1.15), shaft=(4220 * S, 120 * S), nose=(2850 * S, 200 * S), preload=0, mass=2 * 0.75 * np.pi / 4 * (3.98**2 - 2.85**2) * 0.45 * 7850 * S**3)


# ---------------------------------------------------------------- oil film, friction, fits
def nu_at(T, v40, v100):
    L = lambda v: np.log10(np.log10(v + 0.7)); B = (L(v40) - L(v100)) / (np.log10(373.15) - np.log10(313.15)); return 10**(10**(L(v40) - B * (np.log10(T + 273.15) - np.log10(313.15)))) - 0.7


def film(g, rpm, nu, q_line, Ra=(0.4, 0.2)):
    """Dowson-Higginson least film for line contact at the inner race, fully fed; q_line N/mm; returns film (um), lambda"""
    om = rpm * np.pi / 30; gm = g['Dw'] * np.cos(g['alpha']) / g['Dp']; R = g['Dw'] / 2 * (1 - gm) / 1e3; u = g['cage_ratio'] * om * g['race_in_mid'] / 1e3
    Ep = E / (1 - NU**2) * 1e6; eta = nu * 1e-6 * 860; al = 2.2e-8; h = 2.65 * R * (eta * u / (Ep * R))**.7 * (al * Ep)**.54 * (q_line * 1e3 / (Ep * R))**-.13
    return h * 1e6, h * 1e6 / (1.25 * np.hypot(*Ra))


def a_iso(kap, eC, Cu, P):
    k = min(kap, 4.0); f = 1.5859 - (1.3993 / k**.054381 if k < .4 else 1.2348 / k**.19087 if k < 1 else 1.2348 / k**.071739); x = 1 - f * (eC * Cu / P)**.4
    return float(min(50, 0.1 * x**-9.185)) if x > 0 else 50.0


def iso_dev(Dn):
    """ISO 286 rules for large sizes (um); above 3150 mm the same rules are carried on, as DIN 7172 does"""
    i = 0.004 * Dn + 2.1; t6, t7 = 10 * i, 16 * i; p = 0.072 * Dn + 37.8; s = t7 + 0.4 * Dn; return dict(IT6=t6, IT7=t7, g=2.5 * Dn**.34, p=p, r=np.sqrt(p * s), s=s)


def shrink(d_, delta, di, do, Es=E):
    """two rings, thin enough for plane stress: joint diameter d_, interference delta on the diameter, bore of the inner part, outside of the outer part"""
    ci, co = (d_**2 + di**2) / (d_**2 - di**2) - NU, (do**2 + d_**2) / (do**2 - d_**2) + NU; p = delta / (d_ * (ci + co) / Es)
    return dict(p=p, hoop_outer=p * (do**2 + d_**2) / (do**2 - d_**2), hoop_inner_bore=-2 * p * d_**2 / (d_**2 - di**2), bore_shrink=2 * p * di * d_**2 / (d_**2 - di**2) / Es)


# ---------------------------------------------------------------- main
def main():
    lp = os.path.join(HERE, 'loads.json'); o = json.load(open(lp)) if os.path.exists(lp) else {}
    if o.get('source', 'loads.py') == 'loads.py': LD.build(); o = json.load(open(lp))   # own loads are always rebuilt, loads from another source are kept
    elif abs(o['scale'] - S) > 1e-6: raise SystemExit(f'loads.json comes from {o["source"]} at scale {o["scale"]}, the machine is at scale {S}: make new loads first')
    else: print(f'loads taken from {o["source"]}; the turbulence and shear sweeps still use loads.py')
    tab = {}
    opts = [option_A(), option_B(), option_C(ns=14), option_D(ns=14), option_E()]; opS = option_C(); print(f'scale {S:.3f}; one load case has {opts[2]["rows"][0]["Z"]} rollers x {opts[2]["rows"][0]["ns"]} slices per row\n'); keep = None
    print(f'{"option":42s}{"mass t":>7s}{"lever m":>8s} | per bearing: hand L10, lamina L10r (years), peak pressure normal and extreme (MPa)')
    for op in opts:
        h, lever = hand_option(op, o); det = lamina(op, o, detail=True); res = det[0]; k = 0; line = []
        if op is opts[2]: keep = (h, lever, det)
        for gi, grp in enumerate(op['groups']):
            rr = res[k:k + len(grp)]; k += len(grp); hh = h if op['hand'] == 'pair' and len(op['groups']) == 1 else [h[gi]]
            line.append(dict(L10_hand=together(hh, 'L10_years'), L10r=together(rr), peak_MPa=max(x['peak_MPa'] for x in rr), peak_extreme_MPa=max(x['peak_extreme_MPa'] for x in rr), rows=rr, hand=hh))
        op['line'] = line; tab[op['name']] = dict(mass_kg=op['mass'], lever_mm=lever, bearings=line, life_all=together(line, 'L10r'), life_all_hand=together(line, 'L10_hand'))
        print(f'{op["name"]:42s}{op["mass"]/1e3:7.1f}{lever/1e3:8.2f} | ' + ' | '.join(f'{x["L10_hand"]:7.2f} {x["L10r"]:7.2f} {x["peak_MPa"]:5.0f} {x["peak_extreme_MPa"]:5.0f}' for x in line) + f' || all {together(line, "L10r"):.2f}')
    opC, (hC, leverC, (resC, dC, qC, WC, (T, M, w, n))) = opts[2], keep; g = opC['geo']; r1, r2 = opC['rows']
    for nm, x in zip(('mb1 upwind', 'mb2 downwind'), resC):
        lo = min(x['L10r_years'], hC[0 if nm[2] == '1' else 1]['L10_years'])
        if lo < YEARS: warn(f'LIFE OF {nm} IS {lo:.1f} YEARS (lower of hand and lamina model), UNDER THE {YEARS} YEAR TARGET')
    for nm, L, t in (('BY HAND', together(hC, 'L10_years'), YEARS), ('IN THE LAMINA MODEL', together(resC), YEARS * 1.2)):
        if L < t: warn(f'LIFE OF BOTH ROWS TOGETHER {nm} IS {L:.1f} YEARS, UNDER THE TARGET OF {t:.0f}')
    end = max(g['xi'][1], g['xo'][1]); room = [r1['x'] - end - FLANGE, -5000 * S / np.cos(TILT) - 150 * S - r2['x'] - end]; tab['room_beyond_the_rings_mm'] = room
    if room[0] < 159 * S or room[1] < 259 * S: warn(f'ROOM FOR THE SEALS BEYOND THE RINGS IS {room[0]:.0f} AND {room[1]:.0f} mm, WANTED {160 * S:.0f} AND {260 * S:.0f}')
    # checks of the statics: lamina model against hand
    chk = []
    for i, r in enumerate((r1, r2)):
        Q = WC[i].sum(2); rad = np.hypot(Q @ np.cos(r['phi']), Q @ np.sin(r['phi'])) * np.cos(r['alpha']); chk.append((w @ rad) / w.sum() / 1e6)
    tab['check_hand_against_code'] = dict(mean_radial_hand_MN=[h['Fr_mean_MN'] for h in hC], mean_radial_code_MN=chk, L10_hand=[h['L10_years'] for h in hC], L10r_code=[x['L10r_years'] for x in resC], peak_hand=[h['peak_MPa'] for h in hC], peak_code=[x['peak_MPa'] for x in resC],
        crown_and_lean_factor_on_pressure=[float(np.sqrt((lambda k: W_[k].max() / W_[k].mean())(np.unravel_index(W_.sum(2).argmax(), W_.shape[:2])))) for W_ in WC], axial_mean_MN=[x['axial_mean_MN'] for x in resC])
    nop = lamina(option_C(F0=1e3 / S**2), o); tab['without_preload'] = [x['L10r_years'] for x in nop]
    # the same row, plain radial load over half the ring: lamina model against the ISO 281 formula, at the load level of the upwind row
    r = make_row(g, 0., 1, 1.1, 28); u = np.zeros((40, 11)); u[:, 2] = -np.linspace(.03, .3, 40) * S; ww = r['cs'] * np.clip((u @ r['B'].T).reshape(40, r['Z'], r['ns']) - 2 * r['crown'], 0, None)**(10 / 9); Lm = life_and_stress(r, ww)[0]
    Fr = -(ww.sum(2) @ np.sin(r['phi'])) * np.cos(r['alpha']) * -1; Fr = np.abs(Fr); ratio = Lm / (r['C'] / Fr)**(10 / 3); tab['lamina_over_ISO_plain_radial'] = {f'C/P {cp}': float(np.interp(-cp, -r['C'] / Fr, ratio)) for cp in (4, 5, 7, 10, 20)}
    def with_hub(kg): z = json.loads(json.dumps(o)); z['masses'][1]['kg'] = kg; return z
    hubs = [69e3, 190e3, 230e3, 270e3, 300e3, 330e3, 400e3]; hl = [[hand_option(opC, with_hub(k * S**3))[0][0]['L10_years'], lamina(opS, with_hub(k * S**3))[0]['L10r_years']] for k in hubs]; tab['hub_mass'] = {f'{k/1e3:.0f} t': v for k, v in zip(hubs, hl)}
    tab['hub_mass_for_target_life_t'] = [float(np.interp(-YEARS, [-v[j] for v in hl], hubs) / 1e3) for j in (0, 1)]
    both = [together(hand_option(opC, with_hub(k * S**3))[0], 'L10_years') for k in hubs]; tab['hub_mass_both_rows_by_hand'] = {f'{k/1e3:.0f} t': v for k, v in zip(hubs, both)}; tab['hub_mass_for_target_life_both_rows_by_hand_t'] = float(np.interp(-YEARS, [-v for v in both], hubs) / 1e3)
    def with_shaft(kg): z = json.loads(json.dumps(o)); z['masses'][3]['kg'] += kg * S**3; return z
    tab['heavier_shaft'] = {f'+{k} t': dict(hand=together(hand_option(opC, with_shaft(k * 1e3))[0], 'L10_years'), lamina=together(lamina(opS, with_shaft(k * 1e3)))) for k in (0, 10, 20)}
    sz = (dv('pitch_diameter'), dv('roller_diameter'), dv('roller_length'), dv('roller_count')); tab['size_steps'] = {nm: sized(*q, o) for nm, q in (('as chosen', sz), ('rollers 20 mm shorter', (sz[0], sz[1], sz[2] - 20, sz[3])), ('pitch circle 100 mm smaller', (sz[0] - 100, sz[1], sz[2], sz[3] - 2)), ('pitch circle 100 mm bigger', (sz[0] + 100, sz[1], sz[2], sz[3] + 2)),
        ('no rollers over 2.5 times their diameter, largest circle', (3700, 160, 400, None)), ('180 mm rollers, smallest ring', (3200, 180, 500, None)), ('180 mm rollers, 2.5 times the diameter long', (3450, 180, 450, None)), ('size before the hub was drawn', (3200, 160, 360, 57)))}
    ref = {}
    for ns in (8, 14, 28, 56): ref[ns] = [(x['L10r_years'], x['peak_MPa']) for x in lamina(option_C(ns=ns), o)]
    tab['slices'] = ref
    o3 = json.loads(json.dumps(o)); o3['masses'][0]['station_m'] = HUB / 1e3; tab['blade_cone_shift_left_out'] = [x['L10r_years'] for x in lamina(opS, o3)]
    # sweeps
    Lr = lambda op, oo=o, **k: [round(x['L10r_years'], 1) for x in lamina(op, oo, **k)]
    tab['angle'] = {a: dict(zero=Lr(option_C(a=a, Dp=dv('pitch_diameter'), Z=dv('roller_count'))), nose_20K_hotter=Lr(option_C(a=a, Dp=dv('pitch_diameter'), Z=dv('roller_count')), dT=20), nose_20K_colder=Lr(option_C(a=a, Dp=dv('pitch_diameter'), Z=dv('roller_count')), dT=-20), hand_lever_mm=hand_option(option_C(a=a, Dp=dv('pitch_diameter'), Z=dv('roller_count')), o)[1]) for a in (12, 15, 20, 25, 30, 35, 40, 45)}  # degrees
    SP = dv('station_mb2') - dv('station_mb1'); tab['spacing'] = {}
    for sp in (800, 1200, 1600, SP, 2500): tab['spacing'][sp] = {a: Lr(option_C(a=a, Dp=dv('pitch_diameter'), Z=dv('roller_count'), x2=dv('station_mb2') if sp <= SP else dv('station_mb1') + sp, x1=dv('station_mb2') - sp if sp <= SP else None)) for a in (15, 30, 45)}
    tab['fixed_upwind_row'] = {sp: Lr(option_C(x2=dv('station_mb1') + sp)) for sp in (800, 1200, 1600, SP)}
    tab['turbulence'] = {k: Lr(opS, LD.build(turb_scale=k, write=False)) for k in (0.8, 1.0, 1.2)}; tab['turbulence_hand'] = {k: [round(h['L10_years'], 1) for h in hand_option(opC, LD.build(turb_scale=k, write=False))[0]] for k in (0.8, 1.0, 1.2)}; tab['shear'] = {k: Lr(opS, LD.build(shear_scale=k, write=False)) for k in (0.0, 0.5, 1.5)}
    tab['temperature'] = {nm: {k: Lr(op, dT=k) for k in (-20, -10, 0, 10, 20)} for nm, op in (('C', opS), ('C at 30 deg', option_C(a=30, Dp=dv('pitch_diameter'), Z=dv('roller_count'))), ('D', option_D()), ('D without preload', option_D(F0=1e3)))}
    tab['preload'] = {f: Lr(option_C(F0=f * 1e6)) for f in (0.5, 1.5, 3, 5, 8)}; tab['lean_0.5_mrad'] = Lr(opS, lean=5e-4)
    kr = lambda width: ring_stiffness(g['od'], (dv('shaft_wall') + 100) * S, g['bore'], (dv('nose_wall') + 80) * S, width * S)
    tab['soft_rings'] = {wd: Lr(opS, kring=kr(wd)) for wd in (3000, 1000, 300)}
    tab['smaller_rollers'] = {nm: dict(life=Lr(op), mass_each_kg=op['geo']['mass'], od=op['geo']['od'], bore=op['geo']['bore'], Z=op['geo']['Z']) for nm, op in ((f'{b} x {c} on {a_}', option_C(Dp=a_, Dw=b, Lw=c)) for a_, b, c in ((3400, 100, 310), (3400, 120, 370), (3400, 140, 440), (3700, 140, 440)))}
    tab['D_rollers'] = {f'{a} x {b}': dict(life=Lr(op), mass_kg=op['mass']) for a, b in ((120, 300), (150, 300), (150, 400), (160, 400)) for op in [option_D(a, b)]}
    # stiffness at the generator: how far the magnets lean per moment at the hub
    for nm, op in (('C', opC), ('D', opts[3])):
        d = drive(op); f0 = load_vector(d, o, np.array([1.5e6 * S**2] * 2), np.array([[0, 0], [1e10 * S**3, 0]])); q = d.solve(f0); ig = 5 * d.sn.index(GEN); dq = q[1] - q[0]
        tab.setdefault('generator_move', {})[nm] = dict(shaft_drop_mm_per_10MNm=float(dq[ig + 2]), shaft_lean_mrad_per_10MNm=float(dq[ig + 3] * 1e3))
    # film, friction, slip
    q1 = np.array([(w @ WC[i].max((1, 2))) / w.sum() / (r['Lwe'] / r['ns']) for i, r in enumerate((r1, r2))]); Tr = dv('running_temperature'); Ra = dv('roughness_Ra'); rpm = D['rating']['rated_rpm']; rmin = D['rating']['min_omega_rad_s'] * 30 / np.pi
    oils = {'grease, base oil 460 cSt at 40 C': nu_at(Tr, 460, 30.5), 'circulating PAO oil VG 320': nu_at(Tr, 320, 33.5)}; tab['film'] = {}
    nmean = (w @ n) / w.sum(); nu1 = lambda N: 45000 * N**-.83 * g['Dp']**-.5
    for nm, v in oils.items(): tab['film'][nm] = {f'{N:.2f} rpm': dict(nu=v, film_um=film(g, N, v, q1[0], Ra)[0], lam=film(g, N, v, q1[0], Ra)[1], kappa=v / nu1(N)) for N in (rpm, rmin)}
    vo = oils['circulating PAO oil VG 320']; kap = v_k = vo / nu1(nmean); Peq = [r['C'] * (1 / (x['L10r_years'] * nmean * 60 * H_YEAR * w.sum() / 1e6))**.3 for r, x in zip((r1, r2), resC)]
    aiso = [a_iso(kap, dv('cleanliness_factor'), r['C0'] / 8.2 * (100 / g['Dp'])**.3, P) for r, P in zip((r1, r2), Peq)]
    mu = dv('friction_factor'); tq = []
    for i, r in enumerate((r1, r2)):
        Q = WC[i].sum(2); Fr = np.hypot(Q @ np.cos(r['phi']), Q @ np.sin(r['phi'])) * np.cos(r['alpha']); Fa = Q.sum(1) * np.sin(r['alpha']); tq.append(float(mu * (w @ np.hypot(Fr, Fa)) / w.sum() * g['bore'] / 2 / 1e3))
    heat = sum(tq) * rpm * np.pi / 30; flow = heat / (860 * 2000 * 10) * 60e3
    # fits
    dO = g['od']; dv_ = iso_dev(dO); race = 2 * (g['race_out_mid'] + g['Dw'] * 0.0); so = shrink; tolr = 0.15 * S; need = [0.08e-3 * np.sqrt(dO / g['B_out'] * (np.hypot(WC[i].sum(2) @ np.cos(r['phi']), WC[i].sum(2) @ np.sin(r['phi'])) * np.cos(r['alpha'])).max()) for i, r in enumerate((r1, r2))]
    need = [max(need)] * 2; fits = []  # one class for both seats
    for i in range(2):
        for cl, dev in (('P7', dv_['p']), ('R7', dv_['r']), ('S7', dv_['s'])):
            lo, hi = dev / 1e3, (dev + dv_['IT7']) / 1e3 + tolr
            if lo >= need[i]: break
        sh = [so(dO, z, race, opC['shaft'][0]) for z in (lo, (lo + hi) / 2, hi)]; fits.append(dict(cls=cl, lo=lo, hi=hi, need=need[i], mid=sh[1], top=sh[2], squeeze=sh[1]['bore_shrink'] / 2 * np.cos(r1['alpha']), heat=(hi + 0.5 * S) / (dO * 11.5e-6)))
    di = iso_dev(g['bore']); cone = 1.1 * max(resC[0]['axial_extreme_MN'], lamina(opC, o, dT=20)[0]['axial_extreme_MN'])
    import from_openfast; gu = from_openfast.gust(D)                       # a gust with a change of wind direction, run in OpenFAST, bends the hub nose down harder than our own extreme cases
    if gu: cold, warm = (lamina(opC, dict(o, extreme=[gu]), dT=t) for t in (0, 20)); cone = max(cone, warm[0]['axial_extreme_MN']); tab['gust'] = dict(gu, upwind_axial_MN=cold[0]['axial_extreme_MN'], upwind_axial_nose_20K_warmer_MN=warm[0]['axial_extreme_MN'], downwind_axial_MN=cold[1]['axial_extreme_MN'], peak_MPa=[x['peak_extreme_MPa'] for x in cold])
    clamp = cone * CLAMP_LEVER; nb = int(np.ceil(clamp * 1e6 / (0.7 * 940 * 1473 * S * S * 0.8) / 4) * 4)
    sq20 = ATH * 20 * (g['Dp'] / 2 * np.cos(r1['alpha']) - abs(r1['x'] - r2['x']) / 2 * np.sin(r1['alpha']))
    tab['fits'] = fits; tab['thermal_squeeze_per_row_mm_at_20K'] = sq20; tab['preload_squeeze_per_row_mm'] = dC.pre[0]
    tab['race_speed_m_s'] = g['cage_ratio'] * rpm * np.pi / 30 * g['race_in_mid'] / 1e3; tab['heat'] = dict(torque_Nm=tq, heat_W=heat, share_of_rating=heat / D['rating']['power_W'], oil_l_min=flow); tab['a_iso'] = aiso; tab['L10mr'] = [a * x['L10r_years'] for a, x in zip(aiso, resC)]
    tab['min_load'] = dict(two_percent_C_MN=0.02 * r1['C'] / 1e6, least_radial_code_MN=[float((np.hypot(WC[i].sum(2) @ np.cos(r['phi']), WC[i].sum(2) @ np.sin(r['phi'])) * np.cos(r['alpha'])).min() / 1e6) for i, r in enumerate((r1, r2))], least_total_row_load_MN=[float(W_.sum((1, 2)).min() / 1e6) for W_ in WC], loaded_share=[x['loaded_share'] for x in resC])
    tab['check_life_engineer'] = check_life_engineer(o, opts)
    write_results(o, g, opC, hC, leverC, resC, aiso, kap, tab, fits, di, (clamp, cone), nb, tq, heat, flow, opts, dC, w); plots(tab, g, opC, WC, T, M, w, n, q1, oils, Ra)
    json.dump(tab, open(os.path.join(HERE, 'tables.json'), 'w'), indent=1, default=lambda x: x.tolist() if isinstance(x, np.ndarray) else float(x))
    print(json.dumps({k: v for k, v in tab.items() if not k[1:2] == ' '}, default=lambda x: x.tolist() if isinstance(x, np.ndarray) else round(float(x), 4), indent=None).replace('}, "', '},\n"'))
    if WARN: print('\n'.join('!!! ' + x for x in WARN))


def check_life_engineer(o, opts):
    """the main bearing number of analysis/edge (1.91): what it stands for, and one step at a time from their life to the lives of options A and B, by hand"""
    try: base, cap, sim = (json.load(open(os.path.join(HERE, p))) for p in ('../../edge/baseline.json', '../../edge/capacity.json', 'check_sim_loads.json'))
    except FileNotFoundError as e: print('check_life_engineer left out:', e); return None
    if abs(S - 1) > 1e-6: return None                                       # their runs are at the reference size
    U, P0, revs, C0 = base['U']['main_bearing_life'], base['main_bearing_P_MN'], base['revolutions'], cap['main_bearing']['C_MN_at_ref']['value']; run = next(v for k, v in sim.items() if '8541ee7' in k); now = [v for k, v in sim.items() if '8541ee7' not in k][-1]
    need = (revs / 1e6)**.3; T, M, w, n = spectrum(o); eq = lambda P: float(((w * n) @ P**(10 / 3) / (w * n).sum())**.3 / 1e6); mine = float((w * n).sum() * 60 * H_YEAR * YEARS); life = lambda C, P, N=revs: (C / P)**(10 / 3) * 1e6 / N * YEARS
    ref = LD.masses(D, drawn=False)[0]; ref[1]['kg'] = D['masses']['hub_kg']                                                                   # the rotor their simulator turns: reference blades, 69 t hub
    def forces(rotor, own_shaft=True, cone=True):
        m = json.loads(json.dumps(rotor[:2] + (o['masses'][2:] if own_shaft else []))); m[0]['station_m'] = m[0]['station_m'] if cone else HUB / 1e3; return hand(dict(o, masses=m), T, M, REF1, REF2)
    own = o['masses']; f0, f1, f2, f3 = forces(ref, False), forces(ref), forces(own), forces(own, cone=False); (A1, _), (B1, B2) = ([h['C_MN'] for h in hand_option(x, o)[0]] for x in opts[:2]); at, ab = opts[0]['rows'][0]['alpha'], opts[1]['rows'][1]['alpha']
    rule = {'A upwind, tapered': (lambda f: f[0], lambda f: P_double(f[0], f[2], at), 0, A1), 'B upwind, CARB': (lambda f: f[0], lambda f: f[0], 0, B1), 'B downwind, spherical': (lambda f: .67 * f[1] + 3.8 * f[2], lambda f: P_double(f[1], f[2], ab), 1, B2)}; col = {}
    for nm, (theirs, ours, i, C) in rule.items():
        P = [P0[i], run['P_lever_law_MN'][i], eq(theirs(f0)), eq(theirs(f1)), eq(theirs(f2)), eq(ours(f2))]; q = lambda a, b: (a / b)**(10 / 3)
        fac = {'arm and sign in model/sim.js line 208 put right': q(P[0], P[1]), 'wind loads: strip model instead of the simulator': q(P[1], P[2]), 'turns in 25 years': revs / mine, 'generator rotor and shaft weight added': q(P[2], P[3]), 'rotor as drawn: hub 69 t to %.0f t, blades %.0f t to %.0f t' % (own[1]['kg'] / 1e3, ref[0]['kg'] / 1e3, own[0]['kg'] / 1e3): q(P[3], P[4]), 'thrust: ISO 281 rule of this bearing': q(P[4], P[5]), 'rating': (C / C0)**(10 / 3)}
        col[nm] = dict(start_life_years=life(C0, P0[i]), factors_on_life=fac, end_life_years=life(C0, P0[i]) * float(np.prod(list(fac.values()))), end_life_from_hand_option=L10y(C * 1e6, ours(f2), w, n), rating_MN=C, equivalent_load_MN=P, blade_cone_shift_factor_if_left_out=q(eq(ours(f2)), eq(ours(f3))))
    out = dict(their_number=U, load_ratio=need * P0[0] / C0, reproduced_P_MN=run['P_formula_MN'], their_rating_MN=C0, turns_million=revs / 1e6, load_the_rating_carries_for_25_years_MN=C0 / need, life_years=YEARS / U**(10 / 3), times_life_used=U**(10 / 3),
               number_with_their_rating_and_our_loads_hub_69t=(mine / 1e6)**.3 * eq(f1[0]) / C0, number_with_their_rating_and_our_loads_rotor_as_drawn=(mine / 1e6)**.3 * eq(f2[0]) / C0, life_years_with_their_rating_and_our_loads_hub_69t=life(C0, eq(f1[0]), mine), life_years_with_their_rating_and_our_loads_rotor_as_drawn=life(C0, eq(f2[0]), mine),
               number_from_todays_simulator=need * max(now['P_formula_MN']) / C0, number_from_todays_simulator_with_lever_law=need * max(now['P_lever_law_MN']) / C0, weight_only_upwind_MN=dict(formula_in_sim_js=run['weight_only']['upwind_formula_MN'], lever_law=run['weight_only']['upwind_lever_law_MN']), steps=col)
    return json.loads(json.dumps(out, default=float), parse_float=lambda x: float('%.4g' % float(x)))


def write_results(o, g, opC, hC, lever, resC, aiso, kap, tab, fits, di, clamp, nb, tq, heat, flow, opts, dC, w):
    R = {}; rd = lambda v, k=1: float(np.round(v, k))
    def put(k, v, u, kind, frm, why=''): R[k] = {'value': v, 'unit': u, 'kind': kind, 'from': frm, 'why': why}
    me, js, sm = 'analysis/nacelle/bearings/bearings.py', 'analysis/nacelle/bearings/design.json', 'analysis/nacelle/bearings/slice_model.py'
    put('status', 'third version: resized for the drawn rotor (hub system 297 t, blades 224 t)', '-', 'computed', me); put('scale', S, '-', 'computed', 'build/derived.json')
    put('choice', 'C: two equal single row tapered roller bearings, back to back (O), preloaded through the inner rings', '-', 'computed', me, 'see README.md')
    lam = tab['film']['circulating PAO oil VG 320']; rated = list(lam)[0]
    for i, b in enumerate(('mb1', 'mb2')):
        r, h, x, f = opC['rows'][i], hC[i], resC[i], fits[i]; p = lambda k, v, u, kind='computed', frm=me, why='': put(f'{b}_{k}', v, u, kind, frm, why)
        p('station_mm', rd(r['x'], 2), 'mm', 'assumed', js, 'middle of the rollers, along the shaft from the tower axis, upwind negative'); p('big_end_points', 'upwind' if i == 0 else 'downwind', '-', why='pressure cones open outward')
        for k, v, u, dg in (('bore_mm', g['bore'], 'mm', 1), ('od_mm', g['od'], 'mm', 1), ('width_mm', g['T'], 'mm', 1), ('inner_ring_width_mm', g['B_in'], 'mm', 1), ('outer_ring_width_mm', g['B_out'], 'mm', 1), ('roller_big_end_diameter_mm', g['D_big'], 'mm', 3), ('roller_small_end_diameter_mm', g['D_small'], 'mm', 3),
            ('roller_taper_half_angle_deg', np.degrees(g['eps']), 'deg', 5), ('roller_axis_angle_deg', np.degrees(g['beta']), 'deg', 5), ('inner_race_angle_deg', np.degrees(g['beta'] - g['eps']), 'deg', 5), ('rib_height_mm', g['rib_h'], 'mm', 1), ('cage_bar_mm', g['gap_small'] - 3 * S, 'mm', 1), ('gap_between_rollers_small_end_mm', g['gap_small'], 'mm', 2), ('gap_between_rollers_big_end_mm', g['gap_big'], 'mm', 2),
            ('mass_kg', g['mass'], 'kg', 0), ('inner_ring_mass_kg', g['m_in'], 'kg', 0), ('outer_ring_mass_kg', g['m_out'], 'kg', 0), ('roller_mass_kg', g['m_roller'], 'kg', 2), ('apex_to_roller_middle_mm', g['apex'], 'mm', 2), ('apex_to_pitch_plane_axial_mm', g['x_mid'], 'mm', 2), ('inner_ring_start_from_roller_middle_mm', g['xi'][0], 'mm', 1), ('inner_ring_end_from_roller_middle_mm', g['xi'][1], 'mm', 1),
            ('outer_ring_start_from_roller_middle_mm', g['xo'][0], 'mm', 1), ('outer_ring_end_from_roller_middle_mm', g['xo'][1], 'mm', 1), ('cage_speed_ratio', g['cage_ratio'], '-', 5), ('roller_spin_ratio', g['spin_ratio'], '-', 4)): p(k, rd(v, dg), u, frm=sm)
        for k, v, u in (('pitch_diameter_mm', dv('pitch_diameter') * S, 'mm'), ('roller_length_mm', dv('roller_length') * S, 'mm'), ('contact_angle_deg', dv('contact_angle'), 'deg'), ('roller_count', dv('roller_count'), '-')): p(k, v, u, 'assumed', js)
        R[f'{b}_inner_ring_start_from_roller_middle_mm']['why'] = 'along the shaft, positive towards the big roller end'; R[f'{b}_cage_speed_ratio']['why'] = 'cage turns per shaft turn, inner ring at rest: sin(outer race angle) / (sin(outer) + sin(inner))'; R[f'{b}_roller_spin_ratio']['why'] = 'roller turns about its own axis per shaft turn, seen from the cage'
        p('cage_type', 'segments, one roller each, riding on the rollers, closed up with a gap left on the ring', '-', 'assumed', js, 'a one piece cage of 3.4 m is hard to make and to load; SKF names segmented cages for its large wind bearing'); p('cage_material', 'PEEK with carbon fibre', '-', 'assumed', js)
        p('C_N', rd(r['C'], -3), 'N', frm='ISO 281 formula, bm 1.1'); p('C0_N', rd(r['C0'], -3), 'N', frm='ISO 76 formula'); p('L10_years', rd(h['L10_years']), 'years', why='hand: pressure centres and ISO 281, no preload'); p('L10r_years', rd(x['L10r_years']), 'years', frm=sm, why='lamina model with preload, shaft and nose bending')
        p('a_iso', rd(aiso[i], 2), '-', why='film and cleanliness factor of ISO 281, at the assumed 45 C and eC 0.6'); p('L10m_years', rd(aiso[i] * x['L10r_years']), 'years', why='with a_iso'); p('peak_pressure_MPa', rd(x['peak_MPa'], 0), 'MPa', why='worst case of the life spectrum'); p('peak_pressure_extreme_MPa', rd(x['peak_extreme_MPa'], 0), 'MPa', why='extreme turbulence, load factor 1.35')
        p('static_safety', rd((4000 / x['peak_extreme_MPa'])**2, 2), '-', why='(4000 MPa / extreme pressure) squared, ISO 76 line contact'); p('film_um', rd(lam[rated]['film_um'], 2), 'um', why='inner race, rated speed'); p('lambda', rd(lam[rated]['lam'], 2), '-', why='ground surfaces before running in'); p('kappa', rd(kap, 2), '-', why='mean speed')
        p('outer_fit', f'shaft bore {f["cls"]}, ring 0/-{150 * S:.0f} um', '-', why='outer ring turns against the load, so it must be tight'); p('outer_interference_min_mm', rd(f['lo'], 3), 'mm'); p('outer_interference_max_mm', rd(f['hi'], 3), 'mm'); p('outer_interference_needed_mm', rd(f['need'], 3), 'mm', why='NSK rule 0.08 sqrt(Fr d / B) with the largest load of the spectrum'); p('outer_fit_pressure_MPa', rd(f['mid']['p'], 2), 'MPa')
        p('outer_fit_shaft_hoop_MPa', rd(f['top']['hoop_outer'], 0), 'MPa', why='largest interference'); p('outer_fit_heat_shaft_by_K', rd(f['heat'], 0), 'K', why='largest interference plus 0.5 mm to slide'); p('outer_fit_squeeze_per_row_mm', rd(f['squeeze'], 3), 'mm', why='race shrinks: uses up play, so shim after the shrink fit')
        dvs = ('g6', -di['g'], -di['g'] - di['IT6']) if i == 0 else ('h6', 0, -di['IT6']); p('inner_fit', f'nose seat {dvs[0]} ({dvs[1]:.0f}/{dvs[2]:.0f} um), ring bore 0/-{120 * S:.0f} um', '-', why='load stands still on the inner ring, so a sliding fit is allowed; the upwind ring must slide to set the preload'); p('bore_seat_upper_um', rd(dvs[1], 0), 'um'); p('bore_seat_lower_um', rd(dvs[2], 0), 'um')
        p('axial_load_extreme_N', rd(x['axial_extreme_MN'] * 1e6, -3), 'N'); p('friction_torque_Nm', rd(tq[i], -1), 'Nm', why='factor 0.0022 (NSK E728, approximate) times mean load times half the bore')
    st = opC['shaft']; A = 'assumed'
    for k, v, u, kind, why in (('spacing_mm', opC['rows'][1]['x'] - opC['rows'][0]['x'], 'mm', 'computed', 'between roller middles'), ('pressure_centre_lever_mm', lever, 'mm', 'computed', 'spacing plus pitch diameter times tan of the contact angle'), ('nose_od_mm', g['bore'], 'mm', 'computed', 'inner ring bore'), ('nose_id_mm', g['bore'] - 2 * dv('nose_wall') * S, 'mm', A, 'clear way for a person'), ('shaft_id_mm', g['od'], 'mm', 'computed', 'outer ring outside diameter'), ('shaft_od_mm', st[0], 'mm', A, ''),
        ('preload_axial_N', opC['preload'], 'N', 'computed', 'axial force in each row at rest without weight, equal temperatures'), ('preload_squeeze_total_axial_mm', 2 * dC.pre[0] / np.sin(np.radians(dv('contact_angle'))), 'mm', 'computed', 'how far the inner rings are drawn together after the play is gone; set with a measured shim'), ('clamp_ring_force_N', clamp[0] * 1e6, 'N', 'computed', 'pull that all studs together must keep; the ring stands on two feet, so the studs carry the force on the inner ring and the force on the nose end'), ('clamp_ring_force_on_cone_N', clamp[1] * 1e6, 'N', 'computed', 'largest axial force of the upwind row: 1.1 times that of the extreme turbulence with the nose 20 K hotter, or that of the OpenFAST gust with the nose 20 K hotter (tables.json, gust)'), ('clamp_ring_bolts', nb, '-', 'computed', 'M48 property class 10.9 at 70 percent of yield, 20 percent lost'),
        ('mass_two_bearings_kg', 2 * g['mass'], 'kg', 'computed', 'report 7894 kg, YAML 61571 kg'), ('seal_type', 'two lip seals in a row, HNBR, behind a labyrinth, drain between them', '-', A, 'lips run at about 1.1 m/s'), ('seal_mb1_diameter_mm', g['bore'] + 140 * S, 'mm', A, 'on the clamp ring, as drawn in cad/nacelle/drive.py'), ('seal_mb2_diameter_mm', g['bore'] + 170 * S, 'mm', A, 'on the nose behind its shoulder, as drawn in cad/nacelle/drive.py'),
        ('lubrication', dv('oil'), '-', A, 'design.json'), ('oil_flow_l_min', flow, 'l/min', 'computed', 'carries the friction heat of both rows at rated speed with 10 K rise'), ('oil_path', 'pump and filter in the bedplate, pipe along the nose, holes through the nose wall between the rows, oil runs outward past the rollers, is sucked away by pipes at the lowest point outside each row', '-', A, 'the nose stands still, no rotary joint'), ('oil_sump_l', 5 * flow, 'l', A, 'five minutes of flow'), ('grease_fill_kg_if_grease', 2 * 0.3 * 0.9e-6 * (np.pi / 4 * (g['od']**2 - g['bore']**2) * g['T'] - g['mass'] / 7.85e-6), 'kg', 'computed', '30 percent of the free space of both bearings, if grease is used instead'),
        ('friction_heat_W', heat, 'W', 'computed', 'both rows at rated speed'), ('temperature_limit_nose_minus_shaft_K', 20, 'K', 'computed', 'life at this difference is in tables.json')): put(k, rd(v, 2) if isinstance(v, (float, np.floating)) else v, u, kind, me if kind == 'computed' else js, why)
    yr = lambda L: rd(L, 2 if L > 0.1 else 4)
    for op, tag in zip(opts, 'ABCDE'):
        put(f'option_{tag}_mass_kg', rd(op['mass'], 0), 'kg', 'published' if tag in 'AB' else 'computed', {'A': 'NREL/TP-5000-75698 table 5-2', 'B': 'IEA-15-240-RWT.yaml run, reference/iea15.json'}.get(tag, me), op['name']); put(f'option_{tag}_L10r_years', yr(together(op['line'], 'L10r')), 'years', 'computed', me, 'all rows together'); put(f'option_{tag}_L10_hand_years', yr(together(op['line'], 'L10_hand')), 'years', 'computed', me, 'all rows together')
    # push along the shaft over force across it, by hand, time mean of the ratio
    a, b, c = ([h for x in op['line'] for h in x['hand']] for op in opts[:3]); hr = lambda h: rd(h['Fa_over_Fr_mean'], 3); over = lambda h: rd(h['Fa_over_Fr_above_0p35_share_of_time'], 3); lim = 'Timken white paper: 0.15 to 0.20 usual, 0.30 or 0.35 the stretched limit'
    put('option_A_axial_to_radial_mean', hr(a[0]), '-', 'computed', me, 'upwind double tapered bearing, takes all the thrust'); put('option_A_axial_to_radial_share_above_0p35', over(a[0]), '-', 'computed', me, 'same bearing; the 0.35 limit is for spherical bearings, given here only to compare')
    put('option_A_spherical_axial_to_radial_mean', hr(a[1]), '-', 'assumed', me, 'downwind spherical bearing slides on its seat, so no thrust; friction of the sliding seat left out'); put('option_A_spherical_axial_to_radial_share_above_0p35', over(a[1]), '-', 'assumed', me, 'as above')
    put('option_B_axial_to_radial_mean', hr(b[1]), '-', 'computed', me, 'downwind spherical bearing, takes all the thrust; ' + lim); put('option_B_axial_to_radial_share_above_0p35', over(b[1]), '-', 'computed', me, 'share of running time; ' + lim)
    put('option_C_axial_to_radial_mean', hr(c[0]), '-', 'computed', me, 'upwind tapered row, preload left out; up to 1.5 the ISO 281 rule counts only the radial force of a 45 degree row'); put('option_C_mb2_axial_to_radial_mean', hr(c[1]), '-', 'computed', me, 'downwind tapered row, preload left out; large because this row carries thrust and little weight')
    if tab.get('check_life_engineer'): put('check_life_engineer', tab['check_life_engineer'], '-', 'computed', me, 'their_number is a load ratio: equivalent load over the load the rating carries for 25 years; life goes with its power -10/3; steps multiply up to the hand lives of options A and B')
    json.dump(R, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)


def svg_chart(fn, title, panels, W=560, Hh=300):
    ink, ink2, grid = '#191919', '#666666', '#e4e4e4'; n = len(panels); pw = (W * n - 0) / n; e = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*n} {Hh+50}" font-family="Helvetica,Arial,sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/><text x="16" y="24" font-size="15" font-weight="600" fill="{ink}">{title}</text>']
    for i, p in enumerate(panels):
        x0, x1, y0, y1 = pw * i + 56, pw * (i + 1) - 118, 74, Hh + 6; (ax, bx), (ay, by) = p['xlim'], p['ylim']; X = lambda v: x0 + (v - ax) / (bx - ax) * (x1 - x0); Y = lambda v: y1 - (v - ay) / (by - ay) * (y1 - y0)
        e.append(f'<text x="{x0-40:.0f}" y="54" fill="{ink2}">{p["ylabel"]}</text>')
        for t in p['yt']: e.append(f'<line x1="{x0}" x2="{x1:.0f}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{grid}"/><text x="{x0-8}" y="{Y(t)+4:.1f}" text-anchor="end" fill="{ink2}">{t:g}</text>')
        for t in p['xt']: e.append(f'<text x="{X(t):.1f}" y="{y1+18:.0f}" text-anchor="middle" fill="{ink2}">{t:g}</text>')
        e.append(f'<text x="{(x0+x1)/2:.0f}" y="{y1+36:.0f}" text-anchor="middle" fill="{ink2}">{p["xlabel"]}</text>')
        for v, _ in p.get('ref', []): e.append(f'<line x1="{x0}" x2="{x1:.0f}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{ink2}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        want = sorted([[Y(min(l[2][-1], by)), i_] for i_, l in enumerate(p['lines'])] + [[Y(v), -1 - j] for j, (v, _) in enumerate(p.get('ref', []))]); at = {}; last = -99
        for y_, i_ in want: last = max(y_, last + 15); at[i_] = last
        for j, (v, t) in enumerate(p.get('ref', [])): e.append(f'<text x="{x1+9:.0f}" y="{at[-1-j]+4:.1f}" fill="{ink2}">{t}</text>')
        for i_, (c, xs, ys, t) in enumerate(p['lines']):
            pts = ' '.join(f'{X(a):.1f},{Y(min(b, by)):.1f}' for a, b in zip(xs, ys)); e.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="{X(xs[-1]):.1f}" cy="{Y(min(ys[-1], by)):.1f}" r="4" fill="{c}" stroke="#fff" stroke-width="2"/><text x="{X(xs[-1])+9:.1f}" y="{at[i_]+4:.1f}" fill="{ink}">{t}</text>')
    open(os.path.join(HERE, fn), 'w').write('\n'.join(e) + '\n</svg>\n')


def plots(tab, g, opC, WC, T, M, w, n, q1, oils, Ra):
    c1, c2, c3 = '#257de0', '#f47230', '#00b894'; i = [k for k in range(len(w)) if k % 27 == 13][3]  # middle case of the fourth wind bin
    ph = np.degrees(opC['rows'][0]['phi']); deg = (90 - ph) % 360; od = np.argsort(deg); q = [W_[i].sum(1)[od] / 1e3 for W_ in WC]; top = np.ceil(max(x.max() for x in q) / 100) * 100; dd = np.append(deg[od], 360)
    svg_chart('roller_load.svg', f'Load on each roller around the ring, mean loads at {opC["wind"]:.0f} m/s' if 'wind' in opC else 'Load on each roller around the ring, mean loads at 10 m/s wind', [dict(xlim=(0, 360), ylim=(0, top), xt=(0, 90, 180, 270, 360), yt=np.arange(0, top + 1, 100), ylabel='kN per roller', xlabel='angle from the top of the ring, degrees',
        lines=[(c1, dd, np.append(q[0], q[0][0]), 'upwind row'), (c2, dd, np.append(q[1], q[1][0]), 'downwind row')])], W=720)
    an = tab['angle']; ka = list(an); mn = lambda v: min(v); sp = tab['spacing']; ks = list(sp); ymx = 75
    svg_chart('life.svg', 'Life of the weaker row, years: spacing moves it, the contact angle guards it against heat', [
        dict(xlim=(0.8, 2.5), ylim=(0, ymx), xt=(0.8, 1.2, 1.6, 2.0, 2.4), yt=(0, 25, 50, 75), ylabel='years, nose and shaft equally warm', xlabel='distance between the rows, m', ref=[(YEARS, f'target {YEARS}')], lines=[(c, np.array(ks) / 1e3, [mn(sp[k][a]) for k in ks], f'{a} degrees') for c, a in ((c1, 15), (c2, 30), (c3, 45))]),
        dict(xlim=(12, 45), ylim=(0, ymx), xt=(15, 20, 25, 30, 35, 40, 45), yt=(0, 25, 50, 75), ylabel='years, spacing as chosen', xlabel='contact angle, degrees', ref=[(YEARS, f'target {YEARS}')], lines=[(c1, ka, [mn(an[a]['zero']) for a in ka], 'equally warm'), (c2, ka, [mn(an[a]['nose_20K_hotter']) for a in ka], 'nose 20 K hotter'), (c3, ka, [mn(an[a]['nose_20K_colder']) for a in ka], 'nose 20 K colder')])], W=480)
    N = np.linspace(1, 8.5, 31) / S; ls = [(c, N, [film(g, x, v, q1[0], Ra)[0] for x in N], nm.split(',')[0].replace('circulating PAO oil', 'oil') + (' 460' if 'grease' in nm else '')) for c, (nm, v) in zip((c1, c2), oils.items())]; mx = np.ceil(max(max(l[2]) for l in ls)); rg = 1.25 * np.hypot(*Ra)
    svg_chart('film.svg', 'Least oil film at the inner race against shaft speed, 45 C, fully fed', [dict(xlim=(1 / S, 8.5 / S), ylim=(0, mx), xt=np.round(np.arange(1, 9) / S, 1), yt=np.arange(0, mx + .1, .5), ylabel='film, micrometres', xlabel='shaft speed, turns per minute', ref=[(rg, 'lambda 1'), (3 * rg, 'lambda 3')], lines=ls)], W=720)


if __name__ == '__main__': main()
