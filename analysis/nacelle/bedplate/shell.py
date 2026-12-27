#!/usr/bin/env python
"""Quick shell model of the bedplate elbow, to choose wall and rings before the slow solid model checks the choice.
  python analysis/nacelle/bedplate/shell.py --wall 80,80,80 --rings 0 [--depth 350] [--tr 100] [--web 0] [--nt 48]
8 node shells in CalculiX, no door and no windows, both flanges as thick rings, yaw end held.
Beside every result stands the hand value: beam stress M/(pi r^2 t) and the Clark and Reissner factor 1.8/h^(2/3), h = t R / r^2, for a curved tube that flattens."""
import sys, os, json, math, subprocess, argparse, csv, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
ap = argparse.ArgumentParser(); ap.add_argument('--wall', default='80,80,80'); ap.add_argument('--rings', default=''); ap.add_argument('--depth', type=float, default=350); ap.add_argument('--tr', type=float, default=100); ap.add_argument('--web', type=float, default=0); ap.add_argument('--nt', type=int, default=48); ap.add_argument('--ns', type=int, default=36); ap.add_argument('--tag', default='x'); ap.add_argument('--save', action='store_true'); ap.add_argument('--scale', type=float, default=0, help='multiply the wall of design.json by this'); ap.add_argument('--note', default=''); ap.add_argument('--ref', action='store_true', help='the bedplate the reference report describes: steel, 50 mm, 6.5 m to 2.2 m, quarter ellipse, its own masses'); ap.add_argument('--oval', type=float, default=-9., help='core drawn oval: wall x (1 - a cos 2 angle), a above 0 puts iron on the flanks; without it the value of design.json'); ap.add_argument('--r1', type=float, default=0); ap.add_argument('--inline', action='store_true', help='nose bolts on both sides of the wall, so the load arrives in line with it'); A = ap.parse_args()
from layout import *; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import common as K
W = Path(os.environ.get('WORK', '/tmp/bedsh')) / A.tag; W.mkdir(parents=True, exist_ok=True); E0, NU, RHO, g = 169e3, .275, 7.1e-9, 9810.
P.r1 = A.r1 * S or P.r1
if A.scale: A.wall = ','.join(f'{x * A.scale:.0f}' for x in v('bed_wall'))
if A.ref:
    import layout
    E0, NU, RHO = 200e3, .3, 7.8e-9; A.inline = True; A.wall = '50'; NM = json.loads((ROOT / 'reference/iea15.json').read_text())['nacelle_masses']; ax_, az = 5000., 4875.
    def elbow(t): f = t * math.pi / 2; d_ = np.array([-ax_ * math.sin(f), 0, az * math.cos(f)]); return np.array([-ax_ * (1 - math.cos(f)), 0, az * math.sin(f)]), d_ / np.linalg.norm(d_)
    _t = np.linspace(0, 1, 401); _p = np.array([elbow(t)[0] for t in _t]); _l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))]; elbow_t = lambda sl: float(np.interp(sl, _l, _t))
    P.len, P.r0, P.r1, P.t_base, P.t_fl, P.p0 = _l[-1], 3250., 1100., 1., 100., np.zeros(3); DES['nose_flange_id']['value'] = 1900.
A.oval = A.oval if A.oval > -9 else 0. if A.ref else (v('bed_oval') if 'bed_oval' in DES else 0.)
tw = [float(x) * S for x in A.wall.split(',')]; tw = tw * 3 if len(tw) == 1 else tw; rings = [float(x) for x in A.rings.split(',') if x]


class Sh:
    def __init__(s): s.key, s.X, s.el, s.t = {}, [], {}, {}
    def n(s, p):
        k = tuple(np.round(p, 2))
        if k not in s.key: s.key[k] = len(s.X) + 1; s.X.append(p)
        return s.key[k]
    def quad(s, name, t, f, us, vs):
        s.t[name] = t; E_ = s.el.setdefault(name, []); m = lambda a: np.sort(np.r_[a, (np.asarray(a)[1:] + np.asarray(a)[:-1]) / 2]); U, V_ = m(np.asarray(us, float)), m(np.asarray(vs, float)); N = [[s.n(f(u, w)) for w in V_] for u in U]
        for i in range(0, len(U) - 2, 2):
            for j in range(0, len(V_) - 2, 2): E_.append([N[i][j], N[i + 2][j], N[i + 2][j + 2], N[i][j + 2], N[i + 1][j], N[i + 2][j + 1], N[i + 1][j + 2], N[i][j + 1]])


