"""Reduce the steady uniform wind runs to steady.csv and compare with the published table (steady_vs_published.csv)."""
import csv, json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from steady_cases import WINDS, P, ROOT
OUT = ROOT + '/validation/openfast/'
R, RHO = 120.97, 1.225
BD = (8, 10.5, 12, 18, 25)
HEAD = ['blade_model', 'wind_m_s', 'power_electric_MW', 'power_aero_MW', 'CP_aero', 'CP_electric', 'thrust_aero_MN', 'CT_aero', 'thrust_shaft_MN', 'torque_generator_MNm', 'rotor_speed_rpm', 'pitch_deg',
        'root_flap_moment_mean_MNm', 'root_flap_moment_amp_MNm', 'root_edge_moment_mean_MNm', 'root_edge_moment_amp_MNm', 'root_out_of_plane_moment_mean_MNm',
        'tip_out_of_plane_mean_m', 'tip_out_of_plane_amp_m', 'tip_in_plane_mean_m', 'tip_in_plane_amp_m', 'tip_twist_mean_deg', 'tip_tower_clearance_min_m',
        'tower_top_displacement_from_seabed_m', 'tower_top_displacement_from_tower_base_m', 'tower_base_moment_mean_MNm', 'mudline_moment_mean_MNm', 'settled_power_drift_pct', 'settled_tip_drift_pct', 'case']


def window(e, revs=3):
    """Indices of the last `revs` whole turns and of the `revs` before them."""
    turn = np.unwrap(np.radians(e['Azimuth'])) / 2 / np.pi; a = turn[-1]
    return turn > a - revs, (turn > a - 2 * revs) & (turn <= a - revs)


def beam(e):
    """Give BeamDyn channels the ElastoDyn names, so one set of formulas serves both.
    BeamDyn's r frame turns with pitch like ElastoDyn's b frame; x_c = x_b cos(p) + y_b sin(p) was checked on ElastoDyn's own columns to 1 kNm.
    Its tip rotation is a Wiener-Milenkovic parameter, 4 tan(angle / 4). Tip deflection leaves the prebend out in both codes."""
    p = np.radians(e['BldPitch1']); c, s = np.cos(p), np.sin(p); x, y = e['B1TipTDxr'], e['B1TipTDyr']; mx, my = e['B1RootMxr'] / 1e3, e['B1RootMyr'] / 1e3
    e.update(OoPDefl1=x * c + y * s, IPDefl1=y * c - x * s, RootMxb1=mx, RootMyb1=my, RootMyc1=my * c - mx * s, twist=np.degrees(4 * np.arctan(e['B1TipRDzr'] / 4)))
    return e


def row(model, u, name):
    e = deck.load(name); w, v = window(e, 3 if model == 'ElastoDyn' else 2)
    if model == 'BeamDyn': e = beam(e)
    else: e['twist'] = np.zeros_like(e['Time'])      # ElastoDyn blades cannot twist
    m = lambda c: e[c][w].mean(); amp = lambda c: np.ptp(e[c][w]) / 2
    q = 0.5 * RHO * np.pi * R**2 * u**2
    dr = lambda c: 100 * (e[c][w].mean() / e[c][v].mean() - 1)
    top = m('PtfmSurge') + np.sin(np.radians(m('PtfmPitch'))) * 129.386 + m('YawBrTDxt')
    twist = m('twist')
    r = [model, u, m('GenPwr') / 1e3, m('RtAeroPwr') / 1e6, m('RtAeroPwr') / q / u, m('GenPwr') * 1e3 / q / u, m('RtAeroFxh') / 1e6, m('RtAeroFxh') / q, m('RotThrust') / 1e3, m('GenTq') / 1e3, m('RotSpeed'), m('BldPitch1'),
         m('RootMyb1') / 1e3, amp('RootMyb1') / 1e3, m('RootMxb1') / 1e3, amp('RootMxb1') / 1e3, m('RootMyc1') / 1e3, m('OoPDefl1'), amp('OoPDefl1'), m('IPDefl1'), amp('IPDefl1'), twist,
         min(e[f'B{b}N9Clrnc'][w].min() for b in (1, 2, 3)), top, m('YawBrTDxt'), m('TwrBsMyt') / 1e3, m('-ReactMYss') / 1e6, dr('GenPwr'), dr('OoPDefl1'), name]
    return [x if isinstance(x, (str, int)) else float('%.5g' % x) for x in r]


def main():
    rows, miss = [], []
    for u in WINDS:
        n = f'steady/ed_{u:g}'
        if (deck.RUNS / n / 'done.json').exists() and json.loads((deck.RUNS / n / 'done.json').read_text())['ok']: rows.append(row('ElastoDyn', u, n))
        else: miss.append(n)
    for u in BD:
        n = f'steady/bd_{u:g}'
        if (deck.RUNS / n / 'done.json').exists() and json.loads((deck.RUNS / n / 'done.json').read_text())['ok']: rows.append(row('BeamDyn', u, n))
        else: miss.append(n)
    with open(OUT + 'steady.csv', 'w', newline='') as f: csv.writer(f).writerows([HEAD, *rows])
    ix = {h: i for i, h in enumerate(HEAD)}; cmp = []
    for r in rows:
        u = r[1]; p = lambda c: float(np.interp(u, P[:, 0], P[:, c]))
        pairs = [('electric power MW', p(2), r[ix['power_electric_MW']]), ('aero CP -', p(4), r[ix['CP_aero']]), ('thrust MN', p(7), r[ix['thrust_aero_MN']]), ('pitch deg', p(1), r[ix['pitch_deg']]),
                 ('rotor speed rpm', p(5), r[ix['rotor_speed_rpm']]), ('generator torque MNm', p(9), r[ix['torque_generator_MNm']]), ('root flap moment MNm', p(11), r[ix['root_out_of_plane_moment_mean_MNm']])]
        cmp += [[r[0], u, a, '%.5g' % b, '%.5g' % c, '%.4g' % (c - b), '%.3g' % (100 * (c / b - 1)) if abs(b) > 0.05 else ''] for a, b, c in pairs]
    with open(OUT + 'steady_vs_published.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['blade_model', 'wind_m_s', 'quantity_and_unit', 'published_table_interpolated', 'openfast', 'difference', 'difference_pct'], *cmp])
    print('missing', miss); return rows, ix


if __name__ == '__main__':
    rows, ix = main()
    show = ['wind_m_s', 'power_electric_MW', 'CP_aero', 'thrust_aero_MN', 'rotor_speed_rpm', 'pitch_deg', 'root_out_of_plane_moment_mean_MNm', 'root_edge_moment_amp_MNm', 'tip_out_of_plane_mean_m', 'tip_out_of_plane_amp_m', 'tip_tower_clearance_min_m', 'tower_top_displacement_from_seabed_m', 'settled_power_drift_pct', 'settled_tip_drift_pct']
    print(*(s[:14] for s in show), sep='\t')
    for r in rows: print(*(r[ix[s]] for s in show), sep='\t')
