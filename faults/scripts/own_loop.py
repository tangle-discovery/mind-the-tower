#!/usr/bin/env python3
"""The skeptic's own small loop: does the published pitch controller hunt at a steady 12 m/s when the blade twists?
Shares no code with model/. Rotor: 24 rings with the published chord, twist and polars, wake memory after Oye (two lags, as in OpenFAST's DBEMT).
Moving parts: rotor speed, one bending shape per blade (all three together), tower fore and aft, pitch drive, speed filter, PI with the published gain table.
Twist: tip twist = -(A n^2) + B T (n: speed over rated, T: thrust in MN), shape along the blade by the growth of cm q c^2 over GJ (own integral); A and B are inputs.
Two answers: the eigenvalues of the loop about its steady point (no time step in them), and a run in time.
Usage: own_loop.py [table|run|sweep]"""
import json, os, sys
import numpy as np
from math import pi, cos, sin, radians, degrees
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_bem as O
RHO = 1.225; N = 24; S = O.stations(N); r, ds, c, tw, cone, Rt = S['r'], S['ds'], S['c'], S['tw'], S['cone'], S['Rt']; ALF = S['pol'][0][0]; CL = np.array([p[1] for p in S['pol']]); CD = np.array([p[2] for p in S['pol']]); I_ = np.arange(N)
rows = np.array(O.B['beam']['rows']); m = np.interp(S['eta'], rows[:, 0], rows[:, 3]); W0 = 7.5 * pi / 30
C = json.load(open(os.path.join(os.environ.get('REPO', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')), 'build/derived.json')))['control']; KP, KI = C['pitch_kp_s'], C['pitch_ki']
J = 3 * np.sum(m * r * r * ds) + 6e6                                       # hub and generator rotor about 2 % on top
phi = S['eta'] ** 2 * (1.9 - .9 * S['eta'])                                # bending shape, tip = 1; near the first flap shape of a tapered blade
MF = np.sum(m * phi ** 2 * ds); SF = np.sum(m * phi * ds); WF = 2 * pi * .56      # first flap swing, published 0.555 Hz standing still
def pol(al): x = (np.clip(al, -179, 179) + 180) * 4; k = x.astype(int); g = x - k; return CL[I_, k] * (1 - g) + CL[I_, k + 1] * g, CD[I_, k] * (1 - g) + CD[I_, k + 1] * g
GJ = np.array([0.]);
def twist_shape():
    j = O.B['beam'].get('columns'); k = next((i for i, x in enumerate(j or []) if 'GJ' in str(x)), None)
    q = (r / Rt) ** 2 * c ** 2; mt = np.cumsum((q * ds)[::-1])[::-1]
    gj = np.interp(S['eta'], rows[:, 0], rows[:, k]) if k is not None else c ** 3.2
    t = np.cumsum(mt / gj * ds); return t / t[-1]
PSI = twist_shape()
class Loop:
    def __init__(s, U=12., twist=(5.9, 1.10), kg=1., shift=0., wake=1., tower=True, flap=True, act=3.14, filt=1.0081, ztow=.01, ftow=.17, kpg=1., kig=1.): s.__dict__.update(locals()); s.Qr = 15.665e6 / W0
    def aero(s, x):
        w, th, ut, vq = x['w'], x['th'], x['ut'], x['vq']; Wa, Wt = x['Wa'], x['Wt']
        va = (s.U - ut) * np.cos(cone) - vq * phi - Wa * np.cos(cone); vt = w * r + Wt; f = np.arctan2(va, vt); V2 = va * va + vt * vt; n2 = (w / W0) ** 2
        T = x.get('T', 1.7)
        for _ in range(4 if s.twist else 1):                               # twist follows the load at once: the blade's own twisting is 40 times faster than the loop
            e = np.radians(-s.twist[0] * n2 + s.twist[1] * T) * PSI if s.twist else 0.
            cl, cd = pol(np.degrees(f - tw - th + e)); q = .5 * RHO * V2 * c; fn = q * (cl * np.cos(f) + cd * np.sin(f)); ft = q * (cl * np.sin(f) - cd * np.cos(f)); T = 3 * np.sum(fn * np.cos(cone) * ds) / 1e6
        sf = np.maximum(.02, np.abs(np.sin(f))); F = np.maximum(.02, (2 / pi) * np.arccos(np.exp(-np.minimum(30, 1.5 * (Rt - r) / (r * sf)))) * (2 / pi) * np.arccos(np.exp(-np.minimum(30, 1.5 * (r - O.Rh) / (O.Rh * sf)))))
        CT = 3 * fn / (.5 * RHO * s.U ** 2 * 2 * pi * r) / F; a = np.where(CT < .96, .5 * (1 - np.sqrt(np.maximum(0, 1 - np.minimum(CT, .96)))), (18 * F - 20 - 3 * np.sqrt(np.maximum(0, CT * F * (50 - 36 * F) + 12 * F * (3 * F - 4)))) / (36 * F - 50))
        Wq = a * s.U; Wtq = 3 * ft / (4 * pi * r * RHO * F * np.maximum(1., s.U * (1 - a))); return fn, ft, T * 1e6, 3 * np.sum(ft * r * ds), Wq, Wtq, a, e
    # state: rotor speed, filtered speed and its rate, integral, pitch, pitch rate, bend, bend rate, tower, tower rate, wake (4 per ring)
    def un(s, y): return dict(w=y[0], wf=y[1], dwf=y[2], Ip=y[3], th=y[4], dth=y[5], q=y[6], vq=y[7], ut_x=y[8], ut=y[9], Ya=y[10:10 + N], Wa=y[10 + N:10 + 2 * N], Yt=y[10 + 2 * N:10 + 3 * N], Wt=y[10 + 3 * N:])
    def f(s, y):
        x = s.un(y); fn, ft, T, Q, Wq, Wtq, a, e = s.aero(x); d = np.zeros_like(y); d[0] = (Q - s.Qr) / J
        d[1] = x['dwf']; d[2] = s.filt ** 2 * (x['w'] - x['wf']) - 1.4 * s.filt * x['dwf']; er = W0 - x['wf']; com = x['Ip'] + s._kp(x['Ip'], er) * er
        g = np.interp(degrees(com) + s.shift, KI['pitch_deg'], KI['values']) * s.kg * s.kig; d[3] = g * er if (x['Ip'] > 0 or g * er > 0) else 0.; com = max(0., com)
        d[4] = x['dth']; d[5] = s.act ** 2 * (com - x['th']) - 1.414 * s.act * x['dth']
        MT = 1.20e6; Ff = np.sum(fn * phi * ds) - MF * (WF ** 2 * x['q'] + 2 * .005 * WF * x['vq']); Ft = T - MT * ((2 * pi * s.ftow) ** 2 * x['ut_x'] + 2 * s.ztow * 2 * pi * s.ftow * x['ut'])
        if s.flap and s.tower: A = np.array([[MF, SF], [3 * SF, MT]]); aa = np.linalg.solve(A, [Ff, Ft])
        else: aa = [Ff / MF if s.flap else 0., Ft / MT if s.tower else 0.]
        d[6] = x['vq'] if s.flap else 0.; d[7] = aa[0]; d[8] = x['ut'] if s.tower else 0.; d[9] = aa[1]
        am = np.sum(a * r * ds) / np.sum(r * ds); t1 = 1.1 / (1 - 1.3 * min(.5, am)) * Rt / s.U * max(s.wake, .02); t2 = (.39 - .26 * (r / Rt) ** 2) * t1; k = .6
        d[10:10 + N] = ((1 - k) * Wq - x['Ya']) / t1; d[10 + N:10 + 2 * N] = (x['Ya'] + k * Wq - x['Wa']) / t2; d[10 + 2 * N:10 + 3 * N] = ((1 - k) * Wtq - x['Yt']) / t1; d[10 + 3 * N:] = (x['Yt'] + k * Wtq - x['Wt']) / t2; return d
    def _kp(s, Ip, er):
        com = Ip
        for _ in range(3): com = Ip + np.interp(degrees(com) + s.shift, KP['pitch_deg'], KP['values']) * s.kg * s.kpg * er
        return np.interp(degrees(com) + s.shift, KP['pitch_deg'], KP['values']) * s.kg * s.kpg
    def steady(s):
        y = np.zeros(10 + 4 * N); y[0] = y[1] = W0; Wa = np.full(N, .15 * s.U); Wt = np.zeros(N); lo, hi = 0., radians(30)
        def at(th):
            nonlocal Wa, Wt; x = dict(w=W0, th=th, ut=0., vq=0., Wa=Wa, Wt=Wt)
            for _ in range(80):
                fn, ft, T, Q, Wq, Wtq, a, e = s.aero(x); x['Wa'] = x['Wa'] + .3 * (Wq - x['Wa']); x['Wt'] = x['Wt'] + .3 * (Wtq - x['Wt'])
            Wa, Wt = x['Wa'], x['Wt']; return fn, T, Q
        for _ in range(32):
            th = (lo + hi) / 2; fn, T, Q = at(th)
            if Q > s.Qr: lo = th
            else: hi = th
        y[3] = y[4] = th; y[6] = np.sum(fn * phi * ds) / MF / WF ** 2 if s.flap else 0.; y[8] = T / (1.20e6 * (2 * pi * s.ftow) ** 2) if s.tower else 0.; y[10:10 + N] = .4 * Wa; y[10 + N:10 + 2 * N] = Wa; y[10 + 2 * N:10 + 3 * N] = .4 * Wt; y[10 + 3 * N:] = Wt; s.T0 = T; return y
    def eig(s, y0=None):
        y0 = s.steady() if y0 is None else y0; n = len(y0); A = np.zeros((n, n)); h = np.full(n, 1e-4); h[:6] = 1e-6
        for i in range(n): p = y0.copy(); p[i] += h[i]; q = y0.copy(); q[i] -= h[i]; A[:, i] = (s.f(p) - s.f(q)) / 2 / h[i]
        l = np.linalg.eigvals(A); l = l[(l.imag > .1) & (l.imag < .95)]; return y0, l[np.argmax(l.real / np.abs(l))] if len(l) else complex(-1, 1e-3)      # none: nothing swings
    def run(s, t=400., dt=.02, kick=.01):
        y = s.steady(); y[0] *= 1 + kick; out = []
        for i in range(int(t / dt)): k1 = s.f(y); k2 = s.f(y + dt / 2 * k1); y = y + dt * k2; out.append((i * dt, y[0] * 30 / pi, degrees(y[4]), y[8], y[6]))
        return np.array(out)
def margin(**o):
    """the gain factor at which the loop begins to hunt"""
    lo, hi = .4, 3.; y = Loop(**o).steady(); z = lambda k: Loop(**{**o, 'kg': k}).eig(y)[1].real
    if z(hi) < 0: return float('inf')
    if z(lo) > 0: return 0.
    for _ in range(9): k = (lo * hi) ** .5; lo, hi = (k, hi) if z(k) < 0 else (lo, k)
    return lo
def line(nm, **o):
    y, l = Loop(**o).eig(); z = -l.real / abs(l); print(f"{nm:44} pitch {degrees(y[4]):5.2f}  swing {2 * pi / l.imag:5.1f} s  damping {100 * z:6.1f} %  gains may grow by {margin(**o):.2f}", flush=True)
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'table'; TW = (5.9, 1.10)
    if w == 'table':
        print(f'inertia {J / 1e6:.0f} Mkg m2, flap mass {MF / 1e3:.1f} t'); line('stiff in twist', twist=None); line('twisting blade', twist=TW); line('twist held at its mean (no change with load)', twist=(4.06, 0.)); line('twisting, table read 2.1 deg higher', twist=TW, shift=2.1); line('stiff, gains as at 2.1 deg less', twist=None, shift=-2.1)
        for k in (.5, .75, 1.25, 1.5, 0.): line(f'twisting, wake memory x {k}', twist=TW, wake=k)
        line('twisting, tower held', twist=TW, tower=False); line('twisting, no bending', twist=TW, flap=False); line('twisting, both held', twist=TW, flap=False, tower=False); line('twisting, tower damping 5 %', twist=TW, ztow=.05); line('twisting, tower at 0.151 Hz (as drawn)', twist=TW, ftow=.151); line('twisting, no pitch lag (30 rad/s)', twist=TW, act=30.); line('stiff, no pitch lag (30 rad/s)', twist=None, act=30.); line('twisting, speed filter twice as fast', twist=TW, filt=2.016)
    if w == 'sweep':
        for U in (11, 11.5, 12, 13, 14, 16, 20, 25): line(f'{U} m/s stiff, drive at once', U=U, twist=None, act=30.); line(f'{U} m/s twisting, drive at once', U=U, twist=TW, act=30.); line(f'{U} m/s twisting, drive 3.14 rad/s', U=U, twist=TW)
    if w == 'against':                                                       # the same cases as validation/openfast/hunting.csv, drive at once; growth of one swing to the next, small swings
        for nm, o in (('as published', dict(twist=TW)), ('gains cut 15 %', dict(twist=TW, kg=.85)), ('table read 2.1 deg higher', dict(twist=TW, shift=2.1)), ('wake without memory', dict(twist=TW, wake=0.)), ('stiff', dict(twist=None)), ('stiff, gains up 30 %', dict(twist=None, kg=1.3))):
            y, l = Loop(act=30., **o).eig(); print(f'{nm:28} pitch {degrees(y[4]):5.2f}  swing {2 * pi / l.imag:5.1f} s  each swing {100 * (np.exp(2 * pi * l.real / l.imag) - 1):+6.1f} %', flush=True)
    if w == 'edge':                                                          # where the hunting begins and ends in a steady wind, published gains, drive at once
        for U in (10.9, 11.2, 11.5, 12, 12.4, 12.6, 12.8, 13.2, 13.6):
            y, l = Loop(act=30., twist=TW, U=U).eig(); print(f'{U:5} m/s pitch {degrees(y[4]):5.2f}  swing {2 * pi / l.imag:5.1f} s  damping {-100 * l.real / abs(l):+5.1f} %  each swing {100 * (np.exp(2 * pi * l.real / l.imag) - 1):+6.1f} %', flush=True)
    if w == 'run':
        for nm, o in (('stiff', dict(twist=None)), ('twisting', dict(twist=TW)), ('twisting, drive at once', dict(twist=TW, act=20.)), ('twisting, drive at once, gains x 1.3', dict(twist=TW, act=20., kg=1.3))):
            z = Loop(**o).run(); e = z[z[:, 0] > 320]; print(f'{nm:40} last 80 s: pitch {e[:, 2].min():.2f} to {e[:, 2].max():.2f}, rpm {e[:, 1].min():.3f} to {e[:, 1].max():.3f}', flush=True)
