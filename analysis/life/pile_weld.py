#!/usr/bin/env python3
"""One weld, every sum: the ring weld of the pile at the seabed (z -30 m, 10 m outside), by the support designer, by the life engineer and with OpenFAST's load, on the same curve with the same factor.
Reads analysis/support/results*.json, analysis/life/fatigue/{summary.json, spectra_*.json, del.csv}, analysis/loads/design_loads.json. Writes pile_weld.json and pile_weld.csv, which every other file quotes.
usage: python3 pile_weld.py        by hand first: section modulus and the wind moment are worked out in the open below"""
import csv, json, math, os
H = os.path.dirname(os.path.abspath(__file__)); J = lambda p: json.load(open(os.path.join(H, p))); S = J('fatigue/summary.json'); OF = J('../loads/design_loads.json')['loads']['mudline_My']['damage_equivalent_range']['m4']['value_at_1e7_cycles']
YEARS, FACTOR, SEC = 25, 3, 25 * 8766 * 3600.0      # DNV: a weld under water that nobody can reach may use a third of its life
def section(wall_mm, od=10.0): t = wall_mm / 1000; return math.pi / 32 * (od ** 4 - (od - 2 * t) ** 4) / od, max(1, (wall_mm / 25) ** .2)   # m3, thickness factor on stress
def cycles(MPa): return 10 ** (11.764 - 3 * math.log10(MPa)) if MPa > 10 ** ((11.764 - 6) / 3) else 10 ** (15.606 - 5 * math.log10(MPa))        # DNV-RP-C203 curve D, sea water with zinc or aluminium blocks
def damage(rows, wall):  # rows: moment range in MNm, how many in 25 years
    W, th = section(wall); return sum(n / cycles(max(r / W * th, 1e-3)) for r, n in rows)
def shaped(del7, n=1e8, steps=1200):   # the support designer's spectrum: few large and many small ranges, falling off as exp(-x), 1e8 in all, scaled so that slope 4 and 1e7 cycles give del7
    x = [.02 + (i + .5) * 11.58 / steps for i in range(steps)]; p = [math.exp(-a) * 11.58 / steps for a in x]; k = (del7 ** 4 * 1e7 / (n * sum(a ** 4 * b for a, b in zip(x, p)))) ** .25; return [(k * a, n * b) for a, b in zip(x, p)]
def wind22(z, hub=150.0, s=241.94 / 284):   # fatigue moment of the 22 MW report at tower base and top, brought down with the cube of the diameter, then along the tower as a push at the hub plus a tilt from the rotor
    b, t, arm = 227.2 * s ** 3, 69.05 * s ** 3, (hub - z) / 135; return math.sqrt((b * b - t * t) * arm * arm + t * t)
