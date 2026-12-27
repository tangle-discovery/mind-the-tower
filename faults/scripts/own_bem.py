#!/usr/bin/env python3
"""The skeptic's own steady blade element momentum solver for the IEA 15 MW rotor. Shares no code with model/.
Reads only the published numbers (reference/iea15.json). Per annulus: bisection on the inflow angle (Ning 2014 form),
Prandtl tip and hub loss, Buhl's curve for heavy load, swirl included. Cone and prebend set the local radius and the slope
of the blade; tilt and shear by averaging 12 azimuths, each annulus sector standing alone.
Deflection: the blade as a cantilever, flapwise, structural twist, centrifugal pull included by iteration.
Usage: own_bem.py [table|deflect]"""
import json, sys, os
import numpy as np
from math import pi, sin, cos, acos, atan2, exp, sqrt, radians, degrees
here = os.path.dirname(os.path.abspath(__file__)); ref = json.load(open(os.path.join(here, '../../reference/iea15.json')))
B = ref['blade']; L = B['length_m']; Rh = ref['hub']['diameter'] / 2; CONE = radians(4); TILT = radians(6); RHO = 1.225; HUBH = 150.
g = lambda k, x: np.interp(x, B[k]['grid'], B[k]['values'])
AF = sorted(({'t': a['rthick'], 'a': np.array(a['alpha_deg']), 'cl': np.array(a['cl']), 'cd': np.array(a['cd'])} for a in ref['airfoils'].values()), key=lambda a: a['t'])
def polar(t):
    A = np.arange(-180, 180.01, 0.25); ts = [a['t'] for a in AF]; j = int(np.clip(np.searchsorted(ts, t), 1, len(ts) - 1)); w = float(np.clip((t - ts[j-1]) / (ts[j] - ts[j-1]), 0, 1))
    mix = lambda k: (1 - w) * np.interp(A, AF[j-1]['a'], AF[j-1][k]) + w * np.interp(A, AF[j]['a'], AF[j][k]); return A, mix('cl'), mix('cd')
def stations(n):
    e = np.linspace(0, 1, n + 1); e = 0.5 * (e + 0.5 * (1 - np.cos(pi * e))); m = (e[1:] + e[:-1]) / 2
    pb = lambda x: g('prebend_m', x); s = np.arctan(np.gradient(pb(np.linspace(0, 1, 401)), L / 400)); sl = np.interp(m, np.linspace(0, 1, 401), s)
    z = Rh + m * L; # prebend is negative x (upwind), along the coned x axis
    r = z * cos(CONE) + pb(m) * sin(CONE)
    return dict(eta=m, ds=np.diff(e) * L, r=r, x=pb(m), z=m * L, cone=CONE - sl, c=g('chord_m', m), tw=np.radians(g('twist_deg', m)), pol=[polar(t) for t in g('rthick', m)], Rt=(Rh + L) * cos(CONE) + pb(1.0) * sin(CONE))
def section(U, Om, r, c, th, pol, Rt, cone, dV=(0., 0.), loss=True, drag=True):
    """returns fn (normal to rotor plane, per metre of blade), ft (drives the rotor), a, alpha. dV: extra in-plane and axial speed from tilt"""
    Vx = (U + dV[0]) * cos(cone); Vy = Om * r + dV[1]; sig = 3 * c / (2 * pi * r)
    def resid(phi, full=False):
        s, co = sin(phi), cos(phi); al = degrees(phi - th); cl = np.interp(al, pol[0], pol[1]); cd = np.interp(al, pol[0], pol[2]); cn = cl * co + cd * s; ct = cl * s - cd * co
        F = 1.
        if loss: F = max(1e-4, (2 / pi) * acos(min(1, exp(-1.5 * max(Rt - r, 1e-6) / (r * abs(s))))) * (2 / pi) * acos(min(1, exp(-1.5 * max(r - Rh, 1e-6) / (Rh * abs(s))))))
        k = sig * (cn if drag else cl * co) / (4 * F * s * s); kp = sig * (ct if drag else cl * s) / (4 * F * s * co)
        if k <= 2 / 3: a = k / (1 + k)
        else:
            g1 = 2 * F * k - (10 / 9 - F); g2 = max(1e-12, 2 * F * k - F * (4 / 3 - F)); g3 = 2 * F * k - (25 / 9 - 2 * F); a = 1 - 1 / (2 * sqrt(g2)) if abs(g3) < 1e-6 else (g1 - sqrt(g2)) / g3
        ap = kp / (1 - kp)
        if full:
            W2 = (Vx * (1 - a)) ** 2 + (Vy * (1 + ap)) ** 2; q = 0.5 * RHO * W2 * c; return q * cn, q * ct, a, al, cl, cd
        return s / (1 - a) - Vx / Vy * co / (1 + ap)
    lo, hi = 1e-6, pi / 2
    if resid(lo) * resid(hi) > 0: lo, hi = -pi / 4, -1e-6
    if resid(lo) * resid(hi) > 0: return 0., 0., 0., 0., 0., 0.
    flo = resid(lo)
    for _ in range(60):
        m = (lo + hi) / 2; f = resid(m)
        if f * flo > 0: lo, flo = m, f
        else: hi = m
    return resid((lo + hi) / 2, True)
