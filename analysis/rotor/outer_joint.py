"""The outer ring of the pitch bearing on the hub: does the lip hold the rollers, does the bolted joint roll open, what do the studs feel?
Section model turned about the pitch axis, second order triangles, own assembly. Contact between upper ring, lower ring and pad by active set (closed: sticks, open: free). The studs are beams tied to the washer seat and to the thread in the iron; the ring of holes counts with the steel that is left between them.
usage: outer_joint.py [TAG] [plot.png]   tries another size with ROTOR_SET='{"lip_h": 110}'"""
import sys, json, math, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, gmsh
from params import *
import bearing as Bg
tag = sys.argv[1] if len(sys.argv) > 1 else 'now'; h0 = float(os.environ.get('H', 14)); rbolt = out_bcd / 2; ro = out_od / 2; ri, rb = out_ri, out_body_ri; fil = lip_fillet
zh = Bg.zb; pad = hub_neck_h1 * .75; rp = max(hub_open_r, ro - pocket_wall); zf = z_lug - root_R; zend = zf - web_t - 450 * s; dh = hole[hub_d]; pit = math.pi * out_bcd / hub_n
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); O = gmsh.model.occ
def poly(p): q = [O.addPoint(a, b, 0) for a, b in p]; return O.addPlaneSurface([O.addCurveLoop([O.addLine(q[i], q[(i + 1) % len(q)]) for i in range(len(q))])])
def fillet_piece(x, y, sx, sy, r):                                                # the corner filled with a hollow quarter circle
    a, b, c, m = O.addPoint(x, y, 0), O.addPoint(x + sx * r, y, 0), O.addPoint(x, y + sy * r, 0), O.addPoint(x + sx * r, y + sy * r, 0); return O.addPlaneSurface([O.addCurveLoop([O.addLine(a, b), O.addCircleArc(b, m, c), O.addLine(c, a)])])
