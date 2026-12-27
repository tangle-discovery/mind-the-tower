"""Does the hunting cost life in rough wind? 12 m/s, class B, the same wind box and sea three times: twisting blades with the published gains, twisting blades with the pitch gains cut 15 percent, and the stiff blades run already on file.
Writes rough_wind.csv, rough_wind_traces.csv (2 Hz) and rough_wind_life.csv. 60 s to start, 300 s counted. Equivalent ranges are at 1 Hz over the time counted; peak to trough.
usage: rough_wind.py [seconds]      a number of seconds cuts every run there, so runs still going can be compared
"""
import csv, json, math, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, ringing
from fatigue import damage_sum
from hunting import ringing_of
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
RUNS = [('hunt/bd_dbemt3_rough12', 'twisting blades, wake with memory, published gains'), ('hunt/bd_dbemt3_rough12_g085', 'twisting blades, wake with memory, pitch gains cut 15 %'), ('ntm/u12_s1', 'stiff blades, wake without memory, published gains')]


def text(p):
    L = p.read_text(errors='replace').splitlines(); i = next(j for j, l in enumerate(L) if l.startswith('Time')); H = [h.strip() for h in L[i].split('\t')]; N = len(H); A = np.array([r for r in (l.split('\t') for l in L[i + 2:]) if len(r) == N], float); return {h: A[:, j] for j, h in enumerate(H)}


def main(upto=360.0, runs=RUNS, tail=''):
    RUNS = runs; E = {}
    for n, w in RUNS:
        d = deck.RUNS / n
        try: E[n] = deck.load(n) if (d / 'done.json').exists() and (d / 'case.outb').exists() else text(d / 'case.out')
        except Exception as x: print(n, 'not there yet', repr(x)[:80]); return
    end = min([upto] + [e['Time'][-1] for e in E.values()]); rows = {}
    for n, w in RUNS:
        e = E[n]; bd = 'B1RootMyr' in e; t = e['Time']; m = (t >= 60) & (t <= end); T = t[m][-1] - t[m][0]; dt = t[1] - t[0]; del_ = lambda x, k: (damage_sum(x, k) / T) ** (1 / k)
        f = [(e[f'B{b}RootMyr'] if bd else e[f'RootMyb{b}'] * 1e3)[m] / 1e6 for b in (1, 2, 3)]; g = [(e[f'B{b}RootMxr'] if bd else e[f'RootMxb{b}'] * 1e3)[m] / 1e6 for b in (1, 2, 3)]; p = e['BldPitch1'][m]; x = (p - p.mean()) * np.hanning(m.sum()); S = np.abs(np.fft.rfft(x)) ** 2; fr = np.fft.rfftfreq(len(x), dt); v = np.gradient(p, dt); V = np.abs(np.fft.rfft((v - v.mean()) * np.hanning(m.sum()))) ** 2; band = (fr >= 0.06) & (fr <= 0.10)
        r = {'seconds_counted': T}
        for b in (1, 2, 3): r[f'root_flap_equivalent_range_blade{b}_slope10_MNm'] = del_(f[b - 1], 10)
        r['root_flap_equivalent_range_slope10_mean_of_three_MNm'] = float(np.mean([r[f'root_flap_equivalent_range_blade{b}_slope10_MNm'] for b in (1, 2, 3)])); r['root_edge_equivalent_range_slope10_mean_of_three_MNm'] = float(np.mean([del_(y, 10) for y in g]))
        fa = e['TwrBsMyt'][m] / 1e3; r['tower_base_fore_aft_equivalent_range_slope4_MNm'] = del_(fa, 4); r['tower_base_fore_aft_std_MNm'] = fa.std(); r['pitch_travel_deg_per_s'] = np.abs(np.diff(p)).sum() / T; r['pitch_std_deg'] = p.std(); r['share_of_pitch_variance_between_0.06_and_0.10_Hz_pct'] = 100 * S[band].sum() / S[1:].sum(); r['share_of_pitch_rate_variance_between_0.06_and_0.10_Hz_pct'] = 100 * V[band].sum() / V[1:].sum()
        P = e['GenPwr'][m] / 1e3; r['power_mean_MW'] = P.mean(); r['power_std_MW'] = P.std(); r['power_smallest_MW'] = P.min(); r['power_largest_MW'] = P.max(); w1 = e['RotSpeed'][m]; r['rotor_speed_std_rpm'] = w1.std(); r['rotor_speed_largest_rpm'] = w1.max(); r['smallest_tip_tower_gap_m'] = min(e[f'B{b}N9Clrnc'][m].min() for b in (1, 2, 3)); r['samples_with_step_ringing_pct'] = float(ringing_of(t[t <= end], e['RotSpeed'][t <= end])[1])
        rows[n] = r
    with open(OUT + f'rough_wind{tail}_traces.csv', 'w', newline='') as o:      # 2 Hz, for pictures
        c = csv.writer(o); c.writerow(['run', 'time_s', 'wind_hub_m_s', 'pitch_deg', 'rotor_speed_rpm', 'power_electric_MW', 'root_flap_blade1_MNm', 'tower_base_fore_aft_MNm'])
        for (n, _), k in zip(RUNS, ('published_gains', 'gains_cut_15_pct', 'stiff_blades')):
            e = E[n]; t = e['Time']; fl = e['B1RootMyr'] / 1e6 if 'B1RootMyr' in e else e['RootMyb1'] / 1e3
            for x in np.arange(60, end + 1e-6, 0.5): i = min(int(np.searchsorted(t, x)), len(t) - 1); c.writerow([k, '%.1f' % x, '%.2f' % e['Wind1VelX'][i], '%.2f' % e['BldPitch1'][i], '%.3f' % e['RotSpeed'][i], '%.2f' % (e['GenPwr'][i] / 1e3), '%.1f' % fl[i], '%.1f' % (e['TwrBsMyt'][i] / 1e3)])
    A, B, C = [rows[n] for n, _ in RUNS] + ([dict.fromkeys(rows[RUNS[0][0]], float('nan'))] if len(RUNS) == 2 else []); life(A, B, tail); g = lambda v: '%.4g' % v
    with open(OUT + f'rough_wind{tail}.csv', 'w', newline='') as o:
        c = csv.writer(o); c.writerow(['quantity', 'published_gains', 'gains_cut_15_pct', 'change_pct', 'stiff_blades_published_gains_wake_without_memory'])
        for q in A: ch = '' if q.startswith(('seconds', 'samples')) or abs(A[q]) < 1e-9 else '%.1f' % (100 * (B[q] / A[q] - 1)); c.writerow([q, g(A[q]), g(B[q]), ch, g(C[q])]); print('%-62s %9s %9s %7s %9s' % (q, g(A[q]), g(B[q]), ch, g(C[q])))


