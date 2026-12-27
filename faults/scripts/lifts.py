#!/usr/bin/env python3
"""What hangs on what, and what fits through which hole. Reads build/machine/*.npz with numpy only.   python3 faults/scripts/lifts.py
Sizes are measured on the solids; weights from machine/WEIGHT.md; shackle sizes from the Crosby G-2130 table (bow bar and pin, mm)."""
import math, pathlib, re
import numpy as np
R = pathlib.Path(__file__).resolve().parents[2]; Z = {}
CROSBY = {35: (52.8, 58.4), 55: (66.5, 70.0), 85: (76.0, 82.5)}            # t: bow bar, pin; page 79 of the 2017 catalogue, metric; 35 t from the inch table
def rows(sub, rx, shift=(0, 0, 144386)):
    if sub not in Z: d = np.load(R / f'build/machine/{sub}.npz'); Z[sub] = {k: d[k] for k in ('names', 'V', 'AT', 'voff', 'aoff')}
    d = Z[sub]
    for k, n in enumerate(d['names']):
        if re.search(rx, str(n)):
            v = d['V'][d['voff'][k]:d['voff'][k + 1]]; yield str(n), v, [v @ a[:3, :3].T + a[:3, 3] - np.array(shift) for a in d['AT'][d['aoff'][k]:d['aoff'][k + 1]]]
def box(sub, rx, shift=(0, 0, 144386)): p = np.concatenate([w for _, _, W in rows(sub, rx, shift) for w in W]) if any(True for _ in rows(sub, rx, shift)) else None; return None if p is None else (p.min(0), p.max(0))
w = lambda b: ' '.join(f'{x:.0f}..{y:.0f}' for x, y in zip(*b))
print('1. The door')
d = box('tower', '^door_leaf$', (0, 0, 0)); deck = box('foundation', '^deck_grating_inner$', (0, 0, 0)); st = [n for s in ('tower', 'foundation') for n, _, _ in rows(s, 'stair|^door_landing')]
print(f'   leaf begins at {d[0][2]/1000:.2f} m, platform at {deck[1][2]/1000:.2f} m, step {(d[0][2]-deck[1][2])/1000:.2f} m, stairs drawn: {st or "none"}')
print('2. The lift at sea')
nac, xn, hub, xh = 824.7, 3.51, 246.7, 12.03; m = nac + hub; x = (nac * xn + hub * xh) / m
print(f'   nacelle and hub {m:.0f} t (WEIGHT.md), centre {x:.2f} m upwind of the tower axis; the hub alone taken at its centre, 12.03 m')
for sub, rx in (('bedplate', '^lifting_shackle$'), ('hub', '^hub_lifting_shackle$')):
    for n, v, W in rows(sub, rx): print(f'   {n}: {len(W)} of them, size {" x ".join(f"{q:.0f}" for q in v.max(0)-v.min(0))} mm, at x', sorted({round(float(p[:, 0].mean())/1000, 2) for p in W}), 'm')
print('   cast lugs of the bedplate (LUGS in machine/parts/bedplate.py): x +2.48 and -3.74 m, y 1.95 and 1.32 m; the centre of weight lies', f'{x-3.74:.2f} m outside the front pair')
print(f'   two shackles of 55 t carry 110 t, that is {m/110:.1f} times too little; the drawn bar 52 and pin 62 belong to 35 t, not 55:', CROSBY)
print('3. The transformer and the hatch')
t = box('electrical', '^tank_cover$'); h = box('access', '^hatch_leaf$'); c = box('cover', '^belly_hatch_leaf$'); r = box('electrical', '^transformer_rail$'); a, b = sorted((t[1] - t[0])[:2]); L, B = sorted((h[1] - h[0])[:2])[::-1]
fit = [q for q in range(91) if b * math.cos(math.radians(q)) + a * math.sin(math.radians(q)) <= L and b * math.sin(math.radians(q)) + a * math.cos(math.radians(q)) <= B]
print(f'   tank cover {a:.0f} x {b:.0f}, hatch leaves {L:.0f} x {B:.0f} (belly {w(c)}); turns that fit: {fit or "none"}'); print(f'   rails x {r[0][0]:.0f}..{r[1][0]:.0f}, tank y {t[0][1]:.0f}..{t[1][1]:.0f}, hatch x {h[0][0]:.0f}..{h[1][0]:.0f} y {h[0][1]:.0f}..{h[1][1]:.0f}')
print('4. The crane in the nacelle')
dr = [v.max(0) - v.min(0) for _, v, _ in rows('access', '^hoist_rope_on_drum$')][0]; turns = round(max(dr[0], 0) / 15) if dr[0] < 400 else 17
D = .32 + .011; full = 27; print(f'   rope on the drum drawn {dr.round()} mm; grooves {full} at 15 mm, one layer (flange 20 mm): {full*math.pi*D:.0f} m of rope at most, four falls: {full*math.pi*D/4:.1f} m of travel')
s = box('access', '^crane_buffer$'); mid = 6000; print(f'   end stops at x {s[1][0]:.0f}, truck with buffer 1042 mm each way: the hook gets to x {s[1][0]-80-1042:.0f}'); o = [np.hypot(p[:, 0], p[:, 1]).max() for _, _, W in rows('foundation', '^deck_rail_top_tube$', (0, 0, 0)) for p in W]; print(f'   railing of the platform below stands at radius {max(o):.0f}')
print('5. Signs on their heads')
import collections; C = collections.Counter()
for n in ('exit_sign', 'anchor_point_label', 'floor_load_sign', 'hatch_gate_sign'):
    d_ = Z['access']
    for k, q in enumerate(d_['names']):
        if str(q) == n: C[n] += sum(a_[2, 1] < -.9 for a_ in d_['AT'][d_['aoff'][k]:d_['aoff'][k + 1]])
print('  ', dict(C))
print('6. The step from the boat. https://www.carbontrust.com/sites/default/files/documents/resource/public/Design_for_recommended_boat_landing_geometry.pdf')
n = np.array([1, -1, 0]) / 2 ** .5; t_ = np.array([1, 1, 0]) / 2 ** .5
tb = [p[(p[:, 2] > -500) & (p[:, 2] < 7000)] for _, _, W in rows('foundation', '^fender_tube$', (0, 0, 0)) for p in W]; tb = [p for p in tb if len(p)]; ld = np.concatenate([p for _, _, W in rows('foundation', '^boat_ladder_section$', (0, 0, 0)) for p in W])
# the straight part of a tube has few corners; its two ends are bent back, so the face is the largest reach outwards between the bends
f = max(float((p @ n).max()) for p in tb); c = [float((p @ t_).mean()) for p in tb]; r = float((ld @ n).max() + (ld @ n).min()) / 2; print(f'   front of the bumpers {f:.0f} from the axis, middle of the rungs {r:.0f}: {f-r:.0f} mm; recommended 850, common 770 (Carbon Trust, OWA); bumpers {abs(c[0]-c[1]):.0f} apart; ladder from {ld[:,2].min()/1000:.1f} to {ld[:,2].max()/1000:.1f} m')
