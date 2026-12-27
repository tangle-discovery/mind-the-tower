#!/usr/bin/env python3
"""Lift one part out of the machine, with everything somebody needs who wants to make it, change it or argue with it.
  python machine/lift.py                       the subsystems         python machine/lift.py tower            the kinds of part in one
  python machine/lift.py tower.joint_stud      writes lifted/tower.joint_stud/: part.step, part.stl, part.3mf, drawing.svg, drawing.dxf, picture.png, README.md
  python machine/lift.py tower.joint_stud:2    when a kind comes in several shapes: the third of them. Without a number the heaviest is taken
  --fresh              build the subsystem again first, when its part file has changed since the last build
The solid is a mesh and is written as it is, in millimetres, its middle at 0. Sizes on the drawing are read from the mesh. Nothing here is typed in by hand."""
import csv, difflib, json, math, pathlib, re, shutil, struct, sys, time, zipfile
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import assemble, layout, weigh
from export import Step
# ------------------------------------------------------------------ find the part
def data(n):
    f = assemble.OUT / f'{n}.npz'
    old = f.exists() and str(np.load(f)['stamp']) != assemble.stamp(n)
    if old and '--fresh' not in sys.argv: print(f'{n} as it was built last; its part file or the layout has changed since. Add --fresh to build it again (a minute)', flush=True)
    elif old or not f.exists():
        print(f'building {n}, about a minute ...', flush=True); assemble.OUT.mkdir(parents=True, exist_ok=True); e = assemble.build(n)[1]
        if e and not f.exists(): sys.exit(f'{n} does not build: {e}')
    return np.load(f)
def find(word):
    subs = [n for n in layout.CREW if (HERE / 'parts' / f'{n}.py').exists()]; word, _, no = word.partition(':'); sub, _, part = word.partition('.')
    if not word: sys.exit(__doc__ + '\nSubsystems: ' + ', '.join(subs))
    if sub not in subs: sys.exit(f'No subsystem called {sub}. There are: ' + ', '.join(subs))
    d = data(sub); names = d['names'].astype(str); kinds = list(dict.fromkeys(names))
    if not part: sys.exit(f'{sub}, {len(kinds)} kinds of part:\n  ' + '\n  '.join(f'{k}  ({int(np.diff(d["aoff"])[names == k].sum())})' for k in kinds))
    if part not in kinds: near = [k for k in kinds if part in k] or difflib.get_close_matches(part, kinds, 8, .4); sys.exit(f'No part called {part} in {sub}. ' + ('Did you mean: ' + ', '.join(near[:14]) if near else f'./lift.sh {sub} lists them.'))
    ks = np.flatnonzero(names == part); vol = [volume(*mesh(d, k)) for k in ks]; i = int(no) if no else int(np.argmax(vol))
    if i >= len(ks): sys.exit(f'{part} comes in {len(ks)} shapes, 0 to {len(ks) - 1}')
    return sub, part, d, ks, i, vol
def mesh(d, k): return d['V'][d['voff'][k]:d['voff'][k + 1]].astype(float), d['F'][d['foff'][k]:d['foff'][k + 1]].astype(np.int64)
def volume(V, F): t = (V - V.mean(0))[F]; return abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)
def dense(T, s, most=300000):
    """points over the triangles T, no further apart than s"""
    out = []
    while len(T):
        l = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1) > s; out.append(T[~l].reshape(-1, 3)); T = T[l]
        if 4 * len(T) > most: out.append(T.reshape(-1, 3)); break
        a, b, c = T[:, 0], T[:, 1], T[:, 2]; x, y, z = (a + b) / 2, (b + c) / 2, (c + a) / 2; T = np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]) if len(T) else T
    return np.concatenate(out)
def chunks(m, most=3000):
    """a solid cut into blocks of few triangles: a gap to a block is quick to measure, and the cuts lie inside the material, so the gap is the same"""
    todo, out = [m], []
    while todo:
        x = todo.pop()
        if x.is_empty(): continue
        b = np.array(x.bounding_box()).reshape(2, 3); w = b[1] - b[0]; a = int(w.argmax())
        if x.num_tri() <= most or w[a] < 50: out.append((b[0], b[1], x)); continue
        n = [0., 0., 0.]; n[a] = 1.; y = x.split_by_plane(n, float((b[0][a] + b[1][a]) / 2)); todo += [y[0], y[1]] if max(y[0].num_tri(), y[1].num_tri()) < .95 * x.num_tri() else []; out += [] if max(y[0].num_tri(), y[1].num_tri()) < .95 * x.num_tri() else [(b[0], b[1], x)]
    return out
