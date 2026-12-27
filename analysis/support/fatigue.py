#!/usr/bin/env python
"""Fatigue of the ring welds in pile, transition piece and tower: how hard the machine rocks, how often, and what each weld makes of it.
Two loads that know nothing of each other, waves inside both, and the worse one counts (demand.py):
  own     our OpenFAST turbulence runs, analysis/loads/fatigue_bins.csv: damage by wind speed at three slopes, from which size, shape and number of the cycles are worked back, no cycle count assumed
  scaled  the 22 MW report's life totals at tower base and pile, brought down to this rotor
Weld lines: DNVGL-RP-C203 (2016) in sea water with cathodic protection, curve D as welded, curve C1 ground flush on both sides; plates that do not meet edge to edge pay by its eq. 3.3.5.
Writes results.json[fatigue] and fatigue_two_loads.csv; compare.py and sizing read the same functions."""
import csv
from common import *
LINES = {False: dict(name='D', a3=11.764, a5=15.606, k=.20, d0=.05), True: dict(name='C1', a3=12.049, a5=16.081, k=.10, d0=0.0)}  # table 2-2 page 24, table 3-1 page 41, table A-5 page 99 (rules.json 3.1, 3.4)
DRIVEN, DRIVEN_FLANGE, FACTOR = .10, .40, 3.0  # share of the life the hammer takes: shell welds 0.05 to 0.13 in print, a flange weld hammered on directly 0.3 to 0.4 (rules.json 17.2, 17.3); life factor for a weld nobody can look at
def scf(od, t, T, ground, offset): b = math.log10(od / t); b = 1.5 - 1 / b + 3 / b ** 2; return max(1.0, 1 + 6 * ((T - t) / 2 + offset - LINES[ground]['d0'] * t) / t / (1 + (T / t) ** b))  # eq. 3.3.5, page 46, with no length to spread over: slightly harsh
def ring_welds(L):
    """Every ring weld from the pile's foot to the tower base joint: height, width, thinner and thicker wall, ground flush or not. A weld is ground when either can beside it asks for it."""
    out = []; e = L['G']['ring_weld_offset_mm'] / 1000
    for part, cans, top in (('pile', L['pile_cans'], L['flanges'][0]['lo']), ('transition piece', L['tp_cans'], L['flanges'][1]['lo'])):
        for a, b in zip(cans, cans[1:]): t, T = sorted((a['t'], b['t'])); g = bool(a.get('ground') or b.get('ground')); out.append(dict(id=b['id'], part=part, z=b['z0'], od=b['od0'], t=t, T=T, ground=g, scf=scf(b['od0'], t, T, g, e), driven=DRIVEN if part == 'pile' else 0.0))
        c = cans[-1]; g = bool(c.get('ground')); out.append(dict(id=f"{c['id']} to flange", part=part, z=c['z1'], od=c['od1'], t=c['t'], T=c['t'], ground=g, scf=scf(c['od1'], c['t'], c['t'], g, e), driven=DRIVEN_FLANGE if part == 'pile' else 0.0))
        if part == 'transition piece': c = cans[0]; out.append(dict(id=f"flange to {c['id']}", part=part, z=c['z0'], od=c['od0'], t=c['t'], T=c['t'], ground=bool(c.get('ground')), scf=scf(c['od0'], c['t'], c['t'], bool(c.get('ground')), e), driven=0.0))
    return out
def tk(t, ground): return max(1.0, t * 1000 / 25) ** LINES[ground]['k']
def damage(R, n, w, turn=None):  # R N m, n cycles in the life. turn: share of the bending that this side of the ring sees
    q = LINES[w['ground']]; S = R / (ring(w['od'], w['t'])[1] / (w['od'] / 2)) / 1e6 * w['scf'] * tk(w['t'], w['ground']); one = lambda S: float(np.sum(n * np.where(S > 10 ** ((q['a3'] - 6) / 3), S ** 3 / 10 ** q['a3'], S ** 5 / 10 ** q['a5']))); return one(S) if turn is None else float(np.mean([one(S * abs(math.cos(a))) for a in turn]))
def life_used(w, Dm): return max(damage(R, n, w) for R, n in Dm.cycles(w['z']).values())  # wind and waves from one side, no factor in it
def with_factors(w, Dm): return FACTOR * life_used(w, Dm) + w['driven']
def tower_weld(od, t, T, Dm, z):  # ring welds in the air: EN 1993-1-9 category 90, wall over 25 mm, partial factor 1.15, no cut-off; a step in thickness pays by the same standard's offset factor (table 8.3; rules.json 3.3)
    k = 90 * min(1, 25 / (t * 1e3)) ** .2 / 1.15 / (1 + 6 * (T - t) / 2 / t * t ** 1.5 / (t ** 1.5 + T ** 1.5)) * .4 ** (1 / 3); W = ring(od, t)[1] / (od / 2); return max(float(np.sum(n * np.where((S := R / W / 1e6) > k, (S / k) ** 3, (S / k) ** 5) / 5e6)) for R, n in Dm.cycles(z).values())
