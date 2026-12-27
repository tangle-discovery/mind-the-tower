"""Lumped thermal and air flow network of the generator, forced air in a closed loop with an air to water cooler.

Air path: fans blow cooled air into the drum inside the stator. It enters the radial ducts through the yoke and splits:
  A  through the tooth ducts into the air gap, then along the gap and the spaces between the magnets to both ends
  B  into the slit between neighbouring coils at mid slot and the channel under the wedge, then along both to the ends
Both paths leave over the end windings and return through the cooler.
All film and flow numbers are textbook smooth duct relations (Gnielinski); the rotor back is taken as insulated.
"""
import json, math, os, sys
import numpy as np
from design import *

# assumed values, each named so the README can list them
K_WALL, K_FILL, K_TURN = 0.25, 0.20, 0.25    # W/mK: mica tape wall, resin filled liner gap, turn insulation
K_LAM_AX = 1.5                               # W/mK through the stack of varnished sheets
T_IN = 40.0                                  # C, IEC 60034-1 reference coolant temperature at the cooler outlet
DP_LOOP, Q_DESIGN = 300.0, 30.0               # Pa for cooler, filter and trunking, at the design flow in m3/s: the cooler is sized for this
ETA_FAN = 0.60                               # fan and motor together
SPACER = 0.12                                # share of duct width taken by spacers
FOUL = 0.85                                  # share of the textbook film coefficient we count on


def air(T):
    TK = T + 273.15
    return dict(rho=101325 / 287.05 / TK, cp=1007.0, k=0.0263 * (TK / 300) ** 0.85, mu=1.85e-5 * (TK / 300) ** 0.72)


def film(V, dh, L, T=60.0):
    a = air(T); Re = max(a['rho'] * V * dh / a['mu'], 1.0); Pr = 0.71
    if Re < 2300: Nu, f = 3.66 + 0.065 * dh / L * Re * Pr / (1 + 0.04 * (dh / L * Re * Pr) ** (2 / 3)), 64 / Re
    else:
        f = (0.79 * math.log(Re) - 1.64) ** -2
        Nu = f / 8 * (Re - 1000) * Pr / (1 + 12.7 * math.sqrt(f / 8) * (Pr ** (2 / 3) - 1)) * (1 + (dh / L) ** (2 / 3))
    return FOUL * Nu * a['k'] / dh, f, Re


def geometry_air(g):
    n, b = g['n_duct'], g['b_duct']; Q = g['slots']; o = {}
    slit = (g['bs_top'] + g['bs_bot']) / 2 - 2 * (g['cu_x0'] + g['cu_w'] + g['t_ground']); hc = g['cu_h'] + 2 * g['t_ground']
    pitch_y = 2 * math.pi * (g['r_sb'] - g['hys'] / 2) / Q
    o['slit'] = slit; o['hc'] = hc
    o['A_yoke_duct'] = Q * n * b * pitch_y * (1 - SPACER); o['A_tooth_duct'] = Q * n * b * g['bt'] * (1 - SPACER)
    ch, wc = g['channel'], g['bs_top'] - 2 * g['wedge_foot']                 # channel under the wedge, between the wedge feet
    o['A_slit_end'] = 2 * Q * (slit * hc + ch * wc); o['dh_slit'] = 4 * (slit * hc + ch * wc) / (2 * hc + 2 * wc + 2 * ch)
    tp = 2 * math.pi * g['r_mi'] / g['poles']
    o['A_gap_end'] = 2 * (2 * math.pi * g['r_mid'] * g['gap'] + g['poles'] * (tp - g['bm']) * g['hm'])
    per = 2 * (2 * math.pi * g['r_mid'] * 2 + g['poles'] * 2 * g['hm']); o['dh_gap'] = 4 * o['A_gap_end'] / per
    packets = n + 1; o['packet'] = (g['L'] - n * b) / packets
    o['S_tooth'] = Q * 2 * n * g['bt'] * (1 - SPACER) * g['hs']; o['S_yoke'] = Q * 2 * n * pitch_y * (1 - SPACER) * g['hys']
    o['S_flank'] = Q * 2 * n * b * hc; o['S_slit'] = Q * 2 * (hc + g['cu_w'] + 2 * g['t_ground'] - g['wedge_foot']) * g['L']; o['S_wall'] = Q * 2 * hc * (g['L'] - n * b)
    o['S_tip'] = Q * g['bt'] * g['L']; o['S_mag'] = g['poles'] * (g['bm'] + 2 * g['hm']) * g['L']; o['S_bore'] = 2 * math.pi * g['r_si'] * g['L']
    o['S_end'] = Q * 2 * (g['l_turn'] / 2 - g['L']) * 2 * (g['cu_w'] + 2 * g['t_ground'] + hc) * 0.8
    return o


