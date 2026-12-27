#!/usr/bin/env python3
"""The joining check of machine/assemble.py, with a memory: two solids that did not change, in the same place to each other, are not tried again.
  python machine/faults.py --write <commit>          the lists of what was checked since the last call, machine/faults/<subsystem>.txt, each with the commit and the time it was checked, and TABLE.txt with a line for every subsystem and the commit that line is from
  python machine/faults.py --jobs 4 --first cooling,hub       which ones come first.   Same words, same lists, same numbers as machine/assemble.py. The first round fills the memory, the next ones only pay for what changed
The memory is build/machine/pairs/<subsystem>.pkl, and boxes/<subsystem>.npz for the box round every piece. A pair is known by the points and triangles of both solids and by the place of one seen from the other (0.001 mm). Delete the folder to start fresh."""
import hashlib, os, pathlib, pickle, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import assemble as a
PAIRS, BOXES = a.OUT / 'pairs', a.OUT / 'boxes'; Whole = a.Whole; real, make = a.check, a.build; mem, new, known = {}, {}, [0, 0]
class Meet:
    """the common volume of a pair, remembered"""
    def __init__(s, v, ar, box): s.v, s.ar, s.box = v, ar, box
    def volume(s): return s.v
    def surface_area(s): return s.ar
    def bounding_box(s): return s.box
class Side:
    def __init__(s, pair, first): s.p, s.first = pair, first
    def min_gap(s, other, near): return s.p.gap(near)
    def __xor__(s, other): return s.p.meet()
class Pair:
    def __init__(s, whole, A, B, rel): s.w, s.A, s.B, s.rel = whole, A, B, rel; s.key = hashlib.blake2b(whole.mark(A) + whole.mark(B) + (rel.round(3) + 0.0).tobytes(), digest_size=16).digest(); s.got = mem.get(s.key); s.solids = None
    def make(s):
        if s.solids is None: s.solids = Whole.body(s.w, s.A)[0], a.mv(Whole.body(s.w, s.B)[0], s.rel)
        return s.solids
    def gap(s, near):
        if s.got is None: x, y = s.make(); s.got = (float(x.min_gap(y, near)),); known[1] += 1
        else: known[0] += 1
        new[s.key] = s.got; return s.got[0]
    def meet(s):
        if len(s.got) < 2: x, y = s.make(); m = x ^ y; v = float(m.volume()); s.got = (s.got[0], v, float(m.surface_area()) if v > 0 else 0., tuple(m.bounding_box()) if v > 0 else (0,) * 6); new[s.key] = s.got
        return Meet(*s.got[1:])
def boxes(n):
    """the box round every piece of one subsystem, worked out once by the assembler's own code"""
    f, src = BOXES / f'{n}.npz', a.OUT / f'{n}.npz'; key = f'{np.load(src)["stamp"]} {src.stat().st_size} {src.stat().st_mtime_ns}'
    if f.exists():
        q = np.load(f)
        if str(q['key']) == key: return q['B'], q['W']
    w = Whole([n]); BOXES.mkdir(parents=True, exist_ok=True); tmp = BOXES / f'.{n}.{os.getpid()}.npz'; np.savez(tmp, key=key, B=w.B, W=w.W); tmp.rename(f); return w.B, w.W
def build(n):
    r = make(n); (a.OUT / f'{n}.npz').exists() and boxes(n); return r
class Remembering(Whole):
    def __init__(s, names):
        s.d = {n: {k: v for k, v in np.load(a.OUT / f'{n}.npz').items()} for n in names}; s.solid = {}; B, W = [], []
        for i, n in enumerate(names): b, w = boxes(n); w = w.copy(); w[:, 0] = i; B.append(b); W.append(w)
        s.names, s.B, s.W = names, np.concatenate(B), np.concatenate(W)
    def mark(s, w):
        """what a solid is: a digest of its points and triangles"""
        n, k = s.names[w[0]], int(w[1]); q = s.__dict__.setdefault('marks', {})
        if (n, k) not in q: d = s.d[n]; q[n, k] = hashlib.blake2b(d['V'][d['voff'][k]:d['voff'][k + 1]].tobytes() + d['F'][d['foff'][k]:d['foff'][k + 1]].tobytes(), digest_size=16).digest()
        return q[n, k]
    def pair(s, x, y):
        t = lambda w: int(s.d[s.names[w[0]]]['foff'][int(w[1]) + 1] - s.d[s.names[w[0]]]['foff'][int(w[1])]); at = lambda w: s.d[s.names[w[0]]]['AT'][s.d[s.names[w[0]]]['aoff'][int(w[1])] + int(w[2])]
        if t(x) < t(y): x, y = y, x
        p = Pair(s, x, y, np.linalg.inv(at(x)) @ at(y)); return Side(p, True), Side(p, False), at(x)
