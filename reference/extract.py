#!/usr/bin/env python3
"""Read the published IEA 15 MW files in reference/iea15 and write reference/iea15.json.
Nothing here is tuned. Every table keeps the name of the file it came from.
"""
import json, re, pathlib
import yaml, openpyxl
H = pathlib.Path(__file__).resolve().parent; S = H / 'iea15'
Y = yaml.load(open(S / 'IEA-15-240-RWT.yaml'), getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
W = openpyxl.load_workbook(S / 'IEA-15-240-RWT_tabular.xlsx', data_only=True)
def r(x, n=6): return [r(v, n) for v in x] if isinstance(x, (list, tuple)) else (float(f'{x:.{n}g}') if isinstance(x, (int, float)) and not isinstance(x, bool) else x)
def curve(c): return {'grid': r(c['grid']), 'values': r(c['values'])}
b = Y['components']['blade']; osh = b['outer_shape']; st = b['structure']
def table(sheet, first=1, key=0):
    rows = [q for q in W[sheet].iter_rows(values_only=True)]
    return rows[first - 1], [q for q in rows[first:] if q[key] is not None]
# ElastoDyn beam properties
def block(path, start, ncol):
    out = []; on = False
    for line in open(path):
        if start in line: on = True; continue
        if on:
            p = line.split()
            try: out.append([float(v) for v in p[:ncol]]); assert len(p) >= ncol
            except (ValueError, AssertionError):
                if out: 
                    if len(out[-1]) < ncol: out.pop()
                    break
    return out
ed = block(S / 'IEA-15-240-RWT_ElastoDyn_blade.dat', 'DISTRIBUTED BLADE PROPERTIES', 6)
tw = block(S / 'IEA-15-240-RWT-Monopile_ElastoDyn_tower.dat', 'DISTRIBUTED TOWER PROPERTIES', 4)
assert len(ed) == 50 and len(tw) == 20, (len(ed), len(tw))
ep = st['elastic_properties']; sm, im = ep['stiffness_matrix'], ep['inertia_matrix']
hdr, perf = table('Rotor Performance')
_, ov = table('Overview'); _, nac = table('Nacelle Mass Properties', 2)
_, twr = table('Tower Properties', 1, 1); mh, mats = table('Material Properties')
layers = []
for L in st['layers']:
    a = {k: L.get(k) for k in ('name', 'material', 'web')}
    a['thickness_m'] = curve(L['thickness']); a['start'] = L['start_nd_arc']['anchor']; a['end'] = L['end_nd_arc']['anchor']; layers.append(a)
anchors = {}
for A in st['anchors']:
    anchors[A['name']] = {k: curve(A[k]) for k in ('start_nd_arc', 'end_nd_arc', 'width') if k in A and 'grid' in A[k]}
out = {
 'source': {'repo': 'https://github.com/IEAWindSystems/IEA-15-240-RWT', 'commit': (S / 'COMMIT').read_text().strip(), 'licence': 'Apache-2.0', 'report': 'NREL/TP-5000-75698, https://docs.nlr.gov/docs/fy20osti/75698.pdf'},
 'overview': {q[0]: r(q[1]) for q in ov},
 'blade': {
  'file': 'IEA-15-240-RWT.yaml', 'length_m': b['reference_axis']['z']['values'][-1],
  'prebend_m': curve(b['reference_axis']['x']), 'chord_m': curve(osh['chord']), 'twist_deg': curve(osh['twist']),
  'pitch_axis_offset_m': curve(osh['section_offset_y']), 'rthick': curve(osh['rthick']),
  'airfoil_stations': [[a['name'], r(a['spanwise_position'])] for a in osh['airfoils']],
  'beam': {'file': 'IEA-15-240-RWT_ElastoDyn_blade.dat', 'columns': ['span', 'pitch_axis', 'struct_twist_deg', 'mass_kg_m', 'EI_flap_Nm2', 'EI_edge_Nm2'], 'rows': r(ed)},
  'beam6x6': {'file': 'IEA-15-240-RWT.yaml elastic_properties', 'grid': r(sm['grid']), 'EA': r(sm['K33']), 'EIedge': r(sm['K44']), 'EIflap': r(sm['K55']), 'GJ': r(sm['K66']), 'i_plr': r(im['i_plr']), 'cm_x': r(im['cm_x']), 'cm_y': r(im['cm_y'])},
  'layers': layers, 'anchors': anchors},
 'airfoils': {a['name']: {'rthick': r(a['rthick']), 'ac': r(a['aerodynamic_center']), 'xy': [r(a['coordinates']['x'], 5), r(a['coordinates']['y'], 5)],
   're': a['polars'][0]['re_sets'][0]['re'], 'alpha_deg': r(a['polars'][0]['re_sets'][0]['cl']['grid']), **{c: r(a['polars'][0]['re_sets'][0][c]['values']) for c in ('cl', 'cd', 'cm')}} for a in Y['airfoils']},
 'materials': {q[0]: {k: r(v) for k, v in zip(mh[1:], q[1:]) if v is not None} for q in mats},
 'tower': {'beam': {'file': 'IEA-15-240-RWT-Monopile_ElastoDyn_tower.dat', 'columns': ['height_fraction', 'mass_kg_m', 'EI_fa_Nm2', 'EI_ss_Nm2'], 'rows': r(tw)}, 'sections': {'columns': ['height_m', 'od_m', 'wall_mm', 'mass_kg_m'], 'rows': [r(q[1:5]) for q in twr if isinstance(q[1], (int, float))]}},
 'hub': Y['components']['hub'], 'drivetrain': Y['components']['drivetrain'],
 'nacelle_masses': {'columns': ['mass_kg', 'x_from_tower_top_m', 'y_m', 'z_m'], **{q[0]: r(q[1:5]) for q in nac if isinstance(q[1], (int, float))}},
 'control': r({}) or {k: (r(v) if not isinstance(v, dict) else {a: r(c) for a, c in v.items()}) for k, v in Y['control'].items()},
 'performance': {'file': 'IEA-15-240-RWT_tabular.xlsx, Rotor Performance', 'columns': list(hdr), 'rows': [r(q) for q in perf if isinstance(q[0], (int, float))]},
}
json.dump(out, open(H / 'iea15.json', 'w'), separators=(',', ':'))
print('reference/iea15.json', (H / 'iea15.json').stat().st_size, 'bytes;', len(out['performance']['rows']), 'published operating points')
