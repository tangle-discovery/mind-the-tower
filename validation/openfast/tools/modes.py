"""Blade and tower frequencies by linearising OpenFAST with the wind off. usage: modes.py queue | reduce
Blade cases: only blade motion is free, so each eigenvalue is a blade mode in the turning frame (three equal blades).
Support cases: rotor parked, everything free, water and monopile on; the published 0.17 Hz includes soil springs, this deck is clamped at the seabed.
"""
import csv, json, re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from queue_run import put
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
NOTWR = {k: 'False' for k in ('YawDOF', 'TwFADOF1', 'TwFADOF2', 'TwSSDOF1', 'TwSSDOF2', 'GenDOF')}
def lin(t): return {'Linearize': 'True', 'CalcSteady': 'False', 'NLinTimes': 1, 'LinTimes': t, 'LinInputs': 0, 'LinOutputs': 0, 'CompInflow': 0, 'CompAero': 0, 'CompServo': 0, 'OutFileFmt': 2}


def queue():
    still = {'u': 0.1}
    for rpm in (0, 7.5):
        for pitch in ((0, 90) if rpm == 0 else (0,)):
            put(f'modes/ed_{rpm:g}rpm_p{pitch}', 5, tmax=0.2, wind=still, pitch=pitch, rpm=rpm, subst=False, fst={**lin(0.1), 'Gravity': 0.0}, ed=NOTWR)
            put(f'modes/bd_{rpm:g}rpm_p{pitch}', 5, tmax=0.1, wind=still, pitch=pitch, rpm=rpm, subst=False, beamdyn=True, dt=0.001, dt_out=0.01, fst={**lin(0.05), 'Gravity': 0.0}, ed=NOTWR)
    put('modes/support', 5, tmax=0.2, wind=still, pitch=90, rpm=0, fst=lin(0.1), ed={'GenDOF': 'False'})
    put('modes/support_clamped_base', 5, tmax=0.2, wind=still, pitch=90, rpm=0, subst=False, fst=lin(0.1), ed={'GenDOF': 'False'})


def amatrix(p):
    """A matrix and state names from a .lin file."""
    L = deck.read(p).splitlines(); i = next(k for k, l in enumerate(L) if l.startswith('A:')); n = int(L[i].split()[1])
    A = np.array([[float(x) for x in l.split()] for l in L[i + 1:i + 1 + n]])
    j = next(k for k, l in enumerate(L) if 'Order of continuous states' in l) + 3
    names = [re.split(r'\s{2,}|\t', l.strip(), maxsplit=3)[-1] for l in L[j:j + n]]
    return A, names


def eig(A, names):
    w, v = np.linalg.eig(A); keep = w.imag > 1e-3; w, v = w[keep], v[:, keep]; o = np.argsort(abs(w)); r = []
    for k in o:
        s = np.abs(v[:, k]); s = s / s.max(); top = np.argsort(-s)[:3]
        r.append((abs(w[k]) / 2 / np.pi, -100 * w[k].real / abs(w[k]), [names[i] for i in top], v[:, k]))
    return r


def bd_shape(names, vec, blade='BD_1'):
    """Tip motion of one blade from its displacement states: flapwise x, edgewise y (m) and twist z (rad)."""
    g = lambda what: next(abs(vec[i]) for i, n in enumerate(names) if n.startswith(f'{blade} finite element node 11 ') and what in n)
    return g('translational displacement in X'), g('translational displacement in Y'), g('rotational displacement in Z')


def blade_rows(name, rpm, model):
    A, names = amatrix(deck.RUNS / name / 'case.1.lin'); names = [re.sub(r'^\d+\s+', '', n) for n in names]; seen, out, n = [], [], {}
    for hz, z, top, v in eig(A, names):
        if hz > 8 or any(abs(hz - a) < 2e-4 * a for a in seen): continue
        seen.append(hz)
        if model == 'ElastoDyn':
            lab = 'flap' if 'flapwise' in top[0] or 'flapwise' in re.sub(r'^\d+\s+', '', top[0]) else 'edge'; mot = ''
        else:
            x, y, r = max((bd_shape(names, v, f'BD_{b}') for b in (1, 2, 3)), key=max); k = np.hypot(x, y)
            lab = 'torsion' if r * 5 > k else ('flap' if x > y else 'edge'); mot = 'tip flap:edge:twist = 1 m basis %.2f : %.2f : %.1f deg' % (x / k, y / k, np.degrees(r / k))
        n[lab] = n.get(lab, 0) + 1
        if f'{lab} {n[lab]}' not in ('flap 1', 'flap 2', 'edge 1', 'edge 2', 'torsion 1'): continue
        if model == 'BeamDyn' and rpm > 0: mot = 'NOT CONFIRMED (turning lowers the edge frequency here, which is suspicious; free decay check to come); ' + mot
        out.append([model, rpm, f'{lab} {n[lab]}', float('%.4g' % hz), float('%.3g' % z), mot])
    return out


PUB = {'flap 1': 0.555, 'edge 1': 0.642, 'tower 1 fore-aft': 0.17, 'tower 1 side-side': 0.17}
def reduce():
    rows = []
    for rpm in (0, 7.5):
        for m, p in (('ElastoDyn', 'ed'), ('BeamDyn', 'bd')): rows += [['blade, ' + r[0], *r[1:]] for r in blade_rows(f'modes/{p}_{rpm:g}rpm_p0', rpm, m)]
    for name, lab in (('modes/support', 'tower and monopile clamped at the seabed, with water'), ('modes/support_clamped_base', 'tower clamped at its base (15 m), no monopile')):
        A, names = amatrix(deck.RUNS / name / 'case.1.lin'); names = [re.sub(r'^\d+\s+', '', n) for n in names]; seen = {}
        for hz, z, top, v in eig(A, names):
            if hz > 5: continue
            q = {n: abs(v[i]) for i, n in enumerate(names) if 'First time derivative' not in n}; best = max(q, key=q.get)
            for key, w in (('tower 1 fore-aft', '1st tower fore-aft'), ('tower 1 side-side', '1st tower side-to-side'), ('tower 2 fore-aft', '2nd tower fore-aft'), ('tower 2 side-side', '2nd tower side-to-side')):
                s1 = next((q[n] for n in q if w in n), 0) / max(q.values())
                if s1 > 0.5 and key not in seen: seen[key] = 1; rows.append([lab, 0, key, float('%.4g' % hz), float('%.3g' % z), 'rotor parked, blades feathered; damping from a single precision linearisation, not reliable below 0.3 pct'])
    rows = [r[:5] + [PUB.get(r[2], ''), '%.3g' % (100 * (r[3] / PUB[r[2]] - 1)) if r[2] in PUB else '', r[5]] for r in rows]
    with open(OUT + 'modes.csv', 'w', newline='') as f:
        csv.writer(f).writerows([['part_and_model', 'rotor_speed_rpm', 'mode', 'frequency_Hz', 'damping_ratio_pct', 'published_Hz', 'difference_pct', 'note'], *rows])
    for r in rows: print(*r, sep=' | ')


if __name__ == '__main__':
    queue() if sys.argv[1] == 'queue' else reduce()
