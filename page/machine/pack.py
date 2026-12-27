"""The machine for the browser: every solid of build/machine/*.npz found, thinned, looked at from all sides, quantised and packed into build/machine/machine.pack.
  python page/machine/pack.py                 all of it, about a minute            python page/machine/pack.py hub stator     only these (for a quick look)
  --fine 1.0: factor on the thinning error (smaller: more triangles)               --table: how the bytes are spent
Millimetres here, metres in the browser. What happens to a solid:
 1 the same body built at another place is found and kept once; it gets a frame of its own (z along the axis of a round part, else along its longest side), so that the surfaces need no uv map
 2 skins (paint, gelcoat, letters, stripes: thinner than SKIN mm) keep only their outer side
 3 thinning by the error one would see from where a visitor can stand, never by a ratio
 4 faces that lie against another part are put last: they are drawn only when something is cut or opened; pieces no ray from the sky reaches are marked
 5 masses are volumes times a density assumed from the name of the material"""
import argparse, ctypes, hashlib, json, os, pathlib, pickle, re, struct, subprocess, sys, time, zlib
import numpy as np; from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; SRC = ROOT / 'build' / 'machine'; TMP = pathlib.Path('/tmp/engine'); CACHE = TMP / 'cache'; sys.path.insert(0, str(ROOT / 'machine')); sys.path.insert(0, str(ROOT / 'machine' / 'look'))
SKIN = 2.6; AGAIN = 2; RAYS = 64; FAR = dict(foundation=4.5, vessel=5, tower=2.4, stator=1.2); JOBS = 2; CHUNKS = 8
ROTOR = r'^(main_shaft|shaft_|outer_ring|front_retainer|front_cover|rear_retainer|rear_cover|locking_disc|tone_ring|preload_ring|earth_contact|grease_rim_outer|front_labyrinth|hub_power_cable$|ring_thermometer)'
RHO = dict(cast=7100, copper=8900, brass=8500, bronze=8800, alu=2700, lamination=7600, magnet=7500, mica=2100, resin=1800, busbar=8900, porcelain=2400, silicone=1300, plastic=1200, rubber=1200, hose=1400, cable=3500, laminate=1950, carbon=1600, foam=80, balsa=150, adhesive=1200, gelcoat=1200, edge_tape=1200, grease=900, oil=870, rope=900, canvas=1200, wood=500, rock=2650, sand=1900, marine=1100, polycarbonate=1200, glass=2500, insulation=100, foil=2700, filter=300, label=1400, lamp=1200, screen=1500, marking=1500, antifouling=1500, primer=1500)     # kg/m3, assumed from the material's name; steel 7850 for the rest
def DENS(name, m): return 1500 if re.search(r'(topcoat|primer|_coat|_paint)', name) else next((v for k, v in RHO.items() if m.startswith(k)), 7850)
def mover(sub, name, at, F):
    """which moving frame a piece belongs to: 0 world, 1 nacelle, 2 rotor, 3 cages, 4 5 6 the three pitch axes"""
    n = len(at); m = np.full(n, 0 if sub in ('tower', 'foundation') else 7 if sub == 'vessel' else 1)
    if sub in ('hub', 'gen_rotor', 'blade'): m[:] = 2
    if sub == 'main_bearing':
        if re.search(ROTOR, name): m[:] = 2
        if re.search(r'^(cage_|tapered_roller|roller_numbers|grease_on_cage)', name): m[:] = 3
    if sub == 'blade' or (sub == 'hub' and re.search(r'(inner_ring|pitch_plate|pitch_gear|bearing_plate|hub_hatch_blade)', name)):
        p = (np.linalg.inv(F) @ at)[:, :3, 3]; m[:] = 4 + (np.round(np.degrees(np.arctan2(-p[:, 1], p[:, 2])) / 120).astype(int) % 3)
    return m
