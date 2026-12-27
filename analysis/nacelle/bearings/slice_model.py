#!/usr/bin/env python3
"""Roller geometry, ISO 281 / ISO 76 ratings and a lamina model of the main bearings in the manner of ISO/TS 16281.

Units inside: N, mm, MPa, rad. Outer rings turn with the hub, inner rings stand on the nose.
Shaft and nose are short beam models, so their bending tilts the rings; the rings may also go out of round (2, 3, 4 waves).
"""
import numpy as np
E, NU, LAM_NU = 206000.0, 0.3, 0.83


def fc(g):
    """fc of ISO 281 for radial roller bearings, closed form of ISO/TR 1281-1 (matches the printed table: 0.10 gives 84.2)."""
    return 207.9 * LAM_NU * g**(2 / 9) * (1 - g)**(29 / 27) / (1 + g)**.25 * (1 + (1.04 * ((1 - g) / (1 + g))**(143 / 108))**4.5)**(-2 / 9)


def rating_C(bm, i, Lwe, Dw, Z, a, Dp): return bm * fc(Dw * np.cos(a) / Dp) * (i * Lwe * np.cos(a))**(7 / 9) * Z**.75 * Dw**(29 / 27)
def rating_C0(i, Lwe, Dw, Z, a, Dp): return 44 * (1 - Dw * np.cos(a) / Dp) * i * Z * Lwe * Dw * np.cos(a)


def taper(Dp, Dw, Lw, alpha_deg, bar=14., rib_w=40., small_rib=18., t_in=50., t_out=50., Z=None):
    """Single row tapered roller bearing. x starts at the common cone apex on the shaft axis and runs to the big roller end."""
    a = np.radians(alpha_deg); eps = 0.
    for _ in range(60): eps = np.arctan(Dw * np.sin(a - eps) / Dp)
    b = a - eps; sm = Dp / 2 / np.sin(b); s1, s2 = sm - Lw / 2, sm + Lw / 2; te = np.tan(eps)
    ax, nn = np.array([np.cos(b), np.sin(b)]), np.array([-np.sin(b), np.cos(b)])
    p = lambda s, k: s * ax + k * s * te * nn
    so, si, bo, bi = p(s1, 1), p(s1, -1), p(s2, 1), p(s2, -1)
    # neighbours: the axes of two rollers meet at the apex; the angle between them must exceed the cone angle
    between = lambda z: np.arccos(np.cos(b)**2 + np.sin(b)**2 * np.cos(2 * np.pi / z)); gap = lambda z, s: s * (between(z) - 2 * eps)
    if Z is None: Z = int(np.pi / np.arcsin(np.sin(eps + bar / 2 / s1) / np.sin(b)))
    if gap(Z, s1) <= 0: raise SystemExit(f'ROLLERS DO NOT FIT: gap at the small end {gap(Z, s1):.1f} mm')
    bore, od = 10 * np.floor((si[1] - t_in) / 5), 10 * np.ceil((bo[1] + t_out) / 5); h = round(0.2 * Dw)
    xi, xo = (si[0] - small_rib, bi[0] + rib_w), (so[0] - 5, bo[0] + 5)
    def ring(poly):
        q = np.array(poly); r = np.roll(q, -1, 0); c = q[:, 0] * r[:, 1] - r[:, 0] * q[:, 1]
        return abs(((q[:, 1] + r[:, 1]) * c).sum() / 6) * 2 * np.pi * 7.85e-6
    ro = lambda x: so[1] + (x - so[0]) * (bo[1] - so[1]) / (bo[0] - so[0]); top = bi + h * nn
    m_in = ring([(xi[0], bore / 2), (xi[1], bore / 2), (xi[1], top[1]), tuple(top), tuple(bi), tuple(si), (xi[0], si[1] + 8)])
    m_out = ring([(xo[0], ro(xo[0])), (xo[1], ro(xo[1])), (xo[1], od / 2), (xo[0], od / 2)])
    m_r = np.pi * Lw * te**2 * (s1**2 + s1 * s2 + s2**2) / 3 * 7.85e-6; xm = sm * np.cos(b)
    cage = np.sin(b + eps) / (np.sin(b + eps) + np.sin(b - eps))
    return dict(kind='taper', Dp=Dp, Dw=Dw, Lw=Lw, Lwe=Lw - 8, Z=Z, alpha=a, eps=eps, beta=b, apex=sm, x_mid=xm, D_big=2 * s2 * te, D_small=2 * s1 * te, gap_small=gap(Z, s1), gap_big=gap(Z, s2),
                bore=bore, od=od, rib_h=h, xi=(xi[0] - xm, xi[1] - xm), xo=(xo[0] - xm, xo[1] - xm), B_in=xi[1] - xi[0], B_out=xo[1] - xo[0], T=max(xi[1], xo[1]) - min(xi[0], xo[0]),
                m_in=m_in, m_out=m_out, m_roller=m_r, mass=(m_in + m_out + Z * m_r) * 1.03, cage_ratio=cage, spin_ratio=(1 - cage) * np.sin(b + eps) / np.sin(eps), race_in_mid=Dp / 2 - Dw / 2 * np.cos(b), race_out_mid=Dp / 2 + Dw / 2 * np.cos(b))


