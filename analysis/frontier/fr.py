"""Shared by the Python tests in this folder: the machine, and one way to write a verdict."""
import hashlib, json, math, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; G = 9.80665
read = lambda f: json.loads((ROOT / f).read_text())
D = read('build/derived.json'); dial = read('machine.json')['dial']; s = D['scale']; PI = math.pi
trapz = getattr(np, 'trapezoid', None) or np.trapz
def _r(o):
    if isinstance(o, dict): return {str(k): _r(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)): return [_r(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (float, np.floating)): return float(f'{float(o):.5g}')
    return bool(o) if isinstance(o, np.bool_) else o
def verdict(file, id, verdict, says, number=None, unit=None, inputs=None, assumed=(), numbers=None, why_this_test=None, would_change_it=None, leans=None, missing=None):
    f = pathlib.Path(file).resolve(); (HERE / 'results').mkdir(exist_ok=True)
    o = dict(id=id, verdict=verdict, leans=leans, number=number, unit=unit, says=says, why_this_test=why_this_test, inputs=inputs, assumed=list(assumed), missing=missing, would_change_it=would_change_it, numbers=numbers, file=str(f.relative_to(ROOT)), dial=dial, script_sha=hashlib.sha256(f.read_bytes()).hexdigest()[:12])
    (HERE / 'results' / f'{id}.json').write_text(json.dumps(_r({k: v for k, v in o.items() if v is not None}), indent=1, ensure_ascii=False) + '\n'); print(f'{id}: {verdict}. {says}')

# --- a ring of preloaded bolts under a tube, used by missing.py and bolts.py
E, Gm = 205e9, 79e9
def ring(n, R, t, h, w, kc, kb, Fp, missing, N, M, d=.015):
    """n bolts on radius R (m); wall t, ring height h and width w; kc: closed joint stiffness a bolt, kb: bolt alone; N: weight pressing down, M: overturning, pulling hardest at bolt 0. Returns bolt pulls over the working share and the stress in the wall just above the ring, both at the bolts."""
    m = np.arange(2, 40 * n); k = m / R; I = w * h ** 3 / 12; Sf = 1 / (1 / (E * I * k ** 4) + 1 / (Gm * w * h / 1.2 * k ** 2)); Sw = E * t * k / 2; th = 2 * PI * np.arange(n) / n; b = np.sinc(m * (.8 / n))  # each bolt's pull enters over 0.8 of a pitch
    Cj = np.array([np.sum(b * b * np.cos(m * a) / (Sf + Sw)) for a in th]) / (PI * R); Sj = np.array([np.sum(b * np.cos(m * a) * Sw / (Sf + Sw) * (1 + k * d) * np.exp(-k * d)) for a in th]) / (PI * R)
    ix = (np.arange(n)[:, None] - np.arange(n)[None, :]) % n; C, Sg = Cj[ix], Sj[ix]; miss = np.zeros(n, bool); miss[list(missing)] = True; mode = np.where(miss, 0, 1); T = np.stack([np.ones(n), np.cos(th), np.sin(th)])  # mode 0 free, 1 closed, 2 opened
    for it in range(100):
        A = np.zeros((n + 3, n + 3)); r = np.zeros(n + 3)
        for i in range(n):
            if mode[i] == 0: A[i, i] = 1
            else: A[i, :n] = C[i]; A[i, n:] = -T[:, i]; K = kc if mode[i] == 1 else kb; A[i, i] += 1 / K; r[i] = 0 if mode[i] == 1 else Fp * (1 - kb / kc) / kb
        A[n:, :n] = T; r[n] = -N; r[n + 1] = M / R; sol = np.linalg.solve(A, r); F = sol[:n]; u = sol[n:] @ T - C @ F; new = mode.copy()
        new[miss] = np.where(mode[miss] == 1, np.where(F[miss] < 0, 1, 0), np.where(u[miss] < 0, 1, 0)); g = ~miss; new[g] = np.where(mode[g] == 1, np.where(F[g] > Fp, 2, 1), np.where(u[g] < Fp / kc, 1, 2))
        if (new == mode).all(): break
        mode = new
    smooth = (F.mean() + 2 * (F * T[1]).mean() * T[1] + 2 * (F * T[2]).mean() * T[2]) * n / (2 * PI * R); return F, (Sg @ F + smooth) / t / 1e6
gap = lambda n, k: [(i - k // 2) % n for i in range(k)]
