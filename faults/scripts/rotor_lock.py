#!/usr/bin/env python3
"""Can the rotor lock as drawn hold what the build order asks of it, and can the barring gear turn it? Reads the solids that machine/assemble.py saved, needs numpy only.
usage: python3 faults/scripts/rotor_lock.py"""
import json, math, pathlib, numpy as np
R = pathlib.Path(__file__).resolve().parents[2]; M = R / 'build/machine'; T = json.loads((R / 'analysis/support/results.json').read_text())['turning_gear']['one_blade_level_MNm'] * 1e6
S = json.loads((R / 'machine.json').read_text())['dial']['rotor_diameter_m'] / 241.94
def frame():  # shaft frame of machine/layout.py: x along the shaft, 0 over the tower axis
    a = math.radians(6); t = np.eye(4); t[:3, 3] = [0, 0, 150000 - 5614 * S + 4349.5 * S]; r = np.eye(4); r[:3, :3] = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]; return np.linalg.inv(t @ r)
F = frame()
def part(sub, name):
    d = np.load(M / f'{sub}.npz'); out = []
    for k, n in enumerate(d['names']):
        if n == name:
            v = d['V'][d['voff'][k]:d['voff'][k + 1]]; out += [v @ (F @ a)[:3, :3].T + (F @ a)[:3, 3] for a in d['AT'][d['aoff'][k]:d['aoff'][k + 1]]]
    return out
rad = lambda p: np.hypot(p[:, 1], p[:, 2]); mid = lambda p: p.mean(0)
pins, disc, scr, dscr, house = part('main_bearing', 'rotor_lock_pin'), part('main_bearing', 'locking_disc')[0], part('main_bearing', 'rotor_lock_screw'), part('main_bearing', 'locking_disc_screw'), part('main_bearing', 'rotor_lock_housing')
r = np.mean([np.hypot(*(p[:, 1:].min(0) + p[:, 1:].max(0)) / 2) for p in pins]); d = np.ptp(pins[0][:, 2]); P = T / len(pins) / (r / 1e3)
print(f'{T / 1e6:.1f} MNm with one blade level (the project\'s own sum), {len(pins)} pins of {d:.0f} mm at radius {r:.0f}: {P / 1e6:.2f} MN a pin, {P / (math.pi / 4 * d * d):.0f} MPa of shear in the pin')
n = len(scr) // len(pins); As, fu = 353., 1000.
print(f'each housing: {n} screws M24 10.9, {P / n / 1e3:.0f} kN of shear a screw; one breaks at {.5 * fu * As / 1e3:.0f} kN (EN 1993-1-8, thread in the joint): {P / n / (.5 * fu * As):.1f} times too much, with no load factor')
arm = abs((disc[:, 0].min() + disc[:, 0].max()) / 2 - house[0][:, 0].max()); c = (house[0].min(0) + house[0].max(0)) / 2; rb = np.mean([np.hypot(*(mid(s) - c)[1:]) for s in scr if np.hypot(*(mid(s) - c)[1:]) < 400])
print(f'and the push acts {arm:.0f} mm off the foot, on a screw circle of radius {rb:.0f}: tilting pulls the outer screws with about {2 * P * arm / n / rb / 1e6:.2f} MN each; one breaks at {.9 * fu * As / 1e6:.2f} MN')
print(f'held by friction before anything slips (0.2, preload 0.7 fu As): {len(pins) * n * .2 * .7 * fu * As * r / 1e9:.1f} MNm; at shear break {len(pins) * n * .5 * fu * As * r / 1e9:.1f} MNm')
r2 = np.mean([np.hypot(*(p[:, 1:].min(0) + p[:, 1:].max(0)) / 2) for p in dscr]); print(f'the disc on the shaft: {len(dscr)} screws M30 at {r2:.0f}: {T / len(dscr) / r2 / 1e0:.0f} N each'.replace(f'{T / len(dscr) / r2:.0f} N', f'{T / len(dscr) / r2:.0f} kN') if False else f'the disc on the shaft: {len(dscr)} screws M30 at {r2:.0f} mm: {T / len(dscr) / r2 * 1e3 / 1e3:.0f} kN each, one breaks at {.5 * fu * 561 / 1e3:.0f}')
b = part('gen_rotor', 'lock_bush'); rb_ = np.mean([np.hypot(*(p[:, 1:].min(0) + p[:, 1:].max(0)) / 2) for p in b]); near = [n_ for s in ('main_bearing', 'stator', 'gen_rotor', 'bedplate') for n_, p in [(x, q) for x in set(np.load(M / f'{s}.npz')['names']) if 'pin' in x and 'pinion' not in x for q in part(s, x)] if abs(np.hypot(*mid(p)[1:]) - rb_) < 120]
print(f'the brake disc has {len(b)} more lock holes at radius {rb_:.0f}; parts with pin in their name within 120 mm of that circle: {sorted(set(near)) or "none"}')
cyl, rod = part('stator', 'barring_cylinder'), part('stator', 'barring_rod'); rc = np.mean([np.hypot(*(p[:, 1:].min(0) + p[:, 1:].max(0)) / 2) for p in rod]); bore, dr = 70 * S, 40 * S  # tube 84 outside in the source, 7 mm of wall assumed; rod 40
F1 = 30 * math.pi / 4 * bore ** 2; F2 = 30 * math.pi / 4 * (bore ** 2 - dr ** 2); Tb = len(cyl) / 2 * (F1 + F2) * rc / 1e3 / 1e6
print(f'barring gear: {len(cyl)} cylinders at radius {rc:.0f}, half push and half pull, bore {bore:.0f} at 300 bar: {Tb:.1f} MNm, {T / 1e6 / Tb:.0f} times too weak to lift one blade over the level')
