"""The builders' toolkit. Everything it makes is a closed solid (manifold3d). Millimetres and degrees, z is the axis of anything round.

    from kit import *
    A = Asm('hub', L.F.HUB)                              # name of the subsystem and the frame its numbers are in
    A.add('hub_stud', stud(64, 420), 'bolt_black', at=polar(108, 2100), why='...', how='turned, rolled thread')

One solid, many places: `at` is one 4x4 matrix or a list of them. Every place counts as one piece. Build a repeated part once.
Materials are the names in MATERIALS below. A name that is not there stops the build.
"""
import functools, math, re
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, OpType, Mesh as _Mesh, triangulate

from turn import slot as _slot      # with SHOP_QUEUE set, scripts take turns on the processors
pi = math.pi
MATERIALS = {
 # iron and steel
 'cast_paint_white': 'sand casting under thick light grey-white paint: orange-peel skin, soft edges, runs', 'cast_paint_grey': 'the same, RAL 7035 grey', 'cast_raw': 'bare iron casting, sand skin, dark brown-grey',
 'machined': 'face milled or turned steel, bright, fine lay', 'ground': 'ground steel, near mirror with a soft smear', 'turned': 'turned steel, rings visible round the axis', 'steel_plate': 'rolled plate with thin mill scale, blue-grey',
 'steel_hot': 'steel that ran hot, straw to blue', 'steel_worn': 'bare steel polished by use', 'galvanised': 'hot dip zinc, dull spangle', 'stainless': 'pickled stainless pipe and sheet', 'bolt_black': 'black oxide bolt, slight oil', 'bolt_zinc': 'zinc flake coated bolt, silver-grey matt',
 'weld': 'weld bead with ripples, bare or under paint', 'rust': 'rust running from an edge', 'primer_red': 'red oxide primer',
 # paint
 'paint_white': 'RAL 9010 topcoat, half gloss', 'paint_tower': 'RAL 7035 tower coating', 'paint_grey': 'RAL 7040', 'paint_dark': 'RAL 7016 anthracite', 'paint_yellow': 'RAL 1023 traffic yellow', 'paint_orange': 'RAL 2004 lifting gear', 'paint_red': 'RAL 3020', 'paint_blue': 'RAL 5015', 'paint_green': 'RAL 6032', 'paint_deck': 'non-slip deck coating, grey, gritty', 'antifouling': 'red-brown hull paint', 'marking_red': 'a stripe of torque-mark paint', 'marking_white': 'stencil paint',
 # copper and friends
 'copper': 'bare copper bar', 'copper_enamel': 'enamelled winding copper, dark red-brown', 'copper_tinned': 'tinned braid', 'brass': 'brass fitting', 'bronze': 'bronze cage or bush', 'aluminium': 'milled aluminium', 'alu_fin': 'thin aluminium fin stock', 'alu_tread': 'aluminium tread plate',
 # electrical and magnetic
 'lamination': 'edge of a stack of 0.5 mm electrical steel', 'magnet': 'nickel coated NdFeB block', 'mica_tape': 'resin-soaked mica glass tape, ochre-brown', 'resin': 'amber casting resin', 'busbar_red': 'red heat-shrink on a bar', 'porcelain': 'brown glazed insulator', 'silicone_grey': 'grey silicone sheds',
 # rubber, plastic, hoses, cables
 'rubber': 'black rubber', 'hose_black': 'hydraulic hose, printed lay line', 'hose_braided': 'stainless braided hose', 'cable_black': 'black cable jacket', 'cable_grey': 'grey control cable', 'cable_orange': 'orange fibre or 1 kV cable', 'cable_blue': 'blue control cable', 'cable_red': 'red medium voltage cable', 'cable_earth': 'green-yellow earth lead', 'plastic_black': 'black moulded plastic', 'plastic_white': 'white moulded plastic', 'plastic_grey': 'grey moulded plastic', 'plastic_red': 'red push button', 'plastic_yellow': 'yellow moulded plastic', 'plastic_blue': 'blue moulded plastic', 'polycarbonate': 'clear guard', 'glass': 'glass', 'insulation': 'black closed cell foam wrap', 'foil': 'aluminium foil lagging', 'filter_paper': 'pleated filter',
 # laminates
 'gelcoat': 'white gelcoat, glossy, faint print-through', 'gelcoat_red': 'red tip gelcoat', 'laminate': 'bare glass laminate, green-amber, weave visible', 'carbon': 'pultruded carbon plank', 'foam_core': 'PVC foam core, sand yellow', 'balsa': 'end grain balsa', 'adhesive': 'structural adhesive bead, grey-green', 'edge_tape': 'clear leading edge tape or shell, satin',
 # light, signs, dirt, sea
 'lamp': 'lit white lamp diffuser', 'lamp_red': 'lit red obstruction light', 'lamp_green': 'lit green indicator', 'screen': 'lit display', 'label_white': 'white sticker', 'label_yellow': 'yellow warning sticker', 'data_plate': 'etched stainless data plate', 'grease': 'grease, amber to black', 'oil': 'wet oil', 'rope': 'fibre rope or sling', 'canvas': 'orange lifting strap', 'wood': 'timber fender or dunnage', 'rock': 'scour stone', 'sand': 'sea bed', 'marine_growth': 'weed and mussels', 'zinc_anode': 'cast anode, grey-white'}


