#!/usr/bin/env python3
"""OpenFAST loads (analysis/loads) into the bins of loads.json.

usage: from_openfast.py            compare the steady and turbulent runs with the strip model of loads.py, show which way the bearing life would move, write nothing
       from_openfast.py --write    also replace loads.json, but only with six seeds of ten minutes at every wind, as IEC 61400-1 asks; otherwise stop with exit code 2
OpenFAST gives thrust and moments with the weight of blades and hub in them. bearings.py adds the weights itself, so they are taken out here.
"""
import csv, json, math, os, re, sys
from collections import defaultdict
import numpy as np
sys.dont_write_bytecode = True
import loads as LD
HERE, ROOT, G = LD.HERE, LD.ROOT, LD.G; SRC = os.path.join(ROOT, 'analysis/loads'); NAMES = dict(T='hub_thrust', Mtilt='hub_fixed_tilt_moment', Myaw='hub_fixed_yaw_moment')
RATE = 0.13    # Hz, how often the hub moments cross their mean upwards; computed from the simulator records behind check_sim_loads.json
SEEDS, MINUTES = 6, 10   # what IEC 61400-1 asks for at every wind
TWO_SLOPE = 0.78  # the second estimate of the spread, below, came out at 0.78 of the true spread on the same records


def refuse(t): sys.stdout.flush(); print('\n' + '!' * 100 + f'\n!!! REFUSED: {t}\n!!! loads.json is unchanged, the bearing ratings still stand on loads.py\n' + '!' * 100, file=sys.stderr); sys.exit(2)


def read():
    j = json.load(open(os.path.join(SRC, 'design_loads.json'))); case = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(SRC, 'case_extremes.csv'))):
        for k, n in {**NAMES, 'Fz': 'hub_fixed_vertical_force', 'Mres': 'hub_bending_resultant'}.items():
            if r['load'] == n: case[r['case']][k] = [float(r[c]) * 1e6 for c in ('mean', 'max', 'min')]
    dele = {(r['load'], float(r['wind_bin_m_s'])): [float(r[f'DEL_1Hz_range_m{m}']) * 1e6 for m in (3, 4)] for r in csv.DictReader(open(os.path.join(SRC, 'fatigue_bins.csv')))}
    return j, case, dele


def weights(d):
    """what blades and OpenFAST's own hub (69 t, centre on the apex) put into its hub loads: push along the shaft, force down, moment about the apex (nose down is negative)"""
    m = LD.masses(d, drawn=False)[0]; b = m[0]; hub = d['masses']['hub_kg']; t = math.radians(d['geometry']['tilt_deg']); arm = m[1]['station_m'] - b['station_m']
    return (b['kg'] + hub) * G * math.sin(t), (b['kg'] + hub) * G * math.cos(t), -b['kg'] * G * math.cos(t) * arm


def gust(d):
    """the OpenFAST gust that pushes the hub hardest nose down, as one extreme case with the keys of loads.py, or None if it is not on file. The file gives peaks, not what happens together:
    thrust is the least of the case, yaw is what the largest bending of the case leaves beside the tilt. Load factor 1.35 of its case on the wind, 1.1 on weight"""
    try: case = read()[1]
    except OSError: return None
    case = {c: v for c, v in case.items() if c.startswith('gust')}
    if not case or 'Mtilt' not in next(iter(case.values())): return None
    c = min(case, key=lambda k: case[k]['Mtilt'][2]); v = case[c]; Wx, _, Wm = weights(d); s = d['scale']; tilt = v['Mtilt'][2]; yaw = math.sqrt(max(v['Mres'][1]**2 - tilt**2, 0))
    return dict(name=f'OpenFAST {c}', T_N=1.35 * (v['T'][2] - Wx) * s**2, Mtilt_Nm=1.35 * (tilt - Wm) * s**3, Myaw_Nm=1.35 * yaw * s**3, weight_factor=1.1)


