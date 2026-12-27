"""Field runs on the 12 slot / 10 pole unit. Each task writes fe_<task>.json, so tasks can run apart.
Usage: python em2d.py rated | mesh | ref | noload | angle | sweep | cogging | gap | period <fraction of rated current>
Run "rated" first: the others read the rated current from fe_rated.json.
"""
import json, math, os, sys, time
import numpy as np
from scipy.fft import dctn
from design import *
from design import SENSE
from fe import Unit, SEC
from hand import iron_split, classical, inductance, machine, field

RHO_MAG = 1.3e-6      # ohm m across the magnetisation, Arnold catalogue page 33
SQ2 = math.sqrt(2)
T_CU = 100.0          # copper temperature used for losses, checked against thermal.py


def out(name, d):
    with open(os.path.join(RES, f'fe_{name}.json'), 'w') as f:
        json.dump(d, f, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))
    print('wrote', name, flush=True)


def rated(g):
    """Rated phase current (rms, per system): from fe_rated.json, else the hand value."""
    p = os.path.join(RES, 'fe_rated.json')
    if os.path.exists(p):
        with open(p) as f: return json.load(f)['I_rms']
    return machine(g, T_RATED)['I_phase']


def mean_point(U, i, stride=1):
    """Average over 60 electrical degrees: 8 positions on the 240 mesh, or fewer with stride."""
    d = U.n // 240; T, Tq, L = [], [], []
    for k in range(0, 8, stride):
        U.solve(k * d, i); T.append(U.torque()); Tq.append(U.torque_dq(i)); L.append(U.dq(U.linkage()))
    return np.array(T), np.array(Tq), np.array(L)


def terminal(g, i, lam, T_cu=T_CU, omega=None):
    """Phase voltage and power factor from d q linkage and current (motor convention, peak values)."""
    w = (omega or g['omega']) * g['pp']; R = rho_cu(T_cu) * g['N_series'] * g['l_turn'] / (g['A_cu_side'] / g['Nc']) / g['a']
    v = R * i + 1j * w * (lam + inductance(g)['Le'] * i)
    P = 1.5 * (v * np.conj(i)).real
    return dict(V_phase=abs(v) / SQ2, V_line=abs(v) / SQ2 * math.sqrt(3), pf=abs(P) / (1.5 * abs(v) * abs(i)) if i else 0.0, P_sys=P, R=R)


def task_rated():
    """Finds the q current whose gap torque equals the rated shaft torque."""
    g = ours(); U = Unit(g, 240, 2, 1.6); I = machine(g, T_RATED)['I_phase']
    for _ in range(3):
        T, Tq, L = mean_point(U, -1j * SQ2 * I, 2); I *= (T_RATED / abs(T.mean())) ** 1.02; print(I, T.mean(), flush=True)
    T, Tq, L = mean_point(U, -1j * SQ2 * I)
    out('rated', dict(I_rms=I, T=T.mean(), T_dq=Tq.mean(), lam=[L.mean().real, L.mean().imag], T_wave=T, **terminal(g, -1j * SQ2 * I, L.mean())))


def task_mesh():
    r = []
    for g in (ours(), reference()):
        i = -1j * SQ2 * (rated(g) if g['name'] == 'ours' else g['Icoil'])
        for n, hf in ((240, 2.4), (240, 1.6), (480, 1.0), (720, 0.7)):
            t = time.time(); U = Unit(g, n, 2, hf); d = n // 240
            U.solve(0, 0); L0 = U.dq(U.linkage()).real; T, Tq = [], []
            for k in (0, 2, 4, 6): U.solve(k * d, i); T.append(U.torque()); Tq.append(U.torque_dq(i))
            r.append(dict(design=g['name'], n=n, hf=hf, triangles=len(U.S[1]) + len(U.R[1]), ndof=U.fes.ndof, lam0=L0, T_arkkio=np.mean(T), T_dq=np.mean(Tq), seconds=time.time() - t))
            print(r[-1], flush=True); out('mesh', r)


def fourier(a):
    return np.fft.fft(a, axis=0) / len(a)