# ------------------------------------------------------------------ places
def T(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = x, y, z; return m
def _r(a, i, j): m = np.eye(4); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m[i, i] = c; m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def RX(a): return _r(a, 1, 2)
def RY(a): return _r(a, 2, 0)
def RZ(a): return _r(a, 0, 1)
def polar(n, r, z=0, start=0, face=0, only=None):
    """n places on a circle of radius r round z, the part's own x pointing outwards. only=(from, to) in degrees keeps a sector"""
    out = []
    for i in range(n):
        a = start + 360 * i / n
        if only and not (only[0] <= (a % 360) <= only[1]): continue
        out.append(RZ(a) @ T(r, 0, z) @ RZ(face))
    return out
def grid(nx, ny, dx, dy, x0=0, y0=0, z=0): return [T(x0 + i * dx, y0 + j * dy, z) for i in range(nx) for j in range(ny)]
def row(n, step, start=(0, 0, 0)): return [T(*(np.array(start, float) + np.array(step, float) * i)) for i in range(n)]
def each(ats, local): """the same extra move at every place"""; return [a @ local for a in ats]
def under(m, ats): """a list of places inside another frame"""; return [m @ a for a in (ats if isinstance(ats, list) else [ats])]
def aim(p, d, up=(0, 0, 1)):
    """a place at p whose z looks along d"""
    d = np.array(d, float); d /= np.linalg.norm(d); u = np.array(up, float); u = u if abs(d @ u) / np.linalg.norm(u) < .98 else np.array([1., 0, 0]); x = np.cross(u, d); x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(d, x), d, p; return m
AXIS_X, AXIS_Y = RY(90), RX(-90)      # turn a part whose axis is z so that it runs along x, along y


# ------------------------------------------------------------------ solids
def _n(r, n=None): return n or int(max(12, min(180, 8 + 2.6 * math.sqrt(max(r, .1)))) // 4 * 4)
def mv(s, m): """a solid moved by a 4x4 matrix"""; return s.transform(np.asarray(m)[:3, :4])
def join(*s): s = [x for y in s for x in (y if isinstance(y, (list, tuple)) else [y])]; return s[0] if len(s) == 1 else Manifold.batch_boolean(s, _op('Add'))
def cut(s, *c): c = [x for y in c for x in (y if isinstance(y, (list, tuple)) else [y])]; return Manifold.batch_boolean([s, *c], _op('Subtract')) if c else s
def common(a, b): return a ^ b
def _op(k): return getattr(OpType, k)
def at_all(s, ats): """many copies as one solid, for drilling patterns"""; return join([mv(s, a) for a in ats])
def hull(*pts): return Manifold.hull_points(np.array(pts, float).reshape(-1, 3))
def box(x, y, z, c=None, base=False):
    """block with all edges chamfered by c (1.5 percent of the smallest side if left out), centred; base=True stands it on z=0"""
    c = min(x, y, z) * .06 if c is None else c; c = min(c, .49 * min(x, y, z)); h = np.array([x, y, z]) / 2
    if c <= 0: s = Manifold.cube((x, y, z), True)
    else: s = Manifold.hull_points(np.array([[sx * (h[0] - c * (k != 0)), sy * (h[1] - c * (k != 1)), sz * (h[2] - c * (k != 2))] for sx in (1, -1) for sy in (1, -1) for sz in (1, -1) for k in range(3)]))
    return s.translate((0, 0, z / 2)) if base else s
def poly(p): """a plane outline: list of (x, y), or a CrossSection"""; return p if isinstance(p, CrossSection) else CrossSection.non_zero(np.array(p, float))
def rect(x, y, r=0, n=16): return CrossSection.square((x, y), True) if r <= 0 else CrossSection.square((x - 2 * r, y - 2 * r), True).offset(r, JoinType.Round, 2, n)
def circle(d, n=None): return CrossSection.circle(d / 2, _n(d / 2, n))
def slot(l, d, n=16): return CrossSection.hull_points([(x + d / 2 * math.cos(a), d / 2 * math.sin(a)) for x in (-l / 2 + d / 2, l / 2 - d / 2) for a in np.arange(n) * 2 * pi / n])
def extrude(p, h, c=0):
    """outline (minus its holes) pulled up by h, both rims chamfered by c"""
    p = poly(p)
    if c <= 0: return Manifold.extrude(p, h)
    try:
        lay = lambda q, h0, h1: Manifold.extrude(q, h1 - h0).translate((0, 0, h0)); k = c / 2
        return join(lay(p.offset(-c, JoinType.Miter), 0, h), lay(p.offset(-k, JoinType.Miter), k / 2 * 1.2, h - k / 2 * 1.2), lay(p, c, h - c))
    except Exception: return Manifold.extrude(p, h)
def plate(x, y, t, holes=(), r=0, c=0): """flat plate from z=0 to t; holes: list of (x, y, diameter)"""; p = rect(x, y, r); return extrude(p - CrossSection.batch_boolean([circle(d, 24).translate((a, b)) for a, b, d in holes], _op('Add')) if holes else p, t, c)
def lathe(pts, n=None, deg=360):
    """turned part: closed outline of (r, z), turned round z. r may not go below 0"""
    p = np.array(pts, float); return CrossSection.non_zero(p).revolve(n or _n(p[:, 0].max()), deg)
def cyl(d, h, c=None, d2=None, n=None): """round bar from z=0 to h; c chamfers both ends"""; c = min(d, h) * .05 if c is None else c; r, R2 = d / 2, (d2 or d) / 2; return lathe([(0, 0), (r - c, 0), (r, c), (R2, h - c), (R2 - c, h), (0, h)], n)
def ring(do, di, h, c=None, n=None): """flat ring from z=0 to h"""; o, i = do / 2, di / 2; c = min(o - i, h) * .08 if c is None else c; return lathe([(i + c, 0), (o - c, 0), (o, c), (o, h - c), (o - c, h), (i + c, h), (i, h - c), (i, c)], n)
def flange(do, di, t, n, pcd, d, c=2, start=0): """ring with n holes of diameter d"""; return cut(ring(do, di, t, c), at_all(cyl(d, t + 2, 0, n=16).translate((0, 0, -1)), polar(n, pcd / 2, start=start)))
def sphere(d, n=None): return Manifold.sphere(d / 2, _n(d / 2, n))
def torus(D, d, n=None, deg=360): a = np.arange(16) * 2 * pi / 16; return lathe(np.c_[D / 2 + d / 2 * np.cos(a), d / 2 * np.sin(a)], n, deg)


# ------------------------------------------------------------------ along a path
def bends(pts, r, k=8):
    """corner points -> a path with bends of radius r (one number, or one for each corner)"""
    P = [np.array(p, float) for p in pts]; o = [P[0]]
    for i, (a, b, c) in enumerate(zip(P, P[1:], P[2:])):
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b); u, w = (a - b) / la, (c - b) / lc; an = math.acos(max(-1, min(1, u @ w))); R = r[i] if hasattr(r, '__len__') else r
        if an > 3.1 or R <= 0: o.append(b); continue
        l = min(R / math.tan(an / 2), .48 * la, .48 * lc); R = l * math.tan(an / 2); bis = (u + w) / np.linalg.norm(u + w); ctr = b + bis * R / math.sin(an / 2); s, e = b + u * l - ctr, b + w * l - ctr; th = pi - an
        for t in np.linspace(0, 1, max(3, int(k * th / (pi / 2)) + 1)): o.append(ctr + (math.sin((1 - t) * th) * s + math.sin(t * th) * e) / math.sin(th))
    o.append(P[-1]); return np.array(o)
def spline(pts, n=40):
    """smooth curve through points, for hoses and slack cables"""
    P = np.array(pts, float)
    if len(P) < 3: return P
    from scipy.interpolate import CubicSpline, PchipInterpolator
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .7)]; return CubicSpline(s, P)(np.linspace(0, s[-1], n))
def sag(a, b, drop, n=16): """a cable hanging between two points"""; t = np.linspace(0, 1, n)[:, None]; p = np.array(a, float) * (1 - t) + np.array(b, float) * t; p[:, 2] -= (4 * drop * t * (1 - t))[:, 0]; return p
def length(path): return float(np.linalg.norm(np.diff(np.asarray(path, float), axis=0), axis=1).sum())
def _frames(path, up=None, closed=False):
    p = np.asarray(path, float); keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]; p = p[keep]; d = np.gradient(p, axis=0) if len(p) > 2 else np.repeat((p[1] - p[0])[None], 2, 0)
    if closed: d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.linalg.norm(d, axis=1)[:, None]; u = np.array(up if up is not None else ((0, 0, 1.) if abs(d[0][2]) < .9 else (1., 0, 0))); X = []; x = u - (u @ d[0]) * d[0]; x /= np.linalg.norm(x)
    for t in d: x = (np.array(up, float) if up is not None else x); x = x - (x @ t) * t; x = x / np.linalg.norm(x); X.append(x)
    return p, d, np.array(X), np.cross(d, np.array(X))
