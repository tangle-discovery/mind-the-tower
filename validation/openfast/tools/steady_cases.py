"""Queue the steady uniform wind cases, started from the published operating point so they settle quickly."""
import json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
from queue_run import put
ROOT = __file__.rsplit('/validation/', 1)[0]
P = np.array(json.load(open(ROOT + '/reference/iea15.json'))['performance']['rows'])
WINDS = sorted([*range(3, 26), 9.5, 10.5, 10.66, 11.5])
def start(u): return dict(pitch=round(float(np.interp(u, P[:, 0], P[:, 1])), 3), rpm=round(float(np.interp(u, P[:, 0], P[:, 5])), 3))
def tmax(u): return 130 if u < 7 else 90      # the drift columns in steady.csv show whether that was long enough
if __name__ == '__main__':
    for u in WINDS:
        put(f'steady/ed_{u:g}', 9 if u in (8, 25) else 10 if u in (5, 7, 9, 11, 14, 21) else 11, tmax=tmax(u), wind={'u': u}, ed={'OoPDefl': 8, 'TTDspFA': 0.25}, **start(u))
