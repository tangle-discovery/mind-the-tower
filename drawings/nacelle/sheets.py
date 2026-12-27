#!/usr/bin/env python
"""Shop drawings of the nacelle, N-201 to N-206, each as SVG, PDF and DXF.   python sheets.py [201 202 ...]
Every size is read from cad/nacelle: layout.py for the numbers, and the turned profiles by running drive.py, gen.py and bed.py with
stand-ins for the solids, so a profile on a sheet is the profile in the CAD. Only tolerances, roughness and notes are chosen here.
Paper is in millimetres. The DXF holds the parts in real millimetres, 1:1, on the layers CUT, CENTRE, SECTION, DIM, TEXT.
Sizes that clash, and details nobody can make or reach, are worked out at run time and printed in red on the sheet they belong to."""
import sys, os, json, math, csv, types, tempfile, itertools, importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.font_manager import FontProperties, findfont, get_font
from shapely.geometry import Polygon as SP, LineString, MultiLineString, Point, box as sbox
from shapely.ops import unary_union
import shapely.affinity as aff
import layout as LY, core
import drive, gen, bed
L, S, q, v, rb, rg, RB, RG, D = LY.L, LY.S, LY.q, LY.v, LY.rb, LY.rg, LY.RB, LY.RG, core.D
B, E, Y, P = L.B, L.E, L.Y, L.P
FAM = ['DejaVu Sans Condensed', 'DejaVu Sans']
plt.rcParams.update({'font.family': FAM, 'svg.fonttype': 'path', 'svg.hashsalt': 'nacelle', 'lines.scale_dashes': False, 'pdf.fonttype': 42, 'path.simplify': False})
INK, RED, MINPT = '#111111', '#b3001b', 7.4


# ================================================================ the CAD source, run with stand-ins
class Ghost:
    """stands in for a solid: remembers the profile, the holes and the children, computes nothing"""
    def __init__(s, kind='', **k): s.__dict__.update(kind=kind, holes=[], args=(), kw={}); s.__dict__.update(k)
    def __call__(s, *a, **k): return Ghost('call', args=a, kw=k)
    def __getattr__(s, n):
        if n.startswith('__'): raise AttributeError(n)
        return Ghost('attr')
    def moved(s, *a): return s
    located = moved
    def seq(s): return s.__dict__.get('sq', [s])
    def _o(s, o): return s
    def _cut(s, o): s.__dict__.setdefault('cuts', []).append(o); return s
    def _add(s, o): s.__dict__.setdefault('adds', []).append(o); return s
    __and__ = __rmul__ = __radd__ = __rsub__ = _o; __add__ = __iadd__ = _add
    __sub__ = __isub__ = _cut
    def __mul__(s, o): return o if isinstance(o, Ghost) and ('pts' in o.__dict__ or o.kind == 'group') else Ghost('prod', sq=s.seq() + o.seq()) if isinstance(o, Ghost) else s
    def __len__(s): return 0
    def __iter__(s): return iter(())
    def __getitem__(s, i): return Ghost()


fl_ = lambda pts: [tuple(float(c) for c in p[:2]) for p in pts]
def g_rev(pts, r=None, *a, **k): return Ghost('rev', pts=fl_(pts), rad=dict(r or {}), volume=0.)
def g_holes(sh, u0, u1, pcd, d, n, phase=0.): sh.holes.append(types.SimpleNamespace(u0=u0, u1=u1, pcd=pcd, d=d, n=n)); return sh
def g_prism(poly, u0, u1, *a, **k): return Ghost('prism', pts=fl_(poly), rad={}, u0=u0, u1=u1, volume=0.)
def g_tube(pts, r, fin=None, n=0, m=None, *a, **k): g = m if isinstance(m, Ghost) else Ghost('tube'); g.__dict__.setdefault('tubes', []).append((np.array(pts, float), r)); return g
def g_box(*a): g = a[-1]; isinstance(g, Ghost) and g.__dict__.setdefault('boxes', []).append(a[:6]); return Ghost('box')
def g_kids(*a, children=(), **k): return Ghost('group', kids=[c for x in children for c in (x if isinstance(x, (list, tuple)) else [x]) if isinstance(c, Ghost)], volume=0.)


class Register:
    def __init__(s): s.p, s.meshes = {}, {}
    def part(s, id, name, shape=None, mesh=None, qty=1, **k): s.p[id] = types.SimpleNamespace(id=id, name=name, shape=shape, mesh=mesh, qty=qty, **{'material': '', 'process': '', 'held': '', 'located': '', 'access': '', **{a: b for a, b in k.items() if a != 'extras'}})
    def node(s, *a, **k): pass


def trace():
    R = Register(); names = 'Pos Rot Box Cylinder extrude loft Mesh lathe box_mesh tube_mesh mesh_of bolt_mesh fm_add xfm zlathe ball_ring Torus Face Wire wear_band oil_pool Location fillet Polygon Cone'.split()
    keep = {}
    for m in (drive, gen, bed):
        for n in names + ['Compound', 'rev', 'ring_holes', 'prism', 'prism_mesh', 'face_xz', 'revolve', 'bedplate_shape', 'caliper', 'pool_volume', 'orient']:
            if hasattr(m, n): keep[m, n] = getattr(m, n); setattr(m, n, Ghost())
        for n, f in (('Compound', g_kids), ('rev', g_rev), ('ring_holes', g_holes), ('prism', g_prism), ('prism_mesh', g_prism), ('face_xz', g_rev), ('revolve', lambda f, *a, **k: f), ('extrude', lambda f, *a, **k: f if isinstance(f, Ghost) and 'pts' in f.__dict__ else Ghost('call', args=(f, *a), kw=k)), ('bedplate_shape', lambda *a, **k: Ghost(volume=0.)),
                     ('tube_mesh', g_tube), ('box_mesh', g_box), ('caliper', lambda k: (Ghost(), Ghost())), ('pool_volume', lambda *a: 0.)):
            if hasattr(m, n): setattr(m, n, f)
    for m in (drive, gen, bed): m.build(R)
    for (m, n), f in keep.items(): setattr(m, n, f)
    return R.p


PT = trace()
def part(k):
    if k not in PT: raise SystemExit(f'drawings/nacelle: the CAD has no part called {k} any more; the sheet that shows it must be redrawn')
    return PT[k]


def bed_body():
    """the finished casting without bolt holes. Taken from build/ when it is there, otherwise built once and kept in the temporary folder, never written into the repository"""
    class Miss(Exception): pass
    def miss(*a, **k): raise Miss
    real, r0, tmp = bed.loft, bed.ROOT, Path(tempfile.gettempdir()) / 'nacelle_sheets'; tmp.mkdir(exist_ok=True)
    try:
        for root, cut in ((r0, miss), (tmp, miss), (tmp, real)):
            bed.ROOT, bed.loft = root, cut
            if cut is real: print('building the bedplate casting once, about a minute', flush=True)
            try: return bed.bedplate_shape()
            except Miss: pass
    finally: bed.loft, bed.ROOT = real, r0


def cut_plane(shape, pl):
    """section of a solid by a plane, as shapely polygons in the coordinates of that plane"""
    from build123d import section, GeomType
    o = []
    for f in section(shape, section_by=pl).faces():
        def ring(w):
            r = []
            for e in w.order_edges(): r += [pl.to_local_coords(p) for p in ([e @ 0] if e.geom_type == GeomType.LINE else [e @ t for t in np.linspace(0, 1, max(12, int(e.length / q(28))))[:-1]])]
            return [(p.X, p.Y) for p in r]
        o.append(SP(ring(f.outer_wire()), [ring(w) for w in f.inner_wires()]).buffer(0))
    return unary_union(o)


def cut_body(body, deg=0.):
    """section by the plane through the yaw axis at an angle: (distance from the axis, height)"""
    from build123d import Plane
    a = math.radians(deg); return cut_plane(body, Plane(origin=(0, 0, 0), x_dir=(math.cos(a), math.sin(a), 0), z_dir=(math.sin(a), -math.cos(a), 0)))


def room(cut, pts):
    """distance from bolt centres to the nearest iron in a cut; below zero when a centre lies in iron"""
    return min(-cut.boundary.distance(Point(p)) if cut.contains(Point(p)) else cut.distance(Point(p)) for p in pts)


# ================================================================ geometry helpers
def bulge_of(a, m, b):
    """bulge of the arc a-m-b for a DXF polyline"""
    a, m, b = map(np.asarray, (a, m, b)); c = np.linalg.norm(b - a); h = np.linalg.norm(m - (a + b) / 2); cr = (b[0] - a[0]) * (m[1] - a[1]) - (b[1] - a[1]) * (m[0] - a[0]); return 0. if c < 1e-9 else (-1 if cr > 0 else 1) * 2 * h / c


def arc_pts(a, m, b, n=10):
    a, m, b = (np.asarray(x, float) for x in (a, m, b)); d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
    if abs(d) < 1e-9: return [tuple(a), tuple(b)]
    s = lambda p: p @ p; c = np.array([(s(a) * (m[1] - b[1]) + s(m) * (b[1] - a[1]) + s(b) * (a[1] - m[1])) / d, (s(a) * (b[0] - m[0]) + s(m) * (a[0] - b[0]) + s(b) * (m[0] - a[0])) / d]); r = np.linalg.norm(a - c)
    t = lambda p: math.atan2(p[1] - c[1], p[0] - c[0]); t0, t1, t2 = t(a), t(m), t(b); w = lambda x: (x - t0) % (2 * math.pi); sw = w(t2) if w(t1) < w(t2) else w(t2) - 2 * math.pi
    return [(c[0] + r * math.cos(t0 + sw * i / n), c[1] + r * math.sin(t0 + sw * i / n)) for i in range(n + 1)]


class Out:
    """closed outline: vertices with bulges for the DXF, dense points for paper and booleans"""
    def __init__(s, pts, rad=None):
        s.vb, s.xy = [], []
        for g in core.path2d(pts, rad):
            if g[0] == 'L': s.vb.append((*g[1], 0.)); s.xy.append(tuple(g[1]))
            else: s.vb.append((*g[1], bulge_of(*g[1:]))); s.xy += arc_pts(*g[1:])[:-1]
        s.sp = SP(s.xy).buffer(0)


def out(k, kid=None):
    """outline of a traced part, or of one of its children"""
    s = part(k).shape if isinstance(k, str) else k; s = s if kid is None else s.kids[kid]
    return Out(s.pts, s.rad)


def bores(g):
    """round holes taken out of a traced solid: [(angle, station, radius from the shaft axis, hole radius, how many)]"""
    o = []
    for c in g.__dict__.get('cuts', []):
        c = c if isinstance(c, list) else [c]; t = [x.args for x in c[0].seq()] if isinstance(c[0], Ghost) else []
        if len(t) >= 3 and len(t[0]) == 3 and len(t[1]) == 3 and len(t[-1]) >= 2: o.append((t[0][0], t[1][0], t[1][2], t[-1][0], len(c)))
    return o


def cutout(g, wide=1e5):
    """section of a turned plate through the middle of its axial man holes"""
    p = out(g).sp
    for _, u, r, R_, n in bores(g): p = p.difference(sbox(-wide, r - R_, wide, r + R_))
    return p


def ellipse(cx, cy, r, n=72): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ================================================================ text measuring
_ft = {}
def tw(t, size, bold=False):
    k = (size, bold)
    if k not in _ft: f = get_font(findfont(FontProperties(family=FAM, weight='bold' if bold else 'normal'))); _ft[k] = f
    f = _ft[k]; f.set_size(size * 10, 72); f.set_text(t, 0.); return f.get_width_height()[0] / 640 / 72 * 25.4


def wrap(t, width, size, bold=False):
    o, line = [], ''
    for w in t.split():
        n = (line + ' ' + w).strip()
        if tw(n, size, bold) > width and line: o.append(line); line = w
        else: line = n
    return o + [line]


def num(x, n=1):
    """a size with no useless zeros"""
    s = f'{x:.{n}f}'; return s.rstrip('0').rstrip('.') if '.' in s else s
def dev(x): return '0' if abs(x) < 5e-4 else f'{x:+.3f}'.replace('-', '\u2212')


# ================================================================ hatches: angle in degrees, spacing in mm of paper. Neighbours get different ones
HA = {'a': (45, 3.0), 'b': (135, 3.0), 'c': (45, 1.5), 'd': (135, 1.5), 'e': (45, 2.1), 'f': (135, 2.1), 'g': (45, 1.0), 'h': (135, 1.0), 'i': (20, 1.8), 'j': (160, 1.8), 'v': (90, 1.1), 'z': (0, 1.1), 'x': (45, 1.8, 'x'), 'w': (60, 4.2), 'y': (120, 4.2)}


def hatch_lines(poly, code):
    """lines of a hatch clipped to a polygon in paper coordinates"""
    h = HA[code]; o = []
    for a in ([h[0], h[0] + 90] if len(h) > 2 else [h[0]]):
        t = math.radians(a); d, n = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); x0, y0, x1, y1 = poly.bounds; C = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); pn, pd = C @ n, C @ d
        k = np.arange(math.floor(pn.min() / h[1]), math.ceil(pn.max() / h[1]) + 1) * h[1]
        g = MultiLineString([[tuple(d * (pd.min() - 1) + n * c), tuple(d * (pd.max() + 1) + n * c)] for c in k]).intersection(poly)
        o += [list(x.coords) for x in getattr(g, 'geoms', [g]) if x.geom_type == 'LineString' and x.length > .25]
    return o


# ================================================================ the sheet
SIZES = {'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}
LS = {'solid': '-', 'centre': (0, (11, 2.2, 2.2, 2.2)), 'hidden': (0, (4.5, 2.5)), 'phantom': (0, (12, 2.2, 2.2, 2.2, 2.2, 2.2))}


class Sheet:
    def __init__(s, no, name, title, size='A1'):
        s.no, s.name, s.ttl, s.size = no, name, title, size; s.W, s.H = SIZES[size]; s.f = plt.figure(figsize=(s.W / 25.4, s.H / 25.4)); a = s.a = s.f.add_axes([0, 0, 1, 1]); a.set_xlim(0, s.W); a.set_ylim(0, s.H); a.axis('off'); a.set_aspect('equal')
        s.z = 10; s.pen, s.tri, s.ops, s.views, s.txt, s.segs, s.red = {}, {}, [], [], [], [], []
        w, h = s.W, s.H; s.ln([(10, 10), (w - 10, 10), (w - 10, h - 10), (10, h - 10), (10, 10)], 1.4)
        nx, ny = {'A3': (8, 6), 'A2': (12, 8), 'A1': (16, 12)}[size]
        for i in range(nx):
            x = 10 + (w - 20) * (i + .5) / nx
            for y in (7, h - 7): s.t(x, y, str(i + 1), MINPT, dxf=False)
            if i: [s.ln([(x - (w - 20) / nx / 2, y0), (x - (w - 20) / nx / 2, y1)], .5) for y0, y1 in ((5, 10), (h - 10, h - 5))]
        for i in range(ny):
            y = 10 + (h - 20) * (i + .5) / ny
            for x in (7, w - 7): s.t(x, y, 'ABCDEFGHIJKLMNOP'[i], MINPT, dxf=False)
            if i: [s.ln([(x0, y - (h - 20) / ny / 2), (x1, y - (h - 20) / ny / 2)], .5) for x0, x1 in ((5, 10), (w - 10, w - 5))]

    # ---- low level, paper coordinates
    def ln(s, p, lw=.5, ls='solid', c=INK, view=None, layer='TEXT', kind='line', dxf=True):
        s.pen.setdefault((lw, ls, c), []).append([tuple(map(float, x)) for x in p]); s.segs.append((kind, p))
        if dxf: s.ops.append((view, 'pl', [view.inv(x) for x in p] if view else list(p), layer, ls))
    def arrow(s, tip, d, c=INK, view=None, size=2.6, layer='DIM'):
        d = np.array(d, float); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]]); t = np.array(tip, float); p = [tuple(t), tuple(t - d * size + n * size * .17), tuple(t - d * size - n * size * .17)]; s.tri.setdefault(c, []).append(p); s.ops.append((view, 'solid', [view.inv(x) for x in p] if view else p, layer))
    def t(s, x, y, tx, size=8, ha='center', b=False, rot=0, c=INK, va='center', bg=False, view=None, layer='TEXT', dxf=True):
        if size < MINPT - 1e-6: print(f'  {s.no}: text too small: {tx}')
        k = dict(boxstyle='square,pad=0.08', fc='white', ec='none') if bg else None
        o = s.a.text(x, y, tx, fontsize=size, ha=ha, va='center_baseline' if va == 'center' and rot == 0 else va, rotation=rot, rotation_mode='anchor', color=c, fontweight='bold' if b else 'normal', zorder=3000, bbox=k); s.txt.append((o, tx, bg))
        if dxf: s.ops.append((view, 'tx', view.inv((x, y)) if view else (x, y), layer, tx, size * .3528 * .73, rot, ha))
        return tw(tx, size, b)
    def block(s, x, y, tx, width, size=8, lead=None, b=False, c=INK):
        """wrapped text, first line at y; returns the y after it"""
        lead = lead or size * .3528 * 1.42
        for l_ in wrap(tx, width, size, b): s.t(x, y, l_, size, 'left', b, c=c); y -= lead
        return y
    def notes(s, x, y, head, items, width, size=8, c=INK, start=1, gap=.9, mark=None):
        s.t(x, y, head, size + 1, 'left', True, c=c); y -= size * .3528 * 1.75
        for i, n in enumerate(items, start):
            if mark: s.flag(x + 2.2, y, i)
            else: s.t(x, y, f'{i}', size, 'left', True, c=c)
            y = s.block(x + 6.5, y, n, width - 6.5, size, c=c) - gap
        return y
    def flag(s, x, y, n, view=None):
        """red triangle with a number: an open point"""
        p = [(x - 2.9, y - 1.9), (x + 2.9, y - 1.9), (x, y + 3.1)]; s.a.add_patch(PathPatch(MP(p + [p[0]]), fc='white', ec=RED, lw=.9, zorder=2900)); s.ops.append((view, 'pl', [view.inv(a) if view else a for a in p + [p[0]]], 'TEXT', 'solid')); s.t(x, y - .35, str(n), MINPT, b=True, c=RED, view=view)
    def table(s, x, y, w, rows, size=8, head=1, rh=None, bold0=False, c=INK, align=None, title=None):
        """grid with its top left corner at x, y; the first rows are the head. Returns the y of the lower edge"""
        rh = rh or size * .3528 * 1.75
        if title: s.t(x, y + 2.6, title, size + 1, 'left', True, c=c)
        X = [x + sum(w[:i]) for i in range(len(w) + 1)]; y0 = y
        for j, r in enumerate(rows):
            cells = [wrap(str(cc), w[i] - 2.4, size, j < head) for i, cc in enumerate(r)]; n = max(map(len, cells)); h = rh + (n - 1) * size * .3528 * 1.3
            for i, cl in enumerate(cells):
                a = (align or 'l' * len(w))[i]; xx = X[i] + 1.3 if a == 'l' else X[i + 1] - 1.3 if a == 'r' else (X[i] + X[i + 1]) / 2
                for k_, l_ in enumerate(cl):
                    if tw(l_, size, j < head) > w[i] - 1.: print(f'  {s.no}: table cell too narrow: {l_}')
                    s.t(xx, y - rh / 2 - k_ * size * .3528 * 1.3, l_, size, {'l': 'left', 'r': 'right', 'c': 'center'}[a], j < head or (bold0 and i == 0), c=c)
            y -= h; s.ln([(X[0], y), (X[-1], y)], .7 if j == head - 1 else .35, c=c)
        s.ln([(X[0], y0), (X[-1], y0)], .8, c=c); [s.ln([(xx, y0), (xx, y)], .8 if i in (0, len(w)) else .35, c=c) for i, xx in enumerate(X)]; return y

    # ---- marks of ISO 1101 and roughness, drawn with lines so that no font is needed
    def sym(s, k, x, y, view=None):
        l_ = lambda *p: s.ln([(x + a, y + b) for a, b in p], .6, view=view, layer='DIM', kind='sym'); c_ = lambda r, cx=0, cy=0: l_(*[(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)])
        if k == 'circ': c_(1.5)
        elif k == 'cyl': c_(1.05); l_((-1.9, -1.6), (-.6, 1.7)); l_((.6, -1.7), (1.9, 1.6))
        elif k == 'coax': c_(1.6); c_(.75)
        elif k == 'flat': l_((-2, -1), (1, -1), (2, 1), (-1, 1), (-2, -1))
        elif k == 'par': l_((-1.2, -1.5), (.2, 1.5)); l_((.2, -1.5), (1.6, 1.5))
        elif k == 'perp': l_((-1.7, -1.4), (1.7, -1.4)); l_((0, -1.4), (0, 1.6))
        elif k == 'ang': l_((1.8, -1.3), (-1.7, -1.3), (1.4, 1.4))
        elif k in ('run', 'trun'):
            for dx in ((0,) if k == 'run' else (-.9, .9)): l_((-1.1 + dx, -1.6), (.8 + dx, 1.2)); s.arrow((x + 1.1 + dx, y + 1.65), (1.9, 2.8), view=view, size=1.7)
            if k == 'trun': l_((-2., -1.6), (-.2, -1.6))
        elif k == 'pos': c_(1.05); l_((-1.8, 0), (1.8, 0)); l_((0, -1.8), (0, 1.8))
        elif k == 'prof': l_(*[(1.7 * math.cos(t), -.8 + 1.9 * math.sin(t)) for t in np.linspace(0, math.pi, 13)], (1.7, -.8), (-1.7, -.8))
        elif k == 'line': l_(*[(1.7 * math.cos(t), -.8 + 1.9 * math.sin(t)) for t in np.linspace(0, math.pi, 13)])
    def gtol(s, x, y, cells, view=None, size=8, ha='left'):
        """feature control frame; first cell is a symbol name; returns the total width"""
        h = 5.6; ws = [6.4] + [max(5.6, tw(c, size) + 2.6) for c in cells[1:]]; W = sum(ws); x = x - W if ha == 'right' else x - W / 2 if ha == 'center' else x; X = x
        s.a.add_patch(Rectangle((x, y - h / 2), W, h, fc='white', ec='none', zorder=1150)); s.ln([(x, y - h / 2), (x + W, y - h / 2), (x + W, y + h / 2), (x, y + h / 2), (x, y - h / 2)], .7, view=view, layer='DIM', kind='frame')
        for i, (c, w) in enumerate(zip(cells, ws)):
            if i: s.ln([(x, y - h / 2), (x, y + h / 2)], .7, view=view, layer='DIM', kind='frame'); s.t(x + w / 2, y, c, size, view=view, layer='DIM')
            else: s.sym(c, x + w / 2, y, view)
            x += w
        return W
    def rough(s, x, y, ra, up=1, view=None, size=MINPT, note=''):
        """machined surface mark, foot at x, y; up=-1 hangs it below the surface"""
        g = up; P_ = lambda a, b: (x + a, y + g * b); s.ln([P_(-1.7, 2.9), P_(0, 0), P_(3.4, 5.8), P_(3.4 + tw(f'Ra {ra}{note}', size) + 2, 5.8)], .6, view=view, layer='DIM', kind='sym'); s.ln([P_(-1.7, 2.9), P_(1.7, 2.9)], .6, view=view, layer='DIM', kind='sym'); s.t(x + 4.6, y + g * 5.8 + (-1.9 if g > 0 else 1.9), f'Ra {ra}{note}', size, 'left', view=view, layer='DIM')
    def datum(s, foot, at, n, view=None):
        """datum letter in a box with the triangle standing on the surface at foot"""
        f, a = np.array(foot, float), np.array(at, float); d = (a - f) / np.linalg.norm(a - f); m = np.array([-d[1], d[0]]); tri = [tuple(f + m * 1.7), tuple(f - m * 1.7), tuple(f + d * 2.7)]; s.tri.setdefault(INK, []).append(tri); s.ops.append((view, 'solid', [view.inv(p) if view else p for p in tri], 'DIM')); e = a - d * (2.9 / max(abs(d))); s.ln([tuple(f + d * 2.7), tuple(e)], .5, view=view, layer='DIM', kind='lead')
        x, y = a; s.a.add_patch(Rectangle((x - 2.9, y - 2.9), 5.8, 5.8, fc='white', ec='none', zorder=1150)); s.ln([(x - 2.9, y - 2.9), (x + 2.9, y - 2.9), (x + 2.9, y + 2.9), (x - 2.9, y + 2.9), (x - 2.9, y - 2.9)], .7, view=view, layer='DIM', kind='frame'); s.t(x, y, n, 8.5, b=True, view=view, layer='DIM')

    def titleblock(s, material, process, mass, scale, finish, tol, w=190):
        x0, x1, y0 = s.W - 10 - w, s.W - 10, 10; hs = [9, 13, 9, 9, 13, 9]; Y_ = [y0]
        for h in hs: Y_.append(Y_[-1] + h)
        s.a.add_patch(Rectangle((x0, y0), w, Y_[-1] - y0, fc='white', ec='none', zorder=1100)); s.ln([(x0, y0), (x0, Y_[-1]), (x1, Y_[-1])], 1.2); [s.ln([(x0, y), (x1, y)], .5) for y in Y_[1:-1]]
        def cell(xa, xb, r, lab, val, size=8, bold=False):
            s.t(xa + 1.5, Y_[r + 1] - 2.3, lab, MINPT, 'left', c='#555555'); ls = wrap(val, xb - xa - 3, size, bold); y = Y_[r + 1] - (6.2 if len(ls) > 1 or hs[r] < 12 else 7.6)
            for l_ in ls: s.t(xa + 1.5, y, l_, size, 'left', bold); y -= size * .3528 * 1.35
            if xb < x1 - 1: s.ln([(xb, Y_[r]), (xb, Y_[r + 1])], .5)
            if len(ls) > (2 if hs[r] > 9 else 1): print(f'  {s.no}: title block cell too long: {val}')
        a, b, c = x0 + w * .30, x0 + w * .55, x0 + w * .78
        cell(x0, x0 + w * .74, 4, 'Title', s.ttl, 12, True); cell(x0 + w * .74, x1, 4, 'Drawing', s.no, 14, True)
        cell(x0, x0 + w * .60, 5, 'Machine', f"Offshore wind turbine, {D['rating']['rated_power_MW'] if 'rated_power_MW' in D['rating'] else D['dial']['rated_power_MW']:.0f} MW, rotor {D['geometry']['rotor_diameter_m']:.2f} m, direct drive"); cell(x0 + w * .60, x1, 5, 'Status', 'Design drawing, not released for manufacture')
        cell(x0, x1, 3, 'Material', material); cell(x0, x1, 2, 'Made by', process); cell(x0, x0 + w * .62, 1, 'General tolerances', tol); cell(x0 + w * .62, x1, 1, 'Surface where not marked', finish)
        cell(x0, x0 + w * .17, 0, 'Drawn by', 'Machinist'); cell(x0 + w * .17, x0 + w * .47, 0, 'Scale', scale); cell(x0 + w * .47, x0 + w * .74, 0, 'Mass', mass); cell(x0 + w * .74, x0 + w * .86, 0, 'Size', s.size)
        # first angle projection mark
        cx, cy = x1 - 13, Y_[0] + 4.5; s.ln([(cx - 9, cy - 1.6), (cx - 2, cy - 3), (cx - 2, cy + 3), (cx - 9, cy + 1.6), (cx - 9, cy - 1.6)], .6); [s.ln([(cx + 5 + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 30)], .6) for r in (1.6, 3)]
        s.t(x0, Y_[-1] + 2.6, 'All sizes in mm. Tolerances chosen by the designer unless a source is named.', 8, 'left', True); return Y_[-1]

    def save(s):
        a = s.a; z = 1200
        for (lw, ls, c), LL in s.pen.items():
            vv, cc = [], []
            for p in LL: vv += p; cc += [MP.MOVETO] + [MP.LINETO] * (len(p) - 1)
            a.add_patch(PathPatch(MP(vv, cc), fc='none', ec=c, lw=lw, ls=LS[ls], zorder=z, capstyle='butt', joinstyle='miter'))
        for c, LL in s.tri.items(): vv = [x for p in LL for x in (*p, p[0])]; a.add_patch(PathPatch(MP(vv, [MP.MOVETO, MP.LINETO, MP.LINETO, MP.CLOSEPOLY] * len(LL)), fc=c, ec='none', zorder=z + 1))
        s.lint(); base = HERE / f'{s.no}_{s.name}'
        s.f.savefig(f'{base}.svg', metadata={'Date': None, 'Creator': None, 'Title': f'{s.no} {s.ttl}'}); s.f.savefig(f'{base}.pdf', metadata={'CreationDate': None, 'Creator': None, 'Producer': None, 'Title': f'{s.no} {s.ttl}'}); plt.close(s.f); s.dxf(f'{base}.dxf')
        import re; g = Path(f'{base}.svg'); g.write_text(re.sub(r'd="[^"]*"', lambda m: re.sub(r'(\.\d\d)\d+', r'\1', m[0]), g.read_text()))       # two decimals are 0.004 mm of paper
        print(s.no, s.size, ' '.join(f'{e} {os.path.getsize(f"{base}.{e}") / 1e3:.0f} kB' for e in ('svg', 'pdf', 'dxf')), flush=True)

    def lint(s):
        """prints text that lies on text, text crossed by a line, and dimension lines that cross"""
        r = s.f.canvas.get_renderer(); k = 25.4 / s.f.dpi; bx = []
        for o, tx, bg in s.txt:
            b = o.get_window_extent(r) if not bg else None
            if bg: p = o.get_bbox_patch(); o.set_bbox(None); b = o.get_window_extent(r); o.set_bbox(dict(boxstyle='square,pad=0.08', fc='white', ec='none'))
            bx.append((sbox(b.x0 * k + .15, b.y0 * k + .35, b.x1 * k - .15, b.y1 * k - .35), tx, bg))
            if b.x0 * k < 4 or b.x1 * k > s.W - 4 or b.y0 * k < 4 or b.y1 * k > s.H - 4: print(f'  {s.no}: off the paper: {tx}')
        from shapely.strtree import STRtree
        T_ = STRtree([b for b, _, _ in bx]); n = 0
        for i, (b, tx, bg) in enumerate(bx):
            for j in T_.query(b):
                if j > i and b.intersection(bx[j][0]).area > .3: print(f'  {s.no}: text on text: "{tx}" / "{bx[j][1]}" at {b.centroid.x:.0f},{b.centroid.y:.0f}'); n += 1
        dm = [LineString(p) for kd, p in s.segs if kd == 'dim']
        for kd, p in s.segs:
            if kd == 'grid' or len(p) < 2: continue
            g = LineString(p)
            for j in T_.query(g):
                b, tx, bg = bx[j]
                if not bg and not (kd == 'flag' and tx.isdigit()) and g.intersection(b).length > .4: print(f'  {s.no}: {kd} through text "{tx}" at {b.centroid.x:.0f},{b.centroid.y:.0f}'); n += 1
        for a_, b_ in itertools.combinations(dm, 2):
            if a_.crosses(b_): p = a_.intersection(b_).centroid; print(f'  {s.no}: dimension lines cross at {p.x:.0f},{p.y:.0f}'); n += 1
        return n

    def dxf(s, path):
        """model space in real millimetres: the first view sits at its true coordinates, frame and notes are scaled round it"""
        import ezdxf
        d = ezdxf.new('R2010', setup=True); d.units = 4; m = d.modelspace(); K = 1 / min([w.k for w in s.views] or [1])
        for n, c in (('CUT', 7), ('CENTRE', 1), ('SECTION', 3), ('DIM', 4), ('TEXT', 2)): d.layers.add(n, color=c)
        for w in s.views: w.sh = np.array(w.pc()) * K - np.array(w.inv(w.pc()))
        o0 = s.views[0].sh.copy() if s.views else np.zeros(2); LT = {'solid': 'BYLAYER', 'centre': 'CENTER2', 'hidden': 'HIDDEN2', 'phantom': 'PHANTOM2'}
        d.header['$LTSCALE'] = K
        for op in s.ops:
            w, kind, g, lay = op[:4]; M = (lambda p, w=w: tuple(np.array(p) + w.sh - o0)) if w else (lambda p: tuple(np.array(p) * K - o0)); k = 1 / w.k if w else K
            if kind == 'pl': m.add_lwpolyline([M(p) for p in g], close=False, dxfattribs=dict(layer=lay, linetype=LT[op[4]]))
            elif kind == 'vb': m.add_lwpolyline([(*M(p[:2]), p[2]) for p in g], format='xyb', close=True, dxfattribs=dict(layer=lay))
            elif kind == 'ci': m.add_circle(M(g[0]), g[1], dxfattribs=dict(layer=lay, linetype=LT[op[4]]))
            elif kind == 'solid': m.add_solid([M(p) for p in g], dxfattribs=dict(layer=lay))
            elif kind == 'tx':
                tx = op[4].replace('\u00d8', '%%c').replace('\u00b1', '%%p').replace('\u00b0', '%%d').replace('\u2212', '-'); h = op[5] * k
                m.add_text(tx, height=h, rotation=op[6], dxfattribs=dict(layer=lay, style='OpenSans')).set_placement(M(g), align=getattr(ezdxf.enums.TextEntityAlignment, {'center': 'MIDDLE_CENTER', 'left': 'MIDDLE_LEFT', 'right': 'MIDDLE_RIGHT'}[op[7]]))
            elif kind == 'ha':
                h = HA[op[4]]; e = m.add_hatch(dxfattribs=dict(layer=lay)); e.set_pattern_fill('ANSI31' if len(h) < 3 else 'ANSI37', scale=h[1] * k / 3.175, angle=h[0] - 45)
                for pg in getattr(g, 'geoms', [g]): e.paths.add_polyline_path([M(p) for p in pg.exterior.coords[:-1]], is_closed=True, flags=1); [e.paths.add_polyline_path([M(p) for p in r.coords[:-1]], is_closed=True, flags=16) for r in pg.interiors]
        for h in ('$TDCREATE', '$TDUPDATE', '$TDUCREATE', '$TDUUPDATE'): d.header[h] = 0
        d.header['$FINGERPRINTGUID'] = d.header['$VERSIONGUID'] = '{00000000-0000-0000-0000-000000000000}'; d.saveas(path)


