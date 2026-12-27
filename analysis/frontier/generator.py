#!/usr/bin/env python3
"""rows: rollers-in-the-gap, honnef-moving-poles
The pull across the air gap of our own generator: how hard it grabs, and what it would take to hold the gap with motors in place of steel."""
from fr import *
import csv
g_ = {k: v['value'] for k, v in read('analysis/nacelle/generator/results.json').items() if isinstance(v, dict) and 'value' in v}; mu0 = 4e-7 * PI
Rs, gap, hm, Lst = g_['stator_outer_radius_mm'] / 1e3, g_['air_gap_mm'] / 1e3, g_['magnet_height_mm'] / 1e3, g_['stack_length_mm'] / 1e3; p, Q = int(g_['poles'] / 2), int(g_['slots']); parts = {r['id']: r for r in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}; mass = lambda *i: sum(float(parts[k]['mass_kg']) * float(parts[k]['qty']) for k in i) / 1e3
w = D['rating']['rated_omega_rad_s']; geff = gap + hm / 1.05; B1 = g_['gap_field_fundamental_T']
# --- rollers: the grab against what guides hold, with and without a stop
ks = g_['ump_stiffness_no_load_MN_per_mm']; kh = PI * Rs * Lst * (B1 ** 2 / 2 / mu0) * .8 * 2 / geff / 1e9
def pull(x): # MN at offset x mm, growing as the gap closes: both sides of the ring, local gap
    th = np.linspace(0, 2 * PI, 721); ge = geff * 1e3 - x * np.cos(th); b = B1 * geff * 1e3 / ge; return abs(trapz(b * b / 4 / mu0 * np.cos(th), th)) * Rs * Lst / 1e6
stops = {pl: pull(pl / 2) for pl in (1., 1.5)}; none = pull(gap * 1e3); guide = none / (gap * 1e3); wide = g_['slot_width_mm']; nr = 4; per = stops[1.5] / 2 * 1.0; rd, rl = .12, .10  # roller let into the rotor through the hand hole: 120 mm across, 100 mm long, assumed
c_len = rl - wide / 1e3; load = per * 1e6; press = math.sqrt(load * 100e9 / (PI * rl * rd / 2)) / 1e6 / math.sqrt(1.0); press_slot = math.sqrt(load * 100e9 / (PI * c_len * rd / 2)) / 1e6
verdict(__file__, 'rollers-in-the-gap', 'agrees' if none > 4 * stops[1.5] else 'disagrees', f"With the 1.5 mm of play the patent leaves, our rotor can lean {.75} mm and is pulled aside with {stops[1.5]:.2f} MN, the weight of {stops[1.5] * 1e3 / G:.0f} tonnes. With no stop it runs on until it touches, and then holds with {none:.1f} MN, {none * 1e3 / G:.0f} tonnes. The roller must be longer than our {wide:.0f} mm slot, which is nearly as wide as the {g_['tooth_width_mm']:.0f} mm tooth.",
  number=none * 1e3 / G, unit='t to pull it off again', inputs={'pull': f'no load field, finite element stiffness {ks:.3f} MN/mm beside our hand value {pull(1):.3f}', 'gap_mm': gap * 1e3}, assumed=['iron not saturated on the closing side, so the last figure is an upper one', f'a roller {rd * 1e3:.0f} mm across and {rl * 1e3:.0f} mm long would press {press:.0f} MPa on the tooth, {press_slot:.0f} while it bridges a slot'],
  numbers={'pull_MN_at_offset_mm': {x: pull(x) for x in (.5, .75, 1, 2, 5, gap * 1e3)}, 'steadying_stiffness_needed_MN_per_mm': guide, 'roller_pressure_MPa': [press, press_slot]})
# --- Honnef: hold the gap with motors. Tonnes saved against tonnes and watts added
frame_t = float(parts['stator_frame']['mass_kg']) / 1e3; allow = .2 * gap * 1e3; need = g_['rotor_yoke_magnetic_minimum_mm'] / g_['rotor_yoke_plus_rim_mm']; rimt = mass('rotor_rim'); front = {k: parts[k] for k in ('rotor_plate', 'stator_frame')}; box = float(front['rotor_plate']['mass_kg']) / 1e3; fr = frame_t
rows = []
for keep in (.35, .5, .7): # share of the carrying steel that must stay for torque and weight when it no longer has to keep the ring round
    saved = rimt * (1 - need) + (box + fr) * (1 - keep)
    for unit_kg in (300, 600, 1200): rows.append(dict(steel_kept=keep, kg_per_pole_group=unit_kg, saved_t=saved, added_t=40 * unit_kg / 1e3, net_t=saved - 40 * unit_kg / 1e3))
force = g_['radial_stress_kPa'] * 1e3 * 2 * PI * Rs * Lst / 40; f1 = w / 2 / PI; amp = allow / 1e3; kW = 40 * force * amp * 2 * PI * f1 * 2 / PI / 1e3 / .6; net = [r['net_t'] for r in rows]; stiff = ks * 1e9 / 40
verdict(__file__, 'honnef-moving-poles', 'agrees' if min(net) > 60 else 'disagrees' if max(net) < 60 else 'cannot say', f"On our machine poles on motors would save {min(net):.0f} to {max(net):.0f} tonnes net out of {g_['active_mass_t'] + box + fr + mass('rotor_rim') - g_['rotor_yoke_and_rim_mass_t']:.0f}, for about {kW:.0f} kW of drive power. That is {'more' if min(net) > 60 else 'at best more' if max(net) > 60 else 'less'} than the 60 tonnes we set as worth a second look" + ('.' if min(net) > 60 or max(net) < 60 else ', and it hangs on how much of the frame must stay for torque and weight.'),
  number=float(np.median(net)), unit='t saved, middle case', inputs={'masses': 'cad/nacelle/parts.csv', 'pull_per_pole_group_kN': force / 1e3, 'groups': 40}, assumed=['35 to 70 percent of the rotor box and stator frame must stay for torque and weight', '300 to 1200 kg per pole group for motor, guide and lock', 'motors work against the full pull once a turn over a fifth of the gap at 60 percent efficiency', 'cost and the 40 new things that can jam not counted'], would_change_it='a frame designed for torque alone', numbers={'cases': rows, 'rim_t': rimt, 'rotor_box_t': box, 'stator_frame_t': fr})
