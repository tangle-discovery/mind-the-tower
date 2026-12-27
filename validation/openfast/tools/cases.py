"""Load cases: normal turbulence (DLC 1.2 style), extreme turbulence, gusts, stuck pitch, parked storm, wind steps.
Sea states: report NREL/TP-5000-75698 Table 6-2. usage: cases.py ntm SEED... | etm | gust | steps | stuck | storm
"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
from queue_run import put
from steady_cases import start
SEA = np.array([[4, 1.102, 8.515], [6, 1.179, 8.310], [8, 1.316, 8.006], [10, 1.537, 7.651], [12, 1.836, 7.441], [14, 2.188, 7.461], [16, 2.598, 7.643], [18, 3.061, 8.047], [20, 3.617, 8.521], [22, 4.027, 8.987], [24, 4.516, 9.452]])
BINS = list(range(3, 26, 2)); IREF, VREF, VAVE, D, ZHUB, SHEAR = 0.14, 50.0, 10.0, 241.94, 150.0, 0.11
SPIN = 60.0          # seconds dropped from the front of every turbulent run
LONG = dict(adnodes='26', mdiv=2.5)     # coarser mesh for everything but the steady table and the reruns marked _fine; refine.py says what it costs
LONG_ED = {'BldNodes': 25}
T0 = 40.0            # gusts start here; steady runs show the rotor has settled well before
LAM1 = 42.0          # IEC 61400-1 turbulence scale parameter above 60 m
def sea(u, seed): return dict(hs=float(np.interp(u, SEA[:, 0], SEA[:, 1])), tp=float(np.interp(u, SEA[:, 0], SEA[:, 2])), seed=7000 + 13 * seed, tmax=700)
def ntm_sigma(u): return IREF * (0.75 * u + 5.6)
def v1(u): return 0.8 * 1.4 * VREF * (ZHUB / ZHUB)**0.11     # Ve1 = 0.8 Ve50, Ve50 = 1.4 Vref at hub height


def uni(rows, dt=0.05): return [[*r] for r in rows]


def eog(u, t0=T0, T=10.5):
    """Extreme operating gust, IEC 61400-1 ed.3 6.3.2.2, over the whole rotor; returns uniform wind rows."""
    vg = min(1.35 * (v1(u) - u), 3.3 * ntm_sigma(u) / (1 + 0.1 * D / LAM1))
    t = np.arange(0, T + 1e-9, 0.05); g = -0.37 * vg * np.sin(3 * np.pi * t / T) * (1 - np.cos(2 * np.pi * t / T))
    return [[0, u, 0, 0, 0, SHEAR, 0, 0], [t0 - 0.05, u, 0, 0, 0, SHEAR, 0, 0]] + [[t0 + a, u, 0, 0, 0, SHEAR, 0, b] for a, b in zip(t, g)] + [[999, u, 0, 0, 0, SHEAR, 0, 0]]


def ecd(u, sign=1, t0=T0, T=10.0, vcg=15.0):
    """Extreme coherent gust with direction change: 15 m/s rise and 720/u degrees turn in 10 s."""
    th = 180.0 if u < 4 else 720.0 / u; t = np.arange(0, T + 1e-9, 0.05); s = 0.5 * (1 - np.cos(np.pi * t / T))
    return [[0, u, 0, 0, 0, SHEAR, 0, 0], [t0 - 0.05, u, 0, 0, 0, SHEAR, 0, 0]] + [[t0 + a, u, sign * th * b, 0, 0, SHEAR, 0, vcg * b] for a, b in zip(t, s)] + [[999, u, sign * th, 0, 0, SHEAR, 0, vcg]]


def ews(u, kind, sign, t0=T0, T=12.0, beta=6.4):
    """Extreme wind shear transient: linear shear across the rotor for 12 s, vertical or horizontal."""
    amp = 2 * (2.5 + 0.2 * beta * ntm_sigma(u) * (D / LAM1)**0.25) / u * (241.94 / D); t = np.arange(0, T + 1e-9, 0.05); s = 0.5 * amp * (1 - np.cos(2 * np.pi * t / T)) * sign
    f = lambda x: [0, SHEAR, x] if kind == 'v' else [x, SHEAR, 0]
    return [[0, u, 0, 0, *f(0), 0], [t0 - 0.05, u, 0, 0, *f(0), 0]] + [[t0 + a, u, 0, 0, *f(b), 0] for a, b in zip(t, s)] + [[999, u, 0, 0, *f(0), 0]]




def ntm(seeds, prio, only=None):
    for s in seeds:
        for i, u in enumerate(BINS):
            if only and u not in only: continue
            put(f'ntm/u{u}_s{s}', prio + s, **LONG, ed=LONG_ED, tmax=660, wind={'ts': dict(u=u, seed=100 * s + u, kind='NTM')}, waves=sea(u, 100 * s + u), **start(u))


def etm(prio, seeds=(1,), tmax=360):
    """Extreme turbulence. IEC asks for six seeds of ten minutes; the lead cut it to what the machine can carry: 60 s of start and 300 s counted."""
    for s in seeds:
        for u in (10, 12, 14): put(f'etm/u{u}_s{s}', prio + s, **LONG, ed=LONG_ED, tmax=tmax, wind={'ts': dict(u=u, seed=500 + 100 * s + u, kind='1ETM', tmax=tmax + 40)}, waves=sea(u, 500 + 100 * s + u), **start(u))


def gust(prio, fine=()):
    """Two start azimuths for the operating and coherent gusts, because the tower pass has to coincide with the worst moment. Names in `fine` are rerun on the full mesh."""
    def go(n, p, w, tmax, u, az=0):
        if n in fine: put(f'gust/{n}_fine', p, tmax=tmax, azimuth=az, wind=w, **start(u))
        elif not fine: put(f'gust/{n}', p, tmax=tmax, azimuth=az, wind=w, **LONG, ed=LONG_ED, **start(u))
    for u, name in ((10.66, 'rated'), (25, 'cutout')):
        for k, az in enumerate((0, 60)): go(f'eog_{name}_az{az}', prio, {'uni': eog(u)}, T0 + 30, u, az)
    for u in (8.66, 10.66, 12.66):
        for sg in (1, -1):
            for k, az in enumerate((0, 60)): go(f"ecd_{u:g}_{'p' if sg > 0 else 'n'}_az{az}", prio + k, {'uni': ecd(u, sg)}, T0 + 35, u, az)
    for u in (10.66, 13, 25):
        for kind in 'vh':
            for sg in (1, -1): go(f"ews_{u:g}_{kind}{'p' if sg > 0 else 'n'}", prio + 2, {'uni': ews(u, kind, sg)}, T0 + 28, u)


def steps(prio):
    """Wind steps in the style of the published long_step_wind.wnd: 1 m/s in 1 s, held 40 s. Uniform, no shear, split in parts so they run side by side."""
    def stair(us, hold=40.0, first=60.0):
        r, t = [[0, us[0]]], first
        for a, b in zip(us, us[1:]): r += [[t, a], [t + 1, b]]; t += hold
        return [[x, u, 0, 0, 0, 0, 0, 0] for x, u in r + [[9999, us[-1]]]], t
    for name, us in (('up_5_12', range(5, 13)), ('up_12_18', range(12, 19)), ('up_18_25', range(18, 26)), ('down_25_18', range(25, 17, -1)), ('down_18_12', range(18, 11, -1)), ('down_12_5', range(12, 4, -1)), ('jump_8_12_8', (8, 12, 8)), ('jump_11_15_11', (11, 15, 11))):
        rows, t = stair(list(us)); put(f'steps/{name}', prio, **LONG, ed=LONG_ED, tmax=t, dt_out=0.1, wind={'uni': rows}, **start(rows[0][1]))


def stuck(prio):
    """At 14, 18 and 25 m/s an operating gust comes at T0. Pitch held from T0 on, or an emergency feather to 90 deg started 1 s after the gust begins, at 2 and 5 deg/s."""
    for u in (14, 18, 25):
        g = {'uni': eog(u, t0=T0)}; fin = lambda v: {f'BlPitchF({i})': v for i in (1, 2, 3)}; rate = lambda v: {f'PitManRat({i})': v for i in (1, 2, 3)}; at = lambda v: {f'TPitManS({i})': v for i in (1, 2, 3)}
        from steady_cases import P
        hold = start(u)['pitch']
        put(f'stuck/u{u}_control', prio, tmax=T0 + 45, wind=g, **LONG, ed=LONG_ED, **start(u))
        put(f'stuck/u{u}_held', prio, tmax=T0 + 45, wind=g, **LONG, ed=LONG_ED, srv={**at(T0), **rate(8.0), **fin(f'HOLD')}, holdpitch=f'stuck/u{u}_control', **start(u))
        for r in (2, 5): put(f'stuck/u{u}_feather{r}', prio, tmax=T0 + 45, wind=g, **LONG, ed=LONG_ED, srv={**at(T0 + 1), **rate(float(r)), **fin(90.0), 'TimGenOf': T0 + 1}, **start(u))


TIPB = tuple(f'TipD{a}b{i}' for a in 'xy' for i in (1, 2, 3))      # tip motion along the blade's own flap (x) and edge (y) axes


def storm(prio, yaws=(0, 8, 20, 30, 40, 60, 90), models=('ua', 'steady'), signs=(1,), u=50.0, tmax=100, extra=None, tag=''):
    """Parked rotor, blades feathered at 90 deg, controller off, wind turned by the yaw error. ua is AFAeroMod 2 (dynamic stall), steady is AFAeroMod 1."""
    for sg in signs:
        for y in yaws:
            for m in models:
                put(f'storm/{tag}u{u:g}_yaw{sg * y:+g}_{m}', prio, tmax=tmax, wind={'u': u, 'shear': SHEAR, 'dir': sg * y}, pitch=90, rpm=0, fst={'CompServo': 0}, waves=None,
                    **LONG, ed={**LONG_ED, 'GenDOF': 'False', 'YawDOF': 'False', 'IPDefl': 0.5, 'OoPDefl': 0.5, **(extra or {})}, ed_out=TIPB, ad={'AFAeroMod': 2 if m == 'ua' else 1, 'WakeMod': 0, 'TwrPotent': 1, 'TwrShadow': 0})


def storm_turb(prio, yaws, models=('ua',), u=50.0, ti=11, tmax=360):
    """The same parked rotor in turbulence: 50 m/s, 11 percent (IEC 61400-1 ed.3 extreme wind model, 6.3.2.1), one seed, 300 s after 60 s of settling."""
    for y in yaws:
        for m in models:
            put(f'storm/turb_u{u:g}_yaw{y:+g}_{m}', prio, tmax=tmax, wind={'ts': dict(u=u, seed=901, kind='NTM', ti=ti, tmax=400), 'dir': y}, pitch=90, rpm=0, fst={'CompServo': 0}, waves=None,
                **LONG, ed={**LONG_ED, 'GenDOF': 'False', 'YawDOF': 'False'}, ed_out=TIPB, ad={'AFAeroMod': 2 if m == 'ua' else 1, 'WakeMod': 0, 'TwrPotent': 1, 'TwrShadow': 0})


def flat(prio, yaws=(0, 30, 90), u=50.0, tmax=80):
    """The parked rotor again with the blades left at 0 deg pitch instead of feathered: flat to the wind when the nacelle points into it. Compare with storm()."""
    for y in yaws:
        put(f'storm/flat_u{u:g}_yaw{y:+g}_ua', prio, tmax=tmax, wind={'u': u, 'shear': SHEAR, 'dir': y}, pitch=0, rpm=0, fst={'CompServo': 0}, waves=None,
            **LONG, ed={**LONG_ED, 'GenDOF': 'False', 'YawDOF': 'False'}, ed_out=TIPB, ad={'AFAeroMod': 2, 'WakeMod': 0, 'TwrPotent': 1, 'TwrShadow': 0})


def hand(prio):
    """What a visitor's hand can do on the page. The drives move 2 deg/s, the generator stays with ROSCO, wind is uniform without shear or turbulence.
    bite: at 11 m/s the pitch is driven to -5 deg from T0. held: the pitch stays at the rated setting and the wind climbs from 10.66 to 20 m/s at 0.5 m/s each second from T0,
    once at OpenFAST's own settled pitch at rated wind (1.92 deg), once at 0 deg, the published pitch at rated."""
    rate = {f'PitManRat({i})': 2.0 for i in (1, 2, 3)}; man = lambda t, v: {**rate, **{f'TPitManS({i})': t for i in (1, 2, 3)}, **{f'BlPitchF({i})': v for i in (1, 2, 3)}}
    put('hand/bite_u11', prio, tmax=T0 + 40, wind={'u': 11}, srv=man(T0, -5.0), **{**start(11), 'pitch': 3.70, 'rpm': 7.56}, **LONG, ed={**LONG_ED, 'OoPDefl': 8, 'TTDspFA': 0.25})
    ramp = [[0, 10.66, 0, 0, 0, 0, 0, 0], [T0, 10.66, 0, 0, 0, 0, 0, 0], [T0 + 18.68, 20, 0, 0, 0, 0, 0, 0], [999, 20, 0, 0, 0, 0, 0, 0]]
    for name, p in (('own', 1.92), ('zero', 0.0)):
        put(f'hand/held_{name}_to20', prio, tmax=T0 + 50, wind={'uni': ramp}, srv=man(0.0, p), pitch=p, rpm=7.56, **LONG, ed={**LONG_ED, 'OoPDefl': 8, 'TTDspFA': 0.25})