STEPS = json.loads((ROOT / 'page/teach/steps.json').read_text())['steps'] if (ROOT / 'page/teach/steps.json').exists() else []
def taken(sub, name, group, c, copy, F):
    """bit j is set for a piece that step j takes along. c: centres of the pieces, metres, world"""
    out = np.zeros(len(c), np.uint64); L = lambda x: x if isinstance(x, list) else [x]
    for j, s in enumerate(STEPS):
        hit = np.zeros(len(c), bool)
        for q in s['take']:
            if 'sub' in q and sub not in L(q['sub']) or 'match' in q and not re.search(q['match'], name) or 'not' in q and re.search(q['not'], name) or 'group' in q and group not in L(q['group']): continue
            h = np.ones(len(c), bool)
            if 'copy' in q: h &= np.isin(copy, L(q['copy']))
            p = c if q.get('in', 'WORLD') == 'WORLD' else (np.linalg.inv(F[q['in']]) @ np.c_[c * 1000, np.ones(len(c))].T).T[:, :3] / 1000
            for a, i in (('x', 0), ('y', 1), ('z', 2)):
                if a in q: h &= (p[:, i] >= q[a][0]) & (p[:, i] <= q[a][1])
            hit |= h
        out |= hit.astype(np.uint64) << np.uint64(j)
    return out
def lib():
    so = TMP / f'geo_{int((HERE / "geo.c").stat().st_mtime)}.so'
    if not so.exists(): t = so.with_suffix(f'.{os.getpid()}'); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', str(t), str(HERE / 'geo.c'), '-lm'], check=True); t.rename(so)
    L = ctypes.CDLL(str(so)); L.scene.restype = ctypes.c_void_p; return L
def coder():
    f = HERE / 'coder.c'; so = TMP / f'coder_{int(f.stat().st_mtime)}.so'
    if not so.exists(): t = so.with_suffix(f'.{os.getpid()}'); subprocess.run(['gcc', '-O2', '-ffp-contract=off', '-shared', '-fPIC', '-o', str(t), str(f), '-lm'], check=True); t.rename(so)
    L = ctypes.CDLL(str(so)); L.pack_solids.restype = L.pack_table.restype = ctypes.c_int64; return L
def table(C, rows, cols):
    """whole numbers >= 0, a row each"""
    a = np.ascontiguousarray(np.array(rows, np.int64).reshape(-1, cols)); assert a.min(initial=0) >= 0 and a.max(initial=0) < 2 ** 31, 'number out of range'; a = a.astype(np.uint32); o = ctypes.c_void_p(); n = C.pack_table(len(a), cols, ptr(a), ctypes.byref(o)); b = ctypes.string_at(o, n); C.give_back(o); return b
def ptr(a): return a.ctypes.data_as(ctypes.c_void_p)
def thin_(meshes, err, lock):
    """[(V, F)] thinned by err[k] mm, in JOBS processes"""
    order = np.argsort([-len(f) for _, f in meshes]); parts = [order[j::JOBS] for j in range(JOBS)]; run = []; out = [None] * len(meshes)
    for j, ks in enumerate(parts):
        a, b = TMP / f'thin{os.getpid()}_{j}.in', TMP / f'thin{os.getpid()}_{j}.out'
        with open(a, 'wb') as f:
            f.write(np.uint32(len(ks)).tobytes()); f.write(np.array([[len(meshes[k][0]), len(meshes[k][1])] for k in ks], np.uint32).tobytes()); f.write(np.array([err[k] for k in ks], np.float32).tobytes()); f.write(np.array([lock[k] for k in ks], np.uint32).tobytes())
            for k in ks: f.write(meshes[k][0].astype(np.float32).tobytes()); f.write(meshes[k][1].astype(np.uint32).tobytes())
        run.append((subprocess.Popen(['node', str(HERE / 'thin.mjs'), str(a), str(b)]), a, b, ks))
    for p, a, b, ks in run:
        assert p.wait() == 0; raw = np.fromfile(b, np.uint32); c = raw[:len(ks)]; o = len(ks)
        for k, n in zip(ks, c): out[k] = raw[o:o + 3 * n].reshape(-1, 3).astype(np.int64); o += 3 * n
        a.unlink(); b.unlink()
    return out
def same(cand, meshes, V, F):
    """is it one of these bodies at another place? (which, 4x4) or (None, None)"""
    c0 = V.mean(0); W = V - c0
    for q in cand:
        Q, G = meshes[q]['W'], meshes[q]['F']
        if not np.array_equal(G, F): continue
        qc = Q.mean(0); U, _, Vt = np.linalg.svd((Q - qc).T @ W); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T)); R = Vt.T @ D @ U.T
        if np.abs((Q - qc) @ R.T - W).max() < .06: B = np.eye(4); B[:3, :3] = R; B[:3, 3] = c0 - R @ qc; return q, B
    return None, None
