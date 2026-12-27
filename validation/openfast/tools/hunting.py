"""Does the published controller hunt in steady wind near 12 m/s when the blade may twist? BeamDyn against ElastoDyn blades, ROSCO as published, whole machine on its tower and monopile, no shear, no turbulence.
usage: hunting.py run NAME | look | reduce        look prints runs still going; reduce writes hunting.csv and hunting_traces.csv (2 Hz) and hunting_cycles.csv (each swing)
"""
import csv, json, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from queue_run import put
OUT = __file__.rsplit('/tools/', 1)[0] + '/'
T_END = 300.0
BEAM = dict(beamdyn=True, dt=1 / 300, bd={'refine': 1, 'order_elem': 6}, adnodes='26', mdiv=2.5, tp_in_ed=True)      # order 6 instead of 10 and the longest step that ran: half the cost; reduce prints twist and thrust beside the order 10 run at fixed pitch
STICK = dict(dt=0.01, adnodes='26', mdiv=2.5, tp_in_ed=True)
WAKE = {'bemt': {'WakeMod': 1}, 'dbemt': {'WakeMod': 2, 'DBEMT_Mod': 2}, 'dbemt3': {'WakeMod': 2, 'DBEMT_Mod': 3, 'tau1_const': 14.1}, 'dbemt3n': {'WakeMod': 12, 'DBEMT_Mod': 3, 'tau1_const': 14.1}}      # as shipped; Oye's wake memory with its time constant following the wind; the same in continuous form, 1.1 / (1 - 1.3 a) R / U = 14.1 s at 12 m/s
TAU = {12.4: 12.6, 13.2: 11.4}      # wake time constants the skeptic asked for at these winds
START = {12.4: (5.2, 7.56), 13.2: (6.7, 7.56), 11.4: (3.4, 7.56), 12.0: (4.8, 7.56), 13.0: (6.8, 7.56)}      # BeamDyn: pitch and speed to begin with; the controller moves them at once
WHAT = {'bemt': 'wake follows at once (WakeMod 1, as shipped)', 'dbemt': 'wake with memory (WakeMod 2, DBEMT_Mod 2)', 'dbemt3': 'wake with memory, continuous form (WakeMod 2, DBEMT_Mod 3, 14.1 s)', 'dbemt3n': 'wake with memory, newer air speed projection that sees sweep (WakeMod 12, DBEMT_Mod 3, 14.1 s)'}


def gains(f):
    """Pitch loop gains of the published table times f."""
    L = {k: l for l in deck.read(deck.PIN / deck.MONO / f'{deck.MONO}_DISCON.IN').splitlines() for k in ('PC_GS_KP', 'PC_GS_KI') if k in l}
    return {k: ' '.join('%.6e' % (f * float(x)) for x in l.split('!')[0].split()) for k, l in L.items()}


def shifted(deg):
    """The published gains, but each one used at a pitch angle deg lower: as if the table were read deg higher. Below the first angle ROSCO keeps the first gain."""
    l = next(l for l in deck.read(deck.PIN / deck.MONO / f'{deck.MONO}_DISCON.IN').splitlines() if 'PC_GS_angles' in l); return {'PC_GS_angles': ' '.join('%.6e' % (float(x) - np.radians(deg)) for x in l.split('!')[0].split())}


