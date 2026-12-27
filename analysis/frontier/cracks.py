#!/usr/bin/env python3
"""rows: blade-that-breathed, did-they-know-it-was-cracked
Air through a crack, and a crack backwards in time. Hand sums with every guess swept."""
from fr import *
from itertools import product
IN, PSI, LB = .0254, 6894.76, .45359
# 1. Boeing's leak law m = 2.7e-3 t^-.25 sigma^1.65 l^1.90 dP^.5 was fitted to nine to twenty four inch cracks. Does plain physics give those powers?
# Our model: an elliptical slit in a wide plate opens by 4 sigma a / E at its middle; air goes through it with entry loss and wall friction.
RHO, MU, E = 1.2, 1.8e-5, 206e9
def leak(t, sig, l, dp, n=60, rough=0.0):
    a = l / 2; x = (np.arange(n) + .5) / n * a; w = 4 * sig / E * np.sqrt(a * a - x * x) + rough; u = np.full(n, 10.)
    for _ in range(80):
        Re = RHO * u * 2 * w / MU; f = np.where(Re < 2300, 96 / np.maximum(Re, 1e-6), .316 / np.maximum(Re, 1) ** .25 * 1.0); u = .5 * u + .5 * np.sqrt(2 * dp / RHO / (1.5 + f * t / (2 * w)))
    return 2 * float(np.sum(RHO * u * w) * a / n)
S0, L0, T0, P0 = 10e3 * PSI, 15 * IN, .375 * IN, 1.0 * PSI  # middle of the likely test range; stress in ksi, crack in inches, wall in inches, pressure one psi
def power(k, r=1.3, **o):
    b = dict(t=T0, sig=S0, l=L0, dp=P0) | o; hi, lo = dict(b), dict(b); hi[k] *= r; lo[k] /= r; return math.log(leak(**hi) / leak(**lo)) / (2 * math.log(r))
rows = [(s_, p_, {k: power(k, sig=s_ * 1e3 * PSI, dp=p_ * PSI) for k in ('t', 'sig', 'l', 'dp')}) for s_ in (3, 5, 10, 15) for p_ in (.1, .5, 1, 2)]
mid = {k: float(np.median([r[2][k] for r in rows])) for k in ('t', 'sig', 'l', 'dp')}; rng = {k: (min(r[2][k] for r in rows), max(r[2][k] for r in rows)) for k in mid}; pub = dict(t=-.25, sig=1.65, l=1.90, dp=.5)
near = {k: rng[k][0] - .1 <= pub[k] <= rng[k][1] + .1 for k in pub}
# the same idea on this tower: sealed at 500 Pa over the outside, crack across the wall at the base weld
t_ = 0.045; sig_op = 60e6; Kc = (90e6, 130e6); crit = [2 * (K / (1.5 * sig_op)) ** 2 / PI for K in Kc]  # Kc of S355 weld at -10 C, 90 to 130 MPa root m, assumed; peak stress 1.5 times working stress
flows = {round(l, 2): leak(t_, sig_op, l, 500) for l in (.1, .2, .4, .8, crit[0])}; vol = PI / 4 * 8.5 ** 2 * 130; seen = lambda turnover, rough=0.: float(next((l for l in np.linspace(.02, 6, 1200) if leak(t_, sig_op, l, 500, rough=rough) > .01 * turnover * vol * RHO / 3600), 6.))
one = {(q, r): seen(q, r * 1e-3) for q in (.1, .5, 2) for r in (0, .05, .1)}; best, base = min(one.values()), one[(.5, 0)]; ok = best < .5 * crit[0]
verdict(__file__, 'blade-that-breathed', 'agrees' if max(one.values()) < .5 * crit[0] else 'disagrees' if min(v for (q, r), v in one.items() if r == 0) > crit[0] else 'cannot say',
  f"On our tower the trick comes too late: with the inside held 500 Pa over the outside, a crack in the base weld must be {base:.1f} m long before it takes one percent of the purge air, and the steel may tear from {crit[0]:.1f} m. The wall is thick and little stressed, so the slit stays closed. Boeing's blades were thin and hard worked.",
  number=base, unit='m of crack before the leak shows', inputs={'slit': 'elliptical opening 4 sigma a / E, entry loss 1.5, laminar or smooth wall friction', 'tower': 'wall 45 mm, working stress 60 MPa at the base weld, 500 Pa inside, volume 7400 m3'},
  assumed=['one percent of the purge air is the least that a pair of flow meters can tell apart; purge of 0.1, 0.5 and 2 tower volumes an hour tried', 'a clean crack closes when unloaded; a rusted one that stands 0.05 or 0.1 mm open tried as well', 'steel toughness 90 to 130 MPa root metre at -10 C, 1.5 stress peak at the weld'],
  would_change_it='a crack held open by rust: then it shows at about ' + f"{one[(.5, .1)]:.1f} m", why_this_test='The row says a hollow tower could still use the idea. Boeing\'s formula has no units in the page we have, so we worked the flow from the slit.',
  numbers={'crack_seen_m_by_purge_per_hour_and_gap_mm': {f'{q}, {r}': v for (q, r), v in one.items()}, 'critical_crack_m': crit, 'flow_kg_s_by_crack_m': flows, 'powers_ours_at_blade_like_conditions': mid, 'powers_range': rng, 'powers_boeing': pub})
