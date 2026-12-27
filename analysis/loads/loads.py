"""Turn OpenFAST runs into analysis/loads/design_loads.json, case_extremes.csv and fatigue_bins.csv.

usage: loads.py            (reads every finished case under $OFAST_RUNS; set OFAST_RUNS if not ~/runs)
Values are characteristic loads as simulated. Partial safety factors are listed beside them and never multiplied in.
"""
import csv, json, math, re, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; TOOLS = ROOT / 'validation/openfast/tools'
sys.path.insert(0, str(TOOLS))
import deck, ringing
from fatigue import rainflow

M = json.load(open(ROOT / 'machine.json')); D = json.load(open(ROOT / 'build/derived.json')); SITE = M['site']; YEARS = M['life_years']
SPIN = 60.0; SLOPES = (3, 4, 10); YEAR_S = 365.25 * 86400
L1 = D['geometry']['hub_radius_m'] + D['shaft']['hub_to_mb_m']; L2 = L1 + D['shaft']['mb_to_mb_m']       # metres downwind of the rotor apex, along the shaft
NAC = ROOT / 'cad/nacelle/design.json'
TILT = math.radians(D['geometry']['tilt_deg'])
W_GEN = (D['masses']['reference_items']['generator_rotor'] + D['masses']['reference_items']['lss']) * 9.81      # hangs on the shaft; ElastoDyn puts it in the nacelle
X_GEN = (D['geometry']['overhang_m'] + -6.51668) / math.cos(TILT)                                            # its centre along the shaft from the apex

GAMMA = {'normal': 1.35, 'abnormal': 1.10, 'fatigue': 1.00}
KIND = [(r'^steady/', 'steady wind, no turbulence', 'normal'), (r'^ntm/', 'DLC 1.2 normal turbulence', 'normal'), (r'^etm/', 'DLC 1.3 extreme turbulence', 'normal'), (r'^gust/eog', 'extreme operating gust', 'normal'),
        (r'^gust/ecd', 'DLC 1.4 extreme coherent gust with direction change', 'normal'), (r'^gust/ews', 'DLC 1.5 extreme wind shear', 'normal'), (r'^stuck/', 'fault: pitch held or slow feather during a gust', 'abnormal'),
        (r'^storm/flat', 'parked in 50 m/s, blades not feathered (fault)', 'abnormal'), (r'^storm/.*yaw', 'parked and feathered in 50 m/s', 'normal')]


def bearing(e, a, b, extra=0.0):
    """Radial forces on two bearings at a and b metres from the rotor apex (kN), shaft as a simply supported beam."""
    s = b - a; fy, fz = e['LSShftFys'], e['LSShftFzs'] - 0.0
    my, mz = e['LSSTipMys'] + b * fz, e['LSSTipMzs'] - b * fy
    f1y, f1z = -mz / s, my / s; f2y, f2z = fy - f1y, fz - f1z
    if extra: w = extra / 1e3 * math.cos(TILT); k = (b - X_GEN) / s; f1z = f1z - w * k; f2z = f2z - w * (1 - k)
    return np.hypot(f1y, f1z), np.hypot(f2y, f2z)


