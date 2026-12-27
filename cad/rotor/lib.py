"""Small tools shared by every rotor part: turned rings, tessellation with sharp normals, a plain GLB writer."""
import json, math, struct
import numpy as np
import build123d as bd
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_REVERSED
from OCP.BRepGProp import BRepGProp_Face
from OCP.gp import gp_Pnt, gp_Vec

def turned(profile, axis='z'):
    """A ring turned from a closed (radius, height) polygon about z (or x). A point with a third value is the middle of an arc between its neighbours."""
    v = lambda p: bd.Vector(p[0], 0, p[1]) if axis == 'z' else bd.Vector(p[1], 0, p[0])
    if any(len(p) > 2 for p in profile):
        n = len(profile); e = [bd.Edge.make_three_point_arc(v(profile[i - 1]), v(p), v(profile[(i + 1) % n])) if len(p) > 2 else bd.Edge.make_line(v(p), v(profile[(i + 1) % n])) for i, p in enumerate(profile) if len(p) > 2 or len(profile[(i + 1) % n]) < 3]
        f = bd.Face(bd.Wire(e))
    else: f = bd.Face(bd.Wire.make_polygon([v(p) for p in profile], close=True))
    return bd.Solid.revolve(f, 360, bd.Axis.Z if axis == 'z' else bd.Axis.X)
def cyl(r, z0, z1, x=0, y=0): return bd.Solid.make_cylinder(r, z1 - z0, bd.Plane((x, y, z0)))
def tube(ro, ri, z0, z1): return turned([(ri, z0), (ro, z0), (ro, z1), (ri, z1)])
def hexagon(af, z0, h, bore=0):
    r = af / 2 / math.cos(math.pi / 6)
    w = bd.Wire.make_polygon([bd.Vector(r * math.cos(a), r * math.sin(a), z0) for a in np.arange(6) * math.pi / 3], close=True)
    b = bd.Solid.extrude(bd.Face(w), bd.Vector(0, 0, h))
    return b - cyl(bore, z0 - 1, z0 + h + 1) if bore else b
def one(shape):
    """The single solid inside a boolean result, or a compound when there are several."""
    so = shape.solids(); return so[0] if len(so) == 1 else bd.Compound(so)

def mesh(shape, tol=2.0, ang=0.35):
    """Vertices, normals, triangles in the shape's own units, one vertex per face so edges stay crisp."""
    BRepMesh_IncrementalMesh(shape.wrapped, tol, False, ang, True)
    V, N, F = [], [], []; base = 0
    for face in shape.faces():
        loc = TopLoc_Location(); tri = BRep_Tool.Triangulation_s(face.wrapped, loc)
        if tri is None: continue
        T = loc.Transformation(); n = tri.NbNodes(); rev = face.wrapped.Orientation() == TopAbs_REVERSED
        P = np.array([(q.X(), q.Y(), q.Z()) for q in (tri.Node(i).Transformed(T) for i in range(1, n + 1))])
        t = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]) - 1
        if rev: t = t[:, ::-1]
        g = BRepGProp_Face(face.wrapped); nn = np.zeros((n, 3))
        if tri.HasUVNodes():
            for i in range(n):
                uv = tri.UVNode(i + 1); p, v = gp_Pnt(), gp_Vec(); g.Normal(uv.X(), uv.Y(), p, v); nn[i] = v.X(), v.Y(), v.Z()
        fn = np.zeros((n, 3)); c = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        for k in range(3): np.add.at(fn, t[:, k], c)
        bad = np.linalg.norm(nn, axis=1) < 1e-9; nn[bad] = fn[bad]
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        V.append(P); N.append(nn); F.append(t + base); base += n
    return np.vstack(V), np.vstack(N), np.vstack(F)

def flat(V, F):
    """Facet a raw mesh so each triangle has its own normal."""
    P = np.asarray(V, float)[np.asarray(F)]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return P.reshape(-1, 3), np.repeat(n, 3, 0), np.arange(3 * len(F)).reshape(-1, 3)
def rod(r, z0, z1, n=8, ends=(True, True), smooth=True):
    """Light cylinder for the page: smooth sides, flat ends."""
    a = np.arange(n) * 2 * math.pi / n; c = np.c_[np.cos(a), np.sin(a)]; V, N, F = [], [], []; b = 0
    if smooth:
        V += [np.c_[c * r, np.full(n, z0)], np.c_[c * r, np.full(n, z1)]]; N += [np.c_[c, np.zeros(n)]] * 2; i = np.arange(n); j = (i + 1) % n; F += [np.c_[i, j, j + n], np.c_[i, j + n, i + n]]; b = 2 * n
    else:
        for k in range(n):
            j = (k + 1) % n; m = c[k] + c[j]; m = np.r_[m / np.linalg.norm(m), 0]; V.append(np.array([[*c[k] * r, z0], [*c[j] * r, z0], [*c[j] * r, z1], [*c[k] * r, z1]])); N.append(np.tile(m, (4, 1))); F.append(np.array([[0, 1, 2], [0, 2, 3]]) + b); b += 4
    for z, s_, on in ((z0, -1, ends[0]), (z1, 1, ends[1])):
        if not on: continue
        V.append(np.c_[c * r, np.full(n, z)]); N.append(np.tile([0, 0, s_], (n, 1))); f = np.array([[0, k, k + 1] for k in range(1, n - 1)]); F.append((f if s_ > 0 else f[:, ::-1]) + b); b += n
    return np.vstack(V), np.vstack(N), np.vstack(F)
