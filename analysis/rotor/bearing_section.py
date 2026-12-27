"""One cut through the whole pitch bearing joint: blade root glass, plate, inner ring, two rows of rollers, outer ring in two halves, hub casting, both circles of studs. What the rollers, lips and studs feel when the blade pulls.
Section turned about the pitch axis, second order triangles, own assembly. Four joints (glass to plate, plate to inner ring, ring to ring, ring to pad) open or stick by active set. Studs are beams tied to their seat and to their thread. Rings of holes and of inserts count with the steel and glass that is really there.
Rollers: 25 slices, ISO/TS 16281 line contact Q = 35948 L^(8/9) d^(10/9) with its logarithmic crown, so a tilted raceway loads one end of the roller.
Limits of the model: the pull is taken equal all the way round, at the value of the worst place of the bending moment. A turning moment has pull on one side and push on the other; the force per radian is set right at the rollers.
usage: bearing_section.py [TAG] [plot.png]   other sizes with ROTOR_SET='{"lip_h": 110}', only five loads with QUICK=1, raceway kept flat with FLAT=1 (the older sector's way)"""
import sys, json, math, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, gmsh
from params import *
import bearing as Bg
AX = L['gamma_f'] * L['axial_char_N']; M_ = json.loads((R / 'reference/iea15.json').read_text())['materials']['glass_triax']; g_ = lambda k: M_[[q for q in M_ if q.startswith(k)][0]]; GL = {k: g_(v) for k, v in dict(E1='Young Modulus E_1', E2='Young Modulus E_2', E3='Young Modulus E_3', G12='Shear Modulus G_12').items()} | dict(v12=.3, v13=.3, v23=.3)
tag = sys.argv[1] if len(sys.argv) > 1 else 'now'; h0 = float(os.environ.get('H', 14)); FLAT = os.environ.get('FLAT') == '1'
ro = out_od / 2; ri, rb = out_ri, out_body_ri; fil = lip_fillet; rg0 = gear_root / 2 + 15 * s; rp = max(hub_open_r, ro - pocket_wall); zh = Bg.zb; pad = hub_neck_h1 * .75; zf = z_lug - root_R; zend = zf - web_t - 450 * s; Lg = 2.6 * insert_len; bB, bH = in_bcd / 2, out_bcd / 2; g_ = rp - hub_open_r; fn = 8 * s
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); O = gmsh.model.occ
def poly(p): q = [O.addPoint(a, b, 0) for a, b in p]; return O.addPlaneSurface([O.addCurveLoop([O.addLine(q[i], q[(i + 1) % len(q)]) for i in range(len(q))])])
def corner(x, y, sx, sy, r): a, b, c, m = O.addPoint(x, y, 0), O.addPoint(x + sx * r, y, 0), O.addPoint(x, y + sy * r, 0), O.addPoint(x + sx * r, y + sy * r, 0); return O.addPlaneSurface([O.addCurveLoop([O.addLine(a, b), O.addCircleArc(b, m, c), O.addLine(c, a)])])
box = lambda r0, r1, z0, z1: (2, O.addRectangle(r0, z0, 0, r1 - r0, z1 - z0)); seg = lambda r0, r1, z: (1, O.addLine(O.addPoint(r0, z, 0), O.addPoint(r1, z, 0)))
B = {0: O.fuse([(2, poly([(ri, Bg.zt), (ro, Bg.zt), (ro, Bg.split), (rb, Bg.split), (rb, Bg.z1), (ri, Bg.z1)]))], [(2, corner(rb, Bg.z1, -1, -1, fil))])[0],
     1: O.fuse([(2, poly([(ri, Bg.zb), (ro, Bg.zb), (ro, Bg.split), (rb, Bg.split), (rb, Bg.z4), (ri, Bg.z4)]))], [(2, corner(rb, Bg.z4, -1, 1, fil))])[0],
     2: [(2, poly([(hub_open_r, zh), (ro, zh), (ro, zend), (ro - neck_wall, zend), (ro - neck_wall, zf - web_t), (web_hole_r, zf - web_t), (web_hole_r, zf), (rp - 60 * s, zf), (rp, zf + 60 * s), (rp, zh - pad - g_), (hub_open_r, zh - pad)]))],
     3: O.fuse([(2, poly([(rg0, Bg.zi_bot), (nose_ri, Bg.zi_bot), (nose_ri, Bg.z3), (nose_ro, Bg.z3), (nose_ro, Bg.z2), (nose_ri, Bg.z2), (nose_ri, -plate_t), (rg0, -plate_t)]))], [(2, corner(nose_ri, Bg.z2, 1, 1, fn)), (2, corner(nose_ri, Bg.z3, 1, -1, fn))])[0],
     4: [box(plate_hole_r, root_od / 2 - 5 * s, -plate_t, 0)], 5: [box(bB - root_lam / 2, bB + root_lam / 2, 0, Lg)]}
