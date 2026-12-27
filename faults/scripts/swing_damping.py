"""Damping of the hunting swing read from the swings themselves: validation/openfast/hunting_cycles.csv -> damping ratio per run.
Between two neighbouring swings the size changes by exp(-2 pi z / sqrt(1 - z z)). Dying runs: all swings above 0.02 deg. Growing runs: only the first step, before the pitch meets its lower stop.
Usage: swing_damping.py"""
import csv, math, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../validation/openfast/hunting_cycles.csv'); R = {}
for r in csv.DictReader(open(f)): R.setdefault(r['run'], []).append((float(r['time_of_peak_s']), float(r['pitch_each_way_deg'])))
for k, p in R.items():
    q = [x for x in p if x[1] > .02]; 
    if len(q) < 2: print(f'{k:24} too few swings'); continue
    q = q[:2] if q[1][1] > q[0][1] else q; g = (q[-1][1] / q[0][1]) ** (1 / (len(q) - 1)); d = -math.log(g) / 2 / math.pi; z = d / math.sqrt(1 + d * d)
    print(f'{k:24} {len(q):2} swings, each {100 * (g - 1):+6.1f} %, damping {100 * z:+5.1f} %, {(q[-1][0] - q[0][0]) / (len(q) - 1):5.1f} s, last swing on file {p[-1][1]:.3f} deg each way')