def from_mesh(v, f): m = Manifold(_Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32))); assert m.num_tri() > 0, 'this mesh is not closed: ' + str(m.status()); return m
def sweep(section, path, up=None, scale=None, closed=False):
    """one outline (list of (a, b): a along `up`, b sideways) carried along a path. scale: a factor for every point of the path"""
    if isinstance(section, CrossSection): section = max(section.to_polygons(), key=len)
    s = np.array(section, float); area = .5 * np.sum(s[:, 0] * np.roll(s[:, 1], -1) - np.roll(s[:, 0], -1) * s[:, 1]); s = s if area > 0 else s[::-1]; p, d, X, Y = _frames(path, up, closed); n, k = len(p), len(s); sc = np.ones(n) if scale is None else np.asarray(scale, float)[:n]
    V = (p[:, None] + (s[None, :, 0, None] * X[:, None] + s[None, :, 1, None] * Y[:, None]) * sc[:, None, None]).reshape(-1, 3); i, j = np.meshgrid(np.arange(n if closed else n - 1), np.arange(k), indexing='ij'); a, b, c_, e = i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k
    F = np.concatenate([np.stack([a, b, e], -1).reshape(-1, 3), np.stack([a, e, c_], -1).reshape(-1, 3)])
    if not closed:
        t = np.array(triangulate([s])); F = np.concatenate([F, t[:, ::-1], t + (n - 1) * k])
    return from_mesh(V, F)