def strip_points(g):
    """Gauss points in every strip of every coil side, 3 across and 3 high. Order: coil side (R then L of each tooth), turn, strip in the turn."""
    gx, wx = np.polynomial.legendre.leggauss(3); gy, wy = np.polynomial.legendre.leggauss(3); PX, PY, PJ = [], [], []
    for j in range(12):
        for sd in (-1, 1):
            for l in range(g['Nc']):
                for q in range(g['n_sub']):
                    X = g['r_sb'] + g['cu_y0'] + l * g['turn_pitch'] + (q + .5) * (g['h_strip'] + g['t_sub']) + g['h_strip'] / 2 * gy
                    Y = sd * (g['bt'] / 2 + g['cu_x0'] + g['cu_w'] / 2) + g['cu_w'] / 2 * gx
                    XX, YY = np.meshgrid(X, Y, indexing='ij'); PX.append(XX.ravel()); PY.append(YY.ravel()); PJ.append((j + .5) * SEC / 12)
    PX, PY, PJ = np.array(PX), np.array(PY), np.array(PJ)[:, None]
    return np.hypot(PX, PY), PJ + np.arctan2(PY, PX), np.outer(wy, wx).ravel() / 4


def circulating(g, mean, w, h):
    """Current driven round the two strips of a turn. mean: dA/dt averaged over each strip, [time, side, turn, strip].
    Returns loss of the whole machine with the strips swapped between the two coils of a pair, and without the swap."""
    if g['n_sub'] != 2: return 0.0, 0.0
    e = mean.reshape(len(mean), 12, 2, g['Nc'], 2); d = (e[..., 0] - e[..., 1]).sum(-1); d = (d[:, :, 1] - d[:, :, 0]) * g['L']      # volts, lower minus upper strip, per coil
    R = 2 * 2 * g['Nc'] * g['l_turn'] * rho_cu(T_CU) / g['A_strip']; out = []
    for sign in (-1, 1):
        P = 0.0
        for a, b in ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11)):
            v = SENSE[a] * d[:, a] + sign * SENSE[b] * d[:, b]; P += (v ** 2).mean() / R
        out.append(P * g['units'])
    return tuple(out)


def magnet_points(g, nx=48, ny=8):
    """Even grid in each magnet in the rotor frame. 48 across divides by 1, 2, 3, 4 and 6."""
    mx = (np.arange(nx) + .5) / nx * g['bm'] - g['bm'] / 2; my = g['r_mi'] + (np.arange(ny) + .5) / ny * (g['hm'] - 6e-4) + 3e-4
    MX, MY = np.meshgrid(my, mx, indexing='ij'); mt = np.arctan2(MY, MX)
    mth = np.array([mt + (j + .5) * SEC / 10 for j in range(10)])
    return np.broadcast_to(np.hypot(MX, MY), mth.shape), mth


def magnet_block(seg, w, h, la, g):
    """Resistive eddy loss of insulated blocks w x h x la in a field with dA/dt given over the cross section.
    Cosine series in both directions; each term closes its current at the block ends: factor 1 - tanh(q)/q, q = k la / 2."""
    ny, nx = seg.shape[2], seg.shape[4]; a = dctn(seg, type=2, axes=(2, 4), norm='ortho') ** 2
    p2 = a.mean(axis=(0, 1, 3)) / (nx * ny)                        # mean square carried by each term
    q = math.pi * np.hypot(np.arange(ny)[:, None] / h, np.arange(nx)[None, :] / w) * la / 2; q[0, 0] = 1; F = 1 - np.tanh(q) / q; F[0, 0] = 0
    return float((p2 * F).sum()) / RHO_MAG * g['bm'] * g['hm'] * g['L'] * g['poles']


