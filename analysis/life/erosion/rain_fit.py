#!/usr/bin/env python3
"""Hourly rain and wind at Nantucket (ASOS station ACK) -> the rain climate used by erosion.mjs.

Raw files are not in the repository (6 MB). Get them again with:
  https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=ACK&data=p01m&data=sknt&data=tmpc&year1=YYYY...
  (Iowa Environmental Mesonet archive of the US National Weather Service ASOS network, routine hourly reports)
Usage: python3 -I rain_fit.py <directory with ack_*.csv>
Writes rain_nantucket.json next to this file: lognormal fit of hourly rain, share of wet hours, and how much
windier it is when it rains. The wind is mapped to the hub by rank, so the site Weibull stays what machine.json says.
"""
import csv, glob, json, math, os, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
rows, files = {}, sorted(glob.glob(os.path.join(sys.argv[1], 'ack_*.csv')))
for f in files:
    for r in csv.DictReader(open(f)):
        try:
            p = 0.0 if r['p01m'] in ('null', '') else float(r['p01m'])
            rows[r['valid']] = (p, float(r['sknt']) * 0.5144, float(r['tmpc']))
        except (ValueError, TypeError, KeyError):
            pass
a = np.array(list(rows.values()))
yrs = len(a) / 8766
p, u, t = a.T
rank = (np.argsort(np.argsort(u + 1e-6 * np.random.default_rng(1).random(len(u)))) + 0.5) / len(u)
A, k = 9.767, 2.12
hub = A * (-np.log(1 - rank)) ** (1 / k)
wet = (p >= 0.1) & (t > 1.0)      # liquid only: above +1 C. Snow is left out.
I = p[wet]
mu, sg = np.log(I).mean(), np.log(I).std()
cls = []
for lo, hi in ((0.1, 1), (1, 3), (3, 10), (10, 200)):
    m = (I >= lo) & (I < hi)
    cls.append({'from_mm_h': lo, 'to_mm_h': hi, 'hours_per_year': round(m.sum() / yrs, 2), 'mm_per_year': round(I[m].sum() / yrs, 1), 'mean_hub_wind_m_s': round(hub[wet][m].mean(), 2)})
out = {'station': 'Nantucket, Massachusetts, ASOS ACK, routine hourly reports', 'kind': 'measured', 'years_of_data': round(yrs, 2),
       'mm_per_year_all': round(p.sum() / yrs, 1), 'mm_per_year_liquid': round(I.sum() / yrs, 1), 'wet_fraction': round(wet.mean(), 5), 'lognormal_mu_ln_mm_h': round(mu, 4), 'lognormal_sigma': round(sg, 4),
       'lognormal_mm_per_year': round(wet.mean() * 8766 * math.exp(mu + sg * sg / 2), 1),
       'hub_wind_mean_all': round(hub.mean(), 3), 'hub_wind_mean_in_rain': round(hub[wet].mean(), 3), 'wind_factor_in_rain': round(hub[wet].mean() / hub.mean(), 4), 'classes': cls,
       'note': 'Hourly totals hide the peaks inside the hour; 10 minute data would shorten the lives a little. Wind mapped by rank onto the site Weibull at hub height.'}
# joint histogram for the second method: hub wind bins 1 m/s, rain bins log spaced
wb = np.arange(0, 41, 1.0); rb = np.array([0.1, 0.3, 0.6, 1, 1.5, 2.2, 3.2, 4.7, 7, 10, 15, 22, 33, 60, 200])
H, _, _ = np.histogram2d(hub[wet], I, bins=(wb, rb)); S, _, _ = np.histogram2d(hub[wet], I, bins=(wb, rb), weights=I)
out['joint'] = {'wind_edges': wb.tolist(), 'rain_edges': rb.tolist(), 'hours_per_year': [[round(x, 4) for x in r] for r in (H / yrs)], 'mm_per_year': [[round(x, 4) for x in r] for r in (S / yrs)]}
json.dump(out, open(os.path.join(here, 'rain_nantucket.json'), 'w'), separators=(',', ':'))
print(json.dumps({k: v for k, v in out.items() if k != 'joint'}, indent=1))