dB, dH = hole[stud_d], hole[hub_d]; zs = Bg.zi_bot - (sleeve_l if collar_w else 0)      # seat of the blade nuts
xr = (race_mid - roller_l / 2, race_mid + roller_l / 2); 
tools = [box(bH - dH / 2, bH + dH / 2, zh, Bg.zt), box(bH - hub_d / 2, bH + hub_d / 2, zh - 30 * s - round(1.25 * hub_d), zh - 30 * s), box(bB - dB / 2, bB + dB / 2, zs, 0), box(bB - insert_od / 2, bB + insert_od / 2, 0, insert_len), box(bB - stud_d / 2, bB + stud_d / 2, thread_start, thread_start + stud_engage), seg(*xr, Bg.z1), seg(*xr, Bg.z2), seg(*xr, Bg.z3), seg(*xr, Bg.z4), seg(bH - washer_od / 2, bH + washer_od / 2, Bg.zt), seg(bB - THREADS[stud_d][4] / 2, bB + THREADS[stud_d][4] / 2, zs)]
bodies = [q for k in range(6) for q in B[k]]; own = [k for k in range(6) for q in B[k]]; 
if collar_w: q_ = box(collar_ri, collar_ro, Bg.zi_bot - sleeve_l, Bg.zi_bot); bodies.append(q_); own.append(3)
_, mp = O.fragment(bodies, tools); O.synchronize(); which = {}
for k, m in zip(own, mp): which.update({t: k for d, t in m if d == 2})
G_ = gmsh.option.setNumber; G_('Mesh.MeshSizeMax', h0); G_('Mesh.MeshSizeFromCurvature', 40); G_('Mesh.MeshSizeMin', 1.2)
f1 = gmsh.model.mesh.field; f1.add('Box', 1); [f1.setNumber(1, a, b) for a, b in dict(VIn=h0, VOut=60 * s, XMin=nose_ri - 250 * s, XMax=ro + 1, YMin=zf - web_t - 60 * s, YMax=insert_len * .3, Thickness=400 * s).items()]; f1.setAsBackgroundMesh(1); G_('Mesh.MeshSizeExtendFromBoundary', 0); G_('Mesh.MeshSizeMax', 60 * s)
gmsh.model.mesh.generate(2); G_('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.setOrder(2)
tg, xyz, _ = gmsh.model.mesh.getNodes(); ix = np.zeros(int(tg.max()) + 1, int); ix[tg.astype(int)] = np.arange(len(tg)); X = xyz.reshape(-1, 3)[:, :2]; T, body = [], []
for t, k in which.items():
    ty, _, en = gmsh.model.mesh.getElements(2, t); e = ix[en[0].astype(int).reshape(-1, 6)]; T.append(e); body += [k] * len(e)
gmsh.finalize(); T, body = np.vstack(T), np.array(body)
d_ = X[T]; a2 = (d_[:, 1, 0] - d_[:, 0, 0]) * (d_[:, 2, 1] - d_[:, 0, 1]) - (d_[:, 2, 0] - d_[:, 0, 0]) * (d_[:, 1, 1] - d_[:, 0, 1]); T[a2 < 0] = T[a2 < 0][:, [0, 2, 1, 5, 4, 3]]
pairs = []                                                                        # (upper node, lower node, joint)
for u_, l_, zc, nm in ((0, 1, Bg.split, 0), (1, 2, zh, 1), (4, 3, -plate_t, 2), (5, 4, 0, 3)):
    on = np.intersect1d(np.unique(T[body == u_]), np.unique(T[body == l_])); assert len(on) and np.abs(X[on, 1] - zc).max() < 1e-6; new = np.arange(len(X), len(X) + len(on)); m = np.arange(len(X)); m[on] = new; X = np.vstack([X, X[on]]); T[body == l_] = m[T[body == l_]]; pairs += [(int(a), int(b), nm) for a, b in zip(on, new)]
n = len(X); ctr = X[T[:, :3]].mean(1); pH, pB = math.pi * out_bcd / hub_n, math.pi * in_bcd / stud_n; left = {0: 1 - math.pi / 4 * dH / pH, 3: 1 - math.pi / 4 * dB / pB}; lf = np.ones(len(T))
for k in (0, 1): lf[(body == k) & (np.abs(ctr[:, 0] - bH) < dH / 2)] = left[0]
for k in (3, 4): lf[(body == k) & (np.abs(ctr[:, 0] - bB) < dB / 2)] = left[3]
E = np.where(body == 2, 169e3, 210e3) * lf; nu = np.where(body == 2, .275, .3); Dm = np.zeros((len(T), 4, 4)); f_ = E / (1 + nu) / (1 - 2 * nu)
for i in range(3):
    for j in range(3): Dm[:, i, j] = f_ * (1 - nu if i == j else nu)
Dm[:, 3, 3] = E / 2 / (1 + nu)
Sg = np.linalg.inv(np.array([[1 / GL['E2'], -GL['v12'] / GL['E1'], -GL['v23'] / GL['E2'], 0], [-GL['v12'] / GL['E1'], 1 / GL['E1'], -GL['v13'] / GL['E1'], 0], [-GL['v23'] / GL['E2'], -GL['v13'] / GL['E1'], 1 / GL['E3'], 0], [0, 0, 0, 1 / GL['G12']]])); Dm[body == 5] = Sg      # order r, z, round, shear
ins = (body == 5) & (np.abs(ctr[:, 0] - bB) < insert_od / 2) & (ctr[:, 1] < insert_len); vs = math.pi / 4 * (insert_od ** 2 - stud_d ** 2) / insert_od / pB; vg = 1 - math.pi / 4 * insert_od / pB; Ds = np.zeros((4, 4)); Ds[1, 1] = 210e3 * vs + GL['E1'] * vg; Ds[0, 0] = Ds[2, 2] = 40e3; Ds[3, 3] = 80e3 * vs + GL['G12'] * vg; Dm[ins] = Ds      # band of inserts: steel and glass share by area along the blade; across it 40 GPa, assumed
P = X[T[:, :3]]; J = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]], 1); det = np.linalg.det(J); assert (det > 0).all(); inv = np.linalg.inv(J)
def Bmat(l1, l2):
    l0 = 1 - l1 - l2; N = np.array([l0 * (2 * l0 - 1), l1 * (2 * l1 - 1), l2 * (2 * l2 - 1), 4 * l0 * l1, 4 * l1 * l2, 4 * l2 * l0]); d = np.array([[1 - 4 * l0, 1 - 4 * l0], [4 * l1 - 1, 0], [0, 4 * l2 - 1], [4 * (l0 - l1), -4 * l1], [4 * l2, 4 * l1], [-4 * l2, 4 * (l0 - l2)]])
    g = np.einsum('eij,nj->eni', inv, d); r = np.einsum('n,en->e', N, X[T][:, :, 0]); Q = np.zeros((len(T), 4, 12)); Q[:, 0, 0::2] = g[:, :, 0]; Q[:, 1, 1::2] = g[:, :, 1]; Q[:, 2, 0::2] = N / r[:, None]; Q[:, 3, 0::2] = g[:, :, 1]; Q[:, 3, 1::2] = g[:, :, 0]; return Q, r
