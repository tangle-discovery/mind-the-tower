#!/usr/bin/env python
"""What closes ten millimetres: every movement of rotor against stator, in millimetres, at the front, middle and rear of the generator.
  python analysis/nacelle/airgap/stack.py
Reads the finest shell run here, the bearing stiffness, the loads and the winding temperatures. Writes stack.csv, results.json and the same table to tolerances/nacelle/.
Positive numbers close the gap. The rotor is outside: when it drops, the gap closes at the top and opens at the bottom."""
import sys, json, math, csv, glob
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
from layout import *; HERE = Path(__file__).resolve().parent
sh = [json.loads(Path(f).read_text()) for f in glob.glob(str(HERE / 'shells_nt*.json'))]; sh.sort(key=lambda x: x['nt']); F = sh[-1]; J = lambda p: json.loads((ROOT / p).read_text())
LD, TB, TH = J('analysis/nacelle/bearings/loads.json'), J('analysis/nacelle/bearings/tables.json')['generator_move']['C'], J('analysis/nacelle/generator/thermal.json')['design']['T']; gap = E_.air_gap; g = 9.81
parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}; pm = lambda *k: sum(x for i, x in parts.items() if i.startswith(k))
st = ('front', 'middle', 'rear'); U = dict(front=E_.u0, middle=E_.uc, rear=E_.u1); rows = []
def add(item, vals, how, kind, src, unit='mm'): rows.append(dict(item=item, front_mm=round(vals[0], 2), middle_mm=round(vals[1], 2), rear_mm=round(vals[2], 2), where=how, kind=kind, source=src)); return np.array(vals, float)
# 1. all round
pull = add('magnetic pull squeezes rotor in and stator out', [F['stator']['pull'][s]['mean'] - F['rotor']['pull'][s]['mean'] for s in st], 'all round', 'computed', f"shell model, {F['nt']} elements round, pull {F['p_mag_MPa'] * 1e3:.0f} kPa")
al = 11.5e-6; rim = (TH['stator_yoke'] + TH['air_after_yoke']) / 2; tooth = al * (E_.r_so - E_.r_sy) * (TH['tooth'] - 20); ro_w, ro_c = 55., 10.
grow = lambda T_ro: al * E_.r_sy * (rim - 20) + tooth - al * E_.r_mi * (T_ro - 20)
heat = add('heat, steady at full power', [grow(ro_w)] * 3, 'all round', 'computed', f'stator ring {rim:.0f} C from the thermal network, rotor rim {ro_w:.0f} C assumed; expansion 11.5e-6 per K')
cold = add('extra when a cold rotor meets a hot stator (start in cold wind)', [grow(ro_c) - grow(ro_w)] * 3, 'all round', 'computed', f'rotor rim still at {ro_c:.0f} C, assumed; a thermometer on the rim settles it')
# 2. vertical, always there: rotor weight and nose
sag = add('rotor and stator sag under their own weight', [-F['rotor']['grav'][s]['c1'] + F['stator']['grav'][s]['c1'] for s in st], 'top', 'computed', 'same shell model, first harmonic')
oval = add('and lose their round shape', [abs(F['rotor']['grav'][s]['c2']) + abs(F['stator']['grav'][s]['c2']) for s in st], 'top and bottom', 'computed', 'same, second harmonic')
En, nu = v('nose_E_GPa') * 1e9, .28; ro_, ri_ = L.r_seat_i * 1e-3, L.r_nose_i * 1e-3
WHAT = [float(x) for x in sys.argv[sys.argv.index('--nose') + 1].split(',')] if '--nose' in sys.argv else None       # what if: --nose outside,inside diameter in m, stiffness in GPa; prints only
if WHAT: ro_, ri_, En = WHAT[0] / 2, WHAT[1] / 2, WHAT[2] * 1e9
I, Ar = math.pi / 4 * (ro_ ** 4 - ri_ ** 4), math.pi * (ro_ ** 2 - ri_ ** 2); GA = En / 2 / (1 + nu) * .5 * Ar; ub = L.u_bed * 1e-3; u1, u2 = L.B.u1 * 1e-3, L.B.u2 * 1e-3
blades, hub = [m for m in LD['masses'] if 'blade' in m['name'] or 'hub' in m['name']][:2]; W = [(blades['kg'], blades['station_m']), (hub['kg'], hub['station_m']), (pm('rotor_', 'magnet', 'brake_disc'), E_.uc * 1e-3), (pm('main_shaft', 'front'), (L.u_hub + L.u_sh_end) / 2e3)]
PC = rb('mb1_apex_to_pitch_plane_axial_mm') * S * 1e-3
def nose(Mt, wf=1.):
    """drop [mm] of the turning parts at the three stations for a hub tilt moment Mt (nose up positive): nose as a short cantilever with shear, bearings as springs"""
    w = sum(m for m, _ in W) * g * wf; p1, p2 = u1 - PC, u2 + PC                                    # the 45 degree rows push as if from points well outside the rings
    R1 = (sum(m * g * wf * (p2 - x) for m, x in W) - Mt) / (p2 - p1); R2 = w - R1; Mo = sum(m * g * wf * (E_.uc * 1e-3 - x) for m, x in W) - Mt; xs = np.linspace(0, ub - u1, 400); dx = xs[1]; pos = ub - xs
    M = np.where(pos < u2, R1 * (pos - p1), R1 * (pos - p1) + R2 * (pos - p2)); V = np.where(pos < u2, R1, R1 + R2)
    th = np.cumsum(M) * dx / (En * I); y = np.cumsum(th + V / GA) * dx * 1e3; y1, y2 = y[-1], np.interp(ub - u2, xs, y); d = lambda u: y2 + (y1 - y2) * (u2 - u) / (u2 - u1)
    drop, lean = TB['shaft_drop_mm_per_10MNm'] * Mo / 1e7, TB['shaft_lean_mrad_per_10MNm'] * Mo / 1e7; return np.array([d(U[s] * 1e-3) for s in st]), np.array([drop - 0 * lean + lean * (E_.uc - U[s]) * 1e-3 for s in st]), R1, R2