def pipe(path, od, wall=0, r=None, n=None, closed=False):
    """round bar, or tube if wall is given, along corner points with bends of radius r (3 diameters if left out; r=0 takes the points as they are)"""
    p = np.asarray(path, float); p = bends(p, 3 * od if r is None else r) if r != 0 and len(p) > 2 and not closed else p; n = n or (8 if od < 8 else 12 if od < 40 else 20 if od < 200 else 32); a = np.arange(n) * 2 * pi / n; c = np.c_[np.cos(a), np.sin(a)]; s = sweep(c * od / 2, p, closed=closed)
    if not wall: return s
    q = p.copy(); e = np.linalg.norm; q[0] -= (p[1] - p[0]) / e(p[1] - p[0]) * od * .02; q[-1] += (p[-1] - p[-2]) / e(p[-1] - p[-2]) * od * .02; return s - sweep(c * (od / 2 - wall), q)
def cable(path, d, n=40): """slack cable or hose through points"""; return pipe(spline(path, n), d, r=0)
def bundle(path, d, count, n=40):
    """count cables of diameter d lying together, as one solid per cable: returns a list"""
    p = spline(path, n); _, t, X, Y = _frames(p); k = [(0, 0)] + [(d * 1.03 * q * math.cos(a), d * 1.03 * q * math.sin(a)) for q in range(1, 8) for a in np.arange(6 * q) * 2 * pi / (6 * q)]; return [pipe(p + X * a + Y * b, d, r=0) for a, b in k[:count]]
def helix(D, d, pitch, turns, n=20): a = np.linspace(0, 2 * pi * turns, int(n * turns) + 1); return pipe(np.c_[D / 2 * np.cos(a), D / 2 * np.sin(a), pitch * a / 2 / pi], d, r=0)
def weld(path, leg, closed=False, ripple=.10, step=None):
    """a bead with ripples along a path; leg is the size of the fillet"""
    p = np.asarray(path, float); L_ = length(p); m = int(min(1200, max(6, L_ / (step or leg * .8)))); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.c_[[np.interp(np.linspace(0, s[-1], m), s, p[:, i]) for i in range(3)]].T; q = q[:-1] if closed else q
    a = np.arange(8) * 2 * pi / 8; return sweep(np.c_[np.cos(a), np.sin(a)] * leg * .62, q, scale=1 + ripple * np.where(np.arange(len(q)) % 2, 1, -1), closed=closed)
