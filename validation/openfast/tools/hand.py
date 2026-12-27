"""What a visitor's hand does, in OpenFAST: hand_cases.csv and hand_traces.csv (5 Hz).
bite: 11 m/s, pitch driven to -5 deg at 2 deg/s. held: pitch frozen while the wind climbs from 10.66 to 20 m/s at 0.5 m/s each second.
Time zero is when the hand moves or the wind starts to climb. OpenFAST stops by itself when the blade touches the tower, so a run that ends early ended there.
"""
import csv, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing
from cases import T0
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
W = {'bite_u11': 'pitch driven to -5 deg at 2 deg/s, wind 11 m/s', 'held_own_to20': 'pitch held at 1.92 deg (settled value at rated wind), wind climbs to 20 m/s', 'held_zero_to20': 'pitch held at 0 deg (published value at rated wind), wind climbs to 20 m/s'}
def read(k):
    e = deck.load('hand/' + k); t = e['Time'] - T0; C = np.min([e[f'B{b}N9Clrnc'] for b in (1, 2, 3)], axis=0); log = (deck.RUNS / 'hand' / k / 'log.txt').read_text(errors='ignore')
    strike = None
    if 'Tower strike' in log: import re; strike = float(re.search(r'simulation time ([\d.]+)', log)[1]) - T0
    m = t >= 0; over = t[m & (e['RotSpeed'] > 1.2 * 7.56)]; i = np.flatnonzero(m)[C[m].argmin()]
    return e, t, C, dict(speed_above_9_07_s=float(over[0]) if len(over) else None, strike_s=strike, wind_at_strike=float(e['Wind1VelX'][-1]) if strike else None, wind_at_overspeed=float(np.interp(over[0], t, e['Wind1VelX'])) if len(over) else None, min_gap=0.0 if strike else float(C[i]), t_gap=strike or float(t[i]), max_rpm=float(e['RotSpeed'][m].max()),
             max_thrust=float(e['RtAeroFxh'][m].max() / 1e6), max_tip=float(max(e[f'OoPDefl{b}'][m].max() for b in (1, 2, 3))), max_flap=float(max(e[f'RootMyb{b}'][m].max() for b in (1, 2, 3)) / 1e3), max_base=float(np.abs(e['TwrBsMyt'][m]).max() / 1e3), pitch0=float(np.interp(0, t, e['BldPitch1'])), last=float(t[-1]), spikes=len(ringing.spikes(e)))
def main():
    f = lambda v, d=2: 'never in this run' if v is None else f'{v:.{d}f}'; rows, tr = [], []
    for k, what in W.items():
        e, t, C, r = read(k); rows.append([k, what, f(r['pitch0']), f(r['speed_above_9_07_s'], 1), f(r['wind_at_overspeed'], 1), f(r['strike_s'], 1), f(r['wind_at_strike'], 1), f(r['min_gap']), f(r['t_gap'], 1), f(r['max_rpm']), f(r['max_thrust']), f(r['max_tip'], 1), f(r['max_flap'], 1), f(r['max_base'], 0), f(r['last'], 1), r['spikes']])
        for i in range(0, len(t), 4):
            if t[i] >= -2: tr.append([k, '%.2f' % t[i], '%.2f' % e['Wind1VelX'][i], '%.2f' % e['BldPitch1'][i], '%.3f' % e['RotSpeed'][i], '%.2f' % (e['GenPwr'][i] / 1e3), '%.3f' % (e['RtAeroFxh'][i] / 1e6), '%.2f' % max(e[f'OoPDefl{b}'][i] for b in (1, 2, 3)), '%.2f' % C[i], '%.1f' % (e['RootMyb1'][i] / 1e3)])
    with open(OUT + 'hand_cases.csv', 'w', newline='') as g:
        csv.writer(g).writerows([['case', 'what', 'pitch_at_start_deg', 'seconds_until_speed_above_9.07_rpm', 'wind_then_m_s', 'seconds_until_blade_meets_tower', 'wind_then_m_s', 'smallest_gap_m', 'seconds_to_smallest_gap', 'max_rotor_speed_rpm', 'max_aero_thrust_MN', 'max_tip_out_of_plane_m', 'max_root_flap_moment_MNm', 'max_tower_base_fore_aft_moment_MNm', 'seconds_run_after_start', 'false_spikes'], *rows])
    with open(OUT + 'hand_traces.csv', 'w', newline='') as g:
        csv.writer(g).writerows([['case', 'time_s', 'wind_m_s', 'pitch_deg', 'rotor_speed_rpm', 'electric_power_MW', 'aero_thrust_MN', 'largest_tip_out_of_plane_m', 'smallest_tip_tower_gap_m', 'root_flap_moment_blade1_MNm'], *tr])
    for r in rows: print(*r, sep=' | ')
if __name__ == '__main__': main()