wall = {'published': J('fatigue/spectra_published.json')['pile']['wall_mm'], 'corrected': J('fatigue/spectra_corrected.json')['pile']['wall_mm']}; R = {'published': J('../support/results_reference.json'), 'corrected': J('../support/results.json')}
ours7 = {r['machine']: float(r['del_MNm_1Hz']) * (SEC / 1e7) ** .25 for r in csv.DictReader(open(os.path.join(H, 'fatigue/del.csv'))) if r['load'].startswith('mudline') and r['slope'] == '4' and r['wind_m_s'] == 'life'}; NAME = {'published': 'published weights', 'corrected': 'drawn weights on the corrected tower'}
rows, out = [], {}
for k, w in wall.items():
    W, th = section(w); spec = [(r, n) for r, m, n in J(f'fatigue/spectra_{k}.json')['cycles']['pile_moment']]; fa = R[k]['waves']['damage']['wind_and_waves_fore_aft']; side = R[k]['waves']['damage'].get('side_point_at_our_welds') or {}; wave = R[k]['waves']['damage'].get('fore_aft_point', {}).get('weld_damage')
    wind = damage(shaped(wind22(-30)), w); wave = wave if wave is not None else fa.get('waves', 0); L, L2 = S[k]['lives']['pile_weld_mudline'], S[k]['lives']['pile_weld_side_waves']; o7 = ours7[NAME[k]]
    def add(who, load, m7, d, note): rows.append([k + f' pile, {w:.1f} mm', who, load, '' if m7 is None else round(m7, 1), float('%.3g' % d), float('%.3g' % (FACTOR * d)), float('%.3g' % (YEARS / FACTOR / d)), note])
    add('support designer', 'wind alone, 22 MW report brought down with size cubed', wind22(-30), wind, 'rebuilt here at the seabed')
    add('support designer', 'the same plus waves, two damages added', None, wind + wave, f"their own worst weld ahead is {fa['worst_weld']}: {fa['use']:.2f} lives with the factor 3 and {fa['driving']} for the hammer")
    add('life engineer', 'wind and waves together in time, team model', o7, L['damage_25_years'], f"{S[k]['seeds']} wind seeds, {L['by_seed'][0]} / {' / '.join(str(x) for x in L['by_seed'][1:])} years")
    add('life engineer', 'the same load size, spread as the support designer spreads it', o7, damage(shaped(o7), w), 'what the shape of the spectrum does')
    big = [(r * OF / ours7[NAME['published']], n) for r, n in spec]; add('loads of OpenFAST', 'wind and waves together, one seed of five minutes a wind speed', OF * o7 / ours7[NAME['published']], damage(big, w), 'our counted cycles stretched to the size OpenFAST gives on the published machine' + ('' if k == 'published' else '; OpenFAST has not run this pile, so the same stretch is assumed'))
    if side.get('damage'): add('support designer', 'waves from the side', None, side['damage'], f"weld under {side['under_can']}, damping 0.82 percent" + (' and the damper' if k == 'corrected' else ''))
    add('life engineer', 'waves from the side', None, L2['damage_25_years'], 'own spectrum method, analysis/edge/pile.mjs')
    out[k] = dict(wall_mm=w, section_modulus_m3=round(W, 3), thickness_factor=round(th, 3), wind_22MW_report_MNm=round(wind22(-30), 1), ours_wind_and_waves_MNm=round(o7, 1), years_ahead_ours=L['life_years'], years_ahead_by_seed=L['by_seed'], years_ahead_support_designer=float('%.3g' % (YEARS / FACTOR / (wind + wave))), years_side_ours=L2['life_years'], years_side_support_designer=float('%.3g' % (YEARS / FACTOR / side['damage'])) if side.get('damage') else None, years_ahead_with_openfast_load=float('%.3g' % (YEARS / FACTOR / damage(big, w))), quote=f"{L['life_years']:.0f} years ahead ({min(L['by_seed']):.0f} to {max(L['by_seed']):.0f} by wind seed), {L2['life_years']:.0f} years from the side")
head = ['pile', 'whose sum', 'load', 'moment range MNm (slope 4, 1e7 cycles)', 'life used in 25 years', 'with the factor 3', 'years', 'note']
with open(os.path.join(H, 'pile_weld.csv'), 'w', newline='') as fh: csv.writer(fh, lineterminator='\n').writerows([head] + rows)
out['openfast_MNm'] = OF; out['why_they_differ'] = 'Curve (DNV-RP-C203 D in sea water), thickness rule and factor 3 are the same in both. The load is not: the support designer takes wind alone from the 22 MW report and adds the damage of the waves, we run wind and waves together.'; json.dump(out, open(os.path.join(H, 'pile_weld.json'), 'w'), indent=1)
print(f'section by hand: 10 m x {wall["published"]:.1f} mm, W {section(wall["published"])[0]:.2f} m3; wind moment at -30 m: base {227.2 * (241.94 / 284) ** 3:.1f}, arm 180/135, gives {wind22(-30):.1f} MNm')
for r in rows: print(f'{r[0]:26s} {r[1]:18s} {r[2]:62s} {str(r[3]):>6s} MNm  used {r[4]:7.3f}  x3 {r[5]:7.3f}  {r[6]:7.1f} years  {r[7]}')