def life(A, B, tail=''):
    """What the 12 m/s result does to the whole life. The other winds keep the stiff blade ranges of analysis/loads/fatigue_bins.csv; only the 12 m/s range is swapped, and the winds between are interpolated as loads.py does. Rough: one seed, one wind."""
    R = OUT + '../../analysis/loads/fatigue_bins.csv'; site = json.load(open(OUT + '../../machine.json'))['site']; W = lambda v: math.exp(-(v / site['weibull_A_m_s'])**site['weibull_k']); allu = np.arange(3, 26, 2); pr = [W(max(3, u - 1)) - W(min(25, u + 1)) for u in allu]
    with open(OUT + f'rough_wind{tail}_life.csv', 'w', newline='') as o:
        c = csv.writer(o); c.writerow(['load', 'slope', 'range_12_m_s_published_gains_MNm', 'range_12_m_s_gains_cut_15_pct_MNm', 'damage_ratio_at_12_m_s', 'life_range_1Hz_published_gains_MNm', 'life_range_1Hz_gains_cut_15_pct_MNm', 'life_range_change_pct', 'life_damage_ratio'])
        for load, m, q in (('blade_root_flap_moment', 10, 'root_flap_equivalent_range_slope10_mean_of_three_MNm'), ('tower_base_My', 4, 'tower_base_fore_aft_equivalent_range_slope4_MNm')):
            b = {float(r['wind_bin_m_s']): float(r[f'DEL_1Hz_range_m{m}']) for r in csv.DictReader(open(R)) if r['load'] == load}; us = sorted(b); L = []
            for v in (A[q], B[q]): full = np.interp(allu, us, [v if u == 12 else b[u] for u in us]); L.append(sum(p * f**m for p, f in zip(pr, full))**(1 / m))
            c.writerow([load, m, *('%.4g' % x for x in (A[q], B[q], (A[q] / B[q])**m, L[0], L[1], 100 * (L[1] / L[0] - 1), (L[0] / L[1])**m))]); print(load, 'damage at 12 m/s x%.3g' % (A[q] / B[q])**m, 'life range %.4g to %.4g' % (L[0], L[1]), 'life damage x%.3g' % (L[0] / L[1])**m)


if __name__ == '__main__':
    a = float(sys.argv[1]) if len(sys.argv) > 1 else 360.0
    main(a)
    for tail, stem in (('_seed2', 'hunt/bd_dbemt3_rough12s2'), ('_newer_wake_form', 'hunt/bd_dbemt3n_rough12')):      # a second wind seed; seed 1 with the newer wake form. No stiff blade partner on file
        if (deck.RUNS / stem / 'case.out').exists(): print('\n' + tail); main(a, [(stem, 'published'), (stem + '_g085', 'cut 15 %')], tail)
