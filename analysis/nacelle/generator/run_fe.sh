#!/bin/bash
# All field runs, in order. One lane, two threads. FE_LOG = folder for logs.
cd "$(dirname "$0")"; export FE_THREADS=${FE_THREADS:-1} OMP_NUM_THREADS=1; L=${FE_LOG:-/tmp}
for t in "$@"; do a=${t/_/ }; [ "$t" = demag ] && s="demag.py" || s="em2d.py $a"; python $s > "$L/fe_$t.log" 2>&1 || echo "FAILED $t"; done
