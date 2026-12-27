#!/usr/bin/env python3
"""The skeptic's own small sum for the published bedplate elbow, against analysis/nacelle/bedplate/elbow.py (shells, 428 MPa at rest). No finite elements, no shared code.
Semi-membrane theory of a curved, tapered tube (von Karman's ring harmonics, with Vlasov's warping so that the ends count): at each of 201 stations along the bend the unknowns are
the stretch, the bending and the ring harmonics w_n cos(n a), n = 2 to 9, a counted from the outside of the bend. The ring does not stretch round, the wall does not shear. Smallest energy, one linear solve.
Wall stress: along the tube E x strain, round it the bending of the ring, both faces; the shear force as beam shear. Von Mises.
Usage: elbow_own.py [check|loads|more|table]   needs numpy only"""
import sys, json, os, re
import numpy as np
from math import pi, sqrt, hypot, sin, cos, radians
E, NU, RHO, g = 205e9, .3, 7850., 9.81; G = E / 2.6
NH = np.arange(2, 10); A = np.linspace(0, 2 * pi, 145)[:-1]; dA = A[1]; CN = np.cos(np.outer(NH, A)); SN = np.sin(np.outer(NH, A)); ca, sa = np.cos(A), np.sin(A)
OUT = CN * ca + SN * sa / NH[:, None]                                       # how far a ring harmonic moves the wall away from the centre of the bend

def solve(s, r, t, R, M, N, V, left='held', right='held', ring=None, legs=False):
    """s stations, r mean radius, t wall, R bend radius (inf: straight), M bending, N pull, V shear. Ends: held (no oval, no warp), round (no oval, warps freely), free, or a ring (depth radially, length along the tube, at station index)."""
    m = len(s); ds = s[1] - s[0]; k = len(NH) + 2; K = np.zeros((m * k, m * k)); f = np.zeros(m * k); wt = np.full(m, ds); wt[[0, -1]] /= 2; B = []; D = E * t ** 3 / 12 / (1 - NU ** 2)
    for i in range(m):
        q = np.zeros((len(A), 3 * k)); lo = min(max(i - 1, 0), m - 3); c0 = (i - lo) * k; j = 1 + r[i] * ca / R[i]; q[:, c0] = 1; q[:, c0 + 1] = r[i] * ca; q[:, c0 + 2:c0 + k] += OUT.T / R[i]          # only the station and its two neighbours are kept
        W = -(r[i] / NH ** 2)[None, :] * CN.T / ds ** 2                       # warping needs the second derivative of w_n
        if 0 < i < m - 1: q[:, 2:k] += W; q[:, 2 * k + 2:] += W; q[:, k + 2:2 * k] -= 2 * W
        elif i == 0 and left == 'held': q[:, k + 2:2 * k] += 2 * W; q[:, 2:k] -= 2 * W
        elif i == m - 1 and right == 'held': q[:, k + 2:2 * k] += 2 * W; q[:, 2 * k + 2:] -= 2 * W
        q /= j[:, None]; B.append((lo * k, q)); z = slice(lo * k, (lo + 3) * k); K[z, z] += (q * j[:, None]).T @ q * E * t[i] * r[i] * dA * wt[i]
        for a, n in enumerate(NH): K[i * k + 2 + a, i * k + 2 + a] += D[i] * ((n * n - 1) / r[i] ** 2) ** 2 * pi * r[i] * wt[i]
        f[i * k + 1] += M[i] * wt[i]; f[i * k] += N[i] * wt[i]
    for at, dep, lng in ring or []:                                             # a flange: stiff in its own plane and against warping out of it
        i = int(at); ip, io = lng * dep ** 3 / 12, dep * lng ** 3 / 12; a_, b_ = max(dep, lng), min(dep, lng); J = a_ * b_ ** 3 * (1 / 3 - .21 * b_ / a_ * (1 - b_ ** 4 / 12 / a_ ** 4))
        for a, n in enumerate(NH):
            c = i * k + 2 + a; K[c, c] += pi * E * ip * (n * n - 1) ** 2 / r[i] ** 3; kw = pi / r[i] ** 3 * (n * n - 1) ** 2 * E * io * G * J * n * n / (E * io + G * J * n * n) * (r[i] / n ** 2) ** 2; e = c - k; d2 = (1 / ds) ** 2 * kw; K[c, c] += d2; K[e, e] += d2; K[c, e] -= d2; K[e, c] -= d2
    dead = []; 
    if left in ('held', 'round'): dead += list(range(2, k))
    if right in ('held', 'round'): dead += list(range((m - 1) * k + 2, m * k))
    ok = np.setdiff1d(np.arange(m * k), dead); x = np.zeros(m * k); x[ok] = np.linalg.solve(K[np.ix_(ok, ok)], f[ok]); o = {'w': x.reshape(m, k)[:, 2:], 'k': x.reshape(m, k)[:, 1]}
    mem = np.array([E * q @ x[lo:lo + 3 * k] for lo, q in B]); hb = np.array([-(E * t[i] / 2 / (1 - NU ** 2)) * ((NH ** 2 - 1) * o['w'][i] / r[i] ** 2) @ CN for i in range(m)]); tau = (V / (pi * r * t))[:, None] * sa
    vm = lambda a, b: np.sqrt(a * a - a * b + b * b + 3 * tau ** 2); o['mem'] = vm(mem, 0 * mem); o['peak'] = np.maximum(vm(mem + NU * hb, hb), vm(mem - NU * hb, -hb)); o['long'], o['hoop'] = mem, hb; return o