def weld_ring(D, leg, z=0): a = np.linspace(0, 2 * pi, 241); return weld(np.c_[D / 2 * np.cos(a), D / 2 * np.sin(a), 0 * a + z], leg, closed=True)
def stations(path, step, start=None, axis='z'):
    """places every `step` along a path, their z along it: where clamps, ties and hangers go"""
    p = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = np.arange(step / 2 if start is None else start, s[-1], step); return [aim([np.interp(t, s, p[:, i]) for i in range(3)], [np.interp(min(t + 1, s[-1]), s, p[:, i]) - np.interp(max(t - 1, 0), s, p[:, i]) for i in range(3)]) for t in at]


# ------------------------------------------------------------------ bought parts. Bolts: axis z, bearing face at z=0, head or nut above, shank below
BOLT = {3: (.5, 5.5, 2, 7), 4: (.7, 7, 2.8, 9), 5: (.8, 8, 3.5, 10), 6: (1, 10, 4, 12), 8: (1.25, 13, 5.3, 16), 10: (1.5, 16, 6.4, 20), 12: (1.75, 18, 7.5, 24), 16: (2, 24, 10, 30), 20: (2.5, 30, 12.5, 37), 24: (3, 36, 15, 44), 27: (3, 41, 17, 50), 30: (3.5, 46, 18.7, 56), 36: (4, 55, 22.5, 66), 42: (4.5, 65, 26, 78), 48: (5, 75, 30, 92), 56: (5.5, 85, 35, 105), 64: (6, 95, 40, 115), 72: (6, 105, 45, 125), 80: (6, 115, 50, 140)}   # pitch, across flats, head height, washer
def _b(d): return BOLT[d] if d in BOLT else BOLT[min(BOLT, key=lambda k: abs(k - d))]
def _hex(af, h, cut_=True): p = CrossSection.circle(af / math.sqrt(3), 6); s = Manifold.extrude(p, h); return s ^ lathe([(0, 0), (af * .5, 0), (af * .585, h * .16), (af * .585, h * .84), (af * .5, h), (0, h)], 32) if cut_ else s
def _thread(d, l, z0): p = _b(d)[0]; k = max(2, int(min(40, l / p))); s = l / k; r, q = d / 2, d / 2 - .6 * min(p, s); o = [(0, z0)]; [o.extend([(q, z0 + i * s), (r, z0 + (i + .5) * s)]) for i in range(k)]; return lathe(o + [(q, z0 + l), (0, z0 + l)], 16 if d < 30 else 24)
@functools.lru_cache(None)
def washer(d): D = _b(d)[3]; return ring(D, d * 1.08, max(1, .16 * d), n=24 if d < 30 else 40)
@functools.lru_cache(None)
def nut(d): af = _b(d)[1]; h = .8 * d; return _hex(af, h) - cyl(d * .98, h + 2, 0, n=24).translate((0, 0, -1))
@functools.lru_cache(None)
def bolt(d, l): """hex bolt with its washer: washer on z=0, l below"""; w = max(1, .16 * d); return join(_hex(_b(d)[1], _b(d)[2]).translate((0, 0, w)), washer(d), cyl(d, l + w, d * .06, n=24).translate((0, 0, -l)))
@functools.lru_cache(None)
def socket_screw(d, l): h = d; return join(cyl(1.5 * d, h, n=24) - _hex(.8 * d, h, False).translate((0, 0, .45 * h)), cyl(d, l + 1, d * .06, n=20).translate((0, 0, -l)))
@functools.lru_cache(None)
def stud(d, below, above=None, nut_=True):
    """stud with nut and washer on z=0: `above` of thread stands out over the washer (1.9 d if left out), `below` in the joint"""
    a = 1.9 * d if above is None else above; w = max(1, .16 * d); o = [_thread(d, a, 0), cyl(d * .92, below, d * .05, n=24).translate((0, 0, -below + .5))]; return join(o + ([nut(d).translate((0, 0, w)), washer(d)] if nut_ else []))
