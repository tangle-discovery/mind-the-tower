#!/usr/bin/env python3
"""Does the published blade fail its own gust case at the spar cap? Three roads to the strain, two root moments, two strengths. Writes spar_cap.json and prints a table.
Case: IEC 61400-1 load case 1.4, coherent gust of 15 m/s in 10 s while the wind turns 67 degrees, near rated wind. Load factor 1.35 (normal case).
Road 1, by hand: root moment spread along the blade as if the load per metre grew in a straight line from root to tip, M(e) = M0 (1 - 1.5 e + 0.5 e^3),
        strain = M / EI times half the thickness of the section, with the stiffness table published with the turbine (ElastoDyn blade file).
Road 2, section.py: our own thin wall section from the published layers; neutral axis, distance to the outermost carbon and stiffness are all recomputed.
Road 3, the running model: its own bent shape at the worst moment of the gust (read from a raw run if one is given).
usage: python3 analysis/edge/spar_cap.py [raw piece file of the 242 m machine]"""
import json, sys, os, csv
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '../..'); j = lambda p: json.load(open(os.path.join(R, p)))
ref, sec, C = j('reference/iea15.json'), j('analysis/edge/section.json'), j('analysis/edge/capacity.json'); B = ref['blade']; g = lambda o, x: np.interp(x, o['grid'], o['values'])
M = ref['materials']['CarbonUD']; E1, Xc, Xt = M['Young Modulus E_1 [MPa]'], M['Compressive failure Xc_1 [MPa]'], M['Tensile failure Xt_1 [MPa]']; eps = Xc / E1 * 1e6; gf = C['safety']['gf_extreme']['value']
rows = [r for r in csv.DictReader(open(os.path.join(R, 'analysis/loads/case_extremes.csv'))) if r['load'] == 'blade_root_flap_moment' and 'ecd' in r['case']]; Mof = max(float(r['max']) for r in rows)
eta = np.array([s['eta'] for s in sec]); use = (eta >= 0.1) & (eta <= 0.8); eta = eta[use]; S = [s for s, u in zip(sec, use) if u]
shape = 1 - 1.5 * eta + 0.5 * eta ** 3; half = g(B['chord_m'], eta) * g(B['rthick'], eta) / 2; EIp = np.array([s['pub_EI_flap'] for s in S]); EIo = np.array([s['EI_flap'] for s in S]); cd = np.array([s['cap_dist_m'] for s in S])
out = {'case': 'IEC 61400-1 DLC 1.4, coherent gust with direction change near rated wind', 'root_flap_moment_openfast_MNm': Mof, 'carbon_failure_strain_compression_microstrain': eps, 'load_factor': gf, 'roads': {}}
def road(name, M0, EI, c): e = M0 * 1e6 * shape / EI * c * 1e6; k = int(np.argmax(e)); out['roads'][name] = dict(root_moment_MNm=M0, worst_at_span=float(eta[k]), strain_microstrain=float(e[k])); return e
e1 = road('hand: published stiffness, half the section thickness, OpenFAST moment', Mof, EIp, half); e2 = road('section.py: our stiffness and carbon distance, OpenFAST moment', Mof, EIo, cd)
if len(sys.argv) > 1:
    J = json.load(open(sys.argv[1])); p = max((p for p in J['pieces'] if p['kind'] == 'ecg'), key=lambda p: p['cap']); out['roads']['running model, its own bent shape'] = dict(root_moment_MNm=p['root'], worst_at_span=None, strain_microstrain=p['cap'], wind_m_s=p['V']); road('hand: published stiffness, half the section thickness, our model moment', p['root'], EIp, half)
gm = {'2.205 (GL 2010 for pultruded, post-cured carbon: 1.35 x 1.35 x 1.1 x 1.1, as in the IEA 22 MW report)': 2.205, '2.43 (one more 1.1: not post-cured)': 2.43, '1.74 (Camarena and others, NREL big rotor project, as quoted in the IEA 22 MW report)': 1.74}
for n, r in out['roads'].items(): r['utilisation'] = {k.split(' ')[0]: r['strain_microstrain'] * gf * v / eps for k, v in gm.items()}
out['material_factors'] = list(gm); out['strain_by_span_hand'] = {f'{a:.2f}': [round(float(x)), round(float(y))] for a, x, y in zip(eta, e1, e2)}
print(f"carbon breaks in compression at {eps:.0f} microstrain ({Xc:.0f} MPa over {E1 / 1e3:.1f} GPa); load factor {gf}; OpenFAST root flap moment in the gust {Mof:.1f} MNm")
print(f"{'road':74s} {'M root':>7s} {'at':>5s} {'strain':>7s} " + ' '.join(f"x{k.split(' ')[0]:>6s}" for k in gm))
for n, r in out['roads'].items(): print(f"{n:74s} {r['root_moment_MNm']:7.1f} {r['worst_at_span'] or 0:5.2f} {r['strain_microstrain']:7.0f} " + ' '.join(f'{u:7.2f}' for u in r['utilisation'].values()))
json.dump(out, open(os.path.join(H, 'spar_cap.json'), 'w'), indent=1)
