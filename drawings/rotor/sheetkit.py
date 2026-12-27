"""Paper for the rotor sheets: text, hatches, dimensions, ISO 1101 frames, roughness marks, title block, and one writer each for SVG, PDF and DXF.
The nacelle designer wrote this (drawings/nacelle/sheets.py). It is copied here on 2026-12-24 so that a change there cannot break the rotor sheets.
Paper is in millimetres. The DXF holds the parts in real millimetres, 1:1, on the layers CUT, CENTRE, SECTION, DIM, TEXT."""
import os, json, math, itertools
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.font_manager import FontProperties, findfont, get_font
from shapely.geometry import Polygon as SP, LineString, MultiLineString, Point, box as sbox
from shapely.ops import unary_union
import shapely.affinity as aff
D = json.loads(Path(os.environ.get('DERIVED', ROOT / 'build/derived.json')).read_text())
FAM = ['DejaVu Sans Condensed', 'DejaVu Sans']
plt.rcParams.update({'font.family': FAM, 'svg.fonttype': 'path', 'svg.hashsalt': 'rotor', 'lines.scale_dashes': False, 'pdf.fonttype': 42, 'path.simplify': False})
INK, RED, MINPT = '#111111', '#b3001b', 7.4
class Out:
    """an outline that also knows its bulges; the rotor sheets use plain polygons, so this only keeps the shared code whole"""
    def __init__(s, pts): s.vb, s.xy, s.sp = [(*p, 0.) for p in pts], list(pts), SP(pts).buffer(0)


def ellipse(cx, cy, r, n=72): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ================================================================ text measuring
_ft = {}
def tw(t, size, bold=False):
    k = (size, bold)
    if k not in _ft: f = get_font(findfont(FontProperties(family=FAM, weight='bold' if bold else 'normal'))); _ft[k] = f
    f = _ft[k]; f.set_size(size, 72); f.set_text(t, 0.); return f.get_width_height()[0] / 64 / 72 * 25.4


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
        s.f.savefig(f'{base}.svg', metadata={'Date': None, 'Title': f'{s.no} {s.ttl}'}); s.f.savefig(f'{base}.pdf', metadata={'CreationDate': None, 'Title': f'{s.no} {s.ttl}'}); plt.close(s.f); s.dxf(f'{base}.dxf')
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
                if not bg and g.intersection(b).length > .4: print(f'  {s.no}: {kd} through text "{tx}" at {b.centroid.x:.0f},{b.centroid.y:.0f}'); n += 1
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
        else: s._txt((x0 + x1) / 2, y + 2.1, tx, size=size, bg=False)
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
        u = np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))]); c = c + u * 1.1; s.s.t(c[0], c[1], tx, size, rot=ang, va='bottom' if False else 'baseline', view=s, layer='DIM')
    def lead(s, w, at, tx, ha='left', size=8, dot=False, b=False, lines=None, c=INK, width=None):
        """leader from a world point to text at a paper point"""
        p = s.p(w); at = np.array(at, float); g = 1 if ha == 'left' else -1; s.s.ln([p, tuple(at), (at[0] + g * 3, at[1])], .4, view=s, layer='DIM', kind='lead', c=c)
        if dot: s.s.a.add_patch(PathPatch(MP(ellipse(*p, .55, 12)), fc=c, ec='none', zorder=1195))
        else: s.s.arrow(p, np.array(p) - at, view=s, c=c)
        ls = wrap(tx, width, size, b) if width else [tx]
        for i, l_ in enumerate(ls): s.s.t(at[0] + g * 3.8, at[1] - i * size * .3528 * 1.35, l_, size, ha, b, view=s, layer='DIM', c=c)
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
