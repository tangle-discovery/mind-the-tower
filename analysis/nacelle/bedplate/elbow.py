#!/usr/bin/env python
"""The published bedplate elbow under dead weight, and what keeps it round.
  python analysis/nacelle/bedplate/elbow.py --case published            one case, adds a line to elbow_runs.jsonl with --save
  python analysis/nacelle/bedplate/elbow.py --case check                a plain 90 degree pipe bend against the elbow equations of ORNL/Sub-2913/7
Cases: published, disc_nose, discs1, discs3, discs7, rings3, rings7, round (36 weightless discs: the section may turn and warp but cannot go oval), ours, check.
Shape of the published elbow, as WISDEM builds it (wisdem/drivetrainse/layout.py): centre line a quarter ellipse, 5 m by 4.875 m (report page 28);
diameter at angle a: sqrt((6.5 cos a)^2 + (2.2 sin a)^2). Wall 50 mm. Steel of the data file: E 205 GPa, 7850 kg/m3, yield 485 MPa.
Foot held all round, nose flange a 100 mm ring (assumed, the report draws none). 8 node shells, linear, CalculiX."""
import sys, os, json, math, subprocess, argparse, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
ap = argparse.ArgumentParser(); ap.add_argument('--case', default='published'); ap.add_argument('--nt', type=int, default=48); ap.add_argument('--ns', type=int, default=36); ap.add_argument('--wall', type=float, default=50); ap.add_argument('--h', type=float, default=.1); ap.add_argument('--save', action='store_true'); ap.add_argument('--scale', type=float, default=1., help='ours: multiply the drawn wall'); ap.add_argument('--thin', type=float, default=0., help='ours: one wall all over, mm'); ap.add_argument('--flange', action='store_true', help='published: the 3.9 t flange of table 5-1, page 26'); ap.add_argument('--foot', default='rigid', choices=['rigid', 'tower', 'yaw', 'own'], help='what the foot stands on'); ap.add_argument('--web', default='', help='bulkheads, place:thickness:hole radius, place from 0 at the foot to 1 at the nose along the arc, e.g. .6:80:600,.3:60:900'); ap.add_argument('--walls', default='', help='ours: foot,middle,nose wall in mm instead of the drawn one'); ap.add_argument('--grid', default='', help='write the mid surface and its movement for every unit load to this npz'); A = ap.parse_args()
sys.path[:0] = [str(HERE), str(ROOT / 'cad/nacelle')]; import common as K
WORK = Path(os.environ.get('WORK', '/tmp/elbow')) / f'{A.case}_{A.nt}_{A.ns}_{A.wall:g}_{A.h:g}_{A.scale:g}_{A.thin:g}_{int(A.flange)}{A.foot}{(A.web + A.walls).replace(chr(58), chr(45)).replace(chr(44), chr(95))}'; WORK.mkdir(parents=True, exist_ok=True); g = 9810.
Y = np.array([0, 1., 0]); UP = np.array([0, 0, 1.])
E0, NU, RHO, YIELD, LIMIT = 205e3, .3, 7.85e-9, 485., 200.
CHECK, OURS = A.case == 'check', A.case == 'ours'

# ---- shape: centre line C(q), radius of the middle of the wall, wall; q runs 0 at the foot to 1 at the nose
if CHECK:                                       # bend of R/r = 3 between straight legs six radii long
    r0 = 1000.; Rb = 3 * r0; t0 = A.h * r0 * r0 / Rb; leg = 6 * r0; Ltot = 2 * leg + Rb * math.pi / 2
    def C(q):
        s = q * Ltot
        if s < leg: return np.array([0, 0, s])
        if s > Ltot - leg: return np.array([-Rb - (s - Ltot + leg), 0, leg + Rb])
        a = (s - leg) / Rb; return np.array([-Rb * (1 - math.cos(a)), 0, leg + Rb * math.sin(a)])
    rad = lambda q: r0; wall = lambda q: t0
