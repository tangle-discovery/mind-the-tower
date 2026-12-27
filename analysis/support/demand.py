#!/usr/bin/env python
"""What the support structure must carry, by height. One place, read by the sizing, the buckling and the flange checks. N m, load factors in unless a name says otherwise.
Extreme: the worst of the published storm moment and of our own OpenFAST gust runs (analysis/loads/design_loads.json).
Fatigue: two loads side by side, our own turbulence runs and the 22 MW report scaled down, waves inside both; whoever asks takes the worse damage. fatigue.py prints them at the same section."""
import csv
from common import *
from scipy.special import h1vp, gamma
F_REP = 415e6          # N m at the tower base, side to side, DLC 6.3, read off Figure 6-1 of the 15 MW report to +-5 MN m, taken as characteristic
REF = dict(base=227.2e6, top=69.05e6, mud=380.4e6, D=284.0, depth=34.0)  # 22 MW report, Table 23, page 53: life totals of the moment range at tower base, tower top and pile, slope 4, 1e7 cycles, 25 years, waves in line with the wind; same width of pile and the same sea as here
WAVE = dict(base=89.1e6, mud=156.2e6)  # the waves' own part of that on the published pile, by hand: waves.py prints it again as wave_only_range
HUB0, TB0, S_REF = 150.0, 15.0, 241.94
def fast():  # governing characteristic values and their factors from the team's OpenFAST runs; None when the file or a channel is missing
    p = ROOT / 'analysis/loads/design_loads.json'
    if not p.exists(): return None
    d = json.loads(p.read_text())['loads']; g = lambda k: (1e6 * abs(d[k]['governing_once_factored']['characteristic_value']), d[k]['governing_once_factored']['partial_safety_factor_not_applied'], d[k]['governing_once_factored']['case'])
    try: return dict(base=g('tower_base_bending_resultant'), top=g('yaw_bearing_bending_resultant'), mud=g('mudline_bending_resultant'), torsion=g('yaw_bearing_Mz'), shear=g('tower_base_Fx'))
    except KeyError: return None
