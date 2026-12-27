#!/usr/bin/env python3
"""rows: bedplate-goes-oval
Shells of the published bedplate elbow at rest: free against held round, after a plain pipe bend has given the textbook factor. Needs CalculiX; takes about half a minute."""
from fr import *
import subprocess
def run(case, nt, ns): return json.loads(subprocess.run([sys.executable, str(ROOT / 'analysis/nacelle/bedplate/elbow.py'), '--case', case, '--nt', str(nt), '--ns', str(ns)], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
chk, free, held = run('check', 32, 18), run('published', 48, 36), run('round', 32, 18)
good = abs(chk['stress_factor'] / chk['ornl_1p95_over_h23'] - 1) < .1; oval = free['dead_peak_MPa'] > 2 * held['dead_peak_MPa'] and abs(held['dead_peak_MPa'] / held['beam_there_MPa'] - 1) < .15
verdict(__file__, 'bedplate-goes-oval', 'agrees' if good and oval else 'disagrees' if good else 'cannot say', f"At rest the published elbow peaks at {free['dead_peak_MPa']:.0f} MPa in shells; held round it peaks at {held['dead_peak_MPa']:.0f}, on the beam sum of {held['beam_there_MPa']:.0f}. Its mouth loses {-free['height_change_mm']:.0f} mm of height.",
        number=round(free['dead_peak_MPa'] / held['dead_peak_MPa'], 2), unit='times the peak of the same tube held round', inputs={'shape': 'report table 5-3, taper from WISDEM layout.py', 'load': 'the reference masses at their own places, no wind', 'check': chk}, assumed=['foot held all round', 'a 100 mm ring at the nose flange, no stiffeners inside'], numbers={'free': {k: free[k] for k in ('dead_peak_MPa', 'height_change_mm', 'width_change_mm', 'nodes')}, 'held_round': {k: held[k] for k in ('dead_peak_MPa', 'height_change_mm', 'nodes')}})
