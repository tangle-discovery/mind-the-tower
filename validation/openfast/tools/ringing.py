"""Find false force spikes in finished runs.

With the rotor far out of the wind (67 deg after the coherent gust) AeroDyn's momentum solution now and then returns a force that is
wrong for one step: a power coefficient of 4.2 for one sample, or enough torque to move the rotor speed by 2.5 rpm in 0.05 s. The
structure then rings. It happens with every time step tried (0.01, 0.00625, 0.005 s), so it is not a step problem.
Measure: second difference at 20 Hz of aerodynamic torque and of the vertical force at the yaw bearing.
Clean runs stay below 0.2 MNm and 11 kN, the coherent gust itself below 2.2 MNm and 85 kN; spikes are above 5 MNm.
`clean_until` gives the time of the first spike, less one second, or the end of the run; the reducers use nothing after it.
Use: ringing.py [name ...]   (no names: every finished run)
"""
import os, sys, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck
TORQUE, FZ = 5.0, 500.0      # MNm and kN; chosen in the gap between clean runs and spikes

def spikes(e, start=20.0):
    """Times of samples that no rotor could produce. Channels scaled to the 20 Hz output step."""
    t = np.asarray(e['Time']); k = max(1, int(round(0.05 / (t[1] - t[0])))); t = t[::k]; bad = np.zeros(len(t) - 2, bool); at20 = t[1] - t[0] < 0.06
    if 'RtAeroMxh' in e: bad |= np.abs(np.diff(np.asarray(e['RtAeroMxh'])[::k] / 1e6, 2)) > TORQUE * (1 if at20 else 2)
    if 'YawBrFzp' in e: bad |= np.abs(np.diff(np.asarray(e['YawBrFzp'])[::k], 2)) > FZ * (1 if at20 else 2)
    return t[1:-1][bad & (t[1:-1] >= start)]

def clean_until(e, start=20.0):
    s = spikes(e, start); return float(s[0]) - 1.0 if len(s) else float(e['Time'][-1])

if __name__ == '__main__':
    root = os.path.expanduser('~/runs')
    names = sys.argv[1:] or sorted(os.path.relpath(os.path.dirname(f), root) for f in glob.glob(root+'/*/*/*.outb'))
    for n in names:
        if n.split('/')[0] in ('b', 'y', 't', 'smoke', 'prof'): continue
        try: e = deck.load(n)
        except Exception as x: print(n, 'unreadable', type(x).__name__); continue
        s = spikes(e); print('%-34s end %6.1f s  spikes %4d  %s' % (n, e['Time'][-1], len(s), 'first at %.2f s' % s[0] if len(s) else 'clean'))
