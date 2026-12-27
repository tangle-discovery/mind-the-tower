#!/usr/bin/env python
"""Hand sums, and three small finite element checks, for the parts around the main bearing as drawn in cad/nacelle/drive.py.
Needs the CAD tools (build123d) and gmsh:  python drive_check.py      Writes drive_check.json.
Every size is read from the drawing code. The elements are six node triangles turned round the shaft axis; bolt holes are smeared, so hole edges are not in it.
All results are computed; loads come from loads.json (extreme turbulence) and from the OpenFAST gust in tables.json, 1.35 on wind and 1.1 on weight."""
import sys, os, json, math, tempfile
HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE_, '../../../cad/nacelle')); sys.dont_write_bytecode = True
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
import drive
from drive import L, S, q, v, rb, mbolt, shaft_profile, nose_profile, clamp_profile, face_xz, D
from build123d import export_brep
E_FE, E_ST, NU = 169e3, 206e3, .28                                           # ductile iron EN 1563, steel; MPa
MU = .12                                                                      # assumed, dry steel on iron
AS = {12: 84.3, 20: 245, 30: 561, 48: 1473, 64: 2676}                        # thread areas, mm2, ISO 898-1
OUT = dict(note='written by drive_check.py; forces N, lengths mm, stresses MPa', scale=S)
LD = json.load(open(os.path.join(HERE_, 'loads.json'))); GUST = json.load(open(os.path.join(HERE_, 'tables.json'))).get('gust'); LIFE = {k: rb(k) for k in ('mb1_axial_load_extreme_N', 'mb2_axial_load_extreme_N', 'clamp_ring_force_on_cone_N', 'clamp_ring_force_N', 'clamp_ring_bolts')}


def mesh(prof, h, fine=()):
    """six node triangles of a profile. fine: (station, radius, size, reach) where the net is finer"""
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); f = tempfile.mktemp('.brep'); export_brep(face_xz(*prof), f); gmsh.model.occ.importShapes(f); gmsh.model.occ.synchronize(); os.unlink(f); fs = []
    for u, r, s, reach in fine:
        b = gmsh.model.mesh.field.add('Ball'); [gmsh.model.mesh.field.setNumber(b, k, x) for k, x in dict(XCenter=u, YCenter=0, ZCenter=r, Radius=reach, Thickness=reach * 2, VIn=s, VOut=h).items()]; fs.append(b)
    if fs: m = gmsh.model.mesh.field.add('Min'); gmsh.model.mesh.field.setNumbers(m, 'FieldsList', fs); gmsh.model.mesh.field.setAsBackgroundMesh(m)
    gmsh.option.setNumber('Mesh.MeshSizeMax', h); gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0); gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2)
    t, x, _ = gmsh.model.mesh.getNodes(); idx = np.zeros(int(t.max()) + 1, int); idx[t.astype(int)] = range(len(t)); X = x.reshape(-1, 3)[:, [0, 2]]; T6 = idx[gmsh.model.mesh.getElementsByType(9)[1].astype(int)].reshape(-1, 6); B3 = idx[gmsh.model.mesh.getElementsByType(8)[1].astype(int)].reshape(-1, 3); gmsh.finalize()
    used = np.unique(T6); new = np.full(len(X), -1); new[used] = range(len(used)); return X[used], new[T6], new[B3]


GP = [(1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)]
def shape6(a, b):
    c = 1 - a - b; N = np.array([c * (2 * c - 1), a * (2 * a - 1), b * (2 * b - 1), 4 * a * c, 4 * a * b, 4 * b * c])
    return N, np.array([[-(4 * c - 1), 4 * a - 1, 0, 4 * (c - a), 4 * b, -4 * b], [-(4 * c - 1), 0, 4 * b - 1, -4 * a, 4 * a, 4 * (c - b)]])