class View:
    """a piece of the drawing with its own scale. World coordinates in, paper out; every line is also kept in world coordinates for the DXF"""
    def __init__(s, sh, k, world, paper, clip=None, flip=False):
        s.s, s.k, s.w0, s.p0, s.clip, s.f = sh, k, np.array(world, float), np.array(paper, float), sbox(*clip) if clip else None, -1 if flip else 1; sh.views.append(s); s.bb = []
    def p(s, w): return (float(s.p0[0] + s.f * (w[0] - s.w0[0]) * s.k), float(s.p0[1] + (w[1] - s.w0[1]) * s.k))
    def inv(s, p): return (float(s.w0[0] + s.f * (p[0] - s.p0[0]) / s.k), float(s.w0[1] + (p[1] - s.p0[1]) / s.k))
    def pc(s): b = np.array(s.bb or [s.p0]); return tuple((b.min(0) + b.max(0)) / 2)
    def title(s, x, y, tx, sub=''): s.s.t(x, y, tx, 10, b=True, view=s); sub and s.s.t(x, y - 4.6, sub, 8, view=s)
    # ---- parts
    def shape(s, o, h=None, lw=.9, layer='CUT', fill='white', ls='solid', c=INK):
        """o is an Out or a shapely polygon"""
        S_ = s.s; sp = o.sp if isinstance(o, Out) else o; full = sp; sp = sp.intersection(s.clip) if s.clip else sp
        if sp.is_empty: return
        pp = lambda g: aff.affine_transform(g, [s.f * s.k, 0, 0, s.k, s.p0[0] - s.f * s.w0[0] * s.k, s.p0[1] - s.w0[1] * s.k]); S_.z += 1; geoms = [g for g in getattr(sp, 'geoms', [sp]) if g.geom_type == 'Polygon']
        for g in geoms:
            pg = pp(g); vv, cc = [], []; s.bb += [pg.bounds[:2], pg.bounds[2:]]
            for r in (pg.exterior, *pg.interiors): x = list(r.coords); vv += x; cc += [MP.MOVETO] + [MP.LINETO] * (len(x) - 2) + [MP.CLOSEPOLY]
            if fill: S_.a.add_patch(PathPatch(MP(vv, cc), fc=fill, ec='none', zorder=S_.z))
            if h:
                hl = hatch_lines(pg, h)
                if hl: S_.a.add_patch(PathPatch(MP([x for l_ in hl for x in l_], [y for l_ in hl for y in [MP.MOVETO] + [MP.LINETO] * (len(l_) - 1)]), fc='none', ec='#444444' if c == INK else c, lw=.3, zorder=S_.z))
                S_.ops.append((s, 'ha', g, 'SECTION', h))
        eg = full.boundary.intersection(s.clip.buffer(-1e-6)) if s.clip else full.boundary; eg = [list(x.coords) for x in getattr(eg, 'geoms', [eg]) if x.geom_type in ('LineString', 'LinearRing') and x.length > 0]
        vv = [s.p(x) for l_ in eg for x in l_]; cc = [y for l_ in eg for y in [MP.MOVETO] + [MP.LINETO] * (len(l_) - 1)]
        if vv: S_.a.add_patch(PathPatch(MP(vv, cc), fc='none', ec=c, lw=lw, ls=LS[ls], zorder=S_.z + .5, joinstyle='miter')); S_.segs += [('edge', [s.p(x) for x in l_]) for l_ in eg]
        if isinstance(o, Out) and not s.clip: S_.ops.append((s, 'vb', o.vb, layer))
        else: S_.ops += [(s, 'pl', l_, layer, ls) for l_ in eg]
    def line(s, pts, lw=.5, ls='solid', layer='CUT', c=INK, front=False):
        if s.clip:
            g = LineString(pts).intersection(s.clip); LL = [list(x.coords) for x in getattr(g, 'geoms', [g]) if x.geom_type == 'LineString']
        else: LL = [pts]
        for p in LL:
            if len(p) < 2: continue
            pp = [s.p(x) for x in p]; s.s.z += .01; s.s.a.add_patch(PathPatch(MP(pp), fc='none', ec=c, lw=lw, ls=LS[ls], zorder=1190 if front else s.s.z)); s.s.segs.append(('centre' if ls == 'centre' else 'edge', pp)); s.s.ops.append((s, 'pl', [tuple(x) for x in p], layer, ls)); s.bb += pp
    def axis(s, a, b): s.line([a, b], .45, 'centre', 'CENTRE', front=True)
    def circle(s, c, r, lw=.7, ls='solid', layer='CUT', fill=None, col=INK, n=90):
        pp = [s.p((c[0] + r * math.cos(t), c[1] + r * math.sin(t))) for t in np.linspace(0, 2 * math.pi, n)]; s.s.z += .01; s.s.a.add_patch(PathPatch(MP(pp), fc=fill or 'none', ec=col, lw=lw, ls=LS[ls], zorder=s.s.z)); s.s.ops.append((s, 'ci', (tuple(c), r), layer, ls)); s.bb += pp[::20]
        if r * s.k > 4: s.s.segs.append(('centre' if ls == 'centre' else 'edge', pp))
    def frame(s, letter=None):
        """border of a clipped detail"""
        x0, y0, x1, y1 = s.clip.bounds; a, b = s.p((x0, y0)), s.p((x1, y1)); s.s.ln([a, (b[0], a[1]), b, (a[0], b[1]), a], .4, 'phantom', view=s, layer='TEXT', kind='grid')
    # ---- dimensions: points in the world, position of the dimension line on paper
    def _txt(s, x, y, tx, rot=0, ha='center', size=8, bg=True): s.s.t(x, y, tx, size, ha, rot=rot, bg=bg, view=s, layer='DIM')
    def dh(s, a, b, y, tx=None, n=1, pre='', post='', side=None, size=8):
        """horizontal size between two world points, dimension line at paper height y; side puts the text outside when it is too narrow"""
        A, B_ = s.p(a), s.p(b); tx = tx or pre + num(abs(a[0] - b[0]), n) + post
        for p in (A, B_): g = 1 if y > p[1] else -1; s.s.ln([(p[0], p[1] + g * .9), (p[0], y + g * 1.4)], .3, view=s, layer='DIM', kind='ext')
        x0, x1 = sorted((A[0], B_[0])); wid = tw(tx, size); inside = x1 - x0 > 7
        if inside: s.s.ln([(x0, y), (x1, y)], .35, view=s, layer='DIM', kind='dim'); s.s.arrow((x0, y), (-1, 0), view=s); s.s.arrow((x1, y), (1, 0), view=s)
        else: s.s.ln([(x0 - 5, y), (x1 + 5, y)], .35, view=s, layer='DIM', kind='dim'); s.s.arrow((x0, y), (1, 0), view=s); s.s.arrow((x1, y), (-1, 0), view=s)
        if side == 'r' or (side is None and wid > x1 - x0 - 1): s.s.ln([(x1 + (0 if inside else 5), y), (x1 + 6, y)], .35, view=s, layer='DIM', kind='dimx'); s._txt(x1 + 6.8, y, tx, ha='left', size=size, bg=False)
        elif side == 'l': s.s.ln([(x0 - 6, y), (x0, y)], .35, view=s, layer='DIM', kind='dimx'); s._txt(x0 - 6.8, y, tx, ha='right', size=size, bg=False)
        else: s._txt((x0 + x1) / 2, y + 2.1, tx, size=size, bg=side == 'c')
    def dv(s, a, b, x, tx=None, n=1, pre='', post='', side=None, size=8, flat=False):
        """vertical size, dimension line at paper position x"""
        A, B_ = s.p(a), s.p(b); tx = tx or pre + num(abs(a[1] - b[1]), n) + post
        for p in (A, B_): g = 1 if x > p[0] else -1; s.s.ln([(p[0] + g * .9, p[1]), (x + g * 1.4, p[1])], .3, view=s, layer='DIM', kind='ext')
        y0, y1 = sorted((A[1], B_[1])); wid = tw(tx, size); inside = y1 - y0 > 7
        if inside: s.s.ln([(x, y0), (x, y1)], .35, view=s, layer='DIM', kind='dim'); s.s.arrow((x, y0), (0, -1), view=s); s.s.arrow((x, y1), (0, 1), view=s)
        else: s.s.ln([(x, y0 - 5), (x, y1 + 5)], .35, view=s, layer='DIM', kind='dim'); s.s.arrow((x, y0), (0, 1), view=s); s.s.arrow((x, y1), (0, -1), view=s)
        if side in ('u', 'd') or wid > y1 - y0 - 1:
            g = -1 if side == 'd' else 1; ye = (y1 if g > 0 else y0) + g * (0 if inside else 5)
            if flat: s._txt(x + 1.2, ye + g * 1.5, tx, ha='left', size=size, bg=False)
            else: s.s.ln([(x, ye), (x, ye + g * (wid + 1.5))], .35, view=s, layer='DIM', kind='dimx'); s._txt(x - 1.9, ye + g * (wid + 1.5) / 2, tx, rot=90, size=size, bg=False)
        else: s._txt(x - 1.9, (y0 + y1) / 2, tx, rot=90, size=size, bg=False)
    def da(s, a, b, tx=None, n=1, off=0, ext=3, side=1, size=8, at=.5):
        """size along the line a to b, arrows from outside when short; off moves the line sideways on paper"""
        A, B_ = np.array(s.p(a)), np.array(s.p(b)); d = B_ - A; l_ = np.linalg.norm(d); d /= l_; m = np.array([-d[1], d[0]]); tx = tx or num(math.dist(a, b), n)
        if off: [s.s.ln([tuple(p + m * math.copysign(.9, off)), tuple(p + m * (off + math.copysign(1.4, off)))], .3, view=s, layer='DIM', kind='ext') for p in (A, B_)]
        A, B_ = A + m * off, B_ + m * off; wid = tw(tx, size); ang = math.degrees(math.atan2(d[1], d[0])); fl = ang > 90 or ang <= -90; ang = ang - 180 if ang > 90 else ang + 180 if ang <= -90 else ang
        if l_ > 7 and l_ > wid + 1: s.s.ln([tuple(A), tuple(B_)], .35, view=s, layer='DIM', kind='dim'); s.s.arrow(A, -d, view=s); s.s.arrow(B_, d, view=s); c = A + (B_ - A) * at
        else: s.s.ln([tuple(A - d * 5), tuple(A)], .35, view=s, layer='DIM', kind='dim'); s.s.ln([tuple(B_), tuple(B_ + d * (5 + wid))], .35, view=s, layer='DIM', kind='dim'); s.s.arrow(A, d, view=s); s.s.arrow(B_, -d, view=s); c = B_ + d * (4.5 + wid / 2)
        u = np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))]); c = c + u * 1.6; s.s.t(c[0], c[1], tx, size, rot=ang, va='baseline', view=s, layer='DIM')
    def lead(s, w, at, tx, ha='left', size=8, dot=False, b=False, c=INK, width=None, bg=False):
        """leader from a world point to text at a paper point"""
        p = s.p(w); at = np.array(at, float); g = 1 if ha == 'left' else -1; s.s.ln([p, tuple(at), (at[0] + g * 3, at[1])], .4, view=s, layer='DIM', kind='lead', c=c)
        if dot: s.s.a.add_patch(PathPatch(MP(ellipse(*p, .55, 12)), fc=c, ec='none', zorder=1195))
        else: s.s.arrow(p, np.array(p) - at, view=s, c=c)
        ls = wrap(tx, width, size, b) if width else [tx]
        for i, l_ in enumerate(ls): s.s.t(at[0] + g * 3.8, at[1] - i * size * .3528 * 1.35, l_, size, ha, b, view=s, layer='DIM', c=c, bg=bg)
        return at[1] - len(ls) * size * .3528 * 1.35
    def balloon(s, w, at, n):
        p, a = np.array(s.p(w)), np.array(at, float); d = (a - p) / np.linalg.norm(a - p); s.s.ln([tuple(p), tuple(a - d * 3.4)], .4, view=s, layer='DIM', kind='lead'); s.s.a.add_patch(PathPatch(MP(ellipse(*p, .55, 12)), fc=INK, ec='none', zorder=1195)); s.s.a.add_patch(PathPatch(MP(ellipse(*a, 3.4, 40)), fc='white', ec=INK, lw=.6, zorder=2500)); s.s.ops.append((s, 'ci', (s.inv(a), 3.4 / s.k), 'TEXT', 'solid')); s.s.t(a[0], a[1], str(n), 8, b=True, view=s)
    def flag(s, w, at, n):
        p = s.p(w); a = np.array(at, float); s.s.ln([p, tuple(a)], .5, c=RED, view=s, layer='TEXT', kind='flag'); s.s.arrow(p, np.array(p) - a, c=RED, view=s, size=2.2); s.s.flag(*a, n, view=s)
    def ordinate(s, items, y, zero, up=1, size=8, gap=3.4):
        """running sizes from one face: items are (world point, sign); numbers stand upright at paper height y and are spread so that none overlap"""
        it = sorted(items, key=lambda w: s.p(w)[0]); xs = [s.p(w)[0] for w in it]; X = list(xs)
        for _ in range(400):
            mv = False
            for i in range(len(X) - 1):
                g = gap - (X[i + 1] - X[i])
                if g > 1e-3: X[i] -= g / 2; X[i + 1] += g / 2; mv = True
            if not mv: break
        for w, x, X_ in zip(it, xs, X):
            tx = num(abs(w[0] - zero), 1); py = s.p(w)[1]; s.s.ln([(x, py + up * .9), (x, y - up * 5), (X_, y - up * 1.5), (X_, y)], .3, view=s, layer='DIM', kind='ext'); s.s.t(X_, y + up * .8, tx, size, 'left' if up > 0 else 'right', rot=90, view=s, layer='DIM', va='center')


# ================================================================ numbers worked out from the layout
sf = S / (rb('scale') if 'scale' in RB else 1); SF2 = sf ** 2              # the bearing file keeps forces at its own scale
sc = lambda n: 1 / (n * S)                                                    # a sheet keeps its shape when the machine is scaled, so the drawing scale moves with it
def st(n): return f'1:{num(n * S, 2)}' if n * S >= 1 else f'{num(1 / (n * S), 2)}:1'
PITCH = {6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5, 24: 3, 30: 3.5, 36: 4, 42: 4.5, 48: 5, 56: 5.5, 64: 6, 72: 6, 80: 6, 90: 6, 100: 6}
AF = {6: 10, 8: 13, 10: 16, 12: 18, 16: 24, 20: 30, 24: 36, 30: 46, 36: 55, 42: 65, 48: 75, 56: 85, 64: 95, 72: 105, 80: 115, 90: 130, 100: 145}
def As(d): return math.pi / 4 * (d - .9382 * PITCH[d]) ** 2


