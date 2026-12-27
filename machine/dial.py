#!/usr/bin/env python3
"""Turn the main dial and see what breaks: rotor_diameter_m to 120 and to 280, each in a scratch copy, every subsystem built again.
  python machine/dial.py                    both sizes, about four minutes on four cores; writes machine/DIAL.md and build/machine/dial.json. The real build is not touched
  python machine/dial.py 160                another size       --keep <folder>: leave the scratch copies there       --clash: try every pair for overlaps as well (slow)       --reuse: with --keep, take the copies left there with the newest part files; seconds for what did not change
What is asked of every kind of part:
  1. It builds.                                2. A machine part follows the dial: its size over the size at 242 m is the dial over 242.
  3. A thing made for people (door, ladder, stair, rail, grating, lamp, cabinet, extinguisher, sign) keeps its thickness and step: it may get longer or more of it, not smaller.
  4. A bolt keeps a diameter from the metric series. It may be another size of the series or another number of them, never M64 times 0.496."""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; REF_D = 241.94
HUMAN = re.compile(r'ladder|rung|stile|stair|handrail|_rail_(post|top|knee|foot|toe)|rail_(post|top|knee|toe)|grating|tread|step|(^|_)door|hatch|manway|man_(hole|way)|extinguisher|(^|_)lamp|(^|_)light(_|$)|cabinet|first_aid|bench|chair|boot|helmet|fall_arrest|rest_seat|handle|(^|_)sign(_|$)|label|toe_board|lift_|rescue|life_ring|walkway|gate|fence|locker|torque_wrench|tool')
BOLT = re.compile(r'(^|_)(bolt|stud|nut|screw|washer|eyebolt)s?(_|$)(?!cap|sleeve|crate|number|circle)'); SERIES = {3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 42, 45, 48, 52, 56, 60, 64, 68, 72, 76, 80, 85, 90, 95, 100, 110, 125, 140}
ENV = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
BUILD = "import sys; sys.path.insert(0, sys.argv[1] + '/machine'); import assemble as a; a.OUT.mkdir(parents=True, exist_ok=True)\nfor n in sys.argv[2:]: print(n, '|', a.build(n)[1] or 'OK', flush=True)"
def again(D, base):
    """the copy that --keep left, with today's part files"""
    W = pathlib.Path(base) / f'dial_{D:g}'; [shutil.copy(f, W / 'machine' / f.relative_to(HERE)) for f in (*HERE.glob('*.py'), *HERE.glob('parts/*.py'))]; notes, sized = json.loads((W / 'notes.json').read_text()); return W, notes, sized
def scratch(D, base):
    """a copy of what the solids read, with the dial turned, the model derived again and the support sized again"""
    W = pathlib.Path(base) / f'dial_{D:g}'; shutil.rmtree(W, ignore_errors=True); (W / 'build').mkdir(parents=True); skip = shutil.ignore_patterns('__pycache__', '*.glb', '*.step', 'step', 'stl', '*.png', 'look', '*.blend')
    for x in ('machine', 'model', 'reference', 'tools', 'cad', 'analysis'): shutil.copytree(ROOT / x, W / x, ignore=skip)
    for x in ('machine.json', 'package.json'): shutil.copy(ROOT / x, W / x)
    for x in (ROOT / 'build').glob('*.json'): shutil.copy(x, W / 'build' / x.name)
    notes = []; run = lambda c: subprocess.run(c, cwd=W, env=ENV, capture_output=True, text=True); r = run(['node', 'tools/another.mjs', f'rotor_diameter_m={D:g}']); notes.append((r.stdout + r.stderr).strip().split('\n')[-1])
    if r.returncode: raise SystemExit(notes[-1])
    r = run(['node', 'model/derive.mjs']); notes.append('model: ' + ('derived again' if r.returncode == 0 else 'NOT derived: ' + (r.stderr.strip().split('\n') or [''])[-1])); r = run([sys.executable, 'cad/support/size.py']); sized = r.returncode == 0; notes.append('support: ' + ('tower and pile sized again' if sized else 'NOT sized: ' + (r.stdout + r.stderr).strip().split('\n')[-1]))
    if sized: run(['node', 'model/derive.mjs'])
    (W / 'notes.json').write_text(json.dumps((notes, sized))); return W, notes, sized
def kinds(folder):
    """per subsystem and kind: count, box and mass-free volume of its largest solid"""
    out = {}
    for f in sorted(folder.glob('*.npz')):
        d = np.load(f); k_ = {}
        for k, n in enumerate(d['names']):
            v = d['V'][d['voff'][k]:d['voff'][k + 1]].astype(float); t = v[d['F'][d['foff'][k]:d['foff'][k + 1]]]; vol = abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6); q = k_.setdefault(str(n), dict(n=0, vol=0, box=None, all=0)); c = int(d['aoff'][k + 1] - d['aoff'][k]); q['n'] += c; q['all'] += vol * c
            if vol > q['vol']: q['vol'] = vol; q['box'] = sorted(np.ptp(v, axis=0))
        out[f.stem] = k_
    return out
