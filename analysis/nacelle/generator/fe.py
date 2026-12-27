"""Two dimensional nonlinear magnetostatic model of one 18 degree unit (12 slots, 10 poles), ngsolve.

Mesh: gmsh makes one stator and one rotor sector, each with n equal steps on the circle in the middle of the gap.
Rotor step k: rotor nodes turn by k steps and merge with the stator nodes they land on. What sticks out past 18 degrees
is tied back by the periodic condition. No element ever deforms, so cogging is not mesh noise.
10 poles is an even number, so the unit is periodic, not antiperiodic.
Signs: currents and torque in motor convention. A generator has i_q < 0 and torque < 0 for turning in +theta.
"""
import math, os
import numpy as np
import gmsh
import ngsolve as ng
from ngsolve import H1, Periodic, BilinearForm, GridFunction, BSpline, CF, dx, grad, Integrate, VectorL2, x, y, sqrt, InnerProduct, TaskManager
from netgen.meshing import Mesh as NgMesh, MeshPoint, Pnt, Element2D, Element1D, FaceDescriptor
from design import *

ng.ngsglobals.msg_level = 0
ng.SetNumThreads(int(os.environ.get('FE_THREADS', '2')))
SEC = 2 * math.pi / 20
ROT = lambda a: np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])

# structural rotor steel, S355 plate: typical low carbon magnetisation, assumed (EN 10025 gives no magnetic values)
S355_H = [0, 100, 200, 300, 500, 800, 1000, 1500, 2000, 3000, 5000, 10000, 20000, 50000]
S355_B = [0, .12, .38, .65, 1.0, 1.25, 1.33, 1.46, 1.53, 1.62, 1.71, 1.85, 2.0, 2.15]


def nu_spline(H, J, kf=1.0, Js=2.03):
    """Reluctivity against B squared for a steel filling the share kf of the length."""
    H = np.array(H, float); J = np.array(J, float)
    keep = np.concatenate([[True], np.diff(np.maximum.accumulate(J)) > 1e-6]); H, J = H[keep], J[keep]
    if H[0] == 0: H, J = H[1:], J[1:]
    h0, j0 = H[-1], J[-1]; k = (J[-1] - np.interp(.6 * h0, H, J)) / math.log(1 / .6) / (Js - j0)
    he = np.geomspace(h0 * 1.2, 3e6, 24); je = Js - (Js - j0) * (h0 / he) ** k
    H, J = np.concatenate([H, he]), np.concatenate([J, je])
    B = kf * J + MU0 * H; nu = H / B
    # reluctivity must rise with B for Newton: below its minimum hold it flat
    i = int(np.argmin(nu)); nu[:i] = nu[i]
    b2 = np.concatenate([[0.0], B ** 2]); v = np.concatenate([[nu[0]], nu])
    b2f = np.concatenate([np.linspace(0, 6.5, 120), np.linspace(6.7, 60, 40)]); vf = np.interp(np.sqrt(b2f), np.sqrt(b2), v)
    return BSpline(2, [0.0] + list(b2f) + [b2f[-1]*1.0001], list(vf)), (b2f, vf)


