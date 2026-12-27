"""Parked rotor in 50 m/s: storm.csv (loads and tip motion per yaw error) and edge_damping.csv (edge mode damping against inflow angle).
Damping is fitted to the ring-down of the tip's edge motion while it is small; a negative number means the motion grows by itself.
"""
import csv, re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing
from gusts import finished, OUT
from beamdyn_cases import freqs


def edge_fit(t, y, f0=(0.62, 0.85)):
    """Damping (pct) and frequency of the strongest edge pole, and the ratio of late to early motion."""
    n = len(t) // 4; early, late = np.ptp(y[:n]) / 2, np.ptp(y[-n:]) / 2; m = min(len(t), 400)
    fit = [r for r in freqs(t[:m:2], y[:m:2], *f0, n=12)]
    return (fit[0][0], fit[0][1]) if fit else ('', ''), early, late


def main():
    rows = []
    for n in finished('edge/'):
        e = deck.load(n); w = e['Time'] >= 2; t = e['Time'][w]; a = int(re.search(r'_a([+-]\d+)', n)[1])
        (f, z), ea, la = edge_fit(t, e['TipDyb1'][w]); al = [round(float(e[f'B1N{k}Alpha'][w].mean()), 1) if f'B1N{k}Alpha' in e else '' for k in (5, 7, 9)]
        rows.append([n, 'ElastoDyn', 'on' if n.endswith('ua') else 'off', a, *al, f, z, round(ea, 3), round(la, 3), 'grows' if la > 1.2 * ea else 'decays' if la < 0.8 * ea else 'holds', round(float(e['TipDyb1'][w].min()), 2), round(float(e['TipDyb1'][w].max()), 2)])
    rows.sort(key=lambda r: (r[2], r[3]))
    with open(OUT + 'edge_damping.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['case', 'blade_model', 'dynamic_stall', 'wind_direction_deg', 'angle_of_attack_node25_deg', 'angle_of_attack_node35_deg', 'angle_of_attack_tip_deg', 'edge_frequency_Hz', 'edge_damping_ratio_pct_including_0.48_structural', 'tip_edge_amplitude_first_quarter_m', 'tip_edge_amplitude_last_quarter_m', 'verdict', 'tip_edge_min_m', 'tip_edge_max_m'], *rows])
    out = []
    for n in finished('storm/'):
        if 'try_' in n: continue
        e = deck.load(n); T = e['Time']; w = T >= T[-1] / 2; y = float(re.search(r'yaw([+-]\d+)', n)[1]); b = lambda c, k: [e[f'{c}{i}'][w] for i in (1, 2, 3)][k]
        amp = [np.ptp(b('TipDyb', k)) / 2 for k in range(3)]; first = [np.ptp(e[f'TipDyb{i}'][(T > 3) & (T < T[-1] / 3)]) / 2 for i in (1, 2, 3)]; k = int(np.argmax(amp))
        g = lambda c: max(np.abs(b(c, j)).max() for j in range(3)) / 1e3; res = max(np.hypot(b('RootMxb', j), b('RootMyb', j)).max() for j in range(3)) / 1e3
        out.append([n, 'turbulent' if 'turb' in n else 'steady', 'on' if '_ua' in n else 'off', y, round(float(e['BldPitch1'][-1]), 1) if 'BldPitch1' in e else '', round(g('RootMyb'), 1), round(g('RootMxb'), 1), round(res, 1), *(round(a, 2) for a in amp), round(first[k], 2), 'grows or sustained' if amp[k] > 0.8 * first[k] and amp[k] > 1 else 'settles',
                    round(min(e[f'B{i}N9Clrnc'][w].min() for i in (1, 2, 3)), 1), round(float(np.hypot(e['TwrBsMxt'][w], e['TwrBsMyt'][w]).max()) / 1e3, 1), round(float(np.hypot(e['-ReactMXss'][w], e['-ReactMYss'][w]).max()) / 1e6, 1), round(float(np.abs(e['YawBrMzp'][w]).max()) / 1e3, 1), round(float(T[-1]), 1), len(ringing.spikes(e, 5.0))])
    out.sort(key=lambda r: (r[1], r[2], r[3]))
    with open(OUT + 'storm.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['case', 'wind', 'dynamic_stall', 'yaw_error_deg', 'pitch_deg_90_is_feathered', 'max_root_flap_moment_MNm', 'max_root_edge_moment_MNm', 'max_root_bending_resultant_MNm', 'tip_edge_amplitude_blade1_up_m', 'tip_edge_amplitude_blade2_m', 'tip_edge_amplitude_blade3_m', 'early_amplitude_same_blade_m', 'verdict', 'min_tip_tower_clearance_m', 'max_tower_base_moment_MNm', 'max_mudline_moment_MNm', 'max_yaw_bearing_torque_MNm', 'run_length_s', 'false_spikes'], *out])
    for r in rows + out: print(*r)


if __name__ == '__main__': main()
