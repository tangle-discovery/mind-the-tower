#!/usr/bin/env python
"""Rotor and stator frame of the generator as shells in CalculiX: sag under weight and squeeze under the magnetic pull.
  python analysis/nacelle/airgap.py [--nt 80]
Hand checks sit beside each finite element number. Writes analysis/nacelle/airgap/shells_nt<N>.json; airgap/stack.py adds up everything that closes the gap."""
import sys, os, json, math, subprocess, argparse, csv, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / 'cad/nacelle')); OUT = HERE / 'airgap'; OUT.mkdir(exist_ok=True)
ap = argparse.ArgumentParser(); ap.add_argument('--nt', type=int, default=160); ap.add_argument('--threads', default='1'); A = ap.parse_args()
from layout import *; HERE = Path(__file__).resolve().parent
E = L.E; Es, NU, g = 206e3, .3, 9810.; W = Path(os.environ.get('WORK', '/tmp/airgap')) / f'n{A.nt}_{S:.3f}'; W.mkdir(parents=True, exist_ok=True)
RGJ = ROOT / 'analysis/nacelle/generator/results.json'; RB_ = json.loads((ROOT / 'analysis/nacelle/bearings/tables.json').read_text())
parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}
B1 = rg('gap_field_fundamental_T', 1.0); p_mag = rg('radial_stress_kPa', None); p_mag = (B1 ** 2 / (4 * 4e-7 * math.pi) / 1e6) if p_mag is None else p_mag / 1e3      # MPa, mean pull
g_eff = E.air_gap + E.magnet_h / 1.05; k_ump_hand = 2 * p_mag / g_eff * math.pi * E.r_so * E.stack                               # N per mm of offset


class Shell:
    """structured 8 node shells; corner grids are given, mid nodes added"""
    def __init__(s): s.key = {}; s.X = []; s.el = {}; s.t = {}; s.rho = {}
    def n(s, p):
        k = tuple(np.round(p, 2)); 
        if k not in s.key: s.key[k] = len(s.X) + 1; s.X.append(p)
        return s.key[k]
    def grid(s, name, f, us, vs, t, rho=7.85e-9, close=False):
        """f(u, v) -> xyz; quadratic patches"""
        s.t[name], s.rho[name] = t, rho; E_ = s.el.setdefault(name, []); m = lambda a: np.sort(np.r_[a, (a[1:] + a[:-1]) / 2]); U, V_ = m(np.asarray(us, float)), m(np.asarray(vs, float))
        N = np.array([[s.n(f(u, v_)) for v_ in V_] for u in U])
        for i in range(0, len(U) - 2, 2):
            for j in range(0, len(V_) - 2, 2): E_.append([N[i, j], N[i + 2, j], N[i + 2, j + 2], N[i, j + 2], N[i + 1, j], N[i + 2, j + 1], N[i + 1, j + 2], N[i, j + 1]])


cyl = lambda r: (lambda th, u: np.array([u, -r * math.sin(th), r * math.cos(th)])); disc = lambda u: (lambda th, r: np.array([u, -r * math.sin(th), r * math.cos(th)]))
def fin(th): return lambda r, u: np.array([u, -r * math.sin(th), r * math.cos(th)])
nt = A.nt; TH = np.linspace(0, 2 * math.pi, nt + 1)


def rotor():
    s = Shell(); R0 = (E.r_ri + E.r_ro) / 2; up = E.u_rp + q(14); r0 = E.rot_pcd / 2; ub = E.u_rim1 + E.t_brake / 2; per = 2 * math.pi * R0
    us = np.r_[up, np.linspace(E.u0, E.u1, 9), ub]; extra = (parts['magnet_row'] + parts['magnet_carrier'] + parts['magnet_key']) / 1e3 / (per * E.stack) / E.rotor_yoke
    s.grid('RIMA', cyl(R0), TH, us[:2], E.rotor_yoke); s.grid('RIM', cyl(R0), TH, us[1:10], E.rotor_yoke, 7.85e-9 + extra); s.grid('RIMB', cyl(R0), TH, us[9:], E.rotor_yoke)
    rr_ = L.r_shfl + q(35); rs = np.linspace(rr_, R0, 9); hole = 1 - 20 * math.pi / 4 * q(600) ** 2 / (math.pi * (R0 ** 2 - r0 ** 2)); h = lambda r: np.interp(r, [rr_, R0], [q(v('rotor_box_depth_in')), q(v('rotor_box_depth_out'))])
    front = lambda th, r: np.array([up - h(r), -r * math.sin(th), r * math.cos(th)])
    s.grid('HUBR', disc(up), TH, [r0, rr_], q(100)); s.grid('HUBC', cyl(rr_), TH, np.linspace(up - h(rr_), up, 3), q(70)); s.grid('PLATE', disc(up), TH, rs, q(v('rotor_plate_back')), 7.85e-9 * hole); s.grid('PLATEF', front, TH, rs, q(v('rotor_plate_front')), 7.85e-9 * hole)
    s.grid('RIMC', cyl(R0), TH, [up - h(R0), up], q(40))
    for i in range(20): th = 2 * math.pi * i / 20; s.grid('RIB', lambda r, x, th=th: np.array([up - x * h(r), -r * math.sin(th), r * math.cos(th)]), rs, [0, .5, 1.], q(v('rotor_rib')))
    s.grid('BRAKE', disc(ub), TH, np.linspace((E.r_brake[0]), R0, 3), E.t_brake)
    fix = [s.n(disc(up)(t, r0)) for t in np.linspace(0, 2 * math.pi, 2 * nt + 1)]
    return s, fix, ('RIM', -1), R0


