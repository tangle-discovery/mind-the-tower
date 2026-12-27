"""Pitch faults in a gust: pitchstuck.csv (summary) and pitchstuck_traces.csv (5 Hz).

At 14, 18 and 25 m/s an operating gust arrives at T0. Four versions of each: the controller working, the pitch held
from T0 on, and an emergency feather to 90 deg from T0 + 1 s at 2 and at 5 deg/s with the generator off.
"""
import csv, json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing
from cases import T0
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
WHAT = {'control': 'controller working', 'held': 'pitch held from gust start, generator stays on', 'feather2': 'feather at 2 deg/s, generator off', 'feather5': 'feather at 5 deg/s, generator off'}
RATED = 7.56
def main():
    rows, tr = [], []
    for u in (14, 18, 25):
        for k, what in WHAT.items():
            n = f'stuck/u{u}_{k}'; d = deck.RUNS / n / 'done.json'
            if not d.exists() or not json.loads(d.read_text())['ok']: print(n, 'not on file'); continue
            e = deck.load(n); t = e['Time']; stop = ringing.clean_until(e); w = (t >= T0 - 1) & (t <= stop); T = t[w]
            C = np.min([e[f'B{b}N9Clrnc'][w] for b in (1, 2, 3)], axis=0); F = np.array([e[f'RootMyb{b}'][w] for b in (1, 2, 3)]) / 1e3
            rs, th, p = e['RotSpeed'][w], e['RotThrust'][w] / 1e3, e['BldPitch1'][w]; b0 = (t > T0 - 6) & (t < T0 - 1)
            i, j = int(rs.argmax()), int(C.argmin()); slow = np.flatnonzero((rs < 1.0)); g = e['GenPwr'][w] / 1e3
            rows.append([n, u, what, '%.2f' % p[0], '%.3f' % e['RotSpeed'][b0].mean(), '%.3f' % rs[i], '%.2f' % T[i], '%.1f' % (100 * (rs[i] / RATED - 1)), '%.3f' % th.max(), '%.3f' % th.min(), '%.2f' % C[j], '%.2f' % T[j],
                         '%.2f' % F.max(), '%.2f' % F.min(), '%.1f' % (np.abs(e['TwrBsMyt'][w]).max() / 1e3), '%.2f' % g.max(), '%.1f' % (T[slow[0]] - T0) if len(slow) else 'not within run', '%.3f' % rs[-1], '%.1f' % stop])
            s = max(1, int(round(0.2 / (t[1] - t[0]))))
            for q in range(0, len(T), s): tr.append([n, '%.2f' % (T[q] - T0), '%.2f' % e['Wind1VelX'][w][q], '%.2f' % p[q], '%.3f' % rs[q], '%.3f' % th[q], '%.2f' % C[q], '%.2f' % F[0][q], '%.3f' % g[q]])
    with open(OUT + 'pitchstuck.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['case', 'wind_m_s', 'fault', 'pitch_at_gust_start_deg', 'rotor_speed_before_rpm', 'max_rotor_speed_rpm', 'time_of_max_speed_s', 'overspeed_percent_of_7.56_rpm', 'max_thrust_MN', 'min_thrust_MN', 'min_tip_tower_clearance_m', 'time_of_min_clearance_s',
                                  'max_root_flap_moment_MNm', 'min_root_flap_moment_MNm', 'max_abs_tower_base_moment_MNm', 'max_electric_power_MW', 'seconds_from_gust_to_below_1_rpm', 'rotor_speed_at_end_rpm', 'data_used_up_to_s'], *rows])
    with open(OUT + 'pitchstuck_traces.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['case', 'time_from_gust_start_s', 'hub_wind_m_s', 'pitch_deg', 'rotor_speed_rpm', 'rotor_thrust_MN', 'smallest_tip_tower_clearance_m', 'root_flap_moment_blade1_MNm', 'electric_power_MW'], *tr])
    for r in rows: print(*r)
if __name__ == '__main__': main()
