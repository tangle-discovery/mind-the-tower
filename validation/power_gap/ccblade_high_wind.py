"""CCBlade at 20 and 25 m/s at the published pitch and speed, terms on and off, to find the cause of the high wind power miss.
Writes ccblade_high_wind.csv; ours_high_wind.mjs puts our model beside it."""
import sys, os, json, runpy, csv, io, contextlib
here = os.path.dirname(os.path.abspath(__file__)); os.environ['IEA15_AIRFOILS'] = '/none'
src = open(os.path.join(here, 'ccblade_terms.py')).read().split('rows = []')[0]; ns = {'__file__': os.path.join(here, 'ccblade_terms.py')}; exec(compile(src, 'terms', 'exec'), ns)
import numpy as np
Rc = 120.97 * np.cos(np.radians(4)); out = [['V', 'pitch_deg', 'case', 'P_MW', 'T_MN']]
W = dict(tilt=6., shear=.12, sect=4)
for V, pit in ((20.0299, 17.767), (25.0, 22.829)):
    om = 7.5175 * np.pi / 30
    for name, k in (('flat', dict(cone=0., prebend=False)), ('cone', dict(prebend=False)), ('prebend', dict(cone=0.)), ('cone_prebend', {}), ('table', W), ('table_table_polars', dict(smooth=False, **W)), ('table_minus_0.1deg', dict(dp=-.1, **W))):
        dp = k.pop('dp', 0.) if 'dp' in k else 0.; k = dict(k); cone = k.get('cone', 4.); R = 120.97 * np.cos(np.radians(cone))
        cp, ct = ns['run'](U=V, tsr=om * R / V, pitch=pit + dp, **k); q = .5 * 1.225 * np.pi * R * R * V * V; out.append([V, pit + dp, name, round(cp * q * V / 1e6, 4), round(ct * q / 1e6, 5)]); print(out[-1], flush=True)
with open(os.path.join(here, 'ccblade_high_wind.csv'), 'w', newline='') as f: csv.writer(f).writerows(out)
