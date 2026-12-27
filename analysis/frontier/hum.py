#!/usr/bin/env python3
"""rows: hum-at-six-times
The pull between rotor and stator, averaged round the whole ring, over a sixth of an electrical turn, from the generator engineer's own field solver
(analysis/nacelle/generator/fe.py, needs ngsolve). A pull that is the same all round makes the ring breathe, and only that carries far as sound."""
from fr import *
import cmath
sys.path.insert(0, str(ROOT / 'analysis/nacelle/generator'))
from fe import Unit, ours
from em2d import rated, SQ2
gen = ours(); U = Unit(gen, 240, 2, 1.6); I = SQ2 * rated(gen); g_ = {k: v['value'] for k, v in read('analysis/nacelle/generator/results.json').items() if isinstance(v, dict) and 'value' in v}
w = D['rating']['rated_omega_rad_s']; fe = g_['poles'] / 2 * w / 2 / PI
def beat(i):
    p, T = [], []
    for k in range(8): U.solve(k, i); p.append(U.radial_stress()); T.append(U.torque())
    X = np.fft.fft(p) / 8; Y = np.fft.fft(T) / 8; return dict(mean_kPa=X[0].real / 1e3, six=2 * abs(X[1]), twelve=2 * abs(X[2]), phase=float(cmath.phase(X[1])), torque_MNm=abs(Y[0]) / 1e6, torque_six_kNm=2 * abs(Y[1]) / 1e3, torque_twelve_kNm=2 * abs(Y[2]) / 1e3)
rows = [(a, beat(-1j * I + a * I)) for a in (-.75, -.5, -.25, 0, .25, .5)]; none = beat(0j); at = dict(rows); b = at[0]
db = {a: 20 * math.log10(r['six'] / b['six']) for a, r in rows}; best = min(db, key=db.get)
# the ring that answers: stator yoke as a hoop carrying teeth and copper, and the rotor rim carrying magnets
hy = g_['stator_yoke_mm'] / 1e3; Rs = g_['stator_outer_radius_mm'] / 1e3; Rm = Rs - g_['slot_depth_mm'] / 1e3 - hy / 2; L = g_['stack_length_mm'] / 1e3; live = g_['stator_teeth_mass_t'] + g_['copper_mass_t'] + g_['stator_yoke_mass_t']; yoke = g_['stator_yoke_mass_t']
hoop = lambda carry, load: math.sqrt(200e9 / 7650) / (2 * PI * Rm) * math.sqrt(carry / load); frame = 79.8 * s ** 3; f0 = [hoop(yoke, live), hoop(yoke + .3 * frame, live + .3 * frame)]
def speed(sig, f, fn, m, eta=.04): k = m * (2 * PI * fn) ** 2; return sig / abs(complex(k - m * (2 * PI * f) ** 2, eta * k)) * 2 * PI * f
mA = live * 1e3 / (2 * PI * Rm * L); v = {n: [speed(b[k], n * fe, f, mA) for f in f0] for n, k in ((6, 'six'), (12, 'twelve'))}
Aw = lambda f: 20 * math.log10(12194 ** 2 * f ** 4 / ((f * f + 20.6 ** 2) * math.sqrt((f * f + 107.7 ** 2) * (f * f + 737.9 ** 2)) * (f * f + 12194 ** 2))) + 2
ear = {n: [20 * math.log10(x) + Aw(n * fe) for x in y] for n, y in v.items()}; lead = [ear[6][i] - ear[12][i] for i in (0, 1)]; speedlead = [20 * math.log10(v[6][i] / v[12][i]) for i in (0, 1)]
first = all(x > 0 for x in speedlead); quiet = db[best] <= -6
verdict(__file__, 'hum-at-six-times', 'agrees' if first and quiet else 'cannot say' if first or quiet else 'disagrees',
  f"Our field solution has the hum: at rated load the pull all round the ring beats at {6 * fe:.1f} Hz with {b['six']:.0f} Pa and at twice that with {b['twelve']:.0f}. " + (f"Current that makes no torque takes {-db[best]:.0f} dB off it, at {abs(best) * 100:.0f} percent of rated current{' on the field weakening side' if best < 0 else ''}." if db[best] < -1 else f"But a steady current that makes no torque does not quiet it here: the best we found is {-db[best]:.1f} dB.") + ('' if first else f" The note an octave up, at {12 * fe:.0f} Hz, moves the ring at least as fast."),
  number=6 * fe, unit='Hz', inputs={'generator': 'analysis/nacelle/generator/fe.py, 240 step mesh, saturated iron, eight positions over 60 electrical degrees', 'idle_current': '-75 to 50 percent of rated, torque current held'}, assumed=['ring of yoke, teeth and copper, alone or with 30 percent of the stator frame moving with it', 'loss factor 0.04'], would_change_it='a hammer test on the finished stator ring',
  numbers={'pull_and_torque_by_idle_current_share': {a: r for a, r in rows}, 'no_load': none, 'change_dB': db, 'breathing_note_Hz': f0, 'ring_speed_um_s': {k: [x * 1e6 for x in y] for k, y in v.items()}, 'sixth_over_twelfth_dB': speedlead, 'same_for_the_ear_dB': lead})
