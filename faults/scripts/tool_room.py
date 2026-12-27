#!/usr/bin/env python3
"""Does the bolt tensioner stand on every stud? Pitch along the bolt circle against half the tool plus half the neighbour's nut over its corners.
Tool diameters: the maker's slim line for grade 10.9, as the project's own analysis/support/rules.json 6.3 lists them; M42 by the same 2.96 times the bolt size.
Counts and circles are read from the files, not typed. Usage: python tool_room.py"""
import json, math, re, subprocess, sys, os
from pathlib import Path
R = Path(os.environ.get('REPO', Path(__file__).resolve().parents[2]))
OD = {42: 125, 48: 142, 56: 165, 64: 189, 72: 214, 80: 237, 90: 267}; AF = {42: 65, 48: 75, 56: 85, 64: 95, 72: 105, 80: 115, 90: 130}
J = json.loads((R / 'analysis/nacelle/joints.json').read_text())['joints']; rows = []
for j in J:
    n, d = re.match(r'(\d+) x M(\d+)', j['bolts']).groups(); n, d = int(n), int(d); k = len(j['circles_mm'])
    rows += [(j['joint'] + (f' row {i + 1}' if k > 1 else ''), n // k, d, c) for i, c in enumerate(j['circles_mm'])]
p = json.loads(subprocess.run([sys.executable, str(R / 'cad/rotor/params.py')], capture_output=True, text=True, check=True).stdout)
rows += [('blade studs, inner ring', p['stud_n'], p['stud_d'], p['in_bcd']), ('pitch bearing to hub', p['hub_n'], p['hub_d'], p['out_bcd'])]
print(f"{'joint':28}{'studs':>6}{'size':>5}{'circle':>8}{'pitch':>8}{'needs':>8}{'spare':>8}   bare stud beside it")
for nm, n, d, c in rows:
    t = math.pi * c / n; need = OD[d] / 2 + AF[d] / math.sqrt(3); print(f"{nm:28}{n:6}  M{d}{c:8.0f}{t:8.1f}{need:8.1f}{t - need:8.1f}   {t - OD[d] / 2 - d / 2:.1f} spare; most that fit: {int(math.pi * c // (need + 4))}")
print(f"hub to shaft: turned nut seat ends {p['main_bcd'] / 2 + 115 / 2 + 14 - p['main_bcd'] / 2:.1f} mm outside the stud axis, tool needs {OD[64] / 2:.1f}")