def bolt_circle(n, pcd, z=0, start=0, down=False): """places for bolts on a flange face at height z; down=True: heads below, looking down"""; return [m @ (RX(180) if down else np.eye(4)) for m in polar(n, pcd / 2, z, start)]
@functools.lru_cache(None)
def eyebolt(d): return join(torus(d * 2.6, d * .8).rotate((90, 0, 0)).translate((0, 0, d * 2.0)), cyl(d * 1.9, d * .7), cyl(d, d * 1.6, n=16).translate((0, 0, -d * 1.6 + 1)))
@functools.lru_cache(None)
def lug(h, t, d): """welded lifting lug standing on z=0, plate in the x z plane"""; return (extrude(CrossSection.hull_points([(-h * .55, 0), (h * .55, 0)] + [(h * .36 * math.cos(a), h * .64 + h * .36 * math.sin(a)) for a in np.linspace(0, pi, 13)]) - circle(d).translate((0, h * .62)), t, t * .06).translate((0, 0, -t / 2))).rotate((90, 0, 0))
@functools.lru_cache(None)
def pipe_clamp(od, w=None, foot=None):
    """two-half clamp on a foot, for a pipe along z whose axis passes 0,0. The foot stands at x = -foot; two screws"""
    w = w or max(16, od * .35); t = max(4, od * .1); f = foot or od / 2 + 2.2 * t; b = ring(od + 2 * t, od, w, n=32); e = od / 2 + t; ear = [box(t * 1.6, e * .7, w * .96, t * .15).translate((s * t * 1.0, y * (e + e * .22), w / 2)) for s in (1, -1) for y in (1, -1)]; sc = mv(bolt(max(5, min(BOLT, key=lambda k: abs(k - od * .09))), t * 4), T(t * 1.8, e * 1.25, w / 2) @ RY(90)); return join(b, *ear, sc, sc.mirror((0, 1, 0)), box(f - od / 2, od * .5, w * .9, 1).translate((-(f + od / 2) / 2, 0, w / 2)), box(t, od * 1.5, w * 1.05, 1).translate((-f, 0, w / 2)) if f > 0 else b).translate((0, 0, -w / 2))
@functools.lru_cache(None)
def cable_tie(d): return join(torus(d + 3, 3, 24), box(6, 7, 6, 1).translate((d / 2 + 4, 0, 0)))
def pipe_flange(od, dn_pcd=None, n=8, t=None): """welding neck flange pair with its bolts, on a pipe along z, middle at z=0"""; t = t or max(14, od * .14); D = od * 1.75; p = dn_pcd or od * 1.42; d = min(BOLT, key=lambda k: abs(k - od * .13)); one = lathe([(od / 2, 1), (D / 2 - 1.5, 1), (D / 2, 2.5), (D / 2, t), (od * .66, t + 1), (od / 2 + 1, t + od * .22), (od / 2, t + od * .22)]); return join(one, one.mirror((0, 0, 1)), ring(p - d * 1.6, od, 3, 0).translate((0, 0, -1.5)), at_all(join(bolt(d, 2 * t + 3).translate((0, 0, t)), nut(d).translate((0, 0, -t - .8 * d))), polar(n, p / 2, start=180 / n)))
def elbow_fitting(d): """90 degree hose fitting: comes up z, leaves along x"""; return join(_hex(d * 1.7, d * .8), _hex(d * 1.7, d * .8).rotate((0, 90, 0)).translate((d * 1.1, 0, d * 1.7)), pipe([(0, 0, 0), (0, 0, d * 1.7), (d * 1.7, 0, d * 1.7)], d, r=d * .9))
def gland(d): """cable gland on z=0 for a cable of diameter d"""; return join(_hex(d * 1.7, d * .35), cyl(d * 1.45, d * .5, n=20).translate((0, 0, d * .3)), _hex(d * 1.55, d * .5).translate((0, 0, d * .7)), lathe([(d * .5, d), (d * .72, d), (d * .55, d * 1.6), (d * .5, d * 1.6)], 20))
def gear(m, z, b, internal=0, bore=0, c=None):
    """spur gear, face width b from z=0. internal: outside diameter of the ring that carries inside teeth"""
    k = -1 if internal else 1; pr, o = m * z / 2, []
    for i in range(z):
        t = 2 * pi / z; a = i * t
        for f, r in ((-.40, pr - 1.2 * m * k), (-.31, pr - .55 * m * k), (-.235, pr), (-.11, pr + 1.0 * m * k), (.11, pr + 1.0 * m * k), (.235, pr), (.31, pr - .55 * m * k), (.40, pr - 1.2 * m * k)): o.append((r * math.cos(a + f * t), r * math.sin(a + f * t)))
    g = CrossSection.non_zero(np.array(o)); s = circle(internal) - g if internal else (g - circle(bore) if bore else g); c = m * .12 if c is None else c; body = Manifold.extrude(s, b)
    if internal: return body
    return body ^ lathe([(0, 0), (pr + m - 2 * c, 0), (pr + m, c * 1.2), (pr + m, b - c * 1.2), (pr + m - 2 * c, b), (0, b)])