def judge(ref, new, s):
    """what stays the wrong size: three lists"""
    stuck, shrunk, odd = [], [], []; tot = sum(q['all'] for q in ref.values())
    for n, q in new.items():
        r = ref.get(n)
        if not r or not r['vol'] or not q['vol']: continue
        lin = (q['vol'] / r['vol']) ** (1 / 3); a = [x / y if y > 1e-6 else 1 for x, y in zip(q['box'], r['box'])]; near = lambda x, y: abs(x / y - 1) < .03
        if BOLT.search(n): 
            if near(a[0], s) and near(a[1], s) and near(a[2], s): odd.append((n, r['box'][1], q['box'][1]))
        elif HUMAN.search(n):
            if near(a[0], s) and near(a[1], s) and near(a[2], s): shrunk.append((n, lin))
        elif near(lin, 1) and near(a[2], 1) and r['all'] / tot > 1e-3: stuck.append((n, 100 * r['all'] / tot))
    return sorted(stuck, key=lambda x: -x[1]), shrunk, odd
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('sizes', nargs='*', type=float, default=[120, 280]); p.add_argument('--keep'); p.add_argument('--clash', action='store_true'); p.add_argument('--reuse', action='store_true'); p.add_argument('--jobs', type=int, default=3); o = p.parse_args(); t0 = time.time(); sys.path.insert(0, str(HERE)); import layout
    if abs(layout.S - 1) > 1e-3: raise SystemExit('machine.json is not at the reference size; the comparison needs build/machine at 241.94 m')
    crew = [n for n in layout.CREW if (HERE / 'parts' / f'{n}.py').exists()]; miss = [n for n in crew if not (ROOT / 'build/machine' / f'{n}.npz').exists()]
    if miss: raise SystemExit('build first: python machine/assemble.py --no-check   (missing: ' + ', '.join(miss) + ')')
    ref, tmp = kinds(ROOT / 'build/machine'), o.keep or tempfile.mkdtemp(); res = {}
    for D in o.sizes:
        W, notes, sized = (again if o.reuse else scratch)(D, tmp); s = D / REF_D; todo, live, log = list(crew), [], {}
        while todo or live:
            while todo and len(live) < o.jobs: n = todo.pop(0); live.append((n, subprocess.Popen([sys.executable, '-c', BUILD, str(W), n], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
            for x in [x for x in live if x[1].poll() is not None]: live.remove(x); out = x[1].stdout.read().strip().split('\n')[-1]; log[x[0]] = out.split('|', 1)[1].strip() if '|' in out else out
            time.sleep(.2)
        new = kinds(W / 'build/machine'); R = res[f'{D:g}'] = dict(scale=round(s, 4), notes=notes, support_sized=sized, subsystems={})
        for n in crew:
            q = dict(builds=log[n])
            if n in new: a, b, c = judge(ref.get(n, {}), new[n], s); q.update(pieces=sum(x['n'] for x in new[n].values()), pieces_at_242=sum(x['n'] for x in ref.get(n, {}).values()), stays_at_242_size=[(x, round(y, 1)) for x, y in a], made_for_people_but_scaled=[(x, round(y, 2)) for x, y in b], bolts_off_the_series=[(x, round(u, 1), round(v, 1)) for x, u, v in c])
            R['subsystems'][n] = q
        if o.clash:
            r = subprocess.run([sys.executable, str(W / 'machine/assemble.py'), '--jobs', str(o.jobs)], env=ENV, capture_output=True, text=True); f = W / 'build/machine/report.json'; rep = json.loads(f.read_text()) if f.exists() else {}
            for n in crew: R['subsystems'][n]['overlaps'] = [f"{x['a']} x {x['b']}, {x['cm3']} cm3" for x in rep.get(n, {}).get('overlaps', [])]
        print(f'{D:g} m:', ', '.join(f'{n} {"ok" if v == "OK" else "FAILS"}' for n, v in log.items()), f'{time.time() - t0:.0f} s', flush=True)
    json.dump(res, open(ROOT / 'build/machine/dial.json', 'w'), indent=1); (HERE / 'DIAL.md').write_text(words(res)); print('written: machine/DIAL.md')
    if not o.keep: shutil.rmtree(tmp, ignore_errors=True)
def words(res):
    L = ['# What happens when the dial is turned\n\nMade by `python machine/dial.py`; do not edit. Only `rotor_diameter_m` is set. Power, hub height and depth follow by the rule in `tools/another.mjs`, the model and the tower are worked out again, then every subsystem is built. "Stays at 242 m size" lists machine parts over a thousandth of their subsystem\'s volume; the number is their share in percent; for a ship, a bottle or a bought cabinet that is right, for a casting or a winding it is not. The vessel is a real ship and does not belong to the machine.\n']
    for D, R in res.items():
        S_ = R['subsystems']; bad = [n for n, q in S_.items() if q['builds'] != 'OK']; L.append(f"## {D} m, {R['scale']} times the reference\n\n{len(S_) - len(bad)} of {len(S_)} subsystems build.\n\n" + '\n'.join('- ' + x for x in R['notes']) + '\n\n| Subsystem | Builds | Pieces, at 242 m | Stays at 242 m size | Made for people, but scaled | Bolts off the series |\n|---|---|---|---|---|---|')
        cut = lambda l, f, m=6: ', '.join(f(x) for x in l[:m]) + (f' and {len(l) - m} more' if len(l) > m else '') if l else 'none'
        for n, q in S_.items(): L.append(f"| {n} | {'yes' if q['builds'] == 'OK' else '**no:** ' + q['builds'].replace('|', '/')[:160]} | " + (f"{q['pieces']:,}, {q['pieces_at_242']:,} | {cut(q['stays_at_242_size'], lambda x: f'{x[0]} {x[1]}')} | {cut(q['made_for_people_but_scaled'], lambda x: x[0])} | {cut(q['bolts_off_the_series'], lambda x: x[0])} |" if 'pieces' in q else ' | | | |'))
        L.append('')
        if any('overlaps' in q for q in S_.values()): L.append('Overlaps at this size:\n\n' + '\n'.join(f"- {n}: " + ('; '.join(q['overlaps'][:12]) or 'none') for n, q in S_.items() if 'overlaps' in q) + '\n')
    return '\n'.join(L)
if __name__ == '__main__': main()