def spec(name):
    """name = blade_wake_wind[_gNNN or _aNNN], wind 'rough12' for class B turbulence, e.g. bd_dbemt_12, ed_dbemt_12_g130 (gains times 1.30), bd_dbemt3_12_a210 (gain table read 2.10 deg higher), _pa1 (pitch drive follows with a first order lag of 3.14 rad/s, ROSCO's PA_Mode 1; every other run has PA_Mode 0, as published), _ease (no kick: 30 s in 14 m/s for the start-up to die, then the wind eases to the wanted speed in 20 s and stays there; step 0.0025 s), _fine (the same run with a step of 0.0025 s instead of 1/300 s, 120 s long)."""
    s = name.split('_'); W, _, seed = s[2].removeprefix('rough').partition('s'); blade, wake, u, seed = s[0], s[1], float(W), int(seed or 1); g = float(s[3][1:]) / 100 if len(s) > 3 and s[3][0] == 'g' else 1.0
    k = dict(BEAM if blade == 'bd' else STICK, tmax=T_END if u == 12 else 200.0, wind={'u': u}, ad=WAKE[wake], fst={'OutFileFmt': 3})
    if blade == 'bd': k.update(pitch=START[u][0], rpm=START[u][1], ed={'TTDspFA': 0.4})
    else:
        from steady_cases import start; k.update(**start(u), ed={'BldNodes': 25, 'OoPDefl': 8, 'TTDspFA': 0.4})
    if g != 1.0: k['disc'] = gains(g)
    if s[2].startswith('rough'):      # the turbulence box and the sea of ntm/u12_s1 (stiff blades), 60 s to start and 300 s counted; 'rough12s2' is the second wind seed
        import cases, turb; k.update(dt=0.0025, tmax=360.0, wind={'bts': turb.box(u=int(u), seed=100 * seed + int(u), kind='NTM', tmax=400)}, waves=cases.sea(u, 100 * seed + int(u)))
    if wake == 'dbemt3n': k.update(dt=0.0025, tmax=k['tmax'] if s[2].startswith('rough') else 150.0)
    if u in TAU: k['ad'] = {**k['ad'], 'tau1_const': TAU[u]}; k.update(dt=0.0025, tmax=150.0)
    if len(s) > 3 and s[3][:2] == 'pa': k['disc'] = {'PA_Mode': int(s[3][2:])}
    if len(s) > 3 and s[3] == 'ease': k.update(pitch=8.0, tmax=210.0, dt=0.0025, wind={'uni': [[x, v, 0, 0, 0, 0, 0, 0] for x, v in ((0, 14), (30, 14), (50, u), (9999, u))]})
    if len(s) > 3 and s[3] == 'fine': k.update(dt=0.0025, tmax=120.0)
    if len(s) > 3 and s[3][0] == 'a': k['disc'] = shifted(float(s[3][1:]) / 100)
    return k


def run(name):
    import blades, time; k = spec(name); p, tip = blades.blade(k.pop('adnodes')); k.update(adblade=p, blout='3, 6, 8, 11, 13, 15, 18, 21, 26'); t0 = time.time(); ok, sec, msg = deck.run(deck.make('hunt/' + name, **k), timeout=6 * 3600)
    (deck.RUNS / 'hunt' / name / 'done.json').write_text(json.dumps({'ok': ok, 's': round(sec), 'msg': msg})); print(name, ok, round(sec), msg[-200:])


NEED = ('Time', 'BldPitch1', 'RotSpeed', 'RotThrust', 'GenPwr', 'B1TipRDzr', 'RootMyc1', 'TwrBsMyt', 'B1RootMxr', 'B1RootMyr')
def live(name):
    """Text output of a run, finished or not, as {channel: array}."""
    L = (deck.RUNS / 'hunt' / name / 'case.out').read_text(errors='replace').splitlines(); i = next(j for j, l in enumerate(L) if l.startswith('Time')); H = [h.strip() for h in L[i].split('\t')]; R = [l.split('\t') for l in L[i + 2:]]
    I = [H.index(k) if k in H else -1 for k in NEED]; A = np.array([[r[j] if j >= 0 else 'nan' for j in I] for r in R if len(r) == len(H)], float); D = dict(zip(NEED, A.T)); D['B1TipRDzr'] = np.degrees(4 * np.arctan(D['B1TipRDzr'] / 4)); a = np.radians(D['BldPitch1']); D['RootMyc1'] = D['RootMyc1'] if np.isnan(D['B1RootMyr']).all() else (D['B1RootMyr'] * np.cos(a) - D['B1RootMxr'] * np.sin(a)) / 1e3; return D      # out of plane moment from BeamDyn's own root, which ElastoDyn leaves at zero. BeamDyn writes rotation as 4 tan(angle / 4)


def slow(t, y):
    """Swing slower than 5 s: blade passing (2.6 s) taken out."""
    from scipy.signal import butter, sosfiltfilt; return sosfiltfilt(butter(4, 0.2, fs=1 / (t[1] - t[0]), output='sos'), y)


def swing(t, y, a, b):
    """Half of peak to peak between a and b, after a straight line is taken out."""
    m = (t >= a) & (t <= b); 
    if m.sum() < 50 or t[-1] < b - 0.5: return None
    x = y[m] - np.polyval(np.polyfit(t[m], y[m], 1), t[m]); return float(np.ptp(x) / 2)


def period(t, y, a, b):
    """Mean time between upward crossings of the straight line, and the number of whole swings."""
    m = (t >= a) & (t <= b); s = t[m]; x = y[m] - np.polyval(np.polyfit(s, y[m], 1), s); k = np.where((x[:-1] < 0) & (x[1:] >= 0))[0]
    return ((s[k[-1]] - s[k[0]]) / (len(k) - 1), len(k) - 1) if len(k) > 2 else (None, max(len(k) - 1, 0))


