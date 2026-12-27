"""Why three published numbers for the same rotor (CP 0.489, 0.470, 0.462) differ, and which terms make each.
Runs NREL's CCBlade (inside WISDEM) on the published blade at 10 m/s, tip speed ratio 9, pitch 0, and changes one term at a time.
Usage: python ccblade_terms.py  (needs wisdem; reads ../../reference/iea15.json, writes ccblade_terms.csv and spline_drag.csv)
Area in CP and CT is pi (120.97 cos 4 deg)^2 throughout, as WISDEM does, unless the row says otherwise."""
import json, os, sys, csv, glob, re
import numpy as np
from wisdem.ccblade.ccblade import CCAirfoil, CCBlade
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, '../../reference/iea15.json')) as f: ref = json.load(f)
B = ref['blade']; L = B['length_m']; Rhub = 3.97; Rtip = 120.97
def ip(o, x): return np.interp(x, o['grid'], o['values'])
AF = sorted(ref['airfoils'].values(), key=lambda a: a['rthick'])
AOA = np.unique(np.r_[np.linspace(-180, -30, 50), np.linspace(-30, 30, 121), np.linspace(30, 180, 50)])

def write(name, rows):
    with open(os.path.join(here, name), 'w', newline='') as f: csv.writer(f).writerows(rows)

class Linear:  # polars read straight off the table, no smoothing
    def __init__(s, a, cl, cd): s.a, s.cl, s.cd = np.radians(a), cl, cd
    def evaluate(s, al, Re, return_cm=False): return float(np.interp(al, s.a, s.cl)), float(np.interp(al, s.a, s.cd))

def polars_yaml(eta, a=AOA):
    out = []
    for e in eta:
        t = float(ip(B['rthick'], e)); th = [f['rthick'] for f in AF]
        col = lambda k: np.array([np.interp(t, th, [np.interp(x, f['alpha_deg'], f[k]) for f in AF]) for x in a])
        out.append((a, col('cl'), col('cd')))
    return out

def polars_aerodyn(folder):
    out = []
    for i in range(50):
        with open(os.path.join(folder, f'IEA-15-240-RWT_AeroDyn15_Polar_{i:02d}.dat')) as f: T = f.read().split('\n')
        k = [j for j, l in enumerate(T) if 'NumAlf' in l][0]; n = int(T[k].split()[0])
        r = np.array([[float(x) for x in l.split()[:3]] for l in T[k + 3:k + 3 + n]]); out.append((r[:, 0], r[:, 1], r[:, 2]))
    return out

def run(n=50, polar='yaml', smooth=True, tip=True, hub=True, wake=True, drag=True, cd0=False, cone=4., tilt=0., shear=0., sect=1, prebend=True, U=10., tsr=9., pitch=0., area_R=None, pol=None, hubHt=150., Rref=None):
    eta = np.linspace(0, 1, n); r = Rhub + eta * L
    # CCBlade wants stations strictly inside the blade
    r[0] += 1e-3 * L; r[-1] -= 1e-3 * L
    P = pol or polars_yaml(eta); P = [(a, cl, cd * (0 if cd0 else 1)) for a, cl, cd in P]
    af = [CCAirfoil(a, [1e6], cl[:, None], cd[:, None]) if smooth else Linear(a, cl, cd) for a, cl, cd in P]
    pc = ip(B['prebend_m'], eta) if prebend else np.zeros(n)
    rot = CCBlade(r, ip(B['chord_m'], eta), ip(B['twist_deg'], eta), af, Rhub, Rtip, 3, 1.225, 1.81e-5, cone, tilt, 0., shear, hubHt, sect, pc, pc[-1], None, 0., tip, hub, wake, drag)
    Rc = Rtip * np.cos(np.radians(cone)); om = tsr * U / (Rref or Rc)
    o, _ = rot.evaluate([U], [om * 30 / np.pi], [pitch], coefficients=False)
    q = .5 * 1.225 * np.pi * (area_R or Rc) ** 2 * U ** 2
    return float(o['P'][0]) / q / U, float(o['T'][0]) / q