class Ring:
    """a body of revolution under loads that are the same all round; unknowns: movement along the shaft and in radius"""
    def __init__(s, X, T, B, E, holes=None):
        """holes: function (u, r) -> share of the metal left there"""
        s.X, s.T, s.B = X, T, B; n = len(X); s.n = n; P = X[T]; nt = len(T); K = np.zeros((nt, 12, 12)); s.gp = []
        C0 = np.array([[1 - NU, NU, NU, 0], [NU, 1 - NU, NU, 0], [NU, NU, 1 - NU, 0], [0, 0, 0, .5 - NU]]) / ((1 + NU) * (1 - 2 * NU))
        for a, b in GP:
            N, dN = shape6(a, b); J = np.einsum('ik,tkj->tij', dN, P); dt = np.linalg.det(J); G = np.einsum('tij,jk->tik', np.linalg.inv(J), dN); x = np.einsum('k,tkj->tj', N, P); r = x[:, 1]; Bm = np.zeros((nt, 4, 12)); Bm[:, 0, 0::2] = G[:, 0]; Bm[:, 1, 1::2] = G[:, 1]; Bm[:, 2, 1::2] = N / r[:, None]; Bm[:, 3, 0::2] = G[:, 1]; Bm[:, 3, 1::2] = G[:, 0]
            left = holes(x[:, 0], r) if holes else np.ones(nt); w = np.abs(dt) / 6 * 2 * np.pi * r; K += np.einsum('tji,jk,tkl,t->til', Bm, C0, Bm, w * E * left); s.gp.append((Bm, C0 * E, x, w, N))
        dof = np.stack([2 * T, 2 * T + 1], -1).reshape(nt, 12); s.dof = dof; I = np.repeat(dof, 12, 1).ravel(); J_ = np.tile(dof, (1, 12)).ravel(); s.K = sp.csr_matrix((K.ravel(), (I, J_)), (2 * n, 2 * n)); s.f = np.zeros(2 * n)
    def press(s, sel, force, d=0):
        """total force spread evenly over the boundary sides picked by sel(u, r); d 0 along the shaft, 1 in radius"""
        W = np.zeros(s.n); mid = s.X[s.B[:, 2]]; ok = sel(mid[:, 0], mid[:, 1])
        for a, b, m in s.B[ok]:
            l = np.linalg.norm(s.X[a] - s.X[b]) * 2 * np.pi
            for i, c in ((a, 1 / 6), (b, 1 / 6), (m, 2 / 3)): W[i] += c * l * s.X[i, 1]
        s.f[d::2] += force * W / W.sum()
    def body(s, sel, force, d=0):
        F = np.zeros(s.n); tot = 0
        for Bm, C, x, w, N in s.gp: k = sel(x[:, 0], x[:, 1]) * w; tot += k.sum(); np.add.at(F, s.T, k[:, None] * N[None])
        s.f[d::2] += force * F / tot
    def solve(s, fix):
        """fix: list of held unknowns"""
        free = np.setdiff1d(np.arange(2 * s.n), fix); s.U = np.zeros(2 * s.n); s.U[free] = spl.spsolve(s.K[free][:, free].tocsc(), s.f[free]); s.R = s.K @ s.U - s.f; return s
    def feet(s, nodes, away):
        """nodes that can only push along the shaft: let go of every one that pulls. away +1: the ring may lift upwind, so a push is a force upwind (negative)"""
        on = set(nodes)
        for _ in range(60):
            s.solve(np.array([2 * i for i in on])); pull = [i for i in on if s.R[2 * i] * away > 1e-6]; back = [i for i in nodes if i not in on and s.U[2 * i] * away > 1e-9]
            if not pull and not back: break
            on = (on - set(pull)) | set(back)
        return np.array(sorted(on))
    def stress(s, share=None):
        """von Mises stress and the four parts at the points inside the elements"""
        o = []
        for Bm, C, x, w, N in s.gp: e = np.einsum('tij,tj->ti', Bm, s.U[s.dof]); g = e @ C.T; vm = np.sqrt(.5 * ((g[:, 0] - g[:, 1]) ** 2 + (g[:, 1] - g[:, 2]) ** 2 + (g[:, 2] - g[:, 0]) ** 2) + 3 * g[:, 3] ** 2); o.append(np.c_[x, vm, g])
        return np.vstack(o)


def proof():
    """thick pipe under inside pressure against the closed sum (Lame): the solver must be right before it is used"""
    a, b, p = 1000., 1300., 10.; R = Ring(*mesh(([(0, a), (200, a), (200, b), (0, b)], None), 40), E_ST); R.press(lambda u, r: abs(r - a) < 1, p * 2 * np.pi * a * 200, 1); R.solve(np.array([2 * i for i in range(R.n) if min(R.X[i, 0], 200 - R.X[i, 0]) < 1e-6]))
    i = np.argmin(abs(R.X[:, 1] - b) + abs(R.X[:, 0] - 100)); got = R.U[2 * i + 1]; want = p * a * a * b / (E_ST * (b * b - a * a)) * 2 * (1 - NU ** 2); return got / want


