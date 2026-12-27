#!/usr/bin/env python
"""Bedplate casting under the rotor: 10 node tetrahedra in CalculiX.
  python analysis/nacelle/bedplate/fe.py [--h 200] [--foot own|rigid] [--threads 2] [--tag x]
Reads build/derived.json, the bearing load file and the CAD. Solves six unit loads; every load case, the fatigue sum and the movement at the air gap are sums of those. Adds a line to solid_runs.jsonl.
--foot own (as given): the casting stands on its slewing ring, disc, tower ring and 4 m of tower, all solid, welded together where the machine is bolted; the two ball rows are a soft layer. --foot rigid: the yaw ring face is held. The rotor, shaft and stator act on the nose flange as forces spread over the two bolt circles."""
import sys, json, math, subprocess, argparse, csv, time, os
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
ap = argparse.ArgumentParser(); ap.add_argument('--h', type=float, default=200); ap.add_argument('--foot', default='own'); ap.add_argument('--balls', type=float, default=8e3); ap.add_argument('--threads', default='1'); ap.add_argument('--tag', default=''); A = ap.parse_args()
from bed import *; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import common as K
W = Path(os.environ.get('WORK', '/tmp/bedfe')) / f"h{A.h:.0f}{A.foot}{A.tag}"; W.mkdir(parents=True, exist_ok=True)
E0, NU, RHO, g = 169e3, .275, 7.1e-9, 9810.   # N, mm, t: EN-GJS-400-18-LT, E and nu from EN 1563 annex values
t0 = time.time(); body = bedplate_shape(); export_step(body, str(W / 'b.step')); mass = body.volume * RHO
import gmsh
def kind(bb):
    """0 the casting, 1 steel, 2 the layer that stands for the balls: told by the box round the piece"""
    z1_, r1 = bb[5], bb[3]; return 0 if z1_ > Y.z_top + 100 * S else 2 if abs(r1 - RB[1]) < 5 * S and z1_ > Y.z_top - 40 * S else 1
RB = (Y.r_io - 50 * S, Y.r_oi + 50 * S)                       # the ball layer drawn 112 mm wide instead of 12, with a modulus that gives the push and the lift of 276 balls at 45 degrees (--balls, N/mm2, worked out in elbow.py)
def under(h):
    """slewing ring, disc, tower ring and tower under the casting, in one piece with it"""
    o = gmsh.model.occ; zt, z0, zd = Y.z_top, Y.z0, 0.; ro = Y.d_gear / 2 - 1.25 * Y.mod
    def ring(r0, r1, a, b): s = o.addRectangle(r0, a, 0, r1 - r0, b - a); o.rotate([(2, s)], 0, 0, 0, 1, 0, 0, math.pi / 2); v_ = [x for x in o.revolve([(2, s)], 0, 0, 0, 0, 0, 1, math.pi) if x[0] == 3]; w_ = o.copy(v_); o.rotate(w_, 0, 0, 0, 0, 0, 1, math.pi); return v_ + w_
    P_ = ring(Y.r_ii + 12 * S, RB[0], z0, zt) + ring(RB[0], RB[1], z0, zt - 10 * S) + ring(RB[1], ro, z0, zt - 10 * S) + ring(Y.r_disc_i, Y.r_tow, zd, z0) + ring(Y.r_tow - 318 * S, Y.r_tow, -185 * S, zd) + ring(Y.r_tow - 40 * S, Y.r_tow, -4000 * S, -185 * S)
    o.fragment([(3, 1)], P_); o.synchronize()
def mesh(h):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', int(A.threads)); gmsh.model.occ.importShapes(str(W / 'b.step')); under(h) if A.foot == 'own' else gmsh.model.occ.synchronize()
    for k, x in (('Mesh.MeshSizeMax', h * S), ('Mesh.MeshSizeMin', .3 * h * S), ('Mesh.MeshSizeFromCurvature', 9), ('Mesh.ElementOrder', 2), ('Mesh.SecondOrderLinear', 1), ('Mesh.Algorithm3D', 1), ('Mesh.Optimize', 1)): gmsh.option.setNumber(k, x)
    try:
        gmsh.model.mesh.generate(3); tg, xyz, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(max(tg)) + 1, 3)); X[tg.astype(int)] = xyz.reshape(-1, 3); en = [np.concatenate([gmsh.model.mesh.getElements(3, tg_)[2][0] for tg_ in sorted(x[1] for x in gmsh.model.getEntities(3))])]; nt = [(tg_, len(gmsh.model.mesh.getElements(3, tg_)[1][0]), gmsh.model.occ.getCenterOfMass(3, tg_), gmsh.model.occ.getBoundingBox(3, tg_)) for tg_ in sorted(x[1] for x in gmsh.model.getEntities(3))]
        C = en[0].astype(int).reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; mat = np.concatenate([np.full(n_, kind(bb)) for _, n_, _, bb in nt]); q_ = C[mat == 0]; vol = np.linalg.det(np.stack([X[q_[:, i]] - X[q_[:, 0]] for i in (1, 2, 3)], 1)).sum() / 6
        if abs(abs(vol) * RHO / mass - 1) > .02: raise RuntimeError(f'mesh holds {abs(vol) * RHO:.1f} t of {mass:.1f} t')
        return X, C, mat
    except Exception as e: print(f'h={h:.0f} not meshed: {e}', flush=True); return None
    finally: gmsh.finalize()