U = poly([(ri, Bg.zt), (ro, Bg.zt), (ro, Bg.split), (rb, Bg.split), (rb, Bg.z1), (ri, Bg.z1)]); Lw = poly([(ri, Bg.zb), (ro, Bg.zb), (ro, Bg.split), (rb, Bg.split), (rb, Bg.z4), (ri, Bg.z4)])
f1, f2 = fillet_piece(rb, Bg.z1, -1, -1, fil), fillet_piece(rb, Bg.z4, -1, 1, fil); g_ = rp - hub_open_r
Hb = poly([(hub_open_r, zh), (ro, zh), (ro, zend), (ro - neck_wall, zend), (ro - neck_wall, zf - web_t), (web_hole_r, zf - web_t), (web_hole_r, zf), (rp - 60 * s, zf), (rp, zf + 60 * s), (rp, zh - pad - g_), (hub_open_r, zh - pad)])
U, _ = O.fuse([(2, U)], [(2, f1)]); Lw, _ = O.fuse([(2, Lw)], [(2, f2)])
bands = [(2, O.addRectangle(rbolt - dh / 2, zh, 0, dh, Bg.zt - zh))] ; thr = [(2, O.addRectangle(rbolt - hub_d / 2, zh - 30 * s - stud_engage, 0, hub_d, stud_engage))]; race = [(1, O.addLine(O.addPoint(race_mid - roller_l / 2, Bg.z1, 0), O.addPoint(race_mid + roller_l / 2, Bg.z1, 0))), (1, O.addLine(O.addPoint(race_mid - roller_l / 2, Bg.z4, 0), O.addPoint(race_mid + roller_l / 2, Bg.z4, 0)))]
seat = [(1, O.addLine(O.addPoint(rbolt - washer_od / 2, Bg.zt, 0), O.addPoint(rbolt + washer_od / 2, Bg.zt, 0)))]
_, mp = O.fragment(U + Lw + [(2, Hb)] + thr, bands + race + seat); O.synchronize()
G_ = gmsh.option.setNumber; G_('Mesh.MeshSizeMax', h0); G_('Mesh.MeshSizeFromCurvature', 40); G_('Mesh.MeshSizeMin', 1.2); gmsh.model.mesh.generate(2); G_('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.setOrder(2)
tg, xyz, _ = gmsh.model.mesh.getNodes(); ix = np.zeros(int(tg.max()) + 1, int); ix[tg.astype(int)] = np.arange(len(tg)); X = xyz.reshape(-1, 3)[:, :2]
T, body = [], []
for d, t in gmsh.model.getEntities(2):
    ty, _, en = gmsh.model.mesh.getElements(2, t)
    if not len(ty): continue
    e = ix[en[0].astype(int).reshape(-1, 6)]; c = X[e[:, :3]].mean((0, 1)); T.append(e); body += [0 if c[1] > Bg.split else 1 if c[1] > zh else 2] * len(e)
gmsh.finalize(); T, body = np.vstack(T), np.array(body)
d_ = X[T]; a2 = (d_[:, 1, 0] - d_[:, 0, 0]) * (d_[:, 2, 1] - d_[:, 0, 1]) - (d_[:, 2, 0] - d_[:, 0, 0]) * (d_[:, 1, 1] - d_[:, 0, 1]); T[a2 < 0] = T[a2 < 0][:, [0, 2, 1, 5, 4, 3]]
# split the nodes on the two joints so the bodies can part
pairs = []
for zc, lo_, nm in ((Bg.split, 1, 'ring to ring'), (zh, 2, 'ring to pad')):
    on = np.where(np.abs(X[:, 1] - zc) < 1e-6)[0]; low = body >= lo_; used = np.unique(T[low]); on = np.intersect1d(on, np.intersect1d(used, np.unique(T[~low]))); new = np.arange(len(X), len(X) + len(on)); m = np.arange(len(X)); m[on] = new; X = np.vstack([X, X[on]]); T[low] = m[T[low]]; pairs += [(int(u), int(l), nm) for u, l in zip(on, new)]
n = len(X); ctr = X[T[:, :3]].mean(1); holes_ = (np.abs(ctr[:, 0] - rbolt) < dh / 2) & (ctr[:, 1] > zh); left = 1 - math.pi / 4 * dh / pit
E = np.where(body < 2, 210e3, 169e3) * np.where(holes_, left, 1); nu = np.where(body < 2, .3, .275)
P = X[T[:, :3]]; J = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]], 1); det = np.linalg.det(J); assert (det > 0).all(); inv = np.linalg.inv(J)
def shape(l1, l2):
    l0 = 1 - l1 - l2; N = np.array([l0 * (2 * l0 - 1), l1 * (2 * l1 - 1), l2 * (2 * l2 - 1), 4 * l0 * l1, 4 * l1 * l2, 4 * l2 * l0]); d = np.array([[1 - 4 * l0, 1 - 4 * l0], [4 * l1 - 1, 0], [0, 4 * l2 - 1], [4 * (l0 - l1), -4 * l1], [4 * l2, 4 * l1], [-4 * l2, 4 * (l0 - l2)]]); return N, d
def Bmat(l1, l2):
    N, d = shape(l1, l2); g = np.einsum('eij,nj->eni', inv, d); r = np.einsum('n,en->e', N, X[T][:, :, 0]); B = np.zeros((len(T), 4, 12)); B[:, 0, 0::2] = g[:, :, 0]; B[:, 1, 1::2] = g[:, :, 1]; B[:, 2, 0::2] = N / r[:, None]; B[:, 3, 0::2] = g[:, :, 1]; B[:, 3, 1::2] = g[:, :, 0]; return B, r
f_ = E / (1 + nu) / (1 - 2 * nu); Dm = np.zeros((len(T), 4, 4))
for i in range(3):
    for j in range(3): Dm[:, i, j] = f_ * (1 - nu if i == j else nu)
