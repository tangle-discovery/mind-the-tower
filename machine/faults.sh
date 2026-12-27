#!/bin/sh
# One round of the fault lists for every builder: build and check all fourteen, write machine/faults/<subsystem>.txt and machine/faults/TABLE.txt
#   sh machine/faults.sh [jobs]      from any folder; about ten minutes on four busy cores
# A list is what `python machine/assemble.py --list <subsystem>` prints: overlaps largest first, then loose parts, then islands.
cd "$(dirname "$0")/.." || exit 1
PY=${PY:-python3}; at=$(git log -1 --format='%h, %cd' --date=format:'%H:%M UTC'); start=$(date -u '+%Y-%m-%d %H:%M'); mkdir -p machine/faults build/machine
node model/derive.mjs > /dev/null || exit 1
$PY machine/assemble.py --jobs "${1:-4}" > build/machine/table.txt 2> build/machine/table.err; code=$?
{ echo "Made from commit $at. Started $start UTC, finished $(date -u '+%H:%M') UTC."
  echo "overlap: two pieces share volume more than 1 mm deep. loose: touches nothing within 2 mm. islands: groups that touch only each other."
  echo "Lists: machine/faults/<subsystem>.txt. A fault between two subsystems stands in both lists."; echo; cat build/machine/table.txt; tail -3 build/machine/table.err; } > machine/faults/TABLE.txt
for f in machine/parts/*.py; do n=$(basename "$f" .py); [ "$n" = __init__ ] || $PY machine/assemble.py --list "$n" > "machine/faults/$n.txt" 2>/dev/null; done
exit $code
