"""One table for the page and tools/check.py: compare.csv. OpenFAST beside the team's model, gap in percent of OpenFAST, cause wherever the gap passes 10 percent.
Reads openfast_cases.csv, steady.csv, twist.csv, twist_gust.csv, hunting.csv and ours/*.csv (all in this folder; ours_all.sh makes the last). Nothing is run here.
A cause is written only if a run on file shows it; otherwise it says not found.
"""
import csv, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
rd = lambda p: list(csv.DictReader(open(p))) if Path(p).exists() else []
num = lambda s: float(s) if s not in ('', 'never', None) else None
TW = "OpenFAST's ElastoDyn blade cannot twist, ours can; with our twist locked the gap is {lock}"
STOP = 'not like with like: our model feathers and stops at cut-out wind (after 55 and 75 s in seeds 1 and 2); the published ROSCO file has its shutdown switched off and runs on'
GROW = 'both codes keep shaking edgewise, so the size only says when each run stopped; the finding is that both shake'
TWG = TW + "; with a twisting blade OpenFAST's own gap opens from 13.4 to 16.4 m in the operating gust and from 13.9 to 14.8 m in the coherent one (twist_gust.csv)"
CAUSE = {  # (case, quantity) or quantity -> text; checked by hand against the files named in it
 ('hand', 'seconds_to_tip_meets_tower'): 'our model stops itself at 12 rpm (1.6 times rated) before the blade gets there; OpenFAST has no such stop',
 ('hand', 'smallest_gap_m'): 'our model stops at 12 rpm before the strike; OpenFAST runs on into the tower',
 ('hand', 'max_rotor_speed_rpm'): 'different stopping rules: ours stops at 12 rpm, OpenFAST at the tower strike',
 ('hand', 'seconds_to_smallest_gap'): 'our model stops at 12 rpm, before the strike',
 ('held_own_to20', 'pitch_when_it_starts_deg'): 'each code holds the pitch its own controller had settled at; our twisted blade needs less pitch at rated wind (twist.csv)',
 ('held_zero_to20', 'pitch_when_it_starts_deg'): 'set by hand to 0 in both; the rest is the hand on our side',
 ('bite_u11', 'max_rotor_speed_rpm'): 'not found. Not twist (locking it makes no odds) and not dynamic stall (OpenFAST without it gives the same). In OpenFAST the over-bitten blade loses torque and the rotor slows; ours speeds up',
 ('bite_u11', 'seconds_to_smallest_gap'): 'the gap shrinks to a flat minimum, so its moment is loosely defined',
 ('eog_rated_twist', 'time_of_smallest_gap_after_gust_start_s'): 'the blades pass the tower every 2.7 s, and which one passes at the worst moment depends on where the rotor stood',
 ('turb_25', 'smallest_gap_m'): STOP, ('turb_25', 'mean_aero_thrust_MN'): STOP, ('turb_25', 'max_rotor_speed_rpm'): STOP, ('turb_25', 'root_flap_swing_MNm'): STOP, ('turb_25', 'root_flap_std_MNm'): STOP, ('turb_25', 'root_edge_swing_MNm'): STOP, ('turb_25', 'max_tower_base_moment_MNm'): STOP, ('turb_25', 'tower_base_fore_aft_std_MNm'): STOP,
 ('bite_u11', 'pitch_when_it_starts_deg'): 'our twisted blade needs less pitch at 11 m/s; with twist locked we start at 3.73 deg against 3.85',
}
GUSTY = ('root_flap_swing_MNm', 'root_flap_std_MNm', 'max_tower_base_moment_MNm', 'tower_base_fore_aft_std_MNm', 'max_rotor_speed_rpm', 'rotor_average_wind_std_m_s')
UNIT = {'m': 'm', 'MNm': 'MNm', 'MN': 'MN', 'rpm': 'rpm', 'deg': 'deg', 's': 's'}
WIND = {'eog_rated': 10.66, 'eog_cutout': 25, 'ecd_10.66': 10.66, 'bite_u11': 11, 'held_own_to20': 10.66, 'held_zero_to20': 10.66}
WHAT = {'eog_rated': 'extreme operating gust from rated wind', 'eog_cutout': 'extreme operating gust from cut-out wind', 'ecd_10.66': 'extreme coherent gust with 67 deg direction change', 'bite_u11': 'pitch driven to -5 deg at 2 deg/s', 'held_own_to20': 'pitch held at own rated setting, wind climbs to 20 m/s', 'held_zero_to20': 'pitch held at 0 deg, wind climbs to 20 m/s'}