def frame(sl):
    t = elbow_t(sl); p, d = elbow(t); b = np.array([0, 1., 0]); return t, p, np.cross(b, d), b      # n points to the outside of the bend at the top end
def rm(t):
    w = 3 * t * t - 2 * t ** 3; return P.r0 * (1 - w) + P.r1 * w
s = Sh(); TH = np.linspace(0, 2 * math.pi, A.nt + 1); a, b = P.t_base, P.len - P.t_fl; wall = lambda sl: float(np.interp(sl / P.len, [.1, .5, .9], tw))
rs_ = [P.len * x for x in rings]; base = np.linspace(a, b, A.ns + 1)
for x in rs_: i = np.argmin(abs(base - x)); base[i] = x
thk = lambda sl, th: wall(sl) * (1 - A.oval * math.cos(2 * th))
def pt(th, sl, off=0.): t, p, n, y = frame(sl); r = rm(t) - thk(sl, th) / 2 + off; return p + r * (math.cos(th) * n + math.sin(th) * y)
for i in range(A.ns): s.quad(f'S{i}', wall((base[i] + base[i + 1]) / 2), lambda sl, th: pt(th, sl), base[i:i + 2], TH)
for k, x in enumerate(rs_): s.quad(f'R{k}', A.tr * S, lambda d, th, x=x: pt(th, x, -d), np.linspace(0, A.depth * S, 4), TH)
if A.web:
    c0, c1 = 0., math.pi
    for i in range(A.ns): s.quad(f'W{i}', A.web * S, lambda sl, w: pt(0, sl) * (1 - w) + pt(math.pi, sl) * w, base[i:i + 2], np.linspace(0, 1, 9))
# nose flange ring
t, pe, ne, ye = frame(b); R1 = rm(t) - wall(b) / 2; rin = v('nose_flange_id') / 2 * S; fl = lambda r, th: pe + r * (math.cos(th) * ne + math.sin(th) * ye); R_ = lambda th: rm(t) - thk(b, th) / 2; A.ref or s.quad('FO', P.t_fl, lambda w_, th: fl(R_(th) * (1 - w_) + E_.st_pcd / 2 * w_, th), np.linspace(0, 1, 4), TH); s.quad('FL', P.t_fl, lambda w_, th: fl(rin * (1 - w_) + R_(th) * w_, th), np.linspace(0, 1, 4), TH)
X = np.array(s.X); mass = 0; NT = {}
for i in range(A.ns):
    m_ = lambda a: np.sort(np.r_[a, (a[1:] + a[:-1]) / 2])
    for sl in m_(base[i:i + 2]):
        for th in m_(TH): NT[s.n(pt(th, sl))] = thk(sl, th)
inp = open(W / 'b.inp', 'w'); inp.write('*NODE, NSET=ALL\n'); [inp.write(f'{i + 1},{p[0]:.4f},{p[1]:.4f},{p[2]:.4f}\n') for i, p in enumerate(X)]; k = 0; inp.write(f'*MATERIAL, NAME=G\n*ELASTIC\n{E0},{NU}\n*DENSITY\n{RHO}\n')
for nm, EL_ in s.el.items():
    inp.write(f'*ELEMENT, TYPE=S8R, ELSET={nm}\n'); [inp.write(f"{k + i + 1},{','.join(map(str, e))}\n") for i, e in enumerate(EL_)]; k += len(EL_); inp.write(f'*SHELL SECTION, ELSET={nm}, MATERIAL=G\n{s.t[nm]:.6g}\n')
    q_ = X[np.array(EL_) - 1]; mass += np.linalg.norm(np.cross(q_[:, 2] - q_[:, 0], q_[:, 3] - q_[:, 1]), axis=1)@ (np.array([[NT[i] for i in e[:4]] for e in EL_]).mean(1) if nm[0] == 'S' else np.full(len(EL_), s.t[nm])) / 2 * RHO * (nm[0] != 'F')