def plain(at, V):
    """places with a stretch or a mirror in them become the nearest turn; a mirrored part is first reflected in the plane it is most even about"""
    D = np.linalg.det(at[:, :3, :3]); E = np.abs(at[:, :3, :3] @ at[:, :3, :3].transpose(0, 2, 1) - np.eye(3)).max((1, 2))
    if D.min() > .999 and E.max() < 1e-3: return at
    at = at.copy(); mid = (V.min(0) + V.max(0)) / 2; tr = cKDTree(V); best = (1e9, None)
    for j in range(3): W = V.copy(); W[:, j] = 2 * mid[j] - W[:, j]; best = min(best, (float(tr.query(W)[0].max()), j))
    M = np.eye(4); j = best[1]; M[j, j] = -1; M[j, 3] = 2 * mid[j]; at[D < 0] = at[D < 0] @ M; c = at[:, :3, :3] @ mid + at[:, :3, 3]; U, _, Vt = np.linalg.svd(at[:, :3, :3]); R = U @ Vt; at[:, :3, :3] = R; at[:, :3, 3] = c - R @ mid; return at
def read(n, layout, frame):
    """one subsystem: its bodies in frames of their own, its kinds, places, moving frames and steps"""
    f = SRC / f'{n}.npz'; st = f.stat(); key = (5, st.st_mtime_ns, st.st_size, zlib.crc32(json.dumps(STEPS).encode())); c = CACHE / f'{n}.pkl'
    if c.exists():
        r = pickle.loads(c.read_bytes())
        if r['key'] == key: return r
    d = np.load(f); d = {k: d[k] for k in ('names', 'mats', 'groups', 'why', 'how', 'V', 'F', 'AT', 'voff', 'foff', 'aoff')}; vo, fo, ao = d['voff'], d['foff'], d['aoff']; HI = np.linalg.inv(layout.F.HUB); r = dict(key=key, bodies=[], kinds=[], AT=[], MV=[], ST=[], was=0); meshes, sig = r['bodies'], {}
    for k in range(len(vo) - 1):
        V, F = d['V'][vo[k]:vo[k + 1]].astype(float), d['F'][fo[k]:fo[k + 1]].astype(np.int64); at = plain(d['AT'][ao[k]:ao[k + 1]].astype(float), V); name, mat = str(d['names'][k]), str(d['mats'][k]); r['was'] += len(F); q2 = ((V - V.mean(0)) ** 2).sum(1); key = (len(V), len(F), round(float(q2.max()) ** .5, 1), round(float(q2.mean()) ** .5, 1), mat == 'lamination'); m, B = same(sig.get(key, []), meshes, V, F)
        if m is None:
            R, o, rnd = frame(V, F, mat); w = (V - o) @ R.T; B = np.eye(4); B[:3, :3] = R.T; B[:3, 3] = o; a, b, c_ = w[F[:, 0]], w[F[:, 1]], w[F[:, 2]]; x = np.cross(b - a, c_ - a); area = np.linalg.norm(x, axis=1).sum() / 2; vol = abs(np.einsum('ij,ij->i', a - w[0], x).sum()) / 6; m = len(meshes); ext = np.ptp(w, axis=0); L = float(np.linalg.norm(ext)); thick = 2 * vol / max(area, 1e-9)
            meshes.append(dict(W=w, F=F, round=bool(rnd), vol=vol, thick=thick, L=L, key=key, skin=thick < SKIN and area > 400 and np.sort(ext)[1] > 6 * thick)); sig.setdefault(key, []).append(m)
        mid = np.r_[(V.min(0) + V.max(0)) / 2, 1]; cc = (at @ mid)[:, :3] / 1000; h = (HI @ at @ mid)[:, :3]; copy = np.round(np.degrees(np.arctan2(-h[:, 1], h[:, 2])) / 120).astype(int) % 3; g = str(d['groups'][k])
        r['AT'].append(at @ B); r['MV'].append(mover(n, name, at, layout.F.HUB)); r['ST'].append(taken(n, name, g, cc, copy, layout.F)); r['kinds'].append(dict(sub=n, name=name, group=g, mat=mat, n=len(at), why=str(d['why'][k]), how=str(d['how'][k]), m=m))
    c.with_suffix('.tmp').write_bytes(pickle.dumps(r, 5)); c.with_suffix('.tmp').rename(c); return r
