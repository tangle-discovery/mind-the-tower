"""OpenFAST's side of the comparison with the team's model: openfast_cases.csv (case, quantity, value, lowest, highest, runs), same names as ours/*.csv.
Flap and edge here mean out of plane and in plane at the blade root (they do not turn with pitch), because that is what the team's model reports.
"""
import csv, json, re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing, hand
OUT = __file__.rsplit('/tools/', 1)[0] + '/'; R = {}
def put(c, q, v): R.setdefault((c, q), []).append(v)
def ok(n): p = deck.RUNS / n / 'done.json'; return p.exists() and json.loads(p.read_text())['ok']
def names(pre): d = pre.split('/')[0]; return sorted(f'{d}/{p.parent.name}' for p in (deck.RUNS / d).glob('*/done.json') if f'{d}/{p.parent.name}'.startswith(pre) and ok(f'{d}/{p.parent.name}')) if (deck.RUNS / d).exists() else []


def main():
    B = (1, 2, 3)
    for n in names('ntm/'):
        e = deck.load(n); V = int(re.match(r'ntm/u(\d+)_', n)[1]); t = e['Time']; stop = ringing.clean_until(e); w = (t >= 60) & (t <= stop); c = f'turb_{V}'; x = lambda k: e[k][w]
        put(c, 'smallest_gap_m', min(x(f'B{b}N9Clrnc').min() for b in B)); put(c, 'root_flap_swing_MNm', np.ptp(x('RootMyc1')) / 1e3); put(c, 'root_edge_swing_MNm', np.ptp(x('RootMxc1')) / 1e3); put(c, 'root_flap_std_MNm', x('RootMyc1').std() / 1e3)
        put(c, 'mean_aero_thrust_MN', x('RtAeroFxh').mean() / 1e6); put(c, 'max_tower_base_moment_MNm', np.hypot(x('TwrBsMxt'), x('TwrBsMyt')).max() / 1e3); put(c, 'max_rotor_speed_rpm', x('RotSpeed').max()); put(c, 'minutes_counted', (t[w][-1] - t[w][0]) / 60); put(c, 'hub_wind_std_m_s', x('Wind1VelX').std()); put(c, 'rotor_average_wind_std_m_s', x('RtVAvgxh').std()); put(c, 'tower_base_fore_aft_std_MNm', x('TwrBsMyt').std() / 1e3)
    for n in names('gust/'):
        m = re.match(r'gust/(eog_rated|eog_cutout|ecd_10\.66)', n)
        if not m or 'fine' in n: continue
        e = deck.load(n); t = e['Time']; V = np.hypot(e['Wind1VelX'], e['Wind1VelY']); t0 = float(t[np.flatnonzero(np.abs(V - V[int(20 / (t[1] - t[0]))]) > 0.02)[0]] // 5 * 5); w = (t >= t0) & (t <= min(t0 + 24, ringing.clean_until(e))); c = m[1]; x = lambda k: e[k][w]; G = np.min([x(f'B{b}N9Clrnc') for b in B], axis=0)
        put(c, 'smallest_gap_m', G.min()); put(c, 'time_of_smallest_gap_after_gust_start_s', t[w][G.argmin()] - t0); put(c, 'largest_tip_out_of_plane_m', max(x(f'OoPDefl{b}').max() for b in B)); put(c, 'max_root_flap_moment_MNm', max(x(f'RootMyc{b}').max() for b in B) / 1e3); put(c, 'max_rotor_speed_rpm', x('RotSpeed').max()); put(c, 'max_tower_base_moment_MNm', np.hypot(x('TwrBsMxt'), x('TwrBsMyt')).max() / 1e3)
    for k in hand.W:
        try: r = hand.read(k)[3]
        except FileNotFoundError: continue
        put(k, 'pitch_when_it_starts_deg', r['pitch0']); put(k, 'seconds_to_speed_above_9.07_rpm', r['speed_above_9_07_s']); put(k, 'seconds_to_tip_meets_tower', r['strike_s']); put(k, 'smallest_gap_m', r['min_gap']); put(k, 'seconds_to_smallest_gap', r['t_gap']); put(k, 'max_rotor_speed_rpm', r['max_rpm'])
    for n in names('storm/'):
        m = re.match(r'storm/(flat_)?u50_yaw([+-]\d+)_ua$', n)
        if not m: continue
        e = deck.load(n); t = e['Time']; w = t >= t[-1] - 40; c = f"{'flat' if m[1] else 'feather'}_yaw{int(m[2])}"; x = lambda k: e[k][w]; T = t[w]; th = T[0] + (T[-1] - T[0]) / 3
        put(c, 'pitch_deg', x('BldPitch1')[-1]); put(c, 'max_root_flap_moment_MNm', max(np.abs(x(f'RootMyc{b}')).max() for b in B) / 1e3); put(c, 'max_root_edge_moment_MNm', max(np.abs(x(f'RootMxc{b}')).max() for b in B) / 1e3); put(c, 'max_root_bending_resultant_MNm', max(np.hypot(x(f'RootMxc{b}'), x(f'RootMyc{b}')).max() for b in B) / 1e3)
        put(c, 'max_tower_base_moment_MNm', np.hypot(x('TwrBsMxt'), x('TwrBsMyt')).max() / 1e3); put(c, 'tip_in_plane_swing_first_third_m', max(np.ptp(x(f'IPDefl{b}')[T < th]) for b in B)); put(c, 'tip_in_plane_swing_last_third_m', max(np.ptp(x(f'IPDefl{b}')[T > T[-1] - (T[-1] - T[0]) / 3]) for b in B))
    with open(OUT + 'openfast_cases.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['case', 'quantity', 'value', 'lowest', 'highest', 'runs'])
        for (c, q), v in R.items(): a = [float(x) for x in v if x is not None]; w.writerow([c, q] + (['%.5g' % np.median(a), '%.5g' % min(a), '%.5g' % max(a), len(v) if len(a) == len(v) else f'{len(a)} of {len(v)}'] if a else ['never', '', '', f'0 of {len(v)}']))
    for (c, q), v in R.items(): print(c, q, v)
if __name__ == '__main__': main()