def flow(g, dp):
    """Flow in the two paths for a pressure dp between the drum and the end spaces."""
    o = geometry_air(g); r = air(55.0)['rho']; b2 = 2 * g['b_duct']

    def drop(QA, QB):
        q = lambda V: r * V * V / 2
        Vy = (QA + QB) / o['A_yoke_duct']; Vt = QA / o['A_tooth_duct']; Vg = QA / o['A_gap_end']; Vs = QB / o['A_slit_end']
        _, fy, _ = film(Vy, b2, g['hys']); _, ft, _ = film(Vt, b2, g['hs']); _, fg, _ = film(Vg / 2, o['dh_gap'], g['L'] / 2); dhs = o['dh_slit']; _, fs, _ = film(Vs / 2, dhs, g['L'] / 2)
        common = q(Vy) * (1.5 + fy * g['hys'] / b2)                                   # entry through the rim slots and the yoke
        # distributed inflow: exit velocity head twice (acceleration), friction one third of full length value
        return (common + q(Vt) * (1.0 + ft * g['hs'] / b2) + q(Vg) * (2 + fg * g['L'] / 2 / o['dh_gap'] / 3 + 0.5),
                common + q(Vs) * (2 + fs * g['L'] / 2 / dhs / 3 + 1.0))
    QA, QB = 10.0, 3.0
    for _ in range(300):
        a, b = drop(QA, QB); QA *= (dp / a) ** 0.25; QB *= (dp / b) ** 0.25
    return QA, QB


