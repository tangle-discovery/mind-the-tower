"""Wind step traces at 10 Hz: steps.csv (one long table, column `case` says which stair). The team's model is compared with these untuned."""
import csv, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np
import deck
from gusts import finished, OUT
C = [('Time', 'time_s', 1, 2), ('Wind1VelX', 'wind_m_s', 1, 3), ('BldPitch1', 'pitch_deg', 1, 3), ('RotSpeed', 'rotor_speed_rpm', 1, 4), ('GenPwr', 'electric_power_MW', 1e-3, 4), ('RtAeroPwr', 'aero_power_MW', 1e-6, 4), ('RtAeroFxh', 'aero_thrust_MN', 1e-6, 4), ('OoPDefl1', 'tip_out_of_plane_blade1_m', 1, 3), ('RootMyb1', 'root_flap_moment_blade1_MNm', 1e-3, 3), ('Azimuth', 'azimuth_blade1_deg', 1, 1)]
def main():
    n = 0
    with open(OUT + 'steps.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['case'] + [c[1] for c in C])
        for name in finished('steps/'):
            e = deck.load(name)
            for i in np.flatnonzero(e['Time'] >= 40): w.writerow([name[6:]] + [round(float(e[c][i]) * s, d) for c, _, s, d in C]); n += 1
    print(finished('steps/'), n, 'rows')
if __name__ == '__main__': main()