Dm[:, 3, 3] = E / 2 / (1 + nu); Ke = 0
for l1, l2 in ((1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)): B, r = Bmat(l1, l2); Ke = Ke + np.einsum('eji,ejk,ekl->eil', B, Dm, B, optimize=True) * (det / 6 * r)[:, None, None]
dof = np.stack([2 * T, 2 * T + 1], 2).reshape(len(T), 12); K = sp.coo_matrix((Ke.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, (1, 12)).ravel())), (2 * n, 2 * n)).tocsr()
# stud ends: best rigid motion of the washer seat, and of the threaded iron
def tie(nodes, zc): p = X[nodes] - [rbolt, zc]; A = np.zeros((2 * len(nodes), 3)); A[0::2, 0] = 1; A[0::2, 2] = p[:, 1]; A[1::2, 1] = 1; A[1::2, 2] = -p[:, 0]; C = np.zeros((3, 2 * n)); q = np.linalg.pinv(A); C[:, 2 * nodes] = q[:, 0::2]; C[:, 2 * nodes + 1] = q[:, 1::2]; return C      # u_r, u_z, turn
top_n = np.unique(T[body == 0]); top_n = top_n[(np.abs(X[top_n, 1] - Bg.zt) < 1e-6) & (np.abs(X[top_n, 0] - rbolt) <= washer_od / 2 + .1) & (np.abs(X[top_n, 0] - rbolt) >= dh / 2 - .1)]; z0t = zh - 30 * s; bot_n = np.where((np.abs(X[:, 0] - rbolt) <= hub_d / 2 + .1) & (X[:, 1] <= z0t + .1) & (X[:, 1] >= z0t - stud_engage - .1))[0]
sl = hub_sleeve; Lb = Bg.zt - z0t + sl; Ct, Cb = tie(top_n, Bg.zt), tie(bot_n, z0t); Ct = np.array([[1, 0, sl], [0, 1, 0], [0, 0, 1]]) @ Ct      # the sleeve lifts the nut: its seat turns with the ring
ds = hub_waist * hub_d; As_, I_ = math.pi / 4 * ds ** 2, math.pi / 64 * ds ** 4; At = THREADS[hub_d][1]; dt = 2 * math.sqrt(At / math.pi); Es = 210e3; nr = hub_n / (2 * math.pi)
kb = np.zeros((6, 6)); a, b, c, d = 12 * Es * I_ / Lb ** 3, 6 * Es * I_ / Lb ** 2, 4 * Es * I_ / Lb, 2 * Es * I_ / Lb; so = [0, 2, 3, 5]; kb[np.ix_(so, so)] = [[a, -b, -a, -b], [-b, c, b, d], [-a, b, a, b], [-b, d, b, c]]      # order: bottom u_r, u_z, turn (u_r grows with turn times z), top the same
kb[np.ix_([0, 2, 3, 5], [0, 2, 3, 5])] = np.array([[a, b, -a, b], [b, c, -b, d], [-a, -b, a, -b], [b, d, -b, c]]); kp = Es * As_ / Lb; kb[np.ix_([1, 4], [1, 4])] = [[kp, -kp], [-kp, kp]]
C = sp.csr_matrix(np.vstack([Cb, Ct])); K = K + (C.T @ sp.csr_matrix(kb * nr) @ C); hold = np.abs(X[:, 1] - zend) < 1e-6; live = np.zeros(n, bool); live[np.unique(T)] = True; free = np.repeat(~hold & live, 2)
hub_preload = .7 * stud_fub * At / 1.1; pre = np.zeros(6); pre[1], pre[4] = 1, -1; Fp = C.T @ (pre * nr)      # one newton of clamp per stud
def rl(zc, up):
    """One newton per stud pitch on the race, spread over the roller."""
    f = np.zeros(2 * n); own = np.unique(T[body == (0 if up else 1)]); q = own[(np.abs(X[own, 1] - zc) < 1e-6) & (np.abs(X[own, 0] - race_mid) <= roller_l / 2 + .1)]; o = q[np.argsort(X[q, 0])]; w = np.gradient(X[o, 0]) if len(o) > 2 else np.ones(len(o)); w = w * X[o, 0]; f[2 * o + 1] = w / w.sum() * nr * (1 if up else -1); return f
