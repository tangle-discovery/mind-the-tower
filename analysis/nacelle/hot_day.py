#!/usr/bin/env python
"""What a hot day costs in power: outside air -> roof cooler -> water -> generator air -> winding and magnets, at rated speed, torque turned down until the limit holds.
  python analysis/nacelle/hot_day.py    Hand sums on top of generator/thermal.py. Writes analysis/nacelle/hot_day.json.
Assumed: cooler and water flow as in cooling.py, 11 m/s of wind on the roof, 8 K between water and generator air at full heat (falls with the heat), converter 2.0 % and transformer 0.8 % of power, eddy losses in copper fall with the square of the current, iron and magnet losses as in generator/losses.py."""
import sys, json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE / 'generator'))
import thermal as th
from losses import from_period, load, cu_dc
from design import ours
C = json.loads((HERE / 'cooling.json').read_text()); g = ours(); per = {f: from_period(g, load('period_' + f)) for f in ('0.5', '1')}; per['0'] = from_period(g, load('noload')); x = [0, .5, 1.]; quad = {k: np.polyfit(x, [per[f][k] for f in ('0', '0.5', '1')], 2) for k in ('cu_ac', 'teeth', 'yoke', 'magnet', 'ryoke')}; I0 = load('rated')['I_rms']
Q0 = C['heat_kW']['total']; approach = C['roof']['water_out_C'] - 40.; dTw = C['water']['rise_K']; hot_over = C['roof']['water_in_C'] - 40.        # at full heat, 40 C outside
def state(outside, i):
    """temperatures with torque i (1 = rated) at rated speed"""
    L = {k: float(max(np.polyval(q, i), 0)) for k, q in quad.items()}; L['cu_dc'] = cu_dc(g, I0 * i); L['layer_peak'] = per['1']['layer_peak']; Tin = outside + approach + 8.
    for _ in range(12):
        th.T_IN = Tin; r = th.solve(g, L, Qv=th.Q_DESIGN); gen = (r['heat_W'] + r['P_fan']) / 1e3; Q = gen + C['heat_kW']['converter'] * i + C['heat_kW']['transformer'] * i + C['heat_kW']['bearing_oil']; new = outside + approach * Q / Q0 + 8. * gen / C['heat_kW']['generator']
        if abs(new - Tin) < .01: break
        Tin = new
    return dict(torque=i, power_MW=15. * i, generator_air_C=Tin, copper_C=r['T']['copper'], hot_spot_C=r['T']['hot_spot'], magnet_C=r['T']['magnet'], heat_kW=Q)
def most(outside, key, limit):
    if state(outside, 1.)[key] <= limit: return state(outside, 1.)
    lo, hi = .3, 1.
    for _ in range(10): m = (lo + hi) / 2; lo, hi = (m, hi) if state(outside, m)[key] <= limit else (lo, m)
    return state(outside, lo)
base = state(C['hottest_outside_for_40C_generator_air'], 1.); keep = round(base['hot_spot_C'], 1); LIM = {'winding as cool as designed': ('hot_spot_C', keep), 'class F, 155 C at the hot spot': ('hot_spot_C', 155.), 'magnets under 100 C': ('magnet_C', 100.)}
rows = [dict(outside_C=t, full_power={k: round(v, 1) for k, v in state(t, 1.).items()}, most_MW={n: round(most(t, *q)['power_MW'], 2) for n, q in LIM.items()}) for t in (20, 25, 30, 35, 40, 45)]
out = dict(source='analysis/nacelle/hot_day.py', kind='computed by hand on the lumped heat network; nothing measured', limits={n: f'{k} {v}' for n, (k, v) in LIM.items()}, why_100_C='above the knee of N40SH a short circuit leaves 0.21 T at 100 C and 0.01 T at 120 C (generator/results.json)', rows=rows)
(HERE / 'hot_day.json').write_text(json.dumps(out, indent=1))
print(f"{'outside':>8} {'gen. air':>9} {'hot spot':>9} {'magnet':>7}  most MW: " + ' | '.join(LIM))
for r in rows: f = r['full_power']; print(f"{r['outside_C']:8} {f['generator_air_C']:9} {f['hot_spot_C']:9} {f['magnet_C']:7}  " + ' | '.join(str(v) for v in r['most_MW'].values()))
