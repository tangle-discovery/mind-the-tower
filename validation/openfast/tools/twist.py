"""What blade twist does in OpenFAST: BeamDyn against ElastoDyn blades at the same wind, speed and pitch, rigid tower, controller off. Writes twist.csv.
Means over the last whole turn; `half_turn_drift_pct` compares the last half turn's mean tip deflection of all three blades with the half turn before it.
"""
import csv, json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from steady import beam
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
Q = [('thrust_aero_MN', lambda e, w: e['RtAeroFxh'][w].mean() / 1e6), ('power_aero_MW', lambda e, w: e['RtAeroPwr'][w].mean() / 1e6), ('tip_out_of_plane_mean_m', lambda e, w: e['OoPDefl1'][w].mean()), ('tip_in_plane_mean_m', lambda e, w: e['IPDefl1'][w].mean()),
     ('root_flap_moment_mean_MNm', lambda e, w: e['RootMyc1'][w].mean() / 1e3), ('tip_twist_mean_deg', lambda e, w: e['twist'][w].mean()), ('tip_tower_clearance_min_m', lambda e, w: min(e[f'B{b}N9Clrnc'][w].min() for b in (1, 2, 3)))]
def main():
    rows = []
    for u in (8, 10, 10.66, 12, 18, 25):
        r = {}
        for k in ('ed', 'bd'):
            n = f'twist/{k}_{u:g}'; d = deck.RUNS / n / 'done.json'
            if not d.exists() or not json.loads(d.read_text())['ok']: break
            e = deck.load(n); e = beam(e) if k == 'bd' else {**e, 'twist': 0 * e['Time']}; a = np.unwrap(np.radians(e['Azimuth'])) / 2 / np.pi; w = a > a[-1] - 1; h1, h2 = a > a[-1] - .5, (a > a[-1] - 1) & (a <= a[-1] - .5)
            r[k] = {q: f(e, w) for q, f in Q}; r[k]['drift'] = 100 * (e['RtAeroFxh'][h1].mean() / e['RtAeroFxh'][h2].mean() - 1); r[k]['pitch'], r[k]['rpm'], r[k]['T'] = e['BldPitch1'][-1], e['RotSpeed'][-1], e['Time'][-1]
        if len(r) < 2: print(u, 'not finished'); continue
        for q, _ in Q: a, b = r['ed'][q], r['bd'][q]; rows.append([u, '%.3f' % r['bd']['rpm'], '%.2f' % r['bd']['pitch'], q, '%.4g' % a, '%.4g' % b, '%.3g' % (b - a), '%.1f' % (100 * (b / a - 1)) if abs(a) > 0.05 else '', '%.2f' % r['bd']['drift'], '%.0f' % r['bd']['T']])
    with open(OUT + 'twist.csv', 'w', newline='') as f: csv.writer(f).writerows([['wind_m_s', 'rotor_speed_rpm', 'pitch_deg', 'quantity', 'elastodyn_cannot_twist', 'beamdyn_can_twist', 'difference', 'difference_pct', 'beamdyn_thrust_drift_last_half_turn_pct', 'run_length_s'], *rows])
    for r in rows: print(*r)
if __name__ == '__main__': main()