# ---------------------------------------------------------------- a) nose behind cone 2
def root():
    ms, ex, tilt = LD['masses'], LD['extreme'] + ([GUST] if GUST else []), math.radians(L.tilt); ro, ri, rs, k2, ub, uf = L.r_shoulder, L.r_nose_i, L.r_seat_i, L.u_k2[1], L.u_bed, L.u_bed - L.t_nfl
    def moment(x):
        """extreme bending moment, Nm, of everything carried by the nose about the station x, mm"""
        return max((math.hypot(c['Mtilt_Nm'] - sum(m['kg'] * 9.81 * math.cos(tilt) * c['weight_factor'] * (x * 1e-3 - m['station_m']) for m in ms), c['Myaw_Nm']), c['T_N'], c['name']) for c in ex)
    M, T, name = moment(L.u_flare); Z = math.pi / 4 * (ro ** 4 - ri ** 4) / ro; x1, x2 = L.B.u1 - L.B.pcd / 2, L.B.u2 + L.B.pcd / 2      # 45 degree rows act where their contact lines meet the axis
    F1 = moment(x2)[0] * 1e3 / (x2 - x1); Mu = F1 * (k2 - x1) * 1e-3; Zu = math.pi / 4 * (rs ** 4 - ri ** 4) / rs; pinch = LIFE['clamp_ring_bolts'] * .7 * 940 * AS[48] * S * S / LEVER(); push = pinch + LIFE['mb2_axial_load_extreme_N'] * S * S
    o = dict(case=name, moment_Nm=M, bending_and_thrust_MPa=M * 1e3 / Z + T / (math.pi * (ro ** 2 - ri ** 2)), front_row_force_N=F1, moment_in_front_of_the_shoulder_Nm=Mu, bending_and_clamp_there_MPa=Mu * 1e3 / Zu + pinch / (math.pi * (rs ** 2 - ri ** 2)), shoulder_push_N=push, shoulder_pressure_MPa=push / (math.pi * (ro ** 2 - (rs + q(20)) ** 2)))
    # the worst strip of the wall, taken as if it went all round, bedplate face held under the two stud circles (washers 2.2 d wide): on the safe side. In front of the shoulder only row 1 and the clamp pull, the rest comes in over the shoulder
    d = L.nose_bolt; rm = (rs + ri) / 2; up = 2 * Mu * 1e3 / rm + pinch; down = 2 * M * 1e3 / ((ro + ri) / 2)
    def one(pts, rad, key, corner):
        rh = pts[8][1]; R = Ring(*mesh((pts, rad), q(35), [(k2 - corner / 2, rs, q(1.5), corner + q(4)), (L.u_flare - q(10), rh, q(7), q(50)), (uf, pts[6][1], q(7), q(50)), (pts[2][0] - q(20), pts[2][1], q(6), q(60))]), E_FE)
        R.press(lambda u, r: abs(u - min(R.X[:, 0])) < 1e-3, -up); R.press(lambda u, r: (abs(u - k2) < 1e-3) & (r > rs + q(8)), up - down); held = [i for i in range(R.n) if abs(R.X[i, 0] - ub) < 1e-3 and min(abs(R.X[i, 1] - L.nose_pcd / 2), abs(R.X[i, 1] - L.nose_pcd2 / 2)) < 1.1 * d]; R.solve(np.array([2 * i for i in held]))
        s = R.stress(); near = lambda u, r, w: float(s[np.hypot(s[:, 0] - u, s[:, 1] - r) < w, 2].max()); o[key] = dict(corner_under_cone_2_MPa=near(k2 - corner / 2, rs, corner + q(20)), foot_of_the_flare_MPa=near(L.u_flare, rh, q(60)), corner_at_the_flange_MPa=near(uf, pts[6][1], q(50)), corner_in_the_bore_MPa=near(*pts[2], q(45)))
    pts, rad = nose_profile(); one(pts, rad, 'as_drawn', q(26))
    old = list(pts); old[1] = (uf - q(150), ri); old[2] = (uf + q(40), q(1395)); old[3] = (ub, q(1395)); old[7] = (old[7][0], q(1487)); old[8] = (k2, q(1487)); old[9:12] = [(k2, rs)]; one(old, {**{k: x for k, x in rad.items() if k < 9}, 1: q(200), 2: q(60), 9: q(3)}, 'bore_and_corner_as_before', q(3))
    o['allowed_MPa'] = '200: EN 1563 gives 220 MPa proof stress at 60 to 200 mm wall, over 1.1, as in analysis/rotor/hub_post.py. A corner peak may pass it once, but then has to be checked for fatigue'; return o


