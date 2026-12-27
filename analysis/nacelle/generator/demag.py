"""Demagnetisation check: B along the magnetisation in every magnet, at no load, rated, controller maximum and at the
peak of a sudden three phase short circuit at the terminals of one system, for several magnet temperatures.
Each segment carries the winding of one system only, so a fault of one system loads its own five segments fully.
"""
import json, math, os, sys, time
import numpy as np
from design import *
from fe import Unit, SEC
from hand import inductance
from em2d import rated, SQ2, mean_point, out

NX, NY = 64, 30


def field(U, g):
    """B along the magnetisation on an even grid 1 mm inside each block, 10 magnets."""
    mx = np.linspace(-g['bm'] / 2 + 1e-3, g['bm'] / 2 - 1e-3, NX); my = np.linspace(g['r_mi'] + 1e-3, g['r_mo'] - 1e-3, NY)
    MX, MY = np.meshgrid(my, mx, indexing='ij'); mt = np.arctan2(MY, MX); r = np.hypot(MX, MY); res = []
    for j in range(10):
        a = (j + .5) * SEC / 10; b, _ = U.at(U.B, r, mt + a, 'r'); d = a + U.alpha
        # beyond the interface the strip is not wrapped, so the direction of magnet j is a + alpha as built
        res.append((-1) ** j * (b[:, 0] * math.cos(d) + b[:, 1] * math.sin(d)).reshape(NY, NX))
    return np.array(res)


def short_circuit(g, lam_m, Ld, Lq, i0, omega):
    """d q equations with the terminals shorted at t = 0 from the operating point i0 (motor convention, peak amperes)."""
    R = rho_cu(100.0) * g['N_series'] * g['l_turn'] / (g['A_cu_side'] / g['Nc']) / g['a']; w = omega * g['pp']
    x = np.array([Ld * i0.real + lam_m, Lq * i0.imag]); dt = 2 * math.pi / w / 2000; tr = []

    def f(x):
        i = np.array([(x[0] - lam_m) / Ld, x[1] / Lq]); return np.array([-R * i[0] + w * x[1], -R * i[1] - w * x[0]]), i
    for n in range(6000):
        k1, i = f(x); k2, _ = f(x + dt / 2 * k1); k3, _ = f(x + dt / 2 * k2); k4, _ = f(x + dt * k3)
        tr.append((n * dt, i[0], i[1], 1.5 * g['pp'] * (x[0] * i[1] - x[1] * i[0]))); x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return np.array(tr)


def main():
    I = rated(ours()) * SQ2; res = dict(cases=[]); t0 = time.time()
    for T in (80.0, 100.0, 120.0):
        g = ours(); m = magnet(g['grade'], T); g['Br'], g['mur'] = m['Br'], m['mur']; U = Unit(g, 240, 2, 1.6); Le = inductance(g)['Le']
        U.solve(0, 0); lm = U.dq(U.linkage()).real; L = mean_point(U, -1j * I, 4)[2].mean(); Lq = -L.imag / I + Le; Ld = Lq
        for it in range(3):                                         # secant Ld at the fault current from the field solution
            tr = short_circuit(g, lm, Ld, Lq, -1j * I, g['omega'] * 1.1); k = int(np.argmin(tr[:, 1])); ip = complex(tr[k, 1], tr[k, 2])
            lam = mean_point(U, ip, 4)[2].mean(); Ld = (lam.real - lm) / ip.real + Le
        res.setdefault('fault', []).append(dict(T=T, lam_m=lm, Ld_mH=Ld * 1e3, Lq_mH=Lq * 1e3, id_peak=ip.real, iq_at_peak=ip.imag, i_peak_pu=float(np.abs(tr[:, 1] + 1j * tr[:, 2]).max() / I), i_steady_pu=float(abs(tr[-1, 1] + 1j * tr[-1, 2]) / I),
                                                T_peak_system_MNm=float(tr[np.argmax(np.abs(tr[:, 3])), 3] / 1e6), t_peak_ms=float(tr[k, 0] * 1e3)))
        if T == 100.0: res['trace'] = tr[::20].tolist()
        print(T, res['fault'][-1], flush=True)
        for nm, i in (('no load', 0j), ('rated', -1j * I), ('controller maximum', -1.12j * I), ('short circuit', ip)):
            fields = []
            for k in (0, 2, 4, 6): U.solve(k, i); fields.append(field(U, g))
            low = np.min(fields, axis=0); q = dict(T=T, case=nm, B_min=float(low.min()), B_p01=float(np.quantile(low, .001)), B_mean=float(np.mean(fields)))
            for gr in ('N40', 'N40SH', 'N42H', 'N42SH'):
                K = magnet(gr, T); q[gr] = dict(knee=K['Bknee'], margin=float(low.min() - K['Bknee']), area_below=float((low < K['Bknee']).mean()), drawn=K['inside'])
            res['cases'].append(q); print(q, flush=True)
            if T == 100.0 and nm == 'short circuit': j = int(np.argmin(low.min(axis=(1, 2)))); res['map'] = dict(B=np.round(low[j], 4).tolist(), knee_N40SH=magnet('N40SH', T)['Bknee'], knee_N40=magnet('N40', T)['Bknee'])
        out('demag', res)
    print('%.0f s' % (time.time() - t0))


if __name__ == '__main__': main()