rated = max(LD['bins'], key=lambda b: b['T_mean_N']); n0, b0, R1, R2 = nose(rated['Mtilt_mean_Nm']); hi, lo = max(LD['extreme'], key=lambda x: x['Mtilt_Nm']), min(LD['extreme'], key=lambda x: x['Mtilt_Nm'])
nb_ = add('nose bends under rotor and hub', n0, 'top', 'computed', f'cantilever with shear, bearing forces {R1 / 1e6:.1f} and {R2 / 1e6:.1f} MN at rated wind'); br = add('bearings give way', b0, 'top', 'computed', 'strip model of the two rows, tables.json')
# 3. comes and goes with the wind
q1 = [nose(x['Mtilt_Nm'] / 1.35 * 1.0) for x in (hi, lo)]; sw = [q[0] + q[1] - n0 - b0 for q in q1]; dn_ = add('strongest gust, rotor pushed nose down', sw[1], 'top', 'computed', 'extreme turbulence without load factors'); up_ = add('strongest gust, rotor pushed nose up', sw[0], 'top (minus: bottom)', 'computed', 'same')
BR = [json.loads(q) for q in open(ROOT / 'analysis/nacelle/bedplate/solid_runs.jsonl')]; BR.sort(key=lambda q: q['h_mm']); bw = max(q['gap_change_mm'] for k_, q in BR[0]['cases'].items() if k_.startswith('gust')); bd_ = add('bedplate flange goes out of flat, nose and stator part', [bw] * 3, 'top', 'computed', f"solid model of the casting, {BR[0]['h_mm']:.0f} mm elements, worst gust; the stator frame holds the flange")
# 4. how well it is made
tol = [('rotor bore out of round and out of size', .8), ('stator outside out of round and out of size', .6), ('magnet, glue and hood thickness', .3), ('stator set off centre when built', .3), ('bearing seats out of centre', .1)]
for n_, x in tol: add(n_ + ', plus or minus', [x] * 3, 'anywhere', 'assumed', 'limit written on the drawing; the shop measures it')
rss = math.sqrt(sum(x * x for _, x in tol)); lin = sum(x for _, x in tol)
# 5. the pull grows where the gap is small
k = rg('unbalanced_pull_stiffness_MN_per_mm', None) or .29; K = 1 / (abs(F['rotor']['grav']['middle']['c1']) / (F.get('rotor_mass_t', 150) * g / 1e3) + 1e-9); amp = 1 / (1 - k / K)
always = pull + heat + oval; static = sag + nb_ + br; res = {}
for name, st_, gust, tl, co in (('as built, no correction, linear worst case', static, np.maximum(dn_, -up_) + bd_, lin, cold), ('stator set low on purpose by the steady drop, tolerances by root sum of squares', static * 0, np.maximum(dn_, -up_) + bd_ , rss, cold), ('steady running at rated wind, stator set low', static * 0, 0 * dn_, rss, cold * 0)):
    close = always + co + (st_ + gust + tl) * amp; res[name] = dict(closes_mm=[round(float(x), 2) for x in close], left_mm=[round(float(gap - x), 2) for x in close], smallest_left_mm=round(float(gap - close.max()), 2), smallest_left_pct=round(float((gap - close.max()) / gap * 100)))