for f_ in (1, .96, 1.05, .91, 1.1): 
    r_ = mesh(A.h * f_)
    if r_: X, C, mat = r_; break
else: raise SystemExit('no mesh')
used = np.unique(C); print(f'mesh h={A.h}: {len(used)} nodes, {len(C)} tetrahedra, casting {mass:.1f} t, {time.time() - t0:.0f} s', flush=True)
# ------------------------------------------------------------------ faces
pl = plane_at(1); O = np.array([*pl.origin]); ax = np.array([*pl.z_dir]); d = (X - O) @ ax; r = np.linalg.norm((X - O) - np.outer(d, ax), axis=1); ok = np.zeros(len(X), bool); ok[used] = True
on = ok & (np.abs(d) < .5 * S); nose = np.where(on & (r < L.r_nfl))[0]; stat = np.where(on & (r > E_.r_tube))[0]
rz = np.hypot(X[:, 0], X[:, 1]); cast = np.zeros(len(X), bool); cast[np.unique(C[mat == 0])] = True; low = np.where(ok & (np.abs(X[:, 2] + 4000 * S) < S))[0]; base = np.where(ok & (np.abs(X[:, 2] - Y.z_top) < .5 * S) & (rz > Y.r_ii) & (rz < Y.r_io))[0]


# ------------------------------------------------------------------ loads
LD = K.LD; st = lambda u: np.array([u * math.cos(math.radians(L.tilt)), 0, L.zs - u * math.sin(math.radians(L.tilt))])
ax_dn = st(1.) - st(0.)                                       # unit vector along the shaft, downwind
hub = st(-G['overhang_m'] * 1e3); parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}
pm = lambda *k: sum(x for i, x in parts.items() if any(i.startswith(j) for j in k)) * 1e-3 * S ** 0
rot = pm('rotor_', 'magnet', 'brake_disc'); shaft = pm('main_shaft', 'mb', 'clamp', 'cone', 'front', 'rear_ret', 'nose'); stator = pm('stator', 'slot_wedge', 'phase', 'caliper')
heavy = [(m['kg'] / 1e3, m['station_m'] * 1e3) for m in LD['masses'] if 'rotor' not in m['name'] or 'blade' in m['name']][:2] + [(rot, E_.uc), (shaft, (L.u_hub + L.u_bed) / 2)]
up = np.array([0, 0, 1.]); y_ = np.array([0, 1., 0])                       # nose up turns about +y: x downwind, z up
def unit(k):
    """nodal forces of one unit load"""
    f = np.zeros_like(X)
    if k == 'weight':
        F, M = np.zeros(3), np.zeros(3)
        for m, u in heavy: w = -m * g * up; F += w; M += np.cross(st(u) - O, w)
        f[nose] += K.spread(X[nose], F, M, O); w = -stator * g * up; f[stat] += K.spread(X[stat], w, np.cross(st(E_.uc) - O, w), O)
    elif k == 'saddle': f[stat] += K.saddle_load(X[stat], ax_dn, up)
    elif k == 'torque': f[stat] += K.spread(X[stat], np.zeros(3), 1e10 * ax_dn, O)
    else: f[nose] += K.spread(X[nose], 1e6 * ax_dn if k == 'thrust' else np.zeros(3), dict(thrust=np.zeros(3), tilt=1e10 * y_, yaw=1e10 * np.cross(ax_dn, y_))[k], O)
    return f
with open(W / 'b.inp', 'w') as fo:
    fo.write('*NODE, NSET=ALL\n'); [fo.write(f'{i},{X[i, 0]:.4f},{X[i, 1]:.4f},{X[i, 2]:.4f}\n') for i in used]
    for k_ in np.unique(mat): fo.write(f'*ELEMENT, TYPE=C3D10, ELSET=E{k_ + 1}\n'); [fo.write(f"{i + 1},{','.join(map(str, C[i]))}\n") for i in np.where(mat == k_)[0]]
    fo.write(f'*MATERIAL, NAME=GJS\n*ELASTIC\n{E0},{NU}\n*DENSITY\n{RHO}\n*SOLID SECTION, ELSET=E1, MATERIAL=GJS\n'); [fo.write(f'*MATERIAL, NAME=M{k_}\n*ELASTIC\n{e_},.3\n*DENSITY\n{d_}\n*SOLID SECTION, ELSET=E{k_}, MATERIAL=M{k_}\n') for k_, e_, d_ in ((2, 205e3, 7.85e-9), (3, A.balls, 1e-12)) if (mat == k_ - 1).any()]; fo.write('*NSET, NSET=BASE\n'); [fo.write(f'{i}\n') for i in (low if A.foot == 'own' else base)]; fo.write('*BOUNDARY\nBASE,1,3\n')
    for k in K.UNIT:
        f = unit(k); fo.write("*STEP\n*STATIC\n*CLOAD, OP=NEW\n"); [fo.write(f'{i},{j + 1},{f[i, j]:.5g}\n') for i in np.r_[nose, stat] for j in range(3) if f[i, j]]
        fo.write(f"*DLOAD, OP=NEW\nE1,GRAV,{g if k == 'weight' else 0},0,0,-1\n*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")