Ke = 0
for l1, l2 in ((1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)): Q, r = Bmat(l1, l2); Ke = Ke + np.einsum('eji,ejk,ekl->eil', Q, Dm, Q, optimize=True) * (det / 6 * r)[:, None, None]
dof = np.stack([2 * T, 2 * T + 1], 2).reshape(len(T), 12); K0 = sp.coo_matrix((Ke.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, (1, 12)).ravel())), (2 * n, 2 * n)).tocsr()
def tie(nodes, r0, z0): p = X[nodes] - [r0, z0]; A = np.zeros((2 * len(nodes), 3)); A[0::2, 0] = 1; A[0::2, 2] = p[:, 1]; A[1::2, 1] = 1; A[1::2, 2] = -p[:, 0]; C = np.zeros((3, 2 * n)); q = np.linalg.pinv(A); C[:, 2 * nodes] = q[:, 0::2]; C[:, 2 * nodes + 1] = q[:, 1::2]; return C      # best rigid motion: along r, along z, turn
nod = lambda k: np.unique(T[body == k])
class Stud:
    """A beam from its thread at height za to its nut at height zn. The seat sits at zs; a sleeve carries the nut away from it."""
    def __init__(S, d, num, r0, za, zs, zn, th_nodes, seat_nodes, waist, sgn):
        S.At = THREADS[d][1]; S.dt = 2 * math.sqrt(S.At / math.pi); S.W = math.pi / 32 * S.dt ** 3; S.nr = num / 2 / math.pi; ds = waist * d; Es = 210e3; L_ = abs(zn - za); A_, I_ = math.pi / 4 * ds ** 2, math.pi / 64 * ds ** 4; S.pre = .7 * stud_fub * S.At / 1.1; S.sgn = sgn
        lo, hi = tie(th_nodes, r0, za), np.array([[1, 0, zn - zs], [0, 1, 0], [0, 0, 1]]) @ tie(seat_nodes, r0, zs); C = np.vstack([lo, hi] if zn > za else [hi, lo]); S.C = sp.csr_matrix(C); S.up = zn > za
        a, b, c, d2, kp = 12 * Es * I_ / L_ ** 3, 6 * Es * I_ / L_ ** 2, 4 * Es * I_ / L_, 2 * Es * I_ / L_, Es * A_ / L_; k = np.zeros((6, 6)); k[np.ix_([0, 2, 3, 5], [0, 2, 3, 5])] = [[a, b, -a, b], [b, c, -b, d2], [-a, -b, a, -b], [b, d2, -b, c]]; k[np.ix_([1, 4], [1, 4])] = [[kp, -kp], [-kp, kp]]; S.k = k; S.K = S.C.T @ sp.csr_matrix(k * S.nr) @ S.C; S.F = S.C.T @ (np.array([0, 1, 0, 0, -1, 0]) * S.nr)
    def out(S, u, P): q = S.k @ (S.C @ u); N = P + q[4]; m = (q[2], q[5]) if S.up else (q[5], q[2]); return N, m[0], m[1]         # pull; bending at the thread, at the nut
    def edges(S, u, P): N, a, b = S.out(u, P); return np.array([N / S.At + g * m / S.W for m in (a, b) for g in (1, -1)])
