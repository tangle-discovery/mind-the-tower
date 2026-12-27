"""Builds results.json: geometry first, then hand numbers, then finite element numbers where they exist."""
import json, math, os
import numpy as np
from design import *


def add(d, k, v, unit, kind, src, why):
    d[k] = dict(value=(round(v, 5) if isinstance(v, float) else v), unit=unit, kind=kind, **{'from': 'analysis/nacelle/generator/' + src if not src.startswith('NREL') else src}, why=why)


def geometry(g):
    d = {}
    mm = lambda k, v, kind, why, src='design.py': add(d, k, round(v * 1e3, 3), 'mm', kind, src, why)
    pub = 'NREL/TP-5000-75698 table 5-4'
    add(d, 'poles', 200, '-', 'published', pub, 'kept'); add(d, 'slots', 240, '-', 'published', pub, 'kept')
    add(d, 'segments', 20, '-', 'computed', 'design.py', '12 slots and 10 poles each, 18 degrees, split at mid slot so each carries 12 whole coils')
    mm('stack_length_mm', g['L'], 'published', 'kept, scaled with s', 'design.py')
    mm('air_gap_mm', g['gap'], 'published', 'rule: 1/1000 of the gap diameter')
    mm('stator_outer_radius_mm', g['r_so'], 'published', 'radius in the published STEP file')
    mm('slot_bottom_radius_mm', g['r_sb'], 'computed', 'stator outer radius minus slot depth')
    mm('stator_yoke_inner_radius_mm', g['r_si'], 'computed', 'laminated yoke only; the welded rim sits inside it')
    mm('magnet_inner_radius_mm', g['r_mi'], 'computed', 'stator outer radius plus gap'); mm('magnet_outer_radius_mm', g['r_mo'], 'computed', 'plus magnet height')
    mm('rotor_outer_radius_mm', g['r_ro'], 'published', 'yoke 63.62 plus rim 63.69 mm')
    mm('slot_depth_mm', g['hs'], 'computed', 'coil 12 strips high plus insulation, wedge and recess; published depth is 400.03')
    mm('slot_width_mm', g['bs_top'], 'computed', 'at the air gap; the tooth is parallel, so the slot narrows inwards')
    mm('slot_width_bottom_mm', g['bs_bot'], 'computed', 'at the slot bottom')
    mm('tooth_width_mm', g['bt'], 'published', 'kept, but now constant over the height so a finished coil slides on')
    mm('stator_yoke_mm', g['hys'], 'published', 'kept'); mm('rotor_yoke_plus_rim_mm', g['hyr'], 'published', 'kept, one steel ring in the field model')
    mm('magnet_height_mm', g['hm'], 'published', 'kept'); mm('magnet_width_mm', g['bm'], 'published', 'kept')
    add(d, 'magnet_grade', g['grade'], '-', 'computed', 'demag.py', 'same Br as the published N40, coercivity for heat and short circuit')
    add(d, 'turns_per_coil', g['Nc'], '-', 'computed', 'hand.py', 'line voltage stays inside the 3.3 kV converter class')
    add(d, 'strips_per_turn', g['n_sub'], '-', 'computed', 'em2d.py', 'two strips on each other, swapped in the link between paired coils'); add(d, 'layers_per_coil', g['Nc'] * g['n_sub'], '-', 'computed', 'design.py', 'strips on edge, one on the other in the radial direction')
    mm('strip_width_mm', g['w_strip'], 'computed', 'across the slot'); mm('strip_height_mm', g['h_strip'], 'computed', 'radial; kept low against eddy loss')
    mm('strip_corner_radius_mm', g['r_corner'], 'assumed', 'usual for drawn strip; the strip maker settles it')
    mm('strip_enamel_between_pair_mm', g['t_sub'], 'assumed', 'coating between the two strips of a turn'); mm('turn_insulation_mm', g['t_turn'], 'assumed', 'aramid paper and resin between strips; a surge test settles it')
    mm('ground_wall_insulation_mm', g['t_ground'], 'assumed', 'mica tape for 3.3 kV converter supply; a partial discharge test settles it')
    mm('slot_liner_mm', g['t_liner'], 'assumed', 'also the sliding clearance over the tooth, per side')
    mm('slot_bottom_pad_mm', g['t_bottom'], 'assumed', 'glass laminate'); mm('channel_under_wedge_mm', g['channel'], 'computed', 'air channel; keeps the wide strips out of the magnet field in the open slot', 'em2d.py'); mm('wedge_foot_width_mm', g['wedge_foot'], 'assumed', 'two feet of the wedge stand on the coil sides and hold them down')
    mm('wedge_height_mm', g['wedge_h'], 'assumed', 'glass laminate wedge in tooth grooves'); mm('wedge_groove_depth_mm', g['wedge_notch'], 'assumed', 'into each tooth side')
    mm('wedge_recess_mm', g['recess'], 'assumed', 'tooth top to wedge top')
    mm('coil_side_height_mm', g['cu_h'], 'computed', 'strips plus turn insulation'); mm('coil_side_width_mm', g['w_strip'] + 2 * g['t_ground'], 'computed', 'strip plus ground wall')
    mm('mid_slot_gap_bottom_mm', g['bs_bot'] - 2 * (g['cu_x0'] + g['cu_w'] + g['t_ground']), 'computed', 'between neighbouring coils at the slot bottom')
    mm('mid_slot_gap_top_mm', g['bs_top'] - 2 * (g['cu_x0'] + g['cu_w'] + g['t_ground']), 'computed', 'between neighbouring coils at the slot top')
    mm('end_winding_overhang_mm', g['overhang'], 'computed', 'each end, past the stack: 12 mm straight, then a half circle about the tooth')
    mm('end_turn_inner_radius_mm', g['r_end_in'], 'computed', 'copper inside radius of the half circle')
    add(d, 'coil_mean_turn_length_m', g['l_turn'], 'm', 'computed', 'design.py', 'two sides and two half circles')
    add(d, 'radial_ducts', g['n_duct'], '-', 'computed', 'thermal.py', 'equal packets between them'); mm('radial_duct_width_mm', g['b_duct'], 'computed', 'spacer height', 'thermal.py')
    add(d, 'three_phase_systems', g['nsys'], '-', 'computed', 'design.py', 'each feeds every fourth segment, so losing one leaves the pull balanced')
    add(d, 'parallel_paths_per_system', g['a'], '-', 'computed', 'design.py', 'two half units per segment have equal voltage; more paths would not')
    add(d, 'coils_in_series_per_path', g['coils_series'], '-', 'computed', 'design.py', 'two coils from each of five segments')
    for k, n in (('m_cu', 'copper_mass_t'), ('m_teeth', 'stator_teeth_mass_t'), ('m_syoke', 'stator_yoke_mass_t'), ('m_ryoke', 'rotor_yoke_and_rim_mass_t'), ('m_mag', 'magnet_mass_t')):
        add(d, n, round(g[k] / 1e3, 2), 't', 'computed', 'design.py', 'from geometry')
    add(d, 'iron_mass_t', round((g['m_teeth'] + g['m_syoke'] + g['m_ryoke'] * g['hyr'] ** 0 * TAB['hyr'] / (TAB['hyr'] + TAB['hsr'])) / 1e3, 2), 't', 'computed', 'design.py', 'teeth, stator yoke and 63.62 mm rotor yoke, the same scope as the published 180.95 t')
    return d


