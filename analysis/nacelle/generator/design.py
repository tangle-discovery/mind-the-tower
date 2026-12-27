"""Generator geometry and materials, for the published design ("ref") and for our rebuild ("ours").

Reads build/derived.json, so another rotor diameter rebuilds: lengths scale with s, the gap follows the
published rule of 1/1000 of the gap diameter, poles and slots stay. Turns per coil are chosen again so the
line voltage stays in the 3.3 kV converter class. Units: metres, amperes, tesla unless a name says otherwise.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
MU0 = 4e-7 * math.pi

RES = os.environ.get('GEN_OUT', HERE)          # where runs write; set it with GEN_DERIVED to try another rotor diameter
with open(os.environ.get('GEN_DERIVED', os.path.join(ROOT, 'build', 'derived.json'))) as f:
    DER = json.load(f)
with open(os.path.join(HERE, 'materials.json')) as f:
    MAT = json.load(f)
S = DER['scale']
T_RATED = DER['rating']['rated_torque_Nm']
W_RATED = DER['rating']['rated_omega_rad_s']
P_RATED = DER['rating']['power_W']
TMAX_RATIO = 2.17654e7 / 1.97868e7   # published controller: VS_MaxTq / VS_RtTq in the reference DISCON file

# published table 5-4 of NREL/TP-5000-75698, used for comparison and as the frozen rotor
TAB = dict(T=21.03e6, omega=0.792, f=12.6, rg=5.08, L=2.17, gap=10.16e-3, poles=200, slots=240, hys=46.52e-3,
           hyr=63.62e-3, hs=400.03e-3, bs=57.3e-3, bt=74.85e-3, hm=58.39e-3, bm=127.64e-3, V=4770.34, I=1084.55,
           R=0.16, N=320, Bg=1.06, J=3.39, A1=92.46e3, eta=0.9655, m_iron=180.95e3, m_cu=9.01e3, m_mag=24.20e3,
           hss=46.59e-3, hsr=63.69e-3)
R_SO_STEP = 5.068726  # stator outer radius in the published STEP file
RHO_CU20, ALPHA_CU, DENS_CU = 1.7241e-8, 0.00393, 8933.0   # IACS 100 %, IEC 60028
DENS_STEEL, DENS_MAG = 7850.0, 7600.0


def rho_cu(T):
    return RHO_CU20 * (1 + ALPHA_CU * (T - 20))


def magnet(grade, T):
    """Br, mu_r and the B at the knee of a grade at temperature T, from the digitised Arnold curves.
    Knee: where the intrinsic curve has fallen 5 % below its own straight line. Linear between drawn temperatures."""
    out = []
    for c in MAT['magnets'][grade]['curves']:
        H = np.array(c['H_kA_m']) * 1e3; J = np.array(c['J_T'])
        mask = H < 0.45 * H.max()
        k, br = np.polyfit(H[mask], J[mask], 1)      # J = br + k H (H positive = demagnetising)
        line = br + k * H
        i = np.argmax(J < 0.95 * line)
        hk = np.interp(0.0, [(J[i-1] - .95 * line[i-1]) * -1, (J[i] - .95 * line[i]) * -1], [H[i-1], H[i]])
        jk = np.interp(hk, H, J)
        hcj = np.interp(0, J[::-1], H[::-1])
        out.append((c['T_C'], br, 1 - k / MU0 * 1.0 if k < 0 else 1.0, jk - MU0 * hk, hk, hcj))
    a = np.array(out)
    f = lambda i: float(np.interp(T, a[:, 0], a[:, i]))
    return dict(Br=f(1), mur=f(2), Bknee=f(3), Hknee=f(4), HcJ=f(5), Tmax_drawn=float(a[-1, 0]), inside=bool(T <= a[-1, 0]))


def reference():
    g = dict(name='ref', slots=240, poles=200, L=TAB['L'], gap=TAB['gap'], r_so=R_SO_STEP, hs=TAB['hs'], bs=TAB['bs'],
             parallel_tooth=False, hys=TAB['hys'], hm=TAB['hm'], bm=TAB['bm'], hyr=TAB['hyr'] + TAB['hsr'],
             k_stack=0.97, n_duct=0, b_duct=0.0, Br=1.28, mur=1.06, wedge_notch=0.0, wedge_h=0.0, recess=0.0)
    # copper: 320 turns per phase over 80 coils = 4 turns, 1084.55/3.39 = 320 mm2 a turn; spread over the depth (not published)
    g.update(Nc=4, a=1, nsys=1, Icoil=TAB['I'], w_cu=9.0e-3, A_cu_side=4 * TAB['I'] / 3.39e6)
    g['cu_h'] = 0.36; g['cu_y0'] = 0.02; g['cu_w'] = 22e-3; g['cu_x0'] = 3e-3   # region that carries the ampere turns
    g['omega'] = TAB['omega']
    return finish(g)


def ours(s=S, Nc=None, **over):
    """Our rebuild. The rotor side stays as published except for the magnet grade; the stator slot, coil and cooling are new."""
    g = dict(name='ours', slots=240, poles=200, L=TAB['L'] * s, r_so=R_SO_STEP * s, gap=TAB['rg'] * 2 * s / 1000,
             parallel_tooth=True, bt=72e-3 * s, hys=TAB['hys'] * s, hm=TAB['hm'] * s, bm=TAB['bm'] * s,
             hyr=(TAB['hyr'] + TAB['hsr']) * s, k_stack=0.97, n_duct=36, b_duct=5e-3,
             grade='N40SH', T_mag=85.0, nsys=4, a=2)
    m = magnet(g['grade'], g['T_mag']); g['Br'] = m['Br']; g['mur'] = m['mur']
    # insulation does not scale: it follows the voltage
    g.update(t_ground=2.0e-3, t_turn=0.4e-3, t_liner=0.5e-3, t_bottom=1.5e-3, r_corner=1.0e-3)
    g.update(wedge_h=8e-3 * s, wedge_notch=4e-3 * s, recess=2e-3 * s)
    # air channel between coil and wedge: keeps the wide strips out of the magnet field that enters the open slot, and carries air
    g.update(channel=14e-3 * s, wedge_foot=5e-3 * s, mag_nt=4, mag_na=50, w_strip=None, h_stack=104e-3 * s, n_sub=2, t_sub=0.1e-3)
    g.update(over)
    if Nc is None:                                  # most turns that keep the hand line voltage at rated below 3.1 kV: leaves 1.1 x speed inside 3.3 kV
        from hand import machine
        Nc = next(n for n in range(30, 3, -1) if machine(ours(s, n, **over), T_RATED)['V_line'] < 3100)
    g['Nc'] = Nc
    # a turn is n_sub strips lying on each other, swapped in the link between the two coils of a pair
    g['h_strip'] = g['h_stack'] / g['Nc'] / g['n_sub']
    g['turn_pitch'] = g['n_sub'] * (g['h_strip'] + g['t_sub']) + g['t_turn']
    g['cu_h'] = g['Nc'] * g['turn_pitch']
    g['cu_y0'] = g['t_bottom'] + g['t_ground']
    g['cu_x0'] = g['t_liner'] + g['t_ground']
    g['hs'] = g['cu_y0'] + g['cu_h'] + g['t_ground'] + g['channel'] + g['wedge_h'] + g['recess']
    if g['w_strip'] is None:                        # widest strip, in half millimetres, that leaves a 4 mm slit at the slot bottom
        room = 2 * math.pi * (g['r_so'] - g['hs']) / g['slots'] - g['bt'] - 2 * (g['cu_x0'] + g['t_ground']) - 4e-3 * s
        g['w_strip'] = round(room / 2 * 2000) / 2000
    g['cu_w'] = g['w_strip']
    g['A_strip'] = g['w_strip'] * g['h_strip'] - (4 - math.pi) * g['r_corner'] ** 2
    g['A_cu_side'] = g['A_strip'] * g['n_sub'] * g['Nc']
    g['omega'] = W_RATED * (1.0 if s == S else S / s)
    return finish(g)


def check(g, J_A_mm2, B_tooth):
    """Stops the build when the scaled machine leaves the range the cooling and the steel were worked out for."""
    bad = []
    if J_A_mm2 > 2.9: bad.append(f'current density {J_A_mm2:.2f} A/mm2 is above 2.9, the most the air cooling holds: the rotor is small for this power, so lengthen the stack or widen the gap radius')
    if B_tooth > 1.65: bad.append(f'tooth field {B_tooth:.2f} T at no load is above 1.65')
    if g['bs_bot'] - 2 * (g['cu_x0'] + g['cu_w'] + g['t_ground']) < 2.5e-3: bad.append('slit between coils below 2.5 mm')
    if bad: raise SystemExit('generator: ' + '; '.join(bad))


def finish(g):
    Q, P = g['slots'], g['poles']
    g['pp'] = P // 2
    g['units'] = 20
    g['r_mi'] = g['r_so'] + g['gap']; g['r_mo'] = g['r_mi'] + g['hm']; g['r_ro'] = g['r_mo'] + g['hyr']
    g['r_sb'] = g['r_so'] - g['hs']; g['r_si'] = g['r_sb'] - g['hys']; g['r_mid'] = g['r_so'] + g['gap'] / 2
    g['rg'] = g['r_mid']
    pitch = lambda r: 2 * math.pi * r / Q
    if g['parallel_tooth']:
        g['bs_top'] = pitch(g['r_so']) - g['bt']; g['bs_bot'] = pitch(g['r_sb']) - g['bt']; g['bs'] = (g['bs_top'] + g['bs_bot']) / 2
    else:
        g['bs_top'] = g['bs_bot'] = g['bs']; g['bt'] = pitch(g['r_so']) - g['bs']
    g['kf'] = g['k_stack'] * (1 - g['n_duct'] * g['b_duct'] / g['L'])   # iron share of the length
    g['coils_per_phase'] = Q // 3
    g['coils_series'] = Q // 3 // g['nsys'] // g['a']
    g['N_series'] = g['coils_series'] * g['Nc']                       # turns in series per phase of one system
    g['f'] = g['omega'] * g['pp'] / (2 * math.pi)
    # end winding: straight run past the stack, then a half circle about the tooth centre line
    g['end_straight'] = 12e-3
    ri = g['bt'] / 2 + g['cu_x0']
    g['r_end_in'] = ri
    g['l_turn'] = 2 * (g['L'] + 2 * g['end_straight']) + 2 * math.pi * (ri + g['cu_w'] / 2)
    g['overhang'] = g['end_straight'] + ri + g['cu_w'] + (g.get('t_ground', 2e-3))
    g['m_cu'] = Q * g['l_turn'] * g['A_cu_side'] * DENS_CU
    Lfe = g['L'] * g['kf']
    a_slots = Q * (g['bs_top'] + g['bs_bot']) / 2 * g['hs']
    dl = MAT['lamination']['density_kg_m3']
    g['m_teeth'] = (math.pi * (g['r_so'] ** 2 - g['r_sb'] ** 2) - a_slots) * Lfe * dl
    g['m_syoke'] = math.pi * (g['r_sb'] ** 2 - g['r_si'] ** 2) * Lfe * dl
    g['m_ryoke'] = math.pi * (g['r_ro'] ** 2 - g['r_mo'] ** 2) * g['L'] * DENS_STEEL   # includes the published rotor rim
    g['m_mag'] = P * g['bm'] * g['hm'] * g['L'] * DENS_MAG
    return g


# 12 slot / 10 pole coil order over teeth 0..11: phase index and winding sense
PHASE = [0, 0, 2, 2, 1, 1, 0, 0, 2, 2, 1, 1]
SENSE = [1, -1, -1, 1, 1, -1, -1, 1, 1, -1, -1, 1]

if __name__ == '__main__':
    for g in (reference(), ours()):
        print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in g.items()}, '\n')
    for gr in ('N40', 'N40SH', 'N42H', 'N42SH'):
        for T in (20, 80, 100, 120): print(gr, T, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in magnet(gr, T).items()})
