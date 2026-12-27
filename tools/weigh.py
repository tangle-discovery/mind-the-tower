#!/usr/bin/env python3
"""Weighs the machine as drawn. Reads the three parts lists (what each part weighs) and the page models (where it sits) and writes build/masses.json.
  python tools/weigh.py          writes the file and prints reference beside drawn
Frame: metres, origin on the yaw axis at the tower top flange face, x downwind, z up. Kilograms, kg m2. Everybody reads this file; nobody copies a number out of it.
A mass always comes from a parts list. The model only gives the shape: its centre and its spread. The sum must equal the lists or the script stops."""
import csv, json, math, pathlib, re, struct, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; D = json.loads((R / 'build/derived.json').read_text()); TILT = math.radians(D['geometry']['tilt_deg'])
def rows(a): return [dict(q, kg=float(q['qty']) * float(q['mass_kg'])) for q in csv.DictReader(open(R / f'cad/{a}/parts.csv'))]
PART = lambda id: re.compile(re.escape(id) + r'(_window|(_+\d+)*(_[NS])?|_(drive|capacitor)(_+\d+)*)$')
class Model:  # node name -> list of (volume, centre, second moment about the centre per unit volume)
    def __init__(s, path):
        b = path.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.bin = b[28 + n:]; s.scale = s.j['asset']['extras'].get('scale', 1); s.at = {}; s.under = {}; s.shape = {}
        kids = {c for q in s.j['nodes'] for c in q.get('children', [])}; [s.walk(i, np.eye(4), ()) for i in range(len(s.j['nodes'])) if i not in kids]
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; dt = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; k = {'SCALAR': 1, 'VEC3': 3}[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); w = np.dtype(dt).itemsize * k; st = v.get('byteStride', w)
        r = np.lib.stride_tricks.as_strided(np.frombuffer(s.bin, 'u1', count=st * (a['count'] - 1) + w, offset=o), (a['count'], w), (st, 1)); x = np.frombuffer(r.tobytes(), dt).reshape(-1, k).astype(float); m = {'i1': 127, 'i2': 32767, 'u1': 255, 'u2': 65535}.get(dt.strip('<'), 1) if a.get('normalized') else 1; return x / m
    def solid(s, i):  # signed tetrahedra; a mesh that is not closed is weighed by its skin instead
        if i in s.shape: return s.shape[i]
        T = np.vstack([(lambda p, q: p[q.astype(int).ravel()].reshape(-1, 3, 3))(s.acc(q['attributes']['POSITION']), s.acc(q['indices'])) for q in s.j['meshes'][i]['primitives']]); c0 = T.reshape(-1, 3).mean(0); T = T - c0; cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2; v = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])) / 6
        shut = np.linalg.norm(cr.sum(0)) < 1e-3 * ar.sum() * 2 and v.sum() > 0; w = v if shut else ar; W = w.sum(); k = 4 if shut else 3; c = (w[:, None] * T.sum(1)).sum(0) / k / W; su = T.sum(1); M = np.einsum('n,nki,nkj->ij', w, T, T) + np.einsum('n,ni,nj->ij', w, su, su); M = M / (20 if shut else 12) / W - np.outer(c, c); s.shape[i] = (W, c + c0, M); return s.shape[i]
    def walk(s, i, P, up):
        q = s.j['nodes'][i]; M = np.eye(4)
        if 'matrix' in q: M = np.array(q['matrix'], float).reshape(4, 4).T
        else:
            x, y, z, w = q.get('rotation', (0, 0, 0, 1)); A = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M[:3, :3] = A * np.array(q.get('scale', (1, 1, 1))); M[:3, 3] = q.get('translation', (0, 0, 0))
        M = P @ M; n = q.get('name', '')
        if 'mesh' in q: W, c, C = s.solid(q['mesh']); s.at.setdefault(n, []).append((W, M[:3, :3] @ c + M[:3, 3], M[:3, :3] @ C @ M[:3, :3].T, up))
        for c in q.get('children', []): s.walk(c, M, up + (n,))
    def find(s, id): p = PART(id); return [t for n, v in s.at.items() if p.match(n) for t in v]
def body(items):  # items: (kg, centre, spread matrix per kg)
    m = sum(q[0] for q in items); c = sum(q[0] * q[1] for q in items) / m; C = sum(q[0] * (q[2] + np.outer(q[1] - c, q[1] - c)) for q in items); return m, c, np.trace(C) * np.eye(3) - C
