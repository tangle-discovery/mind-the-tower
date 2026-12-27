"""BeamDyn blades: step trials, a ring-down check of the blade frequencies when turning, and the five steady winds. usage: beamdyn_cases.py try | ring | steady | ringreduce"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
from queue_run import put
from steady_cases import start
from modes import NOTWR
BASE = dict(beamdyn=True, tp_in_ed=True, dt=0.0025, dt_out=0.05)


def tries(prio):
    k = dict(tmax=3, wind={'u': 10}, pitch=0, rpm=7.12, **BASE)
    put('bt/a_dt0025', prio, **k); put('bt/b_dt0025_refine1', prio, **{**k, 'bd': {'refine': 1}}); put('bt/c_dt00333_refine1', prio, **{**k, 'dt': 1 / 300, 'bd': {'refine': 1}}); put('bt/d_dt005_corr', prio, **{**k, 'dt': 0.005, 'bd': {'refine': 1}, 'fst': {'NumCrctn': 2}})


def ring(prio):
    """No wind, tower and generator fixed; every blade pitches 2 deg at 8 deg/s after 1 s, then rings."""
    srv = {'PCMode': 0, 'VSContrl': 0, 'GenModel': 1, 'TimGenOn': 9999.9, **{f'TPitManS({i})': 1.0 for i in (1, 2, 3)}, **{f'PitManRat({i})': 8.0 for i in (1, 2, 3)}, **{f'BlPitchF({i})': 2.0 for i in (1, 2, 3)}}
    for rpm in (0, 7.5):
        k = dict(tmax=41, wind={'u': 0.1}, pitch=0, rpm=rpm, subst=False, srv=srv, fst={'Gravity': 0.0, 'CompInflow': 0, 'CompAero': 0})
        put(f'ring/ed_{rpm:g}', prio, ed=NOTWR, **{**k, 'dt_out': 0.05}); put(f'ring/bd_{rpm:g}', prio, ed=NOTWR, **{**k, **BASE})


def steady(prio, winds=(8, 10.5, 12, 18, 25), tmax=60):
    import deck
    for u in winds:
        try: e = deck.load(f'steady/ed_{u:g}'); s = dict(pitch=round(float(e['BldPitch1'][-1]), 3), rpm=round(float(e['RotSpeed'][-1]), 3))      # the ElastoDyn answer is a good place to start
        except FileNotFoundError: s = start(u)
        put(f'steady/bd_{u:g}', prio, tmax=tmax, wind={'u': u}, **s, **BASE)


def fixed(prio, winds=(10, 10.66, 8, 12, 18, 25), tmax=14):
    """What twist does, by itself: ElastoDyn and BeamDyn blades at the same speed and pitch (those ElastoDyn settled at with the controller on),
    controller off, tower and ground rigid, same aero mesh. The blade settles in a few seconds, so one turn after 5 s is enough."""
    import deck
    for i, u in enumerate(winds):
        e = deck.load(f'steady/ed_{u:g}'); k = dict(tmax=tmax, wind={'u': u}, pitch=round(float(e['BldPitch1'][-1]), 3), rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0})
        d = {**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}
        put(f'twist/ed_{u:g}', prio, **k, ed={**d, 'OoPDefl': float(e['OoPDefl1'][-1])}); put(f'twist/bd_{u:g}', prio + (i > 1), **{**k, **BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, ed=d)


def fixed_power(prio):
    """Above rated wind the controller would answer twist by pitching less. A second BeamDyn run at less pitch lets twist.py interpolate to equal power."""
    import deck
    for u, p in ((10.66, 0.5), (12, 4.6), (18, 13.6), (25, 20.9)):
        e = deck.load(f'steady/ed_{u:g}'); d = {**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}
        put(f'twist/bdp_{u:g}', prio, tmax=14, wind={'u': u}, pitch=p, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, **{**BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, ed=d)


HIGH = tuple(f'B1N{k}{q}' for k in (5, 6, 7, 8) for q in ('Alpha', 'Cl', 'Cd', 'Vrel', 'AxInd', 'TnInd', 'Fx', 'Fy'))      # stations 13, 17, 21, 23 of 26 are 49, 65, 82 and 90 percent of the blade length


def high_wind(prio):
    """The physicist's question about 18 and 25 m/s: the held pitch runs again with angles of attack and forces at 50, 65, 80 and 90 percent of the blade, and BeamDyn at a second pitch to find where it makes 15 MW."""
    import deck
    for u, p2 in ((25, 20.9), (18, 13.6)):
        e = deck.load(f'steady/ed_{u:g}'); p1 = round(float(e['BldPitch1'][-1]), 3); d = {**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}
        k = dict(tmax=14, wind={'u': u}, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, ad_out=HIGH, hiout=True)
        put(f'high/ed_{u}', prio, **k, pitch=p1, ed={**d, 'OoPDefl': float(e['OoPDefl1'][-1])})
        for n, p in (('bd', p1), ('bdp', p2)): put(f'high/{n}_{u}', prio, **{**k, **BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, pitch=p, ed=d)


def high_wind_switches(prio, u=25):
    """The 25 m/s run again with one AeroDyn switch changed at a time: which of them moves the power?"""
    import deck
    e = deck.load(f'steady/ed_{u:g}'); d = {**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}
    for n, ad in (('nostall', {'AFAeroMod': 1}), ('notiploss', {'TipLoss': 'False'}), ('nomoment', {'UseBlCm': 'False'}), ('nowake', {'WakeMod': 0})):
        put(f'high/bd_{u}_{n}', prio, tmax=14, wind={'u': u}, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, ad_out=HIGH, hiout=True, **{**BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, pitch=round(float(e['BldPitch1'][-1]), 3), ed=d, ad=ad)


def high_wind_wakemod11(prio):
    """high/bd_18 and high/bd_25 again with WakeMod 11 in place of 1 (the lead's order of 24 December 2026), nothing else changed."""
    import deck
    for u in (25, 18):
        e = deck.load(f'steady/ed_{u:g}'); d = {**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}
        put(f'high/bd_{u}_wake11', prio, tmax=14, wind={'u': u}, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, ad_out=HIGH, hiout=True, **{**BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, pitch=round(float(e['BldPitch1'][-1]), 3), ed=d, ad={'WakeMod': 11})


def wake_form(prio):
    """Does the newer projection (WakeMod 11) move the other comparisons? Stiff blades at 25 and 10 m/s and twisting blades at 10 and 12 m/s, held pitch and speed, each with both forms."""
    import deck
    for u in (25, 10):
        e = deck.load(f'steady/ed_{u:g}')
        for w in (1, 11): put(f'high/wf_ed_{u}_{w}', prio, tmax=14, wind={'u': u}, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, ad_out=HIGH, hiout=True, pitch=round(float(e['BldPitch1'][-1]), 3), ed={**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False', 'OoPDefl': float(e['OoPDefl1'][-1])}, ad={'WakeMod': w})
    for u, p in ((12, 4.6), (10, None)):
        e = deck.load(f'steady/ed_{u:g}')
        for w in (1, 11): put(f'high/wf_bd_{u}_{w}', prio, tmax=14, wind={'u': u}, rpm=round(float(e['RotSpeed'][-1]), 3), subst=False, adnodes='26', fst={'CompServo': 0}, ad_out=HIGH, hiout=True, **{**BASE, 'tp_in_ed': False, 'bd': {'refine': 1}}, pitch=p if p is not None else round(float(e['BldPitch1'][-1]), 3), ed={**NOTWR, 'GenDOF': 'False', 'YawDOF': 'False'}, ad={'WakeMod': w})


def freqs(t, x, lo, hi, n=8):
    """Frequencies and damping in a ring-down by least squares fit of damped poles (matrix pencil)."""
    from scipy.linalg import hankel
    x = x - x.mean(); dt = t[1] - t[0]; L = len(x) // 2; H = hankel(x[:-L], x[-L - 1:]); U, s, V = np.linalg.svd(H, full_matrices=False); V = V[:n]
    z = np.linalg.eigvals(np.linalg.pinv(V[:, :-1].T) @ V[:, 1:].T); a = np.log(z) / dt; f = np.abs(a) / 2 / np.pi
    A = np.vander(z, len(x), increasing=True).T; amp = np.abs(np.linalg.lstsq(A, x, rcond=None)[0])
    return sorted([(round(float(b), 4), round(float(-100 * c.real / abs(c)), 2), float('%.2g' % d)) for b, c, d in zip(f, a, amp) if lo < b < hi and c.imag > 0], key=lambda r: -r[2])


def ringreduce():
    import deck
    for n in ('ring/ed_0', 'ring/ed_7.5', 'ring/bd_0', 'ring/bd_7.5'):
        if not (deck.RUNS / n / 'done.json').exists(): print(n, 'not finished'); continue
        e = deck.load(n); w = e['Time'] > 3; t = e['Time'][w]
        for c in (('TipTDyr', 'TipTDxr') if 'bd' in n else ('IPDefl1', 'OoPDefl1')):
            c = c if c in e else next(k for k in e if c in k); print(n, c, 'Hz, damping pct, amplitude m:', freqs(t, e[c][w], 0.3, 1.0)[:3])


if __name__ == '__main__': {'try': lambda: tries(9), 'ring': lambda: ring(12), 'steady': lambda: steady(15), 'fixed': lambda: fixed(0), 'fixed_power': lambda: fixed_power(3), 'ringreduce': ringreduce}[sys.argv[1]]()
