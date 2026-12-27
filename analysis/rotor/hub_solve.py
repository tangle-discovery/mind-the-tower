"""Hub casting under root loads, on the three-fold mesh of hub_mesh.py. Second order tetrahedra, own assembly, one factorisation, five unit loads on blade 1; blades 2 and 3 follow by turning.
usage: hub_solve.py TAG
"""
import sys, json, math, time
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np, scipy.sparse as sp
from params import *
import hub as H, bearing as Bg
W = Path.home() / 'fe'; tag = sys.argv[1]; T0 = time.time(); say = lambda *a: print(f'{time.time() - T0:6.1f}', *a, flush=True)
Z = np.load(W / f'hm_{tag}.npz'); X, T, mat = Z['X'], Z['T'], Z['mat']; J = json.loads((W / f'hm_{tag}.json').read_text()); n = len(X); E = np.where(mat == 0, 169e3, 210e3); nu = np.where(mat == 0, .275, .3)
# straight-sided 10-node tetrahedra: gmsh order 0123, 01 12 02 03 23 13 -> edges below
ED = [(0, 1), (1, 2), (0, 2), (0, 3), (2, 3), (1, 3)]
P = X[T[:, :4]]; Jm = np.stack([P[:, i] - P[:, 0] for i in (1, 2, 3)], 1); det = np.linalg.det(Jm); vol = det / 6; inv = np.linalg.inv(Jm); g = np.zeros((len(T), 4, 3)); g[:, 1:] = np.transpose(inv, (0, 2, 1)); g[:, 0] = -g[:, 1:].sum(1)      # gradient of the four corner functions
def dN(L_): return np.concatenate([(4 * L_[i] - 1) * g[:, i:i + 1] for i in range(4)] + [4 * (L_[a] * g[:, b:b + 1] + L_[b] * g[:, a:a + 1]) for a, b in ED], 1)
lam, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu); a_, b_ = .58541020, .13819660; Ke = np.zeros((len(T), 30, 30))
for q in range(4):
    L_ = [a_ if i == q else b_ for i in range(4)]; G_ = dN(L_); B = np.zeros((len(T), 6, 30))
    for k in range(10): x_, y_, z_ = G_[:, k].T; c = 3 * k; B[:, 0, c] = x_; B[:, 1, c + 1] = y_; B[:, 2, c + 2] = z_; B[:, 3, c] = y_; B[:, 3, c + 1] = x_; B[:, 4, c + 1] = z_; B[:, 4, c + 2] = y_; B[:, 5, c] = z_; B[:, 5, c + 2] = x_
    DB = np.empty_like(B); tr = B[:, 0] + B[:, 1] + B[:, 2]
    for i in range(3): DB[:, i] = lam[:, None] * tr + 2 * mu[:, None] * B[:, i]; DB[:, i + 3] = mu[:, None] * B[:, i + 3]
    Ke += np.einsum('eji,ejk->eik', B, DB, optimize=True) * (vol / 4)[:, None, None]
dof = (3 * T[:, :, None] + np.arange(3)).reshape(len(T), 30); K = sp.coo_matrix((Ke.ravel(), (np.repeat(dof, 30, 1).ravel(), np.tile(dof, (1, 30)).ravel())), (3 * n, 3 * n)).tocsr(); del Ke, DB, B; say('assembled', 3 * n, 'unknowns', K.nnz)
hold = np.abs(X[:, 0] - (flange_x + 1000 * s)) < .5; free = np.repeat(~hold, 3); z = lambda q: root_R + q; _, Rk = H.blade_plane(0); XB = X @ Rk
# loaded faces: boundary triangles of the ring on the two axial races and on the radial race
steel = np.where(mat == 1)[0]; FC = ((0, 2, 1, 6, 5, 4), (0, 1, 3, 4, 9, 7), (1, 2, 3, 5, 8, 9), (0, 3, 2, 7, 8, 6)); tri = np.vstack([T[steel][:, f] for f in FC])
def pick(test): return tri[np.all(test(XB[tri[:, :3]]), axis=1)]
rad = lambda p: np.hypot(p[..., 0], p[..., 1]); lev = lambda v: (lambda p: (np.abs(p[..., 2] - z(v)) < .5) & (rad(p) < out_body_ri + 2) & (rad(p) > out_ri - 2))
up, lo = pick(lev(Bg.z1)), pick(lev(Bg.z4)); band = pick(lambda p: (np.abs(rad(p) - out_body_ri) < 2.5) & (p[..., 2] > z(Bg.z4) - 1) & (p[..., 2] < z(Bg.z1) + 1)); assert len(up) and len(lo) and len(band)
def spread(F, w, d):
    """Traction w(x) along direction d over faces F, exact for the mid-side nodes of a flat second order triangle."""
    f = np.zeros((n, 3)); p = XB[F[:, :3]]; A = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2; m = XB[F[:, 3:]]; v = w(m); np.add.at(f, F[:, 3:], (A[:, None] / 3 * v)[:, :, None] * (Rk @ np.array(d))); return f
