"""Hand calculation for the 240 slot / 200 pole outer rotor generator. Prints the published design and ours,
writes hand.json, and writes an early results.json if no finite element results exist yet."""
import cmath, json, math, os
import numpy as np
from design import *


def winding_factor(nu=5):
    """Star of slots over 12 teeth; nu = harmonic order counted in pole pairs per 18 degree unit (5 = working one)."""
    s = sum(SENSE[j] * cmath.exp(1j * nu * j * math.pi / 6) for j in range(12) if PHASE[j] == 0) / 4
    kp = math.sin(nu * math.pi / 12)          # tooth coil pitch: one slot pitch, 30 degrees of the unit
    return abs(s) * abs(kp), abs(s), abs(kp)


def field(g):
    """Fundamental of the magnet field at the stator surface: slab magnets on iron, two dimensional decay, Carter for the slots."""
    k = math.pi / (math.pi * g['rg'] * 2 / g['poles'])
    tau_s = 2 * math.pi * g['r_so'] / g['slots']
    gm = g['gap'] + g['hm'] / g['mur']
    u = g['bs_top'] / gm; gam = u * u / (5 + u); kc = tau_s / (tau_s - gam * gm)
    geq = g['gap'] + (kc - 1) * gm
    alpha = g['bm'] / (math.pi * 2 * g['rg'] / g['poles'])
    flat = g['Br'] / g['mur'] * g['hm'] / (geq + g['hm'] / g['mur'])
    B1 = g['Br'] / math.sqrt(g['mur']) * 4 / math.pi * math.sin(alpha * math.pi / 2) * math.sinh(k * g['hm']) / math.sinh(k * (g['hm'] + geq))
    return dict(kc=kc, B_flat=flat, B1=B1, alpha=alpha, gm=gm * kc)


def ac_factor(g, T):
    """Dowell for the strip stack; the field runs across the slot, so the strip height in the radial direction counts."""
    if 'h_strip' not in g: return 1.0
    d = math.sqrt(2 * rho_cu(T) / (2 * math.pi * g['f'] * MU0))
    x = g['h_strip'] / d * math.sqrt(2 * g['w_strip'] / g['bs'])
    m = g['Nc'] * g['n_sub']
    phi = x * (math.sinh(2 * x) + math.sin(2 * x)) / (math.cosh(2 * x) - math.cos(2 * x))
    psi = 2 * x * (math.sinh(x) - math.sin(x)) / (math.cosh(x) + math.cos(x))
    return phi + (m * m - 1) / 3 * psi


def inductance(g):
    """Per system phase inductance: gap (working harmonic), other gap harmonics, slot, end. Magnet space counts as gap."""
    N, L, Q = g['N_series'], g['L'], g['slots'] / g['nsys']
    kw = winding_factor()[0]; gm = field(g)['gm']; p = g['pp']
    # one system covers 1/nsys of the circumference, so the N^2 term falls on a gap of 1/nsys of the length
    Lm = 6 / math.pi * MU0 * (N * kw) ** 2 * g['rg'] * L / (p ** 2 * gm) * g['nsys']
    # gap harmonics shorter than the magnetic gap decay: weight 1/sinh form
    def w(n):
        kk = n * g['units'] / g['rg']; x = kk * gm
        return x / math.tanh(x) if x < 50 else x
    th = g['units'] * g['bs_top'] / (2 * g['r_so'])                   # half slot opening in unit angle: a wide opening smears the short harmonics
    so = lambda n: math.sin(n * th) / (n * th)
    sig = sum((winding_factor(n)[0] * so(n) / (kw * so(5)) * 5 / n) ** 2 * w(n) / w(5) for n in range(1, 60) if n != 5 and n % 3)
    Lm *= w(5)
    top = g['hs'] - g['cu_y0'] - g['cu_h']
    lam_s = g['cu_h'] / (3 * g['bs']) + top / g['bs_top']
    # half the slots hold one phase in both sides (ampere turns 2), half hold two phases (root 3): mean square 14/16 of all full
    Ls = 14 / 16 * 4 * 3 / Q * MU0 * L * N ** 2 * lam_s
    # end winding: permeance 0.5 per metre of end length, assumed
    le = g['l_turn'] - 2 * g['L']
    Le = g['coils_series'] / g['a'] * g['Nc'] ** 2 * MU0 * le * 0.5
    return dict(Lm=Lm, Ldiff=sig * Lm, Ls=Ls, Le=Le, L=Lm * (1 + sig) + Ls + Le, sigma_d=sig, lam_slot=lam_s)


def iron_split(B):
    """50 Hz sheet curve split: classical eddy part computed from thickness and resistivity, all the rest counted as hysteresis.
    Scaling the rest with f (not f^1.5) is the high side below 50 Hz."""
    m = MAT['lamination']; P = np.interp(B, m['loss50_J_T'], m['loss50_W_kg'], left=0.0)
    lo = m['loss50_J_T'][0]; P = np.where(B < lo, m['loss50_W_kg'][0] * (np.asarray(B) / lo) ** 2, P)
    cl = classical(B, 50.0); return np.maximum(P - cl, 0), cl


def classical(B, f):
    m = MAT['lamination']
    return math.pi ** 2 * (m['thickness_mm'] * 1e-3) ** 2 * (np.asarray(B) * f) ** 2 / (6 * m['resistivity_ohm_m'] * m['density_kg_m3'])


