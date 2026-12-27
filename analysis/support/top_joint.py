#!/usr/bin/env python
"""Tower top joint: which bolts carry the nacelle, with the nacelle as published and as drawn. One row per bolt size, each on the circle its own tensioner allows, and the joint that is on the nacelle's file.
Same sums as flange.py. Writes results.json[top_joint]."""
from common import *
import flange as FL, layout as Y
from demand import Demand
L = layout(); s = L['s']; I = json.loads((ROOT / 'cad/nacelle/interface.json').read_text())['tower_top_joint']; st = [dict(q) for q in L['stations']]; u1 = L['G']['flange_flatness_mm_per_m']; out = {}
rest = [dict(d=min(Y.BOLTS, key=lambda d: abs(d - 72 * s)), edge=1.25, tf_factor=2.0)] * 5
def look(tag, J, mass):
    f = Y.layout(design='reference', st=[dict(q) for q in st], joints=rest + [J])['flanges'][5]; j = FL.Joint(L, f, Demand(L, mass)); lo = f['lo']; b = lo['bolt']; w, arc = j.worst(u1)
    return dict(bolts=f"{f['n']} M{f['d']}", bolt_circle_mm=round(2e3 * lo['r_bc']), bore_mm=round(2e3 * lo['r_in']), ring_mm=round(1e3 * lo['tf']), strength_used=round(j.util, 3), lives_flat=round(j.now(), 2), lives_at_flatness=round(w, 2), tool_to_shell_spare_mm=round(1e3 * lo['a'] - b['tool_od'] / 2), stud_pitch_mm=round(1e3 * lo['pitch'], 1), ring_t=round(lo['mass'] / 1e3, 2))
for which in ('reference', 'drawn'):
    try: W = top_mass(L['D'], which)
    except SystemExit: continue
    r = out[f'{which}_top'] = dict(tower_top_t=round(W['mass_kg'] / 1e3, 1), overhang_MNm=round(W['overhang_Nm'] / 1e6, 1)); k = s if s != 1 else 1; d0 = int(I['thread'][1:])
    r['nacelle_file'] = look('nacelle', dict(d=Y.pick_bolt(d0, s) if s != 1 else d0, edge=None, tf_factor=2.0, fixed=dict(bolt_circle=I['bolt_circle'] / 1e3 * k, n=I['bolts'], inside_diameter=I.get('flange_inside_diameter_max', 6080) / 1e3 * k, thickness=max(I.get('flange_thickness', 140), 140) / 1e3 * k)), W)
    for d in sorted(Y.BOLTS):
        if .95 * 48 * s <= d <= 1.7 * 48 * s: r[f'M{d}'] = look(d, dict(d=d, edge=1.25, tf_factor=2.0), W)
for a, r in out.items(): print(a, r['tower_top_t'], 't pulling', r['overhang_MNm'], 'MN m'); [print('  ', k, v) for k, v in r.items() if isinstance(v, dict)]
save('top_joint', out)