fix = sorted({s.n(pt(th, a)) for th in np.linspace(0, 2 * math.pi, 2 * A.nt + 1)}); A.oval and inp.write('*NODAL THICKNESS\n' + ''.join(f'{i},{t_:.4f}\n' for i, t_ in NT.items())); inp.write('*NSET, NSET=FIX\n' + ''.join(f'{i}\n' for i in fix) + '*BOUNDARY\nFIX,1,6\n')
# loads at the nose flange, the same as in fe.py
LD = json.loads((ROOT / 'analysis/nacelle/bearings/loads.json').read_text()); st = lambda u: np.array([u * math.cos(math.radians(L.tilt)), 0, L.zs - u * math.sin(math.radians(L.tilt))]); dn = st(1.) - st(0.); hub = st(-G['overhang_m'] * 1e3)
parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}; pm = lambda *k: sum(x for i, x in parts.items() if any(i.startswith(j) for j in k)) * 1e-3
heavy = [(m['kg'] / 1e3, m['station_m'] * 1e3) for m in LD['masses'] if 'blade' in m['name'] or 'hub' in m['name']][:2] + [(pm('rotor_', 'magnet', 'brake_disc'), E_.uc), (pm('main_shaft', 'mb', 'clamp', 'cone', 'front', 'rear_ret', 'nose'), (L.u_hub + L.u_bed) / 2), (pm('stator', 'slot_wedge', 'phase', 'caliper'), E_.uc)]
rad = np.linalg.norm(X - pe, axis=1); onf = {i for k_ in ('FL', 'FO') for e in s.el.get(k_, []) for i in e}; onf = np.array(sorted(onf)); nose = np.array(sorted({s.n(pt(th, b)) for th in np.linspace(0, 2 * math.pi, 2 * A.nt + 1)})) if A.inline else onf[rad[onf - 1] < R1 + 1]; stat = nose if A.ref else onf[np.abs(rad[onf - 1] - E_.st_pcd / 2) < 1]
up = np.array([0, 0, 1.]); yy = np.array([0, 1., 0]); st_t = 0 if A.ref else heavy[-1][0]
if A.ref:
    NMx = lambda *k_: [(NM[i][0] / 1e3, NM[i][1] * 1e3) for i in k_]; heavy = NMx('Blades', 'Hub_System', 'lss', 'nose', 'mb1', 'mb2', 'generator', 'brake'); dn = np.array([1., 0, 0]); st = lambda u: np.array([u, 0, 4875.])
for k_ in K.UNIT:
    f = {}
    def put(ids, F, M):
        for i, q_ in zip(ids, K.spread(X[ids - 1], F, M, pe)): f[i] = f.get(i, 0) + q_
    if k_ == 'weight':
        F, M = np.zeros(3), np.zeros(3)
        for m, u in (heavy if A.ref else heavy[:-1]): w_ = -m * g * up; F = F + w_; M = M + np.cross(st(u) - pe, w_)
        put(nose, F, M); M1 = np.linalg.norm(M)
        if st_t: w_ = -st_t * g * up; put(stat, w_, np.cross(st(E_.uc) - pe, w_))
    elif k_ == 'saddle':
        for i, q_ in zip(stat, K.saddle_load(X[stat - 1], dn, up)): f[i] = q_
    elif k_ == 'torque': put(stat, np.zeros(3), 1e10 * dn)
    else: put(nose, 1e6 * dn if k_ == 'thrust' else np.zeros(3), dict(thrust=np.zeros(3), tilt=1e10 * yy, yaw=1e10 * np.cross(dn, yy))[k_])
    inp.write('*STEP\n*STATIC\n*DLOAD, OP=NEW\n' + ''.join(f"{nm},GRAV,{g if k_ == 'weight' else 0},0,0,-1\n" for nm in s.el) + '*CLOAD, OP=NEW\n' + ''.join(f'{i},{j + 1},{q_[j]:.6g}\n' for i, q_ in f.items() for j in range(3) if q_[j]) + '*NODE FILE, OUTPUT=3D\nU\n*EL FILE, OUTPUT=3D\nS\n*END STEP\n')