def gap(A, B, d):
    """is any block of A nearer than d to one of B?"""
    return any(x.min_gap(y, d) < d for a, b, x in A for p, q, y in B if (a - d <= q).all() and (p - d <= b).all())
def touching(sub, k, d):
    """what lies against the first piece of it, within 2 mm, in its own subsystem and the others. One piece of a kind is measured, the others of that kind are counted when their box lies near a surface of the part"""
    from kit import Manifold, mv; from manifold3d import Mesh
    man = lambda e, q: Manifold(Mesh(vert_properties=e['V'][e['voff'][q]:e['voff'][q + 1]], tri_verts=e['F'][e['foff'][q]:e['foff'][q + 1]].astype(np.uint32))); A0 = d['AT'][d['aoff'][k]]; mine = chunks(man(d, k)); w = mesh(d, k)[0] @ A0[:3, :3].T + A0[:3, 3]; lo, hi = w.min(0) - 2, w.max(0) + 2; out, likely, inv, t0 = {}, {}, np.linalg.inv(A0), time.time(); X = mesh(d, k); X = X[0][X[1]]
    from scipy.ndimage import binary_dilation
    g0 = X.min((0, 1)); step = max(float((X.max((0, 1)) - g0).max()) / 90, 5.0); g0 = g0 - 2 * step; cell = lambda p: np.floor((p - g0) / step).astype(int); grid = np.zeros(cell(X.max((0, 1))) + 4, bool); grid[tuple(cell(dense(X, step)).T)] = True; grid = binary_dilation(grid, np.ones((3, 3, 3)))     # the cells beside its surface
    for n in layout.CREW:
        f = assemble.OUT / f'{n}.npz'
        if not f.exists(): continue
        e = {x: v for x, v in np.load(f).items() if x in ('V', 'F', 'AT', 'voff', 'foff', 'aoff', 'names')}
        for q in range(len(e['names'])):
            v = e['V'][e['voff'][q]:e['voff'][q + 1]]; a, b = v.min(0), v.max(0); at = e['AT'][e['aoff'][q]:e['aoff'][q + 1]]; c = np.einsum('aij,j->ai', at[:, :3, :3], (a + b) / 2) + at[:, :3, 3]; h = np.einsum('aij,j->ai', np.abs(at[:, :3, :3]), (b - a) / 2); near = np.flatnonzero(((c - h) <= hi).all(1) & ((c + h) >= lo).all(1)); name = (n, str(e['names'][q])); s = D = None
            for i in near[:600]:
                if n == sub and q == k and i == 0: continue
                if D is None: D = dense(v[e['F'][e['foff'][q]:e['foff'][q + 1]]], step, 40000)
                M = inv @ at[i]; c3 = cell(D @ M[:3, :3].T + M[:3, 3]); c3 = c3[((c3 >= 0) & (c3 < grid.shape)).all(1)]
                if not grid[tuple(c3.T)].any(): continue
                if out.get(name, 0) >= 1 or time.time() - t0 > 60: likely[name] = likely.get(name, 0) + 1; continue
                s = s or man(e, q); s2 = mv(s, M)
                if gap(mine, chunks(s2) if s2.num_tri() > 3000 else [(*np.array(s2.bounding_box()).reshape(2, 3), s2)], 2.0): out[name] = 1
    for x, c in likely.items():
        if x in out: out[x] += c
    return out
# ------------------------------------------------------------------ files
def stl(path, V, F):
    t = V[F].astype(np.float32); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20; r = np.zeros(len(F), dtype=[('n', '<f4', 3), ('t', '<f4', (3, 3)), ('a', '<u2')]); r['n'], r['t'] = n, t; path.write_bytes(b'machine/lift.py, millimetres'.ljust(80) + struct.pack('<I', len(F)) + r.tobytes())