def turbulent_bins(d, r, case, dele, record):
    """same keys as loads.py, one line for every wind that ran. record: seconds counted in one run. Means: average over the seeds. Spread: (max - min) / 2 over the usual peak of a Gaussian record of that length; checked with the damage ranges of slopes 3 and 4"""
    Wx, _, Wm = weights(d); sample, _ = LD.aero(d, r, 0); st = d['site']; cdf = lambda v: 1 - math.exp(-(v / st['weibull_A_m_s'])**st['weibull_k']); out = []
    a = math.sqrt(2 * math.log(RATE * record)); peak = a + 0.577 / a; by = defaultdict(list); two = lambda e: e[1]**4 / e[0]**3 / (2 * 2**.5 * math.gamma(3) / math.gamma(2.5)) / TWO_SLOPE
    for c, v in case.items():
        m = re.match(r'ntm/u(\d+)_', c)
        if m: by[float(m[1])].append(v)
    for V in sorted(by):
        sig = st['turbulence_Iref'] * (0.75 * V + 5.6); q = sample(V, sig); lo, hi = max(d['rating']['cut_in_m_s'], V - 1), min(d['rating']['cut_out_m_s'], V + 1); b = dict(wind_m_s=V, fraction_of_time=cdf(hi) - cdf(lo), sigma1_m_s=sig, rpm=float(q['rpm']))
        for k, w0, u in (('T', Wx, 'N'), ('Mtilt', Wm, 'Nm'), ('Myaw', 0, 'Nm')):
            x = np.array([s[k] for s in by[V]]); b[f'{k}_mean_{u}'] = float(x[:, 0].mean() - w0); b[f'{k}_std_{u}'] = s1 = float((x[:, 1] - x[:, 2]).mean() / 2 / peak); e = dele.get((NAMES[k], V))
            if e is None: refuse(f'fatigue_bins.csv has no row for {NAMES[k]} at {V:g} m/s')
            if k != 'T' and abs(two(e) / s1 - 1) > 0.3: print(f'!!! {V:g} m/s {k}: spread {s1/1e6:.2f} MNm from the peaks, {two(e)/1e6:.2f} from the damage ranges. Look at the record before trusting either')
        b['T_top_N'] = float(max(s['T'][1] for s in by[V]) - Wx); out.append(b)
    return out


def steady_table(d, r, case):
    Wx, Wz, Wm = weights(d); flat = json.loads(json.dumps(d)); flat['site']['shear_exponent'] = 0.0; with_, without = LD.aero(d, r, 0)[0], LD.aero(flat, r, 0)[0]; rows = []
    for c in case:
        m = re.match(r'steady/ed_([\d.]+)$', c)
        if not m: continue
        V = float(m[1]); s = d['site']['turbulence_Iref'] * (0.75 * V + 5.6); a, b = with_(V, s), without(V, s); v = case[c]
        rows.append(dict(V=V, T=v['T'][0] - Wx, M=v['Mtilt'][0] - Wm, Y=v['Myaw'][0], Fz=v['Fz'][0], T0=float(a['T_mean_N']), M0=float(a['Mtilt_mean_Nm']), M00=float(b['Mtilt_mean_Nm'])))
    rows.sort(key=lambda x: x['V']); x = lambda k: [q[k] / 1e6 for q in rows]
    print(f'taken out of OpenFAST: weight along the shaft {Wx/1e6:.3f} MN, weight moment about the apex {Wm/1e6:.2f} MNm; its vertical hub force is {min(x("Fz")):.2f} to {max(x("Fz")):.2f} MN, the weights alone give {-Wz/1e6:.2f}')
    print('\nSteady wind. OpenFAST has no wind shear in these runs, so compare its tilt with the strip model without shear.\nwind m/s | thrust MN: OpenFAST  strip  ratio | tilt moment MNm: OpenFAST  strip no shear  difference  (strip with shear) | yaw moment MNm: OpenFAST  strip')
    for q in rows: print(f'{q["V"]:8.2f} | {q["T"]/1e6:18.2f} {q["T0"]/1e6:6.2f} {q["T"]/q["T0"]:6.2f} | {q["M"]/1e6:25.2f} {q["M00"]/1e6:15.2f} {(q["M"]-q["M00"])/1e6:11.2f} {q["M0"]/1e6:19.2f} | {q["Y"]/1e6:24.2f} {0:6.2f}')
    return rows


def shift(o, rows, keep_shear):
    """strip model bins moved onto the steady values; between the steady winds straight lines, outside them the end value"""
    z = json.loads(json.dumps(o)); X = [q['V'] for q in rows]; at = lambda y, V: float(np.interp(V, X, y))
    for b in z['bins']:
        V = b['wind_m_s']; b['T_mean_N'] *= at([q['T'] / q['T0'] for q in rows], V); b['Myaw_mean_Nm'] = at([q['Y'] for q in rows], V)
        b['Mtilt_mean_Nm'] = b['Mtilt_mean_Nm'] + at([q['M'] - q['M00'] for q in rows], V) if keep_shear else at([q['M'] for q in rows], V)
    return z


def on_turbulence(o, runs):
    """strip model bins moved onto the turbulent runs: thrust mean and spread and moment spread by their ratio, tilt mean by its difference, straight lines between the winds that ran, end values outside. Yaw takes the mean from the runs"""
    z = json.loads(json.dumps(o)); X = [q['wind_m_s'] for q in runs]; own = {k: [float(np.interp(x, [b['wind_m_s'] for b in o['bins']], [b[k] for b in o['bins']])) for x in X] for k in ('T_mean_N', 'T_std_N', 'Mtilt_mean_Nm', 'Mtilt_std_Nm', 'Myaw_std_Nm')}
    for b in z['bins']:
        at = lambda y: float(np.interp(b['wind_m_s'], X, y))
        for k in ('T_mean_N', 'T_std_N', 'Mtilt_std_Nm', 'Myaw_std_Nm'): b[k] *= at([q[k] / w for q, w in zip(runs, own[k])])
        b['Mtilt_mean_Nm'] += at([q['Mtilt_mean_Nm'] - w for q, w in zip(runs, own['Mtilt_mean_Nm'])]); b['Myaw_mean_Nm'] = at([q['Myaw_mean_Nm'] for q in runs])
    return z, own


