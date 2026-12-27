#!/usr/bin/env bash
# Moves the rotor diameter and the rated power and rebuilds the whole nacelle from nothing each time, in temporary copies; the real build is not touched.
# A size passes when every part builds, every mesh is closed, and whatever no longer holds is named on a LIMIT line with its number. The last case asks for 15 MW from a 180 m rotor: the generator must say no.
set -uo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
one() { # name rotor power
  local W=$T/$1; mkdir -p "$W/cad" "$W/analysis/loads" "$W/reference" "$W/build"; cp -r "$R/model" "$R/package.json" "$W/"; cp -r "$R/reference/"*.json "$W/reference/"; mkdir -p "$W/cad/nacelle"; cp "$R"/cad/nacelle/*.py "$R"/cad/nacelle/*.json "$R/cad/nacelle/parts.csv" "$W/cad/nacelle/"
  (cd "$R" && tar cf - --exclude=__pycache__ --exclude=plots analysis/nacelle analysis/loads/design_loads.json) | tar xf - -C "$W"; [ -d "$R/cad/rotor" ] && mkdir -p "$W/cad/rotor" && cp "$R"/cad/rotor/*.json "$W/cad/rotor/" 2>/dev/null
  python - "$R/machine.json" "$W/machine.json" "$2" "$3" <<'P'
import json, sys
m = json.load(open(sys.argv[1])); m['dial'].update(rotor_diameter_m=float(sys.argv[3]), rated_power_MW=float(sys.argv[4])); json.dump(m, open(sys.argv[2], 'w'))
P
  cd "$W" && node model/derive.mjs > derive.log 2>&1 || { echo "$1 REFUSED by the model: $(grep -m1 -i 'error' derive.log | cut -c1-200)"; return 3; }
  mkdir -p gen; (cd analysis/nacelle/generator && GEN_OUT="$W/gen" python -c "from results_io import *; g = ours(); d = geometry(g); masses(d, g); h = hand_values(d, g); check(g, h['J'] / 1e6, h['B_tooth'])") > gen.log 2>&1 || grep -q 'generator:' gen.log || { echo "$1 FAILED in the generator sums: $(tail -1 gen.log)"; return 1; }
  python cad/nacelle/build.py --out "$W/out" > build.log 2>&1 || { echo "$1 FAILED to build: $(tail -1 build.log | cut -c1-300)"; return 1; }
  python cad/nacelle/closed.py out/nacelle.glb > closed.log 2>&1; grep -q ' 0 open' closed.log || { echo "$1 FAILED: $(tail -1 closed.log | cut -c1-300)"; return 1; }
  python cad/nacelle/dial_check.py "$1" out/parts.csv; sed -n "s/^generator: /  LIMIT $1: generator: /p" gen.log; }
one "${1:-small}" "${2:-120}" "${3:-3.7}" > "$T/a" 2>&1 & A=$!; [ $# -ge 3 ] && { wait $A; c=$?; cat "$T/a"; exit $c; }
one middle 180 8.3 > "$T/b" 2>&1 & B=$!; wait $A; a=$?; wait $B; b=$?
one large 260 17.3 > "$T/c" 2>&1 & C=$!; one overloaded 180 15 > "$T/d" 2>&1 & Dd=$!; wait $C; c=$?; wait $Dd; d=$?
cat "$T/a" "$T/b" "$T/c" "$T/d"
if [ $a$b$c$d = 0000 ] && grep -q 'LIMIT overloaded: generator' "$T/d"; then echo "nacelle dials: four machines built with every mesh closed, limits named, 15 MW on 180 m refused by the generator"; else echo "nacelle dials: codes $a $b $c $d, wanted 0 0 0 0 and a refusal"; exit 1; fi
