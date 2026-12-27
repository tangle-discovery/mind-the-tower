#!/usr/bin/env python
"""Waves on the pile by hand: crest against the deck, the 50 year wave, fatigue at every ring weld from the published sea states, and what a pendulum in the tower top does about it.
Writes results.json[waves] and pile_fatigue_bins.csv. The damper is a real extra degree of freedom here, not just added damping; its stops are worked in damper.py."""
import csv
from common import *
from scipy.special import h1vp, gamma, gammainc, gammaincc
from scipy.linalg import lu_factor, lu_solve
import frequency as F_
from demand import Demand
from fatigue import ring_welds, LINES, DRIVEN, DRIVEN_FLANGE, FACTOR, tk as thick, life_used, with_factors
L = layout(); D = L['D']; d = L['wd']; tb = L['tb']; s = L['s']; Dp = L['od'](0)
def mf(k, a): # MacCamy and Fuchs: inertia force on a big cylinder, per unit length, amplitude factor on rho g H/2 cosh ratio
    ka = k * a; A = 1 / abs(h1vp(1, ka)); return 4 * RW * G9 / k * A
def extreme(H, T, Cd=0.7, Cm=2.0, h=None, dia=None):  # Airy with Wheeler stretching, drag plus inertia, marine growth 0.1 m
    d_, D_ = h or d, dia or Dp; w = 2 * math.pi / T; k = wavenumber(w, d_); De = D_ + .2; best = (0, 0)
    for ph in np.linspace(0, 2 * math.pi, 121):
        eta = H / 2 * math.cos(ph); z = np.linspace(-d_, eta, 160); zs = (z - eta) * d_ / (d_ + eta); c = np.cosh(k * (zs + d_)) / math.sinh(k * d_); u = w * H / 2 * c * math.cos(ph); a = w * w * H / 2 * c * math.sin(ph); f = .5 * RW * Cd * De * u * abs(u) + Cm * RW * math.pi / 4 * De ** 2 * a; M, F = np.trapezoid(f * (z + d_), z), np.trapezoid(f, z)
        if abs(M) > best[0]: best = (abs(M), abs(F))
    return best
HS50, TP50 = 11.307, 18.505
def wave50(d_=None, dia=None): Hb = .78 * (d_ or d); Hm = min(1.86 * HS50, Hb); return Hm, Hb, *extreme(Hm, TP50 / 1.1, h=d_, dia=dia)  # 1.86 Hs: Rayleigh maximum of about 1000 waves; breaking cap 0.78 depth
SEA = [(4, 1.102, 8.515), (6, 1.179, 8.310), (8, 1.316, 8.006), (10, 1.537, 7.651), (12, 1.836, 7.441), (14, 2.188, 7.461), (16, 2.598, 7.643), (18, 3.061, 8.047), (20, 3.617, 8.521), (22, 4.027, 8.987), (24, 4.516, 9.452)]  # report Table 6-2
TH = [(0, .30), (22.5, .30), (45, .20), (67.5, .12), (90, .08)]  # wave direction against wind, share of time: assumed, a metocean scatter would settle it
ZS, ZA = .005 + .02 / 2 / math.pi, .05  # sideways: soil 0.5% assumed plus the report's 2% log decrement, 0.82% together; measured on a real monopile turbine 1.27% (rules.json 11.1). Fore and aft with the rotor turning 5%, assumed
def jonswap(f, Hs, Tp): fp = 1 / Tp; sg = np.where(f <= fp, .07, .09); S = f ** -5 * np.exp(-1.25 * (f / fp) ** -4) * 3.3 ** np.exp(-.5 * ((f / fp - 1) / sg) ** 2); return S * (Hs / 4) ** 2 / np.trapezoid(S, f)
def share(U): A, k = D['site']['weibull_A_m_s'], D['site']['weibull_k']; pw = lambda a, b: math.exp(-(a / A) ** k) - math.exp(-(b / A) ** k); return pw(U - 1, U + 1) if U > 4 else pw(3, 5)
def rayleigh_damage(sig, n, tk, a3=LINES[False]['a3'], a5=LINES[False]['a5']):  # two slope line, sea water with cathodic protection (fatigue.py); stress ranges of a narrow band sea, closed form. sig in MPa, thickness and offset already in tk
    r = np.maximum(sig * tk, 1e-9) * 2 * math.sqrt(2); v = (10 ** ((a3 - 6) / 3) / r) ** 2; return n * (r ** 3 / 10 ** a3 * gamma(2.5) * gammaincc(2.5, v) + r ** 5 / 10 ** a5 * gamma(3.5) * gammainc(3.5, v))