def channels(e):
    """name -> (list of series, unit, what it is). Three blades give three series."""
    c = {}; bl = lambda n: [e[f'{n}{i}'] for i in (1, 2, 3)]; mn = lambda x: [v / 1e3 for v in x]
    c['blade_root_flap_moment'] = (mn(bl('RootMyb')), 'MNm', 'about the blade chord axis at the root, turns with pitch; positive bends the tip downwind at zero pitch')
    c['blade_root_edge_moment'] = (mn(bl('RootMxb')), 'MNm', 'about the axis normal to flap, turns with pitch')
    c['blade_root_bending_resultant'] = ([np.hypot(a, b) / 1e3 for a, b in zip(bl('RootMxb'), bl('RootMyb'))], 'MNm', 'pitch bearing overturning moment')
    c['blade_root_out_of_plane_moment'] = (mn(bl('RootMyc')), 'MNm', 'does not turn with pitch')
    c['blade_root_in_plane_moment'] = (mn(bl('RootMxc')), 'MNm', 'does not turn with pitch')
    c['blade_root_flap_shear'] = (mn(bl('RootFxb')), 'MN', ''); c['blade_root_edge_shear'] = (mn(bl('RootFyb')), 'MN', '')
    c['blade_root_axial_force'] = (mn([e['RootFzb1']]), 'MN', 'positive is tension')
    c['blade_root_pitching_moment'] = (mn([e['RootMzb1']]), 'MNm', 'about the pitch axis; ElastoDyn blades have no twist freedom and no prebend in the structure, so this one is a rough value')
    c['hub_thrust'] = (mn([e['RotThrust']]), 'MN', 'along the shaft, includes the weight component from 6 deg tilt'); c['rotor_torque'] = (mn([e['RotTorq']]), 'MNm', '')
    c['hub_fixed_tilt_moment'] = (mn([e['LSSTipMys']]), 'MNm', 'at the rotor apex, does not turn'); c['hub_fixed_yaw_moment'] = (mn([e['LSSTipMzs']]), 'MNm', 'at the rotor apex, does not turn')
    c['hub_rotating_bending_y'] = (mn([e['LSSTipMya']]), 'MNm', 'at the rotor apex, turns with the shaft'); c['hub_rotating_bending_z'] = (mn([e['LSSTipMza']]), 'MNm', 'at the rotor apex, turns with the shaft')
    c['hub_bending_resultant'] = (mn([np.hypot(e['LSSTipMys'], e['LSSTipMzs'])]), 'MNm', 'at the rotor apex')
    c['hub_fixed_side_force'] = (mn([e['LSShftFys']]), 'MN', ''); c['hub_fixed_vertical_force'] = (mn([e['LSShftFzs']]), 'MN', 'mostly rotor weight')
    c['hub_rotating_shear_y'] = (mn([e['LSShftFya']]), 'MN', ''); c['hub_rotating_shear_z'] = (mn([e['LSShftFza']]), 'MN', '')
    r1, r2 = bearing(e, L1, L2, W_GEN); c['main_bearing_1_radial'] = (mn([r1]), 'MN', f'upwind bearing, {L1:.2f} m from the apex (published spacing), with generator rotor and shaft weight'); c['main_bearing_2_radial'] = (mn([r2]), 'MN', f'downwind bearing, {L2:.2f} m from the apex')
    if NAC.exists():
        n = json.load(open(NAC))
        if 'bearing_u1' in n:
            oh = D['geometry']['overhang_m'] / math.cos(TILT); a, b = oh + n['bearing_u1']['value'] / 1e3, oh + n['bearing_u2']['value'] / 1e3
            r1, r2 = bearing(e, a, b, W_GEN); c['main_bearing_1_radial_team_layout'] = (mn([r1]), 'MN', f'row centre {a:.2f} m from the apex, from cad/nacelle/design.json; pressure cone offset not included'); c['main_bearing_2_radial_team_layout'] = (mn([r2]), 'MN', f'row centre {b:.2f} m from the apex')
    if 'GenTq' in e: c['generator_torque'] = (mn([e['GenTq']]), 'MNm', '')      # parked runs have no controller module
    for a, w in (('Fx', 'force downwind'), ('Fy', 'force sideways'), ('Fz', 'force up'), ('Mx', 'roll moment'), ('My', 'fore-aft moment'), ('Mz', 'yaw moment')):
        u = 'MN' if a[0] == 'F' else 'MNm'
        c[f'yaw_bearing_{a}'] = (mn([e[f'YawBr{a}p']]), u, w + ' at the tower top (z = 144.386 m)'); c[f'tower_base_{a}'] = (mn([e[f'TwrBs{a}t']]), u, w + ' at the tower base (z = 15 m)')
        c[f'mudline_{a}'] = ([e[f'-React{a}ss'] / 1e6], u, w + ' at the seabed (z = -30 m), monopile clamped there, no soil')
    c['yaw_bearing_bending_resultant'] = (mn([np.hypot(e['YawBrMxp'], e['YawBrMyp'])]), 'MNm', ''); c['tower_base_bending_resultant'] = (mn([np.hypot(e['TwrBsMxt'], e['TwrBsMyt'])]), 'MNm', '')
    c['mudline_bending_resultant'] = ([np.hypot(e['-ReactMXss'], e['-ReactMYss']) / 1e6], 'MNm', '')
    return c


def e_fix(e):
    for a in ('Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz'):
        e[f'-React{a}ss'] = e['-React' + a[0] + a[1].upper() + 'ss']
    return e


def prob(lo, hi, A=SITE['weibull_A_m_s'], k=SITE['weibull_k']): return math.exp(-(lo / A)**k) - math.exp(-(hi / A)**k)
def edges(u): return max(3, u - 1), min(25, u + 1)


def grows(e):
    """Parked runs: does the edgewise swing of any blade tip grow? Returns (swing in the first third, in the last third) of the last 40 s, in m, if the last is over 1.1 times the first and over 1 m."""
    t = e['Time']; T = t[-1]; a, b = (t >= T - 40) & (t < T - 80 / 3), t > T - 40 / 3; q = [(float(np.ptp(e[f'IPDefl{i}'][a])), float(np.ptp(e[f'IPDefl{i}'][b]))) for i in (1, 2, 3)]; q = max(q, key=lambda x: x[1])
    return q if q[1] > 1.1 * q[0] and q[1] > 1 else None