class Kept:
    """answers that need no second asking: thinned solids, what is covered, what is seen"""
    def __init__(s, name): s.f = CACHE / f'kept_{name}.pkl'; s.d = pickle.loads(s.f.read_bytes()) if s.f.exists() else {}; s.new = {}
    def save(s): s.f.with_suffix('.tmp').write_bytes(pickle.dumps(s.new, 5)); s.f.with_suffix('.tmp').rename(s.f)
def mark(*a): h = hashlib.blake2b(digest_size=12); [h.update(np.ascontiguousarray(x).tobytes() if isinstance(x, np.ndarray) else repr(x).encode()) for x in a]; return h.digest()
def thin(meshes, err, lock):
    keep = thin.kept; ks = [mark(V.astype(np.float32), F.astype(np.int32), round(float(e), 4), bool(l)) for (V, F), e, l in zip(meshes, err, lock)]; todo = [i for i, k in enumerate(ks) if k not in keep.d and k not in keep.new]; got = thin_([meshes[i] for i in todo], [err[i] for i in todo], [lock[i] for i in todo]) if todo else []
    for i, t in zip(todo, got): keep.new[ks[i]] = t.astype(np.int32)
    for k in ks: keep.new.setdefault(k, keep.d.get(k))
    return [keep.new[k].astype(np.int64) for k in ks]
B_ = json.loads((ROOT / 'build/derived.json').read_text()); BLADE = dict(span=B_['blade']['span'], twist_deg=B_['blade']['twist_deg'], prebend_m=B_['blade']['prebend_m'], length=B_['geometry']['blade_length_m'], root=B_['geometry']['hub_radius_m'])     # the drawn blade's own axis, which the bent one is measured against
def bearing(m):
    """outer ring turning, inner ring at rest, pure rolling: turns of the cage and of a roller (seen from the cage) for one turn of the shaft"""
    r = (m.roller_d_big + m.roller_d_small) / 4; c = r * np.cos(np.radians(m.roller_angle)); o, i = m.pitch_d / 2 + c, m.pitch_d / 2 - c; cage = o / (o + i); return dict(cage=round(float(cage), 5), spin=round(float(cage * i / r), 4))