def lead_list():
    """The lead's order of 2026-12-24: hand cases, parked storm at three yaw errors with and without feather, shorter turbulence runs at six winds, BeamDyn at 10 m/s."""
    hand(1); flat(2); storm(2, yaws=(0, 30, 90), models=('ua',), tmax=80)
    for u in (8, 10, 12, 18, 25): put(f'ntm/u{u}_s1', 3, **LONG, ed=LONG_ED, tmax=360, wind={'ts': dict(u=u, seed=100 + u, kind='NTM', tmax=400)}, waves=sea(u, 100 + u), **start(u))


def edge(prio, angles=range(-90, 91, 10), models=('ua', 'steady'), u=50.0, tmax=45):
    """Edge damping against inflow angle: tower, yaw and shaft locked, no gravity, no tilt or cone, blade 1 straight up and feathered; the wind is turned.
    A pitch of 90 deg puts the leading edge into the wind at angle 0. Each blade starts 0.3 m out along flap and edge and is left alone."""
    off = {k: 'False' for k in ('GenDOF', 'YawDOF', 'TwFADOF1', 'TwFADOF2', 'TwSSDOF1', 'TwSSDOF2')}
    for a in angles:
        for m in models:
            put(f'edge/u{u:g}_a{a:+d}_{m}', prio, tmax=tmax, wind={'u': u, 'shear': 0.0, 'dir': a}, pitch=90, rpm=0, subst=False, fst={'CompServo': 0, 'Gravity': 0.0}, ed_out=TIPB, ad_out=('B1N5Alpha', 'B1N7Alpha', 'B1N9Alpha'),
                **LONG, ed={**off, **LONG_ED, 'IPDefl': 0.3, 'OoPDefl': 0.3, 'ShftTilt': 0.0, 'PreCone(1)': 0.0, 'PreCone(2)': 0.0, 'PreCone(3)': 0.0}, ad={'AFAeroMod': 2 if m == 'ua' else 1, 'WakeMod': 0, 'TwrPotent': 0, 'TwrShadow': 0, 'TwrAero': 'False'})


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'ntm': ntm([int(x) for x in sys.argv[2:]], 30)
    if a == 'etm': etm(20)
    if a == 'gust': gust(14)
    if a == 'steps': steps(16)
    if a == 'stuck': stuck(18)
    if a == 'storm': storm(22)
    if a == 'edge': edge(24)
    if a == 'lead': lead_list()
    if a == 'storm_turb': storm_turb(25, [float(x) for x in sys.argv[2:]])
