"""Before Blender: turn the solids of the machine into what the picture needs. Runs in the cad environment, because the cuts are real cuts by manifold3d.

    python machine/look/prep.py hero                       # one view of views.py: reads build/machine/*.npz, writes build/look/hero.npz

Every unique solid gets a frame of its own (z along the axis of a round part, else along its longest side) so that the materials find turned rings,
milled arcs, fibres and tape without any uv map. Hoses and cables get coordinates along their length. A section is cut through each piece that the
plane meets; the new faces are marked, so that they can wear a clean machined face.
"""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))

AXES = [np.eye(3)[[1, 2, 0]], np.eye(3)[[2, 0, 1]], np.eye(3)]      # rows: new x, y, z; the last row is the old x, y, z axis
ALONG = ('hose_black', 'hose_braided', 'cable_black', 'cable_grey', 'cable_orange', 'cable_blue', 'cable_red', 'cable_earth', 'rope')
EDGE = {'cast': (4, 9), 'plate': (.6, 2.2), 'fine': (.3, 1.2), 'soft': (1.2, 5)}      # mm, least and most


def shape(V, F):
    """areas, normals and centres of the triangles"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n, axis=1) + 1e-12; return l / 2, n / l[:, None], (a + b + c) / 3


def frame(V, F, mat):
    """(3x3 rows, origin, round?) of the part's own frame, from its shape: a turned part has no normal that leans round its axis"""
    lo, hi = V.min(0), V.max(0); mid, ext = (lo + hi) / 2, hi - lo; w, n, c = shape(V, F)
    if mat == 'lamination': return AXES[2], mid * [0, 0, 1], False          # its sheets lie across the builder's z
    best = (9, None, None)
    for R in AXES:
        for o in (np.zeros(3), mid):
            d = c - o; t = np.cross(R[2], d); r = np.linalg.norm(t, axis=1); k = r > 1e-6; s = (w[k] * np.abs((n[k] * t[k]).sum(1)) / r[k]).sum() / w.sum()
            if s < best[0] - 1e-3: best = (s, R, o)
    if best[0] < .13: R, o = best[1], best[2]; return R, o * (1 - np.abs(R[2])) + mid * np.abs(R[2]), True
    k = np.argsort(ext); R = np.eye(3)[k]; R[0] *= np.sign(np.linalg.det(R)); return R, mid, False