def main():
    os.nice(5); TMP.mkdir(exist_ok=True); import layout; from prep import frame
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('names', nargs='*'); ap.add_argument('--fine', type=float, default=1.); ap.add_argument('--table', action='store_true'); ap.add_argument('--out', default=str(SRC / 'machine.pack')); ap.add_argument('--check', action='store_true'); ap.add_argument('--full', action='store_true', help='ask again what is covered and seen, also for subsystems that did not change'); arg = ap.parse_args(); names = arg.names or [n for n in layout.CREW if (SRC / f'{n}.npz').exists()]; t0 = time.time(); arg.whole = True
    def say(x): print(f'{time.time() - t0:5.1f} s  {x}', flush=True)
    # ---- every kind of part, and which of them are one body: first inside each subsystem (kept in CACHE until its npz changes), then across all
    CACHE.mkdir(exist_ok=True); kinds, sig, meshes, was, AT = [], {}, [], 0, []; MV, ST = [], []
    for n in names:
        r = read(n, layout, frame); was += r['was']; put_ = []
        for b in r['bodies']: m, B = same(sig.get(b['key'], []), meshes, b['W'], b['F']) if arg.whole else (None, None); put_.append((m, B)); m is None and (put_.__setitem__(-1, (len(meshes), None)), sig.setdefault(b['key'], []).append(len(meshes)), meshes.append(b))
        for k, A, mv, st in zip(r['kinds'], r['AT'], r['MV'], r['ST']): m, B = put_[k['m']]; AT.append(A if B is None else A @ B); MV.append(mv); ST.append(st); kinds.append({**k, 'm': m, 'kg': float('%.3g' % (meshes[m]['vol'] / 1e9 * DENS(k['name'], k['mat'])))})
    AT = np.concatenate(AT); NI = len(AT); kn = np.array([k['n'] for k in kinds]); mi = np.repeat([k['m'] for k in kinds], kn).astype(np.int32); say(f'{len(kinds):,} kinds are {len(meshes):,} bodies, {was:,} triangles in the files, {sum(len(m["F"]) for m in meshes):,} in the bodies, {NI:,} pieces')
    # ---- a tree of rays over the solids as they were drawn; places sorted by body
    G = lib(); cat = lambda key, ty: np.ascontiguousarray(np.concatenate([m[key] for m in meshes]).astype(ty)); off = lambda key: np.r_[0, np.cumsum([len(m[key]) for m in meshes])].astype(np.int64); V0, F0, vo, fo = cat('W', np.float32), cat('F', np.int32), off('W'), off('F'); order = np.argsort(mi, kind='stable'); ms = np.ascontiguousarray(mi[order]); A12 = np.ascontiguousarray(AT[order][:, :3].reshape(-1, 12)); i0 = np.r_[0, np.cumsum(np.bincount(mi, minlength=len(meshes)))].astype(np.int64)
    S = ctypes.c_void_p(G.scene(len(meshes), ptr(V0), ptr(F0), ptr(vo), ptr(fo), NI, ptr(ms), ptr(A12), JOBS)); say('ray trees stand')
    CK, thin.kept = Kept('cover'), Kept('thin'); pl_ = [mark(np.round(A12[i0[k]:i0[k + 1]], 1)) for k in range(len(meshes))]
    def cover(P, T, po, to, err, skip, what=0): # asked again only for solids that changed, or stand elsewhere
        out = np.zeros(len(T), np.uint8); skip = skip.copy(); ks = [None if skip[k] else mark(P[po[k]:po[k + 1]], T[to[k]:to[k + 1]], float(err[k]), pl_[k], what) for k in range(len(meshes))]
        for k, h in enumerate(ks):
            if h is not None and h in CK.d and not arg.full: out[to[k]:to[k + 1]] = CK.d[h]; CK.new[h] = CK.d[h]; skip[k] = 1
        q = np.zeros(len(T), np.uint8); G.covered(S, len(meshes), ptr(P), ptr(T), ptr(po), ptr(to), ptr(err), ptr(i0), ptr(skip), ctypes.c_double(2.5), 3, ptr(q))
        for k, h in enumerate(ks):
            if h is not None and not skip[k]: out[to[k]:to[k + 1]] = q[to[k]:to[k + 1]]; CK.new[h] = q[to[k]:to[k + 1]].copy()
        return out
    skins = np.array([m['skin'] for m in meshes]); c = cover(V0, F0, vo, fo, np.zeros(len(meshes), np.float32), (~skins).astype(np.uint8)); ns = 0
    for k in np.flatnonzero(skins):
        q = c[fo[k]:fo[k + 1]] == 0
        if q.sum() >= 2 and q.mean() < .75: meshes[k]['F'] = meshes[k]['F'][q]; meshes[k]['under'] = 0; ns += 1
        else: meshes[k]['under'] = int(q.sum() < 2) # paint under paint: only for the saw
    say(f'{int(skins.sum()):,} skins, {ns:,} of them keep only the outer side')
    # ---- thinning: one picture point from as near as a visitor would stand to look at a part of that size
    subs = [set() for _ in meshes]; [subs[k['m']].add(k['sub']) for k in kinds]; away = np.array([min(FAR.get(x, 1.) for x in q) for q in subs]); err = np.array([min(6., min(.45 + .0011 * m['L'], .03 * m['L'] + .1), 9. if m['skin'] else max(.08, .4 * m['thick'], .0007 * m['L'])) for m in meshes]) * away * arg.fine; ask = err.copy(); T = thin([(m['W'], m['F']) for m in meshes], ask, skins); G_ = [None] * len(meshes)
    def grid(k):
        m = meshes[k]; u, iv = np.unique(T[k], return_inverse=True); w = m['W'][u]; sk = max(int(np.floor(4 * np.log2(err[k] / 2.5 / .01))), int(np.ceil(4 * np.log2(max(float(np.ptp(w, axis=0).max()), .01) / 65000 / .01))), 0); step = .01 * 2 ** (sk / 4); g = np.round(w / step).astype(np.int64); u2, i2 = np.unique(g, axis=0, return_inverse=True); f = i2.ravel()[iv.ravel()].reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
        if len(f) == 0: f = i2.ravel()[iv.ravel()].reshape(-1, 3)[:1]
        used, f = np.unique(f, return_inverse=True); m.update(G=u2[used], T=f.reshape(-1, 3), step=step, stepk=sk)
    def flat_(): PP = np.ascontiguousarray(np.concatenate([(m['G'] * m['step']).astype(np.float32) for m in meshes])); return np.ascontiguousarray(np.concatenate([m['T'] for m in meshes]).astype(np.int32)), PP, off('G'), off('T')
    for k in range(len(meshes)): grid(k)
    dev = np.zeros(len(meshes), np.float32)
    for again in range(4): # what strayed further than it may is thinned less, at the end not at all
        TT, PP, po, to = flat_(); G.apart(S, len(meshes), ptr(PP), ptr(TT), ptr(po), ptr(to), ctypes.c_double(50.), ptr(dev)); far_ = np.flatnonzero(dev > 2.5 * err + .5); say(f'thinned to {len(TT):,} triangles, {len(PP):,} points; largest distance from the drawn solid {dev.max():.2f} mm, median {np.median(dev):.2f}; {len(far_):,} solids strayed')
        if len(far_) == 0 or again == AGAIN: break
        ask[far_] *= .45
        for k, t in zip(far_, thin([(meshes[k]['W'], meshes[k]['F']) for k in far_], ask[far_], skins[far_])): T[k] = t; grid(k)
    e32 = np.ascontiguousarray(err.astype(np.float32)); cov = cover(PP, TT, po, to, e32, skins.astype(np.uint8)); [cov.__setitem__(slice(to[k], to[k + 1]), meshes[k]['under']) for k in np.flatnonzero(skins)]
    # big plain plates that only paint covers are drawn all the same: a hair of light between two sheets of paint would show the dark inside
    n_ = np.diff(to); nc = np.add.reduceat(cov.astype(int), to[:-1]); big = ~skins & (np.array([m['L'] for m in meshes]) > 1500) & (nc > 0) & (n_ < 4000); no_ = np.ascontiguousarray(skins.astype(np.uint8)); G.leave_out(ptr(no_)); hard = cover(PP, TT, po, to, e32, (~big).astype(np.uint8), 1); G.leave_out(None)
    for k in np.flatnonzero(big): cov[to[k]:to[k + 1]] &= hard[to[k]:to[k + 1]]
    say(f'{cov.sum():,} triangles lie against another part'); vis = np.zeros(NI, np.uint8); ask_ = np.ones(NI, np.uint8); SK = Kept('seen'); kk = [mark(TT[to[k]:to[k + 1]], cov[to[k]:to[k + 1]], float(err[k]), pl_[k], 2) for k in range(len(meshes))]
    for k, h in enumerate(kk):
        if h in SK.d and not arg.full: vis[i0[k]:i0[k + 1]] = SK.d[h]; ask_[i0[k]:i0[k + 1]] = 0
    G.seen(S, ptr(PP), ptr(TT), ptr(po), ptr(to), ptr(cov), ptr(ms), RAYS, ptr(e32), ptr(ask_), ptr(vis))
    for k, h in enumerate(kk): SK.new[h] = vis[i0[k]:i0[k + 1]].copy()
    CK.save(); SK.save(); thin.kept.save(); sky = np.empty(NI, np.uint8); sky[order] = vis; say(f'{int((sky > 0).sum()):,} of {NI:,} pieces can be seen from outside')
    lev = lambda m: 0 if not m['skin'] else 1 if m['L'] > 2500 else 2
    # ---- the table
    if True:
        km = np.array([k['m'] for k in kinds]); nt0, nt1 = np.diff(fo), np.diff(to); first = np.zeros(len(kinds), bool); first[np.unique(km, return_index=True)[1]] = True; op = np.add.reduceat(1 - cov.astype(int), to[:-1]); print(f"{'':14}{'kinds':>7}{'pieces':>9}{'triangles':>11}{'thinned':>10}{'open':>10}{'worst mm':>10}{'seen':>8}")
        ik = np.repeat(np.arange(len(kinds)), kn)
        for n in names: q = np.array([k['sub'] == n for k in kinds]); f = q & first; print(f"{n:14}{q.sum():7,}{kn[q].sum():9,}{nt0[km[f]].sum():11,}{nt1[km[f]].sum():10,}{op[km[f]].sum():10,}{dev[km[q]].max():10.2f}{int((sky[q[ik]] > 0).sum()):8,}")
    # ---- out: one stream of text, four tables, and the solids in chunks that can be read side by side; the first chunk is the outline of the whole machine
    from places import Places, zz
    C = coder(); flat = lambda M: [round(float(x), 9) for x in np.asarray(M).ravel()]; mm = lambda M: (lambda B: (B.__setitem__((slice(0, 3), 3), B[:3, 3] / 1000), B)[1])(np.array(M, float)); MV, ST = np.concatenate(MV), np.concatenate(ST); u, M = np.unique(np.stack([MV.astype(np.uint64), ST], 1), axis=0, return_inverse=True); M = M.ravel(); assert len(u) <= 256, 'too many moving classes'
    seen_b = np.zeros(len(meshes), bool); np.logical_or.at(seen_b, mi, sky > 0); T3 = np.diff(to); size = np.array([m['L'] for m in meshes]); chunk = np.zeros(len(meshes), int); rest = np.flatnonzero(~(seen_b & (size > 2200))); by = rest[np.argsort(-size[rest])]; load = np.zeros(CHUNKS - 1)
    for k in by: j = int(np.argmin(load)); chunk[k] = j + 1; load[j] += T3[k] + 40
    q = np.array([k['m'] for k in kinds]); streams, cost, chk = [], np.zeros(len(meshes)), []
    for c in range(CHUNKS):
        ks = np.flatnonzero(chunk == c); I32 = lambda a: np.ascontiguousarray(np.asarray(a).astype(np.int32)); nv, nt = I32([len(meshes[k]['G']) for k in ks]), I32([len(meshes[k]['T']) for k in ks]); g, t = I32(np.concatenate([meshes[k]['G'] for k in ks])), I32(np.concatenate([meshes[k]['T'] for k in ks])); cv = np.ascontiguousarray(np.concatenate([cov[to[k]:to[k + 1]] for k in ks])); rd = np.array([meshes[k]['round'] for k in ks], np.uint8); pt = np.array([bool(cov[to[k]:to[k + 1]].any()) for k in ks], np.uint8); perm, tri = np.zeros(len(g), np.int32), np.zeros(t.shape, np.int32); by_ = np.zeros(len(ks), np.float32); o = ctypes.c_void_p()
        n = C.pack_solids(len(ks), ptr(nv), ptr(nt), ptr(g), ptr(t), ptr(cv), ptr(rd), ptr(pt), ptr(perm), ptr(tri), ptr(by_), ctypes.byref(o)); streams.append(ctypes.string_at(o, n)); C.give_back(o); cost[ks] = by_; base = np.repeat(np.r_[0, np.cumsum(nv)[:-1]], nv); chk.append((g[perm + base], tri))
        for k, p_ in zip(ks, pt): meshes[k]['part'] = int(p_)
    say(f'solids {sum(map(len, streams)):,} bytes, {8 * sum(map(len, streams)) / len(TT):.1f} bits a triangle')
    order_f = ['WORLD', 'NAC', 'SHAFT', 'SHAFTZ', 'HUB', 'HUBZ']; frames = [getattr(layout.F, k) for k in order_f] + [layout.F.HUB @ layout.PITCH(i) for i in range(3)]; PL = Places(frames); reach = np.array([np.linalg.norm(m['W'], axis=1).max() for m in meshes]); rows, worst, a0, new, put = [], 0., 0, {}, []; idx = lambda l, x: l.setdefault(x, len(l)); S_ = [{} for _ in range(6)]; pre = [0] * 6
    from places import far
    for k in kinds:
        A = AT[a0:a0 + k['n']]; a0 += k['n']; B_, segs = PL.kind(A, order_f.index(layout.CREW[k['sub']][0]), reach[k['m']]); worst = max(worst, float(far(B_, A, reach[k['m']]).max())); put.append(B_); b = len(new) - new[k['m']] if k['m'] in new else 0; new.setdefault(k['m'], len(new)); r = [b, segs, int(round(12 * np.log2(max(k['kg'], 1e-3) * 1000)))]
        for j, key in enumerate(('name', 'mat', 'group', 'sub', 'why', 'how')): v = idx(S_[j], k[key]); r.append(zz(v - pre[j])); pre[j] = v
        rows.append(r)
    say(f'places: {len(PL.rows):,} segments, {PL.stat}, largest error {worst:.2f} mm'); first = sorted(new, key=new.get); body = [[int(chunk[k]), meshes[k]['stepk'], int(meshes[k]['round']) + 2 * meshes[k]['part'] + 4 * lev(meshes[k])] for k in first]; pm = np.r_[-1, M[:-1]]
    J = ROOT / 'page/teach/paths.json'; head = dict(kinds=len(kinds), bodies=len(first), segments=len(PL.rows), pieces=NI, chunks=CHUNKS, movers=[[int(b)] + [j for j in range(len(STEPS)) if int(b2) >> j & 1] for b, b2 in u], steps=STEPS, paths=json.loads(J.read_text()) if J.exists() else {}, frames={k: flat(mm(f)) for k, f in zip(order_f, frames)}, pitch=[flat(mm(f)) for f in frames[6:]], tower_top=layout.TOWER_TOP / 1000, blade=BLADE, bearing=bearing(layout.MB), words=[list(d) for d in S_])
    z = zlib.compressobj(9, zlib.DEFLATED, 31); text = z.compress(json.dumps(head, separators=(',', ':'), ensure_ascii=False).encode()) + z.flush(); T_ = [text, table(C, rows, 9), table(C, PL.rows, PL.COLS), table(C, np.stack([np.where(M == pm, 0, M + 1), sky > 0], 1), 2), table(C, body, 3)] + streams
    # solids are written in the order of first use inside a chunk, so the table of bodies is all the browser needs
    raw = struct.pack('<4sI', b'MAC2', len(T_)) + b''.join(struct.pack('<I', len(x)) for x in T_) + b''.join(T_); OUT = pathlib.Path(arg.out); OUT.with_suffix('.tmp').write_bytes(raw); OUT.with_suffix('.tmp').rename(OUT); say('bytes: text {:,}, kinds {:,}, places {:,}, marks {:,}, bodies {:,}, solids {:,}; all {:,}'.format(*map(len, T_[:5]), sum(map(len, streams)), len(raw)))
    if arg.check: # what the reader has to find again: python page/machine/pack.py hub --out /tmp/x.pack --check; node page/machine/check.mjs /tmp/x.pack
        with open(OUT.with_suffix('.check'), 'wb') as f:
            q = np.concatenate(put)[:, :3].reshape(-1, 12); q[:, 3::4] /= 1000; f.write(np.array([len(q)] + [x for g, t in chk for x in (len(g), len(t))], np.uint32).tobytes()); f.write(q.astype(np.float32).tobytes())
            for g, t in chk: f.write(np.asarray(g, np.int32).tobytes()); f.write(np.asarray(t, np.int32).tobytes())
    if arg.table:
        km = np.array([k['m'] for k in kinds]); f = np.zeros(len(kinds), bool); f[np.unique(km, return_index=True)[1]] = True
        for n in names: q = np.array([k['sub'] == n for k in kinds]) & f; print(f'{n:14}{cost[km[q]].sum():11,.0f} bytes of solids')
        last = 0
        for L in (12, 25, 50, 100, 250, 500, 1000, 2500, 1e4, 1e9): q = (size >= last) & (size < L); print(f'{last:6.0f} to {L:7.0f} mm {q.sum():6,} bodies {T3[q].sum():9,} triangles {cost[q].sum():9,.0f} bytes, {cost[q & ~seen_b].sum():9,.0f} never seen from outside'); last = L
        for k in np.argsort(-cost)[:60]: j = int(np.flatnonzero(km == k)[0]); print(f"{cost[k]:8,.0f} bytes {T3[k]:7,} triangles {size[k]:8.0f} mm  error {err[k]:.2f}  {kinds[j]['sub']}: {kinds[j]['name']} ({kinds[j]['mat']}, {kn[km == k].sum()} pieces)")
if __name__ == '__main__': main()
