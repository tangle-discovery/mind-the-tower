#!/usr/bin/env python
"""Tower rows, on the support team's own beam of tower, pile and sand (analysis/support/frequency.py, lift.py).
rows: the-belly-shakes, blade-mating-waves
usage: python3 analysis/frontier/sea.py [ids]   seconds"""
import sys
from fr import *
sys.path.insert(0, str(ROOT / 'analysis/support')); import frequency as FQ, lift as LF
L = FQ.L; want = sys.argv[1:] or ['the-belly-shakes', 'blade-mating-waves']; rho = 1.225; al = D['site']['shear_exponent']; hub = D['geometry']['hub_height_m']; tt = L['tt']; wall = lambda z: next(q['t'] for q in L['tower'] if q['z0'] - .02 <= z <= q['z1'] + .02)

if 'the-belly-shakes' in want:
    # second mode; then the swing where shedding keeps time with it. The wake pushes with 1/2 rho V^2 D clat wherever the local wind lies within +-30 % of the resonant one (lock-in),
    # but the pushes agree along the tower only over a stretch of j diameters. Everything uncertain is swept: Strouhal, damping, lift, stretch.
    cases = {}
    for base in ('pisa', 'fixed', 'report'):
        f, b, _ = FQ.model(base); w, V = b.modes(3, (0, 1) if base == 'fixed' else ()); y = V[0::2, 1]; z = b.z; i0 = z >= L['tb']; k = int(np.argmax(abs(y) * i0 * (z < tt - 20))); y = y / y[k]; kap = np.gradient(V[1::2, 1] / V[0::2, 1][k], z)
        cases[base] = dict(hz=f[1], hz1=f[0], belly_m=z[k], top_over_belly=abs(y[-1]), z=z, y=y, m=V[0::2, 1][k] ** -2, kap=kap)
    c = cases['pisa']; z, y, f2 = c['z'], c['y'], c['hz']; up = z >= L['tb']; od = np.array([L['od'](q) for q in z]); Db = L['od'](c['belly_m']); rows = []; dz = np.gradient(z)
    def swing(St, ld, cl, j, V):  # V: wind at the hub that keeps time at the belly
        Vz = V * (np.maximum(z, 1) / hub) ** al; ok = up & (abs(St * Vz / od / f2 - 1) < .3) & (abs(z - c['belly_m']) < j * Db / 2); F = np.sum(.5 * rho * Vz[ok] ** 2 * od[ok] * cl * abs(y[ok]) * dz[ok]); return F / (c['m'] * (2 * PI * f2) ** 2 * ld / PI)
    # lift felt by a smooth cylinder at Reynolds 1e7: EN 1991-1-4 table E.3 gives 0.2 at 5e6 and 0.3 at 1e7; one at rest shows as little as 0.05
    for St in (.2, .24, .27, .3):
        Vb = f2 * Db / St; Vh = Vb * (hub / c['belly_m']) ** al
        for ld in (.02, .03):
            for cl in (.05, .3):
                for j in (4, 12): a = swing(St, ld, cl, j, Vh); rows.append(dict(St=St, wind_at_hub=Vh, log_decrement=ld, lift=cl, stretch_diameters=j, belly_swing_m=a, top_swing_m=a * c['top_over_belly'], top_g=a * c['top_over_belly'] * (2 * PI * f2) ** 2 / G))
    A = [r['belly_swing_m'] for r in rows]; lo, hi = min(A), max(A); Vs = [r['wind_at_hub'] for r in rows if r['St'] >= .24]
    # bending in the wall per metre of belly swing, at the worst weld line between 60 and 100 m; crack life on EN 1993-1-9 class 90, slope 3 then 5
    zz = (z > 60) & (z < 100); sig = max(200e9 * abs(c['kap'][zz]) * od[zz] / 2) / 1e6; hrs = lambda a: (lambda S: (2e6 * (90 / S) ** 3 if S > 90 * .4 ** (1 / 3) else 5e6 * (66.3 / S) ** 5) / f2 / 3600)(2 * a * sig)
    g = lambda a: a * c['top_over_belly'] * (2 * PI * f2) ** 2 / G; dg = [cases[k] for k in cases]
    verdict(__file__, 'the-belly-shakes', 'agrees', f"Our own tower does it: its second note is {f2:.2f} Hz, its belly sits {c['belly_m']:.0f} m above the sea and swings {1 / c['top_over_belly']:.1f} times as far as the top, in a wind of {min(Vs):.0f} to {max(Vs):.0f} m/s at the hub. How far, we cannot say either: from {lo * 100:.0f} cm to {hi:.1f} m, on numbers nobody has measured at this size. The nacelle would feel {g(lo):.3f} to {g(hi):.1f} g, so its alarm may stay silent.", number=1 / c['top_over_belly'], unit='belly swing over top swing', why_this_test='Beam of tower, pile and sand from the support work; second mode; then shedding in step with it, with every unsure number swept.',
        inputs=dict(diameter_at_belly_m=Db, shear=al, mass_on_top_t=FQ.RNA / 1e3, second_mode_by_footing_Hz={k: v['hz'] for k, v in cases.items()}, belly_height_by_footing_m={k: v['belly_m'] for k, v in cases.items()}, top_over_belly_by_footing={k: v['top_over_belly'] for k, v in cases.items()}),
        assumed=['Strouhal 0.24 to 0.30 (the 14 MW paper), 0.20 as a low case', 'log decrement 2 to 3 percent', 'lift 0.05 (a cylinder at rest) to 0.3 (EN 1991-1-4)', 'the pushes agree over 4 to 12 diameters', 'the swing does not make the lift grow'], would_change_it='A strain gauge at the belly of a parked machine in a gale.',
        numbers=dict(sweep=rows, critical_wind_at_hub=dict(lowest=min(Vs), highest=max(Vs)), swing_belly_m=dict(low=lo, high=hi, times=hi / lo), top_acceleration_g=dict(low=g(lo), high=g(hi)), wall_stress_MPa_per_m=sig, hours_to_crack_class_90=dict(low_swing=hrs(lo), high_swing=hrs(hi)), our_rough_sum_said_Hz=1.25, cut_out_m_s=D['rating']['cut_out_m_s'], share_of_cases_top_under_0_1_g=float(np.mean([r['top_g'] < .1 for r in rows]))))
    print({k: (round(v['hz'], 3), round(v['belly_m']), round(v['top_over_belly'], 3)) for k, v in cases.items()}, 'winds', sorted(set(round(r['wind_at_hub'], 1) for r in rows)), 'swing', lo, hi, 'g', g(lo), g(hi), 'MPa/m', sig, 'hours', hrs(lo), hrs(hi), 'mode mass', c['m'])