def ibeam(l, h, b, tf, tw, r=0): """rolled section along x, centred"""; p = CrossSection.batch_boolean([rect(b, tf).translate((0, h / 2 - tf / 2)), rect(b, tf).translate((0, -h / 2 + tf / 2)), rect(tw, h - tf)], _op('Add')); return Manifold.extrude(p, l).rotate((90, 0, 90)).translate((-l / 2, 0, 0))
def channel(l, h, b, t): p = rect(b, h) - rect(b, h - 2 * t).translate((t, 0)); return Manifold.extrude(p, l).rotate((90, 0, 90)).translate((-l / 2, 0, 0))
def angle(l, a, t): p = [(0, 0), (a, 0), (a, t), (t, t), (t, a), (0, a)]; return Manifold.extrude(poly(p), l).rotate((90, 0, 90)).translate((-l / 2, 0, 0))
def rhs(l, h, b, t): p = rect(b, h, t * 1.2) - rect(b - 2 * t, h - 2 * t, t * .4); return Manifold.extrude(p, l).rotate((90, 0, 90)).translate((-l / 2, 0, 0))
def beam_between(a, b, make, up=(0, 0, 1)): """place for a section that runs along x from a to b: returns (solid, place)"""; a, b = np.array(a, float), np.array(b, float); d = b - a; l = np.linalg.norm(d); x = d / l; u = np.array(up, float); u = u if abs(x @ u) < .98 else np.array([1., 0, 0]); y = np.cross(u, x); y /= np.linalg.norm(y); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), (a + b) / 2; return make(l), m
@functools.lru_cache(None)
def grating(x, y, h=30, p=34, t=3): """welded bar grating panel, top at z=0, centred; bearing bars along x"""; b = [Manifold.cube((x, t, h), True).translate((0, v, -h / 2)) for v in np.arange(-y / 2 + p / 2, y / 2, p)]; q = [Manifold.cube((5, y, 5), True).translate((v, 0, -3.5)) for v in np.arange(-x / 2 + 50, x / 2 - 20, 100)]; e = [Manifold.cube((x, t + 1, h), True).translate((0, s * (y / 2 - t / 2), -h / 2)) for s in (1, -1)] + [Manifold.cube((t + 1, y, h), True).translate((s * (x / 2 - t / 2), 0, -h / 2)) for s in (1, -1)]; return join(b, q, e)
def handrail(path, h=1100, d=42.4, step=1200, knee=True, toe=True):
    """railing along foot points: returns {'post': (solid, places), 'rail': solid, 'knee': solid, 'toe': solid, 'foot': (solid, places)}"""
    p = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = np.unique(np.r_[np.linspace(0, s[-1], max(2, int(math.ceil(s[-1] / step)) + 1)), s]); q = np.c_[[np.interp(at, s, p[:, i]) for i in range(3)]].T; o = {'post': (cyl(d, h, 0, n=16), [T(*x) for x in q]), 'rail': pipe(p + [0, 0, h], d, r=0 if len(p) > 6 else 80), 'foot': (join(plate(110, 110, 10, [(a, b, 14) for a in (-38, 38) for b in (-38, 38)], 8), *[bolt(12, 10).translate((a, b, 10)) for a in (-38, 38) for b in (-38, 38)]), [T(*x) for x in q])}
    if knee: o['knee'] = pipe(p + [0, 0, h * .52], d * .8, r=0 if len(p) > 6 else 60)
    if toe: o['toe'] = sweep([(0, -2.5), (100, -2.5), (100, 2.5), (0, 2.5)], p + [0, 0, 12], up=(0, 0, 1))
    return o
@functools.lru_cache(None)
def ladder(h, w=420, step=280): """ladder standing on z=0, climbing z, rungs along y, stiles 60 x 25"""; return join([rhs(h, 60, 25, 3).rotate((0, -90, 0)).translate((0, s * w / 2, h / 2)) for s in (1, -1)] + [cyl(28, w, 1, n=12).rotate((90, 0, 0)).translate((0, w / 2, z)) for z in np.arange(step / 2, h, step)])
@functools.lru_cache(None)
def cable_tray(l, w=300, h=60, t=2, ladder_=True):
    """tray along x, bottom at z=0"""
    side = [Manifold.cube((l, t, h), True).translate((0, s * w / 2, h / 2)) for s in (1, -1)] + [Manifold.cube((l, 12, t), True).translate((0, s * (w / 2 - 6), h - t / 2)) for s in (1, -1)]; r = [Manifold.cube((30, w, 14), True).translate((x, 0, 7)) for x in np.arange(-l / 2 + 60, l / 2, 250)] if ladder_ else [Manifold.cube((l, w, t), True).translate((0, 0, t / 2))]; return join(side, r)
