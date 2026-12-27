"""Combine the unit loads of hub_fe.py into ultimate and fatigue cases and report the stresses that size the casting."""
import sys, json, math, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np
from params import *
import hub as H
FE = Path.home() / 'fe'
def cases():
    """Root loads per blade in N m and N. Ultimate: factor 1.35 on the characteristic values of the report's figure 6-1."""
    g = L['gamma_f']; Mf, Me = L['flap_char_Nm'], L['edge_gravity_range_Nm'] / 2; T3 = D['rating']['rated_torque_Nm'] / 3; Fz, W, Fx = L['centrifugal_N'], L['weight_N'], L['thrust_N'] / 3
    def c(flap, psi): return {f'{n}{k + 1}': v for k in range(3) for n, v in (('Mflap', g * flap[k] * Mf), ('Medge', g * (-T3 - Me * math.sin(psi + 2 * math.pi * k / 3))), ('Fz', g * (Fz - W * math.cos(psi + 2 * math.pi * k / 3))), ('Fx', g * flap[k] * Fx), ('Fy', g * (W * math.sin(psi + 2 * math.pi * k / 3))))}
    q = 1 - L['hub_bending_char_Nm'] / Mf; lo = L['flap_low_char_Nm'] / Mf; qr = lo + L['hub_bending_char_Nm'] / Mf      # three equal pulls cancel at the shaft: one blade at 1 and two at q bend the hub by 1 - q, which is set to the simulated hub moment
    return {'gust on all three': c((1, 1, 1), 0), 'one blade at its peak, up': c((1, q, q), 0), 'one blade at its peak, level': c((1, q, q), math.pi / 2), 'one blade at its peak, down': c((1, q, q), math.pi), 'one blade blown backwards': c((lo, qr, qr), math.pi / 2)}
def vm(s): a, b, c, d, e, f = s.T; return np.sqrt(.5 * ((a - b) ** 2 + (b - c) ** 2 + (c - a) ** 2) + 3 * (d * d + e * e + f * f))
def p1(s): m = np.empty((len(s), 3, 3), 'f4'); a, b, c, d, e, f = s.T; m[:, 0, 0], m[:, 1, 1], m[:, 2, 2] = a, b, c; m[:, 0, 1] = m[:, 1, 0] = d; m[:, 1, 2] = m[:, 2, 1] = e; m[:, 0, 2] = m[:, 2, 0] = f; w = np.linalg.eigvalsh(m); return w[:, 2], w[:, 0]
def load(tag):
    """Unit cases of blade 1 from hub_solve.py; blades 2 and 3 come from turning positions and stresses by 120 degrees on the three-fold mesh."""
    from scipy.spatial import cKDTree
    z = np.load(FE / f'hub_{tag}.npz'); J = json.loads((FE / f'hub_{tag}.json').read_text()); P_ = z['P'].astype('f8'); S1 = dict(zip([str(q) for q in z['names']], z['S'].astype('f8'))); S = {f'{k}1': v for k, v in S1.items()}; tr = cKDTree(P_)
    for k in (1, 2):
        c, d = math.cos(2 * math.pi * k / 3), math.sin(2 * math.pi * k / 3); Q = np.array([[1, 0, 0], [0, c, -d], [0, d, c]]); dist, ix = tr.query(P_ @ Q); assert dist.max() < .1, dist.max()      # the point of blade 1's picture that turns into this one
        for n_, v in S1.items():
            a, b, c_, d_, e, f = v[ix].T; m = np.empty((len(v), 3, 3)); m[:, 0, 0], m[:, 1, 1], m[:, 2, 2] = a, b, c_; m[:, 0, 1] = m[:, 1, 0] = d_; m[:, 1, 2] = m[:, 2, 1] = e; m[:, 0, 2] = m[:, 2, 0] = f
            r = np.einsum('ij,njk,lk->nil', Q, m, Q); S[f'{n_}{k + 1}'] = np.stack([r[:, 0, 0], r[:, 1, 1], r[:, 2, 2], r[:, 0, 1], r[:, 1, 2], r[:, 0, 2]], 1)
    return P_, S, J, z
# Fatigue of thick EN-GJS-400-18-LT, published: Bleicher and others, Frattura ed Integrita Strutturale 68 (2024) 371, table 4, axial, base material from a cast block:
# amplitude 157 MPa at R -1 and 99 MPa at R 0 at 1e7 turns, half of the bars surviving, scatter 1:1.23 (10 to 90%), mean stress sensitivity 0.58; 5% less per decade after the knee.
SA50, SCAT, MSENS = 157.0, 1.23, .58; SURV = 10 ** (-2 * math.log10(SCAT) / 2.563)                                     # two standard deviations down: 97.7% survive
SKIN, GF = .85, 1.265                                                       # cast skin against a machined bar, assumed, shot peened skin tests settle it; material factor 1.1 x 1.15, assumed from IEC 61400-1 practice
N25 = D['rating']['rated_rpm'] * 60 * 8766 * 25 * .85; A_ALLOW = SA50 * SURV * SKIN / GF * .95 ** max(0, math.log10(N25 / 1e7))
RP2, GAM = 220.0, 1.1                                                       # EN 1563: 0.2% proof 220 MPa for EN-GJS-400-18-LT at 60 to 200 mm wall
def regions(P_):
    """Leave out the sharp corner where ring and pad are glued: 60 mm from the pad face. The casting there is judged through the bolts."""
    skip = np.zeros(len(P_), bool)
    for k in range(3): _, Rk = H.blade_plane(k); q = P_ @ Rk; skip |= (q[:, 2] > z_hubface - 60 * s)
    skip |= P_[:, 0] > flange_x - 45 * s; return ~skip