class Pile:
    """First five modes of the whole machine on dense sand, wave force on each, stress shape of each. Side waves with or without the damper as an extra mass on its own spring."""
    def __init__(s, L, scour=0.0, nm=5):
        s.L = L; F_.L = L; s.fn, s.b, _ = F_.model('pisa', scour=scour); b = s.b; s.fn, V = b.modes(nm); s.V = V; s.wn = 2 * math.pi * s.fn; w1 = s.wn[0]; s.w = np.unique(np.concatenate([np.linspace(.2, 3.2, 700), w1 * (1 + np.linspace(-.25, .25, 401))])); s.zc = (b.z[1:] + b.z[:-1]) / 2; h_ = np.diff(b.z); EI, Wz, t = [], [], []
        for c in s.zc: q = next(x for x in L['stations'] if x['z0'] - .02 <= c <= x['z1'] + .02); od = L['od'](c); EI.append(200e9 * ring(od, q['t_ref'])[1]); Wz.append(ring(od, q['t'])[1] / (od / 2)); t.append(q['t'])
        EI, Wz = np.array(EI), np.array(Wz); s.t = np.array(t); s.tk = np.maximum(1, s.t * 1000 / 25) ** .2; wd = L['wd']; sig = lambda u: (EI * (u[3::2] - u[1:-2:2]).T / h_ / Wz); wg = np.linspace(.2, 3.2, 48); Fg = np.zeros((len(b.K), len(wg)))
        for j, w in enumerate(wg): k = wavenumber(w, wd); f_ = mf(k, L['od'](0) / 2) * np.cosh(k * (s.zc + wd)) / math.cosh(k * wd) * ((s.zc < 0) & (s.zc > -wd)) * h_ / 2; Fg[0:-2:2, j] += f_; Fg[2::2, j] += f_
        s.W = [w for w in ring_welds(L) if w['part'] == 'pile']; s.at = [min((j for j in range(len(s.zc)) if abs(s.zc[j] - w['z']) < 1.5 * h_[j] + .05), key=lambda j: (s.t[j], abs(s.zc[j] - w['z']))) for w in s.W]  # the thinner wall beside each weld
        s.stat = np.array([np.interp(s.w, wg, c) for c in sig(lu_solve(lu_factor(b.K), Fg)).T]); s.F = np.array([np.interp(s.w, wg, c) for c in V.T @ Fg]); s.shape = sig(V); s.modal_mass = 1 / V[-2, 0] ** 2
    def response(s, zeta, damper=None, soft=1.0):
        """Per metre of wave amplitude: stress at every element, sway of the tower top, swing of the damper against the tower. soft: damper tuned to a tower that is this much stiffer or softer than it now is."""
        w, wn = s.w, s.wn[:, None]; Dj = wn ** 2 - w ** 2 + 2j * zeta * wn * w; q = s.F / Dj; r = np.zeros(len(w), complex)
        if damper: i = 2 * s.b.node(damper['z_m']); ph = s.V[i][:, None]; wd = 2 * math.pi * damper['f_Hz'] * soft; z = damper['damping_ratio']; g = damper['mass_kg'] * (wd ** 2 + 2j * z * wd * w) * w ** 2 / (wd ** 2 - w ** 2 + 2j * z * wd * w); X = (ph * q).sum(0) / (1 - g * (ph ** 2 / Dj).sum(0)); q = (s.F + g * ph * X) / Dj; r = w ** 2 * X / (wd ** 2 - w ** 2 + 2j * z * wd * w)
        st = s.stat + s.shape.T @ (q - s.F / wn ** 2); return np.abs(st), np.abs((s.V[-2][:, None] * q).sum(0)), np.abs(r)
    def fatigue(s, H, life, trig, dirs=TH, tk=None, a3=LINES[False]['a3'], a5=LINES[False]['a5']):  # 25 year damage for one row of stress per metre of wave; at every element with the line for welds left as they are
        f = s.w / 2 / math.pi; tk = s.tk if tk is None else tk; out = np.zeros(len(H))
        for U, Hs, Tp in SEA:
            S = jonswap(f, Hs, Tp); m0, m2 = np.trapezoid(S * H * H, f, axis=1), np.trapezoid(S * H * H * f * f, f, axis=1); f0 = np.sqrt(m2 / np.maximum(m0, 1e-9))
            for a, w_ in dirs: c = trig(math.radians(a)); out += rayleigh_damage(np.sqrt(m0) / 1e6 * c, life * share(U) * w_ * f0, tk, a3, a5) if c > 1e-9 else 0
        return out
    def welds(s, H, trig, dirs=TH):  # at the real ring welds: thinner wall beside each, its own line, its own offset
        p = lambda k: np.array([LINES[w['ground']][k] for w in s.W]); d = s.fatigue(H[s.at], life_s(s.L), trig, dirs, np.array([w['scf'] * thick(w['t'], w['ground']) for w in s.W]), p('a3'), p('a5')); return {w['id']: float(v) for w, v in zip(s.W, d)}
