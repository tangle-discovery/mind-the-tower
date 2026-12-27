"""Which conditions give the report's CP 0.489 and which the table's 0.462? Rigid rotor, fixed speed at tip speed ratio 9, pitch 0, 10 m/s. usage: cp_check.py queue | reduce"""
import csv, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from queue_run import put
RIG = {k: 'False' for k in ('FlapDOF1', 'FlapDOF2', 'EdgeDOF', 'GenDOF', 'YawDOF', 'TwFADOF1', 'TwFADOF2', 'TwSSDOF1', 'TwSSDOF2')}
FLAT = {'ShftTilt': 0.0, 'PreCone(1)': 0.0, 'PreCone(2)': 0.0, 'PreCone(3)': 0.0}
NOTWR = {'TwrPotent': 0, 'TwrShadow': 0, 'TwrAero': 'False', 'AFAeroMod': 1}
C = {'cp/square_on': ('no tilt, no cone, no shear, no tower', dict(ed={**RIG, **FLAT}, ad=NOTWR), 0.0), 'cp/like_table': ('tilt 6 deg, cone 4 deg, shear 0.12, no tower', dict(ed=RIG, ad=NOTWR), 0.12),
     'cp/deck_no_shear': ('tilt 6 deg, cone 4 deg, no shear, no tower', dict(ed=RIG, ad=NOTWR), 0.0)}
if __name__ == '__main__':
    if sys.argv[1] == 'queue':
        for n, (_, k, sh) in C.items(): put(n, 6, tmax=18, wind={'u': 10, 'shear': sh}, pitch=0, rpm=9 * 10 / 120.97 * 30 / np.pi, subst=False, fst={'CompServo': 0}, **k)
    else:
        rows = []; q = 0.5 * 1.225 * np.pi * 120.97**2 * 100
        for n, (what, _, sh) in C.items():
            e = deck.load(n); w = e['Time'] > e['Time'][-1] - 60 / 7.1047; rows.append([n, what, float('%.4g' % (e['RtAeroPwr'][w].mean() / q / 10)), float('%.4g' % (e['RtAeroFxh'][w].mean() / q)), float('%.4g' % e['RotSpeed'][w].mean())])
        with open(__file__.rsplit('/tools/', 1)[0] + '/cp_check.csv', 'w', newline='') as f: csv.writer(f).writerows([['case', 'conditions', 'CP_aero', 'CT_aero', 'rotor_speed_rpm'], *rows])
        for r in rows: print(*r)