def where(p):
    for k in range(3):
        _, Rk = H.blade_plane(k); q = p @ Rk; r = math.hypot(q[0], q[1]); a = math.degrees(math.atan2(q[1], q[0])) % 360
        if q[2] > 1500 * s and r < 3000 * s and r > 1900 * s: return f'blade {k + 1} neck, {z_hubface - q[2]:.0f} mm below the pad, r {r:.0f}, {a:.0f} deg from downwind'
    return f'shell x {p[0]:.0f} y {p[1]:.0f} z {p[2]:.0f}'
def ovality(z, c):
    """How far the bearing seat of blade 1 goes out of round and out of flat, millimetres peak to peak, once the mean, the shift and the tilt are taken out."""
    rot_ = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); X0 = z['ringX'][0]; _, Rk = H.blade_plane(0); p = X0 @ Rk; th = np.arctan2(p[:, 1], p[:, 0]); u = 0; nm = [str(q) for q in z['names']]
    for k in range(3):                                                      # load on blade k+1, seen from ring 1: turn the picture back by k blades, ring 1 becomes ring -k
        j = (-k) % 3; Q = rot_(2 * math.pi * k / 3)
        for n_ in nm: u = u + (z['ring'][j][nm.index(n_)] @ Q.T) * c.get(f'{n_}{k + 1}', 0)
    v = u @ Rk; A = np.c_[np.ones(len(th)), np.cos(th), np.sin(th)]; out = []
    for w in (v[:, 0] * np.cos(th) + v[:, 1] * np.sin(th), v[:, 2]): q, *_ = np.linalg.lstsq(np.c_[A, np.cos(2 * th), np.sin(2 * th), np.cos(3 * th), np.sin(3 * th)], w, rcond=None); g = np.linspace(0, 2 * math.pi, 181); f = q[3] * np.cos(2 * g) + q[4] * np.sin(2 * g) + q[5] * np.cos(3 * g) + q[6] * np.sin(3 * g); out.append(float(np.ptp(f)))
    return out
CPL = 3.64e-4 * 45 * s / plate_t                                               # mm per N/mm: how far a ring load of cos 2a stretches the stiffener plate (steel disc, hole 840, plane stress; bearing_section.py), scaled with its thickness. The inner ring alone gives 0.058 and is left out
def held(z, c):
    """The blade side holds the seat round: plate and inner ring push back through the radial rollers with cos 2a and sin 2a loads p on each of the three rings. Returns p in N/mm and the seat's shape before and after."""
    rot_ = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); nm = [str(q) for q in z['names']]; _, Rk = H.blade_plane(0); q = z['ringX'][0] @ Rk; th = np.arctan2(q[:, 1], q[:, 0]); M = np.linalg.pinv(np.c_[np.ones(len(th)), np.cos(th), np.sin(th), np.cos(2 * th), np.sin(2 * th), np.cos(3 * th), np.sin(3 * th)])
    def seat(n_, k, ring): j = (ring - k) % 3; v = (z['ring'][j][nm.index(n_)] @ rot_(2 * math.pi * j / 3)) @ Rk; return np.r_[(M @ (v[:, 0] * np.cos(th) + v[:, 1] * np.sin(th)))[3:5], (M @ v[:, 2])[3:5]]
    A = np.array([[seat(n_, k, ring) for k in range(3) for n_ in ('OvC', 'OvS')] for ring in range(3)]).transpose(0, 2, 1); u = np.array([sum(seat(n_, k, ring) * c.get(f'{n_}{k + 1}', 0) for k in range(3) for n_ in nm if n_[:2] != 'Ov') for ring in range(3)])
    p = -np.linalg.solve(A[:, :2].reshape(6, 6) + CPL * np.eye(6), u[:, :2].reshape(6)); w = u + A @ p; amp = lambda v: round(2 * float(np.hypot(v[:, 0], v[:, 1]).max()), 2); return p, dict(seat_out_of_round_mm=amp(w[:, :2]), seat_out_of_flat_mm=amp(w[:, 2:]), without_plate_round_mm=amp(u[:, :2]), without_plate_flat_mm=amp(u[:, 2:]), plate_load_N_per_mm=round(float(np.hypot(p[::2], p[1::2]).max())))
