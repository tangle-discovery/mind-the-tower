"""Does the spinner stay on? A small frame of straight beams (hoops, ribs, struts), the shell as a stiff body on sixty rubber mounts.
Hand sums for the wall and the seams come first. python analysis/rotor/spinner_frame.py      writes spinner_frame.json, about 10 s"""
import sys, json, math
from pathlib import Path
R_ = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R_ / 'cad/rotor'))
import numpy as np
import spinner as S
for q in sys.argv[1:]: k, v = q.split('='); setattr(S, k, eval(v))      # try another size: node_deg=(10,34)
from params import *
from lib import rot
G9, GF = 9.81, 1.35
A = {}                                                                          # what was assumed, with what settles it
def assume(k, v, unit, why): A[k] = dict(value=v, unit=unit, kind='assumed', settled_by=why); return v
V50 = 70.0                                                                      # IEC 61400-1 class I: 3 s gust once in 50 years at hub height, 1.4 x 50 m/s
q50 = .5 * 1.225 * V50 ** 2
cd = assume('drag_on_the_shell', 1.0, '-', 'wind tunnel or flow run of hub and nacelle; a smooth ball has less than half, a flat drum about this')
suck = assume('suction_at_the_side', 1.25, '-', 'the same run; a ball without friction gives 1.25 at its widest circle')
Grub = assume('rubber_shear_stiffness', 1.0, 'MPa', 'the maker of the mounts; 60 Shore')
Elam = REFM = json.loads((R_ / 'reference/iea15.json').read_text())['materials']; tri = Elam['glass_triax']; foam = Elam['medium_density_foam']
E = (tri['Young Modulus E_1 [MPa]'] + tri['Young Modulus E_2 [MPa]']) / 2; Xt, Xc = tri['Tensile failure Xt_2 [MPa]'], tri['Compressive failure Xc_2 [MPa]']          # weak direction of the published glass
Rm = S.spin_R / 1e3; t = S.spin_skin / 1e3; c = S.spin_core / 1e3; out = {}
# ---- the wall by hand
p_ = GF * suck * q50; N = p_ * Rm; D_ = E * 1e6 * t * (c + t) ** 2 / 2; pcr = .1 * 4 * math.sqrt(D_ * E * 1e6 * 2 * t) / Rm ** 2
pitch_ = .29 * s; lever, toe = .53 * S.seam_h / 1e3, .45 * S.seam_h / 1e3; Fb = N * pitch_ * (1 + lever / toe); mf = N * lever; sf = 6 * mf / (S.seam_t / 1e3) ** 2 / 1e6
out['wall'] = dict(gust_pressure_kPa=round(q50 / 1e3, 2), design_suction_kPa=round(p_ / 1e3, 2), skin_stress_MPa=round(N / (2 * t) / 1e6, 1), skin_bears_MPa=round(Xt / 2.2, 1), buckles_at_times_the_wind_pressure=round(pcr / (GF * q50), 1), seam_screw_M12_kN=round(Fb / 1e3, 1), seam_screw_bears_kN=round(.9 * 800 * 84.3 / 1.25 / 1e3, 1), seam_flange_bending_MPa=round(sf, 1), seam_flange_bears_MPa=round(tri['Tensile failure Xt_1 [MPa]'] / 2.2, 1), note='skin as a ball under even suction, both skins share; buckling with a tenth of the perfect ball value; flange bends about its root, fibres of the triax laid across the seam')
# ---- the frame
nodes, kind = [], []; el = []
def nd(p): nodes.append(np.asarray(p, float)); return len(nodes) - 1
nh = 144; hoop = [[nd([S.x_hoop[h], -S.hoop_r[h] * math.sin(a), S.hoop_r[h] * math.cos(a)]) for a in np.arange(nh) * 2 * math.pi / nh] for h in (0, 1)]
for h in (0, 1): el += [(hoop[h][i], hoop[h][(i + 1) % nh], 'tube') for i in range(nh)]
near = lambda h, p: min(hoop[h], key=lambda i: np.linalg.norm(nodes[i] - p))
for k in range(3):
    Q = rot('x', math.radians(60 + 120 * k)); L_ = S.rib_line(21); a = near(0, Q @ np.array([L_[0][0], 0, S.hoop_r[0]]))
    for x, r in L_[1:-1]: b = nd(Q @ np.array([x, 0, r])); el.append((a, b, 'tube')); a = b
    el.append((a, near(1, Q @ np.array([L_[-1][0], 0, S.hoop_r[1]])), 'tube'))
