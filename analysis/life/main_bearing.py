#!/usr/bin/env python3
"""One life for the main bearings, and every other number that was ever given for them, with the reason it differs. Writes main_bearing.json, which the nacelle files and the life files both quote.
Reads analysis/nacelle/bearings/results.json (bearing engineer), analysis/life/fatigue/summary.json (team model in turbulent wind), build/derived.json (where the rows stand). usage: python3 main_bearing.py"""
import json, os, math
H = os.path.dirname(os.path.abspath(__file__)); j = lambda p: json.load(open(os.path.join(H, p))); R = j('../nacelle/bearings/results.json'); A = j('fatigue/summary.json'); C = j('../edge/capacity.json')['main_bearing']; DR = j('../../build/derived.json')['bearings']['drawn']
v = lambda k: R[k]['value']; pair = lambda a, b: (a ** -1.125 + b ** -1.125) ** (-1 / 1.125)      # ISO 281: two rows that must both live
hand, lam = v('option_C_L10_hand_years'), v('option_C_L10r_years'); K = 'main_bearing_two_tapered_rows'; E, LI, AP = A['corrected']['lives'][K], A['corrected']['lives'].get(K + '_light_hub'), A['published']['lives']['main_bearing_as_published']; PUB = A['published']['lives'][K + '_light_hub']; C36 = C['team_C_MN_at_ref']['value']; gap = DR['rear_m'] - DR['front_m']
assert abs(C36 - v('mb1_C_N') / 1e6) < 0.05, 'capacity.json and the bearing engineer do not have the same rating'
steps = [('bearing engineer: lamina model, strip loads, hub as drawn', lam, 'analysis/nacelle/bearings/results.json'),
  ('hand rule of ISO 281 in place of the lamina model', hand, 'the same file. The lamina model credits line contact and preload; the hand rule does not'),
  ('loads of the team model in turbulent wind, every weight as drawn, hub with root steel %.0f t, on the corrected tower: THE NUMBER' % A['corrected']['hub_t'], E['life_years'], 'analysis/life/fatigue/lives.csv, %d wind seeds' % len(E['by_seed']))]
beside = [('the same rows with a hub of 190 t, weights and tower as published', PUB['life_years'], 'analysis/life/fatigue/lives.csv'), ('the bearings of the 2020 report, 28 MN, spherical rear row, 1.2 m apart', AP['life_years'], 'analysis/life/fatigue/lives.csv')]
earlier = [(53.0, '02:30, first rollers 150 x 300 mm, 69 t hub of the simulation deck, lamina model'), (38.0, 'rollers 160 x 360 mm, 190 t hub, lamina model'), (24.7, 'the same rows by hand, 190 t hub, one wind seed'), (23.6, 'the same, three wind seeds'), (12.6, 'the same with the hub side as drawn, 297 t, laid on the shaft by hand'), (9.8, 'the same with every weight as drawn. This is what made the bearing engineer enlarge the rows')]
def hub_for(t):   # hub mass for a target life, along the bearing engineer's hand table for this pair, shifted to our loads
    T = j('../nacelle/bearings/tables.json')['hub_mass_both_rows_by_hand']; m = sorted((float(k.split()[0]), y) for k, y in T.items()); f = lambda x: next(math.exp(math.log(y0) + (x - a) / (b - a) * math.log(y1 / y0)) for (a, y0), (b, y1) in zip(m, m[1:]) if a <= x <= b); k = E['life_years'] / f(min(400, max(69, A['corrected']['hub_t']))); x = 69.0
    while x < 400 and f(x) * k > t: x += .5
    return x
L = lambda s: [{'change': a, 'life_years': round(b, 1), 'file': f} for a, b, f in s]
out = {'life_years': E['life_years'], 'by_wind_seed': E['by_seed'], 'range_over_inputs': [E['low'], E['high']], 'range_from': [E['low_by'], E['high_by']], 'kind': 'computed',
  'what': f'basic rating life (ISO 281, 90 of 100 bearings reach it) of the two tapered rows together, {C36:.1f} MN each, {gap:.2f} m apart, every weight as drawn, team model in turbulent wind at the site',
  'why_this_one': 'the hand rule, because no maker has rated a ring with 160 mm rollers and the kinder lamina model has not been checked against a test of one; both rows, because either one stops the machine; the hub as drawn, because that is what the shaft carries',
  'with_a_190_t_hub_years': PUB['life_years'], 'hub_mass_for_25_years_t': round(hub_for(25)), 'lamina_model_over_hand': round(lam / hand, 2), 'steps': L(steps), 'beside_it': L(beside), 'numbers_from_before_04_00': [{'life_years': a, 'was': b} for a, b in earlier], 'why_those_are_gone': 'they were for rows of 26.75 MN. At 03:44 the bearing engineer enlarged them to 61 rollers of 160 x 500 mm on a 3.4 m circle'}
json.dump(out, open(os.path.join(H, 'main_bearing.json'), 'w'), indent=1)
for a, b, f in steps + beside: print(f'{b:6.1f} years  {a}  [{f}]')
print('hub mass for 25 years:', out['hub_mass_for_25_years_t'], 't;', E['low'], 'to', E['high'], 'years over the inputs')