def check(q):
    n = q[0]; f = PAIRS / f'{n}.pkl'; mem.clear(); new.clear(); known[:] = [0, 0]
    if f.exists():
        try: mem.update(pickle.loads(f.read_bytes()))
        except Exception: pass
    a.Whole = Remembering; r = real(q); PAIRS.mkdir(parents=True, exist_ok=True); tmp = f.with_suffix('.tmp'); tmp.write_bytes(pickle.dumps(new, 5)); tmp.rename(f); r[1]['remembered'], r[1]['tried'] = known; r[1]['commit'] = os.environ.get('FAULTS_FROM', ''); return r
def write(commit):
    """machine/faults/: one list a subsystem and the table. Only what was checked after its list was written is written again. Says which"""
    import contextlib, io, json, time; D = HERE / 'faults'; D.mkdir(exist_ok=True); fresh = []; rows = []; hm = lambda f: time.strftime('%H:%M', time.gmtime(f.stat().st_mtime))
    for n in a.layout.CREW:
        f, t = a.OUT / f'{n}.faults.json', D / f'{n}.txt'
        if not f.exists(): continue
        when = f'checked {hm(f)} UTC'
        r = json.loads(f.read_text()); head = t.read_text().split('\n', 1)[0] if t.exists() else ''
        if commit and (when not in head or (r.get('commit') and f"commit {r['commit']}," not in head)):
            r = json.loads(f.read_text()); made = r.get('commit') or commit; L = [f"overlap {x['cm3']:>10} cm3, {x['mean_depth_mm']} mm deep: {x['a']}  x  {x['b']}   at {x['at_world_mm']}" for x in r['overlaps']] + [f'loose    {x}' for x in r['loose']] + ['island   ' + ', '.join(x) for x in r['islands']]
            t.write_text(f'# {n}: from commit {made}, {when}. {len(r["overlaps"])} overlaps, {len(r["loose"])} loose, {len(r["islands"])} islands\n' + '\n'.join(L) + '\n'); fresh.append(n)
        head = t.read_text().split('\n', 1)[0] if t.exists() else ''; d = np.load(a.OUT / f'{n}.npz'); r = json.loads(f.read_text()); c = head.split('commit ')[1].split(',')[0] if 'commit ' in head else '?'; w = head.split('checked ')[1].split(' ')[0] if 'checked ' in head else '?'
        rows.append(f"{n:14}{int(d['aoff'][-1]):8,}{a.layout.CREW[n][1]:8,}{len(set(d['names'].tolist())):7}{len(r['overlaps']):9}{len(r['loose']):7}{len(r['islands']):9}   {c:9} {w}")
    (D / 'TABLE.txt').write_text('Every line is from its own commit and its own time (UTC): the check runs subsystem by subsystem, so one can be a round behind another. Pieces and kinds are counted in the newest build.\noverlap: two pieces share volume more than 1 mm deep. loose: touches nothing within 2 mm. islands: groups that touch only each other.\nThe faults one by one: machine/faults/<subsystem>.txt. A fault between two subsystems stands in both lists.\n\n' + f"{'subsystem':14}{'pieces':>8}{'wanted':>8}{'kinds':>7}{'overlap':>9}{'loose':>7}{'islands':>9}   {'commit':9} {'time'}\n" + '\n'.join(rows) + '\n'); print(' '.join(fresh))
if __name__ == '__main__':
    if '--write' in sys.argv: write(sys.argv[sys.argv.index('--write') + 1])
    else:
        if '--first' in sys.argv: i = sys.argv.index('--first'); w = sys.argv[i + 1].split(','); del sys.argv[i:i + 2]; a.layout.CREW = {k: a.layout.CREW[k] for k in [*w, *[k for k in a.layout.CREW if k not in w]]}
        a.check, a.build = check, build; a.main()