feet = []
for a, b, h in S.struts(): f = nd(a * (1 + S.pin_h / np.linalg.norm(a))); feet.append(f); el.append((f, near(h, b), 'strut'))
sec = {}
for n_, d, w in (('tube', S.tube_d, S.tube_t), ('strut', S.strut_d, S.strut_t)): i_ = d - 2 * w; I = math.pi / 64 * (d ** 4 - i_ ** 4); sec[n_] = (math.pi / 4 * (d * d - i_ * i_), I, 2 * I, d / 2)
P = np.array(nodes); n = len(P); shell = n; nd_ = 6 * (n + 1); K = np.zeros((nd_, nd_)); Es, Gs = 210e3, 81e3; T_ = []
hinge = getattr(S, 'strut_pinned', False)
def local(a, b, kind):
    A_, I, J, _ = sec[kind]; L = np.linalg.norm(P[b] - P[a]); x = (P[b] - P[a]) / L; y = np.cross(x, [.31, .87, .39]); y /= np.linalg.norm(y); z = np.cross(x, y); T = np.kron(np.eye(4), np.array([x, y, z])); k = np.zeros((12, 12)); ea, gj, ei = Es * A_ / L, Gs * J / L, Es * I
    for i, j, v in ((0, 0, ea), (6, 6, ea), (0, 6, -ea), (3, 3, gj), (9, 9, gj), (3, 9, -gj)): k[i, j] = k[j, i] = v
    for v_, r_, sg in ((1, 5, 1), (2, 4, -1)):
        ix = [v_, r_, v_ + 6, r_ + 6]; m = ei / L ** 3 * np.array([[12, 6 * L * sg, -12, 6 * L * sg], [6 * L * sg, 4 * L * L, -6 * L * sg, 2 * L * L], [-12, -6 * L * sg, 12, -6 * L * sg], [6 * L * sg, 2 * L * L, -6 * L * sg, 4 * L * L]]); k[np.ix_(ix, ix)] += m
    if kind == 'strut' and hinge: i, j = [0, 1, 2, 3, 6, 7, 8, 9], [4, 5, 10, 11]; q = np.zeros((12, 12)); q[np.ix_(i, i)] = k[np.ix_(i, i)] - k[np.ix_(i, j)] @ np.linalg.solve(k[np.ix_(j, j)], k[np.ix_(j, i)]); k = q      # each end sits on a pin in a rubber bush: it hands over no bending
    return k, T