# ---- the published elbow: centre line a quarter ellipse from the tower top (0, 0) to the nose flange (5, 4.875), here x towards the rotor
def elbow(wall=.05, taper='wisdem', m=201):
    a = np.linspace(0, pi / 2, 20001); X, Z = 5 * (1 - np.cos(a)), 4.875 * np.sin(a); L = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; s = np.linspace(0, L[-1], m); q = np.interp(s, L, a)
    d = np.hypot(6.5 * np.cos(q), 2.2 * np.sin(q)) if taper == 'wisdem' else 6.5 + (2.2 - 6.5) * s / s[-1]; R = ((5 * np.sin(q)) ** 2 + (4.875 * np.cos(q)) ** 2) ** 1.5 / (5 * 4.875); return s, q, 5 * (1 - np.cos(q)), 4.875 * np.sin(q), (d - wall) / 2, np.full(m, wall), R
def dead_load(e, hang):
    s, q, X, Z, r, t, R = e; ds = s[1] - s[0]; w = 2 * pi * r * t * RHO * g; T = np.hypot(5 * np.sin(q), 4.875 * np.cos(q)); tx, tz = 5 * np.sin(q) / T, 4.875 * np.cos(q) / T; M, F = [], []
    for i in range(len(s)): o = np.arange(i, len(s)); u = np.full(len(o), ds); u[[0, -1]] /= 2; u = u if len(o) > 1 else 0 * u; M.append(sum(kg * g * (x - X[i]) for kg, x in hang) + np.sum(w[o] * u * (X[o] - X[i]))); F.append(sum(kg for kg, _ in hang) * g + np.sum(w[o] * u))
    M, F = np.array(M), np.array(F); return M, -F * tz, F * tx             # nose down: pull on the outside of the bend
ROOT = os.environ.get('REPO') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
def tabular(): nm = json.load(open(os.path.join(ROOT, 'reference/iea15.json')))['nacelle_masses']; return [(nm[i][0], -nm[i][1]) for i in ('Blades', 'Hub_System', 'lss', 'nose', 'mb1', 'mb2', 'generator', 'brake')]
def tower_top():
    """wall of the reference tower at its top, m, from the data file"""
    L = open(os.path.join(ROOT, 'reference/iea15/IEA-15-240-RWT.yaml')).read(); L = L[L.index('\n    tower:'):]; return [float(x) for x in re.search(r'thickness:.*?values: \[([^\]]*)\]', L, re.S)[1].split(',')][-1]