def simple(kind, Dp, Dw, Lw, alpha_deg, bar=10.):
    """Barrel or toroidal roller row (spherical roller bearing, CARB): only what the load model needs."""
    Z = int(np.pi * Dp / (Dw + bar)); return dict(kind=kind, Dp=Dp, Dw=Dw, Lw=Lw, Lwe=Lw - 8, Z=Z, alpha=np.radians(alpha_deg), eps=0., beta=np.radians(alpha_deg))


def make_row(g, x, big, bm, ns=30):
    """x: station of the roller middle; big: -1 when the big ends point upwind, +1 downwind."""
    r = dict(g); r.update(x=x, big=big, ns=ns); a, Dw, Lwe, Z, Dp = g['alpha'], g['Dw'], g['Lwe'], g['Z'], g['Dp']
    C = rating_C(bm, 1, Lwe, Dw, Z, a, Dp); r['C'] = C; r['C0'] = rating_C0(1, Lwe, Dw, Z, a, Dp); gm = Dw * np.cos(a) / Dp; r['gm'] = gm
    k = (1.038 * ((1 - gm) / (1 + gm))**(143 / 108))**4.5
    r['qci'] = C / (LAM_NU * 0.378 * Z * np.cos(a)) * (1 + k)**(2 / 9) / ns**(7 / 9); r['qce'] = C / (LAM_NU * 0.364 * Z * np.cos(a)) * (1 + 1 / k)**(2 / 9) / ns**(7 / 9)
    kk = np.arange(1, ns + 1); xi = (kk - .5) / ns * Lwe - Lwe / 2; r['xi'] = xi; r['cs'] = 35948 * Lwe**(8 / 9) / ns
    if g['kind'] == 'taper':
        t = 2 * np.abs(xi) / Lwe if Lwe <= 2.5 * Dw else np.clip(2 * np.abs(xi) - (Lwe - 2.5 * Dw), 0, None) / (2.5 * Dw)
        r['crown'] = (0.00035 if Lwe <= 2.5 * Dw else 0.0005) * Dw * np.log(1 / (1 - t**2))
    else:
        rg = Dp / 2 * 1.04 if g['kind'] == 'barrel' else Dp / 2 * 2.0; r['crown'] = xi**2 / 2 * (1 / (0.98 * rg) - 1 / rg)
    r['stress_riser'] = 1 - 0.01 / np.log(1.985 * np.abs((2 * kk - ns - 1) / (2 * ns)) + (1e-9 if ns % 2 else 0))
    phi = 2 * np.pi * np.arange(Z) / Z; r['phi'] = phi; cy, cz = np.cos(phi), np.sin(phi); R = Dp / 2 + xi * np.sin(g['beta']); dX = big * xi * np.cos(g['beta'])
    ca, sa = np.cos(a), np.sin(a); B = np.zeros((Z, ns, 5)); free = g['kind'] != 'taper'
    # squeeze of a lamina = -(radial move of the outer ring) cos a + big * (axial move) sin a ; angles act through the arm
    B[..., 0] = big * sa; B[..., 1] = -(cy * ca)[:, None]; B[..., 2] = -(cz * ca)[:, None]
    if not free:
        Xa = dX  # arm from the row middle
        B[..., 3] = big * sa * cz[:, None] * R + cz[:, None] * Xa * ca; B[..., 4] = -big * sa * cy[:, None] * R - cy[:, None] * Xa * ca
    # out of round rings: 2, 3 and 4 waves around the ring, outer relative to inner; squeeze = -cos a * cos(n phi)
    Be = np.stack([-ca * f(n * phi) for n in (2, 3, 4) for f in (np.cos, np.sin)], -1); B = np.concatenate([B, np.repeat(Be[:, None], ns, 1)], -1).reshape(-1, 11)
    r['B'] = B; r['BB'] = (B[:, :, None] * B[:, None, :]).reshape(len(B), 121); return r


