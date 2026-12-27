#!/usr/bin/env python
"""Lifting and docking by hand: hook height, reach, a hanging blade in wind, hub sway against the blade studs, vortex shedding of the bare tower.
Writes results.json[lift] and docking.csv."""
import csv
from common import *
import frequency as FQ, waves as WV
L = layout(); D = L['D']; W_ = top_mass(D); s = L['s']; g_ = D['geometry']; M = D['masses']; tb, tt, hub = L['tb'], L['tt'], g_['hub_height_m']; d = L['wd']
def masses():
    shell = sum(q['shell'] for q in L['sections']); fl = sum(q['flanges'] for q in L['sections']); bolts = 0
    for f in L['flanges'][1:]: b = f['lo']['bolt']; bolts += f['n'] * (math.pi / 4 * (b['d'] / 1e3) ** 2 * stud_len(f)['total'] / 1e3 + 2 * (.65 * (b['af'] / 1e3) ** 2 * b['m'] / 1e3)) * 7850
    return shell, fl, bolts
def gust(U, I=.10): return U * (1 + 2.5 * I)
def blade_hang(U, rope, yoke=60e3, side='edge'):
    bl = D['blade']; c = np.array(bl['chord_m']); x = np.array(bl['span']) * g_['blade_length_m']; S = np.trapezoid(c, x); th = np.trapezoid(c * np.array(bl['rthick']), x); area, cd = (S, 1.5) if side == 'flat' else (th, .8)
    F = .5 * 1.225 * U ** 2 * area * cd; m = W_['blade_kg'] + yoke; return F, F / (m * G9) * rope, 2 * math.pi * math.sqrt(rope / G9), area
_C = {}
def wave_to_hub(rna_mass):  # once per top mass: first mode, its hub motion, and the wave force on it per metre of wave amplitude
    if rna_mass not in _C:
        keep = FQ.RNA, FQ.I_rna; FQ.RNA, FQ.I_rna = rna_mass, W_['bare_I_kgm2']; b = FQ.model('pisa')[1]; FQ.RNA, FQ.I_rna = keep; f, V = b.modes(3); w1 = 2 * math.pi * f[0]; w = np.unique(np.concatenate([np.linspace(.25, 3.5, 900), w1 * (1 + np.linspace(-.1, .1, 301))])); zc = (b.z[1:] + b.z[:-1]) / 2; h = np.diff(b.z); wg = np.linspace(.25, 3.5, 50); P = []
        for x in wg: k = wavenumber(x, d); fz = WV.mf(k, L['od'](0) / 2) * np.cosh(k * (zc + d)) / math.cosh(k * d) * ((zc < 0) & (zc > -d)) * h / 2; P.append(fz @ (V[0:-2:2, 0] + V[2::2, 0]))
        _C[rna_mass] = f[0], w, np.interp(w, wg, P) * abs(V[-2, 0] + (hub - tt) * V[-1, 0])
    return _C[rna_mass]
def sway(zeta, Hs, Tp, rna_mass):  # spread of the hub's sway and of its speed, first mode only
    f1, w, P = wave_to_hub(rna_mass); w1 = 2 * math.pi * f1; H = P / np.sqrt((w1 ** 2 - w ** 2) ** 2 + (2 * zeta * w1 * w) ** 2); fr = w / 2 / math.pi; fp = 1 / Tp; sg = np.where(fr <= fp, .07, .09); S = fr ** -5 * np.exp(-1.25 * (fr / fp) ** -4) * 3.3 ** np.exp(-.5 * ((fr / fp - 1) / sg) ** 2); S *= (Hs / 4) ** 2 / np.trapezoid(S, fr)
    return f1, math.sqrt(np.trapezoid(S * H * H, fr)), math.sqrt(np.trapezoid(S * H * H * w * w, fr))
