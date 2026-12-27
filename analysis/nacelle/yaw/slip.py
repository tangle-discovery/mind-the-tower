#!/usr/bin/env python
"""What holds the nacelle straight, when it slips, how far, and what that does to the disc.  python analysis/nacelle/yaw/slip.py
Reads series.json (yaw moment over time, nacelle held fast), cad sizes and masses. Writes slip.json."""
import json, math, sys, csv, subprocess
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
from layout import *
HERE = Path(__file__).resolve().parent
SR = json.loads((HERE / 'series.json').read_text()); DL = json.loads((ROOT / 'analysis/loads/design_loads.json').read_text())['loads']['yaw_bearing_Mz']; LD = json.loads((ROOT / 'analysis/nacelle/bearings/loads.json').read_text())
# ---- one caliper, from the maker's sheet: Svendborg BSAB 120 dual action, P-7575-SV 7/20, page 46: 339.3 cm2 of piston each side, 210 kg, 500 x 310 x 274 mm, pad 50,000 mm2 and 7 mm to wear; 160 bar holding, 30 bar slewing (same catalogue, yaw brake circuit)
A_p, P_hold, P_slew, MU, PAD, WEAR = 339.3e-4, 160e5, 30e5, .40, .05, 7e-3; n = int(v('yaw_calipers')); r = Y.r_pad / 1e3; Fc = A_p * P_hold
brake = lambda mu, p=P_hold: n * 2 * mu * A_p * p * r / 1e6
nd = Y.n; ratio = Y.zg / Y.zp; pin = v('yaw_motor_brake_slip_kNm') / 1e3; drives = nd * pin * ratio; JT = json.loads((ROOT / 'analysis/nacelle/joints.json').read_text())['yaw']; roll = JT.get('friction_torque_at_rest_MNm', JT['friction_torque_MNm'])
hold = {k: brake(m) + drives * d + roll for k, m, d in (('dirty pads, friction 0.30', .30, .85), ('as in the catalogue, friction 0.40', .40, 1.), ('fresh and dry, friction 0.50', .50, 1.15))}; H = hold['as in the catalogue, friction 0.40']; lo, hi = min(hold.values()), max(hold.values())
# ---- how heavy the head is to turn about the tower
bl = D['blade']; sp = np.array(bl['span']) if "span" in bl else np.linspace(0, 1, len(bl["mass_kg_m"])); L_ = G['blade_length_m']; rad = G['hub_radius_m'] + sp * L_ if 'hub_radius_m' in G else 3.97 + sp * L_; J_bl = 3 * np.trapezoid(np.array(bl['mass_kg_m']) * rad ** 2, sp * L_)
own = [(m['kg'], m['station_m']) for m in LD['masses']]; parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}; pm = lambda *k: sum(x for i, x in parts.items() if i.startswith(k)); st = pm('stator_', 'slot_wedge', 'phase'); rest = sum(parts.values()) - st - pm('rotor_', 'magnet', 'brake_disc', 'main_shaft', 'mb1', 'mb2')
I = J_bl / 2 + sum(m * x * x for m, x in own) + st * 6.55 ** 2 + rest * 4. ** 2 + (st + own[2][0]) * 5. ** 2 / 2
def ride(M, dt, Hs, kin=.9):
    """rigid head on a dry brake: stays until the wind passes Hs, then slides against kin x Hs until it stops. Moments in MNm"""
    sub = 10; t = np.arange(len(M)) * dt; tt = np.arange(0, t[-1], dt / sub); m = np.interp(tt, t, M); w = th = 0.; path = E = 0.; far = 0.; n_ = 0; wmax = 0.
    for x in m:
        if w == 0.:
            if abs(x) <= Hs: continue
            w = 1e-12 * np.sign(x); n_ += 1
        a = (x - kin * Hs * np.sign(w)) * 1e6 / I; w2 = w + a * dt / sub
        if w2 * w <= 0: w = 0.; continue
        w = w2; d = w * dt / sub; th += d; path += abs(d); E += kin * Hs * 1e6 * abs(d); far = max(far, abs(th)); wmax = max(wmax, abs(w))
    return dict(slips=n_, turned_deg=round(math.degrees(th), 2), farthest_deg=round(math.degrees(far), 2), path_deg=round(math.degrees(path), 2), heat_MJ=round(E / 1e6, 2), fastest_deg_s=round(math.degrees(wmax), 2))
