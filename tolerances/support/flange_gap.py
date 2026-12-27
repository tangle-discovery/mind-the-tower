#!/usr/bin/env python
"""Tolerance stack of the tower base joint: two machined rings, each wavy within its flatness tolerance, laid on each other 4000 times.
What gap is left, how much bolt life it takes, and what shims do. Writes flange_gap.csv and results into analysis/support/results.json[gap_stack]."""
import csv, math, sys, pathlib
import numpy as np
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'analysis/support')); from common import results, save, layout
R = results('flange'); ARC = (30, 60, 90, 120); N, M = 4000, 360; rng = np.random.default_rng(1); L = layout(); D = L['od'](L['tb']); u1 = L['G']['flange_flatness_mm_per_m']
fe = R.get('F1_tower_base_solver_mesh6') or R.get('F1_tower_base_solver_mesh4'); G = [0, .25, .5, .75, 1, 1.5, 2, 3]; ALLOW = R['shim_above_mm']
hand = {}
for r in csv.DictReader(open(H.parent.parent / 'analysis/support/gap_fatigue.csv')):
    if r['flange'] == 'F1_tower_base': hand.setdefault(r['gap_arc_deg'], []).append(float(r['damage_25_years']))
def life(gap, arc, which): v = [fe['damage'][str(arc)][str(g)] for g in G] if which == 'solver' and fe else hand[str(arc)]; return np.exp(np.interp(gap, G, np.log(np.maximum(v, 1e-9))))
def per_metre(u): u30 = u * math.sqrt(math.pi * D / 12); return round(u30, 2), round(1.5 * u30, 2)  # flatness over 30 degrees and all round from the one over a metre: IEC 61400-6 AMD1 final draft, formulas 35 and 36
def ring(n, u30, u360):  # waves of 2 to 24 round the ring, shorter ones smaller, scaled so nine rings in ten just meet the tolerance: assumed shape, a laser scan of real rings would settle it
    k = np.arange(2, 25); A = rng.normal(size=(n, len(k), 2)) / k[None, :, None] ** 1.2; th = np.arange(M) * 2 * np.pi / M; w = A[..., 0] @ np.cos(np.outer(k, th)) + A[..., 1] @ np.sin(np.outer(k, th)); pp30 = np.max([np.ptp(np.stack([np.roll(w, -j, 1) for j in range(0, 31, 5)]), axis=0).max(1)], axis=0); pp = np.ptp(w, axis=1); f = np.maximum(pp30 / u30, pp / u360); return w / np.quantile(f, .9)
def gaps(g):  # height left under a straight edge of each arc length, worst place on the ring
    return {a: np.maximum(0, (np.roll(g, a // 2, 1) + np.roll(g, -(a // 2), 1)) / 2 - g).max(1) for a in ARC}
rows = []; out = {}
for name, u30, u360 in ((f'ours, {u1} mm a metre', *per_metre(u1)), ('common rule, 1.0 in 30 degrees, 2.0 round', 1.0, 2.0), ('loosest the draft allows, 1.4 mm a metre', *per_metre(1.4))):
    sep = ring(N, u30, u360) + ring(N, u30, u360); k = gaps(-sep)
    for shim in (False, True):
        kk = {a: np.where(v > ALLOW[str(a)], np.maximum(v - .5 * np.floor(v / .5), .05), v) if shim else v for a, v in k.items()}  # above the shim limit, the largest plate that goes in, plates in 0.5 mm steps (IEC final draft 6.7.3.3)
        d = {w: np.max([life(kk[a], a, w) for a in ARC], axis=0) for w in ('solver', 'hand')}; q = dict(rule=name, flat_30_mm=u30, flat_all_round_mm=u360, shims=shim, gap30_median_mm=float(np.median(kk[30])), gap30_95_mm=float(np.quantile(kk[30], .95)), gap90_95_mm=float(np.quantile(kk[90], .95)), needs_shims_pct=float(100 * np.mean(np.any([k[a] > ALLOW[str(a)] for a in ARC], axis=0))), joints_over_life_solver_pct=float(100 * np.mean(d['solver'] > 1)), joints_over_life_hand_pct=float(100 * np.mean(d['hand'] > 1)), damage_median_solver=float(np.median(d['solver'])), damage_95_hand=float(np.quantile(d['hand'], .95)))
        rows.append(q); out[f'{name}{" shimmed" if shim else ""}'] = q; print({k_: round(v, 3) if isinstance(v, float) else v for k_, v in q.items()})
with open(H / 'flange_gap.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0], lineterminator='\n'); w.writeheader(); w.writerows([{k_: round(v, 4) if isinstance(v, float) else v for k_, v in r.items()} for r in rows])
save('gap_stack', out)