if __name__ == '__main__':
    out = {}; shell, fl, bo = masses(); outfit = .03 * shell; tower = shell + fl + bo + outfit
    deck = 18.0; reach_clear = 5.0  # deck above the sea and hull to pile gap: assumed; ship and site leg calculation settle it
    lifts = [('monopile, upending', sum(c['mass'] for c in L['pile_cans']) + L['flanges'][0]['lo']['mass'], L['zmp'] - L['ztoe'], -d + (L['zmp'] - L['ztoe']), 8), ('transition piece', None, 0, tb, 12), ('tower lower half (sections 1 and 2)', sum(q['shell'] + q['flanges'] for q in L['sections'][:2]) * 1.05, L['sections'][1]['z1'] - tb, L['sections'][1]['z1'], 7), ('tower upper half (sections 3 and 4)', sum(q['shell'] + q['flanges'] for q in L['sections'][2:]) * 1.05, tt - L['sections'][2]['z0'], tt, 7),
             ('whole tower', tower, tt - tb, tt, 7), ('nacelle with hub', W_['bare_kg'], 11.5 * s, tt + 11.5 * s, 14), ('blade', W_['blade_kg'] + 60e3, 5, hub + 3.5, 12)]
    out['lifts'] = {n: dict(mass_t=None if m is None else m / 1e3, hook_above_sea_m=top + 2.5 + rig, hook_above_deck_m=top + 2.5 + rig - deck) for n, m, h, top, rig in lifts}
    rad = L['od'](0) / 2 + reach_clear + 25.0; out['radius_m'] = rad; out['deck_above_sea_m'] = deck
    for k, v in out['lifts'].items(): print(f"{k:38s} {'' if v['mass_t'] is None else format(v['mass_t'], '.0f')} t, hook {v['hook_above_sea_m']:.0f} m above sea, {v['hook_above_deck_m']:.0f} m above deck")
    out['crane'] = dict(ship='Wind Orca', load_t=1600, radius_m=40, hook_above_deck_m=160, source='rules.json 19.2'); print(f'radius about {rad:.0f} m; published crane: Wind Orca, 1600 t at 40 m, hook 160 m above deck'); out['ship_hook_margin_m'] = 160 - max(v['hook_above_deck_m'] for v in out['lifts'].values())
    # the blade on its rope
    rope = 25.0; out['blade_hang'] = {}
    for U in (8, 10, 12, 13):
        for side in ('edge', 'flat'): F, off, T, a = blade_hang(gust(U), rope, side=side); out['blade_hang'][f'{side}_{U}'] = dict(force_kN=F / 1e3, offset_m=off, period_s=T); print(f'wind {U} m/s gusting {gust(U):.1f}, {side}: push {F/1e3:.0f} kN on {a:.0f} m2, blade hangs {off:.2f} m out of plumb on {rope:.0f} m of rope, period {T:.1f} s')
    # hub sway against the studs: nacelle and hub on, no blades
    rna0 = W_['bare_kg']; rows = []
    for zeta, tag in ((.0082, 'bare'), (.03, 'with damper')):
        for Hs, Tp in ((.5, 6), (1.0, 6), (1.0, 7.9), (1.4, 7.9), (1.6, 7.9), (1.6, 6)): f, sg, sv = sway(zeta, Hs, Tp, rna0); rows.append([tag, zeta, Hs, Tp, round(f, 4), round(2 * sg * 1e3, 1), round(3.7 * sg * 1e3, 1), round(2 * sv * 1e3, 1)]); print(tag, f'Hs {Hs} Tp {Tp}: tower {f:.3f} Hz, hub sways +-{2*sg*1e3:.0f} mm often, +-{3.7*sg*1e3:.0f} mm once in 15 minutes, up to {2*sv*1e3:.0f} mm/s')
    with open(HERE / 'docking.csv', 'w', newline='') as fh: w = csv.writer(fh); w.writerow('case,damping,Hs_m,Tp_s,f_Hz,sway_2sigma_mm,sway_15min_max_mm,speed_2sigma_mm_s'.split(',')); w.writerows(rows)
    out['docking'] = {f'{r[0]}_Hs{r[2]}_Tp{r[3]}': dict(two_sigma_mm=r[5], max15_mm=r[6], speed_mm_s=r[7], f_Hz=r[4]) for r in rows}; out['rna_no_blades_t'] = rna0 / 1e3
    # vortex shedding of the bare tower: EN 1991-1-4 Annex E approach 1
    out['viv'] = {}; Dt = np.mean([L['od'](z) for z in np.linspace(tt - (tt - tb) / 3, tt, 9)]); St = .18  # rules.json 9.1
    fq = {'on the pile, no nacelle': FQ.model('pisa', rna=False)[0][0], 'on the quay, clamped foot': None}
    b = None; zq = np.linspace(tb, tt, 120); EI, mu = [], []
    for c in (zq[1:] + zq[:-1]) / 2: q = next(x for x in L['tower'] if x['z0'] - .02 <= c <= x['z1'] + .02); A, I = ring(L['od'](c), q['t']); EI.append(210e9 * I); mu.append(A * RHO * 1.07)
    bq = Beam(zq, EI, mu); fv, V = bq.modes(1, (0, 1)); fq['on the quay, clamped foot'] = fv[0]; ph = V[0::2, 0]; me = np.sum(np.array(mu) * ((ph[1:] + ph[:-1]) / 2) ** 2) / np.sum(((ph[1:] + ph[:-1]) / 2) ** 2)
    for k, f in fq.items():
        U = f * Dt / St; dlog = .012 + (.03 if 'pile' in k else .003); Sc = 2 * me * dlog / 1.25 / Dt ** 2; Re = U * Dt / 1.5e-5; clat = min(.3, max(.2, .2 + .1 * math.log10(Re / 5e6) / math.log10(2))); y = Dt * clat * .13 * .6 / St ** 2 / Sc; out['viv'][k] = dict(f_Hz=f, U_crit_m_s=U, log_decrement=dlog, scruton=Sc, reynolds=Re, amplitude_m=y); print(f'{k}: {f:.3f} Hz, sheds in step at {U:.1f} m/s (top third {Dt:.2f} m wide), Scruton {Sc:.1f}, Re {Re:.1e}, sway +-{y:.2f} m')
    out['tower_mass_t'] = dict(shell=shell / 1e3, flanges=fl / 1e3, bolts=bo / 1e3); save('lift', out)
