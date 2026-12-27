#!/usr/bin/env bash
# Moves the main dials and rebuilds the support structure from nothing, twice, side by side: a 120 m rotor on a 90 m tower in 20 m of water, and a 260 m rotor in 45 m.
# Works in temporary copies, so the real build is not touched. Prints one line of numbers for each and fails loudly.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
one() { # name rotor power hub depth
  local W=$T/$1; mkdir -p "$W/analysis" "$W/cad/nacelle" "$W/reference"; cp -r "$R/model" "$W/"; cp "$R/package.json" "$W/"; cp "$R/reference/iea15.json" "$W/reference/"; mkdir -p "$W/cad/support" "$W/analysis/support"; cp "$R"/cad/support/*.py "$R/cad/support/design.json" "$W/cad/support/"; cp "$R"/analysis/support/*.py "$W/analysis/support/"; cp "$R/cad/nacelle/interface.json" "$W/cad/nacelle/"
  python - "$R/machine.json" "$W/machine.json" "$2" "$3" "$4" "$5" <<'P'
import json, sys
m = json.load(open(sys.argv[1])); m['dial'].update(rotor_diameter_m=float(sys.argv[3]), rated_power_MW=float(sys.argv[4]), hub_height_m=float(sys.argv[5]), water_depth_m=float(sys.argv[6])); json.dump(m, open(sys.argv[2], 'w'))
P
  cd "$W" && node model/derive.mjs > derive.log && python cad/support/build.py --fast > build.log 2>&1 || { echo "$1 FAILED"; tail -20 build.log; return 1; }
  OMP_NUM_THREADS=1 python cad/support/solids.py tower_section_1 F1_tower_base_ring_above F1_tower_base_bolt_set F5_tower_top_ring_below door_frame door_leaf platform_door platform_top tp_shell tp_skirt pile_shell boat_landing tensioner blade_yoke > solids.log 2>&1 || { echo "$1 solids FAILED"; tail -20 solids.log; return 1; }
  python - "$1" <<'P'
import json, sys
g = json.load(open('build/derived.json'))['geometry']; m = json.load(open('cad/support/masses.json')); r = json.load(open('analysis/support/results.json')); j = r['flange']['joints']['F1_tower_base']; f = r['frequency']
assert abs(json.load(open('build/derived.json'))['geometry']['rotor_diameter_m'] - g['rotor_diameter_m']) < 1e-9 and .7 < m['tower_t'] / m['tower_reference_t'] < 1.6 and f['pisa_dense'] > 0
print(f"{sys.argv[1]}: rotor {g['rotor_diameter_m']:.0f} m, hub {g['hub_height_m']:.0f} m, water {g['water_depth_m']:.0f} m: tower {m['tower_t']:.0f} t, base {j['n']} x {j['bolt']} at {100 * j['util']:.0f}% of strength, first mode {f['pisa_dense']:.3f} Hz between once a turn {f['f1P_high_Hz']:.3f} and three times a turn at slowest {f['f3P_low_Hz']:.3f}")
P
  grep WARNING build.log | sed "s/^/  $1 /" || true
}
one small 120 3.7 90 20 > "$T/a" 2>&1 & A=$!; one large 260 17.3 160 45 > "$T/b" 2>&1 & B=$!
ok=0; wait $A || ok=1; wait $B || ok=1; cat "$T/a" "$T/b"; [ $ok = 0 ] && echo "dials: both rebuilt"; exit $ok
