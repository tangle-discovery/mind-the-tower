"""Does the stiffener plate buckle while it holds the pitch bearing round?  python analysis/rotor/plate_buckling.py
Flat steel ring, bore plate_hole_r, outside the stud circle, pulled and pushed by the rollers with p cos 2a (N per mm) from hub_post.held. CalculiX, quadratic shells, linear buckling.
Two edges: held flat but free to turn (the least the bolted joint gives) and clamped. The truth lies between. Writes plate_buckling.json."""
import sys, json, math, subprocess, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np
from params import *
W = Path.home() / 'fe/plate'; W.mkdir(parents=True, exist_ok=True); P_MM = float(sys.argv[1]) if len(sys.argv) > 1 else json.loads((R / 'analysis/rotor/plate_buckling.json').read_text())['ring_load_N_per_mm'] if (R / 'analysis/rotor/plate_buckling.json').exists() else 1240.
ra, rb = plate_hole_r, in_bcd / 2; nr, na = 14, 72
def model(t, clamp, bead=0):
    N, E, ed = [], [], []; i = lambda a, b: a % (2 * na) + 1 + b * 2 * na
    rr = ra + (rb - ra) * np.linspace(0, 1, 2 * nr + 1) ** 1.15
    for b in range(2 * nr + 1):
        for a in range(2 * na): th = math.pi * a / na; N.append((i(a, b), rr[b] * math.cos(th), rr[b] * math.sin(th), 0.))
    for b in range(nr):
        for a in range(na): c = [(2 * a, 2 * b), (2 * a + 2, 2 * b), (2 * a + 2, 2 * b + 2), (2 * a, 2 * b + 2), (2 * a + 1, 2 * b), (2 * a + 2, 2 * b + 1), (2 * a + 1, 2 * b + 2), (2 * a, 2 * b + 1)]; E.append([i(*q) for q in c])
    used = {q for e in E for q in e}; L_ = 2 * math.pi * rb / na; o = ['*NODE, NSET=ALL'] + [f'{n},{x:.4f},{y:.4f},{z}' for n, x, y, z in N if n in used] + ['*ELEMENT, TYPE=S8R, ELSET=P'] + [f'{k + 1},' + ','.join(map(str, e)) for k, e in enumerate(E)]
    rim = [i(a, 2 * nr) for a in range(2 * na)]; o += ['*NSET, NSET=RIM'] + [','.join(map(str, rim[k:k + 10])) + ',' for k in range(0, len(rim), 10)] + ['*MATERIAL, NAME=S', '*ELASTIC', '210000,.3', '*SHELL SECTION, ELSET=P, MATERIAL=S', f'{t}', '*BOUNDARY', 'RIM,3,3'] + (['RIM,4,5'] if clamp else [])
    o += [f'{i(0, 2 * nr)},2,2', f'{i(na, 2 * nr)},2,2', f'{i(na // 2, 2 * nr)},1,1']; ld = []
    for a in range(2 * na): th = math.pi * a / na; f = P_MM * math.cos(2 * th) * L_ * (1 / 3 if a % 2 == 0 else 2 / 3); ld += [f'{rim[a]},1,{f * math.cos(th):.4f}', f'{rim[a]},2,{f * math.sin(th):.4f}']
    o1 = o + ['*STEP', '*STATIC', '*CLOAD'] + ld + ['*NODE PRINT, NSET=RIM', 'U', '*EL PRINT, ELSET=P', 'S', '*END STEP']; o2 = o + ['*STEP', '*BUCKLE', '4', '*CLOAD'] + [q.rsplit(',', 1)[0] + f",{float(q.rsplit(',', 1)[1]) / 20:.5f}" for q in ld] + ['*END STEP']; return o1, o2
def solve(t, clamp):
    o1, o2 = model(t, clamp); g = f'p{t}_{int(clamp)}'; r = {}
    for nm, o in (('s', o1), ('b', o2)): (W / f'{g}{nm}.inp').write_text('\n'.join(o) + '\n'); subprocess.run(['ccx', f'{g}{nm}'], cwd=W, capture_output=True, env={**os.environ, 'OMP_NUM_THREADS': '2'})
    d = (W / f'{g}b.dat').read_text().split(); f = [float(q) for q in d if any(c.isdigit() for c in q) and ('E' in q or '.' in q)]; r['factor'] = min(f) / 20                  # a twentieth of the load goes in, because CalculiX can miss a factor below one
    S = [list(map(float, q.split()[2:8])) for q in (W / f'{g}s.dat').read_text().split('stresses')[1].splitlines()[1:] if len(q.split()) >= 8]; S = np.array(S); a, b, c, d_, e, f_ = S.T; r['stress'] = float(np.sqrt(.5 * ((a - b) ** 2 + (b - c) ** 2 + (c - a) ** 2) + 3 * (d_ ** 2 + e ** 2 + f_ ** 2)).max())
    U = [list(map(float, q.split())) for q in (W / f'{g}s.dat').read_text().split('stresses')[0].splitlines() if len(q.split()) == 4]; r['stretch'] = max(math.hypot(u[1], u[2]) for u in U) / P_MM; return r
if __name__ == '__main__':
    out = dict(ring_load_N_per_mm=P_MM, source='largest cos 2a load over all ultimate cases, hub_post.held, factor 1.35 included', radii_mm=[ra, rb], cases=[])
    for t in sorted({20, 25, 30, 35, 40, 45, int(plate_t)}):
        a, b = solve(t, False), solve(t, True); out['cases'].append(dict(thickness_mm=t, buckles_at_times_the_load_edge_free_to_turn=round(a['factor'], 2), buckles_at_times_the_load_edge_clamped=round(b['factor'], 2), stress_MPa=round(a['stress']), stretch_mm_per_N_per_mm=round(a['stretch'], 7), mass_t=round(math.pi * (rb ** 2 - ra ** 2) * t * 7.85e-9, 2))); print(out['cases'][-1], flush=True)
    (R / 'analysis/rotor/plate_buckling.json').write_text(json.dumps(out, indent=1))
