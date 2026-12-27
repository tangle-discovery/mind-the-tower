#!/usr/bin/env bash
# Does the rotor rebuild at other sizes? Copies what it needs, turns the dial there, builds everything that decides the shape, and says what came out.
# bash cad/rotor/test_dials.sh [120 180 260]      writes cad/rotor/dial_test.json; the real files are not touched
set -u; root=$(cd "$(dirname "$0")/../.." && pwd); [ $# -gt 0 ] && dials=("$@") || dials=(120 180 260); tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
one() {
  D=$1; w=$tmp/$D; mkdir -p "$w"; cd "$root"; tar cf - --exclude=node_modules --exclude=.git --exclude='*.step' --exclude='*.stl' --exclude='*.glb' --exclude='*.png' --exclude=./page --exclude='*.html' machine.json package.json model reference build/derived.json cad/rotor cad/nacelle analysis | tar xf - -C "$w"
  cd "$w"; python - "$D" <<'Q'
import json, sys
j = json.load(open('machine.json')); k = 'rotor_diameter_m'; d = j if k in j else next(v for v in j.values() if isinstance(v, dict) and k in v)
d[k] = dict(d[k], value=float(sys.argv[1])) if isinstance(d[k], dict) else float(sys.argv[1]); json.dump(j, open('machine.json', 'w'), indent=1)
Q
  for c in "node model/derive.mjs" "python cad/rotor/design.py" "python cad/rotor/parts.py" "python cad/rotor/build.py glb" "python cad/rotor/clash.py" "python cad/rotor/solids.py hub pitch_bearing_inner pitch_bearing_outer_upper pitch_drive_bracket spinner blade_root_cutaway blade_stud"; do
    if ! $c > log 2>&1; then echo "$D m: FAILED at: $c"; grep -v '^\s*$' log | tail -4; echo "$c" > failed; tail -2 log >> failed; return 1; fi
    grep -h 'NOT VALID\|clashes\|stored' log
  done
  echo "$D m: rebuilt"
}
for D in "${dials[@]}"; do (one "$D" > "$tmp/$D.txt" 2>&1; sed "s/^/[$D] /" "$tmp/$D.txt") & done; wait
python - "$tmp" "$root" "${dials[@]}" <<'Q'
import json, sys, csv
from pathlib import Path
t, root = Path(sys.argv[1]), Path(sys.argv[2]); out = []
for D in sys.argv[3:]:
    w = t / D; f = w / 'failed'; r = dict(rotor_diameter_m=float(D), rebuilt=not f.exists())
    if f.exists(): r['stopped_by'] = f.read_text().strip()
    else:
        m = json.loads((w / 'cad/rotor/masses.json').read_text()); L = json.loads((w / 'cad/rotor/for_layout.json').read_text()); c = json.loads((w / 'cad/rotor/clash.json').read_text())
        r.update(hub_t=round(m['hub_casting'] / 1e3, 1), blade_t=round(m['blade_laminate'] / 1e3, 1), hub_system_t=round(m['hub_system'] / 1e3, 1), skin_mm=L['H']['wall'], root_studs=f"{L['BR']['stud_n']} M{L['BR']['stud_d']}", ring_studs=f"{L['PB']['outer_n']} M{L['PB']['outer_d']}", shaft_studs=f"{L['H']['shaft_n']} M{L['H']['shaft_d']}", clashes=len(c['clashes']))
    out.append(r); print(json.dumps(r))
Path(root, 'cad/rotor/dial_test.json').write_text(json.dumps(dict(note='Shapes only: no finite element run was made at these sizes, so the hub wall is scaled, not proved.', dials=out), indent=1)); sys.exit(any(not r['rebuilt'] for r in out))
Q
