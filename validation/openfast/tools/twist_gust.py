"""How much wider is the tip to tower gap in the rated wind gusts when the blade may twist? The same gust, start, controller and wake (as shipped) with BeamDyn and with ElastoDyn blades.
usage: twist_gust.py run NAME (bd_eog, ed_eog, bd_ecd, ed_ecd) | reduce        reduce writes twist_gust.csv
The gust comes at 30 s instead of 60 s to save time; both blades get the same shorter start, so they are compared with each other, not with gusts.csv.
"""
import csv, json, sys, time; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck, cases, blades
from hunting import BEAM, STICK
from steady_cases import start
OUT = __file__.rsplit('/tools/', 1)[0] + '/'; T0, U = 30.0, 10.66


def run(name):
    b, g = name.split('_'); w = cases.eog(U, t0=T0) if g == 'eog' else cases.ecd(U, -1, t0=T0); k = dict(BEAM if b == 'bd' else STICK, tmax=T0 + 16, wind={'uni': w}, fst={'OutFileFmt': 3}, ed={'TTDspFA': 0.8}, azimuth=0, **start(U))
    if b == 'ed': k['ed'].update(BldNodes=25, OoPDefl=14)
    p, tip = blades.blade(k.pop('adnodes')); k.update(adblade=p, blout='3, 6, 8, 11, 13, 15, 18, 21, 26'); t = time.time(); ok, sec, msg = deck.run(deck.make('twistgust/' + name, **k), timeout=3 * 3600)
    (deck.RUNS / 'twistgust' / name / 'done.json').write_text(json.dumps({'ok': ok, 's': round(sec), 'msg': msg})); print(name, ok, round(sec), msg[-200:])


def text(p):
    L = p.read_text().splitlines(); i = next(j for j, l in enumerate(L) if l.startswith('Time')); H = [h.strip() for h in L[i].split('\t')]; R = [l.split('\t') for l in L[i + 2:]]; A = np.array([r for r in R if len(r) == len(H)], float); return {h: A[:, j] for j, h in enumerate(H)}


def reduce():
    import steady, ringing; rows = []
    for n in ('ed_eog', 'bd_eog', 'ed_ecd', 'bd_ecd'):
        p = deck.RUNS / 'twistgust' / n
        if not (p / 'done.json').exists(): print('not finished:', n); continue
        good = json.loads((p / 'done.json').read_text())['ok']      # a run that stopped after the closest pass still counts, and says where it stopped
        e = deck.load('twistgust/' + n) if (p / 'case.outb').exists() else text(p / 'case.out'); e = steady.beam(e) if n[:2] == 'bd' else e; t = e['Time']; w = (t >= T0) & (t <= min(T0 + 14, ringing.clean_until(e))); v = (t >= T0 - 8) & (t < T0); G = np.min([e[f'B{b}N9Clrnc'] for b in (1, 2, 3)], axis=0); i = np.flatnonzero(w)[G[w].argmin()]
        q = [e['RootMyc1'][w].max() / 1e3] if n[:2] == 'bd' else [max(e[f'RootMyc{b}'][w].max() for b in (1, 2, 3)) / 1e3]
        rows.append([n, 'operating gust' if n.endswith('eog') else 'coherent gust turning 67 deg', 'can twist (BeamDyn)' if n[:2] == 'bd' else 'cannot twist (ElastoDyn)', G[i], t[i] - T0, G[v].min(), e['BldPitch1'][i], e['RotSpeed'][i], e['Wind1VelX'][i], e['RtAeroFxh'][w].max() / 1e6, q[0], np.degrees(4 * np.arctan(e['B1TipRDzr'][i] / 4)) if n[:2] == 'bd' else 0.0, t[-1] - T0, 'yes' if good else 'no, BeamDyn stopped converging'])
    H = ['run', 'gust', 'blade', 'smallest_gap_m', 'seconds_after_gust_start', 'smallest_gap_in_8_s_before_gust_m', 'pitch_then_deg', 'rotor_speed_then_rpm', 'hub_wind_then_m_s', 'largest_aero_thrust_MN', 'largest_root_flap_moment_blade1_or_all_MNm', 'blade1_tip_twist_then_deg', 'seconds_run_after_gust_start', 'ran_to_the_end']
    with open(OUT + 'twist_gust.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(H); c.writerows([[x if isinstance(x, str) else '%.4g' % x for x in r] for r in rows])
    for r in rows: print(r)


if __name__ == '__main__': run(sys.argv[2]) if sys.argv[1] == 'run' else reduce()