def run(tag, verbose=True):
    P_, S, J, z = load(tag); keep = regions(P_); out = {}
    plate = 'OvC' in [str(q) for q in z['names']] and len(z['ring']) == 3 and not os.environ.get('NOPLATE')
    for nme, c in cases().items():
        if plate: p, seat = held(z, c); c = {**c, **{f'{n_}{k + 1}': p[2 * k + i] for k in range(3) for i, n_ in enumerate(('OvC', 'OvS'))}}
        s_ = sum(S[k] * v for k, v in c.items()); v = np.where(keep, vm(s_), 0); i = int(np.argmax(v)); o = np.argsort(-v); cum = np.cumsum(z['W'][o]) / z['W'][keep].sum()
        out[nme] = dict(max_vM=round(float(v[i]), 1), top_0p1_percent=round(float(v[o][np.searchsorted(cum, .001)]), 1), where=where(P_[i]))
        q_ = np.where(keep, vm(s_), 0); top = {}
        for j in o[:6000]:
            g_ = P_[j] * [1, 0, 0] + np.array([0, np.hypot(*P_[j][1:]), 0])
            if all(np.linalg.norm(g_ - q[1]) > 400 * s for q in top.values()): top[where(P_[j])] = (round(float(v[j])), g_)
            if len(top) == 4: break
        out[nme]['worst_places'] = {k: q[0] for k, q in top.items()}
        if plate: out[nme].update(seat)
        elif len(z['ring']) == 3: out[nme]['seat_out_of_round_mm'], out[nme]['seat_out_of_flat_mm'] = [round(q, 2) for q in ovality(z, c)]
    worst = max(o['max_vM'] for o in out.values())
    # fatigue: gravity turns with the rotor, the flap swings once a turn through its equivalent range: stress range at each point from 12 azimuths
    RJ = json.loads(Path(__file__).with_name('root_joint.json').read_text()); Me, Ma = (RJ[k_]['value'] * 1e6 / 2 for k_ in ('edge_equivalent_range', 'flap_equivalent_range')); T3 = D['rating']['rated_torque_Nm'] / 3; Mm = .55 * L['flap_char_Nm']; W = L['weight_N']; hist = []      # swings from the turbulent runs, as in the root joint
    for psi in np.arange(12) * math.pi / 6:
        c = {}
        for k in range(3): p = psi + 2 * math.pi * k / 3; c.update({f'Mflap{k + 1}': Mm + Ma * math.cos(p), f'Medge{k + 1}': -T3 - Me * math.sin(p), f'Fz{k + 1}': L['centrifugal_N'] - W * math.cos(p), f'Fy{k + 1}': W * math.sin(p)})
        if plate: p, _ = held(z, c); c.update({f'{n_}{k + 1}': p[2 * k + i] for k in range(3) for i, n_ in enumerate(('OvC', 'OvS'))})
        s_ = sum(S[k] * v for k, v in c.items())
        hist.append(s_)
    hist = np.array(hist); m = hist.mean(0); amp = vm((hist[:6] - hist[6:]).reshape(-1, 6)).reshape(6, -1).max(0) / 2; mean = np.maximum(p1(m)[0], 0); use = np.where(keep, (amp + MSENS * mean) / A_ALLOW, 0); i = int(np.argmax(use)); o = np.argsort(-use); cum = np.cumsum(z['W'][o]) / z['W'][keep].sum()
    out['fatigue'] = dict(use=round(float(use[i]), 2), use_top_0p1_percent=round(float(use[o][np.searchsorted(cum, .001)]), 2), iron_over_limit_percent=round(float(100 * z['W'][(use > 1)].sum() / z['W'].sum()), 2), amplitude=round(float(amp[i]), 1), mean_principal=round(float(mean[i]), 1), allowable_amplitude_no_mean=round(A_ALLOW, 1), where=where(P_[i]))
    top = {}                                                                # the five worst places at least 700 mm apart, for the next change of shape
    for j in o[:4000]:
        if all(np.linalg.norm(P_[j] * [1, 0, 0] + np.array([0, np.hypot(*P_[j][1:]), 0]) - q[1]) > 500 * s for q in top.values()): top[where(P_[j])] = (round(float(use[j]), 2), P_[j] * [1, 0, 0] + np.array([0, np.hypot(*P_[j][1:]), 0]))
        if len(top) == 5: break
    out['fatigue']['worst_places'] = {k: v[0] for k, v in top.items()}
    r = dict(tag=tag, wall_mm=J['wall'], web_mm=J.get('web'), mass_t=round(J['mass_t'], 1), elements=J['elements'], unknowns=J['unknowns'], worst_vM=worst, use_of_proof=round(worst / (RP2 / GAM), 3), cases=out); 
    if verbose: print(json.dumps(r, indent=1))
    return r
if __name__ == '__main__':
    for t in sys.argv[1:]: run(t)