if 'blade-mating-waves' in want:
    M = D['masses']; bl = D['blade']; rows = []; base = M['nacelle_kg'] + M['hub_kg'] + M['yaw_bearing_kg']
    for nb in (0, 2):
        for ze in (.01, .03):
            for Tp in (4, 5, 6, 7, 7.9): f, sg, sv = LF.sway(ze, 1.0, Tp, base + nb * bl['mass_kg']); rows.append(dict(blades_on=nb, damping=ze, Tp=Tp, tower_Hz=f, hub_two_sigma_m=2 * sg, limit_Hs_for_0_3_m=.3 / (2 * sg)))
    # the blade on its rope: sway from gusts along the rotor axis. Kaimal wind, gusts averaged over the blade's face, own damping only from the wind
    def hang(U, rope, side, I=.10):
        F, off, T, area = LF.blade_hang(U, rope, side=side); cd = 1.5 if side == 'flat' else .8; m = bl['mass_kg'] + 60e3; w0 = math.sqrt(G / rope); n = np.linspace(1e-4, 1, 40000); Lu = 340.2; S = (I * U) ** 2 * 4 * Lu / U / (1 + 6 * n * Lu / U) ** (5 / 3)
        adm = 1 / (1 + (2 * n * math.sqrt(117 * 4) / U) ** (4 / 3)) ** 2; w = 2 * PI * n; cc = rho * U * cd * area; H = (rho * U * cd * area) ** 2 / (m * m * (w0 * w0 - w * w) ** 2 + (cc * w) ** 2); return 2 * math.sqrt(trapz(S * adm * H, n)), 2 * PI / w0
    H = [dict(wind=U, rope_m=r, side=sd, blade_two_sigma_m=hang(U, r, sd)[0], period_s=hang(U, r, sd)[1]) for U in (6, 8, 10, 12) for r in (10, 25, 60) for sd in ('edge', 'flat')]
    pick = lambda **k: next(r for r in rows if all(r[a] == b for a, b in k.items())); gain = {Tp: pick(blades_on=2, damping=.01, Tp=Tp)['hub_two_sigma_m'] / pick(blades_on=2, damping=.03, Tp=Tp)['hub_two_sigma_m'] for Tp in (4, 5, 6, 7, 7.9)}; bare = [r['hub_two_sigma_m'] for r in rows if r['blades_on'] == 2 and r['damping'] == .01]; hh = {sd: [r['blade_two_sigma_m'] for r in H if r['side'] == sd and r['wind'] <= 10] for sd in ('edge', 'flat')}
    e8, f8 = (max(r['blade_two_sigma_m'] for r in H if r['side'] == sd and r['rope_m'] == 25 and r['wind'] == 8) for sd in ('edge', 'flat')); two = [r['hub_two_sigma_m'] for r in rows if r['blades_on'] == 2 and r['damping'] == .01 and r['Tp'] >= 5]
    verdict(__file__, 'blade-mating-waves', 'agrees', f"In a one metre sea our bare tower, two blades on, rocks its hub by {min(two) * 100:.0f} to {max(two) * 100:.0f} cm each way. A blade on 25 m of rope in 8 m/s swings {e8 * 100:.0f} cm if it hangs edge to the wind, but {f8 * 100:.0f} cm if it hangs flat to it. So the hub is what moves, as long as you hang the blade the right way. A damper lets the sea be {min(gain.values()):.1f} to {max(gain.values()):.1f} times higher; at sea they measured 1.6.", number=gain[7.9], unit='times the wave height for the same hub motion, with a damper', why_this_test='First mode of tower and pile under a JONSWAP sea of Hs 1.0 m, peak period 4 to 7.9 s, damping 1 and 3 percent; the blade as a pendulum in Kaimal gusts.',
        inputs=dict(Hs_m=1.0, turbulence=.10, yoke_t=60, tower_Hz_two_blades=pick(blades_on=2, damping=.01, Tp=6)['tower_Hz']), assumed=['no tag lines on the blade: with them it swings less', 'waves from one direction, along the rotor axis', 'damping 1 percent bare, 3 percent with damper, as in the row', 'gusts averaged over the face of the blade (Vickery)'], would_change_it='Waves shorter than 4.5 s: then the hub moves less than the blade. A longer rope: at 60 m the blade swings further than the hub.', numbers=dict(hub=rows, blade=H, damper_gain=gain))
