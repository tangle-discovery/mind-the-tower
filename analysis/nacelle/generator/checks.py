"""Outside checks of the field methods, writes fe_checks.json: strip eddies without magnets against Dowell,
magnet block eddies against the exact square plate, and torque with a thinner rotor yoke."""
import numpy as np
from design import *
from fe import Unit
from hand import ac_factor
import losses
from em2d import rated, SQ2, period, mean_point, magnet_block, RHO_MAG, out

if __name__ == '__main__':
    g = ours(); I = rated(g) * SQ2; r = {}
    a = .03; x = (np.arange(192) + .5) / 192 * a - a / 2; seg = np.broadcast_to(x[None, None, None, None, :], (1, 1, 8, 1, 192)).copy()
    r['square_block_ratio'] = magnet_block(seg, a, a, a, dict(bm=a, hm=a, L=1.0, poles=1)) * RHO_MAG / a ** 2 / (0.140577 / 4 * a * a)      # exact torsion constant of a square
    q = ours(); q['Br'] = 1e-9; p, _ = period(q, -1j * I, 12, tag='no magnets'); dc = losses.cu_dc(g, I / SQ2) / 1.015 * 2 * g['L'] / g['l_turn']
    r['strip_eddy_no_magnets_kW'] = p['P_strip_eddy'] / 1e3; r['strip_eddy_dowell_kW'] = dc * (ac_factor(g, 100.0) - 1) / 1e3; print(r, flush=True)
    r['rotor_yoke'] = []
    for h in (TAB['hyr'], (TAB['hyr'] + TAB['hsr'])):
        U = Unit(ours(hyr=h), 240, 2, 1.6); T, _, _ = mean_point(U, -1j * I, 2); r['rotor_yoke'].append(dict(mm=h * 1e3, T_MNm=abs(T.mean()) / 1e6)); print(r['rotor_yoke'][-1], flush=True)
    out('checks', r)