class Demand:
    """L: a layout. mass: the tower top from layout.top_mass(). M(z), T, V, N(z) factored for strength; DEL(z) for fatigue."""
    def __init__(s, L, mass=None, M_wave50=0.0):
        s.L = L; k = s.k = L['s']; s.mass = mass or top_mass(L['D']); hub = s.hub = L['D']['geometry']['hub_height_m']; s.tb, s.tt, s.mud, s.wave = L['tb'], L['tt'], L['zmud'], M_wave50; f = s.f = fast(); lever = (hub - s.tb) / (HUB0 - TB0)  # thrust grows with the rotor area, the arm is a dial of its own
        over_ref = 947.785e3 * k ** 3 * G9 * 7.32 * k; extra = max(0, s.mass['overhang_Nm'] - over_ref)  # the drawn nacelle pulls the top further forward than the one in the runs
        if f: s.base_op = f['base'][0] * f['base'][1] * k ** 2 * lever; s.top = f['top'][0] * f['top'][1] * k ** 3 + 1.35 * extra; s.mud_op = f['mud'][0] * f['mud'][1] * k ** 2 * (hub - s.mud) / (HUB0 + 30); s.T = f['torsion'][0] * f['torsion'][1] * k ** 3; s.V = f['shear'][0] * f['shear'][1] * k ** 2
        else: s.base_op = 0; s.top = 247e6 * (k * S_REF / 284) ** 3 + 1.35 * extra; s.mud_op = 0; s.T = 0; s.V = 1.35 * 3.1e6 * k ** 2
        s.base_storm = 1.35 * F_REP * k ** 2 * lever; s.base = max(s.base_op, s.base_storm); s.governs = 'OpenFAST gust' if s.base_op > s.base_storm else 'report storm'
    def M(s, z):
        if z >= s.tb: return s.top + (s.base - s.top) * (s.tt - z) / (s.tt - s.tb)  # straight line between the two peaks: they do not happen at the same second, so this is an upper bound
        zc = z; z = max(z, s.mud); a = (s.tb - z) / (s.tb - s.mud); op = s.base_op + (s.mud_op - s.base_op) * a; storm = s.base_storm * (1 + .96 * (s.tb - z) / (s.tt - s.tb)) + 1.35 * s.wave * max(0, min(1, -z / -s.mud)) if s.mud < 0 else s.base_storm
        return max(op, storm) * (1.05 if zc < s.mud else 1)  # the peak sits a little below the mud line
    def N(s, z, cans):  # characteristic weight above, N: tower top, steel with 7% for outfitting, transition piece equipment
        return G9 * (s.mass['mass_kg'] + 1.07 * sum(c['mass'] for c in cans if c['z0'] >= z - 1e-6) + (100e3 * s.k ** 3 if z < s.tb else 0))
    # ---- fatigue: how the moment swings, at any height, in newton metres and cycles in the life
    def _push(s, d, od): w = 2 * math.pi / 8.0; k = wavenumber(w, d); z = np.linspace(-d, 0, 60); return float(np.trapezoid(np.cosh(k * (z + d)) / math.cosh(k * d) * (z + d), z) / abs(h1vp(1, k * od / 2)) / k ** 2)  # moment at the mud line of an 8 s wave of unit height, up to a constant (MacCamy and Fuchs)
    def wave_range(s, z, depth=None):  # the waves' part: they do not shrink with the rotor, only with the water and the pile
        r = s._push(depth, 10.0) if depth else s._push(-s.mud, s.L['od'](0)); r /= s._push(30.0, 10.0); a = min(1, max(0, (s.tb - z) / (s.tb - s.mud))); up = max(0, min(1, (s.tt - z) / (s.tt - s.tb))); return r * (WAVE['base'] * up + (WAVE['mud'] - WAVE['base']) * a)
    def _at(s, z, top, base, mud): return base + (top - base) * (z - s.tb) / (s.tt - s.tb) if z >= s.tb else base + (mud - base) * min(1, (s.tb - z) / (s.tb - s.mud))
    def _below(s, z): return float(np.interp((s.mud - z) / s.L['od'](max(z, s.L['ztoe'])), [0, .1, .2, .3, .4, .6, .8, 1.0, 1.2, 1.5, 2, 3], [1, 1.004, 1.003, .994, .977, .923, .848, .759, .664, .522, .321, .088])) if z < s.mud else 1.0  # the soil takes over below the mud line: published pile in dense sand, largest one metre down, solved on frequency.py's soil springs for the moment and push at the mud line
    def cycles(s, z, calm=1.0):
        """{'own': (ranges, counts), 'scaled': (ranges, counts)}. calm: what the winds below 8 m/s are worth against the load at 8 m/s, which is all that was run."""
        out = {'scaled': s._scaled(z)}; b = own_bins() if os.environ.get('FATIGUE_LOAD') != 'scaled' else None  # the switch is for what_if.py only
        if b:
            k = s.k; lever = (s.hub - s.tb) / (HUB0 - TB0); f = lambda ref, wave, size, z_: math.hypot(math.sqrt(ref ** 2 - wave ** 2) * size, s.wave_range(z_)) / ref; q = b['total']; g = dict(top=k ** 3, base=f(q['tower_base_My'], WAVE['base'], k ** 2 * lever, s.tb), mud=f(q['mudline_My'], WAVE['mud'], k ** 2 * (s.hub - s.mud) / (HUB0 + 30), s.mud)); below = s._below(z); grid = np.linspace(0, 1, 401); parts = []
            for u, T in b['time']:
                d = [s._at(z, *(b[n][u][i] * g[h] for n, h in (('yaw_bearing_My', 'top'), ('tower_base_My', 'base'), ('mudline_My', 'mud')))) * below * (calm if u < 8 else 1) for i in range(3)]; r, a, h = shape(*d); N = T * r; parts.append((N, a, h, a * math.log(max(N, 10)) ** (1 / h)))
            R = grid * max(p[3] for p in parts); up = lambda x: sum(N * np.exp(-(x / a) ** h) for N, a, h, _ in parts); c = up(R); out['own'] = ((R[1:] + R[:-1]) / 2, c[:-1] - c[1:])
        return out
    def _scaled(s, z):  # one total each at top, base and pile; how the cycles are spread is assumed: 1e8 of them, small ones the most common, shape 1
        k = (s.k * S_REF / REF['D']) ** 3; tot = lambda ref, z_: math.hypot(math.sqrt(ref ** 2 - s.wave_range(z_, REF['depth']) ** 2) * k * (s.hub - s.tb) / ((HUB0 - TB0) * s.k), s.wave_range(z_)); M = s._at(z, REF['top'] * k, tot(REF['base'], s.tb), tot(REF['mud'], s.mud)) * s._below(z); x = np.linspace(0, 18, 401); m = (x[1:] + x[:-1]) / 2; n = 1e8 * (np.exp(-x[:-1]) - np.exp(-x[1:])); return m * M * (1e7 / np.sum(n * m ** 4)) ** .25, n
    def equivalent(s, z, which=None, m=4):  # one number for a table: the steady range that does the same harm in 1e7 cycles at slope m
        C = s.cycles(z); return max(float(np.sum(n * R ** m) / 1e7) ** (1 / m) for k, (R, n) in C.items() if which in (None, k))
    DEL = equivalent