def main():
    ext, bins, meta, cut, mins, wild, nouse = {}, defaultdict(lambda: defaultdict(list)), {}, {}, {}, {}, {}
    done = sorted(p.parent for p in deck.RUNS.glob('*/*/done.json') if json.loads(p.read_text())['ok']); used = []
    for p in done:
        name = f'{p.parent.name}/{p.name}'; k = next((x for x in KIND if re.match(x[0], name)), None)
        if not k or 'try_' in name: continue
        e = e_fix(deck.outb(p / 'case.outb')); w = e['Time'] >= (SPIN if name.startswith(('ntm', 'etm')) else e['Time'][-1] - 40 if name.startswith(('steady', 'storm')) else 30.0); stop = ringing.clean_until(e)
        if stop < e['Time'][-1]: w = w & (e['Time'] < stop); cut[name] = stop
        if w.sum() < 20: nouse[name] = f'false one step forces from {stop:.1f} s on, before the counted part begins'; continue
        g = grows(e) if name.startswith('storm') else None
        if g:
            mx = lambda a, b, f: float(np.hypot(e[a], e[b])[w].max() / f); wild[name] = {'tip_edge_swing_first_third_m': round(g[0], 2), 'tip_edge_swing_last_third_m': round(g[1], 2), 'seconds_run': round(float(e['Time'][-1])), 'blade_root_bending_when_the_run_ended_MNm': float('%.4g' % max(mx(f'RootMxb{i}', f'RootMyb{i}', 1e3) for i in (1, 2, 3))), 'tower_base_bending_when_the_run_ended_MNm': float('%.4g' % mx('TwrBsMxt', 'TwrBsMyt', 1e3)), 'case': k[1]}; continue
        T = e['Time'][w]; used.append(name); dur = T[-1] - T[0]; mins[name] = dur / 60
        for c, (series, unit, what) in channels(e).items():
            meta[c] = (unit, what)
            for b, x in enumerate(series, 1):
                x = x[w]; i, j = int(x.argmax()), int(x.argmin()); q = ext.setdefault(c, [])
                q.append((float(x[i]), float(T[i]), float(x[j]), float(T[j]), float(x.mean()), name, b if len(series) > 1 else 0, k[1], k[2]))
                if name.startswith('ntm'):
                    r, _, n = rainflow(x); u = int(re.match(r'ntm/u(\d+)_', name)[1]); bins[c][u].append([float((n * r**m).sum()) / dur for m in SLOPES] + [name])
    loads = {}
    for c, q in ext.items():
        hi, lo = max(q, key=lambda r: r[0]), min(q, key=lambda r: r[2]); fac = max(q, key=lambda r: max(abs(r[0]), abs(r[2])) * GAMMA[r[8]])
        sig = lambda v: float('%.4g' % v)
        o = {'unit': meta[c][0], 'what': meta[c][1],
             'ultimate_max': {'value': sig(hi[0]), 'kind': 'computed', 'case': f'{hi[7]} ({hi[5]})', 'time_s': round(hi[1], 2), 'partial_safety_factor_not_applied': GAMMA[hi[8]], 'file': 'analysis/loads/case_extremes.csv'},
             'ultimate_min': {'value': sig(lo[2]), 'kind': 'computed', 'case': f'{lo[7]} ({lo[5]})', 'time_s': round(lo[3], 2), 'partial_safety_factor_not_applied': GAMMA[lo[8]], 'file': 'analysis/loads/case_extremes.csv'},
             'governing_once_factored': {'case': fac[5], 'characteristic_value': sig(fac[0] if abs(fac[0]) > abs(fac[2]) else fac[2]), 'partial_safety_factor_not_applied': GAMMA[fac[8]]}}
        if bins[c]:
            us = np.array(sorted(bins[c])); allu = np.arange(3, 26, 2); o['damage_equivalent_range'] = {}
            for i, m in enumerate(SLOPES):
                rate = np.array([np.mean([r[i] for r in bins[c][u]]) for u in us]); full = np.interp(allu, us, rate**(1 / m))**m
                S = sum(prob(*edges(u)) * f for u, f in zip(allu, full))                       # range^m per second of the life
                S10 = sum((math.exp(-math.pi / 4 * (edges(u)[0] / 10)**2) - math.exp(-math.pi / 4 * (edges(u)[1] / 10)**2)) * f for u, f in zip(allu, full))
                o['damage_equivalent_range'][f'm{m}'] = {'value_at_1Hz_equivalent': sig(S**(1 / m)), 'value_at_1e7_cycles': sig((S * YEARS * YEAR_S / 1e7)**(1 / m)), 'value_at_1Hz_if_class_I_wind': sig(S10**(1 / m)), 'kind': 'computed', 'file': 'analysis/loads/fatigue_bins.csv'}
        loads[c] = o
    nb = sorted({(u, r[3]) for c in list(bins)[:1] for u in bins[c] for r in bins[c][u]}); per = {str(u): sum(1 for a, _ in nb if a == u) for u in sorted({a for a, _ in nb})}
    out = {'about': {'made_by': 'analysis/loads/loads.py', 'date': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), 'status': STATUS(per), 'code': 'OpenFAST 3.5.3 (single precision build), ROSCO 2.10.6, IEA-15-240-RWT monopile decks, ElastoDyn blades',
                     'life_years': YEARS, 'wind_distribution': f"site Weibull A {SITE['weibull_A_m_s']} m/s, k {SITE['weibull_k']}, 3 to 25 m/s; class I column uses a Rayleigh mean of 10 m/s", 'turbulence': f"IEC normal turbulence, Iref {SITE['turbulence_Iref']}, Kaimal",
                     'seeds_per_wind_speed': per, 'minutes_counted_per_seed': {u: round(float(np.mean([mins[r[3]] for r in bins[next(iter(bins))][int(u)]])), 1) for u in per}, 'winds_with_no_run_are': 'every 2 m/s from 3 to 25 is interpolated between the winds that ran, in range, not in damage; below the lowest wind its value is held, which is on the high side', 'equivalent_cycles': f'1 Hz equivalent means {YEARS * YEAR_S:.4g} cycles in {YEARS} years; 1e7 column is the same damage in 1e7 cycles',
                     'partial_safety_factors': {'source': 'IEC 61400-1 ed.3 table 3', 'load_normal': 1.35, 'load_abnormal_fault': 1.10, 'load_fatigue': 1.00, 'load_favourable_gravity': 0.9, 'applied_in_this_file': False, 'material_and_consequence_factors': 'belong to each part, not here'},
                     'runs_cut_short_at_the_first_false_force_spike': {n: f'used up to {s:.0f} s' for n, s in cut.items()} or 'none',
                     'cases_with_nothing_usable_left_out': nouse or 'none',
                     'unstable_cases_left_out_of_the_maxima': {'why': 'the edgewise shaking of the parked blades is still growing when the run ends, so the load depends on when it was stopped. It is not a load to size for; the case has to be made stable (yaw kept into the wind, blade damping) or ruled out', 'cases': wild} if wild else 'none',
                     'not_included': ['start, stop and idling cycles in fatigue', 'soil under the monopile', 'magnetic pull of the generator', 'wake of neighbouring turbines', 'yaw misalignment in normal turbulence'],
                     'main_bearing_model': f'statically determinate shaft on two bearings; generator rotor and shaft weight {W_GEN / 1e6:.2f} MN at {X_GEN:.2f} m from the apex added by hand'},
           'loads': loads}
    (HERE / 'design_loads.json').write_text(json.dumps(out, indent=1))
    with open(HERE / 'case_extremes.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['load', 'unit', 'case', 'case_type', 'blade', 'max', 'time_of_max_s', 'min', 'time_of_min_s', 'mean', 'partial_safety_factor_not_applied'])
        for c, q in ext.items():
            for r in q: w.writerow([c, meta[c][0], r[5], r[7], r[6] or '', '%.5g' % r[0], '%.2f' % r[1], '%.5g' % r[2], '%.2f' % r[3], '%.5g' % r[4], GAMMA[r[8]]])
    with open(HERE / 'fatigue_bins.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['load', 'unit', 'wind_bin_m_s', 'series_counted', 'hours_per_year_at_site'] + [f'DEL_1Hz_range_m{m}' for m in SLOPES])
        for c in bins:
            for u in sorted(bins[c]): w.writerow([c, meta[c][0], u, len(bins[c][u]), '%.0f' % (8766 * prob(*edges(u)))] + ['%.5g' % (np.mean([r[i] for r in bins[c][u]])**(1 / m)) for i, m in enumerate(SLOPES)])
    print('cut', cut, 'cases', len(used), 'seeds per bin', per)
    for c, o in loads.items(): print(f"{c:36s} {o['unit']:4s} max {o['ultimate_max']['value']:>9} [{o['ultimate_max']['case'][-28:]}] min {o['ultimate_min']['value']:>9}", {k: v['value_at_1Hz_equivalent'] for k, v in o.get('damage_equivalent_range', {}).items()})


def STATUS(per):
    n = [v for v in per.values()]
    if not n or not any(n): return 'FIRST VERSION, partial: no turbulent runs yet, so no fatigue; ultimates are from the cases listed in case_extremes.csv only'
    return f'turbulence at {", ".join(per)} m/s, {min(n)} to {max(n)} seed(s) each, five minutes counted per seed (ten asked for by IEC with six seeds); ultimates cover only the cases in case_extremes.csv'


if __name__ == '__main__': main()
