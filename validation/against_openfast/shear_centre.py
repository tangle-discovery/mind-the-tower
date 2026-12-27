"""Where the published blade sections twist about: read from the 6x6 stiffness matrices of the reference BeamDyn blade.
A shear force through the shear centre makes no twist. With S the inverse of the 6x6 matrix K (x to the suction side, y to the trailing edge, z to the tip) the centre is at x = -S62/S66, y = S61/S66
from the pitch axis, and the torsion stiffness about it is 1/S66.
Usage: python shear_centre.py <IEA-15-240-RWT_BeamDyn_blade.dat>   writes ../../model/shear_centre.js"""
import sys, os
import numpy as np
L = open(sys.argv[1]).read().split('\n'); i = next(k for k, l in enumerate(L) if 'DISTRIBUTED' in l.upper()) + 1; out = []
while i < len(L):
    if not L[i].strip(): i += 1; continue
    t = L[i].split()
    if len(t) != 1: break
    A = []; i += 1
    while len(A) < 12:
        if L[i].strip(): A.append([float(v) for v in L[i].split()])
        i += 1
    S = np.linalg.inv(np.array(A[:6])); out.append((float(t[0]), -S[5, 1] / S[5, 5], S[5, 0] / S[5, 5], 1 / S[5, 5]))
f = lambda k, n: '[' + ', '.join(f'%.{n}g' % r[k] for r in out) + ']'
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../model/shear_centre.js'), 'w').write(
    "// Written by validation/against_openfast/shear_centre.py from the published IEA-15-240-RWT_BeamDyn_blade.dat (6x6 section matrices).\n// Metres from the pitch axis in the twisted section: x to the suction side, y to the trailing edge (negative: ahead of the pitch axis). GJ about that point, N m2.\n"
    f"export const SHEAR_CENTRE = {{\n  span: {f(0, 4)},\n  x_m: {f(1, 4)},\n  y_m: {f(2, 4)},\n  GJ: {f(3, 5)},\n}};\n")
print(len(out), 'stations')