def shape(d3, d4, d10):  # from the damage at three slopes back to the cycles: Weibull ranges of scale a and shape h, r of them a second. No cycle count is assumed
    if not hasattr(shape, 'tab'): h = np.linspace(.6, 8, 1500); shape.tab = h, 6 * np.log(gamma(1 + 3 / h) / gamma(1 + 4 / h)) + np.log(gamma(1 + 10 / h) / gamma(1 + 4 / h))
    h, g = shape.tab; h = float(np.interp(-(10 * math.log(d10) - 4 * math.log(d4) - 6 * math.log(d4 ** 4 / d3 ** 3)), -g, h)); a = d4 ** 4 / d3 ** 3 * gamma(1 + 3 / h) / gamma(1 + 4 / h); return d3 ** 3 / a ** 3 / gamma(1 + 3 / h), a, h
def own_bins():  # our turbulence runs by wind speed, read the way analysis/loads/loads.py adds them up: every 2 m/s from 3 to 25, in between by interpolation, below the lowest wind its value held
    if hasattr(own_bins, 'v'): return own_bins.v
    p = ROOT / 'analysis/loads/fatigue_bins.csv'; own_bins.v = None
    if not p.exists(): return None
    rows = list(csv.DictReader(open(p))); D, _ = load(); A, k = D['site']['weibull_A_m_s'], D['site']['weibull_k']; U = list(range(3, 26, 2)); pw = lambda a, b: math.exp(-(a / A) ** k) - math.exp(-(b / A) ** k); out = dict(time=[(u, D['life_years'] * 365.25 * 86400 * pw(max(3, u - 1), min(25, u + 1))) for u in U], total={})
    for n in ('yaw_bearing_My', 'tower_base_My', 'mudline_My'):
        r = sorted((float(q['wind_bin_m_s']), *(1e6 * float(q[f'DEL_1Hz_range_m{m}']) for m in (3, 4, 10))) for q in rows if q['load'] == n)
        if len(r) < 3: return None
        x = [q[0] for q in r]; out[n] = {u: [float(np.interp(u, x, [q[i] for q in r])) for i in (1, 2, 3)] for u in U}; out['total'][n] = (sum(T * out[n][u][1] ** 4 for u, T in out['time']) / 1e7) ** .25
    own_bins.v = out; return out
if __name__ == '__main__':
    L = layout(); D = Demand(L); print(DESIGN, TOP, {k: round(v, 2) if isinstance(v, float) else v for k, v in D.mass.items() if not isinstance(v, (dict, list))}, D.governs)
    for z in (D.tt, 119, 106, 67, 28, D.tb, 5, 0, D.mud): print(f'z {z:7.1f}  M design {D.M(z) / 1e6:7.1f}  fatigue own {D.equivalent(z, "own") / 1e6:6.1f}, scaled {D.equivalent(z, "scaled") / 1e6:6.1f}, waves alone {D.wave_range(z) / 1e6:5.1f} MN m')
    print(f'torsion {D.T / 1e6:.1f} MN m, shear {D.V / 1e6:.2f} MN')