def solve(g, loss, dp=None, Qv=None):
    """loss in W: cu_dc (at 100 C, slot and end together), cu_ac (slot), teeth, yoke, magnet, ryoke. Give dp or total flow."""
    if dp is None:
        lo, hi = 1.0, 2e4
        for _ in range(50):
            dp = math.sqrt(lo * hi); lo, hi = (dp, hi) if sum(flow(g, dp)) < Qv else (lo, dp)
    QA, QB = flow(g, dp); o = geometry_air(g); a = air(55.0); C = lambda Q: Q * a['rho'] * a['cp']; b2 = 2 * g['b_duct']
    Vt, Vg, Vs, Vy = QA / o['A_tooth_duct'], QA / o['A_gap_end'], QB / o['A_slit_end'], (QA + QB) / o['A_yoke_duct']
    h_t = film(Vt, b2, g['hs'])[0]; h_y = film(Vy, b2, g['hys'])[0]
    h_g = film(math.hypot(Vg / 2, g['omega'] * g['rg'] / 2), 2 * g['gap'], g['L'] / 2)[0]; h_s = film(Vs / 2, o['dh_slit'], g['L'] / 2)[0]; h_e = 25.0 * FOUL
    ax = o['packet'] / 2 / (3 * K_LAM_AX)                                                # m2K/W, heat made evenly in a packet, half length
    U_td = 1 / (1 / h_t + ax); U_yd = 1 / (1 / h_y + ax)
    U_wall = 1 / (g['t_ground'] / K_WALL + g['t_liner'] / K_FILL); U_slit = 1 / (g['t_ground'] / K_WALL + 1 / h_s); U_flank = 1 / (g['t_ground'] / K_WALL + 1 / h_t); U_end = 1 / (g['t_ground'] / K_WALL + 1 / h_e)
    G = dict(wall=U_wall * o['S_wall'], slit=U_slit * o['S_slit'], flank=U_flank * o['S_flank'], end=U_end * o['S_end'], tooth=U_td * o['S_tooth'], tip=h_g * o['S_tip'], yoke=U_yd * o['S_yoke'],
             ty=29.0 * 240 * g['bt'] * g['L'] * g['kf'] / ((g['hs'] + g['hys']) / 2), mag=h_g * o['S_mag'])
    fe = 2 * g['L'] / g['l_turn']; Tc = 100.0; T = {}
    for _ in range(40):
        q_slot = loss['cu_dc'] * fe * rho_cu(Tc) / rho_cu(100) + loss['cu_ac'] * rho_cu(100) / rho_cu(Tc); q_end = loss['cu_dc'] * (1 - fe) * rho_cu(Tc) / rho_cu(100)
        # unknowns: Tcu, Ttooth, Tyoke, air after yoke, mean duct air A, gap air, slit air mean, magnet
        # copper slot and end are one node: the straight bars are the short thermal path between them
        n = 8; M = np.zeros((n, n)); b = np.zeros(n); CU, TO, YO, AY, AD, AG, AS, MA = range(n)

        def link(i, j, g_): M[i, i] += g_; M[i, j] -= g_
        CA, CB = C(QA), C(QB)
        link(CU, TO, G['wall']); link(CU, AS, G['slit']); link(CU, AD, G['flank']); link(CU, AG, G['end']); b[CU] = q_slot + q_end
        link(TO, CU, G['wall']); link(TO, AD, G['tooth']); link(TO, AG, G['tip']); link(TO, YO, G['ty']); b[TO] = loss['teeth']
        link(YO, TO, G['ty']); link(YO, AY, G['yoke']); b[YO] = loss['yoke']
        # AY: air leaving the yoke ducts; AD: air leaving the tooth ducts; AG: gap air; AS: air leaving the slit
        M[AY, AY] = CA + CB + G['yoke']; M[AY, YO] = -G['yoke']; b[AY] = (CA + CB) * T_IN
        M[AD, AD] = CA + G['tooth'] + G['flank']; M[AD, AY] = -CA; M[AD, TO] = -G['tooth']; M[AD, CU] = -G['flank']
        M[AG, AG] = CA + G['tip'] + G['mag'] + G['end']; M[AG, AD] = -CA; M[AG, TO] = -G['tip']; M[AG, MA] = -G['mag']; M[AG, CU] = -G['end']
        M[AS, AS] = CB + G['slit']; M[AS, AY] = -CB; M[AS, CU] = -G['slit']
        link(MA, AG, G['mag']); b[MA] = loss['magnet'] + loss['ryoke']
        X = np.linalg.solve(M, b); new = X[CU]
        if abs(new - Tc) < 1e-6: break
        Tc = new
    T = dict(zip(('copper', 'tooth', 'stator_yoke', 'air_after_yoke', 'air_after_tooth_ducts', 'air_gap', 'air_slit_out', 'magnet'), map(float, X)))
    # hot spot: worst strip. Spread over the height from uneven eddy loss with conduction through turn insulation, plus the gap between
    # mean and hottest axial place (slit air rises to its outlet value), plus 5 K for uneven flow between ducts
    ph = g['cu_h'] / g['Nc']; q3 = (q_slot) / (g['slots'] * 2 * g['Nc']) / g['L']      # W/m per strip
    top = loss.get('layer_peak', 1.0)                                                   # loss of the hottest strip over the mean strip
    # the hottest strip sheds its excess through both flanks: excess times wall resistance
    Gs = (U_wall + U_slit) * ph; dT_strip = (top - 1) * q3 / Gs / 1.0
    T['hot_spot'] = T['copper'] + dT_strip + 0.5 * (T['air_slit_out'] - T['air_after_yoke']) * G['slit'] / (G['slit'] + G['wall']) + 5.0
    P_all = q_slot + q_end + sum(loss[k] for k in ('teeth', 'yoke', 'magnet', 'ryoke'))
    m = (QA + QB) * a['rho']; dp_tot = dp + DP_LOOP * ((QA + QB) / Q_DESIGN) ** 2; P_fan = dp_tot * (QA + QB) / ETA_FAN
    return dict(T=T, Q_A=QA, Q_B=QB, Q=QA + QB, kg_s=m, dp_stator=dp, dp_total=dp_tot, P_fan=P_fan, heat_W=P_all, air_rise=P_all / (m * a['cp']), T_out=T_IN + P_all / (m * a['cp']),
                V=dict(yoke_duct=Vy, tooth_duct=Vt, gap_exit=Vg, slit_exit=Vs), h=dict(tooth_duct=h_t, yoke_duct=h_y, gap=h_g, slit=h_s), G_kW_K={k: v / 1e3 for k, v in G.items()}, q_copper=q_slot + q_end, slit_mm=o['slit'] * 1e3, packet_mm=o['packet'] * 1e3)


