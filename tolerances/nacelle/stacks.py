#!/usr/bin/env python
"""Tolerance sums of the nacelle that are not the air gap (that one: air_gap_stack.csv, analysis/nacelle/airgap/stack.py).  python tolerances/nacelle/stacks.py   writes fits.csv and preload_stack.csv
Main bearing: two tapered rows back to back at 45 degrees, preload set with one ground shim. Every line says whether it is computed or assumed."""
import csv, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; R = {k: v['value'] for k, v in json.loads((ROOT / 'analysis/nacelle/bearings/results.json').read_text()).items()}
def out(name, head, rows):
    with open(HERE / name, 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(rows)
    print(name); [print('  ', *r[:4], sep=' | ') for r in rows]
# ---- fits
two = lambda k, d=2: f"{R[k + '_min_mm']:.{d}f} to {R[k + '_max_mm']:.{d}f}"; B, O = R['mb1_bore_mm'], R['mb1_od_mm']
out('fits.csv', ['joint', 'size_mm', 'hole', 'shaft', 'tight_mm_plus_loose_minus', 'why', 'how_it_goes_together', 'kind'], [
    ['front outer ring in the main shaft', O, 'shaft bore S7', 'ring 0 / -0.150', two('mb1_outer_interference'), f"the load turns against this ring; needs {R['mb1_outer_interference_needed_mm']:.2f} so as not to creep", f"heat the shaft by {R['mb1_outer_fit_heat_shaft_by_K']:.0f} K", 'computed'],
    ['rear outer ring in the main shaft', O, 'shaft bore S7', 'ring 0 / -0.150', two('mb2_outer_interference'), 'the same', 'the same', 'computed'],
    ['front inner ring on the nose', B, 'ring 0 / -0.120', 'seat g6, -0.037 / -0.172', '-0.17 to 0.08', 'load stands still; the ring must slide when the clamp ring sets the preload', 'measure the ring first, finish the seat 0.05 to 0.10 below it: with g6 alone a ring at its lower limit would stick', 'computed'],
    ['rear inner ring on the nose', B, 'ring 0 / -0.120', 'seat h6, 0 / -0.135', '-0.14 to 0.12', 'load stands still; this ring stays where it is put', f"heat the ring by {math.ceil((.12 + .5) / (12e-6 * B)):.0f} K for half a millimetre of room", 'computed']])
# ---- preload: squeeze is how far the two inner rings are drawn together after the play is gone
sq, F0 = R['preload_squeeze_total_axial_mm'], R['preload_axial_N'] / 1e6; k = F0 / sq; al = 11.5e-6; Dm, L, tan = 3400., 1965., math.tan(math.radians(45)); perK = al * (Dm / tan - L)       # a warmer nose grows in radius and closes both rows (Dm / tan a), and grows in length between them and opens them (L)
lose = sq / perK; T20 = perK * 20
rows = [['shim ground to size', .010, 'assumed', 'surface grinder, micrometer at eight places'], ['distance measured with the rows just closed', .030, 'assumed', 'four depth gauges on the clamp ring; a pull gauge on the shaft settles it'], ['ring faces out of parallel, both rings', .020, 'assumed', 'P5 class of the maker'], ['clamp ring settles on its seats', .020, 'assumed', 'measured again after 24 hours, shim changed once if needed']]
lin = sum(r[1] for r in rows); rss = math.sqrt(sum(r[1] ** 2 for r in rows)); n = lambda x: f'{x:.3f}'
rows = [[a, n(b), f'{b * k:.2f}', c, d] for a, b, c, d in rows] + [
    ['all of it, worst case', n(lin), f'{lin * k:.2f}', 'computed', f'preload lands between {F0 - lin * k:.1f} and {F0 + lin * k:.1f} MN'], ['all of it, root of squares', n(rss), f'{rss * k:.2f}', 'computed', f'between {F0 - rss * k:.1f} and {F0 + rss * k:.1f} MN; life hardly moves between 0.5 and 8 MN (33 to 50 years, README of the bearings)'],
    ['nose 1 K warmer than the shaft', n(perK), f'{perK * k:.2f}', 'computed', '11.5e-6 x (3400 / tan 45 - 1965): the rows close by the growth in radius and open by the growth in length'],
    ['nose 20 K warmer', n(T20), f'{T20 * k:.1f}', 'computed', f'straight line sum; preload {F0 + T20 * k:.0f} MN. The bearing model gives 49 years there'],
    [f'nose {lose:.0f} K colder: the preload is gone', n(-sq), f'{-F0:.1f}', 'computed', 'below this the rows have play; at 20 K colder the bearing model still gives 24 years, limit 20'], ['nose 20 K colder', n(-T20), f'{-F0:.1f}', 'computed', f'{T20 - sq:.2f} mm of play in all']]
out('preload_stack.csv', ['item', 'squeeze_mm', 'preload_MN', 'kind', 'note'], rows)
print(f'spring of both rows {k:.0f} MN/mm, {perK * 1e3:.1f} micrometres per K, preload gone at {lose:.1f} K')
