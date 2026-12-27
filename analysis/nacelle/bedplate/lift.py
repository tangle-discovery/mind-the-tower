#!/usr/bin/env python
"""The bedplate on the hook: the whole head is lifted at two tail lugs on the wall beside the door and two on the hub. Shells, linear, CalculiX, about a minute.
  python analysis/nacelle/bedplate/lift.py [--nt 72] [--save]     adds a line to lift_runs.jsonl with --save
Pull of each lug 244 t (calculated by the lead from 1,087 t with its centre 5.5 m upwind) times 1.3 for the swing, on a line over x 2550, y 1550, spread over the pad (700 x 740 mm). Everything that hangs is multiplied by 1.3 too: the casting itself, the yaw ring with its drives and brakes at the foot, frame, floor, converter, transformer, cooler and cover at the four side pads. The nose flange is held; what comes out there is what the generator side has to give. Left out: the thicker iron of the pad, the door, the stiffness of the yaw ring (all three on the safe side but the door)."""
import sys, os, json, math, subprocess, argparse, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path[:0] = [str(HERE), str(ROOT / 'cad/nacelle')]
ap = argparse.ArgumentParser(); ap.add_argument('--nt', type=int, default=72); ap.add_argument('--ns', type=int, default=48); ap.add_argument('--save', action='store_true'); A = ap.parse_args()
import common as K; from layout import P, v, elbow, Y as YB
g, DYN, LUG, YIELD = 9810., 1.3, 244., 220.; W = Path(os.environ.get('WORK', '/tmp/elbow')) / f'lift_{A.nt}_{A.ns}'; W.mkdir(parents=True, exist_ok=True); Yv, UP = np.array([0, 1., 0]), np.array([0, 0, 1.]); t0 = time.time()
C = lambda q: elbow(q)[0]; wall = lambda q: float(np.interp(q, [.1, .5, .9], v('bed_wall'))); rad = lambda q: P.r0 * (1 - (3 * q * q - 2 * q ** 3)) + P.r1 * (3 * q * q - 2 * q ** 3) - wall(q) / 2
def frame(q): e = 1e-5; d = C(min(q + e, 1)) - C(max(q - e, 0)); d /= np.linalg.norm(d); return C(q), d, np.cross(Yv, d)
def pt(q, th, off=0.): p, d, n = frame(q); return p + (rad(q) + off) * (math.cos(th) * n + math.sin(th) * Yv)
qs = np.linspace(0, 1, 2001); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff([C(q) for q in qs], axis=0), axis=1))]; key, X, el, T = {}, [], {}, {}
def nid(p):
    k = tuple(np.round(p, 2))
    if k not in key: key[k] = len(X) + 1; X.append(p)
    return key[k]
def quad(name, t, f, us, vs): T[name] = t; m = lambda a: np.sort(np.r_[a, (a[1:] + a[:-1]) / 2]); U, V = m(np.asarray(us, float)), m(np.asarray(vs, float)); N = [[nid(f(u, w)) for w in V] for u in U]; el[name] = [[N[i][j], N[i + 2][j], N[i + 2][j + 2], N[i][j + 2], N[i + 1][j], N[i + 2][j + 1], N[i + 1][j + 2], N[i][j + 1]] for i in range(0, len(U) - 2, 2) for j in range(0, len(V) - 2, 2)]
TH = np.linspace(0, 2 * math.pi, A.nt + 1); row = np.interp(np.linspace(0, arc[-1], A.ns + 1), arc, qs); row[0], row[-1] = 0, 1
for i in range(A.ns): quad(f'S{i}', wall((row[i] + row[i + 1]) / 2), pt, row[i:i + 2], TH)
tw, rw, aw = v('bed_web'); qw = row[int(round(aw * A.ns))]; quad('WEB', tw, lambda d, th: pt(qw, th, -d), np.linspace(0, rad(qw) - rw, 6), TH); quad('F', 175., lambda d, th: pt(1., th, -d), np.linspace(0, rad(1.) - v('nose_flange_id') / 2, 4), TH); quad('B', P.t_base, lambda d, th: pt(0., th, d), [YB.r_lip - rad(0), (YB.r_ii + YB.r_io) / 2 - rad(0), 0], TH); quad('BO', P.t_base, lambda d, th: pt(0., th, d), [0, P.t_base * 1.5], TH)
Xa = np.array(X); on = np.array(sorted({n for k, e in el.items() if k[0] == 'S' for q in e for n in q})) - 1; F = np.zeros((len(Xa), 3)); az = np.degrees(np.arctan2(Xa[:, 1], Xa[:, 0]))
def put(ids, f, p): F[ids] += K.spread(Xa[ids], np.asarray(f, float), np.zeros(3), np.asarray(p, float))
tot = np.zeros(4)
for s in (1, -1): ids = on[(np.abs(az[on] - s * 31.29) < 7.2) & (Xa[on, 2] > 1240) & (Xa[on, 2] < 2060)]; put(ids, LUG * DYN * g * UP, (2550, s * 1550, 2330)); npad = len(ids)
R = {r['key']: r for r in json.loads((HERE.parent / 'masses.json').read_text())['rows']}; back = [R[k] for k in ('platform', 'transformer', 'converter', 'hvac', 'cover')]; tb = sum(r['ours_t'] for r in back)
hang = [[R['yaw']['ours_t'], 0, 0, 200, 'foot'], [round(tb, 1), round(sum(r['ours_t'] * r['ours_x_m'] for r in back) / tb * 1e3), 0, 3000, 'pads']]     # tonnes, millimetres; height of the rear group taken as 3 m (assumed, moves nothing: the pull is straight down)
for t, x, y, z, where in hang:
    ids = np.array([n - 1 for n in {n for e in el['BO'] for n in e}]) if where == 'foot' else on[(np.abs(Xa[on, 2] - 900) < 330) & ((np.abs(Xa[on, 0] - 1500) < 330) | (np.abs(Xa[on, 0] + 1070) < 330))]; put(ids, -t * DYN * g * UP, (x, y, z))
