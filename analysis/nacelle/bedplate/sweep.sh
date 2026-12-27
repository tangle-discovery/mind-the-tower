#!/bin/sh
# every shell run of our own casting behind analysis/nacelle/bedplate_mass.md, about four minutes; needs CalculiX (ccx) and python with requirements-solvers.txt
cd "$(dirname "$0")/../../.." ; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; J=analysis/nacelle/bedplate/shell_runs.jsonl; rm -f $J; P="python analysis/nacelle/bedplate/shell.py --save --inline --ns 30"
$P --scale .5 --nt 40 --tag a3 --note "wall x 0.5" & $P --scale .6 --nt 40 --tag a4 --note "wall x 0.6" & $P --scale .7 --nt 40 --tag a5 --note "wall x 0.7" & wait
$P --scale .8 --nt 40 --tag a6 --note "wall x 0.8" & $P --scale .9 --nt 40 --tag a7 --note "wall x 0.9" & $P --scale 1 --nt 40 --tag a8 --note "chosen wall" & wait
$P --scale 1 --nt 60 --tag a9 --note "chosen wall, finer mesh" & $P --wall 100 --rings .2,.4,.6,.8 --depth 300 --tr 100 --nt 40 --tag b2 --note "four rings inside a 100 mm wall" & $P --wall 100 --web 60 --nt 40 --tag b3 --note "60 mm web across a 100 mm wall" & wait
$P --wall 150,140,175 --rings .4 --depth 1900 --tr 80 --nt 40 --tag b4 --note "one bulkhead with a 1.2 m hole, wall 150/140/175" & $P --wall 150,140,175 --nt 40 --tag b5 --note "the same wall without it" & $P --wall 150,140,175 --oval .15 --nt 40 --tag b6 --note "the same wall with an oval core, flanks 15 % thicker" & wait
