"""The blade from the inside out. Blade frame, millimetres.

section(x) gives, at span fraction x, the outer curve and every layer under it as thickness along the arc.
The same points make the lofted STEP skins and the page's cut segments, so the picture and the part cannot disagree.
Arc runs from the trailing edge along the suction side to the leading edge and back along the pressure side, 0 to 1.
"""
import json, math
import numpy as np
from params import *
REF = json.loads((ROOT / 'reference/iea15.json').read_text())
AF = {k: np.array(v['xy'], float) for k, v in REF['airfoils'].items()}
AF = {k: (v.T if v.shape[0] == 2 else v) for k, v in AF.items()}
ST = B['airfoil_stations']; Lb = G['blade_length_m'] * 1000
CH = (1 - np.cos(np.linspace(0, math.pi, 61))) / 2                       # chordwise stations, close together at both edges

def halves(name):
    p = AF[name]; i = int(np.argmin(p[:, 0])); a, b = p[:i + 1][::-1], p[i:]
    up, lo = (a, b) if a[:, 1].mean() > b[:, 1].mean() else (b, a)
    f = lambda q: np.interp(np.sqrt(CH), np.sqrt(np.maximum(q[:, 0], 0)), q[:, 1])
    return f(up), f(lo)
HV = {k: halves(k) for k in AF}
def unit_airfoil(x):
    rt = at('rthick', x); names = []
    for n, _ in ST:
        if not names or names[-1] != n: names.append(n)
    th = [AF_t[n] for n in names]
    for i in range(1, len(names)):
        if rt >= th[i] - 1e-9 or i == len(names) - 1:
            f = np.clip((th[i - 1] - rt) / max(th[i - 1] - th[i], 1e-9), 0, 1); a, b = HV[names[i - 1]], HV[names[i]]
            u, l = a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f; break
    k = rt / max((u - l).max(), 1e-9); return u * k, l * k
AF_t = {k: REF['airfoils'][k]['rthick'] for k in AF}

def outer(x, n=241):
    """Outer curve resampled evenly in arc with extra care at the leading edge. Returns points (xb, yb), arc 0..1, inward normals, in the blade frame at this span."""
    u, l = unit_airfoil(x); c = at('chord_m', x) * 1000; off = at('pitch_axis_offset_m', x) * 1000
    X = np.r_[CH[::-1], CH[1:]]; Y = np.r_[u[::-1], l[1:]]
    P = np.c_[Y * c, X * c - off]
    from scipy.interpolate import CubicSpline
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; d /= d[-1]
    cs = CubicSpline(d, P); q = np.linspace(0, 1, n); fine = np.linspace(0, 1, 4001); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cs(fine), axis=0), axis=1))]
    w = np.interp(q, L_ / L_[-1], fine); p = cs(w); t = cs(w, 1); t /= np.linalg.norm(t, axis=1, keepdims=True)
    N = np.c_[-t[:, 1], t[:, 0]]
    cen = p.mean(0)
    if np.sum((cen - p) * N) < 0: N = -N
    return p, q, N, L_[-1]
def frame(x, p):
    """Turn a section point by the local twist and move it by the prebend."""
    a = -math.radians(at('twist_deg', x)); c, d = math.cos(a), math.sin(a)
    return np.c_[p[:, 0] * c - p[:, 1] * d + at('prebend_m', x) * 1000, p[:, 0] * d + p[:, 1] * c]
def anchor(name, handle, x):
    a = B['anchors'][name][handle]; return float(np.interp(x, a['grid'], a['values']))
def arc_range(lname, x):
    for l in B['layers']:
        if l['name'] == lname: return anchor(l['start']['name'], l['start']['handle'], x), anchor(l['end']['name'], l['end']['handle'], x)