dt = SR['dt_s']; turb = {k: y for k, y in SR['runs'].items() if k.startswith('turb')}; ecd = {k: y for k, y in SR['runs'].items() if k.startswith('gust')}; top = max(max(map(abs, y)) for y in turb.values()); of = max(abs(DL['ultimate_max']['value']), abs(DL['ultimate_min']['value'])); f = of / max(max(map(abs, y)) for y in ecd.values())
# a rotor that swings about the tower drives half its blades into the wind and half out of it: moment against the swing = C x rate, lift slope 2 pi on the real chord, 3 blades, r^2/2 the mean of y^2 over a turn. Stalled blades give less, so half of it is run too
om = D['rating']['rated_rpm'] * math.pi / 30 if 'rated_rpm' in D['rating'] else .785; rr_ = rad[-1] * 0 + (rad if len(rad) == len(bl['chord_m']) else np.interp(np.linspace(0, 1, len(bl['chord_m'])), sp, rad)); Cd = 3 * .5 * 1.225 * om * 2 * math.pi * np.trapezoid(np.array(bl['chord_m']) * rr_ ** 3 / 2, rr_)
turbulent = {k: [ride(np.array(y), dt, h) for y in turb.values()] for k, h in hold.items()}
cases = [dict(H=h * 1e6, f=ff, c=c, hold=k, load=l) for k, h in hold.items() for l, ff in (('as our model has it', 1.), ('scaled to the peak of OpenFAST', f), ('the same with the load factor 1.35', 1.35 * f)) for c in (1., .5)]; cases[8]['keep'] = True
G_ = json.loads(subprocess.run(['node', str(HERE / 'gust.mjs'), json.dumps(dict(I=I, C=Cd, cases=cases))], capture_output=True, text=True, check=True).stdout); trace = [g_.pop('trace') for g_ in G_ if 'trace' in g_]
for g_ in G_: g_['hold_MNm'] = round(g_.pop('H') / 1e6, 1); g_['air_damping'] = {1.: 'full', .5: 'half'}[g_.pop('c')]; g_['load_scale'] = round(g_.pop('f'), 2)
pickw = lambda l, h=None: max((g_ for g_ in G_ if g_['load'].startswith(l) and (h is None or g_['hold'] == h)), key=lambda x: x['path_deg']); worst = pickw('scaled'); w135 = pickw('the same'); res = turbulent; J_ax = D['rotor']['inertia_kgm2'] if 'rotor' in D and 'inertia_kgm2' in D['rotor'] else J_bl
# ---- the disc: heat of the worst slip, and dust. Heat goes into the rubbed faces; dust by a wear rate
share = brake(MU) / H; ring_area = 2 * math.pi * Y.r_pad / 1e3 * .138 * 2; heat = lambda g_: g_['heat_MJ'] * 1e6 * share / (ring_area * max(min(math.degrees(g_['path_deg'] * math.pi / 180) / (360 / n) , 1.), n * PAD / ring_area * 2)); dTf = lambda g_: 2 * heat(g_) / max(g_['seconds'], .1) * math.sqrt(max(g_['seconds'], .1) / (math.pi * 50 * 7850 * 480)); k_w = .2 / 3.6     # cm3 per MJ
dT = dTf(worst); drag = brake(MU, P_slew); turns = 40.; year = drag * turns * 2 * math.pi; pads = 2 * n * PAD * WEAR * 1e6
p90 = float(np.percentile(np.abs(np.concatenate([np.array(y) for y in turb.values()])), 90)); quiet = {V: float(np.mean(np.abs(np.concatenate([np.array(y) for k, y in turb.items() if f' {V} m/s' in k])) > drives + drag + roll)) for V in (20, 25)}
stuck = {V: round(float(np.mean(np.concatenate([np.array(y) for k, y in turb.items() if f' {V} m/s' in k]) > drives - drag - roll)) / 1 + 0., 3) for V in (20, 25)}; quiet = {k: round(x, 3) for k, x in quiet.items()}
out = dict(source='analysis/nacelle/yaw/slip.py', kind='computed; dry friction, stiff tower', caliper=dict(maker='Svendborg BSAB 120 dual action, catalogue P-7575-SV 7/20, page 46', kind='published', piston_cm2_each_side=339.3, clamp_kN=round(Fc / 1e3), braking_kN=round(2 * MU * Fc / 1e3), mass_kg=210), calipers=n, pad_radius_mm=round(Y.r_pad), brake_MNm=round(brake(MU), 1), drives=nd, motor_brake_slip_at_pinion_kNm=round(pin * 1e3), drives_MNm=round(drives, 1), bearing_friction_MNm=roll,
    holds_MNm={k: round(h, 1) for k, h in hold.items()}, moments_MNm=dict(ordinary_turbulence_largest=round(top, 1), gust_that_turns_our_model=round(of / f, 1), gust_that_turns_openfast=round(of, 1), with_load_factor=round(of * 1.35, 1)), head_inertia_kgm2=float(f'{I:.3g}'), air_damping_MNm_per_deg_s=round(Cd * math.pi / 180 / 1e6, 1), turbulence_runs=res, gust_runs=G_, gust_trace_0p1s_moment_and_angle=trace, worst_slip_in_the_gust=worst, worst_with_load_factor=w135,
    tilt_from_slipping_MNm=dict(value=round(J_ax * om * math.radians(worst['fastest_deg_s']) / 1e6, 1), how='rotor inertia x speed x slip rate: a spinning rotor that turns sideways pushes the nose up or down'), most_the_tower_can_feel_MNm=round(hi, 1), disc=dict(warms_by_K=round(dT, 1), dust_per_worst_slip_cm3=round(worst['heat_MJ'] * share * k_w, 3), slewing_drag_MNm=round(drag, 1), dust_per_year_from_slewing_cm3=round(year * k_w), pads_on_board_cm3=round(pads), wear_rate_assumed='0.2 cm3 per kWh, usual for organic linings as the designer remembers it; the pad maker settles it', slewing_assumed=f'{turns:.0f} full turns a year in all, assumed; a yaw log settles it'),
    wind_moment_90_percent_MNm=round(p90, 1), share_of_time_the_wind_drags_the_drives_backwards=quiet, share_of_time_the_drives_cannot_turn_against_the_wind=stuck)
(HERE / 'slip.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: x for k, x in out.items() if k not in ('turbulence_runs', 'gust_runs', 'gust_trace_0p1s_moment_and_angle')}, indent=0)); [print(g_['load'][:12], g_['hold'][:12], g_['air_damping'], g_['side'], g_['path_deg'], 'deg', g_['fastest_deg_s'], 'deg/s', g_['seconds'], 's', g_['heat_MJ'], 'MJ') for g_ in G_]; [print(k, [(x['slips'], x['path_deg']) for x in z]) for k, z in res.items()]
