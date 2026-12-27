#!/usr/bin/env python
"""Builds the support structure from build/derived.json and design.json.
  python build.py          page model, parts list, analysis, build order, solids and assembly (about a minute and a half)
  python build.py --glb    page model only (one second)
  python build.py --fast   everything except the solids (about ten seconds)"""
import json, os, subprocess, sys, pathlib, time; from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path(__file__).resolve().parent; A = H.parent.parent / 'analysis/support'; sys.path.insert(0, str(H))
def run(*c): r = subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True); (print(r.stdout[-1500:], r.stderr[-3000:]), os._exit(1)) if r.returncode else None
def warnings():
    r = json.loads((A / 'results.json').read_text()); f = r['frequency']; j = r['flange']['joints']; b = r['buckling']; out = []
    if f['pisa_dense'] < 1.1 * f['f1P_high_Hz']: out.append(f"first mode {f['pisa_dense']:.3f} Hz is not 10% above once a turn at full speed ({f['f1P_high_Hz']:.3f} Hz): the rotor will shake this tower, make it wider or shorter")
    if f['pisa_dense'] > .9 * f['f3P_low_Hz']: out.append(f"first mode {f['pisa_dense']:.3f} Hz is not 10% below three times a turn at the slowest speed ({f['f3P_low_Hz']:.3f} Hz)")
    out += [f"{k}: bolts at {100 * v['util']:.0f}% of strength" for k, v in j.items() if v['util'] > 1] + [f"{k}: bolt fatigue {v['damage_at_drawing_flatness']:.2f} of a life used with the gaps the drawing allows" for k, v in j.items() if v['damage_at_drawing_flatness'] > 1] + [f"{k}: buckling at {100 * v['utilisation']:.0f}% (can {v['can']}, z {v['z']:.0f} m)" for k, v in b.items() if isinstance(v, dict) and k.endswith('class_B') and v['utilisation'] > 1]
    if b['pile_D_over_t'] > 120.5: out.append(f"pile diameter over wall is {b['pile_D_over_t']:.0f}, above the usual 120 for hammering")
    return out
if __name__ == '__main__':
    from layout import layout
    import page_model
    t = time.time(); L = layout()
    if L['damper'] and 'stop_m' not in L['damper']: run(A / 'damper.py'); L = layout()  # the stops are sized once per design
    _, st = page_model.build(L, H / 'support.glb'); print('support.glb', st)
    if '--glb' not in sys.argv:
        full = '--fast' not in sys.argv; ex2 = ThreadPoolExecutor(1); sol = ex2.submit(run, H / 'solids.py') if full else None  # solids need only the layout, so they start now, on their own core
        for stage in (['frequency'], ['waves', 'lift', 'turning_gear'], ['buckling', 'scour_rock', 'pile_foot'], ['flange', 'top_joint']):  # checks in one stage do not need each other
            with ThreadPoolExecutor(2 if full else 3) as ex: list(ex.map(lambda n: run(A / f'{n}.py'), stage))
        run(A / 'compare.py'); run(H / 'story.py'); run(H / 'masses.py'); run(H / 'interface.py'); run(H.parent.parent / 'tolerances/support/flange_gap.py'); run(H.parent.parent / 'tolerances/support/docking_stack.py'); run(H / 'build_order.py'); print('analysis, parts.csv and build.json done', f'{time.time() - t:.0f} s'); [print('WARNING', w) for w in warnings()]
        if full: sol.result(); print('solids done', f'{time.time() - t:.0f} s')