def cycles(t, y):
    """Swing by swing: (time of peak, half of peak to the next trough, change against the swing before in percent). Slower than 8 s only, so the tower's own 5.7 s sway stays out."""
    from scipy.signal import butter, sosfiltfilt, find_peaks; h = t[1] - t[0]; x = sosfiltfilt(butter(4, 0.12, fs=1 / h, output='sos'), y); d = int(7 / h); a, _ = find_peaks(x, distance=d); b, _ = find_peaks(-x, distance=d); r = []
    for i in a:
        j = b[b > i]
        if len(j): q = float(x[i] - x[j[0]]) / 2; r.append((float(t[i]), q, 100 * (q / r[-1][1] - 1) if r and r[-1][1] > 0 else None))
    return [c for c in r if c[1] > 0.005]


def per_cycle(c):
    """Mean change per swing in percent over the last six whole swings (geometric)."""
    c = [x for x in c if x[0] > 15][-7:]; return 100 * ((c[-1][1] / c[0][1]) ** (1 / (len(c) - 1)) - 1) if len(c) > 2 else None


def measure(name):
    D = live(name); t = D['Time']; p, w = slow(t, D['BldPitch1']), slow(t, D['RotSpeed']); end = t[-1]; r = {'end': end}
    for i, (a, b) in enumerate(((60, 120), (120, 180), (180, 240), (240, 300))): r[f'p{a}'], r[f'w{a}'] = swing(t, p, a, b), swing(t, w, a, b)
    a = max(min(60, end / 3), end - 100); r['per'], r['n'] = period(t, p, a, end); m = t >= end - 60
    for k, c, f in (('pitch', 'BldPitch1', 1), ('rpm', 'RotSpeed', 1), ('thrust', 'RotThrust', 1e-3), ('power', 'GenPwr', 1e-3), ('twist', 'B1TipRDzr', 1), ('flap', 'RootMyc1', 1e-3), ('tb', 'TwrBsMyt', 1e-3)): y = D[c][m] * f; r[k], r[k + '_lo'], r[k + '_hi'] = float(y.mean()), float(y.min()), float(y.max())
    return r, D, p, w


def look():
    for d in sorted((deck.RUNS / 'hunt').iterdir()):
        try: r, D, p, w = measure(d.name)
        except Exception as e: print(d.name, 'nothing yet', repr(e)[:80]); continue
        f = lambda x: '   -  ' if x is None else '%6.3f' % x; print(f"{d.name:20s} {r['end']:6.1f} s  pitch swing 60/120/180/240: {f(r['p60'])} {f(r['p120'])} {f(r['p180'])} {f(r['p240'])}  rpm {f(r['w60'])} {f(r['w120'])} {f(r['w180'])} {f(r['w240'])}  period {f(r['per'])} ({r['n']})  mean pitch {r['pitch']:.2f} rpm {r['rpm']:.2f} power {r['power']:.2f} twist {r['twist']:.2f}")


def ringing_of(t, w):
    """BeamDyn and ElastoDyn exchange forces once a step, and at 1/300 s the rotor speed can flip sign of its error from step to step. First moment and share of samples (20 Hz) where the speed kinks by more than 0.05 rpm, start-up left out."""
    q = np.r_[0, np.abs(np.diff(w, 2)), 0] > 0.05; m = t > 5; return ['%.1f' % t[m & q][0], '%.1f' % (100 * q[m].mean())] if (m & q).any() else ['none', '0']


def verdict(r, change, late=None):
    """What the numbers say. Sizes written down before the runs: hunting is 0.3 deg or more each way in the last 60 s, calm is below 0.1. A swing that shrinks by more than 3 percent a cycle over the last six is dying, whatever its size; one whose last three changes average above 3 percent is still growing."""
    if r['end'] < 100: return 'too short to say'
    if r['last'] < 0.1: return 'calm'
    if change is not None and change < -3: return 'dies out'
    if r['last'] >= 0.3 and r['per'] and 9 <= r['per'] <= 16: return 'hunts, ' + ('still growing' if late is not None and late > 3 else 'holds its size')
    return 'small swing, no clear trend'


