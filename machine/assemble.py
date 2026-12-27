"""Put the whole machine together and look for what is wrong with it.
  python machine/assemble.py                 every subsystem: build, save build/machine/<name>.npz, check, table, build/machine/report.json
  python machine/assemble.py hub stator      only these built again, the rest taken as they were left
  python machine/assemble.py hub --check     as above, and exit 1 if hub has a fault left
  --no-check: only build and save     --jobs 2: how many at once     --list hub: the faults of one subsystem, longest list first

One .npz a subsystem: names, mats, groups, floats, why, how (one entry a part), V (vertices, mm, in the subsystem's own frame), F (triangles), voff, foff (where part k starts: V[voff[k]:voff[k+1]]),
AT (4 x 4 world places, mm, one an instance), aoff (places of part k: AT[aoff[k]:aoff[k+1]]). One instance is one piece.
The checks take up to SAMPLES pieces of every part and try them against everything near, in their own subsystem and the others:
  overlap    two pieces share more than a skin: shared volume, and a mean depth over 1 mm (a weld, grease and oil may sink in)
  loose      a part no sampled piece of which touches anything within 2 mm, and groups of parts that touch only each other
A sample can miss a fault; it cannot invent one."""
import argparse, hashlib, importlib, json, multiprocessing as mp, os, pathlib, sys, time, traceback
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; OUT = ROOT / 'build' / 'machine'; sys.path.insert(0, str(HERE))
import layout
from kit import Manifold, mv
from manifold3d import Error, Mesh
SAMPLES, NEAR, DEPTH, SINK = 3, 2.0 * layout.S, 1.0 * layout.S, {'weld', 'grease', 'oil'}
def stamp(n): return hashlib.sha256(b''.join(p.read_bytes() for p in (HERE / 'parts' / f'{n}.py', HERE / 'kit.py', HERE / 'layout.py', ROOT / 'machine.json'))).hexdigest()[:16]
def build(n):
    """run parts/<n>.py and save it"""
    t = time.time(); f = OUT / f'{n}.npz'; key = stamp(n)
    if f.exists() and str(np.load(f)['stamp']) == key: return n, None
    try:
        A = importlib.import_module('parts.' + n).build(); V, F, AT, vo, fo, ao, bad = [], [], [], [0], [0], [0], []
        for p in A.parts:
            m = p['solid'].to_mesh(); v, t3 = np.asarray(m.vert_properties)[:, :3].astype(np.float32), np.asarray(m.tri_verts).astype(np.int32); V.append(v); F.append(t3); a = np.array([A.frame @ x for x in p['at']], np.float64); AT.append(a); vo.append(vo[-1] + len(v)); fo.append(fo[-1] + len(t3)); ao.append(ao[-1] + len(a))
            if p['solid'].status() != Error.NoError: bad.append(p['name'])
        if bad: return n, 'not closed solids: ' + ', '.join(sorted(set(bad)))
        s = lambda k: np.array([str(p[k] or '') for p in A.parts]); tmp = OUT / f'.{n}.{os.getpid()}.npz'
        np.savez(tmp, stamp=key, names=s('name'), mats=s('mat'), groups=s('group'), why=s('why'), how=s('how'), floats=np.array([bool(p['floats']) for p in A.parts]), V=np.concatenate(V), F=np.concatenate(F), AT=np.concatenate(AT), voff=vo, foff=fo, aoff=ao, seconds=time.time() - t); tmp.rename(f); return n, None
    except Exception as e: return n, f'{type(e).__name__}: {e} ({traceback.extract_tb(e.__traceback__)[-1].name}, line {next((x.lineno for x in reversed(traceback.extract_tb(e.__traceback__)) if "parts" in x.filename), "?")})'
