"""Shared by shell.py and fe.py: six unit load cases, then every real load case, fatigue and the movement at the air gap are sums of those six."""
import json, math, csv
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; g = 9810.
UNIT = ('weight', 'thrust', 'tilt', 'yaw', 'torque', 'saddle')                      # 1 g on everything; 1 MN; 10 MNm nose up; 10 MNm; 10 MNm; 1 MN of cos 2 theta round the stator bolts
LD = json.loads((ROOT / 'analysis/nacelle/bearings/loads.json').read_text())


def spread(P_, F, M, at):
    """force F and moment M at a point -> forces on the nodes P_, least squares"""
    c = P_.mean(0); r = P_ - c; M = M + np.cross(at - c, F); I = np.einsum('ij,ij->', r, r) * np.eye(3) - r.T @ r; return F / len(P_) + np.cross(np.linalg.solve(I, M), r)


def rigid(P_, U):
    """best rigid movement of a ring of nodes: (centre, shift, turn, what is left over)"""
    c = P_.mean(0); r = P_ - c; u0 = U.mean(0); I = np.einsum('ij,ij->', r, r) * np.eye(3) - r.T @ r; th = np.linalg.solve(I, np.cross(r, U - u0).sum(0)); return c, u0, th, U - u0 - np.cross(th, r)


def combos(D):
    """name -> factors on the five unit cases"""
    Q = D['rating']['rated_torque_Nm'] / 1e7; b = max(LD['bins'], key=lambda x: x['T_mean_N']); o = dict(dead=(1, 0, 0, 0, 0), rated=(1, b['T_mean_N'] / 1e6, b['Mtilt_mean_Nm'] / 1e7, 0, Q))
    for x in LD['extreme']: o[x['name'].replace('extreme turbulence ', 'gust ')] = (x['weight_factor'], x['T_N'] / 1e6, x['Mtilt_Nm'] / 1e7, x['Myaw_Nm'] / 1e7, 1.35 * Q)
    f = ROOT / 'analysis/loads/design_loads.json'                                   # OpenFAST: the extreme gust with a change of direction. The file gives the largest bending at the rotor centre but not its direction or the thrust at that moment,
    if f.exists():                                                                   # so it is turned all round, once with the largest thrust and once with none (assumed; the time series would settle it)
        q = json.loads(f.read_text())['loads']; a, b = (q[n]['ultimate_max'] for n in ('hub_bending_resultant', 'hub_thrust')); s_ = D['scale'] ** 3; m = a['value'] * 1.35 / 10 * s_
        for n, w in (('nose down', -90), ('nose down and left', -45), ('left', 0), ('nose up and left', 45), ('nose up', 90)):
            for t, th in (('', b['value'] * 1.35 * D['scale'] ** 2), (', no thrust', 0.)): o[f'gust turning, {n}{t}'] = (1.1, th, m * math.sin(math.radians(w)), m * math.cos(math.radians(w)), 1.35 * Q)
    return {k: np.array([*v_, 0], float) for k, v_ in o.items()}


def vm(s): return np.sqrt(.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3:] ** 2).sum(1))
def ten(s):
    T = np.zeros((len(s), 3, 3))
    for (a, b), j in zip(((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2)), range(6)): T[:, a, b] = T[:, b, a] = s[:, j]
    return T


def curve(material, t):
    """allowed stress amplitude at zero mean [MPa], knee, two slopes, mean stress sensitivity, words"""
    if material == 'GJS':
        Rm, Rz = 360., 200.; sw = .27 * Rm + 100; F0 = 1 - .22 * math.log10(Rz) ** .64 * math.log10(Rm) + .45 * math.log10(Rz) ** .53; F = 1 / F0; m1 = 5.5 / F ** 2 + 6; S_ = (2 / 3) * .85 * min(1, (t / 25) ** -.1)
        return sw / F * S_ / 1.265, 10 ** (6.8 - 3.6 / m1), m1, 2 * m1 - 1, (.00035 * Rm + .08) * S_ / 1.265, 'cast iron: synthetic curve of the GL 2010 wind turbine guideline, section 5.B, as the designer remembers it (the text could not be opened here; whoever holds it settles it), Rm 360 (EN 1563, wall 60 to 200 mm), as cast Rz 200, quality step 0.85, partial factor 1.265'
    return 90. / 2 * min(1, (25 / t) ** .2) * (2e6 / 5e6) ** (1 / 3) / 1.25, 5e6, 3., 5., 0., 'welded steel plate: detail class 90, slope 3 then 5, thickness (25/t)^0.2, partial factor 1.25'