def rotor(U, rpm, pitch_deg, n=40, tilt=0., shear=0., nps=1, dtw=None, slope=None, **kw):
    S = stations(n); Om = rpm * pi / 30; p = radians(pitch_deg); FN = np.zeros(n); FT = np.zeros(n); AL = np.zeros(n); T = Q = 0.; dtw = np.zeros(n) if dtw is None else dtw
    for k in range(nps):
        psi = 2 * pi * k / nps
        for i in range(n):
            Ul = U * ((HUBH + S['r'][i] * cos(psi) * cos(tilt)) / HUBH) ** shear if shear else U
            f = section(Ul * cos(tilt), Om, S['r'][i], S['c'][i], S['tw'][i] + p + dtw[i], S['pol'][i], S['Rt'], S['cone'][i], dV=(0., -Ul * sin(tilt) * sin(psi)) if tilt else (0., 0.), **kw)
            cn = cos(S['cone'][i]); FN[i] += f[0] / nps; FT[i] += f[1] / nps; AL[i] += f[3] / nps
            T += 3 * f[0] * cn * S['ds'][i] / nps; Q += 3 * f[1] * S['r'][i] * S['ds'][i] / nps
    return dict(P=Q * Om / 1e6, T=T / 1e6, Q=Q, fn=FN, ft=FT, alpha=AL, S=S, Om=Om, cp=Q * Om / (0.5 * RHO * pi * S['Rt'] ** 2 * U ** 3), ct=T / (0.5 * RHO * pi * S['Rt'] ** 2 * U ** 2))
def bend(R, pitch_deg):
    """out of plane bending of the prebent blade under the loads of R: flap and edge about the structural axes, centrifugal pull on the bent shape"""
    S = R['S']; rows = np.array(B['beam']['rows']); z = S['z']; ds = S['ds']; m = np.interp(S['eta'], rows[:, 0], rows[:, 3]); EIf = np.interp(S['eta'], rows[:, 0], rows[:, 4]); EIe = np.interp(S['eta'], rows[:, 0], rows[:, 5]); th = np.radians(np.interp(S['eta'], rows[:, 0], rows[:, 2])) + radians(pitch_deg)
    u = np.zeros(len(z)); v = np.zeros(len(z)); Fc = m * R['Om'] ** 2 * (Rh + z) * cos(CONE)  # along the shaft normal
    for _ in range(200):
        x = u + S['x']; fx = R['fn'] + Fc * sin(CONE); fz = Fc * cos(CONE); fy = -R['ft']
        Mx = np.array([np.sum((fx * (z - z[i]) - fz * (x - x[i]))[i:] * ds[i:]) for i in range(len(z))])  # out of plane bending moment
        My = np.array([np.sum((fy * (z - z[i]) - fz * (v - v[i]))[i:] * ds[i:]) for i in range(len(z))])  # in plane
        kf = (Mx * np.cos(th) + My * np.sin(th)) / EIf; ke = (-Mx * np.sin(th) + My * np.cos(th)) / EIe; kx = kf * np.cos(th) - ke * np.sin(th); ky = kf * np.sin(th) + ke * np.cos(th)
        sx = np.cumsum(kx * ds) - kx * ds / 2; sy = np.cumsum(ky * ds) - ky * ds / 2; un = np.cumsum(np.sin(sx) * ds) - np.sin(sx) * ds / 2; vn = np.cumsum(np.sin(sy) * ds) - np.sin(sy) * ds / 2
        if np.max(np.abs(un - u)) < 1e-6: break
        u = 0.5 * (u + un); v = 0.5 * (v + vn)
    return dict(tip=un[-1] + sx[-1] * ds[-1] / 2, tipy=vn[-1] + sy[-1] * ds[-1] / 2, root=Mx[0] / 1e6, u=un)
if __name__ == '__main__':
    P = np.array(ref['performance']['rows']); mode = sys.argv[1] if len(sys.argv) > 1 else 'table'
    if mode == 'table':
        print('columns', ref['performance']['columns']); print('wind  | table P T      | own flat P T    | own tilt+shear P T   err%')
        for V in (5, 8, 10, 10.66, 15, 20, 25):
            row = [np.interp(V, P[:, 0], P[:, k]) for k in range(P.shape[1])]; pitch, rpm = row[1], row[5]
            a = rotor(V, rpm, pitch); b = rotor(V, rpm, pitch, tilt=TILT, shear=0.12, nps=12); print(f'{V:5.2f} pitch {pitch:6.3f} rpm {rpm:5.3f} | {row[4] * 0.5e-6 * RHO * pi * 120.97 ** 2 * V ** 3:7.3f} {row[7]:6.3f} | {a["P"]:7.3f} {a["T"]:6.3f} | {b["P"]:7.3f} {b["T"]:6.3f} | {100*(b["P"]/(row[4] * 0.5e-6 * RHO * pi * 120.97 ** 2 * V ** 3)-1):6.1f} {100*(b["T"]/row[7]-1):6.1f}')
        for n in (20, 40, 80): r = rotor(10, 9 * 10 / 120.97 * 30 / pi, 0, n=n); print('n', n, 'cp', round(r['cp'], 4), 'ct', round(r['ct'], 4))
    else:
        for V, rpm, p in ((8, 9 * 8 / 120.97 * 30 / pi, 0), (10.6, 7.5, 0), (10.66, 7.5, 1.9), (15, 7.5, 10.5), (25, 7.5, 22.8)):
            r = rotor(V, rpm, p); d = bend(r, p); print(f'{V:5.2f} m/s {rpm:.2f} rpm pitch {p:5.2f}: P {r["P"]:.2f} MW T {r["T"]:.3f} MN tip oop {d["tip"]:.2f} m ip {d["tipy"]:.2f} root flap {d["root"]:.1f} MNm')
