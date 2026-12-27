"""Loss totals from the field runs, split so that part load can be scaled.

Copper: DC from resistance, strip eddies and circulating current from the field. Iron: sheet curve times a building factor.
Magnets: cosine series block solution. Rotor yoke: surface impedance. Windage: turbulent skin friction. Fan: thermal.py.
"""
import json, math, os
import numpy as np
from design import *

K_BUILD = 1.5          # cutting, pressing and rotating flux against an Epstein strip: assumed
SQ2 = math.sqrt(2)


def load(name):
    with open(os.path.join(HERE, f'fe_{name}.json')) as f: return json.load(f)


def windage(g, omega):
    """Skin friction in the gap (turbulent Couette, Bilgen and Boulos form) plus the outside of the rotor in still air."""
    rho, mu = 1.09, 1.95e-5; u = omega * g['r_mi']; Re = rho * u * g['gap'] / mu
    cm = 0.065 * (g['gap'] / g['r_so']) ** 0.3 * max(Re, 1e4) ** -0.2; cf = 0.003
    return omega * (cm * 0.5 * rho * u * u * 2 * math.pi * g['r_mi'] ** 2 * g['L'] + cf * 0.5 * rho * (omega * g['r_ro']) ** 2 * 2 * math.pi * g['r_ro'] ** 2 * g['L']) * 3   # x3 for slots and magnet spaces


def cu_dc(g, I, T_cu=100.0):
    R = rho_cu(T_cu) * g['N_series'] * g['l_turn'] / (g['A_cu_side'] / g['Nc']) / g['a']
    return 3 * I * I * R * g['nsys'] * 1.015                      # 1.5 percent for coil links and leads, assumed


def from_period(g, r, T_cu=100.0):
    I = r.get('I_rms', 0.0); lay = np.array(r['strip_eddy_by_layer']) / g['Nc']; slot = cu_dc(g, I) * 2 * g['L'] / g['l_turn'] / g['Nc']
    per = lay * g['Nc'] + slot                                       # W in each turn position over the machine
    return dict(cu_dc=cu_dc(g, I, T_cu), cu_ac=r['P_strip_eddy'] + r['P_circ_swapped'], teeth=r['P_fe_teeth'] * K_BUILD, yoke=r['P_fe_yoke'] * K_BUILD,
                magnet=r['P_mag'][str(g['mag_nt'])][str(g['mag_na'])], ryoke=r['P_ryoke'], layer_peak=float(per.max() / per.mean()) if I else 1.0, windage=windage(g, g['omega']))


def curve(points=None):
    """Efficiency against electrical power on the turbine's own speed line: tip speed ratio held below rated speed, minimum speed respected."""
    from thermal import solve, Q_DESIGN
    g = ours(); W = g['omega']; wmin = DER['rating']['min_omega_rad_s']; per = {f: from_period(g, load('period_' + f)) for f in ('0.5', '1')}; per['0'] = from_period(g, load('noload'))
    x = np.array([0, .5, 1.0]); keys = ('cu_ac', 'teeth', 'yoke', 'magnet', 'ryoke'); quad = {k: np.polyfit(x, [per[f][k] for f in ('0', '0.5', '1')], 2) for k in keys}
    cl = load('period_1')['P_fe_classical'] / (load('period_1')['P_fe_teeth'] + load('period_1')['P_fe_yoke'])
    I0 = load('rated')['I_rms']; T0 = T_RATED; rows = []
    for p in points or (.05, .1, .15, .2, .3, .4, .5, .6, .7, .8, .9, 1.0):
        w = max(wmin, W * min(1.0, p ** (1 / 3))); Pm = p * T0 * W; T = Pm / w; i = T / T0; s = w / W                         # torque is close to linear in current, see fe_sweep
        L = {k: float(max(np.polyval(quad[k], i), 0)) for k in keys}; L['cu_dc'] = cu_dc(g, I0 * i)
        L['cu_ac'] *= s ** 2; L['magnet'] *= s ** 2; L['ryoke'] *= s ** 1.5
        for k in ('teeth', 'yoke'): L[k] *= (1 - cl) * s + cl * s ** 2
        L['windage'] = windage(g, w); L['layer_peak'] = per['1']['layer_peak']; q = max(.35, i ** 1.0)                       # fans turn down with the heat, never below 35 percent flow
        th = solve(g, L, Qv=Q_DESIGN * q); Tc = th['T']['copper']; k = rho_cu(Tc) / rho_cu(100)
        L['cu_dc'] *= k; L['cu_ac'] /= k; L['fan'] = th['P_fan']; tot = sum(v for a, v in L.items() if a != 'layer_peak')
        rows.append(dict(p_shaft_MW=Pm / 1e6, omega=w, i=i, T_cu=Tc, **{k: v / 1e3 for k, v in L.items() if k != 'layer_peak'}, loss_kW=tot / 1e3, P_el_MW=(Pm - tot) / 1e6, eta=1 - tot / Pm))
    return rows


if __name__ == '__main__':
    r = curve(); [print(' '.join(f'{k} {v:.4g}' for k, v in q.items())) for q in r]; json.dump(r, open(os.path.join(HERE, 'losses.json'), 'w'), indent=1)
