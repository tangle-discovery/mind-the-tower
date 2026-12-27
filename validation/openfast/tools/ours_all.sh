#!/bin/bash
# Run the team's model on every case in this folder, twist free and twist locked, two at a time (or: ours_all.sh turb, for turbulence only), and stamp which version of the model made the files.
# Run node model/derive.mjs first: build/derived.json is made from the model's own source and is not kept in git.
cd "$(dirname "$0")"; V=$(git log -1 --format=%h -- ../../../model)
{ for w in 8 10 12 15 18 25; do echo "0 turb $w"; done; [ "$1" = turb ] || for p in steady gust hand parked; do echo "0 $p"; echo "1 $p"; done; echo "0 hunt"; } | xargs -P 2 -I{} bash -c 'set -- {}; LOCK=$1 node ours.mjs $2 $3 > /dev/null || echo "FAILED {}"'
echo "model_commit,made_at_utc
$V,$(date -u +%Y-%m-%dT%H:%MZ)" > ../ours/made_from.txt; echo done $V
