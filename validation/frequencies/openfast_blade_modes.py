"""Blade frequencies of the published decks by linearising OpenFAST: ElastoDyn, then BeamDyn. Blades only: tower, foundation, generator and yaw locked,
no gravity, no air, no water, rotor stopped or turning at a set speed. Decks are copied to a scratch folder and switched there; the published files are not touched.
Usage: python openfast_blade_modes.py <folder of OpenFAST decks> <openfast binary> <scratch folder>   Writes openfast_blade_modes.csv"""
import sys, os, re, shutil, subprocess, csv
import numpy as np
src, exe, scr = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__))
def sub(path, d):
    L = open(path, errors='replace').read().split('\n')
    for k, v in d.items():
        hit = [i for i, l in enumerate(L) if re.match(r'^\s*\S+(\s*,\s*\S+)*\s+' + re.escape(k) + r'\s', l)]
        if not hit: raise SystemExit(f'{k} not found in {path}')
        L[hit[0]] = f'{v}   {k}   - switched by openfast_blade_modes.py'
    open(path, 'w').write('\n'.join(L))
def drop(path, keys):  # lines that OpenFAST 3.5.3 does not know (the decks are written for the next version)
    L = open(path, errors='replace').read().split('\n'); open(path, 'w').write('\n'.join(l for l in L if not any(re.search(r'\s' + k + r'\s', l) for k in keys)))
def eig(lin):
    T = open(lin).read().split('\n'); i = [k for k, l in enumerate(T) if l.startswith('A:')][0]; n = int(T[i].split()[1]); m = int(T[i].split()[3])
    A = np.array([[float(x) for x in T[i + 1 + r].split()] for r in range(n)]); w = np.linalg.eigvals(A); w = w[w.imag > 1e-6]; w = w[np.argsort(abs(w))]
    return [(abs(x) / 2 / np.pi, -x.real / abs(x)) for x in w]
rows = [['code', 'rpm', 'mode', 'freq_Hz', 'damping_ratio']]
for code, comp in (('ElastoDyn', 1), ('BeamDyn', 2)):
    for rpm in (0., 7.5):
        d = os.path.join(scr, f'{code}_{rpm:g}'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for f in ('IEA-15-240-RWT', 'IEA-15-240-RWT-Monopile'): shutil.copytree(os.path.join(src, f), os.path.join(d, f), ignore=shutil.ignore_patterns('Wind', '*.bts'))
        M = os.path.join(d, 'IEA-15-240-RWT-Monopile'); fst = os.path.join(M, 'IEA-15-240-RWT-Monopile.fst'); T = 1. if rpm == 0 else 10.
        sub(fst, dict(CompElast=comp, CompInflow=0, CompAero=0, CompServo=0, CompHydro=0, CompSub=0, Gravity='0.0', TMax=T, DT=0.005 if comp == 1 else 0.001, Linearize='True', NLinTimes=1, LinTimes=T / 2, LinInputs=0, LinOutputs=0, OutFileFmt=1))
        drop(fst, ['CompSeaSt', 'SeaStFile'])
        drop(os.path.join(M, 'IEA-15-240-RWT-Monopile_ElastoDyn.dat'), ['HubIner_Teeter', 'PtfmXYIner', 'PtfmYZIner', 'PtfmXZIner', 'YAW-FRICTION', 'YawFrctMod', 'M_CSmax', 'M_FCSmax', 'M_MCSmax', 'M_CD', 'M_FCD', 'M_MCD', 'sig_v', 'sig_v2', 'OmgCut'])
        off = {k: 'False' for k in ('GenDOF', 'YawDOF', 'TwFADOF1', 'TwFADOF2', 'TwSSDOF1', 'TwSSDOF2', 'PtfmSgDOF', 'PtfmSwDOF', 'PtfmHvDOF', 'PtfmRDOF', 'PtfmPDOF', 'PtfmYDOF')}
        sub(os.path.join(M, 'IEA-15-240-RWT-Monopile_ElastoDyn.dat'), dict(RotSpeed=rpm, **off))
        r = subprocess.run([exe, os.path.basename(fst)], cwd=M, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1')); lin = [f for f in os.listdir(M) if f.endswith('.lin')]
        if not lin: print(code, rpm, 'no linearisation:', r.stdout[-700:]); continue
        e = eig(os.path.join(M, lin[0])); k = 3; got = [e[i] for i in range(0, min(len(e), 3 * 8), k)]  # three blades give each blade mode three times
        for i, (f, z) in enumerate(got): rows.append([code, rpm, i + 1, round(f, 4), round(z, 5)])
        print(code, rpm, [f'{f:.4f}' for f, _ in e[:18]], flush=True)
with open(os.path.join(here, 'openfast_blade_modes.csv'), 'w', newline='') as f: csv.writer(f).writerows(rows)