elif OURS:                                      # our casting without door, flanges and foot fillet
    from layout import P, S, v, elbow, elbow_t, elbow_r, bed_wall; E0, NU, RHO, YIELD, LIMIT = 169e3, .275, 7.1e-9, 220., 200.
    C = lambda q: elbow(q)[0]; wall = lambda q: (A.thin or float(np.interp(q, [.1, .5, .9], [float(x) for x in A.walls.split(',')] if A.walls else v('bed_wall'))) * A.scale) * S; rad = lambda q: P.r0 * (1 - (3 * q * q - 2 * q ** 3)) + P.r1 * (3 * q * q - 2 * q ** 3) - wall(q) / 2
else:
    LX, HZ, DT, DN = 5000., 4875., 6500., 2200.
    C = lambda q: np.array([LX * math.cos(q * math.pi / 2) - LX, 0, HZ * math.sin(q * math.pi / 2)]); rad = lambda q: math.hypot(DT * math.cos(q * math.pi / 2), DN * math.sin(q * math.pi / 2)) / 2 - A.wall / 2; wall = lambda q: A.wall
def frame(q):
    e = 1e-5; a, b = max(q - e, 0), min(q + e, 1); d = C(b) - C(a); d = d / np.linalg.norm(d); return C(q), d, np.cross(Y, d)      # centre, along, outward (away from the centre of the bend)
def pt(q, th, off=0.): p, d, n = frame(q); r = rad(q) + off; return p + r * (math.cos(th) * n + math.sin(th) * Y)
qs = np.linspace(0, 1, 2001); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff([C(q) for q in qs], axis=0), axis=1))]; LEN = arc[-1]
def bend_radius(q):
    e = 2e-3; q = min(max(q, e), 1 - e); a, b, c = C(q - e), C(q), C(q + e); d1, d2 = (c - a) / (2 * e), (c - 2 * b + a) / e ** 2; k = np.linalg.norm(np.cross(d1, d2)); return np.linalg.norm(d1) ** 3 / max(k, 1e-9)


class Mesh:
    def __init__(s): s.key, s.X, s.el, s.t, s.rho = {}, [], {}, {}, {}
    def n(s, p):
        k = tuple(np.round(p, 2))
        if k not in s.key: s.key[k] = len(s.X) + 1; s.X.append(p)
        return s.key[k]
    def quad(s, name, t, f, us, vs, rho=RHO):
        s.t[name], s.rho[name] = t, rho; m = lambda a: np.sort(np.r_[a, (a[1:] + a[:-1]) / 2]); U, V = m(np.asarray(us, float)), m(np.asarray(vs, float)); N = [[s.n(f(u, w)) for w in V] for u in U]
        s.el[name] = [[N[i][j], N[i + 2][j], N[i + 2][j + 2], N[i][j + 2], N[i + 1][j], N[i + 2][j + 1], N[i + 1][j + 2], N[i][j + 1]] for i in range(0, len(U) - 2, 2) for j in range(0, len(V) - 2, 2)]