def along(V, F):
    """for a hose: metres along it and turn 0..1 round it for every vertex, found on the mesh itself by walking the surface from one end"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra, connected_components
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); l = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 1e-9; g = coo_matrix((l, (e[:, 0], e[:, 1])), (len(V), len(V))).tocsr(); out = np.zeros((len(V), 3), np.float32); k, lab = connected_components(g, False)
    for j in range(k):
        i = np.where(lab == j)[0]
        if len(i) < 12: continue
        h = g[i][:, i]; p = V[i]; far = int(np.argmax(dijkstra(h, False, 0))); s = dijkstra(h, False, far); r = np.sqrt(np.median(((p[:, None] - p[None, :1]) ** 2).sum(-1).min(1)) + 1) if 0 else 0
        o = np.argsort(s); q = max(8, min(64, len(i) // 6)); cs = np.cumsum(np.r_[np.zeros((1, 3)), p[o]], 0); m = np.arange(len(i)); a, b = np.clip(m - q // 2, 0, len(i)), np.clip(m + q // 2, 0, len(i)); mid = (cs[b] - cs[a]) / (b - a)[:, None]; d = np.gradient(mid, axis=0); d = np.array([np.convolve(d[:, x], np.ones(q) / q, 'same') for x in range(3)]).T; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        u = np.where(np.abs(d[:, 2:]) < .85, [[0, 0, 1.]], [[1., 0, 0]]); x = np.cross(u, d); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9; y = np.cross(d, x); v = p[o] - mid; out[i[o], 0] = s[o]; out[i[o], 1] = np.arctan2((v * y).sum(1), (v * x).sum(1)) / 2 / np.pi % 1
    return out


def edge_radius(ext, mat):
    """what a file, a mould or a rolling mill leaves on an edge of a part this size, in mm"""
    k = 'cast' if mat.startswith('cast') else 'soft' if mat in ('rubber', 'gelcoat', 'laminate', 'insulation', 'wood', 'rock', 'grease') else 'fine' if mat in ('ground', 'magnet', 'busbar_red', 'copper', 'lamination', 'label_white', 'label_yellow', 'data_plate') else 'plate'; lo, hi = EDGE[k]; e = np.sort(ext); return float(np.clip(.035 * e[1], lo, hi) if e[0] > 2 * lo else e[0] * .3)


STAIN = dict(x=(-6., 10.4), z=(-.9, 10.7), mm=5)      # the map of the runs on the cover, metres in the nacelle frame
RUNS = [('.*louvre_drip_sill', 12, .85, (6, 20), (.5, 2.0), (.35, .95)), ('ring_joint_rubber', 60, .10, (3, 10), (.3, 1.2), (.10, .40)), ('(split|middle)_joint_rubber', 28, .34, (3, 13), (.35, 1.8), (.12, .62)), ('.*(edge|panel|joint|louvre|window|door|flange)_(hinge_)?(screw|bolt)', 0, .45, (3, 8), (.15, .9), (.12, .50)), ('((?!roof_|lamp_)[a-z_]*lamp[a-z_]*|eye_rail_post|rail_post|mast_foot|deck_leg_boot|obstruction_light_base|window_frame|hatch_hinge|door_hinge|cable_entry.*|riser.*|boot.*)', 60, .7, (8, 26), (.5, 1.9), (.25, .70))]          # what sheds dirt: which parts, one source every so many mm (0: one a piece), how many of them show, width mm, length m, strength
def stains():
    """grey runs below everything that sheds water on the cover: red = right side, green = left side, blue = rear wall. The shapes come from the parts themselves, so a run always hangs from a real joint, screw or sill"""
    import re, layout as L
    d = np.load(ROOT / 'build/machine/cover.npz'); iv = np.linalg.inv(L.F.NAC); g = np.random.default_rng(7); px = STAIN['mm'] / 1000; (x0, x1), (z0, z1) = STAIN['x'], STAIN['z']; W, H = int((x1 - x0) / px), int((z1 - z0) / px); I = np.zeros((3, H, W), np.float32); n = 0
    for j, name in enumerate(map(str, d['names'])):
        rule = next((r for r in RUNS if re.fullmatch(r[0], name)), None)
        if not rule: continue
        v = d['V'][d['voff'][j]:d['voff'][j + 1]].astype(float); f = d['F'][d['foff'][j]:d['foff'][j + 1]]; _, step, show, wid, length, force = rule
        for M in iv @ d['AT'][d['aoff'][j]:d['aoff'][j + 1]]:
            p = (v @ M[:3, :3].T + M[:3, 3]) / 1000
            if not step: q = p.mean(0)[None]
            else: a, _, c = shape(p, f); k = min(6000, int(np.linalg.norm(np.ptp(p, axis=0)) * 1000 / step) * 2 + 1); i = g.choice(len(f), k, p=a / a.sum()); u = np.sort(g.random((k, 2)), axis=1); q = p[f[i, 0]] * u[:, :1] + p[f[i, 1]] * (u[:, 1:] - u[:, :1]) + p[f[i, 2]] * (1 - u[:, 1:])
            for x, y, z in q[g.random(len(q)) < show]:
                rear = x > 9.7; ch = 2 if rear else 0 if y < 0 else 1; u = ((y if rear else x) - x0) / px; w = g.uniform(*wid) / 1000 / px; l = length[0] + (length[1] - length[0]) * g.random() ** 2.2; b = int((z - z0) / px); m = int(l / px); lo, hi = max(0, int(u - 3 * w - 2)), min(W, int(u + 3 * w + 3)); a0 = max(0, b - m)
                if b <= 1 or b > H or hi - lo < 1: continue
                r = np.arange(a0, b); s_ = (b - r) / m; sway = np.cumsum(g.normal(0, .035, len(r)))[::-1]; I[ch, a0:b, lo:hi] += (g.uniform(*force) * (1 - s_) ** 1.5 * np.minimum(1, (b - r) * .5) * (.75 + .5 * np.interp(r, np.arange(a0, b + 40, 40), g.random(len(np.arange(a0, b + 40, 40))))))[:, None] * np.exp(-((np.arange(lo, hi)[None] - u - sway[:, None]) / max(w, .7)) ** 2); n += 1
    print(f'{n} runs drawn on the cover', flush=True); return ((1 - np.exp(-1.25 * I)) * 255).astype(np.uint8).transpose(1, 2, 0)


class Pack:
    """collects meshes (mm in, metres out) and their places, and writes one file that Blender reads in seconds"""
    def __init__(s): s.v, s.f, s.cut, s.hose, s.mesh, s.inst, s.m4, s.names, s.mats, s.subs = [], [], [], [], [], [], [], [], [], []
    def _id(s, l, x):
        if x not in l: l.append(x)
        return l.index(x)
    def add(s, V, F, mat, M, name, sub, cut=None, base=None, home=None):
        """M: (n, 4, 4) places in mm. cut: which triangles are new faces of a section. base: the frame of the whole part, when this is a cut piece of it"""
        V = np.asarray(V, float); F = np.asarray(F, np.int32)
        if not len(F): return
        R, o, rnd = base or frame(V, F, mat); W = (V - o) @ R.T; ext = np.ptp(W, axis=0); B = np.eye(4); B[:3, :3] = R.T; B[:3, 3] = o; M = np.asarray(M, float).reshape(-1, 4, 4) @ B; M[:, :3, 3] /= 1000
        i = len(s.mesh); s.mesh.append((len(V), len(F), s._id(s.mats, mat), rnd, edge_radius(ext, mat) / 1000, np.linalg.norm(ext) / 1000, 2 if home is not None else int(mat in ALONG))); s.v.append((W / 1000).astype(np.float32)); s.f.append(F); s.cut.append(np.zeros(len(F), np.uint8) if cut is None else cut.astype(np.uint8))
        if home is not None: s.hose.append((V @ home[:3, :3].T / 1000 + home[:3, 3] / 1000).astype(np.float32))
        elif mat in ALONG: s.hose.append(along(W / 1000, F))
        k, u = s._id(s.names, name), s._id(s.subs, sub); s.inst += [(i, k, u)] * len(M); s.m4.append(M)
    def save(s, path, **info):
        path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True); c = lambda l, d, sh: np.concatenate(l) if l else np.zeros(sh, d)
        np.savez(path, v=c(s.v, np.float32, (0, 3)), f=c(s.f, np.int32, (0, 3)), cut=c(s.cut, np.uint8, 0), hose=c(s.hose, np.float32, (0, 3)), stain=info.pop('stain', None) if info.get('stain') is not None else np.zeros((0, 0, 3), np.uint8), mesh=np.array(s.mesh, float), inst=np.array(s.inst, np.int32), m4=c(s.m4, float, (0, 4, 4)), info=json.dumps(dict(mats=s.mats, names=s.names, subs=s.subs, **info))); return path


# ================================================================== the machine
class Cutter:
    """a convex tool that takes a bite out of the machine: planes (normal, distance) in mm, world frame. Inside is where every n.x < d"""
    def __init__(s, planes, corners, frame, keep=(), subs=None, whole=()):
        from kit import hull, mv
        s.solid = mv(hull(*corners), frame); R, t = frame[:3, :3], frame[:3, 3]; s.n = np.array([R @ np.array(n, float) for n, _ in planes]); s.d = np.array([d for _, d in planes]) + s.n @ t; s.keep, s.subs, s.whole = keep, subs, whole


def place(L, name):
    """a frame of layout.py by name; PITCH0 to PITCH2 and BLADE0 to BLADE2 too"""
    return L.F.HUB @ getattr(L, name[:-1])(int(name[-1])) if name[-1].isdigit() else getattr(L.F, name)


def cutter(c, L):
    """from the words of views.py. half: everything on one side of a plane. box: a block. wedge: a sector round z"""
    from kit import RZ
    M = place(L, c['frame']); big = 4e5; k = c['kind']; w = dict(keep=tuple(c.get('keep', ())), subs=c.get('subs'))
    if k == 'half':
        i, side, at = 'xyz'.index(c['axis']), c.get('side', 1), c.get('at', 0); lo, hi = [-big] * 3, [big] * 3; (lo if side > 0 else hi)[i] = at; box = (lo, hi)
    if k == 'box': box = c['lo'], c['hi']
    if k in ('half', 'box'):
        lo, hi = box; P = [(np.eye(3)[i] * s, (hi if s > 0 else lo)[i] * s) for i in range(3) for s in (1, -1)]; return Cutter(P, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], M, **w)
    a, b = [math.radians(q) for q in c['deg']]; r, (z0, z1) = c.get('r', big), c.get('z', (-big, big)); n = lambda q, s: np.array([math.sin(q), -math.cos(q), 0]) * s; m = (a + b) / 2; rr = r / math.cos((b - a) / 2); P = [(n(a, 1), 0), (n(b, -1), 0), ((0, 0, 1), z1), ((0, 0, -1), -z0), ((math.cos(m), math.sin(m), 0), r)]
    return Cutter(P, [(q * math.cos(t), q * math.sin(t), z) for z in (z0, z1) for q, t in ((0, 0), (rr, a), (rr, b))], M, **w)


def sort_out(V, M, cs):
    """the quick look, by the ball round each piece: 1 gone, 0 far from every cutter, 2 look closer"""
    o = (V.min(0) + V.max(0)) / 2; r = np.linalg.norm(V - o, axis=1).max(); p = M[:, :3, :3] @ o + M[:, :3, 3]; out = np.zeros(len(M), int)
    for c in cs: s = p @ c.n.T - c.d; near = (s < r).all(1); out = np.where((s < -r).all(1) | (out == 1), 1, np.where(near, 2, out))
    return out


def saw(V, F, M, cs, whole=False):
    """one piece at its place M against the cutters: None (gone), False (untouched) or (vertices, triangles, new faces) in world mm. whole: a bolt or a roller is never sawn, it stays if most of it does"""
    from manifold3d import Manifold, Mesh
    W = V @ M[:3, :3].T + M[:3, 3]; hit = []
    for c in cs:
        s = W @ c.n.T - c.d
        if (s.min(0) >= -1e-3).any(): continue
        if (s.max(0) <= 1e-3).all(): return None
        if whole:
            if -(W.mean(0) @ c.n.T - c.d).max() > .2 * np.ptp(W, axis=0).max(): return None
            continue
        hit.append(c)
    if not hit: return False
    o = W.mean(0); body = Manifold(Mesh(vert_properties=np.asarray(W - o, np.float32), tri_verts=np.asarray(F, np.uint32)))
    for c in hit: body = body - c.solid.translate(tuple(-o))
    if body.is_empty() or body.num_tri() == 0: return None
    q = body.to_mesh(); v, f = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(np.int32); w, n, ctr = shape(v, f); new = np.zeros(len(f), bool)
    for c in hit:
        for a, d in zip(c.n, c.d): new |= ((np.abs((v[f] + o) @ a - d) < .05).all(1)) & (np.abs(n @ a) > .999)
    return v + o, f, new


def match(rules, sub, name, mat, group):
    """is this part named by a list of rules like 'tower', 'hub:spinner.*', 'mat:lamp', 'group:cover_top'"""
    import re
    for r in rules or ():
        a, _, b = r.partition(':')
        if (a == 'mat' and re.fullmatch(b, mat)) or (a == 'group' and re.fullmatch(b, group)) or (a == sub and (not b or re.fullmatch(b, name))) or (a == 'any' and re.fullmatch(b, name)): return r
    return None


SHAPES = ('base', 'cam', 'subs', 'drop', 'only', 'move', 'stack', 'also', 'also_drop', 'cuts', 'least', 'spin', 'float', 'apart', 'level')
def stamp(view, k=None):
    """changes when the machine, the cuts or this file change, not when only the light or the camera does"""
    import hashlib, views, layout as L
    k = k or views.get(view); h = hashlib.sha256(repr([(q, k.get(q)) for q in SHAPES]).encode() + pathlib.Path(__file__).read_bytes() + repr((views.SWAP, views.HUES)).encode())
    for n in k.get('subs', L.CREW):
        f = ROOT / f'build/machine/{n}.npz'; h.update(n.encode() + (bytes(str(np.load(f)['stamp']), 'ascii') if f.exists() else b'-'))
    return h.hexdigest()[:16]
def fresh(view):
    f = ROOT / f'build/look/{view}.npz'; z = np.load(f) if f.exists() else {}; return 'info' in z and json.loads(str(z['info'])).get('stamp') == stamp(view)


def build(view, **more):
    import layout as L, views, time
    from kit import T, RX, RY, RZ
    piled = {}; t0 = time.time(); k = {**views.get(view), **more}; base = np.linalg.inv(place(L, k.get('base', 'NAC'))); cs = [cutter(c, L) for c in k.get('cuts', ())]; P = Pack(); have = [n for n in k.get('subs', L.CREW) if (ROOT / f'build/machine/{n}.npz').exists()]; gone = sawn = small = 0
    for n in have:
        d = np.load(ROOT / f'build/machine/{n}.npz'); V, F, AT, vo, fo, ao = [d[q] for q in ('V', 'F', 'AT', 'voff', 'foff', 'aoff')]; ex = np.array(L.EXPLODE[n] if k.get('float') else (0, 0, 0), float) * 1000
        for j, (name, mat, group) in enumerate(zip(map(str, d['names']), map(str, d['mats']), map(str, d['groups']))):
            if match(k.get('drop'), n, name, mat, group): continue
            if k.get('only') and not match(k['only'], n, name, mat, group): continue
            v, f, M = V[vo[j]:vo[j + 1]].astype(float), F[fo[j]:fo[j + 1]], AT[ao[j]:ao[j + 1]]; size = np.linalg.norm(np.ptp(v, axis=0))
            if size < k.get('least', 0): small += len(M); continue
            hue = views.swap(n, name, mat); turn = L.F.SHAFT @ RX(k['spin']) @ np.linalg.inv(L.F.SHAFT) if k.get('spin') and n in ('hub', 'blade', 'gen_rotor') else np.eye(4)
            for r, by in k.get('apart', ()):          # pulled apart: the first rule that names the part says how far, metres
                if match([r], n, name, mat, group): ex = np.array(by, float) * 1000; break
            if n in k.get('level', ()): s_ = L.F.NAC @ T(0, 0, L.SHAFT_Z); turn = s_ @ RY(-L.TILT) @ np.linalg.inv(s_) @ turn          # the shaft line laid level
            to = base @ T(*ex) @ turn
            for r, by, *room in k.get('move', ()):          # lifted off: which part, how far (metres), and if a room is given (lo, hi, NAC) only the pieces that stand in it
                if not match([r], n, name, mat, group): continue
                iv = np.linalg.inv(L.F.NAC); o = (v.min(0) + v.max(0)) / 2; c = ((iv @ M)[:, :3, :3] @ o + (iv @ M)[:, :3, 3]) / 1000; there = ((c > room[0]) & (c < room[1])).all(1) if room else np.ones(len(M), bool); M = M.copy(); M[there, :3, 3] += 1000 * np.array(by)
            for r, lo, hi, at, step in k.get('stack', ()):          # plates taken up and laid on a pile: which part, from which room (metres, NAC), where the pile stands, how high each one is
                if not match([r], n, name, mat, group): continue
                iv = np.linalg.inv(L.F.NAC); o = (v.min(0) + v.max(0)) / 2; c = ((iv @ M)[:, :3, :3] @ o + (iv @ M)[:, :3, 3]) / 1000; there = np.where(((c > lo) & (c < hi)).all(1))[0]; M = M.copy()
                for i in there:
                    if at is not None: h = piled.get(at, 0); piled[at] = h + 1; rot = np.random.default_rng(h).normal(0, 1.1); M[i] = L.F.NAC @ T(*[1000 * (a + b * h) for a, b in zip(at, step)]) @ RZ(rot) @ T(*(-c[i] * 1000)) @ iv @ M[i]
                if at is None: M = np.delete(M, there, 0)
            if not len(M): continue
            mine = [c for c in cs if not c.subs or n in c.subs]; never = any(match(c.keep, n, name, mat, group) for c in mine)
            if not mine:
                W = [to @ M]
                for subs, at, turn_ in k.get('also', ()):          # the next machine on the line: the same solids once more, further down the hall
                    if n in subs and size > 260 and not match(k.get('also_drop'), n, name, mat, group): W.append(base @ L.F.NAC @ T(*[1000 * q for q in at]) @ RZ(turn_) @ np.linalg.inv(L.F.NAC) @ AT[ao[j]:ao[j + 1]])
                P.add(v, f, hue, np.concatenate(W), name, n, home=np.linalg.inv(L.F.NAC) @ AT[ao[j]] if n == 'cover' and mat == 'gelcoat' else None); continue
            whole = []; fr = frame(v, f, hue)
            for m, q in zip(M, sort_out(v, M, mine)):
                r = None if q == 1 else False if q == 0 else saw(v, f, m, mine, never)
                if r is None: gone += 1
                elif r is False: whole.append(m)
                else:
                    sawn += 1; iv = np.linalg.inv(m); w = r[0] @ iv[:3, :3].T + iv[:3, 3]; P.add(w, r[1], hue, to @ m, name, n, r[2], fr, np.linalg.inv(L.F.NAC) @ m if n == 'cover' and mat == 'gelcoat' else None)
            if whole: P.add(v, f, hue, to @ np.array(whole), name, n, base=fr)
    fm = base @ place(L, k.get('cam', k.get('base', 'NAC'))); fm = fm.copy(); fm[:3, 3] /= 1000; p = P.save(ROOT / f'build/look/{view}.npz', view=view, cam=fm.tolist(), base=k.get('base', 'NAC'), stamp=stamp(view, k), datum=float(-base[2, 3] / 1000), stain=stains() if 'cover' in have and k.get('set') == 'hall' else None)
    print(f'{view}: {len(P.inst):,} pieces of {len(P.mesh):,} solids from {len(have)} subsystems, {sum(map(len, P.f)):,} triangles; {sawn} sawn, {gone} taken away, {small} too small to see; {time.time() - t0:.0f} s, {p.stat().st_size / 1e6:.0f} MB', flush=True); return p


import math
if __name__ == '__main__':
    import subprocess, layout
    names = [v for v in sys.argv[1:] if v != '--if-old']; gone = [n for n in layout.CREW if (HERE.parent / f'parts/{n}.py').exists() and not (ROOT / f'build/machine/{n}.npz').exists()]
    if gone: subprocess.run([sys.executable, str(HERE.parent / 'assemble.py'), *gone, '--no-check'], check=True)          # the queue passes a turn on to children, so this does not wait for itself
    for v in names:
        if '--if-old' in sys.argv and fresh(v): print(v, 'is packed already', flush=True)
        else: build(v)