pi_, pl_, _ = zip(*pairs); pi_, pl_ = np.array(pi_), np.array(pl_); area = np.zeros(len(pairs))
for zc in (Bg.split, zh): m = np.abs(X[pi_, 1] - zc) < 1e-6; o = np.where(m)[0][np.argsort(X[pi_[m], 0])]; area[o] = np.gradient(X[pi_[o], 0]) * X[pi_[o], 0] * np.where(np.abs(X[pi_[o], 0] - rbolt) < dh / 2, left, 1)
kc = 2e5 * area
def solve(F, closed=None):
    closed = np.ones(len(pairs), bool) if closed is None else closed
    for it in range(60):
        i, l = pi_[closed], pl_[closed]; k = kc[closed]; r_, c_, v_ = [], [], []
        for q in (0, 1): a_, b_ = 2 * i + q, 2 * l + q; r_ += [a_, b_, a_, b_]; c_ += [a_, b_, b_, a_]; v_ += [k, k, -k, -k]
        A = (K + sp.coo_matrix((np.concatenate(v_), (np.concatenate(r_), np.concatenate(c_))), (2 * n, 2 * n)).tocsr())[free][:, free]; u = np.zeros(2 * n); u[free] = sla.spsolve(A.tocsc(), F[free]); gap = u[2 * pi_ + 1] - u[2 * pl_ + 1]; new = gap < 0
        if (new == closed).all(): break
        closed = new
    return u, closed