def threemf(path, V, F, name):
    x = lambda s: s.replace('&', '&amp;').replace('<', '&lt;'); m = ''.join(f'<vertex x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/>' for a, b, c in V.tolist()); t = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F.tolist())
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">{x(name)}</metadata><resources><object id="1" type="model" name="{x(name)}"><mesh><vertices>{m}</vertices><triangles>{t}</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
# ------------------------------------------------------------------ the drawing: three views, first angle, hidden lines dashed
VIEWS = {'front': np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float), 'top': np.array([[1, 0, 0], [0, 1, 0], [0, 0, -1]], float), 'left': np.array([[0, -1, 0], [0, 0, 1], [1, 0, 0]], float)}   # rows: right, up, away from the eye
def edges(V, F):
    """edge list with its two faces, face normals; vertices in the same place count as one"""
    q, inv = np.unique(np.round(V, 3), axis=0, return_inverse=True); f = inv.reshape(-1)[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; n = np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]); l = np.linalg.norm(n, axis=1); n = n / (l[:, None] + 1e-20)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); w = np.tile(np.arange(len(f)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, w = e[o], w[o]; same = (e[1:] == e[:-1]).all(1); i = np.flatnonzero(same); i = i[np.r_[True, np.diff(i) > 1]] if len(i) else i; return q, f, n, l, e[i], w[i], w[i + 1]
def circles(q, f, n, l, e, a, b):
    """flat faces with a round edge: (centre, diameter, normal), from the outlines of flat regions"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    flat = np.einsum('ij,ij->i', n[a], n[b]) > .99999; r = connected_components(coo_matrix((np.ones(flat.sum()), (a[flat], b[flat])), shape=(len(f), len(f))), directed=False)[1]; out = []
    ra, rb = r[a], r[b]; k = ra != rb; E, RA, RB = e[k], ra[k], rb[k]; by = {}
    for (x, y), u, v in zip(E.tolist(), RA.tolist(), RB.tolist()): by.setdefault(u, []).append((x, y)); by.setdefault(v, []).append((x, y))
    for g, L in by.items():
        if len(L) < 10: continue
        nb = {}; [(nb.setdefault(x, []).append(y), nb.setdefault(y, []).append(x)) for x, y in L]; left = set(nb)
        while left:
            s = left.pop(); loop, p = [s], s
            while True:
                nx = [y for y in nb[p] if y in left]
                if not nx: break
                p = nx[0]; left.discard(p); loop.append(p)
            if len(loop) < 10: continue
            P = q[loop]; c = P.mean(0); R = np.linalg.norm(P - c, axis=1)
            if R.mean() > .5 and np.ptp(R) < .004 * R.mean(): out.append((c, 2 * R.max(), n[g]))
    return out
def lines(q, e, a, b, n, M, V, F):
    """segments of one view: seen and hidden, in mm of the part. Seen or hidden is decided by a depth picture"""
    import ctypes; from view import lib
    P = q @ M.T; d = n @ M[2]; ang = np.einsum('ij,ij->i', n[a], n[b]); sharp = ang < math.cos(math.radians(35)); sg = np.where(np.abs(d) < 1e-6, 0, np.sign(d)); k = sharp | (sg[a] != sg[b]); E = e[k]; sh = sharp[k]; p0, p1 = P[E[:, 0]], P[E[:, 1]]
    keep = np.linalg.norm(p1[:, :2] - p0[:, :2], axis=1) > 1e-3; p0, p1, sh = p0[keep], p1[keep], sh[keep]; lo, hi = P[:, :2].min(0), P[:, :2].max(0); c = (lo + hi) / 2; size = max(hi - lo) * 1.02; W = 2400; pix = size / W
    T = np.concatenate([(P[:, :2] - c), P[:, 2:]], 1)[F].reshape(-1, 9).astype(np.float32); T = np.ascontiguousarray(T); Z = np.full(W * W, -1e30, np.float32); K = np.zeros((W * W, 3), np.uint8); N = np.zeros((W * W, 3), np.float32); J = np.full(W * W, -1, np.int32); C = np.zeros((len(T), 3), np.uint8); I = np.zeros(len(T), np.int32); r = lambda x: x.ctypes.data_as(ctypes.c_void_p); f = ctypes.c_float
    lib().paint(r(T), r(C), r(I), ctypes.c_long(len(T)), W, W, f(1 / pix), 0, f(-1e30), r(Z), r(K), r(N), r(J)); Z = -Z.reshape(W, W)                       # depth away from the eye; +1e30 where nothing is
    far = Z.copy()                                                                      # the deepest thing within two pixels, so that a line does not hide itself
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2): far = np.maximum(far, np.roll(Z, (dy, dx), (0, 1)))
    L = np.linalg.norm(p1[:, :2] - p0[:, :2], axis=1); m = np.clip((L / pix / 6).astype(int), 1, 60); who = np.repeat(np.arange(len(m)), m); first = np.cumsum(m) - m; t = (np.arange(len(who)) - first[who] + .5) / m[who]; X = p0[who] + (p1 - p0)[who] * t[:, None]
    vis = X[:, 2] <= far[np.clip((W / 2 - (X[:, 1] - c[1]) / pix).astype(int), 0, W - 1), np.clip(((X[:, 0] - c[0]) / pix + W / 2).astype(int), 0, W - 1)] + 3 * pix; got = np.add.reduceat(vis, first) if len(m) else np.zeros(0)
    seen = [(u[:2], v[:2]) for u, v in zip(p0[got == m], p1[got == m])]; hid = [(u[:2], v[:2]) for u, v in zip(p0[(got == 0) & sh], p1[(got == 0) & sh])]
    for q0 in np.flatnonzero((got > 0) & (got < m)):
        w, u, v, z, j = int(m[q0]), p0[q0], p1[q0], vis[first[q0]:first[q0] + m[q0]], 0
        while j < w:
            i = j
            while j < w and z[j] == z[i]: j += 1
            if z[i] or sh[q0]: (seen if z[i] else hid).append(((u + (v - u) * i / w)[:2], (u + (v - u) * j / w)[:2]))
    return join_up(seen), join_up(hid), lo, hi
def join_up(S):
    """drop doubles: a front edge and the one right behind it"""
    return [np.array(x).reshape(2, 2) for x in dict.fromkeys(tuple(np.round(np.array(sorted([tuple(a), tuple(b)])), 2).ravel()) for a, b in S)]
SCALES = [(10, 1), (5, 1), (2, 1), (1, 1), (1, 2), (1, 5), (1, 10), (1, 20), (1, 50), (1, 100), (1, 200), (1, 500), (1, 1000)]
def cut(V, F):
    """the part cut through its middle, seen from the front: outlines in mm. Of a ring only the right hand side"""
    from kit import Manifold; from manifold3d import Mesh
    box = np.ptp(V, axis=0); far = int(box.argmax()); slim = box[far] > 12 * np.sort(box)[1]; R = [[1, 0, 0], [0, 0, 1], [0, -1, 0]] if not slim else [[[0, 1, 0], [0, 0, 1], [1, 0, 0]], [[1, 0, 0], [0, 0, 1], [0, -1, 0]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]]][far]      # a long thin part is cut across, not along
    m = Manifold(Mesh(vert_properties=(V @ np.array(R, float).T).astype(np.float32), tri_verts=F.astype(np.uint32)))          # right stays, up becomes the second axis, the eye looks along the third
    z = 1e-3 * float(np.ptp(V[:, 1])); c = m.slice(z); L = c.decompose()
    if not L: return [], [], False, slim
    if slim: return [np.asarray(x, float) for x in c.to_polygons()], [], False, True
    B = [np.array(x.bounds()).reshape(2, 2) for x in L]; whole = np.array(c.bounds()).reshape(2, 2); right = [q for q in range(len(L)) if B[q][0][0] > whole.mean(0)[0]]; big = np.ptp(whole, axis=0).max()
    one = bool(right) and max(max(B[q][1][0] for q in right) - min(B[q][0][0] for q in right), whole[1][1] - whole[0][1]) < .25 * big; P = [np.asarray(x, float) for q in (right if one else range(len(L))) for x in L[q].to_polygons()]
    if not one: return P, [], False, False
    e = .011 * big; lo = min(x[:, 0].min() for x in P) - e; b = m.trim_by_plane([0., 0., 1.], z).trim_by_plane([0., 0., -1.], -z - e)      # what stands just behind the cut closes the holes it runs through
    return P, [np.asarray(x, float) for q in b.project().decompose() if q.bounds()[0] > lo for x in q.to_polygons()], True, False
def hatch(P, s):
    """45 degree lines inside the outlines, s apart"""
    R = np.array([[1, 1], [-1, 1]]) / math.sqrt(2); E = np.concatenate([np.stack([x, np.roll(x, -1, 0)], 1) for x in P]) @ R.T; lo, hi = E[..., 1].min(), E[..., 1].max(); out = []
    for y in np.arange(lo + s / 2, hi, s):
        a, b = E[:, 0], E[:, 1]; k = (a[:, 1] > y) != (b[:, 1] > y); x = np.sort(a[k, 0] + (b[k, 0] - a[k, 0]) * (y - a[k, 1]) / (b[k, 1] - a[k, 1])); out += [(np.array([u, y]) @ R, np.array([v, y]) @ R) for u, v in zip(x[::2], x[1::2])]
    return out
def drawing(out, V, F, info):
    """A3 sheet as a list of strokes and words; the same list goes to SVG and DXF"""
    import ezdxf; fmt = lambda x: f'{x:.1f}'.rstrip('0').rstrip('.') if x < 1000 else f'{x:.0f}'; q, f, n, l, e, a, b = edges(V, F); cir = circles(q, f, n, l, e, a, b); w, dp, h = np.ptp(V, axis=0); PW, PH = 420, 297; gap = 34
    k = next((p / r for p, r in SCALES if (w + dp) * p / r + gap < 330 and (h + dp) * p / r + gap < 208), 1 / 1000); name = next(f'{p}:{r}' for p, r in SCALES if p / r == k); ox, oy = 36 + max(0, (330 - (w + dp) * k - gap) / 2), 72 + max(0, (208 - (h + dp) * k - gap) / 2); O = {'top': (ox, oy), 'front': (ox, oy + dp * k + gap), 'left': (ox + w * k + gap, oy + dp * k + gap)}; S, Tx, D = [], [], []
    for v, M in VIEWS.items():
        see, hid, lo, hi = lines(q, e, a, b, n, M, V, f if len(f) < 2e5 else f); at = lambda p: (O[v][0] + (p[0] - lo[0]) * k, O[v][1] + (p[1] - lo[1]) * k); S += [('seen', at(x), at(y)) for x, y in see] + ([('hidden', at(x), at(y)) for x, y in hid] if len(hid) < 6000 else []); W, H = (hi - lo) * k; X, Y = O[v]
        if v == 'front': D += [((X, Y + H), (X + W, Y + H), 9, 'h', hi[0] - lo[0], k), ((X, Y), (X, Y + H), -9, 'v', hi[1] - lo[1], k)]
        if v == 'top': D += [((X, Y), (X, Y + H), -9, 'v', hi[1] - lo[1], k)]
        Tx.append((X + W / 2, Y - 8, {'front': 'front', 'top': 'from above', 'left': 'from the left'}[v], 2.6, 'middle')); mine = {}                         # round edges that face this view: one word for every diameter
        for c, dia, nn in cir:
            if abs(nn @ M[2]) > .999: c2 = (M @ c)[:2]; mine.setdefault(round(dia, 1), set()).add(tuple(np.round(c2, 1)))
        big = sorted(mine.items(), key=lambda z: -z[0]); big = big[:3] + [z for z in big[3:] if len(z[1]) > 2][:3]; side = 0
        for dia, cs in big:
            cs = np.array(sorted(cs)); m = cs.mean(0); r = np.linalg.norm(cs - m, axis=1); word = (f'{len(cs)} x ' if len(cs) > 1 else '') + f'%%c{fmt(dia)}' + (f' on %%c{fmt(2 * r.mean())}' if len(cs) > 3 and np.ptp(r) < .01 * r.mean() else ''); c = cs[np.argmax(cs[:, 0] + cs[:, 1])]; an = math.radians(42 - 17 * side); p = np.array(at(c + dia / 2 * np.array([math.cos(an), math.sin(an)]))); g = np.array([X + W + 4, Y + H - 2 - 5.5 * side]); side += 1; S.append(('thin', tuple(p), tuple(g))); Tx.append((g[0] + 1, g[1] - 1, word, 2.8, 'start'))
            if len(cs) <= 12: [S.extend([('centre', (z[0] - dia * k * .62, z[1]), (z[0] + dia * k * .62, z[1])), ('centre', (z[0], z[1] - dia * k * .62), (z[0], z[1] + dia * k * .62))]) for z in [at(x) for x in cs]]
    P, behind, one, slim = cut(V, F); X0, Y0, X1, Y1 = O['left'][0] + 14, 66, 396, O['left'][1] - 24                              # the cut goes into the free corner, at its own scale
    if P and X1 - X0 > 30 and Y1 - Y0 > 25:
        lo = np.min([x.min(0) for x in P], 0); hi = np.max([x.max(0) for x in P], 0); z = next((p / r for p, r in SCALES if (hi[0] - lo[0]) * p / r < X1 - X0 and (hi[1] - lo[1]) * p / r < Y1 - Y0), None); zn = next((f'{p}:{r}' for p, r in SCALES if p / r == z), '')
        if z:
            W, H = (hi - lo) * z; Y = Y0 + (Y1 - Y0 - H) / 2; at = lambda p: (X0 + (p[0] - lo[0]) * z, Y + (p[1] - lo[1]) * z)
            for x in P: S += [('seen', at(u), at(v)) for u, v in zip(x, np.roll(x, -1, 0))]
            for x in behind: S += [('thin', at(u), at(v)) for u, v in zip(x, np.roll(x, -1, 0))]
            S += [('thin', at(u), at(v)) for u, v in hatch(P, 2.2 / z)]; D += [((X0, Y + H), (X0 + W, Y + H), 7, 'h', hi[0] - lo[0], z), ((X0, Y), (X0, Y + H), -7, 'v', hi[1] - lo[1], z)]
            Tx.append((X0 + W / 2, Y - 7, ('cut A-A through the middle' if not slim else 'cut across, half way along') + (', right hand side only' if one else '') + f', {zn}', 2.6, 'middle')); X, Y = O['top']; d2 = (V[:, 1].max() - V[:, 1].min()) / 2 * k
            if not slim: S += [('centre', (X - 5, Y + d2), (X + w * k + 5, Y + d2))]; Tx += [(X - 8.5, Y + d2 - 1.2, 'A', 3, 'start'), (X + w * k + 6.5, Y + d2 - 1.2, 'A', 3, 'start')]
    S += [('frame', p, r) for p, r in (((10, 10), (410, 10)), ((410, 10), (410, 287)), ((410, 287), (10, 287)), ((10, 287), (10, 10)), ((10, 52), (410, 52)), ((250, 10), (250, 52)))]
    for i, t in enumerate(info['block']): Tx.append((14, 45 - 6.2 * i, t, 3, 'start'))
    for i, t in enumerate([info['title'], f"scale {name}, millimetres, first angle, sheet A3", 'sizes read from the mesh; no tolerances on file', '15 MW offshore reference turbine, every part']): Tx.append((254, 44 - 8 * i, t, 5 if i == 0 else 3, 'start'))
    y = lambda v: PH - v; col = dict(seen=('#111', .35), hidden=('#666', .18), centre=('#a33', .13), thin=('#111', .15), frame=('#111', .5)); dash = dict(hidden='1.6 .9', centre='4 .8 .8 .8'); s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}mm" height="{PH}mm" font-family="Helvetica,Arial,sans-serif" fill="#111"><rect width="{PW}" height="{PH}" fill="#fff"/>']
    for lay in col:
        p = ''.join(f'M{u[0]:.2f} {y(u[1]):.2f}L{v[0]:.2f} {y(v[1]):.2f}' for g, u, v in S if g == lay)
        if p: s.append(f'<path d="{p}" fill="none" stroke="{col[lay][0]}" stroke-width="{col[lay][1]}" stroke-linecap="round"' + (f' stroke-dasharray="{dash[lay]}"' if lay in dash else '') + '/>')
    esc = lambda t: t.replace('%%c', '\u2300').replace('&', '&amp;').replace('<', '&lt;'); s += [f'<text x="{x:.2f}" y="{y(v):.2f}" font-size="{z * 1.25:.2f}" text-anchor="{an}">{esc(t)}</text>' for x, v, t, z, an in Tx]
    for p, r, o, way, val, z in D:
        if way == 'h': u, v = (p[0], p[1] + o), (r[0], r[1] + o); ext = [((p[0], p[1] + 1), (p[0], u[1] + 1.5)), ((r[0], r[1] + 1), (r[0], v[1] + 1.5))]; ar = [((1, 0), u), ((-1, 0), v)]; tx = f'<text x="{(u[0] + v[0]) / 2:.2f}" y="{y(u[1] + 1.2):.2f}" font-size="3.6" text-anchor="middle">{fmt(val)}</text>'
        else: u, v = (p[0] + o, p[1]), (r[0] + o, r[1]); ext = [((p[0] - 1, p[1]), (u[0] - 1.5, u[1])), ((r[0] - 1, r[1]), (v[0] - 1.5, v[1]))]; ar = [((0, 1), u), ((0, -1), v)]; tx = f'<text transform="translate({u[0] - 1.2:.2f} {y((u[1] + v[1]) / 2):.2f}) rotate(-90)" font-size="3.6" text-anchor="middle">{fmt(val)}</text>'
        s.append('<path d="' + ''.join(f'M{i[0]:.2f} {y(i[1]):.2f}L{j[0]:.2f} {y(j[1]):.2f}' for i, j in ext + [(u, v)]) + '" stroke="#111" stroke-width=".15"/>' + ''.join(f'<path d="M{c[0]:.2f} {y(c[1]):.2f}L{c[0] + 2.6 * g[0] - .45 * g[1]:.2f} {y(c[1] + 2.6 * g[1] + .45 * g[0]):.2f}L{c[0] + 2.6 * g[0] + .45 * g[1]:.2f} {y(c[1] + 2.6 * g[1] - .45 * g[0]):.2f}Z"/>' for g, c in ar) + tx)
    (out / 'drawing.svg').write_text('\n'.join(s) + '\n</svg>\n')
    doc = ezdxf.new('R2010', setup=True); doc.units = ezdxf.units.MM; ms = doc.modelspace(); doc.styles.add('T', font='Arial.ttf')
    for lay, c, t in (('seen', 7, 'CONTINUOUS'), ('hidden', 8, 'DASHED'), ('centre', 1, 'CENTER'), ('thin', 7, 'CONTINUOUS'), ('frame', 7, 'CONTINUOUS'), ('words', 7, 'CONTINUOUS'), ('sizes', 3, 'CONTINUOUS')): doc.layers.add(lay, color=c, linetype=t)
    doc.header['$LTSCALE'] = 4 if name else 1; [ms.add_line(u, v, dxfattribs=dict(layer=g)) for g, u, v in S]
    for x, v, t, z, an in Tx: ms.add_text(t, height=z, dxfattribs=dict(layer='words', style='T')).set_placement((x, v), align=ezdxf.enums.TextEntityAlignment.CENTER if an == 'middle' else ezdxf.enums.TextEntityAlignment.LEFT)
    for p, r, o, way, val, z in D: ms.add_linear_dim(base=(p[0], p[1] + o) if way == 'h' else (p[0] + o, p[1]), p1=p, p2=r, angle=0 if way == 'h' else 90, dimstyle='EZDXF', override=dict(dimlfac=1 / z, dimtxt=2.8, dimasz=2.4, dimdec=1, dimexe=1.5, dimexo=1, dimtad=1), dxfattribs=dict(layer='sizes')).render()
    doc.saveas(out / 'drawing.dxf'); return name, cir
# ------------------------------------------------------------------ words
def notes(sub, part):
    f = ROOT / 'page/teach/notes' / f'{sub}.json'
    return [x for x in json.loads(f.read_text()) if re.search(x['match'], part)] if f.exists() else []
def main():
    t = time.time(); sub, part, d, ks, i, vol = find(sys.argv[1] if len(sys.argv) > 1 else ''); k = int(ks[i]); V, F = mesh(d, k); mid = (V.min(0) + V.max(0)) / 2; V = V - mid; mat, why, how = (str(d[x][k]) for x in ('mats', 'why', 'how')); at = d['AT'][d['aoff'][k]:d['aoff'][k + 1]]
    whys, hows = [list(dict.fromkeys(str(d[x][q]) for q in ks if str(d[x][q]))) for x in ('why', 'how')]; rho, kind, src = weigh.density(sub, part, mat); kg = vol[i] * 1e-9 * rho; n = int(sum(np.diff(d['aoff'])[ks])); out = ROOT / 'lifted' / (f'{sub}.{part}' + (f'.{i}' if len(sys.argv[1].split(':')) > 1 else '')); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    title = f'{sub}.{part}'; S = Step(out / 'part.step', title); pd = S.solid(title, (why or part)[:200], mat, V, F); S.close(); stl(out / 'part.stl', V, F); threemf(out / 'part.3mf', V, F, title)
    from view import COL, picture; T = V[F].reshape(-1, 9).astype(np.float32); picture(T, np.repeat(np.array([COL.get(mat, (180, 180, 180))], np.uint8), len(T), 0), np.zeros(len(T), np.int32), (-.6, -1, .55), w=1000, h=760).save(out / 'picture.png')
    short = lambda x, n: x if len(x) <= n else x[:n].rsplit(' ', 1)[0] + ' ...'; stuff = (src.rsplit(', ', 1)[-1] if 'material table' in src else src).split('. ')[0].split(';')[0].replace('_', ' ') + f', outside as {mat.replace(chr(95), chr(32))}'
    g = lambda x: f'{x:.3g} g' if x < 1 else (f'{x:.4g} kg' if x < 1000 else f'{x / 1000:.4g} t'); m = g(kg) if kg >= 1 else f'{kg * 1000:.3g} g'; how1 = (hows or ['process not on file'])[0]; scale, cir = drawing(out, V, F, dict(title=title, block=[f'material: {stuff}', short(f'made: {how1}', 105), f'mass: {m} each, {len(at)} of this shape, {n} of this kind', short(f'for: {(whys or ["not on file"])[0]}', 105), f'density {rho:.0f} kg/m3 ({kind})']))
    near = touching(sub, k, d); fast = {x: c for x, c in near.items() if not re.search('torque_mark', x[1]) and re.search(r'bolt|stud|nut|screw|washer|weld|rivet|clip|clamp|strap|cleat|pin(_|$)', x[1])}; rest = {x: c for x, c in near.items() if x not in fast and 'torque_mark' not in x[1]}; say = lambda q: ', '.join(f"{a if a != sub else ''}{'.' if a != sub else ''}{b}" + (f' ({c})' if c > 1 else '') for (a, b), c in sorted(q.items(), key=lambda z: (z[0][0] != sub, z[0][1]))); N = notes(sub, part); w = at[0][:3, :3] @ mid + at[0][:3, 3]
    L = [f'# {title}', '', f'![the part](picture.png)', '', '| | |', '|---|---|', f'| How many | {n} in the machine' + (f', in {len(ks)} shapes; this is number {i}, used {len(at)} times' if len(ks) > 1 else '') + ' |', f'| Size | {" x ".join(f"{x:.4g}" for x in np.ptp(V, axis=0))} mm |', f'| Mass | {m} each, from its volume and {rho:.0f} kg/m3 ({kind}: {src}) |', f'| Material | {stuff} |', f'| Process | {"; ".join(hows) or "not on file"} |', f'| What it does | {"; ".join(whys) or "not on file"} |',
         f'| Fastened by | {say(fast) or "nothing found within 2 mm that is a fastener or a weld"} |', f'| Lies against | {say(rest) or "nothing within 2 mm"} |', f'| Where | the first one has its middle at {", ".join(f"{x:.0f}" for x in w)} mm: x away from the wind, y to the left looking downwind, z up from still water |', f'| Drawn in | `machine/parts/{sub}.py` |', '', '"Fastened by" and "lies against" are measured on the solids: whatever is within 2 mm of the first piece. The numbers in brackets are counted by boxes and can be a little high.', '', '## Why it is so', '']
    for x in N: q = x.get('source') or {}; L += [f"**{x['head']}** " + ' '.join(x.get('lines', [])), '', x.get('more', ''), '', f"Kind: {x.get('kind', 'not said')}." + (' Source: ' + ', '.join(str(q[z]) for z in ('who', 'title', 'year', 'page') if q.get(z)) + '.' if isinstance(q, dict) and q else ''), '']
    if not N: L += ['No note on file for this part. What the builder wrote beside it stands in the table.', '']
    L += ['## Files', '', f'`part.step` AP242, {len(F):,} triangles, not smooth surfaces. `part.stl` and `part.3mf` for a slicer. `drawing.svg` and `drawing.dxf`, three views, first angle, scale {scale}. All in millimetres, the middle of the box at 0.', '', 'The mesh is a drawing of the part, not a release for making it: threads, tolerances and surface marks are not on file unless the note says so.', '']
    (out / 'README.md').write_text('\n'.join(L)); print(f'{out.relative_to(ROOT)}/: ' + ', '.join(f'{f.name} {f.stat().st_size / 1e3:.0f} kB' for f in sorted(out.iterdir())) + f'   {time.time() - t:.0f} s')
if __name__ == '__main__': main()