def spread(kg, nodes): W = sum(n[0] for n in nodes); return [(kg * n[0] / W, n[1], n[2]) for n in nodes]
ry = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def main():
    rot, nac = Model(R / 'cad/rotor/rotor.glb'), Model(R / 'cad/nacelle/nacelle.glb'); bad, notes = [], []
    if abs(rot.scale - nac.scale) > 1e-3: sys.exit(f'FAULT the rotor is drawn at scale {rot.scale} and the nacelle at {nac.scale}: rebuild both')
    S = rot.scale; k_ = S / D['scale']; G = {k: v * k_ if k.endswith('_m') else v for k, v in D['geometry'].items()}; B = dict(D['blade'], mass_kg_m=[v * k_ ** 2 for v in D['blade']['mass_kg_m']])
    if abs(k_ - 1) > 1e-3: notes.append(f"weighed at the scale the parts were last drawn, {S:.4f}; the machine is at {D['scale']:.4f}. Readers scale by the cube until cad/rotor and cad/nacelle are rebuilt")
    shaft = np.array([math.cos(TILT), 0, -math.sin(TILT)]); hub = np.array([-G['overhang_m'] * math.cos(TILT), 0, G['twr2shaft_m'] + G['overhang_m'] * math.sin(TILT)]); T = ry(TILT); put = lambda q: (q[0], T @ q[1] + hub, T @ q[2] @ T.T)
    # rotor: a blade is its laminate and what is glued into it; its studs, inserts and sleeves are root steel; the rest turns with the hub
    RR = rows('rotor'); steel_ids = {'blade_stud', 'root_insert', 'blade_stud_sleeve'}; stay = {'blade_hatch'}; lam = sum(q['kg'] for q in RR if q['id'].startswith('blade_') and q['id'] not in steel_ids | stay); steel = sum(q['kg'] for q in RR if q['id'] in steel_ids)
    near = dict(pitch_roller_axial='pitch_bearing_outer_lower', pitch_roller_radial='pitch_bearing_outer_lower', pitch_cage='pitch_bearing_outer_lower', pitch_seal='pitch_bearing_outer_upper', nut_washer='hub_stud', main_joint_cover_screws='hub_front_cover'); H = []
    for q in RR:
        if q['id'].startswith('blade_') and q['id'] not in stay or q['id'] == 'root_insert': continue
        n = rot.find(q['id']); 
        if not n and q['id'] in near: n = rot.find(near[q['id']]); notes.append(f"{q['id']} is not in the model, weighed where {near[q['id']]} sits")
        if not n: bad.append(f"rotor part {q['id']} ({q['kg']:.0f} kg) has no node and no stand-in"); continue
        H += [put(t) for t in spread(q['kg'], n)]
    # nacelle: what hangs under 'spin' or a cage turns with the shaft; the yaw ring, its balls and the brake disc stay on the tower
    GEN = re.compile(r'(rotor_(plate|bolts|rim)|magnet_\w+|brake_disc)$'); STAY = {'yaw_outer_ring', 'yaw_balls', 'yaw_disc', 'yaw_studs_lower'}; box = dict(generator_rotor=[], main_shaft=[], yaw_bearing=[], nacelle=[])
    for q in rows('nacelle'):
        if q['kg'] == 0: continue
        n = nac.find(q['id'])
        if not n: bad.append(f"nacelle part {q['id']} ({q['kg']:.0f} kg) has no node"); continue
        turns = any(u == 'spin' or u.endswith('_cage_spin') for t in n for u in t[3]); box['generator_rotor' if GEN.match(q['id']) else 'yaw_bearing' if q['id'] in STAY else 'main_shaft' if turns else 'nacelle'] += [t for t in spread(q['kg'], n)]
    out = dict(scale=S, frame='metres, origin on the yaw axis at the tower top flange face, x downwind, z up; kg, kg m2', **{'from': 'tools/weigh.py: masses from cad/*/parts.csv, places from cad/rotor/rotor.glb and cad/nacelle/nacelle.glb'})
    out['blade'] = dict(mass_kg=(lam + steel) / 3, root_steel_kg=steel / 3, laminate_kg=lam / 3, note='one blade; the laminate keeps the published spread along the span')
    def about(items, turning):
        m, c, I = body(items); d = dict(mass_kg=m, centre_m=[round(float(v), 4) for v in c]); d['inertia_kgm2'] = [float(shaft @ I @ shaft), float(I[1, 1])] if turning else [float(I[i, i]) for i in range(3)]; return d
    out['hub'] = about(H, True)
    for k in box: out[k] = about(box[k], k in ('generator_rotor', 'main_shaft'))
    # everything on the tower top flange, blades at their published centre of mass
    x = np.array(B['span']) * G['blade_length_m']; mu = np.array(B['mass_kg_m']); Mb = np.trapezoid(mu, x); cg = np.trapezoid(mu * x, x) / Mb; r2 = np.trapezoid(mu * x * x, x) / Mb; cone = math.radians(G['cone_deg']); rh = G['hub_radius_m']; items = []
    for k in range(3):
        a = 2 * math.pi * k / 3; e = np.array([-math.sin(cone), math.sin(a) * math.cos(cone), math.cos(a) * math.cos(cone)])
        items += [put((lam / 3, e * (rh + cg), np.outer(e, e) * (r2 - cg * cg))), put((steel / 3, e * rh, np.zeros((3, 3))))]
    m, c, I = body(items + H + sum(box.values(), [])); top = I + m * (np.dot(c, c) * np.eye(3) - np.outer(c, c)); M = D['masses']; ref = (M['hub_kg'] + M['nacelle_kg'] + M['yaw_bearing_kg'] + 3 * D['blade']['mass_kg']) * k_ ** 3
    out['tower_top'] = dict(mass_kg=m, centre_m=[round(float(v), 4) for v in c], inertia_about_tower_top_kgm2=[float(top[i, i]) for i in range(3)], inertia_about_centre_kgm2=[float(I[i, i]) for i in range(3)], overhang_moment_MNm=-m * 9.81 * c[0] / 1e6, blades_from='one blade up, no bending', reference=dict(mass_kg=ref, centre_x_m=-7.32 * S, centre_z_m=4.598 * S, source='published workbook, RNA row; used in analysis/support'))
    lists = {a: sum(q['kg'] for q in rows(a)) for a in ('rotor', 'nacelle')}; out['sum_t'] = dict(tower_top=m / 1e3, rotor_list=lists['rotor'] / 1e3, nacelle_list=lists['nacelle'] / 1e3)
    if abs(m - sum(lists.values())) > 1: bad.append(f"weighed {m / 1e3:.2f} t, the lists say {sum(lists.values()) / 1e3:.2f} t")
    ids = {q['id'] for a in ('rotor', 'nacelle') for q in rows(a)}; TWICE = re.compile(r'blade_(root_cutaway|segment)_|down_conductor|mb\d_wear_band|pitch_bearing_seal|radial_|roller_')  # cutaways and samples of parts that are in the lists
    loose = sorted({re.sub(r'(_+\d+)+$', '', n) for n in [k for m_ in (rot, nac) for k in m_.at if not TWICE.match(k)] if not any(PART(i).match(n) for i in ids)}); out['drawn_but_not_weighed'] = loose; out['notes'] = notes
    if bad: print('\n'.join('FAULT ' + b for b in bad), file=sys.stderr); sys.exit(1)
    (R / 'build').mkdir(exist_ok=True); (R / 'build/masses.json').write_text(json.dumps(out, indent=1))
    # tower fittings that are not shell plate, from the support parts list. Last, because the tower is sized for the weight just written; an older weight must not be used for that
    if abs(k_ - 1) < 1e-3:
        try: sys.path.insert(0, str(R / 'cad/support')); from layout import layout; import masses as MS; out['tower_extras'] = MS.extras(layout()); (R / 'build/masses.json').write_text(json.dumps(out, indent=1))
        except ImportError as e: print(f'tower_extras left out: {e}')
    for k in ('hub', 'generator_rotor', 'main_shaft', 'nacelle', 'yaw_bearing'): print(f"{k:16s} {out[k]['mass_kg'] / 1e3:7.1f} t  centre {out[k]['centre_m']}")
    print(f"blade            {out['blade']['mass_kg'] / 1e3:7.1f} t each, {steel / 3e3:.1f} of it steel"); print(f"tower top        {m / 1e3:7.1f} t  centre {out['tower_top']['centre_m']}  pulls {out['tower_top']['overhang_moment_MNm']:.1f} MN m; the reference {ref / 1e3:.1f} t"); print('drawn but in no parts list:', ', '.join(loose) or 'nothing'); [print('note:', n) for n in notes]
if __name__ == '__main__': main()