def ld(n):
    p = os.path.join(HERE, n + '.json')
    if not os.path.exists(p): return None
    with open(p) as f: return json.load(f)


def hand_values(d, g):
    from hand import machine
    h = machine(g, T_RATED); why = 'hand value, replaced by the field solution when it exists'
    for k, n, u, f in (('I_phase', 'phase_current_per_system_A', 'A', 1), ('I_coil', 'path_current_A', 'A', 1), ('V_line', 'line_voltage_V', 'V', 1), ('E_phase', 'phase_emf_V', 'V', 1), ('pf', 'power_factor', '-', 1),
                       ('J', 'current_density_A_mm2', 'A/mm2', 1e-6), ('P_cu', 'loss_copper_dc_kW', 'kW', 1e-3), ('P_fe', 'loss_iron_kW', 'kW', 1e-3), ('eta', 'efficiency', '-', 1), ('B1', 'gap_field_fundamental_T', 'T', 1), ('B_tooth', 'tooth_field_T', 'T', 1)):
        add(d, n, float(h[k] * f), u, 'computed', 'hand.py', why)
    return h


def field_values(d, g):
    c = 'computed'; ra, p1, nl, an, sw = ld('fe_rated'), ld('fe_period_1'), ld('fe_noload'), ld('fe_angle'), ld('fe_sweep'); miss = []
    if ra and p1:
        I = ra['I_rms']; e = 'em2d.py'
        add(d, 'rated_torque_MNm', T_RATED / 1e6, 'MNm', c, 'design.py', 'shaft torque from build/derived.json')
        add(d, 'gap_torque_at_rated_MNm', abs(p1['T_mean']) / 1e6, 'MNm', c, e, 'field solution, mean over one electrical period, Arkkio')
        add(d, 'gap_torque_flux_times_current_MNm', abs(ra['T_dq']) / 1e6, 'MNm', c, e, 'second route: d q linkage times current')
        add(d, 'torque_ripple_pct', p1['ripple_pp'] * 100, '% peak to peak', c, e, 'sinusoidal current')
        add(d, 'phase_current_per_system_A', I, 'A rms', c, e, 'gives rated torque with all current in the q axis'); add(d, 'path_current_A', I / g['a'], 'A rms', c, e, 'two paths per phase')
        add(d, 'current_density_A_mm2', I / g['a'] / (g['A_cu_side'] / g['Nc']) / 1e6, 'A/mm2', c, e, 'over both strips of a turn')
        add(d, 'electric_loading_kA_m', 6 * g['N_series'] * g['nsys'] * I / (2 * math.pi * g['rg']) / 1e3, 'kA/m rms', c, e, 'published 92.46 is a peak value, 65.3 rms')
        add(d, 'shear_stress_kPa', abs(p1['T_mean']) / (2 * math.pi * g['rg'] ** 2 * g['L']) / 1e3, 'kPa', c, e, 'mean tangential stress in the gap')
        add(d, 'line_voltage_V', p1['V_line'], 'V rms', c, e, 'terminals of one system at rated'); add(d, 'power_factor', p1['pf'], '-', c, e, 'at rated, current in q axis')
        add(d, 'converter_rating_MVA', 3 * p1['V_phase'] * I * g['nsys'] / 1e6, 'MVA', c, e, 'all four systems, generator side, current in q axis'); add(d, 'converter_class_kV', 3.3, 'kV', 'published', 'ABB PCS6000 catalogue 3BHS351272: 3.3 kV nominal, up to 3.4 kV at the generator side', 'line voltage the winding is laid out for')
        add(d, 'tooth_field_T', p1['B_tooth_body'], 'T', c, e, 'peak in the tooth body at rated, inside the sheet'); add(d, 'tooth_corner_field_T', p1['B_tooth_p99'], 'T', c, e, '99 percent of tooth area lies below')
        add(d, 'stator_yoke_field_T', p1['B_yoke_p95'], 'T', c, e, '95 percent of yoke area lies below')
        add(d, 'radial_stress_kPa', p1['stress'] / 1e3, 'kPa', c, e, 'mean pull between rotor and stator at rated'); s = p1['stress']
        add(d, 'pull_per_pole_kN', s * 2 * math.pi * g['rg'] / g['poles'] * g['L'] / 1e3, 'kN', c, e, 'mean stress times pole area'); add(d, 'pull_per_segment_kN', s * g['L'] * 2 * g['rg'] * math.sin(math.pi / 20) / 1e3, 'kN', c, e, 'outward resultant on one 18 degree stator segment')
        add(d, 'tangential_force_per_segment_kN', T_RATED / 20 / g['rg'] / 1e3, 'kN', c, e, 'rated torque')
    else: miss.append('rated')
    if nl:
        add(d, 'phase_emf_V', nl['emf_rms1'], 'V rms', c, 'em2d.py', 'one system at rated speed, magnets at %.0f C' % g['T_mag']); add(d, 'gap_field_fundamental_T', nl['Bg1_mid'], 'T', c, 'em2d.py', 'middle of the gap, no load'); add(d, 'gap_field_flat_T', nl['Bg_flat_mid'], 'T', c, 'em2d.py', 'over the magnet, no load')
        add(d, 'radial_stress_no_load_kPa', nl['stress'] / 1e3, 'kPa', c, 'em2d.py', 'pull while the segments are being closed is of this order')
    if an:
        q15 = [q for q in an['rows'] if q['angle'] == 15][0]; add(d, 'power_factor_at_15deg_weakening', q15['pf'], '-', c, 'em2d.py', 'torque there %.2f MNm at the same current' % (abs(q15['T']) / 1e6))
        for k, n in (('Ld', 'inductance_d_mH'), ('Lq', 'inductance_q_mH')): add(d, n, (an[k] + an['L_end']) * 1e3, 'mH', c, 'em2d.py', 'one system, at rated current, end winding included by hand')
        b = max(an['rows'], key=lambda q: abs(q['T'])); add(d, 'best_current_angle_deg', b['angle'], 'deg', c, 'em2d.py', 'towards weakening; torque there %.2f MNm' % (abs(b['T']) / 1e6))
    if sw:
        x = [q['x'] for q in sw]; T = [abs(q['T']) for q in sw]; add(d, 'current_factor_at_controller_maximum', float(np.interp(T_RATED * TMAX_RATIO, T, x)), 'x rated', c, 'em2d.py', 'published controller limit is 1.1 x rated torque')
        add(d, 'torque_at_1p5_current_MNm', float(np.interp(1.5, x, T)) / 1e6, 'MNm', c, 'em2d.py', 'margin before saturation bites'); q = [a for a in sw if a['x'] == 1.12][0]
        w = 1.1 * g['omega'] * g['pp']; import cmath; from hand import inductance
        I_ = 1.12 * ra['I_rms'] * math.sqrt(2); v = abs(q['R'] * -1j * I_ + 1j * w * (complex(*q['lam']) + inductance(g)['Le'] * -1j * I_)) * math.sqrt(1.5); add(d, 'line_voltage_worst_V', v, 'V rms', c, 'em2d.py', '1.1 x speed and 1.12 x current')
    cg = ld('fe_cogging')
    if cg: f = cg.get('960') or cg['480']; add(d, 'cogging_peak_kNm', f['peak'] / 1e3, 'kNm', c, 'em2d.py', '%.2f percent of rated, 0.3 degree period, perfect geometry' % (f['peak'] / T_RATED * 100))
    gp = ld('fe_gap')
    if gp:
        add(d, 'ump_stiffness_MN_per_mm', gp['k_rated'] / 1e9, 'MN/mm', c, 'em2d.py', 'field at gap minus and plus 10 percent, whole machine, rated'); add(d, 'ump_stiffness_no_load_MN_per_mm', gp['k_noload'] / 1e9, 'MN/mm', c, 'em2d.py', 'same, no load')
        add(d, 'ump_stiffness_analytic_MN_per_mm', gp['k_analytic_rated'] / 1e9, 'MN/mm', c, 'em2d.py', '2 p k coth(k G) x pi r L, fringing included; the flat form gives %.3f' % (gp['k_flat_rated'] / 1e9))
    ck = ld('fe_checks')
    if ck: add(d, 'rotor_yoke_magnetic_minimum_mm', ck['rotor_yoke'][0]['mm'], 'mm', c, 'checks.py', 'torque %.3f MNm at this thickness, %.3f at the published 127.31; stiffness decides the rest' % (ck['rotor_yoke'][0]['T_MNm'], ck['rotor_yoke'][1]['T_MNm']))
    lo = ld('losses')
    if lo:
        q = lo[-1]
        for k, n, w in (('cu_dc', 'loss_copper_dc_kW', 'resistance at the computed copper temperature'), ('cu_ac', 'loss_copper_eddy_kW', 'strip eddies and circulating current'), ('fan', 'loss_fans_kW', 'thermal.py'), ('magnet', 'loss_magnets_kW', 'blocks %d across x %d along' % (g['mag_nt'], g['mag_na'])),
                        ('ryoke', 'loss_rotor_yoke_kW', 'surface impedance estimate, solid steel'), ('windage', 'loss_windage_kW', 'skin friction'), ('loss_kW', 'loss_total_kW', 'at the terminals, fans included, converter not')): add(d, n, q[k], 'kW', c, 'losses.py', w)
        add(d, 'loss_iron_kW', q['teeth'] + q['yoke'], 'kW', c, 'losses.py', 'sheet curve times building factor 1.5'); add(d, 'efficiency', q['eta'], '-', c, 'losses.py', 'shaft to generator terminals, fans included'); add(d, 'electrical_power_MW', q['P_el_MW'], 'MW', c, 'losses.py', 'at the terminals')
        for tgt in (.25, .5): add(d, 'efficiency_at_%d_pct_power' % (tgt * 100), float(np.interp(tgt * 15, [a['P_el_MW'] for a in lo], [a['eta'] for a in lo])), '-', c, 'losses.py', 'on the turbine speed line')
    th = ld('thermal')
    if th:
        q = th['design']; T = q['T']
        for k, n, w in (('copper', 'temperature_copper_mean_C', 'class F limit by resistance is 145 C'), ('hot_spot', 'temperature_winding_hot_spot_C', 'class F insulation is rated 155 C'), ('tooth', 'temperature_tooth_C', ''), ('stator_yoke', 'temperature_stator_yoke_C', ''), ('magnet', 'temperature_magnet_C', 'rotor back taken as insulated, so high side')): add(d, n, T[k], 'C', c, 'thermal.py', w or 'lumped network')
        add(d, 'air_flow_m3_s', q['Q'], 'm3/s', c, 'thermal.py', 'total, both paths'); add(d, 'air_rise_K', q['air_rise'], 'K', c, 'thermal.py', 'cooler must take it out'); add(d, 'air_inlet_C', 40.0, 'C', 'assumed', 'thermal.py', 'IEC 60034-1 reference coolant'); add(d, 'pressure_drop_stator_Pa', q['dp_stator'], 'Pa', c, 'thermal.py', 'ducts, gap and slits'); add(d, 'pressure_drop_total_Pa', q['dp_total'], 'Pa', c, 'thermal.py', 'with 300 Pa assumed for cooler, filter and trunking'); add(d, 'heat_to_cooler_kW', (q['heat_W'] + q['P_fan']) / 1e3, 'kW', c, 'thermal.py', 'losses and fans')
    dm = ld('fe_demag')
    if dm:
        gr = g['grade']
        for T in (80, 100, 120):
            for cs, nm in (('rated', 'rated'), ('short circuit', 'short_circuit')):
                q = [a for a in dm['cases'] if a['T'] == T and a['case'] == cs]
                if q: q = q[0]; add(d, f'magnet_min_field_{nm}_{T}C_T', q['B_min'], 'T', c, 'demag.py', 'lowest point of ten magnets, 1 mm inside the surface'); add(d, f'demag_margin_{nm}_{T}C_T', q[gr]['margin'], 'T', c, 'demag.py', f'above the {gr} knee; area below the knee {q[gr]["area_below"] * 100:.2f} percent'); add(d, f'n40_area_below_knee_{nm}_{T}C_pct', q['N40']['area_below'] * 100, '%', c, 'demag.py', 'plain N40 in the same field')
        f = [a for a in dm['fault'] if a['T'] == 100.0][0]; add(d, 'short_circuit_peak_current_kA', f['i_peak_pu'] * ra['I_rms'] * math.sqrt(2) / 1e3, 'kA peak', c, 'demag.py', 'one system, three phase, from rated load at 1.1 x speed'); add(d, 'short_circuit_peak_torque_per_system_MNm', abs(f['T_peak_system_MNm']), 'MNm', c, 'demag.py', 'one of four systems, constant speed')
    return miss