fix = sorted({nid(pt(1., th)) for th in np.linspace(0, 2 * math.pi, 2 * A.nt + 1)})
with open(W / 'b.inp', 'w') as f:
    f.write('*NODE\n' + ''.join(f'{i + 1},{p[0]:.4f},{p[1]:.4f},{p[2]:.4f}\n' for i, p in enumerate(X)) + '*MATERIAL, NAME=M\n*ELASTIC\n169e3,.275\n*DENSITY\n7.1e-9\n'); k = 0
    for nm, e in el.items(): f.write(f'*ELEMENT, TYPE=S8R, ELSET={nm}\n' + ''.join(f"{k + i + 1},{','.join(map(str, q))}\n" for i, q in enumerate(e)) + f'*SHELL SECTION, ELSET={nm}, MATERIAL=M\n{T[nm]:.6g}\n'); k += len(e)
    f.write('*NSET, NSET=FIX\n' + ''.join(f'{i}\n' for i in fix) + '*BOUNDARY\nFIX,1,6\n*STEP\n*STATIC\n*DLOAD\n' + ''.join(f'{nm},GRAV,{g * DYN},0,0,-1\n' for nm in el) + '*CLOAD\n' + ''.join(f'{i + 1},{j + 1},{F[i, j]:.6g}\n' for i in range(len(F)) for j in range(3) if F[i, j]) + '*NODE FILE, OUTPUT=3D\nU\n*EL FILE, OUTPUT=3D\nS\n*END STEP\n')
r = subprocess.run(['ccx', 'b'], cwd=W, env=dict(os.environ, OMP_NUM_THREADS='1'), capture_output=True, text=True)
if 'Job finished' not in r.stdout: raise SystemExit(r.stdout[-800:])
Xd, S, U, cur, inx = {}, {}, {}, None, False
for ln in open(W / 'b.frd'):
    if ln.startswith('    2C'): inx = True; continue
    if ln.startswith(' -3'): cur, inx = None, False; continue
    if ln.startswith(' -4'): cur = {'DISP': U, 'STRESS': S}.get(ln.split()[1]); continue
    if ln.startswith(' -1') and (inx or cur is not None):
        w = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range((len(ln.rstrip()) - 13) // 12)]
        if inx: Xd[int(ln[3:13])] = w[:3]
        elif cur is not None: cur[int(ln[3:13])] = w[:6]
(W / 'b.frd').unlink(); ids = np.array(sorted(S)); XX = np.array([Xd[i] for i in ids]); vm = K.vm(np.array([S[i] for i in ids])); u = np.array([U[i][:3] for i in ids]); a_ = np.degrees(np.arctan2(XX[:, 1], XX[:, 0])); far = XX[:, 0] > -4300; pad = far & (np.abs(np.abs(a_) - 31.29) < 11) & (XX[:, 2] > 1000) & (XX[:, 2] < 2400)
j, i = np.where(pad)[0][vm[pad].argmax()], np.where(far)[0][vm[far].argmax()]; rec = dict(model='shell, nose held', nt=A.nt, ns=A.ns, nodes=len(X), pull_each_t=LUG, swing=DYN, pad_nodes=npad, hang=hang, at_the_pad_MPa=round(float(vm[pad].max()), 1), pad_at=[round(x) for x in XX[j]], highest_MPa=round(float(vm[far].max()), 1), highest_at=[round(x) for x in XX[i]], yield_MPa=YIELD, times_under_yield=round(YIELD / float(vm[far].max()), 2), lug_moves_mm=round(float(u[pad][:, 2].max()), 2), seconds=round(time.time() - t0))
print(json.dumps(rec)); (HERE / 'lift_runs.jsonl').open('a').write(json.dumps(rec) + '\n') if A.save else None
