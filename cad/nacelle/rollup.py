#!/usr/bin/env python
"""Weight and centre of gravity of the nacelle, part by part, against the published table.  python cad/nacelle/rollup.py
Weights from parts.csv, places from the meshes in nacelle.glb. Writes analysis/nacelle/masses.json and masses.md."""
import csv, json, math, struct, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; g = 9.81
REF = json.loads((ROOT / 'reference/iea15.json').read_text())['nacelle_masses']; P = {p['id']: p for p in csv.DictReader(open(HERE / 'parts.csv'))}
b = (HERE / 'nacelle.glb').read_bytes(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3}[a['type']]; dt = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']]
    return np.frombuffer(B, dt, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k).astype(float)
def centre(m):
    """middle of the volume of a closed mesh; of its area if it encloses next to nothing"""
    V = C = 0.; A = 0.; Ca = 0.
    for p in J['meshes'][m]['primitives']:
        X = acc(p['attributes']['POSITION']); T = acc(p['indices']).astype(int).reshape(-1, 3); a, b_, c = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]; d = np.einsum('ij,ij->i', a, np.cross(b_, c)) / 6; ar = np.linalg.norm(np.cross(b_ - a, c - a), axis=1) / 2; mid = (a + b_ + c)
        V += d.sum(); C = C + (d[:, None] * mid / 4).sum(0); A += ar.sum(); Ca = Ca + (ar[:, None] * mid / 3).sum(0)
    return C / V if V > 1e-6 * A ** 1.5 else Ca / A
def trs(nd):
    M = np.eye(4)
    if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
    if 'rotation' in nd: x, y, z, w = nd['rotation']; M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M[:3, :3] = M[:3, :3] * np.array(nd.get('scale', [1, 1, 1])); M[:3, 3] = nd.get('translation', [0, 0, 0]); return M
par = {c: i for i, nd in enumerate(J['nodes']) for c in nd.get('children', [])}; cen = {}
def world(i): M = trs(J['nodes'][i]); return world(par[i]) @ M if i in par else M
pts = defaultdict(list)
for i, nd in enumerate(J['nodes']):
    k = nd['name'].split('__')[0]
    if 'mesh' in nd and k in P and not nd['name'].endswith('_window'): c = cen.setdefault(nd['mesh'], centre(nd['mesh'])); pts[k].append((world(i) @ np.r_[c, 1])[:3])
at = {k: np.mean(v, 0) for k, v in pts.items()}
alias = dict(yaw_balls='yaw_inner_ring')
GROUP = [('mb1', ('mb1_',), 'Front main bearing'), ('mb2', ('mb2_',), 'Rear main bearing'), ('lss', ('main_shaft', 'front_retainer', 'front_cover', 'inspection_plug', 'rear_retainer', 'front_seal', 'rear_seal', 'oil_', 'bearing_sensors'), 'Main shaft with seals, covers and oil'),
    ('nose', ('nose', 'cone_spacer', 'clamp_'), 'Nose with spacer and clamp ring'), ('brake', ('brake_disc', 'rotor_caliper', 'caliper_bracket'), 'Rotor brake'), ('generator_rotor', ('rotor_plate', 'rotor_bolts', 'rotor_rim', 'magnet_'), 'Generator rotor'),
    ('generator_stator', ('stator_', 'coil_', 'surge_', 'slot_', 'phase_', 'ring_cleat', 'slipring'), 'Generator stator'), ('bedplate', ('bedplate',), 'Bedplate'), ('yaw', ('yaw_',), 'Yaw system'), ('platform', ('rear_frame', 'floor', 'control_', 'hydraulic', 'crane_', 'service_crane', 'stairs'), 'Frame, floor, crane, stairs, cabinets'),
    ('transformer', ('transformer',), 'Transformer'), ('converter', ('converter',), 'Converter'), ('hvac', ('roof_cooler', 'coolant_loop'), 'Cooling'), ('cover', ('cover', 'helihoist', 'lightning', 'drop_cables'), 'Cover with hoist deck and rods')]
WHY = dict(mb1='tapered rows of 3.4 m instead of one spherical pair; the published pair lives under a year with this rotor', mb2='same ring as the front one', lss='the published shaft is a bare tube. Ours carries a 200 mm flange for the hub studs, 120 mm of wall behind the ring seats and the seals', nose='wall 200 mm, because the preload of the bearing and the gust that turns both go through it',
    brake='eight sectors and six calipers hold the locked rotor; the published figure is a rule of thumb for a high speed brake', generator_rotor='', generator_stator='slot 141 mm deep instead of 400: the published slot is mostly empty', bedplate='the published 50 mm elbow goes oval: 250 to 500 MPa at rest in shells, by how stiff its ends are, against 200 allowed. Ours is 175 to 200 mm of cast iron at 193 MPa in the worst gust',
    yaw='made for 185 MNm of tilt and 49 MNm of holding; the published weight is a curve over rotor diameter', platform='published item also holds small equipment that is not drawn here', transformer='kept at the published weight', converter='kept at the published weight', hvac='sized from 1162 kW of heat; weight assumed', cover='9 mm laminate with ribs')
def grp(i):
    for k, pre, _ in GROUP:
        if any(i == p or (i.startswith(p) and p.endswith('_')) or i.startswith(p + '_') for p in pre): return k
    if i.startswith('nose'): return 'nose'