# ---------------------------------------------------------------- b) ring with neck, shrunk into the shaft
def front():
    b = L.r_seat_o; a = L.r_neck; c = L.r_sh; w = q(77.5); o = {}
    k = lambda d: (d / 2) / (b / E_ST * ((b * b + a * a) / (b * b - a * a) - NU) + b / E_FE * ((c * c + b * b) / (c * c - b * b) + NU))
    warm = 11.5e-6 * 10 * 2 * b; m = 1013 * S ** 3 + 780 * S ** 3 + 90 * S ** 3
    for key, d in (('least', q(1.0)), ('most', q(1.4)), ('least_shaft_10K_warmer', q(1.0) - warm)): p = k(d); o[key] = dict(tight_mm=d, pressure_MPa=p, ring_hoop_MPa=-p * 2 * b * b / (b * b - a * a), hold_N=MU * p * 2 * math.pi * b * w)
    o['weight_carried_N'] = m * 9.81; o['cover_screws_clamp_N'] = 60 * .7 * 640 * AS[12] * S * S; return o


# ---------------------------------------------------------------- c) clamp ring
def LEVER(): return LIFE['clamp_ring_force_N'] / LIFE['clamp_ring_force_on_cone_N']
def clamp():
    n, d = int(LIFE['clamp_ring_bolts']), 48; pull = .7 * 940 * AS[48] * S * S; rs, t = L.clamp_pcd / 2, L.clamp_t; pitch = 2 * math.pi * rs / n; hole = (d + 3) * S; toe = n * pull / LEVER(); arm = q(1456) - rs
    o = dict(studs=n, pull_each_N=pull, pitch_mm=pitch, pull_all_N=n * pull, on_cone_at_tightening_N=toe, on_cone_after_20_percent_loss_N=.8 * toe, front_row_push_N=dict(extreme_turbulence=LIFE['mb1_axial_load_extreme_N'] * S * S, **(dict(gust=GUST['upwind_axial_MN'] * 1e6, gust_and_nose_20K_warmer=GUST['upwind_axial_nose_20K_warmer_MN'] * 1e6) if GUST else {})))
    o['spare'] = .8 * toe / max(o['front_row_push_N'].values()); o['bending_by_hand_MPa'] = toe / (2 * math.pi * rs) * arm / (t * t / 6 * (1 - hole / pitch)); o['before_MPa'] = '783: 95 mm thick, 44 studs, no foot on the nose end; from the drawing N-201'
    o['thread_shear_nose_MPa'] = pull / (math.pi * d * S * 2.2 * d * S * .75); o['foot_on_nose_MPa'] = (n * pull - toe) / (math.pi * (L.r_heel ** 2 - L.r_nose_i ** 2))
    X = mesh(clamp_profile(), q(8)); share = lambda u, r: np.where(abs(r - rs) < hole / 2, 1 - np.sqrt(np.maximum(hole ** 2 / 4 - (r - rs) ** 2, 0)) * 2 / pitch, 1.); R = Ring(*X, E_ST, share); us = R.X[:, 0].min(); R.press(lambda u, r: (abs(u - us) < 1e-3) & (abs(r - rs) < q(37)), n * pull)
    xx = R.X; foot = [i for i in range(R.n) if abs(xx[i, 0] - L.u_nose) < 1e-3]; cone = [i for i in range(R.n) if abs(xx[i, 0] - L.u_k1[0]) < 1e-3 and q(1445) < xx[i, 1] < L.r_seat_i + q(66)]; on = R.feet(foot + cone, 1); r_ = -R.R[2 * on]; c = np.isin(on, cone); s = R.stress(); far = s[(abs(s[:, 1] - rs) < q(45)) & (s[:, 0] > L.u_k1[0] - q(20))]
    o['fe'] = dict(on_cone_share=float(r_[c].sum() / r_.sum()), by_hand_share=1 / LEVER(), middle_of_push_on_cone_r=float((r_[c] * xx[on[c], 1]).sum() / r_[c].sum()), middle_of_push_on_nose_r=float((r_[~c] * xx[on[~c], 1]).sum() / r_[~c].sum()), radial_bending_at_studs_MPa=float(far[:, 4].max()), peak_mises_away_from_feet_MPa=float(s[(s[:, 0] < L.u_k1[0] - q(12)) & (s[:, 0] > us + q(6)), 2].max()))
    b = [i for i in range(R.n) if abs(xx[i, 1] - (L.r_seat_i + q(70))) < 1e-3]; b.sort(key=lambda i: xx[i, 0]); o['fe']['seal_land_radius_change_mm'] = [float(R.U[2 * b[0] + 1]), float(R.U[2 * b[-1] + 1])]; return o