for a, b, kd in el: k, T = local(a, b, kd); ix = np.r_[6 * a:6 * a + 6, 6 * b:6 * b + 6]; K[np.ix_(ix, ix)] += T.T @ k @ T; T_.append((ix, k, T, kd))
pad = (120 * s, 110 * s, 16 * s); Ap = pad[0] * pad[1]; Sf = Ap / (2 * (pad[0] + pad[1]) * pad[2]); ks = Grub * Ap / pad[2]; kn = 3 * Grub * (1 + 1.2 * Sf ** 2) * Ap / pad[2]; mt = []
xc = 0.0                                                                       # the shell's own point, on the shaft at the blade axis
for h, m in enumerate(S.mounts):
    for i in range(m):
        an = 2 * math.pi * (i + .5) / m; p = np.array([S.x_hoop[h], -S.hoop_r[h] * math.sin(an), S.hoop_r[h] * math.cos(an)]); j = near(h, p); x = S.x_hoop[h]; sl = (S.inner_r(x + 5) - S.inner_r(x - 5)) / 10; nrm = np.array([-sl, p[1] / S.hoop_r[h], p[2] / S.hoop_r[h]]); nrm /= np.linalg.norm(nrm)
        ko = np.outer(nrm, nrm) * kn + (np.eye(3) - np.outer(nrm, nrm)) * ks; pj = P[j]; X = np.array([[0, -pj[2], pj[1]], [pj[2], 0, -pj[0]], [-pj[1], pj[0], 0]]); B = np.zeros((3, 12)); B[:, :3] = np.eye(3); B[:, 6:9] = -np.eye(3); B[:, 9:] = X; ix = np.r_[6 * j:6 * j + 6, 6 * shell:6 * shell + 6]; K[np.ix_(ix, ix)] += B.T @ ko @ B; mt.append((ix, B, ko, nrm))
def check():
    """Three tests of the solver itself: a frame moved or turned as a whole feels nothing; the feet carry what is put on; one beam bends as the textbook says."""
    r = np.zeros((nd_, 6)); 
    for i in range(n): r[6 * i:6 * i + 3, :3] = np.eye(3); r[6 * i + 3:6 * i + 6, 3:] = np.eye(3); r[6 * i:6 * i + 3, 3:] = [[0, P[i][2], -P[i][1]], [-P[i][2], 0, P[i][0]], [P[i][1], -P[i][0], 0]]
    r[6 * shell:6 * shell + 3, :3] = np.eye(3); r[6 * shell + 3:, 3:] = np.eye(3); w = np.abs(K @ r).max() / np.abs(K).max() / np.abs(r).max()
    a, b, kd = next(e for e in el if e[2] == 'strut'); kd_ = 'tube'; k, T = local(a, b, kd_); L = np.linalg.norm(P[b] - P[a]); tip = np.linalg.solve(k[6:, 6:], [0, 1e3, 0, 0, 0, 0])[1] / (1e3 * L ** 3 / 3 / Es / sec[kd_][1]); return dict(force_from_moving_it_as_a_whole=float(f'{w:.1e}'), tip_of_one_beam_over_textbook=round(float(tip), 6))
free = np.setdiff1d(np.arange(nd_), np.concatenate([np.arange(6 * f, 6 * f + 6) for f in feet])); Kf = np.linalg.inv(K[np.ix_(free, free)])
Msh = S.shell_mass() + sum(S.mounts) * S.mount_mass() + S.seam_screws() * .075 + 3 * S.collar().volume * 1150e-9 + S.hatch().volume * 1940e-9; Mfr = S.frame_mass(); lenA = sum(np.linalg.norm(P[b] - P[a]) * sec[k][0] for a, b, k in el)
def solve(F, M, g):
    """Force F and moment M on the shell in N and N mm, plus gravity g (unit vector times factor) on the frame."""
    f = np.zeros(nd_); f[6 * shell:6 * shell + 3] = F; f[6 * shell + 3:] = M
    for a, b, k in el: w = 7.85e-6 * sec[k][0] * np.linalg.norm(P[b] - P[a]) * G9 / 2 * np.asarray(g, float); f[6 * a:6 * a + 3] += w; f[6 * b:6 * b + 3] += w
    u = np.zeros(nd_); u[free] = Kf @ f[free]; sig, N_, sv = {}, 0, []
    for ix, k, T, kd in T_:
        q = k @ T @ u[ix]; A_, I, J, r = sec[kd]; m = max(math.hypot(q[4], q[5]), math.hypot(q[10], q[11])); sg = abs(q[6]) / A_ + m * r / I; sv.append((q[6] / A_, q[4:6] * r / I, q[10:12] * r / I)); sig[kd] = max(sig.get(kd, 0), sg); N_ = max(N_, abs(q[6])) if kd == 'strut' else N_
    mo = [ko @ (B @ u[ix]) for ix, B, ko, _ in mt]; ms = [abs(float(q @ nr)) for q, (_, _, _, nr) in zip(mo, mt)]; msh = [float(np.linalg.norm(q - (q @ nr) * nr)) for q, (_, _, _, nr) in zip(mo, mt)]; ft = []
    for (ix, k, T, kd), (a, b, kk) in zip(T_, el):
        if kk == 'strut': q = T.T @ (k @ T @ u[ix]); ft.append((q[:3], q[3:6], P[a] / np.linalg.norm(P[a])))
    solve.balance = np.sum([q[0] for q in ft], 0) + F
    return u, sig, N_, max(ms), max(msh), ft, sv