# 2. Smith-Putnam: 247 000 turns between 3 and 26 March 1945, cracked through more than 90 percent at the end. How long was the crack on the first day?
def back(S, W, end=.9, N=247000, C=5.21e-13, m=3, shape='edge'):
    per = 2 * (W + .6 * W) if shape == 'box' else W; c = end * per; n = 0.; steps = 6000; cs = np.linspace(end * per, .001 * per, steps)
    for c1, c2 in zip(cs[:-1], cs[1:]):
        cm = (c1 + c2) / 2; r = cm / per; Y = math.sqrt(1 / math.cos(PI * min(r, .98) / 2)); dK = S * math.sqrt(PI * cm / 2) * Y; n += (c1 - c2) / 2 / (C * dK ** m) 
        if n >= N: return c2
    return 0.
tab = [(S, W, shape, back(S, W, shape=shape)) for S, W, shape in product((20, 30, 40, 50, 60, 80), (400, 500, 600, 700, 800), ('edge', 'box'))]; big = [r for r in tab if r[3] > 100]; share = len(big) / len(tab)
lim = {sh: max((S for S in np.arange(20, 81, 1) if back(S, 600, shape=sh) > 100), default=0) for sh in ('edge', 'box')}
m = lambda S: [back(S, w, shape=sh) for w in (400, 600, 800) for sh in ('edge', 'box')]
verdict(__file__, 'did-they-know-it-was-cracked', 'cannot say', leans='side_b' if share > .75 else 'neither', number=100 * share, unit='% of the cases need a crack over 100 mm on the first day',
  says=f"Run backwards from the break, the crack was already between {min(m(40)):.0f} and {max(m(40)):.0f} mm long on the first day if the stress range was 40 MPa, and over 100 mm at every range below about {min(lim.values()):.0f} MPa. That is long enough to see if anybody could look; whether the bulkhead hid it is not something a sum can say.",
  inputs={'law': 'da/dN = 5.21e-13 dK^3, one cycle a turn, 247 000 turns', 'swept': 'stress range 20 to 80 MPa, spar width 400 to 800 mm, crack across one face or round the whole box', 'end': '90 percent of the section'}, assumed=['one cycle a turn; gusts on top would shorten the time and make the first crack longer still', 'the stress range at the repair weld is not on file', 'finite width correction of a centre crack'],
  would_change_it='the stress range at the repair weld from the project\'s strain records', numbers={'first_day_crack_mm': [dict(range_MPa=a, width_mm=b, kind=c, mm=d) for a, b, c, d in tab if b in (400, 600, 800)], 'range_below_which_over_100mm': lim})