def ring_stiffness(D_out, t_out, D_in, t_in, width):
    """stiffness N/mm against n waves (n = 2, 3, 4) of shaft plus outer ring in series with nose plus inner ring; t is the joint wall, width the length that bends along"""
    k = lambda D, t, n: np.pi * E * width * t**3 / 12 * (n * n - 1)**2 / (D / 2)**3
    return np.repeat([1 / (1 / k(D_out, t_out, n) + 1 / k(D_in, t_in, n)) for n in (2, 3, 4)], 2)


def beam(EI, EA, GAs, L):
    """12 by 12 without twist: dofs ux uy uz ry rz per node, beam along x."""
    K = np.zeros((10, 10)); K[np.ix_([0, 5], [0, 5])] += EA / L * np.array([[1, -1], [-1, 1]]); ph = 12 * EI / (GAs * L**2); c = EI / (L**3 * (1 + ph))
    k = c * np.array([[12, 6 * L, -12, 6 * L], [6 * L, (4 + ph) * L**2, -6 * L, (2 - ph) * L**2], [-12, -6 * L, 12, -6 * L], [6 * L, (2 - ph) * L**2, -6 * L, (4 + ph) * L**2]])
    K[np.ix_([1, 4, 6, 9], [1, 4, 6, 9])] += k; s = np.array([1, -1, 1, -1]); K[np.ix_([2, 3, 7, 8], [2, 3, 7, 8])] += k * np.outer(s, s); return K


def tube(od, wall):
    i = od - 2 * wall; A = np.pi / 4 * (od**2 - i**2); I = np.pi / 64 * (od**4 - i**4); return E * I, E * A, E / 2.6 * A * 0.53