STACK = [('gelcoat', 'UV_protection'), ('triax_outer', 'Shell_skin'), ('core', None), ('triax_inner', 'Shell_skin_inner')]
CORE = [('cap_ss', 'Spar_Cap_SS'), ('cap_ps', 'Spar_Cap_PS'), ('le_glass', 'LE_reinforcement'), ('te_glass_ss', 'TE_reinforcement_SS'), ('te_glass_ps', 'TE_reinforcement_PS'), ('foam_te_ss', 'TE_SS_filler'), ('foam_le_ss', 'LE_SS_filler'), ('foam_le_ps', 'LE_PS_filler'), ('foam_te_ps', 'TE_PS_filler')]
ORDER = ['te_glass_ss', 'foam_te_ss', 'cap_ss', 'foam_le_ss', 'le_glass', 'foam_le_ps', 'cap_ps', 'foam_te_ps', 'te_glass_ps']
CNAME = dict(CORE)
BOND_WEB, BOND_TE, FOOT_W, FOOT_T = 10 * max(s, .5), 8 * max(s, .5), 110 * s, 6 * max(s, .5)     # millimetres
from functools import lru_cache
@lru_cache(None)
def section(x, m=(9, 13, 9, 9, 13, 9, 9, 13, 9)):
    """Interfaces between layers at span x: dict of arrays (points x 2), all with the same count at every span so stations can be joined."""
    p, q, N, P_ = outer(x, 721); f = lambda a, u: np.interp(u, q, a)
    rng = {k: arc_range(CNAME[k], x) for k in ORDER}; t = {k: layer(CNAME[k], x) for k in ORDER}
    w0, w1 = 0.0, 1.0; A, T, own = [], [], []
    for i, k in enumerate(ORDER):
        a, b = rng[k]; a = max(a, w0); b = max(b, a + 1e-5)
        u = a + (b - a) * ((1 - np.cos(np.linspace(0, math.pi, m[i]))) / 2 if k.startswith('foam') else np.linspace(0, 1, m[i]))
        th = np.full(m[i], t[k])
        if k.startswith('foam'):                                          # foam is bevelled to the height of its neighbours over at least five times the step
            for n_, e in ((ORDER[i - 1], a), (ORDER[i + 1], b)):
                d = abs(t[n_] - t[k]); r = max(5 * d, 40 * s) / P_; th = th + (t[n_] - t[k]) * np.clip(1 - np.abs(u - e) / r, 0, 1)
        A.append(u); T.append(th); own += [k] * m[i]; w0 = b
    A, T = np.concatenate(A), np.concatenate(T); own = np.array(own)
    O = np.c_[f(p[:, 0], A), f(p[:, 1], A)]; n = np.c_[f(N[:, 0], A), f(N[:, 1], A)]; n /= np.linalg.norm(n, axis=1, keepdims=True)
    # depth available before the two shells meet, less half the bond, matters only near the trailing edge
    gap = np.full(len(A), 1e9)
    for i, u in enumerate(A):
        oth = p[q > .5] if u < .5 else p[q < .5]; r = oth - O[i]; dn = r @ n[i]; dt = np.abs(r @ np.array([-n[i][1], n[i][0]])); j = np.argmin(dt + 1e6 * (dn < 0)); gap[i] = dn[j] if dt[j] < 60 * s and abs(u - .5) > .12 else 1e9
    av = np.maximum(gap / 2 - BOND_TE / 2, 0.5)
    c0 = np.full(len(A), layer('UV_protection', x)); c1 = c0 + layer('Shell_skin', x); c2 = c1 + T; c3 = c2 + layer('Shell_skin_inner', x)
    k = np.minimum(1, av / c3); lv = [np.zeros(len(A)), c0 * k, c1 * k, c2 * k, c3 * k]
    C = [frame(x, O + n * v[:, None]) for v in lv]; nn = frame(x, O + n) - frame(x, O)
    return dict(arc=A, own=own, C=C, n=nn, gap=gap, per=P_, t=t, rng=rng)
def inner_at(sec, u):
    """Point and inward normal on the inside surface at arc u."""
    a = sec['arc'] + np.arange(len(sec['arc'])) * 1e-9; P = np.array([np.interp(u, a, sec['C'][4][:, i]) for i in (0, 1)]); n = np.array([np.interp(u, a, sec['n'][:, i]) for i in (0, 1)]); return P, n / np.linalg.norm(n)
def strip(sec, u0, u1, lo, hi, n=9):
    """A band that follows the inside surface between arcs u0 and u1, from lo to hi millimetres off it."""
    U = np.linspace(u0, u1, n); r = [inner_at(sec, u) for u in U]; return np.array([p + v * lo for p, v in r]), np.array([p + v * hi for p, v in r])
