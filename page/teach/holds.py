#!/usr/bin/env python
"""What still holds it? Walks the order of taking apart (steps.json) against the solids of build/machine/*.npz.
    python page/teach/holds.py          about a minute; ends with 1 when a step forgets a joint          -v: every joint of every step          other.json: another order
For every stud, bolt, screw and pin it finds the bodies whose holes it passes (their corners lie within 9 mm of its shank) and the first step at which two of those bodies part. A kind of 8 or more pieces, 20 mm or thicker, that crosses such a joint must be named in the words of that step ({count:name}) or in its list "by" with the reason.
It cannot see: shrink fits, glue, rubber, cables, ropes, and a bolt whose hole nobody drew. Those come from build.json and the builders' notes."""
import collections, json, pathlib, re, sys, time
import numpy as np
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / 'machine'))
import layout as LAY
t0 = time.time(); S = json.loads(pathlib.Path(next((a for a in sys.argv[1:] if a.endswith('.json')), HERE / 'steps.json')).read_text())['steps']; M = lambda f: np.linalg.inv(np.asarray(f, float)); FR = {k: M(LAY.F[k] if isinstance(LAY.F, dict) else getattr(LAY.F, k)) for k in ('NAC', 'SHAFT', 'HUB')}; PI = [M(LAY.F.HUB @ LAY.PITCH(i)) for i in range(3)]
L = lambda x: x if isinstance(x, list) else [x]
FAST = re.compile(r'(stud|bolt|screw|_pin(?!ion)|^pin(?!ion))(?!.*(nut|washer|mark|cap|sleeve|number|hole|stripe|paint|hanger|bracket|beam|seal))'); SKIP = re.compile(r'(nut|washer|mark|paint|coat|seal|grease|number|label|sticker|rust|dust|weld|thread|cap$|cap_|sleeve|letters|hose|cable|line$|tray|shim|brush|stripe)')
def bits(s, name, group, at, mid):
    """one bit a step that takes the piece"""
    q = (at @ np.r_[mid, 1])[:, :4].T; q[3] = 1; cp = np.full(len(at), -1); out = np.zeros(len(at), np.int64)
    if s in ('hub', 'blade'): g = np.stack([(m @ q).T[:, :3] for m in PI]); cp = np.argmin(np.hypot(g[..., 0], g[..., 1]) + 1e3 * (g[..., 2] < 0), 0)
    for j, st in enumerate(S):
        hit = np.zeros(len(at), bool)
        for t in st['take']:
            if 'sub' in t and s not in L(t['sub']) or 'match' in t and not re.search(t['match'], name) or 'not' in t and re.search(t['not'], name) or 'group' in t and group not in L(t['group']): continue
            m = np.isin(cp, L(t['copy'])) if 'copy' in t else np.ones(len(at), bool); w = (q if t.get('in', 'WORLD') == 'WORLD' else FR[t['in']] @ q)[:3].T / 1000
            for a, d in (('x', 0), ('y', 1), ('z', 2)):
                if a in t: m &= (w[:, d] >= t[a][0]) & (w[:, d] <= t[a][1])
            hit |= m
        out |= hit.astype(np.int64) << j
    return out
B, F, pts, own = [], [], [], []
for s in ('blade', 'hub', 'main_bearing', 'gen_rotor', 'stator', 'bedplate', 'electrical', 'cooling', 'services', 'access', 'cover', 'tower', 'foundation'):
    z = np.load(ROOT / f'build/machine/{s}.npz'); V, AT, vo, ao, nm, gr = [z[k] for k in ('V', 'AT', 'voff', 'aoff', 'names', 'groups')]
    for k in range(len(nm)):
        name = str(nm[k]); v = V[vo[k]:vo[k + 1]].astype(float); ext = np.ptp(v, axis=0); fast = bool(FAST.search(name)); o = np.sort(ext)
        if fast and (o[2] < 40 or o[1] < 9) or not fast and (SKIP.search(name) or o[2] <= 120): continue
        at = AT[ao[k]:ao[k + 1]].reshape(-1, 4, 4); mid = (v.min(0) + v.max(0)) / 2; b = bits(s, name, str(gr[k]), at, mid)
        if fast:
            i = int(np.argmax(ext)); u = np.linspace(v[:, i].min(), v[:, i].max(), max(3, int(o[2] / 18) + 1)); P = np.tile(mid, (len(u), 1)); P[:, i] = u; r = min(o[1] / 2, max(np.percentile(np.hypot(*np.delete(v - mid, i, 1).T), 40), 4))
            F += [(s, name, P @ a[:3, :3].T + a[:3, 3], r, int(x)) for a, x in zip(at, b)]
        else:
            for a, x in zip(at, b): pts.append((v @ a[:3, :3].T + a[:3, 3]).astype(np.float32)); own.append(np.full(len(v), len(B), np.int32)); B.append((s + '/' + name, int(x)))
own = np.concatenate(own); T = cKDTree(np.concatenate(pts), leafsize=64, balanced_tree=False, compact_nodes=False); res = [collections.defaultdict(lambda: [0, 0, set(), set()]) for _ in S]
for s, name, P, r, x in F:
    ids = {i for q in T.query_ball_point(P, r + 9) for i in np.unique(own[q]).tolist()}; mem = sorted({B[i][1] for i in ids} | {x})
    for j in {((d := a ^ b) & -d).bit_length() - 1 for k, a in enumerate(mem) for b in mem[k + 1:]}:
        e = res[j][s + '/' + name]; e[0] += 1; e[1] = max(e[1], round(2 * r)); [e[2 if B[i][1] >> j & 1 else 3].add(B[i][0]) for i in ids]
bad = 0
for j, st in enumerate(S):
    words = ' '.join(str(st.get(k) or '') for k in ('say', 'go', 'hold', 'reach')); by = st.get('by', {})
    for nm, (n, d, a, b) in sorted(res[j].items(), key=lambda x: -x[1][0] * x[1][1]):
        nm_ = nm.split('/')[1]; known = re.search(r'\{count:(\w+\.)?' + re.escape(nm_) + r'(/\d+)?\}', words) or nm_ in by; heavy = n >= 8 and d >= 20; bad += heavy and not known
        if '-v' in sys.argv or heavy and not known: print(f"{'FORGOTTEN' if heavy and not known else '         '} step {j + 1:2} {st['id']:12} {n:4} x {nm}, about {d} mm: {', '.join(sorted(a)[:2]) or '-'} | {', '.join(sorted(b)[:2]) or '-'}")
print(f'{len(F):,} bolts, studs, screws and pins, {len(B):,} bodies, {len(S)} steps: {"nothing forgotten" if not bad else str(bad) + " joints forgotten"}. {time.time() - t0:.0f} s'); sys.exit(1 if bad else 0)