# the report's own table 5-1, page 26: tonnes and metres from the tower axis; blades from page 8, 65.25 t each, at the overhang of 11.35 m (their cone would put them further out)
REPORT = [(11394., 5.786), (226629., 5.545), (144963., 6.544), (15734., 6.208), (190000., 10.604), (2230., 6.582), (5664., 5.388), (3 * 65250., 11.35)]
def with_nose(e, hang, wall=.1, long=2.2):
    """the elbow with the report's turret nose bolted on, table 5-2: 2.2 m outside, 2.0 inside, 2.2 m long; the moment runs out along it"""
    s, q, X, Z, r, t, R = e; ds = s[1] - s[0]; n = int(round(long / ds)); M, N, V = dead_load(e, hang); u = np.arange(1, n + 1) / n; c = np.concatenate
    return (c([s, s[-1] + u * long]), c([q, np.full(n, pi / 2)]), c([X, 5 + u * long]), c([Z, np.full(n, 4.875)]), c([r, np.full(n, 1.05)]), c([t, np.full(n, wall)]), c([R, np.full(n, 1e9)])), (c([M, M[-1] * (1 - u)]), c([N, 0 * u]), c([V, V[-1] * (1 - u)]))
def with_tower(e, load, wall, long=13.):
    """the elbow standing on the tower instead of on rock: the same width straight down, wall as at the reference tower's top"""
    s, q, X, Z, r, t, R = e; ds = s[1] - s[0]; n = int(round(long / ds)); c = np.concatenate; o = np.ones(n); M, N, V = load
    return (c([np.arange(n) * ds, s + n * ds]), c([0 * o, q]), c([-1 * o, X]), c([-long + np.arange(n) * ds, Z]), c([o * (3.25 - wall / 2), r]), c([o * wall, t]), c([o * 1e9, R])), (c([o * M[0], M]), c([o * N[0], N]), c([0 * o, V])), n
def say(nm, o, e, base=None):
    s, q, X, Z, r, t, R = e; ft = s[np.argmax(X >= 0)]; le = s[np.argmax(X >= 5 - 1e-6)] - ft; keep = ((s - ft) / le > .02) & ((s - ft) / le < .97); P = o['peak'][keep]; i, j = np.unravel_index(P.argmax(), P.shape); ii = np.where(keep)[0][i]; be = BEAM(e, o)[ii]
    w = o['w'] @ np.c_[np.cos(NH * 0), np.cos(NH * pi / 2)]; print(f"{nm:58} peak {P.max() / 1e6:5.0f} MPa at {q[ii] / (pi / 2):.2f} of the bend, {np.degrees(A[j]):3.0f} deg round; along the wall only {o['mem'][keep].max() / 1e6:4.0f}; straight beam {be / 1e6:4.0f}; mouth {1e3 * np.min((o['w'] @ (np.cos(NH * 0) + np.cos(NH * pi)))):+4.0f} / {1e3 * np.max(o['w'] @ (2 * np.cos(NH * pi / 2))):+4.0f} mm", flush=True); return P.max()
