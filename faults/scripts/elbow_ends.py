#!/usr/bin/env python3
"""The project's own shell model of the published bedplate (analysis/nacelle/bedplate/elbow.py), run again with the ends it leaves out. Nothing in that folder is changed: its text is read, four lines are added in memory.
  flange        the 3.9 t flange of the report's table 5-1, page 26: 291 mm deep, 273 mm long, centre 4.593 m from the tower axis (size worked back from its mass and its moments of inertia)
  flange_mouth  the same flange at the very mouth
  tower_full    that flange, the report's nose tube bolted on (table 5-2: 2.2 m outside, 100 mm wall, 2.2 m long), and the foot on 13 m of the reference tower, wall 24 mm, with the foot ring drawn in figure 5-3, about 200 x 350 mm
Usage: elbow_ends.py CASE        needs CalculiX (ccx); two to four minutes on a busy machine. The project's own case for comparison: published, 428.8 MPa"""
import sys; from pathlib import Path
f = Path(__file__).resolve().parents[2] / 'analysis/nacelle/bedplate/elbow.py'; s = f.read_text(); case = sys.argv[1] if len(sys.argv) > 1 else 'flange'
def put(a, b):
    global s
    if s.count(a) < 1: raise SystemExit('elbow.py has changed, this is not there any more: ' + a)
    s = s.replace(a, b, 1)
put("stiff = {'discs1'", "arc_at = float(np.interp(math.acos(1 - 4.593 / 5) * 2 / math.pi, qs, arc / LEN)); MY = ('flange', 'flange_mouth', 'tower_full')\nstiff = {'flange': [arc_at], 'tower_full': [arc_at], 'flange_mouth': [.999999], 'discs1'")
put("deep = 350. if A.case.startswith('rings')", "deep = 291. if A.case in MY else 350. if A.case.startswith('rings')"); put("(20., 0.) if A.case == 'round' else (50., RHO)", "(273., RHO) if A.case in MY else (20., 0.) if A.case == 'round' else (50., RHO)")
put("tf = 175. * (S if OURS else 1)", """foot = lambda z, th: pt(0., th) + np.array([0, 0, -z])
if A.case == 'tower_full':
    dn = frame(1.)[1]; m.quad('T', 24., foot, np.linspace(0, 13000, 27), TH); m.quad('R', 350., lambda d, th: pt(0., th, -d), np.linspace(0, 200, 3), TH); m.quad('N', 100., lambda u, th: pt(1., th) + u * dn, np.linspace(0, 2200, 8), TH)
tf = 175. * (S if OURS else 1)"""); put("fix = sorted({m.n(pt(0., th)) for", "fix = sorted({m.n(foot(13000., th) if A.case == 'tower_full' else pt(0., th)) for")
sys.argv = [str(f), '--case', case]; exec(compile(s, str(f), 'exec'), {'__file__': str(f), '__name__': '__main__'})
