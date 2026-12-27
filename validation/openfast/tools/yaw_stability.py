"""Is a 0.01 s step stable once the transition piece mass sits in ElastoDyn? Second differences of the yaw signals in 4 s blocks, growth means instability."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from deck import *
from steady_cases import start
E = {'OoPDefl': 8, 'TTDspFA': .25}
k = dict(tmax=23, wind={'u': 12}, dt=0.01, dt_out=0.01, tp_in_ed=True, ed=E, **start(12))
C = {'y/published_005': {**k, 'dt': 0.005, 'tp_in_ed': False}, 'y/tp_01': k, 'y/tp_01_u25': {**k, 'wind': {'u': 25}, **start(25), 'tmax': 45}, 'y/tp_01_damp3': {**k, 'srv': {'YawDamp': 1.4434e7}, 'tmax': 45}, 'y/tp_0067': {**k, 'dt': 1/150, 'dt_out': 1/75, 'tmax': 45}}
if __name__ == '__main__':
    runall([(n, v) for n, v in C.items() if not (RUNS / n / 'case.outb').exists() or '-f' in sys.argv])
    ref = load('y/published_005')
    for n in C:
        e = load(n); T = e['Time']; print(n)
        for c in ('NacYaw', 'YawBrMzp', '-ReactFZss', '-ReactMYss', 'RootMyb1', 'RootMxb1'):
            r = [np.diff(e[c][(T >= a) & (T < a + 4)], 2).std() for a in np.arange(3, T[-1] - 1, 4)]; w = T > 14
            print('  %-11s' % c, ' '.join('%.1e' % v for v in r), ' last 9 s mean/swing %.5g / %.4g' % (e[c][w].mean(), np.ptp(e[c][w])), ' published step %.5g / %.4g' % (ref[c][ref['Time'] > 14].mean(), np.ptp(ref[c][ref['Time'] > 14])))