def foot(ft):
    """Two struts pull on one foot, 75 mm above the iron. Six screws M20 on a circle of 176: outward pull and tipping, no help from the pads pressed on. Returns the worst screw and the friction needed to stay put."""
    w, mu = 0, 0; pre = .7 * 640 * 245 / 1.1 * .8                               # pull left in a tightened M20 8.8
    for (F1, _, nr), (F2, _, _) in zip(ft[::2], ft[1::2]): F = F1 + F2; pull = -F @ nr; side = np.linalg.norm(F - (F @ nr) * nr); w = max(w, max(pull, 0) / 6 + 4 * side * S.pin_h / (6 * 176 * s)); mu = max(mu, side / max(1, 6 * pre - max(pull, 0)))
    foot.mu = mu; return w
Wsh = Msh * G9; A_front = math.pi * Rm ** 2; A_side = 2 * Rm * (S.spin_front + S.spin_back) / 1e3 * .85; xs = (S.spin_back - S.spin_front) / 2; cg = -700 * s
cases = {}
for nme, F, M, g in (('storm head on, parked', [GF * q50 * cd * A_front, 0, -GF * Wsh], [0, GF * Wsh * cg, 0], (0, 0, -GF)),
                     ('storm from the side, parked', [0, GF * q50 * cd * A_side, -GF * Wsh], [0, GF * Wsh * cg, GF * q50 * cd * A_side * xs], (0, 0, -GF)),
                     ('weight alone', [0, 0, -Wsh], [0, Wsh * cg, 0], (0, 0, -1))):
    u, sig, Ns, mn, ms, ft, sv = solve(F, M, g); us = u[6 * shell:]; tip = max(np.linalg.norm(us[:3] + np.cross(us[3:], q)) for q in ([0, 0, S.spin_R], [0, S.spin_R, 0], [S.x_nose, 0, 0], [S.spin_back, 0, S.spin_R], [S.spin_back, S.spin_R, 0]))
    cases[nme] = dict(force_on_shell_kN=[round(q / 1e3) for q in F], strut_push_or_pull_kN=round(Ns / 1e3, 1), hoop_and_rib_stress_MPa=round(sig['tube']), strut_stress_MPa=round(sig['strut']), mount_pull_kN=round(mn / 1e3, 2), mount_shear_kN=round(ms / 1e3, 2), foot_screw_kN=round(foot(ft) / 1e3, 1), friction_a_foot_needs=round(foot.mu, 3), shell_moves_mm=round(float(tip), 1))
out['frame'] = cases
# ---- once a turn: weight goes round
sv = []
for psi in np.arange(12) * math.pi / 6: d = np.array([0, math.sin(psi), -math.cos(psi)]); sv.append(solve(Wsh * d, np.cross([cg, 0, 0], Wsh * d), d)[6])
def rng(kd):
    w = 0
    for i, (a, b, k) in enumerate(el):
        if k != kd: continue
        for e_ in (1, 2):
            q = np.array([[v[i][0], *v[i][e_]] for v in sv])
            for h in np.arange(12) * math.pi / 6: l = q[:, 0] + q[:, 1] * math.cos(h) + q[:, 2] * math.sin(h); w = max(w, l.max() - l.min())
    return w