NM = json.loads((ROOT / 'reference/iea15.json').read_text())['nacelle_masses']; NM_YAW = NM['yaw'][0] / 1e3
m = Mesh(); m.steel = set(); TH = np.linspace(0, 2 * math.pi, A.nt + 1); row = np.interp(np.linspace(0, LEN, A.ns + 1), arc, qs); row[0], row[-1] = 0, 1
if CHECK: nl = max(A.ns // 3, 6); row = np.r_[np.linspace(0, leg, nl + 1)[:-1], np.linspace(leg, Ltot - leg, A.ns + 1), np.linspace(Ltot - leg, Ltot, nl + 1)[1:]] / Ltot
for i in range(len(row) - 1): m.quad(f'S{i}', wall((row[i] + row[i + 1]) / 2), pt, row[i:i + 2], TH)
stiff = {'discs1': [.5], 'discs3': [.25, .5, .75], 'discs7': [i / 8 for i in range(1, 8)], 'rings3': [.25, .5, .75], 'rings7': [i / 8 for i in range(1, 8)], 'round': list(range(1, A.ns))}.get(A.case, []); added = 0.
stiff = [row[int(round(x * A.ns))] if x < 1 else row[x] for x in stiff]
if A.flange:                                    # 291 mm deep, 273 mm long, centre 4.593 m from the tower axis: worked back from its mass and inertia in table 5-1 by the skeptic, faults/scripts/elbow_ends.py
    qf = row[int(round(np.interp(math.acos(1 - 4.593 / 5) * 2 / math.pi, qs, arc / LEN) * A.ns))]; m.quad('G', 273., lambda d, th: pt(qf, th, -d), np.linspace(0, 291, 4), TH); added += math.pi * (rad(qf) ** 2 - (rad(qf) - 291) ** 2) * 273 * RHO
for k, q in enumerate(stiff):
    deep = 350. if A.case.startswith('rings') else rad(q) * .95; tk, rho = (20., 0.) if A.case == 'round' else (50., RHO); m.quad(f'D{k}', tk, lambda d, th, q=q: pt(q, th, -d), np.linspace(0, deep, 4), TH, rho); added += math.pi * (rad(q) ** 2 - (rad(q) - deep) ** 2) * tk * rho
tf = 175. * (S if OURS else 1) if OURS else t0 * 4 if CHECK else 100.; ends = [1.] + ([0.] if CHECK else [])
for q in ends: deep = rad(q) * .95 if A.case in ('disc_nose', 'round') or CHECK else (rad(q) - v('nose_flange_id') / 2 * S) if OURS else rad(q) - 950.; m.quad(f'F{int(q)}', tf, lambda d, th, q=q: pt(q, th, -d), np.linspace(0, deep, 4), TH)
for k, w_ in enumerate(A.web.split(',') if A.web else []):
    a, b, c_ = map(float, w_.split(':')); qw = row[int(round(a * A.ns))]; m.quad(f'W{k}', b * (S if OURS else 1), lambda d, th: pt(qw, th, -d), np.linspace(0, rad(qw) - c_ * (S if OURS else 1), 6), TH); added += math.pi * (rad(qw) ** 2 - c_ ** 2) * b * RHO
# what the foot stands on. rigid: rock. tower: 13 m of the reference tower, 24 mm wall, with the foot ring of figure 5-3 (about 200 x 350 mm), and the nose tube of table 5-2 on the mouth.
# yaw: the same with a ring of the published 28.2 t of yaw system between. own: our foot flange, inner ring, two ball rows as crossed cones of the same stiffness, outer ring, brake disc and tower ring, 13 m of our tower
C0, R0 = C(0.), rad(0.); at_ = lambda r_, z, th: pt(0., th, r_ - R0) + np.array([0, 0, z]); low = lambda th: pt(0., th); steel = lambda nm, *a: (m.quad(nm, *a, rho=7.85e-9), m.steel.add(nm)); m.steel = set(); dn = frame(1.)[1]
if A.foot in ('tower', 'yaw'):
    H_ = 300. if A.foot == 'yaw' else 0.
    if H_: steel('K', 200., lambda z, th: at_(R0, -z, th), np.linspace(0, H_, 3), TH); steel('Y', 330., lambda d, th: at_(R0 - d, 0, th), np.linspace(0, NM_YAW / 7.85e-9 / 330 / (2 * math.pi * (R0 - 280)), 4), TH)
    steel('T', 24., lambda z, th: at_(R0, -H_ - z, th), np.linspace(0, 13000, 27), TH); steel('R', 350., lambda d, th: at_(R0 - d, -H_, th), np.linspace(0, 200, 3), TH); steel('N', 100., lambda u, th: pt(1., th) + u * dn, np.linspace(0, 2200, 8), TH); low = lambda th: at_(R0, -H_ - 13000, th)
if A.foot == 'own':
    from layout import Y as YB; rk, ro_, rt_ = (YB.r_ii + YB.r_io) / 2, (YB.r_oi + YB.d_gear / 2 - 1.25 * YB.mod) / 2, YB.r_tow - 12 * S; tk = YB.h; zk = -P.t_base / 2; a_, b_ = .30 * tk, .72 * tk; z_ = [0, a_, b_, tk]; ss = 36. * YB.ball / 120        # cone wall: a ball of 120 mm gives about 0.25 mm at 700 kN (Hertz, both sides), 138 in a row, so 2.1e4 N/mm for each mm of circle; over 358 mm of steel that is 36 mm
    m.quad('B', P.t_base, lambda d, th: at_(d, 0, th), [YB.r_lip, rk, R0], TH); m.quad('BO', P.t_base, lambda d, th: at_(d, 0, th), [R0, R0 + P.t_base * 1.5], TH)
    steel('KI', YB.r_io - YB.r_ii, lambda z, th: at_(rk, -z, th), [0, tk - b_, tk - a_, tk], TH); steel('KO', 2 * (ro_ - YB.r_oi), lambda z, th: at_(ro_, -z, th), [0, tk - b_, tk - a_, tk], TH)
    for nm, (u, w) in dict(X1=(tk - b_, tk - a_), X2=(tk - a_, tk - b_)).items(): steel(nm, ss, lambda s_, th, u=u, w=w: at_(rk + (ro_ - rk) * s_, -(u + (w - u) * s_), th), [0, .5, 1], TH)
    steel('R', 185. * S, lambda d, th: at_(d, -tk, th), [YB.r_tow - 318 * S, ro_, rt_], TH); steel('T', 40. * S, lambda z, th: at_(rt_, -tk - z, th), np.linspace(0, 13000 * S, 27), TH); steel('N', (P.r1 - 1225 * S) * .4, lambda u, th: at_n(u, th), np.linspace(0, 2000 * S, 7), TH) if False else None
    low = lambda th: at_(rt_, -tk - 13000 * S, th)
X = np.array(m.X); fix = sorted({m.n(low(th)) for th in np.linspace(0, 2 * math.pi, 2 * A.nt + 1)}); end = np.array(sorted({m.n(pt(1., th)) for th in np.linspace(0, 2 * math.pi, 2 * A.nt + 1)})); pe, de, ne = frame(1.)
tube = 2 * math.pi * np.trapezoid([rad(q) * wall(q) for q in qs], arc) * RHO

# ---- loads: what hangs on the nose, from the mass table of the reference (tabular file, 2020 onwards), each at its own place
HANG = ('Blades', 'Hub_System', 'lss', 'nose', 'mb1', 'mb2', 'generator', 'brake')
if OURS:
    import csv; st = lambda u: np.array([u * math.cos(math.radians(6)), 0, 4349.46 * S - u * math.sin(math.radians(6))]); ld = K.LD['masses']; W_ = [(x['kg'] / 1e3, st(x['station_m'] * 1e3)) for x in ld]; pm = lambda *k: sum(float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv')) if any(p['id'].startswith(j) for j in k)) / 1e3
    from layout import E_; W_ += [(pm('stator', 'slot_wedge', 'phase', 'caliper'), st(E_.uc)), (pm('nose', 'mb1_inner', 'mb2_inner', 'cone', 'clamp'), st(E_.uc))]
else: W_ = [(NM[i][0] / 1e3, np.array(NM[i][1:]) * 1e3) for i in HANG]
F, M = np.zeros(3), np.zeros(3)
for kg, at in W_: w = -kg * g * UP; F = F + w; M = M + np.cross(at - pe, w)
cases = {'check': [('bend', np.zeros(3), 1e9 * Y, 0)]}.get(A.case) or [('weight', F, M, g), ('thrust', -1e6 * de, np.zeros(3), 0), ('tilt', np.zeros(3), 1e10 * Y, 0), ('yaw', np.zeros(3), 1e10 * np.cross(-de, Y), 0), ('torque', np.zeros(3), -1e10 * de, 0)]
with open(WORK / 'b.inp', 'w') as f:
    f.write('*NODE, NSET=ALL\n' + ''.join(f'{i + 1},{p[0]:.4f},{p[1]:.4f},{p[2]:.4f}\n' for i, p in enumerate(X))); k = 0
    for q in sorted(set(m.rho.values())): f.write(f'*MATERIAL, NAME=M{int(q > 0)}\n*ELASTIC\n{E0},{NU}\n*DENSITY\n{max(q, 1e-15)}\n')
    f.write(f'*MATERIAL, NAME=ST\n*ELASTIC\n205e3,.3\n*DENSITY\n7.85e-9\n')
    for nm, el in m.el.items(): f.write(f'*ELEMENT, TYPE=S8R, ELSET={nm}\n' + ''.join(f"{k + i + 1},{','.join(map(str, e))}\n" for i, e in enumerate(el)) + f'*SHELL SECTION, ELSET={nm}, MATERIAL={'ST' if nm in m.steel else 'M%d' % (m.rho[nm] > 0)}\n{m.t[nm]:.6g}\n'); k += len(el)
    f.write('*NSET, NSET=FIX\n' + ''.join(f'{i}\n' for i in fix) + '*BOUNDARY\nFIX,1,6\n')
    for nm_, F_, M_, gr in cases:
        q = K.spread(X[end - 1], F_, M_, pe); f.write('*STEP\n*STATIC\n*DLOAD, OP=NEW\n' + ''.join(f'{nm},GRAV,{gr},0,0,-1\n' for nm in m.el) + '*CLOAD, OP=NEW\n' + ''.join(f'{i},{j + 1},{q[a, j]:.6g}\n' for a, i in enumerate(end) for j in range(3)) + '*NODE FILE, OUTPUT=3D\nU\n*EL FILE, OUTPUT=3D\nS\n*END STEP\n')
t_ = time.time(); run = subprocess.run(['ccx', 'b'], cwd=WORK, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'), capture_output=True, text=True)
if 'Job finished' not in run.stdout: raise SystemExit('elbow: CalculiX stopped\n' + run.stdout[-800:])
Xd, U, Sg, cur, inx = {}, [], [], None, False
for ln in open(WORK / 'b.frd'):
    if ln.startswith('    2C'): inx = True; continue
    if ln.startswith(' -3'): cur = None; inx = False; continue
    if ln.startswith(' -4'): cur = {'DISP': U, 'STRESS': Sg}.get(ln.split()[1]); cur is not None and cur.append({}); continue
    if ln.startswith(' -1'):
        if inx: Xd[int(ln[3:13])] = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range(3)]
        elif cur is not None: cur[-1][int(ln[3:13])] = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range((len(ln.rstrip()) - 13) // 12)]
(WORK / 'b.frd').unlink(); ids = np.array(sorted(Sg[0])); XX = np.array([Xd[i] for i in ids]); S5 = [np.array([q[i][:6] for i in ids]) for q in Sg]; U5 = [np.array([q.get(i, [0.] * 3)[:3] for i in ids]) for q in U]
from scipy.spatial import cKDTree
cq = np.linspace(0, 1, 1001); q_of = cq[cKDTree(np.array([C(q) for q in cq])).query(XX)[1]]; fr = [frame(q) for q in cq]
# only the tube: nodes on the wall, away from flange and foot by half a wall
rr = np.array([math.hypot((x - fr[int(round(q * 1000))][0]) @ fr[int(round(q * 1000))][2], x[1]) for x, q in zip(XX, q_of)]); on = np.abs(rr - np.array([rad(q) for q in q_of])) < np.array([wall(q) for q in q_of]) * .6; keep = on & (q_of > .02) & (q_of < .97)
if CHECK: keep = on & (q_of > leg / Ltot) & (q_of < 1 - leg / Ltot)
vm = lambda c: K.vm(sum(a * s for a, s in zip(c, S5))); rec = dict(case=A.case, flange=A.flange, foot=A.foot, web=A.web, wall_mm=A.wall if not OURS else [round(wall(q)) for q in (.1, .5, .9)], nt=A.nt, ns=A.ns, nodes=len(X), tube_mass_t=round(tube, 2), stiffener_mass_t=round(added, 2))
if CHECK:
    I = math.pi * r0 ** 3 * t0; th0, th1 = (K.rigid(X_[0], X_[1])[2] for X_ in ((XX[np.abs(q_of - z) < 2e-3], U5[0][np.abs(q_of - z) < 2e-3]) for z in (leg / Ltot, 1 - leg / Ltot))); k = (th1 - th0)[1] / (1e9 * Rb * math.pi / 2 / (E0 * I)); s = S5[0]; T = K.ten(s); w = np.linalg.eigvalsh(T); tresca = np.maximum(np.maximum(w[:, 2], 0) - np.minimum(w[:, 0], 0), 0)
    nom = 1e9 / (math.pi * r0 ** 2 * t0); rec.update(h=A.h, flexibility_factor=round(float(k), 2), ornl_1p30_over_h=round(1.3 / A.h, 2), von_karman_1p65_over_h=round(1.65 / A.h, 2), stress_factor=round(float(tresca[keep].max() / nom), 2), ornl_1p95_over_h23=round(1.95 / A.h ** (2 / 3), 2), clark_reissner_1p8_over_h23=round(1.8 / A.h ** (2 / 3), 2))
else:
    dead = vm([1, 0, 0, 0, 0]); inside = (~on) & (q_of > .05) & (q_of < .97) & (np.array([p[2] for p in XX]) > C(0)[2] + 200) if A.web else None; j = np.where(keep)[0][dead[keep].argmax()]; mid = cKDTree(XX).query_ball_point(X, max(wall(q) for q in (0, .5, 1)) * .51); Um = np.array([U5[0][i].mean(0) for i in mid])
    def oval(q):       # change of the height and of the width of one section, mm
        a = [Um[m.n(pt(q, th)) - 1] for th in (0, math.pi, math.pi / 2, 3 * math.pi / 2)]; _, _, n = frame(q); return float((a[0] - a[1]) @ n), float((a[2] - a[3]) @ Y)
    ov = [oval(q) for q in row]; w = int(np.argmax([abs(a) for a, _ in ov])); _, u0, turn, _ = K.rigid(X[end - 1], Um[end - 1]); Mq = lambda q: np.linalg.norm((M + np.cross(pe - C(q), F))[1] + (-tube * g * np.array([1., 0, 0]))[1]); gust = {n: c[:5] for n, c in K.combos(json.loads((ROOT / 'build/derived.json').read_text())).items() if n.startswith('gust')}; wg = max(gust, key=lambda n: vm(gust[n])[keep].max())
    lineq = np.linspace(.02, .97, 39); shell_line = [float(dead[keep & (np.abs(q_of - q) < max(.02, .6 / A.ns))].max()) for q in lineq]
    def beam(q):       # bending of everything beyond the section, straight beam: M / (pi r^2 t) + N / A
        p, d, n = frame(q); o = qs >= q; dm = 2 * math.pi * np.array([rad(x) * wall(x) for x in qs[o]]) * RHO; ps = np.array([C(x) for x in qs[o]]); sa = arc[o]; w_ = np.trapezoid(dm, sa) * g if o.sum() > 1 else 0; mm = (np.trapezoid(dm * (p[0] - ps[:, 0]), sa) * g if o.sum() > 1 else 0); My = abs(sum(kg * g * (p[0] - at[0]) for kg, at in W_) + mm); N = abs(F[2] - w_) * abs(d[2]); V = abs(F[2] - w_) * abs(d[0]); r, t = rad(q), wall(q); a_, tau = My / (math.pi * r * r * t) + N / (2 * math.pi * r * t), V / (math.pi * r * t); return a_, math.hypot(a_, math.sqrt(3) * 0), tau, My
    hq = lambda q: wall(q) * bend_radius(q) / rad(q) ** 2; dm = K.fatigue(S5, keep, 'GJS' if OURS else 'S355', wall(.5)); fi = np.where(keep)[0][dm.argmax()]; q_pk = float(q_of[j])
    rec.update(hanging_mass_t=round(sum(k for k, _ in W_), 1), moment_at_flange_MNm=round(abs(M[1]) / 1e9, 2), dead_peak_MPa=round(float(dead[j]), 1), dead_peak_at=round(q_pk, 3), beam_there_MPa=round(beam(q_pk)[0], 1), beam_max_MPa=round(max(beam(q)[0] for q in lineq), 1), h_there=round(hq(q_pk), 4), clark_reissner_there_MPa=round(beam(q_pk)[0] * 1.8 / hq(q_pk) ** (2 / 3), 0), with_two_flanges_MPa=round(beam(q_pk)[0] * 1.8 / hq(q_pk) ** (1 / 3), 0),
               height_change_mm=round(ov[w][0], 2), width_change_mm=round(ov[w][1], 2), most_oval_at=round(float(row[w]), 3), diameter_there_mm=round(2 * rad(row[w]) + wall(row[w])), flange_drop_mm=round(-u0[2], 2), flange_tilt_mrad=round(-turn[1] * 1e3, 2), gust=wg, gust_peak_MPa=round(float(vm(gust[wg])[keep].max()), 1), fatigue_sum_25y=float(f'{dm.max():.3g}'), fatigue_at=round(float(q_of[fi]), 3))
    if A.web: rec['web_gust_peak_MPa'] = round(float(vm(gust[wg])[inside].max()), 1); rec['web_fatigue_25y'] = float(f"{K.fatigue(S5, inside, 'GJS' if OURS else 'S355', wall(.5)).max():.3g}")
    if A.case in ('published', 'round', 'ours'): rec['along'] = dict(q=[round(float(q), 3) for q in lineq], shell=[round(x) for x in shell_line], beam=[round(beam(q)[0]) for q in lineq], long_bend=[round(beam(q)[0] * max(1, 1.8 / hq(q) ** (2 / 3))) for q in lineq], two_flanges=[round(beam(q)[0] * max(1, 1.8 / hq(q) ** (1 / 3))) for q in lineq])
    if A.grid:
        P_ = np.array([[pt(q, th) for th in TH[:A.nt // 2 + 1]] for q in row]); i_ = np.array([[m.n(p) - 1 for p in r_] for r_ in P_]); near = [[[k_ for k_ in mid[i] if on[k_]] for i in r_] for r_ in i_]
        grid = lambda a: np.array([[a[k_].mean(0) for k_ in r_] for r_ in near]); top = lambda a: np.array([[a[k_].max() for k_ in r_] for r_ in near]); rated = K.combos(json.loads((ROOT / 'build/derived.json').read_text()))['rated'][:5]
        np.savez(A.grid, move=np.array([grid(u) for u in U5]), dead=top(dead), rated=top(vm(rated)), centre=np.array([C(q) for q in row]), out=np.array([frame(q)[2] for q in row]), radius=np.array([rad(q) for q in row]), wall=np.array([wall(q) for q in row]), rec=json.dumps(rec))
    np.savez(WORK / 'r.npz', XX=XX, dead=dead, keep=keep, q=q_of)
rec['s'] = round(time.time() - t_); print(json.dumps(rec))
if A.save: (HERE / 'elbow_runs.jsonl').open('a').write(json.dumps(rec) + '\n')
