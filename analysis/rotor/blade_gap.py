"""Two published beams describe this blade. Which one do my layers agree with?

A: the ElastoDyn blade file (older form: flap and edge stiffness only). B: the six by six matrix in the turbine's own yaml file, moved to its centre of stiffness and turned to its main axes.
C: my layers from cad/rotor/blade.py, added up the same way, main axes too.      python analysis/rotor/blade_gap.py      writes blade_gap.csv, about 5 s"""
import csv, sys
from pathlib import Path
import numpy as np, yaml
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'analysis/rotor'))
from blade_check import props, at
def find(d, key):
    if isinstance(d, dict):
        if key in d: return d[key]
        for v in d.values():
            f = find(v, key)
            if f is not None: return f
y = yaml.load(open(R / 'reference/iea15/IEA-15-240-RWT.yaml'), Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
k = find(y['components']['blade'], 'elastic_properties')['stiffness_matrix']
rows = []
for i, x in enumerate(k['grid']):
    if x > .97: continue
    EA, a, b, c, xs, ys = (k[q][i] for q in ('K33', 'K44', 'K55', 'K45', 'K34', 'K35'))
    M = np.array([[a - xs ** 2 / EA, c - xs * ys / EA], [c - xs * ys / EA, b - ys ** 2 / EA]]); lo, hi = np.linalg.eigvalsh(M)
    m, _, ea, f, e = props(max(x, 1e-6)); rows.append((x, f, at('EI_flap', x), lo, e, at('EI_edge', x), hi, ea, EA, b, a))
if __name__ == '__main__':
    print('span | flap: mine/A mine/B A/B | edge: mine/A mine/B A/B | pull: mine/B | raw matrix flap, edge over its main axes')
    for r in rows: print('%.3f | %.3f %.3f %.3f | %.3f %.3f %.3f | %.3f | %.3f %.3f' % (r[0], r[1] / r[2], r[1] / r[3], r[2] / r[3], r[4] / r[5], r[4] / r[6], r[5] / r[6], r[7] / r[8], r[9] / r[3], r[10] / r[6]))
    with open(Path(__file__).with_name('blade_gap.csv'), 'w', newline='') as h:
        w = csv.writer(h); w.writerow('span,flap_mine_Nm2,flap_elastodyn_file,flap_yaml_matrix,edge_mine_Nm2,edge_elastodyn_file,edge_yaml_matrix,pull_mine_N,pull_yaml_matrix'.split(',')); w.writerows([[f'{v:.5g}' for v in r[:9]] for r in rows])
    q = np.array(rows, float); x = q[:, 0]; z = np.linspace(0, .97, 400); M = lambda t: (2 + t) * (1 - t) ** 2 / 6          # a wind load growing evenly from root to tip
    tip = {n: float(np.trapezoid(M(z) * (1 - z) / np.exp(np.interp(z, x, np.log(q[:, j]))), z)) for n, j in (('mine', 1), ('A', 2), ('B', 3))}
    print('tip bends under the same wind, against file A: matrix %.3f, mine %.3f' % (tip['B'] / tip['A'], tip['mine'] / tip['A']))