AD = os.environ.get('IEA15_AIRFOILS', 'IEA-15-240-RWT/OpenFAST/IEA-15-240-RWT/Airfoils')
rows = []
def add(name, **k):
    cp, ct = run(**k); rows.append([name, cp, ct]); print(f'{name:88s} CP {cp:.4f}  CT {ct:.4f}', flush=True)
base = dict()
add('A  base: cone 4, prebend, tip and hub loss, drag, no tilt, no shear, CCBlade splines')
add('A1 base, polars read straight off the table instead of CCBlade splines', smooth=False)
add('A2 base, no tip loss', tip=False); add('A3 base, no hub loss', hub=False); add('A4 base, no wake rotation', wake=False)
add('A5 base, drag left out of the induction only', drag=False); add('A6 base, drag set to zero everywhere', cd0=True)
add('A7 base, no cone', cone=0.); add('A8 base, no prebend', prebend=False); add('A8b base, flat rotor: no cone, no prebend', cone=0., prebend=False); add('A8c flat rotor, straight off the table', cone=0., prebend=False, smooth=False); add('A8d flat, no tip or hub loss, straight off the table', cone=0., prebend=False, smooth=False, tip=False, hub=False); add('A8e as A8d with zero drag', cone=0., prebend=False, smooth=False, tip=False, hub=False, cd0=True)
add('A9 base, area from 120.97 m instead of 120.68 m', area_R=Rtip)
add('A10 base, tilt 6 deg', tilt=6., sect=8); add('A11 base, shear 0.12', shear=.12, sect=8); add('A12 base, shear 0.20', shear=.2, sect=8)
add('A13 base, 100 stations', n=100)
hasAD = os.path.isdir(AD)
if hasAD: add('A14 base, AeroDyn polar files', pol=polars_aerodyn(AD))
if hasAD: add('A15 base, AeroDyn polar files, straight off the table', pol=polars_aerodyn(AD), smooth=False)
add('W  WISDEM definition: tilt 6, shear 0.12, 4 sectors, splines', tilt=6., shear=.12, sect=4)
add('W1 the same, polars straight off the table', tilt=6., shear=.12, sect=4, smooth=False)
if hasAD: add('S  ROSCO toolbox definition: AeroDyn polars, tilt 6, shear 0.20, 8 sectors, no prebend, R 120.97', pol=polars_aerodyn(AD), tilt=6., shear=.2, sect=8, prebend=False, area_R=Rtip, Rref=Rtip)
if hasAD: add('S1 the same, polars straight off the table', pol=polars_aerodyn(AD), tilt=6., shear=.2, sect=8, prebend=False, area_R=Rtip, Rref=Rtip, smooth=False)
rows += [['published: report table 2-3 design CP, CT', .489, .799], ['published: Cp_Ct_Cq.IEA15MW.txt at TSR 9, pitch 0', .4693, .7927], ['published: tabular.xlsx below rated, aero', .46158, .77831]]
write('ccblade_terms.csv', [['case', 'CP', 'CT']] + [[a, round(b, 5), round(c, 5)] for a, b, c in rows])
# how far CCBlade's own spline moves the polars, at angles the blade works at
eta = np.linspace(0, 1, 50); P = polars_yaml(eta); print('\nspline against table at the angle of best lift to drag'); S = []
for i in (12, 20, 28, 34, 40, 46):
    a, cl, cd = P[i]; s = CCAirfoil(a, [1e6], cl[:, None], cd[:, None]); m = (a > 0) & (a < 12); k = np.where(m)[0][np.argmax(cl[m] / cd[m])]; c = s.evaluate(np.radians(a[k]), 1e6)
    print(f'eta {eta[i]:.2f} alpha {a[k]:.1f} table cl {cl[k]:.3f} cd {cd[k]:.5f}  spline cl {c[0]:.3f} cd {c[1]:.5f}'); S.append([eta[i], a[k], cl[k], cd[k], float(c[0]), float(c[1])])
write('spline_drag.csv', [['span', 'alpha_deg', 'cl_table', 'cd_table', 'cl_spline', 'cd_spline']] + [[round(float(x), 6) for x in r] for r in S])