# ---------------------------------------------------------------- d) hub studs beside the seat of cup 1
def hub(n):
    d = 64; pull = .7 * 940 * AS[64] * S * S; rs = L.hub_pcd / 2; dh = d * S; deep = 2.1 * dh; pitch = 2 * math.pi * rs / n; pts, rad = shaft_profile(); u0 = L.u_hub
    o = dict(drawn=n == L.hub_n, circle_mm=L.hub_pcd, pitch_mm=pitch, pitch_over_d=pitch / dh, pull_each_N=pull, pull_all_N=n * pull, wall_hole_to_bore_mm=rs - dh / 2 - (L.r_seat_o + q(6)), wall_hole_to_seat_circle_mm=rs - dh / 2 - L.r_seat_o, hole_end_to_front_ring_mm=L.u_c1[0] - q(78) - u0 - deep, hole_end_to_seat_mm=L.u_c1[0] - u0 - deep)
    R = Ring(*mesh((pts, rad), q(28), [(u0 + deep, rs - dh / 2, q(9), q(120)), (L.u_c1[0], L.r_seat_o, q(9), q(150))]), E_FE, lambda u, r: np.where((abs(r - rs) < dh / 2) & (u < u0 + deep), 1 - np.sqrt(np.maximum(dh ** 2 / 4 - (r - rs) ** 2, 0)) * 2 / pitch, 1.))
    R.press(lambda u, r: (abs(u - u0) < 1e-3) & (abs(r - rs) < dh), n * pull); R.body(lambda u, r: ((abs(r - rs) < dh / 2 + q(6)) & (u > u0 + .1 * deep) & (u < u0 + deep)).astype(float), -n * pull); far = [2 * i for i in range(R.n) if abs(R.X[i, 0] - L.u_sh_end) < 1e-3]; R.solve(np.array(far))
    b = [i for i in range(R.n) if (abs(R.X[i, 1] - L.r_seat_o) < 1e-3) and L.u_c1[0] - q(78.1) < R.X[i, 0] < L.u_c1[1] + 1]; b.sort(key=lambda i: R.X[i, 0]); U = np.array([(R.X[i, 0], R.U[2 * i + 1]) for i in b]); at = lambda x: float(np.interp(x, U[:, 0], U[:, 1])); mouth = float(R.U[2 * np.argmin(np.hypot(R.X[:, 0] - u0, R.X[:, 1] - pts[0][1])) + 1])
    seat = U[U[:, 0] >= L.u_c1[0] - 1]; o['fe_radius_change_mm'] = dict(at_hub_face=mouth, front_ring_start=at(L.u_c1[0] - q(78)), seat_front_edge=at(L.u_c1[0]), seat_middle=at(sum(L.u_c1) / 2), seat_back_edge=at(L.u_c1[1])); o['seat_taper_mm'] = float(seat[:, 1].max() - seat[:, 1].min()); o['fit_tight_mm_on_diameter'] = [rb('mb1_outer_interference_min_mm'), rb('mb1_outer_interference_max_mm')]
    o['waves_stud_to_stud_left_at_seat'] = math.exp(-2 * math.pi / pitch * o['hole_end_to_seat_mm']); return o


if __name__ == '__main__':
    OUT['solver_check_pipe'] = proof(); assert abs(OUT['solver_check_pipe'] - 1) < .01, OUT['solver_check_pipe']
    OUT['a_nose_root'] = root(); OUT['b_front_ring'] = front(); OUT['c_clamp_ring'] = clamp(); OUT['d_hub_studs'] = {f'{n} studs': hub(n) for n in sorted({84, L.hub_n})}
    rnd = lambda x: {k: rnd(y) for k, y in x.items()} if isinstance(x, dict) else [rnd(y) for y in x] if isinstance(x, (list, tuple)) else float(f'{x:.4g}') if isinstance(x, (float, np.floating)) else x
    json.dump(rnd(OUT), open(os.path.join(HERE_, 'drive_check.json'), 'w'), indent=1); print(json.dumps(rnd(OUT), indent=1))
