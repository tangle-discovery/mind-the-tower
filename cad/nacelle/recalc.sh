#!/usr/bin/env bash
# After a change in design.json, layout.py or a part: rebuild the nacelle and redo every sum that reads its weights and sizes. About three minutes. The finite element runs of the bedplate are separate: analysis/nacelle/bedplate/fe.py and sweep.sh.
set -euo pipefail; cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; O=${OUT:-/tmp/nacelle_build}; N=cad/nacelle
python $N/build.py --out "$O" > "$O.log" 2>&1 || { tail -5 "$O.log"; exit 1; }; python $N/closed.py "$O/nacelle.glb" | tail -1
rm -rf $N/step $N/stl; cp -r "$O/step" "$O/stl" $N/; cp "$O/nacelle.glb" "$O/nacelle.step" "$O/parts.csv" $N/
B=analysis/nacelle; for s in $B/bearings/weigh.py $B/bearings/bearings.py $B/joints.py $B/yaw/slip.py $B/joints.py $B/airgap/stack.py $B/cooling.py $N/build_order.py $N/rollup.py $B/bedplate/table.py; do [ -f $s ] || continue; python $s > "$O.log" 2>&1 && echo "ok $s" || { echo "FAILED $s"; tail -4 "$O.log"; exit 1; }; done