own = defaultdict(lambda: [0., np.zeros(3), 0.]); lost = []
for i, p in P.items():
    m = float(p['mass_kg']) * float(p['qty']); k = grp(i); x = at.get(i, at.get(alias.get(i)))
    if m == 0: continue
    if k is None or x is None: lost.append(i); continue
    own[k][0] += m; own[k][1] = own[k][1] + m * x; own[k][2] += m * (p['kind'] == 'assumed')
if lost: raise SystemExit('rollup: no group or no place for ' + ', '.join(lost))
rows = []
for k, _, nm in GROUP: m, c, a = own[k]; r = REF[k]; rows.append(dict(item=nm, key=k, ours_t=round(m / 1e3, 1), reference_t=round(r[0] / 1e3, 1), ratio=round(m / r[0], 2), ours_x_m=round(c[0] / m, 2), reference_x_m=round(r[1], 2), assumed_share=round(a / m, 2), why=WHY[k]))
M = sum(o[0] for o in own.values()); X = sum(o[1] for o in own.values()) / M; rn = REF['nacelle']; rr = ROOT / 'cad/rotor/masses.json'
LD = json.loads((ROOT / 'analysis/nacelle/bearings/loads.json').read_text())['masses']; ro = [(m['kg'], m['station_m'] * math.cos(math.radians(6))) for m in LD if 'blade' in m['name'] or 'hub' in m['name']]; Mr = sum(m for m, _ in ro); lean = lambda items: g * sum(m * x for m, x in items) / 1e6
tot = dict(nacelle_t=round(M / 1e3, 1), reference_t=round(rn[0] / 1e3, 1), centre_m=[round(float(x), 2) for x in X], reference_centre_m=[round(x, 2) for x in rn[1:4]], rotor_t=round(Mr / 1e3, 1), reference_rotor_t=round((REF['Blades'][0] + REF['Hub_System'][0]) / 1e3, 1), tower_top_t=round((M + Mr) / 1e3, 1), reference_tower_top_t=round(REF['RNA'][0] / 1e3, 1), lean_MNm=round(lean([(M, X[0])] + ro), 1), reference_lean_MNm=round(REF['RNA'][0] * REF['RNA'][1] * g / 1e6, 1))
light = [r for r in rows if r['ratio'] > 1.15]; heavy = [r for r in rows if r['ratio'] < .85]
json.dump(dict(source='cad/nacelle/rollup.py', kind='computed from the part list and the meshes', rows=rows, total=tot, parts={k: dict(mass_kg=round(float(P[k]['mass_kg']) * float(P[k]['qty']), 1), centre_m=[round(float(x), 3) for x in at[k]]) for k in P if k in at}), open(ROOT / 'analysis/nacelle/masses.json', 'w'), indent=1)
o = ['# What the nacelle weighs, and where the reference is too light', '', 'Written by `cad/nacelle/rollup.py` from `cad/nacelle/parts.csv` and the drawn shapes. Reference: `reference/iea15.json`, table nacelle_masses. x is measured from the tower axis, minus is towards the rotor.', '',
    'We wrote down before drawing: "Turning masses into real parts finds at least one place where the reference is too light." It does: ' + ', '.join(f"{r['item'].lower()} ({r['ours_t']:.0f} t against {r['reference_t']:.0f})" for r in light) + '. It also finds places where the reference is too heavy: ' + ', '.join(f"{r['item'].lower()} ({r['ours_t']:.0f} against {r['reference_t']:.0f})" for r in heavy) + '.', '',
    '| Item | Ours t | Reference t | Ratio | x ours m | x reference m | Why |', '|---|---:|---:|---:|---:|---:|---|'] + [f"| {r['item']} | {r['ours_t']} | {r['reference_t']} | {r['ratio']} | {r['ours_x_m']} | {r['reference_x_m']} | {r['why']} |" for r in rows]
o += [f"| **Nacelle** | **{tot['nacelle_t']}** | **{tot['reference_t']}** | {M / rn[0]:.2f} | {tot['centre_m'][0]} | {tot['reference_centre_m'][0]} | |", '', f"With the rotor that is drawn ({tot['rotor_t']} t, reference {tot['reference_rotor_t']}) the tower top carries {tot['tower_top_t']} t, reference {tot['reference_tower_top_t']}. It leans on the tower top with {abs(tot['lean_MNm'])} MNm at rest, reference {abs(tot['reference_lean_MNm'])}.", '',
    'Read this with care:', '- Weights of the transformer and converter are copied from the reference, so those two rows test nothing.', f"- {sum(own[k][2] for k in own) / 1e3:.0f} t of ours are assumed weights (bought parts and equipment); the rest is drawn volume times density.", '- Not drawn and not weighed: cables below the slip ring, fire protection, spare tools, paint, weld metal, switchgear.', '- A heavier drawing does not prove the reference wrong everywhere. For the bedplate there is a calculation of the published shape itself (`bedplate_mass.md`). For the yaw system there is only ours: it carries the heavier rotor that is drawn, so part of its extra weight comes from there.', '']
(ROOT / 'analysis/nacelle/masses.md').write_text('\n'.join(o)); print('\n'.join(o))