def period(g, i, steps=48, detail=True, tag=''):
    """One electrical period. Returns waveforms and, with detail, iron, strip, magnet and rotor yoke eddy losses."""
    U = Unit(g, 240, 2, 1.6); m = steps; st = 48 // m; w = 2 * math.pi * g['f']
    lam, T, cell, As, Am, Ay = [], [], [], [], [], []
    detail = detail and 'h_strip' in g
    if detail:
        sr, sth, wq = strip_points(g); mrr, mth = magnet_points(g); yth = (np.arange(240) + .5) * SEC / 240
    for q in range(m):
        U.solve(q * st, i); lam.append(U.linkage()); T.append(U.torque())
        if detail:
            br, bt, area = U.cell_B(); cell.append((br, bt))
            As.append(U.at(U.gf, sr, sth)[0].reshape(sr.shape)); Am.append(U.at(U.gf, mrr, mth, 'r')[0].reshape(mth.shape))
            Ay.append(U.at(U.gf, g['r_mo'] + 2e-4, yth, 'r')[0].ravel())
        if q % 8 == 0: print(tag, q, T[-1], flush=True)
    lam, T = np.array(lam), np.array(T); h = np.fft.fftfreq(m, 1 / m)
    ddt = lambda a: np.fft.ifft(np.fft.fft(a, axis=0) * (1j * h * w).reshape((-1,) + (1,) * (a.ndim - 1)), axis=0).real
    emf = ddt(lam); H = 2 * np.abs(fourier(emf[:, 0]))[:m // 2]; Hl = 2 * np.abs(fourier(emf[:, 0] - emf[:, 1]))[:m // 2]
    Ldq = np.array([U.dq(l, q * st) for q, l in enumerate(lam)])
    r = dict(theta_deg=np.arange(m) * 360 / m, lam=lam, T=T, T_mean=T.mean(), ripple_pp=np.ptp(T) / abs(T.mean()) if i else 0, lam_dq=[Ldq.mean().real, Ldq.mean().imag],
             emf_phase=emf, emf_rms1=H[1] / SQ2, emf_harm=H[:20] / H[1], emf_line_harm=Hl[:20] / Hl[1])
    if not detail: return r, U

    # iron: harmonics of both field components in every tooth and stator yoke cell, field inside the sheet
    ns = U.nelS; nm = np.array(U.S[2]); fe = nm == 'sfe'
    Br = np.array([b[0][:ns][fe] for b in cell]) / g['kf']; Bt = np.array([b[1][:ns][fe] for b in cell]) / g['kf']
    a = area[:ns][fe]; cx = U.S[0][U.S[1]].mean(1)[fe]; rad = np.hypot(*cx.T)
    mass = a * g['L'] * g['kf'] * MAT['lamination']['density_kg_m3'] * g['units']; p = np.zeros(fe.sum()); pc = p.copy()
    for c in (Br, Bt):                                   # hysteresis from half the swing, classical eddies from every harmonic
        A = 2 * np.abs(fourier(c)); p += iron_split(np.minimum(np.ptp(c, axis=0) / 2, 1.9))[0] * g['f'] / 50
        for n in range(1, m // 2): pc += classical(A[n], n * g['f'])
    p += pc
    Bm = np.sqrt(Br ** 2 + Bt ** 2).max(0); tooth = rad > g['r_sb'] + .002
    mid = tooth & (rad > g['r_sb'] + .2 * g['hs']) & (rad < g['r_sb'] + .8 * g['hs'])

    def pct(v, wgt, qq):
        o = np.argsort(v); c = np.cumsum(wgt[o]) / wgt.sum(); return float(v[o][np.searchsorted(c, qq)])
    r.update(P_fe_teeth=(p * mass)[tooth].sum(), P_fe_yoke=(p * mass)[~tooth].sum(), P_fe_classical=(pc * mass).sum(), mass_fe=mass.sum(),
             B_tooth_body=pct(Bm[mid], a[mid], .5), B_tooth_p99=pct(Bm[tooth], a[tooth], .99), B_yoke_p95=pct(Bm[~tooth], a[~tooth], .95), share_over_1p8=float(a[Bm > 1.8].sum() / a.sum()))

    # strips: resistance limited eddy loss, dA/dt minus its mean over each strip
    dA = ddt(np.array(As)); mean = (dA * wq).sum(-1); dA = dA - mean[..., None]
    ps = (dA ** 2 * wq).sum(-1).mean(0) * g['A_strip'] / rho_cu(T_CU) * g['L'] * g['units']; pc_, pn_ = circulating(g, mean, w, h)
    r.update(P_strip_eddy=ps.sum(), strip_eddy_by_layer=ps.reshape(24, g['Nc'], g['n_sub']).sum((0, 2)), P_circ_swapped=pc_, P_circ_unswapped=pn_)

    # magnets: one period later magnet j sees what magnet j + 2 sees now, so five pairs in a row give one magnet's five period history
    Am = np.array(Am); hist = np.concatenate([np.stack([Am[:, (j0 + 2 * s) % 10] for j0 in (0, 1)], 1) for s in range(5)], 0)
    pm = {}; M = len(hist); hh = np.fft.fftfreq(M, 1 / M) / 5
    dA = np.fft.ifft(np.fft.fft(hist, axis=0) * (1j * hh * w)[:, None, None, None], axis=0).real; ny, nx = dA.shape[2:]
    for nt in (1, 2, 3, 4, 6):
        seg = dA.reshape(M, 2, ny, nt, nx // nt); pm[nt] = {na: magnet_block(seg, g['bm'] / nt, g['hm'], g['L'] / na, g) for na in (1, 25, 50, 75)}
    r['P_mag'] = pm

    # solid rotor yoke: travelling harmonics of A on its face against surface impedance (steel) plus gap side impedance (air and magnet)
    al = np.fft.fft(np.array(Ay), axis=1) / 240; G = g['gap'] + g['hm']; rho, mu = 2.2e-7, 600 * MU0; tot, lst = 0.0, []
    for n in range(1, 60):
        k = n * 20 / g['r_mo']; b = al[:, n] * np.exp(-2j * math.pi * n * np.arange(m) / (5 * m))
        for q, c in enumerate(np.fft.fft(b) / m):
            fr = h[q] + n / 5; amp = 2 * abs(c); om = abs(fr) * w
            if om < 1e-6 or amp < 1e-9: continue
            dl = math.sqrt(2 * rho / (om * mu)); Zs = (1 + 1j) * rho / dl; Zg = 1j * om * MU0 / (k * math.tanh(k * G)); Ht = om * amp / abs(Zg + Zs)
            P = .5 * Zs.real * Ht ** 2 * 2 * math.pi * g['r_mo'] * g['L']; tot += P; lst.append((P, n, fr, amp))
    r['P_ryoke'] = tot; r['ryoke_top'] = sorted(lst, reverse=True)[:5]
    return r, U


def gap_wave(U, g):
    U.solve(0, 0); t = (np.arange(1440) + .5) * SEC / 1440; o = {}
    for nm, rr in (('stator', g['r_so'] + .25 * g['gap']), ('mid', g['r_mid'] - 1e-5)):
        br, _ = U.polar_B(rr, t); a = np.abs(br); o['Bg_' + nm] = br[::3]; o['Bg1_' + nm] = 2 * abs(np.fft.fft(br)[5]) / 1440
        o['Bg_flat_' + nm] = float(np.median(a[a > .6 * a.max()])); o['Bg_max_' + nm] = float(a.max())
    o['Bg_theta_deg'] = np.degrees(t)[::3]; return o


def task_noload():
    g = ours(); r, U = period(g, 0, tag='noload'); r.update(gap_wave(U, g)); r['stress'] = U.radial_stress(); out('noload', r)


def task_period(frac):
    g = ours(); I = rated(g); i = -1j * SQ2 * I * frac; r, U = period(g, i, tag=f'x{frac}')
    r['I_rms'] = I * frac; r['stress'] = U.radial_stress(); r.update(terminal(g, i, complex(*r['lam_dq']))); out(f'period_{frac:g}', r)


def at_angle(I, a):
    """Current vector turned a degrees from pure q towards negative d (weakening)."""
    return I * complex(-math.sin(math.radians(a)), -math.cos(math.radians(a)))


def task_ref():
    g = reference(); r, U = period(g, 0, 24, tag='ref no load'); r.update(gap_wave(U, g)); I = g['Icoil'] * SQ2; ang, need = [], []
    for a in (-15, 0, 15, 30, 45):
        T, Tq, L = mean_point(U, at_angle(I, a), 2); ang.append(dict(angle=a, T=T.mean(), T_dq=Tq.mean(), lam=[L.mean().real, L.mean().imag], **terminal(g, at_angle(I, a), L.mean()))); print(ang[-1], flush=True)
    for q in (1.25, 1.5, 1.75, 2.0):
        T, Tq, L = mean_point(U, -1j * I * q, 2); need.append((q, T.mean())); print(need[-1], flush=True)
    r['angle'] = ang; r['overcurrent'] = need; out('ref', r)


def task_angle():
    g = ours(); U = Unit(g, 240, 2, 1.6); I = rated(g) * SQ2; r = []
    for a in (-45, -30, -15, 0, 15, 30, 45, 60, 75):
        T, Tq, L = mean_point(U, at_angle(I, a), 2); r.append(dict(angle=a, T=T.mean(), T_dq=Tq.mean(), lam=[L.mean().real, L.mean().imag], **terminal(g, at_angle(I, a), L.mean()))); print(r[-1], flush=True)
    U.solve(0, 0); L0 = U.dq(U.linkage()).real; q0 = [q for q in r if q['angle'] == 0][0]; dl = I * .1
    Lp = mean_point(U, -dl - 1j * I, 2)[2].mean(); Lm = mean_point(U, dl - 1j * I, 2)[2].mean()
    Lq, Ld = -q0['lam'][1] / I, (Lm.real - Lp.real) / (2 * dl); Ld0 = (L0 - mean_point(U, complex(-I, 0), 2)[2].mean().real) / I
    out('angle', dict(rows=r, lam0=L0, Lq=Lq, Ld=Ld, Ld_no_q=Ld0, L_end=inductance(g)['Le']))


def task_sweep():
    g = ours(); U = Unit(g, 240, 2, 1.6); I = rated(g) * SQ2; r = []
    for q in (.25, .5, .75, 1.0, 1.12, 1.25, 1.5, 2.0, 3.0):
        T, Tq, L = mean_point(U, -1j * I * q, 2); r.append(dict(x=q, I_rms=I * q / SQ2, T=T.mean(), T_dq=Tq.mean(), lam=[L.mean().real, L.mean().imag], **terminal(g, -1j * I * q, L.mean()))); print(r[-1], flush=True)
    out('sweep', r)


def task_cogging():
    """Period 0.3 degree of rotor turn, 1200 a turn."""
    g = ours(); r = {}
    for n, hf in ((480, 1.2), (960, .8)):
        U = Unit(g, n, 2, hf); per = n // 60; T = []
        for k in range(0, per + 1): U.solve(k, 0); T.append(U.torque()); print(n, k, T[-1], flush=True)
        T = np.array(T); r[n] = dict(deg=np.arange(per + 1) * 18 / n, T=T, peak=np.abs(T).max(), mean=T[:-1].mean(), ndof=U.fes.ndof); out('cogging', r)


def task_gap():
    """Gap 10 percent smaller and larger, no load and rated: change of mean radial stress gives the magnetic spring."""
    r = []; I = rated(ours()) * SQ2
    for fr in (.9, 1.0, 1.1):
        g = ours(); g['gap'] *= fr; g = finish(g); U = Unit(g, 240, 2, 1.6); q = dict(frac=fr, gap=g['gap'])
        for nm, i in (('noload', 0), ('rated', -1j * I)):
            s = []
            for k in (0, 2, 4, 6): U.solve(k, i); s.append(U.radial_stress())
            q[nm] = np.mean(s)
        r.append(q); print(q, flush=True)
    dg = r[2]['gap'] - r[0]['gap']; g = ours(); o = dict(rows=r)
    for nm in ('noload', 'rated'):
        o['dp_dg_' + nm] = (r[2][nm] - r[0][nm]) / dg; o['k_' + nm] = -o['dp_dg_' + nm] * math.pi * g['rg'] * g['L']      # N/m
        # by hand: B falls as 1 / sinh(k G), so dp/dg = 2 p k coth(k G) with the Carter gap; the flat form 2 p / G leaves out fringing
        k = g['poles'] / (2 * g['rg']); G = field(g)['kc'] * (g['gap'] + g['hm'] / g['mur']) - g['hm'] / g['mur'] + g['hm']
        o['k_analytic_' + nm] = 2 * r[1][nm] * k / math.tanh(k * G) * math.pi * g['rg'] * g['L']; o['k_flat_' + nm] = 2 * r[1][nm] / (g['gap'] + g['hm'] / g['mur']) * math.pi * g['rg'] * g['L']
    out('gap', o)


if __name__ == '__main__':
    t = time.time(); a = sys.argv[1]
    if a == 'period': task_period(float(sys.argv[2]))
    else: globals()['task_' + a]()
    print(a, 'took %.0f s' % (time.time() - t))