s0 = nod(0); s3 = nod(3); s2 = nod(2); s5 = nod(5); z0t = zh - 30 * s; seH = s0[(np.abs(X[s0, 1] - Bg.zt) < 1e-6) & (np.abs(X[s0, 0] - bH) <= washer_od / 2 + .1) & (np.abs(X[s0, 0] - bH) >= dH / 2 - .1)]; thH = s2[(np.abs(X[s2, 0] - bH) <= hub_d / 2 + .1) & (X[s2, 1] <= z0t + .1) & (X[s2, 1] >= z0t - round(1.25 * hub_d) - .1)]
wB = THREADS[stud_d][4]; seB = s3[(np.abs(X[s3, 1] - zs) < 1e-6) & (np.abs(X[s3, 0] - bB) <= wB / 2 + .1) & (np.abs(X[s3, 0] - bB) >= dB / 2 - .1)]; thB = s5[(np.abs(X[s5, 0] - bB) <= stud_d / 2 + .1) & (X[s5, 1] >= thread_start - .1) & (X[s5, 1] <= thread_start + stud_engage + .1)]
SH = Stud(hub_d, hub_n, bH, z0t, Bg.zt, Bg.zt + hub_sleeve, thH, seH, hub_waist, 1); SB = Stud(stud_d, stud_n, bB, thread_start, zs, Bg.zi_bot - sleeve_l, thB, seB, stud_waist, -1); K = K0 + SH.K + SB.K
live = np.zeros(n, bool); live[np.unique(T)] = True; free = np.repeat(~(np.abs(X[:, 1] - zend) < 1e-6) & live, 2)
top = s5[np.abs(X[s5, 1] - Lg) < 1e-6]; top = top[np.argsort(X[top, 0])]; w = np.gradient(X[top, 0]) * X[top, 0]; Pull = np.zeros(2 * n); Pull[2 * top + 1] = w / w.sum(); free[2 * top] = False                                    # the shell far out stays round
Q0 = L['res_design_Nm'] * 1e3 / (math.pi * race_mid) + AX / (2 * math.pi)            # newton per radian at the rollers
pi_, pl_, jn = [np.array(q) for q in zip(*pairs)]; kc = np.zeros(len(pairs)); ctH = {0: (bH, dH, left[0]), 1: (bH, dH, left[0]), 2: (bB, dB, left[3]), 3: (bB, insert_od * 0 + dB, left[3])}
for k in range(4): m = np.where(jn == k)[0]; o = m[np.argsort(X[pi_[m], 0])]; r0, dh_, lv = ctH[k]; kc[o] = 2e5 * np.gradient(X[pi_[o], 0]) * X[pi_[o], 0] * np.where(np.abs(X[pi_[o], 0] - r0) < dh_ / 2, lv, 1)
# rollers
ns = 25; Le = roller_l - 2 * s; xs = ((np.arange(ns) + .5) / ns - .5) * Le; crown = .00035 * roller_d * np.log(1 / (1 - (2 * xs / roller_l) ** 2)); cL = 35948 * Le ** (8 / 9) / ns; zr = axial_n / 2 / math.pi
def face(k, z):
    q = nod(k); q = q[np.abs(X[q, 1] - z) < 1e-6]; q = q[np.argsort(X[q, 0])]; W = np.zeros((ns, 2 * n))
    for i, x in enumerate(race_mid + xs): j = np.searchsorted(X[q, 0], x) - 1; t = (x - X[q[j], 0]) / (X[q[j + 1], 0] - X[q[j], 0]); W[i, 2 * q[j] + 1], W[i, 2 * q[j + 1] + 1] = 1 - t, t
    return sp.csr_matrix(W)