def web(x, w):
    """Web w at span x: list of (name, finish, curve a, curve b). Skins turn outwards at both ends into bonded feet."""
    sec = section(x); a0, a1 = anchor(w, 'start_nd_arc', x), anchor(w, 'end_nd_arc', x)
    ts, tc = max(layer(w + '_skinLE', x, w), .8), max(layer(w + '_filler', x, w), 8 * s)
    (P0, n0), (P1, n1) = inner_at(sec, a0), inner_at(sec, a1); g = BOND_WEB + FOOT_T
    ax = (P1 - P0) / np.linalg.norm(P1 - P0); s0, s1 = P0 + ax * g / max(ax @ n0, .5), P1 - ax * g / max(-ax @ n1, .5)
    nrm = np.array([-ax[1], ax[0]]);  nrm = nrm if nrm[1] > 0 else -nrm                         # towards the trailing edge
    q = lambda d: np.array([s0 + nrm * d, s1 + nrm * d]); out = [('web_core', 'foam', q(-tc / 2), q(tc / 2)), ('web_skin', 'laminate_bare', q(tc / 2), q(tc / 2 + ts)), ('web_skin', 'laminate_bare', q(-tc / 2 - ts), q(-tc / 2))]
    fw = FOOT_W / sec['per']; bw = (FOOT_W + 14 * s) / sec['per']
    for a in (a0, a1):
        lo, hi = strip(sec, a - fw, a + fw, BOND_WEB, g); out.append(('web_foot', 'laminate_bare', lo, hi))
        lo, hi = strip(sec, a - fw, a + fw, 0, BOND_WEB); out.append(('bond', 'bond', lo, hi))
        for q_ in (-1, 1):                                                                        # squeeze-out: the bead of adhesive the press leaves along each edge of the foot
            e = a + q_ * fw; e2 = a + q_ * bw; r = [inner_at(sec, e), inner_at(sec, (e + e2) / 2), inner_at(sec, e2)]
            out.append(('bond', 'bond', np.array([r[0][0], r[1][0], r[2][0]]), np.array([r[0][0] + r[0][1] * (BOND_WEB + 5 * s), r[1][0] + r[1][1] * BOND_WEB * .95, r[2][0] + r[2][1] * .5])))
        P, n = inner_at(sec, a); sg = 1 if a == a0 else -1; b = P + n * g                          # adhesive or resin fillet between skin and foot
        for q_ in (-1, 1):
            o = nrm * q_ * (tc / 2 + ts); R = 22 * s; u_ = inner_at(sec, a + q_ * np.sign(sg) * 0)[0]
            tdir = np.array([-n[1], n[0]]); tdir = tdir if tdir @ (nrm * q_) > 0 else -tdir
            c = b + o; v = [c, c + tdir * R * .35 + n * R * .3, c + tdir * R]; out.append(('web_skin', 'laminate_bare', np.array([c, c, c]), np.array([c + n * R, v[1], v[2]])))
    return out
def te_bond(x):
    """Trailing edge adhesive between the two inner skins, with a concave squeeze-out face."""
    sec = section(x); a = sec['arc']; I = sec['C'][4]; h = len(a) // 2; L_ = 140 * s / sec['per']
    U = np.linspace(0.0005, L_, 9); f = lambda u: np.array([np.interp(u, a + np.arange(len(a)) * 1e-9, I[:, i]) for i in (0, 1)])
    A = np.array([f(u) for u in U]); B_ = np.array([f(1 - u) for u in U]); return [('bond', 'bond', A, B_)]
def le_joint(x):
    """The suction shell carries a lip that the pressure shell is glued on to, just behind the nose."""
    sec = section(x); a = anchor('LE', 'start_nd_arc', x); d = 1 / sec['per']; b = BOND_TE
    A, B_ = strip(sec, a + 8 * s * d, a + 120 * s * d, 0, b); out = [('bond', 'bond', A, B_)]
    U = np.linspace(a - 90 * s * d, a + 120 * s * d, 13); off = np.where(U < a - 40 * s * d, 0, np.clip((U - (a - 40 * s * d)) / (45 * s * d), 0, 1)) * b; r = [inner_at(sec, u) for u in U]
    out.append(('le_lip', 'laminate_bare', np.array([p + n * o for (p, n), o in zip(r, off)]), np.array([p + n * (o + 5 * s) for (p, n), o in zip(r, off)]))); return out

