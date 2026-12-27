#!/usr/bin/env python3
"""Own finite element column for the tower and pile (published cans, clamped at the seabed): first frequency with the mass the physics uses
and with the mass the parts list adds up to. Hermite beams, weight softening, rotor and nacelle as a point mass with inertia. No code shared with model/tower.js."""
import csv, json, os, numpy as np
root = os.environ.get('REPO') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
ref = json.load(open(os.path.join(root, 'reference/iea15.json'))); S = [r for r in ref['tower']['sections']['rows']]
def freq(m_top, up=4.56, I=3.2e8, E=200e9, rho=7800., outfit=1.0, extra=100e3, n=175):
    z = np.linspace(-30, 144.386, n + 1); K = np.zeros((2 * n + 2,) * 2); M = K.copy(); zz = [r[0] for r in S]; N = m_top * 9.81
    for e in range(n - 1, -1, -1):
        L = z[e+1] - z[e]; zm = (z[e] + z[e+1]) / 2; D = np.interp(zm, zz, [r[1] for r in S]); t = np.interp(zm, zz, [r[2] for r in S]) / 1000; A = np.pi * (D - t) * t; Iy = np.pi / 64 * (D**4 - (D - 2*t)**4); mu = rho * A * outfit
        if zm < 15 < zm + L: N += extra * 9.81; M[2*e, 2*e] += extra
        k = E * Iy / L**3 * np.array([[12, 6*L, -12, 6*L], [6*L, 4*L*L, -6*L, 2*L*L], [-12, -6*L, 12, -6*L], [6*L, 2*L*L, -6*L, 4*L*L]]); g = (N + mu * L * 9.81 / 2) / (30 * L) * np.array([[36, 3*L, -36, 3*L], [3*L, 4*L*L, -3*L, -L*L], [-36, -3*L, 36, -3*L], [3*L, -L*L, -3*L, 4*L*L]]); N += mu * L * 9.81
        m = (mu + (1025 * np.pi / 4 * D * D if zm < 0 else 0)) * L / 420 * np.array([[156, 22*L, 54, -13*L], [22*L, 4*L*L, 13*L, -3*L*L], [54, 13*L, 156, -22*L], [-13*L, -3*L*L, -22*L, 4*L*L]]); s = slice(2*e, 2*e + 4); K[s, s] += k - g; M[s, s] += m
    i, j = 2 * n, 2 * n + 1; M[i, i] += m_top; M[i, j] += m_top * up; M[j, i] += m_top * up; M[j, j] += I + m_top * up**2
    w = np.linalg.eigvals(np.linalg.solve(M[2:, 2:], K[2:, 2:])); return np.sqrt(np.sort(w.real)[0]) / 2 / np.pi
R = list(csv.DictReader(open(os.path.join(root, 'parts.csv')))); f = lambda r: float(r['mass_kg'] or 0) * float(r['qty'] or 0)
rotor = sum(f(r) for r in R if r['area'] == 'rotor'); nac = sum(f(r) for r in R if r['area'] == 'nacelle'); d = json.load(open(os.path.join(root, 'build/derived.json'))); m = d['masses']; rna = m['hub_kg'] + m['nacelle_kg'] + m['yaw_bearing_kg'] + 3 * d['blade']['mass_kg']; cad = rotor + nac
blades = sum(f(r) for r in R if r['id'].startswith('blade') or r['id'] == 'root_insert'); hubside = rotor - blades
print(f'physics: rotor and nacelle {rna/1e3:.0f} t. Parts list: blades {blades/1e3:.0f}, hub side {hubside/1e3:.0f}, nacelle {nac/1e3:.0f}, together {cad/1e3:.0f} t, {100*(cad/rna-1):+.0f} %')
b = json.load(open(os.path.join(root, 'build.json')))['steps']; print('crane plan for "nacelle":', [s['lift']['mass_t'] for s in b if s['id'] == 'nacelle'], 't; parts list says nacelle plus hub', round((hubside + nac) / 1e3), 't')
for lab, mt, I in (('physics mass', rna, 3.2e8), ('parts list mass', cad, 3.2e8 * cad / rna)): print(f'{lab:16} {freq(mt, I=I):.4f} Hz clamped; once a turn at rated 0.1250 Hz; ratio {freq(mt, I=I)/0.125:.3f}')