inp.close(); t0 = time.time(); r = subprocess.run(['ccx', 'b'], cwd=W, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'), capture_output=True, text=True)
if 'ERROR' in r.stdout: print(r.stdout[-800:])
Xd, U, Sg, cur, inx = {}, [], [], None, False
for ln in open(W / 'b.frd'):
    if ln.startswith('    2C'): inx = True; continue
    if ln.startswith(' -3'): cur = None; inx = False; continue
    if inx and ln.startswith(' -1'): Xd[int(ln[3:13])] = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range(3)]; continue
    if ln.startswith(' -4'): cur = ln.split()[1]; (U if cur == 'DISP' else Sg if cur == 'STRESS' else []).append({}); continue
    if ln.startswith(' -1') and cur in ('DISP', 'STRESS'): (U if cur == 'DISP' else Sg)[-1][int(ln[3:13])] = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range(3 if cur == 'DISP' else 6)]
sb = np.array([elbow(t)[0] for t in np.linspace(0, 1, 201)]); sla = np.array([np.interp(t, _ts, _sl) for t in np.linspace(0, 1, 201)]) if False else np.interp(np.linspace(0, 1, 201), np.linspace(0, 1, 401), np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array([elbow(t)[0] for t in np.linspace(0, 1, 401)]), axis=0), axis=1))])
ids = np.array(sorted(Sg[0])); XX = np.array([Xd[i] for i in ids]); S5 = [np.array([q_[i] for i in ids]) for q_ in Sg]; U5 = [np.array([q_.get(i, [0.] * 3) for i in ids]) for q_ in U]
d2 = ((XX[:, None, :] - sb[None, ::4, :]) ** 2).sum(2); sl = sla[::4][d2.argmin(1)] / P.len; far = (sl > .06) & (sl < .955); rf = np.linalg.norm(XX - pe, axis=1); fc = np.abs((XX - pe) @ dn) < P.t_fl * .6; ring_n, ring_s = fc & (np.abs(rf - R1) < q(90)), fc & (np.abs(rf - E_.st_pcd / 2) < q(90))
cases = {}; wallmax = {}
for k_, c in K.combos(D).items():
    u, s_ = sum(a_ * b_ for a_, b_ in zip(c, U5)), sum(a_ * b_ for a_, b_ in zip(c, S5)); vm = K.vm(s_); j = np.where(far)[0][vm[far].argmax()]; _, u0, th, _ = K.rigid(XX[ring_n], u[ring_n]); o = dict(vm_max_MPa=round(float(vm[far].max()), 1), at=[round(float(q_)) for q_ in XX[j]], flange_drop_mm=round(-u0[2], 2), flange_tilt_mrad=round(-th[1] * 1e3, 2))
    if not A.ref: gm, wp = K.gap_move(XX[ring_n], u[ring_n], XX[ring_s], u[ring_s], dn, pe, [L.u_bed - E_.u0, L.u_bed - E_.u1], E_.r_so); f0, f1, ov = K.saddle(XX[ring_s], u[ring_s], U5[5][ring_s], dn, up); o.update(gap_change_mm=round(gm + ov, 2), of_it_oval_mm=round(ov, 2), stator_circle_saddle_bare_mm=round(f0, 2), with_frame_mm=round(f1, 2))
    cases[k_] = o
worst = max((k_ for k_ in cases if k_.startswith('gust')), key=lambda k_: cases[k_]['vm_max_MPa']); mat = 'S355' if A.ref else 'GJS'; dm = K.fatigue(S5, far, mat, max(tw)); fi = np.where(far)[0][dm.argmax()]
beam = lambda c: max(abs(c[0] * M1 - c[2] * 1e10), 1) / (math.pi * rm(elbow_t(.9 * P.len)) ** 2 * wall(P.len))
rec = dict(model='shell', oval=A.oval, reference=A.ref, note=A.note, wall_mm=[round(x) for x in tw], rings=A.rings, web=A.web, nt=A.nt, nodes=len(X), elbow_mass_t=round(float(mass), 1), beam_stress_dead_MPa=round(beam(K.combos(D)['dead'])), beam_stress_gust_MPa=round(beam(K.combos(D)[worst])), worst_gust=worst, dead=cases['dead'], rated=cases['rated'], gust=cases[worst], fatigue_damage_25y=float(f'{dm.max():.3g}'), fatigue_at=[round(float(q_)) for q_ in XX[fi]], fatigue_curve=K.curve(mat, max(tw))[5], s=round(time.time() - t0)); print(json.dumps(rec))
if A.save: (HERE / 'shell_runs.jsonl').open('a').write(json.dumps(rec) + '\n')