t1 = time.time(); env = dict(os.environ, OMP_NUM_THREADS=A.threads, CCX_NPROC_EQUATION_SOLVER=A.threads); res = subprocess.run(['ccx', 'b'], cwd=W, env=env, capture_output=True, text=True); print(f'ccx {time.time() - t1:.0f} s', flush=True)
if not (W / 'b.frd').exists() or 'ERROR' in res.stdout[-3000:]: print(res.stdout[-1500:]); sys.exit(1)
# ------------------------------------------------------------------ read back
U, Sg, cur, blocks = {}, {}, None, []
for ln in open(W / 'b.frd'):
    if ln.startswith(' -4'): cur = ln.split()[1]; blocks.append((cur, {})); continue
    if ln.startswith(' -1') and cur in ('DISP', 'STRESS'): blocks[-1][1][int(ln[3:13])] = [float(ln[13 + 12 * k:25 + 12 * k]) for k in range(3 if cur == 'DISP' else 6)]
    elif ln.startswith(' -3'): cur = None
arr = lambda b, n: np.array([b.get(i, [0.] * n) for i in range(len(X))]); U5 = [arr(b, 3) for n, b in blocks if n == 'DISP']; S5 = [arr(b, 6) for n, b in blocks if n == 'STRESS']
near = np.zeros(len(X), bool); near[np.r_[nose, stat, base]] = True; far = ok & cast & ~near & (X[:, 2] > Y.z_top + P.t_base * 1.02) & (d < -P.t_fl * 1.1); us = [L.u_bed - E_.u0, L.u_bed - E_.u1]; rn = np.linalg.norm((X[nose] - O) - np.outer((X[nose] - O) @ ax, ax), axis=1); cases = {}
for k, c in K.combos(D).items():
    u, s_ = sum(a_ * b_ for a_, b_ in zip(c, U5)), sum(a_ * b_ for a_, b_ in zip(c, S5)); vm = K.vm(s_); i = np.where(far)[0][np.argmax(vm[far])]; _, u0, th, _ = K.rigid(X[nose], u[nose]); gm, warp = K.gap_move(X[nose], u[nose], X[stat], u[stat], ax_dn, O, us, E_.r_so); f0, f1, ov = K.saddle(X[stat], u[stat], U5[5][stat], ax_dn, up)
    cases[k] = dict(vm_max_MPa=round(vm[far].max(), 1), at=[round(x) for x in X[i]], vm_99_9_MPa=round(np.percentile(vm[far], 99.9), 1), flange_drop_mm=round(-u0[2], 2), flange_tilt_mrad=round(-th[1] * 1e3, 2), flange_yaw_mrad=round(th[2] * 1e3, 2), drop_at_generator_mm=round(-(u0 + np.cross(th, -ax_dn * (L.u_bed - E_.uc)))[2], 2), gap_change_mm=round(gm + ov, 2), of_it_oval_mm=round(ov, 2), stator_circle_saddle_bare_mm=round(f0, 2), with_frame_mm=round(f1, 2))
gk = max((k for k in cases if k.startswith('gust')), key=lambda k: cases[k]['vm_max_MPa']); dm = K.fatigue(S5, far, 'GJS', P.tw[0]); fi = np.where(far)[0][dm.argmax()]; rec = dict(model='solid', foot=A.foot, web=v('bed_web'), h_mm=A.h, nodes=len(used), tets=len(C), mass_t=round(mass, 1), wall_mm=v('bed_wall'), worst_gust=gk, cases=cases, fatigue_damage_25y=float(f'{dm.max():.3g}'), fatigue_damage_99_9=float(f'{np.percentile(dm, 99.9):.3g}'), fatigue_at=[round(x) for x in X[fi]], fatigue_curve=K.curve('GJS', P.tw[0])[5], seconds=round(time.time() - t0))
print(json.dumps(rec)); np.savez_compressed(W / 'unit.npz', X=X, C=C, U=np.array(U5, 'f4'), S=np.array(S5, 'f4'))
if S == 1: (HERE / 'solid_runs.jsonl').open('a').write(json.dumps(rec) + '\n')