def loft(sts, zs, close_ends=True):
    """Join (curve a, curve b) at several z into a closed band. Returns V, N, F with crisp edges, few triangles."""
    A = np.array([np.c_[a, np.full(len(a), z)] for (a, b), z in zip(sts, zs)]); B_ = np.array([np.c_[b, np.full(len(b), z)] for (a, b), z in zip(sts, zs)]); V, N, F = [], [], []; base = 0
    mid = (A + B_) / 2
    def grid(G_, ref):
        nonlocal base
        du = np.gradient(G_, axis=1); dv = np.gradient(G_, axis=0) if len(G_) > 1 else np.tile([0, 0, 1.0], (*G_.shape[:2], 1)); n = np.cross(du, dv); L_ = np.linalg.norm(n, axis=2, keepdims=True); n = n / np.maximum(L_, 1e-9)
        flip = np.sum(n * (G_ - ref)) < 0; n = -n if flip else n; K, M = G_.shape[:2]; i = np.arange(K * M).reshape(K, M); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        f = np.r_[np.c_[a, b, c], np.c_[a, c, d]]; f = f[:, ::-1] if flip else f; V.append(G_.reshape(-1, 3)); N.append(n.reshape(-1, 3)); F.append(f + base); base += K * M
    grid(A, mid); grid(B_, mid)
    for j in (0, -1): grid(np.stack([A[:, j], B_[:, j]], 1), np.stack([mid[:, 1 if j == 0 else -2]] * 2, 1))
    if close_ends:
        for k in (0, -1): grid(np.stack([A[k], B_[k]], 0), np.stack([mid[1 if k == 0 else -2]] * 2, 0))
    return np.vstack(V), np.vstack(N), np.vstack(F)
def join(L_):
    b = np.cumsum([0] + [len(v) for v, _, _ in L_[:-1]]); return np.vstack([v for v, _, _ in L_]), np.vstack([n for _, n, _ in L_]), np.vstack([f + q for (_, _, f), q in zip(L_, b)])
FIN = {'gelcoat': 'laminate_gelcoat', 'triax_outer': 'laminate_bare', 'triax_inner': 'laminate_bare', 'cap': 'carbon', 'foam': 'foam', 'glass': 'laminate_bare'}
def segment(z0, z1, n=3, steps=(0, 0, 0, 0), window=None, webs=True):
    """Every layer between spans z0 and z1 (mm) as its own mesh. steps: how far each layer is peeled back at the z0 end: gelcoat, outer skin, core, inner skin. window: arc range left out so one can see in."""
    out = {}
    def add(name, sts, zs): out.setdefault(name, []).append(loft(sts, zs))
    grid = np.linspace(z0, z1, n)
    def zz(k): e = z0 + steps[k]; return np.r_[e, grid[grid > e + 1]]                            # all layers share stations, so no layer pokes through its neighbour
    for j, name in ((0, 'gelcoat'), (1, 'triax_outer'), (3, 'triax_inner')):
        zs = zz(j); secs = [section(z / Lb) for z in zs]; ar = secs[0]['arc']
        keep = [np.arange(len(ar))] if window is None else [np.where(ar <= window[0])[0], np.where(ar >= window[1])[0]]
        for ix in keep: add(name, [(q['C'][j][ix], q['C'][j + 1][ix]) for q in secs], zs)
    zs = zz(2); secs = [section(z / Lb) for z in zs]
    for k in ORDER:
        ix = np.where(secs[0]['own'] == k)[0]; ar = secs[0]['arc'][ix]
        if window is not None: ix = ix[(ar <= window[0]) | (ar >= window[1])]
        if len(ix) < 2 or max(q['t'][k] for q in secs) < .5: continue
        cut = [ix] if window is None else [g for g in np.split(ix, np.where(np.diff(ix) > 1)[0] + 1) if len(g) > 1]
        for g in cut: add('cap' if k.startswith('cap') else 'foam' if k.startswith('foam') else 'glass', [(q['C'][2][g], q['C'][3][g]) for q in secs], zs)
    zs = zz(3)
    if webs:
        L_ = [web(z / Lb, 'web0') + web(z / Lb, 'web1') for z in zs]
        for i, (name, fin, a, b) in enumerate(L_[0]): add(name, [(q[i][2], q[i][3]) for q in L_], zs)
        for fn in (te_bond, le_joint):
            L_ = [fn(z / Lb) for z in zs]
            for i, (name, fin, a, b) in enumerate(L_[0]): add(name, [(q[i][2], q[i][3]) for q in L_], zs)
    return {k: join(v) for k, v in out.items()}
if __name__ == '__main__':
    for x in (0, .05, .1, .15, .25, .5, .9):
        p, q, N, P_ = outer(x); print(f'x {x:.2f} arc {P_:.0f} mm; ' + ' '.join(f'{k}:{arc_range(l, x)[0]:.3f}-{arc_range(l, x)[1]:.3f} t{layer(l, x):.1f}' for k, l in CORE), 'web', [round(anchor(w, h, x), 3) for w in ('web0', 'web1') for h in ('start_nd_arc', 'end_nd_arc')])
    print(B['anchors'].keys())
