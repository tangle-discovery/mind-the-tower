"""TurbSim boxes from the published input file's layout: Kaimal spectra, IEC coherence, 21 x 21 points over 252 m, every 0.1 s.
Tower points below the grid are written too (the grid ends at 24 m, the tower starts at 15 m).
One processor thread only: with four threads, the matrix library made a box take over ten minutes instead of seconds.
"""
import fcntl, os, subprocess, time
from pathlib import Path
import deck
SHEAR, IREF = 0.11, 0.14      # machine.json site: shear exponent 0.11, turbulence Iref 0.14 (IEC class B)


def box(u, seed, kind='NTM', tmax=700, ti=None, shear=SHEAR, step=0.1, grid=21):
    """Return the path of a .bts file, making it if needed. kind NTM or 1ETM; ti (percent) overrides the class."""
    name = f'{kind}_u{u:g}_s{seed}_t{tmax:g}' + (f'_ti{ti:g}' if ti else '') + (f'_sh{shear:g}' if shear != SHEAR else '')
    d = deck.RUNS / 'wind'; d.mkdir(parents=True, exist_ok=True); out = d / f'{name}.bts'
    with open(d / f'{name}.lock', 'w') as lk:      # jobs are separate processes, so the lock is a file
        fcntl.flock(lk, fcntl.LOCK_EX)
        while out.exists() and out.stat().st_size == 0 and time.time() - out.stat().st_mtime < 1800: time.sleep(2)
        if out.exists() and out.stat().st_size: return str(out)
        t = deck.read(deck.PIN / 'IEA-15-240-RWT/Wind/IEA15MW_IEC_ETM_U50.0_Seed60362647.in')
        for k, v in (('RandSeed1', 1000 * seed + 7), ('NumGrid_Z', grid), ('NumGrid_Y', grid), ('WrADTWR', 'True'), ('TimeStep', step), ('AnalysisTime', tmax), ('UsableTime', tmax), ('IECturbc', ti or 'B'), ('IEC_WindType', kind),
                     ('URef', u), ('PLExp', shear), ('SCMod1', '"IEC"'), ('SCMod2', '"IEC"'), ('SCMod3', '"IEC"'), ('InCDec1', '"default"'), ('InCDec2', '"default"'), ('InCDec3', '"default"'),
                     ('CohExp', '"default"'), ('ScaleIEC', 1)):
            t = deck.setv(t, k, v)
        inp = d / f'{name}.part.inp'; inp.write_text(t)
        r = subprocess.run([str(deck.ENV / 'bin/turbsim'), inp.name], cwd=d, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1'))
        part = inp.with_suffix('.bts')
        if not part.exists() or not part.stat().st_size: raise RuntimeError(r.stdout[-600:])
        part.rename(out)                             # appears whole or not at all
        return str(out)
