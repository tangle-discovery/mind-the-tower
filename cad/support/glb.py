"""A small glTF binary writer and mesh kit: metres, z up, one named node per part, repeated parts share one mesh.
Only numpy. Normals are split at every real edge so turned and rolled parts stay crisp."""
import json, math, struct
import numpy as np

FINISH = {  # base colour, metallic, roughness: a fallback, the page replaces these by finish name
 'cast_paint': ((.55, .57, .58), 0, .6), 'machined': ((.72, .73, .74), 1, .32), 'ground': ((.8, .81, .82), 1, .18), 'rolled_steel': ((.36, .36, .37), .85, .55),
 'galvanised': ((.62, .65, .67), .8, .5), 'weld': ((.42, .40, .38), .9, .45), 'rubber': ((.05, .05, .055), 0, .9), 'cable': ((.09, .09, .1), 0, .7),
 'paint_marine': ((.83, .84, .82), 0, .45), 'concrete': ((.42, .40, .37), 0, .95), 'oiled': ((.25, .24, .23), .9, .25), 'brass': ((.75, .6, .3), 1, .3)}

class Mesh:
    def __init__(s): s.p, s.n, s.i, s.c = [], [], [], 0
    def add(s, P, N, I):
        P = np.asarray(P, float).reshape(-1, 3); s.p.append(P); s.n.append(np.asarray(N, float).reshape(-1, 3)); s.i.append(np.asarray(I, int).reshape(-1, 3) + s.c); s.c += len(P); return s
    def poly(s, P):  # flat convex polygon, counter clockwise seen from outside
        P = np.asarray(P, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-14: n = np.cross(P[2] - P[0], P[3] - P[0])
        n = n / np.linalg.norm(n); k = len(P); return s.add(P, np.tile(n, (k, 1)), [(0, j, j + 1) for j in range(1, k - 1)])
    def tris(s): return sum(len(x) for x in s.i)
    def join(s, o, M=None):
        for P, N, I, off in zip(o.p, o.n, o.i, np.cumsum([0] + [len(q) for q in o.p[:-1]]) if o.p else []):
            if M is not None: P = P @ M[:3, :3].T + M[:3, 3]; N = N @ M[:3, :3].T
            s.p.append(P); s.n.append(N); s.i.append(I - off + s.c); s.c += len(P)
        return s
    def arrays(s): return np.vstack(s.p).astype('f4'), np.vstack(s.n).astype('f4'), np.vstack(s.i).astype('u4').ravel()

def lathe(prof, seg=48, a0=0.0, a1=2 * math.pi, closed=True, caps=True, m=None):
    """Revolve a (r, z) outline about z. Outline runs counter clockwise in the r-z plane, so normals point out."""
    m = m or Mesh(); full = abs(a1 - a0 - 2 * math.pi) < 1e-9; A = np.linspace(a0, a1, seg + 1); c, s = np.cos(A), np.sin(A)
    q = list(prof) + ([prof[0]] if closed else [])
    for (r0, z0), (r1, z1) in zip(q[:-1], q[1:]):
        L = math.hypot(r1 - r0, z1 - z0)
        if L < 1e-9 or (r0 < 1e-9 and r1 < 1e-9): continue
        nr, nz = (z1 - z0) / L, -(r1 - r0) / L
        P = np.concatenate([np.stack([r0 * c, r0 * s, np.full_like(c, z0)], 1), np.stack([r1 * c, r1 * s, np.full_like(c, z1)], 1)])
        N = np.tile(np.stack([nr * c, nr * s, np.full_like(c, nz)], 1), (2, 1)); k = seg + 1; j = np.arange(seg)
        T = []
        if r0 > 1e-9: T.append(np.stack([j, j + 1, j + k], 1))
        if r1 > 1e-9: T.append(np.stack([j + 1, j + 1 + k, j + k], 1))
        m.add(P, N, np.concatenate(T))
    if not full and caps and closed:
        for ang, flip in ((a0, False), (a1, True)):
            P = [(r * math.cos(ang), r * math.sin(ang), z) for r, z in prof]; m.poly(P if flip else P[::-1]) if len(P) <= 4 else fan(m, P, flip)
    return m
def fan(m, P, flip):  # L shaped caps: ear clip in the r-z plane is not needed, split at the known corner
    for t in earclip([(math.hypot(p[0], p[1]), p[2]) for p in P]): Q = [P[j] for j in t]; m.poly(Q if flip else Q[::-1])
def earclip(pts):
    idx = list(range(len(pts))); out = []
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) < 0: idx.reverse()
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = pts[i], pts[j], pts[l]
            if cr(a, b, c) <= 1e-12: continue
            if any(cr(a, b, pts[q]) >= 0 and cr(b, c, pts[q]) >= 0 and cr(c, a, pts[q]) >= 0 for q in idx if q not in (i, j, l)): continue
            out.append((i, j, l)); idx.pop(k); break
        else: break
    return out + [tuple(idx)]
def box(dx, dy, dz, at=(0, 0, 0), R=None, m=None):
    m = m or Mesh(); x, y, z = dx / 2, dy / 2, dz / 2; R = np.eye(3) if R is None else np.asarray(R); at = np.asarray(at, float)
    V = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]) @ R.T + at
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): m.poly(V[list(f)])
    return m
