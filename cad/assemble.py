#!/usr/bin/env python3
"""Join the three CAD areas: parts.csv, cad/masses.csv, the joints between areas, and cad/turbine.step.
  python cad/assemble.py            everything
  python cad/assemble.py --lists    lists and joint checks only (one second)
Frames: rotor at the hub centre, x along the shaft; nacelle at the tower top flange; support in the world. Fails loudly when two areas do not meet."""
import csv, json, math, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent; C = R / 'cad'
D = json.loads((R / 'build/derived.json').read_text()); G = D['geometry']
COLS = ['area', 'id', 'name', 'qty', 'mass_kg', 'material', 'process', 'located_by', 'held_by', 'access', 'reference_mass_kg', 'kind', 'note']
rows, bad = [], []
for a in ('rotor', 'nacelle', 'support'):
    f = C / a / 'parts.csv'
    if not f.exists(): bad.append(f'{f.relative_to(R)} is missing: run cad/{a}/build.py'); continue
    for n, q in enumerate(csv.DictReader(open(f)), 2):
        if None in q: bad.append(f'{f.relative_to(R)} line {n}: more cells than columns, quote the text that has a comma')
        for k in ('material', 'process', 'located_by', 'held_by', 'access'):
            if not (q.get(k) or '').strip(): bad.append(f"{f.relative_to(R)} line {n}: {q.get('id')} has no {k}")
        rows.append({'area': a, **{k: q.get(k, '') for k in COLS[1:]}})
seen = {}
for q in rows:
    if q['id'] in seen: bad.append(f"part id {q['id']} is used by {seen[q['id']]} and {q['area']}")
    seen[q['id']] = q['area']
with open(R / 'parts.csv', 'w', newline='') as f: w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
t = {a: sum(float(q['qty']) * float(q['mass_kg']) for q in rows if q['area'] == a) / 1000 for a in ('rotor', 'nacelle', 'support')}
print(f"parts.csv: {len(rows)} kinds of part, {sum(float(q['qty']) for q in rows):.0f} pieces; tonnes: " + ', '.join(f'{k} {v:.0f}' for k, v in t.items()))
# joints: both sides must offer the same circle, count and thread
I = {a: json.loads((C / a / 'interface.json').read_text()) if (C / a / 'interface.json').exists() else {} for a in ('rotor', 'nacelle', 'support')}
def meet(name, A, B, keys=('bolt_circle', 'bolts', 'thread')):
    if not A or not B: bad.append(f'joint {name}: one side is not on file'); return
    for k in keys:
        x, y = A.get(k), B.get(k)
        same = abs(x - y) <= 1 if isinstance(x, (int, float)) and isinstance(y, (int, float)) else x == y
        print(f'joint {name}: {k} {x} | {y}', 'ok' if same else 'DOES NOT MEET')
        if not same: bad.append(f'joint {name}: {k} is {x} on one side and {y} on the other')
meet('hub to shaft', I['rotor'].get('main_shaft_joint'), I['nacelle'].get('main_shaft_joint'))
meet('nacelle to tower', I['nacelle'].get('tower_top_joint'), I['support'].get('tower_top_joint'), ('bolt_circle', 'bolts', 'thread', 'flange_thickness'))
# a tool on every stud: pitch along the circle against what the tensioner needs
for a, F in I.items():
    for name, j in F.items():
        if not isinstance(j, dict) or not j.get('bolts') or not j.get('bolt_circle'): continue
        pitch = j.get('stud_pitch_mm') or math.pi * j['bolt_circle'] / j['bolts']; need = j.get('tool_room_needed_mm')
        if need is None: print(f'{a}/{name}: {pitch:.0f} mm between studs, no tool named yet'); continue
        ok = pitch >= need; print(f"{a}/{name}: {pitch:.0f} mm between studs, tool needs {need:.0f}", 'ok' if ok else 'NO ROOM')
        if not ok: bad.append(f'{a}/{name}: the tensioner needs {need:.0f} mm and has {pitch:.0f}')
if '--lists' not in sys.argv:
    from build123d import Compound, Location, export_step, import_step
    th = math.radians(G['tilt_deg']); o = G['overhang_m']; hub = (-o * math.cos(th) * 1000, 0, (G['tower_top_m'] + G['twr2shaft_m'] + o * math.sin(th)) * 1000)
    place = {'rotor': Location(hub, (0, G['tilt_deg'], 0)), 'nacelle': Location((0, 0, G['tower_top_m'] * 1000)), 'support': Location((0, 0, 0))}
    kids = []
    for a, loc in place.items():
        f = C / a / f'{a}.step'
        if not f.exists(): bad.append(f'{f.relative_to(R)} is missing'); continue
        s = import_step(f); s.label = a; s.location = loc * s.location; kids.append(s)
    if len(kids) == 3:
        top = Compound(label='IEA_15MW_rebuilt', children=kids); export_step(top, C / 'turbine.step'); b = top.bounding_box()
        print(f"cad/turbine.step {(C / 'turbine.step').stat().st_size / 1e6:.1f} MB, {b.min.Z / 1000:.1f} to {b.max.Z / 1000:.1f} m")
if '--lists' not in sys.argv:  # the same machine must give the same file: the exporter stamps the hour into each STEP
    import re
    for f in list(C.glob('*/step/*.step')) + list(C.glob('*/*.step')) + list(C.glob('*.step')):
        with open(f, 'r+b') as h:
            head = h.read(600); m = re.search(rb"FILE_NAME\('[^']*','(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)'", head)
            if m: h.seek(m.start(1)); h.write(b'2026-12-24T00:00:00')
if bad: print(f'\n{len(bad)} faults:\n  ' + '\n  '.join(bad[:40]), file=sys.stderr); sys.exit(1)