def BEAM(e, o): r, t = e[4], e[5]; return np.abs(o['M']) / (pi * r * r * t) + np.abs(o['N']) / (2 * pi * r * t)
def run(nm, e, hang, nose=False, tower=0, foot=(.2, .35), **kw):
    M, N, V = dead_load(e, hang)
    if nose: e, (M, N, V) = with_nose(e, hang)
    if tower: e, (M, N, V), n = with_tower(e, (M, N, V), tower); kw['ring'] = [(i + n, a, b) for i, a, b in kw.get('ring', [])] + [(n, *foot)]
    o = solve(e[0], e[4], e[5], e[6], M, N, V, **kw); o['M'], o['N'] = M, N; return say(nm, o, e)
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'table'
    if w in ('check', 'table'):                                              # bend of R/r = 3, h = 0.1, 90 degrees, between straight legs: endless: 8.35 (Clark and Reissner) to 9.05 (Oak Ridge) and 16.5; with legs the project's shells give 9.2 and 15.0
        r0, R0 = 1., 3.; t0 = .1 * r0 * r0 / R0; Mo = 1e6; nom = Mo / (pi * r0 ** 2 * t0)
        for nm, leg in (('endless bend', 0), ('90 degrees with straight legs of 6 radii', 6.)):
            Lb = R0 * pi / 2 if leg else 1e6; s = np.linspace(0, Lb + 2 * leg, 241 if leg else 5); inb = (s >= leg - 1e-9) & (s <= leg + Lb + 1e-9); R = np.where(inb, R0, 1e9); one = np.ones_like(s); o = solve(s, r0 * one, t0 * one, R, Mo * one, 0 * s, 0 * s, left='free' if not leg else 'held', right='free' if not leg else 'held')
            tr = np.maximum(np.abs(o['hoop']), np.maximum(np.abs(o['long'] + NU * o['hoop'] - o['hoop']), np.maximum(np.abs(o['long'] + NU * o['hoop']), np.maximum(np.abs(o['long'] - NU * o['hoop'] + o['hoop']), np.abs(o['long'] - NU * o['hoop'])))))
            print(f"check, {nm}: stress {tr[inb].max() / nom:.2f} times the beam, bends {np.mean(o['k'][inb]) * E * pi * r0 ** 3 * t0 / Mo:.1f} times as far")
    tab = tabular(); e = elbow(); mo = lambda h: sum(kg * g * (x - 5) for kg, x in h) / 1e6
    if w in ('loads', 'table'): print(f'hanging on the nose flange: data file {sum(k for k, _ in tab) / 1e3:.0f} t, {mo(tab):.1f} MNm; the report\'s own table 5-1 and blades {sum(k for k, _ in REPORT) / 1e3:.0f} t, {mo(REPORT):.1f} MNm')
    if w in ('table', 'more'):
        last = len(e[0]) - 1; at = int(np.argmin(np.abs(e[2] - 4.593)))
        run('the nose tube bolted on, 100 mm wall, no flange', e, tab, nose=True, right='free')
        run('the nose tube and the flange pair as drawn, 80 x 200 mm', e, tab, nose=True, right='free', ring=[(last, .08, .2)])
        run("the nose tube and the report's 3.9 t flange inside", e, tab, nose=True, right='free', ring=[(at, .291, .273)])
        T = tower_top(); c = elbow(m=101); lc = len(c[0]) - 1; ac = int(np.argmin(np.abs(c[2] - 4.593)))
        run(f'standing on the tower, wall {1e3 * T:.0f} mm, foot ring as drawn', c, tab, tower=T, right='free', ring=[(lc, .125, .1)])
        run('tower, foot ring, nose tube', c, tab, tower=T, nose=True, right='free')
        run("tower, foot ring, nose tube and the report's 3.9 t flange", c, tab, tower=T, nose=True, right='free', ring=[(ac, .291, .273)])
        run('the same on a foot ring of 28 t, the whole yaw system of the data file', c, tab, tower=T, nose=True, foot=(.42, .42), right='free', ring=[(ac, .291, .273)])
        run("the same on a foot ring of 100 t, the whole yaw system of the report", c, tab, tower=T, nose=True, foot=(.79, .79), right='free', ring=[(ac, .291, .273)])
        if w == 'table':
            base = run('as the project: ring 125 x 100 mm at the mouth, foot held', e, tab, right='free', ring=[(last, .125, .1)])
            run('mouth held round and flat (stiffest nose there can be)', e, tab)
            run('mouth held round, free to warp', e, tab, right='round')
            run("the report's own flange, 3.9 t: 291 deep, 273 long, 4.59 m out", e, tab, right='free', ring=[(at, .291, .273)])
            run('the same flange at the mouth itself', e, tab, right='free', ring=[(last, .291, .273)])
            run('both: flange inside and mouth held', e, tab, ring=[(at, .291, .273)])
            run("the report's own masses", e, REPORT, right='free', ring=[(last, .125, .1)])
            run("the report's masses and the report's flange", e, REPORT, right='free', ring=[(at, .291, .273)])
            run('straight taper instead of WISDEM\'s', elbow(taper='line'), tab, right='free', ring=[(last, .125, .1)])
            run('wall 81 mm, as if the printed 70.3 t were all tube', elbow(.0807), tab, right='free', ring=[(last, .125, .1)])