ref = [dict(nt=s_['nt'], rotor_sag_rear_mm=round(-s_['rotor']['grav']['rear']['c1'], 3), rotor_pull_mean_middle_mm=round(s_['rotor']['pull']['middle']['mean'], 3), stator_pull_mean_middle_mm=round(s_['stator']['pull']['middle']['mean'], 3), stress_MPa=round(s_['vm']['rotor_grav'], 1)) for s_ in sh]
o = dict(source='analysis/nacelle/airgap/stack.py', gap_mm=gap, pull_stiffness_MN_per_mm=k, rotor_stiffness_MN_per_mm=round(K, 2), pull_amplifies_offsets_by=round(amp, 3), set_stator_low_by_mm=[round(float(x), 2) for x in static], cases=res, mesh_refinement=ref, not_covered='vibration, short circuit pull, wear')
if WHAT: print('nose', WHAT, 'stress in the gust', round(abs(nose(min(LD['extreme'], key=lambda x: x['Mtilt_Nm'])['Mtilt_Nm'], 1.1)[2]) * 0 + J('analysis/nacelle/joints.json')['joints'][2]['moment_MNm'] / (math.pi / 4 * (ro_ ** 4 - ri_ ** 4) / ro_)), 'MPa; bends', [round(float(x), 2) for x in n0], 'gust adds', [round(float(x), 2) for x in np.maximum(sw[1], -sw[0])], 'mm; gap left', {k_: q['smallest_left_mm'] for k_, q in res.items()}); raise SystemExit
if S == 1:
    (HERE / 'results.json').write_text(json.dumps(o, indent=1)); T_ = ROOT / 'tolerances/nacelle'; T_.mkdir(exist_ok=True, parents=True)
    for f in (HERE / 'stack.csv', T_ / 'air_gap_stack.csv'):
        with open(f, 'w', newline='') as fo: w = csv.DictWriter(fo, rows[0].keys()); w.writeheader(); w.writerows(rows)
for r in rows: print(f"{r['item'][:66]:66s} {r['front_mm']:6.2f} {r['middle_mm']:6.2f} {r['rear_mm']:6.2f}  {r['where']}")
print(json.dumps({k_: o[k_] for k_ in o if k_ != 'source'}, indent=1))
