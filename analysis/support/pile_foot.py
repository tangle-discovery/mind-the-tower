#!/usr/bin/env python
"""Can the foot of the pile crumple while it is hammered in, unseen? Two checks, no solver.
1. A dent that grows: at what cone resistance of the sand does a small dent in the foot start to grow with every blow. Screening method of Abadias and others, ISFOG 2025, paper 408 (issmge.org), equations 1, 2, 4, 5 and 7, after Nietiedt and Randolph. Soil presses on the slanted dent, the plate bends back, whichever is stronger wins.
2. A round ring under even pressure: 2 E / (D/t)^3, and its stiffness 10 E / (D/t)^3 (Randolph, IPA Newsletter 3(1), 2018, page 9).
Writes results.json[pile_foot]."""
from common import *
from buckling import fy
from scipy.optimize import brentq
SAND = {'medium to dense sand, Rotterdam piles found crumpled': 40.0, 'very dense sand, Valhall piles stopped short': 80.0}  # cone resistance in MPa, upper values, Randolph 2018 pages 4 and 7
def grows(D, t, dent, k=.65):
    """Cone resistance, MPa, at which a dent of this depth (m) begins to grow without end; how deep it is pressed just before; how high it reaches. k .65: a dent from the workshop, 1: from a boulder."""
    f = fy(t * 1e3) * 1e6; dp = .003 * D * (D / t) / 100  # dent at first yield: 0.3% of the width at D/t 100 (Randolph and others, ISFOG 2025, paper 226, page 2); in step with D/t is ours, a flat plate rule
    s = lambda d: .27 * k * D * (1 - math.exp(-.8 * d / D / .0065 * 2.1)); w = lambda d: s(d) / .4; Fp = .25 * (.8 * s(dent) / t) ** .4 * f * t * t; Fd = lambda d: 3.8 * Fp * (1 - math.exp(-5 * d / dp / 28 * 1.6)); slope = .72 * (dent / dp) ** -.28
    df = brentq(lambda d: slope * (d - dent) / dp * Fp - Fd(d), dent * (1 + 1e-9), dent + 80 * dp); q = lambda F, d: F / (.12 * w(d) * d) / 1e6; return q(Fd(df), df), df, s(df)  # the curve the paper plots. Its first step, soil weaker than first yield, would let a pile off far more kindly and does not match its own Figure 5-1
def ring_(D, t): return dict(collapse_pressure_kPa=2 * 205e9 / (D / t) ** 3 / 1e3, stiffness_MPa=10 * 205e9 / (D / t) ** 3 / 1e6)
def dent_for(D, t, qc, k=.65):  # smallest dent that this sand makes grow, m; None when even one of 3% of the width does not
    x = np.linspace(.0005, .03, 120) * D; v = [grows(D, t, d, k)[0] for d in x]; i = next((i for i, q in enumerate(v) if q <= qc), None); return None if i is None else 0.0 if i == 0 else float(x[i])  # 0: any dent at all
if __name__ == '__main__':
    L = layout(); D = L['od'](L['ztoe']); tol = .005 * D / 2; out = {}; pub = layout(design='reference'); depth = L['zmud'] - L['ztoe']; soil = .4 * 10.09 * depth
    q, d, _ = grows(10, .1, .03); print(f"their own example, 10 m and 100 mm with a 30 mm dent (their yield assumed 355, ours {fy(100)}): {q * 355 / fy(100):.0f} MPa at 355; printed curve about 77"); out['check_against_paper_MPa'] = q * 355 / fy(100)
    cases = dict(published_wall=(pub['od'](pub['ztoe']), pub['wall'](pub['ztoe'])), our_wall=(D, L['wall'](L['ztoe'])));
    if L.get('shoe'): cases['our_wall_with_shoe'] = (D, L['shoe']['t'])
    for n, (D_, t) in cases.items():
        q, df, sf = grows(D_, t, .005 * D_ / 2); r = ring_(D_, t); out[n] = dict(wall_mm=t * 1e3, D_over_t=D_ / t, dent_allowed_by_tolerance_mm=2.5 * D_, grows_in_sand_of_MPa=q, pressed_to_mm=df * 1e3, dent_height_m=sf, boulder_dent_height_m=grows(D_, t, .01 * D_, 1.0)[2], boulder_dent_1pct_grows_in_MPa=grows(D_, t, .01 * D_, 1.0)[0], **r, soil_at_rest_at_the_foot_kPa=soil, dent_that_grows_mm={k_: (lambda v: None if v is None else round(v * 1e3))(dent_for(D_, t, v_)) for k_, v_ in SAND.items()}); print(n, {a: round(b, 3) if isinstance(b, float) else b for a, b in out[n].items()})
    if L.get('shoe'): out['shoe'] = dict(L['shoe'], high_enough=L['shoe']['length'] >= out['our_wall_with_shoe']['boulder_dent_height_m'])
    out['stiffness_ratio_ours_to_published'] = ring_(*cases['our_wall'])['stiffness_MPa'] / ring_(*cases['published_wall'])['stiffness_MPa']; out['sand_MPa'] = SAND; save('pile_foot', out)