def reduce():
    H = ['run', 'blades', 'wake', 'wind_m_s', 'pitch_gain_factor', 'gain_table_read_this_much_higher_deg', 'seconds_run', 'finished', 'pitch_drive', 'verdict', 'change_per_swing_over_last_six_pct', 'period_s', 'whole_swings_counted', 'pitch_each_way_last_60s_deg', 'speed_each_way_last_60s_rpm', 'pitch_each_way_60_120s_deg', 'pitch_each_way_120_180s_deg', 'pitch_each_way_180_240s_deg', 'pitch_each_way_240_300s_deg', 'pitch_lowest_last_60s_deg', 'pitch_highest_last_60s_deg', 'pitch_mean_last_60s_deg', 'speed_lowest_last_60s_rpm', 'speed_highest_last_60s_rpm', 'power_lowest_last_60s_MW', 'power_highest_last_60s_MW', 'power_mean_last_60s_MW', 'thrust_each_way_last_60s_MN', 'tip_twist_mean_last_60s_deg', 'root_flap_each_way_last_60s_MNm', 'tower_base_fore_aft_each_way_last_60s_MNm', 'step_ringing_first_seen_s', 'samples_with_ringing_pct']
    rows, tr, cy = [], [], []; f = lambda x, n=3: '' if x is None else f'%.{n}g' % x
    for d in sorted((deck.RUNS / 'hunt').iterdir()):
        if 'rough' in d.name: continue      # rough_wind.py reads those
        try: r, D, p, w = measure(d.name)
        except Exception as e: print('no numbers from', d.name, repr(e)[:90]); continue
        s = d.name.split('_'); t = D['Time']; e = t[-1]; done = d / 'done.json'; ok = done.exists() and json.loads(done.read_text())['ok']; r['last'] = swing(t, p, e - 60, e); wl = swing(t, w, e - 60, e); half = lambda k: (r[k + '_hi'] - r[k + '_lo']) / 2; cyc = cycles(t, D['BldPitch1']); late = [c[2] for c in cyc[-3:] if c[2] is not None]; v = verdict(r, per_cycle(cyc) if cyc else None, sum(late) / len(late) if late else None); cy += [[d.name, i, '%.1f' % c[0], '%.3g' % c[1], '' if c[2] is None else '%.0f' % c[2]] for i, c in enumerate(cyc, 1)]
        rows.append([d.name, 'twisting (BeamDyn)' if s[0] == 'bd' else 'no twist (ElastoDyn)', WHAT[s[1]], s[2], float(s[3][1:]) / 100 if len(s) > 3 and s[3][0] == 'g' else 1.0, float(s[3][1:]) / 100 if len(s) > 3 and s[3][0] == 'a' else 0.0, f(e, 4), 'yes' if ok else 'stopped by hand once clear' if done.exists() else 'no', 'follows with a lag of 3.14 rad/s, first order (PA_Mode 1)' if 'pa1' in s else 'at once (PA_Mode 0, as published)', v, f(per_cycle(cyc) if cyc else None), f(r['per'], 4) if r['last'] >= 0.1 else 'none', r['n'] if r['last'] >= 0.1 else '', f(r['last']), f(wl), f(r['p60']), f(r['p120']), f(r['p180']), f(r['p240']), f(r['pitch_lo']), f(r['pitch_hi']), f(r['pitch']), f(r['rpm_lo'], 4), f(r['rpm_hi'], 4), f(r['power_lo'], 4), f(r['power_hi'], 4), f(r['power'], 4), f(half('thrust')), f(r['twist']) if s[0] == 'bd' else 'cannot twist', f(half('flap')), f(half('tb')), *ringing_of(t, D['RotSpeed'])])
        g = np.arange(0, e, 0.5); tr += [[d.name, '%.1f' % T] + ['%.4g' % np.interp(T, t, D[k] * c) for k, c in (('BldPitch1', 1), ('RotSpeed', 1), ('GenPwr', 1e-3), ('RotThrust', 1e-3))] for T in g]
        print(d.name, v, *rows[-1][9:19])
    for n, h, x in (('hunting.csv', H, rows), ('hunting_traces.csv', ['run', 'time_s', 'pitch_deg', 'rotor_speed_rpm', 'power_MW', 'rotor_thrust_MN'], tr), ('hunting_cycles.csv', ['run', 'swing', 'time_of_peak_s', 'pitch_each_way_deg', 'change_from_the_swing_before_pct'], cy)):
        with open(OUT + n, 'w', newline='') as o: q = csv.writer(o); q.writerow(h); q.writerows(x)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2])
    if sys.argv[1] == 'look': look()
    if sys.argv[1] == 'reduce': reduce()
