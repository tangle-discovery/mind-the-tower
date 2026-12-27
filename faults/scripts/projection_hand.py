#!/usr/bin/env python3
"""How much does the angle of attack change when the sweep of a bent, pitched blade is left out of the air speed? By hand, after reading AeroDyn 3.5.3 itself:
https://github.com/OpenFAST/openfast/blob/v3.5.3/modules/aerodyn/src/AeroDyn.f90 , subroutine Calculate_MeshOrientation_NoSweepPitchTwist, lines 3003 to 3057, and lines 2785 to 2789.
There the turn from the unpitched blade to the section is read as three turns, x (sweep), y (bend), z (pitch and twist). The frame for the air speed keeps only y; the section's angle is the z turn.
Here the same section is asked for its angle of attack twice: with the air speed square to the section, and by that recipe. No program run, only turns of axes.
The section: cone (upwind), then pitch + twist about the pitch axis, then a bend about its own chord (positive towards the tower). Usage: projection_hand.py"""
import numpy as np
from math import sin, cos, radians as rad, degrees, atan2, asin
Rx = lambda a: np.array([[1, 0, 0], [0, cos(a), sin(a)], [0, -sin(a), cos(a)]]); Ry = lambda a: np.array([[cos(a), 0, -sin(a)], [0, 1, 0], [sin(a), 0, cos(a)]]); Rz = lambda a: np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
def both(U, Vt, cone, pitch, bend):
    # frame: x downwind along the shaft, z out along the blade, y so that the section moves towards +y or -y; the air comes at the section with U in x and Vt in y
    V = np.array([U, Vt, 0.]); root = Ry(rad(cone)); S = Ry(rad(bend)) @ Rz(rad(-pitch)) ; v = S @ (root @ V); true = degrees(atan2(v[0], v[1]))
    t2 = asin(-S[0, 2]) ; t1 = atan2(S[1, 2], S[2, 2]); t3 = atan2(S[0, 1], S[0, 0])                  # S = Rz(t3) Ry(t2) Rx(t1) has other signs; found by fit below, checked by rebuilding S
    from itertools import product
    best = min(((np.abs(Rz(c) @ Ry(b) @ Rx(a) - S).max(), a, b, c) for a, b, c in [solve(S)]), key=lambda z: z[0]); err, a, b, c = best; w = Ry(b) @ (root @ V); return true, degrees(atan2(w[0], w[1])) + degrees(c), degrees(a), degrees(b), degrees(-c), err
def solve(S):                                                                # S = Rz(c) Ry(b) Rx(a): last row is (sin b, -sin a cos b, cos a cos b); first column (cos c cos b, -sin c cos b, sin b)
    return atan2(-S[2, 1], S[2, 2]), asin(S[2, 0]), atan2(-S[1, 0], S[0, 0])
if __name__ == '__main__':
    print('wind m/s  pitch+twist  bend against own face  sweep  attack, air speed square to the section  attack, sweep left out  difference')
    for U, Vt, p in ((24.3, 86., 22.7 + .4 + 3.8), (17., 86., 15.55 + .4 + 4.4), (9.5 * .7, 81., 3.4)):
        for bend in (-8, -6, -4, -2, 2, 4, 6):
            t, a, sw, _, th, err = both(U, Vt, -4., p, bend); assert err < 1e-9; print(f'{U:6.1f} {p:10.1f} {bend:12.0f} {sw:20.2f} {t:22.2f} {a:28.2f} {a - t:22.2f}')
