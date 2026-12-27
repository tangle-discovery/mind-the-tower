"""Shared tools: dials, parts register, shapes of revolution with fillets, and the GLB writer.
Units: millimetres in CAD, metres in the GLB. Drive train parts lie along +X (downwind along the shaft)."""
import json, math, struct, os, sys
from pathlib import Path
import numpy as np
from build123d import *
from build123d import Shape
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DERIVED = Path(os.environ.get('DERIVED', ROOT / 'build/derived.json'))
D = json.loads(DERIVED.read_text())
S = D['scale']
DENS = {'steel': 7850, 'cast_iron': 7100, 'copper': 8960, 'ndfeb': 7500, 'lamination': 7650, 'brass': 8500, 'grp': 1850,
        'aluminium': 2700, 'rubber': 1200, 'epoxy_glass': 1900, 'oil': 880, 'grease': 900}
# finish -> (base colour linear, metallic, roughness): a starting look, the page replaces it by name
FIN = {'cast_paint': ((.62, .64, .63), .0, .62), 'machined': ((.72, .73, .74), 1., .32), 'ground': ((.82, .83, .85), 1., .14),
       'rolled_steel': ((.30, .31, .33), .9, .55), 'laminate_gelcoat': ((.86, .87, .86), 0., .35), 'laminate_bare': ((.62, .66, .50), 0., .6),
       'copper_insulated': ((.42, .13, .035), .1, .45), 'lamination_stack': ((.33, .34, .36), .75, .5), 'magnet_coated': ((.42, .43, .45), .9, .3),
       'oiled': ((.45, .38, .22), .9, .2), 'galvanised': ((.55, .57, .58), .85, .5), 'weld': ((.36, .35, .34), .9, .6), 'rubber': ((.02, .02, .022), 0., .8),
       'cable': ((.015, .015, .018), 0., .55), 'paint_marine': ((.72, .73, .70), 0., .45), 'concrete': ((.5, .5, .48), 0., .9), 'brass': ((.62, .42, .13), 1., .3),
       'foam': ((.7, .68, .5), 0., .9), 'carbon': ((.03, .03, .035), .1, .4)}
METRIC = [6, 8, 10, 12, 16, 20, 24, 30, 36, 42, 48, 56, 64, 72, 80, 90, 100]


def mbolt(d):
    """nearest standard metric size at or above d (scaled dials still use bolts one can buy)"""
    return next((m for m in METRIC if m >= d - 1e-6), METRIC[-1])


def path2d(pts, r=None):
    """closed polygon (a, b) with corner radii {index: radius} -> list of ('L', p, q) and ('A', p, m, q)"""
    r = r or {}; n = len(pts); P = [np.array(p, float) for p in pts]; out = []; ends = []
    for i in range(n):
        p, a, b = P[i], P[i - 1], P[(i + 1) % n]
        rr = r.get(i, 0)
        if rr <= 0: ends.append((p, None, p)); continue
        u, v = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(np.clip(u @ v, -1, 1)); t = rr / math.tan(ang / 2)
        lim = .49 * min(np.linalg.norm(a - p), np.linalg.norm(b - p))
        if t > lim: t = lim; rr = t * math.tan(ang / 2)
        c = p + (u + v) / np.linalg.norm(u + v) * rr / math.sin(ang / 2)
        m = c + (p - c) / np.linalg.norm(p - c) * rr
        ends.append((p + u * t, m, p + v * t))
    for i in range(n):
        a, m, b = ends[i]
        if m is not None: out.append(('A', a, m, b))
        q = ends[(i + 1) % n][0]
        if np.linalg.norm(q - b) > 1e-6: out.append(('L', b, q))
    return out


def face_xz(pts, r=None):
    """face in the XZ plane: a along X, b along Z"""
    v = lambda p: Vector(p[0], 0, p[1]); e = []
    for s in path2d(pts, r):
        e.append(Edge.make_line(v(s[1]), v(s[2])) if s[0] == 'L' else Edge.make_three_point_arc(v(s[1]), v(s[2]), v(s[3])))
    return Face(Wire(e))


def rev(pts, r=None, angle=360, axis=Axis.X):
    """ring or drum: profile (station u, radius) turned round the shaft axis"""
    sh = revolve(face_xz(pts, r), axis, angle)
    return sh