class Whole:
    """every saved subsystem, with boxes round every piece"""
    def __init__(s, names):
        s.d = {n: {k: v for k, v in np.load(OUT / f'{n}.npz').items()} for n in names}; s.solid = {}; B, W = [], []
        for si, n in enumerate(names):
            d = s.d[n]
            for k in range(len(d['names'])):
                v = d['V'][d['voff'][k]:d['voff'][k + 1]]; at = d['AT'][d['aoff'][k]:d['aoff'][k + 1]]; h = v if len(v) < 300 else v[np.unique(np.concatenate([np.argmax(v @ q) for q in DIR][:0] or [np.array([int(np.argmax(v @ q)) for q in DIR])]))]
                if len(at) * len(h) > 4e7: h = np.array([[x, y, z] for x in (v[:, 0].min(), v[:, 0].max()) for y in (v[:, 1].min(), v[:, 1].max()) for z in (v[:, 2].min(), v[:, 2].max())])
                p = np.einsum('aij,vj->avi', at[:, :3, :3], h) + at[:, None, :3, 3]; slack = 0 if h is v else 0.004 * np.ptp(v, axis=0).max(); B.append(np.concatenate([p.min(1) - slack, p.max(1) + slack], 1)); W.append(np.stack([np.full(len(at), si), np.full(len(at), k), np.arange(len(at))], 1))
        s.names, s.B, s.W = names, np.concatenate(B), np.concatenate(W)
    def body(s, w):
        n, k, i = s.names[w[0]], int(w[1]), int(w[2]); d = s.d[n]
        if (n, k) not in s.solid: s.solid[n, k] = Manifold(Mesh(vert_properties=d['V'][d['voff'][k]:d['voff'][k + 1]], tri_verts=d['F'][d['foff'][k]:d['foff'][k + 1]].astype(np.uint32)))
        return s.solid[n, k], d['AT'][d['aoff'][k] + i]
    def pair(s, a, b):
        """both solids in the frame of the one with more triangles, so that only the light one is moved"""
        (A, Ma), (B, Mb) = s.body(a), s.body(b)
        if A.num_tri() < B.num_tri(): A, Ma, B, Mb = B, Mb, A, Ma
        return A, mv(B, np.linalg.inv(Ma) @ Mb), Ma
    def label(s, w): return f"{s.names[w[0]]}.{s.d[s.names[w[0]]]['names'][w[1]]}"