n25 = D['rating']['rated_rpm'] * 60 * 8766 * 25 * .85; bears = lambda cls: cls * (2e6 / 5e6) ** (1 / 3) * (5e6 / min(n25, 1e8)) ** (1 / 5) / 1.35
CL = dict(tube=71.0, strut=50.0) if hinge else dict(tube=36.0, strut=36.0); SW = {k: rng(k) for k in CL}
out['weight_going_round'] = dict(turns_in_25_years=float(f'{n25:.3g}'), tube_swing_MPa=round(SW['tube'], 1), tube_bears_MPa=round(bears(CL['tube']), 1), strut_swing_MPa=round(SW['strut'], 1), strut_bears_MPa=round(bears(CL['strut']), 1), how='EN 1993-1-9, slope 3 then 5, factor 1.35. ' + ('Hoops and ribs carry no weld, only bolted clamps: class 71, assumed, for rubbing under a clamp. Struts are butt welded to their eyes: class 50' if hinge else 'Tube welded onto tube: class 36'))
kx = Kf[-6:, -6:]; out['mounts'] = dict(stiffness_through_the_pad_kN_mm=round(kn / 1e3, 1), stiffness_sideways_kN_mm=round(ks / 1e3, 2), first_shake_Hz=round(math.sqrt(1 / (float(np.linalg.eigvalsh(kx[:3, :3]).max()) * Msh / 1e3)) / 2 / math.pi, 1), blades_pass_Hz=round(3 * D['rating']['rated_rpm'] / 60, 2))
s355, m12, m20 = 355 / 1.1, .9 * 800 * 84.3 / 1.25 / 1e3, .9 * 800 * 245 / 1.25 / 1e3; w = max(max(v['hoop_and_rib_stress_MPa'], v['strut_stress_MPa']) for v in cases.values()); a_, I_, _, _ = sec['strut']; Ls = max(np.linalg.norm(b - a) for a, b, h in S.struts()); eul = math.pi ** 2 * Es * I_ / Ls ** 2
out['reserves'] = dict(steel_S355=round(s355 / w, 2), strut_buckling=round(eul / 1e3 / max(v['strut_push_or_pull_kN'] for v in cases.values()), 1), mount_screw_M12_8_8=round(m12 / max(v['mount_pull_kN'] for v in cases.values()), 1), foot_screw_M20_8_8=round(m20 / max(v['foot_screw_kN'] for v in cases.values()), 2), seam_screw=round(out['wall']['seam_screw_bears_kN'] / out['wall']['seam_screw_M12_kN'], 2), seam_flange=round(out['wall']['seam_flange_bears_MPa'] / out['wall']['seam_flange_bending_MPa'], 2), weight_going_round=round(min(bears(CL[k]) / SW[k] for k in CL), 2), gap_to_the_blade=round(90 * s / max(v['shell_moves_mm'] for v in cases.values()), 1))
solve([1e5, 2e4, -3e4], [0, 0, 0], (0, 0, 0)); out['solver_checks'] = dict(check(), force_left_over_of_100_kN_N=round(float(np.linalg.norm(solve.balance)), 3)); out['masses_kg'] = dict(shell=round(Msh), frame=round(Mfr)); out['assumed'] = A; out['not_covered'] = 'ice falling from a blade onto the shell, a person standing on it, the shell\'s own bending between the mounts, lightning'
if len(sys.argv) > 1: print(sys.argv[1:], out['reserves'], 'swing', out['weight_going_round']['tube_swing_MPa'], out['weight_going_round']['strut_swing_MPa'], out['masses_kg'], out['solver_checks'], {k: (v['strut_push_or_pull_kN'], v['mount_pull_kN'], v['shell_moves_mm']) for k, v in cases.items()}); sys.exit()
json.dump(out, open(Path(__file__).with_name('spinner_frame.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