def iron_loss_kg(B, f):
    hy, cl = iron_split(B); return hy * f / 50 + cl * (f / 50) ** 2


def machine(g, T_target=None, T_cu=100.0, bf=1.0):
    kw = winding_factor()[0]; F = field(g); w = g['omega'] * g['pp']
    tau = 2 * math.pi * g['rg'] / g['poles']
    flux = 2 / math.pi * F['B1'] * bf * tau * g['L']
    Lam = g['N_series'] * kw * flux                    # peak linkage per phase of one system
    E = w * Lam / math.sqrt(2)
    if T_target is None: I = g['Icoil']                # published current, one system
    else: I = T_target * g['omega'] / (3 * E * g['nsys'])
    T = 3 * E * I * g['nsys'] / g['omega']
    ind = inductance(g); X = w * ind['L']
    Icoil = I / g['a']
    R = rho_cu(T_cu) * g['N_series'] * g['l_turn'] / (g['A_cu_side'] / g['Nc']) / g['a']
    kac = ac_factor(g, T_cu); frac = 2 * g['L'] / g['l_turn']; Fr = 1 + (kac - 1) * frac
    Vt = math.hypot(E - R * Fr * I, X * I)
    Pcu = 3 * I * I * R * Fr * g['nsys']
    # iron: peak tooth and yoke density at no load, in the lamination
    phit = 2 * F['B1'] / math.pi * tau * math.sin(5 * math.pi / 12) * g['L']
    Bt = phit / (g['bt'] * g['L'] * g['kf']); By = phit / 2 / (g['hys'] * g['L'] * g['kf'])
    kman = 1.7                                          # building factor for cutting, pressing, rotation: assumed
    Pfe = kman * (g['m_teeth'] * iron_loss_kg(min(Bt, 1.85), g['f']) + g['m_syoke'] * iron_loss_kg(By, g['f']))
    J = Icoil / (g['A_cu_side'] / g['Nc'])
    A1 = 6 * g['N_series'] * g['nsys'] * I / (2 * math.pi * g['rg'])
    Pm = T * g['omega']
    return dict(kw=kw, **F, flux_pole=flux, E_phase=E, I_phase=I, I_coil=Icoil, T=T, shear_kPa=T / (2 * math.pi * g['rg'] ** 2 * g['L']) / 1e3,
                X=X, X_pu=X * I / E, V_phase=Vt, V_line=Vt * math.sqrt(3), pf=(E - R * Fr * I) / Vt, R=R, Fr=Fr, P_cu=Pcu, P_fe=Pfe,
                B_tooth=Bt, B_yoke=By, J=J, A1_rms=A1, eta=1 - (Pcu + Pfe) / Pm, S_MVA=3 * Vt * I * g['nsys'] / 1e6, ind=ind)


if __name__ == '__main__':
    print('winding factor (kw, kd, kp):', [round(x, 4) for x in winding_factor()])
    r = reference(); R = machine(r)
    print('\npublished design, published current'); [print(f'  {k:10s} {v:.5g}') for k, v in R.items() if not isinstance(v, dict)]
    print('  inductances mH', {k: round(v * 1e3, 3) if k.startswith('L') else round(v, 3) for k, v in R['ind'].items()})
    t = TAB
    print('\nchecks on the published table')
    print('  sqrt3 V I            %.3f MVA (if 4770 V were line to line)' % (math.sqrt(3) * t['V'] * t['I'] / 1e6))
    print('  3 V I                %.3f MW, against 15/0.9655 = %.3f MW' % (3 * t['V'] * t['I'] / 1e6, 15 / .9655))
    print('  T x omega            %.3f MW' % (t['T'] * t['omega'] / 1e6))
    print('  60 kPa x 2 pi r2 L   %.3f MNm' % (60e3 * 2 * math.pi * t['rg'] ** 2 * t['L'] / 1e6))
    print('  E with 1.06 T as fundamental %.0f V, with 1.06 T as flat top (x %.3f) %.0f V' % (
        4.44 * t['f'] * 320 * R['kw'] * 2 / math.pi * 1.06 * .15955 * 2.17, 4 / math.pi * math.sin(.4 * math.pi),
        4.44 * t['f'] * 320 * R['kw'] * 2 / math.pi * 1.06 * .15955 * 2.17 * 4 / math.pi * math.sin(.4 * math.pi)))
    print('  3 I2 R               %.1f kW; copper from 320 mm2 x 960 turns x %.2f m = %.2f t (table 9.01)' % (3 * t['I'] ** 2 * t['R'] / 1e3, r['l_turn'], r['m_cu'] / 1e3))
    print('  R from the same copper at 100 C %.3f ohm (table 0.16)' % R['R'])
    g = ours(); O = machine(g, T_RATED)
    print('\nour design at rated torque %.2f MNm' % (T_RATED / 1e6)); [print(f'  {k:10s} {v:.5g}') for k, v in O.items() if not isinstance(v, dict)]
    print('  inductances mH', {k: round(v * 1e3, 3) if k.startswith('L') else round(v, 3) for k, v in O['ind'].items()})
    print('  masses t: copper %.1f teeth %.1f stator yoke %.1f rotor yoke+rim %.1f magnets %.1f' % tuple(g[k] / 1e3 for k in ('m_cu', 'm_teeth', 'm_syoke', 'm_ryoke', 'm_mag')))
    json.dump({'reference': R, 'ours': O}, open(os.path.join(HERE, 'hand.json'), 'w'), indent=1)