def fatigue(S5, mask, material, t, years=25., f=None):
    """Damage from the spread of thrust, tilt and yaw in every wind bin. Peaks spread like a Rayleigh curve, all cycles at three times the rotor speed (assumed: the blades slice the gusts).
    Stress is taken square to the worst of six planes. Returns damage per node"""
    A = [ten(S5[i][mask]) for i in (1, 2, 3)]; W = ten(S5[0][mask]); aD, ND, m1, m2, ms, _ = curve(material, t); dirs = np.concatenate([np.linalg.eigh(A[1])[1], np.linalg.eigh(A[2])[1]], 2); n_ = lambda T: np.einsum('nki,nkl,nli->ni', dirs, T, dirs); a1, a2, a3, w = [n_(x) for x in (*A, W)]; Dm = np.zeros_like(w); x = np.linspace(.02, 6, 120)
    pdf = x * np.exp(-x * x / 2); pdf = pdf / pdf.sum()
    for b in LD['bins']:
        sd = np.sqrt((a1 * b['T_std_N'] / 1e6) ** 2 + (a2 * b['Mtilt_std_Nm'] / 1e7) ** 2 + (a3 * b['Myaw_std_Nm'] / 1e7) ** 2); mean = w + a1 * b['T_mean_N'] / 1e6 + a2 * b['Mtilt_mean_Nm'] / 1e7; cap = np.maximum(aD - ms * np.maximum(mean, 0), 3.)
        n = years * 365.25 * 86400 * b['fraction_of_time'] * 3 * b['rpm'] / 60; r = sd[..., None] * x / cap[..., None]; Dm += n / ND * (pdf * np.where(r > 1, r ** m1, r ** m2)).sum(-1)
    return Dm.max(1)


def gap_move(P_n, U_n, P_s, U_s, ax, O, us, r_gap):
    """how much rotor and stator move against each other because the flange does not stay flat. Nose bolts and stator bolts each follow their own best plane; the difference is carried out to the generator.
    us: distances of generator front and rear from the flange along the shaft (upwind). Returns mm"""
    cn, un, tn, _ = rigid(P_n, U_n); cs, u_, ts, res = rigid(P_s, U_s); O = np.asarray(O); at = lambda c, u, t, p: u + np.cross(t, p - c); o = []
    for d in us: p = O - ax * d; du = at(cn, un, tn, p) - at(cs, u_, ts, p); o.append(np.linalg.norm(du - (du @ ax) * ax))
    lean = np.linalg.norm(np.cross(tn - ts, ax)) * r_gap; warp = np.abs(res @ ax).max(); return max(o), warp


def cos2(P_, ax, up):
    """cos 2 theta round the shaft, zero at the top"""
    r = P_ - P_.mean(0); e2 = up - (up @ ax) * ax; e2 = e2 / np.linalg.norm(e2); e1 = np.cross(ax, e2); a = np.arctan2(r @ e1, r @ e2); return np.cos(2 * a)


def saddle_load(P_, ax, up): c = cos2(P_, ax, up); return 1e6 * c[:, None] / (c @ c) * ax


def saddle(P_s, U_s, U_unit, ax, up):
    """the flange of an elbow that goes oval bends into a saddle. The stator frame, bolted to it, holds it flat as far as its own stiffness goes (airgap.py).
    Returns saddle of the bare flange, with the frame on it, and what that does to the gap, all mm"""
    f = max((ROOT / 'analysis/nacelle/airgap').glob('shells_nt*.json'), key=lambda q: 'stator_saddle_force_N_per_mm' in q.read_text() and int(q.stem.split('nt')[1])); F = json.loads(f.read_text()); k = F['stator_saddle_force_N_per_mm']; c = cos2(P_s, ax, up)
    amp = lambda U: 2 * ((rigid(P_s, U)[3] @ ax) * c).mean(); free, soft = amp(U_s), abs(amp(U_unit)); w = free / (1 + k * soft / 1e6); return free, w, max(abs(F['stator']['saddle'][q]['c2']) for q in ('front', 'middle', 'rear')) * abs(w)