def masses(d, g):
    act = g['m_teeth'] + g['m_syoke'] + g['m_ryoke'] * TAB['hyr'] / (TAB['hyr'] + TAB['hsr'])
    add(d, 'active_mass_t', round((act + g['m_cu'] + g['m_mag']) / 1e3, 2), 't', 'computed', 'design.py', 'iron, copper, magnets, same scope as the published 214.16 t')
    n = g['mag_nt'] * g['mag_na']; add(d, 'magnet_blocks_per_pole', n, '-', 'computed', 'em2d.py', f'{g["mag_nt"]} across and {g["mag_na"]} along, insulated from each other'); add(d, 'magnet_block_width_mm', round(g['bm'] / g['mag_nt'] * 1e3, 2), 'mm', 'computed', 'em2d.py', 'tangential'); add(d, 'magnet_block_length_mm', round(g['L'] / g['mag_na'] * 1e3, 2), 'mm', 'computed', 'em2d.py', 'axial')
    add(d, 'mass_one_coil_kg', round(g['m_cu'] / 240, 1), 'kg', 'computed', 'design.py', 'copper only, 240 coils')
    add(d, 'packet_length_mm', round((g['L'] - g['n_duct'] * g['b_duct']) / (g['n_duct'] + 1) * 1e3, 2), 'mm', 'computed', 'design.py', 'lamination packet between ducts')