def life_s(L): return L['D']['life_years'] * 365.25 * 86400
def side(P, zeta=ZS, damper=None, soft=1.0): H, top, r = P.response(zeta, damper, soft); return P.welds(H, math.sin), top, r
if __name__ == '__main__':
    out = {}; Hm, Hb, M, F = wave50(); out.update(crest_airy_m=.5 * Hm, crest_steep_m=.65 * Hm, Hmax_m=Hm, breaking_limit_m=Hb, deck_m=L['z_ext_deck'], M50_wave_MNm=M / 1e6, F50_wave_MN=F / 1e6)
    print(f"50 year wave: Hmax {Hm:.1f} m (breaking limit {Hb:.1f}); crest {Hm*.5:.1f} m by Airy, about {Hm*.65:.1f} m steep; deck at {L['z_ext_deck']:.1f} m. Overturning at mudline {M/1e6:.0f} MNm, shear {F/1e6:.1f} MN")
    P = Pile(L); dp = L['damper']; life = life_s(L); dam = {}
    def note(k, w, P=P, **e): b = max(w, key=w.get); z = next(q['z'] for q in P.W if q['id'] == b); dam[k] = dict(worst_weld=b, weld_z_m=z, weld_damage=w[b], damage=w[b], z_m=z, with_design_factor_3=3 * w[b], **e); print(f"{k:34s} worst ring weld {b} at z {z:6.1f} m: {w[b]:.3f} of a life in {D['life_years']} years, times 3: {3 * w[b]:.2f}"); return w
    note('waves_alone_fore_aft', P.welds(P.response(ZA)[0], math.cos)); w0, top0, _ = side(P); note('side_no_damper', w0); note('side_no_damper_measured_damping', side(P, .0127)[0], damping=.0127); note('all_crosswind', P.welds(P.response(ZS)[0], lambda a: 1.0, [(90, 1.0)]))
    H = P.response(ZA)[0]; f = P.w / 2 / math.pi; out['wave_only_range_MNm'] = {}
    for nm, z in (('tower_base', tb + .5), ('mud_line', L['zmud'] + .5)):  # the waves' own part of the moment range, slope 4, 1e7 cycles, waves in line with the wind: what demand.py carries as WAVE
        j = int(np.argmin(abs(P.zc - z))); W = ring(L['od'](P.zc[j]), P.t[j])[1] / (L['od'](P.zc[j]) / 2); m = [(np.trapezoid(S * H[j] ** 2, f), np.trapezoid(S * H[j] ** 2 * f * f, f), share(U)) for U, Hs, Tp in SEA for S in [jonswap(f, Hs, Tp)]]; out['wave_only_range_MNm'][nm] = (sum(life * p_ * math.sqrt(m2 / m0) * (2 * math.sqrt(2 * m0)) ** 4 * 2 for m0, m2, p_ in m) / 1e7) ** .25 * W / 1e6
    print('the waves alone, moment range in 1e7 cycles at slope 4:', {k: round(v, 1) for k, v in out['wave_only_range_MNm'].items()}, 'MN m')
    if dp:
        w1, top1, r = side(P, damper=dp); note('side_with_damper', w1)
        for k, sf in (('10% too fast', 1.1), ('10% too slow', .9)): note(f'side_damper_{k.replace("% ", "pct_").replace(" ", "_")}', side(P, damper=dp, soft=sf)[0])
        Q = Pile(L, scour=1.3 * Dp); note('side_with_damper_scour_1p3D', side(Q, damper=dp)[0], P=Q); note('side_no_damper_scour_1p3D', side(Q)[0], P=Q)
        f = P.w / 2 / math.pi; sw = {}
        for U, Hs, Tp in SEA: S = jonswap(f, Hs, Tp); sw[U] = dict(top_mm=2e3 * math.sqrt(np.trapezoid(S * top1 ** 2, f)), top_without_mm=2e3 * math.sqrt(np.trapezoid(S * top0 ** 2, f)), damper_mm=2e3 * math.sqrt(np.trapezoid(S * r ** 2, f)))
        out['sway_two_sigma_side_waves'] = sw; k = P.response(ZS, dp); f1 = P.fn[0]; out['damper'] = dict(modal_mass_t=P.modal_mass / 1e3, mass_t=dp['mass_kg'] / 1e3, own_damping=dp['damping_ratio'], pendulum_m=dp['length_m'], f_Hz=dp['f_Hz'], stroke_per_sway=float(np.interp(2 * math.pi * f1, P.w, k[2] / np.maximum(k[1], 1e-12))), side_damage=max(w1.values()), side_damage_without=max(w0.values())); print('damper', {a: round(b, 3) for a, b in out['damper'].items()}); print('sway each way, two sigma, side waves:', {U: {a: round(b) for a, b in q.items()} for U, q in sw.items() if U in (8, 14, 24)})
    Dm = Demand(L, M_wave50=M); R = [w for w in ring_welds(L)]; use = {w['id']: with_factors(w, Dm) for w in R}; top = next(w for w in R if w['driven'] == DRIVEN_FLANGE); b = max((w for w in R if w is not top), key=lambda w: use[w['id']]); dam['wind_and_waves_fore_aft'] = dict(worst_weld=b['id'], z_m=b['z'], use=use[b['id']], lives_without_factor=life_used(b, Dm), life_factor=FACTOR, driving=b['driven'], line=LINES[b['ground']]['name'], weld_under_the_hammered_flange=use[top['id']], welds_ground_flush=sum(w['ground'] for w in R), welds=len(R)); print(f"wind and waves fore and aft, worse of the two loads: worst weld {b['id']} at {b['z']:.1f} m, {life_used(b, Dm):.2f} lives without any factor, {use[b['id']]:.2f} with life factor 3 and driving; weld under the hammered flange {use[top['id']]:.2f}")
    shown = w1 if dp else w0; b = max(shown, key=shown.get); dam['side_point'] = dam['side_with_damper'] if dp else dam['side_no_damper']; dam['side_point_at_our_welds'] = dict(under_can=b, z_m=next(q['z'] for q in P.W if q['id'] == b), damage=shown[b], with_design_factor_3=3 * shown[b], all_welds={n: round(v, 3) for n, v in shown.items() if v > .3}, damage_without_damper=max(w0.values()))
    Z_ = sorted({ZS, .0127, .015, .02, .0218, .03, .04}); out['side_damage_by_damping'] = {f'{z:.4f}': max(side(P, z)[0].values()) for z in Z_}; print('side weld damage by damping:', {k: round(v, 2) for k, v in out['side_damage_by_damping'].items()})
    i = int(np.argmin(abs(P.zc - L['zmud'] + .5 * Dp))); H = P.response(ZS, dp)[0]; f = P.w / 2 / math.pi
    with open(csv_path('pile_fatigue_bins'), 'w', newline='') as fh:
        w_ = csv.writer(fh); w_.writerow('U_m_s,Hs_m,Tp_s,probability,sigma_MPa_half_diameter_below_mudline_crosswind,f0_Hz'.split(','))
        for U, Hs, Tp in SEA: S = jonswap(f, Hs, Tp); m0, m2 = np.trapezoid(S * H[i] ** 2, f), np.trapezoid(S * H[i] ** 2 * f * f, f); w_.writerow([U, Hs, Tp, round(share(U), 4), round(math.sqrt(m0) / 1e6, 3), round(math.sqrt(m2 / m0), 4)])
    out.update(damage=dam); save('waves', out)
