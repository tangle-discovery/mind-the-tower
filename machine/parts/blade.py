"""The blade: one is made in BLADE(i) and placed three times. z = 0 at the root face, z out along the span, leading edge towards -y, trailing edge +y, suction side downwind (+x).
Published (build/derived.json, IEA 15 MW reference): chord, twist, thickness, prebend, layer thickness and where each layer lies along the arc. Calculated: everything lofted from them. Assumed: plank width, third web, bulkhead, fins, strips, sensors, balance box; each says so.
All layers share one set of stations and one set of arc points, so neighbours meet face to face and never poke through one another.
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *
from functools import lru_cache
DER = json.loads((ROOT / 'build/derived.json').read_text()); BD = DER['blade']; REF = json.loads((ROOT / 'reference/iea15.json').read_text())
LB = DER['geometry']['blade_length_m'] * 1000; SP = np.array(BD['span'])
def bl(name, x): return float(np.interp(x, SP, BD[name]))
def lay(name, x, web=None): t = next(l for l in BD['layers'] if l['name'] == name and (web is None or l['web'] == web))['thickness_m']; return float(np.interp(x, t['grid'], t['values'])) * 1000
def anc(name, h, x): a = BD['anchors'][name][h]; return float(np.interp(x, a['grid'], a['values']))
def smooth(a, b, x): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ outline, from the published airfoils
AF = {}
for _k, _v in REF['airfoils'].items():
    _p = np.array(_v['xy'], float); AF[_k] = (_p.T if _p.shape[0] == 2 else _p, _v['rthick'])
CHD = (1 - np.cos(np.linspace(0, pi, 61))) / 2
def _halves(p):
    i = int(np.argmin(p[:, 0])); a, b = p[:i + 1][::-1], p[i:]; up, lo = (a, b) if a[:, 1].mean() > b[:, 1].mean() else (b, a)
    from scipy.interpolate import PchipInterpolator
    def f(q_): r_ = np.sqrt(np.maximum(q_[:, 0], 0)); r_, i_ = np.unique(np.round(r_, 6), return_index=True); return PchipInterpolator(r_, q_[i_, 1])(np.clip(np.sqrt(CHD), r_[0], r_[-1]))
    return f(up), f(lo)
HV = {k: (*_halves(p), t) for k, (p, t) in AF.items()}
NAMES = list(dict.fromkeys(n for n, _ in BD['airfoil_stations']))
def outline(x, n=721):
    """outer curve at span fraction x, from the trailing edge over the suction side to the nose and back: points, arc 0..1, inward normals, length, chord share"""
    from scipy.interpolate import CubicSpline
    rt = bl('rthick', x); th = [HV[k][2] for k in NAMES]
    for i in range(1, len(NAMES)):
        if rt >= th[i] - 1e-9 or i == len(NAMES) - 1:
            f = min(max((th[i - 1] - rt) / max(th[i - 1] - th[i], 1e-9), 0), 1); a, b = HV[NAMES[i - 1]], HV[NAMES[i]]; u, l = a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f; break
    k = rt / max((u - l).max(), 1e-9); c = bl('chord_m', x) * 1000; w_ = 1 - smooth(.012, .05, x); off = bl('pitch_axis_offset_m', x) * 1000 * (1 - w_) + c / 2 * w_          # the root circle is centred on the bolt circle (the published offset is 20 mm out)
    P = np.c_[np.r_[u[::-1], l[1:]] * k * c, np.r_[CHD[::-1], CHD[1:]] * c - off]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; d /= d[-1]; cs = CubicSpline(d, P); fine = np.linspace(0, 1, 3001); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cs(fine), axis=0), axis=1))]
    qq = np.linspace(0, 1, n); w = np.interp(qq, L_ / L_[-1], fine); p = cs(w); t = cs(w, 1); t /= np.linalg.norm(t, axis=1, keepdims=True); N_ = np.c_[-t[:, 1], t[:, 0]]
    if np.sum((p.mean(0) - p) * N_) < 0: N_ = -N_
    return p, qq, N_, L_[-1], (p[:, 1] + off) / c
def turn(x, p):
    """turn a section by the local twist and move it by the prebend (the tip leans 4 m into the wind)"""
    a = -math.radians(bl('twist_deg', x)); c, s = math.cos(a), math.sin(a); return np.c_[p[:, 0] * c - p[:, 1] * s + bl('prebend_m', x) * 1000 * smooth(.008, .05, x), p[:, 0] * s + p[:, 1] * c]

# ------------------------------------------------------------------ layers
ZE = LB - 650 * S                                                                         # the shells end here; the metal tip is the last 650 mm (assumed)
ZR = 1250 * S                                                                            # the thick moulded root ends here: 624 insert, then its glass tail (assumed)
GROUPS = [('te_glass_ss', 'TE_reinforcement_SS', 5), ('foam_te_ss', 'TE_SS_filler', 22), ('cap_ss', 'Spar_Cap_SS', 9), ('foam_le_ss', 'LE_SS_filler', 18), ('le_glass', 'LE_reinforcement', 15), ('foam_le_ps', 'LE_PS_filler', 18), ('cap_ps', 'Spar_Cap_PS', 9), ('foam_te_ps', 'TE_PS_filler', 22), ('te_glass_ps', 'TE_reinforcement_PS', 5)]
IX, _o = {}, 0
for _k, _, _m in GROUPS: IX[_k] = np.arange(_o, _o + _m); _o += _m - 1
NP = _o + 1; MID = int(IX['le_glass'][7]); SS, PS = np.arange(0, MID + 1), np.arange(MID, NP)
RED = [(LB - 6000 * S, ZE), (LB - 18000 * S, LB - 12000 * S)]                            # two red bands of 6 m, 6 m apart (assumed)
ZS = np.unique(np.round(np.r_[0, ZR, ZR + 2, 2400, 3500, np.arange(5000, 30001, 1500), np.arange(32000, 60001, 2500), np.arange(63000, 105001, 3000), 108000, 110000, 111000, 112500, 114000, 115200, 116200, 117000, 99000, 105000] * S * 1.0, 3))
ZS = np.unique(np.r_[ZS[ZS < ZE - 1], ZE, [a for b in RED for a in b]])
PLY = 10.5                                                                               # one pack of about ten plies of 1 mm glass (assumed)
def _station(z):
    x = z / LB; p, qa, N_, per, cf = outline(x); f = lambda a, u: np.interp(u, qa, a); rng, th = {}, {}
    for k, ln, m in GROUPS:
        l = next(l for l in BD['layers'] if l['name'] == ln); rng[k] = [anc(l['start']['name'], l['start']['handle'], x), anc(l['end']['name'], l['end']['handle'], x)]; th[k] = lay(ln, x)
    rng['te_glass_ss'] = [0, max(rng['te_glass_ss'][1], .012)]; rng['te_glass_ps'] = [min(rng['te_glass_ps'][0], .988), 1]; le = .5 * sum(rng['le_glass']); hw = max(.5 * (rng['le_glass'][1] - rng['le_glass'][0]), .022); rng['le_glass'] = [le - hw, le + hw]
    for i, k in enumerate(GROUPS):
        if k[0].startswith('foam'): rng[k[0]] = [rng[GROUPS[i - 1][0]][1], rng[GROUPS[i + 1][0]][0]]
    A, D_ = [], []
    for i, (k, _, m) in enumerate(GROUPS):
        a, b = rng[k]; t = np.linspace(0, 1, m); w = .75 * smooth(.02, .15, x)
        if k.startswith('foam'): t = t * (1 - w) + w * (1 - np.cos(pi * t)) / 2
        u = a + (b - a) * t; d = np.full(m, th[k])
        if k.startswith('foam'):
            for j, e in ((i - 1, a), (i + 1, b)): dd = th[GROUPS[j][0]] - th[k]; r = max(5 * abs(dd), 40) / per; d = d + dd * np.clip(1 - np.abs(u - e) / r, 0, 1)
        A.append(u[i > 0:]); D_.append(d[i > 0:])
    A, D_ = np.concatenate(A), np.concatenate(D_); O = np.c_[f(p[:, 0], A), f(p[:, 1], A)]; n = np.c_[f(N_[:, 0], A), f(N_[:, 1], A)]; n /= np.linalg.norm(n, axis=1, keepdims=True); gap = np.full(NP, 1e9)
    wm = smooth(-.6, .5, float(n[0] @ n[-1]))
    if wm > 0:                                                                   # near the root the trailing edge is a blunt corner: both shells end on its bisector
        nm = n[0] + n[-1]; nm /= np.linalg.norm(nm)
        for j0, st in ((0, 1), (NP - 1, -1)):
            dn0 = (nm - n[j0]) * wm; b0 = O[j0].copy()
            for q_ in range(12): j = j0 + st * q_; n[j] = n[j] + dn0 * max(0, 1 - np.linalg.norm(O[j] - b0) / 600); n[j] /= np.linalg.norm(n[j])
    for i, u in enumerate(A):
        if abs(u - .5) <= .12: continue
        oth = p[qa > .5] if u < .5 else p[qa < .5]; r = oth - O[i]; dn = r @ n[i]; rr = np.sum(r * r, 1); j = (dn > 1e-6) & (rr > 100); gap[i] = (rr[j] / dn[j] / 2).min() if j.any() else 1e9      # radius of the ball that fits between the two shells here
    so, si, g = lay('Shell_skin', x), lay('Shell_skin_inner', x), 1.0
    if z <= ZR + 1: so, si, D_ = 9.5 * S, 10 * S, np.full(NP, 79.5 * S)                    # in the root the inserts lie in the middle of the laminate
    c0 = np.full(NP, g); c1 = c0 + so; c2 = c1 + D_; c3 = c2 + si; k = np.minimum(1, np.maximum(gap * .93 - 6, .6) / c3); C = np.stack([turn(x, O + n * v[:, None]) for v in (0 * c0, c0 * k, c1 * k, c2 * k, c3 * k)]); nn = turn(x, O + n) - turn(x, O)
    return dict(A=A, C=C, n=nn, D=D_ * k, per=per, cf=f(cf, A), so=so, si=si, cap=(rng['cap_ss'], rng['cap_ps']), chord=bl('chord_m', x) * 1000)
@lru_cache(None)
def stn(i): return _station(float(ZS[i]))
@lru_cache(4000)
def sec(z):
    """the section at any z: straight between the stations, exactly as the shells are lofted"""
    z = min(max(z, 0), ZE); i = min(max(int(np.searchsorted(ZS, z, 'right')) - 1, 0), len(ZS) - 2); f = (z - ZS[i]) / (ZS[i + 1] - ZS[i]); a, b = stn(i), stn(i + 1)
    if f < 1e-9: return a
    if f > 1 - 1e-9: return b
    m = {k: a[k] * (1 - f) + b[k] * f for k in ('A', 'C', 'n', 'D', 'per', 'cf', 'chord', 'so', 'si')}; m['n'] = m['n'] / np.linalg.norm(m['n'], axis=1, keepdims=True); m['cap'] = tuple([a['cap'][j][e] * (1 - f) + b['cap'][j][e] * f for e in (0, 1)] for j in (0, 1)); return m
def pt(s, u, lev=0):
    """point on layer face `lev` (0 outside, 4 inside) and inward normal at arc u"""
    a = s['A'] + np.arange(NP) * 1e-9; p = np.array([np.interp(u, a, s['C'][lev][:, i]) for i in (0, 1)]); n = np.array([np.interp(u, a, s['n'][:, i]) for i in (0, 1)]); return p, n / np.linalg.norm(n)
def u_at(z, share, side=1):
    """arc position at a share of the chord behind the nose, suction side 1, pressure side -1"""
    s = sec(z); i = SS if side == 1 else PS; c = s['cf'][i]; j = int(np.argmin(c)); c, a = (c[:j + 1], s['A'][i][:j + 1]) if side == 1 else (c[j:], s['A'][i][j:]); o = np.argsort(c); return float(np.interp(share, c[o], a[o]))
def on(z, u, lev=0, spin=0):
    """a place on a face of the shell: z away from the laminate (outwards for lev 0, into the room for lev 4), y out along the span, x along the arc"""
    p, n = pt(sec(z), u, lev); d = 60.; a, b = pt(sec(max(z - d, 0)), u, lev)[0], pt(sec(min(z + d, ZE)), u, lev)[0]; y = np.array([*(b - a), min(z + d, ZE) - max(z - d, 0)]); y /= np.linalg.norm(y); w = np.array([*(n * (-1 if lev == 0 else 1)), 0.]); w -= (w @ y) * y; w /= np.linalg.norm(w); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, w), y, w, (*p, z); return m @ RZ(spin)

@lru_cache(None)
def diagonal(i):
    """for every quad of the shell between station i and i + 1: does the diagonal that starts at the lower arc point follow the curve? One answer for all layers, so that neighbours share their faces"""
    a, b = stn(i), stn(i + 1); m = .5 * (a['C'][0] + b['C'][0]); o = -.5 * (a['n'] + b['n']); bend = np.zeros(NP); bend[1:-1] = np.sum((m[2:] + m[:-2] - 2 * m[1:-1]) * o[1:-1], 1); p, q_ = a['C'][0], b['C'][0]
    return np.sum((p[:-1] + q_[1:] - p[1:] - q_[:-1]) * (o[:-1] + o[1:]), 1) * np.where(bend[:-1] + bend[1:] <= 0, 1, -1) >= 0
def skin(secs, zs, ix=None):
    """closed solid between two curves a and b carried through stations: secs = [(a, b), ...] with equal point counts"""
    k, m = len(secs), len(secs[0][0]); V = np.concatenate([np.c_[np.r_[a, b[::-1]], np.full(2 * m, z)] for (a, b), z in zip(secs, zs)]); r = 2 * m
    i, j = np.meshgrid(np.arange(k - 1), np.arange(r), indexing='ij'); p, q_, s, t = [v.ravel() for v in (i * r + j, i * r + (j + 1) % r, (i + 1) * r + j, (i + 1) * r + (j + 1) % r)]
    # each quad is halved along the diagonal that follows the curve, so that the skin shows no saw teeth
    A_ = np.array([a for a, _ in secs]); o_ = A_ - np.array([b for _, b in secs]); o_ /= np.maximum(np.linalg.norm(o_, axis=2, keepdims=True), 1e-9); bend = np.zeros((k, m)); bend[:, 1:-1] = np.sum((A_[:, 2:] + A_[:, :-2] - 2 * A_[:, 1:-1]) * o_[:, 1:-1], 2); bend[:, 0], bend[:, -1] = bend[:, 1], bend[:, -2]
    mir = lambda x_: np.concatenate([x_, x_[:, ::-1]], 1); O_, Bn = mir(o_), mir(bend); O_ = np.concatenate([O_, 0 * O_[..., :1]], 2).reshape(-1, 3); Bn = Bn.ravel(); d_ = np.sum((V[p] + V[t] - V[q_] - V[s]) * (O_[p] + O_[t]), 1) * np.where(Bn[p] + Bn[q_] + Bn[s] + Bn[t] <= 0, 1, -1); w = d_ >= 0
    if ix is not None:
        g_ = np.floor(.5 * (np.asarray(ix)[1:] + np.asarray(ix)[:-1])).astype(int); zm = .5 * (np.array(zs)[1:] + np.array(zs)[:-1]); w = w.reshape(k - 1, r).copy()
        for a, z in enumerate(zm): d2 = diagonal(min(max(int(np.searchsorted(ZS, z, 'right')) - 1, 0), len(ZS) - 2))[g_]; w[a, :m - 1] = d2; w[a, m:2 * m - 1] = ~d2[::-1]
        w = w.ravel()
    w = w[:, None]
    Fc = [np.where(w, np.stack([p, q_, t], -1), np.stack([p, q_, s], -1)), np.where(w, np.stack([p, t, s], -1), np.stack([q_, t, s], -1))]
    j = np.arange(m - 1); cap = np.r_[np.c_[j, r - 1 - j, r - 2 - j], np.c_[j, r - 2 - j, j + 1]]; Fc += [cap, cap[:, ::-1] + (k - 1) * r]; Fc = np.concatenate(Fc); o = from_mesh(V, Fc); return o if o.volume() > 0 else from_mesh(V, Fc[:, ::-1])
def zspan(z0, z1, extra=()): return np.unique(np.r_[z0, ZS[(ZS > z0 + 1) & (ZS < z1 - 1)], z1, list(extra)])
def layer_solid(ix, la, lb, z0, z1):
    zs = zspan(z0, z1); return skin([(sec(z)['C'][la][ix], sec(z)['C'][lb][ix]) for z in zs], zs, ix)
def band(z, u0, u1, lo, hi, n=9, lev=4):
    """a strip that follows a face of the shell between two arcs, lo to hi millimetres off it (outwards on the outside, inwards on the inside)"""
    s = sec(z); g = -1 if lev == 0 else 1; r = [pt(s, u, lev) for u in np.linspace(u0, u1, n)]; f = lambda h: [h] * n if np.isscalar(h) else h; return np.array([p + v * g * a for (p, v), a in zip(r, f(lo))]), np.array([p + v * g * a for (p, v), a in zip(r, f(hi))])
def strip(z0, z1, u0, u1, lo, hi, n=9, lev=4, extra=()):
    zs = zspan(z0, z1, extra); g = lambda v, z: v(z) if callable(v) else v; return skin([band(z, g(u0, z), g(u1, z), g(lo, z), g(hi, z), n, lev) for z in zs], zs)

def seat(m, solids, reach=30):
    """slide a place along its own z until it stands on the face that is really there"""
    probe = mv(box(16, 16, 2 * reach, 0), m); inv = np.linalg.inv(m); top = [mv(q_ ^ probe, inv).bounding_box()[5] for q_ in solids if not (q_ ^ probe).is_empty()]; return m @ T(0, 0, max(top) + .15) if top else m
def made(*words): return [p['solid'] for p in A.parts if any(p['name'].startswith(w) for w in words)]
A, PP = None, None
def add(name, solid, mat, at=None, why='', how='', **k):
    ats = [np.eye(4)] if at is None else [at] if isinstance(at, np.ndarray) else list(at); A.add(name, solid, mat, [BLADE(i) @ a for i in range(3) for a in ats], why, how, **k)

# ------------------------------------------------------------------ shells
RECS = [(f * LB, u_at(f * LB, .62, sd)) for f in (.30, .45, .60, .75, .90, .95) for sd in (1, -1)]
def drill(s, z0, z1):
    """holes for the side receptors through every layer"""
    h = [mv(join(cyl(51, 60, 0, n=32).translate((0, 0, -5)), cyl(17, 160, 0, n=16).translate((0, 0, -150))), on(z, u)) for z, u in RECS if z0 < z < z1]; h = [q_ for q_ in h if not (q_ ^ s).is_empty()]; return cut(s, *h) if h else s
def shells():
    marks = sorted({0., ZE, *[a for b in RED for a in b]}); infused = 'dry glass laid in the mould, resin drawn through under vacuum, cured at 80 degrees'
    for side, ix in (('suction', SS), ('pressure', PS)):
        for a, b in zip(marks, marks[1:]):
            red = any(r[0] - 1 <= a < r[1] - 1 for r in RED); add(f'gelcoat_{"red_band" if red else side}', drill(layer_solid(ix, 0, 1, a, b), a, b), 'gelcoat_red' if red else 'gelcoat', why='keeps water and sun off the glass; the red bands make the tip visible to pilots', how='sprayed into the mould first, 1 mm')
        for lab, la, key in (('outer', 1, 'so'), ('inner', 3, 'si')):
            for j in range(5):
                zz = np.linspace(ZR + 3, ZE, 700); live = zz[np.array([sec(float(z))[key] for z in zz]) > j * PLY + .6]
                if j and len(live) < 9: continue
                def cs(z):
                    q_ = sec(z); t = q_[key]; a = j * PLY / t; b = min(((j + 1) * PLY - .4) / t, 1) if j else min((PLY - .4) / t, 1); c0, c1 = q_['C'][la][ix], q_['C'][la + 1][ix]; return c0 + (c1 - c0) * a, c0 + (c1 - c0) * max(b, a + .3 / t)
                zs = zspan(float(live[0]) if j else 6.3, float(live[-1]) if j else ZE); add(f'{side}_shell_{lab}_laminate' + ('_pack' if j else ''), drill(skin([cs(z) for z in zs], zs, ix), zs[0], zs[-1]), 'laminate', why='three directions of glass: carries the twist' if not j else 'extra glass towards the root, pack on pack, each ending further in than the one before', how=infused)
    cores()
    for k, m in (('te_glass_ss', 'trailing_edge_glass'), ('te_glass_ps', 'trailing_edge_glass')): add(m, layer_solid(IX[k], 2, 3, *active(k, 1.0)), 'laminate', why='the blade falls and rises edgewise once a turn: this glass takes it', how='unidirectional glass laid with the shell')
    for h in (IX['le_glass'][:8], IX['le_glass'][7:]): add('leading_edge_glass', layer_solid(h, 2, 3, *active('le_glass', .8)), 'laminate')
def active(k, tmin):
    i = IX[k][len(IX[k]) // 2]; zz = np.linspace(ZR + 3, ZE, 900); d = np.array([sec(float(z))['D'][i] for z in zz]); w = zz[d > tmin]; return float(w[0]), float(w[-1])
def cores():
    """foam between the skins, in panels as they come from the kitting table: 3 or 4 across, about 9 m long"""
    for k, parts in (('foam_te_ss', 4), ('foam_le_ss', 3), ('foam_le_ps', 3), ('foam_te_ps', 4)):
        z0, z1 = active(k, 4.0); cuts = np.linspace(z0, z1, 11); ix = IX[k]; e = np.round(np.linspace(0, len(ix) - 1, parts + 1)).astype(int)
        for a, b in zip(cuts, cuts[1:]):
            for i, j in zip(e, e[1:]):
                def cs(z):
                    s = sec(z); g = np.linspace(i, j, j - i + 1); d = 2.5 / max(np.linalg.norm(s['C'][2][ix[j]] - s['C'][2][ix[i]]) / (j - i), 1); g[0] += d; g[-1] -= d; f = lambda q_: np.c_[np.interp(g, np.arange(len(ix)), q_[ix, 0]), np.interp(g, np.arange(len(ix)), q_[ix, 1])]; return f(s['C'][2]), f(s['C'][3])
                zs = zspan(a + 2, b - 2); add('foam_core_panel', drill(skin([cs(z) for z in zs], zs, ix[i:j + 1]), zs[0], zs[-1]), 'foam_core', why='holds the two skins apart so that the panel does not buckle', how='cut and bevelled on a router, laid dry, infused with the shell')
def planks():
    """spar caps: 19 layers of 5 mm carbon plank, 4 side by side (width assumed), each layer starting and ending where the published cap thickness asks for it"""
    zz = np.linspace(ZR + 5, ZE - 10, 1500); tk = 98.4 / 19
    for k in ('cap_ss', 'cap_ps'):
        ix = IX[k]; T_ = np.array([sec(float(z))['D'][ix[4]] for z in zz])
        for j in range(19):
            w = zz[T_ > j * tk + .5]
            if len(w) < 3: continue
            z0, z1 = float(w[0]), float(w[-1])
            for p in range(4):
                def cs(z):
                    s = sec(z); wd = np.linalg.norm(s['C'][2][ix[-1]] - s['C'][2][ix[0]]) / 8; g = np.array([2 * p + 1.5 / wd, 2 * p + 1, 2 * p + 2 - 1.5 / wd]); f = lambda q_: np.c_[np.interp(g, np.arange(9), q_[ix, 0]), np.interp(g, np.arange(9), q_[ix, 1])]; o, n = f(s['C'][2]), f(s['n']); t = s['D'][ix[4]]; a = j * tk; b = max(min(a + tk - .6, t - .1), a + .3); return o + n * a, o + n * b
                zs = zspan(z0, z1); add(f'spar_cap_plank_{"suction" if k == "cap_ss" else "pressure"}', skin([cs(z) for z in zs], zs, ix[2 * p:2 * p + 3]), 'carbon', why='the caps carry the bending of the blade, almost alone', how='carbon planks pulled through a die, bevelled at the ends, laid dry on glass veil and infused with the shell')

# ------------------------------------------------------------------ webs
W0, W1 = 3300 * S, .965 * LB; REAR = (15500 * S, .47 * LB)                                # the reference has two webs; the third, near the trailing edge, is assumed: a panel 3 m wide would buckle without it
def web_arcs(w, z):
    x = z / LB; s = sec(z)
    if w == 'rear': return u_at(z, .74, 1), u_at(z, .74, -1)
    if x >= .1: return anc(w, 'start_nd_arc', x), anc(w, 'end_nd_arc', x)
    f = (.857, .156) if w == 'web0' else (.143, .86); return tuple(s['cap'][j][0] + f[j] * (s['cap'][j][1] - s['cap'][j][0]) for j in (0, 1))
def web_curves(w, z):
    s = sec(z); a0, a1 = web_arcs(w, z); x = z / LB; big = w != 'rear'; ts = max(lay('web0_skinLE', max(x, .1), 'web0') * (1 if big else .6), 1.2); tc = max(lay('web0_filler', max(x, .1), 'web0'), 10) * (1 if big else .6); fw = (110 if big else 70) * max(min(s['chord'] / 4000, 1), .45); ft, bd = 6, 9
    (P0, n0), (P1, n1) = pt(s, a0, 4), pt(s, a1, 4); ax = (P1 - P0) / np.linalg.norm(P1 - P0); g = bd + ft; s0, s1 = P0 + ax * g / max(ax @ n0, .5), P1 - ax * g / max(-ax @ n1, .5); nr = np.array([-ax[1], ax[0]]); nr = nr if nr[1] > 0 else -nr
    e0 = lambda d: s0 + nr * d - ax * (nr @ n0) * d / (ax @ n0); e1 = lambda d: s1 + nr * d - ax * (nr @ n1) * d / (ax @ n1); q_ = lambda d: np.array([e0(d), .5 * (e0(d) + e1(d)), e1(d)]); o = {'core': (q_(-tc / 2), q_(tc / 2)), 'skin_a': (q_(tc / 2), q_(tc / 2 + ts)), 'skin_b': (q_(-tc / 2 - ts), q_(-tc / 2))}
    for e, a in (('s', a0), ('p', a1)):
        du = fw / s['per']; o['flange_' + e] = band(z, a - du, a + du, bd, g); o['glue_' + e] = band(z, a - du, a + du, .0, bd)
        P, n = pt(s, a, 4); up = ax if e == 's' else -ax; foot = e0 if e == 's' else e1
        for m, c in (('l', -1), ('r', 1)):
            b = foot(c * (tc / 2 + ts)) + n * .4; td = np.array([-n[1], n[0]]); td = td if td @ (nr * c) > 0 else -td; R = 26 if big else 16; o[f'fillet_{e}{m}'] = (np.array([b, b + td * R * .5, b + td * R]), np.array([b + up * R, b + td * R * .38 + up * R * .36, b + td * R + n * .8]))
        for m, c in (('l', -1), ('r', 1)):
            o[f'bead_{e}{m}'] = band(z, a + c * du * 1.002, a + c * du * 1.35, 0, [bd + 9, bd + 8, bd + 3, .8], 4)
    return o
def webs():
    for w, (z0, z1), nm in (('web0', (W0, W1), 'front_web'), ('web1', (W0, W1), 'main_web'), ('rear', REAR, 'rear_web')):
        zs = zspan(z0, z1); C_ = [web_curves(w, float(z)) for z in zs]; h = cut_at_root(w, z0)
        for k in C_[0]:
            s = skin([c[k] for c in C_], zs); lab = k.split('_')[0]; name, mat = {'core': ('foam_core', 'foam_core'), 'skin': ('laminate', 'laminate'), 'flange': ('bond_flange', 'laminate'), 'glue': ('adhesive', 'adhesive'), 'fillet': ('corner_laminate', 'laminate'), 'bead': ('adhesive_bead', 'adhesive')}[lab]
            if lab in ('core', 'skin'): s = cut(s, *h)
            if lab == 'core':
                e = np.linspace(z0, z1, int((z1 - z0) / 4800) + 1)
                for a, b in zip(e, e[1:]): add(f'{nm}_{name}', s.trim_by_plane((0, 0, 1), a + (1.5 if a > z0 else -9)).trim_by_plane((0, 0, -1), -b + (1.5 if b < z1 else -9)), mat, why='keeps the web from buckling', how='foam sheets, infused on the web tool')
                continue
            add(f'{nm}_{name}', s, mat, why={'core': 'keeps the web from buckling', 'skin': 'glass at plus and minus 45 degrees: carries the shear between the caps', 'bead': 'what the press squeezes out; inspectors look for an unbroken bead', 'glue': 'joins web and shell'}.get(lab, ''), how={'core': 'foam sheet, infused on the web tool', 'glue': 'paste adhesive laid by a machine and pressed to 9 mm'}.get(lab, ''))
def web_frame(w, z):
    """a place in the middle of a web: x from suction to pressure side, y normal to it (towards the trailing edge), z along the span; and the free height"""
    s = sec(z); a0, a1 = web_arcs(w, z); P0, P1 = pt(s, a0, 4)[0], pt(s, a1, 4)[0]; h = np.linalg.norm(P1 - P0); m = np.eye(4); ax = (P1 - P0) / h; nr = np.array([-ax[1], ax[0]]); sg = 1 if nr[1] > 0 else -1; m[:2, 0], m[:2, 1], m[:2, 3] = ax, nr * sg, .5 * (P0 + P1); m[2, 2] = sg; m[2, 3] = z; return m, h
def cut_at_root(w, z0):
    """swallow tail at the root end, so that the web starts softly, and one man hole"""
    m, h = web_frame(w, z0); sg = m[2, 2]; pr = [(h * .30 * math.cos(a), sg * 1500 * S * math.sin(a)) for a in np.linspace(0, pi, 25)]; o = [mv(extrude([(-h * .30, -sg * 50), *pr[::-1], (h * .30, -sg * 50)], 400).translate((0, 0, -200)).rotate((90, 0, 0)), m)]
    if w == 'web1': m2, _ = web_frame(w, 8000 * S); o.append(mv(extrude(slot(1064, 684, 32), 400).translate((0, 0, -200)).rotate((90, 0, 0)).rotate((0, 0, 0)), m2 @ RY(90)))
    return o
def closure():
    """the published sections end in a blunt edge, up to 112 mm high: a gelcoated strip closes it"""
    zs = zspan(17500 * S, ZE - 5)
    def cs(z): a, b = sec(z)['C'][0][0], sec(z)['C'][0][-1]; d = b - a; l = np.linalg.norm(d); o = np.array([d[1], -d[0]]) / l; o = o if o @ (a - sec(z)['C'][0][8]) > 0 else -o; a, b = [p_ + o * (max(0, *[(q_[j] - p_) @ o for q_ in sec(z)['C']]) + .5) for p_, j in ((a, 0), (b, NP - 1))]; d = b - a; t = np.linspace(.01, .99, 5); return np.array([a + d * q_ + o * (.3 + 4 * min(1, l / 20) * h) for q_, h in zip(t, (.3, 1, 1, 1, .3))]), np.array([a + d * q_ + o * .15 for q_ in t])
    add('trailing_edge_closure_strip', skin([cs(float(z)) for z in zs], zs), 'gelcoat', why='closes the blunt edge and hides the ends of the layers', how='moulded strip, bonded after the halves are joined')
def bonds():
    closure()
    def te(z): s = sec(z); a, I = s['A'] + np.arange(NP) * 1e-9, s['C'][4]; U = np.linspace(.0006, 150 / s['per'], 9); f = lambda u: (lambda P, n: P + n * 1.0)(*pt(s, u, 4)); return np.array([f(u) for u in U]), np.array([f(1 - u) for u in U])
    zs = zspan(12500 * S, ZE - 400); add('trailing_edge_adhesive', skin([te(z) for z in zs], zs), 'adhesive', why='closes the blade behind; the edge a crack starts from', how='bead laid on the lower shell, squeezed when the mould closes')
    d = lambda z, v: anc('LE', 'start_nd_arc', z / LB) + v / sec(z)['per']; sc = lambda z: min(1, sec(z)['chord'] / 3000)
    add('leading_edge_adhesive', strip(1650 * S, ZE - 400, lambda z: d(z, 8 * sc(z)), lambda z: d(z, 120 * sc(z)), lambda z: 1.5 + 1.8 * smooth(75000 * S, 90000 * S, z), 8, 15), 'adhesive')
    add('leading_edge_lip', strip(1650 * S, ZE - 400, lambda z: d(z, -90 * sc(z)), lambda z: d(z, 124 * sc(z)), [.2, .2, 1, 8, 8, 8, 8, 8], [5, 5, 6, 13, 13, 13, 13, 13], 8), 'laminate', why='a lip of the suction shell that the pressure shell is glued on to')

# ------------------------------------------------------------------ root joint
NR, RB = BR.stud_n, BR.stud_bcd / 2
Z_NUT = PB.nut_ring_z[0] - ROOT_R                                                         # where the washers sit, under the nut ring, inside the hub: -770
def root():
    ats = polar(NR, RB); d, io, il = BR.stud_d, BR.insert_od, BR.insert_len; n = 14; w = .16 * d
    gr = [(io / 2, 0), (io / 2, 60)] + [p for i in range(5) for p in ((io / 2 - 2.5, 80 + i * 98), (io / 2, 129 + i * 98))] + [(io / 2 - 2, il - 4), (io / 2 - 6, il)]
    add('root_insert', lathe([(d / 2 + 2, 0), *gr, (d / 2 - 4, il), (d / 2 - 4, BR.thread_start + 90), (d / 2 - 1.5, BR.thread_start + 80), (d / 2 - 1.5, BR.thread_start), (d / 2 + 2, BR.thread_start - 5)], n), 'machined', ats, 'steel sleeve in the laminate: hands the pull of the blade to its stud', 'turned 42CrMo4, thread cut, outside waved and blasted, laid in the mould on a jig')
    tail = lathe([(0, 0), (io / 2 - 6, 0), (d / 2 - 6, 8), (8, 560 * S), (0, 560 * S)], 16); add('insert_tail_wedge', tail.translate((0, 0, il + 1)), 'foam_core', ats, 'tapers the stiffness off behind the steel, so that the glass does not tear there', 'turned foam cone, glued to the insert')
    a = pi / NR; ro, ri = BR.root_od / 2 - 12.4, BR.root_od / 2 - 88; g = .25 / RB; seg = lambda a0, a1, m=5: [(ro * math.cos(t), ro * math.sin(t)) for t in np.linspace(a0, a1, m)] + [(ri * math.cos(t), ri * math.sin(t)) for t in np.linspace(a1, a0, m)]
    fil = extrude(seg(g, 2 * a - g), ZR - 8, 0).translate((0, 0, 6.3)); cone = join(cyl(io + .6, il + 1, 0, n=16), lathe([(0, 0), (io / 2 + .3, 0), (10, 565 * S), (0, 565 * S)], 16).translate((0, 0, il)))
    fil = cut(fil, *[mv(cone, m) for m in (T(RB, 0, 0), RZ(360 / NR) @ T(RB, 0, 0))]); add('root_glass_filler', fil, 'laminate', [RZ(360 / NR * i) for i in range(NR)], 'moulded glass between every two inserts: shear goes from steel to laminate here', 'pultruded glass profile, infused with the root')
    add('root_end_ring', cut(ring(BR.root_od - 7, BR.root_od - 2 * BR.root_wall + 2, 6, .5, n=180), at_all(cyl(io + 4, 10, 0, n=12).translate((0, 0, -2)), ats)).translate((0, 0, .1)), 'adhesive', why='the ground face of the root: flat within 0.5 mm so that the ring is not bent', how='milled after moulding')
    nut_ring(ats)
    out = 91 * S; z0 = Z_NUT - out; z1 = BR.thread_start + 60 * S; th = lambda a_, b_, k: [p for i in range(k) for p in ((d / 2 - 2.6, a_ + (b_ - a_) * i / k), (d / 2, a_ + (b_ - a_) * (i + .5) / k))] + [(d / 2 - 2.6, b_)]
    add('blade_stud_m48', lathe([(0, z0), (d / 2 - 5, z0), *th(z0 + 3, Z_NUT - 46 * S, 6), (d / 2, Z_NUT - 44), (d / 2, Z_NUT + 20), (d * .41, Z_NUT + 30), (d * .41, BR.thread_start - 12), *th(BR.thread_start, z1, 3), (d / 2 - 6, z1 + 3), (0, z1 + 3)], 14), 'bolt_zinc', ats, 'pulled to 1000 kN each: the joint never opens', 'turned 42CrMo4 10.9, slim shank, thread rolled')
    dn = each([m @ T(0, 0, Z_NUT) for m in ats], RX(180)); hexa = CrossSection.circle(75 / math.sqrt(3), 6); nt = Manifold.extrude(hexa, 38.4) ^ lathe([(0, 0), (37.5, 0), (43.6, 5), (43.6, 33.4), (37.5, 38.4), (0, 38.4)], 24); add('blade_nut_m48', cut(nt, cyl(47, 50, 0, n=16).translate((0, 0, -2))).translate((0, 0, w)), 'bolt_zinc', dn, how='hot forged, 10, 0.8 d high'); add('blade_nut_washer', lathe([(26, 0), (44.6, 0), (46, 1.4), (46, w), (26, w)], 20), 'bolt_zinc', dn)
    af = 37.5; add('blade_nut_torque_stripe', extrude([(af - .2, .5), (af + 1, .5), (af + 1, w + 39.4), (24, w + 39.4), (24, w + 48), (23, w + 48), (23, w + 38.2), (af - .2, w + 38.2)], 6).translate((0, 0, -3)).rotate((90, 0, 0)), 'marking_red', dn, 'one look tells whether a nut has turned', 'paint pen, after tensioning')
def nut_ring(ats):
    """six thick segments between the inner bearing ring and the nuts, in place of loose sleeves. Radii assumed: 12 mm clear of the outer bearing ring"""
    ri, ro, h, k, n_ = RB - 58 * S, RB + 58 * S, PB.nut_ring_z[1] - PB.nut_ring_z[0], 6, NR // 6; assert NR % k == 0, 'the studs do not divide by six segments'; step = 360 / NR; a0, a1 = -step / 2, 360 / k - step / 2; g = 2.0      # half the 4 mm joint
    arc = lambda q_, a: (q_ * math.cos(math.radians(a)), q_ * math.sin(math.radians(a))); sector = lambda e, z: extrude([arc(ro - e, a0 + math.degrees(g / ro) + (a1 - a0 - 2 * math.degrees(g / ro)) * t) for t in np.linspace(0, 1, 27)] + [arc(ri + e, a1 - math.degrees(g / ri) - (a1 - a0 - 2 * math.degrees(g / ri)) * t) for t in np.linspace(0, 1, 27)], h - 2 * z).translate((0, 0, z))
    body = join(sector(4, 0), sector(0, 4)); holes = [mv(cyl(52 * S, h + 20, 0, n=16).translate((0, 0, -10)), m) for m in polar(NR, RB)[:n_]]; pins = [mv(cyl(10, 24, 0, n=8).translate((0, 0, -4)), RZ(step * (i + .5)) @ T(ri + 14, 0, 0)) for i in range(n_ - 1)]; eyes = [mv(cyl(12, 34, 0, n=10).rotate((0, 90, 0)), RZ(step * q_) @ T(ri - 4, 0, h / 2)) for q_ in (n_ * .25 - .5, n_ * .75 - .5)]
    seg = [RZ(360 / k * i) @ T(0, 0, Z_NUT) for i in range(k)]; add('blade_nut_ring_segment', cut(body, holes, pins, eyes), 'turned', seg, 'makes the studs longer, so that they feel less of every gust, and spreads the nuts over the bearing ring; the small holes locate the foot of the tensioner, the two in the bore take lifting eyes', 'ring rolled, turned both sides, drilled, sawn in six')
    [add('nut_ring_segment_number', text(str(i + 1), 60, 1).translate((0, 0, .1)), 'plastic_black', seg[i] @ RZ(step * (n_ / 2 - .5)) @ T(ri + .4, 0, h / 2) @ aim((0, 0, 0), (-1, 0, 0))) for i in range(k)]
def cable_hole(): P, n = pt(sec(1420 * S), .47, 4); return P + n * 330
def bulkhead():
    """assumed: a sandwich floor behind the inserts, so that nobody and nothing falls into the blade or out of it"""
    z = 1420 * S; IN = poly(np.array([p for p in sec(z)['C'][4]])); fl = lambda off, t, z_: extrude(IN.offset(-off, JoinType.Miter), t).translate((0, 0, z_)); ri = lambda z_: np.linalg.norm(pt(sec(z_), .3, 4)[0] - np.mean([pt(sec(z_), u, 4)[0] for u in np.linspace(0, .99, 60)], axis=0)); r = ri(z) - 3; c = np.mean([pt(sec(z), u, 4)[0] for u in np.linspace(0, .99, 60)], axis=0); M = T(*c, z); fl0 = fl; fl = lambda off, t, z_: fl0(off, t, z_).translate((-c[0], -c[1], 0))
    hx = 0; man = lambda D_: cyl(D_, 200, 0, n=64).translate((hx, 0, -100)); dr = polar(8, r - 180, 0, 22.5); pc, nc = pt(sec(z), web_arcs('web1', W0)[0], 4); hc = pc + nc * 55 - c; bush = [T(hc[0], hc[1], 0), T(*(cable_hole() - c), 0)]
    hole = [man(860), *[mv(cyl(56, 200, 0, n=20), m @ T(0, 0, -100)) for m in bush], *[mv(cyl(62, 200, 0, n=20), m @ T(0, 0, -100)) for m in dr], *[mv(cyl(11, 200, 0, n=10), m @ T(0, 0, -100)) for m in polar(24, 465)]]
    add('root_bulkhead_core', cut(fl(1.5, 40, 6), hole), 'balsa', M); [add('root_bulkhead_skin', cut(fl(1.5, 5.9, h), hole), 'laminate', M, 'closes the blade: a person stands on it when the blade is up', 'infused sandwich, sawn, laminated in') for h in (0, 46)]
    add('bulkhead_floor_bush', lathe([(12.6, -6), (36, -6), (36, 0), (27.8, 1), (27.8, 57.2), (36, 58), (36, 64), (12.6, 64)], 20), 'rubber', [M @ bush[0]], 'keeps the lightning cable off the edge of the floor')
    add('bulkhead_wall_foot', cut(fl(3, 5, 52), fl(110, 9, 50), hole[1:]), 'laminate', M); zz = np.array([z + 58, z + 90, z + 172]); add('bulkhead_wall_angle', skin([band(q_, .0004, .9996, .05, [h] * 97, 97) for q_, h in zip(zz, (7, 6, 3))], zz), 'laminate', how='wet laid by hand over a radius of putty')
    add('bulkhead_rim', cut(ring(1000, 860, 14, 2), at_all(cyl(11, 30, 0, n=10).translate((0, 0, -5)), polar(24, 465))).translate((hx, 0, 52)), 'aluminium', M); sc = polar(24, 465); add('bulkhead_rim_bolt_m10', join(cyl(18.5, 7, .8, n=6), cyl(20, 2, 0, n=16), cyl(10, 62, 0, n=8).translate((0, 0, -61))), 'bolt_zinc', [M @ T(hx, 0, 66) @ m for m in sc])
    lid = join(cyl(930, 8, 1), ring(876, 836, 26, 2).translate((0, 0, -20)), *[box(760, 8, 24, 1).translate((0, y, 17)) for y in (-200, 0, 200)]); add('bulkhead_hatch', lid.translate((hx, 0, 90)), 'alu_tread', M, 'way for a person into the blade', 'cut, folded, welded')
    add('bulkhead_hatch_seal', ring(904, 880, 23.7, 2).translate((hx, 0, 66.1)), 'rubber', M); add('bulkhead_hatch_hinge', join(box(30, 70, 6, 1, base=True), box(7, 70, 36, 1, base=True).translate((-2, 0, 0)), cyl(14, 84, 1, n=16).rotate((90, 0, 0)).translate((-2, 42, 39)), box(66, 60, 5, 1, base=True).translate((29, 0, 32.1)), *[bolt(8, 4).translate((x, y, 37)) for x in (28, 50) for y in (-18, 18)]), 'stainless', [M @ T(hx - 451, y, 66.1) for y in (-176, 176)])
    add('bulkhead_hatch_handle', join(pipe([(0, -70, 0), (0, -70, 55), (0, 70, 55), (0, 70, 0)], 14, r=20), *[cyl(34, 5, 1, n=16).translate((0, y, 0)) for y in (-70, 70)]), 'stainless', [M @ T(hx + 330, 0, 98)]); add('bulkhead_hatch_clamp', join(cyl(24, 40, 1, n=16), box(90, 24, 10, 2).translate((-22, 0, 37.3)), cyl(18, 30, 2, n=12).translate((0, 0, 45))), 'stainless', [M @ T(hx, 0, 66) @ RZ(a) @ T(485, 0, 0) for a in (-52.5, 52.5, 7.5)])
    add('bulkhead_drain_strainer', join(ring(90, 58, 5, 1, n=24), *[box(60, 5, 4, .5).translate((0, y, 2.5)) for y in (-18, -6, 6, 18)]), 'stainless', [M @ m @ T(0, 0, 52) for m in dr])
    add('bulkhead_grab_handle', join(pipe([(0, -150, 0), (0, -150, 90), (0, 150, 90), (0, 150, 0)], 28, r=40), *[cyl(70, 8, 1, n=20).translate((0, y, 0)) for y in (-150, 150)]), 'paint_yellow', [M @ RZ(a) @ T(760, 0, 52) for a in (45, 135, 225, 315)])
def root_outside():
    r = BR.root_od / 2; z = 760 * S
    add('root_rain_deflector', lathe([(r + .5, z), (r + 14, z), (r + 150, z - 95), (r + 156, z - 88), (r + 22, z + 16), (r + 14, z + 70), (r + .5, z + 74)]), 'gelcoat', why='throws the rain over the gap between blade and spinner', how='laid up in segments, glued to the root')
    add('root_deflector_sealant', torus(2 * r + 13, 12, 90).translate((0, 0, z + 78)), 'silicone_grey'); add('root_band', ring(2 * r + 12, 2 * r + .4, 90, 2).translate((0, 0, 980 * S)), 'stainless', why='zero mark and rubbing face for the lightning brush', how='rolled strip, bonded and screwed at the lock')
    add('root_band_lock', join(box(16, 120, 70, 2), *[bolt(10, 12).rotate((0, 90, 0)).translate((8, y, 0)) for y in (-40, 40)]), 'stainless', [RZ(a) @ T(r + 14.3, 0, 1025 * S) for a in (90, 270)])

# ------------------------------------------------------------------ inside
def web_half(z): x = max(z / LB, .1); return lay('web0_filler', x, 'web0') / 2 + max(lay('web0_skinLE', x, 'web0'), 1.2)
def wire(z): return np.array([*[np.interp(z, PP[:, 2], PP[:, i]) for i in (0, 1)], z])
def lightning():
    zs = np.r_[W0 + 200, ZS[(ZS > W0 + 400) & (ZS < W1)]]
    def p_(z): M, h = web_frame('web1', z); return (M @ np.array([-h / 2 + min(260, h * .3), web_half(z) + 54, 0, 1]))[:3]
    body = [p_(z) for z in zs]; u = web_arcs('web1', W0)[0]; w = [(*((lambda P, n: P + n * 55)(*pt(sec(z), u, 4))), z) for z in (396., 520., 900., 1300., 1420., 1560., 1720., 1900., 2100., 2300., 2600.)]; tip = [(*np.mean([pt(sec(z), .2, 4)[0], pt(sec(z), .8, 4)[0]], axis=0), z) for z in (W1 + 1200, ZE - 20)]
    global PP; path = np.array([*w, *body, *tip]); PP = pp = spline(path, 220); add('lightning_down_conductor', pipe(pp, 24, r=0, n=8), 'cable_grey', why='takes 200 kA from the tip to the root without heating the glass', how='tinned copper 95 mm2, laid in clips before the mould closes')
    clip = join(ring(40, 25, 22, 0, n=12).translate((0, 0, -11)), box(36, 14, 20, 0).translate((-33, 0, 0)), box(6, 80, 60, 1).translate((-50, 0, 0)), *[cyl(10, 12, 0, n=6).rotate((0, 90, 0)).translate((-48, y, 0)) for y in (-27, 27)])
    add('down_conductor_clip', clip, 'plastic_grey', [aim(o[:3, 3], o[:3, 2], up=[*pt(sec(o[2, 3]), u, 4)[1], 0] if o[2, 3] < W0 else [*web_frame('web1', o[2, 3])[0][:2, 1], 0]) @ RZ(90) for o in stations(pp, 1000) if o[2, 3] < 2700 or 3400 < o[2, 3] < W1 - 6000], 'every metre: a loose cable saws through the web')
    M = on(330., .21, 4); add('root_spark_gap', join(box(200, 120, 12, 2, base=True), *[cyl(26, 70, 2, n=16).translate((x, 0, 10)) for x in (-70, 70)], cyl(16, 58, 2, n=16).rotate((0, 90, 0)).translate((-66, 0, 66)), cyl(16, 58, 2, n=16).rotate((0, 90, 0)).translate((8, 0, 66))), 'brass', M, 'lightning jumps here to the hub and spares the pitch bearing'); add('root_spark_gap_cover', cut(box(240, 150, 120, 6, base=True), box(228, 138, 114, 2, base=True).translate((0, 0, -1))), 'polycarbonate', M)
    inner = made('suction_shell_inner', 'pressure_shell_inner')
    for z, u in RECS:
        add('side_receptor', join(cyl(50, 6, 1, n=32).translate((0, 0, -4)), cyl(16, 40, 1, n=16).translate((0, 0, -42))), 'copper', on(z, u), 'a place for lightning to strike that can be changed', 'copper tungsten disc, turned, screwed in from outside')
        mb = seat(on(z, u, 4) @ T(28, 0, 0), inner) @ T(-28, 0, 0); add('receptor_block', cut(box(90, 90, 28, 4, base=True), cyl(17, 60, 0, n=16).translate((0, 0, -30))), 'aluminium', mb); b = (mb @ np.array([0, 28, 28.6, 1]))[:3]; w_ = wire(z + (120 if u < .5 else 60)); d_ = (b - w_) / np.linalg.norm(b - w_)
        add('receptor_lead', cable([b, b + mb[:3, 2] * 50, .5 * (b + w_) + [0, 0, 60], w_ + d_ * 40, w_ + d_ * 13.8], 14, 14), 'copper_tinned', why='from the receptor to the main conductor')
def tip():
    s = sec(ZE); c = s['C'][0].mean(0); ol = s['C'][0][::3]; ol = ol if np.allclose(ol[-1], s['C'][0][-1]) else np.r_[ol, s['C'][0][-1:]]; te = ol[:, 1].max(); t = np.linspace(0, 1, 13); k = np.maximum((1 - t ** 2.2) ** .75, .05)
    lo = [(np.c_[c[0] + (ol[:, 0] - c[0]) * f * (1 if f == 1 else .995), te - 30 * u + (ol[:, 1] - te) * f]) for f, u in zip(k, t)]; h = len(ol) // 2 + 1; add('tip_receptor', join([hull(np.concatenate([np.c_[a, np.full(len(a), ZE + 650 * S * u)], np.c_[b, np.full(len(b), ZE + 650 * S * v)]])) for a, b, u, v in zip(lo, lo[1:], t, t[1:])]), 'aluminium', why='first thing lightning meets; also closes the tip', how='cast, milled, screwed to the conductor block')
    add('tip_receptor_screw', socket_screw(10, 30), 'stainless', [on(ZE - 60, u_at(ZE - 60, f, sd)) @ T(0, 0, -8) for f in (.25, .5, .7) for sd in (1, -1)])
    add('tip_drain', join(ring(46, 24, 5, 1, n=24), *[box(26, 3, 3, .4).translate((0, y, 2)) for y in (-7, 0, 7)]), 'stainless', [on(LB - 1300, u_at(LB - 1300, .8, -1))], 'lets water out before it spoils the balance'); add('drain_hole_grid', join(ring(80, 52, 5, 1, n=24), *[box(54, 4, 3, .5).translate((0, y, 2)) for y in (-18, -6, 6, 18)]), 'stainless', [on(z, u_at(z, .55, -1)) for z in (1900 * S, .33 * LB, .8 * LB)])
def fittings():
    """what an inspector finds inside: laps of the glass, marks, straps, labels, handles"""
    for u0, z1 in ((.05, 30000), (.11, 42000), (.30, 25000), (.37, 34000), (.44, 30000), (.56, 30000), (.62, 42000), (.78, 42000), (.84, 36000), (.93, 30000)):
        w = lambda z: 42 / sec(z)['per']; add('glass_lap', strip(1700 * S, z1 * S, lambda z: u0 - w(z), lambda z: u0 + w(z), .05, [.35, .9, .9, .9, .35], 5), 'laminate', why='a roll of glass is 1.3 m wide: each lies 80 mm over the next')
    up = lambda w, z, sd=1: (lambda M, h: M @ T(0, sd * (lay('web0_filler', .1, 'web0') / 2 + 3), 0) @ RX(-90 * sd))(*web_frame(w, z)); flat = lambda w, z, x_=0: (lambda M, h: (lambda P, nr: np.array([[0, -M[0, 0] * 1, nr[0], P[0]], [0, -M[1, 0], nr[1], P[1]], [1, 0, 0, z], [0, 0, 0, 1.]]))((M @ np.array([x_ * h, lay('web0_filler', max(z / LB, .1), 'web0') / 2 + 2.2, 0, 1]))[:3], M[:3, 1]))(*web_frame(w, z))
    def face(w, z, x_=0): m = flat(w, z, x_); m[:3, 1] = np.cross(m[:3, 2], m[:3, 0]); return m
    wb0, wb1 = made('front_web_laminate'), made('main_web_laminate')
    for z in range(6, 40, 4):
        mk = face('web0', z * 1000., .1); d_ = lay('web0_filler', max(z * 1000 / LB, .1), 'web0') + 4.4; mk[:3, 3] -= mk[:3, 2] * d_; mk[:3, 0] *= -1; mk[:3, 2] *= -1; add('metre_mark', text(str(z), 130, .8), 'plastic_black', seat(mk, wb0))
    for z in [*range(5, 16), *range(16, 40, 2)]: add('metre_mark', text(str(z), 130, .8), 'plastic_black', seat(face('web1', z * 1000., -.12 if abs(z - 8) > 1 else -.32), wb1), 'metres from the root: a crack is reported by this number', 'stencil')
    m = seat(face('web1', 5600 * S, .16), wb1); add('web_warning_label', plate(560, 300, 1, r=20), 'label_yellow', m); add('web_warning_label_text', join(text('CONFINED SPACE', 34, .6).translate((0, 70, 1)), text('WORK IN PAIRS', 34, .6).translate((0, 0, 1)), text('CLIP ON', 34, .6).translate((0, -70, 1))), 'plastic_black', m)
    mh, _ = web_frame('web1', 8000 * S); rim = extrude(slot(1060, 680, 32) - slot(996, 616, 32), 60).translate((0, 0, -30)).rotate((90, 0, 0)); add('web_manhole_rim', rim, 'laminate', mh @ RY(90), 'the edge of a hole in a web is where it would tear', 'moulded in two halves, bonded')
    for w in ('web0', 'web1'):
        M, h = web_frame(w, W0); hh = h * .30; tcw = lay('web0_filler', .1, 'web0') + 10; sg = M[2, 2]; pr = [np.array(((hh - 6) * math.cos(a), 0, sg * (1500 * S - 6) * math.sin(a))) for a in np.linspace(0, pi, 41)]; add('web_end_cap', sweep([(-4, -tcw / 2 - 4), (4, -tcw / 2 - 4), (4, tcw / 2 + 4), (-4, tcw / 2 + 4)], [M[:3, :3] @ q_ + M[:3, 3] for q_ in pr], up=None), 'laminate', why='closes the cut foam and rounds the swallow tail', how='wet glass wrapped over the edge')
    zs = np.arange(6000, .68 * LB, 6000.); inner = made('suction_shell_inner')
    for z in zs:
        _, h = web_frame('web1', z); u2 = web_arcs('web1', z)[0] - min(230, h * .3) / sec(z)['per']; mp = seat(on(z, u2, 4) @ T(24, 0, 0), inner) @ T(-24, 0, 0); b = (mp @ np.array([0, 0, 13.4, 1]))[:3]; a = wire(z + 500); d_ = (b - a) / np.linalg.norm(b - a)
        add('cap_bonding_strap', cable([a + d_ * 13.8, a + d_ * 45, .5 * (a + b) + mp[:3, 2] * 40, b + mp[:3, 2] * 30, b], 12, 14), 'copper_tinned', why='ties the carbon caps to the conductor: otherwise lightning jumps through the glass'); add('cap_bonding_pad', join(box(70, 50, 5, 1, base=True), cyl(17, 9, 1, n=6).translate((0, 0, 4))), 'copper', mp)
    ats = polar(12, BR.root_od / 2 - BR.root_wall, 0, 15); hd = join(pipe([(0, -75, 0), (0, -75, 50), (0, 75, 50), (0, 75, 0)], 14, r=22, n=10), *[box(70, 60, 8, 2, base=True).translate((0, y, 0)) for y in (-75, 75)]); add('root_loop_handle', hd, 'stainless', [m @ T(-2, 0, 820 * S) @ RY(-90) for m in ats], 'something to hold when you climb through from the hub')
    rp = [m @ T(0, 0, 1090 * S) @ RY(-90) for m in polar(1, BR.root_od / 2 - BR.root_wall, 0, 200)]
    for n_, s_, mt in data_plate(['BLADE A01', f'LENGTH {LB / 1000:.0f} m', f'MASS {BD["mass_kg"] / 1000:.1f} t', f'{NR} x M{BR.stud_d}'], 200, 125): add('blade_' + n_, s_, mt, [m @ RZ(-90) @ T(0, 0, 1.6) for m in rp])
    G_ = cable_hole(); z = 1420 * S; add('bulkhead_cable_gland', join(gland(34).translate((0, 0, 52)), gland(34).rotate((180, 0, 0)), cyl(55, 53, 0, n=20).translate((0, 0, -.5))), 'brass', T(*G_, z))
    wl = lambda q_, h: np.r_[pt(sec(q_), .47, 4)[0] + pt(sec(q_), .47, 4)[1] * h, q_]; path = np.array([np.r_[G_, z - 40], np.r_[G_, z - 75], np.r_[G_, z - 110], wl(z - 190, 190), wl(z - 300, 30), wl(z - 420, 24), *[wl(q_, 24) for q_ in (800, 700, 610, 520, 440, 363)]]); pp = spline(path, 40)
    add('sensor_cable_to_hub', pipe(pp, 22, r=0, n=12), 'cable_orange'); add('sensor_cable_to_hub_clip', join(ring(34, 22.4, 20, .5, n=16).translate((0, 0, -10)), box(12, 60, 20, 1).translate((-18, 0, 0))), 'plastic_black', [aim(pp[np.argmin(abs(pp[:, 2] - q_))], (0, 0, 1), up=[*pt(sec(q_), .47, 4)[1], 0]) @ RZ(90) for q_ in (880, 700, 520)])
    add('root_connector', join(box(150, 160, 46, 5, base=True), cyl(52, 60, 3, n=24).rotate((90, 0, 0)).translate((0, 130, 24)), cyl(52, 40, 3, n=24).rotate((90, 0, 0)).translate((0, -78, 24)), cyl(62, 14, 2, n=24).rotate((90, 0, 0)).translate((0, 96, 24))), 'aluminium', on(230, .47, 4), 'the blade can be taken off without cutting a cable')
def balance():
    """assumed: a chamber at 60 percent span between the webs, filled through a lid until the three blades weigh the same"""
    z = .6 * LB; M, h = web_frame('web1', z)
    a, _ = web_frame('web0', z); hh = h * .8; m = M.copy(); m[:3, 3] = .5 * (M[:3, 3] + a[:3, 3]); inv = np.linalg.inv(m); clear = min(abs((inv @ f @ np.array([x, 0, 0, 1]))[1]) for f in (M, a) for x in (-hh / 2, hh / 2)) * 2 - 2 * web_half(z) - .8
    add('balance_chamber_wall', box(hh, clear, 10, 1), 'laminate', [m @ T(0, 0, d) for d in (-420, 420)]); add('balance_weight_tray', cut(box(hh * .8, clear, 90, 3), box(hh * .8 - 12, clear - 12, 90, 0).translate((0, 0, 6))), 'galvanised', [m @ T(0, 0, d) for d in (-300, 0, 300)], 'screwed to both webs')
    add('balance_weight', join(box(130, 90, 60, 5), *[cyl(9, 8, 1, n=8).translate((x, 0, 29)) for x in (-45, 45)]), 'steel_plate', [m @ T(x, y, d - 8.8) for d in (-300, 0, 300) for x in np.arange(-int((hh * .4 - 78) // 140) * 140, hh * .4 - 77, 140) for y in (-50, 50)], 'the three blades must pull alike within a few hundred kg metres')
def walkway():
    """assumed: boards on foam steps along the pressure side behind the main web, as far as a person can stand"""
    zs = np.arange(2300, 19500, 860) * S; us = [web_arcs('web1', max(z, W0))[1] + 560 / sec(z)['per'] for z in zs]; ms = [on(z, u, 4) for z, u in zip(zs, us)]; tops = [(m @ np.array([0, 0, 92.6, 1]))[:3] for m in ms]; frames = []
    for m, a, b in zip(ms, tops, tops[1:]): y = (b - a) / np.linalg.norm(b - a); w = m[:3, 2] - (m[:3, 2] @ y) * y; w /= np.linalg.norm(w); f = np.eye(4); f[:3, 0], f[:3, 1], f[:3, 2], f[:3, 3] = np.cross(y, w), y, w, a; frames.append(f)
    scr = [(x, y) for x in (-150, 150) for y in (32, 830 * S)]; L_ = np.linalg.norm(tops[1] - tops[0])
    for k, (z, u, m) in enumerate(zip(zs, us, ms)):
        q_ = [(np.linalg.inv(m) @ np.array([*pt(sec(z), u + e / sec(z)['per'], 4)[0], z, 1]))[2] for e in (-250, 0, 250)]; sg = max(.5 * (q_[0] + q_[2]) - q_[1], .3); R_ = (250 ** 2 + sg ** 2) / 2 / sg
        w_ = lambda e: R_ - math.sqrt(R_ ** 2 - e * e) + 1; foot = extrude([(e, w_(e)) for e in np.linspace(-250, 250, 11)] + [(250, 34), (232, 40), (232, 90), (-232, 90), (-232, 40), (-250, 34)], 170, 2).rotate((90, 0, 0)).translate((0, 85, 0))
        h = [mv(cyl(9, 60, 0, n=8).translate((x, y, -45)), np.linalg.inv(m) @ f) for f in frames[max(k - 1, 0):k + 1] for x, y in scr]; add('walkway_foam_step', cut(foot, h), 'foam_core', m, how='sawn to the curve of the wall, glued')
    bd = join(box(430, L_ - 8, 22, 3, base=True).translate((0, L_ / 2, 0)), *[box(400, 12, 3, .5).translate((0, y, 22.8)) for y in np.arange(70, L_ - 60, 95)]); add('walkway_board', cut(bd, [cyl(9, 40, 0, n=8).translate((x, y, -5)) for x, y in scr]), 'laminate', frames, 'a flat way over the curved wall: feet stay off the bond lines'); add('walkway_board_screw', join(cyl(16, 5, 1, n=12), cyl(8, 44, .5, n=8).translate((0, 0, -43))), 'stainless', [f @ T(x, y, 22) for f in frames for x, y in scr])
    L_ = [on(z, web_arcs('web1', max(z, W0))[1] + 1000 / sec(z)['per'], 4) for z in np.arange(2300, 19500, 2400) * S]
    add('lifeline_eye', join(plate(90, 90, 8, r=10), torus(60, 12, 16).rotate((90, 0, 0)).translate((0, 0, 36)), *[cyl(14, 6, 1, n=6).translate((x, y, 8)) for x in (-30, 30) for y in (-30, 30)]), 'stainless', L_, 'clip for the harness'); add('lifeline_rope', cable([(m @ np.array([0, 0, 53.4, 1]))[:3] for m in L_], 12, 60), 'rope')
def sensors():
    z = 2050 * S; m0 = [on(z, u, 4) for u in (.09, .33, .60, .85)]
    add('load_sensor', join(box(120, 220, 14, 3, base=True), box(80, 140, 30, 5, base=True).translate((0, 0, 8)), gland(8).rotate((90, 0, 0)).translate((0, -70, 24))), 'aluminium', m0, 'glass fibre gauges: tell the controller how hard each blade is bent', 'bonded to the laminate')
    U = lambda a, b: [(*(lambda P, n: P + n * 16)(*pt(sec(z - 130), u, 4)), z - 130 * S) for u in np.linspace(a, b, 26)]
    le_ = pt(sec(z - 130), anc('LE', 'start_nd_arc', (z - 130) / LB), 4)[0]; r = np.array(U(.09, .85)); add('load_sensor_ring_cable', pipe(r, 10, r=0, n=8), 'cable_orange'); add('sensor_cable_clip', join(ring(18, 10.5, 12, .5, n=12).translate((0, 0, -6)), box(6, 34, 12, 1).translate((-13, 0, 0))), 'plastic_black', [aim(q_[:3, 3], q_[:3, 2], up=q_[:3, 3] * [1, 1, 0]) @ RZ(-90) for q_ in stations(r, 420, 220) if abs(q_[1, 3] - le_[1]) > 40 or abs(q_[0, 3] - le_[0]) > 190])
    add('load_sensor_lead', cable([(0, -82, 24), (0, -104, 24), (0, -124.5, 16)], 9, 8), 'cable_orange', m0)
    m = on(1750 * S, .47, 4) @ T(0, 0, 9); g0 = (m @ np.array([-40, -168, 80, 1]))[:3]; g1 = np.r_[cable_hole(), 1420 * S + 100]; add('sensor_box_cable', cable([g0, g0 + [0, 0, -40], (g0 + g1) / 2 + [0, 0, 10], g1], 18, 24), 'cable_orange'); add('sensor_box_lead', cable([(m @ np.array([*q_, 1]))[:3] for q_ in ((40, -168, 80), (60, -235, 62), (170, -262, 34), (262, -180, 23), (262, 0, 22), (262, 163, 22))], 10, 24), 'cable_orange'); bx = box(400, 300, 160, 6, base=True); add('sensor_box', cut(bx, box(384, 284, 160, 2, base=True).translate((0, 0, 8))), 'plastic_grey', m); add('sensor_box_foot', cyl(36, 3, .3, n=16).translate((0, 0, -3.1)), 'rubber', [m @ T(x, y, 0) for x in (-165, 165) for y in (-115, 115)]); add('sensor_box_lid', join(box(404, 304, 12, 3, base=True).translate((0, 0, 161)), *[cyl(14, 6, 1, n=10).translate((x, y, 172)) for x in (-180, 180) for y in (-130, 130)]), 'plastic_grey', m); add('sensor_box_gland', gland(12), 'plastic_black', [m @ T(x, -150, 80) @ RX(90) for x in (-120, -40, 40, 120)])

# ------------------------------------------------------------------ outside
def outside():
    n = 20; zz = np.linspace(.66 * LB, ZE - 150, n + 1)
    for i, (a, b) in enumerate(zip(zz, zz[1:])):
        ix = np.arange(MID - 11, MID + 12); pr = np.minimum(1, np.r_[np.linspace(.08, 1, 5), np.ones(13), np.linspace(1, .08, 5)]) * 4; zs = zspan(a + 3, b - 3, (a + 35, b - 35))
        def cs(z): q_ = sec(z); e = 1 if a + 30 < z < b - 30 else .3; return q_['C'][0][ix] - q_['n'][ix] * (np.maximum(pr * e, .3) + .05)[:, None], q_['C'][0][ix] - q_['n'][ix] * .05
        add('leading_edge_protection_shell', skin([cs(z) for z in zs], zs, ix), 'edge_tape', why='rain at 95 m/s eats bare gelcoat in two years', how='soft polyurethane, cast to shape in 2 m lengths, glued on')
    P = 600.; h = 28.; fin = lambda y, s: extrude([(-42, 0), (42, 0), (42, h * .3), (-32, h), (-38, h)], 2.6, 0).translate((0, 0, -1.3)).rotate((90, 0, 0)).rotate((0, 0, s * 16)).translate((0, y, 2)); vg = join(box(120, P - 6, 2.4, .8, base=True), *[fin(y + s * 24, s) for y in np.arange(-P / 2 + 60, P / 2, 120) for s in (1, -1)])
    add('vortex_generator_panel', vg, 'plastic_grey', [on(z, u_at(z, .42)) @ RZ(180) for z in np.arange(.05 * LB, .45 * LB, P)], 'small fins stir the air near the skin so that it does not let go of the thick inner blade', 'moulded in one piece, stuck on with a template')
    L_ = 1000.; zz = np.arange(.70 * LB, LB - 1500, L_)
    for z in zz:
        ch = sec(z)['chord']; tl = .10 * ch; k = int(round(L_ / (tl * .5))); wd = (L_ - 6) / k; o = [(-70, 0)] + [p for i in range(k) for p in ((8, i * wd), (8 + tl, (i + .5) * wd))] + [(8, L_ - 6), (-70, L_ - 6)]; s = extrude(o, 2.2).translate((0, -(L_ - 6) / 2, 0)); m = on(z + L_ / 2, .0012, 0); d = pt(sec(z + L_ / 2), .0, 0)[0] - pt(sec(z + L_ / 2), .02, 0)[0]
        add('trailing_edge_serration', s, 'plastic_grey', m @ T(0, 0, 1.3) @ RZ(180 if m[:2, 0] @ d < 0 else 0), 'breaks up the sweep of air over the edge: 2 to 3 dB quieter', 'injection moulded, stuck to the pressure side')
    for z in np.arange(.09 * LB, .30 * LB, 2000.): f = lambda y: 1 - 32 / sec(y)['per']; g = lambda z_: 60 * (1 - z_ / LB * 1.5); add('gurney_strip', strip(z + 4, z + 1996, lambda y: f(y), lambda y: 1 - 1 / sec(y)['per'], 1.9, lambda y: [3, 5, 9, g(y) * .9, g(y) * .97, g(y)], 6, 0), 'laminate', why='a low wall at the edge: more lift where the blade is thick', how='moulded angle, glued')
    marks()
def decal(shape, z, u, half, spin=0, t=2.5):
    """paint on a curved wall: a thick letter cut to a thin skin that follows the shell"""
    w = half / sec(z)['per']; return common(mv(shape, on(z, u) @ RZ(spin) @ T(0, 0, -40)), strip(z - half, z + half, u - w, u + w, .05, t, 25, 0))
def marks():
    for u in (.16, .84): add('blade_number', decal(text('A01', 420, 80), 3300 * S, u, 700, 90), 'plastic_black', how='stencil, two coats')
    ar = extrude([(-60, 0), (0, 130), (60, 0), (22, 0), (22, -160), (-22, -160), (-22, 0)], 80); cg = extrude(circle(220, 32) - circle(180, 32) + rect(24, 180) + rect(180, 24), 80)
    for z in (.10 * LB, .42 * LB):
        for u in (.13, .87): add('lift_mark', decal(ar, z, u, 220), 'marking_red', why='where the crane yoke must hold')
    for u in (.18, .82): add('centre_of_gravity_mark', decal(cg, .26 * LB, u, 180), 'marking_red')
    add('zero_pitch_mark', box(12, 260, 1.4, .3, base=True), 'marking_red', [on(1250 * S, u) for u in (.0015, .5)])

def build():
    global A; A = Asm('blade', F.HUB)
    for f in (shells, planks, webs, bonds, root, bulkhead, root_outside, lightning, tip, fittings, balance, walkway, sensors, outside): f()
    return A
if __name__ == '__main__':
    import time, collections; t = time.time(); a = build(); tr = collections.Counter(); pc = collections.Counter()
    for p in a.parts: tr[p['name']] += p['solid'].num_tri() * len(p['at']); pc[p['name']] += len(p['at'])
    print(f'{a.pieces()} pieces, {a.kinds()} kinds, {sum(tr.values())} triangles, largest {max(p["solid"].num_tri() for p in a.parts)}, {time.time() - t:.1f} s')
    if len(sys.argv) > 1: [print(f'{pc[k]:6d} {v:8d} {k}') for k, v in tr.most_common()]