def stator():
    s = Shell(); R0 = E.r_sy - E.stator_rim / 2; rt = E.r_tube + E.t_tube / 2; a, b = E.u_sp; per = 2 * math.pi * R0; m = parts['stator_core'] + parts['stator_coil'] + parts['stator_pressure'] + parts['slot_wedge']
    us = np.unique(np.r_[E.u0, np.linspace(a, b, 7), E.u1]); s.grid('RIM', cyl(R0), TH, us, E.stator_rim, 7.85e-9 + m / 1e3 / (per * E.stack) / E.stator_rim)
    s.grid('TUBE', cyl(rt), TH, np.r_[np.linspace(a, b, 7), L.u_bed - E.t_sfl], E.t_tube); rs = np.linspace(rt, R0, 9); hole = 1 - 20 * math.pi / 4 * q(620) ** 2 / (math.pi * (R0 ** 2 - rt ** 2))
    for u in (a, b): s.grid('PLATES', disc(u), TH, rs, E.t_sp, 7.85e-9 * hole)
    for i in range(20): th = 2 * math.pi * i / 20; s.grid('WEB', fin(th), rs, np.linspace(a, b, 7), q(20) * .75)
    fix = [s.n(cyl(rt)(t, L.u_bed - E.t_sfl)) for t in np.linspace(0, 2 * math.pi, 2 * nt + 1)]
    return s, fix, ('RIM', 1), R0


def solve(name, s, fix, face, R0):
    X = np.array(s.X); elset, sg = face; f = open(W / f'{name}.inp', 'w'); f.write('*NODE, NSET=ALL\n'); [f.write(f'{i + 1},{p[0]:.5f},{p[1]:.5f},{p[2]:.5f}\n') for i, p in enumerate(X)]; k = 0
    for nm, E_ in s.el.items(): f.write(f'*ELEMENT, TYPE=S8R, ELSET={nm}\n'); [f.write(f"{k + i + 1},{','.join(map(str, e))}\n") for i, e in enumerate(E_)]; k += len(E_)
    for nm in s.el: f.write(f'*MATERIAL, NAME=M{nm}\n*ELASTIC\n{Es},{NU}\n*DENSITY\n{s.rho[nm]:.8g}\n*SHELL SECTION, ELSET={nm}, MATERIAL=M{nm}\n{s.t[nm]:.8g}\n')
    f.write('*NSET, NSET=FIX\n'); [f.write(f'{i}\n') for i in sorted(set(fix))]; f.write('*BOUNDARY\nFIX,1,6\n')
    # radial pull as nodal forces on the magnet length: consistent 8 node weights (-1/12, 1/3)
    F = np.zeros((len(X), 3)); 
    for e in s.el[elset]:
        P_ = X[np.array(e) - 1]; ar = np.linalg.norm(np.cross(P_[2] - P_[0], P_[3] - P_[1])) / 2; um = P_[:4, 0].mean()
        if not (E.u0 - 1 < um < E.u1 + 1): continue
        for j, n_ in enumerate(e): p = X[n_ - 1]; r_ = math.hypot(p[1], p[2]); F[n_ - 1] += np.array([0, p[1], p[2]]) / r_ * sg * p_mag * ar * (E.r_so / R0) * (-1 / 12 if j < 4 else 1 / 3)
    down = np.array([math.sin(math.radians(L.tilt)), 0, -math.cos(math.radians(L.tilt))])                        # gravity in the shaft frame
    for load in ('grav', 'pull') + (('saddle',) if name == 'stator' else ()):
        f.write('*STEP\n*STATIC\n')
        if load == 'grav': f.write('*DLOAD, OP=NEW\n' + ''.join(f'{nm},GRAV,{g},{down[0]:.6f},{down[1]:.6f},{down[2]:.6f}\n' for nm in s.el))
        elif load == 'saddle': f.write('*DLOAD, OP=NEW\n*CLOAD, OP=NEW\n*BOUNDARY\n' + ''.join(f'{i},1,1,{(2 * (X[i - 1][2] / math.hypot(*X[i - 1][1:])) ** 2 - 1):.6g}\n' for i in sorted(set(fix))))
        else: f.write('*DLOAD, OP=NEW\n*CLOAD, OP=NEW\n' + ''.join(f'{i + 1},{j + 1},{F[i, j]:.6g}\n' for i in range(len(X)) for j in (1, 2) if abs(F[i, j]) > 1e-9))
        f.write('*NODE FILE, OUTPUT=2D\nU,RF\n*EL FILE, OUTPUT=2D\nS\n*END STEP\n')
    f.close(); t = time.time(); r = subprocess.run(['ccx', name], cwd=W, env=dict(os.environ, OMP_NUM_THREADS=A.threads), capture_output=True, text=True)
    U, Sg, RFs, cur = [], [], [], None
    for ln in open(W / f'{name}.frd'):
        if ln.startswith(' -4'): cur = ln.split()[1]; (U if cur == 'DISP' else Sg if cur == 'STRESS' else RFs if cur == 'FORC' else []).append({}); continue
        if ln.startswith(' -1') and cur == 'FORC': RFs[-1][int(ln[3:13])] = float(ln[13:25]); continue
        if ln.startswith(' -1') and cur in ('DISP', 'STRESS'): (U if cur == 'DISP' else Sg)[-1][int(ln[3:13])] = [float(ln[13 + 12 * j:25 + 12 * j]) for j in range(3 if cur == 'DISP' else 6)]
        elif ln.startswith(' -3'): cur = None
    ids = np.array(sorted({n_ for e in s.el[elset] for n_ in e})); P_ = X[ids - 1]; keep = (P_[:, 0] > E.u0 - 1) & (P_[:, 0] < E.u1 + 1); ids, P_ = ids[keep], P_[keep]; th = np.arctan2(-P_[:, 1], P_[:, 2]); o = {}
    for load, u, sg_ in zip(('grav', 'pull', 'saddle'), U, Sg):
        d = np.array([u[i] for i in ids]); ur = -d[:, 1] * np.sin(th) + d[:, 2] * np.cos(th); res = {}
        for uu in sorted(set(np.round(P_[:, 0], 1))):
            m = np.abs(P_[:, 0] - uu) < .2; a, b = th[m], ur[m]; res[uu] = dict(mean=b.mean(), c1=2 * (b * np.cos(a)).mean(), c2=2 * (b * np.cos(2 * a)).mean(), min=b.min(), max=b.max(), ripple=(b - b.mean() - 2 * (b * np.cos(a)).mean() * np.cos(a) - 2 * (b * np.cos(2 * a)).mean() * np.cos(2 * a)).max())
        v_ = np.array(list(sg_.values())); vm = np.sqrt(.5 * ((v_[:, 0] - v_[:, 1]) ** 2 + (v_[:, 1] - v_[:, 2]) ** 2 + (v_[:, 2] - v_[:, 0]) ** 2) + 3 * (v_[:, 3:] ** 2).sum(1)); o[load] = dict(by_u=res, vm=float(np.percentile(vm, 99.8)))
    if len(RFs) > 2: o['saddle_force'] = float(sum(RFs[2].get(i, 0) * (2 * (X[i - 1][2] / math.hypot(*X[i - 1][1:])) ** 2 - 1) for i in set(fix)))
    print(f'{name}: {len(X)} nodes, {time.time() - t:.0f} s', flush=True); return o


