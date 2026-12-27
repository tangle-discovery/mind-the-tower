"""Where the iron of the ball hub sits and how hard each region works.  python analysis/rotor/hub_walls.py TAG    writes hub_walls.json"""
import sys, json, math
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / 'cad/rotor'), str(R / 'analysis/rotor')]
import numpy as np
from params import *
import hub as H, hub_post as HP
tag = sys.argv[1]; Z = np.load(HP.FE / f'hm_{tag}.npz'); X, T = Z['X'], Z['T'][Z['mat'] == 0]
def region(c):
    r = np.linalg.norm(c, axis=1); a = np.degrees(np.arccos(c[:, 0] / r)); q = np.hypot(c[:, 1], c[:, 2]); lab = np.full(len(c), 'skin', dtype=object); lab[a < rear_deg + 6] = 'rear belt'
    for k in range(3): _, Rk = H.blade_plane(k); p = c @ Rk; g = np.hypot(p[:, 0], p[:, 1]); lab[(p[:, 2] > z_hubface - pad_h - 260 * s) & (r < ball_R - hub_wall)] = 'blend from pad to skin'; lab[(p[:, 2] > z_hubface - pad_h - 5 * s) & (g < out_od / 2 + 60 * s)] = 'bearing pads'
    lab[(q < main_flange_od / 2 + 290 * s) & (c[:, 0] > flange_x - main_flange_t - 5 * s)] = 'shaft flange and its throat'; lab[(c[:, 0] < -(hub_front_x + 40 * s) + rim_d + 60 * s) & (q < manhole_r + rim_w + rim_d * .9)] = 'front collar'; return lab
P = X[T[:, :4]]; v = np.abs(np.einsum('ij,ij->i', np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), P[:, 3] - P[:, 0])) / 6 * 7.1e-9; lab = region(P.mean(1)); N, S, J, z = HP.load(tag); keep = HP.regions(N); nl = region(N); worst = np.zeros(len(N)); case = np.zeros(len(N), int); C = HP.cases()
for i, (n_, c) in enumerate(C.items()):
    p, _ = HP.held(z, c); c = {**c, **{f'{o}{k + 1}': p[2 * k + j] for k in range(3) for j, o in enumerate(('OvC', 'OvS'))}}; w = np.where(keep, HP.vm(sum(S[k] * q for k, q in c.items())), 0); m = w > worst; worst[m] = w[m]; case[m] = i
wall = {'skin': f'{hub_wall}', 'rear belt': f'{hub_wall + rear_t}', 'bearing pads': f'{pad_h} deep, {num(1e3 * (out_od / 2 + 10 * s - hub_open_r) / 1e3) if False else round(out_od / 2 + 10 * s - hub_open_r)} wide', 'blend from pad to skin': f'radius {pad_fil}', 'shaft flange and its throat': f'{main_flange_t} long, radius {relief_r} outside', 'front collar': f'{rim_d} deep, {rim_w} wide'}
out = [dict(region=k, wall_mm=wall[k], mass_t=round(float(v[lab == k].sum()), 1), peak_MPa=round(float(worst[nl == k].max())), case=list(C)[case[nl == k][np.argmax(worst[nl == k])]]) for k in wall]
(R / 'analysis/rotor/hub_walls.json').write_text(json.dumps(dict(tag=tag, mass_t=round(float(v.sum()), 1), mesh_mm=J['size'], regions=out), indent=1)); [print(o) for o in out]; print(round(v.sum(), 1))
