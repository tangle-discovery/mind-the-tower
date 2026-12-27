#!/usr/bin/env python
"""Hand sum for the floor inside the bedplate with the oil unit of the main bearing on it.  python analysis/nacelle/floor_beams.py   Writes floor_beams.json.
Beams, places and lengths as in machine/parts/bedplate.py, floor(). The unit stands on two skid beams, y 838 and 1770, from x -1790 to 720 (machine/parts/services.py). Assumed: 3.1 t with oil (services' estimate), of it 0.95 t of oil in the tank between x -1660 and -360 and the rest spread evenly along the skids; 1.5 times its weight when the nacelle shakes; 2 kN/m2 of people and tools on the floor; S235. A weighed unit settles the first."""
import json, math
from pathlib import Path
E, g, dyn, live, fy = 210e3, 9.81, 1.5, 2e-3, 235 / 1.1
def sec(h, b, tf, tw): I = b * h ** 3 / 12 - (b - tw) * (h - 2 * tf) ** 3 / 12; return I, I / h * 2
def beam(L, loads, I, W, w=0.):
    """simply supported: loads [(from, to, N)], w N/mm all along; returns reactions, stress, sag at 200 stations"""
    n = 400; xs = [L * (i + .5) / n for i in range(n)]; q = [w + sum(F / (b - a) for a, b, F in loads if a <= x < b) for x in xs]; d = L / n; Rb = sum(k * x * d for k, x in zip(q, xs)) / L; Ra = sum(q) * d - Rb; V, M, m = Ra, 0., []
    for k in q: M += (V - k * d / 2) * d; V -= k * d; m.append(M)
    s = th = 0.; y = []
    for M in m: th += M / E / I * d; s += th * d; y.append(s)
    return Ra, Rb, max(m) / W, max(y[-1] * (i + 1) / n - v for i, v in enumerate(y))
Ic, Wc = sec(160, 82, 8, 6); Im, Wm = sec(200, 120, 12, 7); X = (-1750, -620, 620); N = {x: 0. for x in X}
for kg, x0, x1 in ((950, -1660, -360), (2150, -1790, 720)):                                                             # lever rule along the skid, bay by bay
    for i in range(1000): x = min(max(x0 + (x1 - x0) * (i + .5) / 1000, X[0]), X[-1]); a, b = (X[0], X[1]) if x < X[1] else (X[1], X[2]); N[a] += kg * g / 1000 * (b - x) / (b - a); N[b] += kg * g / 1000 * (x - a) / (b - a)
out, inner, half = {}, {}, {-1750: 1130 / 2 + 340, -620: 1185, 620: 1135}
for x, F0 in N.items():
    L = math.sqrt(2490 ** 2 - x * x) - 682; F = F0 * dyn; pts = [min(max(y - 682, 0), L - 41) for y in (838, 1770)]; Ra, Rb, sig, sag = beam(L, [(p_ - 34, p_ + 34, F / 2) for p_ in pts], Ic, Wc, live * half[x]); inner[x] = Ra; out[f'cross beam at x {x}'] = dict(length_mm=round(L), carries_kN=round(F / 1e3, 1), stress_MPa=round(sig), sag_mm=round(sag / 1, 2), on_the_lip_kN=round(Rb / 1e3, 1), on_the_long_beam_kN=round(Ra / 1e3, 1))
L = 2 * math.sqrt(2490 ** 2 - 620 ** 2); c = L / 2
for nm, (I, W) in (('long beam at y 620, 200 deep', (Im, Wm)), ('long beam as first drawn, 160 deep', sec(160, 120, 10, 7))): Ra, Rb, sig, sag = beam(L, [(c + x - 20, c + x + 20, R) for x, R in inner.items()], I, W, live * 620); out[nm] = dict(length_mm=round(L), stress_MPa=round(sig), sag_mm=round(sag, 1), feet_kN=[round(Ra / 1e3, 1), round(Rb / 1e3, 1)], first_swing_Hz=round(math.sqrt(g * 1e3 / (sag / dyn)) / 2 / math.pi, 1))
r = dict(source='analysis/nacelle/floor_beams.py', kind='computed by hand; weights and factors assumed, see the head of the script', allowed_MPa=round(fy), beams=out); Path(__file__).with_name('floor_beams.json').write_text(json.dumps(r, indent=1))
for k, x in out.items(): print(k, x)