rows_ = {'pull': face(3, Bg.z2) - face(0, Bg.z1), 'push': face(1, Bg.z4) - face(3, Bg.z3)}             # squeeze of each slice
mean_ = sp.csr_matrix(np.ones((ns, ns)) / ns)
def solve(F, st=None):
    cl, d1 = st if st else (np.ones(len(pairs), bool), {k: np.full(ns, .02) for k in rows_}); u = None
    for it in range(150):
        i, l = pi_[cl], pl_[cl]; k = kc[cl]; r_, c_, v_ = [], [], []
        for q in (0, 1): a_, b_ = 2 * i + q, 2 * l + q; r_ += [a_, b_, a_, b_]; c_ += [a_, b_, b_, a_]; v_ += [k, k, -k, -k]
        A = K + sp.coo_matrix((np.concatenate(v_), (np.concatenate(r_), np.concatenate(c_))), (2 * n, 2 * n)).tocsr(); f = F.copy()
        for nm, Wr in rows_.items():
            e = np.maximum(d1[nm] - crown, 0); kt = np.where(e > 0, cL * zr * 10 / 9 * np.maximum(e, 1e-5) ** (1 / 9), cL * zr * 1e-4); q0 = cL * zr * e ** (10 / 9) - kt * d1[nm]; A = A + Wr.T @ sp.diags(kt) @ Wr; f -= Wr.T @ q0
        un = np.zeros(2 * n); un[free] = sla.spsolve(A[free][:, free].tocsc(), f[free]); dn = {nm: Wr @ un for nm, Wr in rows_.items()}; gap = un[2 * pi_ + 1] - un[2 * pl_ + 1]; ncl = gap < 1e-9; err = max(np.abs(np.maximum(dn[k] - crown, 0) - np.maximum(d1[k] - crown, 0)).max() for k in rows_); done = (ncl == cl).all() and err < 1e-6
        cl = ncl; d1 = dn; u = un
        if done: break
    else: print('not settled', err, file=sys.stderr)
    return u, (cl, d1)
