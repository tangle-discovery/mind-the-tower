"""Shared by the support structure checks: which design and which tower top mass, layout, a beam finite element, wave numbers, result file.
Two switches, both read from the environment so that one command can run every case:
  SUPPORT_DESIGN  reference (published walls, no damper) or corrected (what we would build). Default from machine.json or design.json.
  TOP_MASS        reference (published 948 t) or drawn (build/masses.json, the parts we drew). Default: drawn, or reference with the reference design."""
import os
os.environ.setdefault('OMP_NUM_THREADS', '1')  # small matrices: one thread is faster than four
import sys, json, math, pathlib, fcntl
import numpy as np
from scipy.linalg import eigh
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(ROOT / 'cad/support'))
from layout import layout, load, stamp, RHO, bolt, stud_len, design_name, top_name, top_mass  # noqa
G9 = 9.81; RW = 1025.0
DESIGN, TOP = design_name(), top_name()
RESULTS = HERE / {('corrected', 'drawn'): 'results.json', ('reference', 'reference'): 'results_reference.json'}.get((DESIGN, TOP), f'results_{DESIGN}_{TOP}.json')
MAIN = RESULTS.name == 'results.json'  # the csv tables beside the results belong to the machine we would build
def csv_path(name): return HERE / (f'{name}.csv' if MAIN else f'{name}_{RESULTS.stem[8:]}.csv')
def save(name, d):  # several checks run at once, so the file is locked while it changes
    with open(HERE / '.results.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); r = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}; r['case'] = dict(support_design=DESIGN, tower_top_mass=TOP, stamp=machine()); r[name] = d; q = RESULTS.with_suffix('.tmp'); q.write_text(json.dumps(r, indent=1, sort_keys=True, default=float)); q.replace(RESULTS)
    return d
def machine(top=None): D, G = load(); return stamp(D, G, top_mass(D, top))  # changes with the dials, the tower top, the loads and the rules
def results(name): return (json.loads(RESULTS.read_text()) if RESULTS.exists() else {}).get(name)
def ring(od, t): di = od - 2 * t; return math.pi / 4 * (od ** 2 - di ** 2), math.pi / 64 * (od ** 4 - di ** 4)
def wavenumber(w, h):
    k = w * w / G9 / math.sqrt(math.tanh(w * w * h / G9))
    for _ in range(30): f = G9 * k * math.tanh(k * h) - w * w; k -= f / (G9 * math.tanh(k * h) + G9 * k * h / math.cosh(k * h) ** 2)
    return k
class Beam:
    """Vertical beam, two degrees of freedom a node (sway, slope). z nodes, EI and mass by element, springs and point masses added after."""
    def __init__(s, z, EI, mu, GAs=None, axial=None):
        s.z = np.asarray(z, float); n = len(z) * 2; s.K, s.M = np.zeros((n, n)), np.zeros((n, n))
        for e in range(len(z) - 1):
            L = z[e + 1] - z[e]; ph = 12 * EI[e] / (GAs[e] * L * L) if GAs is not None else 0; k = EI[e] / L ** 3 / (1 + ph); m = mu[e] * L / 420; i = 2 * e
            s.K[i:i + 4, i:i + 4] += k * np.array([[12, 6 * L, -12, 6 * L], [6 * L, (4 + ph) * L * L, -6 * L, (2 - ph) * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, (2 - ph) * L * L, -6 * L, (4 + ph) * L * L]])
            s.M[i:i + 4, i:i + 4] += m * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L], [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
            if axial is not None:  # compression softens: geometric stiffness, N positive in compression
                s.K[i:i + 4, i:i + 4] -= axial[e] / (30 * L) * np.array([[36, 3 * L, -36, 3 * L], [3 * L, 4 * L * L, -3 * L, -L * L], [-36, -3 * L, 36, -3 * L], [3 * L, -L * L, -3 * L, 4 * L * L]])
    def node(s, z): return int(np.argmin(abs(s.z - z)))
    def modes(s, n=4, fixed=()):
        free = [i for i in range(len(s.K)) if i not in set(fixed)]; w2, v = eigh(s.K[np.ix_(free, free)], s.M[np.ix_(free, free)], subset_by_index=[0, n - 1]); V = np.zeros((len(s.K), n)); V[free] = v; return np.sqrt(np.maximum(w2, 0)) / 2 / math.pi, V
