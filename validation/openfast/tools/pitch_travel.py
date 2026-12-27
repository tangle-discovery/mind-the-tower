"""Pitch motion for the bearing people, from the normal turbulence runs.
pitch_travel.csv: rainflow of the pitch angle, cycles per year by amplitude and mean, weighted by the site Weibull.
pitch_travel_bins.csv: per wind bin, hours a year, travel, rate, share of time standing still.
"""
import csv, json, math, re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from fatigue import rainflow
from gusts import finished, OUT
SITE = json.load(open(__file__.rsplit('/validation/', 1)[0] + '/machine.json'))['site']
A, K = SITE['weibull_A_m_s'], SITE['weibull_k']
AMP = [0.01, 0.05, 0.1, 0.25, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12]           # deg, half of a rainflow range
MEAN = [-1, 0.5, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 30]


WINDS = []
def hours(u):      # each wind that ran stands for the range half way to its neighbours, 3 to 25 m/s in all
    i = WINDS.index(u); lo = 3 if i == 0 else (WINDS[i - 1] + u) / 2; hi = 25 if i == len(WINDS) - 1 else (WINDS[i + 1] + u) / 2; return 8766 * (math.exp(-(lo / A)**K) - math.exp(-(hi / A)**K))


def main():
    by = {}
    for n in finished('ntm/'): by.setdefault(int(re.match(r'ntm/u(\d+)_', n)[1]), []).append(n)
    WINDS[:] = sorted(by)
    H = np.zeros((len(AMP) - 1, len(MEAN) - 1)); T = np.zeros_like(H); bins, small = [], 0.0
    for u in sorted(by):
        s = []
        for n in by[u]:
            e = deck.load(n); w = e['Time'] >= 60; t, p = e['Time'][w], e['BldPitch1'][w]; hrs = (t[-1] - t[0]) / 3600; r, m, c = rainflow(np.round(p, 3)); k = hours(u) / hrs / len(by[u])
            h, _, _ = np.histogram2d(r / 2, m, [AMP, MEAN], weights=c * k); H += h; g, _, _ = np.histogram2d(r / 2, m, [AMP, MEAN], weights=2 * r * c * k); T += g; small += float((2 * r * c)[r / 2 < AMP[0]].sum() * k)
            v = np.diff(p) / np.diff(t); s.append((np.abs(np.diff(p)).sum() / hrs, np.abs(v).max(), np.sqrt((v**2).mean()), p.min(), p.max(), p.mean(), 100 * (np.abs(v) < 0.005).mean()))
        q = np.array(s); bins.append([u, len(s), round(hours(u)), round(q[:, 0].mean(), 1), round(q[:, 0].mean() * hours(u)), round(q[:, 1].max(), 2), round(q[:, 2].mean(), 3), round(q[:, 3].min(), 2), round(q[:, 4].max(), 2), round(q[:, 5].mean(), 2), round(q[:, 6].mean(), 1)])
    with open(OUT + 'pitch_travel.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['amplitude_from_deg', 'amplitude_to_deg', 'mean_pitch_from_deg', 'mean_pitch_to_deg', 'cycles_per_year', 'travel_per_year_deg'])
        for i in range(len(AMP) - 1):
            for j in range(len(MEAN) - 1):
                if H[i, j] > 0: w.writerow([AMP[i], AMP[i + 1], MEAN[j], MEAN[j + 1], round(H[i, j]), round(T[i, j])])
    with open(OUT + 'pitch_travel_bins.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['wind_bin_m_s', 'seeds_of_about_5_minutes', 'hours_per_year_at_site', 'travel_deg_per_hour', 'travel_deg_per_year', 'max_rate_deg_s', 'rms_rate_deg_s', 'min_pitch_deg', 'max_pitch_deg', 'mean_pitch_deg', 'time_standing_still_pct'], *bins])
    tot = sum(b[4] for b in bins); miss = 'none, the winds that ran stand for all of 3 to 25 m/s'
    for b in bins: print(*b)
    print('travel per year %.3g deg over bins with runs; bins missing %s; share of travel in cycles below %.2f deg amplitude: %.2f %%' % (tot, miss, AMP[0], 100 * small / tot if tot else 0)); print('cycles per year by amplitude', dict(zip([f'{a}-{b}' for a, b in zip(AMP, AMP[1:])], H.sum(1).round().tolist())))
    return tot


if __name__ == '__main__': main()