def tube(path, r, n=8, m=None, caps=True):
    m = m or Mesh(); P = np.asarray(path, float); T = np.gradient(P, axis=0) if len(P) > 2 else np.repeat((P[1] - P[0])[None], 2, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); rings, nor = [], []; A = np.linspace(0, 2 * math.pi, n + 1); r = np.broadcast_to(r, (len(P),))
    for p, t, rr in zip(P, T, r):
        u = u - t * (u @ t); u /= np.linalg.norm(u); v = np.cross(t, u); d = np.outer(np.cos(A), u) + np.outer(np.sin(A), v); rings.append(p + rr * d); nor.append(d)
    k = n + 1; I = [t for a in range(len(P) - 1) for j in range(n) for t in ((a * k + j, a * k + j + 1, (a + 1) * k + j), (a * k + j + 1, (a + 1) * k + j + 1, (a + 1) * k + j))]
    m.add(np.vstack(rings), np.vstack(nor), I)
    if caps: m.poly(rings[0][:-1][::-1]); m.poly(rings[-1][:-1])
    return m
def prism(outline, z0, z1, m=None):
    m = m or Mesh(); o = [tuple(p) for p in outline]; k = len(o)
    for i in range(k): a, b = o[i], o[(i + 1) % k]; m.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
    for t in earclip(o): m.poly([(*o[j], z1) for j in t]); m.poly([(*o[j], z0) for j in t[::-1]])
    return m
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([(c, -s, 0), (s, c, 0), (0, 0, 1.0)])
def quat(R):
    R = np.asarray(R); t = np.trace(R)
    if t > 0: w = math.sqrt(1 + t) / 2; q = ((R[2, 1] - R[1, 2]) / 4 / w, (R[0, 2] - R[2, 0]) / 4 / w, (R[1, 0] - R[0, 1]) / 4 / w, w)
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; x = math.sqrt(1 + R[i, i] - R[j, j] - R[k, k]) / 2; q = [0, 0, 0, (R[k, j] - R[j, k]) / 4 / x]; q[i] = x; q[j] = (R[j, i] + R[i, j]) / 4 / x; q[k] = (R[k, i] + R[i, k]) / 4 / x
    return [float(v) for v in q]

class Scene:
    def __init__(s, extras): s.nodes, s.meshes, s.mats, s.extras, s.stats = [], [], {}, extras, []
    def mesh(s, m, finish): s.meshes.append((m, finish)); return len(s.meshes) - 1
    def add(s, name, m, finish, material='S355', process='', at=None, R=None, parent=None, **ex):
        mi = m if isinstance(m, int) else s.mesh(m, finish); n = dict(name=name, mesh=mi, extras=dict(material=material, process=process, finish=finish, **ex))
        if at is not None: n['translation'] = [float(v) for v in at]
        if R is not None: n['rotation'] = quat(R)
        s.nodes.append((n, parent)); return len(s.nodes) - 1
    def group(s, name, parent=None, **ex): s.nodes.append((dict(name=name, extras=ex), parent)); return len(s.nodes) - 1
    def many(s, name, m, finish, places, parent=None, material='S355', process='', **ex):
        g = s.group(name, parent, count=len(places), material=material, process=process, finish=finish, instanced=True, **ex); mi = s.mesh(m, finish)
        for k, (at, R) in enumerate(places): s.add(f'{name}.{k:03d}', mi, finish, material, process, at, R, g)
        return g
    def write(s, path):
        blob, views, acc, meshes, mats = b'', [], [], [], []
        def put(a, target, typ, comp, mm=False):
            nonlocal blob
            views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4)
            d = dict(bufferView=len(views) - 1, componentType=comp, count=a.size if typ == 'SCALAR' else len(a), type=typ)
            if mm: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
            acc.append(d); return len(acc) - 1
        fin = {}
        for m, f in s.meshes:
            if f not in fin: c, me, ro = FINISH[f]; fin[f] = len(mats); mats.append(dict(name=f, doubleSided=f in ('rolled_steel', 'paint_marine'), pbrMetallicRoughness=dict(baseColorFactor=[*c, 1], metallicFactor=me, roughnessFactor=ro)))
            P, N, I = m.arrays(); I = I.astype('u2') if len(P) < 65536 else I
            meshes.append(dict(primitives=[dict(attributes=dict(POSITION=put(P, 34962, 'VEC3', 5126, True), NORMAL=put(np.round(N, 4), 34962, 'VEC3', 5126)), indices=put(I, 34963, 'SCALAR', 5123 if I.dtype == np.uint16 else 5125), material=fin[f])]))
        nodes = [dict(n) for n, _ in s.nodes]; roots = []
        for i, (_, p) in enumerate(s.nodes): (nodes[p].setdefault('children', []) if p is not None else roots).append(i)
        js = dict(asset=dict(version='2.0', generator='cad/support/build.py', extras=s.extras), scene=0, scenes=[dict(nodes=roots)], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
        j = json.dumps(js, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + blob)
        stored = sum(m.tris() for m, _ in s.meshes); drawn = sum(s.meshes[n['mesh']][0].tris() for n, _ in s.nodes if 'mesh' in n)
        return dict(stored_triangles=stored, drawn_triangles=drawn, nodes=len(nodes), meshes=len(meshes), bytes=28 + len(j) + len(blob))
