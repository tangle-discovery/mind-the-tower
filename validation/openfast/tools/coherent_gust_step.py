"""What makes the false force spikes when the rotor is 67 deg out of the wind (end state of the coherent gust)?

Start at the state the coherent gust leaves behind (25.6 m/s, 67.5 deg yaw, 6 rpm, pitch 0) and count spikes (ringing.py).
First set: time steps, with and without Rayleigh damping on the monopile (the published SubDyn file has none). Second set: AeroDyn switches.
Use: coherent_gust_step.py run NAME | queue NAME ... | list | report      (report writes spike_tests.csv)
"""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import deck, ringing
BETA = 3.2e-4      # s, stiffness proportional; 1 % of critical at 10 Hz, 0.02 % at the 0.18 Hz tower mode. Assumed.
RAY = {'GuyanDampMod': 1, 'RayleighDamp': f'0.0, {BETA}'}
C = dict(dt=0.01, tp_in_ed=True, adnodes='26', mdiv=2.5, ed={'BldNodes': 25})
V = {
 'dt0100':     (dict(dt=0.01, tp_in_ed=True), 'full mesh, 0.01 s'),
 'dt0100_ray': (dict(dt=0.01, tp_in_ed=True, sd=RAY), 'full mesh, 0.01 s, monopile damping'),
 'dt0063_ray': (dict(dt=0.00625, tp_in_ed=True, sd=RAY), 'full mesh, 0.00625 s, monopile damping'),
 'dt0050':     (dict(dt=0.005, tp_in_ed=True), 'full mesh, 0.005 s'),
 'as_published': (C, 'coarse mesh, 0.01 s, AeroDyn switches as published'),
 'no_skew':    ({**C, 'ad': {'SkewMod': 1}}, 'no skewed wake correction (SkewMod 1)'),
 'no_stall':   ({**C, 'ad': {'AFAeroMod': 1}}, 'no dynamic stall (AFAeroMod 1)'),
 'dbemt':      ({**C, 'ad': {'WakeMod': 2}}, 'dynamic inflow (WakeMod 2, DBEMT_Mod 2)'),
}
WIND = {'uni': [(0.0, 25.6, -67.5, 0, 0, 0.0, 0, 0), (999.0, 25.6, -67.5, 0, 0, 0.0, 0, 0)]}
def go(k, tmax=40.0): f = deck.make('ringing/' + k, tmax, WIND, pitch=0.0, rpm=6.0, **V[k][0]); print(k, deck.run(f)[:2], flush=True)
def report():
    rows = []
    for k, (_, what) in V.items():
        try: e = deck.load('ringing/' + k)
        except Exception: print(k, 'not on file'); continue
        s = ringing.spikes(e, 10.0); w = e['Time'] > 10; cp = e['RtAeroCp'][w]
        rows.append([k, what, '%.0f' % (e['Time'][-1] - 10), len(s), '%.2f' % s[0] if len(s) else 'none', '%.2f' % cp.max(), '%.1f' % np.abs(np.diff(e['RtAeroMxh'][w] / 1e6, 2)).max(), '%.2f' % (e['RtAeroFxh'][w].mean() / 1e6), '%.1f' % (max(e[f'RootMyb{b}'][w].max() for b in (1, 2, 3)) / 1e3)])
    with open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/spike_tests.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['test', 'what_changed', 'seconds_watched', 'spike_samples', 'first_spike_s', 'max_power_coefficient_any_sample', 'largest_torque_jump_MNm_per_sample', 'mean_aero_thrust_MN', 'max_root_flap_moment_MNm'], *rows])
    for r in rows: print(*r, sep=' | ')
if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'run': go(sys.argv[2])
    elif a == 'queue':
        from queue_run import put
        for k in sys.argv[2:]: print(k, put('ringing/' + k, 1, tmax=40.0, wind=WIND, pitch=0.0, rpm=6.0, **V[k][0]))
    elif a == 'list': print(*V)
    else: report()