def _mesh(kind, g, n, hf):
    """Returns nodes (N,2), triangles, region names, left/right periodic pairs, interface nodes in angle order, wall edges."""
    gmsh.initialize(['-noenv'], interruptible=False) if not gmsh.isInitialized() else None
    gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', 1)
    gmsh.model.add(kind); occ = gmsh.model.occ
    d = math.radians

    def sector(r1, r2):
        p = [occ.addPoint(r * math.cos(a), r * math.sin(a), 0) for r, a in ((r1, 0), (r2, 0), (r2, SEC), (r1, SEC))]
        c = occ.addPoint(0, 0, 0)
        l = [occ.addLine(p[0], p[1]), occ.addCircleArc(p[1], c, p[2]), occ.addLine(p[2], p[3]), occ.addCircleArc(p[3], c, p[0])]
        s = occ.addPlaneSurface([occ.addCurveLoop(l)]); occ.remove([(0, c)]); return s

    def poly(pts, ang):
        R = ROT(ang); q = [occ.addPoint(*(R @ np.array(p)), 0) for p in pts]
        return occ.addPlaneSurface([occ.addCurveLoop([occ.addLine(q[i], q[(i + 1) % len(q)]) for i in range(len(q))])])

    parts = []           # (name, tag, priority)
    if kind == 'stator':
        ts = SEC / 12
        parts += [('sfe', sector(g['r_si'], g['r_sb']), 0), ('air', sector(g['r_sb'], g['r_so']), 0), ('gap_s', sector(g['r_so'], g['r_mid']), 0)]
        rb, rt = g['r_sb'], g['r_so']
        teeth = []
        for j in range(12):
            a = (j + .5) * ts
            if g['parallel_tooth']:
                b, x1, x2, nn = g['bt'] / 2, rt - g['recess'] - g['wedge_h'], rt - g['recess'], g['wedge_notch']
                half = [(rb - .004, b), (x1, b), (x1 + nn / 2, b - nn), (x2 - nn / 2, b - nn), (x2, b), (rt + .002, b)]
                teeth.append(poly([(p[0], -p[1]) for p in half] + half[::-1], a))
                xa = rb + g['cu_y0']
                for sd, nm in ((-1, 'R'), (1, 'L')):       # sd = +1 is the side at larger angle
                    y0 = sd * (b + g['cu_x0']); y1 = sd * (b + g['cu_x0'] + g['cu_w'])
                    parts.append((f'cu{j}{nm}', poly([(xa, y0), (xa + g['cu_h'], y0), (xa + g['cu_h'], y1), (xa, y1)], a), 2))
            else:
                bs = g['bs'] / 2; Rm, Rp = ROT(-ts / 2), ROT(ts / 2)
                lo = [tuple(Rm @ np.array(p)) for p in ((rb - .004, bs), (rt + .002, bs))]
                hi = [tuple(Rp @ np.array(p)) for p in ((rt + .002, -bs), (rb - .004, -bs))]
                teeth.append(poly(lo + hi, a))
                xa = rb + g['cu_y0']
                for sd, nm in ((-1, 'R'), (1, 'L')):
                    y0 = -sd * (bs - g['cu_x0']); y1 = -sd * (bs - g['cu_x0'] - g['cu_w'])
                    parts.append((f'cu{j}{nm}', poly([(xa, y0), (xa + g['cu_h'], y0), (xa + g['cu_h'], y1), (xa, y1)], a + sd * ts / 2), 2))
        # keep only the tooth part inside the slot ring
        ring = sector(g['r_sb'], g['r_so'])
        out, _ = occ.intersect([(2, t) for t in teeth], [(2, ring)])
        parts += [('sfe', t[1], 1) for t in out]
        r_int, r_wall = g['r_mid'], g['r_si']
    else:
        tp = SEC / 10
        parts += [('gap_r', sector(g['r_mid'], g['r_mi']), 0), ('rair', sector(g['r_mi'], g['r_mo']), 0), ('rfe', sector(g['r_mo'], g['r_ro']), 0)]
        ring = sector(g['r_mi'], g['r_mo'])
        for j in range(10):
            b = g['bm'] / 2
            m = poly([(g['r_mi'] - .003, -b), (g['r_mo'] + .003, -b), (g['r_mo'] + .003, b), (g['r_mi'] - .003, b)], (j + .5) * tp)
            out, _ = occ.intersect([(2, m)], [(2, ring)], removeTool=False)
            parts.append((f'mag{j}', out[0][1], 1))
        occ.remove([(2, ring)], recursive=True)
        r_int, r_wall = g['r_mid'], g['r_ro']
    dt = [(2, p[1]) for p in parts]
    out, omap = occ.fragment(dt, []) if len(dt) > 1 else (dt, [dt])
    occ.synchronize()
    own = {}
    for (nm, _, pr), res in zip(parts, omap):
        for _, t in res:
            if t not in own or own[t][1] < pr: own[t] = (nm, pr)
    # periodic edges and interface
    left, right, arc, wall = [], [], None, []
    for _, c in gmsh.model.getEntities(1):
        lo, hi = gmsh.model.getParametrizationBounds(1, c); P = [np.array(gmsh.model.getValue(1, c, [t])[:2]) for t in (lo[0], (lo[0] + hi[0]) / 2, hi[0])]
        r = [np.hypot(*p) for p in P]; a = [math.atan2(p[1], p[0]) for p in P]
        if max(abs(v) for v in a) < 1e-9: left.append((min(r), c))
        elif max(abs(v - SEC) for v in a) < 1e-9: right.append((min(r), c))
        elif max(abs(v - r_int) for v in r) < 1e-7: arc = c
        elif max(abs(v - r_wall) for v in r) < 1e-7: wall.append(c)
    left.sort(); right.sort(); assert len(left) == len(right) and arc and wall
    ca, sa = math.cos(SEC), math.sin(SEC)
    gmsh.model.mesh.setPeriodic(1, [c for _, c in right], [c for _, c in left], [ca, -sa, 0, 0, sa, ca, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    gmsh.model.mesh.setTransfiniteCurve(arc, n + 1)
    hg = r_int * SEC / n
    if kind == 'stator':
        def size(dim, tag, X, Y, Z, lc):
            r = math.hypot(X, Y)
            if r > g['r_so'] - 1e-6: return hg
            return min(hg + .22 * (g['r_so'] - r), (6e-3 if r > g['r_sb'] else 10e-3) * hf)
    else:
        def size(dim, tag, X, Y, Z, lc):
            r = math.hypot(X, Y)
            if r < g['r_mi'] + 1e-6: return hg
            return min(hg + .22 * (r - g['r_mi']), (6.5e-3 if r < g['r_mo'] else 14e-3) * hf)
    gmsh.model.mesh.setSizeCallback(size)
    for o in ('MeshSizeExtendFromBoundary', 'MeshSizeFromPoints', 'MeshSizeFromCurvature'): gmsh.option.setNumber('Mesh.' + o, 0)
    gmsh.option.setNumber('Mesh.Algorithm', 6); gmsh.model.mesh.generate(2)
    tags, co, _ = gmsh.model.mesh.getNodes(); idx = {int(t): i for i, t in enumerate(tags)}; X = co.reshape(-1, 3)[:, :2].copy()
    tris, regs = [], []
    for _, s in gmsh.model.getEntities(2):
        et, _, nn = gmsh.model.mesh.getElements(2, s)
        for e, q in zip(et, nn):
            q = np.array([idx[int(v)] for v in q]).reshape(-1, 3); tris.append(q); regs += [own[s][0]] * len(q)
    T = np.vstack(tris)
    area = np.cross(np.c_[X[T[:, 1]] - X[T[:, 0]], np.zeros(len(T))], np.c_[X[T[:, 2]] - X[T[:, 0]], np.zeros(len(T))])[:, 2]
    T[area < 0] = T[area < 0][:, ::-1]
    th = np.arctan2(X[:, 1], X[:, 0]); r = np.hypot(X[:, 0], X[:, 1])
    L = np.where(np.abs(th) < 1e-9)[0]; Rr = np.where(np.abs(th - SEC) < 1e-9)[0]
    L = L[np.argsort(r[L])]; Rr = Rr[np.argsort(r[Rr])]; assert len(L) == len(Rr) and np.abs(r[L] - r[Rr]).max() < 1e-8
    I = np.where(np.abs(r - r_int) < 1e-7)[0]; I = I[np.argsort(th[I])]; assert len(I) == n + 1
    W = []
    for c in wall:
        _, _, nn = gmsh.model.mesh.getElements(1, c); W += [(idx[int(a)], idx[int(b)]) for a, b in np.array(nn[0]).reshape(-1, 2)]
    gmsh.model.remove()
    return X, T, regs, L, Rr, I, W


class Unit:
    """One 18 degree unit. n = steps on the gap circle over the unit (480 steps = 3.3 mm)."""

    def __init__(self, g, n=480, order=2, hf=1.0):
        self.g, self.n, self.order = g, n, order
        self.S = _mesh('stator', g, n, hf); self.R = _mesh('rotor', g, n, hf)
        self.names = sorted(set(self.S[2])) + sorted(set(self.R[2])); self.reg = {m: i + 1 for i, m in enumerate(self.names)}
        lam = MAT['lamination']; self.nu_s, self.tab_s = nu_spline(lam['H_A_m'], lam['J_T'], g['kf'])
        self.nu_r, self.tab_r = nu_spline(S355_H, np.array(S355_B) - MU0 * np.array(S355_H), 1.0, 2.12)
        self.scale = g['units'] * g['L']
        # magnetic axis of each phase in electrical angle, from the coil positions
        self.psi = [float(np.angle(sum(SENSE[j] * np.exp(1j * g['pp'] * (j + .5) * SEC / 12) for j in range(12) if PHASE[j] == ph))) for ph in range(3)]
        self.th0 = .5 * SEC / 10                         # pole 0 centre at step 0
        self.area = {}; self.warm = None; self.k = 0

    def theta_e(self, k):
        return self.g['pp'] * (self.th0 + k * SEC / self.n)

    def build(self, k):
        n = self.n; k = k % n
        Xs, Ts, ns, Ls, Rs, Is, Ws = self.S; Xr, Tr, nr, Lr, Rr, Ir, Wr = self.R
        a = k * SEC / n; Xr = Xr @ ROT(a).T
        m = NgMesh(dim=2); off = len(Xs)
        gl = np.arange(len(Xr)) + off; new = np.ones(len(Xr), bool)
        for i in range(n - k + 1): gl[Ir[i]] = Is[i + k]; new[Ir[i]] = False
        cnt = off
        for i in np.where(new)[0]: gl[i] = cnt; cnt += 1
        P = np.vstack([Xs, Xr[new]])
        pid = [m.Add(MeshPoint(Pnt(float(p[0]), float(p[1]), 0))) for p in P]
        for nm in self.names:
            i = m.Add(FaceDescriptor(surfnr=self.reg[nm], domin=self.reg[nm], domout=0, bc=1)); m.SetMaterial(self.reg[nm], nm)
        for t, nm in zip(Ts, ns): m.Add(Element2D(self.reg[nm], [pid[v] for v in t]))
        for t, nm in zip(Tr, nr): m.Add(Element2D(self.reg[nm], [pid[gl[v]] for v in t]))
        for e in Ws: m.Add(Element1D([pid[e[0]], pid[e[1]]], index=1))
        for e in Wr: m.Add(Element1D([pid[gl[e[0]]], pid[gl[e[1]]]], index=1))
        m.SetBCName(0, 'wall')
        pairs = {(int(a_), int(b_)) for a_, b_ in zip(Ls, Rs)} | {(int(gl[a_]), int(gl[b_])) for a_, b_ in zip(Lr, Rr)}
        for i in range(1, k): pairs.add((int(Is[i]), int(gl[Ir[i + n - k]])))
        for a_, b_ in sorted(pairs): m.AddPointIdentification(pid[a_], pid[b_], identnr=1, type=2)
        self.gl = gl; self.nelS = len(Ts); self.alpha = a
        mesh = ng.Mesh(m); self.nP = len(P)
        return mesh

    def _maps(self, fes, mesh):
        """Dof numbers of vertices and of edges keyed by their local (stator or rotor) node pair."""
        nv = mesh.nv; Xs = self.S[0]; inv = np.full(self.nP, -1); inv[self.gl] = np.arange(len(self.gl))
        dv = np.array([fes.GetDofNrs(ng.NodeId(ng.VERTEX, i))[0] for i in range(nv)])
        ev = np.array([[p.nr for p in e.vertices] for e in mesh.edges]); de = np.array([fes.GetDofNrs(ng.NodeId(ng.EDGE, i))[0] for i in range(len(ev))]) if self.order >= 2 else None
        ns = len(Xs); st = (ev < ns).all(1)
        ek = np.where(st[:, None], ev, inv[ev] + ns); ek.sort(axis=1)
        return dv, de, ek[:, 0].astype(np.int64) * 10 ** 7 + ek[:, 1], inv

    def _store(self, gf, fes, mesh):
        dv, de, key, _ = self._m; vec = gf.vec.FV().NumPy(); o = np.argsort(key)
        self.warm = dict(vS=vec[dv[:len(self.S[0])]].copy(), vR=vec[dv[self.gl]].copy(), key=key[o], e=vec[de[o]].copy())

    def _restore(self, gf, fes, mesh):
        W = self.warm; dv, de, key, inv = self._m; vec = gf.vec.FV().NumPy(); ns = len(self.S[0])
        val = np.empty(len(dv)); val[self.gl] = W['vR']; val[:ns] = W['vS']; vec[dv] = val
        i = np.minimum(np.searchsorted(W['key'], key), len(W['key']) - 1); ok = W['key'][i] == key; vec[de] = np.where(ok, W['e'][i], 0)

    def currents(self, k, i_dq, faulted=None):
        """Three phase coil currents (one turn carries i / a) from a d, q current in peak amperes per system phase."""
        return [(i_dq * np.exp(1j * (self.theta_e(k) - self.psi[ph]))).real for ph in range(3)]

    def solve(self, k, i_dq=0j, iabc=None, warm=None, tol=1e-3):
        g = self.g; mesh = self.build(k); iabc = self.currents(k, i_dq) if iabc is None else iabc
        fes = Periodic(H1(mesh, order=self.order, dirichlet='wall')); u, v = fes.TnT()
        J, Mx, My = {}, {}, {}
        for j in range(12):
            jc = SENSE[j] * g['Nc'] * iabc[PHASE[j]] / g['a'] / (g['cu_w'] * g['cu_h'])
            J[f'cu{j}R'] = -jc; J[f'cu{j}L'] = jc            # flux outwards through a coil is A(larger angle) - A(smaller angle)
        for j in range(10):
            a = (j + .5) * SEC / 10 + self.alpha; s = (-1) ** j * g['Br']
            Mx[f'mag{j}'] = s * math.cos(a); My[f'mag{j}'] = s * math.sin(a)
        Jz = mesh.MaterialCF(J, default=0); Bx = mesh.MaterialCF(Mx, default=0); By = mesh.MaterialCF(My, default=0)
        nu0 = 1 / MU0; num = nu0 / g['mur']
        fe_s = mesh.Materials('sfe'); fe_r = mesh.Materials('rfe'); mg = mesh.Materials('mag.*'); lin = mesh.Materials('air|gap_.*|rair|cu.*')
        b2 = InnerProduct(grad(u), grad(u))
        a = BilinearForm(fes, symmetric=False)
        a += (self.nu_s(b2) * grad(u) * grad(v)).Compile() * dx(definedon=fe_s) + (self.nu_r(b2) * grad(u) * grad(v)).Compile() * dx(definedon=fe_r)
        a += nu0 * grad(u) * grad(v) * dx(definedon=lin)
        a += num * (grad(u) * grad(v) - (Bx * grad(v)[1] - By * grad(v)[0])) * dx(definedon=mg)
        a += -Jz * v * dx(definedon=mesh.Materials('cu.*'))
        gf = GridFunction(fes); r = gf.vec.CreateVector(); w = gf.vec.CreateVector(); old = gf.vec.CreateVector()
        self._m = self._maps(fes, mesh)
        if self.warm is not None and warm is not False and abs(k - self.k) * SEC / self.n < 1.01 * SEC / 48: self._restore(gf, fes, mesh)
        fr = fes.FreeDofs()
        with TaskManager():
            a.Apply(gf.vec, r); r0 = None; hist = []
            for it in range(40):
                a.AssembleLinearization(gf.vec)
                inv = a.mat.Inverse(fr, inverse='sparsecholesky')
                w.data = inv * r; err = math.sqrt(abs(InnerProduct(w, r)))
                hist.append(err); r0 = r0 or max(err, 1e-9)
                old.data = gf.vec; t = 1.0; e_old = err
                while True:
                    gf.vec.data = old - t * w; a.Apply(gf.vec, r)
                    # merit: energy norm of the new residual in the old metric
                    w2 = inv * r; q = gf.vec.CreateVector(); q.data = w2; e = math.sqrt(abs(InnerProduct(q, r)))
                    if e < (1 - .1 * t) * e_old or t < .06: break
                    t *= .5
                if err < tol: break
            self.iters = it + 1; self.hist = hist
        self.mesh, self.fes, self.gf, self.iabc, self.k = mesh, fes, gf, iabc, k
        if self.order == 2: self._store(gf, fes, mesh)
        self.B = CF((grad(gf)[1], -grad(gf)[0]))
        return self

    # ---- results
    def linkage(self):
        """Phase linkages of one system, Wb turns, peak values of the present instant."""
        g = self.g; vals = Integrate(self.gf, self.mesh, region_wise=True)
        if not self.area:
            ar = Integrate(CF(1), self.mesh, region_wise=True); self.area = {m: ar[i] for i, m in enumerate(self.mesh.GetMaterials())}
        A = {m: vals[i] / self.area[m] for i, m in enumerate(self.mesh.GetMaterials())}
        lam = np.zeros(3)
        for j in range(12): lam[PHASE[j]] += SENSE[j] * (A[f'cu{j}L'] - A[f'cu{j}R'])
        return lam * g['Nc'] * g['L'] * (g['coils_series'] / 4)      # four coils per phase in this unit

    def dq(self, abc, k=None):
        th = self.theta_e(self.k if k is None else k)
        return 2 / 3 * sum(abc[p] * np.exp(-1j * (th - self.psi[p])) for p in range(3))

    def torque(self):
        """Arkkio: Maxwell stress averaged over the whole air gap ring, torque on the rotor of the full machine, positive in +theta."""
        g = self.g; r = sqrt(x * x + y * y); B = self.B
        br = (B[0] * x + B[1] * y) / r; bt = (-B[0] * y + B[1] * x) / r
        val = Integrate(r * br * bt, self.mesh, definedon=self.mesh.Materials('gap_s|gap_r'), order=2 * self.order)
        return -val * self.scale / (MU0 * g['gap'])       # minus: the rotor lies outside the ring

    def torque_circle(self, side='s'):
        g = self.g; r = sqrt(x * x + y * y); B = self.B
        br = (B[0] * x + B[1] * y) / r; bt = (-B[0] * y + B[1] * x) / r
        return -Integrate(r * br * bt, self.mesh, definedon=self.mesh.Materials('gap_' + side), order=2 * self.order) * self.scale / (MU0 * g['gap'] / 2)

    def radial_stress(self):
        """Mean of (Br2 - Bt2) / 2 mu0 over the gap ring, Pa: pull between rotor and stator."""
        g = self.g; r = sqrt(x * x + y * y); B = self.B
        br = (B[0] * x + B[1] * y) / r; bt = (-B[0] * y + B[1] * x) / r
        mt = self.mesh.Materials('gap_s|gap_r')
        return Integrate((br * br - bt * bt) / (2 * MU0), self.mesh, definedon=mt, order=2 * self.order) / Integrate(CF(1), self.mesh, definedon=mt)

    def at(self, cf, r, th, frame='s'):
        """Values of cf at radius r and angle th (arrays), frame 's' stator or 'r' rotor. Returns values and stator angles."""
        t = np.array(th, float).ravel() + (self.alpha if frame == 'r' else 0); r = np.broadcast_to(np.asarray(r, float), np.shape(th)).ravel()
        t = np.where((r > self.g['r_mid']) & (t < self.alpha), t + SEC, t)
        return np.array(cf(self.mesh(r * np.cos(t), r * np.sin(t)))), t

    def polar_B(self, r, th, frame='s'):
        b, t = self.at(self.B, r, th, frame)
        return b[:, 0] * np.cos(t) + b[:, 1] * np.sin(t), -b[:, 0] * np.sin(t) + b[:, 1] * np.cos(t)

    def cell_B(self):
        """Element mean field (radial, tangential), T, in mesh order: stator elements first."""
        r = sqrt(x * x + y * y); B = self.B
        with TaskManager():
            br = Integrate((B[0] * x + B[1] * y) / r, self.mesh, element_wise=True); bt = Integrate((-B[0] * y + B[1] * x) / r, self.mesh, element_wise=True)
            ar = Integrate(CF(1), self.mesh, element_wise=True)
        ar = np.array(ar); return np.array(br) / ar, np.array(bt) / ar, ar


    def torque_dq(self, i_dq):
        L = self.dq(self.linkage()); g = self.g
        return 1.5 * g['pp'] * g['nsys'] * (np.conj(L) * i_dq).imag


if __name__ == '__main__':
    import time
    for g, i in ((ours(), -1350j), (reference(), -1j * math.sqrt(2) * TAB['I'])):
        for n, hf in ((240, 1.6), (480, 1.0)):
            t = time.time(); U = Unit(g, n, 2, hf); d = n // 240
            U.solve(0, 0); L0 = U.dq(U.linkage()); r = []
            for k in (0, 1, 2, 3, 4, 5, 6, 7):          # 60 electrical degrees = 0.6 degree of rotor = 8 steps of 240
                U.solve(k * d, i); r.append((U.torque(), U.torque_dq(i), U.iters, U.dq(U.linkage())))
            T = np.array([a[0] for a in r]); Tq = np.array([a[1] for a in r])
            print(g['name'], n, 'ndof', U.fes.ndof, 'lam0 %.4f' % L0.real, 'T mean %.5g, dq %.5g, ripple pp %.3g %%' % (T.mean(), Tq.mean(), np.ptp(T) / abs(T.mean()) * 100), 'lam', np.round(np.mean([a[3] for a in r]), 4), 'its', [a[2] for a in r], '%.0f s' % (time.time() - t), flush=True)