def tensioner(d):
    """outside of a hydraulic tensioner, by the rule in cad/support/layout.py (1500 bar, one ring piston)"""
    try:
        sp = importlib.util.spec_from_file_location('support_layout', ROOT / 'cad/support/layout.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.bolt(d)['tool_od']
    except Exception: need = 1.1 * .7 * 900 * As(d) / 150; return 5 * math.ceil((math.sqrt(need * 4 / math.pi + (1.45 * d) ** 2) + .34 * d) / 5)


def iso(d):
    """ISO 286-1 formulas for sizes above 500 mm, in mm: standard tolerances IT5 to IT7 and the deviations g and s. The standard ends at 3150 mm"""
    i = (.004 * d + 2.1) / 1e3; return types.SimpleNamespace(i=i, IT5=7 * i, IT6=10 * i, IT7=16 * i, IT8=25 * i, IT9=40 * i, g=2.5 * d ** .34 / 1e3, s=16 * i + .4 * d / 1e3)


def r5(x): return max(.005, round(x / .005) * .005)
def fits():
    f = types.SimpleNamespace(); o, i = iso(B.od), iso(B.bore); f.o, f.i = o, i
    f.cupring = (0., -.150 * S); f.conering = (0., -.120 * S)                 # ring limits as written in analysis/nacelle/bearings/results.json
    f.S7 = (-o.s, -o.s - o.IT7); f.g6 = (-i.g, -i.g - i.IT6); f.h6 = (0., -i.IT6)
    f.lo, f.hi = f.cupring[1] - f.S7[0], f.cupring[0] - f.S7[1]                 # interference = ring minus bore
    f.file = (rb('mb1_outer_interference_min_mm') * sf, rb('mb1_outer_interference_max_mm') * sf); f.need = rb('mb1_outer_interference_needed_mm') * sf
    f.k1 = (f.conering[1] - f.g6[0], f.conering[0] - f.g6[1]); f.k2 = (f.conering[1] - f.h6[0], f.conering[0] - f.h6[1]); f.heat = max(rb('mb1_outer_fit_heat_shaft_by_K'), (f.hi + .5 * S) / (B.od * 11.5e-6))
    return f


def clamp():
    c = types.SimpleNamespace(); h = part('nose').shape.holes[-1]; c.n, c.d, c.pcd = h.n, int(round(h.d)), h.pcd; c.F = rb('clamp_ring_force_N') * SF2; c.pre = rb('preload_axial_N') * SF2; c.sq = rb('preload_squeeze_total_axial_mm') * sf; c.ext = rb('mb1_axial_load_extreme_N') * SF2
    c.pull = .7 * 940 * As(c.d); c.left = .8 * c.pull; c.each = c.F / c.n
    sp = part('cone_spacer').shape.pts; r0, r1 = min(p[1] for p in sp), max(p[1] for p in sp); c.Ls = max(p[0] for p in sp) - min(p[0] for p in sp); c.A = math.pi * (r1 ** 2 - r0 ** 2); c.short = (c.F - c.pre) * c.Ls / c.A / 206e3; c.sig = (c.F - c.pre) / c.A
    # the ring rolls: studs inside, cone face outside. Elastic ring under a uniform twisting moment, then the inner edge lands on the nose
    cr = part('clamp_ring').shape.pts; ri, ro = min(p[1] for p in cr), max(p[1] for p in cr); us = sorted({round(p[0], 3) for p in cr}); h_ = us[-2] - us[0]; b = ro - ri; rc = L.r_seat_i + q(3); R = (ri + ro) / 2; c.gap = (L.u_nose - L.u_k1[0]) - (us[-1] - us[-2]); rs_ = c.pcd / 2
    c.arm, c.h, c.b = rc - rs_, h_, b; W = b * h_ ** 2 / 6; I = b * h_ ** 3 / 12; c.sigma = c.F * c.arm / (2 * math.pi) / W; th = c.gap / (rc - ri); Mt = th * 206e3 * I / R; c.F_touch = Mt * 2 * math.pi / c.arm if c.arm > 0 else 9e9
    Mp = min(Mt, 335 * b * h_ ** 2 / 4); c.on_cone = min(c.F, (2 * math.pi * Mp + c.F * (rs_ - ri)) / (rc - ri)); c.h_need = math.sqrt(6 * c.F * c.arm / (2 * math.pi) / 235 / b) if c.arm > 0 else 0
    return c


def roller_poly(u0, sg, what='roller'):
    ca, sa = math.cos(B.al), math.sin(B.al)
    if what == 'roller': pts = part('mb1_roller').shape.pts; pts = [*pts, *[(x, -r) for x, r in pts[::-1]]]
    else: xe = B.L / 2 + q(24); pts = [(-xe, -q(36)), (xe, -q(36)), (xe, q(40)), (-xe, q(40))]
    return SP([(u0 + sg * (x * ca - y * sa), B.pcd / 2 + x * sa + y * ca) for x, y in pts]).buffer(0)


def clashes():
    """parts of the bearing section that lie in one another: [(name a, name b, polygon)]"""
    nm = {'main_shaft': 'shaft', 'nose': 'nose', 'mb1_cup': 'cup 1', 'mb1_cone': 'cone 1', 'mb2_cup': 'cup 2', 'mb2_cone': 'cone 2', 'cone_spacer': 'spacer', 'clamp_ring': 'clamp ring', 'front_cover': 'front cover', 'front_retainer': 'front retaining ring', 'rear_retainer': 'rear retainer', 'rear_seal_1': 'rear seal', 'rear_seal_2': 'rear seal'}
    pl = {k: out(k).sp for k in nm}; pl['r1'], pl['r2'], pl['c1'], pl['c2'] = roller_poly(B.u1, -1), roller_poly(B.u2, 1), roller_poly(B.u1, -1, 'cage'), roller_poly(B.u2, 1, 'cage'); nm |= dict(r1='rollers of row 1', r2='rollers of row 2', c1='cage of row 1', c2='cage of row 2'); o = []
    for a, b in itertools.combinations(pl, 2):
        if {a, b} in ({'r1', 'c1'}, {'r2', 'c2'}): continue
        i = pl[a].intersection(pl[b]); i = unary_union([x for x in getattr(i, 'geoms', [i]) if x.geom_type == 'Polygon'])
        if i.area > 30 * S ** 2 and min(i.bounds[2] - i.bounds[0], i.bounds[3] - i.bounds[1]) > 1.5 * S and not i.buffer(-.6 * S).is_empty: o.append((nm[a], nm[b], i))
    return o


# ================================================================ N-201
def bolt_side(vw, u_face, r, d, sg, l_in, nut=True, lw=.6):
    """a stud seen from the side, axis along u: sg is the way the nut side points from its face"""
    nh, af = .8 * d, AF[d] * 1.1547; a, b = sorted((u_face - sg * l_in, u_face + sg * 1.15 * d)); vw.shape(sbox(a, r - d / 2, b, r + d / 2), None, lw)
    if nut: a, b = sorted((u_face, u_face + sg * nh)); vw.shape(sbox(a, r - af / 2, b, r + af / 2), None, lw); [vw.line([(a, r + g * af / 4), (b, r + g * af / 4)], .4) for g in (-1, 1)]
    e = sorted((u_face - sg * l_in, u_face + sg * 1.15 * d)); vw.axis((e[0] - d * .3, r), (e[1] + d * .3, r))


HB = dict(main_shaft='a', mb1_cup='d', mb2_cup='d', nose='b', mb1_cone='c', mb2_cone='c', cone_spacer='h', clamp_ring='e', front_cover='f', front_retainer='g', rear_retainer='f')
def bearing_parts(vw, lw=.8, skip=()):
    """the turned parts of the bearing section, hatched so that neighbours differ"""
    for k in ('nose', 'main_shaft', 'cone_spacer', 'mb1_cup', 'mb2_cup', 'mb1_cone', 'mb2_cone', 'clamp_ring', 'front_cover', 'front_retainer', 'rear_retainer'):
        if k not in skip: vw.shape(out(k), HB[k], lw)
    for k in ('front_seal_1', 'front_seal_2', 'rear_seal_1', 'rear_seal_2'):
        if k not in skip: vw.shape(out(k), None, .7, fill='#333333')


def cage():
    """the traced cage segment: the two side rails at mid length (y, z), half length, end bar (x0, x1, z0, z1)"""
    sh = part('mb1_cage').shape; rails = []
    for k in sh.kids[:2]: A_, B_ = (np.array([[p.Y, p.Z] for p in w.args[0].args[0]]) for w in k.args[0]); rails.append([tuple(p) for p in (A_ + B_) / 2])
    xe = max(p.X for p in sh.kids[0].args[0][1].args[0].args[0]); bx = max((b for b in part('mb1_cage').mesh.boxes if b[1] - b[0] > q(5) and abs(b[1] - xe) < 1e-3), key=lambda b: b[5] - b[4]); return rails, xe, (bx[0], bx[1], bx[4], bx[5])


def dia_dim(vw, w, x, tx, l_=0):
    """diameter from the section: arrow on the surface, line running towards the shaft axis"""
    a = vw.p(w); s = vw.s; g = math.copysign(1, x - a[0]) if abs(x - a[0]) > .5 else 0; g and s.ln([(a[0] + g * .9, a[1]), (x + g * 1.4, a[1])], .3, view=vw, layer='DIM', kind='ext'); l_ = max(l_, tw(tx, 8) + 5); s.ln([(x, a[1]), (x, a[1] - l_)], .35, view=vw, layer='DIM', kind='dim'); s.arrow((x, a[1]), (0, 1), view=vw); vw._txt(x - 1.9, a[1] - 2.5 - (l_ - 2.5) / 2, tx, rot=90, bg=False)


def rmass(k, rho=7850., kid=None):
    """mass in kg of a turned part from its profile, bolt holes taken off"""
    o = out(k, kid); g = part(k).shape if kid is None else part(k).shape.kids[kid]; V = 2 * math.pi * o.sp.area * o.sp.centroid.y - sum(h.n * math.pi / 4 * h.d ** 2 * o.sp.intersection(sbox(h.u0, h.pcd / 2 - .5, h.u1, h.pcd / 2 + .5)).area for h in g.holes); return V * 1e-9 * rho


def n201():
    f, c, cl = fits(), clamp(), clashes(); s = Sheet('N-201', 'main_bearing', 'Main bearing arrangement, shaft and nose', 'A1')
    M = View(s, sc(5), (q(-8140), q(1200)), (75, 300)); px = lambda u: M.p((u, 0))[0]; py = lambda r: M.p((0, r))[1]
    ub, sh, no = L.u_bed, part('main_shaft').shape, part('nose').shape; fi = q(v('nose_flange_id')) / 2; nob = L.r_seat_i; cone_f = L.u_k2[1]
    # ---- neighbours in thin lines: bedplate flange and stator frame
    ctx = lambda pts: M.line(pts, .4, 'phantom', 'SECTION'); ut = ub - q(330); ctx([(ub + P.t_fl, fi), (ub, fi), (ub, E.r_sfl), (ub + P.t_fl, E.r_sfl), (ub + P.t_fl, fi)]); ctx([(ut, E.r_tube), (ub, E.r_tube)]); ctx([(ub, E.r_sfl), (ub - E.t_sfl, E.r_sfl), (ub - E.t_sfl, E.r_tube + E.t_tube), (ut, E.r_tube + E.t_tube)])
    bearing_parts(M); rails, xe, bar = cage()
    for u0, sg in ((B.u1, -1), (B.u2, 1)): M.shape(roller_poly(u0, sg, 'cage'), None, .4, layer='SECTION'); M.shape(roller_poly(u0, sg), None, .9); e = np.array([sg * math.cos(B.al), math.sin(B.al)]) * B.L * .62; c0 = np.array([u0, B.pcd / 2]); M.axis(c0 - e, c0 + e)
    # ---- bolts
    h1, h2 = sh.holes[:2]; hole = lambda a, b, r, d: (M.shape(sbox(a, r - d / 2, b, r + d / 2), None, .6), M.axis((a - q(22), r), (b + q(22), r)))
    hole(L.u_hub, h1.u1, h1.pcd / 2, h1.d); hole(L.u_hub, L.u_shfl2, h2.pcd / 2, h2.d); us = L.u_k1[0] - L.clamp_t
    bolt_side(M, us, c.pcd / 2, c.d, -1, L.clamp_t + (L.u_nose - L.u_k1[0]) + 1.8 * c.d)
    for h in no.holes[:2]: bolt_side(M, ub + P.t_fl, h.pcd / 2, int(h.d), 1, P.t_fl + L.t_nfl - q(22))
    rr, fc = part('rear_retainer').shape.holes[0], part('front_cover').shape.holes[0]; hole(L.u_sh_end - q(75), max(p[0] for p in part('rear_retainer').shape.pts), rr.pcd / 2, rr.d); hole(us, fc.u1, fc.pcd / 2, fc.d)
    for a, b, g in cl: M.shape(g, 'x', .9, layer='TEXT', fill='#ffd9de', c=RED)
    # ---- oil: jets and the way out
    jets = part('oil_jets').mesh.tubes; ju = jets[0][0][0][0]; feed = part('oil_feed').mesh.tubes
    s.ln([(px(ju), py(nob - q(70))), (px(ju), py(nob + q(120)))], .9, 'hidden', view=M); s.arrow((px(ju), py(nob + q(150))), (0, 1), view=M, size=4)
    for u0, sg in ((B.u1, -1), (B.u2, 1)):
        for g in (0, 1): a = np.array(M.p((u0 - sg * q(330), B.pcd / 2 + q(40 + 70 * g)))); b = np.array(M.p((u0 - sg * q(205), B.pcd / 2 + q(10 + 70 * g)))); s.ln([tuple(a), tuple(b)], .5, view=M); s.arrow(b, b - a, view=M, size=3)
    M.lead((ju, nob + q(110)), (px(ju) + 6, py(nob + q(200))), f"Oil in: {len(jets)} jets, {rb('oil_flow_l_min') * SF2:.0f} l/min in all", b=True); s.t(px(ju) + 9.8, py(nob + q(200)) - 4, 'PAO, ISO VG 320, about 45 \u00b0C', 8, 'left', view=M, layer='DIM')
    # ---- running sizes
    top = lambda u: L.r_shfl if u <= L.u_shfl2 + 1 else L.r_sh; M.ordinate([((u, top(u)),) [0] for u in sorted({round(p[0], 2) for p in sh.pts})], 556, L.u_hub); s.t(26, 565, 'Shaft stations,', 8, 'left'); s.t(26, 561, 'from the hub face', 8, 'left')
    M.ordinate([(u, L.r_nose_i if u < ub - L.t_nfl - q(150) else no.pts[2][1]) for u in sorted({round(p[0], 2) for p in no.pts})], 288, ub, -1); s.t(26, 284, 'Nose stations, from', 8, 'left'); s.t(26, 280, 'the bedplate face', 8, 'left')
    # ---- diameters
    d_ = lambda r: '\u00d8' + num(2 * r)
    dia_dim(M, (L.u_hub, L.r_shfl), 44, d_(L.r_shfl)); dia_dim(M, (L.u_hub, h2.pcd / 2), 52, f'{d_(h2.pcd / 2)}, {h2.n} holes \u00d8{num(h2.d)}'); dia_dim(M, (L.u_hub, h1.pcd / 2), 60, f'{d_(h1.pcd / 2)}, {h1.n} x M{h1.d:.0f}, {h1.u1 - L.u_hub:.0f} deep'); dia_dim(M, (L.u_hub, sh.pts[0][1]), 68, f'{d_(sh.pts[0][1])} +0.5 0')
    dia_dim(M, (us, c.pcd / 2), 60, f'{d_(c.pcd / 2)}, {c.n} x M{c.d}'); dia_dim(M, (us, L.r_seat_i + q(70)), 36, f'{d_(max(p[1] for p in part("clamp_ring").shape.pts))} h8'); 
    dia_dim(M, (ub, L.r_nfl), 765, d_(L.r_nfl)); n2, n1 = no.holes[1], no.holes[0]; dia_dim(M, (ub + P.t_fl, n2.pcd / 2), 757, f'{d_(n2.pcd / 2)}, {n2.n} x M{n2.d:.0f}, {ub - n2.u0:.0f} deep'); dia_dim(M, (ub + P.t_fl, n1.pcd / 2), 757, f'{d_(n1.pcd / 2)}, {n1.n} x M{n1.d:.0f}'); dia_dim(M, (ub, no.pts[2][1]), 690, d_(no.pts[2][1]))
    im = min(p[1] for p in sh.pts); dia_dim(M, (-q(6240), im), px(-q(6240)), d_(im)); dia_dim(M, (-q(6180), L.r_sh), px(-q(6180)), d_(L.r_sh), 20)
    a, b = M.p((-q(6000), L.r_nose_i)), M.p((-q(6000), nob)); dia_dim(M, (-q(6000), L.r_nose_i), px(-q(6000)), d_(L.r_nose_i), 14)
    M.lead((cone_f, L.r_shoulder), (px(cone_f) + 7, py(L.r_shoulder) + 30), d_(L.r_shoulder), ha='left')
    # ---- seats, form and place
    w1, w2 = (L.u_c1[0] + .62 * (L.u_c1[1] - L.u_c1[0]), L.r_seat_o), (sum(L.u_c2) / 2, L.r_seat_o); t1, t2, t3 = r5(f.o.IT5 / 2), r5(f.o.IT5 / 2 * 1.3), r5(f.o.IT6); n1_, n2_, n3 = r5(f.i.IT5 / 2), r5(f.i.IT5 / 2 * 1.3), r5(f.i.IT6); face = max(.01, round(c.sq / 4, 2)); kd = dict(view=M, layer='DIM')
    def seat(w, at, x, yb, head, frames, let=None):
        """leader from a seat to a small block: size, form frames, roughness and the datum letter"""
        s.ln([M.p(w), at], .4, kind='lead', **kd); s.arrow(M.p(w), np.array(M.p(w)) - at, view=M); s.t(x, yb + 9.4, head, 8, 'left', True, **kd); wd = 0
        for fr in frames: wd += s.gtol(x + wd, yb + 2.6, fr, M)
        s.rough(x + wd + 4, yb - .2, '1.6', view=M)
        if let: s.a.add_patch(Rectangle((x + wd + 19, yb - .2), 5.6, 5.6, fc='white', ec=INK, lw=.7, zorder=1180)); s.t(x + wd + 21.8, yb + 2.6, let, 8.5, b=True, view=M)
    yb = py(L.r_sh) + 7; x1 = px(L.u_c1[1]) + 6; seat(w1, (x1, yb + 2.6), x1, yb, f'Seat of cup 1  \u00d8{num(B.od)} {dev(f.S7[0])} / {dev(f.S7[1])}', [['circ', f'{t1:.3f}'], ['cyl', f'{t2:.3f}']], 'D'); x2 = px(L.u_c2[0]) - 92; seat(w2, (x2 + 84.5, yb + 2.6), x2, yb, f'Seat of cup 2  \u00d8{num(B.od)} {dev(f.S7[0])} / {dev(f.S7[1])}', [['circ', f'{t1:.3f}'], ['cyl', f'{t2:.3f}'], ['coax', f'\u00d8{t3:.3f}', 'D']], 'E')
    ya = py(nob + q(130)); k1 = (L.u_k1[1] - q(12), nob); k2 = (L.u_k2[0] + q(12), nob); seat(k1, (x1 - 2, ya + 2.6), x1 - 2, ya, f'Seat of cone 1  \u00d8{num(B.bore)} {dev(f.g6[0])} / {dev(f.g6[1])}', [['circ', f'{n1_:.3f}'], ['cyl', f'{n2_:.3f}']], 'A'); x3 = px(L.u_k2[0]) - 100; seat(k2, (x3 + 84.5, ya + 2.6), x3, ya, f'Seat of cone 2  \u00d8{num(B.bore)} {dev(f.h6[0])} / {dev(f.h6[1])}', [['circ', f'{n1_:.3f}'], ['cyl', f'{n2_:.3f}'], ['coax', f'\u00d8{n3:.3f}', 'A']], 'B')
    # shoulders and end faces: run-out to both seats
    M.lead((L.u_c1[1], B.od / 2 - q(25)), (px(L.u_c1[1]) + 14, py(B.od / 2 - q(80))), 'both shoulders'); s.gtol(px(L.u_c1[1]) + 41, py(B.od / 2 - q(80)), ['run', f'{face:.2f}', 'D-E'], M)
    s.ln([M.p((L.u_hub, q(2350))), (px(L.u_hub) - 4, py(q(2350))), (px(L.u_hub) - 4, 543.2)], .4, kind='lead', **kd); s.arrow(M.p((L.u_hub, q(2350))), (1, 0), view=M); s.gtol(px(L.u_hub) - 1, 546, ['run', f'{r5(.1 * S):.2f}', 'D-E'], M, ha='right'); s.rough(px(L.u_hub) - 41, 543.4, '3.2', view=M)
    # ---- contact angle on row 2
    e = np.array([math.cos(B.al), math.sin(B.al)]); nn = np.array([-math.sin(math.radians(rb('mb1_contact_angle_deg'))), math.cos(math.radians(rb('mb1_contact_angle_deg')))]); c0 = np.array([B.u2, B.pcd / 2]); pa, pb = c0 + nn * q(74), c0 - nn * q(74); M.line([pa, pb], .5, 'centre', 'CENTRE', front=True); M.line([c0, c0 + np.array([0, q(74)])], .4, front=True, layer='DIM'); ar = [tuple(c0 + q(58) * np.array([-math.sin(t), math.cos(t)])) for t in np.linspace(0, math.radians(rb('mb1_contact_angle_deg')), 12)]; s.ln([M.p(p) for p in ar], .4, kind='sym', **kd); s.t(M.p(c0)[0] + 5, M.p(c0)[1] + 6.5, f"{num(rb('mb1_contact_angle_deg'))}\u00b0", 8, bg=True, **kd)
    M.dh((L.u_k1[1], nob + q(38)), (L.u_k2[0], nob + q(38)), py(max(p[1] for p in part('cone_spacer').shape.pts)) + 5, f'Spacer {num(c.Ls)}, ground to the rule on this sheet', side='m')
    # ================ detail A: big roller end, guide rib, cage pocket of row 1
    R0 = lambda x, z: (B.u1 - (x * math.cos(B.al) - z * math.sin(B.al)), B.pcd / 2 + x * math.sin(B.al) + z * math.cos(B.al)); loc = lambda P_: [R0(x, z) for x, z in P_]; xb = B.L / 2; wc = R0(xb - q(6), -q(4)); wa = (wc[0] - q(74 * 1.25), wc[1] - q(75 * 1.25), wc[0] + q(74 * 1.25), wc[1] + q(75 * 1.25)); A = View(s, sc(1.25), (wa[0], wa[1]), (24, 100), clip=wa); bearing_parts(A, 1., ('front_cover', 'front_retainer')); A.shape(roller_poly(B.u1, -1), None, 1.2)
    zz = [p[1] for r in rails for p in r]; A.shape(SP(loc([(bar[0], bar[2]), (bar[1], bar[2]), (bar[1], bar[3]), (bar[0], bar[3])])), 'x', .8, layer='SECTION'); A.line(loc([(bar[1], bar[2]), (bar[1], min(zz)), (xb, min(zz))]), .5, 'hidden', 'SECTION'); A.axis(R0(-q(20), 0), R0(xb + q(60), 0)); A.frame()
    ro = part('mb1_roller').shape.pts; rl = B.dL / 2; cr_ = xb - ro[5][0]; rel = rl - ro[5][1]; Ra = json.loads((ROOT / 'analysis/nacelle/bearings/design.json').read_text())['roughness_Ra']['value'][0]
    A.title(98, 262, 'DETAIL A', f'big roller end, guide rib and cage of row 1, front cover left out, scale {st(1.25)}')
    A.da(R0(xb, -rl), R0(xb, -rl + B.rib), f'rib {num(B.rib)}', off=-9)
    for w, at, t, ha in ((R0(xb - cr_ * .3, rl - cr_ * .3), (28, 246), f'Corner R{num(cr_)}, last {num(xb - ro[6][0], 0)} of the roller relieved by {num(rel, 2)}', 'left'), (R0((bar[0] + bar[1]) / 2, bar[3]), (28, 214), f'Cage end bar {num(bar[1] - bar[0])} x {num(bar[3] - bar[2])}', 'left'), (R0(xb, rl * .74), (28, 230), 'End ground to a sphere, Ra 0.2', 'left'), (R0(xb, -rl + B.rib * .5), (28, 106), 'Rib face ground, Ra 0.2', 'left'), (R0(xb - q(28), -rl), (106, 122), f'Inner raceway, Ra {Ra}', 'left'), (R0(xb - q(24), rl), (120, 176), f'Outer raceway, Ra {Ra}', 'left')): A.lead(w, at, t, ha=ha, bg=True)
    # ================ detail B: across the roller, cage pocket
    kb = View(s, sc(2.5), (0, 0), (372, 66)); rc = B.pcd / 2 / math.cos(B.al); th = 2 * math.pi / B.Z * math.cos(B.al); arc = lambda r, a0, a1, n=30: [(r * math.sin(t), -rc + r * math.cos(t)) for t in np.linspace(a0, a1, n)]; ta = th * .98; kb.shape(SP(arc(rc + B.Dm / 2, -ta, ta) + arc(rc + B.Dm / 2 + q(34), ta, -ta)), 'd', .8, layer='SECTION'); kb.shape(SP(arc(rc - B.Dm / 2, -ta, ta) + arc(rc - B.Dm / 2 - q(34), ta, -ta)), 'c', .8, layer='SECTION')
    for j in (-1, 0, 1):
        tr = lambda p, j=j: (p[0] * math.cos(j * th) + (rc + p[1]) * math.sin(j * th), -rc - p[0] * math.sin(j * th) + (rc + p[1]) * math.cos(j * th))
        clipx = sbox(-B.Dm * 1.05, -B.Dm, B.Dm * 1.05, B.Dm)
        for r in rails: g = SP([tr(p) for p in r]).buffer(0).intersection(clipx); (not g.is_empty) and kb.shape(g, 'x', .7, layer='SECTION')
        g = SP(ellipse(*tr((0, 0)), B.Dm / 2)).intersection(clipx); kb.shape(g, None, .9, layer='SECTION')
    kb.axis((0, -B.Dm * .68), (0, B.Dm * .68)); kb.title(372, 122, 'DETAIL B', f'cage pocket, cut across the roller at mid length, scale {st(2.5)}'); kb.dh((-B.Dm / 2, 0), (B.Dm / 2, 0), 64, '\u00d8' + num(B.Dm), side='c'); pt = 2 * rc * math.sin(th / 2)
    # ================ detail C: front seal and clamp ring
    wc = (us - q(32), nob - q(220), us + q(150), nob + q(150)); C = View(s, sc(2.5), (wc[0], wc[1]), (214, 100), clip=wc); bearing_parts(C, 1.); bolt_side(C, us, c.pcd / 2, c.d, -1, L.clamp_t + (L.u_nose - L.u_k1[0]) + 1.8 * c.d); C.frame(); C.title(250, 260, 'DETAIL C', f'clamp ring and front seal, scale {st(2.5)}')
    cr = part('clamp_ring').shape.pts; C.dh((us, cr[0][1]), (L.u_k1[0], cr[0][1]), 94, num(L.clamp_t)); C.dv((us, cr[0][1]), (us, cr[4][1]), 206, f'{num(cr[4][1] - cr[0][1])}')
    # ================ tables and notes
    d2 = lambda a, b: f'{dev(a)} / {dev(b)}'; fr = lambda k: f'{abs(k[0]):.3f} tight to {k[1]:.3f} loose'
    xf = px(L.u_c1[1]) + 5; s.table(xf, 546, [40, 24, 34, 30, 52, min(164, px(L.u_c2[0]) - xf - 186)], [['Fit', 'Size', 'Seat limits', 'Ring limits', 'Result', 'Why'], ['Both cups in the shaft', f'\u00d8{num(B.od)} S7', d2(*f.S7), d2(*f.cupring), f'{f.lo:.3f} to {f.hi:.3f} tight', f'Outer ring turns against the load. {f.need:.2f} is needed so that it does not creep (NSK rule in the bearing file)'], ['Cone 1 on the nose', f'\u00d8{num(B.bore)} g6', d2(*f.g6), d2(*f.conering), fr(f.k1), 'Load stands still on this ring. It has to slide when the preload is set'], ['Cone 2 on the nose', f'\u00d8{num(B.bore)} h6', d2(*f.h6), d2(*f.conering), fr(f.k2), 'Stays where it is, hard against the shoulder']], title='FITS, all in mm')
    gb = lambda k: rb(k); s.table(20, 86, [46, 42], [['Bearing data', 'both rows the same'], ['Bore, outside, width', f"{num(B.bore)} x {num(B.od)} x {num(B.width)}"], ['Rollers', f'{B.Z} of {num(B.Dm)} x {num(B.L)}'], ['Big end, small end', f'{B.dL:.2f} / {B.dS:.2f}'], ['Roller axis to shaft', f"{math.degrees(B.al):.3f}\u00b0"], ['Contact angle', f"{num(gb('mb1_contact_angle_deg'))}\u00b0, big ends outward"], ['Pitch circle', num(B.pcd)], ['Rows apart, roller middles', num(B.u2 - B.u1)], ['Load rating C, C0', f"{gb('mb1_C_N') * SF2 / 1e6:.1f} / {gb('mb1_C0_N') * SF2 / 1e6:.1f} MN"], ['Ring steel', '18CrNiMo7-6, 58 to 62 HRC'], ['Cage play, whole ring', num(q(5))]], size=7.6, rh=4.7)
    mass = dict(shaft=rmass('main_shaft', 7100) / 1e3, nose=rmass('nose', 7100) / 1e3)
    y = s.notes(300, 252, 'HOW THE PRELOAD IS SET', ['Shrink both cups into the shaft first and let them cool. The shrink fit alone closes each row by ' + f"{rb('mb1_outer_fit_squeeze_per_row_mm') * sf:.2f}, more than the preload does. Never grind the spacer before this.", 'Bring cone 1 up until both rows just touch, no load, shaft turned ten times. Measure G, the distance between the inner faces of the two cones, at eight places.', f'Spacer length = G \u2212 {c.sq:.2f} + {c.short:.2f}. The first figure is the squeeze that gives {c.pre / 1e6:.0f} MN in each row. The second is what the clamp force takes off the spacer: {(c.F - c.pre) / 1e6:.1f} MN on {c.A / 100:.0f} cm\u00b2 is {c.sig:.0f} MPa.', f'Make the spacer {num(c.Ls + q(3), 0)} long and grind both faces to the measured length, \u00b10.02, parallel within 0.02.', f"Clamp ring: {c.n} studs M{c.d}, class 10.9. Pull each to {c.pull / 1e3:.0f} kN (0.7 of yield) in four rounds, turning the shaft between rounds. {c.left / 1e3:.0f} kN is left after 20 percent loss; {c.each / 1e3:.0f} kN is needed for {c.F / 1e6:.1f} MN in all.", 'Check: nose and shaft within 2 K of each other while measuring. Turning torque is written down before and after.'], 104, 8)
    y = s.notes(410, 252, 'ASSEMBLY, shaft upright', [f'Warm the shaft by {f.heat:.0f} K, about {20 + f.heat:.0f} \u00b0C, never above 120 \u00b0C. Drop in both cups in one heat: a second heat would free the first cup. No flame.', 'When cold, a 0.05 feeler must not go in between cup and shoulder.', 'Stand the nose on its flange. Put the rear carrier over it before cone 2, it cannot pass the cone later.', f'Warm cone 2 by 30 K and push it on to the shoulder. Hold the {B.Z} rollers and cage pieces with a strap until the cup is over them.', 'Lower the shaft over the nose, then spacer, cone 1 with its rollers, clamp ring, front cover.', 'Turn the shaft while tightening, or the rollers stay on the raceway edge and do not reach the rib.'], 106, 8)
    y = s.notes(410, y - 3, 'NOTES', ['Fit limits are worked out with the formulas of ISO 286-1 at the real diameter. The standard ends at 3150: for the shaft bore order the limits, not the class.', 'Bore both shaft seats and both shoulders in one setting, the same for the nose. Frames to ISO 1101.', f'Run-out of shoulders {face:.2f}: a quarter of the preload squeeze of {c.sq:.2f}.', 'Shaft and nose: ' + drive.GJS + ', cast, stress relieved before the last cut.', 'Oil leaves past the big roller ends. A scavenge pipe with a strainer sits at the lowest point in front and behind; the lips run 1 mm in radius tight on the land.'], 106, 8)
    # ================ open points
    OP = []; clp = lambda a, b: next((g for x, y_, g in cl if {x, y_} == {a, b}), None); F_ = lambda t, w, at: OP.append((t, w, at))
    g = clp('cone 2', 'rear retainer')
    if g: b0 = g.bounds; F_(f'The rear seal carrier and cone 2 fill the same space: {b0[2] - b0[0]:.0f} along the shaft, {b0[3] - b0[1]:.0f} in radius. One turns, the other stands. Both rear lips lie inside the cone as well. The carrier plate must start behind the cone face, {cone_f + q(10) - L.u_sh_end:.0f} further downwind, on a longer nose collar.', (b0[2] - q(30), b0[1] + q(120)), (px(b0[2]) + 10, py(b0[1] + q(120)) + 34))
    known = [{'cone 2', 'rear retainer'}, {'cone 2', 'rear seal'}, {'shaft', 'front retaining ring'}, {'shaft', 'front cover'}]
    g = clp('nose', 'cone 2')
    if g: known += [{'nose', 'cone 2'}, {'nose', 'rear seal'}]; b0 = g.bounds; fl = max(p[0] for p in no.pts if abs(p[1] - L.r_shoulder) < S) - min(p[0] for p in no.pts if abs(p[1] - L.r_shoulder) < S); F_(f'The flare of the nose starts {fl:.0f} in front of its own shoulder, so cone 2 cuts {b0[2] - b0[0]:.0f} x {b0[3] - b0[1]:.0f} into it and cannot reach its seat. Move the flare or the whole bearing by {fl + q(15):.0f}, or make the nose flange steeper.', (b0[2] - q(6), b0[1] + q(75)), (px(b0[2]) + 24, py(b0[1]) + 6))
    g = [x for x in cl if 'front cover' in x[:2] and ('rollers of row 1' in x[:2] or 'cage of row 1' in x[:2])]; g2 = [x for x in cl if 'rear retainer' in x[:2] and ('rollers of row 2' in x[:2] or 'cage of row 2' in x[:2])]
    if g or g2:
        deep = lambda n: max([min(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1]) for x in g + g2 if any(n in y_ for y_ in x[:2]) for p in getattr(x[2], 'geoms', [x[2]])] or [0]); b0 = (g or g2)[0][2].bounds; F_(f'The hub of the front cover and the spigot of the rear carrier cut into the big ends of the rollers by {deep("rollers"):.0f} and into the cage by {deep("cage"):.0f}. Shorten both to clear the cage by 5.', ((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2), (px(b0[0]) - 4, py(b0[1]) - 14))
    for a_, b_, g_ in cl:
        if {a_, b_} not in known and not any('row' in n for n in (a_, b_)): b0 = g_.bounds; F_(f'{a_[0].upper() + a_[1:]} and {b_} lie in one another: {b0[2] - b0[0]:.0f} along the shaft, {b0[3] - b0[1]:.0f} in radius.', (g_.representative_point().x, g_.representative_point().y), (px(b0[2]) + 12, py(b0[3]) + 12))
    fr_ = part('front_retainer').shape.pts
    if fc.pcd / 2 < B.od / 2: F_(f'Screws of the front cover (circle \u00d8{num(fc.pcd)}) and of the front retaining ring stand inside the shaft bore of \u00d8{num(B.od)}. Behind them is the hardened cup, not shaft metal: there is nothing to tap. The ring is also {num(2 * max(p[1] for p in fr_) - B.od)} larger than the bore it sits in. The shaft needs a wider step at the front for both.', (fc.u1, fc.pcd / 2 + q(8)), (px(fc.u1) + 9, py(fc.pcd / 2) - 14))
    if c.on_cone < c.F * .98: F_(f'The clamp ring rolls. The studs pull {c.arm:.0f} inside the edge of the cone, so bending in the ring would be {c.sigma:.0f} MPa. The gap of {num(c.gap)} to the nose closes at {c.F_touch / 1e6:.0f} MN; after that part of the pull goes into the nose. About {c.on_cone / 1e6:.0f} of {c.F / 1e6:.0f} MN reaches the cone, the extreme case pushes with {c.ext / 1e6:.1f}. Elastic ring sum, not a finite element result. A ring {c.h_need:.0f} thick would hold.', (us + q(30), cr[0][1] + q(20)), (px(us) - 12, py(L.r_nose_i) - 6))
    F_(f'Results file and ring limits do not agree. With the ring at {d2(*f.cupring)} the cup fit is {f.lo:.3f} to {f.hi:.3f}; the file says {f.file[0]:.3f} to {f.file[1]:.3f}, which needs a ring of +{abs(f.cupring[1]):.3f} / 0.', (L.u_c1[1] - q(30), B.od / 2), (px(L.u_c1[1]) + 12, py(B.od / 2) - 11)) if abs(f.file[0] - f.lo) > .02 else None
    if f.k1[0] < 0: F_(f'Cone 1 must slide to set the preload, but g6 with this ring can be {abs(f.k1[0]):.3f} tight. Measure the ring, then finish the seat 0.05 to 0.10 below it.', (sum(L.u_k1) / 2 - q(60), nob), (px(sum(L.u_k1) / 2) - 16, py(nob) - 19))
    F_(f'The 12 oil ways are not in the nose or the spacer, and the spacer covers both \u00d8{num(2 * bores(no)[0][3])} inspection ports. A \u00d8{num(q(3))} jet would run at {rb("oil_flow_l_min") * SF2 / 6e4 / len(jets) / (math.pi / 4 * (q(3) / 1e3) ** 2):.0f} m/s: too fast for this oil, use \u00d8{num(q(8), 0)}.', (ju, nob - q(20)), (px(ju) - 10, py(nob) - 23))
    F_('Once the stator frame is on, nothing reaches the rear lips or the rear screws: frame tube, nose flange and bedplate close that space. It needs hand holes in the tube.', (cone_f + q(110), (L.r_shoulder + L.r_nfl) / 2), (px(cone_f) + 24, py((L.r_shoulder + L.r_nfl) / 2) + 23))
    F_('Nothing centres nose, clamp ring or bedplate on one another: the parts list names spigots, the profiles have none. The front lips run on the clamp ring, which has 2 play in radius. No grinding relief at rib, shoulders or cone corners.', (ub, L.r_nfl - q(20)), (px(ub) + 4.5, py(L.r_nfl) + 7))
    y = 256; s.t(642, y, 'OPEN POINTS, to settle before any metal is cut', 9, 'left', True, c=RED); y -= 5.4
    for i, (t_, w, at) in enumerate(OP, 1): M.flag(w, at, i); s.flag(645, y - .4, i); y = s.block(650, y, t_, 180, 8) - 1.1
    # ================ parts and title
    P_ = [('Main shaft', 1, 'GJS-400-18-LT'), ('Nose', 1, 'GJS-400-18-LT'), ('Cup, rows 1 and 2', 2, '18CrNiMo7-6'), ('Cone, rows 1 and 2', 2, '18CrNiMo7-6'), ('Tapered roller', 2 * B.Z, '18CrNiMo7-6'), ('Cage segment', 2 * B.Z, 'PEEK, 30% CF'), ('Spacer', 1, 'C45+N'), ('Clamp ring', 1, 'S355J2+N'), (f'Stud M{c.d} and nut', c.n, '10.9'), ('Front cover', 1, 'S355J2+N'), ('Front retaining ring', 1, 'S355J2+N'), ('Rear seal carrier', 1, 'S355J2+N'), ('Seal lip', 4, 'HNBR 80 Sh A')]
    s.table(752, 580, [7, 34, 9, 24], [['', 'Part', 'Qty', 'Material']] + [[i + 1, *p] for i, p in enumerate(P_)], size=7.4, rh=4.9)
    im = min(p[1] for p in sh.pts); fr_ = part('front_retainer').shape.pts
    for i, (w, (dx, dy)) in enumerate([((-q(7100), (im + L.r_sh) / 2), (0, 23)), ((-q(7100), (L.r_nose_i + nob) / 2), (10, -6)), ((L.u_c1[1] - q(60), B.od / 2 - q(100)), (-2, -11)), ((L.u_k1[0] + q(90), nob + q(110)), (10, -8)), (R0(-q(60), 0), (8, 6)), (R0(xb + q(10), 0), (-16, 30)), ((-q(6500), nob + q(20)), (0, -21)), ((us + q(70), nob - q(120)), (-13, -24)), ((us - q(20), c.pcd / 2), (-21, 4.5)), ((us + q(18), B.pcd / 2 + q(50)), (-21, 6)), ((L.u_c1[0] - q(13), (fr_[0][1] + max(p[1] for p in fr_)) / 2), (-6, 24)), ((L.u_sh_end + q(30), B.od / 2 - q(40)), (22, 24)), ((us + q(20), nob + q(92)), (-29, 14))], 1): a_ = M.p(w); M.balloon(w, (a_[0] + dx, a_[1] + dy), i)
    s.titleblock('Castings EN-GJS-400-18-LT; rings and rollers 18CrNiMo7-6 case hardened', 'cast, turned and ground; rings rolled, carburised, ground, honed', f"shaft {mass['shaft']:.1f} t, nose {mass['nose']:.1f} t", f'{st(5)}, details as marked', 'Ra 6.3 turned', '\u00b10.5 up to 1000, \u00b11 above; angles \u00b10.1\u00b0')
    M.title(330, 574, 'HALF SECTION THROUGH THE SHAFT AXIS', f'upwind to the left, axis {num(L.r_nose_i)} below the lowest edge shown, scale {st(5)}')
    return s


# ================================================================ N-202
MASS = {}
try: MASS = {r['id']: float(r['mass_kg']) * max(1, float(r['qty'])) for r in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv')) if r.get('mass_kg')}
except Exception: pass


def coil_loops():
    """traced coil: outer and inner loop as (u, y) points, with the inside corner radius"""
    f = part('stator_coil').shape.args[0]; o = [(p.X, p.Y) for p in f.args[0].args[0]]; i = [(p.X, p.Y) for p in f.args[1][0].args[0]]; ym = max(p[1] for p in i); return o, i, max(p[0] for p in i) - max(p[0] for p in i if ym - p[1] < 1e-6 * S)


def stack_table(s, x, y, w, size=7.6, lines=9):
    """the air gap stack as analysis/nacelle/airgap.py wrote it, or an empty table with its name"""
    p = ROOT / 'analysis/nacelle/airgap/stack.csv'
    if p.exists():
        R = [r for r in csv.reader(open(p)) if r]; n = max(map(len, R)); R = [(r + [''] * n)[:n] for r in R]
        def f(c):
            try: return num(float(c), 3).replace('-', '\u2212')
            except ValueError: return c.replace('_', ' ')
        R = [[f(c) for c in r] for r in R]; word = [max(tw(w_, size, j == 0) for j, r in enumerate(R) for w_ in (r[i].split() or [''])) + 3.2 for i in range(n)]; full = [max(tw(r[i], size) for r in R) for i in range(n)]
        free = w - sum(word); extra = [max(0, a - b) for a, b in zip(full, word)]; need = [a + free * e / sum(extra) for a, e in zip(word, extra)]
        return s.table(x, y, need, R, size=size, title='AIR GAP STACK, from analysis/nacelle/airgap/stack.csv')
    return s.table(x, y, [w * .5, w * .14, w * .36], [['What closes the gap', 'mm', 'Worked out in']] + [['', '', '']] * lines, size=size, title='AIR GAP STACK, empty until analysis/nacelle/airgap.py writes stack.csv')


def gap_file():
    p = ROOT / 'analysis/nacelle/airgap/results.json'; return json.loads(p.read_text()) if p.exists() else None


def GAPT():
    """surface, nominal, half tolerance, how it is made. Chosen by the designer so that the three groups add up to 0.6, 0.8 and 0.3, the limits analysis/nacelle/airgap/stack.csv counts with"""
    c, h, m = part('magnet_carrier').shape.pts, q(.6), part('magnet_row').mesh.pts; c0, c1 = min(p[1] for p in c), max(p[1] for p in c); k = S
    return [('Stator frame rim, outside', E.r_sy, .30 * k, 'turned, run-out 0.3 on the frame flange'), ('Segment seat on the rim', 0, .20 * k, 'no feeler above 0.20 goes in'), ('Sheet, back to tooth tip', E.r_so - E.r_sy, .10 * k, 'first and last sheet of a batch'),
            ('Rotor rim, seat of the carrier', c1, .70 * k, 'bored round to 1.0, laser tracker'), ('Carrier plate', c1 - c0, .10 * k, 'milled both sides'), ('Magnet with its glue', c0 - min(p[1] for p in m), .20 * k, 'gauge bridge on the finished row'), ('Hood, sheet and bulge', h, .10 * k, 'gauge bridge on the finished row')]


def n202():
    s = Sheet('N-202', 'generator', 'Generator, half section and air gap', 'A1'); M = View(s, sc(10), (q(-8200), q(1950)), (80, 196)); px = lambda u: M.p((u, 0))[0]; py = lambda r: M.p((0, r))[1]; d_ = lambda r, n=1: '\u00d8' + num(2 * r, n); ub = L.u_bed; OP = []
    cor, wed = part('stator_core').shape.kids, part('slot_wedge').shape.kids; car, hood, mag = part('magnet_carrier').shape, part('magnet_hood').shape, part('magnet_row').mesh; st_, rp = part('stator_frame').shape.kids, part('rotor_plate').shape.kids; rim = part('rotor_rim').shape
    rmax, rmin = max(p[1] for p in car.pts), min(p[1] for p in car.pts); o_, i_, rcoil = coil_loops(); xo, xi = max(p[0] for p in o_), max(p[0] for p in i_); r0 = E.r_sb + q(rg('slot_bottom_pad_mm', 1.5)); r1 = r0 + E.coil_h; th = q(22); pk = (E.stack - E.ducts * E.duct_w) / (E.ducts + 1)
    def machine(V, k=1.):
        V.shape(out(rim), 'a', .9 * k)
        for i, h in ((1, 'f'), (2, 'f')):
            V.shape(cutout(rp[i]), h, .8 * k)
        for g in rp[1:3]:
            for _, u, r, R_, n in bores(g): [V.line([(E.u_rp - q(260), r + e * R_), (E.u_rp + q(28), r + e * R_)], .45) for e in (-1, 1)]; break
        V.shape(out(rp[0]), 'e', .8 * k); V.shape(out(rp[3]), 'd', .8 * k)
        V.shape(out(st_[0]), 'b', .8 * k); [V.shape(cutout(st_[i]), h, .8 * k) for i, h in ((1, 'e'), (2, 'e'))]; V.shape(out(st_[3]), 'd', .8 * k); V.shape(out('brake_disc'), 'c', .8 * k)
        for i in range(E.ducts + 1): a = E.u0 + i * (pk + E.duct_w); V.shape(sbox(a, E.r_sy, a + pk, E.r_so), None if V.k < sc(5) else 'v', .3 * k, fill='#d9dde2', layer='CUT')
        for a, b in ((E.u0 - th, E.u0), (E.u1, E.u1 + th)): V.shape(sbox(a, E.r_sy, b, E.r_so - q(4)), 'h', .6 * k)
        for a, b in ((xi, xo), (2 * E.uc - xo, 2 * E.uc - xi)): V.shape(sbox(a, r0, b, r1), 'x', .7 * k)
        V.shape(sbox(car.u0, rmin, car.u1, rmax), 'h', .6 * k); V.shape(sbox(E.u0, E.r_mi, E.u1, rmin), 'j', .6 * k)
        for x in ('surge_ring_front', 'surge_ring_rear', 'phase_ring_1', 'phase_ring_2', 'phase_ring_3', 'phase_ring_4'): V.shape(out(x), 'g' if V.k > sc(5) else None, .5 * k)
    M.line([p for p in part('main_shaft').shape.pts if p[1] > L.r_seat_o + q(50) and p[0] < -q(7700)], .4, 'phantom', 'SECTION'); M.line([(ub + P.t_fl, q(1960)), (ub + P.t_fl, E.r_sfl), (ub, E.r_sfl)], .4, 'phantom', 'SECTION'); machine(M)
    # ---- running sizes
    fc = [E.u_rp, E.u_rim1, E.u_rim1 + E.t_brake, min(p[0] for p in rp[0].pts), E.u0, E.u1, car.u0, car.u1] + [E.u_rp + q(v('rotor_plate_back'))]
    M.ordinate([(u, E.r_ro + (q(70) if u > E.u1 + q(30) else 0)) for u in sorted({round(x, 1) for x in fc})], 552, E.u_rp); s.t(26, 560, 'Rotor and stack, from', 8, 'left'); s.t(26, 556, 'the shaft flange', 8, 'left')
    fs = [ub, ub - E.t_sfl, *E.u_sp, E.u_sp[0] + E.t_sp, E.u_sp[1] - E.t_sp, min(p[0] for p in st_[0].pts), E.u0 + q(20), E.u1 - q(20)]
    M.ordinate([(u, E.r_tube) for u in sorted({round(x, 1) for x in fs})], 188, ub, -1); s.t(26, 184, 'Stator frame, from', 8, 'left'); s.t(26, 180, 'the bedplate face', 8, 'left')
    # ---- diameters
    dl = lambda r, x, u, tx=None, l_=0: dia_dim(M, (u, r), x, tx or d_(r), l_)
    dl(E.r_ro, 72, E.u_rp - q(v('rotor_box_depth_out'))); dl(rp[0].pts[2][1], 52, min(p[0] for p in rp[0].pts), f'{d_(rp[0].pts[2][1])}'); h = rp[0].holes[0]; dl(h.pcd / 2, 62, E.u_rp, f'{d_(h.pcd / 2)}, {h.n} holes \u00d8{num(h.d)}'); dl(rp[0].pts[0][1], 72, E.u_rp, d_(rp[0].pts[0][1]))
    xr = 420; dia_dim(M, (E.u_rim1 + E.t_brake, E.r_brake[0]), px(ub) - 12, d_(E.r_brake[0])); g = st_[0].holes[0]; dia_dim(M, (ub, E.r_sfl), xr + 4, d_(E.r_sfl))
    ui = -q(6300); dia_dim(M, (ui, E.r_si), px(ui), d_(E.r_si)); dia_dim(M, (ui + q(130), E.r_sy), px(ui + q(130)), f'{d_(E.r_sy)} \u00b1{num(.3 * S, 2)}', 40); b = bores(st_[1])[0]; rb_ = bores(rp[1])[0]
    M.dv((E.u_sp[0] + E.t_sp, b[2] - b[3]), (E.u_sp[0] + E.t_sp, b[2] + b[3]), px(E.u_sp[0]) + 14, f'\u00d8{num(2 * b[3])}, {b[4]} holes on {d_(b[2])}'); M.dv((E.u_rp + q(28), rb_[2] - rb_[3]), (E.u_rp + q(28), rb_[2] + rb_[3]), px(E.u_rp) + 13, f'\u00d8{num(2 * rb_[3])}, {rb_[4]} sleeves on {d_(rb_[2])}')
    M.lead((-q(6500), E.r_tube + E.t_tube), (px(-q(6500)) + 8, py(q(2300))), f'Tube {d_(E.r_tube)} inside, wall {num(E.t_tube)}')
    M.lead((E.u_sp[0] + E.t_sp / 2, q(4450)), (px(E.u_sp[0]) + 12, py(q(4450)) + 6), f'Plates {num(E.t_sp)}, 20 webs {num(q(20))} between them'); M.lead((E.uc - q(300), E.r_si + q(10)), (px(E.uc - q(300)) + 5, py(q(4640))), f'Frame rim {num(E.stator_rim, 2)} thick')
    # ================ detail A: the gap across the machine, 5:1
    wa = (q(8), E.r_so - q(15), q(56), E.r_so + q(21)); A = View(s, sc(.2), (wa[0], wa[1]), (446, 382), clip=wa); turn = lambda g, a: aff.rotate(SP(g.pts).buffer(0), math.degrees(a), origin=(0, 0)); de = q(14) / E.r_mi
    A.shape(turn(cor[0], 0), 'c', 1.); A.shape(turn(wed[0], 0), 'i', 1.); A.shape(turn(mag, de), 'f', 1.); A.shape(turn(hood, de), None, 1., fill='#111111'); A.frame(); A.title(566, 574, 'DETAIL A', f'air gap at a tooth edge and a magnet edge, cut across the shaft, scale {st(.2)}')
    rr_ = lambda r, y: math.sqrt(r * r - y * y); hw = E.tooth_w / 2; y1, wt = q(43), max(p[1] for p in wed[0].pts); slot = 2 * math.pi * E.r_so / E.slots; xf = lambda y: A.p((y, 0))[0]
    mg = turn(hood, de); lowest = min(p[1] for p in mg.intersection(sbox(y1 - .1 * S, 0, y1 + .1 * S, 9e9)).exterior.coords); A.dv((y1, rr_(E.r_so, y1)), (y1, lowest), xf(y1), f'gap {num(E.air_gap, 2)}', side='m')
    A.dv((q(12), wt), (slot / 2 - hw - q(1), E.r_so), 438, num(E.r_so - wt)); A.lead((q(24), wt - q(3)), (500, 384), 'Slot wedge, 0.6 play in the groove')
    A.lead((q(50), rr_(E.r_so, q(50))), (640, 412), f'Tooth tip R{num(E.r_so, 2)} \u00b1{num(sum(g[2] for g in GAPT()[:3]), 2)}'); A.lead((q(20), lowest + q(.3)), (492, 446), f'Hood {num(q(.6))}, 1.4301, face R{num(E.r_mi, 2)} \u00b1{num(sum(g[2] for g in GAPT()[3:]), 2)}'); A.lead((q(24), lowest + q(9)), (500, 534), f'Magnet, chamfer {num(q(2.5))}')
    # ================ detail B: rear end of the stack
    wb = (E.u1 - q(66), E.r_sy - q(50), E.u_rim1 + E.t_brake + q(12), E.r_ro + q(76)); Bv = View(s, sc(2.5), (wb[0], wb[1]), (716, 356), clip=wb); machine(Bv, 1.2); Bv.frame(); Bv.title(771, 574, 'DETAIL B', f'rear end of the stack, scale {st(2.5)}'); bx = lambda u: Bv.p((u, 0))[0]; by = lambda r: Bv.p((0, r))[1]
    Bv.dh((E.u1, E.r_sy), (xo, r0), by(E.r_sy) - 7, num(xo - E.u1), side='r'); Bv.dh((E.u1, E.r_ri - q(20)), (E.u_rim1, E.r_ri - q(20)), by(E.r_ri) - 14, num(E.u_rim1 - E.u1), side='m')
    # ---- balloons, numbers of the parts table
    pr = max((out(f'phase_ring_{i}').sp.centroid for i in (1, 2, 3, 4)), key=lambda c: c.y)
    for i, w, at in ((1, (E.u1 + q(40), E.r_ri + q(60)), (740, 540)), (3, (E.u1 - q(54), rmin - q(20)), (721.5, 436)), (4, (E.u1 - q(30), E.r_sy + q(60)), (729, 380)), (5, ((xi + xo) / 2, r1 - q(20)), (785, 440)), (7, (E.u1 + th / 2, r1 - q(30)), (757, 446)), (8, (E.u1 - q(40), E.r_si + q(14)), (751, 361)), (9, (E.u_rim1 + E.t_brake / 2, E.r_ri - q(30)), (786, 474)), (10, (pr.x, pr.y), (776, 361))): Bv.balloon(w, at, i)
    for i, w, at in ((1, (E.uc + q(700), E.r_ro - q(40)), (px(E.uc + q(700)) + 6, 540)), (2, (E.u_rp + q(14), q(2900)), (px(E.u_rp) + 14, py(q(2900)) + 6)), (3, (E.uc - q(700), E.r_mi + q(30)), (px(E.uc - q(700)) - 6, 540)), (4, (E.uc + q(200), E.r_sy + q(90)), (px(E.uc + q(200)) - 9, py(E.r_si) - 11)), (8, (E.u_sp[1] - E.t_sp / 2, q(3000)), (px(E.u_sp[1]) + 14, py(q(3000)) + 6)), (9, (E.u_rim1 + E.t_brake / 2, E.r_ro + q(20)), (px(E.u_rim1) + 14, 540))): M.balloon(w, at, i)
    A.balloon((q(30), wt - q(4)), (548, 392), 6)
    # ================ tables
    G = GAPT(); y = s.table(446, 352, [62, 22, 16, 86], [['Surfaces that bound the gap', 'Nominal', '\u00b1', 'How it is made and measured']] + [[a, num(b, 2) if b else '', num(c_, 2), d] for a, b, c_, d in G] + [['All at their limit, one way', '', num(sum(g[2] for g in G), 2), f'leaves {E.air_gap - sum(g[2] for g in G):.2f} of {num(E.air_gap, 2)} before anything bends']], size=7.6, title='SURFACES THAT BOUND THE GAP, tolerances chosen by the designer')
    y = stack_table(s, 446, y - 8.5, 186); gf = gap_file()
    if gf:
        cs = list(gf['cases'].items()); y = s.table(446, y - 8.5, [130, 28, 28], [['What is left of the gap', 'mm', 'percent']] + [[k, num(c_['smallest_left_mm'], 2).replace('-', '\u2212'), str(c_['smallest_left_pct']).replace('-', '\u2212')] for k, c_ in cs], size=7.6, title='RESULT, from analysis/nacelle/airgap/results.json')
    # ================ open points
    F_ = lambda t, w, at: OP.append((t, w, at)); lap = rmax - E.r_ri
    if lap > .1 * S: F_(f'The {num(rmax - rmin)} magnet carrier lies {num(lap)} deep inside the rim: the rim bore is drawn at R{num(E.r_ri, 2)}, the carrier back at R{num(rmax, 2)}. Bore the rim to R{num(rmax, 2)}, or make rim and generator larger. As drawn the rim keeps {num(E.r_ro - rmax, 2)} of steel, not {num(E.rotor_yoke, 2)}.', (E.uc, rmax - q(3)), (px(E.uc) + 9, 554))
    F_(f"Nothing holds a stator segment. The parts list names two dovetail keys and six M20 bolts; sheet, rim and pressure plate have neither. The magnets pull each segment outward with {rg('pull_per_segment_kN') * SF2:.0f} kN and turn it with {rg('tangential_force_per_segment_kN') * SF2:.0f} kN.", (E.uc + q(500), E.r_sy), (px(E.uc + q(500)) + 9, py(E.r_si) - 13))
    F_(f"The coil is loose in its slot: {num(min(p[1] for p in wed[0].pts) - r1)} of air between the coil and the wedge. The generator file asks for two feet {num(q(rg('wedge_foot_width_mm', 5)))} wide on the wedge that press on the coil; the wedge has none.", (q(20), min(p[1] for p in wed[0].pts)), (640, 380)) if min(p[1] for p in wed[0].pts) - r1 > q(3) else None
    rf = rg('end_turn_inner_radius_mm', 0); F_(f'The coil head is bent round {num(rcoil + q(2))} inside, the generator file says {num(q(rf))}. The strip is {num(q(rg("strip_width_mm", 22)))} wide and bent on edge: at the smaller radius its outside stretches by {q(rg("strip_width_mm", 22)) / 2 / (rcoil + q(2) + q(rg("strip_width_mm", 22)) / 2) * 100:.0f} percent.', (xo, (r0 + r1) / 2), (bx(xo) + 16, by((r0 + r1) / 2) + 8)) if rf and rcoil + q(2) < q(rf) - 1 else None
    pl = rp[0].pts[3][1] - L.r_shfl if len(rp[0].pts) > 3 else 0; F_(f'The rotor hub ring clears the shaft flange by {num(min(p[1] for p in rp[0].pts if p[1] > L.r_shfl - 1) - L.r_shfl)} all round and the bolts have {num((rp[0].holes[0].d - L.rot_bolt) / 2)} play. The stator frame has no spigot on the bedplate either. Up to {num(min(p[1] for p in rp[0].pts if p[1] > L.r_shfl - 1) - L.r_shfl, 0)} out of centre is half the gap. Both joints need a turned spigot' + (f', the stator one {gf["set_stator_low_by_mm"][1]:.1f} low (note 7).' if gf else '.'), (min(p[0] for p in rp[0].pts) + q(60), L.r_shfl + q(5)), (px(E.u_rp - q(300)), 190))
    F_(f'The rotor slides over the stator with {num(E.air_gap, 2)} of gap over {num(E.stack)} of length while the magnets pull with {rg("ump_stiffness_no_load_MN_per_mm") * sf:.2f} MN for each mm off centre. This needs a guide frame that is not drawn. The brake disc (bore smaller than the stator) must go on last.', (E.u_rim1 + q(25), q(4900)), (px(E.u_rim1) - 14, 470))
    F_('Both ends of the hood are open, so water and salt reach the magnet coating. Close them with a welded end cap.', (E.u1, E.r_mi + q(20)), (bx(E.u1) - 11, by(E.r_mi) + 8))
    if gf:
        cs_ = list(gf['cases'].values()); lo_ = cs_[0]['smallest_left_mm']
        if lo_ < 1: F_(f'With the strongest gust and every size at its limit the rotor touches the stator: {num(lo_, 2)} left'.replace('-', '\u2212') + f' as built, {num(cs_[1]["smallest_left_mm"], 2)} with the stator set low and the limits added as root sum of squares. The gap needs a stiffer path or tighter limits.', (y1, E.r_so + E.air_gap * .2), (600, 462))
    y = 345; s.t(641, y, 'OPEN POINTS, to settle before any metal is cut', 9, 'left', True, c=RED); y -= 5.4
    for i, (t_, w, at) in enumerate(OP, 1): vw = A if w[0] > 0 else Bv if at[0] > 700 else M; vw.flag(w, at, i); s.flag(644, y - .4, i); y = s.block(649, y, t_, 181, 8) - 1.1
    # ================ notes and parts
    m = lambda k, n=1: f'{MASS[k] / 1e3:.{n}f} t' if k in MASS else ''
    s.table(20, 160, [7, 47, 12, 52, 20], [['', 'Part', 'Qty', 'Material', 'Mass']] + [[i, *r] for i, r in enumerate([('Rotor rim', 1, 'S355J2+N, rolled ring', m('rotor_rim')), ('Rotor front, box of plates', 1, 'S355J2+N, hub ring S355NL', m('rotor_plate')), ('Magnet carrier with row and hood', E.poles, 'see N-205', ''), ('Stator core, segment', E.nseg, 'sheet, see N-204', m('stator_core')), ('Tooth coil', E.slots, 'Cu-ETP strip, class H resin', m('stator_coil')), ('Slot wedge, 7 pieces', E.slots, 'iron filled glass epoxy', ''), ('Pressure plate, pair', E.nseg, '1.4301, 22 thick', m('stator_pressure')), ('Stator frame', 1, 'S355J2+N, welded', m('stator_frame')), ('Brake disc, 8 sectors', 1, 'S355J2+N, ground', m('brake_disc')), ('Connection rings', 16, 'Cu-ETP 24 x 12, taped', '')], 1)], size=7.6, rh=4.9)
    s.notes(168, 160, 'NOTES', ['Section between two webs. Webs, coil sides in the slots and calipers are not cut.', 'Rotor rim: roll in three courses, weld, anneal, then bore the carrier seat round to 1.0 and square to the hub ring face within 0.5.', 'Rotor box: full penetration welds plate to hub ring and plate to rim, both sides, 100 percent ultrasonic test. Webs with 10 mm fillets.', 'Stator frame: weld, stress relieve, then turn rim and flange face in one setting. Rim run-out 0.3 on the flange face and bore.', f'Lamination: {E.ducts + 1} packets of {num(pk, 2)} with {E.ducts} air ducts of {num(E.duct_w)}. Press each segment with 1 MPa before the pressure plates are fixed.', 'Order: rotor on the shaft from behind, stator into the rotor from behind on guide rails, frame to bedplate, brake disc sectors, calipers.', (f'Set the stator low on purpose: {gf["set_stator_low_by_mm"][0]:.2f} at the front, {gf["set_stator_low_by_mm"][2]:.2f} at the rear. This takes back the steady drop of the rotor.' if gf else 'Set the stator on the axis of the shaft within 0.3.'), 'Measure the gap at 24 places at both ends before the rotor is turned for the first time, and write it down.', 'All bolts class 10.9, tensioned by hydraulic tool.'], 250, 8)
    s.titleblock('S355J2+N plate and rings, electrical steel, NdFeB, copper', 'rolled, welded, stress relieved, turned; stack and coils as listed', f"{sum(MASS.get(k, 0) for k in ('rotor_rim', 'rotor_plate', 'magnet_row', 'magnet_carrier', 'magnet_hood', 'magnet_key', 'stator_core', 'stator_pressure', 'stator_coil', 'slot_wedge', 'stator_frame', 'brake_disc')) / 1e3:.0f} t in all", f'{st(10)}, details as marked', 'Ra 6.3 turned, Ra 12.5 cut', 'turned \u00b10.5, welded \u00b13 up to 4000, \u00b15 above')
    M.title(245, 574, 'HALF SECTION THROUGH THE SHAFT AXIS', f'upwind to the left, axis {num(q(1950))} below the lowest edge shown, scale {st(10)}')
    return s


# ================================================================ N-203
def polar(cx, cy, r, a): return (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))


def n203():
    s = Sheet('N-203', 'bedplate_casting', 'Bedplate elbow, casting and machining', 'A1'); body = bed_body(); s0 = cut_body(body); OP = []; z0, z1 = Y.z_top, Y.z_top + P.t_base; d_ = lambda r, n=1: '\u00d8' + num(2 * r, n)
    M = View(s, sc(20), (q(-5300), z0), (56, 196)); px = lambda x: M.p((x, 0))[0]; py = lambda z: M.p((0, z))[1]; M.shape(s0, 'a', 1.1)
    sl = unary_union([s0.intersection(sbox(-9e4, z0, 9e4, z0 + S))]); xs = sorted(x for g in getattr(sl, 'geoms', [sl]) for x in (g.bounds[0], g.bounds[2])); ri = min(abs(x) for x in xs); ro = max(abs(x) for x in xs)
    # ---- axes
    ts = np.linspace(0, 1, 60); M.line([tuple(LY.elbow(t)[0][[0, 2]]) for t in ts], .45, 'centre', 'CENTRE', front=True); n1 = np.array([P.d1[0], P.d1[2]]); p1 = np.array([P.p1[0], P.p1[2]]); M.axis(tuple(p1 + n1 * q(330)), tuple(p1 - n1 * q(5300))); M.axis((0, z0 - q(180)), (0, q(5350)))
    up = np.array([-n1[1], n1[0]]); up = up if up[1] > 0 else -up; F = lambda r, d=0.: tuple(p1 + up * r - n1 * d)                                   # point on the nose flange: radius, depth behind the face
    # ---- bolt holes of the nose face as centre lines
    for h, r in [(x.pcd, 0) for x in part('nose').shape.holes[:2]] + [(E.st_pcd, 0)]:
        for g in (-1, 1): M.axis(F(g * h / 2, -q(80)), F(g * h / 2, P.t_fl + q(90)))
    # ---- sizes
    M.dh((P.p1[0], P.p1[2]), (0, z0), 180.5, num(-P.p1[0]), side='m'); M.dv((P.p1[0], P.p1[2]), (xs[0], z0), 27, num(P.p1[2] - z0), side='m'); M.dh((xs[0], z0), (xs[-1], z0), 172.5, f'{d_(ro)} turned foot, bosses outside it', side='m')
    M.da(F(-E.r_sfl, 0), F(E.r_sfl, 0), d_(E.r_sfl), off=9, at=.42)
    M.da(F(E.r_sfl, 0), F(E.r_sfl, P.t_fl), num(P.t_fl), off=5); M.dv((xs[-1], z0), (xs[-1], z1), px(xs[-1]) + 9, num(P.t_base))
    for t, sd, wd in ((.2, -1, 'tower end'), (.5, 1, 'middle'), (.9, 1, 'nose end')):
        p, g = LY.elbow(t); p, g = p[[0, 2]], g[[0, 2]]; n = np.array([g[1], -g[0]]) * sd; n = n if sd < 0 else (n if n[1] > 0 else -n); ro_, wt = LY.elbow_r(t), LY.bed_wall(t); a, b = p + n * (ro_ - wt), p + n * ro_; M.da(tuple(a), tuple(b), f'{num(wt)} {wd}')
    
    # angle between the two faces, drawn at the crossing of the two axes
    k = np.array([0, L.zs]); R_ = q(900); ar = [tuple(k + R_ * np.array([math.cos(t), math.sin(t)])) for t in np.linspace(math.radians(180 - L.tilt), math.radians(90), 20)]; s.ln([M.p(p) for p in ar], .35, view=M, layer='DIM', kind='sym'); s.arrow(M.p(ar[0]), np.array(ar[0]) - ar[1], view=M); s.arrow(M.p(ar[-1]), np.array(ar[-1]) - ar[-2], view=M); s.t(px(-q(700)) - 4, py(L.zs + q(700)) + 5, f'{num(90 - L.tilt)}\u00b0 between the axes, {num(90 + L.tilt)}\u00b0 between the faces', 8, 'right', bg=True, view=M, layer='DIM')
    M.title(px(-q(900)), 566, 'SECTION ALONG THE ELBOW', f'cut by the plane of the shaft and the yaw axis, scale {st(20)}')
    hole, col = bed.openings()[0]; hb, cb = hole.bounding_box(), col.bounding_box(); right = [g for g in getattr(s0, 'geoms', [s0]) if g.bounds[2] > ri / 2]; dz0, dz1 = hb.min.Z, hb.max.Z; xd = max(g.bounds[2] for g in right if g.bounds[1] < dz0); lo = max((p for g in right for p in g.exterior.coords if p[0] > 0 and abs(p[1] - dz0) < S), key=lambda p: p[0]); hi_ = max((p for g in right for p in g.exterior.coords if p[0] > 0 and abs(p[1] - dz1) < S), key=lambda p: p[0])
    M.dv(lo, hi_, px(xd) + 20, f'door {num(hb.size.Z)} high, {num(hb.size.Y)} wide', side='m'); M.dv(lo, (xd, z0), px(xd) + 9 + 11, num(dz0 - z0), side='m'); M.line([lo, hi_], .5, 'phantom', 'SECTION')
    # ---- faces: datum, flatness, angle, roughness
    s.datum((px(-ro) + 6, py(z0)), (px(-ro) + 6, py(z0) - 9), 'A', M); s.rough(px(-ro) + 18, py(z0), '3.2', up=-1, view=M); s.gtol(px(-ro) - 4, py(z0) - 9, ['flat', f'{num(.3 * S, 2)}'], M, ha='right')
    f1 = M.p(F(-.78 * E.r_sfl)); xd_ = f1[0] - 13; s.datum(f1, (xd_, f1[1] - 1.4), 'B', M); s.gtol(xd_ - 2.9, f1[1] + 1.4, ['flat', num(.2 * S, 2)], M, ha='right'); s.gtol(xd_ - 2.9, f1[1] - 4.2, ['ang', num(1. * S), 'A'], M, ha='right')
    s.t(xd_ - 2.9, f1[1] - 9.8, 'Ra 3.2, turned', MINPT, 'right', view=M, layer='DIM'); s.t(xd_ - 2.9, f1[1] - 13.4, 'in one pass', MINPT, 'right', view=M, layer='DIM')
    b0 = M.p(F(q(2080), P.t_fl)); s.ln([b0, (b0[0] + 14, b0[1] + 6), (b0[0] + 17, b0[1] + 6)], .4, view=M, layer='DIM', kind='lead'); s.arrow(b0, (-14, -6), view=M); w = s.gtol(b0[0] + 17, b0[1] + 6, ['par', num(.5 * S, 2), 'B'], M); s.t(b0[0] + 19 + w, b0[1] + 6, 'nut faces, spot faced, Ra 6.3', 8, 'left', view=M, layer='DIM')
    # ================ view on the nose flange
    N = View(s, sc(40), (0, 0), (598, 500)); hn = part('nose').shape.holes; rn_ = q(v('nose_flange_id')) / 2
    for r, lw, ls in ((E.r_sfl, 1., 'solid'), (rn_, 1., 'solid'), (P.r1, .5, 'hidden'), (P.r1 - LY.bed_wall(1.), .5, 'hidden'), (hn[0].pcd / 2, .4, 'centre'), (hn[1].pcd / 2, .4, 'centre'), (E.st_pcd / 2, .4, 'centre')): N.circle((0, 0), r, lw, ls, layer='CENTRE' if ls == 'centre' else 'CUT')
    ns = part('stator_frame').shape.kids[0].holes[0].n
    for pcd, d, n in ((hn[0].pcd, L.nose_bolt + 3, hn[0].n), (hn[1].pcd, L.nose_bolt + 3, hn[1].n), (E.st_pcd, L.stator_bolt + 3, ns)): [N.circle(polar(0, 0, pcd / 2, 90 + 360 * i / n), d / 2, .45, n=16) for i in range(n)]
    N.axis((-E.r_sfl - q(160), 0), (E.r_sfl + q(160), 0)); N.axis((0, -E.r_sfl - q(160)), (0, E.r_sfl + q(160))); N.title(598, 572, 'VIEW ON THE NOSE FACE', f'scale {st(40)}')
    for (r, a, at, t) in ((hn[0].pcd / 2, 200, (560, 436), f'{hn[0].n} x \u00d8{num(L.nose_bolt + 3)} on \u00d8{num(hn[0].pcd)}, for M{L.nose_bolt}'), (hn[1].pcd / 2, 215, (560, 431), f'{hn[1].n} x \u00d8{num(L.nose_bolt + 3)} on \u00d8{num(hn[1].pcd)}, for M{L.nose_bolt}'), (E.st_pcd / 2, 230, (560, 426), f'{ns} x \u00d8{num(L.stator_bolt + 3)} on \u00d8{num(E.st_pcd)}, for M{L.stator_bolt}')): s.t(at[0], at[1], t, 8, 'left', view=N, layer='DIM')
    s.gtol(637, 431, ['pos', f'\u00d8{num(1. * S)}', 'B'], N); s.t(560, 421, f'bore \u00d8{num(2 * rn_)}, outside {d_(E.r_sfl)}; holes on the vertical', 8, 'left', view=N, layer='DIM')
    # ================ view on the yaw face, from below
    s18 = cut_body(body, 180. / Y.n); rb_ = s18.bounds[2] - Y.r_dr; bh = sorted(g.bounds for g in s18.geoms if g.bounds[0] > Y.r_dr)[0][0] - Y.r_dr; K_ = View(s, sc(60), (0, 0), (752, 496)); ru = np.linalg.norm(part('yaw_studs_upper').at[0][:2, 3]) * 1e3; nu = part('yaw_studs_upper').qty
    an = [360 * (i + .5) / Y.n for i in range(Y.n)]; foot = unary_union([SP(ellipse(0, 0, ro, 180))] + [SP(ellipse(*polar(0, 0, Y.r_dr, a), rb_, 60)) for a in an] + [aff.rotate(sbox(ro - q(200), -rb_, Y.r_dr, rb_), a, origin=(0, 0)) for a in an]).difference(unary_union([SP(ellipse(0, 0, ri, 180))] + [SP(ellipse(*polar(0, 0, Y.r_dr, a), bh, 48)) for a in an])); K_.shape(foot, None, .9)
    K_.circle((0, 0), ru, .4, 'centre', 'CENTRE'); K_.circle((0, 0), Y.r_dr, .4, 'centre', 'CENTRE'); K_.circle((0, 0), Y.r_ii, .4, 'phantom', 'SECTION'); K_.circle((0, 0), Y.r_io, .4, 'phantom', 'SECTION'); [K_.circle(polar(0, 0, ru, 360 * (i + .5) / nu), (Y.bolt + 3) / 2, .35, n=10) for i in range(nu)]; g = Y.r_dr + rb_ + q(160); K_.axis((-g, 0), (g, 0)); K_.axis((0, -g), (0, g)); K_.title(752, 572, 'VIEW ON THE YAW FACE', f'from below, scale {st(60)}')
    s.t(690, 426, f'{Y.n} bosses on {d_(Y.r_dr)}, bore \u00d8{num(2 * bh)} H8, first at {num(180 / Y.n)}\u00b0 to the elbow plane', 8, 'left', view=K_, layer='DIM'); s.t(690, 421, f'{nu} x \u00d8{num(Y.bolt + 3)} on {d_(ru)}, for M{Y.bolt}; bore {d_(ri)}', 8, 'left', view=K_, layer='DIM')
    # ================ pattern table
    rows = [['Station', 'Along', 'x', 'z', 'Lean', 'Outside', 'Wall']]; 
    for sl_ in np.linspace(0, P.len, 11): t = LY.elbow_t(sl_); p, g = LY.elbow(t); rows.append([len(rows), num(sl_, 0), num(p[0], 0).replace('-', '\u2212'), num(p[2], 0), f'{abs(math.degrees(math.atan2(-g[0], g[2]))):.1f}\u00b0', d_(LY.elbow_r(t), 0), num(LY.bed_wall(t), 0)])
    y = s.table(520, 408, [15, 16, 17, 17, 16, 21, 14], rows, size=7.6, rh=4.7, title='CENTRE LINE FOR THE PATTERN, before fillets', align='crrrrrr')
    s.block(520, y - 3.4, 'x from the yaw axis, z above the tower top flange. The outside and the core are lofts through circles square to the line. Sizes are for the finished part, add shrinkage and machining stock.', 116, 7.6)
    # ================ door
    dw, dh_, fw, fh = hb.size.Y, hb.size.Z, cb.size.Y, cb.size.Z; O_ = View(s, sc(25), (0, 0), (580, 262)); slot = lambda w, h: LineString([(0, -(h - w) / 2), (0, (h - w) / 2)]).buffer(w / 2, 48); O_.shape(slot(fw, fh).difference(slot(dw, dh_)), None, .9); O_.axis((0, -fh / 2 - q(120)), (0, fh / 2 + q(120))); O_.axis((-fw / 2 - q(120), 0), (fw / 2 + q(120), 0)); O_.title(580, 322, 'DOOR, SEEN FROM THE REAR', f'laid flat, scale {st(25)}'); ox, oy = (lambda x: O_.p((x, 0))[0]), (lambda z: O_.p((0, z))[1])
    O_.dh((-dw / 2, 0), (dw / 2, 0), oy(-fh / 2) - 8, num(dw), side='c'); O_.dv((0, -dh_ / 2), (0, dh_ / 2), ox(-fw / 2) - 8, num(dh_), side='m'); O_.dv((0, -fh / 2), (0, fh / 2), ox(-fw / 2) - 16, num(fh), side='m'); O_.dh((-fw / 2, 0), (fw / 2, 0), oy(-fh / 2) - 16, num(fw), side='c'); O_.lead((dw / 2 * math.sqrt(.5), dh_ / 2 - dw / 2 + dw / 2 * math.sqrt(.5)), (ox(fw / 2) + 3, oy(fh / 2) - 4), f'R{num(dw / 2)}'); O_.lead((fw / 2 - (fw - dw) / 4, -q(300)), (ox(fw / 2) + 3, oy(-q(450))), f'frame, {num(q(130))} proud'); s.t(ox(fw / 2) + 6.8, oy(-q(450)) - 4.2, 'of the outside wall', 8, 'left', view=O_, layer='DIM')
    # ================ what does not work, measured on the solid
    F_ = lambda t, w, at: OP.append((t, w, at)); fin = s0.intersection(sbox(q(10), z1, ri - S, z1 + q(300)))
    if fin.area > 100 * S ** 2: b_ = fin.bounds; F_(f'A tongue of iron closes part of the tower opening on the downwind side: {b_[2] - b_[0]:.0f} long, {b_[3] - b_[1]:.0f} thick at the root and nothing at the tip. It comes from the core, whose lower end is cut square to the leaning centre line. It cannot be cast and blocks the ladder. Extend the core straight down to the face.', ((b_[0] + b_[2]) / 2, (b_[1] + b_[3]) / 2), (px(b_[0]) - 10, py(b_[3]) + 12))
    lip = s0.intersection(sbox(-ri - 2 * S, z0 - S, -ri - S, z1 + q(200))).bounds; th_ = lip[3] - lip[1]
    if th_ < .8 * P.t_base: F_(f'For the same reason the inner lip of the foot is only {th_:.0f} thick on the upwind side, where {num(P.t_base)} is asked for.', (-ri - q(40), z0 + th_), (px(-ri) + 10, py(z0 + th_) + 14))
    from build123d import Plane, Vector
    c1 = cut_plane(body, Plane(origin=(0, 0, z1 + q(60)), x_dir=(1, 0, 0), z_dir=(0, 0, 1))); rm = room(c1, [polar(0, 0, ru, 360 * (i + .5) / nu) for i in range(nu)])
    if rm < AF[Y.bolt] * .58: F_(f'The {nu} studs M{Y.bolt} to the yaw ring stand on {d_(ru)}, right under the wall: a nut there is inside solid iron. The hole also leaves {ru - Y.r_ii - (Y.bolt + 3) / 2:.1f} of steel to the bore of the yaw ring, and it is not in the casting model. See N-206 for a way out.', (ru, z0 + q(70)), (px(ru) + 2, py(z0) - 8))
    pl = bed.plane_at(1); cn = cut_plane(body, Plane(origin=pl.origin - pl.z_dir * (P.t_fl + q(50)), x_dir=pl.x_dir, z_dir=pl.z_dir)); tool = tensioner(L.nose_bolt) / 2; nut = AF[L.nose_bolt] * 1.1547 / 2; fr = {k: room(cn, [polar(0, 0, p_ / 2, 360 * i / n_) for i in range(n_)]) for k, p_, n_ in (('inner nose row', hn[0].pcd, hn[0].n), ('outer nose row', hn[1].pcd, hn[1].n), ('stator row', E.st_pcd, ns))}; bad = {k: x for k, x in fr.items() if x < tool}
    if bad: F_(f'A tensioner for M{L.nose_bolt} is about {2 * tool:.0f} across (rule in cad/support). Room round the stud, as a radius: ' + ', '.join(f'{k} {x:.0f}' for k, x in fr.items()) + f'. A nut needs {nut:.0f}, the tool {tool:.0f}: ' + ' and '.join(bad) + ' can be fitted but not tensioned. Move the circles away from the wall, or use a slimmer tool.', F(-hn[1].pcd / 2, P.t_fl + q(30)), (px(P.p1[0]) + 34, py(P.p1[2] - q(2050))))
    F_('Neither machined face has a spigot, though the parts list says the nose and the yaw ring are located by one. Holes alone let the nose sit 1.5 out of place. Turn a step 12 deep on each face.', F(-rn_ - q(30)), (px(P.p1[0]) - 22, py(P.p1[2] - rn_) + 10))
    tip = (Y.d_pin / 2 + Y.mod); 
    if bh - tip < q(3): F_(f'The pinion is \u00d8{num(2 * tip)} over its teeth and the boss bore is \u00d8{num(2 * bh)}: {abs(2 * (bh - tip)):.0f} clearance, the drive cannot be lowered through it. Bore the boss to \u00d8{num(2 * bh + q(15), 0)}.', (Y.r_dr * .999, 0), (0, 0))
    mass = body.volume * bed.core.DENS['cast_iron'] * 1e-12 if hasattr(bed, 'core') else body.volume * core.DENS['cast_iron'] * 1e-12
    F_(f'{mass:.0f} t in one pour, the published bedplate weighs {D["masses"]["reference_items"]["bedplate"] / 1e3:.0f} t. Few foundries pour this. Ask one before anything else is fixed. The fillets in the model are cones and the inside corners are sharp: the pattern shop has to blend them, R{num(q(150), 0)} outside and R{num(q(80), 0)} inside.', F(q(1800), P.t_fl + q(60)), (px(P.p1[0]) + 41, 520))
    y = 398; s.t(645, y, 'OPEN POINTS, to settle before any metal is cut', 9, 'left', True, c=RED); y -= 5.4
    for i, (t_, w, at) in enumerate(OP, 1):
        if at != (0, 0): M.flag(w, at, i)
        else: K_.flag(polar(0, 0, Y.r_dr, 18), (K_.p(polar(0, 0, Y.r_dr, 18))[0] + 3, 540), i)
        s.flag(648, y - .4, i); y = s.block(653, y, t_, 177, 8) - 1.1
    # ================ notes
    y = s.notes(20, 160, 'CASTING', ['EN-GJS-400-18-LT to EN 1563, ferritic. Tensile and notched bar samples at \u221220 \u00b0C from blocks cast on at both flanges and at the elbow.', 'Resin bonded sand, one core that leaves through the tower opening. Draft 2\u00b0 on outside faces and bosses.', 'Chills at both flanges and at the door frame. Pour in under 4 minutes, leave in the sand below 300 \u00b0C.', 'Casting tolerance ISO 8062-3, grade DCTG 13 for sizes and GCTG 7 for form. Wall \u00b18, never below nominal minus 8.', 'Machining stock: 15 on both flange faces and bores, 12 on boss faces.', 'Ultrasonic test to EN 12680-3: severity level 2 in both flanges and 300 beside them, and round the door; level 3 elsewhere. No chunky graphite at the flange roots, check by replica.', 'Magnetic particle test of the door edge and of all fillets after blasting. No weld repair without the designer.'], 236, 8)
    s.notes(268, 160, 'MACHINING', ['Clamp on the yaw face pads. Machine nose face, bore and all three bolt circles in one setting, then turn the part and machine the yaw face from datum B.', f'Angle 96\u00b0 between the faces: {num(1. * S)} over the nose face is allowed, because nose and stator stand on the same face and the air gap does not see it.' if L.tilt == 6 else 'Angle between the faces as shown.', f'Flatness of the nose face {num(.2 * S, 2)} does matter: it goes straight into the tilt of the inner rings and into the air gap.', 'Spot faces for nuts 4 deep at most, square to the holes within 0.3 in 100.', 'Door edge: grind R10 inside and out, Ra 6.3, no notch left.', 'Paint after machining; joint faces stay bare, friction class by zinc silicate 60 \u00b5m.', 'Four lifting eyes M100 in cast pads, positions with the foundry.'], 236, 8)
    s.titleblock('EN-GJS-400-18-LT ductile iron, EN 1563', part('bedplate').process.split(',')[0] + ', stress relieved at 550 \u00b0C, machined on a floor borer', f'{mass:.0f} t finished', f'{st(20)}, views as marked', 'as cast, blasted', 'cast ISO 8062-3 DCTG 13; machined \u00b10.5 up to 1000, \u00b11 above')
    return s


# ================================================================ N-204
def sheet_outline():
    """the punched sheet: traced polygon with true arcs at the tooth tips and at the back. Returns an Out in (y, r)"""
    P_ = [tuple(p) for p in part('stator_core').shape.kids[0].pts]; r = [math.hypot(*p) for p in P_]; n = len(P_); vb, xy = [], []; i = 0; tol = 1e-3 * S; back = [k for k in range(n) if abs(r[k] - E.r_sy) < tol]
    while i < n:
        j = None
        if i == back[0]: j = back[-1]; m = P_[back[len(back) // 2]]
        elif i + 2 < n and all(abs(r[i + k] - E.r_so) < tol for k in range(3)): j = i + 2; m = P_[i + 1]
        if j: vb.append((*P_[i], bulge_of(P_[i], m, P_[j]))); xy += arc_pts(P_[i], m, P_[j], 48 if i == back[0] else 6)[:-1]; i = j
        else: vb.append((*P_[i], 0.)); xy.append(P_[i]); i += 1
    o = Out.__new__(Out); o.vb, o.xy, o.sp = vb, xy, SP(xy); return o


def openpoints(s, x, y, width, OP, size=8, flags=True):
    """red list; every entry is (text, view or None, world point, paper place of the triangle)"""
    s.t(x, y, 'OPEN POINTS, to settle before any metal is cut', size + 1, 'left', True, c=RED); y -= 5.4
    for i, (t, vw, w, at) in enumerate(OP, 1):
        if vw is not None: vw.flag(w, at, i)
        s.flag(x + 3, y - .4, i); y = s.block(x + 8, y, t, width - 8, size) - 1.1
    return y


def n204():
    s = Sheet('N-204', 'stator_lamination', 'Stator sheet, one segment', 'A2'); O = sheet_outline(); sp = O.sp; b = sp.bounds; nt = E.slots // E.nseg; tp = 2 * math.pi / E.slots; hw = E.tooth_w / 2; OP = []; raw = part('stator_core').shape.kids[0].pts
    A_ = lambda i: (i + .5 - nt / 2) * tp; at = lambda r, a: (-r * math.sin(a), r * math.cos(a)); turn = lambda g, a: aff.rotate(g, math.degrees(a), origin=(0, 0))
    M = View(s, sc(5), (0, E.r_sy), (222, 334)); M.shape(O, 'c', 1.); M.axis((0, E.r_sy - q(50)), (0, E.r_so + q(50)))
    e = max(O.xy, key=lambda p: p[0]); xs = [p for p in O.xy if abs(math.hypot(*p) - E.r_sy) < .01 * S]; M.dh((-e[0], e[1]), e, 391, num(2 * e[0], 2), side='m'); M.dh(min(xs), max(xs), 312, num(max(xs)[0] - min(xs)[0], 2), side='m'); M.title(222, 404, 'SHEET', f'{nt} teeth, {360 / E.nseg:g}\u00b0, scale {st(5)}')
    M.lead(at(E.r_so, A_(9)), (64, 374), f'R{num(E.r_so, 3)} \u00b10.05, tooth tips', ha='right'); M.lead(at(E.r_sy, tp * 2.5), (150, 321), f'R{num(E.r_sy, 3)} \u00b10.05, back', ha='right'); s.t(400, 392, 'DXF: layer CUT holds this outline and nothing else,', 8, 'left'); s.t(400, 388, 'one closed polyline with true arcs, real millimetres,', 8, 'left'); s.t(400, 384, 'origin on the shaft axis. No kerf offset is included.', 8, 'left')
    # ================ detail A: one tooth, 1:1
    w = (-tp * E.r_so * .54, E.r_sy - q(6), tp * E.r_so * .54, E.r_so + q(7)); A = View(s, sc(1), (w[0], w[1]), (30, 84), clip=w); A.shape(turn(sp, -A_(6)), 'c', 1.2, layer='SECTION')
    r0 = E.r_sb + q(rg('slot_bottom_pad_mm', 1.5)); li = q(rg('slot_liner_mm', .5)); wd = SP(part('slot_wedge').shape.kids[0].pts)
    for g in (-1, 1): y0, y1 = sorted((g * (hw + li), g * (hw + li + E.coil_w))); A.line([(y0, r0), (y1, r0), (y1, r0 + E.coil_h), (y0, r0 + E.coil_h), (y0, r0)], .4, 'phantom', 'SECTION'); A.line(list(turn(wd, g * tp / 2).exterior.coords), .4, 'phantom', 'SECTION')
    A.frame(); A.title(30 + (w[2] - w[0]) * A.k / 2, 300, 'DETAIL A', f'tooth and half slots, scale {st(1)}; coil and wedge in thin lines'); ax_ = lambda p: A.p(p); rt_ = E.r_so - q(60)
    A.dh((-hw, rt_), (hw, rt_), ax_((0, rt_))[1], f'{num(E.tooth_w, 2)} \u00b10.05', side='m'); fl = math.sqrt(E.r_sb ** 2 - hw ** 2); A.dv((q(20), E.r_so), (hw + q(20), E.r_sb), 180, f'{num(E.slot_depth, 2)} \u00b10.1', side='m'); A.dv((hw + q(20), E.r_sb), (hw + q(20), E.r_sy), 180, f'{num(E.stator_yoke, 2)} \u00b10.1', side='m')
    A.lead((hw, E.r_sb + q(.4)), (ax_((hw, 0))[0] + 4, ax_((0, E.r_sb))[1] - 14), 'corner R0.5 max'); s.gtol(ax_((-hw, 0))[0] + 3, ax_((0, E.r_so - q(100)))[1], ['line', '0.05'], A); s.t(ax_((-hw, 0))[0] + 3, ax_((0, E.r_so - q(107)))[1] - .5, 'whole outline', 8, 'left', bg=True, view=A, layer='DIM')
    # ================ detail B: wedge groove, 5:1
    loc = [((x := turn(Point(p), -A_(0))).x, x.y) for p in raw[1:6]]; c = [p for p in loc]; w = (hw - q(10), E.r_so - q(23), hw + q(9), E.r_so + q(1.5)); G = View(s, sc(.2), (w[0], w[1]), (212, 168), clip=w); G.shape(turn(sp, -A_(6)), 'c', 1.2, layer='SECTION'); G.frame(); G.title(260, 300, 'DETAIL B', f'wedge groove, scale {st(.2)}')
    gy = sorted({round(p[1], 2) for p in loc[1:5]}); X = lambda y: G.p((y, 0))[0]; dp_ = max(p[0] for p in loc) - min(p[0] for p in loc); tipr = math.sqrt(E.r_so ** 2 - hw ** 2)
    for a, b_ in zip(gy + [tipr], (gy + [tipr])[1:]): G.dv((hw, a), (hw, b_), X(hw) + 14, num(b_ - a), side='m')
    G.dh((hw - dp_, gy[1]), (hw, gy[0]), G.p((0, gy[0]))[1] - 11, f'{num(dp_)} \u00b10.05', side='r')
    # ================ detail C: joint of two segments, 2:1
    aj = nt / 2 * tp; w = (-q(17), E.r_sy - q(5), q(17), E.r_sb + q(9)); C = View(s, sc(.5), (w[0], w[1]), (326, 168), clip=w); C.shape(turn(sp, -aj), 'c', 1.2, layer='SECTION'); C.shape(turn(sp, aj), 'd', 1.2, layer='SECTION'); C.frame(); C.title(360, 300, 'DETAIL C', f'joint in the middle of a slot, scale {st(.5)}'); gp = turn(sp, -aj).distance(turn(sp, aj)); C.dh((-gp / 2, E.r_sb - q(14)), (gp / 2, E.r_sb - q(14)), C.p((0, E.r_sb - q(14)))[1], f'{num(gp, 2)} gap', side='r')
    # ================ data
    t_ = .5; pk = (E.stack - E.ducts * E.duct_w) / (E.ducts + 1); per = int(round(pk * .97 / t_)) * (E.ducts + 1); area = sp.area; cut = SP(O.xy).exterior.length; gr = json.loads((ROOT / 'analysis/nacelle/generator/materials.json').read_text())['lamination']['grade']; cad = part('stator_core').material.split()[0]
    s.table(212, 152, [48, 47, 78], [['Sheet data', '', 'Remark'], ['Steel', gr, 'grade used in the loss sums'], ['Thickness', f'{t_} \u00b10.03', 'one coil lot for each segment'], ['Teeth', f'{nt}, every {360 / E.slots:g}\u00b0', 'half a slot at each end of the segment'], ['Coating', 'C5 both sides, 1 to 2 \u00b5m', 'touch up is not needed after punching'], ['Burr', '0.03 max', 'all burrs to the same side, then roll flat'], ['Sheets for a segment', f'{per}', f'{E.ducts + 1} packets of {num(pk, 2)}, 0.97 filled'], ['Sheets for the machine', f'{per * E.nseg}', f'{E.nseg} segments'], ['Mass of one sheet', f'{area * t_ * 7.65e-6:.3f} kg', f'{area * t_ * 7.65e-6 * per * E.nseg / 1e3:.1f} t in all'], ['Length of cut', f'{cut / 1e3:.2f} m', 'closed outline'], ['Strip', f'{num(b[3] - b[1] + q(6), 0)} wide', f'{num(b[2] - b[0], 0)} along the rolling direction']], size=7.6, rh=4.7)
    s.notes(20, 74, 'NOTES', ['Punch with one compound tool, or cut by laser for the first machine. Laser: melt edge below 0.03, no weld bead, coating burnt back 1 mm at most.', 'All burrs point to the same end of the stack. Mix sheets from both edges of the strip inside a packet, so that its thickness wedge evens out.', f'Do not lap sheets across the joint: each segment must lift out alone. The joint sits in the middle of a slot, so no coil crosses it.', 'Duct sheets: every packet ends with one sheet that carries spot welded spacers ' + f'{num(E.duct_w)} high, one on each tooth and two in the yoke.', 'Check tooth width, groove and both radii on the first sheet, every 5000th sheet and the last.'], 365, 8)
    # ================ open points
    F_ = lambda t, vw=None, w=None, at=None: OP.append((t, vw, w, at)); pull = rg('pull_per_segment_kN') * SF2
    F_(f'The sheet has nothing to hold it. The parts list names two dovetail keys on the frame rim and six M20 bolts through the yoke; the outline has neither slot nor hole. The magnets pull the segment outward with {pull:.0f} kN: {pull * 1e3 / E.stack / 2:.0f} N for each mm of length on each of two dovetails. Do not order a punch tool before this is drawn.', M, at(E.r_sy + q(6), A_(8) - tp / 2), (165, 318))
    F_(f'An M20 hole in a yoke of {num(E.stator_yoke, 2)} leaves {(E.stator_yoke - q(22)) / 2:.0f} on each side, where the field is already {rg("stator_yoke_field_T"):.2f} T. Put the bolts behind the teeth, not behind the slots.', A, (q(20), E.r_sy + q(20)), (ax_((q(20), 0))[0] + 17, 97))
    if cad != gr: F_(f'The CAD parts list says {cad}, the loss sums use {gr}. One of them has to change before steel is bought.')
    rec, wr = E.r_so - max(p[1] for p in part('slot_wedge').shape.kids[0].pts), q(rg('wedge_recess_mm', 0))
    if abs(rec - wr) > .5 * S: F_(f'Wedge top lies {num(rec)} below the tooth tip here, the field model has {num(wr)}. The groove is {num(gy[-1] - gy[0])} high, the wedge in the field model {num(q(rg("wedge_height_mm")))}.', G, (hw, gy[2]), (X(hw) + 32, G.p((0, gy[2]))[1] - 6))
    k_ = E.r_sy * (1 - math.cos(math.pi / E.slots)); F_(f'The CAD model draws the back as {nt} flats, up to {k_:.2f} inside the true radius. This sheet and its DXF use the true arc, so that the segment seats on the turned rim.', M, at(E.r_sy, -tp * 3.5), (300, 319)); F_('Inside corners at the slot bottom and at the grooves are sharp in the model. A punch needs R0.3 to R0.5 there.', A, (hw, E.r_sb), (ax_((hw, 0))[0] + 15, ax_((0, E.r_sb))[1] + 12))
    openpoints(s, 402, 292, 180, OP)
    s.titleblock(f'Electrical steel {gr}, {t_} thick, coated both sides', 'punched or laser cut, deburred, sorted in packets', f'{area * t_ * 7.65e-6:.3f} kg', f'{st(5)}, details as marked', 'cut edge', 'outline within 0.05 of the DXF')
    return s


# ================================================================ N-205
def n205():
    s = Sheet('N-205', 'magnet_row', 'Magnet row, carrier, key and hood', 'A1'); car, key, hood, mag = (part(k).shape for k in ('magnet_carrier', 'magnet_key', 'magnet_hood', 'magnet_row')); mag = part('magnet_row').mesh; np_ = E.poles; pa = 2 * math.pi / np_; OP = []
    turn = lambda g, a: aff.rotate(g, math.degrees(a), origin=(0, 0)); Cp, Kp, Hp, Mp = (SP(g.pts).buffer(0) for g in (car, key, hood, mag)); rmax, rmin = Cp.bounds[3], Cp.bounds[1]; zi, zt = Mp.bounds[1], Mp.bounds[3]; wm = Mp.bounds[2] - Mp.bounds[0]; wc = Cp.bounds[2] - Cp.bounds[0]; bore = min(p[1] for p in part('rotor_rim').shape.pts)
    lbl = q(rg('magnet_block_length_mm')); nl = max(1, round(E.stack / lbl)); nw = max(1, round(int(rg('magnet_blocks_per_pole')) / nl)); gap = q(.3); lb = (E.stack - (nl - 1) * gap) / nl; wb = (wm - (nw - 1) * gap) / nw; nsb = int(part('magnet_key').held.split()[0]); kb = int(part('magnet_key').name.split('M')[-1]); hh = kb / 2; th = -Hp.bounds[0] - wm / 2; lk = car.u1 - car.u0; ps = E.stack / nsb; boxes = part('magnet_carrier').mesh.boxes
    pull, tq = rg('pull_per_pole_kN') * SF2, rg('rated_torque_MNm') * 1e9 * S ** 3 / (E.r_mi + E.magnet_h / 2) / np_; land = wc / 2 - q(3) - wm / 2 - th; free = Cp.distance(turn(Kp, pa / 2)); bow = wc ** 2 / 8 / rmax; lap = rmax - bore; dseat = rmax - lap
    def ring(r0, r1, a): return SP([(-r0 * math.sin(t), r0 * math.cos(t)) for t in np.linspace(-a, a, 60)] + [(-r1 * math.sin(t), r1 * math.cos(t)) for t in np.linspace(a, -a, 60)])
    def across(V, lw=1., grain=True):
        """one pole, its two keys and the edges of the neighbours, cut across the shaft"""
        V.shape(ring(bore, E.r_ro, pa * 1.2), 'a', lw)
        for j in (-1, 0, 1):
            V.shape(turn(Cp, j * pa), 'd', lw)
            if j == 0:
                for i in range(nw): x0 = -wm / 2 + i * (wb + gap); V.shape(sbox(x0, zi, x0 + wb, zt).intersection(Mp), 'f' if i % 2 else 'e', .8 * lw)
            else: V.shape(turn(Mp, j * pa), 'e', .8 * lw)
            V.shape(turn(Hp, j * pa), None, .6 * lw, fill='#111111')
        for j in (-.5, .5):
            V.shape(turn(Kp, j * pa), 'c', lw); r0 = Kp.bounds[1]; e = Kp.bounds[1] + q(45)      # countersunk screw
            scr = SP([(-kb, r0), (kb, r0), (kb / 2, r0 + hh), (kb / 2, e), (-kb / 2, e), (-kb / 2, r0 + hh)]); V.shape(turn(scr, j * pa), 'h', .8 * lw); V.shape(turn(sbox(-kb / 2, e, kb / 2, e + q(5)), j * pa), None, .6 * lw)
    # ================ across the shaft
    w = (-q(98), E.r_mi - q(12), q(98), E.r_ri + q(42)); M = View(s, sc(.5), (w[0], w[1]), (42, 338), clip=w); across(M); M.frame(); xc = lambda y: M.p((y, 0))[0]; yc = lambda r: M.p((0, r))[1]; M.title(xc(0), 575, 'CUT ACROSS THE SHAFT', f'one pole seen from the rear, scale {st(.5)}; the stator is below')
    for g in (-1, 0, 1): M.axis((g * w[1] * math.tan(pa / 2), w[1]), (g * w[3] * math.tan(pa / 2), w[3]))
    ya = yc((zi + zt) / 2); xa = M.p((-wm / 2 + 1.5 * wb, 0))[0]; s.ln([(xa - 8, ya + 14), (xa - 8, ya - 9)], 1.6, view=M, layer='DIM'); s.arrow((xa - 8, ya - 16), (0, -1), view=M, size=7); s.t(xa + 4, ya, 'N', 14, b=True, bg=True, view=M); xb = M.p((-wm / 2 + 2.5 * wb, 0))[0]
    for i, t_ in enumerate(('Even poles: north', 'face to the stator.', 'Odd poles: south', 'face to the stator.')): s.t(xb, ya + 8 - i * 4.4, t_, 8, bg=True, view=M)
    M.dh((-wm / 2, zi + q(20)), (wm / 2, zi + q(20)), yc(E.r_mi) - 12, num(wm, 2) + ' \u00b10.2', side='c'); M.dh((-wc / 2, rmax - q(1)), (wc / 2, rmax - q(1)), yc(rmax) + 15, num(wc, 2) + ' h9', side='c')
    M.dv((-wm / 2, zi), (-wm / 2, zt), 34, f'{num(zt - zi, 2)} \u00b10.1', side='m'); M.dv((-wc / 2, rmin), (-wc / 2, rmax), 34, f'{num(rmax - rmin)} \u00b10.05', side='u'); X = xc(q(98)) + 5
    M.lead((q(93), bore + q(28)), (X, yc(bore + q(30))), 'Rotor rim'); M.lead((wc / 2 - q(8), rmax - q(3)), (X, yc(rmax + q(9))), 'Carrier plate'); M.lead((math.sin(pa / 2) * rmin + q(11.6), math.cos(pa / 2) * rmin - q(1.5)), (X, yc(rmin - q(12))), 'Key'); M.lead((wm / 2 + th, E.r_mi + q(24)), (X, yc(E.r_mi + q(24))), 'Hood'); M.lead((wm / 2 - wb / 2, zi + q(12)), (X, yc(E.r_mi + q(8))), 'Magnet block')
    # ================ from the air gap
    N = View(s, sc(5), (E.u0, 0), (52, 282)); N.shape(sbox(car.u0, -wc / 2, car.u1, wc / 2), None, .9)
    N.shape(sbox(E.u0, -wm / 2, E.u1, wm / 2), None, .5)
    for i in range(1, nl): a = E.u0 + i * (lb + gap) - gap / 2; N.line([(a, -wm / 2), (a, wm / 2)], .35)
    for j in range(1, nw): b = -wm / 2 + j * (wb + gap) - gap / 2; N.line([(E.u0, b), (E.u1, b)], .35)
    for bx in boxes: N.shape(sbox(bx[0], bx[2], bx[1], bx[3]), 'g', .5)
    ky = pa * E.r_ri / 2; kw = Kp.bounds[2]; p0 = E.u0 + .5 * ps; pe = E.u1 - .5 * ps
    for g in (-1, 1): N.shape(sbox(car.u0, g * ky - kw, car.u1, g * ky + kw), None, .7); [N.circle((E.u0 + (j + .5) * ps, g * ky), kb, .5, n=20) for j in range(nsb)]; N.axis((car.u0 - q(30), g * ky), (car.u1 + q(30), g * ky))
    yn = N.p((0, 0))[1]; N.title(270, 318, 'VIEW FROM THE AIR GAP', f'hood left out, {nl} x {nw} blocks, scale {st(5)}; front end on the left'); N.dh((car.u0, -ky), (car.u1, -ky), yn - 38, num(lk) + ' \u00b10.3', side='m'); N.dh((p0, -ky), (pe, -ky), yn - 30, f'{nsb - 1} x {num(ps, 2)} = {num(pe - p0, 1)}, screws M{kb}', side='m'); N.dh((car.u0, -ky), (p0, -ky), yn - 30, num(p0 - car.u0, 1), side='l'); N.dv((car.u0, -ky), (car.u0, ky), 38, num(2 * ky, 2), side='m')
    # ================ along the shaft, both ends and a key
    r0, r1 = E.r_mi - q(6), bore + q(30); wd = q(104)
    def along(x, u0, what, ttl, sub):
        V = View(s, sc(1), (u0, r0), (x, 128), clip=(u0, r0, u0 + wd, r1)); rf = max(car.u0 - q(200), V.w0[0] - 1); V.shape(sbox(V.w0[0] - 9, bore, min(max(p[0] for p in part('rotor_rim').shape.pts), u0 + wd + 9), r1 + 9), 'a', 1.)
        if what == 'key':
            V.shape(sbox(key.u0, Kp.bounds[1], key.u1, Kp.bounds[3]), 'c', 1.); k0 = Kp.bounds[1]; e = k0 + q(45); V.shape(sbox(p0 - kb / 2, e, p0 + kb / 2, e + q(5)), None, .6); V.shape(SP([(p0 - kb, k0), (p0 + kb, k0), (p0 + kb / 2, k0 + hh), (p0 + kb / 2, e), (p0 - kb / 2, e), (p0 - kb / 2, k0 + hh)]), 'h', .8); V.axis((p0, k0 - q(6)), (p0, r1))
        else:
            V.shape(sbox(car.u0, rmin, car.u1, rmax), 'd', 1.)
            for i in range(nl):
                a = E.u0 + i * (lb + gap)
                if a + lb > u0 and a < u0 + wd: V.shape(sbox(a, zi, a + lb, zt), 'f' if i % 2 else 'e', .8)
            V.shape(sbox(hood.u0, E.r_mi, hood.u1, zi), None, .5, fill='#111111'); [V.shape(sbox(b[0], b[4], b[1], b[5]), 'c', .9) for b in boxes]
        V.frame(); V.title(x + wd * V.k / 2, 128 + (r1 - r0) * V.k + 8.6, ttl, sub); return V
    F_ = along(48, car.u0 - q(18), 'f', 'FRONT END', f'cut in the middle of a magnet, scale {st(1)}'); R_ = along(186, car.u1 + q(18) - wd, 'r', 'REAR END', 'brake disc end'); K_ = along(324, car.u0 - q(4), 'key', 'KEY', 'cut through the first screw')
    b0 = min(boxes, key=lambda b: b[0]); F_.dh((b0[0], b0[4]), (b0[1], b0[4]), 116.5, num(b0[1] - b0[0]), side='l'); F_.dv((b0[0], b0[4]), (b0[0], b0[5]), 42, num(b0[5] - b0[4], 1), side='m'); a = E.u0 + lb + gap; F_.dh((E.u0, zi), (E.u0 + lb, zi), 122, num(lb, 2) + ' \u00b10.05', side='m'); F_.dv((car.u0, rmin), (car.u0, rmax), 42, num(rmax - rmin), side='u')
    F_.lead((a - gap / 2, zi + q(30)), (156, 160), f'glue {num(gap)}'); b1 = max(boxes, key=lambda b: b[0]); R_.dh((E.u1, zi), (car.u1, rmin), 122, num(car.u1 - E.u1), side='r'); K_.dv((p0, Kp.bounds[1]), (p0, Kp.bounds[3]), 432, num(Kp.bounds[3] - Kp.bounds[1]) + ' \u00b10.05', side='m'); K_.lead((p0 + kb * .8, Kp.bounds[1] + q(.6)), (404, 136), f'M{kb}', ha='left')
    # ================ corner, 5:1
    yk = E.r_ri * math.sin(pa / 2); w = (yk - q(21), rmin - q(9), yk + q(17), rmax + q(8)); C = View(s, sc(.2), (w[0], w[1]), (560, 408), clip=w); across(C, 1.3); C.frame(); C.title((C.p((w[0], 0))[0] + C.p((w[2], 0))[0]) / 2, 575, 'DETAIL A', f'foot of the hood, carrier and key, scale {st(.2)}')
    cy, cx = (lambda r: C.p((0, r))[1]), (lambda y: C.p((y, 0))[0]); C.dh((wm / 2 + th, rmin), (wc / 2 - q(3), rmin), cy(w[1]) - 7, f'{num(land, 2)} flat for the weld', side='l'); C.dv((wc / 2, rmin + q(3)), (wc / 2 - q(3), rmin), 552, f'{num(q(3))} x 45\u00b0', side='u')
    C.lead((wm / 2 + th * .5, rmin - q(4)), (548, cy(rmin - q(6))), f'Hood {num(th)}', ha='right'); C.lead((wm / 2 + th, rmin), (548, cy(rmin - q(2.6))), 'Laser weld all along, tight', ha='right'); C.lead((wc / 2 + q(.25), rmax - q(5)), (548, cy(rmax - q(2))), f'{num(q(.5))} each side, drawn', ha='right'); C.lead((yk + q(11.8), rmin - q(1.5)), (cx(w[2]) + 4, cy(rmin - q(5))), f'Key, lip {num(q(6))} thick'); C.lead((yk + q(3), rmin - q(5.2)), (cx(w[2]) + 4, cy(rmin - q(8))), f'M{kb}, 90\u00b0 head, staked'); C.lead((yk + q(15), rmin + q(5)), (cx(w[2]) + 4, cy(rmin + q(5))), 'Next carrier'); C.lead((yk + q(12), rmax + q(5)), (cx(w[2]) + 4, cy(rmax + q(5))), 'Rotor rim')
    # ================ sizes and forces
    rows = [['Part', 'For the machine', 'Size', 'Limits', 'Material'], ['Magnet block', f'{np_ * nl * nw}', f'{num(wb, 2)} x {num(lb, 2)} x {num(zt - zi, 2)}', '\u00b10.05 on width and length, \u00b10.03 on height', 'NdFeB ' + str(rg('magnet_grade')) + ', aluminium vapour coat 10 to 20 \u00b5m'], ['Magnet row', f'{np_}', f'{num(wm, 2)} x {num(E.stack)} x {num(zt - zi, 2)}', 'height \u00b10.1, face flat within 0.1', f'{nw} x {nl} blocks, {num(gap)} glue in each joint'],
            ['Carrier plate', f'{np_}', f'{num(wc, 2)} x {num(lk)} x {num(rmax - rmin)}', f'width h9, thickness \u00b10.05, flat 0.2', part('magnet_carrier').material.split()[0] + 'J2+N, carries flux'], ['Hood', f'{np_}', f'{num(th)} sheet, {num(E.stack)} long', 'inside width +0.2 / +0.1 on the magnet row', '1.4301, soft, not magnetic'], ['Key', f'{np_}', f'{num(2 * kw)} x {num(Kp.bounds[3] - Kp.bounds[1])} x {num(key.u1 - key.u0)}', 'both 45\u00b0 faces \u00b10.05 from the middle', '1.4301'], ['Countersunk screw', f'{np_ * nsb}', f'M{kb} x {num(q(45), 0)}', 'tightened to 60 % of yield', 'A4-80'], ['End stop', f'{2 * np_}', f'{num(boxes[0][3] - boxes[0][2], 1)} x {num(b0[5] - b0[4], 1)} x {num(b0[1] - b0[0])}', 'in contact with the last block', '1.4301']]
    y = s.table(500, 386, [34, 27, 62, 74, 129], rows, size=7.6, title='PARTS AND LIMITS', rh=5); mk = lambda k: MASS.get(k, 0) / np_
    A_ = wm * E.stack; y = s.table(500, y - 9, [96, 36, 194], [['Load on one pole', 'Value', 'What it means'], ['Pull towards the stator', f'{pull:.1f} kN', f'{pull * 1e3 / A_:.2f} MPa in the glue if the glue carries all; {pull * 1e3 / (2 * th * E.stack):.0f} MPa in the two hood walls if the hood carries all'], ['Push sideways at full power', f'{tq / 1e3:.1f} kN', f'{tq / A_:.2f} MPa of shear in the glue; goes from the carrier edge into the key'], [f'Pull on one key screw', f'{pull / nsb:.1f} kN', 'each key carries half of two carriers']], size=7.6, title='FORCES, from analysis/nacelle/generator/results.json, uniform share assumed', rh=5)
    # ================ notes
    s.notes(20, 113, 'NOTES', ['Grind the blocks to height in sets for one pole, then coat. Glue between blocks: epoxy with 0.3 glass beads; it also keeps eddy currents inside one block. The joint must insulate: check 100 V between neighbours.', 'Glue the row on the carrier plate in a jig, blocks not magnetised. Grit blast the plate Sa 2\u00bd, glue within 4 hours, cure under a flat bar.', f'Slide the hood over the row, weld both feet with a laser, tight all along. Keep the magnet below 100 \u00b0C while welding: short runs, copper bar beside the seam.', 'Magnetise the finished row in the carrier with one pulse through its height. Measure the flux of every row and record it.', f'Stamp the front end of the carrier N or S (the pole that faces the stator) and the pole number 0 to {np_ - 1}, letters 6 high. Paint N red and S green. Even numbers are N.', 'Fit the rows before the rotor goes over the stator. Screw the keys on loose, then push each row in from the rear between two keys with a screw jack: a free row jumps to the rim and breaks. Work from pole 0 both ways, N and S in turn.', f'When all rows are in, tighten the screws from the middle to both ends with thread lock, then stake each head at two points.'], 420, 8, gap=.6)
    # ================ front end view
    ev = View(s, sc(1), (0, r0), (666, 96), clip=(-q(98), r0, q(98), bore + q(26))); ev.shape(ring(bore, E.r_ro, pa * 1.2), None, .9)
    for j in (-1, 0, 1):
        ev.shape(turn(Cp, j * pa), None, .9); ev.shape(turn(Mp, j * pa), None, .6); ev.shape(turn(Hp, j * pa), None, .5, fill='#111111'); ev.shape(turn(sbox(b0[2], b0[4], b0[3], b0[5]), j * pa), None, .9)
        [ev.circle(turn(Point(g * wm * .2, (b0[4] + b0[5]) / 2), j * pa).coords[0], q(6), .6, n=30) for g in (-1, 1) if abs(j * pa * E.r_ri + g * wm * .2) < q(90)]
    for g in (-.5, .5): ev.shape(turn(Kp, g * pa), None, .9)
    ev.frame(); ev.title(666, 96 + (bore + q(26) - r0) * ev.k + 8.6, 'VIEW ON THE FRONT END', f'scale {st(1)}'); s.t(ev.p((-wc * .42, 0))[0], ev.p((0, (rmin + rmax) / 2))[1], 'N 0', 9, b=True, view=ev); ev.lead((-wc * .38, (rmin + rmax) / 2 + q(2)), (556, ev.p((0, rmax + q(9)))[1]), 'Pole and number', ha='right'); ev.lead((b0[2] + q(3), b0[4] + q(6)), (556, ev.p((0, b0[4] + q(6)))[1]), 'End stop', ha='right')
    # ================ open points
    P_ = lambda t, vw=None, w_=None, at=None: OP.append((t, vw, w_, at))
    if lap > .1 * S: P_(f'Carrier and keys lie {num(lap)} deep in the rim: the rim bore is R{num(bore, 2)}, their backs are at R{num(rmax, 2)}. Turn the rim bore to R{num(rmax, 2)} (rim then {num(E.r_ro - rmax, 1)} thick) or mill {np_} pockets. Until then nothing can be put in.', M, (-q(30), (bore + rmax) / 2 + q(2)), (xc(-q(30)) - 14, yc(rmax) + 26))
    if zt >= rmin - .05 * S: P_('No room for glue: magnet and carrier touch, and the hood touches the magnet. Allow 0.3 under the magnet and 0.1 on each side.', M, (q(20), rmin), (xc(q(20)) + 9, yc(rmin) - 14))
    if E.magnet_h - (zt - zi) > .1 * S: P_(f'The magnet is {num(zt - zi, 2)} high here, the field sums use {num(E.magnet_h, 2)}: hood and glue took {num(E.magnet_h - (zt - zi), 2)}. The flux is lower than the sums say; run them again.')
    P_(f'Key and carrier are {num(free, 2)} apart on the 45\u00b0 faces, so the key would not hold the carrier: it would drop until it rests on the lips, and hammer sideways under changing torque. Make the key {num(free * math.sqrt(2) + q(.2), 1)} mm wider at the slope on each side, so that it wedges both carriers before its back meets the rim.', C, (wc / 2 - q(1.4), rmin + q(1.4)), (cx(wc / 2) - 16, cy(rmin) + 22))
    if land < 4 * S: P_(f'Only {num(land, 2)} of flat steel is left beside the hood for the weld. A straight {num(th)} edge standing on 12 mm plate will burn. Fold a foot 5 wide and take it off the magnet or the key.', C, (wm / 2 + th + land * .5, rmin), (cx(wm / 2) + 7, cy(rmin) - 20))
    P_(f'The hood is open at both ends: oil mist and salt reach the end blocks. The end stop is {num(b0[5] - b0[4], 1)} high against a block of {num(zt - zi, 1)}. Make it a full height cap, welded to the hood.', F_, (b0[1], b0[4] + q(3)), (40 + 22, 136)); P_('The two screws drawn in each end stop point along the shaft, straight at the end block. They must go up through the carrier into the rim.', R_, (b1[1], (b1[4] + b1[5]) / 2), (297, 172))
    if bow > .15 * S: P_(f'A flat plate in a round bore leaves {bow:.2f} open behind its middle. Turn the back of the carrier to R{num(rmax, 0)}, or mill flats in the rim.', M, (0, rmax), (xc(0) + 14, yc(rmax) + 26))
    P_(f'{np_ * nsb} tapped holes M{kb} in the bore of the rim: more than any other machining on the rotor. A T shaped slot milled for the key would replace them.')
    openpoints(s, 500, y - 7, 326, OP, 8)
    s.titleblock('NdFeB magnets, S355J2+N, 1.4301', 'ground, coated, glued, welded, magnetised in the carrier', f"{mk('magnet_row') + mk('magnet_carrier') + mk('magnet_hood'):.0f} kg a row", f'{st(.5)}, details as marked', 'Ra 3.2 on joint faces', '\u00b10.2, angles \u00b10.2\u00b0')
    return s


# ================================================================ N-206
def gear():
    """yaw gear, standard basic rack ISO 53 A, no profile shift; formulas of involute geometry"""
    g = types.SimpleNamespace(m=Y.mod, z1=Y.zp, z2=Y.zg, al=math.radians(20)); m = g.m; g.a = m * (g.z1 + g.z2) / 2; g.inv = math.tan(g.al) - g.al
    for i, z in ((1, g.z1), (2, g.z2)): d = m * z; setattr(g, f'd{i}', d); setattr(g, f'da{i}', d + 2 * m); setattr(g, f'df{i}', d - 2.5 * m); setattr(g, f'db{i}', d * math.cos(g.al)); setattr(g, f's{i}', d * math.sin(math.pi / 2 / z)); setattr(g, f'h{i}', m + d / 2 * (1 - math.cos(math.pi / 2 / z)))
    e = lambda i: math.sqrt(getattr(g, f'da{i}') ** 2 - getattr(g, f'db{i}') ** 2) / 2
    g.eps = (e(1) + e(2) - g.a * math.sin(g.al)) / (math.pi * m * math.cos(g.al)); g.left = g.a * math.sin(g.al) - e(2); g.k = max(2, round(g.z1 / 9 + .5)); g.W = m * math.cos(g.al) * (math.pi * (g.k - .5) + g.z1 * g.inv); return g


def tooth_ring(g, i, r_in=None, thin=0., n=None):
    """outline of a gear in its own plane with true involutes and round roots; first tooth on the y axis. n limits it to n teeth each side"""
    z, r, ra, rf, rb_ = getattr(g, f'z{i}'), getattr(g, f'd{i}') / 2, getattr(g, f'da{i}') / 2, getattr(g, f'df{i}') / 2, getattr(g, f'db{i}') / 2; rs = max(rb_, rf + .3 * g.m); h0 = math.pi / 2 / z - thin / 2 / r
    def half(R):
        c = min(1., rb_ / R); t = math.acos(c); return h0 + g.inv - (math.tan(t) - t)
    fl = [(half(R), R) for R in np.linspace(rs, ra, 9)]; p = 2 * math.pi / z; root = [(half(rs) + (p / 2 - half(rs)) * t, rf + (rs - rf) * (1 - math.sin(math.pi / 2 * min(1, t * 1.6)))) for t in np.linspace(.08, 1., 9)]
    one = [(-a, R) for a, R in root[::-1]] + [(-a, R) for a, R in fl] + [(a, ra) for a in np.linspace(-fl[-1][0], fl[-1][0], 7)[1:-1]] + [(a, R) for a, R in fl[::-1]] + root; ks = range(z) if n is None else range(-n, n + 1); return [(R * math.sin(a + k * p), R * math.cos(a + k * p)) for k in ks for a, R in one]


def boxes_of(g):
    """boxes of a traced solid put together from Pos * Box pieces: (x0, x1, z0, z1)"""
    o = []
    for x in [g, *g.__dict__.get('adds', [])]:
        q_ = x.seq() if isinstance(x, Ghost) else []
        if len(q_) == 2 and len(q_[0].args) == 3 and len(q_[1].args) == 3: (a, _, c), (w, _, h) = q_[0].args, q_[1].args; o.append((a - w / 2, a + w / 2, c - h / 2, c + h / 2))
    return o


def n206():
    s = Sheet('N-206', 'yaw_bearing', 'Yaw bearing, yaw gear and joints', 'A1'); OP = []; g = gear(); body = bed_body(); z0, z1 = Y.z_top, Y.z_top + P.t_base; deg = 180. / Y.n + 360. / Y.n * round((90 - 180. / Y.n) / (360. / Y.n)); cut = cut_body(body, deg)
    o_, i_, di, tf_ = (part(k).shape for k in ('yaw_outer_ring', 'yaw_inner_ring', 'yaw_disc', 'tower_top_flange')); rows = sorted(c.seq()[0].args[2] for c in o_.cuts[0]); rg_ = o_.cuts[0][0].seq()[1].args[1]; rc = o_.cuts[0][0].seq()[1].args[0]; rb_ = Y.ball / 2
    pin = part('yaw_pinion').shape.seq(); pz0 = pin[0].args[2]; pz1 = pz0 + pin[1].kw['amount']; drv = part('yaw_drive').shape.pts; od = max(p[1] for p in drv); ax = lambda pts: SP([(Y.r_dr + p[0], p[1]) for p in pts] + [(Y.r_dr - p[0], p[1]) for p in pts[::-1]]); shaft = max(p[0] for p in drv if p[1] < z0); sh0 = min(p[1] for p in drv)
    lo, up = part('yaw_studs_lower'), part('yaw_studs_upper'); rl, ru = (np.linalg.norm(p.at[0][:2, 3]) * 1e3 for p in (lo, up)); d = Y.bolt; ft = -min(p[1] for p in tf_.pts if p[0] < rl); tl = 1.5 * d; grl, gru = ft + Y.t_disc, P.t_base; zt0, zt1 = o_.pts[1][1] + q(10), max(p[1] for p in o_.pts if p[0] > o_.pts[1][0] - S)
    ob, ib = SP(o_.pts), SP(i_.pts); balls = [Point(rc, z).buffer(rb_, 48) for z in rows]
    k45 = (rg_ - rb_) * math.sqrt(.5); groove = lambda z, sd: Point(rc - sd * k45, z - k45).buffer(rg_, 64).intersection(Point(rc - sd * k45, z + k45).buffer(rg_, 64))      # two arcs that touch the ball at 45 degrees
    race = lambda p, sd: p.difference(unary_union([groove(z, sd).intersection(sbox(rc, z - 2 * rg_, rc + 2 * rg_, z + 2 * rg_) if sd > 0 else sbox(rc - 2 * rg_, z - 2 * rg_, rc, z + 2 * rg_)) for z in rows]))
    def stud(V, r, za, dn, grip, thr, lw=.6):
        """stud with nut at height za, pointing dn (1 down, -1 up) from the nut face into the ring"""
        e = za + dn * (grip + thr); a, b = sorted((e, za - dn * (1.9 * d))); V.shape(sbox(r - d / 2, a, r + d / 2, b), 'h', lw); n0, n1 = sorted((za - dn * q(8), za - dn * (q(8) + .8 * d))); w0, w1 = sorted((za, za - dn * q(8))); V.shape(sbox(r - d * .9, w0, r + d * .9, w1), None, lw); V.shape(sbox(r - AF[d] * .577, n0, r + AF[d] * .577, n1), None, lw); V.axis((r, a - q(25)), (r, b + q(25)))
    def machine(V, k=1.):
        V.shape(cut, 'a', .9 * k); V.shape(SP(tf_.pts), 'b', .9 * k); V.shape(SP(di.pts), 'e', .9 * k); V.shape(race(ob, 1), 'd', .9 * k); r_ = g.df2 / 2; V.shape(sbox(r_, zt0, g.da2 / 2, zt1), None, .9 * k); V.shape(race(ib, -1), 'c', .9 * k); [V.shape(b, None, .8 * k) for b in balls]
        V.shape(ax(drv), None, .9 * k); V.shape(sbox(Y.r_dr - g.da1 / 2, pz0, Y.r_dr + g.da1 / 2, pz1), None, .9 * k); [V.line([(Y.r_dr + e * g.df1 / 2, pz0), (Y.r_dr + e * g.df1 / 2, pz1)], .4) for e in (-1, 1)]; V.axis((Y.r_dr, pz0 - q(40)), (Y.r_dr, od + q(40)))
        V.line([(g.d2 / 2, zt0 - q(12)), (g.d2 / 2, zt1 + q(12))], .45, 'centre', 'CENTRE', front=True); V.line([(Y.r_dr + g.d1 / 2, pz0 - q(12)), (Y.r_dr + g.d1 / 2, pz1 + q(12))], .45, 'centre', 'CENTRE', front=True)
        stud(V, rl, -ft, 1, grl, tl); stud(V, ru, z1, -1, gru, tl)
    # ================ section through a drive
    w = (q(2380), -q(440), q(3990), od + q(60)); M = View(s, sc(5), (w[0], w[1]), (62, 108), clip=w); machine(M); xr = part('yaw_caliper').at[0]; xc_ = np.linalg.norm(xr[:2, 3]) * 1e3
    for b in boxes_of(part('yaw_caliper').shape): M.line([(xc_ + b[0], b[2]), (xc_ + b[1], b[2]), (xc_ + b[1], b[3]), (xc_ + b[0], b[3]), (xc_ + b[0], b[2])], .4, 'phantom', 'SECTION')
    px = lambda r: M.p((r, 0))[0]; py = lambda z: M.p((0, z))[1]; M.title(px((w[0] + w[2]) / 2), 575, 'SECTION THROUGH A YAW DRIVE', f'at {num(deg)}\u00b0 from the elbow plane, yaw axis on the left, scale {st(5)}; studs and brake caliper turned into the plane')

    zs = lambda x, a, b, t=None, sd='m': M.dv(a, b, x, t, side=sd)
    zs(50, (di.pts[0][0], 0), (di.pts[0][0], Y.t_disc), None, 'd'); zs(50, (di.pts[0][0], Y.t_disc), (Y.r_ii - q(230), z0), num(z0 - Y.t_disc)); zs(50, (Y.r_ii - q(230), z0), (Y.r_ii - q(230), z1), num(P.t_base)); bt = max(p[1] for g_ in cut.geoms for p in g_.exterior.coords if p[0] > Y.r_dr + g.da1 / 2 - S) if hasattr(cut, 'geoms') else z1
    X = px(w[2]) + 9; zs(X, (Y.r_dr + g.da1 / 2, pz0), (Y.r_dr + g.da1 / 2, pz1), num(pz1 - pz0)); zs(X, (cut.bounds[2], z0), (cut.bounds[2], bt), num(bt - z0)); zs(X, (cut.bounds[2], bt), (Y.r_dr, od), num(od - bt)); zs(px(tf_.pts[0][0]) - 9, (tf_.pts[0][0], 0), (tf_.pts[0][0], -ft), num(ft), 'd')
    bo = min(g_.bounds[0] for g_ in getattr(cut, 'geoms', [cut]) if g_.bounds[0] > Y.r_dr) - Y.r_dr; y_ = 100
    M.ordinate([(di.pts[0][0], 0), (Y.r_ii, i_.pts[0][1]), (ru, z0), (rc, rows[0] - rb_), (tf_.pts[0][0], -ft), (rl, -ft - 1.9 * d), (di.pts[1][0], -ft - q(300)), (g.d2 / 2, zt0), (Y.r_dr, pz0), (cut.bounds[2], z0)], y_, 0, up=-1); s.t(62, y_ - 15.5, 'Radii from the yaw axis: disc, ring bore, upper studs, ball circle, flange bore, lower studs, tower outside, pitch circle, drive, boss', 8, 'left', view=M, layer='DIM')
    for (r, z), at, t, ha in (((q(2790), q(1320)), (200, 470), 'Bedplate casting', 'left'), ((Y.r_dr - q(150), q(1420)), (250, 505), 'Drive with brake motor', 'right'), ((Y.r_dr, pz0 + q(30)), (302, 192), f'Pinion, {g.z1} teeth', 'left'), ((Y.r_ii + q(110), Y.z0 + q(40)), (157, 180), 'Inner ring', 'left'), ((g.df2 / 2 - q(24), Y.z0 + q(20)), (258, 178), 'Outer ring with teeth', 'left'), ((q(2650), Y.t_disc / 2), (120, 165), 'Brake disc', 'left'), ((di.pts[1][0] - q(12), -q(300)), (262, 140), 'Tower top', 'left'), ((di.pts[0][0], -q(75)), (84, 160), 'Brake caliper', 'left')):
        M.lead((r, z), at, t, ha=ha)
    # ================ raceway
    w = (Y.r_ii - q(12), -q(8), g.df2 / 2 + q(12), z0 + q(12)); A = View(s, sc(2), (w[0], w[1]), (406, 384), clip=w); machine(A, 1.2); ax_ = lambda r: A.p((r, 0))[0]; ay = lambda z: A.p((0, z))[1]
    for z in rows:
        for e in (-1, 1): A.line([(rc - rb_ * 1.5, z - e * rb_ * 1.5), (rc + rb_ * 1.5, z + e * rb_ * 1.5)], .4, 'centre', 'CENTRE', front=True)
        A.axis((rc - rb_ * 1.6, z), (rc + rb_ * 1.6, z))
    A.axis((rc, Y.t_disc), (rc, z0 + q(6))); A.frame(); A.title((ax_(w[0]) + ax_(w[2])) / 2, 575, 'DETAIL A', f'balls and raceways, scale {st(2)}')
    A.dv((Y.r_io, i_.pts[0][1]), (rc, rows[0]), 398, num(rows[0] - i_.pts[0][1], 1), side='m'); A.dv((rc, rows[0]), (rc, rows[1]), 398, f'{num(rows[1] - rows[0], 1)} \u00b10.02', side='m')
    # ================ mesh of the teeth
    w = (-q(85), g.d2 / 2 - q(52), q(85), g.d2 / 2 + q(58)); T = View(s, sc(1), (w[0], w[1]), (400, 236), clip=w); thin = q(.6); R2 = tooth_ring(g, 2, thin=thin, n=4); ring_ = SP(R2 + [(R2[-1][0], g.df2 / 2 - q(60)), (R2[0][0], g.df2 / 2 - q(60))]); R1 = [aff.rotate(Point(p), 180 + 180 / g.z1, origin=(0, 0)) for p in tooth_ring(g, 1, thin=thin)]; pini = SP([(p.x, p.y + g.a) for p in R1]).buffer(0)
    T.shape(ring_, 'd', 1.1); T.shape(pini, 'e', 1.1); T.line([(g.d2 / 2 * math.sin(t), g.d2 / 2 * math.cos(t)) for t in np.linspace(-.05, .05, 40)], .45, 'centre', 'CENTRE', front=True); T.line([(g.d1 / 2 * math.sin(t), g.a - g.d1 / 2 * math.cos(t)) for t in np.linspace(-.6, .6, 60)], .45, 'centre', 'CENTRE', front=True); T.axis((0, w[1]), (0, w[3])); la = q(84); T.line([(-la * math.cos(g.al), g.d2 / 2 - la * math.sin(g.al)), (la * math.cos(g.al), g.d2 / 2 + la * math.sin(g.al))], .5, 'phantom', 'CENTRE', front=True)
    T.frame(); T.title(485, 236 + (w[3] - w[1]) * T.k + 8.6, 'DETAIL B', f'teeth on the line of centres, true involutes, root rounding simplified, scale {st(1)}')
    # ================ gear table
    n3 = lambda x: num(x, 3); rows_ = [['Gear data', 'Pinion', 'Ring'], ['Module', n3(g.m), n3(g.m)], ['Teeth', g.z1, g.z2], ['Basic rack', 'ISO 53 A, 20\u00b0', 'same'], ['Profile shift', '0', '0'], ['Helix angle', '0', '0'], ['Pitch diameter', n3(g.d1), n3(g.d2)], ['Tip diameter', n3(g.da1) + ' h9', n3(g.da2) + ' h9'], ['Root diameter', n3(g.df1), n3(g.df2)], ['Base diameter', n3(g.db1), n3(g.db2)], ['Face width', num(pz1 - pz0), num(zt1 - zt0)], ['Tooth thickness', f'{g.d1 * math.pi / 2 / g.z1 / 1:.2f}, less 0.5 to 0.7', 'same'], ['Chord at height', f'{g.s1:.2f} at {g.h1:.2f}', f'{g.s2:.2f} at {g.h2:.2f}'], [f'Span over {g.k} teeth', f'{g.W:.2f}, less 0.47 to 0.66', 'use the chord'], ['Class, ISO 1328-1', '7', '10'],
             ['Flank', 'ground, Ra 0.8', 'hobbed, Ra 3.2'], ['Hardness', '58 to 62 HRC', '50 to 56 HRC, roots too'], ['Quality, ISO 6336-5', 'MQ', 'MQ'], ['Centre distance', f'{num(g.a, 2)} +0.3 / 0', ''], ['Contact ratio', f'{g.eps:.2f}', ''], ['Backlash', '1.0 to 1.6', 'at the tightest tooth']]
    s.table(686, 560, [40, 52, 49], rows_, size=7.6, rh=4.9)
    # ---- words in detail A
    xt = ax_(rc) + 46; nb = part('yaw_balls').qty // len(rows); kt = rc + rb_ * math.sqrt(.5)
    for (r, z), y, t in (((kt, rows[1] + rb_ * math.sqrt(.5)), ay(rows[1]) + 20, f'Raceway: two arcs R{num(rg_, 2)}, {num(k45, 2)} off the ball centre'), ((rc + rb_ * .92, rows[1] + rb_ * .3), ay(rows[1]) + 12, f'Ball \u00d8{num(Y.ball)}, grade G40, {nb} in each row, with spacers'), ((kt, rows[1] - rb_ * math.sqrt(.5)), ay(rows[1]) + 4, 'Contact angle 45\u00b0, both ways'), ((kt + q(2), rows[0] + rb_ * math.sqrt(.5) + q(1)), ay(rows[1]) - 12, 'Hardened 55 to 60 HRC, 8 deep, ground')): A.lead((r, z), (xt, y), t, bg=True)
    A.lead((rl - d / 2, Y.t_disc + tl - q(12)), (ax_(rl - d / 2) - 5, ay(rows[0]) - 20), f'M{d}, thread {num(tl)} deep', ha='right', bg=True)
    s.gtol(xt + 4, ay(rows[0]) + 14, ['trun', num(.10 * S, 2), 'B'], A); s.gtol(xt + 4, ay(rows[0]) + 8.4, ['circ', num(.08 * S, 2)], A); s.t(xt + 26, ay(rows[0]) + 11, 'each raceway', 8, 'left', bg=True, view=A, layer='DIM')
    s.datum((ax_(o_.pts[1][0] - q(8)), ay(Y.t_disc)), (ax_(o_.pts[1][0] - q(8)), ay(Y.t_disc) - 9), 'B', A); A.dh((Y.r_io, z0), (Y.r_oi, z0 - Y.gap), 558.5, num(Y.r_oi - Y.r_io), side='r')
    # ---- words in detail B
    cb = T.p((0, g.d2 / 2)); T.lead((q(4), g.da2 / 2 + q(3)), (cb[0] + 89, cb[1] + 40), f'clearance {num(.25 * g.m, 2)}'); T.lead((q(72), math.sqrt((g.d2 / 2) ** 2 - q(72) ** 2)), (cb[0] + 89, cb[1] - 8), 'pitch circles touch here'.replace(' touch here', '')); T.lead((la * math.cos(g.al) * .96, g.d2 / 2 + la * math.sin(g.al) * .96), (cb[0] + 89, cb[1] + 30), 'line of action, 20\u00b0')
    # ================ studs
    J = json.loads((ROOT / 'analysis/nacelle/joints.json').read_text()); jw = next((j for j in J['joints'] if 'yaw' in j['joint']), None); yw = J['yaw']; tool = tensioner(d); pre = .7 * 900 * As(d) / 1e3; len_ = lambda gr: math.ceil((tl + gr + q(8) + .8 * d + 1.1 * d) / 5) * 5
    use = lambda n, D_: 4 * yw['overturning_MNm'] * 1e6 / (n * D_) * 1.25; res = jw['bolt_resistance_kN'] if jw else 1061; ul, uu = use(lo.qty, 2 * rl) / res, use(up.qty, 2 * ru) / res
    y = s.table(612, 372, [46, 34, 24, 24, 26, 29, 32], [['Studs, grade 10.9, zinc flake', 'Number and circle', 'Clamped', 'Stud length', 'Pull each', 'Most used, extreme gust', 'Tensioner outside'], ['Yaw ring to tower, from below', f'{lo.qty} x M{d} on \u00d8{num(2 * rl)}', num(grl), len_(grl), f'{pre:.0f} kN', f'{ul * 100:.0f} %', f'\u00d8{num(tool)}'], ['Bedplate to yaw ring, from above', f'{up.qty} x M{d} on \u00d8{num(2 * ru)}', num(gru), len_(gru), f'{pre:.0f} kN', f'{uu * 100:.0f} %', f'\u00d8{num(tool)}']], size=7.6, title='STUDS, formulas of analysis/nacelle/joints.py: 4 M / (n D), prying 1.25, weight left out', rh=4.9)
    y = s.table(612, y - 9, [66, 26, 123], [['Load, from joints.json', 'Value', 'Against'], ['Overturning moment, extreme', f"{yw['overturning_MNm']} MNm", f"with {yw['weight_MN']} MN of weight on the ring"], ['Load on the worst ball', f"{yw['ball_load_max_kN']:.0f} kN", f"{yw['ball_static_capacity_kN']} kN static capacity, factor {yw['static_safety']}"], ['Torque on one pinion', f"{yw['pinion_torque_running_kNm']} / {yw['pinion_torque_extreme_no_brake_kNm']} kNm", 'turning / extreme gust with brakes off'], ['Stress in the tooth root', f"{yw['root_stress_running_MPa']} / {yw['root_stress_extreme_MPa']} MPa", f"{yw['root_stress_allowed_MPa']} MPa assumed, the gear maker settles it"], ['Friction in the ring', f"{yw['friction_torque_MNm']} MNm", 'computed with 0.006, assumed'], ['Clamp force of one caliper', f"{yw['brake_clamp_force_per_caliper_kN']} kN", f"{yw['brake_calipers']} calipers hold {yw['brake_torque_needed_MNm']} MNm alone"]], size=7.6, title='LOADS', rh=4.7)
    # ================ way out for the upper studs
    from build123d import Plane
    c1 = cut_plane(body, Plane(origin=(0, 0, z1 + q(60)), x_dir=(1, 0, 0), z_dir=(0, 0, 1))); AN = [math.radians(360 * (i + .5) / up.qty) for i in range(up.qty)]; pos = [(ru * math.cos(a), ru * math.sin(a)) for a in AN]; bad = [c1.contains(Point(p)) or c1.distance(Point(p)) < AF[d] * .58 for p in pos]; nbad = sum(bad)
    def wall(a):
        gi = LineString([(0, 0), (2 * ro_ * math.cos(a), 2 * ro_ * math.sin(a))]).intersection(c1); return min(math.hypot(*p) for x in getattr(gi, 'geoms', [gi]) if x.geom_type == 'LineString' for p in x.coords)
    ro_ = cut.bounds[2]; rw = min(wall(a) for a in AN if math.cos(a) < -.05); rs = 5 * math.floor((rw - tool / 2 - q(8)) / 5); rn = rs - d * 1.6; nn = 2 * math.ceil(use(1, 2 * rs) / res / .8 / 2); pitch = 2 * math.pi * rs / nn; off = Y.r_ii - rn
    w = (rs - q(330), -q(200), q(3400), z1 + q(330)); W = View(s, sc(10), (w[0], w[1]), (668, 100), clip=w); W.shape(cut, 'a', .9); W.shape(SP(tf_.pts), 'b', .8); mv = off; W.shape(SP([(di.pts[0][0] - mv, 0), di.pts[1], di.pts[2], (di.pts[0][0] - mv, Y.t_disc)]), 'e', .8); W.shape(ob, 'd', .8); W.shape(SP([(rn, i_.pts[0][1]), (Y.r_io, i_.pts[0][1]), (Y.r_io, z0), (rn, z0)]), 'c', .8); [W.shape(b_, None, .7) for b_ in balls]; stud(W, rl, -ft, 1, grl, tl); stud(W, rs, z1, -1, gru, tl); W.line([(rs - tool / 2, z1 + q(8)), (rs - tool / 2, z1 + q(260)), (rs + tool / 2, z1 + q(260)), (rs + tool / 2, z1 + q(8))], .5, 'phantom', 'SECTION'); W.frame()
    wx, wy = (lambda r: W.p((r, 0))[0]), (lambda z: W.p((0, z))[1]); W.title((wx(w[0]) + wx(w[2])) / 2, wy(w[3]) + 8.6, 'PROPOSAL FOR THE UPPER STUDS', f'not in the CAD yet, scale {st(10)}'); W.lead((rs, z1 + q(200)), (wx(w[2]) + 4, wy(z1 + q(250))), f'{nn} x M{d} on \u00d8{num(2 * rs)}'); W.lead((rn, Y.z0 + q(60)), (658, wy(Y.z0 + q(60))), f'R{num(rn, 0)}', ha='right')
    # ================ open points
    P_ = lambda t, vw=None, w_=None, at=None: OP.append((t, vw, w_, at)); sup = max(p[0] for p in drv if z1 < p[1] < bt + 1)
    if nbad: P_(f'{nbad} of the {up.qty} upper studs stand under the casting wall: their nuts lie in solid iron, and from below the brake disc covers the ring. The holes leave {ru - Y.r_ii - (d + 3) / 2:.1f} of steel to the ring bore. They are also too few: {uu * 100:.0f} % used in the extreme gust. Proposal: ring bore {off:.0f} further in, {nn} studs {num(pitch, 0)} apart inside the wall, tensioned one at a time; disc, calipers and foot bore move in with it.', M, (ru, z1 + q(20)), (px(ru) - 22, py(z1) + 18))
    if bo - g.da1 / 2 < 3 * S: P_(f'The pinion is \u00d8{num(g.da1)} over its teeth and the boss bore is \u00d8{num(2 * bo)}: {num(2 * (bo - g.da1 / 2))} clearance, the drive cannot be lowered with its pinion. Bore the boss to \u00d8{num(2 * bo + q(15), 0)}.', M, (Y.r_dr + bo, z0 + q(60)), (px(Y.r_dr + bo) - 9, py(z0) - 10))
    if sh0 >= pz1: P_(f'The drive shaft stops {num(sh0 - pz1)} above the pinion. Spline, end plate and shaft end are not drawn, so nothing turns the pinion.', M, (Y.r_dr + shaft * .5, (sh0 + pz1) / 2), (px(Y.r_dr) + 36, py(sh0) + 12))
    if bo - sup > 3 * S: P_(f'The drive spigot is \u00d8{num(2 * sup)} in a bore of \u00d8{num(2 * bo)}. The ring between them, named as the eccentric ring that sets the backlash, is missing.', M, (Y.r_dr - (sup + bo) / 2, bt - q(18)), (px(Y.r_dr - bo) - 7, py(bt) + 13))
    P_(f'In the CAD each groove is one arc R{num(rg_, 2)} round the ball centre, so the ball touches nothing. This sheet draws two arcs that touch at 45\u00b0. Grind to this sheet.')
    bx = [b for b in boxes_of(part('yaw_caliper').shape) if b[2] < 0 < b[3]]; ov = max([xc_ + b[1] for b in bx] or [0]) - di.pts[0][0]
    if ov > S: P_(f'The back of the brake caliper runs {num(ov)} into the inner edge of the disc. Disc bore R{num(di.pts[0][0] + ov + q(10))} or caliper {num(ov + q(10))} further in.', M, (di.pts[0][0] + ov / 2, Y.t_disc), (px(di.pts[0][0]) - 9, py(Y.t_disc) - 32))
    P_(f'The parts list puts the ball filling plug in the outer ring. A plug \u00d8{num(Y.ball + q(3))} there cuts through {math.ceil((Y.ball + q(3)) / (math.pi * g.m)) } teeth. Put it in the inner ring, between two studs.')
    F_t = yw['pinion_torque_extreme_no_brake_kNm'] * 1e6 / (g.d1 / 2) / math.cos(g.al); arm = bt - (pz0 + pz1) / 2; sl_ = F_t * arm ** 2 / (2 * 206e3 * math.pi * (2 * shaft) ** 4 / 64) * (pz1 - pz0)
    P_(f'The pinion hangs {num(arm, 0)} below its flange on a shaft \u00d8{num(2 * shaft)}. In the extreme gust it leans {sl_:.2f} over its width, so the teeth carry at one edge. Grind a lead correction, and ask the drive maker for a bearing close to the pinion.')
    P_('No seals are drawn: grease runs out of both ring gaps and salt gets in. Add a lip seal above and below, grease nipples between the balls, and a tray under the teeth.')
    P_('No spigot on either ring, though the parts list names one at each. Studs in clearance holes let the ring sit 1 to 2 off centre.')
    if abs(q(v('yaw_pcd')) - 2 * rc) > S: P_(f'design.json calls {num(q(v("yaw_pcd")))} the ball circle, the parts use {num(2 * rc)}. One of the two must go.')
    openpoints(s, 400, 224, 236, OP, 7.6)
    s.notes(20, 76, 'NOTES', [f'Order: disc and bearing go on the tower first, {lo.qty} studs from the yaw deck below, tensioned in three rounds to {pre:.0f} kN, checked again after 500 hours. Then the bedplate comes down on the inner ring.', 'Both flange faces flat within 0.2 all round and 0.1 over any 500. Shim or resin only with the bearing maker.', f'Raceway play after tensioning: 0 to 0.05 preload on the balls. Turning torque without load is measured and written down before the drives go in.', 'Harden raceways and tooth flanks by induction in one run each; keep the soft gap of the raceway clear of the main wind direction and mark it.', f'Set each drive with its eccentric ring at the tightest tooth of the ring, marked green. Backlash {rows_[-1][1]}. All {Y.n} drives push against each other in pairs while the nacelle stands still.', 'Magnetic particle test of all hardened surfaces and roots after grinding. Ultrasonic test of both ring forgings.'], 366, 8, gap=.6)
    s.titleblock(part('yaw_outer_ring').material, 'rings rolled, turned, hobbed, induction hardened, ground; pinion ' + part('yaw_pinion').material.split()[0], f"{(MASS.get('yaw_outer_ring', 0) + MASS.get('yaw_inner_ring', 0) + MASS.get('yaw_balls', 0)) / 1e3:.1f} t bearing", f'{st(5)}, details as marked', 'Ra 3.2 on joint faces', '\u00b10.5 up to 1000, \u00b11 above')
    return s


SHEETS = {'201': n201, '202': n202, '203': n203, '204': n204, '205': n205, '206': n206}
if __name__ == '__main__':
    for k in sys.argv[1:] or SHEETS: SHEETS[k[-3:]]().save()
