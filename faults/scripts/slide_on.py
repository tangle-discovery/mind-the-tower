#!/usr/bin/env python3
"""Can the big parts of the generator be put on in the order that cad/nacelle/build_steps.json gives? First version of the order: over the shaft flange from the hub side. Order since 04:44 UTC on 24 December 2026: shaft unit upside down on its hub flange, rotor drum over the nose flange, stator into the drum, bedplate on top. Measures the drawn solids, not the drawing code.
For each part: smallest and largest radius from the shaft line, and where along the shaft. Usage: python slide_on.py   (needs build123d; reads cad/nacelle/step/*.step)"""
import math, os, sys
from pathlib import Path
from build123d import import_step, Cylinder, Pos, Rot, Vertex
R = Path(os.environ.get('REPO', Path(__file__).resolve().parents[2])) / 'cad/nacelle/step'
def size(f):
    s = import_step(R / f'{f}.step'); b = s.bounding_box(); rmax = max(b.max.Y, -b.min.Y, b.max.Z, -b.min.Z)
    lo, hi = 0., rmax                                                      # largest free cylinder round the shaft line: halve until the cut is empty
    L = b.max.X - b.min.X + 100; c = (b.max.X + b.min.X) / 2
    for _ in range(14):
        m = (lo + hi) / 2; q = s & (Pos(c, 0, 0) * Rot(0, 90, 0) * Cylinder(m, L)); v = sum(x.volume for x in q.solids()) if q else 0
        lo, hi = (m, hi) if v < 1 else (lo, m)
    return b.min.X, b.max.X, lo, rmax
if __name__ == '__main__':
    out = {f: size(f) for f in ('main_shaft', 'nose', 'stator_frame', 'stator_core', 'rotor_plate', 'rotor_rim', 'magnet_key')}
    for f, (a, b, i, o) in out.items(): print(f'{f:13} from {a:8.0f} to {b:8.0f} mm along the shaft   free bore radius {i:6.0f}   outside radius {o:6.0f}', flush=True)
    ok = lambda say, inner, outer: print(f'{say}: {inner:.0f} inside {outer:.0f} mm,', f'passes with {outer - inner:.0f} mm all round' if outer > inner else f'does not pass, {inner - outer:.0f} mm short')
    ok('old order, stator over the shaft flange', out['main_shaft'][3], out['stator_frame'][2]); ok('old order, rotor over the shaft flange', out['main_shaft'][3], out['rotor_plate'][2])
    ok('new order, rotor drum over the nose flange', out['nose'][3], out['rotor_plate'][2]); ok('new order, drum lands on the shaft flange (bore must be smaller than the flange)', out['rotor_plate'][2], out['main_shaft'][3])
    ok('new order, stator into the empty drum', max(out['stator_core'][3], out['stator_frame'][3]), out['rotor_rim'][2]); ok('new order, stator lands on the nose flange', out['stator_frame'][2], out['nose'][3])
