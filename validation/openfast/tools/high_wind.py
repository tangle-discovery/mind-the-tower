"""18 and 25 m/s with held pitch: does BeamDyn's twist swing, and what are the angles of attack and forces along the outer blade? Writes high_wind.csv (runs high/*, made by beamdyn_cases.py high_wind)."""
import csv, json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, steady
OUT = __file__.rsplit('/tools/', 1)[0] + '/'; ST = {5: 49, 6: 65, 7: 82, 8: 90}      # AeroDyn output station -> percent of blade length
SW = {'nostall': 'dynamic stall off', 'notiploss': 'tip loss off', 'nomoment': 'pitching moment off', 'nowake': 'no wake (axial induction 0)', 'wake11': 'WakeMod 11 (skewed momentum, sweep aware projection)'}


def main():
    rows = []; P = {}
    for u in (18, 25):
        for n in ('ed', 'bd', 'bdp'):
            e = deck.load(f'high/{n}_{u}'); t = e['Time']; T = 60 / e['RotSpeed'][-1]; w = t >= t[-1] - T; b = n[:2] == 'bd'; m = lambda c, s=1: (e[c][w].mean() / s, e[c][w].min() / s, e[c][w].max() / s)
            pit = float(e['BldPitch1'][-1]); P[u, n] = (pit, m('RtAeroPwr', 1e6)[0]); add = lambda q, r: rows.append([u, 'can twist (BeamDyn)' if b else 'cannot twist (ElastoDyn)', '%.3f' % pit, '%.3f' % e['RotSpeed'][-1], q, *('%.4g' % x for x in r)])
            add('aero_power_MW', m('RtAeroPwr', 1e6)); add('aero_thrust_MN', m('RtAeroFxh', 1e6))
            if b:
                for k in (1, 2, 3): x = np.degrees(4 * np.arctan(e[f'B{k}TipRDzr'][w] / 4)); add(f'tip_twist_blade{k}_deg', (x.mean(), x.min(), x.max()))
            for k, pc in ST.items():
                for q, name in (('Alpha', 'angle_of_attack_deg'), ('Cl', 'lift_coefficient'), ('Cd', 'drag_coefficient'), ('Vrel', 'air_speed_m_s'), ('AxInd', 'axial_induction')): add(f'{name}_at_{pc}_pct', m(f'B1N{k}{q}'))
    for u, n in [(25, k) for k in SW] + [(18, 'wake11')]:      # the held runs again with one AeroDyn switch changed
        if not (deck.RUNS / f'high/bd_{u}_{n}' / 'done.json').exists(): print('not finished', u, n); continue
        e = deck.load(f'high/bd_{u}_{n}'); t = e['Time']; w = t >= t[-1] - 60 / e['RotSpeed'][-1]; x = np.degrees(4 * np.arctan(e['B1TipRDzr'][w] / 4))
        for q, y in (('aero_power_MW', e['RtAeroPwr'][w] / 1e6), ('aero_thrust_MN', e['RtAeroFxh'][w] / 1e6), ('tip_twist_blade1_deg', x), ('angle_of_attack_deg_at_82_pct', e['B1N7Alpha'][w]), ('axial_induction_at_82_pct', e['B1N7AxInd'][w])): rows.append([u, 'can twist (BeamDyn), ' + SW[n], '%.3f' % e['BldPitch1'][-1], '%.3f' % e['RotSpeed'][-1], q, *('%.4g' % v for v in (y.mean(), y.min(), y.max()))])
    for u in (18, 25):      # pitch at which BeamDyn makes 15.66 MW of aero power, straight line through its two runs
        (p1, a), (p2, b) = P[u, 'bd'], P[u, 'bdp']; rows.append([u, 'can twist (BeamDyn)', '%.3f' % (p1 + (15.66 - a) * (p2 - p1) / (b - a)), '', 'pitch_for_15.66_MW_by_straight_line_deg', '%.4g' % (p1 + (15.66 - a) * (p2 - p1) / (b - a)), '', ''])
    with open(OUT + 'high_wind.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(['wind_m_s', 'blade', 'pitch_deg', 'rotor_speed_rpm', 'quantity', 'mean_last_turn', 'smallest', 'largest']); c.writerows(rows)
    for r in rows: print(*r)


def forms():
    """wake_form.csv: held pitch and speed, the older wake form of AeroDyn 3.5.3 (WakeMod 1) beside its newer one (WakeMod 11). Mean of the last turn."""
    rows = []
    for u, a, b in ((10, 'wf_ed_10_1', 'wf_ed_10_11'), (25, 'wf_ed_25_1', 'wf_ed_25_11'), (10, 'wf_bd_10_1', 'wf_bd_10_11'), (12, 'wf_bd_12_1', 'wf_bd_12_11'), (18, 'bd_18', 'bd_18_wake11'), (25, 'bd_25', 'bd_25_wake11')):
        if not all((deck.RUNS / 'high' / n / 'done.json').exists() for n in (a, b)): print('not finished', a, b); continue
        v = []
        for n in (a, b):
            e = deck.load('high/' + n); t = e['Time']; m = t >= t[-1] - 60 / e['RotSpeed'][-1]; v.append((e['RtAeroPwr'][m].mean() / 1e6, e['RtAeroFxh'][m].mean() / 1e6, np.degrees(4 * np.arctan(e['B1TipRDzr'][m] / 4)).mean() if '_ed_' not in n else None, e['BldPitch1'][-1]))
        for q, i in (('aero_power_MW', 0), ('aero_thrust_MN', 1), ('tip_twist_deg', 2)):
            if v[0][i] is not None: rows.append([u, 'cannot twist (ElastoDyn)' if '_ed_' in a else 'can twist (BeamDyn)', '%.3f' % v[0][3], q, '%.4g' % v[0][i], '%.4g' % v[1][i], '%.1f' % (100 * (v[1][i] / v[0][i] - 1))])
    with open(OUT + 'wake_form.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(['wind_m_s', 'blade', 'pitch_deg', 'quantity', 'older_form_WakeMod_1', 'newer_form_WakeMod_11', 'change_pct']); c.writerows(rows)
    for r in rows: print(*r)


if __name__ == '__main__': main(); print(); forms()