def losses_from_fe(g, frac='1'):
    with open(os.path.join(HERE, f'fe_period_{frac}.json')) as f: r = json.load(f)
    from losses import from_period
    return from_period(g, r)


if __name__ == '__main__':
    g = ours()
    try: L = losses_from_fe(g)
    except (FileNotFoundError, ImportError): L = dict(cu_dc=452e3, cu_ac=45e3, teeth=35e3, yoke=20e3, magnet=20e3, ryoke=15e3, layer_peak=1.4); print('assumed losses, no field run yet')
    rows = []
    for Q in (18, 22, 26, 30, 34):
        r = solve(g, L, Qv=Q); rows.append(r)
        print('Q %.0f m3/s  dp stator %.0f Pa  total %.0f Pa  fan %.1f kW  air rise %.1f K | copper %.0f  hot spot %.0f  tooth %.0f  yoke %.0f  magnet %.0f  gap air %.0f C' % (
            r['Q'], r['dp_stator'], r['dp_total'], r['P_fan'] / 1e3, r['air_rise'], *(r['T'][k] for k in ('copper', 'hot_spot', 'tooth', 'stator_yoke', 'magnet', 'air_gap'))))
    r = rows[3]; print({k: ({a: round(float(b), 2) for a, b in v.items()} if isinstance(v, dict) else round(float(v), 2)) for k, v in r.items()})
    base = dict(K_FILL=K_FILL, K_WALL=K_WALL, K_LAM_AX=K_LAM_AX, FOUL=FOUL, T_IN=T_IN); sens = []
    for nm, ch, q in (('as designed', {}, 1), ('liner gap not filled, 0.5 mm of air', dict(K_FILL=.03), 1), ('film coefficients 30 % lower', dict(FOUL=FOUL * .7), 1), ('sheet stack conducts half', dict(K_LAM_AX=K_LAM_AX / 2), 1),
                      ('three of four fan groups', {}, .75), ('cooler outlet at 50 C', dict(T_IN=50.0), 1), ('controller maximum, 1.1 x torque held', dict(load=1.12), 1)):
        globals().update({k: v for k, v in ch.items() if k != 'load'}); f = ch.get('load', 1.0); L2 = dict(L, cu_dc=L['cu_dc'] * f * f, cu_ac=L['cu_ac'] * f)
        s = solve(g, L2, Qv=Q_DESIGN * q); sens.append(dict(case=nm, copper=s['T']['copper'], hot_spot=s['T']['hot_spot'], magnet=s['T']['magnet'])); globals().update(base)
        print('%-42s copper %.0f  hot spot %.0f  magnet %.0f' % (nm, s['T']['copper'], s['T']['hot_spot'], s['T']['magnet']))
    json.dump(dict(design=r, sweep=rows, loss=L, sensitivity=sens), open(os.path.join(HERE, 'thermal.json'), 'w'), indent=1, default=float)
