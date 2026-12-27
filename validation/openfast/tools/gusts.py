"""Smallest blade tip to tower clearance in every gust and extreme turbulence run: gusts.csv, and the worst event at 20 Hz: gust_worst_trace.csv.
Clearance is AeroDyn's own: tip of the pitch axis line to the nearest tower surface point, both deflected. Blade thickness and chord are not subtracted.
"""
import csv, json, re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
KIND = [('gust/eog', 'extreme operating gust', 1.35), ('gust/ecd', 'extreme coherent gust with direction change', 1.35), ('gust/ews', 'extreme wind shear', 1.35), ('etm/', 'extreme turbulence, 10 minutes', 1.35), ('stuck/', 'operating gust with a pitch fault', 1.10)]
def finished(prefix): return sorted(f'{p.parent.parent.name}/{p.parent.name}' for p in deck.RUNS.glob(prefix.split('/')[0] + '/*/done.json') if json.loads(p.read_text())['ok'] and f'{p.parent.parent.name}/{p.parent.name}'.startswith(prefix))


def closest(e, t0):
    w = np.flatnonzero(e['Time'] >= t0); b, i = min(((b, w[e[f'B{b}N9Clrnc'][w].argmin()]) for b in (1, 2, 3)), key=lambda q: e[f'B{q[0]}N9Clrnc'][q[1]])
    return b, i, float(e[f'B{b}N9Clrnc'][i])


def main():
    rows, traces = [], {}
    for pre, what, gam in KIND:
        for n in finished(pre):
            e = deck.load(n); stop = ringing.clean_until(e); keep = e['Time'] <= stop
            e = {k: v if k == '_units' else v[keep] for k, v in e.items()}; b, i, c = closest(e, 39.0 if pre != 'etm/' else 60.0); before = closest({k: (v[(e['Time'] > 25) & (e['Time'] < 39)] if k != '_units' else v) for k, v in e.items()}, 0)[2]
            v = np.hypot(e['Wind1VelX'], e['Wind1VelY']); wd = np.degrees(np.arctan2(e['Wind1VelY'], e['Wind1VelX']))
            rows.append([n, what, round(c, 3), b, round(float((e['Azimuth'][i] + 120 * (b - 1)) % 360), 1), round(float(e['Time'][i]), 2), round(float(v[i]), 2), round(float(wd[i]), 1), round(float(e['BldPitch1'][i]), 2), round(float(e['RotSpeed'][i]), 3),
                         round(float(e[f'OoPDefl{b}'][i]), 2), round(float(e[f'RootMyb{b}'][i]) / 1e3, 2), round(float(e['YawBrTDxt'][i]), 3), '' if pre == 'etm/' else round(before, 2), round(float(max(e[f'OoPDefl{k}'][e['Time'] > 39].max() for k in (1, 2, 3))), 2), round(float(stop), 1)])
            traces[n] = (c, i, b)
    rows.sort(key=lambda r: r[2])
    with open(OUT + 'gusts.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['case', 'case_type', 'min_tip_tower_clearance_m', 'blade', 'azimuth_of_that_blade_deg_180_is_down', 'time_s', 'hub_wind_m_s', 'wind_direction_deg', 'pitch_deg', 'rotor_speed_rpm', 'tip_out_of_plane_m', 'root_flap_moment_MNm', 'tower_top_deflection_m', 'clearance_in_the_14_s_before_the_gust_m', 'largest_tip_out_of_plane_in_run_m', 'data_used_up_to_s'], *rows])
    if rows:
        worst = next(r[0] for r in rows if not r[0].startswith('stuck')); rated = [r[0] for r in rows if r[0].startswith('gust/eog_rated')][:1]
    for n, name in [(worst, 'gust_worst_trace.csv')] + [(r, 'gust_rated_trace.csv') for r in rated] if rows else []:
        c, i, b = traces[n]; e = deck.load(n); t = e['Time']; w = (t > t[i] - 25) & (t < t[i] + 15)
        cols = ['Time', 'Wind1VelX', 'Wind1VelY', 'Azimuth', 'RotSpeed', 'BldPitch1', 'GenPwr', 'RtAeroFxh', *[f'{k}{j}' for k in ('OoPDefl', 'IPDefl', 'RootMyb', 'RootMxb') for j in (1, 2, 3)], 'B1N9Clrnc', 'B2N9Clrnc', 'B3N9Clrnc', 'YawBrTDxt', 'TwrBsMyt']
        head = ['time_s', 'wind_x_m_s', 'wind_y_m_s', 'azimuth_blade1_deg', 'rotor_speed_rpm', 'pitch_deg', 'electric_power_kW', 'aero_thrust_N', *[f'{a}_blade{j}_{u}' for a, u in (('tip_out_of_plane', 'm'), ('tip_in_plane', 'm'), ('root_flap_moment', 'kNm'), ('root_edge_moment', 'kNm')) for j in (1, 2, 3)], *[f'tip_tower_clearance_blade{j}_m' for j in (1, 2, 3)], 'tower_top_deflection_m', 'tower_base_fore_aft_moment_kNm']
        with open(OUT + name, 'w', newline='') as f:
            q = csv.writer(f); q.writerow(['# case ' + n]); q.writerow(head); q.writerows([['%.6g' % e[k][j] for k in cols] for j in np.flatnonzero(w)])
    for r in rows[:14]: print(*r[:12], r[-2], r[-1])
    print(len(rows), 'cases')


if __name__ == '__main__': main()