def summary(d, g):
    ref, lo = ld('fe_ref'), ld('losses'); from hand import machine
    v = lambda k: d[k]['value'] if k in d else ''; h = machine(reference()); a0 = [q for q in ref['angle'] if q['angle'] == 0][0] if ref else {}; R = reference()
    f = lambda x, n=2: '' if x in ('', None) else f'{x:.{n}f}'
    rows = [('quantity', 'unit', 'published table 5-4', 'our field model of the published design', 'our design', 'note'),
            ('torque at rated current', 'MNm', '21.03', f(abs(a0.get('T', 0)) / 1e6), f(v('gap_torque_at_rated_MNm')), 'need %.2f' % (T_RATED / 1e6)),
            ('phase emf at rated speed', 'V', '4770 (called line voltage)', f(ref['emf_rms1'] if ref else None, 0), f(v('phase_emf_V'), 0), 'ours is one of four systems'),
            ('line voltage under load', 'V', 'not given', f(a0.get('V_line'), 0), f(v('line_voltage_V'), 0), 'converter class 3.3 kV'), ('power factor', '-', 'not given', f(a0.get('pf'), 3), f(v('power_factor'), 3), ''),
            ('gap field over the magnet', 'T', '1.06', f(ref['Bg_flat_mid'] if ref else None, 3), f(v('gap_field_flat_T'), 3), 'published 1.28 T magnets at 20 C; ours at %.0f C' % g['T_mag']),
            ('slot depth', 'mm', '400.03', '400.03', f(v('slot_depth_mm'), 1), ''), ('current density', 'A/mm2', '3.39', '3.39', f(v('current_density_A_mm2')), ''), ('copper', 't', '9.01', f(R['m_cu'] / 1e3), f(v('copper_mass_t')), 'published copper does not match its own turns and section'),
            ('iron', 't', '180.95', f((R['m_teeth'] + R['m_syoke'] + R['m_ryoke'] * TAB['hyr'] / (TAB['hyr'] + TAB['hsr'])) / 1e3), f(v('iron_mass_t')), 'teeth, stator yoke, 63.62 mm rotor yoke'), ('magnets', 't', '24.20', f(R['m_mag'] / 1e3), f(v('magnet_mass_t')), ''), ('active mass', 't', '214.16', '', f(v('active_mass_t')), ''),
            ('efficiency at rated', '%', '96.55', '', f(v('efficiency') * 100 if v('efficiency') else None), 'ours counts eddy loss in strips, magnets, rotor yoke, and fans'), ('phase resistance', 'ohm', '0.16', f(h['R'], 3), '', 'published value does not match its own copper')]
    with open(os.path.join(HERE, 'summary.csv'), 'w') as o:
        for q in rows: o.write(','.join('"%s"' % c if ',' in c else c for c in q) + '\n')


if __name__ == '__main__':
    g = ours(); d = geometry(g); masses(d, g); h = hand_values(d, g); check(g, h['J'] / 1e6, h['B_tooth']); miss = field_values(d, g)
    add(d, 'status', 'field values' if not miss else 'early: hand calculation only', '-', 'computed', 'results_io.py', 'see the from field of each entry')
    with open(os.path.join(HERE, 'results.json'), 'w') as f: json.dump(d, f, indent=1)
    if ld('fe_ref'): summary(d, g)
    print(len(d), 'keys', 'missing', miss)
