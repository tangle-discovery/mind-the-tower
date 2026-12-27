#!/usr/bin/env python3
"""Lift one part out of the machine: its solid, its drawing, its material and its reason, in one folder you can take elsewhere.
  python3 tools/lift.py                 list every part by area
  python3 tools/lift.py main_shaft      writes lifted/main_shaft/
  python3 tools/lift.py shaft           near names are suggested
Nothing is typed in here: it all comes from cad/*/parts.csv, cad/*/step, cad/*/stl, drawings/, cad/*/design.json and build.json."""
import csv, difflib, json, pathlib, re, shutil, sys
R = pathlib.Path(__file__).resolve().parent.parent
rows = {}
for f in sorted(R.glob('cad/*/parts.csv')):
    for r in csv.DictReader(open(f)): rows[r['id']] = dict(r, area=f.parent.name)
if not rows: sys.exit('No parts list on file. Run ./rebuild.sh cad first.')
if len(sys.argv) < 2:
    for a in sorted({r['area'] for r in rows.values()}):
        L = [r for r in rows.values() if r['area'] == a]; print(f'\n{a} ({len(L)} kinds of part)'); print('  ' + ', '.join(r['id'] for r in L))
    sys.exit(print('\nTake one: python3 tools/lift.py <id>'))
pid = sys.argv[1]
if pid not in rows:
    near = [k for k in rows if pid in k] or difflib.get_close_matches(pid, rows, 6, .4)
    sys.exit(f'No part called {pid}. ' + ('Did you mean: ' + ', '.join(near[:12]) if near else 'Run without a name for the list.'))
r = rows[pid]; out = R / 'lifted' / pid; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); got = []
stem = lambda p: re.sub(r'[^a-z0-9]+', '_', p.stem.lower())
def names(t): t = t.lower(); return [t] + ([re.sub(r'_\d+$', '', t)] if re.search(r'_\d+$', t) else [])
for d in (R / 'cad' / r['area'] / 'step', R / 'cad' / r['area'] / 'stl', *(R / 'drawings').glob('*'), *(R / 'tolerances').glob('*')):
    if not d.is_dir(): continue
    for f in sorted(d.iterdir()):
        if f.is_file() and f.suffix != '.py' and any(stem(f) == n or (d.parent.name in ('drawings', 'tolerances') and n in stem(f)) for n in names(pid)): shutil.copy2(f, out / f.name); got.append(f.relative_to(R).as_posix())
why = []; D = R / 'cad' / r['area'] / 'design.json'
def walk(o, path=''):
    if isinstance(o, dict):
        if 'value' in o and ('why' in o or 'kind' in o): why.append((path, o)); return
        for k, v in o.items(): walk(v, f'{path}.{k}' if path else k)
if D.exists(): walk(json.loads(D.read_text()))
words = {w for w in pid.split('_') if len(w) > 3 and not w.isdigit()}
hits = [(k, o) for k, o in why if words & set(re.split(r'[^a-z]+', (k + ' ' + str(o.get('why', ''))).lower()))][:14]
steps = [s for s in json.loads((R / 'build.json').read_text()).get('steps', []) if pid in json.dumps(s) or words and all(w in json.dumps(s).lower() for w in words)][:4] if (R / 'build.json').exists() else []
m = json.loads((R / 'machine.json').read_text())['dial']
T = [f"# {r['name']}", '', f"Lifted from the {m['rotor_diameter_m']:g} m, {m['rated_power_MW']:g} MW machine, area `cad/{r['area']}`.", '', f"- How many: {r['qty']}", f"- Mass of one: {float(r['mass_kg']):,.4g} kg" if r['mass_kg'] else '- Mass: not on file', f"- Material: {r['material']}", f"- Made by: {r['process']}", f"- Located by: {r['located_by']}", f"- Held by: {r['held_by']}", f"- Reached by: {r['access']}", f"- Mass is: {r['kind']}" + (f"; the reference says {r['reference_mass_kg']} kg" if r['reference_mass_kg'] else '')]
if r.get('note'): T.append(f"- Reason: {r['note']}")
if hits: T += ['', '## Numbers behind it', '', '| Number | Value | Kind | Why |', '|---|---|---|---|'] + [f"| {k} | {o['value']} {o.get('unit', '')} | {o.get('kind', '')} | {str(o.get('why', o.get('from', ''))).replace('|', '/')} |" for k, o in hits]
if steps: T += ['', '## Where it goes in the build', ''] + [f"- {s.get('id')}: {s.get('what')}" + (f" Goes wrong: {s['what_goes_wrong']}" if s.get('what_goes_wrong') else '') for s in steps]
T += ['', '## Files here', ''] + ([f'- `{pathlib.Path(g).name}` from `{g}`' for g in got] or ['- No solid or drawing on file for this part. Run `./rebuild.sh cad`, or cut it from the area assembly in `cad/' + r['area'] + '`.']) + ['', 'Solids are in millimetres. Take it, change it, use it; see LICENSE in the repository.']
(out / 'README.md').write_text('\n'.join(T) + '\n'); print(f'{out.relative_to(R)}: ' + ', '.join(sorted(p.name for p in out.iterdir())))
