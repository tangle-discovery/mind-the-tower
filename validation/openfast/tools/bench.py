"""Which cheaper settings stay stable? Short runs at 10 m/s; the last 6 s should look like the published step."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from deck import *
k = dict(tmax=16, wind={'u': 10}, pitch=0, rpm=7.12, dt_out=0.05, ed={'OoPDefl': 14, 'TTDspFA': 0.35})
MASS = {'ed': {**k['ed'], 'PtfmMass': 100000.0, 'PtfmRIner': 1250000.0, 'PtfmPIner': 1250000.0, 'PtfmYIner': 102500000.0}, 'tp_in_ed': True}
C = {'b/ref': k, 'b/mass01': {**k, **MASS, 'dt': 0.01}, 'b/crct01': {**k, 'dt': 0.01, 'fst': {'NumCrctn': 1}}, 'b/d0067': {**k, 'dt': 0.00666667, 'dt_out': 0.04666669},
     'b/nohvy01': {**k, 'dt': 0.01, 'ed': {**k['ed'], 'PtfmHvDOF': 'False', 'PtfmYDOF': 'False'}}, 'b/mass0067': {**k, **MASS, 'dt': 0.00666667, 'dt_out': 0.04666669},
     'b/nostat': {**k, 'sd': {'SttcSolve': 'False'}}, 'b/nohd': {**k, 'fst': {'CompHydro': 0}}}
def report(names, ref, t0):
    for n in names:
        try: e = load(n)
        except Exception as x: print(n, 'no output'); continue
        we = e['Time'] > t0; m = re.search(r'Simulation CPU Time:\s+([\d.]+) (\w+)', read(RUNS / n / 'log.txt'))
        print(f'{n:14s} cpu', m.group(1, 2) if m else 'aborted', {c: '%.5g/%.4g' % (e[c][we].mean(), np.ptp(e[c][we])) for c in ('OoPDefl1', 'RootMyb1', 'RotThrust', 'YawBrTDxt', '-ReactMYss', 'GenPwr')})
if __name__ == '__main__':
    sel = {n: C[n] for n in sys.argv[1:]} if len(sys.argv) > 1 else C
    runall(list(sel.items())); report(sel, 'b/ref', 10)