def main():
    d, r = LD.load_inputs(); j, case, dele = read(); ab = j['about']; seeds = ab.get('seeds_per_wind_speed') or ab.get('seeds_of_10_minutes_per_wind_bin') or {}; mins = ab.get('minutes_counted_per_seed') or {k: 10. for k in seeds}; empty = [k for k, n in seeds.items() if not n]; print('analysis/loads says:', j['about']['status'], '\n')
    if abs(d['scale'] - 1) > 1e-6: refuse(f'the OpenFAST runs are of the reference size, this machine is at scale {d["scale"]:.3f}')
    rows = steady_table(d, r, case); import bearings as B; o = LD.build(write=False); op = B.option_C(); sets = [('strip model, as rated', o)]
    if rows: sets += [('moved to the steady values, our shear kept', shift(o, rows, True)), ('steady values as they are, no shear at all', shift(o, rows, False))]
    bins = turbulent_bins(d, r, case, dele, 60 * min(mins.values())) if seeds and not empty else []
    if bins:
        z, own = on_turbulence(o, bins); sets.append(('moved to the turbulent runs', z)); print('\nTurbulent runs against the strip model at the same wind, mean and spread (MN, MNm)\nwind m/s |  thrust: OpenFAST        strip  |  tilt: OpenFAST          strip  |  yaw: OpenFAST          strip')
        for i, b in enumerate(bins): f = lambda *k: ' '.join(f'{x/1e6:6.2f}' for x in k); print(f"{b['wind_m_s']:8.1f} | {f(b['T_mean_N'], b['T_std_N'])}  {f(own['T_mean_N'][i], own['T_std_N'][i])} | {f(b['Mtilt_mean_Nm'], b['Mtilt_std_Nm'])}  {f(own['Mtilt_mean_Nm'][i], own['Mtilt_std_Nm'][i])} | {f(b['Myaw_mean_Nm'], b['Myaw_std_Nm'])}  {f(0, own['Myaw_std_Nm'][i])}")
    print('\nlife of the chosen pair (option C), years    | upwind hand, lamina | downwind hand, lamina | both hand, lamina')
    for nm, z in sets: h, l = B.hand_option(op, z)[0], B.lamina(op, z); print(f'{nm:44s} | {h[0]["L10_years"]:6.1f} {l[0]["L10r_years"]:6.1f}       | {h[1]["L10_years"]:6.1f} {l[1]["L10r_years"]:6.1f}         | {B.together(h, "L10_years"):6.1f} {B.together(l):6.1f}')
    # gusts: the wind part of the moment with the factor of its case, against the largest one the extreme check of bearings.py uses
    Wm = weights(d)[2]; worst = max((1.35 * abs(v['Mtilt'][k] - Wm), c) for c, v in case.items() for k in (1, 2) if c.startswith(('gust', 'ntm'))); print(f"\nlargest tilt moment of the wind, factor 1.35 in: OpenFAST {worst[0]/1e6:.1f} MNm in {worst[1]}, the extreme cases of loads.py {max(abs(e['Mtilt_Nm']) for e in o['extreme'])/1e6:.1f}")
    if empty or not seeds: refuse(f'no turbulent run yet at {", ".join(empty) or "any wind"}. Steady wind has no spread, and the spread is what wears a bearing')
    if not bins: refuse('case_extremes.csv has no ntm case')
    if min(seeds.values()) < SEEDS or min(mins.values()) < MINUTES: refuse(f'{min(seeds.values())} seed(s) of {min(mins.values()):g} minutes at a wind, {SEEDS} of {MINUTES} are asked for. Good for a comparison, not for a rating')
    if '--write' not in sys.argv: print('nothing written; add --write to replace loads.json, then run bearings.py'); return
    o = LD.build(write=False); o.update(source='OpenFAST, analysis/loads/design_loads.json of ' + j['about']['date'], bins=bins); o['note'] = 'Bins from OpenFAST by from_openfast.py. Masses and extreme cases still from loads.py. Delete this file to go back.'
    o['kinds'].update(T_mean_N='computed: OpenFAST', Mtilt_mean_Nm='computed: OpenFAST', Myaw_mean_Nm='computed: OpenFAST', **{k: f'computed: OpenFAST peaks; assumed: Gaussian record crossing its mean {RATE} times a second' for k in ('T_std_N', 'Mtilt_std_Nm', 'Myaw_std_Nm')})
    json.dump(o, open(os.path.join(HERE, 'loads.json'), 'w'), indent=1); print('loads.json replaced; run bearings.py')


if __name__ == '__main__': main()