def text(s, size, t=1.0, font=None, center=True):
    """raised letters lying on z=0, height `size`, thickness t"""
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    p = TextPath((0, 0), s, size=size * 1.36, prop=FontProperties(family=font or 'DejaVu Sans', weight='bold')).to_polygons(closed_only=True); c = CrossSection.even_odd([np.array(q[:-1]) for q in p if len(q) > 3]); x0, y0, x1, y1 = c.bounds(); return Manifold.extrude(c.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)) if center else c, t)
def data_plate(lines, w=160, h=90): """etched plate with rivets: returns [(name, solid, material)] lying on z=0"""; n = len(lines); k = h / (n + 1.2); return [('data_plate', join(plate(w, h, 1.5, r=4), *[cyl(6, 2.5, 1, n=12).translate((a * (w / 2 - 7), b * (h / 2 - 7), 0)) for a in (1, -1) for b in (1, -1)]), 'data_plate'), ('data_plate_text', join([text(l, k * .5, .4).translate((0, h / 2 - k * (i + 1.1), 1.4)) for i, l in enumerate(lines)]), 'plastic_black')]


# ------------------------------------------------------------------ the list of parts
class Asm:
    def __init__(self, name, frame=None, group=None):
        self.name, self.frame, self.group, self.parts, self._m = name, np.eye(4) if frame is None else np.asarray(frame, float), group, [], np.eye(4)
    def add(self, name, solid, mat, at=None, why='', how='', group=None, floats=False):
        """name: what a fitter would call it, lower case with underscores. at: place or places in this subsystem's frame. floats=True only for things that hang by design (a slung load, a boat)"""
        if not re.fullmatch(r'[a-z][a-z0-9_]*', name): raise ValueError(f'{self.name}: "{name}" is not a part name (lower case, underscores)')
        if mat not in MATERIALS: raise ValueError(f'{self.name}.{name}: no material "{mat}". There are: {", ".join(MATERIALS)}')
        if isinstance(solid, (list, tuple)): return [self.add(name, s, mat, at, why, how, group, floats) for s in solid][-1]
        if solid.is_empty() or solid.volume() <= 0: raise ValueError(f'{self.name}.{name}: empty solid')
        ats = [np.eye(4)] if at is None else [at] if isinstance(at, np.ndarray) and at.ndim == 2 else list(at)
        if not ats: return self
        self.parts.append(dict(name=name, solid=solid, mat=mat, at=[self._m @ a for a in ats], why=why, how=how, group=group or self.group or self.name, floats=floats)); return self
    def rail(self, path, mat='paint_yellow', prefix='rail', **k):
        o = handrail(path, **k); self.add(prefix + '_post', o['post'][0], mat, o['post'][1]); self.add(prefix + '_top', o['rail'], mat); self.add(prefix + '_foot', o['foot'][0], mat, o['foot'][1])
        for q in ('knee', 'toe'):
            if q in o: self.add(prefix + '_' + q, o[q], mat)
        return self
    def run(self, name, path, od, mat, r=None, clamp=None, wall=0, clamp_mat='galvanised', clamp_name=None):
        """a pipe or hose with a clamp every `clamp` mm: no pipe without a clamp"""
        p = np.asarray(path, float); p = bends(p, 3 * od if r is None else r) if r != 0 and len(p) > 2 else p; self.add(name, pipe(p, od, wall, r=0), mat); self.add(clamp_name or name + '_clamp', pipe_clamp(round(od, 1)), clamp_mat, stations(p, clamp or max(300, 12 * od))); return self
    class _In:
        def __init__(s, a, m): s.a, s.m = a, m
        def __enter__(s): s.old = s.a._m; s.a._m = s.old @ s.m; return s.a
        def __exit__(s, *e): s.a._m = s.old
    def inside(self, m): """with A.inside(T(...)): everything added in the block stands in that local frame"""; return Asm._In(self, np.asarray(m, float))
    def pieces(self): return sum(len(p['at']) for p in self.parts)
    def kinds(self): return len({p['name'] for p in self.parts})
