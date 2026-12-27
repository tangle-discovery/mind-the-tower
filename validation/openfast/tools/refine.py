"""Refinement: the same cases with half the time step, twice the blade nodes, and the coarser mesh used for the ten minute runs.
usage: refine.py queue | reduce        (reduce writes refinement.csv)
"""
import csv, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from queue_run import put
from steady_cases import start
from fatigue import damage_sum
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
V = {'dt005': dict(dt=0.005), 'n99': dict(adnodes='99', ed={'BldNodes': 99}), 'coarse': dict(adnodes='26', mdiv=2.5, ed={'BldNodes': 25})}
WHAT = {'dt005': 'half the time step (0.005 s)', 'n99': 'twice the blade nodes (99 aero, 99 structural)', 'coarse': 'coarser mesh of the ten minute runs (26 aero, 25 structural, 2.5 m wave load pieces)'}


def queue():
    for u in (10.66, 18):
        k = dict(tmax=90, wind={'u': u}, **start(u)); E = {'OoPDefl': 8, 'TTDspFA': .25}
        for v, m in V.items(): put(f'refine/st{u:g}_{v}', 27, **{**k, **m, 'ed': {**E, **m.get('ed', {})}})
    import cases
    k = dict(tmax=240, wind={'ts': dict(u=13, seed=113, kind='NTM')}, waves=cases.sea(13, 113), **start(13))
    for v, m in {'base': {}, **V}.items(): put(f'refine/turb13_{v}', 26, **{**k, **m})


def stats(n, turb):
    e = deck.load(n); T = e['Time']
    if turb: w = T >= 60
    else: a = np.unwrap(np.radians(e['Azimuth'])) / 2 / np.pi; w = a > a[-1] - 3
    s = lambda c: e[c][w]; dur = T[w][-1] - T[w][0]; D = lambda c, m, k=1e-3: (damage_sum(s(c), m) / dur)**(1 / m) * k; clr = min(s(f'B{b}N9Clrnc').min() for b in (1, 2, 3))
    r = {'mean power MW': s('GenPwr').mean() / 1e3, 'mean aero thrust MN': s('RtAeroFxh').mean() / 1e6, 'mean pitch deg': s('BldPitch1').mean(), 'mean tip out of plane m': s('OoPDefl1').mean(), 'min tip clearance m': clr, 'max root flap moment MNm': max(s(f'RootMyb{b}').max() for b in (1, 2, 3)) / 1e3,
         'max root edge moment MNm': max(np.abs(s(f'RootMxb{b}')).max() for b in (1, 2, 3)) / 1e3, 'max mudline fore-aft moment MNm': s('-ReactMYss').max() / 1e6}
    if turb: r.update({'flap DEL m10 1Hz MNm': D('RootMyb1', 10), 'edge DEL m10 1Hz MNm': D('RootMxb1', 10), 'tower base DEL m4 1Hz MNm': D('TwrBsMyt', 4), 'yaw bearing My DEL m4 1Hz MNm': D('YawBrMyp', 4), 'pitch travel deg per hour': np.abs(np.diff(s('BldPitch1'))).sum() / dur * 3600})
    return r


def reduce():
    rows = []
    for base, fam, turb, what in (('steady/ed_10.66', 'refine/st10.66', 0, 'steady 10.66 m/s'), ('steady/ed_18', 'refine/st18', 0, 'steady 18 m/s'), ('refine/turb13_base', 'refine/turb13', 1, 'normal turbulence 13 m/s, 180 s, same wind and waves')):
        if not (deck.RUNS / base / 'case.outb').exists(): continue
        b = stats(base, turb)
        for v in V:
            if not (deck.RUNS / f'{fam}_{v}' / 'done.json').exists(): print('pending', fam, v); continue
            x = stats(f'{fam}_{v}', turb); rows += [[what, WHAT[v], q, '%.5g' % b[q], '%.5g' % x[q], '%.4g' % (x[q] - b[q]), '%.2f' % (100 * (x[q] / b[q] - 1))] for q in b]
    with open(OUT + 'refinement.csv', 'w', newline='') as f: csv.writer(f).writerows([['case', 'change', 'quantity_and_unit', 'as_used', 'changed', 'difference', 'difference_pct'], *rows])
    for r in rows: print(*r, sep=' | ')


if __name__ == '__main__': queue() if sys.argv[1] == 'queue' else reduce()
