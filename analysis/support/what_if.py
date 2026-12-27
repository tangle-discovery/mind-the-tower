#!/usr/bin/env python
"""What did each choice cost in steel? Sizes the whole support structure again with one thing changed, all else the same, and keeps only the totals. Three or four minutes, on request; writes what_if.csv."""
import csv, subprocess, tempfile
from common import *
RUNS = [('as we would build it', {}, {}), ('tower top as light as published (948 t)', dict(TOP_MASS='reference'), {}), ('no ring weld ground flush, plate instead', {}, dict(grind_ring_welds=False)), ('fatigue from the 22 MW report only, our own runs left out', dict(FATIGUE_LOAD='scaled'), {})]
if __name__ == '__main__':
    rows = []
    for name, env, target in RUNS:
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / 's.json'; r = subprocess.run([sys.executable, str(ROOT / 'cad/support/size.py')], capture_output=True, text=True, timeout=900, env={**os.environ, 'TOP_MASS': 'drawn', **env, 'STRUCTURE_OUT': str(p), 'SIZING_WHAT_IF': json.dumps(target)})
            if r.returncode: rows.append([name] + ['no design found'] + [''] * 6); print(name, r.stderr[-400:]); continue
            c = json.loads(p.read_text())['corrected']; st = c['stations']; mass = lambda qs: sum(math.pi * ((q['od0'] + q['od1']) / 2 - q['t']) * q['t'] * (q['z1'] - q['z0']) for q in qs) * RHO / 1e3; tb = load()[0]['geometry']['tower_base_m']
            rows.append([name, c['tower_top_t'], c['plate_t'], round(mass([q for q in st if q['z0'] < tb - .05])), round(mass([q for q in st if q['z0'] >= tb - .05])), round(max(q['t'] for q in st) * 1e3, 1), c['damper']['mass_kg'] / 1e3, c['first_mode_Hz']['damper_locked']]); print(rows[-1], flush=True)
    with open(HERE / 'what_if.csv', 'w', newline='') as fh: w = csv.writer(fh); w.writerow(['what is changed', 'tower top t', 'plate altogether t', 'pile and transition piece plate t (rings not cut out)', 'tower plate t (rings not cut out)', 'thickest wall mm', 'sway damper t', 'first swing Hz']); w.writerows(rows)
