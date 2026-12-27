"""Rainflow counting (ASTM E1049, residue as half cycles) and damage equivalent loads."""
import numpy as np


def turning(x):
    x = np.asarray(x, float); d = np.diff(x); k = np.flatnonzero(d != 0); x = np.append(x[k], x[-1])     # drop flats
    d = np.diff(x); t = np.flatnonzero(d[1:] * d[:-1] < 0) + 1
    return np.concatenate([[x[0]], x[t], [x[-1]]])


def rainflow(x):
    """Return arrays range, mean, count (1 or 0.5) for one signal."""
    s, R = [], []
    for v in turning(x):
        s.append(v)
        while len(s) >= 3:
            a, b = abs(s[-1] - s[-2]), abs(s[-2] - s[-3])
            if a < b: break
            if len(s) == 3: R.append((b, (s[0] + s[1]) / 2, 0.5)); s.pop(0)
            else: R.append((b, (s[-3] + s[-2]) / 2, 1.0)); last = s.pop(); s.pop(); s.pop(); s.append(last)
    R += [(abs(b - a), (a + b) / 2, 0.5) for a, b in zip(s, s[1:])]
    return np.array(R).reshape(-1, 3).T


def damage_sum(x, m):
    """Sum of count * range^m over one signal."""
    r, _, n = rainflow(x); return float((n * r**m).sum())


if __name__ == '__main__':
    # the worked example in ASTM E1049-85 figure 6: ranges 3 (0.5), 4 (1.5), 6 (0.5), 8 (1.0), 9 (0.5)
    r, _, n = rainflow([-2, 1, -3, 5, -1, 3, -4, 4, -2]); got = {float(v): float(n[r == v].sum()) for v in np.unique(r)}
    want = {3.0: 0.5, 4.0: 1.5, 6.0: 0.5, 8.0: 1.0, 9.0: 0.5}; print(got); assert got == want
    t = np.arange(0, 600, 0.05); assert abs((damage_sum(2.5 * np.sin(2 * np.pi * t), 4) / 600)**0.25 - 5) < 0.02
    print('rainflow agrees with the ASTM example and with a pure sine')