def stress(u): return np.moveaxis(np.array([np.einsum('eij,ejk,ek->ei', Dm, Bmat(*l)[0], u[dof]) for l in ((0, 0), (1, 0), (0, 1))]), 2, 0) / np.where(body < 5, lf, 1)
def vm(u): s1, s2, s3, t = stress(u); return np.sqrt(((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2) / 2 + 3 * t * t)
if FLAT: q = s3[(np.abs(X[s3, 1] - Bg.z2) < 1e-6) & (X[s3, 0] > race_mid - roller_l / 2)]; free[2 * q + 1] = False
PH, PB = SH.pre, SB.pre
for _ in range(4): u0, st = solve(SH.F * PH + SB.F * PB); PH += SH.pre - SH.out(u0, PH)[0]; PB += SB.pre - SB.out(u0, PB)[0]      # tightened until the studs carry the preload
def slope(nn, u): return float(1e3 * np.polyfit(X[nn, 0], u[2 * nn + 1], 1)[0])
fc = lambda k, z, a, b: (lambda q: q[(np.abs(X[q, 1] - z) < 1e-6) & (X[q, 0] > a) & (X[q, 0] < b)])(nod(k)); near = lambda r0, z0, k: (np.hypot(ctr[:, 0] - r0, ctr[:, 1] - z0) < 2.2 * k)
rows = []; prev = st; quick = os.environ.get('QUICK'); eH0, eB0 = SH.edges(u0, PH), SB.edges(u0, PB)
for q in ((-1, 0, .3, .6, 1) if quick else (-1, -.6, -.3, 0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1)):
    u, st = solve(SH.F * PH + SB.F * PB + Pull * q * Q0, prev); V = vm(u); nm = 'pull' if q >= 0 else 'push'; e = np.maximum(st[1][nm] - crown, 0); ql = cL * ns / Le * e ** (10 / 9); NH, NB = SH.out(u, PH)[0], SB.out(u, PB)[0]; a, b = (0, 3) if q >= 0 else (1, 3); zo, zi = (Bg.z1, Bg.z2) if q >= 0 else (Bg.z4, Bg.z3); t1, t2 = slope(fc(a, zo, *xr), u), slope(fc(b, zi, *xr), u)
    rows.append(dict(share=q, hub_stud_kN=round(NH / 1e3, 1), hub_edges=[round(float(v), 1) for v in SH.edges(u, PH)], blade_stud_kN=round(NB / 1e3, 1), blade_edges=[round(float(v), 1) for v in SB.edges(u, PB)], lip_MPa=round(float(V[:, near(rb, zo, fil)].max()), 1), nose_MPa=round(float(V[:, (body == 3) & near(nose_ri, zi, fn)].max()), 1), iron_MPa=round(float(V[:, (body == 2) & (np.abs(ctr[:, 0] - bH) > hub_d * .8) & (ctr[:, 1] < zh - 10 * s)].max()), 1), plate_MPa=round(float(V[:, body == 4].max()), 1),
        tilt_outer=round(t1, 2), tilt_inner=round(t2, 2), tilt_pad=round(slope(fc(2, zh, ri, ro), u), 2), roller_peak_over_mean=round(float(ql.max() / max(ql.sum() * Le / ns / Le, 1e-9)), 2) if ql.max() > 0 else None, roller_line_load=round(float(ql.max()), 0), closed=[round(float(np.average(st[0][jn == k], weights=kc[jn == k])), 2) for k in range(4)]))
    if q == 1: ul, Vl = u, V
at = lambda q: next(r for r in rows if r['share'] == q); kN = lambda num: Q0 * 2 * math.pi / num / 1e3; rate = lambda key, num: max(abs(np.array(at(.6)[key]) - np.array(at(0)[key]))) / (.6 * kN(num))
area = lambda pr: abs(sum((a[0] + b[0]) * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(pr, pr[1:] + pr[:1]))) / 6 * 2 * math.pi * 7.85e-9
mo = area([(ri, Bg.zt), (ro, Bg.zt), (ro, Bg.zb), (ri, Bg.zb), (ri, Bg.z4), (rb, Bg.z4), (rb, Bg.z1), (ri, Bg.z1)]) - hub_n * math.pi / 4 * dH ** 2 * ring_h * 7.85e-9; mi = area([(gear_root / 2, Bg.zi_bot), (nose_ri, Bg.zi_bot), (nose_ri, Bg.z3), (nose_ro, Bg.z3), (nose_ro, Bg.z2), (nose_ri, Bg.z2), (nose_ri, -plate_t), (gear_root / 2, -plate_t)]) - stud_n * math.pi / 4 * dB ** 2 * in_h * 7.85e-9; mc = math.pi * (collar_ro ** 2 - collar_ri ** 2) * sleeve_l * 7.85e-9 - stud_n * math.pi / 4 * dB ** 2 * sleeve_l * 7.85e-9 if collar_w else 0; mp_ = area([(plate_hole_r, 0), (root_od / 2 - 5 * s, 0), (root_od / 2 - 5 * s, -plate_t), (plate_hole_r, -plate_t)])
r1 = rows[-1]; QR = 4 * L['res_design_Nm'] * 1e3 / (2 * race_mid) / axial_n + AX / axial_n; ln = QR * 1.4 / Le * r1['roller_peak_over_mean']; press = 270.7 * math.sqrt(ln / roller_d)      # ISO 76 line contact for steel; 1.4 for the uneven circle, as in pitch_bearing.py
out = dict(tag=tag, nodes=n, mesh_mm=h0, raceway='held flat' if FLAT else 'free to tilt', blade_studs=f'{stud_n} x M{stud_d}', hub_studs=f'{hub_n} x M{hub_d}', upper_lip_mm=lip_h, lower_lip_mm=lip_lo, lip_fillet_mm=fil, nose_mm=nose_h, inner_ring_mm=in_h, plate_mm=plate_t, sleeve_mm=sleeve_l, outer_diameter_mm=out_od, land_outside_holes_mm=hub_edge, pad_mm=pad, neck_wall_mm=pocket_wall, inner_ring_t=round(mi, 2), outer_ring_t=round(mo, 2), collar_t=round(mc, 2), collar_mm=[collar_ri, collar_ro, sleeve_l], plate_t=round(mp_, 2),
           pull_per_blade_stud_kN=round(kN(stud_n), 1), pull_per_hub_stud_kN=round(kN(hub_n), 1), blade_stud_MPa_per_kN=round(float(rate('blade_edges', stud_n)), 4), hub_stud_MPa_per_kN=round(float(rate('hub_edges', hub_n)), 4), blade_stud_peak_MPa=max(max(r['blade_edges']) for r in rows), hub_stud_peak_MPa=max(max(r['hub_edges']) for r in rows), lip_peak_MPa=max(r['lip_MPa'] for r in rows), nose_peak_MPa=max(r['nose_MPa'] for r in rows), iron_peak_MPa=max(r['iron_MPa'] for r in rows), plate_peak_MPa=max(r['plate_MPa'] for r in rows), tilt_between_races_mrad=round(r1['tilt_outer'] - r1['tilt_inner'], 2), roller_end_load_over_mean=r1['roller_peak_over_mean'], roller_contact_MPa=round(press), static_factor=round((4000 / press) ** 2, 2), joints_closed_at_ultimate=r1['closed'], table=rows)
print(json.dumps({k: v for k, v in out.items() if k != 'table'}))
if not quick: [print(r) for r in rows]
if tag != 'now': Path(__file__).with_name(f'bearing_section_{tag}.json').write_text(json.dumps(out, indent=1))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.tri import Triangulation
    fig, ax = plt.subplots(1, 2, figsize=(14, 10))
    for a, sc in zip(ax, (0, 40)): Y = X + sc * ul.reshape(-1, 2); t = a.tripcolor(Triangulation(Y[:, 0], Y[:, 1], T[:, :3]), facecolors=Vl.mean(0), cmap='turbo', vmin=0, vmax=400); a.set_aspect('equal'); a.set_ylim(zf - 120, 260); a.set_xlim(rg0 - 60, ro + 40); a.set_title(f'pull at the design load, shape moved {sc} times' if sc else 'MPa at the design load')
    fig.colorbar(t, ax=ax); fig.savefig(sys.argv[2], dpi=80)