def ring_holes(shape, u0, u1, pcd, d, n, phase=0.):
    """axial holes on a pitch circle, cut in one boolean"""
    tools = [Pos(u0, 0, 0) * Rot(math.degrees(2 * math.pi * i / n) + phase, 0, 0) * Pos(0, 0, pcd / 2) * Rot(0, 90, 0) *
             Cylinder(d / 2, u1 - u0, align=(Align.CENTER, Align.CENTER, Align.MIN)) for i in range(n)]
    return shape - tools


def xf(loc):
    """build123d Location -> 4x4 in metres"""
    t = loc.wrapped.Transformation(); m = np.eye(4)
    for i in range(3):
        for j in range(4): m[i, j] = t.Value(i + 1, j + 1)
    m[:3, 3] *= 1e-3
    return m


def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def R(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]
    m[i, i] = c; m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m


def tess(shape, tol=1., ang=.2):
    """per face triangles with surface normals: smooth on curved faces, crisp at every edge. Millimetres."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.BRepLib import BRepLib
    w = shape.wrapped if hasattr(shape, 'wrapped') else shape
    if isinstance(shape, (list, tuple)): shape = Compound(children=list(shape)); w = shape.wrapped
    BRepMesh_IncrementalMesh(w, tol, False, ang, False)
    out = []
    for f in shape.faces():
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None: continue
        BRepLib.EnsureNormalConsistency_s
        t.ComputeNormals() if not t.HasNormals() else None
        tr = loc.Transformation(); rv = f.wrapped.Orientation() == TopAbs_REVERSED
        n = t.NbNodes(); V = np.zeros((n, 3)); N = np.zeros((n, 3))
        for i in range(1, n + 1):
            p = t.Node(i).Transformed(tr); V[i - 1] = (p.X(), p.Y(), p.Z())
        I = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        if rv: I = I[:, [0, 2, 1]]
        out.append((f, V, None, I))
    return out


def smooth_normals(V, I):
    fn = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, I[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)


class Mesh:
    """triangles grouped by finish"""
    def __init__(self): self.g = {}
    def add(self, V, I, fin, N=None):
        V = np.asarray(V, float); I = np.asarray(I, int)
        if len(I) == 0: return self
        self.g.setdefault(fin, []).append((V, smooth_normals(V, I) if N is None else np.asarray(N, float), I)); return self
    def merged(self):
        o = {}
        for f, L in self.g.items():
            k = np.cumsum([0] + [len(v) for v, _, _ in L]); o[f] = (np.vstack([v for v, _, _ in L]), np.vstack([n for _, n, _ in L]), np.vstack([i + a for (_, _, i), a in zip(L, k)]))
        return o
    def tris(self): return sum(len(i) for L in self.g.values() for _, _, i in L)


def mesh_of(shape, fin, tol=1., ang=.2, pick=None, fin2='machined'):
    """pick(face) True -> fin2 (for example the machined faces of a casting)"""
    m = Mesh()
    for f, V, N, I in tess(shape, tol, ang): m.add(V, I, fin2 if pick and pick(f) else fin)
    return m


def lathe(pts, r=None, fin='machined', n=96, arc=3, fins=None, a0=0., a1=360.):
    """light mesh of a shape of revolution round X, straight from the same profile the CAD uses.
    fins: {segment index of the polygon side: finish}"""
    m = Mesh(); fins = fins or {}; segs = path2d(pts, r); k = -1; full = abs(a1 - a0) >= 359.999
    th = np.radians(np.linspace(a0, a1, n + 1)); c, s = np.cos(th), np.sin(th)
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, list(pts[1:]) + [pts[0]]))
    nseg = 0
    for sg in segs:
        if sg[0] == 'L': line = [sg[1], sg[2]]; nseg += 1; f = fins.get(nseg - 1, fin)
        else:
            p, q, w = sg[1], sg[2], sg[3]; A = np.array([q - p, w - p]); b = .5 * np.array([q @ q - p @ p, w @ w - p @ p]); cc = np.linalg.solve(A * 1., b)
            rr = np.linalg.norm(p - cc); t0 = math.atan2(*(p - cc)[::-1]); t1 = math.atan2(*(w - cc)[::-1]); dt = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
            line = [cc + rr * np.array([math.cos(t0 + dt * i / arc), math.sin(t0 + dt * i / arc)]) for i in range(arc + 1)]; f = fin
        L = np.array(line); V = np.stack([np.repeat(L[:, 0][:, None], n + 1, 1), L[:, 1][:, None] * -s[None], L[:, 1][:, None] * c[None]], -1).reshape(-1, 3)
        I = []
        for i in range(len(L) - 1):
            for j in range(n):
                a, b, d, e = i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1
                I += [(a, b, d), (b, e, d)] if area > 0 else [(a, d, b), (b, d, e)]
        # normals from the profile
        if sg[0] == 'L':
            d = L[1] - L[0]; nn = np.array([[d[1], -d[0]]] * 2) / np.linalg.norm(d)
        else:
            nn = (L - cc) / rr; d = L[1] - L[0]; chk = np.array([d[1], -d[0]]); nn = nn * np.sign(nn[0] @ chk)
        if area < 0: nn = -nn
        N = np.stack([np.repeat(nn[:, 0][:, None], n + 1, 1), nn[:, 1][:, None] * -s[None], nn[:, 1][:, None] * c[None]], -1).reshape(-1, 3)
        V = np.where(np.abs(V) < 1e-9, 0, V); I = np.array(I)
        # drop zero area triangles at the axis
        ar = np.linalg.norm(np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]), axis=1); I = I[ar > 1e-6]
        g = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); 
        if len(I) and (g * N[I[:, 0]]).sum() < 0: I = I[:, [0, 2, 1]]
        m.add(V, I, f, N)
    if not full:  # close a cut with flat ends
        from shapely.geometry import Polygon
        import shapely
        poly = [];
        for sg in segs: poly += [sg[1]] if sg[0] == 'L' else [sg[1], sg[2]]
        P = np.array(poly); tri = _earcut(P)
        for ang_, flip in ((th[0], 0), (th[-1], 1)):
            V = np.stack([P[:, 0], -P[:, 1] * math.sin(ang_), P[:, 1] * math.cos(ang_)], -1); I = tri[:, [0, 2, 1]] if flip else tri
            m.add(V, I, 'machined')
    return m


def _earcut(P):
    """tiny ear clipping for section faces"""
    idx = list(range(len(P))); area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in idx)
    if area < 0: idx = idx[::-1]
    out = []; g = 0
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(idx) > 3 and g < 10000:
        g += 1; hit = False
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(P[a], P[b], P[c]) <= 1e-9: continue
            if any(cr(P[a], P[b], P[j]) >= 0 and cr(P[b], P[c], P[j]) >= 0 and cr(P[c], P[a], P[j]) >= 0 for j in idx if j not in (a, b, c)): continue
            out.append((a, b, c)); idx.pop(k); hit = True; break
        if not hit: idx.pop(0)
    out.append(tuple(idx[:3])); return np.array(out)


def box_mesh(x0, x1, y0, y1, z0, z1, fin, m=None):
    m = m or Mesh(); c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    for q in ([0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]): m.add(c[q], [(0, 1, 2), (0, 2, 3)], fin)
    return m


def tube_mesh(pts, r, fin, n=8, m=None, closed=False):
    """pipe, cable or handrail along a polyline"""
    m = m or Mesh(); P = np.array(pts, float); k = len(P); V = []; Ns = []; up = np.array([0, 0, 1.])
    for i in range(k):
        t = P[min(i + 1, k - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
        a = np.cross(t, up if abs(t[2]) < .9 else np.array([1., 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        for j in range(n + 1):
            q = 2 * math.pi * j / n; d = math.cos(q) * a + math.sin(q) * b; V.append(P[i] + r * d); Ns.append(d)
    I = []
    for i in range(k - 1):
        for j in range(n): a = i * (n + 1) + j; I += [(a, a + n + 1, a + 1), (a + 1, a + n + 1, a + n + 2)]
    V, Ns, I = np.array(V), np.array(Ns), np.array(I); g = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])
    if (g * Ns[I[:, 0]]).sum() < 0: I = I[:, [0, 2, 1]]
    m.add(V, I, fin, Ns)
    for i, sgn in ((0, -1), (k - 1, 1)):
        t = P[min(i + 1, k - 1)] - P[max(i - 1, 0)]; t = t / np.linalg.norm(t) * sgn; b = V[i * (n + 1):i * (n + 1) + n]
        J = np.array([(0, j, j + 1) for j in range(1, n - 1)]); g = np.cross(b[1] - b[0], b[2] - b[0]) @ t
        m.add(b, J if g > 0 else J[:, [0, 2, 1]], fin)
    return m


def bolt_mesh(d, stick, n=6, washer=True, nut=.8, fin='galvanised'):
    """head or nut with washer and stud end standing on the z = 0 face, axis +Z"""
    m = Mesh(); af = 1.5 * d / math.cos(math.pi / 6) / 2
    def prism(r, z0, z1, k, f, cap=True):
        a = np.arange(k + 1) * 2 * math.pi / k; x, y = r * np.cos(a), r * np.sin(a)
        for i in range(k): m.add([[x[i], y[i], z0], [x[i + 1], y[i + 1], z0], [x[i + 1], y[i + 1], z1], [x[i], y[i], z1]], [(0, 1, 2), (0, 2, 3)], f) if k <= 6 else None
        if k > 6:
            V = np.array([[x[i], y[i], z] for z in (z0, z1) for i in range(k + 1)]); N = np.array([[math.cos(a[i]), math.sin(a[i]), 0] for _ in (0, 1) for i in range(k + 1)])
            m.add(V, [t for i in range(k) for t in ((i, i + 1, i + k + 2), (i, i + k + 2, i + k + 1))], f, N)
        if cap: m.add([[x[i], y[i], z1] for i in range(k)], [(0, i, i + 1) for i in range(1, k - 1)], f); m.add([[x[i], y[i], z0] for i in range(k)], [(0, i + 1, i) for i in range(1, k - 1)], f)
    h0 = 0
    if washer: prism(.95 * d, 0, .15 * d, 12, fin); h0 = .15 * d
    prism(af, h0, h0 + nut * d, 6, fin)
    if stick > 0: prism(.5 * d, h0 + nut * d, h0 + nut * d + stick, 8, fin)
    return m


# ---------------------------------------------------------------- register
class Reg:
    def __init__(self): self.parts = {}; self.nodes = []; self.meshes = {}
    def node(self, name, parent=None, M=None, mesh=None, extras=None):
        self.nodes.append(dict(name=name, parent=parent, M=np.eye(4) if M is None else M, mesh=mesh, extras=extras or {})); return name
    def part(self, id, name, shape=None, mesh=None, qty=1, material='', dens='steel', process='', finish='machined', located='', held='', access='', ref=None, kind='computed', note='',
             mass=None, parent='nacelle', at=None, step=True, tol=1.5, ang=.25, pick=None, fin2='machined', extras=None, drawing='', names=None, window=None, simple=None):
        """at: list of 4x4 (metres) placements; one node per placement, all share the mesh. mass per piece in kg."""
        if mass is None:
            v = shape.volume if not isinstance(shape, (list, tuple)) else sum(x.volume for x in shape); mass = v * 1e-9 * DENS[dens]
        if id in self.parts: raise SystemExit(f'part id used twice: {id}')
        self.parts[id] = dict(id=id, name=name, qty=qty, mass_kg=mass, material=material, process=process, located_by=located, held_by=held, access=access, reference_mass_kg=ref, kind=kind, note=note, shape=shape if step else None, simple=simple, at=at or [np.eye(4)], parent=parent)
        if mesh is None and shape is not None: mesh = mesh_of(shape, finish, tol, ang, pick, fin2)
        if mesh is not None:
            self.meshes[id] = mesh; pl = at or [np.eye(4)]
            ex = dict(material=material, process=process, finish=finish, mass_kg=round(float(mass), 2), part=id); ex.update(extras or {})
            for i, M in enumerate(pl):
                nm = names[i] if names else (id if len(pl) == 1 else f'{id}__{i:03d}')
                self.node(nm, parent, M, id, ex if i == 0 else dict(part=id, finish=finish, **({k: v for k, v in (extras or {}).items() if k in ('pivot',)})))
            if window is not None:
                self.meshes[id + '_window'] = window; self.node(id + '_window', parent, None, id + '_window', dict(part=id, finish=finish, window=True, note='sector over the top 60 degrees: hide every node ending in _window, and the studs marked window, to look into the bearing'))
        return id
    def mass(self, pred=lambda p: True): return sum(p['mass_kg'] * p['qty'] for p in self.parts.values() if pred(p))
    # ---- GLB
    def glb(self, path, extras):
        fins = sorted({f for m in self.meshes.values() for f in m.g}); buf = bytearray(); views, acc, meshes = [], [], []; mid = {}; uniq = 0
        def push(a, target):
            while len(buf) % 4: buf.append(0)
            b = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(b), target=target)); buf.extend(b); return len(views) - 1
        tri = {}
        for k, m in self.meshes.items():
            prims = []
            for f, (V, N, I) in m.merged().items():
                V = (V * 1e-3).astype('<f4'); key = np.concatenate([np.round(V, 6), np.round(N, 2)], 1); _, ui, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                V, N, I = V[ui], N[ui], inv.reshape(-1)[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
                if not len(I): continue
                n8 = np.zeros((len(V), 4), 'i1'); n8[:, :3] = np.clip(np.round(N * 127), -127, 127)
                va = push(V, 34962); vv = dict(bufferView=va, componentType=5126, count=len(V), type='VEC3', min=V.min(0).tolist(), max=V.max(0).tolist()); acc.append(vv); a0 = len(acc) - 1
                vb = push(n8, 34962); views[vb]['byteStride'] = 4; acc.append(dict(bufferView=vb, componentType=5120, normalized=True, count=len(V), type='VEC3')); a1 = len(acc) - 1
                small = len(V) < 65535; vi = push(I.astype('<u2' if small else '<u4').reshape(-1), 34963); acc.append(dict(bufferView=vi, componentType=5123 if small else 5125, count=I.size, type='SCALAR')); a2 = len(acc) - 1
                prims.append(dict(attributes=dict(POSITION=a0, NORMAL=a1), indices=a2, material=fins.index(f))); uniq += len(I); tri[k] = tri.get(k, 0) + len(I)
            mid[k] = len(meshes); meshes.append(dict(name=k, primitives=prims))
        ids = {n['name']: i for i, n in enumerate(self.nodes)}
        if len(ids) != len(self.nodes): raise SystemExit('two nodes share a name')
        G = []; drawn = 0
        for n in self.nodes:
            g = dict(name=n['name'], extras=n['extras'])
            if not np.allclose(n['M'], np.eye(4)): t, q = _trs(n['M']); g['translation'] = t; g['rotation'] = q
            if n['mesh'] is not None: g['mesh'] = mid[n['mesh']]; drawn += tri[n['mesh']]
            G.append(g)
        roots = []
        for i, n in enumerate(self.nodes):
            if n['parent'] is None: roots.append(i)
            else: G[ids[n['parent']]].setdefault('children', []).append(i)
        mats = [dict(name=f, pbrMetallicRoughness=dict(baseColorFactor=[*FIN[f][0], 1], metallicFactor=FIN[f][1], roughnessFactor=FIN[f][2])) for f in fins]
        J = dict(asset=dict(version='2.0', generator='cad/nacelle/build.py', extras=dict(extras, unique_triangles=uniq, drawn_triangles=drawn, nodes=len(G))), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'],
                 scene=0, scenes=[dict(nodes=roots)], nodes=G, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
        j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        while len(buf) % 4: buf.append(0)
        J['buffers'][0]['byteLength'] = len(buf); 
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(buf))); f.write(struct.pack('<II', len(j), 0x4E4F534A) + j); f.write(struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
        return dict(unique=uniq, drawn=drawn, nodes=len(G), bytes=os.path.getsize(path), per_part=tri)


def _trs(M):
    from scipy.spatial.transform import Rotation
    q = Rotation.from_matrix(M[:3, :3]).as_quat(); return [round(float(x), 6) for x in M[:3, 3]], [round(float(x), 7) for x in q]


def polar(n, phase=0., u=0.):
    """n placements about the shaft axis"""
    return [T(u) @ R('x', phase + 360 * i / n) for i in range(n)]
