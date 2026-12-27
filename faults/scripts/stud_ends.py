#!/usr/bin/env python3
"""Can the stretching tool grip? How far each big stud stands out over the seat of its nut, against what the tool asks.   python3 faults/scripts/stud_ends.py
Reads build/machine/*.npz with numpy only. The tool: Tentec Aero WTB, the maker's data sheet (Atlas Copco, TENTEC WT Data sheet R11), column "Stud Protrusion", min to max in mm: the one the rotor designer names for M64 and M48.
Sizes without a line there get the same rule, which fits all nine lines within 2 mm: washer, nut and one thread diameter."""
import pathlib
import numpy as np
O = pathlib.Path(__file__).resolve().parents[2] / 'build/machine'; NEED = {42: (83, 93), 48: (94, 104), 56: (110, 120), 64: (124, 134)}; rule = lambda d: 1.96 * d
def inst(sub, name):
    d = np.load(O / f'{sub}.npz'); out = []
    for k, n in enumerate(d['names']):
        if n == name: v = d['V'][d['voff'][k]:d['voff'][k + 1]]; out += [(v, a) for a in d['AT'][d['aoff'][k]:d['aoff'][k + 1]]]
    return out
J = [('hub to shaft', 'hub', 'hub_shaft_stud', None, 64), ('pitch bearing to hub', 'hub', 'pitch_bearing_stud', None, 64), ('blade root', 'blade', 'blade_stud_m48', 'blade_nut_washer', 48), ('nose to bedplate, inner', 'main_bearing', 'nose_stud_inner', 'nose_stud_inner_washer', 56), ('nose to bedplate, outer', 'main_bearing', 'nose_stud_outer', 'nose_stud_outer_washer', 56),
     ('stator to bedplate', 'stator', 'frame_stud', None, 56), ('drum to shaft', 'gen_rotor', 'joint_stud', 'joint_washer', 42), ('yaw ring to bedplate', 'bedplate', 'yaw_ring_stud', None, 64), ('tower top', 'bedplate', 'tower_stud', None, 72), ('pile to yellow piece', 'foundation', 'f0_stud_m80', 'f0_washer', 80)]
print(f"{'joint':26}{'studs':>6}{'size':>5}{'stands out':>11}{'tool asks':>12}{'short by':>9}")
for t, s, st, wa, d in J:
    S = inst(s, st)
    if not S: print(f'{t:26} not found'); continue
    if wa is None: over = [float(v[:, 2].max()) for v, _ in S]                  # these are drawn with z = 0 on the seat, nut and washer in one body with the stud
    else:                                                                       # seat = the face of the washer that looks into the joint
        W = [(a[:3, 3], a[:3, 2]) for _, a in inst(s, wa)]; P = np.array([p for p, _ in W]); over = []
        for v, a in S:
            ends = [a[:3, :3] @ np.array([0, 0, z]) + a[:3, 3] + a[:3, :3] @ np.array([(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, 0]) for z in (v[:, 2].max(), v[:, 2].min())]
            for e in ends:
                q = np.linalg.norm(P - e, axis=1); i = int(q.argmin()); h = (e - P[i]) @ W[i][1]
                if q[i] < 4 * d and np.linalg.norm(e - P[i] - h * W[i][1]) < d / 2: over.append(abs(float(h)))
    if not over: print(f'{t:26}{len(S):6d}  M{d}  no washer met'); continue
    lo = NEED[d][0] if d in NEED else rule(d); o = float(np.median(over)); print(f"{t:26}{len(S):6d}  M{d}{o:9.0f}{lo:9.0f}{'' if d in NEED else ' *'}{max(0, lo - o):10.0f}")
print('* no line in the sheet, the rule instead')
# the four rings between the tower's sections, and the one tensioner that is drawn beside its bolt
T = np.load(O / 'tower.npz'); solid = lambda k: (T['V'][T['voff'][k]:T['voff'][k + 1]], T['AT'][T['aoff'][k]:T['aoff'][k + 1]]); tops = []
for k, n in enumerate(T['names']):
    if n == 'joint_stud':
        v, A = solid(k); d = 72 if np.ptp(v[:, 0]) > 120 else 64; r = np.hypot(v[:, 0], v[:, 1]); end = v[:, 2].max(); seat = v[(v[:, 2] > 0) & (r > .6 * d), 2].min(); lo = NEED[d][0] if d in NEED else rule(d); z = A[0][2, 3]; tops.append(z + end)
        print(f"{f'tower ring at {z/1000:.0f} m':26}{len(A):6d}  M{d}{end - seat:9.0f}{lo:9.0f}{'' if d in NEED else ' *'}{lo - end + seat:10.0f}")
for k, n in enumerate(T['names']):
    if n == 'tensioner': v, A = solid(k); z = (v @ A[0][:3, :3].T + A[0][:3, 3])[:, 2].min(); e = min(tops, key=lambda q: abs(q - z)); print(f'the tensioner drawn at {z/1000:.0f} m holds the last {e - z:.0f} mm of its stud')
# the stator's flange: gussets between the studs
S = np.concatenate([[a[:3, 3]] for _, a in inst('stator', 'frame_stud')]); near = []; G = [(v @ a[:3, :3].T + a[:3, 3]) for v, a in inst('stator', 'flange_gusset')]; ax = inst('stator', 'frame_stud')[0][1][:3, 2]
e1 = np.cross(ax, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); F = [np.c_[w @ e1, w @ e2] for w in G]              # seen along the studs
def gap(o, W):
    """from the stud's axis to the plate: the shortest way to any line between two of its corners"""
    W = np.unique(W.round(1), axis=0) - o; W = W[np.argsort(np.hypot(*W.T))][:60]; a, b = W[:, None], W[None]; d = b - a; L = (d * d).sum(-1); t = np.where(L > 1e-6, -(a * d).sum(-1) / np.where(L > 1e-6, L, 1), 0).clip(0, 1); return float(np.linalg.norm(a + t[..., None] * d, axis=-1).min())
near = np.array([min(gap(np.array([p @ e1, p @ e2]), W) for W in sorted(F, key=lambda W: np.hypot(*(W.mean(0) - [p @ e1, p @ e2])))[:3]) for p in S])
print(f'stator: {int((near < 66).sum())} of {len(S)} studs have a gusset {near.min():.0f} mm from their axis; the M56 tool is 132 wide and needs 66')
