"""AeroDyn blade files with fewer or more nodes than the published 50, for the refinement check and for cheaper long runs."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import re
import numpy as np
import deck


def blade(kind):
    """kind '26' keeps every second node and the tip; '99' adds a node halfway between each pair. Returns (path, tip node number)."""
    src = deck.shared() / deck.COMMON / f'{deck.COMMON}_AeroDyn15_blade.dat'; L = deck.read(src).splitlines()
    i = next(k for k, l in enumerate(L) if '(m)' in l and '(deg)' in l) + 1; a = np.array([[float(x) for x in l.split()] for l in L[i:] if l.strip()])
    if kind == '26': b = np.vstack([a[0:49:2], a[-1]])
    elif kind == '99':
        m = (a[1:] + a[:-1]) / 2; m[:, 6] = a[:-1, 6]; b = np.empty((99, a.shape[1])); b[0::2] = a; b[1::2] = m
    else: raise ValueError(kind)
    L[i - 3] = f'{len(b)}          NumBlNds    - Number of blade nodes used in the analysis (-)'
    p = src.with_name(f'ad_blade_{kind}.dat')
    p.write_text('\n'.join(L[:i] + [' '.join('%.12e' % x if j != 6 else str(int(round(x))) for j, x in enumerate(r)) for r in b]) + '\n')
    return str(p), len(b)
