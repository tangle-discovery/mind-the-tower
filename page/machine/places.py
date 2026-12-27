"""Where every piece stands, said short: most lists are a circle, a row, or the same list as another part's a little further on.
A list is written as segments. A segment has a first place (a turn and a point in the frame of its subsystem) and a rule for the rest:
  0 alone   1 round an axis: z of frame A by 360 / N each   2 in a row: a step   3 like an earlier segment B, carried by one move
All places come out within TOL mm at the outside of the part; decode.js does the same sums."""
import numpy as np
TOL = .2; GRID = .1
PERM = [np.array(m, float) for m in [[[a if i == p[0] else 0 for i in range(3)], [b if i == p[1] else 0 for i in range(3)], [c if i == p[2] else 0 for i in range(3)]] for p in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)) for a in (1, -1) for b in (1, -1) for c in (1, -1)] if np.linalg.det(np.array(m, float)) > 0]
zz = lambda v: int(v) * 2 - (v > 0) if v > 0 else -int(v) * 2
def quat(R):
    """x, y, z, w with w >= 0"""
    t = np.trace(R); q = np.empty(4); i = int(np.argmax([R[0, 0], R[1, 1], R[2, 2], t]))
    if i == 3: s = 2 * np.sqrt(max(1 + t, 0)); q[:] = (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, s / 4
    else: j, k = (i + 1) % 3, (i + 2) % 3; s = 2 * np.sqrt(max(1 + R[i, i] - R[j, j] - R[k, k], 0)); q[i] = s / 4; q[3] = (R[k, j] - R[j, k]) / s; q[j] = (R[j, i] + R[i, j]) / s; q[k] = (R[k, i] + R[i, k]) / s
    return q if q[3] >= 0 else -q
def unquat(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def far(A, B, r):
    """how far apart two sets of places put the outside of a part of radius r"""
    return np.linalg.norm(A[..., :3, 3] - B[..., :3, 3], axis=-1) + r * np.linalg.norm(A[..., :3, :3] - B[..., :3, :3], axis=(-1, -2))
def moved(M, d): P = np.repeat(M[None], len(d), 0); P[:, :3, 3] += d; return P
def grown(m, X, r, rule):
    """how many of the places a rule hits, tried on a few before it is tried on all"""
    q = min(m, 4)
    while True:
        P = rule(q); ok = far(P, X[:q], r) < TOL * 1.6
        if not ok.all() or q == m: return (m if ok.all() else int(np.argmin(ok))), P
        q = min(m, q * 16)
def RZ(a): c, s = np.cos(a), np.sin(a); m = np.zeros(np.shape(a) + (4, 4)); m[..., 0, 0] = c; m[..., 1, 1] = c; m[..., 0, 1] = -s; m[..., 1, 0] = s; m[..., 2, 2] = 1; m[..., 3, 3] = 1; return m
class Places:
    COLS = 16
    def __init__(s, frames): s.F = frames; s.FI = [np.linalg.inv(f) for f in frames]; s.rows = []; s.done = []; s.by = {}; s.last = np.zeros(3, np.int64); s.stat = dict(alone=0, circle=0, row=0, like=0)
    def first(s, M, sub, r):
        """a turn and a point in the frame of the subsystem: the numbers, and the place they give"""
        L = s.FI[sub] @ M; R = L[:3, :3]; code = 0; q = [0, 0, 0]; b = 0
        for i, P in enumerate(PERM):
            if np.abs(R - P).max() * r * 1.7 < TOL / 3: code = i + 1; R = P; break
        else: # the largest of the four numbers of the turn is left out: 0 the last, 25 26 27 the first three
            v = quat(R); big = int(np.argmax(np.abs(v))); v = v if v[big] > 0 else -v; b = max(4, int(np.ceil(np.log2(r / TOL * 2.4)))); QB = 2 ** b; u = np.round(np.delete(v, big) * QB).astype(np.int64); w = u / QB; R = unquat(np.insert(w, big, np.sqrt(max(0, 1 - w @ w)))); q = [zz(x) for x in u]; code = 0 if big == 3 else 25 + big
        t = np.round(L[:3, 3] / GRID).astype(np.int64); d = t - s.last; s.last = t; m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t * GRID; return [code, *q, *[zz(x) for x in d]], s.F[sub] @ m, b
    def kind(s, A, sub, r):
        """A: places of one kind in mm. Writes its segments, gives back the places as the browser will have them"""
        out = np.empty_like(A); i, n = 0, len(A); segs = 0
        while i < n:
            keep = s.last.copy(); f, M0, b = s.first(A[i], sub, r); best = (1, 0, [0] * 5, None); m = n - i; X = A[i:]
            if m >= 2:
                L = X[1] @ np.linalg.inv(X[0]); ang = np.arccos(np.clip((np.trace(L[:3, :3]) - 1) / 2, -1, 1))
                if ang < 1e-5: # a row
                    v = np.round((X[1] - X[0])[:3, 3] / GRID * 20).astype(np.int64); c, P = grown(m, X, r, lambda q: moved(M0, np.arange(q)[:, None] * v * GRID / 20)); best = max(best, (c, 2, [0, 0, *[zz(x) for x in v]], P), key=lambda b: b[0])
                else:
                    for a, (G, GI) in enumerate(zip(s.F, s.FI)):
                        z = GI @ L @ G
                        if abs(z[2, 2] - 1) > 1e-7 or np.abs(z[:3, 3]).max() > .5: continue
                        turn = np.arctan2(z[1, 0], z[0, 0]) / 2 / np.pi; N = 1 / turn; N3 = int(round(N * 720)); c, P = grown(m, X, r, lambda q: G @ RZ(2 * np.pi * 720 / N3 * np.arange(q)) @ (GI @ M0)); best = max(best, (c, 1, [a, zz(N3), 0, 0, 0], P), key=lambda b: b[0]); break
            if best[0] < m: # like an earlier list?
                for j in s.by.get(m, [])[-4:][::-1]:
                    Q = s.done[j]; C = np.linalg.inv(Q[0]) @ M0; c, P = grown(m, X, r, lambda q: Q[:q] @ C)
                    if c > best[0] and c >= 2: best = (c, 3, [len(s.done) - j, 0, 0, 0, 0], P)
                    if c == m: break
            c, mode, more, P = best; s.rows.append([c, *f, mode, *more, b, 0]); out[i:i + c] = M0 if c == 1 else P[:c]; s.done.append(out[i:i + c].copy()); s.by.setdefault(c, []).append(len(s.done) - 1); s.stat[('alone', 'circle', 'row', 'like')[mode]] += c; i += c; segs += 1
        return out, segs