if __name__ == '__main__':
    from demand import Demand
    L = layout(); Dm = Demand(L); W = ring_welds(L); rows = []; out = {}; rose = np.linspace(0, math.pi, 90, endpoint=False)
    for w in W:
        C = Dm.cycles(w['z']); d = {k: damage(*C[k], w) for k in C}; rows.append(dict(weld=w['id'], part=w['part'], z_m=round(w['z'], 2), wall_mm=round(w['t'] * 1e3, 2), wall_beside_mm=round(w['T'] * 1e3, 2), line=LINES[w['ground']]['name'], offset_factor=round(w['scf'], 3), range_own_MNm=round(Dm.equivalent(w['z'], 'own') / 1e6, 1) if 'own' in C else '', range_scaled_MNm=round(Dm.equivalent(w['z'], 'scaled') / 1e6, 1), lives_own=round(d['own'], 3) if 'own' in d else '', lives_scaled=round(d['scaled'], 3), lives_with_factor_3_and_driving=round(FACTOR * max(d.values()) + w['driven'], 3), lives_wind_from_all_sides_alike=round(max(damage(*C[k], w, rose) for k in C), 3)))
    with open(csv_path('fatigue_two_loads'), 'w', newline='') as fh: w_ = csv.DictWriter(fh, rows[0]); w_.writeheader(); w_.writerows(rows)
    for part in ('pile', 'transition piece'):
        r = [x for x in rows if x['part'] == part]; b = max(r, key=lambda x: x['lives_with_factor_3_and_driving']); out[part.replace(' ', '_')] = dict(b, welds=len(r), ground=sum(x['line'] == 'C1' for x in r), welds_over=sum(x['lives_with_factor_3_and_driving'] > 1 for x in r), welds_over_without_any_factor=sum(max(x['lives_own'] or 0, x['lives_scaled']) > 1 for x in r))
        print(f"{part:17s} worst weld {b['weld']} at {b['z_m']} m, wall {b['wall_mm']} mm, line {b['line']}: own load {b['range_own_MNm']} MN m gives {b['lives_own']} lives, scaled {b['range_scaled_MNm']} gives {b['lives_scaled']}, no factor; with life factor 3 and driving {b['lives_with_factor_3_and_driving']}; {out[part.replace(' ', '_')]['welds_over']} of {len(r)} welds over; wind from all sides alike, no factor {b['lives_wind_from_all_sides_alike']}")
    tw = []
    for i, S_ in enumerate(L['sections']):
        c = S_['cans']; tw += [(tower_weld(b['od0'], min(a['t'], b['t']), max(a['t'], b['t']), Dm, b['z0']), b['id'], b['z0'], min(a['t'], b['t'])) for a, b in zip(c, c[1:])] + [(tower_weld(q['od0'] if e == 'z0' else q['od1'], q['t'], q['t'], Dm, q[e]), f"{q['id']} to flange", q[e], q['t']) for q, e in ((c[0], 'z0'), (c[-1], 'z1'))]
    b = max(tw); out['tower'] = dict(weld=b[1], z_m=b[2], wall_mm=b[3] * 1e3, lives=b[0], welds=len(tw), welds_over=sum(x[0] > 1 for x in tw), line='EN 1993-1-9 category 90, partial factor 1.15'); print(f"tower: worst ring weld {b[1]} at {b[2]:.1f} m, wall {b[3] * 1e3:.1f} mm, {b[0]:.2f} lives with the partial factor 1.15; {out['tower']['welds_over']} of {len(tw)} over")
    w = max((w for w in W if w['part'] == 'pile' and 'flange' not in w['id']), key=lambda w: with_factors(w, Dm)); base = life_used(w, Dm); C = Dm.cycles(w['z']); g = max(C, key=lambda k: damage(*C[k], w))
    push = [('wind and waves always from one side', 'harsh', max(damage(*C[k], w, rose) for k in C) / base, 'share of the damage left if they came from every side equally, the kindest wind rose there is'),
            ('life factor 3, because nobody can look at the weld', 'harsh', 1 / FACTOR, 'without it'), ('hammer damage 0.10', 'harsh', None, 'adds 0.10 of a life, 0.40 at the flange that is hit'),
            ('our load for 3 to 7 m/s is the load at 8 m/s', 'harsh', damage(*Dm.cycles(w['z'], calm=.6)['own'], w) / damage(*C['own'], w) if 'own' in C else None, 'if ranges below 8 m/s were 0.6 as big'),
            ('five minutes of one random sea and wind per wind speed', 'either way', None, 'the standard asks for six times ten minutes'), ('soil damping left out of the runs', 'harsh, small', None, 'the turning rotor damps this direction far more than the soil does'),
            ('starts, stops and idling left out', 'kind', None, 'nobody ran them'), ('zinc or aluminium keeps the steel from rusting for 25 years', 'kind', None, 'bare steel in sea water has no kind part of the curve'), ('clean plates, offset at the ring welds as drawn', 'kind', None, f"{L['G']['ring_weld_offset_mm']:.0f} mm on the drawing")]
    out['which_way_it_pushes'] = [dict(assumption=a, side=b, damage_times=c, meaning=d_) for a, b, c, d_ in push]; out['at_the_mud_line'] = dict(z_m=w['z'], **{f'{k}_MNm': Dm.equivalent(L['zmud'], k) / 1e6 for k in Dm.cycles(L['zmud'])}, wave_part_MNm=Dm.wave_range(L['zmud']) / 1e6, report_22MW_straight_MNm=380.4 * (L['s'] * 241.94 / 284) ** 3); out['at_the_tower_base'] = dict(**{f'{k}_MNm': Dm.equivalent(L['tb'], k) / 1e6 for k in Dm.cycles(L['tb'])}, wave_part_MNm=Dm.wave_range(L['tb']) / 1e6, report_22MW_straight_MNm=227.2 * (L['s'] * 241.94 / 284) ** 3)
    print('mud line', {k: round(v, 1) for k, v in out['at_the_mud_line'].items()}, 'tower base', {k: round(v, 1) for k, v in out['at_the_tower_base'].items()}); [print(f"  {a}: {b}" + (f', damage times {c:.2f} {d_}' if c else f' ({d_})')) for a, b, c, d_ in push]; save('fatigue', out)