def main():
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex: fr = ex.submit(solve, 'rotor', *rotor()); fs = ex.submit(solve, 'stator', *stator()); R_, S_ = fr.result(), fs.result()
    def pr(o, l_): d = o[l_]['by_u']; k = sorted(d); return {('front', 'middle', 'rear')[i]: d[k[j]] for i, j in enumerate((0, len(k) // 2, -1))}
    for n_, o in (('rotor', R_), ('stator', S_)):
        for l_ in ('grav', 'pull'): print(n_, l_, {k: {a: round(float(b), 3) for a, b in v_.items()} for k, v_ in pr(o, l_).items()}, 'vm', round(o[l_]['vm'], 1))
    print('saddle: 1 mm at the flange moves the gap by', {k: round(v_['c2'], 3) for k, v_ in pr(S_, 'saddle').items()}, 'mm, force', S_['saddle_force'] / 1e6, 'MN per mm', 'vm', S_['saddle']['vm'])
    # hand check: ring pulled by a uniform radial pressure, u = p R^2 / (E t)
    hand = dict(rotor_ring=p_mag * E.r_so * (E.r_ri + E.r_ro) / 2 / (Es * E.rotor_yoke), stator_ring=p_mag * E.r_so * (E.r_sy - E.stator_rim / 2) / (Es * E.stator_rim))
    rw = sum(parts[k] for k in parts if k.startswith(('rotor_rim', 'rotor_plate', 'magnet', 'brake_disc'))); json.dump(dict(nt=nt, rotor_mass_t=rw / 1e3, p_mag_MPa=p_mag, k_ump_hand_MN_mm=k_ump_hand / 1e6, hand=hand, rotor={l_: pr(R_, l_) for l_ in ('grav', 'pull')}, stator={l_: pr(S_, l_) for l_ in ('grav', 'pull', 'saddle')}, stator_saddle_force_N_per_mm=S_['saddle_force'], vm=dict(rotor_grav=R_['grav']['vm'], rotor_pull=R_['pull']['vm'], stator_grav=S_['grav']['vm'], stator_pull=S_['pull']['vm'])), open(OUT / f'shells_nt{nt}.json', 'w'), indent=1)
    print('hand', hand, 'pull MPa', round(p_mag, 4), 'ump hand MN/mm', round(k_ump_hand / 1e6, 3))


main()