def box(x0, x1, y0, y1, z0, z1):
    V, N, F = [], [], []; c = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    for q, n in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))): F.append(np.array([[0, 1, 2], [0, 2, 3]]) + 4 * len(V)); V.append(c[list(q)]); N.append(np.tile(n, (4, 1)))
    return np.vstack(V), np.vstack(N).astype(float), np.vstack(F)
def pipe(pts, r, n=6):
    """A round bar or hose along a line of points."""
    P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T[0], [.3, .5, .81]); V, N = [], []
    for p, t in zip(P, T): u = u - t * (u @ t); u /= np.linalg.norm(u); w = np.cross(t, u); a = np.arange(n) * 2 * math.pi / n; d = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w; V.append(p + d * r); N.append(d)
    i = np.arange(n); j = (i + 1) % n; F = [np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]] + k * n for k in range(len(P) - 1)]
    return np.vstack(V), np.vstack(N), np.vstack(F)
def cat(*L):
    b = np.cumsum([0] + [len(v) for v, _, _ in L[:-1]]); return np.vstack([v for v, _, _ in L]), np.vstack([n for _, n, _ in L]), np.vstack([f + q for (_, _, f), q in zip(L, b)])
def moved(m, M): V, N, F = m; return V @ M[:3, :3].T + M[:3, 3], N @ M[:3, :3].T, F
def rot(axis, a):
    c, d = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -d], [0, d, c]], 'y': [[c, 0, d], [0, 1, 0], [-d, 0, c]], 'z': [[c, -d, 0], [d, c, 0], [0, 0, 1]]}[axis])
def M4(R=np.eye(3), t=(0, 0, 0)):
    m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t; return m

COLOR = {'cast_paint': (.74, .76, .77, 0, .55), 'machined': (.72, .73, .75, 1, .32), 'ground': (.80, .81, .83, 1, .16), 'rolled_steel': (.42, .43, .45, 1, .6), 'laminate_gelcoat': (.90, .91, .91, 0, .3),
         'laminate_bare': (.62, .66, .50, 0, .5), 'oiled': (.55, .50, .40, 1, .2), 'galvanised': (.62, .65, .67, 1, .5), 'rubber': (.05, .05, .055, 0, .8), 'cable': (.09, .09, .1, 0, .6), 'brass': (.78, .60, .30, 1, .35), 'foam': (.86, .79, .58, 0, .95), 'carbon': (.045, .047, .052, .2, .42), 'bond': (.33, .52, .50, 0, .45), 'weld': (.5, .5, .52, 1, .5)}
class Glb:
    """Named nodes, shared meshes, z up, metres. Geometry handed in is in millimetres."""
    def __init__(self): self.nodes, self.meshes, self.mats, self.views, self.acc, self.bin = [], [], [], [], [], bytearray(); self.mi, self.gi, self.tris, self.drawn = {}, {}, 0, 0; self.root = []; self.mt = []
    def _view(self, a, target, **kw):
        while len(self.bin) % 4: self.bin += b'\0'
        self.views.append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': a.nbytes, 'target': target}); self.bin += a.tobytes()
        self.acc.append({'bufferView': len(self.views) - 1, 'count': len(a), **kw}); return len(self.acc) - 1
    def mat(self, finish):
        if finish not in self.mi:
            r, g, b, m, ro = COLOR[finish]; self.mats.append({'name': finish, 'pbrMetallicRoughness': {'baseColorFactor': [r, g, b, 1], 'metallicFactor': m, 'roughnessFactor': ro}, 'doubleSided': True}); self.mi[finish] = len(self.mats) - 1
        return self.mi[finish]
    def geo(self, key, vnf, finish):
        if key not in self.gi:
            V, N, F = vnf; v = (V / 1000).astype('<f4'); f = F.astype('<u2' if len(V) < 65536 else '<u4')
            p = self._view(v, 34962, componentType=5126, type='VEC3', min=v.min(0).tolist(), max=v.max(0).tolist()); n = self._view(N.astype('<f4'), 34962, componentType=5126, type='VEC3')
            i = self._view(f.reshape(-1), 34963, componentType=5123 if f.dtype.itemsize == 2 else 5125, type='SCALAR')
            self.meshes.append({'name': key, 'primitives': [{'attributes': {'POSITION': p, 'NORMAL': n}, 'indices': i, 'material': self.mat(finish)}]}); self.gi[key] = len(self.meshes) - 1; self.mt.append(len(F)); self.tris += len(F)
        return self.gi[key]
    def node(self, name, parent=None, mesh=None, m=None, extras=None):
        n = {'name': name}
        if mesh is not None: n['mesh'] = mesh; self.drawn += self.mt[mesh]
        if m is not None:
            q = np.array(m, float); q[:3, 3] /= 1000
            if not np.allclose(q, np.eye(4)): n['matrix'] = [round(float(v), 7) for v in q.T.reshape(-1)]
        if extras: n['extras'] = extras
        self.nodes.append(n); i = len(self.nodes) - 1
        (self.root if parent is None else self.nodes[parent].setdefault('children', [])).append(i); return i
    def save(self, path, extras):
        while len(self.bin) % 4: self.bin += b'\0'
        j = {'asset': {'version': '2.0', 'generator': 'cad/rotor/build.py', 'extras': extras}, 'scene': 0, 'scenes': [{'nodes': self.root}], 'nodes': self.nodes, 'meshes': self.meshes, 'materials': self.mats, 'accessors': self.acc, 'bufferViews': self.views, 'buffers': [{'byteLength': len(self.bin)}]}
        b = json.dumps(j, separators=(',', ':')).encode(); b += b' ' * (-len(b) % 4)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(b) + len(self.bin)) + struct.pack('<I4s', len(b), b'JSON') + b + struct.pack('<I4s', len(self.bin), b'BIN\0') + self.bin)