rr = race_mid; wid = out_body_ri - out_ri; th = lambda p: np.arctan2(p[..., 1], p[..., 0]); k1 = 1e3 / (math.pi * rr * rr) / wid
Fz = {'Mflap': lambda p: -np.cos(th(p)) * k1, 'Medge': lambda p: np.sin(th(p)) * k1, 'Fz': lambda p: np.full(p.shape[:-1], 1 / (math.pi * (out_body_ri ** 2 - out_ri ** 2)))}; Ab = 2 * math.pi * out_body_ri * (Bg.z1 - Bg.z4)
RHS, names = [], ['Mflap', 'Medge', 'Fz', 'Fx', 'Fy']
for c in names:
    if c in Fz: q = Fz[c]; f = spread(up, lambda p: np.maximum(q(p), 0), (0, 0, 1)) + spread(lo, lambda p: np.minimum(q(p), 0), (0, 0, 1))
    else: d = (1, 0, 0) if c == 'Fx' else (0, 1, 0); f = spread(band, lambda p: 2 * np.maximum(0, p @ np.array(d) / rad(p)) / Ab * (math.pi / 2) , d)
    # scale to exactly one newton or one newton metre
    tot = f.sum(0) @ Rk; mom = (np.cross(X, f).sum(0) / 1e3) @ Rk; want = {'Mflap': mom[1], 'Medge': mom[0], 'Fz': tot[2], 'Fx': tot[0], 'Fy': tot[1]}[c]; f /= abs(want) if c.startswith('M') else want; RHS.append(f.reshape(-1)[free])
# two more: the radial race pushed out of round by 1 N per mm of circumference times cos 2a and sin 2a, for the share the blade side of the bearing holds back
hb = Bg.z1 - Bg.z4
for c, fn in (('OvC', np.cos), ('OvS', np.sin)):
    f = np.zeros((n, 3)); p = XB[band[:, :3]]; A = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2; m = XB[band[:, 3:]]; er = np.stack([m[..., 0] / rad(m), m[..., 1] / rad(m), 0 * rad(m)], -1); np.add.at(f, band[:, 3:], (A[:, None] / 3 * fn(2 * th(m)) / hb)[..., None] * (er @ Rk.T)); names.append(c); RHS.append(f.reshape(-1)[free])
NC = len(names); A_ = K[free][:, free].tocsc()
import ngsolve  # loads the MKL runtime that pardiso needs
import ctypes, glob
from pypardiso import PyPardisoSolver
ps = PyPardisoSolver(mtype=2); Au = sp.triu(A_.tocsr(), format='csr'); ps.factorize(Au); say('factorised'); sol = ps.solve(Au, np.array(RHS).T); say('solved')
U = np.zeros((NC, 3 * n)); U[:, free] = np.asarray(sol).T; U = U.reshape(NC, n, 3); res = np.abs(A_ @ np.asarray(sol)[:, 0] - RHS[0]).max() / np.abs(RHS[0]).max()
ir = np.where(mat == 0)[0]; nw = np.bincount(T[ir][:, :4].ravel(), np.repeat(vol[ir], 4), n); on = nw > 0; SX = np.zeros((NC, n, 6)); g = g[ir]; lam, mu = lam[ir], mu[ir]
for c in range(4):
    G_ = dN([1. if i == c else 0. for i in range(4)])
    for k in range(NC):
        H_ = np.einsum('eni,enj->eij', U[k][T[ir]], G_); e = (H_ + np.transpose(H_, (0, 2, 1))) / 2; t = np.trace(e, axis1=1, axis2=2); sg = 2 * mu[:, None, None] * e; [np.add.at(sg, (slice(None), i, i), lam * t) for i in range(3)]
        for j, (a, b) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))): SX[k, :, j] += np.bincount(T[ir][:, c], sg[:, a, b] * vol[ir], n)
# race nodes of the three rings, the same node order turned by 120 degrees, so ring 2 under blade 1's load tells ring 1 under blade 3's
from scipy.spatial import cKDTree
r0 = np.unique(up); tr = cKDTree(X); rg = [r0] + [tr.query(X[r0] @ np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]).T)[1] for a in (2 * math.pi / 3, 4 * math.pi / 3)]
SX = SX[:, on] / nw[on][None, :, None]
np.savez_compressed(W / f'hub_{tag}.npz', P=X[on].astype('f4'), W=nw[on], names=names, S=SX.astype('f4'), ring=np.stack([U[:, q] for q in rg]).astype('f8'), ringX=np.stack([X[q] for q in rg]).astype('f8'))
J.update(unknowns=int(free.sum()), residual=float(res)); (W / f'hub_{tag}.json').write_text(json.dumps(J, indent=1)); say('saved', 'residual', res)
