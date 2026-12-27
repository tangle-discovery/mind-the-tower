#!/usr/bin/env python3
"""Is there a way into the room behind the rear main bearing? Rays through its walls, all round: # is steel, . is open.
python3 faults/scripts/closed_room.py     numpy only, some minutes. Frame: x along the shaft, downwind, 0 where the shaft line crosses the tower axis."""
import pathlib
import numpy as np
O = pathlib.Path(__file__).resolve().parents[2] / 'build/machine'; T = lambda x, y, z: np.array([[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1.]]); c, s = np.cos(np.radians(6)), np.sin(np.radians(6))
SH = np.linalg.inv(T(0, 0, 150000 - 5614) @ T(0, 0, 4349.5) @ np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]]))
def tri(sub, name):
    d = np.load(O / f'{sub}.npz'); k = [j for j, x in enumerate(d['names']) if x == name][0]; V = d['V'][d['voff'][k]:d['voff'][k + 1]]; F = d['F'][d['foff'][k]:d['foff'][k + 1]]; a = SH @ d['AT'][d['aoff'][k]]; return (V @ a[:3, :3].T + a[:3, 3])[F]
def near(P, o, d):
    """distance to the first wall"""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-9; f = np.where(ok, 1 / np.where(ok, a, 1), 0); s_ = o - P[:, 0]; u = f * (s_ * h).sum(1); w = np.cross(s_, e1); v = f * (w @ d); t = f * (e2 * w).sum(1); t = t[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)]; return t.min() if len(t) else np.inf
U = [np.array([0, np.sin(a), np.cos(a)]) for a in np.radians(np.arange(0, 360, 4))]; X = np.array([1., 0, 0])
tube, nose, cast = tri('stator', 'stator_tube'), tri('main_bearing', 'nose'), tri('bedplate', 'bedplate_casting'); cast = cast[(cast[:, :, 0].min(1) < -4000)]
print('outer wall, stator tube, looking out from radius 2100'); [print(f'{x:7.0f}', ''.join('#' if near(tube, X * x + u * 2100, u) < 400 else '.' for u in U)) for x in range(-7400, -5130, 120)]
print('inner wall, nose, looking out from radius 1200'); [print(f'{x:7.0f}', ''.join('#' if near(nose, X * x + u * 1200, u) < 900 else '.' for u in U)) for x in (-5450, -5350, -5250, -5150)]
print('end wall, nose flange and casting, looking downwind'); [print(f'r {r:5.0f}', ''.join('#' if min(near(nose, X * -5270 + u * r, X), near(cast, X * -5270 + u * r, X)) < 900 else '.' for u in U)) for r in (1600, 1700, 1800, 1900, 2000, 2100)]