def main():
    ours, lock = {}, {}
    for p in sorted((H / 'ours').glob('*.csv')):
        for r in rd(p): (lock if p.stem.endswith('_locked') else ours)[r['case'], r['quantity']] = r
    out = []; rough = {}; OF = {(r['case'], r['quantity']): r for r in rd(H / 'openfast_cases.csv')}; shake = {}
    for (c, q) in OF:      # parked: does the edgewise swing last? first third against last third of the last 40 s
        if q != 'tip_in_plane_swing_last_third_m' or (c, q) not in ours: continue
        f = 'tip_in_plane_swing_first_third_m'; big = lambda D: num(D[c, q]['value']) > 1 and (num(D[c, q]['value']) > 0.7 * num(D[c, f]['value']) or num(D[c, q]['value']) > 5)
        a, b = big(OF), big(ours); shake[c] = GROW if a and b else 'OpenFAST keeps shaking edgewise here (%.1f m from side to side at the end), ours dies down (%.2f m). Ours is on the unsafe side; why is not found' % (num(OF[c, q]['value']), num(ours[c, q]['value'])) if a else 'ours keeps shaking edgewise here, OpenFAST dies down; why is not found' if b else None
    for r in rd(H / 'openfast_cases.csv'):
        if r['quantity'] == 'rotor_average_wind_std_m_s' and (r['case'], r['quantity']) in ours: rough[r['case']] = (num(r['value']), num(ours[r['case'], r['quantity']]['value']))
    def add(q, wind, a, b, c, case, l=None, ra='', rb='', model='ElastoDyn', cause=None, sp=None, spw=''):
        x, y, z = num(a), num(b), num(l)
        if x is not None and y is not None and abs(x) < 0.05 and abs(y) < 0.05: return
        gap = 100 * (y / x - 1) if x not in (None, 0) and y is not None else None; lg = 100 * (z / x - 1) if x not in (None, 0) and z is not None else None
        big = (gap is None and (x is None) != (y is None)) or (x == 0 and y not in (0, None)) or (gap is not None and abs(gap) > 10); why = ''
        if big:
            fam = 'hand' if case.startswith('held') else case; why = cause or CAUSE.get((case, q)) or CAUSE.get((fam, q)) or shake.get(case)
            lo, hi = (num(sp[0]), num(sp[1])) if sp else (None, None)
            if not why and x is not None and lo is not None and hi > lo and lo <= x <= hi: why = f'inside our own spread over {spw} ({lo:.4g} to {hi:.4g})'
            if not why and case in rough and q == 'smallest_gap_m' and case != 'turb_25': why = f'not found in full. Our wind is smoother over the rotor ({rough[case][1]:.2f} against {rough[case][0]:.2f} m/s) and our blade twists and bends less in gusts; OpenFAST gap leaves the blade chord out, ours takes it off, which would make ours the smaller one'
            if not why and case in rough and y is not None and x is not None and y < x and q in GUSTY: why = f'our wind is smoother once averaged over the rotor ({rough[case][1]:.2f} against {rough[case][0]:.2f} m/s, standard deviation) at the same roughness at the hub; two wind models, both allowed by IEC. One OpenFAST seed: more seeds would settle how much is chance'
            if not why: why = (TWG if case in ('eog_rated', 'ecd_10.66') else TW).format(lock=f'{lg:+.1f} %') if lg is not None and abs(lg) < min(10, 0.6 * abs(gap)) else 'not found' + (f' (with our twist locked the gap is {lg:+.1f} %)' if lg is not None else '')
        g = lambda v: v if isinstance(v, str) and num(v) is None else '%.4g' % float(v)
        out.append([q, wind, g(a), g(b), '' if gap is None else '%.1f' % gap, why, c, case, model, '' if z is None else '%.4g' % z, '' if lg is None else '%.1f' % lg, ra, rb])
    SK = [k for k in (rd(H / 'steady.csv') or [{}])[0]]; near = lambda u: ours.get((f'steady_{float(u):g}', 'pitch_deg'))
    def tower(u):      # by hand from the deck's diameters and coefficient 0.5: 11.95 MNm at the tower base at 25 m/s, growing with the wind squared
        return f"partly the wind's push on the tower itself: ours is about half of OpenFAST's (parked, 0.5 to 50 m/s, our tower base rises 35 MNm, 11 of it from the rotor; OpenFAST's tower drag at 50 m/s is 48 MNm by hand). That covers about {11.95 * (u / 25)**2 / 2:.1f} MNm at this wind. The rest is not found"
    for r in rd(H / 'steady.csv'):
        if r['blade_model'] != 'ElastoDyn' or not near(r['wind_m_s']): continue
        u = float(r['wind_m_s']); c = f'steady_{u:g}'
        for q in SK:
            if (c, q) not in ours or q == 'tip_twist_mean_deg': continue
            x, y, z = num(r[q]), num(ours[c, q]['value']), num(lock[c, q]['value']) if (c, q) in lock else None; w = None
            if q == 'tip_out_of_plane_amp_m': w = 'ElastoDyn leaves the prebend out of the blade. BeamDyn has it and swings more too: 0.36 against 0.20 m at 10 m/s, 0.26 against 0.12 at 12 (fixed speed, runs twist/bd and twist/ed). The rest is not found'
            if q == 'tip_out_of_plane_mean_m' and z is not None and abs(z / x - 1) > 0.1: w = f'the tip hardly bends at this wind, so percent misleads: {y - x:+.2f} m, and {z - x:+.2f} m with our twist locked. BeamDyn, which has the prebend, also bends more than ElastoDyn for the same load (twist.csv)'
            if q in ('tower_base_moment_mean_MNm', 'mudline_moment_mean_MNm', 'tower_top_displacement_from_seabed_m') and z is not None and u >= 18 and abs(z / x - 1) > 0.1: w = tower(u)
            add(q, r['wind_m_s'], r[q], ours[c, q]['value'], 'steady wind, controller on', 'steady', None if z is None else str(z), 1, 1, cause=w)
    for r in rd(H / 'twist.csv'):
        k = (f"steady_{float(r['wind_m_s']):g}", r['quantity'])
        if float(r['pitch_deg']) < 0.05 and k in ours and abs(num(ours[k[0], 'pitch_deg']['value'])) < 0.05: add(r['quantity'], r['wind_m_s'], r['beamdyn_can_twist'], ours[k]['value'], 'steady wind, blade that can twist, pitch 0, OpenFAST at fixed speed', 'twist', None, 1, 1, 'BeamDyn')
    for r in rd(H / 'hunting.csv'):      # the only runs with twisting blades and the controller on; wake as shipped, so the swing dies and the mean is the settled state
        if r['run'] != 'bd_bemt_12' or 'steady_12' not in {c for c, _ in ours}: continue
        for q, o in (('pitch_deg', 'pitch_mean_last_60s_deg'), ('power_electric_MW', 'power_mean_last_60s_MW'), ('tip_twist_mean_deg', 'tip_twist_mean_last_60s_deg'), ('thrust_shaft_MN', None)):
            if o and ('steady_12', q) in ours: add(q, 12, r[o], ours['steady_12', q]['value'], 'steady wind, blade that can twist, controller on', 'twist_with_controller', None, 1, 1, 'BeamDyn')
    HUNT = 'OpenFAST hunts and ours does not, or far less. Drive at once in both: ours sits still at 11.4, 12 and 13 m/s, and when a gust kicks it by 3.7 deg at 12 m/s the swing dies by about 28 % a cycle where that of OpenFAST grows by about 15 %. What makes ours hunt is its drive lag; OpenFAST needs only the twisting blade and the wake memory. Which part of wake or blade makes the difference is not found'
    for r in rd(H / 'hunting.csv'):      # both with wake memory; ours run twice, pitch drive at once (as run A) and with lag (as run B)
        if r['run'] not in ('bd_dbemt3_12', 'bd_dbemt3_12_pa1', 'bd_dbemt3_11.4', 'bd_dbemt3_13') or float(r['seconds_run']) < 120: continue
        lag = 'pa1' in r['run']; u = r['run'].split('_')[2]; o = ours.get((f"hunt_{u}_{'lag' if lag else 'instant'}", 'pitch_each_way_deg'))
        if o: add('pitch_each_way_deg', float(u), r['pitch_each_way_last_60s_deg'], o['value'], 'steady wind, blade that can twist, wake with memory, published gains, pitch drive ' + ('with lag in both' if lag else 'at once in both'), 'hunting' + ('_with_drive_lag' if lag else ''), None, 1, 1, 'BeamDyn', cause=HUNT if u != '13' else 'the swing is dying in OpenFAST too (9 % a cycle) but slowly; ours is already still, the same missing swing as at 12 m/s')
    for r in rd(H / 'twist_gust.csv'):      # the rated wind gusts again with blades that can twist
        if not r['run'].startswith('bd'): continue
        c = 'eog_rated' if r['run'].endswith('eog') else 'ecd_10.66'
        for q, o in (('smallest_gap_m', 'smallest_gap_m'), ('max_root_flap_moment_MNm', 'largest_root_flap_moment_blade1_or_all_MNm'), ('time_of_smallest_gap_after_gust_start_s', 'seconds_after_gust_start')):
            if (c, q) in ours: add(q, 10.66, r[o], ours[c, q]['value'], WHAT[c] + ', blade that can twist' + (' (blade 1 only for the moment; OpenFAST stopped 10.9 s after the gust began)' if c.startswith('ecd') else ' (blade 1 only for the moment)'), c + '_twist', None, 1, ours[c, q]['runs'], 'BeamDyn', sp=(ours[c, q]['lowest'], ours[c, q]['highest']), spw='rotor start positions')
    for r in rd(H / 'openfast_cases.csv'):
        k = (r['case'], r['quantity']); o = ours.get(k)
        if o is None: continue
        c = r['case']; w = WIND.get(c) or (c.split('_')[1] if c.startswith('turb') else 50); what = WHAT.get(c) or ('normal turbulence, class B' if c.startswith('turb') else 'parked, 50 m/s, ' + ('blades at 0 deg' if c.startswith('flat') else 'feathered') + ', yaw error ' + c.split('yaw')[1] + ' deg')
        add(r['quantity'], w, r['value'], o['value'], what, c, lock.get(k, {}).get('value'), r['runs'], o['runs'], sp=(o['lowest'], o['highest']), spw='wind seeds' if c.startswith('turb') else 'rotor start positions')
    with open(H / 'compare.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['quantity', 'wind_m_s', 'openfast', 'ours', 'gap_pct', 'cause_when_above_10_pct', 'condition', 'case', 'openfast_blade_model', 'ours_twist_locked', 'gap_pct_twist_locked', 'openfast_runs', 'ours_runs'], *out])
    big = [r for r in out if r[5]]; print(len(out), 'rows,', len(big), 'above 10 percent,', sum('not found' in r[5] for r in big), 'without a cause')
    for r in big: print(' | '.join(str(x) for x in r[:8]))
if __name__ == '__main__': main()