class Drive:
    """Free shaft on bearings on a nose that is built in at the bedplate flange. All stations in mm along the shaft."""
    def __init__(s, rows, flange, gen, base, shaft, nose, kring=None):
        s.rows = rows; bx = sorted({r['x'] for r in rows}); s.sn = sorted(set(bx) | {flange, gen}); s.nn = bx + [base]
        s.ns_, s.nx = len(s.sn), len(s.sn) + len(s.nn); K = np.zeros((5 * s.nx, 5 * s.nx))
        for st, off, sec in ((s.sn, 0, shaft), (s.nn, s.ns_, nose)):
            for i in range(len(st) - 1):
                j = np.r_[5 * (i + off):5 * (i + off) + 5, 5 * (i + 1 + off):5 * (i + 1 + off) + 5]; K[np.ix_(j, j)] += beam(*tube(*sec), st[i + 1] - st[i])
        n5 = 5 * s.nx; s.nd = n5 + 6 * len(rows); KK = np.eye(s.nd); KK[:n5, :n5] += K
        s.free = np.r_[np.arange(n5 - 5), np.arange(n5, s.nd)]; s.f, s.g = flange, gen
        for i, r in enumerate(rows):
            r['ia'] = np.arange(5) + 5 * s.sn.index(r['x']); r['ib'] = np.arange(5) + 5 * (s.ns_ + s.nn.index(r['x'])); r['ie'] = np.arange(6) + n5 + 6 * i
            KK[r['ie'], r['ie']] += 1e12 if kring is None else kring
        s.K = KK; s.pre = [0.] * len(rows); s.n5 = n5

    def loadvec(s, F, M, x):
        """force F (n,3), moment about y and z M (n,2) acting at station x, carried to the nearest shaft node by statics"""
        f = np.zeros((len(F), s.nd)); n = min(range(s.ns_), key=lambda i: abs(s.sn[i] - x)); a = x - s.sn[n]
        f[:, 5 * n:5 * n + 3] = F; f[:, 5 * n + 3] = M[:, 0] - a * F[:, 2]; f[:, 5 * n + 4] = M[:, 1] + a * F[:, 1]; return f

    def squeeze(s, q, r, p):
        u = np.concatenate([q[:, r['ia']] - q[:, r['ib']], q[:, r['ie']]], 1); return np.clip((u @ r['B'].T).reshape(len(q), r['Z'], r['ns']) + p - 2 * r['crown'], 0, None)

    def solve(s, f, it=80, tol=1e-6):
        n = len(f); q = np.zeros((n, s.nd)); fr = s.free; scale = np.abs(f).max() + 1e5
        for k in range(it):
            R = f - q @ s.K; KT = np.repeat(s.K[None], n, 0)
            for r, p in zip(s.rows, s.pre):
                d = s.squeeze(q, r, p).reshape(n, -1); Fb = -(r['cs'] * d**(10 / 9)) @ r['B']; Kb = ((r['cs'] * 10 / 9 * d**(1 / 9)) @ r['BB']).reshape(n, 11, 11)
                R[:, r['ia']] += Fb[:, :5]; R[:, r['ib']] -= Fb[:, :5]; R[:, r['ie']] += Fb[:, 5:]
                ix = np.r_[r['ia'], r['ib'], r['ie']]; T = np.zeros((11, 16)); T[:5, :5] = np.eye(5); T[:5, 5:10] = -np.eye(5); T[5:, 10:] = np.eye(6)
                KT[:, ix[:, None], ix] += T.T @ Kb @ T
            err = np.abs(R[:, fr]).max(1) / scale
            if err.max() < tol: break
            dq = np.linalg.solve(KT[:, fr[:, None], fr], R[:, fr][..., None])[..., 0]
            lim = np.minimum(1, 0.6 / np.maximum(np.abs(dq).max(1), 1e-12)); q[:, fr] += dq * lim[:, None]
        s.err, s.its = err.max(), k
        if s.err > 1e-3: print(f'WARNING: load balance left {s.err:.1e} in a load case')
        return q

    def lamina_loads(s, q): return [r['cs'] * s.squeeze(q, r, p)**(10 / 9) for r, p in zip(s.rows, s.pre)]

    def set_preload(s, F0):
        """axial force in each row with no outside load; found by secant on the squeeze given at assembly"""
        f = np.zeros((1, s.nd)); a, b = 0.0, 0.03
        ax = lambda p: (s.__setattr__('pre', [p] * len(s.rows)), s.lamina_loads(s.solve(f)))[1][0].sum() * np.sin(s.rows[0]['alpha'])
        while ax(b) < F0: a, b = b, 1.5 * b
        for _ in range(40):
            m = (a + b) / 2; a, b = (m, b) if ax(m) < F0 else (a, m)
        s.pre = [(a + b) / 2] * len(s.rows); return s.pre[0]


def life_and_stress(r, w):
    """basic reference life in million turns (inner ring at rest, outer ring turning) and peak line pressure, for each case"""
    wf = w * r['stress_riser']; qi = (wf**4.5).mean(1)**(1 / 4.5); qe = (wf**4).mean(1)**.25
    S = ((qi / r['qci'])**4.5 + (qe / r['qce'])**4.5).sum(1); L = np.where(S > 0, np.maximum(S, 1e-60)**(-8 / 9), 1e12)
    ql = w / (r['Lwe'] / r['ns']); p = np.sqrt(ql.max((1, 2)) * E / (1 - NU**2) / (np.pi * r['Dw'] * (1 - r['gm']))); return L, p