def stud(u, N0): e = C @ u; q = kb @ e; N = N0 + q[4]; Mt, Mb = q[5], q[2]; return N, Mb, Mt      # pull, bending at the thread in the iron, at the nut
def stress(u):
    S = []
    for l1, l2 in ((0, 0), (1, 0), (0, 1)): B, _ = Bmat(l1, l2); S.append(np.einsum('eij,ejk,ek->ei', Dm, B, u[dof]))
    S = np.array(S); s1, s2, s3, t = np.moveaxis(S, 2, 0); return np.sqrt(((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2) / 2 + 3 * t * t), S
Fult = 4 * L['res_design_Nm'] * 1e3 / (2 * race_mid) / hub_n + L['axial_design_N'] / hub_n if 'axial_design_N' in L else 4 * L['res_design_Nm'] * 1e3 / (2 * race_mid) / hub_n
Up, Lo = rl(Bg.z1, True), rl(Bg.z4, False); u0, cl = solve(Fp * hub_preload); N0, B0, _ = stud(u0, hub_preload)
# hold the clamp: the preload is what the stud carries after tightening
P0 = hub_preload * hub_preload / N0; u0, cl = solve(Fp * P0); N0, B0, T0_ = stud(u0, P0); W_ = math.pi / 32 * dt ** 3; rows = []
for q in ((-1, 0, .3, .6, 1) if os.environ.get('QUICK') else (-1, -.6, -.3, 0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1)):
    F = Fp * P0 + (Up * q if q >= 0 else Lo * -q) * Fult; u, cl = solve(F); N, Mb, Mt = stud(u, P0); vm_, S = stress(u); sel = (body == 0) & (ctr[:, 1] < Bg.zt - 5); sl_ = (body == 1); v0 = max(vm_[:, sel].max(), 0); fl = np.hypot(ctr[:, 0] - rb, ctr[:, 1] - (Bg.z1 if q >= 0 else Bg.z4)) < 2.2 * fil
    own = np.unique(T[body == (0 if q >= 0 else 1)]); rc = own[(np.abs(X[own, 1] - (Bg.z1 if q >= 0 else Bg.z4)) < 1e-6) & (np.abs(X[own, 0] - race_mid) < roller_l / 2)]; tilt = np.polyfit(X[rc, 0], u[2 * rc + 1], 1)[0] if len(rc) > 2 else 0
    line = lambda nn: float(1e3 * np.polyfit(X[nn, 0], u[2 * nn + 1], 1)[0]); body_n = np.unique(T[body == 0]); body_n = body_n[(np.abs(X[body_n, 1] - Bg.zt) < 1e-6) & (X[body_n, 0] > rb + 5)]; pad_n = pl_[np.abs(X[pl_, 1] - zh) < 1e-6]; tl = dict(tilt_pad=round(line(pad_n), 2), tilt_ring_body=round(line(body_n), 2))
    rows.append(tl | dict(share=q, pull_kN=round(q * Fult / 1e3, 1), stud_kN=round(N / 1e3, 1), axial_MPa=round(N / At, 1), bend_MPa=round(max(abs(Mb - 0), abs(Mt - 0)) / W_, 1), edge_MPa=round(max(N / At + abs(Mb) / W_, N / At + abs(Mt) / W_), 1), sgn=round(N / At - Mb / W_, 2), sgt=round(N / At + Mt / W_, 2), lip_fillet_MPa=round(float(vm_[:, fl].max()), 1), race_tilt_mrad=round(1e3 * float(tilt), 3), closed_split=round(float(cl[np.abs(X[pi_, 1] - Bg.split) < 1e-6].mean()), 2), closed_pad=round(float(cl[np.abs(X[pi_, 1] - zh) < 1e-6].mean()), 2), iron_MPa=round(float(vm_[:, (body == 2) & (np.abs(ctr[:, 0] - rbolt) > hub_d) & (ctr[:, 1] < zh - 8)].max()), 1)))
    if q == 1: Ulast, vmlast = u, vm_
per = lambda k: max(abs(b[k] - a[k]) / (b['pull_kN'] - a['pull_kN']) for a, b in zip(rows, rows[1:]) if -.6 <= a['share'] and b['share'] <= .6)
ring = lambda pr: abs(sum((a[0] + b[0]) * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(pr, pr[1:] + pr[:1]))) / 6 * 2 * math.pi * 7.85e-9
mo = ring([(ri, Bg.zt), (ro, Bg.zt), (ro, Bg.zb), (ri, Bg.zb), (ri, Bg.z4), (rb, Bg.z4), (rb, Bg.z1), (ri, Bg.z1)]) - hub_n * math.pi / 4 * dh ** 2 * ring_h * 7.85e-9
out = dict(tag=tag, nodes=n, mesh_mm=h0, lip_mm=lip_h, lower_lip_mm=lip_lo, ring_od_mm=out_od, lip_fillet_radius_mm=fil, stud=f'{hub_n} x M{hub_d}', waist=hub_waist, sleeve_mm=sl, preload_kN=round(hub_preload / 1e3), pull_per_stud_ultimate_kN=round(Fult / 1e3, 1), arm_roller_to_bolt_mm=round(rbolt - race_mid, 1), bolt_to_outer_edge_mm=round(ro - rbolt, 1), outer_ring_t=round(mo, 2), stress_per_kN_MPa=round(max(per('sgn'), per('sgt')), 4), stud_peak_MPa=max(r['edge_MPa'] for r in rows), lip_peak_MPa=max(r['lip_fillet_MPa'] for r in rows), race_tilt_mrad=rows[-1]['race_tilt_mrad'], of_which_pad_mrad=rows[-1]['tilt_pad'], of_which_ring_roll_mrad=round(rows[-1]['tilt_ring_body'] - rows[-1]['tilt_pad'], 2), of_which_lip_mrad=round(rows[-1]['race_tilt_mrad'] - rows[-1]['tilt_ring_body'], 2), table=rows)
print(json.dumps({k: v for k, v in out.items() if k != 'table'}, indent=1)); [print({k: v for k, v in r.items()}) for r in rows]
if tag != 'now': Path(__file__).with_name(f'outer_joint_{tag}.json').write_text(json.dumps(out, indent=1))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.tri import Triangulation
    fig, ax = plt.subplots(1, 2, figsize=(13, 9))
    for a, sc in zip(ax, (0, 60)): Y = X + sc * Ulast.reshape(-1, 2); t = a.tripcolor(Triangulation(Y[:, 0], Y[:, 1], T[:, :3]), facecolors=vmlast.mean(0), cmap='turbo', vmin=0, vmax=500); a.set_aspect('equal'); a.set_ylim(zf - 100, Bg.zt + 40); a.set_xlim(ri - 60, ro + 40)
    fig.colorbar(t, ax=ax); fig.savefig(sys.argv[2], dpi=80)