g = np.arange(200) + .5; DIR = np.stack([np.cos(np.pi * (1 + 5 ** .5) * g) * np.sin(np.arccos(1 - 2 * g / 200)), np.sin(np.pi * (1 + 5 ** .5) * g) * np.sin(np.arccos(1 - 2 * g / 200)), 1 - 2 * g / 200], 1); DIR = np.concatenate([DIR, np.eye(3), -np.eye(3)])
def check(a):
    """faults of one subsystem against itself and everything near it"""
    n, names = a; t = time.time(); W = Whole(names); si = names.index(n); d = W.d[n]; over, touch, seen, done = {}, {}, 0, {}; mats = [W.d[m]['mats'] for m in names]; ntri = [np.diff(W.d[m]['foff']) for m in names]; edges = set()
    for k in range(len(d['names'])):
        c = int(d['aoff'][k + 1] - d['aoff'][k]); pick = sorted({0, c // 3, c - 1})[:SAMPLES]; touch.setdefault(k, False)
        for i in pick:
            me = (si, k, i); base = int(np.flatnonzero((W.W[:, 0] == si) & (W.W[:, 1] == k))[0]) + i; b = W.B[base]; near = np.flatnonzero((W.B[:, 0] <= b[3] + NEAR) & (W.B[:, 3] >= b[0] - NEAR) & (W.B[:, 1] <= b[4] + NEAR) & (W.B[:, 4] >= b[1] - NEAR) & (W.B[:, 2] <= b[5] + NEAR) & (W.B[:, 5] >= b[2] - NEAR)); near = near[near != base]; count = {}
            for j in near:
                w = W.W[j]; key = (int(w[0]), int(w[1])); count[key] = count.get(key, 0) + 1
                if count[key] > 2: continue
                lab = tuple(sorted((W.label(me), W.label(w)))); rel = np.linalg.inv(W.d[names[si]]['AT'][d['aoff'][k] + i]) @ W.d[names[key[0]]]['AT'][W.d[names[key[0]]]['aoff'][key[1]] + w[2]]; same = (k, key, rel.round(3).tobytes())
                if same in done: touch[k] |= done[same]; continue
                S, O, M = W.pair(me, w); seen += 1; gap = S.min_gap(O, NEAR); done[same] = gap < NEAR
                if gap < NEAR: touch[k] = True; edges.add((k, key))
                if gap > 0 or mats[si][k] in SINK or mats[key[0]][key[1]] in SINK: continue
                x = S ^ O; v = x.volume(); ar = x.surface_area() if v > 0 else 0
                if v > 0 and ar > 0 and 2 * v / ar > DEPTH and v > 100 * layout.S ** 3 and v > over.get(lab, (0,))[0]: over[lab] = (float(v), round(2 * v / ar, 1), [round(float(q)) for q in M[:3, :3] @ np.array(x.bounding_box()).reshape(2, 3).mean(0) + M[:3, 3]])
    loose = sorted({str(d['names'][k]) for k, v in touch.items() if not v and not d['floats'][k]}); up = list(range(len(d['names']))); out = set()
    def root(x):
        while up[x] != x: x = up[x]
        return x
    byname = {}
    for k in range(len(up)): byname.setdefault(str(d['names'][k]), k); up[root(k)] = root(byname[str(d['names'][k])])
    for k, (s2, k2) in edges:
        if s2 == si: up[root(k)] = root(k2)
        else: out.add(k)
    isl = {}
    for k in range(len(up)): isl.setdefault(root(k), []).append(k)
    held = {r for r in isl if any(k in out for k in isl[r])}; big = max(isl, key=lambda r: sum(ntri[si][k] for k in isl[r])); islands = [sorted({str(d['names'][k]) for k in v})[:12] for r, v in isl.items() if r != big and r not in held and not all(d['floats'][k] for k in v)]
    islands = [x for x in islands if not all(y in loose for y in x)]
    return n, dict(pairs_tried=seen, seconds=round(time.time() - t, 1), overlaps=[dict(a=q[0], b=q[1], cm3=round(v[0] / 1000, 1), mean_depth_mm=v[1], at_world_mm=v[2]) for q, v in sorted(over.items(), key=lambda z: -z[1][0])], loose=loose, islands=islands)
def main():
    os.nice(5); p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('names', nargs='*'); p.add_argument('--no-check', action='store_true'); p.add_argument('--check', action='store_true'); p.add_argument('--jobs', type=int, default=2); p.add_argument('--list'); o = p.parse_args(); OUT.mkdir(parents=True, exist_ok=True); R = OUT / 'report.json'; one = lambda n: OUT / f'{n}.faults.json'; rep = {n: json.loads(one(n).read_text()) for n in layout.CREW if one(n).exists()}      # one fault list a subsystem, so two runs at once do not wipe each other
    if o.list: d = rep.get(o.list, {}); [print(f"overlap {x['cm3']:>10} cm3, {x['mean_depth_mm']} mm deep: {x['a']}  x  {x['b']}   at {x['at_world_mm']}") for x in d.get('overlaps', [])]; [print('loose   ', x) for x in d.get('loose', [])]; [print('island  ', ', '.join(x)) for x in d.get('islands', [])]; return
    have = [n for n in layout.CREW if (HERE / 'parts' / f'{n}.py').exists() and 'def build' in (HERE / 'parts' / f'{n}.py').read_text()]; todo = [n for n in have if not o.names or n in o.names or not (OUT / f'{n}.npz').exists()]; t = time.time(); err = {}
    with mp.get_context('spawn').Pool(o.jobs, maxtasksperchild=1) as P:
        for n, e in P.imap_unordered(build, todo):
            if e: err[n] = e; print(f'{n}: DOES NOT BUILD: {e}', flush=True)
        good = [n for n in have if (OUT / f'{n}.npz').exists()]      # one that does not build today stays as it last did, and the run ends with exit 1; print(f'built in {time.time() - t:.0f} s', flush=True)
        if not o.no_check:
            for n, r in P.imap_unordered(check, [(n, good) for n in good if n in todo or n not in rep]): rep[n] = r; tmp = OUT / f'.{n}.{os.getpid()}.json'; tmp.write_text(json.dumps(r, indent=1)); tmp.rename(one(n))
    tot = np.zeros(3, int); rep.update({n: json.loads(one(n).read_text()) for n in layout.CREW if one(n).exists()}); print(f"{'':14}{'pieces':>8}{'of':>7}{'kinds':>7}{'triangles':>11}{'in place':>12}{'overlap':>9}{'loose':>7}{'islands':>8}")
    for n in good:
        d = np.load(OUT / f'{n}.npz'); nt, na = np.diff(d['foff']), np.diff(d['aoff']); r = rep.setdefault(n, {}); r.update(pieces=int(na.sum()), kinds=len(set(d['names'])), triangles=int(nt.sum()), triangles_placed=int((nt * na).sum()), names=sorted(set(map(str, d['names'])))); tot += [r['pieces'], r['kinds'], r['triangles']]
        print(f"{n:14}{r['pieces']:8,}{layout.CREW[n][1]:7,}{r['kinds']:7}{r['triangles']:11,}{r['triangles_placed']:12,}{len(r.get('overlaps', [])) if 'overlaps' in r else '?':>9}{len(r.get('loose', [])) if 'loose' in r else '?':>7}{len(r.get('islands', [])) if 'islands' in r else '?':>8}")
    print(f'{"all":14}{tot[0]:8,}{"":7}{tot[1]:7}{tot[2]:11,}   {len(good)} of {len(layout.CREW)} subsystems, {time.time() - t:.0f} s'); rep['total'] = dict(pieces=int(tot[0]), kinds=int(tot[1]), triangles=int(tot[2]), subsystems=len(good)); tmp = OUT / f'.report.{os.getpid()}.json'; tmp.write_text(json.dumps(rep, indent=1)); tmp.rename(R)
    miss = [n for n in layout.CREW if n not in good]
    if miss: print('not there yet:', ', '.join(miss))
    bad = [n for n in (o.names or good) if n in err or (n in rep and (rep[n].get('overlaps') or rep[n].get('loose') or rep[n].get('islands')))]
    if err or (o.check and bad): sys.exit(f"faults in: {', '.join(sorted(set(bad) | set(err)))}. See: python machine/assemble.py --list <name>")
if __name__ == '__main__': main()
