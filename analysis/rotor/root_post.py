"""Read the CalculiX sector result: stud force and bending, opening, shear on the insert. usage: root_post.py TAG"""
import sys, json, math
from pathlib import Path
import numpy as np
W = Path.home() / 'fe'; tag = sys.argv[1]; I = json.loads((W / f'root_{tag}_info.json').read_text()); Z = np.load(W / f'root_{tag}_mesh.npz'); tg, X = Z['tg'], Z['X']; ix = {int(t): i for i, t in enumerate(tg)}
def frd(path):
    """Displacement and stress blocks of an .frd file, one per step."""
    U, S, cur, m = [], [], None, None
    for ln in open(path):
        k = ln[1:3]
        if k == '-4': nme = ln[5:13].strip(); cur = {'DISP': 'U', 'STRESS': 'S'}.get(nme); m = np.full((len(tg), 3 if cur == 'U' else 6), np.nan) if cur else None
        elif k == '-1' and cur: j = ix.get(int(ln[3:13])); v = [float(ln[13 + 12 * i:25 + 12 * i]) for i in range(3 if cur == 'U' else 6)]; m[j] = v
        elif k == '-3' and cur: (U if cur == 'U' else S).append(m); cur = None
    return U, S
U, S = frd(W / f'root_{tag}.frd'); st = np.array(Z['stud']); steps = Z['steps'][:len(S)]; rb, rs, a, half, Fu = I['rb'], I['rs'], I['a'], I['half'], I['Fu']
# stud section force: integrate the axial stress over a thin slice of the waisted shank, tet by tet
def section(sig, z0, z1):
    e = st[:, :4]; P = X[np.vectorize(ix.get)(e)]; vol = np.abs(np.einsum('ij,ij->i', np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), P[:, 3] - P[:, 0])) / 6; c = P.mean(1); w = (c[:, 2] > z0) & (c[:, 2] < z1); idx = np.vectorize(ix.get)(st[w]); sz = np.nanmean(sig[idx][:, :, 2], 1); v = vol[w]; dx = c[w][:, 0] - rb
    N = 2 * (sz * v).sum() / (z1 - z0) * (a / 2 / (v.sum() / (z1 - z0))); M = 2 * (sz * v * dx).sum() / (z1 - z0) * (a / 2 / (v.sum() / (z1 - z0))); return N, M
zm0, zm1 = I['zi0'] + 40, I['z_eng0'] - 30; out = []; MS = []
Wb = math.pi * (2 * rs) ** 3 / 32
for q, s_ in zip(steps, S):
    z = np.linspace(zm0, zm1, 7); r = [section(s_, z[i], z[i + 1]) for i in range(6)]; N = np.mean([x[0] for x in r]); MS.append([x[1] / Wb for x in r]); M = max((x[1] for x in r), key=abs); out.append((float(q), float(q) * Fu / 1e3, N / 1e3, M / 1e3, M / Wb, N / a))
print(' pull    kN   stud kN  bending Nm  bending MPa at shank  axial MPa'); [print('%5.2f %6.0f %8.1f %10.1f %9.1f %12.1f' % r) for r in out]
O = np.array(out); lin = O[:, 0] <= .5; ph = np.polyfit(O[lin, 1], O[lin, 2], 1)[0]; bd = max(np.polyfit(O[lin, 1], np.array(MS)[lin], 1)[0], key=abs)           # worst place along the shank, by its change and not its level
prof_b = [float(np.polyfit(O[lin, 1], np.array(MS)[lin, i], 1)[0]) for i in range(6)]          # change of bending along the shank, nut end first
import importlib.util; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'cad/rotor'))
from params import stud_As
kW = (2 * rs) ** 3 / (4 * stud_As / math.pi) ** 1.5; ends = [prof_b[0] * 1.5 - prof_b[1] * .5, prof_b[5] * 1.5 - prof_b[4] * .5]                                    # carried out to the first threads, on the thread's own section
ax = np.polyfit(O[lin, 1], O[lin, 5], 1)[0]
# shear on the insert surface along its length, glass side, at the outer, side and inner generator
th = []; zz = np.linspace(4, 452, 29) * (I['z_eng0'] / 53); 
gl = np.hypot(X[:, 0] - rb, X[:, 1]); sel = None
thread_rate = max(abs(e) * kW for e in ends) + ph / stud_As * 1e3; print('bending along the shank MPa/kN', [round(q, 4) for q in prof_b], 'at the threads', [round(e * kW, 4) for e in ends], 'stress range in the thread per kN of blade pull', round(thread_rate, 4))
full = min(range(len(steps)), key=lambda i: abs(steps[i] - 1)); s1, s0 = S[full], S[0]
from scipy.interpolate import LinearNDInterpolator
import importlib.util; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'cad/rotor'))
from params import insert_od, insert_len
pr = lambda z: insert_od / 2 * (1 if z < insert_len * .55 else 1 - .28 * (z - insert_len * .55) / (insert_len * .45))
ok = (~np.isnan(s1[:, 0])) & (gl < 60) & (X[:, 2] > -1) & (X[:, 2] < insert_len + 60); f1 = LinearNDInterpolator(X[ok], s1[ok]); prof = []
for ang in (0, 90, 180):
    c, d_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for z in np.linspace(6, insert_len - 6, 24):
        r = pr(z) + 3.0; q = f1(rb + r * c, max(r * d_, .2), z).reshape(-1); prof.append((ang, z, float(q[5] * c + q[4] * d_)))      # frd order: xx yy zz xy yz zx; 3 mm into the glass
P_ = np.array(prof); pk = {int(g): (float(np.nanmax(np.abs(P_[P_[:, 0] == g][:, 2]))), float(P_[P_[:, 0] == g][np.nanargmax(np.abs(P_[P_[:, 0] == g][:, 2])), 1])) for g in (0, 90, 180)}
av = float(np.nanmean(np.abs(P_[:, 2]))); print('load factor', round(ph, 4), 'bending MPa per kN', round(bd, 4), 'axial MPa per kN', round(ax, 4), 'bending share', round(1 + abs(bd) / ax, 2)); print('insert shear 3 mm into the glass at the ultimate pull: peak by generator (MPa, at z)', pk, 'mean', round(av, 1))
# opening of the glass face at the outside and inside edge
Uz = lambda u, r, z: float(np.nanmean(u[(np.abs(np.hypot(X[:, 0], X[:, 1]) - r) < 4) & (np.abs(X[:, 2] - z) < 1e-3)][:, 2])); 
res = dict(tag=tag, collar_mm=I.get('collar_w', 0), raceway=I.get('raceway', 'held flat'), nodes=I['nodes'], size_mm=I['h'], table=[dict(zip(('pull_share', 'pull_kN', 'stud_kN', 'bending_Nm', 'bending_MPa', 'axial_MPa'), [round(v, 3) for v in r])) for r in out], load_factor=round(ph, 4), bending_MPa_per_kN=round(bd, 5), axial_MPa_per_kN=round(ax, 5), bending_along_shank_MPa_per_kN=[round(q, 5) for q in prof_b], thread_stress_MPa_per_kN=round(thread_rate, 5), plate_mm=I.get('plate_t'), sleeve_mm=I.get('sleeve_l'), studs=I.get('stud_n'), waist=I.get('waist'), ring_mm=I.get('in_h'), thread_start_mm=I['z_eng0'], insert_mm=I.get('insert_len'), insert_shear_peak_MPa=pk, insert_shear_mean_MPa=av)
(Path(__file__).with_name(f'root_sector_{tag}.json')).write_text(json.dumps(res, indent=1))
