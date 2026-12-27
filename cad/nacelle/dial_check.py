"""What gives first when the dials move.  python cad/nacelle/dial_check.py NAME PARTS_CSV
Run by test_dials.sh inside a copy of the project. Takes the results of the full size machine and carries them to this size by the usual growth: length s, wind moment s^3, weight s^3, weight moment s^4, area s^2. Prints one line, and one line per limit that is broken."""
import csv, json, sys
from layout import *
name, pf = sys.argv[1:3]; A = ROOT / 'analysis/nacelle'; J = json.loads((A / 'joints.json').read_text()); lim = []; P_ = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(pf))}
s2 = lambda w: w + (1 - w) * S                                                # stress when a share w comes from wind and the rest from weight
own, wind = 1.1 * 91.5, 1.35 * (130.6 - 67.9)
for j in J['joints']:
    w = wind / (own + wind) if 'yaw' in j['joint'] else .35; u = j['use_tension'] * s2(w)
    if u > 1: lim.append(f"{j['joint']}: studs at {u:.2f} of their strength")
yb = J['yaw']['static_safety'] / s2(wind / (own + wind)) 
if yb < 1.05: lim.append(f'yaw bearing: static safety of the balls {yb:.2f}, under 1.05')
L10 = rb('option_C_L10_hand_years'); life = L10 * (S ** 1.852 / (.15 * S ** 2 + .85 * S ** 3)) ** (10 / 3) * S      # rating s^1.85 (ISO 281, 7/9 of the length and 29/27 of the diameter); 85 % of the load is weight; turns per year fall as 1/s
if life < 25: lim.append(f'main bearing pair: {life:.1f} years by hand, under 25: give it a wider circle or longer rollers')
runs = [json.loads(l) for l in open(A / 'bedplate/solid_runs.jsonl')]; runs = [r for r in runs if r['wall_mm'] == v('bed_wall') and 'worst_gust' in r]
if runs:
    r = min(runs, key=lambda r: r['h_mm']); d0, g0 = r['cases']['dead']['vm_max_MPa'], r['cases'][r['worst_gust']]['vm_max_MPa']; sg = 1.1 * d0 * S + (g0 - 1.1 * d0)
    if sg > 200: lim.append(f'bedplate: {sg:.0f} MPa in the turning gust, allowed 200: thicken bed_wall in design.json')
st = json.loads((A / 'airgap/results.json').read_text()); c = [x for k, x in st['cases'].items() if 'root sum' in k][0]; left = st['gap_mm'] * S - (st['gap_mm'] - c['smallest_left_mm']) * S ** 2; pct = left / (st['gap_mm'] * S)
if pct < .10: lim.append(f'air gap: {left:.1f} mm left of {st["gap_mm"] * S:.1f}, under a tenth')
t = sum(P_.values()) / 1e3; g = D['geometry']
print(f"{name}: rotor {g['rotor_diameter_m']:.0f} m, {D['rating']['power_W'] / 1e6:.1f} MW: nacelle {t:.0f} t, bedplate {P_['bedplate'] / 1e3:.0f} t, bearing pair {life:.0f} years by hand, gap left {left:.1f} of {st['gap_mm'] * S:.1f} mm, bolts M{mbolt(q(v('hub_bolt_d')))} hub, M{Y.bolt_low} tower")
for x in lim: print(f'  LIMIT {name}: {x}')
